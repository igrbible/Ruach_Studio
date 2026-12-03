"""HERESY 3183, the smaller findings of the 2.1.0 Windows soak, round 1 (zip d377ce7, 02.12.2026), each through the lab's own code:
  · after an update Engine → Updates showed 2.1.0-rc2's check of 25.11 as this version's: a check keeps the version that made it, and one made by
    another version (or before this rule) is answered as none («not looked yet»), so the page's schedule looks again; a new check shows at once
  · an asker leaving a slow GET wrote two ConnectionAbortedError [WinError 10053] tracebacks into lab.log: through the lab's own Handler on a port of
    its own, an asker that resets mid-answer (Linux's own reset), one whose writes fail as Windows' 10053 does, and a kept-alive connection reset
    before its request each leave one quiet access line (or none) and no traceback; a reset of the lab's own outgoing call is still a 500 said
  · lab-sweep failed /pianoteq/catalog where its first build takes 172 s: the sweep gives that route its time (SLOW), every other its 60 s
    .venv/bin/python lab/test_soak_round1_3183.py"""
import importlib.util
import io
import json
import socket
import struct
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import access_log  # noqa: E402
import updates  # noqa: E402

bad, good = [], []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:600] + ")"))
    (good if ok else bad).append(what)


# ── Engine → Updates after an update
RELEASES = [{"tag_name": "v2.1.0-rc2", "prerelease": True, "name": "2.1.0-rc2", "body": "", "html_url": "u2", "published_at": "2026-11-24"},
            {"tag_name": "v2.1.0-rc3", "prerelease": True, "name": "2.1.0-rc3", "body": "", "html_url": "u3", "published_at": "2026-11-26"}]


class Answer(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


offline = {"on": False}


def fake_urlopen(req, timeout=None):
    if offline["on"]:
        raise OSError("no network here")
    return Answer(json.dumps(RELEASES).encode())


real_urllib = updates.urllib                   # updates' own name for urllib, faked for it alone (the module itself stays the world's)
updates.urllib = type("U", (), {"request": type("R", (), {"urlopen": staticmethod(fake_urlopen), "Request": urllib.request.Request})})
with tempfile.TemporaryDirectory() as t:
    k, cfg = Path(t), Path(t) / "user"
    cfg.mkdir()
    (k / "VERSION").write_text("2.1.0-rc2\n", encoding="utf-8")
    st = updates.check(k, cfg)
    saved = json.loads((cfg / "updates.json").read_text(encoding="utf-8"))
    check("a check keeps the version that made it", saved.get("asked_by") == "2.1.0-rc2" and st["checked"] > 0 and st["latest"]["version"] == "2.1.0-rc3"
          and st["newer"], (saved, st))
    (k / "VERSION").write_text("2.1.0\n", encoding="utf-8")       # the update
    st = updates.status(k, cfg)
    check("after an update: the old version's check is not this one's (checked 0, no latest, not newer, no error)",
          st["current"] == "2.1.0" and st["checked"] == 0 and st["latest"] is None and not st["newer"] and st["error"] == "", st)
    RELEASES.append({"tag_name": "v2.1.0", "prerelease": False, "name": "2.1.0", "body": "", "html_url": "u4", "published_at": "2026-12-03"})
    st = updates.check(k, cfg, rc=False)
    check("a check by this version shows at once", st["checked"] > 0 and st["latest"]["version"] == "2.1.0" and not st["newer"], st)
    old = dict(json.loads((cfg / "updates.json").read_text(encoding="utf-8")))
    old.pop("asked_by")
    (cfg / "updates.json").write_text(json.dumps(old), encoding="utf-8")
    check("a check written before this rule (no asked_by, as 2.1.0-rc3 wrote it) counts as another version's", updates.status(k, cfg)["checked"] == 0)
    offline["on"] = True
    st = updates.check(k, cfg)
    check("a failed check is this version's too: its error shown", st["checked"] > 0 and st["error"] == "no network here", st)
    (k / "VERSION").write_text("2.1.1\n", encoding="utf-8")
    check("and hidden after the next update", updates.status(k, cfg)["error"] == "" and updates.status(k, cfg)["checked"] == 0)
    offline["on"] = False
updates.urllib = real_urllib
page = (ROOT / "build" / "tools" / "console" / "heresy-updates.js").read_text(encoding="utf-8")
check("the page says «not looked yet» for no check and its schedule looks then (due() on !st.checked), as this relies on",
      '!st.checked ? "not looked yet"' in page and "(!st.checked || Date.now() / 1000 - st.checked >= every / 1000)" in page)

# ── access_log.Counted keeps a write the asker never took
for err in (BrokenPipeError(32, "Broken pipe"), ConnectionResetError(104, "Connection reset by peer"),
            ConnectionAbortedError(10053, "An established connection was aborted by the software in your host machine")):
    class Raw:
        def write(self, b, e=err):
            raise e
    c = access_log.Counted(Raw())
    try:
        c.write(b"x")
        raised = None
    except ConnectionError as e:
        raised = e
    check(f"Counted: a {type(err).__name__} kept and raised, nothing counted", raised is err and c.gone is err and c.n == 0)

# ── the lab's own Handler: an asker that leaves is one quiet line
spec = importlib.util.spec_from_file_location("lab_under_test_soak", HERE / "lab.py")
lab = importlib.util.module_from_spec(spec)


class Tee(io.StringIO):
    def write(self, s):
        sys.__stderr__.write(s)
        return super().write(s)


log = Tee()
sys.stderr = log
spec.loader.exec_module(lab)
tmp = Path(tempfile.mkdtemp(prefix="ruach-soak-r1-"))
lab.OUTPUTS, lab.CACHE = tmp / "outputs", tmp / "cache"
lab.OUTPUTS.mkdir()
real_status = lab.updates.status
slow = {"s": 0.6, "raise": None}


def slow_status(*a, **kw):
    time.sleep(slow["s"])
    if slow["raise"]:
        raise slow["raise"]
    return {"current": "2.1.0", "checked": 0}


lab.updates.status = slow_status


class Aborting:
    """Windows' socket after the browser went: every write ends [WinError 10053]"""
    closed = False

    def write(self, b):
        raise ConnectionAbortedError(10053, "An established connection was aborted by the software in your host machine")

    def flush(self):
        pass

    def close(self):
        pass


class WinHandler(lab.Handler):
    def setup(self):
        super().setup()
        self.wfile.raw = Aborting()


servers = []
for h in (lab.Handler, WinHandler):
    srv = ThreadingHTTPServer(("127.0.0.1", 0), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    servers.append(srv)
PORT, WINPORT = servers[0].server_address[1], servers[1].server_address[1]


def reset_after(port, data, wait=0.05):
    """an asker that sends data and resets the connection (SO_LINGER 0) before the answer"""
    s = socket.create_connection(("127.0.0.1", port))
    s.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0))
    if data:
        s.sendall(data)
    time.sleep(wait)
    s.close()


