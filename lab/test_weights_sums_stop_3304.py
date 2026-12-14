"""HERESY 3304 (the 2.1.2 Windows VM round 3, 07.12.2026: Check sums stopped after 2 of 6 files, the panel saying «its sum not read yet» for the rest
forever): Windows refuses to replace a file the lab's GET /weights/sums holds open, and the worker died of it unsaid. Here, on Linux, where a
replace never meets a reader, the refusal is played: _save tries again while it is refused and raises only past its tries; a worker whose saves on
the way are refused goes on and ends whole; one whose sums cannot be kept at its end says so in its progress; and a worker gone before its end is
said by GET /weights/sums («the reader stopped»), with its last word from tmp/weights-sums-worker.log, never «not read yet» forever, while a worker
that finished between the report's two reads is not called stopped.
    python3 lab/test_weights_sums_stop_3304.py"""
import hashlib
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
os.environ.setdefault("CUDA_VISIBLE_DEVICES", "")
import paths  # noqa: E402
import weights_sums as W  # noqa: E402

bad, good = [], []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:600] + ")"))
    (good if ok else bad).append(what)


def studio():
    kit = Path(tempfile.mkdtemp(prefix="sums-stop-"))
    (kit / "user").mkdir()
    (kit / "heresy").mkdir()
    e = kit / paths.ENGINE
    e.mkdir(parents=True)
    data = {f"{paths.ENGINE}/m{i}.gguf": (b"bytes %d " % i) * 500 for i in range(3)}
    for rel, b in data.items():
        (kit / rel).write_bytes(b)
    (kit / "heresy" / "weights-registry.tsv").write_text("".join(
        f"{Path(rel).name}\t{len(b)}\t{hashlib.sha256(b).hexdigest()}\tours\tgoldhub/Test@abcdef123456\t{Path(rel).name}\n" for rel, b in data.items()),
        encoding="utf-8")
    return kit, kit / "user", data


real_replace = pathlib.Path.replace

# ── _save: a replace refused while a reader holds the file is tried again
with tempfile.TemporaryDirectory() as t:
    target = Path(t) / "weights-sums.json"
    target.write_text("{}", encoding="utf-8")
    refused = {"n": 0}

    def flaky(self, other):
        if Path(other) == target and refused["n"] < 3:
            refused["n"] += 1
            raise PermissionError(13, "The process cannot access the file because it is being used by another process")
        return real_replace(self, other)

    pathlib.Path.replace = flaky
    try:
        W._save(target, {"a": 1})
        check("refused three times, then kept: the file holds the new data", refused["n"] == 3 and json.loads(target.read_text()) == {"a": 1},
              (refused, target.read_text()))
        refused["n"], raised = -1000, False
        try:
            W._save(target, {"b": 2}, tries=3)
        except PermissionError:
            raised = True
        check("refused past its tries: raised as before (no quiet loss)", raised and json.loads(target.read_text()) == {"a": 1})
    finally:
        pathlib.Path.replace = real_replace

# ── the worker: saves refused on the way, still whole at its end
kit, cfg, data = studio()
real_save, calls = W._save, {"n": 0}


def refuse_first(n):
    def save(p, d, tries=40):
        calls["n"] += 1
        if calls["n"] <= n:
            raise PermissionError(13, "being used by another process")
        return real_save(p, d, tries)
    return save


W._save = refuse_first(3)                              # the first progress and the first two files' sums refused
try:
    W.scan(kit, cfg)
finally:
    W._save = real_save
prog, cache = W._load(W._progress_path(cfg)), W._load(W._cache_path(cfg))
check("saves refused on the way: the worker goes on, every sum kept, finished, no error",
      prog.get("finished") and prog.get("done") == 3 and len(cache) == 3 and not prog.get("error"), (prog, cache))
r = W.report(kit, cfg)
check("  and the report calls each file ours", r["counts"]["ours"] == 3 and not r["running"] and not r["progress"].get("stopped"), r["counts"])

