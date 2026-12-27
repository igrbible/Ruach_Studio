"""HERESY 3514 (Viktor 26.12.2026, the five things for the Videographer, the second: «film it for me»): four answers and the Studio goes on by itself to a
draft of the clip or of the reel. A thin layer: the page writes the plan and the scenes (the Writer's hosts and prompts live there), fills the room's own
fields from the answers and gives one order; from there it is the night queue's (vg_night), on one card, and the page may be closed. The answers and where it
stands are the plan's `film`: {hero: none|words|picture|photos, world, scope: song|reel, lyrics, motion: still|draft, crop, pick, at, state:
writing|sent|stopped|done, and anew, since, emptied when what was made for the hero and the look before is made again}; the shape is the plan's `format`.

    estimate(kit, name, seconds)      how long each way takes on one card: {song|reel: {shots, still: {words, hero}, draft: {words, hero}}}, seconds
    status(kit, name, ops, seconds)   where it stands, for the line under the bar
    start(kit, name, data, ops)       the answers kept (no stages yet: «writing»), or the order given
    off(kit, name)                    stopped as each stage's own Stop does; what is made stays"""
import json
import re
import statistics
import threading
import time
from pathlib import Path

import artist
import frames_job
import h3_shots
import vg_night
import video_worlds
import videographer as vg

HEROES, SCOPES, MOTIONS = ("none", "words", "picture", "photos"), ("song", "reel"), ("still", "draft")
# HERESY 3543: measured on an RTX 3090 by the first real reel (26 to 27.12.2026, upright, one card): a picture from words 65 s, a hero's 100 s (2.1 from his
# picture, then 2512 over it), each painter's loading 30 s (nine key frames, six of them his: 13.8 min, a minute and a half each; four portraits of a hero 4.4);
# an H3 draft at 704 x 1280 337 to 345 s, its loading 1.5 to 2.3 min. Another card's from what it has done here (pace), else from how it stands to a 3090
HERO_S, WORDS_S, PAINT_LOAD_S = 100, 65, 30
DRAFT_S, LOAD_S = 340, 120
SHOT_S, REEL_S = 3.5, 24                                 # a shot's usual length and a reel's, before there is a plan
SUNG = 0.6                                               # the share of the shots with the hero, before there is a plan
LAST = 50
OWN_PIXELS = 700000                                      # a draft of before HERESY 2356 (832 x 480, 102 s) says nothing of today's
# times a 3090's, by the makers' own figures of single precision, not measured here; the first match counts. A card not listed is not promised to be quicker
SLOWER = (("3080 Ti", 1.1), ("3080", 1.2), ("3070 Ti", 1.6), ("3070", 1.8), ("3060 Ti", 2.2), ("3060", 2.8), ("3050", 4.0), ("4060 Ti", 1.6), ("4060", 2.4), ("4070 Ti", 1.0),
          ("4070 SUPER", 1.0), ("4070", 1.2), ("5060 Ti", 1.5), ("5060", 1.9), ("5070 Ti", 1.0), ("5070", 1.2), ("2080 Ti", 2.7), ("2080", 3.5), ("2070", 4.5), ("2060", 5.5), ("TITAN RTX", 2.2),
          ("TITAN V", 2.4), ("Quadro RTX", 2.2), ("RTX A5000", 1.3), ("RTX A4500", 1.5), ("RTX A4000", 1.9), ("RTX A2000", 4.5), ("RTX 2000", 3.0), ("RTX 4000", 1.4), ("Tesla P40", 3.0),
          ("Tesla V100", 2.5), ("L4", 1.2), ("A10", 1.2))
_TOOK, _LOCK = {}, threading.Lock()


def CARDS():
    """The names of the cards given to the lab's jobs (the lab puts its own in its place); none known here."""
    return []


def _kept(key, find):
    """What `find` says, read once in ten minutes, and again when a plan or a run of the Artist came or changed (its folder says so)."""
    new = []
    for d in (Path(key[0]) / "user" / "videos", Path(key[0]) / "artist"):
        try:
            new.append(d.stat().st_mtime_ns)
        except OSError:
            new.append(0)
    with _LOCK:
        if key in _TOOK and time.time() - _TOOK[key][0] < 600 and _TOOK[key][2] == new:
            return _TOOK[key][1]
    got = find()
    with _LOCK:
        _TOOK[key] = (time.time(), got, new)
    return got


