#!/usr/bin/env python3
"""HERESY 2649 (the native Windows port): the Studio's Python on Windows, run by launcher/install.ps1 in the fresh .venv: the lab's packages
(lab/requirements.txt as on Linux: CUDA 12.8 wheels, or the CPU ones with --cpu for a machine without an NVIDIA card), the pinned downloader
(tools/downloader-requirements.txt), psutil (lab/winx.py reads the processor and memory through it), then the models a song needs
(launcher/fetch_models.py) and their cards (launcher/fetch_cards.py). Safe to run again: what is here stays.

    .venv\\Scripts\\python launcher\\setup_win.py [--cpu | --torch-cpu] [--yes] [--no-models]

--torch-cpu (HERESY 2686): the lab's packages for the processor and the models for the card, for a card older than PyTorch's CUDA 12.8
wheels (compute below 7.5, Pascal and Volta: install.ps1 asks nvidia-smi); the engine sings on the card all the same.
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(os.path.abspath(__file__)).parent.parent


def plain(p, nt=None):
    r"""HERESY 3471 (the audit of 17.12.2026; tools/hf_expect.py's twin): a path in the one form two of its spellings compare in: Windows'
    long-path prefix taken off (\\?\D:\x is D:\x, \\?\UNC\srv\s is \\srv\s), and on Windows the slashes made forward ones, Git Bash's MSYS /d/x
    made D:/x and the drive letter upper case. Elsewhere only the prefix (never there off Windows)."""
    nt = os.name == "nt" if nt is None else nt
    s = os.fspath(p)
    if s.startswith(("\\\\?\\UNC\\", "//?/UNC/")):
        s = "\\\\" + s[8:]
    elif s.startswith(("\\\\?\\", "//?/")):
        s = s[4:]
    if nt:
        s = s.replace("\\", "/")
        if len(s) >= 2 and s[0] == "/" and s[1].isalpha() and (len(s) == 2 or s[2] == "/"):
            s = s[1].upper() + ":" + (s[2:] or "/")
        elif len(s) >= 2 and s[1] == ":" and s[0].isalpha():
            s = s[0].upper() + s[1:]
    return s


def under(child, parent, nt=None):
    """HERESY 3471: CHILD is PARENT or lies inside it, whatever the spelling of either (plain()), case-blind on Windows; never «/a/bc» inside
    «/a/b» as a bare startswith said"""
    import posixpath
    nt = os.name == "nt" if nt is None else nt
    c, q = (posixpath.normpath(plain(x, nt)) for x in (child, parent))
    if nt:
        c, q = c.lower(), q.lower()
    return c == q or c.startswith(q.rstrip("/") + "/")


def uv():
    for c in (ROOT / "tmp" / "uv" / "uv.exe", ROOT / "tmp" / "uv" / "uv"):
        if c.is_file():
            return str(c)
    return shutil.which("uv")


MAC = sys.platform == "darwin"
# HERESY 3300 (the 2.1.2 Windows VM round 3, 07.12.2026: a new user on a line of 50-80 KB/s; uv gave up on PyTorch's index, «Failed to fetch
# https://download.pytorch.org/whl/cpu/torch/ … operation timed out», after its own 30 s, and the first install stopped): a slow line's patience
# for every uv the install runs: 300 s for a read and five retries, as MISC's battle install_engines.sh had them. The pinned uv 0.6.14 reads
# UV_HTTP_TIMEOUT; UV_HTTP_RETRIES only from uv 0.7.21 on, so the packages' step is also tried again whole (packages() below). What the user
# set stays. HERESY 3350 (GitHub issue #31, 09.12.2026: a user near Moscow on a 5 Mb/s line, «Failed to fetch https://pypi.org/simple/pretty-midi/
# … operation timed out», at the next start the same on torchvision; through with UV_HTTP_TIMEOUT=300 and UV_CONCURRENT_DOWNLOADS=4 set by
# hand): uv keeps up to 50 downloads in flight by default (its UV_CONCURRENT_DOWNLOADS), each with a share of a narrow line; four at a time, as
# the user's own fix
NET = {"UV_HTTP_TIMEOUT": "300", "UV_HTTP_RETRIES": "5", "UV_CONCURRENT_DOWNLOADS": "4"}
TRIES = 3


def uv_env(root=None, **more):
    """uv's environment for the Studio's own installs: its cache in tmp/uv-cache, copies (no links), UTF-8, and NET where the user set nothing"""
    root = Path(root or ROOT)
    env = dict(os.environ, UV_CACHE_DIR=str(root / "tmp" / "uv-cache"), UV_LINK_MODE="copy", PYTHONUTF8="1", **more)
    for k, v in NET.items():
        env.setdefault(k, v)
    return env


# HERESY 3592 (28.12.2026: numpy 2.6.0 came out, numba refused it, uv went back to a numba from before Python 3.12, and no new Windows install found its
# packages any more, with no line of ours changed): the packages are installed under the exact versions that were tried, a file a platform in
# lab/constraints/ (heresy/tools/constraints.py makes them), so that a stranger's release breaks nobody's install. A set that cannot be met any more
# (a wheel withdrawn, a system it does not know) falls back once to the loose list, and says so
NOFIT = 6                                               # the exit of an install one of whose packages has no version that fits: never cured by one more try
NOFIT_WORDS = ("The Studio's Python packages did not install: one of them has no version that fits this Studio. This is ours to mend, not your internet "
               "line. Please send us {log}, and look at the release page for a fix.")
_LINE = re.compile(r"Failed to fetch|timed out|error sending request|dns error|tls handshake|connection (?:reset|closed|refused|aborted)", re.I)
_GONE = re.compile(r"\b(?:404 Not Found|410 Gone)\b", re.I)
_NOFIT = re.compile(r"No solution found|File not found|Failed to (?:download and )?build|build backend returned an error|has no wheels? with a matching", re.I)


def nofit(text):
    """whether uv stopped because a package has no version that fits or does not build, or a list of ours is not where it is said to be, and not on the line: a build that could not fetch its own
    tools speaks of both, and is the line's"""
    return bool(_GONE.search(text) or (_NOFIT.search(text) and not _LINE.search(text)))


def constraints(name, root=None):
    """lab/constraints/NAME.txt, or None in a folder without it"""
    p = Path(root or ROOT) / "lab" / "constraints" / f"{name}.txt"
    return p if p.is_file() else None


def listed(path, root=None):
    """HERESY 3592 (the soak of 31.12.2026, installed into «Ruach Studio Тест\\Тестер Иванов»: «error: File not found: `C:\\Users\\runneradmin\\Ruach`»): uv
    parts what stands after -c, -b and --override at every space, on the command line as in its variables, so a list of ours is named from the
    Studio's folder, lab/constraints/NAME.txt, and uv is started there (cwd)"""
    return Path(path).relative_to(Path(root or ROOT)).as_posix()


def built(root=None):
    """HERESY 3592: uv's own option for the tools a package is built with (setuptools, for the one or two that come as source): their newest is a
    stranger's release too. [] in a folder without the file"""
    p = constraints("build", root)
    return ["-b", listed(p, root)] if p else []


def constraints_here(root=None, torch=None):
    """the tried set of the Python this runs in (the Studio's .venv): the Mac's, Linux's, or Windows' by its PyTorch (+cpu or the card's)"""
    if MAC or os.name != "nt":
        return constraints("mac" if MAC else "linux", root)
    if torch is None:
        import importlib.metadata
        try:
            torch = importlib.metadata.version("torch")
        except importlib.metadata.PackageNotFoundError:
            torch = ""
    return constraints("windows-cpu" if torch.endswith("+cpu") else "windows-cuda", root)


LOOSE = "the versions this Studio was tried with cannot be had here any more; once more with the loose list, whatever fits"


def heard(cmd, env):
    """HERESY 3592: CMD run with what it says shown as it comes and kept: (its exit code, its text). uv draws its progress bars only on a console of its
    own, so the first try has the console, and only a try after a stop is heard"""
    p = subprocess.Popen(cmd, env=env, cwd=str(ROOT), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace")
    said = []
    for line in p.stdout:
        print(line, end="", flush=True)
        said.append(line)
    return p.wait(), "".join(said)


def packages(cmd, env, tries=TRIES, run=None, wait=15, held=None, hear=None):
    """HERESY 3300: uv's install of the packages, tried again when it stops (a slow or broken line most often): what came stays in tmp/uv-cache,
    so a second try goes on from there. Its exit code, 0 once one try ended well. HERESY 3592: HELD, the constraints file. The second try is heard: a
    package with no version that fits, or that does not build, is no slow line (with all it needs in the cache, that try is over in seconds), so
    no third one: once with the loose list, and NOFIT when that has none either"""
    run, hear = run or subprocess.run, hear or heard
    i, listen = 1, False
    while True:
        c = cmd + (["-c", listed(held)] if held else [])
        rc, said = hear(c, env) if listen else (run(c, env=env, cwd=str(ROOT)).returncode, "")
        if not rc:
            return 0
        if listen and nofit(said):
            if not held:
                return NOFIT
            print(f"── {LOOSE}", flush=True)
            held, i = None, 1
            continue
        if i == tries:
            return rc
        i, listen = i + 1, True
        print(f"── uv stopped (exit {rc}): one more try, to hear why; what came is kept in tmp/uv-cache and is not fetched again ({i} of {tries}, in {wait} s)",
              flush=True)
        time.sleep(wait)


def waiting(env):
    """HERESY 3350 (issue #31: uv's «Resolving dependencies» stood with no word, then «operation timed out»): what uv waits for, said before it
    starts: the servers it asks, how long it waits for an answer and how many it fetches at once, the numbers it was given (the user's own when set)"""
    where = "pypi.org" if MAC else "pypi.org and download.pytorch.org"
    return (f"   uv asks {where}: it waits up to {env.get('UV_HTTP_TIMEOUT', '30')} s for each answer and fetches "
            f"{env.get('UV_CONCURRENT_DOWNLOADS', '50')} at a time, so on a slow line «Resolving dependencies» can stand still for minutes "
            "before the first package comes; that is not a stop (a stop says «error»)")


# HERESY 2933 (the 2.1.0-rc1 Windows soak: no gguf, no mido in the VM's venv): what lab/install-venv.sh puts in beside lab/requirements.txt
# on Linux, the same pins (lab/test_win_extras_2933.py holds the two lists equal): gguf for the LoRA's measure (lora_alchemy) and the painter's
# GGUF, pretty_midi (mido with it) for the score's MIDI (2927), mir_eval for the transcriber's measures
EXTRA = ["gguf==0.19.0", "mir_eval==0.8.2", "pretty_midi==0.2.10",
         "sounddevice==0.5.6"]                                # HERESY 3518: the analog gateway (MIT; PortAudio is in its wheels; Linux goes by ALSA)
# HERESY 2986 (the check of 2984: the upscale ended «No module named 'universr'» on Windows while Engine → Models said it was here): what UniverSR's
# inference imports that only its own «pip install -e vendor/UniverSR» brings on Linux (lab/install-venv.sh), pinned as lab/requirements-lock.txt;
# its code is read where Engine → Models puts it, vendor/UniverSR (lab/upscale_job.py), with no editable install (fetch_heresy.py brings these too)
# HERESY 3592: no Mac with Apple Silicon found a set of packages since 2.0.10: audio-separator 0.47.0 asks there for PyTorch 2.13, which needs macOS 14,
# and the Studio has 2.11.0, for macOS 13 as well. 0.45.0 is its last that takes it; what our jobs ask of it is there too, but for how a Roformer's
# windows lie, and that lab/stem_engines.py's own_windows() puts right
MAC_SEPARATOR = "audio-separator[cpu]==0.45.0"
UNIVERSR = ["einops==0.8.2", "timm==1.0.30", "torchdiffeq==0.2.5"]


def requirements(cpu):
    """lab/requirements.txt for this machine: the CUDA index and +cu128 pins, or the CPU index and plain pins; Linux-only lines out."""
    out = []
    for line in (ROOT / "lab" / "requirements.txt").read_text(encoding="utf-8").splitlines():
        s = line.split("#", 1)[0].strip()
        if not s or s.startswith("-e "):
            continue
        if s.startswith("--extra-index-url"):
            if MAC:
                continue                                # a Mac: PyPI's torch (MPS), no CUDA index
            s = "--extra-index-url https://download.pytorch.org/whl/cpu" if cpu else s
        elif cpu or MAC:
            s = re.sub(r"\+cu\d+", "", s).replace("audio-separator[gpu]", "audio-separator[cpu]")
            if MAC and s.startswith("audio-separator"):
                s = MAC_SEPARATOR
        out.append(s)
    out += EXTRA + UNIVERSR + ["psutil"]
    p = ROOT / "tmp" / ("requirements-win-cpu.txt" if cpu else "requirements-win.txt")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("\n".join(out) + "\n", encoding="utf-8")
    return p


def msvc_runtime():
    """HERESY 2685 (found 18.11.2026 on a clean Windows 11: «Error loading torch\\lib\\c10.dll… Microsoft Visual C++ Redistributable is not
    installed»): a fresh Windows has no msvcp140.dll, and PyTorch's DLLs (any C++ extension) need it. The package's engine carries the MSVC
    runtime app-local, as Microsoft lets it be redistributed; the same files go beside the Studio's own python.exe, the folder Windows
    searches for every DLL the lab loads. The missing ones only, never over Python's own, and never into a Python outside the Studio."""
    if os.name != "nt":
        return
    base = Path(sys.base_prefix)
    if not under(base, ROOT) or plain(base).lower() == plain(ROOT).lower():   # HERESY 3471: any spelling of the Studio's folder
        print(f"the MSVC runtime: {base} is not the Studio's own Python; PyTorch needs Microsoft's Visual C++ Redistributable there", flush=True)
        return
    for d in (ROOT / "engine" / "cpu", ROOT / "engine" / "cuda", ROOT / "engine"):
        dlls = [f for f in (d.glob("*.dll") if d.is_dir() else [])
                if re.fullmatch(r"(msvcp140.*|vcruntime140.*|concrt140|vcomp140|vccorlib140)\.dll", f.name, re.I)]
        if not dlls:
            continue
        put = []
        for f in dlls:
            if not (base / f.name).exists():
                shutil.copy2(f, base / f.name)
                put.append(f.name)
        if put:
            print(f"── the MSVC runtime beside the Studio's python.exe ({len(put)} files from {d.relative_to(ROOT)})", flush=True)
        return
    print("the MSVC runtime: no engine folder here carries it; PyTorch needs Microsoft's Visual C++ Redistributable", flush=True)


def utf8_out():
    """HERESY 2935 (run by hand with its output in a file, cp1251 there, it ended on «──» with a UnicodeEncodeError): stdout and stderr in
    UTF-8, what cannot be said replaced. (lab/winx.utf8_console's own half: this script runs before the lab's packages.)"""
    for s in (sys.stdout, sys.stderr):
        try:
            if s is not None and (getattr(s, "encoding", "") or "").lower().replace("-", "").replace("_", "") != "utf8":
                s.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError, OSError):
            pass


def main(argv):
    utf8_out()
    ap = argparse.ArgumentParser()
    ap.add_argument("--cpu", action="store_true", help="the CPU wheels (no NVIDIA card)")
    ap.add_argument("--torch-cpu", action="store_true", help="the CPU wheels, the card's models (a card below compute 7.5)")
    ap.add_argument("--yes", action="store_true", help="download the models without asking")
    ap.add_argument("--no-models", action="store_true")
    ap.add_argument("--set", choices=("song", "all"), default="", help="HERESY 3539: the models a song needs, or the whole of YuE2; asked when not said")
    a = ap.parse_args(argv)
    u = uv()
    if not u:
        print("ruach install stopped: no uv (launcher/install.ps1 brings it into tmp/uv)")
        return 1
    req = requirements(a.cpu or a.torch_cpu)
    print(f"── the Studio's Python packages ({'CPU' if a.cpu or a.torch_cpu else 'CUDA 12.8'}): a few GB the first time", flush=True)
    env = uv_env(ROOT)
    print(waiting(env), flush=True)
    cmd = [u, "pip", "install", "--python", sys.executable, "--index-strategy", "unsafe-best-match", "-r", str(req),
           "-r", str(ROOT / "tools" / "downloader-requirements.txt")] + built()
    if MAC and constraints("mac-without"):
        cmd += ["--override", listed(constraints("mac-without"))]
    rc = packages(cmd, env, held=constraints("mac" if MAC else "windows-cpu" if a.cpu or a.torch_cpu else "windows-cuda"))
    if rc == NOFIT:
        print("ruach install stopped: " + NOFIT_WORDS.format(log="the lines above" if MAC else "logs\\install.log"), flush=True)
        return NOFIT
    if rc:
        # HERESY 3302: exit 3, the packages' own, so the next start asks to go on with the packages, not with the models (native.go)
        print("ruach install stopped: the Python packages did not install (the lines above say which). Start Ruach Studio again to go on: "
              "what came already stays", flush=True)
        return 3
    msvc_runtime()
    if a.no_models:
        return 0
    print("── the models a song needs", flush=True)
    # HERESY 3302: --in-install, so a «no» to the models says how to get them from here (the Studio does not start without them)
    rc = subprocess.call([sys.executable, str(ROOT / "launcher" / "fetch_models.py"), "--in-install"] + (["--yes"] if a.yes or a.set else []) + (["--set", a.set] if a.set else []) +
                         (["--no-nvidia"] if a.cpu else []))   # HERESY 3535: Q5_K_M was forced here, whatever AMD card the Vulkan engine sings on
    # HERESY 2879, 3000: the model cards (licences and credits, a few KB) into models/misc/cards/, said card by card; one that does not come stops
    # nothing (Install again fetches it). Only Pinokio's install.js fetched them until rc3
    print("── the model cards: the models' licences and credits", flush=True)
    subprocess.call([sys.executable, str(ROOT / "launcher" / "fetch_cards.py")])
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
