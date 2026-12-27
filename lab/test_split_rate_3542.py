"""HERESY 3542: every separation model of the Studio is given its own 44.1 kHz, and its stems come back at the take's rate, length and level. No model runs
and no card is asked: audio-separator is a stub that says what it was given and answers with a «voice» made of it.
    python3 lab/test_split_rate_3542.py"""
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf

LAB = Path(__file__).resolve().parent
ok = bad = 0


def check(what, cond, said=""):
    global ok, bad
    ok, bad = ok + bool(cond), bad + (not cond)
    print(("PASS " if cond else "FAIL ") + what + ("" if cond or said == "" else f" · {said}"))


STUB = r'''
import json, os
from pathlib import Path
import numpy as np
import soundfile as sf
WORDS = {"model_bs": ("Vocals", "Instrumental"), "bs_leap_xe_voc": ("Vocals", "Other"), "bs_leap_xe_inst": ("Other", "Vocals"), "17_HP": ("Woodwinds", "No Woodwinds"),
         "mel_band": ("Vocals", "Instrumental"), "MDX23C": ("kick", "snare", "toms", "hh", "ride", "crash")}
class Separator:
    def __init__(self, model_file_dir=None, output_dir=None, output_format="WAV", sample_rate=44100, log_level=20, use_soundfile=False, normalization_threshold=0.9, **more):
        self.out, self.kw, self.normalization_threshold = Path(output_dir), dict(output_format=output_format, use_soundfile=use_soundfile, sample_rate=sample_rate, more=more), normalization_threshold
    def check_ffmpeg_installed(self):
        pass
    def load_model(self, model_filename=None):
        self.model, self.level = model_filename, self.normalization_threshold
    def separate(self, source):
        i = sf.info(str(source))
        x, _ = sf.read(str(source), dtype="float32", always_2d=True)
        with open(os.environ["STUB_LOG"], "a", encoding="utf-8") as f:
            f.write(json.dumps(dict(self.kw, model=self.model, file_rate=i.samplerate, frames=i.frames, subtype=i.subtype, level=None if np.isinf(self.level) else self.level,
                                    peak=float(np.abs(x).max()))) + "\n")
        words = next((w for k, w in WORDS.items() if self.model.startswith(k)), ("Drums", "Bass", "Guitar", "Piano", "Other", "Vocals"))
        y, names = x * 0.25, []
        for w in words:
            n = f"{Path(source).stem}_({w})_{Path(self.model).stem}.wav"
            sf.write(str(self.out / n), y, self.kw["sample_rate"], subtype="FLOAT")
            names.append(n)
        return names
'''


def flac24(p):
    x, r = sf.read(str(p), dtype="int32", always_2d=True)
    return x >> 8, r


