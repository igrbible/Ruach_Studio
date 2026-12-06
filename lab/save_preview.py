"""G9-4 (Viktor's decisions of 28.11.2026, «из HOT-Step в приоритет»: previews at checkpoints; the PLAN's orders of 28.11): a run with
«Preview each save» on gets, for each of its saves, a short song sung with that save, through the Studio's own queue, listed on the save's chip.

Off (the default), nothing here runs and a run is as it was. On, the lab's watcher (training._watch, every 5 s and once at the run's end)
hands each numbered save it has not seen to tick(): the save, if it fits the model in use, goes into loras/RUN/ (training.publish, as a click on its chip does), and the lab's
own API sings it (POST /api/v1/songs: the engine's queue, behind any song already in it, its takes filed into the workspace «Trainer previews /
RUN»): PREVIEW_S seconds, the set's first caption (its style; its lyrics, or instrumental), the same seeds for every save so the saves are heard
side by side, the save at strength 1 in both halves, Direct. One preview at a time a run, in the order of the saves.

The model is the Studio's own (a preview never changes the engine's model under the person singing): when the run's base is another line than
the model in use (lab/lora_bases.py: «other», e.g. a YuE2 run while the Studio sings on the 4.6B), the save is not sung and says why in words, as
the Musician would mark it, and is not put into loras/ either. Each save's state is kept in training/RUN/previews.json, {file: {status: waiting | queued | singing | done | skipped | failed,
take?, job?, why?, said?, model?, t}} (said: [an English sentence with {0}, its value], which the page translates), and training.checkpoints() hands it to the page on the save's chip."""
import json
import os
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

PREVIEW_S = 20
SEED = 4242
WORKSPACE = "Trainer previews"
LAB = f"http://127.0.0.1:{os.environ.get('LAB_PORT', '41870')}"
ENGINE = f"http://127.0.0.1:{os.environ.get('YUE2CPP_PORT', '7777')}"
POLL_S = 3.0
GIVE_UP_S = 3 * 3600                                   # a job not done in three hours (a long queue of songs) is said so, not watched for ever
_LOCKS = {}
_BUSY = {}
_PENDING = {}                                           # a run's tick that came while its previews were under way: taken by that thread
_GUARD = threading.Lock()


def _http(url, body=None, timeout=60):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method="POST" if data is not None else "GET",
                                 headers={"Content-Type": "application/json"} if data is not None else {})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode() or "{}")


def _file(d):
    return Path(d) / "previews.json"


def read(d):
    """training/RUN/previews.json as a dict, {} when there is none or it does not read."""
    try:
        v = json.loads(_file(d).read_text(encoding="utf-8"))
        return v if isinstance(v, dict) else {}
    except (OSError, ValueError):
        return {}


