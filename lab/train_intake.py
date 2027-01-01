"""HERESY 3564 (Viktor 28.12.2026: «гони эту тройку идей»; the note UMS-6.1.0 of that day, the idea alone): «Drop a folder of songs here», the door into
the Trainer. A folder of songs becomes a folder of datasets/raw/, from where the Trainer goes on as it always did (training.scan and training.prepare):
nothing of its own rules is said anew here, only how the songs come in.

    begin(kit, {name, files, bytes})     a place for them, hidden until it is whole: {id, name}
    put(kit, id, path, body)             one file of the page's folder: {"file", "state": "taken"|"left", "kind": "song"|"words"|"style"|"", "why", "seconds"}
    folder(kit, {path, name})            the same from a folder on the Studio's own computer, in a thread; state() says how far it is
    finish(kit, id)                      the place gets its name and stands in the Trainer's list: the whole report
    stop(kit, id)                        everything of it goes, nothing half-made stays
    state(id)                            {id, name, status, done, total, bytes, bytes_total, now, rows, songs, words, left}
    sweep(kit)                           at the lab's start: what a cut-off one left

Each file has the person's own name in the report; on the disk it gets a plain one of its own (_place): signs a disk does not take go, a name past 200 bytes is
cut with a mark of the whole one, letters of an ending are small, and a song and its words keep one name between them whatever happened to it.

What is taken: songs in the formats the Trainer reads (WAV, FLAC, MP3, OGG, M4A), each passed by the Studio's one gate for sound (upload_guard.py: its
bytes, never its name; decoded whole once), larger than an ordinary upload may be, for a master in 96 kHz; words beside a song under its name, .txt or
.lrc, whose times are taken off into a .txt. The Trainer reads words from the first [Section] on and takes what stands before it for hints: a text with no
section gets [Verse] before it here, in the copy, and a text the Trainer would read nothing from is said so, never counted. NAME.style.txt is a song's own
style line, and so is a .txt of one line of tags with commas. Left out, each with its reason: the same
song twice, a song marked never for training (no_train.py), any other file. The songs are copied: the folder named is never changed."""
import errno
import hashlib
import json
import os
import re
import shutil
import threading
import time
from pathlib import Path

import no_train
import training
import upload_guard

LOCK = threading.Lock()
JOBS = {}                                              # id -> the job; its private keys begin with «_»
HIDE = ".incoming-"                                    # a folder of datasets/raw/ on its way: training.datasets() lists no name with a dot before it
LIMIT_MB = 1000                                        # a file; the lab takes no body over 1 GB
TEXT_MAX = 1 << 20
FILES_MAX = 5000
SPARE = 2e9
STALE_S = 6 * 3600                                     # one nobody has asked about since: its page is gone
SOUND = training.AUDIO | {".aac", ".amr", ".3gp", ".aif", ".aiff", ".wma", ".opus", ".mp2", ".ape", ".wv"}   # looked into in a folder of this computer
TEXTS = {".txt", ".lrc"}
LRC_TIME = re.compile(r"[\[<]\d{1,3}:\d{2}(?:[.:]\d{1,3})?[\]>]")
LRC_TAG = re.compile(r"^\s*\[(?:ar|ti|al|au|by|offset|re|ve|length|la|id|#)\s*:.*\]\s*$", re.I)
BAD = re.compile(r'[\x00-\x1f\x7f<>:"|?*\\]')

# the page's words (its catalogs translate them)
W_KIND = "not a song and not a text: the Trainer takes songs and their words"
W_FORMAT = "the Trainer reads WAV, FLAC, MP3, OGG and M4A: save it as one of them"
W_TWICE = "the same song as {0}"
W_NEVER = "marked never for training"
W_TEXT = "its text cannot be read"
W_BIG_TEXT = "too long for a song's words"
W_LOOSE = "no song of this name beside it"
W_READ = "it could not be read from the disk"
W_NAME = "this disk does not take its name: rename it"
W_EMPTY = "no words in it"
W_ANOTHER = "another text of this name is here already"
W_FULL = "The disk ran full on the way: nothing of this folder is left in the Trainer. Make room and bring it in again."
W_DISK = "The disk would not take a song ({0}): nothing of this folder is left in the Trainer."


def _raw(kit):
    return training.paths(kit)["raw"]


