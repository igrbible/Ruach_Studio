"""HERESY 3273: GET /trash says each take's workspaces, the ones it stood in when it went (its .places.json, 1996), so the Librarian sorts the trash
out by them; [] for one that stood in none, for a broken or foreign .places.json and for a take trashed before 1996. A restore still puts it back.
python3 lab/test_trash_triage_3273.py"""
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
    for n in ("a", "b", "c", "e", "f"):
        (out / n).mkdir()
        (out / n / "meta.json").write_text(json.dumps({"title": n.upper()}))
    m = collection.load(cfg)
    m["workspaces"] = {"Albums": ["a", "b"], "Albums/Second": ["a"], "🧪 Probes": ["b"]}
    collection.save(cfg, m)
    r = collection.trash_move(kit, out, ["a", "b", "c", "e", "f"], cfg)
    check("five takes to the trash", sorted(r["moved"]) == ["a", "b", "c", "e", "f"], r)
    day = next((kit / "trash").iterdir())
    (day / "e" / ".places.json").write_text("{not json")
    (day / "f" / ".places.json").write_text(json.dumps(["Albums"]))
    items = {i["name"]: i for i in collection.trash_list(kit, cfg)["items"]}
    check("  a: the two it stood in, a section by its path", items["a"]["workspaces"] == ["Albums", "Albums/Second"], items["a"])
    check("  b: its two, an emoji's name whole", items["b"]["workspaces"] == ["Albums", "🧪 Probes"], items["b"])
    check("  c: stood in none, so []", items["c"]["workspaces"] == [], items["c"])
    check("  e, f: a broken and a foreign .places.json read as [], the list still whole", items["e"]["workspaces"] == [] and items["f"]["workspaces"] == [] and len(items) == 5, items)
    check("  without the config dir: the workspaces said too (they are the take's own file)", {i["name"]: i["workspaces"] for i in collection.trash_list(kit)["items"]}["a"] == ["Albums", "Albums/Second"])
    (day / "c" / ".places.json").unlink(missing_ok=True)
    m2 = collection.load(cfg)
    m2["workspaces"] = {}
    collection.save(cfg, m2)
    back = collection.trash_restore(kit, out, [{"day": day.name, "name": "a"}], cfg)
    check("  a restore still puts a back where it stood, its workspaces made again", back["restored"] == ["a"] and sorted(collection.load(cfg)["workspaces"]) == ["Albums", "Albums/Second"], back)
    check("  and the list no longer holds it", "a" not in {i["name"] for i in collection.trash_list(kit, cfg)["items"]})

# the real trash on this machine, read only (skipped where there is none)
kit = HERE.parent
if (kit / "trash").is_dir():
    items = collection.trash_list(kit)["items"]
    ws = {}
    for i in items:
        for w in i["workspaces"] or [""]:
            ws[w] = ws.get(w, 0) + 1
    print(f"     the trash on this machine: {len(items)} takes, {sum(1 for i in items if i['workspaces'])} with workspaces, {len([w for w in ws if w])} workspaces, {ws.get('', 0)} in none")
    check("  the real trash read whole, each with a list", all(isinstance(i["workspaces"], list) for i in items))
print(f"{'FAIL' if fails else 'ok'}: {fails} failed")
sys.exit(1 if fails else 0)
