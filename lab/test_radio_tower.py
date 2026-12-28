"""HERESY 3519 · the Radio's tower as strangers meet it (radio/DESIGN.md §9, §10): what it answers and what it never does, a join in mid-stream, titles, the
stand-ins, greedy, slow and silent clients, five hundred listeners, hearts and the ways to cheat with them, what never leaks, the wall.
    .venv/bin/python lab/test_radio_tower.py"""
import asyncio
import json
import os
import re
import selectors
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import radio_tower as tw
import test_radio_kit as kit
from test_radio_kit import FAILED as BAD, ask, check, hear, mp3, tune

try:                                                     # five hundred listeners, both their ends in this one process: a service begins with 1024 files (the tower itself lifts its limit in main)
    import resource
    _soft, _hard = resource.getrlimit(resource.RLIMIT_NOFILE)
    if _soft != resource.RLIM_INFINITY and _soft < 8192:
        resource.setrlimit(resource.RLIMIT_NOFILE, (8192 if _hard == resource.RLIM_INFINITY else min(8192, _hard), _hard))
except (ImportError, ValueError, OSError):
    pass


def until(what, seconds=20.0):
    """waits for a thing by asking, not by the clock: a loaded machine is slow, not wrong"""
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        try:
            if what():
                return True
        except (OSError, ValueError, KeyError):
            pass
        time.sleep(0.1)
    return False


T = Path(tempfile.mkdtemp(prefix="radio-tower-"))
TOKEN = "t" * 32
(T / "token").write_text(TOKEN)
(T / "public").mkdir()
(T / "public" / "index.html").write_text("<!doctype html><title>x</title>")
(T / "public" / "page.js").write_text("1")
(T / "public" / "secret.txt").write_text("never")
for f in ("scenes.js", "page.css", "face-title-latin.woff2", "icon.png", "FONTS.txt"):
    (T / "public" / f).write_text("x")


class House(threading.Thread):
    """a tower in a thread, its clocks shortened"""

    def __init__(self, *more):
        super().__init__(daemon=True)
        self.args = tw.options(["--port", "0", "--token-file", str(T / "token"), "--public", str(T / "public"), *more])
        self.tower, self.ready = None, threading.Event()
        self.start()
        self.ready.wait(10)
        time.sleep(0.2)
        self.port, self.intake = self.tower.port, self.tower.intake_port
        self.args.bind = "0.0.0.0"                                       # an open station, as strangers meet it; it listens on this machine alone all the same

    def run(self):
        async def go():
            self.tower = tw.Tower(self.args, TOKEN.encode())
            self.tower.beat = 100                                    # not in its first seconds, when an unknown channel is waited for
            self.loop = asyncio.get_running_loop()
            asyncio.get_running_loop().call_later(0.3, self.ready.set)
            await self.tower.run()
        asyncio.run(go())


def Air(house, cid, sound, **meta):                      # noqa: N802
    return kit.Air(house, cid, sound, TOKEN, **meta)


def word(port, cid, head=()):
    s = socket.create_connection(("127.0.0.1", port), timeout=5)
    s.sendall(("\r\n".join([f"GET /events?c={cid} HTTP/1.1", "Host: x"] + list(head)) + "\r\n\r\n").encode())
    b = b""
    while b"event: now" not in b:
        b += s.recv(65536)
    return s, json.loads(re.search(rb"event: word\ndata: (.*)\n", b).group(1)), b


A, B = mp3(12, 440), mp3(12, 880)
h = House("--seats", "700")
a, b = Air(h, "rock", A), Air(h, "hall", B, colour="blue")
a.give(tw.pack_json(b"P", {"name": "Test <Radio>", "donate": {"on": True, "url": "javascript:alert(1)", "words": "x"}, "order": ["hall", "rock"], "theme": "night"}))
a.now("First song")
b.now("Nocturne")
time.sleep(1.5)

