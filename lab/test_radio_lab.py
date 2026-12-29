"""HERESY 3519 · the Radio, the lab's side (lab/radio.py, lab/radio_room.py): the owner's key for whatever reaches the public, the settings that may be and those that may not,
the Librarian's headphones against every mark, the line under the owner's hand, the stand-ins, the log, the room's own port, a scope of its own.
    .venv/bin/python lab/test_radio_lab.py"""
import http.client
import json
import os
import shutil
import socket
import sys
import tempfile
import threading
import time
from pathlib import Path

for k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(k, "2")
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np
import soundfile as sf
import collection
import radio
import radio_keeper as rk
import radio_prep as rp
import radio_room
from test_radio_kit import FAILED, ask, check

T = Path(tempfile.mkdtemp(prefix="radio-lab-"))
OUT, USER = T / "outputs", T / "user"
USER.mkdir()
rng = np.random.default_rng(1)
SND = (rng.standard_normal((48000 * 30, 2)) * 0.05).astype(np.float32)
for i in range(16):
    d = OUT / f"s{i}"
    d.mkdir(parents=True)
    sf.write(d / "audio.flac", SND[:48000 * (22 + i % 7)], 48000)
    (d / "request.json").write_text(json.dumps({"style": ["rock, male vocal", "psalm, female vocal", "blues, 90 bpm, male vocal"][i % 3], "lyrics": f"[verse]\nthe words of the song number {i} are here"}))
    (d / "meta.json").write_text(json.dumps({"title": f"Song {i}", "model": "RS-FTW-4.6B-Q8_0", "created": 1790000000 + i}))
collection.save(USER, dict(collection.load(USER), gems=["s0", "s1", "s2", "s3"], fire=["s4", "s5"], ratings={**{f"s{i}": 1 for i in range(6, 12)}, "s12": -1}, workspaces={"Extra": ["s13"]}))
radio.setup(T, OUT, lambda: USER)
S = radio.at("")


def call(method, route, body=None, peer="127.0.0.1", q=None, headers=None):
    code, data, ctype, more = radio.answer(method, route, q or {}, json.dumps(body).encode() if body is not None else b"", headers or {}, peer)
    return code, json.loads(data) if ctype.startswith("application/json") else data, dict(more)


GUEST = "192.0.2.7"
# ---- the owner's key
for r, b in (("air", {"on": True}), ("station", {"name": "x"}), ("tag", {"takes": ["s0"], "channel": "all", "to": "in"}), ("plan", {}), ("take", {}), ("chain", {}), ("feed", {}), ("channel", {}), ("mic", {}), ("live", {})):
    c, j, _ = call("POST", r, b, GUEST)
    check(c == 401 and j["ask"] == "pair", f"POST {r} from a guest's phone: the key is asked")
check(call("GET", "state", peer=GUEST)[0] == 200 and call("GET", "state", peer=GUEST)[1]["me"] == {"key": False, "local": False}, "looking is free")
check("code" not in call("GET", "pair", peer=GUEST)[1], "the six digits are shown on the Studio's own machine only")
code = call("GET", "pair")[1]["code"]
bad = f"{(int(code) + 1) % 10 ** 6:06d}"
check(call("POST", "pair", {"code": bad}, GUEST)[0] == 400, "a wrong code: no")
S.keys.rest = 0
check(call("POST", "pair", {"code": code}, GUEST, headers={})[0] == 200, "the right one: a key")
S.keys.rest = 0
code = S.keys.show()["code"]
c, j, more = call("POST", "pair", {"code": code, "name": "phone"}, GUEST)
key = j["key"]
check("HttpOnly" in more["Set-Cookie"] and "SameSite=Strict" in more["Set-Cookie"], "as a cookie no script reads and no other site sends")
check(call("POST", "station", {"name": "Mine"}, GUEST, headers={"Cookie": f"a=b; ruach_radio={key}"})[0] == 200 and call("POST", "station", {"name": "Mine", "key": key}, GUEST)[0] == 200
      and call("POST", "station", {"name": "Mine"}, GUEST, headers={"X-Radio-Key": key})[0] == 200, "the device commands now: by the cookie, a header, or in the words of the order")
check(call("POST", "station", {"name": "Mine", "key": key}, GUEST, headers={"Cookie": "ruach_radio=" + "x" * 43})[0] == 200 and call("POST", "station", {"name": "No", "key": "y" * 43}, GUEST, headers={"Cookie": "ruach_radio=" + "x" * 43})[0] == 401,
      "a cookie of another Studio on the same host does not hide the key that is good here; two wrong ones are no key")
