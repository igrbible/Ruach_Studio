#!/usr/bin/env python3
"""Stand-in for yue-server's HTTP API, to test the console page with no engine.

No GPU and no models: runs are simulated by one worker thread (FIFO, like the
real server), which prints the real server's log lines on /logs over a few
seconds and saves every take as a short sine WAV in the library folder.
Python standard library only; binds 127.0.0.1.

  python3 tools/mock_server.py                      # http://127.0.0.1:41869
  python3 tools/mock_server.py --port 0 --reset     # any free port, empty library

Serves build/tools/public/index.html at / (build it with ./build.sh). The library lives
in tmp/mock-outputs unless --outputs names another folder under tmp/.

Test helpers that the real server does not have:
  GET  /mock/requests    every /synth and /transcribe request received, raw
  GET  /mock/info        where its library is, relative to the install ({"outputs": "tmp/..."})
  POST /mock/clear       forget them
  POST /mock/flags       {"transcriber": bool, "outputs": bool, "peaks": bool, "whisper": bool} switches any off or on (whisper: GET /lab/health's, HERESY 2955); HERESY 3108:
                         {"kv_fit": "<the engine's sentence>"} (HERESY 3163): each song of the next runs says the music cache was fitted to the card, its take's meta
                         {said, cache: q8_0, streams: 2} and its job's status kv_fit, as the engine does (3121); "" stops it. HERESY 3108:
                         {"score_warning": "<the engine's words>", "vocal_moved": N} (HERESY 3502, 3503): the next runs' songs and jobs say so; "" and 0 stop it
                         {"plan_broken": {seed: why}, "plan_scores": {seed: abc}} ("*": every seed): the music seeds whose planned score the guard refuses, and those
                         whose plan is the score given (a broken plan planned again as the engine does, plan_retries)
  POST /mock/stall       {"ms": N} every request but the checks' own waits until N ms from now (HERESY 2101: the line stalled); 0 ends it
  POST /mock/line       {"down": bits/s, "stalls": [[at_s, for_s], …], "paths": regex} (HERESY 3324): the bodies of the paths matched written at that rate, one
                         bucket shared by every connection as one radio link carries them all, and nothing at all through each stall (at_s from this
                         POST), no bytes owed after it; {"down": 0} ends it. DevTools' own throttling releases every byte it held the moment its
                         conditions change, so a stall made by changing them is no stall
  POST /mock/plan-hold   {"on": bool} a plan (plan_only) waits at its end until it is let go (two minutes at most): a run to reload under (HERESY 3022);
                         "score": true with it, every run's score waits before its last step, so a check sees that stage run however busy the machine is
  POST /lab/mock-k98     {"path", "times", "ms" | "status", "error"} the next writes to path held back ms (or answered status, its {"error"} the words
                         given, HERESY 2123), each sending kept (HERESY 2099)
  POST /mock/batch       {"status", "id", "items"} the Refiner's batch as GET /lab/chain/batch answers it from now on; {} forgets it (HERESY 2118)
  POST /lab/art/remove   {name} as the lab takes a cover off (HERESY 2175): kept in /mock/requests with its ?inst=; a name with «noart» a 409
Engine settings (/settings, /unload, /hardware) follow the server's rules: every
stage loads its module and, unless keep_loaded is on, drops it when done.
  /fakechat-loaded/...   a stand-in local chat server with a loaded model
  /fakechat-none/...     one that answers but has nothing loaded
  /fakechat-plain/...    one without the native model-state endpoint
  /fakeor/api/v1/...     a stand-in OpenRouter (HERESY 2097): its models, and a chat that answers only with the key the lab adds
  GET  /mock/seen        every request to a stand-in chat server or the stand-in OpenRouter, GETs too (HERESY 2097: what a host was asked)
A request whose style contains MOCK-FAIL fails in the sound stage; MOCK-HOLD runs eight times slower, MOCK-LONG 24 times; MOCK-SLOW
makes that run take three times as long.
"""

import argparse
import sys as _sys
from array import array
import email.parser
import email.policy
import io
import json
import math
import os
try:                                    # HERESY 2330: the engine's files where the Studio keeps them (lab/paths.py), as the real /props names them
    _sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lab"))
    import paths as _paths

    def _gguf(name):
        return os.path.relpath(_paths.engine_gguf(name), _paths.ROOT)
except ImportError:
    def _gguf(name):
        return name
import queue
import random
import re
import secrets
import shutil
import struct
import sys
import threading
import urllib.parse
import time
from collections import deque
from datetime import datetime
import socketserver
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


# HERESY 3289: the lab's lift_stream.send run in the lab's environment for the mock's /lab/listen?lift=…: its status, head and body on stdout
# (4 bytes of the head's length, the head as JSON, the body), argv: the lab's folder, the WAV, lift, codec, eq, Range, the method
LIFT_CHILD = """
import io, json, sys
sys.path.insert(0, sys.argv[1])
import byte_ranges, lift_stream
class H:
    def __init__(s):
        s.headers, s.command, s.wfile, s.code, s.h = ({"Range": sys.argv[6]} if sys.argv[6] else {}), sys.argv[7], io.BytesIO(), 0, {}
    def send_response(s, c):
        s.code = c
    def send_header(s, k, v):
        s.h[k] = v
    def end_headers(s):
        pass
h = H()
try:
    lift_stream.send(h, sys.argv[2], sys.argv[3], byte_ranges.span, sys.argv[4], sys.argv[5])
    head = {"code": h.code, "headers": h.h}
except ValueError as e:
    head = {"error": str(e)}
b = json.dumps(head).encode()
sys.stdout.buffer.write(len(b).to_bytes(4, "little") + b + h.wfile.getvalue())
"""

# HERESY 3313: the lab's ears_stream.py run in the lab's environment for the mock's /lab/ears and /lab/listen?ears=…: argv the lab's folder, the
# two takes' folders, then «pair» (full) or «send» (left, right, codec, Range, method) or «check» (Range, method); a pair said as JSON, a stream as
# LIFT_CHILD says it (4 bytes of the head's length, the head, the body). The loudness measured as lab.py's loudness_of measures it
EARS_CHILD = """
import io, json, sys
sys.path.insert(0, sys.argv[1])
from pathlib import Path
import byte_ranges, ears_stream
class H:
    def __init__(s, rng, method):
        s.headers, s.command, s.wfile, s.code, s.h = ({"Range": rng} if rng else {}), method, io.BytesIO(), 0, {}
    def send_response(s, c):
        s.code = c
    def send_header(s, k, v):
        s.h[k] = v
    def end_headers(s):
        pass
def audio(d):
    return next((Path(d) / f for f in ("audio.wav", "audio.flac", "audio.mp3") if (Path(d) / f).is_file()), None)
def loud(i):
    import soundfile as sf
    from plenio_core.audio.loudness import measure
    x, sr = sf.read(str(audio(sys.argv[3 + i])), dtype="float64", always_2d=True)
    m = measure(x.T, sr, with_true_peak=False)
    return None if m.integrated_lufs is None else round(m.integrated_lufs, 2)
d1, d2, op = sys.argv[3], sys.argv[4], sys.argv[2]
if op == "check":
    h = H(sys.argv[5], sys.argv[6])
    ears_stream.send_check(h, byte_ranges.span)
    head = {"code": h.code, "headers": h.h}
else:
    r = ears_stream.pair(audio(d1), audio(d2), d1, d2, loud=loud, full=op == "send" or sys.argv[5] == "1")
    if op == "pair":
        sys.stdout.write(json.dumps(r))
        sys.exit(0)
    h = H(sys.argv[8], sys.argv[9])
    try:
        if not r["same"]:
            head = {"code": 409, "error": r["said"] or "not the same latents"}
        else:
            a = sys.argv[10:]
            ears_stream.send(h, audio(d1), audio(d2), sys.argv[5], sys.argv[6], r["lag"] if "align=0" not in a else 0,
                             r["gain_db"] if "match=0" not in a else [0.0, 0.0], byte_ranges.span, sys.argv[7])
            head = {"code": h.code, "headers": h.h}
    except ValueError as e:
        head = {"code": 415, "error": str(e)}
b = json.dumps(head).encode()
sys.stdout.buffer.write(len(b).to_bytes(4, "little") + b + h.wfile.getvalue())
"""

LAB_PYS = {}


def lab_python(labdir):
    """HERESY 3292: the Python that runs LIFT_CHILD, found as the lab finds its own (lab.py's LAB_NUMPY_PY, then LAB_PY, then the .venv
    beside the lab), and the mock's own only when it has numpy; none of them: what was tried, said (a 501), never a 500 that reads like a
    broken stream. A clean clone has no .venv until one is made beside it: the 2.1.2 round 4 suite ran before its .venv, and the mock's
    python3 (no numpy) failed lift_stream for every lifted take"""
    if labdir in LAB_PYS:
        return LAB_PYS[labdir]
    import subprocess
    tried, found = [], None
    for c in (os.environ.get("LAB_NUMPY_PY"), os.environ.get("LAB_PY"), labdir.parent / ".venv" / "bin" / "python",
              labdir.parent / ".venv" / "Scripts" / "python.exe", sys.executable):
        if not c or not Path(c).is_file() or str(c) in tried:
            continue
        tried.append(str(c))
        try:
            if subprocess.run([str(c), "-c", "import numpy"], capture_output=True, timeout=120).returncode == 0:
                found = Path(c)
                break
        except (OSError, subprocess.SubprocessError):
            pass
    LAB_PYS[labdir] = found or ("no Python with numpy for the lab's lift_stream.py: set LAB_PY or make a .venv beside the lab ("
                                + str(labdir.parent / ".venv") + "); tried " + (", ".join(tried) or "nothing"))
    return LAB_PYS[labdir]


# HERESY 3576: the lab's own stems_bring.py on a folder of the mock's, in the lab's Python (numpy, soundfile, ffmpeg): its guesses, its refusals and the set it
# writes are the real ones, so a word changed in the lab and not in the page's catalogs is seen here. A new take's import is the lab's own, not the mock's
BRING_CHILD = r"""
import json, sys
from pathlib import Path
labdir, cache, outputs, op = sys.argv[1:5]
q = json.loads(sys.argv[5])
sys.path.insert(0, labdir)
import numpy as np
import soundfile as sf
import stems_bring as sb
body = sys.stdin.buffer.read()
try:
    if op == "drop":
        r = sb.drop(cache, q.get("id", ""))
    elif op == "make":
        d = json.loads(body.decode("utf-8"))
        if d.get("take"):
            t = Path(outputs) / d["take"]
            import take_audio
            i = sf.info(str(take_audio.need(t)))   # HERESY 3571: as the lab, a take sung to MP3 too
            got, rate, rows = sb.lay(cache, d.get("id"), d.get("parts"), i.samplerate, i.frames)
            r, low = {"name": d["take"]}, 0.0
        else:
            got, rate, rows = sb.lay(cache, d.get("id"), d.get("parts"))
            mix, low = sb.mix_of(got)
            t = Path(outputs) / ("20260101-000000-own-" + d["id"][:6])
            t.mkdir()
            sf.write(str(t / "audio.wav"), mix * 10 ** (-low / 20), rate, subtype="PCM_16")
            src = next(x for x in sorted(Path(outputs).iterdir()) if (x / "request.json").is_file() and x != t)
            for n in ("request.json", "meta.json"):
                if (src / n).is_file():
                    m = json.loads((src / n).read_text(encoding="utf-8"))
                    if "title" in m or n == "request.json":
                        m["title"] = d.get("title") or "?"
                    (t / n).write_text(json.dumps(m), encoding="utf-8")
            r = {"name": t.name, "title": d.get("title"), "seconds": len(mix) / rate}
        lanes, made = sb.lanes_of(got)
        man = sb.write(t, lanes, made, rate, rows, low)
        sb.drop(cache, d.get("id"))
        r = dict(r, set="derived/" + man["id"], stems=man)
    else:
        r = sb.part(cache, q.get("id", ""), q.get("n", "0"), q.get("file", "stem.wav"), body)
    print(json.dumps([200, r]))
except (ValueError, FileNotFoundError) as e:
    print(json.dumps([400, {"error": str(e)}]))
"""


class LoopbackServer(ThreadingHTTPServer):
    """ThreadingHTTPServer without its reverse-DNS lookup of the bound address: socket.getfqdn("127.0.0.1")
    took about 35 s on a Mac, longer than the page test waits for the mock to start."""

    def server_bind(self):
        socketserver.TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address[:2]
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent.parent
LABMODS = {}   # HERESY 2081, 2083: the lab's own lease.py and backups.py, loaded once (Handler.labmod)
LINE_LOCK = threading.Lock()   # HERESY 3324: the checks' line (POST /mock/line), its bucket shared by every request's thread


def line_take(ln, want):
    """HERESY 3324: up to want bytes from the line's bucket, waiting for them: none during a stall (and none owed after it), else at its rate, the
    bucket holding 16 kB at most so a stall's end is no burst"""
    while True:
        with LINE_LOCK:
            now = time.time()
            t = now - ln["t0"]
            if any(a <= t < a + d for a, d in ln["stalls"]):
                ln["tok"], ln["last"], wait = 0.0, now, 0.01
            else:
                ln["tok"] = min(16384.0, ln["tok"] + (now - ln["last"]) * ln["down"] / 8.0)
                ln["last"] = now
                need = min(want, 4096)
                if ln["tok"] >= need:
                    k = int(min(want, ln["tok"]))
                    ln["tok"] -= k
                    return k
                wait = (need - ln["tok"]) / (ln["down"] / 8.0)
        time.sleep(max(0.002, min(wait, 0.05)))


EQ_MINE = {}   # HERESY 3307: the equalizer's own curves by scope, as the lab's library of presets keeps them (kind eq)
TMP = ROOT / "tmp"
PAGE = TMP.parent / "build" / "tools" / "public" / "index.html"   # HERESY 1130: the page as build.sh makes it


def paints(stream):
    """ANSI colours only on a terminal: NO_COLOR (any value) turns them off, FORCE_COLOR keeps them for a pipe."""
    if os.environ.get("NO_COLOR"):
        return False
    if os.environ.get("FORCE_COLOR", "") not in ("", "0"):
        return True
    try:
        return stream.isatty()
    except (AttributeError, ValueError):
        return False


G, Y, R, C, D, B, X = (("\033[32m", "\033[33m", "\033[31m", "\033[36m", "\033[2m", "\033[1m", "\033[0m")
                       if paints(sys.stdout) else ("",) * 7)
LOG_DIM, LOG_END = ("\033[2m", "\033[0m") if paints(sys.stderr) else ("", "")    # the echoed log lines go to stderr


def shown(path):
    """A path as the install sees it (tmp/..., relative to the root), for messages and /mock/info: never absolute."""
    for base, prefix in ((TMP.resolve(), "tmp/"), (ROOT, "")):
        try:
            return prefix + Path(path).resolve().relative_to(base).as_posix()
        except ValueError:
            pass
    return Path(path).name


def write_atomic(path, text):
    """The whole file or none of it: written beside it, then renamed over it, so a reader never sees half."""
    part = path.with_name("%s.%d-%d.part" % (path.name, os.getpid(), threading.get_ident()))
    try:
        part.write_text(text, encoding="utf-8")
        os.replace(part, path)
    except BaseException:
        try:
            part.unlink()
        except OSError:
            pass
        raise


