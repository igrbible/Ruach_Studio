"""HERESY 3518: the analog gateway's pass, its guard, «Find the loop» and the passport on a loop in numbers (lab/analog_sim.py): no sound card is
opened, nothing is heard. Holds the tests of 17.11.2026 (a dead loop makes no take), 1567 (swapped captures), 1575 (polarity), 1574 (channel gains),
2002 (balance) and 2628 (the send by loudness), made for one studio's gateway, and a case for each weakness found when it was opened to all.
    cd lab && python3 test_analog_gate.py"""
import json
import os
import sys
import tempfile
from pathlib import Path

TMP = tempfile.TemporaryDirectory(prefix="analog-")
os.environ["RUACH_USER_DIR"] = TMP.name                   # never the Studio's own loop and gateway
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
from scipy.signal import butter, sosfilt  # noqa: E402

import analog_gate as ag  # noqa: E402

bad, RATE = [], 48000


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:500] + ")"))
    if not ok:
        bad.append(what)


def sim(**s):
    os.environ["RUACH_ANALOG_SIM"] = json.dumps(s)


def song(seconds=24, sr=RATE, seed=3518):
    """A stereo song of sorts: a pulse, a moving voice in the middle, two sides that differ."""
    rng, n = np.random.default_rng(seed), int(seconds * sr)
    t = np.arange(n) / sr
    env = 0.35 + 0.65 * (np.sin(2 * np.pi * 2 * t) > 0.2)
    nz = sosfilt(butter(1, [60, 6000], "bandpass", fs=sr, output="sos"), rng.standard_normal((n, 2)), axis=0)
    mid = 0.25 * np.sin(2 * np.pi * np.cumsum(220 + 110 * (np.floor(t) % 4) + 6 * np.sin(2 * np.pi * 5 * t)) / sr) * env
    x = np.stack([mid, mid], 1) + 0.35 * nz / np.abs(nz).max() * env[:, None]
    return 0.9 * x / np.abs(x).max()


P = {"out": "sim:gear", "in": "sim:gear", "rate": RATE}
X = song()
codes = lambda m: [c for c, _f in m["flaws"]]   # noqa: E731
null = lambda y, x: ag.db(ag.rms(y - x * np.sum(y * x) / np.sum(x * x))) - ag.db(ag.rms(y))   # noqa: E731

print("one pass: found, aligned, put right")
sim(lag_ms=812.4, gain_db=[8, 8])
y, m = ag.through(X, RATE, P, -12)
check("a whole loop: no flaw, +8 dB, the return the take itself to the sample (nulls below −60 dB)", not m["flaws"] and m["gain_db"] == [8.0, 8.0] and null(y, X) < -60 and
      len(y) == len(X), (m, null(y, X)))
