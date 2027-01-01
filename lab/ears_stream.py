"""HERESY 3313 (Viktor 07.12.2026 on the mockup «Сравнение на два уха»: «Я в ахуе от твоего мокапа… Внедряй.»): the compare window's «two ears», two versions made from the same latents (one music, two decoders) heard at once, one in each ear. Each layout is a stereo stream this module makes and an ordinary <audio> plays: no Web Audio in the page (HERESY 3290), and nothing done to the sound here beyond routing the channels and lowering the louder version to the quieter one.

  pair(...)   whether two takes share their latents (the shorter's latents.f32 is the longer's start, byte for byte: a take decoded again keeps its parent's latents, HERESY 1168, and one cut at a second keeps their start, 1169); with full, where the second one's music sits against the first's to the sample (the cross-correlation at full rate within a quarter of a second each way, read and overlapped by ab_compare as the lab's alignment does, HERESY 2000) and each one's integrated loudness (the caller's, lab.py's loudness_of, 1550), from which the gain that brings the louder down to the quieter, never the quieter up.
  send(...)   the stream: a 24-bit WAV at the first version's rate and length, its left channel from one version (its L, its R or its mono sum (L+R)/2) and its right from the same or the other, the second read at its lag so both ears stand on the first one's timeline to the sample, each sample times its version's gain on the nearest step of 24 bits (lift_stream.py's steps); any Range of it made from the same frames of the sources, nothing written to disk. codec opus or opus192: the whole stream encoded as listen.opus is, kept in RAM (the last KEEP).
  check()     the headphones' check: a short noise in the left ear, a pause, the same in the right.

    left=1M right=2M    which version and which of its channels each ear hears: 1L 1R 1M 2L 2R 2M
"""
import collections
import json
import math
import re
import struct
import subprocess
import threading
from pathlib import Path

import numpy as np
import soundfile as sf

import failwords
import lift_stream   # the 24-bit steps and their cut, the WAV head, the Opus rates
import winx          # nice where the system has it

DIM = 64                      # the engine's latent width (yue-server.cpp latents_save: [2][T_lat][64] as int32, then f32 time major)
EAR = re.compile(r"[12][LRM]")
KEEP = 6                      # Opus layouts kept in RAM: the four of one pair and two more
MOST = 0.25                   # s the alignment looks each way
BLOCK = 1 << 18               # frames read and laid out at a time for an Opus copy
_OPUS = collections.OrderedDict()
_OPUS_LOCK = threading.Lock()
_PAIR = {}
_PAIR_LOCK = threading.Lock()
MIN_TOKENS = 100              # music tokens two takes must share at least (a take cut short keeps the other's start)
SAY = {"no-latents": "one of the two keeps neither latents nor music tokens (made before HERESY 1168, imported, or a file of a tree)",
       "other": "the two were made from other latents and other music tokens (another music or another seed of the sound)",
       "rate": "the two are at different rates"}
NUM = re.compile(r"-?\d+")


def latents(folder):
    """(path, frames) of a take folder's latents.f32 when it is whole, else None"""
    if not folder:
        return None
    p = Path(folder) / "latents.f32"
    try:
        with open(p, "rb") as f:
            head = f.read(12)
        size = p.stat().st_size
    except OSError:
        return None
    if len(head) < 12:
        return None
    nd, frames, dim = struct.unpack("<iii", head)
    if nd != 2 or frames <= 0 or dim != DIM or size != 12 + frames * DIM * 4:
        return None
    return p, frames


def same_latents(d1, d2):
    """(same, why): the shorter one's latents the longer one's start, byte for byte"""
    a, b = latents(d1), latents(d2)
    if not a or not b:
        return False, "no-latents"
    left = min(a[1], b[1]) * DIM * 4
    with open(a[0], "rb") as fa, open(b[0], "rb") as fb:
        fa.seek(12)
        fb.seek(12)
        while left > 0:
            n = min(left, 1 << 20)
            if fa.read(n) != fb.read(n):
                return False, "other"
            left -= n
    return True, ""


