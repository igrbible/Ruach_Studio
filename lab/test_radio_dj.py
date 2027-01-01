"""HERESY 3566 · the host of the Radio (lab/radio_dj.py, radio_dj_deck.py): his words in thirteen languages, what he may not say, his place in the line, and an air that never waits
for him: a writer who is absent, repeats himself, invents, is slow; a Narrator who is busy, dead, misread; a line that changed; a lab begun anew; a clock that jumps.
False writer, false voice, a real air (onair.py) of songs of half a minute. No network, no card, no sound card.    .venv/bin/python lab/test_radio_dj.py"""
import json
import os
import random
import re
import shutil
import subprocess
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
import radio
import radio_dj as dj
import radio_dj_deck as deck
import radio_keeper as rk
import radio_prep as rp
import radio_tower as tw
from test_radio_kit import FAILED, check

SR = 48000
# ---------------------------------------------------------------- the deck
F = {"a": "A tune", "b": "The other one", "q": "a line of words.", "s": "Harbour", "r": "Harbour", "h": "x", "host": "Robin", "part": "evening"}
check(len(deck.DECK) == 13 and all(set(d) == set(deck.KINDS) and all(d.values()) for d in deck.DECK.values()) and all(len(v) == 12 for v in deck.LOOSE.values()) and set(deck.LOOSE) == set(deck.DECK), "the deck: thirteen languages, every kind in each, twelve hours in each")
check(all(set(re.findall(r"\{(\w)\}", t)) <= set("abqshr") for d in deck.DECK.values() for ts in d.values() for t in ts), "  its lines ask for facts that exist")
bad = [t for ln, rx in dj.ROOT.items() for ts in deck.DECK[ln].values() for t in ts if re.search(rx, t, re.I)]
check(not bad, f"  no word of the slave's root in ru, uk, be, el ({bad[:3]})")
bad = [(ln, t) for ln, d in deck.DECK.items() for ts in d.values() for t in ts if re.search(dj.BAN[ln] if ln in ("ja", "zh") else r"\b(?:" + dj.BAN[ln] + ")", t, re.I)]
check(not bad, f"  no weather, news, sponsors, artists in it ({bad[:3]})")
bad = [t for ln, d in deck.DECK.items() for k in ("heard", "next", "station", "words", "ai") for t in d[k] if dj.fault(t.format(**{**F, "q": F["q"]}), F, ln, strict=False)]
check(not bad and all(len(set(ts)) == len(ts) for d in deck.DECK.values() for ts in d.values()), "  no line twice")
rnd = random.Random(1)
for ln in deck.DECK:
    rows, texts, kinds = [], [], ["heard", "hour", "words", "next", "station", "greet", "ai", "breath"]
    for i in range(200):
        k = kinds[i % 8]
        got = dj.from_deck(k, dict(F, a=f"Tune {chr(65 + i % 26)}", b=f"Next {chr(65 + (i * 7) % 26)}", h="", mood=["slow", "fast", "inst", ""][i % 4]), ln, rows, rnd=rnd)
        rows.append({"tpl": got[1], "state": "aired"})
        texts.append(got)
    same = sum(texts[i][1][0] == texts[i - j][1][0] for i in range(12, 200) for j in range(1, 12))
    check(same == 0, f"  {ln}: two hundred links, no line of the deck heard again within a dozen")
check(all(dj.from_deck("breath", F, "en", [], about=(), rnd=rnd, never={deck.DECK["en"]["breath"][2]})[1] != ["breath:2"] for _ in range(60)), "  a line the owner struck is never said again")
check(dj.from_deck("words", dict(F, q=""), "en", []) is None and dj.from_deck("heard", dict(F, a="", mood=""), "ru", []) is None, "  a line with no fact for it is not said")

