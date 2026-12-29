"""HERESY 3519 · the owner's ear before the air (Viktor 26.12.2026: «the gatekeeper's ear»), and the interludes cut from his instrumentals.

    places(folder, air, timing, req)       where a hurried ear jumps: the beginning, the first word, the chorus, the strongest place, the end (seconds of the file)
    joint(a, b, before, after, sound)      the last seconds of one song and the first of the next as a WAV, by the very mixer of the air and through the channel's chain
    interlude(folder, air, req, timing)    half a minute to a minute of music alone, from a bar line to a bar line → the record it airs by, or ValueError in words

Nothing here is on the air and nothing is written but what is given back. The room plays it into the headphones the owner chose."""
import io
import math
import re
import time
from pathlib import Path

import radio_prep as rp

PIECE_S = (30.0, 60.0)                                   # an interlude's length (his word: half a minute to a minute)
WHOLE_S = (12.0, 75.0)                                   # a take this short goes as it is
OUT_S = 3.5                                              # its last note goes down under the song that enters on the bar


def _rows(timing, guessed=False):
    """the sung lines somebody measured; guessed: also those whose place is only supposed"""
    rows = rp.get_json(timing).get("rows") if timing else None
    num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)          # noqa: E731
    return [r for r in rows or [] if isinstance(r, dict) and num(r.get("start")) and num(r.get("end")) and (guessed or not r.get("guessed"))]


def _key(s):
    return re.sub(r"[\W_]+", "", str(s or "").lower())


def places(folder, air, timing=None, req=None):
    """[{"name", "at"}] in seconds of the file, in their order; what nobody measured is left out"""
    out = [{"name": "beginning", "at": air["cue_in"]}]
    rows, words = _rows(timing), str((req or {}).get("lyrics") or "")
    if rows:
        out.append({"name": "first word", "at": max(air["cue_in"], rows[0]["start"] - 1.0)})
        m = re.search(r"(?im)^\s*\[\s*(?:final\s+|post-?)?(?:chorus|hook|refrain|drop)\b[^\]]*\]\s*\n+\s*([^\[\n][^\n]*)", words)
        k = _key(m.group(1)) if m else ""
        hit = next((r for r in rows if k and _key(r.get("text"))[:24] == k[:24]), None)
        if hit:
            out.append({"name": "chorus", "at": max(air["cue_in"], hit["start"] - 1.0)})
    at = strongest(folder, air)
    if at is not None:
        out.append({"name": "strongest", "at": at})
    out.append({"name": "end", "at": max(air["cue_in"], min(air["cue_out"], air["next_at"]) - 15.0)})
    return [dict(p, at=round(p["at"], 1)) for p in sorted(out, key=lambda p: p["at"])]


def _levels(folder, air, step=0.5):
    """the level of the song by half seconds, dB, read once through at little cost → (levels, the second of the file the first stands at)"""
    import numpy as np
    import soundfile as sf
    p = rp.path_ok(Path(folder), air.get("path") or "")
    if p is None:
        raise FileNotFoundError("the take has no sound")
    out = []
    with sf.SoundFile(str(p)) as f:
        f.seek(int(air["cue_in"] * f.samplerate))
        n, left = int(step * f.samplerate), int((air["cue_out"] - air["cue_in"]) / step)
        while left > 0:
            x = f.read(n, dtype="float32", always_2d=True)
            if not len(x):
                break
            out.append(float(np.mean(x ** 2)))
            left -= 1
    return 10 * np.log10(np.maximum(out, 1e-12)), air["cue_in"]


def strongest(folder, air):
    """where the loudest eight seconds begin: the chorus, when nobody measured the words"""
    import numpy as np
    try:
        y, a = _levels(folder, air)
    except (OSError, RuntimeError):
        return None
    if len(y) < 40:
        return None
    p = np.convolve(10 ** (y / 10), np.ones(16) / 16, "valid")
    top = np.flatnonzero(p >= p.max() * 10 ** -0.05)                      # half a decibel under the top: the first of them, so that the ear hears it come
    return a + float(top[0]) * 0.5


