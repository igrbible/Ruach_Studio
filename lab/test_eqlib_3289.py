"""HERESY 3289 (Viktor 06.12.2026: «Я абсолютно против Web Audio»; and the one equalizer for the players, the Musician and the Refiner): the Studio's
one equalizer library is the same twice. The page's heresy-eqlib.js and the lab's eqlib.py carry the same 30 bands, the same 33 presets (names, groups,
whys, sources, gains), the same coefficients and the same curve; the page's worker (heresy-rsaudio.js, its own source run under node) and the lab's
stream (lift_stream.py) make the same 24-bit samples of one sound with one curve and one lift, to a step of 24 bits; a piece of the stream asked by
Range is the whole pass's own piece; the stream says the curve it was made with; Opus at 192 kbit/s is asked by codec=opus192.
    .venv/bin/python lab/test_eqlib_3289.py   (node from PATH or ~/.nvm; without node, the page's half is skipped and said)"""
import glob
import io
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import byte_ranges  # noqa: E402
import eqlib  # noqa: E402
import lift_stream  # noqa: E402

CONSOLE = HERE.parent / "build" / "tools" / "console"
fails = 0


def check(what, ok, said=""):
    global fails
    fails += not ok
    print(("PASS " if ok else "FAIL ") + what + ("" if ok else f"  ({str(said)[:400]})"))


def node():
    n = shutil.which("node")
    if n:
        return n
    found = sorted(glob.glob(os.path.expanduser("~/.nvm/versions/node/v*/bin/node")))
    return found[-1] if found else None


# a sound: three seconds of two channels at 48 kHz, tones and noise near full scale, as 24-bit steps (exact in Float32, as a decoder hands them on)
RATE, SEC = 48000, 3
rng = np.random.default_rng(3289)
t = np.arange(RATE * SEC) / RATE
L = 0.55 * np.sin(2 * np.pi * 41 * t) + 0.25 * np.sin(2 * np.pi * 3170 * t) + 0.12 * rng.standard_normal(len(t))
R = 0.45 * np.sin(2 * np.pi * 97 * t + 1) + 0.3 * np.sin(2 * np.pi * 9100 * t) + 0.12 * rng.standard_normal(len(t))
K = np.clip(np.round(np.stack([L, R], 1) * 8388608), -8388607, 8388607).astype(np.int32)   # frames × 2
X = K.reshape(-1) / 8388608.0
PRESET = next(p for p in eqlib.PRESETS if p["id"] == "v_shape")
PRE, G_LIFT = -3.2, 1.5
EQ = (PRE, tuple(PRESET["gains"]))


def int24(raw):
    b = np.frombuffer(raw, np.uint8).reshape(-1, 3).astype(np.int32)
    k = b[:, 0] | (b[:, 1] << 8) | (b[:, 2] << 16)
    return np.where(k >= 1 << 23, k - (1 << 24), k)


# the lab's whole pass: the curve, the lift, the steps and their cut
lab_whole = int24(lift_stream.lifted(eqlib.Shaper(PRE, PRESET["gains"], RATE, 2).run(X), G_LIFT))

N = node()
if not N:
    print("skip the page's half: no node here")
