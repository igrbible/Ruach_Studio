"""Split one take into stems on Forge (HERESY 1021). Runs in the Studio's .venv (torch + audio-separator).

  vocals   BS-Roformer ep317 (SDR 12.97 on vocals; models/refiner/separation/roformer):
           vocals.flac + instrumental.flac
  four     the same, then htdemucs_ft (models/refiner/separation/demucs) on the instrumental:
           + drums.flac, bass.flac, other.flac
  six      HERESY 1462: the same voice, then BS-Roformer-SW (jarredou, models/refiner/separation/roformer) on the instrumental:
           + drums.flac, bass.flac, guitar.flac, piano.flac, other.flac
  eight    HERESY 1463: six, with the voice in two by becruily's karaoke Mel-Roformer (lead_vocal.flac, backing_vocals.flac; 1477:
           vocals.flac stays beside them, the whole voice) and the winds out of the rest by UVR's 17_HP-Wind_Inst (models/refiner/separation/vr): + winds.flac
  Each stem keeps a plain file name and carries a proper title (Lead Vocal, Backing Vocals, Drums…) for the tree and the DAW.

HERESY 3085 (Viktor 28.11.2026: «давай заберём все сепараторы, которых у нас нет, в ноду стеммера Огранщика»; «чтобы в ноде Огранщика стеммера юзер
смог выбрать подходящий для него движок»): the fourth argument picks the engine of each stage where there is a choice; left out, each is the one above, the same
commands and the same files as before:
  voice    ep317   BS-Roformer ep317 (viperx): the voice, and the instrumental beside it
           leapxe  BS-Roformer-Leap Xe (pcunwa): two models over the take, the voice from the vocal one and the instrumental from the
                   instrumental one, each its own prediction (neither is the mix less the other), as HOT-Step's front door runs them
  band     sw      (six, eight) BS-Roformer-SW (jarredou) on the instrumental
           6s      (six, eight) HTDemucs 6s (Meta, MIT) on the instrumental: drums, bass, guitar, piano, other (its voice unused)
  lead     becruily  (eight) becruily's karaoke Mel-Roformer on the voice
           aufr33    (eight) the karaoke Mel-Band Roformer of aufr33 and viperx (SDR 10.20) on the voice
  drums    none    no drum kit
           kit     (four, six, eight) MDX23C DrumSep (aufr33, jarredou) on drums.flac: kick, snare, toms, hihat, ride, crash beside it;
                   drums.flac stays, titled Drums (whole), as the voice stays beside its lead and backing
The weights audio-separator's own list does not hold (Leap Xe) are read by it all the same, from their own config (OWN below). Every weight a
split needs is looked for before the first model loads: nothing is downloaded here.

    stems_job.py AUDIO OUTDIR vocals|four|six|eight [voice=ep317|leapxe,band=sw|6s,lead=becruily|aufr33,drums=none|kit]

(lab/stem_engines.py holds the list; a stage the mode does not run is not read.)

HERESY 3542: every one of these models learned at 44.1 kHz (each one's own yaml says so; HTDemucs' weights too) and audio-separator does not bring a
sound to a model's rate by itself: it reads the file at the rate it is told. It was told the take's 48 kHz, so a model saw every frequency 8 % too low
and its windows 8 % too short. Now each model is given 44.1 kHz (soxr VHQ) and what it says goes back to the take's rate, at the take's length to the
sample. The instrumental is the take less the voice, at the take's own rate: the two add up to the take to the last of its 24 bits, and what lies above
the models' reach (22 kHz) stays in it; of the band it goes to Other. The work files are 32-bit floats and nothing is scaled: before, audio-separator
brought a take whose peak passed 0.9 down to 0.9 (its stems up to 0.9 dB quieter than it) and wrote 16 bits. LAB_SPLIT_RATE=take: the old way, whole.

FLAC 24-bit at the take's own rate, into OUTDIR. The weights are used where they lie;
nothing is downloaded. Prints one line of JSON: the stems, their models, the rate the models were given and the time.

"""
import json, math, os, shutil, sys, time
from pathlib import Path

