"""HERESY 3586 · the lab's part of the wave and the style on the listeners' page: the shape comes into the line and to the stand-ins from the one the room draws, once; the style only by the
owner's switch, off as shipped, without his adapters' and workspaces' names, and never with a name of the private list.   .venv/bin/python lab/test_radio_wave_lab_3586.py"""
import json
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

os.environ.pop("RUACH_RADIO_DIR", None)
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import soundfile as sf

import collection
import radio
import radio_tower as tw
from test_radio_kit import FAILED, check

T = Path(tempfile.mkdtemp(prefix="radio-wave-lab-"))
OUT, USER = T / "outputs", T / "user"
USER.mkdir()
(T / "heresy" / "MISC").mkdir(parents=True)
(T / "heresy" / "MISC" / "private-terms.txt").write_text("# names\n\\bzebulon\n")
x = (np.random.default_rng(1).standard_normal((48000 * 24, 2)) * 0.05).astype(np.float32)
x[:48000 * 12] *= 0.1
STYLE = ["rock, male vocal, slow", "folk, take from Kitchen 7, warm", "blues, Zebulon's voice", "psaltery, instrumental"]
for i in range(8):
    d = OUT / f"s{i}"
    d.mkdir(parents=True)
    sf.write(d / "audio.flac", x, 48000)
    (d / "request.json").write_text(json.dumps({"style": STYLE[i % 4], "lyrics": "[instrumental]" if i % 4 == 3 else f"[verse]\nthe words of the song number {i} are here"}))
    (d / "meta.json").write_text(json.dumps({"title": f"Song {i}", "model": "RS-FTW-4.6B-Q8_0", "created": 1790000000 + i}))
collection.save(USER, dict(collection.load(USER), gems=[f"s{i}" for i in range(8)], workspaces={"Kitchen 7": ["s1"]}))
radio.setup(T, OUT, lambda: USER)
S = radio.at("")


def post(route, body):
    code, data, _, _ = radio.answer("POST", route, {}, json.dumps(body).encode(), {}, "127.0.0.1")
    return code, json.loads(data)


def line(c, what, seconds=90):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        S.wake.set()
        rows = [i for i in S.plan(c)["items"] if i["kind"] == "song"]
        if rows and what(rows):
            return rows
        time.sleep(0.5)
    return []


try:
    S.start_threads()
    c = post("channel", {"op": "make", "fields": {"name": "One"}})[1]["channel"]["id"]
    rows = line(c, lambda r: len(r) > 3 and all(i.get("wave") for i in r))
    check(bool(rows) and all(tw.SHAPE.fullmatch(i["wave"]) for i in rows), "every song of the line has its shape, as the tower takes it")
    w = rows[0]["wave"] if rows else "0" * 200
    check(max(w[5:90]) < min(w[115:190]), f"quiet in its first half, loud in the second ({w[50]}, {w[150]})")
    check(rows and not any("style_line" in i for i in rows) and S.station()["page"]["style"] is False, "the style stays at home as shipped")
    check(post("station", {"page": {"style": "yes"}})[0] == 400 and post("station", {"page": {"style": True}})[0] == 200, "the switch is a yes or a no")
    rows = line(c, lambda r: any(i.get("style_line") for i in r))
    got = {i["take"]: i.get("style_line") for i in rows}
    want = {0: "rock, male vocal, slow", 1: "folk, warm", 2: None, 3: "psaltery, instrumental"}
    check(bool(got) and all(v == want[int(t[1:]) % 4] for t, v in got.items()), f"as it was written, without the workspace; none with a private name; an instrumental's too ({got})")
    check({int(t[1:]) % 4 for t in got} == {0, 1, 2, 3}, f"all four kinds were seen ({S.pools.get(c)})")
    code, data, _, _ = radio.answer("GET", "plan", {"c": c}, b"", {}, "127.0.0.1")
    check(code == 200 and "style_line" not in str(data) and '"wave"' not in str(data), "the room's own list of the line is not made heavier")
    p = T / "heresy" / "MISC" / "private-terms.txt"
    p.write_text("(broken\n")
    with S.lock:
        S.gate_ = None
        g = S.gate()
        S.gate_ = None
    check(g.broken and S.style_line("s0", g) == "", "a private list that does not read: no style at all")
    p.write_text("\\bzebulon\n")
    with S.lock:
        S.gate_ = None
        S.gate()
    post("station", {"page": {"style": False}})
    check(bool(line(c, lambda r: not any("style_line" in i for i in r))), "switched off: gone from the line")
    S.reserve(c)
    r = S.stands(c)
    check(bool(r) and all(tw.SHAPE.fullmatch(i.get("wave") or "") for i in r) and not any("style_line" in i for i in r), f"the stand-ins have theirs ({len(r)})")
finally:
    shutil.rmtree(T, ignore_errors=True)
print("radio_wave_lab_3586: " + ("all good" if not FAILED else f"{len(FAILED)} FAILED"), flush=True)
os._exit(bool(FAILED))