# ---------------------------------------------------------------- what may not be said
ok = "That was “A tune”. I am still humming it, and I think you are too."
C = lambda t, ln="en", said=(), f=F: dj.fault(t, f, ln, said, re.compile("secretname"))              # noqa: E731
check(C(ok) == "", "a good link passes")
for what, t, why in (("the weather", "Rain is falling outside while we listen on together.", "invented"), ("a singer", "What a singer that was, so warm and near.", "invented"), ("a name nobody gave", "That song reminds me of old Johnny and his boat.", "invented"),
                     ("a title nobody gave", "Now we go on with “Yesterday”, stay near.", "invented"), ("a number", "This is the 7 song of our evening here.", "number"), ("a private name", "Good evening, says secretname to all of you.", "private"),
                     ("a link", "Visit www.example.org and listen on with us.", "form"), ("too long", "Well, " + "word " * 60 + "and no end.", "length"), ("too short", "Yes.", "length"), ("another tongue", "This one is in English, dear friends of ours.", "tongue"),
                     ("two marks", "[pause] Well now, let us [sighs] listen on together.", "marks"), ("a mark nobody knows", "[explosion] Well now, let us listen on.", "marks")):
    got = C(t, "ru" if what == "another tongue" else "en")
    check(got == why, f"refused: {what} ({got})")
check(C("Hold on to “A tune” and to “the tune of all”, friends.") == "invented" and C("I say “tune”, and you know which one, friends.") == "invented", "a title is said whole and exactly, or not at all")
check(dj.fault("Я только что слышал эту песню и рад вам.", F, "ru") == "gender" and dj.fault("Я щойно почула цю пісню, друзі мої.", F, "uk") == "gender" and dj.fault("Песня звучала, и я слушаю тишину после неё.", F, "ru") == "", "nobody can tell whether the host is a man or a woman")
check(C("Robin smiles softly into the quiet room, friends.") == "scene" and C("The next track begins after this smooth transition, friends.") == "scene", "he speaks to people; he does not describe a broadcast")
check(C("Once more, friends, “A tune with a long long name”, and I am glad.", said=["We heard “A tune with a long long name” before."], f=dict(F, a="A tune with a long long name")) == "", "a title said again is no repetition")
check(C("I think we should breathe slowly now, all of us here.", said=["I think we should sit down, friends."]) == "again", "the same first four words: again")
check(C("Friends, today let us breathe slowly now and listen.", said=["Come here and let us breathe slowly now, people."]) == "again", "any run of five words: again")
check(dj.fault("Сегодня мы работаем для вас весь вечер.", F, "ru") == "root" and dj.fault("Сегодня прогноз погоды такой хороший.", F, "ru") == "invented", "in Russian too")
check(dj.answers('Sure! ```json\n{"links": [{"id": "a1", "text": "one", "other": "two"}, {"id": "b2", "text": "three"}]}\n```') == {"a1": ["one", "two"], "b2": ["three"]} and dj.answers('{"links": [{"id": "a1", "text": "one"}, {"id": "b2", "te') == {"a1": ["one"]} and not dj.answers("no"),
      "a writer's answer: with words round it, cut off in the middle, none at all")
check([dj.speakable(t) for t in ("Морская вода", "Госпел", "Berlin Techno", "38a · Berlin", "Hold Me v2", "Living Water", "1984", "Ω")] == [True, False, False, False, False, True, False, False], "a title a person could say; the name of a style is none")
check(dj.a_line("[verse]\nWalking down the road alone\n[chorus]\nHold me in the morning light\n", "en") == "Hold me in the morning light." and dj.a_line("Привет тебе моя земля\n", "en") == "" and dj.tongue("Je suis dans la maison de mon père") == "fr", "one line of the song, the chorus's first, in his language only")

