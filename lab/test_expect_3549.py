"""HERESY 3549: a body of 1024 bytes or more comes from the engine's relay with «Expect: 100-continue»; the lab answers it at once (its own Handler on a
port of its own, the lab imported; nothing reaches the Studio). An HTTP/1.0 asker and one that expects nothing get the answer alone.
    python3 lab/test_expect_3549.py"""
import importlib.util
import socket
import sys
import tempfile
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
spec = importlib.util.spec_from_file_location("lab_under_test", HERE / "lab.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)
lab.OUTPUTS = Path(tempfile.mkdtemp(prefix="ruach-t3549-"))
bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:300] + ")"))
    if not ok:
        bad.append(what)


srv = ThreadingHTTPServer(("127.0.0.1", 0), lab.Handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
BODY = b'{"pad": "' + b"x" * 1500 + b'"}'


def ask(version, expect):
    """(what came before the body was sent, everything after it): the body waits for the first answer, a second at most"""
    s = socket.create_connection(("127.0.0.1", srv.server_address[1]), timeout=20)
    s.sendall(f"POST /no-such-route-3549 HTTP/{version}\r\nHost: 127.0.0.1\r\nContent-Type: application/json\r\nContent-Length: {len(BODY)}\r\n"
              f"{'Expect: 100-continue' + chr(13) + chr(10) if expect else ''}Connection: close\r\n\r\n".encode())
    s.settimeout(1.0)
    try:
        first = s.recv(4096) if expect else b""
    except socket.timeout:
        first = b""
    s.settimeout(20)
    s.sendall(BODY)
    rest = b""
    while True:
        b = s.recv(65536)
        if not b:
            break
        rest += b
    s.close()
    return first, rest


first, rest = ask("1.1", True)
check("«Expect: 100-continue» is answered before the body, and nothing else is", first == b"HTTP/1.1 100 Continue\r\n\r\n", first)
check("  the answer itself comes after the body, once", rest.startswith(b"HTTP/1.0 ") and rest.count(b"HTTP/1.") == 1, rest[:200])
first, rest = ask("1.1", False)
check("an asker that expects nothing gets the answer alone", rest.startswith(b"HTTP/1.0 ") and b"100 Continue" not in rest, rest[:200])
first, rest = ask("1.0", True)
check("an HTTP/1.0 asker is never told to go on (RFC 9110, 10.1.1)", b"100 Continue" not in first + rest and rest.startswith(b"HTTP/1.0 "), (first, rest[:200]))
srv.shutdown()
print("all good" if not bad else f"{len(bad)} FAILED")
sys.exit(1 if bad else 0)
