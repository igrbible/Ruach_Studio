"""HERESY 3341 (Viktor 08.12.2026 ~13:54: «было бы хорошо, если бы при наведении на пространство, архив или мусорку., тултипом, помимо заметки
пространства, показывалось занимаемое на диске место. И это же добавить в (i) статистики пространства, что висит в баре с кнопками и поиском.»): the
room each take takes on disk, for the Librarian's tips (a workspace, a section, the archive, the trash) and its ⓘ.

answer(outputs, trash): what is known now, at once, never waiting on the disk: {"takes": {take: bytes}, "links": {take: [[key, bytes, names], …]},
"trash": {"bytes", "frees", "takes"} or None, "at", "took", "counting", "error", "every"}. A count runs in a thread of its own, started by an answer
when none runs and the last ended more than AGAIN seconds before; the page asks again while it says counting.

A take's bytes: its folder whole (its audio, its stems and versions under derived/, its pictures, its score, every file in it, the folders too), by
the room each takes on its disk (storage._room: Engine → Disk space counts the same way). A file with more than one name (a hard link: the stems a
regeneration took from its source, latents shared) is listed in links by its inode (key "dev:ino"), its room and its count of names, so the page
counts it once in a sum, and says a place frees it only when every name of it is in that place. A take whose stamp (its folder's mtime, derived/'s
and each folder's in it) did not change keeps its count; a count older than FULL is made again whatever its stamp (a file written over in place).

The trash (KIT/trash/DATE/TAKE) the same way, summed here: bytes, each file once; frees, what emptying it gives back (a file it shares by a hard
link with a take in the library or anywhere else stays on the disk, and so does a take that stands in the trash only as a link to its folder); takes,
how many, by the trash's own list's rule (collection.trash_list), so the page can tell a count of the trash as it is from one made before a move.
"""
import os
import threading
import time

try:
    import storage                  # _room: the room a file takes on its disk, as Engine → Disk space counts it
except ImportError:                 # loaded by its path (the mock's labmod): its neighbour beside it, by its path too (nothing added to sys.path)
    import importlib.util
    _spec = importlib.util.spec_from_file_location("lab_storage", os.path.join(os.path.dirname(os.path.abspath(__file__)), "storage.py"))
    storage = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(storage)

AGAIN = 2.0                         # a count starts at most this often (each is cheap: a stamp a take, a walk of the changed ones only)
FULL = 900.0                        # a take counted longer ago than this is counted again whatever its stamp
S = {"lock": threading.Lock(), "thread": None, "ended": 0.0, "started": 0.0}
_TAKES = {}                         # take -> (stamp, at, bytes, links)
_TRASH = {}                         # "DATE/TAKE" -> (stamp, at, bytes, links)
_OUT = {"takes": {}, "links": {}, "trash": None, "at": None, "took": None, "error": ""}


def _stamp(d):
    """What says a take's files changed: its folder's mtime, derived/'s and each folder's in it; stats only. None when the folder is gone."""
    try:
        out = [os.stat(d).st_mtime_ns]
    except OSError:
        return None
    try:
        with os.scandir(os.path.join(d, "derived")) as it:
            out.append(tuple(sorted((e.name, e.stat(follow_symlinks=False).st_mtime_ns) for e in it if e.is_dir(follow_symlinks=False))))
    except OSError:
        out.append(None)
    return tuple(out)


def walk(top):
    """(bytes, links) of a take's folder: every file and folder under it by its room on the disk, links not followed; a file with more than one
    name also in links as [key, its room, its count of names]. What cannot be read is left out."""
    size, links, stack = 0, [], [top]
    try:
        size += storage._room(os.stat(top, follow_symlinks=False))
    except OSError:
        return 0, []
    while stack:
        try:
            it = os.scandir(stack.pop())
        except OSError:
            continue
        with it:
            for e in it:
                try:
                    if e.is_symlink():
                        continue
                    st = e.stat(follow_symlinks=False)
                    b = storage._room(st)
                    size += b
                    if e.is_dir(follow_symlinks=False):
                        stack.append(e.path)
                    elif st.st_nlink > 1:
                        links.append([f"{st.st_dev}:{st.st_ino}", b, st.st_nlink])
                except OSError:
                    pass
    return size, links


def _keep(cache, key, path, now):
    """A take's (bytes, links), counted again only when its stamp moved or its count is older than FULL."""
    st = _stamp(path)
    hit = cache.get(key)
    if hit is None or hit[0] != st or now - hit[1] > FULL:
        b, ln = walk(path)
        hit = cache[key] = (st, time.time(), b, ln)
    return hit


