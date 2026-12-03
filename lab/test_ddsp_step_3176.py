"""HERESY 3176 (DAW Ф3 · 04): the step «Instrument (DDSP)» (builtin_steps/ruach/ddsp.py) on the processor, nothing fetched. Dark until 2.1.1: the
Studio's /plugins lists it only to a page that asks (next=1), every other step listed as before; it works on one lane (the DAW's insert). Led by a
vocal stem (a voice made here: a glide, a vibrato, a breath between its phrases) the result has the lane's length and rate and its pitch follows
the voice's within 25 cents (median); led by a note lane (a MIDI set beside the lane, 3118's way) every note starts within 15 ms of its onset, at
its pitch, and the instrument is silent between the notes; transposed by 12 the pitch is an octave up; every failure a sentence (no instrument, a
lane with no notes led by notes, a silent lane). The instrument is one made here (a small one, its weights from a seed: what is measured is the
step, not the instrument's sound) and the trained duduk too when it is here. Then the step as a link of the DAW's insert through POST /daw/insert:
the lane's one new version, its length and rate the lane's, when an instrument is here in the Studio; else its refusal in words.
    .venv/bin/python lab/test_ddsp_step_3176.py"""
import contextlib
import importlib.util
import io
import json
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
import soundfile as sf

os.environ["CUDA_VISIBLE_DEVICES"] = ""
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import ddsp_synth as ds  # noqa: E402
import plugins as plugin_kit  # noqa: E402

bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:400] + ")"), flush=True)
    if not ok:
        bad.append(what)


spec = importlib.util.spec_from_file_location("ddsp_step", HERE / "builtin_steps" / "ruach" / "ddsp.py")
step = importlib.util.module_from_spec(spec)
spec.loader.exec_module(step)

# ── dark until 2.1.1 ─────────────────────────────────────────────────────────────────────────────────────────────────
plugs = plugin_kit.load_all(HERE / "no-such-user-plugins", HERE / "builtin_steps")[0]
dark = [s["id"] for p in plugin_kit.public(plugs) for s in p["steps"]]
lit = {s["id"]: s for p in plugin_kit.public(plugs, True) for s in p["steps"]}
run = {s["id"]: s for p in plugs for s in p["steps"]}
check("dark: /plugins lists no DDSP step to a page that does not ask, the same steps as before in their order; asked (next=1), the step on one lane",
      "ddsp" not in dark and [x for x in lit if not run[x]["next"]] == dark and lit.get("ddsp", {}).get("lane") is True and run["ddsp"]["next"] is True
      and not any(s.get("next") for k, s in run.items() if k not in ("ddsp", "vst")), (dark, list(lit)))   # vst: DAW Ф4 · 06, the plugins of others, dark too
check("  it runs when asked either way (the chain finds it among the steps it may run)", run["ddsp"]["script"].endswith("ddsp.py"))

SR = 48000
TMP = Path(tempfile.mkdtemp(prefix="ddsp-step-"))
kit = TMP / "kit"
(kit / "user" / "ddsp").mkdir(parents=True)
model = ds.new(channels=64, rnn=64, ld_mean=-28.0, ld_std=8.0, midi_lo=55, midi_hi=69)
ds.save(model, kit / "user" / "ddsp" / "made-here.ddsp.pt", {"title": "Made here", "trained": "never (a seed)"})
step.KIT = kit
take = TMP / "outputs" / "t-ddsp"
sd = take / "derived" / "stems-four"
sd.mkdir(parents=True)


def run_step(params, lane_file, source, outdir):
    outdir.mkdir(parents=True, exist_ok=True)
    pf = outdir / "params.json"
    pf.write_text(json.dumps(dict(params, _lane={"name": Path(lane_file).stem, "title": Path(lane_file).stem, "file": str(lane_file), "source": source})))
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            step.main(str(sd), str(outdir), str(pf))
    except SystemExit as e:
        return None, str(e)
    return json.loads(buf.getvalue().strip().splitlines()[-1]), ""


def f0_of(x, rate, n_frames=None):
    hop = rate // 300
    f, c = ds.pitch(x, rate, hop, n_frames or ds.frames_for(len(x), hop))
    return f, c


