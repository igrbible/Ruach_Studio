"""HERESY 3519 · what breaks behind the mixer of the air (radio/DESIGN.md §5.1, §13): the chain that dies in each of its ways, and what the listener gets then, sample by
sample; an encoder killed and one that stops reading; and an air whole with a broken plan, a refused song, an empty plan, no stand-ins.
    .venv/bin/python lab/test_onair_faults.py"""
import json
import math
import os
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

for k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(k, "2")
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np
import soundfile as sf
import onair
import radio_keeper as rk
import radio_prep as rp
from test_radio_kit import FAILED, check

SR, B = 48000, onair.BLOCK
rng = np.random.default_rng(4)
t = np.arange(40 * SR) / SR
MUSIC = np.stack([sum(np.sin(2 * math.pi * f * t + f) for f in (110, 277, 440, 1100)) * 0.08] * 2, 1) * (0.7 + 0.3 * np.sin(2 * math.pi * 0.7 * t))[:, None]
MUSIC = (MUSIC + rng.standard_normal(MUSIC.shape) * 0.01).astype(np.float32)


class Air:
    def __init__(self):
        self.faults = []

    def fault(self, what, words="", d=None):
        self.faults.append((what, words))


class Slot:
    """a chain of one's own: half a decibel up and the sides turned, 64 frames late, until it breaks"""
    latency, p = 64, {}

    def __init__(self, breaks, at):
        self.breaks, self.at, self.n, self.past = breaks, at, 0, np.zeros((64, 2), np.float32)

    def process(self, x):
        y = np.concatenate([self.past, x])
        self.past, y = y[-64:], y[:len(x)] * 1.06
        self.n += len(x)
        if self.n > self.at * SR:
            if self.breaks == "nan":
                y = y.copy()
                y[1000:] = np.nan
            if self.breaks == "silent":
                y = y * 0
            if self.breaks == "loud":
                y = y * 4
            if self.breaks == "dies":
                raise OSError("the card is gone")
            if self.breaks == "hangs":
                time.sleep(3)
        return y