check("  found by its chirp, the noise before the take read", m["found_by"] == "chirp" and all(abs(v + 97) < 1 for v in m["noise_dbfs"]), m)
sim(lag_ms=1612.4, gain_db=[3, 3], invert=[1, 2])
y, m = ag.through(X, RATE, P, -12)
check("both sides upside down and late: turned back, said", not m["flaws"] and m["polarity_turned"] == [1, 2] and null(y, X) < -60, m)
sim(gain_db=[2, 2], invert=[2])
y, m = ag.through(X, RATE, P, -12)
check("one side upside down (its sum with the other cancels: the old search lost it): turned, whole", not m["flaws"] and m["polarity_turned"] == [2] and null(y, X) < -60, m)
sim(gain_db=[2, 2], swap=True)
y, m = ag.through(X, RATE, P, -12)
check("the cables crossed: put back, said", not m["flaws"] and m["channels"] == "swapped, put back" and null(y, X) < -60 and any("crossed" in s for s in ag.notes(m)), m)
mono = np.repeat(X[:, :1], 2, axis=1)
y, m = ag.through(mono, RATE, P, -12)
check("  on a mono song too, where the music itself cannot tell", m["channels"] == "swapped, put back", m)
sim(part=0.43, gain_db=[6, 6])                              # 26.12.2026, the first real loop: 1509.53 ms, 72457 samples and 0.43 of one
y, m = ag.through(X, RATE, P, -12)
check("a loop late by a part of a sample too: read between the samples (it nulled at -18 dB before)", not m["flaws"] and abs(m["lag"] % 1 - 0.43) < 0.05 and null(y, X) < -45, (m["lag"], null(y, X)))
sim(part=0.5, gain_db=[14, 0])
y, m = ag.through(X, RATE, P, -12)
check("  and what the converter clipped is counted as it came, before that", m["clipped_samples"][0] > 30 and m["clipped_samples"][1] == 0 and m["peak_dbfs"][0] <= 0 and codes(m) == ["clipped"], m)
short = X[:RATE * 2]
sim(swap=True)
y, m = ag.through(short, RATE, P, -12)
check("a clip of two seconds, crossed: both pairs of chirps in reach, the first taken", not m["flaws"] and null(y, short) < -60, m)
late = np.vstack([np.zeros((35 * RATE, 2)), X[:8 * RATE]])
sim(invert=[2])
y, m = ag.through(late, RATE, P, -12)
check("a song that begins with 35 s of silence is no dead loop", not m["flaws"] and null(y, late) < -55, m)
x44 = song(10, 44100)
sim()
y, m = ag.through(x44, 44100, P, -12)
check("a file of 44.1 kHz through a gateway of 48: back at its own rate and length", len(y) == len(x44) and null(y, x44) < -50, null(y, x44))
sim(comp={"thr_db": -32, "ratio": 4, "release_s": 0.6}, h2=0.15, h3=0.1, noise_db=-80)
y, m = ag.through(X, RATE, P, -12)
check("a compressor pressing by 6 to 12 dB with its harmonics is no flaw", not m["flaws"] and m["likeness"] > 0.9 and -14 < m["gain_db"][0] < -4, m)

print("two clocks")
for ppm in (20, -61.4):
    sim(ppm=ppm, lag_ms=700)
    y, m = ag.through(X, RATE, P, -12)
    check(f"{ppm:+g} ppm: measured ({m['drift_ppm']:+.1f}), taken out, the end as true as the start", abs(m["drift_ppm"] + ppm) < 1 and not m["flaws"] and
          null(y[-4 * RATE:], X[-4 * RATE:]) < -40, (m, null(y[-4 * RATE:], X[-4 * RATE:])))

print("the guard")
for name, s, want in (("nothing plugged in", {"dead": [1, 2]}, "silent"), ("channel 2's cable out", {"dead": [2], "gain_db": [8, 8]}, "lost_channel"),
                      ("an input of zeros (no permission)", {"zeros": True}, "zeros"), ("another input's hiss and hum", {"dead": [1, 2], "noise_db": -30, "hum_db": -33}, "unlike"),
                      ("20 ms lost at 0:15", {"drop_at_s": 17, "drop_ms": 20}, "dropout"), ("3 ms lost near the end", {"drop_at_s": 24, "drop_ms": 3}, "dropout"),
                      ("the player says it lost samples", {"xruns": [{"way": "out", "ms": 21.3}]}, "lost_some"),
                      ("the last 6 s not recorded", {"cut_s": 6}, "cut"), ("channel 1 dies at 0:12", {"dead": [1], "dead_from_s": 14}, "fell"),
                      ("the input clips", {"gain_db": [16, 16]}, "clipped"), ("a hum of 60 Hz", {"hum_db": -48, "hum_hz": 60}, "hum"),
                      ("an effect that gives back only itself, taken for an insert", {"wet": True}, "unlike")):
    sim(**s)
    y, m = ag.through(X, RATE, P, -12)
    check(f"{name}: {ag.why(m)[:150]}", want in codes(m) and (codes(m)[0] == want), m["flaws"])
    try:
        ag.settle(m, {})
        check("  refused", False)
    except ag.GateError as e:
        check("  refused with words, the source stays", "Nothing was written" in str(e) and len(str(e)) < 300, str(e))
    if want in ("dropout", "lost_some", "clipped"):
        check("  «mark» keeps it as flawed, «dry» lets the source on", ag.settle(m, {"flaw": "mark"}) == "mark" and ag.settle(m, {"flaw": "dry"}) == "dry")
    if want in ("silent", "lost_channel"):
        try:
            ag.settle(m, {"flaw": "mark"})
            check("  a return without the take is refused even with «mark»", False)
        except ag.GateError:
            check("  a return without the take is refused even with «mark»", True)
