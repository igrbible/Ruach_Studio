"""HERESY 3485 (Viktor 23.12.2026: «внедри ВЕРНУТЬ ПАПКУ»; discussions 52 and 53: a Studio installed anew, the songs left in the old one's folder, copied
back by hand, and the workspaces, the ratings and the notes not with them): bring songs back from a folder.

The folder is an old Studio's, or its outputs folder alone (its user/ beside it is read when it is there), on the machine the Studio runs on, written as
places.py reads one. First the lab looks and says what is there; then, on a yes, it copies. The source is only ever read.

  look   every folder in outputs/ that holds a meta.json is a song. One of the same name here with the same sound is here already; one of the same name
         with another sound comes under a new name (NAME-2…), and what points at it (its children, the marks, the playlist) follows; one lying in the Trash
         here stays there. A meta.json that no longer reads (a crash) is taken from the old Studio's own daily snapshot when that holds it.
  copy   each song into outputs/.bringing-back/, then one rename: a stop, a crash or a full disk leaves no half song. A run again brings only the rest.
  marks  the old user/collection.json merged in one write: the workspaces with their emoji and notes, ratings, 🔥 💎, reactions, notes, the pins, the
         playlist and the albums. What is here wins: a song with a rating of its own keeps it, a frozen workspace is left as it stands.
  also   on ticks of their own, whole files or folders that are not here yet: the Writer's texts, the Artist's pictures, the Narrator's voices and
         readings, the adapters, the instrument banks. Nothing here is written over. The settings, the saved styles, the Videographer's plans (they hold
         full paths), the plugins (programs), the models and the training sets are not brought.
Links inside a song are not followed; the old outputs folder itself may be a link only where that Studio's own record (places.py) says so.

    setup(kit, outputs, config_dir, say) · find() · look(data, scope) · start(data, scope) · stop(scope) · status() · busy() · sweep()
Standard library and the lab's own modules only."""
import contextlib
import copy
import gzip
import hashlib
import json
import ntpath
import os
import re
import shutil
import tempfile
import threading
import time
import unicodedata
import uuid
from pathlib import Path

import collection
import lineage
import name_rule
import places
import winx

SEP = collection.SEP
HOLD = ".bringing-back"                 # where a song stands until it is whole: no song by itself (no meta.json in it), beside the songs, so one rename places it
MARGIN = places.MARGIN                  # a copy wants this much more free room than it takes
BIG = 64 * 1024 * 1024                  # a JSON larger than this is not read
CHUNK = 4 * 1024 * 1024
SAMPLES, PIECE = 16, 64 * 1024          # two sounds of one size are the same when these many pieces of them are
NAME_BYTES = 200                        # the longest folder name the engine plays (library_name_ok)
PLAIN = re.compile(r"[A-Za-z0-9_][A-Za-z0-9._-]{0,199}")
AGE = 3600                              # a look older than this is taken again
TAKE_KEYS = {"parent", "copied_from", "from", "take", "child"}   # where a song's own files name another song
WRITER_RE = re.compile(r"^[0-9a-f]{12}\.json$")
RUN_RE = re.compile(r"^\d{8}-\d{6}-[0-9a-f]{4}$")               # the Artist's runs and the Narrator's
VOICE_RE = re.compile(r"^[A-Za-z0-9_-]{1,80}$")
ALSO = ("writer", "pictures", "narrator", "adapters", "banks")
H = {}
JOB = {}                                # the one run at a time: phase looking · looked · copying · writing · done · stopped · failed
PLAN = {}                               # what the last look found, kept for its yes
LOCK = threading.Lock()
STOP = threading.Event()
OURS = ("That is this Studio's own folder, or it lies inside it, or holds it. Name the folder of the old Studio, a copy that stands apart from this one")


class Stopped(Exception):
    pass


class NoRoom(Exception):
    pass


def setup(kit, outputs, config_dir, say=print):
    H.update(kit=Path(kit), outputs=Path(outputs), config_dir=config_dir, say=say)


# ------------------------------------------------------------------ paths
def _long(p):
    """On Windows the path in its long form (\\\\?\\…), so a song deep in a folder is read and written past 260 letters; elsewhere as it is."""
    s = str(p)
    if not winx.NT or s.startswith("\\\\?\\"):
        return s
    s = ntpath.abspath(s)
    return "\\\\?\\UNC\\" + s[2:] if s.startswith("\\\\") else "\\\\?\\" + s


def _link(p):
    return os.path.islink(p) or getattr(os.path, "isjunction", lambda _p: False)(p)   # a junction is Windows's link of a folder


def _real(p):
    return os.path.normcase(os.path.realpath(p))


def _inside(a, b):
    """a is b, or lies in it (both real paths)"""
    return a == b or a.startswith(b.rstrip("\\/") + os.sep)


def _ours(p):
    """the folder is this Studio's, inside it or around it (its outputs and trash may live elsewhere: those too)"""
    a = _real(p)
    for own in (H["kit"], H["outputs"], H["kit"] / "trash"):
        if not own.exists():
            continue
        b = _real(own)
        if _inside(a, b) or _inside(b, a) or os.path.samefile(a, b):
            return True
    return False


