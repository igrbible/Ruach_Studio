"""HERESY 3074: the Refiner's batch passes the card choice (hw) to its ways as a single way does since 3020's review, and a way refused by busy cards
carries its offer. The ways are faked (no step runs, no card touched): a batch sent with hw gives it to every way; a batch without it, its first way
refused (the cards busy), stops there: the refused way's item carries the offer, the takes after it are skipped («cards»), the batch keeps the offer
and what is left (the refused take first) for the page's one question; POST /chain/batch/again {hw} runs what is left, the same way as sent, with the
choice; a refusal after a way that was done leaves that one out; again refused with nothing left, a wrong hw, or a batch running.
    python3 lab/test_chain_batch_hw_3074.py"""
import importlib.util
import json
import os
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
os.environ.setdefault("CUDA_VISIBLE_DEVICES", "")
spec = importlib.util.spec_from_file_location("lab_under_test", HERE / "lab.py")
lab = importlib.util.module_from_spec(spec)
_reader = sys.modules.get("reader")
sys.modules["reader"] = None                           # the lab imported without its Reader: its setup never points the Reader at the real kit
try:
    spec.loader.exec_module(lab)
finally:
    if _reader is not None:
        sys.modules["reader"] = _reader
    else:
        sys.modules.pop("reader", None)

bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:500] + ")"))
    if not ok:
        bad.append(what)


TMP = Path(tempfile.mkdtemp(prefix="batch-hw-3074-"))
lab.OUTPUTS = TMP
lab.ACT_FILE = TMP / "lab-activity.jsonl"
lab.ACT["lines"].clear()
for n in ("t1", "t2", "t3"):
    (TMP / n).mkdir()
    (TMP / n / "request.json").write_text("{}", encoding="utf-8")
lab.chain_plan.steps = lambda one: [{"step": "stems"}]   # the way is checked by chain_plan in earnest elsewhere; here only what goes to each way
lab.BATCH_LOOK_S = 0.02
BUSY = {"kind": "stems", "need": 8000, "holders": [{"kind": "training", "who": "FTW-test", "gpus": [0, 1, 2], "mb": 67112}],
        "choices": [{"way": "cpu", "seconds": 3120, "slower": 14.8, "runs": 2}, {"way": "wait"}]}
SENT = []
MODE = {"refuse": set()}


def chain_async(name, spec):
    """the way faked: refused by busy cards when no choice was made (its job failed with the stems' offer), else done"""
    SENT.append((name, dict(spec)))
    if name in MODE["refuse"] and not spec.get("hw"):
        lab.CHAINS[name] = {"status": "failed", "error": "stems: no card can take this now (it needs 8000 MB) · held by the training “FTW-test”", "busy": BUSY}
    else:
        lab.CHAINS[name] = {"status": "done", "final": f"derived/remaster-{name}/x.wav"}
    return dict(lab.CHAINS[name], name=name)


lab.chain_async = chain_async


def wait_batch(s=10):
    t0 = time.time()
    while time.time() - t0 < s and lab.BATCH.get("status") == "running":
        time.sleep(0.02)
    return dict(lab.BATCH)


WAY = {"stems": True, "stems_mode": "four", "remaster": {"preset": "x"}, "profile": "classic"}
b = lab.batch_async(dict(WAY, names=["t1", "t2", "t3"], hw="wait"))
b = wait_batch()
check("a batch sent with hw=wait: every way gets it, as a single way does; the batch says its choice and is done",
      b.get("status") == "done" and b.get("hw") == "wait" and [n for n, _s in SENT] == ["t1", "t2", "t3"] and all(s.get("hw") == "wait" for _n, s in SENT) and
      all(s.get("stems_mode") == "four" and s.get("profile") == "classic" and "names" not in s for _n, s in SENT), (b, SENT))
SENT.clear()
lab.batch_async(dict(WAY, names=["t1", "t2"], hw="gpu"))
b = wait_batch()
check("  a choice that is not one (hw=gpu): none passed (the ways ask as before)", b.get("hw") == "" and all(not s.get("hw") for _n, s in SENT), SENT)

SENT.clear()
MODE["refuse"] = {"t1", "t2", "t3"}
lab.batch_async(dict(WAY, names=["t1", "t2", "t3"]))
b = wait_batch()
it = b.get("items") or []
check("the cards busy, no choice made: the first way refused carries its offer (the item's busy, as a single way's), the batch stops there",
      b.get("status") == "stopped" and it[0].get("status") == "failed" and it[0].get("busy") == BUSY and [n for n, _s in SENT] == ["t1"], (b, SENT))
check("  the takes after it skipped for the cards (not failed one by one), the batch keeps the offer and what is left, the refused one first",
      [x.get("status") for x in it[1:]] == ["skipped", "skipped"] and all(x.get("why") == "cards" for x in it[1:]) and b.get("busy") == BUSY and
      b.get("left") == ["t1", "t2", "t3"], b)
SENT.clear()
b2 = lab.batch_again({"hw": "cpu"})
b2 = wait_batch()
check("POST /chain/batch/again {hw: cpu}: what was left runs as a batch of its own, the same way as sent, every way with the choice; done",
      b2.get("status") == "done" and b2.get("hw") == "cpu" and [n for n, _s in SENT] == ["t1", "t2", "t3"] and
      all(s.get("hw") == "cpu" and s.get("stems_mode") == "four" and s.get("remaster") == {"preset": "x"} for _n, s in SENT) and
      not b2.get("busy") and not b2.get("left"), (b2, SENT))
try:
    lab.batch_again({"hw": "cpu"})
    r1 = False
except ValueError as e:
    r1 = "no batch waits" in str(e)
check("  asked again after it ran: refused, nothing is left", r1)

SENT.clear()
MODE["refuse"] = {"t2", "t3"}
lab.batch_async(dict(WAY, names=["t1", "t2", "t3"]))
b = wait_batch()
check("a refusal after a way that was done: that one stays done and is not left; the refused and the one after it are",
      [x.get("status") for x in b["items"]] == ["done", "failed", "skipped"] and b.get("left") == ["t2", "t3"] and b["items"][1].get("busy") == BUSY, b)
try:
    lab.batch_again({"hw": "gpu"})
    r2 = False
except ValueError as e:
    r2 = "cpu or wait" in str(e)
lab.BATCH["status"] = "running"
try:
    lab.batch_again({"hw": "wait"})
    r3 = False
except ValueError as e:
    r3 = "runs now" in str(e)
lab.BATCH["status"] = "stopped"
SENT.clear()
lab.batch_again({"hw": "wait"})
b = wait_batch()
check("  refused: a choice that is not one, a batch running; then hw=wait runs the two left, each way waiting for a card as chosen",
      r2 and r3 and b.get("status") == "done" and [(n, s.get("hw")) for n, s in SENT] == [("t2", "wait"), ("t3", "wait")], (r2, r3, b, SENT))

SENT.clear()
MODE["refuse"] = set()
lab.chain_async = lambda name, spec: (_ for _ in ()).throw(RuntimeError("t1 is not a take here"))   # a way that fails otherwise: as before, the rest go on
lab.batch_async(dict(WAY, names=["t1", "t2"]))
b = wait_batch()
check("a way failing for another reason: as before, said on its take, the rest go on, no offer, nothing left",
      [x.get("status") for x in b["items"]] == ["failed", "failed"] and b.get("status") == "done" and not b.get("busy") and not b.get("left"), b)
print("test_chain_batch_hw_3074:", "FAILED " + ", ".join(bad) if bad else "all passed")
sys.exit(1 if bad else 0)
