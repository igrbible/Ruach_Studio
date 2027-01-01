"""HERESY 3519 · the Radio, the lab's side (heresy: radio/DESIGN.md): the station's settings, what plays next, the stand-ins, the owner's key, and the
routes of the room, /radio/… on the lab (the Studio's page reaches them at /lab/radio/…) and /api/radio/… on the room's own port (radio_room.py).

The lab only writes orders and reads state. The sound is a system service of its own, ruach-radio.service (radio_keeper.py: an air a channel, the tower,
the feed): the lab may restart or die at any moment and nothing of the air changes. Between them stand files in user/radio/ and an air's loopback port.

    GET  /radio/state · /events (SSE, the room's port)         all the room shows · as it changes
    GET  /radio/pair · POST /radio/pair {code}                   the six digits, on this machine only · the key for this device
    GET  /radio/switch · POST {on}                                 the room and the Librarian's headphones: off as shipped (Engine → Defaults)
    GET  /radio/songs?c= · ?want=gem,fire&styles= · ?newest=1      a channel's songs with their classes · a count before a channel is made · the owner's latest
    GET  /radio/names?c=                                           the songs that go out under a working name, and what their own words would call them
    GET  /radio/lists · /wave?take= · /numbers?c=&days=            workspaces and albums to choose from · a song's shape · the days in numbers
    GET  /radio/station · POST {fields}                          what is common: name, limits, stream, page, «start with the Studio»
    GET  /radio/channel?c= · POST {op: make|set|remove|order, c, fields}
    POST /radio/air {c or "all", on, now}                        on and off: at the song's end, or at once; {c, again}: a newer edition at a joint
    GET  /radio/plan?c= · POST /radio/plan {c, op: add|move|drop|skip|next|again, …}
    GET  /radio/takes · POST /radio/tag {takes, channel or "all", to: "in"|"out"|null}     the Librarian's headphones
    POST /radio/take {name, op: never|love|jingle|interlude|reserve|air_title|rights|vouch, …}      rights, vouch: {names, on, sure}
    GET  /radio/hear?take= · &next=[&c=&before=&after=]            the owner's ear before the air: a take's own sound (Range) · its joint with the next one, a WAV
    GET  /radio/look?take=&c=                                      where a hurried ear jumps in a take, its length on the air, the piece it gives as an interlude
    GET  /radio/ready?c=&url= · GET, POST /radio/logo {image}      is a channel ready for the registers (radio_found.py) · the station's picture
    GET  /radio/tray?c= · POST /radio/ear {c, takes, op: approved|rejected|back, why, next, trash, sure}      the new songs that wait for his ear
    GET  /radio/songs?find=                                        the whole Library by a word of the title, each with whether it may go out
    POST /radio/send {c, url, mount, user, password, kbps, artist, on, sure} · POST /radio/send/test {c}      this channel to another station too
    GET  /radio/why?take=&c= · GET /radio/log?c=&day=&csv=1 · GET /radio/stats?c=
    GET  /radio/chain · POST /radio/chain {c, chain, gateway, …}
    GET  /radio/nginx?domain=&where= · /edge.tar.gz?domain= · POST /radio/feed {url, on, token|new} · POST /radio/feed/test · GET /radio/reach?url=
    GET  /radio/dj?c= · POST /radio/dj {c, op: hear|strike, id} · GET /radio/dj/ear?c=      the host: his settings and what he said (radio_dj.py) · one link for the owner's ear
    GET  /radio/monitor.mp3?c= (the room's port)   POST /radio/author · /live · /mic: later stages, 501
What reaches the public, and what is starred in DESIGN §12, wants the owner's key (Keys below). A page opened with ?scope=NAME has a station of its own in
user/radio-NAME/, on other ports, that is never fed to a server."""
import collections
import csv
import errno
import hashlib
import hmac
import io
import ipaddress
import json
import os
import re
import secrets
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

import failwords
import byte_ranges
import collection
import playback_marks
import radio_count
import radio_dj
import radio_keeper as rk
import radio_ear
import radio_found
import radio_nginx
import radio_ports
import radio_prep as rp
import radio_rota as rr
import radio_tower as tw

HERE = Path(__file__).resolve().parent
UNIT = "ruach-radio.service"
CHANNELS_MAX = 8                                                 # Viktor 26.12.2026: «not three as a limit; up to eight»
AHEAD_MIN, AHEAD_ITEMS = 90, 12
FULL_BYTES = 8 << 20                                             # so little room left on the disk is none
STANDINS = 12
SONG_S = 20                                                      # a take that sounds shorter than this is no song of the line: a jingle or an interlude, by the owner's hand
LOG_DAYS = 45                                                    # so many days of a channel's log are held in memory (some 40 MB); older ones are read when they are asked for
MARKS = {"gem": "gems", "fire": "fire"}
STATION = {"format": rp.FORMAT, "name": "", "order": [], "autostart": False, "archived": False,
           "limits": {"new_per_hour": 2, "money_day": 0, "disk_gb": 50, "seats": "auto", "wishes_day": 6},
           "author": {"on": False, "admit": "mine", "llm": "own", "hours": None},
           "stream": {"port": 8000, "bind": "local", "mp3": 128, "mp3_192": False, "seats": 100, "upload_mbit": None, "proxy": "", "origins": [],
                      "feed": {"on": False, "url": "", "plain": False}},
           "page": {"theme": "night", "credit": True, "ai_line": True, "words": False, "style": False, "upcoming": True, "fish": False, "hearts": True, "wishes": False,
                    "contact": "", "schedule": "", "listed": "",
                    "count": "three", "counter": None, "donate": {"on": False, "url": "", "words": ""}},
           "rights": [], "vouched": {}, "own_voices": [], "titles": {}, "jingles": {}, "interludes": {}, "model": "YuE2-RS-FTW-4.6B"}
CHANNEL = {"format": rp.FORMAT, "id": "", "name": "", "line": "", "genre": "", "colour": "gold", "idea": "", "admit": "own", "interlude": {"every": rr.EVERY},
           "send": {"on": False, "url": "", "mount": "", "user": "source", "kbps": 192, "artist": ""}, "character": "", "languages": {}, "styles": [], "never_words": [],
           "workspace": "", "sources": [{"kind": "tagged"}, {"kind": "marks", "want": ["gem", "fire", "star", "like"], "styles": []}],
           "clock": {"default": list(rr.CLOCK), "parts": []}, "rules": dict(rr.RULES), "new": dict(rr.NEW),
           "sing": {"model": "", "decoder": "", "voice": {"sung": 80, "instrumental": 20}, "way": "score", "score": None, "score_again": 2, "preset": "",
                    "length": [120, 240], "takes": 1, "loras": []},
           "dj": dict(radio_dj.DEFAULTS), "fish": False, "registers": {},
           "sound": {"lufs": -16, "chain": "off", "gateway": {"character": "tape"}}, "reserve": {"takes": [], "want": STANDINS}}
ADMIT = ("own", "new", "none")                                      # who waits for the owner's ear: what the station made by itself; every song new to the channel; nobody
RESERVED = {"tower", "feed", "keeper", "orders", "token", "log", "public", "events", "cover", "healthz", "status", "channels", "index", "page", "theme"}      # a beat's file or the tower's own address: no channel's name
COLOURS = ("gold", "red", "blue", "green", "violet", "teal", "rose", "amber")


class Need(Exception):
    """the owner's key is wanted"""


class Later(Exception):
    """a later stage's"""


def said(e):
    try:
        import winx
        return winx.said(e)
    except ImportError:
        return str(e)


# ------------------------------------------------------------------ what the settings may hold
def _s(v, most, what="text"):
    if not isinstance(v, str):
        raise ValueError(f"{what} is words")
    return tw.text(v, most)


def _long(v, most):
    if not isinstance(v, str) or len(v) > most:
        raise ValueError(f"a text of {most} characters at most")
    return v.replace("\r", "").replace("\0", "")


def _n(v, lo, hi, what="a number", whole=False):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not lo <= v <= hi:
        raise ValueError(f"{what} is between {lo:g} and {hi:g}")
    return int(v) if whole else v


def _b(v):
    if not isinstance(v, bool):
        raise ValueError("yes or no is wanted")
    return v


def _words(v, n=60, most=60):
    if not isinstance(v, list) or len(v) > n:
        raise ValueError(f"a list of {n} words at most")
    return [x for x in (_s(x, most) for x in v) if x]


def _hm(v):
    if not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", str(v)):
        raise ValueError("an hour is written 22:00")
    return str(v)


def _clock(v):
    got = rr.clean_clock(v)
    if not got or len(got) != len(v):
        raise ValueError("a clock is a list of " + ", ".join(rr.CLASSES + rr.SHORT + ("link",)) + ", a song among them")
    return got


def alone(st):
    """whether this computer alone hears the station"""
    s = st["stream"]
    return s["bind"] == "local" and not s.get("proxy") and not (s.get("feed") or {}).get("on")


def merge_station(st, d):
    st = json.loads(json.dumps(st))
    for k, v in d.items():
        if k == "name":
            st["name"] = _s(v, 80)
        elif k in ("autostart", "archived"):
            st[k] = _b(v)
        elif k == "own_voices":
            st[k] = _words(v, 20, 120)
        elif k == "limits":
            for x, y in v.items():
                st["limits"][x] = y if x == "seats" and y == "auto" else _n(y, 0, {"new_per_hour": 20, "money_day": 1000, "disk_gb": 100000, "seats": 20000, "wishes_day": 100}[x], x)
        elif k == "stream":
            for x, y in v.items():
                if x == "port":
                    st["stream"]["port"] = _n(y, 1024, 65535, "the port", True)
                    # HERESY 3574: the Studio's own by their settings too, the Writer's model among them
                    if st["stream"]["port"] in {7777, 7443, 7780, 7781, 7790, 41870} | {int(os.environ[k]) for k in ("YUE2CPP_PORT", "RUACH_TLS_PORT", "RUACH_RADIO_PORT", "RUACH_WRITER_PORT", "LAB_PORT") if os.environ.get(k, "").isdigit()}:
                        raise ValueError("this port is the Studio's own")
                elif x == "bind":
                    if y not in ("local", "network", "everybody"):
                        raise ValueError("who may listen: local, network or everybody")
                    if y == "everybody" and not wallable():
                        raise ValueError("this system cannot wall the radio in, so it is not opened to everybody from here: the owner's server (the edge) is the way")
                    st["stream"]["bind"] = y
                elif x == "mp3_192":
                    st["stream"][x] = _b(y)
                elif x == "seats":
                    st["stream"][x] = _n(y, 1, 20000, "listeners at once", True)
                elif x == "upload_mbit":
                    had, st["stream"][x] = st["stream"][x], None if y is None else _n(y, 0.1, 100000, "the line's upload")
                    if y is not None:
                        st["stream"]["seats"] = max(1, int(0.7 * y * 1000 / (128 * 1.05)))
                    elif had is not None:                          # what was counted from it goes with it (HERESY 3575): a line of 3720 left 2604 seats behind
                        st["stream"]["seats"] = STATION["stream"]["seats"]
                elif x == "proxy":
                    st["stream"][x] = str(ipaddress.ip_address(y)) if y else ""
                elif x == "origins":
                    if not isinstance(y, list) or any(not re.fullmatch(r"https?://[A-Za-z0-9.-]+(?::\d+)?", str(o)) for o in y):
                        raise ValueError("a site is written https://example.org")
                    st["stream"][x] = y[:10]
                else:
                    raise ValueError(f"unknown field stream.{x}")
        elif k == "page":
            for x, y in v.items():
                if x == "theme":
                    if y not in ("night", "day"):
                        raise ValueError("night or day")
                    st["page"][x] = y
                elif x in ("credit", "ai_line", "words", "style", "upcoming", "fish", "hearts"):
                    st["page"][x] = _b(y)
                elif x == "contact":
                    st["page"][x] = _s(y, 200)
                    if st["page"][x] and not tw.contact(st["page"][x]):
                        raise ValueError("a contact is a mail address or a page: name@example.org or https://example.org")
                elif x == "schedule":
                    st["page"][x] = tw.lines(_long(y, 2000), 1000)
                elif x == "count":
                    if y not in tw.COUNTS:
                        raise ValueError("how many listen is told from three up, always or never")
                    st["page"][x] = y
                elif x == "counter":                               # HERESY 3583: the snippet as the service gives it; what is kept of it are fields
                    st["page"][x] = radio_count.parse(y, alone(st)) if y else None
                elif x == "listed":
                    if y not in ("", "yes", "leave"):
                        raise ValueError("what the stream says to registers: nothing, yes or leave")
                    st["page"][x] = y
                elif x == "donate":
                    don = dict(st["page"]["donate"], **{a: b for a, b in y.items() if a in ("on", "url", "words")})
                    don = {"on": _b(don["on"]), "url": _s(don["url"], 500), "words": _s(don["words"], 80)}
                    if don["on"] and not tw.clean_station({"donate": don})["donate"]:
                        raise ValueError("a donation's address begins with https://")
                    st["page"][x] = don
                else:
                    raise ValueError(f"unknown field page.{x}")
        elif k == "author":
            for x, y in v.items():
                if x == "on" and y:
                    raise Later()
                if x == "admit" and y not in ("mine", "checks"):
                    raise ValueError("mine or checks")
                if x not in st["author"]:
                    raise ValueError(f"unknown field author.{x}")
                st["author"][x] = y
        else:
            raise ValueError(f"unknown field {k}")
    return st


def merge_channel(c, d):
    import digital_gate
    c = json.loads(json.dumps(c))
    for k, v in d.items():
        if k in ("name", "line", "genre", "workspace"):
            c[k] = _s(v, {"name": 60, "line": 140, "genre": 100, "workspace": 56}[k])
            if k == "name" and not c[k]:
                raise ValueError("a channel has a name")
            if k == "workspace" and "/" in c[k]:
                raise ValueError("a workspace's name holds no /")
        elif k == "colour":
            if v not in COLOURS and not re.fullmatch(r"#[0-9a-fA-F]{6}", str(v)):
                raise ValueError("a colour is one of " + ", ".join(COLOURS) + " or #rrggbb")
            c[k] = v
        elif k == "admit":
            if v not in ADMIT:
                raise ValueError("whose songs wait for the ear: own, new or none")
            c[k] = v
        elif k == "registers":                             # to whom the owner wrote himself, and when: {"streema": "2026-12-27"}
            c[k] = {a: b for a, b in {**c.get(k, {}), **v}.items() if re.fullmatch(r"[a-z-]{2,30}", str(a)) and re.fullmatch(r"\d{4}-\d\d-\d\d", str(b))}
        elif k == "interlude":
            c[k] = dict(c[k], every=_n(v["every"], 0, 50, "the songs of a block", True))
        elif k == "send":
            raise ValueError("another station is /radio/send: it is asked twice")
        elif k in ("idea", "character"):
            c[k] = _long(v, 4000)
        elif k in ("styles", "never_words"):
            c[k] = _words(v)
        elif k == "languages":
            c[k] = {_s(a, 12): _n(b, 0, 100) for a, b in list(v.items())[:30]}
        elif k == "sources":
            if not isinstance(v, list) or len(v) > 40:
                raise ValueError("sources is a list")
            out = []
            for s in v:
                kind = s.get("kind")
                if kind in ("tagged", "own"):
                    out.append({"kind": kind})
                elif kind == "marks":
                    want = [w for w in s.get("want") or [] if w in ("gem", "fire", "star", "like")]
                    out.append({"kind": "marks", "want": want, "styles": _words(s.get("styles") or [])})
                elif kind == "album":
                    out.append({"kind": "album", "id": _s(s.get("id"), 120)})
                elif kind == "workspace":
                    out.append({"kind": "workspace", "name": _s(s.get("name"), 200)})
                else:
                    raise ValueError("a source is tagged, marks, album, workspace or own")
            c[k] = out
        elif k == "clock":
            cl = {"default": _clock(v["default"]) if "default" in v else c["clock"]["default"], "parts": c["clock"].get("parts") or []}
            if "parts" in v:
                cl["parts"] = [{"from": _hm(p["from"]), "to": _hm(p["to"]),
                                "days": p.get("days", "all") if p.get("days", "all") in ("all", "weekend", "weekdays") else [int(_n(x, 0, 6)) for x in p["days"]],
                                "idea": _long(p.get("idea") or "", 1000), "clock": _clock(p["clock"]) if p.get("clock") else []} for p in v["parts"][:12]]
            c[k] = cl
        elif k == "rules":
            hi = {"title_gap_min": 1440, "hit_gap_min": 1440, "family_gap_min": 1440, "voice_run_max": 50, "energy_step": 5, "silence_s": 10}
            c[k] = dict(c[k], **{a: _n(b, 3 if a == "silence_s" else 0, hi[a], a) for a, b in v.items()})
        elif k == "new":
            c[k] = dict(c[k], **{a: _n(b, 1, {"airings": 50, "days": 60}[a], a) for a, b in v.items()})
        elif k == "sing":                                  # stage 2 reads it; the fields stand from the first day
            for a, b in v.items():
                if a not in CHANNEL["sing"]:
                    raise ValueError(f"unknown field sing.{a}")
                c["sing"][a] = b
            if len(json.dumps(c["sing"])) > 40000 or c["sing"]["way"] not in ("score", "melody", "direct"):
                raise ValueError("the way is score, melody or direct")
        elif k == "dj":
            c[k] = radio_dj.Hosts.set(c[k], v)
        elif k == "sound":
            s = dict(c[k])
            for a, b in v.items():
                if a == "lufs":
                    s[a] = _n(b, -24, -14, "the loudness")
                elif a == "chain":
                    if b == "hardware":
                        raise Later()
                    if b not in ("off", "gateway"):
                        raise ValueError("the chain is off or gateway")
                    s[a] = b
                elif a == "gateway":
                    digital_gate.settings({x: y for x, y in b.items() if x not in ("match_db", "load")})
                    s[a] = dict(b)
                else:
                    raise ValueError(f"unknown field sound.{a}")
            c[k] = s
        elif k == "reserve":
            c[k] = dict(c[k], **({"want": _n(v["want"], 1, 48, "stand-ins", True)} if "want" in v else {}))
        else:
            raise ValueError(f"unknown field {k}")
    return c


