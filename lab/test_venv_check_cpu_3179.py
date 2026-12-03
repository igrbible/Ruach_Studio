"""HERESY 3179 (the 2.1.0 Windows soak, round 1, 02.12.2026: on a CPU VM the first start after the update hung 2 min 46 s, the tray saying only
«starting the Studio», while lab/venv_check.py put onnxruntime-gpu into a .venv made for the processor): a Windows .venv whose torch is a +cpu
build and a Mac look at audio-separator[cpu] (onnxruntime), a Windows CUDA one and Linux at [gpu], exactly as launcher/setup_win.py's
requirements() writes the real lab/requirements.txt for each; and what takes time is said before it starts: the install (before the pip runs, not
for a dry look, not when all is in place, also when it then fails), the wait for another check of the same environment, and main()'s lines on
stdout in that order (none in --json). Nothing is installed: the environment's Python is a script and pip a stub.
    python3 lab/test_venv_check_cpu_3179.py"""
import contextlib
import importlib.util
import io
import json
import os
import shutil
import sys
import tempfile
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
KIT = HERE.parent
sys.path.insert(0, str(HERE))
import venv_check as v  # noqa: E402

bad, good = [], []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:400] + ")"))
    (good if ok else bad).append(what)


def sep(r):
    return [(n, e, s) for n, e, s in r[".venv"] if n == "audio-separator"][0]


def fresh_setup_win():
    sys.modules.pop("setup_win", None)                 # roots_of imports the launcher's setup_win by name: each root its own


# ── which audio-separator each machine looks at (the soak's five, on a made-up requirements file)
with tempfile.TemporaryDirectory() as t:
    k = Path(t)
    (k / "lab").mkdir()
    (k / "launcher").mkdir()
    (k / "lab" / "requirements.txt").write_text("torch==2.11.0+cu128\naudio-separator[gpu]==0.47.0\nfaster-whisper==1.2.1\n", encoding="utf-8")
    (k / "launcher" / "setup_win.py").write_text("EXTRA = []\nUNIVERSR = []\n", encoding="utf-8")
    sp = k / ".venv" / "Lib" / "site-packages"
    sp.mkdir(parents=True)
    fresh_setup_win()
    check("Linux: audio-separator[gpu] as lab/requirements.txt writes it", sep(v.roots_of(k, nt=False, mac=False))[1] == ["gpu"])
    check("a Mac: [cpu], its spec too", sep(v.roots_of(k, nt=False, mac=True))[1:] == (["cpu"], "audio-separator[cpu]==0.47.0"))
    (sp / "torch-2.11.0+cu128.dist-info").mkdir()
    check("Windows with a CUDA torch: [gpu]", sep(v.roots_of(k, nt=True, mac=False))[1] == ["gpu"] and not v.cpu_build(k, nt=True, mac=False))
    (sp / "torch-2.11.0+cu128.dist-info").rmdir()
    (sp / "torch-2.11.0+cpu.dist-info").mkdir()
    check("Windows with a CPU torch: [cpu], its spec too", sep(v.roots_of(k, nt=True, mac=False))[1:] == (["cpu"], "audio-separator[cpu]==0.47.0"))
    check("the other names untouched", [n for n, _e, _s in v.roots_of(k, nt=True, mac=False)[".venv"]] == ["torch", "audio-separator", "faster-whisper"])
    check("Linux never a CPU build, whatever its folder holds", not v.cpu_build(k, nt=False, mac=False))

# ── the same decision as setup_win.requirements() on the real lab/requirements.txt (its CPU and CUDA files, a Mac)
spec = importlib.util.spec_from_file_location("setup_win_under_test", KIT / "launcher" / "setup_win.py")
sw = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sw)
with tempfile.TemporaryDirectory() as t:
    k = Path(t)
    (k / "lab").mkdir()
    shutil.copytree(KIT / "launcher", k / "launcher", ignore=shutil.ignore_patterns("win", "__pycache__", "*.ps1", "*.js"))
    shutil.copyfile(KIT / "lab" / "requirements.txt", k / "lab" / "requirements.txt")
    sw.ROOT = k                                        # its files written into this made-up root, never the Studio's tmp/

    def extras_written(cpu, mac=False):
        sw.MAC = mac
        lines = sw.requirements(cpu).read_text(encoding="utf-8").splitlines()
        sw.MAC = False
        return sorted(x.strip() for ln in lines if ln.startswith("audio-separator[") for x in ln.split("[", 1)[1].split("]", 1)[0].split(","))

    sp = k / ".venv" / "Lib" / "site-packages"
    sp.mkdir(parents=True)
    (sp / "torch-2.11.0+cpu.dist-info").mkdir()
    fresh_setup_win()
    check("a Windows CPU .venv: the extras setup_win's --cpu file installs", sep(v.roots_of(k, nt=True, mac=False))[1] == extras_written(True) == ["cpu"],
          (sep(v.roots_of(k, nt=True, mac=False)), extras_written(True)))
    (sp / "torch-2.11.0+cpu.dist-info").rmdir()
    (sp / "torch-2.11.0+cu128.dist-info").mkdir()
    check("a Windows CUDA .venv: the extras setup_win's CUDA file installs", sep(v.roots_of(k, nt=True, mac=False))[1] == extras_written(False) == ["gpu"],
          (sep(v.roots_of(k, nt=True, mac=False)), extras_written(False)))
    check("a Mac: the extras setup_win installs there", sep(v.roots_of(k, nt=False, mac=True))[1] == extras_written(False, mac=True) == ["cpu"],
          (sep(v.roots_of(k, nt=False, mac=True)), extras_written(False, mac=True)))
    fresh_setup_win()

