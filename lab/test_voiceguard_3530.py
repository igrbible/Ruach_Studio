#!/usr/bin/env python3
"""HERESY 3530: the guard of instrumentals (lab/voiceguard.py). No model, no card, no engine: the stems are made here, the cards are said by the test and
the split is a small program that waits and writes the voice it was given. The measure on known levels at two rates; the floor on the probe's own numbers,
where the workshop has them; the turn: never on the engine's card while it sings, nor without a song's room left there; a split gives its place back to a
song, to a job just given the card and to the guard of the cards, and is begun again; on the processor it stands still while a song is sung; the page's
part: only instrumentals, what was heard is kept, «It is fine» is remembered, a take sung again is heard too, the switch off lets all go.

    .venv/bin/python lab/test_voiceguard_3530.py"""
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

import numpy as np
import soundfile as sf

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import collection  # noqa: E402
import gpu_guard  # noqa: E402
import voiceguard as G  # noqa: E402
import winx  # noqa: E402

BAD = 0


def check(ok, what):
    global BAD
    BAD += not ok
    print(("ok   " if ok else "FAIL ") + what)


def until(f, s=15):
    t0 = time.time()
    while time.time() - t0 < s:
        if f():
            return True
        time.sleep(0.02)
    return False


TMP = tempfile.TemporaryDirectory()
T = Path(TMP.name)
for d in ("tmp", "outputs", "cache", "user", "bin"):
    (T / d).mkdir()


def sound(path, voice_db, secs=40, rate=48000, frm=20, to=32):
    """a band of low tones at -20 dBFS, and its voice, a glide of tones frm…to seconds, voice_db beside the band over ten seconds: (mix, voice)"""
    t = np.arange(int(secs * rate)) / rate
    band = np.sin(2 * np.pi * 110 * t) + np.sin(2 * np.pi * 164.8 * t)
    band *= 0.1 / np.sqrt((band ** 2).mean())
    v = np.sin(2 * np.pi * 440 * t + 3 * np.sin(2 * np.pi * 5 * t)) * ((t >= frm) & (t < to))
    v *= 0.1 * 10 ** (voice_db / 20) * np.sqrt(2)
    path.mkdir(parents=True, exist_ok=True)
    sf.write(path / "audio.wav", np.stack([band + v, band + v], 1), rate, subtype="PCM_24")
    sf.write(path / "voice.flac", np.stack([v, v], 1), rate, subtype="PCM_24")
    return path / "audio.wav", path / "voice.flac"


# ── the measure ──
for db, rate in ((-10, 48000), (-20, 44100), (-40, 48000)):
    a, v = sound(T / f"m{db}", db, rate=rate)
    r = G.measure(a, v)
    e = np.sqrt(0.01 + 0.01 * 10 ** (db / 10) * 12 / 40) / 0.1                     # the mix is a little louder than its band
    check(abs(r["db"] - (db - 20 * np.log10(e))) < 0.15 and 19.9 <= r["at"] <= 22.1 and G.heard(r) == (db > -24), f"a voice at {db} dB beside the band, {rate} Hz: {r}")
hiss = np.random.default_rng(1).standard_normal(48000 * 12)
F = np.fft.rfft(hiss)
F[np.fft.rfftfreq(len(hiss), 1 / 48000) < 9000] = 0
sf.write(T / "high.wav", np.fft.irfft(F) * 0.05, 48000)
check(G.measure(T / "m-10" / "audio.wav", T / "high.wav")["db"] < -50, "what lies above 8 kHz is not weighed, as the probe did not")
sf.write(T / "silent.wav", np.zeros(48000 * 3), 48000)
check(not G.heard(G.measure(T / "silent.wav", T / "silent.wav")), "a silent take holds no voice")
sf.write(T / "short.wav", np.sin(np.arange(48000 * 3) / 20) * 0.1, 48000)
check(abs(G.measure(T / "short.wav", T / "short.wav")["db"]) < 0.2, "a take shorter than ten seconds is weighed whole")