def wallable():
    """whether this system's kernel can shut the tower in: Landlock with its network part"""
    if not sys.platform.startswith("linux"):
        return False
    try:
        import ctypes
        return ctypes.CDLL(None).syscall(444, None, ctypes.c_size_t(0), ctypes.c_uint32(1)) >= 4
    except (OSError, AttributeError):
        return False


def heard(ch, ear, take, src, tag):
    """whether a song that came to a channel by a mark or a list may go out before the owner's ear: "" yes, "ear" it waits, "rejected" he put it away. What
    he put on by the headphones he heard already"""
    x = (ear.get("takes") or {}).get(take)
    if x:
        return "" if x.get("ok") is True else "rejected"
    if tag == "in" or ch.get("admit") == "none":
        return ""
    if ch.get("admit") == "new":
        return "" if take in ear["known"] else "ear"
    return "ear" if src and set(src) <= {"own"} else ""


# ------------------------------------------------------------------ the owner's key
def own_address(addr, kept={}):  # noqa: B006   an address of this very machine is this machine
    if addr in kept and time.monotonic() - kept[addr][1] < 60:
        return kept[addr][0]
    try:
        a = ipaddress.ip_address(addr.split("%")[0])
        a = (a.ipv4_mapped or a) if a.version == 6 else a
        ok = a.is_loopback
        if not ok:
            with socket.socket(socket.AF_INET if a.version == 4 else socket.AF_INET6, socket.SOCK_DGRAM) as s:
                s.bind((str(a), 0))
                ok = True
    except (OSError, ValueError):
        ok = False
    if len(kept) > 500:
        kept.clear()
    kept[addr] = (ok, time.monotonic())
    return ok


def home_address():
    """this machine as the others at home reach it: the address a line outwards would leave from. No line is made; "" with no network"""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("192.0.2.1", 9))
            return s.getsockname()[0]
    except OSError:
        return ""


class Keys:
    """Looking is as the Studio's access is; what reaches the public wants the owner's key: a device gets it once, by six digits shown on the Studio's own
    machine. Only a hash of a device's key is kept."""
    COOKIE = "ruach_radio"
    TTL, TRIES = 300, 5

    def __init__(self, root):
        self.p, self.lock = Path(root) / "devices.json", threading.Lock()
        self.code, self.until, self.tries, self.rest = "", 0.0, 0, 0.0

    def show(self):
        with self.lock:
            if not self.code or time.monotonic() > self.until or self.tries >= self.TRIES:
                self.code, self.until, self.tries = f"{secrets.randbelow(10 ** 6):06d}", time.monotonic() + self.TTL, 0
                tw.log_line(f"[lab] the Radio's six digits for a new device: {self.code} (five minutes)")
            return {"code": self.code, "seconds": round(self.until - time.monotonic())}

    def pair(self, code, name):
        with self.lock:
            now = time.monotonic()                                      # a clock set back lengthens neither the digits' life nor the wait
            if now < self.rest:
                raise ValueError(f"wait {self.rest - now:.0f} s before the next try")
            good = bool(self.code) and now < self.until and self.tries < self.TRIES and hmac.compare_digest(str(code or "").strip().encode(), self.code.encode())
            if not good:
                self.tries += 1
                self.rest = now + 2
                if self.tries >= self.TRIES:
                    self.code, self.rest = "", now + 60
                raise ValueError("these are not the six digits the Studio's own machine shows now")
            self.code = ""
            key = secrets.token_urlsafe(32)
            j = rp.get_json(self.p)
            rows = [d for d in j.get("devices") or [] if isinstance(d, dict)][-49:]
            rows.append({"key": hashlib.sha256(key.encode()).hexdigest(), "name": tw.text(name, 60), "at": round(time.time())})
            rp.put_json(self.p, {"devices": rows}, 0o600)
            return key

    def knows(self, key):
        if not key or len(str(key)) > 200:
            return False
        h = hashlib.sha256(str(key).encode()).hexdigest()
        return any(hmac.compare_digest(str(d.get("key")), h) for d in rp.get_json(self.p).get("devices") or [])

    def forget_all(self):
        self.p.unlink(missing_ok=True)

    def given(self, headers, body):
        m = re.search(r"(?:^|;\s*)" + self.COOKIE + r"=([A-Za-z0-9_-]{20,100})", headers.get("Cookie") or "")
        return (m.group(1) if m else "") or headers.get("X-Radio-Key") or (body.get("key") if isinstance(body, dict) else "") or ""


