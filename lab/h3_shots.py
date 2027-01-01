"""HERESY 1868 (Viktor 29.10.2026: «мне нужна реальная DDiT генерация живого видеоклипа, а не просто слайдшоу»; «Забирай все GPUs»): the Videographer's
shots made alive by MiniMax H3. A shot asked for goes as a job into a card's spool (user/videos/.h3/gpuN-KIND/); a worker a card (lab/h3_worker.py in the
Artist's environment, on the Studio's own runtime lab/h3rt since 1870) takes it, keeps H3 loaded while shots come and leaves the card when none has come for ten minutes. Both modes are H3 FL2VA with
the shot's picture as its first frame: «draft» at 8 steps and 832×480 (measured 29.10 on a 3090: 102 s, a peak of 15 GB, a clean picture), «final» at
28 steps and H3's own 768p; so one worker a card serves both. (HERESY 2356: the draft at 1280 × 704, the old one «fast»; HERESY 2361: the final at
1280 × 704 too; the hero's own picture as a shot's last frame it brought was removed by HERESY 2995.) What a worker made is set into the shot by collect() (the lab's thread and every
status): the video in NAME.shots/, its first frame beside it for the timeline, the one before put off (kept). A shot whose times changed since it was
asked for keeps its video aside, not set."""
import json
import os
import random
import re
import signal
import subprocess
import threading
import time
from pathlib import Path

import failwords
import hero_rules                  # HERESY 3516: what is not filmed of a living person
import h3_queue                    # HERESY 3514: a shot that keeps to one card
import paths                       # HERESY 2330: where the weights live
import winx                        # HERESY 2934: the workers' processes on Windows too
import videographer as vg
from h3rt.files import needed as h3_needed

WORKER = Path(__file__).resolve().parent / "h3_worker.py"
MODES = {"draft": {"steps": 8, "fast": False}, "fast": {"steps": 8, "fast": False}, "final": {"steps": 28, "fast": False}}   # 29.10: the Turbo LoRA
# through AI-Toolkit gave noise, FastH3 (its «fast»: True, text alone) is past 24 GB at 768p; the base model at 8 steps keeps the shot's picture and fits
# HERESY 2356 (Viktor 10.11.2026 on «Буратино»: «очень много артефактов на глазах… надо начинать на 720»; «лечи так, как качественнее, а не быстрее»):
# the draft at 1280 × 704 (H3 sees it in 40 × 22 cells of 32 px; at 832 × 480 a face of 30–80 px was one or two cells, an eye less than one, and
# moved it smeared and doubled; at 704p in the test of 10.11 faces came 7–45 % sharper and 12–44 % calmer, for 2.8 times the time, a peak of
# 22–23.8 GB); the old draft at 832 × 480 kept as «fast»
# HERESY 2361 (Viktor 11.11.2026, the night report's advice taken: «перевести чистовик на 1280×704, 28 шагов»): the final at the draft's 1280 × 704 with
# 28 steps; at H3's own 1344 × 768 one pass held 4.46 s, so a shot of 5 s got a seam there, at 704p one pass holds 5.17 s (124 frames). The steps
# change the time, not the room: it asks what the draft asks
SIZES = {"final": {"16:9": (1280, 704), "9:16": (704, 1280), "1:1": (896, 896)},
         "draft": {"16:9": (1280, 704), "9:16": (704, 1280), "1:1": (896, 896)},
         "fast": {"16:9": (832, 480), "9:16": (480, 832), "1:1": (640, 640)}}
NEED = {"draft": 23500, "fast": 17000, "final": 23500}   # HERESY 2356: a card's room a mode asks for (704p peaked at 23.8 GB on 10.11)
# HERESY 3177 (the proof of 3157, 02.12.2026: the collector's spread started a worker for a waiting draft on a card with 19 GB free, an
# instrument trainer's 5.4 GB beside it, and the draft ran out of memory at its 1280 × 704): the room a card must have for the spread to start a worker
# there is the most any mode asks, since the worker takes whatever shot waits (h3_worker.steal); 2356 raised the draft's and left this at 17 GB
NEED_MB = max(NEED.values())
STRETCH = vg.STRETCH                                     # HERESY 2356: a shot this much longer than one pass is made in one, the clip stretching it


def need_mb(mode="draft"):
    return NEED.get(mode, NEED["draft"])


