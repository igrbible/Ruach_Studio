"""HERESY 3533 (26.12.2026: the stems asked 8,000 MB, which an empty 8 GB card never gives, so they were «busy» there for ever; the upscale's floor was
a card of 12 GB; the 256 chain was offered on 6 GB and could never run): what each model job asks of a card, from card_needs.json, one row a stage,
each measured or marked as documented, and the smaller pieces a job takes where the card is small.

    need(key)                     MB a stage asks: its measured peak with a margin, else its documented number; None for a row not there
    stems(mode, eng)              MB a split asks: its hungriest stage (the stages run one after another, each model gone before the next)
    upscale(room) · decode256(room)   (MB, piece): the largest piece whose need ROOM (MB, the most a card here can give) holds, else the smallest
                                  piece known, whose need then says the card is too small; room 0 (no card, or the cards unread): the largest
    margin(peak_mb)               a need of a measured peak: a tenth over it and 256 MB, up to the next hundred. A stage seen to pass held down to less
                                  than it takes when it may (PyTorch keeps what it was given) has its need_mb beside its peak, and that is asked
    python3 lab/card_needs.py     every row, what it asks and whose number it is

The pieces of the upscale are seconds of sound (upscale_job.py's UPSCALE_CHUNK_S; joined by a second of crossfade whatever their length), the chain's
are frames of 25 Hz (decode256_job.py's DECODE256_CORE; tiled decode with the decoder's whole halo, so the sound is the same). A piece with no row in
the file is not measured yet and is never chosen. A card of 12 GB and more gets the pieces it always had."""
import json
import math
import sys
from pathlib import Path

FILE = Path(__file__).resolve().parent / "card_needs.json"
UPSCALE_S, DECODE256_FRAMES = (20, 10, 5), (750, 375, 188)     # the pieces measure_small.sh measures, the largest first
_KEPT = {"at": None, "rows": {}}


def rows():
    """{key: row} as the file has them; read again when it changes"""
    at = FILE.stat().st_mtime_ns
    if _KEPT["at"] != at:
        _KEPT.update(at=at, rows=json.loads(FILE.read_text(encoding="utf-8"))["rows"])
    return _KEPT["rows"]


def margin(peak_mb):
    return int(math.ceil((float(peak_mb) * 1.1 + 256) / 100) * 100)


def need(key):
    r = rows().get(key)
    if not r:
        return None
    return int(r["need_mb"]) if r.get("need_mb") else margin(r["peak_mb"])


def stages(mode, eng=None):
    """the rows a split of MODE reads, by the engines chosen (stem_engines.py's words; the first of each where none is said)"""
    e = dict({"voice": "ep317", "band": "sw", "lead": "becruily", "drums": "none"}, **(eng or {}))
    out = ["stems.voice." + e["voice"]]
    if mode == "four":
        out.append("stems.htdemucs_ft")
    if mode in ("six", "eight"):
        out.append("stems.band." + e["band"])
    if mode == "eight":
        out += ["stems.lead." + e["lead"], "stems.winds"]
    if mode != "vocals" and e["drums"] == "kit":
        out.append("stems.drums.kit")
    return out


def stems(mode, eng=None):
    return max(need(k) or 8000 for k in stages(mode, eng))


def _piece(kind, sizes, room):
    known = [(n, s) for s in sizes for n in [need(f"{kind}.{s}")] if n]
    return next(((n, s) for n, s in known if not room or n <= room), known[-1])


def upscale(room=0):
    return _piece("upscale", UPSCALE_S, room)


def decode256(room=0):
    return _piece("decode256", DECODE256_FRAMES, room)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    for k, r in rows().items():
        print(f"{k:22} {need(k):6d} MB  {'measured' if r.get('measured') else 'documented'}  {r.get('how', '')}")
