"""HERESY 3565 · what the world may read of a station, and what the listeners' page lives by: where in the sound a stream and a song begin, the levels, the last songs with a late
heart and their words, the number of listeners as the owner lets it be told, the link card, the app, the scenes; the published models' names and no other; a song's style by a closed
list; a working name and what the song's own words would call it. And one whole station with an edge of its own, asked at every public address for what must never stand there.
    .venv/bin/python lab/test_radio_page_3565.py"""
import json
import os
import re
import shutil
import signal
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import radio_prep as rp
import radio_tower as tw
import test_radio_kit as kit
from test_radio_kit import FAILED as BAD, ask, check, hear, mp3, tune

T = Path(tempfile.mkdtemp(prefix="radio-page-"))
(T / "token").write_text("t" * 32)
PAGE = next((p for p in (HERE.parent / "build" / "tools" / d / "radio-public" for d in ("console", "public")) if p.is_dir()), None)

# ---- names of models: those really published
(T / "heresy" / "MISC").mkdir(parents=True)
(T / "heresy" / "weights-registry.tsv").write_text("# a comment\n" + "".join("\t".join(r) + "\n" for r in (
    ("YuE2-3B-BF16.gguf", "1", "a", "ours", "goldhub/Ruach_Studio_Models_v2@1", "x"), ("YuE2-3B-RS-FW-2.4x0.75-Q8_0.gguf", "1", "a", "ours", "goldhub/YuE2-RS-Finetunes@1", "x"),
    ("YuE2-RS-FTW-4.6B-BF16.gguf", "1", "a", "ours", "goldhub/YuE2-RS-FTW-4.6B_v2@1", "x"), ("YuE2-Vae-F32.gguf", "1", "a", "ours", "goldhub/x@1", "x"),
    ("YuE2-3B-EAGLE3-draft-Q8_0.gguf", "1", "a", "ours", "goldhub/x@1", "x"), ("YuE2-3B-OTHERS-Q8_0.gguf", "1", "a", "fetched", "somebody/x@1", "x"),
    ("YuE2-8.8B-KEPT-BF16.gguf", "1", "a", "ours", "goldhub/YuE2-kept@1", "x"), ("YuE2-8.8B-SHUT-BF16.gguf", "1", "a", "ours", "goldhub/YuE2-shut@1", "x", "private"))), encoding="utf-8")
(T / "heresy" / "hf-revisions.txt").write_text("# goldhub/YuE2-kept 1   # not out yet\n" + "".join(f"goldhub/{r} 1   # a pin\n" for r in ("Ruach_Studio_Models_v2#part", "YuE2-RS-Finetunes", "YuE2-RS-FTW-4.6B_v2", "x", "YuE2-shut")), encoding="utf-8")
for raw, want in (("BF16", "YuE2-3B"), ("RS-FW-2.4x0.75-BF16", "YuE2-RS-FW-2.4x0.75"), ("YuE2-RS-FW-2.4x0.75", "YuE2-RS-FW-2.4x0.75"), ("RS-FW-3.4x0.7-BF16", "YuE2"), ("RS-FW-9.9x0.9", "YuE2"), ("RS-FTW-4.6B-v2-BF16", "YuE2-RS-FTW-4.6B-v2"),
                  ("RS-FTW-4.6B-Q8_0", "YuE2-RS-FTW-4.6B"), ("5.9B-x54-s0-BF16", "YuE2"), ("4.6B-P2v2-s144-BF16", "YuE2"), ("OTHERS-Q8_0", "YuE2"), ("8.8B-KEPT-BF16", "YuE2"), ("8.8B-SHUT-BF16", "YuE2"), ("Vae", "YuE2"), ("import", ""), ("", "YuE2")):
    check(rp.public_model(raw, T) == want, f"model {raw or '(none)'} → {want or '(none sang)'}" + ("" if rp.public_model(raw, T) == want else f", but {rp.public_model(raw, T)}"))
check(rp.public_model("RS-FTW-4.6B-Q8_0", T / "nowhere") == "YuE2", "no registry here: no name but the family's")

