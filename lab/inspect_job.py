"""Look for artifacts in one take (or a file made from it), HERESY 1025. numpy, CPU.

  tones      narrow peaks standing above their neighbours in much of the song: mains hum
             (50/60 Hz and harmonics), a whine, the "metallic" ring Viktor hears on vowels.
             For each: frequency, level above the neighbourhood, share of the time it stands.
  clicks     samples whose second difference jumps far above the local level (a click is a
             corner in the waveform, not a loud sound); clustered within 50 ms.
  clipping   runs of 3+ samples at full scale.
  dropouts   the level falling 30+ dB for 10–300 ms between sound on both sides.
  holes      near silence for 20 s or more (HERESY 2833): the 5 s running median of each second's level 20+ dB under the take's
             95th percentile; inside (5 s of music, within 15 dB of that level, before and after it), at the end or at the start, with its
             dead seconds (under -80 dBFS). The 2509 window probe's 4:16–5:13 was one: a floor that never let the song end past its score.
  dc         offset of zero per channel.
  stereo     correlation of left and right per band, and the stretches where it goes negative.
  loudness   integrated LUFS, loudness range and true peak (ffmpeg ebur128).
  framebuzz  the top (4–12 kHz) trembling at the VAE's frame rate: YuE2's VAE turns latents into
             sound at 48000 / 1920 = 25 frames a second, and peaks of the high band's envelope at
             exactly 25, 50, 75, 100, 125, 150 Hz are what an "electric buzz in the highs" is made
             of (measured on a take on 30.09.2026: up to 22 dB above their neighbours). Per 30 s.

    inspect_job.py AUDIO OUT.json
"""
from pathlib import Path
import json, subprocess, sys, time
import numpy as np
import soundfile as sf

src, out = sys.argv[1], sys.argv[2]
t0 = time.time()
x, sr = sf.read(src, dtype="float64", always_2d=True)
n, ch = x.shape
mono = x.mean(1)
secs = n / sr
R = {"seconds": round(secs, 2), "rate": sr, "channels": ch}


def t(i):
    return round(i / sr, 3)


