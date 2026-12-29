"""HERESY 3575 · the listeners' page (3565) and the host (3566) together, which neither of the two could try alone: a whole station of two channels, a host on one of them with a false
voice, and an edge of its own. He never says a song's working name; who speaks is told at home and at the edge alike, alone and over a song's beginning; the frames tell the truth about
his words as about songs; the words closed while he speaks are gone at both, and he goes on; the other channel knows nothing of him.
    .venv/bin/python lab/test_radio_joint_3575.py"""
import json
import os
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

for k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(k, "2")
os.environ["CUDA_VISIBLE_DEVICES"] = ""
os.environ.pop("RUACH_RADIO_DIR", None)
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np
import soundfile as sf
import collection
import radio
import radio_dj as dj
import radio_prep as rp
import radio_tower as tw
from test_radio_kit import FAILED, ask, check

T = Path(tempfile.mkdtemp(prefix="radio-joint-"))
OUT, USER, SR = T / "outputs", T / "user", 48000
USER.mkdir()
(T / "lab" / "cache").mkdir(parents=True)
rng, t_ = np.random.default_rng(5), np.arange(SR * 30) / SR
PLAIN = ["Living Water", "Harbour Lights", "The Long Way Home", "Under the Olive Tree", "A Letter to My Father", "Wild Honey"]
WORK = ["Folk for Rain", "Slow Rock Diary", "Dark Techno Garden", "Gospel of the Harbour", "Blues for a Friend", "Warm Soul Machine"]
for i, title in enumerate(x for two in zip(PLAIN, WORK) for x in two):
    d = OUT / f"s{i}"
    d.mkdir(parents=True)
    x = 0.1 * np.sin(2 * np.pi * (180 + 17 * i) * t_[:SR * 27]) + 0.02 * rng.standard_normal(SR * 27)
    x[:SR * 14] *= 0.25                                                       # a quiet beginning where nobody sings: he may speak over it
    sf.write(d / "audio.flac", np.repeat(x[:, None], 2, 1).astype(np.float32), SR, subtype="PCM_24")
    (d / "request.json").write_text(json.dumps({"style": "folk, female vocal", "lyrics": f"[chorus]\nHold me in the morning light\nand every river knows us, number {i}, till the day is done"}))
    (d / "meta.json").write_text(json.dumps({"title": title, "model": "RS-FTW-4.6B-Q8_0", "created": 1790000000 + i}))
    (T / "lab" / "cache" / f"s{i}.timing.json").write_text(json.dumps({"rows": [{"start": 14.5, "end": 16.0}]}))
collection.save(USER, dict(collection.load(USER), gems=[f"s{i}" for i in range(12)]))
radio.setup(T, OUT, lambda: USER)
S = radio.at("")


class Voice(dj.Narrator):
    """a false one: a hum as long as the words"""

    def engine(self):
        return {"id": "x", "label": "X", "license": {}}

    def voices(self):
        return [{"id": "stock-" + ln, "name": "Stock", "lang": ln, "gender": "", "kind": "stock"} for ln in dj.LANGS if ln != "be"]

    def idle(self):
        return True

    def place(self, card="auto", quick=False):
        return {"ok": True, "ever": True, "card": 0, "say": ""}

    def read(self, links, voice, lang, card="auto", patient=False, stop=lambda: False):
        t = lambda r: np.arange(int(44100 * max(2.0, len(dj.TAG.sub("", r["text"])) / 15))) / 44100                    # noqa: E731
        return {r["id"]: ((0.05 * np.sin(2 * np.pi * 160 * t(r)) * (0.55 + 0.45 * np.sin(2 * np.pi * 4 * t(r)))).astype(np.float32), 44100) for r in links}


class Writer(dj.Writer):
    def state(self, way, money=0, spent=0.0):
        return {"ok": False, "say": "He speaks with phrases written beforehand"}


S.dj = dj.Hosts(S, Voice(), Writer(T, lambda: USER))
dj.LEAD_S, dj.BATCH_S = 12, 60
dj.OFTEN.update(shipped=20)


def call(method, route, body=None, **q):
    code, data, ctype, _ = radio.answer(method, route, q, json.dumps(body).encode() if body is not None else b"", {}, "127.0.0.1")
    return code, json.loads(data) if ctype.startswith("application/json") else data


