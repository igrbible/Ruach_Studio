"""HERESY 3590 · what comes next, on the way to the listeners' page: five names and no more, each cleaned, the airing's own id and picture kept when it begins; nothing of the plan but these; the
owner's switch; empty while the stand-ins play; an edge over the real feed, also one that comes back; an older tower. And the air itself: the gate asked once more, what is mixed is
certain, a changed plan told anew, nothing promised on the way off.   .venv/bin/python lab/test_radio_next_3590.py"""
import collections
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import onair
import radio
import radio_tower as tw
from test_radio_kit import FAILED, Air, ask, check, mp3

ID = lambda n: f"{n:016x}"                                                                       # noqa: E731
# ---- the tower's own look
for bad in (None, 7, "x", {}, {"rows": []}, [None, 3, "a"], [{"title": "no id"}], [{"id": "../x", "title": "a"}], [{"id": ID(1), "title": " \u202e "}], [{"id": ID(1)}]):
    check(tw.clean_next(bad) == [], f"nothing of nonsense: {str(bad)[:40]}")
rows = tw.clean_next([{"id": ID(i), "title": "T" * 900, "style": ["a" * 99] * 9, "mood": "x", "cover": "/etc/passwd", "sure": "yes", "take": "2026-secret", "path": "/home/x", "words": "la"} for i in range(40)])
check(len(rows) == 5 and all(set(r) == {"id", "title", "style", "mood", "cover", "kind", "sure"} and len(r["title"]) == 200 and len(r["style"]) == 4 and r["cover"] == "" and r["sure"] is False and r["mood"] == "" for r in rows), "five at most, of each a few cleaned fields and nothing else")
check(len(tw.clean_next([{"id": ID(1), "title": "a"}, {"id": ID(1), "title": "b"}])) == 1, "one song stands there once")
worst = tw.pack_json(b"U", [{"id": ID(i), "title": "語" * 200, "style": ["語" * 40] * 4, "mood": "sacred", "cover": ID(i), "sure": True} for i in range(5)])
check(len(worst) < tw.CAPS[b"U"], f"the longest names fit ({len(worst)})")
check(b"U" not in {b"H", b"P", b"S", b"s", b"N", b"C", b"L", b"R", b"B", b"X"} and radio.STATION["page"]["upcoming"] is True and tw.clean_station({})["upcoming"] is True, "on as shipped, a kind of its own: a tower or an edge from before passes over it")

# ---- the air: a bare one, its lists set by hand
T = Path(tempfile.mkdtemp(prefix="radio-next-"))
A = onair.Air.__new__(onair.Air)
told, no = [], {"t3"}
S = lambda n, **k: dict({"id": f"i{n}", "take": f"t{n}", "kind": "song", "title": f"Song {n}", "style": ["folk"], "mood": "folk", "cover": f"t{n}.jpg" if n == 1 else ""}, **k)      # noqa: E731


class Deck:
    def __init__(self, item):
        self.item = item


class Box:
    pass


A.id, A.station, A.mode, A.again, A.beside, A.next_said, A.known, A.next_covers = "one", {"page": {}}, "plan", False, None, None, {}, []
A.mixer, A.deck_lock, A.names_lock, A.names, A.begins, A.done = Box(), threading.RLock(), threading.Lock(), [], collections.deque(), collections.OrderedDict()
A.mixer.lock, A.mixer.events, A.mixer.ending = threading.RLock(), collections.deque(), False
A.gate_ = Box()
A.gate_.may = lambda t, c, kind, sent=False: {"ok": t not in no}
A.sent, A.cover_of, A.tell = lambda: False, lambda i: b"\xff\xd8\xff" + b"j" * 50 if i.get("cover") else b"", told.append
A.plan = [S(1), S(2), dict(S(20), kind="voice", title="Anna"), dict(S(21), kind="jingle"), S(3), S(4, title=""), S(5), S(6), S(7), S(8), S(9)]


def said():
    A.tell_next()
    u = [m for m in told if m[:1] == b"U"]
    return json.loads(u[-1][5:])


