"""HERESY 3566 · the Radio's host when something changes under him (lab/radio_dj.py): the owner's settings, a voice taken back, a title given anew, a private name learned, a phrase struck for good,
a dj.json damaged by a disk, words whose length is no whole millisecond, the owner's song on the engine, a lab killed while he was read.
False writer, false voice, no air: what the air would play is asked of its own deck. No network, no card, no sound.    .venv/bin/python lab/test_radio_dj_change.py"""
import json
import os
import random
import shutil
import sys
import tempfile
import threading
import time
from pathlib import Path

for k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(k, "2")
os.environ["CUDA_VISIBLE_DEVICES"] = ""
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np
import soundfile as sf
import collection
import onair
import radio
import radio_dj as dj
import radio_dj_deck as deck
import radio_ear
import radio_prep as rp
import reader
from test_radio_kit import FAILED, check

SR = 48000
T = Path(tempfile.mkdtemp(prefix="radio-dj-change-"))
rnd = random.Random(35)


def played(flac, air):
    """(frames that come out of the air's own deck, why it gave up)"""
    d = onair.Deck({"id": "w", "kind": "voice"}, flac, air)
    n = 0
    while True:
        x = d.take(48000)
        n += len(x)
        if not len(x):
            if d.ended and not d.have:
                return n, d.why, d.total
            time.sleep(0.002)


# ---------------------------------------------------------------- words of any length
bad = []
for k in range(60):
    sr = (24000, 44100, 48000)[k % 3]
    t = np.arange(int(sr * rnd.uniform(1.2, 6.0)) + rnd.randrange(50)) / sr
    x = (0.05 * np.sin(2 * np.pi * 700 * t) * (0.6 + 0.4 * np.sin(2 * np.pi * 3 * t))).astype(np.float32)
    keep = x.copy()
    air = dj.master(x, sr, T / "v.flac")
    n, why, total = played(T / "v.flac", air)
    if why or n != total or not 0 <= sf.info(str(T / "v.flac")).frames - total <= 1 or not np.array_equal(x, keep):
        bad.append((sr, len(x), air["cue_out"], n, why))
check(not bad, f"sixty readings of any length, at three rates: the air plays each to its last frame ({bad[:3]})")
x = np.zeros((SR * 2, 2), np.float32) + 0.1
sf.write(T / "s.flac", x[:-20], SR, subtype="PCM_24")
hair = dict(format=rp.FORMAT, cue_in=0.0, cue_out=2.0, next_at=2.0, end="cold", gain_db=0.0, fade=0.0, holes=[], cuts=[])
check(played(T / "s.flac", hair) == (SR * 2, "", SR * 2), "a file of the song's own that ends a hair before its record says: played, not «short»")
sf.write(T / "s.flac", x[:-SR], SR, subtype="PCM_24")
check(played(T / "s.flac", hair)[1] == "short", "  one that breaks off in the middle is still «short»")

# ---------------------------------------------------------------- a station with songs and no air
OUT, USER = T / "outputs", T / "user"
USER.mkdir()
for i in range(16):
    d = OUT / f"s{i}"
    d.mkdir(parents=True)
    n = SR * (30 + i % 3)
    y = 0.1 * np.sin(2 * np.pi * (220 + 20 * i) * np.arange(n) / SR) + 0.02 * np.random.default_rng(i).standard_normal(n)
    sf.write(d / "audio.flac", np.repeat(y[:, None], 2, 1).astype(np.float32), SR, subtype="PCM_24")
    (d / "request.json").write_text(json.dumps({"style": "folk, female vocal", "lyrics": f"[verse]\nwalking down the road that I have never seen\n[chorus]\nHold me in the open arms of {['mercy', 'home', 'summer', 'silence'][i % 4]}\nthis is the song that I sing for you, number {i}", "abc": "X:1\nK:C\nCDEF GABc|"}))
    (d / "meta.json").write_text(json.dumps({"title": f"The {['River', 'Garden', 'Window', 'Harbour'][i % 4]} of {['Ada', 'Bo', 'Cleo', 'Dan'][i // 4]}", "model": "RS-FTW-4.6B-Q8_0", "created": 1790000000 + i}))
