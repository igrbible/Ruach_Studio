"""HERESY 3519 · what the Radio's tests share: a listener, an air that gives a tone in time, a request sent as it is written. No test by itself.
HERESY 3565: begun by itself (test_radio_kit.py PUBLIC-FOLDER) it is a station for the listeners' page to be tried on (tools/check-radio-page.mjs): a real tower
with two channels whose songs are rising tones, 400 Hz and 40 more every second, so that whoever hears one knows how far it is. It says its port and obeys
words on its input: voice NAME SECONDS (the host alone) · over NAME SECONDS (over the next song's beginning) · cut (every line breaks) · dark SECONDS (the tower goes and comes back) · page {json} · drop (the song after the next leaves the line of «rock») · end"""
import json
import os
import socket
import subprocess
import sys
import tempfile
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


# ------------------------------------------------------------------ a station for the page (HERESY 3565)
SONGS = [("Iron morning", ["industrial metal", "male vocal", "dark"], "hard"), ("The lamp", ["folk", "female vocal", "tender"], "folk"), ("Iron evening", ["industrial metal", "male vocal"], "hard"),
         ("Quiet water", ["bossa nova", "female vocal", "warm"], "calm"), ("", [], ""), ("Iron night", ["heavy metal", "male vocal"], "hard"), ("A long way home", ["gospel", "choir"], "sacred")]


BARE = ("The lamp", "Quiet water")                      # no shape is known of these; on the channel «hall» they have no words either
SHAPE = "".join("0123456789abcdefghijklmnopqrstuvwxyz"[int(4 + 31 * abs(((i * 7 % 200) / 200) - 0.5) * 2 * (0.35 if 60 < i < 90 else 1))] for i in range(200))


