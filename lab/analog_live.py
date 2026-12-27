"""HERESY 3518 · the analog gateway as a live insert: blocks in, blocks out, the gear between them, for a radio that must not fall silent.

    ins = Insert({"out": …, "in": …, "rate": 48000}, block=1024, delay_s=1.0, send_db=-12)
    while on_air:
        y = ins.process(x)          # x and y: (block, 2) float, −1…1; as many frames out as came in, at once, whatever the gear does
    ins.bypass(True)                # the gear out of the sound, and back in with False: a crossfade, no jump, no gap
    ins.state()                     # what it is doing and why, for a panel
    ins.close()

The sound comes out delay_s after it went in, always, through the gear or round it: the two ways are lined up to the sample, so passing from one to
the other is a fade of one and the same music. process() waits for nothing and raises nothing. The gear is out of the sound until the loop has been
found (two quiet chirps go to the gear while the listener hears the source), and goes out by itself when it dies, loses a channel, clips, or
samples are lost on the way; then the loop is looked for again and the gear comes back when it is whole.

One interface for both ways: two have two clocks, which run apart by samples a second, so the insert stays bypassed there and says so. An interface
with one pair of outputs plays the gear's send on its own monitors and headphones: listen on another card, or have a second pair.
Who runs it holds the lamp's queue (lab/lamp.py) for as long as it is open: prints of takes wait."""
import re
import threading
import time

import numpy as np

import analog_gate as ag
import analog_io as io
import audio_io

FADE_S, LOOK_S, BACK_S, AGAIN_S = 0.05, 0.25, 2.0, 5.0     # the crossfade; how often the return is judged; how long it must be well; when a loop is tried again
#   two looks and the card's own 0.4 s are under the second of delay: at half a second a look, a dead side was heard before it was seen
SPARE_S = 0.12                       # the return this near to the moment it is needed: time to leave by a crossfade


class _Ring:
    """The last `size` frames of a stream, read by their number since its start."""

    def __init__(self, size, ch):
        self.a, self.size, self.n = np.zeros((size, ch)), size, 0

    def put(self, x):
        x = x[-self.size:] if len(x) > self.size else x
        i = self.n % self.size
        k = min(len(x), self.size - i)
        self.a[i:i + k], self.a[:len(x) - k] = x[:k], x[k:]
        self.n += len(x)

    def get(self, at, n):
        """Frames at…at+n, or None when some have not come yet or are gone; before the start: silence."""
        if at + n > self.n or (at >= 0 and at < self.n - self.size):
            return None
        out = np.zeros((n, self.a.shape[1]))
        lo = max(0, at)
        if at + n > lo:
            out[lo - at:] = self.a[np.arange(lo, at + n) % self.size]
        return out


def one_clock(cfg):
    """Both ways on one interface, as far as the names say."""
    def body(d):
        m = re.search(r"\(([^()]*(?:\([^()]*\)[^()]*)*)\)\s*$", d)
        return m.group(1) if d.startswith("pa:") and m else audio_io.card_of(d) or d
    return body(cfg["out"]) == body(cfg["in"])


