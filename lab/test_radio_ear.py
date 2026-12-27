"""HERESY 3519 · the owner's ear before the air and what follows from it (lab/radio.py, radio_ear.py): a take heard whole and its joint with the next one, the new songs that
wait, approved, put away and to the trash only at his word; interludes, never two short things running; his word that no unpublished voice sings; songs with long
silences; a line that is dealt anew when songs come; a port an outgoing line holds.   .venv/bin/python lab/test_radio_ear.py"""
import http.client
import io
import json
import math
import os
import random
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
import radio_ear
import radio_ports
import radio_prep as rp
import radio_room
import radio_rota as rr
from test_radio_kit import FAILED, check

T = Path(tempfile.mkdtemp(prefix="radio-ear-"))
OUT, USER, SR = T / "outputs", T / "user", 48000
USER.mkdir()


def beat(sec, f, bpm=120, a=0.25):
    """a tune with a drum on every beat and a deeper one on the first of four"""
    t = np.arange(int(sec * SR)) / SR
    x = a * 0.4 * (np.sin(2 * math.pi * f * t) + 0.5 * np.sin(4 * math.pi * f * t)) * (0.8 + 0.2 * np.sin(2 * math.pi * t * bpm / 480))
    n = int(0.12 * SR)
    hit = np.exp(-np.arange(n) / (0.02 * SR))
    for k in range(int(sec * bpm / 60)):
        i = int(k * 60 / bpm * SR)
        m = min(n, len(x) - i)
        x[i:i + m] += a * (np.sin(2 * math.pi * (55 if k % 4 == 0 else 180) * np.arange(m) / SR) * (2 if k % 4 == 0 else 0.8) * hit[:m])
    return np.stack([x, x * 0.95], 1).astype(np.float32)


def take(name, x, req=None, meta=None, made=1790000000):
    d = OUT / name
    d.mkdir(parents=True)
    sf.write(d / "audio.flac", x, SR, subtype="PCM_24")
    (d / "request.json").write_text(json.dumps(dict({"style": "rock, male vocal", "lyrics": f"[verse]\nthe words of the song named {name} are here"}, **(req or {}))), encoding="utf-8")
    (d / "meta.json").write_text(json.dumps(dict({"title": f"Song {name}", "model": "RS-FTW-4.6B-Q8_0", "created": made}, **(meta or {}))), encoding="utf-8")


for i in range(8):
    take(f"s{i}", beat(40 + i, 220 + 20 * i))
take("inst", beat(150, 262), {"style": "ambient, instrumental, 120 bpm", "lyrics": "", "abc": "X:1\nM:4/4\nQ:1/4=120\nK:C\nCDEF"})
take("inst2", beat(35, 330), {"style": "ambient, instrumental", "lyrics": "[instrumental]", "abc": "X:1\nK:C\nCDEF"})
hole = np.concatenate([beat(30, 200), np.zeros((37 * SR, 2), np.float32), beat(30, 210)])
take("hole", hole)
take("orphan", beat(41, 240), {"parent": "gone-for-good", "semantic_tokens": "1,2"})
take("orphan2", beat(41, 245), {"parent": "gone-for-good", "semantic_tokens": "1,2", "loras": [{"id": "voice-ru-m-somebody/x.safetensors", "ar": 1}]})
take("lora", beat(42, 250), {"loras": [{"id": "duduk-yt-r16/x.safetensors", "ar": 0.3, "nar": 0.3}]})
take("ira", beat(43, 255), meta={"model": "IRAEv2-BF16"})
take("child", beat(44, 257), {"parent": "lora"})
MARKS = {"ratings": {f"s{i}": 1 for i in range(8)}, "gems": ["hole", "orphan", "orphan2", "lora", "ira", "child"], "workspaces": {"New": []}}
collection.save(USER, dict(collection.load(USER), **MARKS))
radio.setup(T, OUT, lambda: USER)
S = radio.at("")


def call(method, route, body=None, q=None, peer="127.0.0.1", headers=None):
    code, data, ctype, more = radio.answer(method, route, q or {}, json.dumps(body).encode() if body is not None else b"", headers or {}, peer)
    return code, json.loads(data) if ctype.startswith("application/json") else data, dict(more)


def marks(**k):
    m = collection.load(USER)
    m.update(k)
    collection.save(USER, m)


