"""HERESY 3328 (Viktor 08.12.2026: «v4 токенизатор к хуям… вычищаем всё, что касается v4 токенизатора»): the Trainer's one dialect of music codes,
with nothing heavy imported (no torch), so the lab reads it as the trainer does: the head the latent cache reads with, what a file says its codes are,
whether a run may go on from a save, and which tracks of a set still wait for codes of the v9 head. trainer/cache.py and train.py take it from here,
and lab/training.py before it starts a run.
    · a cache file says its head in its latent_space_version (every file since the first trainer; yue2_tokenizer-head-joint-v4 until 2.2.0);
    · a save of a run says the codes its adapter learned in «codes» (from 2.2.0 on); a save that says none was made before, when the Trainer cached
      with the v4 head alone, so it learned the old codes, and a run never goes on from it (going_on): one adapter, one dialect."""
import json
import os
import struct

# the joint v9 head, the one the engine's tokenizer GGUF holds, on the same MERT-v2-FullSong layer 20; the folder keeps the name of Mothersuperior's
# repository, which holds every head
TOKENIZER_DIR = "yue2-mothersuperior-realaudio-tokenizer-v4"
HEAD = "tokenizer_head_joint_v9.safetensors"
VERSION = "yue2_tokenizer-head-joint-v9"
SAVE_KEY = "codes"                                       # a save's metadata: the codes its adapter learned


def meta_of(path):
    """A .safetensors file's own metadata (its header alone): {} when it has none, None when its header cannot be read as one (a broken or absurd
    header, a header that is JSON but not an object, a missing file)."""
    try:
        with open(path, "rb") as f:
            n = struct.unpack("<Q", f.read(8))[0]
            if n > 100_000_000:                           # a safetensors header is a few hundred bytes: past this, not one
                return None
            head = json.loads(f.read(n))
    except (OSError, ValueError, struct.error):
        return None
    if not isinstance(head, dict):
        return None
    meta = head.get("__metadata__") or {}
    return meta if isinstance(meta, dict) else None


def dialect(path, key="latent_space_version"):
    """The head a file says its codes are from (a cache's latent_space_version, a save's «codes» with key=SAVE_KEY), "none" when its header says
    no head and "unreadable" when the header cannot be read: three answers, so a file that cannot be read is never taken for one that says nothing."""
    meta = meta_of(path)
    if meta is None:
        return "unreadable"
    return str(meta.get(key) or "none")


def going_on(path, run):
    """'' when the save a run would go on from (path) learned the v9 head's codes, else why the run does not go on from it, in words."""
    said = dialect(path, SAVE_KEY)
    if said == VERSION:
        return ""
    what = ("cannot be read" if said == "unreadable" else
            "names no codes: it was trained before 2.2.0, on the codes of the tokenizer's old v4 head" if said == "none" else
            f"learned the codes of {said}")
    return (f"{run} does not go on: its save {os.path.basename(path)} {what}, and the Trainer's codes are the v9 head's now (HERESY 3328); going on would "
            "teach one adapter two dialects. Start it under another name (its earlier saves stay as they are)")


def uncoded(set_folder, stems, separated=False):
    """{stem: what its file says} of a set's tracks whose codes of the v9 head are still to be made: no cache of ours ("missing"), or one of another
    head; with the separation, its stems' file alike. What a run needs the head and MERT-v2-FullSong for."""
    out = {}
    cache = os.path.join(set_folder, "_ruach_cache")
    for s in stems:
        for name in [f"{s}_ruach.safetensors"] + ([f"{s}_ruach.stems.safetensors"] if separated else []):
            p = os.path.join(cache, name)
            said = dialect(p) if os.path.isfile(p) else "missing"
            if said != VERSION:
                out[s] = said
                break
    return out


def lack_words(lacking, todo):
    """Why a run cannot make its codes: what is not here (the v9 head, MERT-v2-FullSong, each with its place) and how many tracks wait for them."""
    n = len(todo)
    return (f"the Studio's trainer is missing {' and '.join(lacking)}, and {n} {'track' if n == 1 else 'tracks'} of this set "
            f"{'needs its' if n == 1 else 'need their'} music codes made with it (a set cached before 2.2.0 is cached again with the tokenizer's v9 head, "
            "HERESY 3328): Engine → Models → LoRA trainer's base brings them (heresy/fetch-heresy.sh --trainer bf16)")
