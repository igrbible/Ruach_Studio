"""HERESY 3193 (Viktor 02.12.2026, on his mobile line: «по клику на другой трек не запускает его и приходится перегружать страницу»): the https door
keeps at most tls_door.NOTSENT_LOWAT bytes not yet sent in the kernel for a visitor (TCP_NOTSENT_LOWAT), the rest waiting in the door, so a stream
the page lets go stops at once and a small answer is not queued behind megabytes (on his connection over the VPN the kernel had grown the door's
send buffer to 9.5 MB). Against a stand-in engine (a 48 MB answer) and a visitor reading 32 KB every 10 ms over plain TCP (the door's HTTP/1.1
path; HTTP/2's streams go down the same socket): the option is set on the visitor's socket, and the door's socket to the visitor, sampled through
SIOCOUTQNSD, never holds more than the mark and one write past it (without it: megabytes). Linux only (elsewhere the door sets nothing).
   .venv/bin/python lab/test_tls_door_queue_3193.py"""
import asyncio
import fcntl
import http.server
import socket
import struct
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tls_door  # noqa: E402

bad = []
SIOCOUTQNSD = 0x894B                            # linux/sockios.h: the bytes of a TCP socket's queue not yet sent
BIG = 48 << 20
CHUNK = b"\0" * (1 << 20)


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:600] + ")"))
    if not ok:
        bad.append(what)


class Engine(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "application/octet-stream")
        self.send_header("Content-Length", str(BIG))
        self.end_headers()
        try:
            for _ in range(BIG // len(CHUNK)):
                self.wfile.write(CHUNK)
        except OSError:
            pass                                 # the visitor went: the door closed its side


def notsent(sock):
    return struct.unpack("i", fcntl.ioctl(sock.fileno(), SIOCOUTQNSD, struct.pack("i", 0)))[0]


async def main():
    engine = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Engine)
    engine.daemon_threads = True
    threading.Thread(target=engine.serve_forever, daemon=True).start()
    tls_door.TO_HOST, tls_door.TO_PORT = "127.0.0.1", engine.server_address[1]
    socks, opts = [], []
    real = getattr(tls_door, "short_queue", None)

    def spy(w):                                  # the visitor's socket as the door has it, and the option on it
        ok = real(w) if real else False
        s = w.get_extra_info("socket")
        socks.append(s)
        opts.append((ok, s.getsockopt(socket.IPPROTO_TCP, getattr(socket, "TCP_NOTSENT_LOWAT", 25))))
        return ok
    tls_door.short_queue = spy
    if real is None:                             # a door before 3193: the socket caught at the visit
        visit0 = tls_door.visit

        async def visit_spy(r, w):
            spy(w)
            return await visit0(r, w)
        handler = visit_spy
    else:
        handler = tls_door.visit
    server = await asyncio.start_server(handler, "127.0.0.1", 0)
    port = server.sockets[0].getsockname()[1]
    got, done = [0], threading.Event()

    def visitor():                               # a slow line: 32 KB every 10 ms (3.2 MB/s), for 3 s
        c = socket.create_connection(("127.0.0.1", port))
        c.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 256 * 1024)
        c.sendall(b"GET /big HTTP/1.1\r\nHost: 127.0.0.1\r\n\r\n")
        t_end = time.time() + 3
        while time.time() < t_end:
            b = c.recv(32 * 1024)
            if not b:
                break
            got[0] += len(b)
            time.sleep(0.01)
        c.close()
        done.set()
    threading.Thread(target=visitor, daemon=True).start()
    most, samples = 0, 0
    while not done.is_set():
        await asyncio.sleep(0.02)
        if socks:
            try:
                most = max(most, notsent(socks[0])); samples += 1
            except (OSError, ValueError):            # the door closed its side as the visitor went
                break
    server.close()
    engine.shutdown()
    lowat = getattr(tls_door, "NOTSENT_LOWAT", 0)
    check("the visitor's socket keeps at most NOTSENT_LOWAT (128 KiB) not yet sent: the option set at the visit",
          bool(opts) and opts[0] == (True, 128 * 1024) and lowat == 128 * 1024, (opts, lowat))
    check("a slow visitor's queue in the kernel stays within the mark and one write past it (%d KiB at most, %d samples, %.1f MB read)"
          % (most // 1024, samples, got[0] / 1e6), samples > 50 and got[0] > 2e6 and most <= 128 * 1024 + 256 * 1024, most)


if __name__ == "__main__":
    if not sys.platform.startswith("linux"):
        print("  skip  Linux only (SIOCOUTQNSD)")
        sys.exit(0)
    asyncio.run(main())
    print("FAILED: " + "; ".join(bad) if bad else "all passed")
    sys.exit(1 if bad else 0)