# ---- what it answers, and what it never does
for p, want in (("/", 200), ("/rock", 200), ("/page.js", 200), ("/channels.json", 200), ("/rock/now.json", 200), ("/rock/listen.m3u", 200), ("/healthz", 200), ("/index.html", 404), ("/secret.txt", 404), ("/token", 404),
                ("/../token", 404), ("/%2e%2e/token", 404), ("/public/page.js", 404), ("/props", 404), ("/lab/health", 404), ("/settings", 404), ("/feed/sums", 404), ("/nothing", 404), ("/nothing/live.mp3", 404),
                ("/rock/live-192.mp3", 404), ("/cover/00000000", 404), ("//etc/passwd", 404), ("/rock/wish", 404)):
    c, _, _ = ask(h.port, p, timeout=2)
    check(c == want, f"GET {p} → {want}" + ("" if c == want else f", but {c}"))
for m, p, want in (("POST", "/", 404), ("PUT", "/feed/rock", 404), ("DELETE", "/rock", 405), ("PUT", "/page.js", 405), ("POST", "/rock/now.json", 404)):
    c, _, _ = ask(h.port, p, m, b"x")
    check(c == want, f"{m} {p} → {want}" + ("" if c == want else f", but {c}"))
c, hd, _ = ask(h.port, "/")
check("default-src 'none'" in hd and "nosniff" in hd and "Set-Cookie" not in hd and "Server:" not in hd, "the page: a strict policy, no cookie, no name of the program")
check(ask(h.port, "", raw=b"\x16\x03\x01\x02\x00garbage\r\n\r\n")[0] == 400 and ask(h.port, "", raw=b"GET /" + b"a" * 9000 + b" HTTP/1.1\r\n\r\n")[0] in (431, 0), "garbage and a head of nine kilobytes: refused")
j = json.loads(ask(h.port, "/channels.json")[2])
check([c["id"] for c in j["channels"]] == ["hall", "rock"] and j["station"]["donate"] is None and j["station"]["name"] == "Test <Radio>", "the channels in the owner's order; a donation's address that is no https is nothing")

# ---- a join in mid-stream
s, hd, r = tune(h.port, "rock")
r = hear(s, 2.5, r)
s.close()
n = len(r) // 384
check(tw.frames_ok(r[:n * 384], 384) and r[:2] == b"\xff\xfb" and "Content-Length" not in hd and "no-store" in hd, "a join in mid-stream begins on a frame")
p = subprocess.run(["ffmpeg", "-v", "warning", "-f", "mp3", "-i", "pipe:0", "-f", "f32le", "-ac", "1", "pipe:1"], input=r[:n * 384], capture_output=True)
check(not p.stderr.strip() and abs(len(p.stdout) / 4 / 48000 - n * 0.024) < 0.06, f"and decodes from its first one, {n * 0.024:.1f} s without a word of complaint ({p.stderr[:120]})")
check(n * 0.024 > 5, f"the first {n * 0.024 - 2.5:.1f} s at once, so that a player starts right away")

# ---- titles inside
s, hd, r = tune(h.port, "rock", ["Icy-MetaData: 1"])
r = hear(s, 1.0, r)
a.now("Second song's night")
r = hear(s, 2.5, r)
s.close()
k = int(re.search(r"icy-metaint: (\d+)", hd).group(1))
out, titles, at = b"", [], 0
while at + k < len(r):
    out += r[at:at + k]
    at += k
    m = r[at] * 16
    if m:
        titles.append(r[at + 1:at + 1 + m].rstrip(b"\0").decode())
    at += 1 + m