# ---------------------------------------------------------------- a station with an air of its own
T = Path(tempfile.mkdtemp(prefix="radio-dj-"))
OUT, USER = T / "outputs", T / "user"
USER.mkdir()
rng = np.random.default_rng(3)
t_ = np.arange(SR * 40) / SR
for i in range(24):
    d = OUT / f"s{i}"
    d.mkdir(parents=True)
    n = SR * (21 + i % 4)
    x = 0.1 * np.sin(2 * np.pi * (220 + 20 * i) * t_[:n]) + 0.02 * rng.standard_normal(n)
    if i % 3 == 0:                                      # a quiet beginning of eight seconds with nobody singing
        x[:SR * 9] *= 0.25
    sf.write(d / "audio.flac", np.repeat(x[:, None], 2, 1).astype(np.float32), SR, subtype="PCM_24")
    (d / "request.json").write_text(json.dumps({"style": "folk, female vocal" if i % 3 else "ambient, instrumental", "lyrics": "" if i % 3 == 0 else f"[chorus]\nHold me in the morning light of {['May', 'June', 'home', 'old'][i % 4]}\nnumber {i} is the song that I sing for you", "instrumental": i % 3 == 0, "abc": "X:1\nK:C\nCDEF GABc|"}))
    (d / "meta.json").write_text(json.dumps({"title": f"The {['River', 'Garden', 'Window', 'Harbour', 'Lantern', 'Meadow'][i % 6]} of {['Ada', 'Bo', 'Cleo', 'Dan'][i // 6]}", "model": "RS-FTW-4.6B-Q8_0", "created": 1790000000 + i}))
collection.save(USER, dict(collection.load(USER), gems=[f"s{i}" for i in range(24)]))
(T / "heresy" / "MISC").mkdir(parents=True)
(T / "heresy" / "MISC" / "private-terms.txt").write_text("secretname\n")
radio.setup(T, OUT, lambda: USER)
S = radio.at("")


class Voice:
    """a false Narrator: a chord for each link, or the trouble that is asked of it"""

    def __init__(self):
        self.mode, self.n, self.asked, self.free, self.ever = "", 0, [], True, True

    def engine(self):
        return {"id": "x", "label": "Fish Audio X", "license": {"credit": "Built with Fish Audio"}}

    def voices(self):
        return [{"id": "stock-en", "name": "Stock", "lang": "en", "gender": "male", "kind": "stock"}, {"id": "own-1", "name": "Mine", "lang": "en", "gender": "male", "kind": "own"}, {"id": "own-2", "name": "secretname", "lang": "en", "gender": "male", "kind": "own"}]

    def idle(self):
        return True

    def place(self, card="auto", quick=False):
        return {"ok": self.free, "ever": self.ever, "card": 0, "say": "" if self.free else dj.SAY["busy"] if self.ever else dj.SAY["no_card"]}

    def read(self, links, voice, lang, card="auto", patient=False, stop=lambda: False):
        self.n += 1
        self.asked += links
        if self.mode == "busy":
            raise dj.Busy(dj.SAY["busy"])
        if self.mode == "dead":
            raise dj.Dead("the Narrator is gone")
        if self.mode == "crash":
            raise RuntimeError("something nobody thought of")
        if self.mode == "slow":
            time.sleep(25)
        if self.mode == "misread":
            return {r["id"]: None for r in links}
        out = {}
        for r in links:                                                   # no two of one length: words are never a whole number of anything
            t = np.arange(int(44100 * random.uniform(2.0, 3.4)) + random.randrange(44)) / 44100
            out[r["id"]] = (np.concatenate([np.zeros(2000), 0.05 * np.sin(2 * np.pi * 900 * t) * (0.6 + 0.4 * np.sin(2 * np.pi * 3 * t))]).astype(np.float32), 44100)
        return out


class Writer:
    """a false writer: good words, or the same ones for ever, or inventions, or nothing"""

    def __init__(self):
        self.mode, self.n, self.orders = "good", 0, []

    def state(self, way, money=0, spent=0.0):
        return {"ok": self.mode != "absent" and way != "none", "say": ""}

    def ask(self, way, messages):
        self.n += 1
        rows = json.loads(messages[1]["content"])["links"]
        self.orders += rows
        if self.mode == "slow":
            time.sleep(40)
        if self.mode == "dead":
            raise dj.Dead("no answer")
        w = ["quiet", "warm", "gentle", "bright", "simple", "tender", "open", "clear", "patient", "deep"]
        r = random.Random(self.n)
        good = lambda: " ".join([r.choice(["Well", "Listen", "Friends", "Ah", "So", "Yes", "Look", "Hm"])] + [r.choice(w) for _ in range(3)] + ["like", "a", r.choice(["window", "door", "boat", "bell"]), "that", "song", r.choice(w), "and", r.choice(w)])          # noqa: E731
        text = {"same": lambda: "Here is the very same thing I always say to you.", "invents": lambda: "The weather is fine and a famous singer greets you all.", "garbage": lambda: "%%%"}.get(self.mode, good)
        return json.dumps({"links": [{"id": x["id"], "text": text()} for x in rows]}), 0.0


