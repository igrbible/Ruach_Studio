#!/usr/bin/env python3
"""HERESY 3519 · the Radio's tower (heresy: radio/DESIGN.md §9, §10): the only part strangers reach. One file, Python's own library, at home and on a
rented server alike. It knows nothing of the Studio, the lab or the engine, and never calls anybody: the airs (or, on an edge, the home machine's
radio_feed.py) come to it with sound, titles, covers and stand-ins, and it answers them with sums.

    GET  / · /CHANNEL                 the public page                      GET /CHANNEL/live.mp3 · live-192.mp3    the stream (ICY titles when asked)
    GET  /CHANNEL/listen.m3u, .pls    for players                          GET /CHANNEL/now.json · /channels.json  what sounds; readable from any site
    GET  /CHANNEL/words/AIRING        the words of one of the last songs   GET /CHANNEL/app.webmanifest            the page as an app, under the station's name
    GET  /CHANNEL/style/AIRING        the style it was sung from, where the owner shows it
    GET  /events?c=CHANNEL[&w=WORD]   the same as it changes (SSE)         GET /cover/ID                           a cover, its id new at every airing
    POST /CHANNEL/love {"w", "a"}     a heart                              GET /healthz                            alive
    GET  /status-json.xsl, /status.xsl   the state in Icecast's form, for registers and their robots · the same for a person's eye
    PUT  /feed/CHANNEL · GET /feed/sums   an edge only, with the token     everything else: 404. No file's path is ever made from a request
The public page asks no other site for anything, but the visits' counter its owner has set (HERESY 3583, counter_of below), and says so then.

  at home   radio_tower.py --port 8000 --bind 127.0.0.1 --token-file F --beat FILE --public DIR [--seats N] [--wall] [--proxy ADDRESS]
  an edge   radio_tower.py --edge --port 8000 --bind 127.0.0.1 --proxy 127.0.0.1 --token-file F --store DIR --public DIR [--seats N]

Sound is cut on MP3 frames only (48 kHz, 24 ms each, no reservoir: every frame stands alone). Three seconds without an air: the channel's stand-ins,
encoded in the same shape long before, then silence; a living connection never hears dead air. No list of who listens is kept: a network is a hash under
a key that lives a day in memory; the sums hold numbers alone.
The page's files are read again by themselves when they change: no player is cut off for a new colour. A channel that is sent to another station too is
taken from here by radio_send.py, on this machine and with the token: what may not go there it gets as silence.
--wall (Linux): before it opens a door the tower shuts itself in with Landlock: it reads its page's files and Python, writes only its own store, and may
open no connection to any port of any machine, this one's other services among them."""
import argparse
import asyncio
import collections
import ctypes
import hashlib
import hmac
import ipaddress
import json
import os
import re
import secrets
import socket
import struct
import sys
import tempfile
import time
import unicodedata
import urllib.parse

VERSION = 1
FRAME_S = 0.024                                       # an MP3 frame at 48 kHz: 1152 samples
RATES = (128, 192)
RING_S, BURST_S = 30.0, 6.0
QUIET_S = 3.0                                         # nothing from an air for this long: the stand-ins
COUNT_S, HEART_S, OLD_S = 10.0, 45.0, 600.0            # sound heard before one counts; before a heart; before leaving says anything
WORD_S = 120.0                                        # a word lives this long after its stream broke
LATE_S = 30.0                                         # a listener hears late: so long after its end an airing's sums are told
LOVE_S = 300.0                                        # and so long a heart is still taken for it, from the page's list of the last songs (HERESY 3565)
NET_HEARTS = NET_WORDS = 3
ADDRESS_MAX = 50
NET_PAGES = 200                                       # words one network may hold; past them its oldest that nobody uses goes
CLOSE_S = 45.0                                        # an answer that is not taken in this time is dropped with its line
HEAD_MAX, BODY_MAX, HEAD_WAIT = 8192, 1024, 10.0
PORT_WAIT_S = 75.0                                    # a line that ended keeps its port for a minute yet
ICY_EVERY = 16000
STANDINS_MAX, STANDIN_BYTES, CHANNEL_BYTES = 64, 30_000_000, 400_000_000
CHANNELS_MAX = 12
COVERS_KEPT = 16
CAPS = {b"H": 4096, b"P": 16384, b"S": 65536, b"s": 65536, b"N": 32768, b"C": 400_016, b"L": 65536, b"R": 70_000, b"B": 64, b"X": 64, b"U": 16384}
CHANNEL_ID = re.compile(r"[a-z0-9-]{1,24}")
HEX = re.compile(r"[0-9a-f]{8,64}")
SHAPE = re.compile(r"[0-9a-z]{160,240}")               # HERESY 3586: a song's shape, a letter for each piece of it, 0 the quietest, z the loudest
STYLE_MAX = 1200
NEXT_MAX = 5                                          # HERESY 3590: so many songs of what comes next
# what the owner's public/ folder may bring to the world: these names, read into memory at the start, and nothing else
FILES = {"index.html": "text/html; charset=utf-8", "page.js": "text/javascript; charset=utf-8", "scenes.js": "text/javascript; charset=utf-8",
         **{f"face-{a}.woff2": "font/woff2" for a in ("title-latin", "title-cyrillic", "title-greek", "key-latin", "key-cyrillic", "key-greek", "text-latin", "text-cyrillic")},
         "page.css": "text/css; charset=utf-8",
         "words.json": "application/json; charset=utf-8", "styles.json": "application/json; charset=utf-8", "card.jpg": "image/jpeg", "theme.json": "application/json; charset=utf-8", "theme.css": "text/css; charset=utf-8",
         "logo.svg": "image/svg+xml", "logo.png": "image/png", "logo.webp": "image/webp", "icon.png": "image/png", "icon-512.png": "image/png",
         "background.jpg": "image/jpeg", "background.webp": "image/webp", "title.woff2": "font/woff2", "text.woff2": "font/woff2",
         "about.html": "text/html; charset=utf-8", "favicon.ico": "image/x-icon", "robots.txt": "text/plain; charset=utf-8"}
FILE_MAX = 4_000_000
CSP = ("default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; media-src 'self'; connect-src 'self'; font-src 'self'; manifest-src 'self'; "
       "base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
# HERESY 3565: the drawn scenes a song without a cover may get, by its mood; the page draws them (scenes.js KINDS, in this order): sea, city, staff, hills, flame, arch, dunes, disc
SCENES = {"hard": (4, 1, 7, 6), "night": (1, 7, 0, 4), "folk": (3, 6, 4, 0), "sacred": (5, 3, 4, 0), "calm": (0, 3, 2, 5), "classic": (2, 5, 0, 3), "east": (6, 5, 0, 3), "": (0, 1, 2, 3, 4, 5, 6, 7)}
COUNTS = ("three", "always", "never")                  # when the number of listeners is told: from three up as shipped
LEVEL_FRAMES = 4                                       # a level for the page's movement every 96 ms
SILENT = {k: b"\xff\xfb" + bytes([{128: 0x94, 192: 0xB4}[k], 0x44]) + b"\0" * (3 * k - 4) for k in RATES}      # an empty frame: decodes to silence


def log_line(words):
    """a line into the log. On a full disk it is lost and nothing stops for it: a print that raised there ended for good the thread it was said in"""
    try:
        print(words, file=sys.stderr, flush=True)
    except (OSError, ValueError):
        pass


# ------------------------------------------------------------------ the wire: between the airs, the feed and a tower
def pack(kind, payload):
    if len(payload) > CAPS[kind]:
        raise ValueError("a message over its size")
    return kind + struct.pack(">I", len(payload)) + payload


def pack_json(kind, obj):
    return pack(kind, json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))


def pack_sound(kbps, first, frames, live=True):
    return pack(b"S" if live else b"s", struct.pack(">HQ", kbps, first) + frames)


def frame_ok(b, at=0):
    """a whole MPEG-1 layer III frame of 48 kHz begins here → its length, or 0"""
    if len(b) - at < 4 or b[at] != 0xFF or b[at + 1] & 0xFE != 0xFA or (b[at + 2] >> 2) & 3 != 1:
        return 0
    return {9: 384, 11: 576}.get(b[at + 2] >> 4, 0)


def level(b, at=0):
    """how loud a frame is, 0 to 63 in steps of 1.5 dB, read from its own side information (global_gain, the louder of its four parts): nothing is decoded"""
    x = int.from_bytes(b[at + (4 if b[at + 1] & 1 else 6):at + (36 if b[at + 1] & 1 else 38)], "big")
    top = 0
    for k in range(4):                                     # 20 bits of the frame's own, then 59 for each of two granules by two channels: a length of 12, 9 of values, then the gain
        if x >> (256 - 20 - 59 * k - 12) & 0xFFF:
            top = max(top, x >> (256 - 20 - 59 * k - 29) & 0xFF)
    return max(0, min(63, top - 150))


def frames_ok(b, size=0):
    """b is whole frames and nothing else (all of one size, when it is given)"""
    at = 0
    while at < len(b):
        n = frame_ok(b, at)
        if not n or (size and n != size):
            return False
        at += n
    return at == len(b)


# ------------------------------------------------------------------ words from outside
def text(v, most):
    s = "".join(" " if unicodedata.category(c) in ("Cc", "Zl", "Zp") else c for c in str(v if v is not None else "")[:most * 2]
                if unicodedata.category(c) not in ("Cf", "Cs", "Co"))
    return re.sub(r"\s+", " ", s).strip()[:most]


def lines(v, most):
    return "\n".join(text(x, 300) for x in str(v or "")[:most * 2].splitlines())[:most].strip()


def contact(v):
    """how the owner may be reached: a mail address or an https page, or "" for anything else"""
    v = text(v, 200)
    return v if re.fullmatch(r"[A-Za-z0-9._%+-]{1,64}@(?:[A-Za-z0-9-]{1,63}\.)+[A-Za-z]{2,24}", v) or re.fullmatch(r"https://[A-Za-z0-9.-]+(?::\d+)?(?:/[A-Za-z0-9._~!$&()*+,;=:@%/?#-]*)?", v) else ""


def number(v, lo, hi, other=0.0):
    try:
        x = float(v)
    except (TypeError, ValueError):
        return other
    return min(hi, max(lo, x)) if x == x else other


# HERESY 3583: the owner's counter of visits on the public page (Umami and four more). Of a snippet only an address and these fields are kept (radio_count.py reads it);
# the tag is written anew, every value escaped, and the page's policy opens by the very origins it needs. Which attribute makes it whose, and what each may hold:
COUNTERS = {"data-website-id": "Umami", "data-domain": "Plausible", "data-goatcounter": "GoatCounter", "data-cf-beacon": "Cloudflare Web Analytics", "data-site": "Fathom"}
_YES, _HOSTS, _SITE, _WORD = re.compile("true|false"), re.compile(r"[A-Za-z0-9.,:* _-]{1,300}"), "an address", "a word of the owner's"
COUNTER_SET = {"Umami": {"data-website-id": re.compile(r"[A-Za-z0-9-]{1,64}"), "data-host-url": _SITE, "data-domains": _HOSTS, "data-tag": _WORD, "data-auto-track": _YES, "data-auto-pageview": _YES,
                         "data-do-not-track": _YES, "data-exclude-search": _YES, "data-exclude-hash": _YES, "data-performance": _YES, "data-fetch-credentials": re.compile("omit|same-origin|include")},
               "Plausible": {"data-domain": _HOSTS, "data-api": _SITE},
               "GoatCounter": {"data-goatcounter": _SITE, "data-goatcounter-settings": {"allow_local": bool, "allow_frame": bool, "no_events": bool}},
               "Cloudflare Web Analytics": {"data-cf-beacon": {"token": re.compile(r"[A-Za-z0-9]{8,64}"), "spa": bool}},
               "Fathom": {"data-site": re.compile(r"[A-Za-z0-9]{1,32}"), "data-spa": re.compile("auto|history|hash"), "data-canonical": _YES, "data-honor-dnt": _YES, "data-included-domains": _HOSTS, "data-excluded-domains": _HOSTS}}
