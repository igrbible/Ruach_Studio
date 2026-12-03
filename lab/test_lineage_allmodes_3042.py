"""HERESY 3042: All modes in the family tree (lab/lineage.py) on a library of our own making, as the page and the engine write it: each probe's Full
the root of its own family, its Melody and Minus (instrumentals titled «… · melody» and «… · minus» naming the Full their parent) under it, each
said for what it is, the Full too; a run again of the same song a family of its own, never under the old Full; two probes of one run two families;
a take that only looks like one (a song called «Sweet · melody» with no parent, a vocal child with that title, a Melody whose Full is gone) not
taken for All modes; a Full's own word kept; (the review) a render of a Melody or a Minus (replayTake: instrumental, its title, the Melody its parent)
not taken for one.   python3 lab/test_lineage_allmodes_3042.py"""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lineage  # noqa: E402

fails = 0


def check(what, ok, said=""):
    global fails
    fails += not ok
    print(("PASS " if ok else "FAIL ") + what + ("" if ok else f"  ({said})"))


def take(out, name, title, parent="", instrumental=None, what="", created=0, meta_title=""):
    d = out / name
    d.mkdir(parents=True)
    json.dump({"title": meta_title or title, "created": created}, open(d / "meta.json", "w", encoding="utf-8"), ensure_ascii=False)
    r = {"title": title}
    if parent:
        r["parent"] = parent
    if instrumental is not None:
        r["instrumental"] = instrumental
    if what:
        r["what"] = what
    json.dump(r, open(d / "request.json", "w", encoding="utf-8"), ensure_ascii=False)


def kids(node):
    return {k["name"]: k["what"] for k in node["children"]}


