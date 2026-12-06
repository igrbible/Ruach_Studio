"""HERESY 3241 (the 2.1.0 soak's leftover): a fetch stopped from outside printed «failed once ()», empty, before the lab's «stopped» line, and would have
tried again half a minute on. Both downloaders' again() now take a stop (a signal, -1 or 4294967295 on Windows, the guard's own «was stopped from
outside») as a stop: nothing printed, no second try, the run ended as its downloader was; a failure of the downloader's own still says
«failed once (why)», its exit status when it said nothing. Here: fetch-heresy.sh's own functions run in bash with stand-in downloaders, the twin's
Fetch.again() and main() with stand-in guards, and the lab's Weights job over the bash run.   .venv/bin/python lab/test_fetch_stop_3241.py"""
import importlib.util
import io
import re
import subprocess
import sys
import tempfile
from pathlib import Path

LAB = Path(__file__).resolve().parent
KIT = LAB.parent
sys.path.insert(0, str(LAB))
import weights as W  # noqa: E402

bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:400] + ")"))
    if not ok:
        bad.append(what)


# ── fetch-heresy.sh: its why(), stopped_out() and again() as the script has them ─────────────────────────────────────
SRC = (KIT / "heresy" / "fetch-heresy.sh").read_text(encoding="utf-8")


def func(name):
    m = re.search(r"^" + name + r"\(\) \{.*?(?:\}$|^\})", SRC, re.S | re.M)
    return m.group(0) if m else ""


FUNCS = "\n".join(func(n) for n in ("why", "stopped_out", "attempt", "again"))
check("fetch-heresy.sh has why(), stopped_out(), attempt() and again()", all(func(n) for n in ("why", "stopped_out", "attempt", "again")), FUNCS[:200])
tmp = Path(tempfile.mkdtemp(prefix="fetchstop-"))
LOG = tmp / "last.log"


def bash_run(cmd):
    script = f"LOG='{LOG}'; D=; X=; FETCH_AGAIN_WAIT=0\n{FUNCS}\nagain {cmd}\necho \"after rc=$?\"\n"
    return subprocess.Popen(["bash", "-c", script], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)


def bash(cmd):
    p = bash_run(cmd)
    out = p.stdout.read()
    return p.wait(), out


rc, out = bash("bash -c 'kill -TERM $$'")
check("bash: a downloader ended by a signal: no «failed once», not tried again, the run ends by SIGTERM", rc == -15 and "failed once" not in out
      and "after" not in out, (rc, out))
rc, out = bash("bash -c 'echo \"x.safetensors: the download was stopped from outside (exit -1)\"; exit 1'")
check("bash: the guard's own «was stopped from outside» (its exit 1) is a stop too", rc == -15 and "failed once" not in out, (rc, out))
rc, out = bash("bash -c 'echo \"HTTP 404: no such file\"; exit 1'")
check("bash: a failure of its own says «failed once (its words)» and is tried once more", "failed once (HTTP 404: no such file)" in out and
      "after rc=1" in out, (rc, out))
rc, out = bash("bash -c '[ -f " + str(tmp / "once") + " ] && kill -TERM $$; touch " + str(tmp / "once") + "; exit 1'")
check("bash: a second try stopped from outside is a stop as well", rc == -15 and out.count("failed once") == 1 and "after" not in out, (rc, out))
# the verifier's follow-up (04.12.2026): only HUP, INT and TERM are a stop; the kernel's memory killer (SIGKILL) or a crash is a failure of its own
rc, out = bash("bash -c 'kill -INT $$'")
check("bash: Ctrl+C on the downloader (INT, 130) is a stop as well", rc == -15 and "failed once" not in out and "after" not in out, (rc, out))
rc, out = bash("bash -c 'kill -KILL $$'")
check("bash: a downloader killed for memory (SIGKILL, 137) failed: «failed once (killed by signal 9, it said nothing)», not bash's own job line, "
      "tried once more, the run goes on", "failed once (killed by signal 9, it said nothing)" in out and "after rc=137" in out and "line " not in out,
      (rc, out))
rc, out = bash("bash -c 'echo \"x.safetensors: the download was stopped from outside (signal 9)\"; exit 1'")
check("bash: the guard's words for an hf killed by SIGKILL (signal 9) are a failure too, tried once more", "failed once (" in out and
      "after rc=1" in out, (rc, out))
rc, out = bash("false")
check("bash: a failure that said nothing says its exit status, never an empty ()", "failed once (exit 1, it said nothing)" in out and
      "()" not in out, out)
