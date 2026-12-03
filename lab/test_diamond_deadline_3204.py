"""HERESY 3204: /collection/diamonds answers within its one deadline. The 2.1.0 Windows soak, round 7: the first ask after each lab start took 90-96 s,
the 11 sources' threads joined for 30 s each in turn (a ceiling of 330 s) under a message saying 30 s. Here the hub is never asked: three sources hang,
the rest answer at once; the listing comes back within the deadline (shortened to 1 s) with what arrived, the three said as not come in that time, and
a source that answers after the deadline fills the cache for the next look.   python3 lab/test_diamond_deadline_3204.py"""
import sys
import tempfile
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import diamond as D  # noqa: E402

bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:400] + ")"))
    if not ok:
        bad.append(what)


names = [s["name"] for s in D.SOURCES]
slow = set(names[:3])
release = threading.Event()
manifest = {"format": D.FORMAT, "takes": [], "published": "2026-12-03"}


def fake(kit, src, refresh=False):
    if src["name"] in slow:
        release.wait(20)
        D.CACHE[src["name"]] = (time.time(), dict(manifest, workspace=src["name"]), "")
        return dict(manifest, workspace=src["name"]), ""
    return dict(manifest, workspace=src["name"]), ""


D._manifest = fake
D.WAIT = 1
D.CACHE.clear()
with tempfile.TemporaryDirectory() as tmp:
    t0 = time.time()
    out = D.listing(None, Path(tmp), Path(tmp))
    took = time.time() - t0
    rows = {x["name"]: x for x in out["sets"]}
    check(f"{len(names)} sources, three hanging: the answer in {took:.2f} s, within the one deadline (1 s), not one deadline each (3 s and more)",
          len(names) >= 4 and 0.9 <= took < 1.6, took)
    check("  what arrived is listed as published", all(rows[n]["published"] for n in names if n not in slow), rows)
    check("  the three late ones said as not come within that time, and that the next look asks again",
          all(not rows[n]["published"] and rows[n]["error"] == "Hugging Face did not answer in 1 s (asked again on the next look)" for n in slow if n in rows),
          [rows.get(n) for n in slow])
    release.set()
    time.sleep(0.3)
    check("  a late answer fills the cache for the next look", all(n in D.CACHE and D.CACHE[n][1] for n in slow), list(D.CACHE))
check("the deadline the module says is 30 s", D.WAIT == 1 and "WAIT = 30 " in (HERE / "diamond.py").read_text(encoding="utf-8"))
print("FAILED: " + ", ".join(bad) if bad else "all passed")
sys.exit(1 if bad else 0)
