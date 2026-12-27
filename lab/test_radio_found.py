"""HERESY 3519 · «Be found» on the lab's side (lab/radio_found.py, radio.py, radio_tower.py): whether a channel is ready for the registers, asked of the station's own
address alone; the picture made square and without holes; what the owner writes for strangers (contact, schedule, genre) and what the stream says of itself only at his
word; the Narrator's makers named only while he speaks on the air; a take under the ear before the air.   .venv/bin/python lab/test_radio_found.py"""
import asyncio
import base64
import http.server
import io
import json
import os
import shutil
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
from PIL import Image
import collection
import radio
import radio_found as rf
import radio_prep as rp
import radio_tower as tw
from test_radio_kit import FAILED, Air, ask, check, mp3, tune

T = Path(tempfile.mkdtemp(prefix="radio-found-"))
OUT, USER = T / "outputs", T / "user"
USER.mkdir()
rng = np.random.default_rng(2)


def take(name, req=None, seconds=30):
    d = OUT / name
    d.mkdir(parents=True)
    sf.write(d / "audio.flac", (rng.standard_normal((48000 * seconds, 2)) * 0.05).astype(np.float32), 48000)
    (d / "request.json").write_text(json.dumps(dict({"style": "rock", "lyrics": f"[verse]\nwords of {name}"}, **(req or {}))))
    (d / "meta.json").write_text(json.dumps({"title": f"Song {name}", "model": "RS-FTW-4.6B-Q8_0", "created": 1790000000}))


for n in ("a", "b", "c"):
    take(n)
take("voice", {"reader": {"engine": "fish-s1", "engine_label": "Drama 3", "credit": "Built with Fish Audio", "voices": {"1": "made-ru-m-drama3"}}}, 6)
collection.save(USER, dict(collection.load(USER), gems=["a", "b"], fire=["c"]))
radio.setup(T, OUT, lambda: USER)
S = radio.at("")


def call(method, route, body=None, q=None, peer="127.0.0.1"):
    code, data, ctype, more = radio.answer(method, route, q or {}, json.dumps(body).encode() if body is not None else b"", {}, peer)
    return code, json.loads(data) if ctype.startswith("application/json") else data


C = call("POST", "channel", {"op": "make", "fields": {"name": "Psalms", "line": "songs of hope", "sources": [{"kind": "marks", "want": ["gem", "fire"]}]}})[1]["channel"]["id"]

# ---- what the owner writes for strangers
for good in ("me@example.org", "https://example.org/write", ""):
    check(call("POST", "station", {"page": {"contact": good}})[0] == 200 and S.station()["page"]["contact"] == good, f"a contact: {good or 'none'}")
for bad in ("javascript:alert(1)", "http://example.org", "call me", "a@b", 'x"@example.org', "https://example.org/<b>"):
    check(call("POST", "station", {"page": {"contact": bad}})[0] == 400, f"no contact: {bad}")
check(call("POST", "station", {"page": {"schedule": "Music day and night\nNew songs on Fridays\x07"}})[0] == 200 and S.station()["page"]["schedule"] == "Music day and night\nNew songs on Fridays", "a schedule in lines")
check(call("POST", "station", {"page": {"listed": "maybe"}})[0] == 400, "the stream says of itself nothing, yes or leave")
check(call("POST", "channel", {"op": "set", "c": C, "fields": {"registers": {"streema": "2026-12-27", "x y": "2026-12-27", "airable": "soon"}}})[1]["channel"]["registers"] == {"streema": "2026-12-27"}, "a register written to is kept with its day, nonsense is not")
check(call("POST", "channel", {"op": "set", "c": C, "fields": {"registers": {"streema": ""}}})[1]["channel"]["registers"] == {}, "and taken back")

# ---- the picture
def data(im, kind="PNG"):                                 # noqa: E302
    f = io.BytesIO()
    im.save(f, kind)
    return f"data:image/{kind.lower()};base64," + base64.b64encode(f.getvalue()).decode()