rc, out = bash("true")
check("bash: a download that works says nothing of failing", rc == 0 and out.strip() == "after rc=0", out)


# ── the lab over that bash run: the one «stopped» line ─────────────────────────────────────────────────────────────────
def say(kit, a, token=None):
    p = bash_run(a[0])
    for line in p.stdout:
        W.JOB["lines"].append(line.rstrip("\n"))
    return p.wait()


W._say = say
W.JOB.clear()
W.JOB.update(kind="fetch", status="running", lines=[], counts=None)
W._run(Path("."), ["bash -c 'kill -TERM $$'"], False)
lines = [ln for ln in W.JOB["lines"] if ln.strip()]
check("the Weights job of a stopped fetch: its «stopped» line only", len(lines) == 1 and lines[0].startswith("stopped: the download was ended from "
      "outside (signal 15)") and W.JOB.get("stopped") is True, lines)


# ── launcher/fetch_heresy.py, the twin ─────────────────────────────────────────────────────────────────────────────────
spec = importlib.util.spec_from_file_location("fetch_heresy_stop", KIT / "launcher" / "fetch_heresy.py")
twin = importlib.util.module_from_spec(spec)
spec.loader.exec_module(twin)


def twin_again(rc, words=""):
    out = io.StringIO()
    f = twin.Fetch(tmp, out=out, wait=0)
    calls = []

    def fn():
        calls.append(1)
        f.log.write_text(words, encoding="utf-8")
        return rc
    try:
        got = f.again(fn)
    except twin.Stopped:
        got = "stopped"
    return got, out.getvalue(), len(calls)


for rc, words, what in ((-15, "", "a signal"), (4294967295, "", "Windows' 4294967295 (-1)"),
                        (1, "a.bin: the download was stopped from outside (signal 15)", "the guard's own words")):
    got, out, n = twin_again(rc, words)
    check(f"twin: {what} is a stop: nothing printed, not tried again", got == "stopped" and out == "" and n == 1, (got, out, n))
for rc, words, what in ((-9, "", "SIGKILL (the kernel's memory killer)"), (-11, "", "a crash (SIGSEGV)"),
                        (1, "a.bin: the download was stopped from outside (signal 9)", "the guard's words for an hf killed by SIGKILL")):
    got, out, n = twin_again(rc, words)
    check(f"twin: {what} is a failure of its own, said and tried once more", got == rc and n == 2 and "failed once" in out and
          (words or f"killed by signal {-rc}, it said nothing" in out), (got, out, n))
got, out, n = twin_again(-2, "")
check("twin: Ctrl+C (INT) is a stop", got == "stopped" and out == "" and n == 1, (got, out, n))
got, out, n = twin_again(1, "HTTP 404: no such file")
check("twin: a failure of its own says «failed once (its words)» and is tried once more", got == 1 and n == 2 and
      "failed once (HTTP 404: no such file)" in out, (got, out, n))
out = io.StringIO()
f = twin.Fetch(tmp, out=out, wait=0)
seq = [1, -15]
try:
    got = f.again(lambda: seq.pop(0))
except twin.Stopped:
    got = "stopped"
check("twin: a second try stopped from outside is a stop as well", got == "stopped" and out.getvalue().count("failed once") == 1, (got, out.getvalue()))
got, out, n = twin_again(1, "")
check("twin: a failure that said nothing says its exit status", "failed once (exit 1, it said nothing)" in out and "()" not in out, out)
got, out, n = twin_again(0, "")
check("twin: a download that works says nothing", got == 0 and out == "" and n == 1, (got, out))

out = io.StringIO()
steps0 = twin.Fetch.steps
twin.Fetch.steps = lambda self, s: self.again(lambda: -15)
try:
    rc = twin.main(["--only", "stems"], root=KIT, out=out)
finally:
    twin.Fetch.steps = steps0
check("twin: main() of a stopped run returns -1 (Windows reads a stop), says no «failed once» and no sum", rc == -1 and "failed once" not in
      out.getvalue() and "here" not in out.getvalue().split("\n", 1)[-1], (rc, out.getvalue()))
src = (KIT / "launcher" / "fetch_heresy.py").read_text(encoding="utf-8")
check("twin: run as a program, a stop off Windows ends it by SIGTERM (the lab reads a signal)", "os.kill(os.getpid(), signal.SIGTERM)" in src)

print("FAILED: " + ", ".join(bad) if bad else "all passed")
sys.exit(1 if bad else 0)
