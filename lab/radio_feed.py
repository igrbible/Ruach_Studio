"""HERESY 3519 · the Radio's feed (heresy: radio/DESIGN.md §9.2): the home machine calls out to the owner's server, and nobody from outside comes in.

The airs bring their sound here on the loopback as they bring it to the tower; each channel goes on to the edge (radio_tower.py --edge) as one PUT that
never ends, in the same small messages, and the edge's sums come back by a question every ten seconds, read as bounded numbers and nothing else. The
stand-ins an edge does not hold yet go up slowly beside the sound. A line that breaks is called anew after 1, 2, 5, 10, 30, 60 seconds; the last seconds
of sound go first, so a short break is not heard at all. The server's own words are said in the state.

    radio_feed.py --url https://radio.example.org --edge-token-file F --token-file F --beat FILE
Python's own library alone."""
import argparse
import asyncio
import collections
import ipaddress
import json
import os
import re
import socket
import ssl
import sys
import tempfile
import time
import urllib.parse

import radio_tower as tw

WAITS = (1, 2, 5, 10, 30, 60)
BACK_S = 8.0                                             # so much of the last sound goes first when a line comes back
SUMS_S = 10.0
UP_BYTES = 32 * 1024                                      # a piece of a stand-in, four a second at most: a megabit beside the sound


class Channel:
    def __init__(self, cid):
        self.id = cid
        self.last = {}                                    # H, P, N, L, U as they came last
        self.covers = collections.OrderedDict()
        self.sound = collections.deque()                  # (when, payload)
        self.files, self.sizes = {}, {}
        self.edge_have, self.edge = set(), {}
        self.line = None                                  # the queue of the line that is up
        self.air = None
        self.heard, self.seq = collections.deque(maxlen=200), 0
        self.state = {"up": False, "say": "", "since": time.time(), "tries": 0}

    def have(self):
        return [i for i, f in self.files.items() if f[1] >= self.sizes.get(i, 1 << 60)]

    def take(self, kind, payload):
        if kind == b"S":
            t = time.monotonic()
            self.sound.append((t, payload))
            while self.sound and t - self.sound[0][0] > BACK_S:
                self.sound.popleft()
        elif kind == b"C":
            self.covers[payload[:16]] = payload
            while len(self.covers) > 4 + tw.NEXT_MAX + len(self.sizes):
                self.covers.popitem(last=False)
        elif kind == b"R":
            sid, at = payload[:16].decode("ascii", "replace"), int.from_bytes(payload[16:24], "big")
            if sid in self.sizes:
                f = self.files.setdefault(sid, [tempfile.TemporaryFile(), 0])
                if at == f[1] and at + len(payload) - 24 <= self.sizes[sid]:
                    f[0].seek(at)
                    f[0].write(payload[24:])
                    f[1] += len(payload) - 24
            return
        elif kind == b"L":
            rows = json.loads(payload.decode("utf-8"))
            self.sizes = {r["id"]: int(r["size"]) for r in rows if isinstance(r, dict) and re.fullmatch(r"[0-9a-f]{16}", str(r.get("id")))}
            for sid in [s for s in self.files if s not in self.sizes]:
                self.files.pop(sid)[0].close()
        elif kind == b"B":
            return
        elif kind == b"X":                                  # off the air: said to the edge, and nothing is called again until it comes back
            self.sound.clear()
            self.last.clear()
        if kind in (b"H", b"P", b"N", b"L", b"U"):
            self.last[kind] = payload
        if self.line is not None:
            try:
                self.line.put_nowait((kind, payload))
            except asyncio.QueueFull:
                self.line = None                          # the line does not take it: called anew


