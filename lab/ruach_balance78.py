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

FLAC 24-bit at the take's own 48 kHz, into OUTDIR. The weights are used where they lie;
nothing is downloaded. Prints one line of JSON: the stems, their models and the time.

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
from audio_separator.separator import Separator

# HERESY 2984 (a tester's Windows, 24.11.2026: the stems' models fetched, the split itself refused): with no ffmpeg on this machine (the
# Windows build carries none) audio-separator will not start, though only its default writer, pydub, needs it. Then soundfile writes
# its work files, as WAV (any of the take's sample formats), and keep() writes the stems as always. With ffmpeg here nothing changes.
NO_FFMPEG = shutil.which("ffmpeg") is None
if NO_FFMPEG:
    Separator.check_ffmpeg_installed = lambda self: None
WRITER = {"output_format": "WAV", "use_soundfile": True} if NO_FFMPEG else {"output_format": "FLAC"}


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

work.mkdir()
rate = sf.info(str(audio)).samplerate
frames = sf.info(str(audio)).frames                 # HERESY 1463: every stem as long as what was split


# HERESY 2677: a split on the processor (a voice over a backing, when no card can take it) asks the Roformers for fewer overlapping
# windows (LAB_SPLIT_OVERLAP=2: half of ep317's four, half the time); unset, each model's own, as before
OVERLAP = int(os.environ.get("LAB_SPLIT_OVERLAP") or 0)


def run(model_dir, model, source, sr=None):        # HERESY 1463: sr, a model's own rate (UVR's VR models: 44.1 kHz)
    more = {"mdxc_params": {"segment_size": 256, "override_model_segment_size": False, "batch_size": None, "overlap": OVERLAP, "pitch_shift": 0}} if OVERLAP else {}
    sep = OwnSeparator(model_file_dir=model_dir, output_dir=str(work), sample_rate=sr or rate, log_level=30, **WRITER, **more)
    sep.load_model(model_filename=model)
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
        stems.append(keep(pick(second, word), word.lower()))


def keep(src, name):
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


"""Conservative post-master stem gain. No edits to the master or separation files."""
from pathlib import Path
import numpy as np
import soundfile as sf
import json

def runs(mask):
    edges=np.diff(np.r_[0,np.asarray(mask,dtype=int),0])
    return zip(np.flatnonzero(edges==1),np.flatnonzero(edges==-1))

def db(x):
    return 10*np.log10(np.maximum(x,1e-14))

def find_regions(p,voice):
    n=len(p['mix'])
    if abs(len(voice)-n)>5 or n<80 or not any(voice):return []
    v=np.ones(n,dtype=bool)
    v[:min(n,len(voice))]=voice[:n]
    def smooth(x):return db(np.convolve(x,np.ones(7)/7,'same'))
    mix=smooth(p['mix'])
    lead=smooth(p['lead'])
    rhythm=smooth(p['bass']+p['drums'])
    other=smooth(p['other'])
    ref=np.percentile(mix,90)
    eligible=(mix>ref-5)&(rhythm>mix-4)&(lead>mix-23)&(lead<mix-11)&(lead>other+3)
    result=[]
    for a,b in runs(~v):
        a,b=a+3,min(n-15,b-3)
        if b-a<32:continue
        # A nearby quieter rhythm must reveal the same instrument clearly.
        for start,end in runs(eligible[a:b]):
            start+=a;end+=a
            if end-start<19:continue
            local=np.arange(max(a,start-60),min(b,end+60))
            clear=(lead[local]>mix[local]-7)&(lead[local]>other[local]+4)&(mix[local]>ref-12)&(rhythm[local]<ref-6)
            if not any(j-i>=8 for i,j in runs(clear)):continue
            base=np.median(lead[local[clear]])
            current=np.median(lead[start:end])
            loss=base-current
            if loss<2.5:continue
            if np.median(mix[start:end]-lead[start:end])<12:continue
            if np.median(mix[start:end])-np.median(mix[local[clear]])<2:continue
            # Avoid following a fade down.
            if np.median(mix[start:start+7])-np.median(mix[end-7:end])>3:continue
            gain=float(np.clip(round(min(loss,4 if end-start<60 else 5)*2)/2,1.5,5))
            result.append((int(start),int(end),gain))
    return result

def rebalance(src,folder,spec):
    import scipy.signal as sig
    folder=Path(folder)
    target=spec['instrument']
    if target not in ('guitar','piano'):return []
    voice=spec['voice']
    info=sf.info(str(src))
    sr=info.samplerate
    if sr!=48000 or info.channels!=2 or info.duration>1200 or info.subtype not in ('PCM_16','PCM_24'):return []
    step=sr//10
    n=info.frames//step
    if abs(n-len(voice))>5:return []
    paths={'mix':src,'lead':folder/(target+'.flac'),'bass':folder/'bass.flac','drums':folder/'drums.flac','other':folder/'other.flac','second':folder/('guitar.flac' if target=='piano' else 'piano.flac')}
    powers={}
    for name,file in paths.items():
        with sf.SoundFile(str(file)) as f:
            if len(f)!=info.frames or f.channels!=2 or f.samplerate!=sr:return []
            blocks=[]
            for pos in range(0,n,100):
                x=f.read(min(n-pos,100)*step,dtype='float32')
                blocks.append(np.mean(x.reshape(-1,step,2)**2,axis=(1,2)))
            powers[name]=np.concatenate(blocks)
    powers['other']+=powers['second']
    regions=find_regions(powers,voice)
    if not regions:return []
    done=[]
    dst=folder/'balanced.flac'
    with sf.SoundFile(str(src)) as f,sf.SoundFile(str(paths['lead'])) as stem,sf.SoundFile(str(dst),'w',sr,2,subtype='PCM_24') as out:
        def copy_to(stop):
            while f.tell()<stop:out.write(f.read(min(sr*5,stop-f.tell()),dtype='int32'))
        for a,b,gain in regions:
            copy_to(a*step)
            length=(b-a)*step
            if length>60*sr:continue
            x=f.read(length)
            stem.seek(a*step)
            g=stem.read(length)
            if length>sr*60 or np.max(abs(x))>=.985 or not np.isfinite(g).all():
                out.write(x);continue
            # Reject incoherent signals and strong rhythmic bleed.
            corr=np.sum(x*g)/max(1e-12,np.sum(g*g))
            if not .25<corr<2.5:
                out.write(x);continue
            edge=min(sr*4//10,length//3)
            fade=np.sin(np.linspace(0,np.pi/2,edge))**2
            env=np.ones(length)
            env[:edge]=fade;env[-edge:]=fade[::-1]
            while gain>=1.5:
                y=x+g*(10**(gain*env[:,None]/20)-1)
                if np.max(abs(y))<.975 and np.max(abs(sig.resample_poly(y,4,1,axis=0)))<.995:break
                gain-=.5
            if gain<1.5:out.write(x);continue
            out.write(np.rint(y*8388608)/8388608)
            done.append([a/10,b/10,gain])
        copy_to(info.frames)
    if not done or sf.info(str(dst)).frames!=info.frames:return []
    return done


if __name__ == '__main__':
    spec78=json.loads((outdir/'plan.json').read_text())
    spec78['voice']=[int(v) for v in spec78['voice']]
    master=outdir/'instrumental.flac'
    result78=[]
    if eng['band']=='sw' and abs(frames/rate*10-len(spec78['voice']))<=5:
        band([],[])
        result78=rebalance(master,outdir,spec78)
    (outdir/'result.json').write_text(json.dumps(result78))
