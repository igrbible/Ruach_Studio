"""HERESY 3353 (fixou5576, igrbible/Ruach_Studio discussion #30, 09.12.2026; Viktor 09.12.2026 ~16:40: «Внедряй патч француза в Тренер.») and 3354
(the verifier of 3353): the room the Trainer asks of a card before a run follows the base and the LoRA ranks, in place of one 20 000 MiB for every run.
The 3B's floor is 5 % over the run's OWN room measured on fixou5576's card (13 915 MiB on the card less the 1 303 his desktop held at the least: the
guard compares a need with the memory free, the desktop already off it), so his RTX 5070 Ti (16 303 MiB, 14 892 free) starts the page's rank 16 and its
default rank 32, bf16 and int8 alike; a card that holds 20 000 MiB is still asked that much (the room songs of minutes need, as every card was asked
before 3353); the 4.6B never asks less than its 20 000; a card named and the picker ask the same; a card too small in all is said so before the picker
unloads anything, not as busy; a busy refusal says what it needs and why; a run asked its floor on a smaller card says so in its own log and run.json.
The cards are faked (gpu_guard.snapshot), no unit starts, no card is touched.
    .venv/bin/python lab/test_train_threshold_3353.py"""
import importlib.util
import json
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
os.environ.setdefault("CUDA_VISIBLE_DEVICES", "")
import training  # noqa: E402   this folder's, before lab.py puts its own folder first (the negative control runs a copy of HEAD's here)
import cards_busy  # noqa: E402
import gpu_guard  # noqa: E402
import gpu_roles  # noqa: E402
from trainer import head_v9  # noqa: E402
spec_ = importlib.util.spec_from_file_location("lab_under_test", HERE / "lab.py")
lab = importlib.util.module_from_spec(spec_)
spec_.loader.exec_module(lab)

bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:500] + ")"))
    if not ok:
        bad.append(what)


class Done:
    def __init__(self, rc, out=""):
        self.returncode, self.stdout, self.stderr = rc, out, "stand-in: no unit started"


training.subprocess.run = lambda cmd, **kw: Done(1) if cmd and cmd[0] == "systemd-run" else Done(0, "inactive")
training.shutil.which = lambda name: "/usr/bin/" + name
training.damaged_guard = lambda kit, d: None
head_v9.uncoded = lambda *a, **k: []                       # the set's codes as made (3328's own test says the rest)
kit = Path(tempfile.mkdtemp(prefix="threshold-3353-"))
P = training.paths(kit)
ck = P["models"] / "checkpoints"
ck.mkdir(parents=True)
for f in ("yue2_3b_bf16.safetensors", "yue2_3b_int8_convrot.safetensors", "yue2_rs_ftw_4.6b_bf16.safetensors"):
    (ck / f).write_bytes(b"x")
(P["prepared"] / "set1").mkdir(parents=True)
(P["prepared"] / "set1" / "dataset.json").write_text(json.dumps({"tracks": [{"stem": "000", "seconds": 150.0}, {"stem": "001", "seconds": 420.0}]}),
                                                     encoding="utf-8")

CARDS = {"now": []}


def card(i, total, free, limit=None):
    room = max(0, free - (total - limit)) if limit else free
    return {"index": i, "total_mb": total, "free_mb": free, "limit_mb": limit, "room_mb": room, "share": round(free / total, 3), "foreign": [], "ok": True, "why": ""}


gpu_guard.snapshot = lambda root=None: [dict(c) for c in CARDS["now"]]
gpu_guard.YIELDERS.clear()
gpu_roles.load = lambda kit_, cards=None: {"studio": 0, "train": [c["index"] for c in CARDS["now"]], "jobs": [c["index"] for c in CARDS["now"]], "limits": {}}
training.gpus = lambda: [{"index": c["index"], "name": "card", "total_mb": c["total_mb"], "free_mb": c["free_mb"]} for c in CARDS["now"]]
UNLOADS = []
lab.engine_unload = lambda why: UNLOADS.append(why) and 0  # the picker's «the idle engine's models make room» (HERESY 1297), counted, nothing unloaded
cards_busy.gpu_apps = lambda: []
FIXOU = [card(0, 16303, 14892)]                            # fixou5576's RTX 5070 Ti: 16 303 MiB, 14 892 free under his WSL2 desktop, no limit
BIG = [card(0, 24576, 24000)]                              # a free 24 GB card

