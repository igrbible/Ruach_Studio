"""HERESY 3328, the verifier's follow-up of 09.12.2026: the Trainer room (lab/training.py) refuses in words, before anything of a run is written,
to go on from a save that did not learn the v9 head's codes (a save from before 2.2.0 says none: the Trainer cached with the v4 head then), and to
start a run whose set still needs codes made while the v9 head or MERT-v2-FullSong is not here (an install from before 2.2.0 holds the v4 head
alone); a set whose every track holds its v9 codes starts without them. Engine → Models' card of the Trainer's base is here only with the v9 head,
so such an install is offered the fetch that brings it. A temporary kit, stand-ins for systemd and the GPU picker: nothing trains, nothing is fetched.
    .venv/bin/python lab/test_trainer_v9_room_3328.py"""
import json
import shutil
import struct
import sys
import tempfile
import types
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))
import paths  # noqa: E402
import training  # noqa: E402
import weights  # noqa: E402
from trainer import head_v9  # noqa: E402

ok = 0


def check(cond, what, detail=""):
    global ok
    if not cond:
        print("FAIL", what, detail)
        sys.exit(1)
    ok += 1
    print("PASS", what)


def st_file(path, meta):
    """a .safetensors file of a header alone: all head_v9 reads of it"""
    h = json.dumps({"__metadata__": meta}).encode()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(struct.pack("<Q", len(h)) + h)


class Done:
    def __init__(self, rc, out=""):
        self.returncode, self.stdout, self.stderr = rc, out, "stand-in: no unit started"


kit = Path(tempfile.mkdtemp())
P = training.paths(kit)
S = P["prepared"] / "set1"
(S / "_ruach_cache").mkdir(parents=True)
(S / "dataset.json").write_text(json.dumps({"tracks": [{"name": f"t{i}"} for i in range(2)]}), encoding="utf-8")
for s in ("001", "002"):
    (S / f"{s}.wav").write_bytes(b"")                   # the set's tracks by their names (the cache is what is asked here)
(P["models"] / "checkpoints").mkdir(parents=True, exist_ok=True)
(P["models"] / "checkpoints" / "yue2_3b_bf16.safetensors").write_bytes(b"x")
HEAD = P["head"] / head_v9.HEAD
MERT = paths.at(paths.MISC, kit) / "MERT-v2-FullSong" / "model.safetensors"
calls = []


def fake_run(cmd, **kw):
    calls.append(cmd)
    return Done(1) if cmd and cmd[0] == "systemd-run" else Done(0, "inactive")


real = (training.subprocess.run, training.shutil.which, training.threading.Thread)
training.subprocess.run = fake_run
training.shutil.which = lambda name: "/usr/bin/" + name           # systemd-run «here»: the stand-in above starts nothing
training.threading.Thread = lambda *a, **k: types.SimpleNamespace(start=lambda: None)


def start(name):
    """what train() says: «unit» when it went as far as starting the run's unit (the stand-in refuses it), else its refusal"""
    n = len(calls)
    try:
        training.train(kit, {"dataset": "set1", "name": name, "base": "YuE2-3B", "steps": 10}, lambda need, role: (1, 24000))
        return "started"
    except RuntimeError:
        return "unit" if any(c and c[0] == "systemd-run" for c in calls[n:]) else "runtime"
    except (ValueError, FileNotFoundError) as e:
        return f"{type(e).__name__}: {e}"


def written(name):
    d = P["runs"] / name
    return [f for f in ("config.json", "run.json") if (d / f).is_file()]


