"""HERESY 1289 (Viktor 10.10.2026: «И нужно в Engine добавить докачку моделей и LoRA»): the Engine's Models card over
heresy/fetch-heresy.sh, the one list of what the Studio needs beside itself: its pins, its sizes checked file by file, a
download cut short going on from where it stopped, a second try after half a minute. The lab runs it and keeps its words.

    GET  /weights               the last whole run's verdicts, part by part (the install's own run too: fetch-heresy.sh keeps
                                them in tmp/fetch-heresy.list), the extras here or not, a run under way and its words
    POST /weights/check         fetch-heresy.sh --check: what is here and what is missing; nothing is downloaded
    POST /weights/fetch {…}     one run at a time, on the user's word (the page has said the size): {"part": "missing"}
                                everything the install brings that is not here, {"part": "loras"} one part of it, or one
                                extra: {"backbone": "BF16"}, {"ira": "Q8_0"} (1490), {"irae": "IRAEv2-Q8_0"} (1689), {"fw": "2.4x0.75-Q8_0"} (1794), {"tw": "2.0x0.9-Q8_0"} (2074), {"ftw": "Q8_0"} (3140), {"listener": "Q8_0"}, {"artwork": "q4"}, {"trainer": "int8"} ({"trainer": "ftw-bf16"}: 3277)
                                HERESY 1984: or a tier, {"tier": "artist"}: a room's models at the variants this machine's card takes,
                                fetched item by item, and only when the disk has room for what is not here and 2 GB to spare

    POST /weights/access {extra, hf_token?}   night 11→12.11.2026 (Viktor: «кнопку скачать, ввести их HF токен без сохранения как
                                одноразовый ввод в поле, и если модель потребует гейта, объясняем…»): before a licence-bound or gated
                                extra is fetched, each of its repos asked once at its pin (lab/hf_access.py): open, gated (the link and
                                the steps), gone; with a token, whether Hugging Face knows it. A fetch may carry {"hf_token": "hf_…"}:
                                it goes into that one run's environment as HF_TOKEN and nowhere else (never the run's record, a file or
                                a log; any hf_… in the run's words is scrubbed)

A test page (?scope=…) checks but fetches nothing: the lab refuses. New LoRAs reach the engine at once; new backbones,
decoders and sliders at its next start (it reads them when it starts), which the card says."""
import json
import os
import re
import shutil
import signal
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path

import hf_access                   # the one-time token and the gates (night 11→12.11.2026)
import paths                       # HERESY 2330: where the weights live
import trainer_bases               # HERESY 3491: the Trainer's default base and its row here
import winx                        # HERESY 3469: a run ended and its pipe closed on every path

# what the install brings, part by part (fetch-heresy.sh --only NAME): what a fetch of the whole part takes, measured on the
# Forge 10.10.2026 (HERESY 1290: the extras come converted, from goldhub/Ruach_Studio_Models_v2: nothing is made here any more)
PARTS = {"extras": "1.6 GB", "whisper": "3.1 GB", "stems": "1.0 GB", "upscale": "0.4 GB", "loras": "2.5 GB"}   # HERESY 1292: du -sb, decimal; 12.11.2026: the LoRAs by the pinned lists, 2.53 GB
# 08.11.2026 (Viktor: «Пересмотри, чтобы ничего лишнего не скачивалось при первой установке»): the transcriber, SheetSage2 with MERT-v2-FullSong
# beside it (1.0 GB), no longer comes with every install; a part of its own, for covers from a recording
PARTS["transcriber"] = "1.0 GB"
PARTS["extras"] = "4.1 GB"   # HERESY 3437: with the 256 chain (U1 39 MB, D256 813 MB) beside x3 v1 and v2; 3537: and v3.1 and v3.2 (3326), four of 803 MB, by the pinned lists
# HERESY 2994: the Refiner's Amp (NAM, 2987): ten captures by their authors (MIT) with captures.json and README.md, from v2 under nam/ at its
# own pin into models/refiner/nam/ (2 961 589 bytes); small enough to come with every install, so the step has captures out of the box
PARTS["nam"] = "3.0 MB"
# HERESY 3597: RS x3 v2 by itself, what decodes the songs and what every install brings; for a Studio installed before 2.2.4 that has only v1
PARTS["decoder"] = "0.8 GB"
# HERESY 3085: the stemmer node's other engines (Leap Xe 535.6 MB, the aufr33 karaoke 913.1 MB, DrumSep 437.7 MB, HTDemucs 6s 55.0 MB: 1 941 MB);
# HERESY 3093: with six and eight's own of 3091 (BS-Roformer-SW 699.4 MB, becruily's karaoke 1 719.1 MB, the winds 223.7 MB), which left «stems»
# (ep317 and htdemucs_ft, 1.0 GB, as before) so that no install pulls them at its start: 4 583 MB, fetched only when asked
PARTS["stemmers"] = "4.6 GB"
# HERESY 2981: what launcher/fetch_models.py --transcriber-only brings where there is no bash (the 2.1.0-rc2 Windows soak: SheetSage2-F32
# 229 MB, MERT-v2-FullSong-F32 2.53 GB, SheetSage2-Refined-F16 156 MB and its LICENSE and NOTICE: 2.91 GB)
TRANSCRIBER_PY_SIZE = "2.9 GB"
# HERESY 2989: the programs the Windows package brings (launcher/win_tools.py), a part of its own on Windows for an install made without them:
# FFmpeg 9.0.2's ffmpeg and ffprobe 211 MB and FluidSynth 2.5.7's 6 MB unpacked (117 MB come)
PROGRAMS_SIZE = "0.2 GB"
# HERESY 2952 (Viktor 23.11.2026, «Весь YuE2»): an install brings the transcriber again (in F32, with its Refined mode); the part stays for an
# install made before 2.1.0 and for the lighter Q8_0 pair
# HERESY 1984: measured anew by the pinned file lists (01.11.2026): the decoders without the sliders (1449: 1.06 GB), UniverSR with Apollo-vocal (1583: 0.42)
# HERESY 2329: the extras are our decoders now, YuE2-VAE-RS x3 v1 and v2 (2 × 803 MB, goldhub/YuE2-RS-Finetunes VAE-RS/ since 11.11.2026: HERESY 2330); Legacy and Blend no more (2307)
# HERESY 1794 (Viktor 25.10.2026: «2.4 ep - самый безопасный, и пусть он будет базовой моделью»): Ruach Studio's own fine-tune, YuE2-RS-FW, its
# saves folded into m-a-p's base at seven points (epoch x strength), from goldhub/YuE2-RS-Finetunes. HERESY 2074 (Viktor 05.11.2026: «Давай, быстрецом гоним всё до и для среза 2.0.6»):
# the install's part «fw» brings the Studio's default, RS-TW 2.0x0.75 (2065), at the quant of m-a-p's backbone here (BF16, Q8_0 or Q6_K: there is no
# Q5_K_M of either, so a Q5_K_M install keeps m-a-p's alone); RS-FW 2.4x0.75, the safest of the First Wave and RS-TW's base, only where the pinned
# repo has no RS-TW yet
FW_MERGES = ["0.7x0.75", "1.5x0.75", "2.4x0.75", "3.4x0.7", "3.4x0.75", "4.0x0.65", "4.0x0.7"]
FW_SAFEST = "2.4x0.75"   # HERESY 2074: the First Wave's safest, no longer the default (RS-TW 2.0x0.75 is, 2065): no RS-FW variant says so
FW_SIZES = {"BF16": "7.2 GB", "Q8_0": "3.8 GB", "Q6_K": "2.9 GB"}
# HERESY 2074: RS-TW, the second wave over RS-FW 2.4x0.75 (2071), at epoch 2.0 and two strengths, from the same repo and at the same three quants
TW_MERGES = ["2.0x0.75", "2.0x0.9"]
TW_DEFAULT = "2.0x0.75"   # the Studio's default from 2.0.6 until 2.1.0 (3140)
# HERESY 3140 (Viktor 01.12.2026: «включать нашу 4.6B модель + x3 v1 декодер основными по дефолту»; «модель 4.6B тянем из её собственного репо»):
# YuE2-RS-FTW-4.6B, the Studio's default from 2.1.0, from its own repo into models/engine/yue2/ (fetch-heresy.sh --ftw): Q8_0 the default, Q6_K
# and BF16 beside it (the files' sizes, 01.12.2026). The part «fw» brings it at the card's quant once heresy/hf-revisions.txt pins its repo
# (lab/default_model.py's ftw_quant: Q8_0 for a BF16 or Q8_0 backbone, Q6_K for Q6_K); RS-TW 2.0x0.75 before, as in 2.0.6 to 2.1.0-rc3
FTW_SIZES = {"Q8_0": "4.9 GB", "Q6_K": "3.8 GB", "BF16": "9.2 GB"}
FTW_DEFAULT = "Q8_0"
FTW_REPO = "goldhub/YuE2-RS-FTW-4.6B_v2"   # HERESY 3436: v2, its own repo, the same file names (v1 at goldhub/YuE2-RS-FTW-4.6B, told apart by SHA-256)


def ftw_pinned(kit):
    """whether heresy/hf-revisions.txt pins the 4.6B's repo: a repo of ours is fetched only at a pin our manifest holds (tools/hf_guard.py)"""
    try:
        lines = (Path(kit) / "heresy" / "hf-revisions.txt").read_text(encoding="utf-8").splitlines()
    except OSError:
        return False
    return any(line.split()[:1] == [FTW_REPO] for line in lines)


def fw_quant(kit):
    """the quant the install's fine-tune comes at: m-a-p's backbone here, the fullest first; else (an install of 2.0.7 brings the
    default merge alone) the default merge's own; "" where none of them is"""
    return next((q for q in FW_SIZES if paths.engine_gguf(f"YuE2-3B-{q}.gguf", kit).is_file()), "") or \
        next((q for q in FW_SIZES for n in ("RS-TW-2.0x0.75", "RS-FW-2.4x0.75") if paths.engine_gguf(f"YuE2-3B-{n}-{q}.gguf", kit).is_file()), "")


def parts_of(kit, nt=None):   # (not «parts»: _last_run keeps a list of that name)
    """the parts the install brings and their sizes, the fine-tune's at its quant (none on a Q5_K_M install); on Windows its programs too"""
    q = fw_quant(kit)
    fq = {"BF16": "Q8_0", "Q8_0": "Q8_0", "Q6_K": "Q6_K"}.get(q, "")   # HERESY 3140: the part brings the 4.6B once its repo is pinned here
    d = dict(PARTS, fw=FTW_SIZES[fq] if fq and ftw_pinned(kit) else FW_SIZES[q]) if q else dict(PARTS)
    if _bash() is None or _left_out(kit):           # HERESY 3539; 2981: Windows without Git for Windows fetches the transcriber through
        d["transcriber"] = TRANSCRIBER_PY_SIZE      # launcher/fetch_models.py (2952): the F32 pair and the Refined mode, not the Q8_0 pair
    if os.name == "nt" if nt is None else nt:       # HERESY 2989: FFmpeg and FluidSynth, as the Windows package brings them
        d["programs"] = PROGRAMS_SIZE
    return d

