"""HERESY 3150 · the AI detector (Viktor 01.12.2026: «FAD и SONICS… можно в Огранщика единой… нодой ИИ-детектора, и вынести её из Pro в паблик
код»; «ИИ-детектор — это скачанная модель в Огранщике»). Three readings of one take or file, each said with what it is and what it is not:

  verdict   the Soulless ensemble (Graeme Fulton, Prototypr/ai-music-classifier, MIT, commit 1dee983): SONICS SpecTTTra gamma-5s and beta-5s over
            every 5-s window, lofcz's vocoder fakeprint (lofcz/ai-music-detector, MIT, a 15 KB ONNX), the file's own tags; SONICS enters at full
            strength only when the fakeprint or a tag corroborates it, noisy-OR, then its calibration to the benchmarked 0.65. As the Studio's
            detector always ran it (until 2.1.0 a step of a private plugin): three 30-s stretches spread over the take, the take's P(AI) their
            mean, human under 0.5, «AI after finishing» from 0.5, «pure AI» from 0.8; for an AI verdict the nearest of the generators its
            version head knows (Suno v2 to v5.5, Udio: it knows no other).
  sonics    SONICS alone (Rahman et al., ICLR 2025; awsaf49/sonics, MIT code and weights): gamma-5s and beta-5s over every 5-s window of the
            whole take (hop 2.5 s, each window divided by its standard deviation, as the authors train), and alpha-120s (their best: F1 0.97
            on their test against 0.76–0.78 for the 5-s ones) at its own evaluation crop, the 120 s that start three quarters into the slack,
            and over the take in 120-s windows a minute apart. P(synthetic) per window; SONICS learned Suno and Udio of 2024 and says nothing
            sure about a generator it never heard.
  fad       the Fréchet Audio Distance of the take to real music: LAION-CLAP music (laion/larger_clap_music, Apache-2.0; the embedding Gui et
            al. found among the best correlated with perceived quality, ICASSP 2024, fadtk) over 10-s windows a second apart at 48 kHz, the
            take's frames against a reference's mean and covariance (per-song FAD, as fadtk computes it to find outliers). The reference: FMA-Pop
            (fadtk's 4,839 Free Music Archive tracks, the set its authors recommend for generative music) as statistics the Studio fetches, or
            the takes of the Library workspace «FAD reference» (real recordings the user imports there), its statistics made once and kept.
            Lower is nearer; a number to compare takes of one reference with each other, never an absolute grade, and never a verdict on origin.

None of them is a target: nothing in the Studio tunes a take to pass a detector. The weights come on first use from their authors at pinned
revisions, each file held to its SHA-256 (models/refiner/detector/), never shipped with the Studio.

    python3 lab/ai_detect.py AUDIO [AUDIO…] [--json] [--device cuda] [--no-fad] [--ref NPZ]
    python3 lab/ai_detect.py --fetch                       the weights now
    python3 lab/ai_detect.py --stats OUT.npz AUDIO…        a reference's statistics from real recordings"""
import hashlib
import json
import math
import os
import sys
import time
import urllib.request
from pathlib import Path

import numpy as np

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))
import paths  # noqa: E402
import take_audio  # noqa: E402   HERESY 3571

HOME = Path(os.environ.get("RUACH_DETECTOR_HOME") or paths.at(paths.REFINER) / "detector")   # the env: the checks' own copy
HF = "https://huggingface.co/"
SOUL = "https://raw.githubusercontent.com/Prototypr/ai-music-classifier/1dee98380fe72b17cdec9644ff3ea8b0e815ea4c/"
SONICS_REV = {"gamma-5s": "a349d427b681fa15e3d0e22d1708108322f967b1", "beta-5s": "fb311b279eabd9b80918874f085e3c1ad7e46f4a",
              "alpha-120s": "094b32a5545098a71c113f6ae9d5c55310564268"}
CLAP_REV = "a0b4534a14f58e20944452dff00a22a06ce629d1"
MIT_SONICS = "MIT (awsaf49/sonics: code and weights)"
MIT_SOUL = "MIT (Prototypr/ai-music-classifier; the fakeprint lofcz/ai-music-detector, MIT)"