collection.save(USER, dict(collection.load(USER), gems=[f"s{i}" for i in range(16)]))
PRIV = T / "heresy" / "MISC" / "private-terms.txt"
PRIV.parent.mkdir(parents=True)
PRIV.write_text("secretname\n")
radio.setup(T, OUT, lambda: USER)
S = radio.at("")
S.prep_loop = S.reserve_loop = lambda: None


class Voice:
    """a false Narrator: a hum of any length; what it was asked, and what it does meanwhile"""

    def __init__(self):
        self.asked, self.while_ = [], None

    engine = lambda self: {"id": "x", "label": "X", "license": {}}                                                 # noqa: E731
    idle = lambda self: True                                                                                       # noqa: E731
    place = lambda self, card="auto", quick=False: {"ok": True, "ever": True, "card": 0, "say": ""}                # noqa: E731

    def voices(self):
        return [{"id": "stock-" + ln, "name": "Stock " + ln, "lang": ln, "gender": "", "kind": "stock"} for ln in dj.LANGS] + self.own

    own = [{"id": "own-1", "name": "Mine", "lang": "en", "gender": "", "kind": "own"}]

    def read(self, links, voice, lang, card="auto", patient=False, stop=lambda: False):
        self.asked.append((voice, lang, [r["text"] for r in links]))
        if self.while_:
            f, self.while_ = self.while_, None
            f()
            if not patient and stop():
                raise dj.Busy(dj.SAY["work"])
        t = lambda: np.arange(int(44100 * rnd.uniform(2, 4)) + rnd.randrange(44)) / 44100                         # noqa: E731
        return {r["id"]: ((0.05 * np.sin(2 * np.pi * 300 * t())).astype(np.float32), 44100) for r in links}


class Writer:
    def __init__(self):
        self.on, self.while_, self.words, self.orders = False, None, None, []

    def state(self, way, money=0, spent=0.0):
        return {"ok": self.on and way != "none", "say": ""}

    def ask(self, way, messages):
        self.orders.append(messages)
        if self.while_:
            f, self.while_ = self.while_, None
            f()
        rows = json.loads(messages[1]["content"])["links"]
        w = [rnd.choice(["quiet", "warm", "gentle", "bright", "simple", "tender", "open", "clear", "patient", "deep", "brave", "honest"]) for _ in range(6)]
        text = self.words or f"There is a {w[0]} and {w[1]} heart in it, {w[2]} as a {w[3]} door, {w[4]} and {w[5]}."
        return json.dumps({"links": [{"id": r["id"], "text": text} for r in rows]}), 0.0


V, W = Voice(), Writer()
S.dj = dj.Hosts(S, V, W, rnd=random.Random(5))
S.dj.loop = S.dj.loop_writer = lambda *a: None
beat = {"now": {"id": "f" * 12, "kind": "song", "title": "", "take": "s0", "seconds": 1.0, "pos": 0.0, "at": 0}, "soon": [], "done": [], "at": 0}
S.now_of = lambda c: dict(beat)
S.dj.now = lambda: NOW[0] or time.time()
NOW = [0]


def call(method, route, body=None, q=None, peer="127.0.0.1"):
    code, data, ctype, _ = radio.answer(method, route, q or {}, json.dumps(body).encode() if body is not None else b"", {}, peer)
    return code, json.loads(data) if ctype.startswith("application/json") else data


C = call("POST", "channel", {"op": "make", "fields": {"name": "Harbour", "clock": {"default": ["hit", "regular", "link"]}}})[1]["channel"]["id"]
until = time.time() + 120
S.want_prep([f"s{i}" for i in range(16)])
for i in range(16):
    d = OUT / f"s{i}"
    rp.prep(d, rp.chosen(d), S.timing(f"s{i}"))