class Feed:
    def __init__(self, a, token, edge_token):
        self.a, self.token, self.edge_token = a, token, edge_token
        u = urllib.parse.urlsplit(a.url)
        self.tls, self.host = u.scheme == "https", u.hostname
        self.port, self.base = u.port or (443 if self.tls else 80), u.path.rstrip("/")
        self.ctx = ssl.create_default_context(cafile=a.ca or None) if self.tls else None
        self.channels, self.tasks, self.beat, self.fd = {}, {}, 0, None
        self.lifting = asyncio.Lock()
        self.sums_say = ""

    # -- the airs, on this machine
    async def intake(self, reader, writer):
        task = None
        try:
            hello = json.loads((await asyncio.wait_for(reader.readline(), 10)).decode("utf-8"))
            if not tw.hmac.compare_digest(str(hello.get("token")).encode(), self.token) or not tw.CHANNEL_ID.fullmatch(str(hello.get("c"))):
                return
            ch = self.channels.setdefault(hello["c"], Channel(hello["c"]))
            me = ch.air = object()
            if ch.id not in self.tasks:
                self.tasks[ch.id] = asyncio.ensure_future(self.hold(ch))

            async def back():
                after = 0
                while True:
                    rows = [h for h in ch.heard if h["n"] > after]
                    after = ch.seq
                    writer.write((json.dumps({"listeners": ch.edge.get("listeners", 0), "standing": False, "have": ch.have(), "heard": rows}) + "\n").encode())
                    await writer.drain()
                    await asyncio.sleep(2)
            task = asyncio.ensure_future(back())
            while ch.air is me:
                head = await asyncio.wait_for(reader.readexactly(5), 60)
                kind, n = head[:1], int.from_bytes(head[1:], "big")
                if n > tw.CAPS.get(kind, 65536):
                    raise ValueError("a message over its size")
                payload = await asyncio.wait_for(reader.readexactly(n), 60) if n else b""
                if kind in tw.CAPS:
                    ch.take(kind, payload)
        except (asyncio.IncompleteReadError, asyncio.TimeoutError, ConnectionError, ValueError, OSError):
            pass
        finally:
            if task:
                task.cancel()
            writer.close()

    # -- the server
    async def open(self, method, path, extra=()):
        r, w = await asyncio.wait_for(asyncio.open_connection(self.host, self.port, ssl=self.ctx, server_hostname=self.host if self.tls else None, limit=65536), 20)
        s = w.get_extra_info("socket")
        if s is not None:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
            s.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 98304)          # a slow line holds seconds of sound back, not minutes of stand-ins before it
        host = self.host if self.port == (443 if self.tls else 80) else f"{self.host}:{self.port}"
        head = [f"{method} {self.base}{path} HTTP/1.1", f"Host: {host}", b"Authorization: Bearer ".decode() + self.edge_token.decode("ascii"),
                "User-Agent: ruach-radio-feed", "Accept: application/json"] + list(extra)
        w.write(("\r\n".join(head) + "\r\n\r\n").encode("latin-1"))
        return r, w

    @staticmethod
    async def answer(r, most=1 << 20, wait=30):
        head = (await asyncio.wait_for(r.readuntil(b"\r\n\r\n"), wait)).decode("latin-1")
        code = int(head.split(" ", 2)[1])
        m = re.search(r"(?im)^content-length:\s*(\d+)", head)
        body = b""
        if m:
            body = await asyncio.wait_for(r.readexactly(min(int(m.group(1)), most)), 30)
        elif re.search(r"(?im)^transfer-encoding:\s*chunked", head):
            c = tw.Chunked(r)
            try:
                while len(body) < most:
                    body += await asyncio.wait_for(c.readexactly(1), 30)
            except asyncio.IncompleteReadError:
                pass
        return code, body

    def say(self, ch, up, words, tries):
        if up != ch.state["up"]:
            ch.state["since"] = time.time()
            tw.log_line(f"[feed] {ch.id}: " + ("up" if up else f"down: {words}"))
        ch.state.update(up=up, say=tw.text(words, 200), tries=tries)

    async def hold(self, ch):
        """the channel's line, called again for as long as the feed runs"""
        tries = 0
        while True:
            t = time.monotonic()
            try:
                why = await self.up(ch)
            except (OSError, asyncio.TimeoutError, asyncio.IncompleteReadError, ValueError, ssl.SSLError) as e:
                why = said(e)
            ch.line = None
            tries = 0 if time.monotonic() - t > 60 else tries + 1
            self.say(ch, False, why, tries)
            await asyncio.sleep(WAITS[min(tries, len(WAITS) - 1)] if tries else 1)

    async def up(self, ch):
        while b"H" not in ch.last or not ch.sound:
            await asyncio.sleep(0.3)
        r, w = await self.open("PUT", "/feed/" + ch.id, ("Content-Type: application/octet-stream", "Transfer-Encoding: chunked"))

        def put(*msgs):
            b = b"".join(tw.pack(k, p) for k, p in msgs)
            w.write(b"%x\r\n" % len(b) + b + b"\r\n")
        said_ = asyncio.ensure_future(self.answer(r, wait=None))      # an endless PUT is answered only when something is wrong
        up_task = None
        try:
            ch.line = asyncio.Queue(maxsize=600)
            put(*[(k, ch.last[k]) for k in (b"H", b"P", b"L") if k in ch.last], *[(b"C", c) for c in ch.covers.values()])
            put(*[(b"s", p) for _, p in ch.sound], *[(k, ch.last[k]) for k in (b"N", b"U") if k in ch.last])
            await asyncio.wait_for(w.drain(), 30)
            await asyncio.sleep(0.5)
            if said_.done():
                code, body = said_.result()
                return words_of(code, body)
            self.say(ch, True, "", 0)
            up_task = asyncio.ensure_future(self.lift(ch, w, put))
            while ch.line is not None:
                try:
                    k, p = await asyncio.wait_for(ch.line.get(), 10)
                    put((k, p))
                except asyncio.TimeoutError:
                    put((b"B", b""))                      # no air now: the line stays up, the edge plays its stand-ins
                await asyncio.wait_for(w.drain(), 20)
                if said_.done():
                    code, body = said_.result()
                    return words_of(code, body)
            return "the line is slower than the sound"
        except (OSError, asyncio.TimeoutError):
            try:                                           # it was shut in our face: what the server said first says more
                return words_of(*await asyncio.wait_for(asyncio.shield(said_), 1.5))
            except (OSError, asyncio.TimeoutError, asyncio.IncompleteReadError, ValueError, IndexError):
                pass
            raise
        finally:
            for t in (said_, up_task):
                if t:
                    t.cancel()
            w.close()

    async def lift(self, ch, w, put):
        """the stand-ins the edge does not hold, a piece at a time"""
        done = set()
        while True:
            await asyncio.sleep(0.25)
            need = [s for s in ch.have() if s not in ch.edge_have and s not in done]
            if not need or not ch.edge.get("asked"):
                continue
            sid = need[0]
            f, size = ch.files[sid]
            at = 0
            while at < size and sid in ch.files:
                async with self.lifting:                       # one piece at a time for all channels, and only into a line the sound has left empty
                    while w.transport.get_write_buffer_size():
                        await asyncio.sleep(0.1)
                    f.seek(at)
                    b = f.read(UP_BYTES)
                    put((b"R", sid.encode() + at.to_bytes(8, "big") + b))
                    at += len(b)
                    await asyncio.sleep(0.25 * len(b) / UP_BYTES)
            done.add(sid)

    async def sums(self):
        while True:
            await asyncio.sleep(SUMS_S if any(c.edge.get("asked") for c in self.channels.values()) else 1.5)
            if not any(c.state["up"] for c in self.channels.values()):
                continue
            w = None
            try:
                after = ",".join(f"{c.id}:{c.edge.get('seq', 0)}" for c in self.channels.values())
                r, w = await self.open("GET", "/feed/sums?after=" + after, ("Connection: close",))
                code, body = await self.answer(r)
                if code != 200:
                    self.sums_say = words_of(code, body)
                    continue
                self.sums_say = ""
                self.read_sums(json.loads(body.decode("utf-8")))
            except (OSError, asyncio.TimeoutError, asyncio.IncompleteReadError, asyncio.LimitOverrunError, ValueError, AttributeError, TypeError) as e:
                self.sums_say = said(e)
            finally:
                if w is not None:
                    w.close()

    def read_sums(self, j):
        """what a rented server says is numbers, bounded, and nothing else"""
        num = lambda v, hi=1_000_000: int(tw.number(v, 0, hi))       # noqa: E731
        for ch in self.channels.values():
            s = (j.get("channels") or {}).get(ch.id)
            if not isinstance(s, dict):
                ch.edge = {"asked": True, "listeners": 0, "seq": ch.edge.get("seq", 0)}
                ch.edge_have = set()
                continue
            ch.edge_have = {x for x in s.get("have") or [] if isinstance(x, str) and re.fullmatch(r"[0-9a-f]{16}", x)}
            seq = ch.edge.get("seq", 0)
            rows = [h for h in (s.get("heard") or [])[:60] if isinstance(h, dict)]
            known = {h["id"]: {k: v for k, v in h.items() if k != "n"} for h in ch.heard}
            for h in rows:
                seq = max(seq, num(h.get("seq"), 1 << 50))
                if not re.fullmatch(r"[0-9a-f]{8,64}", str(h.get("id"))):
                    continue
                row = dict({k: num(h.get(k)) for k in ("start", "end", "of", "kept", "nets", "hearts", "love_nets")}, id=h["id"])
                if known.get(h["id"]) == row:                      # a server whose count began anew tells all it holds: once is enough. What changed since (a late heart, a song that went on) is told anew (HERESY 3565)
                    continue
                ch.seq += 1
                ch.heard.append(dict(row, n=ch.seq))
            if "seq" in s:                                 # the server's own count, also when it is behind what was known
                seq = num(s["seq"], 1 << 50)
            ch.edge = {"asked": True, "listeners": num(s.get("listeners")), "seq": seq, "standing": s.get("standing") is True}

    async def run(self):
        srv = await asyncio.start_server(self.intake, "127.0.0.1", self.a.intake, limit=65536)
        self.port_in = srv.sockets[0].getsockname()[1]
        if self.a.beat:
            self.fd = os.open(self.a.beat, os.O_WRONLY | os.O_CREAT | getattr(os, "O_BINARY", 0), 0o600)
        asyncio.ensure_future(self.sums())
        tw.log_line(f"[feed] to {self.host} · the airs come in on 127.0.0.1:{self.port_in}")
        while True:
            self.beat += 1
            b = json.dumps({"kind": "feed", "pid": os.getpid(), "parent": os.getppid(), "beat": self.beat, "intake": self.port_in, "to": self.host, "sums": self.sums_say,
                            "channels": {c.id: dict(c.state, listeners=c.edge.get("listeners", 0), have=len(c.edge_have), standins=len(c.sizes))
                                         for c in self.channels.values()}}, ensure_ascii=True).encode()
            if self.fd is not None:
                try:
                    os.lseek(self.fd, 0, 0)
                    os.write(self.fd, b.ljust(4096))
                except OSError:
                    pass
            await asyncio.sleep(1)


