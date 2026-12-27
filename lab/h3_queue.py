"""HERESY 3514: what a waiting shot's file says of its cards, for the lab (h3_shots.spread) and for a worker (h3_worker.steal), without either's imports. An
order may ask for one card (cards_max 1, «Film it for me»): its shots wait for the worker of the card they were given, no second card is started for
them and no other worker takes them, unless their own worker is gone: a shot never waits for nobody."""
import json
import time
from pathlib import Path

import winx


def capped(job):
    """Whether this waiting shot keeps to one card."""
    try:
        return int(json.loads(Path(job).read_text(encoding="utf-8")).get("cards_max") or 0) == 1
    except (OSError, ValueError, AttributeError, TypeError):
        return False


def manned(spool):
    """Whether a worker is there for this spool's shots: loading, ready or busy, its process alive (just started: two minutes)."""
    try:
        w = json.loads((Path(spool) / "worker.json").read_text(encoding="utf-8"))
        if int(w["pid"]) == 0:
            return time.time() - float(w.get("at", 0)) < 120
        winx.kill0(int(w["pid"]))
    except (OSError, ValueError, KeyError, TypeError):
        return False
    return w.get("status") in ("loading", "ready", "busy")


def held(job):
    return capped(job) and manned(Path(job).parent)
