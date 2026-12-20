"""HERESY NNNA · NNNB (Viktor, late November and 01.12.2026, for 2.1.0: the outputs folder fattens silently, takes, stems, probes and mixes; the Engine
shows what the Studio's folder holds): Engine → Disk space, the lab's half.

watch(): what the outputs' watchdog needs, cheap enough to ask every few minutes from every room: the outputs folder's size and the trash's as
places.py counts them (a walk of their files, at most every 10 minutes, in the background), the disk outputs/ lives on (its size and its free room,
read live), and the biggest workspaces as the last scan of the folder measured them. The watchdog itself never deletes anything: the page offers the
ways the Studio already has (the Librarian's trash and its emptying, the biggest workspaces, a move of the songs to a bigger disk), each asked first.

tree(): the Studio's folder as a tree for the page's sunburst: the models (by family, as their folders under models/ hold them, with loras/,
checkpoints/ and banks/), the outputs (by realm, the Musician's and the Narrator's, then by workspace, with the Artist's pictures), the user's data
(user/, the Writer's documents, the Narrator's files, the training sets and runs), the caches (tmp/, cache/, hf_cache/, .cache/ in the folder, and
the caches the Studio's installs fill in the home folder: uv, pip, Hugging Face, PyTorch, the Intel Arc's SYCL and its compiler's; outside the
folder and shared with other programs, said so), the trash (the Librarian's by day, the Artist's) and the rest (the programs: build/, the venvs, lab/,
heresy/…). Measured by a child process at the lowest priority (nice 19 and ionice idle on Linux, background on macOS, the idle class on Windows),
never in a request: tree() answers with the tree cached in tmp/storage-tree.json at once, and starts a scan when none is cached or it is older than an
hour; scan() starts one when the page asks, unless one runs or ended within the minute. Each file counted once (hard links by their inode), by the room
it takes on its disk; links are not followed, but a folder of the user's work moved to another disk (places.py's link) is measured where it lives.

python3 lab/storage.py scan KIT CONFIG_DIR OUT.json   (the child; the lab starts it)"""
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
EVERY = 3600               # an automatic scan when the cached tree is older than this
AGAIN = 60                 # a scan asked within this of the last one's end is not started again
LIMIT = 1800               # the child's own limit: past it the tree goes out as far as it got, said «partial»
KEEP = 14                  # the children a node keeps, the rest merged into one «+N»
DEPTH = 3                  # the rings below the root: the category, its parts, their parts
H = {}                     # kit, config_dir, places (the lab's module), say
S = {"proc": None, "started": 0.0, "ended": 0.0, "error": "", "lock": threading.Lock()}

MODELS = ("models", "loras", "checkpoints", "banks")
OUTPUTS = ("outputs", "artist")
USER = ("user", "writer", "writer-versions", "reader", "datasets", "training")
CACHES = ("tmp", "cache", "hf_cache", ".cache")
TRASH = ("trash",)
CATS = (("models", "Models"), ("outputs", "Outputs"), ("user", "Your data"), ("caches", "Caches"), ("trash", "Trash"), ("rest", "The rest"))
REALMS = (("creator", "Musician"), ("reader", "Narrator"))
SEP = " / "


def setup(kit, config_dir, places=None, say=print):
    H.update(kit=Path(kit), config_dir=Path(config_dir), places=places, say=say)


def cache_file(kit=None):
    return Path(kit or H["kit"]) / "tmp" / "storage-tree.json"


# ------------------------------------------------------------------------------------------------------------------ the walk (the child)
def _room(st):
    """The room a file takes on its disk: its blocks where the system counts them (a sparse file is small), else its length (Windows)."""
    b = getattr(st, "st_blocks", None)
    return b * 512 if b is not None else st.st_size


