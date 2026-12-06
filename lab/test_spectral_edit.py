"""G1-4 (2.2.0, DAW: next features): a box on a lane's spectrogram attenuated or healed into a new version (spectral_edit.py). A Guitar lane of noise
with a 1 kHz tone burst inside the box: attenuated, the tone drops 30 dB or more and the energy outside the box and its fade (every STFT bin out of its
time or its band widened by the fade, the whole lane) moves 0.1 dB at most, nothing in the fade rises, and every sample beyond it is the version's own; a box drawn snug
(a tone exactly its time, a band just wider than the tone's lobe, a 5 ms click in a 50 ms box) takes 35 dB or more of a −40 (HERESY 3261, the verifier's follow-up); healed, the tone goes down to the level around it and nothing is louder than it was; the result is a version
of the same length and rate that daw.set_info lists on the lane, the version it was made from untouched (the undo); a version of that version too;
refusals in words; the lab's route answers only with «DAW: next features» on. The lab's own Handler on a port of its own, its library a temporary
folder: nothing reaches the Studio.   R/.venv/bin/python lab/test_spectral_edit.py"""
import hashlib
import importlib.util
import json
import sys
import tempfile
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import stft

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
spec_ = importlib.util.spec_from_file_location("lab_under_test", HERE / "lab.py")
lab = importlib.util.module_from_spec(spec_)
spec_.loader.exec_module(lab)
import daw  # noqa: E402
import rpp  # noqa: E402
import spectral_edit as se  # noqa: E402

bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:600] + ")"))
    if not ok:
        bad.append(what)


RATE, SECS = 48000, 4.0
N = int(SECS * RATE)
rng = np.random.default_rng(7)
tmp = Path(tempfile.mkdtemp(prefix="ruach-tspec-"))
lab.OUTPUTS = tmp / "outputs"
lab.USER_DIR = tmp / "user"
lab.USER_DIR.mkdir(parents=True, exist_ok=True)
lab.CACHE = tmp / "cache"
on = lambda v: (lab.USER_DIR / "settings.json").write_text(json.dumps({"saved_at": 1, "keys": {"yue2.daw.next": "1"} if v else {}}), encoding="utf-8")   # noqa: E731
on(True)
T = "20261204-010000-01-tspec"
d = lab.OUTPUTS / T
d.mkdir(parents=True)
(d / "meta.json").write_text(json.dumps({"title": "tspec", "seconds": SECS}), encoding="utf-8")
(d / "request.json").write_text(json.dumps({"title": "tspec", "style": "rock"}), encoding="utf-8")
t = np.arange(N) / RATE
noise = (rng.standard_normal((N, 2)) * 0.003).astype(np.float32)
burst = ((t >= 1.2) & (t < 1.8)) * 0.5 * np.sin(2 * np.pi * 1000 * t)
guitar = noise + np.stack([burst, burst * 0.8], axis=1).astype(np.float32)
parts = {"guitar": guitar, "bass": (rng.standard_normal((N, 2)) * 0.01).astype(np.float32)}
sf.write(str(d / "audio.wav"), sum(parts.values()), RATE, subtype="FLOAT")
SET = "derived/stems-two"
(d / SET).mkdir(parents=True)
for k, x in parts.items():
    sf.write(str(d / SET / f"{k}.wav"), x, RATE, subtype="FLOAT")
json.dump({"id": "stems-two", "kind": "stems", "mode": "two", "source": "the take", "created": "2026-12-04 01:00",
           "files": [{"name": k, "file": f"{k}.wav", "path": f"{SET}/{k}.wav", "title": k.capitalize()} for k in parts]}, open(d / SET / "manifest.json", "w"))
info = lambda: daw.set_info(d, SET, rpp.derived_of(d))   # noqa: E731
BOX = {"t0": 1.0, "t1": 2.0, "f0": 700.0, "f1": 1300.0}


def spec(x):
    fr, tt, Z = stft(x[:, 0].astype(np.float64), fs=RATE, window="hann", nperseg=2048, noverlap=1536)
    return fr, tt, np.abs(Z) ** 2


DF, HALF = RATE / se.N, se.N / 2 / RATE
RAMP = se.EDGE * se.HOP / RATE
FADE_F, FADE_T = (se.EDGE + 1) * DF, RAMP + HALF    # the box widened by its fade, as an STFT of the same window sees it


def energies(x):
    fr, tt, P = spec(x)
    inb = np.outer((fr >= BOX["f0"] - FADE_F) & (fr <= BOX["f1"] + FADE_F), (tt >= BOX["t0"] - FADE_T) & (tt <= BOX["t1"] + FADE_T))
    tone = np.outer((fr >= 950) & (fr <= 1050), (tt >= 1.25) & (tt <= 1.75))
    return float(P[tone].sum()), float(P[~inb].sum())


db = lambda a, b: 10 * np.log10(max(a, 1e-30) / max(b, 1e-30))   # noqa: E731
src_md5 = hashlib.md5((d / SET / "guitar.wav").read_bytes()).hexdigest()
tone0, out0 = energies(guitar)