# ---- a song's style, its working name
if PAGE:
    W = json.loads((PAGE / "styles.json").read_text(encoding="utf-8"))["words"]
    check(rp.style_words("Russian, male vocal, industrial metal, Zebulon's secret recipe, dark, 118 bpm") == (["industrial metal", "male vocal", "dark"], "hard"), "a style in three words of the list, and the mood of its scene")
    check(rp.style_words("no synth pads. no clean pop hooks, folk, bandura") == (["folk", "bandura"], "folk"), "«no pop» is no pop")
    for st, want in (("Greek, male choir, orthodox chant, byzantine, drone, sacred, deep reverb", (["chant", "sacred folk", "choir"], "sacred")), ("Latin, Gregorian chant, monophonic male choir in unison, Latin, stone cathedral", (["chant", "choir"], "sacred")),
                     ("Latin, choral requiem, mixed choir and string orchestra", (["requiem", "choir", "orchestra"], "sacred")), ("Spanish, Latin, dance pop, festive, female vocals", (["latin", "pop", "female vocal"], "night")),
                     ("Russian, male vocal, industrial metal, choir drone, Latin American accent", (["industrial metal", "choir"], "hard")), ("Russian, folk ballad, tanpura drone, ritual meditation", (["folk ballad"], "folk")),
                     ("Ukrainian, shamanic ballad, ancient ritual trance, ambient pads", (["ballad"], "calm")), ("Instrumental, solo psaltery, a small plucked board zither with metal strings", (["instrumental", "strings"], "classic")),
                     ("English, Indie folk, operatic male vocals, gospel influence", (["folk", "male vocal"], "folk")), ("English, Piano-driven glam rock, Country-pop", (["rock", "country"], "hard")), ("Instrumental, ambient, drone, soft pads", (["ambient", "instrumental"], "calm"))):
        check(rp.style_words(st) == want, f"«{st[:46]}…»: {' · '.join(want[0])}" + ("" if rp.style_words(st) == want else f", but {rp.style_words(st)}"))
    check(rp.style_words("imported: Pop song of a friend.wav") == ([], ""), "a file's name is no style")
    check(all(w in W for s in ("solo sitar. A slow piece", "Ukrainian, folk pop, sopilka", "Instrumental, techno, energetic") for w in rp.style_words(s)[0]), "only words of the list ever come out")
    check(all(set(v) <= {"kind", "mood", "also", "en", "ru", "uk", "be", "el", "es", "it", "fr", "pt", "de", "ja", "zh", "he"} and v["kind"] in ("genre", "voice", "instrument", "mood") and v.get("mood", "") in tw.SCENES for v in W.values()), f"the list itself: {len(W)} words, each with a mood the tower knows")
    LY = "[Verse]\nRain on the windows of the northern line\nand nobody home\n[Chorus]\nLift me higher, lift me higher\nover the dark river"
    for raw, want in (("Ring 05 · Gospel (en-US)", True), ("Госпел", True), ("Поп-опера, тенор", True), ("Сити-поп", True), ("Lift me higher", False), ("The northern line · gospel", False), ("Neon rivers", False)):
        got = rp.working_name(raw, rp.air_title(raw), LY)
        check(got == want, f"«{raw}» is {'a working name' if want else 'a name'}")
    check(not rp.working_name("Banjo · A", "Banjo", ""), "an instrumental is called what it is")
    check(rp.names_of(LY) == [("Lift me higher", "chorus"), ("Rain on the windows of the northern line", "first")], f"what its own words would call it ({rp.names_of(LY)})")
    check(rp.song_name("(Oh, oh) Пе́сня моя́ — далёкая,") == "Песня моя, далёкая" and rp.song_name("Oh, oh") == "" and rp.song_name("[in awe, slowly] Over the waters") == "Over the waters", "a name without stress marks, and no «Oh, oh»")

# ---- the tower
if not PAGE:
    (T / "public").mkdir()
    (T / "public" / "index.html").write_text("<!doctype html><!-- @card --><title>Radio</title>")
PUB = PAGE or T / "public"
tw.LATE_S, tw.LOVE_S, tw.HEART_S, tw.COUNT_S = 1.0, 9.0, 1.0, 0.3