def settle(c):
    t = time.time()
    call("POST", "plan", {"c": c, "op": "again"})
    while (S.rows(S.channel(c))[1] or S.prep_want or S.prep_work) and time.time() - t < 60:
        time.sleep(0.2)
    call("POST", "plan", {"c": c, "op": "again"})
    return [i for i in S.plan(c)["items"]]


C = call("POST", "channel", {"op": "make", "fields": {"name": "Ear"}})[1]["channel"]["id"]
items = settle(C)
no = S.pools[C]["no"]

# ---- a song that broke off
check("hole" not in {i["take"] for i in items} and no["hole"]["why"] == "silence" and "silent" in no["hole"]["say"], f"37 s of nothing inside: kept off, in words «{no['hole']['say']}»")
call("POST", "tag", {"takes": ["hole"], "channel": C, "to": "in"})
its = {i["take"]: i for i in settle(C)}
check("hole" in its and 60 < its["hole"]["seconds"] < 64, f"put on by hand it plays, its silence cut to two seconds ({its.get('hole', {}).get('seconds')} s of 97)")
S.reserve(C)
r = next((x for x in S.stands(C) if x["take"] == "hole"), None)
y = sf.read(str(S.cdir(C) / "reserve" / r["file"]))[0] if r else np.zeros((SR, 2))
check(r is not None and abs(len(y) / SR - 62) < 0.5 and r["air"].get("holes") == [h for h in r["air"]["holes"]] and r["seconds"] < 63, f"its stand-in holds no long silence at all ({len(y) / SR:.1f} s)")
check(call("GET", "wave", q={"take": "hole"})[1]["seconds"] < 64, "nor does its shape in the foot of the room")
call("POST", "tag", {"takes": ["hole"], "channel": C, "to": None})

# ---- his word on a take whose source is gone
check(no["orphan"]["why"] == "parent" and no["orphan2"]["why"] == "voice", "what it was made from is gone: off, as shipped; a recipe that names an unpublished voice is off for that")
c, j, _ = call("POST", "take", {"names": ["orphan", "orphan2"], "op": "vouch", "on": True})
check(c == 409 and j["ask"] == "sure" and "orphan" not in S.station()["vouched"], "his word is asked twice")
c, j, _ = call("POST", "take", {"names": ["orphan", "orphan2"], "op": "vouch", "on": True, "sure": True})
check(c == 200 and list(j["still"]) == ["orphan2"] and j["still"]["orphan2"]["why"] == "voice", "said: it opens this door, and never the one of an unpublished voice")
got = {i["take"] for i in settle(C)}
check("orphan" in got and "orphan2" not in got, "the one plays")
rows = {x["take"]: x for x in call("GET", "songs", q={"c": C})[1]["rows"]}
check(rows["orphan"].get("vouched") and call("GET", "why", q={"take": "orphan", "c": C})[1]["vouched"] and "vouched" not in rows["s1"], "and shows his word and its day")
check(call("GET", "station", peer="192.0.2.7")[1]["station"].get("vouched") is None, "a guest does not read whom he vouched for")
import onair
a = onair.Air.__new__(onair.Air)
a.id, a.outputs, a.dir = C, OUT, S.cdir(C)
a.gate_ = rp.Gate(T, OUT, None, vouched=S.station()["vouched"])
check(a.file_of({"id": "x", "kind": "song", "take": "orphan"})[0] is not None and a.file_of({"id": "x", "kind": "song", "take": "orphan2"})[0] is None, "the air itself knows it too")
b = (OUT / "orphan" / "request.json").read_text()
(OUT / "orphan" / "request.json").write_text(json.dumps(dict(json.loads(b), style="another")))
check(S.gate().may("orphan", C)["why"] == "parent", "a recipe that changed wants his word anew")
(OUT / "orphan" / "request.json").write_text(b)
call("POST", "take", {"names": ["orphan"], "op": "vouch", "on": False})
check(S.gate().may("orphan", C)["why"] == "parent", "and he may take it back")

# ---- hearing before the air
KEY = None
check(call("GET", "hear", q={"take": "s0"}, peer="192.0.2.7")[0] == 401 and call("GET", "tray", q={"c": C}, peer="192.0.2.7")[0] == 401, "the pre-listen is the owner's, not every guest's")
os.environ["RUACH_RADIO_PORT"], os.environ["LAB_HOST_RADIO"] = str(21790 + os.getpid() % 200), "127.0.0.1"
port = radio_room.start(T, lambda s: None)


def web(path, head=None, method="GET"):
    h = http.client.HTTPConnection("127.0.0.1", port, timeout=30)
    h.request(method, path, headers=head or {})
    r = h.getresponse()
    return r.status, r.read(), dict(r.getheaders())


