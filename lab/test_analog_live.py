"""HERESY 3518: the live insert (lab/analog_live.py) on the loop in numbers: as many frames out as in at every block, the same music through the gear
and round it, no jump at a bypass, a dead channel and lost samples faded round and healed, a missing interface that never stops the sound.
    cd lab && python3 test_analog_live.py"""
import json
import os
import sys
import tempfile
import time
from pathlib import Path

TMP = tempfile.TemporaryDirectory(prefix="analog-live-")
os.environ["RUACH_USER_DIR"] = TMP.name
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
from scipy.signal import butter, sosfilt  # noqa: E402

import analog_gate as ag  # noqa: E402
import analog_live as al  # noqa: E402

bad, R, B = [], 48000, 1024
al.AGAIN_S = 1.0


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:500] + ")"))
    if not ok:
        bad.append(what)


P = {"out": "sim:gear", "in": "sim:gear", "rate": R}
rng = np.random.default_rng(5)
n = 34 * R
t = np.arange(n) / R
X = sosfilt(butter(2, [80, 5000], "bandpass", fs=R, output="sos"), rng.standard_normal((n, 2)), axis=0)
X = 0.5 * X / np.abs(X).max() * (0.5 + 0.5 * (np.sin(2 * np.pi * 1.5 * t) > 0))[:, None]


def run(ins, x, at=None):
    out, seen, at = [], [], dict(at or {})
    for i in range(0, len(x) - B + 1, B):
        for s in [s for s in at if s * R <= i]:
            at.pop(s)(ins)
        y = ins.process(x[i:i + B])
        out.append(y)
        seen.append((i / R, ins.state()))
        t0 = time.time()                                  # the search runs beside the sound: here, faster than life, it is waited for
        while ins.looking and ins.L is None and ins.cal is not None and time.time() - t0 < 5:
            time.sleep(0.002)
    return np.vstack(out), seen


def off(y, a, b):
    """How far the sound is from the source, late by a second, between two seconds: dB."""
    a, b = round(a * R), round(b * R)
    q, d = y[a:b], X[a - R:b - R]
    return ag.db(ag.rms(q - d)) - ag.db(ag.rms(d))


os.environ["RUACH_ANALOG_SIM"] = json.dumps({"lag_ms": 400, "gain_db": [-6, -6], "invert": [2], "swap": True})   # a USB interface through ALSA on 26.12.2026: 401 ms
ins = al.Insert(P, block=B, delay_s=1.0)
while ins.io is None:                                     # on a loaded machine the loop may open before the first block, or after it
    time.sleep(0.01)
