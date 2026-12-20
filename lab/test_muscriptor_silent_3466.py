"""HERESY 3466: a MuScriptor run that hangs without a line is killed after SILENT_S and frees the one-at-a-time lock; a stop kills it at
once even while it is silent; a normal run still reads its lines and notes.json. A fake transcriber (sh) stands in for the program."""
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import muscriptor  # noqa: E402

tmp = Path(tempfile.mkdtemp())
wav = tmp / "a.wav"
subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=16000:cl=mono", "-t", "1", str(wav)], check=True)
fake = tmp / "fake.sh"
muscriptor.weights = lambda kit, size: tmp / "w.gguf"
muscriptor.threads = lambda: 1
muscriptor._beside = lambda: False
fails = []


def check(name, ok):
    print(("OK   " if ok else "FAIL ") + name)
    if not ok:
        fails.append(name)


def make(body):
    fake.write_text("#!/bin/sh\n" + body + "\n")
    fake.chmod(0o755)
    muscriptor.binary = lambda kit: fake


# 1. silent hang
make("echo LOAD 1.0; exec sleep 600")
muscriptor.SILENT_S = 3
t0 = time.monotonic()
try:
    muscriptor.run(None, wav, tmp / "o1", "small", job={})
    check("silent run raises", False)
except RuntimeError as e:
    check("silent run raises the silence error", "said nothing" in str(e))
check("killed within ~10 s", time.monotonic() - t0 < 15)
check("lock freed", muscriptor._ONE.acquire(timeout=1) and (muscriptor._ONE.release() or True))

# 2. stop while silent
muscriptor.SILENT_S = 600
job = {}
threading.Timer(2, lambda: job.update(cancel=True)).start()
t0 = time.monotonic()
try:
    muscriptor.run(None, wav, tmp / "o2", "small", job=job)
    check("stopped run raises", False)
except RuntimeError as e:
    check("stopped run says stopped", str(e) == "stopped")
check("stop took effect within ~6 s", time.monotonic() - t0 < 8)

# 3. normal run
out = tmp / "o3"
make('while [ $# -gt 0 ]; do [ "$1" = --json ] && J=$2; shift; done; echo "PROGRESS 0.5 x 7"; echo "{\\"notes\\": [1]}" > "$J"')
job = {}
r = muscriptor.run(None, wav, out, "small", job=job)
check("normal run returns notes.json", r == {"notes": [1]})
check("progress read", job.get("progress") == 0.5 and job.get("notes") == 7)

print("all passed" if not fails else f"{len(fails)} failed")
sys.exit(1 if fails else 0)