whole = (OUT / "s0" / "audio.flac").read_bytes()
r = web("/api/radio/hear?take=s0")
check(r[0] == 200 and r[1] == whole and r[2]["Content-Type"] == "audio/flac" and r[2]["Accept-Ranges"] == "bytes", "a take whole, as it lies there, on no air at all")
r = web("/api/radio/hear?take=s0", {"Range": "bytes=1000-1999"})
check(r[0] == 206 and r[1] == whole[1000:2000], "any place of it at once (Range)")
check(web("/api/radio/hear?take=../s0")[0] == 404 and web("/api/radio/hear?take=nowhere")[0] == 404, "no path is a take")
t = time.time()
r = web(f"/api/radio/hear?take=s0&next=s1&c={C}&before=5&after=7")
x, sr = sf.read(io.BytesIO(r[1]))
at = float(r[2]["X-Radio-Joint"])
aa, bb = rp.get_json(OUT / "s0" / "air.json"), rp.get_json(OUT / "s1" / "air.json")
k = int(at * SR)
want = sf.read(str(OUT / "s1" / "audio.flac"))[0][int(bb["cue_in"] * SR) + 4800:][:SR] * 10 ** (bb["gain_db"] / 20)
check(r[0] == 200 and sr == SR and abs(at - 5) < 0.05 and abs(len(x) / SR - 12) < 0.05, f"the joint of two songs as one sound, in {time.time() - t:.1f} s: the next enters at {at} s")
best = max(float(np.dot(x[k + 4800 + o:][:SR, 0], want[:, 0])) / (np.linalg.norm(x[k + 4800 + o:][:SR, 0]) * np.linalg.norm(want[:, 0])) for o in range(-4, 5))
check(best > 0.999 and abs(20 * math.log10(np.std(x[k + 4800:][:SR]) / np.std(want))) < 0.05, "it is the very joint of the air: the next song on its sample and at its level")
check(not any((T / "user" / "radio" / "run").glob("*")) if (T / "user" / "radio" / "run").is_dir() else True, "nothing was put on the air for it")

# ---- the new songs wait
c, j, _ = call("POST", "channel", {"c": C, "fields": {"admit": "new"}})
check(c == 200 and call("POST", "channel", {"c": C, "fields": {"admit": "x"}})[0] == 400 and "s1" in {i["take"] for i in settle(C)}, "«new songs through my ear»: what played already plays on")
for n in ("n1", "n2", "n3"):
    take(n, beat(45, 300), {"lyrics": f"[verse]\nfirst words are quite another matter {n}\n[chorus]\nthe chorus of the song called {n}"}, made=time.time())
