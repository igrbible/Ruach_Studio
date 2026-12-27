#!/usr/bin/env python3
"""HERESY 3515: the ready looks: twelve, each one place, short enough for a shot's prompt, its picture there; the plan keeps the one chosen, loses its mark
when a word of it is changed, one Undo takes it back; the Writer's parts after it are one step with it. A studio in a temporary folder, no card, a second.
  .venv/bin/python lab/test_video_worlds_3515.py"""
import re
import shutil
import sys
import tempfile
import xml.dom.minidom
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import video_worlds as W  # noqa: E402
import videographer as V  # noqa: E402

bad = []


def check(name, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + name + ("" if ok else "  (" + str(got)[:500] + ")"))
    if not ok:
        bad.append(name)


L = W.listing()["worlds"]
check("twelve looks, their ids and names their own", len(L) == 12 and len({w["id"] for w in L}) == 12 and len({w["name"] for w in L}) == 12)
MANY = re.compile(r";|\b(?:and then|then|later|finally|afterwards|followed by)\b", re.I)   # video.js settingLine: what makes a setting several places
check("each one place: «One place per frame» never drops it", not [w["id"] for w in L if MANY.search(w["setting"])], [w["setting"] for w in L if MANY.search(w["setting"])])
check("under 75 words a look, no field empty", all(sum(len(w[k].split()) for k in W.KEYS) < 75 and all(w[k] for k in W.KEYS) for w in L), {w["id"]: sum(len(w[k].split()) for k in W.KEYS) for w in L})
NOT = re.compile(r"neon|cyber|hologra|futuris|\bno\b|\bnot\b|without|text|logo", re.I)
check("no neon and nothing told what not to be: a picture model draws what it reads", not [w["id"] for w in L if NOT.search(" ".join(w[k] for k in W.KEYS))])
check("none says who is in the clip", "characters" not in W.KEYS and not any("characters" in w for w in L))
ok = []
for wid in W.WORLDS:
    f = W.HERE / (wid + ".svg")
    d = f.read_text(encoding="utf-8") if f.is_file() else ""
    r = xml.dom.minidom.parseString(d).documentElement if d else None
    if r is None or r.getAttribute("viewBox") != "0 0 640 360" or "<script" in d or "href" in d or "<text" in d or len(d) > 20000:
        ok.append(wid)
check("a drawing for each: 640 × 360, whole, no words, no script, under 20 KB", not ok, ok)
check("its picture: the drawing until there is a painted one", all(w["picture"] == ("jpg" if (W.HERE / (w["id"] + ".jpg")).is_file() else "svg") for w in L))
try:
    W.picture("../stage")
    out = False
except ValueError:
    out = True
check("no picture but a look's own", out)

kit = Path(tempfile.mkdtemp(prefix="claude-worlds-"))
try:
    (kit / "user/videos").mkdir(parents=True)
    V._write(kit, "t", {"name": "t", "title": "x", "seconds": 8, "look": {"characters": "a woman of sixty in a grey coat", "setting": "his own words", "palette": "", "notes": ""},
                        "shots": [{"t0": 0, "t1": 4, "words": "a", "section": "verse", "scene": {"shot": "old one"}}, {"t0": 4, "t1": 8, "words": "b", "section": "verse", "scene": {"shot": "old two"}}]})
    q = V.save(kit, "t", {"look": W.words("shore"), "world": "shore"})
    check("chosen: the three fields and the mark; who is in it stays", q["world"] == "shore" and W.holds("shore", q["look"]) and q["look"]["characters"].startswith("a woman"), q["look"])
    q = V.save(kit, "t", {"look": dict(W.words("shore"), setting=W.words("shore")["setting"] + "  ")})
    check("  a space more is still the look", q.get("world") == "shore")
    q = V.make(kit, "t", {"seconds": 8, "title": "x"}, {"lyrics": "[Verse]\na\nb"}, [{"text": "a", "start": 0, "end": 4}, {"text": "b", "start": 4, "end": 8}])
    check("  the plan cut again keeps it", q.get("world") == "shore")
    V.history(kit, "t")
    q = V.save(kit, "t", {"look": {"palette": "his own colours"}})
    check("  a word of his own: the look is his, the mark goes", "world" not in q and q["look"]["palette"] == "his own colours")
    q = V.history(kit, "t")
    check("  Undo brings the look and its mark back", q["world"] == "shore" and W.holds("shore", q["look"]))
    V.history(kit, "t")                                  # the save with a space more
    q = V.history(kit, "t")
    check("  and on, the words before it", "world" not in q and q["look"]["setting"] == "his own words")
    n = len(q["undo"]) if q.get("undo") else 0
    V.save(kit, "t", {"look": W.words("rain"), "world": "rain", "scenes": [{k: "" for k in V.SCENE_KEYS}] * 2})
    V.save(kit, "t", {"scenes": [{"shot": "new one"}, None], "same_step": True})
    q = V.save(kit, "t", {"scenes": [None, {"shot": "new two"}], "same_step": True})
    check("the look with the scenes written again: one step of the history", len(q["undo"]) == n + 1 and [s["scene"]["shot"] for s in q["shots"]] == ["new one", "new two"])
    q = V.history(kit, "t")
    check("  one Undo: the old look and the old scenes", q["look"]["setting"] == "his own words" and [s["scene"]["shot"] for s in q["shots"]] == ["old one", "old two"], q["shots"])
    try:
        V.save(kit, "t", {"world": "moon"})
        out = False
    except ValueError:
        out = True
    check("a look that is not there: refused", out)
finally:
    shutil.rmtree(kit, ignore_errors=True)
print("all ok" if not bad else f"{len(bad)} failed: " + "; ".join(bad))
sys.exit(1 if bad else 0)
