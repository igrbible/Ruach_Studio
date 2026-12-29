"""HERESY 3519 · a channel sent to another station too (lab/radio_send.py), and what must not break a song: the second stream switched on and off, a page that
changed, the end asked of an air. A keeper, an air, a tower and a server of the Icecast kind made here, on 127.0.0.1 alone.
    .venv/bin/python lab/test_radio_send.py"""
import base64
import json
import math
import os
import re
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "2")
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np
import soundfile as sf
import radio
import radio_keeper as rk
import radio_prep as rp
import radio_tower as tw
from test_radio_kit import FAILED, ask, check, hear, tune

T = Path(tempfile.mkdtemp(prefix="radio-send-"))
R, OUT, SR = T / "user" / "radio", T / "outputs", 48000
RUN, PORT = R / "run", 18900 + os.getpid() % 400


class Ice(threading.Thread):
    """a server of the Icecast kind: a source with the right password is heard, the titles are written down"""

    def __init__(self, old=False):
        super().__init__(daemon=True)
        self.old, self.sound, self.titles, self.heads, self.refused, self.lines = old, b"", [], [], 0, []
        self.srv = socket.create_server(("127.0.0.1", 0))
        self.port = self.srv.getsockname()[1]
        self.start()

    def run(self):
        while True:
            try:
                s, _ = self.srv.accept()
            except OSError:
                return
            threading.Thread(target=self.one, args=(s,), daemon=True).start()

    def one(self, s):
        b = b""
        while b"\r\n\r\n" not in b:
            d = s.recv(4096)
            if not d:
                return
            b += d
        head, _, rest = b.partition(b"\r\n\r\n")
        first, *more = head.decode("utf-8").split("\r\n")
        method, target, proto = first.split(" ")
        h = {k.lower(): v.strip() for k, _, v in (x.partition(":") for x in more)}
        self.heads.append((method, target, h))
        if h.get("authorization") != "Basic " + base64.b64encode(b"source:right").decode():
            self.refused += 1
            s.sendall(b"HTTP/1.0 401 Authentication Required\r\nContent-Type: text/plain\r\n\r\nno")
            return s.close()
        if method == "GET":
            q = dict(urllib.parse.parse_qsl(target.partition("?")[2]))
            self.titles.append((q.get("mount"), q.get("song")))
            s.sendall(b"HTTP/1.0 200 OK\r\n\r\nok")
            return s.close()
        if self.old and method == "PUT":
            s.sendall(b"HTTP/1.0 400 Bad Request\r\n\r\n")
            return s.close()
        s.sendall(b"HTTP/1.1 100 Continue\r\n\r\n" if method == "PUT" else b"HTTP/1.0 200 OK\r\n\r\n")
        self.lines.append(s)
        self.sound += rest
        try:
            while d := s.recv(65536):
                self.sound += d
        except OSError:
            pass


def take(name, sec, f, loras=None):
    d = OUT / name
    d.mkdir(parents=True)
    t = np.arange(int(sec * SR)) / SR
    x = 0.2 * np.sin(2 * math.pi * f * t) * (0.8 + 0.2 * np.sin(4 * t))
    sf.write(d / "audio.flac", np.stack([x, x], 1).astype(np.float32), SR)
    (d / "request.json").write_text(json.dumps({"style": "pop", "lyrics": f"[verse]\nthe words of the song {name} stand here", **({"loras": loras} if loras else {})}))
    (d / "meta.json").write_text(json.dumps({"title": name.title(), "model": "RS-FTW-4.6B-Q8_0"}))
    return rp.prep(d)


def item(name, sec):
    return {"id": name + "-" + tw.secrets.token_hex(3), "kind": "song", "class": "hit", "take": name, "title": name.title(), "seconds": sec}


def until(f, sec=25):
    t = time.monotonic()
    while time.monotonic() - t < sec:
        if f():
            return round(time.monotonic() - t, 1)
        time.sleep(0.1)
    return None


