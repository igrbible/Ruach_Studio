"""HERESY 3519 · the owner's server and the home machine that calls out to it (radio/DESIGN.md §9.2): an edge behind a proxy with https, the feed, three
channels; the line cut for a moment and for long, a false token, a certificate that does not hold, messages over their size, an edge that restarts while the home
is dark, sums that are numbers and nothing else, a channel taken off.   .venv/bin/python lab/test_radio_edge.py"""
import asyncio
import json
import os
import re
import shutil
import signal
import ssl
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import radio_feed
import radio_nginx
import radio_tower as tw
from test_radio_kit import Air, ask, check, hear, mp3, tune, FAILED

T = Path(tempfile.mkdtemp(prefix="radio-edge-"))
HOME, EDGE = "h" * 30, "e" * 40
(T / "home").write_text(HOME)
(T / "edge").write_text(EDGE)
(T / "false").write_text("f" * 40)
(T / "public").mkdir()
(T / "public" / "index.html").write_text("<!doctype html><title>x</title>")
subprocess.run(["openssl", "req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1", "-nodes", "-days", "2", "-keyout", str(T / "k.pem"), "-out", str(T / "c.pem"), "-subj", "/CN=localhost",
                "-addext", "subjectAltName=DNS:localhost"], check=True, capture_output=True)


class Proxy(threading.Thread):
    """what nginx is here: https outside, the tower inside, X-Forwarded-For its own; cut() breaks every line, dark refuses new ones"""

    def __init__(self, to):
        super().__init__(daemon=True)
        self.to, self.port, self.dark, self.lines, self.log = to, 0, False, set(), []
        self.start()
        while not self.port:
            time.sleep(0.02)

    async def one(self, r, w):
        if self.dark:
            w.close()
            return
        try:
            head = await r.readuntil(b"\r\n\r\n")
            ln, _, rest = head.partition(b"\r\n")
            self.log.append(ln.decode())
            rest = re.sub(rb"(?im)^x-forwarded-for:.*\r\n", b"", rest)
            ir, iw = await asyncio.open_connection("127.0.0.1", self.to)
            iw.write(ln + b"\r\nX-Forwarded-For: 203.0.113.9\r\nX-Forwarded-Proto: https\r\n" + rest)

            async def pump(a, b):
                try:
                    while d := await a.read(16384):
                        b.write(d)
                        await b.drain()
                except (OSError, asyncio.CancelledError):
                    pass
                finally:
                    b.close()
            t = [asyncio.ensure_future(pump(r, iw)), asyncio.ensure_future(pump(ir, w))]
            self.lines.add((w, iw))
            await asyncio.wait(t)
            self.lines.discard((w, iw))
        except (OSError, asyncio.IncompleteReadError):
            w.close()

    def cut(self):
        for a, b in list(self.lines):
            for w in (a, b):
                self.loop.call_soon_threadsafe(w.transport.abort)

    def run(self):
        async def go():
            self.loop = asyncio.get_running_loop()
            c = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            c.load_cert_chain(T / "c.pem", T / "k.pem")
            s = await asyncio.start_server(self.one, "127.0.0.1", 0, ssl=c)
            self.port = s.sockets[0].getsockname()[1]
            await asyncio.Event().wait()
        asyncio.run(go())


def beat(p):
    for _ in range(100):
        try:
            return json.loads((T / p).read_text())
        except (OSError, ValueError):
            time.sleep(0.1)
    return {}


def edge(port=0):
    (T / "edge.json").unlink(missing_ok=True)
    p = subprocess.Popen([sys.executable, "-I", tw.__file__, "--edge", "--port", str(port), "--proxy", "127.0.0.1", "--token-file", str(T / "edge"), "--store", str(T / "store"), "--public", str(T / "public"),
                          "--beat", str(T / "edge.json"), "--wall"], env={}, stderr=open(T / "edge.log", "ab"))
    return p, beat("edge.json")["port"]


