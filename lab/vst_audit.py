#!/usr/bin/env python3
"""DAW Ф4 · 06, stage A (2.2.0, In the Making; Viktor 19.10.2026: «Пробуй VST, но перепроверь сторонний код на уязвимости»; 29.11.2026 «Тебе карты в
руки»): the static audit a plugin bundle passes before the Studio ever loads it. Nothing of the bundle runs here: its files are read as bytes.

A bundle is a .vst3 folder (its Contents/<machine>-linux/*.so), a .clap file (one shared object) or an .lv2 folder (its manifest.ttl and the shared
objects it names). Every ELF file inside is read with the small reader below (no binutils needed): its machine, the dynamic symbols it asks the system
for and the libraries it needs. What it asks is sorted as the quarantine's audit.sh of 19.10 sorted it:

    net   socket, connect, name lookups, TLS, send and receive  (socketpair alone is a pipe between the plugin's own threads, not the network)
    run   starting programs: execve and its kin, system, popen, fork, posix_spawn
    deny  reaching into other processes: ptrace, process_vm_readv, process_vm_writev

A bundle FAILS, and is never loaded, when a file in it is not for this machine (another processor, 32 bits, not little-endian), when its dynamic
symbols cannot be read, when a link inside it points out of it, when it asks for anything of «deny», or when it holds no shared object at all. Any
other bundle passes, and is loaded only inside the sandbox (vst_sandbox.py): no socket but a local pipe, no connect, no io_uring, no ptrace, for the
plugin and for every program it starts. «net» and «run» are said beside it as what the sandbox refuses, with the addresses written in its files.

    python3 lab/vst_audit.py BUNDLE|FOLDER…           the report in words
    python3 lab/vst_audit.py --json BUNDLE|FOLDER…    the same as JSON
Standard library only."""
import json
import os
import platform
import re
import struct
import sys
from pathlib import Path

FORMATS = (".vst3", ".clap", ".lv2")
NET = re.compile(r"^(socket|connect|getaddrinfo|gethostbyname|getnameinfo|curl_|SSL_|BIO_|send|recv)[A-Za-z0-9_]*$")
RUN = {"execve", "execv", "execvp", "execvpe", "execl", "execlp", "execle", "execveat", "fexecve", "system", "popen", "fork", "vfork",
       "posix_spawn", "posix_spawnp"}
DENY = {"ptrace", "process_vm_readv", "process_vm_writev"}
NETLIBS = re.compile(r"^lib(curl|ssl|crypto|gnutls|nss3|soup|websockets)[.-]")
URL = re.compile(rb"https?://[A-Za-z0-9./_%-]{4,}")
MACHINES = {"x86_64": 62, "amd64": 62, "aarch64": 183, "arm64": 183}
MAX_FILES = 64                      # the files of one bundle looked at; a bundle of more ELF files than this fails (no plugin needs it)
MAX_BYTES = 512 * 1024 * 1024       # one file's size read at most


def machine():
    """This machine's ELF e_machine, or 0 when its processor is none the Studio knows."""
    return MACHINES.get(platform.machine().lower(), 0)


class ElfError(ValueError):
    pass


def elf(path):
    """{machine, undefined: [names], needed: [libraries]} of a 64-bit little-endian ELF file; ElfError with why for any other file."""
    with open(path, "rb") as f:
        b = f.read(MAX_BYTES + 1)
    if len(b) > MAX_BYTES:
        raise ElfError("larger than 512 MB")
    if b[:4] != b"\x7fELF":
        raise ElfError("not an ELF file")
    if b[4] != 2 or b[5] != 1:
        raise ElfError("not a 64-bit little-endian ELF file")
    mach = struct.unpack_from("<H", b, 18)[0]
    shoff = struct.unpack_from("<Q", b, 0x28)[0]
    shentsize, shnum = struct.unpack_from("<HH", b, 0x3A)
    if not shoff or shentsize != 64 or not shnum or shoff + shnum * 64 > len(b):
        raise ElfError("its section headers cannot be read")
    secs = [struct.unpack_from("<IIQQQQIIQQ", b, shoff + i * 64) for i in range(shnum)]

    def chunk(i):
        s = secs[i]
        if s[4] + s[5] > len(b):
            raise ElfError("a section runs past the file's end")
        return b[s[4]:s[4] + s[5]]

    def cstr(tab, off):
        end = tab.find(b"\0", off)
        return tab[off:end if end >= 0 else len(tab)].decode("utf-8", "replace")

    undefined, needed, seen = [], [], False
    for i, s in enumerate(secs):
        if s[1] == 11:                                  # SHT_DYNSYM
            seen = True
            if s[6] >= shnum:
                raise ElfError("its symbol names cannot be found")
            data, names = chunk(i), chunk(s[6])
            for off in range(24, len(data) - 23, 24):   # the first entry is the null symbol
                st_name, _info, _other, st_shndx = struct.unpack_from("<IBBH", data, off)
                if st_shndx == 0 and st_name:
                    undefined.append(cstr(names, st_name))
        elif s[1] == 6 and s[6] < shnum:                # SHT_DYNAMIC: its DT_NEEDED entries
            data, names = chunk(i), chunk(s[6])
            for off in range(0, len(data) - 15, 16):
                tag, val = struct.unpack_from("<qQ", data, off)
                if tag == 0:
                    break
                if tag == 1:
                    needed.append(cstr(names, val))
    if not seen:
        raise ElfError("it has no dynamic symbols to read")
    urls = sorted({u.decode("ascii", "replace").rstrip(".") for u in URL.findall(b)})
    return {"machine": mach, "undefined": sorted(set(u.split("@")[0] for u in undefined)), "needed": needed, "urls": urls}


