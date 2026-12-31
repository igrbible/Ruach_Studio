"""HERESY 3586 · a song's shape and its style line on the way to the listeners' page: drawn over what the page counts, a short string and nothing else at both ends, absent where
nobody knows it; the style as it was written, without adapters, files, models and workspaces, and not at all with a private name in it; the owner's switch; a tower, an edge over the
real feed, stand-ins, an older air.   .venv/bin/python lab/test_radio_wave_3586.py"""
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import radio_prep as rp
import radio_tower as tw
from test_radio_kit import FAILED, SHAPE, Air, ask, check, mp3

# ---- the shape
flat = rp.shape([100] * 480, 100.0, 100.0)
check(flat == "z" * 200 and tw.SHAPE.fullmatch(flat), "a loud song: two hundred letters z")
half = rp.shape([0] * 240 + [100] * 240, 100.0, 100.0)
check(half[:99] == "0" * 99 and half[101:] == "z" * 99, "quiet, then loud: the change stands in the middle")
check(rp.shape([0] * 240 + [100] * 240, 100.0, 50.0) in ("", "0" * 200) and set(rp.shape([50] * 240 + [100] * 240, 100.0, 50.0)[:198]) == {"i"}, "over the seconds the page counts, not over the tail under the next song")
longer = rp.shape([100] * 480, 100.0, 125.0)
check(longer[:159] == "z" * 159 and longer[162:] == "0" * 38, "a file longer than its song ends in silence")
check(not any(rp.shape(*x) for x in (([], 10, 10), ([1] * 50, 10, 10), ([0] * 480, 10, 10), ([50] * 480, 0, 10), ([50] * 480, 10, 0), (["x"] * 480, 10, 10), (None, 10, 10), ([50] * 480, 10, float("nan")))), "nothing to draw, or nonsense: no shape")

# ---- the tower's own look at both
for bad in (None, 7, [], {}, "", "z" * 159, "z" * 241, "Z" * 200, "z" * 199 + "\n", "z" * 200 + "\n", "<b>" * 60, "é" * 200, ["z"] * 200):
    check(tw.clean_now({"wave": bad})["wave"] == "", f"no shape: {str(bad)[:12]!r}")
check(tw.clean_now({"wave": SHAPE})["wave"] == SHAPE, "a shape goes through as it is")
for bad in (None, 7, [], {"a": 1}):
    check(tw.clean_now({"style_line": bad})["style_line"] == "", f"no style: {bad!r}")
long_ = tw.clean_now({"style_line": "folk, " * 5000})["style_line"]
check(len(long_) <= 1200 and tw.clean_now({"style_line": "a\u202eb\x07c\n\n  d  "})["style_line"] == "ab c\nd", "the style: at most 1200 letters, no mark that turns the direction, no control")
worst = tw.pack_json(b"N", {"words": "語" * 8000, "style_line": "語" * 1200, "wave": SHAPE, "title": "語" * 200, "style": ["語" * 40] * 4})
check(len(worst) < tw.CAPS[b"N"], f"the longest words with the longest style fit into one message ({len(worst)})")

# ---- the style line as strangers may read it
PRIV = re.compile(r"(?:\bzebulon)|(?:sv[_ ]secret)", re.I)
S = lambda s, *n: rp.style_line(s, PRIV, *n)                                                     # noqa: E731
prose = "Ukrainian. Dark march, no drums.\nLow end: timpani, tulumbas; 1/2 time, AC/DC-like riff, R&B/soul, 74.5 BPM."
check(S(prose) == prose, f"as it was written ({S(prose)!r})")
for q, want in (("Russian, male vocal, <lora:my-voice:0.8>, dark", "Russian, male vocal, dark"), ("folk, LoRA bandura v2 at 0.4, warm", "folk, warm"), ("folk, sv_billie", "folk"), ("folk, YuE2-RS-FTW-4.6B-BF16, warm", "folk, warm"),
                ("folk, /" + "home/someone/x.wav, warm", "folk, warm"), ("folk, C:\\Users\\me\\x, warm", "folk, warm"), ("folk, ref take.flac, warm", "folk, warm"), ("folk, https://example.org/a, warm", "folk, warm"), ("folk, ~/songs/mine, warm", "folk, warm"),
                ("imported: my file.wav", ""), ("", ""), (None, ""), ("folk, Zebulon's way", ""), ("folk, Zébulon", ""), ("folk, sv-secret", "folk, sv-secret"), ("folk, sv_secret", ""), ("explorative, adaptive synth", "explorative, adaptive synth")):
    check(S(q) == want, f"{str(q)[:44]!r} → {want!r}" + ("" if S(q) == want else f", but {S(q)!r}"))