check(key not in (USER / "radio" / "devices.json").read_text(), "only its hash is kept")
check(call("POST", "pair", {"code": code}, GUEST)[0] == 400, "a code serves once")
S.keys.rest = 0
code = S.keys.show()["code"]
for _ in range(5):
    S.keys.rest = 0
    call("POST", "pair", {"code": "x"}, GUEST)
S.keys.rest = 0
check(call("POST", "pair", {"code": code}, GUEST)[0] == 400, "after five tries that code is dead")
call("POST", "forget", {})
check(call("POST", "station", {"name": "x", "key": key}, GUEST)[0] == 401, "every device forgotten at a word")

# ---- settings
c, j, _ = call("POST", "channel", {"op": "make", "fields": {"name": "Рок & Ролл", "line": "громко"}})
C = j["channel"]["id"]
check(c == 200 and rp.CHANNEL_ID.fullmatch(C), f"a channel made; its id is letters for an address ({C})")
c, j, _ = call("POST", "channel", {"op": "make", "fields": {"name": "Psalms", "sources": [{"kind": "tagged"}, {"kind": "marks", "want": ["gem", "fire", "like"], "styles": ["psalm"]}]}})
P = j["channel"]["id"]
check(j["channel"]["colour"] != S.channel(C)["colour"] and P == "psalms", "the second has a colour of its own")
for what, r, b in (("a port of the Studio", "station", {"stream": {"port": 7777}}), ("an unknown field", "station", {"evil": 1}), ("a theme that is not", "station", {"page": {"theme": "x"}}),
                   ("a donation by http", "station", {"page": {"donate": {"on": True, "url": "http://x"}}, "sure": True}), ("a workspace with /", "channel", {"c": C, "fields": {"workspace": "a/b"}}),
                   ("a clock of nothing", "channel", {"c": C, "fields": {"clock": {"default": ["jingle"]}}}), ("a gap of a year", "channel", {"c": C, "fields": {"rules": {"title_gap_min": 1e6}}}),
                   ("a folder as a channel", "channel", {"c": "../x", "fields": {"name": "x"}}), ("true as a number", "channel", {"c": C, "fields": {"new": {"airings": True}}})):
    c, j, _ = call("POST", r, b)
    check(c in (400, 404) and j["error"], f"refused: {what} «{j.get('error')}»")
c, j, _ = call("POST", "station", {"stream": {"bind": "network"}})
check(c == 409 and j["ask"] == "sure" and call("POST", "station", {"stream": {"bind": "network"}, "sure": True})[0] == 200, "who may listen is asked twice")
check(call("POST", "station", {"page": {"donate": {"on": True, "url": "https://pay.example/x", "words": "Thanks"}}})[0] == 409, "so is the donation's address")
call("POST", "station", {"stream": {"bind": "local", "upload_mbit": 20}, "sure": True})
check(S.station()["stream"]["seats"] == 104, "a line of 20 Mbit/s holds about a hundred")
for r, b in (("author", {"op": "on"}), ("live", {}), ("mic", {}), ("station", {"author": {"on": True}}), ("chain", {"c": C, "chain": "hardware"})):
    check(call("POST", r, b)[0] == 501, f"{r}: a later stage says so")
c, j, _ = call("POST", "channel", {"c": C, "fields": {"dj": {"on": True}}})
check(c == 400 and "Narrator" in j["error"] and S.channel(C)["dj"]["on"] is False, "a host with no Narrator in the Studio: said before he is on (HERESY 3566; the rest in test_radio_dj.py)")
check(call("GET", "dj", peer=GUEST, q={"c": C})[0] == 401 and call("POST", "dj", {"c": C, "op": "hear"}, GUEST)[0] == 401, "  his page and his voice are the owner's")
check(set(radio.CHANNEL["sing"]) == {"model", "decoder", "voice", "way", "score", "score_again", "preset", "length", "takes", "loras"} and
      call("POST", "channel", {"c": C, "fields": {"sing": {"way": "direct", "voice": {"sung": 0, "instrumental": 100}}}})[0] == 200, "how the Musician sings for a channel: the fields stand and are kept")

# ---- the headphones, against every mark
until = time.time() + 60
while time.time() < until and not all((S.pools.get(c) or {}).get("songs") and not S.pools[c]["measuring"] for c in (C, P)):
    time.sleep(0.3)


def line(c):
    """the channel's songs, its line dealt anew"""
    t = time.time()
    while (S.rows(S.channel(c))[1] or S.prep_want or S.prep_work) and time.time() - t < 30:
        time.sleep(0.2)
    call("POST", "plan", {"c": c, "op": "again"})
    return {i["take"] for i in S.plan(c)["items"]}