while time.time() < until and (S.pools.get(C) or {}).get("songs", 0) < 16:
    S.turn(C)
    time.sleep(0.2)
check((S.pools.get(C) or {}).get("songs") == 16, "the songs are measured")
c, j = call("POST", "channel", {"c": C, "fields": {"dj": {"on": True, "name": "Robin", "lang": "en", "often": "often"}}})
check(c == 200, "the host is on")
dj.OFTEN.update(often=90)
dj.LEAD_S, dj.VOICE_S, dj.WRITE_S, dj.BATCH_S = 20, 3000, 3000, 3000
book, items = lambda: S.dj.book(C), lambda: S.plan(C)["items"]                                # noqa: E731
spoken = lambda: [i for i in items() if i["kind"] == "voice"]                                 # noqa: E731
set_ = lambda **k: call("POST", "channel", {"c": C, "fields": {"dj": k}})                     # noqa: E731


def fill():
    """his places found, his words made and read"""
    S.dj.rest.clear()
    S.dj.wrest.clear()
    for _ in range(12):
        S.turn(C)
        S.dj.step()
        if spoken() and not [r for r in book() if r["state"] == "text"]:
            break
    return spoken()


a = fill()
check(len(a) >= 3 and all(i["title"] == "Robin" for i in a), f"his words stand in the line ({len(a)})")
files = [S.cdir(C) / i["file"] for i in a]
places = {(i["after"], i["before"]) for i in a}

# ---------------------------------------------------------------- the owner changes him
c, _ = set_(name="Маша", lang="ru", voice="stock-ru", about=["heard"])
check(c == 200 and not spoken() and not any(f.exists() for f in files), "another name, language, voice and topics: not one of the old links stays in the line, nor its file")
V.asked.clear()
b = fill()
rows = [r for r in book() if r["state"] == "voiced"]
check(len(b) >= 3 and {i["title"] for i in b} == {"Маша"} and all(dj.tongue(r["text"]) == "ru" for r in rows) and {v for v, _, _ in V.asked} == {"stock-ru"} and {r["kind"] for r in rows} <= {"heard", "ai", "breath"},
      f"  they are made anew: her name, in Russian, by the new voice, about what is ticked ({[r['kind'] for r in rows]})")
check(places & {(i["after"], i["before"]) for i in b} and not {i["id"] for i in a} & {i["id"] for i in b}, "  at the same places, under other names: the air holds no old file for them")
before = [i["id"] for i in b]
set_(card="cpu", often="often")
check([i["id"] for i in spoken()] == before, "a setting that changes no word (the card) leaves them")
set_(about=["heard", "station"])
check([i["id"] for i in spoken()] == before, "  nor does one topic more")
set_(about=["station"])
left = spoken()
check(all(next(r for r in book() if r["id"] == i["id"])["kind"] in ("ai", "breath", "station") for i in left) and len(left) < len(before), f"a topic no longer ticked: those links go, the others stay ({len(before)} → {len(left)})")

# the word taken back
set_(name="Robin", lang="en", voice="own-1", own_voice=True, about=list(dj.ABOUT))
b = fill()
check(b and V.asked[-1][0] == "own-1", "a voice of the owner's own, with his word")
files = [S.cdir(C) / i["file"] for i in b]
set_(own_voice=False)
check(not spoken() and not any(f.exists() for f in files), "the word taken back: nothing read in that voice stays, neither in the line nor on the disk")
S.dj.rest.clear()
S.dj.step()
check(not spoken() and S.dj.state(S.channel(C))["say"] == dj.SAY["consent"], "  and nothing new is read, and the room says why")
set_(own_voice=True)
b = fill()
Voice.own, was = [], Voice.own
S.dj.rest.clear()
S.dj.step()
check(b and not spoken(), "the voice itself deleted from the Studio: what it read goes too")
Voice.own = was
S.dj.rest.clear()
check(bool(fill()), "  it is back: he speaks again")
set_(voice="", own_voice=False)

