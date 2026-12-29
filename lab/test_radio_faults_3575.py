"""HERESY 3575 · the Broadcaster's faults of the audit of 28.12.2026, by their classes: a port that another program holds is said before it is saved, and a tower that lives without a
door is no tower that serves (A-03); a soft setting cuts nobody off, a new address asks first (A-37); what was counted from a number goes with the number (A-77); one rule of what may
sound for the plan, the room and the Librarian (A-79); a count of songs before their words are saved (A-81). A whole station of its own, on free ports.
    .venv/bin/python lab/test_radio_faults_3575.py        with --stay PORT [--kit KIT]: the same station with its room on that port, for tools/check-radio-faults.mjs"""
import argparse
import json
import os
import shutil
import socket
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
import radio_keeper as rk
import radio_prep as rp
import radio_tower as tw
from test_radio_kit import FAILED, ask, check, tune

p = argparse.ArgumentParser()
p.add_argument("--stay", type=int, default=0)
p.add_argument("--kit", default=str(HERE.parent))
a = p.parse_args()
T = Path(tempfile.mkdtemp(prefix="radio-faults-"))
OUT, USER = T / "outputs", T / "user"
USER.mkdir()
SND = (np.random.default_rng(1).standard_normal((48000 * 60, 2)) * 0.05).astype(np.float32)
LONG = {**{f"s{i}": 40 + i for i in range(6)}, "tiny": 10, "tail": 30, "import": 40}
for n, (t, sec) in enumerate(LONG.items()):
    d = OUT / t
    d.mkdir(parents=True)
    x = SND[:48000 * sec].copy()
    if t == "tail":
        x[48000 * 12:] = 0                                      # thirty seconds of a file, twelve of a song
    sf.write(d / "audio.flac", x, 48000)
    (d / "request.json").write_text(json.dumps({"style": ["rock, male vocal", "psalm, female vocal"][n % 2], "lyrics": f"[verse]\nthe words of the song number {n} are here"}))
    (d / "meta.json").write_text(json.dumps({"title": f"Song {t}", "model": "import" if t == "import" else "RS-FTW-4.6B-Q8_0", "created": 1790000000 + n, "seconds": sec}))
collection.save(USER, dict(collection.load(USER), gems=list(LONG)))
radio.setup(T, OUT, lambda: USER)
S = radio.at("")


def call(method, route, body=None, **q):
    code, data, ctype, _ = radio.answer(method, route, q, json.dumps(body).encode() if body is not None else b"", {}, "127.0.0.1")
    return code, json.loads(data) if ctype.startswith("application/json") else data


def until(f, sec=30):
    t = time.monotonic()
    while time.monotonic() - t < sec:
        x = f()
        if x:
            return x
        time.sleep(0.1)
    return None


def free():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def beat(n="tower"):
    return rk.get(S.root / "run" / f"{n}.json")


def stay():
    """the station with a room, till its input ends: a channel off the air, whose log holds what a night can bring"""
    import radio_room
    os.environ.update(RUACH_RADIO_PORT=str(a.stay), LAB_HOST_RADIO="127.0.0.1")
    (T / "build" / "tools").mkdir(parents=True)
    (T / "build" / "tools" / "public").symlink_to(Path(a.kit) / "build" / "tools" / "public")
    call("POST", "station", {"name": "Faults", "stream": {"port": free()}})
    c = call("POST", "channel", {"op": "make", "fields": {"name": "Rock"}})[1]["channel"]["id"]
    m = collection.load(USER)
    collection.save(USER, dict(m, gems=[g for g in m["gems"] if g != "import"]))      # the recording stands on no channel yet: the Librarian's first touch
    now, d = time.time(), S.cdir(c) / "air"
    d.mkdir(parents=True, exist_ok=True)
    rows = [("whole", 41), ("stalled", 0), ("short", 0), ("damaged", 0), ("refused: down", 0), ("something new", 0), ("something new", 12)]
    with open(d / (time.strftime("%Y-%m-%d", time.localtime(now)) + ".jsonl"), "a", encoding="utf-8") as f:
        for n, (how, sec) in enumerate(rows):
            f.write(json.dumps({"id": f"{n:012x}", "take": f"s{n % 6}", "title": f"Song s{n % 6}", "kind": "song", "class": "regular", "at": now - 600 + n * 50, "how": how, "seconds": sec}) + "\n")
    until(lambda: (S.pools.get(c) or {}).get("songs") and not S.pools[c]["measuring"], 90)
    radio_room.start(T)
    print(json.dumps({"room": f"http://127.0.0.1:{a.stay}/", "c": c}), flush=True)
    sys.stdin.read()


