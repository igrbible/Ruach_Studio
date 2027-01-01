"""Ruach Studio's own trainer (HERESY 1086): the latent cache of a prepared set, made by the studio.

Per track (NNN.wav, 48 kHz stereo as the Train room prepares it): the VAE's latents [T, 64] (float32
VAE, kept bf16) and the realaudio head's codec tokens [T] (int32), cut to the shorter of the two — what
AI-Toolkit's encode_audio makes, written in its file layout (keys "latent", "dto.tokens") into the set's
_ruach_cache/NNN_ruach.safetensors. AI-Toolkit's own _latent_cache is neither touched nor read. Audio as AI-Toolkit loads it: float in [-1, 1], stereo, no loudness normalisation.
HERESY 3328: the codes are the joint v9 head's, the dialect the engine speaks, and every file says so in its latent_space_version; a file that
records another head (the old v4 one) or none is made again before a run reads it (stale(), stale_stems()).

    .venv/bin/python lab/trainer/cache.py SET_FOLDER [--only 001,002] [--device cuda] [--out DIR]"""
from pathlib import Path
import argparse, glob, math, os, subprocess, sys, time

import torch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(1, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # lab/, for paths
import paths  # noqa: E402   HERESY 2330: where the weights live
import stem_engines  # noqa: E402   HERESY 3542: the rate the separator is given
from semantic import SemanticTokenizer  # noqa: E402
import tracks  # noqa: E402   (HERESY 1626: a set's tracks as WAV files or packed into parquet)
from vae import SAMPLE_RATE, YuE2VAE  # noqa: E402
# HERESY 3328 (Viktor 08.12.2026: «v4 токенизатор к хуям… вычищаем всё, что касается v4 токенизатора»): the joint v9 head, its dialect's name and
# dialect() (a file's head, «none» or «unreadable»), from head_v9.py, which the lab reads without torch
from head_v9 import HEAD, SAVE_KEY, TOKENIZER_DIR, VERSION, dialect, going_on, lack_words  # noqa: E402,F401


def head_path(kit):
    """HERESY 3328: the v9 head the cache reads with, in the Studio's tokenizers folder"""
    return os.path.join(kit, paths.ENGINE_TOKENIZERS, TOKENIZER_DIR, HEAD)


def lacking(kit):
    """HERESY 3328: what the cache's models lack here, each with its place: the v9 head (an install from before 2.2.0 has the v4 head alone) and
    MERT-v2-FullSong; [] when both are here. build() and stems() say it before any model loads, never a traceback after the VAE."""
    out = []
    if not os.path.isfile(head_path(kit)):
        out.append(f"the tokenizer's v9 head ({paths.ENGINE_TOKENIZERS}/{TOKENIZER_DIR}/{HEAD})")
    if not os.path.isfile(os.path.join(kit, paths.MISC, "MERT-v2-FullSong", "model.safetensors")):
        out.append(f"MERT-v2-FullSong ({paths.MISC}/MERT-v2-FullSong)")
    return out


def _stale_files(files):
    """{stem: what its file says} of the (stem, path) pairs whose file is there and is not of the v9 head"""
    out = {}
    for stem, path in files:
        if os.path.isfile(path):
            said = dialect(path)
            if said != VERSION:
                out[stem] = said
    return out


def stale(set_folder, out_dir=None):
    """HERESY 3328: {stem: what it says} of the tracks whose cache of ours is there but holds no v9 codes (the v4 head's, before 2.2.0,
    or a file that says nothing or cannot be read): build(..., remake=) makes them again, so a set never mixes two dialects"""
    out_dir = out_dir or os.path.join(set_folder, "_ruach_cache")
    return _stale_files((s, os.path.join(out_dir, f"{s}_ruach.safetensors")) for s in tracks.stems(set_folder))


def stale_stems(set_folder):
    """HERESY 3328: the same for the stems' codes (NNN_ruach.stems.safetensors)"""
    return _stale_files((s, stems_path(set_folder, s)) for s in tracks.stems(set_folder))


def stale_words(old, stems=False):
    """HERESY 3328: what a run says before it makes them again, the heads counted as the files say them"""
    n = {}
    for said in old.values():
        n[said] = n.get(said, 0) + 1
    said = ", ".join(f"{v} {_said(k)}" for k, v in sorted(n.items()))
    one = len(old) == 1
    what = (f"the stems of {len(old)} {'track' if one else 'tracks'} of this set hold" if stems else
            f"{len(old)} {'cache' if one else 'caches'} of this set {'holds' if one else 'hold'}")
    return f"{what} no v9 codes ({said}): made again with the v9 head (HERESY 3328)"


def _said(k):
    if k == "unreadable":
        return "unreadable"
    if k == "none":
        return "with no head recorded"
    return "of " + k.replace("yue2_tokenizer-head-joint-", "the head ")

# HERESY 2991: the VAE never takes a decode past full scale. An mp3 (or a float WAV) mastered past 0 dBFS decodes to float far past ±1:
# FMA's noise-rock cover to +34.8 dBFS with 58 % of its samples past ±1. A player in int16 clips that; the VAE took it as it was, and
# the latent came out 4.6-111 times the norm: the five such tracks behind a fine-tune run's loss spikes (05.11.2026). Light overs stay as they
# are: a neighbour at +1.2 dBFS with 0.1 % of its samples past ±1 kept a latent of 0.94.
OVER_SHARE_MAX = 0.001                                   # more than 0.1 % of the samples past ±1 ...
OVER_PEAK_MAX = 2.0                                      # ... or a peak past +6 dBFS: past full scale


class OverFullScale(ValueError):
    """HERESY 2991: a decode past full scale, refused with its measure."""


def full_scale(w, name="", mode="refuse"):
    """HERESY 2991: w (channels x samples, float; a torch tensor or a numpy array) as decoded, before the VAE. Within the bounds it
    comes back as it is, the very object (every PCM WAV, every honest mp3, light overs). Past them, mode "refuse" raises OverFullScale
    with the measure (the giga-set builders keep it as the track's .fail), mode "normalise" returns w scaled to a peak of 0.99 and says
    so (the Train room: a user's float WAV mastered hot is still the user's song). A decode that is not finite is refused in both."""
    n = w.numel() if hasattr(w, "numel") else w.size
    if not n:
        return w
    a = abs(w)
    peak = float(a.max())
    if peak <= 1.0:
        return w
    share = float((a > 1.0).sum()) / n
    finite = math.isfinite(peak)
    if finite and share <= OVER_SHARE_MAX and peak <= OVER_PEAK_MAX:
        return w
    what = (f"{name or 'the track'}: the decode peaks at {20 * math.log10(peak):+.1f} dBFS, {share * 100:.2f} % of its samples past ±1"
            if finite else f"{name or 'the track'}: the decode is not finite (NaN or Inf)")
    if mode == "normalise" and finite:
        print(f"cache: {what}: scaled to a peak of -0.1 dBFS before the VAE (HERESY 2991)", flush=True)
        return w * (0.99 / peak)
    raise OverFullScale(f"{what}: past full scale, not given to the VAE (HERESY 2991)")


def load_vae(checkpoint, device):
    """Only the vae.* tensors (the rest of the checkpoint stays on disk), float32 as the reference runs it."""
    from safetensors import safe_open
    with safe_open(checkpoint, framework="pt", device="cpu") as f:
        sd = {k[len("vae."):]: f.get_tensor(k) for k in f.keys() if k.startswith("vae.")}
    return YuE2VAE.load_from_state_dict(sd, torch.float32).to(device).eval().requires_grad_(False)


def stereo48(path):
    import soundfile as sf
    import torchaudio
    data, sr = sf.read(path, dtype="float32", always_2d=True)          # [samples, channels]
    w = torch.from_numpy(data.T.copy())
    if w.shape[0] == 1:
        w = w.repeat(2, 1)
    elif w.shape[0] > 2:
        w = w[:2]
    if sr != SAMPLE_RATE:
        w = torchaudio.functional.resample(w, sr, SAMPLE_RATE)
    return w


def stereo48_track(set_folder, stem):
    """HERESY 1626: one track of a set, from its WAV or its packed row, as stereo48 makes a file."""
    import torchaudio
    data, sr = tracks.audio(set_folder, stem)
    w = torch.from_numpy(data.T.copy())
    if w.shape[0] == 1:
        w = w.repeat(2, 1)
    elif w.shape[0] > 2:
        w = w[:2]
    if sr != SAMPLE_RATE:
        w = torchaudio.functional.resample(w, sr, SAMPLE_RATE)
    return w


# HERESY 1420: score mode's sheets, by the engine's own transcriber (SheetSage2 GGUF, yue-transcribe): "full" melody and chords,
# "melody" the melody alone (--melody-only), as AI-Toolkit's SheetSage2Transcriber makes them per cot
SHEET_FLAGS = {"full": [], "melody": ["--melody-only"]}
# HERESY 2328: the sheets by SheetSage2 (the default, the vocabulary the song model learnt) or anime-song's SheetSage2-Refined, each
# in its own file, so a set's SheetSage2 sheets are never mixed with Refined's (whose chords and keys are wider)
# HERESY 2359: and SheetSage2 with the bfloat16 rotary angles it learnt with ("sheetsage2-bf16", files .bf16.abc); plain "sheetsage2" is
# SheetSage2 with the exact angles every set's sheets were written with so far (no suffix, byte-identical to them)
TRANSCRIBERS = ("sheetsage2", "sheetsage2-bf16", "refined")
SUFFIX = {"sheetsage2": "", "sheetsage2-bf16": ".bf16", "refined": ".refined"}
REFINED_GGUF = "SheetSage2-Refined-F16.gguf"


def _sheet_suffix(transcriber):
    if transcriber not in TRANSCRIBERS:
        raise ValueError(f"transcriber {transcriber!r}: sheetsage2-bf16 (Heretical), refined (Refined) or sheetsage2 (Standard, the sheets before 2.0.7)")   # HERESY 2377
    return SUFFIX[transcriber]


def _angles_env(transcriber):
    """HERESY 2359: yue-transcribe reads SheetSage2's angles from YUE2_SS2_ROPE_BF16, said for every sheet (never inherited from the lab)"""
    return dict(os.environ, YUE2_SS2_ROPE_BF16="1" if transcriber == "sheetsage2-bf16" else "0")


def sheet_path(set_folder, stem, cot, transcriber="sheetsage2"):
    return os.path.join(set_folder, "_ruach_cache", f"{stem}_ruach.{cot}{_sheet_suffix(transcriber)}.abc")


def missing_sheets(set_folder, cot, transcriber="sheetsage2"):
    """The tracks without a sheet of this cot, neither made nor refused before (a refusal is kept beside it as .fail, said once)."""
    out = []
    for stem in tracks.stems(set_folder):               # HERESY 1626
        p = sheet_path(set_folder, stem, cot, transcriber)
        if not os.path.isfile(p) and not os.path.isfile(p + ".fail"):
            out.append(stem)
    return out


def _transcriber(kit, transcriber="sheetsage2"):
    exe = os.path.join(kit, "build", "build", "yue-transcribe")
    gguf = next((p for p in (os.path.join(kit, paths.MISC, n) for n in ("SheetSage2-Q8_0.gguf", "SheetSage2-F32.gguf")) if os.path.isfile(p)), None)
    if not os.path.isfile(exe) or not gguf:
        raise FileNotFoundError(f"score mode needs the engine's transcriber: {exe} and {paths.MISC}/SheetSage2-*.gguf")
    if transcriber == "refined":                         # HERESY 2328: Refined's overlay, SheetSage2's GGUF beside it
        gguf = os.path.join(kit, paths.MISC, REFINED_GGUF)          # HERESY 2330: models/misc/, beside SheetSage2
        if not os.path.isfile(gguf):
            raise FileNotFoundError(f"SheetSage2-Refined is not installed: {paths.MISC}/{REFINED_GGUF}")
    return exe, gguf


# HERESY 3099 (PLAN «Аккорды набора — по тональности», for the next set): a set whose first sheet is made from now on has its chords spelled by
# the key (lab/chord_spelling.py: A# → Bb in a flat key), said by this file in its cache, written with its first sheet; a set that had sheets
# before keeps SheetSage2's sharps in every sheet it gets later, so no set mixes the two spellings. The sheets already made are never rewritten.
BY_KEY = "chords-by-key.json"


def chords_by_key(set_folder):
    """HERESY 3099: whether this set's sheets get their chords spelled by the key: yes when the set says so, or has no sheet yet (then it says so
    from now on); no for a set whose sheets were written before."""
    import json
    cache = os.path.join(set_folder, "_ruach_cache")
    mark = os.path.join(cache, BY_KEY)
    if os.path.isfile(mark):
        return True
    os.makedirs(cache, exist_ok=True)
    with os.scandir(cache) as it:
        if any(e.name.endswith(".abc") for e in it):
            return False
    with open(mark, "w", encoding="utf-8") as f:
        json.dump({"chords": "spelled by the key (lab/chord_spelling.py)", "since": time.strftime("%Y-%m-%d %H:%M:%S"), "heresy": 3099}, f)
    return True


def _transcribe(exe, gguf, wav, target, cot, transcriber="sheetsage2", by_key=False):
    """One recording's sheet into target; (True, characters) or (False, why), the why kept as target.fail. `by_key` (HERESY 3099): its chords
    spelled by the key before it is kept."""
    r = subprocess.run([exe, "--model", gguf, "--audio", wav, "--out", target + ".part"] + SHEET_FLAGS[cot], capture_output=True, text=True, timeout=900,
                       env=_angles_env(transcriber), encoding="utf-8", errors="replace")
    text = Path(target + ".part").read_text(encoding="utf-8") if os.path.isfile(target + ".part") else ""
    if r.returncode != 0 or not text.strip():
        why = (r.stderr.strip().splitlines() or r.stdout.strip().splitlines() or ["no score written"])[-1]
        with open(target + ".fail", "w", encoding="utf-8") as f:
            f.write(why + "\n")
        if os.path.isfile(target + ".part"):
            os.remove(target + ".part")
        return False, why
    if by_key:                                           # HERESY 3099
        import chord_spelling
        spelled, _n = chord_spelling.respell(text)
        if not chord_spelling.check(text, spelled):      # a respelling that would change more than names is not kept: the sheet as written
            text = spelled
            with open(target + ".part", "w", encoding="utf-8") as f:
                f.write(text)
    os.replace(target + ".part", target)
    return True, len(text)


# HERESY 1422: the separation's stems, by the studio's own separator (BS-Roformer ep317 through audio-separator, the Refiner's
# stems; AI-Toolkit splits with MelBandRoformer): each track into voice and instrumental, each stem's codec tokens cut to the
# mix's length (_ruach_cache/NNN_ruach.stems.safetensors: tokens_vocals, tokens_music) and, with a cot, each stem's sheet
# (NNN_ruach.vocals.COT.abc, NNN_ruach.music.COT.abc); the stems' audio itself is not kept
ROFORMER = "model_bs_roformer_ep_317_sdr_12.9755.ckpt"
STEMS = ("vocals", "music")


def stems_path(set_folder, stem):
    return os.path.join(set_folder, "_ruach_cache", f"{stem}_ruach.stems.safetensors")


def stem_sheet_path(set_folder, stem, variant, cot, transcriber="sheetsage2"):
    return os.path.join(set_folder, "_ruach_cache", f"{stem}_ruach.{variant}.{cot}{_sheet_suffix(transcriber)}.abc")


def missing_stems(set_folder, cot="off", transcriber="sheetsage2"):
    """The tracks without their stems' tokens, or (with a cot) without a stem's sheet neither made nor refused."""
    out = []
    for stem in tracks.stems(set_folder):               # HERESY 1626
        lack = not os.path.isfile(stems_path(set_folder, stem))
        if not lack and cot != "off":
            lack = any(not os.path.isfile(p) and not os.path.isfile(p + ".fail") for p in (stem_sheet_path(set_folder, stem, v, cot, transcriber) for v in STEMS))
        if lack:
            out.append(stem)
    return out


def stems(set_folder, kit, cot="off", device="cuda", only=None, transcriber="sheetsage2", remake=None):
    """Split, tokenize (and with a cot transcribe) every track that lacks it; the separator and the MERT head freed after. `remake` (HERESY 3328,
    stale_stems()'s {stem: what its file says}): tracks whose stems' codes are of another head, split and tokenized again (put them in `only`
    too); their sheets, made already, stay as they are."""
    from audio_separator.separator import Separator
    from safetensors import safe_open
    from safetensors.torch import save_file
    remake = remake or {}
    todo = only or missing_stems(set_folder, cot, transcriber)
    if not todo:
        return 0
    lack = lacking(kit)                                  # HERESY 3328: said before the separator loads
    if lack:
        raise FileNotFoundError(lack_words(lack, todo))
    if remake:
        print("stems: " + stale_words({s: k for s, k in remake.items() if s in todo}, stems=True), flush=True)
    exe, gguf = _transcriber(kit, transcriber) if cot != "off" else (None, None)
    by_key = chords_by_key(set_folder) if cot != "off" else False   # HERESY 3099
    cache_dir = os.path.join(set_folder, "_ruach_cache")
    work = os.path.join(cache_dir, ".stems-work")
    os.makedirs(work, exist_ok=True)
    t0 = time.time()
    rate = stem_engines.split_rate(SAMPLE_RATE)          # HERESY 3542: the separator's own 44.1 kHz (stereo48 brings its stems back), not the set's 48
    sep = Separator(model_file_dir=os.path.join(kit, paths.REFINER_SEPARATION, "roformer"), output_dir=work, output_format="WAV",
                    sample_rate=rate, log_level=30)
    sep.load_model(model_filename=ROFORMER)
    stem_engines.own_windows(sep)                        # HERESY 3592
    tok = SemanticTokenizer(head_path(kit), os.path.join(kit, paths.MISC, "MERT-v2-FullSong")).to(device)   # HERESY 3328: the v9 head
    print(f"stems: separator and MERT head ready in {time.time() - t0:.0f} s; {len(todo)} tracks", flush=True)
    for i, stem in enumerate(todo):
        with safe_open(os.path.join(cache_dir, f"{stem}_ruach.safetensors"), "pt") as f:
            n = f.get_tensor("dto.tokens").shape[0]               # the mix's length: the stems are cut to it
        with tracks.as_file(set_folder, stem) as wav:    # HERESY 1626: a packed track unpacked for the while
            files = [p if os.path.isabs(p) else os.path.join(work, os.path.basename(p)) for p in sep.separate(wav)]
        found = {}
        for name, word in (("vocals", "(vocals)"), ("music", "(instrumental)")):
            hit = [p for p in files if word in os.path.basename(p).lower()]
            if not hit:
                raise RuntimeError(f"no {word} stem of {stem} among {[os.path.basename(p) for p in files]}")
            found[name] = hit[0]
        out, said = {}, []
        for name, path in found.items():
            w = stereo48(path)
            with torch.no_grad():
                t = tok.tokenize(w, SAMPLE_RATE)
            if t.shape[0] < n:                                    # a stem a frame short of the mix: its last token again
                t = torch.cat([t, t[-1:].repeat(n - t.shape[0])])
            out[f"tokens_{name}"] = t[:n].to(torch.int32).cpu()
            sp = stem_sheet_path(set_folder, stem, name, cot, transcriber) if cot != "off" else ""
            if sp and stem in remake and (os.path.isfile(sp) or os.path.isfile(sp + ".fail")):
                said.append(f"{name} sheet kept")                 # HERESY 3328: a sheet does not hang on the head; only the codes are made again
            elif cot != "off":
                ok, what = _transcribe(exe, gguf, path, stem_sheet_path(set_folder, stem, name, cot, transcriber), cot, transcriber, by_key)
                said.append(f"{name} sheet {what} characters" if ok else f"{name}: no sheet ({what})")
        target = stems_path(set_folder, stem)
        save_file(out, target + ".part", metadata={"filename": stem + ".wav", "separator": ROFORMER, "separator_rate": str(rate), "latent_space_version": VERSION,
                                                    "software": "ruach-studio lab/trainer/cache.py"})
        os.replace(target + ".part", target)
        for p in files:
            if os.path.isfile(p):
                os.remove(p)
        print(f"stems: {i + 1}/{len(todo)} {stem}: {n} frames" + ("; " + "; ".join(said) if said else ""), flush=True)
    del sep, tok
    if device == "cuda":
        torch.cuda.empty_cache()
    print(f"stems: done in {time.time() - t0:.0f} s", flush=True)
    return len(todo)


def read_stems(set_folder, stem):
    from safetensors import safe_open
    with safe_open(stems_path(set_folder, stem), "pt") as f:
        said = (f.metadata() or {}).get("latent_space_version")
        if said != VERSION:                               # HERESY 3328: one dialect of codes in a run, never two
            raise ValueError(f"{stems_path(set_folder, stem)} holds the codes of {said or 'no head it names'}, not {VERSION}: "
                             "the Trainer makes such stems again before it trains (cache.stale_stems)")
        return {v: f.get_tensor(f"tokens_{v}") for v in STEMS}


def read_stem_sheet(set_folder, stem, variant, cot, transcriber="sheetsage2"):
    p = stem_sheet_path(set_folder, stem, variant, cot, transcriber)
    return Path(p).read_text(encoding="utf-8") if os.path.isfile(p) else None


def sheets(set_folder, cot, kit, only=None, transcriber="sheetsage2"):
    """The sheet of every track (or of `only`) that has none: yue-transcribe on the visible card. A track the transcriber cannot read
    is said by name and its reason kept as .fail: the trainer then trains it as Direct always, and says how many."""
    exe, gguf = _transcriber(kit, transcriber)
    os.makedirs(os.path.join(set_folder, "_ruach_cache"), exist_ok=True)
    todo = only or missing_sheets(set_folder, cot, transcriber)
    by_key = chords_by_key(set_folder) if todo else False   # HERESY 3099: a new set's chords by the key, an older set's as before
    t0, made = time.time(), 0
    for i, stem in enumerate(todo):
        with tracks.as_file(set_folder, stem) as wav:    # HERESY 1626
            ok, what = _transcribe(exe, gguf, wav, sheet_path(set_folder, stem, cot, transcriber), cot, transcriber, by_key)
        if not ok:
            print(f"sheet: {i + 1}/{len(todo)} {stem}: no score ({what}); it trains as Direct", flush=True)
            continue
        made += 1
        print(f"sheet: {i + 1}/{len(todo)} {stem}: {what} characters", flush=True)
    print(f"sheet: {made} of {len(todo)} in {time.time() - t0:.0f} s", flush=True)
    return made


def read_sheet(set_folder, stem, cot, transcriber="sheetsage2"):
    """A track's sheet, or None when it has none (refused, or never made)."""
    p = sheet_path(set_folder, stem, cot, transcriber)
    return Path(p).read_text(encoding="utf-8") if os.path.isfile(p) else None


def missing(set_folder):
    """The tracks of a set without a cache of ours (AI-Toolkit's _latent_cache does not count: the trainer
    reads nothing another program made)."""
    return [s for s in tracks.stems(set_folder)          # HERESY 1626: WAV or packed
            if not os.path.isfile(os.path.join(set_folder, "_ruach_cache", s + "_ruach.safetensors"))]


def build(set_folder, checkpoint, kit, device="cuda", only=None, out_dir=None, remake=None):
    """Write the cache of every track (or of `only`) that has no file of ours yet; models freed after. `remake` (HERESY 3328, stale()'s
    {stem: what its file says}): tracks whose file is there but holds another head's codes, made again whole (put them in `only` too)."""
    remake = remake or {}
    out_dir = out_dir or os.path.join(set_folder, "_ruach_cache")
    os.makedirs(out_dir, exist_ok=True)
    todo = tracks.stems(set_folder)                      # HERESY 1626: WAV or packed
    if only:
        todo = [s for s in todo if s in only]
    todo = [s for s in todo if s in remake or not os.path.isfile(os.path.join(out_dir, s + "_ruach.safetensors"))]
    if not todo:
        return 0
    lack = lacking(kit)                                  # HERESY 3328: said before the VAE loads
    if lack:
        raise FileNotFoundError(lack_words(lack, todo))
    if remake:
        print("cache: " + stale_words({s: k for s, k in remake.items() if s in todo}), flush=True)
    t0 = time.time()
    vae = load_vae(checkpoint, device)
    tok = SemanticTokenizer(head_path(kit), os.path.join(kit, paths.MISC, "MERT-v2-FullSong")).to(device)   # HERESY 3328: the v9 head
    print(f"cache: VAE and MERT head ready in {time.time() - t0:.0f} s; {len(todo)} tracks", flush=True)
    from safetensors.torch import save_file
    for i, stem in enumerate(todo):
        w = full_scale(stereo48_track(set_folder, stem), stem, mode="normalise")   # HERESY 2991: never past full scale into the VAE
        with torch.no_grad():
            lat = vae.encode(w[None].to(device, torch.float32))[0].T.contiguous()       # [T, 64]
            tokens = tok.tokenize(w, SAMPLE_RATE)
        n = min(lat.shape[0], tokens.shape[0])
        target = os.path.join(out_dir, f"{stem}_ruach.safetensors")
        save_file({"latent": lat[:n].to(torch.bfloat16).cpu(), "dto.tokens": tokens[:n].to(torch.int32).cpu()}, target + ".part",
                  metadata={"filename": stem + ".wav", "is_audio_model": "true", "latent_space_version": VERSION,
                            "sample_rate": str(SAMPLE_RATE), "software": "ruach-studio lab/trainer/cache.py"})
        os.replace(target + ".part", target)
        print(f"cache: {i + 1}/{len(todo)} {stem}: {n} frames", flush=True)
    del vae, tok
    if device == "cuda":
        torch.cuda.empty_cache()
    print(f"cache: done in {time.time() - t0:.0f} s", flush=True)
    return len(todo)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("set")
    ap.add_argument("--checkpoint", default="")
    ap.add_argument("--kit", default=os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
    ap.add_argument("--only", default="")
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--out", default="", help="another folder for the files (a parity test); default SET/_ruach_cache")
    a = ap.parse_args()
    ckpt = a.checkpoint or os.path.join(a.kit, paths.COMFY, "checkpoints", "yue2_3b_bf16.safetensors")
    only = [x for x in a.only.split(",") if x] or None
    old = stale(a.set, a.out or None)                    # HERESY 3328: a file of the old dialect is made again, never kept beside v9
    left = sorted(s for s in old if only and s not in only)
    if left:                                             # named, never passed over in silence: --only makes its own tracks alone
        print(f"cache: {len(left)} other {'cache' if len(left) == 1 else 'caches'} of this set {'holds' if len(left) == 1 else 'hold'} no v9 codes ({', '.join(left[:5])}"
              f"{' …' if len(left) > 5 else ''}), outside --only: left as they are; a run of the Trainer makes them again (HERESY 3328)", flush=True)
    build(a.set, ckpt, a.kit, a.device, only, a.out or None, remake={s: k for s, k in old.items() if not only or s in only})


if __name__ == "__main__":
    main()