print("what passed for whole until it was attacked")
for name, s, want in (("channel 2 dead under a loud floor", {"dead": [2], "noise_db": -58}, "lost_channel"), ("its cable out, the other side's crosstalk in its place", {"loose": [2, -25]}, "lost_channel"),
                      ("channel 1 dies at 0:12 under a floor of −65", {"dead": [1], "dead_from_s": 14, "noise_db": -65}, "fell"),
                      ("both die, the same", {"dead": [1, 2], "dead_from_s": 14, "noise_db": -65}, "fell"), ("ten samples lost, no clocks' drift", {"drop_at_s": 14, "drop_ms": 10 / 48}, "dropout")):
    sim(**s)
    y, m = ag.through(X, RATE, P, -12)
    check(f"{name}: {ag.why(m)[:120]}", codes(m)[:1] == [want], (m["flaws"], m["gain_db"], m["drift_ppm"]))
hp = lambda v: sosfilt(butter(3, 500, "highpass", fs=RATE, output="sos"), v, axis=0)   # noqa: E731
real = ag.io.play_record
bass = X.copy()
bass[8 * RATE:12 * RATE] = 0.6 * np.sin(2 * np.pi * 45 * np.arange(4 * RATE) / RATE)[:, None]
sim(noise_db=-90)
ag.io.play_record = lambda sent, rate, *a, **k: (lambda b, i: (hp(b), i))(*real(sent, rate, *a, **k))
_y, m = ag.through(bass, RATE, P, -12)
ag.io.play_record = real
check("a highpass where the song is a bass alone for four seconds is no dead channel", not m["flaws"], m["flaws"])
turn = lambda v: ag.io.np.stack([allpass(v[:, k]) for k in range(v.shape[1])], 1)   # noqa: E731


def allpass(v):
    from scipy.signal import lfilter
    for f in (300, 900, 2500):
        c = (np.tan(np.pi * f / RATE) - 1) / (np.tan(np.pi * f / RATE) + 1)
        v = lfilter([c, 1], [1, c], v)
    return v


ag.io.play_record = lambda sent, rate, *a, **k: (lambda b, i: (turn(b), i))(*real(sent, rate, *a, **k))
_y, m = ag.through(X, RATE, P, -12)
ag.io.play_record = real
check("gear that turns the phase alone (a phase rotator) is not «another input»", not m["flaws"], (m["flaws"], m["likeness"]))
for s, want in (({}, []), ({"swap": True}, []), ({"dead": [2], "noise_db": -70}, ["lost_channel"])):
    sim(wet=True, **s)
    _y, m = ag.through(X, RATE, dict(P, kind="send", tail_s=2), -12)
    check(f"an effect send, {s or 'whole'}: its sides told apart by where its sound comes", codes(m) == want and (m["channels"] != "as sent") == bool(s.get("swap")) and m["drift_ppm"] == 0, m)
    if not want:
        check("  its return begins where the effect does (12 ms after the loop's own lag), not on the silence before it", abs(m["found_at_s"] - 0.824) < 0.003, m["found_at_s"])
    r = ag.find(dict(P, kind="send", tail_s=2), -24)
    check("  and Find the loop says the same", [c for c, _f in r["codes"]] == (["one_missing"] if want else ["crossed"] if s.get("swap") else []), r["codes"])

