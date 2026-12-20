"""HERESY 3464 (the audit, 17.12.2026): the update's script, run for real in a scratch repository: a build that fails puts the tree back
where it was (and builds it again), says «failed», and exits non-zero; a build that passes leaves the tree on the tag."""
import os, subprocess, sys, tempfile, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import updates

bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:400] + ")"))
    if not ok:
        bad.append(what)


def script_for(root, tag):
    caught = {}
    real_run, real_status = updates.subprocess.run, updates.status
    updates.status = lambda r, c: {"can_run": True, "why": "", "running": False, "latest": {"tag": tag}}
    updates.subprocess.run = lambda args, **kw: caught.setdefault("args", args)
    try:
        updates.run(root, root / "tmp", tag, busy=False)
    finally:
        updates.subprocess.run, updates.status = real_run, real_status
    return caught["args"][-1]


def git(root, *a):
    return subprocess.run(["git", "-C", str(root)] + list(a), capture_output=True, text=True, check=True).stdout.strip()


with tempfile.TemporaryDirectory() as d:
    origin, root = Path(d) / "origin", Path(d) / "root"
    origin.mkdir()
    env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")
    os.environ.update(env)
    git(origin, "init", "-q")
    (origin / "build.sh").write_text("#!/bin/bash\necho built $(cat VERSION) >> built.log\n")
    os.chmod(origin / "build.sh", 0o755)
    (origin / "VERSION").write_text("2.2.0\n")
    git(origin, "add", "-A"); git(origin, "commit", "-qm", "a"); git(origin, "tag", "2.2.0")
    (origin / "build.sh").write_text("#!/bin/bash\necho broken; exit 3\n")
    (origin / "VERSION").write_text("2.2.1\n")
    git(origin, "commit", "-qam", "b"); git(origin, "tag", "2.2.1")
    (origin / "build.sh").write_text("#!/bin/bash\necho built $(cat VERSION) >> built.log\n")
    (origin / "VERSION").write_text("2.2.2\n")
    git(origin, "commit", "-qam", "c"); git(origin, "tag", "2.2.2")
    subprocess.run(["git", "clone", "-q", str(origin), str(root)], check=True)
    git(root, "checkout", "-q", "2.2.0")
    (root / ".git" / "info" / "exclude").write_text("built.log\ntmp/\n")
    before = git(root, "rev-parse", "HEAD")
    # a systemctl of its own first in PATH: the script must never restart this machine's real units (the first run of this test did)
    fake = Path(d) / "bin"
    fake.mkdir()
    (fake / "systemctl").write_text("#!/bin/bash\necho \"systemctl $*\" >> " + str(Path(d) / "systemctl.log") + "\nexit 0\n")
    os.chmod(fake / "systemctl", 0o755)
    os.environ["PATH"] = str(fake) + os.pathsep + os.environ["PATH"]
    s = script_for(root, "2.2.1")
    r = subprocess.run(["/bin/bash", "-c", s], capture_output=True, text=True)
    log = (root / "tmp" / "update.log").read_text()
    check("a failing build: the script fails", r.returncode != 0, (r.returncode, log))
    check("  the tree is back where it was", git(root, "rev-parse", "HEAD") == before, git(root, "rev-parse", "HEAD"))
    check("  the version said is the old one", updates.current(root) == "2.2.0", updates.current(root))
    check("  the old version built again", "built 2.2.0" in (root / "built.log").read_text(), (root / "built.log").read_text())
    check("  the log says it failed and where it went back to", "the build failed: back to " + before in log and "── failed" in log, log)
    calls = (Path(d) / "systemctl.log").read_text() if (Path(d) / "systemctl.log").exists() else ""
    check("  the failing build restarted nothing", "restart" not in calls, calls)
    # a fake engine on a port of its own: rendering at the first look, idle at the next
    import http.server, threading
    looks = []

    class Eng(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            looks.append(time.time())
            body = b'{"busy": true}' if len(looks) == 1 else b'{"busy":false}'
            self.send_response(200); self.end_headers(); self.wfile.write(body)

        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Eng)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    os.environ["YUE2CPP_PORT"] = str(srv.server_address[1])
    s = script_for(root, "2.2.2")
    r = subprocess.run(["/bin/bash", "-c", s], capture_output=True, text=True)
    log = (root / "tmp" / "update.log").read_text()
    check("a passing build: the tree on the tag, done", r.returncode == 0 and updates.current(root) == "2.2.2" and "── done" in log, (r.returncode, log))

    calls = (Path(d) / "systemctl.log").read_text()
    check("  then the Studio restarted (through the fake systemctl)", "restart ruach-studio" in calls, calls)
    check("  after the engine's song: it waited a look and said so", len(looks) == 2 and "the restart waits until it is done" in log, (looks, log))
    srv.shutdown()

print("FAILED: " + ", ".join(bad) if bad else "all passed")
sys.exit(1 if bad else 0)