who = rp.named(["voices/warm-baritone-117.safetensors", "Jazz", "💎 Night Kitchen", "ab"])
check(S("jazz, Warm Baritone 117, in the night kitchen manner, night, piano", who) == "jazz, night, piano", f"the names of his adapters and workspaces go, a word of music alone is no name ({S('jazz, Warm Baritone 117, in the night kitchen manner, night, piano', who)!r})")
check(S("K-pop, world fusion, strings", rp.named(["K-pop", "World fusion", "Winds"])) == "K-pop, world fusion, strings", "a workspace called by a kind of music takes nothing out")
cut = S("a long word, " * 300)
check(len(cut) <= 1200 and cut.endswith("word…"), f"cut at a whole word ({cut[-14:]!r})")
check(rp.style_line("folk, zebulon", None) == "folk, zebulon", "without a private list there is none to ask")

# ---- a tower at home, and an edge behind the feed
T = Path(tempfile.mkdtemp(prefix="radio-wave-"))
HOME, EDGE = "h" * 30, "e" * 40
(T / "home").write_text(HOME)
(T / "edge").write_text(EDGE)
(T / "public").mkdir()
(T / "public" / "index.html").write_text("<!doctype html><title>x</title>")
procs = []


def begin(name, *args):
    b = T / f"{name}.json"
    procs.append(subprocess.Popen([sys.executable, *map(str, args), "--beat", str(b)], stderr=subprocess.DEVNULL, env=dict(os.environ, CUDA_VISIBLE_DEVICES="")))
    for _ in range(400):
        try:
            j = json.loads(b.read_text().strip("\0 "))
            if j["pid"] == procs[-1].pid and (j.get("port") or j.get("intake")):
                return j
        except (OSError, ValueError, KeyError):
            pass
        time.sleep(0.05)
    raise SystemExit(f"{name} did not begin")


class To:
    def __init__(self, intake):
        self.intake = intake


def now(port, c="rock"):
    code, _, b = ask(port, f"/{c}/now.json", timeout=1, host="127.0.0.1")
    return json.loads(b) if code == 200 else {"now": None, "last": []}


def until(what, seconds=15):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if what():
            return True
        time.sleep(0.2)
    return False