print("what never goes out")
went = []
ag.io.play_record = lambda sent, rate, *a, **k: (went.append(ag.db(float(np.max(np.abs(sent))))), real(sent, rate, *a, **k))[1]
sim(gain_db=[-8, -8])
for top in (-6, -20):
    s, _how = ag.auto_send([ag.db(np.max(np.abs(X * 4)))] * 2, [-8, -8], -12, ag.ceiling({"top": top}, [ag.db(np.max(np.abs(X * 4)))]))
    ag.through(X * 4, RATE, P, s)
    check(f"a float file 11 dB over full scale, never louder than {top}: {went[-1]:.1f} dBFS at the converter", went[-1] < top + 0.1, went)
ag.through(X * 4, RATE, P, 0)
check("  and whoever asks for more gets full scale, not a square wave", went[-1] < 0.01, went[-1])
n = len(went)
for name, x_ in (("a NaN", np.where(np.arange(len(X))[:, None] == 9, np.nan, X)), ("an infinite sample", np.where(np.arange(len(X))[:, None] == 9, np.inf, X)), ("nothing at all", X[:0])):
    try:
        ag.through(x_, RATE, P, -12)
        check(f"{name} in the source", False)
    except ag.GateError as e:
        check(f"{name} in the source: refused before a note", e.code == "not_sound" and len(went) == n, str(e))
ag.io.play_record = real
mem = ag.winx.meminfo_mb
ag.winx.meminfo_mb = lambda: (8000, 16000, 0, 0, 0)
try:
    ag.room_for(7200, 48000, 2)
    check("two hours on a machine with 8 GB free", False)
except ag.GateError as e:
    check(f"two hours on a machine with 8 GB free: {e}", e.code == "no_memory")
ag.room_for(300, 48000, 2)
ag.winx.meminfo_mb = mem
try:
    ag.time_for(7200, 2)
    check("two hours through one channel, twice", False)
except ag.GateError as e:
    check(f"two hours through one channel, twice: {e}", e.code == "too_long")
ag.time_for(7200)
cards, mon = ag.audio_io.cards, ag.audio_io.monitor
ag.audio_io.cards = lambda root="": [{"card": 4, "id": "BOX"}, {"card": 1, "id": "PCH"}]
for out, m_, want in (("hw:CARD=BOX,DEV=0", "hw:CARD=PCH,DEV=0", True), ("hw:CARD=BOX,DEV=0", "hw:4,0", False), ("hw:4,0", "plughw:CARD=BOX,DEV=0", False), ("default", "pulse", False), ("pipewire", "hw:CARD=PCH,DEV=0", False)):
    ag.audio_io.monitor = lambda u, m_=m_: {"out": m_}
    check(f"the return on {m_} while the gear is on {out}: {'heard' if want else 'not played, it would feed back'}", bool(ag.monitor_of({}, out)) == want)
ag.audio_io.cards, ag.audio_io.monitor = cards, mon
sim(hum_db=-85)
_y, m = ag.through(X, RATE, P, -12)
check("a hum 60 dB under the music is measured and is no flaw", not m["flaws"] and m["hum_hz"] == 50.0 and abs(m["hum_dbfs"] + 85) < 3, m)
sim(cut_s=0, drop_at_s=17, drop_ms=20)
_y, m = ag.through(X, RATE, P, -12)
f = dict(m["flaws"][0][1])
check("  what was lost and where, near enough", 18 < f["ms"] < 22 and f["at"] in ("0:14", "0:15", "0:16", "0:12"), f)
for busy, code in (("in", "in_refused"), ("out", "out_refused")):
    sim(busy=busy)
    try:
        ag.through(X, RATE, P, -12)
        check(f"a busy {busy}put", False)
    except ag.GateError as e:
        check(f"a busy {busy}put is said by its side", e.code == code and "busy" in str(e), str(e))

print("the loop's memory")
key = ag.loop_key(P)
sim(gain_db=[4, 5])
_y, m = ag.through(X, RATE, P, -12)
check("a clean pass is kept", ag.loop_keep(key, m) and ag.loop_kept(key) == [4.0, 5.0], ag.loop_kept(key))
for s in ({"gain_db": [16, 16]}, {"dead": [2]}, {"dead": [1, 2]}, {"drop_at_s": 10, "drop_ms": 30}, {"cut_s": 6}):
    sim(**s)
    _y, m = ag.through(X, RATE, P, -12)
    check(f"  not by a flawed one ({codes(m)[0]})", not ag.loop_keep(key, m) and ag.loop_kept(key) == [4.0, 5.0], ag.loop_kept(key))
