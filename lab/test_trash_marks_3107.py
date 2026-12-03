"""HERESY 3107: GET /trash says each take's marks and note (read only): its like or dislike, 🔥, 💎, reaction and note from the marks it keeps while in
the trash (2866), ⭐ from its meta.json; without a config dir the older callers get the list as before, ⭐ beside it.
And the real trash on this machine, read only: the takes of trash/2026-11-23 with 💎 and 🔥 counted as the marks hold them.   python3 lab/test_trash_marks_3107.py"""
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import collection  # noqa: E402

fails = 0


def check(what, ok, said=""):
    global fails
    fails += not ok
    print(("PASS " if ok else "FAIL ") + what + ("" if ok else f"  ({said})"))


with tempfile.TemporaryDirectory() as d:
    kit = Path(d)
    out, cfg = kit / "outputs", kit / "user"
    out.mkdir()
    cfg.mkdir()
    for n, fav in (("a", True), ("b", False), ("c", False)):
        (out / n).mkdir()
        (out / n / "meta.json").write_text(json.dumps({"title": n.upper(), "favorite": fav}))
    m = collection.load(cfg)
    m["ratings"] = {"a": 1, "b": -1}
    m["fire"] = ["a"]
    m["gems"] = ["a", "c"]
    m["reacts"] = {"a": "love", "c": ["wow"], "b": "nonsense"}
    m["notes"] = {"b": "a line\nand another, long " + "x" * 300}
    collection.save(cfg, m)
    r = collection.trash_move(kit, out, ["a", "b", "c"], cfg)
    check("three takes to the trash", sorted(r["moved"]) == ["a", "b", "c"], r)
    items = {i["name"]: i for i in collection.trash_list(kit, cfg)["items"]}
    pick = lambda i: (i["rating"], i["fire"], i["gem"], i["react"], i["favorite"], len(i["note"]))   # noqa: E731
    check("  a: liked, 🔥, 💎, ❤️‍🔥, ⭐, no note", pick(items["a"]) == (1, True, True, "love", True, 0), items["a"])
    check("  b: disliked, no 🔥 💎, an unknown reaction said as none, its note whole", pick(items["b"]) == (-1, False, False, "", False, len(m["notes"]["b"])), items["b"])
    check("  c: 💎 and an older list's reaction read as its first", pick(items["c"]) == (0, False, True, "wow", False, 0), items["c"])
    plain = collection.trash_list(kit)["items"]
    check("  without the config dir: as before, ⭐ beside it", all("rating" not in i and "note" not in i and "favorite" in i for i in plain), plain)
    check("  reading wrote nothing: the marks as they were", collection.load(cfg)["notes"] == m["notes"] and collection.load(cfg)["gems"] == ["a", "c"])

# the real trash, read only (skipped where there is none)
kit = HERE.parent
day = kit / "trash" / "2026-11-23"
cfgs = [p for p in (kit / "user",) if (p / "collection.json").is_file()]
if day.is_dir() and cfgs:
    items = [i for i in collection.trash_list(kit, cfgs[0])["items"] if i["day"] == "2026-11-23"]
    n, g, f = len(items), sum(i["gem"] for i in items), sum(i["fire"] for i in items)
    print(f"     trash/2026-11-23 on this machine: {n} takes, {g} with 💎, {f} with 🔥, {sum(i['rating'] > 0 for i in items)} 👍, "
          f"{sum(i['rating'] < 0 for i in items)} 👎, {sum(i['favorite'] for i in items)} ⭐, {sum(bool(i['react']) for i in items)} reactions, {sum(bool(i['note']) for i in items)} notes")
    check("  the real trash/2026-11-23: 181 takes, 71 with 💎, 88 with 🔥 (the coordinator's count)", (n, g, f) == (181, 71, 88), (n, g, f))
else:
    print("     (no trash/2026-11-23 or user/collection.json here: the real count skipped)")
print(f"{'FAIL' if fails else 'ok'}: {fails} failed")
sys.exit(1 if fails else 0)
