"""HERESY 3422 · the frame buzz over a control where rhythm puts the same (framebuzz.py): clean drum loops at 125 and 150 BPM (their 16ths' and
8ths' lines fall on 25 Hz; the raw reading gave them 30–67 dB) read plain (−2…+2), their grid found (8.33 and 10 Hz); noise with a 25 Hz tremble
in its highs reads amber at 10 % (past 2) and red at 20 % (past 4), plain without it; the Artifacts node says its scale (ctrl 2) and keeps the raw
reading and the grid per window; Before and after's frame_buzz is the same number.
    python3 lab/test_framebuzz_3422.py"""
import json, subprocess, sys, tempfile
from pathlib import Path
import numpy as np
import soundfile as sf
HERE = Path(__file__).resolve().parent
PY = sys.executable
SR = 48000
fails = 0
def check(what, ok, said=""):
    global fails
    fails += not ok
    print(("PASS " if ok else "FAIL ") + what + ("" if ok else f"  ({said})"))
rng = np.random.default_rng(5)
def loop(bpm, secs=60):
    n = int(secs * SR); x = np.zeros(n); t16 = 60.0 / bpm / 4
    tt = np.arange(int(0.25 * SR)) / SR
    kick = np.sin(2 * np.pi * (45 + 80 * np.exp(-tt * 30)) * tt) * np.exp(-tt * 9)
    th = np.arange(int(0.05 * SR)) / SR
    hat = np.diff(np.diff(rng.standard_normal(len(th)) * np.exp(-th * 90), prepend=0), prepend=0)
    k = 0
    while round(k * t16 * SR) < n:
        s = int(round(k * t16 * SR))
        if k % 4 == 0: e = min(n, s + len(kick)); x[s:e] += kick[:e - s]
        e = min(n, s + len(hat)); x[s:e] += hat[:e - s] * (0.6 if k % 2 else 0.35)
        k += 1
    x += 0.003 * rng.standard_normal(n)
    return x / np.abs(x).max() * 0.8
def buzzed(depth, secs=60):
    n = int(secs * SR); t = np.arange(n) / SR
    x = rng.standard_normal(n) * 0.1
    X = np.fft.rfft(x); f = np.fft.rfftfreq(n, 1 / SR); hi = np.fft.irfft(X * ((f >= 4000) & (f < 12000)), n)
    return x - hi + hi * (1 + depth * np.sin(2 * np.pi * 25 * t))
tmp = Path(tempfile.mkdtemp(prefix="fb3422-"))
res = {}
for name, y in (("loop", loop(150)), ("loop125", loop(125)), ("buzz", buzzed(0.2)), ("buzz10", buzzed(0.1)), ("plain", buzzed(0.0))):
    wav = tmp / f"{name}.wav"
    sf.write(str(wav), np.stack([y, y], 1), SR, subtype="PCM_24")
    p = subprocess.run([PY, str(HERE / "inspect_job.py"), str(wav), str(tmp / f"{name}.json")], capture_output=True, text=True, timeout=900)
    res[name] = json.load(open(tmp / f"{name}.json"))["framebuzz"] if p.returncode == 0 else {"error": p.stderr[-300:]}
L, L1, B, B1, P = res["loop"], res["loop125"], res["buzz"], res["buzz10"], res["plain"]
check("the reading says its scale (ctrl 2) and keeps the raw one and the grid per window", L.get("ctrl") == 2 and all("raw_db" in w and "grid_hz" in w for w in L.get("windows", [])), L)
check("a clean drum loop at 150 BPM reads plain music (−2…+2), not a buzz", L.get("mean_db") is not None and -2 <= L["mean_db"] <= 2, L.get("mean_db"))
check("  its grid found: the 16ths at 10 Hz", all(w.get("grid_hz") and abs(w["grid_hz"] - 10) < 0.1 for w in L.get("windows", [{}])), [w.get("grid_hz") for w in L.get("windows", [])])
check("  while its raw reading (the old scale) is far past the old threshold of 15", np.mean([w["raw_db"] for w in L.get("windows", [{"raw_db": 0}])]) > 15, L.get("windows"))
check("a clean drum loop at 125 BPM reads plain too, its grid 8.33 Hz", L1.get("mean_db") is not None and -2 <= L1["mean_db"] <= 2
      and all(w.get("grid_hz") and abs(w["grid_hz"] - 25 / 3) < 0.1 for w in L1.get("windows", [{}])), L1)
check("noise with a 25 Hz tremble of 20 % in its highs reads red (past 4)", B.get("mean_db") is not None and B["mean_db"] > 4, B.get("mean_db"))
check("  of 10 %: amber (past 2)", B1.get("mean_db") is not None and B1["mean_db"] > 2, B1.get("mean_db"))
check("  of none: plain (under 2)", P.get("mean_db") is not None and P["mean_db"] < 2, P.get("mean_db"))
sys.path.insert(0, str(HERE))
import ab_compare
y = buzzed(0.2)
sf.write(str(tmp / "same.wav"), np.stack([y, y], 1), SR, subtype="PCM_24")
subprocess.run([PY, str(HERE / "inspect_job.py"), str(tmp / "same.wav"), str(tmp / "same.json")], capture_output=True, text=True, timeout=900)
fb = json.load(open(tmp / "same.json"))["framebuzz"]
yy, _ = sf.read(str(tmp / "same.wav"), always_2d=True)
ab = ab_compare.frame_buzz(yy.mean(1), SR)
check("Before and after's frame_buzz is the Artifacts node's number (one arithmetic)", ab is not None and abs(ab - fb["mean_db"]) < 0.06, (ab, fb["mean_db"]))
print("all passed" if not fails else f"{fails} failed")
sys.exit(1 if fails else 0)