# ------------------------------------------------------------------ the station
class Station:
    def __init__(self, kit, outputs, config, scope=""):
        self.kit, self.outputs, self.config, self.scope = Path(kit), Path(outputs), config, scope
        given = os.environ.get("RUACH_RADIO_DIR")
        self.root = Path(given) if given and not scope else self.config() / ("radio" + (f"-{scope}" if scope else ""))
        self.lock = threading.RLock()
        self.keys = Keys(self.root)
        self.picks = {}
        self.boot = rk.boot_id()
        self.infos, self.logs, self.stats_, self.pools, self.log_lock = {}, {}, {}, {}, threading.Lock()
        self.prep_bad, self.prep_want, self.prep_work, self.prep_now = {}, collections.OrderedDict(), set(), None
        self.gate_, self.gate_sig = None, None
        self.threads, self.wake, self.rev = False, threading.Event(), 0
        self.drawn, self.flat = threading.Event(), set()             # songs in a line whose shape is not drawn yet; those that give none (HERESY 3586)
        self.jumps, self.asked = {}, {}
        self.busy, self.told = {}, collections.deque(maxlen=60)
        self.dj = radio_dj.Hosts(self)

    # -- the switch (Engine → Defaults → Broadcaster): the button in the bar of rooms, the headphones, the room's port. What is on the air is not its business
    def shown(self):
        j = rp.get_json(self.root / "switch.json")
        return j["on"] is True if "on" in j else self.here()              # a station made before the switch keeps its room

    def switch(self, on):
        rp.put_json(self.root / "switch.json", {"on": _b(on)}, 0o600)
        self.changed()
        import radio_room
        if not self.scope:
            radio_room.start(self.kit) if on else radio_room.stop()
        if on and self.ids():
            self.busy["reserve_now"] = True
            self.start_threads()
        return 200, {"on": on, "port": radio_room.port()}

    def awake(self):
        """off, and with nothing on the air, the station plans, measures and copies nothing (HERESY 3546)"""
        return self.shown() or bool(self.orders().get("on"))

    # -- files
    def here(self):
        return (self.root / "station.json").is_file()

    def station(self):
        j = rp.get_json(self.root / "station.json")
        st = json.loads(json.dumps(STATION))
        if self.scope:
            st["stream"]["port"] = 8100
        for k, v in j.items():
            st[k] = dict(st[k], **v) if isinstance(st.get(k), dict) and isinstance(v, dict) else v
        st["page"]["donate"] = dict(STATION["page"]["donate"], **(st["page"].get("donate") or {}))
        st["stream"]["feed"] = dict(STATION["stream"]["feed"], **(st["stream"].get("feed") or {}))
        return st

    def save_station(self, st):
        rp.put_json(self.root / "station.json", st, 0o600)
        self.changed()

    def ids(self):
        d = self.root / "channels"
        got = [p.name for p in d.iterdir() if rp.CHANNEL_ID.fullmatch(p.name) and (p / "channel.json").is_file()] if d.is_dir() else []
        order = self.station()["order"]
        return sorted(got, key=lambda c: (order.index(c) if c in order else 99, c))

    def cdir(self, c):
        if not rp.CHANNEL_ID.fullmatch(str(c or "")):
            raise ValueError("a channel's id is small letters, digits and -")
        return self.root / "channels" / c

    def channel(self, c):
        p = self.cdir(c) / "channel.json"
        j = rp.get_json(p)
        if not j:
            raise FileNotFoundError(f"there is no channel {c}")
        out = json.loads(json.dumps(CHANNEL))
        for k, v in j.items():
            out[k] = dict(out[k], **v) if isinstance(out.get(k), dict) and isinstance(v, dict) and k not in ("languages",) else v
        out["id"] = c
        return out

    def save_channel(self, ch):
        rp.put_json(self.cdir(ch["id"]) / "channel.json", ch, 0o600)
        self.changed()

    def changed(self):
        self.rev += 1
        self.wake.set()

    def tell(self, words, **k):
        self.told.append(dict(k, at=round(time.time(), 1), say=words))

    # -- the takes
    def marks(self):
        return collection.load(self.config())

    def gate(self, marks=None):
        st = self.station()
        marks = marks if marks is not None else self.marks()
        sig = json.dumps([st["rights"], st["vouched"], st["own_voices"], st["titles"], st["archived"], rp._mtime(self.kit / "heresy" / "MISC" / "private-terms.txt")], sort_keys=True)
        if self.gate_ is None or sig != self.gate_sig:
            self.gate_ = rp.Gate(self.kit, self.outputs, None, rights=st["rights"], own_voices=st["own_voices"], titles=st["titles"], archived_ok=st["archived"], vouched=st["vouched"])
            self.gate_sig = sig
        if self.gate_.marks is not marks:                       # eight channels in a row over the same marks: read once
            self.gate_.set_marks(marks)
        return self.gate_

    def info(self, take):
        """what the rota wants to know of a take, kept while its files stay the same"""
        d = self.outputs / take
        stamp = (rp._mtime(d / "meta.json"), rp._mtime(d / "request.json"))
        hit = self.infos.get(take)
        if hit and hit[0] == stamp:
            return hit[1]
        meta, req = rp.get_json(d / "meta.json"), rp.get_json(d / "request.json")
        w = rp.words_of(req)
        fam = rp.family_key(req, take)
        if fam.startswith("t") and req.get("parent"):
            fam = "t" + str(req["parent"])
        reader = req.get("reader") if isinstance(req.get("reader"), dict) else {}
        said_, mood = rp.style_words(req.get("style"), w["inst"])
        out = {"created": meta.get("created") or 0, "fish": "fish audio" in f"{reader.get('credit')} {reader.get('engine_label')}".lower(), "family": fam, "voice": w["voice"], "styles": w["tags"], "style": str(req.get("style") or "").lower(), "wrote": str(req.get("style") or "")[:8000], "with": rp.read_names({k: v for k, v in req.items() if k not in ("backbone", "model")})[0],
               "bpm": w["bpm"], "said": said_, "mood": mood, "model": rp.public_model(meta.get("model"), self.kit), "craft": rp.craft(meta, req), "title": str(meta.get("title") or take), "lyrics": re.sub(r"(?m)^\s*\[[^\]]*\]\s*\n?", "", str(req.get("lyrics") or "")).strip(),
               "seconds": meta.get("seconds"), "cover": any((d / f).is_file() for f in ("artwork.jpg", "artwork.png", "artwork.webp"))}
        self.infos[take] = (stamp, out)
        return out

    def working(self, take, title):
        """whether a song goes out under a working name its owner did not choose for the air (HERESY 3565)"""
        i = self.info(take)
        if (self.gate_.titles.get(take) or {}).get("air_title"):
            return False
        if i.get("asked") != title:
            i.update(asked=title, working=rp.working_name(i["title"], title, i["lyrics"]))
        return i["working"]

    def names(self, c):
        """the songs of a channel that go out under a working name, each with what its own words would call it. Nothing is renamed from here"""
        ch, gate = self.channel(c), self.gate()
        rows = []
        for r in self.rows(ch)[0]:
            if r["kind"] != "song" or not self.working(r["take"], r["title"]):
                continue
            req = rp.get_json(self.outputs / r["take"] / "request.json")
            i = self.info(r["take"])
            rows.append({"take": r["take"], "title": r["title"], "cover": i["cover"], "seconds": round(r["seconds"]), "marks": r["marks"], "created": i["created"],
                         "names": [{"name": n, "from": how} for n, how in rp.names_of(req.get("lyrics")) if gate.private is None or not gate.private.search(n)][:3]})
        return {"rows": sorted(rows, key=lambda r: (r["title"].lower(), -(r["created"] or 0)))}

    def timing(self, take):
        """where the lab keeps a take's measured words (lab.py: cache/TAKE.timing.json): only when it is there; no measure is ordered"""
        p = self.kit / "lab" / "cache" / f"{take}.timing.json"
        return str(p) if p.is_file() else None

    def candidates(self, ch, marks):
        """{take: the sources it came by} of the channel, before the gate; a take marked «out» is not among them"""
        radio, got = marks.get("radio") or {}, collections.defaultdict(set)
        tags = {t: (v or {}).get(ch["id"]) for t, v in radio.items() if isinstance(v, dict)}
        for s in ch["sources"]:
            k = s.get("kind")
            if k == "tagged":
                for t, v in tags.items():
                    if v == "in":
                        got[t].add("tagged")
            elif k == "marks":
                sets = {"gem": marks.get("gems") or [], "fire": marks.get("fire") or [], "star": self.stars(marks),
                        "like": [t for t, v in (marks.get("ratings") or {}).items() if v == 1]}
                words = [w.lower() for w in s.get("styles") or [] if w]
                for w in s.get("want") or []:
                    for t in sets.get(w, ()):
                        if not words or any(x in self.info(t)["style"] for x in words):
                            got[t].add(w)
            elif k == "album":
                for al in marks.get("albums") or []:
                    if al.get("name") == s.get("id") or al.get("id") == s.get("id"):
                        for t in al.get("items") or []:
                            for x in ((marks.get("workspaces") or {}).get(collection.pl_ws(t)) or []) if collection.pl_ws(t) else [t]:
                                got[x].add("album")
            elif k in ("workspace", "own"):
                name = s.get("name") if k == "workspace" else ch.get("workspace")
                for t in (marks.get("workspaces") or {}).get(name) or [] if name else []:
                    got[t].add(k)
        for t, v in tags.items():
            if v == "out":
                got.pop(t, None)
        return got

    def stars(self, marks):
        """the takes starred: the engine keeps a star in the take's own card (meta.json «favorite»)"""
        now = time.monotonic()
        if not getattr(self, "stars_", None) or now - self.stars_[0] > 60:
            out = []
            for d in self.outputs.iterdir() if self.outputs.is_dir() else []:
                m = rp._mtime(d / "meta.json")
                k = self.star_kept.get(d.name) if hasattr(self, "star_kept") else None
                if m is None:
                    continue
                if not k or k[0] != m:
                    k = (m, rp.get_json(d / "meta.json").get("favorite") is True)
                    if not hasattr(self, "star_kept"):
                        self.star_kept = {}
                    self.star_kept[d.name] = k
                if k[1]:
                    out.append(d.name)
            self.stars_ = (now, out)
        return self.stars_[1]

    def marks_of(self, t, marks, sets):
        out = [k for k, s in sets.items() if t in s]
        return out + (["like"] if (marks.get("ratings") or {}).get(t) == 1 else [])

    def rows(self, ch, marks=None):
        """(the songs ready for this channel, those still being measured, {take: why it may not go out})"""
        marks = marks if marks is not None else self.marks()
        gate, st = self.gate(marks), self.station()
        sets = {"gem": set(marks.get("gems") or []), "fire": set(marks.get("fire") or []), "star": set(self.stars(marks))}
        ready, wait, no = [], [], {}
        jingles = set((st["jingles"] or {}).get(ch["id"]) or [])
        cand = self.candidates(ch, marks)
        for t in jingles:
            cand.setdefault(t, set())
        radio, ear, sent = marks.get("radio") or {}, self.ear(ch["id"]), (ch.get("send") or {}).get("on") is True
        for t in (st["interludes"] or {}).get(ch["id"]) or []:
            g, piece = gate.may(t, ch["id"], "interlude", sent=sent), self.piece_of(t)
            if g["ok"] and piece and t not in jingles:
                i = self.info(t)
                ready.append({"take": t, "title": g["title"], "family": i["family"], "seconds": max(3.0, rp.on_air(piece, piece["next_at"])), "marks": [], "tag": None, "voice": "none",
                              "energy": piece.get("energy"), "styles": i["styles"], "created": i["created"], "from": ["interlude"], "kind": "interlude", "cover": i["cover"], "model": i["model"],
                              "lyrics": "", "bpm": i["bpm"], "air": piece})
        for t, src in cand.items():
            kind, tag = "jingle" if t in jingles else "song", (radio.get(t) or {}).get(ch["id"])
            g, air = self.verdict(ch, ear, t, src, kind, tag, gate, sent)
            if not g["ok"]:
                no[t] = g
                continue
            if air is None:
                wait.append(t)
                continue
            secs = max(3.0, rp.on_air(air, air["next_at"]))
            i = self.info(t)
            ready.append({"take": t, "title": g["title"], "family": i["family"], "seconds": secs, "marks": self.marks_of(t, marks, sets),
                          "tag": tag, "voice": i["voice"], "energy": air.get("energy"), "styles": i["styles"],
                          "created": i["created"], "from": sorted(src), "kind": kind, "cover": i["cover"], "model": i["model"], "lyrics": i["lyrics"], "bpm": i["bpm"],
                          **({"old": True} if air.get("v") != rp.MEASURE else {})})
        return ready, wait, no

    def unfit(self, t, kind="song", air=None):
        """why a take cannot sound as this, whoever wants it: "damaged", "short" or "". Asked wherever a take is put on the air, and wherever it is shown (HERESY 3575)"""
        if t in self.prep_bad and self.prep_bad[t][0] == rp._mtime(self.outputs / t / "meta.json"):
            return "damaged"
        if kind != "song":
            return ""
        air = air or self.air_of(t)
        s = rp.on_air(air, air["next_at"]) if air else self.info(t)["seconds"]          # not measured yet: on the air it is never longer than its file
        return "short" if isinstance(s, (int, float)) and not isinstance(s, bool) and 0 < s < SONG_S else ""

    def refusal(self, t, why, title=""):
        return {"ok": False, "why": why, "say": self.prep_bad[t][1] if why == "damaged" else rp.SAY[why], "warn": [], "title": title}

    def verdict(self, ch, ear, t, src, kind, tag, gate, sent):
        """(what is said of a take on a channel: the gate's answer, then the station's own rules; its measure, None while it waits for one). The one place for the
        plan, the room and the Librarian alike"""
        g = gate.may(t, ch["id"], kind, sent=sent)
        if not g["ok"]:
            return g, None
        w = self.unfit(t, kind) if t in self.prep_bad else ""             # a file that broke is no question for the ear
        w = w if w == "damaged" else "" if kind == "jingle" else heard(ch, ear, t, src, tag)
        if w:
            return dict(self.refusal(t, w, g["title"]), **({"note": ((ear.get("takes") or {}).get(t) or {}).get("why") or ""} if w != "damaged" else {})), None
        air = self.air_of(t)
        if air is not None and kind == "song" and tag != "in" and rp.too_silent(air):
            return dict(self.refusal(t, "silence", g["title"]), silent=air.get("silent")), air
        w = self.unfit(t, kind, air)
        return (self.refusal(t, w, g["title"]) if w else g), air

    def air_of(self, t):
        """the take's measure, when it still says what lies there and is of the version that airs"""
        rec = rp.get_json(self.outputs / t / "air.json")
        try:
            if not rec or not rp.ready(self.outputs / t, rec.get("path") or "", self.timing(t), old=True):
                return None
            hit = self.picks.get(t)
            if not hit or time.monotonic() - hit[0] > 60:
                hit = self.picks[t] = (time.monotonic(), rp.chosen(self.outputs / t))
            return rp.record(rec) if hit[1] == (rec.get("path") or "") else None
        except OSError:
            return None

    def piece_of(self, t):
        """the piece a take gives as an interlude, when it still says what lies there"""
        rec = rp.record(rp.get_json(self.root / "pieces" / f"{t}.json"))
        if rec is None:
            return None
        p = rp.path_ok(self.outputs / t, rec.get("path") or "")
        try:
            return rec if p is not None and rec.get("stamp", [None] * 3)[:3] == rp.stamp_of(p)[:3] else None
        except OSError:
            return None

    # -- the ear before the air
    def ear(self, c):
        """what the owner's ear said on this channel: {"known": the songs that were here before every new one had to wait, "takes": {take: {"ok", "why", "at"}}}"""
        j = rp.get_json(self.root / "channels" / c / "ear.json") if c else {}
        return {"known": set(x for x in j.get("known") or [] if isinstance(x, str)), "takes": j.get("takes") if isinstance(j.get("takes"), dict) else {}}

    def save_ear(self, c, e):
        rp.put_json(self.cdir(c) / "ear.json", {"known": sorted(e["known"]), "takes": e["takes"]}, 0o600)
        self.changed()

    def tray(self, c, rejected=False):
        """the new songs that wait, the newest first, each with where a hurried ear jumps and the song it would follow"""
        ch, marks = self.channel(c), self.marks()
        ready, wait, no = self.rows(ch, marks)
        cand, e, plan, j = self.candidates(ch, marks), self.ear(c), self.plan(c)["items"], self.now_of(c)
        soon, done = set(j.get("soon") or []), set(j.get("done") or [])
        line = [i for i in plan if i["id"] not in done and i["kind"] == "song"]
        lead = next((i for i in reversed(line) if i["id"] in soon), None) or j.get("now") or (line[0] if line else None)
        rows, put = [], []
        for t, g in no.items():
            if g["why"] not in ("ear", "rejected"):
                continue
            i, air = self.info(t), self.air_of(t)
            r = {"take": t, "title": g["title"], "cover": i["cover"], "made": i["created"], "from": sorted(cand.get(t) or []), "model": i["model"], "voice": i["voice"], "bpm": i["bpm"], "measured": air is not None}
            if air is not None:
                r.update(seconds=round(rp.on_air(air, air["next_at"]), 1), gain_db=air["gain_db"], cue_in=air["cue_in"], cue_out=air["cue_out"], cuts=air["cuts"], silent=air.get("silent") or 0)
            if g["why"] == "rejected":
                x = e["takes"].get(t) or {}
                put.append(dict(r, why=x.get("why") or "", at=x.get("at")))
            else:
                rows.append(r)
        rows.sort(key=lambda r: (-(r["made"] or 0), r["take"]))
        for r in rows[:12]:
            if r["measured"]:
                r["places"] = self.places(r["take"])
        self.want_prep([r["take"] for r in rows[:60] if not r["measured"]])
        return {"rows": rows, "rejected": sorted(put, key=lambda r: -(r["at"] or 0)) if rejected else [], "put_away": len(put), "after": lead and lead.get("take") and {"take": lead["take"], "title": lead.get("title")}}

    def places(self, t):
        air = self.air_of(t)
        if air is None:
            return []
        hit = self.jumps.get(t)
        if not hit or hit[0] != air["stamp"]:
            hit = self.jumps[t] = (air["stamp"], radio_ear.places(self.outputs / t, air, self.timing(t), rp.get_json(self.outputs / t / "request.json")))
            while len(self.jumps) > 500:
                self.jumps.pop(next(iter(self.jumps)))
        return hit[1]

    def look(self, t, c=""):
        """a take under the owner's hand before the air: what his ear wants to know of it. Measured now, if nobody did yet"""
        if rp.lineage.bad_take(t) or not (self.outputs / t).is_dir():
            raise FileNotFoundError(rp.SAY["gone"])
        air = self.air_of(t) or rp.record(rp.prep(self.outputs / t, rp.chosen(self.outputs / t), self.timing(t)))
        piece, i = self.piece_of(t), self.info(t)
        return {"take": t, "title": self.gate().title(t)[0] or rp.air_title(i["title"]), "seconds": round(rp.on_air(air, air["next_at"]), 1), "places": self.places(t) or [{"name": "beginning", "at": air["cue_in"]}],
                **{k: air[k] for k in ("gain_db", "cue_in", "cue_out", "next_at", "cuts")}, "piece": piece and [piece["cue_in"], piece["next_at"]],
                "interlude": t in ((self.station()["interludes"] or {}).get(c) or [])}

    def post_logo(self, d):
        at_ = radio_found.logo(self.root, d.get("image"))
        self.changed()
        return 200, {"logo": at_}

    def post_dj(self, d):
        ch, op = self.channel(d.get("c")), d.get("op")
        if op == "hear":
            return self.dj.hear(ch)
        if op == "strike":
            return self.dj.strike(ch, str(d.get("id") or ""))
        raise ValueError("hear or strike")

    def post_ear(self, d):
        c, op, why = str(d.get("c") or ""), d.get("op"), _s(d.get("why") or "", 200)
        takes = [t for t in d.get("takes") or [] if isinstance(t, str) and not rp.lineage.bad_take(t) and (self.outputs / t).is_dir()][:5000]
        ch = self.channel(c)
        if op not in ("approved", "rejected", "back"):
            raise ValueError("approved, rejected or back")
        if d.get("trash") is True:
            if op != "rejected":
                raise ValueError("only what was put away goes to the trash")
            if d.get("sure") is not True:
                return 409, {"error": "the take goes to the Studio's trash and off every channel", "ask": "sure"}
        got = {}
        with self.lock:
            e = self.ear(c)
            for t in takes:
                if op == "back":
                    e["takes"].pop(t, None)
                    e["known"].discard(t)
                else:
                    e["takes"][t] = {"ok": op == "approved", "why": why if op == "rejected" else "", "at": round(time.time())}
            self.save_ear(c, e)
        if op == "rejected":
            for t in takes:
                if (self.now_of(c).get("now") or {}).get("take") == t:
                    self.order(c, "skip", why="never again")
            if d.get("trash") is True:
                got["trash"] = collection.trash_move(self.kit, self.outputs, takes, self.config())
                playback_marks.forget(self.config(), got["trash"]["moved"])
        if op == "approved" and d.get("next") is True:
            for t in reversed(takes):
                g = self.gate().may(t, c, sent=ch["send"]["on"])
                if g["ok"]:
                    self.post_plan({"c": c, "op": "add", "take": t, "to": "next"})
                else:
                    got.setdefault("no", {})[t] = {"why": g["why"], "say": g["say"]}
        self.turn(c)
        self.order(c, "plan")
        self.changed()
        return 200, dict(got, takes=takes, op=op, waiting=(self.pools.get(c) or {}).get("waiting", 0))

    def hear(self, q):
        """(a file and its type) or (a WAV's bytes and the second the next song enters)"""
        t, n = q.get("take", ""), q.get("next", "")
        for x in (t, n) if n else (t,):
            if rp.lineage.bad_take(x) or not (self.outputs / x).is_dir():
                raise FileNotFoundError(rp.SAY["gone"])
        if not n:
            p = rp.path_ok(self.outputs / t, rp.chosen(self.outputs / t))
            if p is None:
                raise FileNotFoundError(rp.SAY["no_audio"])
            return p, {".wav": "audio/wav", ".flac": "audio/flac", ".mp3": "audio/mpeg"}.get(p.suffix.lower(), "application/octet-stream")
        two = []
        for x in (t, n):
            air = self.piece_of(x) if q.get("piece") == x else None
            air = air or rp.record(rp.prep(self.outputs / x, rp.chosen(self.outputs / x), self.timing(x)))
            two.append((rp.path_ok(self.outputs / x, air.get("path") or ""), air))
        sec = lambda k: max(2.0, min(40.0, tw.number(q.get(k) or 12, 2, 40, 12)))          # noqa: E731
        return radio_ear.joint(*two, sec("before"), sec("after"), self.channel(q["c"])["sound"] if q.get("c") else None)

    # -- the measuring, one take after another, in a process of its own
    def want_prep(self, takes):
        with self.lock:
            for t in takes:
                if t not in self.prep_work:
                    self.prep_want.setdefault(t, 1)
        self.start_threads()

    def prep_loop(self):
        """a hundred takes of a first day in a few minutes: three at a time, out of the way of everything else (nice 12)"""
        while True:
            if not self.awake():
                time.sleep(3)
                continue
            with self.lock:
                hungry = any((self.pools.get(c) or {"songs": 1})["songs"] == 0 for c in self.ids()) if self.prep_want else False      # a channel with nothing to play yet: its first song counts, not thirty
                batch = [self.prep_want.popitem(last=False)[0] for _ in range(min(3 if hungry else 30, len(self.prep_want)))]
                self.prep_work = set(batch)
            if not batch:
                time.sleep(1)
                continue
            jobs = [{"dir": str(self.outputs / t), "path": rp.chosen(self.outputs / t), "timing": self.timing(t),
                     "cover": str(self.root / "covers" / f"{t}.jpg") if self.info(t)["cover"] else None} for t in batch if (self.outputs / t).is_dir()]
            k = min(3, (len(jobs) + 3) // 4, max(1, (os.cpu_count() or 2) // 4))
            hands = [threading.Thread(target=self.prep_some, args=(jobs[i::k],), daemon=True) for i in range(k)]
            for h in hands:
                h.start()
            for h in hands:
                h.join()
            with self.lock:
                self.prep_work, self.prep_now = set(), None
            self.changed()

    def prep_some(self, jobs):
        try:
            env = dict(os.environ, OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1", CUDA_VISIBLE_DEVICES="")
            p = subprocess.Popen([sys.executable, str(HERE / "radio_prep.py"), "many"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, env=env, text=True,
                                 encoding="utf-8", stderr=subprocess.DEVNULL, start_new_session=os.name != "nt")
            threading.Thread(target=self._feed, args=(p, jobs), daemon=True).start()
            full = False
            for line in p.stdout:
                r = json.loads(line)
                t = Path(r["dir"]).name
                self.prep_now = t
                if "[Errno 28]" in (r.get("error") or ""):                  # the disk is full, not the song broken: asked again when there may be room
                    full = True
                elif r.get("error"):
                    self.prep_bad[t] = (rp._mtime(self.outputs / t / "meta.json"), "Its sound could not be measured: " + r["error"])
                with self.lock:
                    self.prep_work.discard(t)
            p.wait()
            if full:
                time.sleep(60)
        except (OSError, ValueError) as e:
            self.tell(f"measuring stopped: {said(e)}")
            time.sleep(5)

    @staticmethod
    def _feed(p, jobs):
        try:
            for j in jobs:
                p.stdin.write(json.dumps(j) + "\n")
            p.stdin.close()
        except (OSError, ValueError):
            pass

    # -- what sounded
    def read_logs(self, c):
        """the channel's log of its last LOG_DAYS days on the air, read on from where it was read to: → {"rows": what aired, "heard": {airing: sums by source}}"""
        d = self.cdir(c) / "air"
        files = sorted(d.glob("*.jsonl")) if d.is_dir() else []
        with self.log_lock:
            k = self.logs.get(c)
            if k is None or not set(k["at"]) <= {p.name for p in files[-LOG_DAYS:]}:                # a new day: the oldest one leaves the memory
                k = self.logs[c] = self.log_read(files[-LOG_DAYS:], None)
                self.stats_.pop(c, None)
                return k
            return self.log_read(files[-LOG_DAYS:], k)

    @staticmethod
    def log_read(files, k):
        k = k or {"at": {}, "rows": [], "heard": {}, "ids": set(), "n": 0}
        for p in files:
            at = k["at"].get(p.name, 0)
            try:
                if p.stat().st_size <= at:
                    continue
                with open(p, "rb") as f:
                    f.seek(at)
                    b = f.read()
            except OSError:
                continue
            b = b[:b.rfind(b"\n") + 1]
            k["at"][p.name] = at + len(b)
            for ln in b.splitlines():
                try:
                    r = json.loads(ln)
                except ValueError:
                    continue
                if not isinstance(r, dict) or not isinstance(r.get("at", 0), (int, float)):
                    continue
                for x in ("take", "title", "kind", "class", "how", "src"):
                    if isinstance(r.get(x), str):
                        r[x] = sys.intern(r[x])
                if r.get("heard"):
                    k["heard"].setdefault(r.pop("heard"), {})[r.pop("src", None)] = r          # said twice by an air that fell: the same row
                elif r.get("id") and r["id"] not in k["ids"]:
                    k["ids"].add(r["id"])
                    k["rows"].append(r)
                k["n"] += 1
        return k

    def stats(self, c):
        """{take: {n, first, last, love, kept, hearts, few}} of the channel, from its log"""
        k = self.read_logs(c)
        hit = self.stats_.get(c)
        if hit and hit[0] == k["n"]:
            return hit[1]
        out = {}
        for r in k["rows"]:
            if r.get("take") and (r.get("seconds") or 0) >= 30 and r.get("kind") in ("song", "standin"):
                s = out.setdefault(r["take"], {"n": 0, "first": r["at"], "last": 0})
                s["n"] += 1
                s["last"] = max(s["last"], r["at"])
        for t, x in rr.love([dict(r, sums=list(k["heard"].get(r.get("air"), {}).values())) for r in k["rows"] if r.get("take") and r.get("kind") == "song"]).items():
            out.setdefault(t, {"n": 0, "first": 0, "last": 0}).update(x)
        self.stats_[c] = (k["n"], out)
        return out

    def beat(self, name):
        return rp.get_json(self.root / "run" / f"{name}.json")

    def full(self):
        """whether the disk of the station takes nothing any more"""
        try:
            return shutil.disk_usage(self.root if self.root.is_dir() else self.config()).free < FULL_BYTES
        except OSError:
            return False

    def old(self, name):
        """whether a file written every second was not for a while: on a full disk each stands as it was, and what it says is of the past"""
        try:
            return time.time() - (self.root / "run" / f"{name}.json").stat().st_mtime > 6
        except OSError:
            return False

    def now_of(self, c):
        j = self.beat(c)
        up = not j.get("ended") and rk.same_boot(j.get("boot", self.boot), self.boot) and rk.alive(j["pid"]) if j.get("pid") else False      # a number of before a reboot is another's
        if up and j.get("port") and self.old(c):                                       # the air is asked itself, once a second
            t, said_ = self.asked.get(c) or (0.0, None)
            if time.monotonic() - t > 1:
                said_ = self.ask_air(j, "status")
                self.asked[c] = (time.monotonic(), said_)
            j = said_ if isinstance(said_, dict) and said_.get("pid") == j["pid"] else j
        return j if up else {}

    # -- the plan
    def plan(self, c):
        j = rp.get_json(self.cdir(c) / "plan.json")
        num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)       # noqa: E731
        ok = [i for i in j["items"] if isinstance(i, dict) and all(isinstance(i.get(x), str) for x in ("id", "kind", "take", "title")) and num(i.get("seconds"))] if isinstance(j.get("items"), list) else []
        j = dict(j, items=ok, slot=j["slot"] if isinstance(j.get("slot"), int) else 0)                     # a line broken by a hand is dealt anew, not mourned for ever
        return j if "of" not in j or num(j["of"]) else {k: v for k, v in j.items() if k != "of"}

    def stands(self, c):
        """the stand-ins as they lie beside the channel; a row that is broken is made anew"""
        rows = rp.get_json(self.cdir(c) / "reserve" / "reserve.json").get("items")
        return [r for r in rows if isinstance(r, dict) and all(isinstance(r.get(x), str) for x in ("take", "title", "file", "mp3", "mp3_id")) and isinstance(r.get("seconds"), (int, float)) and
                rp.record(r.get("air"))] if isinstance(rows, list) else []

    def turn(self, c, edit=None, force=False, marks=None, weave=False):
        """The plan of a channel made whole: what sounded leaves it, what may no longer go out leaves it, and it is filled to ninety minutes. edit(items,
        rows) → items: the owner's hand, before the filling. weave: the interludes are set into the line anew."""
        with self.lock:
            ch, now = self.channel(c), time.time()
            marks = marks if marks is not None else self.marks()
            rows, wait, no = self.rows(ch, marks)
            want = wait + [r["take"] for r in rows if r.get("old")] + [t for t in [t for t, g in no.items() if g["why"] == "ear"][:60] if self.air_of(t) is None]      # what waits for the ear is measured too, so that it can be heard at once
            if want:
                self.want_prep(want)
            logs, beat = self.read_logs(c), self.now_of(c)
            pool = rr.Pool([{k: v for k, v in r.items() if k not in ("lyrics",)} for r in rows], ch, self.stats(c), now, c)
            old, sent, ear = self.plan(c), ch["send"]["on"], self.ear(c)["takes"]
            face = lambda rows: json.dumps([[x["id"], x["title"], x.get("cover"), x.get("words"), x.get("wave"), x.get("style_line")] for x in rows], ensure_ascii=False)      # noqa: E731   what makes it another plan
            was = face(old["items"])
            gone = logs["ids"].union(beat.get("done") or [], [beat["now"]["id"]] if beat.get("now") else [])
            soon = set(beat.get("soon") or [])
            gate = self.gate_
            fish = any(r["kind"] == "jingle" and self.info(r["take"])["fish"] for r in rows) or self.dj.fish(ch)      # the Narrator speaks on this channel: his makers are named on the page, and only then
            if fish is not ch["fish"]:
                rp.put_json(self.cdir(c) / "channel.json", dict(self.channel(c), fish=fish), 0o600)
            items = [i for i in old["items"] if i["id"] not in gone and (rr.key(i) in pool.rows or i["id"] in soon or (
                i.get("mine") and (ear.get(i["take"]) or {}).get("ok") is not False and ((marks.get("radio") or {}).get(i["take"]) or {}).get(c) != ("" if i.get("once") else "out") and gate.may(i["take"], c, i["kind"], tag="in", sent=sent)["ok"]))]
            dealt = min(old.get("of", pool.families), max(1, pool.families))      # songs that left are not counted for ever: of forty one remained, then five came. Dealt from far fewer songs than there are now (the first minutes): dealt anew
            if pool.families > dealt * 1.3 and dealt < 60:
                items, dealt = [i for i in items if i["id"] in soon or i.get("mine")], pool.families
            for i in items:
                if rr.key(i) in pool.rows:
                    i["title"] = pool.rows[rr.key(i)]["title"]
            if edit:
                items = edit(items, pool)
            n = beat.get("now")
            before, kept = (n or {}).get("kind"), []
            for i in items:                                          # what stood between two short things left the line: never two of them running, but by his hand
                if i["kind"] in rr.SHORT and before in rr.SHORT and not i.get("mine") and i["id"] not in soon:
                    continue
                before = i["kind"]
                kept.append(i)
            items = self.apart(kept, n, old["items"], pool, soon)
            start = now + (max(0.0, n["seconds"] - n["pos"]) if n else 0)
            hist = None
            if weave:
                hist = self.heard_rows(logs, n, pool, now)
                first = rr.Rota(ch)
                rr.replay(first, [], hist, now)
                items = first.weave(pool, items, start, soon)
            at = start
            for i in items:
                i["at"] = round(at, 1)
                at += i["seconds"]
            rota = rr.Rota(ch, {"slot": old.get("slot", 0)})
            if at < now + AHEAD_MIN * 60 or len(items) < AHEAD_ITEMS or force:
                hist = self.heard_rows(logs, n, pool, now) if hist is None else hist
                rr.replay(rota, [(i, pool.rows[rr.key(i)]) for i in items if rr.key(i) in pool.rows], hist, now)
                dealt = max(dealt, pool.families) if not items else dealt
                items += rota.fill(pool, at, now + (AHEAD_MIN + 15) * 60, AHEAD_ITEMS, len(items))
            items, at = self.dj.weave(ch, items, beat, start), start      # what the host says, each at the place it was made for (HERESY 3566)
            for i in items:
                i["at"] = round(at, 1)
                at += i["seconds"]
            by = {rr.key(r): r for r in rows}
            page, flat = self.station()["page"], False
            words, spaces = page["words"], rp.named(marks.get("workspaces") or {}) if page["style"] else None
            for i in items:
                r = by.get(rr.key(i))
                if r:
                    x = self.info(i["take"])                                 # the model by the registry as it is today: a name once said is not kept in the line
                    i["model"], i["craft"], i["style"], i["mood"], i["cover"] = x["model"], x["craft"], x["said"], x["mood"], f"{i['take']}.jpg" if r["cover"] else ""
                    i.pop("words", None)
                    if words and r["lyrics"] and not (gate.private is not None and gate.private.search(r["lyrics"])):      # a private name sung is not shown in letters
                        i["words"] = r["lyrics"][:8000]
                    i.pop("style_line", None)
                    if page["style"] and i["kind"] == "song" and (ln := self.style_line(i["take"], gate, spaces)):
                        i["style_line"] = ln
                    if i["kind"] == "song":
                        i["wave"] = self.shape(i["take"], i["seconds"])
                        flat = flat or not i["wave"] and i["take"] not in self.flat
            if flat:
                self.drawn.set()                                             # drawn apart: a line is not kept waiting for a picture
            new = {"format": rp.FORMAT, "channel": c, "slot": rota.s["slot"], "of": dealt, "items": items}
            if force or face(items) != was:
                rp.put_json(self.cdir(c) / "plan.json", new)
            self.pools[c] = {"songs": len([r for r in rows if r["kind"] == "song"]), "different": pool.families, "returns_min": pool.returns_min(), "small": pool.small,
                             "classes": {k: len(v) for k, v in pool.classes.items()}, "measuring": len(wait), "at": now, **self.kept_off(no)}
            self.pools[c]["no"] = no
            self.pools[c]["working"] = sum(1 for r in rows if r["kind"] == "song" and self.working(r["take"], r["title"]))
            return new

    @staticmethod
    def apart(items, n, was, pool, soon):
        """HERESY 3572 (L10): what stood between two songs left the line (never on this channel, trashed, taken out by hand), and the same song came to follow
        itself, twice and three times. The rota never deals that, so the later one leaves too, and another version of the song when the line had them apart;
        what his hand put there and what is mixed already stays (then the earlier one leaves). A channel of one song alone plays it on."""
        if len({r["take"] for r in pool.rows.values() if r["cls"] not in rr.SHORT}) < 2:
            return items
        fam = lambda i: (pool.rows.get(rr.key(i)) or {}).get("family") or i["take"]      # noqa: E731
        fixed = lambda i: bool(i.get("mine")) or i["id"] in soon                         # noqa: E731
        songs = [i["id"] for i in was if i["kind"] == "song"]
        beside = set(zip(songs, songs[1:])) | ({(n["id"], songs[0])} if n and songs else set())
        out, prev = [], n if n and n.get("take") and n.get("kind") == "song" else None
        for i in items:
            if i["kind"] != "song":
                out.append(i)
                continue
            if prev is not None and (i["take"] == prev["take"] or (fam(i) == fam(prev) and (prev["id"], i["id"]) not in beside)):
                if not fixed(i):
                    continue
                if prev is not n and not fixed(prev):
                    out.remove(prev)
            out.append(i)
            prev = i
        return out

    @staticmethod
    def heard_rows(logs, n, pool, now):
        """[(when, row)] of what sounded and what sounds, for the rota's memory"""
        hist = [(min(r["at"], now), pool.rows[rr.key(r)]) for r in logs["rows"][-4000:] if r.get("take") and rr.key(r) in pool.rows]
        return hist + ([(n["at"], pool.rows[rr.key(n)])] if n and n.get("take") and rr.key(n) in pool.rows else [])

    @staticmethod
    def kept_off(no):
        """how many may not go out and why; those that only wait for the ear, and those a channel sent to another station keeps at home, counted apart"""
        why = collections.Counter(g["why"] for g in no.values())
        return {"refused": sum(why.values()) - why["ear"], "refused_by": {k: v for k, v in why.most_common() if k != "ear"}, "waiting": why["ear"], "at_home": why["lora"] + why["merge"],
                "at_home_by": {k: why[k] for k in ("lora", "merge") if why[k]}}

    # -- the stand-ins
    def reserve(self, c):
        """A dozen songs copied apart, so that a trashed take or a sleeping disk cannot take them away: chosen by hand, else gems and fires unlike each other."""
        ch = self.channel(c)
        d = self.cdir(c) / "reserve"
        have = self.stands(c)
        rows, wait, _ = self.rows(ch)
        by = {r["take"]: r for r in rows if r["kind"] == "song"}
        want, hand = ch["reserve"].get("want") or STANDINS, [t for t in ch["reserve"].get("takes") or [] if t in by]
        picked, fams = list(dict.fromkeys(hand)), set()
        for t in picked:
            fams.add(by[t]["family"])
        for r in have:                                     # those that lie there stay while they may still go out: nothing is copied twice
            if len(picked) < want and r["take"] in by and r["take"] not in picked and by[r["take"]]["family"] not in fams:
                picked.append(r["take"])
                fams.add(by[r["take"]]["family"])
        rank = {"gem": 3, "fire": 2.5, "star": 2, "like": 1, "in": 1}
        rest = sorted((r for r in by.values() if r["take"] not in picked), key=lambda r: (-max([rank.get(m, 0) for m in r["marks"]] or [0]), r["take"]))
        while len(picked) < want and rest:
            voices, tempos = collections.Counter(by[t]["voice"] for t in picked), collections.Counter((by[t]["bpm"] or 0) // 20 for t in picked)
            new = [r for r in rest[:60] if r["family"] not in fams] or []
            if not new:
                rest = [r for r in rest[60:] if r["family"] not in fams]
                if not rest:
                    break
                continue
            r = min(new, key=lambda r: (voices[r["voice"]] + tempos[(r["bpm"] or 0) // 20] - max([rank.get(m, 0) for m in r["marks"]] or [0]), r["take"]))
            picked.append(r["take"])
            fams.add(r["family"])
            rest.remove(r)
        old, out, made = {(r["take"], json.dumps(r["stamp"])): r for r in have if r.get("stamp")}, [], 0
        d.mkdir(parents=True, exist_ok=True)
        for t in picked[:48]:
            air = self.air_of(t)
            if air is None:
                continue
            stamp = [air["stamp"], air["gain_db"], by[t]["title"], air["cuts"], air["cue_out"], air["next_at"]]
            r = old.get((t, json.dumps(stamp)))
            if r is None or not (d / r["file"]).is_file() or not (d / r["mp3"]).is_file():
                try:
                    r = dict(self.stand_copy(d, t, by[t], air, stamp), wave=self.shape(t, 0.4, True))
                    made += 1
                except (OSError, ValueError, subprocess.SubprocessError) as e:
                    self.tell(f"a stand-in could not be copied: {said(e)}", take=t)
                    continue
                out.append(r)
                rp.put_json(d / "reserve.json", {"format": rp.FORMAT, "items": out + [x for x in have if x["take"] not in {o["take"] for o in out} and x["take"] in picked]})
            else:
                i = self.info(t)
                out.append(dict(r, model=i["model"], craft=i["craft"], style=i["said"], mood=i["mood"], wave=self.shape(t, 0.4, True)))
        if out != have:
            rp.put_json(d / "reserve.json", {"format": rp.FORMAT, "items": out})
        keep = {r[k] for r in out for k in ("file", "mp3", "cover") if r.get(k)} | {"reserve.json"}
        for p in d.iterdir():
            if p.name not in keep and time.time() - p.stat().st_mtime > 900:      # an air may be playing it yet
                p.unlink(missing_ok=True)
        return made

    def stand_copy(self, d, t, row, air, stamp):
        src = rp.path_ok(self.outputs / t, air.get("path") or "")
        if src is None:
            raise ValueError("the take has no sound")
        name = hashlib.sha256(json.dumps([t, stamp]).encode()).hexdigest()[:16]
        flac, part = d / f"{name}.flac", d / f".{name}.part.flac"
        if air["cuts"]:                                     # the stand-in's own file holds no long silence at all
            radio_ear.without_cuts(src, air, part)
            air = rp.uncut(air)
        elif src.suffix == ".flac":
            shutil.copyfile(src, part)
        else:
            subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-y", "-i", str(src), "-map", "0:a:0", "-map_metadata", "-1", "-c:a", "flac", "-sample_fmt", "s32",
                            "-bits_per_raw_sample", "24", str(part)], check=True, timeout=600, stdin=subprocess.DEVNULL)
        os.replace(part, flac)
        mp3 = d / f".{name}.part.mp3"
        length = air["cue_out"] - air["cue_in"]
        af = f"volume={air['gain_db']}dB,afade=t=in:d=0.005,afade=t=out:st={max(0, length - (air['fade'] or 0.02)):.3f}:d={air['fade'] or 0.02}:curve=qsin,apad=pad_dur=0.4"
        subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-y", "-ss", f"{air['cue_in']}", "-t", f"{length}", "-i", str(flac), "-af", af, "-ar", "48000", "-ac", "2",
                        "-b:a", "128k", "-c:a", "libmp3lame", "-reservoir", "0", "-write_xing", "0", "-id3v2_version", "0", "-map_metadata", "-1", str(mp3)],
                       check=True, timeout=900, stdin=subprocess.DEVNULL)
        b = mp3.read_bytes()
        if not tw.frames_ok(b, 384):
            raise ValueError("the encoder of this machine's ffmpeg gives another shape of MP3")
        sid = hashlib.sha256(b).hexdigest()[:16]
        os.replace(mp3, d / f"{sid}.mp3")
        cover, cid = "", ""
        if row["cover"] and rp.cover(self.outputs / t, d / f"{name}.jpg"):
            cover, cid = f"{name}.jpg", hashlib.sha256((d / f"{name}.jpg").read_bytes()).hexdigest()[:16]
        return {"take": t, "stamp": stamp, "title": row["title"], "file": flac.name, "mp3": f"{sid}.mp3", "mp3_id": sid, "cover": cover, "cover_id": cid, "model": row["model"], "craft": self.info(t)["craft"], "style": self.info(t)["said"], "mood": self.info(t)["mood"],
                "seconds": round(length, 1), "send": bool(self.gate().may(t, "", tag="in", sent=True)["ok"]), "air": {k: air[k] for k in ("cue_in", "cue_out", "next_at", "end", "fade", "gain_db", "holes", "voice_in")}}

    def back_minute(self):
        """the last thing before silence, for the tower and an edge: a minute of numbers as MP3"""
        p, j = self.root / "back.mp3", rp.get_json(self.root / "back.json")
        if p.is_file() and j.get("id"):
            return
        self.root.mkdir(parents=True, exist_ok=True)
        x = rp.ambience(60.0)
        r = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-f", "f32le", "-ar", "48000", "-ac", "2", "-i", "pipe:0", "-b:a", "128k", "-c:a", "libmp3lame", "-reservoir", "0",
                            "-write_xing", "0", "-id3v2_version", "0", "-f", "mp3", "pipe:1"], input=x.tobytes(), capture_output=True, timeout=120, check=True)
        if not tw.frames_ok(r.stdout, 384):
            raise ValueError("the encoder of this machine's ffmpeg gives another shape of MP3")
        p.write_bytes(r.stdout)
        rp.put_json(self.root / "back.json", {"id": hashlib.sha256(r.stdout).hexdigest()[:16]})

    # -- the hands
    def start_threads(self):
        if not self.threads:
            self.threads = True
            for f in (self.loop, self.prep_loop, self.reserve_loop, self.draw_loop, self.dj.loop, self.dj.loop_writer):
                threading.Thread(target=f, daemon=True, name="radio-" + f.__name__).start()

    def loop(self):
        last, at = None, 0.0
        while True:
            woken = self.wake.wait(3)
            self.wake.clear()
            if not self.awake():
                last = None
                time.sleep(1)
                continue
            sig = (rp._mtime(self.config() / "collection.json"), rp._mtime(self.root / "station.json"))
            if not woken and sig == last and time.monotonic() - at < 20:      # not by the clock on the wall: set back a day, it would leave the line unfilled for a day
                continue
            last, at, marks = sig, time.monotonic(), self.marks()
            for c in self.ids():
                try:
                    self.turn(c, marks=marks)
                except FileNotFoundError:
                    continue
                except Exception as e:  # noqa: BLE001   one channel's trouble is said and the others go on
                    self.tell(f"the plan of {c} could not be made: {said(e)}")
                    tw.log_line(f"[lab] the Radio's plan of {c}: {type(e).__name__}: {e}")
            time.sleep(0.3)

    def reserve_loop(self):
        while True:
            for c in self.ids() if self.awake() else []:
                try:
                    self.back_minute()
                    self.busy["reserve"] = c
                    self.reserve(c)
                except FileNotFoundError:
                    continue
                except Exception as e:  # noqa: BLE001
                    self.tell(f"the stand-ins of {c} could not be made: {said(e)}")
                self.busy.pop("reserve", None)
            for _ in range(60):
                time.sleep(1)
                if self.busy.pop("reserve_now", None):
                    break

    def orders(self):
        o = rp.get_json(self.root / "run" / "orders.json")
        return o if rk.same_boot(o.get("boot"), rk.boot_id()) else dict(o, on={}, boot=rk.boot_id())

    def keeper(self):
        """how the third service stands: {"up", "unit": installed, "how"}"""
        k = self.beat("keeper")
        # on a full disk its own file grows old; the tower's, written over in its place, does not
        up = (time.time() - (k.get("at") or 0) < 10 or (rk.same_boot(k.get("boot"), self.boot) and bool(self.beat("tower").get("pid")) and not self.old("tower"))) and rk.alive(k["pid"]) if k.get("pid") else False
        return {"up": up, "unit": self.unit_here(), "service": bool(k.get("unit")) if up else False, "since": k.get("since") if up else None, "said": k.get("said", [])[-8:] if up else [],
                "kids": {n: {x: v for x, v in c.items() if x != "sig"} for n, c in (k.get("kids") or {}).items()} if up else {}}

    def unit_here(self):
        """whether the third service is installed, and is this very Studio's: another copy beside it (a test's, a second Studio) never starts the first one's"""
        if self.scope or os.environ.get("RUACH_RADIO_DIR") or not sys.platform.startswith("linux"):
            return False
        try:
            p = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "systemd" / "user" / UNIT
            return f"{self.kit}/lab/radio_keeper.py" in p.read_text(encoding="utf-8")
        except OSError:
            return False

    def ensure_keeper(self):
        """The keeper is its own service; where the unit is installed it is asked of systemd, else begun as a process that outlives this lab (its name stands
        in survivors.KEEP, so that the lab's own end spares it)."""
        if self.keeper()["up"]:
            return "up"
        if self.unit_here():
            r = subprocess.run(["systemctl", "--user", "start", UNIT], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20)
            if r.returncode == 0:
                return "the service was started"
            self.tell("the Radio's service did not start: " + r.stderr.strip()[:200])
        (self.root / "run" / "log").mkdir(parents=True, exist_ok=True)
        flags = {"creationflags": 0x01000208} if os.name == "nt" else {"start_new_session": True}
        with open(self.root / "run" / "log" / "keeper.log", "ab") as f:
            subprocess.Popen([sys.executable, str(HERE / "radio_keeper.py"), "--dir", str(self.root), "--kit", str(self.kit), "--outputs", str(self.outputs)], cwd=str(self.root),
                             stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT, **flags)
        return "a process of its own was started"

    def order(self, c, op, **k):
        """an order to an air; None when it is not on"""
        j = self.now_of(c)
        return self.ask_air(j, op, **k) if j.get("port") else None

    def ask_air(self, j, op, **k):
        try:
            token = (self.root / "run" / "token").read_text(encoding="ascii").strip()
            with socket.create_connection(("127.0.0.1", int(j["port"])), timeout=3) as s:
                s.settimeout(8)
                s.sendall((json.dumps(dict(k, token=token, op=op)) + "\n").encode("utf-8"))
                return json.loads(s.makefile("rb").readline())
        except (OSError, ValueError):
            return None

    # -- what the room shows
    def state(self, key=False, local=False):
        st, k, o = self.station(), self.keeper(), self.orders()
        code = rp.code_mark()
        tower, feed = (self.beat(n) if k["up"] else {} for n in ("tower", "feed"))
        serves = bool(tower.get("port"))                                      # it lives, and its door is open: a tower that waits for its port says 0 (HERESY 3575)
        held = self.door() if k["up"] and not serves and any((o.get("on") or {}).values()) else None
        rows = []
        for c in self.ids():
            ch, j, p = self.channel(c), self.now_of(c), self.plan(c)
            on = (o.get("on") or {}).get(c) is True
            done = set(j.get("done") or []) | ({j["now"]["id"]} if j.get("now") else set())
            left = [i for i in p["items"] if i["id"] not in done]
            stands = self.stands(c)
            pool = {a: b for a, b in (self.pools.get(c) or {}).items() if a != "no"}
            now = j.get("now")
            heard = j.get("listeners") or {}
            aired = self.read_logs(c)
            last = next((r for r in reversed(aired["rows"][-40:]) if r.get("kind") == "song" and (r.get("seconds") or 0) >= 30), None)
            sums = list(aired["heard"].get(last.get("air"), {}).values()) if last else []
            if now and now.get("take"):
                now = dict(now, hearts=(self.stats(c).get(now["take"]) or {}).get("hearts") or 0)
            trouble = [] if j or not on else ["the air is starting" if k["up"] else "the Radio's own service does not run"]
            if on and pool and not pool["songs"]:
                trouble.append("no song may go out here yet: tag some in the Librarian" if not pool["measuring"] else f"{pool['measuring']} songs are being measured")
            if j.get("mode") in ("standins", "back"):
                trouble.append("the stand-ins play" if j["mode"] == "standins" else "there is nothing to play")
            if on and held:
                trouble.append(held["say"])
            if (j.get("chain") or {}).get("why"):
                trouble.append(j["chain"]["why"])
            rows.append({"id": c, "name": ch["name"], "line": ch["line"], "colour": ch["colour"], "on": on, "up": bool(j), "ending": bool(j.get("ending")),
                         "now": dict(now, cover=f"/radio/cover?take={now['take']}" if now.get("take") and self.has_cover(now["take"]) else None) if now else None,
                         "next": [{x: i.get(x) for x in ("id", "take", "title", "kind", "class", "seconds", "at", "why")} for i in left[:3]], "ahead_min": round(sum(i["seconds"] for i in left) / 60),
                         "listeners": sum(heard.values()), "heard_by": heard, "pool": pool, "last": last and {"title": last.get("title"), "start": sum(s.get("start") or 0 for s in sums), "end": sum(s.get("end") or 0 for s in sums)},
                         "standins": len(stands), "standins_min": round(sum(s["seconds"] for s in stands) / 60),
                         "chain": j.get("chain") or {"kind": ch["sound"]["chain"], "in": False}, "mode": j.get("mode"), "since": j.get("since"), "level": j.get("level"),
                         "admit": ch["admit"], "waiting": pool.get("waiting") or 0, "send": {k: v for k, v in self.send_state(c, ch, pool).items() if key or k not in ("url", "mount", "user", "say")},
                         "dj": self.dj.state(ch, key), "faults": j.get("faults") or [], "under": j.get("under"), "encoder": j.get("encoder"), "old": bool(j.get("code")) and j["code"] != code, "trouble": trouble})
        port = tower.get("port") or st["stream"]["port"]
        import radio_room
        return {"v": 1, "shown": self.shown(), "room": radio_room.port(), "at": round(time.time(), 1), "rev": self.rev, "here": self.here(), "me": {"key": key, "local": local}, "scope": self.scope, "address": home_address() if local else "",
                "station": {x: st[x] for x in ("name", "order", "autostart", "archived", "limits", "stream", "page", "author", "model") + (("own_voices",) if key else ())} | {"logo": radio_found.has_logo(self.root), "counter": radio_count.look(st["page"].get("counter"), alone(st))}, "service": k,
                "tower": {x: tower.get(x) for x in ("port", "bind", "listeners", "seats", "walled", "said", "counter")} | {"up": serves, "url": f"http://127.0.0.1:{port}/"}, "port": held,
                "feed": {"up": bool(feed), "to": feed.get("to"), "say": feed.get("sums") or "", "channels": feed.get("channels") or {}, "token": (self.root / "edge-token").is_file()},
                "channels": rows, "listeners": sum(r["listeners"] for r in rows), "measuring": {"left": len(self.prep_want) + len(self.prep_work), "now": self.prep_now}, "busy": dict(self.busy),
                "wall": wallable(), "full": self.full(), "said": list(self.told)[-12:], "limits": {"channels": CHANNELS_MAX}}

    def takes(self):
        """The Librarian's headphones: {take: {channel: "in" (tagged) | "out" | "by" (came by a mark or a list) | "no" (tagged, and may not sound)}}, and why some may not go out."""
        marks = self.marks()
        radio, out, no = marks.get("radio") or {}, {}, {}
        for t, v in radio.items():
            out[t] = {c: x for c, x in v.items() if x in ("in", "out")}
        gate, jingles = self.gate(marks), self.station()["jingles"] or {}
        rows, waits = [], {}
        for c in self.ids():
            ch, ear, short = self.channel(c), self.ear(c), set(jingles.get(c) or [])
            rows.append({"id": c, "name": ch["name"], "colour": ch["colour"], "on": (self.orders().get("on") or {}).get(c) is True})
            for t, src in self.candidates(ch, marks).items():
                tag = (radio.get(t) or {}).get(c)
                g = self.verdict(ch, ear, t, src, "jingle" if t in short else "song", tag, gate, ch["send"]["on"])[0]
                if g["ok"]:
                    out.setdefault(t, {}).setdefault(c, "by")
                    continue
                if tag == "in":
                    out[t][c] = "no"                               # tagged, and it will never sound here: not shown as on the air (HERESY 3575)
                if g["why"] in ("ear", "rejected", "silence"):
                    waits.setdefault(t, {})[c] = g["why"]
                if g["why"] not in ("ear", "rejected", "out", "gone"):
                    no[t] = {"why": g["why"], "say": g["say"]}
        return {"channels": rows, "takes": out, "no": no, "waits": waits}

    def has_cover(self, take):
        return self.info(take)["cover"] if (self.outputs / take).is_dir() else (self.root / "covers" / f"{take}.jpg").is_file()

    def songs(self, q):
        """What the room lists. c: the songs of a channel, each with its class and how often it was heard, and those that may not go out with the reason (count=1:
        how many it would have with want and styles in the place of its own marks, nothing saved);
        want=…&styles=…: how many a channel of those marks would have, before it is made; newest=1: the owner's latest takes that may go out."""
        marks = self.marks()
        if q.get("newest"):
            gate, rows = self.gate(marks), []
            for d in sorted((x for x in self.outputs.iterdir() if (x / "meta.json").is_file()), key=lambda x: x.name, reverse=True) if self.outputs.is_dir() else []:
                if len(rows) >= 40:
                    break
                g = gate.may(d.name, "", tag="in")
                if g["ok"] and not self.unfit(d.name):
                    rows.append({"take": d.name, "title": g["title"], "cover": self.info(d.name)["cover"], "seconds": rp.get_json(d / "meta.json").get("seconds")})
            return {"songs": rows}
        if q.get("find"):
            w, gate, rows, c = q["find"].strip().lower()[:80], self.gate(marks), [], q.get("c") or ""
            sent = bool(c) and self.channel(c)["send"]["on"]
            for d in sorted((x for x in self.outputs.iterdir() if (x / "meta.json").is_file()), key=lambda x: x.name, reverse=True) if self.outputs.is_dir() else []:
                i = self.info(d.name)
                if w not in i["title"].lower() and w not in rp.air_title(i["title"]).lower():
                    continue
                g = gate.may(d.name, c, tag="in", sent=sent)
                g = self.refusal(d.name, w_, g["title"]) if g["ok"] and (w_ := self.unfit(d.name)) else g
                if g["why"] not in ("private", "voice", "title"):                    # a name nobody may read is not shown here either
                    rows.append({"take": d.name, "title": g["title"] or rp.air_title(i["title"]), "cover": i["cover"], "ok": g["ok"], "why": g["why"], "say": g["say"]})
                if len(rows) >= 60:
                    break
            return {"songs": rows}
        if q.get("c"):
            ch = self.channel(q["c"])
            if q.get("count") == "1":
                mine = [{"kind": "marks", "want": [w for w in (q.get("want") or "").split(",") if w in ("gem", "fire", "star", "like")], "styles": _words([x for x in (q.get("styles") or "").split(",") if x.strip()])}]
                ch["sources"] = [s for s in ch["sources"] if s.get("kind") != "marks"] + mine
        else:
            want = [w for w in (q.get("want") or "").split(",") if w in ("gem", "fire", "star", "like")]
            ch = dict(json.loads(json.dumps(CHANNEL)), id="", sources=[{"kind": "tagged"}, {"kind": "marks", "want": want, "styles": _words([x for x in (q.get("styles") or "").split(",") if x.strip()])}])
        ready, wait, no = self.rows(ch, marks)
        gate = self.gate(marks)
        head = {"different": len({self.info(t)["family"] for t in wait} | {r["family"] for r in ready if r["kind"] == "song"}), "songs": len(wait) + len([r for r in ready if r["kind"] == "song"]),
                "measuring": len(wait), **self.kept_off(no)}
        if not q.get("c") or q.get("count") == "1":
            return head
        stats = self.stats(ch["id"])
        pool = rr.Pool([{k: v for k, v in r.items() if k != "lyrics"} for r in ready], ch, stats, time.time(), ch["id"])
        stand = set(ch["reserve"].get("takes") or [])
        rows = [{"take": t, "title": r["title"], "class": r["cls"], "marks": r["marks"], "seconds": round(r["seconds"]), "cover": r["cover"], "n": r["airings"], "kind": r.get("kind"),
                 "last": (stats.get(t) or {}).get("last"), "hearts": (stats.get(t) or {}).get("hearts") or 0, "love": round(r["love"], 2), "from": r["from"], "standin": t in stand} for t, r in pool.rows.items()]
        rows += [{"take": t, "title": gate.may(t, ch["id"])["title"], "class": "wait", "marks": [], "cover": self.info(t)["cover"]} for t in wait]
        rows += [{"take": t, "title": g.get("title") or rp.get_json(self.outputs / t / "meta.json").get("title") or t, "class": "no", "why": g["why"], "say": g["say"], "marks": [], **{k: g[k] for k in ("note", "silent") if g.get(k)}} for t, g in no.items()]
        word = {t: gate.word(t) for t in (r["take"] for r in rows) if t in gate.vouched}
        for r in rows:
            if word.get(r["take"]):
                r["vouched"] = word[r["take"]]                       # his word that no unpublished voice sings here, and when he gave it
        return dict(head, rows=rows)

    def lists(self):
        m = self.marks()
        return {"workspaces": sorted(w for w, t in (m.get("workspaces") or {}).items() if t), "albums": [{"id": a.get("id") or a.get("name"), "name": a.get("name")} for a in m.get("albums") or [] if a.get("name")]}

    def wave(self, take):
        """a song's shape for the room's foot: 480 heights of 0 to 100, over what airs of it; made once"""
        if rp.lineage.bad_take(take):
            raise ValueError("this is no take's name")
        air = self.air_of(take)
        if air is None:
            raise FileNotFoundError("this song is not measured yet")
        p = self.root / "covers" / f"{take}.wave.json"
        have = rp.get_json(p)
        if have.get("stamp") == air["stamp"]:
            return have
        import numpy as np
        import soundfile as sf
        src = rp.path_ok(self.outputs / take, air.get("path") or "")
        if src is None:
            raise FileNotFoundError("the take has no sound")
        n, out = 480, []
        with sf.SoundFile(str(src)) as f:
            a, b = 0, int(rp.on_air(air, air["cue_out"]) * f.samplerate)
            step = max(1, b // n)
            for k in range(n):
                at = min(f.frames, int(round(rp.in_file(air, k * step / f.samplerate) * f.samplerate)))       # the cut silences are not drawn: they do not air
                if abs(at - f.tell()) > 2:
                    f.seek(at)
                x = f.read(step, dtype="float32", always_2d=True)
                out.append(float(np.sqrt(np.mean(np.max(np.abs(x), axis=1) ** 2))) if len(x) else 0.0)
        top = max(out) or 1.0
        have = {"stamp": air["stamp"], "seconds": round(b / f.samplerate - a / f.samplerate, 1), "peaks": [round(100 * v / top) for v in out]}
        rp.put_json(p, have)
        return have

    def shape(self, take, seconds, stand=False):
        """HERESY 3586: the shape for the listeners' page, over the seconds the page counts; "" while it is not drawn. A stand-in's own file is a little longer than what airs of
        the song (seconds: by how much), and is drawn here, now"""
        try:
            air = self.air_of(take)
            if air is None:
                return ""
            j = rp.get_json(self.root / "covers" / f"{take}.wave.json")
            if j.get("stamp") != air["stamp"]:
                if not stand:
                    return ""
                j = self.wave(take)
            return rp.shape(j.get("peaks") or [], j.get("seconds") or 0, j["seconds"] + seconds if stand else seconds)
        except (OSError, ValueError, KeyError, TypeError, RuntimeError):      # soundfile's own errors are RuntimeErrors
            return ""

    def draw(self):
        """the shapes the lines still lack, the soonest songs first; a song that gives none is asked once"""
        for c in self.ids():
            for i in self.plan(c)["items"]:
                t = i.get("take")
                if i["kind"] != "song" or i.get("wave") or t in self.flat:
                    continue
                try:
                    self.wave(t)
                except Exception as e:  # noqa: BLE001   a picture less, not a song less
                    tw.log_line(f"[lab] the Radio's shape of a song: {type(e).__name__}: {e}")
                if self.shape(t, i["seconds"]):
                    self.wake.set()
                else:
                    self.flat.add(t)

    def draw_loop(self):
        while True:
            self.drawn.wait()
            self.drawn.clear()
            try:
                self.draw()
            except Exception as e:  # noqa: BLE001
                tw.log_line(f"[lab] the Radio's shapes: {type(e).__name__}: {e}")
            time.sleep(2)

    def style_line(self, take, gate, spaces=None):
        """the style a song was sung from, as strangers may read it: "" when a private name stands in it, or the list of them does not read"""
        i = self.info(take)
        return "" if gate.broken else rp.style_line(i["wrote"], gate.private, rp.named(set(i["with"]) | gate.own), spaces)

    def numbers(self, c, days=14):
        """the channel's days: songs, hours on the air, hours listened, the most at once, hearts, how many of a hundred stayed to a song's end. Sums, nobody's name"""
        out = {}
        for r in self.log(c):
            if r["kind"] not in ("song", "standin", *rr.SHORT):
                continue
            d = out.setdefault(time.strftime("%Y-%m-%d", time.localtime(r["at"] or 0)), {"songs": 0, "air_h": 0.0, "heard_h": 0.0, "peak": 0, "hearts": 0, "from": 0, "to": 0})
            sec, a, b = r["seconds"] or 0, r["start"] or 0, r["end"] or 0
            d["songs"] += r["kind"] not in rr.SHORT
            d["air_h"] += sec / 3600
            d["heard_h"] += sec / 3600 * (a + b) / 2
            d["peak"] = max(d["peak"], a, b)
            d["hearts"] += r["hearts"] or 0
            if r["kind"] == "song" and r["how"] == "whole":
                d["from"] += a
                d["to"] += min(a, b)
        rows = [dict({k: round(v, 1) for k, v in d.items() if k not in ("from", "to")}, day=day, kept=round(100 * d["to"] / d["from"]) if d["from"] else None) for day, d in sorted(out.items())]
        top = sorted(((t, s) for t, s in self.stats(c).items() if s.get("n")), key=lambda x: (-(x[1].get("hearts") or 0), -x[1].get("love", 1), -x[1]["n"]))[:12]
        gate = self.gate()
        return {"days": rows[-days:], "top": [{"take": t, "title": gate.title(t)[0] or "", "n": s["n"], "hearts": s.get("hearts") or 0, "love": round(s.get("love", 1), 2)} for t, s in top]}

    # -- the owner's orders
    def post_station(self, d):
        ask = [x for x in ("bind", "proxy", "origins") if x in (d.get("stream") or {})] + (["donate"] if (d.get("page") or {}).get("donate") else [])
        twice = d.pop("sure", False) is True
        with self.lock:
            st, was = merge_station(self.station(), d), self.station()
            moved = [x for x in ("port", "bind") if st["stream"][x] != was["stream"][x]]
            held = self.port_free(st["stream"]["port"], st["stream"]["bind"]) if "port" in moved else None
            if held:                                               # said before it is saved, not when nobody can listen (HERESY 3575)
                return 409, {"error": held["say"], "port": held}
            if moved == ["port"] and not twice and self.beat("tower").get("listeners") and self.keeper()["up"]:
                return 409, {"error": "whoever listens now is cut off: the radio's addresses change", "ask": "sure", "listeners": self.beat("tower")["listeners"]}
            if ask and not twice and any(st["stream"].get(x) != was["stream"].get(x) for x in ("bind", "proxy", "origins")) or not twice and st["page"]["donate"]["url"] != was["page"]["donate"]["url"]:
                return 409, {"error": "said twice, so that nobody changes it in passing: send it again with sure", "ask": "sure",
                             "was": {"stream": {x: was["stream"][x] for x in ("bind", "proxy", "origins")}, "donate": was["page"]["donate"]}}
            self.save_station(st)
            ask += ["counter"] if st["page"].get("counter") != was["page"].get("counter") else []
            if ask:
                self.tell("changed for the public: " + ", ".join(ask))
                tw.log_line(f"[lab] the Radio: changed for the public: {', '.join(ask)}")
        self.start_threads()
        return 200, {"station": st}

    def post_channel(self, d):
        op, c = d.get("op") or "set", str(d.get("c") or "")
        fields = {k: v for k, v in (d.get("fields") or {}).items()}
        with self.lock:
            st = self.station()
            if op == "make":
                if len(self.ids()) >= CHANNELS_MAX:
                    raise ValueError(f"{CHANNELS_MAX} channels at most")
                name = _s(fields.get("name") or "", 60)
                c = c or re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:24].strip("-") or f"channel-{len(self.ids()) + 1}"
                if c in RESERVED:
                    c += "-1"
                while (self.cdir(c) / "channel.json").exists():
                    m = re.fullmatch(r"(.*?)-(\d+)", c)
                    c = f"{m.group(1)[:21]}-{int(m.group(2)) + 1}" if m else f"{c[:21]}-2"
                free = [x for x in COLOURS if x not in [self.channel(i)["colour"] for i in self.ids()]] or list(COLOURS)
                ch = dict(json.loads(json.dumps(CHANNEL)), id=c, colour=free[0], workspace="")
                ch = merge_channel(ch, dict(fields, name=name or "Channel"))
                self.save_channel(ch)
                st["order"] = [x for x in st["order"] if x != c] + [c]
                self.save_station(st)
                self.start_threads()
                self.busy["reserve_now"] = True
                return 200, {"channel": ch}
            if op == "order":
                st["order"] = [x for x in d.get("order") or [] if isinstance(x, str) and rp.CHANNEL_ID.fullmatch(x)][:CHANNELS_MAX]
                self.save_station(st)
                return 200, {"order": st["order"]}
            ch = self.channel(c)
            if op == "remove":
                if (self.orders().get("on") or {}).get(c) or self.now_of(c):
                    raise ValueError("this channel is on the air: switch it off first")
                dst = self.root / "removed" / f"{c}-{time.strftime('%Y%m%d-%H%M%S')}"
                dst.parent.mkdir(parents=True, exist_ok=True)
                os.replace(self.cdir(c), dst)                                 # its log and settings stay beside
                shutil.rmtree(dst / "reserve", ignore_errors=True)            # the stand-ins are copies, hundreds of megabytes; the takes stay in the Library
                st["order"] = [x for x in st["order"] if x != c]
                self.save_station(st)
                for k in (self.logs, self.stats_, self.pools):
                    k.pop(c, None)
                return 200, {"removed": c}
            if op != "set":
                raise ValueError("make, set, remove or order")
            if "gateway" in (fields.get("sound") or {}) or (fields.get("sound") or {}).get("chain") == "gateway":
                raise ValueError("the sound's own setting is /radio/chain: it matches the level first")
            was, ch = ch["admit"], merge_channel(ch, fields)
            if ch["admit"] == "new" and was != "new":                  # from here on every new song waits; what may play today was heard already
                marks, e = self.marks(), self.ear(c)
                no = self.rows(ch | {"admit": was}, marks)[2]
                e["known"] = {t for t in self.candidates(ch, marks) if (no.get(t) or {}).get("why") not in ("ear", "rejected")}
                self.save_ear(c, e)
            if (fields.get("dj") or {}).get("on") is True and self.dj.may(ch):      # said before he is on, not after
                raise ValueError(self.dj.may(ch))
            if "dj" in fields:
                self.dj.rest.pop(c, None)
            self.save_channel(ch)
        self.turn(c, weave="interlude" in fields)
        self.order(c, "plan")
        return 200, {"channel": ch}

    def post_air(self, d):
        c = d.get("c") or "all"
        ids = self.ids() if c == "all" else [c]
        if d.get("again") is True:                            # a newer edition of the air after an update: at the song's end, the listeners kept
            done = [i for i in ids if self.order(i, "stop", how="now" if d.get("now") is True else "song", again=True)]
            return (200, {"again": done, "say": "begun anew at the song's end"}) if done else (409, {"error": "this channel is not on the air"})
        on = _b(d.get("on"))
        with self.lock:
            for i in ids:
                self.channel(i)
            if on and not ids:
                raise ValueError("there is no channel yet: make one first")
            o = self.orders()
            now = dict(o.get("on") or {})
            for i in ids:
                now[i] = on
            rp.put_json(self.root / "run" / "orders.json", dict(o, on={k: v for k, v in now.items() if v}, how="now" if d.get("now") is True else "song", boot=rk.boot_id()), 0o600)
        self.start_threads()
        if on:
            for i in ids:
                try:
                    self.turn(i)
                except FileNotFoundError:
                    pass
            port = self.port_free()
            how = self.ensure_keeper()
        else:
            port, how = None, "off at the song's end" if d.get("now") is not True else "off"
        self.changed()
        return 200, {"on": ids if on else [], "say": how, "port": port}

    def port_free(self, want=None, bind=None):
        """whether the station's port (or the one it is to have) is held by somebody else, and what is free instead"""
        s = self.station()["stream"]
        want, host = want or s["port"], "127.0.0.1" if (bind or s["bind"]) == "local" else "0.0.0.0"
        if self.beat("tower").get("port") == want and self.keeper()["up"]:
            return None
        if radio_ports.free(want, host) or not any(radio_ports.heard(want, h) for h in {"127.0.0.1", host if host == "127.0.0.1" else home_address() or "127.0.0.1"}):      # free, or an outgoing line's for a moment: the tower waits for it
            return None
        by = self.holder(want)
        return {"taken": want, "by": by, "free": radio_ports.choose(want, [8010, 8020, 8030, 8001, 8002, 8003, 8040, 8050], host), "say": f"Port {want} is held by {by or 'another program'}."}

    def door(self):
        """why the tower that lives has no door: port_free() of the last three seconds, for a room that looks every second"""
        t, got = getattr(self, "door_", (None, None))
        if t is None or time.monotonic() - t > 3:
            got = self.port_free()
            self.door_ = (time.monotonic(), got)
        return got

    @staticmethod
    def holder(port):
        try:
            import winx
            pid = winx.listener_pid(port)
            return Path(winx.proc_exe(pid) or "").name if pid else ""
        except Exception:  # noqa: BLE001   a name is a courtesy
            return ""

    def anew(self, c):
        """the hand that takes the whole line out but what is mixed already and what the owner put in"""
        soon = set(self.now_of(c).get("soon") or [])
        return lambda items, pool: [i for i in items if i["id"] in soon or i.get("mine")]

    def post_plan(self, d):
        c, op = d.get("c"), d.get("op")
        self.channel(c)
        got = {}

        def at_of(items):
            to = d.get("to", "next")
            soon = set(self.now_of(c).get("soon") or [])
            first = next((k for k, i in enumerate(items) if i["id"] not in soon), len(items))     # what is mixed already stays where it is
            if to in ("next", "end"):
                return first if to == "next" else len(items)
            there, done = {i["id"] for i in items}, set(self.now_of(c).get("done") or [])       # the owner counts the rows he sees; the host's words are among them and are laid in anew afterwards (HERESY 3566)
            seen = [i for i in self.plan(c)["items"] if i["id"] in there or (i["kind"] == "voice" and i["id"] not in done)]
            return max(first, min(len(items), int(to) - sum(i["id"] not in there for i in seen[:max(0, int(to))])))
        if op == "add":
            t, kind = str(d.get("take") or ""), "jingle" if d.get("jingle") else "interlude" if d.get("interlude") is True else "song"
            if d.get("tag") is True:                                       # found in the whole Library: onto the channel for good, and into the line
                no = self.post_tag({"takes": [t], "channel": c, "to": "in"})[1]["no"]
                if no:
                    return 409, {"error": no[t]["say"], "why": no[t]["why"]}
            g = self.gate().may(t, c, kind, tag="in", sent=self.channel(c)["send"]["on"])
            if g["ok"] and self.unfit(t, kind):
                g = self.refusal(t, self.unfit(t, kind))
            if g["ok"] and (self.ear(c)["takes"].get(t) or {}).get("ok") is False:
                g = {"ok": False, "why": "rejected", "say": rp.SAY["rejected"]}
            if not g["ok"]:
                return 409, {"error": g["say"], "why": g["why"]}
            air = self.piece_of(t) if kind == "interlude" else self.air_of(t)
            if kind == "interlude" and air is None:
                raise ValueError("this take gives no interlude yet: mark it as one first")
            air = air or rp.prep(self.outputs / t, rp.chosen(self.outputs / t), self.timing(t))
            i = self.info(t)
            if i["cover"]:
                rp.cover(self.outputs / t, self.root / "covers" / f"{t}.jpg")
            item = {"id": secrets.token_hex(6), "kind": kind, "class": "yours", **({"air": air} if kind == "interlude" else {}), "take": t, "title": g["title"],
                    "seconds": round(rp.on_air(air, air["next_at"]), 1), "at": 0, "why": {"by": "you"}, "model": i["model"], "craft": i["craft"], "style": i["said"], "mood": i["mood"], "cover": f"{t}.jpg" if i["cover"] else "", "mine": True}
            if ((self.marks().get("radio") or {}).get(t) or {}).get(c) == "out":
                item["once"] = True                                            # taken off this channel, and wanted now all the same: it plays this once and stays off (HERESY 3575: «it plays next» was said, and the line dropped it)
            got["item"] = item

            def edit(items, pool):
                if kind == "song":                                             # its next airing in the line is moved, else it is heard twice within minutes (HERESY 3546)
                    soon = set(self.now_of(c).get("soon") or [])
                    k = next((k for k, i in enumerate(items) if i["take"] == t and i["kind"] == "song" and i["id"] not in soon and not i.get("mine")), None)
                    if k is not None:
                        items.pop(k)
                items.insert(at_of(items), item)
                return items
        elif op == "drop" and any(i["id"] == d.get("id") and i["kind"] == "voice" for i in self.plan(c)["items"]):
            self.dj.strike(self.channel(c), d["id"])
            return 200, {"items": self.plan(c)["items"]}
        elif op in ("move", "drop"):
            def edit(items, pool):
                k = next((k for k, i in enumerate(items) if i["id"] == d.get("id")), None)
                if k is None:
                    raise ValueError("this song has left the line already")
                i = items.pop(k)
                if op == "move":
                    items.insert(at_of(items), i)
                return items
        elif op in ("skip", "next"):
            r = self.order(c, "skip", why="skipped")
            return (200, {"ok": True}) if r else (409, {"error": "this channel is not on the air"})
        elif op == "again":                                            # the whole line dealt anew
            edit = self.anew(c)
        else:
            raise ValueError("add, move, drop, skip, next or again")
        new = self.turn(c, edit, True)
        self.order(c, "plan")
        self.changed()
        return 200, dict(got, items=new["items"])

    def post_tag(self, d):
        takes = [t for t in d.get("takes") or [] if isinstance(t, str) and not rp.lineage.bad_take(t)][:5000]
        to = d.get("to")
        if to not in ("in", "out", None):
            raise ValueError('to is "in", "out" or null')
        ids = self.ids()
        cs = ids if d.get("channel") == "all" else [str(d.get("channel") or "")]
        if any(c not in ids for c in cs):
            raise ValueError("there is no such channel")
        gate, ok, no, jingles = self.gate(), [], {}, self.station()["jingles"] or {}
        for t in takes:
            g = gate.may(t, cs[0] if cs else "", tag="in", sent=len(cs) == 1 and self.channel(cs[0])["send"]["on"]) if to == "in" else {"ok": (self.outputs / t).is_dir(), "why": "gone", "say": rp.SAY["gone"]}
            if g["ok"] and to == "in" and not any(t in (jingles.get(c) or []) for c in cs):
                w = self.unfit(t)
                g = self.refusal(t, w) if w else g
            if g["ok"]:
                ok.append(t)
            else:
                no[t] = {"why": g["why"], "say": g["say"]}
        with collection.LOCK:
            m = collection.load(self.config())
            r = m.setdefault("radio", {})
            for t in ok:
                x = dict(r.get(t) or {})
                for c in cs:
                    x.pop(c, None)
                    if to:
                        x[c] = to
                r[t] = x
                if not x:
                    r.pop(t)
            collection.save(self.config(), m)
        for c in cs if to == "out" else []:                                    # taken off again: what was asked for once goes too
            if any(i.get("once") and i["take"] in ok for i in self.plan(c)["items"]):
                self.turn(c, lambda items, pool: [i for i in items if not (i.get("once") and i["take"] in ok)])
        for c in cs if to == "in" and ok else []:                              # put on by hand: what the ear had put away is taken out again
            with self.lock:
                e = self.ear(c)
                back = [t for t in ok if (e["takes"].get(t) or {}).get("ok") is False]
                for t in back:
                    e["takes"][t] = {"ok": True, "why": "", "at": round(time.time())}
                if back:
                    self.save_ear(c, e)
        self.changed()
        return 200, {"tagged": ok, "no": no, "to": to, "channels": cs}

    def post_take(self, d):
        t, op = str(d.get("name") or (d.get("names") or [""])[0]), d.get("op")
        if rp.lineage.bad_take(t):
            raise ValueError("this is no take's name")
        if op == "never":
            r = self.post_tag({"takes": [t], "channel": d.get("c") or "all", "to": "out"})
            for c in self.ids() if not d.get("c") else [d["c"]]:
                if (self.now_of(c).get("now") or {}).get("take") == t:
                    self.turn(c)
                    self.order(c, "skip", why="never again")
            return r
        with self.lock:
            st = self.station()
            if op == "love":                                       # the owner's own thumb: the mark the Library knows
                collection.collection_post(self.config(), self.outputs, {"op": "rate", "names": [t], "value": 1 if d.get("on", True) else 0})
            elif op == "jingle":
                c = d.get("c")
                self.channel(c)
                rows = [x for x in st["jingles"].get(c) or [] if x != t]
                st["jingles"][c] = rows + ([t] if d.get("on", True) else [])
                self.save_station(st)
                self.turn(c, self.anew(c), True)                       # else it is heard when the standing line ends, and airs as a song till then
                self.order(c, "plan")
            elif op == "interlude":
                c = d.get("c")
                self.channel(c)
                rows = [x for x in st["interludes"].get(c) or [] if x != t]
                if d.get("on", True):
                    g = self.gate().may(t, c, "interlude", tag="in")
                    if not g["ok"]:
                        return 409, {"error": g["say"], "why": g["why"]}
                    air = rp.record(rp.prep(self.outputs / t, rp.chosen(self.outputs / t), self.timing(t)))
                    piece = radio_ear.interlude(self.outputs / t, air, rp.get_json(self.outputs / t / "request.json"), self.timing(t), given=d.get("piece"))
                    rp.put_json(self.root / "pieces" / f"{t}.json", piece, 0o600)
                    rows.append(t)
                st["interludes"][c] = rows
                self.save_station(st)
                if d.get("on", True):
                    self.turn(c, weave=True)
                    self.order(c, "plan")
                    self.changed()
                    return 200, {"ok": True, "piece": {k: piece.get(k) for k in ("cue_in", "next_at", "cue_out", "piece")}, "seconds": round(rp.on_air(piece, piece["next_at"]), 1)}
            elif op == "reserve":
                ch = self.channel(d.get("c"))
                rows = [x for x in ch["reserve"].get("takes") or [] if x != t]
                ch["reserve"]["takes"] = rows + ([t] if d.get("on", True) else [])
                self.save_channel(ch)
                self.busy["reserve_now"] = True
            elif op == "air_title":
                w = _s(d.get("title") or "", 140)
                p, broken = rp.take_card.private_terms(self.kit)
                if w and (broken or (p is not None and p.search(w))):
                    raise ValueError("a private name stands in this title")
                st["titles"].pop(t, None)
                if w:
                    st["titles"][t] = {"air_title": w}
                self.save_station(st)
            elif op == "vouch":
                many = [x for x in d.get("names") or [t] if isinstance(x, str) and not rp.lineage.bad_take(x) and (self.outputs / x).is_dir()][:5000]
                if d.get("on") is True and d.get("sure") is not True:
                    return 409, {"error": "what it was made from is gone, so only you can know: no unpublished voice sings here", "ask": "sure"}
                for x in many:
                    st["vouched"].pop(x, None)
                    if d.get("on") is True:
                        st["vouched"][x] = {"at": round(time.time()), "recipe": rp.recipe_mark(self.outputs / x)}
                self.save_station(st)
                g = self.gate()
                self.changed()
                return 200, {"ok": True, "still": {x: {"why": a["why"], "say": a["say"]} for x in many if not (a := g.may(x))["ok"]}}
            elif op == "rights":
                if d.get("on") is True and d.get("sure") is not True:
                    return 409, {"error": "you say you have the right to broadcast this", "ask": "sure"}
                many = [x for x in d.get("names") or [t] if isinstance(x, str) and not rp.lineage.bad_take(x)][:5000]      # one sentence may stand for a hundred ticked cards
                st["rights"] = [x for x in st["rights"] if x not in set(many)] + (many if d.get("on") is True else [])
                self.save_station(st)
            else:
                raise ValueError("never, love, jingle, interlude, reserve, air_title, rights or vouch")
        self.changed()
        return 200, {"ok": True}

    def why(self, take, c):
        ch, marks = self.channel(c), self.marks()
        g = self.gate(marks).may(take, c, sent=ch["send"]["on"])
        e, air = self.ear(c)["takes"].get(take), self.air_of(take)
        src = sorted(self.candidates(ch, marks).get(take) or [])
        rows = [r for r in self.read_logs(c)["rows"] if r.get("take") == take]
        ready, _, no = self.rows(ch, marks)
        if g["ok"] and take in no:
            g = {k: no[take].get(k) for k in ("ok", "why", "say", "warn", "title")}
        pool = rr.Pool(ready, ch, self.stats(c), time.time(), c).rows.get(take)
        return {"take": take, "gate": g, "from": src, "class": pool["cls"] if pool else None, "weight": round(pool["weight"], 2) if pool else None,
                "stats": self.stats(c).get(take) or {}, "airings": [{k: r.get(k) for k in ("at", "how", "seconds", "class")} for r in rows[-20:]], "tag": ((marks.get("radio") or {}).get(take) or {}).get(c), "ear": e,
                "vouched": self.gate().word(take), "silent": air and air.get("silent"), "cuts": air and [round(b - a, 1) for a, b in air["cuts"]]}

    def post_chain(self, d):
        """The chain chosen: the Digital Gateway's level is matched first, on a minute of the channel's own songs, then the air takes it at once."""
        c = d.get("c")
        ch = self.channel(c)
        if d.get("chain") == "hardware":
            raise Later()
        sound = {"chain": d.get("chain", ch["sound"]["chain"])}
        if "gateway" in d:
            sound["gateway"] = {k: v for k, v in (d["gateway"] or {}).items() if k not in ("match_db", "load")}
        new = merge_channel(ch, {"sound": sound})
        g = new["sound"]["gateway"]
        if new["sound"]["chain"] == "gateway" and "match_db" not in g:
            files = [str(self.cdir(c) / "reserve" / r["file"]) for r in self.stands(c)][:12]
            if not files:
                files = [str(rp.path_ok(self.outputs / i["take"], (self.air_of(i["take"]) or {}).get("path") or "")) for i in self.plan(c)["items"][:12]]
            if not files:
                raise ValueError("there is no song yet to match the level on")
            p = self.root / "run" / f".gate-{secrets.token_hex(4)}.json"
            rp.put_json(p, g)
            try:
                r = subprocess.run([sys.executable, str(HERE / "gate_stream.py"), "match", str(p)] + files, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
                if r.returncode:
                    raise ValueError("the gateway could not be matched: " + failwords.cause(r.stderr, "?", code=r.returncode))
                m = json.loads(r.stdout)
            finally:
                p.unlink(missing_ok=True)
            if m["load"] > 0.7:
                raise ValueError(f"this machine would need {m['load']:.0%} of a core for it: too slow for the air")
            g.update(m)
        with self.lock:
            cur = self.channel(c)
            cur["sound"].update(new["sound"])
            self.save_channel(cur)
        r = self.order(c, "chain", again=d.get("again") is True)
        return 200, {"sound": new["sound"], "air": r}

    def log(self, c, day=""):
        k, name = self.read_logs(c), f"{day}.jsonl"
        if day and name not in k["at"]:                                    # an older day: read for this once, with the day after it, where its last sums stand
            files = sorted((self.cdir(c) / "air").glob("*.jsonl"))
            i = next((i for i, p in enumerate(files) if p.name == name), None)
            k = self.log_read(files[i:i + 2], None) if i is not None else k
        rows = [r for r in k["rows"] if not day or time.strftime("%Y-%m-%d", time.localtime(r.get("at") or 0)) == day]
        out = []
        for r in rows[-3000:]:
            sums = list(k["heard"].get(r.get("air"), {}).values())
            out.append(dict({x: r.get(x) for x in ("at", "take", "title", "kind", "class", "why", "how", "seconds")}, start=sum(s.get("start") or 0 for s in sums) if sums else sum((r.get("from") or {}).values()),
                            end=sum(s.get("end") or 0 for s in sums) if sums else sum((r.get("to") or {}).values()), hearts=sum(s.get("hearts") or 0 for s in sums)))
        return out

    def log_csv(self, c, day=""):
        f = io.StringIO()
        w = csv.writer(f)
        w.writerow(["time", "title", "kind", "class", "seconds", "how it ended", "listeners at the start", "listeners at the end", "hearts"])
        for r in self.log(c, day):
            t = str(r["title"] or "")
            w.writerow([time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(r["at"] or 0)), "'" + t if t[:1] in "=+-@" else t, r["kind"], r["class"], r["seconds"], r["how"], r["start"], r["end"], r["hearts"]])
        return f.getvalue()

    # -- the public side
    def post_feed(self, d):
        import radio_feed
        if self.scope and d.get("on"):
            raise ValueError("a test page's station is never fed to a server")
        with self.lock:
            st = self.station()
            f = dict(st["stream"]["feed"])
            if "url" in d or "on" in d or "plain" in d:
                if d.get("sure") is not True:
                    return 409, {"error": "said twice, so that nobody changes it in passing: send it again with sure", "ask": "sure", "was": f}
            if "plain" in d:
                f["plain"] = _b(d["plain"])
            if "url" in d:
                u = str(d["url"] or "").strip().rstrip("/")
                if u and not radio_feed.url_ok(u, f["plain"]):
                    raise ValueError("the server's address is https://radio.example.org, with no name or password in it")
                f["url"] = u
            token = None
            if d.get("new") is True:
                token = secrets.token_urlsafe(32)
            elif d.get("token"):
                token = str(d["token"]).strip()
                if not re.fullmatch(r"[A-Za-z0-9_-]{24,200}", token):
                    raise ValueError("a token is 24 letters, digits, - and _ at least")
            if token:
                p = self.root / "edge-token"
                p.unlink(missing_ok=True)
                fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
                os.write(fd, token.encode())
                os.close(fd)
            if "on" in d:
                f["on"] = _b(d["on"])
                if f["on"] and not (f["url"] and (self.root / "edge-token").is_file()):
                    raise ValueError("the server's address and the token come first")
            st["stream"]["feed"] = f
            self.save_station(st)
            tw.log_line(f"[lab] the Radio's feed: {'on' if f['on'] else 'off'}" + (", a new token" if token else ""))
        return 200, {"feed": f, **({"token": token} if d.get("new") is True else {})}

    def send_state(self, c, ch, pool):
        """how a channel stands with another station: whether it is sent, whether the line is up, and how many songs stay at home for it, and why"""
        s, j = ch["send"], self.beat("send." + c) if ch["send"]["on"] else {}
        up = bool(j.get("pid")) and rk.alive(j["pid"]) if j else False
        return {"on": s["on"], "url": s["url"], "mount": s["mount"], "user": s["user"], "kbps": s["kbps"], "artist": s["artist"], "password": (self.root / "send" / c).is_file(), "up": up and j.get("up") is True,
                "say": j.get("say") or "" if up else "", "since": j.get("since") if up else None, "at_home": pool.get("at_home") or 0, "at_home_by": pool.get("at_home_by") or {}}

    def post_send(self, d):
        """another station: the address, the place on it, the name and the password; on and off. Asked twice, for the owner answers there for his songs"""
        import radio_send
        c = str(d.get("c") or "")
        ch = self.channel(c)
        if self.scope and d.get("on") is True:
            raise ValueError("a test page's station is never sent to another")
        s = dict(ch["send"])
        if "url" in d:
            s["url"] = str(d["url"] or "").strip().rstrip("/")
            if s["url"]:
                radio_send.address(s["url"])
        if "mount" in d:
            s["mount"] = "/" + str(d["mount"] or "").strip().lstrip("/") if str(d["mount"] or "").strip() else ""
            if s["mount"] and not radio_send.MOUNT.fullmatch(s["mount"]):
                raise ValueError("the place on the other station (mountpoint) is written /live")
        if "user" in d:
            s["user"] = _s(d["user"] or "source", 60) or "source"
            if ":" in s["user"]:
                raise ValueError("a name with no colon in it")
        if "artist" in d:
            s["artist"] = _s(d["artist"] or "", 80)
        if "kbps" in d:
            if d["kbps"] not in (128, 192):
                raise ValueError("128 or 192")
            s["kbps"] = d["kbps"]
        if "on" in d:
            s["on"] = _b(d["on"])
        word, p = str(d.get("password") or "").strip(), self.root / "send" / c
        if word and (len(word) > 200 or not word.isprintable()):
            raise ValueError("this password does not read")
        if s["on"] and not (s["url"] and s["mount"] and (word or p.is_file())):
            raise ValueError("the other station's address, the place on it and the password come first")
        if s["on"] and d.get("sure") is not True and (not ch["send"]["on"] or any(s[k] != ch["send"][k] for k in ("url", "mount"))):
            rows, _, no = self.rows(ch | {"send": dict(s, on=True)})
            k = self.kept_off(no)
            return 409, {"error": "this channel will be heard on another station too, and there you answer for your songs yourself", "ask": "sure", "at_home": k["at_home"], "at_home_by": k["at_home_by"],
                         "songs": len([r for r in rows if r["kind"] == "song"])}
        if word:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.unlink(missing_ok=True)
            fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            os.write(fd, word.encode("utf-8"))
            os.close(fd)
        with self.lock:
            cur = self.channel(c)
            was, cur["send"] = cur["send"]["on"], s
            self.save_channel(cur)
        if was != s["on"]:
            tw.log_line(f"[lab] the Radio: {c} is {'sent to another station' if s['on'] else 'no longer sent to another station'}")
            self.busy["reserve_now"] = True
        self.turn(c)
        self.order(c, "plan")
        return 200, {"send": self.send_state(c, self.channel(c), self.pools.get(c) or {})}

    def send_test(self, d):
        import asyncio
        import radio_send
        c = str(d.get("c") or "")
        ch, p = self.channel(c), self.root / "send" / c
        if not (ch["send"]["url"] and ch["send"]["mount"] and p.is_file()):
            raise ValueError("the other station's address, the place on it and the password come first")
        if self.beat("send." + c).get("up") is True and ch["send"]["on"]:
            return 200, {"ok": True, "say": "the other station has our sound now"}
        ok, say = asyncio.run(radio_send.test(ch["send"], p.read_text(encoding="utf-8"), {"name": ch["name"], "line": ch["line"], "genre": ch["genre"], "kbps": ch["send"]["kbps"]}))
        return 200, {"ok": ok, "say": say}

    def feed_test(self, d):
        """asks the edge for its sums with the token: whether the road is whole"""
        import radio_feed
        u = str(d.get("url") or self.station()["stream"]["feed"]["url"] or "").rstrip("/")
        if not radio_feed.url_ok(u, self.station()["stream"]["feed"]["plain"]):
            raise ValueError("an https address is wanted")
        try:
            token = (self.root / "edge-token").read_text(encoding="ascii").strip()
        except OSError:
            raise ValueError("there is no token yet") from None
        code, body = fetch(u + "/feed/sums", {"Authorization": "Bearer " + token})
        ok = code == 200 and body.lstrip().startswith(b"{")
        return 200, {"ok": ok, "say": "the server answers and knows the token" if ok else body.decode("utf-8", "replace")[:200] if code == 0 else radio_feed.words_of(code, body)}

    def reach(self, url):
        """from here, what the public address answers: the radio's page, and nothing of the Studio"""
        import radio_feed
        if not radio_feed.url_ok(url, True):
            raise ValueError("an address is wanted: https://radio.example.org")
        url, rows, bad = url.rstrip("/"), [], []
        for p, want in (("/healthz", 200), ("/channels.json", 200), ("/props", 404), ("/lab/health", 404), ("/settings", 404), ("/feed/sums", 404)):
            code, body = fetch(url + p, {})
            rows.append({"path": p, "code": code, "ok": code == want, "say": body.decode("utf-8", "replace")[:120] if code == 0 else ""})
            if want == 404 and code not in (404, 0):
                bad.append(p)
        return {"rows": rows, "ok": all(r["ok"] for r in rows), "danger": bad,
                "say": f"The Studio itself answers strangers at this address ({', '.join(bad)}): take the proxy off at once, it stands before the wrong port" if bad else "",
                "curl": "for p in 7777 7443 7780 7781 41870; do curl -m 3 http://ADDRESS-OF-THIS-MACHINE:$p/ && echo \"port $p answers\"; done"}


