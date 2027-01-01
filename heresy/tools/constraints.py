#!/usr/bin/env python3
"""HERESY 3592 (28.12.2026: numpy 2.6.0 came out, numba refused it, uv went back to a numba from before Python 3.12, and no new Windows install found its
packages any more; a Mac with Apple Silicon had found none since 2.0.10): lab/constraints/, the exact versions a new install takes on each system.
launcher/setup_win.py, launcher/venvs_win.py, lab/install-venv.sh and lab/venv_check.py hold to them.

    python3 heresy/tools/constraints.py check [NAME…]             each set still meets its list, on its system, asked of the package servers today
    python3 heresy/tools/constraints.py make NAME [--tried FILE]  the set anew: the versions of FILE (a pip freeze, or uv's «+ name==version» lines of an
                                                                  install that was tried), else of the set there is; what those do not name, today's
    UV=…  the uv to ask: 0.6.14, the one the installers bring (else the one in tmp/uv, else on PATH)

Nothing is installed. A set made anew is tried before it goes out: the workflow's jobs «Packages · …» (gh workflow run windows.yml -f only=packages)
install it whole on GitHub's Windows and Mac and import what the lab imports; Linux's by lab/install-venv.sh in an empty folder.
Before a release: check. Exit 0: every set asked about resolves and none of its versions was withdrawn by its authors; 1: not, and which."""
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(os.path.abspath(__file__)).parent.parent.parent
sys.path.insert(0, str(ROOT / "launcher"))
import setup_win  # noqa: E402
import venvs_win  # noqa: E402

DIR = ROOT / "lab" / "constraints"
WIN, LINUX, MAC = "windows", "x86_64-manylinux_2_28", "aarch64-apple-darwin"
SETS = {"windows-cpu": (WIN, "Windows, PyTorch for the processor"), "windows-cuda": (WIN, "Windows, PyTorch for an NVIDIA card"),
        "mac": (MAC, "a Mac with Apple Silicon, macOS 13.3 and later"), "linux": (LINUX, "Linux, an NVIDIA card"),
        "art-windows-cpu": (WIN, "the Artist's Python on Windows, PyTorch for the processor"),
        "art-windows-cuda": (WIN, "the Artist's Python on Windows, PyTorch for an NVIDIA card"), "art-linux": (LINUX, "the Artist's Python on Linux")}
# not held to one version: YouTube shuts out an old yt-dlp within months, so its newest is the better one
FREE = {"yt-dlp", "yt-dlp-ejs"}
# held to a range: onnx-weekly's old builds are taken off PyPI after a while; the newest onnxruntime needs macOS 14, and 13 gets its last one for it
RANGE = {"onnx-weekly": lambda v, name: f">={v},<{v.split('.')[0]}.{int(v.split('.')[1]) + 1}", "onnxruntime": lambda v, name: f"<={v}" if name == "mac" else f"=={v}"}
PIP = {"linux": ("pip==26.3.1", "wheel==0.48.0"), "art-linux": ("pip==26.3.1", "wheel==0.48.0")}   # install-venv.sh renews them first


def uv():
    u = os.environ.get("UV") or setup_win.uv()
    if not u:
        sys.exit("no uv here: name it in UV")
    return u


def wanted(name):
    """the lines that system's installer asks for"""
    lab = ROOT / "lab"
    if name.startswith("art-"):
        return venvs_win.art_requirements(ROOT, "cpu" if name.endswith("cpu") else "cuda")
    more = (ROOT / "tools" / "downloader-requirements.txt").read_text(encoding="utf-8").splitlines()
    if name == "linux":
        sh = (lab / "install-venv.sh").read_text(encoding="utf-8")
        line = next(x for x in sh.splitlines() if "downloader-requirements.txt" in x and '"gguf==' in x)
        return (lab / "requirements.txt").read_text(encoding="utf-8").splitlines() + more + re.findall(r'"([A-Za-z0-9_.\-]+==[^"]+)"', line) + ["einops", "timm", "torchdiffeq"]
    was = setup_win.MAC, setup_win.ROOT
    with tempfile.TemporaryDirectory() as t:             # it writes its list into tmp/: not into this tree, nor over an install's own record
        Path(t, "lab").mkdir()
        shutil.copy(lab / "requirements.txt", Path(t, "lab"))
        setup_win.MAC, setup_win.ROOT = name == "mac", Path(t)
        try:
            return setup_win.requirements(name != "windows-cuda").read_text(encoding="utf-8").splitlines() + more
        finally:
            setup_win.MAC, setup_win.ROOT = was