OMNI = paths.LISTENER + "/Qwen2.5-Omni-7B-GGUF/"
PROJ = OMNI + "mradermacher/Qwen2.5-Omni-7B.mmproj-Q8_0.gguf"
# HERESY 1297: the prompt writer by its shards' index (_here checks every shard it names), not by its config.json, which comes
# first: a fetch cut short left the config and one shard on Viktor's laptop, and the card said «here»
# HERESY 1428: the covers' helpers, which came with Krea 2's set: the content filter and the prompt writer
HELPERS = [paths.ARTIST + "/nsfw-filter/model.safetensors", paths.ARTIST + "/Qwen3-4B-Instruct-2507/model.safetensors.index.json"]
# HERESY 1323 (Viktor 10.10.2026: «Забирай 2512 тоже в Студию»; «как альтернативу для менее мощных карт бери смело … Q6_K + Lightning…
# Для 16 ГБ — Q4_K_M»; on Qwen-Image-2.1: «мы предупреждаем пользователя по этому поводу»): the Qwen painters, as artist.py's
# qwen_ready() wants them; the sizes from the pinned file lists (Qwen/Qwen-Image-2512 25468b9: its parts 16.8 GB, the GGUF 13.2 and
# 16.8, Lightning 0.85; Qwen/Qwen-Image-2.1 d26bb61: 33.1)
Q2512 = paths.ARTIST + "/Qwen-Image-2512/"
Q2512_PARTS = [Q2512 + "model_index.json", Q2512 + "transformer/config.json", Q2512 + "text_encoder/model.safetensors.index.json",
               Q2512 + "vae/diffusion_pytorch_model.safetensors", Q2512 + "lightning/Qwen-Image-2512-Lightning-8steps-V1.0-bf16.safetensors"]
QWEN21 = [paths.ARTIST + "/Qwen-Image-2.1/model_index.json", paths.ARTIST + "/Qwen-Image-2.1/transformer/diffusion_pytorch_model.safetensors.index.json",
          paths.ARTIST + "/Qwen-Image-2.1/text_encoder/model.safetensors.index.json", paths.ARTIST + "/Qwen-Image-2.1/vae/diffusion_pytorch_model.safetensors"]