class Walk:
    def __init__(self, limit=LIMIT):
        self.seen = set()          # (dev, ino) of the files with more than one name: each counted once
        self.until = time.time() + limit
        self.partial = False
        self.files = 0

    def late(self):
        if time.time() > self.until:
            self.partial = True
        return self.partial

    def stat_room(self, st):
        if st.st_nlink > 1:
            k = (st.st_dev, st.st_ino)
            if k in self.seen:
                return 0
            self.seen.add(k)
        return _room(st)

    def du(self, top):
        """(bytes, files) under top: links not followed, each inode once; what cannot be read is left out."""
        size = files = 0
        stack = [top]
        while stack:
            if self.late():
                break
            d = stack.pop()
            try:
                it = os.scandir(d)
            except OSError:
                continue
            with it:
                for e in it:
                    try:
                        if e.is_symlink():
                            continue
                        if e.is_dir(follow_symlinks=False):
                            stack.append(e.path)
                            size += _room(e.stat(follow_symlinks=False))
                        else:
                            size += self.stat_room(e.stat(follow_symlinks=False))
                            files += 1
                    except OSError:
                        pass
        self.files += files
        return size, files

    def node(self, path, label, depth, kind):
        """A folder as a node: its parts as children down to depth, each part below that measured whole."""
        p = str(path)
        try:
            st = os.stat(p, follow_symlinks=False)
        except OSError:
            return None
        if not os.path.isdir(p):
            if os.path.islink(p):
                return None
            self.files += 1
            return {"n": label, "p": p, "b": self.stat_room(st), "f": 1, "k": kind}
        if depth <= 0:
            b, f = self.du(p)
            return {"n": label, "p": p, "b": b + _room(st), "f": f, "k": kind}
        kids, loose = [], [0, 0]
        try:
            entries = sorted(os.scandir(p), key=lambda e: e.name)
        except OSError:
            entries = []
        for e in entries:
            if self.late():
                break
            try:
                if e.is_symlink():
                    continue
                if e.is_dir(follow_symlinks=False):
                    k = self.node(e.path, e.name, depth - 1, kind)
                    if k:
                        kids.append(k)
                else:
                    loose[0] += self.stat_room(e.stat(follow_symlinks=False))
                    loose[1] += 1
            except OSError:
                pass
        self.files += loose[1]
        if loose[1]:
            kids.append({"n": "", "files_of": label, "p": p, "b": loose[0], "f": loose[1], "k": kind, "loose": True})
        return merge({"n": label, "p": p, "b": _room(st), "f": 0, "k": kind, "c": kids})


def merge(node):
    """A node's size and files from its children; the KEEP biggest kept, the rest one «+N» child; children of no size dropped."""
    kids = [k for k in node.get("c") or [] if k and k.get("b")]
    node["b"] = node.get("b", 0) + sum(k["b"] for k in kids)
    node["f"] = node.get("f", 0) + sum(k.get("f", 0) for k in kids)
    kids.sort(key=lambda k: -k["b"])
    if len(kids) > KEEP:
        rest = kids[KEEP - 1:]
        kids = kids[:KEEP - 1] + [{"n": "", "more": len(rest), "p": node.get("p", ""), "b": sum(k["b"] for k in rest), "f": sum(k.get("f", 0) for k in rest),
                                   "k": node.get("k", "")}]
    if kids:
        node["c"] = kids
    else:
        node.pop("c", None)
    return node


def _json(p):
    try:
        v = json.loads(Path(p).read_text(encoding="utf-8"))
        return v if isinstance(v, dict) else {}
    except (OSError, ValueError):
        return {}


def take_realms(outputs, names):
    """Each take's realm as the Librarian reckons it (collection.own_realm of its own files, then its root's: collection.root_realms); every take the
    Musician's where that module cannot be read."""
    try:
        sys.path.insert(0, str(HERE))
        import collection                                     # the lab's own: no write at import
    except Exception:  # noqa: BLE001   a broken lab module never stops the measure
        return {n: "creator" for n in names}
    rows = []
    for n in names:
        meta, req = _json(outputs / n / "meta.json"), _json(outputs / n / "request.json")
        par = str(req.get("parent") or "")
        rows.append({"name": n, "parent": "" if "/" in par or par.startswith(".") else par,
                     "own_realm": collection.own_realm(meta, req), "fixed_realm": meta.get("realm") in collection.REALMS})
    return collection.root_realms(rows)