r = said()
check([x["title"] for x in r] == ["Song 1", "Song 2", "Song 5", "Song 6", "Song 7"], f"five songs in their order: no host, no jingle, no song without a name, none the gate keeps off ({[x['title'] for x in r]})")
check(not any(x["sure"] for x in r) and not any(w in json.dumps(r) for w in ("t1", "i1", "take", "jpg")), "none is certain yet; no take's name, no file")
check(told[0][:1] == b"C" and told[0][5:21].decode() == r[0]["cover"] and len(told) == 2, "its picture goes before it, under the id it will air with")
A.tell_next()
check(len(told) == 2, "nothing new: nothing is said")
A.mixer.events.append((0, {"deck": Deck(A.plan[0])}))
A.done["i1"] = 1
q = said()
check([x["sure"] for x in q] == [True] + [False] * 4 and [x["id"] for x in q] == [x["id"] for x in r], "mixed: certain, and the same song to the page")
A.begins.append(A.mixer.events.popleft())
A.tell_next()
check(json.loads(A.next_said[5:]) == q and len(told) == 3, "in the three seconds of the delay it is lost from neither row")
A.begins.clear()
A.names, A.beside = [(9, [])], A.plan[0]
A.tell_next()
check(len(told) == 3, "nor in the moment before its first frame")
A.names = []
q = said()
check([x["title"] for x in q] == ["Song 2", "Song 5", "Song 6", "Song 7", "Song 8"] and A.known["i1"]["air"] == r[0]["id"] and "msg" not in A.known["i1"], "it sounds: the line moves up; its id is kept for its airing, its picture is not held twice")
no.add("t5")
A.plan = [i for i in A.plan if i["id"] != "i2"] + [S(10)]
check([x["title"] for x in said()] == ["Song 6", "Song 7", "Song 8", "Song 9", "Song 10"], "one taken off the line and one the gate no longer lets out: both are gone")
A.mode = "standins"
check(said() == [], "while the stand-ins play nothing is promised")
A.mode = "plan"
check(len(said()) == 5, "  and after them the line is back")
A.station = {"page": {"upcoming": False}}
check(said() == [], "the owner's switch")
A.station = {"page": {}}
said()
A.mixer.ending = A.again = True
k = len(told)
A.tell_next()
check(len(told) == k, "a newer air takes over: what is said stands")
A.again = False
check(said() == [], "the channel goes off: nothing")

# ---- a tower at home and an edge
HOME, EDGE = "h" * 30, "e" * 40
(T / "home").write_text(HOME)
(T / "edge").write_text(EDGE)
(T / "public").mkdir()
(T / "public" / "index.html").write_text("<!doctype html><title>x</title>")
procs = {}


def begin(name, *args):
    b = T / f"{name}.json"
    b.unlink(missing_ok=True)
    p = procs[name] = subprocess.Popen([sys.executable, *map(str, args), "--beat", str(b)], stderr=subprocess.DEVNULL, env=dict(os.environ, CUDA_VISIBLE_DEVICES=""))
    for _ in range(600):
        try:
            j = json.loads(b.read_text().strip("\0 "))
            if j["pid"] == p.pid and (j.get("port") or j.get("intake")):
                return j
        except (OSError, ValueError, KeyError):
            pass
        time.sleep(0.05)
    raise SystemExit(f"{name} did not begin")


class To:
    def __init__(self, intake):
        self.intake = intake


def now(port):
    try:
        code, _, b = ask(port, "/rock/now.json", timeout=1, host="127.0.0.1")
        return json.loads(b) if code == 200 else {"now": None, "upcoming": []}
    except (OSError, ValueError):
        return {"now": None, "upcoming": []}


def until(what, seconds=20):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if what():
            return True
        time.sleep(0.2)
    return False