check(S.pools[C]["songs"] == 12 and "s12" not in line(C) and "s13" not in line(C), f"by their marks twelve songs are there, never the 👎 ({S.pools[C]['songs']})")
check(line(P) <= {f"s{i}" for i in range(12) if i % 3 == 1}, "a channel by the words of a style")
c, j, _ = call("POST", "tag", {"takes": ["s13", "s12", "nowhere", "../s0"], "channel": C, "to": "in"})
check(j["tagged"] == ["s13"] and j["no"]["s12"]["why"] == "down" and j["no"]["nowhere"]["why"] == "gone", "tagged; the 👎 and what is not there are refused with words")
check("s13" in line(C) and "s13" not in line(P), "it plays on its channel and on no other")
call("POST", "tag", {"takes": ["s0", "s4", "s6"], "channel": C, "to": "out"})
check(not {"s0", "s4", "s6"} & line(C), "taken off: a gem, a fire and a like do not come back by themselves")
tk = call("GET", "takes")[1]
check(tk["takes"]["s0"].get(C) == "out" and tk["takes"]["s13"][C] == "in" and tk["takes"]["s1"][C] == "by" and [c["id"] for c in tk["channels"]] == [C, P], "the Librarian sees all three: in, out, and there by its mark")
call("POST", "tag", {"takes": ["s0", "s4", "s6"], "channel": "all", "to": None})
check("s0" in line(C) and "radio" in collection.load(USER) and "s0" not in collection.load(USER)["radio"], "the tag taken away: the marks decide again")
t = time.time()
c, j, _ = call("POST", "tag", {"takes": [f"s{i}" for i in range(12)] * 9, "channel": "all", "to": "in"})
check(c == 200 and time.time() - t < 3, f"a hundred at once in {time.time() - t:.2f} s")
collection.forget_takes(USER, OUT, ["s13"])
check("s13" in collection.load(USER)["radio"], "a take that is there keeps its tag")

# ---- the line under the owner's hand
j = call("GET", "plan", q={"c": C})[1]
ids = [i["id"] for i in j["items"]]
c, j, _ = call("POST", "plan", {"c": C, "op": "move", "id": ids[5], "to": "next"})
check(c == 200 and j["items"][0]["id"] == ids[5], "a song moved to be the next")
c, j, _ = call("POST", "plan", {"c": C, "op": "drop", "id": ids[5]})
check(ids[5] not in [i["id"] for i in j["items"]] and len(j["items"]) >= 12, "taken out; the line stays long")
c, j, _ = call("POST", "plan", {"c": C, "op": "add", "take": "s14", "to": "next"})
check(c == 200 and j["items"][0]["take"] == "s14" and j["items"][0]["mine"] and call("GET", "why", q={"take": "s14", "c": C})[1]["gate"]["ok"], "a song of the Library's put next by hand, though no mark brought it")
S.turn(C)
check(S.plan(C)["items"][0]["take"] == "s14", "and it stays there when the line is made whole")
was = S.plan(C)["items"]
x = was[3]
c, j, _ = call("POST", "plan", {"c": C, "op": "add", "take": x["take"], "to": "next"})
now = [i["id"] for i in j["items"]]
check(c == 200 and j["items"][0]["take"] == x["take"] and x["id"] not in now and set(now) >= {i["id"] for i in was} - {x["id"]}, "a song that stands in the line already is moved by «Play it next», not heard twice; the others keep their places")
call("POST", "plan", {"c": C, "op": "drop", "id": now[0]})
t = next(i["take"] for i in S.plan(C)["items"][1:] if not i.get("mine"))
c, _, _ = call("POST", "take", {"name": t, "op": "jingle", "c": C})
its = [i for i in S.plan(C)["items"] if not i.get("mine")]
first = next((i for i in its if i["kind"] == "jingle"), None)
check(c == 200 and first and first["take"] == t and first["at"] - time.time() < 20 * 60 and not [i for i in its if i["take"] == t and i["kind"] == "song"], "the first jingle is heard in the line that stands, and airs as a song no more")
call("POST", "take", {"name": t, "op": "jingle", "c": C, "on": False})
check(not [i for i in S.plan(C)["items"] if i["kind"] == "jingle"], "taken back, it is a song again at once")
check(call("POST", "plan", {"c": C, "op": "add", "take": "s12"})[0] == 409, "never one with a 👎")
check(call("POST", "plan", {"c": C, "op": "skip"})[0] == 409, "Next on a channel that is not on the air says so")
call("POST", "take", {"name": "s14", "op": "never", "c": C})
check("s14" not in line(C), "Never again: gone from the line at once")
its = S.plan(C)["items"]
check(sum(i["seconds"] for i in its) >= 90 * 60 and all(its[k]["at"] <= its[k + 1]["at"] for k in range(len(its) - 1)), "ninety minutes and more, each with its time")
check(call("POST", "take", {"name": "s1", "op": "air_title", "title": "=Nice\u202e name"})[0] == 200 and any(i["title"] == "=Nice name" for i in S.turn(C, force=True)["items"] if i["take"] == "s1"), "a title for the air")

