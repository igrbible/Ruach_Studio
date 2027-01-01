"""HERESY 3572 (the audit of 28.12.2026): an undo in the Librarian gives back what was, not the opposite act (A-15: a workspace deleted with its takes,
some spared; A-16: Hide; A-76: a pinned take taken out or moved); making a workspace that is there says so (A-85); and collection.json is written by one
thread at a time (R7: the first start's two threads wrote one .part, and one of them died). No engine, no network, folders of its own.
Run: .venv/bin/python lab/test_marks_undo_3572.py"""
import json, sys, tempfile, threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import backups  # noqa: E402
import collection as C  # noqa: E402

bad = []


def check(what, ok, more=""):
    print(("PASS  " if ok else "FAIL  ") + what + (f"  ({more})" if not ok and more != "" else ""))
    if not ok:
        bad.append(what)


T = Path(tempfile.mkdtemp(prefix="marks-undo-"))
KIT, OUT, CFG = T, T / "outputs", T / "user"
for n in "abcdef":
    (OUT / n).mkdir(parents=True)
    (OUT / n / "meta.json").write_text(json.dumps({"title": n, "seconds": 30, "created": 1}), encoding="utf-8")
    (OUT / n / "request.json").write_text("{}", encoding="utf-8")


def post(**body):
    return C.collection_post(CFG, OUT, body)


def marks():
    d = json.loads((CFG / "collection.json").read_text(encoding="utf-8"))
    return {k: (sorted(v) if isinstance(v, list) and all(isinstance(x, str) for x in v) and k != "playlist" else {x: sorted(y) if isinstance(y, list) and k == "workspaces" else y for x, y in v.items()} if isinstance(v, dict) else v)
            for k, v in d.items() if v not in ([], {})}


# ---- the workspace of the row: three takes, two of them elsewhere too, a section, an emoji, pins, a note, a place in the playlist and in an album
post(op="ws-create", workspace="Mine", emoji="\U0001F33F")
post(op="ws-create", workspace="Mine / Best", emoji="\U0001F525")
post(op="ws-add", workspace="Mine", names=["a", "b", "c"])
post(op="ws-add", workspace="Mine / Best", names=["c"])
post(op="ws-add", workspace="Other", names=["a", "b"])
post(op="ws-note", workspace="Mine", text="the note")
post(op="pin", place="Mine", on=True, names=["b", "a"])
post(op="playlist-add", workspace="Mine")
post(op="playlist-add", names=["d"], where="last")
post(op="album-create", album="One", names=["@ws:Mine", "e"])
post(op="lock", workspace="Other", what="tracks", on=False)
was = marks()

gone = C.trash_move(KIT, OUT, ["c"], CFG)
check("the trash says where each take lies", gone["moved"] == ["c"] and gone["lie"] == [{"day": gone["lie"][0]["day"], "name": "c"}], gone)
r = post(op="ws-delete", workspace="Mine", undo=True)
check("the workspace went with its section", r["workspaces"] == ["Other"] and bool(r.get("undo")), r["workspaces"])
r = post(op="undo", token=r["undo"])
C.trash_restore(KIT, OUT, gone["lie"], CFG)
check("A-15: the undo gives the workspace back whole: the spared takes, the section, both emoji, the pins in their order, the note, the playlist's and the album's entry", marks() == was,
      {k: (was.get(k), marks().get(k)) for k in set(was) | set(marks()) if was.get(k) != marks().get(k)})
try:
    post(op="undo", token="0" * 32)
    check("a token of nothing is refused", False)
except ValueError as e:
    check("a token of nothing is refused, said", "no longer be undone" in str(e), e)

# ---- a second of the same name in the day's trash: its undo brings back the one that went, not the older
(OUT / "f" / "mark").write_text("old", encoding="utf-8")
C.trash_move(KIT, OUT, ["f"], CFG)
(OUT / "f").mkdir()
(OUT / "f" / "meta.json").write_text('{"title": "f"}', encoding="utf-8")
(OUT / "f" / "mark").write_text("new", encoding="utf-8")
gone = C.trash_move(KIT, OUT, ["f"], CFG)
C.trash_restore(KIT, OUT, gone["lie"], CFG)
check("the trash's undo: of two of one name the one that went now comes back", (OUT / "f" / "mark").read_text(encoding="utf-8") == "new", gone["lie"])