else:
    js = r"""
const fs = require("fs"), vm = require("vm");
global.window = {}; global.Worker = function () {}; global.Blob = function () {}; global.URL = { createObjectURL: function () { return ""; } };
require(process.argv[2] + "/heresy-eqlib.js"); require(process.argv[2] + "/heresy-rsaudio.js");
const E = window.RuachEq, A = window.RuachStudioAudio, inp = JSON.parse(fs.readFileSync(process.argv[3], "utf8"));
const co = []; for (const r of [44100, 48000, 96000]) for (const f of E.bands) for (const g of [-12, -3.5, 0.5, 6, 12]) co.push(E.coefs(f, g, r));
const out = { bands: E.bands, bw: E.bw, presets: E.presets.map(p => [p.id, p.name, p.group, p.why, p.source, p.gains]), groups: E.groups, co: co,
  peak: E.presets.map(p => E.peak(p.gains)), auto: E.presets.map(p => E.autoPre(p.gains)), resp: Array.from(E.respDb(inp.gains, inp.hz)),
  param: A.streamUrl("x", 1.5, "opus192", { pre: inp.pre, g: inp.gains }), wav: null };
// the page's own worker, its source as heresy-rsaudio.js gives it, run here
const box = { postMessage: function (m) { box.got = m; }, Math: Math, Float64Array: Float64Array, Float32Array: Float32Array, Uint8Array: Uint8Array, ArrayBuffer: ArrayBuffer, DataView: DataView, Date: Date, isFinite: isFinite, String: String };
vm.createContext(box); vm.runInContext(A.workerSource(), box);
const n = inp.k.length / 2, l = new Float32Array(n), r = new Float32Array(n);
for (let i = 0; i < n; i++) { l[i] = inp.k[2 * i] / 8388608; r[i] = inp.k[2 * i + 1] / 8388608; }
box.onmessage({ data: { id: 1, g: inp.g, eq: { pre: inp.pre, f: E.bands, g: inp.gains }, chs: [l, r], rate: inp.rate } });
out.wav = Buffer.from(box.got.wav).toString("base64"); out.bandsRun = box.got.bands; out.clipped = box.got.clipped;
console.log(JSON.stringify(out));"""
    tmp = Path(tempfile.mkdtemp(prefix="t3289-"))
    hz = list(np.geomspace(1, 23900, 300))
    (tmp / "in.json").write_text(json.dumps({"k": K.reshape(-1).tolist(), "rate": RATE, "g": G_LIFT, "pre": PRE, "gains": list(PRESET["gains"]), "hz": hz}))
    (tmp / "t.js").write_text(js)
    p = subprocess.run([N, str(tmp / "t.js"), str(CONSOLE), str(tmp / "in.json")], capture_output=True, text=True)
    if p.returncode != 0:
        check("the page's library and worker run under node", False, p.stderr[-600:])
    else:
        o = json.loads(p.stdout)
        check("the bands: the 30 ISO third-octave centres in both, a third of an octave wide", o["bands"] == list(eqlib.EQ_F) and len(o["bands"]) == 30 and o["bw"] == eqlib.EQ_BW,
              (o["bands"], o["bw"]))
        pp = [[q["id"], q["name"], q["group"], q["why"], q["source"], list(q["gains"])] for q in eqlib.PRESETS]
        diff = [a[0] for a, b in zip(o["presets"], pp) if a != b]
        check(f"the {len(pp)} presets the same in both: names, groups, whys, sources and the 30 gains; the groups too",
              o["presets"] == pp and len(pp) == 33 and o["groups"] == list(eqlib.GROUPS), diff or (len(o["presets"]), len(pp)))
        co = [eqlib.coefs(f, g, r) for r in (44100, 48000, 96000) for f in eqlib.EQ_F for g in (-12, -3.5, 0.5, 6, 12)]
        d = max(abs(a - b) for x, y in zip(o["co"], co) for a, b in zip(x, y))
        check("the coefficients the same in both at 44.1, 48 and 96 kHz, every band at five gains (largest difference %.3g)" % d, d <= 1e-15, d)
        pk = [eqlib.peak(q["gains"]) for q in eqlib.PRESETS]
        dp = max(abs(a - b) for a, b in zip(o["peak"], pk))
        check("the curve's highest point (1 Hz to under Nyquist) and the preamp's Auto the same in both", dp < 1e-9 and o["auto"] == [eqlib.auto_pre(q["gains"]) for q in eqlib.PRESETS],
              (dp, o["auto"][:6]))
        dr = float(np.max(np.abs(np.array(o["resp"]) - eqlib.resp_db(PRESET["gains"], hz))))
        check("the drawn curve the same in both (largest difference %.3g dB)" % dr, dr < 1e-9, dr)
        q = dict(x.split("=", 1) for x in o["param"].split("?", 1)[1].split("&"))
        check("the stream's address carries the curve and Opus 192 (eq=PRE,G1,…,G30)", q.get("codec") == "opus192" and q.get("lift") == "1.5" and eqlib.parse(q.get("eq")) == EQ, o["param"])
        page = int24(__import__("base64").b64decode(o["wav"])[44:])
        dd = np.abs(page - lab_whole)
        check("the page's worker and the lab make the same samples of one sound with one curve and one lift: at most a step of 24 bits apart "
              f"({int((dd > 0).sum())} of {dd.size} differ, by {int(dd.max())}; {o['bandsRun']} bands run, {o['clipped']} cut at full scale)",
              dd.size == lab_whole.size and int(dd.max()) <= 1 and o["bandsRun"] == sum(1 for g in PRESET["gains"] if g), (int(dd.max()), dd.size, lab_whole.size))
    shutil.rmtree(tmp, ignore_errors=True)


# the lab's stream: a WAV of the sound, asked whole and by Range, through lift_stream.send as the lab sends it
class H:
    def __init__(self, rng_=""):
        self.headers, self.command, self.wfile, self.head, self.code = {"Range": rng_} if rng_ else {}, "GET", io.BytesIO(), {}, 0

    def send_response(self, c):
        self.code = c

    def send_header(self, k, v):
        self.head[k] = v

    def end_headers(self):
        pass