(T / "lab" / "cache").mkdir(parents=True)
(T / "lab" / "cache" / "n1.timing.json").write_text(json.dumps({"rows": [{"text": "first words are quite another matter n1", "start": 6.0, "end": 9.0}, {"text": "the chorus of the song called n1", "start": 20.0, "end": 24.0}]}))
marks(fire=["n1", "n2", "n3"])
got = {i["take"] for i in settle(C)}
check(not {"n1", "n2", "n3"} & got and S.pools[C]["waiting"] == 3 and "ear" not in S.pools[C]["refused_by"], "three new ones, though marked with a fire: they wait, and are counted as waiting")
check(S.takes()["waits"]["n1"] == {C: "ear"} and C not in S.takes()["takes"].get("n1", {}), "the Librarian says so too")
S.reserve(C)
check(not {"n1", "n2", "n3"} & {x["take"] for x in S.stands(C)}, "none of them is a stand-in")
c, j, _ = call("GET", "tray", q={"c": C})
row = next(x for x in j["rows"] if x["take"] == "n1")
names = {p["name"]: p["at"] for p in row["places"]}
check(len(j["rows"]) == 3 and j["after"]["take"] and names["first word"] == 5.0 and names["chorus"] == 19.0 and "strongest" in names and names["end"] > 25, f"the tray: each with its places for a hurried ear {names}, and the song it would follow")
c, j, _ = call("POST", "ear", {"c": C, "takes": ["n1"], "op": "approved", "next": True})
check(c == 200 and S.plan(C)["items"][0]["take"] == "n1" and j["waiting"] == 2, "approved: next in the line")
c, j, _ = call("POST", "ear", {"c": C, "takes": ["n2"], "op": "rejected", "why": "the voice breaks"})
check(c == 200 and "n2" not in {i["take"] for i in settle(C)} and (OUT / "n2").is_dir(), "put away: never on this air, and the take stays in the Library")
rows = {x["take"]: x for x in call("GET", "songs", q={"c": C})[1]["rows"]}
check(rows["n2"]["why"] == "rejected" and rows["n2"]["note"] == "the voice breaks" and call("GET", "tray", q={"c": C, "rejected": "1"})[1]["rejected"][0]["why"] == "the voice breaks", "with its reason, where he looks for it")
check(call("POST", "plan", {"c": C, "op": "add", "take": "n2"})[0] == 409, "nor does a hand put it into the line by mistake")
check(call("POST", "ear", {"c": C, "takes": ["n3"], "op": "rejected", "trash": True})[0] == 409 and (OUT / "n3").is_dir(), "to the trash only when he says it twice")
c, j, _ = call("POST", "ear", {"c": C, "takes": ["n3"], "op": "rejected", "trash": True, "sure": True})
check(j["trash"]["moved"] == ["n3"] and not (OUT / "n3").exists() and list((T / "trash").glob("*/n3/meta.json")), "then by the Studio's usual road, from which it comes back")
call("POST", "ear", {"c": C, "takes": ["n2"], "op": "back"})
check(next(x for x in call("GET", "tray", q={"c": C})[1]["rows"])["take"] == "n2", "thought better of: it waits again")
call("POST", "tag", {"takes": ["n2"], "channel": C, "to": "in"})
check("n2" in {i["take"] for i in settle(C)}, "put on with the headphones: heard already, it plays")
marks(workspaces={"New": ["s3"], "Mine": []})
D = call("POST", "channel", {"op": "make", "fields": {"name": "Own", "sources": [{"kind": "own"}, {"kind": "marks", "want": ["like"], "styles": []}]}})[1]["channel"]["id"]
ch = dict(S.channel(D), workspace="New")
S.save_channel(ch)
take("made", beat(46, 310), made=time.time())
marks(workspaces={"New": ["made", "s3"]})
got = {i["take"] for i in settle(D)}
check("made" not in got and "s3" in got and S.pools[D]["waiting"] == 1, "as shipped only what the station made by itself waits; a song he liked himself does not")
call("POST", "channel", {"c": D, "fields": {"admit": "none"}})
check("made" in {i["take"] for i in settle(D)}, "«straight on the air»: nothing waits")
c, j, _ = call("GET", "songs", q={"find": "song S5", "c": C})
check([x["take"] for x in j["songs"]] == ["s5"] and call("POST", "plan", {"c": C, "op": "add", "take": "s5", "tag": True})[0] == 200 and S.marks()["radio"]["s5"][C] == "in", "a song of the whole Library found by a word, onto the channel and into the line at once")

# ---- another station: no song of an adapter or of a merge
for t, w in (("lora", "lora"), ("ira", "merge"), ("child", "lora"), ("s1", "")):
    check(S.gate().may(t, C, sent=True)["why"] == w and S.gate().may(t, C)["ok"], f"sent elsewhere, {t}: {'may' if not w else 'stays at home, ' + w}")

