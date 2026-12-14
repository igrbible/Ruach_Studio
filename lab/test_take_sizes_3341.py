"""HERESY 3341 (Viktor 08.12.2026 ~13:54: «…при наведении на пространство, архив или мусорку., тултипом, помимо заметки пространства, показывалось
занимаемое на диске место. И это же добавить в (i) статистики пространства…»): lab/take_sizes.py counts each take's folder by its room on the disk,
off the request, a file of many names listed by its inode so the page counts it once; the trash summed with what emptying it gives back. Everything
in a temporary kit: never the Studio's own library.   .venv/bin/python lab/test_take_sizes_3341.py"""
import json
import os
import sys
import tempfile
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import storage  # noqa: E402
import take_sizes  # noqa: E402

fails = 0


def check(what, ok, said=""):
    global fails
    fails += not ok
    print(("PASS " if ok else "FAIL ") + what + ("" if ok else f"  ({said})"))


def take(base, n, files):
    d = base / n
    d.mkdir(parents=True)
    (d / "meta.json").write_text(json.dumps({"title": n}))
    for rel, size in files.items():
        p = d / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(os.urandom(size))
    return d


def room_of(top):
    """The same measure walked apart: every file and folder under top (top too) by storage._room, links not followed."""
    total = storage._room(os.stat(top))
    for root, dirs, files in os.walk(top):
        for x in dirs + files:
            st = os.stat(os.path.join(root, x), follow_symlinks=False)
            total += storage._room(st)
    return total


def key(p):
    st = os.stat(p)
    return f"{st.st_dev}:{st.st_ino}"


kit = Path(tempfile.mkdtemp(prefix="ruach-take-sizes-"))
out, trash = kit / "outputs", kit / "trash"
A = take(out, "A", {"audio.wav": 200_000, "peaks.json": 900, "derived/stems-x/vocals.flac": 80_000})
B = take(out, "B", {"audio.wav": 50_000})
(B / "derived" / "stems-y").mkdir(parents=True)
os.link(A / "derived" / "stems-x" / "vocals.flac", B / "derived" / "stems-y" / "vocals.flac")   # a regeneration's stems, one file two names
(out / "not-a-take").mkdir()
(out / "not-a-take" / "big.bin").write_bytes(os.urandom(300_000))                               # no meta.json: no take, as the catalog has it
(out / "loose.txt").write_text("x")
C = take(trash / "2026-12-01", "C", {"audio.wav": 40_000})
os.link(A / "audio.wav", C / "copy-of-A.wav")                                                    # shares a file with a take in the library
D = take(trash / "2026-12-01", "D", {"audio.wav": 30_000})
E = take(trash / "2026-12-02", "E", {"audio.wav": 10_000})
os.link(D / "audio.wav", E / "from-D.wav")                                                       # two names, both in the trash

got = take_sizes.count(out, trash)
check("the takes with a meta.json are counted, a folder without one and a loose file are not", sorted(got["takes"]) == ["A", "B"], got["takes"])
check("A's bytes are its folder whole by its room on the disk (as Engine → Disk space counts), its stems under derived/ too",
      got["takes"].get("A") == room_of(A), (got["takes"].get("A"), room_of(A)))
check("B's bytes the same, the file it shares by a hard link in full", got["takes"].get("B") == room_of(B), (got["takes"].get("B"), room_of(B)))
la, lb = {x[0]: x for x in got["links"].get("A", [])}, {x[0]: x for x in got["links"].get("B", [])}
kv, ka = key(A / "derived" / "stems-x" / "vocals.flac"), key(A / "audio.wav")
check("the shared stem is listed in both takes' links by its inode, its room and its two names",
      kv in la and kv in lb and la[kv][1] == storage._room(os.stat(A / "derived" / "stems-x" / "vocals.flac")) and la[kv][2] == 2 and lb[kv][2] == 2, (la, lb))
check("A's audio, linked from a take in the trash, is listed in A's links (two names); A's peaks (one name) is not", ka in la and la[ka][2] == 2 and len(la) == 2, la)
tr = got["trash"]
sum_trash = room_of(C) + room_of(D) + room_of(E)
shared_de = storage._room(os.stat(D / "audio.wav"))
shared_ca = storage._room(os.stat(C / "copy-of-A.wav"))
check("the trash: three takes, its bytes each file once (D's audio and E's link to it counted once)", tr and tr["takes"] == 3 and tr["bytes"] == sum_trash - shared_de,
      (tr, sum_trash, shared_de))
check("  emptying it frees what has no name outside it: C's link to A's audio stays on the disk with A", tr and tr["frees"] == sum_trash - shared_de - shared_ca,
      (tr, sum_trash - shared_de - shared_ca))
check("the count says when and how long, no error", got["at"] and got["took"] is not None and got["error"] == "", got)