def _lower():
    """This thread behind everything else where the system lets a thread have its own niceness (Linux); else as it is."""
    try:
        os.setpriority(os.PRIO_PROCESS, threading.get_native_id(), 19)
    except (AttributeError, OSError, ValueError):
        pass


def count(outputs, trash):
    """One count: every take in outputs (a folder with its meta.json, as the catalog has them) and every take in the trash; the answer laid out
    whole when it ends. Returns what it laid out."""
    t0 = time.time()
    takes, links, seen = {}, {}, set()
    try:
        with os.scandir(outputs) as it:
            entries = list(it)
    except OSError as e:
        entries, err = [], f"outputs could not be read: {e}"
    else:
        err = ""
    for e in entries:
        try:
            if not e.is_dir() or not os.path.isfile(os.path.join(e.path, "meta.json")):   # a take's folder, linked here or not, as the catalog has it
                continue
        except OSError:
            continue
        hit = _keep(_TAKES, e.name, e.path, t0)
        seen.add(e.name)
        takes[e.name] = hit[2]
        if hit[3]:
            links[e.name] = hit[3]
    for gone in set(_TAKES) - seen:
        _TAKES.pop(gone, None)
    tr, tseen = None, set()
    try:
        days = []
        if os.path.isdir(trash):
            with os.scandir(trash) as it:
                days = sorted((d for d in it if d.is_dir()), key=lambda d: d.name)   # as collection.trash_list: a day by a link too
        tr = {"bytes": 0, "frees": 0, "takes": 0}
        names, gives, freed = {}, {}, 0
        for day in days:
            with os.scandir(day.path) as it:
                inside = list(it)
            for d in inside:
                try:   # a take as the trash's list has it (collection.trash_list: its folder, a link to one too, with its meta.json): the page meets its count
                    if not d.is_dir() or not os.path.isfile(os.path.join(d.path, "meta.json")):
                        continue
                    link = d.is_symlink()
                except OSError:
                    continue
                key = day.name + "/" + d.name
                hit = _keep(_TRASH, key, d.path, t0)
                tseen.add(key)
                tr["takes"] += 1
                tr["bytes"] += hit[2]
                if not link:                              # emptying the trash takes a folder away; a link to a take elsewhere stays (shutil.rmtree leaves it)
                    freed += hit[2]
                for k, b, n in hit[3]:
                    names.setdefault(k, [b, n, 0])[2] += 1
                    if not link:
                        gives.setdefault(k, [b, n, 0])[2] += 1
        for k, (b, n, here) in names.items():
            tr["bytes"] -= (here - 1) * b                 # one file of many names, once
        for k, (b, n, here) in gives.items():
            freed -= (here - 1) * b if here >= n else here * b   # given back only when every name of it is in the trash's own folders
        tr["frees"] = freed
    except OSError as e:
        tr, err = None, (err + "; " if err else "") + f"the trash could not be read: {e}"
    for gone in set(_TRASH) - tseen:
        _TRASH.pop(gone, None)
    out = {"takes": takes, "links": links, "trash": tr, "at": time.time(), "took": round(time.time() - t0, 3), "error": err}
    with S["lock"]:
        _OUT.clear()
        _OUT.update(out)
    return out


def _run(outputs, trash):
    _lower()
    try:
        count(outputs, trash)
    except Exception as e:  # noqa: BLE001   a count that breaks says so in the next answer, never «nothing on the disk»
        with S["lock"]:
            _OUT["error"] = f"the count stopped: {e}"
    finally:
        with S["lock"]:
            S["thread"] = None
            S["ended"] = time.time()


def answer(outputs, trash):
    """GET /catalog/sizes: the last count, at once; a new one started in the background unless one runs or the last ended within AGAIN."""
    with S["lock"]:
        busy = S["thread"] is not None
        if not busy and time.time() - S["ended"] > AGAIN:
            th = threading.Thread(target=_run, args=(str(outputs), str(trash)), name="take-sizes", daemon=True)
            S["thread"], S["started"] = th, time.time()
            th.start()
            busy = True
        return {"takes": _OUT["takes"], "links": _OUT["links"], "trash": _OUT["trash"], "at": _OUT["at"], "took": _OUT["took"], "error": _OUT["error"],
                "counting": busy, "every": FULL}
