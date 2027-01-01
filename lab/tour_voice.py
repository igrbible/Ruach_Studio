"""HERESY 3589 (Viktor 30.12.2026: «Если получится больше языков в Экскурсоводе на срез 2.2.4 - супер»): the Guided Tour's voices beyond English and Russian.
Those two ship with the Studio (docs/tour/en, ru); a voice is some 30 MB, so every other one is a pack of its own, fetched when the user says yes to it in the tour.

    docs/tour/voices.json   what the packs hold, shipped with the words their times are of: {"repo", "folder", "packs": {"es": {"minutes": 90, "files": [{"name": "welcome.opus", "size", "sha256"}, …]}}}
    models/narrator/tour/<lang>/<room>.opus   where they live: with the Narrator's own files, never in a cache

    GET  /tour/voice?lang=es          {"lang", "pack": bool, "rooms": [those here and whole], "bytes": the pack, "missing": bytes still to come, "job": the fetch under way or how the last one ended}
    GET  /tour/voice/es/welcome.opus  the recording, by ranges (only one named in voices.json, only while it is the one named there)
    POST /tour/voice/fetch {"lang", "first"?}   the files not here, one after another (first: the room in hand, so that it speaks soonest), from Hugging Face at the pin of heresy/hf-revisions.txt (goldhub/Ruach_Studio_Models_v2#tour-voice), «main» without one
    POST /tour/voice/stop             the fetch under way ended; what has come is kept

A file comes into NAME.part beside its place and is moved there only when its SHA-256 is the one voices.json says: whole, or not at all. A fetch cut short goes on from the bytes it has (Range); a file that came
damaged is thrown away and asked for once more. No network, a server's refusal, a full disk: each said in words. A room recorded anew in a later version has another sum: that room alone is fetched again, and
until then it is told in text. Standard library only. A test page (?scope=…) fetches nothing."""
import hashlib
import http.client
import json
import os
import re
import shutil
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import hf_access
import paths

PIN = "goldhub/Ruach_Studio_Models_v2#tour-voice"
SPARE = 200 * 1024 * 1024                 # left on the disk beside the pack
LOCK = threading.Lock()
JOB = {}                                  # {"lang", "state": running | done | failed | stopped, "why", "got", "bytes"}
STOP = threading.Event()
SUMS = {}                                 # (path, size, mtime_ns) -> sha256: a file is read once
WHY = {                                   # what the page says; the words are its own (heresy-tour.js), {0} the number
    "offline": "No network just now, or it broke off: the voice is not all here. What has come is kept.",
    "refused": "The voice could not be downloaded: Hugging Face answered {0}.",
    "damaged": "The voice arrived damaged and was not kept. Try once more.",
    "disk": "There is not enough room on the disk for the voice.",
}


class Failed(Exception):
    def __init__(self, why, n=""):
        super().__init__(why)
        self.why, self.n = why, n


def manifest(kit):
    try:
        d = json.loads((Path(kit) / "docs" / "tour" / "voices.json").read_text(encoding="utf-8"))
        return d if isinstance(d.get("packs"), dict) else {"packs": {}}
    except (OSError, ValueError, AttributeError):
        return {"packs": {}}


def home(kit, lang):
    return paths.at(paths.NARRATOR, kit) / "tour" / lang


def pack(kit, lang):
    if not re.fullmatch(r"[a-z]{2}", str(lang or "")):
        raise ValueError("no voice to download in this language")
    p = manifest(kit)["packs"].get(lang)
    if not p:
        return None
    return [f for f in p.get("files", []) if re.fullmatch(r"[\w-]+\.opus", str(f.get("name", ""))) and re.fullmatch(r"[0-9a-f]{64}", str(f.get("sha256", "")))]


def sha(p):
    st = p.stat()
    k = (str(p), st.st_size, st.st_mtime_ns)
    if k not in SUMS:
        h = hashlib.sha256()
        with open(p, "rb") as f:
            for b in iter(lambda: f.read(1 << 20), b""):
                h.update(b)
        SUMS[k] = h.hexdigest()
    return SUMS[k]


def whole(p, f):
    try:
        return p.stat().st_size == f["size"] and sha(p) == f["sha256"]
    except OSError:
        return False


def state(kit, lang):
    files = pack(kit, lang)
    with LOCK:
        job = dict(JOB) if JOB.get("lang") == lang else None
    if job:
        job["say"] = WHY.get(job.get("why") or "", "")
    if files is None:
        return {"lang": lang, "pack": False, "rooms": [], "bytes": 0, "missing": 0, "job": None}
    d = home(kit, lang)
    here = [f for f in files if whole(d / f["name"], f)]
    miss = sum(max(0, f["size"] - _part(d / f["name"], f)) for f in files if f not in here)
    return {"lang": lang, "pack": True, "rooms": [f["name"][:-5] for f in here], "bytes": sum(f["size"] for f in files), "missing": miss, "job": job}


