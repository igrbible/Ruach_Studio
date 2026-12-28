"""HERESY 3519 · a channel sent to another station too (Viktor 26.12.2026: «send my stream to another station too», the owner's own choice, off as
shipped; the room is whole without it). This machine calls out to any server of the Icecast kind and gives it the sound: nobody comes in, and that
station's listeners never see this address.

The sound is the tower's own (127.0.0.1, with the token, counted nowhere), so the stand-ins and the quiet minute come with it. What may not go to another
station (a song made with an adapter, or by a merge of the IRA kind) the tower gives here as silence; while nothing but silence comes no line is held, so that
their own programme plays, not dead air. A line that breaks is called anew after 2, 5, 10, 30, 60, 120, 300 seconds; a password refused, every five
minutes. No redirect is followed. Titles go as «Artist - Title».

    radio_send.py --channel C --dir user/radio --port 8000 --token-file F --beat FILE      the address in channel.json «send», the password in send/C
Python's own library alone."""
import argparse
import asyncio
import base64
import json
import os
import re
import socket
import ssl
import sys
import time
import urllib.parse

import radio_feed as rf
import radio_tower as tw

WAITS = (2, 5, 10, 30, 60, 120, 300)
MOUNT = re.compile(r"/[A-Za-z0-9._~!$&()*+,;=:@%/-]{1,200}")
DEAD_S = 10.0                                             # nothing but silence for this long: the line is let go
OURS = "the channel is off the air"


class Said(Exception):
    """why there is no line, in words; wait: not sooner than this"""

    def __init__(self, words, wait=0):
        super().__init__(words)
        self.wait = wait


def address(url):
    """(https?, host, port) of http(s)://host[:port]; ValueError in words"""
    u = urllib.parse.urlsplit(str(url or "").strip())
    try:
        port = u.port
    except ValueError:
        port = 0
    if u.scheme not in ("http", "https") or not u.hostname or u.username or u.password or u.query or u.fragment or u.path not in ("", "/") or port == 0 or not re.fullmatch(r"[A-Za-z0-9.:\[\]-]+", u.hostname):
        raise ValueError("the other station's address is http://radio.example.org:8000, with no name or password in it")
    return u.scheme == "https", u.hostname, port or (443 if u.scheme == "https" else 8000)


def words_of(code, body=b""):
    t = tw.text(re.sub(rb"<[^>]*>", b" ", body[:400]).decode("utf-8", "replace"), 100)
    if code in (401, 407):
        return "the other station does not take this name and password"
    if code == 403:
        return "the other station refuses: the place is taken, or the password is wrong" + (f" ({t})" if t else "")
    if code == 404:
        return "the other station has no such place (mountpoint)"
    if 300 <= code < 400:
        return "the other station sends us elsewhere: write its own address"
    return f"the other station answers {code}" + (f": {t}" if t else "")


class Line:
    """a source's line to a server of the Icecast kind"""

    def __init__(self, conf, password):
        self.tls, self.host, self.port = address(conf["url"])
        self.conf, self.mount = conf, conf["mount"]
        self.auth = "Basic " + base64.b64encode(f"{conf.get('user') or 'source'}:{password}".encode()).decode()
        self.ctx = ssl.create_default_context(cafile=conf.get("ca") or None) if self.tls else None
        self.r = self.w = None

    async def dial(self):
        r, w = await asyncio.wait_for(asyncio.open_connection(self.host, self.port, ssl=self.ctx, server_hostname=self.host if self.tls else None, limit=65536), 15)
        s = w.get_extra_info("socket")
        if s is not None:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
        return r, w

    def head(self, method, target, proto, more=()):
        h = f"{self.host}:{self.port}" if self.port != (443 if self.tls else 80) else self.host
        return ("\r\n".join([f"{method} {target} {proto}", f"Host: {h}", f"Authorization: {self.auth}", "User-Agent: ruach-radio", *more]) + "\r\n\r\n").encode("utf-8")

    @staticmethod
    async def answer(r, wait):
        """(code, a word of the body), or None when nothing was said in that time"""
        try:
            first = await asyncio.wait_for(r.readline(), wait)
        except asyncio.TimeoutError:
            return None
        m = re.match(rb"(?:HTTP/1\.[01]|ICY|OK2?)\s*(\d{3})?", first)
        if not m:
            raise Said("the other station closed the line" if not first else "what answers there is no server for a radio's sound")
        code, body = int(m.group(1) or 200), b""
        try:
            for _ in range(100):                                     # a head without an end would hold us, and the room's own test of the line, for ever
                if await asyncio.wait_for(r.readline(), 3) in (b"\r\n", b"\n", b""):
                    break
            else:
                raise Said("what answers there is no server for a radio's sound")
            if code >= 300:
                body = await asyncio.wait_for(r.read(400), 2)
        except asyncio.TimeoutError:
            pass
        return code, body

    async def open(self, about):
        ice = [f"Content-Type: audio/mpeg", f"Ice-Name: {about['name']}", f"Ice-Description: {about['line']}", f"Ice-Genre: {about['genre']}", "Ice-Public: 0", f"Ice-Bitrate: {about['kbps']}",
               f"Ice-Audio-Info: samplerate=48000;channels=2;bitrate={about['kbps']}"]
        got = None
        for method, proto, more, wait in (("PUT", "HTTP/1.1", ["Expect: 100-continue"], 4), ("SOURCE", "HTTP/1.0", [], 10)):      # Icecast 2.4 and on; older ones and most of the rest
            self.r, self.w = await self.dial()
            self.w.write(self.head(method, self.mount, proto, ice + more))
            await self.w.drain()
            try:
                got = await self.answer(self.r, wait)
            except (Said, ConnectionError):
                if method == "SOURCE":
                    raise
                got = (400, b"")
            if got is None and method == "PUT" or got is not None and got[0] in (100, 200):
                return
            self.shut()
            if got is not None and got[0] not in (400, 405, 417, 501):
                break
        if got is None:
            raise Said("the other station does not answer")
        raise Said(words_of(*got), 300 if got[0] in (401, 403, 404, 407) or 300 <= got[0] < 400 else 0)

    async def title(self, words):
        r, w = await self.dial()
        try:
            q = urllib.parse.urlencode({"mount": self.mount, "mode": "updinfo", "charset": "UTF-8", "song": words}, quote_via=urllib.parse.quote)
            w.write(self.head("GET", "/admin/metadata?" + q, "HTTP/1.0"))
            await w.drain()
            return await self.answer(r, 10)
        finally:
            w.close()

    def shut(self):
        if self.w is not None:
            self.w.close()
            self.w = None