# HERESY 1347: the fp8 fine-tunes of 2512 and the Artist's adapters in our models repo, shared there by their authors' leave
QFINE = Q2512 + "checkpoints/"
# HERESY 1440: v2 rebuilt whole (14.10.2026), the adapters their authors let be shared laid flat by family; 1441 (Viktor: «пользователь
# волен переименовать скачанное»): each known by its content, as v2's MANIFEST.tsv says it: renamed, or moved into a folder of the user's
# own, it is here all the same
ART_LORAS = [
    {"path": paths.ARTIST_LORAS + "/qwen-image-2512/Film Photography v1.safetensors", "size": 147686840, "sha256": "92124455ff640222b41db8283a4a584efdb22a72445047bfd7b40ed42da75ed2", "tensors": "b1cf8d57a3fa67cd6d4f18b69b47ef0e837bbcae2767bf5315c9031550893d43"},
    {"path": paths.ARTIST_LORAS + "/qwen-image-2512/PHOTOSTYLE BY SEAN ARCHER - SFW v2.safetensors", "size": 590058800, "sha256": "1be6b336f939642837ec96dd84dc7d6dbc1d6697c9c68e90807dc5fb4814dc01", "tensors": "c6d234099677bc6af6349e32049bce118d17874b6dd665c9994a7850dbef38f0"},
    {"path": paths.ARTIST_LORAS + "/qwen-image-2512/QWEN-2512-Lightning-4steps-V1.0-bf16.safetensors", "size": 849608296, "sha256": "de0d236e54ecf2c43b32447d13478c6eae0d361b1fed48c69675b084fa240d87", "tensors": "8565b490cb6d9ef9b43a0e0e5fd9f55a29ed7b63600f887fb3c75cf993edc2c3"},
    {"path": paths.ARTIST_LORAS + "/qwen-image-2512/QWEN-2512-Lightning-4steps-V1.0-fp32.safetensors", "size": 1698951104, "sha256": "ad12117461cb41e2ea637fec8df6392ce8e8550c47fbe2b829ed3deb98262066", "tensors": "5810ddd50f1fae9721eafe87563a55a1f9a7f339fbd3dead4ae45569e1c6e2f2"},
    {"path": paths.ARTIST_LORAS + "/qwen-image-2512/QWEN-2512-Lightning-8steps-V1.0-fp32.safetensors", "size": 1698951104, "sha256": "4f98e28203397d36fe10f1a122d8cb790096f8c5b916d7b1cfe103ae45555fc7", "tensors": "f5141c5f40871f4d061d666e54b5198b215da11e3a80566bd578a195da47d3f0"},
    {"path": paths.ARTIST_LORAS + "/qwen-image-2512/qwen-sketch-smudge.safetensors", "size": 1179978088, "sha256": "364d567a430374691360e93f73382974c8126e2c7578ed2f9b54f387b1d2e8a1", "tensors": "b1dc96939cffc851f8b49ee7bc43b87b8cc6c7128620f4d04dbbe08df6707d71"},
    {"path": paths.ARTIST_LORAS + "/qwen-image-2.1/Fantasy ArtStyle v1.safetensors", "size": 293659760, "sha256": "d8ed904e65ecec11f2c4b2f2e7aedaa4a8c0884e9346c451880861c97b37861f", "tensors": "6e2fb2580284166e677ccf9c008252b935bfd6ece6cce2fe1ddc8d63787c8ae2"},
    {"path": paths.ARTIST_LORAS + "/qwen-image-2.1/Frank Frazetta.safetensors", "size": 872495848, "sha256": "874fbe8a1ded21cf572e766a0da98135a64be48c4aa8dce197d92ec6a08b73fe", "tensors": "f23e7b4c3bbcc9140b9b6aee912ccf50fd2d700cb11aa241ec2f2807d30fc07d"},
    {"path": paths.ARTIST_LORAS + "/qwen-image-2.1/GPT-Image-2 Anime.safetensors", "size": 83943992, "sha256": "8f43f3d2f30d98eae38f7b167fb493a09148affff7d901686f5f0017422fdb19", "tensors": "df83900299208316bea382c9f71a611686bf9cdf54a926b59fa5ca104f246b6c"},
    {"path": paths.ARTIST_LORAS + "/qwen-image-2.1/Lenovo UltraReal.safetensors", "size": 79743896, "sha256": "7f1e95c3ec1e9c7cea197f7b6f80f601af8e6b479f6ead78ab16df542f447c0e", "tensors": "d8aae6968836ea7e20d71f7a2f0a52de20c9667d2262d323231499c04a5ec4ca"},
]
# HERESY 3328: the Trainer's tokenizer head, the joint v9 one its latent cache reads with (lab/trainer/head_v9.py HEAD), fetched with its base from its
# own pin: a variant of the base is here only with it, so an install from before 2.2.0 (the v4 head alone) is offered the fetch that brings it
TRAINER_HEAD = paths.ENGINE_TOKENIZERS + "/yue2-mothersuperior-realaudio-tokenizer-v4/tokenizer_head_joint_v9.safetensors"
# the extras, each only when asked for, with fetch-heresy.sh's own sizes and notes; a variant is here when all its files are
EXTRAS = [
    # HERESY 3140: the Studio's default model from 2.1.0, each of its three files from its own repo (fetch-heresy.sh --ftw), Q8_0 said the default
    {"name": "ftw", "label": "YuE2-RS-FTW-4.6B", "restart": True,
     "what": "m-a-p's YuE2-3B grown by Ruach Studio from 28 to 38 layers and trained further (4.6 B parameters): the Studio's default model from 2.1.0. Q8_0 is the default, Q6_K for a smaller card, BF16 the whole; from goldhub/YuE2-RS-FTW-4.6B_v2 (CC BY-NC-SA 4.0). Compute chooses it beside the other backbones",
     "variants": [dict({"id": q, "size": s, "files": [paths.ENGINE_YUE2 + f"/YuE2-RS-FTW-4.6B-{q}.gguf"]}, **({"note": "the Studio's default"} if q == FTW_DEFAULT else {}))
                  for q, s in FTW_SIZES.items()]},
    {"name": "backbone", "label": "Backbone", "restart": True,
     "what": "M-A-P's YuE2 as GGUF (Serveurperso's, from goldhub/Ruach_Studio_Models_v2): Compute chooses between those here",
     "variants": [
         {"id": "BF16", "size": "7.2 GB", "note": "the whole model; on a card older than Ampere (an RTX 20xx, a Quadro RTX) it runs without its tensor cores, slower than Q8_0",
          "files": [paths.ENGINE_YUE2 + "/YuE2-3B-BF16.gguf"]},
         {"id": "Q8_0", "size": "3.8 GB", "files": [paths.ENGINE_YUE2 + "/YuE2-3B-Q8_0.gguf"]},
         {"id": "Q6_K", "size": "2.9 GB", "files": [paths.ENGINE_YUE2 + "/YuE2-3B-Q6_K.gguf"]},
         {"id": "Q5_K_M", "size": "2.6 GB", "files": [paths.ENGINE_YUE2 + "/YuE2-3B-Q5_K_M.gguf"]}]},
    # HERESY 1490 (Viktor 16.10.2026: «прикрутить скачивание этих GGUF в студии и выбор активной модели к базовым m-a-p весам»)
    {"name": "ira", "label": "IRA merge", "restart": True,
     "what": "YuE2-3B with two of Mothersuperior's adapters folded in, Instrumental on the music half (0.75) and Real Audio v9 on the sound half (0.85): Ruach Studio's merge, from goldhub/YuE2-3B-Ruach_Studio-IRA-Merge (CC BY-NC 4.0). Compute chooses it beside m-a-p's backbones; do not add those two adapters on top",
     "variants": [
         {"id": "BF16", "size": "7.2 GB", "files": [paths.ENGINE_LEGACY + "/YuE2-3B-IRA-BF16.gguf"]},
         {"id": "Q8_0", "size": "3.8 GB", "files": [paths.ENGINE_LEGACY + "/YuE2-3B-IRA-Q8_0.gguf"]},
         {"id": "Q6_K", "size": "2.9 GB", "files": [paths.ENGINE_LEGACY + "/YuE2-3B-IRA-Q6_K.gguf"]}]},
    # HERESY 1689 (Viktor 21.10.2026: «Собирай IRAE* мёрджи, пушай их в IRA репо и прикручивай к загрузчику»): IRA with monsterovich's Epic Trailer on top
    {"name": "irae", "label": "IRAE merge", "restart": True,
     "what": "IRA with monsterovich's Epic Trailer adapter folded in on top, at three strengths (music / sound): IRAE 0.32 / 0.32, the fullest by ear; IRAEv2 0.28 / 0.24, cleaner; IRAEv3 0.5 / 0.375, its author's own, at its best on instrumentals. Ruach Studio's merges, from goldhub/YuE2-3B-Ruach_Studio-IRA-Merge (CC BY-NC 4.0). Compute chooses them beside m-a-p's backbones; do not add Instrumental, Real Audio or Epic Trailer on top. IRAE-IR (0.4 / 0.6) and IRAE-IRv2 (0.32 / 0.6) carry monsterovich's Industrial Rock as well: experimental, highly unstable on lyrics, mostly for rock instrumentals; nor Industrial Rock on them",   # HERESY 1708: and IRAE-IR, IRAE-IRv2
     "variants": [
         {"id": "IRAE-BF16", "size": "7.2 GB", "files": [paths.ENGINE_LEGACY + "/YuE2-3B-IRAE-BF16.gguf"]},
         {"id": "IRAE-Q8_0", "size": "3.8 GB", "files": [paths.ENGINE_LEGACY + "/YuE2-3B-IRAE-Q8_0.gguf"]},
         {"id": "IRAE-Q6_K", "size": "2.9 GB", "files": [paths.ENGINE_LEGACY + "/YuE2-3B-IRAE-Q6_K.gguf"]},
         {"id": "IRAEv2-BF16", "size": "7.2 GB", "files": [paths.ENGINE_LEGACY + "/YuE2-3B-IRAEv2-BF16.gguf"]},
         {"id": "IRAEv2-Q8_0", "size": "3.8 GB", "files": [paths.ENGINE_LEGACY + "/YuE2-3B-IRAEv2-Q8_0.gguf"]},
         {"id": "IRAEv2-Q6_K", "size": "2.9 GB", "files": [paths.ENGINE_LEGACY + "/YuE2-3B-IRAEv2-Q6_K.gguf"]},
         {"id": "IRAEv3-BF16", "size": "7.2 GB", "files": [paths.ENGINE_LEGACY + "/YuE2-3B-IRAEv3-BF16.gguf"]},
         {"id": "IRAEv3-Q8_0", "size": "3.8 GB", "files": [paths.ENGINE_LEGACY + "/YuE2-3B-IRAEv3-Q8_0.gguf"]},
         {"id": "IRAEv3-Q6_K", "size": "2.9 GB", "files": [paths.ENGINE_LEGACY + "/YuE2-3B-IRAEv3-Q6_K.gguf"]},
         {"id": "IRAE-IR-BF16", "size": "7.2 GB", "files": [paths.ENGINE_LEGACY + "/YuE2-3B-IRAE-IR-BF16.gguf"]},
         {"id": "IRAE-IR-Q8_0", "size": "3.8 GB", "files": [paths.ENGINE_LEGACY + "/YuE2-3B-IRAE-IR-Q8_0.gguf"]},
         {"id": "IRAE-IR-Q6_K", "size": "2.9 GB", "files": [paths.ENGINE_LEGACY + "/YuE2-3B-IRAE-IR-Q6_K.gguf"]},
         {"id": "IRAE-IRv2-BF16", "size": "7.2 GB", "files": [paths.ENGINE_LEGACY + "/YuE2-3B-IRAE-IRv2-BF16.gguf"]},
         {"id": "IRAE-IRv2-Q8_0", "size": "3.8 GB", "files": [paths.ENGINE_LEGACY + "/YuE2-3B-IRAE-IRv2-Q8_0.gguf"]},
         {"id": "IRAE-IRv2-Q6_K", "size": "2.9 GB", "files": [paths.ENGINE_LEGACY + "/YuE2-3B-IRAE-IRv2-Q6_K.gguf"]}]},
    # HERESY 1794: Ruach Studio's own fine-tune, the seven merges at three quants each (models/engine/finetunes/RS-FW-<merge>/YuE2-3B-RS-FW-<merge>-<quant>.gguf); 2074: none the default
    {"name": "fw", "label": "RS-FW merge", "restart": True,
     "what": "YuE2-3B with Ruach Studio's own fine-tune folded in (YuE2-RS-FW, the First Wave, at seven points of its training: epoch x strength): 2.4x0.75 is the safest of the First Wave; from goldhub/YuE2-RS-Finetunes (CC BY-NC-SA 4.0). Compute chooses it beside m-a-p's backbones; the adapters themselves are not published",
     "variants": [{"id": f"{v}-{q}", "size": size, "files": [f"{paths.ENGINE_FINETUNES}/RS-FW-{v}/YuE2-3B-RS-FW-{v}-{q}.gguf"]} for v in FW_MERGES for q, size in FW_SIZES.items()]},
    # HERESY 2074 (Viktor 05.11.2026: «Давай, быстрецом гоним всё до и для среза 2.0.6»): RS-TW beside RS-FW, its two merges at three quants each
    # (models/engine/finetunes/RS-TW-<merge>/YuE2-3B-RS-TW-<merge>-<quant>.gguf, fetch-heresy.sh --tw); 2.0x0.75's three said the Studio's default, as the page's scan says it (2065)
    # HERESY 3140: no longer: the 4.6B is (the extra «ftw» above)
    # HERESY 2113: named the Tsunami Wave, as the First Wave's row names its wave
    {"name": "tw", "label": "RS-TW merge", "restart": True,
     "what": "RS-FW 2.4x0.75 with Ruach Studio's second wave folded in (YuE2-RS-TW, the Tsunami Wave, trained over it: epoch 2.0, two strengths): 2.0x0.75 is the safe balance, the Studio's default from 2.0.6 until 2.1.0; 2.0x0.9 is the boldest, with no promise of stability; from goldhub/YuE2-RS-Finetunes (CC BY-NC-SA 4.0). Compute chooses it beside m-a-p's backbones; the adapters themselves are not published",
     "variants": [{"id": f"{v}-{q}", "size": size, "files": [f"{paths.ENGINE_FINETUNES}/RS-TW-{v}/YuE2-3B-RS-TW-{v}-{q}.gguf"]}
                  for v in TW_MERGES for q, size in FW_SIZES.items()]},
    # HERESY 1811 (Viktor 28.10.2026: «прикручивай как Local Studio LLM… дай выбор юзеру выбрать либо мой качественный квант, либо более сжатый»)
    {"name": "writer", "label": "Studio writer",
     "what": "Qwopus3.5-9B-v3 (Jackrong's fine-tune of Qwen3.5-9B, Apache-2.0), quantized with AutoRound and moved into GGUF bit for bit, from goldhub/Ruach_Studio_Models_v2: the Writer's own language model on this machine, through llama.cpp (vendor/llama.cpp, built by launcher/extras.sh); Engine → Writer chooses between those here",
     "variants": [
         {"id": "quality", "label": "Quality", "size": "6.7 GB", "note": "about 7.5 GB of VRAM with its 12K context: a 12 GB card",
          "files": [paths.WRITER + "/Qwopus3.5-9B-GGUF/Qwopus3.5-9B-v3-AR-Q4_0.gguf"]},
         {"id": "compact", "label": "Compact", "size": "5.5 GB", "note": "about 6.5 GB of VRAM with its 12K context: an 8 GB card",
          "files": [paths.WRITER + "/Qwopus3.5-9B-GGUF/Qwopus3.5-9B-v3-AR-compact.gguf"]}]},
    # HERESY 1834 (Viktor 28.10.2026: «забирай large модель muscriptor, и пропишешь все три размера в Engine. Автоматом предлагаем large для
    # нормальной видеокарты»): the sound-to-MIDI transcriber's three sizes; the row suggests large where the program runs on a card of 8 GB or more
    {"name": "muscriptor", "label": "Sound to MIDI",
     "what": "MuScriptor (Mirelo and Kyutai; its weights CC BY-NC 4.0, non-commercial use only), as DamRsn converted it to GGUF: a take, a stem or any sound into multi-instrument MIDI, 34 named instrument groups and the drums, through build/build-muscriptor/ruach-muscriptor (muscriptor.cpp, MIT; build.sh builds it). The take's datasheet and the Refiner offer the suggested size first: large where it runs on a card of 8 GB or more, small on the processor",
     "variants": [
         {"id": "small", "label": "Small", "size": "209 MB", "note": "the quick one: on the processor several times faster than the song plays",
          "files": [paths.REFINER_MIDI + "/muscriptor/v1/muscriptor-small-f16.gguf"]},
         {"id": "medium", "label": "Medium", "size": "618 MB", "note": "on the processor somewhat faster than the song plays",
          "files": [paths.REFINER_MIDI + "/muscriptor/v1/muscriptor-medium-f16.gguf"]},
         {"id": "large", "label": "Large", "size": "2.7 GB", "note": "the most exact: for a card with 8 GB of VRAM or more; on the processor about three times slower than the song",
          "files": [paths.REFINER_MIDI + "/muscriptor/v1/muscriptor-large-f16.gguf"]}]},
    # HERESY 2388 (Viktor 11.11.2026: «И оформи Refined веса в наш Models_v2 репо также»): the transcriber's Refined mode, anime-song's SheetSage2-Refined
    # with its LICENSE and NOTICE (fetch-heresy.sh --refined, at its own pin); the transcriber comes with it where it is not here (start.sh hands the
    # engine the overlay only beside SheetSage2 and MERT), and the engine lists it at its next start
    {"name": "refined", "label": "Transcriber · SheetSage2-Refined", "restart": True,
     "what": "anime-song's community fine-tune of m-a-p's SheetSage2, the Refined transcriber: not ours (CC BY-NC 4.0)",
     "variants": [{"id": "F16", "label": "F16", "size": "156 MB", "note": "and the transcriber (SheetSage2 with MERT-v2-FullSong, 1.0 GB) when it is not here",
                   "files": [paths.MISC + "/SheetSage2-Refined-F16.gguf", paths.MISC + "/SheetSage2-Refined/LICENSE", paths.MISC + "/SheetSage2-Refined/NOTICE.md"]}]},
    # HERESY 1984: the Voice upscale's FlashSR, which upbundle_job.py fetches on its first use (1611), beforehand: its tier says it
    {"name": "flashsr", "label": "Voice upscale · FlashSR",
     "what": "FlashSR (Apache-2.0, as its author stated): one of the three the Refiner's Voice upscale draws a voice's top with, beside UniverSR and Apollo-vocal; from goldhub/Ruach_Studio_Models_v2. Fetched here beforehand, it does not come on the Voice upscale's first use",
     "variants": [{"id": "all", "label": "its three weights", "size": "3.3 GB",
                   "files": [paths.REFINER_UPBUNDLE + "/flashsr/weights/student_ldm.pth", paths.REFINER_UPBUNDLE + "/flashsr/weights/sr_vocoder.pth", paths.REFINER_UPBUNDLE + "/flashsr/weights/vae.pth"]}]},
    # HERESY 1869 (Viktor 29.10.2026: «То предупреждение по ограничению использования весов H3 в некоторых странах перенеси в Движок к месту загрузки
    # компонентов H3»): the Videographer's moving pictures, its licence said here, where it is fetched (fetch-heresy.sh --h3)
    {"name": "h3", "label": "Videographer · MiniMax H3",
     "licence": {"name": "MiniMax H3 Community License", "url": "https://huggingface.co/MiniMaxAI/MiniMax-H3/blob/42ed227ee7df40d41602854ae760620d6eb651fe/LICENSE",
                 "terms": "not on machines in the United States, the European Union, the United Kingdom or South Korea; commercial use above its threshold needs MiniMax's own licence"},
     "access": [["Comfy-Org/MiniMax-H3", "README.md"], ["FastVideo/FastVideo-FastH3-Comfy", "README.md"], ["MiniMaxAI/MiniMax-H3", "LICENSE"]],
     "what": "MiniMax H3 (MiniMax) as Comfy-Org packs it: the Videographer's moving pictures, a shot at a time on a card of 24 GB, the shot's picture its first frame. Its licence (the MiniMax H3 Community License) does not allow running it on your own machines in the United States, the European Union, the United Kingdom or South Korea, and commercial use beyond the threshold it names needs MiniMax's own licence. Where you run it and what you make with it is yours to answer for: read the licence before you fetch it",
     "variants": [
         {"id": "int8", "label": "int8", "size": "69 GB", "note": "the Studio's own: a card of 24 GB and 64 GB of RAM", "files": [paths.VIDEO_H3 + '/diffusion_models/minimax_h3_fl2va_pruned_int8_convrot.safetensors', paths.VIDEO_H3 + '/diffusion_models/minimax_h3_ref2va_pruned_int8_convrot.safetensors', paths.VIDEO_H3 + '/text_encoders/qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors', paths.VIDEO_H3 + '/vae/minimax_h3_video_vae_fp16.safetensors', paths.VIDEO_H3 + '/vae/minimax_h3_audio_vae_fp32.safetensors', paths.VIDEO_H3 + '/original/FL2VA/text_encoder/config.json']},
         {"id": "all", "label": "All int8 tiers", "size": "201 GB", "note": "both modes whole and pruned, FastH3, ControlNet Union and the effects too", "files": [paths.VIDEO_H3 + '/diffusion_models/minimax_h3_fl2va_pruned_int8_convrot.safetensors', paths.VIDEO_H3 + '/diffusion_models/minimax_h3_ref2va_pruned_int8_convrot.safetensors', paths.VIDEO_H3 + '/text_encoders/qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors', paths.VIDEO_H3 + '/vae/minimax_h3_video_vae_fp16.safetensors', paths.VIDEO_H3 + '/vae/minimax_h3_audio_vae_fp32.safetensors', paths.VIDEO_H3 + '/original/FL2VA/text_encoder/config.json', paths.VIDEO_H3 + '/diffusion_models/fastvideo_fasth3_8step_v2_pruned_int8_convrot.safetensors', paths.VIDEO_H3 + '/diffusion_models/minimax_h3_fl2va_int8_convrot.safetensors', paths.VIDEO_H3 + '/diffusion_models/minimax_h3_ref2va_int8_convrot.safetensors', paths.VIDEO_H3 + '/text_encoders/qwen3vl_32b_minimax_h3_int8_convrot.safetensors', paths.VIDEO_H3 + '/model_patches/minimax_h3_fun_controlnet_union_2.0_pruned_int8_convrot.safetensors']},
         {"id": "bf16", "label": "BF16", "size": "478 GB", "note": "unquantized, for cards of 80 GB; on 24 GB only streamed from RAM, slowly", "files": [paths.VIDEO_H3 + '/diffusion_models/minimax_h3_fl2va_pruned_int8_convrot.safetensors', paths.VIDEO_H3 + '/diffusion_models/minimax_h3_ref2va_pruned_int8_convrot.safetensors', paths.VIDEO_H3 + '/text_encoders/qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors', paths.VIDEO_H3 + '/vae/minimax_h3_video_vae_fp16.safetensors', paths.VIDEO_H3 + '/vae/minimax_h3_audio_vae_fp32.safetensors', paths.VIDEO_H3 + '/original/FL2VA/text_encoder/config.json', paths.VIDEO_H3 + '/diffusion_models/fastvideo_fasth3_8step_v2_pruned_int8_convrot.safetensors', paths.VIDEO_H3 + '/diffusion_models/minimax_h3_fl2va_int8_convrot.safetensors', paths.VIDEO_H3 + '/diffusion_models/minimax_h3_ref2va_int8_convrot.safetensors', paths.VIDEO_H3 + '/text_encoders/qwen3vl_32b_minimax_h3_int8_convrot.safetensors', paths.VIDEO_H3 + '/model_patches/minimax_h3_fun_controlnet_union_2.0_pruned_int8_convrot.safetensors', paths.VIDEO_H3 + '/diffusion_models/minimax_h3_fl2va_bf16.safetensors', paths.VIDEO_H3 + '/diffusion_models/minimax_h3_ref2va_bf16.safetensors', paths.VIDEO_H3 + '/text_encoders/qwen3vl_32b_minimax_h3_bf16.safetensors']}]},
    # HERESY 1876a (Viktor 29.10.2026: «SeedVR2 обе 3B и 7B просчитай по ресурсам… Прикручиваем в загрузчик оба веса»): the Videographer's upscaler
    {"name": "upscaler", "label": "Videographer · SeedVR2 upscaler",
     "what": "SeedVR2 (ByteDance, Apache-2.0) as numz packs it: the Videographer's upscaler, a shot's video to 1080p or 1440p in one step, the details made anew. Measured on an RTX 3090, 107 frames of 768p: 3B to 1080p in 284 s, 7B sharp in 367 s, 7B sharp to 1440p in 592 s",
     "variants": [
         {"id": "3b", "label": "3B", "size": "7.3 GB", "note": 'the quick one: 18.6 GB of a card at 1080p, 10 GB of RAM', "files": [paths.SEEDVR2 + '/seedvr2_ema_3b_fp16.safetensors', paths.SEEDVR2 + '/ema_vae_fp16.safetensors']},
         {"id": "7b", "label": "7B sharp", "size": "17 GB", "note": "the Studio's own: 20 GB of a card at 1080p (16 of its blocks in RAM), 21 GB of RAM; 1440p fits too", "files": [paths.SEEDVR2 + '/seedvr2_ema_7b_sharp_fp16.safetensors', paths.SEEDVR2 + '/ema_vae_fp16.safetensors']},
         {"id": "all", "label": "All", "size": "40.2 GB", "note": '3B, 7B sharp and 7B', "files": [paths.SEEDVR2 + '/seedvr2_ema_3b_fp16.safetensors', paths.SEEDVR2 + '/seedvr2_ema_7b_sharp_fp16.safetensors', paths.SEEDVR2 + '/seedvr2_ema_7b_fp16.safetensors', paths.SEEDVR2 + '/ema_vae_fp16.safetensors']}]},
    {"name": "listener", "label": "Style listener",
     "what": "Qwen2.5-Omni-7B: hears the songs of a training set and writes each one's style tags; the GGUF ones run through llama.cpp (vendor/llama.cpp, built by you on Linux; the Windows package brings it)",
     "variants": [
         {"id": "Q8_0", "size": "9.6 GB", "note": "10.3 GB of VRAM when it listens", "files": [OMNI + "Qwen2.5-Omni-7B-Q8_0.gguf", PROJ]},
         {"id": "Q5_K_M", "size": "6.9 GB", "note": "8.0 GB of VRAM when it listens", "files": [OMNI + "unsloth/Qwen2.5-Omni-7B-Q5_K_M.gguf", PROJ]},
         {"id": "Q4_K_M", "size": "6.2 GB", "note": "7.3 GB of VRAM when it listens", "files": [OMNI + "Qwen2.5-Omni-7B-Q4_K_M.gguf", PROJ]},
         {"id": "bf16", "size": "22 GB", "note": "18.3 GB of VRAM when it listens: a 24 GB card",
          "files": [paths.LISTENER + "/Qwen2.5-Omni-7B/model.safetensors.index.json"]}]},
    None,   # the artwork's, by the biggest card here (below)
    {"name": "qwen", "label": "Qwen painters",
     "what": "the Artist's Qwen-Image painters: 2512 with Lightning's 8 steps (Apache-2.0: its parts from Qwen, the transformer as GGUF) and 2.1 (Qwen's research licence)",
     "variants": [
         {"id": "2512-q4", "label": "Qwen-Image 2512 Q4", "size": "31 GB",
          "note": "31 GB fetched, its text encoder (16.6 GB) among it: the encoder reads the prompt and leaves the card, then the painter takes about 15 GB; for a card of 16 GB (below 20 GB the encoder reads on the processor: 17 GB of RAM); about two minutes a cover on a 3090; less when some of it is here",
          "files": Q2512_PARTS + [Q2512 + "gguf/qwen-image-2512-Q4_K_M.gguf"]},
         {"id": "2512-q6", "label": "Qwen-Image 2512 Q6", "size": "34.5 GB", "note": "its text encoder among it, gone from the card before the painter comes: the painter takes about 20 GB, for a card of 20 GB; less when some of it is here",
          "files": Q2512_PARTS + [Q2512 + "gguf/qwen-image-2512-Q6_K.gguf"]},
         {"id": "2.1", "label": "Qwen-Image 2.1", "size": "33.1 GB",
          "note": "under Qwen's research licence: research and evaluation only, not for commercial use (a cover for a song that is sold is commercial use); a card of 24 GB, about two minutes a picture",
          "files": QWEN21}]},
    # HERESY 1347 (Viktor: «Залей в него все модели диффузные… и LoRA адаптеры, и настрой выборочное скачивание прямо в студии Художника»)
    {"name": "qwen-fine", "label": "Qwen fine-tunes",
     "what": "the fp8 fine-tunes of Qwen-Image 2512 for finished realism (a card of 24 GB), from goldhub/Ruach_Studio_Models_v2, shared there by their authors' leave (Civitai: share and sell)",
     "variants": [
         {"id": "jibmix-v6", "label": "Jib Mix Qwen v6 by J1B", "size": "20.4 GB", "note": "and Qwen-Image 2512's parts (17.7 GB) when they are not here",
          "files": [QFINE + "JibMix QW2512 v6 fp8.safetensors"] + Q2512_PARTS},
         {"id": "intorealism-v1", "label": "IntoRealism Qwen v1 by enzino", "size": "20.4 GB", "note": "and Qwen-Image 2512's parts (17.7 GB) when they are not here",
          "files": [QFINE + "IntoRealism QW2512 v1 fp8.safetensors"] + Q2512_PARTS},
         {"id": "real-v2", "label": "Real-Qwen-Image v2 by wikeeyang", "size": "20.4 GB", "note": "and Qwen-Image 2512's parts (17.7 GB) when they are not here",
          "files": [QFINE + "Real QW2512 v2 fp8.safetensors"] + Q2512_PARTS},
         {"id": "base-fp8", "label": "Qwen-Image 2512 itself in fp8", "size": "20.4 GB", "note": "and Qwen-Image 2512's parts (17.7 GB) when they are not here",
          "files": [QFINE + "BASE QW2512 fp8_e4m3fn.safetensors"] + Q2512_PARTS}]},
    {"name": "art-loras", "label": "Artist's adapters",
     "what": "adapters for the Artist's painters, from goldhub/Ruach_Studio_Models_v2, shared there by their authors' leave (Civitai: share and sell; Sketch Smudge and Lightning Apache-2.0): Fantasy ArtStyle, Frank Frazetta, GPT-Image-2 Anime and Lenovo UltraReal for Qwen-Image 2.1; Film Photography, Photostyle by Sean Archer, Sketch Smudge and Lightning in 4 and 8 steps for 2512",
     "variants": [{"id": "all", "label": "ten adapters", "size": "7.5 GB", "files": ART_LORAS}]},
    # 12.11.2026: the sizes with the Russian and Belarusian stresses (0.35 GB with the Ukrainian), by the pinned lists
    # HERESY 2374 (Viktor 11.11.2026: the Narrator public in 2.0.7, «под ключ»): Drama 3 as our GGUF with its licence files, and the Ukrainian
    # stresses; audio.cpp's server is built by tools/narrator-setup.sh, which fetch-heresy.sh --narrator runs when it is not here
    {"name": "narrator", "label": "Narrator · Fish Audio Drama 3",
     "what": "Fish Audio Drama 3 (35B MoE, 3B active) as Ruach Studio's GGUF quants for audio.cpp, from goldhub/Ruach_Studio_Models_v2 with its LICENSE and NOTICE (Fish Audio Community License 1.0: free under USD 500,000 of yearly revenue, no hosted TTS or voice-cloning service for others, no voice of a real person cloned without consent, nothing it makes used to train another model; Built with Fish Audio), the Ukrainian stresses (lang-uk, from ULIF's Dictionaries of Ukraine, MIT) the Russian ones (every form of A. A. Zaliznyak's Grammatical Dictionary, from gramdict, CC BY-NC 4.0: non-commercial use only) and the Belarusian ones (GrammarDB of the Belarusian NLP community, CC BY-SA 4.0). audio.cpp's server (Apache-2.0, vendored in build/audio.cpp) is built once after the download: the CUDA toolkit for a card, else the processor",
     "variants": [
         {"id": "Q4_K", "label": "Q4_K", "size": "24.9 GB", "note": "the quickest: a card of 24 GB alone, or 16 GB with 13 GB of RAM, or 8 GB with 22 GB of RAM",
          "files": [paths.NARRATOR + "/drama-3-gguf/drama-3-experts-Q4_K-backbone-Q8_0.gguf", paths.NARRATOR + "/drama-3-gguf/LICENSE",
                    paths.NARRATOR + "/drama-3-gguf/NOTICE", paths.NARRATOR + "/dicts/uk/forms.sqlite",
                    paths.NARRATOR + "/dicts/ru/forms.sqlite", paths.NARRATOR + "/dicts/be/forms.sqlite"]},
         {"id": "Q6_K", "label": "Q6_K", "size": "33.3 GB", "note": "a 24 GB card with 14 GB of RAM, or 8 GB with 30 GB of RAM",
          "files": [paths.NARRATOR + "/drama-3-gguf/drama-3-experts-Q6_K-backbone-Q8_0.gguf", paths.NARRATOR + "/drama-3-gguf/LICENSE",
                    paths.NARRATOR + "/drama-3-gguf/NOTICE", paths.NARRATOR + "/dicts/uk/forms.sqlite",
                    paths.NARRATOR + "/dicts/ru/forms.sqlite", paths.NARRATOR + "/dicts/be/forms.sqlite"]},
         {"id": "Q8_0", "label": "Q8_0", "size": "41.1 GB", "note": "the fullest: a card of 8 GB with 40 GB of RAM, or the processor with 44 GB",
          "files": [paths.NARRATOR + "/drama-3-gguf/drama-3-Q8_0.gguf", paths.NARRATOR + "/drama-3-gguf/LICENSE",
                    paths.NARRATOR + "/drama-3-gguf/NOTICE", paths.NARRATOR + "/dicts/uk/forms.sqlite",
                    paths.NARRATOR + "/dicts/ru/forms.sqlite", paths.NARRATOR + "/dicts/be/forms.sqlite"]}]},
    # HERESY 1303: MERT-v2-FullSong comes with the base (2.5 GB): the set's latent cache needs it; 1445: all three from v2, unchanged
    {"name": "trainer", "label": "LoRA trainer's base",
     "what": "Comfy-Org's YuE2 for the Trainer, with Mothersuperior's tokenizer head and m-a-p's MERT-v2-FullSong (the set's latent cache hears with it), from goldhub/Ruach_Studio_Models_v2 (CC BY-NC 4.0)",
     "variants": [
         {"id": "bf16", "size": "10.5 GB", "note": "trains on unquantized weights; MERT-v2-FullSong's 2.5 GB and the tokenizer head's 0.2 GB among them, less when they are here",
          "files": [paths.COMFY + "/checkpoints/yue2_3b_bf16.safetensors", paths.MISC + "/MERT-v2-FullSong/model.safetensors", TRAINER_HEAD]},
         {"id": "int8", "size": "6.7 GB", "note": "for a smaller card; MERT-v2-FullSong's 2.5 GB and the tokenizer head's 0.2 GB among them, less when they are here",
          "files": [paths.COMFY + "/checkpoints/yue2_3b_int8_convrot.safetensors", paths.MISC + "/MERT-v2-FullSong/model.safetensors", TRAINER_HEAD]},
         # HERESY 3277 (the night's leftover of 04.12.2026: «Строка скачки файла тренера 4.6B. В скачке Студии её нет»): the 4.6B's own trainer
         # file, where lab/training.py reads it for a run on YuE2-RS-FTW-4.6B (trainer_bases.py), from its own repo at its pin
         {"id": "ftw-bf16", "label": "YuE2-RS-FTW-4.6B bf16", "size": "12.5 GB",
          "note": "the Studio's default model's own trainer file, from goldhub/YuE2-RS-FTW-4.6B_v2 (CC BY-NC-SA 4.0): the Trainer's Base offers YuE2-RS-FTW-4.6B with it; MERT-v2-FullSong's 2.5 GB and the tokenizer head's 0.2 GB among them, less when they are here",
          "files": [paths.COMFY + "/checkpoints/yue2_rs_ftw_4.6b_bf16.safetensors", paths.MISC + "/MERT-v2-FullSong/model.safetensors", TRAINER_HEAD]}]},
]
# HERESY 1425 (Viktor 13.10.2026: «В МОДЕЛЯХ и LoRA только Krea 2 Muse доступна, тогда как выше я могу выбрать из полного списка»):
# the row named by its painter, beside «Qwen painters»; Engine → Artwork chooses among the painters these rows fetch
ARTWORK_BIG = {"name": "artwork", "label": "Covers' helpers",   # HERESY 1428: Krea 2 gone; what came with it and every painter uses
               "what": "the prompt writer (Qwen3-4B-Instruct-2507, Apache-2.0) that writes a picture's prompt from the song, and the content filter (Falconsai/nsfw_image_detection, Apache-2.0) every picture passes; the painters are the Qwen ones below",
               "variants": [{"id": "all", "label": "the prompt writer and the filter", "size": "8.4 GB", "note": "less when some of it is here", "files": HELPERS}]}