def _json(p):
    """a JSON object from a plain file, None when it is not one"""
    try:
        if _link(p) or os.path.getsize(_long(p)) > BIG:
            return None
        with open(_long(p), encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else None
    except (OSError, ValueError):
        return None


def _songs_in(d, first=False):
    """the folders of d that hold a meta.json, by name; links and hidden ones are passed by"""
    out = []
    with os.scandir(_long(d)) as it:
        for e in it:
            if e.name.startswith(".") or _link(e.path) or not e.is_dir():
                continue
            if os.path.isfile(os.path.join(e.path, "meta.json")):
                out.append(e.name)
                if first:
                    break
    return sorted(out)


def _part(root, name):
    """a folder of the old Studio's own (outputs, writer, artist): the folder itself, or where its record in user/settings.json says places.py moved it.
    → (path, "") or (None, why)"""
    p = os.path.join(root, name)
    if not _link(p):
        return (p, "") if os.path.isdir(p) else (None, "")
    to = os.path.realpath(p)
    at = (((_json(os.path.join(root, "user", "settings.json")) or {}).get("paths") or {}).get(name) or {})
    at = at.get("at") if isinstance(at, dict) else ""
    if at and os.path.isdir(to) and _real(at) == _real(to):
        return to, ""
    return None, f"{name} in that folder is a link to {to}: name that folder itself"


def source(raw):
    """What was named: {"named", "root": the old Studio's folder or "", "songs": its songs' folder or ""}; ValueError says what is wrong in plain words."""
    s = places.norm(raw)
    if not s:
        raise ValueError("Write the folder's full path first")
    if not os.path.isdir(s):
        raise ValueError(f"There is no folder {s} on the computer where the Studio runs")
    if _ours(s):
        raise ValueError(OURS)
    s = os.path.realpath(s)
    songs, why = _part(s, "outputs")
    if why:
        raise ValueError(why)
    if songs:
        root = s
    elif os.path.isfile(os.path.join(s, "meta.json")):
        raise ValueError("That is one song's own folder: name the folder it lies in")
    elif _songs_in(s, first=True):
        songs, up = s, os.path.dirname(s)
        root = up if os.path.isdir(os.path.join(up, "user")) and not _link(os.path.join(up, "user")) and not _ours(os.path.join(up, "user")) else ""
    elif os.path.isfile(os.path.join(s, "user", "collection.json")):
        root, songs = s, ""
    else:
        raise ValueError(f"No songs in {s}: name the old Studio's folder, or its outputs folder, where each song is a folder of its own")
    if songs and _ours(songs):
        raise ValueError(OURS)
    return {"named": s, "root": root, "songs": songs or ""}


def find(limit=5.0):
    """The old Studios standing in the usual places of this machine, for the page to offer: beside this one, in the user's own folders, on the other disks.
    One level deep, a few seconds at most (a network disk that does not answer is not waited for)."""
    out, home = [], Path.home()
    tops = [H["kit"].parent, home, home / ".local" / "share", home / "Downloads", home / "Documents", home / "Desktop"]
    if winx.NT:
        tops += [Path(f"{c}:\\") for c in "CDEFGHIJKLMNOPQRSTUVWXYZ"]
    else:
        tops += [Path("/media") / home.name, Path("/run/media") / home.name, Path("/mnt"), Path("/Volumes")]

    def run():
        seen = set()
        for top in tops:
            try:
                kids = sorted(e.path for e in os.scandir(top) if e.is_dir(follow_symlinks=False))[:400] if top.is_dir() else []
            except OSError:
                continue
            for d in [str(top)] + kids:
                try:
                    r = _real(d)
                    if r in seen or not os.path.isdir(os.path.join(d, "outputs")) or _ours(d):
                        continue
                    seen.add(r)
                    d.encode("utf-8")                    # HERESY 3497: a path of raw bytes cannot be sent to the page, nor typed there
                    n = len(_songs_in(source(d)["songs"]))
                    if n:
                        out.append({"path": d, "songs": n})
                except (OSError, ValueError):
                    continue
    t = threading.Thread(target=run, daemon=True)
    t.start()
    t.join(limit)
    return {"found": sorted(out[:], key=lambda x: -x["songs"])[:12]}


# ------------------------------------------------------------------ files
def _tree(top):
    """(folders, [(path from top, bytes)], links) of a folder; no link followed"""
    dirs, files, links, stack = [], [], 0, [""]
    while stack:
        rel = stack.pop()
        with os.scandir(_long(os.path.join(top, rel) if rel else top)) as it:
            for e in it:
                r = os.path.join(rel, e.name) if rel else e.name
                if _link(e.path):
                    links += 1
                elif e.is_dir(follow_symlinks=False):
                    dirs.append(r)
                    stack.append(r)
                elif e.is_file(follow_symlinks=False):
                    files.append((r, e.stat(follow_symlinks=False).st_size))
    return dirs, files, links


def _open(p):
    """a file open for a read; on Windows one held a moment by another program is asked for again"""
    for k in range(10 if winx.NT else 1):
        try:
            return open(_long(p), "rb")
        except PermissionError:
            if not winx.NT or k == 9:
                raise
            time.sleep(0.2)


def _copy_file(src, dst, size, tick):
    n = 0
    with _open(src) as a, open(_long(dst), "wb") as b:
        while True:
            if STOP.is_set():
                raise Stopped()
            part = a.read(CHUNK)
            if not part:
                break
            b.write(part)
            n += len(part)
            tick(len(part))
        st = os.fstat(a.fileno())
    if n != size:
        raise OSError(f"{os.path.basename(src)} changed while it was copied")
    os.utime(_long(dst), ns=(st.st_atime_ns, st.st_mtime_ns))   # its times, never its rights: a song from a read-only disk is yours to change


def _copy_tree(src, dst, tick):
    dirs, files, _links = _tree(src)
    os.makedirs(_long(dst))
    for d in dirs:
        os.makedirs(_long(os.path.join(dst, d)), exist_ok=True)
    for rel, size in files:
        _copy_file(os.path.join(src, rel), os.path.join(dst, rel), size, tick)


def _drop(p):
    """our own unfinished copy, gone"""
    shutil.rmtree(_long(p), ignore_errors=True) if os.path.isdir(_long(p)) else Path(_long(p)).unlink(missing_ok=True)


def _write_json(p, d, indent=None):
    tmp = str(p) + ".part"
    with open(_long(tmp), "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=indent)
    winx.replace(_long(tmp), _long(p))


# ------------------------------------------------------------------ is it here already
def _audio(d):
    return {f: os.path.getsize(_long(os.path.join(d, f))) for f in os.listdir(_long(d))
            if f.startswith("audio.") and not _link(os.path.join(d, f)) and os.path.isfile(_long(os.path.join(d, f)))}


def _alike(a, b, size):
    """two files of one size: the whole of a small one, sixteen pieces spread over a large one"""
    with _open(a) as x, _open(b) as y:
        if size <= SAMPLES * PIECE:
            return x.read() == y.read()
        for k in range(SAMPLES):
            at = (size - PIECE) * k // (SAMPLES - 1)
            x.seek(at)
            y.seek(at)
            if x.read(PIECE) != y.read(PIECE):
                return False
    return True


def same(a, b):
    """The same song in both folders, by its sound (its title, its marks and its files made since may differ); with no sound in either, by its request."""
    try:
        x, y = _audio(a), _audio(b)
        if x or y:
            both = [f for f in x if y.get(f) == x[f]]
            return bool(both) and _alike(os.path.join(a, both[0]), os.path.join(b, both[0]), x[both[0]])
        r = [{k: v for k, v in (_json(os.path.join(d, "request.json")) or {}).items() if k not in TAKE_KEYS} for d in (a, b)]
        return bool(r[0]) and r[0] == r[1]
    except OSError:
        return False


def _fit(name):
    """the folder's name a song comes under: its own where the player takes it. HERESY 3498 (the Windows soak of 2.2.2, the same on Linux): the engine
    lists a folder of any name and plays only one of Latin letters, digits, «-», «_» and «.» (library_name_ok), so «Мой трек 1» came whole and stood
    silent in the Library. Such a song gets a plain name with a mark of its own one at the end, the same at every run; its title is not touched."""
    if PLAIN.fullmatch(name) and ".." not in name and not lineage.bad_take(name):
        return name
    n = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    n = re.sub(r"[^A-Za-z0-9_]+", "-", n).strip("-_")[:60].rstrip("-_") or "song"
    return n + "-" + hashlib.sha1(name.encode("utf-8", "surrogatepass")).hexdigest()[:8]


def _numbered(name, k):
    tail = f"-{k}"
    return name.encode("utf-8")[:NAME_BYTES - len(tail)].decode("utf-8", "ignore").rstrip(". ") + tail


# ------------------------------------------------------------------ the look
def _set(**kw):
    with LOCK:
        JOB.update(kw)


def busy():
    with LOCK:
        return JOB.get("phase") in ("looking", "copying", "writing")


class Snaps:
    """the old Studio's own snapshots (user/backups/, backups.py), the newest first: a file of its that broke, as it was. The songs' cards are in the daily
    ones and those made by hand, the marks in every one"""
    def __init__(self, root):
        d = os.path.join(root, "user", "backups") if root else ""
        self.files, self.cards = [], None
        if d and os.path.isdir(d) and not _link(d):
            self.files = sorted((os.path.join(d, f) for f in os.listdir(d) if re.match(r"^(hourly|daily|now)-\d{8}-\d{6}(-\d+)?\.json\.gz$", f)),
                                key=lambda p: os.path.basename(p).split("-", 1)[1], reverse=True)

    def _read(self, f, want):
        try:
            with gzip.open(_long(f), "rb") as g:
                files = json.loads(g.read(BIG * 4).decode("utf-8"))["files"]
            return {k: json.loads(v) for k, v in files.items() if want(k)}
        except (OSError, ValueError, EOFError, KeyError, TypeError, AttributeError):
            return {}

    def marks(self):
        for f in self.files[:40]:
            d = self._read(f, lambda k: k == "user/collection.json").get("user/collection.json")
            if isinstance(d, dict):
                return d
        return None

    def card(self, name):
        if self.cards is None:                           # read once, when the first broken card asks; the newer snapshot's word over the older's
            self.cards = {}
            for f in [f for f in self.files if not os.path.basename(f).startswith("hourly")][:5]:
                for k, v in self._read(f, lambda k: k.startswith("outputs/")).items():
                    self.cards.setdefault(k, v)
        d = self.cards.get(f"outputs/{name}/meta.json")
        return d if isinstance(d, dict) else None


def _marks_of(root, snaps):
    """the old Studio's marks (user/collection.json) as this one keeps them, or None: read, put in shape in a folder of its own, never where they lie"""
    if not root:
        return None
    p = os.path.join(root, "user", "collection.json")
    d = _json(p) or (snaps.marks() if os.path.isfile(p) else None)
    if not isinstance(d, dict):
        return None
    words = lambda v: [x for x in v if isinstance(x, str)] if isinstance(v, list) else []   # noqa: E731
    out = {k: words(d.get(k)) for k in ("hidden", "played", "protected", "fire", "gems", "playlist", "frozen", "blind", "archived")}
    for k in ("notes", "regen_of", "ws_notes", "lora_notes", "ws_realm", "ws_emoji", "ws_moved"):
        out[k] = {a: b for a, b in d[k].items() if isinstance(b, str)} if isinstance(d.get(k), dict) else {}
    for k in ("workspaces", "pins"):
        out[k] = {a: words(b) for a, b in d[k].items()} if isinstance(d.get(k), dict) else {}
    out["ratings"] = {a: b for a, b in d["ratings"].items() if b in (1, -1)} if isinstance(d.get("ratings"), dict) else {}
    react = lambda v: v[0] if isinstance(v, list) and v else v   # noqa: E731
    out["reacts"] = {a: react(b) for a, b in d["reacts"].items() if react(b) in collection.REACTIONS} if isinstance(d.get("reacts"), dict) else {}
    out["locks"] = {a: {k: True for k in ("workspace", "tracks") if b.get(k)} for a, b in d["locks"].items() if isinstance(b, dict)} if isinstance(d.get("locks"), dict) else {}
    out["albums"] = [{"name": a["name"], "items": words(a.get("items")), **({"cover": a["cover"]} if isinstance(a.get("cover"), str) else {})}
                     for a in d.get("albums") or [] if isinstance(a, dict) and isinstance(a.get("name"), str)] if isinstance(d.get("albums"), list) else []
    for k in ("ws_emoji_upgraded", collection.NEST_FLAG, "fresh_since"):
        if d.get(k):
            out[k] = d[k]
    with tempfile.TemporaryDirectory(prefix="ruach-restore-") as t:   # its own upgrades of the names (the emoji, the 💎 roots) run on the copy
        t = Path(t)
        (t / "collection.json").write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
        collection.migrate_once(t)
        return collection.load(t)


def _also(root):
    """{kind: [(from, to)]} of what else the old Studio holds whole and this one lacks; a name here is left as it is"""
    out = {k: [] for k in ALSO}
    if not root:
        return out
    kit = H["kit"]

    def units(top, dest, ok):
        if not top or not os.path.isdir(top) or _link(top):
            return []
        got = []
        for e in sorted(os.scandir(_long(top)), key=lambda e: e.name):
            if not e.name.startswith(".") and not _link(e.path) and ok(e) and not os.path.lexists(_long(dest / e.name)):
                got.append((os.path.join(top, e.name), str(dest / e.name)))
        return got
    is_file = lambda rule: lambda e: e.is_file() and bool(rule.match(e.name))   # noqa: E731
    run = lambda e: e.is_dir() and bool(RUN_RE.match(e.name)) and os.path.isfile(os.path.join(e.path, "run.json"))   # noqa: E731

    def adapter(e):
        if e.is_file():
            return e.name.endswith(".safetensors")
        return e.is_dir() and any(f.endswith(".safetensors") for _r, _d, fs in os.walk(e.path) for f in fs)
    out["writer"] = units(_part(root, "writer")[0], kit / "writer", is_file(WRITER_RE)) + \
        units(os.path.join(root, "writer-versions"), kit / "writer-versions", is_file(WRITER_RE))
    out["pictures"] = units(_part(root, "artist")[0], kit / "artist", run)
    voices, top = [], os.path.join(root, "reader", "voices")
    if os.path.isdir(top) and not _link(top) and not _link(os.path.dirname(top)):
        files = sorted(e.name for e in os.scandir(_long(top)) if e.is_file() and not _link(e.path))
        for j in files:                                  # a voice is its card, its clip and its moods: all of them, or none
            vid = j[:-5]
            if j.endswith(".json") and VOICE_RE.match(vid) and vid + ".wav" in files and not (kit / "reader" / "voices" / j).exists():
                voices += [(os.path.join(top, f), str(kit / "reader" / "voices" / f)) for f in files
                           if (f == vid + ".wav" or f.startswith(vid + ".mood-")) and not (kit / "reader" / "voices" / f).exists()]
                voices.append((os.path.join(top, j), str(kit / "reader" / "voices" / j)))   # the card last: a voice is seen once it is whole
    out["narrator"] = voices + units(os.path.join(root, "reader", "runs") if not _link(os.path.join(root, "reader")) else None, kit / "reader" / "runs", run)
    out["adapters"] = units(os.path.join(root, "loras"), kit / "loras", adapter)
    out["banks"] = units(os.path.join(root, "banks"), kit / "banks", lambda e: e.is_dir() and any(f.lower().endswith((".sfz", ".sf2")) for f in os.listdir(e.path)))
    return out


def _weigh(p):
    return sum(s for _f, s in _tree(p)[1]) if os.path.isdir(_long(p)) else os.path.getsize(_long(p))


def _look(src, jid):
    kit, out = H["kit"], H["outputs"]
    snaps = Snaps(src["root"])
    names = _songs_in(src["songs"]) if src["songs"] else []
    with LOCK:
        JOB.update(of=len(names))
    trash = {}
    for day in sorted((kit / "trash").iterdir()) if (kit / "trash").is_dir() else []:
        if day.is_dir() and collection.DAY_RE.match(day.name):
            for t in day.iterdir():
                trash.setdefault(collection.trash_take(t.name), []).append(str(t))
    taken, bring, here, binned, broken, to, links, planned = {os.path.normcase(n) for n in names}, [], {}, [], [], {}, 0, set()
    for i, n in enumerate(names):
        if STOP.is_set():
            raise Stopped()
        _set(n=i)
        d = os.path.join(src["songs"], n)
        try:
            meta = _json(os.path.join(d, "meta.json"))
            mend = None if meta is not None else snaps.card(n)
            if meta is None and mend is None:
                broken.append(n)
                continue
            new, k = _fit(n), 1
            if new != n and _json(out / n / "meta.json") is not None and same(d, str(out / n)):   # copied here by hand under its own name before
                here[n] = to[n] = n
                continue
            tried = {n, _numbered(new, 2)}                 # HERESY 3497: the names it may have come under before; one of them may lie in the Trash
            while True:                                    # its own name, or the first NAME-2, -3… that is free here or is this song brought before
                at = out / new
                tried.add(new)
                if not os.path.lexists(_long(at)):
                    if os.path.normcase(new) not in planned and (new == n or os.path.normcase(new) not in taken):
                        break
                elif _json(at / "meta.json") is not None and same(d, str(at)):   # one here whose card broke is not seen: this one comes beside it
                    here[n] = to[n] = new
                    break
                k += 1
                new = _numbered(_fit(n), k)
            if n in here:
                continue
            if any(same(d, t) for x in sorted(tried) if x == n or os.path.normcase(x) not in taken for t in trash.get(x, [])):
                binned.append(n)
                continue
            _dirs, files, ln = _tree(d)
            planned.add(os.path.normcase(new))
            to[n] = new
            links += ln
            bring.append({"src": d, "from": n, "name": new, "bytes": sum(s for _f, s in files), "files": len(files), "mend": mend})
        except OSError as e:
            broken.append(n)
            H["say"](f"[restore] {n} does not read: {winx.said(e)}")
    old = _marks_of(src["root"], snaps)
    gone = set(broken) | set(binned)
    if old:                                                # a song the marks name and the folder lacks, here under that very name: copied back by hand before
        for n in collection.named_takes(old):
            if n not in to and n not in gone and not lineage.bad_take(n) and (out / n / "meta.json").is_file():
                here[n] = to[n] = n
    owed = _owed() & set(here.values()) if old else set()   # HERESY 3497: brought by a run whose marks were never written
    plan = {"id": jid, "at": time.time(), "src": src, "bring": bring, "to": to, "here": set(here.values()), "old": old, "also": _also(src["root"])}
    said = merge(copy.deepcopy(collection.load(H["config_dir"]())), old, to, {b["name"] for b in bring} | owed, plan["here"]) if old else None
    also = {}
    for k, us in plan["also"].items():
        if us:
            also[k] = {"n": len([u for u in us if not u[0].endswith(".wav")]), "bytes": sum(_weigh(a) for a, _b in us)}
    need = sum(b["bytes"] for b in bring)
    return plan, {"id": jid, "path": src["named"], "songs": len(names), "here": len([n for n in here if n in names]), "bring": len(bring), "bytes": need,
                  "renamed": [[b["from"], b["name"]] for b in bring if b["from"] != b["name"]][:50], "trash": len(binned), "broken": broken[:50], "nbroken": len(broken),
                  "mended": sum(1 for b in bring if b["mend"]), "links": links, "marks": said, "has_marks": old is not None, "owed": len(owed), "also": also,
                  "free": shutil.disk_usage(out).free, "margin": MARGIN}


def look(data, scope=""):
    """The folder looked at, in a thread of its own; status() tells how far it is and what it found."""
    if scope:
        raise ValueError("a test page brings nothing back")
    if not H["outputs"].is_dir():
        raise ValueError("This Studio's own songs folder is not there now: is its disk connected?")
    src, jid = source((data or {}).get("from")), uuid.uuid4().hex[:12]
    with LOCK:
        if JOB.get("phase") in ("looking", "copying", "writing"):
            raise ValueError("songs are being brought back already: wait for the end, or stop it")
        STOP.clear()
        JOB.clear()
        PLAN.clear()
        JOB.update(id=jid, phase="looking", path=src["named"], n=0, of=0)

    def run():
        try:
            plan, found = _look(src, jid)
            PLAN.update(plan)
            _set(phase="looked", found=found)
        except Stopped:
            _set(phase="stopped", at="look")
        except Exception as e:  # noqa: BLE001 - said on the page, nothing was written
            _set(phase="failed", at="look", error=winx.said(e))
            H["say"](f"[restore] the look at {src['named']} failed: {e!r}")
    threading.Thread(target=run, name="restore-look", daemon=True).start()
    return status()


# ------------------------------------------------------------------ the marks
def merge(d, old, to, fresh, here):
    """old's marks laid into d, what is in d winning. to: {a song's name there: its name here}; fresh: the names here just brought; here: those that were
    here before. → what it added, counted; {"frozen": …} the workspaces here that are frozen, left as they are."""
    said = {"workspaces": 0, "new": [], "placed": 0, "ratings": 0, "notes": 0, "playlist": 0, "albums": 0, "frozen": []}
    ice, names = collection.frozen_takes(d), {n: m for n, m in to.items() if m in fresh or m in here}
    held = {w: [names[n] for n in ns if n in names] for w, ns in old["workspaces"].items()}
    # a workspace comes when a song of its own, or of a section of its, is here now; its parents with it
    want, tops, at, made = [w for w in sorted(held) if any(held[x] for x in collection.family(old, w))], {}, {}, []
    for w in want:
        top = w.split(SEP)[0]
        if top not in tops:                              # one of that name here in the other world (Musician, Narrator) is another workspace
            new, k = top, 2
            while new in d["workspaces"] and collection.realm_ws(d, new) != collection.realm_ws(old, top):
                new, k = f"{top} {k}", k + 1
            tops[top] = new
        t = at[w] = SEP.join([tops[top]] + w.split(SEP)[1:])
        have = d["workspaces"].get(t)
        if t not in made and collection.frozen_ws(d, t):
            if set(held[w]) - set(have or []):
                said["frozen"].append(t)
            continue
        if have is None:
            collection.born(d, t)
            made.append(t)
            if SEP not in t and collection.realm_ws(old, top) == "reader":
                d["ws_realm"][t] = "reader"
        add = set(held[w]) - set(have or [])
        d["workspaces"][t] = sorted(set(have or []) | add)
        said["placed"] += len(add)
        said["workspaces"] += bool(add)
        for k in ("ws_notes", "ws_emoji"):
            if old[k].get(w) and not d[k].get(t):
                d[k][t] = old[k][w]
    said["new"] = made
    for w in want:                                       # a new workspace is as it was there; one here keeps its own locks and its own ice
        if at[w] not in made:
            continue
        for k in ("frozen", "archived", "blind"):
            if w in old[k]:
                d[k] = sorted(set(d[k]) | {at[w]})
        if old["locks"].get(w):
            d["locks"][at[w]] = dict(old["locks"][w])
    own = {m for m in here if m in d["ratings"] or m in d["fire"] or m in d["gems"] or m in d["reacts"]}
    lists = {k: set(d[k]) for k in ("fire", "gems", "protected", "played", "hidden")}
    for n, m in names.items():
        if m in here and m in ice:
            continue
        if m not in own:
            got = False
            for k in ("ratings", "reacts"):
                if old[k].get(n) and m not in d[k]:
                    d[k][m], got = old[k][n], True
            for k in ("fire", "gems"):
                if n in old[k] and m not in lists[k]:
                    lists[k].add(m)
                    got = True
            said["ratings"] += got
        if old["notes"].get(n) and not d["notes"].get(m):
            d["notes"][m] = old["notes"][n]
            said["notes"] += 1
        if old["regen_of"].get(n) and not d["regen_of"].get(m):
            d["regen_of"][m] = to.get(old["regen_of"][n], old["regen_of"][n])
        for k in ("protected", "played", "hidden"):
            if n in old[k] and (m in fresh or k == "protected"):
                lists[k].add(m)
    for k, v in lists.items():
        if v != set(d[k]):
            d[k] = sorted(v)

    def item(n):
        w = collection.pl_ws(n)
        if w is None:
            return names.get(n)
        return collection.PL_WS + at[w] if at.get(w) in d["workspaces"] else None

    def joined(mine, theirs):
        more = [x for x in dict.fromkeys(item(n) for n in theirs) if x and x not in mine]
        return mine + more, len(more)
    d["playlist"], said["playlist"] = joined(d["playlist"], old["playlist"])
    for a in old["albums"]:
        b = next((x for x in d["albums"] if x["name"] == a["name"]), None)
        items, n = joined(b["items"] if b else [], a["items"])
        if not n:
            continue
        if b is None:
            b = {"name": a["name"], "items": []}
            d["albums"].append(b)
        b["items"] = items
        said["albums"] += 1
        if names.get(a.get("cover")) and not b.get("cover"):
            b["cover"] = names[a["cover"]]
    for place, ns in old["pins"].items():
        p = place if place == "" or place.startswith("__") else at.get(place)
        ns = [names[n] for n in ns if n in names]
        if p is not None and ns and not d["pins"].get(p) and (p == "" or p.startswith("__") or p in made or not collection.frozen_ws(d, p)):
            d["pins"][p] = ns[:collection.PINS_MAX]
    for k, v in old["lora_notes"].items():
        d["lora_notes"].setdefault(k, v)
    collection.prune_pins(d)
    return said


def _renamed_in(v, to, key="", over=""):
    """(the value with every song's new name in it, whether it changed): only where the Studio's files name a song (TAKE_KEYS, a take's {name}, takes [])"""
    if isinstance(v, dict):
        got = {k: _renamed_in(x, to, k, key) for k, x in v.items()}
        return {k: x for k, (x, _c) in got.items()}, any(c for _x, c in got.values())
    if isinstance(v, list):
        got = [_renamed_in(x, to, key, over) for x in v]
        return [x for x, _c in got], any(c for _x, c in got)
    if isinstance(v, str) and v in to and to[v] != v and (key in TAKE_KEYS or key == "takes" or (key == "name" and over in ("take", "read"))):
        return to[v], True
    return v, False


def _follow(p, to):
    """a JSON file of a song's with the new names in it, written only when one was there"""
    try:
        if os.path.getsize(_long(p)) > BIG:
            return
        text = Path(_long(p)).read_text(encoding="utf-8")
        d, changed = _renamed_in(json.loads(text), to)
    except (OSError, ValueError):
        return
    if changed:
        m = re.match(r"^[\[{]\n( +)", text)
        _write_json(p, d, len(m.group(1)) if m else None)


# ------------------------------------------------------------------ the copy
def _hold(parent):
    h = os.path.join(str(parent), HOLD)
    os.makedirs(_long(h), exist_ok=True)
    return h


def _lock():
    """HERESY 3497: one run at a time over this Studio's folders, a second lab's process too. → the open lock file, None when another run holds it, -1 where
    no lock file can be had (tmp/ missing, not ours): then as before, without one."""
    fd = -1
    try:
        os.makedirs(H["kit"] / "tmp", exist_ok=True)
        fd = os.open(H["kit"] / "tmp" / "restore.lock", os.O_RDWR | os.O_CREAT, 0o600)
        winx.fcntl.flock(fd, winx.fcntl.LOCK_EX | winx.fcntl.LOCK_NB)
        return fd
    except BlockingIOError:
        os.close(fd)
        return None
    except OSError:
        _unlock(fd)
        return -1


def _unlock(fd):
    if fd >= 0:
        os.close(fd)                                     # the lock goes with it


def _owed_file():
    return H["config_dir"]() / "restore-brought.txt"


def _owed():
    """HERESY 3497: the songs a run brought and did not live to write the marks of, by their names here"""
    try:
        return set(_owed_file().read_text(encoding="utf-8").split("\n"))
    except (OSError, ValueError):
        return set()


def _owe(name):
    with contextlib.suppress(OSError), open(_owed_file(), "a", encoding="utf-8") as f:   # not written: the song is here all the same
        f.write(name + "\n")


def sweep():
    """At the lab's start: what a run cut short had begun (its own folders, unfinished copies, nothing else)."""
    fd = _lock()
    if fd is None:                                       # HERESY 3497: another lab is copying into them now: they are its own
        return
    try:
        _sweep()
    finally:
        _unlock(fd)


def _sweep():
    for p in (H["outputs"], H["kit"] / "artist", H["kit"] / "loras", H["kit"] / "banks", H["kit"] / "writer", H["kit"] / "writer-versions",
              H["kit"] / "reader" / "voices", H["kit"] / "reader" / "runs"):
        if os.path.isdir(p / HOLD) and not _link(p / HOLD):   # os.path: a folder that does not read is no reason not to start
            _drop(p / HOLD)


def start(data, scope=""):
    """The yes to what the look said: {id: the look's, also: [the ticks]}; the copy runs in a thread of its own."""
    if scope:
        raise ValueError("a test page brings nothing back")
    data = data or {}
    with places.LOCK:
        moving = places.JOB.get("name") if places.JOB and places.JOB.get("phase") not in ("done", "failed") else ""
    if moving:
        raise ValueError(f"{moving} is moving to another disk now: bring the songs back when it has moved")
    with LOCK:
        if JOB.get("phase") in ("looking", "copying", "writing"):
            raise ValueError("songs are being brought back already: wait for the end, or stop it")
        if not PLAN or PLAN["id"] != data.get("id") or time.time() - PLAN["at"] > AGE:
            raise ValueError("Look at the folder again first: what was found is no longer at hand")
        also = [k for k in ALSO if k in (data.get("also") or []) and PLAN["also"][k]]
        found = JOB.get("found") or {}
        need = found.get("bytes", 0) + sum(found["also"][k]["bytes"] for k in also)
        free = shutil.disk_usage(H["outputs"]).free
        if need and need + MARGIN > free:
            raise ValueError(f"Not enough room: {need / 2**30:.1f} GB to copy, {free / 2**30:.1f} GB free (1 GB is left to spare). Free some room, or move the songs to another disk in Engine → Folders and Security")
        fd = _lock()
        if fd is None:
            raise ValueError("songs are being brought back already: wait for the end, or stop it")
        plan = dict(PLAN)
        PLAN.clear()
        STOP.clear()
        JOB.update(phase="copying", n=0, of=len(plan["bring"]), done=0, total=need, title="", ended=0, error="")

    def run():
        try:
            _run(plan, also)
        finally:
            _unlock(fd)
    threading.Thread(target=run, name="restore-copy", daemon=True).start()
    return status()


def _run(plan, also):
    out, to, failed, brought, more = H["outputs"], dict(plan["to"]), [], [], {}
    end, error, holds = "done", "", set()

    def tick(n):
        with LOCK:
            JOB["done"] += n

    def put(tmp, dst):
        if os.path.lexists(_long(dst)):
            raise FileExistsError(17, "that name was taken meanwhile", str(dst))
        winx.replace(_long(tmp), _long(dst))
    try:
        hold = _hold(out)
        holds.add(hold)
        for i, b in enumerate(plan["bring"]):
            if STOP.is_set():
                raise Stopped()
            _set(n=i, title=b["name"])
            tmp, before = os.path.join(hold, f"s{i}"), JOB["done"]
            try:
                _drop(tmp)
                _copy_tree(b["src"], tmp, tick)
                if b["mend"]:
                    _write_json(os.path.join(tmp, "meta.json"), b["mend"], 4)
                if _fit(b["from"]) != b["from"]:         # HERESY 3498: with no title of its own the folder's old name is all it was known by
                    card = _json(os.path.join(tmp, "meta.json"))
                    if isinstance(card, dict) and not str(card.get("title") or "").strip():
                        _write_json(os.path.join(tmp, "meta.json"), dict(card, title=b["from"].encode("utf-8", "replace").decode()), 4)
                for p in Path(_long(tmp)).glob("*.json"):
                    _follow(p, to)
                for p in Path(_long(tmp)).glob("derived/*/*.json"):
                    _follow(p, to)
                if plan["old"]:
                    _owe(b["name"])                      # HERESY 3497: before the rename: no moment when the song is here and not recorded; one not here is passed by
                put(tmp, out / b["name"])
                brought.append(b["name"])
            except OSError as e:
                _drop(tmp)
                if e.errno == 28 or getattr(e, "winerror", 0) in (39, 112):   # the disk is full
                    raise NoRoom() from None
                failed.append({"name": b["from"], "why": winx.said(e)})   # HERESY 3497: its new name stays in to: a child brought after it waits for it there
                _set(done=before + b["bytes"])           # its bytes counted as passed: the bar ends where it should
        for k in also:
            _set(title="", part=k)
            more[k] = 0
            for src, dst in plan["also"][k]:
                if STOP.is_set():
                    raise Stopped()
                h = _hold(os.path.dirname(dst))
                holds.add(h)
                tmp = os.path.join(h, "x")
                try:
                    _drop(tmp)
                    if os.path.isdir(_long(src)):
                        _copy_tree(src, tmp, tick)
                    else:
                        _copy_file(src, tmp, os.path.getsize(_long(src)), tick)
                    if k in ("writer", "pictures", "narrator"):
                        _follow(os.path.join(tmp, "run.json") if os.path.isdir(_long(tmp)) else tmp, to)
                    put(tmp, dst)
                    more[k] += not dst.endswith(".wav")
                except OSError as e:
                    _drop(tmp)
                    if e.errno == 28 or getattr(e, "winerror", 0) in (39, 112):
                        raise NoRoom() from None
                    failed.append({"name": os.path.basename(src), "why": winx.said(e)})
    except Stopped:
        end = "stopped"
    except NoRoom:
        end, error = "failed", "the disk is full: what is brought so far is whole and stays"
    except Exception as e:  # noqa: BLE001 - said on the page; what is brought so far is whole
        end, error = "failed", winx.said(e)
        H["say"](f"[restore] stopped by an error: {e!r}")
    for h in holds:
        _drop(h)
    said = None
    if plan["old"]:
        _set(phase="writing")
        try:                                             # the marks of what is here now, however far it came
            with collection.LOCK:
                d = collection.load(H["config_dir"]())
                before = json.dumps(d, sort_keys=True, ensure_ascii=False)
                here = {m for m in plan["here"] if (out / m / "meta.json").is_file()}
                said = merge(d, plan["old"], to, set(brought) | _owed() & here, here)
                if json.dumps(d, sort_keys=True, ensure_ascii=False) != before:
                    _keep_copy()
                    collection.save(H["config_dir"](), d)
            with contextlib.suppress(OSError):
                _owed_file().unlink()
        except Exception as e:  # noqa: BLE001
            end, error = "failed", f"the songs are here, their workspaces and ratings are not: {winx.said(e)}"
            H["say"](f"[restore] the marks were not written: {e!r}")
    _set(phase=end, error=error, ended=time.time(), title="", part="",
         made={"songs": len(brought), "marks": said, "also": more, "failed": failed[:50], "nfailed": len(failed)})
    H["say"](f"[restore] {end}: {len(brought)} of {len(plan['bring'])} songs from {plan['src']['named']}" + (f", {len(failed)} not copied" if failed else "") + (f" ({error})" if error else ""))


def _keep_copy():
    """the marks as they stood before, beside themselves, once a run: collection.before-restore-DATE.json"""
    p = H["config_dir"]() / "collection.json"
    if p.is_file():
        shutil.copy2(p, p.with_name("collection.before-restore-" + time.strftime("%Y%m%d-%H%M%S") + ".json"))


def stop(scope=""):
    if scope:
        raise ValueError("a test page brings nothing back")
    STOP.set()
    return status()


def status():
    with LOCK:
        # HERESY 3497: a folder's name may be bytes that are no UTF-8 (an old disk's cp866): they go to the page as «?», or no answer could be sent at all
        return {"job": json.loads(json.dumps(JOB, ensure_ascii=False).encode("utf-8", "replace")) if JOB else None}