try:
    home = begin("tower", HERE / "radio_tower.py", "--port", 0, "--token-file", T / "home", "--public", T / "public")
    edge = begin("edge-tower", HERE / "radio_tower.py", "--edge", "--no-proxy", "--port", 0, "--token-file", T / "edge", "--store", T / "store", "--public", T / "public")
    feed = begin("feed", HERE / "radio_feed.py", "--url", f"http://127.0.0.1:{edge['port']}", "--edge-token-file", T / "edge", "--token-file", T / "home")
    tone = mp3(8, 440)
    airs = {n: Air(To(j["intake"]), "rock", tone, HOME) for n, j in (("home", home), ("edge", feed))}
    ports = {"home": home["port"], "edge": edge["port"]}
    for n, a in airs.items():
        p = ports[n]
        a.give(tw.pack_json(b"P", {"name": "A", "words": True, "style": True}))
        i = a.now("First", wave=SHAPE, style_line="folk, warm\nslow", words="la", frame=a.n)
        check(until(lambda: (now(p)["now"] or {}).get("id") == i) and now(p)["now"]["wave"] == SHAPE, f"{n}: the shape stands beside the song")
        j = now(p)
        check(j["now"]["styled"] is True and "warm" not in json.dumps(j), f"{n}: that there is a style is said, the style is asked for")
        code, _, b = ask(p, f"/rock/style/{i}", timeout=1, host="127.0.0.1")
        check(code == 200 and json.loads(b) == {"id": i, "style": "folk, warm\nslow"}, f"{n}: and is given at its own address")
        k = a.now("Second", wave="../etc/passwd" * 16, style_line=["x"], frame=a.n)
        until(lambda: (now(p)["now"] or {}).get("id") == k)
        j = now(p)
        check(j["now"]["wave"] == "" and j["now"]["styled"] is False and j["last"][0]["styled"] is True and "wave" not in j["last"][0] and "style_line" not in json.dumps(j), f"{n}: nonsense is none; the songs before carry no shape and only say they have a style")
        check(ask(p, f"/rock/style/{k}", timeout=1, host="127.0.0.1")[0] == 404 and ask(p, f"/rock/style/{i}", timeout=1, host="127.0.0.1")[0] == 200, f"{n}: no style, no address; the song before keeps its own")
        m = a.now("Bare", style_line="solo psaltery", words="", frame=a.n)
        until(lambda: (now(p)["now"] or {}).get("id") == m)
        check(now(p)["now"]["styled"] is True and now(p)["now"]["words"] == "" and now(p)["now"]["wave"] == "", f"{n}: an instrumental has its style; an older air without the shape goes on as before")
        a.give(tw.pack_json(b"P", {"name": "A", "words": True, "style": False}))
        check(until(lambda: now(p)["now"]["styled"] is False) and not any(r["styled"] for r in now(p)["last"]) and all(ask(p, f"/rock/style/{x}", timeout=1, host="127.0.0.1")[0] == 404 for x in (i, m)), f"{n}: the owner closes the styles: gone everywhere")
        check(any(r["words"] for r in now(p)["last"]), f"{n}: and the words stay")
        a.give(tw.pack_json(b"P", {"name": "A"}))
        q = a.now("Shut", style_line="folk", words="la", wave=SHAPE, frame=a.n)
        until(lambda: (now(p)["now"] or {}).get("id") == q)
        check(now(p)["now"]["styled"] is False and now(p)["now"]["wave"] == SHAPE, f"{n}: an air that sends a style while it is closed is not believed; the shape needs no switch")
        st = json.loads(ask(p, "/channels.json", timeout=1, host="127.0.0.1")[2])["station"]
        check("style" not in st and "words" not in st, f"{n}: the switch itself is nobody's business")
    # the stand-ins bring theirs with the list
    a, p, sid = airs["home"], ports["home"], tw.hashlib.sha256(tone).hexdigest()[:16]
    a.give(tw.pack_json(b"L", [{"id": sid, "title": "Stand", "size": len(tone), "seconds": 8, "wave": SHAPE}]))
    for at in range(0, len(tone), 65536):
        a.give(tw.pack(b"R", sid.encode() + at.to_bytes(8, "big") + tone[at:at + 65536]))
    time.sleep(0.5)
    a.live = False
    check(until(lambda: (now(p)["now"] or {}).get("kind") == "standin") and now(p)["now"]["wave"] == SHAPE and now(p)["now"]["styled"] is False, "a stand-in has its shape, and no style")
finally:
    for p in procs:
        p.send_signal(signal.SIGTERM)
    for p in procs:
        try:
            p.wait(5)
        except subprocess.TimeoutExpired:
            p.kill()
    shutil.rmtree(T, ignore_errors=True)
print("radio_wave_3586: " + ("all good" if not FAILED else f"{len(FAILED)} FAILED"))
raise SystemExit(bool(FAILED))