# ------------------------------------------------------------------ the joint
class _Line:
    """what the mixer asks of an air: two songs and then nothing"""

    def __init__(self, decks):
        self.decks, self.silence_s, self.faults = list(decks), 10.0, []

    def next_deck(self, low, fits=None):
        import onair
        t = time.monotonic()
        if not self.decks:
            import numpy as np
            return onair.Deck.still(np.zeros((onair.SR * 30, 2), np.float32)) if fits is None else None
        d = self.decks[0]
        while not d.ready() and time.monotonic() - t < 10:
            time.sleep(0.002)
        if fits is not None and not fits(d):
            return None
        return self.decks.pop(0)

    def has_ready(self):
        return False

    def fault(self, what, words="", d=None):
        self.faults.append(what)

    def unplayed(self, d):
        pass


def joint(a, b, before=12.0, after=12.0, sound=None, words=None):
    """(a WAV of 48 kHz and 16 bits, the second at which the next song enters). a, b: (path, record) of two songs; sound: the channel's own setting; words:
    (path, record, whether over the next song's beginning) of what the host says between them: then the second is his first (HERESY 3566)"""
    import numpy as np
    import soundfile as sf
    import onair
    (pa, ra), (pb, rb) = a, b
    end = rp.on_air(ra, ra["next_at"])
    start = rp.in_file(ra, max(0.0, end - before))
    ra = dict(ra, cue_in=start, cuts=[c for c in ra.get("cuts") or [] if c[0] > start])
    host = [onair.Deck({"id": "w", "kind": "voice", "over": words[2]}, words[0], words[1])] if words else []
    line = _Line([onair.Deck({"id": "a", "kind": "song"}, pa, ra)] + host + [onair.Deck({"id": "b", "kind": "song"}, pb, rb)])
    after += words[1]["cue_out"] if words else 0
    m = onair.Mixer(line)
    m.patient = 0
    enters, out, n = None, [], 0
    decks = list(line.decks)
    try:
        t = time.monotonic()
        while (enters is None or n < enters + after * onair.SR) and time.monotonic() - t < 30:
            if m.ahead() < onair.AHEAD_S - 0.2:
                if not m.step():
                    time.sleep(0.002)
                continue
            at, x, _, ev = m.read(onair.BLOCK)
            for f, e in ev:
                if e["deck"] is decks[1]:
                    enters = f
            out.append(x)
            n += len(x)
    finally:
        for d in decks + m.decks:
            d.close()
    if enters is None or line.faults:
        raise ValueError("this joint could not be played: " + ", ".join(line.faults or ["a disk is slow"]))
    x = np.concatenate(out)[:int(enters + after * onair.SR)]
    if (sound or {}).get("chain") == "gateway":
        import gate_stream
        g = sound.get("gateway") or {}
        x = gate_stream.through(x, onair.SR, {k: v for k, v in g.items() if k not in ("match_db", "load")}, float(g.get("match_db") or 0.0))
    f = io.BytesIO()
    sf.write(f, np.clip(x, -1, 1), onair.SR, format="WAV", subtype="PCM_16")
    return f.getvalue(), round(enters / onair.SR, 2)


def without_cuts(src, air, dst):
    """the whole file with its long silences taken out, as the air takes them out (24 bits)"""
    import numpy as np
    import soundfile as sf
    x, sr = sf.read(str(src), dtype="float32", always_2d=True)
    edges = [0.0] + [t for c in air["cuts"] for t in c] + [len(x) / sr]
    out = []
    for k in range(0, len(edges), 2):
        y = x[int(edges[k] * sr):int(edges[k + 1] * sr)].copy()
        out.append(rp.seam(y, 0, len(y), sr, k == 0, k + 2 == len(edges)))
    sf.write(str(dst), np.concatenate(out), sr, subtype="PCM_24", format="FLAC")


# ------------------------------------------------------------------ an interlude
def free(air, timing, inst):
    """the stretches of the file with music and nobody singing: [(from, to)]"""
    a, b = air["cue_in"], min(air["cue_out"], air["next_at"])
    busy = [(max(a, r["start"] - 0.6), r["end"] + 1.2) for r in _rows(timing, True)] if not inst else []
    if not inst and not busy:                              # sung, and nobody measured where: the ear alone could say
        return []
    busy += [tuple(h) for h in air.get("holes") or []]
    out, at = [], a
    for x, y in sorted(busy):
        if x > at:
            out.append((at, x))
        at = max(at, y)
    return [s for s in out + [(at, b)] if s[1] - s[0] >= 1]


