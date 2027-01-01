#!/usr/bin/env python3
"""HERESY 3485: lab/restore.py on two studios of its own in a temporary folder (never this Studio's folders): an old one brought into a new one. The look
(counts, room, marks), the copy (new, here already, the same name with another sound, the Trash), the merge of the marks (what is here wins), the family
and the files made from a song, links, a stop, a full disk, a second run, an old folder with no marks, a crash's broken files, the Studio's own folder refused,
names in Cyrillic and Hebrew, names too long or not taken, Windows' paths and held files (its branches called on any system), the rest on ticks.
HERESY 3497: a second lab's start during a copy, a lab that dies before the marks, names that are no UTF-8, a renamed parent that fails, NAME-2 in the Trash,
the window's words for a folder with nothing to bring (node from PATH or ~/.nvm; without it that part is skipped and said).
  .venv/bin/python lab/test_restore_3485.py"""
import errno
import gzip
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import collection  # noqa: E402
import lineage  # noqa: E402
import places  # noqa: E402
import restore  # noqa: E402
import winx  # noqa: E402

G, R, X = ("\033[32m", "\033[31m", "\033[0m") if sys.stdout.isatty() else ("", "", "")
passed = failed = 0


def check(name, ok, detail=""):
    global passed, failed
    passed += bool(ok)
    failed += not ok
    print(f"  {G + 'PASS' if ok else R + 'FAIL'}{X}  {name}" + (f"  ({detail})" if detail and not ok else ""))


def refused(fn, *words):
    try:
        fn()
    except ValueError as e:
        return all(w in str(e) for w in words) or print("     said:", e)
    return False


def wait(*ends, t=30):
    end = time.time() + t
    while time.time() < end:
        j = restore.status()["job"]
        if j and j["phase"] in ends:
            return j
        time.sleep(0.01)
    return restore.status()["job"]


ENDS = ("done", "stopped", "failed")


def look(p):
    restore.look({"from": str(p)})
    return wait("looked", *ENDS)


def bring(p, also=()):
    j = look(p)
    if j["phase"] != "looked":
        return j
    restore.start({"id": j["found"]["id"], "also": list(also)})
    return wait(*ENDS)


def tree(top):
    out = {}
    for root, _dirs, files in os.walk(top):
        for f in files:
            p = os.path.join(root, f)
            st = os.lstat(p)
            out[os.path.relpath(p, top)] = (st.st_size, st.st_mtime_ns, os.readlink(p) if os.path.islink(p) else open(p, "rb").read())
    return out


def song(outs, name, sound, title="", parent="", created=1_700_000_000, **req):
    d = outs / name
    d.mkdir(parents=True)
    (d / "audio.wav").write_bytes(sound)
    (d / "meta.json").write_text(json.dumps({"title": title or name, "created": created, "favorite": name.endswith("-fav")}, ensure_ascii=False, indent=4), encoding="utf-8")
    (d / "request.json").write_text(json.dumps(dict({"title": title or name, "style": "folk", "lyrics": "la", "parent": parent, "lm_seed": 9007199254740995}, **req)), encoding="utf-8")
    return d


def link(to, at):
    """a link where this system lets one be made (Windows only in Developer Mode); True when it stands"""
    try:
        os.symlink(to, at)
    except OSError:
        if not winx.NT:
            raise
    return os.path.islink(at)


def studio(base, name):
    kit = base / name
    for x in ("outputs", "trash", "artist", "writer", "user", "loras", "banks"):
        (kit / x).mkdir(parents=True)
    return kit


def here(kit):
    restore.setup(kit, kit / "outputs", lambda: kit / "user", say=lambda s: None)
    places.setup(kit, busy=lambda: False, settings_lock=places.LOCK, settings_file=kit / "user" / "settings.json", say=lambda s: None)
    restore.JOB.clear()
    restore.PLAN.clear()


def marks(kit):
    return json.loads((kit / "user" / "collection.json").read_text(encoding="utf-8"))


