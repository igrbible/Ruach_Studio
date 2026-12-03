"""HERESY 3206: a fetch ended from outside is said as stopped. The 2.1.0 Windows soak, round 7: the downloader's processes stopped from outside
(Stop-Process, as Task Manager's end of a tree does) left the Weights job «failed» with rc 4294967295, Windows' unsigned -1. Here the downloader is
not run: its exit is given. 4294967295 reads -1 and is said as a stop, the check after it and a tier's next item are not run; a signal on Linux the
same; an exit of 1 stays a failure with no such words.   python3 lab/test_weights_stopped_3206.py"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import weights as W  # noqa: E402

bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:400] + ")"))
    if not ok:
        bad.append(what)


def run(exits, args, then_check):
    calls = []

    def say(kit, a, token=None):
        calls.append(list(a))
        return exits.pop(0) if exits else 0

    W._say = say
    W.JOB.clear()
    W.JOB.update(kind="fetch", status="running", lines=[], counts=None)
    W._run(Path("."), args, then_check)
    return calls, dict(W.JOB)


calls, job = run([4294967295], ["--only", "none", "--ftw", "Q6_K", "--yes"], True)
check("Windows' 4294967295 is the -1 it was: rc -1, stopped, said in its lines as a stop", job["rc"] == -1 and job.get("stopped") is True and
      any(ln.startswith("stopped: the download was ended from outside (exit -1)") for ln in job["lines"]), job)
check("  the check after it is not run (one run, not two); the job stays «failed» for the page, which reads it so", len(calls) == 1 and
      job["status"] == "failed", (calls, job["status"]))
calls, job = run([-15, 0], [["--only", "a"], ["--only", "b"]], False)
check("a signal (Linux): said as stopped (signal 15), and a tier's next item not run", job["rc"] == -15 and job.get("stopped") is True and
      len(calls) == 1 and any("(signal 15)" in ln for ln in job["lines"]), (calls, job))
calls, job = run([1], ["--only", "none", "--ftw", "Q6_K", "--yes"], True)
check("an exit of 1 stays hf's failure: no «stopped», the check after it run as before", job["rc"] == 1 and "stopped" not in job and len(calls) == 2 and
      not any(ln.startswith("stopped:") for ln in job["lines"]), (calls, job))
print("FAILED: " + ", ".join(bad) if bad else "all passed")
sys.exit(1 if bad else 0)