class Send:
    def __init__(self, a, token):
        self.a, self.token, self.beat, self.fd = a, token, 0, None
        self.state = {"up": False, "say": "", "since": time.time(), "tries": 0, "title": "", "bytes": 0}
        with open(os.path.join(a.dir, "channels", a.channel, "channel.json"), encoding="utf-8") as f:
            self.ch = json.load(f)
        with open(os.path.join(a.dir, "station.json"), encoding="utf-8") as f:
            self.st = json.load(f)
        with open(os.path.join(a.dir, "send", a.channel), encoding="utf-8") as f:
            self.password = f.read().strip()
        self.conf = self.ch["send"]
        self.kbps = 128 if self.conf.get("kbps") == 128 else 192
        name = tw.text(self.ch.get("name"), 80)
        self.artist = tw.text(self.conf.get("artist") or self.st.get("name") or name, 80)
        ai = (self.st.get("page") or {}).get("ai_line") is not False
        self.about = {"name": name, "line": " · ".join(x for x in (tw.text(self.ch.get("line"), 160), "AI music" if ai else "") if x),
                      "genre": ",".join(x for x in (tw.text(self.ch.get("genre"), 100), "ai-generated" if ai else "") if x), "kbps": self.kbps}
        self.name = name

    def say(self, up, words):
        if up != self.state["up"]:
            self.state["since"] = time.time()
        if (up, words) != (self.state["up"], self.state["say"]):
            tw.log_line(f"[send {self.a.channel}] " + ("up" if up else f"down: {words}"))
        self.state.update(up=up, say=tw.text(words, 200))

    async def sound(self):
        """(piece of sound, the title it is said by) from the tower of this machine, for as long as the channel is on the air"""
        r, w = await asyncio.wait_for(asyncio.open_connection("127.0.0.1", self.a.port, limit=1 << 20), 5)
        try:
            w.write((f"GET /{self.a.channel}/live{'-192' if self.kbps == 192 else ''}.mp3 HTTP/1.1\r\nHost: 127.0.0.1\r\nIcy-MetaData: 1\r\nX-Radio-Send: ").encode() + self.token + b"\r\n\r\n")
            head = await asyncio.wait_for(r.readuntil(b"\r\n\r\n"), 12)
            if b" 200 " not in head.split(b"\r\n")[0]:
                raise Said(OURS)
            every, title = int(re.search(rb"(?i)icy-metaint:\s*(\d+)", head).group(1)), self.name
            while True:
                left = every
                while left:
                    b = await asyncio.wait_for(r.read(min(left, 16384)), 20)
                    if not b:
                        raise Said(OURS)
                    left -= len(b)
                    yield b, title
                n = (await asyncio.wait_for(r.readexactly(1), 20))[0] * 16
                if n:
                    m = re.match(r"StreamTitle='(.*?)';", (await asyncio.wait_for(r.readexactly(n), 20)).rstrip(b"\0").decode("utf-8", "replace"))
                    title = m.group(1) if m else title
        finally:
            w.close()

    def alive(self, b):
        """whether something sounds in this piece: the tower's own silence is frames of nothing but noughts"""
        return len(b.replace(b"\0", b"")) > len(b) // 8

    async def hold(self):
        tries, line, told, titles, up_at, heard = 0, None, None, None, 0.0, -1e9
        rest = 0.0                                               # no new line before this moment
        while True:
            try:
                gen = self.sound()
                async for b, title in gen:
                    t = time.monotonic()
                    if self.alive(b):
                        heard = t
                    if line is None:
                        if t < rest or t - heard > 1:
                            if t >= rest:
                                self.say(False, "waits for a song that may go to another station")
                            continue
                        line = Line(self.conf, self.password)
                        try:
                            await line.open(self.about)
                        except (Said, OSError, asyncio.TimeoutError, asyncio.IncompleteReadError, ValueError) as e:
                            line.shut()
                            line, wait = None, max(getattr(e, "wait", 0), WAITS[min(tries, len(WAITS) - 1)])
                            tries, rest = tries + 1, time.monotonic() + wait
                            self.state["tries"] = tries
                            self.say(False, (str(e) if isinstance(e, Said) else rf.said(e).replace("the server", "the other station")))
                            break                                         # the sound went on while we asked: from its present place again
                        told, up_at = None, time.monotonic()
                        self.say(True, "")
                    elif t - heard > DEAD_S:
                        line.shut()
                        line = None
                        self.say(False, "waits for a song that may go to another station")
                        continue
                    try:
                        line.w.write(b)
                        await asyncio.wait_for(line.w.drain(), 20)
                        if line.r.at_eof():
                            raise ConnectionError
                    except (OSError, asyncio.TimeoutError) as e:
                        line.shut()
                        line = None
                        tries = 0 if t - up_at > 60 else tries
                        rest = time.monotonic() + WAITS[min(tries, len(WAITS) - 1)]
                        tries += 1
                        self.state["tries"] = tries
                        self.say(False, "the line is slower than the sound" if isinstance(e, asyncio.TimeoutError) else "the other station closed the line")
                        continue
                    self.state["bytes"] += len(b)
                    if t - up_at > 60:
                        tries = self.state["tries"] = 0
                    if title != told and (titles is None or titles.done()):
                        told = title
                        self.state["title"] = title
                        titles = asyncio.ensure_future(self.tell(line, title))
                await gen.aclose()
            except (Said, OSError, asyncio.TimeoutError, asyncio.IncompleteReadError, ValueError, AttributeError) as e:
                if line is not None:
                    line.shut()
                    line = None
                self.say(False, str(e) if isinstance(e, Said) else OURS)
            await asyncio.sleep(1)

    async def tell(self, line, title):
        words = self.name if title == self.name else f"{self.artist} - {title}"
        try:
            await line.title(words)
        except (Said, OSError, asyncio.TimeoutError, asyncio.IncompleteReadError):
            pass                                                   # a title that was not taken breaks no sound

    async def run(self):
        if self.a.beat:
            self.fd = os.open(self.a.beat, os.O_WRONLY | os.O_CREAT | getattr(os, "O_BINARY", 0), 0o600)
        task = asyncio.ensure_future(self.hold())
        while not task.done():
            self.beat += 1
            b = json.dumps(dict(self.state, kind="send", pid=os.getpid(), parent=os.getppid(), beat=self.beat, channel=self.a.channel, to=urllib.parse.urlsplit(self.conf["url"]).hostname)).encode()
            if self.fd is not None:
                try:
                    os.lseek(self.fd, 0, 0)
                    os.write(self.fd, b.ljust(2048))
                except OSError:
                    pass
            await asyncio.sleep(1)
        task.result()


async def test(conf, password, about):
    """whether the other station takes us: the line is opened and shut at once. → (yes?, words)"""
    line = Line(conf, password)
    try:
        await line.open(about)
        return True, "the other station takes this name and password"
    except Said as e:
        return False, str(e)
    except (OSError, asyncio.TimeoutError, asyncio.IncompleteReadError, ValueError) as e:
        return False, rf.said(e).replace("the server", "the other station")
    finally:
        line.shut()


def main(argv):
    p = argparse.ArgumentParser(description="A channel of the Radio sent to another station's server")
    p.add_argument("--channel", required=True)
    p.add_argument("--dir", required=True)
    p.add_argument("--port", type=int, required=True)
    p.add_argument("--token-file", required=True)
    p.add_argument("--beat", default="")
    a = p.parse_args(argv)
    if not tw.CHANNEL_ID.fullmatch(a.channel):
        p.error("this is no channel's id")
    with open(a.token_file, "rb") as f:
        token = f.read().strip()
    try:
        asyncio.run(Send(a, token).run())
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