class House(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True)
        self.args = tw.options(["--port", "0", "--token-file", str(T / "token"), "--public", str(PUB)])
        self.ready = threading.Event()
        self.start()
        self.ready.wait(10)
        time.sleep(0.2)
        self.port, self.intake = self.tower.port, self.tower.intake_port

    def run(self):
        import asyncio

        async def go():
            self.tower = tw.Tower(self.args, b"t" * 32)
            self.tower.beat = 100
            asyncio.get_running_loop().call_later(0.3, self.ready.set)
            await self.tower.run()
        asyncio.run(go())


class Page(threading.Thread):
    """a page's own line: what it is told"""

    def __init__(self, port, c):
        super().__init__(daemon=True)
        self.said, self.s = [], socket.create_connection(("127.0.0.1", port))
        self.s.sendall(f"GET /events?c={c} HTTP/1.1\r\nHost: 127.0.0.1\r\n\r\n".encode())
        self.start()
        while not any(k == "word" for k, _ in self.said):
            if not self.is_alive():
                raise OSError("no such channel yet")
            time.sleep(0.02)
        self.word = next(d for k, d in self.said if k == "word")

    def run(self):
        kind = ""
        for ln in self.s.makefile("rb"):
            if ln.startswith(b"event: "):
                kind = ln[7:].strip().decode()
            if ln.startswith(b"data: "):
                self.said.append((kind, json.loads(ln[6:])))


