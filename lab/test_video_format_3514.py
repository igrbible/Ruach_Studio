#!/usr/bin/env python3
"""HERESY 3514: the shape of a plan's pictures and videos, carried all the way: kept with the plan and in its history; asked of the Artist's run (the
real artist.draw_batch, its thread held back) and painted in it (artist_qwen.batch's own sizes and names); MiniMax H3 asked for 704 x 1280 with a
picture of its shape, a wide one cropped and never squashed (a drawn circle stays round); a plan without a shape sends what it sent before. A studio of
its own in a temporary folder, the processor only, seconds.
  .venv/bin/python lab/test_video_format_3514.py"""
import json
import re
import shutil
import sys
import tempfile
import threading
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import artist  # noqa: E402
import frames_job as fj  # noqa: E402
import h3_shots  # noqa: E402
import videographer as v  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

bad, n_ok = [], 0


def check(name, ok, got=""):
    global n_ok
    n_ok += bool(ok)
    print(("  ok    " if ok else "  FAIL  ") + name + ("" if ok else "  (" + str(got)[:500] + ")"), flush=True)
    if not ok:
        bad.append(name)


kit = Path(tempfile.mkdtemp(prefix="claude-fmt-"))
try:
    plan = {"name": "t", "title": "a test", "seconds": 12, "look": {}, "seed": 7, "shots": [{"t0": i * 4.0, "t1": i * 4.0 + 4, "scene": {"shot": f"s{i}"}} for i in range(3)]}
    v._write(kit, "t", plan)
    print("the plan keeps its shape")
    v.save(kit, "t", {})
    before = (kit / "user/videos/t.json").read_bytes()
    q = v.save(kit, "t", {"format": "16:9"})
    check("16:9 asked of a plan that never had a shape: nothing written", (kit / "user/videos/t.json").read_bytes() == before and v.format_of(q) == "16:9")
    q = v.save(kit, "t", {"format": "9:16"})
    check("upright: kept, one step of the history", q["format"] == "9:16" and len(q["undo"]) == 2, q.get("undo"))
    try:
        v.save(kit, "t", {"format": "3:2"}); check("an unknown shape refused", False)
    except ValueError as e:
        check("an unknown shape refused", "16:9, 9:16 or 1:1" in str(e))
    check("Undo: none again; Redo: upright", "format" not in v.history(kit, "t") and v.history(kit, "t", redo=True)["format"] == "9:16")
    rows = [{"text": "a line", "start": 1.0, "end": 4.0}]
    check("the plan cut again keeps it", v.make(kit, "t", {"seconds": 12, "title": "a test"}, {"lyrics": "a line"}, rows).get("format") == "9:16")

    print("the Artist's run")
    held = []
    artist.setup(kit=kit, jobs={}, lock=threading.Lock())
    artist.qwen_ready = lambda p: True
    artist.threading = type("T", (), {"Thread": lambda **k: type("R", (), {"start": lambda s: held.append(k)})()})
    run = artist.draw_batch({"batch": [{"prompt": "a", "seed": 1}], "painter": "qwen2512-q6", "shapes": ["9:16"]})
    check("upright in the run and in the painter's ask", run["shapes"] == ["9:16"] and json.loads((kit / "artist" / run["id"] / "ask.json").read_text())["shapes"] == ["9:16"])
    artist.H["jobs"].clear()
    run = artist.draw_batch({"batch": [{"prompt": "a", "seed": 1}], "painter": "qwen2512-q6"})
    check("none asked: 16:9, as before", run["shapes"] == ["16:9"])
    for wrong in (["9:16", "1:1"], ["3:2"], "9:16"):
        try:
            artist.draw_batch({"batch": [{"prompt": "a"}], "painter": "qwen2512-q6", "shapes": wrong}); check(f"{wrong} refused", False)
        except ValueError as e:
            check(f"{wrong} refused", "one shape" in str(e), e)
    src = (HERE / "artist_qwen.py").read_text(encoding="utf-8")
    body = src[src.index("def batch("):src.index("def main(")]
    check("the painter: its size, its row and its file's name by the run's shape, no 16:9 left in it", 'SHAPES[shape]' in body and '"shape": shape' in body and "16x9" not in body and body.count('"16:9"') == 1)
    check("a picture of that name is one of the Artist's", all(artist.FILE_RE.match(f"01-{s.replace(':', 'x')}-s5.png") for s in artist.SHAPES))

    asked = []
    fj.artist = type("A", (), {"PROMPT_MAX": 4000, "H": {}, "NEED": artist.NEED, "STREAM_NEED": artist.STREAM_NEED, "QWEN": artist.QWEN, "qwen_ready": staticmethod(lambda p: p in ("qwen2512-q6", "qwen21")), "draw": staticmethod(lambda b: asked.append(b) or {"id": "r"}), "run_dir": staticmethod(lambda r: r),
                               "read": staticmethod(lambda r: {"status": "done", "pictures": []})})
    fj.time = type("T", (), {"time": staticmethod(__import__("time").time), "sleep": staticmethod(lambda s: None)})

    def drawn(name):
        fj.start(kit, name, [0, 1], {"0": "a", "1": "b"}, [])
        while fj.status(kit, name)["state"] == "running":
            fj.threading.Event().wait(0.01)
        return asked.pop()
    check("«Draw the shots» of an upright plan asks an upright run", drawn("t").get("shapes") == ["9:16"])
    v._write(kit, "old", dict(plan, name="old"))
    check("of a plan of before: the very request of before, no shape in it", "shapes" not in drawn("old"))

    print("MiniMax H3's first frame")
    wide = Image.new("RGB", (1920, 1080), (20, 30, 60))
    ImageDraw.Draw(wide).ellipse((1300, 340, 1700, 740), fill=(250, 240, 200))   # the subject, right of the middle
    pic = kit / "wide.png"
    wide.save(pic)
    for n in ("t", "old"):
        v.frame_set(kit, n, 0, pic, "disk")
    h3_shots.not_here = lambda k: ""
    h3_shots._spawn = lambda k, g, m: None
    j = h3_shots.shoot(kit, "t", 0, "words", "draft", [1])
    im = Image.open(j["first"])
    check("704 x 1280, with a picture of its own of that size", (j["width"], j["height"]) == (704, 1280) == im.size and j["first"].endswith("-first.jpg"), j)
    px = im.convert("L").load()
    xs = [x for x in range(704) if any(px[x, y] > 180 for y in range(0, 1280, 4))]
    ys = [y for y in range(1280) if any(px[x, y] > 180 for x in range(0, 704, 4))]
    wd, hd = xs[-1] - xs[0], ys[-1] - ys[0]
    check("the circle is round and whole: cropped round its subject, not squashed", abs(wd / hd - 1) < 0.03 and xs[0] > 20 and xs[-1] < 684, (xs[0], xs[-1], wd, hd))
    j2 = h3_shots.shoot(kit, "old", 0, "words", "draft", [1])
    check("a plan of before: 1280 x 704 and the shot's own picture, as before", (j2["width"], j2["height"]) == (1280, 704) and j2["first"].endswith(v.get(kit, "old")["shots"][0]["frame"]), j2)
    h3_shots.cancel(kit, "t")
    check("the shot taken back: its cropped copy gone, the shot's picture stays", not Path(j["first"]).exists() and v.frame_path(kit, "t", v.get(kit, "t")["shots"][0]["frame"]).is_file())
    check("the pictures of another shape known", v.other_shape(v.get(kit, "t")) == [0] and v.other_shape(v.get(kit, "old")) == [])
    p = v.get(kit, "t"); p.pop("exists"); p["shots"][0]["focus"] = 0.0
    v._write(kit, "t", p)
    j = h3_shots.shoot(kit, "t", 0, "words", "draft", [1])
    check("a place across the picture chosen by hand is kept to", Image.open(j["first"]).convert("L").getextrema()[1] < 120)
    c = v.clip_path(kit, "t", "16:9")
    c.write_bytes(b"x")
    v.clip_path(kit, "t", "1:1", True).write_bytes(b"x")
    a, b = v.clip_info(kit, "t", "9:16"), v.clip_info(kit, "t", "16:9")
    check("no clip in this shape: the ones there are, named, the finished before the draft", not a["exists"] and a["others"] == [{"shape": "16:9", "draft": False}, {"shape": "1:1", "draft": True}] and b["exists"] and "others" not in b, (a, b))
    check("the lab sends the plan's shape when the page names none", 'str(data["size"]) if data.get("size") else None' in (HERE / "lab.py").read_text(encoding="utf-8"))
finally:
    shutil.rmtree(kit, ignore_errors=True)
print(f"\ntest_video_format_3514  {n_ok} ok, {len(bad)} failed" + (": " + "; ".join(bad) if bad else ""))
sys.exit(1 if bad else 0)
