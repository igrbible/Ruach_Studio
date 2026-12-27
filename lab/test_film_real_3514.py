"""HERESY 3514: what the first real run of «Film it for me» broke (26.12.2026, one upright reel by MiniMax H3), each held here so it does not come back:
a run of the Artist waiting for a card says why (its job knows, its run.json never did: the film's line stood at «Pictures» with no word); a cut inside a
sung line gives each piece its own words (the second had none: «music alone» for the Writer, and no hero in it). The processor only, a second.
    CUDA_VISIBLE_DEVICES="" .venv/bin/python lab/test_film_real_3514.py"""
import json
import os
import sys
import tempfile
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import artist  # noqa: E402
import frames_job  # noqa: E402
import videographer as vg  # noqa: E402

OK = [0, 0]


def check(what, good, seen=""):
    OK[0 if good else 1] += 1
    print(f"  {'ok   ' if good else 'FAIL '} {what}" + ("" if good else f"  ({str(seen)[:600]})"))


kit = Path(tempfile.mkdtemp(prefix="film-real-"))

print("a run of the Artist that waits for a card")
jobs, lock, rid = {}, threading.Lock(), "20261226-214304-d307"
artist.setup(kit=kit, jobs=jobs, lock=lock)
d = kit / "artist" / rid
d.mkdir(parents=True)
(d / "run.json").write_text(json.dumps({"id": rid, "status": "queued", "pictures": []}), encoding="utf-8")
jobs["artist:" + rid] = {"status": "queued", "waiting": "no card can take this now: GPU0: the Narrator reads there"}
job, over = {}, []
t = threading.Thread(target=lambda: over.append(frames_job._follow(rid, job, lambda n, p: None)), daemon=True)
t.start()
time.sleep(0.4)
check("the drawing says why it waits, in the job's own words", "the Narrator reads there" in job.get("waiting", ""), job)
jobs["artist:" + rid].update(status="running")
(d / "run.json").write_text(json.dumps({"id": rid, "status": "running", "pictures": []}), encoding="utf-8")
time.sleep(3.4)
check("once it paints, nothing is waited for", "waiting" not in job, job)
jobs.clear()
(d / "run.json").write_text(json.dumps({"id": rid, "status": "done", "pictures": []}), encoding="utf-8")
t.join(8)
check("and the run's end is seen", over and over[0]["status"] == "done", over)
check("a run the lab does not hold waits for nothing", artist.waiting("20261226-000000-0000") == "")

print("a cut inside a sung line")
rows = [{"start": 97.22, "end": 101.36, "text": "Не отпускай, не отпускай,", "tt": [[97.22, 97.92], [97.92, 99.48], [99.5, 99.8], [99.8, 101.36]]},
        {"start": 101.36, "end": 105.1, "text": "Ночь — это наш рай,", "tt": [[101.36, 102.2], None, [102.4, 103.12], [103.12, 104.66], [104.66, 105.1]]}]
w = lambda a, b, r=rows: vg._words_in(r, ["chorus", "chorus"], a, b)   # noqa: E731
check("each piece has its own words, and its section", (w(97.22, 99.5), w(99.5, 101.36)) == (("Не отпускай,", "chorus"), ("не отпускай,", "chorus")), (w(97.22, 99.5), w(99.5, 101.36)))
check("a dash, never timed, goes with the word before it", (w(101.36, 102.3)[0], w(102.3, 105.1)[0]) == ("Ночь —", "это наш рай,"), (w(101.36, 102.3), w(102.3, 105.1)))
check("a cut a breath into a line leaves the line whole, and gives none of it to the shot before", (w(97.3, 101.36)[0], w(90.0, 97.3)[0]) == ("Не отпускай, не отпускай,", ""), (w(97.3, 101.36), w(90.0, 97.3)))
bare = [{k: v for k, v in r.items() if k != "tt"} for r in rows]
check("words nobody timed: the line goes whole to the piece that holds its middle, as before", (w(97.22, 99.5, bare)[0], w(99.2, 101.36, bare)[0]) == ("Не отпускай, не отпускай,", "Не отпускай, не отпускай,") and w(99.5, 101.36, bare)[0] == "", [w(97.22, 99.5, bare), w(99.5, 101.36, bare)])
check("two whole lines stand as they did", w(97.0, 106.0)[0] == "Не отпускай, не отпускай, / Ночь — это наш рай,", w(97.0, 106.0))

print("a shot's time on its card")
src = (Path(__file__).resolve().parent / "h3_worker.py").read_text(encoding="utf-8")
took = src[src.index("job.replace(run)"):src.index("spec = json.loads(run")]
f, old = kit / "x.json", time.time() - 3000
f.write_text("{}", encoding="utf-8")
os.utime(f, (old, old))
run = f.with_suffix(".run")
f.replace(run)
kept = time.time() - run.stat().st_mtime
exec(took[took.index("    try:\n        os.utime"):].replace("\n    ", "\n")[4:], {"os": os, "run": run})
check("the worker dates a shot when it takes it: a rename kept the hour it was asked for", kept > 2900 and time.time() - run.stat().st_mtime < 5, (kept, time.time() - run.stat().st_mtime))

print(f"\ntest_film_real_3514  {OK[0]} ok, {OK[1]} failed")
sys.exit(1 if OK[1] else 0)