def interlude(folder, air, req, timing=None, want=PIECE_S, given=None):
    """the record of a piece of the take, ready for the air. given: (from, to) by the owner's hand, in seconds of the file"""
    folder, inst = Path(folder), rp.words_of(req)["inst"]
    whole = rp.on_air(air, air["next_at"])
    if given is not None:
        a, b = float(given[0]), float(given[1])
        if not (air["cue_in"] - 0.05 <= a < b <= air["cue_out"] + 0.05 and 5 <= b - a <= 120):
            raise ValueError("a piece is five seconds to two minutes of the song's own sound")
        a = max(a, air["cue_in"])
        return _record(folder, air, a, min(b, air["cue_out"]), "hand")
    if inst and WHOLE_S[0] <= whole <= WHOLE_S[1]:
        return dict(air, piece="whole")
    spans = [s for s in free(air, timing, inst) if s[1] - s[0] >= want[0]]
    if not spans:
        raise ValueError(rp.SAY["sung"] if not inst else "there is no half minute of music without a break in it")
    import bargrid
    p = rp.path_ok(folder, air.get("path") or "")
    bars = [t for t in bargrid.grid(folder, p, req, keep=False).get("bars") or []]
    step = sorted(y - x for x, y in zip(bars, bars[1:]))[len(bars) // 2 - 1] if len(bars) > 8 else 0
    y, at0 = _levels(folder, air)
    import numpy as np
    level = lambda a, b: float(np.mean(y[max(0, int((a - at0) * 2)):max(1, int((b - at0) * 2))])) if len(y) else 0.0            # noqa: E731
    best = None
    if step:
        for i, a in enumerate(bars):
            for n in (32, 24, 16, 12, 8):                                    # whole phrases: a listener's foot knows four and eight
                if i + n >= len(bars) or not want[0] <= bars[i + n] - a <= want[1]:
                    continue
                b = bars[i + n]
                if not any(s - 0.05 <= a and b <= e + 0.05 for s, e in spans):
                    continue
                rise = level(a, a + 2 * step) - level(max(air["cue_in"], a - 2 * step), a) if a - air["cue_in"] > step else 3.0       # it begins where the music itself begins something
                even = float(np.std(y[max(0, int((a - at0) * 2)):max(1, int((b - at0) * 2))]))
                score = min(6.0, max(-3.0, rise)) + 0.5 * (level(a, b) - air["body"]) - 0.4 * even + (1.0 if n in (8, 16, 32) else 0.0)
                if best is None or score > best[0]:
                    best = (score, a, b)
    if best:
        return _record(folder, air, best[1], best[2], "bars")
    a, b = max(spans, key=lambda s: s[1] - s[0])                              # no beat to be heard (a bourdon, bells): from its beginning, and out softly
    return _record(folder, air, a, min(b, a + (want[0] + want[1]) / 2), "free")


def _record(folder, air, a, b, how):
    """the take's own record narrowed to a piece: the next song enters at b, the piece goes down under it; its loudness is its own"""
    import numpy as np
    import soundfile as sf
    from plenio_core.audio.loudness import measure as loud
    p = rp.path_ok(folder, air.get("path") or "")
    out = min(OUT_S, max(0.05, air["cue_out"] - b))
    with sf.SoundFile(str(p)) as f:
        f.seek(int(a * f.samplerate))
        x = f.read(int((b + out - a) * f.samplerate), dtype="float32", always_2d=True)[:, :2]
        sr = f.samplerate
    lufs = loud(x.T.astype(np.float64), sr, with_true_peak=False).integrated_lufs
    if lufs is None:
        raise ValueError("this piece is silent")
    tp = 20 * math.log10(rp.true_peak(x, sr) + 1e-12)
    natural = b >= min(air["next_at"], air["cue_out"]) - 0.1                    # it goes to the song's own end: that end stays as it is
    cuts = [c for c in air.get("cuts") or [] if a < c[0] and c[1] < b]
    rec = dict(air, cue_in=round(a, 3), cue_out=round(b + out, 3), next_at=round(b, 3), end="fade", fade=round(out, 3), voice_in=None, cuts=cuts,
               lufs=round(lufs, 2), tp=round(tp, 2), gain_db=rp.gain_for(lufs, tp), piece=how, silent=0.0, silent_all=0.0)
    return dict(rec, cue_out=air["cue_out"], next_at=air["next_at"], end=air["end"], fade=air["fade"]) if natural else rec