ASKED = []


def spy(need, role="jobs"):
    ASKED.append((need, role))
    return 0, 24000


def run(spec, picker=spy, more=None):
    """(the error or None, run.json or None): the stand-in systemd-run refuses after the run is written, which is the run started as far as this test goes"""
    name = spec["name"]
    try:
        training.train(kit, dict({"dataset": "set1", "steps": 4, "kind": "voice"}, **spec), picker, more)
        err = None
    except RuntimeError as e:
        err = None if "systemd-run" in str(e) else e
    except (ValueError, FileNotFoundError) as e:
        err = e
    d = P["runs"] / name
    meta = json.loads((d / "run.json").read_text(encoding="utf-8")) if (d / "run.json").is_file() else None
    return err, meta


def log_of(name):
    f = P["runs"] / name / "train.log"
    return f.read_text(encoding="utf-8") if f.is_file() else ""


def picker(need, role="train"):
    lab.unclaim()                                         # each start its own claim, as each request of the lab has its own thread
    return lab.free_gpu(need, role)


def floor(base, ar, nar, cards=1):
    """the run's floor; before 3354 there was none apart from the one ask"""
    f = getattr(training, "train_floor", None) or getattr(training, "train_need", None) or (lambda *a: (20000, ""))
    return f(base, ar, nar, cards)


def need_on(base, ar, nar, cards, room):
    """the ask by what the largest card holds; before 3354 train_need took no room"""
    try:
        return training.train_need(base, ar, nar, cards, room)
    except (TypeError, AttributeError) as e:
        return None, repr(e)


# ---- 1. the floor: the base and the ranks, never the quant (before 3353 there was none: one 20 000 for every run)
f3, w3 = floor("YuE2-3B", 8, 16)
check("3354: the 3B's floor at rank 8 · 16 is 5 % over the run's own 12 612 MiB (fixou5576's 13 915 less the 1 303 his desktop held at the least): 13 243,"
      " said so", f3 == 13243 and "12612 MiB measured" in w3 and "fixou5576" in w3 and "desktop's share not counted" in w3 and "5 % over it" in w3, (f3, w3))
check("3354: at the page's default rank 32 (16 · 32): (12 612 + 16 MiB × 24 ranks) × 1.05 = 13 646, under the 14 800 … 15 000 his card had free",
      floor("YuE2-3B", 16, 32)[0] == 13646, floor("YuE2-3B", 16, 32))
check("the 3B by any of its names (none, YuE2-3B, a merge, a folded file) takes the same",
      len({floor(b, 8, 16)[0] for b in ("", "YuE2-3B", "RS-TW-2.0x0.75", "yue2_3b_RS-FW-e002.4-m0.75-s0.75_bf16.safetensors", "yue2_3b_bf16.safetensors")}) == 1)
check("3354: the 3B at r192 · r384 (HERESY 1669: 21.1 GB in torch on one 3090) takes 22 517 and still fits a 24 GB card",
      floor("YuE2-3B", 192, 384)[0] == 22517, floor("YuE2-3B", 192, 384))
