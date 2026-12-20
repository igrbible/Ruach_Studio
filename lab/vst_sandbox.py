#!/usr/bin/env python3
"""DAW Ф4 · 06, stage A (2.2.0, In the Making): the sandbox a plugin of others runs in. No network, for the plugin and for whatever it starts.

A network namespace (unshare -n, bubblewrap) needs a user namespace, and Ubuntu 24.04's AppArmor refuses those to a user's programs (measured on the
Studio's machine, 03.12.2026: «unshare failed: Permission denied», bwrap «Creating new namespace failed»). A seccomp filter needs nothing: the process
sets it on itself (no_new_privs first, so it can never be lifted), on all its threads at once (TSYNC), and every thread and program it starts after
inherits it, through fork and exec alike. The filter answers, for the plugin's code as for Python's:

    socket()        for any family but AF_UNIX: EACCES          (the internet, raw packets, netlink: none; a pipe between its own threads stays)
    connect()       always: EACCES                               (not even a local socket: no name service, no daemon that would speak for it)
    sendto()        with an address: EACCES; sendmsg, sendmmsg: EACCES   (no datagram to a socket it did not connect, which it cannot)
    io_uring_setup  ENOSYS                                       (io_uring's own socket and connect would pass by the filter)
    ptrace, process_vm_readv, process_vm_writev: EPERM          (no reaching into the lab or any other process of the user)
    on x86_64 an x32 system call (bit 30 of its number): ENOSYS   (the same calls under other numbers)
    another architecture's call: the process is killed           (the filter knows x86_64 and aarch64; a machine of neither is refused before)

Everything else (files, threads, memory, time) stays as it was: a plugin reads and writes as the user does, and nothing it can do reaches out.

    python3 lab/vst_sandbox.py exec -- PROGRAM ARGS…    PROGRAM run in the sandbox (ffmpeg's lv2 filter)
    python3 lab/vst_sandbox.py probe                    what a process in the sandbox meets when it reaches out, as JSON
Standard library only (ctypes)."""
import ctypes
import errno
import json
import os
import platform
import struct
import sys

# x86_64 and aarch64: (AUDIT_ARCH, the seccomp syscall, {name: number})
ARCH = {
    "x86_64": (0xC000003E, 317, {"socket": 41, "connect": 42, "sendto": 44, "sendmsg": 46, "sendmmsg": 307, "ptrace": 101,
                                 "process_vm_readv": 310, "process_vm_writev": 311, "io_uring_setup": 425}),
    "aarch64": (0xC00000B7, 277, {"socket": 198, "connect": 203, "sendto": 206, "sendmsg": 211, "sendmmsg": 269, "ptrace": 117,
                                  "process_vm_readv": 270, "process_vm_writev": 271, "io_uring_setup": 425}),
}
ARCH["amd64"] = ARCH["x86_64"]
ARCH["arm64"] = ARCH["aarch64"]

LD_W_ABS, JEQ, JGE, RET = 0x20, 0x15, 0x35, 0x06
ALLOW, KILL = 0x7FFF0000, 0x80000000
PR_SET_NO_NEW_PRIVS, SECCOMP_SET_MODE_FILTER, SECCOMP_FILTER_FLAG_TSYNC = 38, 1, 1
AF_UNIX = 1


def _err(code):
    return 0x00050000 | (code & 0xFFFF)


def supported():
    """'' when this machine can hold the sandbox, else why not (said as the plugin's refusal: no sandbox, no plugin)."""
    if not sys.platform.startswith("linux"):
        return "the plugins' sandbox exists on Linux only so far"
    if platform.machine().lower() not in ARCH:
        return f"the plugins' sandbox knows x86_64 and aarch64, not {platform.machine()}"
    return ""


def program(mach=None):
    """The filter as [(code, jt, jf, k)], for this machine or the one named."""
    audit, _nr, n = ARCH[(mach or platform.machine()).lower()]
    deny_acc, deny_perm, nosys = _err(errno.EACCES), _err(errno.EPERM), _err(errno.ENOSYS)
    ins = []                                            # each entry: (code, jt-label | 0, jf-label | 0, k) with labels resolved below

    def ld(off):
        ins.append((LD_W_ABS, 0, 0, off))

    def ret(k):
        ins.append((RET, 0, 0, k))

    def jeq(k, to):                                     # to the label when equal, on when not
        ins.append((JEQ, to, None, k))

    ld(4)                                               # seccomp_data.arch
    ins.append((JEQ, None, "kill", audit))
    ld(0)                                               # seccomp_data.nr
    if audit == ARCH["x86_64"][0]:
        ins.append((JGE, "nosys", None, 0x40000000))    # x32
    jeq(n["socket"], "socket")
    jeq(n["connect"], "acc")
    jeq(n["sendmsg"], "acc")
    jeq(n["sendmmsg"], "acc")
    jeq(n["sendto"], "sendto")
    jeq(n["io_uring_setup"], "nosys")
    jeq(n["ptrace"], "perm")
    jeq(n["process_vm_readv"], "perm")
    jeq(n["process_vm_writev"], "perm")
    ret(ALLOW)
    labels = {}
    labels["socket"] = len(ins)
    ld(16)                                              # args[0], its low 32 bits: the family
    ins.append((JEQ, "allow", "acc", AF_UNIX))
    labels["sendto"] = len(ins)
    ld(16 + 8 * 4)                                      # args[4], dest_addr: low half, then high half
    ins.append((JEQ, None, "acc", 0))
    ld(16 + 8 * 4 + 4)
    ins.append((JEQ, "allow", "acc", 0))
    for name, k in (("allow", ALLOW), ("acc", deny_acc), ("perm", deny_perm), ("nosys", nosys), ("kill", KILL)):
        labels[name] = len(ins)
        ret(k)
    out = []
    for i, (code, jt, jf, k) in enumerate(ins):
        def rel(x):
            if x is None or x == 0:
                return 0
            d = labels[x] - i - 1
            if not 0 <= d <= 255:
                raise ValueError("the filter's jump is too long")
            return d
        out.append((code, rel(jt), rel(jf), k))
    return out