def pass_frames(width, height):
    """HERESY 2356: the most frames one H3 pass holds at this size (lab/h3rt/runtime.chunk_latents, H3's grid of 17n + 5): 124 at 1280 × 704,
    277 at 832 × 480, 107 at 1344 × 768."""
    per = max(1, (int(height) // 32) * (int(width) // 32))
    lat = 5 * max(1, (33000 // per - 2) // 5) + 2
    return 17 * (lat - 2) // 5 + 5
LOCK = threading.Lock()

# HERESY 3517 (Viktor 26.12.2026, the five things for the Videographer, the fifth: lips to the voice): MiniMax H3 makes picture and sound in one sequence;
# with the song's own clean voice held there, unchanged from the first step to the last, only the picture is made, and the lips go with what is heard. It
# is no lip-sync by phonemes and no seed is certain, so three are filmed and one is chosen. LIPS_OPEN: hidden until lips_probe.py has passed on a card;
# VG_LIPS=1 opens it for a trial
LIPS_OPEN = os.environ.get("VG_LIPS") == "1"
LIPS_CLOSED = "lips to the voice are not open yet: their trial on a card comes first"
LIPS_FRAMES, LIPS_TRIES, VOICE_RATE = 124, 3, 32000
LIPS_LEAD = "Close-up of one singer, the mouth clearly visible, filmed at real-time speed, not slow motion, singing: "
TONGUES = {"en": "English", "ru": "Russian", "uk": "Ukrainian", "be": "Belarusian", "he": "Hebrew", "el": "Greek", "es": "Spanish", "it": "Italian", "fr": "French", "pt": "Portuguese",
           "de": "German", "ja": "Japanese", "zh": "Chinese", "ko": "Korean", "pl": "Polish"}


def _py(kit):
    return Path(os.environ.get("LAB_ART_PY") or winx.venv_python(kit, ".venv-art"))      # the Artist's environment (lab/install-venv.sh --art)


def ready(kit):
    """Whether shots can be made here: the Artist's environment and the H3 files (fetch-heresy.sh --h3 int8)."""
    missing = [str(p.relative_to(kit)) for p in h3_needed(paths.at(paths.VIDEO_H3, kit)) if not p.is_file()]
    if not _py(kit).is_file():
        missing.append(str(_py(kit)))
    return {"ready": not missing, "missing": missing}


def not_here(kit):
    """HERESY 3157: the words when MiniMax H3 is not here (what is missing, and that Engine → Models and LoRAs fetches it), "" when it is: said
    before a card is asked for (the room's 🎬, the night queue's order), not «no card free» and a wait that would end in these words."""
    r = ready(kit)
    return "" if r["ready"] else "MiniMax H3 is not here: " + ", ".join(r["missing"]) + " (Engine → Models and LoRAs fetches them)"   # HERESY 2962: no command line


def _root(kit):
    return Path(kit) / "user/videos/.h3"


def _kind(mode):
    """The model a mode needs: the modes of one kind share a card's worker (its spool gpuN-KIND)."""
    return "fast" if MODES[mode]["fast"] else "h3"


def _alive(sp):
    try:
        w = json.loads((sp / "worker.json").read_text(encoding="utf-8"))
        if int(w["pid"]) == 0:                              # just spawned: alive for two minutes while it loads
            return w if time.time() - float(w.get("at", 0)) < 120 else None
        winx.kill0(w["pid"])                                # HERESY 2934: os.kill(pid, 0) on Linux, psutil on Windows
    except (OSError, ValueError, KeyError):
        return None
    return w if w.get("status") in ("loading", "ready", "busy") else None


def workers(kit):
    out = []
    for sp in sorted(_root(kit).glob("gpu*-*")) if _root(kit).is_dir() else []:
        gpu, kind = sp.name[3:].split("-", 1)
        w = _alive(sp)
        if not w and kind not in {_kind(m) for m in MODES}:      # a spool of a kind gone (1868's gpuN-draft): its records kept, no worker
            continue
        out.append({"gpu": int(gpu), "kind": kind, "alive": bool(w), "status": (w or {}).get("status", "gone"), "queued": len([j for j in sp.glob("*.json") if j.name != "worker.json"]),
                    "running": len(list(sp.glob("*.run")))})
    return out


def _spawn(kit, gpu, mode):
    sp = _root(kit) / f"gpu{gpu}-{_kind(mode)}"
    sp.mkdir(parents=True, exist_ok=True)
    cmd = winx.nice(5) + [str(_py(kit)), "-u", str(WORKER), "--gpu", str(gpu), "--spool", str(sp), "--idle", "600"]   # HERESY 2934
    if MODES[mode]["fast"]:
        cmd += ["--fast"]
    with open(sp / "worker.log", "ab") as log:   # HERESY 3469: the lab's copy closed, the worker keeps its own
        subprocess.Popen(cmd, cwd=str(kit), stdout=log, stderr=subprocess.STDOUT, **winx.group_kwargs())   # HERESY 2934: its own group, on Windows too
    (sp / "worker.json").write_text(json.dumps({"status": "loading", "pid": 0, "gpu": gpu, "at": time.time(), "spawned": True}), encoding="utf-8")


HERO_LAST_GONE = ("this plan asked «Hero as the last frame» (HERESY 2361), removed by HERESY 2995: its shots are made without it, "
                  "the shot's picture as the first frame alone")


def hero_last_gone(plan):
    """HERESY 2995 (the video-quality lane of 25.11.2026: with the hero's own picture as the last frame all 8 shots of «Буратино» collapsed
    within 1.5–3 s into the same portrait and the slices broke; no plan used it): 2361's «Hero as the last frame» removed. A plan of before that
    asked it (hero.last) is read as it is and shot without it; this says so (its words, or "" when the plan never asked it)."""
    h = plan.get("hero")
    return HERO_LAST_GONE if isinstance(h, dict) and h.get("last") else ""


def has_worker(kit, mode):
    """HERESY 3020: a worker of that mode's kind alive, whose queue a shot joins when no card is free (shoot() then refuses nothing)."""
    return any(x["alive"] and x["kind"] == _kind(mode) for x in workers(kit))


def first_of(src, out, w, h, focus=None):
    """HERESY 3514: the shot's picture as H3's first frame at w x h: the file itself when it is of that shape, else cropped (never squashed: the runtime
    stretches what it is given to its canvas) into a file of its own beside the video to come; the prompt's encoder and the first frame see the same one."""
    from PIL import Image
    with Image.open(src) as im:
        if not vg.off_shape(im.width, im.height, w, h):
            return str(src)
    to = Path(out).with_name(Path(out).stem + "-first.jpg")
    to.parent.mkdir(parents=True, exist_ok=True)
    try:
        vg.cropped(src, w, h, focus).save(to, quality=95)
    except BaseException:                                # a full disk: no half a picture for the first frame
        to.unlink(missing_ok=True)
        raise
    return str(to)


def vocal(take):
    """The take's own voice split from the song: the lead alone, else the voices; the newest set of stems first. None without one."""
    for what in ("lead_vocal", "vocals"):
        got = [p for ext in ("flac", "wav") for p in Path(take).glob(f"derived/stems-*/{what}.{ext}") if p.is_file()]
        if got:
            return max(got, key=lambda p: p.stat().st_mtime)
    return None


def tongue(language, words):
    """The language's name for the prompt: as the timing heard it, else by its letters; "" when neither says."""
    if TONGUES.get(str(language or "")[:2]):
        return TONGUES[str(language)[:2]]
    for pat, name in (("[ўЎ]", "Belarusian"), ("[іїєґІЇЄҐ]", "Ukrainian"), ("[а-яА-Я]", "Russian"), ("[\u05d0-\u05ea]", "Hebrew"), ("[\u0370-\u03ff]", "Greek"), ("[\u3040-\u30ff]", "Japanese"),
                      ("[\uac00-\ud7af]", "Korean"), ("[\u4e00-\u9fff]", "Chinese")):
        if re.search(pat, words or ""):
            return name
    return ""


def words_between(rows, t0, t1):
    """The very words sung in t0..t1: word by word where they are timed, else the lines whose middle falls there."""
    import timing
    out = []
    for r in sorted((r for r in rows or [] if r.get("start") is not None and r.get("end") is not None), key=lambda r: r["start"]):
        if r["end"] <= t0 or r["start"] >= t1:
            continue
        ws = timing.word_places(r)                       # HERESY 3574: one word unheard no longer hands the whole line to one shot
        if ws:
            out += [w for w, at in ws if t0 <= at < t1]
        elif t0 <= (r["start"] + r["end"]) / 2 < t1:
            out += str(r.get("text") or "").split()
    return " ".join(out)


def cut_voice(stem, t0, out, frames=LIPS_FRAMES):
    """The voice from t0 for these frames of picture: a WAV of 16 bits, stereo, 32 kHz, cut at the sample, silence past the song's end."""
    import soundfile as sf
    rate, n = sf.info(str(stem)).samplerate, round(frames / 24 * VOICE_RATE)
    a = round(float(t0) * rate)
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    p = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(stem), "-af", f"atrim=start_sample={a}:end_sample={a + round(frames / 24 * rate) + rate},asetpts=PTS-STARTPTS,aresample={VOICE_RATE},"
                        f"apad=whole_len={n},atrim=end_sample={n}", "-ac", "2", "-c:a", "pcm_s16le", str(out)], capture_output=True, text=True, timeout=300, encoding="utf-8", errors="replace")
    if p.returncode != 0 or not out.is_file():
        raise RuntimeError("ffmpeg, the voice: " + failwords.cause(p.stderr, "no output", code=p.returncode))
    return out


def lips_no(shot, stem):
    """Why this shot's lips cannot go to the voice, "" when they can."""
    if not shot.get("frame"):
        return "this shot has no picture yet: its face comes from it"
    if not (shot.get("sung") and str(shot.get("words") or "").strip()):
        return "nothing is sung in this shot"
    if float(shot["t1"]) - float(shot["t0"]) > LIPS_FRAMES / 24 + 0.02:
        return "longer than one pass of MiniMax H3 (5.17 s): cut it first"
    if stem is None:
        return "the voice is not split from the song yet: its stems first"
    return ""


def shoot_lips(kit, name, i, prompt, rows, language, stem, cards=(), tries=LIPS_TRIES, seeds=None):
    """A shot filmed to its own voice, `tries` times, each with a seed of its own, on one card; what comes goes into the shot's tries
    (videographer._shot_video_set)."""
    if not LIPS_OPEN:
        raise ValueError(LIPS_CLOSED)
    s = vg._shot_of(vg.get(kit, name), i)
    no = lips_no(s, stem)
    if no:
        raise ValueError(f"shot {i + 1}: {no}")
    said = words_between(rows, float(s["t0"]), float(s["t1"])) or str(s["words"]).replace(" / ", " ")
    lang = tongue(language, said)
    voice = _root(kit) / "voice" / f"{name}--{i:03d}--{time.strftime('%Y%m%d-%H%M%S')}-{time.time_ns() % 10 ** 6:06d}.wav"
    cut_voice(stem, s["t0"], voice)
    lead = f"{LIPS_LEAD}<d>{'[' + lang + '] ' if lang else ''}{said}</d>\n"      # first: the prompt is cut at 512 tokens
    out = []
    for k in range(max(1, min(6, int(tries)))):
        out.append(shoot(kit, name, i, lead + str(prompt or "").strip(), "draft", cards, (seeds or [None] * 6)[k], True, None, 1,
                         lips={"voice": str(voice), "stem": f"{Path(stem).parent.name}/{Path(stem).name}"}))
        time.sleep(0.002)                                 # a file's name is its millisecond
    return out


def shoot(kit, name, i, prompt, mode="draft", free_cards=(), seed=None, first=True, size=None, cards_max=None, lips=None):
    """A shot into a card's queue: the card already running a worker of this mode's kind with the shortest queue, else a free card (its worker started).
    HERESY 2995: a plan that asked the hero's picture as the last frame (2361's hero.last) is shot without it, the job saying so (said).
    HERESY 3514: size, none for the plan's own shape; its picture of another shape is cropped to it (first_of). cards_max 1: every shot
    of this take goes to one card, the one its others already wait on, and none is spread (h3_queue).
    HERESY 3517: lips {voice, stem}: one pass of 124 frames to that voice (shoot_lips)."""
    if mode not in MODES:
        raise ValueError("draft, fast or final")
    gone = not_here(kit)                            # HERESY 3157: its words in one place
    if gone:
        raise FileNotFoundError(gone)
    plan = vg.get(kit, name)
    s = vg._shot_of(plan, i)
    prompt = str(prompt or "").strip()
    if not prompt:
        raise ValueError("no prompt for this shot: write its scene first")
    no = hero_rules.refusal(plan.get("hero"), prompt)    # HERESY 3516
    if no:
        raise ValueError(f"shot {i + 1}: {no}")
    w, h = SIZES[mode].get(size or vg.format_of(plan), SIZES[mode]["16:9"])
    with LOCK:
        mine = [x for x in workers(kit) if x["alive"] and x["kind"] == _kind(mode)]
        cards = sorted(mine, key=lambda x: x["queued"] + x["running"])
        if cards_max == 1:                              # HERESY 3514: where this take's others wait or are being made
            own = [x for x in cards if any(h3_queue.capped(j) for j in (_root(kit) / f"gpu{x['gpu']}-{x['kind']}").glob(f"{name}--*") if j.suffix in (".json", ".run"))]
            cards, free_cards = own or cards, () if own else free_cards
        gpu = cards[0]["gpu"] if cards and (cards[0]["queued"] + cards[0]["running"] == 0 or not free_cards) else None
        busy = {x["gpu"] for x in workers(kit) if x["alive"]}
        fresh = [g for g in free_cards if g not in busy]
        if gpu is None and fresh:
            gpu = fresh[0]
            _spawn(kit, gpu, mode)
        if gpu is None and cards:
            gpu = cards[0]["gpu"]
        if gpu is None:
            raise RuntimeError(f"no card free for MiniMax H3 now: it needs about {round(need_mb(mode) / 1024)} GB of one card")   # HERESY 3177: its mode's
        sp = _root(kit) / f"gpu{gpu}-{_kind(mode)}"
        sp.mkdir(parents=True, exist_ok=True)
        now = time.time()
        stamp = time.strftime("%Y%m%d-%H%M%S", time.localtime(now)) + f"-{int(now * 1000) % 1000:03d}"
        out = vg.shots_dir(kit, name) / f"{stamp}-{i:03d}.mp4"
        pic = ""
        if first and s.get("frame"):
            try:
                pic = first_of(vg.frame_path(kit, name, s["frame"]), out, w, h, s.get("focus"))   # HERESY 3514
            except (OSError, ValueError) as e:
                if cards_max == 1:                      # HERESY 3514, 3517: never from its words alone there: H3 would draw another face
                    raise ValueError(f"shot {i + 1}: its picture cannot be read ({e})")
                pic = ""
        job = {"name": name, "i": i, "t0": s["t0"], "t1": s["t1"], "prompt": prompt, "seconds": round(max(4.0, min(15.0, s["t1"] - s["t0"])), 2),
               "width": w, "height": h, "steps": MODES[mode]["steps"], "seed": int(seed or random.randint(1000, 999999999)), "first": pic, "out": str(out),
               "mode": mode, "gpu": gpu, "queued": now}
        if cards_max:                                   # HERESY 3514
            job["cards_max"] = int(cards_max)
        said = hero_last_gone(plan)                     # HERESY 2995: 2361's last frame no more, a plan that asked it told so
        if said:
            job["said"] = said
        pf, want = pass_frames(w, h), int(round(job["seconds"] * 24))   # HERESY 2356: a little past one pass: one pass, no seam (the clip stretches it)
        if pf < want <= pf * STRETCH:
            job["frames"] = pf
        if lips:                                        # HERESY 3517
            job.update(frames=LIPS_FRAMES, voice=lips["voice"], lips={"t0": s["t0"], "stem": lips["stem"]})
        f = sp / f"{name}--{i:03d}--{stamp}.json"
        tmp = f.with_suffix(".part")
        tmp.write_text(json.dumps(job, ensure_ascii=False), encoding="utf-8")
        tmp.replace(f)
    return dict(job, file=f.name)


COLLECTING = threading.Lock()   # HERESY 2308


def landing(kit, name):
    """HERESY 3514: the take's shots that are made and not yet set into the plan (a collect in another thread is at them): [i]. The night queue took the
    last one of a stage for «no video came»."""
    out = []
    for f in _root(kit).glob(f"gpu*-*/{name}--*.done") if _root(kit).is_dir() else []:
        try:
            out.append(int(f.name[len(name) + 2:].split("--")[0]))
        except ValueError:
            continue
    return out



def collect(kit):
    if not COLLECTING.acquire(blocking=False):      # HERESY 2308: another collect is at it: it sets them
        return []
    try:
        return _collect(kit)
    finally:
        COLLECTING.release()


def _collect(kit):
    """What the workers made, set into their shots (a .done becomes .set; a shot whose times changed keeps its video aside: .aside)."""
    done = []
    for f in sorted(_root(kit).glob("gpu*-*/*.done")) if _root(kit).is_dir() else []:
        try:
            try:
                job = json.loads(f.read_text(encoding="utf-8"))
            except ValueError:                              # HERESY 3461: a .done still being written (a worker before 3461) is read next time;
                if time.time() - f.stat().st_mtime < 120:   # only one that stays unreadable is put aside as bad
                    continue
                raise
            vg.shot_video_set(kit, job["name"], job)
            f.replace(f.with_suffix(".set"))
            done.append(job["name"])
            if job.get("lips"):                         # HERESY 3517
                _voices(kit, job["name"])
        except vg.Moved:
            f.replace(f.with_suffix(".aside"))
        except (OSError, ValueError, KeyError):
            f.replace(f.with_suffix(".bad"))
    return done


def status(kit, name):
    """A take's shots on their way: queued, running (with how long), failed (and why); and the workers."""
    vg._file(kit, name)                                  # HERESY 3461: a take's name only (a «*» in a glob reached every take's jobs)
    collect(kit)
    jobs = []
    for sp in sorted(_root(kit).glob("gpu*-*")) if _root(kit).is_dir() else []:
        w = _alive(sp) or {}
        for f in sp.iterdir():
            if not f.name.startswith(name + "--") or f.suffix not in (".json", ".run", ".failed"):
                continue
            try:
                j = json.loads(f.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            job = {"i": j.get("i"), "state": {".json": "queued", ".run": "running", ".failed": "failed"}[f.suffix], "mode": j.get("mode"),
                   "gpu": j.get("gpu"), "since": round(time.time() - (f.stat().st_mtime if f.suffix == ".run" else j.get("queued", time.time()))),
                   "error": j.get("error", ""), "file": f.name, **({"lips": True} if j.get("lips") else {})}   # HERESY 3517
            if f.suffix == ".run" and w.get("job") == f.stem and w.get("steps"):      # HERESY 1870: the step it is at
                job.update(step=w.get("step"), steps=w.get("steps"))
            jobs.append(job)
    # HERESY 3177b (the proof of 3157: a draft that ran out of memory, shot again and set into the plan, still showed «H3 failed» on its card):
    # a failure that a later try of the same shot answers (queued, running, made or set) is past and not listed; its record stays on disk
    later = {}
    for sp in sorted(_root(kit).glob("gpu*-*")) if _root(kit).is_dir() else []:
        for f in sp.glob(f"{name}--*"):
            if f.suffix in (".json", ".run", ".done", ".set") and f.name != "worker.json":
                try:
                    _, i, stamp = f.stem.rsplit("--", 2)
                except ValueError:
                    continue
                later[int(i)] = max(later.get(int(i), ""), stamp)
    jobs = [j for j in jobs if not (j["state"] == "failed" and later.get(j["i"], "") > j["file"].rsplit("--", 1)[-1])]
    return {"name": name, "jobs": sorted(jobs, key=lambda j: (j["i"] or 0)), "workers": workers(kit), **ready(kit)}


def cancel(kit, name, i=None):
    """Queued shots of a take taken back (one, or all); a running one ends on its own."""
    vg._file(kit, name)                                  # HERESY 3461: a take's name only (a «*» in a glob reached every take's jobs)
    n = 0
    for f in _root(kit).glob(f"gpu*-*/{name}--*.json") if _root(kit).is_dir() else []:
        if i is None or f.name.startswith(f"{name}--{int(i):03d}--"):
            try:                                         # HERESY 3514: the picture cropped for it goes with it (made here from the shot's own)
                out = Path(json.loads(f.read_text(encoding="utf-8"))["out"])
                out.with_name(out.stem + "-first.jpg").unlink(missing_ok=True)
            except (OSError, ValueError, KeyError, TypeError):
                pass
            f.unlink(missing_ok=True)
            n += 1
    _voices(kit, name)                                   # HERESY 3517
    return {"cancelled": n}


def _voices(kit, name):
    """HERESY 3517: the voices cut for a take's shots that no shot waiting or being filmed needs any more."""
    d = _root(kit) / "voice"
    left = {}
    for f in list(d.glob(f"{name}--*.wav")) if d.is_dir() else []:
        if not left:
            left = {"": ""}
            for j in _root(kit).glob(f"gpu*-*/{name}--*"):
                if j.suffix in (".json", ".run"):
                    try:
                        left[str(json.loads(j.read_text(encoding="utf-8")).get("voice") or "")] = 1
                    except (OSError, ValueError):
                        return                          # being written: at the next look
        if str(f) not in left and time.time() - f.stat().st_mtime > 30:   # a voice just cut, its shots on their way into the queue
            f.unlink(missing_ok=True)


def stop_workers(kit):
    """The workers sent away now (their cards back): a running shot is lost."""
    n = 0
    for x in workers(kit):
        if x["alive"]:
            sp = _root(kit) / f"gpu{x['gpu']}-{x['kind']}"
            w = _alive(sp)
            try:
                winx.kill_group_of(w["pid"], signal.SIGTERM)    # HERESY 2934: the tree on Windows
                n += 1
            except (OSError, ValueError, KeyError, TypeError):
                continue
            for run in sp.glob("*.run"):                    # HERESY 2305: the shot it was making is lost, and said so; a .run left behind
                try:                                        # read «running» for ever and counted against the card when the next shot was placed
                    spec = json.loads(run.read_text(encoding="utf-8"))
                    run.with_suffix(".failed").write_text(json.dumps(dict(spec, status="failed", error="stopped: the worker was sent away mid-shot"),
                                                                     ensure_ascii=False), encoding="utf-8")
                    run.unlink(missing_ok=True)
                except (OSError, ValueError):
                    pass
    return {"stopped": n}


def release_idle(kit, wait=45):
    """HERESY 2323 (the night test of 10.11: «Upscale all» right after the last H3 shot found no card, three idle H3 workers keeping theirs for
    their ten minutes): the workers with nothing queued or running sent away now, their cards back for SeedVR2; waited for until their
    processes are gone (wait seconds at most). The cards freed, [gpu]."""
    gone = []
    for x in workers(kit):
        if not x["alive"] or x["status"] != "ready" or x["queued"] or x["running"]:
            continue
        w = _alive(_root(kit) / f"gpu{x['gpu']}-{x['kind']}")
        try:
            pid = int(w["pid"])
            winx.kill_group_of(pid, signal.SIGTERM)           # HERESY 2934
            gone.append((x["gpu"], pid))
        except (OSError, ValueError, KeyError, TypeError):
            continue
    t0 = time.time()
    while gone and time.time() - t0 < wait:
        left = []
        for g, pid in gone:
            try:
                winx.kill0(pid)
                left.append(pid)
            except OSError:
                pass
        if not left:
            break
        time.sleep(1)
    return [g for g, _ in gone]


def spread(kit, cards):
    """HERESY 2323 (Viktor 10.11.2026: «у меня в настройках в студии же выставлено на лабы 3 видеокарты. H3 он гнал на одной карте»): shots waiting
    in the queues while a card of the lab's jobs has room and no worker of H3: a worker started there (it takes the waiting shots of the other
    queues, h3_worker.steal), one a card, as many as shots wait beyond one for each worker there is (a single shot does not start a second
    card while its worker loads). cards(most, exclude): the lab's free cards (more_gpus), asked only then. The started cards, [gpu]."""
    root = _root(kit)
    if not root.is_dir():
        return []
    waiting = [j for j in root.glob("gpu*-h3/*.json") if j.name != "worker.json"]
    if not waiting:
        return []
    kept = [j for j in waiting if h3_queue.capped(j)]    # HERESY 3514: shots that keep to one card start none beside it; with no worker left at all, one
    with LOCK:
        alive = [x["gpu"] for x in workers(kit) if x["alive"]]
        want = max(len(waiting) - len(kept) - len(alive), 1 if kept and not alive else 0)
        got = list(cards(want, alive) or []) if want > 0 else []
        for g in got:
            _spawn(kit, g, "draft")
    return got


def collector(kit, every=10, cards=None):
    while True:
        try:
            collect(kit)
            if cards:                                   # HERESY 2323: every free card of the lab's jobs takes a share of the waiting shots
                spread(kit, cards)
        except Exception:  # noqa: BLE001 — the thread must not die of one odd file
            pass
        time.sleep(every)
