"""G1-4 (the PLAN, Огранщик и DAW: «Спектральная правка. Третий шаг того же ряда»: the lane's spectral view of 2871 first, comping by versions of 2948
next, editing third; Viktor 28.11.2026: «из Огранщика и DAW ничего не выбрасываем»; 2.2.0, behind Engine → Defaults → «DAW: next features»): a box
drawn on a lane's spectrogram, a stretch of time and a band of pitch, attenuated or healed into a new version of the lane.

The version is the one the lane plays (or any of its versions), read whole; only the box is touched, through the STFT of a stretch a little wider
than it (Hann, 2048 points, a hop of 512, scipy's stft and istft, which give the stretch back exactly): the change is made as a difference added to
the samples, (mask − 1) × the spectrum turned back into sound, so every bin outside the box is left as it was and the samples outside the stretch
are the very samples of the version. Everything inside the box is changed in full (the frames whose windows reach into it included, so a burst that fills the box to its edges goes as wholly as one in its middle); the change fades out just beyond the box, over three bins of its band (about 70 Hz) and a raised cosine of three hops in time (about 32 ms), so its edges do not click, and every sample further out is the version's own. What the box does not take is what lies outside it: a click boxed at its −3 dB points keeps the part of it that spills beyond that band (HERESY 3261, the verifier's follow-up: the mask used to ease in inside the box, so a box drawn snug gave 9–22 dB of a −40).

    attenuate   the box turned down by gain_db (−3 to −80 dB; −40 by default)
    heal        each bin of the box brought down to what lies around it: the level, frame by frame, between the four frames before the box and
                the four after it (its own phase kept); never louder than it was, so a whistle, a click or a cough over a stretch of breath
                takes the breath's level and nothing is added

The result is written as a branch of the take's tree (derived/spectral-<stamp>/), its file naming the version it was made from as its source, so
daw.set_info lists it as a version of the same lane (a version of a version is a version of the stem): the same length to the frame and the same
rate, 24-bit FLAC (32-bit float WAV when it peaks over full scale, nothing clipped); what the version carried of a project's print (3201) carried on.
Undo is the lane's own: the version before is still there, untouched, one choice (or Ctrl+Z) away.

    edit(d, info, lane, version, box, op, gain_db)   the branch's manifest; ValueError in words
    apply(x, rate, box, op, gain_db)                 the samples [frames, channels] with the box edited (the same shape), for the test and the page's checks
"""
import json
import math
import shutil
import time
from pathlib import Path

import numpy as np
import soundfile as sf

N, HOP = 2048, 512
EDGE = 3                       # bins (and hops of time) over which the change fades out beyond the box: the box itself is changed in full
AROUND = 4                     # frames before and after the box that heal takes its level from
OPS = ("attenuate", "heal")
MAX_BOX_S = 120.0
OFF = ("a box edited on a lane's spectrogram is 2.2.0's, experimental: the Studio makes it only with Engine → Defaults → «DAW: next features» on; "
       "off, as in 2.1.0, a lane's spectrogram is only seen")


def _clock(s):
    s = max(0.0, float(s))
    return f"{int(s // 60)}:{s % 60:04.1f}"


def _hz(f):
    return f"{f / 1000:.1f} kHz" if f >= 1000 else f"{int(round(f))} Hz"


def box_of(box, seconds, rate):
    """the box checked: (t0, t1, f0, f1) within the lane and the band the rate holds; ValueError in words"""
    try:
        t0, t1, f0, f1 = (float(box[k]) for k in ("t0", "t1", "f0", "f1"))
    except (TypeError, KeyError, ValueError):
        raise ValueError("box: {t0, t1, f0, f1}, its seconds and its hertz") from None
    if not all(math.isfinite(v) for v in (t0, t1, f0, f1)):
        raise ValueError("box: numbers, not NaN or infinite")
    t0, t1, f0, f1 = min(t0, t1), max(t0, t1), min(f0, f1), max(f0, f1)
    nyq = rate / 2
    if t0 < 0 or t1 > seconds + 1e-6:
        raise ValueError(f"the box {_clock(t0)}–{_clock(t1)} lies outside the lane (0:00.0–{_clock(seconds)})")
    if t1 - t0 < 0.02:
        raise ValueError("the box is under 20 ms long: draw it wider")
    if t1 - t0 > MAX_BOX_S:
        raise ValueError(f"the box is longer than {int(MAX_BOX_S)} s: edit a long stretch in pieces")
    if f1 <= 0 or f0 >= nyq:
        raise ValueError(f"the box's band {_hz(f0)}–{_hz(f1)} lies outside what {rate} Hz holds (0–{_hz(nyq)})")
    f0, f1 = max(0.0, f0), min(nyq, f1)
    if f1 - f0 < rate / N:
        raise ValueError(f"the box's band is under {rate / N:.0f} Hz high: draw it taller")
    return t0, t1, f0, f1