def kind(path):
    """The bundle's format by its name (.vst3, .clap, .lv2), or ""."""
    s = Path(path).suffix.lower()
    return s[1:] if s in FORMATS else ""


def _files(bundle):
    """[(path, None) | (path, why)]: every regular file of the bundle, a link resolved only inside it (out of it: why)."""
    root = Path(bundle).resolve()
    if root.is_file():
        return [(root, None)]
    out = []
    for dirpath, dirs, files in os.walk(root, followlinks=False):
        for name in sorted(dirs + files):
            p = Path(dirpath) / name
            if p.is_symlink():
                t = p.resolve()
                if t != root and root not in t.parents:
                    out.append((p, f"the link {p.relative_to(root)} points out of the bundle"))
                    continue
                if t.is_file():
                    out.append((t, None))
            elif p.is_file():
                out.append((p, None))
    return out


def audit(bundle):
    """The verdict of one bundle: {bundle, format, ok, why, files: [{file, net, run, deny, needed}], net, run, urls}. Nothing of it runs."""
    b = Path(bundle)
    res = {"bundle": str(b), "name": b.stem, "format": kind(b), "ok": False, "why": "", "files": [], "net": [], "run": [], "urls": []}
    if not res["format"]:
        res["why"] = "not a .vst3, .clap or .lv2 bundle"
        return res
    if not b.exists():
        res["why"] = "not there"
        return res
    want = machine()
    if not want:
        res["why"] = f"this machine's processor ({platform.machine()}) is none the audit knows"
        return res
    net, run, urls, why = set(), set(), set(), []
    elves = 0
    root = b.resolve()
    for p, bad in _files(b):
        if bad:
            why.append(bad)
            continue
        try:
            with open(p, "rb") as f:
                if f.read(4) != b"\x7fELF":
                    continue
        except OSError as e:
            why.append(f"{p.name}: {e.strerror or e}")
            continue
        elves += 1
        if elves > MAX_FILES:
            why.append(f"more than {MAX_FILES} shared objects")
            break
        rel = str(p.relative_to(root)) if root in p.parents else p.name
        try:
            e = elf(p)
        except (ElfError, OSError, struct.error) as x:
            why.append(f"{rel}: {x}")
            continue
        if e["machine"] != want:
            why.append(f"{rel}: built for another processor (ELF machine {e['machine']})")
            continue
        fn = [u for u in e["undefined"] if NET.match(u) and u != "socketpair"]
        fr = [u for u in e["undefined"] if u in RUN]
        fd = [u for u in e["undefined"] if u in DENY]
        libs = [n for n in e["needed"] if NETLIBS.match(n)]
        if fd:
            why.append(f"{rel} asks to reach into other processes: {', '.join(fd)}")
        res["files"].append({"file": rel, "net": fn, "run": fr, "deny": fd, "net_libraries": libs, "pipe_only": "socketpair" in e["undefined"] and not fn})
        net.update(fn + [f"lib:{n}" for n in libs])
        run.update(fr)
        urls.update(e["urls"])
    if not elves and not why:
        why.append("it holds no shared object")
    res.update(net=sorted(net), run=sorted(run), urls=sorted(urls)[:12], why="; ".join(why), ok=not why)
    return res


def bundles(folder, depth=3):
    """The bundles under a folder, a bundle not looked into for more (a .vst3 inside an .lv2 is the .lv2's), sorted; at most depth folders down."""
    out, folder = [], Path(folder)
    if kind(folder):
        return [folder]
    if not folder.is_dir():
        return out
    try:
        names = sorted(os.listdir(folder))
    except OSError:
        return out
    for n in names:
        p = folder / n
        if kind(p) and (p.is_dir() or p.is_file()):
            out.append(p)
        elif depth > 1 and p.is_dir() and not n.startswith("."):
            out.extend(bundles(p, depth - 1))
    return out


def words(r):
    """One bundle's verdict in a few lines."""
    head = ("PASS  " if r["ok"] else "FAIL  ") + r["bundle"]
    lines = [head]
    if not r["ok"]:
        lines.append("   never loaded: " + r["why"])
    else:
        lines.append("   loaded only in the sandbox" + ("" if (r["net"] or r["run"]) else " (it asks for no network and starts no program)"))
    lines.append("   net (refused by the sandbox): " + (" ".join(r["net"]) or "none"))
    lines.append("   run (inherit the sandbox):    " + (" ".join(r["run"]) or "none"))
    lines.append("   addresses written in it:      " + (" ".join(r["urls"][:6]) or "none"))
    return "\n".join(lines)


def main(argv):
    as_json = "--json" in argv
    found = []
    for a in [x for x in argv if x != "--json"]:
        found.extend(bundles(a, depth=6))
    if not found:
        print("no bundle given or found", file=sys.stderr)
        return 2
    rep = [audit(b) for b in found]
    if as_json:
        print(json.dumps(rep, ensure_ascii=False, indent=1))
    else:
        print("\n".join(words(r) for r in rep))
        print(f"\n{sum(r['ok'] for r in rep)} of {len(rep)} bundles pass; the rest are never loaded")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