try:
    home = begin("tower", HERE / "radio_tower.py", "--port", 0, "--token-file", T / "home", "--public", T / "public")
    edge_args = (HERE / "radio_tower.py", "--edge", "--no-proxy", "--token-file", T / "edge", "--store", T / "store", "--public", T / "public")
    edge = begin("edge", *edge_args, "--port", 0)
    feed = begin("feed", HERE / "radio_feed.py", "--url", f"http://127.0.0.1:{edge['port']}", "--edge-token-file", T / "edge", "--token-file", T / "home")
    tone = mp3(8, 440)
    cid = ID(77)
    for n, port, intake in (("home", home["port"], home["intake"]), ("edge", edge["port"], feed["intake"])):
        a = Air(To(intake), "rock", tone, HOME)
        a.give(tw.pack_json(b"P", {"name": "A"}))
        a.now("Now", aid=ID(1), frame=a.n, mood="folk")
        line = [{"id": ID(i), "title": f"N{i}", "style": ["folk"], "mood": "folk", "cover": cid if i == 2 else "", "sure": i == 2, "take": "20261230-secret"} for i in range(1, 6)]
        a.give(tw.pack(b"C", cid.encode() + b"\xff\xd8\xff" + b"p" * 40) + tw.pack_json(b"U", line))
        check(until(lambda: len(now(port)["upcoming"]) == 4), f"{n}: the line stands beside what sounds, without what sounds itself")
        u = now(port)["upcoming"]
        check([x["title"] for x in u] == ["N2", "N3", "N4", "N5"] and all(set(x) == {"id", "title", "style", "scene", "cover", "sure"} for x in u) and "secret" not in json.dumps(now(port)) and [x["sure"] for x in u] == [True, False, False, False], f"{n}: names, kinds, pictures, and which is certain")
        check(u[0]["cover"] == f"/cover/{cid}" and ask(port, u[0]["cover"], timeout=1, host="127.0.0.1")[0] == 200 and all(x["cover"] is None and x["scene"] in tw.SCENES["folk"] for x in u[1:]), f"{n}: its picture is there, the others have a scene")
        check(len({u[1]["scene"], u[2]["scene"], u[3]["scene"]}) == 3, f"{n}: three running share no scene")
        a.now("N3", aid=ID(3), frame=a.n, mood="folk")
        until(lambda: (now(port)["now"] or {}).get("id") == ID(3))
        j = now(port)
        check(j["now"]["scene"] == u[1]["scene"] and ID(3) not in [x["id"] for x in j["upcoming"]], f"{n}: it begins with the scene it was announced with, and leaves the line at once")
        check(ask(port, f"/rock/words/{ID(4)}", timeout=1, host="127.0.0.1")[0] == 404 and ask(port, f"/rock/style/{ID(4)}", timeout=1, host="127.0.0.1")[0] == 404, f"{n}: a song to come has no words and no style to ask for")
        a.give(tw.pack_json(b"U", line[4:]))
        check(until(lambda: [x["title"] for x in now(port)["upcoming"]] == ["N5"]), f"{n}: the plan changed: the line too")
        if n == "edge":
            procs["edge"].kill()
            procs["edge"].wait()
            begin("edge", *edge_args, "--port", port)
            check(until(lambda: [x["title"] for x in now(port)["upcoming"]] == ["N5"], 40), "edge: begun anew, it is told the line again")
        a.give(tw.pack_json(b"P", {"name": "A", "upcoming": False}))
        check(until(lambda: now(port)["upcoming"] == []), f"{n}: the owner closes it: gone")
        a.give(tw.pack_json(b"U", line))
        time.sleep(0.6)
        check(now(port)["upcoming"] == [], f"{n}: and an air that sends it all the same is not believed")
        check("upcoming" not in json.loads(ask(port, "/channels.json", timeout=1, host="127.0.0.1")[2])["station"], f"{n}: the switch itself is nobody's business")
        a.give(tw.pack_json(b"P", {"name": "A"}) + tw.pack_json(b"U", line))
        if n == "home":
            sid = tw.hashlib.sha256(tone).hexdigest()[:16]
            a.give(tw.pack_json(b"L", [{"id": sid, "title": "Stand", "size": len(tone), "seconds": 8}]))
            for at in range(0, len(tone), 65536):
                a.give(tw.pack(b"R", sid.encode() + at.to_bytes(8, "big") + tone[at:at + 65536]))
            until(lambda: len(now(port)["upcoming"]) > 2)
            a.live = False
            check(until(lambda: (now(port)["now"] or {}).get("kind") == "standin") and now(port)["upcoming"] == [], "home: no air, the stand-ins play: nothing is promised")
        a.live = False
finally:
    for p in procs.values():
        p.send_signal(signal.SIGTERM)
    for p in procs.values():
        try:
            p.wait(5)
        except subprocess.TimeoutExpired:
            p.kill()
    shutil.rmtree(T, ignore_errors=True)
print("radio_next_3590: " + ("all good" if not FAILED else f"{len(FAILED)} FAILED"), flush=True)
os._exit(bool(FAILED))
