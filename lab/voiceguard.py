"""HERESY 3530: «A voice is heard in this instrumental»: the guard of instrumentals. The Musician sometimes sings where it was asked not to; the take is
split as the Refiner splits it (BS-Roformer ep317, stems_job.py) and its voice's loudest ten seconds are weighed against the whole mix. Measured
26.12.2026 on 192 instrumentals of the 4.6B and the 3B judged by three listeners (MISC/…/instru-probe/guard_probe.py): at FLOOR_DB it catches 71 of the
72 with a voice and names 10 of the 120 without one (a lead synth, a flute or a choir pad is heard as a voice too), so it asks and never acts.

    listen(audio, name="", wait_s=…, gone=…)   a sound file heard: {db, at, all_db, by, took}, or None when its turn did not come; it blocks. The
                                               Radio's author calls this on a song in its spool, before the song goes to the air; heard(r) is the verdict
    ask(name, run)                             the page's question about a take of the library (GET /voice): kept, else queued behind everything
    marks() · follow(old, new) · drop() · way()

The lowest of the lab's jobs. One split at a time, begun only while nothing else wants its place, and it gives the place back at once, its half-done split
thrown away and begun again later: on a card of the lab's jobs with room for it, never one another job was just given, never one a training is on; on the
engine's own card only while the engine is idle and as much stays free beside the split as the largest song takes at its start (SONG_MB); it leaves when a
song begins there, when another job is given the card, or when the guard of the cards finds no room (gpu_guard's yielders). Where no card could ever take it
(way() is «processor») it runs on the processor, below everything (nice 19, a quarter of the cores), and stands still while a song is sung or another heavy
job runs. The split is its own and is not kept, nor are the take's stems read in its place: the floor stands on what the model says of 44.1 kHz in four
overlapping windows. One quiet voice read -23.7 dB so, as in the probe; -18.8 in two windows, and -30.7 from the 48 kHz the Refiner's split hands it."""
import json
import os
import shutil
import signal
import subprocess
import tempfile
import threading
import time
from pathlib import Path

import cards_busy
import gpu_guard
import winx

HERE = Path(__file__).resolve().parent
FLOOR_DB = -24.9           # the middle of the probe's gap: the quietest voice it caught at -23.7, the loudest clean take under it at -26.1; this path read that voice at -24.3
LOUD_S, TOP_HZ = 10, 8000  # the loudest ten seconds, under 8 kHz, as the probe read them
# what stays free on the engine's card beside the split. The engine sizes the music's cache in a song's first moment (pipeline_kv_fit, 3121: three sets of the
# whole context, 10.9 GB, and 1.75 GB of room), before the split can have left; short of it, it takes 8 bits or two streams, another take of the same seeds.
# (The check of 3530: 8,000, and 3,000 beside a loaded model, let that happen on a single 24 GB card)
SONG_MB = 13000
WAIT_S = 3 * 3600          # a take waits this long for its turn, then is left unheard
LOOK_S, WATCH_S = 10, 0.25
H = {}                     # setup(): the lab's own parts
S = {"proc": None, "card": None, "leave": threading.Event(), "way": ""}
TURN, LOCK = threading.Lock(), threading.Lock()
QUEUE, FAILED = {}, {}     # {take: since}; {take: why}
WORK = {"on": False}


def setup(**kw):
    """kit, outputs, cache, py, jobs, lock, take_dir, own_part (collection's), ready (need_stems), need (MB), roles (the cards of the lab's jobs), claimed,
    claims_lock, engine_card, engine (its /hardware), training_now, heavy (the lab's heavy lock), collection, config_dir, say"""
    H.update(kw)
    _sweep()
    gpu_guard.register_yielder(_held, _leave)


