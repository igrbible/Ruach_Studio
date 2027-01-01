"""HERESY 3085 (Viktor 28.11.2026: «давай заберём все сепараторы, которых у нас нет, в ноду стеммера Огранщика»; «Сепаратор наш не всегда хорошо
стемит… чтобы в ноде Огранщика стеммера юзер смог выбрать подходящий для него движок»): the engines the Refiner's stemmer offers at each stage where
there is a choice, the first of each the one it always ran (so a split that says none is the split it always was), and the weights each reads.
One list for the lab (the route, the chain, what is here), stems_job.py (what it runs) and the checks.

    voice  ep317     BS-Roformer ep317 (viperx): the voice, and the instrumental beside it           every mode
           leapxe    BS-Roformer-Leap Xe (pcunwa): a vocal model and an instrumental model           every mode
           (HERESY 3258, measured 04.12.2026 on one RTX 3090, a 4-minute take, the voice stage alone, twice each: Leap Xe 4692 MB at peak
           and 178–182 s, ep317 3244 MB and 138 s; the split's card ask, 8000 MB, holds either)
    band   sw        BS-Roformer-SW (jarredou) on the instrumental                                   six, eight
           6s        HTDemucs 6s (Meta) on the instrumental                                          six, eight
    lead   becruily  becruily's karaoke Mel-Roformer on the voice                                    eight
           aufr33    the karaoke Mel-Band Roformer of aufr33 and viperx on the voice                 eight
    drums  none      the drums whole                                                                 four, six, eight
           kit       MDX23C DrumSep (aufr33, jarredou) on the drums: kick, snare, toms, hi-hat, ride, crash

WEIGHTS: the new engines' files, each with where it lies (models/refiner/separation/<kind>/…), its bytes and SHA-256 as fetched on the Forge
28.11.2026, where it comes from and its licence as its authors state it. The engines of before keep their own fetch (fetch-heresy.sh's stems part)."""
import os
from pathlib import Path

# HERESY 3542: the rate every separation model of the Studio learned at, and the one it is given (audio-separator reads a sound at the rate it is told and
# asks no model what it knows). LAB_SPLIT_RATE=take: the take's own, 48 kHz, as until 3542
MODEL_RATE = 44100


def split_rate(own):
    """the rate a model is given a sound of OWN Hz at"""
    return int(own) if os.environ.get("LAB_SPLIT_RATE", "").strip().lower() == "take" else MODEL_RATE


def without_diffq():
    """HERESY 3592: a Mac has no diffq (lab/constraints/mac-without.txt says why). audio-separator's Demucs names three things of it at its import and uses
    them on a model packed by it, which none of ours is: the names are given, and each says so if ever it is used. Called before audio-separator's import"""
    import importlib.util
    import sys
    import types
    if "diffq" in sys.modules or importlib.util.find_spec("diffq"):
        return

    def no(*a, **k):
        raise ModuleNotFoundError("diffq", name="diffq")
    m = types.ModuleType("diffq")
    m.DiffQuantizer = type("DiffQuantizer", (), {"__init__": no})
    m.UniformQuantizer = type("UniformQuantizer", (), {"__init__": no})
    m.restore_quantized_state = no
    sys.modules["diffq"] = m