def _own_drafts(kit, mode):
    """The median a shot of this mode took here, of the last fifty of every plan; None before the first."""
    all_ = []
    for f in (Path(kit) / "user" / "videos").glob("*.json"):
        try:
            shots = json.loads(f.read_text(encoding="utf-8")).get("shots") or []
        except (OSError, ValueError, AttributeError):
            continue
        for s in shots:
            v = s.get("video_from") or {}
            if s.get("video") and v.get("mode") == mode and v.get("took_s") and not v.get("lips") and (v.get("width") or 1e4) * (v.get("height") or 1e4) >= OWN_PIXELS:
                all_.append((s["video"], float(v["took_s"])))
    last = [t for _, t in sorted(all_)[-LAST:]]           # a video's name begins with its time
    return statistics.median(last) if last else None


def _own_pictures(kit):
    """How many times a 3090's time the pictures of the shots took here: the median of this room's last runs on one card; None before the first."""
    out = []
    home = Path(kit) / "artist"
    for f in sorted(home.glob("*/run.json"), reverse=True)[:400] if home.is_dir() else []:
        try:
            r = json.loads(f.read_text(encoding="utf-8"))
            if r.get("by") != "videographer" or r.get("status") != "done" or not r.get("took") or len(r.get("gpus") or []) > 1:
                continue
            his = r.get("painter") == frames_job.HERO
            want = PAINT_LOAD_S + sum((HERO_S - POLISH_S) if his else POLISH_S if x.get("ref") else WORDS_S for x in r.get("batch") or [])
            if r.get("batch"):
                out.append(float(r["took"]) / want)
        except (OSError, ValueError, AttributeError, TypeError):
            continue
        if len(out) >= 12:
            break
    return statistics.median(out) if out else None


POLISH_S = 18                                            # of a hero's 100 s: 2512 over 2.1's picture


def _card(names):
    """(the slowest of these cards, how many times a 3090's time it needs)."""
    of = [(next((k for n, k in SLOWER if re.search(rf"\b{re.escape(n)}\b", name, re.I)), 1.0), name) for name in names]
    k, name = max(of, default=(1.0, ""))
    return name, k


def pace(kit):
    """How this machine stands to the 3090 the figures were measured on: {pictures, draft (times its time), how: own|card|3090, card, slower}."""
    def find():
        d, p = _own_drafts(kit, "draft"), _own_pictures(kit)
        name, k = _card(CARDS() or [])
        d = d / DRAFT_S if d else None
        return {"pictures": p or d or k, "draft": d or p or k, "how": "own" if d or p else "card" if name and "3090" not in name else "3090", "card": name, "slower": k}
    return _kept((str(kit), "pace"), find)


def took(kit, mode="draft"):
    """What a shot of this mode takes MiniMax H3 here: the median of the last fifty of every plan, else the 3090's figure by this machine's pace."""
    own = _kept((str(kit), mode), lambda: _own_drafts(kit, mode))
    return own if own else DRAFT_S * pace(kit)["draft"]


def per(kit):
    """Seconds a picture from words, a hero's picture and a draft take here, and by what they are known."""
    p = pace(kit)
    return {"words": round(WORDS_S * p["pictures"]), "hero": round(HERO_S * p["pictures"]), "draft": round(took(kit)), "how": p["how"], "card": p["card"], "slower": round(p["slower"], 1)}


def cut_s(seconds):
    """The clip or the reel cut on the processor."""
    return max(60.0, 1.5 * float(seconds or 0))


def _cost(kit, shots, seconds, hero, motion, frames=True):
    """Seconds on one card for these shots {frame, video, hero}: only what is missing."""
    bare = [s for s in shots if not s.get("frame")] if frames else []
    his = sum(1 for s in bare if hero and s.get("hero"))
    p = pace(kit)
    out = (his * HERO_S + (len(bare) - his) * WORDS_S + (PAINT_LOAD_S if bare else 0) + (PAINT_LOAD_S if his else 0)) * p["pictures"]
    if motion == "draft":
        still = [s for s in shots if not s.get("video")]
        out += len(still) * took(kit) + (LOAD_S * p["draft"] if still else 0)
    return round(out + cut_s(seconds))


def _shots(plan):
    """The plan's shots for the reckoning; the hero in a sung one unless the shot says otherwise, as the room decides."""
    return [{"frame": s.get("frame"), "video": s.get("video"), "hero": s["hero"] if isinstance(s.get("hero"), bool) else bool(s.get("sung"))} for s in plan["shots"]]


def _made_up(n):
    return [{"hero": k < round(n * SUNG)} for k in range(n)]


