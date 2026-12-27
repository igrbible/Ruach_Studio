"""HERESY 3514, 3516 (26.12.2026, the check of the Videographer's five): a take deleted for good takes its films with it. The Library's final delete left
everything the Videographer had made for the take in user/videos/: the plan, the pictures, the videos, the clips, the reels, and the hero's photographs
of 3516, which he was told lie nowhere else. The question before the deletion already says «with everything made from them».

Only the purge asked for by hand (HERESY 3548: the trash that empties itself after its term leaves the films): a take in the trash keeps it all, so a restore brings it back whole; and a name that still stands in the library or in the trash (a second
copy) is passed by. Nothing is swept by itself: films whose takes went before this stay where they are. What a program still holds, or a shot on a card
that is finished first, is written down (user/videos/.gone) and taken at the next hourly pass.

    forget(kit, names, present, busy) -> {"gone": [name], "left": [name]}"""
import json
import os
import re
import shutil
import threading
from pathlib import Path

import frames_job
import h3_shots
import hero_photos
import upscale_shots
import vg_night
import videographer as vg

FILM = r"(-9x16|-1x1|-16x9|-4k|-tg)?(\.draft)?(\.view)?(\.part)?(\.mp4|\.settings|\.settings-part)?"   # a clip or a reel, its light copy, its settings, a half-made one
KIND = re.compile(r"\.(json(\.[\d-]+\.part)?|frames|shots|hero|reels|edit\.zip(\.part)?|animatic\.(mp4|part)|clip" + FILM + "|reel" + FILM + ")")
LOCK = threading.Lock()


def files(kit, name):
    """Everything the Videographer keeps for the take, by the very names it gives; never another take's whose name begins with this one's."""
    vg._file(kit, name)                                  # a take's name only
    d = Path(kit) / "user" / "videos"
    return [d / n for n in (sorted(os.listdir(d)) if d.is_dir() else []) if n.startswith(name + ".") and KIND.fullmatch(n[len(name):])]


def _upscales(kit, name):
    """The take's upscaling jobs that ended: each keeps the videos it read and what it made that no shot took."""
    out = []
    for d in upscale_shots._root(kit).glob("*--*") if upscale_shots._root(kit).is_dir() else []:
        try:
            if json.loads((d / "job.json").read_text(encoding="utf-8")).get("name") == name and not upscale_shots._alive(d):
                out.append(d)
        except (OSError, ValueError, AttributeError):
            continue
    return out


def _held(kit, name):
    """Whether something is still at work for it: the night's order, the Artist's pictures, a shot on a card, an upscale."""
    j = frames_job.JOBS.get(name)
    run = [f for f in h3_shots._root(kit).glob("gpu*-*/*") if f.name.startswith(name + "--") and (f.suffix == ".done" or (f.suffix == ".run" and h3_shots._alive(f.parent)))] if h3_shots._root(kit).is_dir() else []
    ups = [d for d in upscale_shots._root(kit).glob("*") if d.name.startswith(name + "--")] if upscale_shots._root(kit).is_dir() else []
    return vg_night.RUN.get("name") == name or bool(j and j.get("state") == "running") or bool(run) or any(upscale_shots._alive(d) for d in ups)


def _one(kit, name, busy):
    """Its work stopped and its files gone; False while anything of it is left or may still come."""
    if not files(kit, name):
        return not (busy(name) or _held(kit, name))
    vg_night.drop(kit, name)
    frames_job.cancel(kit, name)
    h3_shots.cancel(kit, name)
    upscale_shots.cancel(kit, name)
    cutting, hero = busy(name), hero_photos.folder(kit, name)   # asked first: the asking stops it
    held = _held(kit, name) or cutting
    if hero.exists():
        try:
            hero_photos.delete(kit, name)                # the copies in the Artist's runs too
        except (OSError, ValueError):                    # being painted from now, or held: they go whole next time, never the folder without its copies
            held = True
    with vg.SETTING:                                     # no page's save between the reading of a plan and its writing
        for p in [p for p in files(kit, name) if p != hero] + _upscales(kit, name):
            if p.is_dir() and not p.is_symlink():
                shutil.rmtree(p, ignore_errors=True)
            else:
                try:
                    p.unlink(missing_ok=True)
                except OSError:
                    pass
    return not held and not files(kit, name)


def forget(kit, names=None, present=lambda n: False, busy=lambda n: False):
    """names: the takes just deleted for good; None: the hourly pass, only those an earlier one could not finish. present(name): it stands in the library or in
    the trash. busy(name): the lab is told to stop cutting a film
    of it, and says whether one still runs."""
    kit, f = Path(kit), Path(kit) / "user" / "videos" / ".gone"               # never *.json: the plans' listing reads those
    if not f.parent.is_dir():
        return {"gone": [], "left": []}
    with LOCK:
        try:
            wait = [str(n) for n in json.loads(f.read_text(encoding="utf-8"))]
        except (OSError, ValueError, TypeError):
            wait = []
        gone, left = [], []
        for n in dict.fromkeys(wait + [str(n) for n in names or []]):
            if present(n) or not re.fullmatch(r"[\w.-]{1,160}", n):
                continue
            if n not in wait and not files(kit, n):
                continue                                 # a take the Videographer never had: nearly every one
            try:
                done = _one(kit, n, busy)
            except (OSError, ValueError) as e:             # held, or being painted from: said, and tried again
                print(f"[lab] the films of {n}: {e}", flush=True)
                done = False
            (gone if done else left).append(n)
        if left:
            tmp = f.with_name(f.name + ".part")
            tmp.write_text(json.dumps(left), encoding="utf-8")
            tmp.replace(f)
        else:
            f.unlink(missing_ok=True)
    return {"gone": gone, "left": left}