base = Path(tempfile.mkdtemp(prefix="claude-restore-"))
S1, S2, S3, BIG1 = os.urandom(200_000), os.urandom(150_000), os.urandom(90_000), os.urandom(3_000_000)
A, B, C, H1, E1 = "20260901-101010-first-a", "20260901-101011-first-b", "20260902-090000-child", "שיר ראשון", "Мой трек 1"
HN, EN = restore._fit(H1), restore._fit(E1)                # HERESY 3498: the names they come under
WAS = {H1: HN, E1: EN}
try:
    print("an old Studio brought into a new one")
    old, new = studio(base, "Старая Студия"), studio(base, "new")
    outs = old / "outputs"
    song(outs, A, S1, "Первая")
    song(outs, B, S2, "Second")
    song(outs, C, S3, "Child", parent=B)
    d = outs / C / "derived" / "stems-1"
    d.mkdir(parents=True)
    (d / "voice.flac").write_bytes(b"stem" * 500)
    (d / "manifest.json").write_text(json.dumps({"id": "stems-1", "kind": "stems", "parent": C, "take": {"name": B}, "label": B}))
    (d / "marks.json").write_text('{"ratings": {"voice.flac": 1}}')
    song(outs, H1, os.urandom(40_000), "שיר")
    song(outs, E1, BIG1, "Мой трек", parent=A)
    song(outs, "20260903-000000-binned", b"binned" * 900)
    (outs / "not-a-song").mkdir()
    (outs / "not-a-song" / "readme.txt").write_text("x")
    secret = base / "secret.txt"
    secret.write_text("not yours")
    link(secret, outs / A / "leak.txt")
    link(base, outs / A / "leakdir")
    link(outs / A, outs / "20260909-000000-linked")
    (old / "user" / "collection.json").write_text(json.dumps({
        "workspaces": {"My songs": [A, B], "Album / Drafts": [C, "20250101-000000-gone"], "Empty one": [], "Ледник": [E1], "Чтец": [H1]},
        "ratings": {A: 1, B: -1, C: 1, "20250101-000000-gone": 1}, "notes": {A: "old note", C: "keep the bridge", H1: "שלום"},
        "fire": [C], "gems": [], "reacts": {H1: "love"}, "protected": [C], "hidden": [B], "played": [A, C], "regen_of": {B: A}, "ws_notes": {"My songs": "all of them"},
        "ws_emoji": {"Album": "🎻"}, "ws_realm": {"Чтец": "reader"}, "frozen": ["Ледник"], "locks": {"Album": {"tracks": True}}, "archived": [], "blind": [],
        "pins": {"My songs": [B], "": [A]}, "playlist": [C, "@ws:My songs", "20250101-000000-gone"], "albums": [{"name": "Tour", "items": [A, C], "cover": C}],
        "lora_notes": {"x/y.safetensors": "soft"}, "trash_days": 7, "ws_emoji_upgraded": {"at": 1}, "diamonds_nested": {"at": 1}}, ensure_ascii=False), encoding="utf-8")
    # the new one: A is here (its own rating, another title), B's name holds another song, one lies in the Trash
    nouts = new / "outputs"
    song(nouts, A, S1, "Renamed since")
    song(nouts, B, os.urandom(150_000), "Not the same song")
    t = new / "trash" / "2026-12-01"
    t.mkdir()
    shutil.copytree(outs / "20260903-000000-binned", t / "20260903-000000-binned")
    (new / "user" / "collection.json").write_text(json.dumps({"workspaces": {"My songs": [B], "Mine": [A]}, "ratings": {A: -1}, "notes": {B: "mine"}, "playlist": [B],
                                                              "ws_emoji_upgraded": {"at": 1}, "diamonds_nested": {"at": 1}, "fresh_since": 1}), encoding="utf-8")
    before, mine = tree(old), tree(nouts)
    here(new)
    j = look(old)
    f = j.get("found") or {}
    check("the look: six songs, one here, one in the Trash, four to bring", (f.get("songs"), f.get("here"), f.get("trash"), f.get("bring")) == (6, 1, 1, 4), str(f))
    check("  the one of the same name with another sound comes under a new name", sorted(f.get("renamed")) == sorted([[B, B + "-2"], [H1, HN], [E1, EN]]), str(f.get("renamed")))
    check("  its size and the room said", f.get("bytes", 0) > 3_200_000 and f.get("free", 0) > 0 and f["margin"] == places.MARGIN == 10 ** 9)
    m = f.get("marks") or {}
    check("  the workspaces, the ratings, the playlist and the albums counted", m.get("workspaces") == 4 and m.get("ratings") == 3 and m.get("playlist") == 2 and m.get("albums") == 1 and m.get("notes") == 3, str(m))
    check("  the look wrote nothing", tree(nouts) == mine and tree(old) == before and marks(new)["workspaces"] == {"My songs": [B], "Mine": [A]})
    check("  a yes to another look is refused", refused(lambda: restore.start({"id": "nope"}), "Look at the folder again"))
    restore.start({"id": f["id"]})
    j = wait(*ENDS)
    d = marks(new)
    B2 = B + "-2"
    check("the copy: done, four songs", j["phase"] == "done" and j["made"]["songs"] == 4 and j["done"] == j["total"], str(j))
    check("  the source is byte for byte as it was, its times too", tree(old) == before)
    check("  every file whole", all((nouts / (B2 if n == B else WAS.get(n, n)) / "audio.wav").read_bytes() == (outs / n / "audio.wav").read_bytes() for n in (B, C, H1, E1)))
    check("  what was here is untouched", {k: v for k, v in tree(nouts).items() if k in mine} == mine)
    check("  the files made from a song and their marks came", (nouts / C / "derived/stems-1/voice.flac").is_file() and (nouts / C / "derived/stems-1/marks.json").is_file())
    req, man = json.loads((nouts / C / "request.json").read_text()), json.loads((nouts / C / "derived/stems-1/manifest.json").read_text())
    check("  a child follows its renamed parent, a label of the same words does not", req["parent"] == B2 and man["take"]["name"] == B2 and man["parent"] == C and man["label"] == B, str(man))
    check("  a 64-bit seed keeps its last digit", req["lm_seed"] == 9007199254740995)
    fam = lineage.tree(new, C, d["regen_of"])
    check("  the family tree stands", fam["ancestors"][-1:] == [B2] and not fam["gone_parent"], str(fam)[:200])
    check("  no link came, nor what it pointed at, nor a linked song", not (nouts / "20260909-000000-linked").exists() and not any(os.path.islink(os.path.join(r, x)) or x == "leak.txt" for r, dd, ff in os.walk(nouts) for x in dd + ff))
    check("  nothing left over in the hold", not (nouts / restore.HOLD).exists())
    check("  the one in the Trash stayed there", not (nouts / "20260903-000000-binned").exists())
    check("the marks: a song here gets its missing workspace", d["workspaces"]["My songs"] == sorted([A, B, B2]) and d["workspaces"]["Mine"] == [A], str(d["workspaces"]))
    check("  sections with their parents, no empty workspace, no name of a song that is not here",
          d["workspaces"]["Album / Drafts"] == [C] and "Album" in d["workspaces"] and "Empty one" not in d["workspaces"] and "gone" not in json.dumps(d))
    check("  the rating here wins, the missing ones come under the new name", d["ratings"] == {A: -1, B2: -1, C: 1}, str(d["ratings"]))
    check("  the notes: mine kept, theirs added", d["notes"] == {B: "mine", A: "old note", C: "keep the bridge", HN: "שלום"}, str(d["notes"]))
    check("  🔥, a reaction, the protection, hidden, played", d["fire"] == [C] and d["reacts"] == {HN: "love"} and d["protected"] == [C] and d["hidden"] == [B2] and C in d["played"])
    check("  made again from: both names followed", d["regen_of"] == {B2: A}, str(d["regen_of"]))
    check("  the emoji, the note, the lock, the ice and the world of a workspace", d["ws_emoji"].get("Album") == "🎻" and d["ws_notes"]["My songs"] == "all of them" and d["locks"] == {"Album": {"tracks": True}} and d["frozen"] == ["Ледник"] and d["ws_realm"] == {"Чтец": "reader"})
    check("  the playlist: mine first, then theirs, a whole workspace too", d["playlist"] == [B, C, "@ws:My songs"], str(d["playlist"]))
    check("  the album, its order and its cover", d["albums"] == [{"name": "Tour", "items": [A, C], "cover": C}], str(d["albums"]))
    check("  the pins", d["pins"].get("My songs") == [B2] and d["pins"].get("") == [A], str(d["pins"]))
    check("  the marks as they stood before are kept beside", len(list((new / "user").glob("collection.before-restore-*.json"))) == 1)
    cat = collection.catalog(nouts, new / "user")
    check("  the Librarian reads it all", sorted(r["name"] for r in cat["takes"]) == sorted([A, B, B2, C, HN, EN]) and [r["title"] for r in cat["takes"] if r["name"] == A] == ["Renamed since"])

    print("a second run")
    now, dd = tree(nouts), marks(new)
    j = look(old)
    f = j["found"]
    check("nothing to bring, five here", (f["bring"], f["here"], f["bytes"]) == (0, 5, 0) and f["marks"]["placed"] == 0 and f["marks"]["ratings"] == 0 and f["marks"]["playlist"] == 0, str(f))
    restore.start({"id": f["id"]})
    j = wait(*ENDS)
    check("  and nothing changed, no copy of the marks made", j["phase"] == "done" and tree(nouts) == now and marks(new) == dd and len(list((new / "user").glob("collection.before-restore-*.json"))) == 1)

    print("only the outputs folder; no marks; copied by hand before")
    k2 = studio(base, "k2")
    here(k2)
    f = look(str(outs) + "/")["found"]
    check("the outputs folder alone: its Studio's marks beside it are read", f["songs"] == 6 and f["has_marks"] and f["bring"] == 6, str(f))
    bare = base / "disk" / "songs"
    shutil.copytree(outs, bare, symlinks=True)
    j = bring(bare)
    check("a folder of songs with no Studio around it: the songs come, no marks", j["phase"] == "done" and j["made"]["songs"] == 6 and j["made"]["marks"] is None and (k2 / "outputs" / B / "audio.wav").is_file(), str(j))
    only = base / "only-user"
    (only / "user").mkdir(parents=True)
    shutil.copy2(old / "user" / "collection.json", only / "user" / "collection.json")
    j = bring(only)
    check("the songs copied by hand before, the old user/ named: their workspaces and ratings come", j["phase"] == "done" and marks(k2)["workspaces"]["Album / Drafts"] == [C] and marks(k2)["ratings"] == {A: 1, B: -1, C: 1}, str(j))

    print("refusals")
    here(new)
    (new / "keep" / "outputs").mkdir(parents=True)
    song(new / "keep" / "outputs", A, S1)
    for what, p in (("this Studio's folder", new), ("its outputs", nouts), ("a folder inside it", new / "keep"), ("a folder around it", base)):
        check(what + " is refused", refused(lambda p=p: restore.look({"from": str(p)}), "this Studio's own folder"))
    check("  through a link too", not link(new, base / "way-round") or refused(lambda: restore.look({"from": str(base / "way-round")}), "this Studio's own folder"))
    check("  no folder, no path, not a full path", refused(lambda: restore.look({"from": str(base / "nowhere")}), "no folder") and refused(lambda: restore.look({"from": " "}), "full path") and refused(lambda: restore.look({"from": "songs"}), "full path"))
    (base / "holiday").mkdir()
    check("  a folder with no songs; one song's own folder", refused(lambda: restore.look({"from": str(base / "holiday")}), "No songs") and refused(lambda: restore.look({"from": str(outs / A)}), "one song's own folder"))
    check("  a test page", all(refused(lambda f=f: f({}, "claude"), "test page") for f in (restore.look, restore.start)))
    moved = base / "moved-songs"
    lk = studio(base, "linked")
    os.rmdir(lk / "outputs")
    song(moved, A, S1)
    linked = link(moved, lk / "outputs")
    check("  its outputs a link that Studio's record does not know", not linked or refused(lambda: restore.look({"from": str(lk)}), "is a link to", "name that folder"))
    (lk / "user" / "settings.json").write_text(json.dumps({"keys": {}, "paths": {"outputs": {"at": str(moved)}}}))
    check("  and one it moved there itself is followed", not linked or look(lk).get("found", {}).get("songs") == 1)

    print("a stop, a full disk, a file that does not read")
    k3 = studio(base, "k3")
    here(k3)
    f = look(old)["found"]
    real, seen = restore._copy_file, []

    def slow(src, dst, size, tick):
        seen.append(src)
        if len(seen) == 5:
            restore.stop()
        return real(src, dst, size, tick)
    restore._copy_file = slow
    restore.start({"id": f["id"]})
    j = wait(*ENDS)
    restore._copy_file = real
    got = sorted(p.name for p in (k3 / "outputs").iterdir())
    check("stopped: what came is whole, no half song, nothing in the hold", j["phase"] == "stopped" and 0 < len(got) < 6 and j["made"]["songs"] == len(got)
          and all((k3 / "outputs" / n / "audio.wav").read_bytes() == (outs / n / "audio.wav").read_bytes() for n in got), str((j, got)))
    check("  and its marks came with it, no name of a song not here", set(collection.named_takes(marks(k3))) <= set(got), str(marks(k3)["workspaces"]))
    j = bring(old)
    check("  run again it brings the rest, each once", j["phase"] == "done" and j["made"]["songs"] == 6 - len(got) and len(list((k3 / "outputs").iterdir())) == 6 and marks(k3)["ratings"] == {A: 1, B: -1, C: 1}, str(j))
    k4 = studio(base, "k4")
    here(k4)
    du = shutil.disk_usage
    shutil.disk_usage = lambda p: type(du(p))(10, 9, 2_000_000)
    f = look(old)["found"]
    check("no room is said before anything starts", refused(lambda: restore.start({"id": f["id"]}), "Not enough room") and not list((k4 / "outputs").iterdir()))
    shutil.disk_usage = lambda p: type(du(p))(10, 9, 5_400_000_000)
    restore.JOB["found"]["bytes"], keep = 107_400_000_000, restore.JOB["found"]["bytes"]
    check("  in the GB of the page's cards, 1e9 (HERESY 3574)", refused(lambda: restore.start({"id": f["id"]}), "107.4 GB to copy, 5.4 GB free"))
    restore.JOB["found"]["bytes"] = keep
    shutil.disk_usage = du
    n = [0]

    def full(src, dst, size, tick):
        n[0] += 1
        if n[0] == 6:
            raise OSError(errno.ENOSPC, "No space left on device", dst)
        return real(src, dst, size, tick)
    restore._copy_file = full
    f = look(old)["found"]
    restore.start({"id": f["id"]})
    j = wait(*ENDS)
    restore._copy_file = real
    check("a disk that fills up on the way: said, what came is whole", j["phase"] == "failed" and "full" in j["error"] and j["made"]["songs"] == len(list((k4 / "outputs").iterdir())) > 0, str(j))

    def held(src, dst, size, tick):
        if E1 in src and src.endswith("audio.wav"):
            raise PermissionError(13, "The process cannot access the file because it is being used by another process", src)
        return real(src, dst, size, tick)
    restore._copy_file = held
    j = bring(old)
    restore._copy_file = real
    check("a held file: its song is named, the others come", j["phase"] == "done" and [x["name"] for x in j["made"]["failed"]] == [E1] and not (k4 / "outputs" / EN).exists() and (k4 / "outputs" / HN).is_dir(), str(j["made"]))
    (k4 / "outputs" / restore.HOLD / "s0").mkdir(parents=True)
    restore.sweep()
    check("the lab's start clears a hold left by a crash", not (k4 / "outputs" / restore.HOLD).exists())

    print("after a crash: broken files")
    br, k5 = studio(base, "broken"), studio(base, "k5")
    song(br / "outputs", A, S1, "Crashed")
    song(br / "outputs", B, S2, "Lost card")
    song(br / "outputs", C, S3, "Whole")
    keep = (br / "outputs" / A / "meta.json").read_text(encoding="utf-8")
    for n in (A, B):
        (br / "outputs" / n / "meta.json").write_text("")
    (br / "user" / "collection.json").write_text("")
    (br / "user" / "backups").mkdir()
    col = json.dumps({"workspaces": {"Back": [A, C]}, "ratings": {A: 1}})
    with gzip.open(br / "user" / "backups" / "daily-20261220-000000.json.gz", "wb") as g:
        g.write(json.dumps({"format": "ruach.backup/1", "files": {f"outputs/{A}/meta.json": keep, "user/collection.json": "{}"}}).encode())
    with gzip.open(br / "user" / "backups" / "hourly-20261221-000000.json.gz", "wb") as g:
        g.write(json.dumps({"format": "ruach.backup/1", "files": {"user/collection.json": col}}).encode())
    here(k5)
    f = look(br)["found"]
    check("a broken card found in the old Studio's snapshot, one found nowhere is named", (f["bring"], f["mended"], f["broken"]) == (2, 1, [B]), str(f))
    j = bring(br)
    check("  it comes with its title, and the marks from the newest snapshot", json.loads((k5 / "outputs" / A / "meta.json").read_text())["title"] == "Crashed" and marks(k5)["workspaces"]["Back"] == [A, C] and marks(k5)["ratings"] == {A: 1}, str(j))
    (br / "user" / "collection.json").write_text('{"workspaces": [1, 2], "ratings": "x", "pins": {"": 5}, "albums": [3, {"name": "Q"}], "reacts": {"a": "no"}, "locks": {"w": 1}}')
    check("  marks of a wrong shape break nothing", bring(br)["phase"] == "done")

    (k5 / "outputs" / C / "meta.json").write_text("")
    j = bring(br)
    check("  a song here whose own card broke comes again beside it, whole", (k5 / "outputs" / (C + "-2") / "meta.json").stat().st_size > 0 and look(br)["found"]["bring"] == 0, str(j))

    print("what is here wins")
    k6 = studio(base, "k6")
    song(k6 / "outputs", C, S3)
    (k6 / "user" / "collection.json").write_text(json.dumps({"workspaces": {"My songs": [], "Чтец": [C]}, "frozen": ["My songs"], "gems": [C], "ws_emoji_upgraded": {"at": 1},
                                                             "diamonds_nested": {"at": 1}, "albums": [{"name": "Tour", "items": [C]}]}), encoding="utf-8")
    here(k6)
    j = bring(old)
    d = marks(k6)
    check("a frozen workspace is left as it stands, and said", d["workspaces"]["My songs"] == [] and j["made"]["marks"]["frozen"] == ["My songs"], str(j))
    check("a workspace of the same name in the other world is another workspace", d["workspaces"]["Чтец"] == [C] and d["workspaces"]["Чтец 2"] == [HN] and d["ws_realm"] == {"Чтец 2": "reader"}, str(d["workspaces"]))
    check("a song with a mark of its own keeps its own", d["gems"] == [C] and C not in d["ratings"] and d["fire"] == [])
    check("an album of the same name is joined", d["albums"][0]["items"] == [C, A], str(d["albums"]))

    print("names")
    nm, k7 = studio(base, "names"), studio(base, "k7")
    longest = "п" * 125
    odd = ["~odd", "~tilde"] if winx.NT else ["a:b*c", "~tilde"]
    for x in odd + [longest]:
        song(nm / "outputs", x, os.urandom(3000))
    song(nm / "outputs", "20260101-000000-kid", os.urandom(3000), parent=odd[0])
    here(k7)
    j = bring(nm)
    got = sorted(p.name for p in (k7 / "outputs").iterdir())
    check("names no Studio opens come under names it does, the long one short enough", j["phase"] == "done" and len(got) == 4 and not any(lineage.bad_take(x) for x in got) and max(len(x.encode()) for x in got) <= 240, str(got))
    kid = json.loads((k7 / "outputs" / "20260101-000000-kid" / "request.json").read_text())["parent"]
    check("  and the child knows its parent's", kid in got, kid)
    check("  a second run brings none of them again", look(nm)["found"]["bring"] == 0)

    print("Windows, its branches called here")
    winx.NT, nt = True, winx.NT
    try:
        check("a path past 260 letters in its long form, a share too", restore._long("C:\\Музыка\\outputs\\x") == "\\\\?\\C:\\Музыка\\outputs\\x" and restore._long("\\\\NAS\\old\\x") == "\\\\?\\UNC\\NAS\\old\\x")
        check("a folder is typed as Windows writes it", places.norm('"D:\\Старая Студия\\outputs\\"') == "D:\\Старая Студия\\outputs" and refused(lambda: places.norm("outputs"), "full path"))
        real_open, tries, naps = open, [0], restore.time.sleep

        def busy_open(p, mode="r", **kw):
            tries[0] += 1
            if tries[0] < 4:
                raise PermissionError(13, "held", str(p))
            return real_open(outs / A / "audio.wav", mode, **kw)
        restore.open, restore.time.sleep = busy_open, lambda s: None
        try:
            with restore._open("C:\\x\\audio.wav") as fh:
                ok = fh.read(10) == S1[:10]
        finally:
            del restore.open
            restore.time.sleep = naps
        check("a file held a moment is asked for again", ok and tries[0] == 4)
    finally:
        winx.NT = nt

    print("the rest, on ticks of their own")
    (old / "writer" / "0123456789ab.json").write_text(json.dumps({"id": "0123456789ab", "title": "Words", "takes": [B]}))
    (old / "writer" / "ffffffffffff.json").write_text('{"id": "ffffffffffff", "title": "theirs"}')
    (old / "writer" / "notes.txt").write_text("no document")
    (new / "writer" / "ffffffffffff.json").write_text('{"id": "ffffffffffff", "title": "mine"}')
    run = old / "artist" / "20260901-101010-abcd"
    run.mkdir()
    (run / "run.json").write_text(json.dumps({"id": run.name, "take": B, "covers": [{"take": B}]}))
    (run / "01.png").write_bytes(b"png")
    v = old / "reader" / "voices"
    v.mkdir(parents=True)
    for x in ("anna.json", "anna.wav", "anna.mood-firm.wav", "half.json"):
        (v / x).write_text("{}")
    (old / "loras" / "duduk").mkdir()
    (old / "loras" / "duduk" / "duduk.safetensors").write_bytes(b"w" * 5000)
    (old / "loras" / "docs").mkdir()
    (old / "banks" / "Shofar" / "samples").mkdir(parents=True)
    (old / "banks" / "Shofar" / "Shofar.sfz").write_text("<region>")
    here(new)
    f = look(old)["found"]
    check("each counted apart", {k: x["n"] for k, x in f["also"].items()} == {"writer": 1, "pictures": 1, "narrator": 1, "adapters": 1, "banks": 1}, str(f["also"]))
    restore.start({"id": f["id"], "also": ["writer", "pictures", "narrator", "banks"]})
    j = wait(*ENDS)
    check("the ticked ones came, the rest did not", j["phase"] == "done" and j["made"]["also"] == {"writer": 1, "pictures": 1, "narrator": 1, "banks": 1} and not (new / "loras" / "duduk").exists(), str(j))
    check("  a text here is not written over; the names in them followed", json.loads((new / "writer/ffffffffffff.json").read_text())["title"] == "mine" and json.loads((new / "writer/0123456789ab.json").read_text())["takes"] == [B2]
          and json.loads((new / "artist" / run.name / "run.json").read_text())["covers"] == [{"take": B2}])
    check("  a voice came whole, half a voice did not", sorted(p.name for p in (new / "reader/voices").iterdir()) == ["anna.json", "anna.mood-firm.wav", "anna.wav"])
    check("  and nothing of them is offered again but the one not taken", list(look(old)["found"]["also"]) == ["adapters"])

    print("found nearby")
    here(k2)
    got = [x["path"] for x in restore.find()["found"]]
    check("the old Studios beside this one are offered, never this one", str(old) in got and str(k2) not in got, str(got))

    print("HERESY 3497: a second lab, a lab that dies, raw names, a parent that fails, the Trash, an empty folder")
    k8 = studio(base, "k8")
    here(k8)
    other = "import sys; sys.path.insert(0, sys.argv[1]); import restore; from pathlib import Path; k = Path(sys.argv[2]); restore.setup(k, k / 'outputs', lambda: k / 'user'); restore.sweep()"
    codes = []

    def swept(src, dst, size, tick):
        if len(codes) < 3:                               # a second lab starts while a song is on its way: a process of its own
            codes.append(subprocess.run([sys.executable, "-c", other, str(Path(__file__).resolve().parent), str(k8)]).returncode)
        return real(src, dst, size, tick)
    restore._copy_file = swept
    j = bring(old)
    restore._copy_file = real
    check("a second lab's start leaves the hold of a running copy alone: every song whole", codes == [0, 0, 0] and j["phase"] == "done" and j["made"]["songs"] == 6 and not j["made"]["failed"]
          and all((k8 / "outputs" / WAS.get(n, n) / "audio.wav").read_bytes() == (outs / n / "audio.wav").read_bytes() for n in (A, B, C, H1, E1)), str((codes, j)))
    (k8 / "outputs" / restore.HOLD / "s0").mkdir(parents=True)
    fd = restore._lock()
    j = look(nm)
    check("  a run while another lab's goes on is refused", fd is not None and fd >= 0 and refused(lambda: restore.start({"id": j["found"]["id"]}), "being brought back already"))
    restore._unlock(fd)
    restore.sweep()
    check("  and once it has ended the hold is cleared", not (k8 / "outputs" / restore.HOLD).exists())
    k9 = studio(base, "k9")
    (k9 / "tmp").write_text("no folder")
    here(k9)
    (k9 / "outputs" / restore.HOLD / "s0").mkdir(parents=True)
    restore.sweep()
    check("no lock file can be had: the lab starts, the hold is cleared, a run goes", not (k9 / "outputs" / restore.HOLD).exists() and bring(old)["phase"] == "done")
    shutil.rmtree(k9 / "loras")
    if not winx.NT and os.geteuid():
        (k9 / "tmp").unlink()
        (k9 / "tmp").mkdir()
        for x in ("tmp", "banks"):
            (k9 / x).chmod(0)
    try:
        restore.sweep()
        ok = True
    except OSError as e:
        ok = print("     said:", e)
    finally:
        for x in ("tmp", "banks"):
            (k9 / x).exists() and (k9 / x).chmod(0o700)
    check("  folders missing or not readable stop nothing", ok)

    k10 = studio(base, "k10")
    here(k10)
    f = look(old)["found"]
    real_merge = restore.merge

    def dies(*a):
        raise SystemExit                                 # the lab's end between the last song and the marks: nothing after it runs
    restore.merge = dies
    restore.start({"id": f["id"]})
    end = time.time() + 30
    while time.time() < end and any(t.name == "restore-copy" for t in threading.enumerate()):
        time.sleep(0.01)
    restore.merge = real_merge
    check("the lab died before the marks: the songs are here, no mark is", len(list((k10 / "outputs").iterdir())) == 6 and not collection.load(k10 / "user")["ratings"] and (k10 / "user" / "restore-brought.txt").is_file())
    here(k10)
    f = look(old)["found"]
    check("  the next look says marks are owed", (f["bring"], f["owed"]) == (0, 6), str(f))
    restore.start({"id": f["id"]})
    wait(*ENDS)
    d = marks(k10)
    check("  and its run writes them, hidden and played too, and drops the record", d["hidden"] == [B] and d["played"] == sorted([A, C]) and d["ratings"] == {A: 1, B: -1, C: 1} and not (k10 / "user" / "restore-brought.txt").exists(), str(d))
    k14 = studio(base, "k14")
    here(k14)
    f = look(old)["found"]
    seen, real_replace = [], winx.replace

    def renamed(a, b):
        if restore.HOLD in str(a) and restore.HOLD not in str(b):   # a song's own rename, not a file's inside it
            seen.append(Path(b).name in restore._owed())
        return real_replace(a, b)
    winx.replace = renamed
    restore.start({"id": f["id"]})
    wait(*ENDS)
    winx.replace = real_replace
    check("  each song is recorded before it stands here: an end right after its rename loses no mark", seen == [True] * 6, str(seen))
    here(k10)
    d["hidden"] = []
    (k10 / "user" / "collection.json").write_text(json.dumps(d), encoding="utf-8")
    j = bring(old)
    check("  one shown again here since stays so", j["phase"] == "done" and marks(k10)["hidden"] == [] and look(old)["found"]["owed"] == 0)

    if sys.platform.startswith("linux"):                 # only Linux keeps a name of any bytes
        rw, k11 = studio(base, "raw"), studio(base, "k11")
        for raw in (b"\x8f\xa5\xe1\xad\xef", b"\x8f\xa5"):
            song(rw / "outputs", os.fsdecode(raw), S1, "x")
        (rw / "outputs" / os.fsdecode(b"\x8f\xa5") / "meta.json").write_text("")
        shutil.copytree(rw / "outputs", base / os.fsdecode(b"st\x8f") / "outputs")
        here(k11)
        sent = lambda x: json.dumps(x, ensure_ascii=False).encode()   # noqa: E731  (as lab.py's send does)
        j = look(rw)
        check("a name that is no UTF-8 can be sent to the page, a damaged one too", sent(restore.status()) and j["found"]["renamed"][0][0] == "?????" and restore.PLAIN.fullmatch(j["found"]["renamed"][0][1]) and j["found"]["broken"] == ["??"], ascii(j))
        restore._copy_file = lambda *a: (_ for _ in ()).throw(OSError(5, "Input/output error"))
        restore.start({"id": j["found"]["id"]})
        j = wait(*ENDS)
        restore._copy_file = real
        check("  and one that did not copy", sent(restore.status()) and j["made"]["failed"][0]["name"] == "?????", ascii(j))
        check("  and it comes whole", bring(rw)["made"]["songs"] == 1 and next((k11 / "outputs").glob("song-????????")).joinpath("audio.wav").read_bytes() == S1)
        check("  the old Studios nearby can be sent", sent(restore.find()))

    fam, k12 = studio(base, "family"), studio(base, "k12")
    song(fam / "outputs", "B", S2)
    song(fam / "outputs", "C", S3, parent="B")
    song(k12 / "outputs", "B", os.urandom(5000))
    here(k12)

    def bad_b(src, dst, size, tick):
        if os.sep + "B" + os.sep in src:
            raise OSError(5, "Input/output error", src)
        return real(src, dst, size, tick)
    restore._copy_file = bad_b
    j = bring(fam)
    restore._copy_file = real
    up = lambda: json.loads((k12 / "outputs/C/request.json").read_text())["parent"]   # noqa: E731
    check("a renamed parent that did not copy: its child never points at the other song", j["made"]["songs"] == 1 and up() == "B-2", up())
    j = bring(fam)
    check("  and finds it when it comes", j["made"]["songs"] == 1 and restore.same(str(k12 / "outputs/B-2"), str(fam / "outputs/B")) and up() == "B-2", str(j))
    collection.trash_move(k12, k12 / "outputs", ["B-2"])
    f = look(fam)["found"]
    check("a song that came as NAME-2 and lies in the Trash stays there", (f["bring"], f["trash"], f["here"]) == (0, 1, 1), str(f))
    collection.trash_move(k12, k12 / "outputs", ["B"])
    f = look(fam)["found"]
    check("  when the other one's name is free again too", (f["bring"], f["trash"]) == (0, 1), str(f))

    page = r"""
const listeners = {}, lab = JSON.parse(process.argv[3]);
function el() { const kids = {}; return { innerHTML: "", dataset: {}, classList: { add() {}, remove() {} }, on: {}, addEventListener(t, f) { this.on[t] = f; }, contains() { return false; }, focus() {}, remove() {},
  querySelector(s) { return kids[s] || (kids[s] = el()); }, querySelectorAll() { return []; } }; }
const box = el(), wait = setTimeout;
global.window = { addEventListener() {} }; global.RuachEsc = { on() {} };   // HERESY 3570: the page's one stack of what Esc closes, not asked here
 global.location = { search: "" }; global.requestAnimationFrame = f => f(); global.setTimeout = f => wait(f, 0);
global.document = { createElement: () => box, body: { appendChild() {} }, activeElement: null, addEventListener() {}, querySelector() { return null; } };
let at = null;
global.fetch = p => { if (p === "/lab/restore/look") at = lab; return Promise.resolve({ ok: true, json: () => Promise.resolve(p === "/lab/restore/find" ? { found: [] } : { job: at }) }); };
require(process.argv[2]);
window.HeresyRestore.open();
box.on.click({ target: { closest: () => ({ dataset: { do: "look" } }) } });
wait(() => console.log(JSON.stringify([window.HeresyRestore.state().view, box.querySelector(".rst-body").innerHTML, box.querySelector(".hd-acts").innerHTML])), 100);"""
    node = shutil.which("node") or str(Path.home() / ".nvm/versions/node/v24.21.0/bin/node")
    if not Path(node).is_file():
        print("  skip the window's words: no node here")
    else:
        (base / "page.js").write_text(page)

        def window(j):
            p = subprocess.run([node, str(base / "page.js"), str(Path(__file__).resolve().parent.parent / "build/tools/console/heresy-restore.js"), json.dumps(j)], capture_output=True, text=True, timeout=30, encoding="utf-8")
            view, body, acts = json.loads(p.stdout) if p.returncode == 0 else ("", p.stderr[-400:], "")
            return view, "No songs in " in body, "is here already" in body, "are damaged" in body, 'data-do="go"' in acts, body[-500:]
        empty, k13 = studio(base, "empty"), studio(base, "k13")
        here(k13)
        w = window(look(empty))
        check("an empty outputs folder: the window says there are no songs, not «here already»", w[:5] == ("found", True, False, False, False), w)
        song(empty / "outputs", A, S1)
        (empty / "outputs" / A / "meta.json").write_text("")
        w = window(look(empty))
        check("  damaged songs alone: only the damage is said", w[:5] == ("found", False, False, True, False), w)
        (empty / "outputs" / A / "meta.json").write_text("{}")
        w = window(look(empty))
        check("  a song to bring: the button is there", w[:5] == ("found", False, False, False, True), w)
        bring(empty)
        j = look(empty)
        w = window(j)
        check("  all of it here: said so", w[:5] == ("found", False, True, False, False), w)
        j["found"]["owed"] = 1
        w = window(j)
        check("  marks owed from a run cut short: the button is there", w[:5] == ("found", False, False, False, True), w)

    print("HERESY 3498: a song under a name the player does not take comes under a plain one")
    ok = lambda n: 0 < len(n) <= 200 and all(c.isascii() and (c.isalnum() or c in "-_.") for c in n) and n[0] != "." and ".." not in n   # noqa: E731  (library_name_ok, yue-server.cpp)
    odd = ["Мой трек 1", "Мой трек 2", "שיר ראשון", "Été à Paris", "a b", "x" * 260, "я" * 100, "-dash", "two..dots", "曲", "plain", "20260901-101010-first-a", "v1.2_final"]
    fit = [restore._fit(n) for n in odd]
    check("every such name is one the engine plays, each its own, the same at every run; a plain one stays", all(map(ok, fit)) and len(set(fit)) == len(odd) and fit == [restore._fit(n) for n in odd] and fit[-3:] == odd[-3:], fit)
    check("  a number after the longest one still fits", ok(restore._numbered("x" * 200, 12)) and restore._numbered("x" * 200, 12).endswith("-12"))
    cy, k14 = studio(base, "cy"), studio(base, "new-3498")
    song(cy / "outputs", E1, S1, " ")
    (cy / "outputs" / E1 / "meta.json").write_text('{"created": 5}')
    song(cy / "outputs", "20260904-000000-kid", S2, "Kid", parent=E1)
    song(cy / "outputs", H1, S3, "שיר שלי")
    song(k14 / "outputs", H1, S3, "copied by hand")
    here(k14)
    j = bring(cy)
    o = k14 / "outputs"
    read = lambda n, f="meta.json": json.loads((o / n / f).read_text(encoding="utf-8"))   # noqa: E731
    check("the song without a title keeps the folder's old name as its title; its child points at the new one", j["made"]["songs"] == 2 and read(EN).get("title") == E1 and read("20260904-000000-kid", "request.json")["parent"] == EN, str(j["made"]))
    check("  one copied here by hand before is here already, not brought twice", (o / H1).is_dir() and not (o / HN).exists() and read(H1)["title"] == "copied by hand")
    check("  a second run brings nothing", look(cy)["found"]["bring"] == 0)
finally:
    shutil.rmtree(base, ignore_errors=True)
print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
