"""HERESY 3483 (after the prototype of Fixou, fixou5576, PR #44 and discussion 43; the code is the Studio's own): Send to VirtualDJ. A take's audio is
copied into a folder VirtualDJ can read, then VirtualDJ is asked over the network (OSC over UDP) to load it on deck A, and the original it was made from
on deck B. Playback is never started. UDP gives no answer: what is known is that the commands left, never that a deck loaded.

  <export folder>/<song>/               one folder a source song, named in plain ASCII, so the OSC address stays ASCII
      <song>-original.wav               the original, copied once (a take made from nothing here is its own original)
      <song>-take-01.wav, -take-02…     the takes made from it, numbered; one take sent again keeps its number;
                                        so does a take sent alone as its Remaster: it is no original (HERESY 3584)
      ruach.json                        which take each file is

The settings live in user/virtualdj.json (virtualdj-NAME.json for a page opened with ?scope=NAME), off until turned on.

    state(user, scope) → the settings, with «ready», «why» (what is missing) and «note» (letters VirtualDJ may not read)
    put(user, scope, data, keep_off) → the state after a change; ValueError says what was wrong, and nothing is kept then
    deliver(user, scope, a, b, keep_off) → {"sent", "a", "b", "folder", "host", "port", "note"}; a and b: {"take", "title", "audio"[, "remaster"]}, b may be None
Standard library only (places.py and winx.py beside it are too)."""
import ipaddress
import json
import os
import re
import shutil
import socket
import threading
import unicodedata
import uuid
from pathlib import Path

import places
import winx

DEFAULTS = {"enabled": False, "host": "127.0.0.1", "port": 19090, "folder": "", "seen_as": ""}
INDEX = "ruach.json"
LOCK = threading.Lock()                                # one export at a time: the numbers are given under it
_SCOPE = re.compile(r"[A-Za-z0-9_-]{0,32}")
_HOST = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,252}")
_RESERVED = re.compile(r"(?:con|prn|aux|nul|com\d|lpt\d)\Z", re.I)   # no folder's name on Windows
OFF = "Send to VirtualDJ is off: turn it on in Engine → Defaults"
NO_FOLDER = "Choose the export folder for VirtualDJ in Engine → Defaults first"
FULL = "Write the folder's whole path: from / on Linux and macOS, from a drive or a share on Windows"
NOTE = ("The folder's path holds letters outside plain English ones, and VirtualDJ may not find the files there: "
        "a folder named in plain English letters is safer")


class Refused(ValueError):
    """Asked while it cannot be done (off, no folder, the folder gone): said, nothing sent."""


def _file(user, scope):
    scope = str(scope or "").strip()
    if not _SCOPE.fullmatch(scope):
        raise ValueError("bad scope")
    return Path(user) / (f"virtualdj-{scope}.json" if scope else "virtualdj.json")


def _read(path):
    try:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _write(path, d):
    tmp = path.with_name(f".{path.name}.{uuid.uuid4().hex}.part")
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, indent=1)
        winx.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


# ------------------------------------------------------------------ the settings
def _host(v):
    v = str(v or "").strip()
    try:
        return str(ipaddress.ip_address(v))
    except ValueError:
        if not _HOST.fullmatch(v):
            raise ValueError("VirtualDJ's address is a computer's name or its IP address, nothing else") from None
    return v


def _port(v):
    s = str(v).strip()
    if isinstance(v, bool) or not re.fullmatch(r"[0-9]{1,5}", s) or not 1 <= int(s) <= 65535:
        raise ValueError("The port is a number from 1 to 65535")
    return int(s)


def _path_text(s):
    """The path goes inside the command's quotes: a quote or a control character would break out of them."""
    if any(c == '"' or unicodedata.category(c) in ("Cc", "Cf", "Cs", "Zl", "Zp") for c in s):
        raise ValueError("The folder's path cannot hold quotes or invisible characters")
    return s


def _folder(v, keep_off=()):
    try:
        s = places.norm(v)                               # a full path of this system, ~ opened
    except ValueError:
        raise ValueError(FULL) from None
    s = _path_text(s)
    if not s:
        return ""
    if not os.path.isdir(s):
        raise Refused(f"The export folder is not there: {s}")
    here = Path(s).resolve()
    for own in keep_off:
        own = Path(own).resolve()
        if here == own or own in here.parents:
            raise ValueError("The export folder must stand outside the Studio's own folders")
    return s


def _seen(v):
    return _path_text(str(v or "").strip().strip('"').strip())


def load(user, scope=""):
    d, out = _read(_file(user, scope)), dict(DEFAULTS)
    out["enabled"] = d.get("enabled") is True
    for k, clean in (("host", _host), ("port", _port), ("folder", lambda v: _path_text(str(v))), ("seen_as", _seen)):
        if d.get(k):
            try:
                out[k] = clean(d[k])
            except ValueError:
                pass                                     # a value broken by hand: the default stands
    return out


def state(user, scope=""):
    c = load(user, scope)
    why = NO_FOLDER if not c["folder"] else "" if os.path.isdir(c["folder"]) else f"The export folder is not there: {c['folder']}"
    seen = c["seen_as"] or c["folder"]
    return dict(c, ready=not why, why=why, note="" if seen.isascii() else NOTE)


def put(user, scope, data, keep_off=()):
    if not isinstance(data, dict):
        raise ValueError("send the settings as JSON")
    c, f = load(user, scope), _file(user, scope)
    if "enabled" in data:
        if not isinstance(data["enabled"], bool):
            raise ValueError("enabled is true or false")
        c["enabled"] = data["enabled"]
    if "host" in data:
        c["host"] = _host(data["host"] or DEFAULTS["host"])
    if "port" in data:
        c["port"] = _port(DEFAULTS["port"] if data["port"] in ("", None) else data["port"])
    if "folder" in data:
        c["folder"] = _folder(data["folder"], keep_off)
    if "seen_as" in data:
        c["seen_as"] = _seen(data["seen_as"])
    f.parent.mkdir(parents=True, exist_ok=True)
    _write(f, c)
    return state(user, scope)