V, W = Voice(), Writer()
S.dj = dj.Hosts(S, V, W, rnd=random.Random(5))
dj.OFTEN.update(shipped=20, rarely=60, often=15)
dj.LEAD_S, dj.BATCH_S, dj.WRITER_LATE_S, dj.VOICE_S, dj.WRITE_S = 14, 60, 22, 90, 150
dj.HOUR_W = 150


def call(method, route, body=None, q=None):
    code, data, ctype, _ = radio.answer(method, route, q or {}, json.dumps(body).encode() if body is not None else b"", {}, "127.0.0.1")
    return code, json.loads(data) if ctype.startswith("application/json") else data


S.dj.loop = S.dj.loop_writer = lambda: None                              # the test's own hand moves him below
C_ = call("POST", "channel", {"op": "make", "fields": {"name": "Harbour", "clock": {"default": ["hit", "regular", "link"]}}})[1]["channel"]["id"]
c, j = call("POST", "channel", {"c": C_, "fields": {"dj": {"name": "secretname", "on": True}}})
check(c == 400 and "private" in j["error"], "a private name for a host: refused before he is on")
c, j = call("POST", "channel", {"c": C_, "fields": {"dj": {"voice": "own-1", "on": True}}})
check(c == 400 and "may use it" in j["error"], "a voice of one's own wants the owner's word")
c, j = call("POST", "channel", {"c": C_, "fields": {"dj": {"voice": "own-2", "own_voice": True, "on": True}}})
check(c == 400 and "private" in j["error"], "  a voice with a private name: never, whatever he ticks")
check("own-2" not in json.dumps(call("GET", "dj", q={"c": C_})[1]["voices"]), "  and it is not shown")
V.free = V.ever = False
c, j = call("POST", "channel", {"c": C_, "fields": {"dj": {"on": True}}})
check(c == 400 and "neither a graphics card" in j["error"] and not S.channel(C_)["dj"]["on"], "no card and no memory: said before the switch")
V.free = V.ever = True
for what, f in (("a frequency", {"often": "always"}), ("a topic", {"about": ["weather"]}), ("a language", {"lang": "tlh"}), ("a field", {"evil": 1}), ("a path for a voice", {"voice": "../x"})):
    check(call("POST", "channel", {"c": C_, "fields": {"dj": f}})[0] == 400, f"refused: {what} that is not")
c, j = call("POST", "channel", {"c": C_, "fields": {"dj": {"on": True, "name": "Robin", "lang": "en"}}})
check(c == 200 and j["channel"]["dj"]["on"] and j["channel"]["dj"]["often"] == "shipped", "switched on: a name, and nothing else had to be set")

(S.root / "run").mkdir(exist_ok=True)
(S.root / "run" / "token").write_text("t" * 32)
until = time.time() + 90
while time.time() < until and (S.pools.get(C_) or {}).get("songs", 0) < 24:
    time.sleep(0.3)
check((S.pools.get(C_) or {}).get("songs") == 24, "the songs are measured")


def drive():
    """what the lab's two threads do, faster"""
    def one(f):
        while not over:
            f()
            time.sleep(0.5)
    for f in (S.dj.step, S.dj.step_writer):
        threading.Thread(target=one, args=(f,), daemon=True).start()