probe = HERE.parent / "heresy" / "MISC" / "claude-arc" / "day-2026-12-25" / "instru-probe"
if os.environ.get("RUACH_INSTRU_PROBE"):
    probe = Path(os.environ["RUACH_INSTRU_PROBE"])
if (probe / "guard.jsonl").is_file():
    V = json.load(open(probe / "verdicts.json", encoding="utf-8"))
    two = lambda s: V[s]["omni"] + V[s]["captioner"] + V[s]["words"] >= 2   # noqa: E731
    R = [r for r in map(json.loads, open(probe / "guard.jsonl", encoding="utf-8")) if not V[r["stem"]]["group"].startswith("control")]
    hit = lambda keep: sum(r["top10_db"] >= G.FLOOR_DB for r in R if two(r["stem"]) == keep)   # noqa: E731
    check((hit(True), hit(False), len(R)) == (71, 10, 192), f"the floor on the probe's 192 instrumentals: {hit(True)} of 72 caught, {hit(False)} of 120 false")

# ── the turn ──
(T / "bin" / "stems_job.py").write_text("""import os, sys, time, shutil, json
from pathlib import Path
a, out = Path(sys.argv[1]), Path(sys.argv[2])
kit = Path(os.environ["FAKE_KIT"])
import soundfile as sf
assert "LAB_SPLIT_OVERLAP" not in os.environ, "the model's own windows"
assert sf.info(str(a)).samplerate == 44100 and sf.info(str(a)).channels == 2, "the model reads 44.1 kHz"
src = Path((kit / "now").read_text())
with open(kit / "began", "a") as f: f.write(os.environ.get("CUDA_VISIBLE_DEVICES", "?") + "\\n")
for _ in range(int(float(os.environ.get("FAKE_S", "0.3")) * 20)):
    time.sleep(0.05)
    with open(kit / "beat", "a") as f: f.write(".")
if src.parent.name == "broken": sys.exit("the model did not load")
out.mkdir(parents=True)
shutil.copyfile(src.parent / "voice.flac", out / "vocals.flac")
print(json.dumps({"stems": []}))
""", encoding="utf-8")
os.environ.update(FAKE_KIT=str(T), LAB_SPLIT_OVERLAP="2")
W = {"busy": False, "loaded": 0, "cards": [], "claims": {}, "engine": 0, "torch": True, "training": False, "models": True, "said": []}
card = lambda i, total, free, ok=True: {"index": i, "total_mb": total, "free_mb": free, "limit_mb": None, "room_mb": free, "share": 1, "foreign": [(1, "x", 9)], "ok": ok, "why": "" if ok else "a service on it"}   # noqa: E731
gpu_guard.snapshot = lambda root=None: [dict(c) for c in W["cards"]]
heavy, CLAIMS = threading.Lock(), threading.Lock()


def ready():
    if not W["models"]:
        raise RuntimeError("the stems' models are not here yet")


G.HERE = T / "bin"
as_heard = G._as_heard
G._as_heard = lambda a, dst: ((T / "now").write_text(str(a)), as_heard(a, dst))[1]      # which take the fake split was given
G.LOOK_S, G.WATCH_S = 0.1, 0.05
jobs = {}
G.setup(kit=T, outputs=T / "outputs", cache=T / "cache", py=sys.executable, jobs=jobs, lock=threading.Lock(), take_dir=lambda n: (T / "outputs" / n) if (T / "outputs" / n / "request.json").is_file()
        else (_ for _ in ()).throw(FileNotFoundError(f"no take {n}")), own_part=collection._own_part, ready=ready, need=lambda: 3900, roles=lambda: [0, 1], claimed=lambda: W["claims"], claims_lock=CLAIMS,
        engine_card=lambda: W["engine"], engine=lambda: {"busy": W["busy"], "loaded_bytes": W["loaded"] << 20}, training_now=lambda: W["training"], heavy=heavy,
        sees_cards=lambda: W["torch"], collection=collection, config_dir=lambda: T / "user", say=W["said"].append)
