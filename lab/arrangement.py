"""HERESY 3486 · a new arrangement of a song, and the song's own voice laid over it (the idea is Fixou's, fixou5576, «INSTRU PRO», discussion 49).

The Musician sings a new instrumental over the song's own score, its vocal line made rests (YueInstrumental.rests). Measured 23.12.2026 on eight such
arrangements of four songs (4.6B v2, Multistep 64): the chords hold, the clock does not. The new take runs away from the song by 0.4 to 3 s, slowly,
and in four of the eight it left out or added whole bars (one to four). So a voice laid as it is never fits, and this file follows:

  follow()   where each moment of the song lies in the arrangement: the offset (new − song) as a hidden state a beat (Viterbi), drifting a little from
             beat to beat, jumping only at a cost, by whole bars cheaper; heard by the chroma and the onsets under 2 kHz together, then a fine step on
             those onsets. Its judge is what it never heard: the onsets over 2 kHz of the two, a window at a time, after the following.
  pieces()   the song's stretches between the jumps, each jump put at the quietest moment of the voice near it: bars the arrangement left out are left
             out of the voice too, bars it added stay without a voice; both are said, never hidden
  voice()    each piece stretched along the offsets (backing.warp: rubberband, the pitch kept, at most backing.LIMIT a beat), set as loud against the
             arrangement as it was against its own band, mixed and written with both stems (backing.levelled)

    python3 arrangement.py voice SPEC.json OUTDIR       SPEC: {arrangement, song, song_vocals, song_band, beat_s, bar_s, lane}; the report, one line of JSON"""
from __future__ import annotations

import json
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

import backing

SR, HOP = 22050, 256                                  # the onsets' rate: 86 a second
CHOP = 1024                                           # the chroma's and the states': 46 ms, the fine step goes under it
REACH = 12.0                                          # the furthest a moment may lie from its own second, either way
JUMP = 4.0                                            # what a jump costs, against a likeness of at most about 1.5 a beat; a quarter more a bar jumped
SURE_MS, SURE, LIKE = 50.0, 0.6, 0.3                  # sure: this share of the windows within 50 ms, and this likeness; measured, twelve arrangements against their own
                                                      # songs 0.78…1.00 and 0.43…0.75, twenty-three against other songs 0.00…0.41 and −0.14…0.19
MOST_BARS = 6                                         # and at most this many bars left out and added in all: past it the song is another one (measured: a take that
                                                      # added eight bars agreed on its beats in 94 % of the windows, and its chords lay on the wrong bars)


def clock_of(abc):
    """(a beat, a bar) in seconds by the score's own tempo and the meter most of it stands in; ValueError when it cannot be read"""
    import bargrid
    bars, _c, _k, _first, why = bargrid.score_marks(abc)
    if not bars:
        raise ValueError("the arrangement's score could not be read: " + (why or "it has none"))
    quarter = 60.0 / bargrid.prior_of({"abc": abc})[0]
    held = {}                                         # HERESY 3497: not the first bar's: a song may open with one bar of another meter
    for _at, length, meter in bars:
        held[tuple(meter)] = held.get(tuple(meter), 0) + length
    num, den = max(held, key=held.get)
    return quarter * 4 / den, quarter * 4 * num / den


def _heard(path):
    """(onsets under 2 kHz, onsets over it, chroma, seconds) of a file"""
    import librosa
    y, _ = librosa.load(str(path), sr=SR, mono=True)
    mag = np.abs(librosa.stft(y, n_fft=1024, hop_length=HOP))
    fq = librosa.fft_frequencies(sr=SR, n_fft=1024)

    def onsets(lo, hi):
        return np.maximum(0, np.diff(np.log1p(100 * mag[(fq >= lo) & (fq < hi)]), axis=1, prepend=0)).mean(0)
    return onsets(20, 2000), onsets(2000, 11025), librosa.feature.chroma_cqt(y=y, sr=SR, hop_length=CHOP), len(y) / SR


def _even(on):
    """the onsets at the chroma's rate, their slow part and their loudness taken out"""
    k = CHOP // HOP
    n = len(on) // k
    y = on[: n * k].reshape(n, k).max(1)
    w = int(SR / CHOP * 2) | 1
    m = np.convolve(y, np.ones(w) / w, "same")
    return (y - m) / (np.sqrt(np.convolve((y - m) ** 2, np.ones(w) / w, "same")) + 1e-6)


