"""HERESY 3519 · a song's cue points and the joints of the air (radio/DESIGN.md §4), on songs made here whose every sample is known: where a song sounds and how it
ends, no hole and no click where two meet, the next at its full level, the words over an intro, what breaks, what is silent, Next.
    .venv/bin/python lab/test_radio_joints.py"""
import json
import math
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "2")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import soundfile as sf
import onair
import radio_prep as rp

SR, BAD = 48000, 0
T = Path(tempfile.mkdtemp(prefix="radio-joints-"))


sf.write(T / "nothing.flac", np.zeros((60 * SR, 2)), SR)


def check(ok, what):
    global BAD
    BAD += not ok
    print(("  ok   " if ok else "  FAIL ") + what, flush=True)


def tone(sec, f, a=0.2):
    t = np.arange(int(sec * SR)) / SR
    x = sum(np.sin(2 * math.pi * f * k * t + k) / k for k in (1, 2, 3)) * a
    x *= 0.8 + 0.2 * np.sin(2 * math.pi * 2 * t)
    return np.stack([x, x * 0.9], 1)


def song(name, f, body=26.0, head=0.7, end="cold", a=0.2, hole=None):
    """head seconds of nothing, a body, and the ending asked for"""
    x = tone(body, f, a)
    if end == "ring":
        t = np.arange(int(5 * SR)) / SR
        x = np.concatenate([x, tone(5, f, a) * (np.exp(-t * 1.9) * (1 - t / 5))[:, None]])
    if end == "fade":
        n = int(12 * SR)
        x = np.concatenate([x, tone(12, f, a) * (10 ** (-np.linspace(0, 50, n) / 20))[:, None]])
    x[:960] *= np.linspace(0, 1, 960)[:, None]
    if end == "cold":
        x[-240:] *= np.linspace(1, 0, 240)[:, None]
    if hole:
        x[int(hole[0] * SR):int(hole[1] * SR)] = 0
    x = np.concatenate([np.zeros((int(head * SR), 2)), x, np.zeros((int(1.5 * SR), 2))]).astype(np.float32)
    d = T / name
    d.mkdir()
    sf.write(d / "audio.flac", x, SR, subtype="PCM_24")
    (d / "request.json").write_text(json.dumps({"style": "pop, female vocal", "lyrics": "[verse]\nla la la"}), encoding="utf-8")
    return d, x


class Air:
    """what the mixer asks of the air"""

    def __init__(self, items):
        self.items, self.faults, self.back, self.silence_s, self.fails = items, [], [], 10.0, 0
        self.open = {id(i): onair.Deck(i, i["path"], i["air"]) for i in items}

    def next_deck(self, low, fits=None):
        while self.items:
            i = self.items[0]
            d = self.open[id(i)]
            t = time.time()
            while not d.ready() and time.time() - t < 5:
                time.sleep(0.002)
            if d.failed():
                self.faults.append(d.why)
                self.items.pop(0)
                continue
            if fits is not None and not fits(d):
                return None
            self.items.pop(0)
            return d
        return onair.Deck({"id": "back", "kind": "back"}, T / "nothing.flac", {"cue_in": 0, "cue_out": 60, "next_at": 60, "holes": []}) if fits is None else None

    def has_ready(self):
        return False

    def fault(self, what, words="", d=None):
        self.faults.append(what)

    def unplayed(self, d):
        self.back.append(d.item)


def render(items, seconds, hands=None):
    """the mixer without a clock: → (sound, [(frame, item, how the one before ended)], air)"""
    a = Air(items)
    m = onair.Mixer(a)
    m.patient = 0
    out, ev, t = [], [], time.time()
    while m.out < seconds * SR and time.time() - t < 60 and not (ev and ev[-1][1]["deck"].item["kind"] == "back"):
        if m.ahead() < onair.AHEAD_S - 0.2:
            if not m.step():
                time.sleep(0.002)                        # this renders a hundred times faster than time: the disk is waited for
            continue
        at, x, miss, e = m.read(onair.BLOCK)
        out.append(x)
        ev += e
        if hands:
            hands(m)
    return np.concatenate(out), [(f, e["deck"], e["why_before"]) for f, e in ev if e["deck"].item["kind"] != "back"], a