def _sonics(name, cfg, cfg_sha, size, sha):
    base = f"{HF}awsaf49/sonics-spectttra-{name}/resolve/{SONICS_REV[name]}/"
    return [(f"sonics/{name}/config.json", cfg, cfg_sha, [base + "config.json"], MIT_SONICS),
            (f"sonics/{name}/pytorch_model.bin", size, sha, [base + "pytorch_model.bin"], MIT_SONICS)]


# every file the detector reads: where it lies under models/refiner/detector/, its bytes and SHA-256 as fetched on the Forge 02.12.2026, where it
# comes from, its licence as its authors state it (heresy/tools/weights_registry.py lists them as «fetched»)
WEIGHTS = {
    "gamma-5s": _sonics("gamma-5s", 1918, "754bc15b3f914afaf4e002e50bfaa5e81055c9fb0e2b76408e52fd88f09f7def",
                        69286474, "11c384cea651c56028d6f02e04aa467c2099cf1102687353fe4dd9504c4db868"),
    "beta-5s": _sonics("beta-5s", 1917, "b9b36c5b02fe8cb5a2a91f1430a04a9735166b5893628620238dc02330c29d48",
                       68536906, "9f212039c1fbfb2c668878159f1cdb5e98bd52904c23e1b0d9f22decb0719dfc"),
    "alpha-120s": _sonics("alpha-120s", 1923, "3d89514e687194691661af57a9df0077f60d46a92480ad91840375e8ba2315b9",
                          75315274, "082df7e387041b654315656efb891c07f831dcb01f9c047b74d33b2777a8373b"),
    "fakeprint": [("soulless/ai_music_detector.onnx", 14795, "af7a75c6ed457bc5b6941c8bc76aa06a66d48de40db944b761ed2bebfc0fbbd3",
                   [SOUL + "models/ai_music_detector.onnx"], MIT_SOUL)],   # paths: repo (the upstream repo's own layout)
    "version": [("soulless/version_head.npz", 34346, "016236e79a81f74bac82b8d2e1e9446c2cc12468f0e09725406b2353aea7b48a",
                 [SOUL + "models/version_head.npz"], MIT_SOUL),   # paths: repo
                ("soulless/version_head.json", 227, "324b9d853934bde0401168541749ae1b87c120281e2fef12a6cc47b13dee668e",
                 [SOUL + "models/version_head.json"], MIT_SOUL)],   # paths: repo
    "clap": [(f"clap/larger_clap_music/{f}", n, s, [f"{HF}laion/larger_clap_music/resolve/{CLAP_REV}/{f}"], "Apache-2.0 (LAION)") for f, n, s in (
        ("config.json", 628, "2d7722d338bb83ea8824272b1431f088954d3425d79eb3c2d39489478516dc03"),
        ("preprocessor_config.json", 541, "9739f58296aa6f9ac18008fd0150fb2649bc554985fbde86d0a4041c882ac753"),
        ("pytorch_model.bin", 776444665, "5c289311f4a030d768af7ffbfdecd01b008aa64824211899a4e59f4f9d154fd1"))],
}
# the default reference of the FAD: FMA-Pop's statistics under LAION-CLAP music, made on the Forge from the Free Music Archive (fadtk's track list,
# datasets/fma_pop_tracks.csv at microsoft/fadtk ec74b1f): fetched from the Studio's models when published there; until then, where it lies
REFERENCE = {"file": "reference/fma-pop-clap-laion-music.npz", "urls": []}
REF_WORKSPACE = "FAD reference"                     # the Library workspace whose takes are the user's own reference (and its sub-workspaces)


def _say(*a):
    print(*a, file=sys.stderr, flush=True)


def _sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(8 << 20), b""):
            h.update(b)
    return h.hexdigest()


def fetch(part):
    """The files of one part, each fetched once from its first address that answers and held to its SHA-256; a file of the right size that is
    there already is taken as it is (its sum read when it came). Returns the part's folder."""
    for rel, size, sha, urls, _lic in WEIGHTS[part]:
        dest = HOME / rel
        if dest.is_file() and dest.stat().st_size == size:
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = dest.with_name(dest.name + ".part")
        last = None
        for url in urls:
            try:
                _say(f"AI detector: fetching {rel} ({size / 1e6:.1f} MB) from {url.split('/resolve/')[0].split('/1dee')[0]}")
                with urllib.request.urlopen(url, timeout=120) as r, open(tmp, "wb") as f:
                    while True:
                        b = r.read(4 << 20)
                        if not b:
                            break
                        f.write(b)
                got = _sha(tmp)
                if got != sha or tmp.stat().st_size != size:
                    raise ValueError(f"{rel}: SHA-256 {got[:12]}… is not the pinned {sha[:12]}…")
                tmp.replace(dest)
                last = None
                break
            except (OSError, ValueError) as e:
                last = e
                tmp.unlink(missing_ok=True)
        if last is not None:
            raise RuntimeError(f"AI detector: {rel} could not be fetched ({last})")
    return HOME / WEIGHTS[part][0][0].rsplit("/", 1)[0]