def _sweep():
    """what a lab that ended left: its folder, and its split, which on the processor may stand still for ever, holding its memory. Another lab's that runs
    now (its pid is in the folder's name) stays."""
    for d in (Path(H["kit"]) / "tmp").glob("voiceguard-*"):
        owner = d.name.split("-")[1]
        if owner.isdigit() and int(owner) != os.getpid() and winx.alive(int(owner)):
            continue
        try:
            pid = int((d / "pid").read_text(encoding="utf-8"))
            if any(d.name in w for w in winx.proc_cmdline(pid)):
                winx.kill_group(pid, getattr(signal, "SIGKILL", signal.SIGTERM))
        except (OSError, ValueError):
            pass
        shutil.rmtree(d, ignore_errors=True)


# ── the measure ───────────────────────────────────────────────────────────────
def _tenths(path):
    """the power under TOP_HZ of each tenth of a second, mono"""
    import numpy as np
    import soundfile as sf
    out = []
    with sf.SoundFile(str(path)) as f:
        n = f.samplerate // 10
        top = int(TOP_HZ * n / f.samplerate) + 1
        w = np.hanning(n).astype("float32")               # without it the cymbals above 8 kHz leak under it
        for b in f.blocks(blocksize=n * 200, dtype="float32", always_2d=True):
            m = b.mean(1)
            m = m[:len(m) // n * n].reshape(-1, n)
            if len(m):
                out.append((np.abs(np.fft.rfft(m * w, axis=1)[:, :top]) ** 2).sum(1) * 2 / n / float((w ** 2).sum()))
    return np.concatenate(out) if out else np.zeros(0)


def _as_heard(audio, dst):
    """AUDIO as the probe gave it to the model: 44.1 kHz, the rate BS-Roformer ep317 learned at. stems_job.py gives a model the take's own 48 kHz as if it
    were that (its spectrum 9 % lower than the model learned), and the floor was not measured on what comes out of it"""
    import numpy as np
    import soundfile as sf
    y, rate = sf.read(str(audio), dtype="float32", always_2d=True)
    y = np.repeat(y, 2, axis=1) if y.shape[1] == 1 else y[:, :2]
    if rate != 44100:
        from math import gcd
        from scipy.signal import resample_poly
        k = gcd(44100, rate)
        y = resample_poly(y, 44100 // k, rate // k, axis=0).astype("float32")
    sf.write(str(dst), y, 44100, subtype="FLOAT")
    return dst


def measure(mix, voice):
    """{db: the voice's loudest ten seconds beside the whole mix, at: where they begin (s), all_db: the whole voice beside it, seconds}"""
    import numpy as np
    a, b = _tenths(mix), _tenths(voice)
    n = min(len(a), len(b))
    if not n:
        raise ValueError("no sound to hear")
    a, b = a[:n], b[:n]
    k, whole = min(LOUD_S * 10, n), float(a.mean())
    if whole < 1e-10:                                  # a silent take holds no voice
        return {"db": -99.0, "at": 0.0, "all_db": -99.0, "seconds": n / 10}
    c = np.convolve(b, np.ones(k) / k, "valid")
    db = lambda p: round(max(-99.0, float(10 * np.log10((p + 1e-13) / whole))), 1)   # noqa: E731
    return {"db": db(float(c.max())), "at": round(int(c.argmax()) / 10, 1), "all_db": db(float(b.mean())), "seconds": n / 10}


def heard(r):
    return bool(r) and r["db"] >= FLOOR_DB


# ── the turn ──────────────────────────────────────────────────────────────────
def _engine():
    """whether the engine sings now. One that is not there sings nothing; one that does not answer in time may be singing: True"""
    try:
        return bool(H["engine"]().get("busy"))
    except OSError as e:
        return not isinstance(getattr(e, "reason", None) or e, ConnectionRefusedError)
    except Exception:  # noqa: BLE001: an answer cut in the middle, or not its words
        return True


def _songs(card):
    """whether songs may be sung on this card. Where the engine's card is not known (it was started by hand on a Linux with systemd: the AppImage) any may be"""
    e = H["engine_card"]()
    return e is None or e == card


def _cards():
    """the cards of the lab's jobs; [] on a machine without one, None where they could not be read now (a driver that hangs is no computer without a card)"""
    try:
        mine = H["roles"]()
        return [c for c in gpu_guard.snapshot() if c["index"] in mine]
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as e:
        return [] if winx.no_card(e) else None


def way():
    """where the guard could run here: «card» (one the engine does not sing on could hold the split), «own» (the engine's own card alone could, between the
    songs, with a song's room left), «processor» (none could), «» (the stems' models are not here). The page's switch is on by itself only for «card»: a
    computer with one card works as it did until its user turns the guard on."""
    try:
        H["ready"]()
    except RuntimeError:
        return ""
    if not H["sees_cards"]():
        return "processor"
    need, own, cards = H["need"](), False, _cards()
    if cards is None:
        return S["way"] or "processor"                 # as it was when they were read
    for c in cards:
        most = (min(c["total_mb"], c["limit_mb"]) if c.get("limit_mb") else c["total_mb"]) - gpu_guard.SPARE_MB
        songs = _songs(c["index"])
        if c["ok"] and not songs and most >= need:
            S["way"] = "card"
            return "card"
        own = own or (c["ok"] and most >= need + SONG_MB)
    S["way"] = "own" if own else "processor"
    return S["way"]


def _claims():
    """{card: MiB} given to jobs a moment ago, or None: a card is being picked this very moment. Never waited for: the picker holds that lock while it asks
    this split to leave (_leave), and a watch that waits for the lock does not see the asking."""
    if not H["claims_lock"].acquire(timeout=0.05):
        return None
    try:
        return dict(H["claimed"]())
    finally:
        H["claims_lock"].release()


def _trained():
    """the cards a training is on: its need grows with the song it reads, and a split beside it could end it. None: one runs, and where is not known"""
    if not H["training_now"]():
        return set()
    return {g for h in cards_busy.holders() if h["kind"] == "training" for g in h["gpus"]} or None


def _place():
    """a card's index, «cpu», or None: not now"""
    w = way()
    if not w or (w == "processor" and H["training_now"]()):
        return None
    busy = _engine()
    if w == "processor":                               # tens of minutes there: never because the driver was slow to answer
        return None if busy or H["heavy"].locked() or (H["sees_cards"]() and _cards() is None) else "cpu"
    less, trained, need = _claims(), _trained(), H["need"]()
    if less is None or trained is None:
        return None
    fit = [c for c in _cards() or [] if c["ok"] and not less.get(c["index"]) and c["index"] not in trained
           and (not busy and c["room_mb"] >= need + SONG_MB if _songs(c["index"]) else c["room_mb"] >= need or gpu_guard.empty_fits(c, need))]
    return max(fit, key=lambda c: c["room_mb"])["index"] if fit else None


def _held():
    p = S["proc"]
    return {S["card"]: H["need"]()} if p and p.poll() is None and S["card"] is not None else {}


def _leave(card):
    """gpu_guard's yielder: another job needs the card"""
    if S["card"] != card or not S["proc"]:
        return False
    S["leave"].set()
    t0 = time.time()
    while S["proc"] is not None and time.time() - t0 < 10:
        time.sleep(0.1)
    return S["proc"] is None


def _stand(p, still):
    """the processor's split stands still, or goes on"""
    if not winx.NT:
        winx.kill_group(p.pid, signal.SIGSTOP if still else signal.SIGCONT)
        return
    import psutil
    top = psutil.Process(p.pid)
    for x in [top] + top.children(recursive=True):
        x.suspend() if still else x.resume()


def _end(p):
    try:
        winx.kill_group(p.pid, getattr(signal, "SIGKILL", signal.SIGTERM))
    except OSError:
        pass
    try:
        p.wait(20)
    except subprocess.TimeoutExpired:
        pass


def _split(audio, place, name, gone):
    """one split at PLACE, measured; None when it gave its place back"""
    base = Path(H["kit"]) / "tmp"
    base.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix=f"voiceguard-{os.getpid()}-", dir=str(base)))
    cpu = place == "cpu"
    env = dict(os.environ, CUDA_DEVICE_ORDER="PCI_BUS_ID", CUDA_VISIBLE_DEVICES="" if cpu else str(place))
    cmd = [str(H["py"]), str(HERE / "stems_job.py"), str(tmp / "take.wav"), str(tmp / "out"), "vocals"]
    env.pop("LAB_SPLIT_OVERLAP", None)                 # the model's own four windows, on the processor too: two move a quiet voice by 5 dB
    if cpu:                                            # a quarter of the cores at most
        n = str(max(1, min(16, (os.cpu_count() or 4) // 4)))
        env.update(OMP_NUM_THREADS=n, MKL_NUM_THREADS=n, OPENBLAS_NUM_THREADS=n)
        cmd = winx.nice(19) + cmd
    job = {"status": "running", "started": time.time(), "kind": "voice", "gpu": None if cpu else place}
    key, p, still, t0 = f"voice:{name or Path(audio).stem}", None, False, time.time()
    songs, r, how = not cpu and _songs(place), None, winx.group_kwargs()
    if cpu and winx.NT:                                # no nice there: the idle class, for it and what it starts
        how["creationflags"] = how.get("creationflags", 0) | getattr(subprocess, "IDLE_PRIORITY_CLASS", 0x40)
    S["leave"].clear()
    try:
        _as_heard(audio, tmp / "take.wav")
        with open(tmp / "err", "wb") as err, open(tmp / "said", "wb") as said:
            S["card"] = None if cpu else place
            p = S["proc"] = subprocess.Popen(cmd, env=env, stdin=subprocess.DEVNULL, stdout=said, stderr=err, **how)
        (tmp / "pid").write_text(str(p.pid), encoding="utf-8")
        with H["lock"]:
            H["jobs"][key] = job
        while p.poll() is None:
            busy = (cpu or songs) and _engine()
            if gone() or S["leave"].is_set() or (not cpu and ((busy and songs) or (_claims() or {}).get(place))):
                _end(p)
                return None
            if cpu and (busy or H["heavy"].locked()) != still:
                still = not still
                try:
                    _stand(p, still)
                except Exception:  # noqa: BLE001: ended meanwhile, or it cannot be stopped here: it gives its place back whole
                    _end(p)
                    return None
                job["label"] = "stands still: something else is at work" if still else ""
            time.sleep(WATCH_S)
        if p.returncode:
            words = (tmp / "err").read_text(encoding="utf-8", errors="replace")
            if not cpu and cards_busy.ran_out(words):  # its room was taken meanwhile: not a fault of the take
                return None
            raise RuntimeError("the split failed: " + (words.strip().splitlines() or ["no output"])[-1][-300:])
        r = dict(measure(audio, tmp / "out" / "vocals.flac"), by="processor" if cpu else f"GPU{place}", took=round(time.time() - t0, 1))
        return r
    finally:
        if p is not None and p.poll() is None:         # whatever went wrong here, the split does not go on without its watch
            _end(p)
        S["proc"], S["card"] = None, None
        with H["lock"]:
            if r is None and job["status"] == "running":   # it gave its place back: the activity says «stopped», not «done»
                job["status"] = "cancelled"
            if H["jobs"].get(key) is job:
                H["jobs"].pop(key)
        shutil.rmtree(tmp, ignore_errors=True)


def listen(audio, name="", wait_s=WAIT_S, gone=lambda: False):
    """AUDIO split and measured in its turn: what measure() says, with by (which card, or the processor) and took (s); None when its turn did not come
    within wait_s or gone() said to stop. RuntimeError in words when the stems' models are not here or the split failed."""
    H["ready"]()
    t0 = time.time()
    while time.time() - t0 < wait_s and not gone():
        if not TURN.acquire(timeout=1):
            continue
        try:
            place = _place()
            r = None if place is None else _split(audio, place, name, gone)
        finally:
            TURN.release()
        if r is not None:
            return r
        for _ in range(int(LOOK_S * 10)):              # not now, or it gave way: asked again in a while
            if gone() or time.time() - t0 >= wait_s:
                break
            time.sleep(0.1)
    return None


# ── the library's takes ───────────────────────────────────────────────────────
def _audio(d):
    return next((d / f for f in ("audio.wav", "audio.flac", "audio.mp3") if (d / f).is_file()), None)


def _file(name):
    return Path(H["cache"]) / f"{name}.voice.json"


def kept(name):
    """what was heard in this take, while its sound is the same; None when nothing was"""
    f, a = _file(name), _audio(H["take_dir"](name))
    try:
        if a and f.stat().st_mtime >= a.stat().st_mtime:
            r = json.loads(f.read_text(encoding="utf-8"))
            return r if isinstance(r.get("db"), (int, float)) else None
    except (OSError, ValueError, AttributeError):
        pass
    return None


def _keep(name, r):
    f = _file(name)
    f.parent.mkdir(exist_ok=True)
    part = Path(str(f) + ".part")
    part.write_text(json.dumps(r), encoding="utf-8")
    os.replace(part, f)


def _worker():
    while True:
        with LOCK:
            name = next(iter(QUEUE), None)
            if name is None:
                WORK["on"] = False
                return
        try:
            d = H["take_dir"](name)
            r = listen(_audio(d), name, gone=lambda: name not in QUEUE or not _audio(d))
            if r:
                _keep(name, r)
                if heard(r):
                    H["say"](f"a voice is heard in the instrumental {name}: its loudest ten seconds at {r['at']} s, {r['db']} dB beside the mix ({r['by']})")
            elif _audio(d):
                FAILED[name] = f"its turn did not come in {WAIT_S // 3600} hours"
        except Exception as e:  # noqa: BLE001: a take gone, a split that failed: said, the queue goes on
            FAILED[name] = winx.said(e)
            H["say"](f"the guard of instrumentals could not hear {name}: {FAILED[name]}")
        with LOCK:
            QUEUE.pop(name, None)


def ask(name, run=False):
    """{name, done, db, at, heard, fine} when the take was heard; else {name, done: False, waiting | failed}. run: queued when it was not. ValueError for a
    take that is not an instrumental the Musician sang."""
    d = H["take_dir"](name)
    r = kept(name)
    if r:
        return {"name": name, "done": True, "db": r["db"], "at": r["at"], "heard": heard(r), "fine": name in _fine()}
    if run:
        own = H["own_part"](d) or {}
        if not own.get("instrumental") or own.get("kind") not in ("generated", "regenerated", "rerendered"):
            raise ValueError("only an instrumental the Musician sang is heard for a voice")
        _off().unlink(missing_ok=True)
        with LOCK:
            FAILED.pop(name, None)
            QUEUE.setdefault(name, time.time())
            if not WORK["on"]:
                WORK["on"] = True
                threading.Thread(target=_worker, daemon=True, name="voiceguard").start()
    return {"name": name, "done": False, "waiting": name in QUEUE, **({"failed": FAILED[name]} if name in FAILED else {})}


def _off():
    return Path(H["cache"]) / "voiceguard-off"


def drop():
    """the switch turned off: nothing more is heard, a take sung again neither (follow), until the page asks anew; a split at work gives its place back"""
    _off().parent.mkdir(exist_ok=True)
    _off().touch()
    with LOCK:
        n = len(QUEUE)
        QUEUE.clear()
    return n


def follow(old, new):
    """a take the guard had heard a voice in was sung again: the new ones are heard too"""
    try:
        if heard(kept(old)) and not _off().exists():
            for n in new:
                ask(n, True)
    except (OSError, ValueError, FileNotFoundError):
        pass


def _fine():
    return set(H["collection"].load(H["config_dir"]()).get("voice_fine") or [])


def marks():
    """{marks: {take: {db, at}} heard and not said to be fine, pending: the takes that wait, way, floor}"""
    fine, out = _fine(), {}
    for f in Path(H["cache"]).glob("*.voice.json"):
        name = f.name[:-len(".voice.json")]
        try:
            r = None if name in fine else kept(name)
        except (OSError, ValueError):                  # a take in the trash, or gone
            continue
        if heard(r):
            out[name] = {"db": r["db"], "at": r["at"]}
    return {"marks": out, "pending": list(QUEUE), "way": way()}