def _band(fr, f0, f1, df):
    """per bin: 1 inside the band, easing out over EDGE bins beyond it, 0 further"""
    dist = np.maximum(np.maximum(f0 - fr, fr - f1), 0.0) / df
    return np.clip(1.0 - dist / (EDGE + 1), 0.0, 1.0)


def _gate(n, s0, rate, t0, t1, ramp):
    """per sample of the stretch: 1 inside the box's time, a raised cosine down to 0 over `ramp` seconds beyond it, 0 further"""
    ts = (s0 + np.arange(n)) / rate
    dist = np.maximum(np.maximum(t0 - ts, ts - t1), 0.0)
    return np.where(dist < ramp, 0.5 * (1.0 + np.cos(np.pi * np.minimum(dist / ramp, 1.0))), 0.0)


def apply(x, rate, box, op="attenuate", gain_db=-40.0):
    """x [frames, channels] float: the box edited in full, the change fading out just beyond it, every sample further out as it was"""
    from scipy.signal import istft, stft
    t0, t1, f0, f1 = box
    ramp = max(1, EDGE) * HOP / rate             # the change fades out over this much time beyond the box's edges
    reach = ramp + N / 2 / rate                  # frames centred this far beyond the box still sound inside it or its fade
    pad = reach + (AROUND + 2) * HOP / rate + N / rate
    s0, s1 = max(0, int((t0 - pad) * rate)), min(len(x), int(math.ceil((t1 + pad) * rate)))
    seg = np.asarray(x[s0:s1], dtype=np.float64)
    out = np.array(x, dtype=np.float32, copy=True)
    if len(seg) < N:
        return out
    g = 10 ** (float(gain_db) / 20)
    gate = _gate(len(seg), s0, rate, t0, t1, ramp)
    for ch in range(seg.shape[1]):
        fr, tt, Z = stft(seg[:, ch], fs=rate, window="hann", nperseg=N, noverlap=N - HOP, boundary="zeros", padded=True)
        tt = tt + s0 / rate
        wf = _band(fr, f0, f1, rate / N)
        fi = np.where(wf > 0)[0]
        ti = np.where((tt >= t0 - reach) & (tt <= t1 + reach))[0]
        if not len(fi) or not len(ti):
            continue
        sub = Z[np.ix_(fi, ti)]
        if op == "heal":
            mag = np.abs(Z[fi])
            before = mag[:, max(0, ti[0] - AROUND):ti[0]]
            after = mag[:, ti[-1] + 1:ti[-1] + 1 + AROUND]
            lo = before.mean(axis=1) if before.shape[1] else (after.mean(axis=1) if after.shape[1] else np.zeros(len(fi)))
            hi = after.mean(axis=1) if after.shape[1] else lo
            frac = (np.arange(len(ti)) + 1) / (len(ti) + 1)
            level = lo[:, None] * (1 - frac[None, :]) + hi[:, None] * frac[None, :]
            r = np.minimum(1.0, level / np.maximum(np.abs(sub), 1e-12))
        else:
            r = np.full(sub.shape, g)
        D = np.zeros_like(Z)
        D[np.ix_(fi, ti)] = sub * (wf[fi, None] * (r - 1.0))
        _t, dd = istft(D, fs=rate, window="hann", nperseg=N, noverlap=N - HOP, boundary=True)
        n = min(len(dd), len(seg))
        out[s0:s0 + n, ch] = (seg[:n, ch] + dd[:n] * gate[:n]).astype(np.float32)
    return out