LINE = re.compile(r"^(here|differs|missing|fetched|unknown|failed)\s+(.*)$")
SUM = re.compile(r"^here (\d+) · unknown (\d+) · differs (\d+) · fetched (\d+) · missing (\d+) · failed (\d+)$")
JOB = {}
LOCK = threading.Lock()
PROC = [None]                       # HERESY 3574: the downloader under way, for Stop
_BIG = []


def _biggest_card_mb():
    """The biggest card's memory, as fetch-heresy.sh --artwork judges it (0 without nvidia-smi); asked once. HERESY 3574: a driver that did not answer is
    asked again next time: its 0 MB was kept until the lab's restart, and every tier said «it needs a card» beside a 3090."""
    if not _BIG:
        try:
            _BIG.append(max([int(r[0]) for r in winx.smi_rows("memory.total") if r[0].isdigit()] or [0]))
        except RuntimeError as e:
            if not winx.no_card(e):
                return 0
            _BIG.append(0)
    return _BIG[0]


def _ram_mb():
    try:
        return winx.meminfo_mb()[1]
    except (OSError, ValueError, ImportError):
        return 0


_HFX = []


def _by_content(kit, want):
    """HERESY 1441: an adapter known by its content (tools/hf_expect.py's own finder): under its family's folder, renamed or moved."""
    if not _HFX:
        try:
            import importlib.util
            spec = importlib.util.spec_from_file_location("hf_expect", kit / "tools" / "hf_expect.py")
            m = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(m)
            _HFX.append(m)
        except (OSError, ImportError, SyntaxError):
            _HFX.append(None)
    m = _HFX[0]
    if m is None or not hasattr(m, "find_by_content"):
        return False
    ids = m.load_ids()
    hit = m.find_by_content(str(kit / os.path.dirname(want["path"])), want.get("size"), want.get("sha256"), want.get("tensors"), ids)
    m.save_ids(ids)
    return bool(hit)


