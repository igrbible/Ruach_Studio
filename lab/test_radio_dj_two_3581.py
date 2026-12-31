"""HERESY 3581 · a host in two languages, by turns, with a voice and a name in each. A false station, no card, no sound, no network.    .venv/bin/python lab/test_radio_dj_two_3581.py"""
import json
import random
import re
import sys
import tempfile
import threading
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import radio_dj as dj
from test_radio_kit import FAILED, check

T = Path(tempfile.mkdtemp(prefix="dj-two-"))
OUT = T / "outputs"
TITLES = ["Кремний", "Glass Harbour", "Царю мій", "Night Tram", "Вдова Клико", "Slow River"] * 5
for i, t in enumerate(TITLES):
    (OUT / f"s{i}").mkdir(parents=True)
    (OUT / f"s{i}" / "request.json").write_text(json.dumps({"lyrics": "[chorus]\n" + ("Держи меня за руку до самого рассвета" if i % 2 == 0 else "Hold my hand until the morning comes to me")}))


class Station:
    kit, config, root, outputs = T, (lambda self=None: T), T, OUT
    ch = {"id": "c1", "name": "", "dj": {}}

    def cdir(self, c): (T / c).mkdir(exist_ok=True); return T / c
    def station(self): return {"name": "Heretical Tandem", "page": {"ai_line": True}, "limits": {"money_day": 0}}
    def gate(self): return types.SimpleNamespace(private=None, broken=False)
    def info(self, t): return {"voice": "male", "lyrics": (OUT / t / "request.json").read_text()}
    def air_of(self, t): return {"energy": 3, "end": "cold"}
    def plan(self, c): return {"items": [{"id": f"i{i}", "kind": "song", "take": f"s{i}", "title": t, "at": 0, "seconds": 200} for i, t in enumerate(TITLES)]}
    def channel(self, c): return self.ch
    def now_of(self, c): return {}
    def changed(self): pass
    def turn(self, c): pass
    def order(self, *a): pass


class Voice:
    asked = []
    def engine(self): return {"id": "x"}
    def idle(self): return True
    def place(self, card="auto", quick=False): return {"ok": True, "ever": True, "say": ""}
    def voices(self): return [{"id": f"stock-{k}", "name": k, "lang": k, "gender": "male", "kind": "stock"} for k in ("ru", "en")] + [{"id": f"made-{k}-m", "name": k, "lang": k, "gender": "male", "kind": "made"} for k in ("ru", "en")]
    def read(self, links, voice, lang, card="auto", patient=False, stop=lambda: False): self.asked.append((voice, lang, len(links))); return {}


class Writer:
    orders = []
    def state(self, *a): return {"ok": True, "say": ""}
    def ask(self, way, m): self.orders.append(m[0]["content"]); return "", 0.0


S = Station()
H = dj.Hosts(S, Voice(), Writer(), now=lambda: 1_800_000_000.0, rnd=random.Random(4))


def host(**f):
    S.ch = dict(S.ch, dj=dj.Hosts.set(S.ch["dj"], f))


def line(n=12, step=1500):
    """n places in the line, each after one song and before the next, words and all"""
    b = H.book("c1")
    b.clear()
    for i in range(n):
        b.append({"id": f"{i:012x}", "state": "joint", "kind": "", "at": H.now() + 400 + i * step, "after": {"id": f"i{i}", "take": f"s{i}", "title": TITLES[i]}, "before": {"id": f"i{i + 1}", "take": f"s{i + 1}", "title": TITLES[i + 1]}, "text": "", "tpl": [], "by": "deck"})
    for r in b:
        check(H.by_hand(S.ch, r), f"  words for place {r['id'][-2:]}: {r['lang']} · {r['text'][:90]}") if n < 20 else H.by_hand(S.ch, r)
    return b