sign = Image.new("RGBA", (900, 600), (0, 0, 0, 0))
sign.paste((255, 255, 255, 255), (350, 200, 550, 400))
c, j = call("POST", "logo", {"image": data(sign)})
im = Image.open(S.root / "public" / "logo.png")
check(c == 200 and j["logo"] and im.size == (2200, 2200) and im.mode == "RGB" and im.getpixel((5, 5)) == (24, 24, 24) and im.getpixel((1100, 1100)) == (255, 255, 255), "a white sign with holes: square, 2200, on a dark ground")
check(Image.open(S.root / "public" / "icon-512.png").size == (512, 512) and Image.open(S.root / "public" / "icon.png").size == (192, 192), "and the page's two icons")
noise = Image.fromarray(rng.integers(0, 255, (1300, 1300, 3), dtype=np.uint8), "RGB")
check(call("POST", "logo", {"image": data(noise)})[0] == 200 and (S.root / "public" / "logo.png").stat().st_size <= tw.FILE_MAX or Image.open(S.root / "public" / "logo.png").size == (1200, 1200), "a picture that would weigh too much goes smaller")
for bad, w in (("data:image/svg+xml;base64,PHN2Zz4=", "an SVG"), ("data:image/png;base64,AAAA", "no picture at all"), (data(Image.new("RGB", (50, 50))), "one of fifty points")):
    check(call("POST", "logo", {"image": bad})[0] == 400, f"refused: {w}")
check(call("GET", "logo")[0] == 200 and call("GET", "state")[1]["station"]["logo"], "the room sees it")
check(call("POST", "logo", {"image": ""})[1]["logo"] is None and call("GET", "logo")[0] == 404 and not (S.root / "public" / "icon.png").exists(), "taken away: the Studio's own icon stands again")

# ---- is it ready
seen = []


class Edge(http.server.BaseHTTPRequestHandler):
    """an address of the station: plain sound, or a hop to elsewhere"""
    hop = False

    def do_HEAD(self):
        seen.append((self.command, self.path))
        self.send_response(301 if Edge.hop else 200)
        for k, v in ([("Location", "https://example.org/")] if Edge.hop else [("Content-Type", "audio/mpeg")]):
            self.send_header(k, v)
        self.end_headers()

    def log_message(self, *a):
        pass


web = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Edge)
threading.Thread(target=web.serve_forever, daemon=True).start()
U = f"http://127.0.0.1:{web.server_port}"
c, j = call("GET", "ready", q={"c": C, "url": U})
r = {x["id"]: x for x in j["rows"]}
check(c == 200 and r["plain"]["ok"] and not r["open"]["ok"] and not r["https"]["ok"] and r["name"]["ok"] and r["line"]["ok"] and not r["genre"]["ok"] and not r["logo"]["ok"] and r["ai"]["ok"] and r["rights"]["ok"], "a home station: what is ready and what is not")
check(seen == [("HEAD", f"/{C}/live.mp3")] and j["genre"] == "ai-generated", "its own address alone was asked, once")
Edge.hop = True
r = {x["id"]: x for x in call("GET", "ready", q={"c": C, "url": U})[1]["rows"]}
check(not r["plain"]["ok"] and r["plain"]["say"] == "", "plain http that sends on to https: old players find nothing there")
check(call("GET", "ready", q={"c": C, "url": U}, peer="192.0.2.7")[0] == 401, "a guest does not ask")
for bad in ("file:///etc/passwd", "http://user:x@example.org", "ftp://example.org", ""):
    check(call("GET", "ready", q={"c": C, "url": bad})[0] == 400, f"no address: {bad or 'nothing'}")
web.shutdown()
now = time.time()
rows = [{"at": now - 9 * 86400, "seconds": 3600}] + [{"at": now - 8 * 86400 + i * 3600, "seconds": 3600} for i in range(8 * 24)]
check(rf.unbroken(rows, now, now) > 7.9 * 86400 and rf.unbroken(rows[:-3], now, now) < 60, "the days without a hole are counted from the last hole")

# ---- a take under the ear, and the Narrator's makers
c, j = call("GET", "look", q={"take": "a", "c": C})
check(c == 200 and 28 < j["seconds"] <= 30.5 and j["places"] and j["piece"] is None and j["interlude"] is False and call("GET", "look", q={"take": "a"}, peer="192.0.2.7")[0] == 401 and call("GET", "look", q={"take": "../x"})[0] == 404, "a take under the ear: its places and its length; not for a guest")
t0 = time.time()
while time.time() - t0 < 60 and not all(S.air_of(t) for t in "abc"):
    time.sleep(0.5)
    S.turn(C)