# ---- tones: a long STFT put on a log-frequency grid (30 Hz – 20 kHz, 4096 points), where the
#      ±1/6-octave neighbourhood is a window of constant width: a bin standing 8+ dB above the
#      median of its neighbourhood, in a large share of the frames, is a tone that stays.
N, HOP = 16384, 8192
win = np.hanning(N)
frames = max(1, (n - N) // HOP + 1)
F = np.fft.rfftfreq(N, 1 / sr)
G = np.geomspace(30, min(20000, sr / 2 - 1), 4096)
half = int(round(4096 * (1 / 6) / np.log2(G[-1] / G[0])))        # 1/6 octave in grid points
from numpy.lib.stride_tricks import sliding_window_view
stand = np.zeros(len(G)); level = np.zeros(len(G)); count = 0
for s in range(0, frames, 32):
    e = min(frames, s + 32)
    seg = mono[np.arange(N)[None, :] + HOP * np.arange(s, e)[:, None]] * win
    db = 20 * np.log10(np.abs(np.fft.rfft(seg, axis=1)) + 1e-12)
    for row in db:
        g = np.interp(G, F, row)
        if g.max() < -100:                     # silence tells nothing
            continue
        count += 1
        pad = np.pad(g, half, mode="edge")
        base = np.median(sliding_window_view(pad, 2 * half + 1), axis=1)
        peak = np.zeros(len(g), bool)
        peak[1:-1] = (g[1:-1] > g[:-2]) & (g[1:-1] >= g[2:])
        above = np.where(peak, g - base, 0)
        hit = above >= 8
        stand[hit] += 1
        level[hit] += above[hit]
tones = []
if count:
    share = stand / count
    for k in np.argsort(-share):
        if share[k] < 0.35 or len(tones) >= 12:
            break
        hz = float(G[k])
        if any(abs(hz - q["hz"]) < hz * 0.02 + 3 for q in tones):
            continue                           # a neighbour of one already listed
        mains = next((m for m in (50, 60) if hz < 2000 and round(hz / m) >= 1 and abs(hz / m - round(hz / m)) < 0.03), None)
        midi = 69 + 12 * np.log2(hz / 440)
        cents = 100 * (midi - round(midi))
        note = "C C# D D# E F F# G G# A A# B".split()[int(round(midi)) % 12] + str(int(round(midi)) // 12 - 1)
        musical = hz < 5000 and abs(cents) <= 20 and not mains       # a held note of the song, not a fault
        tones.append({"hz": round(hz, 1), "share": round(float(share[k]), 3), "above_db": round(float(level[k] / max(stand[k], 1)), 1),
                      "mains": f"{mains} Hz × {round(hz / mains)}" if mains else None,
                      "note": f"{note} {cents:+.0f}c", "musical": bool(musical)})
R["tones"] = sorted(tones, key=lambda q: q["hz"])

# ---- clicks: the second difference against its local level (a median over 50 ms)
d2 = np.abs(np.diff(mono, 2))
blk = int(0.05 * sr)
nb = len(d2) // blk
local = np.median(d2[:nb * blk].reshape(nb, blk), axis=1) + 1e-9
ratio = d2[:nb * blk].reshape(nb, blk) / local[:, None]
cand = np.argwhere(ratio > 40)
clicks = []
for b, j in cand:
    i = b * blk + j
    if clicks and i - clicks[-1]["i"] < blk:
        if ratio[b, j] > clicks[-1]["x"]:
            clicks[-1].update(i=int(i), x=float(ratio[b, j]))
        continue
    clicks.append({"i": int(i), "x": float(ratio[b, j])})
clicks = sorted(clicks, key=lambda c: -c["x"])[:40]
R["clicks"] = sorted([{"at": t(c["i"]), "strength": round(c["x"], 1)} for c in clicks], key=lambda c: c["at"])

# ---- clipping: 3+ samples in a row at full scale
clip = []
for c in range(ch):
    full = np.abs(x[:, c]) >= 0.999
    if not full.any():
        continue
    edges = np.flatnonzero(np.diff(np.r_[0, full.view(np.int8), 0]))
    for a, b in zip(edges[::2], edges[1::2]):
        if b - a >= 3:
            clip.append({"at": t(a), "samples": int(b - a), "channel": c})
R["clipping"] = {"runs": len(clip), "first": clip[:20]}

# ---- dropouts: 10 ms level, a fall of 30+ dB for 10–300 ms with sound on both sides
w10 = int(0.01 * sr)
m10 = len(mono) // w10
lev = 10 * np.log10((mono[:m10 * w10].reshape(m10, w10) ** 2).mean(1) + 1e-14)
drops = []
i = 1
while i < m10 - 1:
    if lev[i] < lev[i - 1] - 30:
        j = i
        while j < m10 and lev[j] < lev[i - 1] - 30 and j - i < 31:
            j += 1
        if j < m10 and 1 <= j - i <= 30 and lev[j] > lev[i - 1] - 12:
            drops.append({"at": round(i * 0.01, 2), "ms": (j - i) * 10, "depth_db": round(float(lev[i - 1] - lev[i:j].min()), 1)})
        i = j
    i += 1
R["dropouts"] = drops[:30]

# ---- holes (HERESY 2833, the silent hole of 18.11.2026): near silence for 20 s or more. Each whole second's RMS in dBFS, its 5 s running
#      median against the take's 95th percentile: 20+ dB under it is quiet, within 15 dB of it is music. On the 801 takes asked 300 s or more
#      it found exactly the three takes of the 2509 window probe (a floor past the plan's end) and nothing in any other
HOLE_REL, HOLE_LOUD, HOLE_LEN, HOLE_AROUND = 20.0, 15.0, 20, 5
m1 = len(mono) // sr
holes, ref95 = [], None
if m1 >= HOLE_LEN:
    db1 = 20 * np.log10(np.maximum(np.sqrt((mono[:m1 * sr].reshape(m1, sr) ** 2).mean(1)), 1e-9))
    ref95 = float(np.percentile(db1, 95))
    med = np.array([np.median(db1[max(0, i - 2):i + 3]) for i in range(m1)])
    quiet, loud = med < ref95 - HOLE_REL, med >= ref95 - HOLE_LOUD
    i = 0
    while i < m1:
        if not quiet[i]:
            i += 1
            continue
        j = i
        while j < m1 and quiet[j]:
            j += 1
        if j - i >= HOLE_LEN:
            before, after = int(loud[:i].sum()), int(loud[j:].sum())
            holes.append({"at": i, "until": j, "seconds": j - i,
                          "where": "inside" if before >= HOLE_AROUND and after >= HOLE_AROUND else "end" if before >= HOLE_AROUND else "start",
                          "median_db": round(float(np.median(db1[i:j])), 1), "dead": int((db1[i:j] < -80).sum())})
        i = j
R["holes"] = {"ref_db": round(ref95, 1) if ref95 is not None else None, "stretches": holes[:20]}

# ---- dc offset
R["dc"] = [round(float(x[:, c].mean()), 6) for c in range(ch)]

# ---- stereo: correlation per band, and negative stretches (1 s windows, full band)
if ch == 2:
    L, Rr = x[:, 0], x[:, 1]
    FL, FR = np.fft.rfft(L), np.fft.rfft(Rr)
    FF = np.fft.rfftfreq(n, 1 / sr)
    bands = []
    for lo, hi, name in ((20, 150, "low"), (150, 2000, "mid"), (2000, 8000, "high"), (8000, 20000, "air")):
        m = (FF >= lo) & (FF < hi)
        num = np.real((FL[m] * np.conj(FR[m])).sum())
        den = np.sqrt((np.abs(FL[m]) ** 2).sum() * (np.abs(FR[m]) ** 2).sum()) + 1e-20
        bands.append({"band": name, "correlation": round(float(num / den), 3)})
    w1 = sr
    neg = []
    for s in range(0, n - w1, w1):
        a, b = L[s:s + w1], Rr[s:s + w1]
        c = np.dot(a, b) / (np.sqrt(np.dot(a, a) * np.dot(b, b)) + 1e-20)
        if c < 0:
            neg.append({"at": t(s), "correlation": round(float(c), 3)})
    R["stereo"] = {"bands": bands, "negative": neg[:30]}

# ---- frame buzz: the 4–12 kHz envelope's spectrum at the multiples of 25 Hz, per 30 s window
# HERESY 3422: framebuzz.py, each line over a control where rhythm puts the same and the frame nothing (the raw reading kept beside it)
import framebuzz as FB
wins = []
for a in range(0, max(1, int(secs) - 29), 30):
    v, raw, grid = FB.window(mono[int(a * sr):int((a + 30) * sr)], sr, FB.HZ_WIDE)   # HERESY 3434: every line to 350 Hz; the means of the first six
    k = len(FB.HZ)
    wins.append({"at": a, "by_hz": [round(q, 1) for q in v], "mean_db": round(float(np.mean(v[:k])), 1), "raw_db": round(float(np.mean(raw[:k])), 1),
                 "grid_hz": round(grid, 2) if grid else None})
R["framebuzz"] = {"hz": list(FB.HZ_WIDE), "mean_of": len(FB.HZ), "windows": wins, "ctrl": 2,
                  "mean_db": round(float(np.mean([w["mean_db"] for w in wins])), 1) if wins else None,
                  "worst": sorted(wins, key=lambda w: -w["mean_db"])[:3]}

# ---- HERESY 3423 (Viktor 11.12.2026: «на очень тяжёлых басовых треках НЧ кадровый гул заметен сильно… делай отдельный НЧ-метр»): the frame hum
# in the bass (lowhum.py): steady lines at exactly every 25·k Hz up to 300 over the music's own lines beside them (the rhythm grid's, or 12.5 Hz
# above), per 30 s window; the strongest line of the song and the 25 Hz line's level under the window's loudness beside it
import lowhum as LH
hw = []
for a in range(0, max(1, int(secs) - 29), 30):
    seg = mono[int(a * sr):int((a + 30) * sr)]
    if len(seg) < LH.MIN_S * sr:                           # HERESY 3448: too short to read lines ±0.15 Hz wide; said below, not read as no hum
        continue
    v, under = LH.window(seg, sr)
    hw.append({"at": a, "by_hz": [round(q, 1) for q in v], "mean_db": round(float(np.mean(v)), 1), "under_db": round(under, 1)})
R["lowhum"] = {"hz": list(LH.HZ), "windows": hw, "mean_db": round(float(np.mean([w["mean_db"] for w in hw])), 1) if hw else None,
               "under_db": round(float(np.median([w["under_db"] for w in hw])), 1) if hw else None}
if not hw:
    R["lowhum"]["why"] = "shorter than %d s: too short to read the frame hum's lines" % LH.MIN_S
if hw:                                                     # the line that stands highest over the whole song: its frequency and its mean reading
    per = np.mean([w["by_hz"] for w in hw], 0)
    R["lowhum"]["peak"] = {"hz": int(LH.HZ[int(np.argmax(per))]), "db": round(float(np.max(per)), 1)}

# ---- loudness (ffmpeg ebur128)
p = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", src, "-af", "ebur128=peak=true:framelog=quiet", "-f", "null", "-"],
                   capture_output=True, text=True, timeout=1800, encoding="utf-8", errors="replace")
lo = {}
for line in p.stderr.splitlines():
    s = line.strip()
    for key, tag in (("I:", "lufs"), ("LRA:", "lra"), ("Peak:", "true_peak")):
        if s.startswith(key) and ("LUFS" in s or "LU" in s or "dBFS" in s):
            try:
                lo[tag] = float(s.split()[1])
            except (ValueError, IndexError):
                pass
R["loudness"] = lo
R["took"] = round(time.time() - t0, 1)
Path(out).write_text(json.dumps(R, ensure_ascii=False), encoding="utf-8")
print(json.dumps({"ok": True, "took": R["took"]}))