audio, outdir, mode = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
KIT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KIT / "lab"))
import paths  # noqa: E402   HERESY 2330: where the weights live
import stem_engines  # noqa: E402   HERESY 3085: the engines of each stage, one list with the lab's
# HERESY 3085: each stage's engine, the first of each where none is said; a word not known stops the split before anything is read
try:
    said = stem_engines.parse(sys.argv[4] if len(sys.argv) > 4 else "", mode)
except ValueError as e:
    raise SystemExit(str(e))
eng = dict({k: v[0] for k, v in stem_engines.ENGINES.items()}, **said)
# the weights live in the Kit (hard links to Maestro Studio's and UVR's copies, no download)
ROFORMER_DIR = os.environ.get("LAB_ROFORMER_DIR", str(paths.at(paths.REFINER_SEPARATION, KIT) / "roformer"))
ROFORMER = "model_bs_roformer_ep_317_sdr_12.9755.ckpt"
DEMUCS_DIR = os.environ.get("LAB_DEMUCS_DIR", str(paths.at(paths.REFINER_SEPARATION, KIT) / "demucs"))
DEMUCS = "htdemucs_ft.yaml"
SIX = "BS-Roformer-SW.ckpt"                         # HERESY 1462: bass, drums, other, vocals, guitar, piano (its voice unused)
KARAOKE = "mel_band_roformer_karaoke_becruily.ckpt"   # HERESY 1463: Vocals (the lead) and Instrumental (on a vocal stem: the backing)
VR_DIR = os.environ.get("LAB_VR_DIR", str(paths.at(paths.REFINER_SEPARATION, KIT) / "vr"))
WIND = "17_HP-Wind_Inst-UVR.pth"                    # HERESY 1463: Woodwinds and No Woodwinds
# HERESY 3085: the other engines of the node, each where its kind lies (models/refiner/separation/<kind>)
LEAP_DIR = os.environ.get("LAB_LEAP_DIR", str(Path(ROFORMER_DIR) / "Xe"))   # pcunwa/BS-Roformer-Leap's Xe/, as its author lays it out
LEAP_VOC, LEAP_INST = "bs_leap_xe_voc.ckpt", "bs_leap_xe_inst.ckpt"   # target vocals; target other (the instrumental)
KARAOKE_AUFR33 = "mel_band_roformer_karaoke_aufr33_viperx_sdr_10.1956.ckpt"   # Vocals (the lead) and Instrumental (on a vocal stem: the backing)
DEMUCS6 = "htdemucs_6s.yaml"                        # drums, bass, other, vocals, guitar, piano
MDXC_DIR = os.environ.get("LAB_MDXC_DIR", str(paths.at(paths.REFINER_SEPARATION, KIT) / "mdxc"))
DRUMSEP = "MDX23C-DrumSep-aufr33-jarredou.ckpt"      # kick, snare, toms, hh, ride, crash
KIT_PIECES = (("kick", "kick", "Kick"), ("snare", "snare", "Snare"), ("toms", "toms", "Toms"), ("hh", "hihat", "Hi-Hat"), ("ride", "ride", "Ride"),
              ("crash", "crash", "Crash"))           # the model's word, the file's name, its title
# weights audio-separator's list does not hold, read by it as MDXC Roformers from their own config beside them
OWN = {LEAP_VOC: ("leap_xe_config_voc.yaml", "BS-Roformer-Leap Xe (vocals) by pcunwa"),
       LEAP_INST: ("leap_xe_config_inst.yaml", "BS-Roformer-Leap Xe (instrumental) by pcunwa")}
TITLES = {"vocals": "Vocals", "instrumental": "Instrumental", "drums": "Drums", "bass": "Bass", "other": "Other", "guitar": "Guitar",
          "piano": "Piano", "lead_vocal": "Lead Vocal", "backing_vocals": "Backing Vocals", "winds": "Winds"}
TITLES.update({f: t for _w, f, t in KIT_PIECES})

import soundfile as sf
stem_engines.without_diffq()
from audio_separator.separator import Separator  # noqa: E402

