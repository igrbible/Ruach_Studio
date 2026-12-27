"""HERESY 3519 · the Radio's room at an address of its own (heresy: radio/DESIGN.md §1): a listener the lab opens on 7780 (RUACH_RADIO_PORT). Held by an
outgoing line of some program it is waited for; held by another program that listens there, the room opens on the next free to 7789 and takes its own too
as soon as it is let go, so that the radio is an app and a window of its own and not a tab of the Studio, works while the engine restarts, and can stream. An
allow-list and nothing else: the room's page and what belongs to it, /api/radio/… (radio.py), its changes by SSE, the monitor. Who may look is the Studio's
own answer (Engine → Security, user/access.json, by the https door's rule); what reaches the public wants the owner's key (radio.py).

    start(kit) → the port or None          port() → where it stands          stop() → closed (the switch, off)"""
import collections
import json
import os
import re
import select
import socket
import sys
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import byte_ranges
import origin_gate
import radio
import radio_ports

AT = {"port": None, "turn": 0, "doors": []}                         # turn: which opening this is; doors: the servers that stand open
# the page's own files, made by build.sh into build/tools/public/: these names and no other
FILES = {"/": ("radio.html", "text/html; charset=utf-8"), "/radio.webmanifest": ("radio.webmanifest", "application/manifest+json"),
         "/radio-sw.js": ("radio-sw.js", "text/javascript; charset=utf-8"), "/pwa/radio-192.png": ("pwa/radio-192.png", "image/png"),
         "/pwa/radio-512.png": ("pwa/radio-512.png", "image/png"), "/favicon.ico": ("favicon.ico", "image/x-icon")}
