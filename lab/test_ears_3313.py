"""HERESY 3313: the compare window's «two ears» streams (ears_stream.py): two takes share their latents when the shorter's latents.f32 is the longer's start byte for byte (another seed or a missing file: not), the second one's lag found to the sample by the lab's own alignment, the louder brought down to the quieter and never the quieter up; the stream a 24-bit WAV on the first one's timeline, each ear exactly its version's L, R or (L+R)/2 times its gain on the nearest 24-bit step, the second read at its lag, any Range the same bytes as the whole, a version's end silence; Opus the whole layout encoded; the headphones' check noise left, then right. Temporary folders, nothing of the Studio's touched.
    .venv/bin/python lab/test_ears_3313.py"""
import io
import json
import os
import shutil
import struct
import sys
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
os.environ["CUDA_VISIBLE_DEVICES"] = ""
import byte_ranges  # noqa: E402
import ears_stream as es  # noqa: E402

bad, n_ok = [], 0


def check(what, ok, got=""):
    global n_ok
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:600] + ")"))
    if ok:
        n_ok += 1
    else:
        bad.append(what)


class H:
    """a request handler as far as send() uses it"""
    def __init__(self, rng="", method="GET"):
        self.headers, self.command, self.wfile, self.code, self.h = ({"Range": rng} if rng else {}), method, io.BytesIO(), 0, {}

    def send_response(self, c):
        self.code = c

    def send_header(self, k, v):
        self.h[k] = v

    def end_headers(self):
        pass


def latents(folder, frames, seed):
    rng = np.random.default_rng(seed)
    head = struct.pack("<iii", 2, frames, 64)
    (folder / "latents.f32").write_bytes(head + rng.standard_normal(frames * 64).astype("<f4").tobytes())


def pcm24(raw):
    b = np.frombuffer(raw, np.uint8).reshape(-1, 3).astype(np.int32)
    k = b[:, 0] | (b[:, 1] << 8) | (b[:, 2] << 16)
    return np.where(k >= 1 << 23, k - (1 << 24), k)


