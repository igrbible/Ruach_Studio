"""HERESY 3566 · a station of two channels with a host of a false voice, on a free port, for the browser's checks (tools/check-radio-host.mjs, check-radio-room.mjs) and for the eye:
    .venv/bin/python lab/test_radio_dj_stage.py --stay 7999 [--lang ru] [--no-card]      it stands until it is ended
Without --stay it asks itself a few things and goes: the room's own port, the tower's now.json while he speaks. The tones are made here; nothing plays to a sound card."""
import argparse
import json
import os
import shutil
import signal
import socket
import sys
import tempfile
import time
import urllib.request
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
import radio_prep as rp
import radio_room
from test_radio_kit import FAILED, check

p = argparse.ArgumentParser()
p.add_argument("--stay", type=int, default=0)
p.add_argument("--kit", default=str(HERE.parent))
p.add_argument("--lang", default="en")
p.add_argument("--no-card", action="store_true")
a = p.parse_args()


def free():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


SR, PORT, TOWER = 48000, a.stay or free(), free()
os.environ.update(RUACH_RADIO_PORT=str(PORT), LAB_HOST_RADIO="127.0.0.1")
T = Path(tempfile.mkdtemp(prefix="radio-dj-stage-", dir=os.environ.get("TMPDIR")))
OUT, USER = T / "outputs", T / "user"
USER.mkdir()
(T / "build" / "tools").mkdir(parents=True)
(T / "build" / "tools" / "public").symlink_to(Path(a.kit) / "build" / "tools" / "public")
rng, t_ = np.random.default_rng(3), np.arange(SR * 130) / SR
TITLES = ["Living Water", "Harbour Lights", "The Long Way Home", "Morning Psalm", "Under the Olive Tree", "A Letter to My Father", "Wild Honey", "The Shepherd's Lamp", "Rain on the Tin Roof", "Seven Bridges", "Blue Window", "Bread and Salt", "Песня о доме", "Тихая вода", "Дорога к морю", "Вечерний свет"]
LINES = ["Hold me in the morning light", "The road is long but I am home", "And every river knows my name", "Держи меня, когда приходит вечер"]
for i, title in enumerate(TITLES):
    d = OUT / f"s{i}"
    d.mkdir(parents=True)
    n = SR * (70 + 5 * (i % 6) if a.stay else 22 + i % 4)
    x = 0.1 * np.sin(2 * np.pi * (180 + 17 * i) * t_[:n]) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.5 * t_[:n])) + 0.02 * rng.standard_normal(n)
    if i % 4 == 0:
        x[:SR * 12] *= 0.25
    sf.write(d / "audio.flac", np.repeat(x[:, None], 2, 1).astype(np.float32), SR, subtype="PCM_24")
    (d / "request.json").write_text(json.dumps({"style": "folk, female vocal" if i % 4 else "ambient, instrumental", "lyrics": "" if i % 4 == 0 else f"[chorus]\n{LINES[i // 4]}\nthese are the words of the song number {i}, one after another", "instrumental": i % 4 == 0, "abc": "X:1\nK:C\nCDEF GABc|"}))
    (d / "meta.json").write_text(json.dumps({"title": title, "model": "RS-FTW-4.6B-Q8_0", "created": 1790000000 + i}))
collection.save(USER, dict(collection.load(USER), gems=[f"s{i}" for i in range(len(TITLES))]))
radio.setup(T, OUT, lambda: USER)
S = radio.at("")


class Voice(dj.Narrator):
    """a false one: a hum as long as the words"""

    def engine(self):
        return {"id": "x", "label": "Fish Audio X", "license": {"credit": "Built with Fish Audio"}}

    def voices(self):
        return [{"id": "stock-" + ln, "name": f"Stock · {ln} · {['low', 'middle', 'high'][k % 3]}", "lang": ln, "gender": "", "kind": "stock"} for k, ln in enumerate(dj.LANGS) if ln != "be"] + [{"id": "own-1", "name": "Mine", "lang": "en", "gender": "male", "kind": "own"}]

    def idle(self):
        return True

    def place(self, card="auto", quick=False):
        return {"ok": False, "ever": False, "card": None, "say": dj.SAY["no_card"]} if a.no_card else {"ok": True, "ever": True, "card": 0, "say": ""}

    def read(self, links, voice, lang, card="auto", patient=False, stop=lambda: False):
        out = {}
        for r in links:
            t = np.arange(int(44100 * max(2.0, len(dj.TAG.sub("", r["text"])) / 15))) / 44100
            out[r["id"]] = ((0.05 * np.sin(2 * np.pi * 160 * t) * (0.55 + 0.45 * np.sin(2 * np.pi * 4 * t))).astype(np.float32), 44100)
        if patient:
            time.sleep(2)
        return out


class Writer(dj.Writer):
    def state(self, way, money=0, spent=0.0):
        return {"ok": False, "say": "" if way == "own" else "He speaks with phrases written beforehand"}


S.dj = dj.Hosts(S, Voice(), Writer(T, lambda: USER))
dj.LEAD_S, dj.BATCH_S = (25, 3600) if a.stay else (12, 60)
dj.OFTEN.update(shipped=140 if a.stay else 20)


