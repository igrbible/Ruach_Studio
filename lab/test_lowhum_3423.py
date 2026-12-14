"""HERESY 3423 · the bass frame hum (lowhum.py): every 25·k Hz up to 300 over the music's own lines beside them.
A bass line with kicks and hats at 128 BPM, played by hand (its hits a few ms off the grid), reads plain (under 2.5); so does the same at 125 BPM
quantised to the sample (its beat 12 frames: its own lines fall on 25·k, the rhythm grid's control takes them); a sawtooth seam at the frame rate
(1920 samples) 20 dB under the song reads red (past 4), its strongest line at 25 Hz, and its 25 Hz line stands closer under the song; the
Artifacts node keeps the reading per window, the song's mean, its strongest line and the 25 Hz level; Before and after's low_hum is the node's
number.
    python3 lab/test_lowhum_3423.py"""
import json, subprocess, sys, tempfile
from pathlib import Path
import numpy as np
import soundfile as sf
HERE = Path(__file__).resolve().parent
SR = 48000
fails = 0
def check(what, ok, said=""):
    global fails
    fails += not ok
    print(("PASS " if ok else "FAIL ") + what + ("" if ok else f"  ({said})"))
rng = np.random.default_rng(5)
def song(bpm, secs=60, jitter=0.0):
    beat = 60.0 / bpm; n = SR * secs; y = np.zeros(n)
    notes = [41.2, 55.0, 49.0, 61.7, 73.4, 46.2, 110.0, 82.4]
    hits = np.arange(0, secs, beat)
    if jitter:
        hits = hits + rng.normal(0, jitter, len(hits))
    for j, h in enumerate(hits[::2]):                      # the bass: a note every two beats, five harmonics, decaying
        i = int(max(0, h) * SR); seg = int(SR * beat * 2 * (1 + (rng.normal(0, 0.02) if jitter else 0)))
        f0 = notes[j % len(notes)] * (1 + (rng.normal(0, 0.002) if jitter else 0)); e = min(n, i + seg); tt = np.arange(e - i) / SR
        y[i:e] += sum(np.sin(2 * np.pi * f0 * k * tt) / k for k in range(1, 6)) * np.exp(-tt * 1.5) * 0.3
    for h in hits:                                          # the kick: a falling sine
        i = int(max(0, h) * SR); tt = np.arange(int(0.25 * SR)) / SR; e = min(n, i + len(tt))
        y[i:e] += (np.sin(2 * np.pi * (45 + 80 * np.exp(-tt * 30)) * tt) * np.exp(-tt * 9))[: e - i] * 0.5
    hats = np.arange(0, secs, beat / 4)
    if jitter:
        hats = hats + rng.normal(0, jitter, len(hats))
    for h in hats:                                          # the hats on the 16ths: the 4–12 kHz envelope's grid
        i = int(max(0, h) * SR); e = min(n, i + 2400); y[i:e] += rng.standard_normal(e - i) * np.exp(-np.arange(e - i) / 300) * 0.05
    return y + 0.003 * rng.standard_normal(n)
def seam(x, lvl):
    saw = np.tile(np.linspace(-1, 1, 1920, endpoint=False), len(x) // 1920 + 1)[: len(x)]
    return x + saw * np.sqrt(np.mean(x ** 2)) * 10 ** (lvl / 20)
hand = song(128, jitter=0.004)
tmp = Path(tempfile.mkdtemp(prefix="lh3423-")); res = {}
for name, y in (("hand", hand), ("grid125", song(125)), ("seam", seam(hand, -20))):
    w = tmp / f"{name}.wav"; sf.write(str(w), np.stack([y, y], 1) * 0.5, SR, subtype="PCM_24")
    p = subprocess.run([sys.executable, str(HERE / "inspect_job.py"), str(w), str(tmp / f"{name}.json")], capture_output=True, text=True, timeout=900)
    res[name] = json.load(open(tmp / f"{name}.json")).get("lowhum") if p.returncode == 0 else {"error": p.stderr[-300:]}
H, G, S = res["hand"], res["grid125"], res["seam"]
check("the node keeps the reading per window (every 25·k Hz up to 300), the song's mean, its strongest line and the 25 Hz level under the song",
      H and H.get("hz") == list(range(25, 301, 25)) and all(len(w.get("by_hz", [])) == 12 and "under_db" in w for w in H.get("windows", [])) and
      isinstance(H.get("peak"), dict) and H["peak"].get("hz") in H["hz"], H)
check("a bass line with kicks and hats at 128 BPM, played by hand, reads plain (under 2.5)", H.get("mean_db") is not None and H["mean_db"] < 2.5, H.get("mean_db"))
check("  the same at 125 BPM quantised to the sample (its beat 12 frames, its own lines on 25·k): plain too", G.get("mean_db") is not None and G["mean_db"] < 2.5, G.get("mean_db"))
check("a seam at every frame (1920 samples) 20 dB under the song reads red (past 4), its strongest line at 25 Hz",
      S.get("mean_db") is not None and S["mean_db"] > 4 and (S.get("peak") or {}).get("hz") == 25, (S.get("mean_db"), S.get("peak")))
check("  and its 25 Hz line stands closer under the song than the clean one's (by more than 6 dB)",
      S.get("under_db") is not None and H.get("under_db") is not None and S["under_db"] > H["under_db"] + 6, (S.get("under_db"), H.get("under_db")))
sys.path.insert(0, str(HERE)); import ab_compare
yy, _ = sf.read(str(tmp / "seam.wav"), always_2d=True)
ab = ab_compare.low_hum(yy.mean(1), SR)
check("Before and after's low_hum is the node's number", ab is not None and abs(ab - S["mean_db"]) < 0.06, (ab, S.get("mean_db")))
print("all passed" if not fails else f"{fails} failed")
sys.exit(1 if fails else 0)