# HERESY 2984 (a tester's Windows, 24.11.2026: the stems' models fetched, the split itself refused): with no ffmpeg on this machine (the
# Windows build carries none) audio-separator will not start, though only its default writer, pydub, needs it. Then soundfile writes
# its work files, as WAV (any of the take's sample formats), and keep() writes the stems as always. With ffmpeg here nothing changes.
NO_FFMPEG = shutil.which("ffmpeg") is None
MODEL_RATE = stem_engines.MODEL_RATE                # HERESY 3542: the rate each of these models learned at
OLD_WAY = stem_engines.split_rate(0) == 0           # LAB_SPLIT_RATE=take: the take's own rate to the models, as until 3542
if NO_FFMPEG:
    Separator.check_ffmpeg_installed = lambda self: None
WRITER = {"output_format": "WAV", "use_soundfile": True} if NO_FFMPEG or not OLD_WAY else {"output_format": "FLAC"}   # HERESY 3542: floats, not pydub's 16 bits


class OwnSeparator(Separator):
    """HERESY 3085: audio-separator as it is, but for OWN's weights, which its list does not name: they lie here with their config, and are
    loaded through its own MDXC Roformer path (torch.load reads weights only on this torch, as for every Roformer of the list)"""
    def download_model_files(self, model_filename):
        if model_filename not in OWN:
            return super().download_model_files(model_filename)
        config, friendly = OWN[model_filename]
        self.model_is_uvr_vip = False
        self.model_friendly_name = friendly
        return model_filename, "MDXC", friendly, os.path.join(self.model_file_dir, model_filename), config


# the weights this split reads, by their folder: every one looked for before the first loads (the list's would else be downloaded mid-split)
NEED = [(ROFORMER_DIR, ROFORMER)] if eng["voice"] == "ep317" else [(LEAP_DIR, LEAP_VOC), (LEAP_DIR, OWN[LEAP_VOC][0]),
                                                                    (LEAP_DIR, LEAP_INST), (LEAP_DIR, OWN[LEAP_INST][0])]
if mode == "four":
    NEED.append((DEMUCS_DIR, DEMUCS))
if mode in ("six", "eight"):
    NEED += [(ROFORMER_DIR, SIX)] if eng["band"] == "sw" else [(DEMUCS_DIR, DEMUCS6), (DEMUCS_DIR, "5c90dfd2-34c22ccb.th")]
if mode == "eight":
    NEED += [(ROFORMER_DIR, KARAOKE if eng["lead"] == "becruily" else KARAOKE_AUFR33), (VR_DIR, WIND)]
if mode != "vocals" and eng["drums"] == "kit":
    NEED.append((MDXC_DIR, DRUMSEP))
for d_, f_ in NEED:
    if not (Path(d_) / f_).is_file():
        raise SystemExit(f"the model {f_} is not in {d_}")

t0 = time.time()
outdir.mkdir(parents=True, exist_ok=True)
work = outdir / ".work"
shutil.rmtree(work, ignore_errors=True)
work.mkdir()
rate = sf.info(str(audio)).samplerate
frames = sf.info(str(audio)).frames                 # HERESY 1463: every stem as long as what was split


# HERESY 2677: a split on the processor (a voice over a backing, when no card can take it) asks the Roformers for fewer overlapping
# windows (LAB_SPLIT_OVERLAP=2: half of ep317's four, half the time); unset, each model's own, as before
OVERLAP = int(os.environ.get("LAB_SPLIT_OVERLAP") or 0)


def resampled(x, a, b, n):
    """HERESY 3542: X at rate A brought to rate B, N samples long (soxr's filter is linear in phase and gives its delay back: nothing moves)"""
    import numpy as np
    import soxr
    y = x if a == b else soxr.resample(x, a, b, quality="VHQ")
    return y[:n] if len(y) >= n else np.pad(y, ((0, n - len(y)), (0, 0)))


def read(path):
    """a sound as the models take it: two channels of float32 (24 bits fit whole)"""
    import numpy as np
    x, sr = sf.read(str(path), dtype="float32", always_2d=True)
    return (np.repeat(x, 2, axis=1) if x.shape[1] == 1 else x[:, :2]), sr


