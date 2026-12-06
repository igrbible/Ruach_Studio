"""HERESY 3256 (the evening agents' report of 3219: «bytes in flight» on a slow line): what waits ahead of a take asked when the one before is let go.
The verifier's follow-up (04.12.2026): asyncio's TLS transport kept up to 512 KiB of the door's writes above the kernel's queue, so a stream the
visitor reset over HTTP/2 went on for that long; the door bounds it at WRITE_AHEAD (short_buffer). Here, over TLS and HTTP/2 as the browser comes
in, against a stand-in engine: a visitor reading slowly lets its first take go and asks the next at once; what of the first still comes before
the next one's answer is counted, with the bound and without it (the door as it was). Then each visitor's socket asks for BBR where the kernel has
it and lets this user choose it, else (when asked: RUACH_TLS_SNDBUF) its send buffer is capped: with this machine's congestion controls as they
are, the one it lets be chosen (reno is always allowed) is set on the visitor's socket and read back from it; bbr when it is allowed here, else the
capped buffer read back (the kernel doubles it); neither asked, the kernel's own; a capped visitor still reads at loopback speed. The door's start
says the lines that would give it bbr for good: the module loaded at every boot AND added to net.ipv4.tcp_allowed_congestion_control (an
unprivileged door may choose only what that list holds), and it reads the kernel through winx (no /proc in a module that runs on Windows).
Linux only (elsewhere the door sets nothing of the socket, as before; the transport's bound is asyncio's own, the same everywhere).
   .venv/bin/python lab/test_tls_door_slow_line_3256.py"""
import asyncio
import http.server
import select
import socket
import ssl
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tls_door  # noqa: E402

bad = []
BIG = 24 << 20
CHUNK = b"\0" * (1 << 20)


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:600] + ")"))
    if not ok:
        bad.append(what)


def proc(name):
    try:
        return Path("/proc/sys/net/ipv4/" + name).read_text(encoding="ascii").split()
    except OSError:
        return []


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
            pass


async def visit_once(cc, cap):
    """one visitor through the door with CONGESTION cc and SNDBUF_CAP cap: (what slow_line said, the visitor socket's congestion control and send
    buffer as the door left them, bytes read, seconds)"""
    tls_door.CONGESTION, tls_door.SNDBUF_CAP = cc, cap
    seen = []
    real = getattr(tls_door, "slow_line", None)

    def spy(w):
        said = real(w) if real else None
        s = w.get_extra_info("socket")
        seen.append((said, s.getsockopt(socket.IPPROTO_TCP, socket.TCP_CONGESTION, 16).rstrip(b"\0").decode(),
                     s.getsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF)))
        return said
    tls_door.slow_line = spy
    visit0 = tls_door.visit

    async def handler(r, w):
        if real is None:                             # a door before 3256: the socket caught at the visit
            spy(w)
        return await visit0(r, w)
    server = await asyncio.start_server(handler, "127.0.0.1", 0)
    port = server.sockets[0].getsockname()[1]
    got, done = [0, 0.0], threading.Event()

    def visitor():
        t0 = time.time()
        c = socket.create_connection(("127.0.0.1", port))
        c.sendall(b"GET /big HTTP/1.1\r\nHost: 127.0.0.1\r\n\r\n")
        while got[0] < BIG + 100 and time.time() - t0 < 20:
            b = c.recv(1 << 20)
            if not b:
                break
            got[0] += len(b)
        got[1] = time.time() - t0
        c.close()
        done.set()
    threading.Thread(target=visitor, daemon=True).start()
    while not done.is_set():
        await asyncio.sleep(0.05)
    server.close()
    tls_door.slow_line = real
    return (seen[0] if seen else (None, "", 0)), got[0], got[1]