get = lambda h, p: json.loads(ask(h.port, p, host="127.0.0.1")[2])                            # noqa: E731
h, sound = House(), mp3(12, 440)
a = kit.Air(h, "rock", sound, "t" * 32)
a.give(tw.pack_json(b"P", {"name": "The «Lamp» & <co>", "schedule": "Day and night\nmore", "count": "three", "words": True}))
one = a.now("First", style=["Folk", "female vocal", "x" * 90, "a", "b"], mood="folk", words="la la\nla", frame=a.n)
time.sleep(1.2)
n = get(h, "/rock/now.json")["now"]
check(n["style"] == ["folk", "female vocal", "x" * 40, "a"] and n["scene"] in tw.SCENES["folk"] and abs(n["pos"] - (h.tower.channels["rock"].count[128] - n["frame"]) * 0.024) < 0.6, f"what sounds: its style, its scene, how much of it is out ({n['style']}, {n['pos']} s)")
p = Page(h.port, "rock")
s, _, r = tune(h.port, "rock", q=f"?w={p.word}&t=abc")
r = hear(s, 3.0, r)
t0 = next(d for k, d in p.said if k == "tuned")
lv = "".join(d["v"] for k, d in p.said if k == "levels")
check(t0["t"] == "abc" and abs(h.tower.channels["rock"].count[128] - t0["frame"] - len(r) // 384) < 45, f"where this very stream begins is told to its page alone, by the frame ({t0})")
check(len(lv) >= 30 and all("0" <= c <= "o" for c in lv), f"and how loud it goes on, a letter for four frames ({len(lv)})")
quiet = Page(h.port, "rock")
time.sleep(2.2)
check(not any(k in ("levels", "tuned") for k, _ in quiet.said), "a page that only looks is told neither")
two = a.now("Second", mood="folk", frame=a.n)
time.sleep(0.6)
j = get(h, "/rock/now.json")
L = j["last"][0]
check(L["id"] == one and L["words"] is True and 5 < L["love"] <= 9 and L["seconds"] == 200 and L["scene"] != j["now"]["scene"] and "la la" not in json.dumps(j), "the song before: its id, its scene (not this one's), a heart for some time yet, its words not in every answer")
check(get(h, f"/rock/words/{one}")["words"] == "la la\nla" and ask(h.port, f"/rock/words/{two}", host="127.0.0.1")[0] == 404 and ask(h.port, "/rock/words/00112233", host="127.0.0.1")[0] == 404, "its words by their own address, and nothing where there are none")
time.sleep(1.5)
sums = lambda: [x for m in a.back for x in m.get("heard", []) if x["id"] == one]                 # noqa: E731
kept = lambda what: [time.sleep(0.2) for _ in range(40) if not what()] and what() or what()       # noqa: E731
check(kept(lambda: sums() and sums()[-1]["hearts"] == 0), "its sums are told half a minute after its end, as before")
H = ["Origin: http://127.0.0.1", "Content-Type: application/json"]
love = lambda aid: ask(h.port, "/rock/love", "POST", json.dumps({"w": p.word, "a": aid}).encode(), H, host="127.0.0.1")[0]      # noqa: E731
check(love(one) == 200 and get(h, "/rock/now.json")["last"][0]["hearts"] == 1, "a heart some minutes after the song ended is taken, and stands in the list")
check(kept(lambda: sums()[-1]["hearts"] == 1 and len(sums()) == 2), f"and the sums are told once more for it ({[x['hearts'] for x in sums()]})")
time.sleep(max(0, 9.6 - 0.6 - 1.5))
check(love(one) == 409, "past its minutes: the song has gone by")
# the owner closes the words in the middle of a song: they are nowhere from that moment, whatever the air still says
third = a.now("Third", mood="folk", words="shut me", frame=a.n)
time.sleep(0.4)
had = get(h, "/rock/now.json")["now"]["words"], ask(h.port, f"/rock/words/{one}", host="127.0.0.1")[0]
a.give(tw.pack_json(b"P", {"name": "The «Lamp» & <co>", "schedule": "Day and night\nmore", "count": "three", "words": False}))
time.sleep(0.4)
j, last = get(h, "/rock/now.json"), next(d for k, d in reversed(quiet.said) if k == "now")
check(had == ("shut me", 200) and j["now"]["words"] == "" and not any(r["words"] for r in j["last"]) and all(ask(h.port, f"/rock/words/{x}", host="127.0.0.1")[0] == 404 for x in (one, third)) and last["now"]["words"] == "" and not any(r["words"] for r in last["last"]),
      "the words closed in the middle of a song: gone from it, from the songs before it, from their addresses and from the open pages")
fourth = a.now("Fourth", mood="folk", words="said by an air that has not heard", frame=a.n)
time.sleep(0.4)
check(get(h, "/rock/now.json")["now"]["words"] == "" and ask(h.port, f"/rock/words/{fourth}", host="127.0.0.1")[0] == 404 and get(h, "/rock/now.json")["last"][0]["words"] is False, "  and a word that comes after it is not taken")
a.give(tw.pack_json(b"P", {"name": "The «Lamp» & <co>", "credit": False}))
time.sleep(0.4)
j = get(h, "/rock/now.json")
check(j["now"]["model"] == "" and not any(r["model"] for r in j["last"]), "the model's name closed: at no address either")
a.give(tw.pack_json(b"P", {"name": "The «Lamp» & <co>", "count": "three", "words": True}))
sc = []
for i in range(9):
    a.now(f"Song {i}", mood="hard")
    time.sleep(0.15)
    sc.append(get(h, "/rock/now.json")["now"]["scene"])
check(all(x != y for x, y in zip(sc, sc[1:])) and set(sc) <= set(tw.SCENES["hard"]), f"nine songs of one mood: never the scene of the song before ({sc})")
check(len(get(h, "/rock/now.json")["last"]) == 10, "ten last songs")
a.now("", kind="voice", host="Anna", seconds=6)
time.sleep(0.3)
j = get(h, "/rock/now.json")
check(j["now"]["kind"] == "voice" and j["now"]["host"] == "Anna" and j["now"]["title"] == "" and "Anna" not in json.dumps(j["last"]), "the host at the microphone: his name, no song")
a.now("Over", host="Anna", host_s=4.5)
time.sleep(0.3)
j = get(h, "/rock/now.json")["now"]
check(j["title"] == "Over" and j["host"] == "Anna" and j["host_s"] == 4.5, "or over a song's first seconds")

# how many listen
more = [tune(h.port, "rock")[0] for _ in range(1)]
time.sleep(0.8)
check(get(h, "/rock/now.json")["listeners"] is None and get(h, "/channels.json")["channels"][0]["listeners"] is None and get(h, "/status-json.xsl")["icestats"]["source"]["listeners"] == 2, "two listen: a stranger's page is told nothing, a register's robot the number")
more.append(tune(h.port, "rock")[0])
time.sleep(0.8)
check(get(h, "/rock/now.json")["listeners"] == 3, "three: told")
a.give(tw.pack_json(b"P", {"name": "The «Lamp» & <co>", "count": "never"}))
time.sleep(0.4)
st = ask(h.port, "/status-json.xsl", host="127.0.0.1")[2].decode()
check(get(h, "/rock/now.json")["listeners"] is None and "listener" not in st and get(h, "/channels.json")["channels"][0]["listeners"] is None, "never means never: at no address")
a.give(tw.pack_json(b"P", {"name": "The «Lamp» & <co>", "count": "always", "schedule": "Day and night\nmore"}))
for x in more + [s]:
    x.close()
time.sleep(0.6)
check(get(h, "/rock/now.json")["listeners"] == 0, "always: nought too")

# the link card and the app
c, hd, b = ask(h.port, "/rock", host="127.0.0.1:9")
b = b.decode()
check("<title>The «Lamp» &amp; &lt;co&gt;</title>" in b and 'og:title" content="The «Lamp» &amp; &lt;co&gt;"' in b and 'og:url" content="http://127.0.0.1:9/rock"' in b and 'content="a line · AI music"' in b and "<co>" not in b, "a messenger's link card: the station's name and line, nothing of it read as a tag")
tag = re.search(r"ETag: (\S+)", hd).group(1)
check(ask(h.port, "/rock", head=[f"If-None-Match: {tag}"], host="127.0.0.1:9")[0] == 304 and re.search(r"ETag: (\S+)", ask(h.port, "/rock", host="127.0.0.1:8")[1]).group(1) != tag, "known again by its tag, which is another for another name in it")
m = get(h, "/rock/app.webmanifest")
check(m["name"].startswith("The «Lamp»") and m["start_url"] == "/rock" and m["display"] == "standalone" and "manifest-src 'self'" in hd, "an app of its own under the station's name")

# the line comes back in the middle of a song, or the tower begins anew: how far the song is stays true
k = House()
z = kit.Air(k, "rock", sound, "t" * 32)
z.live = False                                                    # the air has played for two minutes, and goes on by this hand
time.sleep(1.2)
z.now("Half over", frame=3000)
z.give(tw.pack_sound(128, 5000, sound[:40 * 384]))
time.sleep(0.5)
j = get(k, "/rock/now.json")["now"]
check(abs(j["pos"] - 2040 * 0.024) < 0.1, f"a song that began 48 s before this tower did: {j['pos']} s of it are over")

# the air stumbles for some seconds: a stand-in, and then the very song goes on under its own name
def play_on():
    """its sound in time, from the frame it stopped at"""
    t0, n0 = time.monotonic(), z.n
    while z.live:
        q = z.n % (len(sound) // 384 - 8)
        z.give(tw.pack_sound(128, z.n, sound[q * 384:(q + 8) * 384]))
        z.n += 8
        time.sleep(max(0, t0 + (z.n - n0) * 0.024 - time.monotonic()))


z.live, z.n = True, 5040
threading.Thread(target=play_on, daemon=True).start()
st_ = mp3(20, 700)
sid = tw.hashlib.sha256(st_).hexdigest()[:16]
z.give(tw.pack_json(b"P", {"name": "x", "words": True}))
z.give(tw.pack_json(b"L", [{"id": sid, "size": len(st_), "title": "In its place", "seconds": 20, "send": True}]))
for i in range(0, len(st_), 60000):
    z.give(tw.pack(b"R", sid.encode() + struct.pack(">Q", i) + st_[i:i + 60000]))
w = Page(k.port, "rock")
ls, _, _ = tune(k.port, "rock", q=f"?w={w.word}&t=z")
threading.Thread(target=hear, args=(ls, 60), daemon=True).start()
time.sleep(1.5)
before = z.now("Broken off", frame=z.n, words="its words", send=False)
time.sleep(2.5)
heart = lambda aid: ask(k.port, "/rock/love", "POST", json.dumps({"w": w.word, "a": aid}).encode(), H, host="127.0.0.1")[0]      # noqa: E731
gave, was_ = heart(before), get(k, "/rock/now.json")["now"]
z.live = False
time.sleep(4.2)
mid = get(k, "/rock/now.json")
z.live = True
threading.Thread(target=play_on, daemon=True).start()
time.sleep(1.0)
j = get(k, "/rock/now.json")
ch = k.tower.channels["rock"]
check(gave == 200 and mid["standin"] and mid["now"]["title"] == "In its place" and mid["last"][0]["title"] == "Broken off", "the air is silent for four seconds: a song stands in for it")
check(j["now"]["id"] == before and j["now"]["title"] == "Broken off" and not j["standin"] and j["now"]["words"] == "its words" and j["now"]["scene"] == was_["scene"], f"  it is back: the page says the song that sounds, not the one that stood in ({j['now']['title']})")
check(abs(j["now"]["pos"] - (z.n - ch.now["frame"]) * 0.024) < 1.3 and j["now"]["from"] > j["now"]["frame"], f"  with its true place ({j['now']['pos']} s), and since when it is heard again")
check(j["now"]["hearts"] == 1 and heart(before) == 200 and [r["title"] for r in j["last"]].count("Broken off") == 0 and j["last"][0]["title"] == "In its place" and ch.now["send"] is False, "  its heart kept, itself not in the list of what is over, and not let go to another station by the stand-in's leave")
z.now("After it", frame=z.n)
time.sleep(0.5)
j = get(k, "/rock/now.json")
check([r["title"] for r in j["last"]].count("Broken off") == 1 and j["last"][0]["hearts"] == 1, "  and once in the list when it has really ended")

# the page before any script, in the reader's language
for al, want in (("ru-RU,ru;q=0.9", ('<html lang="ru" dir="ltr"', "Таймер сна", 'aria-label="Слушать"', "Без него слушайте здесь")), ("he", ('lang="he" dir="rtl"',)), ("xx", ('lang="en" dir="ltr"', "Sleep timer"))) if PAGE else ():
    b = ask(h.port, "/rock", head=[f"Accept-Language: {al}"], host="127.0.0.1:9")[2].decode()
    check(all(x in b for x in want) and '<h1 id="station">The «Lamp» &amp; &lt;co&gt;</h1>' in b and 'polite">Rock</h2>' in b and 'data-c="rock"' in b and '<audio controls preload="none" src="/rock/live.mp3">' in b and "http://127.0.0.1:9/rock/listen.m3u" in b and "CHANNEL" not in b and "@plain" not in b,
          f"with no script at all ({al}): the station's name, the words of the buttons, a plain player and its true address")

# ---- a whole station and an edge of its own: what must never be read stands in every take
SECRET = ["secret-merge", "Zebulon", "velvet recipe", "Kitchen shelf", "takeid", "BF16", "Q8_0", str(T), "t" * 32]
if PAGE:
    K = T / "kit"
    for d in ("outputs", "heresy/MISC", "user/radio"):
        (K / d).mkdir(parents=True)
    for x in ("weights-registry.tsv", "hf-revisions.txt"):
        shutil.copy(T / "heresy" / x, K / "heresy")
    (K / "heresy" / "MISC" / "private-terms.txt").write_text("Zebulon\n")
    for i in range(5):
        d = K / "outputs" / f"takeid{i}"
        d.mkdir()
        subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-f", "lavfi", "-i", f"sine=f={300 + 60 * i}:d=26", "-ac", "2", "-ar", "48000", str(d / "audio.flac")], check=True)
        (d / "meta.json").write_text(json.dumps({"title": f"Ring 1{i} · Song of light {i} · 4.6B-secret-merge-BF16", "model": ["4.6B-secret-merge-BF16", "RS-FW-9.9x0.9-Q8_0", "RS-FTW-4.6B-v2-BF16", "RS-FTW-4.6B-v2-BF16", "4.6B-secret-merge-BF16"][i], "created": 1790000000}))
        (d / "request.json").write_text(json.dumps({"style": "folk, female vocal, my velvet recipe of strings", "lyrics": f"[verse]\nthe words of light number {i}\n" + ("a line of Zebulon" if i == 1 else "") + "\nand more of them to sing here"}))
    (K / "user" / "collection.json").write_text(json.dumps({"radio": {f"takeid{i}": {"light": "in"} for i in range(5)}, "workspaces": {"Kitchen shelf": [f"takeid{i}" for i in range(5)]}}))
    free = lambda: [(s_ := socket.create_server(("127.0.0.1", 0))).getsockname()[1], s_.close()][0]      # noqa: E731
    port, eport = free(), free()
    (T / "edge").write_text("e" * 40)
    edge = subprocess.Popen([sys.executable, "-I", tw.__file__, "--edge", "--no-proxy", "--port", str(eport), "--token-file", str(T / "edge"), "--store", str(T / "store"), "--public", str(PUB)], stderr=subprocess.DEVNULL)
    os.environ.pop("RUACH_RADIO_DIR", None)
    os.environ["CUDA_VISIBLE_DEVICES"] = ""
    import radio
    S = radio.Station(K, K / "outputs", lambda: K / "user")
    S.start_threads = lambda: None
    S.post_station({"name": "Light", "stream": {"port": port}, "page": {"words": True, "count": "always"}, "sure": True})
    S.post_channel({"op": "make", "c": "light", "fields": {"name": "Light"}})
    for i in range(5):
        rp.prep(K / "outputs" / f"takeid{i}")
    S.back_minute()
    S.turn("light", force=True)
    S.reserve("light")
    check(len(S.stands("light")) == 5 and all(i["model"] in ("YuE2", "YuE2-RS-FTW-4.6B-v2") and i["style"] == ["folk", "female vocal", "strings"] for i in S.plan("light")["items"]), "the line and the stand-ins carry public names and words of the list alone")
    old = S.plan("light")
    for i in old["items"]:                                         # a line written before the names were guarded so
        i["model"] = "YuE2-RS-FW-9.9x0.9" if i["model"] == "YuE2" else i["model"]
    rp.put_json(S.cdir("light") / "plan.json", old)
    S.post_feed({"url": f"http://127.0.0.1:{eport}", "on": True, "token": "e" * 40, "sure": True})
    S.orders()
    rp.put_json(S.root / "run" / "orders.json", {"on": {"light": True}, "boot": radio.rk.boot_id()}, 0o600)
    S.ensure_keeper()

    def over():
        """taken off the air, and its keeper gone before its folder is, or it would lay one anew: here no order will come"""
        subprocess.run([sys.executable, str(HERE / "radio_keeper.py"), "--dir", str(S.root), "--kit", str(K), "--stop", "--now"], timeout=60, stdout=subprocess.DEVNULL)
        try:
            pid = S.beat("keeper")["pid"]
            os.kill(pid, signal.SIGTERM)
            for _ in range(100):
                time.sleep(0.1)
                os.kill(pid, 0)
        except (OSError, KeyError):
            pass
        edge.kill()
    sys.excepthook = lambda *e: (sys.__excepthook__(*e), over())      # nothing of this station outlives the test, whatever happens in it
    end, seen, kinds, models = time.time() + 140, "", set(), set()
    pages, heard = {}, {}
    while time.time() < end and not (len(kinds) >= 6 and len([1 for x in models if x]) >= 2):
        for where, q in (("home", port), ("edge", eport)):
            for addr in ("/", "/light", "/channels.json", "/light/now.json", "/status-json.xsl", "/status.xsl", "/light/listen.m3u", "/light/listen.pls", "/light/app.webmanifest", "/healthz"):
                try:
                    c, hd, b = ask(q, addr, host="127.0.0.1")
                except OSError:
                    continue
                seen += f"\n[{where} {addr}] {hd}\n{b.decode('utf-8', 'replace')}"
                if addr == "/light/now.json" and c == 200:
                    j = json.loads(b)
                    for x in [j["now"]] + j["last"]:
                        if x and x["title"]:
                            kinds.add((where, x["title"]))
                            models.add(x["model"])
                            c, hd, b = ask(q, f"/light/words/{x['id']}", host="127.0.0.1")
                            seen += f"\n[{where} words] {hd}\n{b.decode('utf-8', 'replace')}"
            try:
                if where not in pages:
                    pages[where] = Page(q, "light")
                    c, hd, _ = ask(q, "/light/live.mp3", "HEAD", host="127.0.0.1")
                    seen += f"\n[{where} head] {hd}"
                    heard[where] = tune(q, "light", ["Icy-MetaData: 1"], f"?w={pages[where].word}")
            except (OSError, StopIteration):
                pages.pop(where, None)
        time.sleep(2)
    # its air stumbles for four seconds and goes on: at home and at the edge the song has its own name again
    pid, both = S.beat("light")["pid"], lambda: [json.loads(ask(q, "/light/now.json", host="127.0.0.1")[2]) for q in (port, eport)]      # noqa: E731
    for _ in range(200):
        a0 = both()
        if all(j["now"] and j["now"]["kind"] == "song" and 1 < j["now"]["pos"] < 9 for j in a0) and a0[0]["now"]["id"] == a0[1]["now"]["id"]:
            break
        time.sleep(0.2)
    os.kill(pid, signal.SIGSTOP)
    time.sleep(4.3)
    a1 = both()
    os.kill(pid, signal.SIGCONT)
    time.sleep(3.5)
    a2 = both()
    check(all(x["standin"] for x in a1) and all(y["now"]["id"] == x["now"]["id"] and not y["standin"] and not any(r["id"] == x["now"]["id"] for r in y["last"]) for x, y in zip(a0, a2)),
          f"its air stopped for four seconds: {[x['now']['title'] for x in a1]} stood in, then «{a0[0]['now']['title']}» again, at home and at the edge" + ("" if a2[0]["now"]["id"] == a0[0]["now"]["id"] else f", but {[y['now'] for y in a2]}"))
    # its owner closes the words while a song of his sounds
    ids = {q: [r["id"] for r in j["last"] + [j["now"]] if r["words"]] for q, j in zip((port, eport), both())}
    codes = lambda: {ask(q, f"/light/words/{i}", host="127.0.0.1")[0] for q, x in ids.items() for i in x}      # noqa: E731
    open_ = codes()
    S.post_station({"page": {"words": False}, "sure": True})
    for _ in range(40):
        time.sleep(0.5)
        if codes() == {404} and not any(j["now"]["words"] or any(r["words"] for r in j["last"]) for j in both()):
            break
    check(all(ids.values()) and open_ == {200} and codes() == {404} and not any(j["now"]["words"] or any(r["words"] for r in j["last"]) for j in both()),
          f"the words closed while it plays: {sum(map(len, ids.values()))} songs' words open before, none after, at home and at the edge" + ("" if codes() == {404} else f", but {codes()}"))
    for where, (x, hd, r) in heard.items():
        b = hear(x, 1.0, r)
        seen += f"\n[{where} icy] {hd}\n" + " ".join(m.decode("utf-8", "replace") for m in re.findall(rb"StreamTitle='[^']*'", b))
        x.close()
    seen += "\n[events] " + json.dumps([w.said for w in pages.values()], ensure_ascii=False)
    over()
    check(set(pages) == {"home", "edge"} and {w for w, _ in kinds} == {"home", "edge"} and "StreamTitle='Song of light" in seen, f"a station and its edge, asked at every address while {len(kinds)} songs went by")
    check(models <= {"YuE2", "YuE2-RS-FTW-4.6B-v2", "YuE2-RS-FTW-4.6B"} and len(models) > 1, f"the models told: {sorted(models)}")
    bad = {w: seen[max(0, seen.find(w) - 160):seen.find(w) + 40] for w in SECRET + ["9.9x0.9"] if w in seen}
    check(not bad, "no unpublished model, private name, workspace, take, prompt, path or token at any public address" + (f": {bad}" if bad else ""))
    check(any(f"the words of light number {i}" in seen for i in (0, 2, 3, 4)), "while what may be read is there: the words of a song")
shutil.rmtree(T, ignore_errors=True)
print("radio_page_3565:", "FAILED" if BAD else "all good", flush=True)
os._exit(1 if BAD else 0)
