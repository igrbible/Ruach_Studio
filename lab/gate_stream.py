"""HERESY 3519 · the Digital Gateway as a stream (heresy: radio/DESIGN.md §5.1): digital_gate.py's twin for the Radio's way out, block by block.

The characters, their curves, filters, defaults and ranges are digital_gate.py's own, by import. It differs only where a stream must: filter states go
from block to block; the curve looks 64 frames ahead; wow and flutter wander inside a small buffer whose mean stays zero, so nothing drifts in a week;
the vinyl's lows are folded to mono by a causal filter of the same magnitude; the noise comes from a filter and not from a whole song's length; the
level is matched once, when the setting is chosen (match()), and never while it plays. No true-peak hold: the air counts what passes the ceiling and
lowers its own trim for the next song.

    g = GateStream({"character": "tape", …}, 48000, match_db=-0.8);  y = g.process(x)      x, y (frames, 2) float32, y is g.latency frames late
    gate_stream.py match SETTINGS.json FILE [FILE…]   → {"match_db", "load"}: the gain that gives back the level it came with, on a minute of them;
                                                        load: the part of one core it takes"""
import json
import math
import os
import sys
import time

if __name__ == "__main__":
    for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ.setdefault(_k, "1")

import numpy as np
from scipy import signal

import digital_gate as dg

PAD = 64                                              # frames the curve looks ahead (its filters reach ten)
WOW_HZ, FLUT_HZ = 0.55, 6.3
SINC = 32                                             # the azimuth's fractional delay: taps, half of them its latency


class _Sos:
    """second-order sections that remember where they stood"""

    def __init__(self, sections, ch=2):
        self.s = np.array(sections, dtype=np.float64).reshape(-1, 6)
        self.z = np.zeros((len(self.s), 2, ch))

    def __call__(self, x):
        if not len(self.s):
            return x
        y, self.z = signal.sosfilt(self.s, x, axis=0, zi=self.z)
        return y


class _Pink:
    """pink noise from a filter (−3 dB an octave, unit RMS), two sides apart"""
    B, A = [0.049922035, -0.095993537, 0.050612699, -0.004408786], [1, -2.494956002, 2.017265875, -0.522189400]
    RMS = None

    def __init__(self, rng, ch):
        self.rng, self.ch, self.z = rng, ch, np.zeros((3, ch))
        if _Pink.RMS is None:
            t = signal.lfilter(self.B, self.A, np.random.default_rng(1).standard_normal(1 << 18))
            _Pink.RMS = float(np.sqrt(np.mean(t[4096:] ** 2)))
        self(8192)

    def __call__(self, n):
        y, self.z = signal.lfilter(self.B, self.A, self.rng.standard_normal((n, self.ch)), axis=0, zi=self.z)
        return y / self.RMS