def j(n):
    return rk.get(RUN / f"{n}.json")


def write(**k):
    rk.put(R / "channels" / "a" / "channel.json", dict({"id": "a", "name": "Alpha", "line": "songs", "genre": "Rock, Folk", "colour": "gold", "sources": [{"kind": "tagged"}]}, **k))


take("secret", 45, 300, [{"id": "duduk-yt-r16/x.safetensors", "ar": 0.3, "nar": 0.3}])
take("clean", 40, 440)
take("longer", 300, 500)
ice = Ice()
SEND = {"on": True, "url": f"http://127.0.0.1:{ice.port}", "mount": "/live", "user": "source", "kbps": 192, "artist": ""}
write()
rk.put(R / "station.json", {"name": "My Station", "stream": {"port": PORT}, "page": {"ai_line": True, "count": "always"}})
PLAN = [item("secret", 45), item("clean", 40), item("longer", 300), item("clean", 40)]
rk.put(R / "channels" / "a" / "plan.json", {"items": PLAN})
(T / "build" / "tools" / "console" / "radio-public").mkdir(parents=True)
(R / "public").mkdir()
(R / "public" / "index.html").write_text("<title>one</title>")
(R / "send").mkdir()
(R / "send" / "a").write_text("wrong")
rk.put(RUN / "orders.json", {"on": {"a": True}, "how": "song", "boot": rk.boot_id()})
k = subprocess.Popen([sys.executable, str(HERE / "radio_keeper.py"), "--kit", str(T), "--dir", str(R), "--outputs", str(OUT)], stderr=open(T / "keeper.log", "ab"), start_new_session=True)
check(until(lambda: j("a").get("now") and ask(PORT, "/a/now.json", timeout=2)[0] == 200, 40) is not None and j("a")["now"]["take"] == "secret", "on the air, with a song made with an adapter: at home it may sound")
pa, pt = j("a")["pid"], j("tower")["pid"]
s, head, first = tune(PORT, "a")

