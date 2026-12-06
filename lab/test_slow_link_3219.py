"""HERESY 3219, 3220, 3223 (Viktor 02.12.2026, from his laptop over the VPN on a mobile line: «по клику на другой трек не запускает его и приходится
перегружать страницу»): what a slow line pays for. /spectrum answers with its validator (a 304 when the page has it) and, asked &z=1, as the same
block gzipped (application/gzip, made once beside it); /listen's Opus with its validator (a take played again is a 304, a Range still its piece);
the https door turns TCP keepalive on for each visitor (a laptop gone without a word let go in minutes, not held for days).
    .venv/bin/python lab/test_slow_link_3219.py   (a lab of its own on a free port, its library in a temporary folder; a door against a stand-in)"""
import asyncio
import gzip
import importlib.util
import json
import shutil
import socket
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

import numpy as np
import soundfile as sf

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
fails = 0


def check(what, ok, said=""):
    global fails
    fails += not ok
    print(("PASS " if ok else "FAIL ") + what + ("" if ok else f"  ({str(said)[:400]})"))


tmp = Path(tempfile.mkdtemp(prefix="t3219-"))
spec = importlib.util.spec_from_file_location("lab_under_test", HERE / "lab.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)
lab.OUTPUTS = tmp / "outputs"
lab.CACHE = tmp / "cache"
name = "20261203-050000-01-slow-link"
d = lab.OUTPUTS / name
d.mkdir(parents=True)
(d / "request.json").write_text(json.dumps({"title": "Slow link"}), encoding="utf-8")
sr = 48000
t = np.arange(sr * 8) / sr
x = 0.2 * np.sin(2 * np.pi * 330 * t) + 0.02 * np.random.default_rng(3).standard_normal(t.size)
sf.write(str(d / "audio.wav"), np.stack([x, x], 1), sr)
srv = ThreadingHTTPServer(("127.0.0.1", 0), lab.Handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
P = srv.server_address[1]


def get(path, headers=None):
    req = urllib.request.Request(f"http://127.0.0.1:{P}{path}", headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.status, r.headers, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.headers, e.read()


def ready(path):
    for _ in range(240):
        code, h, body = get(path)
        if code != 202:
            return code, h, body
        time.sleep(0.5)
    return 202, {}, b""


try:
    # ---- 3219: the spectrum with its validator, and gzipped on asking
    code, h, raw = ready(f"/spectrum?name={name}")
    tag = h.get("ETag") or ""
    check("/spectrum: the block (HSP1) with its validator (ETag, Last-Modified) and asked again each time (no-cache)",
          code == 200 and raw[:4] == b"HSP1" and tag.startswith('W/"') and bool(h.get("Last-Modified")) and h.get("Cache-Control") == "no-cache",
          (code, dict(h.items()) if h else h))
    code2, h2, body2 = get(f"/spectrum?name={name}", {"If-None-Match": tag})
    check("/spectrum asked with its validator: 304 and no body", code2 == 304 and body2 == b"" and h2.get("ETag") == tag, (code2, len(body2)))
    code3, h3, gz = get(f"/spectrum?name={name}&z=1")
    check("/spectrum&z=1: the same block gzipped, as application/gzip, smaller, with its own validator",
          code3 == 200 and h3.get("Content-Type") == "application/gzip" and gzip.decompress(gz) == raw and len(gz) < len(raw) and
          bool(h3.get("ETag")) and h3.get("ETag") != tag, (code3, h3.get("Content-Type"), len(gz), len(raw)))
    code4, _, _ = get(f"/spectrum?name={name}&z=1", {"If-None-Match": h3.get("ETag") or ""})
    gzf = lab.CACHE / f"{name}.spec.gz"
    check("/spectrum&z=1 asked with its validator: 304; the gzip kept beside the block, no part left",
          code4 == 304 and gzf.is_file() and not list(lab.CACHE.glob("*.part")), (code4, sorted(p.name for p in lab.CACHE.iterdir())))
    m0 = gzf.stat().st_mtime_ns
    get(f"/spectrum?name={name}&z=1")
    check("the gzip is made once, not at each ask", gzf.stat().st_mtime_ns == m0)
    time.sleep(0.05)
    sf.write(str(d / "audio.wav"), np.stack([x * 0.5, x * 0.5], 1), sr)   # the take's sound made anew
    code5, h5, raw5 = ready(f"/spectrum?name={name}")
    code6, h6, gz6 = get(f"/spectrum?name={name}&z=1", {"If-None-Match": h3.get("ETag") or ""})
    check("a take's sound made anew: a new block, a new validator, the old one's ask answered with the new gzip (200, not 304)",
          code5 == 200 and raw5 != raw and h5.get("ETag") != tag and code6 == 200 and gzip.decompress(gz6) == raw5, (code5, code6))
    code7, h7, _ = get(f"/spectrum?name={name}", {"If-None-Match": tag})
    check("the old block's validator after the take changed: the new block whole (200)", code7 == 200, code7)

    # ---- 3220: /listen's Opus with its validator
    code, h, opus = get(f"/listen?codec=opus&name={name}")
    ltag = h.get("ETag") or ""
    check("/listen?codec=opus: the Opus whole, asked again each time (no-cache), with its validator",
          code == 200 and opus[:4] == b"OggS" and h.get("Cache-Control") == "no-cache" and ltag.startswith('W/"') and bool(h.get("Last-Modified")),
          (code, dict(h.items())))
    code2, h2, b2 = get(f"/listen?codec=opus&name={name}", {"If-None-Match": ltag})
    check("a take played again: 304 of no body", code2 == 304 and b2 == b"", (code2, len(b2)))
    code3, h3, b3 = get(f"/listen?codec=opus&name={name}", {"Range": "bytes=100-199"})
    check("a Range is still its piece (206, its 100 bytes, its Content-Range), with the validator",
          code3 == 206 and b3 == opus[100:200] and h3.get("Content-Range") == f"bytes 100-199/{len(opus)}" and h3.get("ETag") == ltag, (code3, len(b3)))
    code4, _, _ = get(f"/listen?codec=opus&name={name}&lift=1.5")
    check("the lifted stream (2837) is made on the fly as before, never a 304 of a file", code4 in (200, 206), code4)
finally:
    srv.shutdown()
    shutil.rmtree(tmp, ignore_errors=True)

# ---- 3223: the door's keepalive on each visitor
import tls_door  # noqa: E402


async def door():
    class Engine(asyncio.Protocol):
        pass
    seen = []
    real = tls_door.keep_alive

    def spy(w):
        ok = real(w)
        s = w.get_extra_info("socket")
        seen.append((ok, s.getsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE),
                     *(s.getsockopt(socket.IPPROTO_TCP, getattr(socket, n)) for n in ("TCP_KEEPIDLE", "TCP_KEEPINTVL", "TCP_KEEPCNT"))))
        return ok
    tls_door.keep_alive = spy
    tls_door.TO_HOST, tls_door.TO_PORT = "127.0.0.1", 9          # nothing behind: the visit ends in the door's own 502
    server = await asyncio.start_server(tls_door.visit, "127.0.0.1", 0)
    port = server.sockets[0].getsockname()[1]
    r, w = await asyncio.open_connection("127.0.0.1", port)
    w.write(b"GET / HTTP/1.1\r\nHost: x\r\n\r\n")
    await w.drain()
    try:
        await asyncio.wait_for(r.read(4096), 10)
    except asyncio.TimeoutError:
        pass
    w.close()
    server.close()
    tls_door.keep_alive = real
    return seen


if sys.platform.startswith("linux"):
    seen = asyncio.run(door())
    check("the door: each visitor's socket with TCP keepalive, asked after 120 s idle, every 30 s, let go after 4 unanswered (%s)" % (seen[:1],),
          seen[:1] == [(True, 1, 120, 30, 4)] and tls_door.KEEPALIVE == (120, 30, 4), seen)
else:
    print("skip the door's keepalive (Linux's TCP_KEEPIDLE read back here)")
print("FAILED %d" % fails if fails else "all passed")
sys.exit(1 if fails else 0)