def item(d, kind="song", **k):
    rec = rp.measure(d)
    rec.update(k)
    return {"id": d.name, "kind": kind, "title": d.name, "path": d / "audio.flac", "air": rec}


def holes(x, under=-60.0):
    """runs of near silence, in ms, [(from, long)]"""
    h = SR // 1000
    q = 10 * np.log10((x[:len(x) // h * h] ** 2).mean(1).reshape(-1, h).mean(1) + 1e-12) < under
    out, k = [], 0
    while k < len(q):
        j = k
        while j < len(q) and q[j]:
            j += 1
        if j - k > 5:
            out.append((k, j - k))
        k = max(j, k + 1)
    return out


def click(x, at):
    """what a click leaves near a place, where these songs hold nothing: the peak over 6 kHz, dBFS"""
    from scipy import signal
    y = signal.sosfilt(signal.butter(6, 6000, btype="highpass", fs=SR, output="sos"), x[max(0, at - SR):at + SR // 2, 0])
    k = min(at, SR)
    return 20 * math.log10(np.abs(y[max(0, k - 960):k + 960]).max() + 1e-9)


# ---- the measure
cold, xc = song("cold", 220, end="cold")
ring, xr = song("ring", 330, end="ring")
fade, xf = song("fade", 262, end="fade")
r = {d.name: rp.measure(d) for d in (cold, ring, fade)}
check(all(abs(v["cue_in"] - 0.69) < 0.03 for v in r.values()), "the silence before the music is left out, to a hundredth of a second")
check(r["cold"]["end"] == "cold" and abs(r["cold"]["cue_out"] - 26.72) < 0.05 and abs(r["cold"]["next_at"] - r["cold"]["cue_out"] - 0.4) < 0.01, "a cold end: a breath of 0.4 s after it")
check(r["ring"]["end"] == "ring" and 26.7 + 0.8 < r["ring"]["next_at"] < 26.7 + 2.6 and r["ring"]["cue_out"] > r["ring"]["next_at"] + 0.5, f"a ringing end: the next enters 24 dB down ({r['ring']['next_at'] - 26.7:.2f} s into the tail)")
check(r["fade"]["end"] == "fade" and 26.7 + 2 < r["fade"]["next_at"] < 26.7 + 4.5, f"a written fade: the next enters at −12 dB ({r['fade']['next_at'] - 26.7:.2f} s into it)")
check(all(-16.1 < v["lufs"] + v["gain_db"] <= -15.99 or v["tp"] + v["gain_db"] > -1.02 for v in r.values()), "one gain, towards −16 LUFS, never past −1 dBTP")
hole, _ = song("hole", 247, body=40, hole=(12, 16))
rh = rp.measure(hole)
check(len(rh["holes"]) == 1 and abs(rh["holes"][0][0] - 12.7) < 0.1 and abs(rh["holes"][0][1] - 16.7) < 0.1, "a silence written into the song is in its record")


# ---- silence inside a song (the first evening on the air, 26.12.2026: 37 seconds of nothing in a liked guitar, five at a flute's end)
def pieces(*rows):
    """a song of pieces: (seconds, level against the body in dB; None: nothing at all)"""
    x = np.concatenate([tone(n, 262) * 10 ** (db / 20) if db is not None else np.zeros((int(n * SR), 2)) for n, db in rows])
    d = T / f"p{len(list(T.iterdir()))}"
    d.mkdir()
    sf.write(d / "audio.flac", x.astype(np.float32), SR, subtype="PCM_24")
    (d / "request.json").write_text("{}")
    return d, rp.measure(d)


_, m = pieces((30, 0), (2.5, None), (30, 0), (1, None))
check(m["cuts"] == [] and m["silent"] == 2.5 and not rp.too_silent(m), "a pause of two and a half seconds is the musician's: it stays")
dc, m = pieces((30, 0), (5.6, None), (30, 0), (1, None))
check(len(m["cuts"]) == 1 and not rp.too_silent(m) and abs(rp.on_air(m, m["cue_out"]) - (65.6 - 3.6)) < 0.1, f"5.6 s of nothing inside: cut to two ({m['cuts']})")
x, ev, a = render([{"id": "h", "kind": "song", "title": "h", "path": dc / "audio.flac", "air": m}, item(cold)], 70)
g = [h[1] for h in holes(x[:int(61 * SR)]) if h[1] > 20]
cut = int((rp.on_air(m, m["cuts"][0][0])) * SR)
check(not a.faults and len(g) == 1 and 1900 < g[0] < 2200 and click(x, cut) < -60 and abs(ev[1][0] - int(rp.on_air(m, m["next_at"]) * SR)) <= 1, f"   on the air: one pause of {g} ms, no click, the next song on its sample")
_, m = pieces((30, 0), (37, None), (30, 0), (1, None))
check(rp.too_silent(m) and m["silent"] == 37.0, "37 s: a song that broke off, kept off the air")
_, m = pieces((20, 0), (5, None), (20, 0), (5, None), (20, 0), (5, None), (20, 0), (1, None))
check(rp.too_silent(m) and m["silent"] < 8, "three silences of five seconds: so is one full of holes")
_, m = pieces((60, 0), (3.5, None), (5, -35), (1, None))
check(m["end"] == "cold" and abs(m["cue_out"] - 60) < 0.2 and abs(m["next_at"] - m["cue_out"] - 0.4) < 0.01, f"a rustle after the last silence is no ending: the next song comes at the song's own end ({m['next_at']})")
_, m = pieces((4, -35), (2, None), (60, 0), (1, None))
check(5.5 < m["cue_in"] < 6.1, f"nor is a rustle before the first one a beginning ({m['cue_in']})")
_, m = pieces((60, 0), (2.5, None), (4, -3), (1, None))
check(m["cue_out"] > 66 and m["cuts"] == [], "a last chord after a pause is music and stays")
rng = np.random.default_rng(4)
q = np.concatenate([tone(20, 262), np.stack([rng.standard_normal(20 * SR) * 0.0035] * 2, 1), tone(20, 262)])
(T / "thunder").mkdir()
sf.write(T / "thunder" / "audio.flac", q.astype(np.float32), SR, subtype="PCM_24")
m = rp.measure(T / "thunder")
check(m["holes"] == [] and m["cuts"] == [], "a soft place that is no silence (a distant thunder, a bow at the edge of hearing) is left as it is")

rec = rp.prep(cold)
t = time.time()
check(rp.prep(cold) == json.loads(json.dumps(rec)) and time.time() - t < 0.05 and rp.ready(cold) is not None, "measured once, kept in air.json")
os.utime(cold / "audio.flac", (1, 1))
check(rp.ready(cold) is None, "a sound that changed is measured anew")

# ---- the joints
x, ev, a = render([item(cold), item(ring), item(fade), item(hole), item(cold)], 150)
check(len(ev) == 5 and not a.faults, f"five songs, no fault ({a.faults})")
at = [f for f, _, _ in ev]
recs = [d.air for _, d, _ in ev]
for k in range(1, 5):
    p, n = recs[k - 1], recs[k]
    due = at[k - 1] + int(rp.on_air(p, p["next_at"]) * SR)
    check(abs(at[k] - due) <= 1, f"{p['end']} → next on the very sample its record names")
    c = max(click(x, at[k]), click(x, at[k - 1] + int(rp.on_air(p, p["cue_out"]) * SR)))
    check(c < -60, f"   no click there ({c:.0f} dBFS over 6 kHz)")
    w = x[at[k] + 9600:at[k] + 9600 + SR]
    lv = 20 * math.log10(np.sqrt((w ** 2).mean()) + 1e-9)
    alone = 10 ** (n["gain_db"] / 20) * sf.read(str(ev[k][1].path), dtype="float32")[0][int(n["cue_in"] * SR) + 9600:][:SR]
    ref = 20 * math.log10(np.sqrt((alone ** 2).mean()) + 1e-9)
    check(abs(lv - ref) < 0.6, f"   the next stands at its full level at once ({lv - ref:+.2f} dB)")
hs = [(f / 1000, n) for f, n in holes(x[:at[4] + 20 * SR])]
long_ = [h for h in hs if h[1] > 20]
check(len(long_) == 3 and any(1950 < h[1] < 2200 for h in long_) and any(380 < h[1] < 460 for h in long_), f"the only silences over 20 ms: the song's own four seconds, cut to two, and the breaths after the two cold ends ({long_})")
check(np.abs(x).max() <= 10 ** (-1 / 20) + 0.02, f"no peak over −1 dBFS where they lie one over another ({20 * math.log10(np.abs(x).max()):.2f})")

# ---- words over an intro
v = T / "words"
v.mkdir()
vx = tone(3.0, 700, 0.15).astype(np.float32)
sf.write(v / "audio.flac", vx, SR)
words = {"id": "w", "kind": "voice", "title": "", "path": v / "audio.flac", "air": {"cue_in": 0, "cue_out": 3.0, "next_at": 3.4, "end": "cold", "fade": 0, "gain_db": 0, "holes": []}}
x, ev, a = render([item(cold), dict(words), item(ring, voice_in=9.0), item(cold)], 80)
over = [(f, d) for f, d, _ in ev]
check(len(ev) == 4 and over[2][1].over and over[2][0] - over[1][0] == int((onair.DUCK_S + 0.2) * SR), "words over the next song's intro when it is long enough: the song first, the words into it")
s0 = over[1][0]
mid = x[s0 + int(2.0 * SR):s0 + int(3.0 * SR), 0]
spec = np.abs(np.fft.rfft(mid * np.hanning(len(mid))))
alone = xr[int((0.69 + 2.0) * SR):int((0.69 + 3.0) * SR), 0] * 10 ** (recs[1]["gain_db"] / 20)
sa = np.abs(np.fft.rfft(alone * np.hanning(len(alone))))
k = int(330 * len(mid) / SR)
duck = 20 * math.log10(spec[k - 3:k + 4].max() / sa[k - 3:k + 4].max())
check(-13 < duck < -11, f"the music goes down by a drawn curve under them ({duck:.1f} dB)")
b = x[s0 + int(6 * SR):s0 + int(7 * SR)]
ref = xr[int((0.69 + 6) * SR):int((0.69 + 7) * SR)] * 10 ** (recs[1]["gain_db"] / 20)
check(abs(20 * math.log10(np.sqrt((b ** 2).mean() / (ref ** 2).mean()))) < 0.3, "and comes back whole after them")
x, ev, a = render([item(cold), dict(words), item(ring, voice_in=4.0), item(cold)], 80)
check(len(ev) == 4 and not ev[1][1].over and ev[2][0] - ev[1][0] == int(3.4 * SR), "over a short intro never: the words stand between two songs")

# ---- what breaks
short, _ = song("short", 294)
i = item(short)
sf.write(short / "audio.flac", (tone(12, 294)).astype(np.float32), SR, subtype="PCM_24")
x, ev, a = render([i, item(cold)], 40)
g = [h for h in holes(x[:int(20 * SR)]) if h[1] > 20]
check(a.faults == ["short"] and len(ev) == 2 and ev[1][2] == "short" and not g, f"a file cut short: the next enters on the sample where it broke, no hole ({g})")
gone = item(ring)
gone["path"] = T / "nowhere.flac"
x, ev, a = render([item(cold), gone, item(fade)], 60)
check(a.faults == ["missing"] and [e[1].item["title"] for e in ev] == ["cold", "fade"] and not [h for h in holes(x[:int(50 * SR)]) if h[1] > 460], "a missing file: the one after it, on time")
bad, _ = song("bad", 311)
i = item(bad)
b = bytearray((bad / "audio.flac").read_bytes())
b[len(b) // 3:] = os.urandom(len(b) - len(b) // 3)
(bad / "audio.flac").write_bytes(bytes(b))
x, ev, a = render([i, item(cold)], 60)
g = [h for h in holes(x[:ev[1][0] + 20 * SR]) if h[1] > 20]
check(len(ev) == 2 and a.faults and a.faults[0] in ("damaged", "short", "silence") and not g, f"a file broken in its middle ({a.faults}): the next, no hole ({g})")
quiet, _ = song("quiet", 233, body=40)
i = item(quiet)
y = sf.read(str(quiet / "audio.flac"), dtype="float32")[0]
y[int(10 * SR):] = 0
sf.write(quiet / "audio.flac", y, SR, subtype="PCM_24")
x, ev, a = render([i, item(cold)], 40)
g = max([h[1] for h in holes(x[:int(30 * SR)])] or [0])
check(a.faults == ["silence"] and len(ev) == 2 and g < 2200, f"a song that falls silent though its record says nothing of it: cut while it is still in the ring ({g / 1000:.1f} s heard of ten)")
x, ev, a = render([item(hole), item(cold)], 60)
check(not a.faults, "and a silence the record knows is no fault")

# ---- a disk that hangs
real = onair.sf.SoundFile


class Slow(real):
    hang = 0.0

    def read(self, *a, **k):
        if Slow.hang:
            time.sleep(Slow.hang)
        return super().read(*a, **k)


onair.sf.SoundFile = Slow
longer, _ = song("longer", 277, body=70)
air = Air([item(longer), item(cold)])
m = onair.Mixer(air)
m.patient = 0
m.start()
time.sleep(1.5)
Slow.hang = 30.0
first = m.main.item["title"]
n, miss, seen, t = 0, 0, [], time.time()
while n < 80 * SR:                                                    # ten times faster than time: what is in the deck and the ring runs out
    at, x, k, e = m.read(onair.BLOCK)
    miss += k
    seen += [(z["deck"].item["title"], z["why_before"]) for _, z in e]
    n += onair.BLOCK
    time.sleep(0.012 if m.ahead() > 1 else 0.05)
    if len(seen) > 1 or time.time() - t > 40:
        break
Slow.hang = 0.0
onair.sf.SoundFile = real
check(len(seen) == 2 and seen[1] == ("cold", "stalled") and miss == 0, f"a disk that hangs under a song: what is read plays out, then the song that lay ready ({seen}, {miss} frames missed)")
m.ended = True

# ---- Next
done = {"n": 0}


def press(m):
    if not done["n"] and m.out > 8 * SR:
        done["n"] = m.out
        m.cut("skipped")


x, ev, a = render([item(fade), item(cold), item(ring)], 60, press)
lat = (ev[1][0] - done["n"]) / SR
g = [h for h in holes(x[:int(20 * SR)]) if h[1] > 20]
check(ev[1][2] == "skipped" and lat < 0.2 and not g, f"Next: the next song within {lat * 1000:.0f} ms of the ring's end, the old one goes out under it, no hole")
c = click(x, ev[1][0])
check(c < -60, f"   no click ({c:.0f} dBFS over 6 kHz)")
done["n"] = 0


def late(m):
    if not done["n"] and m.main and m.main.item["title"] == "cold" and m.out < m.main.start - SR:
        done["n"] = 1
        m.cut("skipped")


x, ev, a = render([item(fade), item(cold), item(ring)], 60, late)
check([i["title"] for i in a.back if i["kind"] != "back"] == ["cold"], "a song mixed ahead and never aired goes back to its place in the line")
shutil.rmtree(T)
print("radio_joints:", "FAILED" if BAD else "all good")
sys.exit(1 if BAD else 0)