def _here(kit, files):
    for rel in files:
        if isinstance(rel, dict):                    # HERESY 1441: known by its content
            f = kit / rel["path"]
            if not (f.is_file() and f.stat().st_size == rel.get("size", f.stat().st_size)) and not _by_content(kit, rel):
                return False
            continue
        f = kit / rel
        try:
            if not f.is_file() or f.stat().st_size == 0:
                return False
            if rel.endswith(".safetensors.index.json"):          # every shard its index names
                shards = set(json.loads(f.read_text(encoding="utf-8")).get("weight_map", {}).values())
                if not shards or any(not (f.parent / s).is_file() or (f.parent / s).stat().st_size == 0 for s in shards):
                    return False
        except (OSError, ValueError):
            return False
    return True


def _extras(kit):
    out = []
    for e in EXTRAS:
        e = e or ARTWORK_BIG                        # HERESY 1405: any card (SDXL gone)
        out.append(dict({k: v for k, v in e.items() if k != "variants"},
                        variants=[dict({k: v for k, v in x.items() if k != "files"}, here=_here(kit, x["files"])) for x in e["variants"]]))
        if e["name"] == "muscriptor":               # HERESY 1834: the size the row offers first
            import muscriptor
            out[-1]["suggest"] = muscriptor.suggest(kit)
    return out


def _root_forms(kit, nt=None):
    r"""HERESY 3471 (the audit of 17.12.2026): every way a line may name the Studio's folder: as given and as resolved, each with either slash, as
    Windows' long-path form \\?\D:\... (\\?\UNC\server\... for a share), and as Git Bash's MSYS form /d/... (a drive letter as the first folder);
    with its separator after it, the longest first. nt: Windows' forms too (by default where the lab runs on Windows)."""
    nt = os.name == "nt" if nt is None else nt
    out = set()
    for root in {str(kit), os.path.realpath(kit)}:
        root = root.rstrip("/\\") or root
        if root.startswith("\\\\?\\UNC\\"):
            root = "\\\\" + root[8:]
        elif root.startswith(("\\\\?\\", "//?/")):
            root = root[4:]
        bases = {root}
        if nt:
            back, fwd = root.replace("/", "\\"), root.replace("\\", "/")
            if len(fwd) >= 3 and fwd[0] == "/" and fwd[1].isalpha() and fwd[2] == "/":   # given as /d/...: its D: forms
                fwd = fwd[1].upper() + ":" + fwd[2:]
                back = fwd.replace("/", "\\")
            bases |= {back, fwd}
            if len(fwd) >= 2 and fwd[1] == ":" and fwd[0].isalpha():   # D:/RuachStudio: \\?\D:\RuachStudio and /d/RuachStudio
                bases |= {"\\\\?\\" + back, "/" + fwd[0].lower() + fwd[2:]}
            elif fwd.startswith("//"):                                 # \\server\share: \\?\UNC\server\share
                bases |= {"\\\\?\\UNC\\" + back[2:]}
        for b in bases:
            out |= {b + "/", b + "\\"}
    return sorted(out, key=len, reverse=True)


