"""HERESY 1507: the step log never ends a run on a lock, and the lab reads a live log without holding it. python3 lab/test_step_log.py"""
import os
import sqlite3
import sys
import tempfile
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent / "trainer"))
bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got) + ")"))
    if not ok:
        bad.append(what)


src = (Path(__file__).resolve().parent / "trainer" / "train.py").read_text(encoding="utf-8")
ns = {}
exec(compile(src[src.index("class StepLog"):src.index("def load_set")], "train.py", "exec"), {"sqlite3": sqlite3, "time": time, "print": print}, ns)
StepLog = ns["StepLog"]
import training  # noqa: E402

with tempfile.TemporaryDirectory() as t:
    run = Path(t) / "run"
    (run / "output" / "run").mkdir(parents=True)
    db = run / "output" / "run" / "loss_log.db"
    (run / "run.json").write_text("{\"options\": {\"ar_loss_weight\": 0.3, \"ar_kl_weight\": 0.3}}")
    log = StepLog(str(db))
    mode = log.con.execute("PRAGMA journal_mode").fetchone()[0]
    check("the step log in WAL", mode == "wal", mode)
    for st in range(1, 2001):
        log.log(st, {"loss/loss": 1.0 / st, "loss/ar_ce": 2.0, "loss/ar_kl": 0.5})
    log.commit()
    s = training._series(run)
    check("the lab reads the log: its curves", "loss" in s and "ar_ce" in s and len(s["loss"]["curve"]) <= 400, list(s))
    # HERESY 2943: since 2442 every answer is a fresh dict around the cached curves (_series_extra adds the other logs), so «the same answer» is the
    # same curves, not the same dict: red since 12.11.2026 for that alone
    s2 = training._series(run)
    check("read twice unchanged: the same answer kept, not read again", s2 == s and s2["loss"] is s["loss"])
    # a reader holding the old-style lock a long while: a write transaction elsewhere holds the file; the log says so and goes on
    blocker = sqlite3.connect(str(db), timeout=1)
    blocker.execute("BEGIN EXCLUSIVE")
    log.con.close()
    log2 = StepLog.__new__(StepLog)
    log2.con = sqlite3.connect(str(db), timeout=0.2)
    log2.refused = 0
    out = []
    import builtins
    real_print = builtins.print
    ns_print = lambda *a, **k: out.append(" ".join(str(x) for x in a))   # noqa: E731
    ns["print"] = ns_print
    StepLog.log.__globals__["print"] = ns_print
    StepLog.commit.__globals__["print"] = ns_print
    try:
        log2.log(2010, {"loss/loss": 0.1})
        log2.commit()
        died = False
    except Exception as e:  # noqa: BLE001
        died = repr(e)
    check("a locked log never ends the run", died is False, died)
    check("  and it says so in the run's log", any("step log" in x for x in out), out)
    blocker.rollback(); blocker.close()
    log2.log(2020, {"loss/loss": 0.05}); log2.commit()
    n = sqlite3.connect(str(db)).execute("SELECT COUNT(*) FROM steps WHERE step = 2020").fetchone()[0]
    check("free again: the steps written", n == 1, n)
    # the lab's read while the trainer writes: the writer never waits on the reader. HERESY 3075 (27.11.2026: «no write waited a second» went red
    # under the machine's load, a commit's own fsync slow behind a training): what it asserts is that the lab's read holds no lock the trainer's
    # writes need (WAL, 1507), not how fast a disk is. So the writer here is allowed no wait at all (sqlite's busy timeout 0: a lock it would have
    # waited on refuses the write at once, said in the run's log as StepLog says it), it writes before, during and after the lab's reads, and every
    # one of its writes must go through; the time each took is printed, never checked.
    import sqlite3 as _sq
    waits, stop, said = [], threading.Event(), []
    first, during = threading.Event(), threading.Event()
    reading = {"on": False, "n": 0}
    def writer():
        log3 = StepLog(str(db))   # its own thread, as the trainer has
        log3.con.execute("PRAGMA busy_timeout = 0")
        st = 3000
        while not stop.is_set():
            st += 10
            a, was = time.time(), reading["on"]
            log3.log(st, {"loss/loss": 0.01, "loss/ar_ce": 1.0})
            log3.commit()
            waits.append((st, time.time() - a))
            first.set()
            if was and reading["on"]:      # HERESY 3075 (the review): a commit begun and ended while the lab read, never one after
                reading["n"] += 1
                if reading["n"] >= 2:
                    during.set()
        said.append(log3.refused)
    mark = len(out)
    th = threading.Thread(target=writer)
    th.start()
    first.wait(30)
    reading["on"] = True
    for _ in range(20):
        training.SERIES.clear()
        training._series(run)
    t_read = time.time()           # HERESY 3075 (the review): the lab reads on until two of its commits fell wholly inside its reads, whatever the load
    while not during.is_set() and time.time() - t_read < 30:
        training.SERIES.clear()
        training._series(run)
    reading["on"] = False
    time.sleep(0.05)
    stop.set()
    th.join()
    lines = [x for x in out[mark:] if "step log" in x]
    steps = [w[0] for w in waits]
    got = _sq.connect(str(db)).execute("SELECT COUNT(*) FROM steps WHERE step BETWEEN ? AND ?", (min(steps), max(steps))).fetchone()[0] if steps else 0
    print(f"  ..    the writer's {len(waits)} commits ({reading['n']} of them wholly inside the lab's reads) beside its reads took at most {round(max(w[1] for w in waits), 3) if waits else 0} s (printed, not checked)")
    check("the trainer writing while the lab reads: no write waited on the lab's read (allowed no wait at all, every write went through)",
          bool(waits) and during.is_set() and not lines and said == [0] and got == len(waits), (len(waits), during.is_set(), lines[:3], said, got))
    # the check can fail: the same writer beside a reader holding the log under the rollback journal (before 1507) is refused at once
    with tempfile.TemporaryDirectory() as t2:
        old_db = Path(t2) / "old.db"
        w0 = _sq.connect(str(old_db))
        w0.execute("PRAGMA journal_mode=DELETE")
        w0.execute("CREATE TABLE steps (step INTEGER PRIMARY KEY, wall_time REAL)")
        w0.execute("CREATE TABLE metric_keys (key TEXT PRIMARY KEY, first_seen_step INTEGER, last_seen_step INTEGER)")
        w0.execute("CREATE TABLE metrics (step INTEGER, key TEXT, value_real REAL, value_text TEXT, PRIMARY KEY (step, key))")
        w0.commit(); w0.close()
        rd = _sq.connect(str(old_db))
        rd.execute("BEGIN")
        rd.execute("SELECT COUNT(*) FROM steps").fetchone()     # a read transaction holding the file, as the old whole-log query did
        log4 = StepLog.__new__(StepLog)
        log4.con, log4.refused = _sq.connect(str(old_db), timeout=0), 0
        mark = len(out)
        log4.log(10, {"loss/loss": 0.5})
        rd.rollback(); rd.close(); log4.con.close()
    check("  and it can fail: under the rollback journal a reader holding the log refuses that writer at once (said in the run's log)",
          log4.refused == 1 and any("commit refused" in x for x in out[mark:]), (log4.refused, out[mark:]))
print("test_step_log:", "FAILED " + ", ".join(bad) if bad else "all passed")
sys.exit(1 if bad else 0)