with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    pkg = d / "stub" / "audio_separator" / "separator"
    pkg.mkdir(parents=True)
    (d / "stub" / "audio_separator" / "__init__.py").write_text("", encoding="utf-8")
    (pkg / "__init__.py").write_text(STUB, encoding="utf-8")
    env = {k: v for k, v in os.environ.items() if not k.startswith("LAB_")}
    env["PYTHONPATH"] = str(d / "stub")
    for var in ("ROFORMER", "DEMUCS", "VR", "LEAP", "MDXC"):
        env[f"LAB_{var}_DIR"] = str(d / var.lower())
        (d / var.lower()).mkdir()
    sys.path.insert(0, str(LAB))
    src = (LAB / "stems_job.py").read_text(encoding="utf-8")
    for f in re.findall(r'"([\w.\-]+\.(?:ckpt|yaml|pth|th))"', src):          # the weights' names alone: the stub reads none of them
        for var in ("roformer", "demucs", "vr", "leap", "mdxc"):
            (d / var / f).write_bytes(b"")

    def split(take, mode, tag, eng="", **more):
        log, out = d / f"{tag}.log", d / f"out-{tag}"
        p = subprocess.run([sys.executable, str(LAB / "stems_job.py"), str(take), str(out), mode] + ([eng] if eng else []), env=dict(env, STUB_LOG=str(log), **more),
                           capture_output=True, text=True, timeout=300)
        if p.returncode:
            check(f"{tag}: the split runs", False, p.stderr[-500:])
            sys.exit(1)
        return json.loads(p.stdout.strip().splitlines()[-1]), out, [json.loads(x) for x in log.read_text(encoding="utf-8").splitlines()]

    # a take of an odd length, at full scale, with a tone no model hears
    n, rng = 100_003, np.random.default_rng(3542)
    t = np.arange(n) / 48000
    y = np.stack([0.6 * np.sin(2 * np.pi * 997 * t) + 0.35 * np.sin(2 * np.pi * 3001 * t) + 0.04 * np.sin(2 * np.pi * 23000 * t) + 0.02 * rng.standard_normal(n) for _ in (0, 1)], 1)
    y = np.clip(y, -1, 1 - 2 ** -23)
    y[5000:5004] = 1 - 2 ** -23                                               # the peak itself
    take = d / "audio.wav"
    sf.write(str(take), np.round(y * 2 ** 23).astype("int32") << 8, 48000, subtype="PCM_24")
    x = flac24(take)[0]

    r, out, calls = split(take, "eight", "eight", "drums=kit")
    check("eight with the kit: five models, each given 44.1 kHz and told so", len(calls) == 5 and all(c["file_rate"] == c["sample_rate"] == 44100 for c in calls), calls)
    check("  floats to every model but UVR's, which reads whole numbers", [c["subtype"] for c in calls] == ["FLOAT", "FLOAT", "FLOAT", "PCM_32", "FLOAT"], [c["subtype"] for c in calls])
    check("  written by soundfile, nothing brought to 0.9", all(c["use_soundfile"] and c["output_format"] == "WAV" and c["level"] is None for c in calls) and calls[0]["peak"] > 0.99, calls[0])
    check("  the job says the rate", r["model_rate"] == 44100 and all(s["rate"] == 48000 for s in r["stems"]), r)
    check("  every stem 24-bit FLAC at the take's rate, as long as the take to the sample",
          all((i.samplerate, i.frames, i.subtype, i.format) == (48000, n, "PCM_24", "FLAC") for i in (sf.info(str(out / s["file"])) for s in r["stems"])))
    v, b = flac24(out / "vocals.flac")[0], flac24(out / "instrumental.flac")[0]
    check("  voice and instrumental add up to the take, to the bit", np.array_equal(v + b, x), int(np.abs(v + b - x).max()))
    mid = slice(4000, 96000)
    f = lambda z, hz: 2 * abs(np.exp(-2j * np.pi * hz * t[mid]) @ (z[mid, 0] * np.hanning(92000))) / np.hanning(92000).sum() / 2 ** 23   # noqa: E731
    ph = lambda z, hz: np.angle(np.exp(-2j * np.pi * hz * t[mid]) @ (z[mid, 0] * np.hanning(92000)))   # noqa: E731
    check("  a tone comes back at its level", abs(f(v, 997) - 0.15) < 1e-4 and abs(f(v, 3001) - 0.0875) < 1e-4, (f(v, 997), f(v, 3001)))
    late = [(ph(v, hz) - ph(x, hz)) / (2 * np.pi * hz) * 48000 for hz in (997, 3001)]
    check("  and not a hundredth of a sample late", all(abs(q) < 0.01 for q in late), late)
    check("  the top above the models' reach stays in the instrumental, whole", f(v, 23000) < 1e-5 and abs(f(b, 23000) - f(x, 23000)) < 1e-5, (f(v, 23000), f(b, 23000), f(x, 23000)))
    check("  and of the band in Other, past the winds' step too", abs(f(flac24(out / "other.flac")[0], 23000) - f(x, 23000)) < 1e-4 and f(flac24(out / "drums.flac")[0], 23000) < 1e-5,
          f(flac24(out / "other.flac")[0], 23000))
    check("  the work folder gone", not (out / ".work").exists())

    r, out, calls = split(take, "vocals", "leap", "voice=leapxe")
    check("Leap Xe: two models, 44.1 kHz each; the instrumental keeps the top", len(calls) == 2 and all(c["file_rate"] == 44100 for c in calls)
          and abs(f(flac24(out / "instrumental.flac")[0], 23000) - f(x, 23000)) < 1e-4, calls)
    r, out, calls = split(take, "vocals", "fast", LAB_SPLIT_OVERLAP="2")
    check("two windows on the processor, as before", calls[0]["more"]["mdxc_params"]["overlap"] == 2 and calls[0]["file_rate"] == 44100)

    at44 = d / "at44.wav"
    sf.write(str(at44), y[:, :1], 44100, subtype="PCM_24")
    r, out, calls = split(at44, "vocals", "at44")
    v, b = flac24(out / "vocals.flac"), flac24(out / "instrumental.flac")
    check("a mono file at 44.1 kHz: no resampling, two channels out, the sum true", calls[0]["frames"] == n and v[1] == 44100 and v[0].shape == (n, 2) and np.array_equal(v[0] + b[0], np.repeat(flac24(at44)[0], 2, 1)))

    loud = d / "loud.wav"                                                    # the voice against the take at its peak: the instrumental alone would pass full scale
    z = np.tile([[1 - 2 ** -23], [-1.0]], (24000, 2)).repeat(24, 0)[:48000]
    sf.write(str(loud), np.round(z * 2 ** 23).astype("int64").clip(-2 ** 23, 2 ** 23 - 1).astype("int32") << 8, 48000, subtype="PCM_24")
    r, out, calls = split(loud, "vocals", "loud")
    check("a take at full scale throughout: the sum still true", np.array_equal(flac24(out / "vocals.flac")[0] + flac24(out / "instrumental.flac")[0], flac24(loud)[0]))

    r, out, calls = split(take, "eight", "old", LAB_SPLIT_RATE="take")
    check("LAB_SPLIT_RATE=take: the take's own file and rate to the Roformers, 44.1 to the winds, the levels audio-separator's", [c["sample_rate"] for c in calls] == [48000, 48000, 48000, 44100]
          and calls[0]["file_rate"] == 48000 and calls[0]["frames"] == n and all(c["level"] == 0.9 for c in calls) and r["model_rate"] == 48000, calls)

import stem_engines as se   # noqa: E402
os.environ.pop("LAB_SPLIT_RATE", None)
check("split_rate: 44100 whatever the take's", se.split_rate(48000) == 44100 and se.split_rate(44100) == 44100)
os.environ["LAB_SPLIT_RATE"] = "take"
check("  and the take's own where it is asked", se.split_rate(48000) == 48000)
c = (LAB / "trainer" / "cache.py").read_text(encoding="utf-8")
check("the trainer's separation asks the same", "rate = stem_engines.split_rate(SAMPLE_RATE)" in c and "sample_rate=rate" in c and "sample_rate=SAMPLE_RATE" not in c)
import paths   # noqa: E402
real = Path(os.environ.get("STUDIO_SEPARATION") or LAB.parent / paths.REFINER_SEPARATION)
told = {p.name: re.search(r"^\s*sample_rate:\s*(\d+)", p.read_text(encoding="utf-8"), re.M) for p in real.rglob("*.yaml")}
told = {k: int(m[1]) for k, m in told.items() if m}
check(f"what the {len(told)} models here with a rate in their yaml learned at", all(v == se.MODEL_RATE for v in told.values()), told)
print(f"\n{ok} passed, {bad} failed")
sys.exit(bool(bad))