if a.stay:
    try:
        stay()
    finally:
        k = beat("keeper").get("pid")
        if k:
            os.kill(k, 15)
            time.sleep(3)
        shutil.rmtree(T, ignore_errors=True)
    os._exit(0)
other = socket.create_server(("127.0.0.1", 0))                       # another program
BUSY = other.getsockname()[1]
PORT = free()
try:
    # ---- the port
    c, j = call("POST", "station", {"stream": {"port": BUSY}})
    check(c == 409 and j["port"]["taken"] == BUSY and j["port"]["free"] and str(BUSY) in j["error"] and "ask" not in j, f"a port that another program holds: said at once, with a free one ({j.get('error')} → {(j.get('port') or {}).get('free')})")
    check(S.station()["stream"]["port"] == 8000, "  and not saved")
    check(call("POST", "station", {"stream": {"port": PORT}})[0] == 200 and S.station()["stream"]["port"] == PORT, "a free one is saved without a question")

    # ---- the seats counted from the line's speed
    call("POST", "station", {"stream": {"upload_mbit": 500}})
    many = S.station()["stream"]["seats"]
    call("POST", "station", {"stream": {"upload_mbit": None}})
    check(many == 2604 and S.station()["stream"]["seats"] == 100, f"500 Mbit/s: {many} seats; the number taken away: a hundred, as shipped")
    call("POST", "station", {"stream": {"seats": 40}})
    call("POST", "station", {"stream": {"upload_mbit": None}})
    check(S.station()["stream"]["seats"] == 40, "  seats set by hand stay when there was no speed to take away")

    # ---- what may sound: one rule in every place
    C = call("POST", "channel", {"op": "make", "fields": {"name": "Rock"}})[1]["channel"]["id"]
    until(lambda: (S.pools.get(C) or {}).get("songs") and not S.pools[C]["measuring"] and S.pools[C].get("no", {}).get("tail"), 90)
    no, tk = S.pools[C]["no"], call("GET", "takes")[1]
    check(no["tiny"]["why"] == "short" and no["tail"]["why"] == "short" and no["import"]["why"] == "import", "ten seconds, and twelve in a file of thirty, are no song of the line; a recording brought in waits for a word")
    check(all((x, C) not in [(t, c) for t, v in tk["takes"].items() for c in v] for x in ("tiny", "tail", "import")) and {t: v["why"] for t, v in tk["no"].items()} == {t: v["why"] for t, v in no.items()}, "the Librarian says the same of the same songs, with the same reasons")
    c, j = call("POST", "tag", {"takes": ["tiny", "tail", "s0"], "channel": C, "to": "in"})
    check(j["tagged"] == ["s0"] and {j["no"][t]["why"] for t in ("tiny", "tail")} == {"short"}, "tagged by hand: refused, and why")
    m = collection.load(USER)
    m.setdefault("radio", {})["tail"] = {C: "in"}                    # tagged before this rule was there
    collection.save(USER, m)
    tk = call("GET", "takes")[1]
    check(tk["takes"]["tail"][C] == "no" and tk["no"]["tail"]["why"] == "short" and tk["takes"]["s0"][C] == "in", "a tag of before is not shown as «on the air» when it will never sound")
    check(call("POST", "plan", {"c": C, "op": "add", "take": "tail", "to": "next"})[1].get("why") == "short" and [r["ok"] for r in call("GET", "songs", find="song tail", c=C)[1]["songs"]] == [False], "nor put into the line by hand, nor offered by the search")
    call("POST", "take", {"name": "tiny", "op": "jingle", "on": True, "c": C})
    check("tiny" not in S.rows(S.channel(C))[2] and "tiny" not in call("GET", "takes")[1]["no"], "as a jingle it may be as short as it likes, and is shown so")
    call("POST", "take", {"name": "tiny", "op": "jingle", "on": False, "c": C})

    call("POST", "tag", {"takes": ["s1"], "channel": C, "to": "out"})
    line = lambda: [i["take"] for i in S.plan(C)["items"]]                    # noqa: E731
    j = call("POST", "plan", {"c": C, "op": "add", "take": "s1", "to": "next"})[1]
    S.turn(C), S.turn(C)
    check(j["item"]["take"] == "s1" and line().count("s1") == 1 and call("GET", "takes")[1]["takes"]["s1"][C] == "out", "taken off the channel, then asked for next: it plays this once and stays off")
    call("POST", "take", {"name": "s1", "op": "never", "c": C})
    S.turn(C)
    check("s1" not in line(), "  never again: gone from the line as well")
    call("POST", "tag", {"takes": ["s1"], "channel": C, "to": None})

    # ---- how many songs these words would leave, before they are saved
    was = S.channel(C)["sources"]
    all_, few, none = (call("GET", "songs", c=C, count="1", want="gem", styles=w)[1] for w in ("", "psalm", "nothing such"))
    check(all_["different"] == 6 and few["different"] == 4 and none["different"] == 1 and "rows" not in few and S.channel(C)["sources"] == was, f"counted without saving: {all_['different']}, {few['different']}, {none['different']} (what is tagged stays)")

    # ---- a tower that serves
    call("POST", "air", {"c": C, "on": True})
    up = until(lambda: call("GET", "state")[1]["tower"]["up"] and beat(C).get("beat", 0) > 60 and call("GET", "state")[1]["tower"], 60)
    check(up and up["port"] == PORT and call("GET", "state")[1]["port"] is None, "on the air: the page's lamp is green when its door is open")
    s, head, raw = tune(PORT, C)
    s.settimeout(3)
    pid, got, t0, worst = beat()["pid"], len(raw), time.monotonic(), 0.0

    def hear(sec):
        global got, worst
        t = time.monotonic()
        while time.monotonic() - t < sec:
            a = time.monotonic()
            b = s.recv(65536)
            worst = max(worst, time.monotonic() - a)
            if not b:
                return False
            got += len(b)
        return True


    hear(3)
    c, j = call("POST", "station", {"stream": {"upload_mbit": 20}})
    ok = hear(4)
    check(c == 200 and ok and beat()["pid"] == pid and beat()["seats"] == 104 == S.station()["stream"]["seats"], f"another upload speed: the tower has {beat().get('seats')} seats, and is the same one")
    c, j = call("POST", "station", {"stream": {"origins": ["https://mine.example"]}, "sure": True})
    ok = hear(4) and ok
    love = ask(PORT, f"/{C}/love", "OPTIONS", head=["Origin: https://mine.example"])
    check(ok and beat()["pid"] == pid and love[0] == 204, "a site whose pages may give hearts: the same")
    check(worst < 1.5 and got > 128 / 8 * 1000 * (time.monotonic() - t0 - 1), f"who listened heard all of it ({got // 1000} kB in {time.monotonic() - t0:.0f} s, the longest wait {worst:.2f} s)")
    t = beat()
    x = tw.socket.create_connection(("127.0.0.1", t["intake"]))
    x.sendall(b'{"token": "wrong", "soft": {"seats": 1, "origins": [], "proxy": "", "mark": "x"}}\n')
    x.settimeout(3)
    check(x.recv(100) == b"" and beat()["seats"] == 104, "  nobody without the token changes them")

    # ---- an address that changes, somebody listening
    call("GET", "state")
    until(lambda: beat().get("listeners") == 1, 5)
    new = free()
    c, j = call("POST", "station", {"stream": {"port": new}})
    check(c == 409 and j["ask"] == "sure" and j["listeners"] == 1 and S.station()["stream"]["port"] == PORT and hear(1), "another port while somebody listens: asked first, and nothing is cut meanwhile")
    check(call("POST", "station", {"stream": {"port": new}, "sure": True})[0] == 200 and until(lambda: call("GET", "state")[1]["tower"].get("port") == new and call("GET", "state")[1]["tower"]["up"], 20), "said twice: the page answers on the new one")
    s.close()

    # ---- the port taken behind the station's back
    st = S.station()
    st["stream"]["port"] = BUSY
    S.save_station(st)
    z = until(lambda: (lambda z: z["port"] and z)(call("GET", "state")[1]), 20)
    check(z and not z["tower"]["up"] and z["port"]["taken"] == BUSY and any(str(BUSY) in w for w in z["channels"][0]["trouble"]), f"the tower lives and has no door: the lamp is not green, the trouble is named ({z and z['channels'][0]['trouble']})")
    other.close()
    check(until(lambda: call("GET", "state")[1]["tower"]["up"] and not call("GET", "state")[1]["port"] and not call("GET", "state")[1]["channels"][0]["trouble"], 40), "the other program gone: the page opens by itself, and nothing is said any more")
finally:
    other.close()
    call("POST", "air", {"c": "all", "on": False, "now": True})
    k = beat("keeper").get("pid")
    until(lambda: not beat("keeper").get("kids"), 20)
    if k:
        os.kill(k, 15)
        until(lambda: not rk.alive(k), 10)
shutil.rmtree(T, ignore_errors=True)
print("radio_faults_3575:", "FAILED" if FAILED else "all good")
sys.exit(1 if FAILED else 0)