M, N, F = lineage.ALLMODES["melody"], lineage.ALLMODES["minus"], lineage.ALLMODES_FULL
with tempfile.TemporaryDirectory() as d:
    kit = Path(d)
    out = kit / "outputs"
    # the first run: one probe
    take(out, "20261127-100000-song", "Song", instrumental=False, created=1)
    take(out, "20261127-100100-song-melody", "Song · melody", parent="20261127-100000-song", instrumental=True, created=2)
    take(out, "20261127-100200-song-minus", "Song · minus", parent="20261127-100000-song", instrumental=True, created=3)
    # the same song again, two probes in one pass (the engine's -1, -2), each with its own two
    take(out, "20261127-110000-song-1", "Song", instrumental=False, created=4)
    take(out, "20261127-110000-song-2", "Song", instrumental=False, created=4)
    for i, (n, t0) in enumerate((("20261127-110000-song-1", 5), ("20261127-110000-song-2", 7))):
        take(out, f"20261127-11{i}100-song-melody", "Song · melody", parent=n, instrumental=True, created=t0)
        take(out, f"20261127-11{i}200-song-minus", "Song · minus", parent=n, instrumental=True, created=t0 + 1)
    # look-alikes
    take(out, "20261127-120000-sweet-melody", "Sweet · melody", instrumental=True, created=10)
    take(out, "20261127-120100-root", "Root", created=11)
    take(out, "20261127-120200-voc-melody", "Root · melody", parent="20261127-120100-root", instrumental=False, created=12)
    take(out, "20261127-120300-orphan-melody", "Gone · melody", parent="20250101-gone", instrumental=True, created=13)
    # a Full with a word of its own (made from another take) keeps it
    take(out, "20261127-130000-base", "Base", created=14)
    take(out, "20261127-130100-full-again", "Base", parent="20261127-130000-base", instrumental=False, what="a section replaced", created=15)
    take(out, "20261127-130200-full-again-minus", "Base · minus", parent="20261127-130100-full-again", instrumental=True, created=16)
    # a Melody the user renamed (meta's title moved; the page's own title in request.json stays)
    take(out, "20261127-140000-solo", "Solo", created=17)
    take(out, "20261127-140100-solo-melody", "Solo · melody", parent="20261127-140000-solo", instrumental=True, created=18, meta_title="my favourite")
    # the review: the page's renders of a Melody or a Minus (replayTake copies its request: instrumental, its title, the Melody its parent)
    take(out, "20261127-100300-song-melody-trim", "Song · melody", parent="20261127-100100-song-melody", instrumental=True, created=19)
    take(out, "20261127-100400-song-minus-render", "Song · minus", parent="20261127-100200-song-minus", instrumental=True, created=20)

    a = lineage.tree(kit, "20261127-100100-song-melody")
    check("the first run: its Full the root, the Melody asked of it in its family", a["root"]["name"] == "20261127-100000-song" and a["ancestors"] == ["20261127-100000-song"], a)
    check("  the Full says it is All modes' Full, its two say Melody and Minus", a["root"]["what"] == F and
          kids(a["root"]) == {"20261127-100100-song-melody": M, "20261127-100200-song-minus": N}, (a["root"]["what"], kids(a["root"])))
    check("  the run again of the same song is not in this family", not any(k["name"].startswith("20261127-11") for k in a["root"]["children"]), kids(a["root"]))
    for i, n in enumerate(("20261127-110000-song-1", "20261127-110000-song-2")):
        b = lineage.tree(kit, n)
        check(f"a run again, probe {i + 1}: a family of its own, its own Melody and Minus under it, said", b["root"]["name"] == n and b["root"]["what"] == F and
              kids(b["root"]) == {f"20261127-11{i}100-song-melody": M, f"20261127-11{i}200-song-minus": N}, (b["root"]["name"], b["root"]["what"], kids(b["root"])))
    s = lineage.tree(kit, "20261127-120000-sweet-melody")
    check("a song titled «… · melody» with no parent is no All modes take", s["root"]["what"] == "" and s["root"]["children"] == [], s["root"])
    v = lineage.tree(kit, "20261127-120100-root")
    check("  nor a vocal child with that title (its parent says nothing of All modes)", v["root"]["what"] == "" and kids(v["root"]) == {"20261127-120200-voc-melody": ""}, (v["root"]["what"], kids(v["root"])))
    o = lineage.tree(kit, "20261127-120300-orphan-melody")
    check("a Melody whose Full is gone: said for what it is, its parent said gone", o["gone_parent"] == "20250101-gone" and o["root"]["what"] == M, o)
    w = lineage.tree(kit, "20261127-130000-base")
    fa = w["root"]["children"][0]
    check("a Full with a word of its own keeps it; its Minus under it said", fa["what"] == "a section replaced" and kids(fa) == {"20261127-130200-full-again-minus": N}, (fa["what"], kids(fa)))
    r = lineage.tree(kit, "20261127-140100-solo-melody")
    check("a Melody renamed by the user is still said for what it is (its title in the tree is the new one)", r["root"]["what"] == F and
          r["root"]["children"][0]["what"] == M and r["root"]["children"][0]["title"] == "my favourite", r["root"])
    t = lineage.tree(kit, "20261127-100300-song-melody-trim")
    mel = next((k for k in t["root"]["children"] if k["name"] == "20261127-100100-song-melody"), {})
    mnu = next((k for k in t["root"]["children"] if k["name"] == "20261127-100200-song-minus"), {})
    check("(the review) a render of a Melody is no All modes take: under its Melody, its own word (…-trim: trimmed to the text); the Melody still said",
          mel.get("what") == M and kids(mel) == {"20261127-100300-song-melody-trim": "trimmed to the text"}, (mel.get("what"), kids(mel)))
    check("  nor a render of a Minus (no word of its own: none); the Minus still said, its Full too", mnu.get("what") == N and
          kids(mnu) == {"20261127-100400-song-minus-render": ""} and t["root"]["what"] == F, (mnu.get("what"), kids(mnu), t["root"]["what"]))
print(("FAILED " if fails else "all passed ") + str(fails))
sys.exit(1 if fails else 0)
