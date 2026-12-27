#!/usr/bin/env python3
"""HERESY 3514: «Film it for me» on a studio of its own in a temporary folder (never this Studio's), the Artist, MiniMax H3 and the cuts played by
stand-ins: the times said (with this machine's own history and without), one order on one card while three are free, only what is missing, the reel's own
shots, a picture that failed tried once more and then never filmed from its words, the pictures of another shape painted anew once, Stop and going on in
each stage, what it waits for, a restart, and MiniMax H3 gone in the middle. Then the real queue of H3's shots: this order's keep to one card, none
spread, none taken by another worker, none left waiting for a worker that is gone. The processor only, seconds.
  .venv/bin/python lab/test_vg_film_3514.py"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import artist  # noqa: E402
import frames_job  # noqa: E402
import h3_queue  # noqa: E402
import h3_shots  # noqa: E402
import vg_film as F  # noqa: E402
import vg_night as nq  # noqa: E402
import videographer as v  # noqa: E402

bad, n_ok = [], 0


def check(name, ok, got=""):
    global n_ok
    n_ok += bool(ok)
    print(("  ok    " if ok else "  FAIL  ") + name + ("" if ok else "  (" + str(got)[:700] + ")"), flush=True)
    if not ok:
        bad.append(name)


def refused(fn, words, kind=ValueError):
    try:
        fn()
    except kind as e:
        return words in str(e)
    return False


class Room:
    """What the room's machinery does, at once; `hang` holds a stage until it is stopped, `fail` the shots whose picture never comes."""

    def __init__(self):
        self.calls, self.hang, self.fail, self.state, self.done = [], "", {}, {}, {}
        self.film = None

    def edit(self, name, fn):
        p = v.get(kit, name)
        p.pop("exists", None)
        for i, s in enumerate(p["shots"]):
            fn(i, s)
        v._write(kit, name, p)

    def draw(self, k, name, shots, prompts, heroes, refine=0.35, seed=None, cards=None, patient=False):
        assert patient, "HERESY 3543: an order's pictures wait for a card as long as the filming does"
        self.calls.append(("draw", list(shots), sorted(heroes), seed, cards))
        if self.hang == "frames":
            self.state[name] = {"state": "running", "waiting": "no card has 20000 MB free now", "done": 0}
            return
        W, H = v.SHAPES[v.format_of(v.get(k, name))]
        lost = [i for i in shots if self.fail.get(i, 0) > 0]
        for i in lost:
            self.fail[i] -= 1
        self.edit(name, lambda i, s: s.update(frame=f"f{i}", frame_wh=[W, H]) if i in shots and i not in lost else None)
        self.state[name] = {"state": "done", "done": len(shots) - len(lost), "errors": [{"i": i, "error": "the content filter kept the picture back"} for i in lost], "elapsed": 60}

    def cancel(self, k, name):
        self.calls.append(("draw-stop",))
        self.state[name] = {"state": "stopped", "done": 0}

    def shoot(self, k, name, i, prompt, mode="draft", free_cards=(), seed=None, first=True, size=None, cards_max=None):
        if self.hang == "gone":
            raise FileNotFoundError("MiniMax H3 is not here: x")
        if not free_cards:
            raise RuntimeError("no card free for MiniMax H3 now")
        self.calls.append(("shoot", i, prompt, mode, size, list(free_cards), cards_max))
        if self.hang != "shoot":
            self.edit(name, lambda n, s: s.update(video=f"v{n}.mp4") if n == i else None)
        return {}

    def h3(self, k, name):
        return {"jobs": [{"i": 0, "state": "queued"}] if self.hang == "shoot" and self.calls[-1][0] != "h3-stop" else [], "workers": []}

    def h3_stop(self, k, name, i=None):
        self.calls.append(("h3-stop",))


