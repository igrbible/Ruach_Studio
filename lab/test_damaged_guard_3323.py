"""HERESY 3323: the Trainer refuses a set while rows of it stand on the damaged-audio list, and refuses when a list it is told of is missing
or unreadable (an absent list is not an empty one); no list named, no check. python3 lab/test_damaged_guard_3323.py"""
import json, os, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import training  # noqa: E402

bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:200] + ")"))
    if not ok:
        bad.append(what)


def refused(what, exc, fn):
    try:
        got = fn()
        check(what, False, f"taken: {got}")
    except exc as e:
        check(what, True)
        return str(e)
    except Exception as e:                              # noqa: BLE001
        check(what, False, f"{type(e).__name__}: {e}")
    return ""


os.environ.pop(training.DAMAGED_ENV, None)
kit = Path(tempfile.mkdtemp())
S = kit / "datasets" / "prepared" / "S"
S.mkdir(parents=True)
rows = [{"stem": "ia-aaa", "source": "ia", "seconds": 100}, {"stem": "ia-bbb", "source": "ia", "seconds": 120}]
(S / "dataset.json").write_text(json.dumps({"tracks": rows}), encoding="utf-8")
check("no list named anywhere: no check, as before", training.damaged_guard(kit, S) is None)
BL = kit / "datasets" / "blocklist"
BL.mkdir()
msg = refused("the kit's blocklist folder without its list: refused, not read as empty", FileNotFoundError, lambda: training.damaged_guard(kit, S))
check("  the refusal names the missing file", "damaged-audio.jsonl" in msg, msg)
L = BL / "damaged-audio.jsonl"
L.write_text("# header\n" + json.dumps({"sha256": "x", "stems": ["ia-zzz"]}) + "\n", encoding="utf-8")
check("a list without the set's stems: the rows checked", training.damaged_guard(kit, S) == 2, training.damaged_guard(kit, S))
L.write_text(json.dumps({"sha256": "x", "stems": ["ia-bbb", "mtg-1"]}) + "\n", encoding="utf-8")
msg = refused("a row of the set on the list: refused", ValueError, lambda: training.damaged_guard(kit, S))
check("  the refusal counts the rows and names the first", "1 of 2 rows" in msg and "ia-bbb" in msg, msg)
L.write_text(json.dumps({"stems": ["ia-zzz"]}) + "\n{not json\n", encoding="utf-8")
refused("an unreadable line in the list: refused", ValueError, lambda: training.damaged_guard(kit, S))
L.unlink()
BL.rmdir()
os.environ[training.DAMAGED_ENV] = str(kit / "elsewhere.jsonl")
refused("RUACH_DAMAGED_AUDIO_LIST naming a missing file: refused", FileNotFoundError, lambda: training.damaged_guard(kit, S))
(kit / "elsewhere.jsonl").write_text(json.dumps({"stems": ["ia-aaa"]}) + "\n", encoding="utf-8")
refused("  the file it names, with a row of the set: refused", ValueError, lambda: training.damaged_guard(kit, S))
os.environ.pop(training.DAMAGED_ENV)
(S / "dataset.json").write_text(json.dumps({"tracks": rows, "damaged_purge": [{"day": "2026-12-08", "list": str(kit / "gone.jsonl")}]}), encoding="utf-8")
refused("a set purged by a list that is gone since: refused", FileNotFoundError, lambda: training.damaged_guard(kit, S))
V = kit / "datasets" / "prepared" / "V"
V.mkdir()
(V / "dataset.json").write_text(json.dumps({"tracks": [{"stem": "01"}, {"stem": "02"}], "damaged_audio_list": str(kit / "own.jsonl")}), encoding="utf-8")
(kit / "own.jsonl").write_text(json.dumps({"stems": ["V/02"]}) + "\n" + json.dumps({"stems": ["01"]}) + "\n", encoding="utf-8")
msg = refused("a set without sources matched by SET/stem too (a voice set's stems are its own)", ValueError, lambda: training.damaged_guard(kit, V))
check("  both rows found", "2 of 2 rows" in msg, msg)
(V / "dataset.json").write_text("{broken", encoding="utf-8")
check("a broken manifest is left to train()'s own words", training.damaged_guard(kit, V) is None)
src = (Path(training.__file__).read_text(encoding="utf-8"))
check("train() calls the guard on the set before any run is written", "damaged_guard(kit, _safe_dir(P[\"prepared\"], dataset))" in src)
print("test_damaged_guard_3323: " + ("all passed" if not bad else f"{len(bad)} FAILED"))
sys.exit(1 if bad else 0)