over = []
air = subprocess.Popen([sys.executable, str(HERE / "onair.py"), "--dir", str(S.root), "--channel", C_, "--kit", str(T), "--outputs", str(OUT)], stderr=open(T / "log", "wb"))
drive()
st = lambda: rp.get_json(S.root / "run" / f"{C_}.json")                    # noqa: E731
book = lambda: S.dj.book(C_)                                             # noqa: E731
log = lambda: [json.loads(x) for f in (S.cdir(C_) / "air").glob("*.jsonl") for x in f.read_text().splitlines()]          # noqa: E731


def wait(f, sec):
    t0 = time.monotonic()
    while time.monotonic() - t0 < sec:
        if f():
            return True
        time.sleep(0.2)
    return False


def clear():
    """whatever is ready or thought of goes, so that the next trouble is met with empty hands"""
    with S.dj.lock:
        for r in book():
            if r["state"] in ("joint", "text", "voiced"):
                S.dj.end(C_, r, "test")
        book()[:] = [r for r in book() if r["state"] in ("aired", "struck")]          # as if they had never been: their places are free again
        S.dj.keep(C_)
    S.dj.rest.clear()
    S.dj.wrest.clear()
    S.turn(C_)
    S.order(C_, "plan")


def ready(sec=60):
    """his words stand in the line"""
    wait(lambda: any(i["kind"] == "voice" for i in S.plan(C_)["items"]), sec)
    return next((i for i in S.plan(C_)["items"] if i["kind"] == "voice"), None)


deaf, sound = [], []                                                              # the air itself, heard all along


def listen():
    import socket
    s = socket.create_connection(("127.0.0.1", st()["port"]))
    s.sendall((json.dumps({"token": "t" * 32, "op": "listen"}) + "\n").encode())
    s.settimeout(30)
    while not deaf:
        b = s.recv(65536)
        if not b:
            return
        sound.append(b)


check(wait(lambda: st().get("port") and st().get("now"), 30), "the air plays")
threading.Thread(target=listen, daemon=True).start()
i = ready()
check(bool(i), "words written, read, and laid into the line")
items = S.plan(C_)["items"]
k = items.index(i) if i else 0
check(bool(i) and i["title"] == "Robin" and items[k + 1]["id"] == i["before"] and (k == 0 or items[k - 1]["id"] == i["after"]), "  between the very two songs it was made for")
rec, info = i["air"], sf.info(str(S.cdir(C_) / i["file"]))
check(info.samplerate == 48000 and info.channels == 2 and abs(rec["lufs"] + rec["gain_db"] + 16) < 0.3 and rec["tp"] + rec["gain_db"] <= -0.99, f"  at the loudness of the songs, no peak over the ceiling ({rec['lufs']} LUFS, {rec['tp']} dBTP, {rec['gain_db']:+} dB)")
check(call("GET", "plan", q={"c": C_})[1]["items"][0].get("air") is None and S.channel(C_)["fish"] is True, "  his makers' credit stands on the page by itself")
check(wait(lambda: sum(1 for r in log() if r["kind"] == "voice" and r["how"] in ("whole", "over")) >= 2, 120), f"two of his words went on the air ({[(r['state'], r.get('why')) for r in book()]})")
check(wait(lambda: sum(r["state"] == "aired" for r in book()) >= 2, 40), "  and stand in the book as said")
rows = log()
by = {r["id"]: r for r in book()}
place = []
songs = [r for r in rows if r["kind"] in ("song", "voice")]
for n, r in enumerate(rows):
    if r["kind"] == "voice" and r["how"] == "whole":
        prev = [x for x in rows[:n] if x["kind"] == "song"]
        nxt = [x for x in rows[n + 1:] if x["kind"] == "song"]
        place.append(prev[-1]["id"] == by[r["id"]]["after"]["id"] and (not nxt or nxt[0]["id"] == by[r["id"]]["before"]["id"]))
check(all(place), f"  each after its song and before its song, by the air's own log ({place})")
said = call("GET", "dj", q={"c": C_})[1]
check(said["said"] and said["said"][-1]["text"] and said["state"]["on"], "what he said is a list the owner can read")