def fetch(url, headers):
    class Stay(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *a):
            return None
    try:
        r = urllib.request.build_opener(Stay).open(urllib.request.Request(url, headers=dict(headers, **{"User-Agent": "ruach-radio"})), timeout=8)
        return r.status, r.read(65536)
    except urllib.error.HTTPError as e:
        return e.code, e.read(65536)
    except (OSError, ValueError) as e:
        return 0, str(getattr(e, "reason", e)).encode()


# ------------------------------------------------------------------ the routes
STATIONS, CTX = {}, {}
_LOCK = threading.Lock()


def setup(kit, outputs, config_dir):
    CTX.update(kit=kit, outputs=outputs, config=config_dir)


def at(scope=""):
    scope = (scope or "").strip()
    if scope and not re.fullmatch(r"[A-Za-z0-9_-]{1,32}", scope):
        raise ValueError("bad scope")
    with _LOCK:
        if scope not in STATIONS:
            for k in [k for k, s in STATIONS.items() if k and not s.here()][:-20]:      # names only looked at leave nothing behind
                del STATIONS[k]
            STATIONS[scope] = Station(CTX["kit"], CTX["outputs"], CTX["config"], scope)
        return STATIONS[scope]


def start():
    """at the lab's start: a station that is there is taken up again; without one nothing runs"""
    s = at("")
    if s.here() and s.ids():
        n = 0
        for c in s.ids():
            n += len(s.read_logs(c)["rows"])
        s.start_threads()
        # HERESY 3547: after a reboot orders() has nobody on the air; «start with the Studio» is obeyed by the keeper, which somebody has to start where no service does
        o = rp.get_json(s.root / "run" / "orders.json") if s.station()["autostart"] is True else s.orders()
        on = [c for c, v in (o.get("on") or {}).items() if v]
        if on and not s.keeper()["up"]:
            tw.log_line("[lab] the Radio: " + s.ensure_keeper())
        tw.log_line(f"[lab] the Radio: {len(s.ids())} channel(s), {len(on)} on the air, {n} songs in the log")
    return s