def play(breaks, at=12.0, seconds=26, speed=10.0):
    """the pace of the air, ten times faster: → (what aired, the dry copy, the air's words, the chain)"""
    air = Air()
    c = onair.Chain(air)
    c.build = lambda kind, g: Slot(breaks, at)
    c.start()
    c.live = True
    c.want({"chain": "gateway", "gateway": {"character": "tape"}})
    time.sleep(0.2)
    late, out = int(onair.DELAY_S * SR) // B * B, []
    t0 = time.monotonic()
    for k in range(int(seconds * SR) // B):
        c.write(k * B, MUSIC[k * B:(k + 1) * B])
        if k * B >= late:
            out.append(c.read(k * B - late, B))
        time.sleep(max(0, t0 + (k + 1) * B / SR / speed - time.monotonic()))
    y = np.concatenate(out)
    return y, MUSIC[:len(y)], air.faults, c


for breaks in ("nan", "silent", "loud", "dies", "hangs", ""):
    y, dry, faults, c = play(breaks)
    d = np.abs(y - dry).max(1)
    wet = np.abs(y - dry * 1.06).max(1) < 1e-4
    ok = np.isfinite(y).all()
    # each sample is the chain's, the dry copy's, or a mean of the two at a joint
    between = np.maximum(np.maximum(dry.min(1), 0) * 0, d) <= np.abs(dry).max(1) * 0.0601 + 1e-4
    check(ok and between.all(), f"{breaks or 'nothing breaks'}: every sample that aired is the chain's or the dry copy's ({(~between).sum()} are neither)")
    if breaks:
        check(len(faults) == 1 and faults[0][0] == "chain" and faults[0][1], f"   said once in words: «{faults[0][1] if faults else ''}»")
        check(wet[int(8 * SR):int(11 * SR)].mean() > 0.95 and d[int(16 * SR):].max() < 1e-6, "   the chain before it, the dry copy after it")
        check(not c.state["in"] and c.state["fails"] == 1 and c.retry > time.monotonic() + 200, "   it rests five minutes")
        c.retry = time.monotonic() - 1
        c.joint()
        time.sleep(4 if breaks == "hangs" else 0.2)
        check(c.slot is not None, "   and is tried again at a joint")
        for _ in range(2):
            c.out(c.w, "again")
        c.retry = time.monotonic() - 1
        c.joint()
        time.sleep(0.1)
        check(c.slot is None, "   after three failures it waits for the owner")
    else:
        check(not faults and wet[int(3 * SR):].all(), "   the chain, sample beside sample, from the first second to the last")

# the real gateway switched on, changed and off, on the way
air = Air()
c = onair.Chain(air)
c.start()
c.live = True
late, out, t0 = int(onair.DELAY_S * SR) // B * B, [], time.monotonic()
for k in range(int(30 * SR) // B):
    s = k * B / SR
    for at, want in ((5, {"chain": "gateway", "gateway": {"character": "console"}}), (12, {"chain": "gateway", "gateway": {"character": "tube"}}), (20, {"chain": "off"})):
        if s <= at < s + B / SR:
            c.want(want)
    c.write(k * B, MUSIC[k * B:(k + 1) * B])
    if k * B >= late:
        out.append(c.read(k * B - late, B))
    time.sleep(max(0, t0 + (k + 1) * B / SR / 5 - time.monotonic()))
y = np.concatenate(out)
d = np.abs(y - MUSIC[:len(y)]).max(1)
from scipy import signal as sg
hp = np.abs(sg.sosfilt(sg.butter(6, 9000, btype="highpass", fs=SR, output="sos"), y[:, 0]))
base = np.sort(hp[SR:])[-2000]
check(not air.faults and d[:4 * SR].max() < 1e-6 and d[8 * SR:10 * SR].max() > 1e-3 and d[int(21.5 * SR):].max() < 1e-6, f"the gateway on, another character, off: heard where it should be ({air.faults})")
check(hp[SR:].max() < base * 2.5, f"with no click at any of the three changes ({20 * math.log10(hp[SR:].max() / base):.1f} dB over the noise's own peaks)")

# ---- the encoder
got = []
air = Air()
e = onair.Encoder(air, 128, lambda kbps, first, data: got.append((first, data)))
t0 = time.monotonic()
hurt = {60: "kill", 160: "stop"}
for k in range(330):
    e.put(k * B, MUSIC[k * B:(k + 1) * B])
    if k in hurt:
        if hurt[k] == "kill":
            e.proc.kill()
        else:
            os.kill(e.proc.pid, signal.SIGSTOP)
    if k % 12 == 0:
        e.watch()
    time.sleep(max(0, t0 + (k + 1) * B / SR / 2 - time.monotonic()))
time.sleep(1.5)
e.stop = True
n, whole = 0, True
for first, data in got:
    whole = whole and first == n
    n = first + len(data) // 384
check(whole and e.restarts == 2, f"an encoder killed and one that stopped reading: {n} frames, each number once and in order ({e.restarts} others took over)")
raw = b"".join(d for _, d in got)
pcm = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-f", "mp3", "-i", "pipe:0", "-f", "f32le", "-ac", "2", "pipe:1"], input=raw, capture_output=True).stdout, np.float32).reshape(-1, 2)
off = int(np.argmax(sg.correlate(pcm[SR:2 * SR, 0], MUSIC[SR - 3000:2 * SR + 3000, 0], "valid", "fft") if False else sg.correlate(MUSIC[SR - 3000:2 * SR + 3000, 0], pcm[SR:2 * SR, 0], "valid", "fft"))) - 3000
m = min(len(pcm), len(MUSIC) - off) - 2 * SR
x, r = pcm[SR:SR + m, 0], MUSIC[SR + off:SR + off + m, 0]
err = np.sqrt(np.convolve((x - r) ** 2, np.ones(480) / 480, "same"))
lvl = float(np.sqrt((r ** 2).mean()))
check(err.max() < lvl * 0.35, f"and decoded it is one unbroken sound, in its place all along (the worst hundredth of a second {20 * math.log10(err.max() / lvl):.0f} dB under the music)")

# ---- an air whole
T = Path(tempfile.mkdtemp(prefix="onair-"))
R, OUT = T / "user" / "radio", T / "outputs"
for n, f in (("one", 1.0), ("two", 0.8), ("three", 0.9)):
    d = OUT / n
    d.mkdir(parents=True)
    sf.write(d / "audio.flac", MUSIC[:24 * SR] * f, SR, subtype="PCM_24")
    (d / "request.json").write_text(json.dumps({"style": "x", "lyrics": n * 20, **({"loras": [{"id": "voice-ru-m-nobody"}]} if n == "three" else {})}))
    (d / "meta.json").write_text(json.dumps({"title": n, "model": "RS-FTW-4.6B-Q8_0"}))
    rp.prep(d)
rk.put(R / "station.json", {"name": "S"})
D = R / "channels" / "a"
rk.put(D / "channel.json", {"id": "a", "name": "A"})
(R / "run").mkdir()
(R / "run" / "token").write_text("t" * 32)
it = lambda i, take: {"id": f"i{i}", "kind": "song", "class": "hit", "take": take, "title": take, "seconds": 23}      # noqa: E731
rk.put(D / "plan.json", {"items": [it(1, "one"), it(2, "gone"), it(3, "three"), it(4, "two")]})
p = subprocess.Popen([sys.executable, str(HERE / "onair.py"), "--dir", str(R), "--channel", "a", "--kit", str(T), "--outputs", str(OUT)], stderr=open(T / "log", "wb"))


def st():
    return rk.get(R / "run" / "a.json")


def until(f, sec=30):
    t0 = time.monotonic()
    while time.monotonic() - t0 < sec:
        if f():
            return True
        time.sleep(0.2)
    return False


check(until(lambda: (st().get("now") or {}).get("take") == "one"), "an air alone, with no lab, no keeper, no tower: it plays")
(D / "plan.json").write_text('{"items": [{"id": "x"')
check(until(lambda: (st().get("now") or {}).get("take") == "two", 40), "a plan that breaks under it changes nothing; the song that is gone and the one with a private voice are passed over")
check(until(lambda: (st().get("now") or {}).get("kind") == "back", 40), "at the end of everything, with no stand-ins: a quiet minute, never silence")
rk.put(D / "plan.json", {"items": [it(5, "one")]})
check(until(lambda: (st().get("now") or {}).get("take") == "one", 12), "a song that comes is taken at once")
s = st()
log = [json.loads(x) for f in (D / "air").glob("*.jsonl") for x in f.read_text().splitlines()]
how = {r["id"]: r["how"] for r in log}
check(how.get("i1") == "whole" and how.get("i2") == "missing" and how.get("i3") == "refused: voice" and how.get("i4") == "whole", f"the log says how each ended ({how})")
r = subprocess.run(["bash", "-c", f"cat /proc/{p.pid}/maps | grep -ci 'cuda\\|torch'"], capture_output=True, text=True).stdout.strip()
check(r in ("0", ""), "no CUDA and no torch in it")

# ---- measures broken by a disk or a hand, a title given for the air
(T / "heresy" / "MISC").mkdir(parents=True)
(T / "heresy" / "MISC" / "private-terms.txt").write_text("SecretSinger\n")
(OUT / "two" / "meta.json").write_text(json.dumps({"title": "Song for SecretSinger", "model": "RS-FTW-4.6B-Q8_0"}))
rk.put(R / "station.json", {"name": "S", "titles": {"two": {"air_title": "A song"}}})
good, items = rp.get_json(OUT / "one" / "air.json"), []
for i, broken in enumerate(("[1]", dict(good, cue_in="x"), dict(good, next_at=float("nan")), dict(good, gain_db=300), dict(good, cue_out=-1), dict(good, holes=[[0]], voice_in="x"))):
    d = OUT / f"bad{i}"
    shutil.copytree(OUT / "one", d)
    (d / "air.json").write_text(broken if isinstance(broken, str) else json.dumps(broken))
    items.append(it(20 + i, f"bad{i}"))
rk.put(D / "plan.json", {"items": [dict(it(19, "one"), id=["x"])] + items + [it(30, "two")]})
S_ = {"token": "t" * 32, "op": "skip"}
with socket.create_connection(("127.0.0.1", st()["port"])) as line:
    line.sendall((json.dumps(S_) + "\n").encode())
    line.makefile("rb").readline()
check(until(lambda: (st().get("now") or {}).get("take") == "bad5", 20), "five broken measures are passed over, one with a broken trifle plays")
check(until(lambda: (st().get("now") or {}).get("take") == "two", 40), "a song whose own title holds a private name plays under the title it was given for the air")
import radio
S = radio.Station(T, OUT, lambda: T / "user")
S.root = R
j = S.post_air({"c": "a", "again": True, "now": True})
check(j[0] == 200 and j[1]["again"] == ["a"] and p.wait(20) == 0, "begun anew at the owner's word: it ends by itself, and its keeper starts the next")
check(st()["under"] == 0 and s["under"] == 0 and s["encoder"] == {"128": 0}, "not a block missed")
shutil.rmtree(T, ignore_errors=True)
print("onair_faults:", "FAILED" if FAILED else "all good", flush=True)
os._exit(1 if FAILED else 0)