tmp = Path(tempfile.mkdtemp(prefix="ears-3313-"))
try:
    R = 48000
    n = 31 * R                                             # past the 8 MB of one answer (about 29 s), and room for the alignment's 20 s window
    rng = np.random.default_rng(7)
    t = np.arange(n) / R
    # a «song»: a noise band and two tones whose loudness moves, left and right apart
    base = np.convolve(rng.standard_normal(n + 64), np.ones(64) / 64, "same")[:n] * 0.5
    L = 0.3 * np.sin(2 * np.pi * 220 * t) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.7 * t)) + base
    Rt = 0.25 * np.sin(2 * np.pi * 330 * t + 0.4) * (0.6 + 0.4 * np.cos(2 * np.pi * 0.5 * t)) + 0.8 * base
    x1 = np.stack([L, Rt], 1) * 0.8
    LAG = 37
    x2 = np.zeros_like(x1)
    x2[LAG:] = x1[:-LAG] * 0.5 + 0.002 * rng.standard_normal((n - LAG, 2))   # another decoder: 37 samples late, 6 dB quieter, a little different
    d1, d2, d3, d4 = (tmp / k for k in ("a", "b", "c", "d"))
    for d in (d1, d2, d3, d4):
        d.mkdir()
    sf.write(str(d1 / "audio.wav"), x1, R, subtype="PCM_24")
    sf.write(str(d2 / "audio.wav"), x2, R, subtype="PCM_24")
    sf.write(str(d3 / "audio.wav"), x1[: n // 2], R, subtype="PCM_24")
    sf.write(str(d4 / "audio.wav"), x2, R, subtype="PCM_24")
    latents(d1, 300, 1)
    latents(d2, 300, 1)
    latents(d4, 300, 2)
    lat = (d1 / "latents.f32").read_bytes()
    (d3 / "latents.f32").write_bytes(struct.pack("<iii", 2, 150, 64) + lat[12:12 + 150 * 64 * 4])   # cut at a second: its latents' start

    # ---- the same latents
    check("the same latents.f32: the same", es.same_latents(d1, d2) == (True, ""), es.same_latents(d1, d2))
    check("a take cut at a second (its latents the other's start): the same", es.same_latents(d1, d3) == (True, ""), es.same_latents(d1, d3))
    check("another seed of the sound: not the same, «other»", es.same_latents(d1, d4) == (False, "other"), es.same_latents(d1, d4))
    check("a file of a tree (no folder) or a take with no latents: not the same, «no-latents»",
          es.same_latents(d1, None) == (False, "no-latents") and es.same_latents(tmp, d1) == (False, "no-latents"))
    (tmp / "e").mkdir()
    (tmp / "e" / "latents.f32").write_bytes(lat[:-4])
    check("a latents.f32 cut short is no latents", es.same_latents(d1, tmp / "e") == (False, "no-latents"))

    # ---- loudness: down, never up
    check("the louder brought down to the quieter, the quieter as it is", es.gains_db(-10.0, -16.0) == [-6.0, 0.0] and es.gains_db(-16.0, -10.5) == [0.0, -5.5], [es.gains_db(-10, -16), es.gains_db(-16, -10.5)])
    check("a loudness unknown: both as they are", es.gains_db(None, -12) == [0.0, 0.0])

    # ---- the pair: the lag to the sample, the loudness
    louds = [-11.0, -17.0]
    p = es.pair(d1 / "audio.wav", d2 / "audio.wav", d1, d2, loud=lambda i: louds[i], full=True)
    check("the pair: the same, the second's lag to the sample (37), likeness high, polarity the same", p["same"] and p["lag"] == LAG and p["likeness"] > 0.95 and p["polarity"] == "same", p)
    check("  each one's loudness and the gain that lowers the first by 6 dB", p["lufs"] == louds and p["gain_db"] == [-6.0, 0.0], p)
    d5, d6 = tmp / "f", tmp / "g"
    for d in (d5, d6):
        d.mkdir()
        latents(d, 300, 1)
    short = x1[: 4 * R]
    late = np.zeros_like(short)
    late[LAG:] = short[:-LAG] * 0.5
    sf.write(str(d5 / "audio.wav"), short, R, subtype="PCM_24")
    sf.write(str(d6 / "audio.wav"), late, R, subtype="PCM_24")
    p2 = es.pair(d5 / "audio.wav", d6 / "audio.wav", d5, d6, full=True)
    check("two short takes of one length (4 s, the loudest stretch anywhere): the lag still to the sample", p2["lag"] == LAG and p2["likeness"] > 0.99, p2)
    d7, d8 = tmp / "h", tmp / "i"
    for d in (d7, d8):
        d.mkdir()
        latents(d, 300, 1)
    tt = np.arange(4 * R) / R
    tone = np.stack([0.6 * np.sin(2 * np.pi * 220 * tt)] * 2, 1) + 0.017 * rng.standard_normal((4 * R, 2))
    tl = np.zeros_like(tone)
    tl[LAG:] = tone[:-LAG] * 0.5
    sf.write(str(d7 / "audio.wav"), tone, R, subtype="PCM_24")
    sf.write(str(d8 / "audio.wav"), tl, R, subtype="PCM_24")
    p3 = es.pair(d7 / "audio.wav", d8 / "audio.wav", d7, d8, full=True)
    check("a steady tone over a faint hiss (any period of the tone nearly as good): the lag still to the sample", p3["lag"] == LAG, p3)
    q = es.pair(d1 / "audio.wav", d4 / "audio.wav", d1, d4, loud=lambda i: louds[i], full=True)
    check("another seed: not the same, said, no lag measured", not q["same"] and q["why"] == "other" and q["lag"] is None and "other latents" in q["said"], q)

    # ---- the same music tokens (one AR's codes through two NAR saves, Viktor's P2 v2 probes): other latents, still a pair, the lag measured
    toks = [int(x) for x in rng.integers(0, 32768, 600)]
    dj, dk, dl, dm, dn = (tmp / k for k in ("j", "k", "l", "m", "n"))
    for d, seed, tk in ((dj, 2, toks), (dk, 3, toks), (dl, 4, [int(x) for x in rng.integers(0, 32768, 600)]), (dm, 5, toks[:300]), (dn, 6, toks[:40])):
        d.mkdir()
        latents(d, 300, seed)
        (d / "request.json").write_text(json.dumps({"semantic_tokens": ",".join(map(str, tk))}))
    sf.write(str(dj / "audio.wav"), short, R, subtype="PCM_24")
    sf.write(str(dk / "audio.wav"), late, R, subtype="PCM_24")
    check("the same music tokens, other latents: the same, on the tokens", es.basis(dj, dk) == (True, "", "tokens") and es.same_latents(dj, dk) == (False, "other"), [es.basis(dj, dk), es.same_latents(dj, dk)])
    check("  a take cut short (its tokens the other's start): the same; other tokens: «other»; under 100 tokens: none to compare",
          es.basis(dj, dm) == (True, "", "tokens") and es.basis(dj, dl) == (False, "other", "") and es.same_tokens(dj, dn) == (False, "no-tokens"), [es.basis(dj, dm), es.basis(dj, dl), es.same_tokens(dj, dn)])
    check("  the same latents say «latents» first (two decoders of one set)", es.basis(d1, d2) == (True, "", "latents"), es.basis(d1, d2))
    pt = es.pair(dj / "audio.wav", dk / "audio.wav", dj, dk, full=True)
    check("  the pair on the tokens: its basis said, the second's lag still found to the sample (two NAR saves may stand apart)", pt["same"] and pt["basis"] == "tokens" and pt["lag"] == LAG, pt)
    quick = es.pair(d1 / "audio.wav", d3 / "audio.wav", d1, d3)
    check("without full: the answer at once (the same, no lag yet)", quick["same"] and quick["lag"] is None and quick["frames"] == [n, n // 2], quick)

    # ---- the stream
    def stream(left, right, lag, gdb, rng_="", codec="", f2=d2):
        h = H(rng_)
        es.send(h, d1 / "audio.wav", f2 / "audio.wav", left, right, lag, gdb, byte_ranges.span, codec)
        return h

    h = stream("1L", "2R", LAG, [-6.0, 0.0])
    body = h.wfile.getvalue()
    hd = json.loads(h.h.get("X-Ruach-Ears", "{}"))
    total = 44 + n * 6
    check("a 24-bit stereo WAV at the first one's rate and length (its head says so), 206 capped at 8 MB with its Content-Range",
          body[:4] == b"RIFF" and struct.unpack("<HHIIHH", body[20:36]) == (1, 2, R, R * 6, 6, 24) and struct.unpack("<I", body[40:44])[0] == n * 6
          and h.code == 206 and h.h["Content-Range"] == f"bytes 0-{8 * 1024 * 1024 - 1}/{total}", [h.code, h.h.get("Content-Range")])
    check("  X-Ruach-Ears says the layout, the lag and the gains", hd == {"left": "1L", "right": "2R", "lag": LAG, "gain_db": [-6.0, 0.0], "rate": R}, hd)
    # the whole, piece by piece
    whole = bytearray()
    while len(whole) < total:
        hh = stream("1L", "2R", LAG, [-6.0, 0.0], f"bytes={len(whole)}-")
        whole += hh.wfile.getvalue()
    k = pcm24(bytes(whole[44:])).reshape(-1, 2)
    i1 = pcm24(sf.read(str(d1 / "audio.wav"), dtype="int32")[0].astype("<i4").view(np.uint8).reshape(-1, 4)[:, 1:].tobytes()).reshape(-1, 2)
    i2 = pcm24(sf.read(str(d2 / "audio.wav"), dtype="int32")[0].astype("<i4").view(np.uint8).reshape(-1, 4)[:, 1:].tobytes()).reshape(-1, 2)
    g1 = 10 ** (-6 / 20)
    wantL = np.floor(i1[:, 0] / 8388608.0 * g1 * 8388608.0 + 0.5)
    wantR = np.zeros(n)
    wantR[: n - LAG] = i2[LAG:, 1]
    check("the left ear exactly version 1's left channel times its gain (−6 dB) on the nearest 24-bit step, every sample", np.array_equal(k[:, 0], wantL), int(np.abs(k[:, 0] - wantL).max()))
    check("the right ear exactly version 2's right channel read 37 samples on (both on the first one's timeline), its end silence", np.array_equal(k[:, 1], wantR), int(np.abs(k[:, 1] - wantR).max()))
    # a Range in the middle is the whole's bytes
    mid = stream("1L", "2R", LAG, [-6.0, 0.0], "bytes=1000003-1300000")
    check("a Range in the middle: 206, the very bytes of the whole", mid.code == 206 and mid.wfile.getvalue() == bytes(whole[1000003:1300001]), mid.code)
    # mono sums, one version in both ears, gains never up
    m = stream("1M", "1M", 0, [6.0, 3.0])
    mk = pcm24(m.wfile.getvalue()[44:]).reshape(-1, 2)
    msum = np.floor((i1[: len(mk), 0] / 8388608.0 + i1[: len(mk), 1] / 8388608.0) * 0.5 * 8388608.0 + 0.5)
    check("M is (L+R)/2 of the version, in both ears; a gain asked over 0 dB stays 0 (never up)",
          np.array_equal(mk[:, 0], msum) and np.array_equal(mk[:, 1], msum) and json.loads(m.h["X-Ruach-Ears"])["gain_db"] == [0.0, 0.0])
    sw = stream("2M", "1M", LAG, [0.0, 0.0], "bytes=44-600043")
    sk = pcm24(sw.wfile.getvalue()).reshape(-1, 2)
    check("swapped (2 left, 1 right): the ears follow the layout", np.array_equal(sk[:, 1], np.floor((i1[:100000, 0] + i1[:100000, 1]) / 8388608.0 * 0.5 * 8388608.0 + 0.5))
          and np.array_equal(sk[:, 0], np.floor((i2[LAG:LAG + 100000, 0] + i2[LAG:LAG + 100000, 1]) / 8388608.0 * 0.5 * 8388608.0 + 0.5)))
    hd2 = H("", "HEAD")
    es.send(hd2, d1 / "audio.wav", d2 / "audio.wav", "1M", "2M", 0, [0, 0], byte_ranges.span)
    check("HEAD: the head alone, no body", hd2.code in (200, 206) and hd2.wfile.getvalue() == b"", hd2.code)
    past = stream("1M", "2M", 0, [0, 0], f"bytes={total}-")
    check("a Range past the end: 416 with its size", past.code == 416 and past.h.get("Content-Range") == f"bytes */{total}", past.code)
    for wrong in (("1X", "2M"), ("3M", "2M"), ("", "2M")):
        try:
            stream(wrong[0], wrong[1], 0, [0, 0])
            check(f"a wrong ear {wrong} refused", False)
        except ValueError:
            check(f"a wrong ear {wrong} refused", True)
    sf.write(str(tmp / "e" / "audio.wav"), x1[:R], 44100, subtype="PCM_24")
    try:
        es.send(H(), d1 / "audio.wav", tmp / "e" / "audio.wav", "1M", "2M", 0, [0, 0], byte_ranges.span)
        check("two versions at different rates refused", False)
    except ValueError as e:
        check("two versions at different rates refused", "rates" in str(e), e)

    # ---- Opus
    if shutil.which("ffmpeg"):
        o = stream("1M", "2M", LAG, [-6.0, 0.0], "", "opus")
        ob = o.wfile.getvalue()
        check("codec opus: the whole layout encoded, an Ogg stream", ob[:4] == b"OggS" and o.h["Content-Type"] == "audio/ogg" and len(ob) > 10000, [ob[:4], len(ob)])
        o2 = stream("1M", "2M", LAG, [-6.0, 0.0], "bytes=100-199", "opus")
        check("  a Range of it from the copy kept in RAM", o2.code == 206 and o2.wfile.getvalue() == ob[100:200])
    else:
        print("  skip  codec opus: no ffmpeg here")

    # ---- lab.py's own: /ears and /listen?ears name the versions as /align does (a take by its name, a file of a tree by its path)
    import importlib.util
    spec = importlib.util.spec_from_file_location("lab_under_test", HERE / "lab.py")
    lab = importlib.util.module_from_spec(spec)
    _reader = sys.modules.get("reader")
    sys.modules["reader"] = None                       # the lab imported without its Reader (as test_eq_presets_3307.py does)
    try:
        spec.loader.exec_module(lab)
    finally:
        if _reader is not None:
            sys.modules["reader"] = _reader
        else:
            sys.modules.pop("reader", None)
    lab.OUTPUTS = tmp
    for d in (d1, d2, d4):
        (d / "request.json").write_text("{}")
    es._PAIR.clear()                                   # the pairs above were measured with made-up loudness: the lab's own now
    r, fa, fb = lab.ears_of({"v1": "a", "v2": "b"}, full=True)
    check("lab.ears_of: two takes by name, the same latents, the lag and the loudness measured by the lab's own loudness_of (the louder lowered)",
          r["same"] and r["lag"] == LAG and fa == d1 / "audio.wav" and fb == d2 / "audio.wav" and r["lufs"][0] > r["lufs"][1] and r["gain_db"][0] < -5 and r["gain_db"][1] == 0, r)
    r2 = lab.ears_of({"v1": "a", "v2": "d"})[0]
    check("lab.ears_of: another seed, not the same (quick, nothing measured)", not r2["same"] and r2["why"] == "other" and r2["lag"] is None, r2)
    try:
        lab.ears_of({"v1": "a", "v2": "zz"})
        check("lab.ears_of: a take not there refused", False)
    except FileNotFoundError:
        check("lab.ears_of: a take not there refused", True)

    # ---- lab.py's routes themselves, through its own request handler (no socket: the answer read back from the bytes it writes)
    import email.message

    def route(path, rng=""):
        h = object.__new__(lab.Handler)
        hd = email.message.Message()
        hd["Host"] = "127.0.0.1:41870"
        if rng:
            hd["Range"] = rng
        h.path, h.command, h.headers, h.wfile, h.rfile = path, "GET", hd, io.BytesIO(), io.BytesIO()
        h.request_version, h.requestline, h.client_address, h.close_connection = "HTTP/1.1", "GET " + path, ("127.0.0.1", 0), True
        h.log_message = lambda *a: None
        h.do_GET()
        raw = h.wfile.getvalue()
        head, _, body = raw.partition(b"\r\n\r\n")
        lines = head.decode("latin-1").split("\r\n")
        return int(lines[0].split()[1]), {l.split(": ", 1)[0]: l.split(": ", 1)[1] for l in lines[1:] if ": " in l}, body

    c1, _h1, b1 = route("/ears?v1=a&v2=b")
    c2, _h2, b2 = route("/ears?v1=a&v2=d&full=1")
    check("GET /ears: the same latents said at once (200), another seed «other»", c1 == 200 and json.loads(b1)["same"] and c2 == 200 and json.loads(b2)["why"] == "other", [c1, b1[:120], c2, b2[:120]])
    c3, h3, b3 = route("/listen?ears=1&v1=a&v2=b&left=1L&right=2R", "bytes=0-99")
    e3 = json.loads(h3.get("X-Ruach-Ears", "{}"))
    check("GET /listen?ears=1: 206, a WAV piece, the layout, the lag and the gain said", c3 == 206 and b3[:4] == b"RIFF" and len(b3) == 100 and e3.get("lag") == LAG and e3.get("left") == "1L" and e3.get("gain_db", [0])[0] < -5, [c3, h3, len(b3)])
    c4, _h4, b4 = route("/listen?ears=1&v1=a&v2=d")
    c5, h5, b5 = route("/listen?ears=check")
    c6, _h6, b6 = route("/listen?ears=1&v1=a&v2=b&left=3M")
    check("  other latents refused (409), the check a WAV (200), a wrong ear 415", c4 == 409 and c5 == 200 and h5.get("Content-Type") == "audio/wav" and b5[:4] == b"RIFF" and c6 == 415, [c4, b4[:100], c5, c6, b6[:100]])

    # ---- the headphones' check
    c = es.check()
    ck = pcm24(c[44:]).reshape(-1, 2) / 8388608.0
    rms = lambda v: float(np.sqrt(np.mean(v ** 2))) if len(v) else 0.0
    a, b = slice(int(0.35 * R), int(0.85 * R)), slice(int(1.35 * R), int(1.85 * R))
    check("the check: noise in the left ear first (right silent), then in the right (left silent), about −20 dBFS",
          0.07 < rms(ck[a, 0]) < 0.13 and rms(ck[a, 1]) == 0 and 0.07 < rms(ck[b, 1]) < 0.13 and rms(ck[b, 0]) == 0 and len(ck) == int(2.2 * R),
          [rms(ck[a, 0]), rms(ck[a, 1]), rms(ck[b, 1]), rms(ck[b, 0]), len(ck)])
    check("  the same noise every time", es.check() == c)
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print(f"\n{n_ok} ok, {len(bad)} failed")
sys.exit(1 if bad else 0)