def estimate(kit, name, seconds):
    plan = vg.get(kit, name)
    seconds = float(plan.get("seconds") or seconds or 0) if plan.get("exists") else float(seconds or 0)
    song = _shots(plan) if plan.get("exists") else _made_up(max(1, round(seconds / SHOT_S)))
    part, long = (plan.get("film") or {}).get("pick") or plan.get("reel"), min(REEL_S, seconds or REEL_S)
    if plan.get("exists") and part and part.get("t1"):
        reel, long = [song[i] for i in vg_night.under(plan, part)], float(part["t1"]) - float(part["t0"])
    else:
        reel = _made_up(max(1, round(long / SHOT_S)))
    return {k: {"shots": len(ss), **{m: {"words": _cost(kit, ss, s, False, m), "hero": _cost(kit, ss, s, True, m)} for m in MOTIONS}}
            for k, ss, s in (("song", song, seconds), ("reel", reel, long))}


def painters_missing(hero):
    """The words when a painter the pictures need is not here, "" when they are."""
    gone = [artist.QWEN[p][0] for p in dict.fromkeys([frames_job.POLISH] + ([frames_job.HERO] if hero else [])) if not artist.qwen_ready(p)]
    return "" if not gone else " and ".join(gone) + " not on this machine: Engine → Models and LoRAs → Qwen painters fetches it"


def answers(data):
    """The four answers, checked."""
    a = data if isinstance(data, dict) else {}
    film = {"hero": str(a.get("hero") or "none"), "world": str(a.get("world") or ""), "scope": str(a.get("scope") or ""), "lyrics": a.get("lyrics") is not False,
            "motion": str(a.get("motion") or "still")}
    if film["hero"] not in HEROES or film["scope"] not in SCOPES or film["motion"] not in MOTIONS or (film["world"] and film["world"] not in video_worlds.WORLDS):
        raise ValueError("«Film it for me»: who the hero is, the look, the shape and whether the words are shown")
    if a.get("again"):                                   # the pictures of another shape painted anew, not cropped
        film["again"] = True
    if a.get("anew"):                                    # another hero or another look: the scenes, the pictures and the videos made before `since` made again
        try:
            since = float(a.get("since") or 0)
        except (TypeError, ValueError):
            since = 0
        film.update(anew=True, since=since if 0 < since <= time.time() else round(time.time(), 1), **({"emptied": True} if a.get("emptied") else {}))
    p = a.get("pick")
    if film["scope"] == "reel" and isinstance(p, dict) and p.get("t1"):
        if not 0 <= float(p.get("t0") or 0) < float(p["t1"]) < 1e6:
            raise ValueError("the reel's part: 15 to 30 seconds inside the song")
        film["pick"] = {"t0": float(p.get("t0") or 0), "t1": float(p["t1"]), "how": str(p.get("how") or "hand")[:12], "section": str(p.get("section") or "")[:60], "n": int(p.get("n") or 0)}
    return film


def start(kit, name, data, ops):
    """{name, answers} keeps the answers, the page writing the scenes now; {name, answers, frames, shoot, clip | reel} gives the order. The status."""
    plan = vg.get(kit, name)
    if not plan.get("exists"):
        raise ValueError("no plan for this take yet: Make the plan first")
    film = dict(answers(data.get("answers")), at=round(time.time(), 1))
    going = next((o for o in vg_night.listing(kit)["orders"] if o["name"] == name and o.get("state") == "running"), None)
    if going:
        raise ValueError("this take is being filmed now: Stop first")
    if waits(kit, name):                                 # an order of his own there: never written over, nor taken off by this one's Stop
        raise ValueError(WAITS)
    if not data.get("frames"):
        vg_night.drop(kit, name)                         # the film ordered before and still waiting: its answers are these now
        vg.film_state(kit, name, "writing", film=film)
        return status(kit, name, ops)
    heroes = data["frames"].get("heroes") or []
    gone = painters_missing(bool(heroes))
    if gone:
        raise FileNotFoundError(gone)
    kind = "reel" if film["scope"] == "reel" else "clip"
    if not isinstance(data.get(kind), dict):
        raise ValueError("the film's last stage: the clip's or the reel's settings")
    order = {"film": True, "cards_max": 1, "frames": dict(data["frames"], again=film.get("again"), since=film.get("since")), kind: dict(data[kind], shape=data[kind].get("shape") or vg.format_of(plan))}
    if kind == "reel":
        film["pick"] = film.get("pick") or data[kind].get("pick")
        order["reel"]["pick"] = film["pick"]
    if film["motion"] == "draft":
        order["shoot"] = dict(data.get("shoot") or {}, mode="draft", size=vg.format_of(plan), need_frame=True)
    vg_night.add(kit, name, order, check_clip=ops.get("check_clip"), check_reel=ops.get("check_reel"))
    vg.film_state(kit, name, "sent", film=film)
    if film.get("since"):                                # the videos of the film before, off and kept: the clip takes a shot's video before its picture
        stamp = time.strftime("%Y%m%d-%H%M%S", time.localtime(film["since"]))
        for i in vg_night.under(plan, film["pick"]) if kind == "reel" else range(len(plan["shots"])):
            if str(plan["shots"][i].get("video") or "9")[:15] < stamp:
                vg.shot_video_off(kit, name, i)
    return status(kit, name, ops)