def said(e):
    if isinstance(e, ssl.SSLCertVerificationError):
        return "the server's certificate does not hold: " + str(e.verify_message)
    if isinstance(e, asyncio.TimeoutError):
        return "the server does not answer"
    if isinstance(e, asyncio.IncompleteReadError):
        return "the server closed the line"
    if isinstance(e, socket.gaierror):
        return "the server's name is not found"
    if isinstance(e, ConnectionRefusedError) or isinstance(e, OSError) and "Connect call failed" in str(e):      # nobody at that door, by one address of its name or by all
        return "the server does not answer"
    if isinstance(e, ConnectionError):
        return "the server closed the line"
    return (getattr(e, "strerror", "") or str(e) or type(e).__name__)[:200]


def words_of(code, body):
    words = tw.text(body.decode("utf-8", "replace"), 160) if body and not body.lstrip().startswith(b"<") else ""
    if code == 404:
        return "404: the token is not the edge's own, or no edge answers at this address"
    return f"{code}" + (f": {words}" if words else "")


def url_ok(url, plain=False):
    """an https address; a plain http one only inside this machine or a home network, or when the owner said so"""
    u = urllib.parse.urlsplit(str(url or ""))
    if u.username or u.password or u.query or u.fragment or not u.hostname or not re.fullmatch(r"[A-Za-z0-9.:\[\]-]+", u.hostname):
        return False
    if u.scheme == "https":
        return True
    if u.scheme != "http":
        return False
    try:
        a = ipaddress.ip_address(u.hostname)
        return a.is_loopback or a.is_private or plain
    except ValueError:
        return u.hostname == "localhost" or plain


def main(argv):
    p = argparse.ArgumentParser(description="The Radio's feed: the home machine calls out to the owner's server")
    p.add_argument("--url", required=True)
    p.add_argument("--edge-token-file", required=True)
    p.add_argument("--token-file", required=True)
    p.add_argument("--beat", default="")
    p.add_argument("--intake", type=int, default=0)
    p.add_argument("--ca", default="", help="a certificate authority of one's own")
    p.add_argument("--plain", action="store_true", help="plain http to a public address, the owner having said so: the token goes in the clear")
    a = p.parse_args(argv)
    if not url_ok(a.url, a.plain):
        p.error("https:// is wanted (plain http only inside this machine or the home network)")
    tokens = []
    for f in (a.token_file, a.edge_token_file):
        with open(f, "rb") as h:
            t = h.read().strip()
        if not re.fullmatch(rb"[A-Za-z0-9_-]{24,200}", t):
            p.error("a token is 24 letters, digits, - and _ at least")
        tokens.append(t)
    try:
        asyncio.run(Feed(a, *tokens).run())
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