began = lambda: (T / "began").read_text().split("\n")[:-1] if (T / "began").is_file() else []   # noqa: E731
mix = T / "m-10" / "audio.wav"


def run(secs="0.3", **kw):
    os.environ["FAKE_S"] = secs
    (T / "began").unlink(missing_ok=True)
    out = {}
    t = threading.Thread(target=lambda: out.update(r=G.listen(mix, **kw)))
    t.start()
    return t, out


W["cards"] = [card(0, 24576, 23000), card(1, 24576, 20000)]
check(G.way() == "card", "a card the engine does not sing on: the guard is on by itself")
t, o = run()
t.join(20)
check(o["r"] and G.heard(o["r"]) and o["r"]["by"] == "GPU0" and began() == ["0"] and not jobs, f"heard on the freest card, no job left behind: {o['r']}")
W["busy"] = True
t, o = run()
t.join(20)
check(o["r"]["by"] == "GPU1", "the engine sings on GPU0: the other card")
W["cards"] = [card(0, 24576, 23000)]
t, o = run(wait_s=0.6)
t.join(20)
check(o["r"] is None and not began(), "its only card sings: nothing is begun, and its turn did not come")
W["busy"] = False
check(G.way() == "own", "one card of 24 GB, the engine's: off by itself, and between the songs when turned on")
for loaded in (0, 9400):
    W.update(loaded=loaded, cards=[card(0, 24576, 16000)])
    t, o = run(wait_s=0.6)
    t.join(20)
    check(o["r"] is None and not began(), f"16,000 MB free on the engine's card, {loaded} of models on it: a song's cache and the split do not both fit, so nothing is begun")
W.update(loaded=0, cards=[card(0, 24576, 23000)])
W["engine"] = None
check(G.way() == "own", "the engine's card not known (started by hand: the AppImage): any may be its")
t, o = run("1.2")
until(lambda: G.S["proc"] is not None and began())
W["busy"] = True
check(until(lambda: G.S["proc"] is None, 3), "  and the split leaves it when a song begins all the same")
W.update(busy=False, engine=0)
t.join(20)
W["training"], held = True, G.cards_busy.holders
G.cards_busy.holders = lambda: [{"kind": "training", "who": "r", "gpus": [0], "mb": 9000}]
t, o = run(wait_s=0.6)
t.join(20)
check(o["r"] is None and not began(), "a training on the card, room or not: nothing is begun beside it")
W["cards"] = [card(0, 24576, 23000), card(1, 24576, 23000)]
t, o = run()
t.join(20)
check(o["r"]["by"] == "GPU1", "  the card beside it is taken")
G.cards_busy.holders, W["training"], W["cards"] = held, False, [card(0, 24576, 23000)]
t, o = run("1.2")
until(lambda: len(began()) == 1)
check(until(lambda: "voice:audio" in jobs) and jobs["voice:audio"]["gpu"] == 0, "seen in the lab's jobs while it runs")
W["busy"] = True
check(until(lambda: G.S["proc"] is None, 3) and not jobs, "a song begins on its card: the place is given back at once")
time.sleep(0.4)
check(len(began()) == 1, "and nothing is begun while it is sung")
W["busy"] = False
t.join(20)
check(o["r"] is not None and len(began()) == 2, "then it is heard after all")
t, o = run("1.2")
until(lambda: G.S["proc"] is not None and began())
W["claims"] = {0: 8000}
check(until(lambda: G.S["proc"] is None, 3), "another job was just given the card: the place is given back")
W["claims"] = {}
t.join(20)
t, o = run("1.2")
until(lambda: G.S["proc"] is not None and began())
p = G.S["proc"]
W["cards"] = [card(0, 24576, 19000)]
real, freed = gpu_guard.snapshot, []
gpu_guard.snapshot = lambda root=None: [card(0, 24576, 19000 if p.poll() is None else 23000)]
slow = gpu_guard.snapshot
gpu_guard.snapshot = lambda root=None: (time.sleep(0.4), slow())[1]                # nvidia-smi's own pace: the split's watch looks meanwhile
t0 = time.time()
with CLAIMS:                                           # as the lab picks (_pick): the claims' lock held the whole time
    got, _ = gpu_guard.pick([0], fallback=False, need_mb=21000)
