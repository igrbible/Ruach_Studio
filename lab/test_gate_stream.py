"""HERESY 3519 · the Digital Gateway as a stream against digital_gate.py's whole file: the same colour within 0.5 dB in thirds of an octave, the same
level, no seam between blocks, no drift, no part of a second lost.   .venv/bin/python lab/test_gate_stream.py"""
import os
os.environ.setdefault("OMP_NUM_THREADS", "2")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "2")
import math
import sys
import numpy as np
from scipy import signal
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import digital_gate as dg
import gate_stream as gs
from plenio_core.audio.loudness import measure

SR = 48000


def song(seconds=24):
    """something with the shape of music: pink ground, chords, drums and quieter places, two sides unlike"""
    rng = np.random.default_rng(3)
    n = int(seconds * SR)
    t = np.arange(n) / SR
    x = np.stack([dg.pink(n, rng), dg.pink(n, rng)], 1) * 0.05
    for f, a in ((55, .15), (110, .12), (220.5, .1), (331, .08), (880, .04), (3520, .015)):
        x += (a * np.sin(2 * math.pi * f * t) * (0.6 + 0.4 * np.sin(2 * math.pi * 0.3 * t + f)))[:, None] * [1, 0.7]
    hit = np.zeros(n)
    hit[::SR // 2] = 1
    x += (signal.lfilter([1], [1, -0.9992], hit) * rng.standard_normal(n) * 0.25)[:, None]
    return x / np.max(np.abs(x)) * 0.7


def thirds(y):
    f, p = signal.welch(y, SR, nperseg=16384, axis=0)
    p = p.mean(1)
    out = []
    c = 31.5
    while c < 16000:
        k = (f >= c / 2 ** (1 / 6)) & (f < c * 2 ** (1 / 6))
        out.append((c, 10 * math.log10(p[k].mean() + 1e-20)))
        c *= 2 ** (1 / 3)
    return out


def check(ok, what):
    print(("  ok   " if ok else "  FAIL ") + what)
    check.bad += not ok


check.bad = 0
x = song()
for ch in dg.CHARS:
    raw = {"character": ch}
    if ch == "tape":
        raw["azimuth_us"] = 20.0
    whole, rep = dg.process(x, SR, raw)
    whole = whole * 10 ** (rep["lowered_db"] / 20)                   # the file's own peak hold is no part of the colour
    db, load = gs.match(x, SR, raw)
    y = gs.through(x, SR, raw, db)
    a, b = thirds(whole), thirds(y)
    worst = max(((abs(p - q), c) for (c, p), (_, q) in zip(a, b)))
    check(worst[0] < 0.5, f"{ch}: the same colour, the worst third {worst[0]:.2f} dB at {worst[1]:.0f} Hz; {load * 100:.0f} % of a core")
    check(load < 0.6, f"{ch}: light enough for the air")
    lu = [measure(np.asarray(v, float).T, SR, with_true_peak=False).integrated_lufs for v in (x, y)]
    check(abs(lu[0] - lu[1]) < 0.15, f"{ch}: as loud as it came ({lu[0]:.2f} and {lu[1]:.2f} LUFS)")
    # the latency it says is the latency it has: the lag of the best agreement of the envelopes' fine structure is zero
    k = signal.correlate(y[SR:SR * 5, 0], x[SR:SR * 5, 0], "full", "fft")
    lag = int(np.argmax(np.abs(k))) - (4 * SR - 1)
    check(abs(lag) <= 12, f"{ch}: laid on the dry copy (lag {lag} frames)")

quiet = {"character": "tape", "grain_db": -120.0, "wow": 0.0, "flutter": 0.0}
a = gs.through(x, SR, quiet, 0, 4096)
b = gs.through(x, SR, quiet, 0, 1000)
c = gs.through(x, SR, quiet, 0, len(x) + 999)
check(np.max(np.abs(a - b)) < 1e-6 and np.max(np.abs(a - c)) < 1e-6, f"blocks of any size give the same sound (difference {np.max(np.abs(a - b)):.1e})")
g2 = gs.GateStream({"character": "vinyl", "wow": 1.0, "flutter": 0.5, "grain_db": -120, "crackle": 0, "rumble_db": -120, "drive_db": -6}, SR)
g2.t = int(7 * 86400 * SR)                                           # a week on the air
tone = np.repeat(np.sin(2 * math.pi * 1000 * np.arange(4096 * 60) / SR)[:, None], 2, 1) * 0.1
y = np.concatenate([g2.process(b) for b in gs._blocks(tone, 4096)])
check(np.isfinite(y).all() and np.abs(y).max() < 0.2 and np.sqrt((y[SR:] ** 2).mean()) > 0.04, "after a week of wow it still plays inside its small buffer")
z = gs.GateStream({"character": "tape", "mix": 0.0}, SR)
y = np.concatenate([z.process(b) for b in gs._blocks(x, 4096)])
check(np.max(np.abs(y[z.latency:] - x[:len(x) - z.latency])) < 1e-6, "mix 0 gives the dry copy back, only later by the latency it says")
for bad in ({"character": "steam"}, {"drive_db": 99}, {"nonsense": 1}):
    try:
        gs.GateStream(bad, SR)
        check(False, f"refused: {bad}")
    except ValueError:
        check(True, f"refused: {bad}")
print("gate_stream:", "FAILED" if check.bad else "all good")
sys.exit(1 if check.bad else 0)