def clean_name(s):
    """a folder's name for datasets/raw/, in any language: what a disk or an address would stumble on goes"""
    s = BAD.sub(" ", str(s or "")).replace("/", " ")
    s = re.sub(r"\s+", " ", s).strip(" .")
    return s.encode("utf-8")[:120].decode("utf-8", "ignore").strip(" .") or "songs"


def _free_name(raw, name):
    n, k = name, 2
    while (raw / n).exists() or (raw / n).is_symlink():
        n, k = f"{name} {k}", k + 1
    return n


ENDS = (".style.txt",)                                 # an ending of two parts
NAME_BYTES, DEEP = (200, 8) if os.name != "nt" else (80, 7)   # of the 255 a disk takes: room for « 2», «.style.txt» and the gate's own «.NAME.12345678.part»


def _mark(text):
    return "~" + hashlib.sha256(text.encode("utf-8", "surrogatepass")).hexdigest()[:6]


def _legible(name):
    """a name whose bytes are no UTF-8 (an old disk's), as a page and a report can carry it"""
    return str(name).encode("utf-8", "replace").decode("utf-8")


def _plain(name):
    """one part of a way as a disk takes it: its signs, its dots, its length in bytes; a name cut short carries a mark of the whole one"""
    p = re.sub(r"\s+", " ", BAD.sub(" ", _legible(name))).strip().lstrip(".").rstrip(" .")
    if len(p.encode("utf-8")) > NAME_BYTES:
        p = p.encode("utf-8")[:NAME_BYTES - 8].decode("utf-8", "ignore").rstrip(" .") + _mark(name)
    return p


def _split(path):
    """(the folders, the name without its ending, the ending in small letters) of a way as the person's computer writes it; nothing that climbs out"""
    parts = [p for p in str(path or "").replace("\\", "/").split("/") if p.strip(" .")]
    if not parts:
        return (), "", ""
    name, low = parts[-1], parts[-1].lower()
    end = next((x for x in ENDS if low.endswith(x)), "") or os.path.splitext(low)[1]
    return tuple(parts[:-1]), name[:len(name) - len(end)] if end else name, end


def _place(j, path):
    """(the folder and the name without ending for this file inside the job's, its ending). A song and its words come with one name and leave with one; two
    names that would become the same after the cleaning do not: the second carries a mark"""
    dirs, stem, end = _split(path)
    key = "/".join((*dirs, stem)).casefold()
    if key not in j["_names"]:
        d = [_plain(p) or _mark(p) for p in dirs]
        if len(d) > DEEP:                              # a way too deep keeps its two ends and a mark of the middle
            d = d[:3] + [_mark("/".join(dirs[3:-4]))] + d[-4:]
        rel = Path(*d, _plain(stem) or _mark(stem))
        if str(rel).casefold() in j["_used"]:
            rel = rel.with_name(rel.name + _mark(key))
        j["_used"].add(str(rel).casefold())
        j["_names"][key] = rel
    return j["_names"][key], end


def _job(jid):
    j = JOBS.get(str(jid or ""))
    if not j:
        raise FileNotFoundError("this import is no longer here: begin it again")
    return j


def _said(j):
    out = {k: v for k, v in j.items() if not k.startswith("_")}
    rows = out["rows"]
    out.update(songs=sum(1 for r in rows if r["state"] == "taken" and r["kind"] == "song"), words=sum(1 for r in rows if r["state"] == "taken" and r["kind"] == "words"),
               left=sum(1 for r in rows if r["state"] == "left"))
    return out


def state(jid):
    j = _job(jid)
    j["_seen"] = time.time()
    out = _said(j)
    if j["status"] == "open":
        out["rows"] = []                               # the counts while it goes, the whole list at its end
    return out


def _new(kit, name, files, size):
    raw = _raw(kit)
    raw.mkdir(parents=True, exist_ok=True)
    for old in [j for j in list(JOBS.values()) if time.time() - j["_seen"] > STALE_S and j["status"] == "open"]:
        stop(kit, old["id"])
    if files > FILES_MAX:
        raise ValueError(f"{files} files are too many at once: up to {FILES_MAX}, so take a folder nearer to the songs")
    with LOCK:                                         # two at once do not count the same free space: what the others have still to bring is theirs
        owed = sum(max(0, x["bytes_total"] - x["bytes"]) for x in JOBS.values() if x["status"] == "open")
        free = max(0, shutil.disk_usage(raw).free - owed)
        if size + SPARE > free:
            raise ValueError(f"not enough room on the disk: {size / 1e9:.1f} GB to copy and 2 GB to spare, {free / 1e9:.1f} GB are free")
        for k in [k for k, x in JOBS.items() if x["status"] != "open" and time.time() - x["_seen"] > 3600]:
            JOBS.pop(k)
        jid = os.urandom(6).hex()
        d = raw / (HIDE + jid)
        d.mkdir()
        j = {"id": jid, "name": clean_name(name), "status": "open", "done": 0, "total": files, "bytes": 0, "bytes_total": size, "now": "", "rows": [], "error": "",
             "_dir": d, "_seen": time.time(), "_sums": {}, "_twice": [], "_names": {}, "_used": set(), "_at": {}, "_never": set(), "_stop": threading.Event(), "_lock": threading.Lock()}
        JOBS[jid] = j
    return j


