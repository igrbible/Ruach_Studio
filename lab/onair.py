"""HERESY 3519 · the air of one channel of the Radio (heresy: radio/DESIGN.md §5): a process of its own, so that nothing of another channel, of the lab,
of the engine or of a browser can touch it. No CUDA, no torch, no network but this machine's own loopback.

    decks → mixer → a ring 10 s ahead → the chain's slot → a delay of 3 s with a dry copy beside it → encoders → the tower and the feed

It plays channels/ID/plan.json from its top, an item once; at the plan's end, or when three items fail running, the stand-ins of channels/ID/reserve/ in an
order that does not repeat; under them a quiet minute made of numbers. Joints by the rule of DESIGN §4: the next song enters at full level, only the quiet
tail of the last goes on under it. What is wrong (a file gone, cut short, silent, a disk that hangs) is seen in the ring, before it airs. The chain
(the Digital Gateway, gate_stream.py) gets 3 s to answer: what it spoils is written over from the dry copy before anybody hears it. An encoder that dies or
takes nothing begins again on the very frame it owed.

    onair.py --dir user/radio --channel ID --kit KIT --outputs OUTPUTS
It writes run/ID.json (a beat a second: frames encoded, never «I am alive»), channels/ID/air/DATE.jsonl (a line an item), and takes orders on a
loopback port: one line of JSON {"token", "op": status | plan | skip | chain | stop | listen, …} → one line back."""
import argparse
import collections
import hmac
import json
import math
import os
import queue
import random
import re
import secrets
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path

for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_k, "1")

import numpy as np
import soundfile as sf
from scipy import signal

import radio_prep as rp
import radio_tower as tw
import winx

SR, BLOCK, FRAME = 48000, 4096, 1152
AHEAD_S, DELAY_S = 11.0, 3.0
READY_S, DECK_S = 4.0, 20.0
LOW_S = 3.0                                              # the ring this low: what does not come is not waited for
FADE_IN, FADE_OUT = 240, 960                             # 5 and 20 ms: no click where a file is entered or left
JOIN = 2400                                              # 50 ms: the edge between the chain's sound and the dry copy
SKIP_S = 0.6
QUIET_DB = -50.0
DUCK_DB, DUCK_S = -12.0, 0.6
CHAIN_REST_S = 300.0
LAME = ("-c:a", "libmp3lame", "-reservoir", "0", "-write_xing", "0", "-id3v2_version", "0", "-f", "mp3")


CODE = rp.code_mark()                                    # which edition of the air this one is: the lab offers a newer one, at a joint


def db(x):
    return 20 * math.log10(max(float(x), 1e-9))


def encoder(kbps):
    return ["ffmpeg", "-v", "error", "-nostdin", "-probesize", "32", "-analyzeduration", "0", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "pipe:0",
            "-b:a", f"{kbps}k", *LAME, "-flush_packets", "1", "pipe:1"]


