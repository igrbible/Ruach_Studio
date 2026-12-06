"""HERESY 3252 (3232's last part, G7-4): an agent's generate_song (extras/ruach-mcp.py) says the engine's refusal in the engine's own words. The whole way
over HTTP: the MCP tool → a stand-in Studio that answers /api/… with lab/api.py's handle() as lab.py does (an OSError a 502, «the engine did not answer»)
→ a stand-in engine that refuses /synth as yue-server.cpp does (400 and its sentence). An unknown decoder: 400 and «unknown decoder (see /props vaes)»;
a solver it does not know: 400 and its sentence; an engine that is not there: 502. The MCP SDK is not needed: a stand-in of its decorator.
    .venv/bin/python lab/test_mcp_engine_refusal_3252.py"""
import http.server
import importlib.util
import json
import socket
import sys
import threading
import types
import urllib.parse
from pathlib import Path

HERE = Path(__file__).resolve().parent
KIT = HERE.parent
sys.path.insert(0, str(HERE))
import api  # noqa: E402

bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:400] + ")"))
    if not ok:
        bad.append(what)


def serve(handler):
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"


# the engine's own sentences (yue-server.cpp: /synth's checks before any job)
SOLVER = "solver must be multistep (the default), heun, euler (a draft) or midpoint (the original YuE2's)"
synths = []


class Engine(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_POST(self):
        req = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
        synths.append(req)
        said = ("unknown decoder (see /props vaes)" if req.get("vae") not in (None, "standard") else
                SOLVER if req.get("solver") not in (None, "midpoint", "euler", "heun", "multistep") else None)
        body, code = (json.dumps({"error": said}), 400) if said else (json.dumps({"id": 7}), 200)
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body.encode())


ctx = {"collection": None, "config_dir": lambda: HERE, "outputs": HERE}


class Studio(http.server.BaseHTTPRequestHandler):
    """/api/… as lab.py's api() answers it: api.handle(), an OSError (the engine not there) a 502"""
    def log_message(self, *a):
        pass

    def answer(self, method):
        url = urllib.parse.urlsplit(self.path)
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0)) or None
        try:
            code, out = api.handle(method, url.path, dict(urllib.parse.parse_qsl(url.query)), body, self.headers, ctx)
        except OSError as e:
            code, out = 502, {"error": f"the engine did not answer: {e}"}
        data = json.dumps(out).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        self.answer("POST")

    def do_GET(self):
        self.answer("GET")


eng, api.ENGINE = serve(Engine)
studio, studio_url = serve(Studio)

# the MCP SDK's decorator, stood in for (the Studio's .venv does not carry the SDK; the agent's own Python does)
fastmcp = types.ModuleType("mcp.server.fastmcp")


class FastMCP:
    def __init__(self, name):
        self.name = name

    def tool(self):
        return lambda fn: fn

    def run(self):
        pass


fastmcp.FastMCP = FastMCP
sys.modules.update({"mcp": types.ModuleType("mcp"), "mcp.server": types.ModuleType("mcp.server"), "mcp.server.fastmcp": fastmcp})
import os  # noqa: E402
os.environ["RUACH_URL"] = studio_url
os.environ.pop("RUACH_API_TOKEN", None)
spec = importlib.util.spec_from_file_location("ruach_mcp_refusal", KIT / "extras" / "ruach-mcp.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
check("ruach-mcp.py loaded against the stand-in Studio", m.URL == studio_url, m.URL)

out = m.generate_song("flamenco", "[Verse]\nla", vae="nope")
check("generate_song with a decoder the engine does not have: status 400 and the engine's words «unknown decoder (see /props vaes)»",
      out.get("status") == 400 and out.get("error") == "the engine refused: unknown decoder (see /props vaes)", out)
check("  the engine was asked once, with the decoder as given; no job polled", len(synths) == 1 and synths[0].get("vae") == "nope" and "job" not in out,
      synths)
out = m.generate_song("flamenco", "[Verse]\nla", solver="bogus")
check("generate_song with a solver it does not know: status 400 and the engine's own sentence", out.get("status") == 400 and
      out.get("error") == "the engine refused: " + SOLVER, out)
out = m.generate_song("flamenco", "[Verse]\nla", vae="standard", wait=False)
check("a song it takes: its job, as before", out.get("job") == 7 and "error" not in out, out)
eng.shutdown()
eng.server_close()
with socket.socket() as s:                           # a port nothing listens on: the engine not there
    s.bind(("127.0.0.1", 0))
    api.ENGINE = f"http://127.0.0.1:{s.getsockname()[1]}"
out = m.generate_song("flamenco", "[Verse]\nla", vae="nope")
check("an engine that does not answer stays a 502 («the engine did not answer»)", out.get("status") == 502 and
      str(out.get("error", "")).startswith("the engine did not answer"), out)
studio.shutdown()
print("FAILED: " + ", ".join(bad) if bad else "all passed")
sys.exit(1 if bad else 0)