# ── said before it starts: an environment whose Python is a script (it lists pip alone) and whose pip is a stub
root = Path(tempfile.mkdtemp(prefix="venv-check-cpu-"))
bindir = root / ".venv" / "bin"
bindir.mkdir(parents=True)
(bindir / "python").write_text("#!/bin/sh\necho '{\"pip\": \"25.0\"}'\n", encoding="utf-8")
(bindir / "pip").write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
os.chmod(bindir / "python", 0o755)
os.chmod(bindir / "pip", 0o755)
events = []


def say(s):
    events.append(("say", s))


def ran(code):
    def run(cmd, **kw):
        events.append(("run", cmd[-1]))

        class P:
            returncode, stdout, stderr = code, "", "" if code == 0 else "ERROR: no matching distribution for ruachfake-a==1.0"
        return P()
    return run


r = v.check(".venv", [("pip", "25.0"), ("ruachfake-a", "1.0")], root, run=ran(0), say=say)
check("an install said before its pip runs, with what and that it takes time",
      [e[0] for e in events] == ["say", "run"] and events[0][1] == ".venv: putting back 1 package as its lock pins (a large one takes minutes): ruachfake-a 1.0 (missing)"
      and r["said"] == ".venv: put back as its lock pins: ruachfake-a 1.0 (missing)", (events, r))
events.clear()
r = v.check(".venv", [("pip", "25.0"), ("ruachfake-a", "1.0"), ("ruachfake-b", "2.0")], root, run=ran(1), say=say)
check("a failed install was said before too (two packages), and its failure after", [e[0] for e in events] == ["say", "run"] and
      events[0][1].startswith(".venv: putting back 2 packages as its lock pins") and "did not install" in r["said"] and not r["ok"], (events, r))
events.clear()
r = v.check(".venv", [("ruachfake-a", "1.0")], root, dry=True, run=ran(0), say=say)
check("a dry look says nothing ahead and runs nothing", events == [] and r["said"].startswith(".venv: not as its lock pins"), (events, r))
r = v.check(".venv", [("pip", "25.0")], root, run=ran(0), say=say)
check("all in place: nothing said, nothing run", events == [] and r["said"] == "", (events, r))
r = v.check(".venv", [("ruachfake-a", "1.0")], root, run=ran(0))
check("no say given: as before (the lab's and start.sh's callers of 3021)", r["said"] == ".venv: put back as its lock pins: ruachfake-a 1.0 (missing)", r)
events.clear()

# ── the wait for another check of the same environment, said once before it waits
held, release = threading.Event(), threading.Event()


def holder():
    with v._Lock(root, ".venv"):
        held.set()
        release.wait(10)


th = threading.Thread(target=holder)
th.start()
held.wait(5)
done = []
tc = threading.Thread(target=lambda: done.append(v.check(".venv", [("pip", "25.0")], root, run=ran(0), say=say)))
tc.start()
time.sleep(0.6)
waited = [e for e in events if e[0] == "say"]
check("another check holds it: «waiting for its other check» said while it waits", not done and len(waited) == 1 and
      waited[0][1] == ".venv: waiting for its other check (the lab's or the start's), which may be putting packages back", (events, done))
release.set()
th.join(5)
tc.join(5)
check("then it looks and finds all in place", done and done[0]["said"] == "" and len(events) == 1, (events, done))
events.clear()
v.check(".venv", [("pip", "25.0")], root, run=ran(0), say=say)
check("no other check: no word of waiting", events == [], events)

# ── main(): the lines ahead on stdout, before the result, flushed; none in --json
(root / "lab").mkdir(exist_ok=True)
(root / "lab" / "requirements.txt").write_text("ruachfake-a==1.0\n", encoding="utf-8")
real_check = v.check


def fake_check(env, pins, root=None, dry=False, roots=None, say=None, **kw):
    if say:
        say(f"{env}: putting back 1 package as its lock pins (a large one takes minutes): ruachfake-a 1.0 (missing)")
    return {"env": env, "ok": True, "wrong": [], "installed": ["ruachfake-a==1.0"], "said": f"{env}: put back as its lock pins: ruachfake-a 1.0 (missing)",
            "took": 0.1}


v.check = fake_check
out = io.StringIO()
with contextlib.redirect_stdout(out):
    rc = v.main(["--root", str(root), "--only", ".venv"])
lines = out.getvalue().splitlines()
check("main(): «putting back» before «put back», each a line of its own", rc == 0 and lines == [
    "venv check · .venv: putting back 1 package as its lock pins (a large one takes minutes): ruachfake-a 1.0 (missing)",
    "venv check · .venv: put back as its lock pins: ruachfake-a 1.0 (missing)"], lines)
out = io.StringIO()
with contextlib.redirect_stdout(out):
    v.main(["--root", str(root), "--only", ".venv", "--json"])
check("--json: one line of JSON, nothing ahead of it", len(out.getvalue().splitlines()) == 1 and json.loads(out.getvalue())[0]["env"] == ".venv", out.getvalue())
v.check = real_check
shutil.rmtree(root, ignore_errors=True)

print(f"{len(good)} passed, {len(bad)} failed")
sys.exit(1 if bad else 0)