def disposition(how, folder, name, ext, q):
    """Content-Disposition as the real server writes it: named after the song (the title from meta.json, without
    the characters Windows refuses), or the library name when the page asks with names=library."""
    title = name
    if q.get("names") != "library":
        try:
            title = json.loads((folder / "meta.json").read_text(encoding="utf-8")).get("title") or name
        except (OSError, ValueError):
            pass
    safe = re.sub(r'[\x00-\x1f\x7f\\/:*?"<>|\s]+', " ", title).rstrip(" .").strip() or name
    safe += ext
    ascii_name = "".join(c if ord(c) < 128 else "_" for c in safe)
    return '%s; filename="%s"; filename*=UTF-8\'\'%s' % (how, ascii_name, urllib.parse.quote(safe, safe="-._~"))


def byte_range(header, size):
    """One Range of the form bytes=first-last, bytes=first- or bytes=-suffix, as (start, end). None when there is
    none or it is invalid (bytes=5-2, several ranges): the whole file is sent with 200, as RFC 9110 says an invalid
    Range is ignored. "unsatisfiable" when it starts past the end (416)."""
    m = re.fullmatch(r"\s*bytes\s*=\s*(\d*)\s*-\s*(\d*)\s*", header or "")
    if not m or not (m.group(1) or m.group(2)):
        return None
    if m.group(1):
        start = int(m.group(1))
        if m.group(2) and int(m.group(2)) < start:
            return None
        if start >= size:
            return "unsatisfiable"
        return start, min(int(m.group(2)) if m.group(2) else size - 1, size - 1)
    suffix = int(m.group(2))
    if suffix == 0 or size == 0:
        return "unsatisfiable"
    return max(0, size - suffix), size - 1


VAES = [
    {"name": "standard", "label": "Standard", "repo": "m-a-p/YuE2-Vae"},
    {"name": "legacy", "label": "Legacy", "repo": "m-a-p/YuE2-Vae-legacy"},
    {"name": "blend", "label": "Blend", "repo": "Mothersuperior/YuE2-Vae-merge-0.666"},
    # HERESY 2304: ours, YuE2-VAE-RS x3 (not in the default --vaes: the checks count three decoders)
    {"name": "rs-x3-v1", "label": "RS x3 v1", "repo": "Ruach Studio/YuE2-VAE-RS-x3_v1"},
    {"name": "rs-x3-v2", "label": "RS x3 v2", "repo": "Ruach Studio/YuE2-VAE-RS-x3_v2"},
]

# the real server's /props loras for the four files in loras/ (same fields as loras.py and lora.h)
LORAS = [
    {"id": "sv-billie-yue2-lora/sv_billie.safetensors", "name": "sv-billie", "size_mb": 117.5, "halves": ["ar", "nar"],
     "rank": 32, "layout": "fused", "pairs": 224, "trigger": "sv_billie", "hint": "", "mode": ""},
    {"id": "yue2-industrial-rock-lora/adapter-ar-179/lora.safetensors", "name": "yue2-industrial-rock-lora / adapter-ar-179",
     "size_mb": 34.9, "halves": ["ar"], "rank": 8, "layout": "unfused", "pairs": 196, "trigger": "", "hint": "", "mode": ""},
    {"id": "yue2-industrial-rock-lora/adapter-nar-179-v2/lora.safetensors", "name": "yue2-industrial-rock-lora / adapter-nar-179-v2",
     "size_mb": 140.0, "halves": ["nar"], "rank": 32, "layout": "unfused", "pairs": 198, "trigger": "", "hint": "", "mode": ""},
    {"id": "yue2-jpop-t4-lora/yue2_jpop_t4.safetensors", "name": "yue2_jpop_t4", "size_mb": 106.5, "halves": ["nar"],
     "rank": 48, "layout": "fused", "pairs": 112, "trigger": "jpstyle26",
     "hint": "Japanese pop, melodic vocals, polished studio production, clear drums, bass, guitars and synthesizers", "mode": "direct"},
    {"id": "broken/bad.safetensors", "name": "bad", "size_mb": 0.1, "halves": [], "error": "1 tensors do not land on the model, e.g. x"},
]

# loras/sources.json as the real server passes it through: links and recaps (a folder prefix, an exact id, a trigger fallback)
SOURCES = {
    "vaes": {"standard": {"official": True, "url": "https://example.org/std", "about": "The current official decoder."},
             "blend": {"official": False, "url": "https://example.org/blend", "about": "A community weight mix."},
             # not a web link: the page must show it as plain text, never as a link
             "legacy": {"official": True, "url": "javascript:alert(1)", "about": "The older official decoder."}},
    "loras": {"sv-billie-yue2-lora/": {"title": "sv-billie", "tag": "hushed bedroom pop", "repo": "someone/sv-billie",
                                        "url": "https://example.org/billie", "about": "Hushed bedroom pop."},
              "yue2-industrial-rock-lora/adapter-ar-179/": {"title": "Industrial rock", "tag": "riffs and drive", "repo": "someone/rock",
                                                             "url": "https://example.org/rock", "about": "Industrial rock, music half.",
                                                             "trigger": "rockword"}},
    "sliders": {"official": False, "repo": "someone/sliders", "url": "https://example.org/sliders", "about": "Voice and genre sliders, an add-on."},
}

SLIDERS = [
    ("female", "Female", "One adult female lead with clear melodic phrasing"),
    ("male", "Male", "One adult male lead with clear melodic phrasing"),
    ("pop", "Pop", "Clear hooks, crisp drums and a polished chorus"),
    ("hiphop", "Hip-Hop", "Rapped verses, deep sub bass and nimble hats"),
    ("rnb", "R&B", "Warm keys, deep pocket and fluid vocal phrasing"),
    ("indie-rock", "Indie Rock", "Chiming guitars, moving bass and a human drum kit"),
    ("pop-punk", "Pop Punk", "Palm-muted power chords and driving chorus drums"),
    ("metal", "Metal", "Heavy guitar riffs, tight kicks and big melodic choruses"),
    ("country", "Country", "Acoustic strum, twangy fills and an easy backbeat"),
    ("acoustic-folk", "Acoustic Folk", "Fingerpicked strings and a warm small-room performance"),
    ("house", "House", "Steady club kick, offbeat hats and a rolling bass line"),
    ("disco-funk", "Disco Funk", "Elastic bass, clipped guitar and bright dance-floor strings"),
    ("kpop", "K-pop", "Sharp synth hooks, tight edits and a big chorus lift"),
    ("reggaeton", "Reggaeton", "Dembow drums, rounded sub bass and clipped melodic hooks"),
    ("afrobeats", "Afrobeats", "Interlocking percussion, melodic bass and buoyant guitar"),
    ("lofi", "Lo-fi", "Soft swung drums, mellow keys and gentle tape warmth"),
]

# HERESY 1031, 1145: the engine's own defaults since Viktor's stable sampling became them (build/src/sampling.h); the Kit's
# (0.7 · 0.9 · 30 and 1.0 · 0.95 · 100) made a default song read "lowest" and "high" on the page's re-centred sliders
ABC_SAMPLING = {"temperature": 0.98, "top_p": 0.95, "top_k": 50, "repetition_penalty": 1.005,
                "penalty_window": 100, "min_tokens": 200, "max_tokens": 6144}
SEMANTIC_SAMPLING = {"temperature": 0.92, "top_p": 0.95, "top_k": 100, "repetition_penalty": 1.3,
                     "penalty_window": 100, "min_tokens": 750, "max_tokens": 12000}
DEFAULTS = {"style": "", "lyrics": "", "abc": "", "cot": "full", "duration": 360.0, "lm_seed": -1, "seed": -1,
            "steps": 32, "lm_batch_size": 1, "synth_batch_size": 1, "abc_sampling": ABC_SAMPLING,
            "semantic_sampling": SEMANTIC_SAMPLING, "semantic_tokens": "", "cfg_scale": -1.0, "cfg_lyrics": -1.0,   # HERESY 3112: the lyrics' own, as the engine keeps it
            "output_format": "mp3", "peak_clip": 0, "mp3_bitrate": 128, "title": "", "vae": "",
            "sliders": [], "loras": [], "plan_only": False, "parent": ""}

SCORE_FULL = """X:1
T:
M:4/4
L:1/16
Q:1/4=92
V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
V: Ins clef=treble name="Ins Melody" snm="Inst."
K:G
% intro
V: Vocal
"G"z16|"D"z16|
V: Ins
B4d4g4d4|A4d4f4d4|
% verse
V: Vocal
"G"G2A2B2d2B2A2G4|"Em"E2G2A2B2A2G2E4|"C"c2B2A2G2A2B2c4|"D"d4B4A4z4|
V: Ins
Z4|
% chorus
V: Vocal
"G"d2d2e2d2B2A2G4|"C"e2e2g2e2d2B2A4|"Em"B2d2e2d2B2A2G4|"D"A4B4G4z4|
V: Ins
Z4|
"""

SCORE_TRANSCRIBED = """X:1
T:
M:4/4
L:1/16
Q:1/4=104
V: Vocal clef=treble name="Vocal Melody" snm="Vocal"
V: Ins clef=treble name="Ins Melody" snm="Inst."
K:D
% verse
V: Vocal
"D"F2A2A2B2A4F4|"G"G2B2B2c2B4G4|"A"A2c2e2c2A4z4|"D"d8z8|
V: Ins
d4f4a4f4|g4b4d'4b4|a4c'4e'4c'4|d'8z8|
% chorus
V: Vocal
"Bm"B2d2f2d2B4z4|"G"G2B2d2B2G4z4|"A"A2c2e2a2e4c4|"D"d16|
V: Ins
Z4|
"""


def continue_from(opening, style):
    """HERESY 3031 (the review of 26.11.2026): a plan from an opening (abc_continue, yue-server 1608): the opening kept and the mock's song from its
    verse on after it; MOCK-REPLAN in the style is the silent re-planner, which wrote its own score and kept nothing of the opening"""
    if "MOCK-REPLAN" in style:
        return SCORE_FULL
    return opening.rstrip("\n") + "\n% verse" + SCORE_FULL.split("% verse", 1)[1]


def strip_chords(abc):
    out = []
    for line in abc.split("\n"):
        if re.match(r"\s*[A-Za-z]:", line) or line.lstrip().startswith("%"):
            out.append(line)
        else:
            out.append(re.sub(r'"[^"\n]*"', "", line))
    return "\n".join(out)


def slugify(title):
    out = ""
    for ch in title:
        if ch.isascii() and ch.isalnum():
            out += ch.lower()
        elif out and out[-1] != "-":
            out += "-"
        if len(out) >= 40:
            break
    return out.strip("-") or "song"


def random_seed():
    return secrets.randbits(63)