def outputs_node(w, outputs, config_dir, label):
    """outputs/ by realm, then by workspace (its top: a section counts in its workspace): a take counted once, in the first workspace of its own realm
    it stands in (the Librarian's order), «Not in a workspace» when none; what is not a take, «other files». Also each workspace's whole size (a take
    in several counted in each), for the watchdog's biggest workspaces."""
    p = str(outputs)
    try:
        own = _room(os.stat(p))
    except OSError:
        return None, []
    marks = _json(Path(config_dir) / "collection.json")
    wss = marks.get("workspaces") if isinstance(marks.get("workspaces"), dict) else {}
    ws_realm = marks.get("ws_realm") if isinstance(marks.get("ws_realm"), dict) else {}
    of = {}
    for ws, names in wss.items():
        for n in names if isinstance(names, list) else []:
            of.setdefault(n, []).append(ws)
    takes, other = {}, [0, 0]
    try:
        entries = sorted(os.scandir(p), key=lambda e: e.name)
    except OSError:
        entries = []
    for e in entries:
        if w.late():
            break
        try:
            if e.is_symlink():
                continue
            if e.is_dir(follow_symlinks=False):
                b, f = w.du(e.path)
                b += _room(e.stat(follow_symlinks=False))
                if os.path.isfile(os.path.join(e.path, "meta.json")):
                    takes[e.name] = (b, f)
                else:
                    other[0] += b
                    other[1] += f
            else:
                other[0] += w.stat_room(e.stat(follow_symlinks=False))
                other[1] += 1
                w.files += 1
        except OSError:
            pass
    realms = take_realms(outputs, list(takes))
    tree = {r: {} for r, _ in REALMS}
    whole = {}
    for n, (b, f) in takes.items():
        r = realms.get(n, "creator")
        homes = [x for x in of.get(n, []) if ("reader" if ws_realm.get(x.split(SEP)[0]) == "reader" else "creator") == r]
        root = homes[0].split(SEP)[0] if homes else ""
        slot = tree.setdefault(r, {}).setdefault(root, [0, 0, 0])
        slot[0] += b
        slot[1] += f
        slot[2] += 1
        for top in {x.split(SEP)[0] for x in of.get(n, [])}:
            v = whole.setdefault(top, [0, 0, "reader" if ws_realm.get(top) == "reader" else "creator"])
            v[0] += b
            v[1] += 1
    kids = []
    for r, rl in REALMS:
        wsk = [{"n": ws, "ws": ws, "p": p, "b": v[0], "f": v[1], "takes": v[2], "k": "outputs", "realm": r} if ws else
               {"n": "", "none": True, "p": p, "b": v[0], "f": v[1], "takes": v[2], "k": "outputs", "realm": r}
               for ws, v in tree.get(r, {}).items()]
        if wsk:
            kids.append(merge({"n": rl, "realm": r, "p": p, "b": 0, "f": 0, "k": "outputs", "c": wsk}))
    if other[0]:
        kids.append({"n": "", "files_of": label, "p": p, "b": other[0], "f": other[1], "k": "outputs", "loose": True})
    node = merge({"n": label, "p": p, "b": own or 0, "f": 0, "k": "outputs", "c": kids})
    big = sorted(([ws, v[0], v[1], v[2]] for ws, v in whole.items()), key=lambda x: -x[1])[:12]
    return node, big