walked = []
real_walk = take_sizes.walk
take_sizes.walk = lambda top: (walked.append(os.path.basename(top)), real_walk(top))[1]
take_sizes.count(out, trash)
check("a count again walks nothing that did not change (each take's stamp kept)", walked == [], walked)
(A / "derived" / "stems-z").mkdir()
(A / "derived" / "stems-z" / "drums.flac").write_bytes(os.urandom(60_000))
walked.clear()
got2 = take_sizes.count(out, trash)
check("a new version under A's derived/ walks A again, A alone", walked == ["A"], walked)
check("  and A's bytes grow by it", got2["takes"]["A"] == room_of(A) and got2["takes"]["A"] > got["takes"]["A"], (got2["takes"]["A"], room_of(A)))
(A / "peaks.json").write_bytes(os.urandom(5_000))   # written over in place: no stamp moves
walked.clear()
take_sizes.FULL, full_was = 0.0, take_sizes.FULL
got3 = take_sizes.count(out, trash)
take_sizes.FULL = full_was
check("a count older than FULL is made again whatever its stamp (a file written over in place)", sorted(walked) == ["A", "B", "C", "D", "E"] and got3["takes"]["A"] == room_of(A),
      (walked, got3["takes"]["A"], room_of(A)))
import shutil  # noqa: E402
shutil.rmtree(B)
walked.clear()
got4 = take_sizes.count(out, trash)
check("a take gone from outputs leaves the answer and the cache", "B" not in got4["takes"] and "B" not in got4["links"] and "B" not in take_sizes._TAKES, got4["takes"])
take_sizes.walk = real_walk

# the request never waits on the disk: a count held on its first walk, the answer comes at once with what was counted before, «counting»
gate, entered = threading.Event(), threading.Event()


def slow(top):
    entered.set()
    gate.wait(10)
    return real_walk(top)


take_sizes.walk = slow
take_sizes._TAKES.clear()
take_sizes.S["ended"] = 0.0
t0 = time.time()
a1 = take_sizes.answer(out, trash)
entered.wait(5)
a2 = take_sizes.answer(out, trash)
took = time.time() - t0
check("an answer while a count walks comes at once (" + f"{took:.3f}" + " s), says counting and keeps the last count's numbers",
      took < 1.0 and a1["counting"] and a2["counting"] and a2["takes"] == got4["takes"], (took, a1["counting"], a2["counting"]))
check("  one count at a time: the second answer started none", sum(1 for t in threading.enumerate() if t.name == "take-sizes") == 1,
      [t.name for t in threading.enumerate()])
gate.set()
for _ in range(100):
    if take_sizes.S["thread"] is None:
        break
    time.sleep(0.05)
take_sizes.walk = real_walk
take_sizes.S["ended"] = 0.0
a3 = take_sizes.answer(out, trash)
check("the next answer has the finished count (and starts the next in the background)", a3["takes"] == got4["takes"] and a3["counting"], a3)
for _ in range(100):
    if take_sizes.S["thread"] is None:
        break
    time.sleep(0.05)
a4 = take_sizes.answer(out, trash)
check("  asked again within AGAIN, no count starts: counting false", a4["counting"] is False, a4["counting"])
check("  the answer is JSON as the lab sends it", json.loads(json.dumps(a4))["takes"] == got4["takes"])

# the trash as its own list has it (collection.trash_list), so the page's count of it meets the list's: a take there only as a link to a folder elsewhere
# is counted, its files in bytes, never in frees (emptying the trash leaves a link: shutil.rmtree takes no link away); a folder without a meta.json in neither
import collection  # noqa: E402
tr0 = take_sizes.count(out, trash)["trash"]
F = take(kit / "elsewhere", "F", {"audio.wav": 20_000})
os.symlink(F, trash / "2026-12-02" / "F")
(trash / "2026-12-02" / "sets").mkdir()
tr1 = take_sizes.count(out, trash)["trash"]
listed = collection.trash_list(kit)["items"]
link_room = storage._room(os.lstat(trash / "2026-12-02" / "F")) + room_of(F) - storage._room(os.stat(F))
check("the trash's takes as its list counts them (" + str(len(listed)) + "): a take linked into it too, a folder without a meta.json not",
      tr1["takes"] == len(listed) == 4 and sorted(i["name"] for i in listed) == ["C", "D", "E", "F"], (tr1, [i["name"] for i in listed]))
check("  the linked take's files in its bytes, never in what emptying it frees", tr1["bytes"] == tr0["bytes"] + link_room and tr1["frees"] == tr0["frees"],
      (tr0, tr1, link_room))

# a refusal of the disk is said, never an empty library that looks counted
take_sizes._OUT.update(takes={}, links={}, trash=None, at=None, error="")
bad = take_sizes.count(kit / "no-such-outputs", kit / "no-such-trash")
check("outputs that cannot be read: the error says so beside the empty answer (not «0 bytes» in silence)", bad["takes"] == {} and "outputs could not be read" in bad["error"], bad)
check("  a missing trash is an empty trash, said as such (0 takes), not an error", bad["trash"] == {"bytes": 0, "frees": 0, "takes": 0}, bad["trash"])

shutil.rmtree(kit, ignore_errors=True)
print(("ALL PASS" if not fails else f"{fails} FAILED") + " · test_take_sizes")
sys.exit(1 if fails else 0)