def lowest_partial(seg, rate, hz):
    """The note's pitch as its lowest partial: the strongest peak within half a semitone of hz (a Hann spectrum zero-padded eight times, a
    parabola through its log magnitudes), in cents from hz; 9999 when a partial stands an octave under it (within 30 dB of it) or none is there.
    (pyin takes a flat spectrum of a hundred equal harmonics an octave low now and then; the partials do not.)"""
    N = 1 << (8 * len(seg) - 1).bit_length()
    S = np.abs(np.fft.rfft(seg * np.hanning(len(seg)), N))
    df = rate / N

    def peak(f):
        a, b = int(f * 2 ** (-0.5 / 12) / df), int(f * 2 ** (0.5 / 12) / df) + 1
        i = a + int(np.argmax(S[a:b]))
        L = np.log(S[i - 1:i + 2] + 1e-30)
        return (i + 0.5 * (L[0] - L[2]) / (L[0] - 2 * L[1] + L[2])) * df, S[i]
    fp, mp = peak(hz)
    _, mh = peak(hz / 2)
    return 1200 * np.log2(fp / hz) if mp > 0 and mh < mp * 10 ** (-30 / 20) else 9999


# a voice: 6 s, two phrases (a glide 200→300 Hz, then a held 260 Hz with a 5.5 Hz vibrato of ±40 cents), breath between them
N = SR * 6
t = np.arange(N) / SR
f_true = np.where(t < 2.6, 200 * (1.5 ** np.clip((t - 0.3) / 2.0, 0, 1)), 260 * 2 ** (40 / 1200 * np.sin(2 * np.pi * 5.5 * t)))
env = np.clip(np.minimum((t - 0.3) / 0.05, (2.6 - t) / 0.05), 0, 1) + np.clip(np.minimum((t - 3.0) / 0.05, (5.6 - t) / 0.05), 0, 1)
ph = 2 * np.pi * np.cumsum(f_true) / SR
voice = sum(np.sin(k * ph) / k ** 1.3 for k in range(1, 20)) * 0.2 * env + 0.004 * np.random.default_rng(3).standard_normal(N) * (env < 0.5)
sf.write(str(sd / "vocals.flac"), np.stack([voice, voice], 1).astype(np.float32), SR, subtype="PCM_24")
src = "derived/stems-four/vocals.flac"

out, err = run_step({"lead": "auto", "breath": 100, "vibrato": "voice", "room": "recorded"}, sd / "vocals.flac", src, TMP / "o1")
check("led by a vocal stem (Auto: no notes beside it, so its sound): one file, the lane's version, said what led it", out is not None
      and len(out["files"]) == 1 and out["files"][0].get("source") == src and out["measure"]["lead"] == "sound" and "pitch and loudness" in out["summary"], err or out)
