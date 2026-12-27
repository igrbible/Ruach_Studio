"""HERESY 3519 · the ports of the Radio against the system's own lending (Viktor's machine, 26.12.2026: 7980 was an outgoing line's of some program at the
very second the lab began anew, and the room opened next door). A system gives its outgoing lines any free port of a range; on Linux 32768 to 60999 as
shipped, but a machine tuned for many lines may lend everything from 1024 on. So: a port somebody LISTENS on is taken, and another is offered; a port that
is only lent for a moment is waited for, and once it is free it is held for good.

    lent() → (from, to) the range, less what is reserved          heard(port) → whether somebody answers there          choose(want, others) → a port
Python's own library and winx alone."""
import socket
import subprocess
import sys

import winx


def lent(kept=[]):  # noqa: B006   asked of the system once
    """(the first, the last port outgoing lines may take, the set of those held back from them)"""
    if kept:
        return kept[0]
    lo, hi, held = 49152, 65535, set()
    try:
        if sys.platform.startswith("linux"):
            lo, hi = (int(x) for x in winx.net_ipv4("ip_local_port_range") or (lo, hi))
            for x in "".join(winx.net_ipv4("ip_local_reserved_ports") or []).split(","):
                a, _, b = x.partition("-")
                if a:
                    held.update(range(int(a), int(b or a) + 1))
        elif sys.platform == "darwin":
            out = subprocess.run(["sysctl", "-n", "net.inet.ip.portrange.first", "net.inet.ip.portrange.last"], capture_output=True, text=True, encoding="utf-8", timeout=5).stdout.split()
            lo, hi = int(out[0]), int(out[1])
    except (OSError, ValueError, IndexError, subprocess.SubprocessError):
        pass
    kept.append((lo, hi, held))
    return kept[0]


def may_be_lent(port):
    lo, hi, held = lent()
    return lo <= port <= hi and port not in held


def heard(port, host="127.0.0.1"):
    """somebody listens there: this port is another program's, not a line's"""
    try:
        with socket.create_connection((host, port), timeout=0.5):
            return True
    except OSError:
        return False


def free(port, host="127.0.0.1"):
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            if not sys.platform.startswith("win"):
                s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            s.bind((host, port))
        return True
    except OSError:
        return False


def choose(want, others, host="127.0.0.1"):
    """the first free one of the others, those no outgoing line can take before those it can; None when none is"""
    return next((p for p in sorted((p for p in others if p != want), key=may_be_lent) if not heard(p) and free(p, host)), None)