call("POST", "take", {"name": "s2", "op": "air_title", "title": "Another name"})
S.turn(C)
check({i["title"] for i in rp.get_json(S.cdir(C) / "plan.json")["items"] if i["take"] == "s2"} <= {"Another name"} and "s2" in {i["take"] for i in S.plan(C)["items"]}, "a title changed is in the line the air reads")

check(call("POST", "take", {"names": ["s7", "s8"], "op": "rights", "on": True})[0] == 409 and call("POST", "take", {"names": ["s7", "s8"], "op": "rights", "on": True, "sure": True})[0] == 200
      and S.station()["rights"] == ["s7", "s8"], "«I have the right to broadcast this» is said twice, for as many as are ticked")
call("POST", "take", {"names": ["s7", "s8"], "op": "rights", "on": False})
check(S.station()["rights"] == [], "and taken back")

# ---- the stand-ins, the log
S.reserve(C)
r = rp.get_json(S.cdir(C) / "reserve" / "reserve.json")["items"]
check(len(r) == 12 and all((S.cdir(C) / "reserve" / i["file"]).is_file() and (S.cdir(C) / "reserve" / i["mp3"]).is_file() for i in r), f"a dozen stand-ins copied apart ({len(r)})")
t = time.time()
check(S.reserve(C) == 0 and time.time() - t < 1.5, "nothing copied twice")
rows = [{"id": "x1", "air": "aa11", "take": "s1", "title": "=Nice name", "kind": "song", "class": "hit", "at": time.time() - 400, "seconds": 200, "how": "whole", "from": {"tower": 3}, "to": {"tower": 2}},
        {"heard": "aa11", "src": "tower", "start": 3, "end": 2, "of": 1, "kept": 1, "nets": 1, "hearts": 1, "love_nets": 1}, {"heard": "aa11", "src": "tower", "start": 3, "end": 2, "of": 1, "kept": 1, "nets": 1, "hearts": 1, "love_nets": 1}]
(S.cdir(C) / "air").mkdir(exist_ok=True)
with open(S.cdir(C) / "air" / "2026-12-26.jsonl", "a", encoding="utf-8") as f:
    f.write("".join(json.dumps(x) + "\n" for x in rows) + '{"half a li')
j = call("GET", "log", q={"c": C})[1]
check(j["rows"][-1]["hearts"] == 1 and j["rows"][-1]["start"] == 3, "the log: what sounded, who came and stayed; a sum said twice counts once")
csv_ = call("GET", "log", q={"c": C, "csv": "1"})[1].decode("utf-8-sig")
check("'=Nice name" in csv_, "as a table no spreadsheet runs as a formula")
check(S.stats(C)["s1"]["n"] == 1 and call("GET", "stats", q={"c": C})[1]["takes"], "and counted")
check("conf" in call("GET", "nginx", q={"domain": "radio.example.org"})[1] and call("GET", "nginx", q={"domain": "x;"})[0] == 400, "the nginx file")
check(call("GET", "edge.tar.gz", q={"domain": "radio.example.org"})[1][:2] == b"\x1f\x8b", "the edge's bundle")
c, j, _ = call("POST", "feed", {"url": "https://radio.example.org", "new": True, "sure": True})
check(c == 200 and len(j["token"]) > 30 and (S.root / "edge-token").stat().st_mode & 0o77 == 0, "a token for the server, shown once, the owner's file alone")
check(j["token"] not in json.dumps(call("GET", "state")[1]) + json.dumps(call("GET", "station")[1]) + (S.root / "station.json").read_text(), "and never again in any answer or setting")
call("POST", "feed", {"url": "", "sure": True})

