"""HERESY 1876b (Viktor 29.10.2026: «если апскейлер на финал прикрутишь, то с ним сможем вытянуть клип и в 2-4K»; «SeedVR2 обе 3B и 7B просчитай по ресурсам
и прогони 7B на предмет на OOM под 24GB VRAM»): the Videographer's shots made larger by SeedVR2 (lab/seedvr2rt, models/misc/seedvr2). The shots asked for are
dealt among the free cards (by their frames), one job a card: lab/shot_upscale_job.py runs SeedVR2 once over the card's shots (the model loaded once, kept for
all of them) in the Artist's environment and leaves done.json; collect() sets each into its shot (NAME.shots/STEM-upRES.mp4, the shot's «video_up»), a
shot whose video changed meanwhile keeps it aside. 7B sharp with 16 of its blocks in RAM (20 GB of a card at 1080p, 21 at 1440p) or 3B (18.6 GB)."""
import json
import os
import shutil
import signal
import subprocess
import threading
import time
from pathlib import Path

import paths                       # HERESY 2330: where the weights live
import winx                        # HERESY 2934: its jobs' processes on Windows too
import videographer as vg

HERE = Path(__file__).resolve().parent
RT = HERE / "seedvr2rt"
JOB = HERE / "shot_upscale_job.py"   # HERESY 2646
# HERESY 2356 (the diagnosis of «Буратино», 10.11.2026: in batches of 21 frames with no overlap SeedVR2 drew each face anew at every batch's seam,
# 1.2–2.9 times the change inside a batch): batches of 45 with 4 frames of overlap, blended (7B sharp then with 32 of its blocks in RAM: 24.1 GB at
# the peak, measured 10.11); 7B sharp fp8, not measured at 45, stays at 21, with the overlap too. SeedVR2 is a choice now: the clip takes a shot's
# video by Lanczos unless SeedVR2 is asked for (videographer.UPSCALE)
OVERLAP = 4
MODELS = {"7b": {"dit": "seedvr2_ema_7b_sharp_fp16.safetensors", "swap": 32, "batch": 45, "label": "SeedVR2 7B sharp"},
          # HERESY 2324 (Viktor 10.11.2026: «на скольких шагах ты его херачишь. Может быть, это too much»): SeedVR2 paints in one step; what a shot
          # costs is the VAE (its decode in tiles about half) and the 7B's blocks streamed from RAM. 7B sharp in fp8 (block 35 kept in fp16, AInVFX)
          # fits the card whole: no streaming. The default stays 7B sharp fp16; the choice is the room's (night-2026-11-10/videographer, measures)
          "7b-fp8": {"dit": "seedvr2_ema_7b_sharp_fp8_e4m3fn_mixed_block35_fp16.safetensors", "swap": 0, "batch": 21, "label": "SeedVR2 7B sharp fp8"},
          "3b": {"dit": "seedvr2_ema_3b_fp16.safetensors", "swap": 0, "batch": 45, "label": "SeedVR2 3B"}}
RES = (720, 1080, 1440)                           # HERESY 2324: 720p, the clip scaling it to its size (measured 10.11: 7B sharp fp8 twice as fast, 16.3 GB)
NEED_MB = 21500                                   # measured 29.10: 7B sharp 19.7 GB at 1080p, 20.9 at 1440p, with room


def need_mb(res=1080, model=None):
    """HERESY 2324: what a card must have free for an upscale at this resolution (720p peaked at 16.3 GB on 10.11, the VAE's tiles the largest).
    HERESY 2356: a batch of 45 asks for the whole card (24.1 GB at its peak on 10.11)."""
    if model and (MODELS.get(model) or {}).get("batch", 21) > 21:
        return 23800
    return 17500 if int(res or 1080) <= 720 else NEED_MB
LOCK = threading.Lock()


def _py(kit):
    return Path(os.environ.get("LAB_ART_PY") or winx.venv_python(kit, ".venv-art"))


def ready(kit, model="7b"):
    """Whether shots can be upscaled here with this model: its weights (fetch-heresy.sh --upscaler), the runtime and the Artist's environment."""
    m = MODELS.get(model) or MODELS["7b"]
    need = [paths.at(paths.SEEDVR2, kit) / m["dit"], paths.at(paths.SEEDVR2, kit) / "ema_vae_fp16.safetensors", RT / "inference_cli.py"]
    missing = [str(p.relative_to(kit)) if str(p).startswith(str(kit)) else str(p) for p in need if not p.is_file()]
    if not _py(kit).is_file():
        missing.append(str(_py(kit)))
    return {"ready": not missing, "missing": missing}