def _strip(kit, text, nt=None):
    r"""The Studio's folder taken out of a downloader's line, in whatever form the line names it (HERESY 2983: either slash; 3471: \\?\, the MSYS
    /d/... of Git Bash, the drive letter in either case on Windows)."""
    nt = os.name == "nt" if nt is None else nt
    return re.sub("|".join(re.escape(f) for f in _root_forms(kit, nt)), "", text, flags=re.IGNORECASE if nt else 0)


def _last_run(kit):
    """The last whole run's verdicts (tmp/fetch-heresy.list): parts, each with its rows; None before the first."""
    f = kit / "tmp" / "fetch-heresy.list"
    try:
        lines = f.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return None
    parts, counts, mode, at, cur = [], None, "", int(f.stat().st_mtime), None
    for line in lines:
        cols = line.split("\t")
        if len(cols) < 3:
            continue
        st, what, words = cols[0], _strip(kit, cols[1]), _strip(kit, cols[2])
        if st == "##":
            cur = {"part": what, "label": words, "size": parts_of(kit).get(what, ""), "rows": []}   # HERESY 1794: the fine-tune's at its quant
            parts.append(cur)
        elif st == "#sum":
            n = what.split()
            if len(n) == 6:
                counts = dict(zip(("here", "unknown", "differs", "fetched", "missing", "failed"), map(int, n)))
            m = words.split()
            mode, at = (m[0] if m else ""), (int(m[1]) if len(m) > 1 and m[1].isdigit() else at)
        elif cur is not None:
            cur["rows"].append({"state": st, "text": (what + " " + words).strip()})
    return {"parts": parts, "counts": counts, "mode": mode, "at": at}


def _free(kit):
    try:
        return shutil.disk_usage(kit).free      # HERESY 2924 (issue 15): os.statvfs is POSIX only; on Linux this is its f_bavail × f_frsize
    except OSError:
        return None


def _bash():
    """HERESY 2924 (GitHub issue 15): the bash fetch-heresy.sh runs under. Linux and macOS: bash. Windows: Git for Windows' own (the git on PATH,
    then its usual homes), never C:\\Windows\\System32\\bash.exe nor WindowsApps' (those are WSL's door: the script would run in Linux against
    Windows paths); None when there is none."""
    if os.name != "nt":
        return "bash"
    seen = []
    git = shutil.which("git")
    if git:                                     # ...\Git\cmd\git.exe or ...\Git\bin\git.exe: its bash in ...\Git\bin
        seen.append(os.path.join(os.path.dirname(os.path.dirname(git)), "bin", "bash.exe"))
    for v, tail in (("ProgramFiles", "Git"), ("ProgramW6432", "Git"), ("ProgramFiles(x86)", "Git"), ("LOCALAPPDATA", os.path.join("Programs", "Git"))):
        if os.environ.get(v):
            seen.append(os.path.join(os.environ[v], tail, "bin", "bash.exe"))
    w = shutil.which("bash")
    if w and not any(x in w.lower().replace("/", "\\") for x in ("\\system32\\", "\\windowsapps\\")):   # either slash
        seen.append(w)
    return next((b for b in seen if os.path.isfile(b)), None)


def _job_view(kit):
    with LOCK:
        if not JOB:
            return None
        j = {k: v for k, v in JOB.items() if k not in ("lines", "free0")}
        j["lines"] = JOB["lines"][-200:]
        if JOB["status"] == "running" and JOB.get("free0") is not None:
            now = _free(kit)
            j["written"] = max(0, JOB["free0"] - now) if now is not None else None   # the disk's free room it took so far
    return j


# HERESY 3095 (Viktor 28.11.2026: «в попапе апдейтов подумай уведомление по дополнительным моделям, их скачиваниям и т.п., чтобы чел был уведомлён, что
# апдейт принёс более широкий функционал»): the opt-in parts (Engine → Models and LoRAs, never fetched at start) by the release that first brought
# each, and what each unlocks. The one place the page's window after an update reads (GET /weights → optional): a part the release before this one
# did not have, not here yet, is said once in a few words with its size and the way to Engine → Models. A new opt-in part is a line here, no text per release
OPTIONAL = {
    "stemmers": {"since": "2.1.0-rc4", "label": "Stemmer engines", "unlocks": "six and eight stems, and a separator of your choice for each stage in the Refiner's Stems node"},
}


def _optional_here(kit, part):
    """every file of an opt-in part here at its size (only the parts whose files the lab lists; any other: not known, so said not here)"""
    if part == "stemmers":
        import stem_engines
        root = paths.at(paths.REFINER_SEPARATION, kit)
        for files in list(stem_engines.WEIGHTS.values()) + list(stem_engines.BASE.values()):
            for rel, size, *_rest in files:
                try:
                    if (root / rel).stat().st_size != size:
                        return False
                except OSError:
                    return False
        return True
    return False


def optional_parts(kit):
    """HERESY 3095: [{part, label, size, since, unlocks, here}] for the page's window after an update"""
    sizes = parts_of(kit)
    return [{"part": k, "label": o["label"], "size": sizes.get(k, ""), "since": o["since"], "unlocks": o["unlocks"], "here": _optional_here(kit, k)}
            for k, o in OPTIONAL.items()]


def listing(kit):
    script = kit / "heresy" / "fetch-heresy.sh"
    return {"script": script.is_file(), "last": _last_run(kit), "extras": _extras(kit), "parts": parts_of(kit),   # HERESY 1794
            "tiers": tiers(kit), "free": _free(kit), "spare": SPARE,      # HERESY 1984
            "optional": optional_parts(kit),                           # HERESY 3095: the update's window
            "job": _job_view(kit), "now": int(time.time())}


def running():
    with LOCK:
        return bool(JOB) and JOB.get("status") == "running"


# HERESY 1984 (Viktor 01.11.2026: «разложил честную таблицу по объёмам данных, скачиваемых на машину пользователя, по разным уровням… и в Движке
# может даже оформить скачивание скопом по тем же Tiers, замеряя свободное место на диске и честно предупреждая о нестаче места на диске»): a tier is a
# room's models at the variants this machine's biggest card takes, as launcher/extras.sh chooses them. What is here counts nothing; a variant not
# whole counts whole (so «up to»). A tier is fetched item by item, and only when the disk has room for what is not here and SPARE beside it.
SPARE = 2e9
IRAE_SETS = ["IRAE", "IRAEv2", "IRAEv3", "IRAE-IR", "IRAE-IRv2"]
TIERS = [
    {"id": "narrator", "label": "Narrator", "what": "Fish Audio Drama 3 at Q8_0 on a card of 24 GB or more, else Q4_K, with its licence files and the stresses; audio.cpp's server built after it on Linux, brought by the Windows package"},   # HERESY 2374; 2441
    {"id": "writer", "label": "Writer", "what": "the Writer's own language model on this machine, through llama.cpp's llama-server (launcher/extras.sh builds it on Linux; the Windows package brings it)"},
    {"id": "refiner", "label": "Refiner", "what": "sound to MIDI (MuScriptor) and the Voice upscale's FlashSR, which else comes on its first use"},
    {"id": "artist", "label": "Artist", "what": "the covers' helpers and the Qwen-Image 2512 painter with Lightning's 8 steps"},
    {"id": "videographer", "label": "Videographer", "what": "MiniMax H3 for the moving shots and SeedVR2 7B sharp to upscale them; the shots' pictures are the Artist's"},
    {"id": "trainer", "label": "LoRA Trainer", "what": "the trainer's base and the style listener that tags a set's songs"},
    {"id": "merges", "label": "Sound engines", "what": "every merge beside the default (YuE2-RS-FTW-4.6B from 2.1.0): IRA, the five IRAE, the seven RS-FW and both RS-TW, at the quant of the backbone here"},   # HERESY 2074; 3140
]


def _entry(name):
    return next(e for e in [x or ARTWORK_BIG for x in EXTRAS] if e["name"] == name)


def _picks(kit, tid):
    """The items [(extra, variant)] a tier takes on this machine, and why it takes none ("" when it takes some)."""
    v = _biggest_card_mb()
    if tid == "writer":
        # HERESY 3574 (A-120: «it needs a card of 8 GB» beside a writer that stood here and answered): since 2463 it runs on the processor where no card
        # has room, the compact one there, in 8 GB of the machine's memory
        return ([("writer", "quality" if v >= 11500 else "compact")], "") if v >= 7500 or _ram_mb() >= 11500 else ([], "a card of 8 GB, or 12 GB of RAM")
    if tid == "refiner":
        import muscriptor
        return [("muscriptor", muscriptor.suggest(kit)), ("flashsr", "all")], ""
    if tid == "artist":
        # HERESY 3595: 39 GB were offered to a computer whose Artist cannot paint, and the Trainer's 13 where no run can start
        return ([("artwork", "all"), ("qwen", "2512-q6" if v >= 23000 else "2512-q4")], "") if v else ([], "an NVIDIA card")
    if tid == "videographer":
        return ([("h3", "int8"), ("upscaler", "7b")], "") if v >= 23000 else ([], "a card of 24 GB and 64 GB of RAM")
    if tid == "trainer":
        if sys.platform != "linux":                  # HERESY 3595: a run is a systemd unit
            return [], "a computer with Linux"
        # HERESY 3281 (Viktor 04.12.2026: «База у Тренера по умолчанию - 4.6B»): on a card of 24 GB the 4.6B's own trainer file (3277), the Trainer's
        # default base; a smaller card the 3B's int8, as before (the 3B's bf16 stays a variant of its own). HERESY 3491: the default by trainer_bases.py
        return [("trainer", trainer_bases.BASES[trainer_bases.DEFAULT]["pack"] if v >= 23000 else "int8"), ("listener", "Q8_0" if v >= 12000 else "Q4_K_M")], ""
    if tid == "narrator":                            # HERESY 2374: the quickest quant on any card (more of it in RAM where the card is smaller)
        # HERESY 2441 (Viktor 12.11.2026: «Да, Драму по умолчанию Q8_0 скачиваем, если тем более 24GB VRAM есть на машине»): Q8_0, the room's default
        # (2435), on a card of 24 GB (a 3090 says 24576 MiB, so 23000 as the other tiers judge it); a smaller card, an Intel card (its tier reads
        # Q4_K only, and nvidia-smi does not see it) or none: Q4_K
        return [("narrator", "Q8_0" if v >= 23000 else "Q4_K")], ""
    q = fw_quant(kit) or "Q6_K"                      # merges: none at Q5_K_M, the nearest above it
    # HERESY 2074 (Viktor 05.11.2026: «Давай, быстрецом гоним всё до и для среза 2.0.6»): the install brings RS-TW 2.0x0.75 now (2065), not RS-FW 2.4x0.75:
    # the room takes all seven RS-FW and RS-TW's other merge, 2.0x0.9. HERESY 3140: the 4.6B is the default now, so both RS-TW merges
    return ([("ira", q)] + [("irae", f"{n}-{q}") for n in IRAE_SETS] + [("fw", f"{m}-{q}") for m in FW_MERGES]
            + [("tw", f"{m}-{q}") for m in TW_MERGES]), ""


