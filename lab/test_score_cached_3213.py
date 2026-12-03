"""HERESY 3213 (the 2.1.0 Windows soak, round 7: opening a Direct take asked GET /score, and a take with no score written from its sound was answered 404, a red
line in the browser's console every time): asked with cached=1 (the page's way since 3213), none is 204 with its reason in X-Ruach-Not-Yet, never 404; without
it, 404 as before (the Librarian's sheet of an older page reads that); a score kept is 200 with its abc either way. Through the lab's own Handler on a port of
its own (the lab imported, its library a temporary folder, nothing reaches the Studio, no card is touched).
    python3 lab/test_score_cached_3213.py"""
import importlib.util
import json
import sys
import tempfile
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
spec = importlib.util.spec_from_file_location("lab_under_test", HERE / "lab.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)

bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:400] + ")"))
    if not ok:
        bad.append(what)


tmp = Path(tempfile.mkdtemp(prefix="ruach-t3213-"))
lab.OUTPUTS = tmp / "outputs"
lab.CACHE = tmp / "cache"
NONE, KEPT = "20261203-120000-01-t3213-none", "20261203-120000-02-t3213-kept"
for t in (NONE, KEPT):
    (lab.OUTPUTS / t).mkdir(parents=True)
    (lab.OUTPUTS / t / "request.json").write_text(json.dumps({"title": t, "mode": "off"}), encoding="utf-8")
(lab.OUTPUTS / KEPT / "score-from-sound.abc").write_text("X:1\nM:4/4\nL:1/8\nK:C\nCDEF GABc|\n", encoding="utf-8")
(lab.OUTPUTS / KEPT / "score-from-sound.json").write_text(json.dumps({"by": "SheetSage2", "made": "03.12.2026"}), encoding="utf-8")

srv = ThreadingHTTPServer(("127.0.0.1", 0), lab.Handler)
port = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()


def ask(path):
    req = urllib.request.Request(f"http://127.0.0.1:{port}" + path, headers={"Host": f"127.0.0.1:{port}"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, r.read(), dict(r.headers)
    except urllib.error.HTTPError as e:
        return e.code, e.read(), dict(e.headers)


s, b, h = ask("/score?cached=1&name=" + NONE)
check("none, asked with cached=1: 204, no body, its reason in X-Ruach-Not-Yet", s == 204 and b == b"" and "score" in h.get("X-Ruach-Not-Yet", ""), (s, b, h))
s, b, h = ask("/score?name=" + NONE)
check("none, asked without it: 404 as before, its words", s == 404 and json.loads(b or b"{}").get("error") == "no score from the sound yet", (s, b))
for q in ("/score?cached=1&name=", "/score?name="):
    s, b, h = ask(q + KEPT)
    d = json.loads(b or b"{}") if s == 200 else {}
    check(f"kept, {q.split('?')[1].rstrip('=')}: 200 with its abc and who wrote it", s == 200 and d.get("abc", "").startswith("X:1") and d.get("by") == "SheetSage2", (s, b[:200]))
srv.shutdown()
print(f"\ntest_score_cached_3213  {4 - len(bad)} passed, {len(bad)} failed")
sys.exit(1 if bad else 0)
