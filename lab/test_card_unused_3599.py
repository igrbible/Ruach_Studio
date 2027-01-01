"""HERESY 3599 and 3602, the lab's halves: a card that answers beside the processor's packages (Windows), said by the job while it runs; a painter Windows'
memory and pagefile together would not hold. No card is touched, nothing runs.
    python3 lab/test_card_unused_3599.py"""
import contextlib
import importlib.util
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
os.environ.setdefault("CUDA_VISIBLE_DEVICES", "")
spec = importlib.util.spec_from_file_location("lab_under_test", HERE / "lab.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)
import artist  # noqa: E402
import winx  # noqa: E402

bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:500] + ")"))
    if not ok:
        bad.append(what)


class NT:                                             # os with another name, for the module that asks it
    def __init__(self, name):
        self.name = name

    def __getattr__(self, k):
        return getattr(os, k)


real_os, real_sees = lab.os, lab.torch_sees_cards
try:
    for name, sees, cards, want in (("nt", False, [{"compute": "8.6"}], True), ("nt", True, [{"compute": "8.6"}], False), ("nt", False, [{"compute": "6.1"}], False),
                                    ("nt", False, [], False), ("nt", False, [{"compute": ""}, {"compute": "12.0"}], True), ("posix", False, [{"compute": "8.6"}], False)):
        lab.os, lab.torch_sees_cards = NT(name), lambda s=sees: s
        check(f"{name}, torch {'on' if sees else 'not on'} the card, cards {cards}: {want}", lab.card_unused({"cards": cards}) is want)
    lab.os, lab.torch_sees_cards = NT("nt"), lambda: False
    check("cards that could not be read: nothing promised", lab.card_unused({"cards": None}) is False and lab.card_unused({}) is False)
    # HERESY 3603: the card as nvidia-smi really gives it, not one made up with the field the question wants
    real_smi = lab.machine._smi
    try:
        lab.machine._smi = lambda f: [("0", "8.6")] if f == "index,compute_cap" else [("0", "NVIDIA GeForce RTX 3090", "24576")]
        check("the card looked at by machine.cards(): its compute is there, so the word comes", lab.card_unused() is True)
        lab.machine._smi = lambda f: [("0", "6.1")] if f == "index,compute_cap" else [("0", "NVIDIA GeForce GTX 1080", "8192")]
        check("  a card too old for the packages: no word", lab.card_unused() is False)
    finally:
        lab.machine._smi = real_smi
    # the job says where it runs while it runs, and the activity's row passes it on
    lab.card_unused, lab.turn = (lambda state=None: True), lambda job: contextlib.nullcontext()
    job = {"kind": "stems", "started": 1.0}
    with lab.card_turn(job, 1, "stems", "x", "x", cpu=True) as gpu:
        lab.jobs["stems:x-3599"] = job
        row = next(r for r in lab.act_now() if r["key"] == "stems:x-3599")
    check("a split on the processor: its row says so, and that a card stands idle", gpu is None and row.get("where") == "processor" and row.get("packages") is True, row)
finally:
    lab.os, lab.torch_sees_cards = real_os, real_sees
    lab.jobs.pop("stems:x-3599", None)

real, name = winx.meminfo_mb, artist.os
try:
    artist.os = NT("nt")
    winx.meminfo_mb = lambda: (9000, 24 * 1024, 0, 100, int(9.5 * 1024))
    check("24 GB of RAM and a pagefile of 9.5: too little for 2512 Q4, with both numbers", artist.short_of_memory("qwen2512-q4") == {"need": 54, "have": 33.5}, artist.short_of_memory("qwen2512-q4"))
    check("  2.1 was not measured: nothing said", artist.short_of_memory("qwen21") is None)
    winx.meminfo_mb = lambda: (9000, 24 * 1024, 0, 100, int(34.5 * 1024))
    check("58.5 GB, which painted: nothing said", artist.short_of_memory("qwen2512-q4") is None)

    def none():
        raise OSError("not told")
    winx.meminfo_mb = none
    check("a memory that cannot be read: nothing said", artist.short_of_memory("qwen2512-q4") is None)
    artist.os, winx.meminfo_mb = NT("posix"), lambda: (0, 1024, 0, 0, 0)
    check("Linux: nothing said", artist.short_of_memory("qwen2512-q4") is None)
finally:
    winx.meminfo_mb, artist.os = real, name
print("all good" if not bad else f"{len(bad)} failed: {bad}")
sys.exit(bool(bad))