def _level(make, n=1 << 17):
    y = make(n)
    return float(np.sqrt(np.mean(y[n // 8:] ** 2))) + 1e-30


class GateStream:
    def __init__(self, raw, sr=48000, match_db=0.0, channels=2):
        p = self.p = dg.settings(raw)
        self.sr, self.ch, ch = sr, channels, p["character"]
        self.rng = rng = np.random.default_rng(p["seed"])
        self.gain = 10 ** ((float(match_db) + p["trim_db"]) / 20)
        # the transport
        self.wander = int(math.ceil(p["wow"] / 100 * sr / (2 * math.pi * WOW_HZ) + p["flutter"] / 100 * sr / 20)) + 6 if p["wow"] > 0 or p["flutter"] > 0 else 0
        if self.wander:
            self.line = np.zeros((2 * self.wander + 4, channels))
            self.t, self.ph = 0, rng.uniform(0, 2 * math.pi, 2)
            band = signal.butter(2, [3, 20], btype="band", fs=sr, output="sos")
            self.fl = _Sos(band, 1)
            self.fl_k = 0.4 / (4 * _level(lambda n: signal.sosfilt(band, np.random.default_rng(2).standard_normal(n)), 1 << 18))
            self.lean, self.lz = math.exp(-1 / (2.0 * sr)), np.zeros(1)
        sp = dg.SPEEDS[p["speed"]]
        self.emph = _Sos([dg.bq("highshelf", 3000, sr, sp["emph"])] if ch == "tape" else [], channels)
        # the noise
        self.hiss = self.surface = None
        if p["grain_db"] > dg.OFF_DB:
            pink = _Pink(rng, channels)
            if ch == "vinyl":
                f = _Sos([dg.bq("lowpass", 6000, sr)], channels)
                self.surface = lambda n: f(pink(n))
                self.surf_k = 10 ** (p["grain_db"] / 20) / _level(self.surface)
            else:
                f = _Sos([dg.bq("highshelf", 4000, sr, 4.0)] if ch == "tape" else [], channels)
                self.hiss = lambda n: f(0.5 * pink(n) + 0.5 * rng.standard_normal((n, channels)) if ch in ("console", "transformer") else pink(n))
                self.hiss_k = 10 ** (p["grain_db"] / 20) / _level(self.hiss)
        self.sag = ch == "tube" and p["sag"] > 0
        self.env = np.zeros(1)
        self.lo = _Sos([dg.bq("lowpass", 120, sr)], channels) if ch == "transformer" else None
        self.drive = 10 ** (p["drive_db"] / 20)
        self.past = np.zeros((2 * PAD, channels * (2 if self.lo else 1)))
        # the character's tone, as digital_gate.process has it
        post = [dg.bq("highpass", 10, sr)]
        if ch == "tape":
            post += [dg.bq("highshelf", 3000, sr, -sp["emph"]), dg.bq("peak", sp["bump"], sr, 1.5, 1.0), dg.bq("peak", 2.3 * sp["bump"], sr, -0.7, 1.2),
                     dg.bq("highpass", 18, sr)] + ([dg.bq("lowpass", sp["top"], sr)] if sp["top"] < 0.45 * sr else [])
        elif ch == "console":
            post.append(dg.bq("lowshelf", 80, sr, 0.4))
        elif ch == "tube":
            post += [dg.bq("lowshelf", 100, sr, 0.5), dg.bq("highshelf", 9000, sr, -0.8)]
        elif ch == "transformer":
            post += [dg.bq("lowshelf", 60, sr, 0.8)] + ([dg.bq("lowpass", 21000, sr)] if 21000 < 0.45 * sr else [])
        else:
            post += [dg.bq("highpass", 20, sr)] + ([dg.bq("lowpass", 16000, sr)] if 16000 < 0.45 * sr else [])
        self.post = _Sos(post, channels)
        # zero-phase in the file: side − |H|² of its lows. A Butterworth's 1 − |low|² is |high|²: its high-pass twice, causal, takes the same away
        self.side = None
        if ch == "vinyl" and channels == 2 and p["mono_below_hz"] > 0:
            h = signal.butter(4, p["mono_below_hz"], btype="highpass", fs=sr, output="sos")
            self.side = _Sos(np.concatenate([h, h]), 1)
        self.crack = _Sos([dg.bq("highpass", 1000, sr)], channels) if ch == "vinyl" and p["crackle"] > 0 else None
        self.crack_tail = np.zeros((0, channels))
        self.rumble = None
        if ch == "vinyl" and p["rumble_db"] > dg.OFF_DB:
            f2 = _Sos([dg.bq("lowpass", 30, sr)] * 2, 1)
            self.rumble = lambda n: f2(rng.standard_normal((n, 1)))
            self.rum_k = 10 ** (p["rumble_db"] / 20) / _level(self.rumble, 1 << 18)
        self.azi = None
        if ch == "tape" and channels == 2 and p["azimuth_us"] > 0:
            d = p["azimuth_us"] * 1e-6 * sr
            k = np.arange(SINC) - SINC // 2 - d
            w = np.sinc(k) * np.kaiser(SINC + 1, 8)[:SINC]
            self.azi, self.azi_z, self.azi_l = w / w.sum(), np.zeros(SINC - 1), np.zeros(SINC // 2)
        self.cross = _Sos([dg.bq("highpass", 1000, sr)], channels) if channels == 2 and p["crosstalk_db"] > dg.OFF_DB else None
        self.latency = (self.wander + 2 if self.wander else 0) + PAD + (SINC // 2 if self.azi is not None else 0)
        self.dry = np.zeros((self.latency, channels)) if p["mix"] < 1 else None

    def _transport(self, x):
        n, p = len(x), self.p
        t = (self.t + np.arange(n)) / self.sr
        self.t += n
        w, f = 2 * math.pi * WOW_HZ, 2 * math.pi * FLUT_HZ
        # the place is the speed's integral: of the tones in closed form (a mean of zero), of the noise through a leak of two seconds
        off = -(p["wow"] / 100) * self.sr / w * np.cos(w * t + self.ph[0])
        if p["flutter"] > 0:
            off = off - (p["flutter"] / 100) * 0.6 * self.sr / f * np.cos(f * t + self.ph[1])
            nz = self.fl(self.rng.standard_normal((n, 1)))[:, 0] * self.fl_k * p["flutter"] / 100
            nz, self.lz = signal.lfilter([1], [1, -self.lean], nz, zi=self.lz)
            off = off + np.clip(nz, -3, 3)
        off = np.clip(off, -self.wander, self.wander)
        buf = np.concatenate([self.line, x])
        self.line = buf[-len(self.line):]
        return dg.read_at(buf, len(self.line) + np.arange(n) - self.wander - 2 + off)

    def _curve(self, y):
        """digital_gate.through, its look-ahead carried: the output is PAD frames late"""
        n, os_, ch = len(y), self.p["oversample"], self.p["character"]
        if self.lo is not None:
            y = np.concatenate([y, self.lo(y)], 1)
        seg = np.concatenate([self.past, y])
        self.past = seg[-2 * PAD:]
        u = signal.resample_poly(seg, os_, 1, axis=0) * self.drive
        v = dg.curve(u[:, :self.ch] - u[:, self.ch:], ch, u[:, self.ch:]) if self.lo is not None else dg.curve(u, ch)
        return signal.resample_poly(v / self.drive, 1, os_, axis=0)[PAD:PAD + n]

    def process(self, x):
        x = np.asarray(x, dtype=np.float64)
        n, p, y = len(x), self.p, x
        if self.wander:
            y = self._transport(y)
        y = self.emph(y)
        if self.hiss is not None:
            y = y + self.hiss(n) * self.hiss_k
        if self.sag:
            a = math.exp(-1 / (0.030 * self.sr))
            e, self.env = signal.lfilter([1 - a], [1, -a], np.mean((y * self.drive) ** 2, axis=1), zi=self.env)
            y = y * (1 / (1 + p["sag"] * np.maximum(0, np.sqrt(e + 1e-30) - 0.3)))[:, None]
        y = self.post(self._curve(y))
        if self.side is not None:
            m, s = (y[:, :1] + y[:, 1:]) / 2, self.side((y[:, :1] - y[:, 1:]) / 2)
            y = np.concatenate([m + s, m - s], 1)
        if self.surface is not None:
            y = y + self.surface(n) * self.surf_k
        if self.crack is not None:
            y = y + self._crackle(n)
        if self.rumble is not None:
            y = y + self.rumble(n) * self.rum_k
        if self.azi is not None:
            left = np.concatenate([self.azi_l, y[:, 0]])
            self.azi_l = left[-(SINC // 2):]
            right, self.azi_z = signal.lfilter(self.azi, [1], y[:, 1], zi=self.azi_z)
            y = np.stack([left[:n], right], 1)
        if self.cross is not None:
            y = y + 10 ** (p["crosstalk_db"] / 20) * self.cross(y)[:, ::-1]
        if self.ch == 2 and p["width"] != 1:
            m, s = (y[:, 0] + y[:, 1]) / 2, (y[:, 0] - y[:, 1]) / 2 * p["width"]
            y = np.stack([m + s, m - s], 1)
        if self.dry is not None:
            d = np.concatenate([self.dry, x])
            self.dry = d[-self.latency:]
            y = (1 - p["mix"]) * d[:n] + p["mix"] * y
        return (y * self.gain).astype(np.float32)

    def _crackle(self, n):
        cr = np.zeros((n + self.sr // 500, self.ch))
        cr[:len(self.crack_tail)] += self.crack_tail
        for i0 in self.rng.integers(0, n, self.rng.poisson(self.p["crackle"] * 30 * n / self.sr)):
            ln = int(self.rng.integers(self.sr // 5000 + 1, self.sr // 1000 + 2))
            b = 10 ** (self.rng.uniform(-52, -26) / 20) * np.exp(-np.arange(ln) / (ln / 3)) * self.rng.standard_normal(ln)
            if self.ch > 1 and self.rng.random() < 0.6:
                cr[i0:i0 + ln, int(self.rng.integers(0, self.ch))] += b
            else:
                cr[i0:i0 + ln] += b[:, None]
        self.crack_tail = cr[n:]
        return self.crack(cr[:n])


def through(x, sr, raw, match_db=0.0, block=4096):
    """a whole piece through the stream, its latency taken off (for measures and tests)"""
    g = GateStream(raw, sr, match_db, x.shape[1])
    y = np.concatenate([g.process(b) for b in _blocks(np.concatenate([x, np.zeros((g.latency, x.shape[1]))]), block)])
    return y[g.latency:g.latency + len(x)]


def _blocks(x, n):
    return (x[a:a + n] for a in range(0, len(x), n))


def match(x, sr, raw):
    """(the gain that gives the level back, the part of a core it took)"""
    from plenio_core.audio.loudness import measure
    raw = dict(raw or {}, trim_db=0.0)
    if raw.get("level") == "out":
        return 0.0, 0.0
    t = time.process_time()
    y = through(x, sr, raw)
    load = (time.process_time() - t) / (len(x) / sr)
    a, b = (measure(np.asarray(v, dtype=np.float64).T, sr, with_true_peak=False).integrated_lufs for v in (x, y))
    return (0.0 if a is None or b is None else round(max(-12.0, min(12.0, a - b)), 2)), round(load, 3)


def main(argv):
    if len(argv) < 3 or argv[0] != "match":
        print(__doc__, file=sys.stderr)
        return 2
    import soundfile as sf
    with open(argv[1], encoding="utf-8") as f:
        raw = json.load(f)
    each, parts = max(5.0, 60.0 / len(argv[2:])), []
    for path in argv[2:14]:
        with sf.SoundFile(path) as f:
            if f.samplerate != 48000:
                continue
            f.seek(max(0, min(int(f.frames * 0.35), f.frames - int(each * 48000))))
            y = f.read(int(each * 48000), dtype="float64", always_2d=True)
            parts.append(y[:, [0, -1]])
    if not parts:
        raise SystemExit("no file to match the level on")
    db, load = match(np.concatenate(parts), 48000, raw)
    print(json.dumps({"match_db": db, "load": load}))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