# while he is being read, while the writer thinks
for r in book():
    if r["state"] in ("text", "voiced"):
        S.dj.renew(C, r)
S.dj.keep(C)
V.while_ = lambda: set_(name="Ada")
S.dj.rest.clear()
S.dj.step()
check(not any(r["state"] == "voiced" for r in book()), "changed while the Narrator read: that reading is thrown away")
check({i["title"] for i in fill()} == {"Ada"}, "  the next one is of the new host")
for r in book():
    if r["state"] in ("text", "voiced"):
        S.dj.renew(C, r)
S.dj.keep(C)
W.on, S.dj.rnd = True, random.Random(1)
W.while_ = lambda: set_(lang="es")
set_(about=["heard"])
S.dj.wrest.clear()
S.dj.step_writer()
check(len(W.orders) == 1 and not any(r["by"] == "own" and r["state"] == "text" for r in book()), "changed while the writer thought: his words are not taken, and no more is asked of him for the old host")
set_(lang="en")
S.dj.wrest.clear()
S.dj.step_writer()
own = [r for r in book() if r["by"] == "own" and r["state"] == "text"]
check(len(own) >= 2, f"  then he writes for the new one ({len(own)})")
set_(character="a retired sailor")
check(not any(r["by"] == "own" and r["state"] == "text" for r in book()), "another character: the writer's words are made anew")
set_(character="")

# ---------------------------------------------------------------- what is true today
W.on = False
set_(about=["heard", "next"])
b = fill()
r = next(r for r in book() if r["state"] == "voiced" and any(t.split(":")[0] in ("heard", "slow", "fast", "inst") for t in r["tpl"]) and dj.bare(r["after"]["title"]) in r["text"])
t = r["after"]["take"]
old = r["after"]["title"]
call("POST", "take", {"name": t, "op": "air_title", "title": "Another Name"})
S.turn(C)
check(not any(old in i["text"] for i in spoken()), "a title given anew: no link says the old one")
S.dj.rest.clear()
fill()
check(any("Another Name" in i["text"] for i in spoken()) or not any(x["after"]["title"] == "Another Name" and x["state"] == "voiced" and x["kind"] == "heard" for x in book()), "  and the new link says the new one")
b = fill()
PRIV.write_text("secretname\nRobin\nAda\n")
S.turn(C)
check(not spoken(), "a name entered among the private ones: links with it go at once")
PRIV.write_text("secretname\n")
set_(name="Robin", about=list(dj.ABOUT))
b = fill()
call("POST", "station", {"page": {"ai_line": False}})
S.turn(C)
check(not any(r["kind"] == "ai" and r["state"] == "voiced" for r in book()), "the line about AI taken off the page: he no longer says it either")
call("POST", "station", {"page": {"ai_line": True}})
c, _ = set_(on=False)
check(not spoken(), "switched off: silent at once")
set_(on=True)
check(len(fill()) >= 2, "  on again: the same places are his again")

# ---------------------------------------------------------------- never again
S.dj.step()
r = next(r for r in book() if r["state"] == "voiced" and r["by"] == "deck")
line = S.dj.first_line(r)[0]
call("POST", "dj", {"c": C, "op": "strike", "id": r["id"]})
for k in range(260):                                              # three days on the air
    book().append({"id": f"{k:012x}", "state": "aired", "kind": "greet", "at": time.time() - 90000 + k, "after": {"id": "a"}, "before": {"id": "b"}, "text": f"word {k}", "tpl": [f"greet:{k % 5}"], "by": "deck", "set": [], "lang": "en"})
    if k % 20 == 0:
        S.dj.keep(C)