# ---- A-16: hide
post(op="hide", names=["a"])
r = post(op="hide", names=["a", "b", "c"], undo=True)
r = post(op="undo", token=r["undo"])
check("A-16: the undo of Hide leaves hidden what was hidden before", marks()["hidden"] == ["a"], marks().get("hidden"))
r = post(op="hide", names=["a"], undo=True)
check("  an act that changed nothing has nothing to undo", r.get("undo") == "", r.get("undo"))
r = post(op="show", names=["a", "b"], undo=True)
post(op="undo", token=r["undo"])
check("  nor does the undo of Show hide what was not hidden", marks()["hidden"] == ["a"], marks().get("hidden"))
post(op="show", names=["a"])

# ---- A-76: a pinned take taken out, moved
for body in ({"op": "ws-remove", "workspace": "Mine", "tree": True, "names": ["a", "b"]}, {"op": "ws-move", "workspace": "Other", "from": "Mine", "tree": True, "names": ["a"]},
             {"op": "pin", "place": "Mine", "on": False, "names": ["b"]}, {"op": "ws-add", "workspace": "Quite new", "names": ["d"], "emoji": "\U0001F33F"}):
    was = marks()
    r = post(**body, undo=True)
    left = marks() != was
    post(op="undo", token=r["undo"])
    check(f"A-76: {body['op']} undone: the marks as they were, the pins and their order too", left and marks() == was,
          {k: (was.get(k), marks().get(k)) for k in set(was) | set(marks()) if was.get(k) != marks().get(k)})

# ---- the like, the fire and the gem of each (the page's other undos)
post(op="marks", names=["a"], rating=1, fire=True)
post(op="protect", names=["a"], on=True)
was = marks()
for body in ({"op": "marks", "names": ["a", "b"], "rating": -1, "fire": False, "gem": False}, {"op": "rate", "names": ["a", "b"], "value": 1}, {"op": "protect", "names": ["a", "b"], "on": True}):
    r = post(**body, undo=True)
    post(op="undo", token=r["undo"])
    check(f"  {body['op']} undone: each take's own back", marks() == was, marks())
post(op="protect", names=["a"], on=False)

# ---- what another hand did between the act and its undo stays
r = post(op="ws-delete", workspace="Mine", undo=True)
post(op="ws-add", workspace="Other", names=["e"])
post(op="note", names=["e"], text="written since")
post(op="ws-add", workspace="Mine", names=["f"])              # made again meanwhile
post(op="undo", token=r["undo"])
m = marks()
check("a take filed and a note written since the act outlive its undo", "e" in m["workspaces"]["Other"] and m["notes"]["e"] == "written since" and m["workspaces"]["Mine"] == ["a", "b", "c", "f"], m["workspaces"])
r = post(op="hide", names=["a", "b"], undo=True)
post(op="hide", names=["d"])
post(op="show", names=["b"])
post(op="undo", token=r["undo"])
check("  the hidden ones: the act's own shown, the later one's kept", marks()["hidden"] == ["d"], marks().get("hidden"))
r = post(op="ws-remove", workspace="Mine", names=["a"], undo=True)
post(op="freeze", workspace="Mine", on=True)
try:
    post(op="undo", token=r["undo"])
    check("a workspace frozen since is not reached into", False)
except ValueError as e:
    check("a workspace frozen since is not reached into, said", "frozen" in str(e), e)
post(op="freeze", workspace="Mine", on=False)
post(op="undo", token=r["undo"])
check("  and thawed, the same undo works", "a" in marks()["workspaces"]["Mine"])

# ---- A-85: a workspace that is there is not «made»
r = post(op="ws-create", workspace="Mine")
check("A-85: making a workspace that is there says so, and changes nothing", r.get("there") is True and marks()["workspaces"]["Mine"] == ["a", "b", "c", "f"], r.get("there"))
check("  a new one is made", post(op="ws-create", workspace="Yet another").get("there") is None)

# ---- R7: two threads and one file. The first read of a new install writes too (fresh_since), and wrote without the lock through one .part
errors = []