deaf = lambda i: i.io.gear.s.update(dead=[1], dead_from_s=0)   # noqa: E731
y, seen = run(ins, X, {12: lambda i: i.bypass(True), 14: lambda i: i.bypass(False), 18: deaf, 20: lambda i: i.io.gear.s.pop("dead"), 27: lambda i: i.io.gear.s.update(drop_now=700)})
state = lambda s: [q for a, q in seen if a <= s][-1]   # noqa: E731
check("as many frames out as in", len(y) == len(X) // B * B)
check("the source is heard while the loop is looked for, to the bit", off(y, 1.2, 2.2) < -200 and state(1)["state"] in ("finding", "starting"), (off(y, 1.2, 2.2), state(1)))
s = state(10)
check("then the gear: found by itself, crossed and upside down put right, as loud as the source", s["state"] == "on" and s["loop_ms"] == 400.0 and s["crossed"] and len(s["turned"]) == 1 and
      abs(s["makeup_db"] - 6) < 0.3 and off(y, 8, 11) < -40, (s, off(y, 8, 11)))
check("  through the gear it is another signal (its noise), not the source again", off(y, 8, 11) > -120)
check("bypassed by hand: the source, and the gear again after", state(13)["state"] == "bypassed" and off(y, 13, 14) < -200 and state(15)["state"] == "on", (state(13), off(y, 13, 14), state(15)))
check("a channel that dies is heard by the guard before the listener: faded round", off(y, 18, 21) < -20 and "channel" in state(19.5)["why"], (off(y, 18, 21), state(19.5)))
check("  and the gear comes back when it is whole", state(26)["state"] == "on" and off(y, 25.7, 26.8) < -40, (state(26), off(y, 25.7, 26.8)))
check("samples lost: round it, found again", any("lost" in q["why"] for a, q in seen if 27 < a < 30) and state(33.5)["state"] == "on" and abs(state(33.5)["loop_ms"] - 400) < 0.05, state(33.5))
d = X[:len(y) - R]
check("no click anywhere: no step in the sound larger than the source's own", np.max(np.abs(np.diff(y[R:], axis=0))) < 1.15 * np.max(np.abs(np.diff(d, axis=0))),
      (np.max(np.abs(np.diff(y[R:], axis=0))), np.max(np.abs(np.diff(d, axis=0)))))
ins.close()
y = ins.process(X[:B])
check("closed, it still gives a block for a block", len(y) == B)

os.environ["RUACH_ANALOG_SIM"] = json.dumps({"lag_ms": 180, "part": 0.45})
ins = al.Insert(P, block=B, wet=0.5)
while ins.io is None:
    time.sleep(0.01)
y, seen = run(ins, X[:8 * R])
hp = butter(4, 3000, "highpass", fs=R, output="sos")
h, src = sosfilt(hp, y[5 * R:7 * R], axis=0), sosfilt(hp, X[4 * R:6 * R], axis=0)
check("a loop late by a part of a sample too: half of the gear beside half of the source is the source, up to the top", seen[-1][1]["state"] == "on" and
      ag.db(ag.rms(h - src)) - ag.db(ag.rms(src)) < -40, (seen[-1], ag.db(ag.rms(h - src)) - ag.db(ag.rms(src))))
ins.close()

os.environ["RUACH_ANALOG_SIM"] = json.dumps({"lag_ms": 180})
ins = al.Insert(P, block=B)
while ins.io is None:
    time.sleep(0.01)
first, slower = ins.io, {5 + k / 10: (lambda i, k=k: i.io is first and i.io.gear.s.update(late=1200 * k)) for k in range(1, 40)}   # hours of two clocks in four seconds


def anew(i, was=first):
    """The test runs faster than life; the interface is opened anew by the clock on the wall."""
    t0 = time.time()
    while i.io in (None, was) and time.time() - t0 < 5:
        time.sleep(0.01)


y, seen = run(ins, X[:20 * R], {**slower, 10: anew})
check("a radio's clock faster than the card's: before the return comes too late the gear is left by a fade and the interface opened anew", ins.io is not first and
      any("ran apart" in q["why"] for _a, q in seen) and not any("longer delay" in q["why"] for _a, q in seen) and seen[-1][1]["state"] == "on" and seen[-1][1]["slack_ms"] > 500,
      ([(a, q["state"], q["why"], q["slack_ms"]) for a, q in seen if q["why"]][-3:], seen[-1]))
second = ins.io
y, seen = run(ins, X[:12 * R], {2: lambda i: i.io.gear.s.update(full=1), 2.5: lambda i: anew(i, second)})
check("  a queue that is full stays full: the interface opened anew there too, once", ins.io is not second and seen[-1][1]["state"] == "on" and any("behind" in q["why"] for _a, q in seen), seen[-1])
check("  with no click", np.max(np.abs(np.diff(y[R:], axis=0))) < 1.15 * np.max(np.abs(np.diff(X[:19 * R], axis=0))))
ins.close()

os.environ["RUACH_ANALOG_SIM"] = json.dumps({"lag_ms": 180})
ins = al.Insert(P, block=B)
while ins.io is None:
    time.sleep(0.01)
dry_ = lambda i: i.io.gear.s.update(more_now=20000)   # noqa: E731
y, seen = run(ins, X[:24 * R], {5: dry_, 11: dry_, 17: dry_})
check("a radio's clock slower than the card's: the player runs dry every few hours, and the loop is found after the third time as after the first", seen[-1][1]["state"] == "on" and
      seen[-1][1]["lost"] == 3 and abs(seen[-1][1]["loop_ms"] - 180) < 1, seen[-1])
ins.close()

os.environ["RUACH_ANALOG_SIM"] = json.dumps({"busy": "in"})
ins = al.Insert(P, block=B)
y, seen = run(ins, X[:6 * R])
check("a busy interface: the source all the way, and why", off(y, 1.1, 5) < -200 and "busy" in seen[-1][1]["why"] and seen[-1][1]["state"] == "out", seen[-1])
os.environ["RUACH_ANALOG_SIM"] = json.dumps({"lag_ms": 100})
time.sleep(1.2)
y, seen = run(ins, X[:8 * R])
check("  freed, it is taken by itself", seen[-1][1]["state"] == "on", seen[-1])
ins.io.gear.s["gone"] = True
y, seen = run(ins, X[:3 * R])
check("  pulled out while on air: no block missed, the source", len(y) == 3 * R // B * B and seen[-1][1]["state"] != "on" and np.isfinite(y).all(), seen[-1])
hot = X[:B].copy()
hot[5], hot[6] = np.nan, 1e9
check("a NaN and a sample of 1e9: neither reaches the listener, an empty block is one", np.isfinite(ins.process(hot)).all() and np.abs(ins.process(hot)).max() <= 1 and len(ins.process(X[:0])) == 0)
ins.close()
real, got = al.io.open_live, []


def slow(cfg, rate, block=1024):
    time.sleep(0.4)
    got.append(real(cfg, rate, block))
    return got[-1]


al.io.open_live = slow
ins = al.Insert(P, block=B)
time.sleep(0.1)
ins.close()
time.sleep(0.8)
al.io.open_live = real
check("closed while the interface was opening: it is let go", len(got) == 1 and not got[0].alive() and ins.io is None)
ins = al.Insert({"out": "hw:CARD=A,DEV=0", "in": "hw:CARD=B,DEV=0", "rate": R}, block=B)
y = ins.process(X[:B])
check("two interfaces have two clocks: bypassed, said, nothing opened", ins.state()["state"] == "out" and "clocks" in ins.state()["why"] and ins.io is None and len(y) == B)
check("one Windows interface under two names is one", al.one_clock({"out": "pa:Windows WASAPI/Speakers (Box (2))", "in": "pa:Windows WASAPI/Line (Box (2))"}) and
      not al.one_clock({"out": "pa:Windows WASAPI/Speakers (Box)", "in": "pa:Windows WASAPI/Mic (Webcam)"}))

print(f"\ntest_analog_live: {'FAILED ' + ', '.join(bad) if bad else 'all passed'}")
sys.exit(1 if bad else 0)