def own_windows(sep, windows=0):
    """HERESY 3592: SEP, an audio-separator with its model loaded, laying as many windows over each other as the model's own config says (WINDOWS says
    another number), whatever its version. On a Mac with Apple Silicon the Studio has 0.45.0, the last that takes our PyTorch there (0.46 and later ask
    for 2.13, and so for macOS 14). It reads no number from the config, and for a Roformer it takes `overlap` as SECONDS between the windows: its 8
    are longer than a window, so the windows stood end to end and each seam could be heard. From 0.47 on nothing is changed here"""
    m = getattr(sep, "model_instance", None)
    if hasattr(m, "_roformer_chunk_starts") or not hasattr(m, "model_data_cfgdict"):
        return sep                                  # 0.47 or later; or no MDXC model (Demucs and VR have windows of their own)
    cfg = m.model_data_cfgdict
    n = int(windows or getattr(cfg.inference, "num_overlap", None) or 8)
    m.batch_size = getattr(cfg.inference, "batch_size", None) or 1
    if not m.is_roformer:
        m.overlap = n
        return sep
    hop = getattr(cfg.model, "stft_hop_length", None) or cfg.audio.hop_length
    chunk = int(hop) * (int(m.segment_size if m.override_model_segment_size else cfg.inference.dim_t) - 1)
    m.overlap = (chunk // n + 0.5) / cfg.audio.sample_rate
    return sep


ENGINES = {"voice": ("ep317", "leapxe"), "band": ("sw", "6s"), "lead": ("becruily", "aufr33"), "drums": ("none", "kit")}
MODES = {"voice": ("vocals", "four", "six", "eight"), "band": ("six", "eight"), "lead": ("eight",), "drums": ("four", "six", "eight")}
KIT_PIECES = ("kick", "snare", "toms", "hihat", "ride", "crash")

LEAP = "https://huggingface.co/pcunwa/BS-Roformer-Leap/resolve/4e47d6662ae82eaa8b4ac4329fe66099a843b48e/Xe/"
TRVLVR = "https://github.com/TRvlvr/model_repo/releases/download/all_public_uvr_models/"
NOMAD = "https://github.com/nomadkaraoke/python-audio-separator/releases/download/model-configs/"
META = "https://dl.fbaipublicfiles.com/demucs/hybrid_transformer/"
NO_LICENCE = "no licence stated by its authors: fetched from them, never mirrored by us"
WEIGHTS = {
    ("voice", "leapxe"): [
        ("roformer/Xe/bs_leap_xe_voc.ckpt", 267796851, "b739c1d2d87a81cd3dd3844ed9ad0bd678708c7a0a761a03a1aaff9af79a096d", [LEAP + "bs_leap_xe_voc.ckpt"], NO_LICENCE),
        ("roformer/Xe/leap_xe_config_voc.yaml", 2190, "d3cb8c84be2e9bcbc64c1086e2256dc097ab5addebc5ce507818e90ff8cbdc25", [LEAP + "leap_xe_config_voc.yaml"], NO_LICENCE),
        ("roformer/Xe/bs_leap_xe_inst.ckpt", 267798769, "33ee9415f491d257fa7a79f6e92a80d647bc71ed622bfef9a137b6e4250307d3", [LEAP + "bs_leap_xe_inst.ckpt"], NO_LICENCE),
        ("roformer/Xe/leap_xe_config_inst.yaml", 2189, "bc188276085e07840757e5117285ead7ec5631f94329c1c6f5f0aff385adea4d", [LEAP + "leap_xe_config_inst.yaml"], NO_LICENCE)],
    ("band", "6s"): [
        ("demucs/5c90dfd2-34c22ccb.th", 54996327, "34c22ccb381c6f9fdbf324f04e1e2fe21aaaf293f5ded163a162697ff9a02ddd", [META + "5c90dfd2-34c22ccb.th"], "MIT (Meta, facebookresearch/demucs)"),
        ("demucs/htdemucs_6s.yaml", 21, "207405151270af8fd81c2373c25d27950916682ac91dca7884a11ce13dad6f58", [TRVLVR + "htdemucs_6s.yaml", NOMAD + "htdemucs_6s.yaml"], "MIT (Meta, facebookresearch/demucs)")],
    ("lead", "aufr33"): [
        ("roformer/mel_band_roformer_karaoke_aufr33_viperx_sdr_10.1956.ckpt", 913096801, "1de20d459332fe8869aeb01327a31df0032262706e1365114e852dc271779813",
         [TRVLVR + "mel_band_roformer_karaoke_aufr33_viperx_sdr_10.1956.ckpt", NOMAD + "mel_band_roformer_karaoke_aufr33_viperx_sdr_10.1956.ckpt"], NO_LICENCE),
        ("roformer/mel_band_roformer_karaoke_aufr33_viperx_sdr_10.1956_config.yaml", 1726, "b35077d94861f068097cce1a5e54633c055e7dcc2613eade4e4dc7c7c9c3f48b",
         [NOMAD + "mel_band_roformer_karaoke_aufr33_viperx_sdr_10.1956_config.yaml"], NO_LICENCE)],
    ("drums", "kit"): [
        ("mdxc/MDX23C-DrumSep-aufr33-jarredou.ckpt", 437652699, "d2a4aa53eb584d21eead358a4e66d1882ad182911be018f052b5da73be9096d0", [NOMAD + "MDX23C-DrumSep-aufr33-jarredou.ckpt"], NO_LICENCE),
        ("mdxc/config_drumsep_mdx23c.yaml", 2417, "17d1649a227f841165bdb4c11a42082898192a1ea3ceab7e7e0b9293d6589dd6", [NOMAD + "config_drumsep_mdx23c.yaml"], NO_LICENCE)],
}


# HERESY 3091: the weights the first engine of each stage reads in six and eight, and the winds' split of eight; HERESY 3093 (Viktor 28.11.2026:
# «убери дополнительные модели «stemmers» в Движок для скачиваний»): fetched by the opt-in «stemmers» part beside WEIGHTS, never at start
# (fetch-heresy.sh, its Windows twin); the «stems» part is ep317 and htdemucs_ft again. None states a licence: fetched from their authors (or,
# where the author's own repo is gone, from audio-separator's list), never mirrored. becruily's are the bytes of his own repo at 93a5634.
BECRUILY_HOME = "https://huggingface.co/becruily/mel-band-roformer-karaoke/resolve/93a5634182cd8a291e0c4177505d5761c7e6dfe6/"
VR_DATA = (("vr_model_data.json", "https://raw.githubusercontent.com/TRvlvr/application_data/main/vr_model_data/model_data_new.json"),
           ("mdx_model_data.json", "https://raw.githubusercontent.com/TRvlvr/application_data/main/mdx_model_data/model_data_new.json"))
BASE = {
    ("band", "sw"): [
        ("roformer/BS-Roformer-SW.ckpt", 699412152, "24e7d35ee9c64415673d3fd33e06a67cac2c103c5df6267ba1576459c775916e", [NOMAD + "BS-Roformer-SW.ckpt"],
         NO_LICENCE + " (its author's own repo, jarredou/BS-ROFO-SW-Fixed, is gone: audio-separator's copy, the same bytes as enerjazzer's re-host)"),
        ("roformer/BS-Roformer-SW.yaml", 4653, "b558996f1e25eb48798bd6502505a5de94c4f966d6edfb1a0420f06cc40b501a", [NOMAD + "BS-Roformer-SW.yaml"], NO_LICENCE)],
    ("lead", "becruily"): [
        ("roformer/mel_band_roformer_karaoke_becruily.ckpt", 1719139254, "d3aa262ac01df870b9fc033e9c7b6cad33fe04fc9c148b6c40841326a515a0e0",
         [BECRUILY_HOME + "mel_band_roformer_karaoke_becruily.ckpt", NOMAD + "mel_band_roformer_karaoke_becruily.ckpt"], NO_LICENCE),
        ("roformer/config_mel_band_roformer_karaoke_becruily.yaml", 1724, "cd37b0dcc285fc22d88090415722ac7127ee1d9ea2f3346c3b8d8fcc61e0c74b",
         [BECRUILY_HOME + "config_karaoke_becruily.yaml", NOMAD + "config_mel_band_roformer_karaoke_becruily.yaml"], NO_LICENCE)],
    ("winds", "wind"): [
        ("vr/17_HP-Wind_Inst-UVR.pth", 223661285, "acc6d472b4b478da9c9ab5af45b167749e05a7f65b30c7d5988b3700a513aeee",
         [TRVLVR + "17_HP-Wind_Inst-UVR.pth", NOMAD + "17_HP-Wind_Inst-UVR.pth"], NO_LICENCE + " (UVR's own release)")],
}


def base_missing(root, mode, eng):
    """HERESY 3091: the files of the first engines a split in MODE reads (SW in six and eight unless HTDemucs 6s, becruily's in eight unless
    aufr33's, the winds in eight) not here whole, as their paths under models/refiner/separation"""
    root, want = Path(root), []
    if mode in ("six", "eight") and (eng or {}).get("band", "sw") == "sw":
        want += BASE[("band", "sw")]
    if mode == "eight":
        want += (BASE[("lead", "becruily")] if (eng or {}).get("lead", "becruily") == "becruily" else []) + BASE[("winds", "wind")]
    gone = []
    for rel, size, _sha, _urls, _lic in want:
        try:
            ok = (root / rel).stat().st_size == size
        except OSError:
            ok = False
        if not ok:
            gone.append(rel)
    return gone


def parse(text, mode):
    """The engines a split asks for ("voice=leapxe,drums=kit", or a dict), as {stage: engine} away from the first of each; a stage the mode does not
    run is left out (a six split's lead is no lead at all), so one split has one name. ValueError on a word not known."""
    pairs = text.items() if isinstance(text, dict) else (p.partition("=")[::2] for p in str(text or "").split(",") if p.strip())
    out = {}
    for k, v in pairs:
        k, v = str(k).strip(), str(v).strip()
        if k not in ENGINES or v not in ENGINES[k]:
            raise ValueError(f"engine {k}={v}: one of " + "; ".join(f"{a}={'|'.join(b)}" for a, b in ENGINES.items()))
        if v != ENGINES[k][0] and mode in MODES[k]:
            out[k] = v
    return {k: out[k] for k in ENGINES if k in out}


# HERESY 3116 (DAW Ф1 · 03): the engines by the names the DAW shows them, and a set's name in words ("eight · Leap Xe · SW · becruily · DrumSep"):
# every stage its mode runs, the chosen engine or the first of it, the whole drums said by nothing
NAMES = {"ep317": "ep317", "leapxe": "Leap Xe", "sw": "SW", "6s": "HTDemucs 6s", "becruily": "becruily", "aufr33": "aufr33", "kit": "DrumSep"}


def label(mode, eng):
    """A set's split in words for the DAW: its mode, then each stage's engine (a set from before 3085 says no engines: the first of each)."""
    eng = eng or {}
    return " \u00b7 ".join([str(mode or "?")] + [NAMES[v] for k, vs in ENGINES.items() if mode in MODES[k] for v in [eng.get(k, vs[0])] if v in NAMES])


def word(eng):
    """The engines as stems_job.py takes them ("" for the first of each)."""
    return ",".join(f"{k}={v}" for k, v in eng.items())


def suffix(eng):
    """What a set's folder adds for them: stems-eight-leapxe-kit beside stems-eight ("" for the first of each, so the sets of before stay theirs)."""
    return "".join("-" + v for v in eng.values())


def missing(root, eng):
    """The files of the chosen engines not here whole (by their bytes), as their paths under models/refiner/separation."""
    root = Path(root)
    gone = []
    for k, v in eng.items():
        for rel, size, _sha, _urls, _lic in WEIGHTS.get((k, v), []):
            try:
                ok = (root / rel).stat().st_size == size
            except OSError:
                ok = False
            if not ok:
                gone.append(rel)
    return gone


def here(root):
    """{stage: {engine: True when its files are here whole}} for the page; the first of each is the split as before, said here always."""
    return {k: {v: (i == 0 or not missing(root, {k: v})) for i, v in enumerate(vs)} for k, vs in ENGINES.items()}