def free():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def get(port, path):
    try:
        c, _, b = ask(port, path, host="127.0.0.1")
        return c, json.loads(b) if c == 200 else None
    except (OSError, ValueError):
        return 0, None


HOME, EDGE = free(), free()
(T / "edge").write_text("e" * 40)
PUB = next((p for p in (HERE.parent / "build" / "tools" / d / "radio-public" for d in ("console", "public")) if p.is_dir()), T)
edge = subprocess.Popen([sys.executable, "-I", tw.__file__, "--edge", "--no-proxy", "--port", str(EDGE), "--token-file", str(T / "edge"), "--store", str(T / "store"), "--public", str(PUB)], stderr=subprocess.DEVNULL)
try:
    call("POST", "station", {"name": "The Olive House", "stream": {"port": HOME}, "page": {"words": True}})
    A, B = (call("POST", "channel", {"op": "make", "fields": {"name": n}})[1]["channel"]["id"] for n in ("Living Room", "Night Harbour"))
    check(call("POST", "channel", {"c": A, "fields": {"dj": {"on": True, "name": "Robin", "lang": "en"}}})[0] == 200, "a host on one channel, none on the other")
    t = time.time()
    while time.time() - t < 240 and any((S.pools.get(c) or {}).get("songs", 0) < 12 or S.pools[c].get("measuring") for c in (A, B)):
        time.sleep(0.5)
    check(S.pools[A]["working"] == 6 and {r["title"] for r in S.names(A)["rows"]} == set(WORK), f"twelve songs, six of them under a working name ({S.pools[A]['working']})")

    # ---- what he is told of a song
    line = [i for i in S.plan(A)["items"] if i["kind"] == "song"]
    f = {i["title"]: S.dj.facts(S.channel(A), {"at": time.time(), "after": {k: i[k] for k in ("id", "take", "title")}, "before": {k: i[k] for k in ("id", "take", "title")}}) for i in line}
    check(set(f) >= {WORK[0], PLAIN[0]} and all((v["a"], v["b"]) == (("", "") if t in WORK else (t, t)) for t, v in f.items()), "a working name is not told to him at all, neither of the song heard nor of the one to come; a name is")
    i = next(i for i in line if i["title"] == WORK[0])
    call("POST", "take", {"name": i["take"], "op": "air_title", "title": WORK[0]})
    j = S.dj.facts(S.channel(A), {"at": time.time(), "after": {k: i[k] for k in ("id", "take", "title")}, "before": {k: i[k] for k in ("id", "take", "title")}})
    check(j["a"] == WORK[0], "  until its owner says that this is its name")
    call("POST", "take", {"name": i["take"], "op": "air_title", "title": ""})

    # ---- on the air, at home and at the edge
    call("POST", "feed", {"url": f"http://127.0.0.1:{EDGE}", "plain": True, "on": True, "token": "e" * 40, "sure": True})
    c, j = call("POST", "air", {"c": "all", "on": True})
    seen, notes, texts, other, closed = {HOME: {}, EDGE: {}}, [], set(), [], None
    t = time.time()
    while time.time() - t < 420:
        for q in (HOME, EDGE):
            c, j = get(q, f"/{A}/now.json")
            n = j and j["now"]
            if n:
                n["last"] = [r["title"] for r in j["last"]]
                seen[q].setdefault(n["id"], n)
                if q == HOME and (not notes or notes[-1]["id"] != n["id"]):
                    notes.append(n)
            c, j = get(q, f"/{B}/now.json")
            if j and j["now"]:
                other.append(j["now"])
        texts.update((r["text"], r["state"]) for r in S.dj.book(A) if r["text"])
        n = notes[-1] if notes else {}
        # he speaks over a song, its words stand open: the owner closes them in that very moment
        if closed is None and n.get("host") and n["kind"] == "song" and n["words"] and seen[EDGE].get(n["id"], {}).get("words") and 0 < time.time() - n["at"] < 3:
            before = {q: get(q, f"/{A}/words/{n['id']}")[0] for q in (HOME, EDGE)}
            call("POST", "station", {"page": {"words": False}})
            t1 = time.time()
            while time.time() - t1 < 6:
                now = {q: get(q, f"/{A}/now.json")[1] for q in (HOME, EDGE)}
                if all(x and x["now"] and not x["now"]["words"] for x in now.values()):
                    break
                time.sleep(0.1)
            closed = (n, before, now, {q: get(q, f"/{A}/words/{n['id']}")[0] for q in (HOME, EDGE)}, time.time() - t1)
        both = [x for x in seen[HOME].values() if x["id"] in seen[EDGE] and x.get("host")]
        if closed and len([x for x in both if x["kind"] == "voice"]) >= 2 and len([x for x in both if x["kind"] == "song"]) >= 2 and len(notes) >= 7:
            break
        time.sleep(0.2)
    alone, over = ([x for x in seen[HOME].values() if x.get("host") and x["kind"] == k] for k in ("voice", "song"))
    check(alone and all(x["host"] == "Robin" and x["title"] == "" and not x["words"] and "host_s" not in x and not x["style"] for x in alone), f"alone at the microphone: his name, and nothing of a song ({len(alone)})")
    check(over and all(x["host"] == "Robin" and x["title"] and 1 < x["host_s"] < 14.5 and x["seconds"] > 20 for x in over), f"over a beginning: the song's own name and length, and for how long he speaks ({[x['host_s'] for x in over]} s)")
    same = [i for i in seen[HOME] if i in seen[EDGE]]
    cut = lambda x: {k: x[k] for k in x if k in ("id", "kind", "title", "seconds", "model", "style", "host", "host_s")}          # noqa: E731
    check(len(same) >= 5 and all(cut(seen[HOME][i]) == cut(seen[EDGE][i]) for i in same) and {seen[HOME][i]["kind"] for i in same if seen[HOME][i].get("host")} == {"voice", "song"}, f"the edge tells the same of all {len(same)}")
    gaps = [(a["kind"], round((b["frame"] - a["frame"]) * tw.FRAME_S - a["seconds"], 2)) for a, b in zip(notes, notes[1:]) if a["frame"] and b["frame"]]
    check(any(k == "voice" for k, _ in gaps) and all(abs(g) < 1.0 for _, g in gaps), f"what follows him, and what he follows, begins at the frame its length says ({gaps})")
    check(not any("Robin" in x for n in notes for x in n["last"]) and all(set(n["last"]) <= set(PLAIN + WORK) for n in notes), "he stands in no list of songs")
    check(other and not any(x.get("host") or x["kind"] == "voice" for x in other), f"the other channel, {len(other)} looks: no host")
    n, before, now, after, sec = closed or ({}, {}, {}, {}, 0)
    check(closed and before == {HOME: 200, EDGE: 200} and after == {HOME: 404, EDGE: 404}, f"the words closed while he speaks over «{n.get('title')}»: gone at home and at the edge after {sec:.1f} s")
    check(closed and all(x["now"]["id"] == n["id"] and x["now"]["host"] == "Robin" and x["now"]["host_s"] == n["host_s"] and x["now"]["frame"] == seen[q][n["id"]]["frame"] and not any(r["words"] for r in x["last"]) for q, x in now.items()),
          "  and it is the same airing: he speaks on, the song's place is the same")
    said = [x for x, _ in texts]
    check(len(said) >= 4 and not any(w.lower() in x.lower() for x in said for w in WORK), f"in {len(said)} links no working name is said")
    check(any(w.lower() in x.lower() for x in said for w in PLAIN), "  and names are: " + " · ".join(x for x in said if any(w.lower() in x.lower() for w in PLAIN))[:160])
finally:
    call("POST", "air", {"c": "all", "on": False, "now": True})
    k = S.beat("keeper").get("pid")
    t = time.time()
    while k and S.beat("keeper").get("kids") and time.time() - t < 20:
        time.sleep(0.2)
    if k:
        os.kill(k, signal.SIGTERM)
        time.sleep(2)
    edge.kill()
shutil.rmtree(T, ignore_errors=True)
print("radio_joint_3575:", "FAILED" if FAILED else "all good", flush=True)
os._exit(1 if FAILED else 0)
