"""Upscale one take (or a file made from it) with UniverSR on Forge, HERESY 1024.

UniverSR (ICASSP 2026, MIT, vendor/UniverSR): vocoder-free flow matching in the complex STFT
domain, trained on speech, music and effects. It takes audio band-limited to 8/12/16/24 kHz
and draws everything above anew, at 48 kHz. Viktor's four modes are how deep it redraws:

    subtle   from 24 kHz input: everything above 12 kHz is new
    normal   from 16 kHz: above 8 kHz
    high     from 12 kHz: above 6 kHz
    extreme  from  8 kHz: above 4 kHz

Measured on 30 s of a take (subtle): below 12 kHz unchanged to 0.1 dB, 16–20 kHz -3 dB,
20–24 kHz +7.5 dB — a different top, not a louder one. The model also touches the low band
slightly (whole-signal SNR 28.8 dB), so by default the result keeps the original below the
cutoff sample for sample and takes only the new top, joined by a smooth crossover.

Stereo is done channel by channel (the model takes mono). The take is cut into chunks with
an overlap and joined by equal-power crossfades; each variant is one noise seed.

    upscale_job.py AUDIO OUTDIR MODE SEEDS [keep|all] [CEILING_DB]
    SEEDS: comma separated, one file per seed. CEILING_DB (HERESY 1169, the chain's upscale after the remaster): the true
    peak the result may reach, in dBTP, the remaster's own; a louder top is met by turning the whole file down. Prints one
    line of JSON.
"""
import json, math, os, sys, time
from pathlib import Path

import numpy as np
import soundfile as sf
import torch
import torchaudio

audio, outdir, mode = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
seeds = [int(s) for s in sys.argv[4].split(",") if s.strip()]
keep_low = (sys.argv[5] if len(sys.argv) > 5 else "keep") == "keep"
ceiling = float(sys.argv[6]) if len(sys.argv) > 6 else None
INPUT = {"subtle": 24000, "normal": 16000, "high": 12000, "extreme": 8000}[mode]
CUT = INPUT / 2                      # what lies above is drawn anew
CHUNK, OVERLAP = 20.0, 1.0           # seconds; 20 s keeps the peak near 10 GB on a 3090
if os.environ.get("UPSCALE_CHUNK_S"):   # HERESY 3533: shorter pieces for a smaller card (lab/card_needs.py picks them by the card's size)
    CHUNK = min(20.0, max(4.0, float(os.environ["UPSCALE_CHUNK_S"])))

try:
    from universr import UniverSR  # noqa: E402
except ImportError:                # HERESY 2986: Windows has no «pip install -e» of it (launcher/setup_win.py): its code where Engine → Models put it
    sys.path.append(str(Path(__file__).resolve().parent.parent / "vendor" / "UniverSR"))
    from universr import UniverSR  # noqa: E402

t0 = time.time()
outdir.mkdir(parents=True, exist_ok=True)
x, sr = sf.read(str(audio), dtype="float32", always_2d=True)
if sr != 48000:
    x = torchaudio.functional.resample(torch.from_numpy(x.T.copy()), sr, 48000).numpy().T
    sr = 48000
n = len(x)
# HERESY 1445: the Studio's own UniverSR (fetched from goldhub/Ruach_Studio_Models_v2); 1799 (Viktor 26.10.2026: «удаление .cache и hf_cache
# никогда не должно сломать ни одного из пайплайнов Студии»): never from a cache; an install without it fetches it first, through
# models/.incoming into the folder the Studio reads (2646b: the repo keeps 2.0.6's layout, as upbundle_job's FlashSR, 2330)
STUDIO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import paths  # noqa: E402  (HERESY 2330: the weights in one tree; 2646: back after 2.0.3 took this name)
OWN = paths.at(paths.REFINER_UNIVERSR, STUDIO)
OWN_REPO = "goldhub/Ruach_Studio_Models_v2"
FILES = ("config.yaml", "pytorch_model.bin")


def pin(repo):
    """The studio's pinned revision of a repository (heresy/hf-revisions.txt), «main» without one."""
    try:
        for line in (STUDIO / "heresy" / "hf-revisions.txt").read_text(encoding="utf-8").splitlines():
            parts = line.split()
            if len(parts) >= 2 and parts[0] == repo:
                return parts[1]
    except OSError:
        pass
    return "main"


def own_universr():
    """The UniverSR folder with both its files: the Studio's copy at its pin, else woongzip1's at his, each into the folder it is read from."""
    if all((OWN / f).is_file() and (OWN / f).stat().st_size > 0 for f in FILES):
        return OWN
    from huggingface_hub import hf_hub_download
    try:
        for f in FILES:
            got = hf_hub_download(OWN_REPO, "universr/" + f, revision=pin(OWN_REPO), local_dir=str(paths.at(paths.INCOMING, STUDIO)))  # paths: repo
            OWN.mkdir(parents=True, exist_ok=True)
            os.replace(got, OWN / f)                     # 2646b: where the Studio reads it, never the Studio's root
    except Exception as e:  # noqa: BLE001 - offline, a pin before 1445: the author's copy is the same bytes
        print(f"UniverSR: the studio's copy did not come ({type(e).__name__}: {e}); from its author", file=sys.stderr)
        for f in FILES:
            hf_hub_download("woongzip1/universr-audio", f, revision=pin("woongzip1/universr-audio"), local_dir=str(OWN))
    return OWN