# ---- what the room lists
c, j, _ = call("GET", "songs", q={"c": C})
rows = {r["take"]: r for r in j["rows"]}
check(c == 200 and rows["s13"]["class"] in ("hit", "regular", "new", "gold") and rows["s13"]["title"] and j["different"] >= 12, "the songs of a channel, each with its class")
check(all(r["say"] and r["why"] for r in j["rows"] if r["class"] == "no"), "and those that may not go out, each with the reason in words")
c, j, _ = call("GET", "songs", q={"want": "gem"})
c2, j2, _ = call("GET", "songs", q={"want": "gem,fire,star,like"})
check(c == 200 and 0 < j["songs"] < j2["songs"] and "rows" not in j, f"counted before a channel is made: by gems {j['songs']}, by every mark {j2['songs']}")
c, j, _ = call("GET", "songs", q={"newest": "1"})
check(c == 200 and j["songs"] and all(call("GET", "why", q={"take": r["take"], "c": C})[1]["gate"]["why"] not in ("voice", "private", "import") for r in j["songs"]), "the owner's latest, only what may go out")
c, j, _ = call("GET", "wave", q={"take": "s13"})
check(c == 200 and len(j["peaks"]) == 480 and max(j["peaks"]) == 100 and min(j["peaks"]) >= 0 and call("GET", "wave", q={"take": "s13"})[1] == j, "a song's shape for the foot of the room, made once")
check(call("GET", "wave", q={"take": "../s0"})[0] == 400 and call("GET", "wave", q={"take": "nowhere"})[0] == 404, "no path is a take")
c, j, _ = call("GET", "numbers", q={"c": C, "days": "7"})
check(c == 200 and isinstance(j["days"], list) and isinstance(j["top"], list), "the days in numbers")
check(set(call("GET", "lists")[1]) == {"workspaces", "albums"}, "workspaces and albums to choose from")
check(radio.CHANNELS_MAX == 8 and call("GET", "state")[1]["limits"]["channels"] == 8, "up to eight channels")

# ---- the switch: a setting like any other, it touches no air
check(call("GET", "switch")[1]["on"] is True, "a station that was there before the switch keeps its room")
check(call("POST", "switch", {"on": False}, GUEST)[0] == 200 and call("GET", "state")[1]["shown"] is False and call("POST", "switch", {"on": "yes"})[0] == 400, "off and on, no key wanted; only yes or no")
check((S.root / "run" / "orders.json").exists() is False or "switch" not in (S.root / "run" / "orders.json").read_text(), "it writes no order to the air")
os.environ["RUACH_RADIO_PORT"], os.environ["LAB_HOST_RADIO"] = str(17790 + os.getpid() % 200), "127.0.0.1"
port = call("POST", "switch", {"on": True})[1]["port"]
h = http.client.HTTPConnection("127.0.0.1", port, timeout=8)
h.request("GET", "/api/radio/state")
h.getresponse().read()
ev = http.client.HTTPConnection("127.0.0.1", port, timeout=8)
ev.request("GET", "/api/radio/events")
ev_ = ev.getresponse()
ev_.read1(65536)
c, j, _ = call("POST", "switch", {"on": False})
try:
    socket.create_connection(("127.0.0.1", port), timeout=2).close()
    shut = False
except OSError:
    shut = True
check(port and c == 200 and j["port"] is None and radio_room.port() is None and shut, "off: the room's port is closed")
try:
    h.request("GET", "/api/radio/state")
    code = h.getresponse().status
except (OSError, http.client.HTTPException):
    code = 0
t = time.time()
try:
    while ev_.read1(65536):
        pass
except (OSError, http.client.HTTPException):
    pass
check(code in (0, 503) and time.time() - t < 6, "and a window that stood open on it gets no more")
shutil.copytree(OUT / "s13", OUT / "s20", ignore=shutil.ignore_patterns("air.json"))
(OUT / "s20" / "meta.json").write_text(json.dumps({"title": "Song 20", "model": "RS-FTW-4.6B-Q8_0", "created": 1790000020}))
time.sleep(4)
m = collection.load(USER)
collection.save(USER, dict(m, gems=m["gems"] + ["s20"]))
S.want_prep(["s20"])
time.sleep(8)
check(not S.awake() and not (OUT / "s20" / "air.json").exists(), "off and nothing on the air: no song is measured")
rk.put(S.root / "run" / "orders.json", {"on": {C: True}, "boot": rk.boot_id()})
check(S.awake(), "but what is on the air is served on")
rk.put(S.root / "run" / "orders.json", {"on": {}, "boot": rk.boot_id()})
check(call("POST", "switch", {"on": True})[1]["port"] == port, "on again: the same door")
said = []
for on in (False, True) * 6:                                        # a hand that plays with the switch: two orders at once
    said.append(threading.Thread(target=call, args=("POST", "switch", {"on": on})))
    said[-1].start()
    time.sleep(0.03)
for x in said:
    x.join(20)
check(call("POST", "switch", {"on": True})[1]["port"] == port and len(radio_room.AT["doors"]) == 1, "off and on in haste: one door, its own")
t = time.time()
while not (OUT / "s20" / "air.json").exists() and time.time() - t < 30:
    time.sleep(0.3)