def edit(d, info, lane, version, box, op="attenuate", gain_db=-40.0):
    """version (a path among lane `lane`'s versions in set `info`, the lane's own stem when empty) with `box` attenuated or healed, written as a
    new version of the lane; the branch's manifest. ValueError in words."""
    d = Path(d)
    s = next((x for x in info["strips"] if x["name"] == str(lane or "")), None)
    if s is None:
        raise ValueError(f"no lane «{lane}» in this set (its lanes: {', '.join(x['name'] for x in info['strips']) or 'none'})")
    path = str(version or s["path"])
    ver = next((v for v in s.get("versions") or [] if v.get("path") == path), None)
    if ver is None:
        raise ValueError(f"{path} is not a version of {s.get('title') or s['name']}: pick one of the lane's versions")
    op = str(op or "attenuate")
    if op not in OPS:
        raise ValueError("op: attenuate or heal")
    try:
        gain_db = float(gain_db if gain_db is not None else -40.0)
    except (TypeError, ValueError):
        raise ValueError("gain_db: a number of decibels, −3 to −80") from None
    if op == "attenuate" and not -80.0 <= gain_db <= -3.0:
        raise ValueError("gain_db: −3 to −80 dB (a box is turned down, never up)")
    src = d / path
    if not src.resolve().is_relative_to(d.resolve()):
        raise ValueError("the version lies outside the take")
    x, rate = sf.read(str(src), dtype="float32", always_2d=True)
    t0, t1, f0, f1 = box_of(box, len(x) / rate, rate)
    y = apply(x, rate, (t0, t1, f0, f1), op, gain_db)
    if not np.all(np.isfinite(y)):
        raise ValueError("the edit made samples that are not numbers: nothing written")
    peak = float(np.max(np.abs(y))) if y.size else 0.0
    hot = peak > 1.0
    what = (f"attenuated {gain_db:+g} dB" if op == "attenuate" else "healed")
    label = f"spectral · {what} · {_clock(t0)}–{_clock(t1)} · {_hz(f0)}–{_hz(f1)}"
    oid, k = "spectral-" + time.strftime("%Y%m%d-%H%M%S"), 2
    while (d / "derived" / oid).exists() or (d / "derived" / (oid + ".part")).exists():
        oid, k = oid.split("~")[0] + f"~{k}", k + 1
    tmpd = d / "derived" / (oid + ".part")
    tmpd.mkdir(parents=True)
    try:
        fname = s["name"] + (".wav" if hot else ".flac")
        sf.write(str(tmpd / fname), y, rate, subtype="FLOAT" if hot else "PCM_24")
        man = {"id": oid, "kind": "spectral", "parent": d.name, "source": path, "label": label, "lane": s["name"], "set": info["set"],
               "spectral": {"op": op, "box": {"t0": round(t0, 4), "t1": round(t1, 4), "f0": round(f0, 1), "f1": round(f1, 1)},
                            "from": path, "from_label": ver.get("label") or "", **({"gain_db": gain_db} if op == "attenuate" else {})},
               "files": [{"file": fname, "path": f"derived/{oid}/{fname}", "kind": "audio", "name": label, "source": path,
                          "seconds": round(len(y) / rate, 2)}],
               "created": time.strftime("%Y-%m-%d %H:%M")}
        if isinstance(ver.get("printed"), dict) and ver["printed"]:
            man["printed"] = ver["printed"]          # 3201: what a project printed into the version it was made from, set aside on it too
        if hot:
            man["said"] = [f"it peaks at {20 * math.log10(peak):+.1f} dBFS, over full scale: kept in floating point (32-bit WAV), nothing clipped"]
        Path(tmpd / "manifest.json").write_text(json.dumps(man, ensure_ascii=False, indent=2), encoding="utf-8")
        tmpd.rename(d / "derived" / oid)
    except Exception:
        shutil.rmtree(tmpd, ignore_errors=True)
        raise
    return man