def _track(song, new, beat, bar):
    """(the beats' seconds in the arrangement, the offset at each, the likeness there): the best path through the offsets, a state a beat"""
    rate = SR / CHOP

    def unit(c):
        c = c - c.mean(0)
        return c / (np.linalg.norm(c, axis=0) + 1e-3)
    A, B, ea, eb = unit(song[2]), unit(new[2]), _even(song[0]), _even(new[0])
    na, nb, L = A.shape[1], B.shape[1], int(REACH * rate)
    off = np.arange(-L, L + 1)
    step = beat * rate
    T = int(nb / step)
    if T < 16:
        raise ValueError("too little music to follow")
    w = np.hanning(int(8 * step) | 1)
    w /= w.sum()
    at = np.minimum((np.arange(T) * step + step / 2).astype(int), nb - 1)
    S = np.empty((len(off), T))
    for i, o in enumerate(off):                       # the song at t − o against the arrangement at t, over eight beats about each beat
        s = np.full(nb, -0.1)
        lo, hi = max(0, o), min(nb, na + o)
        if hi > lo:
            s[lo:hi] = (A[:, lo - o: hi - o] * B[:, lo:hi]).sum(0)
            m = min(hi, len(eb), len(ea) + o)
            if m > lo:
                s[lo:m] += np.clip(ea[lo - o: m - o] * eb[lo:m], -2, 4) / 8
        S[i] = np.convolve(s, w, "same")[at]
    per = bar * rate
    dist = np.abs(off[:, None] - off[None])
    whole = np.abs(dist / per - np.round(dist / per)) * per
    cost = np.where(dist <= 2, np.array([0.0, 0.15, 0.5])[np.minimum(dist, 2)], JUMP * (1 + 0.25 * dist / per) + np.where((whole <= 2) & (dist > per / 2), 0.0, 1.5))
    V, back = S[:, 0] - 0.02 * np.abs(off) / rate, np.zeros((len(off), T), dtype=np.int32)
    for t in range(1, T):
        q = V[None, :] - cost
        back[:, t] = q.argmax(1)
        V = q[np.arange(len(off)), back[:, t]] + S[:, t]
    p = [int(V.argmax())]
    for t in range(T - 1, 0, -1):
        p.append(int(back[p[-1], t]))
    p = np.array(p[::-1])
    return (np.arange(T) + 0.5) * beat, off[p] / rate, S[p, np.arange(T)]


def _lags(a, b, t, src, at, win, reach):
    """how late a sounds against b about each moment of at, a read through the map t → src: [(seconds, likeness)]"""
    fr = SR / HOP
    n = len(b)
    w = np.interp(np.interp(np.arange(n) / fr, t, src) * fr, np.arange(len(a)), a)
    L, h, out = max(1, int(reach * fr)), int(win / 2 * fr), []
    for x in at:
        i = int(x * fr)
        lo, hi = max(L, i - h), min(n - L, i + h)
        if hi - lo < 50:
            out.append((0.0, -1.0))
            continue
        y = b[lo:hi] - b[lo:hi].mean()
        r = []
        for k in range(-L, L + 1):
            z = w[lo + k: hi + k]
            z = z - z.mean()
            r.append(float(np.dot(z, y) / (np.linalg.norm(z) * np.linalg.norm(y) + 1e-9)))
        k = int(np.argmax(r))
        out.append(((k - L) / fr, r[k]))
    return np.array(out)


def follow(song, new, beat, bar):
    """The song's file followed through the arrangement's: {t [s in the arrangement, a beat each], offset [new − song, s], jumps [index in t…],
    furthest_s, check {median_ms, p90_ms, within, windows}}"""
    from scipy.ndimage import gaussian_filter1d
    a, b = _heard(song), _heard(new)
    t, raw, like = _track(a, b, beat, bar)
    cut = [0] + [i for i in range(1, len(raw)) if abs(raw[i] - raw[i - 1]) > 2.5 * CHOP / SR] + [len(raw)]
    off = raw.copy()
    for x, y in zip(cut, cut[1:]):
        if y - x >= 8:
            off[x:y] = gaussian_filter1d(raw[x:y], 4, mode="nearest")
    g = np.array([i for i in range(8, len(t) - 8, 4) if not any(i - 8 < c < i + 8 for c in cut[1:-1])], dtype=int)
    if len(g):
        fine = _lags(a[0], b[0], t, t - off, t[g], 16 * beat, 0.45 * beat)
        for x, y in zip(cut, cut[1:]):
            s = [(t[i], v[0]) for i, v in zip(g, fine) if x <= i < y]
            if len(s) >= 3:
                sx, sy = map(np.array, zip(*s))
                sy = np.array([np.median(sy[max(0, i - 2): i + 3]) for i in range(len(sy))])
                off[x:y] += np.interp(t[x:y], sx, sy)
        ms = np.abs(_lags(a[1], b[1], t, t - off, t[g], 16 * beat, 0.45 * beat)[:, 0]) * 1000
    else:
        ms = np.array([999.0])
    return {"t": t, "offset": off, "jumps": cut[1:-1], "furthest_s": round(float(np.max(np.abs(off))), 2), "likeness": round(float(np.median(like)), 2),
            "seconds": [round(a[3], 2), round(b[3], 2)],
            "check": {"median_ms": round(float(np.median(ms))), "p90_ms": round(float(np.percentile(ms, 90))), "within": round(float(np.mean(ms <= SURE_MS)), 2), "windows": len(g)}}