S.dj.keep(C)
S.dj.books.clear()                                                # and a lab begun anew
check(not any(x["id"] == r["id"] for x in book()) and line in S.dj.never(C, "en") and len(book()) < 260, "two hundred and sixty links later the struck row is forgotten, the struck phrase is not")
k = next(k for k, ts in deck.DECK["en"].items() if line in ts)
got = set()
f = {"a": "A tune", "b": "B", "s": "S", "q": "a line.", "h": "", "part": "day", "mood": "", "host": "R", "lang": "en", "energy": 3}
for i in range(120):
    x = {"id": "0" * 12, "kind": {"slow": "heard", "fast": "heard", "inst": "heard", "greet_night": "greet"}.get(k, k), "at": time.time(), "tpl": [], "text": ""}
    S.dj.by_hand(S.channel(C), x, dict(f))
    got |= set(S.dj.first_line(x))
check(line not in got and len(got) > 1, f"  a hundred and twenty tries never bring it back ({line!r})")
W.on, W.words = True, "There is a brave and honest heart in it, and it does not hide."
set_(about=["heard"])
S.dj.wrest.clear()
for r in book():
    if r["state"] in ("text", "voiced"):
        S.dj.renew(C, r)
S.dj.keep(C)
S.dj.step_writer()
r = next((r for r in book() if r["by"] == "own" and r["state"] == "text"), None)
check(r is not None and r["own"] == W.words, "a writer's sentence stands in the line")
call("POST", "dj", {"c": C, "op": "strike", "id": r["id"]})
book()[:] = [x for x in book() if x["state"] != "struck"]
S.dj.keep(C)
S.dj.wrest.clear()
S.dj.step_writer()
check(not any(r["text"].startswith(W.words) for r in book()), "  struck: it is not taken from him again, whatever is forgotten")
W.words, W.on = None, False

# ---------------------------------------------------------------- a book that a disk damaged
set_(about=list(dj.ABOUT))
b = fill()
p = S.cdir(C) / "dj.json"
whole = json.loads(p.read_text())
row = next(r for r in whole["links"] if r["state"] == "voiced")
bads = [{k: v for k, v in row.items() if k != x} for x in ("state", "host", "air", "file", "after", "until", "tone", "seconds", "lang", "id", "at", "text")]
bads += [dict(row, **{k: v}) for k, v in (("state", 5), ("air", {}), ("air", {"cue_in": "x"}), ("tpl", 7), ("at", float("nan")), ("after", {"id": 3}), ("file", "../../x"), ("lang", "tlh"), ("until", "late"), ("text", None), ("kind", []))] + [None, 7, "x", [], {}]
trouble = []
for x in bads:
    for doc in ({"links": [x] + whole["links"]}, {"links": [x]}):
        p.write_text(json.dumps(doc))
        S.dj.books.clear()
        S.dj.rest.clear()
        try:
            n = len(S.turn(C)["items"])
            S.dj.step()
            st = call("GET", "state")
            lk = call("GET", "dj", q={"c": C})
            if n < 5 or st[0] != 200 or lk[0] != 200 or "Error" in st[1]["channels"][0]["dj"]["say"] or "left out of the line" in str(S.dj.rest):
                trouble.append((str(x)[:60], n, st[0], lk[0], st[1]["channels"][0]["dj"]["say"]))
        except Exception as e:  # noqa: BLE001
            trouble.append((str(x)[:60], f"{type(e).__name__}: {e}"))
check(not trouble, f"{2 * len(bads)} damaged books: the channel has its plan, the room opens, the good rows live ({trouble[:2]})")
for doc in ("", "[]", '{"links": 5, "never": 5}', '{"links": [], "never": [5, {"lang": 1}, {"lang": "en"}]}', "\x00\x01"):
    p.write_text(doc)
    S.dj.books.clear()
    n = len(S.turn(C)["items"])
    trouble += [doc] if n < 5 or S.dj.never(C, "en") else []