def resolve(name, cons, macos="13.0"):
    """(the lines of what uv chooses, or None; what it said)"""
    with tempfile.TemporaryDirectory() as t:
        r, c, o = Path(t, "r.txt"), Path(t, "c.txt"), Path(t, "o.txt")
        r.write_text("\n".join(wanted(name)) + "\n", encoding="utf-8")
        c.write_text("\n".join(cons) + "\n", encoding="utf-8")
        for f in ("build.txt", "mac-without.txt"):       # beside them, and uv started there: it parts these paths at spaces (setup_win.listed)
            shutil.copy(DIR / f, t)
        p = subprocess.run([str(Path(uv()).resolve()) if os.sep in uv() else uv(), "pip", "compile", str(r), "-c", c.name, "-o", str(o), "--python-version", "3.12", "-b", "build.txt", "--python-platform", SETS[name][0],
                            "--index-strategy", "unsafe-best-match", "--no-header", "--no-annotate", "-q"] + (["--override", "mac-without.txt"] if name == "mac" else []), capture_output=True, text=True,
                           cwd=t, env=dict(os.environ, MACOSX_DEPLOYMENT_TARGET=macos))
        if p.returncode:
            return None, (p.stderr or p.stdout).strip()
        return [x.strip() for x in o.read_text(encoding="utf-8").splitlines() if x.strip() and not x.startswith(("-", "#"))], ""


def pins(path):
    """«name==version» lines of a freeze, or of uv's own «+ name==version»"""
    out = {}
    for x in Path(path).read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\s*(?:\+ )?([A-Za-z0-9][A-Za-z0-9_.\-]*)==([^\s;#]+)", x)
        if m:
            out[re.sub(r"[-_.]+", "-", m.group(1)).lower()] = m.group(2)
    return out


def lines_of(path):
    return [x for x in (y.split("#", 1)[0].strip() for y in Path(path).read_text(encoding="utf-8").splitlines()) if x]


def make(name, tried):
    f = DIR / f"{name}.txt"
    have = pins(tried or f)
    label = "" if name == "mac" else "+cpu" if name.endswith("cpu") else "+cu128"
    cons = []
    for n, v in sorted(have.items()):
        if n in FREE or n in ("pip", "wheel", "onnx-weekly") or (name == "mac" and n in ("onnxruntime", "audio-separator")):
            continue
        cons.append(f"{n}=={v.split('+')[0]}{label}" if n in ("torch", "torchaudio", "torchvision") else f"{n}=={v}")
    got, said = resolve(name, cons)
    if got is None:
        print(f"{name}: these versions do not go together:\n{said}")
        return 1
    if name == "mac":                                   # what a newer macOS takes beside: its onnxruntime is the range's top
        new, said = resolve(name, cons, "14.0")
        if new is None:
            print(f"{name}, macOS 14:\n{said}")
            return 1
        both = dict(x.split("==") for x in got)
        both["onnxruntime"] = dict(x.split("==") for x in new)["onnxruntime"]
        got = [f"{n}=={v}" for n, v in both.items()]
    out = [f"# {SETS[name][1]}: the exact versions this Studio was tried with (HERESY 3592).",
           "# A new install takes these and no newer ones, so a stranger's release breaks nobody's install.",
           "# Made by heresy/tools/constraints.py; what each package is for is said in the requirements beside this folder."]
    for x in sorted(got + list(PIP.get(name, ()))):
        n, v = x.split("==")
        if n in FREE:
            continue
        out.append(n + (RANGE[n](v, name) if n in RANGE else f"=={v}"))
    DIR.mkdir(exist_ok=True)
    f.write_text("\n".join(out) + "\n", encoding="utf-8")
    new = sorted(x for x in got if x.split("==")[0] not in have)
    print(f"{name}: {len(out) - 3} lines" + (f"; not in the versions tried: {', '.join(new)}" if new else ""))
    return 0


def withdrawn(sets):
    """what its own authors have taken back («yanked») among the versions held, and why: still installed, but not to be. PyPI is asked, a version once"""
    from concurrent.futures import ThreadPoolExecutor
    import json
    import urllib.request
    held = sorted({tuple(x.split("==")) for n in sets for x in lines_of(DIR / f"{n}.txt") if "==" in x and "+c" not in x and ";" not in x})

    def ask(x):
        try:
            with urllib.request.urlopen(f"https://pypi.org/pypi/{x[0]}/{x[1]}/json", timeout=60) as r:
                i = json.load(r)["info"]
            return f"{x[0]} {x[1]}: {i.get('yanked_reason') or 'no reason said'}" if i.get("yanked") else ""
        except (OSError, ValueError, KeyError) as e:
            return f"{x[0]} {x[1]}: PyPI does not say ({e})"
    with ThreadPoolExecutor(8) as pool:
        return [w for w in pool.map(ask, held) if w]


def check(names):
    bad = 0
    for w in withdrawn(names or SETS):
        print(f"WITHDRAWN by its authors, {w}")
        bad += 1
    for name in names or SETS:
        for macos in (("13.3", "14.0") if name == "mac" else ("13.3",)):
            got, said = resolve(name, lines_of(DIR / f"{name}.txt"), macos)
            print(f"{name}{', macOS ' + macos if name == 'mac' else ''}: " + (f"resolves, {len(got)} packages" if got else f"DOES NOT RESOLVE\n{said}"), flush=True)
            bad += got is None
    return 1 if bad else 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["check"] and all(x in SETS for x in a[1:]):
        sys.exit(check(a[1:]))
    if a[:1] == ["make"] and len(a) in (2, 4) and a[1] in SETS and a[2:3] in ([], ["--tried"]):
        sys.exit(make(a[1], a[3] if len(a) == 4 else None))
    print(__doc__)
    sys.exit(2)