def since(n):
    return log.getvalue()[n:]


n = len(log.getvalue())
reset_after(PORT, f"GET /update HTTP/1.1\r\nHost: 127.0.0.1:{PORT}\r\n\r\n".encode())
time.sleep(slow["s"] + 0.8)
out = since(n)
lines = [ln for ln in out.splitlines() if "/update" in ln]
check("an asker that resets mid-answer: no traceback", "Traceback" not in out and "Exception occurred" not in out, out[-900:])
check("  one access line, its code the answer's own (200), saying the asker left", len(lines) == 1 and '"GET /update HTTP/1.1" 200' in lines[0] and
      "the asker left before its answer was out (" in lines[0] and ("ConnectionResetError" in lines[0] or "BrokenPipeError" in lines[0]), lines)

n = len(log.getvalue())
try:
    urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{WINPORT}/update", headers={"Host": f"127.0.0.1:{WINPORT}"}), timeout=10).read()
    asked = "answered"
except Exception as e:  # noqa: BLE001 - the lab wrote nothing: the asker sees the connection close
    asked = type(e).__name__
time.sleep(0.3)
out = since(n)
lines = [ln for ln in out.splitlines() if "/update" in ln]
check("writes failing as Windows' [WinError 10053]: no traceback, one line naming ConnectionAbortedError, its code 200",
      "Traceback" not in out and len(lines) == 1 and '" 200 ' in lines[0] and lines[0].endswith("(ConnectionAbortedError)"), (asked, out[-900:]))

n = len(log.getvalue())
reset_after(PORT, b"", wait=0.2)
time.sleep(0.5)
out = since(n)
check("a kept-alive connection reset before its request: nothing at all in the log", out.strip() == "", out)

n = len(log.getvalue())
slow["s"] = 0.0
slow["raise"] = ConnectionResetError(104, "Connection reset by peer")
try:
    with urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{PORT}/update", headers={"Host": f"127.0.0.1:{PORT}"}), timeout=10) as r:
        code, body = r.status, r.read()
except urllib.error.HTTPError as e:
    code, body = e.code, e.read()
slow["raise"] = None
time.sleep(0.2)
out = since(n)
lines = [ln for ln in out.splitlines() if "/update" in ln]
check("a reset of the lab's own outgoing call is still the lab's 500, said to the asker, not taken for the asker leaving",
      code == 500 and b"reset" in body.lower() and len(lines) == 1 and '" 500 ' in lines[0] and "asker left" not in lines[0], (code, body, lines))
for srv in servers:
    srv.shutdown()
lab.updates.status = real_status
sys.stderr = sys.__stderr__

# ── the sweep gives /pianoteq/catalog its time
TOOL = next(p for p in (ROOT / "tools" / "lab-sweep.py", ROOT / "heresy" / "root" / "tools" / "lab-sweep.py") if p.is_file())
spec = importlib.util.spec_from_file_location("lab_sweep_soak", TOOL)
sw = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sw)
sw.ROOT = ROOT
asked = {}


def fake_ask(base, route, timeout=60):
    asked[route] = timeout
    return 200, b'{"ok": true}'


sw.ask = fake_ask
rc = sw.main(["http://127.0.0.1:1"])
check("the sweep asks /pianoteq/catalog with its own time (at least the 172 s the soak measured), every other route with 60 s",
      rc == 0 and "/pianoteq/catalog" in sw.routes() and sw.SLOW.get("/pianoteq/catalog", 0) >= 300 and asked.get("/pianoteq/catalog") == sw.SLOW["/pianoteq/catalog"]
      and all(v == 60 for r, v in asked.items() if r not in ("/health", "/pianoteq/catalog")), {r: v for r, v in asked.items() if v != 60})
MASTER = ROOT / "heresy" / "root" / "tools" / "lab-sweep.py"   # the 2.1.0 cut: a release has no heresy/root, its tools/ is the copy itself
if MASTER.is_file():
    check("the live tools/lab-sweep.py is the master copy (heresy/root/tools)", MASTER.read_bytes() == TOOL.read_bytes())
else:
    print("  (a release: no heresy/root here, the master copy is not compared)")

print(f"{len(good)} passed, {len(bad)} failed")
sys.exit(1 if bad else 0)
