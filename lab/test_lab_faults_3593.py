"""HERESY 3593 (the rehearsal of the Windows package, 30.12.2026: the lab ended once by itself, exit 3221225477, an access violation, and its log held no
word of where): the lab ended from inside writes every thread's place into its log, however it was started; its own say_faults() is taken out of lab.py
and run in a Python of its own that is then made to fall.
    .venv/bin/python lab/test_lab_faults_3593.py"""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
bad = 0


def check(what, ok, got=""):
    global bad
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else f"  ({str(got)[:400]})"))
    bad += not ok


src = (HERE / "lab.py").read_text(encoding="utf-8")
fn = re.search(r"\ndef say_faults\(\):.*?\n\n\n", src, re.S).group(0)
main = src[src.index('\nif __name__ == "__main__":'):]
check("the lab asks for it first of all it does", main.split("\n")[2].strip() == "say_faults()", main[:120])
FALL = "\ndef deep_in_the_lab():\n    import os, signal; os.kill(os.getpid(), signal.SIGSEGV)\nsay_faults(); deep_in_the_lab()\n"
with tempfile.TemporaryDirectory() as d:
    head = f"import os, sys\nfrom pathlib import Path\nKIT = Path({d!r})\n"
    r = subprocess.run([sys.executable, "-c", head + fn + FALL], capture_output=True, text=True)
    check("a fall from inside says where it stood, in the log", r.returncode != 0 and "deep_in_the_lab" in r.stderr, (r.returncode, r.stderr))
    window = "class W:\n    isatty = lambda s: True\n    fileno = lambda s: 2\nos.name, sys.stderr = 'nt', W()\n"
    r = subprocess.run([sys.executable, "-c", head + window + fn + FALL], capture_output=True, text=True)
    log = Path(d) / "logs" / "lab.log"
    check("  a Windows window that closes with it: into logs/lab.log", r.returncode != 0 and log.is_file() and "deep_in_the_lab" in log.read_text(encoding="utf-8"), r.stderr)
    r = subprocess.run([sys.executable, "-c", head + "sys.stderr = None\n" + fn + "\nsay_faults(); print('on')"], capture_output=True, text=True)
    check("  no stderr at all: the lab starts all the same", r.stdout.strip() == "on", r.stderr)
L = HERE.parent / "launcher" if (HERE.parent / "launcher" / "setup_win.py").is_file() else HERE.parent / "heresy" / "root" / "launcher"
R = L.resolve().parent
for f in (R / "RuachStudio.command", R / "systemd" / "heresy-lab.service", L / "start.js", HERE / "start-lab.sh"):
    check(f"{f.name} starts the lab so from its first line", "PYTHONFAULTHANDLER=1" in f.read_text(encoding="utf-8"))
print("all passed" if not bad else f"{bad} FAILED")
sys.exit(1 if bad else 0)