def begin(kit, data, scope=""):
    if scope:
        raise ValueError("a test page brings no songs in")
    return _said(_new(kit, data.get("name"), int(data.get("files") or 0), int(data.get("bytes") or 0)))


def _text(body):
    if body[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return body.decode("utf-16")
    try:
        return body.decode("utf-8-sig")
    except UnicodeDecodeError:
        return body.decode("cp1251")                   # an old Windows text, the kind that turns up beside a folder of songs


def lrc_words(text):
    """an .lrc's words without its times and its head"""
    lines = [LRC_TIME.sub("", ln).strip() for ln in text.splitlines() if not LRC_TAG.match(ln)]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip() + "\n"


def words_for(text, lrc=False):
    """a song's words as the Trainer's own reader (training.clean_lyrics) will find them: with [Verse] before a text that has no section, or an .lrc that
    begins with none, for whatever stands before the first section is taken for hints. "" when it would read nothing"""
    text = lrc_words(text) if lrc else text
    first = next((ln.strip() for ln in text.splitlines() if ln.strip()), "")
    if first and not (first.startswith("[") if lrc else training.clean_lyrics(text)[0]):
        text = "[Verse]\n" + text.lstrip()
        if not any(ln.strip() and not ln.startswith("[") for ln in training.clean_lyrics(text)[0].splitlines()):
            return ""                                  # cues alone: the line put before them is no word
    return text if training.clean_lyrics(text)[0] else ""


def _tags(text):
    """a .txt of one line of tags, as captions beside songs are written: a style, not words"""
    lines = [ln for ln in text.splitlines() if ln.strip()]
    return len(lines) == 1 and "," in lines[0] and not lines[0].lstrip().startswith("[")


def _write(p, text):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def _take(j, path, body):
    """one file into the job's folder: its row. An OSError out of here is the disk's: put() ends the whole import for it"""
    rel, end = _place(j, path)
    row = {"file": _legible(path).replace("\\", "/"), "state": "left", "kind": "", "why": "", "seconds": None}
    at = j["_dir"] / rel
    if end in (".txt", ".lrc", ".style.txt"):
        row["kind"] = "style" if end == ".style.txt" else "words"
        if len(body) > TEXT_MAX:
            row["why"] = W_BIG_TEXT
            return row
        try:
            text = _text(body)
        except UnicodeDecodeError:
            text = "\0"
        if "\0" in text:
            row["why"] = W_TEXT
            return row
        if end == ".txt" and _tags(text):
            row["kind"], end = "style", ".style.txt"
        words = words_for(text, end == ".lrc") if row["kind"] == "words" else text
        if not words.strip():
            row["why"] = W_EMPTY
            return row
        out = at.with_name(at.name + end)
        if out.exists():
            row["why"] = W_ANOTHER
            return row
        _write(out, text if end == ".lrc" else words)       # an .lrc keeps its times beside the .txt made of it (_pair)
        j["_at"][id(row)] = out
        row["state"] = "taken"
        return row
    if at.name.lower() == "meta" and end == ".json" or at.name.lower() == "request" and end == ".json":   # a take's folder says it for its sound (no_train.of_take)
        try:
            said = json.loads(body.decode("utf-8")) if len(body) <= TEXT_MAX else {}
        except ValueError:
            said = {}
        if isinstance(said, dict) and said.get("no_train"):
            j["_never"].add(at.parent)
    if end not in SOUND:
        row["why"] = W_KIND
        return row
    row["kind"] = "song"
    digest = hashlib.sha256(body).hexdigest()
    if digest in j["_sums"]:
        first = j["_sums"][digest]
        row["why"] = W_TWICE.format(first["file"])
        j["_twice"].append((row, at, first))
        return row
    try:
        head = upload_guard.inspect(body, LIMIT_MB)
        if head.ext not in training.AUDIO:
            row["why"] = W_FORMAT
            return row
        stem, k = at.name, 2
        while (at.parent / (stem + head.ext)).exists():
            stem, k = f"{at.name} {k}", k + 1
        at.parent.mkdir(parents=True, exist_ok=True)
        out, info = upload_guard.keep(body, at.parent, stem, head, LIMIT_MB)
    except upload_guard.Refused as e:
        row["why"] = str(e)
        return row
    if no_train.of_file(out):
        out.unlink(missing_ok=True)
        row["why"] = W_NEVER
        return row
    j["_sums"][digest] = row
    j["_at"][id(row)] = out
    row.update(state="taken", seconds=info["seconds"])
    return row


def _ruin(j, e):
    """the disk would not take it: the whole import goes, and says why; half a set never passes for a whole one"""
    full = e.errno in (errno.ENOSPC, getattr(errno, "EDQUOT", -1))
    j["error"] = W_FULL if full else W_DISK.format(e.strerror or type(e).__name__)
    _drop(j, "failed")
    raise ValueError(j["error"]) from None


def put(kit, jid, path, body, left=""):
    """a file's bytes, or why it is left out (left), said beforehand by who read it"""
    j = _job(jid)
    with j["_lock"]:
        if j["status"] != "open":
            raise ValueError(j["error"] or ("this import was stopped" if j["status"] == "stopped" else "this import is over"))
        j["_seen"] = time.time()
        if left:
            row = {"file": _legible(path).replace("\\", "/"), "state": "left", "kind": "", "why": left, "seconds": None}
        else:
            try:
                row = _take(j, path, body)
            except OSError as e:
                if e.errno not in (errno.ENAMETOOLONG, errno.EINVAL, getattr(errno, "EILSEQ", -1)):
                    _ruin(j, e)
                row = {"file": _legible(path), "state": "left", "kind": "", "why": W_NAME, "seconds": None}   # this one name's trouble alone
        j["rows"].append(row)
        j["done"] += 1
        j["bytes"] += len(body)
    return row


def _pair(j):
    """the words set beside their songs: an .lrc's into a .txt where the song has none; a text of no song said so, by the rule training.scan reads them with"""
    d, at = j["_dir"], j["_at"]
    for r in j["rows"]:                                # a take's folder said «never for training», before its sound came or after
        f = at.get(id(r))
        if f is not None and r["kind"] == "song" and f.parent in j["_never"]:
            f.unlink(missing_ok=True)
            at.pop(id(r))
            r.update(state="left", why=W_NEVER, seconds=None)
    # the same song twice, and the words lie beside the other one: that one's name is the one kept
    beside = lambda p: any(p.with_name(p.name + x).is_file() for x in (".txt", ".lrc"))  # noqa: E731
    for row, other, first in j["_twice"]:
        src = at.get(id(first))
        if src is None:                                # the first one was left out since: so is this
            row["why"] = first["why"]
        elif beside(other) and not beside(src.with_suffix("")):
            dst = other.with_name(other.name + src.suffix)
            if not dst.exists():
                src.rename(dst)
                at[id(first)] = dst
                first["file"], row["file"] = row["file"], first["file"]
                row["why"] = W_TWICE.format(first["file"])
    for f in sorted(d.rglob("*.lrc")):
        own = f.with_suffix(".txt")
        if not own.is_file():
            _write(own, words_for(f.read_text(encoding="utf-8"), True))
    texts = [t for t in d.rglob("*.txt") if not t.name.endswith(".style.txt")]
    songs = [f for f in d.rglob("*") if f.suffix.lower() in training.AUDIO and f.is_file()]
    used = {training._lyrics_for(f, texts) for f in songs}
    styles = {f.with_suffix(".style.txt") for f in songs}
    for r in j["rows"]:
        f = at.get(id(r))
        if r["kind"] in ("words", "style") and f is not None:
            if (f not in styles) if f.name.endswith(".style.txt") else (f.with_suffix(".txt") not in used):
                r.update(state="left", why=W_LOOSE)
                f.unlink(missing_ok=True)
                if f.suffix == ".lrc":
                    f.with_suffix(".txt").unlink(missing_ok=True)
    for sub in sorted((x for x in d.rglob("*") if x.is_dir()), key=lambda x: -len(x.parts)):
        if not any(sub.iterdir()):
            sub.rmdir()


def finish(kit, jid):
    j = _job(jid)
    with j["_lock"]:
        if j["status"] == "done":
            return _said(j)
        if j["status"] != "open":
            raise ValueError(j["error"] or "this import was stopped")
        song = lambda: any(r["state"] == "taken" and r["kind"] == "song" for r in j["rows"])  # noqa: E731
        raw = _raw(kit)
        try:
            if song():
                _pair(j)
            if not song():
                _drop(j, "empty")                      # no song in it: nothing is made, and the report says why
                return _said(j)
            with LOCK:
                j["name"] = _free_name(raw, j["name"])
                j["_dir"].rename(raw / j["name"])
        except OSError as e:
            _ruin(j, e)
        j["status"], j["now"] = "done", ""
    return _said(j)


def _drop(j, status):
    j["status"], j["now"] = status, ""
    shutil.rmtree(j["_dir"], ignore_errors=True)


def stop(kit, jid):
    j = _job(jid)
    j["_stop"].set()
    with j["_lock"]:                                   # a file in hand ends first, then all of it goes
        if j["status"] == "open":
            _drop(j, "stopped")
    return _said(j)


def folder(kit, data, scope=""):
    """a folder on the Studio's own computer, by its path"""
    if scope:
        raise ValueError("a test page brings no songs in")
    s = os.path.expanduser(str(data.get("path") or "").strip().strip('"'))
    if not s:
        raise ValueError("Write the folder's full path first")
    src = Path(s)
    if not src.is_absolute() or not src.is_dir():
        raise ValueError(f"There is no folder {s} on the computer where the Studio runs")
    src, raw = src.resolve(), _raw(kit)
    if src == raw.resolve() or raw.resolve() in src.parents or src in raw.resolve().parents:   # nor a folder the Trainer's own lies in: it would copy itself
        raise ValueError("This folder is the Trainer's already: choose it in the list under Material")
    found, size, more = [], 0, 0
    for top, dirs, files in os.walk(src):
        dirs[:] = sorted(x for x in dirs if not x.startswith("."))
        for n in sorted(files):
            if n.startswith("."):
                continue
            p = Path(top) / n
            try:
                b = p.stat().st_size
            except OSError:
                b = 0
            found.append((p, b))
            size += b if p.suffix.lower() in SOUND | TEXTS else 0
        if len(found) > FILES_MAX:
            more = len(found)
            break
    if more:
        raise ValueError(f"more than {FILES_MAX} files are in it: name a folder nearer to the songs")
    if not any(p.suffix.lower() in SOUND for p, _ in found):
        raise ValueError(f"No songs in {s}: WAV, FLAC, MP3, OGG and M4A are looked for, in its subfolders too")
    j = _new(kit, data.get("name") or src.name, len(found), size)

    def run():
        try:
            for p, b in found:
                if j["_stop"].is_set():
                    return
                rel, sound, body, left = str(p.relative_to(src)), p.suffix.lower() in SOUND, b"", ""
                j.update(now=_legible(rel), _seen=time.time())
                if (sound or p.suffix.lower() in TEXTS) and b > LIMIT_MB * 2 ** 20:
                    left = upload_guard.W_BIG.format(f"{b / 2 ** 20:.1f}", LIMIT_MB)
                elif sound and no_train.of_file(p):        # where it lies: a take's folder says it for its files
                    left = W_NEVER
                elif sound or p.suffix.lower() in TEXTS:
                    try:                                   # what cannot be read is one row; what cannot be written ends the import (put)
                        body = p.read_bytes()
                    except OSError:
                        left = W_READ
                put(kit, j["id"], rel, body, left)
            finish(kit, j["id"])
        except ValueError as e:
            if not j["_stop"].is_set() and j["status"] == "open":   # else stopped between two files, or ended by the disk: all of it is gone already
                j["error"] = str(e)
                _drop(j, "failed")
        except Exception as e:  # noqa: BLE001 - said on the page; nothing half-made stays
            j["error"] = f"{type(e).__name__}: {e}"
            _drop(j, "failed")
    threading.Thread(target=run, daemon=True, name="train-intake").start()
    return _said(j)


def sweep(kit):
    """what an import cut off with its lab left behind"""
    raw, n = _raw(kit), 0
    for d in raw.glob(HIDE + "*") if raw.is_dir() else []:
        if d.is_dir() and not d.is_symlink() and re.fullmatch(re.escape(HIDE) + r"[0-9a-f]{12}", d.name):
            shutil.rmtree(d, ignore_errors=True)
            n += 1
    return n