check({x["id"]: x for x in call("GET", "ready", q={"c": C, "url": U})[1]["rows"]}["rights"] == {"id": "rights", "ok": True, "n": 0, "wish": True}, "none of its songs needs another's leave")
call("POST", "take", {"name": "a", "op": "rights", "on": True, "sure": True})
r = {x["id"]: x for x in call("GET", "ready", q={"c": C, "url": U})[1]["rows"]}["rights"]
check(r["n"] == 1 and not r["ok"], "one that plays by his word is counted: the registers ask him to promise its rights")
S.turn(C)
check(S.channel(C)["fish"] is False, "songs alone: nobody's voice to name")
call("POST", "take", {"name": "voice", "op": "jingle", "c": C, "on": True})
t0 = time.time()
while time.time() - t0 < 60 and not S.channel(C)["fish"]:
    time.sleep(0.5)
    S.turn(C)
check(S.channel(C)["fish"] is True, "a jingle the Narrator speaks: his makers are named")
call("POST", "take", {"name": "voice", "op": "jingle", "c": C, "on": False})
S.turn(C)
check(S.channel(C)["fish"] is False, "the jingle taken off: no longer")

# ---- what the stream says of itself
TOKEN, PUB = tw.secrets.token_hex(16), T / "pub"
PUB.mkdir()
(PUB / "index.html").write_text("<p>page")
Image.new("RGB", (300, 300)).save(PUB / "logo.png")
(T / "token").write_text(TOKEN)
args, box = tw.options(["--port", "0", "--token-file", str(T / "token"), "--public", str(PUB)]), {}


def tower():
    async def go():
        box["t"] = tw.Tower(args, TOKEN.encode())
        box["t"].beat = 100
        await box["t"].run()
    asyncio.run(go())


threading.Thread(target=tower, daemon=True).start()
while "t" not in box or not getattr(box["t"], "port", 0) or not getattr(box["t"], "intake_port", 0):
    time.sleep(0.1)
time.sleep(0.4)


class H:
    port, intake = box["t"].port, box["t"].intake_port


a = Air(H, "rock", mp3(6, 440), TOKEN, genre="Worship, Rock", fish=True)
a.now("First")


def head_of(**page):
    a.give(tw.pack_json(b"P", dict({"name": "Mine", "contact": "me@example.org", "schedule": "Day and night\nFridays: new"}, **page)))
    time.sleep(0.4)
    s, h, _ = tune(H.port, "rock")
    s.close()
    return h.lower()


h = head_of()
check("icy-pub: 0" in h and "icy-index-metadata" not in h and "icy-genre: worship,rock,ai-generated" in h and "icy-logo: http://radio.test/logo.png" not in h and "/logo.png" in h, "as shipped the stream names itself and asks nobody to list it")
h = head_of(listed="yes")
check("icy-pub: 1" in h and "icy-index-metadata: 1" in h and "icy-version: 2" in h and "/rock/live.mp3" in h and "icy-do-not-index" not in h, "at the owner's word it vouches for its own entry")
h = head_of(listed="leave")
check("icy-index-metadata: 1" in h and "icy-do-not-index: 1" in h and "icy-pub: 0" in h, "and at his word it asks to be taken off")
j = json.loads(ask(H.port, "/channels.json", timeout=1)[2])
check(j["station"]["contact"] == "me@example.org" and j["station"]["schedule"] == "Day and night\nFridays: new" and "listed" not in j["station"] and j["channels"][0]["fish"] is True, "the page gets the contact, the schedule and whether the Narrator speaks here")
head_of(contact="javascript:alert(1)")
check(json.loads(ask(H.port, "/channels.json", timeout=1)[2])["station"]["contact"] == "", "a false contact does not come through the tower")
a.live = False
shutil.rmtree(T, ignore_errors=True)
print("radio_found:", "FAILED" if FAILED else "all good", flush=True)
os._exit(1 if FAILED else 0)
