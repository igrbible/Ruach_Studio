"""HERESY 3491: the grown models a LoRA adapter may be trained on, one table for every place that asks (training.py, lora_bases.py, weights.py, the page
through GET /lab/train/datasets), and what a song's length costs a run on them and on YuE2 3B. A grown model is YuE2-3B's 28 layers grown to its own
count, both towers; the Trainer's default base is DEFAULT.

    size      as its name says it: «4.6B» in YuE2-RS-FTW-4.6B
    layers    its depth; the engine puts an adapter's layer N on the model's layer N, so the depth tells whose an adapter is
    ckpt      its trainer files by the quant asked, in models/comfy/checkpoints/
    repo      where they are published (comfyui/ of it)
    pack      its row of «LoRA trainer's base» in Engine → Models (weights.py, fetch-heresy.sh --trainer)
    vram      (MiB of one card, at the music half's rank, at the sound half's rank): what a run asks at the least up to those ranks
    vram_why  where that number is from, for the refusal's words
    measured  what a run took of a card of 24 GB (MiB, nvidia-smi's, an RTX 3090 of its own, rank 16 · 32, Direct, 23.12.2026) and on what
    song      (MiB, MiB a minute): what a step takes of a card on a song read whole, and how it grows with the song (song_minutes)

The music half's memory: until 3491 its lesson held the keys and values of both of its passes over the whole song, which nobody read (train.py
ar_losses). Measured on the 4.6B, a song of 7 min went from 21 776 MiB of the card to 15 236. Counted on the shapes alone (within 0.4 GB of those runs
in torch), the 3B's went from 15.0 GB to 11.0. «song» is the measured run where there is one and the count's slope; the 3B's the count, with 1 500 MiB
for what the card holds beside torch's tensors."""

BASES = {
    "YuE2-RS-FTW-4.6B": {
        "size": "4.6B", "layers": 38,
        "ckpt": {"bf16": "yue2_rs_ftw_4.6b_bf16.safetensors", "int8": "yue2_rs_ftw_4.6b_int8_convrot.safetensors"},
        "repo": "goldhub/YuE2-RS-FTW-4.6B_v2", "pack": "ftw-bf16",
        # the value the Trainer always asked, kept at ranks up to 16 · 32. The run on whole songs took more than it, 21 776, while the keys and values
        # were held; it takes 15 236 now, and songs up to the model's 16 min are counted under it
        "vram": (20000, 16, 32), "vram_why": "room for songs of up to 16 min",
        "measured": [(13232, "three pieces of 20 s"), (15236, "five recordings, the longest 7:00"),
                     (21776, "the same five before 3491, the keys and values held")],
        "song": (12730, 358)},
}
DEFAULT = "YuE2-RS-FTW-4.6B"                               # the Trainer's default base: this line alone
SONG_3B = (10830, 277)                                    # the 3B's «song», counted the same way


def song_minutes(base, free_mb, extra_mb=0):
    """About how many minutes of song a step on this base takes in whole on a card with so much free; extra_mb: the LoRA's ranks above 16 · 32. None for
    a base not known (a plugin's); 0 when not even a short one."""
    r = of(base)
    b = str(base or "").strip()
    if not r and not (b in ("", "YuE2-3B") or b.startswith(("RS-", "yue2_3b_"))):
        return None
    start, minute = r["song"] if r else SONG_3B
    return max(0.0, (free_mb - extra_mb - start) / minute)


def of(base):
    """The row of a base by its name or by one of its trainer files' names, None for any other (the 3B, a merge, a plugin's)."""
    b = str(base or "").strip()
    return BASES.get(b) or next((r for r in BASES.values() if b in r["ckpt"].values()), None)


def name_of(size):
    """«4.6B» → YuE2-RS-FTW-4.6B; "" for a size not in the table."""
    return next((n for n, r in BASES.items() if r["size"] == size), "")


def by_layers(n):
    """The size («4.6», as lora_bases writes it) of the grown model of n layers, "" for a depth none of them has."""
    return next((r["size"][:-1] for r in BASES.values() if r["layers"] == n), "")


def fetch_words(base):
    """Where a grown base's trainer file comes from, for the refusal that it is not here."""
    return (f"Engine → Models → LoRA trainer's base → {base} bf16 fetches it (heresy/fetch-heresy.sh --trainer {BASES[base]['pack']}), or choose the base YuE2-3B")