def letgo_h2(port):
    """a visitor over TLS and HTTP/2 with Chrome's windows (6 MB a stream, 15 MB the connection) and a small receive buffer, reading 16 KB every
    10 ms: its first take let go after 1 s (RST_STREAM), the next asked at once; the bytes that still came before the next take's answer"""
    import h2.config
    import h2.connection
    import h2.errors
    import h2.events
    import h2.settings
    c = ssl.create_default_context()
    c.check_hostname, c.verify_mode = False, ssl.CERT_NONE
    c.set_alpn_protocols(["h2"])
    raw = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    raw.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 64 * 1024)
    raw.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    raw.connect(("127.0.0.1", port))
    s = c.wrap_socket(raw, server_hostname="studio.test")
    conn = h2.connection.H2Connection(h2.config.H2Configuration(client_side=True))
    conn.initiate_connection()
    conn.update_settings({h2.settings.SettingCodes.INITIAL_WINDOW_SIZE: 6 << 20})
    conn.increment_flow_control_window(15 << 20)

    def ask():
        sid = conn.get_next_available_stream_id()
        conn.send_headers(sid, [(":method", "GET"), (":path", "/big"), (":scheme", "https"), (":authority", "studio.test")], end_stream=True)
        return sid
    a = ask()
    s.sendall(conn.data_to_send())
    t0, b, after, answered = time.time(), None, 0, False
    while time.time() - t0 < 20 and not answered:
        if b is None and time.time() - t0 >= 1.0:
            conn.reset_stream(a, h2.errors.ErrorCodes.CANCEL)
            b = ask()
            s.sendall(conn.data_to_send())
        if not s.pending() and not select.select([s], [], [], 0.05)[0]:
            continue
        d = s.recv(16384)
        if not d:
            break
        if b is not None:
            after += len(d)
        for ev in conn.receive_data(d):
            if isinstance(ev, h2.events.DataReceived) and ev.flow_controlled_length:
                conn.acknowledge_received_data(ev.flow_controlled_length, ev.stream_id)
            if isinstance(ev, h2.events.ResponseReceived) and ev.stream_id == b:
                answered = True
        out = conn.data_to_send()
        if out:
            s.sendall(out)
        time.sleep(0.01)
    s.close()
    return after if answered else None


async def h2_both(engine_port):
    """letgo_h2 through a door of the test's own over TLS: with short_buffer, and with it taken out (the door before the follow-up)"""
    tmp = tempfile.TemporaryDirectory()
    cert, key = Path(tmp.name) / "c.pem", Path(tmp.name) / "k.pem"
    subprocess.run(["openssl", "req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1", "-nodes", "-days", "1", "-keyout", str(key),
                    "-out", str(cert), "-subj", "/CN=studio.test", "-addext", "subjectAltName=DNS:studio.test,IP:127.0.0.1"], check=True, capture_output=True)
    ctx = tls_door.context(cert, key)
    limits, real = [], getattr(tls_door, "short_buffer", None)
    out = {}
    for name, fn in (("bounded", real), ("as before", lambda w: False)):
        def spy(w, fn=fn):
            ok = fn(w) if fn else False
            limits.append((name, w.transport.get_write_buffer_limits()))
            return ok
        tls_door.short_buffer = spy
        visit0 = tls_door.visit

        async def handler(r, w):
            if real is None:                         # a door before the follow-up: no short_buffer to call
                spy(w)
            return await visit0(r, w)
        server = await asyncio.start_server(handler, "127.0.0.1", 0, ssl=ctx)
        port = server.sockets[0].getsockname()[1]
        out[name] = await asyncio.get_running_loop().run_in_executor(None, letgo_h2, port)
        server.close()
    tls_door.short_buffer = real
    return out, limits