COUNTER_ANY = {"integrity": re.compile(r"sha(?:256|384|512)-[A-Za-z0-9+/]{43,88}={0,2}(?: sha(?:256|384|512)-[A-Za-z0-9+/]{43,88}={0,2}){0,3}"), "crossorigin": re.compile("anonymous|use-credentials")}


def https_site(url):
    """(the address, its origin, its host) of an https address with no name or password in it; ("", "", "") of anything else"""
    m = re.fullmatch(r"(?i:https)://([A-Za-z0-9.-]{1,253})(?::(\d{1,5}))?([/?][A-Za-z0-9._~!$&()*+,;=:@%/?-]*)?", str(url or "")[:600])
    host, port = (m[1].lower(), int(m[2] or 443)) if m else ("", 0)
    if not m or not 0 < port < 65536 or len(m[0]) > 500 or not all(re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", x) for x in host.split(".")):
        return "", "", ""
    if re.fullmatch(r"\d+|0x[0-9a-f]*", host.rsplit(".", 1)[-1]):                # a browser reads it as an address in numbers: written whole, or it is none
        try:
            host = str(ipaddress.IPv4Address(host))
        except ValueError:
            return "", "", ""
    origin = f"https://{host}" + (f":{port}" if port != 443 else "")
    return origin + (m[3] or "/"), origin, host


def this_computer(host):
    return host == "localhost" or host.endswith(".localhost") or bool(re.fullmatch(r"(?:127|0)(?:\.\d+){3}", host))


def counter_value(service, name, v):
    """an attribute's value as it may stand in the tag, or None"""
    want = COUNTER_ANY.get(name) or COUNTER_SET[service].get(name)
    if want is None or not isinstance(v, str) or len(v) > 500:
        return None
    if want is _SITE:
        return https_site(v)[0] or None
    if want is _WORD:                                                   # as every other text of the station: no half of a letter, no mark that turns the direction
        return text(v, 50) or None if len(v) <= 50 else None
    if isinstance(want, dict):                                          # a few settings as JSON: written anew
        try:
            j = json.loads(v)
        except ValueError:
            return None
        good = isinstance(j, dict) and all(k in want and (isinstance(x, bool) if want[k] is bool else isinstance(x, str) and want[k].fullmatch(x)) for k, x in j.items())
        return json.dumps({k: j[k] for k in want if k in j}) if good else None
    return v if want.fullmatch(v) else None


def clean_counter(p):
    """{"src", "set": {attribute: value}} of a counter known here, each value looked at once more, or None"""
    if not isinstance(p, dict) or not isinstance(p.get("set"), dict):
        return None
    src, whose = https_site(p.get("src"))[0], [s for a, s in COUNTERS.items() if a in p["set"]]
    if not src or len(whose) != 1:
        return None
    got = {k: counter_value(whose[0], k, p["set"][k]) for k in (*COUNTER_SET[whose[0]], *COUNTER_ANY) if k in p["set"]}
    if None in got.values() or len(got) != len(p["set"]) or whose[0] == "Cloudflare Web Analytics" and '"token"' not in got["data-cf-beacon"]:
        return None
    return {"src": src, "set": got}


def counter_of(c):
    """whose a counter is, the website's number there, the script's origin and host, where its counts go, whether they go as pictures. The addresses are those in the
    services' own scripts, read 30.12.2026: Umami's cloud gives the script and takes the counts at two addresses, Cloudflare too"""
    a, (_, origin, host) = c["set"], https_site(c["src"])
    who = next(s for k, s in COUNTERS.items() if k in a)
    to = {"Umami": lambda: https_site(a["data-host-url"])[1] if "data-host-url" in a else "https://gateway.umami.is" if host == "cloud.umami.is" else origin,
          "Plausible": lambda: https_site(a["data-api"])[1] if "data-api" in a else origin, "GoatCounter": lambda: https_site(a["data-goatcounter"])[1],
          "Cloudflare Web Analytics": lambda: "https://cloudflareinsights.com", "Fathom": lambda: f"https://{host}"}[who]()
    num = json.loads(a["data-cf-beacon"])["token"] if who.startswith("Cloudflare") else https_site(a["data-goatcounter"])[2] if who == "GoatCounter" else a[next(k for k, s in COUNTERS.items() if s == who)]
    return {"service": who, "id": num, "origin": origin, "host": host, "to": to, "to_host": https_site(to)[2], "img": who == "Fathom"}


def counter_policy(k):
    """the page's own policy, opened for one counter: the origin of its script, and the one its counts go to"""
    s = CSP.replace("script-src 'self'", f"script-src 'self' {k['origin']}").replace("connect-src 'self'", f"connect-src 'self' {k['to']}")
    return s.replace("img-src 'self'", f"img-src 'self' {k['to']}") if k["img"] else s


def clean_station(p):
    """what a station says of itself to the public: these fields, bounded; the donation's address an https one or none"""
    d = p.get("donate") if isinstance(p.get("donate"), dict) else {}
    url = str(d.get("url") or "")
    good = bool(re.fullmatch(r"https://[A-Za-z0-9.-]+(?::\d+)?(?:/[A-Za-z0-9._~!$&()*+,;=:@%/?#-]*)?", url)) and len(url) <= 500
    return {"name": text(p.get("name"), 80), "theme": "day" if p.get("theme") == "day" else "night", "credit": p.get("credit") is not False,
            "ai_line": p.get("ai_line") is not False, "hearts": p.get("hearts") is not False, "words": p.get("words") is True, "style": p.get("style") is True, "upcoming": p.get("upcoming") is not False, "wishes": False, "fish": p.get("fish") is True,
            "contact": contact(p.get("contact")), "schedule": lines(p.get("schedule"), 1000), "listed": p.get("listed") if p.get("listed") in ("yes", "leave") else "",
            "donate": {"url": url, "words": text(d.get("words"), 80)} if d.get("on") is True and good else None,
            "count": p.get("count") if p.get("count") in COUNTS else COUNTS[0], "counter": clean_counter(p.get("counter")),
            "order": [x for x in p.get("order") or [] if isinstance(x, str) and CHANNEL_ID.fullmatch(x)][:CHANNELS_MAX]}


def clean_channel(p):
    c = text(p.get("colour"), 20)
    return {"name": text(p.get("name"), 80), "line": text(p.get("line"), 160), "genre": ",".join(text(x, 40).lower() for x in text(p.get("genre"), 200).split(",") if x.strip())[:120], "colour": c if re.fullmatch(r"[a-z]{2,16}|#[0-9a-fA-F]{6}", c) else "gold",
            "hi": p.get("hi") is True, "fish": p.get("fish") is True}


def clean_now(p):
    kind = p.get("kind") if p.get("kind") in ("song", "jingle", "voice", "standin") else "song"
    cover = str(p.get("cover") or "")
    return {"id": str(p.get("id") or "") if HEX.fullmatch(str(p.get("id") or "")) else secrets.token_hex(6), "kind": kind, "title": text(p.get("title"), 200),
            "seconds": round(number(p.get("seconds"), 0, 7200), 1), "model": text(p.get("model"), 60), "cover": cover if HEX.fullmatch(cover) else "",
            "words": lines(p.get("words"), 8000), "wave": clean_wave(p.get("wave")), "style_line": clean_line(p.get("style_line")), "send": p.get("send") is True, **clean_style(p), "host": text(p.get("host"), 40), "host_s": round(number(p.get("host_s"), 0, 120), 1),
            "frame": int(number(p.get("frame"), -1, 1e15, -1))}


def clean_next(rows):
    """what comes next: a few names, each with its kind, its picture and whether it is certain. Nothing else of the plan"""
    out = []
    for r in rows[:NEXT_MAX * 2] if isinstance(rows, list) else []:
        if len(out) < NEXT_MAX and isinstance(r, dict) and HEX.fullmatch(str(r.get("id") or "")) and text(r.get("title"), 200) and all(x["id"] != r["id"] for x in out):
            cover, k = str(r.get("cover") or ""), clean_style(r)
            out.append({"id": r["id"], "title": text(r["title"], 200), "style": k["style"], "mood": k["mood"], "cover": cover if HEX.fullmatch(cover) else "", "kind": "song", "sure": r.get("sure") is True})
    return out


def clean_wave(v):
    return v if isinstance(v, str) and SHAPE.fullmatch(v) else ""


def clean_line(v):
    """a song's style as the owner wrote it: each of its lines cleaned like every other text, 1200 letters in all"""
    return "\n".join(x for x in (text(x, STYLE_MAX) for x in v[:STYLE_MAX * 2].splitlines()) if x)[:STYLE_MAX].strip() if isinstance(v, str) else ""


def clean_style(p):
    """what a song is, in a few words of the page's own list (styles.json), and its mood, by which a scene is drawn for it"""
    rows = p.get("style") if isinstance(p.get("style"), list) else []
    made = p.get("craft") if isinstance(p.get("craft"), dict) else {}      # its decoder, its sampler and the sampler's steps (HERESY 3577)
    return {"style": [x for x in (text(v, 40).lower() for v in rows[:4]) if x], "mood": p.get("mood") if p.get("mood") in SCENES else "",
            "craft": {"decoder": text(made.get("decoder"), 40), "solver": text(made.get("solver"), 20), "steps": int(number(made.get("steps"), 0, 1000))}}


def network(addr):
    """an address's network: a /24, an IPv6 one's /48"""
    try:
        a = ipaddress.ip_address(addr.split("%")[0])
    except ValueError:
        return "?"
    if a.version == 6 and a.ipv4_mapped:
        a = a.ipv4_mapped
    return str(ipaddress.ip_network(f"{a}/{24 if a.version == 4 else 48}", strict=False))


def at_home(addr):
    try:
        a = ipaddress.ip_address(addr.split("%")[0])
    except ValueError:
        return False
    a = a.ipv4_mapped or a if a.version == 6 else a
    if a.version == 6:
        return a.is_loopback or a.is_link_local or a in ipaddress.ip_network("fc00::/7")
    # the three private networks, written as numbers, as the https door has them
    return a.is_loopback or a.is_link_local or any(a in ipaddress.ip_network(n) for n in ((0x0A000000, 8), (0xAC100000, 12), (0xC0A80000, 16)))


# ------------------------------------------------------------------ the wall
def wall(read=(), write=()):
    """Landlock (Linux 5.13 and on; its network part 6.7 and on): from here on this process reads only `read` and Python's own files, writes only under
    `write`, and connects to nobody. → "net" both, "files" the files alone, "" not walled in"""
    if not sys.platform.startswith("linux"):
        return ""
    libc = ctypes.CDLL(None, use_errno=True)
    CREATE, ADD, RESTRICT = 444, 445, 446
    abi = libc.syscall(CREATE, None, ctypes.c_size_t(0), ctypes.c_uint32(1))
    if abi < 1:
        return ""
    fs = (1 << 13) - 1 | (1 << 13 if abi >= 2 else 0) | (1 << 14 if abi >= 3 else 0)
    ro, rw_dir = 0b1101, fs & ~1                        # execute (a library mapped), read a file, read a folder · everything but execute
    attr = struct.pack("QQ", fs, 2 if abi >= 4 else 0)[:16 if abi >= 4 else 8]          # 2: connecting by TCP
    fd = libc.syscall(CREATE, attr, ctypes.c_size_t(len(attr)), ctypes.c_uint32(0))
    if fd < 0:
        return ""
    try:
        for paths, access in ((read, ro), (write, rw_dir)):
            for p in paths:
                try:
                    h = os.open(p, os.O_PATH | os.O_CLOEXEC)
                except OSError:
                    continue
                a = access if os.path.isdir(p) else access & (0b111 | (1 << 14 if abi >= 3 else 0))
                r = libc.syscall(ADD, ctypes.c_int(fd), ctypes.c_int(1), struct.pack("=Qi", a, h), ctypes.c_uint32(0))
                os.close(h)
                if r:
                    return ""
        if libc.prctl(38, 1, 0, 0, 0) or libc.syscall(RESTRICT, ctypes.c_int(fd), ctypes.c_uint32(0)):
            return ""
    finally:
        os.close(fd)
    return "net" if abi >= 4 else "files"


# ------------------------------------------------------------------ a channel
class Listener:
    __slots__ = ("writer", "ch", "kbps", "at", "addr", "net", "began", "word", "meta", "left", "said", "sent", "away")


class Word:
    """what a page holds while it listens: it belongs to one channel at a time and to nobody; it adds up the listening over a broken line"""
    __slots__ = ("ch", "net", "total", "cur", "past", "seen", "stream", "loved", "pages", "outs")

    def __init__(self, ch, net):
        self.ch, self.net, self.total, self.cur, self.past, self.seen, self.stream, self.loved, self.pages = ch, net, 0.0, 0.0, {}, time.monotonic(), None, set(), 0
        self.outs = set()                                              # its pages' own lines: where its stream began, and the levels, are told to them alone


class Standin:
    def __init__(self, row, f):
        self.id, self.title, self.size, self.f, self.got = row["id"], row["title"], row["size"], f, 0
        self.cover, self.seconds, self.model, self.kind, self.send = row["cover"], row["seconds"], row["model"], row["kind"], row.get("send") is True
        self.style, self.mood, self.craft = row.get("style") or [], row.get("mood") or "", row.get("craft")
        self.wave = row.get("wave") or ""


class Channel:
    def __init__(self, tower, cid):
        self.tower, self.id = tower, cid
        self.meta = {"name": cid, "line": "", "genre": "", "colour": "gold", "hi": False}
        self.rings = {k: collections.deque() for k in RATES}       # (sequence, bytes, frames, whether they may go to another station)
        self.seq = {k: 0 for k in RATES}
        self.wait = {k: [b"", 0, True] for k in RATES}                       # gathered to half a second: two writes a second for each listener
        self.run, self.last = "", {k: -1 for k in RATES}              # the air's own run and the last frame it gave
        self.sound_at = -1e9
        self.standing, self.stand_until, self.stand = False, 0.0, None
        self.now, self.since, self.at = None, time.monotonic(), time.time()
        self.aired, self.came = None, 0                              # what the air said last, which goes on when its sound does; the frame at which what stands here now began to be heard
        self.since_wall, self.peak = time.time(), 0
        self.history = collections.deque(maxlen=10)
        self.listeners, self.events = set(), set()
        self.standins, self.order, self.bag = {}, [], []
        self.open, self.closing, self.heard = None, [], collections.deque(maxlen=60)
        self.heard_seq = int(time.time())                              # numbers that go on growing over a tower's own restart, so that nobody takes new sums for old ones
        self.feeder = None
        self.said_n, self.said_at = -1, 0.0
        self.count, self.first = {k: 0 for k in RATES}, 0      # frames given to the listeners since this tower began; the one at which what sounds now began
        self.levels, self.levels_said = collections.deque(maxlen=int((RING_S + 6) / FRAME_S)), 0
        self.scenes = collections.deque(maxlen=2)
        self.next = []                                                 # what comes next, by the air's last word (HERESY 3590)

    # -- sound
    def push(self, kbps, data, frames):
        w = self.wait[kbps]
        w[0], w[1], w[2] = w[0] + data, w[1] + frames, w[2] and bool(self.now and self.now.get("send"))
        if w[1] < 20:
            return
        (data, frames, away), w[:] = w, [b"", 0, True]
        ring = self.rings[kbps]
        self.seq[kbps] += 1
        self.count[kbps] += frames
        if kbps == 128:
            self.levels.extend(level(data, i) for i in range(0, len(data), 384))
        ring.append((self.seq[kbps], data, frames, away))
        total = sum(x[2] for x in ring) if len(ring) % 32 == 0 else 0
        while total * FRAME_S > RING_S + 2:
            total -= ring.popleft()[2]
        for x in list(self.listeners):
            if x.kbps == kbps:
                self.tower.give(x, ring)

    def sound(self, payload, live=True):
        if len(payload) < 10:
            raise ValueError("sound without its head")
        kbps, first = struct.unpack(">HQ", payload[:10])
        data = payload[10:]
        if kbps not in RATES or not data or not frames_ok(data, 3 * kbps):
            raise ValueError("this is no sound of the station's shape")
        size, n = 3 * kbps, len(data) // (3 * kbps)
        if self.standing and not live:
            return
        old = max(0, min(n, self.last[kbps] + 1 - first))                # a feed that came back begins a little before where it broke
        self.sound_at = time.monotonic()
        if self.standing:
            self.standing = False
            self.stand = None
            if self.aired and (self.now is None or self.now["id"] != self.aired["id"]):      # the song the stand-ins covered for goes on, under its own name, and may go to other stations or not as before
                self.set_now(self.aired)
        if old < n:
            self.last[kbps] = first + n - 1
            self.push(kbps, data[old * size:], n - old)
            if kbps == 128:
                self.place()

    def stand_in(self, now):
        """no air for three seconds: the stand-ins at the pace of time, the first three seconds at once, so that the buffers of the players fill again"""
        if not self.standing:
            self.standing, self.stand_until = True, now - QUIET_S
        if now - self.stand_until > 10:                                   # the machine slept
            self.stand_until = now - 1
        while self.stand_until < now:
            data, n = self._stand_frames(12)
            for k in RATES:
                self.push(k, data or SILENT[k] * 12, n or 12)
            self.stand_until += (n or 12) * FRAME_S

    def _stand_frames(self, n):
        for _ in range(3):
            if self.stand is None:
                if not self.bag:
                    self.bag = [i for i in self.order if i in self.standins and self.standins[i].got >= self.standins[i].size]
                    secrets.SystemRandom().shuffle(self.bag)
                    songs = [i for i in self.bag if self.standins[i].kind != "back"]
                    self.bag = songs or self.bag                       # «back in a moment» only when there is no song at all
                if not self.bag:
                    if self.now is not None:
                        self.set_now(None)
                    return b"", 0
                s = self.standins.get(self.bag.pop())
                if s is None:
                    continue
                self.stand = [s, 0]
                self.set_now({"id": secrets.token_hex(6), "kind": "standin", "title": s.title, "seconds": s.seconds, "model": s.model, "style": s.style, "mood": s.mood, "craft": s.craft, "host": "", "host_s": 0, "frame": -1,
                              "cover": s.cover if s.cover in self.tower.covers else "", "words": "", "wave": s.wave, "style_line": "", "send": s.send or s.kind == "back"})
            s, at = self.stand
            s.f.seek(at)
            data = s.f.read(384 * n)
            if data and frames_ok(data, 384):
                self.stand[1] += len(data)
                return data, len(data) // 384
            self.stand = None
        return b"", 0

    def place(self):
        """where what sounds began, by the air's own count of frames: true also for a song that was half over when this tower began, or when the line came back"""
        f = self.now["frame"] if self.now else -1
        if f < 0 or self.last[128] < 0:
            return
        gone = self.last[128] + 1 - f
        first = self.count[128] + self.wait[128][1] - gone
        if abs(first - self.first) > 2 and 0 <= gone * FRAME_S < 7200:
            self.first, self.at = first, time.time() - gone * FRAME_S
            self.tell()

    # -- what sounds, and how it is loved
    def eligible(self):
        """the words whose staying or leaving says something: ten minutes old, three a network at most"""
        out, nets = [], collections.Counter()
        for w in self.tower.words.values():
            if w.ch == self.id and w.stream is not None and w.total >= OLD_S and nets[w.net] < NET_WORDS:
                nets[w.net] += 1
                out.append(w)
        return out, len(nets)

    def counted(self):
        t = time.monotonic()
        return sum(1 for x in self.listeners if t - x.began >= COUNT_S and not x.away)

    def heads(self):
        """the lines that are listeners: what fetches the sound for another station is none"""
        return sum(1 for x in self.listeners if not x.away)

    def one_stream(self):
        """the finer stream was switched off: who hears it goes on with the usual one, on the same line (every frame says its own size)"""
        for x in self.listeners:
            if x.kbps == 192 and not x.away:
                x.kbps, x.at = 128, self.seq[128]

    def set_now(self, now):
        was = self.open
        if was is not None:
            was["end"] = self.counted()
            was["kept"] = sum(1 for w in was["who"] if w.stream is not None and w.ch == self.id)
            was["until"] = time.monotonic() + LATE_S
            self.closing.append(was)
            self.open = None
            was["gone"] = time.monotonic() + LOVE_S
        if self.now and self.now["kind"] in ("song", "standin") and self.now["title"]:
            self.history.appendleft({"id": self.now["id"], "title": self.now["title"], "at": round(self.at), "hearts": was["hearts"] if was else 0, "cover": self.now["cover"], "style": self.now["style"],
                                     "scene": self.now["scene"], "words": self.now["words"], "style_line": self.now["style_line"], "model": self.now["model"], "frame": self.first, "seconds": self.now["seconds"]})
        self.now, self.since, self.at = now, time.monotonic(), time.time()
        self.first = self.came = self.count[128] + self.wait[128][1]
        if now and "scene" not in now:
            now["scene"] = self.scene(now)
        on = next((a for a in self.closing if now and a["id"] == now["id"]), None)      # it was broken off and goes on: one airing, with the hearts and the ears it had
        for r in [r for r in self.history if now and r["id"] == now["id"]]:
            self.history.remove(r)
        for w in self.tower.words.values():
            if w.ch == self.id:
                if was is not None:
                    w.past = {k: v for k, v in w.past.items() if any(a["id"] == k for a in self.closing)}
                    w.past[was["id"]] = w.cur
                w.cur = w.past.pop(on["id"], 0.0) if on else 0.0
        if on:
            self.closing.remove(on)
            self.open = {k: v for k, v in on.items() if k not in ("end", "kept", "until", "gone", "told")}
        elif now and now["kind"] == "song":
            who, nets = self.eligible()
            self.open = {"id": now["id"], "start": self.counted(), "who": who, "of": len(who), "nets": nets, "hearts": 0, "love_nets": collections.Counter()}
        self.tell()

    def scene(self, now):
        """the scene drawn for a song without a cover: one of its mood's, by its name, and never one of the two before it"""
        if now["cover"] or now["kind"] not in ("song", "standin"):
            return 0
        k = next((r["scene"] for r in self.next if r["id"] == now["id"]), None)      # the one it was announced with, if it still stands apart from the last two
        if k is None or k in self.scenes:
            k = self.drawn_for(now, self.scenes)
        self.scenes.append(k)
        return k

    @staticmethod
    def drawn_for(song, last):
        pool = SCENES[song.get("mood") or ""]
        free = [k for k in pool if k not in last] or [k for k in pool if k != last[-1]]
        return free[int(hashlib.sha256(song["title"].encode("utf-8")).hexdigest()[:8], 16) % len(free)]

    def set_next(self, rows):
        """the air's word of what comes next. A song keeps its scene while the order round it changes"""
        had, last = {r["id"]: r["scene"] for r in self.next}, list(self.scenes)
        for r in rows:
            r["scene"] = 0
            if self.now and r["id"] == self.now["id"]:
                r["scene"] = self.now["scene"]
            elif not r["cover"]:
                k = had.get(r["id"])
                r["scene"] = k if k is not None and k not in last[-2:] else self.drawn_for(r, last[-2:])
                last.append(r["scene"])
        self.next = rows
        self.tell("upcoming", self.upcoming())

    def upcoming(self):
        """for the pages: nothing while the stand-ins play, for then nobody knows; and never what sounds already"""
        if not self.tower.station["upcoming"] or self.standing or self.now is None or self.now["kind"] == "standin":
            return []
        return [{"id": r["id"], "title": r["title"], "style": r["style"], "scene": r["scene"], "cover": "/cover/" + r["cover"] if r["cover"] in self.tower.covers else None, "sure": r["sure"]}
                for r in self.next if r["id"] != self.now["id"]]

    def close_airings(self):
        """the sums of the airings that ended: told half a minute later, and once more if hearts came to them in the minutes after"""
        t = time.monotonic()
        for a in [a for a in self.closing if a["until"] < t and "told" not in a or a["gone"] < t]:
            if a.get("told") != a["hearts"]:
                a["told"] = a["hearts"]
                self.heard_seq += 1
                third = max(1, sum(a["love_nets"].values()) // 3)          # one network is a third of an airing's hearts at most
                self.heard.append({"seq": self.heard_seq, "id": a["id"], "start": a["start"], "end": a["end"], "of": a["of"], "kept": a["kept"], "nets": a["nets"],
                                   "hearts": sum(min(n, third) for n in a["love_nets"].values()), "love_nets": len(a["love_nets"])})
            if a["gone"] < t:
                self.closing.remove(a)

    def love(self, word, airing):
        """a heart: → (code, words)"""
        a = self.open if self.open and self.open["id"] == airing else next((x for x in self.closing if x["id"] == airing and x["gone"] > time.monotonic()), None)
        if a is None:
            return 409, "this song has gone by"
        w = self.tower.words.get(word)
        if w is None or w.ch != self.id or w.stream is None or (w.cur if a is self.open else w.past.get(airing, 0.0)) < HEART_S:
            return 403, "listen for a little longer first"
        if airing in w.loved:
            return 200, "loved already"
        if a["love_nets"][w.net] >= NET_HEARTS or a["hearts"] >= max(1, self.counted()):
            return 200, "thank you"                                          # taken in words, not in numbers
        w.loved.add(airing)
        a["love_nets"][w.net] += 1
        a["hearts"] += 1
        for r in self.history:
            if r["id"] == airing:
                r["hearts"] = a["hearts"]
        self.tell("hearts", {"id": airing, "hearts": a["hearts"]})
        return 200, "loved"

    # -- words for the pages
    def told(self):
        """how many listen, as the owner lets it be told: a number, or None (fewer than three as shipped: a cold word; or never)"""
        n, how = self.counted(), self.tower.station["count"]
        return n if how == "always" or how == "three" and n >= 3 else None

    def hush(self):
        """the owner closed the words of the songs, or their style: they are nowhere from this moment, neither of what sounds nor of what has sounded"""
        shut = [k for k, s in (("words", "words"), ("style_line", "style")) if not self.tower.station[s]]
        if self.next and not self.tower.station["upcoming"]:
            self.next = []
            self.tell("upcoming", [])
        had = [d.update({k: ""}) for d in (self.now, self.aired, *self.history) if d for k in shut if d[k]]
        if had:
            self.tell()

    def public(self):
        n, t = self.now, time.monotonic()
        named = self.tower.station["credit"]                        # which model sang is said while the owner lets it be said
        late = {a["id"]: round(a["gone"] - t) for a in self.closing if a["gone"] > t} if self.tower.station["hearts"] else {}      # so many seconds a heart may still be given
        out = {"channel": self.id, "name": self.meta["name"], "line": self.meta["line"], "colour": self.meta["colour"], "listeners": self.told(),
               "standin": bool(n and n["kind"] == "standin"), "next": "soon", "heart_s": HEART_S, "now": None, "upcoming": self.upcoming(),
               "last": [dict({k: v for k, v in r.items() if k != "style_line"}, cover="/cover/" + r["cover"] if r["cover"] else None, words=bool(r["words"]), styled=bool(r["style_line"]), love=late.get(r["id"], 0),
                              model=r["model"] if named else "") for r in self.history]}
        if n:
            out["now"] = {k: n[k] for k in ("id", "kind", "title", "seconds", "model", "words", "style", "scene", "wave")}
            # frame: the frame of the station's sound it began at, counted since this tower began; from: the one since which it is heard here (later, when it was broken
            # off and went on); pos: how much of it has gone out by now
            out["now"].update(styled=bool(n["style_line"]), at=round(self.at, 1), hearts=self.open["hearts"] if self.open else 0, cover="/cover/" + n["cover"] if n["cover"] else None,
                              model=n["model"] if named else "", craft=n.get("craft") if named and n["model"] else None, frame=self.first, **{"from": max(self.first, self.came)}, pos=round((self.count[128] + self.wait[128][1] - self.first) * FRAME_S, 2))
            if n["kind"] in ("jingle", "voice"):
                out["now"]["title"] = ""                                    # a jingle is no song: the page says the channel's name, or who is at the microphone
            if n["host"]:                                               # who speaks: alone (kind voice), or over this song's first host_s seconds
                out["now"].update(host=n["host"], **({"host_s": n["host_s"]} if n["kind"] != "voice" and n["host_s"] else {}))
        return out

    def levels_of(self, a, b):
        """the levels of the frames a to b, a letter for each four of them (their loudest), 0 to 63 → "0" to "o" """
        first = self.count[128] - len(self.levels)
        a = max(a, first)
        a += -a % LEVEL_FRAMES
        b -= (b - a) % LEVEL_FRAMES
        if b <= a:
            return None
        v = list(self.levels)[a - first:b - first]
        return {"f": a, "v": "".join(chr(48 + max(v[i:i + LEVEL_FRAMES])) for i in range(0, len(v), LEVEL_FRAMES))}

    def tell_levels(self):
        """to the pages that play the sound: how loud it goes on, a second or two ahead of their ears"""
        m = self.levels_of(self.levels_said, self.count[128])
        if m is None:
            return
        self.levels_said = m["f"] + len(m["v"]) * LEVEL_FRAMES
        msg = event("levels", m)
        for w in self.tower.words.values():
            if w.ch == self.id and w.stream is not None:
                for o in list(w.outs):
                    self.tower.say(o, msg)

    def alive(self):
        t = time.monotonic()
        return t - self.sound_at < 12 or any(s.got >= s.size for s in self.standins.values())

    def tell(self, kind="now", obj=None):
        msg = event(kind, obj if obj is not None or kind != "now" else self.public())
        for w in list(self.events):
            self.tower.say(w, msg)


def event(kind, obj):
    return f"event: {kind}\ndata: {json.dumps(obj, ensure_ascii=False)}\n\n".encode("utf-8")


# ------------------------------------------------------------------ the tower
class Refused(Exception):
    def __init__(self, code, words, extra=()):
        self.code, self.words, self.extra = code, words, extra


class Tower:
    def __init__(self, a, token):
        self.a, self.token = a, token
        self.channels, self.covers, self.words, self.station = {}, collections.OrderedDict(), {}, clean_station({"name": "Radio"})
        self.addresses, self.nets, self.lines, self.open_conns = collections.Counter(), collections.Counter(), collections.Counter(), 0
        self.key, self.day = secrets.token_bytes(32), int(time.time() // 86400)
        self.t0 = time.time()
        self.stamps = self.look(a.public)
        self.files, self.seen = self.read_files(a.public), self.stamps
        self.said = collections.Counter()
        self.beat = 0
        self.walled = ""
        self.bufs = {}
        self.tongues = ("", {})

    @staticmethod
    def read_files(folder):
        out = {}
        for name, ctype in FILES.items():
            p = os.path.join(folder, name) if folder else ""
            try:
                if p and os.path.isfile(p) and os.path.getsize(p) <= FILE_MAX:
                    with open(p, "rb") as f:
                        b = f.read()
                    out[name] = (b, ctype, '"' + hashlib.sha256(b).hexdigest()[:20] + '"')
            except OSError:
                pass
        return out

    @staticmethod
    def look(folder):
        """the page's files as they stand: name, time, size"""
        out = []
        for name in FILES:
            try:
                s = os.stat(os.path.join(folder, name)) if folder else None
                out += [(name, s.st_mtime_ns, s.st_size)] if s else []
            except OSError:
                pass
        return out

    def reread(self):
        """a page that changed is read again, once it has stood still for one look (a copy half made is not shown)"""
        now = self.look(self.a.public)
        if now != self.stamps and now == self.seen:
            files = self.read_files(self.a.public)
            if files or not self.files:
                self.files, self.stamps = files, now
        self.seen = now

    def hashed(self, addr):
        day = int(time.time() // 86400)
        if day != self.day:                                              # a new key every day; those listening keep the hash they have
            self.day, self.key = day, secrets.token_bytes(32)
        return hmac.new(self.key, network(addr).encode(), hashlib.sha256).digest()[:12]

    # -- the store of stand-ins
    def spool(self, cid, sid):
        if self.a.store:
            d = os.path.join(self.a.store, cid)
            os.makedirs(d, exist_ok=True)
            return open(os.path.join(d, sid + ".mp3"), "w+b")
        return tempfile.TemporaryFile()

    def keep(self, ch, rows):
        """the list an edge comes back with after its own restart"""
        if not self.a.store:
            return
        p = os.path.join(self.a.store, ch.id, "index.json")
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p + ".part", "w", encoding="utf-8") as f:
            json.dump({"meta": ch.meta, "station": self.station, "standins": rows}, f, ensure_ascii=False)
        os.replace(p + ".part", p)

    def load_store(self):
        if not self.a.store or not os.path.isdir(self.a.store):
            return
        for cid in sorted(os.listdir(self.a.store))[:CHANNELS_MAX]:
            p = os.path.join(self.a.store, cid, "index.json")
            if not CHANNEL_ID.fullmatch(cid) or not os.path.isfile(p):
                continue
            try:
                with open(p, encoding="utf-8") as f:
                    j = json.load(f)
                ch = self.channels.setdefault(cid, Channel(self, cid))
                ch.meta, self.station = clean_channel(j["meta"]), clean_station(dict(j["station"], donate=dict(j["station"].get("donate") or {}, on=True)))
                self.set_standins(ch, j["standins"], loading=True)
            except (OSError, ValueError, KeyError, TypeError):
                continue

    def set_standins(self, ch, rows, loading=False):
        good, total = [], 0
        for r in rows if isinstance(rows, list) else []:
            if len(good) >= STANDINS_MAX or not isinstance(r, dict) or not re.fullmatch(r"[0-9a-f]{16}", str(r.get("id"))):
                continue
            size = int(number(r.get("size"), 0, STANDIN_BYTES + 1))
            if size < 384 or size % 384 or size > STANDIN_BYTES or total + size > CHANNEL_BYTES:
                continue
            total += size
            cover = str(r.get("cover") or "")
            good.append({"id": r["id"], "title": text(r.get("title"), 200), "size": size, "seconds": round(number(r.get("seconds"), 0, 7200), 1),
                         "model": text(r.get("model"), 60), "cover": cover if HEX.fullmatch(cover) else "", "kind": "back" if r.get("kind") == "back" else "song", "send": r.get("send") is True, "wave": clean_wave(r.get("wave")), **clean_style(r)})
        ids = {r["id"] for r in good}
        for sid in [s for s in ch.standins if s not in ids]:
            if ch.stand and ch.stand[0].id == sid:
                ch.stand = None
            ch.standins.pop(sid).f.close()
            if self.a.store:
                try:
                    os.unlink(os.path.join(self.a.store, ch.id, sid + ".mp3"))
                except OSError:
                    pass
        for r in good:
            if r["id"] in ch.standins:
                s = ch.standins[r["id"]]
                s.send, s.title, s.model, s.style, s.mood, s.craft, s.wave = r["send"], r["title"], r["model"], r["style"], r["mood"], r["craft"], r["wave"]
                continue
            if self.a.store and os.path.isfile(p := os.path.join(self.a.store, ch.id, r["id"] + ".mp3")) and os.path.getsize(p) == r["size"]:
                f = open(p, "r+b")
                s = Standin(r, f)
                h = hashlib.sha256()
                while b := s.f.read(1 << 20):
                    h.update(b)
                s.got = r["size"] if h.hexdigest()[:16] == r["id"] else 0
            elif loading:
                continue
            else:
                s = Standin(r, self.spool(ch.id, r["id"]))
            ch.standins[r["id"]] = s
        ch.order, ch.bag = [r["id"] for r in good], []
        if not loading:
            self.keep(ch, good)

    def standin_piece(self, ch, payload):
        sid, at = payload[:16].decode("ascii", "replace"), struct.unpack(">Q", payload[16:24])[0]
        s = ch.standins.get(sid)
        if s is None or s.got >= s.size:
            return
        if at == 0:                                                      # the line broke in the middle of it: it comes anew from its beginning
            s.got = 0
        if at != s.got or s.got + len(payload) - 24 > s.size:
            return
        s.f.seek(at)
        s.f.write(payload[24:])
        s.got += len(payload) - 24
        if s.got == s.size:                                              # whole: it must be what its name says, and frames
            s.f.flush()
            s.f.seek(0)
            h, good = hashlib.sha256(), True
            while b := s.f.read(384 * 1024):
                h.update(b)
                good = good and frames_ok(b, 384)
            if not good or h.hexdigest()[:16] != sid:
                s.got = 0

    # -- what a feeder says
    def take(self, ch, kind, payload):
        if kind in (b"S", b"s"):
            return ch.sound(payload, kind == b"S")
        if kind == b"C":
            cid, jpg = payload[:16].decode("ascii", "replace"), payload[16:]
            if HEX.fullmatch(cid) and jpg[:3] == b"\xff\xd8\xff":
                self.covers[cid] = jpg
                self.covers.move_to_end(cid)
                if len(self.covers) > COVERS_KEPT * max(2, len(self.channels)) + STANDINS_MAX:
                    stand = {s.cover for c in self.channels.values() for s in c.standins.values()}      # sent once, wanted for weeks: they stay
                    del self.covers[next((k for k in self.covers if k not in stand), next(iter(self.covers)))]
            return None
        if kind == b"R":
            try:
                return self.standin_piece(ch, payload)
            except OSError as e:                                         # a full disk takes a stand-in, not the sound that comes on the same line
                return self.log("stand-in", e)
        if kind == b"B":
            return None
        if kind == b"X":
            return self.off(ch)
        obj = json.loads(payload.decode("utf-8"))
        if kind == b"L":
            try:
                return self.set_standins(ch, obj)
            except OSError as e:
                return self.log("stand-ins", e)
        if kind == b"U":
            return ch.set_next(clean_next(obj) if self.station["upcoming"] else [])
        if not isinstance(obj, dict):
            raise ValueError("an object is wanted")
        if kind == b"H":
            run = text(obj.get("run"), 40)
            if run != ch.run:
                ch.run, ch.last = run, {k: -1 for k in RATES}
            was, ch.meta = ch.meta, clean_channel(obj)
            if was["hi"] and not ch.meta["hi"]:
                ch.one_stream()
        elif kind == b"P":
            self.station = clean_station(obj)
            for c in self.channels.values():
                c.hush()
        elif kind == b"N":
            n = clean_now(obj)
            for k, s in (("words", "words"), ("style_line", "style")):      # written while they were open, or by an air that has not heard yet
                if not self.station[s]:
                    n[k] = ""
            if ch.aired is None or ch.aired["id"] != n["id"]:
                ch.aired = n
            if not ch.standing and (ch.now is None or ch.now["id"] != n["id"]):      # while the stand-ins play its name waits for its sound
                ch.set_now(ch.aired)
            return None
        for c in self.channels.values():
            c.tell("station", self.channels_json())
        return None

    def off(self, ch):
        """the owner took the channel off the air: its listeners get what is on its way to them, then the end; nothing of it stays"""
        ch.feeder = None
        for w in [x.writer for x in ch.listeners] + list(ch.events):
            w.close()
            asyncio.get_running_loop().call_later(CLOSE_S, w.transport.abort)
        self.channels.pop(ch.id, None)
        self.words = {k: w for k, w in self.words.items() if w.ch != ch.id}
        for s in ch.standins.values():
            s.f.close()
            if self.a.store:
                try:
                    os.unlink(s.f.name)
                except OSError:
                    pass
        if self.a.store:
            try:
                os.unlink(os.path.join(self.a.store, ch.id, "index.json"))
            except OSError:
                pass

    async def feed(self, ch, read, me):
        """one feeder's messages until it leaves; a later feeder of the channel puts an earlier one out"""
        ch.feeder = me
        while ch.feeder is me:
            head = await asyncio.wait_for(read(5), 60)
            kind, n = head[:1], struct.unpack(">I", head[1:])[0]
            if n > CAPS.get(kind, 65536):
                raise ValueError("a message over its size")
            payload = await asyncio.wait_for(read(n), 60) if n else b""
            if kind in CAPS:
                self.take(ch, kind, payload)

    def channel(self, cid):
        if cid not in self.channels:
            if len(self.channels) >= CHANNELS_MAX:
                raise Refused(409, "too many channels")
            self.channels[cid] = Channel(self, cid)
        return self.channels[cid]

    def sums(self, ch, after=0):
        ch.close_airings()
        after = after if after <= ch.heard_seq else 0                     # a clock set back: all there is, the taker knows what it has
        return {"seq": ch.heard_seq, "listeners": ch.counted(), "standing": ch.standing, "have": [i for i, s in ch.standins.items() if s.got >= s.size],
                "heard": [h for h in ch.heard if h["seq"] > after]}

    async def intake(self, reader, writer):
        """at home: an air comes in on the loopback with the token, and gets the sums back on the same line"""
        task = None
        try:
            hello = json.loads((await asyncio.wait_for(reader.readline(), 10)).decode("utf-8"))
            if not hmac.compare_digest(str(hello.get("token")).encode(), self.token):
                return
            if isinstance(hello.get("soft"), dict):                      # the keeper's word: settings taken up while everybody listens on (HERESY 3575)
                self.soften(hello["soft"])
                writer.write(b'{"ok": true}\n')
                await writer.drain()
                return
            if not CHANNEL_ID.fullmatch(str(hello.get("c"))):
                return
            ch, me = self.channel(hello["c"]), object()

            async def back():
                after, first = 0, True                                # all it still holds: an air that fell and came back gets what it missed
                while True:
                    s = self.sums(ch, after)
                    after = ch.heard_seq
                    writer.write((json.dumps(s) + "\n").encode())
                    await writer.drain()
                    await asyncio.sleep(0.3 if first else 2)
                    first = False
            task = asyncio.ensure_future(back())
            await self.feed(ch, reader.readexactly, me)
        except Exception as e:  # noqa: BLE001   a line that speaks nonsense ends itself alone
            self.log("intake", e)
        finally:
            if task:
                task.cancel()
            writer.close()

    def soften(self, d):
        """how many may listen, whose pages may give hearts, the proxy in front: none of them is worth anybody's sound. Fewer seats than listeners send nobody away"""
        seats, sites, proxy = max(1, min(20000, int(d["seats"]))), [str(x) for x in d["origins"]][:10], str(ipaddress.ip_address(d["proxy"])) if d["proxy"] else ""
        self.a.seats, self.a.origins, self.a.proxy, self.a.soft = seats, sites, proxy, text(d["mark"], 40)
        files_for(seats)
        self.write_beat()

    # -- listeners
    def give(self, x, ring):
        """everything the listener has not got yet, while his line takes it; one behind the ring is let go"""
        t = x.writer.transport
        if t.is_closing():
            return
        if ring and x.at < ring[0][0] - 1:
            self.said["slow"] += 1
            t.abort()
            return
        out = []
        size = t.get_write_buffer_size()
        for seq, data, n, away in reversed(ring):
            if seq <= x.at or size > 131072:
                break
            out.append(data if away or not x.away else SILENT[x.kbps] * n)
        if out:
            x.at = ring[-1][0]
            b = b"".join(reversed(out))
            x.sent += len(b)
            t.write(self.icy(x, b) if x.meta else b)

    def icy(self, x, b):
        out, ch = [], x.ch
        while len(b) >= x.left:
            title = (ch.now or {}).get("title") if (ch.now or {}).get("kind") in ("song", "standin") and (not x.away or ch.now.get("send")) else ""
            title = title or ch.meta["name"]
            out += [b[:x.left]]
            b, x.left = b[x.left:], ICY_EVERY
            if title == x.said:
                out.append(b"\0")
            else:
                x.said = title
                m = ("StreamTitle='" + title.replace("'", "’") + "';").encode("utf-8")[:4000]
                m += b"\0" * (-len(m) % 16)
                out.append(bytes([len(m) // 16]) + m)
        x.left -= len(b)
        return b"".join(out + [b])

    def say(self, writer, msg):
        t = writer.transport
        if t.get_write_buffer_size() > 65536:
            t.abort()
        elif not t.is_closing():
            t.write(msg)

    def base(self, head, addr=None):
        """the address strangers know this tower by, as the request itself says it; https only by the proxy's word"""
        host = re.sub(r"[^A-Za-z0-9.:\[\]-]", "", head.get("host", ""))[:200] or "localhost"
        return ("https" if self.a.proxy and head.get("x-forwarded-proto") == "https" else "http") + "://" + host

    def star(self, head):
        """Players on other sites may read an open station. One for this computer alone or for the home is read by no page of another site in a browser there,
        but by those the owner named (HERESY 3546). An edge, and a tower with a proxy in front, are open whatever address they stand on"""
        if self.a.edge or self.a.proxy or not (self.a.private or self.a.bind == "127.0.0.1"):
            return [("Access-Control-Allow-Origin", "*")]
        return [("Access-Control-Allow-Origin", head["origin"]), ("Vary", "Origin")] if head.get("origin") in self.a.origins else []

    def about(self, ch):
        """one line on the channel, and that the music is made with AI, where the owner lets it be said"""
        return " · ".join(x for x in (ch.meta["line"], "AI music" if self.station["ai_line"] else "") if x)

    def genre(self, ch):
        return ",".join(x for x in (ch.meta["genre"], "ai-generated" if self.station["ai_line"] else "") if x)

    def stream_head(self, ch, kbps, head, addr):
        """what every player, every register and an old kitchen radio read of a stream (REGISTERS.md §6): HEAD says the same as GET"""
        url, own = f"{self.base(head, addr)}/{ch.id}", []
        if self.station["listed"]:                                         # only by the owner's own word: with these a register trusts what the stream says of itself, or takes it off its list
            own = [("icy-version", "2"), ("icy-index-metadata", "1"), ("icy-main-stream-url", f"{url}/live.mp3")] + ([("icy-do-not-index", "1")] if self.station["listed"] == "leave" else [])
        if "logo.png" in self.files:
            own.append(("icy-logo", f"{self.base(head, addr)}/logo.png"))
        return [("Content-Type", "audio/mpeg"), ("Cache-Control", "no-cache, no-store, no-transform"), ("Accept-Ranges", "none"), ("X-Accel-Buffering", "no"), *self.star(head),
                ("Access-Control-Expose-Headers", "icy-br, icy-description, icy-genre, icy-metaint, icy-name, icy-pub, icy-url"),
                ("icy-name", icy_text(ch.meta["name"])), ("icy-description", icy_text(self.about(ch))), ("icy-genre", icy_text(self.genre(ch))), ("icy-url", url),
                ("icy-br", str(kbps)), ("icy-sr", "48000"), ("icy-pub", "1" if self.station["listed"] == "yes" else "0"),
                ("ice-audio-info", f"channels=2;samplerate=48000;bitrate={kbps}")] + own

    def icestats(self, head):
        """the state in the form Icecast gives it (/status-json.xsl): one stream is an object, several a list, as there"""
        rows, base = [], self.base(head)
        for c in self.ordered():
            if not c.alive():
                continue
            n = c.now if c.now and c.now["kind"] in ("song", "standin") else None
            heads = {"listener_peak": c.peak, "listeners": c.counted()} if self.station["count"] != "never" else {}      # a register's robot wants the true number; never means never
            for k in (128, 192) if c.meta["hi"] else (128,):
                rows.append({"audio_info": f"channels=2;samplerate=48000;bitrate={k}", "bitrate": k, "genre": self.genre(c), **heads,
                             "listenurl": f"{base}/{c.id}/live{'-192' if k == 192 else ''}.mp3", "server_description": self.about(c), "server_name": c.meta["name"], "server_type": "audio/mpeg",
                             "server_url": f"{base}/{c.id}", "stream_start_iso8601": time.strftime("%Y-%m-%dT%H:%M:%S+0000", time.gmtime(c.since_wall)), "title": n["title"] if n else c.meta["name"]})
        return {"icestats": {"admin": self.station["contact"], "host": re.sub(r":\d+$", "", base.partition("://")[2]), "location": "", "server_id": "Ruach Studio Radio",
                             "server_start_iso8601": time.strftime("%Y-%m-%dT%H:%M:%S+0000", time.gmtime(self.t0)), **({"source": rows[0] if len(rows) == 1 else rows} if rows else {})}}

    def status_page(self, head):
        e = attr
        j = self.icestats(head)["icestats"].get("source") or []
        rows = "".join(f'<h2>{e(r["server_name"])}</h2><p>{e(r["server_description"])}</p><p><a href="{e(r["listenurl"])}">{e(r["listenurl"])}</a> · {r["bitrate"]} kbit/s{" · " + str(r["listeners"]) if "listeners" in r else ""} · {e(r["title"])}</p>'
                       for r in (j if isinstance(j, list) else [j]))
        return f'<!doctype html><html lang="en"><meta charset="utf-8"><title>{e(self.station["name"])}</title><h1>{e(self.station["name"])}</h1>{rows}</html>'.encode("utf-8")

    async def live(self, reader, writer, ch, kbps, head, addr, q):
        away = bool(head.get("x-radio-send")) and ipaddress.ip_address(addr.split("%")[0]).is_loopback and hmac.compare_digest(head["x-radio-send"].encode("latin-1"), self.token)
        if kbps != 128 and not (ch.meta["hi"] or (away and ch.rings[192])):
            raise Refused(404, "nothing here")
        if not ch.alive():
            raise Refused(503, "this channel is not on the air now", (("Retry-After", "30"),))
        total = sum(c.heads() for c in self.channels.values())
        net = network(addr)
        if away:
            pass
        elif total >= self.a.seats or (total >= self.a.seats / 2 and self.nets[net] >= max(4, self.a.seats // 4)):
            self.said["full"] += 1
            raise Refused(503, "the room is full: come back in a little while", (("Retry-After", "60"),))
        if self.addresses[addr] >= ADDRESS_MAX:
            raise Refused(429, "too many listeners from one address", (("Retry-After", "60"),))
        x = Listener()
        x.writer, x.ch, x.kbps, x.addr, x.net, x.began, x.said, x.left, x.sent = writer, ch, kbps, addr, net, time.monotonic(), None, ICY_EVERY, 0
        x.meta, x.away = head.get("icy-metadata") == "1", away
        x.word = self.words.get(q.get("w", ""))
        if x.word is not None and x.word.net != self.hashed(addr) and x.word.stream is not None:
            x.word = None                                                # another network's page holds it now
        if x.word is not None and x.word.ch != ch.id:                      # the listener changed the channel: the word goes with him and begins anew
            x.word.ch, x.word.total, x.word.cur, x.word.past, x.word.stream = ch.id, 0.0, 0.0, {}, None
        writer.write(answer(200, self.stream_head(ch, kbps, head, addr) + ([("icy-metaint", str(ICY_EVERY))] if x.meta else []), None))
        ring, back, burst = ch.rings[kbps], 0, ch.seq[kbps]
        for seq, _, n, _ in reversed(ring):
            burst, back = seq - 1, back + n * FRAME_S
            if back >= BURST_S:
                break
        x.at = burst
        self.addresses[addr] += 1
        self.nets[net] += 1
        ch.listeners.add(x)
        if x.word is not None:
            x.word.stream = x
            # where in the station's sound this very stream begins: with it the page knows to a fiftieth of a second what is heard, however much lies in its buffer
            start = ch.count[kbps] - round(back / FRAME_S)
            msgs = event("tuned", {"t": text(q.get("t"), 40), "frame": start}) + (event("levels", m) if (m := ch.levels_of(start, ch.levels_said)) else b"")
            for o in list(x.word.outs):
                self.say(o, msgs)
        try:
            self.give(x, ring)
            while await reader.read(1024):                                  # a listener says nothing more; the end of his line is the end
                pass
        finally:
            ch.listeners.discard(x)
            for c, k in ((self.addresses, addr), (self.nets, net)):
                c[k] -= 1
                if c[k] <= 0:
                    del c[k]
            if x.word is not None and x.word.stream is x:
                x.word.stream, x.word.seen = None, time.monotonic()
            writer.transport.abort()                                       # whoever says no more and takes nothing would keep his line, and what waits in it, for ever

    async def events(self, reader, writer, head, addr, q):
        ch = self.channels.get(q.get("c", ""))
        if ch is None:
            raise Refused(404, "nothing here")
        if sum(len(c.events) for c in self.channels.values()) >= self.a.seats * 2 or self.addresses["e " + addr] >= ADDRESS_MAX:
            raise Refused(429, "too many at once", (("Retry-After", "60"),))
        old = self.words.get(q.get("w", ""))
        word = q["w"] if old is not None else secrets.token_urlsafe(12)
        if word not in self.words:
            net = self.hashed(addr)
            if sum(w.net == net for w in self.words.values()) >= NET_PAGES:        # one who opens and closes for ever takes no place but his own
                self.forget(net)
            if len(self.words) > self.a.seats * 4 and not self.forget():
                raise Refused(503, "too many at once", (("Retry-After", "60"),))
            self.words[word] = Word(ch.id, net)
        writer.write(answer(200, [("Content-Type", "text/event-stream; charset=utf-8"), ("Cache-Control", "no-store"), ("X-Accel-Buffering", "no"),
                                  *self.star(head)], None))
        writer.write(f"retry: 4000\nevent: word\ndata: {json.dumps(word)}\n\n".encode())
        writer.write(f"event: station\ndata: {json.dumps(self.channels_json(), ensure_ascii=False)}\n\n".encode("utf-8"))
        writer.write(f"event: now\ndata: {json.dumps(ch.public(), ensure_ascii=False)}\n\n".encode("utf-8"))
        self.addresses["e " + addr] += 1
        self.words[word].pages += 1
        self.words[word].outs.add(writer)
        ch.events.add(writer)
        try:
            while await reader.read(1024):
                pass
        finally:
            ch.events.discard(writer)
            self.addresses["e " + addr] -= 1
            if self.addresses["e " + addr] <= 0:
                del self.addresses["e " + addr]
            if word in self.words:
                self.words[word].pages -= 1
                self.words[word].outs.discard(writer)
                self.words[word].seen = time.monotonic()

    def forget(self, net=None):
        """the word nobody has used the longest goes (of one network, or of all); False: every one is in use"""
        idle = [(w.seen, k) for k, w in self.words.items() if w.stream is None and not w.pages and net in (None, w.net)]
        if idle:
            del self.words[min(idle)[1]]
        return bool(idle)

    def ordered(self):
        order = {c: i for i, c in enumerate(self.station["order"])}
        return sorted(self.channels.values(), key=lambda c: (order.get(c.id, 99), c.id))

    def picture(self):
        """the owner's own picture in a size for a page, or "": a logo of his, or the small one the room makes of it"""
        return "/icon-512.png" if "logo.png" in self.files and "icon-512.png" in self.files else next(("/" + n for n in ("logo.svg", "logo.png", "logo.webp") if n in self.files), "")

    def tongue(self, head):
        """(the reader's language among those of the page, its words)"""
        b, _, tag = self.files.get("words.json", (b"{}", "", ""))
        if self.tongues[0] != tag:
            try:
                self.tongues = (tag, json.loads(b.decode("utf-8")))
            except ValueError:
                self.tongues = (tag, {})
        w = {k: v for k, v in self.tongues[1].items() if isinstance(v, dict)}
        want = [x.split(";")[0].strip().split("-")[0].lower() for x in head.get("accept-language", "")[:200].split(",")]
        k = next((k for k in (("he" if x == "iw" else x) for x in want) if k in w), "en")
        return k, {**w.get("en", {}), **w.get(k, {})}

    def counter(self):
        """the visits' counter that stands on the page now, or None. One on this very computer is none for a listener elsewhere"""
        c = self.station["counter"]
        k = c and counter_of(c)
        return None if k and (this_computer(k["host"]) or this_computer(k["to_host"])) and (self.a.edge or self.a.proxy or self.a.bind != "127.0.0.1") else k

    def page_of(self, ch, head, f):
        """(its bytes, its mark, its policy): the page with what is read before any script runs, or where none does: for a messenger's link card and a phone's home screen the station's name, its line,
        its picture; for the reader the names and the words of the buttons in his language, and a plain player"""
        b, _, tag = f
        if b"<!-- @card -->" not in b:
            return b, tag, CSP
        base, own, st = self.base(head), self.picture(), self.station
        many = len(self.channels) > 1
        name = " · ".join(dict.fromkeys(x for x in (ch.meta["name"] if ch and many else "", st["name"] or (ch.meta["name"] if ch else "")) if x)) or "Radio"
        c = ch or next(iter(self.ordered()), None)
        line = " · ".join(x for x in ((c.meta["line"] if c else "") or st["schedule"].split("\n")[0], "AI music" if st["ai_line"] else "") if x)
        pic = own if own and not own.endswith(".svg") else "/card.jpg" if "card.jpg" in self.files else ""
        rows = [("name", "description", line), ("property", "og:type", "music.radio_station"), ("property", "og:site_name", st["name"]), ("property", "og:title", name), ("property", "og:description", line),
                ("property", "og:url", f"{base}/{ch.id if ch else ''}"), ("property", "og:image", base + pic if pic else ""), ("name", "twitter:card", "summary_large_image" if pic == "/card.jpg" else "summary"),
                ("name", "apple-mobile-web-app-title", st["name"]), ("name", "theme-color", "#fbfaf7" if st["theme"] == "day" else "#1e1e1e")]
        out = f"<title>{attr(name)}</title>\n" + "".join(f'<meta {a}="{k}" content="{attr(v)}">\n' for a, k, v in rows if v) + (f'<link rel="manifest" href="/{c.id}/app.webmanifest">\n' if c else "")
        lang, w = self.tongue(head)
        s = b.decode("utf-8").replace("<!-- @card --><title>Radio</title>", out)
        s = s.replace('<html lang="en"', f'<html lang="{lang}" dir="{"rtl" if lang == "he" else "ltr"}"').replace('data-theme="night"', f'data-theme="{st["theme"]}"', 1)
        s = re.sub(r'data-w="(\w+)">[^<]*<', lambda m: f'data-w="{m[1]}">{attr(w[m[1]])}<' if w.get(m[1]) else m[0], s)
        s = re.sub(r'data-l="(\w+)" aria-label="[^"]*"', lambda m: f'data-l="{m[1]}" aria-label="{attr(w[m[1]])}"' if w.get(m[1]) else m[0], s)
        s = s.replace('<h1 id="station">', '<h1 id="station">' + attr(st["name"] or (c.meta["name"] if c else "")))
        if c:
            s = s.replace("<body", f'<body data-c="{c.id}"', 1).replace('aria-live="polite">', 'aria-live="polite">' + attr(c.meta["name"]), 1)
            s = s.replace("<!-- @plain -->", f'<audio controls preload="none" src="/{c.id}/live.mp3"></audio><a href="/{c.id}/listen.m3u">{attr(base)}/{c.id}/listen.m3u</a>')
        k, policy = self.counter(), CSP
        if k and "</head>" in s:                                       # async, whatever the snippet said: a counter that does not answer holds nothing up. And who listens is told of it
            t = st["counter"]
            s = s.replace("</head>", f'<script id="counter" async src="{attr(t["src"])}"' + "".join(f' {a}="{attr(v)}"' for a, v in t["set"].items()) + "></script>\n</head>", 1)
            told = f'<p id="counted" data-h="{k["to_host"]}">' + attr((w.get("counted") or "Visits are counted by {0}").replace("{0}", f"\u2068{k['to_host']}\u2069")) + "</p>\n"
            at = '<details id="tech">' if '<details id="tech">' in s else "</body>"
            s, policy = s.replace(at, told + at, 1), counter_policy(k)
        b = s.encode("utf-8")
        return b, '"' + hashlib.sha256(b).hexdigest()[:20] + '"', policy

    def app(self, ch):
        """the page as an app of its own on a phone or a computer: the station's name and picture"""
        ground, name = "#fbfaf7" if self.station["theme"] == "day" else "#1e1e1e", self.station["name"] or ch.meta["name"]
        return {"id": "/", "name": name, "short_name": name[:30], "description": self.about(ch), "start_url": "/" + ch.id, "scope": "/", "display": "standalone", "background_color": ground, "theme_color": ground,
                "icons": [{"src": "/" + n, "sizes": f"{k}x{k}", "type": "image/png", "purpose": "any"} for n, k in (("icon.png", 192), ("icon-512.png", 512)) if n in self.files]}

    def channels_json(self):
        rows = []
        for c in self.ordered():
            n = c.now if c.now and c.now["kind"] in ("song", "standin") else None
            rows.append({"id": c.id, "name": c.meta["name"], "line": c.meta["line"], "colour": c.meta["colour"], "on": c.alive(), "title": n["title"] if n else "",
                         "listeners": c.told(), "live": f"/{c.id}/live.mp3", "live192": f"/{c.id}/live-192.mp3" if c.meta["hi"] else None, "fish": c.meta["fish"]})
        return {"station": dict({k: v for k, v in self.station.items() if k not in ("order", "listed", "words", "style", "upcoming", "counter")}, picture=self.picture()), "channels": rows}

    # -- requests
    async def client(self, reader, writer):
        self.open_conns += 1
        peer = (writer.get_extra_info("peername") or ("?",))[0]
        self.lines[peer] += 1
        try:
            # one address holds a hundred and fifty lines (fifty listeners, their pages, their requests); a proxy counts for everybody and does so itself
            if self.open_conns > self.a.seats * 3 + 200 or (self.lines[peer] > ADDRESS_MAX * 3 and peer != self.a.proxy):
                writer.write(answer(503, [("Retry-After", "60")], b"busy"))
                return
            if self.a.private and not at_home(peer):
                return
            sock = writer.get_extra_info("socket")
            if sock is not None:
                sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 65536)      # else a system keeps four megabytes for one who takes nothing
            try:
                raw = await asyncio.wait_for(reader.readuntil(b"\r\n\r\n"), HEAD_WAIT)
            except asyncio.LimitOverrunError:
                writer.write(answer(431, [], b"too long"))
                return
            try:
                await self.request(raw, reader, writer, peer)
            except Refused as e:
                writer.write(answer(e.code, [("Content-Type", "text/plain; charset=utf-8"), ("Cache-Control", "no-store"),
                                             *self.star({})] + list(e.extra), e.words.encode("utf-8"), "HEAD" if raw.startswith(b"HEAD ") else "GET"))
            writer.transport.set_write_buffer_limits(0)                    # so that it waits for the last byte: an answer nobody takes is counted until it is dropped
            await asyncio.wait_for(writer.drain(), CLOSE_S)
        except (asyncio.IncompleteReadError, asyncio.TimeoutError, ConnectionError, OSError):
            pass
        except Exception as e:  # noqa: BLE001   a stranger's request never ends the tower; what went wrong is said once a kind
            self.log("request", e)
        finally:
            self.open_conns -= 1
            self.lines[peer] -= 1
            if self.lines[peer] <= 0:
                del self.lines[peer]
            try:
                if writer.transport.get_write_buffer_size():
                    writer.transport.abort()
                writer.close()
            except (OSError, RuntimeError):
                pass

    async def request(self, raw, reader, writer, peer):
        try:
            first, *rest = raw.decode("latin-1").split("\r\n")
            method, target, proto = first.split(" ")
            head = {}
            for ln in rest:
                if ln:
                    k, sep, v = ln.partition(":")
                    if not sep or k != k.strip() or not k:
                        raise ValueError
                    head[k.lower()] = v.strip()
            if not proto.startswith("HTTP/1.") or not target.startswith("/"):
                raise ValueError
            path, _, query = target.partition("?")
            q = dict(urllib.parse.parse_qsl(query, max_num_fields=8))
        except ValueError:
            raise Refused(400, "this is no request") from None
        if self.a.bind == "127.0.0.1" and not self.a.edge and not self.a.proxy and not own_name(head.get("host", "")):
            raise Refused(403, "this station is for its own computer")         # a name of somebody's site that leads to this computer: his page would read the station as its own
        addr = peer
        if self.a.proxy and peer == self.a.proxy:                          # only the proxy's own word is believed, and only its last one
            said = head.get("x-forwarded-for", "").split(",")[-1].strip()
            try:
                addr = str(ipaddress.ip_address(said))
            except ValueError:
                addr = peer
        if path.startswith("/feed/"):
            return await self.edge(method, path, head, reader, writer, q)
        m = re.fullmatch(r"/([a-z0-9-]{1,24})/(live\.mp3|live-192\.mp3|listen\.m3u|listen\.pls|now\.json|love|app\.webmanifest|(?:words|style)/[0-9a-f]{8,64})", path)
        ch = self.channels.get(m.group(1)) if m else None
        t = time.monotonic()
        while m and ch is None and self.beat < 10 and time.monotonic() - t < 8:      # just begun anew: its airs are on their way, and a player that hears 404 gives up
            await asyncio.sleep(0.2)
            ch = self.channels.get(m.group(1))
        what = m.group(2) if ch else ""
        if method == "OPTIONS" and what == "love" and self.origin_ok(head):
            return writer.write(answer(204, [("Access-Control-Allow-Origin", head["origin"]), ("Access-Control-Allow-Methods", "POST"),
                                             ("Access-Control-Allow-Headers", "content-type"), ("Vary", "Origin")], b""))
        if method == "OPTIONS" and what.startswith("live"):                # a player on another site that asks for the titles first
            return writer.write(answer(204, [*self.star(head), ("Access-Control-Allow-Methods", "GET, HEAD, OPTIONS"), ("Access-Control-Allow-Headers", "*")], b""))
        if method == "POST":
            if what != "love":
                raise Refused(404, "nothing here")
            return await self.post_love(ch, head, reader, writer)
        if method not in ("GET", "HEAD"):
            raise Refused(405, "GET alone", (("Allow", "GET, HEAD"),))
        if what in ("live.mp3", "live-192.mp3"):
            if method == "HEAD":
                if "192" in what and not ch.meta["hi"]:
                    raise Refused(404, "nothing here")
                return writer.write(answer(200, self.stream_head(ch, 192 if "192" in what else 128, head, addr), None))
            return await self.live(reader, writer, ch, 192 if "192" in what else 128, head, addr, q)
        if path == "/events" and method == "GET":
            return await self.events(reader, writer, head, addr, q)
        if what == "now.json":
            return self.json(writer, method, ch.public(), head)
        if what[:6] in ("words/", "style/"):
            r, k = next((r for r in ch.history if r["id"] == what[6:]), None) or (ch.now if ch.now and ch.now["id"] == what[6:] else None), "words" if what[0] == "w" else "style_line"
            if r is None or not r[k]:
                raise Refused(404, "nothing here")
            return self.json(writer, method, {"id": r["id"], what[:5]: r[k]}, head)
        if what == "app.webmanifest":
            return writer.write(answer(200, [("Content-Type", "application/manifest+json; charset=utf-8"), ("Cache-Control", "no-cache")], json.dumps(self.app(ch), ensure_ascii=False).encode("utf-8"), method))
        if path == "/channels.json":
            return self.json(writer, method, self.channels_json(), head)
        if what.startswith("listen."):
            url, name = f"{self.base(head, addr)}/{ch.id}/live.mp3", re.sub(r"[\r\n]", " ", ch.meta["name"])
            if what == "listen.pls":
                body, kind = f"[playlist]\nNumberOfEntries=1\nFile1={url}\nTitle1={name}\nLength1=-1\nVersion=2\n", "audio/x-scpls"
            else:
                body, kind = f"#EXTM3U\n#EXTINF:-1,{name}\n{url}\n", "audio/x-mpegurl"
            return writer.write(answer(200, [("Content-Type", kind), ("Cache-Control", "no-store")], body.encode("utf-8"), method))
        if path == "/status-json.xsl":
            return self.json(writer, method, self.icestats(head), head)
        if path in ("/status.xsl", "/status"):
            return writer.write(answer(200, [("Content-Type", "text/html; charset=utf-8"), ("Cache-Control", "no-store"), ("Content-Security-Policy", CSP)], self.status_page(head), method))
        if path == "/healthz":
            return writer.write(answer(200, [("Content-Type", "text/plain"), ("Cache-Control", "no-store")], b"alive\n", method))
        m = re.fullmatch(r"/cover/([0-9a-f]{8,64})", path)
        if m and m.group(1) in self.covers:
            return writer.write(answer(200, [("Content-Type", "image/jpeg"), ("Cache-Control", "public, max-age=3600"), *self.star(head)],
                                       self.covers[m.group(1)], method))
        name = "index.html" if path == "/" or path[1:] in self.channels else path[1:]
        f = self.files.get(name)
        if f is None or (name == "index.html" and path == "/index.html"):
            raise Refused(404, "nothing here")
        policy = CSP
        if name == "index.html":
            b, tag, policy = self.page_of(self.channels.get(path[1:]), head, f)
            f = (b, f[1], tag)
        h = [("Content-Type", f[1]), ("Cache-Control", "no-cache"), ("ETag", f[2]), ("Vary", "Accept-Language"), ("Content-Security-Policy", policy), ("Referrer-Policy", "no-referrer")]
        if head.get("if-none-match") == f[2]:
            return writer.write(answer(304, h, b""))
        return writer.write(answer(200, h, f[0], method))

    def json(self, writer, method, obj, head):
        writer.write(answer(200, [("Content-Type", "application/json; charset=utf-8"), ("Cache-Control", "no-store"), *self.star(head)],
                            json.dumps(obj, ensure_ascii=False).encode("utf-8"), method))

    def origin_ok(self, head):
        o = head.get("origin", "")
        return bool(o) and (o.partition("://")[2] == head.get("host", "?") or o in self.a.origins)

    async def post_love(self, ch, head, reader, writer):
        if not self.origin_ok(head):
            raise Refused(403, "hearts are given on the station's own page")
        if not self.station["hearts"]:
            raise Refused(404, "nothing here")
        n = int(head["content-length"]) if re.fullmatch(r"[0-9]{1,9}", head.get("content-length", "")) else -1
        if not 0 < n <= BODY_MAX:
            raise Refused(413, "too long")
        body = await asyncio.wait_for(reader.readexactly(n), HEAD_WAIT)
        try:
            j = json.loads(body.decode("utf-8"))
            word, airing = str(j["w"]), str(j["a"])
        except (ValueError, KeyError, TypeError):
            raise Refused(400, "this is no heart") from None
        code, words = ch.love(word, airing)
        extra = [("Access-Control-Allow-Origin", head["origin"]), ("Vary", "Origin")]
        writer.write(answer(code, [("Content-Type", "application/json; charset=utf-8"), ("Cache-Control", "no-store")] + extra,
                            json.dumps({"ok": code == 200, "say": words}).encode()))

    # -- an edge's own door
    async def edge(self, method, path, head, reader, writer, q):
        given = head.get("authorization", "")
        if not self.a.edge or not hmac.compare_digest(given.encode("latin-1"), b"Bearer " + self.token):
            if self.a.edge:
                self.said["token"] += 1
                await asyncio.sleep(1)
            raise Refused(404, "nothing here")
        if method == "GET" and path == "/feed/sums":
            after = q.get("after", "")
            seqs = dict(x.split(":") for x in after.split(",") if re.fullmatch(r"[a-z0-9-]{1,24}:\d{1,12}", x))
            return self.json(writer, method, {"v": VERSION, "channels": {c.id: self.sums(c, int(seqs.get(c.id, 0))) for c in self.channels.values()}}, head)
        cid = path[6:]
        if method != "PUT" or not CHANNEL_ID.fullmatch(cid):
            raise Refused(404, "nothing here")
        if "chunked" not in head.get("transfer-encoding", "").lower():
            raise Refused(411, "a feed comes in pieces")
        if head.get("expect", "").lower() == "100-continue":
            writer.write(b"HTTP/1.1 100 Continue\r\n\r\n")
        ch, body = self.channel(cid), Chunked(reader)
        try:
            await self.feed(ch, body.readexactly, body)
        except (ValueError, asyncio.IncompleteReadError, asyncio.TimeoutError) as e:
            self.log("feed", e)
            raise Refused(400, "the feed broke off") from None
        raise Refused(409, "another feed took this channel")

    # -- time
    async def clock(self):
        t0 = time.monotonic()
        while True:
            await asyncio.sleep(0.12)
            t = time.monotonic()
            for ch in list(self.channels.values()):
                if t - ch.sound_at > QUIET_S and (ch.standins or ch.sound_at > 0):
                    try:
                        ch.stand_in(t)
                    except (OSError, ValueError) as e:
                        self.log("stand-in", e)
            if t - t0 < 1:
                continue
            dt, t0 = t - t0, t
            for x in [x for ch in self.channels.values() for x in ch.listeners]:
                if x.word is not None and x.word.stream is x:            # one word on twenty lines hears no faster
                    x.word.total += min(dt, t - x.began)
                    x.word.cur += min(dt, t - x.began)
            for k in [k for k, w in self.words.items() if w.stream is None and not w.pages and t - w.seen > WORD_S]:
                del self.words[k]
            for ch in self.channels.values():
                n = ch.counted()
                ch.peak = max(ch.peak, n)
                if self.beat % 2 == 0:
                    ch.tell_levels()
                if ch.events and (n != ch.said_n and t - ch.said_at > 5 or t - ch.said_at > 20):
                    ch.said_n, ch.said_at = n, t
                    ch.tell("listeners", ch.told())
                for x in list(ch.listeners):                               # one who takes nothing falls behind the ring and is let go
                    r = ch.rings[x.kbps]
                    if r and x.at < r[0][0] - 1:
                        self.said["slow"] += 1
                        x.writer.transport.abort()
            self.beat += 1
            if self.beat % 2 == 0:
                self.reread()
            self.write_beat()

    def write_beat(self):
        if self.beat_fd is None:
            return
        k = self.counter()
        b = json.dumps({"kind": "tower", "counter": k["host"] if k else "", "pid": os.getpid(), "parent": os.getppid(), "beat": self.beat, "port": self.port, "intake": self.intake_port, "walled": self.walled,
                        "bind": self.a.bind, "seats": self.a.seats, "soft": self.a.soft, "listeners": sum(c.heads() for c in self.channels.values()),
                        "said": dict(self.said)}).encode()
        try:
            os.pwrite(self.beat_fd, b.ljust(1024), 0) if hasattr(os, "pwrite") else (os.lseek(self.beat_fd, 0, 0), os.write(self.beat_fd, b.ljust(1024)))
        except OSError:
            pass

    def log(self, what, e):
        self.said[what] += 1
        if self.said[what] < 20 or self.said[what] % 1000 == 0:
            log_line(f"[tower] {what}: {type(e).__name__} {str(e)[:120]}")

    async def run(self):
        self.beat_fd = None
        self.port, self.intake_port = self.a.port, 0
        if self.a.beat:
            self.beat_fd = os.open(self.a.beat, os.O_WRONLY | os.O_CREAT | getattr(os, "O_BINARY", 0), 0o600)
        inner = await asyncio.start_server(self.intake, "127.0.0.1", self.a.intake) if not self.a.edge else None
        if inner:
            self.intake_port = inner.sockets[0].getsockname()[1]
        outer, until, told = None, time.monotonic() + PORT_WAIT_S, False
        while outer is None:                                                 # held for a moment by an outgoing line of some program (a system may give those any port): waited for
            try:
                outer = await asyncio.start_server(self.client, self.a.bind, self.a.port, limit=HEAD_MAX, backlog=512, reuse_address=os.name != "nt")
            except OSError as e:
                if not told or time.monotonic() > until:
                    log_line(f"[tower] port {self.a.port} cannot be opened: {e.strerror or e}" + ("" if told else ": tried again for a while"))
                told = True
                if time.monotonic() > until:
                    return 3
                self.beat += 1
                self.port = 0                                              # no door yet, and it does not hang
                self.write_beat()
                self.port = self.a.port
                await asyncio.sleep(0.3)
        self.port = outer.sockets[0].getsockname()[1]
        if self.a.wall:
            tmp = [] if self.a.store else [tempfile.gettempdir()]
            self.walled = wall([*([self.a.public] if self.a.public else []), os.path.dirname(os.__file__), "/usr/lib", "/lib", "/lib64", "/etc/ld.so.cache", "/dev/urandom", "/dev/null"],
                               [self.a.store] if self.a.store else tmp)
            if self.a.wall == "must" and self.walled != "net":
                log_line("[tower] this system cannot wall the tower in (Landlock with its network part, Linux 6.7): not opened to everybody")
                return 4
        self.load_store()
        self.write_beat()
        log_line(f"[tower] on {self.a.bind}:{self.port}" + (" · an edge" if self.a.edge else "") + (f" · walled in ({self.walled})" if self.walled else ""))
        await self.clock()


class Chunked:
    """the body of an endless PUT, read as one stream"""

    def __init__(self, reader):
        self.r, self.buf = reader, b""

    async def readexactly(self, n):
        while len(self.buf) < n:
            size = await self.r.readline()
            if not size:
                raise asyncio.IncompleteReadError(self.buf, n)
            try:
                k = int(size.split(b";")[0].strip(), 16)
            except ValueError:
                raise ValueError("a broken chunk") from None
            if k == 0:
                raise asyncio.IncompleteReadError(self.buf, n)
            if k > 1 << 20:
                raise ValueError("a chunk over its size")
            left = k
            parts = [self.buf]
            while left:
                b = await self.r.read(min(left, 65536))
                if not b:
                    raise asyncio.IncompleteReadError(self.buf, n)
                parts.append(b)
                left -= len(b)
            self.buf = b"".join(parts)
            await self.r.readexactly(2)
        out, self.buf = self.buf[:n], self.buf[n:]
        return out


WHY = {200: "OK", 204: "No Content", 304: "Not Modified", 400: "Bad Request", 403: "Forbidden", 404: "Not Found", 405: "Method Not Allowed", 409: "Conflict",
       411: "Length Required", 413: "Content Too Large", 429: "Too Many Requests", 431: "Request Header Fields Too Large", 503: "Service Unavailable"}


def own_name(host):
    """whether a Host may be this very computer's: an address in numbers, localhost, a name of one word, or none said"""
    h = re.sub(r":\d+$", "", host.lower()).rstrip(".")
    return "." not in h or h.startswith("[") or h.endswith(".localhost") or bool(re.fullmatch(r"[0-9.]+", h))


def answer(code, head, body, method="GET"):
    h = [f"HTTP/1.1 {code} {WHY.get(code, 'OK')}", "Connection: close", "X-Content-Type-Options: nosniff"] + [f"{k}: {v}" for k, v in head]
    if body is not None and code != 204:
        h.append(f"Content-Length: {len(body)}")
    b = ("\r\n".join(h) + "\r\n\r\n").encode("latin-1", "replace")
    return b if body is None or method == "HEAD" else b + body


def attr(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def icy_text(s):
    """a header's value: its UTF-8 bytes as latin-1 letters, no line's end"""
    return re.sub(r"[\r\n]", " ", s).encode("utf-8").decode("latin-1")


def options(argv):
    p = argparse.ArgumentParser(description="The Radio's tower: the public side of the station")
    p.add_argument("--port", type=int, default=8000)
    p.add_argument("--bind", default="127.0.0.1")
    p.add_argument("--intake", type=int, default=0)
    p.add_argument("--seats", type=int, default=100)
    p.add_argument("--public", default="")
    p.add_argument("--token-file", required=True)
    p.add_argument("--beat", default="")
    p.add_argument("--edge", action="store_true")
    p.add_argument("--store", default="")
    p.add_argument("--proxy", default="", help="the proxy in front, its address; none: nobody's X-Forwarded-For is believed")
    p.add_argument("--no-proxy", action="store_true", help="an edge with no proxy in front of it")
    p.add_argument("--origins", default="", help="other sites whose pages may give hearts: https://a.example,https://b.example")
    p.add_argument("--soft", default="", help="the mark of the settings that change without a new start (the keeper's own)")
    p.add_argument("--private", action="store_true", help="answers this machine and the home network alone")
    p.add_argument("--wall", nargs="?", const="try", choices=("try", "must"), default="")
    a = p.parse_args(argv)
    a.origins = [x for x in a.origins.split(",") if x]
    a.seats = max(1, min(20000, a.seats))
    if a.proxy:
        a.proxy = str(ipaddress.ip_address(a.proxy))
    if a.edge and not a.proxy and not a.no_proxy:
        p.error("an edge stands behind a proxy: name its address (--proxy 127.0.0.1), else every listener is one address; or --no-proxy")
    if a.edge and not a.store:
        p.error("an edge keeps the stand-ins: --store FOLDER")
    return a


def files_for(seats):
    """room for so many lines at once"""
    try:
        import resource
        hard = resource.getrlimit(resource.RLIMIT_NOFILE)[1]
        want = seats * 3 + 600
        resource.setrlimit(resource.RLIMIT_NOFILE, (min(want, hard) if hard != resource.RLIM_INFINITY else want, hard))
    except (ImportError, ValueError, OSError):
        pass


def main(argv):
    a = options(argv)
    if a.store:
        os.makedirs(a.store, exist_ok=True)
    with open(a.token_file, "rb") as f:
        token = f.read().strip()
    if len(token) < 24:
        log_line("[tower] the token is too short")
        return 2
    files_for(a.seats)
    try:
        import resource
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    except (ImportError, ValueError, OSError):
        pass
    try:
        return asyncio.run(Tower(a, token).run()) or 0
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
