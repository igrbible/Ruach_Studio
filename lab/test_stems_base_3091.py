"""HERESY 3091: six and eight's own weights (BS-Roformer-SW, becruily's karaoke, the winds), and the lab asks for them before a six or eight split's
turn. HERESY 3093 (Viktor 28.11.2026: «убери дополнительные модели «stemmers» в Движок для скачиваний»): they come with the opt-in «stemmers» part
(Engine → Models), never at start; «stems» is ep317 and htdemucs_ft again (1.0 GB), and the refusal names the Stemmer engines part. No model runs,
nothing is downloaded: stem_engines' lists, the lab's need_stems on a folder with ep317 alone, the parts' sizes in weights.py, both fetchers naming
the files in the right part, fetch-models.sh's start-time check.
    python3 lab/test_stems_base_3091.py"""
import importlib.util
import os
import re
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
os.environ.setdefault("CUDA_VISIBLE_DEVICES", "")
import stem_engines  # noqa: E402
import weights  # noqa: E402

bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:400] + ")"))
    if not ok:
        bad.append(what)


EMPTY = Path(tempfile.mkdtemp(prefix="stems-base-3091-"))
bm = stem_engines.base_missing
check("four and vocals need none of them", bm(EMPTY, "four", {}) == [] and bm(EMPTY, "vocals", {}) == [])
check("  six needs BS-Roformer-SW, unless HTDemucs 6s is chosen", bm(EMPTY, "six", {}) == ["roformer/BS-Roformer-SW.ckpt", "roformer/BS-Roformer-SW.yaml"]
      and bm(EMPTY, "six", {"band": "6s"}) == [], bm(EMPTY, "six", {}))
e8 = bm(EMPTY, "eight", {})
check("  eight needs SW, becruily's karaoke and the winds; aufr33's karaoke takes becruily's place, 6s SW's",
      e8 == ["roformer/BS-Roformer-SW.ckpt", "roformer/BS-Roformer-SW.yaml", "roformer/mel_band_roformer_karaoke_becruily.ckpt",
             "roformer/config_mel_band_roformer_karaoke_becruily.yaml", "vr/17_HP-Wind_Inst-UVR.pth"]
      and bm(EMPTY, "eight", {"lead": "aufr33", "band": "6s"}) == ["vr/17_HP-Wind_Inst-UVR.pth"], e8)
base = sum(size for files in stem_engines.BASE.values() for _r, size, _s, _u, _l in files)
others = sum(size for files in stem_engines.WEIGHTS.values() for _r, size, _s, _u, _l in files)
check("  the stems part is ep317 and htdemucs_ft again (1.0 GB), as before 3091", weights.PARTS["stems"] == "1.0 GB", weights.PARTS["stems"])
check("  the Stemmer engines part holds them beside 3085's engines (4.6 GB)", weights.PARTS["stemmers"] == "4.6 GB" and 4.55e9 < base + others < 4.65e9,
      (weights.PARTS["stemmers"], base + others))
check("  every file has a SHA-256, a size and an address, none a licence to copy", all(len(sha) == 64 and size > 0 and urls and "no licence" in lic
      for files in stem_engines.BASE.values() for _r, size, sha, urls, lic in files))

spec = importlib.util.spec_from_file_location("lab_under_test", HERE / "lab.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)
lab.STEMS_SPLIT = EMPTY


def refused(mode, eng=None):
    try:
        lab.need_stems(mode, eng) if eng else lab.need_stems(mode)
        return None
    except RuntimeError as x:
        return str(x)


check("an empty folder: the stems part's words first (1.0 GB), whatever the mode", refused("six") == lab.STEMS_MISSING and "(1.0 GB)" in lab.STEMS_MISSING, refused("six"))
(EMPTY / "roformer").mkdir()
for name, size in (("model_bs_roformer_ep_317_sdr_12.9755.ckpt", 639331213), ("model_bs_roformer_ep_317_sdr_12.9755.yaml", 2273)):
    with open(EMPTY / "roformer" / name, "wb") as h:
        h.truncate(size)                                   # sparse: the size without the bytes
check("  ep317 whole: the voice splits", refused("vocals") is None, refused("vocals"))
r6 = refused("six")
check("  six without SW: refused before its turn, naming the files and the Stemmer engines part (4.6 GB)",
      r6 == lab.STEMS_BASE_MISSING.format("BS-Roformer-SW.ckpt, BS-Roformer-SW.yaml") and "Engine → Models and LoRAs" in r6 and "(Stemmer engines, 4.6 GB)" in r6, r6)
r8 = refused("eight", {"lead": "aufr33", "band": "6s"})
check("  eight with aufr33's karaoke and 6s chosen: the engines' words first (both in the same part)", r8 is not None and "(Stemmer engines, 4.6 GB)" in r8, r8)
check("  the engines' words at the part's size", "(Stemmer engines, 4.6 GB)" in lab.STEMS_ENGINES_MISSING, lab.STEMS_ENGINES_MISSING)

sh = (HERE.parent / "heresy" / "fetch-heresy.sh").read_text(encoding="utf-8")
stems = sh[sh.index("if want stems; then"):sh.index("if want stemmers; then")]
stemmers = sh[sh.index("if want stemmers; then"):sh.index("if want upscale; then")]
for name in ("BS-Roformer-SW.ckpt", "mel_band_roformer_karaoke_becruily.ckpt", "17_HP-Wind_Inst-UVR.pth", "vr_model_data.json"):
    check(f"fetch-heresy.sh brings {name} in the Stemmer engines part, not in stems", name in stemmers and name not in stems)
for rel, size, sha, _u, _l in [f for files in stem_engines.BASE.values() for f in files if f[0].endswith((".ckpt", ".pth"))]:
    check(f"  held to {rel}'s SHA-256 there", sha in stemmers and sha not in stems)
check("  the stems part keeps ep317 and htdemucs_ft", "model_bs_roformer_ep_317_sdr_12.9755.ckpt" in stems and "htdemucs_ft.yaml" in stems)
check("  the part's head says six and eight and 4.6 GB", "six and eight stems" in stemmers and "(4.6 GB)" in stemmers)
twin = (HERE.parent / "launcher" / "fetch_heresy.py").read_text(encoding="utf-8")
t_stems = twin[twin.index('    if want("stems"):'):twin.index('    if want("stemmers"):')]
t_stemmers = twin[twin.index('    if want("stemmers"):'):twin.index('    if want("upscale"):')]
check("the twin's Stemmer engines part takes them from stem_engines.BASE, the VR data beside them; its stems part does not",
      'stem_engines.BASE[(kind, value)]' in t_stemmers and "stem_engines.VR_DATA" in t_stemmers and all(f'base("{k}", "{v}"' in t_stemmers for k, v in stem_engines.BASE)
      and "BASE" not in t_stems and "VR_DATA" not in t_stems and '"ffmpeg"' in t_stems)
fm = (HERE.parent / "fetch-models.sh").read_text(encoding="utf-8")
check("fetch-models.sh's start-time check is ep317 and htdemucs_ft again, its estimate 1.0 GB", not any(n in fm for n in ("BS-Roformer-SW.ckpt", "17_HP-Wind_Inst-UVR.pth", "becruily"))
      and "≈ 1.0 GB" in fm and re.search(r"aprx_bytes \+ 1000000000", fm))

print(f"\n{len(bad)} failed" if bad else "\nall passed")
sys.exit(1 if bad else 0)