async def main():
    engine = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Engine)
    engine.daemon_threads = True
    threading.Thread(target=engine.serve_forever, daemon=True).start()
    tls_door.TO_HOST, tls_door.TO_PORT = "127.0.0.1", engine.server_address[1]
    tls_door.allowed = lambda addr: True
    tls_door.say = lambda *a: None

    ahead, limits = await h2_both(engine.server_address[1])
    check("the door keeps at most WRITE_AHEAD (64 KiB) in its TLS transport for a visitor (asyncio's own mark is 512 KiB)",
          getattr(tls_door, "WRITE_AHEAD", None) == 64 * 1024 and any(n == "bounded" and lim[1] == 64 * 1024 for n, lim in limits), limits)
    b, o = ahead.get("bounded"), ahead.get("as before")
    check(f"over HTTP/2 a take let go stops sooner: {b and b // 1024} KiB of it still came before the next take's answer, "
          f"{o and o // 1024} KiB with the door's transport unbounded (the door before)", b is not None and o is not None and b < 450 * 1024
          and b < 0.7 * o, ahead)

    default, allowed = (proc("tcp_congestion_control") or ["?"])[0], proc("tcp_allowed_congestion_control")
    check("the door asks for bbr by itself (RUACH_TLS_CC); a capped send buffer only when asked (RUACH_TLS_SNDBUF, off: it halves a fast line)",
          getattr(tls_door, "CONGESTION", None) == "bbr" and getattr(tls_door, "SNDBUF_CAP", None) == 0,
          (getattr(tls_door, "CONGESTION", None), getattr(tls_door, "SNDBUF_CAP", None)))
    (said, cc, buf), n, secs = await visit_once("reno", 512 * 1024)
    check(f"a congestion control this user may choose (reno) is set on the visitor's socket and read back from it (the kernel's default: {default})",
          said == "reno" and cc == "reno", (said, cc, buf))
    (said, cc, buf), n, secs = await visit_once("bbr", 512 * 1024)
    if "bbr" in allowed:
        check("bbr, allowed here, is set on the visitor's socket", said == "bbr" and cc == "bbr", (said, cc, buf))
    else:
        check(f"bbr not allowed here ({' '.join(allowed)}): the visitor's send buffer capped at 512 KiB instead (read back {buf // 1024} KiB, the kernel "
              f"doubles it), its congestion control the kernel's ({cc})", said == "sndbuf" and buf == 2 * 512 * 1024 and cc == default, (said, cc, buf))
    check(f"  a capped visitor still reads at loopback speed: {n / 1e6:.0f} MB in {secs:.2f} s", n >= BIG and secs < 5, (n, secs))
    (said, cc, buf), n, secs = await visit_once("", 0)
    check(f"neither asked (RUACH_TLS_CC=\"\", RUACH_TLS_SNDBUF=0): nothing set, the kernel's own ({cc}, {buf // 1024} KiB)",
          said is None and cc == default and buf != 2 * 512 * 1024, (said, cc, buf))
    tls_door.CONGESTION, tls_door.SNDBUF_CAP = "bbr", 0
    words = tls_door.slow_line_words() if hasattr(tls_door, "slow_line_words") else ""
    keep = " ".join(dict.fromkeys(allowed + ["bbr"]))
    lines = ("sudo modprobe tcp_bbr && echo tcp_bbr | sudo tee /etc/modules-load.d/tcp_bbr.conf && "
             f"echo 'net.ipv4.tcp_allowed_congestion_control = {keep}' | sudo tee /etc/sysctl.d/zz-ruach-tls-door.conf && "
             "sudo sysctl -p /etc/sysctl.d/zz-ruach-tls-door.conf, then restart the door")
    if "bbr" in allowed:
        check("the door's start says bbr on each visitor's connection", "bbr on each visitor's connection" in words, words)
    elif "bbr" in proc("tcp_available_congestion_control"):
        check("the door's start says bbr is loaded but not allowed, and the lines that load it at boot and allow it for good", "is loaded but not "
              "allowed to this user" in words and lines in words, words)
    else:
        check("the door's start says tcp_bbr is not loaded, and the exact lines that load it at every boot AND add it to the list an unprivileged "
              f"door may choose from ({keep}), changing nothing itself", "the kernel's own" in words and "is not loaded here" in words and lines in words,
              words)
    src = (Path(tls_door.__file__)).read_text(encoding="utf-8")
    check("the door reads the kernel's congestion controls through winx.net_ipv4 (the Windows lock of 2934: no /proc read in tls_door.py)",
          "winx.net_ipv4(" in src and 'Path("/proc/' not in src, "")
    engine.shutdown()


if __name__ == "__main__":
    if not sys.platform.startswith("linux"):
        print("  skip  Linux only (the door sets nothing elsewhere)")
        sys.exit(0)
    asyncio.run(main())
    print("FAILED: " + "; ".join(bad) if bad else "all passed")
    sys.exit(1 if bad else 0)