check(got and got["index"] == 0 and p.poll() is not None and time.time() - t0 < 6, f"a job that finds no room: the guard of the cards asks, and the split leaves at once ({time.time() - t0:.1f} s)")
gpu_guard.snapshot = real
W["cards"] = [card(0, 24576, 23000)]
t.join(20)
check(o["r"] is not None, "and is begun again after it")
check(not list((T / "tmp").iterdir()), "nothing of the cut splits is left on the disk")

# ── the processor ──
W.update(cards=[card(0, 12288, 12000)])
check(G.way() == "processor", "one card of 12 GB, the engine's: off by itself")
W.update(cards=[card(0, 16384, 16000)])
check(G.way() == "processor", "one card of 16 GB: the largest song's room and the split's are more than it has")
W.update(engine=100, cards=[card(0, 8192, 7900)])
check(G.way() == "card", "a card of 8 GB the engine is not on")
W.update(engine=0, cards=[card(0, 24576, 9000, ok=False)])
check(G.way() == "processor", "a card a stranger's service holds is no card")
W.update(engine=0, cards=[card(0, 24576, 23000), card(1, 24576, 23000)])
G.way()
read = gpu_guard.snapshot
gpu_guard.snapshot = lambda root=None: (_ for _ in ()).throw(subprocess.TimeoutExpired("nvidia-smi", 20))
check(G.way() == "card" and G._place() is None, "nvidia-smi hangs: the switch rests as it did, and nothing is begun, on the processor neither")
gpu_guard.snapshot = lambda root=None: (_ for _ in ()).throw(RuntimeError(winx.NO_CARDS))
check(G.way() == "processor" and G._place() == "cpu", "nvidia-smi names no card: the processor")
gpu_guard.snapshot = read
W.update(torch=False, cards=[])
check(G.way() == "processor", "no NVIDIA card")
W["models"] = False
check(G.way() == "", "the stems' models not here: neither")
W["models"] = True
W["busy"] = True
t, o = run("1.0")
time.sleep(0.4)
check(not began(), "on the processor nothing is begun while a song is sung")
W["busy"] = False
until(lambda: began())
until(lambda: (T / "beat").stat().st_size > 5)
if not winx.NT:
    W["busy"] = True
    time.sleep(0.4)
    n = (T / "beat").stat().st_size
    time.sleep(0.4)
    check((T / "beat").stat().st_size == n and G.S["proc"] is not None, "a song begins: the processor's split stands still")
    W["busy"] = False
t.join(20)
check(o["r"] and o["r"]["by"] == "processor" and began() == [""] and len(began()) == 1, "and goes on after it, the same one")

# ── the library's takes ──
W.update(torch=True, cards=[card(0, 24576, 23000)], engine=0)
os.environ["FAKE_S"] = "0.2"


def take(name, db, **req):
    d = T / "outputs" / name
    sound(d, db)
    (d / "meta.json").write_text(json.dumps({"title": name}), encoding="utf-8")
    (d / "request.json").write_text(json.dumps({"style": "Instrumental, techno", "lyrics": "[Intro]\n", **req}), encoding="utf-8")
    os.utime(d / "audio.wav", (time.time() - 60, time.time() - 60))
    return d


take("a-voice", -10)
take("a-clean", -45)
take("a-song", -5, style="folk", lyrics="[Verse]\nSnow is falling", instrumental=False)
take("broken", -10)
(T / "began").unlink(missing_ok=True)
check(G.ask("a-voice") == {"name": "a-voice", "done": False, "waiting": False}, "asked without run: nothing is begun")
for n in ("a-voice", "a-clean", "broken"):
    G.ask(n, True)