check((OUT / "s20" / "air.json").exists(), f"and the new song is measured, in {time.time() - t:.0f} s")
other, lan = call("GET", "state", peer=GUEST)[1]["address"], call("GET", "state")[1]["address"]
check(other == "" and (lan == "" or (radio.own_address(lan) and not lan.startswith("127."))), "the state says by what address the others at home reach this machine")

# ---- the third service: only this Studio's own unit
u = T / "cfg" / "systemd" / "user" / radio.UNIT
u.parent.mkdir(parents=True)
os.environ["XDG_CONFIG_HOME"] = str(T / "cfg")
check(not S.unit_here(), "no unit installed: the keeper is begun as a process")
u.write_text("ExecStart=/elsewhere/.venv/bin/python /elsewhere/lab/radio_keeper.py --wait\n")
check(not S.unit_here(), "another Studio's unit is not ours to start")
u.write_text(f"ExecStart={T}/.venv/bin/python {T}/lab/radio_keeper.py --wait\n")
check(S.unit_here() and not radio.at("claude").unit_here(), "our own is, and never for a test page's station")
del os.environ["XDG_CONFIG_HOME"]

# ---- a scope of its own
c, j, _ = call("POST", "station", {"name": "Probe"}, q={"scope": "claude"})
check(c == 200 and (USER / "radio-claude" / "station.json").is_file() and S.station()["name"] == "Mine" and j["station"]["stream"]["port"] == 8100, "a test page's station lives apart, on another port")
check(call("POST", "feed", {"on": True, "sure": True}, q={"scope": "claude"})[0] == 400, "and is never fed to a server")
check(call("GET", "state", q={"scope": "../x"})[0] == 400, "a scope is no path")
check(call("POST", "switch", {"on": True}, peer="169.254.7.7", q={"scope": "g1"})[0] == 401 and not (USER / "radio-g1").exists(), "and a guest makes no folder by naming one")
for n, r in enumerate(("state", "switch", "songs", "lists", "wave", "numbers", "pair", "station", "channel", "plan", "takes", "why", "log", "stats", "chain", "nginx", "edge.tar.gz", "reach", "logo", "cover", "hear", "tray", "look", "ready")):
    q = {"take": "s0", "c": C, "domain": "radio.example.org", "url": "http://127.0.0.1:1"}
    got = [call("GET", r, peer=peer, q=dict(q, scope=f"zz{n}{k}"))[0] for k, peer in enumerate((GUEST, "127.0.0.1"))]
    if r in ("wave", "cover", "edge.tar.gz"):
        check(got == [401 if r == "edge.tar.gz" else 404, 404], f"GET {r} with an invented name: no ({got})")
check(not list(USER.glob("radio-zz*")), "and no GET with an invented name leaves a folder")
check(call("GET", "edge.tar.gz", peer=GUEST, q={"domain": "radio.example.org"})[0] == 401 and call("GET", "nginx", peer=GUEST, q={"domain": "radio.example.org"})[0] == 401, "the files for the owner's server want his key")

# ---- the room's port
port = radio_room.start(T, lambda s: None)


def web(method, path, body=None, head=None):
    h = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    h.request(method, path, json.dumps(body) if body is not None else None, head or {})
    r = h.getresponse()
    return r.status, r.read(), dict(r.getheaders())


check(web("GET", "/")[0] == 200 and web("GET", "/api/radio/state")[0] == 200, f"the room stands on a port of its own ({port})")
check(radio_room.start(T, lambda s: None) == port, "asked to open twice, it stands once")
face = next(p.name for p in sorted((Path(radio_room.__file__).resolve().parent / "fonts").glob("*.woff2")))
r = web("GET", "/fonts/" + face)
check(r[0] == 200 and r[2]["Content-Type"] == "font/woff2" and all(web("GET", "/fonts/" + x)[0] == 404 for x in ("../radio.py", "%2e%2e/radio.py", "OFL.txt", ".x.woff2")), "the Studio's own faces, by name and nothing beside them")
for p in ("/props", "/lab/health", "/health", "/settings", "/api/v1/songs", "/../user/collection.json", "/radio/state", "/index.html"):
    check(web("GET", p)[0] == 404, f"GET {p} → 404")