def gains_db(l1, l2):
    """[d1, d2] dB: the louder one brought down to the quieter one, the quieter one as it is; both 0 when either loudness is unknown"""
    if l1 is None or l2 is None:
        return [0.0, 0.0]
    d = round(float(l1) - float(l2), 2)
    return [-d, 0.0] if d > 0 else [0.0, d]


def tokens(folder):
    """a take's music tokens: its request's semantic_tokens (the AR's codes, kept by a replay through another NAR save or the section editor's), else None"""
    if not folder:
        return None
    try:
        r = json.loads((Path(folder) / "request.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    t = r.get("semantic_tokens") if isinstance(r, dict) else None
    if isinstance(t, list):
        t = [str(x) for x in t]
    elif isinstance(t, str):
        t = NUM.findall(t)
    else:
        return None
    return t if len(t) >= MIN_TOKENS else None


def same_tokens(d1, d2):
    """(same, why): the shorter one's music tokens the longer one's start"""
    a, b = tokens(d1), tokens(d2)
    if not a or not b:
        return False, "no-tokens"
    n = min(len(a), len(b))
    return (True, "") if a[:n] == b[:n] else (False, "other")


def basis(d1, d2):
    """(same, why, basis): the same latents (two decoders of one set), else the same music tokens (two NAR saves, or decoders, of one AR's codes)"""
    same, why = same_latents(d1, d2)
    if same:
        return True, "", "latents"
    st, swhy = same_tokens(d1, d2)
    if st:
        return True, "", "tokens"
    return False, ("other" if "other" in (why, swhy) else "no-latents"), ""


def _stamp(p):
    try:
        st = Path(p).stat()
        return (str(p), st.st_mtime_ns, st.st_size)
    except OSError:
        return (str(p), 0, 0)


def pair(f1, f2, d1, d2, loud=None, full=False):
    """f1, f2: the two versions' audio; d1, d2: their take folders (None for a file of a tree); loud(i) → version i's LUFS or None.
    {same, why, basis («latents» or «tokens»), rate, frames} and, with full and the same, {lag, likeness, polarity, lufs, gain_db}: the lag measured on either
    basis (two NAR saves of one AR's codes may stand a few samples apart)"""
    key = (_stamp(f1), _stamp(f2)) + tuple(_stamp(Path(d) / n) if d else None for d in (d1, d2) for n in ("latents.f32", "request.json"))
    with _PAIR_LOCK:
        have = _PAIR.get(key)
        if have and (have.get("lag") is not None or not full or not have["same"]):
            return dict(have)
    i1, i2 = sf.info(str(f1)), sf.info(str(f2))
    same, why, on = basis(d1, d2)
    if same and i1.samplerate != i2.samplerate:
        same, why, on = False, "rate", ""
    r = {"same": same, "why": why, "basis": on, "said": SAY.get(why, ""), "rate": i1.samplerate, "frames": [i1.frames, i2.frames], "lag": None}
    if same and full:
        import ab_compare                                # the lab's own reading and overlap (HERESY 2000), at its own rate
        A, B = ab_compare.read(f1, seconds=150), ab_compare.read(f2, seconds=150)
        sr = ab_compare.SR
        # within a quarter of a second each way: two decoders of one set of latents, or two NAR saves of one AR's codes, stand a few milliseconds apart if at all, and a wider search could take a bar
        # of a looped song for the lag; to the sample at once (ab_compare.align's step of 8 samples then ±32 took the wrong period of a steady tone when its
        # grid missed the true peak by a few samples)
        lag, sign = best_lag(A, B, sr)
        sa, sb = ab_compare.overlap(A, B, lag)
        ma, mb = sa.mean(1), sb.mean(1) * sign
        like = round(float(np.dot(ma, mb) / max(math.sqrt(float(np.dot(ma, ma) * np.dot(mb, mb))), 1e-12)), 4)
        l1, l2 = (loud(0), loud(1)) if loud else (None, None)
        r.update(lag=int(round(lag * i1.samplerate / sr)), likeness=like, polarity="inverted" if sign < 0 else "same",
                 lufs=[l1, l2], gain_db=gains_db(l1, l2))
    with _PAIR_LOCK:
        _PAIR[key] = dict(r)
        while len(_PAIR) > 64:
            _PAIR.pop(next(iter(_PAIR)))
    return r


def best_lag(A, B, sr, most=None):
    """(lag, polarity): B[n + lag] answers A[n], lag within most seconds each way, found by the cross-correlation at full rate of ten loud seconds of the
    first (fewer in a short take) against the second over that stretch and the room for every lag"""
    from scipy.signal import correlate
    a, b = A.mean(1), B.mean(1)
    m = int((MOST if most is None else most) * sr)
    n = min(len(a), len(b))
    m = min(m, max(0, (n - sr // 4) // 2))
    w = min(10 * sr, n - 2 * m)
    if w <= 0:
        return 0, 1
    cs = np.concatenate(([0.0], np.cumsum(a ** 2)))
    sec = min(sr, len(a))
    e = cs[sec:] - cs[:-sec]
    s0 = int(np.clip(int(np.argmax(e)) + sec // 2 - w // 2, m, max(m, n - m - w)))
    c = correlate(b[s0 - m:s0 + w + m], a[s0:s0 + w], mode="valid", method="fft")
    j = int(np.argmax(np.abs(c)))
    return j - m, (1 if c[j] >= 0 else -1)


def parse(left, right):
    """'1M', '2M' → ((1, 'M'), (2, 'M')); ValueError for anything else"""
    out = []
    for e in (left, right):
        if not EAR.fullmatch(str(e or "")):
            raise ValueError("left and right: a version (1 or 2) and its channel (L, R or M), as 1M")
        out.append((int(e[0]), e[1]))
    return tuple(out)


def read(path, start, count):
    """count frames of path from start (before its start or past its end: silence), two channels (a mono file on both), float64"""
    out = np.zeros((count, 2))
    with sf.SoundFile(str(path)) as f:
        a, b = max(0, start), min(f.frames, start + count)
        if b > a:
            f.seek(a)
            x = f.read(b - a, dtype="float64", always_2d=True)
            if x.shape[1] == 1:
                x = np.repeat(x, 2, axis=1)
            out[a - start:a - start + len(x)] = x[:, :2]
    return out


def channel(x, which):
    return x[:, 0] if which == "L" else x[:, 1] if which == "R" else (x[:, 0] + x[:, 1]) * 0.5


def layout(f1, f2, ears, lag, g, start, count):
    """the stream's frames start…start+count as interleaved floats: each ear its version's channel, the second read lag frames on, times its gain"""
    src = {}
    for v, _c in ears:
        if v not in src:
            src[v] = read(f1, start, count) if v == 1 else read(f2, start + lag, count)
    y = np.empty(count * 2)
    for k, (v, c) in enumerate(ears):
        y[k::2] = channel(src[v], c) * g[v - 1]
    return y


def steps(y):
    """the nearest step of 24 bits, cut flat at full scale (lift_stream.lifted at a gain of 1)"""
    return lift_stream.lifted(y, 1.0)


def _head(h, total, span, ctype, said):
    part = span(h.headers.get("Range", ""), total)
    if part == "unsatisfiable":
        h.send_response(416)
        h.send_header("Content-Range", f"bytes */{total}")
        h.send_header("Content-Length", "0")
        h.end_headers()
        return None
    start, end = part if part else (0, total - 1)
    end = min(end, start + lift_stream.CAP - 1)
    capped = not part and end < total - 1
    h.send_response(206 if part or capped else 200)
    h.send_header("Content-Type", ctype)
    h.send_header("Accept-Ranges", "bytes")
    if part or capped:
        h.send_header("Content-Range", f"bytes {start}-{end}/{total}")
    h.send_header("Content-Length", str(end - start + 1))
    h.send_header("Cache-Control", "no-store")
    if said:
        h.send_header("X-Ruach-Ears", said)
    h.end_headers()
    return None if h.command == "HEAD" else (start, end)


def _opus(f1, f2, ears, lag, g, rate, frames, codec):
    key = (_stamp(f1), _stamp(f2), ears, lag, tuple(g), codec)
    with _OPUS_LOCK:
        if key in _OPUS:
            _OPUS.move_to_end(key)
            return _OPUS[key]
        pcm = bytearray()
        for s in range(0, frames, BLOCK):
            pcm += steps(layout(f1, f2, ears, lag, g, s, min(BLOCK, frames - s)))
        p = subprocess.run(winx.nice(10) + ["ffmpeg", "-v", "error", "-f", "s24le", "-ar", str(rate), "-ac", "2", "-i", "-",
                           "-c:a", "libopus", "-b:a", f"{lift_stream.KBPS[codec]}k", "-vbr", "on", "-application", "audio", "-f", "ogg", "-"],
                           input=bytes(pcm), capture_output=True, timeout=600)
        if p.returncode != 0 or not p.stdout:
            raise RuntimeError("ffmpeg: " + failwords.cause(p.stderr, "no output", code=p.returncode))
        _OPUS[key] = p.stdout
        while len(_OPUS) > KEEP:
            _OPUS.popitem(last=False)
        return p.stdout


def send(h, f1, f2, left, right, lag, gain_db, span, codec=""):
    """the layout to the request handler h, whole or the one Range it asks (span: byte_ranges.span), at most lift_stream.CAP bytes in one answer"""
    ears = parse(left, right)
    i1, i2 = sf.info(str(f1)), sf.info(str(f2))
    if i1.samplerate != i2.samplerate:
        raise ValueError(SAY["rate"])
    lag = int(lag or 0)
    if abs(lag) > 30 * i1.samplerate:
        raise ValueError("lag: thirty seconds at most")
    g = [10 ** (min(0.0, float(d)) / 20) for d in (list(gain_db or [0, 0]) + [0, 0])[:2]]   # never up
    rate, frames = i1.samplerate, i1.frames
    said = json.dumps({"left": left, "right": right, "lag": lag, "gain_db": [round(20 * math.log10(x), 2) for x in g], "rate": rate})
    if codec:
        if codec not in lift_stream.KBPS:
            raise ValueError("codec: opus or opus192")
        data = _opus(f1, f2, ears, lag, g, rate, frames, codec)
        se = _head(h, len(data), span, "audio/ogg", said)
        if se:
            _write(h, data[se[0]:se[1] + 1])
        return
    head = lift_stream.header(2, rate, frames)
    total = len(head) + frames * 6
    se = _head(h, total, span, "audio/wav", said)
    if not se:
        return
    start, end = se
    out = head[start:end + 1] if start < len(head) else b""
    d0, d1 = max(start, len(head)) - len(head), end + 1 - len(head)
    if d1 > d0:
        a, b = d0 // 6, (d1 + 5) // 6
        body = steps(layout(f1, f2, ears, lag, g, a, b - a))
        out += body[d0 - a * 6:d1 - a * 6]
    _write(h, out)


def _write(h, out):
    try:
        h.wfile.write(out)
    except (BrokenPipeError, ConnectionResetError):
        pass                                             # the element moved on (a seek, another layout)


def check(rate=48000):
    """the headphones' check as a 24-bit WAV: 0.3 s of silence, 0.6 s of noise in the left ear, 0.4 s of silence, 0.6 s in the right, 0.3 s of silence; the noise at about −20 dBFS RMS with 10 ms edges, the same noise every time"""
    rng = np.random.default_rng(3313)
    n = int(0.6 * rate)
    ramp = np.ones(n)
    e = int(0.01 * rate)
    ramp[:e] = np.sin(np.linspace(0, math.pi / 2, e)) ** 2
    ramp[-e:] = ramp[:e][::-1]
    burst = rng.uniform(-1, 1, n) * 0.173 * ramp          # uniform noise's RMS is 1/√3: 0.1 here
    gap = lambda s: np.zeros(int(s * rate))
    L = np.concatenate([gap(0.3), burst, gap(0.4), np.zeros(n), gap(0.3)])
    R = np.concatenate([gap(0.3), np.zeros(n), gap(0.4), burst, gap(0.3)])
    y = np.empty(len(L) * 2)
    y[0::2], y[1::2] = L, R
    return lift_stream.header(2, rate, len(L)) + steps(y)


def send_check(h, span):
    data = check()
    se = _head(h, len(data), span, "audio/wav", json.dumps({"check": ["L", "R"], "at": [0.3, 1.3], "seconds": 0.6}))
    if se:
        _write(h, data[se[0]:se[1] + 1])
