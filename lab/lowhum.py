"""lowhum.py · HERESY 3423 (Viktor 11.12.2026: «на очень тяжёлых басовых треках НЧ кадровый гул заметен сильно… делай отдельный НЧ-метр»;
after Ring 25 · 27: «Гул на 150 Гц. Можешь расширить измеритель гула до 300 Гц?») · the frame hum in the bass. YuE2's decoders put steady lines at
exactly 25 Hz (48000 / 1920, the latent frame rate) and its multiples into the sound, from the frame boundaries even of clean latents and more from
the model's: on clean lossless music decoded by C64-W and by the 256 chain the 25 Hz line rose from −69…−64 dB under the window to −52…−41
(kitchen MISC/claude-arc/day-2026-12-11/framebuzz/lf_ab.py).

Measured where the frame clock is exact: each 30 s window's spectrum at every 25·k Hz up to 300, the bin peak within ±0.15 Hz over the median of
0.5–3 Hz either side, minus the same where the music puts its own lines and the frame puts none: one rhythm step either side when the window's hits
sit on a grid (framebuzz.grid on the 4–12 kHz envelope, as the frame buzz reads it, HERESY 3422: music that repeats every whole number of frames,
125 and 150 BPM, puts lines at 25·k too), else 12.5 Hz above. The song reads the mean of every line and window, and names its strongest line.

On 104 clean lossless windows the mean reads 0.1 at the median, 98 % under 2.0, the largest 2.7; a single line alone reads up to 21 there (a bass
note landing on a multiple), so the mean, not a line, is the reading. The «21» probes and the Ring finalists: 0.1–4.6, the strongest line 25 Hz in
nearly all. A recording's own 50 Hz mains hum stands on even multiples and reads here too."""
import numpy as np

import framebuzz as FB

MIN_S = 8                                     # HERESY 3448: a window shorter than this is not read (see window); Before and after's floor too (framebuzz.windows, short_ok)
HZ = tuple(25 * k for k in range(1, 13))      # 25 … 300 Hz (Viktor 11.12, Ring 25 · 27: «Гул на 150 Гц. Можешь расширить измеритель гула до 300 Гц?»)

def _line(X, f, t):
    at = (f > t - 0.15) & (f < t + 0.15)
    ref = ((f > t - 3) & (f < t - 0.5)) | ((f > t + 0.5) & (f < t + 3))
    if not at.any() or not ref.any():    # HERESY 3448: no bin there (a short window's coarse spectrum, a control past 320 Hz): said as nan, never as a level
        return float("nan")
    return float(20 * np.log10(X[at].max() / (np.median(X[ref]) + 1e-20) + 1e-20))

def _ctrl(X, f, t, R):
    """The control under the line at t: one rhythm step either side when the window has a grid, else (or where a step falls on no bin) 12.5 Hz above."""
    c = 0.5 * (_line(X, f, t - R) + _line(X, f, t + R)) if R else float("nan")
    return c if c == c else _line(X, f, t + 12.5)

def window(seg, sr):
    """HERESY 3448 (the 2.2.0 Windows CI: «inspect failed: ValueError: zero-size array…» on a 4 s take): the callers read only windows of MIN_S
    seconds or more; under that the spectrum's bins stand too far apart for a line ±0.15 Hz wide."""
    n = len(seg)
    w = np.hanning(n)
    X = np.abs(np.fft.rfft(seg * w))
    f = np.fft.rfftfreq(n, 1 / sr)
    keep = f < 320
    X, f = X[keep], f[keep]
    # music that repeats with period P puts lines at every multiple of 1/P in its own spectrum, 25·k among them when P is a whole number of
    # frames (125 and 150 BPM): the control is then its own lines one rhythm step either side, the step read off the 4–12 kHz envelope's
    # event grid as the frame buzz reads it (framebuzz.grid, HERESY 3422); without a grid, the same 12.5 Hz above
    E, fe = FB.envelope_spectrum(seg, sr)
    R, _s = FB.grid(E, fe)
    v = [_line(X, f, t) - _ctrl(X, f, t, R) for t in HZ]
    at = (f > 24.85) & (f < 25.15)
    amp = 2 * X[at].max() / w.sum()                                       # the 25 Hz line as a sine's amplitude
    rms = float(np.sqrt(np.mean(seg ** 2))) + 1e-12
    under = float(20 * np.log10(amp / (rms * np.sqrt(2)) + 1e-12))         # dB under a sine as loud as the window
    return v, under