def sure(fo, bar):
    """whether the arrangement is the song's: its beats, its chords, and few bars changed, each jump a whole number of them"""
    hop = [float(fo["offset"][j] - fo["offset"][j - 1]) / bar for j in fo["jumps"]]
    return bool(fo["check"]["within"] >= SURE and fo["likeness"] >= LIKE and all(abs(h - round(h)) <= 0.2 for h in hop) and sum(abs(h) for h in hop) <= MOST_BARS + 0.5)


def pieces(fo, level, rate, bar):
    """The pieces the voice is cut to: [{new [from, to], knots [[song_s, new_s]…]}] and what was left out or added: [{at (s of the song), new_s, bars
    (− left out, + added), voiced (share of the left-out stretch where the voice sounds)}]. level: the voice's level (linear) at rate a second."""
    t, off, end = fo["t"], fo["offset"], fo["seconds"][1]
    loudest = float(level.max()) if len(level) else 0.0

    def lv(s):
        i = int(round(s * rate))
        return float(level[i]) if 0 <= i < len(level) else 0.0
    edges, said = [0.0], []
    for j in fo["jumps"]:
        before, after = float(off[j - 1]), float(off[j])
        mid = (t[j - 1] + t[j]) / 2
        lo, hi = max(edges[-1] + 0.5, mid - bar), min(end - 0.5, mid + bar)
        cand = np.arange(lo, hi, 0.02) if hi > lo else np.array([mid])
        x = float(min(cand, key=lambda s: (max(lv(s - before), lv(s - after)) / (loudest or 1.0) + 0.02 * abs(s - mid) / bar)))
        edges.append(x)
        a, b = sorted((x - before, x - after))        # the song's stretch the jump goes over (left out), or sings twice (added)
        seg = level[max(0, int(a * rate)): max(0, int(b * rate))]
        said.append({"at": round(a, 2), "to": round(b, 2), "new_s": round(x, 2), "bars": int(round((after - before) / bar)),
                     "voiced": round(float(np.mean(seg > 0.05 * loudest)), 2) if len(seg) and loudest else 0.0})
    edges.append(end)
    out, js, sung = [], [0] + list(fo["jumps"]) + [len(t)], 0.0
    for k in range(len(edges) - 1):
        a, b = edges[k], edges[k + 1]
        ti, oi = t[js[k]: js[k + 1]], off[js[k]: js[k + 1]]
        n = np.unique(np.concatenate([[a], ti[(ti > a + 0.05) & (ti < b - 0.05)], [b]]))
        o = np.interp(n, ti, oi)
        s = n - o
        # sung: the song's second the voice has come to: bars added, it waits there for its own place, never sung twice
        keep = s > sung + 1e-3
        if s[0] < sung and keep.any():                # HERESY 3497: a knot of its own there, or the voice up to the next beat would be lost
            n, s = np.concatenate([[np.interp(sung, s, n)], n[keep]]), np.concatenate([[sung], s[keep]])
        if s[0] >= sung - 1e-3 and len(s) >= 2:       # a piece that lies in the added bars whole has nothing left to sing
            out.append({"new": [round(float(n[0]), 4), round(float(b), 4)], "knots": [[round(float(p), 4), round(float(q), 4)] for p, q in zip(s, n)]})
            sung = float(s[-1])
    return out, said