host(on=True, lang="ru", name="Прометей", voice="made-ru-m", own_voice=True)
check({r["lang"] for r in line(6)} == {"ru"} and not any("turn" in r for r in H.book("c1")), "one language: as before, and nothing new is written in the book")
one = H.mark(S.ch)
check(len(one) == 6, "  the settings a link is made with are the same six: nothing is made anew by this change alone")
host(also="en", also_voice="made-en-m", also_name="Prometheus")
check(H.may(S.ch) == dj.SAY["consent"], "a second voice of one's own wants the owner's word too")
host(own_voice=True)
check(H.may(S.ch) == "", "  with it he may speak")
b = line(12)
check([r["lang"] for r in b] == ["ru", "en"] * 6, "two languages: by turns, the first begins")
check([H.voice_of(S.ch, k) for k in ("ru", "en")] == ["made-ru-m", "made-en-m"] and [r["host"] for r in b[:2]] == ["Прометей", "Prometheus"], "  each with its voice and its name")
check(H.mark(S.ch) != one, "  the links made before are made anew")
b = line(29)
en, ru = [r for r in b if r["lang"] == "en"], [r for r in b if r["lang"] == "ru"]
check(en and not any(re.search("[А-Яа-яіїєґ]", r["text"]) for r in en), "no Russian title in the middle of English")
check(any(re.search("[A-Z][a-z]+ (Harbour|Tram|River)", r["text"]) for r in ru), "  an English title in Russian is said, as before")
check(len(en) in (14, 15), "  half and half")
r = dict(b[3]); r["state"] = "joint"
check(H.facts(S.ch, r)["lang"] == b[3]["lang"], "a second look at a link finds its language as it was")
b[4]["state"] = "dropped"
r = {"id": "f" * 12, "state": "joint", "kind": "", "at": b[4]["at"] + 1, "after": b[4]["after"], "before": b[4]["before"], "text": "", "tpl": [], "by": "deck"}
check(H.facts(S.ch, r)["lang"] == ("ru" if b[3]["lang"] == "en" else "en"), "  one that fell out of the line does not count")
# the writer is asked in the language of the link
b = line(4)
for r in b:
    r.update(state="joint", kind="heard", text="")
    r["after"]["take"], r["after"]["title"] = "s1", "Glass Harbour"
H.write(S.ch)
got = ["Russian only" in o or "in Russian" in o for o in Writer.orders[:4]]
check(got == [True, False, True, False], f"the writer is asked in the language of each link ({got})")
check("Prometheus" in Writer.orders[1] or "Прометей" not in Writer.orders[1], "  and by the name he has there")
# the voice reads one language at a time, each with its own voice
b = line(6, 240)
H.speak(S.ch); H.speak(S.ch)
check(Voice.asked[0][:2] == ("made-ru-m", "ru"), f"the voice of the language reads ({Voice.asked[:2]})")
host(also="ru")
check(H.also(S.ch) == "" and {r["lang"] for r in line(4)} == {"ru"}, "the same language twice is one language")
host(also="en", also_voice="", also_name="")
check(H.voice_of(S.ch, "en") == "stock-en" and H.name(S.ch, "en") == dj.NAMES["en"], "no second voice or name chosen: the Studio's own; a name in Cyrillic is not read in English")
host(also="")
check({r["lang"] for r in line(6)} == {"ru"} and not any("turn" in r for r in H.book("c1")), "switched off: one language again")
for f in ({"also": "tlh"}, {"also_voice": "../x"}, {"also_name": 3}):
    try:
        host(**f); check(False, f"refused: {f}")
    except ValueError:
        check(True, f"refused: {f}")
check([dj.reads(*x) for x in (("Кремний", "en"), ("Кремний", "ru"), ("Café Zürich", "en"), ("רוח", "ru"), ("Night Tram", "he"), ("夜", "ja"), ("", "en"))] == [False, True, True, False, True, True, True], "what can be read in which language")
print("FAILED" if FAILED else "ALL PASSED", len(FAILED))
sys.exit(bool(FAILED))