check(web("GET", "/api/radio/state", head={"Host": "evil.example"})[0] == 403 and web("POST", "/api/radio/air", {"on": True}, {"Sec-Fetch-Site": "cross-site"})[0] == 403, "another site's page and a name of an attacker's: refused")
check(web("POST", "/api/radio/air", {"on": True, "c": C}, {"X-Ruach-Peer": "169.254.7.7"})[0] == 401, "a visitor of the https door is a visitor")
check(web("GET", "/api/radio/state", head={"X-Ruach-Peer": "8.8.8.8"})[0] == 403, "and a stranger is not let in")
was, body = S.station()["name"], b'{"name":"Taken"}'
raw = b"".join(x % len(body) + body for x in (b"POST /api/radio/station HTTP/1.1\r\nHost: 127.0.0.1\r\nContent-Length: %d\r\n\r\n",))
for how, first in (("the body of a GET", b"GET /api/radio/state HTTP/1.1\r\nHost: 127.0.0.1\r\nX-Ruach-Peer: 169.254.7.7\r\nContent-Length: %d\r\n\r\n" % len(raw)),
                   ("the pieces of a POST", b"POST /api/radio/air HTTP/1.1\r\nHost: 127.0.0.1\r\nX-Ruach-Peer: 169.254.7.7\r\nTransfer-Encoding: chunked\r\n\r\n"),
                   ("the line of a visitor", b"GET /api/radio/lists HTTP/1.1\r\nHost: 127.0.0.1\r\nX-Ruach-Peer: 127.0.0.1\r\n\r\n")):
    ask(port, "", raw=first + raw, timeout=2)
    check(S.station()["name"] == was, f"an order hidden in {how} behind the https door is no order of the owner's")
for how, first in (("a line that ends in a bare LF", b"GET /api/radio/state HTTP/1.1\nX-Ruach-Peer: 127.0.0.1\r\nHost: 127.0.0.1\r\nX-Ruach-Peer: 169.254.7.7\r\n\r\n"),
                   ("a whole order before the door's CRLF", raw.replace(b"\r\n", b"\n") + b"GET / HTTP/1.1\r\nHost: 127.0.0.1\r\nX-Ruach-Peer: 169.254.7.7\r\n\r\n"),
                   ("a request of 1991", b"GET /api/radio/state\n\n"),
                   ("two names for one visitor", b"GET /api/radio/state HTTP/1.1\r\nHost: 127.0.0.1\r\nX-Ruach-Peer: 127.0.0.1\r\nX-Ruach-Peer: 169.254.7.7\r\n\r\n")):
    b = ask(port, "", raw=first, timeout=2)
    check(b[0] == 400 and b'"me"' not in b[2] and S.station()["name"] == was, f"{how}: refused, and nobody becomes the owner by it")
quiet = []
for _ in range(radio_room.LINES + 60):
    s = socket.create_connection(("127.0.0.1", port), timeout=2)
    quiet.append(s)
time.sleep(1)
check(threading.active_count() < radio_room.LINES + 40, f"three hundred silent lines take the lab {threading.active_count()} threads, no more")
for s in quiet:
    s.close()
time.sleep(1)
check(web("GET", "/api/radio/state")[0] == 200, "and when they go, the room answers")


class Door:
    """a caller of the lab's own port"""

    def __init__(self, at, said):
        self.client_address, self.headers, self.out, self.wfile = (at, 1), {"X-Remote-Addr": said} if said else {}, b"", self
        self.send_response = self.send_header = lambda *a: None
        self.end_headers = lambda: None

    def write(self, b):
        self.out += b


for at, said, may in (("127.0.0.1", "", True), ("127.0.0.1", "169.254.7.7", False), ("169.254.7.7", "127.0.0.1", False)):
    d = Door(at, said)
    radio.http(d, "GET", "/radio/pair", {}, None)
    check((b'"code"' in d.out) == may, f"the lab's own port, a caller at {at} who names {said or 'nobody'}: the six digits {'shown' if may else 'not shown'}")
check(web("GET", f"/api/radio/monitor.mp3?c={C}")[0] == 404, "the monitor of a channel that is off")
h = http.client.HTTPConnection("127.0.0.1", port, timeout=8)
h.request("GET", "/api/radio/events")
r = h.getresponse()
b = r.read(400)
call("POST", "station", {"name": "Changed"})
t, got = time.time(), b
while b'"Changed"' not in got and time.time() - t < 6:
    got += r.read1(65536)
check(b"event: state" in b and b'"Changed"' in got, "its changes come by themselves")
h.close()
crowd = []
for _ in range(26):
    s = socket.create_connection(("127.0.0.1", port), timeout=5)
    s.sendall(b"GET /api/radio/events HTTP/1.1\r\nHost: 127.0.0.1\r\nX-Ruach-Peer: 169.254.7.7\r\n\r\n")
    crowd.append((s, s.recv(12)))