def not_here(kit, model="7b"):
    """HERESY 3157: the words when this SeedVR2 is not here, "" when it is (or when the model is none of ours: start() says that), said before a
    card is asked for, as MiniMax H3's (h3_shots.not_here)."""
    if model not in MODELS:
        return ""
    r = ready(kit, model)
    return "" if r["ready"] else "SeedVR2 is not here: " + ", ".join(r["missing"]) + " (Engine → Models and LoRAs fetches them)"   # HERESY 2962: no command line


def put_in(src, link):
    """HERESY 2934: a shot's video set into a job's in/ by a link, as on Linux; where the system refuses one (Windows makes a link only in
    Developer Mode) by a hard link, else a copy."""
    try:
        link.symlink_to(src)
    except OSError:
        try:
            os.link(src, link)
        except OSError:
            shutil.copy2(src, link)


def _root(kit):
    return Path(kit) / "user/videos/.sr"


def _frames(p):
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries", "stream=nb_read_packets",
                              "-of", "csv=p=0", str(p)], capture_output=True, text=True, timeout=60, encoding="utf-8", errors="replace").stdout.strip()
        return int(out or 0)
    except (OSError, ValueError, subprocess.SubprocessError):
        return 0


def _alive(jd):
    try:
        j = json.loads((jd / "job.json").read_text(encoding="utf-8"))
        winx.kill0(int(j.get("pid") or 0))                 # HERESY 2934
        return int(j.get("pid") or 0) > 0 and not (jd / "done.json").is_file()
    except (OSError, ValueError):
        return False


def start(kit, name, shots, model="7b", res=1080, free_cards=()):
    """The shots asked for (their indices; those without a video left out), dealt among the free cards by their frames; a job a card."""
    if model not in MODELS or int(res) not in RES:
        raise ValueError(", ".join(MODELS) + "; 720, 1080 or 1440")
    gone = not_here(kit, model)                     # HERESY 3157: its words in one place
    if gone:
        raise FileNotFoundError(gone)
    plan = vg.get(kit, name)
    items = []
    for i in shots:
        s = vg._shot_of(plan, int(i))
        if not s.get("video"):
            continue
        src = vg.shot_video_path(kit, name, s["video"])
        items.append({"i": int(i), "video": s["video"], "t0": s["t0"], "t1": s["t1"], "frames": _frames(src), "src": str(src)})
    if not items:
        raise ValueError("no shot with a video of its own: shoot them with MiniMax H3 first")
    cards = list(free_cards)
    if not cards:
        raise RuntimeError("no card free for SeedVR2 now: it needs about 21 GB of one card")
    with LOCK:
        loads = {c: [] for c in cards}
        for it in sorted(items, key=lambda x: -x["frames"]):         # the longest first, each to the card with the fewest frames so far
            c = min(cards, key=lambda c: sum(x["frames"] for x in loads[c]))
            loads[c].append(it)
        jobs = []
        stamp = time.strftime("%Y%m%d-%H%M%S")
        for c, its in loads.items():
            if not its:
                continue
            jd = _root(kit) / f"{name}--{stamp}-gpu{c}"
            (jd / "in").mkdir(parents=True, exist_ok=True)
            (jd / "out").mkdir(exist_ok=True)
            for it in its:
                link = jd / "in" / f"{it['i']:03d}.mp4"
                if not link.exists():
                    put_in(it["src"], link)                 # HERESY 2934
            job = {"name": name, "model": model, "res": int(res), "gpu": c, "items": its, "queued": time.time(), "pid": 0,
                   "batch": MODELS[model]["batch"], "swap": MODELS[model]["swap"]}   # HERESY 2356: its batches (45 overlapping by 4) and blocks in RAM
            (jd / "job.json").write_text(json.dumps(job, ensure_ascii=False), encoding="utf-8")
            with open(jd / "log", "ab") as log:   # HERESY 3469: the lab's copy closed (one per card per run before), the job keeps its own
                p = subprocess.Popen(winx.nice(5) + [str(_py(kit)), "-u", str(JOB), str(jd)], cwd=str(kit), stdout=log, stderr=subprocess.STDOUT,
                                     **winx.group_kwargs())   # HERESY 2934: nice and a group of its own where the system has them
            job["pid"] = p.pid
            (jd / "job.json").write_text(json.dumps(job, ensure_ascii=False), encoding="utf-8")
            jobs.append({"gpu": c, "shots": [x["i"] for x in its], "frames": sum(x["frames"] for x in its)})
    return {"jobs": jobs}