def for_model(source, model_dir):
    """HERESY 3542: SOURCE at the models' rate, in the work folder. Floats, so nothing is cut; UVR's VR reader knows whole numbers only"""
    x, sr = read(source)
    f = work / f"{Path(source).stem}-{MODEL_RATE}.wav"
    sf.write(str(f), resampled(x, sr, MODEL_RATE, math.ceil(len(x) * MODEL_RATE / sr)), MODEL_RATE, subtype="PCM_32" if model_dir == VR_DIR else "FLOAT")
    return f


def above(x):
    """HERESY 3542: what of X (at the take's rate) no model hears, the top above their 22 kHz"""
    if rate <= MODEL_RATE:
        return 0.0
    return x - resampled(resampled(x, rate, MODEL_RATE, math.ceil(len(x) * MODEL_RATE / rate)), MODEL_RATE, rate, len(x))


def write24(y, name):
    """Y, whole numbers of 24 bits, as NAME.flac, to the bit"""
    sf.write(str(outdir / f"{name}.flac"), y.astype("int32") << 8, rate, subtype="PCM_24")
    return {"name": name, "title": TITLES.get(name, name.replace("_", " ").title()), "file": f"{name}.flac", "seconds": round(len(y) / rate, 2), "rate": rate}


def two(files):
    """HERESY 3542: the voice the model heard and the take less it, at the take's rate: their sum is the take to the bit. Where one alone would pass
    full scale (the take at its peak, the voice against it) the few samples over go to the other"""
    import numpy as np
    x, q = whole.astype("float64"), 2 ** 23
    v, sr = read(pick(files, "Vocals"))
    take, voice = np.round(x * q), np.round(resampled(v, sr, rate, frames).astype("float64") * q)
    band_ = np.clip(take - voice, -q, q - 1)
    return [write24(np.clip(take - band_, -q, q - 1), "vocals"), write24(band_, "instrumental")]


def run(model_dir, model, source, sr=None):        # HERESY 1463: sr, a model's own rate (UVR's VR models: 44.1 kHz)
    if not OLD_WAY:                                 # HERESY 3542: every model at its own rate, and no level touched
        source, sr = for_model(source, model_dir), MODEL_RATE
    more = {"mdxc_params": {"segment_size": 256, "override_model_segment_size": False, "batch_size": None, "overlap": OVERLAP, "pitch_shift": 0}} if OVERLAP else {}
    sep = OwnSeparator(model_file_dir=model_dir, output_dir=str(work), sample_rate=sr or rate, log_level=30, **WRITER, **more)
    if not OLD_WAY:
        sep.normalization_threshold = math.inf      # the model takes it over when it loads (the constructor refuses more than 1)
    sep.load_model(model_filename=model)
    stem_engines.own_windows(sep, OVERLAP)          # HERESY 3592: a Mac's older audio-separator
    return [Path(work / Path(f).name) if not Path(f).is_absolute() else Path(f) for f in sep.separate(str(source))]


def pick(files, word):
    for f in files:
        if "(" + word.lower() + ")" in f.name.lower():
            return f
    raise RuntimeError(f"no {word} stem among {[f.name for f in files]}")


def band(stems, models):
    """the instrumental in drums, bass, guitar, piano and other: BS-Roformer-SW, or HTDemucs 6s (HERESY 3085); the voice either hears is unused"""
    if eng["band"] == "sw":
        second, used = run(ROFORMER_DIR, SIX, outdir / "instrumental.flac"), SIX
    else:
        second, used = run(DEMUCS_DIR, DEMUCS6, outdir / "instrumental.flac"), DEMUCS6
    models.append(used)
    for word in ("Drums", "Bass", "Guitar", "Piano", "Other"):
        stems.append(keep(pick(second, word), word.lower(), outdir / "instrumental.flac" if word == "Other" else None))