def _put(d, file, **rec):
    with _GUARD:
        all_ = read(d)
        cur = dict(all_.get(file) or {})
        cur.update(rec, t=round(time.time(), 1))
        all_[file] = cur
        tmp = _file(d).with_suffix(".json.part")
        tmp.write_text(json.dumps(all_, ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(tmp, _file(d))


def parse_caption(text):
    """{style, lyrics} of a caption as the trainer reads one (trainer/prompt.py, not imported: it loads the model's module): the style first, the
    lyrics from a [Lyrics] line (dropped) or the first other [section] line on."""
    lines = str(text or "").splitlines()
    at = next((i for i, ln in enumerate(lines) if ln.strip().startswith("[") and ln.strip().endswith("]")), len(lines))
    rest = lines[at:]
    if rest and rest[0].strip().lower() == "[lyrics]":
        rest = rest[1:]
    return {"style": "\n".join(lines[:at]).strip(), "lyrics": "\n".join(rest).strip()}


def prompt_of(kit, dataset):
    """(style, lyrics) of the set's first caption (its .txt beside the first track), else the set's own style and no lyrics."""
    root = Path(kit) / "datasets" / "prepared" / str(dataset)
    try:
        ds = json.loads((root / "dataset.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        ds = {}
    for t in ds.get("tracks") or []:
        cap = root / f"{t.get('stem')}.txt"
        if cap.is_file():
            got = parse_caption(cap.read_text(encoding="utf-8"))
            if got["style"]:
                return got["style"], got["lyrics"]
    return str(ds.get("style") or "").strip(), ""


def request(kit, run, meta, lora_id, tag):
    """The body the lab's API is asked to sing for one save."""
    style, lyrics = prompt_of(kit, meta.get("dataset"))
    body = {"style": style or "music", "mode": "direct", "duration": PREVIEW_S, "min_seconds": PREVIEW_S, "music_seed": SEED, "sound_seed": SEED,
            "loras": [{"id": lora_id, "ar": 1.0, "nar": 1.0}], "title": f"Preview · {run} · {tag}", "workspace": f"{WORKSPACE} / {run}",
            "output_format": "mp3"}
    if lyrics:
        body["lyrics"] = lyrics
    else:
        body["instrumental"] = True
    return body


def _ended(d, file, status, said, arg="", **rec):
    """A preview's end in words: why in English (the log, an older page), said = [the sentence, its one value] for the page to translate."""
    return _put(d, file, status=status, why=said.replace("{0}", str(arg)), said=[said, str(arg)], **rec)


def _model_fit(kit, run, path):
    """(the model in use, its fit with this save) by lora_bases, as the Musician marks it, judged on the save's own file before it goes into
    loras/; ("", "unknown") when the engine does not say."""
    import lora_bases
    try:
        model = os.path.basename(str(_http(ENGINE + "/props", timeout=20).get("model") or ""))
    except (OSError, ValueError):
        return "", "unknown"
    m = lora_bases.model_line(kit, model)
    return m["label"], lora_bases.fit(m["line"], lora_bases.file_line(kit, Path(path), run)[0])


def sing(kit, run, d, ck, publish):
    """One save's preview, start to end: the fit, into loras/, the API's job, watched to its take. Every end is recorded in words."""
    file = ck["file"]
    label, fit = _model_fit(kit, run, Path(d) / file)
    if fit == "other":                                 # not sung, so not put into loras/ either: the Musician's list grows only by saves heard
        return _ended(d, file, "skipped", "the Studio sings on {0}, and this run was trained on another model: a preview there would not be this save's sound", label, model=label)
    try:
        lora_id = publish(kit, run, file)["lora"]
    except (OSError, ValueError) as e:
        return _ended(d, file, "failed", "the save could not go into loras/: {0}", e)
    try:
        meta = json.loads((Path(d) / "run.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        meta = {}
    tag = "e" + (f"{ck['epoch']:g}" if ck.get("epoch") is not None else str(ck.get("step")))
    try:
        got = _http(LAB + "/api/v1/songs", request(kit, run, meta, lora_id, tag))
    except urllib.error.HTTPError as e:
        try:
            why = json.loads(e.read().decode() or "{}").get("error") or f"HTTP {e.code}"
        except ValueError:
            why = f"HTTP {e.code}"
        return _ended(d, file, "failed", "the Studio refused the preview: {0}", why)
    except (OSError, ValueError) as e:
        return _ended(d, file, "failed", "the Studio did not answer: {0}", e)
    job = got.get("job")
    _put(d, file, status="queued", job=job, model=label, lora=lora_id)
    return watch(d, file, job)


def watch(d, file, job):
    """A preview's job watched to its take (queued, singing, done), or to its end in words."""
    t0 = time.time()
    while time.time() - t0 < GIVE_UP_S:
        time.sleep(POLL_S)
        try:
            st = _http(LAB + f"/api/v1/jobs/{urllib.parse.quote(str(job))}", timeout=30)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return _ended(d, file, "failed", "the Studio no longer knows this job (it was restarted before the preview was sung)")
            continue
        except (OSError, ValueError):
            continue                                   # the Studio busy or restarting: asked again
        s = st.get("status")
        if s == "running":
            _put(d, file, status="singing")
        elif s == "done":
            takes = st.get("takes") or []
            return _put(d, file, status="done", take=takes[0]) if takes else _ended(d, file, "failed", "the job ended with no take")
        elif s == "cancelled":
            return _ended(d, file, "failed", "the preview was cancelled in the Studio's queue")
        elif s == "failed":
            return _ended(d, file, "failed", "the Studio could not sing it: {0}", st.get("error") or s)
    return _ended(d, file, "failed", "not sung in {0} hours: the Studio's queue was full", GIVE_UP_S // 3600)


def _todo(d, cks):
    """(the saves to sing, in step order: none recorded yet or left «waiting»; the jobs to watch on: left «queued»/«singing»)"""
    seen = read(d)
    todo = sorted((c for c in cks if c.get("epoch") and (c["file"] not in seen or (seen[c["file"]] or {}).get("status") == "waiting")), key=lambda c: c["step"])
    again = [(f, r["job"]) for f, r in seen.items() if (r or {}).get("status") in ("queued", "singing") and r.get("job") is not None]
    return todo, again


def tick(kit, run, d, cks, publish, wait=False):
    """Each numbered save with no preview yet gets one, in step order, one at a time a run (a thread of its own; wait: in this one). A save left
    «waiting» or a job left «queued»/«singing» by a lab that restarted is taken up again: sung, or watched on. A tick while the run's previews
    are under way marks its new saves «waiting» and leaves its saves to that thread, which takes them when it is through (the verifier of
    04.12: the run's last tick, refused as busy, dropped the last save, the one that matters most)."""
    key = str(d)
    todo, again = _todo(d, cks)
    if not todo and not again:
        return 0
    with _GUARD:
        busy = bool(_BUSY.get(key))
        if busy:
            _PENDING[key] = (kit, run, cks, publish)
        else:
            _BUSY[key] = True
    seen = read(d)
    for c in todo:
        if (seen.get(c["file"]) or {}).get("status") != "waiting":
            _put(d, c["file"], status="waiting")
    if busy:
        return len([c for c in todo if (seen.get(c["file"]) or {}).get("status") != "waiting"])

    def go():
        nonlocal kit, run, cks, publish, todo, again
        freed = False
        try:
            while True:
                for f, job in again:
                    watch(d, f, job)
                for c in todo:
                    sing(kit, run, d, c, publish)
                with _GUARD:
                    nxt = _PENDING.pop(key, None)
                    if nxt is None:
                        _BUSY.pop(key, None)
                        freed = True
                        return
                kit, run, cks, publish = nxt
                todo, again = _todo(d, cks)
        finally:
            if not freed:                              # an error on the way: the run freed (its saves stay «waiting», a later tick or the lab's start takes them)
                with _GUARD:
                    _BUSY.pop(key, None)
                    _PENDING.pop(key, None)
    n = len(todo) + len(again)
    if wait:
        go()
    else:
        threading.Thread(target=go, daemon=True, name=f"preview-{run}").start()
    return n


def resume(kit, runs, checkpoints, publish, wait_s=600, wait=False):
    """At the lab's start: a run that has ended (no watcher will tick it again) with a preview left «waiting», «queued» or «singing», or a save
    with none, gets them taken up (a running run is ticked by its watcher). In a thread of its own (wait: in this one), once the lab answers
    (training.resume runs before the lab listens: a preview asked then would end «the Studio did not answer»)."""
    def go():
        t0 = time.time()
        while time.time() - t0 < wait_s:
            try:
                _http(LAB + "/health", timeout=10)
                break
            except urllib.error.HTTPError:             # it answered
                break
            except (OSError, ValueError):
                time.sleep(2)
        n = 0
        for d in sorted(Path(runs).iterdir()) if Path(runs).is_dir() else []:
            try:
                if not _file(d).is_file() or not (d / "run.json").is_file():
                    continue
                meta = json.loads((d / "run.json").read_text(encoding="utf-8"))
                if meta.get("status") == "running" or not (meta.get("options") or {}).get("preview_saves"):
                    continue
                n += tick(kit, d.name, d, checkpoints(kit, d.name, d), publish, wait=wait)
            except (OSError, ValueError, TypeError, AttributeError) as e:
                print(f"[train] {d.name}: the saves' previews: {e}", flush=True)
        return n
    if wait:
        return go()
    threading.Thread(target=go, daemon=True, name="preview-resume").start()
    return None