check(not trouble, "  a file that is no book at all, too")
weave, S.dj._weave = S.dj._weave, lambda *a: 1 / 0
n = len(S.turn(C, force=True)["items"])
check(n >= 5 and "ZeroDivisionError" in S.dj.rest[C][1], "an error nobody thought of in the host's own code: the plan is made without him")
S.dj._weave = weave
S.dj.rest.clear()
j = json.loads((S.cdir(C) / "channel.json").read_text())
kept = dict(j["dj"])
for k, v in (("often", "always"), ("about", "x"), ("about", [1, "hour"]), ("lang", 5), ("voice", "../x"), ("voice", 7), ("name", None), ("on", "yes"), ("card", [1]), ("writer", {})):
    (S.cdir(C) / "channel.json").write_text(json.dumps(dict(j, dj=dict(kept, **{k: v}))))
    try:
        S.turn(C)
        S.dj.due(S.channel(C))
        ok = call("GET", "state")[0] == 200 and call("GET", "dj", q={"c": C})[0] == 200
    except Exception as e:  # noqa: BLE001
        ok = False
        k = f"{k}: {type(e).__name__} {e}"
    if not ok:
        trouble.append((k, v))
(S.cdir(C) / "channel.json").write_text(json.dumps(dict(j, dj="none")))
trouble += [] if call("GET", "state")[0] == 200 else ["dj no object"]
(S.cdir(C) / "channel.json").write_text(json.dumps(j))
check(not trouble, f"settings that do not read are as shipped ({trouble[:3]})")

# ---------------------------------------------------------------- the owner drags a song past the host's words
S.dj.rest.clear()
fill()
wrong = []
for to in (1, 2, 3, 5, 8):
    fill()
    rows = items()
    k = next(k for k, i in enumerate(rows) if i["kind"] == "song" and k != to)
    rest_ = [i for i in rows if i["id"] != rows[k]["id"]]
    want = [i["id"] for i in rest_[:to] + [rows[k]] + rest_[to:] if i["kind"] == "song"]
    call("POST", "plan", {"c": C, "op": "move", "id": rows[k]["id"], "to": to})
    got = [i["id"] for i in items() if i["kind"] == "song"]
    wrong += [(to, want.index(rows[k]["id"]), got.index(rows[k]["id"]))] if got[:len(want)] != want else []
check(not wrong, f"a song dragged past his words lands where the hand let go ({wrong})")

# ---------------------------------------------------------------- hear him
S.dj.rest.clear()
fill()
W.on, W.orders[:], W.words = True, [], "There is a kind and steady hand in this one."
seen, said, texts = 0, "", []
for _ in range(14):                                               # words of any length: a joint each time
    c, j = call("POST", "dj", {"c": C, "op": "hear"})
    for _ in range(400):
        e = S.dj.state(S.channel(C), True)["ear"]
        if e["state"] != "making":
            break
        time.sleep(0.05)
    seen += e["state"] == "ready"
    texts.append(e["text"])
    said = e["say"] if e["state"] != "ready" else said
check(seen == 14, f"Hear him fourteen times: fourteen joints ({seen}; {said})")
check(W.orders and any("kind and steady" in t for t in texts), "  the writer is asked for these words too, so the owner hears the character he wrote")
g, k = S.dj.state(S.channel(C), False)["ear"], S.dj.state(S.channel(C), True)["ear"]
c, j = call("GET", "state", peer="192.0.2.7")
check(g is None and k["text"] and (c != 200 or not j["channels"][0]["dj"]["ear"]), f"a guest without the key is not shown the words made for the owner's ear ({c})")
V.while_ = None
dj.EAR_WRITER_S, W.while_ = 0.3, lambda: time.sleep(3)
W.words = "There is a slow and heavy thought in this one."
call("POST", "dj", {"c": C, "op": "hear"})
for _ in range(400):
    e = S.dj.state(S.channel(C), True)["ear"]
    if e["state"] != "making":
        break
    time.sleep(0.05)