def keep(src, name, rest_of=None):
    """a stem as the model gave it, at the take's rate and length. REST_OF (HERESY 3542): what was split, when this stem is what remains of it: it takes
    what lies above the models' reach"""
    if not OLD_WAY:
        import numpy as np
        y, sr = read(src)
        y = resampled(y, sr, rate, frames).astype("float64") + (above(read(rest_of)[0].astype("float64")) if rest_of else 0.0)
        return write24(np.clip(np.round(y * 2 ** 23), -2 ** 23, 2 ** 23 - 1), name)
    data, sr = sf.read(str(src), dtype="float32", always_2d=True)
    if sr != rate:                                   # HERESY 1463: back to the take's rate and length
        import numpy as np
        from scipy.signal import resample_poly
        g = math.gcd(rate, sr)
        data = resample_poly(data, rate // g, sr // g, axis=0).astype("float32")
        data = data[:frames] if len(data) >= frames else np.pad(data, ((0, frames - len(data)), (0, 0)))
        sr = rate
    sf.write(str(outdir / f"{name}.flac"), data, sr, subtype="PCM_24")
    return {"name": name, "title": TITLES.get(name, name.replace("_", " ").title()), "file": f"{name}.flac", "seconds": round(len(data) / sr, 2), "rate": sr}


if eng["voice"] == "ep317":
    stems, models = [], [ROFORMER]
    whole = None if OLD_WAY else read(audio)[0]      # HERESY 3542: read before the split, which can take hours on a processor
    first = run(ROFORMER_DIR, ROFORMER, audio)
    if OLD_WAY:
        stems.append(keep(pick(first, "Vocals"), "vocals"))
        stems.append(keep(pick(first, "Instrumental"), "instrumental"))
    else:
        stems += two(first)
else:                                                # HERESY 3085: Leap Xe, each side its own model's prediction over the take
    stems, models = [], [LEAP_VOC, LEAP_INST]
    stems.append(keep(pick(run(LEAP_DIR, LEAP_VOC, audio), "Vocals"), "vocals"))
    stems.append(keep(pick(run(LEAP_DIR, LEAP_INST, audio), "Other"), "instrumental", audio))
if mode == "four":
    second = run(DEMUCS_DIR, DEMUCS, outdir / "instrumental.flac")
    models.append(DEMUCS)
    for word in ("Drums", "Bass", "Other"):
        stems.append(keep(pick(second, word), word.lower(), outdir / "instrumental.flac" if word == "Other" else None))
if mode == "eight":
    lead_model = KARAOKE if eng["lead"] == "becruily" else KARAOKE_AUFR33   # HERESY 3085
    lead = run(ROFORMER_DIR, lead_model, outdir / "vocals.flac")
    models.append(lead_model)
    stems.append(keep(pick(lead, "Vocals"), "lead_vocal"))
    stems.append(keep(pick(lead, "Instrumental"), "backing_vocals"))
    for s in stems:                                  # HERESY 1477: the whole voice stays beside its two parts (the Remaster and
        if s["name"] == "vocals":                    # the DAW take the parts and leave it out; a cleaning can take it whole)
            s["title"] = "Vocals (whole)"
    band(stems, models)
    third = run(VR_DIR, WIND, outdir / "other.flac", sr=44100)
    models.append(WIND)
    winds = keep(pick(third, "Woodwinds"), "winds")
    rest = keep(pick(third, "No Woodwinds"), "other", outdir / "other.flac")   # the rest without them, in other.flac's place
    stems = [s for s in stems if s["name"] != "other"] + [winds, rest]
if mode == "six":
    band(stems, models)
if mode != "vocals" and eng["drums"] == "kit":     # HERESY 3085: the kit out of the drums, each piece beside them, the whole drums kept
    kit = run(MDXC_DIR, DRUMSEP, outdir / "drums.flac")
    models.append(DRUMSEP)
    for s in stems:
        if s["name"] == "drums":
            s["title"] = "Drums (whole)"
    for word, name, _title in KIT_PIECES:
        stems.append(keep(pick(kit, word), name))
shutil.rmtree(work, ignore_errors=True)
out = {"stems": stems, "models": models, "mode": mode, "model_rate": rate if OLD_WAY else MODEL_RATE, "took": round(time.time() - t0, 1)}
if said:                                             # HERESY 3085: the engines away from the old ones (none said: the line as before)
    out["engines"] = said
print(json.dumps(out))