# ---- the second stream comes and goes under the songs
one = j("a")["now"]["id"]
rk.put(R / "station.json", {"name": "My Station", "stream": {"port": PORT, "mp3_192": True}, "page": {"ai_line": True, "count": "always"}})
t = until(lambda: ask(PORT, "/a/live-192.mp3", "HEAD")[0] == 200, 15)
x = socket.create_connection(("127.0.0.1", PORT), timeout=5)
x.sendall(b"GET /a/live-192.mp3 HTTP/1.1\r\nHost: x\r\n\r\n")
b = hear(x, 4).partition(b"\r\n\r\n")[2]
check(t is not None and j("a")["pid"] == pa and j("a")["now"]["id"] == one and tw.frames_ok(b[:len(b) // 576 * 576], 576) and len(b) > 48000, f"the second stream switched on: there in {t} s, and the song plays on ({len(b) // 576} finer frames heard)")
rk.put(R / "station.json", {"name": "My Station", "stream": {"port": PORT, "mp3_192": False}, "page": {"ai_line": True, "count": "always"}})
time.sleep(3)
b = hear(x, 4)
check(j("a")["pid"] == pa and j("a")["now"]["id"] == one and len(b) > 20000, "switched off: nobody's song stops")
check(b.count(b"\xff\xfb\x94") > 30 and ask(PORT, "/a/live-192.mp3")[0] == 404, "who heard it goes on with the usual stream, on the same line")
x.close()
b = hear(s, 1, first)
check(len(b) > 16000 * 8, "and the listener beside was never cut off")

# ---- the page changes, the tower stays
check(b"one" in ask(PORT, "/")[2], "the owner's page")
(R / "public" / "index.html").write_text("<title>two of them</title>")
(R / "public" / "theme.css").write_text("body{}")
t = until(lambda: b"two of them" in ask(PORT, "/")[2] and ask(PORT, "/theme.css")[0] == 200, 15)
check(t is not None and j("tower")["pid"] == pt, f"a page that changed is read again in {t} s by the same tower: no player is cut off")
s.setblocking(False)
got = b""
try:
    while d := s.recv(1 << 20):
        got += d
except BlockingIOError:
    pass
check(len(got) > 16000 * 2, "   the listener's line is the same one")

# ---- to another station
write(send=SEND)
t = until(lambda: j("send.a").get("say"), 20)
check(t is not None and ice.lines == [] and ice.sound == b"" and "waits for a song" in j("send.a")["say"], f"switched on while such a song sounds: nothing goes out, and it says so «{j('send.a').get('say')}»")
t = until(lambda: ice.refused, 60)
check(t is not None and until(lambda: "password" in j("send.a").get("say", ""), 5) is not None and not j("send.a")["up"], f"then a password that is wrong: said in words «{j('send.a').get('say')}»")
n = ice.refused
time.sleep(4)
check(ice.refused == n, "and not tried again and again")
(R / "send" / "a").write_text("right")
t = until(lambda: j("send.a").get("up") is True and len(ice.sound) > 48000, 30)
check(t is not None, f"the right one: the sound is there in {t} s")
m, h = next((m, h) for m, tg, h in reversed(ice.heads) if m in ("PUT", "SOURCE"))
check(m == "PUT" and h["content-type"] == "audio/mpeg" and h["ice-name"] == "Alpha" and h["ice-public"] == "0" and h["ice-genre"] == "Rock, Folk,ai-generated" and "transfer-encoding" not in h, "as a source of the Icecast kind, with its name and its genre, and in no list")
b = ice.sound[ice.sound.find(b"\xff\xfb\xb4"):]
check(tw.frames_ok(b[:576 * 40], 576), "in 192 kbit/s, though our own second stream is off")
until(lambda: any(x[1] and "Clean" in x[1] or "Longer" in (x[1] or "") for x in ice.titles), 15)
check(ice.titles and ice.titles[-1][0] == "/live" and ice.titles[-1][1] in ("My Station - Clean", "My Station - Longer") and not any("Secret" in (x[1] or "") for x in ice.titles), f"titles as «Artist - Title», and not a word of the song that stays at home ({ice.titles[-1:]})")
check(j("tower")["listeners"] == 1 and json.loads(ask(PORT, "/a/now.json")[2])["listeners"] == 1, "nobody counts it among the listeners")
s.close()
c, _, _ = ask(PORT, "/a/live-192.mp3", head=("X-Radio-Send: guessed-token-of-a-stranger",))
check(c == 404, "and a stranger who says he is it gets nothing")
time.sleep(3)
f = T / "sent.mp3"
f.write_bytes(ice.sound)
r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-f", "f32le", "-ac", "1", "-ar", "48000", "pipe:1"], capture_output=True)
y = np.frombuffer(r.stdout, np.float32)
sp = np.abs(np.fft.rfft(y[-4 * SR:] * np.hanning(4 * SR)))
f0 = np.argmax(sp) / 4
low = max((float(np.abs(np.fft.rfft(y[i:i + SR] * np.hanning(SR)))[298:303].max()) for i in range(0, len(y) - SR, SR)), default=0)
check(min(abs(f0 - 440), abs(f0 - 500)) < 3 and low < 60, f"what they hear is our song ({f0:.0f} Hz) and nowhere the other one ({low:.1f})")
t = time.monotonic()
ice.lines[-1].shutdown(socket.SHUT_RDWR)
ice.lines[-1].close()
n = len(ice.lines)
t = until(lambda: len(ice.lines) > n, 20)
check(t is not None and 1 < t < 12, f"the line broken there: called again in {t} s")
pa2 = j("a")["pid"]
write(send=dict(SEND, on=False))
t = until(lambda: "send:a" not in j("keeper").get("kids", {}), 10)
check(t is not None and j("a")["pid"] == pa2 == pa, f"switched off: gone in {t} s, our own air as it was")
old = Ice(old=True)
write(send=dict(SEND, url=f"http://127.0.0.1:{old.port}", kbps=128))
t = until(lambda: len(old.sound) > 30000, 30)
check(t is not None and [m for m, _, _ in old.heads if m != "GET"][:2] == ["PUT", "SOURCE"], "a server that knows only the old way is spoken to in it")
check(ask(PORT, "/a/live.mp3", "HEAD")[0] == 200, "our own stream beside it")

# ---- what registers and old radios read
c, h, _ = ask(PORT, "/a/live.mp3", "HEAD")
h = h.lower()
check(c == 200 and "content-type: audio/mpeg\r\n" in h and "accept-ranges: none" in h and "icy-name: alpha" in h and "icy-genre: rock,folk,ai-generated" in h and "icy-br: 128\r\n" in h and "icy-pub: 0" in h and f"icy-url: http://radio/a\r\n" in h and "ice-audio-info: channels=2;samplerate=48000;bitrate=128" in h
      and "\r\nicy-metaint:" not in h and "content-length" not in h, "HEAD says what a register asks for" + ("" if "icy-genre: rock,folk,ai-generated" in h else " " + h))
x = socket.create_connection(("127.0.0.1", PORT), timeout=5)
x.sendall(b"GET /a/live.mp3 HTTP/1.0\r\nHost: radio\r\nRange: bytes=0-\r\nIcy-MetaData: 1\r\n\r\n")
b = hear(x, 1.5)
x.close()
check(b.startswith(b"HTTP/1.1 200 OK") and b"icy-metaint: 16000" in b and b"chunked" not in b.lower()[:900] and b"icy 200" not in b.lower()[:20], "an old player with HTTP/1.0 and a Range: 200, titles as it asked, no chunks")
c, h, b = ask(PORT, "/status-json.xsl")
i = json.loads(b)["icestats"]
check(c == 200 and "application/json" in h and i["source"]["listenurl"] == "http://radio/a/live.mp3" and i["source"]["server_type"] == "audio/mpeg" and i["source"]["bitrate"] == 128 and i["source"]["title"] and i["server_id"] == "Ruach Studio Radio", "the state in Icecast's own form")
check(ask(PORT, "/status.xsl")[0] == 200 and b"/a/live.mp3" in ask(PORT, "/status.xsl")[2], "and for a person's eye")
c, h, b = ask(PORT, "/a/listen.m3u")
check("Content-Type: audio/x-mpegurl\r\n" in h and b.endswith(b"http://radio/a/live.mp3\n") and "audio/x-scpls" in ask(PORT, "/a/listen.pls")[1], ".m3u and .pls, a plain address in both")

# ---- a setting that wants another air waits for the song's end; asked to end, it writes down what sounded
now = j("a")["now"]
rk.put(RUN / "orders.json", {"on": {"a": True}, "how": "song", "boot": rk.boot_id(), "again": {"a": 2}})
until(lambda: j("a").get("ending"), 5)
check(j("a").get("ending") is True and j("a")["now"]["id"] == now["id"] and rk.alive(pa), "an air that must begin anew waits for the song's end")
os.kill(pa, signal.SIGTERM)
until(lambda: not rk.alive(pa), 5)
rows = [json.loads(x) for f in sorted((R / "channels" / "a" / "air").glob("*.jsonl")) for x in f.read_text().splitlines()]
row = next((x for x in rows if x.get("id") == now["id"]), None)
check(row is not None and row["how"] == "off" and row["seconds"] > 0, f"ended from outside: the song that sounded is in the log ({row and row['how']})")

# ---- the lab's own side
os.environ["RUACH_RADIO_DIR"] = str(T / "user2" / "radio")
(T / "user2").mkdir()
(T / "user2" / "collection.json").write_text(json.dumps({"gems": ["secret", "clean", "longer"]}))
radio.setup(T, OUT, lambda: T / "user2")
S = radio.at("")
S.start_threads = lambda: None


def call(method, route, body=None, q=None, peer="127.0.0.1"):
    code, data, _, _ = radio.answer(method, route, q or {}, json.dumps(body).encode() if body is not None else b"", {}, peer)
    return code, json.loads(data)


c = call("POST", "channel", {"op": "make", "fields": {"name": "B"}})[1]["channel"]["id"]
S.turn(c)
check("secret" in {i["take"] for i in S.plan(c)["items"]}, "at home a song made with an adapter plays")
check(call("POST", "send", {"c": c, "on": True})[0] == 400 and call("POST", "send", {"c": c, "url": "ftp://x"})[0] == 400 and call("POST", "send", {"c": c, "url": "http://a:b@x"})[0] == 400, "no address, no sending; and no password inside one")
x = {"c": c, "url": f"http://127.0.0.1:{ice.port}", "mount": "live", "password": "right", "on": True}
r = call("POST", "send", x)
check(r[0] == 409 and r[1]["ask"] == "sure" and r[1]["at_home"] == 1 and r[1]["songs"] == 2 and not S.channel(c)["send"]["on"], f"asked twice, with how many songs stay at home ({r[1].get('at_home')}) and why {r[1].get('at_home_by')}")
r = call("POST", "send", dict(x, sure=True))
p = S.root / "send" / c
check(r[0] == 200 and p.stat().st_mode & 0o77 == 0 and "right" not in json.dumps([call("GET", "state")[1], call("GET", "channel", q={"c": c})[1], r[1]]), "the password lies apart, the owner's alone, and stands in no answer")
check({i["take"] for i in S.plan(c)["items"]} == {"clean", "longer"} and call("GET", "state")[1]["channels"][0]["send"]["at_home_by"] == {"lora": 1}, "the line holds only what may go there, and the room says how many do not and why")
x_ = json.dumps([call("GET", "state", peer="192.0.2.7")[1], call("GET", "channel", q={"c": c}, peer="192.0.2.7")[1]])
check(not re.search(rf"(?<![0-9a-z.]){ice.port}(?![0-9a-z.])", x_) and '"on": true' in x_, "a guest of the house sees that it is sent, not where")      # the port as a number by itself: its digits may stand in a name of letters and numbers by chance
check(call("POST", "send/test", {"c": c}) == (200, {"ok": True, "say": "the other station takes this name and password"}), "the line tried")
with socket.create_server(("127.0.0.1", 0)) as gone:
    nobody = gone.getsockname()[1]
call("POST", "send", {"c": c, "on": False, "url": f"http://localhost:{nobody}"})
check(call("POST", "send/test", {"c": c})[1] == {"ok": False, "say": "the other station does not answer"}, "nobody at that address: said in the room's own words, not the system's")
call("POST", "send", {"c": c, "url": x["url"], "on": True, "sure": True})
check(call("POST", "send", x, peer="192.0.2.7")[0] == 401 and call("POST", "send", {"c": c, "on": True, "url": "http://x", "mount": "/y", "password": "z", "sure": True}, {"scope": "claude"})[0] in (400, 404), "the owner's key; and never a test page's station")
check(call("POST", "send", {"c": c, "on": False})[0] == 200 and "secret" in {i["take"] for i in S.plan(c)["items"]} | {i["take"] for i in S.turn(c, force=True)["items"]}, "off at a word, and the songs come back")

k.send_signal(signal.SIGTERM)
k.wait(10)
log = (T / "keeper.log").read_text() + "".join(p.read_text(errors="replace") for p in (RUN / "log").glob("*.log"))
check("right" not in log and (RUN / "token").read_text() not in log, "no password and no token in any log")
shutil.rmtree(T, ignore_errors=True)
print("radio_send:", "FAILED" if FAILED else "all good", flush=True)
os._exit(1 if FAILED else 0)