check(titles[0] == "StreamTitle='First song';" and titles[-1] == "StreamTitle='Second song’s night';" and tw.frames_ok(out[:len(out) // 384 * 384], 384), f"titles for the players that ask, the sound whole between them ({titles})")

# ---- the stand-ins
stand = mp3(6, 1200)
sid = tw.hashlib.sha256(stand).hexdigest()[:16]
a.give(tw.pack_json(b"L", [{"id": sid, "title": "Old friend", "size": len(stand), "seconds": 6}]))
a.give(tw.pack(b"R", sid.encode() + struct.pack(">Q", 0) + stand[:60000]))      # the line breaks in the middle of it, and it comes anew from its beginning
for o in range(0, len(stand), 60000):
    a.give(tw.pack(b"R", sid.encode() + struct.pack(">Q", o) + stand[o:o + 60000]))
time.sleep(2.2)
check(a.back and a.back[-1]["have"] == [sid], "the stand-ins laid down before they are wanted, and said")
s, hd, r = tune(h.port, "rock")
r = hear(s, 1.0, r)
a.live = False
time.sleep(0.4)
a.s.close()
t = time.monotonic()
r = hear(s, 8, r)
got = len(r) / 384 * 0.024
check(got > 12 and tw.frames_ok(r[:len(r) // 384 * 384], 384), f"an air that fell: {got:.1f} s of sound in 9 s of time, frames whole, the listener kept")
j = json.loads(ask(h.port, "/rock/now.json")[2])
check(j["now"]["title"] == "Old friend" and j["standin"] and "Second song's night" in [x["title"] for x in j["last"]], "the page says what stands in")
a = Air(h, "rock", A)
a.now("Back again")
r2 = hear(s, 2)
s.close()
j = json.loads(ask(h.port, "/rock/now.json")[2])
check(j["now"]["title"] == "Back again" and not j["standin"] and len(r2) > 16000, "and the air again, on the same line")
check(json.loads(ask(h.port, "/hall/now.json")[2])["now"]["title"] == "Nocturne", "the other channel knows nothing of it")
check(ask(h.port, "/rock/live.mp3", timeout=0.5, raw=b"HEAD /rock/live.mp3 HTTP/1.1\r\nHost: x\r\n\r\n")[0] == 200, "HEAD of the stream answers and ends")

# ---- slow, silent
tw.HEAD_WAIT = 1.0
s = socket.create_connection(("127.0.0.1", h.port))
s.sendall(b"GET / HTTP/1.1\r\n")
t = time.monotonic()
s.settimeout(5)
check(s.recv(10) == b"" and time.monotonic() - t < 3, "one who says nothing is let go")
slow = socket.socket()
slow.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 2048)
slow.connect(("127.0.0.1", h.port))
slow.sendall(b"GET /hall/live.mp3 HTTP/1.1\r\nHost: x\r\n\r\n")
slow_t = time.monotonic()

# ---- hearts, and cheating
tw.COUNT_S, tw.HEART_S, tw.OLD_S, tw.LATE_S, tw.WORD_S = 0.5, 1.5, 3.0, 1.0, 4.0
O = ["Origin: http://radio", "Content-Type: application/json"]


def love(w, aid, cid="rock", head=None, port=None):
    return ask(port or h.port, f"/{cid}/love", "POST", json.dumps({"w": w, "a": aid}).encode(), O if head is None else head)


aid = a.now("Loved one")
e, w, _ = word(h.port, "rock")
check(love(w, aid)[0] == 403, "a heart without listening: no")
s, _, r = tune(h.port, "rock", q="?w=" + w)
check(love(w, aid)[0] == 403, "nor in the first seconds")
time.sleep(3)
check(love(w, aid, head=["Content-Type: application/json"])[0] == 403 and love(w, aid, head=["Origin: https://evil.example"])[0] == 403, "nor from another site's page")
check(love("nobody", aid)[0] == 403 and love(w, aid, "hall")[0] == 409 and love(w, "00" * 6)[0] == 409, "nor with an invented word, on another channel, or for a song that never was")
check(love(w, aid)[0] == 200 and love(w, aid)[0] == 200 and h.tower.channels["rock"].open["hearts"] == 1, "a heart from one who listens, and one only, however often")
check(ask(h.port, "/rock/love", "POST", b"x" * 2000, O)[0] == 413 and ask(h.port, "/rock/love", "POST", b"{}", O)[0] == 400, "a heart of two kilobytes: no")
more = []
for i in range(6):
    e2, w2, _ = word(h.port, "rock")
    s2, _, _ = tune(h.port, "rock", q="?w=" + w2)
    more.append((e2, w2, s2))
time.sleep(3)
for _, w2, _ in more:
    love(w2, aid)
check(h.tower.channels["rock"].open["hearts"] == 3, f"six more words from one network: three hearts in all ({h.tower.channels['rock'].open['hearts']})")
first = aid
aid = a.now("The next one")
time.sleep(0.4)
check(love(w, first)[0] == 200, "a heart that comes a moment late counts for the song it was given to")
time.sleep(2)
for _, _, s2 in more:
    s2.close()
s.close()
time.sleep(0.5)
a.now("Third")
time.sleep(4)
sums = {x["id"]: x for m in a.back for x in m.get("heard", [])}
check(sums[first]["hearts"] == 1 and sums[first]["nets"] <= 1, f"in the sums one network's three hearts weigh as a third of them ({sums[first]})")
check(sums[aid]["of"] <= 3 and sums[aid]["kept"] == 0 and sums[aid]["start"] >= 7, f"«heard to the end»: only old words, three a network ({sums[aid]})")
check(set(sums[aid]) == {"seq", "id", "start", "end", "of", "kept", "nets", "hearts", "love_nets"} and all(isinstance(v, int) for k, v in sums[aid].items() if k != "id"), "the sums hold numbers alone")
e.close()
time.sleep(8)
check(w not in h.tower.words, "a word dies a while after its page")
e, w, _ = word(h.port, "rock")
s, _, _ = tune(h.port, "rock", q="?w=" + w)
time.sleep(3.5)
s2, _, _ = tune(h.port, "hall", q="?w=" + w)
time.sleep(0.3)
check(h.tower.words[w].ch == "hall" and h.tower.words[w].total < 1.7, f"a listener who changes the channel keeps his word, and it begins anew ({h.tower.words[w].ch}, {h.tower.words[w].total:.1f} s)")
s.close(), s2.close(), e.close()

# ---- behind a proxy; who counts as one
p = House("--seats", "40", "--proxy", "127.0.0.1")
pa = Air(p, "rock", A)
time.sleep(1.2)
F = lambda ip: [f"X-Forwarded-For: 6.6.6.6, {ip}"]                                       # noqa: E731
ss = [tune(p.port, "rock", F(f"9.9.{i}.1")) for i in range(20)]
ss += [tune(p.port, "rock", F("5.5.5.5")) for i in range(12)]
full = [x for x in ss if " 503 " in x[1].split("\r\n")[0]]
check(len(full) == 2, f"a house half full: one network holds a quarter of the seats ({12 - len(full)} of its twelve)")
ss += [tune(p.port, "rock", F(f"8.8.{i}.1")) for i in range(14)]
full = [x for x in ss if " 503 " in x[1].split("\r\n")[0]]
check(sum(p.tower.nets.values()) == 40 and len(full) == 6 and "Retry-After" in full[-1][1], "a full house says so and when to come back; those inside stay")
check(p.tower.addresses["5.5.5.5"] == 10 and "127.0.0.1" not in p.tower.addresses, "the proxy's word about the listener is believed, its last one only")
for x in ss:
    x[0].close()
time.sleep(0.8)
check(not p.tower.addresses and not p.tower.nets, "nobody is remembered when they are gone")
s, _, _ = tune(h.port, "rock", F("5.5.5.5"))
check("5.5.5.5" not in h.tower.addresses, "without a proxy nobody's word about an address is taken")
s.close()
try:
    tw.options(["--edge", "--token-file", "x", "--store", "y"])
    check(False, "an edge without its proxy's address does not start")
except SystemExit:
    check(True, "an edge without its proxy's address does not start")

# ---- who feeds
s = socket.create_connection(("127.0.0.1", h.intake))
s.sendall(b'{"token": "false", "c": "rock"}\n' + tw.pack_json(b"N", {"title": "pirate"}))
s.settimeout(3)
check(s.recv(10) == b"" and h.tower.channels["rock"].now["title"] != "pirate", "a feeder with a false token is shown the door")
z = Air(h, "zoo", A)
time.sleep(0.6)
for bad, what in ((tw.pack(b"S", struct.pack(">HQ", 128, 99999) + b"\xff\xfb" + b"x" * 500), "sound that is no frames"), (b"S" + struct.pack(">I", 1 << 30), "a message of a gigabyte"), (tw.pack(b"N", b"[1,2"), "a name that does not read")):
    z = Air(h, "zoo", A)
    time.sleep(0.4)
    z.give(bad)
    time.sleep(0.6)
    check(not z.is_alive() or ask(h.port, "/healthz")[0] == 200, f"{what}: the feeder is let go, the tower stays")
z.live = False
z = Air(h, "zoo", A)
z.now("\u202eevil\x00\nname'; <b>", cover="../../x", words="line\r\nline")
time.sleep(0.6)
j = json.loads(ask(h.port, "/zoo/now.json")[2])["now"]
check(j["title"] == "evil name'; <b>" and j["cover"] is None, f"a name is one line of plain letters ({j['title']!r})")
z.give(tw.pack(b"X", b""))
time.sleep(0.5)
check(ask(h.port, "/zoo/now.json")[0] == 404 and "zoo" not in ask(h.port, "/channels.json")[2].decode(), "a channel taken off the air is gone")

# ---- five hundred
s60 = [tune(h.port, "rock") for _ in range(60)]
check(sum(" 429 " in x[1] for x in s60) >= 9, "a flood from one address: fifty listeners are a school or a church, the next are told to wait")
for x in s60:
    x[0].close()
idle = [socket.create_connection(("127.0.0.1", h.port)) for _ in range(170)]
time.sleep(0.3)
check(h.tower.lines["127.0.0.1"] <= 171 and ask(h.port, "/healthz")[0] == 503, "one address that opens lines and says nothing: past a hundred and fifty it is told to wait")
for s in idle:
    s.close()
time.sleep(1.5)
check(ask(h.port, "/healthz")[0] == 200, "and is answered again when it lets them go")
g = House("--seats", "700", "--proxy", "127.0.0.1")
ga, gb = Air(g, "rock", A), Air(g, "hall", B)
ga.now("One"), gb.now("Two")
time.sleep(1.2)
socks, sel, t = [], selectors.DefaultSelector(), time.monotonic()
for i in range(500):
    s, hd, r = tune(g.port, ("rock", "hall")[i % 2], [f"X-Forwarded-For: 10.{i % 250}.{i // 250}.7"])
    s.setblocking(False)
    socks.append([s, len(r)])
    sel.register(s, selectors.EVENT_READ, socks[-1])
took, cpu0, t = time.monotonic() - t, time.thread_time(), time.monotonic()
lost = 0
while time.monotonic() - t < 15:
    for k, _ in sel.select(0.5):
        d = k.fileobj.recv(1 << 18)
        if not d:
            lost += 1
            sel.unregister(k.fileobj)
        k.data[1] += len(d)
span = time.monotonic() - t
rate = sorted(x[1] for x in socks)
check(lost == 0 and rate[0] > span * 16000 * 0.97, f"five hundred listeners in {took:.1f} s of coming: none lost, the least got {rate[0] / 16000:.1f} s of sound in {span:.0f} s")
j = json.loads(ask(g.port, "/rock/now.json")[2])
check(j["listeners"] == 250, f"and are counted ({j['listeners']})")
for s, _ in socks:
    s.close()
deadline = time.monotonic() + 45
gone = False
slow.settimeout(1)
while time.monotonic() < deadline and not gone:
    gone = h.tower.said["slow"] > 0
    time.sleep(0.5)
check(gone, f"one who takes nothing is let go after {time.monotonic() - slow_t:.0f} s, and nobody waited for him")

# ---- a station for this computer alone, or for the home: no page of another site in a browser there reads it (3546)
FAR = ["Origin: https://evil.example"]
for what, bind, private in (("this computer alone", "127.0.0.1", False), ("the home", "0.0.0.0", True)):
    h.args.bind, h.args.private, h.args.origins = bind, private, ["https://friend.example"]
    said = {p: ask(h.port, p, m, head=FAR, host="127.0.0.1") for p, m in (("/channels.json", "GET"), ("/rock/now.json", "GET"), ("/status-json.xsl", "GET"), ("/rock/live.mp3", "HEAD"), ("/rock/live-192.mp3", "OPTIONS"), ("/nothing", "GET"))}
    check(not any("Access-Control-Allow-Origin" in x[1] for x in said.values()) and said["/channels.json"][0] == said["/rock/live.mp3"][0] == 200, f"a station for {what}: played by any player, read by no page of another site")
    s, _, b_ = word(h.port, "rock", FAR)
    s.close()
    check(b"Allow-Origin" not in b_, "  its events neither")
    c, hd, _ = ask(h.port, "/channels.json", head=["Origin: https://friend.example"], host="127.0.0.1")
    check(c == 200 and "Access-Control-Allow-Origin: https://friend.example" in hd and "Vary: Origin" in hd, "  but by a site the owner named")
h.args.bind, h.args.private, h.args.origins = "127.0.0.1", False, []
check([ask(h.port, "/channels.json", host=x)[0] for x in ("evil.example", "evil.example:8000", "127.0.0.1:8000", "localhost:8000", "[::1]:8000", "house")] == [403, 403, 200, 200, 200, 200], "a name of somebody's site that leads to this computer opens nothing there")
h.args.proxy = "192.0.2.9"
check("Access-Control-Allow-Origin: *" in ask(h.port, "/channels.json", host="radio.test")[1], "behind the owner's own proxy it is open, whatever address it stands on")
h.args.proxy, h.args.bind = "", "0.0.0.0"
check("Access-Control-Allow-Origin: *" in ask(h.port, "/channels.json")[1], "an open one: any site's player")

# ---- old players and careful ones
c, hd, r = ask(h.port, "/rock/listen.pls")
check(c == 200 and "audio/x-scpls" in hd and r.startswith(b"[playlist]") and b"File1=http://radio/rock/live.mp3" in r and b"Length1=-1" in r, "a .pls for the players that want one")
c, hd, r = ask(h.port, "/rock/live.mp3", "HEAD")
check(c == 200 and "audio/mpeg" in hd and "icy-name:" in hd and not r, "HEAD on the stream: its kind and its name, no sound")
c, hd, r = ask(h.port, "/rock/live.mp3", "OPTIONS")
check(c == 204 and "Access-Control-Allow-Origin: *" in hd, "OPTIONS: a player on another site may ask for the titles")
check(all(ask(h.port, "/" + f)[0] == 200 for f in ("scenes.js", "page.css", "face-title-latin.woff2", "icon.png")) and ask(h.port, "/FONTS.txt")[0] == 404, "the page's own files by name, and nothing that lies beside them")

# ---- ill will: lines half closed, words by the hundred, one word on many lines, a cover wanted for weeks
def descriptors():
    return len(os.listdir("/proc/self/fd")) if os.path.isdir("/proc/self/fd") else 0


tw.CLOSE_S, was = 2.0, descriptors()
half = []
for _ in range(40):
    s = socket.socket()
    s.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 2048)
    s.connect(("127.0.0.1", h.port))
    s.settimeout(3)
    s.sendall(b"GET /rock/live.mp3 HTTP/1.1\r\nHost: x\r\n\r\n")
    s.recv(100)
    half.append(s)
time.sleep(3)
for s in half:
    s.shutdown(socket.SHUT_WR)
time.sleep(4)
check(descriptors() - was <= 45, f"forty who close their half and take nothing hold no line of the tower ({descriptors() - was - 40} left)")
for s in half:
    s.close()
tw.WORD_S = 60.0
for _ in range(tw.NET_PAGES + 60):
    word(h.port, "hall")[0].close()
check(len(h.tower.words) <= tw.NET_PAGES + 20 and ask(h.port, "/events?c=hall", timeout=1)[0] == 200, f"pages opened and closed without end keep nobody out ({len(h.tower.words)} words)")
e, w, _ = word(h.port, "hall")
many = [tune(h.port, "hall", q="?w=" + w)[0] for _ in range(10)]
time.sleep(3)
check(h.tower.words[w].cur < 5, f"one word on ten lines hears no faster than one ({h.tower.words[w].cur:.1f} s)")
for s in many + [e]:
    s.close()
h.tower.channels["hall"].standins["f" * 16] = tw.Standin({"id": "f" * 16, "title": "", "size": 384, "cover": "ab" * 8, "seconds": 1, "model": "", "kind": "song"}, open(os.devnull, "rb"))
for i in range(200):
    a.give(tw.pack(b"C", (b"ab" * 8 if not i else b"%016x" % i) + b"\xff\xd8\xff" + b"x" * 50))
time.sleep(0.5)
check("ab" * 8 in h.tower.covers and len(h.tower.covers) <= 120, "after two hundred songs a stand-in still has its cover")
del h.tower.channels["hall"].standins["f" * 16]

# ---- what leaks
said = ""
for path in ("/channels.json", "/rock/now.json", "/hall/now.json", "/rock/listen.m3u", "/rock/listen.pls", "/scenes.js", "/", "/healthz"):
    c, hd, r = ask(h.port, path)
    said += hd + r.decode("utf-8", "replace")
check(not re.search(r"/home/|" + re.escape(str(T)) + r"|" + TOKEN + r"|BF16|\.flac|channel\.json|127\.0\.0\.1", said), "no path, token, file's name or address in any public answer")

for a, w in (("127.0.0.1", 1), ("192.%d.1.5" % 168, 1), ("10.1.1.1", 1), ("::ffff:172.20.0.1", 1), ("fe80::1%eth0", 1), ("8.8.8.8", 0), ("172.32.0.1", 0), ("2001:db8::1", 0), ("x", 0)):
    check(tw.at_home(a) == bool(w), f"{a} is {'' if w else 'not '}of this house")

# ---- the wall
W = """
import sys, socket, os
sys.path.insert(0, %r)
import radio_tower as tw
import test_radio_kit as kit
from test_radio_kit import FAILED as BAD, ask, check, hear, mp3, tune
srv = socket.create_server(("127.0.0.1", 0)); port = srv.getsockname()[1]
print(tw.wall([os.path.dirname(os.__file__), "/usr/lib"], []))
def no(f):
    try: f(); return "open"
    except OSError as e: return type(e).__name__
print(no(lambda: socket.create_connection(("127.0.0.1", port), 2)), no(lambda: open(%r)), no(lambda: open("/etc/passwd")), no(lambda: open("/tmp/x-radio-wall", "w")))
""" % (os.path.dirname(os.path.abspath(__file__)), str(T / "token"))
o = subprocess.run([sys.executable, "-c", W], capture_output=True, text=True).stdout.split()
if o and o[0] == "net":
    check(o[1:] == ["PermissionError"] * 4, f"walled in: no connection out, no file of anybody's ({o})")
else:
    print("  --   this system's kernel has no Landlock with its network part: the tower is not offered to everybody here")
r = subprocess.Popen([sys.executable, "-I", tw.__file__, "--port", "0", "--token-file", str(T / "token"), "--public", str(T / "public"), "--beat", str(T / "beat.json"), "--wall", "must"], env={}, stderr=subprocess.PIPE)
until(lambda: json.loads((T / "beat.json").read_text())["port"] and ask(json.loads((T / "beat.json").read_text())["port"], "/healthz")[0] == 200 or r.poll() is not None)
j = json.loads((T / "beat.json").read_text())
check(r.poll() is None and j["walled"] == "net" and ask(j["port"], "/page.js")[2] == b"1", f"and works behind its wall, begun with nothing in its environment ({j.get('walled')})")
(T / "public" / "page.js").write_text("22")
t = time.time()
while ask(j["port"], "/page.js")[2] != b"22" and time.time() - t < 10:
    time.sleep(0.3)
check(ask(j["port"], "/page.js")[2] == b"22" and r.poll() is None, f"a page that changed is read again from behind the wall too ({time.time() - t:.0f} s)")
r.kill()
srv, hold = socket.create_server(("127.0.0.1", 0)), None      # an outgoing line on a port below those the system lends: once it is free, no other program's line takes it before the tower does
for q in range(21000 + os.getpid() % 9000, 32000):
    hold = socket.socket()
    try:
        hold.bind(("127.0.0.1", q))
        hold.connect(srv.getsockname())
        break
    except OSError:
        hold.close()
r = subprocess.Popen([sys.executable, "-I", tw.__file__, "--port", str(q), "--token-file", str(T / "token"), "--public", str(T / "public"), "--beat", str(T / "beat2.json")], env={}, stderr=open(T / "held.log", "wb"))
until(lambda: b"tried again" in (T / "held.log").read_bytes() or r.poll() is not None)
time.sleep(0.5)
alive = r.poll() is None
srv.accept()[0].close()
time.sleep(0.2)
hold.close()
came = until(lambda: ask(q, "/healthz")[0] == 200)
held = (T / "held.log").read_text("utf-8", "replace")
check(alive and came and "tried again" in held, "its port held for a moment by an outgoing line: waited for, not given up" + ("" if alive and came else f" (port {q}, alive {alive}, then {r.poll()}: {held[-600:]!r})"))
r.kill()
shutil.rmtree(T, ignore_errors=True)
print("radio_tower:", "FAILED" if BAD else "all good", flush=True)
os._exit(1 if BAD else 0)