try:
    # ── the v9 head and MERT missing, the set's tracks without their codes: refused in words, nothing written ──
    said = start("new")
    check(said.startswith(f"FileNotFoundError: the Studio's trainer is missing the tokenizer's v9 head ({paths.ENGINE_TOKENIZERS}/{head_v9.TOKENIZER_DIR}/{head_v9.HEAD}) "
                          f"and MERT-v2-FullSong ({paths.MISC}/MERT-v2-FullSong), and 2 tracks of this set need their music codes made")
          and "Engine → Models → LoRA trainer's base brings them" in said,
          "an install without the v9 head nor MERT: the start refused, both named with their places, the tracks counted, where to fetch them", said)
    check(written("new") == [] and not any(c and c[0] == "systemd-run" for c in calls), "  nothing of the run written, no unit started", written("new"))
    # a v4 cache counts as a track waiting for its codes (it is made again with v9)
    st_file(S / "_ruach_cache" / "001_ruach.safetensors", {"latent_space_version": head_v9.VERSION})
    st_file(S / "_ruach_cache" / "002_ruach.safetensors", {"latent_space_version": "yue2_tokenizer-head-joint-v4"})
    said = start("new")
    check(said.startswith("FileNotFoundError:") and "and 1 track of this set needs its music codes made" in said, "  one v4 cache: that track waits for v9 codes, said", said)
    check(head_v9.uncoded(str(S), ["001", "002"]) == {"002": "yue2_tokenizer-head-joint-v4"}, "  uncoded(): the v4 one, not the v9 one")
    # every track holds its v9 codes: the run starts without the head (nothing to make)
    st_file(S / "_ruach_cache" / "002_ruach.safetensors", {"latent_space_version": head_v9.VERSION})
    check(start("new") == "unit" and written("new") == ["config.json", "run.json"], "a set whose every track holds v9 codes starts without the head: nothing to make")
    check(head_v9.uncoded(str(S), ["001", "002"], separated=True) == {"001": "missing", "002": "missing"},
          "  with the separation, a track without its stems' codes still waits for them")

    # ── going on: only from a save that learned the v9 head's codes ──
    out = P["runs"] / "old" / "output" / "old"
    for st in (10, 20):
        st_file(out / f"old_{st:09d}.safetensors", {"trainer": "ruach", "step": str(st)})
    said = start("old")
    check(said.startswith("ValueError: old does not go on: its save old_000000020.safetensors names no codes: it was trained before 2.2.0, on the codes "
                          "of the tokenizer's old v4 head") and "Start it under another name" in said,
          "a run whose last save is from before 2.2.0 (no codes said) is refused, why and what to do said", said)
    check(written("old") == [], "  nothing of it written: its run.json and config.json untouched", written("old"))
    st_file(out / "old_000000030.safetensors", {"trainer": "ruach", "step": "30", "codes": "yue2_tokenizer-head-joint-v4"})
    said = start("old")
    check("its save old_000000030.safetensors learned the codes of yue2_tokenizer-head-joint-v4" in said, "  its last save of the v4 head: refused by name", said)
    st_file(out / "old_000000040.safetensors", {"trainer": "ruach", "step": "40", "codes": head_v9.VERSION})
    check(training._last_save_file(P["runs"] / "old", "old").name == "old_000000040.safetensors" and training._last_save(P["runs"] / "old", "old") == 40,
          "  _last_save_file(): the file of _last_save's step")
    check(start("old") == "unit" and json.load(open(P["runs"] / "old" / "run.json"))["went_on_from"] == 40, "  its last save says v9: it goes on from it")

    # ── the head and MERT here: a set with a v4 cache starts (the run makes it again) ──
    st_file(S / "_ruach_cache" / "002_ruach.safetensors", {"latent_space_version": "yue2_tokenizer-head-joint-v4"})
    for f in (HEAD, MERT):
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(b"x")
    check(start("again") == "unit", "the v9 head and MERT here: a set with a v4 cache starts, the run makes it again")
finally:
    training.subprocess.run, training.shutil.which, training.threading.Thread = real
check(training.datasets(kit, with_runs=False)["own"]["head"] is True, "the room's own.head: the v9 head's file")

# ── Engine → Models: the Trainer's base is here only with the v9 head, so an install from before 2.2.0 is offered the fetch ──
e = next(x for x in weights.EXTRAS if x and x["name"] == "trainer")
check(weights.TRAINER_HEAD == paths.ENGINE_TOKENIZERS + "/" + head_v9.TOKENIZER_DIR + "/" + head_v9.HEAD
      and all(v["files"][-1] == weights.TRAINER_HEAD for v in e["variants"]), "every variant of the Trainer's base counts the v9 head among its files")
k2 = Path(tempfile.mkdtemp())
for rel in e["variants"][0]["files"][:2]:
    (k2 / rel).parent.mkdir(parents=True, exist_ok=True)
    (k2 / rel).write_bytes(b"x")
check(weights._here(k2, e["variants"][0]["files"]) is False, "  the base and MERT here, the v9 head not (an install from before 2.2.0): not here, the fetch offered")
(k2 / weights.TRAINER_HEAD).parent.mkdir(parents=True, exist_ok=True)
(k2 / weights.TRAINER_HEAD).write_bytes(b"x")
check(weights._here(k2, e["variants"][0]["files"]) is True, "  with the v9 head: here")
shutil.rmtree(kit, ignore_errors=True)
shutil.rmtree(k2, ignore_errors=True)
print(f"{ok} passed")