check("a-clean" in G.marks()["pending"], "the waiting ones are named to the page")
check(until(lambda: not G.QUEUE), "the queue ends")
check(G.ask("a-voice")["heard"] is True and G.ask("a-clean")["heard"] is False, "heard, and clean")
check(G.ask("a-voice", True)["done"] is True and len(began()) == 3, "asked again: what was heard is kept, nothing is split anew")
check("did not load" in G.ask("broken").get("failed", ""), "a split that failed is said, and the queue went on")
try:
    G.ask("a-song", True)
    check(False, "a sung song is refused")
except ValueError as e:
    check("instrumental" in str(e), f"a sung song is refused: {e}")
check(set(G.marks()["marks"]) == {"a-voice"}, "the marks name the one with a voice")
collection.collection_post(T / "user", T / "outputs", {"op": "voice-fine", "names": ["a-voice"]})
check(not G.marks()["marks"] and G.ask("a-voice")["fine"] is True, "«It is fine» is remembered")
collection.collection_post(T / "user", T / "outputs", {"op": "voice-fine", "names": ["a-voice"], "on": False})
check("a-voice" in G.marks()["marks"], "and can be taken back")
check("a-voice" in collection.named_takes(dict(collection.load(T / "user"), voice_fine=["a-voice"])), "a take gone for good leaves the list with its other marks")
take("a-again", -9)
G.follow("a-clean", ["a-again"])
check(not G.QUEUE, "a clean take sung again: nothing asked")
G.follow("a-voice", ["a-again"])
check(until(lambda: not G.QUEUE) and G.ask("a-again")["heard"] is True, "a take with a voice sung again: the new one is heard too")
os.utime(T / "outputs" / "a-again" / "audio.wav", (time.time() + 5, time.time() + 5))
check(G.ask("a-again")["done"] is False, "its sound changed: what was heard no longer stands")
W["busy"] = True
G.ask("a-again", True)
check(G.drop() == 1 and until(lambda: not G.WORK["on"]) and not G.marks()["pending"], "the switch turned off lets the waiting go")
W["busy"] = False
(T / "outputs" / "a-voice" / "audio.wav").touch()
G._keep("a-voice", {"db": -9.0, "at": 1.0, "all_db": -12.0})
G.follow("a-voice", ["a-again"])
check(not G.QUEUE, "the switch off: a take with a voice sung again is not heard either")
W["busy"] = True
G.ask("a-again", True)
G.drop()
(T / "cache" / "voiceguard-off").unlink()
G.follow("a-voice", ["a-again"])
check(list(G.QUEUE) == ["a-again"], "  and is, once the page asks again")
G.drop()
until(lambda: not G.WORK["on"])
W["busy"] = False

# ── the engine's silence, and what a lab that ended left ──
import urllib.error  # noqa: E402
real_engine = G.H["engine"]
says = lambda e: G.H.update(engine=lambda: (_ for _ in ()).throw(e))   # noqa: E731
says(urllib.error.URLError(ConnectionRefusedError(111, "refused")))
check(G._engine() is False, "no engine there: it sings nothing")
says(TimeoutError("timed out"))
check(G._engine() is True, "an engine that does not answer in time: it may be singing")
G.H["engine"] = real_engine
if not winx.NT:
    gone = subprocess.run([sys.executable, "-c", "import os; print(os.getpid())"], capture_output=True, text=True).stdout.strip()
    left, mine = T / "tmp" / f"voiceguard-{gone}-x", T / "tmp" / f"voiceguard-{os.getppid()}-y"
    left.mkdir()
    mine.mkdir()
    p = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)", str(left / "take.wav")], start_new_session=True)
    (left / "pid").write_text(str(p.pid))
    G._stand(p, True)
    G._sweep()
    check(p.wait(5) != 0 and not left.exists() and mine.exists(), "a split that stands still, its lab gone: ended and swept by the next lab; a living lab's stays")
    mine.rmdir()
print("\n" + ("every check passed" if not BAD else f"{BAD} failed"))
sys.exit(1 if BAD else 0)