def sweep(seconds):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-f", "lavfi", "-i", f"aevalsrc=(0.3*sin(2*PI*(400*t+20*t*t))+0.12*random(0))*(0.55+0.45*sin(4*t)):s=48000:d={seconds}", "-ac", "2", "-b:a", "128k",
                          "-c:a", "libmp3lame", "-reservoir", "0", "-write_xing", "0", "-id3v2_version", "0", "-f", "mp3", "pipe:1"], capture_output=True, check=True).stdout
    return raw[:len(raw) // 384 * 384]


def stand(public, seconds=24):
    work = tempfile.mkdtemp(prefix="radio-page-")
    token, beat, me = os.path.join(work, "token"), os.path.join(work, "beat.json"), tw.__file__
    with open(token, "w", encoding="ascii") as f:
        f.write("t" * 32)
    port, proc, hold = [0], [None], threading.Lock()

    def begin():
        proc[0] = subprocess.Popen([sys.executable, "-c", f"import sys; sys.path.insert(0, {os.path.dirname(me)!r}); import radio_tower as t; t.HEART_S = 8.0; sys.exit(t.main(sys.argv[1:]))", "--port", str(port[0]), "--token-file", token, "--public", public, "--beat", beat], stderr=subprocess.DEVNULL)
        end = time.monotonic() + 20
        while time.monotonic() < end:
            try:
                with open(beat, encoding="utf-8") as f:
                    j = json.load(f)
                if j["pid"] == proc[0].pid and j["port"]:
                    port[0] = j["port"]
                    return j["intake"]
            except (OSError, ValueError, KeyError):
                pass
            time.sleep(0.05)
        raise SystemExit("the tower did not begin")
    songs = {k: sweep(k) for k in (seconds, 5)}
    intake, page = [begin()], [{"name": "A station", "theme": "night", "count": "always", "words": True, "style": True, "order": ["rock", "hall"]}]
    said, over = {"rock": [], "hall": []}, {}

    class Channel(threading.Thread):
        def __init__(self, cid, at):
            super().__init__(daemon=True)
            self.cid, self.n, self.k, self.s, self.last = cid, 0, at, None, b""
            self.run_id = tw.secrets.token_hex(3)
            self.ids, self.gone, self.up = {}, set(), b""
            self.start()

        def next(self, sure=False):
            """what comes next, as an air says it (HERESY 3590): from the song after this one on"""
            rows, k = [], self.k
            while len(rows) < 5:
                title, style, mood = SONGS[k % len(SONGS)]
                if title and k not in self.gone:
                    rows.append({"id": self.ids.setdefault(k, tw.secrets.token_hex(6)), "title": title, "style": style, "mood": mood, "cover": "", "sure": sure and not rows})
                k += 1
            self.up = tw.pack_json(b"U", rows)
            self.give(self.up)
            return [r["title"] for r in rows]

        def give(self, m):
            try:
                if self.s is None:
                    self.s = socket.create_connection(("127.0.0.1", intake[0]), timeout=5)
                    self.s.sendall((json.dumps({"token": "t" * 32, "c": self.cid}) + "\n").encode() + tw.pack_json(b"H", {"run": self.run_id, "name": self.cid.title(), "line": "songs of the test", "colour": "teal" if self.cid == "hall" else "gold"})
                                   + tw.pack_json(b"P", page[0]) + self.last + self.up)
                self.s.sendall(m)
            except OSError:
                self.s = None

        def piece(self, n, frames, t0):
            self.last = tw.pack_json(b"N", dict({"id": tw.secrets.token_hex(6)}, **n, frame=self.n))
            self.give(self.last)
            self.next()
            late = max(0, len(frames) // 3072 * 3072 - 3072 * 26)              # five seconds before its end the next one is mixed
            for a in range(0, len(frames), 384 * 8):
                if a == late:
                    self.next(True)
                b = frames[a:a + 384 * 8]
                self.give(tw.pack_sound(128, self.n, b))
                self.n += len(b) // 384
                time.sleep(max(0, t0 + self.n * 0.024 - 1.0 - time.monotonic()))

        def run(self):
            t0 = time.monotonic()
            while True:
                while self.k in self.gone:
                    self.k += 1
                title, style, mood = SONGS[self.k % len(SONGS)]
                aid = self.ids.setdefault(self.k, tw.secrets.token_hex(6))
                self.k += 1
                while said[self.cid]:
                    host, sec = said[self.cid].pop(0)
                    self.piece({"kind": "voice", "host": host, "seconds": float(sec)}, songs[seconds][:int(float(sec) / 0.024) * 384], t0)
                frames = songs[seconds if title else 5]
                host = dict(over) if title and self.cid == "rock" else {}
                if host:
                    over.clear()
                self.piece({"id": aid, "kind": "song" if title else "jingle", "title": title, "style": style, "mood": mood, "model": "YuE2-RS-FTW-4.6B", "words": f"The words of {title}\nand their second line\nИз огня́ встаёт Го́лем, до́ма пою́ я, café" if title and not (self.cid == "hall" and title in BARE) else "",
                            "wave": SHAPE if title and title not in BARE else "", "style_line": ", ".join(style + ["118 bpm", "a very quiet room"]) if title else "",
                            "seconds": round(len(frames) / 384 * 0.024, 2), **host}, frames, t0)
    airs = [Channel("rock", 0), Channel("hall", 3)]
    print(json.dumps({"port": port[0], "seconds": seconds}), flush=True)
    for ln in sys.stdin:
        w = ln.split(None, 1)
        if not w or w[0] == "end":
            break
        with hold:
            rest = w[1].split() if len(w) > 1 else []
            if w[0] == "voice":
                said["rock"].append(rest[:2])
            elif w[0] == "over":
                over.update(host=rest[0], host_s=float(rest[1]))
            elif w[0] == "page":
                page[0].update(json.loads(w[1]))
                airs[0].give(tw.pack_json(b"P", page[0]))
            elif w[0] == "drop":
                a = airs[0]
                at = [k for k in range(a.k, a.k + 9) if SONGS[k % len(SONGS)][0] and k not in a.gone][1]
                a.gone.add(at)
                print(json.dumps({"ok": "drop", "gone": SONGS[at % len(SONGS)][0], "id": a.ids[at], "left": a.next()}), flush=True)
                continue
            elif w[0] in ("cut", "dark"):
                proc[0].kill()
                proc[0].wait()
                time.sleep(float(rest[0]) if rest else 0)
                intake[0] = begin()
        print(json.dumps({"ok": w[0], "port": port[0]}), flush=True)
    proc[0].kill()
    __import__("shutil").rmtree(work, ignore_errors=True)


if __name__ == "__main__" and sys.argv[1:]:
    stand(os.path.abspath(sys.argv[1]))