check(e["state"] == "ready" and "slow and heavy" not in e["text"], f"  a slow writer is not waited for long: a ready phrase is read ({e})")

# ---------------------------------------------------------------- the owner's song on the engine; one wrong word; a card that is not there
jobs = {}
reader.H.update(kit=T, jobs=jobs, lock=threading.Lock())
N = dj.Narrator()
real = reader._studio_busy
for busy, want in ((lambda: True, False), (lambda: False, True), (lambda: 1 / 0, True)):
    reader._studio_busy = busy
    check(N.idle() is want, {True: "the engine is still: he may read", False: "the Musician sings on the engine, the lab's line is empty: he waits"}[want])
reader._studio_busy = lambda: False
jobs["x"] = {"status": "queued"}
check(not N.idle(), "  and something in the lab's line: he waits")
jobs.clear()
piece = lambda **k: {"pieces": [dict({"i": 0, "plain": "It is a little past nine.", "cer": 0.0, "werr": 0}, **k)]}           # noqa: E731
sf.write(T / "p.wav", np.repeat(0.1 * np.sin(np.arange(48000) * 0.05), 1).astype(np.float32), 24000)
reader_path, reader._piece_path = reader._piece_path, lambda d, i, v=None: T / "p.wav"
plain = lambda s: "".join(x for x in s.lower() if x.isalnum())                                                                # noqa: E731
L = [{"id": "a", "text": "It is a little past nine."}]
got = [dj.Narrator.harvest(reader, T, piece(**k), L, plain)["a"] is not None for k in ({}, {"cer": 0.05}, {"werr": 1, "cer": 0.10}, {"cer": 0.3}, {"cer": None})]
check(got == [True, True, False, False, False], f"one wrong word is a misread link: it may be the hour ({got})")
reader._piece_path = reader_path
engine = {"id": "e", "label": "E", "ready": {"cuda": True, "xpu": True, "cpu": True}}
cards, reader.cards = reader.cards, lambda: {"cuda": [{"index": 0, "name": "N"}], "arc": [{"index": 100, "name": "I"}]}
N.engine, N.ear = lambda: engine, lambda: True
check(N.place(7)["say"] == dj.SAY["gone_card"] and not N.place(7)["ok"] and N.place(0)["ok"] and N.place("auto")["ok"] and N.place("cpu")["ok"], "a card that is not in the computer: said, and he is not switched on for it")
reader.cards = cards

# ---------------------------------------------------------------- the lab killed while he was read
home = T / "reader" / "runs"
for name, run in (("20261219-101010-aaaa", {"status": "running", "air": True, "created": 1}), ("20261219-101011-bbbb", {"status": "running", "created": 1}), ("20261219-101012-cccc", {"status": "running", "air": True, "created": time.time() + 9}), ("20261219-101013-dddd", {"status": "done", "take": "x", "created": 1})):
    if not reader.RUN_RE.match(name):
        name = next(n for n in (name[:-5], name.replace("-", ""), name + "ff") if reader.RUN_RE.match(n))
    (home / name).mkdir(parents=True)
    (home / name / "run.json").write_text(json.dumps(dict(run, id=name)))
    (home / name / "piece-000.wav").write_bytes(b"x")
reader.air_sweep()
left = sorted(json.loads((d / "run.json").read_text())["created"] > 2 or not json.loads((d / "run.json").read_text()).get("air") for d in home.iterdir())
check(len(left) == 3 and all(left), "the folder of a reading a killed lab left is swept away at its next start; a take's run and one of this very lab stay")
reader._studio_busy = real
shutil.rmtree(T, ignore_errors=True)
print("radio_dj_change: " + ("all good" if not FAILED else f"{len(FAILED)} FAILED: " + "; ".join(FAILED)), flush=True)
os._exit(bool(FAILED))