# ── audio ──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
def read(path, sr, offset=0.0, duration=None):
    """mono float32 at sr: librosa's load, as the ensemble reads (soxr_hq)"""
    import librosa
    y, _ = librosa.load(str(path), sr=sr, mono=True, offset=offset, duration=duration)
    return np.ascontiguousarray(y, dtype=np.float32)


def seconds_of(path):
    import soundfile as sf
    try:
        i = sf.info(str(path))
        return i.frames / i.samplerate
    except Exception:                                  # noqa: BLE001: a format soundfile does not read (mp3 on an old libsndfile)
        import librosa
        return float(librosa.get_duration(path=str(path)))


class Detector:
    """the models, loaded once on a device; each part only when it is asked"""

    def __init__(self, device="cpu"):
        import torch
        self.torch = torch
        self.device = device
        self._sonics, self._long, self._lofcz, self._vhead, self._clap = None, None, None, None, None

    # ── SONICS ─────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
    def sonics(self):
        if self._sonics is None:
            import sonics_net
            self._sonics = [(n, sonics_net.load(fetch(n), self.device)) for n in ("gamma-5s", "beta-5s")]
        return self._sonics

    def long(self):
        if self._long is None:
            import sonics_net
            self._long = sonics_net.load(fetch("alpha-120s"), self.device)
        return self._long

    def windows(self, y16, win, hop):
        """windows of win samples hop apart over y16 (the tail covered), each divided by its own standard deviation (the authors' «std»)"""
        if len(y16) < win:
            y16 = np.pad(y16, (0, win - len(y16)))
        starts = list(range(0, len(y16) - win + 1, hop))
        if starts[-1] != len(y16) - win:
            starts.append(len(y16) - win)
        w = np.stack([y16[s:s + win] / max(float(np.std(y16[s:s + win])), 1e-6) for s in starts])
        return starts, w

    def probs(self, net, w, batch=16):
        t = self.torch
        out = []
        with t.no_grad():
            for i in range(0, len(w), batch):
                x = t.from_numpy(np.ascontiguousarray(w[i:i + batch])).float().to(self.device)
                out.append(t.sigmoid(net(x)).flatten().cpu().numpy())
        return np.concatenate(out).astype(float)

    # ── the ensemble's fakeprint and version head (Prototypr/ai-music-classifier app.py, MIT, as it runs) ──────────────────────────────────
    def lofcz(self, y, sr):
        if self._lofcz is None:
            import onnxruntime as ort
            import torchaudio
            sess = ort.InferenceSession(str(fetch("fakeprint") / "ai_music_detector.onnx"), providers=["CPUExecutionProvider"])
            fb = np.linspace(0, 16000 / 2, (8192 // 2) + 1)
            self._lofcz = (sess, sess.get_inputs()[0].name, sess.get_inputs()[0].shape[1],
                           torchaudio.transforms.Spectrogram(n_fft=8192, power=2, normalized=False), (fb >= 1000) & (fb <= 8000))
        import librosa
        from scipy.ndimage import minimum_filter1d
        sess, name, dim, stft, mask = self._lofcz
        t = self.torch
        y16 = librosa.resample(y, orig_sr=sr, target_sr=16000) if sr != 16000 else y
        spec = stft(t.from_numpy(np.ascontiguousarray(y16)).unsqueeze(0))
        mean = (10 * t.log10(t.clamp(spec, min=1e-10, max=1e6))).mean(dim=(0, 2)).numpy()
        fs = mean[mask]
        hull = np.clip(minimum_filter1d(fs, size=10, mode="nearest"), -45.0, None)
        residue = np.clip(np.clip(fs - hull, 0, None), 0, 5.0)
        fp = (residue / (float(residue.max()) + 1e-6)).astype(np.float32)
        if len(fp) != dim:
            fp = np.interp(np.linspace(0, 1, dim), np.linspace(0, 1, len(fp)), fp).astype(np.float32)
        return float(sess.run(None, {name: fp.reshape(1, -1)})[0][0, 0])

    def version(self, y, sr):
        """the open-set guess among the generators the head was trained on; «uncertain» under its threshold"""
        if self._vhead is None:
            d = fetch("version")
            p = np.load(d / "version_head.npz")
            meta = json.loads((d / "version_head.json").read_text(encoding="utf-8"))
            self._vhead = {k: p[k] for k in ("scaler_mean", "scaler_scale", "pca_mean", "pca_components", "lr_coef", "lr_intercept")}
            self._vhead.update(classes=list(meta["classes"]), threshold=float(meta["threshold"]))
        h = self._vhead
        x = version_features(y, sr)
        xp = ((x - h["scaler_mean"]) / h["scaler_scale"] - h["pca_mean"]) @ h["pca_components"].T
        logits = xp @ h["lr_coef"].T + h["lr_intercept"]
        e = np.exp(logits - logits.max())
        probs = e / e.sum()
        i = int(probs.argmax())
        pretty = [("Suno v" + c[6:].replace("_", ".")) if c.startswith("suno_v") else ("Udio" if c == "udio" else c) for c in h["classes"]]
        sure = float(probs[i]) >= h["threshold"]
        label = pretty[i] if sure else ("Suno (version uncertain)" if sum(float(probs[j]) for j, c in enumerate(h["classes"]) if c.startswith("suno_")) >= 0.85
                                        else "uncertain")
        return {"label": label, "top": pretty[i], "confidence": round(float(probs[i]), 4)}

    # ── CLAP ───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
    def clap(self):
        if self._clap is None:
            from transformers import ClapFeatureExtractor, ClapModel
            d = fetch("clap")
            model = ClapModel.from_pretrained(str(d)).eval().to(self.device)
            self._clap = (ClapFeatureExtractor.from_pretrained(str(d)), model)
        return self._clap

    def embed(self, path, hop=1.0, win=10.0, most=None):
        """LAION-CLAP music frames of a file: 10-s windows hop seconds apart at 48 kHz mono, [n, 512] float64 (the projection, unnormalised,
        as fadtk takes it); most: at most this many seconds of the file, from its middle"""
        fe, model = self.clap()
        sr = 48000
        total = seconds_of(path)
        off = max(0.0, (total - most) / 2) if most and total > most else 0.0
        y = read(path, sr, offset=off, duration=most if most and total > most else None)
        n, h = int(win * sr), int(hop * sr)
        if len(y) < n:
            y = np.pad(y, (0, n - len(y)))
        starts = list(range(0, len(y) - n + 1, h)) or [0]
        out = []
        t = self.torch
        with t.no_grad():
            for i in range(0, len(starts), 32):
                chunk = [y[s:s + n] for s in starts[i:i + 32]]
                f = fe(chunk, sampling_rate=sr, return_tensors="pt")
                e = model.get_audio_features(**{k: v.to(self.device) for k, v in f.items()})
                out.append((e.pooler_output if hasattr(e, "pooler_output") else e).float().cpu().numpy())
        return np.concatenate(out).astype(np.float64)


def version_features(y, sr):
    """Prototypr/ai-music-classifier version_features.py (MIT), as it is: a centred 30-s crop at 16 kHz, peak-normalised; log-mel and MFCC
    means and spreads, chroma, five shape descriptors (185 numbers)"""
    import librosa
    S = 16000
    if sr != S:
        y = librosa.resample(np.asarray(y, dtype=np.float32), orig_sr=sr, target_sr=S)
    n = 30 * S
    if len(y) >= n:
        y = y[(len(y) - n) // 2:(len(y) - n) // 2 + n]
    else:
        y = np.pad(y, (0, n - len(y)))
    y = (y / (float(np.max(np.abs(y))) or 1.0)).astype(np.float32)
    logmel = librosa.power_to_db(librosa.feature.melspectrogram(y=y, sr=S, n_mels=64, n_fft=2048, hop_length=512) + 1e-10)
    mfcc = librosa.feature.mfcc(y=y, sr=S, n_mfcc=20)
    chroma = librosa.feature.chroma_stft(y=y, sr=S).mean(axis=1)
    shape = np.array([float(librosa.feature.spectral_centroid(y=y, sr=S).mean()), float(librosa.feature.spectral_bandwidth(y=y, sr=S).mean()),
                      float(librosa.feature.spectral_rolloff(y=y, sr=S).mean()), float(librosa.feature.spectral_flatness(y=y).mean()),
                      float(librosa.feature.zero_crossing_rate(y).mean())], dtype=np.float32)
    feat = np.concatenate([logmel.mean(1), logmel.std(1), mfcc.mean(1), mfcc.std(1), chroma, shape]).astype(np.float32)
    return np.nan_to_num(feat, nan=0.0, posinf=0.0, neginf=0.0)


# ── the ensemble's verdict (Prototypr/ai-music-classifier app.py, its constants and rules as published) ────────────────────────────────────
TOP_K, LOFCZ_CORROB, LOFCZ_FLOOR, SOLO_MIN, SOLO_MAX, PIVOT, SLOPE = 3, 0.5, 0.75, 0.55, 0.95, 0.65, 9.0
GEN_TAGS = ("suno", "udio", "musicgen", "audioldm", "stable audio", "riffusion", "mubert")
VERDICTS = {"human": "human", "processed": "AI after finishing", "pure": "pure AI"}


def tags_of(raw):
    head = raw[:4096].lower() + raw[-2048:].lower()
    hits = [t for t in GEN_TAGS if t.encode() in head]
    return (0.97 if hits else 0.0), hits


def noisy_or(ps):
    keep = 1.0
    for p in ps:
        keep *= 1.0 - max(0.0, min(1.0, p))
    return 1.0 - keep


def calibrate(p):
    return 1.0 / (1.0 + math.exp(-SLOPE * (p - PIVOT)))


def to_verdict(p):
    return "pure" if p >= 0.80 else "processed" if p >= 0.50 else "human"


def judge(det, y, sr, raw):
    """one 30-s stretch as the ensemble judges its preview, with the file's tags and without them"""
    import librosa
    y16 = librosa.resample(y, orig_sr=sr, target_sr=16000) if sr != 16000 else y
    _s, w = det.windows(y16, 80000, 40000)
    scores, signals = [], {}
    fracs = []
    for name, net in det.sonics():
        p = det.probs(net, w)
        k = min(TOP_K, len(p))
        scores.append(float(np.sort(p)[-k:].mean()))
        signals[name] = round(scores[-1], 4)
        fracs.append(float((p >= 0.5).mean()))
    signals["sonics_win_frac"] = round(sum(fracs) / len(fracs), 3)
    lp = det.lofcz(y, sr)
    signals["lofcz"] = round(lp, 4)
    out = {}
    for tagged in (True, False):
        meta_p, hits = tags_of(raw) if tagged else (0.0, [])
        corroborated = lp >= LOFCZ_CORROB or meta_p > 0
        eff = (sum(scores) / len(scores) if corroborated else max(0.0, min(1.0, (max(scores) - SOLO_MIN) / (SOLO_MAX - SOLO_MIN))) * 0.95)
        p = calibrate(noisy_or([max(lp, LOFCZ_FLOOR) if lp >= LOFCZ_CORROB else lp, eff, meta_p]))
        out["with_tags" if tagged else "audio_only"] = {"p": round(p, 4), "verdict": to_verdict(p), "sonics_effective": round(eff, 4),
                                                         **({"tags": hits} if hits else {})}
    out["signals"] = signals
    return out


def verdict(det, path, stretches=3, length=30.0):
    """the take's verdict as the Studio's detector gave it: stretches of 30 s spread over the take (the ends spared), each judged, the mean"""
    path = Path(path)
    raw = path.read_bytes()
    total = seconds_of(path)
    n = max(1, int(stretches))
    starts = [0.0] if total < length * 1.5 else sorted({round((total - length) * (i + 0.5) / n, 1) for i in range(n)})
    parts = []
    for at in starts:
        y = read(path, 22050, offset=at, duration=length)
        j = judge(det, y, 22050, raw)
        part = {"at": at, "seconds": round(len(y) / 22050, 1), **j}
        if j["audio_only"]["verdict"] != "human":
            try:
                part["likely"] = det.version(y, 22050)
            except Exception:                          # noqa: BLE001: a guess at the generator is a guess
                part["likely"] = None
        parts.append(part)

    def whole(key):
        ps = [p[key]["p"] for p in parts]
        mean = float(np.mean(ps))
        return {"p": round(mean, 4), "min": round(min(ps), 4), "max": round(max(ps), 4), "verdict": to_verdict(mean),
                "stretches_ai": sum(1 for p in parts if p[key]["verdict"] != "human")}
    votes = {}                                         # the stretches' guesses: the most named, a tie to the surest of them
    for p in parts:
        if p.get("likely"):
            n, c = votes.get(p["likely"]["label"], (0, 0.0))
            votes[p["likely"]["label"]] = (n + 1, c + p["likely"]["confidence"])
    return {"model": "ensemble(sonics gamma-5s + beta-5s, lofcz fakeprint, tags), Prototypr/ai-music-classifier 1dee983",
            "audio_only": whole("audio_only"), "with_tags": whole("with_tags"),
            "likely": max(votes, key=lambda k: votes[k]) if votes else None, "stretches": parts}


def sonics_alone(det, path, y16=None):
    """SONICS over the whole take: the two 5-s models over every window, alpha-120s at its evaluation crop and a minute apart"""
    y16 = read(path, 16000) if y16 is None else y16
    starts, w = det.windows(y16, 80000, 40000)
    out = {"windows_at": [round(s / 16000, 1) for s in starts]}
    for name, net in det.sonics():
        p = det.probs(net, w)
        k = min(TOP_K, len(p))
        out[name] = {"mean": round(float(p.mean()), 4), "top3": round(float(np.sort(p)[-k:].mean()), 4), "max": round(float(p.max()), 4),
                     "ai_share": round(float((p >= 0.5).mean()), 3), "windows": [round(float(v), 3) for v in p]}
    net, n = det.long(), 120 * 16000
    crop = y16[int((len(y16) - n) / 4 * 3):][:n] if len(y16) > n else np.pad(y16, (0, n - len(y16)))
    crop = crop / max(float(np.std(crop)), 1e-6)
    eval_p = float(det.probs(net, crop[None])[0])
    lstarts, lw = det.windows(y16, n, 60 * 16000)
    lp = det.probs(net, lw, batch=2)
    out["alpha-120s"] = {"p": round(eval_p, 4), "crop_at": round(max(0, (len(y16) - n) / 4 * 3) / 16000, 1),
                         "mean": round(float(lp.mean()), 4), "max": round(float(lp.max()), 4),
                         "windows_at": [round(s / 16000, 1) for s in lstarts], "windows": [round(float(v), 3) for v in lp]}
    return out


# ── the Fréchet Audio Distance ─────────────────────────────────────────────────────────────────────────────────────────────────────────
def stats(frames):
    return frames.mean(0), np.cov(frames, rowvar=False)


def frechet(mu1, s1, mu2, s2):
    """‖μ1−μ2‖² + tr(Σ1) + tr(Σ2) − 2·tr((Σ1^½ Σ2 Σ1^½)^½): the symmetric form, both square roots of symmetric matrices by their eigenvalues
    (negative ones from rounding are zero), so a covariance of fewer frames than dimensions (a single take) is handled as it is"""
    w, v = np.linalg.eigh((s1 + s1.T) / 2)
    r1 = (v * np.sqrt(np.clip(w, 0, None))) @ v.T
    m = r1 @ s2 @ r1
    tr = float(np.sqrt(np.clip(np.linalg.eigvalsh((m + m.T) / 2), 0, None)).sum())
    d = mu1 - mu2
    return float(d @ d + np.trace(s1) + np.trace(s2) - 2 * tr)


def save_stats(out, frames, names, **about):
    mu, sigma = stats(frames)
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out, mu=mu, sigma=sigma, n_frames=len(frames), about=json.dumps({"files": len(names), **about}, ensure_ascii=False))
    return mu, sigma


def load_stats(p):
    z = np.load(p, allow_pickle=False)
    return z["mu"], z["sigma"], int(z["n_frames"]), json.loads(str(z["about"]))


def default_reference():
    """FMA-Pop's statistics: where they lie, fetched first when the Studio's models publish them; None when this Studio has none"""
    p = HOME / REFERENCE["file"]
    if p.is_file():
        return p
    for url in REFERENCE["urls"]:
        try:
            p.parent.mkdir(parents=True, exist_ok=True)
            urllib.request.urlretrieve(url, str(p) + ".part")
            Path(str(p) + ".part").replace(p)
            return p
        except OSError:
            continue
    return None


def workspace_reference(det, kit, hop=2.0):
    """The takes of the workspace «FAD reference» (and its sub-workspaces) as a reference: their statistics made once for exactly these files
    (their names, sizes and times) and kept under models/refiner/detector/reference/; None when the workspace is empty or not there"""
    kit = Path(kit)
    try:
        ws = json.loads((kit / "user" / "collection.json").read_text(encoding="utf-8")).get("workspaces") or {}
    except (OSError, ValueError):
        return None
    takes = sorted({t for k, v in ws.items() if k == REF_WORKSPACE or k.startswith(REF_WORKSPACE + " / ") for t in v if isinstance(t, str)})
    files = [f for f in (take_audio.of(kit / "outputs" / t) for t in takes) if f]   # HERESY 3571
    if not files:
        return None
    key = hashlib.sha1("\n".join(f"{f.parent.name}\t{f.stat().st_size}\t{int(f.stat().st_mtime)}" for f in files).encode()).hexdigest()[:16]
    p = HOME / "reference" / f"workspace-{key}.npz"
    if not p.is_file():
        frames = np.concatenate([det.embed(f, hop=hop) for f in files])
        save_stats(p, frames, [f.parent.name for f in files], name=f"the workspace «{REF_WORKSPACE}»", hop=hop,
                   model="laion/larger_clap_music@" + CLAP_REV[:7])
    return p


def fad(det, path, ref, frames=None):
    """per-song FAD: the take's frames (10-s windows a second apart) against the reference's mean and covariance"""
    mu_r, s_r, n_r, about = load_stats(ref)
    f = det.embed(path, hop=1.0) if frames is None else frames
    mu, s = stats(f)
    return {"fad": round(frechet(mu, s, mu_r, s_r), 4), "frames": len(f), "reference": about.get("name") or Path(ref).stem,
            "reference_files": about.get("files"), "reference_frames": n_r}


# ── the report ─────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
def detect(det, path, ref=None, want_fad=True, ref_name=None):
    t0 = time.time()
    path = Path(path)
    r = {"file": path.name, "seconds": round(seconds_of(path), 1), "verdict": verdict(det, path), "sonics": sonics_alone(det, path)}
    if want_fad:
        r["fad"] = fad(det, path, ref) if ref else {"fad": None, "why": "no reference: this Studio has neither FMA-Pop's statistics nor a "
                                                    f"workspace «{REF_WORKSPACE}» with takes"}
        if ref_name and r["fad"].get("fad") is not None:
            r["fad"]["reference"] = ref_name
    r["took"] = round(time.time() - t0, 1)
    return r


def text(r):
    v, s = r["verdict"], r["sonics"]
    a, t = v["audio_only"], v["with_tags"]
    lines = [f"{r['file']} · {r['seconds']} s",
             f"Verdict (the ensemble): {VERDICTS[a['verdict']]} · P(AI) {a['p']:.2f} (from {a['min']:.2f} to {a['max']:.2f}) · "
             f"AI in {a['stretches_ai']} of {len(v['stretches'])} stretches"]
    if t["p"] != a["p"]:
        lines.append(f"  with the file's tags: {VERDICTS[t['verdict']]} · P(AI) {t['p']:.2f}")
    if v.get("likely"):
        lines.append(f"  nearest of the generators it knows (Suno v2–v5.5, Udio only): {v['likely']}")
    for p in v["stretches"]:
        g = p["signals"]
        lines.append(f"    {p['at']:7.1f} s: P {p['audio_only']['p']:.2f} · fakeprint {g['lofcz']:.2f} · gamma-5s {g['gamma-5s']:.2f} · "
                     f"beta-5s {g['beta-5s']:.2f} · AI windows {g['sonics_win_frac']:.0%}")
    lines.append(f"SONICS alone, over the whole take ({len(s['windows_at'])} windows of 5 s):")
    for n in ("gamma-5s", "beta-5s"):
        lines.append(f"    {n}: mean {s[n]['mean']:.2f} · top 3 {s[n]['top3']:.2f} · max {s[n]['max']:.2f} · AI windows {s[n]['ai_share']:.0%}")
    L = s["alpha-120s"]
    lines.append(f"    alpha-120s: {L['p']:.2f} at its own crop ({L['crop_at']:.0f} s on) · mean {L['mean']:.2f}, max {L['max']:.2f} over "
                 f"{len(L['windows'])} windows of 120 s")
    if "fad" in r:
        f = r["fad"]
        lines.append(f"FAD to {f['reference']}: {f['fad']:.3f} ({f['frames']} frames of 10 s against {f['reference_frames']} of "
                     f"{f['reference_files']} recordings) · LAION-CLAP music" if f.get("fad") is not None else f"FAD: {f['why']}")
    lines.append("A reading of instruments, not a judgement of origin: SONICS learned Suno and Udio of 2024, the fakeprint hears neural "
                 "vocoders, the FAD measures distance to one reference.")
    return "\n".join(lines)


def svg(r, w=900, h=220):
    """the take's SONICS windows over time (gamma-5s, beta-5s; alpha-120s as wide bars) and the 0.5 line: a picture beside the report"""
    s = r["sonics"]
    T = max(r["seconds"], 1.0)
    X = lambda t: 40 + (w - 60) * t / T                                                   # noqa: E731
    Y = lambda p: 20 + (h - 50) * (1 - p)                                                 # noqa: E731
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" font-family="sans-serif" font-size="11">',
           f'<rect width="{w}" height="{h}" fill="#fff"/>', f'<line x1="40" x2="{w - 20}" y1="{Y(0.5)}" y2="{Y(0.5)}" stroke="#999" stroke-dasharray="4 3"/>']
    L = s["alpha-120s"]
    for at, p in zip(L["windows_at"], L["windows"]):
        out.append(f'<rect x="{X(at):.1f}" y="{Y(p):.1f}" width="{max(1, X(min(T, at + 120)) - X(at)):.1f}" height="{Y(0) - Y(p):.1f}" '
                   'fill="#c9a227" fill-opacity="0.18"/>')
    for name, col in (("gamma-5s", "#2f6fb0"), ("beta-5s", "#b0442f")):
        pts = " ".join(f"{X(a + 2.5):.1f},{Y(p):.1f}" for a, p in zip(s["windows_at"], s[name]["windows"]))
        out.append(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="1.5"/>')
    for p in (0, 0.5, 1):
        out.append(f'<text x="34" y="{Y(p) + 4:.1f}" text-anchor="end" fill="#555">{p:g}</text>')
    for k in range(0, int(T) + 1, 30):
        out.append(f'<text x="{X(k):.1f}" y="{h - 12}" text-anchor="middle" fill="#555">{k // 60}:{k % 60:02d}</text>')
    out.append(f'<text x="{w - 20}" y="14" text-anchor="end" fill="#333">SONICS P(synthetic): '
               '<tspan fill="#2f6fb0">gamma-5s</tspan> · <tspan fill="#b0442f">beta-5s</tspan> · <tspan fill="#c9a227">alpha-120s</tspan></text>')
    return "\n".join(out + ["</svg>"])


def device_of(want):
    import torch
    if want == "cuda" and torch.cuda.is_available():
        return "cuda"
    return "cpu"


if __name__ == "__main__":
    args = sys.argv[1:]
    if "--fetch" in args:
        for part in WEIGHTS:
            print(part, fetch(part))
        sys.exit(0)
    dev = device_of(args[args.index("--device") + 1] if "--device" in args else "cpu")
    det = Detector(dev)
    if "--stats" in args:
        i = args.index("--stats")
        out, files = args[i + 1], [a for a in args[i + 2:] if not a.startswith("--")]
        frames = np.concatenate([det.embed(f, hop=2.0) for f in files])
        save_stats(out, frames, files, name=Path(out).stem, hop=2.0, model="laion/larger_clap_music@" + CLAP_REV[:7])
        print(out, len(frames))
        sys.exit(0)
    ref = Path(args[args.index("--ref") + 1]) if "--ref" in args else default_reference()
    skip = {"--json", "--no-fad", "--device", "--ref"} | ({args[args.index("--device") + 1]} if "--device" in args else set()) | \
        ({args[args.index("--ref") + 1]} if "--ref" in args else set())
    for f in [a for a in args if a not in skip]:
        r = detect(det, f, ref, want_fad="--no-fad" not in args)
        print(json.dumps(r, ensure_ascii=False) if "--json" in args else text(r), flush=True)