def sine_wav(seconds, fmt, seed, rate=48000):
    """A short stereo tone that swells like a song, so waveforms differ per take."""
    frames = max(1, int(seconds * rate))
    freq = 110.0 * 2 ** ((seed % 24) / 12.0)
    beat = 1.5 + (seed % 5) * 0.25
    w1, w2, wb, ws = 2 * math.pi * freq, 4 * math.pi * freq, 2 * math.pi * beat, 2 * math.pi * 2.5 / seconds
    phase = seed % 7
    sin = math.sin
    mono = [(0.35 + 0.45 * (0.5 + 0.5 * sin(ws * t + phase))) * (0.6 + 0.4 * max(0.0, sin(wb * t))) *
            min(1.0, t / 0.3, (seconds - t) / 0.5) * (0.72 * sin(w1 * t) + 0.18 * sin(w2 * t))
            for t in (n / rate for n in range(frames))]
    if fmt == "wav32":
        tag, bits = 3, 32
        data = array("f", [v for v in mono for _ in (0, 1)]).tobytes()
    elif fmt == "wav24":
        tag, bits = 1, 24
        raw = array("i", [int(v * 8388607) for v in mono for _ in (0, 1)]).tobytes()
        packed = bytearray(len(raw) // 4 * 3)
        packed[0::3], packed[1::3], packed[2::3] = raw[0::4], raw[1::4], raw[2::4]
        data = bytes(packed)
    else:   # wav16, and the mock's stand-in for mp3
        tag, bits = 1, 16
        data = array("h", [int(v * 32767) for v in mono for _ in (0, 1)]).tobytes()
    block = 2 * bits // 8
    fmt_chunk = struct.pack("<HHIIHH", tag, 2, rate, rate * block, block, bits)
    return (b"RIFF" + struct.pack("<I", 36 + len(data)) + b"WAVE" + b"fmt " + struct.pack("<I", 16) + fmt_chunk +
            b"data" + struct.pack("<I", len(data)) + data)


class Mock:
    def __init__(self, args):
        self.args = args
        self.log_lines = deque(maxlen=512)
        self.log_seq = 0
        self.log_cv = threading.Condition()
        self.jobs = {}
        self.order = []
        self.jobs_lock = threading.Lock()
        self.work = queue.Queue()
        self.library_lock = threading.Lock()
        self.requests = []
        self.seen = []            # HERESY 2097: every request to a stand-in chat server or OpenRouter, GETs too
        self.slow = 1.0
        self.models = ["BF16", "Q8_0"]
        self.settings = {"model": "BF16", "keep_loaded": False, "max_seq": 0, "vae_core": 512}
        self.peaks_on = True
        self.plan_broken = {}     # HERESY 3108: music seed (a string) -> the guard's fault in the score planned on it
        self.kv_fit = ""          # HERESY 3163: the engine's sentence of the music cache fitted to the card, said by each take of the next runs
        self.score_warning = ""   # HERESY 3502: what the engine says of a score it sang or planned, said by each take and job of the next runs
        self.vocal_moved = 0      # HERESY 3503: an instrumental's notes moved from the vocal line to the instrument (3499), the same way
        self.plan_scores = {}     # HERESY 3108: music seed -> the score planned on it (else the usual one)
        self.whisper_on = True    # HERESY 2955: GET /lab/health says whether Whisper is here, as the lab does
        self.loaded = {}          # module -> bytes in GPU memory
        self.active = None        # the job on the worker right now
        self.outputs = Path(args.outputs).resolve() if args.outputs else TMP / "mock-outputs"
        self.writer_kit = TMP / "mock-writer"   # HERESY 1168: the Writer's notebooks of the mock (writer/, writer-claude/)
        self.writer_kit.mkdir(parents=True, exist_ok=True)
        self.vaes = [v for v in VAES if v["name"] in args.vaes.split(",")]
        self.sliders = [] if args.no_sliders else SLIDERS
        self.version = "mock (2026-09-24)"
        threading.Thread(target=self.worker, daemon=True).start()

    # ------------------------------------------------------------------ log
    def log(self, line):
        with self.log_cv:
            self.log_lines.append((self.log_seq, line))
            self.log_seq += 1
            self.log_cv.notify_all()
        if not self.args.quiet:
            sys.stderr.write(LOG_DIM + line[:200] + (" …" if len(line) > 200 else "") + LOG_END + "\n")

    def log_request(self, prefix, req):
        text = json.dumps(req, indent=2, ensure_ascii=False)
        lines = text.split("\n")
        self.log(prefix + lines[0])
        for line in lines[1:]:
            self.log(line)

    # ----------------------------------------------------------------- jobs
    def new_job(self, kind, request):
        job = {"id": "%016x" % random.getrandbits(64), "kind": kind, "request": request, "status": "running", "started": False,
               "takes": [], "abc": "", "error": "", "cancel": False, "result": b"", "mime": "application/json"}
        with self.jobs_lock:
            self.jobs[job["id"]] = job
            self.order.append(job["id"])
            while len(self.order) > 32:
                old = self.jobs.get(self.order[0])
                if old and old["status"] == "running":
                    break
                self.jobs.pop(self.order.pop(0), None)
        return job

    def worker(self):
        while True:
            job = self.work.get()
            if job["kind"] == "call":           # settings and unload run between jobs
                job["fn"]()
                continue
            self.active = job
            job["started"] = True
            try:
                if job["kind"] == "transcribe":
                    self.run_transcribe(job)
                else:
                    self.run_synth(job)
            except Cancelled:
                job["status"] = "cancelled"
            except Exception as exc:  # the mock must never die on one job
                self.log("[Server] mock error: %s: %s" % (type(exc).__name__, exc))
                job["error"] = str(exc)
                job["status"] = "failed"
            finally:
                if not self.settings["keep_loaded"]:
                    self.unload_idle()
                self.active = None

    def pause(self, seconds):
        time.sleep(max(0.0, seconds * self.slow / self.args.speed))

    MB = 1024 * 1024
    SIZES = {"LM": {"BF16": 3583, "Q8_0": 1904}, "NAR": {"BF16": 3583, "Q8_0": 1904}, "VAE": {"BF16": 530, "Q8_0": 530},
             "SS2": {"BF16": 2708, "Q8_0": 2708}}

    def load(self, module):
        """One stage's module comes in; with keep_loaded off the others leave first."""
        if not self.settings["keep_loaded"]:
            for other in [m for m in self.loaded if m != module]:
                self.log("[Store] Evict %s (%.1f MB)" % (other, self.loaded.pop(other) / self.MB))
        if module not in self.loaded:
            size = self.SIZES[module][self.settings["model"]]
            self.loaded[module] = size * self.MB
            self.log("[Store] Load %s: %d ms" % (module, random.randint(300, 1500)))

    def unload_idle(self):
        freed = 0
        for module in list(self.loaded):
            size = self.loaded.pop(module)
            freed += size
            self.log("[Store] Unload %s (%.1f MB)" % (module, size / self.MB))
        return freed

    def run_between_jobs(self, fn, timeout=3.0):
        """Like the server: the change runs on the worker, at once when idle."""
        done = threading.Event()
        box = {}

        def call():
            box["value"] = fn()
            done.set()
        self.work.put({"kind": "call", "fn": call})
        return done.wait(timeout), box

    def check(self, job, where):
        if job["cancel"]:
            self.log(where)
            raise Cancelled()

    def run_synth(self, job):
        req = job["request"]
        started = time.time()
        self.slow = 24.0 if "MOCK-LONG" in req["style"] else 8.0 if "MOCK-HOLD" in req["style"] else 3.0 if "MOCK-SLOW" in req["style"] else 1.0   # HOLD: 1168, a run to reload under
        sparse = {k: v for k, v in req.items() if DEFAULTS.get(k) != v}
        self.log_request("[Server] Job %s: " % job["id"], sparse)
        B = 1 if req["semantic_tokens"] else req["lm_batch_size"]
        M = req["synth_batch_size"]
        cot = req["cot"]
        replay = bool(req["semantic_tokens"].strip())
        steps = req["steps"]
        cfg = req["cfg_scale"] if req["cfg_scale"] >= 0 else (1.01 if cot == "off" else 1.0)
        prefix = 1800 + len(req["lyrics"]) // 3
        scores = [req["abc"]] * B
        planned = {}                                  # HERESY 3108: song -> (its broken plans, the seed of the plan sung) when planned here
        if replay and req["lm_batch_size"] > 1:
            self.log("[Pipeline] Replay: lm_batch_size ignored")

        if not replay and cot != "off" and not req["abc"].strip():
            self.load("LM")
            self.pause(0.15)
            for i in range(B):
                self.log("[AR] Score song %d: %d tokens prefilled, %d ms" % (i, 380 + len(req["lyrics"]) // 3, random.randint(20, 60)))
            self.log("[AR] Score prefill: %d ms, CFG=1.00, top_k=%d, budget=%d, songs=%d, batch=%d" %
                     (random.randint(30, 90), req["abc_sampling"]["top_k"], req["abc_sampling"]["max_tokens"], B, B))
            ends = [random.randint(1200, 1700) for _ in range(B)]
            for step in range(0, max(ends) + 1, 100):
                self.check(job, "[AR] Cancelled at step %d" % step)
                self.log("[AR] Score %d/%d" % (step, req["abc_sampling"]["max_tokens"]))
                self.pause(0.9 / (max(ends) / 100))
                held = time.time()                    # a page painted late shows the stage a run is in by then, and rightly: the check wants all of them
                while step + 100 > max(ends) and LABMODS.get("score_hold") and time.time() - held < 120:
                    self.check(job, "[AR] Cancelled at step %d" % step)
                    time.sleep(0.05)
                for i, end in enumerate(ends):
                    if step < end <= step + 100:
                        self.log("[AR] Score song %d: end token at step %d" % (i, end))
            for i, end in enumerate(ends):
                self.log("[AR] Score song %d: %d tokens" % (i, end))
            self.log("[AR] Score: %d tokens over %d songs, %d steps, %.1f s (%.1f ms/step)" %
                     (sum(ends), B, max(ends), 0.9 / self.args.speed, 900.0 / max(ends)))
            base = SCORE_FULL if cot == "full" else strip_chords(SCORE_FULL)
            scores = [base.replace("Q:1/4=92", "Q:1/4=%d" % (84 + 4 * i)) for i in range(B)]
            # HERESY 3108: as the engine: song i plans on seed + i, again on seed + i + k·B, plan_retries times at most (the guard on); HERESY 3169:
            # the seed the score's own (abc_seed), the music's when the request names none (3156)
            retries = req.get("plan_retries", 0) if req.get("score_guard", True) is not False else 0
            sbase = score_seed(req)
            self.log("[Pipeline] The score drawn on seed %d%s" % (sbase, ", its own" if req.get("abc_seed", -2) >= 0 else ", the music's"))
            for i in range(B):
                seed, tries, plan_seed = sbase + i, [], -1
                why = self.plan_broken.get(str(seed), self.plan_broken.get("*", ""))
                for k in range(1, retries + 1):
                    if not why:
                        break
                    tries.append({"seed": seed, "why": why})
                    seed = sbase + i + k * B
                    self.log("[Pipeline] the score of song %d is broken: %s; planned again on score seed %d (%d of %d)" % (i, why, seed, k, retries))
                    plan_seed, why = seed, self.plan_broken.get(str(seed), self.plan_broken.get("*", ""))
                if why:
                    if tries:
                        tries.append({"seed": seed, "why": why})
                    self.log("[Pipeline] FATAL: the score of song %d is broken: %s" % (i, why))
                    job["error"] = "Broken score: " + why
                    job["abc"] = "X:1\nV: Vocal\n::::\n"
                    job["plan_retried"] = tries
                    job["status"] = "failed"
                    return
                if str(seed) in self.plan_scores or "*" in self.plan_scores:   # "*": every seed
                    scores[i] = self.plan_scores.get(str(seed), self.plan_scores.get("*"))
                planned[i] = (tries, plan_seed)
                if tries and not job.get("plan_retried"):
                    job["plan_retried"], job["plan_seed"] = tries, plan_seed

        if req.get("abc_continue") and not replay:   # HERESY 3031: planned on from the opening (continue_from)
            scores = [continue_from(req["abc"], req["style"])] * B

        if req["plan_only"]:
            # HERESY 3022 (the review's full run at load 36–67: the F5 landed after a 3 s plan had ended, so the page took the designed way of a plan
            # ended during the reload, its score into the form, and the check of a plan sung after an F5 went red): the checks hold the plan at its end
            held = time.time()
            while LABMODS.get("plan_hold") and time.time() - held < 120:
                self.check(job, "[AR] Cancelled while the plan was held")
                time.sleep(0.1)
            job["abc"] = scores[0]
            job["result"] = json.dumps({"abc": scores[0]}).encode()
            self.log("[Pipeline] Done: score only, %d song in %.1f s" % (B, time.time() - started))
            job["status"] = "done"
            return

        self.log("[Prompt] cot=%s, songs=%d, variations=%d, %d tracks" % (cot, B, M, B * M))
        if not replay:
            self.load("LM")
        seconds = min(self.args.seconds, req["duration"]) if req["duration"] > 0 else self.args.seconds
        if replay:
            codes = [[int(v) for v in req["semantic_tokens"].split(",") if v.strip()]]
            self.log("[Pipeline] Replay: %d frames supplied" % len(codes[0]))
        else:
            budget = req["semantic_sampling"]["max_tokens"]
            clamp = int(req["duration"] * 25)
            if 0 < clamp < budget:
                self.log("[AR] Frame budget clamped to %d by the requested duration (%.1f s)" % (clamp, req["duration"]))
                budget = clamp
            for s in req["sliders"]:
                self.log("[Sliders] %s at gain %.2f" % (s["id"], s["strength"]))
            for i in range(B):
                self.log("[AR] Semantic song %d: %d tokens prefilled, %d ms" % (i, prefix, random.randint(40, 90)))
            self.log("[AR] Semantic prefill: %d ms, CFG=%.2f, top_k=%d, budget=%d, songs=%d, batch=%d" %
                     (random.randint(60, 140), cfg, req["semantic_sampling"]["top_k"], budget, B, B if cfg == 1.0 else 2 * B))
            lengths = [max(25, int(seconds * 25) - 5 * i) for i in range(B)]
            longest = max(lengths)
            for step in range(0, longest + 1, 100 if longest > 300 else 25):
                self.check(job, "[AR] Cancelled at step %d" % step)
                if step % 100 == 0:
                    self.log("[AR] Semantic %d/%d" % (step, budget))
                self.pause(0.9 / max(1, longest / (100 if longest > 300 else 25)))
            for i, n in enumerate(lengths):
                self.log("[AR] Semantic song %d: end token at step %d" % (i, n))
            for i, n in enumerate(lengths):
                self.log("[AR] Semantic song %d: %d tokens" % (i, n))
            self.log("[AR] Semantic: %d tokens over %d songs, %d steps, %.1f s (%.1f ms/step)" %
                     (sum(lengths), B, longest, 0.9 / self.args.speed, 900.0 / longest))
            if req["sliders"]:
                self.log("[Sliders] Detached; the sound stage re-prefills its cache without them")
            rng = random.Random(req["lm_seed"])
            codes = [[rng.randrange(32768) for _ in range(n)] for n in lengths]

        self.load("NAR")
        per_step = 1.2 / max(1, steps * B)
        for i in range(B):
            frames = len(codes[i])
            self.log("[NAR] Song %d: %d frames (%.1f s), prefix %d, 1 chunk of %d, %d variation%s" %
                     (i, frames, frames / 25.0, prefix, 11000, M, "s" if M > 1 else ""))
            for step in range(steps):
                self.check(job, "[NAR] Cancelled at step %d" % step)
                if "MOCK-FAIL" in req["style"] and step == steps // 2:
                    self.log("[NAR] FATAL: graph alloc failed for T_lat=%d" % frames)
                    job["error"] = "graph alloc failed for T_lat=%d (mock failure)" % frames
                    job["status"] = "failed"
                    return
                self.log("[NAR] Step %d/%d, %d ms" % (step + 1, steps, random.randint(20, 40)))
                self.pause(per_step)
            self.log("[NAR] Solved: T_lat=%d, %d variations, %d steps, %d ms (%.1f ms/step)" % (frames, M, steps, 900, 30.0))
            self.log("[NAR] Song %d chunk 1/1: %d frames, cache %d rows, 1 forwarded, %.1f s" %
                     (i, frames, prefix + frames + 1, 1.2 / B / self.args.speed))
        self.load("VAE")
        tracks = B * M
        audio = []
        for t in range(tracks):
            self.check(job, "[VAE] Cancelled at tile 0/1")
            song, variation = divmod(t, M)
            self.log("[VAE] Track %d/%d: song %d variation %d" % (t + 1, tracks, song, variation))
            self.pause(0.4 / tracks)
            track_seconds = len(codes[song]) / 25.0
            self.log("[VAE] Decoded: T_latent=%d -> T_audio=%d (%.2fs @ 48kHz), %d ms" %
                     (len(codes[song]), int(track_seconds * 48000), track_seconds, random.randint(80, 200)))
            audio.append(sine_wav(track_seconds, req["output_format"], (req["seed"] + variation) ^ (req["lm_seed"] + song)))
        total = sum(len(codes[t // M]) / 25.0 for t in range(tracks))
        elapsed = time.time() - started
        self.log("[Pipeline] Done: %d tracks, %.1f s of audio in %.1f s (%.1fx realtime)" % (tracks, total, elapsed, total / elapsed))

        parts = []
        for t in range(tracks):
            song, variation = divmod(t, M)
            replay_req = dict(req, abc=scores[song] if not req["abc"] else req["abc"],
                              semantic_tokens=",".join(str(v) for v in codes[song]),
                              lm_seed=req["lm_seed"] + (0 if replay else song), seed=req["seed"] + variation,
                              lm_batch_size=1, synth_batch_size=1, plan_only=False)
            if song in planned:                         # HERESY 3108: a score planned here: what its plan cost, never a record brought along
                replay_req.pop("plan_retried", None); replay_req.pop("plan_seed", None)
                if planned[song][0]:
                    replay_req["plan_retried"], replay_req["plan_seed"] = planned[song][0], planned[song][1]
                replay_req["abc_seed"] = score_seed(req) + song   # HERESY 3169: the seed its score was drawn on
            elif not replay_req["abc"]:                 # no score sung: no plan to speak of
                replay_req.pop("plan_retried", None); replay_req.pop("plan_seed", None)
                replay_req.pop("abc_seed", None)
            parts.append((replay_req, audio[t]))
            if not self.args.no_outputs:
                name = self.save(replay_req, audio[t], len(codes[song]) / 25.0, t, tracks, song, variation, elapsed,
                                 provided_score=bool(req["abc"].strip()))
                job["takes"].append(name)
                self.log("[Library] Saved %s" % name)
        boundary = "yue2-batch-boundary"
        body = io.BytesIO()
        for replay_req, wav in parts:
            body.write(("--%s\r\nContent-Type: application/json\r\n\r\n" % boundary).encode())
            body.write(json.dumps(replay_req, indent=2).encode() + b"\r\n")
            mime = "audio/mpeg" if req["output_format"] == "mp3" else "audio/wav"
            body.write(("--%s\r\nContent-Type: %s\r\n\r\n" % (boundary, mime)).encode())
            body.write(wav + b"\r\n")
        body.write(("--%s--\r\n" % boundary).encode())
        job["result"] = body.getvalue()
        job["mime"] = "multipart/mixed; boundary=" + boundary
        if self.kv_fit and job["takes"]:              # HERESY 3163: the job's status says it as the engine's does
            job["kv_fit"] = self.kv_fit
        if self.vocal_moved:                          # HERESY 3503
            job["vocal_moved"] = self.vocal_moved
        job["status"] = "done"

    def run_transcribe(self, job):
        info = job["request"]
        self.slow = 1.0
        self.log("[Server] Transcribe job %s: %.1f s of audio, %s" %
                 (job["id"], info["seconds"], "melody only" if info["melody_only"] else "full score"))
        self.load("SS2")
        for tick in range(6):
            self.check(job, "[SheetSage] Cancelled")
            self.pause(0.25)
        abc = strip_chords(SCORE_TRANSCRIBED) if info["melody_only"] else SCORE_TRANSCRIBED
        job["abc"] = ""
        job["result"] = json.dumps({"abc": abc}).encode()
        job["status"] = "done"

    # -------------------------------------------------------------- library
    def save(self, req, wav, seconds, track, tracks, song, variation, render_seconds, provided_score=False, when=None):
        when = time.time() if when is None else when
        with self.library_lock:
            self.outputs.mkdir(parents=True, exist_ok=True)
            base = datetime.fromtimestamp(when).strftime("%Y%m%d-%H%M%S") + "-" + slugify(req["title"])
            if tracks > 1:
                base += "-%d" % (track + 1)
            name, n = base, 2
            while (self.outputs / name).exists():
                name = "%s-v%d" % (base, n)
                n += 1
            folder = self.outputs / name
            folder.mkdir()
            ext = "mp3" if req["output_format"] == "mp3" else "wav"   # the mock writes WAV data either way
            (folder / ("audio." + ext)).write_bytes(wav)
            (folder / "request.json").write_text(json.dumps(req, indent=2, ensure_ascii=False), encoding="utf-8")
            meta = {"title": req["title"], "created": int(when), "seconds": round(seconds, 3),
                    "format": req["output_format"], "favorite": False, "truncated": False,
                    "render_seconds": round(render_seconds, 2), "song": song, "variation": variation,
                    "provided_score": provided_score, "model": self.settings["model"]}
            if self.kv_fit and req.get("semantic_tokens"):   # HERESY 3163: a song of a run whose music cache the engine fitted to the card (3121)
                meta["kv_fit"] = {"said": self.kv_fit, "cache": "q8_0", "streams": 2}
            if self.score_warning:                               # HERESY 3502
                meta["score_warning"] = self.score_warning
            if self.vocal_moved:                                 # HERESY 3503
                meta["vocal_moved"] = self.vocal_moved
            if when is None or when >= time.time() - 1:   # HERESY 1168: a take made now keeps its latents (the demo ones, older, do not)
                (folder / "latents.f32").write_bytes(b"\x02\x00\x00\x00\x01\x00\x00\x00\x40\x00\x00\x00" + b"\x00" * 256)
            write_atomic(folder / "meta.json", json.dumps(meta, indent=2))   # last: a take is listed once this exists
            return name

    def entry(self, name):
        folder = self.outputs / name
        try:
            meta = json.loads((folder / "meta.json").read_text(encoding="utf-8"))
            req = json.loads((folder / "request.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        e = dict(meta, name=name)
        e.update({"style": req.get("style", ""), "lyrics": req.get("lyrics", ""), "cot": req.get("cot", "full"),
                  "lm_seed": req.get("lm_seed", -1), "seed": req.get("seed", -1),
                  "vae": req.get("vae") or self.vaes[0]["name"], "sliders": req.get("sliders", []), "loras": req.get("loras", []),
                  "steps": req.get("steps", 32), "cfg_scale": req.get("cfg_scale", -1.0), "cfg_lyrics": req.get("cfg_lyrics", -1.0),   # HERESY 3112
                  "duration": req.get("duration", 360.0), "parent": req.get("parent", ""),
                  "has_score": bool(req.get("abc")), "latents": (folder / "latents.f32").is_file()})
        return e

    def library(self):
        if not self.outputs.is_dir():
            return []
        names = sorted((p.name for p in self.outputs.iterdir() if (p / "meta.json").is_file()), reverse=True)
        return [e for e in (self.entry(n) for n in names) if e]

    def audio_of(self, name):
        """HERESY 3571: a take's own sound as the engine's audio_file_of finds it: audio.mp3 when it was sung to MP3, else audio.wav."""
        folder = self.outputs / name
        return folder / "audio.mp3" if (folder / "audio.mp3").is_file() else folder / "audio.wav"

    def name_ok(self, name):
        """A take's folder name and nothing else: no separators, nothing hidden or relative ("." and ".." included),
        and it must resolve to a folder directly inside the library (so "." cannot name the library itself)."""
        if not name or name.startswith(".") or ".." in name or any(c in name for c in "/\\\0"):
            return False
        try:
            folder = (self.outputs / name).resolve()
            return folder.parent == self.outputs.resolve() and folder.is_dir()
        except (OSError, ValueError, RuntimeError):
            return False

    def demo(self, count):
        styles = ["English, warm piano pop, expressive female voice, acoustic piano, rounded bass, 88 BPM",
                  "English, dark country, baritone male voice, fiddle, banjo, half-time groove, 86 BPM",
                  "German, synth pop, bright female voice, analog synths, four-on-the-floor, 118 BPM"]
        titles = ["City Lights", "Ridge Road", "Nachtzug"]
        now = time.time()
        for i in range(count):
            lm_seed, seed = random_seed(), random_seed()
            req = dict(DEFAULTS, title=titles[i % 3], style=styles[i % 3], cot=["full", "melody", "off"][i % 3],
                       lyrics="[Verse]\nFootsteps keep the time of rain\nFold the night and leave it here\n\n"
                              "[Chorus]\nLet the day come into view\nEvery road begins with you\n",
                       lm_seed=lm_seed, seed=seed, output_format="wav24", vae="standard",
                       abc="" if i % 3 == 2 else (SCORE_FULL if i % 3 == 0 else strip_chords(SCORE_FULL)),
                       semantic_tokens=",".join(str(random.randrange(32768)) for _ in range(100)))
            # one second apart, like the real names, and in the past: no take made later can share a name
            self.save(req, sine_wav(4.0, "wav24", lm_seed ^ seed), 4.0, 0, 1, 0, 0, 40.0 + i, when=now - (count - i))


class Cancelled(Exception):
    pass


def parse_request(body, mock):
    """Read and check a /synth body the way yue-server does; return (request, error)."""
    try:
        raw = json.loads(body)
        if not isinstance(raw, dict):
            raise ValueError
    except ValueError:
        return None, "invalid JSON"
    req = json.loads(json.dumps(DEFAULTS))
    for key, value in raw.items():
        if key in ("abc_sampling", "semantic_sampling") and isinstance(value, dict):
            req[key].update(value)
        elif key in req:
            req[key] = value
    if raw.get("nar_ladder") is True:                  # HERESY 1768: the decode ladder, kept as yue-server keeps it (only when on)
        req["nar_ladder"] = True
    if raw.get("nar_pieces") is True:                  # HERESY 2509: past one window in pieces, kept the same way
        req["nar_pieces"] = True
    if raw.get("abc_continue") is True:                # HERESY 3031: the opening planned on from, kept as yue-server keeps it (only when on)
        req["abc_continue"] = True
    if isinstance(raw.get("instrumental"), bool):      # HERESY 2153: the Creator's box, kept as yue-server keeps it (only when the request says it)
        req["instrumental"] = raw["instrumental"]
    # HERESY 3169: the score's own seed (-1 random, a number the seed), only when said; a score of the caller's own keeps none unless the page planned it
    # first (score_planned): as yue-server keeps it in a take. And the preset the take was sung under, and «changed» only when it was
    supplied = bool(str(raw.get("abc") or "").strip()) and raw.get("abc_continue") is not True and raw.get("score_planned") is not True
    if isinstance(raw.get("abc_seed"), int) and not isinstance(raw.get("abc_seed"), bool) and raw["abc_seed"] >= -1 and not supplied:
        req["abc_seed"] = raw["abc_seed"]
    if isinstance(raw.get("preset"), str) and raw["preset"] and len(raw["preset"].encode("utf-8")) <= 512:
        req["preset"] = raw["preset"]
        if raw.get("preset_changed") is True:
            req["preset_changed"] = True
    if "plan_retries" in raw:                          # HERESY 3108: a broken plan planned again, as yue-server reads it (0..8), kept when asked
        if not isinstance(raw["plan_retries"], int) or isinstance(raw["plan_retries"], bool) or not 0 <= raw["plan_retries"] <= 8:
            return None, "plan_retries must be between 0 and 8"
        if raw["plan_retries"]:
            req["plan_retries"] = raw["plan_retries"]
    if isinstance(raw.get("plan_retried"), list) and raw["plan_retried"]:   # HERESY 3108: a page-planned score's record, kept with its take
        req["plan_retried"] = [{"seed": int(t["seed"]), "why": str(t.get("why", ""))} for t in raw["plan_retried"]
                               if isinstance(t, dict) and str(t.get("seed", "")).isdigit()]
        if str(raw.get("plan_seed", "")).isdigit():
            req["plan_seed"] = int(raw["plan_seed"])
    if req["cot"] not in ("full", "melody", "off"):
        return None, "cot must be full, melody or off"
    if req["output_format"] not in ("mp3", "wav16", "wav24", "wav32"):
        return None, "unknown output format"
    for key in ("style", "lyrics", "abc", "cot", "semantic_tokens", "output_format", "title", "vae", "parent"):
        if not isinstance(req[key], str):
            req[key] = DEFAULTS[key]
    if not isinstance(req["sliders"], list):
        req["sliders"] = []
    if not isinstance(req["loras"], list):
        req["loras"] = []
    for key in ("lm_seed", "seed", "steps", "lm_batch_size", "synth_batch_size", "peak_clip", "mp3_bitrate"):
        if not isinstance(req[key], int) or isinstance(req[key], bool):
            req[key] = DEFAULTS[key]
    if req["steps"] < 1:
        return None, "steps must be positive"
    if not 1 <= req["lm_batch_size"] <= mock.args.max_batch:
        return None, "lm_batch_size exceeds --max-batch"
    if not 1 <= req["synth_batch_size"] <= 9:
        return None, "synth_batch_size must be between 1 and 9"
    for name in ("abc_sampling", "semantic_sampling"):
        s = req[name]
        ok = (0 <= s["temperature"] <= 5 and 0 < s["top_p"] <= 1 and s["top_k"] >= 1 and s["repetition_penalty"] > 0 and
              1 <= s["penalty_window"] <= 100 and 0 <= s["min_tokens"] <= s["max_tokens"] and s["max_tokens"] >= 1)
        if not ok:
            return None, "sampling preset outside the protocol bounds"
    if req["vae"] and req["vae"] not in [v["name"] for v in mock.vaes]:
        return None, "unknown decoder (see /props vaes)"
    seen = set()
    for item in req["sliders"] or []:
        if not isinstance(item, dict) or item.get("id") not in [s[0] for s in mock.sliders]:
            return None, "unknown slider (see /props sliders)"
        if not 0 <= float(item.get("strength", 1.0)) <= 1:
            return None, "slider strength must be between 0 and 1"
        if item["id"] in seen:
            return None, "a slider is listed twice"
        seen.add(item["id"])
        item["strength"] = float(item.get("strength", 1.0))
    known = {e["id"]: e for e in LORAS}
    kept = []
    for item in req["loras"]:
        entry = known.get(item.get("id")) if isinstance(item, dict) else None
        if entry is None:
            return None, "unknown LoRA (see /props loras)"
        if entry.get("error"):
            return None, "the LoRA %s cannot load: %s" % (entry["name"], entry["error"])
        ar, nar = float(item.get("ar", 1.0)), float(item.get("nar", 1.0))
        if not (0 <= ar <= 2 and 0 <= nar <= 2):
            return None, "LoRA strengths go from 0 to 2"
        if any(k["id"] == entry["id"] for k in kept):
            return None, "a LoRA is listed twice"
        ar, nar = (ar if "ar" in entry["halves"] else 0.0), (nar if "nar" in entry["halves"] else 0.0)
        if ar or nar:
            kept.append({"id": entry["id"], "ar": ar, "nar": nar})
    req["loras"] = kept
    if req["plan_only"] and (req["cot"] == "off" or (req["abc"] and not req.get("abc_continue")) or req["semantic_tokens"]):   # 3031: as yue-server, an opening may be planned on
        return None, "plan_only needs full or melody mode, no supplied score and no semantic stream"
    if req["lm_seed"] < 0:
        req["lm_seed"] = random_seed()
    if req["seed"] < 0:
        req["seed"] = random_seed()
    if req.get("abc_seed") == -1:                      # HERESY 3169
        req["abc_seed"] = random_seed()
    req["vae"] = req["vae"] or mock.vaes[0]["name"]
    return req, None


def score_seed(req):                                   # HERESY 3169: the seed a request's score is drawn on: its own, else the music's (yue2 request_score_seed)
    s = req.get("abc_seed", -2)
    return s if isinstance(s, int) and s >= 0 else req["lm_seed"]


def wav_peaks(data, buckets=900):
    """900 peaks (0..1, both channels) and the length, like the server's /library/peaks."""
    tag, channels, rate = struct.unpack("<HHI", data[20:28])
    bits = struct.unpack("<H", data[34:36])[0]
    body = data[44:]
    if bits == 24:
        n = len(body) // 3
        widened = bytearray(n * 4)            # each sample shifted into the top of an int32
        widened[1::4], widened[2::4], widened[3::4] = body[0:n * 3:3], body[1:n * 3:3], body[2:n * 3:3]
        values, scale = array("i", bytes(widened)), 2147483648.0
    elif bits == 32 and tag == 3:
        values, scale = array("f", body[:len(body) // 4 * 4]), 1.0
    else:
        values, scale = array("h", body[:len(body) // 2 * 2]), 32768.0
    channels = max(1, channels)
    frames = len(values) // channels
    size = max(1, frames // buckets)
    peaks = []
    for b in range(buckets):
        chunk = values[b * size * channels:(b + 1) * size * channels]
        if not chunk:
            break
        peaks.append(round(max(max(chunk), -min(chunk)) / scale, 3))
    return peaks, frames / float(rate or 48000)


def wav_seconds(data):
    if data[:4] == b"RIFF" and data[8:12] == b"WAVE":
        rate = struct.unpack("<I", data[24:28])[0] or 1
        block = struct.unpack("<H", data[32:34])[0] or 1
        return max(0.0, (len(data) - 44) / block / rate)
    if data[:3] == b"ID3" or (len(data) > 1 and data[0] == 0xFF and (data[1] & 0xE0) == 0xE0):
        return len(data) / 16000.0      # about 128 kbps
    return None


def make_handler(mock):
    class Handler(BaseHTTPRequestHandler):
        server_version = "yue-server-mock"

        replied = False

        def log_message(self, *args):
            pass

        def send_response(self, code, message=None):
            self.replied = True
            super().send_response(code, message)

        def guarded(self, route):
            """Any exception in a route answers 400 with a JSON error (bad input), like the real server, instead
            of dropping the connection with no reply."""
            self.replied = False
            try:
                route()
            except (BrokenPipeError, ConnectionResetError):
                pass
            except Exception as exc:
                mock.log("[Server] %s %s failed: %s: %s" % (self.command, urlparse(self.path).path, type(exc).__name__, exc))
                if not self.replied:        # once the status line is out, nothing more can be said
                    try:
                        self.error(400, "bad request: %s" % exc)
                    except OSError:
                        pass

        def tour_kit(self):                                  # HERESY 3589
            tv, kit = self.labmod("tour_voice"), mock.outputs.parent / (mock.outputs.name + "-kit")
            if tv and not (kit / "docs").exists():
                kit.mkdir(parents=True, exist_ok=True)
                (kit / "docs").symlink_to((Path(__file__).resolve().parents[1] / "docs").resolve())
            return tv, kit

        def do_GET(self):
            self.stalled()
            self.guarded(self.route_get)

        def do_POST(self):
            self.stalled()
            self.guarded(self.route_post)

        def stalled(self):
            """HERESY 2101: the checks' own stall of the line (POST /mock/stall {ms}): every request but the checks' own waits until it ends, as on
            a road where both the Studio and its lab fall silent in the same millisecond"""
            until = LABMODS.get("stall_until", 0)
            p = urlparse(self.path).path
            if until and not p.startswith("/mock/") and p != "/lab/mock-k98":
                import time as _time
                left = until - _time.time()
                if left > 0:
                    _time.sleep(min(left, 30.0))

        # -------------------------------------------------------- helpers
        def send(self, code, body, mime="application/json", extra=None):
            if isinstance(body, (dict, list)):
                body = json.dumps(body).encode()
            elif isinstance(body, str):
                body = body.encode()
            self.send_response(code)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(body)))
            for key, value in (extra or {}).items():
                self.send_header(key, value)
            self.end_headers()
            if self.command != "HEAD":
                ln = LABMODS.get("line")
                if ln and len(body) > 4096 and re.search(ln["paths"], self.path):   # HERESY 3324: the checks' line
                    i = 0
                    while i < len(body):
                        ln = LABMODS.get("line") or ln   # a line set anew carries what is on its way too
                        k = line_take(ln, min(16384, len(body) - i))
                        self.wfile.write(body[i:i + k])
                        i += k
                    return
                self.wfile.write(body)

        def error(self, code, message):
            self.send(code, {"error": message})

        def body(self):
            length = int(self.headers.get("Content-Length") or 0)
            return self.rfile.read(length) if length else b""

        def query(self):
            return {k: v[0] for k, v in parse_qs(urlparse(self.path).query, keep_blank_values=True).items()}

        def labmod(self, name):
            """HERESY 2081, 2083: the lab's own lab/lease.py or lab/backups.py (the nearest lab/ above the mock), loaded once: its state lives as long
            as the mock; None when there is none (the routes then answer 404, as a lab before them)"""
            if name in LABMODS:
                return LABMODS[name]
            m = None
            try:
                import importlib.util
                import tempfile
                found = next((d / "lab" / (name + ".py") for d in Path(__file__).resolve().parents if (d / "lab" / (name + ".py")).is_file()), None)
                if found is not None:
                    spec = importlib.util.spec_from_file_location("lab_" + name, found)
                    m = importlib.util.module_from_spec(spec)
                    if name in ("virtualdj", "tour_voice") and str(found.parent) not in sys.path:   # HERESY 3483: it reads places.py and winx.py beside it; 3589: hf_access.py, paths.py, weights.py
                        sys.path.append(str(found.parent))
                    spec.loader.exec_module(m)
                    if name == "virtualdj":
                        m.USER = tempfile.mkdtemp(prefix="ruach-mock-vdj-")
                    if name == "backups":
                        m.setup(tempfile.mkdtemp(prefix="ruach-mock-kit-"), mock.outputs)
                    if name == "llm_hosts":   # HERESY 2097: the Writer's hosts in a folder of the mock's, OpenRouter its stand-in
                        m.FOLDER = tempfile.mkdtemp(prefix="ruach-mock-llm-")
                        m.OPENROUTER = "http://127.0.0.1:%d/fakeor/api/v1" % self.server.server_address[1]
            except (OSError, ImportError) as e:
                mock.log("[Server] no lab/%s.py beside the mock: %s" % (name, e))
                m = None
            LABMODS[name] = m
            return m

        def virtualdj(self, fn):
            """HERESY 3483: the lab's own lab/virtualdj.py on a settings folder of the mock's; its refusals as the lab sends them"""
            m = self.labmod("virtualdj")
            if m is None:
                return self.error(404, "no lab/virtualdj.py beside the mock")
            try:
                return self.send(200, fn(m))
            except m.Refused as e:
                return self.error(409, str(e))
            except FileNotFoundError as e:
                return self.error(404, str(e))
            except ValueError as e:
                return self.error(400, str(e))

        def writer(self, fn):
            """the lab's own lab/writer.py answers, on the mock's folder; its refusals as the lab sends them"""
            try:
                import importlib.util
                here = Path(__file__).resolve()   # the studio's lab/, the nearest above the mock (a kitchen copy sits deeper)
                found = next((d / "lab" / "writer.py" for d in here.parents if (d / "lab" / "writer.py").is_file()), None)
                if found is None:
                    raise ImportError("no lab/writer.py above " + str(here.parent))
                spec = importlib.util.spec_from_file_location("lab_writer", found)
                w = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(w)
            except (OSError, ImportError) as e:
                return self.error(404, "no lab/writer.py beside the mock: %s" % e)
            try:
                return self.send(200, fn(w))
            except FileNotFoundError as e:
                return self.error(404, str(e))
            except ValueError as e:
                return self.error(400, str(e))

        def versions(self, fn):
            """HERESY 1519: the lab's own lab/creator_versions.py answers, on the mock's folder, as writer() does"""
            try:
                import importlib.util
                here = Path(__file__).resolve()
                found = next((d / "lab" / "creator_versions.py" for d in here.parents if (d / "lab" / "creator_versions.py").is_file()), None)
                if found is None:
                    raise ImportError("no lab/creator_versions.py above " + str(here.parent))
                spec = importlib.util.spec_from_file_location("lab_creator_versions", found)
                m = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(m)
            except (OSError, ImportError) as e:
                return self.error(404, "no lab/creator_versions.py beside the mock: %s" % e)
            try:
                return self.send(200, fn(m))
            except FileNotFoundError as e:
                return self.error(404, str(e))
            except ValueError as e:
                return self.error(400, str(e))

        # ----------------------------------------------------------- GET
        def route_get(self):
            path, q = urlparse(self.path).path, self.query()
            if path == "/":
                if not PAGE.is_file():
                    return self.send(404, "build/tools/public/index.html is missing: run ./build.sh first\n", "text/plain")
                return self.send(200, PAGE.read_bytes(), "text/html; charset=utf-8", {"Cache-Control": "no-store"})
            if path == "/lab/sounds/vowels.json" or re.match(r"^/lab/sounds/v[aeiou]-\d+\.mp3$", path):   # HERESY 1624: the roll's vowels from the studio's lab/sounds; the piano and the choir stay unserved, as ever
                found = next((d / "lab" / "sounds" for d in Path(__file__).resolve().parents if (d / "lab" / "sounds").is_dir()), None)
                f = found / path.rsplit("/", 1)[1] if found else None
                if not f or not f.is_file():
                    return self.error(404, "no " + path)
                return self.send(200, f.read_bytes(), "application/json" if f.suffix == ".json" else "audio/mpeg")
            if mock.args.guide and path.startswith("/lab/guide/"):   # HERESY 3488: the guide's files and the Guided Tour's words, from the tree's own docs/, as the lab serves them
                docs = (Path(__file__).resolve().parents[1] / "docs").resolve()
                f = (docs / urllib.parse.unquote(path[len("/lab/guide/"):])).resolve()
                if docs not in f.parents or not f.is_file():
                    return self.error(404, "no such page of the guide")
                kinds = {".md": "text/markdown; charset=utf-8", ".png": "image/png", ".jpg": "image/jpeg", ".webp": "image/webp", ".svg": "image/svg+xml", ".html": "text/html; charset=utf-8",
                         ".json": "application/json", ".vtt": "text/vtt; charset=utf-8", ".mp3": "audio/mpeg", ".ogg": "audio/ogg", ".opus": "audio/ogg", ".m4a": "audio/mp4"}
                data, mime = f.read_bytes(), kinds.get(f.suffix.lower(), "application/octet-stream")
                span = byte_range(self.headers.get("Range"), len(data))
                if span == "unsatisfiable":
                    return self.send(416, b"", mime, {"Accept-Ranges": "bytes", "Content-Range": "bytes */%d" % len(data)})
                if span:
                    return self.send(206, data[span[0]:span[1] + 1], mime, {"Accept-Ranges": "bytes", "Content-Range": "bytes %d-%d/%d" % (span[0], span[1], len(data))})
                return self.send(200, data, mime, {"Accept-Ranges": "bytes"})
            if path == "/lab/tour/voice" or path.startswith("/lab/tour/voice/"):   # HERESY 3589: the lab's own tour_voice.py, over the tree's voices.json and a models/ of the mock's
                tv, kit = self.tour_kit()
                if not tv:
                    return self.error(404, "no lab/tour_voice.py beside the mock")
                if path == "/lab/tour/voice":
                    return self.send(200, tv.state(kit, q.get("lang", "")))
                try:
                    data = tv.file(kit, *path[len("/lab/tour/voice/"):].split("/", 1)).read_bytes()
                except (FileNotFoundError, ValueError) as e:
                    return self.error(404, str(e))
                span = byte_range(self.headers.get("Range"), len(data))
                if span and span != "unsatisfiable":
                    return self.send(206, data[span[0]:span[1] + 1], "audio/ogg", {"Accept-Ranges": "bytes", "Content-Range": "bytes %d-%d/%d" % (span[0], span[1], len(data))})
                return self.send(200, data, "audio/ogg", {"Accept-Ranges": "bytes"})
            if path == "/lab/presets" and q.get("kind") == "eq":   # HERESY 3307: the equalizer's own curves, the lab's answer's «eqs»
                return self.send(200, {"eqs": EQ_MINE.get(q.get("scope", ""), [])})
            if path == "/lab/derived" and mock.name_ok(q.get("name", "")) and (mock.outputs / q["name"] / "derived").is_dir():   # HERESY 3576: the sets brought here
                return self.send(200, {"name": q["name"], "running": [], "marks": {}, "landed": [], "trash": [], "derived": [
                    json.loads(m.read_text(encoding="utf-8")) for m in sorted((mock.outputs / q["name"] / "derived").glob("*/manifest.json"))]})
            if path == "/lab/chain/batch" and LABMODS.get("batch"):   # HERESY 2118: the checks' batch (POST /mock/batch), as the lab answers it
                return self.send(200, LABMODS["batch"])
            if path == "/lab/art/remove":   # HERESY 2175: as the lab answers a GET there now: it changes nothing
                return self.error(405, "taking a cover off is a POST /art/remove {name} now: a GET changes nothing")
            if path == "/lab/models/migration":   # HERESY 2330: the models' move, as the lab says it; POST /mock/migration sets its last sums
                return self.send(200, {"sums": LABMODS.get("migration"), "held": False, "waiting": [], "log": "user/migration-2.0.7.log"})
            if path == "/lab/lease":   # HERESY 2081: who holds the lease, as the lab says it
                m = self.labmod("lease")
                return self.send(200, m.state(q.get("scope", ""), q.get("id", ""))) if m else self.error(404, "no lab/lease.py beside the mock")
            if path in ("/lab/radio/switch", "/lab/radio/takes"):   # HERESY 3519: the radio as the Librarian sees it: two channels, the tags kept in memory
                r = LABMODS.setdefault("radio", {"on": False, "takes": {}, "no": {}})
                if path.endswith("switch"):
                    return self.send(200, {"on": r["on"], "port": 17999 if r["on"] else None, "air": ["psalms"] if r["on"] else [], "key": True})
                return self.send(200, {"channels": [{"id": "psalms", "name": "Living Water 3519", "colour": "gold", "on": True}, {"id": "rock", "name": "Red Line 3519", "colour": "red", "on": False}],
                                       "takes": r["takes"], "no": r["no"]})
            if path == "/lab/virtualdj":   # HERESY 3483
                return self.virtualdj(lambda m: m.state(m.USER, q.get("scope", "")))
            if path == "/lab/backups":   # HERESY 2083: the lab's own backups.py on a folder of the mock's
                m = self.labmod("backups")
                return self.send(200, m.status()) if m else self.error(404, "no lab/backups.py beside the mock")
            if path == "/lab/topology":   # HERESY 2085: the lab's own topology.py on the Forge's sysfs and nvidia-smi (lab/test_topology.py's)
                m, fx = self.labmod("topology"), self.labmod("test_topology")
                if not m or not fx:
                    return self.error(404, "no lab/topology.py beside the mock")
                if "topo" not in LABMODS:
                    import tempfile
                    LABMODS["topo"] = {"root": fx.forge(tempfile.mkdtemp(prefix="ruach-mock-topo-")), "nvidia": True}
                t = LABMODS["topo"]
                mock.requests.append({"path": path, "fresh": q.get("fresh", "")})
                return self.send(200, dict(m.gather(run=fx.smi(nvidia=t["nvidia"]), sysfs=t["root"], arc=fx.ARC), probed=0, age_s=0))
            if path in ("/lab/ears", "/lab/listen") and (path == "/lab/ears" or q.get("ears")):   # HERESY 3313: the lab's own ears_stream.py
                m = self.labmod("byte_ranges")
                if not m:
                    return self.error(404, "no lab/byte_ranges.py beside the mock")
                labdir, py = Path(m.__file__).resolve().parent, None
                py = lab_python(labdir)
                if isinstance(py, str):
                    return self.error(501, py)
                v1, v2 = q.get("v1", ""), q.get("v2", "")
                if q.get("ears") != "check" and not all(n and "/" not in n and not n.startswith(".") and (mock.outputs / n / "request.json").is_file() for n in (v1, v2)):
                    return self.error(404, "no such takes")
                d1, d2 = str(mock.outputs / (v1 or "_")), str(mock.outputs / (v2 or "_"))
                import subprocess
                if path == "/lab/ears":
                    mock.requests.append({"path": path, "v1": v1, "v2": v2, "full": q.get("full", "")})
                    pr = subprocess.run([str(py), "-c", EARS_CHILD, str(labdir), "pair", d1, d2, q.get("full", "")], capture_output=True, timeout=180)
                    if pr.returncode != 0:
                        return self.error(500, "ears_stream: " + pr.stderr.decode(errors="replace")[-300:])
                    return self.send(200, json.loads(pr.stdout))
                mock.requests.append({"path": path, "ears": q.get("ears"), "v1": v1, "v2": v2, "left": q.get("left", ""), "right": q.get("right", ""), "match": q.get("match", ""), "range": self.headers.get("Range", "")})
                args = ([str(py), "-c", EARS_CHILD, str(labdir), "check", d1, d2, self.headers.get("Range", ""), self.command] if q.get("ears") == "check" else
                        [str(py), "-c", EARS_CHILD, str(labdir), "send", d1, d2, q.get("left", "1M"), q.get("right", "2M"), q.get("codec", ""), self.headers.get("Range", ""), self.command,
                         "match=" + q.get("match", "1"), "align=" + q.get("align", "1")])
                pr = subprocess.run(args, capture_output=True, timeout=180)
                if pr.returncode != 0 or len(pr.stdout) < 4:
                    return self.error(500, "ears_stream: " + pr.stderr.decode(errors="replace")[-300:])
                hl = int.from_bytes(pr.stdout[:4], "little")
                head, body = json.loads(pr.stdout[4:4 + hl]), pr.stdout[4 + hl:]
                if head.get("error"):
                    return self.error(head.get("code", 415), head["error"])
                hh = head["headers"]
                return self.send(head["code"], body, hh.get("Content-Type", "application/octet-stream"), {k: v for k, v in hh.items() if k not in ("Content-Type", "Content-Length")})
            if path == "/lab/listen":   # HERESY 2088: the player's Opus stream, the take's audio through the lab's own byte_ranges.py
                m, name = self.labmod("byte_ranges"), q.get("name", "")
                if m and q.get("lift") and name and "/" not in name and not name.startswith("."):
                    # HERESY 3289: the lifted stream and the equalizer's curve made by the lab's own lift_stream.py and eqlib.py from the take's WAV, in the
                    # lab's own environment (numpy and scipy, which the mock's Python need not have), its head and body passed on as the lab sends them
                    labdir, wav = Path(m.__file__).resolve().parent, mock.audio_of(name)   # 3571: the mock's MP3 is WAV data under that name
                    if not wav.is_file():
                        return self.error(404, "no sound in take " + name)
                    py = lab_python(labdir)
                    if isinstance(py, str):
                        return self.error(501, py)
                    mock.requests.append({"path": path, "name": name, "range": self.headers.get("Range", ""), "lift": q.get("lift"), "eq": q.get("eq", ""), "codec": q.get("codec", "")})
                    import subprocess
                    p = subprocess.run([str(py), "-c", LIFT_CHILD, str(labdir), str(wav), q.get("lift", ""), q.get("codec", ""), q.get("eq", ""), self.headers.get("Range", ""), self.command],
                                       capture_output=True, timeout=180)
                    if p.returncode != 0 or len(p.stdout) < 4:
                        return self.error(500, "lift_stream: " + p.stderr.decode(errors="replace")[-300:])
                    hl = int.from_bytes(p.stdout[:4], "little")
                    head, body = json.loads(p.stdout[4:4 + hl]), p.stdout[4 + hl:]
                    if head.get("error"):
                        return self.error(415, head["error"])
                    hh = head["headers"]
                    return self.send(head["code"], body, hh.get("Content-Type", "application/octet-stream"), {k: v for k, v in hh.items() if k not in ("Content-Type", "Content-Length")})
                if not m or q.get("codec") not in ("opus", "opus192") or not name or "/" in name or name.startswith("."):   # HERESY 3289: or Opus 192
                    return self.error(404 if not m else 400, "no lab/byte_ranges.py beside the mock" if not m else "codec=opus or opus192 and a take")
                audio = mock.audio_of(name)
                if not audio.is_file():
                    return self.error(404, "no take " + name)
                mock.requests.append({"path": path, "name": name, "range": self.headers.get("Range", ""), "codec": q.get("codec")})
                return m.send(self, audio, "audio/ogg", cache="no-cache")
            if path == "/lab/catalog/sizes":   # HERESY 3341: each take's room on disk, the lab's own take_sizes.py on the mock's outputs; the mock's trash holds none
                m = self.labmod("take_sizes")
                if m is None:
                    return self.error(404, "no lab/take_sizes.py beside the mock")
                return self.send(200, m.answer(mock.outputs, mock.outputs / ".no-trash"))
            if path == "/lab/trash":   # HERESY 1168
                return self.send(200, {"items": []})
            if path in ("/lab/llm/hosts", "/lab/llm/openrouter/models"):   # HERESY 2097: the lab's own llm_hosts.py on a folder of the mock's; no writer of its own
                m = self.labmod("llm_hosts")
                if m is None:
                    return self.error(404, "no lab/llm_hosts.py beside the mock")
                if path == "/lab/llm/hosts":
                    return self.send(200, m.state(m.FOLDER, q.get("scope", ""), {}))
                return self.send(*m.models(m.FOLDER, q.get("scope", "")))
            if path.startswith("/fakeor/"):
                return self.fake_or(path)
            if path == "/lab/writer/versions":   # HERESY 1519: the Creator's versions, the lab's own code on a folder of the mock's
                return self.versions(lambda m: m.get(mock.writer_kit, q.get("id", ""), q.get("title", ""), q.get("scope", "")) if (q.get("id") or q.get("title"))
                                     else m.listing(mock.writer_kit, q.get("scope", "")))
            if path == "/lab/writer":   # HERESY 1168: the Writer's notebook, the lab's own code on a folder of the mock's
                return self.writer(lambda w: w.get(mock.writer_kit, q["id"], q.get("scope", "")) if q.get("id")
                                   else w.listing(mock.writer_kit, q.get("scope", "")))
            if path == "/health":
                return self.send(200, {"status": "ok"})
            if path == "/lab/health":   # HERESY 2955: as the lab answers it, Whisper here unless /mock/flags said not
                return self.send(200, {"ok": True, "busy": False, "jobs": {}, "workers": [], "whisper": mock.whisper_on})
            if path == "/props":
                return self.send(200, {
                    "version": mock.version, "model": _gguf("YuE2-3B-%s.gguf" % mock.settings["model"]),
                    "vae": _gguf("YuE2-Vae-F32.gguf"), "sample_rate": 48000, "frame_rate": 25, "context": 24576,
                    "vaes": mock.vaes, "default_vae": mock.vaes[0]["name"],
                    "sliders": [{"id": s[0], "label": s[1], "description": s[2]} for s in mock.sliders],
                    "loras": LORAS, "sources": SOURCES,
                    "max_batch": mock.args.max_batch, "transcriber": not mock.args.no_transcriber,
                    "outputs": not mock.args.no_outputs, "defaults": DEFAULTS})
            if path == "/logs":
                return self.stream_logs()
            if path == "/settings":
                return self.send(200, self.settings_json())
            if path == "/hardware":
                gpus = [] if mock.args.no_gpu else [{
                    "name": "CUDA0", "description": mock.args.gpu_name, "total_bytes": 34190917632,
                    "free_bytes": 34190917632 - 1181116006 - sum(mock.loaded.values())}]
                return self.send(200, {"gpus": gpus, "loaded_bytes": sum(mock.loaded.values()),
                                       "loaded_modules": len(mock.loaded), "busy": mock.active is not None})
            if path == "/job":
                return self.get_job(q)
            if path.startswith("/library") and not mock.args.no_outputs:
                return self.get_library(path, q)
            if path == "/mock/requests":
                return self.send(200, mock.requests)
            if path == "/mock/seen":   # HERESY 2097
                return self.send(200, mock.seen)
            if path == "/mock/info":
                return self.send(200, {"outputs": shown(mock.outputs)})
            if path.startswith("/fakechat-"):
                return self.fake_chat_get(path)
            self.error(404, "not found")

        def stream_logs(self):
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            with mock.log_cv:
                backlog = list(mock.log_lines)
                cursor = mock.log_seq
            try:
                for _, line in backlog:
                    self.wfile.write(("data: %s\n\n" % line).encode())
                self.wfile.flush()
                while True:
                    with mock.log_cv:
                        mock.log_cv.wait_for(lambda: mock.log_seq > cursor, timeout=2)
                        fresh = [(s, l) for s, l in mock.log_lines if s >= cursor]
                        cursor = mock.log_seq
                    for _, line in fresh:
                        self.wfile.write(("data: %s\n\n" % line).encode())
                    self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError, OSError):
                return

        def get_job(self, q):
            with mock.jobs_lock:
                job = mock.jobs.get(q.get("id", ""))
            if not job:
                return self.error(404, "job not found")
            if "result" not in q:
                out = {"status": ("cancelled" if job["cancel"] else "queued") if job["status"] == "running" and not job["started"] else job["status"]}   # HERESY 3571: a cancel while it waits
                if job["kind"] == "synth":
                    out["lm_seed"] = job["request"]["lm_seed"]
                    out["seed"] = job["request"]["seed"]
                    out["abc_seed"] = score_seed(job["request"])   # HERESY 3169
                if job["status"] == "done":
                    out["takes"] = job["takes"]
                    if job["abc"]:
                        out["abc"] = job["abc"]
                if job["status"] == "failed" and job["error"]:
                    out["error"] = job["error"]
                    if job.get("abc"):
                        out["abc"] = job["abc"]
                if job["status"] == "done" and job.get("kv_fit"):   # HERESY 3163
                    out["kv_fit"] = job["kv_fit"]
                if job["status"] == "done" and job["kind"] == "synth" and mock.score_warning:   # HERESY 3502: a plan asked alone too
                    out["score_warning"] = mock.score_warning
                if job["status"] == "done" and job.get("vocal_moved"):   # HERESY 3503
                    out["vocal_moved"] = job["vocal_moved"]
                if job["status"] in ("done", "failed") and job.get("plan_retried"):   # HERESY 3108
                    out["plan_retried"] = job["plan_retried"]
                    if job["status"] == "done" and job.get("plan_seed", -1) >= 0:
                        out["plan_seed"] = job["plan_seed"]
                return self.send(200, out)
            if job["status"] != "done":
                return self.error(404, "result not ready")
            return self.send(200, job["result"], job["mime"])

        def get_library(self, path, q):
            if path == "/library":
                return self.send(200, {"takes": mock.library()})
            name = q.get("name", "")
            if not mock.name_ok(name):
                return self.error(404, "no such take")
            folder = mock.outputs / name
            if path == "/library/peaks":
                mock.requests.append({"path": "/library/peaks", "name": name})
                if not mock.peaks_on:
                    return self.error(500, "cannot decode the audio")
                cache = folder / "peaks.json"
                if not cache.is_file():
                    audio = mock.audio_of(name)
                    peaks, seconds = wav_peaks(audio.read_bytes())
                    write_atomic(cache, json.dumps({"peaks": peaks, "seconds": round(seconds, 3)}))
                return self.send(200, cache.read_bytes())
            if path == "/library/request":
                return self.send(200, (folder / "request.json").read_bytes())
            if path == "/library/flac":
                mock.requests.append({"path": "/library/flac", "name": name})
                if (folder / "audio.mp3").is_file():
                    return self.error(400, "this take was made as MP3; a FLAC of it would not sound any better")
                return self.send(200, b"fLaC" + bytes(64), "audio/flac",
                                 {"Content-Disposition": disposition("attachment", folder, name, ".flac", q)})
            if path == "/library/mp3":
                # The real server encodes and tags; the page only needs the request and the file name
                kbps = q.get("kbps", "320")
                mock.requests.append({"path": "/library/mp3", "name": name, "kbps": kbps})
                if kbps not in ("128", "192", "256", "320"):
                    return self.error(400, "kbps must be 128, 192, 256 or 320")
                return self.send(200, b"ID3\x04\x00\x00\x00\x00\x00\x00" + b"\xff\xfb" * 64, "audio/mpeg",
                                 {"Content-Disposition": disposition("attachment", folder, name, ".mp3", q)})
            # HERESY 1053, 1145: the player listens through /library/listen (FLAC on the real server); here the same audio as
            # /library/audio, so the page's player plays as it does at home instead of falling back to the WAV
            if path in ("/library/audio", "/library/listen"):
                mock.requests.append({"path": path, "name": name, "range": bool(self.headers.get("Range"))})
                audio = mock.audio_of(name)
                data = audio.read_bytes()
                mime = "audio/mpeg" if audio.suffix == ".mp3" else "audio/wav"
                # saved copies are named after the song, and played in place (like the real server)
                head = {"Accept-Ranges": "bytes", "Content-Disposition": disposition("inline", folder, name, audio.suffix, q)}
                span = byte_range(self.headers.get("Range"), len(data))
                if span == "unsatisfiable":
                    return self.send(416, b"", mime, dict(head, **{"Content-Range": "bytes */%d" % len(data)}))
                if span:
                    start, end = span
                    return self.send(206, data[start:end + 1], mime, dict(head, **{"Content-Range": "bytes %d-%d/%d" % (start, end, len(data))}))
                return self.send(200, data, mime, head)
            self.error(404, "not found")

        # ---------------------------------------------------------- POST
        def route_post(self):
            path, q = urlparse(self.path).path, self.query()
            if path == "/lab/presets":   # HERESY 3307: the equalizer's own curves (kind eq) as the lab keeps them; any other kind is not the mock's
                raw = self.body()
                mock.requests.append({"path": "/lab/presets", "query": q, "body": raw.decode("utf-8", "replace")})
                try:
                    req = json.loads(raw or b"{}")
                except ValueError:
                    return self.error(400, "bad JSON")
                if req.get("kind") != "eq":
                    return self.error(404, "unknown path")
                items, name, op = EQ_MINE.setdefault(q.get("scope", ""), []), str(req.get("name") or "").strip(), req.get("op", "put")
                to = str(req.get("to") or "").strip()
                bad_name = lambda s: not s or len(s) > 120 or any(c in s for c in '/\\*~?:"<>|')
                if bad_name(name) or (op == "rename" and bad_name(to)):
                    return self.error(400, "Names never hold / \\ * ~ ? : \" < > | nor invisible characters.")
                rest = [x for x in items if x["name"] != name]
                if op == "put":
                    d = req.get("data") or {}
                    if not isinstance(d.get("gains"), list) or len(d["gains"]) != 30:
                        return self.error(400, "an equalizer curve is {pre, gains} with 30 gains")
                    rest.append({"name": name, "saved": time.strftime("%Y-%m-%d %H:%M"), "curve": {"pre": round(float(d.get("pre") or 0), 1), "gains": [round(float(x), 1) for x in d["gains"]]}})
                elif op == "rename":
                    was = [x for x in items if x["name"] == name]
                    if not was:
                        return self.error(404, "no eq preset named " + name)
                    if to != name and any(x["name"] == to for x in rest):
                        return self.error(400, "another eq preset is named " + to)
                    rest.append(dict(was[0], name=to))
                elif op != "delete":
                    return self.error(400, "op is put, delete or rename")
                rest.sort(key=lambda x: x["name"].lower())
                EQ_MINE[q.get("scope", "")] = rest
                return self.send(200, {"eqs": rest})
            if path == "/mock/plan-hold":   # HERESY 3022: the checks' own hook: a plan held at its end until let go
                import json as _json
                asked = _json.loads(self.body() or b"{}")
                LABMODS["score_hold" if asked.get("score") else "plan_hold"] = bool(asked.get("on"))
                return self.send(200, {"on": bool(asked.get("on"))})
            if path == "/mock/latents":   # HERESY 3313: the checks' own hook: these takes keep latents of their own seed (one seed, the same latents), and music tokens of theirs
                import json as _json, random as _random
                o = _json.loads(self.body() or b"{}")
                done = []
                for n in o.get("names", []):
                    f = mock.outputs / str(n)
                    if "/" in str(n) or not (f / "request.json").is_file():
                        continue
                    if "seed" in o:
                        rnd = _random.Random(int(o["seed"]))
                        (f / "latents.f32").write_bytes(struct.pack("<iii", 2, 100, 64) + struct.pack("<6400f", *[rnd.uniform(-1, 1) for _ in range(6400)]))
                    if "tokens" in o:                   # the music tokens of a seed (one AR's codes): the request's semantic_tokens, 600 of them
                        rq = _json.loads((f / "request.json").read_text(encoding="utf-8") or "{}")
                        rt = _random.Random(int(o["tokens"]))
                        rq["semantic_tokens"] = ",".join(str(rt.randrange(32768)) for _ in range(600))
                        (f / "request.json").write_text(_json.dumps(rq), encoding="utf-8")
                    done.append(n)
                cp = o.get("copy") or {}
                if cp.get("from") and cp.get("to"):   # the second one another decoder of the first: its sound later by delay frames and db quieter (24-bit WAVs)
                    src, dst = mock.outputs / str(cp["from"]) / "audio.wav", mock.outputs / str(cp["to"]) / "audio.wav"
                    raw = src.read_bytes()
                    head, pcm = raw[:44], raw[44:] * max(1, int(cp.get("repeat", 1)))   # repeat: both made that many times longer (the demo takes are 4 s)
                    if cp.get("noise"):                 # and a broadband hiss under the tone (a steady tone aligns on any of its periods), the same each time
                        rnd, amp = _random.Random(3313), float(cp["noise"]) * 8388607
                        n0 = len(pcm) // 3
                        pcm = b"".join(max(-8388607, min(8388607, int.from_bytes(pcm[3 * i:3 * i + 3], "little", signed=True) + int(rnd.uniform(-amp, amp)))).to_bytes(3, "little", signed=True) for i in range(n0))
                        cp["repeat"] = max(2, int(cp.get("repeat", 1)))   # written back below
                    if int(cp.get("repeat", 1)) > 1:
                        head = head[:40] + struct.pack("<I", len(pcm))
                        head = head[:4] + struct.pack("<I", 36 + len(pcm)) + head[8:]
                        src.write_bytes(head + pcm)
                    k = 10 ** (float(cp.get("db", 0)) / 20)
                    n24 = len(pcm) // 3
                    vals = [int.from_bytes(pcm[3 * i:3 * i + 3], "little", signed=True) for i in range(n24)]
                    sh = int(cp.get("delay", 0)) * 2
                    vals = ([0] * sh + vals)[:n24]
                    out = bytearray(3 * n24)
                    for i, v in enumerate(vals):
                        out[3 * i:3 * i + 3] = max(-8388607, min(8388607, int(round(v * k)))).to_bytes(3, "little", signed=True)
                    dst.write_bytes(head + bytes(out))
                return self.send(200, {"names": done})
            if path == "/mock/line":    # HERESY 3324: the checks' own line: a rate, its stalls, the paths it carries
                import json as _json
                q3 = _json.loads(self.body() or b"{}")
                down = float(q3.get("down") or 0)
                LABMODS["line"] = {"down": down, "stalls": [(float(a), float(d)) for a, d in q3.get("stalls") or []], "paths": q3.get("paths") or r"^/(lab|library)/listen\?",
                                   "t0": time.time(), "tok": 0.0, "last": time.time()} if down > 0 else None
                return self.send(200, {"line": bool(LABMODS["line"])})
            if path == "/mock/stall":   # HERESY 2101: the checks' own hook: the line stalled for ms (0: at once again)
                import json as _json, time as _time
                ms = int(_json.loads(self.body() or b"{}").get("ms", 0) or 0)
                LABMODS["stall_until"] = _time.time() + ms / 1000.0 if ms > 0 else 0
                return self.send(200, {"ms": ms})
            if path == "/mock/migration":   # HERESY 2330: the checks' own hook: the last sums of the models' move ({} forgets them)
                import json as _json
                LABMODS["migration"] = _json.loads(self.body() or b"{}") or None
                return self.send(200, {"migration": LABMODS["migration"]})
            if path == "/mock/batch":   # HERESY 2118: the checks' own hook: the Refiner's batch as the lab would answer it ({} forgets it)
                import json as _json
                LABMODS["batch"] = _json.loads(self.body() or b"{}") or None
                return self.send(200, {"batch": LABMODS["batch"]})
            if path == "/lab/mock-k98":   # HERESY 2098–2101: the checks' own hook, never the lab's: a write path held back, failed, its tries kept
                import json as _json
                LABMODS["k98"] = dict(_json.loads(self.body() or b"{}"), seen={})
                return self.send(200, {"ok": True})
            if path in ("/lab/tour/voice/fetch", "/lab/tour/voice/stop"):   # HERESY 3589: from RUACH_HF_ENDPOINT, the check's own server; the page's scope is not held against it here
                tv, kit = self.tour_kit()
                body = json.loads(self.body() or b"{}")
                mock.requests.append({"path": path, "body": body})
                try:
                    return self.send(202, tv.fetch(kit, body) if path.endswith("fetch") else tv.stop())
                except ValueError as e:
                    return self.error(400, str(e))
            if path == "/lab/stems/bring":   # HERESY 3576: the lab's own stems_bring.py
                import subprocess
                m = self.labmod("byte_ranges")
                labdir = Path(m.__file__).resolve().parent if m else None
                if not labdir or not (labdir / "stems_bring.py").is_file():
                    return self.error(404, "no lab/stems_bring.py beside the mock")
                py, raw = lab_python(labdir), self.body()
                if isinstance(py, str):
                    return self.error(501, py)
                op = q.get("op", "part")
                mock.requests.append({"path": path, "op": op, "n": q.get("n"), "file": q.get("file"), "bytes": len(raw or b""), "body": raw.decode("utf-8", "replace") if op == "make" else ""})
                pr = subprocess.run([str(py), "-c", BRING_CHILD, str(labdir), str(mock.outputs.parent / (mock.outputs.name + "-cache")), str(mock.outputs), op, json.dumps(q)],
                                    input=raw or b"", capture_output=True, timeout=180)
                if pr.returncode != 0:
                    return self.error(500, "stems_bring: " + pr.stderr.decode(errors="replace")[-300:])
                code, answer = json.loads(pr.stdout)
                return self.send(code, answer)
            if path == "/lab/lease/mock-delay":   # HERESY 2081c: the checks' own hook, never the lab's: the lease's answers held back ms
                import json as _json
                LABMODS["lease_delay"] = int(_json.loads(self.body() or b"{}").get("ms", 0) or 0)
                return self.send(200, {"ms": LABMODS["lease_delay"], "posts": LABMODS.get("lease_posts", 0)})   # HERESY 2100: and how many came
            if path == "/lab/lease":   # HERESY 2100: the lease's requests counted, for the checks of one in flight
                LABMODS["lease_posts"] = LABMODS.get("lease_posts", 0) + 1
            if path == "/lab/lease" and LABMODS.get("lease_delay"):   # HERESY 2081c: held back, then answered as the lab answers (below)
                import time as _time
                _time.sleep(LABMODS["lease_delay"] / 1000.0)
            if path == "/lab/k85-write":   # HERESY 2081c: a write the checks make, kept with the page it names
                self.body()
                mock.requests.append({"path": path, "inst": q.get("inst", "")})
                return self.send(200, {"ok": True})
            if path == "/lab/topology/mock-nvidia":   # HERESY 2085: the checks' own hook, never the lab's: NVIDIA taken away or given back
                import json as _json
                t = LABMODS.get("topo")
                if t is None:
                    return self.error(404, "ask /lab/topology first")
                t["nvidia"] = bool(_json.loads(self.body() or b"{}").get("on", True))
                return self.send(200, {"nvidia": t["nvidia"]})
            # HERESY 2081: a write naming a page instance that does not hold its scope's lease is refused, as the lab refuses it (lab/lease.py)
            if path.startswith("/lab/") and q.get("inst"):
                m = self.labmod("lease")
                no = m.refusal(path[len("/lab"):], q) if m else None
                if no:
                    self.body()
                    mock.requests.append({"path": path, "refused": True, "inst": q.get("inst", "")})
                    return self.send(409, no)
            if path.startswith("/lab/radio/"):   # HERESY 3519: the switch, the headphones, a take next; a title with «private» may not go out
                r, raw = LABMODS.setdefault("radio", {"on": False, "takes": {}, "no": {}}), json.loads(self.body() or b"{}")
                mock.requests.append({"path": path, "query": q, "body": raw})
                if path.endswith("/switch"):
                    r["on"] = raw.get("on") is True
                    return self.send(200, {"on": r["on"], "port": 17999})
                if path.endswith("/tag"):
                    ok, no = [], {}
                    for t in raw.get("takes") or []:
                        if raw.get("to") == "in" and "private" in t:
                            no[t] = r["no"][t] = {"why": "private", "say": "A private name stands in its recipe"}
                            continue
                        ok.append(t)
                        x = r["takes"].setdefault(t, {})
                        for c in ("psalms", "rock") if raw.get("channel") == "all" else (raw.get("channel"),):
                            x.pop(c, None)
                            if raw.get("to"):
                                x[c] = raw["to"]
                    return self.send(200, {"tagged": ok, "no": no, "to": raw.get("to"), "channels": []})
                return self.send(200, {"ok": True, "items": []})
            if path in ("/lab/virtualdj", "/lab/virtualdj/send"):   # HERESY 3483: the settings; a sending, deck B the take's «parent» when none is named
                raw = json.loads(self.body() or b"{}")
                mock.requests.append({"path": path, "query": q, "body": raw})

                def side(name):
                    d = mock.outputs / name
                    if not name or "/" in name or not mock.audio_of(name).is_file():
                        raise FileNotFoundError("This take has no audio file: " + name)
                    r = json.loads((d / "request.json").read_text(encoding="utf-8"))
                    return {"take": name, "title": r.get("title") or name, "audio": mock.audio_of(name)}, str(r.get("parent") or "")

                def sent(m):
                    a, up = side(str(raw.get("a") or ""))
                    b = raw.get("b") or up
                    return m.deliver(m.USER, q.get("scope", ""), a, side(b)[0] if b else None)
                return self.virtualdj(sent if path.endswith("/send") else lambda m: m.put(m.USER, q.get("scope", ""), raw))
            if path == "/lab/art/remove":   # HERESY 2175: a cover taken off, a POST under the lease as the lab takes it; a name with «noart» answered as a take
                import json as _json      # without one (409, the lab's words), each sending kept with the page it names
                name = str(_json.loads(self.body() or b"{}").get("name") or "")
                mock.requests.append({"path": path, "name": name, "inst": q.get("inst", "")})
                if "noart" in name:
                    return self.send(409, {"error": "this take has no artwork"})
                return self.send(200, {"removed": name, "kept": "artwork-removed/20261106-120000.jpg"})
            k98 = LABMODS.get("k98")
            if k98 and path == k98.get("path"):   # HERESY 2099: each sending kept with its write id; held back or failed as the checks asked; a write id
                import time as _time              # done once answered with its first answer (as lab/write_once.py answers it)
                self.body()
                w = q.get("wid", "")
                mock.requests.append({"path": path, "k98": True, "wid": w, "inst": q.get("inst", ""), "at": _time.time()})
                if k98.get("times", 0) > 0:
                    k98["times"] -= 1
                    if k98.get("status"):
                        return self.send(int(k98["status"]), {"error": k98.get("error") or "held by the checks"})   # HERESY 2123: the words given
                    _time.sleep(float(k98.get("ms", 0)) / 1000.0)
                first = k98["seen"].get(w)
                if first is None:
                    first = k98["seen"][w] = {"ok": True, "wid": w, "done": len(k98["seen"]) + 1}
                    return self.send(200, first)
                return self.send(200, dict(first, again=True))
            if path in ("/lab/llm/hosts", "/lab/llm/key", "/lab/llm/openrouter/chat/completions"):   # HERESY 2097: as the lab answers them
                m = self.labmod("llm_hosts")
                if m is None:
                    return self.error(404, "no lab/llm_hosts.py beside the mock")
                raw = self.body()
                try:
                    if path == "/lab/llm/hosts":
                        return self.send(200, m.put(m.FOLDER, q.get("scope", ""), json.loads(raw or b"{}"), {}))
                    if path == "/lab/llm/key":
                        return self.send(200, m.set_key(m.FOLDER, q.get("scope", ""), json.loads(raw or b"{}").get("key"), {}))
                except ValueError as e:
                    return self.error(400, str(e))
                code, out = m.chat(m.FOLDER, q.get("scope", ""), raw)
                return self.send(code, out)
            if path.startswith("/fakeor/"):
                return self.fake_or(path)
            if path == "/lab/lease":   # HERESY 2081: the page's claim, beat, take and release
                m = self.labmod("lease")
                if m is None:
                    return self.error(404, "no lab/lease.py beside the mock")
                try:
                    return self.send(200, m.post(q, self.body()))
                except ValueError as e:
                    return self.error(400, str(e))
            if path.startswith("/lab/backups"):   # HERESY 2083: the lab's own backups.py, on a folder of the mock's; a test page's scope changes nothing
                m = self.labmod("backups")
                if m is None:
                    return self.error(404, "no lab/backups.py beside the mock")
                data = json.loads(self.body() or b"{}")

                def at(rel):
                    rel = str(rel or "")
                    if not rel or rel.startswith("/") or ".." in rel.split("/"):
                        raise ValueError("a file of the mock's folder")
                    return m._path(rel)
                if path == "/lab/backups":
                    return self.send(200, dict(m.status(), test=True) if q.get("scope") else m.configure(data))
                if path == "/lab/backups/now":
                    if q.get("scope"):
                        return self.send(200, dict(m.status(), test=True))
                    made = m.snapshot("now")
                    return self.send(200, dict(m.status(), made=made))
                if path == "/lab/backups/seen":
                    return self.send(200, m.seen(data.get("ids") or []))
                # the checks' own hooks, never the lab's: files laid (or broken), read; a snapshot of a kind; the start's check; a read over a file
                if path == "/lab/backups/mock-files":
                    for rel, text in (data.get("files") or {}).items():
                        f = at(rel)
                        f.parent.mkdir(parents=True, exist_ok=True)
                        f.write_text(str(text), encoding="utf-8")
                    return self.send(200, {"ok": True})
                if path == "/lab/backups/mock-read":
                    files = {rel: (at(rel).read_text(encoding="utf-8") if at(rel).is_file() else None) for rel in data.get("files") or []}
                    broken = m.H["dir"] / "broken"
                    return self.send(200, {"files": files, "broken": sorted(p.name for p in broken.iterdir()) if broken.is_dir() else []})
                if path == "/lab/backups/mock-snap":
                    return self.send(200, m.snapshot(str(data.get("kind") or "hourly")))
                if path == "/lab/backups/mock-start":
                    return self.send(200, dict(m.status(), fixed=m.check_all()))
                if path == "/lab/backups/mock-recover":
                    f = at(data.get("file"))
                    before = (f.stat().st_mtime_ns, f.read_bytes())
                    done = m.recover(f, "a read")
                    return self.send(200, {"result": done, "same": before == (f.stat().st_mtime_ns, f.read_bytes())})
                if path == "/lab/backups/mock-snapfiles":
                    doc = m._load_snap(m.H["dir"] / str(data.get("name") or ""))
                    return self.send(200, {"files": sorted(doc["files"]), "skipped": doc["skipped"], "kind": doc["kind"]})
                return self.error(404, "unknown path")
            if path == "/synth":
                raw = self.body()
                mock.requests.append({"path": "/synth", "body": raw.decode("utf-8", "replace")})
                req, error = parse_request(raw, mock)
                if error:
                    return self.error(400, error)
                job = mock.new_job("synth", req)
                mock.work.put(job)
                return self.send(200, {"id": job["id"]})
            if path == "/lab/writer/versions":   # HERESY 1519: keep, mark, delete, undelete, as the lab answers them
                raw = self.body()
                mock.requests.append({"path": "/lab/writer/versions", "body": raw.decode("utf-8", "replace")[:2000]})
                try:
                    data = json.loads(raw or b"{}")
                except ValueError:
                    return self.error(400, "bad JSON")
                return self.versions(lambda m: m.post(mock.writer_kit, data, q.get("scope", "")))
            if path == "/lab/writer":   # HERESY 1168: the notebook's ops (put, export, import…) as the lab answers them
                raw = self.body()
                mock.requests.append({"path": "/lab/writer", "body": raw.decode("utf-8", "replace")[:2000]})
                try:
                    data = json.loads(raw or b"{}")
                except ValueError:
                    return self.error(400, "bad JSON")
                return self.writer(lambda w: w.post(mock.writer_kit, data, q.get("scope", "")))
            if path == "/lab/trash":   # HERESY 1168: the lab's trash as the page sees it; nothing is moved here
                raw = self.body()
                mock.requests.append({"path": "/lab/trash", "body": raw.decode("utf-8", "replace")})
                try:
                    req = json.loads(raw or b"{}")
                except ValueError:
                    return self.error(400, "bad JSON")
                if req.get("op") == "move":
                    return self.send(200, {"moved": [n for n in req.get("names") or [] if mock.name_ok(n)], "locked": []})
                return self.send(200, {"restored": [], "emptied": []})
            if path == "/transcribe" and not mock.args.no_transcriber:
                return self.transcribe()
            if path == "/settings":
                return self.post_settings()
            if path == "/unload":
                mock.requests.append({"path": "/unload"})
                applied, box = mock.run_between_jobs(mock.unload_idle)
                return self.send(200, {"applied": applied, "freed_mb": round(box.get("value", 0) / mock.MB) if applied else 0})
            if path == "/job":
                with mock.jobs_lock:
                    job = mock.jobs.get(q.get("id", ""))
                if not job:
                    return self.error(404, "job not found")
                if "cancel" in q:
                    job["cancel"] = True
                    mock.log("[Server] Cancel requested for job %s" % job["id"])
                return self.send(200, {"status": job["status"], "started": bool(job.get("started")), "cancel": bool(job["cancel"])})   # HERESY 3571: as the engine answers
            if path in ("/library/update", "/library/delete") and not mock.args.no_outputs:
                return self.post_library(path, q)
            if path == "/mock/clear":
                mock.requests.clear()
                mock.seen.clear()   # HERESY 2097
                return self.send(200, {"cleared": True})
            if path == "/mock/flags":
                flags = json.loads(self.body() or b"{}")
                if isinstance(flags.get("transcriber"), bool):
                    mock.args.no_transcriber = not flags["transcriber"]
                if isinstance(flags.get("outputs"), bool):
                    mock.args.no_outputs = not flags["outputs"]
                if isinstance(flags.get("peaks"), bool):
                    mock.peaks_on = flags["peaks"]
                if isinstance(flags.get("plan_broken"), dict):   # HERESY 3108
                    mock.plan_broken = {str(k): str(v) for k, v in flags["plan_broken"].items()}
                if isinstance(flags.get("plan_scores"), dict):
                    mock.plan_scores = {str(k): str(v) for k, v in flags["plan_scores"].items()}
                if isinstance(flags.get("whisper"), bool):   # HERESY 2955
                    mock.whisper_on = flags["whisper"]
                if isinstance(flags.get("kv_fit"), str):    # HERESY 3163
                    mock.kv_fit = flags["kv_fit"]
                if isinstance(flags.get("score_warning"), str):   # HERESY 3502
                    mock.score_warning = flags["score_warning"]
                if isinstance(flags.get("vocal_moved"), int):     # HERESY 3503
                    mock.vocal_moved = flags["vocal_moved"]
                return self.send(200, {"transcriber": not mock.args.no_transcriber, "outputs": not mock.args.no_outputs})
            if path.startswith("/fakechat-"):
                return self.fake_chat_post(path)
            self.error(404, "not found")

        def transcribe(self):
            raw, q = self.body(), self.query()
            if "take" in q:                     # HERESY 1036, 3571: a take of the library by its name, its own sound whatever its format
                if not q["take"] or q["take"].startswith((".", "-")) or any(c in q["take"] for c in "/\\\0"):
                    return self.error(400, "bad take name")
                sound = mock.audio_of(q["take"])
                mock.requests.append({"path": "/transcribe", "take": q["take"], "file": sound.name})
                if not sound.is_file():
                    return self.error(404, "this take has no sound of its own (audio.wav or audio.mp3)")
                job = mock.new_job("transcribe", {"seconds": wav_seconds(sound.read_bytes()) or 0.0, "melody_only": "melody_only" in q})
                mock.work.put(job)
                return self.send(200, {"id": job["id"]})
            ctype = self.headers.get("Content-Type", "")
            if not ctype.startswith("multipart/form-data"):
                return self.error(400, "multipart audio part required")
            msg = email.parser.BytesParser(policy=email.policy.HTTP).parsebytes(
                b"Content-Type: " + ctype.encode() + b"\r\n\r\n" + raw)
            fields = {}
            for part in msg.iter_parts():
                name = part.get_param("name", header="content-disposition")
                fields[name] = (part.get_filename(), part.get_payload(decode=True) or b"")
            mock.requests.append({"path": "/transcribe", "fields": sorted(fields),
                                  "filename": fields.get("audio", (None,))[0],
                                  "bytes": len(fields.get("audio", (None, b""))[1])})
            if "audio" not in fields:
                return self.error(400, "multipart audio part required")
            seconds = wav_seconds(fields["audio"][1])
            if seconds is None:
                return self.error(400, "cannot decode audio")
            job = mock.new_job("transcribe", {"seconds": seconds, "melody_only": "melody_only" in fields})
            mock.work.put(job)
            return self.send(200, {"id": job["id"]})

        def settings_json(self, extra=None):
            out = dict(mock.settings, models=mock.models, max_seq_full=24576)
            out.update(extra or {})
            return out

        def post_settings(self):
            raw = self.body()
            mock.requests.append({"path": "/settings", "body": raw.decode("utf-8", "replace")})
            try:
                body = json.loads(raw or b"{}")
                if not isinstance(body, dict):
                    raise ValueError
            except ValueError:
                return self.error(400, "invalid JSON")
            change = {}                 # only the posted fields
            if isinstance(body.get("model"), str):
                if body["model"] not in mock.models:
                    return self.error(400, "unknown model")
                change["model"] = body["model"]
            if isinstance(body.get("keep_loaded"), bool):
                change["keep_loaded"] = body["keep_loaded"]
            if isinstance(body.get("max_seq"), int) and not isinstance(body.get("max_seq"), bool):
                n = body["max_seq"]
                if not (n == 0 or 4096 <= n <= 24576):
                    return self.error(400, "context must be 0 (whole) or between 4096 and 24576")
                change["max_seq"] = n
            if isinstance(body.get("vae_core"), int) and not isinstance(body.get("vae_core"), bool):
                n = body["vae_core"]
                if not 64 <= n <= 4096:
                    return self.error(400, "VAE tile frames must be between 64 and 4096")
                change["vae_core"] = n

            def apply():
                # merged here, on the worker, when it runs: two saves queued behind one render both land
                old = mock.settings
                nxt = dict(old, **change)
                if nxt["model"] != old["model"]:
                    mock.log("[Server] Backbone now %s (%s)" % (nxt["model"], _gguf("YuE2-3B-%s.gguf" % nxt["model"])))
                    mock.unload_idle()
                if not nxt["keep_loaded"]:
                    mock.unload_idle()
                if nxt["max_seq"] != old["max_seq"]:
                    mock.log("[Server] Context now %d rows" % (nxt["max_seq"] or 24576))
                mock.settings = nxt
                return nxt
            applied, box = mock.run_between_jobs(apply)
            now = box.get("value") or dict(mock.settings, **change)    # still queued behind a render: what it will be
            return self.send(200, dict(self.settings_json(), **now, applied=applied))

        def post_library(self, path, q):
            name = q.get("name", "")
            if not mock.name_ok(name):
                return self.error(404, "no such take")
            folder = mock.outputs / name
            with mock.library_lock:
                if path == "/library/delete":
                    shutil.rmtree(folder)
                    return self.send(200, {"deleted": name})
                try:
                    change = json.loads(self.body() or b"{}")
                except ValueError:
                    return self.error(400, "invalid JSON")
                meta = json.loads((folder / "meta.json").read_text(encoding="utf-8"))
                if isinstance(change.get("title"), str):
                    meta["title"] = change["title"]
                if isinstance(change.get("favorite"), bool):
                    meta["favorite"] = change["favorite"]
                write_atomic(folder / "meta.json", json.dumps(meta, indent=2))
            return self.send(200, mock.entry(name))

        # ------------------------------------------------ fake chat server
        def fake_chat_get(self, path):
            m = re.match(r"^/fakechat-(loaded|none|plain)(/.*)$", path)
            if not m:
                return self.error(404, "not found")
            mode, rest = m.groups()
            mock.seen.append({"path": path, "method": "GET"})   # HERESY 2097: a host asked for its models is a host asked
            if rest == "/v1/models":
                return self.send(200, {"data": [{"id": "model-a"}, {"id": "model-b"}]})
            if rest == "/api/v0/models" and mode != "plain":
                state = "loaded" if mode == "loaded" else "not-loaded"
                return self.send(200, {"data": [{"id": "model-a", "state": "not-loaded"}, {"id": "model-b", "state": state}]})
            self.error(404, "not found")

        def fake_chat_post(self, path):
            m = re.match(r"^/fakechat-(loaded|none|plain)/v1/chat/completions$", path)
            if not m:
                return self.error(404, "not found")
            body = json.loads(self.body() or b"{}")
            mock.seen.append({"path": path, "method": "POST"})   # HERESY 2097
            mock.requests.append({"path": path, "model": body.get("model"), "json_schema": "response_format" in body,
                                  "roles": [x.get("role") for x in body.get("messages", [])]})
            if "response_format" in body:
                return self.error(400, "response_format not supported")
            if (body.get("max_tokens") or 0) <= 8:
                text = "OK"
            else:
                text = json.dumps({"title": "Ridge Road",
                                   "style": "English, dark country, baritone male voice, fiddle, banjo, half-time groove, 86 BPM",
                                   "lyrics": "[Verse]\nTruck won't start till midnight\nBelt clicks on the empty seat\n"
                                             "[Chorus]\nRidin' where the ridge road goes\nCan't outrun what the passenger knows",
                                   # HERESY 1167: the Writer room reads the notes and the style as tags too
                                   "notes": "A night drive with somebody gone in the passenger seat.",
                                   "style_tags": "dark country, baritone male, fiddle, banjo, half-time, 86 BPM"})
            return self.send(200, {"choices": [{"message": {"role": "assistant", "content": text}, "finish_reason": "stop"}],
                                   "usage": {"completion_tokens": 42}})

        def fake_or(self, path):
            """HERESY 2097: a stand-in OpenRouter: its list of models, and a chat that answers only with a key in Authorization (the lab adds it);
            what it was asked is kept with whether a key came, never the key"""
            auth = self.headers.get("Authorization") or ""
            raw = self.body() if self.command == "POST" else b""
            mock.seen.append({"path": path, "method": self.command, "auth": auth.startswith("Bearer ") and len(auth) > 7})
            if path == "/fakeor/api/v1/models":
                return self.send(200, {"data": [
                    {"id": "deepseek/deepseek-v4-pro", "name": "DeepSeek: V4 Pro", "pricing": {"prompt": "0.0000004", "completion": "0.0000016"}, "context_length": 1000000},
                    {"id": "test/cheap", "name": "Test: Cheap", "pricing": {"prompt": "0.0000004", "completion": "0.0000016"}, "context_length": 163840}]})
            if path == "/fakeor/api/v1/chat/completions" and self.command == "POST":
                if not auth.startswith("Bearer ") or len(auth) <= 7:
                    return self.send(401, {"error": {"message": "No auth credentials found", "code": 401}})
                body = json.loads(raw or b"{}")
                mock.requests.append({"path": path, "model": body.get("model"), "stream": body.get("stream")})
                text = "OK" if (body.get("max_tokens") or 0) <= 16 else json.dumps({"title": "Open Road", "style": "English, folk, warm male voice, guitar, 92 BPM",
                                                                                   "lyrics": "[Verse]\nWheels on the gravel\n[Chorus]\nOpen road", "notes": "n"})
                return self.send(200, {"choices": [{"message": {"role": "assistant", "content": text}, "finish_reason": "stop"}], "usage": {"completion_tokens": 3}})
            return self.error(404, "not found")

    return Handler


def main():
    parser = argparse.ArgumentParser(description="Stand-in for yue-server's API (no engine, no GPU).")
    parser.add_argument("--port", type=int, default=41869, help="0 picks any free port (default 41869)")
    parser.add_argument("--outputs", help="library folder, under tmp/ (default tmp/mock-outputs)")
    parser.add_argument("--reset", action="store_true", help="empty the library folder first")
    parser.add_argument("--demo", type=int, default=3, help="takes to create when the library is empty (default 3)")
    parser.add_argument("--speed", type=float, default=1.0, help="run faster (2 = half the time)")
    parser.add_argument("--seconds", type=float, default=5.0, help="length of each mock take (default 5)")
    parser.add_argument("--max-batch", type=int, default=4)
    parser.add_argument("--vaes", default="standard,legacy,blend")
    parser.add_argument("--no-transcriber", action="store_true")
    parser.add_argument("--no-outputs", action="store_true", help="no library, like a server started without --outputs")
    parser.add_argument("--no-sliders", action="store_true")
    parser.add_argument("--no-gpu", action="store_true", help="/hardware lists no GPU, like a CPU-only run")
    parser.add_argument("--quiet", action="store_true", help="do not echo the log lines")
    parser.add_argument("--guide", action="store_true", help="serve /lab/guide/ from the tree's docs/ (HERESY 3488); without it the lab's guide is not there, as the checks before it knew the mock")
    parser.add_argument("--props", help="a /props saved from a real server (curl .../props > tmp/x.json): its LoRAs, "
                                        "sliders, sources and version stand in for the made-up ones (for screenshots)")
    parser.add_argument("--gpu-name", default="Mock GPU (32 GB)", help="the GPU name /hardware reports")
    args = parser.parse_args()

    mock = Mock(args)
    if args.props:
        global LORAS, SOURCES
        real = json.loads(Path(args.props).read_text(encoding="utf-8"))
        LORAS, SOURCES = real.get("loras", LORAS), real.get("sources", SOURCES)
        if not args.no_sliders and real.get("sliders"):
            mock.sliders = [(x["id"], x["label"], x.get("description", "")) for x in real["sliders"]]
        mock.version = real.get("version", mock.version)
    outputs = mock.outputs
    if TMP.resolve() not in outputs.parents:
        sys.exit(R + "refusing: --outputs must be a folder under " + str(TMP) + X)
    if args.reset and outputs.exists():
        shutil.rmtree(outputs)
    outputs.mkdir(parents=True, exist_ok=True)
    started = time.time()
    if not args.no_outputs and args.demo and not mock.library():
        mock.demo(args.demo)

    server = LoopbackServer(("127.0.0.1", args.port), make_handler(mock))
    server.daemon_threads = True
    port = server.server_address[1]
    mock.log("[Server] yue-server mock")
    mock.log("[Server] Listening on http://127.0.0.1:%d" % port)
    print("%smock yue-server%s  %shttp://127.0.0.1:%d%s" % (B, X, G, port, X), flush=True)
    print("  library     %s%s%s  %d takes%s" % (C, shown(outputs), X, len(mock.library()),
                                                "  (off: --no-outputs)" if args.no_outputs else ""), flush=True)
    print("  page        %s%s%s  %s" % (C, shown(PAGE), X, "ok" if PAGE.is_file() else Y + "missing: run ./build.sh" + X), flush=True)
    print("  runs        %.1f s each at speed %.1f, %s s takes, max batch %d, VAEs %s%s" %
          (3.4 / args.speed, args.speed, args.seconds, args.max_batch, args.vaes,
           "" if not args.no_transcriber else ", no transcriber"), flush=True)
    print("  %sready in %.1f s; Ctrl-C to stop%s" % (D, time.time() - started, X), flush=True)
    try:
        server.serve_forever(poll_interval=0.25)
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        print("%sstopped%s after %.0f s, %d requests recorded" % (D, X, time.time() - started, len(mock.requests)), flush=True)


if __name__ == "__main__":
    main()