def call(method, route, body=None, q=None):
    code, data, ctype, _ = radio.answer(method, route, q or {}, json.dumps(body).encode() if body is not None else b"", {}, "127.0.0.1")
    return code, json.loads(data) if ctype.startswith("application/json") else data


def get(url):
    with urllib.request.urlopen(url, timeout=10) as r:
        return r.read()


for x in (signal.SIGTERM, signal.SIGINT):
    signal.signal(x, lambda *_: sys.exit(0))
try:
    call("POST", "station", {"name": "The Olive House", "stream": {"port": TOWER}})
    ids = [call("POST", "channel", {"op": "make", "fields": {"name": n, "line": ln}})[1]["channel"]["id"] for n, ln in (("Living Water", "songs of hope, day and night"), ("Night Harbour", "quiet songs"))]
    if not a.no_card:
        check(call("POST", "channel", {"c": ids[0], "fields": {"dj": {"on": True, "name": "Robin" if a.lang == "en" else "Саша", "lang": a.lang}}})[0] == 200, "the host is on")
    radio_room.start(T)
    call("POST", "air", {"c": "all", "on": True})
    for _ in range(400):
        st = call("GET", "state")[1]
        if all(c["up"] and c["now"] for c in st["channels"]):
            break
        time.sleep(0.3)
    check(all(c["up"] for c in st["channels"]), "both channels are on the air")
    print(json.dumps({"room": f"http://127.0.0.1:{PORT}/", "tower": f"http://127.0.0.1:{TOWER}/", "channels": ids}), flush=True)
    if a.stay:
        while True:
            time.sleep(1)
    t = time.time()                                                     # while the songs are being measured the line is dealt anew, and his words go with it: only then is the time counted
    while time.time() - t < 240 and any((S.pools.get(c) or {}).get("songs", 0) < len(TITLES) or (S.pools.get(c) or {}).get("measuring") for c in ids):
        time.sleep(0.5)
    check(all((S.pools.get(c) or {}).get("songs") == len(TITLES) for c in ids), f"the songs are measured ({time.time() - t:.0f} s)")
    check(call("POST", "channel", {"c": ids[1], "fields": {"dj": {"on": True, "name": "Kim", "lang": "de"}}})[0] == 200, "a second host on the second channel")
    page = json.loads(get(f"http://127.0.0.1:{PORT}/api/radio/dj?c={ids[0]}"))
    check(page["dj"]["on"] and page["now"]["voice"] == "stock-en" and page["may"] == "", "the room's own port tells of him")
    seen, kim, t = [], [], time.time()
    while time.time() - t < 240 and not (seen and kim):
        for c, to in ((ids[0], seen), (ids[1], kim)):
            j = json.loads(get(f"http://127.0.0.1:{TOWER}/{c}/now.json"))
            if (j.get("now") or {}).get("host"):
                to.append(j["now"])
        time.sleep(0.3)
    check(kim and {n["host"] for n in kim} == {"Kim"} and {n["host"] for n in seen} == {"Robin"}, f"two channels, two hosts, neither on the other's air ({len(seen)}, {len(kim)})")
    check(seen and seen[0]["host"] == "Robin" and (seen[0]["kind"] == "voice" and seen[0]["title"] == "" or seen[0]["kind"] == "song" and seen[0]["title"] and seen[0]["host_s"] > 1), f"the listeners' now.json says who is at the microphone ({[(n['kind'], n['host'], n.get('host_s')) for n in seen][:2]})")
    text = get(f"http://127.0.0.1:{TOWER}/{ids[0]}/now.json").decode() + get(f"http://127.0.0.1:{TOWER}/channels.json").decode()
    check("voice/" not in text and str(T) not in text and "stock-" not in text and '"fish": true' in text, "and nothing of where his voice lies; his makers are named")
    c, j = call("POST", "dj", {"c": ids[0], "op": "hear"})
    check(c == 200 and j["ear"] == "making", "hear him: asked")
    for _ in range(100):
        e = call("GET", "state")[1]["channels"][0]["dj"]["ear"]
        if e["state"] != "making":
            break
        time.sleep(0.3)
    j["text"] = e.get("text")
    check(bool(j["text"]), f"  «{j['text']}»")
    wav = get(f"http://127.0.0.1:{PORT}/api/radio/dj/ear?c={ids[0]}") if e["state"] == "ready" else b""
    check(wav[:4] == b"RIFF" and len(wav) > 48000 * 4 * 15, f"  a real joint for the owner's ear alone ({len(wav) / 192000:.0f} s, he begins at {e.get('at')} s) {e.get('say')}")
    check(not any(r["text"] == j["text"] and r["state"] == "voiced" for r in S.dj.book(ids[0])[-1:]), "  and it stands in no line")
finally:
    call("POST", "air", {"c": "all", "on": False, "now": True})
    time.sleep(4)
    k = rp.get_json(S.root / "run" / "keeper.json").get("pid")
    if k:                                                               # its own keeper, begun by this very station
        os.kill(k, signal.SIGTERM)
        time.sleep(3)
    radio_room.stop()
    shutil.rmtree(T, ignore_errors=True)
print("radio_dj_stage: " + ("all good" if not FAILED else f"{len(FAILED)} FAILED"), flush=True)
os._exit(bool(FAILED))
