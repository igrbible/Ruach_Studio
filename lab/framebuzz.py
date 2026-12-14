"""HERESY 3422 · the frame buzz, one arithmetic for the Artifacts node (inspect_job.py) and Before and after (ab_compare.py).

YuE2's decoders turn 25 latent frames a second into sound; where one frame meets the next the highs can tremble at 25 Hz and its multiples, an
electric buzz. The measure: the 4–12 kHz envelope of a 30 s window, its spectrum, and at 25, 50 … 150 Hz how far the line stands over its
neighbours' median (HERESY 1030, 2852: kept as «raw»). Rhythm is a comb of lines too, and the raw reading took it for a buzz: a clean drum loop
read 30–67 dB, plain lossless music 9.9 at the median and past 12 in 38 % of its windows (Viktor 11.12.2026: «Ухо говорит одно, а замеры —
другое»). So each line is now read against a control where rhythm puts the same and the frame puts nothing:
  · when the window has a rhythm grid (hits on 16ths or triplets, spacing 1/R s), the lines R Hz either side of it: a pattern of hits on a grid
    has a line spectrum whose heights repeat every R Hz, so 25·k ± R carry what rhythm puts at 25·k (grid());
  · when it has none, the line 12.5 Hz above (37.5, 62.5 … 162.5, 2852's control).
The reading is the line over its control, dB. 400 windows of clean lossless music (x3v3 pairs, part 1): median −0.1, 98 % under 1.8, the
largest 3.4; per frequency 98 % under 4.9. Clean drum loops at 100–175 BPM: −3…+1.5. Noise with a 25 Hz tremble in its highs: 5 % 3.9,
10 % 5.0, 20 % 6.2, 40 % 7.4 (none: 0.6). A tremble of sparse hits (hats) hardly shows: it changes them little. Kitchen:
MISC/claude-arc/day-2026-12-11/framebuzz/."""
import numpy as np

HZ = (25, 50, 75, 100, 125, 150)
# HERESY 3434 (Viktor 13.12.2026: «до 250–350 Гц»): the lines read and drawn up to 350 Hz; the verdict (mean_db, its thresholds) stays the mean of HZ
HZ_WIDE = tuple(25 * k for k in range(1, 15))
GRID_SCORE = 0.35              # the lines' profile against itself shifted by the grid: noise reads about 0.1, a drum loop 0.9


def envelope_spectrum(seg, sr):
    X = np.fft.rfft(seg)
    f = np.fft.rfftfreq(len(seg), 1 / sr)
    X[(f < 4000) | (f >= 12000)] = 0
    env = np.abs(np.fft.irfft(X, len(seg)))
    d = max(1, sr // 2000)
    env = env[: len(env) // d * d].reshape(-1, d).mean(1)
    env = env - env.mean()
    return np.abs(np.fft.rfft(env * np.hanning(len(env)))), np.fft.rfftfreq(len(env), d / sr)


def line(E, fe, t):
    """the raw statistic: the envelope's peak within ±0.6 Hz of t over the median of 2–8 Hz either side, dB"""
    at = (fe > t - 0.6) & (fe < t + 0.6)
    ref = ((fe > t - 8) & (fe < t - 2)) | ((fe > t + 2) & (fe < t + 8))
    return float(20 * np.log10(E[at].max() / (np.median(E[ref]) + 1e-20) + 1e-20))


def grid(E, fe):
    """the rhythm's event grid, read off the envelope's spectrum: (rate Hz, its score) or (None, score). Hits on a grid of spacing 1/R (the 16ths,
    or triplets) make a line spectrum whose heights repeat every R Hz (the pattern's sum over its hits is periodic in frequency with that
    period); so the lines' profile (each bin over the geometric mean of ±1.5 Hz, only what stands above it) is correlated with itself shifted by
    3–20 Hz, and the best shift is R when its correlation passes GRID_SCORE. A frame buzz cannot fake it: its lines meet each other only at
    shifts of 25 Hz"""
    df = float(fe[1] - fe[0])
    w = max(1, int(round(1.5 / df)))
    hi = int(round(100 / df))
    lo = int(round(1 / df))
    top = min(len(E), hi + int(round(21 / df)) + w + 1)
    logE = np.log(E[:top] + 1e-20)
    k = np.ones(2 * w + 1) / (2 * w + 1)
    S = np.maximum(logE - np.convolve(logE, k, mode="same"), 0.0)
    a = S[lo:hi] - S[lo:hi].mean()
    best, score = None, -1.0
    for L in range(int(round(3 / df)), int(round(20 / df)) + 1):
        b = S[lo + L:hi + L]
        if len(b) < len(a):
            break
        b = b - b.mean()
        c = float((a * b).sum() / (np.sqrt((a * a).sum() * (b * b).sum()) + 1e-20))
        if c > score:
            best, score = L * df, c
    return (best if score > GRID_SCORE else None), score


def window(seg, sr, hz=HZ):
    """one window: (readings per hz, raw per hz, the rhythm grid's rate or None); hz HZ, or HZ_WIDE (HERESY 3434)"""
    E, fe = envelope_spectrum(seg, sr)
    R, _s = grid(E, fe)
    v, raw = [], []
    for t in hz:
        on = line(E, fe, t)
        ref = 0.5 * (line(E, fe, t - R) + line(E, fe, t + R)) if R else line(E, fe, t + 12.5)
        v.append(on - ref)
        raw.append(on)
    return v, raw, R


def windows(m, sr, short_ok=False):
    """the 30 s windows of a mono signal (one shorter window when the whole is under 30 s and short_ok and at least 8 s)"""
    w = [m[int(a * sr):int((a + 30) * sr)] for a in range(0, max(0, int(len(m) / sr) - 29), 30)]
    if not w and short_ok and len(m) >= 8 * sr:
        w = [m]
    return w