# HERESY 2984: on the processor where torch sees no card (a machine without one; the CPU wheels a card below compute 7.5 is given, 2686)
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"   # HERESY 2986: and the answer says which, so the manifest names no card it did not use
model = UniverSR.from_pretrained(str(own_universr()), device=DEVICE)
load_s = time.time() - t0


def render(channel, seed):
    """One channel, chunk by chunk, joined by equal-power crossfades."""
    step, ov = int((CHUNK - OVERLAP) * sr), int(OVERLAP * sr)
    out = np.zeros(n, np.float64)
    fade_in = np.sin(np.linspace(0, math.pi / 2, ov)) ** 2
    start = 0
    while start < n:
        end = min(n, start + int(CHUNK * sr))
        piece = torch.from_numpy(channel[start:end].copy())
        low = torchaudio.functional.resample(piece, sr, INPUT)
        y = model.enhance(low, input_sr=INPUT, seed=seed).reshape(-1).float().cpu().numpy()
        y = np.pad(y, (0, max(0, (end - start) - len(y))))[: end - start]
        if start > 0:                              # cross-fade the overlap with what is there
            k = min(ov, end - start)
            y[:k] = out[start:start + k] * (1 - fade_in[:k]) + y[:k] * fade_in[:k]
        out[start:end] = y
        if end == n:
            break
        start += step
    return out


def crossover(original, new):
    """The original below the cutoff, the new top above it: a raised-cosine crossover an
    octave-sixth wide in the spectrum, done once over the whole signal."""
    F = np.fft.rfftfreq(len(original), 1 / sr)
    lo, hi = CUT / 2 ** (1 / 6), CUT * 2 ** (1 / 6)
    g = np.clip((np.log2(np.maximum(F, 1)) - math.log2(lo)) / (math.log2(hi) - math.log2(lo)), 0, 1)
    g = 0.5 - 0.5 * np.cos(math.pi * g)                     # 0 below, 1 above
    return np.fft.irfft(np.fft.rfft(original) * (1 - g) + np.fft.rfft(new) * g, len(original))


def true_peak(sig):
    """The highest peak between the samples too, as a true-peak meter reads it: four times oversampled, in pieces of ten
    seconds with a margin on each side."""
    top, step, pad = 0.0, sr * 10, 256
    for c in range(sig.shape[1]):
        ch = torch.from_numpy(np.ascontiguousarray(sig[:, c], dtype=np.float32))
        for s0 in range(0, len(ch), step):
            a, b = max(0, s0 - pad), min(len(ch), s0 + step + pad)
            up = torchaudio.functional.resample(ch[a:b], sr, sr * 4)
            lo = (s0 - a) * 4
            top = max(top, float(up[lo:lo + min(step, len(ch) - s0) * 4].abs().max()))
    return top


files = []
for i, seed in enumerate(seeds):
    chans = []
    for c in range(x.shape[1]):
        y = render(x[:, c], seed)
        chans.append(crossover(x[:, c].astype(np.float64), y) if keep_low else y)
    out = np.stack(chans, 1)
    peak = float(np.abs(out).max())
    if peak > 0.999:                                         # never clip: scale the whole file down
        out *= 0.999 / peak
    held = {}
    if ceiling is not None:                                  # the remaster's true-peak ceiling holds after the new top
        tp, lim = true_peak(out), 10 ** (ceiling / 20)
        held = {"true_peak_db": round(20 * math.log10(max(tp, 1e-9)), 2), "turned_down_db": 0.0}
        if tp > lim:
            out *= lim / tp
            held["turned_down_db"] = round(20 * math.log10(lim / tp), 2)
    name = f"upscale-{mode}-{'AB'[i] if i < 2 else i + 1}"
    sf.write(str(outdir / f"{name}.flac"), out.astype(np.float32), sr, subtype="PCM_24")
    files.append({"name": f"{mode} · variant {'AB'[i] if i < 2 else i + 1}", "file": f"{name}.flac",
                  "seconds": round(n / sr, 2), "seed": seed, "peak": round(peak, 4), **held})
    torch.cuda.empty_cache()
print(json.dumps({"files": files, "mode": mode, "input_sr": INPUT, "cutoff_hz": CUT, "keep_low": keep_low, "ceiling_db": ceiling, "chunk_s": CHUNK,
                  "load_s": round(load_s, 1), "device": DEVICE, "took": round(time.time() - t0, 1)}))