kit = Path(tempfile.mkdtemp(prefix="claude-film-"))
real = (h3_shots.shoot, h3_shots.status, h3_shots.cancel)
procs = []
try:
    nq.POLL = nq.CARDS_WAIT = 0.01
    room, cards, cut = Room(), {"asked": [], "none": 0}, []
    frames_job.start, frames_job.cancel = room.draw, room.cancel
    frames_job.status = lambda k, n: dict(room.state.get(n) or {"state": ""})
    h3_shots.shoot, h3_shots.status, h3_shots.cancel, h3_shots.not_here = room.shoot, room.h3, room.h3_stop, lambda k: ""
    artist.qwen_ready = lambda p: True

    def more(need, most, exclude):
        cards["asked"].append(most)
        if cards["none"]:
            cards["none"] -= 1
            return []
        return [0, 1, 2][:most]
    ops = {"more_gpus": more, "clip": lambda n, b: cut.append(("clip", n, b)), "reel": lambda n, b: cut.append(("reel", n, b)),
           "clip_job": lambda n, b: room.film, "reel_job": lambda n: room.film, "say": lambda s: None}

    def plan(name, n=8, **kw):
        v._write(kit, name, dict({"name": name, "title": name.upper(), "seconds": n * 4, "look": {}, "seed": 10,
                                  "shots": [{"t0": i * 4.0, "t1": i * 4.0 + 4, "sung": i % 2 == 1, "scene": {"shot": f"s{i}"}} for i in range(n)]}, **kw))

    P = lambda n=8, w="p": {"prompts": {str(i): f"{w}{i}" for i in range(n)}}   # noqa: E731
    A = lambda **k: dict({"hero": "none", "world": "", "scope": "song", "lyrics": True, "motion": "still"}, **k)   # noqa: E731

    bare0 = nq._bare
    print("the time it takes")
    e = F.estimate(kit, "none-yet", 204)
    check("a song of 3:24 with no plan yet: 58 shots, a reel 7", e["song"]["shots"] == 58 and e["reel"]["shots"] == 7, e)
    h = lambda k, m, w: e[k][m][w] / 3600   # noqa: E731
    check("as the first real reel measured it (HERESY 3543): stills 1 to 1½ h, filmed 6½ to 7¼ h; the reel 9 to 12 min, filmed about 50 min",
          1 <= h("song", "still", "words") <= 1.2 and 1.4 <= h("song", "still", "hero") <= 1.6 and 6.5 <= h("song", "draft", "words") <= 6.8 and h("song", "draft", "hero") <= 7.25
          and 9 / 60 <= h("reel", "still", "words") <= 10 / 60 and h("reel", "still", "hero") <= 12.5 / 60 and 0.8 <= h("reel", "draft", "words") <= 0.95, e)
    nine = F._cost(kit, [{"hero": k < 6} for k in range(9)], 23.25, True, "draft")
    check("  and that very reel, nine shots, six with the hero: 1 h 9 min of the card, promised within five minutes", abs(nine - 69 * 60) < 300, nine)
    plan("a")
    plan("past", 3, shots=[{"t0": 0, "t1": 4, "video": f"2026122{k}-000000-000-000.mp4", "video_from": {"mode": m, "took_s": t}} for k, (m, t) in enumerate((("draft", 200), ("draft", 100), ("draft", 300), ("final", 900)))])
    F._TOOK.clear()
    e2 = F.estimate(kit, "a", 0)
    check("this machine's own drafts: their median, the finals left out", F.took(kit) == 200 and abs(e2["song"]["draft"]["words"] - ((8 * 65 + 30 + 120) * 200 / 340 + 8 * 200 + 60)) <= 1, e2)
    room.edit("a", lambda i, s: s.update(frame="f", frame_wh=[1920, 1080]) if i < 6 else None)
    check("only what is missing is reckoned", F.estimate(kit, "a", 0)["song"]["still"]["words"] == round((2 * 65 + 30) * 200 / 340 + 60))

    print("the answers")
    plan("b")
    check("no plan: refused", refused(lambda: F.start(kit, "zzz", {"answers": A()}, ops), "no plan"))
    check("no shape chosen: refused, nothing kept", refused(lambda: F.start(kit, "b", {"answers": A(scope="")}, ops), "the shape") and not v.get(kit, "b").get("film"))
    s = F.start(kit, "b", {"answers": A(motion="draft")}, ops)
    check("the answers alone: kept, «writing», no order, no step of the history", s["now"] == "writing" and s["film"]["state"] == "writing" and not nq.listing(kit)["orders"] and not v.get(kit, "b").get("undo"), s)
    check("  Stop there: «stopped», the answers stay", F.off(kit, "b", ops)["film"]["state"] == "stopped" and v.get(kit, "b")["film"]["motion"] == "draft")
    artist.qwen_ready = lambda p: p != frames_job.HERO
    check("the hero's painter not here: said when the order is given, nothing queued", refused(lambda: F.start(kit, "b", {"answers": A(), "frames": dict(P(), heroes=[1]), "clip": {}}, ops), "Qwen-Image 2.1", FileNotFoundError) and not nq.listing(kit)["orders"])
    artist.qwen_ready = lambda p: True

    print("the whole song, filmed: one card, the picture first")
    room.edit("b", lambda i, s: s.update(frame="mine", frame_wh=[1920, 1080]) if i == 0 else None)
    room.fail = {2: 1, 3: 9}                               # shot 3's picture comes at the second try, shot 4's never
    cards["none"] = 2
    s = F.start(kit, "b", {"answers": A(motion="draft"), "frames": dict(P(), cards="all"), "shoot": P(w="m"), "clip": {"shape": "16:9"}}, ops)
    o = nq.listing(kit)["orders"][0]
    check("the order: film, one card, «every free card» not taken over from the room, H3's draft in the plan's shape", o["film"] and o["cards_max"] == 1 and "cards" not in o["frames"]
          and o["shoot"]["size"] == "16:9" and o["shoot"]["need_frame"] and s["film"]["state"] == "sent" and s["now"] == "waiting", o)
    room.calls.clear()
    done = nq.run_one(kit, ops)
    draws = [c for c in room.calls if c[0] == "draw"]
    check("only the shots without a picture; the two that failed once more, by another seed", draws == [("draw", [1, 2, 3, 4, 5, 6, 7], [], None, None), ("draw", [2, 3], [], 1010, None)], draws)
    shots = [c for c in room.calls if c[0] == "shoot"]
    check("filmed: every shot with a picture, never the one without; its words H3's", [c[1] for c in shots] == [0, 1, 2, 4, 5, 6, 7] and shots[0][2] == "m0", shots)
    check("one card asked for while three are free, and said to each shot", set(cards["asked"]) == {1} and all(c[5] == [0] and c[6] == 1 for c in shots), cards)
    s = F.status(kit, "b", ops)
    check("the clip cut last; «done», the shot left a still said", cut == [("clip", "b", {"shape": "16:9"})] and s["film"]["state"] == "done" and s["now"] == "" and any("stay stills" in w for w in s["said"])
          and [e["i"] for e in s["failed"]] == [3] and "waiting" not in done, s)

    print("the reel: its own shots alone")
    plan("r", format="9:16")
    room.calls.clear(); cut.clear(); room.fail = {}
    pick = {"t0": 9.0, "t1": 25.0, "how": "chorus", "section": "chorus", "n": 2}
    s = F.start(kit, "r", {"answers": A(scope="reel", motion="draft", pick=pick), "frames": dict(P(), heroes=[]), "shoot": P(), "reel": {"shape": "9:16", "lyrics": True}}, ops)
    check("the line counts the reel's shots", {x["k"]: x.get("of") for x in s["stages"]} == {"scenes": 5, "pictures": 5, "motion": 5, "reel": None}, s["stages"])
    nq.run_one(kit, ops)
    check("drawn and filmed: the shots under it, no other; upright; the reel cut from that very part", room.calls[0][1] == [2, 3, 4, 5, 6] and [c[1] for c in room.calls if c[0] == "shoot"] == [2, 3, 4, 5, 6]
          and all(c[4] == "9:16" for c in room.calls if c[0] == "shoot") and cut[0][0] == "reel" and cut[0][2]["pick"]["t0"] == 9.0, (room.calls, cut))
    check("  its answers and its part stay with the plan", v.get(kit, "r")["film"]["pick"]["section"] == "chorus" and v.get(kit, "r")["film"]["state"] == "done")

    print("pictures of another shape")
    for n, again in (("w", True), ("x", False)):
        plan(n, 3, format="9:16")
        room.edit(n, lambda i, s: s.update(frame="wide", frame_wh=[1920, 1080]))
        room.calls.clear()
        F.start(kit, n, {"answers": A(again=again), "frames": P(3), "clip": {}}, ops)
        before = F.status(kit, n, ops)["stages"][1]["at"]
        nq.run_one(kit, ops)
        if again:
            check("painted anew when asked, and not counted as there before", before == 0 and room.calls == [("draw", [0, 1, 2], [], None, None)], (before, room.calls))
            F.start(kit, n, {"answers": A(again=True), "frames": P(3), "clip": {}}, ops); room.calls.clear(); nq.run_one(kit, ops)
            check("  never twice: they are upright now", not room.calls, room.calls)
        else:
            check("cropped by default: none painted", before == 3 and not room.calls, (before, room.calls))

    print("Stop and going on, in each stage")

    def going(name, until):
        th = threading.Thread(target=nq.run_one, args=(kit, ops), daemon=True)
        th.start()
        for _ in range(400):
            s = F.status(kit, name, ops)
            if until(s):
                break
            time.sleep(0.005)
        F.off(kit, name, ops)
        th.join(5)
        return s
    plan("s", 4)
    give = lambda: F.start(kit, "s", {"answers": A(motion="draft"), "frames": P(4), "shoot": P(4), "clip": {}}, ops)   # noqa: E731
    room.hang, room.calls = "frames", []
    s0 = give()
    check("before it begins: «waiting», with the time left", s0["now"] == "waiting" and s0["left_s"] > 1000, s0)
    s = going("s", lambda s: s["waiting"])
    check("in the pictures: said that it waits for a card; stopped by the Artist's own Stop", s["now"] == "pictures" and "no card has" in s["waiting"] and ("draw-stop",) in room.calls and F.status(kit, "s", ops)["film"]["state"] == "stopped", s)
    room.hang = "shoot"
    give()
    s = going("s", lambda s: s["now"] == "motion")
    check("in the motion: the pictures stay, H3's own Stop, no clip", s["stages"][1]["at"] == 4 and ("h3-stop",) in room.calls and all(x.get("frame") for x in v.get(kit, "s")["shots"]) and F.status(kit, "s", ops)["film"]["state"] == "stopped", s)
    room.hang, cut[:] = "", []
    room.film = {"status": "running", "progress": 0.4}
    give()
    s = going("s", lambda s: s["now"] == "clip" and cut)
    check("in the clip: its progress, and its job told to stop", s["stages"][-1] == {"k": "clip", "progress": 0.4} and room.film.get("cancel") and F.status(kit, "s", ops)["film"]["state"] == "stopped", (s, room.film))
    room.film, room.calls, cut[:] = None, [], []
    give(); nq.run_one(kit, ops)
    check("going on: nothing drawn or filmed twice, only the clip", not room.calls and len(cut) == 1 and F.status(kit, "s", ops)["film"]["state"] == "done", (room.calls, cut))
    plan("q1", 2); plan("q2", 2)
    room.hang, room.calls = "frames", []
    for n in ("q1", "q2"):
        F.start(kit, n, {"answers": A(), "frames": P(2), "clip": {}}, ops)
    th = threading.Thread(target=nq.run_one, args=(kit, ops), daemon=True); th.start()
    while nq.RUN.get("name") != "q1":
        time.sleep(0.005)
    check("a second film waits its turn, and says after whom", F.status(kit, "q2", ops)["after"] == "Q1" and refused(lambda: F.start(kit, "q1", {"answers": A(), "frames": P(2), "clip": {}}, ops), "Stop first"))
    F.off(kit, "q2", ops)
    check("  taken off the queue while it waits: «stopped»", F.status(kit, "q2", ops)["film"]["state"] == "stopped")
    F.off(kit, "q1", ops); th.join(5)

    print("a restart; MiniMax H3 gone in the middle; a cut that fails")
    room.hang = ""
    plan("z", 3)
    F.start(kit, "z", {"answers": A(motion="draft"), "frames": P(3), "shoot": P(3), "clip": {}}, ops)
    q = nq._read(kit); q["orders"][0]["state"] = "running"; nq._write(kit, q)
    nq.resume(kit)
    check("after a restart it waits again and is still «sent»", F.status(kit, "z", ops)["now"] == "waiting" and F.status(kit, "z", ops)["film"]["state"] == "sent")
    room.hang = "gone"
    cut.clear(); nq.run_one(kit, ops)
    s = F.status(kit, "z", ops)
    check("H3's files gone: said, and the clip is made of the pictures", nq.H3_GONE in s["said"] and len(cut) == 1 and s["film"]["state"] == "done", s)
    room.hang, room.film = "", {"status": "failed", "error": "ffmpeg: no"}
    F.start(kit, "z", {"answers": A(), "frames": P(3), "clip": {}}, ops); nq.run_one(kit, ops)
    s = F.status(kit, "z", ops)
    check("the cut failed: not «done»: its reason, and it can go on", s["film"]["state"] == "stopped" and s["failed"][-1]["error"] == "ffmpeg: no", s)
    p = v.get(kit, "z"); p.pop("exists"); p["film"]["state"] = "sent"; v._write(kit, "z", p)
    check("the lab went down between the queue's end and the plan: read right at the next look", F.status(kit, "z", ops)["film"]["state"] == "done")
    plan("z2", 2)
    order = {"frames": P(2), "clip": {}}
    nq.add(kit, "z2", order); nq.run_one(kit, ops)
    check("an order of the night queue's own touches no film", not v.get(kit, "z2").get("film"))

    print("an order of his own; one shot refused; a picture lost from the disk")
    room.hang, room.film = "", None
    plan("own", 3)
    nq.add(kit, "own", {"frames": P(3), "clip": {}, "at": "03:00"})
    kept = lambda: [(o["name"], o["at"]) for o in nq.listing(kit)["orders"]]   # noqa: E731
    check("the night queue's own order for the take is neither replaced nor taken off by this one's Stop", refused(lambda: F.start(kit, "own", {"answers": A()}, ops), "night queue")
          and refused(lambda: F.start(kit, "own", {"answers": A(), "frames": P(3), "clip": {}}, ops), "night queue") and F.off(kit, "own", ops) is not None and kept() == [("own", "03:00")], kept())
    nq.drop(kit, "own")
    plan("twice", 3)
    F.start(kit, "twice", {"answers": A(), "frames": P(3), "clip": {}}, ops)
    s = F.start(kit, "twice", {"answers": A(motion="draft")}, ops)
    check("asked anew while the first still waits: the first does not go meanwhile with the answers of before", not kept() and s["film"]["state"] == "writing" and s["film"]["motion"] == "draft", (kept(), s["film"]))
    check("a part of no sense is refused, never kept in the plan", all(refused(lambda: F.start(kit, "twice", {"answers": A(scope="reel", pick=p)}, ops), "15 to 30") for p in ({"t0": float("nan"), "t1": 20}, {"t0": 30, "t1": 20}, {"t0": 0, "t1": float("inf")})))
    plan("no", 4)
    shoot0 = h3_shots.shoot

    def picky(k, name, i, *a, **kw):
        if i == 1:
            raise ValueError("shot 2: not painted: the hero is a real person")
        return shoot0(k, name, i, *a, **kw)
    h3_shots.shoot, room.calls[:] = picky, []
    F.start(kit, "no", {"answers": A(motion="draft"), "frames": P(4), "shoot": P(4), "clip": {}}, ops); nq.run_one(kit, ops)
    h3_shots.shoot = shoot0
    s = F.status(kit, "no", ops)
    check("one shot refused by its words: named, and every other is filmed", [c[1] for c in room.calls if c[0] == "shoot"] == [0, 2, 3] and [(e["i"], e["stage"]) for e in s["failed"]] == [(1, "motion")], (room.calls, s["failed"]))
    from PIL import Image
    plan("lost", 3)
    Image.new("RGB", (640, 360), (9, 99, 9)).save(kit / "g.png")
    for i in range(3):
        v.frame_set(kit, "lost", i, kit / "g.png", "disk")
    v.frame_path(kit, "lost", v.get(kit, "lost")["shots"][1]["frame"]).unlink()
    room.calls.clear()
    before = F.start(kit, "lost", {"answers": A(), "frames": P(3), "clip": {}}, ops)["stages"][1]["at"]
    nq.run_one(kit, ops)
    check("a picture whose file is gone is not counted as there, and is painted again", before == 2 and room.calls == [("draw", [1], [], None, None)], (before, room.calls))

    print("another hero, another look: what was made before is made again")
    plan("two", 4)
    paint = lambda t: room.edit("two", lambda i, s: s.update(frame=f"{t}-000-{i:03d}.jpg", frame_wh=[1920, 1080]))   # noqa: E731
    paint("20250101-000000")
    d = v.shots_dir(kit, "two"); d.mkdir(parents=True, exist_ok=True)
    (d / "20250101-000000-000-001.mp4").write_bytes(b"x")
    room.edit("two", lambda i, s: s.update(video="20250101-000000-000-001.mp4") if i == 1 else None)
    nq._bare = lambda k, n, s: not s.get("frame")            # the pictures here are names alone
    s = F.start(kit, "two", {"answers": A(anew=True)}, ops)
    since = s["film"]["since"]
    check("asked for: the moment kept with the answers; none of the old ones counted", abs(since - time.time()) < 5 and {x["k"]: x.get("at") for x in s["stages"]}["pictures"] == 0, s)
    real_draw = room.draw

    def fresh(k, name, shots, *a, **kw):
        real_draw(k, name, shots, *a, **kw)
        room.edit(name, lambda i, s: s.update(frame=time.strftime("%Y%m%d-%H%M%S", time.localtime(since + 5)) + f"-000-{i:03d}.jpg") if i in shots else None)
    frames_job.start, room.calls[:] = fresh, []
    s = F.start(kit, "two", {"answers": A(anew=True, since=since, emptied=True), "frames": P(4), "clip": {}}, ops)
    check("the old video is off, kept, or the clip would show the hero before", not v.get(kit, "two")["shots"][1].get("video") and (d / "off" / "20250101-000000-000-001.mp4").is_file())
    nq.run_one(kit, ops)
    check("every picture of before is painted again, and the moment is not moved by going on", [c[1] for c in room.calls if c[0] == "draw"] == [[0, 1, 2, 3]] and v.get(kit, "two")["film"]["since"] == since, room.calls)
    room.calls.clear()
    F.start(kit, "two", {"answers": A(anew=True, since=since, emptied=True), "frames": P(4), "clip": {}}, ops); nq.run_one(kit, ops)
    check("  and none twice", not room.calls, room.calls)
    paint("20250101-000000"); frames_job.start = lambda *a, **kw: None   # the painter gives nothing
    F.start(kit, "two", {"answers": A(anew=True, since=since, motion="draft"), "frames": P(4), "shoot": P(4), "clip": {}}, ops); nq.run_one(kit, ops)
    check("  a picture that would not come again is not filmed with the face of before", not [c for c in room.calls if c[0] == "shoot"], room.calls)
    frames_job.start, nq._bare = room.draw, bare0

    print("the shots of this order keep to one card (the real queue)")
    h3_shots.shoot, h3_shots.status, h3_shots.cancel = real
    plan("h", 6)
    started = []
    root = kit / "user/videos/.h3"

    def man(gpu, status="ready"):
        p = subprocess.Popen(["sleep", "60"]); procs.append(p)
        sp = root / f"gpu{gpu}-h3"; sp.mkdir(parents=True, exist_ok=True)
        (sp / "worker.json").write_text(json.dumps({"status": status, "pid": p.pid, "gpu": gpu, "at": time.time()}))
        return p
    h3_shots._spawn = lambda k, g, m: (started.append(g), man(g, "loading"))
    w0 = man(0)                                          # another film's worker, idle
    a = [h3_shots.shoot(kit, "h", i, "w", "draft", [1], None, True, None, 1) for i in range(3)]
    check("the first where a worker is free, the others behind it, no second card", len({x["gpu"] for x in a}) == 1 and not started, ([x["gpu"] for x in a], started))
    mine = sorted((root / f"gpu{a[0]['gpu']}-h3").glob("h--*.json"))
    check("their files say so; no card is started for them, two free", all(h3_queue.capped(f) and h3_queue.held(f) for f in mine) and h3_shots.spread(kit, lambda most, ex: [1, 2][:most]) == [], mine)
    for i in range(3, 6):
        h3_shots.shoot(kit, "h", i, "w", "draft", [])
    check("shots of an ordinary press beside them are spread as before", h3_shots.spread(kit, lambda most, ex: [1, 2][:most]) == [1, 2], started)
    for p in procs:
        p.kill(); p.wait()
    check("their worker gone: they are any worker's to take, and one is started", not h3_queue.held(mine[0]) and [f.unlink() for f in root.glob("gpu*-h3/h--00[345]--*.json")] and h3_shots.spread(kit, lambda most, ex: [1, 2][:most]) == [1])
    (root / "gpu1-h3" / "h--004--x.done").write_text("{}"); h3_shots.COLLECTING.acquire()   # another thread is collecting
    check("a shot made and not set yet is waited for, not said to have failed", h3_shots.landing(kit, "h") == [4] and 4 in nq._h3_busy(kit, "h"))
    h3_shots.COLLECTING.release()
    src = (HERE / "h3_worker.py").read_text(encoding="utf-8")
    check("a worker leaves such shots to their own", "not h3_queue.held(j)" in src[src.index("def steal"):src.index('say(status="ready"')])

    v.frame_path(kit, "lost", v.get(kit, "lost")["shots"][2]["frame"]).unlink()
    check("  and never filmed from its words alone in this order; by a press of his own, as before", refused(lambda: h3_shots.shoot(kit, "lost", 2, "w", "draft", [2], None, True, None, 1), "cannot be read")
          and h3_shots.shoot(kit, "lost", 2, "w", "draft", [2])["first"] == "")

    print("the lab's routes")
    src = (HERE / "lab.py").read_text(encoding="utf-8")
    check("asked and given through the lab", all(x in src for x in ('"/video/film"', '"/video/film-off"', '"reel": reel_ask', '"reel_job": reel_job', "import vg_film")))
    check("no picture is asked for by name of a thing to leave out", not any(w in (HERE / "vg_film.py").read_text().lower() for w in ("neon", "cyberpunk")))
finally:
    for p in procs:
        if p.poll() is None:
            p.kill()
    shutil.rmtree(kit, ignore_errors=True)
print(f"\ntest_vg_film_3514  {n_ok} ok, {len(bad)} failed" + (": " + "; ".join(bad) if bad else ""))
sys.exit(1 if bad else 0)