# ---------------------------------------------------------------- every trouble; the music goes on
under0 = st()["under"]
for mode, who in (("absent", W), ("dead", W), ("garbage", W), ("same", W), ("invents", W)):
    W.mode = mode
    clear()
    good = wait(lambda: any(r["state"] == "voiced" and r["by"] == "deck" for r in book()), 75)
    check(good and not any(r["text"].startswith(("The weather", "%%%")) for r in book()), f"a writer who is {mode}: the deck by hand speaks for him")
check(sum("very same thing" in r["text"] for r in book()) <= 1, "  and what he repeats is said once at most")
W.mode = "slow"
clear()
check(wait(lambda: any(r["state"] == "voiced" and r["by"] == "deck" for r in book()), 75), "a slow writer is not waited for")
W.mode = "good"
for mode in ("busy", "dead", "misread", "crash"):
    V.mode = mode
    clear()
    n = V.n
    check(wait(lambda: V.n > n, 100), f"a Narrator who is {mode}: he was asked")
    time.sleep(1.5)
    check(not any(r["state"] == "voiced" for r in book()) and air.poll() is None and (mode == "misread" or bool(S.dj.state(S.channel(C_))["say"])), f"  silence of his, the air goes on, the room says why ({S.dj.state(S.channel(C_))['say']})")
    if mode == "misread":
        check(any(r["state"] == "dropped" and r["why"] == "ear" for r in book()), "  a misread one is dropped")
V.mode = ""
clear()
# the line changed after his words were made
i = ready()
check(bool(i), "he comes back when the trouble is over")
c, _ = call("POST", "plan", {"c": C_, "op": "drop", "id": i["before"]})
check(c == 200 and i["id"] not in [x["id"] for x in S.plan(C_)["items"]] and next(r for r in book() if r["id"] == i["id"])["state"] == "dropped" and not (S.cdir(C_) / i["file"]).exists(), "the song after him was taken out: his words go too, and their file")
i = ready()
check(bool(i), "  others are made for the new line")
c, _ = call("POST", "plan", {"c": C_, "op": "drop", "id": i["id"]})
check(c == 200 and next(r for r in book() if r["id"] == i["id"])["state"] == "struck" and i["id"] not in [x["id"] for x in S.plan(C_)["items"]], "his words struck by the owner from the line: gone for good, the songs stay")
c, j = call("POST", "dj", {"c": C_, "op": "strike", "id": "0" * 12})
check(c == 400, "  words nobody knows cannot be struck")

# Next pressed: words about a song that was cut off are not said
clear()
i = ready()
check(bool(i), "again ready")
if wait(lambda: (st().get("now") or {}).get("id") == i["after"] and i["id"] not in (st().get("soon") or []) and time.sleep(4) is None, 150):
    call("POST", "plan", {"c": C_, "op": "next"})
    check(wait(lambda: any(r["id"] == i["id"] and r["how"] == "dropped" for r in log()), 30) and wait(lambda: (st().get("now") or {}).get("id") == i["before"], 15), f"Next pressed on the song before him: he is silent, the next song comes ({[(r['id'] == i['id'], r['kind'], r['how'], r['seconds']) for r in log()[-4:]]}, {[(r['state'], r.get('why')) for r in book() if r['id'] == i['id']]}, {(st().get('now') or {}).get('id') == i['before']})")

# the lab gone: the air alone
clear()
i = ready()
check(bool(i), "again ready")
over.append(1)                                                          # the lab's hands are off
S.awake = lambda: False
S2 = radio.Station(T, OUT, lambda: USER)
S2.dj = dj.Hosts(S2, V, W)
check([r["id"] for r in S2.dj.book(C_)] == [r["id"] for r in book()], "a lab begun anew reads the same book")
S2.turn(C_)
check(i["id"] in [x["id"] for x in S2.plan(C_)["items"]], "  and leaves his words in the line")
check(wait(lambda: any(r["id"] == i["id"] and r["how"] in ("whole", "over") for r in log()), 150), "  with no lab at all the air says them at their place")