class File:
    """an answer that is no JSON"""

    def __init__(self, data, ctype, name="", more=()):
        self.data, self.type, self.name, self.more = data, ctype, name, list(more)


class Sound:
    """an answer that is a file on the disk, sent whole or by the Range that is asked"""

    def __init__(self, path, ctype):
        self.path, self.type = path, ctype


KEYED_GET = {"names", "dj", "dj/ear", "hear", "tray", "look", "ready", "nginx", "edge.tar.gz", "reach"}      # his ear before the air, and what he makes for his own server: not every guest's
KEYED = {"station", "channel", "air", "plan", "tag", "take", "ear", "logo", "send", "send/test", "chain", "feed", "feed/test", "author", "dj", "live", "mic", "mute", "forget"}
LATER = {"author", "live", "mic"}


def handle(method, route, q, body, headers, peer):
    """(code, answer, cookie) of a route (the words after /radio/), for a caller at `peer`"""
    s = at(q.get("scope", ""))
    local = own_address(peer)
    key = local or s.keys.knows(s.keys.given(headers, body)) or s.keys.knows(s.keys.given({}, body))      # a cookie of another Studio on this host does not hide a good key
    c = q.get("c", "")
    if method == "POST":
        body = {k: v for k, v in (body if isinstance(body, dict) else {}).items() if k != "key"}
        if route == "pair":
            k = s.keys.pair(body.get("code"), body.get("name") or "")
            return 200, {"ok": True, "key": k}, k
        if route == "switch":                                     # a setting of the Studio like any other; it puts nothing on the air and takes nothing off
            if s.scope and not key:                                # a guest makes no station of another name: each would be a folder
                return 401, {"error": "the owner's key is wanted", "ask": "pair"}, None
            return (*s.switch(body.get("on")), None)
        if route not in KEYED:
            return 404, {"error": "unknown path"}, None
        if not key:
            return 401, {"error": "this device has no key to the station yet: the Studio's own machine shows six digits (Radio, this device)", "ask": "pair"}, None
        if route in LATER:
            raise Later()
        if route == "forget":
            s.keys.forget_all()
            return 200, {"ok": True}, None
        f = {"station": s.post_station, "channel": s.post_channel, "air": s.post_air, "plan": s.post_plan, "tag": s.post_tag, "take": s.post_take, "chain": s.post_chain,
             "feed": s.post_feed, "feed/test": s.feed_test, "ear": s.post_ear, "logo": s.post_logo, "send": s.post_send, "send/test": s.send_test, "dj": s.post_dj}.get(route)
        if f is None:
            return 404, {"error": "unknown path"}, None
        return (*f(body), None)
    if route in ("", "state"):
        return 200, s.state(key, local), None
    if route == "switch":
        import radio_room
        return 200, {"on": s.shown(), "port": radio_room.port(), "air": [c for c in s.ids() if s.now_of(c)], "key": key}, None
    if route in KEYED_GET and not key:
        return 401, {"error": "the owner's key is wanted", "ask": "pair"}, None
    if route in ("edge.tar.gz", "cover", "wave") and not s.here():                  # these write: a name nobody made a station of leaves no folder behind
        return 404, {"error": "there is no station yet"}, None
    if route == "dj":
        return 200, s.dj.look(s.channel(c)), None
    if route == "dj/ear":
        p = Path((s.dj.ears.get(c) or {}).get("file") or "/")
        return (200, Sound(p, "audio/wav"), None) if p.is_file() else (404, {"error": "there is nothing of his to hear yet"}, None)
    if route in ("hear", "tray", "look", "ready"):
        if route == "tray":
            return 200, s.tray(c, q.get("rejected") == "1"), None
        if route == "look":
            return 200, s.look(q.get("take", ""), c), None
        if route == "ready":
            return 200, radio_found.ready(s, c, q.get("url", "")), None
        a, b = s.hear(q)
        return (200, Sound(a, b), None) if isinstance(a, Path) else (200, File(a, "audio/wav", more=[("X-Radio-Joint", str(b))]), None)
    if route == "names":
        return 200, s.names(c), None
    if route == "songs":
        return 200, s.songs(q), None
    if route == "lists":
        return 200, s.lists(), None
    if route == "wave":
        return 200, s.wave(q.get("take", "")), None
    if route == "numbers":
        return 200, s.numbers(c, max(1, min(LOG_DAYS, int(q.get("days") or 14)))), None
    if route == "pair":
        return (200, s.keys.show(), None) if local else (200, {"key": key, "say": "the six digits stand on the Studio's own machine"}, None)
    if route == "station":
        return 200, {"station": {k: v for k, v in s.station().items() if key or k not in ("rights", "vouched", "own_voices")}}, None
    if route == "channel":
        seen = lambda x: x if key else dict(x, send={"on": x["send"]["on"]})          # noqa: E731   where the owner sends his sound is his own matter
        return 200, {"channel": seen(s.channel(c))} if c else {"channels": [seen(s.channel(i)) for i in s.ids()]}, None
    if route == "plan":
        j = s.now_of(c)
        done = set(j.get("done") or []) | ({j["now"]["id"]} if j.get("now") else set())
        stands = s.stands(c)
        return 200, {"now": j.get("now"), "items": [dict({k: v for k, v in i.items() if k not in ("words", "air", "file", "wave", "style_line")}, soon=i["id"] in (j.get("soon") or [])) for i in s.plan(c)["items"] if i["id"] not in done],
                     "was": s.log(c)[-12:], "standins": [dict({k: r.get(k) for k in ("take", "title", "seconds")}, cover=bool(r.get("cover"))) for r in stands]}, None
    if route == "takes":
        return 200, s.takes(), None
    if route == "why":
        return 200, s.why(q.get("take", ""), c), None
    if route == "log":
        day = q.get("day", "") if re.fullmatch(r"\d{4}-\d\d-\d\d", q.get("day", "")) else ""
        if q.get("csv") == "1":
            return 200, File(("\ufeff" + s.log_csv(c, day)).encode("utf-8"), "text/csv; charset=utf-8", f"radio-{s.cdir(c).name}{'-' + day if day else ''}.csv"), None
        return 200, {"rows": s.log(c, day), "days": sorted(p.stem for p in (s.cdir(c) / "air").glob("*.jsonl"))}, None
    if route == "stats":
        marks = s.gate()
        return 200, {"takes": [dict(v, take=t, title=marks.title(t)[0] or "") for t, v in sorted(s.stats(c).items(), key=lambda x: -x[1].get("love", 1))]}, None
    if route == "chain":
        import digital_gate
        return 200, {"characters": list(digital_gate.CHARS), "defaults": digital_gate.DEFAULTS, "common": digital_gate.COMMON, "ranges": digital_gate.RANGES,
                     "channels": {i: s.channel(i)["sound"] for i in s.ids()}}, None
    if route == "nginx":
        d, w = q.get("domain", ""), q.get("where", "edge")
        port = s.station()["stream"]["port"]
        return 200, {"conf": radio_nginx.conf(d, w, 8000 if w == "edge" else port, q.get("upstream", "")), "unit": radio_nginx.unit(d) if w == "edge" else ""}, None
    if route == "edge.tar.gz":
        return 200, File(radio_nginx.bundle(rk.Keeper.public(_Dirs(s.root), s.root / "public"), q.get("domain", "")), "application/gzip", "ruach-radio-edge.tar.gz"), None
    if route == "reach":
        return 200, s.reach(q.get("url", "")), None
    if route == "logo":
        p = s.root / "public" / "logo.png"
        return (200, File(p.read_bytes(), "image/png"), None) if p.is_file() else (404, {"error": "no picture"}, None)
    if route == "cover":
        t = q.get("take", "")
        p = s.root / "covers" / f"{t}.jpg"
        if rp.lineage.bad_take(t) or not (p.is_file() or rp.cover(s.outputs / t, p)):
            return 404, {"error": "no cover"}, None
        return 200, File(p.read_bytes(), "image/jpeg"), None
    return 404, {"error": "unknown path"}, None