# ── the worker's sums that cannot be kept at its end: said in its progress
kit, cfg, data = studio()


def no_cache(p, d, tries=40):
    if Path(p).name == "weights-sums.json":
        raise PermissionError(13, "being used by another process")
    return real_save(p, d, tries)


W._save = no_cache
try:
    W.scan(kit, cfg)
finally:
    W._save = real_save
prog = W._load(W._progress_path(cfg))
check("the sums not kept at the end: finished, and the progress says why", prog.get("finished") and "could not be kept" in (prog.get("error") or ""), prog)

# ── a worker gone before its end: GET /weights/sums says the reader stopped
kit, cfg, data = studio()
dead = subprocess.Popen([sys.executable, "-c", "pass"])
dead.wait()
now = int(time.time())
W._save(W._progress_path(cfg), {"pid": dead.pid, "started": now, "done": 2, "total": 6, "finished": 0, "error": "", "current": "x"})
(kit / "tmp").mkdir(exist_ok=True)
W._worker_log(kit).write_text("Traceback (most recent call last):\nPermissionError: [WinError 5] Access is denied: 'weights-sums.json.part'\n",
                              encoding="utf-8")
r = W.report(kit, cfg)
e = r["progress"].get("error") or ""
check("a worker gone unfinished: not running, «the reader stopped», its last word, and where Check sums goes on",
      not r["running"] and r["progress"].get("stopped") and e.startswith("the reader stopped before its end") and "WinError 5" in e
      and "Check sums goes on" in e, r["progress"])
os.utime(W._worker_log(kit), (now - 3600, now - 3600))
e = W.report(kit, cfg)["progress"].get("error") or ""
check("  a worker log older than this run: not quoted", e.startswith("the reader stopped") and "WinError" not in e, e)
W._save(W._progress_path(cfg), {"pid": dead.pid, "started": now, "done": 2, "total": 6, "finished": 0, "error": "OSError: disk full", "current": ""})
r = W.report(kit, cfg)
check("  a worker that said its own error keeps it", r["progress"]["error"] == "OSError: disk full" and not r["progress"].get("stopped"), r["progress"])
W._save(W._progress_path(cfg), {"pid": os.getpid(), "started": now, "done": 2, "total": 6, "finished": 0, "error": "", "current": "x"})
r = W.report(kit, cfg)
check("a worker alive: running, nothing said of a stop", r["running"] and not r["progress"].get("error") and not r["progress"].get("stopped"), r)

# a worker that wrote «finished» and ended between the report's two reads ended whole
unfinished = {"pid": dead.pid, "started": now, "done": 5, "total": 6, "finished": 0, "error": "", "current": "x"}
finished = dict(unfinished, done=6, finished=now + 1, current="")
W._save(W._progress_path(cfg), finished)
real_load, seen = W._load, {"n": 0}


def first_unfinished(p):
    if Path(p).name == "weights-sums.progress.json":
        seen["n"] += 1
        if seen["n"] == 1:
            return dict(unfinished)
    return real_load(p)


W._load = first_unfinished
try:
    r = W.report(kit, cfg)
finally:
    W._load = real_load
check("a worker that finished between the two reads: its finished progress, not a stop",
      r["progress"].get("finished") and not r["progress"].get("error") and not r["progress"].get("stopped") and r["progress"]["done"] == 6, r["progress"])

# ── a real run through start(): its stderr goes to tmp/weights-sums-worker.log, and it ends whole
kit, cfg, data = studio()
code, ans = W.start(kit, cfg)
for _ in range(200):
    r = W.report(kit, cfg)
    if r["progress"].get("finished") and not r["running"]:
        break
    time.sleep(0.05)
check("start(): the worker's stderr has its log in tmp/, and it ends whole", code == 202 and W._worker_log(kit).is_file() and r["counts"]["ours"] == 3
      and not r["progress"].get("error"), (code, r["progress"]))

print(f"\n{len(good)} passed, {len(bad)} failed")
sys.exit(1 if bad else 0)