def home_caches():
    """The caches the Studio's installs fill outside its folder (uv, pip, Hugging Face, PyTorch, the Arc's SYCL and its compiler's), as this system
    keeps them: each (its name, its path) where it is here."""
    home = Path.home()
    if os.name == "nt":
        la = Path(os.environ.get("LOCALAPPDATA") or home / "AppData" / "Local")
        cands = (("uv", la / "uv" / "cache"), ("pip", la / "pip" / "Cache"), ("Hugging Face", home / ".cache" / "huggingface"),
                 ("PyTorch", home / ".cache" / "torch"))
    elif sys.platform == "darwin":
        lc = home / "Library" / "Caches"
        cands = (("uv", lc / "uv"), ("pip", lc / "pip"), ("Hugging Face", home / ".cache" / "huggingface"), ("PyTorch", home / ".cache" / "torch"))
    else:
        xc = Path(os.environ.get("XDG_CACHE_HOME") or home / ".cache")
        cands = (("uv", xc / "uv"), ("pip", xc / "pip"), ("Hugging Face", xc / "huggingface"), ("PyTorch", xc / "torch"),
                 ("SYCL", xc / "libsycl_cache"), ("Intel compiler", xc / "neo_compiler_cache"))
    hf = os.environ.get("HF_HOME")
    out, seen = [], set()
    for name, p in cands:
        if name == "Hugging Face" and hf:
            p = Path(hf)
        try:
            real = os.path.realpath(p)
        except OSError:
            continue
        if real in seen or not os.path.isdir(real):
            continue
        seen.add(real)
        out.append((name, real))
    return out


ORDER = ("models", "outputs", "user", "trash", "rest", "caches")   # walked in this order: a file with two names counts where it is met first


def scan_tree(kit, config_dir, limit=LIMIT):
    """The Studio's folder as {"tree", "workspaces", "partial", "took", "files"}: the root's children are the six categories, models/, outputs/ and
    trash/ laid open (their parts are their category's own ring), every other folder a part of its category."""
    t0 = time.time()
    kit = Path(kit)
    w = Walk(limit)
    real_kit = os.path.realpath(kit)
    try:
        top = list(os.scandir(kit))
    except OSError:
        top = []
    cat_of = lambda name: ("models" if name in MODELS else "outputs" if name in OUTPUTS else "user" if name in USER  # noqa: E731
                           else "caches" if name in CACHES else "trash" if name in TRASH else "rest")
    top.sort(key=lambda e: (ORDER.index(cat_of(e.name)), e.name))
    cats = {k: [] for k, _ in CATS}
    loose = [0, 0]
    big = []
    for e in top:
        if w.late():
            break
        name, path = e.name, e.path
        cat = cat_of(name)
        try:
            if e.is_symlink():
                real = os.path.realpath(path)
                # a link into the folder is counted where it points; one out of it is the user's work moved elsewhere (places.py), measured there
                if real == real_kit or real.startswith(real_kit + os.sep) or cat == "rest" or cat == "caches":
                    continue
                path = real
            elif not e.is_dir(follow_symlinks=False):
                loose[0] += w.stat_room(e.stat(follow_symlinks=False))
                loose[1] += 1
                w.files += 1
                continue
        except OSError:
            continue
        if name == "outputs":
            n, big = outputs_node(w, Path(path), config_dir, name)
        else:
            n = w.node(path, name, DEPTH - 1 if cat != "rest" else DEPTH - 2, cat)
        if not n:
            continue
        if path != e.path:
            n["elsewhere"] = path
        if name in ("models", "outputs", "trash") and n.get("c"):
            parts = n["c"]
            if name == "trash":                      # the Librarian's days in one part, the Artist's trash and the rest beside it
                days = [k for k in parts if len(k.get("n", "")) == 10 and k["n"][:4].isdigit() and k["n"][4] == "-"]
                parts = [dict(k, artist_trash=True) if k.get("n") == "artist" else k for k in parts if k not in days]
                if days:
                    parts.append(merge({"n": "", "library_trash": True, "p": n["p"], "b": 0, "f": 0, "k": "trash", "c": days}))
            for k in parts:
                if path != e.path:
                    k["elsewhere"] = path
                if k.get("loose") and not k.get("files_of"):
                    k["files_of"] = name
            cats[cat].extend(parts)
        else:
            cats[cat].append(n)
    if loose[1]:
        cats["rest"].append({"n": "", "files_of": ".", "p": str(kit), "b": loose[0], "f": loose[1], "k": "rest", "loose": True})
    for name, real in home_caches():
        if w.late():
            break
        n = w.node(real, name, 1, "caches")
        if n:
            n["outside"] = True
            cats["caches"].append(n)
    kids = []
    for k, label in CATS:
        node = merge({"n": label, "cat": k, "p": str(kit), "b": 0, "f": 0, "k": k, "c": cats[k]})
        if node.get("b"):
            kids.append(node)
    root = merge({"n": "", "root": True, "p": str(kit), "b": 0, "f": 0, "k": "", "c": kids})
    root["c"] = sorted(root.get("c", []), key=lambda c: [k for k, _ in CATS].index(c.get("cat") or "rest"))   # the categories in their own order
    return {"tree": root, "workspaces": big, "partial": w.partial, "took": round(time.time() - t0, 1), "files": w.files}