ag.route_keep(key, {"ok": True, "gain_db": [12.0, 12.0], "at": "2099-01-01 00:00"})
check("  the knobs turned up and the loop found again: its new gain is the next send's", ag.gain_known(key) == [12.0, 12.0], ag.gain_known(key))
ag.route_keep(key, {"ok": False, "gain_db": [12.0, None], "at": "2099-01-01 00:00"})
check("  not by a loop found broken", ag.gain_known(key) == [4.0, 5.0], ag.gain_known(key))
check("the send by the loop: the return's peak at −3 dBFS, never over the limit", ag.auto_send([-1.0, -2.0], [4.0, 4.0], -12)[0] == -6.0 and
      ag.auto_send([-1.0, -2.0], [-20.0, -20.0], -12, top=-9)[0] == -9 and ag.auto_send([-1, -1], None, -12, top=-20)[0] == -20)
check("another kind or other channels are another loop", len({key, ag.loop_key(dict(P, kind="mono")), ag.loop_key(dict(P, out_ch=[3, 4]))}) == 3)

print("the send by loudness (2628)")
sim(gain_db=[-5, -5], comp={"thr_db": -40, "ratio": 2, "release_s": 0.4})
s, how, tried = ag.send_by_loudness(X, RATE, P, -20)
check("up to three short passes; ±0.5 LU, or the limit said", len(tried) <= 3 and s <= 0 and ("LUFS" in how), (s, how, tried))
s, how, tried = ag.send_by_loudness(X, RATE, dict(P, top=-15), -20)
check("  never over the step's own limit", all(t["send_db"] <= -15 for t in tried), tried)
sim(gain_db=[14, 14])
s, how, tried = ag.send_by_loudness(X * 1.05, RATE, P, 0)
check("  a try that clipped is stepped down from and never chosen", tried[0]["clipped"] > 0 and s < min(t["send_db"] for t in tried if t["clipped"]), (s, tried))
sim(gain_db=[1.5, 1.5], h2=1.0)
s, how, tried = ag.send_by_loudness(X, RATE, dict(P, top=-6), -6)
check("a return short of loudness with its peaks at the top is not told to turn the gear up (26.12.2026: «up by about 4 dB» at -1.5 dBFS)", "no room for more" in how and "turn the gear" not in how, (s, how, tried))
sim(gain_db=[-9, -9])
s, how, tried = ag.send_by_loudness(X, RATE, dict(P, top=-6), -6)
check("  one with room is", "turn the gear's output up by about 15 dB" in how, (s, how, tried))

print("the gear beside its source")
from scipy.signal import lfilter  # noqa: E402
rng2 = np.random.default_rng(26)
wide = 0.1 * rng2.standard_normal((20 * RATE, 2))
turned_ = wide
for a in (0.45, 0.45, 0.45):                              # a filter that turns the top and leaves every level: the converters' own, 26.12.2026
    turned_ = lfilter([a, 1.0], [1.0, a], np.vstack([turned_[1:], np.zeros((1, 2))]), axis=0)
top_ = lambda v: ag.db(ag.rms(sosfilt(butter(4, [15000, 20000], "bandpass", fs=RATE, output="sos"), v, axis=0)))   # noqa: E731
half_ = lambda v: top_(0.5 * wide + 0.5 * v) - top_(wide)   # noqa: E731
put = ag.in_phase(turned_, wide, RATE)
check("half gear, half source keeps its top: the return's phase put where its source stands", half_(turned_) < -4 and abs(half_(put)) < 0.2 and abs(top_(put) - top_(turned_)) < 0.1 and
      len(put) == len(turned_), (half_(turned_), half_(put), top_(put) - top_(turned_)))