# ---- interludes
was = [i["id"] for i in S.plan(C)["items"]]
c, j, _ = call("POST", "take", {"name": "inst", "op": "interlude", "c": C})
line = S.plan(C)["items"]
k = [n for n, i in enumerate(line) if i["kind"] == "interlude"]
check(k and 0 < k[0] <= 6 and [i["id"] for i in line if i["kind"] != "interlude"][:len(was)] == was, f"the first interlude he marks is set into the line that stands, after a block of songs (at {k[:3]}), and no song changes its place")
c2 = call("POST", "channel", {"c": C, "fields": {"interlude": {"every": 0}}})[0]
check(c2 == 200 and [i["id"] for i in S.plan(C)["items"]][:len(was)] == was, "none wanted: they leave the line at once")
call("POST", "channel", {"c": C, "fields": {"interlude": {"every": 4}}})
check(c == 200 and 30 <= j["seconds"] <= 60 and j["piece"]["piece"] == "bars", f"half a minute to a minute cut from an instrumental ({j.get('seconds')} s from {j.get('piece', {}).get('cue_in')})")
p = S.piece_of("inst")
off = [abs(v / 0.5 - round(v / 0.5)) * 0.5 for v in (p["cue_in"], p["next_at"])]
check(max(off) < 0.05 and abs((p["next_at"] - p["cue_in"]) / 2 - round((p["next_at"] - p["cue_in"]) / 2)) < 0.03, f"from beat to beat, whole bars ({p['cue_in']} to {p['next_at']}: {max(off) * 1000:.0f} ms off)")
c, j, _ = call("POST", "take", {"name": "inst2", "op": "interlude", "c": C})
check(c == 200 and j["piece"]["piece"] == "whole", "a short one goes whole")
c, j, _ = call("POST", "take", {"name": "s2", "op": "interlude", "c": C})
check(c == 400 and "sings" in j["error"], f"a song that is sung is none: «{j.get('error')}»")
check(call("POST", "take", {"name": "s2", "op": "interlude", "c": C, "piece": [5, 25]})[0] == 200 and call("POST", "take", {"name": "s2", "op": "interlude", "c": C, "on": False})[0] == 200, "but by his own seconds")
items = settle(C)
kinds = [i["kind"] for i in items]
k = [n for n, x in enumerate(kinds) if x == "interlude"]
check(k and all(b - a >= 5 for a, b in zip(k, k[1:])) and k[0] >= 4 and {items[n]["take"] for n in k} <= {"inst", "inst2"}, f"one after every block of four songs ({kinds[:16]})")
check(all(items[n]["air"]["cue_in"] == S.piece_of(items[n]["take"])["cue_in"] for n in k) and all(20 < items[n]["seconds"] < 61 for n in k), "each with the piece it plays")
x, rec = a.file_of(items[k[0]])
check(x is not None and rec["cue_in"] == items[k[0]]["air"]["cue_in"], "which the air takes as it is")
call("POST", "take", {"name": "s7", "op": "jingle", "c": C})
items = settle(C)
pairs = [(x["kind"], y["kind"]) for x, y in zip(items, items[1:])]
check(any(i["kind"] == "jingle" for i in items) and not any(x in rr.SHORT and y in rr.SHORT for x, y in pairs), "with jingles too: never two short things running")
n = next(n for n in range(1, len(items) - 1) if items[n - 1]["kind"] in rr.SHORT and items[n]["kind"] == "song")
for i in items[n:]:
    if i["kind"] == "song":
        call("POST", "plan", {"c": C, "op": "drop", "id": i["id"]})
    else:
        break
items = S.plan(C)["items"]
check(not any(x["kind"] in rr.SHORT and y["kind"] in rr.SHORT for x, y in zip(items, items[1:])), "nor when he takes the songs between them out")
check(call("POST", "channel", {"c": C, "fields": {"interlude": {"every": 0}}})[0] == 200 and not any(i["kind"] == "interlude" for i in settle(C)), "nought: none by itself")

CH = {"id": "a", "clock": {"default": list(rr.CLOCK)}, "rules": {}, "new": {}, "interlude": {"every": 4}}
rnd = random.Random(3)
START = 1798300000.0
rows_ = [{"take": f"t{i}", "title": f"S{i}", "family": f"f{i}", "seconds": rnd.uniform(120, 260), "marks": ["like"], "tag": None, "voice": rnd.choice(["male", "female", "none"]), "energy": rnd.randint(1, 5), "styles": [f"y{i % 9}"],
          "created": START - 9e6, "from": ["marks"], "kind": "song"} for i in range(80)]
rows_ += [{"take": f"t{i}", "title": f"S{i}", "family": f"f{i}", "seconds": 40.0, "marks": [], "tag": None, "voice": "none", "energy": 3, "styles": [], "created": START - 9e6, "from": ["interlude"], "kind": "interlude", "air": {"x": i}} for i in range(5)]
rows_ += [{"take": "j1", "title": "J", "family": "j1", "seconds": 6.0, "marks": [], "tag": None, "voice": "none", "energy": 3, "styles": [], "created": START, "from": [], "kind": "jingle"}]
pl = rr.Rota(CH, {}, rnd).fill(rr.Pool(rows_, CH, {}, START), START, START + 200 * 3600, most=9000)
last, soon, near, two = {}, 0, 0, 0
for x, y in zip(pl, pl[1:]):
    two += x["kind"] in rr.SHORT and y["kind"] in rr.SHORT
    near += "interlude" in (x["kind"], y["kind"]) and x["take"] == y["take"]
for x in pl:
    if x["kind"] == "interlude":
        soon += x["take"] in last and x["at"] - last[x["take"]] < 3600
        last[x["take"]] = x["at"]