def feed(token="edge", ca="c.pem", url=None):
    (T / "feed.json").unlink(missing_ok=True)
    p = subprocess.Popen([sys.executable, "-E", str(HERE / "radio_feed.py"), "--url", url or f"https://localhost:{px.port}", "--edge-token-file", str(T / token), "--token-file", str(T / "home"),
                          "--beat", str(T / "feed.json")] + (["--ca", str(T / ca)] if ca else []), stderr=open(T / "feed.log", "ab"))
    beat("feed.json")
    return p


ep, eport = edge()
px = Proxy(eport)
A, B = mp3(12, 440), mp3(12, 880)
stand = mp3(20, 1200)
sid = tw.hashlib.sha256(stand).hexdigest()[:16]


class H:
    """the feed's own door on this machine"""
    @property
    def intake(self):
        return beat("feed.json")["intake"]


def lay(a, title="Old friend"):
    a.give(tw.pack_json(b"L", [{"id": sid, "title": title, "size": len(stand), "seconds": 20}]))
    for o in range(0, len(stand), 60000):
        a.give(tw.pack(b"R", sid.encode() + o.to_bytes(8, "big") + stand[o:o + 60000]))


# ---- a false token, a certificate that does not hold
f = feed("false")
a = Air(H(), "rock", A, HOME)
time.sleep(5)
st = beat("feed.json")["channels"]["rock"]
check(not st["up"] and "404" in st["say"] and "rock" not in ask(eport, "/channels.json")[2].decode(), f"a false token: nothing comes in, and it is said ({st['say']})")
f.kill()
a.live = False
f = feed(ca="")
a = Air(H(), "rock", A, HOME)
time.sleep(4)
st = beat("feed.json")["channels"]["rock"]
check(not st["up"] and "certificate" in st["say"], f"a certificate that does not hold: no word is said to it ({st['say']})")
f.kill()
a.live = False
for u in ("http://radio.example.org", "https://user:pw@radio.example.org", "ftp://x.org", "https://"):
    check(not radio_feed.url_ok(u), f"no feed to {u}")
check(radio_feed.url_ok("http://127.0.0.1:8000") and radio_feed.url_ok("https://radio.example.org"), "to an https address, or inside this machine")