def tiers(kit):
    """The tiers on this machine: each its items (label, variant, size, here), what is not here (need, bytes) and the whole (total)."""
    out = []
    for t in TIERS:
        picks, why = _picks(kit, t["id"])
        items = []
        for name, vid in picks:
            e = _entry(name)
            x = next(y for y in e["variants"] if y["id"] == vid)
            items.append({"extra": name, "variant": vid, "label": e["label"], "vlabel": x.get("label") or vid, "size": x["size"],
                          "bytes": _bytes(x["size"]) or 0, "here": _here(kit, x["files"])})
        out.append(dict(t, items=items, why=why, need=sum(i["bytes"] for i in items if not i["here"]), total=sum(i["bytes"] for i in items)))
    return out


def _fetch_tier(kit, tid, token=None):
    t = next((x for x in tiers(kit) if x["id"] == tid), None)
    if t is None:
        raise ValueError("a tier is " + ", ".join(x["id"] for x in TIERS))
    if not t["items"]:
        raise ValueError(f"the {t['label']} tier needs {t['why']}: none of it is fetched on this machine")
    todo = [i for i in t["items"] if not i["here"]]
    if not todo:
        raise ValueError(f"all of the {t['label']} tier is here")
    free = _free(kit)
    if free is not None and t["need"] + SPARE > free:
        raise ValueError(f"not enough room on this disk: the {t['label']} tier takes up to {t['need'] / 1e9:.1f} GB and 2 GB to spare, "
                         f"{free / 1e9:.1f} GB are free")
    _reach(kit)
    runs = [_args({i["extra"]: i["variant"]})[0] for i in todo]
    return _start(kit, runs, f"the {t['label']} tier", "fetch", False, {"tier": tid}, t["need"], token)


NAMES = {"extras": "our decoders", "decoder": "the Studio's decoder", "whisper": "Whisper", "stems": "the stems' models", "upscale": "UniverSR",
         "loras": "the LoRAs", "fw": "the Studio's default model", "transcriber": "the transcriber",
         "programs": "the Windows programs (FFmpeg, FluidSynth)", "nam": "the NAM amps",
         "stemmers": "the stemmer engines and six and eight's own"}   # HERESY 1794; 08.11.2026; 2989; 2994; 3085; 3093


def _args(body):
    """fetch-heresy.sh's arguments and the run's name for a POST /weights/fetch body; ValueError for anything else."""
    part = str(body.get("part", "") or "")
    if part == "missing":
        return [], "what is missing"
    if part in PARTS or part in ("fw", "programs"):   # HERESY 1794: the fine-tune's part, at the backbone's quant; 2989: Windows' programs
        return ["--only", part], NAMES[part]
    for e in EXTRAS:
        name = e["name"] if e else "artwork"
        v = body.get(name)
        if v is None:
            continue
        v = str(v)
        ids = [x["id"] for x in (e or ARTWORK_BIG)["variants"]]
        if v not in ids:
            raise ValueError(f"{name} takes {', '.join(ids)}")
        x = (e or ARTWORK_BIG)["variants"]
        label = (e or ARTWORK_BIG)["label"]
        what = "the " + (label if label[:2].isupper() or label.startswith(("YuE", "LoRA")) else label[0].lower() + label[1:]) + " " + next((y.get("label") or y["id"] for y in x if y["id"] == v), v)   # 1490: «the IRA merge»; 3140: «the YuE2-RS-FTW-4.6B Q8_0»; 3277: «the LoRA trainer's base …», not «loRA»
        if name == "artwork":
            return ["--only", "none", "--artwork-q8" if v == "q8" else "--artwork", "--yes"], what
        return ["--only", "none", "--" + name, v, "--yes"], what
    if body.get("higgs") is not None:                # HERESY 3094 (Viktor 28.11.2026): the part is gone; a saved fetch of it said so, not «say what»
        raise ValueError("Higgs TTS 3 was taken out of the Studio on 28.11.2026: the Narrator reads with Fish Audio Drama 3 (Engine → Models → Narrator · Fish Audio Drama 3)")
    raise ValueError("say what to fetch: a part (missing, " + ", ".join(list(PARTS) + ["fw"]) + "), an extra (ftw, backbone, ira, irae, fw, tw, writer, muscriptor, refined, flashsr, listener, artwork, qwen, qwen-fine, art-loras, trainer, h3, upscaler, narrator) or a tier (" + ", ".join(x["id"] for x in TIERS) + ")")


def _bytes(size):
    """HERESY 1302: «7.2 GB», «56 MB» → bytes, decimal as the sizes are measured (du -sb); None where it says no number."""
    m = re.match(r"^\s*(\d+(?:\.\d+)?)\s*(GB|MB)\b", str(size or ""))
    return int(float(m.group(1)) * (1e9 if m.group(2) == "GB" else 1e6)) if m else None


def _which(body, kit=None):
    """HERESY 1302: what a fetch was asked for, for the page to draw its progress at that row ({"part": …} or {"extra": …,
    "variant": …}), and the bytes the card says it brings (None for «what is missing»: its size is not one number)."""
    part = str(body.get("part", "") or "")
    if part:
        return {"part": part}, _bytes((parts_of(kit) if kit else PARTS).get(part))   # HERESY 1794: the fine-tune's at its quant
    for e in EXTRAS:
        name = e["name"] if e else "artwork"
        if body.get(name) is None:
            continue
        v = str(body[name])
        x = (e or ARTWORK_BIG)["variants"]
        return {"extra": name, "variant": v}, _bytes(next((y["size"] for y in x if y["id"] == v), ""))
    return {}, None


# HERESY 3574 (the audit of 28.12.2026, A-56: «fetching 0 MB» for 25 minutes without a network, and nothing to stop it with): a fetch says at once that no
# server answers, gives up when the network goes in the middle (each file was tried twice, half a minute apart, one after another), and has a Stop
NO_NET = "the internet does not answer here: neither Hugging Face nor the other places the models come from could be reached. Nothing was fetched; try again when the network is back"


def _hosts(kit):
    """Whoever gives the models: Hugging Face (or the mirror the user's environment names), then the second channels' own hosts, then GitHub (some parts)."""
    out = [os.environ.get("HF_ENDPOINT") or "https://huggingface.co"]
    try:
        for line in (Path(kit) / "heresy" / "hf-channels.tsv").read_text(encoding="utf-8").splitlines():
            out += [] if line.lstrip().startswith("#") else re.findall(r"https?://[^\s/]+", line)
    except OSError:
        pass
    return list(dict.fromkeys(re.sub(r"^(https?://[^/\s]+).*$", r"\1", x) for x in out + ["https://github.com"]))


def _net(kit, wait=6.0):
    """Whether any of them takes a connection. Asked all at once; behind a proxy the machine's own connections say nothing, so it is not judged."""
    if any(os.environ.get(k) for k in ("HTTPS_PROXY", "https_proxy", "ALL_PROXY", "all_proxy")):
        return True
    got = threading.Event()
    left = []

    def ask(url):
        m = re.match(r"^(https?)://(?:[^@/]*@)?\[?([^\]/]+?)\]?(?::(\d+))?$", url)
        try:
            if m:
                socket.create_connection((m.group(2), int(m.group(3) or (443 if m.group(1) == "https" else 80))), timeout=wait).close()
                got.set()
        except OSError:
            pass
        left.pop()
        if not left:
            done.set()
    done = threading.Event()
    hosts = _hosts(kit)
    left.extend(hosts)
    for h in hosts:
        threading.Thread(target=ask, args=(h,), daemon=True).start()
    end = time.time() + wait + 1
    while time.time() < end and not got.is_set() and not done.is_set():
        got.wait(0.1)
    return got.is_set()


def _reach(kit):
    with LOCK:
        if JOB.get("status") == "running":           # said by _start as one at a time
            return
    if not _net(kit):
        raise RuntimeError(NO_NET)


def _end(why):
    """The run under way ended, whatever it is at: its downloader with all it started. False when nothing runs."""
    with LOCK:
        if JOB.get("status") != "running":
            return False
        JOB["stopping"] = JOB.get("stopping") or why
        p = PROC[0]
    if p is not None and p.poll() is None:
        def end(sig):
            try:
                winx.kill_group(p.pid, sig)
            except (OSError, subprocess.SubprocessError):
                pass
        end(signal.SIGTERM)

        def insist():                                # one that does not listen: killed after eight seconds
            try:
                p.wait(8)
            except subprocess.TimeoutExpired:
                end(getattr(signal, "SIGKILL", signal.SIGTERM))
        threading.Thread(target=insist, daemon=True).start()
    return True


def stop(kit, scope=""):
    """POST /weights/stop: the fetch (or the check) under way ended by hand. What came stays; a file cut short goes on from its part at the next fetch."""
    if scope:
        raise ValueError("a test page fetches nothing: open the Studio without ?scope= to fetch")
    if not _end("hand"):
        raise ValueError("nothing is being fetched")
    return listing(kit)


def _start(kit, args, what, kind, then_check, which=None, expect=None, token=None):
    with LOCK:
        if JOB.get("status") == "running":
            raise ValueError(f"a run is under way ({JOB.get('what')}): one at a time")
        JOB.clear()
        JOB.update(kind=kind, what=what, args=args, status="running", started=time.time(), ended=None, rc=None, lines=[],
                   counts=None, restart=False, free0=_free(kit) if kind == "fetch" else None,
                   which=which or {}, expect=expect)   # HERESY 1302
    threading.Thread(target=_run, args=(kit, args, then_check, token), daemon=True).start()   # the token in the thread's arguments, not in JOB
    return listing(kit)


def check(kit):
    if not (kit / "heresy" / "fetch-heresy.sh").is_file():
        raise FileNotFoundError("no heresy/fetch-heresy.sh in this tree")
    return _start(kit, ["--check"], "what is here", "check", False)


def fetch(kit, body, scope=""):
    if scope:
        raise ValueError("a test page fetches nothing: open the Studio without ?scope= to fetch")
    if not (kit / "heresy" / "fetch-heresy.sh").is_file():
        raise FileNotFoundError("no heresy/fetch-heresy.sh in this tree")
    body = dict(body) if isinstance(body, dict) else {}
    token = hf_access.clean(body.pop("hf_token", None))   # night 11→12.11.2026: the one-time token, this run's alone
    if body.get("tier") is not None:                # HERESY 1984: a room's models at once
        return _fetch_tier(kit, str(body["tier"]), token)
    args, what = _args(body)
    _reach(kit)
    which, expect = _which(body, kit)               # HERESY 1302: the page's progress at the row pressed (1794: the kit, for the fine-tune's size)
    # a part fetched alone leaves the whole list as it was: a check after it says where everything stands
    return _start(kit, args, what, "fetch", bool(args and args[0] == "--only" and args[1] != "none"), which, expect, token)