FONT = re.compile(r"/fonts/([A-Za-z0-9_][A-Za-z0-9_.-]{0,120}\.(woff2|ttf))|/fonts/(-[A-Za-z0-9_-]{8,80}\.(woff2))")      # the Studio's own faces, lab/fonts
CSP = ("default-src 'none'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; media-src 'self' blob:; connect-src 'self'; "
       "font-src 'self' data:; manifest-src 'self'; worker-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
STREAMS, GUESTS = threading.BoundedSemaphore(24), threading.BoundedSemaphore(16)      # windows open at once; of those without the owner's key, so that he always finds a place
WAIT_S = 20.0                                                    # so long its own port is waited for before a door beside it is opened
LINES, LINES_EACH = 240, 60                                      # lines open at once, in all and from one address: each is a thread of the lab


def port():
    return AT["port"]


def let_in(peer):
    """the Studio's own rule: this machine always; else user/access.json, as the https door reads it"""
    if radio.own_address(peer):
        return True
    try:
        import tls_door
        return bool(tls_door.allowed(peer))
    except Exception as e:  # noqa: BLE001   a rule that does not read lets nobody in but this machine
        print(f"[lab] the Radio's room could not read who may come in: {e}", file=sys.stderr, flush=True)
        return False


class Room(BaseHTTPRequestHandler):
    server_version, sys_version, protocol_version, kit = "ruach-radio", "", "HTTP/1.1", None
    timeout = 60
    shut = property(lambda self: getattr(self.server, "shut", False))      # its door was closed: a line still held gets no more
    named = None                                                  # whom the https door named on this line

    def log_message(self, *a):
        pass

    def parse_request(self):
        """A line that ends in a bare LF is refused: the https door reads on to the CRLF, and what a guest writes in between would be read here as headers of the
        door's own, X-Ruach-Peer: 127.0.0.1 among them, and he as the owner"""
        if self.raw_requestline.endswith(b"\r\n"):
            return super().parse_request()
        self.requestline, self.request_version, self.command, self.close_connection = "", "HTTP/1.1", "", True
        self.said(400, "a request ends its lines as HTTP asks")
        return False

    def peer(self):
        """who asks: the https door on this machine names its visitor (X-Ruach-Peer); nobody else's word is taken"""
        p = self.client_address[0].replace("::ffff:", "")
        said = self.headers.get("X-Ruach-Peer") if radio.own_address(p) else None
        return said.replace("::ffff:", "") if said else p

    def give(self, code, data, ctype="application/json; charset=utf-8", more=()):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        for k, v in more:
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def said(self, code, words):
        self.give(code, json.dumps({"error": words}, ensure_ascii=False).encode("utf-8"))

    def ask(self, method):
        try:
            # Every request says its whole length or is refused, its line closed: through the https door many requests of one visitor come on one line from this very
            # machine, and a body left unread would be read as the next request, one that names no visitor and so would be the owner's own
            n = self.headers.get("Content-Length") or "0"
            if self.headers.get("Transfer-Encoding") or not re.fullmatch(r"[0-9]{1,9}", n) or len(self.headers.get_all("Content-Length") or ()) > 1 or (method != "POST" and int(n)):
                self.close_connection = True
                return self.said(400, "a request says how long it is, and only an order has a body")
            said = self.headers.get("X-Ruach-Peer")
            if len(self.headers.get_all("X-Ruach-Peer") or ()) > 1:
                self.close_connection = True
                return self.said(400, "one visitor has one name")
            if self.named not in (None, said) and self.named:
                self.close_connection = True
                return self.said(400, "this line was another visitor's")
            self.named = said or ""
            if self.shut:
                self.close_connection = True
                return self.said(503, "the Broadcaster is switched off")
            why = origin_gate.refusal(method, urllib.parse.urlsplit(self.path).path, self.headers)
            peer = self.peer()
            if not why and not let_in(peer):
                why = "the Studio answers only those its owner lets in (Engine → Security)"
            if why:
                self.close_connection = True
                return self.said(403, why)
            u = urllib.parse.urlsplit(self.path)
            q = {k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()}
            raw = b""
            if method == "POST":
                if int(n) > 4 << 20:
                    self.close_connection = True
                    return self.said(413, "too long")
                raw = self.rfile.read(int(n))
            if u.path.startswith("/api/radio/") or u.path == "/api/radio":
                r = u.path[len("/api/radio"):].strip("/")
                if method == "GET" and r in ("events", "monitor.mp3"):
                    s = radio.at(q.get("scope", ""))
                    guest = not radio.own_address(peer) and not s.keys.knows(s.keys.given(self.headers, None))
                    if guest and not GUESTS.acquire(blocking=False):
                        return self.said(503, "too many windows of the room are open")
                    if not STREAMS.acquire(blocking=False):
                        if guest:
                            GUESTS.release()
                        return self.said(503, "too many windows of the room are open")
                    try:
                        self.close_connection = True
                        return self.events(q, peer) if r == "events" else self.monitor(q)
                    finally:
                        STREAMS.release()
                        if guest:
                            GUESTS.release()
                a = radio.answer(method, r, q, raw, self.headers, peer)
                if isinstance(a[1], Path):                             # a take's own sound for the owner's ear
                    return byte_ranges.send(self, a[1], a[2], cache="private, no-cache")
                return self.give(*self.swap(a))
            if method == "POST":
                return self.said(404, "unknown path")
            f, m = FILES.get(u.path), FONT.fullmatch(u.path)
            p = self.kit / "build" / "tools" / "public" / f[0] if f else None
            if m:
                name = m.group(1) or m.group(3)
                p, f = Path(__file__).resolve().parent / "fonts" / name, (name, "font/woff2" if name.endswith("woff2") else "font/ttf")
            if p is None or not p.is_file():
                if u.path == "/":
                    return self.give(200, b"<!doctype html><meta charset=utf-8><title>Ruach Radio</title><p>The room's page is not built yet: ./build.sh makes it.",
                                     "text/html; charset=utf-8")
                return self.said(404, "unknown path")
            s = p.stat()
            tag = f'"{s.st_mtime_ns:x}-{s.st_size:x}"'
            more = [("Cache-Control", "public, max-age=2592000" if m else "no-cache"), ("ETag", tag), ("Content-Security-Policy", CSP)]
            if self.headers.get("If-None-Match") == tag:
                return self.give(304, b"", f[1], more)
            return self.give(200, p.read_bytes(), f[1], more)
        except (ConnectionError, socket.timeout):
            self.close_connection = True
        except (ValueError, OSError) as e:
            self.close_connection = True
            self.said(400, str(e))

    @staticmethod
    def swap(a):
        code, data, ctype, more = a
        return code, data.replace(b'"/radio/cover', b'"/api/radio/cover') if ctype.startswith("application/json") else data, ctype, more

    def do_GET(self):
        self.ask("GET")

    def do_HEAD(self):
        self.ask("GET")

    def do_POST(self):
        self.ask("POST")

    def head(self, ctype):
        self.send_response(200)
        for k, v in (("Content-Type", ctype), ("Cache-Control", "no-store"), ("X-Accel-Buffering", "no"), ("X-Content-Type-Options", "nosniff"), ("Connection", "close")):
            self.send_header(k, v)
        self.end_headers()

    def events(self, q, peer):
        """the state whole at once, then whenever it changed, looked at once a second; a word every fifteen seconds that the line is alive. c=CHANNEL: that
        channel's needles too, on the same line (a browser gives an address six lines in all, and two windows of the room are often open)"""
        s = radio.at(q.get("scope", ""))
        local = radio.own_address(peer)
        key = local or s.keys.knows(s.keys.given(self.headers, None))
        self.head("text/event-stream; charset=utf-8")
        last, t, c, ear, buf = None, time.monotonic(), q.get("c", ""), None, b""
        try:
            while not self.shut:
                if ear is None and c in s.ids():
                    ear, buf = self.ear(s, c), b""
                self.look(s, key, local, last)
                last, t = self.told, time.monotonic() if self.told != last else t
                if time.monotonic() - t > 15:
                    t = time.monotonic()
                    self.wfile.write(b": alive\n\n")
                    self.wfile.flush()
                end = time.monotonic() + 1
                while (left := end - time.monotonic()) > 0:
                    if ear is None:
                        time.sleep(left)
                        break
                    if not select.select([ear], [], [], left)[0]:
                        continue
                    try:
                        d = ear.recv(4096)
                    except OSError:
                        d = b""
                    if not d:                                               # that air ended: looked for again in a second
                        ear.close()
                        ear = None
                        continue
                    *rows, buf = (buf + d).split(b"\n")
                    if rows and len(rows[-1]) < 60:
                        self.wfile.write(b"event: level\ndata: " + rows[-1] + b"\n\n")
                        self.wfile.flush()
        finally:
            if ear is not None:
                ear.close()

    @staticmethod
    def ear(s, c):
        """a line of an air's levels, or None while it is off"""
        j = s.now_of(c)
        if not j.get("port"):
            return None
        try:
            a = socket.create_connection(("127.0.0.1", int(j["port"])), timeout=3)
            a.sendall((json.dumps({"token": (s.root / "run" / "token").read_text(encoding="ascii").strip(), "op": "levels"}) + "\n").encode())
            return a
        except (OSError, ValueError):
            return None

    def look(self, s, key, local, last):
        """the state sent when it is another than the one told before"""
        j = s.state(key, local)
        sig = {k: v for k, v in j.items() if k != "at"}
        for c in sig["channels"]:
            c["now"] = c["now"] and {k: v for k, v in c["now"].items() if k != "pos"}
            c["level"] = None
        sig = json.dumps([sig["rev"], sig["station"], sig["tower"], sig["feed"], sig["busy"], sig["measuring"], sig["full"], sig["said"], sig["service"].get("up"),
                          [{k: v for k, v in c.items() if k not in ("chain",)} | {"chain": {k: v for k, v in c["chain"].items() if k != "load"}} for c in sig["channels"]]],
                         sort_keys=True)
        self.told = sig
        if sig != last:
            self.wfile.write(self.swap((200, b"event: state\ndata: " + json.dumps(j, ensure_ascii=False).encode("utf-8") + b"\n\n", "application/json", ()))[1])
            self.wfile.flush()

    def monitor(self, q):
        """the owner's own ears: the channel's stream as it leaves the encoder, past the tower and counted nowhere"""
        s, c = radio.at(q.get("scope", "")), q.get("c", "")
        j = s.now_of(c) if re.fullmatch(r"[a-z0-9-]{1,24}", c) else {}
        if not j.get("port"):
            return self.said(404, "this channel is not on the air")
        token = (s.root / "run" / "token").read_text(encoding="ascii").strip()
        with socket.create_connection(("127.0.0.1", int(j["port"])), timeout=3) as a:
            a.settimeout(20)
            a.sendall((json.dumps({"token": token, "op": "listen"}) + "\n").encode())
            self.head("audio/mpeg")
            while not self.shut:
                b = a.recv(65536)
                if not b:
                    return
                self.wfile.write(b)


class Server(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 64

    def __init__(self, *a):
        super().__init__(*a)
        self.open, self.count = collections.Counter(), threading.Lock()

    def process_request(self, request, client_address):
        """a line more than there is room for is shut at once: a flood of silent lines takes the lab no thread"""
        a = client_address[0]
        with self.count:
            full = sum(self.open.values()) >= LINES or (self.open[a] >= LINES_EACH and not radio.own_address(a.replace("::ffff:", "")))
            if not full:
                self.open[a] += 1
        if full:
            return self.shutdown_request(request)
        try:
            super().process_request(request, client_address)
        except RuntimeError:                                      # no thread to be had
            self.gone(a)
            self.shutdown_request(request)

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self.gone(client_address[0])

    def gone(self, a):
        with self.count:
            self.open[a] -= 1
            if self.open[a] <= 0:
                del self.open[a]

    def handle_error(self, request, client_address):
        pass


def start(kit, say=lambda s: print(s, file=sys.stderr, flush=True)):
    if AT["port"] or AT.get("waits"):
        return AT["port"]
    want = int(os.environ.get("RUACH_RADIO_PORT") or 7780)
    if not want:
        return None
    Room.kit = Path(kit)
    host = os.environ.get("LAB_HOST_RADIO") or ("0.0.0.0" if sys.platform.startswith("linux") else "127.0.0.1")
    if open_at(host, want):
        say(f"[lab] the Radio's room on :{want}")
        return want
    taken = radio_ports.heard(want)
    if not taken:                                                   # an outgoing line has it for a moment: it is waited for, a second here and the rest beside the lab's start
        end = time.monotonic() + 1
        while time.monotonic() < end:
            time.sleep(0.05)
            if open_at(host, want):
                say(f"[lab] the Radio's room on :{want}")
                return want
    if taken:
        beside(host, want, say)
    AT["waits"] = True
    threading.Thread(target=wait_for, args=(host, want, taken, say, AT["turn"]), daemon=True, name="radio-room-port").start()
    return AT["port"]


def stop(say=lambda s: print(s, file=sys.stderr, flush=True)):
    """the switch, off: the port is given back and the windows open on it get no more. What is on the air is not its business"""
    with DOOR:
        doors, was = AT["doors"], AT["port"]
        AT.update(port=None, waits=False, turn=AT["turn"] + 1, doors=[])
        for d in doors:                                                  # inside the lock: switched on again at once, its own port is free
            d.shut = True
            d.shutdown()
            d.server_close()
    if was:
        say(f"[lab] the Radio's room on :{was} is closed")


DOOR = threading.Lock()


def open_at(host, p, turn=None):
    with DOOR:
        if turn not in (None, AT["turn"]):                               # switched off while its port was waited for
            return False
        if sys.platform.startswith("win") and radio_ports.heard(p):      # there a port can be opened over another program's
            return False
        try:
            srv = Server((host, p), Room)
        except OSError:
            return False
        AT["port"] = p
        AT["doors"] = AT["doors"] + [srv]
    threading.Thread(target=srv.serve_forever, daemon=True, name="radio-room").start()
    return True


def beside(host, want, say, turn=None):
    """a door next to its own: those no outgoing line can take first; never 7781, the https door's own second run"""
    rest = [p for p in range(want + 1, want + 10) if p != 7781]
    for p in sorted(rest, key=radio_ports.may_be_lent):
        if open_at(host, p, turn):
            say(f"[lab] the Radio's room on :{p} ({want} is taken)")
            return True
    say(f"[lab] the Radio's room found no free port from {want} on")
    return False


def wait_for(host, want, taken, say, turn, patience=WAIT_S):
    """its own port taken the moment it is free, an app installed at that address finds the room again; until then, after a while, a door beside it"""
    t = time.monotonic()
    while not open_at(host, want, turn):
        if turn != AT["turn"]:
            return
        if AT["port"] is None and time.monotonic() - t > patience:
            beside(host, want, say, turn)
        time.sleep(0.1 if time.monotonic() - t < patience else 5)
    AT["waits"] = False
    say(f"[lab] the Radio's room on :{want}" + (", its own port again" if taken else ""))
