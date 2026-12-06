"""HERESY 3232: when the engine answers a song or a job with a refusal (a decoder it does not have, steps past 160, a job it does not know),
the API says the engine's own words with its status, not «the engine did not answer» (a 502); an engine that failed is still a 502, and
one that is not there still reaches lab.py as an OSError. A stand-in engine over HTTP for the 400 with its reason; no engine, no card.
python3 lab/test_api_engine_refusal.py"""
import http.server
import io
import json
import sys
import threading
import urllib.error
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import api  # noqa: E402

engine_as_shipped = api._engine

bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:300] + ")"))
    if not ok:
        bad.append(what)


def refusing(code, body):
    def engine(path, body_=None, timeout=60):
        raise urllib.error.HTTPError("http://127.0.0.1:7777" + path, code, "refused", {}, io.BytesIO(body))
    return engine


ctx = {"collection": None, "config_dir": lambda: HERE, "outputs": HERE}


def song(**more):
    return api.handle("POST", "/api/v1/songs", {}, json.dumps(dict({"style": "flamenco", "lyrics": "[Verse]\nla"}, **more)).encode(), {}, ctx)


api._engine = refusing(400, b'{"error": "unknown decoder (see /props vaes)"}')
code, out = song(vae="nope")
check("an unknown decoder: 400 with the engine's words", code == 400 and out.get("error") == "the engine refused: unknown decoder (see /props vaes)", (code, out))
api._engine = refusing(400, b'{"error": "steps must be between 1 and 160"}')
code, out = song(steps=999)
check("steps past 160: 400 with the engine's words", code == 400 and "steps must be between 1 and 160" in out.get("error", ""), (code, out))
api._engine = refusing(404, b'{"error": "no such job"}')
code, out = api.handle("GET", "/api/v1/jobs/abc", {}, b"", {}, ctx)
check("a job the engine does not know: 404 with its words", code == 404 and "no such job" in out.get("error", ""), (code, out))
api._engine = refusing(400, b"not json")
code, out = song()
check("a refusal without words: 400 and its status said", code == 400 and out.get("error") == "the engine refused: HTTP 400", (code, out))
api._engine = refusing(500, b'{"error": "out of memory"}')
code, out = song()
check("an engine that failed: still 502, its words", code == 502 and out.get("error") == "the engine failed: out of memory", (code, out))


# a stand-in engine over HTTP, as the real one answers: 400 and its reason as JSON, through api._engine's own urllib
class StandIn(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        self.rfile.read(int(self.headers.get("Content-Length") or 0))
        said = json.dumps({"error": "unknown solver (multistep, heun, euler, midpoint)"}).encode()
        self.send_response(400)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(said)))
        self.end_headers()
        self.wfile.write(said)

    def log_message(self, *a):
        pass


srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), StandIn)
threading.Thread(target=srv.serve_forever, daemon=True).start()
api._engine, api.ENGINE = engine_as_shipped, f"http://127.0.0.1:{srv.server_address[1]}"
code, out = song(solver="bogus")
check("a stand-in engine over HTTP answers 400 with its reason: the API says 400 and the reason", code == 400 and out.get("error") == "the engine refused: unknown solver (multistep, heun, euler, midpoint)", (code, out))
srv.shutdown()

def gone(path, body=None, timeout=60):
    raise urllib.error.URLError("connection refused")


api._engine = gone
what = "an engine that is not there still reaches lab.py as an OSError (its 502, «did not answer»)"
try:
    song()
    check(what, False, "no exception")
except urllib.error.HTTPError as e:
    check(what, False, e)
except OSError:
    check(what, True)
print("all good" if not bad else f"{len(bad)} failed")
sys.exit(1 if bad else 0)