# every act of the marks answers, with «undo» and without; «It is fine» (voice-fine) kept a «was» of its own and fell on every press
acts = [dict(op="voice-fine", names=["a"]), dict(op="mark", names=["a"], mark="fire", on=True), dict(op="react", names=["a"], react="love"),
        dict(op="playlist-add", names=["a"]), dict(op="playlist-shuffle"), dict(op="ws-create", workspace="Rows"), dict(op="ws-note", workspace="Rows", text="n"), dict(op="ws-emoji", workspace="Rows", emoji="\U0001F33F"),
        dict(op="blind", workspace="Rows", on=True), dict(op="archive", workspace="Rows", on=True), dict(op="freeze", workspace="Rows", on=True), dict(op="freeze", workspace="Rows", on=False), dict(op="trash-days", days=14)]
for act in acts:
    try:
        plain = post(**act)
        first = "undo" not in plain
        again = post(**dict(act, undo=True))
        ok = first and isinstance(again.get("undo"), str)
    except Exception as e:  # noqa: BLE001
        ok, first = False, repr(e)
    check(f"  {act['op']} answers, asked with «undo» or not", ok, first)
src = (Path(C.__file__)).read_text(encoding="utf-8")
import ast  # noqa: E402
fn = next(x for x in ast.walk(ast.parse(src)) if isinstance(x, ast.FunctionDef) and x.name == "collection_post")
sets = [t.id for x in ast.walk(fn) if isinstance(x, ast.Assign) for t in x.targets if isinstance(t, ast.Name) and t.id == "undo_was"]
check("  no act takes the name of what is kept for the undo", len(sets) == 1, sets)


def many(fn, n=12):
    go = threading.Barrier(n)

    def one(i):
        go.wait()
        try:
            fn(i)
        except Exception as e:  # noqa: BLE001
            errors.append(repr(e))
    ts = [threading.Thread(target=one, args=(i,)) for i in range(n)]
    [t.start() for t in ts]
    [t.join(60) for t in ts]
    if any(t.is_alive() for t in ts):
        errors.append("a thread stands still")


for k in range(60):
    cfg = T / f"first{k}"
    many(lambda i, cfg=cfg: C.load(cfg))
check("R7: sixty first starts, twelve threads each: no read fails", not errors, f"{len(errors)}: {errors[:2]}")
errors.clear()
lost = 0
for k in range(25):
    cfg = T / f"write{k}"
    many(lambda i, cfg=cfg: C.collection_post(cfg, OUT, {"op": "note", "names": [f"t{i}"], "text": "x"}) if i % 3 else C.load(cfg))
    d = json.loads((cfg / "collection.json").read_text(encoding="utf-8"))
    lost += sum(1 for i in range(12) if i % 3 and f"t{i}" not in d["notes"])
check("  a first read among eight writers: nothing fails and no note is lost", not errors and not lost, f"{len(errors)} {errors[:2]} lost {lost}")
errors.clear()

# a broken file put back by the backups (their own write) while the others write
kit2 = T / "kit2"
cfg2 = kit2 / "user"
cfg2.mkdir(parents=True)
backups.setup(kit2, kit2 / "outputs")
C.collection_post(cfg2, OUT, {"op": "note", "names": ["kept"], "text": "from the snapshot"})
backups.snapshot("now")
(cfg2 / "collection.json").write_text('{"notes": {"x"', encoding="utf-8")
many(lambda i: backups.check_all() if i % 4 == 0 else C.collection_post(cfg2, OUT, {"op": "note", "names": [f"t{i}"], "text": "x"}))
d = json.loads((cfg2 / "collection.json").read_text(encoding="utf-8"))
check("  a broken file put back from a snapshot while others write: whole, the snapshot's and every later note there", not errors and "kept" in d["notes"] and all(f"t{i}" in d["notes"] for i in range(12) if i % 4), f"{errors[:2]} {sorted(d['notes'])}")

import shutil  # noqa: E402
shutil.rmtree(T, ignore_errors=True)
print(f"\n{len(bad)} failed" if bad else "\nall passed")
sys.exit(1 if bad else 0)