def _lower():
    """The child behind everything else: niceness 19 (the idle class on Windows), and its disk reads idle where the system has such a class."""
    sys.path.insert(0, str(HERE))
    try:
        import winx
        winx.lower_priority(19)
    except Exception:  # noqa: BLE001   still measured, at the priority it has
        pass
    try:
        if sys.platform.startswith("linux") and shutil.which("ionice"):
            subprocess.run(["ionice", "-c", "3", "-p", str(os.getpid())], capture_output=True, timeout=10)
        elif sys.platform == "darwin" and shutil.which("taskpolicy"):
            subprocess.run(["taskpolicy", "-b", "-p", str(os.getpid())], capture_output=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        pass


def child_main(argv):
    kit, config_dir, out = argv[0], argv[1], Path(argv[2])
    _lower()
    d = scan_tree(kit, config_dir, float(argv[3]) if len(argv) > 3 else LIMIT)
    d["at"] = time.time()
    try:
        d["disk"] = _disk(kit)
    except OSError:
        d["disk"] = None
    out.parent.mkdir(parents=True, exist_ok=True)
    part = out.with_name(out.name + ".part")
    with open(part, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(part, out)


# ------------------------------------------------------------------------------------------------------------------ the lab's side
def _disk(path):
    u = shutil.disk_usage(path)
    return {"path": str(path), "total": u.total, "free": u.free, "used": u.used}


def _cached():
    p = cache_file()
    d = _json(p)
    return d if d.get("tree") else None


def _pid_file():
    return cache_file().with_name("storage-tree.pid")


def _orphan():
    """A measure a lab before this one started and left running (a restart of the lab does not stop it): it writes the same cache, so none starts
    beside it."""
    try:
        pid = int(_pid_file().read_text(encoding="utf-8").strip() or 0)
    except (OSError, ValueError):
        return False
    if pid <= 0 or pid == os.getpid():
        return False
    try:
        sys.path.insert(0, str(HERE))
        import winx
        return bool(winx.alive(pid)) and "storage.py" in " ".join(winx.proc_cmdline(pid) or [])
    except Exception:  # noqa: BLE001   not known: not counted as running
        return False


def _running():
    p = S["proc"]
    if p is None:
        return _orphan()
    if p.poll() is None:
        return True
    S["proc"] = None
    S["ended"] = time.time()
    if p.returncode:
        err = ""
        try:
            err = (p.stderr.read() or b"").decode("utf-8", "replace").strip().splitlines()[-1:]
            err = err[0] if err else ""
        except (OSError, ValueError, AttributeError):
            pass
        S["error"] = f"the measure stopped ({p.returncode})" + (f": {err[:300]}" if err else "")
        H["say"](f"[storage] {S['error']}")
    else:
        S["error"] = ""
    try:
        p.stderr.close()                                 # HERESY 3469: read or not, its pipe closed once it ended
    except (OSError, ValueError, AttributeError):
        pass
    return False


def _start():
    """The child started, unless one runs; the caller holds S["lock"]."""
    if _running():
        return False
    cmd = [sys.executable, str(HERE / "storage.py"), "scan", str(H["kit"]), str(H["config_dir"]), str(cache_file())]
    kw = {}
    if os.name == "nt":
        kw["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
    try:
        S["proc"] = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, cwd=str(HERE), **kw)
    except OSError as e:
        S["error"] = f"the measure could not start: {e}"
        return False
    S["started"] = time.time()
    S["error"] = ""
    try:
        _pid_file().parent.mkdir(parents=True, exist_ok=True)
        _pid_file().write_text(str(S["proc"].pid), encoding="utf-8")
    except OSError:
        pass
    return True


def _answer(d):
    out = {"tree": d.get("tree") if d else None, "at": d.get("at") if d else None, "took": d.get("took") if d else None,
           "partial": bool(d and d.get("partial")), "files": d.get("files") if d else None, "scanning": _running(),
           "started": S["started"] or None, "error": S["error"], "every": EVERY}
    try:
        out["disk"] = _disk(H["kit"])
    except OSError:
        out["disk"] = None
    return out


def tree():
    """GET /storage: the cached tree at once; a scan started when there is none or it is older than EVERY."""
    with S["lock"]:
        d = _cached()
        if (not d or time.time() - (d.get("at") or 0) > EVERY) and not _running() and time.time() - S["ended"] > AGAIN:
            _start()
        return _answer(d)


def scan():
    """GET /storage?scan=1: a scan now, unless one runs or the last ended within AGAIN (said)."""
    with S["lock"]:
        d = _cached()
        if _running():
            out = _answer(d)
            out["said"] = "already counting"
            return out
        if time.time() - max(S["ended"], (d or {}).get("at") or 0) < AGAIN:
            out = _answer(d)
            out["said"] = "counted a moment ago"
            return out
        _start()
        return _answer(d)


def watch():
    """GET /storage/watch: the outputs' size and the trash's (places.py's count), the disk outputs/ lives on, the biggest workspaces of the last
    scan; the folders' counts start in the background when they are older than places.py's ten minutes."""
    pl = H.get("places")
    rows = {}
    if pl is not None:
        try:
            rows = {r["name"]: r for r in pl.listing().get("places", [])}
        except Exception as e:  # noqa: BLE001   the watchdog says it cannot see, never «nothing here»
            return {"error": f"the folders could not be read: {e}"}
    o, t = rows.get("outputs") or {}, rows.get("trash") or {}
    real = o.get("real") or str(H["kit"] / "outputs")
    out = {"outputs": {"path": o.get("path") or str(H["kit"] / "outputs"), "real": real, "linked": bool(o.get("linked")),
                       "bytes": o.get("bytes"), "files": o.get("files"), "counted": o.get("counted"), "counting": bool(o.get("counting")),
                       "missing": bool(o.get("missing"))},
           "trash": {"bytes": t.get("bytes"), "files": t.get("files"), "counted": t.get("counted")}}
    try:
        out["disk"] = _disk(real if os.path.isdir(real) else H["kit"])
    except OSError as e:
        out["disk"] = None
        out["error"] = f"the disk could not be read: {e}"
    d = _cached()
    out["workspaces"] = (d or {}).get("workspaces") or []
    out["workspaces_at"] = (d or {}).get("at")
    out["trash_takes"] = None
    try:
        base = H["kit"] / "trash"
        out["trash_takes"] = sum(1 for day in base.iterdir() if day.is_dir() and len(day.name) == 10 and day.name[4] == "-"
                                 for x in day.iterdir() if (x / "meta.json").is_file()) if base.is_dir() else 0
    except OSError:
        pass
    return out


if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "scan":
    child_main(sys.argv[2:])