WAITS = "this take waits in the night queue with an order of its own: take it off there first"


def waits(kit, name):
    """Whether the night queue holds an order for this take that is not this film's."""
    return any(o["name"] == name and not o.get("film") for o in vg_night.listing(kit)["orders"])


def off(kit, name, ops):
    if not waits(kit, name):
        vg_night.drop(kit, name)
    plan = vg.get(kit, name)
    if (plan.get("film") or {}).get("state") == "writing":
        vg.film_state(kit, name, "stopped")
    return status(kit, name, ops)


STAGE = {"frames": "pictures", "shoot": "motion", "clip": "clip", "reel": "reel"}


def status(kit, name, ops, seconds=0):
    """{exists, film, stages: [{k, at, of} | {k, progress}], now, waiting, after, left_s, stopping, failed: [{i, error, stage}], said}. `now`: writing, waiting or
    the stage in hand; "" when nothing goes."""
    plan = vg.get(kit, name)
    film = plan.get("film") if plan.get("exists") else None
    if not film:
        return {"name": name, "exists": bool(plan.get("exists")), "film": None}
    q = vg_night.listing(kit)
    o = next((x for x in q["orders"] if x["name"] == name and x.get("film")), None)
    last = o or next((x for x in q["done"] if x["name"] == name and x.get("film")), None) or {}
    if film["state"] == "sent" and o is None:            # the queue's end of it was not written into the plan (the lab went down between the two)
        film = vg.film_state(kit, name, "done" if last.get("state") == "done" else "stopped") or film
    reel = film["scope"] == "reel"
    mine = vg_night.under(plan, film["pick"]) if reel and film.get("pick") else list(range(len(plan["shots"])))
    ss = [plan["shots"][i] for i in mine]
    anew = set(vg.other_shape(plan)) if film.get("again") else set()
    if film.get("since"):
        anew |= set(vg_night.before(plan, film["since"]))
    drawn = [i for i in mine if not vg_night._bare(kit, name, plan["shots"][i]) and i not in anew]
    stages = [{"k": "scenes", "at": sum(1 for s in ss if any((s.get("scene") or {}).values())), "of": len(ss)}, {"k": "pictures", "at": len(drawn), "of": len(ss)}]
    if film["motion"] == "draft":
        stages.append({"k": "motion", "at": sum(1 for s in ss if s.get("video")), "of": len(ss)})
    job = (ops["reel_job"](name) if reel else ops["clip_job"](name, (o or {}).get("clip") or {})) if o and o.get("stage") in ("clip", "reel") else None
    stages.append({"k": "reel" if reel else "clip", "progress": float((job or {}).get("progress") or 0) if film["state"] != "done" else 1.0})
    now = "writing" if film["state"] == "writing" else STAGE.get((o or {}).get("stage") or "", "waiting" if o else "")
    out = {"name": name, "exists": True, "film": film, "stages": stages, "now": now, "waiting": (o or {}).get("waiting") or "",
           "stopping": bool(o and vg_night.RUN.get("name") == name and vg_night.RUN.get("cancel"))}
    if o and o.get("state") == "waiting" and q["going"] and q["going"] != name:
        out["after"] = vg.get(kit, q["going"]).get("title") or q["going"]
    every = _shots(plan)
    rows = [dict(every[i], frame=i in drawn) for i in mine]
    long = float(film["pick"]["t1"]) - float(film["pick"]["t0"]) if reel and film.get("pick") else float(plan.get("seconds") or seconds or 0)
    left = _cost(kit, rows, long, bool(plan.get("hero")), film["motion"], frames=now not in ("motion", "clip", "reel"))   # a picture that failed twice is not waited for
    if now in ("clip", "reel"):
        left = round(cut_s(long) * (1 - stages[-1]["progress"]))
    out["left_s"] = left
    out["failed"] = [dict(e, stage=STAGE.get(x["stage"], x["stage"])) for x in last.get("log") or [] for e in x.get("errors") or []][:40]
    out["said"] = [w for x in last.get("log") or [] for w in x.get("said") or [] if x["stage"] != "restart"]
    return out