# ------------------------------------------------------------------ the export
def _slug(s):
    s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^A-Za-z0-9]+", "-", s).strip("-")[:60].strip("-")


def plain(title, take=""):
    """A song's folder name in ASCII letters, digits and dashes: its title's own; a title in other letters gives way to the take's name."""
    s = _slug(title)
    if not s or not (re.search(r"[A-Za-z]", s) or str(title).isascii()):
        s = _slug(take) or "song"
    return "song-" + s if _RESERVED.match(s) else s


def _song_folder(root, take, title):
    """The folder of that source song: the one whose ruach.json names it, else a new one. A link in the export folder is never followed."""
    for d in sorted(root.iterdir()):
        if not d.is_symlink() and d.is_dir() and _read(d / INDEX).get("source") == take:
            return d
    base, n = plain(title, take), 1
    while True:
        d = root / (base if n == 1 else f"{base}-{n}")
        try:
            d.mkdir()
            return d
        except FileExistsError:
            n += 1


def _copy(src, dst, kept):
    """src as dst, whole or not at all; one already there from the same bytes stays. → what the index keeps of it."""
    st = src.stat()
    now = {"size": st.st_size, "mtime": st.st_mtime_ns}
    if kept.get("size") == now["size"] and kept.get("mtime") == now["mtime"] and not dst.is_symlink() and dst.is_file() and dst.stat().st_size == st.st_size:
        return now
    tmp = dst.with_name(f".{uuid.uuid4().hex}.part")
    try:
        shutil.copyfile(src, tmp)
        winx.replace(tmp, dst)                           # a link standing under that name is replaced, never written through
    finally:
        tmp.unlink(missing_ok=True)
    return now


def export(root, a, b=None):
    """The files of one sending: → (the song's folder's name, deck A's file name, deck B's or "")."""
    root, src = Path(root), b or a
    with LOCK:
        d = _song_folder(root, src["take"], src["title"])
        ix = _read(d / INDEX)
        ix["source"] = src["take"]
        takes = ix["takes"] = {k: v for k, v in (ix.get("takes") if isinstance(ix.get("takes"), dict) else {}).items()
                               if isinstance(v, dict) and type(v.get("n")) is int and v["n"] > 0}
        original = f"{d.name}-original{Path(src['audio']).suffix.lower()}"
        numbered = b or a.get("remaster")                # HERESY 3584: a Remaster never takes the original's file
        if not a.get("remaster") or b:
            ix["original"] = _copy(Path(src["audio"]), d / original, ix.get("original") if isinstance(ix.get("original"), dict) else {})
        name = original
        if numbered:
            kept = takes.get(a["take"]) or {}
            on_disk = [int(m.group(1)) for f in d.iterdir() if (m := re.search(r"-take-(\d+)\.\w+\Z", f.name))]
            n = kept.get("n") or max(on_disk + [t["n"] for t in takes.values()], default=0) + 1
            name = f"{d.name}-take-{n:02d}{Path(a['audio']).suffix.lower()}"
            takes[a["take"]] = dict(_copy(Path(a["audio"]), d / name, kept), n=n)
        _write(d / INDEX, ix)
        return d.name, name, original if b else ""


# ------------------------------------------------------------------ the commands
def seen_path(base, *names):
    """The file as VirtualDJ opens it: the separator of the base written (a share or a drive of Windows: «\\»)."""
    sep = "\\" if "\\" in base or re.match(r"[A-Za-z]:", base) else "/"
    return base.rstrip("\\/") + sep + sep.join(names)


def packet(deck, path):
    """One OSC message of no arguments: the address closed by one to four zeros up to a multiple of four, then the empty type tag «,»."""
    address = f'/vdj/deck/{int(deck)}/load/"{_path_text(path)}"'.encode("utf-8")
    return address + bytes(4 - len(address) % 4) + b",\0\0\0"


def _send(host, port, packets):
    try:
        # HERESY 3497: a name's IPv4 address first: a packet to an IPv6 one nobody listens at is lost without a word
        found = socket.getaddrinfo(host, port, type=socket.SOCK_DGRAM)
        family, _, _, _, at = next((f for f in found if f[0] == socket.AF_INET), found[0])
    except (OSError, UnicodeError):
        raise Refused(f"No computer answers to this name or address: {host}") from None
    try:
        with socket.socket(family, socket.SOCK_DGRAM) as s:
            for p in packets:
                s.sendto(p, at)
    except OSError as e:
        raise Refused(f"The commands did not leave this computer: {winx.said(e)}") from None


def deliver(user, scope, a, b=None, keep_off=()):
    c = load(user, scope)
    if not c["enabled"]:
        raise Refused(OFF)
    if not c["folder"]:
        raise Refused(NO_FOLDER)
    if b and a["take"] == b["take"]:
        raise Refused("Deck A and deck B are the same take")
    root = _folder(c["folder"], keep_off)                # asked again: a drive may be unplugged, a folder moved
    try:
        song, one, two = export(root, a, b)
    except OSError as e:
        raise Refused(f"The files were not written to the export folder: {winx.said(e)}") from None
    base = c["seen_as"] or root
    packets = [packet(1, seen_path(base, song, one))] + ([packet(2, seen_path(base, song, two))] if two else [])
    _send(c["host"], c["port"], packets)
    return {"sent": len(packets), "a": one, "b": two, "folder": song, "host": c["host"], "port": c["port"], "note": "" if base.isascii() else NOTE}