if out:
    y, r = sf.read(str(TMP / "o1" / out["files"][0]["file"]), always_2d=True)
    check(f"  the lane's length and rate, both its channels ({len(y)} samples at {r} Hz against {N} at {SR})", len(y) == N and r == SR and y.shape[1] == 2, (len(y), r))
    fy, cy = f0_of(y[:, 0], SR)
    fx, cx = f0_of(voice, SR)
    both = (cy > 0) & (cx > 0)
    dev = np.abs(1200 * np.log2(fy[both] / fx[both]))
    check(f"  its pitch follows the voice's: median {np.median(dev):.2f} cents (pyin reads on a 10-cent grid) over {both.sum()} frames both hear a pitch in (under 25), the glide and the vibrato with it",
          both.sum() > 600 and np.median(dev) < 25, (np.median(dev), both.sum()))
    gap = (t > 2.75) & (t < 2.85)
    lv = np.sqrt(np.mean(y[gap, 0] ** 2)) / (np.sqrt(np.mean(y[(t > 1) & (t < 2), 0] ** 2)) + 1e-12)
    check(f"  between the phrases (breath, no pitch) the instrument stays quiet: {20 * np.log10(lv + 1e-12):.0f} dB under the phrase", lv < 10 ** (-20 / 20), 20 * np.log10(lv + 1e-12))
    out12, _ = run_step({"lead": "sound", "transpose": 12, "vibrato": "none", "room": "dry"}, sd / "vocals.flac", src, TMP / "o2")
    y12, _ = sf.read(str(TMP / "o2" / out12["files"][0]["file"]), always_2d=True)
    f12, c12 = f0_of(y12[:, 0], SR)
    b2 = (c12 > 0) & (cx > 0) & (np.arange(len(cx)) * (SR // 300) / SR < 2.6)
    d12 = np.median(1200 * np.log2(f12[b2] / fx[b2]))
    check(f"  transposed +12 the pitch is an octave up ({d12:.1f} cents over the voice's, 1200 ± 25), dry, no vibrato asked",
          abs(d12 - 1200) < 25 and out12["measure"]["room"] == "dry", d12)

# a note lane: 8 notes apart from each other, the MIDI set beside the lane (3118's layout: its source the lane's file)
notes = [(0.40 + 0.62 * i, 0.40 + 0.62 * i + 0.42, [60, 62, 64, 65, 67, 65, 64, 62][i]) for i in range(8)]
lane = sd / "other.flac"
sf.write(str(lane), np.zeros((N, 2), np.float32), SR, subtype="PCM_24")
ms = take / "derived" / "midi-other-test"
ms.mkdir(parents=True)
json.dump({"id": "midi-other-test", "kind": "midi", "source": "derived/stems-four/other.flac", "files": []}, open(ms / "manifest.json", "w"))
json.dump({"notes": [[a, b, m, 0, False] for a, b, m in notes], "velocities": [100] * 8}, open(ms / "notes.json", "w"))
# breath 0: since HERESY 3184 a seeded instrument's noise starts where it can learn (−14 dB of the dry sound), and over a weak fundamental it fills
# the octave under it; the pitch measured here is the harmonics', the onsets the driver's
out, err = run_step({"lead": "auto", "room": "recorded", "breath": 0}, lane, "derived/stems-four/other.flac", TMP / "o3")
check("led by a note lane (Auto: the MIDI set beside it): the 8 notes said", out is not None and out["measure"]["lead"] == "notes" and out["measure"].get("notes") == 8, err or out)
if out:
    y, r = sf.read(str(TMP / "o3" / out["files"][0]["file"]), always_2d=True)
    w = int(0.002 * SR)
    e = np.sqrt(np.convolve(y[:, 0] ** 2, np.ones(w) / w, mode="same"))
    ons, pit = [], []
    for a, b, m in notes:
        mid = (t > a + 0.08) & (t < b - 0.03)
        level = np.median(e[mid])
        k0 = int((a - 0.06) * SR)
        k = k0 + int(np.argmax(e[k0:int((a + 0.1) * SR)] >= 0.3 * level))
        ons.append(k / SR - a)
        pit.append(lowest_partial(y[int((a + 0.1) * SR):int((b - 0.05) * SR), 0], SR, float(ds.midi_to_hz(m))))
    check(f"  every note starts within 15 ms of its onset (worst {1000 * max(abs(o) for o in ons):.1f} ms) and sounds at its pitch (its lowest partial, worst {max(abs(p) for p in pit):.2f} cents, under 25)",
          max(abs(o) for o in ons) <= 0.015 and max(abs(p) for p in pit) < 25, (ons, pit))
    gaps = np.zeros(N, bool)
    for (a, b, m), (a2, _, _) in zip(notes, notes[1:]):
        gaps |= (t > b + 0.1) & (t < a2 - 0.01)
    quiet = np.sqrt(np.mean(y[gaps, 0] ** 2)) / (np.sqrt(np.mean(y[~gaps & (t > 0.4) & (t < 5.0), 0] ** 2)) + 1e-12)
    check(f"  silent between the notes ({20 * np.log10(quiet + 1e-12):.0f} dB under them)", quiet < 10 ** (-50 / 20), 20 * np.log10(quiet + 1e-12))

# the failures, each a sentence
_, err = run_step({"lead": "notes"}, sd / "vocals.flac", src, TMP / "o4")
check(f"led by notes a lane that has none: refused in words («{err[:70]}…»)", "has no notes" in err, err)
sf.write(str(sd / "bass.flac"), np.zeros((N, 2), np.float32), SR, subtype="PCM_24")
_, err = run_step({"lead": "sound"}, sd / "bass.flac", "derived/stems-four/bass.flac", TMP / "o5")
check(f"a silent lane: refused in words («{err[:70]}»)", "no pitch is heard" in err, err)
_, err = run_step({"instrument": "user:gone"}, sd / "vocals.flac", src, TMP / "o6")
check(f"an instrument not here: refused, naming the ones that are («{err[:80]}»)", "not here" in err and "user:made-here" in err, err)
shutil.rmtree(kit / "user" / "ddsp")
_, err = run_step({}, sd / "vocals.flac", src, TMP / "o7")
check("no instrument here at all: said in the listing's own words", err == ds.NONE_HERE, err)

# the trained duduk, when it is here: led by the same voice
studio = [e for e in ds.listing(HERE.parent)["instruments"] if e["ok"]]
if studio:
    step.KIT = HERE.parent
    out, err = run_step({"lead": "sound", "instrument": studio[0]["id"], "room": "dry"}, sd / "vocals.flac", src, TMP / "o8")
    if out:
        y, r = sf.read(str(TMP / "o8" / out["files"][0]["file"]), always_2d=True)
        fy, cy = f0_of(y[:, 0], SR)
        fx, cx = f0_of(voice, SR)
        both = (cy > 0) & (cx > 0)
        dev = np.abs(1200 * np.log2(fy[both] / fx[both]))
        check(f"the Studio's {studio[0]['name']} led by the voice: the lane's length, its pitch the voice's within {np.median(dev):.2f} cents (median, under 25)",
              len(y) == N and both.sum() > 300 and np.median(dev) < 25, (len(y), both.sum(), np.median(dev)))
    else:
        check("the Studio's instrument led by the voice", False, err)
else:
    print("  --    no instrument in the Studio (its own or user/ddsp/): the trained one was not measured here", flush=True)

# ── a link of the DAW's insert (HERESY 3122) ─────────────────────────────────────────────────────────────────────────
spec = importlib.util.spec_from_file_location("lab_under_test", HERE / "lab.py")
lab = importlib.util.module_from_spec(spec)
_reader = sys.modules.get("reader")
sys.modules["reader"] = None
try:
    spec.loader.exec_module(lab)
finally:
    if _reader is not None:
        sys.modules["reader"] = _reader
    else:
        sys.modules.pop("reader", None)
lab.OUTPUTS = TMP / "outputs"
lab.ACT_FILE = TMP / "lab-activity.jsonl"
lab.PACE_FILE = TMP / "user" / "refiner-pace.json"
lab.PLUGINS = TMP / "plugins"
(take / "request.json").write_text("{}", encoding="utf-8")
sf.write(str(take / "audio.wav"), np.stack([voice, voice], 1).astype(np.float32), SR, subtype="PCM_24")
json.dump({"kind": "stems", "mode": "four", "source": "the take", "created": "2026-12-02 16:00",
           "files": [{"name": n, "file": f"{n}.flac"} for n in ("vocals", "other", "bass")]}, open(sd / "manifest.json", "w"))
T, SET = "t-ddsp", "derived/stems-four"
r = lab.daw_insert_async(T, {"set": SET, "lane": "vocals", "version": "", "links": [{"plugin": "ruach", "sid": "ddsp", "params": {"lead": "sound", "room": "dry"}}],
                             "label": "Duduk", "versions": {}})
t0 = time.time()
while time.time() - t0 < 600 and lab.daw_insert_state(T).get("status") == "running":
    time.sleep(0.3)
j = lab.daw_insert_state(T)
if studio:
    fin = j.get("final", "")
    ok = j.get("status") == "done" and fin
    if ok:
        y, r2 = sf.read(str(take / fin), always_2d=True)
        man = json.load(open(take / Path(fin).parent / "manifest.json", encoding="utf-8"))
    check("POST /daw/insert with the DDSP step on the vocal lane: done, the lane's one new version (its source the lane's file), its length and rate the lane's",
          ok and abs(len(y) - N) <= 0.05 * SR and r2 == SR and all(f.get("source") == SET + "/vocals.flac" for f in man["files"]), j)
else:
    said = json.dumps(j, ensure_ascii=False)
    check("POST /daw/insert with the DDSP step and no instrument in the Studio: the insert stops, saying so in the listing's words",
          j.get("status") in ("failed", "error") and ds.NONE_HERE[:40] in said, said[:400])
shutil.rmtree(TMP, ignore_errors=True)
print(("\n" + str(len(bad)) + " FAILED: " + "; ".join(bad)) if bad else "\nall passed")
sys.exit(1 if bad else 0)