class _Dirs:
    """what Keeper.public wants to know"""

    def __init__(self, root):
        self.run_dir = Path(root) / "run"
        self.run_dir.mkdir(parents=True, exist_ok=True)


def answer(method, route, q, raw, headers, peer):
    """handle(), its errors said in words: (code, bytes, type, more headers)"""
    cookie = None
    try:
        body = json.loads(raw.decode("utf-8")) if raw else {}
        code, out, cookie = handle(method, route, q, body, headers, peer)
    except Later:
        code, out = 501, {"error": "this comes with a later stage of the Radio", "later": True}
    except FileNotFoundError as e:
        code, out = 404, {"error": said(e)}
    except (ValueError, KeyError, TypeError, AttributeError) as e:
        code, out = 400, {"error": str(e) if isinstance(e, ValueError) else f"this order does not read ({type(e).__name__}: {e})"}
    except (OSError, subprocess.SubprocessError) as e:
        code, out = 500, {"error": "The Studio's disk is full: this was not saved" if getattr(e, "errno", 0) == errno.ENOSPC else said(e)}
    more = [("Cache-Control", "no-store")]
    if cookie:
        more.append(("Set-Cookie", f"{Keys.COOKIE}={cookie}; Path=/; Max-Age=34560000; HttpOnly; SameSite=Strict"))
    if isinstance(out, Sound):
        return code, out.path, out.type, more
    if isinstance(out, File):
        more += out.more
        if out.name:
            more.append(("Content-Disposition", f'attachment; filename="{out.name}"'))
        return code, out.data, out.type, more
    return code, json.dumps(out, ensure_ascii=False).encode("utf-8", "replace"), "application/json; charset=utf-8", more      # half a letter in a refusal is a «?», and the answer still goes


def http(h, method, path, q, body):
    """the lab's own door (lab.py): the engine names its visitor in X-Remote-Addr; a caller on this machine's loopback without it is this machine"""
    peer = h.client_address[0].replace("::ffff:", "")
    if own_address(peer):                                     # the engine stands on this machine; a word like this from another one is worth nothing
        peer = (h.headers.get("X-Remote-Addr") or peer).replace("::ffff:", "")
    code, data, ctype, more = answer(method, path[len("/radio"):].strip("/"), q, body, h.headers, peer)
    if isinstance(data, Path):
        return byte_ranges.send(h, data, ctype, cache="private, no-cache")
    h.send_response(code)
    h.send_header("Content-Type", ctype)
    for k, v in more:
        h.send_header(k, v)
    h.send_header("Content-Length", str(len(data)))
    h.end_headers()
    h.wfile.write(data)
