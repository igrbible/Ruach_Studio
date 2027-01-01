"""HERESY 3574 (the audit of 28.12.2026, A-122): a run of the Artist taken off the queue by hand is «off», not a failure; a real failure stays one.
No card, no painter, a second.   .venv/bin/python lab/test_artist_off_3574.py"""
import contextlib
import json
import shutil
import sys
import tempfile
import threading
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import artist  # noqa: E402

bad = 0


def check(name, ok, got=""):
    global bad
    bad += not ok
    print(("  ok    " if ok else "  FAIL  ") + name + ("" if ok else f"  ({str(got)[:400]})"))


class Cancelled(Exception):
    pass


kit, said, jobs = Path(tempfile.mkdtemp(prefix="artist-off-")), [], {}
try:
    def ended(what):
        def wait_card(job, need, name, held=None, **k):
            raise what
        artist.setup(kit=kit, jobs=jobs, lock=threading.Lock(), say=said.append, wait_card=wait_card, turn=lambda j: contextlib.nullcontext(), cancelled=Cancelled)
        d = kit / "artist" / "20261228-000000-0001"
        d.mkdir(parents=True, exist_ok=True)
        run = {"id": d.name, "painter": "qwen2512-q4", "status": "queued", "of": 3, "pictures": []}
        jobs["artist:" + d.name] = job = {"status": "queued"}
        artist.work(d, run, job)
        return json.loads((d / "run.json").read_text(encoding="utf-8"))

    r = ended(Cancelled("taken off the queue"))
    check("taken off: stopped, marked off, no error to show in red", r["status"] == "stopped" and r.get("off") is True and not r.get("error"), r)
    check("the activity says so in words", said and "taken off the queue" in said[-1] and "failed" not in said[-1], said)
    check("its place in the queue is free", not jobs)
    r = ended(RuntimeError("no card can take this"))
    check("a refusal of the cards is still a failure with its reason", r["status"] == "failed" and "no card" in r["error"] and not r.get("off"), r)
finally:
    shutil.rmtree(kit, ignore_errors=True)
lab = (HERE / "lab.py").read_text(encoding="utf-8")
call = lab[lab.index("artist.setup("):]
check("the lab tells the Artist which exception that is", "cancelled=Cancelled" in call[:call.index(")\n\n")])
print("test_artist_off_3574:", f"FAILED {bad}" if bad else "all passed")
sys.exit(1 if bad else 0)