n46 = [floor("YuE2-RS-FTW-4.6B", max(4, r // 2), r)[0] for r in range(4, 33)]
check("the 4.6B never takes less than its 20 000 (page ranks 4 … 32), and exactly 20 000 at its default rank 32", min(n46) == 20000 and n46[-1] == 20000, n46)
check("the 4.6B above rank 16 · 32 takes more: at 32 · 64, 20 000 + 48 ranks × 16 × 38/28 MiB × 1.05 = 21 095", floor("YuE2-RS-FTW-4.6B", 32, 64)[0] == 21095,
      floor("YuE2-RS-FTW-4.6B", 32, 64))
check("a base never measured (a plugin's, a file of another layout) takes the 20 000 of before", floor("plugin:x:y", 8, 16)[0] == 20000
      and floor("someone_else.safetensors", 8, 16)[0] == 20000)
check("a run on two cards takes at least 20 000 of each, as before", floor("YuE2-3B", 8, 16, 2)[0] == 20000)

# ---- 2. 3354: the ask by what the largest card it may take holds: the songs' room on a card that holds it, the floor on a smaller one
n, w = need_on("YuE2-3B", 16, 32, 1, 24576)
check("3354: a card that holds 20 000 in all asks the 3B at rank 32 for 20 000, the room songs of minutes need, said (as every card was asked before 3353)",
      n == 20000 and "songs of minutes" in w and "17.2 GB" in w, (n, w))
check("3354: a card smaller than that (fixou5576's 16 303): the floor, 13 646", need_on("YuE2-3B", 16, 32, 1, 16303)[0] == 13646, need_on("YuE2-3B", 16, 32, 1, 16303))
check("3354: the cards not known: the larger ask, 20 000, as before", need_on("YuE2-3B", 16, 32, 1, None)[0] == 20000, need_on("YuE2-3B", 16, 32, 1, None))
check("3354: above the songs' room the floor rules: r192 · r384 on a 24 GB card asks 22 517", need_on("YuE2-3B", 192, 384, 1, 24576)[0] == 22517,
      need_on("YuE2-3B", 192, 384, 1, 24576))

# ---- 3. what train() asks of the picker: the ranks the trainer will use, the base the run trains on, bf16 and int8 alike, by the card it may take
CARDS["now"] = BIG
ASKED.clear()
run({"name": "big-r16-int8", "base": "YuE2-3B", "quant": "int8", "rank": 16})
run({"name": "big-r16-bf16", "base": "YuE2-3B", "quant": "bf16", "rank": 16})
check("3354: on a 24 GB card YuE2-3B at rank 16 asks the picker 20 000 MiB (the songs' room), int8 and bf16 alike", ASKED == [(20000, "train")] * 2, ASKED)
CARDS["now"] = FIXOU
ASKED.clear()
run({"name": "fx-r16-int8", "base": "YuE2-3B", "quant": "int8", "rank": 16})
run({"name": "fx-r16-bf16", "base": "YuE2-3B", "quant": "bf16", "rank": 16})
check("3354: on fixou5576's card the same run asks its floor, 13 243 MiB, int8 and bf16 alike (int8 is unpacked to bf16 before the model goes to the card)",
      ASKED == [(13243, "train")] * 2, ASKED)
CARDS["now"] = BIG
ASKED.clear()
run({"name": "r32-46", "base": "YuE2-RS-FTW-4.6B", "rank": 32})
run({"name": "r16-46", "base": "YuE2-RS-FTW-4.6B", "rank": 16})
run({"name": "r32-default", "rank": 32})                    # no base named: the 4.6B, the Trainer's default
check("the 4.6B, named or the default, asks 20 000 at rank 32 and at rank 16", ASKED == [(20000, "train")] * 3, ASKED)
ASKED.clear()
MORE = []
CARDS["now"] = [card(0, 24576, 24000), card(1, 24576, 24000)]
run({"name": "two-cards", "base": "YuE2-3B", "rank": 16, "cards": 2}, more=lambda need, exclude=(), most=1, role="jobs": MORE.append(need) or [1])
check("two cards: each asked 20 000, the first by the picker, the other by more_cards", ASKED == [(20000, "train")] and MORE == [20000], (ASKED, MORE))

# ---- 4. fixou5576's card, by the card named and by the lab's picker: the 3B starts at rank 16 and at the page's default rank 32 (the verifier of 3353)
CARDS["now"] = FIXOU
UNLOADS.clear()
e1, m1 = run({"name": "fixou-named", "base": "YuE2-3B", "quant": "int8", "rank": 16, "gpu": "0"})
e2, m2 = run({"name": "fixou-picked", "base": "YuE2-3B", "quant": "int8", "rank": 16}, picker)
check("his card named (GPU 0): the 3B at rank 16 starts (13 243 of 14 892 free)", e1 is None and m1 and m1["gpu"] == 0, e1)
check("his card by the lab's picker (lab.free_gpu, the guard's pick): the 3B at rank 16 starts on GPU0", e2 is None and m2 and m2["gpu"] == 0, e2)
e5, m5 = run({"name": "fixou-r32-named", "base": "YuE2-3B", "rank": 32, "gpu": "0"})
e6, m6 = run({"name": "fixou-r32-picked", "base": "YuE2-3B", "rank": 32}, picker)
check("3354: his card named: the 3B at the page's default rank 32 starts (13 646 of 14 892 free; 3353 asked 15 014 and called it busy)",
      e5 is None and m5 and m5["gpu"] == 0, repr(e5))
check("3354: his card by the picker: the 3B at rank 32 starts on GPU0, and nothing was unloaded for it", e6 is None and m6 and m6["gpu"] == 0 and not UNLOADS,
      (repr(e6), UNLOADS))
check("3354: run.json keeps what the start asked and why (fixou5576's point 2: the estimate in the telemetry)",
      bool(m6) and m6.get("vram_ask_mb") == 13646 and "12612 MiB measured" in str(m6.get("vram_ask")), m6 and {k: m6.get(k) for k in ("vram_ask_mb", "vram_ask")})
lg = log_of("fixou-r32-picked")
check("3354: the run's own log says it first: the card's 16 303 MiB under the songs' 20 000, the floor asked, the set's longest track, how long a song fits"
      " (3491) and the AR cap", lg.startswith("[lab] GPU0 holds 16303 MiB in all, under the 20000 MiB") and "asked its floor, 13646 MiB" in lg
      and "The set's longest track: 7.0 min." in lg and "takes in whole a song of about 14 min on YuE2-3B; the longest of the set is 7.0 min. Every song is heard whole." in lg and "AR cap, tokens" in lg, lg[:400])

# ---- 5. the 4.6B on his card: refused by both, as a card too small in all, never as busy, and before the picker unloads anything (the verifier of 3353)
UNLOADS.clear()
e3, m3 = run({"name": "fixou-46-named", "base": "YuE2-RS-FTW-4.6B", "rank": 32, "gpu": "0"})
e4, m4 = run({"name": "fixou-46-picked", "base": "YuE2-RS-FTW-4.6B", "rank": 32}, picker)
for what, e, m in (("named", e3, m3), ("picked", e4, m4)):
    s = str(e)
    check(f"the 4.6B on his card ({what}): refused before anything is written, a ValueError (no «cards are busy» dialog), not a CardsBusy",
          isinstance(e, ValueError) and not isinstance(e, cards_busy.CardsBusy) and m is None, repr(e))
    check(f"  ({what}) its words: what it takes and why, the card's whole memory, that no waiting makes the room, and the 3B's floor at the same ranks",
          "takes 20000 MiB of one card at the least" in s and "the 4.6B's 20000 MiB" in s and "GPU0, holds 16303 MiB in all" in s
          and "no waiting and no unloading" in s and "On the base YuE2-3B the same ranks take 13646 MiB." in s, s)
check("3354: the picker never asked the engine to unload its models for a run its card cannot hold (3353 did, HERESY 1297, then refused)", UNLOADS == [], UNLOADS)

# ---- 6. 3354: a 24 GB card keeps the songs' room: 16 000 free is busy for the 3B at rank 32 (3353 started it there), said with what and why, by both
CARDS["now"] = [card(0, 24576, 16000)]
e7, m7 = run({"name": "busy24-r32-named", "base": "YuE2-3B", "rank": 32, "gpu": "0"})
e8, m8 = run({"name": "busy24-r32-picked", "base": "YuE2-3B", "rank": 32}, picker)
check("3354: a 24 GB card with 16 000 free, named: refused with the guard's words, the 20 000 and why (the songs' room)",
      isinstance(e7, ValueError) and "GPU0 has 16000 MiB free; this needs 20000" in str(e7) and "songs of minutes" in str(e7) and m7 is None, repr(e7))
check("3354: the same card by the picker: a CardsBusy (the 409 and its dialog), its need 20 000, its words saying what and why",
      isinstance(e8, cards_busy.CardsBusy) and e8.need == 20000 and "takes 13646 MiB of one card at the least" in str(e8) and "songs of minutes" in str(e8), repr(e8))
CARDS["now"] = BIG
e9, m9 = run({"name": "free24-r32", "base": "YuE2-3B", "rank": 32}, picker)
check("3354: a free 24 GB card starts it, asked 20 000, and its log carries no note of a small card", e9 is None and m9 and m9.get("vram_ask_mb") == 20000
      and "MiB in all, under" not in log_of("free24-r32") and "Every song is heard whole." in log_of("free24-r32"), (repr(e9), m9 and m9.get("vram_ask_mb"), log_of("free24-r32")[:200]))

# ---- 7. a card with a VRAM limit: its limit is what it holds in all
CARDS["now"] = [card(0, 24576, 24000, limit=14336)]
e10, _m = run({"name": "limited-46", "base": "YuE2-RS-FTW-4.6B", "rank": 32}, picker)
check("a 24 GB card limited to 14 336 MiB: the 4.6B refused as too small under its limit", isinstance(e10, ValueError) and "holds 14336 MiB in all under its VRAM limit" in str(e10),
      e10)
e11, m11 = run({"name": "limited-3b-r32", "base": "YuE2-3B", "rank": 32}, picker)
check("3354: the same card starts the 3B at rank 32 on its floor (13 646 of the 13 760 free under its limit)", e11 is None and m11 and m11.get("vram_ask_mb") == 13646,
      (repr(e11), m11 and m11.get("vram_ask_mb")))
CARDS["now"] = BIG
e12, m12 = run({"name": "big-46-named", "base": "YuE2-RS-FTW-4.6B", "rank": 32, "gpu": "0"})
e13, m13 = run({"name": "big-46-picked", "base": "YuE2-RS-FTW-4.6B", "rank": 32}, picker)
check("a free 24 GB card: the 4.6B at rank 32 starts by both ways", e12 is None and e13 is None and m12 and m13, (e12, e13))
CARDS["now"] = [card(0, 24576, 9000)]
e14, _m = run({"name": "busy-46", "base": "YuE2-RS-FTW-4.6B", "rank": 32}, picker)
check("a 24 GB card with 9 000 free: busy, not too small (the 4.6B fits it in all)", isinstance(e14, cards_busy.CardsBusy) and e14.need == 20000, repr(e14))

# ---- 8. 3354: two 16 GB cards for one run: each must take 20 000 (DDP measured on 24 GB alone), so too small, said with what one card takes
CARDS["now"] = [card(0, 16303, 14892), card(1, 16303, 14892)]
UNLOADS.clear()
e15, m15 = run({"name": "two-small", "base": "YuE2-3B", "rank": 32, "cards": 2}, picker, more=lambda need, exclude=(), most=1, role="jobs": [1])
check("3354: two 16 GB cards for the 3B at rank 32: too small (20 000 each), a ValueError before the picker, saying what one card takes",
      isinstance(e15, ValueError) and not isinstance(e15, cards_busy.CardsBusy) and "on 2 cards 20000 MiB each" in str(e15)
      and "On one card the same run takes 13646 MiB." in str(e15) and not UNLOADS and m15 is None, (repr(e15), UNLOADS))

# ---- 9. HERESY 3497: a card named that a helper of the Studio holds: the log counts the room after the helper left, not before it (it said «about 0 min»)
CARDS["now"] = [card(0, 24576, 11000)]
gpu_guard.register_yielder(lambda: {0: 13000}, lambda i: CARDS.update(now=[card(0, 24576, 24000)]) or True)
e16, _m = run({"name": "helper-left", "base": "YuE2-RS-FTW-4.6B", "rank": 32, "gpu": "0"})
gpu_guard.YIELDERS.clear()
check("3497: a helper left the card named: the log's longest song is by the room there is now", e16 is None and log_of("helper-left").startswith("[lab] This card takes in whole a song of about 16 min"),
      (repr(e16), log_of("helper-left")[:200]))

print("test_train_threshold_3353: " + ("all passed" if not bad else f"{len(bad)} FAILED"))
sys.exit(1 if bad else 0)