print("attenuate: the 1 kHz burst inside the box, −40 dB")
man = se.edit(d, info(), "guitar", None, BOX, "attenuate", -40)
p = d / man["files"][0]["path"]
y, r = sf.read(str(p), dtype="float32", always_2d=True)
tone1, out1 = energies(y)
check(f"the tone inside the box drops {db(tone0, tone1):.1f} dB (≥ 30)", db(tone0, tone1) >= 30, db(tone0, tone1))
check(f"the energy outside the box and its fade moves {db(out1, out0):+.3f} dB (within ±0.1)", abs(db(out1, out0)) <= 0.1, db(out1, out0))
i0, i1 = int(0.5 * RATE), int(2.5 * RATE)
far = np.r_[0:i0, i1:N]
check("the samples far outside its stretch are the version's own (24-bit FLAC: within one step of 24 bits)", float(np.max(np.abs(y[far] - guitar[far]))) <= 2 ** -23,
      float(np.max(np.abs(y[far] - guitar[far]))))
check("the same length to the frame and the same rate", len(y) == N and r == RATE, (len(y), r))
check("the version it was made from untouched (Ctrl+Z, or the lane's chip, plays it again)", hashlib.md5((d / SET / "guitar.wav").read_bytes()).hexdigest() == src_md5)
vs = next(s for s in info()["strips"] if s["name"] == "guitar")["versions"]
check("daw.set_info lists it as a version of Guitar, named by what was done", any(v["path"] == man["files"][0]["path"] and v["label"].startswith("spectral · attenuated -40 dB · 0:01.0–0:02.0 · 700 Hz–1.3 kHz") for v in vs),
      [v["label"] for v in vs])
check("the manifest keeps the box, the op, the gain and the version it came from", man["spectral"] == {"op": "attenuate", "box": BOX, "from": f"{SET}/guitar.wav", "from_label": "as split", "gain_db": -40.0}, man["spectral"])

print("heal: the box brought down to what lies around it")
mh = se.edit(d, info(), "guitar", None, BOX, "heal")
yh = sf.read(str(d / mh["files"][0]["path"]), dtype="float32", always_2d=True)[0]
tone2, out2 = energies(yh)
fr, tt, P0 = spec(guitar)
_f, _t, P2 = spec(yh)
rows = (fr >= 950) & (fr <= 1050)
around = float(P0[np.ix_(rows, (tt >= 0.6) & (tt <= 0.95))].mean())
inside = float(P2[np.ix_(rows, (tt >= 1.25) & (tt <= 1.75))].mean())
check(f"the tone drops {db(tone0, tone2):.1f} dB (≥ 30), down to the level around it ({db(inside, around):+.1f} dB from it, within ±6)", db(tone0, tone2) >= 30 and abs(db(inside, around)) <= 6,
      (db(tone0, tone2), db(inside, around)))
check(f"the energy outside the box and its fade moves {db(out2, out0):+.3f} dB (within ±0.1)", abs(db(out2, out0)) <= 0.1, db(out2, out0))
quiet = se.apply(noise, RATE, (1.0, 2.0, 700.0, 1300.0), "heal")
_f, _t, Pq0 = spec(noise)
_f, _t, Pq1 = spec(quiet)
check("healing what is no louder than around it adds nothing: the box's energy over noise alone does not rise", Pq1.sum() <= Pq0.sum() * 1.001, (Pq1.sum(), Pq0.sum()))

print("a box drawn snug: the box is changed in full, its fade lies beyond it (HERESY 3261, the verifier's follow-up: it eased in inside the box, 9–22 dB of a −40)")
env = np.clip(np.minimum((t - 1.2) / 0.02, (1.8 - t) / 0.02), 0, 1)
stone = (env * 0.5 * np.sin(2 * np.pi * 1000 * t))[:, None].astype(np.float32)
gone = lambda a, b: db(float(np.sum(np.asarray(a, np.float64) ** 2)), float(np.sum(np.asarray(b, np.float64) ** 2)))   # noqa: E731
for box, what in (((1.2, 1.8, 700.0, 1300.0), "a tone that fills the box's time, 1.2–1.8 s"), ((1.0, 2.0, 950.0, 1050.0), "a band just wider than the tone's lobe, 950–1050 Hz"),
                  ((1.2, 1.8, 900.0, 1100.0), "both snug, 1.2–1.8 s and 900–1100 Hz")):
    g = gone(stone, se.apply(stone, RATE, box, "attenuate", -40))
    check(f"attenuate −40 on {what}: the tone drops {g:.1f} dB (≥ 35)", g >= 35, g)
hs = se.apply(stone + noise[:, :1], RATE, (1.2, 1.8, 900.0, 1100.0), "heal")
_f, _t, Ph = spec(hs)
_f, _t, Ps = spec(stone + noise[:, :1])
tone_rows = np.outer((_f >= 950) & (_f <= 1050), (_t >= 1.25) & (_t <= 1.75))
check(f"heal on the snug box (1.2–1.8 s, 900–1100 Hz): the tone drops {db(Ps[tone_rows].sum(), Ph[tone_rows].sum()):.1f} dB (≥ 30)", db(Ps[tone_rows].sum(), Ph[tone_rows].sum()) >= 30,
      db(Ps[tone_rows].sum(), Ph[tone_rows].sum()))
