"""HERESY 3519 · what the Radio's tests share: a listener, an air that gives a tone in time, a request sent as it is written. No test by itself."""
import json
import socket
import subprocess
import threading
import time

import radio_tower as tw

FAILED = []


def check(ok, what):
    if not ok:
        FAILED.append(what)
    print(("  ok   " if ok else "  FAIL ") + what, flush=True)
    return ok


def mp3(seconds, f):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-f", "lavfi", "-i", f"sine=f={f}:r=48000:d={seconds}", "-ac", "2", "-b:a", "128k", "-c:a", "libmp3lame", "-reservoir", "0",
                          "-write_xing", "0", "-id3v2_version", "0", "-f", "mp3", "pipe:1"], capture_output=True, check=True).stdout
    assert tw.frames_ok(raw, 384)
    return raw


class Air(threading.Thread):
    """an air that gives a tone in time to whoever holds .intake"""

    def __init__(self, house, cid, sound, token, **meta):
        super().__init__(daemon=True)
        self.s = socket.create_connection(("127.0.0.1", house.intake))
        self.s.sendall((json.dumps({"token": token, "c": cid}) + "\n").encode())
        self.sound, self.n, self.live, self.back = sound, 0, True, []
        self.lock = threading.Lock()
        self.give(tw.pack_json(b"H", dict({"run": tw.secrets.token_hex(3), "name": cid.title(), "line": "a line", "colour": "red"}, **meta)))
        threading.Thread(target=self.hear, daemon=True).start()
        self.start()

    def give(self, m):
        with self.lock:
            self.s.sendall(m)

    def hear(self):
        try:
            for ln in self.s.makefile("rb"):
                self.back.append(json.loads(ln))
        except (OSError, ValueError):
            pass

    def run(self):
        t0 = time.monotonic()
        while self.live:
            k = self.n % (len(self.sound) // 384 - 8)
            try:
                self.give(tw.pack_sound(128, self.n, self.sound[k * 384:(k + 8) * 384]))
            except OSError:
                return
            self.n += 8
            time.sleep(max(0, t0 + self.n * 0.024 - 1.0 - time.monotonic()))

    def now(self, title, aid=None, **k):
        aid = aid or tw.secrets.token_hex(6)
        self.give(tw.pack_json(b"N", dict({"id": aid, "kind": "song", "title": title, "seconds": 200, "model": "YuE2-RS-FTW-4.6B"}, **k)))
        return aid


def ask(port, path, method="GET", body=b"", head=(), timeout=5, raw=None, host="radio"):
    """(code, head, body) of one request"""
    s = socket.create_connection(("127.0.0.1", port), timeout=timeout)
    h = [f"{method} {path} HTTP/1.1", f"Host: {host}"] + list(head) + ([f"Content-Length: {len(body)}"] if body else [])
    s.sendall(raw if raw is not None else ("\r\n".join(h) + "\r\n\r\n").encode() + body)
    b = b""
    try:
        while True:
            d = s.recv(65536)
            if not d:
                break
            b += d
    except (socket.timeout, ConnectionError):
        pass
    s.close()
    h, _, r = b.partition(b"\r\n\r\n")
    return (int(h.split(b" ")[1]) if h.startswith(b"HTTP/1.1 ") else 0), h.decode("latin-1"), r


def tune(port, cid, head=(), q=""):
    """a listener: (his line, the answer's head, the first sound)"""
    s = socket.create_connection(("127.0.0.1", port), timeout=5)
    s.sendall(("\r\n".join([f"GET /{cid}/live.mp3{q} HTTP/1.1", "Host: x"] + list(head)) + "\r\n\r\n").encode())
    b = b""
    while b"\r\n\r\n" not in b:
        d = s.recv(4096)
        if not d:
            break
        b += d
    h, _, r = b.partition(b"\r\n\r\n")
    return s, h.decode("latin-1"), r


def hear(s, seconds, first=b""):
    b, t = first, time.monotonic()
    s.settimeout(0.5)
    while time.monotonic() - t < seconds:
        try:
            d = s.recv(65536)
            if not d:
                break
            b += d
        except socket.timeout:
            pass
    return b