def _part(p, f):
    try:
        n = Path(str(p) + ".part").stat().st_size
    except OSError:
        return 0
    return n if n <= f["size"] else 0


def file(kit, lang, name):
    """the recording asked for, when it is the one voices.json names; else FileNotFoundError"""
    for f in pack(kit, lang) or []:
        if f["name"] == name:
            p = home(kit, lang) / name
            if whole(p, f):
                return p
    raise FileNotFoundError("no voice to download in this language")


def _pin(kit):
    import weights
    return weights._pin(Path(kit), PIN)


def _bring(url, p, f):
    """one file into its place, going on from its .part; twice when it came damaged"""
    part = Path(str(p) + ".part")
    for again in (False, True):
        have = part.stat().st_size if part.is_file() else 0
        if have > f["size"]:
            part.unlink()
            have = 0
        if have < f["size"]:
            req = urllib.request.Request(url, headers=dict({"User-Agent": hf_access.UA}, **({"Range": f"bytes={have}-"} if have else {})))
            try:
                with urllib.request.urlopen(req, timeout=30) as r:
                    if have and r.status != 206:         # a server that knows no ranges sends the whole of it
                        have = 0
                    with open(part, "ab" if have else "wb") as o:
                        base = JOB["base"]
                        for b in iter(lambda: r.read1(1 << 16), b""):
                            if STOP.is_set():
                                raise Failed("stopped")
                            o.write(b)
                            have += len(b)
                            JOB["got"] = base + min(have, f["size"])
                            if have > f["size"]:
                                break
            except urllib.error.HTTPError as e:
                if e.code == 416:                        # what is here is not a piece of what is there
                    part.unlink(missing_ok=True)
                    continue
                raise Failed("refused", e.code)
            except (urllib.error.URLError, TimeoutError, ConnectionError, http.client.HTTPException) as e:
                raise Failed("offline") from e
            except OSError as e:
                raise Failed("disk" if e.errno == 28 else "offline") from e
        if have < f["size"]:
            raise Failed("offline")                      # the line broke off without an error: the rest another time
        if whole(part, f):
            os.replace(part, p)
            return
        part.unlink(missing_ok=True)
    raise Failed("damaged")


def _run(kit, lang, files):
    d, ended = home(kit, lang), ("done", "", "")
    try:
        m = manifest(kit)
        base = f"{hf_access.HF}/{m['repo']}/resolve/{_pin(kit)}/{m['folder'].strip('/')}/{lang}/"
        d.mkdir(parents=True, exist_ok=True)
        for f in files:
            if whole(d / f["name"], f):
                continue
            if STOP.is_set():
                raise Failed("stopped")
            _bring(base + urllib.parse.quote(f["name"]), d / f["name"], f)
            JOB["base"] = JOB["got"] = JOB["base"] + f["size"]
        for p in d.glob("*.part"):                       # a piece of a room recorded anew since
            p.unlink(missing_ok=True)
    except Failed as e:
        ended = ("stopped", "", "") if e.why == "stopped" else ("failed", e.why, e.n)
    except OSError as e:
        ended = ("failed", "disk" if e.errno == 28 else "offline", "")
    except Exception as e:                               # the thread's last word is the page's: never «running» for ever
        ended = ("failed", "refused", type(e).__name__)
    with LOCK:
        JOB.update(state=ended[0], why=ended[1], n=ended[2], ended=time.time())


def fetch(kit, body, scope=""):
    if scope:
        raise ValueError("a test page fetches nothing: open the Studio without ?scope= to fetch")
    lang = str((body or {}).get("lang") or "")
    files = pack(kit, lang)
    if not files:
        raise ValueError("no voice to download in this language")
    files = sorted(files, key=lambda f: f["name"] != str(body.get("first") or "") + ".opus")
    with LOCK:
        if JOB.get("state") == "running":
            busy = JOB["lang"]
        else:
            busy = ""
            STOP.clear()
            d = home(kit, lang)
            here = sum(f["size"] for f in files if whole(d / f["name"], f))
            JOB.clear()
            JOB.update(lang=lang, state="running", why="", n="", base=here, got=here, bytes=sum(f["size"] for f in files), began=time.time())
    if busy:
        if busy != lang:
            raise ValueError("another voice is being downloaded: this one when it is done")
        return state(kit, lang)
    d.parent.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(d.parent).free < JOB["bytes"] - here + SPARE:
        with LOCK:
            JOB.update(state="failed", why="disk")
        return state(kit, lang)
    threading.Thread(target=_run, args=(kit, lang, files), daemon=True, name="tour-voice").start()
    return state(kit, lang)


def stop(scope=""):
    if scope:
        raise ValueError("a test page fetches nothing: open the Studio without ?scope= to fetch")
    STOP.set()
    return {"ok": True}


def running():
    return JOB.get("state") == "running"