class Insert:
    def __init__(self, p, block=1024, delay_s=1.0, send_db=-12.0, makeup=True, wet=1.0):
        self.cfg = ag.gateway(p)
        self.rate, self.block, self.send = self.cfg["rate"], int(block), 10 ** (min(0.0, float(send_db)) / 20)
        self.D, self.makeup, self.full = int(delay_s * self.rate), bool(makeup), max(0.0, min(1.0, float(wet)))
        keep = self.D + 4 * self.rate
        self.dry, self.wet = _Ring(keep, 2), _Ring(keep, 2)
        self.i = 0                                         # frames taken in since the start
        self.io, self.closed, self.off, self.lost = None, False, False, 0
        self.roomy = False                                 # the return was well ahead of its time once
        self.part = 0.0                                    # the lag's part of a sample, over L
        self.L = self.base = self.fed = self.cal = None    # L: frame i, sent, comes back as frame i − base + L; fed: the first music after the chirps
        self.at_cal, self.looking, self.wait = 0, False, 0
        self.mix, self.ready, self.heard, self.tail = 0.0, 0, False, np.zeros(2)
        self.gain, self.turn, self.swap = 1.0, np.array([1.0, 1.0]), False
        self.stage, self.why, self.leaving, self.dead_io = "starting", "", False, False
        self.sum, self.judged, self.slack = {}, 0, None
        if self.cfg["kind"] != "stereo":
            self.stage, self.why = "out", "a live insert needs gear with two channels both ways"
        elif not one_clock(self.cfg):
            self.stage, self.why = "out", "the output and the input are two interfaces, whose clocks run apart: a live insert needs one for both"
        else:
            threading.Thread(target=self._open, daemon=True).start()

    # ── the hardware, opened and opened again beside the sound, never in its way ──
    def _open(self, after=0.0):
        time.sleep(after)
        while not self.closed:
            try:
                got = io.open_live(self.cfg, self.rate, self.block)
            except Exception as e:  # noqa: BLE001   a card busy or gone: said, tried again, the sound goes on dry
                self.why, self.stage = str(e), "out"
                time.sleep(AGAIN_S)
                continue
            if self.closed:                                # closed while the interface was opening: nobody else would ever let it go
                got.close()
                return
            self.wet.n, self.base, self.lost = 0, None, 0
            self.stage, self.why, self.io = "finding", self.why or "the loop is being found", got
            if self.closed:                                # close() looked just before the line above
                self.io = None
                got.close()
            return

    def _leave(self, why, wait=0.3, io_gone=False):
        """The gear out of the sound by the crossfade, on what of it is still good; then the loop looked for again."""
        if not self.leaving:
            self.leaving, self.why, self.stage, self.wait = True, why, "finding", wait
        self.dead_io = self.dead_io or io_gone

    def _left(self):
        """The fade is over: the loop's place forgotten, the interface opened anew if it was gone."""
        self.leaving, self.L, self.fed, self.cal, self.sum = False, None, None, None, {}
        self.at_cal = self.i + int(self.wait * self.rate)
        if self.dead_io:
            old, self.io, self.dead_io, self.stage = self.io, None, False, "out"
            if old is not None:
                threading.Thread(target=lambda: (old.close(), self._open(1.0)), daemon=True).start()

    def _found(self, plan, back):
        hit = ag.locate(back, plan, plan.head, 0, self.D) if back is not None and np.any(back) else None
        rows = [max(abs(v) for v in row) for row in hit["likes"]] if hit else [0.0, 0.0]
        if min(rows) < ag.FOUND:
            self.why = "nothing came back" if max(rows) < ag.FOUND else f"channel {1 + int(np.argmin(rows))} did not come back"
            self.at_cal, self.cal = self.i + int(AGAIN_S * self.rate), None
            return
        g = np.abs(np.array(hit["gain"]))
        self.swap = bool(max(g[0, 1], g[1, 0]) > 2 * max(g[0, 0], g[1, 1]))
        k = [1, 0] if self.swap else [0, 1]
        self.turn = np.array([np.sign(hit["likes"][j][k[j]]) for j in range(2)])
        self.gain = 1.0 / (max(1e-3, float(np.mean([g[j, k[j]] for j in range(2)]))) * self.send if self.makeup else self.send)
        self.sum, self.judged, self.fed = {}, 0, None
        self.part = hit["lag"] - round(hit["lag"])
        self.L, self.why, self.stage = int(round(hit["lag"])), "", "in"

    # ── the sound ──
    def process(self, x):
        x = np.clip(np.nan_to_num(np.asarray(x, dtype=np.float64)), -1, 1)   # one NaN is a full-scale crack in the gear
        x = np.repeat(x.reshape(-1, 1), 2, axis=1) if x.ndim == 1 or x.shape[1] == 1 else x[:, :2]
        n, i0 = len(x), self.i
        if not n:
            return x
        self.dry.put(x)
        self.i += n
        out = self.dry.get(i0 - self.D, n)
        out = np.zeros((n, 2)) if out is None else out
        y = None
        try:
            self._feed(x, i0, n)
            y = self._return(i0 - self.D, n)
        except Exception as e:  # noqa: BLE001   nothing the gear does may stop the sound
            self._leave(str(e)[:200], io_gone=True)
        good = y is not None and self.stage == "in" and not self.leaving
        if good and self.ready is None:                    # the first time at once, later after BACK_S of being whole
            self.ready = i0 + (int(BACK_S * self.rate) if self.heard else 0)
        if not good and not self.mix:
            self.ready = None
        want = self.full if good and not self.off and self.ready is not None and i0 >= self.ready else 0.0
        if y is None and self.mix > 0:                     # the gear's sound is not here at all: over to the source without a click
            e = np.exp(-np.arange(n) / (0.004 * self.rate))[:, None]
            out, self.mix = out + (self.tail - out[0]) * e, 0.0
        elif y is not None and (self.mix > 0 or want > 0):
            step = n / (FADE_S * self.rate)
            to = min(want, self.mix + step) if want > self.mix else max(want, self.mix - step)
            w = np.linspace(self.mix, to, n)[:, None]
            out, self.mix, self.heard = out * (1 - w) + y * self.gain * w, to, True
        if self.leaving and not self.mix:
            self._left()
        out = np.clip(out, -1, 1)
        if n:
            self.tail = out[-1].copy()
        return out

    def _feed(self, x, i0, n):
        """The block to the gear (or, while the loop is looked for, a silence and two chirps), and what has come back since to its ring."""
        h = self.io
        if h is None:
            return
        if not h.alive():
            return self._leave(h.why() or "the interface is gone", io_gone=True)
        if self.base is None:                              # the return is counted from here
            self.base, self.at_cal = i0, max(self.at_cal, i0)
        send = x * self.send
        if self.L is None and i0 >= self.at_cal:
            if self.cal is None:
                self.base = i0 - self.wet.n                # counted anew each time: at every break the card records on while nothing is sent, and after
                #                                            some hours the loop's place lay past the second it was looked for in: «nothing came back», for good
                self.cal, self.at_cal, self.looking = ag.Plan(np.zeros((1, 2)), self.rate, min(-30.0, ag.db(self.send) - 12)), i0, False
            a, send = i0 - self.at_cal, np.zeros((n, 2))
            piece = self.cal.sent[a:min(self.cal.start, a + n)] if a < self.cal.start else self.cal.sent[:0]
            send[:len(piece)] = piece
        elif self.L is not None and self.fed is None:
            self.fed = i0
        full = not h.write(send)                           # half a second waits to be played, and will for ever: only an interface opened anew is on time
        if full or h.lost() > self.lost:
            self.lost = max(self.lost, h.lost())
            if full or self.L is not None:
                self._leave("the interface is behind: opened anew" if full else "samples were lost on the way", io_gone=full)
        self.wet.put(h.read())
        if self.cal is not None and self.L is None and not self.looking:
            back = self.wet.get(self.at_cal - self.base, self.cal.start + self.D)
            if back is not None:
                self.looking = True
                threading.Thread(target=self._found, args=(self.cal, back), daemon=True).start()
        if self.L is not None and self.fed is not None and not self.leaving:
            self._judge()

    def _return(self, at, n):
        """The gear's own sound for the source's frames at…at+n, or None."""
        if self.L is None or self.fed is None or at < self.fed:
            return None
        k = at - self.base + self.L
        m = 128 if abs(self.part) >= 0.02 else 0            # read between the samples: beside the source half a sample takes 1.2 dB off at 16 kHz
        y = self.wet.get(k - m, n + 2 * m)
        self.slack = (self.wet.n - k - n) / self.rate
        if y is None:
            self._leave("the interface answers later than the delay allows: a longer delay is needed", AGAIN_S)
            return None
        self.roomy = self.roomy or self.slack > 2 * SPARE_S
        if self.roomy and self.slack < SPARE_S and not self.leaving:   # the radio's clock is not the card's: what waits to be played grows by the hour, and only
            self.roomy = False                              # the interface opened anew is on time again
            self._leave("the radio's clock and the interface's ran apart: opened anew", io_gone=True)
        y = ag.shifted(y, m, n, self.part) if m else y
        return (y[:, ::-1] if self.swap else y) * self.turn

    def _judge(self):
        """The newest of the return, ahead of what the listener hears by the delay's slack: is it the same music, on both sides, unclipped; its
        loudness led slowly to the source's. A fault found here is faded round before it is heard."""
        n = self.block
        front = self.wet.n - self.L + self.base            # the source's frames the gear has given back so far
        self.judged = max(self.judged, self.fed, front - 4 * n)
        while self.judged + n <= front and self.judged + n <= self.dry.n:
            k = self.judged - self.base + self.L
            dry, y = self.dry.get(self.judged, n), self.wet.get(k, n)
            self.judged += n
            if dry is None or y is None:
                return
            y = (y[:, ::-1] if self.swap else y) * self.turn
            s = self.sum
            for key, v in (("n", n), ("d", np.sum(dry ** 2, axis=0)), ("y", np.sum(y ** 2, axis=0)), ("dy", np.sum(dry * y, axis=0)),
                           ("clip", int(np.sum(np.abs(y) >= ag.CLIP)))):
                s[key] = s.get(key, 0) + v
            if s["n"] >= LOOK_S * self.rate:
                self.sum = {}
                self._say(s)

    def _say(self, s):
        d, w = np.sqrt(s["d"] / s["n"]), np.sqrt(s["y"] / s["n"])
        loud = d > 10 ** (-50 / 20)
        if not loud.any():
            return
        like = np.abs(s["dy"]) / (np.sqrt(s["d"] * s["y"]) + 1e-12)
        for k in range(2):
            if loud[k] and ag.db(w[k] * self.gain) - ag.db(d[k]) < -12 and like[k] < 0.9 or loud[k] and ag.db(w[k] * self.gain) - ag.db(d[k]) < -30:
                return self._leave(f"channel {k + 1} fell silent")
        if s["clip"] > 3:
            return self._leave("the input clipped: turn the gear's output or the interface's input down, or send less", AGAIN_S)
        if float(np.max(like[loud])) < 0.4:
            return self._leave("the return lost its place")
        if self.makeup:
            want = float(np.sqrt(np.sum(d[loud] ** 2) / (np.sum(w[loud] ** 2) + 1e-18)))
            self.gain *= float(np.clip(want / self.gain, 0.9, 1.1)) ** 0.5

    # ── the panel ──
    def bypass(self, on=True):
        self.off = bool(on)
        return self.state()

    def state(self):
        s = "bypassed" if self.off else "on" if self.mix > 0 else self.stage
        return {"state": s, "why": "" if self.off or s == "on" else self.why, "wet": round(self.mix, 3), "delay_ms": round(self.D * 1000 / self.rate, 1),
                "loop_ms": None if self.L is None else round(self.L * 1000 / self.rate, 2), "slack_ms": None if self.slack is None else round(self.slack * 1000, 1),
                "makeup_db": round(ag.db(self.gain * self.send), 2), "lost": self.lost, "crossed": self.swap,
                "turned": [k + 1 for k in range(2) if self.turn[k] < 0]}

    def close(self):
        self.closed = True
        if self.io is not None:
            self.io.close()
            self.io = None