n = sum(x["kind"] == "interlude" for x in pl)
per = sum(x["kind"] == "song" for x in pl) / max(1, n)
check(two == 0 and near == 0 and soon == 0 and 4 <= per < 6, f"two hundred hours: {n} interludes, one in {per:.1f} songs, never two short things running, none twice in an hour, none beside its own song")
check({x["take"] for x in pl if x["kind"] == "song"} >= {f"t{i}" for i in range(5)}, "a take may be a song of the channel and give an interlude too")

# ---- one song thirty-eight times (the first evening): the line is dealt anew when songs come
marks(ratings={"s0": 1}, gems=[], fire=[], radio={})
F = call("POST", "channel", {"op": "make", "fields": {"name": "Few"}})[1]["channel"]["id"]
marks(ratings={f"s{i}": 1 for i in range(8)}, radio={})
settle(F)
check(len({i["take"] for i in S.plan(F)["items"]}) == 8, "eight songs in the line")
marks(ratings={"s0": 1}, radio={})
S.turn(F)
check({i["take"] for i in S.plan(F)["items"]} == {"s0"}, "seven lose their mark: the one is left")
marks(ratings={f"s{i}": 1 for i in range(5)}, radio={})
S.turn(F)
its = S.plan(F)["items"]
check(len({i["take"] for i in its}) == 5 and all(x["take"] != y["take"] for x, y in zip(its, its[1:])), f"four come: the line is dealt anew, not that one thirty-eight times ({len({i['take'] for i in its})} songs)")

# ---- a measure of an older edition
r = rp.get_json(OUT / "s1" / "air.json")
(OUT / "s1" / "air.json").write_text(json.dumps({k: v for k, v in r.items() if k not in ("v", "cuts", "silent", "silent_all")}))
check("s1" in {i["take"] for i in S.turn(F, force=True)["items"]}, "it airs until the take is measured anew")
t = time.time()
while time.time() - t < 20 and rp.get_json(OUT / "s1" / "air.json").get("v") != rp.MEASURE:
    time.sleep(0.2)
check(rp.get_json(OUT / "s1" / "air.json").get("v") == rp.MEASURE, "and that it is, by itself")
check(call("POST", "channel", {"op": "make", "fields": {"name": "Tower"}})[1]["channel"]["id"] == "tower-1", "no channel takes the name of a beat's file or of the tower's own address")

# ---- a port an outgoing line holds
srv = socket.create_server(("127.0.0.1", 0))


def line():
    """an outgoing line of some program, on a port the system lent it"""
    s = socket.create_connection(srv.getsockname())
    return s, s.getsockname()[1]


radio_room.AT.update(port=None, waits=False)
s, p = line()
os.environ["RUACH_RADIO_PORT"], os.environ["LAB_HOST_RADIO"] = str(p), "0.0.0.0" if sys.platform.startswith("linux") else "127.0.0.1"
check(not radio_ports.heard(p), "nobody listens on a port that is only lent")
threading.Timer(2.0, lambda: (srv.accept()[0].close(), time.sleep(0.2), s.close())).start()
t = time.time()
got = radio_room.start(T, lambda s: None)
while radio_room.port() is None and time.time() - t < 15:
    time.sleep(0.1)
check(radio_room.port() == p and time.time() - t < 14, f"the room waits for its own port and opens on it ({time.time() - t:.1f} s), not next door")
radio_room.AT.update(port=None, waits=False)
hold = socket.create_server(("127.0.0.1", 0))
q = hold.getsockname()[1]
os.environ["RUACH_RADIO_PORT"], os.environ["LAB_HOST_RADIO"] = str(q), "127.0.0.1"
t = time.time()
got = radio_room.start(T, lambda s: None)
check(got and got != q and time.time() - t < 3, f"held by a program that listens: next door at once ({got} for {q})")
hold.close()
t = time.time()
while radio_room.port() != q and time.time() - t < 8:
    time.sleep(0.1)
check(radio_room.port() == q, "and on its own as soon as that one is gone")
real = radio_ports.lent
radio_ports.lent = lambda: (20000, 30000, {25000})
check(not radio_ports.may_be_lent(8000) and radio_ports.may_be_lent(20001) and not radio_ports.may_be_lent(25000) and radio_ports.choose(1, [28123, 18123]) == 18123, "a port no outgoing line can take is chosen before one it can")
radio_ports.lent = real

shutil.rmtree(T, ignore_errors=True)
print("radio_ear:", "FAILED" if FAILED else "all good", flush=True)
os._exit(1 if FAILED else 0)