other = 0.1 * rng2.standard_normal(wide.shape)
check("  a sound that is not the source's is left as it is", ag.db(ag.rms(ag.in_phase(other, wide, RATE) - other)) - ag.db(ag.rms(other)) < -40, ag.db(ag.rms(ag.in_phase(other, wide, RATE) - other)) - ag.db(ag.rms(other)))

print("mono and send")
sim(gain_db=[2, 0], dead=[2])
y, m = ag.through(X, RATE, dict(P, kind="mono"), -12)
check("one box on channel 1: left, then right, both back", not m["flaws"] and m["gain_db"] == [2.0, 2.0] and null(y, X) < -60, m)
sim(wet=True)
y, m = ag.through(X, RATE, dict(P, kind="send", tail_s=2), -12)
check("an effect alone comes back whole, with its tail", not m["flaws"] and len(y) == len(X) + 2 * RATE and ag.rms(y[len(X):len(X) + RATE // 2]) > 1e-4, (m, len(y)))
sim(wet=True, drop_at_s=12, drop_ms=30)
_y, m = ag.through(X, RATE, dict(P, kind="send", tail_s=2), -12)
check("  samples lost there are seen by the chirps at the end", codes(m) == ["lost_some"], m["flaws"])

print("find the loop")
for name, s, ok, want in (("whole", {"gain_db": [-1, -1.4], "lag_ms": 700}, True, []), ("nothing", {"dead": [1, 2]}, False, ["nothing"]), ("one side", {"dead": [2]}, False, ["one_missing"]),
                          ("the other side", {"dead": [1]}, False, ["one_missing"]), ("crossed", {"swap": True}, False, ["crossed"]), ("one upside down", {"invert": [2]}, False, ["inverted"]), ("a leak", {"leak_db": -10}, False, ["leak"]),
                          ("a hum", {"hum_db": -50}, False, ["hum"]), ("too hot", {"gain_db": [18, 18]}, True, ["hot"]), ("zeros", {"zeros": True}, False, ["zeros"]),
                          ("sides apart", {"gain_db": [0, -4]}, True, ["apart"])):
    sim(**s)
    r = ag.find(P, -24)
    check(f"{name}: {r['said'][0][:140]}", r["ok"] == ok and [c for c, _f in r["codes"]] == want, (r["ok"], r["codes"]))
    if name in ("one side", "the other side"):
        check("  the right one named, found where it is", r["codes"][0][1]["channel"] == (2 if name == "one side" else 1) and abs(r["found_at_ms"] - 812) < 0.1 and
              all(v < -90 for v in r["noise_dbfs"]), (r["codes"], r["found_at_ms"], r["noise_dbfs"]))
    if name == "whole":
        check("  found where it is, not at the pair of chirps that ends the send", abs(r["found_at_ms"] - 700) < 0.1, r)
        check("  heard at the first, quietest step (−48 dBFS); its gain and noise", r["level_db"] == -48 and abs(r["gain_db"][0] + 1) < 0.3 and abs(r["noise_dbfs"][0] + 97) < 1, r)
sim(gain_db=[-45, -45], noise_db=-85)
r = ag.find(P, -30)
check("a faint loop is asked louder, never over the limit", r["level_db"] == -30, r)
sim(gain_db=[-3, -3], dead=[2])
r = ag.find(dict(P, kind="mono"), -24)
check("a mono box is whole with its one channel", r["ok"] and r["gain_db"] and abs(r["gain_db"][0] + 3) < 0.3, r)

print("the passport")
sim(gain_db=[-2, -2.5], h2=0.05, h3=0.03, noise_db=-92, comp={"thr_db": -22, "ratio": 3, "release_s": 0.1})
r = ag.passport(P, -12, Path(TMP.name) / "analog", name="A test box")
a, b = r["channels"]
check("the gain, the balance and the noise as made", abs(a["gain_db"] + 2) < 0.1 and abs(r["balance_db"] - 0.5) < 0.05 and abs(a["noise_dbfs"] + 92) < 1.5, (a["gain_db"], r["balance_db"], a["noise_dbfs"]))
fr = dict(zip(r["hz"], a["response_db"]))
check("the response flat within 0.2 dB from 30 Hz to 18 kHz", all(abs(v) < 0.2 for hz, v in fr.items() if 30 < hz < 18000), {k: v for k, v in fr.items() if abs(v) >= 0.2})
lad = {q["sent_db"]: q for q in a["ladder"]}
want = ag.db(0.05 * 10 ** (-24 / 20) / 2)                 # the second harmonic of a·x²: a·A/2 against A
check("the second harmonic by the curve's own law, rising with the level", abs(lad[-24.0]["h2_db"] - want) < 1.0 and lad[-12.0]["h2_db"] > lad[-24.0]["h2_db"] + 5, (lad[-24.0], want))
check("the compressor seen in the gain by level, and no tone over the level asked", lad[-12.0]["gain_db"] < lad[-36.0]["gain_db"] - 3 and max(lad) == -12, lad)
def leaky(db_):
    sim(gain_db=[6, 6], leak_db=db_, noise_db=-98)
    return [c["crosstalk_1k_db"] for c in ag.passport(P, -18, Path(TMP.name) / "analog-2")["channels"]]


got = [leaky(v) for v in (-80, -40)]
check("the leak from side to side under the loop's own noise is read, not the noise (−66 dB before, for a real −80)", all(abs(v + 80) < 1.5 for v in got[0]) and all(abs(v + 40) < 0.5 for v in got[1]), got)
pic = Path(TMP.name) / "analog" / (r["id"] + ".png")
check("kept beside its picture", pic.is_file() and pic.stat().st_size > 20000 and (pic.with_suffix(".json")).is_file(), pic)
sim(dead=[2])
try:
    ag.passport(P, -12)
    check("no passport of a loop with a side missing", False)
except ag.GateError as e:
    check("no passport of a loop with a side missing", "channel 2" in str(e), str(e))

print("the older guards by themselves (1567, 1574, 1575, 2002)")
rng = np.random.default_rng(7)
t = np.arange(20 * RATE) / RATE
sent = np.stack([np.sin(2 * np.pi * 220 * t) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.7 * t)), rng.standard_normal(len(t)) * 0.2], axis=1)
gear = lambda v: np.tanh(2.5 * v) * 0.8 + 0.001 * rng.standard_normal(v.shape)   # noqa: E731
check("unswap: straight stays, swapped goes back, a song with alike sides stays", not ag.unswap(gear(sent), sent, RATE)[1] and ag.unswap(gear(sent)[:, ::-1], sent, RATE)[1] and
      not ag.unswap(gear(np.stack([sent[:, 1], sent[:, 1] * 0.9 + 0.004 * rng.standard_normal(len(t))], 1))[:, ::-1],
                    np.stack([sent[:, 1], sent[:, 1] * 0.9], 1), RATE)[1])
check("unflip: a pressed return stays, a turned one is turned back", ag.unflip(gear(sent), sent, RATE)[1] == [] and ag.unflip(gear(sent) * np.array([1, -1]), sent, RATE)[1] == [2])
c = ag.channel_gains([("1", sent[:, 1], sent[:, 1] * 10 ** (5 / 20)), ("2", sent[:, 1], sent[:, 1] * 10 ** (-40 / 20)), ("3", sent[:, 1] * 0, sent[:, 1])], RATE)
check("channel gains: back to the level sent, within 12 dB, a silent one left", abs(c["1"] + 5) < 0.05 and c["2"] == 12.0 and c["3"] == 0.0, c)
one = np.ones((100, 2)) * 0.5
check("the balance lowers the louder side alone, and says it", np.allclose(20 * np.log10(ag.balanced(one, [0.0, -0.74])[0] / 0.5), [0, -0.74]) and ag.balanced(one, None) is one and
      "R -0.74" in ag.balance_said([0.0, -0.74]) and ag.balance({"balance": "off"}) is None)

print(f"\ntest_analog_gate: {'FAILED ' + ', '.join(bad) if bad else 'all passed'}")
sys.exit(1 if bad else 0)