def apply():
    """Puts the filter on this process and all its threads, for good. RuntimeError with why when it cannot (then nothing of the plugin may run)."""
    why = supported()
    if why:
        raise RuntimeError(why)
    _audit, nr, _n = ARCH[platform.machine().lower()]
    prog = program()
    buf = b"".join(struct.pack("<HBBI", c, jt, jf, k) for c, jt, jf, k in prog)
    filt = ctypes.create_string_buffer(buf, len(buf))

    class Fprog(ctypes.Structure):
        _fields_ = [("len", ctypes.c_ushort), ("filter", ctypes.c_void_p)]

    fp = Fprog(len(prog), ctypes.cast(filt, ctypes.c_void_p))
    libc = ctypes.CDLL(None, use_errno=True)
    if libc.prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0) != 0:
        raise RuntimeError(f"no_new_privs refused: {os.strerror(ctypes.get_errno())}")
    libc.syscall.restype = ctypes.c_long
    r = libc.syscall(ctypes.c_long(nr), ctypes.c_long(SECCOMP_SET_MODE_FILTER), ctypes.c_long(SECCOMP_FILTER_FLAG_TSYNC), ctypes.byref(fp))
    if r != 0:
        raise RuntimeError(f"the seccomp filter was refused: {os.strerror(ctypes.get_errno()) if r < 0 else f'thread {r} could not take it'}")
    held = state()
    if held.get("seccomp") != 2:
        raise RuntimeError(f"the seccomp filter is not in place after it was set ({held})")


def state():
    """{seccomp: 0|1|2, filters: n, no_new_privs: 0|1} of this process, from /proc/self/status."""
    out = {}
    try:
        with open("/proc/self/status", encoding="utf-8") as f:   # HERESY 3469
            for line in f:
                k, _, v = line.partition(":")
                if k in ("Seccomp", "Seccomp_filters", "NoNewPrivs"):
                    out[{"Seccomp": "seccomp", "Seccomp_filters": "filters", "NoNewPrivs": "no_new_privs"}[k]] = int(v.strip() or 0)
    except OSError:
        pass
    return out


def probe():
    """What this process meets when it reaches out: {seccomp state, inet, inet6, connect_unix, sendto, udp_dns}, each «ok» or the error's name."""
    import socket

    def tryit(f):
        try:
            f()
            return "ok"
        except OSError as e:
            return errno.errorcode.get(e.errno, str(e.errno)) if e.errno else type(e).__name__

    def inet():
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(3)
        try:
            s.connect(("1.1.1.1", 443))
        finally:
            s.close()

    def inet6():
        socket.socket(socket.AF_INET6, socket.SOCK_STREAM).close()

    def unix_connect():
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        try:
            s.connect("/run/systemd/resolve/io.systemd.Resolve")
        finally:
            s.close()

    def unix_sendto():
        s = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
        try:
            s.sendto(b"x", "/run/systemd/journal/socket")
        finally:
            s.close()

    def pair():
        a, b = socket.socketpair()
        a.send(b"x")
        assert b.recv(1) == b"x"
        a.close()
        b.close()

    def dns():
        socket.getaddrinfo("github.com", 443)

    return {"state": state(), "inet_connect": tryit(inet), "inet6_socket": tryit(inet6), "unix_connect": tryit(unix_connect),
            "unix_sendto": tryit(unix_sendto), "socketpair": tryit(pair), "dns": tryit(dns)}


def main(argv):
    if argv[:1] == ["probe"]:
        if "--outside" not in argv:
            apply()
        print(json.dumps(probe()))
        return 0
    if argv[:1] == ["exec"] and "--" in argv:
        cmd = argv[argv.index("--") + 1:]
        if not cmd:
            return 2
        try:
            apply()
        except RuntimeError as e:
            print(f"sandbox: {e}", file=sys.stderr)
            return 3
        os.execvp(cmd[0], cmd)
    print(__doc__.split("\n\n")[-1], file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