tmp = Path(tempfile.mkdtemp(prefix="t3289w-"))
wav = tmp / "audio.wav"
data = K.astype("<i4").view(np.uint8).reshape(-1, 4)[:, :3].tobytes()
wav.write_bytes(lift_stream.header(2, RATE, len(K)) + data)
text = eqlib.param(PRE, PRESET["gains"])
h = H()
lift_stream.send(h, wav, G_LIFT, byte_ranges.span, "", text)
whole = int24(h.wfile.getvalue()[44:])
check("the stream whole: the lab's whole pass, sample for sample, and its curve said back (X-Ruach-Eq)",
      h.code == 200 and np.array_equal(whole, lab_whole) and eqlib.parse(h.head.get("X-Ruach-Eq", "")) == EQ, (h.code, h.head.get("X-Ruach-Eq")))
start = 44 + 6 * (RATE * 2 + 12345)              # a piece from 2.26 s on: made from three seconds before it (here the start), those dropped
h2 = H(f"bytes={start}-{start + 6 * 20000 - 1}")
lift_stream.send(h2, wav, G_LIFT, byte_ranges.span, "", text)
piece = int24(h2.wfile.getvalue())
k0 = (start - 44) // 3
dd = np.abs(piece - lab_whole[k0:k0 + len(piece)])
check(f"a piece of the stream asked by Range is the whole pass's own piece, to a step of 24 bits ({int(dd.max()) if dd.size else '-'})",
      h2.code == 206 and dd.size == 40000 and int(dd.max()) <= 1, (h2.code, dd.size))
long = tmp / "long.wav"                          # a piece past the warm-up's reach: 10 s in, made from 7 s
K2 = np.concatenate([K] * 4)
long.write_bytes(lift_stream.header(2, RATE, len(K2)) + K2.astype("<i4").view(np.uint8).reshape(-1, 4)[:, :3].tobytes())
ref = int24(lift_stream.lifted(eqlib.Shaper(PRE, PRESET["gains"], RATE, 2).run(K2.reshape(-1) / 8388608.0), G_LIFT))
s3 = 44 + 6 * RATE * 10
h3 = H(f"bytes={s3}-{s3 + 6 * 9600 - 1}")
lift_stream.send(h3, long, G_LIFT, byte_ranges.span, "", text)
p3 = int24(h3.wfile.getvalue())
d3 = np.abs(p3 - ref[(s3 - 44) // 3:(s3 - 44) // 3 + len(p3)])
check(f"a piece ten seconds in, its bands' memory rebuilt from three seconds before it: the whole pass's own, to a step of 24 bits ({int(d3.max())})",
      d3.size == 19200 and int(d3.max()) <= 1, d3.size)
h4 = H()
lift_stream.send(h4, wav, 1, byte_ranges.span, "", "")
check("no curve and no lift: the stream is the file's own samples", np.array_equal(int24(h4.wfile.getvalue()[44:]), K.reshape(-1)) and "X-Ruach-Eq" not in h4.head)
# HERESY 3292: a 16-bit sample as Chromium's decoder hands it on (Float32, positives over 32767, negatives over 32768), so the page's copy of a
# 16-bit take and the lab's stream of it start from the same numbers (they were up to 175 steps of 24 bits apart with Warmer)
k16 = np.array([-32768, -16384, -1, 0, 1, 12345, 16384, 32767], "<i2")
want = np.where(k16 < 0, k16.astype(np.float32) * np.float32(2 ** -15), k16.astype(np.float32) * (np.float32(1) / np.float32(32767))).astype(np.float32)
got = lift_stream.samples(k16.tobytes(), 1, 16)
check("a 16-bit sample read as the browser reads it: −32768 is −1, 32767 is 1, each in Float32 as Chromium makes it",
      np.array_equal(got, want.astype(np.float64)) and got[0] == -1.0 and got[-1] == 1.0, list(zip(got.tolist(), want.tolist())))
for bad in ("1,2,3", "0," + ",".join(["13"] * 30), "x" * 5):
    try:
        lift_stream.eq_parse(bad)
        check(f"a curve out of bounds refused ({bad[:12]}…)", False)
    except ValueError:
        check(f"a curve out of bounds refused ({bad[:12]}…)", True)
check("a flat curve with no preamp is no curve: the file's own path", lift_stream.eq_parse("0," + ",".join(["0"] * 30)) is None)
if shutil.which("ffmpeg"):
    o128, o192 = lift_stream.opus(wav, 1.0, EQ, "opus"), lift_stream.opus(wav, 1.0, EQ, "opus192")
    check(f"Opus with the curve at 128 and at 192 kbit/s ({len(o128)} and {len(o192)} bytes): the 192 larger", o192[:4] == b"OggS" and len(o192) > len(o128) * 1.2, (len(o128), len(o192)))
else:
    print("skip Opus: no ffmpeg here")
shutil.rmtree(tmp, ignore_errors=True)
print("FAILED %d" % fails if fails else "all passed")
sys.exit(1 if fails else 0)