from scipy.signal import butter, sosfilt  # noqa: E402
click = np.zeros(N)
click[int(2.0 * RATE):int(2.0 * RATE) + 240] = np.random.default_rng(2).standard_normal(240) * 0.5
click = sosfilt(butter(4, [2000, 8000], btype="band", fs=RATE, output="sos"), click)[:, None].astype(np.float32)
yc = se.apply(click, RATE, (1.98, 2.03, 2000.0, 8000.0), "attenuate", -40)
fq = np.fft.rfftfreq(N, 1 / RATE)
gate = ((t >= 1.98) & (t <= 2.03))[:, None]
inband = lambda z: float(np.sum(np.abs(np.fft.rfft((z * gate)[:, 0].astype(np.float64))[(fq >= 2000) & (fq <= 8000)]) ** 2))   # noqa: E731
check(f"a 5 ms click in a 50 ms box (1.98–2.03 s, 2–8 kHz): what of it lies in the box drops {db(inband(click), inband(yc)):.1f} dB (≥ 35)", db(inband(click), inband(yc)) >= 35,
      db(inband(click), inband(yc)))
far = (t < 1.2 - RAMP - 1 / RATE) | (t > 1.8 + RAMP + 1 / RATE)
ys = se.apply(stone + noise[:, :1], RATE, (1.2, 1.8, 900.0, 1100.0), "attenuate", -40)
check("every sample beyond the box's time and its fade (32 ms) is the version's own, to the bit", bool(np.array_equal(ys[far], (stone + noise[:, :1])[far])),
      float(np.max(np.abs(ys[far] - (stone + noise[:, :1])[far]))))
_f, _t, Pa = spec(ys)
fade = np.outer(((_f >= 900 - FADE_F) & (_f < 900)) | ((_f > 1100) & (_f <= 1100 + FADE_F)), (_t >= 1.2 - FADE_T) & (_t <= 1.8 + FADE_T))
check("the fade beyond the band only takes down, never adds", Pa[fade].sum() <= Ps[fade].sum() * 1.001, (Pa[fade].sum(), Ps[fade].sum()))

print("a version of that version, through the lab's route")
srv = ThreadingHTTPServer(("127.0.0.1", 0), lab.Handler)
port = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()


def post(body):
    req = urllib.request.Request(f"http://127.0.0.1:{port}/daw/spectral", data=json.dumps(body).encode(), method="POST",
                                 headers={"Host": f"127.0.0.1:{port}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as rr:
            return rr.status, json.loads(rr.read() or b"{}")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


st, m2 = post({"name": T, "set": SET, "lane": "guitar", "version": man["files"][0]["path"], "box": {"t0": 3.0, "t1": 3.5, "f0": 100, "f1": 400}, "op": "attenuate", "gain_db": -20})
check("POST /daw/spectral on the attenuated version: 200, a new version made from it, listed on Guitar", st == 200 and m2.get("source") == man["files"][0]["path"]
      and any(v["path"] == m2["files"][0]["path"] for v in next(s for s in info()["strips"] if s["name"] == "guitar")["versions"]), (st, m2))
for body, word in (({"box": {"t0": 3.5, "t1": 5.0, "f0": 100, "f1": 400}}, "outside the lane"), ({"box": {"t0": 1, "t1": 1.01, "f0": 100, "f1": 400}}, "under 20 ms"),
                   ({"box": {"t0": 1, "t1": 2, "f0": 30000, "f1": 40000}}, "outside what 48000 Hz holds"), ({"op": "boost"}, "op: attenuate or heal"),
                   ({"gain_db": 6}, "never up"), ({"version": "derived/stems-two/bass.wav"}, "is not a version of Guitar"), ({"lane": "flute"}, "no lane «flute»"),
                   ({"box": "loud"}, "box: {t0, t1, f0, f1}")):
    before = sorted(x.name for x in (d / "derived").glob("spectral-*"))
    st, b = post(dict({"name": T, "set": SET, "lane": "guitar", "box": BOX, "op": "attenuate"}, **body))
    check(f"refused in words: 400 «{word}», nothing written", st == 400 and word in b.get("error", "") and sorted(x.name for x in (d / "derived").glob("spectral-*")) == before, (st, b))
on(False)
before = sorted(x.name for x in (d / "derived").glob("spectral-*"))
st, b = post({"name": T, "set": SET, "lane": "guitar", "box": BOX, "op": "heal"})
check("the switch off: 403 in words, nothing written (as in 2.1.0, a lane's spectrogram is only seen)", st == 403 and "DAW: next features" in b.get("error", "")
      and sorted(x.name for x in (d / "derived").glob("spectral-*")) == before, (st, b))
srv.shutdown()
print("all passed" if not bad else f"{len(bad)} FAILED")
sys.exit(1 if bad else 0)