def lay(vocals, fo, parts, frames, tmp, limit=backing.LIMIT):
    """The voice [frames, 2] at backing.RATE on the arrangement's seconds: each piece stretched along its knots and joined with 30 ms fades; and
    (the tempos' least and most, the beats the limit held)"""
    import soundfile as sf
    R = backing.RATE
    y, tempos, held = np.zeros((frames, 2), dtype=np.float32), [1.0], 0
    fade = int(0.03 * R)
    for k, p in enumerate(parts):
        knots = p["knots"]
        s0, n0 = knots[0]
        src, dst = Path(tmp) / f"piece{k}.wav", Path(tmp) / f"laid{k}.wav"
        a, b = int(s0 * R), min(len(vocals), int((knots[-1][0] + 0.5) * R))
        n1 = min(frames, int(p["new"][1] * R) + fade // 2)
        i0 = int(n0 * R)
        if b - a < R // 2 or n1 - i0 < R // 2:
            continue
        sf.write(str(src), vocals[a:b], R, subtype="FLOAT")
        pl = backing.plan([[s - s0, n - n0] for s, n in knots], limit)
        tempos += [r for _q, r in pl["segments"]]
        held += len(pl["held"])
        backing.warp(src, dst, pl["segments"], 0.0, n1 - i0)
        x, _ = backing.load(dst)
        x = backing.fit(backing.stereo(x), n1 - i0).copy()
        ramp = 0.5 - 0.5 * np.cos(np.pi * np.arange(fade) / fade)
        if k:
            x[:fade] *= ramp[:, None]
        if k < len(parts) - 1:
            x[-fade:] *= ramp[::-1, None]
        y[i0:n1] += x.astype(np.float32)
    return y, {"min": round(min(tempos), 4), "max": round(max(tempos), 4)}, held


def voice(spec, outdir):
    """The song's voice laid on its new arrangement: vocals.flac, instrumental.flac and audio.wav in outdir, as backing.voice writes them. → the report"""
    t0 = time.time()
    R = backing.RATE
    back = backing.stereo(backing.load(spec["arrangement"], R)[0])
    tv = backing.stereo(backing.load(spec["song_vocals"], R)[0])
    tb = backing.stereo(backing.load(spec["song_band"], R)[0])
    where = backing.span(tv, R)
    # HERESY 3497: a song nobody sings leaves the splitter's ghost of its lead, far under the band: laid as the voice it was raised by tens of dB
    if not where or not backing.guide(backing.loud(tv, R), backing.loud(tb, R))["guide"]:
        raise ValueError("no voice was heard in the song: there is none to lay over the arrangement")
    beat, bar = float(spec.get("beat_s") or 0), float(spec.get("bar_s") or 0)
    if not beat:                                      # no score of either to say it: the beat heard, in fours
        import bargrid
        b = np.diff(bargrid.hear(spec["arrangement"])["beats"])
        if len(b) < 8:
            raise ValueError("neither a score nor a beat was found to follow the song by")
        beat = float(np.median(b))
        bar = 4 * beat
    fo = follow(spec["song"], spec["arrangement"], beat, bar)
    hop = R // 50
    m = np.abs(tv).max(axis=1)
    n = len(m) // hop
    level = np.sqrt(np.convolve((m[: n * hop].reshape(n, hop) ** 2).mean(1), np.ones(5) / 5, "same"))
    parts, said = pieces(fo, level, 50, bar)
    if not parts:
        raise ValueError("the song could not be followed in the arrangement")
    with tempfile.TemporaryDirectory(prefix="arrangement-voice-") as tmp:
        v, tempo, held = lay(tv, fo, parts, len(back), tmp)
    loud = backing.levelled(back, v, tv, tb, outdir)
    if spec.get("lane"):                              # for the DAW: the voice alone, as loud as it stands against the arrangement as it is
        import soundfile as sf
        x, _ = sf.read(str(Path(outdir) / "vocals.flac"), dtype="float64", always_2d=True)
        x = x * 10 ** (loud["loudness"]["lowered_db"] / 20)
        over = float(np.max(np.abs(x))) / 0.99
        sf.write(str(Path(outdir) / "voice.flac"), x / max(1.0, over), R, subtype="PCM_24")
        loud["lane_lowered_db"] = round(20 * float(np.log10(max(1.0, over))), 2)
    o = fo["offset"]
    return dict({"seconds": round(len(back) / R, 3), "voice": [round(where[0], 2), round(where[1], 2)], "way": "followed", "pieces": len(parts), "changed": said,
                 "offset_s": {"start": round(float(o[0]), 2), "end": round(float(o[-1]), 2), "furthest": fo["furthest_s"]}, "tempo": tempo, "held": held,
                 "limit": backing.LIMIT, "check": fo["check"], "likeness": fo["likeness"], "sure": sure(fo, bar), "bar_s": round(bar, 3),
                 "stretcher": backing.stretcher()}, **loud, took=round(time.time() - t0, 1))


def main(argv):
    if len(argv) == 3 and argv[0] == "voice":
        print(json.dumps(voice(json.loads(Path(argv[1]).read_text(encoding="utf-8")), argv[2]), ensure_ascii=False))
        return 0
    print(__doc__.strip().splitlines()[-1], file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