s = socket.create_connection(("127.0.0.1", port), timeout=5)
s.sendall(b"GET /api/radio/events HTTP/1.1\r\nHost: 127.0.0.1\r\n\r\n")
check([b for _, b in crowd].count(b"HTTP/1.1 200") == 16 and s.recv(12) == b"HTTP/1.1 200", "guests may crowd at the room's window, the owner still finds his place")
for x in [x for x, _ in crowd] + [s]:
    x.close()

# ---- what a disk, a hand or a clock breaks
(OUT / "s1" / "air.json").write_text("[1, 2]")
r = rp.get_json(OUT / "s2" / "air.json")
(OUT / "s2" / "air.json").write_text(json.dumps(dict(r, cue_in="x", gain_db=500)))
S.picks.clear()
check(call("POST", "plan", {"c": C, "op": "again"})[0] == 200, "two measures broken: the channel's line is dealt all the same")
check({"s1", "s2"} <= line(C) and rp.record(rp.get_json(OUT / "s2" / "air.json")), "and the two are measured anew")
rk.put(S.cdir(C) / "plan.json", {"slot": "x", "of": [], "items": [7, {"id": 5}, {"id": "a", "take": "s1"}]})
check(len(S.turn(C)["items"]) >= 12 and all(isinstance(i["id"], str) for i in S.plan(C)["items"]), "a line of nonsense is dealt anew")
(S.cdir(C) / "reserve" / "reserve.json").write_text('{"items": [{"take": 5}, 3]}')
check(call("GET", "state")[0] == 200 and S.reserve(C) > 0 and S.stands(C), "so are the stand-ins")
d = S.cdir(C) / "air"
shutil.rmtree(d, ignore_errors=True)
d.mkdir()
S.logs.clear()
for n in range(70):
    day = f"2026-0{1 + n // 28}-{1 + n % 28:02d}"
    at = time.mktime(time.strptime(day, "%Y-%m-%d")) + 3600
    (d / f"{day}.jsonl").write_text(json.dumps({"id": f"i{n}", "air": f"a{n}", "take": "s3", "title": "Song 3", "kind": "song", "at": at, "seconds": 200, "from": {"tower": 3}, "to": {"tower": 2}}) + "\n{torn\n" +
                                    json.dumps({"heard": f"a{n}", "src": "tower", "start": 3, "end": 2, "of": 1, "kept": 1, "nets": 1, "hearts": 1, "love_nets": 1}) + "\n")
check(len(S.read_logs(C)["rows"]) == radio.LOG_DAYS and S.log(C, "2026-01-02")[0]["hearts"] == 1 and len(S.log(C, "2026-01-02")) == 1, f"of seventy days {radio.LOG_DAYS} are held in memory, and an older one still opens")
(d / "2026-06-01.jsonl").write_text(json.dumps({"id": "new", "air": "n", "take": "s3", "kind": "song", "at": time.time() + 9e6, "seconds": 200}) + "\n")
check(len(S.read_logs(C)["rows"]) == radio.LOG_DAYS and S.turn(C)["items"], "a new day puts the oldest out; a line written under a clock that ran ahead stops nothing")
real, back = time.time, time.time() - 86400
time.time = lambda: back
n = S.plan(C)["items"]
rk.put(S.cdir(C) / "plan.json", {"items": n[:1], "slot": 0})
t, until = time.monotonic(), 30
while time.monotonic() - t < until and len(S.plan(C)["items"]) < 12:
    time.sleep(0.5)
time.time = real
check(len(S.plan(C)["items"]) >= 12, f"the clock set back a day: the line is filled all the same, in {time.monotonic() - t:.0f} s")

# ---- a channel goes, never one on the air
rk.put(S.root / "run" / "orders.json", {"on": {P: True}, "boot": rk.boot_id()})
check(call("POST", "channel", {"op": "remove", "c": P})[0] == 400, "a channel on the air is not removed")
rk.put(S.root / "run" / "orders.json", {"on": {}, "boot": rk.boot_id()})
S.reserve(P)
check(S.stands(P), "it has stand-ins")
check(call("POST", "channel", {"op": "remove", "c": P})[0] == 200 and not (S.root / "channels" / P).exists() and list((S.root / "removed").iterdir()), "off the air it goes, its log and settings laid aside")
d = next((S.root / "removed").iterdir())
check((d / "channel.json").is_file() and not (d / "reserve").exists(), "the copies of its stand-ins do not stay on the disk")
shutil.rmtree(T, ignore_errors=True)
print("radio_lab:", "FAILED" if FAILED else "all good", flush=True)
os._exit(1 if FAILED else 0)