# ------------------------------------------------------------------ a deck
class Deck:
    """An item with its file open and its first half minute read before it is wanted. The disk is read in a thread of its own: one that hangs keeps this
    deck waiting and nothing else."""

    def __init__(self, item, path, air):
        self.item, self.path, self.air = item, Path(path), air
        self.a, self.b = float(air["cue_in"]), float(air["cue_out"])
        self.parts = rp.parts(air)                       # the silences longer than a pause are left out of what airs
        self.total = max(1, sum(int((b - a) * SR) for a, b in self.parts))
        self.next_at = max(0, int(rp.on_air(air, float(air.get("next_at") or self.b)) * SR))
        self.gain = 10 ** (float(air.get("gain_db") or 0) / 20)
        self.fade = air.get("end") == "fade"
        self.start, self.done, self.why, self.over = None, 0, "", False
        self.duck = None                                 # (from, down to here, up from here), absolute, for words over an intro
        self.q, self.have, self.ended, self.closed = collections.deque(), 0, False, False
        self.cond = threading.Condition()
        threading.Thread(target=self._read, daemon=True, name="deck").start()

    @classmethod
    def still(cls, x, title=""):
        """a deck of sound that lies in memory and belongs to no take"""
        d, n = cls.__new__(cls), len(x)
        d.item = {"id": secrets.token_hex(6), "kind": "back", "class": "back", "title": title, "take": ""}
        d.path, d.air, d.a, d.b, d.total, d.next_at, d.gain, d.fade = Path(""), {"holes": [], "cue_in": 0.0}, 0.0, n / SR, n, n - SR // 2, 1.0, True
        d.start, d.done, d.why, d.over, d.duck, d.closed = None, 0, "", False, None, False
        d.q, d.have, d.ended, d.cond = collections.deque([x]), n, True, threading.Condition()
        return d

    def _read(self):
        try:
            with sf.SoundFile(str(self.path)) as f:
                rate = f.samplerate
                for k, (a, b) in enumerate(self.parts):
                    if not self._piece(f, rate, a, b, k == 0, k == len(self.parts) - 1):
                        break
        except Exception as e:  # noqa: BLE001   whatever is wrong with one file is this deck's own trouble
            self.why = "damaged" if self.path.is_file() else "missing"
            self.say = f"{type(e).__name__}: {e}"[:200]
        with self.cond:
            self.ended = True
            self.cond.notify_all()

    def _piece(self, f, rate, a, b, first, last):
        """the seconds from a to b of the file, a second at a time; False: the file ends or breaks there, or the deck is closed"""
        whole = left = int((b - a) * SR)
        f.seek(min(f.frames, int(a * rate)))
        x = None
        if rate != SR:                                   # rare (every take is 48 kHz): the whole piece at once
            x = f.read(int((b - a) * rate) + 2, dtype="float32", always_2d=True)
            g = math.gcd(rate, SR)
            x = signal.resample_poly(x, SR // g, rate // g, axis=0).astype(np.float32)
        while left > 0 and not self.closed:
            at = whole - left
            y = f.read(min(SR, left), dtype="float32", always_2d=True) if x is None else x[at:at + min(SR, left)].copy()
            if not len(y):
                if left > SR // 100:                     # its record is in milliseconds, its file in frames: a hair between them is no broken file (HERESY 3566)
                    self.why = "short"
                    return False
                y = np.zeros((left, 2), np.float32)
            y = y[:, [0, -1]] if y.shape[1] != 2 else y
            if not np.isfinite(y).all():
                self.why = "damaged"
                return False
            left -= len(y)
            if not (first and last):
                y = rp.seam(y, at, whole, SR, first, last)
            with self.cond:
                self.q.append(y)
                self.have += len(y)
                self.cond.notify_all()
                while self.have > DECK_S * SR and not self.closed:
                    self.cond.wait(1)
        return not self.closed

    def ready(self):
        return self.ended or self.have >= min(self.total, READY_S * SR)

    def failed(self):
        return self.ended and bool(self.why) and self.have == 0

    def take(self, n):
        """n frames, or fewer: the end, or a disk that does not keep up (then .ended is False)"""
        out, got = [], 0
        with self.cond:
            while got < n and self.q:
                b = self.q[0]
                k = min(n - got, len(b))
                out.append(b[:k])
                if k == len(b):
                    self.q.popleft()
                else:
                    self.q[0] = b[k:]
                got += k
            self.have -= got
            self.cond.notify_all()
        return np.concatenate(out) if out else np.zeros((0, 2), np.float32)

    def shape(self, x, pos):
        """the piece x of the song that begins `pos` frames into it, at its level, with its ends drawn"""
        n = len(x)
        x = x * self.gain
        if pos < FADE_IN:
            k = min(n, FADE_IN - pos)
            x[:k] *= (np.arange(pos, pos + k) / FADE_IN)[:, None]
        if self.fade and pos + n > self.next_at:         # the fade written into the song goes on, and leaves by equal power
            t = (np.arange(pos, pos + n) - self.next_at) / max(1, self.total - self.next_at)
            x *= np.cos(np.clip(t, 0, 1) * math.pi / 2)[:, None]
        left = self.total - pos
        if n > left - FADE_OUT:
            x *= np.clip((left - np.arange(n)) / FADE_OUT, 0, 1)[:, None]
        if self.duck:
            a, b, c = self.duck
            t, d = self.start + np.arange(pos, pos + n), DUCK_S * SR
            deep = np.clip((t - a) / max(1, b - a), 0, 1) * np.clip(1 - (t - c) / d, 0, 1)
            x *= (10 ** (DUCK_DB * (0.5 - 0.5 * np.cos(np.pi * deep)) / 20))[:, None]
        return x.astype(np.float32)

    def hole(self, pos):
        """whether the quiet at this place is the song's own, known to its record"""
        t = rp.in_file(self.air, pos / SR)
        return any(a - 0.5 <= t <= b + 0.5 for a, b in self.air.get("holes") or []) or pos >= self.next_at

    def close(self):
        with self.cond:
            self.closed = True
            self.q.clear()
            self.have = 0
            self.cond.notify_all()


class Tail:
    """the last half second of what was cut off, going out under the next"""

    def __init__(self, x, start):
        self.x, self.start = x * np.cos(np.linspace(0, math.pi / 2, len(x)))[:, None], start


# ------------------------------------------------------------------ the ring and the mixer
class Mixer(threading.Thread):
    """ten seconds ahead of the air; the only one who knows what plays"""

    def __init__(self, air):
        super().__init__(daemon=True, name="mixer")
        self.air = air
        self.size = int((AHEAD_S + 2) * SR)
        self.ring = np.zeros((self.size, 2), np.float32)
        self.lock = threading.RLock()
        self.wake = threading.Event()
        self.pos, self.out = 0, 0                       # the next frame to be mixed; the next to be taken
        self.decks, self.tails, self.main = [], [], None
        self.events = collections.deque()               # (frame, what begins there)
        self.next_start = 0
        self.quiet, self.quiet_from = 0, 0
        self.cut_why = None
        self.patient = time.monotonic() + 8              # a cold disk opens its first song: that long nothing is given up
        self.ending = self.ended = False
        self.waits = 0.0

    def _put(self, at, x):
        i = at % self.size
        k = min(len(x), self.size - i)
        self.ring[i:i + k] = x[:k]
        self.ring[:len(x) - k] = x[k:]

    def _get(self, at, n):
        i = at % self.size
        k = min(n, self.size - i)
        return np.concatenate([self.ring[i:i + k], self.ring[:n - k]])

    def ahead(self):
        return (self.pos - self.out) / SR

    def read(self, n):
        """a block for the air: (frame, sound, how many of its frames were not there)"""
        with self.lock:
            at, k = self.out, min(n, self.pos - self.out)
            x = self._get(at, k)
            self.out += n
            if k < n:                                    # nothing was ready: silence, counted; the mixer goes on from where the air is
                x = np.concatenate([x, np.zeros((n - k, 2), np.float32)])
                for d in self.decks:
                    d.start += n - k
                self.next_start += n - k
                self.pos = self.out
            ev = []
            while self.events and self.events[0][0] < self.out:
                ev.append(self.events.popleft())
        self.wake.set()
        return at, x, n - k, ev

    def cut(self, why, back_to=None):
        """what plays goes out within half a second (or from the frame given), what was mixed ahead of the air is dropped, the next begins"""
        with self.lock:
            at = max(self.out + BLOCK, back_to if back_to is not None else 0)
            at = min(at, self.pos)
            n = min(int(SKIP_S * SR), self.pos - at)
            tail = self._get(at, n)
            self.pos = at
            begun = [e for e in self.events if e[0] < at]
            lost = [e for e in self.events if e[0] >= at]
            self.events = collections.deque(begun)
            for d in self.decks:
                d.close()
            for _, e in lost:                            # it was mixed and never aired: back to its place in the line
                self.air.unplayed(e["deck"])
            self.decks, self.main = [], None
            self.tails = [Tail(tail, at)] if n > 0 and why != "silence" else []
            self.next_start, self.quiet, self.cut_why = at, 0, why
        self.wake.set()

    def run(self):
        while not self.ended:
            try:
                if self.ahead() >= AHEAD_S - BLOCK / SR or not self.step():
                    self.wake.wait(0.04)
                    self.wake.clear()
            except Exception as e:  # noqa: BLE001   the air never ends by a mixer's error: this item goes, the next comes
                self.air.fault("mixer", f"{type(e).__name__}: {e}")
                self.cut("fault")
                time.sleep(0.05)

    def step(self):
        """one block mixed → False: something is waited for"""
        with self.lock:
            low = self.ahead() < LOW_S and time.monotonic() > self.patient
            if self.main is not None and self.main.item.get("kind") == "back" and self.air.has_ready():
                self.cut("a song is there")              # nothing was there to play, and now something is
            while self.next_start < self.pos + BLOCK:
                if self.ending:
                    if not self.decks and not self.tails:
                        self.ended = self.pos >= self.next_start + SR // 2
                    break
                if not self._begin(low):
                    return False
            if not low and any(d.start < self.pos + BLOCK and not d.ended and d.have < min(BLOCK, d.total - d.done) for d in self.decks):
                return False                             # a disk is slow: there is time
            out = np.zeros((BLOCK, 2), np.float32)
            todo = list(self.decks)
            while todo:
                d = todo.pop(0)
                o = max(0, d.start - self.pos)
                if o >= BLOCK:
                    continue
                want = min(BLOCK - o, d.total - d.done)
                x = d.take(want)
                if len(x):
                    out[o:o + len(x)] += d.shape(x, d.done)
                    d.done += len(x)
                if d.done < d.total and len(x) == want:
                    continue
                self.decks.remove(d)
                d.close()
                if d.done < d.total and d is self.main and not self.ending:     # it broke: the next enters on the very sample
                    d.why = d.why or ("short" if d.ended else "stalled")
                    self.air.fault(d.why, d.item.get("title") or "")
                    self.main, self.next_start, self.cut_why = None, self.pos + o + len(x), d.why
                    before = list(self.decks)
                    if self.next_start < self.pos + BLOCK and self._begin(True):
                        todo += [n for n in self.decks if n not in before]
            for t in list(self.tails):
                o, i = max(0, t.start - self.pos), max(0, self.pos - t.start)
                k = min(BLOCK - o, len(t.x) - i)
                if k > 0:
                    out[o:o + k] += t.x[i:i + k]
                if i + BLOCK >= len(t.x):
                    self.tails.remove(t)
            self._put(self.pos, out)
            self._listen(out)
            self.pos += BLOCK
        return True

    def _begin(self, low):
        self.air.broke = self.cut_why                    # words about a song that did not play to its end are not said (HERESY 3566)
        d = self.air.next_deck(low)
        if d is None:
            return False
        at = max(self.next_start, self.pos)
        d.start, d.over = at, False
        why, self.cut_why = self.cut_why, None
        first = d
        if d.item.get("kind") == "voice" and not self.ending and d.item.get("over") is not False:       # words over the next song's intro, when it is long enough (over: false: it is too loud for words)
            s = self.air.next_deck(False, lambda s: s.item.get("kind") == "song" and s.air.get("voice_in") and
                                   rp.on_air(s.air, float(s.air["voice_in"])) * SR >= d.total + (DUCK_S + 1.2) * SR)
            if s is not None:
                s.start, s.over, d.start, d.over = at, False, at + int((DUCK_S + 0.2) * SR), True
                s.duck = (at + int(0.2 * SR), d.start, d.start + d.total)
                self.decks.append(s)
                self.events.append((at, {"deck": s, "why_before": why, "voice": d}))
                first = s
        self.decks.append(d)
        self.events.append((d.start, {"deck": d, "why_before": why}))
        self.main, self.next_start = first, at + max(FRAME, first.next_at)
        return True

    def _listen(self, x):
        """silence the records do not know of is a fault, and it is still in the ring"""
        d = self.main
        if db(np.sqrt(np.mean(x ** 2))) > QUIET_DB or d is None or d.item.get("kind") == "back" or d.hole(d.done):
            self.quiet = 0
            return
        if not self.quiet:
            self.quiet_from = self.pos
        self.quiet += BLOCK
        if self.quiet >= self.air.silence_s * SR:
            self.air.fault("silence", d.item.get("title") or "", d)
            self.pos += BLOCK
            self.cut("silence", self.quiet_from)
            self.pos -= BLOCK


# ------------------------------------------------------------------ the chain and the delay with its dry copy
class Chain(threading.Thread):
    """The slot on the way out. The air writes the dry sound into both lines and reads three seconds later; the slot's sound is laid over it in between."""

    def __init__(self, air):
        super().__init__(daemon=True, name="chain")
        self.air = air
        self.size = int((DELAY_S + 3) * SR)
        self.dry, self.wet = np.zeros((self.size, 2), np.float32), np.zeros((self.size, 2), np.float32)
        self.lock = threading.Lock()
        self.w = self.r = 0                             # written; read
        self.q = queue.Queue()
        self.slot, self.wanted, self.made = None, None, None
        self.at = 0                                      # the slot's own place: its sound is laid up to here
        self.state = {"kind": "off", "in": False, "why": "", "since": time.time(), "fails": 0, "load": 0.0}
        self.retry, self.fails = 0.0, 0
        self.trim = 0.0
        self.mute, self.low = 0, 0
        self.live = False                                # the first seconds rush through: the chain comes in when the air keeps time

    def _span(self, at, n):
        return np.arange(at, at + n) % self.size

    def write(self, at, x):
        with self.lock:
            i = self._span(at, len(x))
            self.dry[i] = x
            self.wet[i] = x
            self.w = at + len(x)
        if self.live and (self.slot is not None or self.wanted is not None):
            self.q.put((at, x))
        if self.slot is not None and self.state["in"] and at - self.at > (DELAY_S - 0.6) * SR:      # it hangs: nobody waits for it
            self.out(self.at, "the chain does not answer")

    def read(self, at, n):
        with self.lock:
            i = self._span(at, n)
            self.r = at + n
            return self.wet[i].copy()

    def want(self, sound):
        """the channel's own setting of the chain"""
        kind = sound.get("chain") if sound.get("chain") in ("gateway",) else "off"
        g = sound.get("gateway") if isinstance(sound.get("gateway"), dict) else {}
        key = json.dumps([kind, g], sort_keys=True) if kind != "off" else "off"
        if key != self.made:
            self.made, self.fails, self.retry = key, 0, 0.0
            self.wanted = (kind, dict(g))
            self.q.put(None)

    def build(self, kind, g):
        if kind == "off":
            return None
        import gate_stream
        raw = {k: v for k, v in g.items() if k not in ("match_db", "load")}
        s = gate_stream.GateStream(raw, SR, float(g.get("match_db") or 0.0))
        with self.lock:                                  # what it would have heard: its filters are warm when it comes in
            past = self.dry[self._span(max(0, self.w - SR), min(SR, self.w))].copy()
        for a in range(0, len(past) - BLOCK + 1, BLOCK):
            s.process(past[a:a + BLOCK])
        return s

    def run(self):
        while True:
            it = self.q.get()
            try:
                if self.wanted is not None and (it is None or self.slot is None):
                    (kind, g), self.wanted = self.wanted, None
                    while not self.q.empty():
                        self.q.get_nowait()
                    self._seal()
                    self.slot = None
                    self.slot = self.build(kind, g)
                    self.kind = (kind, g)
                    self.begin = None
                    self.state.update(kind=kind, why="", since=time.time(), **{"in": False})
                    continue
                if it is None or self.slot is None:
                    continue
                self.work(*it)
            except Exception as e:  # noqa: BLE001   whatever the slot does, the dry copy airs
                self.out(it[0] if it else self.w, f"the chain failed: {type(e).__name__}: {e}"[:160])

    def _seal(self):
        """the chain's sound ends here and the dry copy takes over: joined over fifty milliseconds"""
        if self.slot is None or not self.state["in"]:
            return
        with self.lock:
            a = max(self.r, self.at - JOIN)
            if self.at > a:
                i, k = self._span(a, self.at - a), (np.arange(self.at - a) / JOIN).astype(np.float32)[:, None]
                self.wet[i] = self.wet[i] * (1 - k) + self.dry[i] * k

    def work(self, at, x):
        t, slot = time.perf_counter(), self.slot
        y = slot.process(x)
        if self.slot is not slot:                        # it was put out while it worked
            return
        n, took = len(x), time.perf_counter() - t
        self.state["load"] = round(0.95 * self.state["load"] + 0.05 * took / (n / SR), 3)
        at -= slot.latency
        if self.begin is None or at != self.at:
            self.begin = at + JOIN
        self.at = at + n
        bad = np.flatnonzero(~np.isfinite(y).all(1)) if not np.isfinite(y).all() else ()
        if len(bad):
            return self.out(at + int(bad[0]), "the chain gave no sound but numbers that are none")
        with self.lock:
            dry = self.dry[self._span(at, n)].copy()
        why = self.guard(at, y, dry)
        if why:
            return self.out(at + n - int(why[1] * SR), why[0])
        if self.trim:
            y = y * np.float32(10 ** (self.trim / 20))
        with self.lock:
            late, a = at + n <= self.r, max(0, self.r - at)       # what the air has taken already is not laid any more
            if not late:
                k = np.clip((np.arange(at, at + n) - self.begin) / JOIN, 0, 1).astype(np.float32)[:, None]
                self.wet[self._span(at + a, n - a)] = (dry + k * (y - dry) if k[0, 0] < 1 else y)[a:]
        if late:
            return self.out(at + n, "the chain does not keep up with the air")
        if not self.state["in"]:
            self.state.update(since=time.time(), why="", **{"in": True})
        if self.w - at > (DELAY_S - 0.6) * SR and self.q.qsize() > 4:
            self.out(at + n, "the chain does not keep up with the air")

    def guard(self, at, y, dry):
        """(words, how many seconds back it began), or None"""
        a, b = float(np.sqrt(np.mean(dry ** 2))), float(np.sqrt(np.mean(y ** 2)))
        n = len(y) / SR
        self.mute = self.mute + n if db(a) > -40 and db(b) < db(a) - 40 else 0
        if self.mute >= 0.5:
            return "the chain fell silent", self.mute + 0.2
        self.low = self.low + n if db(a) > -45 and abs(db(b) - db(a)) > 6 + (3 if self.slot.p.get("level") == "out" else 0) else 0
        if self.low >= 2.0:
            return "the chain's level left its place", min(self.low + 0.2, DELAY_S - 0.3)
        return None

    def out(self, bad, why):
        """the slot leaves: from the bad place on (and a fifth of a second before) the dry copy, joined over fifty milliseconds"""
        self.slot = None
        with self.lock:
            a = max(self.r, bad - int(0.2 * SR))
            if self.w > a:
                i = self._span(a, self.w - a)
                k = np.clip(np.arange(self.w - a) / JOIN, 0, 1).astype(np.float32)[:, None]
                was = np.nan_to_num(self.wet[i], nan=0, posinf=0, neginf=0)
                self.wet[i] = np.clip(was, -1, 1) * (1 - k) + self.dry[i] * k
        self.mute = self.low = 0
        self.fails += 1
        self.retry = time.monotonic() + CHAIN_REST_S
        self.state.update(why=why, since=time.time(), fails=self.fails, retry=round(time.time() + CHAIN_REST_S) if self.fails < 3 else None, **{"in": False})
        self.air.fault("chain", why)

    def joint(self):
        """at a joint a chain that rested is tried again, three times in all; then it waits for the owner"""
        if self.slot is None and self.wanted is None and self.state["kind"] != "off" and self.retry and self.fails < 3 and time.monotonic() > self.retry:
            self.retry = 0.0
            self.wanted = self.kind
            self.q.put(None)


# ------------------------------------------------------------------ the encoder
class Encoder:
    """One ffmpeg, never restarted between songs. Fed by its own thread out of the last seconds of sound; frames are numbered by the sound's own place, so
    one that died or stopped reading is replaced by another that begins a little before and gives the very next frame."""
    WARM = 8                                             # frames a new encoder is given ahead and that are dropped

    def __init__(self, air, kbps, on_frames):
        self.air, self.kbps, self.on_frames = air, kbps, on_frames
        self.hist, self.cond = collections.deque(), threading.Condition()
        self.head = 0                                    # frames of sound given to it
        self.owed = 0                                    # the next MP3 frame the world waits for
        self.moved, self.restarts, self.proc, self.stop = time.monotonic(), -1, None, False
        threading.Thread(target=self._run, daemon=True, name=f"enc{kbps}").start()

    def put(self, at, x):
        with self.cond:
            self.hist.append((at, x))
            self.head = at + len(x)
            while self.hist and self.head - self.hist[0][0] > 9 * SR:
                self.hist.popleft()
            self.cond.notify_all()

    def end(self):
        with self.cond:
            self.stop = True
            self.cond.notify_all()
        if self.proc:
            self.proc.kill()

    def watch(self):
        """asked every second: an encoder that owes more than two seconds is ended, and the next takes over"""
        if self.proc and self.head - self.owed * FRAME > 2 * SR and time.monotonic() - self.moved > 2:
            self.moved = time.monotonic()
            self.air.fault("encoder", f"{self.kbps} kbit/s took nothing for two seconds")
            self.proc.kill()

    def _run(self):
        while not self.stop:
            try:
                self._one()
            except OSError as e:
                self.air.fault("encoder", f"{type(e).__name__}: {e}"[:120])
            time.sleep(0.05)

    def _one(self):
        self.restarts += 1
        if self.restarts and self.moved is not None and time.monotonic() - self.moved < 2:
            self.air.fault("encoder", f"{self.kbps} kbit/s ended; another goes on from its frame")
        with self.cond:
            while not self.hist and not self.stop:
                self.cond.wait(1)
            first = max(self.owed - self.WARM, -(-self.hist[0][0] // FRAME))
        if first > self.owed:                             # it was gone longer than the sound is kept
            self.owed = first + self.WARM
        self.proc = p = subprocess.Popen(encoder(self.kbps), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=0)
        self.moved = time.monotonic()
        t = threading.Thread(target=self._read, args=(p, first), daemon=True, name="enc-out")
        t.start()
        at = first * FRAME
        try:
            while not self.stop and p.poll() is None:
                with self.cond:
                    while self.head <= at and not self.stop:
                        if not self.cond.wait(1) and p.poll() is not None:
                            return
                    todo = [(a, x) for a, x in self.hist if a + len(x) > at]
                for a, x in todo:
                    x = x[max(0, at - a):]
                    p.stdin.write(np.clip(x, -1, 1).astype("<f4").tobytes())
                    at = max(at, a) + len(x)
        except (OSError, ValueError):
            pass
        finally:
            for f in (p.kill, p.wait, p.stdin.close, lambda: t.join(2), p.stdout.close):
                try:
                    f()
                except (OSError, ValueError):
                    pass

    def _read(self, p, first):
        size, buf, n = 3 * self.kbps, b"", first
        while True:
            try:
                b = os.read(p.stdout.fileno(), 65536)
            except (OSError, ValueError):
                return
            if not b:
                return
            buf += b
            k = len(buf) // size
            if k < 8:                                    # a fifth of a second at a time: ten small messages a second for nothing cost each listener ten writes
                continue
            out, buf = buf[:k * size], buf[k * size:]
            drop = max(0, min(k, self.owed - n))
            n += k
            if drop < k:
                if not tw.frames_ok(out[drop * size:], size):
                    self.air.fault("encoder", "what came out is no sound of the station's shape")
                    p.kill()
                    return
                was, self.owed, self.moved = self.owed, n, time.monotonic()
                self.on_frames(self.kbps, was, out[drop * size:])


# ------------------------------------------------------------------ to the tower and to the feed
class Sink(threading.Thread):
    def __init__(self, air, name):
        super().__init__(daemon=True, name="sink-" + name)
        self.air, self.kind = air, name
        self.q, self.up = queue.Queue(maxsize=3000), False
        self.listeners, self.have = 0, None

    def give(self, msg):
        if self.up:
            try:
                self.q.put_nowait(msg)
            except queue.Full:
                self.up = False

    def run(self):
        while not self.air.over:
            try:
                self._line()
            except (OSError, ValueError, KeyError):
                pass
            self.up, self.listeners = False, 0
            time.sleep(0.4)

    def _line(self):
        j = rp.get_json(self.air.run_dir / f"{self.kind}.json")
        port = j.get("intake")
        if not port:
            return
        s = socket.create_connection(("127.0.0.1", int(port)), timeout=3)
        with s:
            s.settimeout(15)
            s.sendall((json.dumps({"token": self.air.token, "c": self.air.id, "v": tw.VERSION}) + "\n").encode())
            self.have = None
            threading.Thread(target=self._back, args=(s.makefile("rb"),), daemon=True).start()
            while not self.q.empty():
                self.q.get_nowait()
            for m in self.air.greeting():
                s.sendall(m)
            self.up = True
            up_list, piece, sent = None, None, 0
            while self.up:
                try:
                    s.sendall(self.q.get(timeout=0.05 if piece or self.have is None else 1))
                    if self.q.qsize():
                        continue
                except queue.Empty:
                    pass
                if self.have is None:
                    continue
                if self.air.standins is not up_list:     # the stand-ins it does not hold, beside the sound
                    up_list, todo = self.air.standins, [r for r in self.air.standins if r["id"] not in self.have]
                    piece, sent = None, 0
                if piece is None and todo:
                    piece, sent = todo.pop(0), 0
                if piece is not None:
                    with open(piece["path"], "rb") as f:
                        f.seek(sent)
                        b = f.read(65536)
                    if b:
                        s.sendall(tw.pack(b"R", piece["id"].encode() + sent.to_bytes(8, "big") + b))
                        sent += len(b)
                    if not b or sent >= piece["size"]:
                        piece = None

    def _back(self, f):
        try:
            for line in f:
                j = json.loads(line)
                self.listeners = int(j.get("listeners") or 0)
                self.have = set(j.get("have") or [])
                for h in j.get("heard") or []:
                    self.air.heard(self.kind, h)
        except (OSError, ValueError, TypeError):
            pass
        self.up = False


# ------------------------------------------------------------------ the air
class Air:
    channel, station = {}, {}

    def __init__(self, a):
        self.id, self.root = a.channel, Path(a.dir)
        self.dir, self.run_dir = self.root / "channels" / a.channel, self.root / "run"
        self.kit, self.outputs = Path(a.kit), Path(a.outputs)
        self.token = (self.run_dir / "token").read_text(encoding="ascii").strip()
        self.run_id, self.boot = secrets.token_hex(6), winx.boot_id()
        self.over, self.t0 = False, time.time()
        self.faults, self.fault_lock = collections.deque(maxlen=30), threading.Lock()
        self.log_left, self.log_lock, self.log_torn = collections.deque(), threading.Lock(), False
        self.fails, self.opened, self.spares, self.deck_lock, self.load_lock = 0, {}, [], threading.RLock(), threading.Lock()
        self.stage = threading.Event()
        self.done, self.bag = collections.OrderedDict(), []
        self.plan, self.plan_stamp, self.reserve, self.reserve_stamp, self.standins = [], None, [], None, []
        self.station, self.channel, self.conf_stamp, self.silence_s = {}, {}, None, 10.0
        self.gate_ = None
        self.now, self.cover_id, self.now_from = None, "", 0.0
        self.begins = collections.deque()                # taken by the air, not heard yet: three seconds of the delay
        self.known, self.beside, self.next_said, self.next_covers = {}, None, None, []      # HERESY 3590: what comes next, as the listeners' page is told of it: an item's airing and cover before it airs
        self.names, self.names_lock = [], threading.Lock()
        self.frames, self.under, self.mode, self.level = 0, 0, "", (-90.0, -90.0)
        self.over_n, self.over_db = 0, 0.0
        self.back = rp.ambience(30.0)
        self.resume()
        self.load()
        self.mixer, self.chain = Mixer(self), Chain(self)
        self.chain.want(self.channel.get("sound") or {})
        self.tail_sound = collections.deque(maxlen=48)
        self.sinks = [Sink(self, k) for k in ("tower", "feed")]
        self.raw = []
        self.needles = []                                # the windows of the room whose needles follow this air
        self.encoders = [Encoder(self, k, self.on_frames) for k in self.rates()]
        self.again = self.term = False
        self.short = False                               # whether what was picked last is no song (a jingle, an interlude)
        self.last_id, self.broke = "", None              # what was picked last, and why it was cut off, if it was: the host's words want to know (HERESY 3566)

    def hi(self):
        return (self.station.get("stream") or {}).get("mp3_192") is True

    def sent(self):
        """this channel goes to another station too: then no song made with an adapter or a merge of the IRA kind sounds on it"""
        s = self.channel.get("send")
        return isinstance(s, dict) and s.get("on") is True

    def rates(self):
        return [128] + ([192] if self.hi() or (self.sent() and self.channel["send"].get("kbps") != 128) else [])

    def streams(self):
        """the second stream comes and goes while the songs play on: nothing on the air is begun anew for it"""
        want, have = self.rates(), {e.kbps: e for e in self.encoders}
        if want != list(have):
            self.encoders = [have.get(k) or Encoder(self, k, self.on_frames) for k in want]
            for k, e in have.items():
                if k not in want:
                    e.end()

    # -- what is on disk
    def resume(self):
        """after a fall: what sounded last is not begun again"""
        j = rp.get_json(self.run_dir / f"{self.id}.json")
        for i in j.get("done") or []:
            self.done[i] = 1

    def load(self):
        """the settings, the plan and the stand-ins, read again when they changed"""
        with self.load_lock:
            self._load()

    def _load(self):
        st, ch = self.root / "station.json", self.dir / "channel.json"
        stamp = (rp._mtime(st), rp._mtime(ch))
        if stamp != self.conf_stamp:
            s, c = rp.get_json(st), rp.get_json(ch)
            if s or not self.station:
                self.station = s
            if c or not self.channel:
                self.channel = c
            self.conf_stamp = stamp
            self.silence_s = tw.number((self.channel.get("rules") or {}).get("silence_s"), 3, 10, 10)
            self.gate_ = rp.Gate(self.kit, self.outputs, None, rights=self.station.get("rights") or (), own_voices=self.station.get("own_voices") or (),
                                 titles=self.station.get("titles") if isinstance(self.station.get("titles"), dict) else None, vouched=self.station.get("vouched"))
            if hasattr(self, "encoders"):
                self.streams()
            if hasattr(self, "chain"):
                self.chain.want(self.channel.get("sound") or {})
                for m in (self.hello(), self.page()):
                    self.tell(m)
        p = self.dir / "plan.json"
        stamp = rp._mtime(p)
        if stamp != self.plan_stamp:
            j = rp.get_json(p)
            if isinstance(j.get("items"), list):         # a broken file changes nothing: the plan read before goes on
                with self.deck_lock:
                    self.plan = [i for i in j["items"] if isinstance(i, dict) and isinstance(i.get("id"), str) and i["id"]]
                self.stage.set()
            elif stamp is not None:
                self.fault("plan", "plan.json does not read: the plan read before goes on")
            self.plan_stamp = stamp
        p = self.dir / "reserve" / "reserve.json"
        stamp = rp._mtime(p)
        if stamp != self.reserve_stamp:
            j = rp.get_json(p)
            if isinstance(j.get("items"), list):
                self.reserve = [dict(r, air=rp.record(r.get("air"))) for r in j["items"] if isinstance(r, dict) and isinstance(r.get("file"), str) and rp.record(r.get("air"))
                                and re.fullmatch(r"[0-9a-f]{16}", str(r.get("mp3_id"))) and (self.dir / "reserve" / r["file"]).is_file()]
                self.bag = []
                with self.deck_lock:                     # a stand-in taken off while it stood ready does not go out after all
                    keep = {r["file"] for r in self.reserve}
                    for d in [d for d in self.spares if d.item.get("file") not in keep]:
                        self.spares.remove(d)
                        d.close()
                self.standins = self.standin_rows()
                if hasattr(self, "sinks"):
                    self.tell(self.standin_list())
                    for m in self.standin_covers():
                        self.tell(m)
            self.reserve_stamp = stamp

    # -- the line
    def left(self):
        return [i for i in self.plan if i["id"] not in self.done]

    def file_of(self, item):
        """(path, record) of an item, asked at the gate once more; an error's word otherwise"""
        if item.get("kind") == "standin":
            item["sendable"] = item.get("send") is True
            return self.dir / "reserve" / item["file"], item["air"]
        if item.get("file") and item.get("kind") in ("voice", "jingle"):
            p, rec = (self.dir / str(item["file"])).resolve(), rp.record(item.get("air"))
            if self.dir.resolve() not in p.parents:
                return None, "refused"
            item["sendable"] = True
            return (p, rec) if p.is_file() and rec else (None, "missing")
        take = str(item.get("take") or "")
        g = self.gate_.may(take, self.id, item.get("kind") or "song", sent=self.sent())
        item["sendable"] = g["ok"] and not {"adapters", "merge"} & set(g["warn"])
        if not g["ok"]:
            return None, "missing" if g["why"] in ("gone", "no_audio") else "refused: " + g["why"]
        d = self.outputs / take
        rec = rp.record(item["air"] if isinstance(item.get("air"), dict) else rp.get_json(d / "air.json"))
        p = rp.path_ok(d, (rec or {}).get("path") or "")
        if p is None or rec is None:
            return None, "missing" if p is None else "damaged"
        return p, rec

    def silent(self, i, why):
        """the host's words that are not said (HERESY 3566): the music goes on as if there were none. No fault: a missing word is no trouble of the air"""
        d = self.opened.pop(i["id"], None)
        if d is not None:
            d.close()
        if i["id"] not in self.done:
            self.done[i["id"]] = 1
            self.write_log({"id": i["id"], "title": i.get("title"), "kind": "voice", "class": "voice", "at": round(time.time(), 1), "how": why, "seconds": 0})

    def in_place(self, i):
        """whether the host's words still stand where they were written for: after that song, played to its end, before that one, and within their time"""
        t, nxt = time.time(), next((x for x in self.left() if x["id"] != i["id"]), None)
        if self.broke or (i.get("after") and i["after"] != self.last_id) or (i.get("before") and (nxt is None or nxt["id"] != i["before"])):
            return False
        return tw.number(i.get("from"), 0, 1e12, 0) <= t <= tw.number(i.get("until"), 0, 1e12, 1e12)

    def lost(self, item, why):
        if item["id"] in self.done:
            return
        if item.get("kind") == "voice":
            return self.silent(item, why)
        self.done[item["id"]] = 1
        self.fails += 1
        self.write_log({"id": item["id"], "take": item.get("take"), "title": item.get("title"), "kind": item.get("kind"), "class": item.get("class"),
                        "at": round(time.time(), 1), "how": why, "seconds": 0})
        self.fault(why.split(":")[0], item.get("title") or "")

    def stagehand(self):
        """The next three of the plan open and read ahead, and two stand-ins. In a thread of its own, and no lock is held while a disk is asked: one that
        hangs keeps only this thread, and the mixer plays what is open."""
        while not self.over:
            self.stage.wait(0.5)
            self.stage.clear()
            try:
                with self.deck_lock:
                    want = self.left()[:3]
                    ids = {i["id"] for i in want}
                    for k in [k for k in self.opened if k not in ids]:
                        self.opened.pop(k).close()
                    new = [i for i in want if i["id"] not in self.opened]
                for i in new:
                    try:
                        p, rec = self.file_of(i)
                    except Exception as e:  # noqa: BLE001   one item that cannot be asked about stops neither the next nor the stand-ins
                        p, rec = None, f"damaged: {type(e).__name__}"
                    with self.deck_lock:
                        if p is None:
                            self.lost(i, rec)
                            self.stage.set()
                        elif i["id"] not in self.done:
                            self.opened[i["id"]] = Deck(i, p, rec)
                while len(self.spares) < 2 and self.reserve:
                    d = self.stand_in()
                    if d is None:
                        break
                    with self.deck_lock:
                        self.spares.append(d)
                self.tell_next()
            except Exception as e:  # noqa: BLE001
                self.fault("stage", f"{type(e).__name__}: {e}"[:160])

    # -- what comes next, for the listeners' page (HERESY 3590)
    def ahead_of(self):
        """the next songs of the line, [(item, whether nothing but the owner's Next can keep it from sounding)]: what is mixed already, then the plan. Empty while the stand-ins play or
        the channel is on its way off: nothing is promised then"""
        if self.mixer.ending or self.mode in ("standins", "back") or (self.station.get("page") or {}).get("upcoming") is False:
            return []
        with self.names_lock:
            late = [self.beside] if self.names and self.beside else []             # its name goes out with its first frame, a moment from now
        with self.mixer.lock, self.deck_lock:
            mixed = [e["deck"].item for _, e in [*self.begins, *self.mixer.events]]
            left = self.left()
        rows, seen = [], set()
        for i, sure in [(i, True) for i in late + mixed] + [(i, False) for i in left]:
            if i.get("kind") == "song" and i.get("title") and i["id"] not in seen:
                seen.add(i["id"])
                rows.append((i, sure))
        return rows[:tw.NEXT_MAX + 3]

    def tell_next(self):
        """said when it changed. Each song is asked at the gate here too, as it will be before it airs: one that would not pass is not named"""
        if self.mixer.ending and self.again:
            return                                       # a newer air takes the line over in a moment: what is said stands
        rows, fresh = [], []
        for i, sure in self.ahead_of():
            if len(rows) == tw.NEXT_MAX:
                break
            if not sure and not self.gate_.may(str(i.get("take") or ""), self.id, "song", sent=self.sent())["ok"]:
                continue
            k = self.known.get(i["id"])
            if k is None:
                jpg = self.cover_of(i)
                k = self.known[i["id"]] = {"air": secrets.token_hex(8), "cover": secrets.token_hex(8) if jpg else ""}
                if jpg:
                    k["msg"] = tw.pack(b"C", k["cover"].encode() + jpg)
                    fresh.append(k["msg"])
            rows.append({"id": k["air"], "title": i["title"], "style": i.get("style"), "mood": i.get("mood"), "cover": k["cover"], "sure": sure})
        here = {r["id"] for r in rows}
        for x in [x for x, k in self.known.items() if k["air"] not in here and "msg" in k]:
            self.known[x].pop("msg")                     # the picture itself is kept only while it stands in the list
        while len(self.known) > 60:
            del self.known[next(iter(self.known))]
        m = tw.pack_json(b"U", rows)
        if m != self.next_said:
            self.next_covers = [k["msg"] for k in self.known.values() if "msg" in k]
            self.next_said = m
            for x in (*fresh, m):
                self.tell(x)

    def stand_in(self):
        for _ in range(len(self.reserve)):
            if not self.bag:
                self.bag = list(self.reserve)
                random.SystemRandom().shuffle(self.bag)
                last = getattr(self, "last_stand", None)
                if len(self.bag) > 1 and self.bag[-1].get("take") == last:
                    self.bag.insert(0, self.bag.pop())
            r = self.bag.pop()
            if (self.dir / "reserve" / r["file"]).is_file():
                self.last_stand = r.get("take")
                return Deck(dict(r, id=secrets.token_hex(6), kind="standin", sendable=r.get("send") is True, **{"class": "standin"}), self.dir / "reserve" / r["file"], r["air"])
        return None

    def quiet_minute(self):
        """nothing at all to play: half a minute of numbers, again and again"""
        return Deck.still(self.back)

    def has_ready(self):
        with self.deck_lock:
            self.stage.set()
            return any(d.ready() and not d.failed() for d in list(self.opened.values()) + self.spares)

    def next_deck(self, low, fits=None):
        """the mixer asks for the next that is ready; None: wait, there is time. fits: only when the next of the plan is so, else None. Asks no disk."""
        with self.deck_lock:
            self.stage.set()
            for i in self.left()[:4]:
                if self.short and i.get("kind") in ("jingle", "interlude") and not i.get("mine"):      # the song between the two was passed over or broke: the second goes too
                    self.done[i["id"]] = 1
                    if i["id"] in self.opened:
                        self.opened.pop(i["id"]).close()
                    continue
                d = self.opened.get(i["id"])
                if i.get("kind") == "voice" and fits is None:
                    if not self.in_place(i):
                        self.silent(i, "dropped")
                        continue
                    if (d is not None and d.ended and d.why) or (low and (d is None or not d.ready())):      # a broken or a slow file of his is not waited for
                        self.silent(i, (d.why if d is not None else "") or "stalled")
                        continue
                    n = self.opened.get(i.get("before"))         # the song he names is open and sounds, or he does not name it
                    if i.get("before") and (n is None or not n.ready()):
                        if low:
                            self.silent(i, "dropped")
                            continue
                        return None
                if d is not None and d.failed():
                    self.opened.pop(i["id"]).close()
                    self.lost(i, d.why)
                    continue
                ok = d is not None and (d.ready() or (low and d.have >= SR))
                if fits is not None:
                    if not ok or not fits(d):
                        return None
                elif self.fails >= 3:                    # three running: a stand-in first, then the plan again
                    break
                if ok:
                    self.done[i["id"]] = 1
                    self.mode, self.short, self.last_id = "plan", i.get("kind") in ("jingle", "interlude"), i["id"]
                    return self.opened.pop(i["id"])
                if not low:
                    return None
                if d is not None:                        # its disk hangs, and the ring runs low
                    self.opened.pop(i["id"]).close()
                    self.lost(i, "stalled")
                break
            if fits is not None:
                return None
            for d in list(self.spares):
                if d.failed():
                    self.spares.remove(d)
                    d.close()
                elif d.ready() or (low and d.have >= SR):
                    self.spares.remove(d)
                    self.fails, self.mode, self.short, self.last_id = 0, "standins", False, ""
                    return d
            if self.reserve and not low:
                return None
            self.fails, self.mode = 0, "back"
            return self.quiet_minute()

    def unplayed(self, d):
        """mixed ahead and never aired (the owner pressed Next): it goes back to its place"""
        with self.deck_lock:
            self.done.pop(d.item["id"], None)
            self.short, self.last_id = (self.now or {}).get("kind") in ("jingle", "interlude"), (self.now or {}).get("id") or ""
        self.stage.set()

    # -- what begins on the air
    def began(self, frame, e):
        """an item's first sample goes to the encoder: the public name of it, and the end of the one before"""
        d = e["deck"]
        it, t = d.item, time.time()
        if d.over:                                       # words over a song: the song keeps its name
            return self.write_log({"id": it["id"], "title": it.get("title"), "kind": it["kind"], "class": it.get("class"), "at": round(t, 1),
                                   "seconds": round(d.total / SR, 1), "how": "over"})
        self.finish(e.get("why_before") or "whole")
        if not d.why:
            self.fails = 0
        known = self.known.get(it["id"]) or {"air": secrets.token_hex(8), "cover": ""}      # the airing the page was told of, when it was
        self.now = {"id": it["id"], "air": known["air"], "take": it.get("take") or "", "title": it.get("title") or "", "kind": it["kind"],
                    "class": it.get("class") or "", "why": it.get("why"), "at": t, "seconds": round(d.total / SR, 1), "from": self.heads(),
                    "model": rp.public_model(it.get("model"), self.kit) if it.get("model") else "", "craft": it.get("craft")}
        self.now_from = time.monotonic()                  # how long it sounds is no business of the clock on the wall
        self.chain.joint()
        msgs, cid = [], ""
        jpg = self.cover_of(it)
        if jpg:
            cid = known["cover"] or secrets.token_hex(8)
            msgs.append(tw.pack(b"C", cid.encode() + jpg))
        page = self.station.get("page") or {}
        kind = {"standin": "song", "back": "voice", "interlude": "jingle"}.get(it["kind"], it["kind"])      # to the public an interlude is no song: the channel's name stands there
        v = d if it["kind"] == "voice" else e.get("voice")      # the host: alone, or over this song's first seconds
        host = {"host": v.item.get("title") or "", **({"host_s": round((v.start - d.start + v.total) / SR, 1)} if v is not d else {})} if v is not None else {}
        msgs.append(tw.pack_json(b"N", {"id": self.now["air"], "kind": kind, "title": it.get("title") or "", "seconds": round(d.next_at / SR, 1), "frame": frame, **host,
                                        "model": rp.public_model(it.get("model"), self.kit) if it.get("model") else "", "craft": it.get("craft"), "style": it.get("style"), "mood": it.get("mood"),
                                        "cover": cid, "send": it["kind"] == "back" or it.get("sendable") is True, "words": it.get("words") or "" if page.get("words") is True else "", "wave": it.get("wave") or "",
                                        "style_line": it.get("style_line") or "" if page.get("style") is True else ""}))
        with self.names_lock:
            self.names.append((frame, msgs))
            self.beside = it
        self.trim()

    def trim(self):
        """what passed the ceiling behind the chain lowers the chain for the next song; a clean song gives a quarter of a decibel back"""
        if self.over_n and self.chain.state["in"]:
            self.chain.trim = round(max(-6.0, self.chain.trim - self.over_db - 0.1), 2)
        elif self.chain.trim < 0:
            self.chain.trim = round(min(0.0, self.chain.trim + 0.25), 2)
        self.over_n, self.over_db = 0, 0.0

    def finish(self, how):
        n = self.now
        if n is None:
            return
        self.now = None
        self.write_log({"id": n["id"], "air": n["air"], "take": n["take"], "title": n["title"], "kind": n["kind"], "class": n["class"], "why": n["why"],
                        "at": round(n["at"], 1), "seconds": round(time.monotonic() - self.now_from, 1), "how": how, "from": n["from"], "to": self.heads(), "over": self.over_n})

    def heads(self):
        return {s.kind: s.listeners for s in self.sinks if s.up} if hasattr(self, "sinks") else {}

    def cover_of(self, it):
        c = str(it.get("cover") or "")
        if not c or "/" in c or "\\" in c or c.startswith("."):
            return b""
        for d in (self.root / "covers", self.dir / "reserve"):
            try:
                b = (d / c).read_bytes()
                if len(b) <= 400_000 and b[:3] == b"\xff\xd8\xff":
                    return b
            except OSError:
                pass
        return b""

    # -- out to the world
    def on_frames(self, kbps, first, data):
        """from an encoder's own thread: whole frames, numbered"""
        size = 3 * kbps
        n = len(data) // size
        if kbps == 128:
            self.frames = first + n
            with self.names_lock:
                due = [x for x in self.names if x[0] < first + n]
                self.names = [x for x in self.names if x[0] >= first + n]
            for f, msgs in due:                          # the name goes out right before its own first frame
                k = max(0, min(n, f - first))
                if k:
                    self._sound(kbps, first, data[:k * size])
                    first, data, n = first + k, data[k * size:], n - k
                for m in msgs:
                    self.tell(m)
                self.said_now = msgs
            for q in list(self.raw):
                try:
                    q.put_nowait(data)
                except queue.Full:
                    pass
        if n:
            self._sound(kbps, first, data)

    def _sound(self, kbps, first, data):
        m = tw.pack_sound(kbps, first, data)
        if kbps == 128:
            self.tail_sound.append(m)
        self.tell(m)

    def tell(self, m):
        for s in self.sinks:
            s.give(m)

    def hello(self):
        c = self.channel
        return tw.pack_json(b"H", {"run": self.run_id, "name": c.get("name"), "line": c.get("line"), "genre": c.get("genre"), "colour": c.get("colour"), "hi": self.hi(), "fish": c.get("fish") is True})

    def page(self):
        p = self.station.get("page") or {}
        return tw.pack_json(b"P", {"name": self.station.get("name"), "theme": p.get("theme"), "credit": p.get("credit"), "ai_line": p.get("ai_line"),
                                   "hearts": p.get("hearts"), "words": p.get("words") is True, "style": p.get("style") is True, "upcoming": p.get("upcoming") is not False, "donate": p.get("donate"), "fish": p.get("fish"), "contact": p.get("contact"), "schedule": p.get("schedule"),
                                   "listed": p.get("listed"), "count": p.get("count"), "counter": p.get("counter"), "order": self.station.get("order")})

    def standin_rows(self):
        out = []
        for r in self.reserve + [{"mp3": "back.mp3", "kind": "back", "title": ""}]:
            p = (self.root if r.get("kind") == "back" else self.dir / "reserve") / str(r.get("mp3"))
            sid = r.get("mp3_id") or rp.get_json(self.root / "back.json").get("id")
            if sid and p.is_file():
                out.append({"id": sid, "path": str(p), "size": p.stat().st_size, "title": r.get("title") or "", "seconds": round(p.stat().st_size / 16000, 1),
                            "model": rp.public_model(r["model"], self.kit) if r.get("model") else "", "craft": r.get("craft"), "style": r.get("style"), "mood": r.get("mood"), "wave": r.get("wave") or "", "cover": r.get("cover_id") or "", "kind": r.get("kind") or "song",
                            "send": r.get("kind") == "back" or r.get("send") is True})
        return out

    def standin_list(self):
        rows = [{k: v for k, v in r.items() if k != "path"} for r in self.standins]
        try:
            return tw.pack_json(b"L", rows)
        except ValueError:                                   # very long names: the shapes stay at home, the stand-ins do not
            return tw.pack_json(b"L", [dict(r, wave="") for r in rows])

    def standin_covers(self):
        out = []
        for r in self.reserve:
            if r.get("cover_id"):
                b = self.cover_of(r)
                if b:
                    out.append(tw.pack(b"C", r["cover_id"].encode() + b))
        return out

    def greeting(self):
        past = [b"s" + m[1:] for m in list(self.tail_sound)]
        return [self.hello(), self.page(), self.standin_list()] + self.standin_covers() + list(getattr(self, "said_now", [])) + self.next_covers + ([self.next_said] if self.next_said else []) + past

    def heard(self, src, h):
        self.write_log(dict({k: h.get(k) for k in ("start", "end", "of", "kept", "nets", "hearts", "love_nets")}, heard=h.get("id"), src=src))

    # -- the log
    def write_log(self, row):
        with self.log_lock:
            self.log_left.append(row)
            while len(self.log_left) > 5000:
                self.log_left.popleft()

    def flush_log(self):
        with self.log_lock:
            if not self.log_left:
                return
            p = self.dir / "air" / (time.strftime("%Y-%m-%d") + ".jsonl")
            try:                                         # a full disk: the lines wait in memory, the air goes on
                p.parent.mkdir(parents=True, exist_ok=True)
                with open(p, "a", encoding="utf-8", errors="replace") as f:
                    if self.log_torn:                    # the last attempt may have left half a line: it ends here, and the lines come whole again
                        f.write("\n")
                    f.write("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in self.log_left))
                self.log_left.clear()
                self.log_torn = False
            except OSError as e:
                self.log_torn = True
                self.fault("disk", f"the log waits in memory: {e.strerror}")

    def fault(self, what, words="", d=None):
        with self.fault_lock:
            if self.faults and self.faults[-1]["what"] == what and self.faults[-1]["say"] == words:
                self.faults[-1].update(at=round(time.time(), 1), n=self.faults[-1]["n"] + 1)
                return
            self.faults.append({"at": round(time.time(), 1), "what": what, "say": words, "n": 1})
        tw.log_line(f"[air {self.id}] {time.strftime('%H:%M:%S')} {what}: {words}")

    # -- orders
    def order(self, j):
        op = j.get("op")
        if op == "status":
            return self.status()
        if op == "plan":
            self.plan_stamp = self.reserve_stamp = self.conf_stamp = None
            self.load()
            return {"ok": True}
        if op == "chain":
            self.conf_stamp = None
            self.load()
            if j.get("again"):
                self.chain.made = None
                self.chain.want(self.channel.get("sound") or {})
            return {"ok": True, "chain": self.chain.state}
        if op == "skip":
            self.plan_stamp = None
            self.load()
            self.mixer.cut(str(j.get("why") or "skipped")[:40])
            return {"ok": True}
        if op == "stop":
            self.again = j.get("again") is True          # it comes back at once, a newer one of its kind: the channel stays, its listeners too
            if j.get("how") == "now":
                self.mixer.ending = True
                self.mixer.cut("off")
            else:
                self.mixer.ending = True
            return {"ok": True}
        return {"error": "unknown order"}

    def serve(self):
        srv = socket.create_server(("127.0.0.1", 0), backlog=8)
        self.port = srv.getsockname()[1]

        def one(s):
            try:
                s.settimeout(10)
                f = s.makefile("rwb")
                j = json.loads(f.readline(65536))
                if not isinstance(j, dict) or not hmac.compare_digest(str(j.get("token")), self.token):
                    return
                if j.get("op") == "listen":              # the owner's own ears: the stream as it leaves the encoder
                    q = queue.Queue(maxsize=400)
                    for m in list(self.tail_sound)[-12:]:
                        q.put(m[15:])
                    self.raw.append(q)
                    try:
                        while not self.over:
                            s.sendall(q.get(timeout=20))
                    finally:
                        self.raw.remove(q)
                    return
                if j.get("op") == "levels":              # what the ears get now, a line a block: [left, right, peak] in dBFS
                    q = queue.Queue(maxsize=64)
                    self.needles.append(q)
                    try:
                        while not self.over:
                            s.sendall((json.dumps(q.get(timeout=20)) + "\n").encode())
                    finally:
                        self.needles.remove(q)
                    return
                f.write((json.dumps(self.order(j), ensure_ascii=False) + "\n").encode("utf-8"))
                f.flush()
            except (OSError, ValueError, queue.Empty):
                pass
            finally:
                s.close()

        def loop():
            while True:
                try:
                    s, _ = srv.accept()
                    threading.Thread(target=one, args=(s,), daemon=True).start()
                except (OSError, RuntimeError):          # no more files or threads for a moment: the orders' door stays
                    time.sleep(0.2)
        threading.Thread(target=loop, daemon=True, name="orders").start()

    def status(self):
        n = self.now
        m = self.mixer
        ring = [e[1]["deck"].item for e in list(m.events)]
        return {"kind": "air", "channel": self.id, "pid": os.getpid(), "parent": os.getppid(), "boot": self.boot, "beat": self.frames, "port": self.port, "since": self.t0, "run": self.run_id,
                "now": dict(n, pos=round(time.monotonic() - self.now_from, 1)) if n else None, "soon": [i["id"] for i in ring],
                "coming": [i for i in self.opened], "left": len(self.left()), "mode": self.mode, "ahead": round(m.ahead(), 1),
                "delay": DELAY_S, "chain": dict(self.chain.state, trim=self.chain.trim), "encoder": {str(e.kbps): e.restarts for e in self.encoders},
                "under": self.under, "level": self.level, "listeners": self.heads(), "faults": list(self.faults)[-12:], "standins": len(self.reserve),
                "log_waits": len(self.log_left), "ending": m.ending, "code": CODE, "done": [i for i in list(self.done)[-60:] if i not in {r["id"] for r in ring}]}

    def keep(self):
        """once a second: the beat, the files that changed, the log, the encoders"""
        while not self.over:
            t = time.monotonic()
            for f in (self.load, self.flush_log, *(e.watch for e in self.encoders)):
                try:
                    f()
                except Exception as e:  # noqa: BLE001
                    self.fault("keep", f"{type(e).__name__}: {e}"[:160])
            while len(self.done) > 400:
                self.done.popitem(last=False)
            try:
                rp.put_json(self.run_dir / f"{self.id}.json", self.status(), 0o600)
            except OSError as e:
                self.fault("disk", f"the beat could not be written: {e.strerror}")
            except Exception as e:  # noqa: BLE001   without this thread the air would play its last plan out and never hear of another
                self.fault("keep", f"{type(e).__name__}: {e}"[:160])
            time.sleep(max(0.05, 1 - (time.monotonic() - t)))

    # -- the clock
    def ceiling(self, x):
        p = float(np.max(np.abs(x)))
        if p > 0.7:                                       # only what comes near is looked at four times finer
            y = np.abs(signal.resample_poly(x, 4, 1, axis=0))
            n = int((y > 10 ** ((rp.CEILING_DBTP + 0.1) / 20)).sum())
            if n:
                self.over_n += n
                self.over_db = max(self.over_db, db(y.max()) - rp.CEILING_DBTP)
        r = float(np.sqrt(np.mean(x ** 2)))
        self.level = (round(db(r), 1), round(db(p), 1))
        if self.needles:                                  # the room's needles: left, right, the peak, some twelve times a second
            m = [round(max(-90.0, db(float(v))), 1) for v in (*np.sqrt(np.mean(x ** 2, axis=0)), p)]
            for q in list(self.needles):
                try:
                    q.put_nowait(m)
                except queue.Full:
                    pass

    def run(self):
        self.serve()
        self.stage.set()
        threading.Thread(target=self.stagehand, daemon=True, name="stage").start()
        self.mixer.start()
        self.chain.start()
        for s in self.sinks:
            s.start()
        threading.Thread(target=self.keep, daemon=True, name="keep").start()
        t = time.monotonic()
        while self.mixer.ahead() < min(6.0, AHEAD_S - 1) and time.monotonic() - t < 15:
            time.sleep(0.02)
        late = int(DELAY_S * SR) // BLOCK * BLOCK
        begins = self.begins
        t0, k, pos = time.monotonic() - DELAY_S - 1.0, 0, 0          # the delay line is filled at once, not in three seconds of silence
        while True:
            if self.term:                                # asked to end by the keeper or the system: what sounded is written down, whole or not
                self.finish("off")
                self.flush_log()
                return 0
            due = t0 + k * BLOCK / SR
            now = time.monotonic()
            if due > now:
                time.sleep(due - now)
            elif now - due > 2.5 and k * BLOCK > late + SR:    # the machine slept, or stood still: from here on, not in a rush
                self.fault("clock", f"{now - due:.1f} s behind: the air goes on from now")
                t0 += now - due
            if not self.mixer.ended:
                with self.mixer.lock:                    # so that what is taken is at no moment in neither of the two rows
                    pos, x, miss, ev = self.mixer.read(BLOCK)
                    begins.extend(ev)
                if miss and k * BLOCK > late:
                    self.under += miss
                    self.fault("underrun", "the ring was empty")
            else:
                pos, x = pos + BLOCK, np.zeros((BLOCK, 2), np.float32)
            self.chain.live = now - due < 0.5
            self.chain.write(pos, x)
            k += 1
            at = pos - late
            if at < 0:
                continue
            y = self.chain.read(at, BLOCK)
            while begins and begins[0][0] < at + BLOCK:
                f, e = begins.popleft()
                # LAME's own delay: the frame in which this sample is heard is one later than the frame it was given in
                self.began(f // FRAME + 1, e)
            self.ceiling(y)
            for e in self.encoders:
                e.put(at, y)
            if self.mixer.ended and at > self.mixer.pos + SR:
                break
        self.finish("off")
        time.sleep(0.5)
        if not self.again:
            self.tell(tw.pack(b"X", b""))
        self.over = True                                 # and no line is opened anew
        self.flush_log()
        time.sleep(1.0)
        for e in self.encoders:
            e.end()
        rp.put_json(self.run_dir / f"{self.id}.json", dict(self.status(), ended=True, now=None), 0o600)
        return 0


def main(argv):
    p = argparse.ArgumentParser(description="the air of one channel of the Radio")
    p.add_argument("--dir", required=True)
    p.add_argument("--channel", required=True)
    p.add_argument("--kit", required=True)
    p.add_argument("--outputs", required=True)
    a = p.parse_args(argv)
    if not rp.CHANNEL_ID.fullmatch(a.channel):
        p.error("this is no channel's id")
    try:
        import signal as sig
        sig.signal(sig.SIGTERM, lambda *_: os._exit(0))
    except (ValueError, AttributeError):
        pass
    sys.setswitchinterval(0.002)
    air = Air(a)

    def end(*_):
        air.term = True
        threading.Timer(1.5, os._exit, (0,)).start()
    try:
        sig.signal(sig.SIGTERM, end)
    except (NameError, ValueError, AttributeError):
        pass
    r = air.run()
    sys.stderr.flush()
    os._exit(r)


if __name__ == "__main__":
    main(sys.argv[1:])