# a clock that jumps: words of another hour
S2.dj.now = lambda: time.time()


def held(f, sec):
    """what f gives at last"""
    out = []
    wait(lambda: out.append(f()) or out[-1], sec)
    return out[-1]


def coming():
    """words of his that stand in the line and are not opened yet"""
    S2.dj.step()
    S2.turn(C_)
    s = st()
    gone_ = set(s.get("done") or []) | set(s.get("soon") or []) | set(s.get("coming") or []) | {(s.get("now") or {}).get("id")}
    ids = [x["id"] for x in S2.plan(C_)["items"] if x["kind"] == "voice" and x["id"] not in gone_]
    return next((r for r in S2.dj.book(C_) if r["id"] in ids[-1:]), None)


r = held(coming, 300)                             # a busy machine: he is made ahead by a thread of his own
r["from"], r["until"] = time.time() + 86000, time.time() + 90000
S2.dj.keep(C_)
p = S2.plan(C_)
for x in p["items"]:
    if x["id"] == r["id"]:
        x["from"], x["until"] = r["from"], r["until"]
rp.put_json(S2.cdir(C_) / "plan.json", p)
check(wait(lambda: any(x["id"] == r["id"] and x["how"] == "dropped" for x in log()), 200) and air.poll() is None, "the clock jumped by a day: the air leaves the words of another hour out and plays on")
S2.turn(C_)
check(r["id"] not in [x["id"] for x in S2.plan(C_)["items"]], "  and the lab takes them out of the line")

# ---------------------------------------------------------------- his file broken under the air
W.mode = "absent"
r = held(coming, 300)                             # a busy machine: he is made ahead by a thread of his own
(S2.cdir(C_) / r["file"]).write_bytes(b"no sound at all")
check(wait(lambda: any(x["id"] == r["id"] and x["how"] in ("damaged", "short", "missing") for x in log()), 200) and st().get("mode") == "plan", f"his file broken on the disk: passed over, no stand-in for it, the next song comes ({[(x['kind'], x['how']) for x in log()[-4:]]}, {[x['how'] for x in log() if x['id'] == r['id']]}, {st().get('mode')})")

# ---------------------------------------------------------------- what the ears got all that time
s = st()
check(s["under"] == under0 == 0 and air.poll() is None, f"the air never waited: no gap in its ring from first to last ({s['under']} frames)")
deaf.append(1)
air.terminate()
air.wait()
mp3 = b"".join(sound)
size = tw.FRAME if hasattr(tw, "FRAME") else 384
raw = subprocess.run(["ffmpeg", "-v", "error", "-f", "mp3", "-i", "pipe:0", "-f", "f32le", "-ac", "1", "-ar", "48000", "pipe:1"], input=mp3, capture_output=True).stdout
x = np.frombuffer(raw, np.float32)
h = SR // 50
e = 10 * np.log10((x[:len(x) // h * h].reshape(-1, h) ** 2).mean(1) + 1e-12)
runs, n = [], 0
for v in e < -50:
    n = n + 1 if v else 0
    runs.append(n)
check(len(x) > 300 * SR and max(runs) * 0.02 < 1.5, f"{len(x) / SR / 60:.0f} minutes heard as a listener gets them: the longest silence {max(runs) * 0.02:.2f} s")
hows = [r["how"] for r in log() if r["kind"] == "voice"]
check(hows.count("short") <= 1 and hows.count("whole") + hows.count("over") >= 5, f"his words were said whole, whatever their length ({ {h: hows.count(h) for h in set(hows)} })")
f = [r["what"] for r in s["faults"]]
check(not [w for w in f if w in ("mixer", "underrun", "stage", "keep", "plan")], f"no trouble of the air's own ({sorted(set(f))})")
over.append(1)
shutil.rmtree(T, ignore_errors=True)
print("radio_dj: " + ("all good" if not FAILED else f"{len(FAILED)} FAILED: " + "; ".join(FAILED)), flush=True)
sys.exit(bool(FAILED))