COLLECTING = threading.Lock()   # HERESY 2308


def collect(kit):
    if not COLLECTING.acquire(blocking=False):      # HERESY 2308: another collect is at it: it sets them
        return []
    try:
        return _collect(kit)
    finally:
        COLLECTING.release()


def _collect(kit):
    """Finished jobs' videos set into their shots (STEM-upRES.mp4 beside the shot's video); a shot whose video changed keeps it aside."""
    done = []
    for jd in sorted(_root(kit).glob("*--*")) if _root(kit).is_dir() else []:
        if not (jd / "done.json").is_file() or (jd / "set.json").is_file():
            continue
        try:
            job = json.loads((jd / "job.json").read_text(encoding="utf-8"))
            fin = json.loads((jd / "done.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        set_, aside = [], []
        for it in job["items"]:
            out = jd / "out" / f"{it['i']:03d}.mp4"
            if not out.is_file():
                continue
            dest = vg.shots_dir(kit, job["name"]) / (Path(it["video"]).stem + f"-up{job['res']}.mp4")
            try:
                shutil.move(str(out), str(dest))
                vg.shot_up_set(kit, job["name"], it["video"], dest.name, {"model": MODELS[job["model"]]["label"], "res": job["res"], "took_s": fin.get("took_s"), "gpu": job["gpu"]})
                set_.append(it["i"])
            except vg.Moved:
                aside.append(it["i"])
            except (OSError, ValueError):
                aside.append(it["i"])
        (jd / "set.json").write_text(json.dumps({"set": set_, "aside": aside, "at": time.time()}), encoding="utf-8")
        done.append(job["name"])
    return done


def status(kit, name):
    """A take's upscales on their way: each job's card, its shots, how far it is (SeedVR2's batches) and how long it has run; what failed and why."""
    vg._file(kit, name)                                  # HERESY 3461: a take's name only (a «*» in a glob reached every take's jobs)
    collect(kit)
    jobs = []
    for jd in sorted(_root(kit).glob(f"{name}--*")) if _root(kit).is_dir() else []:
        try:
            job = json.loads((jd / "job.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        fin = None
        try:
            fin = json.loads((jd / "done.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            pass
        if (jd / "set.json").is_file():
            continue
        state = "failed" if fin and fin.get("rc") else "done" if fin else "running" if _alive(jd) else "gone"
        made = len(list((jd / "out").glob("*.mp4"))) if (jd / "out").is_dir() else 0
        jobs.append({"gpu": job["gpu"], "shots": [x["i"] for x in job["items"]], "made": made, "model": job["model"], "res": job["res"], "state": state,
                     "since": round(time.time() - job.get("queued", time.time())), "error": (fin or {}).get("error", "")})
    return {"name": name, "jobs": jobs, "models": {k: ready(kit, k)["ready"] for k in MODELS}}


def cancel(kit, name):
    """A take's running upscales stopped (their cards back); what was made stays out of the shots."""
    vg._file(kit, name)                                  # HERESY 3461: a take's name only (a «*» in a glob reached every take's jobs)
    n = 0
    for jd in _root(kit).glob(f"{name}--*") if _root(kit).is_dir() else []:
        if _alive(jd):
            try:
                j = json.loads((jd / "job.json").read_text(encoding="utf-8"))
                winx.kill_group_of(j["pid"], signal.SIGTERM)   # HERESY 2934: the tree on Windows
                (jd / "done.json").write_text(json.dumps({"rc": -15, "error": "stopped"}), encoding="utf-8")
                n += 1
            except (OSError, ValueError, KeyError):
                pass
    return {"stopped": n}


def collector(kit, every=15):
    while True:
        try:
            collect(kit)
        except Exception:  # noqa: BLE001 — the thread must not die of one odd file
            pass
        time.sleep(every)