# ---- the road
f = feed()
airs = {c: Air(H(), c, s, HOME, colour="blue") for c, s in (("rock", A), ("hall", B), ("psalms", A))}
airs["rock"].give(tw.pack_json(b"P", {"name": "Far Radio", "order": ["rock", "hall", "psalms"]}))
jpg = b"\xff\xd8\xff" + b"j" * 5000
airs["rock"].give(tw.pack(b"C", b"ab" * 8 + jpg))
airs["rock"].now("Far song", cover="ab" * 8)
airs["hall"].now("Far nocturne")
lay(airs["rock"])
time.sleep(4)
j = json.loads(ask(eport, "/channels.json")[2])
check([c["id"] for c in j["channels"]] == ["rock", "hall", "psalms"] and j["station"]["name"] == "Far Radio" and j["channels"][0]["title"] == "Far song", "three channels, their names and songs, at the edge")
check(ask(eport, "/cover/" + "ab" * 8)[2] == jpg, "the cover too")
check(sum(ln.startswith("PUT /feed/") for ln in px.log) >= 3 and not any("token" in ln or EDGE in ln for ln in px.log), "one PUT a channel; no token in any request's line")
s, _, r = tune(eport, "rock", ["X-Forwarded-For: 198.51.100.7"])
r = hear(s, 3, r)
check(tw.frames_ok(r[:len(r) // 384 * 384], 384) and len(r) / 16000 > 7, "a listener at the edge hears it, frames whole")
time.sleep(24)
check(beat("feed.json")["channels"]["rock"]["have"] == 1 and beat("feed.json")["channels"]["rock"]["listeners"] == 1, "the stand-ins went up beside the sound; the listeners' number came back")
check(airs["rock"].back[-1]["listeners"] == 1, "as far as the air")

puts = sum(ln.startswith("PUT") for ln in px.log)
time.sleep(12)
check(sum(ln.startswith("PUT") for ln in px.log) == puts, "a line that nothing breaks is one line, however long")

# ---- the line cut for a moment
q = time.monotonic()
px.cut()
s, _, r = tune(eport, "rock", ["X-Forwarded-For: 198.51.100.7"])
r = hear(s, 8, r)
got = len(r) / 16000
check(beat("feed.json")["channels"]["rock"]["up"] and got > 8 and tw.frames_ok(r[:len(r) // 384 * 384], 384), f"a cut of a moment: the line is up again, {got:.1f} s of sound in 8 s")
idx = [x["title"] for x in json.loads(ask(eport, "/rock/now.json")[2])["last"]]
check("Old friend" not in idx, "and no stand-in was wanted")

# ---- the home is dark
px.dark = True
px.cut()
time.sleep(6)
j = json.loads(ask(eport, "/rock/now.json")[2])
check(j["standin"] and j["now"]["title"] == "Old friend", "the home is dark: the edge plays the stand-ins")
r = hear(s, 5)
check(len(r) / 16000 > 4 and tw.frames_ok(r[:len(r) // 384 * 384], 384), "on the same line of the same listener")
j = json.loads(ask(eport, "/channels.json")[2])
s.close()
ep.send_signal(signal.SIGKILL)
ep.wait()
ep, eport2 = edge(eport)
time.sleep(1)
j = json.loads(ask(eport, "/channels.json")[2])
check([c["id"] for c in j["channels"]] == ["rock"] or "rock" in [c["id"] for c in j["channels"]], "an edge that restarts while the home is dark: it comes back by itself")
s, hd, r = tune(eport, "rock")
r = hear(s, 4, r)
check(len(r) / 16000 > 3.5 and tw.frames_ok(r[:len(r) // 384 * 384], 384) and json.loads(ask(eport, "/rock/now.json")[2])["now"]["title"] == "Old friend", "and plays the stand-ins it kept")
px.dark = False
t = time.monotonic()
while time.monotonic() - t < 40 and not beat("feed.json")["channels"]["rock"]["up"]:
    time.sleep(0.5)
time.sleep(3)
j = json.loads(ask(eport, "/rock/now.json")[2])
check(j["now"]["title"] == "Far song" and not j["standin"], f"the line is back: the air itself again, {time.monotonic() - t - 3:.0f} s after the road opened")
s.close()

# ---- what an edge may say to the home
fd = radio_feed.Feed.__new__(radio_feed.Feed)
ch = radio_feed.Channel("rock")
fd.channels = {"rock": ch}
fd.read_sums({"channels": {"rock": {"listeners": 1e99, "have": ["../../etc", "a" * 16, 7], "heard": [{"id": "<script>", "seq": 1}, {"id": "ab" * 6, "seq": 2, "start": "9999999999", "hearts": -5, "evil": "x" * 9999}, "text"] * 50}}, "exec": "rm"})
h = ch.heard[-1]
check(ch.edge["listeners"] == 1_000_000 and ch.edge_have == {"a" * 16} and set(h) == {"start", "end", "of", "kept", "nets", "hearts", "love_nets", "id", "n"} and h["hearts"] == 0 and len(ch.heard) <= 60,
      "what a taken server may tell the home: bounded numbers and nothing else")

# ---- the edge's own door
auth = ["Authorization: Bearer " + EDGE]
check(ask(eport, "/feed/sums", head=auth)[0] == 200 and ask(eport, "/feed/sums", head=["Authorization: Bearer x"])[0] == 404 and ask(eport, "/feed/sums")[0] == 404, "the sums: only with the token")
check(ask(eport, "/feed/rock", "PUT", b"x", auth)[0] == 411 and ask(eport, "/feed/..%2f", "PUT", b"x", auth)[0] == 404, "a feed comes in pieces, to a channel's name")
big = b"%x\r\n" % 5 + b"N" + (1 << 28).to_bytes(4, "big") + b"\r\n"
check(ask(eport, "/feed/evil", "PUT", head=auth + ["Transfer-Encoding: chunked"], raw=b"PUT /feed/evil HTTP/1.1\r\nHost: x\r\nAuthorization: Bearer " + EDGE.encode() + b"\r\nTransfer-Encoding: chunked\r\n\r\n" + big)[0] == 400,
      "a message over its size ends that feed")
airs["psalms"].give(tw.pack(b"X", b""))
time.sleep(1.5)
check("psalms" not in ask(eport, "/channels.json")[2].decode(), "a channel taken off the air at home leaves the edge")

# ---- the files the Studio writes for the server
c = radio_nginx.conf("radio.example.org")
check("server 127.0.0.1:8000;" in c and c.count("{") == c.count("}") and "%(" not in c and "proxy_request_buffering off" in c, "the nginx file: loopback, whole")
plain = c[c.index("listen 80;"):]
check("chunked_transfer_encoding off" in plain and "listen\\.(m3u|pls)" in plain and "status-json" in plain and "X-Forwarded-Proto http;" in plain and plain.index("return 301") > plain.index("live(-192)"), "port 80: the stream and the players' files as they are, for a radio that knows no https; the rest is sent to https")
for bad in ("x; } server {", "radio.example.org\nevil", "localhost", "-a.org"):
    try:
        radio_nginx.conf(bad)
        check(False, f"no such domain: {bad!r}")
    except ValueError:
        check(True, f"no such domain: {bad!r}")
try:
    radio_nginx.conf("radio.example.org", "elsewhere", upstream="203.0.113.5:7777")
    check(False, "never before the Studio's own port")
except ValueError:
    check(True, "never before the Studio's own port")
import io
import tarfile
names = tarfile.open(fileobj=io.BytesIO(radio_nginx.bundle(T / "public", "radio.example.org"))).getnames()
check({n.split("/", 1)[1] for n in names} == {"radio_tower.py", "radio.conf", "ruach-radio-edge.service", "HOW.txt", "public/index.html"}, "the edge's bundle: the one file, the page, the unit, the nginx file, how")
log = (T / "edge.log").read_text() + (T / "feed.log").read_text()
check(EDGE not in log and HOME not in log and "198.51" not in log, "no token and no listener's address in the logs")
f.kill(), ep.kill()

# ---- what a server says of hearts: numbers only, each once, also when its own count begins anew or it speaks nonsense
import radio_feed as rf
F, c = rf.Feed.__new__(rf.Feed), rf.Channel("a")
F.channels = {"a": c}
F.read_sums({"channels": {"a": {"seq": 500, "heard": [{"id": "0" * 7 + "1", "seq": 499}, {"id": "0" * 7 + "2", "seq": 500}]}}})
F.read_sums({"channels": {"a": {"seq": 3, "heard": [{"id": "0" * 7 + "2", "seq": 2}, {"id": "0" * 7 + "3", "seq": 3}]}}})
check(c.edge["seq"] == 3 and len(c.heard) == 3, "a server that began anew: its new sums are asked for, none is counted twice")
for x in ({"heard": "x", "have": 0, "listeners": "9e99"}, {"seq": "z", "heard": [{"id": ["a"]}, 5]}, [], 7):
    F.read_sums({"channels": {"a": x}})
check(len(c.heard) == 3 and c.edge["listeners"] <= 1_000_000, "nonsense from it is no number")
shutil.rmtree(T, ignore_errors=True)
print("radio_edge:", "FAILED" if FAILED else "all good", flush=True)
os._exit(1 if FAILED else 0)