def access(kit, body):
    """POST /weights/access {extra, hf_token?}: each repo the extra pulls, asked once at its pin (lab/hf_access.py); its licence beside it.
    Nothing is downloaded and the token is kept nowhere."""
    body = body if isinstance(body, dict) else {}
    name = str(body.get("extra") or "")
    e = next((x for x in EXTRAS if x and x["name"] == name), None)
    if e is None:
        raise ValueError("say which extra: " + ", ".join(x["name"] for x in EXTRAS if x and x.get("access")))
    token = hf_access.clean(body.get("hf_token"))
    items = [(repo, _pin(kit, repo), path) for repo, path in e.get("access", [])]
    out = hf_access.access(items, token) if items else {"repos": [], "token": None, "ready": True}
    out.update(extra=name, licence=e.get("licence"))
    return out


def _pin(kit, repo):
    """The pinned commit of a repo (heresy/hf-revisions.txt first, then the Kit's), "main" when neither pins it."""
    for f in (kit / "heresy" / "hf-revisions.txt", kit / "tools" / "hf-revisions.txt"):
        try:
            for line in f.read_text(encoding="utf-8").splitlines():
                c = [] if line.lstrip().startswith("#") else line.split()
                if len(c) >= 2 and c[0] == repo:
                    return c[1]
        except OSError:
            continue
    return "main"


def _base_only(args):
    """HERESY 2952: a fetch the base set's own downloader (launcher/fetch_models.py) can do alone: the transcriber or its Refined mode."""
    return args in (["--only", "transcriber"], ["--only", "none", "--refined", "F16", "--yes"])


def _open(p):
    """HERESY 3574: the downloader in a group of its own, known to Stop; one asked for before it began ends it here."""
    with LOCK:
        PROC[0], late = p, bool(JOB.get("stopping"))
        JOB["lost"] = 0
    if late:
        _end("hand")
    return p


def _shut(p):
    PROC[0] = None
    return winx.end_proc(p)


def _heard(kit, line):
    """HERESY 3574: two files in a row that failed with no network behind them: the rest would fail one by one, a minute each, so the run is ended and says it."""
    if "failed once (" not in line:
        if re.match(r"^(fetched|done)\s", line):
            with LOCK:
                JOB["lost"] = 0
        return
    if _net(kit):
        return
    with LOCK:
        JOB["lost"] = JOB.get("lost", 0) + 1
        gone = JOB["lost"] >= 2
    if gone:
        _end("network")


def _left_out(kit):
    """HERESY 3539: an install that took «Sing now» has no transcriber at all, neither the F32 pair an install of everything brings nor the lighter
    Q8_0 one: the room that asks for it then fetches what was left out, the F32 pair with its Refined mode (launcher/fetch_models.py
    --transcriber-only), on every system, not the lighter pair alone."""
    here = lambda q: all((kit / paths.MISC / f"{n}-{q}.gguf").is_file() for n in ("SheetSage2", "MERT-v2-FullSong"))
    return (kit / "launcher" / "fetch_models.py").is_file() and not here("F32") and not here("Q8_0")


def _say_py(kit, env):
    """HERESY 2952 (Windows without Git for Windows, where fetch-heresy.sh has no bash): the transcriber and its Refined mode through
    launcher/fetch_models.py --transcriber-only, the base set's own downloader, its lines into JOB["lines"]; its exit status."""
    script = kit / "launcher" / "fetch_models.py"
    if not script.is_file():
        with LOCK:
            JOB["lines"].append("launcher/fetch_models.py is not here: this install cannot download without Git for Windows")
        return 1
    p = _open(subprocess.Popen([sys.executable, str(script), "--transcriber-only", "--yes"], cwd=str(kit), env=env, stdin=subprocess.DEVNULL,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace", encoding="utf-8", **winx.group_kwargs()))
    try:                                            # HERESY 3469: a throw while reading ends the run and closes its pipe
        for line in p.stdout:
            line = hf_access.scrub(_strip(kit, line.rstrip("\n")))
            _heard(kit, line)
            with LOCK:
                JOB["lines"].append(line)
                del JOB["lines"][:-1000]
                if JOB["kind"] == "fetch" and re.match(r"^done\s+" + re.escape(paths.MISC) + "/SheetSage", line):   # the engine lists them when it starts
                    JOB["restart"] = True
        p.wait()
    finally:
        rc = _shut(p)
    return rc


def _twin(kit):
    """HERESY 2983 (a tester's Windows, 24.11.2026: «Стемы … скачано 0, не удалось 2»; Viktor: «проверить загрузку и работу абсолютно всех моделей»):
    fetch-heresy.sh's twin in Python, launcher/fetch_heresy.py, which a machine with no bash runs instead: every part and extra, the same pins,
    checks, words and list; None where this install does not carry it."""
    f = kit / "launcher" / "fetch_heresy.py"
    return f if f.is_file() else None


def _say(kit, args, token=None):
    """One run of fetch-heresy.sh (HERESY 2983: of its Python twin where there is no bash) into JOB["lines"]; its exit status (0: nothing
    failed). A token goes into its environment alone."""
    env = dict(os.environ, NO_COLOR="1", HF_HUB_DISABLE_TELEMETRY="1")
    with LOCK:
        if JOB.get("stopping"):                     # HERESY 3574: stopped between two of its runs
            return -15
    if token:                                       # else whatever the user's own environment holds, as before
        env["HF_TOKEN"] = token
    bash = _bash()
    if (os.name == "nt" or sys.platform == "darwin") and _twin(kit):   # HERESY 3460 (kagefu, #42; the audit of 17.12): the twin wherever bash is not
        bash = None                                 # Linux's own: Git Bash refused a regex and runs uv's audio-separator.exe launcher; macOS's /bin/bash 3.2
                                                    # kept quotes in every path and has no mapfile. The twin is what the VM rounds drove
    if _base_only(args) and (bash is None or _left_out(kit)):   # HERESY 3539: what «Sing now» left out; 2952: the transcriber and its Refined mode come without Git for Windows too
        return _say_py(kit, env)
    twin = _twin(kit) if bash is None else None
    if bash is None and twin is None:               # HERESY 2924: Windows without Git for Windows; said, not a crash
        with LOCK:
            JOB["lines"] += ["On Windows the Weights panel downloads through the bash of Git for Windows, or through launcher/fetch_heresy.py, and this",
                             "install has neither. Install Git for Windows (https://git-scm.com/download/win), or unpack the Studio's package again,",
                             "then press again. The models a song needs come without them too:",
                             "    .venv\\Scripts\\python launcher\\fetch_models.py"]
        return 1
    if twin:                                        # HERESY 2983: its words in UTF-8, read as UTF-8 (a Windows pipe is the system's code page)
        env.update(PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    cmd = [sys.executable, str(twin)] + args if twin else [bash, str(kit / "heresy" / "fetch-heresy.sh")] + args
    p = _open(subprocess.Popen(cmd, cwd=str(kit), env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                               errors="replace", encoding="utf-8" if twin else None, **winx.group_kwargs()))
    try:                                            # HERESY 3469: a throw while reading ends the run and closes its pipe
        for line in p.stdout:
            line = hf_access.scrub(_strip(kit, line.rstrip("\n")))
            _heard(kit, line)
            with LOCK:
                JOB["lines"].append(line)
                del JOB["lines"][:-1000]
                m = SUM.match(line)
                if m:
                    JOB["counts"] = dict(zip(("here", "unknown", "differs", "fetched", "missing", "failed"), map(int, m.groups())))
                # a backbone, a decoder or the sliders: the engine reads those when it starts (LoRAs it reads each time); HERESY 2330: the engine's
                # own folder and the transcriber's, no other room's
                if JOB["kind"] == "fetch" and re.match(r"^fetched\s+(" + re.escape(paths.ENGINE) + "/|" + re.escape(paths.MISC) + "/SheetSage|legacy and blend decoders)", line):   # 1449: no sliders
                    JOB["restart"] = True
        p.wait()
    finally:
        rc = _shut(p)
    return rc


def _signed(rc):
    """HERESY 3206 (the 2.1.0 Windows soak, round 7: a fetch ended from outside showed «failed», rc 4294967295): Windows keeps an exit status
    unsigned, so a process ended by Stop-Process or TerminateProcess(-1) reads 4294967295; the -1 it was."""
    return rc - (1 << 32) if isinstance(rc, int) and rc >= 1 << 31 else rc


def _run(kit, args, then_check, token=None):
    left_out = _left_out(kit)                       # HERESY 3539: before the run, which brings it
    try:
        runs = args if args and isinstance(args[0], list) else [args]   # HERESY 1984: a tier is a run an item, their counts summed
        rc, total, stopped = 0, {}, None
        for n, a in enumerate(runs):
            if len(runs) > 1:
                with LOCK:
                    JOB["lines"].append(("\n" if n else "") + f"— {n + 1} of {len(runs)} —")
                    JOB["counts"] = None
            one = _signed(_say(kit, a, token))
            rc = one or rc
            with LOCK:
                for k, c in (JOB["counts"] or {}).items():
                    total[k] = total.get(k, 0) + c
            with LOCK:
                why = JOB.get("stopping")
            if why:                                     # HERESY 3574: by hand, or the network went
                stopped = why
                break
            if isinstance(one, int) and one < 0:        # HERESY 3206: ended from outside (-1 on Windows, a signal elsewhere): said, and nothing more run
                stopped = "exit -1" if one == -1 else f"signal {-one}"
                break
        with LOCK:
            JOB["rc"] = rc
            if stopped:
                JOB["stopped"] = True
                if stopped == "hand" and JOB["kind"] == "check":
                    JOB["lines"].append("stopped by you: the check did not finish")
                elif stopped == "hand":              # HERESY 3574
                    JOB["lines"].append("stopped by you; what came stays, and pressing again goes on from it")
                elif stopped == "network":
                    JOB["lines"].append("stopped: the internet does not answer any more; what came stays, and pressing again when it is back goes on from it")
                else:
                    JOB["lines"].append(f"stopped: the download was ended from outside ({stopped}), not a failure of its own; what came stays, and "
                                        "pressing again goes on from it")
                then_check = False
            if len(runs) > 1:
                JOB["counts"] = total
        if then_check and all(_base_only(a) for a in runs) and (_bash() is None or left_out):
            # HERESY 2981 (the 2.1.0-rc2 Windows soak): the check is fetch-heresy.sh's and needs bash; without it, it printed «install Git
            # for Windows, then press again» under a fetch that worked. fetch_models.py has already said what is here.
            then_check = False
        if then_check:
            with LOCK:
                JOB["lines"].append("")
                JOB["lines"].append("— the check, after it —")
                JOB["checking"] = True
                counts = JOB["counts"]
            _say(kit, ["--check"], token)
            with LOCK:
                JOB["checking"] = False
                JOB["after"] = JOB["counts"]
                JOB["counts"] = counts
        with LOCK:
            JOB["status"] = "done" if rc == 0 else "failed"
    except Exception as e:                           # HERESY 3461: any failure ends the run (it stayed «running» till a restart)
        with LOCK:
            JOB["lines"].append(f"failed: {e}")
            JOB["status"] = "failed"
    finally:
        token = None                                # its last reference here: gone with the run
        with LOCK:
            JOB["ended"] = time.time()
