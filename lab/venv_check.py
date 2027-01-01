#!/usr/bin/env python3
"""HERESY 3021 (Viktor 26.11.2026: «Для Линукс, особенно при апгрейдах юзерских, если мы в requirements.txt добавили новые зависимости, у юзера может
упасть то или другое. Предлагаю сделать по примеру Комфи при старте Студии, Лабы и остального, делать быстрые тесты venv окружений и доустанавливать
запиненные версии, чтобы не ломалось как в комфи блоате»): a fast look at each of the Studio's Python environments at its first user's start, against
what its lock pins. Nothing from the network when all is in place: the environment's own Python lists what it has (importlib.metadata), well under a
second, and nothing is said. A pinned package missing or at another version: exactly those pins installed with that environment's own pip (uv where
the environment has no pip, as the Windows install makes them), with --no-deps (the lock names every package it needs, and nothing else comes in),
said in one line. Never an upgrade past a pin, never a package the lock does not name, never an uninstall. A failed install stops nothing: it is said,
with the command that makes the environment by hand.

The environments and their locks:
    .venv        lab/requirements-lock.txt (Linux: what lab/install-venv.sh made, pip freeze); on Windows and macOS the pins their own installer
                 takes (launcher/setup_win.py: lab/requirements.txt's pins as that machine's wheels, its EXTRA and UNIVERSR), never Linux's freeze
    .venv-art    lab/requirements-art-lock.txt (Linux); lab/requirements-art.txt's pins elsewhere (launcher/venvs_win.py art)
    (.venv-read, Higgs's, left with Higgs in HERESY 3094: no install makes it any more, so nothing pins it)
A version's local label (+cu128, +cpu) is the wheel's build, not its version: torch 2.11.0+cpu is torch 2.11.0; a missing one is installed with the
label the environment's torch already has (its index with it). An environment that is not there is not looked at (its own installer makes it).

HERESY 3021 (the review, 26.11.2026: the locks were older than the requirements, so matplotlib, c2pa-python and cryptography, omegaconf, rotary-embedding-torch
and opencv-python-headless, named in requirements.txt and requirements-art.txt and not in their locks, were never looked at, which is Viktor's very case;
and our machine's freeze put into a fresh Linux venv what nothing there needs, diffusers, httpx, click and leftover CUDA wheels): the requirements file is
what each environment is made from, so it says WHAT is looked at and its own pins come first; the lock gives the versions of the rest. Only what the
requirements name and what those need in turn (each installed package's own Requires-Dist, with the extras asked for, read by the environment's Python)
is looked at: a name the lock alone holds and nothing here needs is never installed. A name the requirements give with no pin and the lock does not hold
(matplotlib, cryptography) is looked for by presence; missing, it is installed as the requirements write it, with what it needs, under the pins as
constraints (pip -c: nothing named there moves off its pin). One check at a time an environment (a lock file in tmp/): the lab's look at its start and
start.sh's look at .venv, a few seconds apart under systemd, never install into one environment at once; the second waits and finds it in place.

HERESY 3179 (the 2.1.0 Windows soak, round 1, 02.12.2026: on a CPU VM the first start after the update hung 2 min 46 s with «starting the Studio» alone
on the tray's line while this check put onnxruntime-gpu, 187 MB of CUDA providers, into a .venv made for the processor): a Windows .venv made for
the processor (its torch a +cpu build) and a Mac look at audio-separator[cpu], as launcher/setup_win.py's requirements(cpu) installed it, so at
onnxruntime and never at onnxruntime-gpu (cpu_build()); and what takes time is said before it starts, not only after: a line before an install
(«putting back … as its lock pins»), and one when another check of the same environment holds it («waiting for …»), printed at once, so start.sh's
terminal, the lab's log and the Windows tray's line (the engine's last line, launcher/win's wait) say what the start waits for.

    python3 lab/venv_check.py [--only .venv,.venv-art] [--dry] [--json] [--root DIR]
Exit 0: all in place, or put right; 1: an install failed (said); 2: arguments it does not take."""
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(os.path.abspath(__file__)).parent.parent
NT = os.name == "nt"
MAC = sys.platform == "darwin"
INDEX = {"cu": "https://download.pytorch.org/whl/{0}", "cpu": "https://download.pytorch.org/whl/cpu"}
TORCHES = ("torch", "torchaudio", "torchvision")
LISTED = ("import importlib.metadata as m, json, re\n"
          "print(json.dumps({re.sub(r'[-_.]+', '-', d.metadata['Name'] or '').lower(): d.version for d in m.distributions() if d.metadata['Name']}))")
PIN = re.compile(r"^([A-Za-z0-9][A-Za-z0-9_.\-]*)(\[[^\]]*\])?\s*==\s*([^\s;#]+)")
NAME = re.compile(r"^([A-Za-z0-9][A-Za-z0-9_.\-]*)(?:\[([^\]]*)\])?\s*([^;#]*)")
# HERESY 3021 (the review): what the requirements name and what those need in turn, read by the environment's own Python from each installed package's
# Requires-Dist (its markers and the extras asked for evaluated by packaging, pip's own copy where the environment has none); {have, need}
CLOSURE = ("import importlib.metadata as m, json, re, sys\n"
           "n = lambda s: re.sub(r'[-_.]+', '-', s).lower()\n"
           "try:\n from packaging.requirements import Requirement\n"
           "except Exception:\n try:\n  from pip._vendor.packaging.requirements import Requirement\n except Exception:\n  Requirement = None\n"
           "dists = {}\n"
           "for d in m.distributions():\n nm = d.metadata['Name']\n if nm: dists.setdefault(n(nm), d)\n"
           "need, todo = {}, [(n(a), set(e)) for a, e in json.loads(sys.argv[1])]\n"
           "while todo:\n"
           " name, ex = todo.pop()\n old = need.get(name)\n"
           " if old is not None and ex <= old: continue\n"
           " need[name] = (old or set()) | ex\n d = dists.get(name)\n"
           " if d is None: continue\n"
           " for line in d.requires or []:\n"
           "  if Requirement is None:\n"
           "   mm = re.match(r'\\s*([A-Za-z0-9][A-Za-z0-9._-]*)', line)\n"
           "   if mm and 'extra' not in line: todo.append((n(mm.group(1)), set()))\n"
           "   continue\n"
           "  try: r = Requirement(line)\n"
           "  except Exception: continue\n"
           "  if r.marker is not None and not any(r.marker.evaluate({'extra': e}) for e in (need[name] or {''})): continue\n"
           "  todo.append((n(r.name), set(r.extras)))\n"
           "import csv, os\n"
           "broken = {}\n"
           "for name in need:\n"
           " d = dists.get(name)\n"
           " if d is None: continue\n"
           " try: rec = d.read_text('RECORD') or ''\n"
           " except Exception: continue\n"
           " tops = {}\n"
           " for row in csv.reader(rec.splitlines()):\n"
           "  f = row[0] if row else ''\n"
           "  top = f.split('/', 1)[0]\n"
           "  if not f or f.startswith('..') or top.endswith(('.dist-info', '.data', '.egg-info')) or '__pycache__' in f or f.endswith('.pyc'): continue\n"
           "  if top not in tops or f == top + '/__init__.py': tops[top] = f\n"
           " if any(not os.path.exists(d.locate_file(f)) for f in tops.values()): broken[name] = d.version\n"
           "print(json.dumps({'have': {k: d.version for k, d in dists.items()}, 'need': sorted(need), 'broken': broken}))")
EDITABLE = ("universr",)                                 # an -e line of install-venv.sh: put back by hand, never by name


def norm(name):
    return re.sub(r"[-_.]+", "-", name).lower()


def split_local(v):
    base, _, local = v.partition("+")
    return base, local


def read_pins(path):
    """[(name, version)] of a requirements or lock file's «name==version» lines (extras dropped, «-e», indexes and unpinned names left out)."""
    out = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        m = PIN.match(line.split("#", 1)[0].strip())
        if m:
            out.append((norm(m.group(1)), m.group(3)))
    return out


def read_names(path):
    """[(name, extras, spec)] of every requirement a requirements file names (pinned or not; «-e», indexes and comments left out): what is looked at."""
    out = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip()
        if not line or line.startswith("-"):
            continue
        m = NAME.match(line)
        if m:
            out.append((norm(m.group(1)), sorted(x.strip() for x in (m.group(2) or "").split(",") if x.strip()), line))
    return out


def cpu_build(root=ROOT, nt=NT, mac=MAC):
    """HERESY 3179 (the 2.1.0 Windows soak: a CPU VM's update installed onnxruntime-gpu, 187 MB of CUDA providers, over the CPU onnxruntime): whether
    the Windows or macOS .venv was made for the processor, as launcher/setup_win.py's requirements(cpu) made it (audio-separator[cpu], not [gpu]):
    a Mac always (setup_win swaps it there whatever the card); on Windows its torch a processor build (torch-2.11.0+cpu.dist-info, --cpu and
    --torch-cpu alike), read from the folder's name, no Python started. Linux keeps lab/requirements.txt as written (install-venv.sh has no CPU make)."""
    if mac:
        return True
    if not nt:
        return False
    torches = [d.name for d in Path(root, ".venv", "Lib", "site-packages").glob("torch-*.dist-info")]
    if torches:
        return any("+cpu" in n for n in torches)
    return install_label(root, nt=nt) == "cpu"            # HERESY 3303: no torch yet: what the install itself chose


def smi_path():
    """an NVIDIA driver's nvidia-smi on this machine (on Windows where the driver puts it, System32, else the PATH's), or None"""
    if NT:
        p = Path(os.environ.get("SystemRoot") or r"C:\Windows", "System32", "nvidia-smi.exe")
        if p.is_file():
            return str(p)
    return shutil.which("nvidia-smi")


def cuda_card(timeout=30):
    """HERESY 3351: whether nvidia-smi names an NVIDIA card of compute 7.5 or newer, the oldest PyTorch's CUDA 12.8 wheels run on (install.ps1's rule,
    and launcher/venvs_win.py's device()). Only its lines that are a compute capability count: an nvidia-smi that fails (a driver left after its card
    went, a card switched off), one whose driver cannot say a compute capability, or a warning line names no card. (Before 3351 an nvidia-smi merely
    being here meant CUDA.)"""
    s = smi_path()
    if not s:
        return False
    try:
        r = subprocess.run([s, "--query-gpu=compute_cap", "--format=csv,noheader"], capture_output=True, text=True, timeout=timeout,
                           encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError):
        return False
    return any(float(c) >= 7.5 for c in re.findall(r"(?m)^[ \t]*(\d+\.\d+)[ \t]*$", r.stdout or ""))


def install_label(root=ROOT, nt=None, smi=None):
    """HERESY 3303 (the 2.1.2 Windows VM round 3, 07.12.2026: an install stopped by a slow line before its packages left a .venv with pip alone; the
    tray's Open started the lab, and this check put back torch 2.11.0+cu128, torchaudio and torchvision from PyTorch's CUDA index on a VM with no
    NVIDIA card, because a torch that is missing has no label of its own and the lock's +cu128 was taken): the label the Windows install itself chose
    for the torch family, by its own record: launcher/setup_win.py writes tmp/requirements-win-cpu.txt for --cpu and --torch-cpu and
    tmp/requirements-win.txt for CUDA 12.8 (the newer of the two when both are there, a machine whose card came or went); with neither, CUDA only where
    nvidia-smi names a card of compute 7.5 or newer (cuda_card, HERESY 3351; SMI says it instead when given), as install.ps1 decides. "cpu", or "" for
    the lock's own label (+cu128). Never asked off Windows."""
    nt = NT if nt is None else nt
    if not nt:
        return ""
    rec = []
    for cpu, name in ((True, "requirements-win-cpu.txt"), (False, "requirements-win.txt")):
        p = Path(root, "tmp", name)
        try:
            rec.append((p.stat().st_mtime, cpu))
        except OSError:
            pass
    if rec:
        return "cpu" if max(rec)[1] else ""
    return "" if (cuda_card() if smi is None else smi) else "cpu"


def torch_label(have, root=ROOT, nt=None, mac=None):
    """HERESY 3303: the local label a torch-family pin is installed with: the torch here's own (+cu128, +cpu); with no torch here, on Windows, what
    the install itself chose (install_label), never the lock's label for a torch that is merely missing. "" means the lock's own."""
    label = split_local(have.get("torch", ""))[1]
    nt, mac = NT if nt is None else nt, MAC if mac is None else mac
    if label or have.get("torch") or mac or not nt:
        return label
    return install_label(root, nt=nt)


def roots_of(root=ROOT, nt=NT, mac=MAC):
    """HERESY 3021 (the review): {env dir: [(name, extras, spec)]}, what each environment is made from and so what is looked at: .venv
    lab/requirements.txt and what install-venv.sh adds beside it (tools/downloader-requirements.txt, gguf, mir_eval, pretty_midi, UniverSR; on Windows and
    macOS setup_win's EXTRA and UNIVERSR); .venv-art lab/requirements-art.txt."""
    root, lab, out = Path(root), Path(root) / "lab", {}
    if (lab / "requirements.txt").is_file():
        base = read_names(lab / "requirements.txt")
        if nt or mac:
            sys.path.insert(0, str(root / "launcher"))
            try:
                import setup_win
                extra = list(setup_win.EXTRA) + list(setup_win.UNIVERSR)
            except Exception:
                extra = []
            base += [(norm(NAME.match(x).group(1)), [], x) for x in extra if NAME.match(x)]
            if mac:                                        # HERESY 3592: the Mac's own audio-separator (setup_win.MAC_SEPARATOR)
                base = [(n, e, mac_separator() or sp) if n == "audio-separator" else (n, e, sp) for n, e, sp in base]
            if cpu_build(root, nt, mac):                   # HERESY 3179: setup_win's own swap, audio-separator[cpu]: onnxruntime, never onnxruntime-gpu
                base = [(n, sorted("cpu" if x == "gpu" else x for x in e) if n == "audio-separator" else e,
                         sp.replace("audio-separator[gpu]", "audio-separator[cpu]")) for n, e, sp in base]
        else:
            dl = root / "tools" / "downloader-requirements.txt"
            base += (read_names(dl) if dl.is_file() else []) + [("gguf", [], "gguf"), ("mir-eval", [], "mir_eval"), ("pretty-midi", [], "pretty_midi"),
                                                                 ("universr", [], "universr")]
        out[".venv"] = base
    if (lab / "requirements-art.txt").is_file():
        out[".venv-art"] = read_names(lab / "requirements-art.txt")
    return out


def mac_separator():
    """HERESY 3592: the audio-separator a Mac with Apple Silicon gets, as setup_win.py writes it («audio-separator[cpu]==…»); "" when it cannot say"""
    try:
        import setup_win
        return setup_win.MAC_SEPARATOR
    except Exception:  # noqa: BLE001 - an older setup_win.py: the requirements' own
        return ""


def tried(env, root=ROOT, label="", nt=NT, mac=MAC):
    """HERESY 3592: [(name, line)] of the versions this Studio was tried with on this system (lab/constraints/, what its installers hold to), for a
    package that is installed by name here: without them it took whatever was the newest that day. [] in a folder without the file"""
    dev = "cpu" if label == "cpu" else "cuda"
    if env == ".venv-art":
        name = f"art-windows-{dev}" if nt else "" if mac else "art-linux"
    else:
        name = "mac" if mac else f"windows-{dev}" if nt else "linux"
    try:
        text = (Path(root) / "lab" / "constraints" / f"{name}.txt").read_text(encoding="utf-8")
    except OSError:
        return []
    return [(norm(NAME.match(x).group(1)), x) for x in (y.split("#", 1)[0].strip() for y in text.splitlines()) if x]


def shell_pins(path, names):
    """{VAR: value} of a shell script's VAR=value assignments (TORCH=2.11.0; TRANSFORMERS=5.19.0)."""
    text = Path(path).read_text(encoding="utf-8")
    return {n: m.group(1) for n in names for m in [re.search(r"(?:^|[;\s])" + n + r"=\"?([0-9][^\s;\"]*)", text, re.M)] if m}


def locks(root=ROOT, nt=NT, mac=MAC):
    """{env dir: [(name, version)]}: each environment's pins on this system (see the module's words)."""
    root = Path(root)
    out = {}
    lab = root / "lab"
    if nt or mac:
        sys.path.insert(0, str(root / "launcher"))
        try:
            import setup_win                                 # its own lists, so the check never asks for what its installer did not put in
            extra = list(setup_win.EXTRA) + list(setup_win.UNIVERSR)
        except Exception:
            extra = []
        base = [(n, re.sub(r"\+cu\d+", "", v) if mac else v) for n, v in read_pins(lab / "requirements.txt")]
        if mac and mac_separator():                          # HERESY 3592
            base = [(n, mac_separator().split("==")[1] if n == "audio-separator" else v) for n, v in base]
        out[".venv"] = base + [(norm(s.split("==")[0]), s.split("==")[1]) for s in extra if "==" in s]
        if (lab / "requirements-art.txt").is_file():
            out[".venv-art"] = read_pins(lab / "requirements-art.txt")
    else:
        # HERESY 3021 (the review): the requirements' own pins first (what install-venv.sh installs), the lock's for the rest
        for env, req, lck in ((".venv", "requirements.txt", "requirements-lock.txt"), (".venv-art", "requirements-art.txt", "requirements-art-lock.txt")):
            if (lab / lck).is_file() or (lab / req).is_file():
                mine = read_pins(lab / req) if (lab / req).is_file() else []
                held = {n for n, _v in mine}
                out[env] = mine + [(n, v) for n, v in (read_pins(lab / lck) if (lab / lck).is_file() else []) if n not in held]
    return out


def python_of(env, root=ROOT, nt=NT):
    # the environment's Python as winx.venv_python names it (Scripts\\python.exe on Windows); nt given, so the checks can ask either
    return Path(root, env).joinpath(*(("Scripts", "python.exe") if nt else ("bin", "python")))


def installed(py, timeout=60):
    """{name: version} the environment's own Python lists, or None when it cannot be asked (said by the caller)."""
    try:
        p = subprocess.run([str(py), "-I", "-c", LISTED], capture_output=True, text=True, timeout=timeout, encoding="utf-8", errors="replace",
                           stdin=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError):
        return None
    try:
        return json.loads((p.stdout or "").strip().splitlines()[-1]) if p.returncode == 0 else None
    except (ValueError, IndexError):
        return None


def closure(py, roots, timeout=60):
    """HERESY 3021 (the review): ({name: version} installed, {names looked at}, {name: version} broken) by the environment's own Python, or
    (None, None, {}) when it cannot say. HERESY 3203: broken, a package looked at whose metadata is here and whose own files are not (each top-level
    folder's __init__.py or first file its RECORD lists, one look a folder, nothing imported)."""
    try:
        p = subprocess.run([str(py), "-I", "-c", CLOSURE, json.dumps([[n, list(e)] for n, e, _s in roots])], capture_output=True, text=True,
                           timeout=timeout, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL)
        r = json.loads((p.stdout or "").strip().splitlines()[-1]) if p.returncode == 0 else None
    except (OSError, subprocess.SubprocessError, ValueError, IndexError):
        r = None
    return (r["have"], set(r["need"]), r.get("broken") or {}) if r else (None, None, {})


def wrong(pins, have, label=None):
    """[(name, pinned, here or None)] of the pins not in place: missing, or another base version (a local label alone is no difference). Beside a torch
    built for the processor (+cpu), NVIDIA's CUDA wheels and triton a CUDA lock names are not wanted, and not asked for. HERESY 3303: label, when
    given, is the torch family's (torch_label: a missing torch on a processor's install is «cpu» too)."""
    torch_local = split_local(have.get("torch", ""))[1] if label is None else label
    out = []
    for name, ver in pins:
        if torch_local == "cpu" and (name.startswith("nvidia-") or name == "triton"):
            continue
        here = have.get(name)
        if here and ".dev" in ver:                      # HERESY 3592: a build of the day (onnx-weekly): old ones are taken off PyPI, so any that is here will do
            continue
        if here is None or split_local(here)[0] != split_local(ver)[0]:
            out.append((name, ver, here))
    return out


def install_cmd(py, items, have, root=ROOT, force=False, label=None):
    """The command that installs exactly these pins into that environment: its pip (uv where it has none), --no-deps; a torch-family pin with the
    label of the torch already there (its index), else its own. HERESY 3203: force, --force-reinstall (uv's --reinstall), for a package whose
    metadata says it is in place and whose files are gone: a plain install would answer «already satisfied» and put nothing back. HERESY 3303:
    label, when given, is torch_label's (with no torch here, what the Windows install chose), else the torch here's own."""
    label = split_local(have.get("torch", ""))[1] if label is None else label
    specs, index = [], None
    for name, ver, _here in items:
        base, local = split_local(ver)
        if name in TORCHES or local:
            local = label or local
        if local:
            index = INDEX["cpu"] if local == "cpu" else INDEX["cu"].format(local) if re.fullmatch(r"cu\d+", local) else index
        specs.append(f"{name}=={base}+{local}" if local else f"{name}=={base}")
    has_pip = (Path(py).parent / ("pip.exe" if NT else "pip")).exists() or (Path(py).parent / "pip3").exists()
    if has_pip:
        cmd = [str(py), "-m", "pip", "install", "--no-deps", "--disable-pip-version-check", "-q"] + (["--force-reinstall"] if force else [])
    else:
        uv = next((str(c) for c in (Path(root) / "tmp" / "uv" / "uv.exe", Path(root) / "tmp" / "uv" / "uv") if c.is_file()), None) or shutil.which("uv")
        if not uv:
            return None
        cmd = [uv, "pip", "install", "--python", str(py), "--no-deps", "-q"] + (["--reinstall"] if force else [])
    if index:
        cmd += ["--extra-index-url", index]
    return cmd + specs


def missing_cmd(py, specs, pins, have, root=ROOT, label=None, held=True):
    """HERESY 3021 (the review): the command that installs names the requirements give with no pin (and what they need), every pin here held as a
    constraint (pip -c), so nothing the lock or the requirements pin moves off it; None with no pip and no uv. (cmd, constraints file). HERESY 3303:
    label as install_cmd's."""
    label = split_local(have.get("torch", ""))[1] if label is None else label
    lines, index = [], None
    for name, ver in pins:
        if label == "cpu" and (name.startswith("nvidia-") or name == "triton"):
            continue
        base, local = split_local(ver)
        if name in TORCHES or local:
            local = label or local
        if local:
            index = INDEX["cpu"] if local == "cpu" else INDEX["cu"].format(local) if re.fullmatch(r"cu\d+", local) else index
        lines.append(f"{name}=={base}+{local}" if local else f"{name}=={base}")
    if held:                                            # HERESY 3592: and the versions tried, for what no pin here names
        mine = {n for n, _v in pins}
        lines += [x for n, x in tried(Path(py).parent.parent.name, root, label) if n not in mine]
    cons = Path(root) / "tmp" / "venv-check-constraints.txt"
    cons.parent.mkdir(parents=True, exist_ok=True)
    cons.write_text("\n".join(lines) + "\n", encoding="utf-8")
    has_pip = (Path(py).parent / ("pip.exe" if NT else "pip")).exists() or (Path(py).parent / "pip3").exists()
    if has_pip:
        cmd = [str(py), "-m", "pip", "install", "--disable-pip-version-check", "-q", "-c", str(cons)]
    else:
        uv = next((str(c) for c in (Path(root) / "tmp" / "uv" / "uv.exe", Path(root) / "tmp" / "uv" / "uv") if c.is_file()), None) or shutil.which("uv")
        if not uv:
            return None, cons
        cmd = [uv, "pip", "install", "--python", str(py), "-q", "-c", "tmp/" + cons.name]   # HERESY 3592: uv parts a path at its spaces, so from the Studio's folder (_run's cwd)
    if index:
        cmd += ["--extra-index-url", index]
    return cmd + list(specs), cons


class _Lock:
    """HERESY 3021 (the review): one check at a time an environment, across processes (the lab's thread and start.sh): an exclusive lock on
    tmp/venv-check<env>.lock, waited for (the other one may be installing); none where the system has no way to lock a file."""

    def __init__(self, root, env, waiting=None):
        self.path, self.f, self.waiting = Path(root) / "tmp" / f"venv-check{env}.lock", None, waiting   # HERESY 3179: said once, before a wait

    def __enter__(self):
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.f = open(self.path, "a+b")
            if NT:
                import msvcrt
                self.f.seek(0)
                try:
                    msvcrt.locking(self.f.fileno(), msvcrt.LK_NBLCK, 1)
                except OSError:                  # HERESY 3179: another check holds it: said, then waited for
                    self._said()
                    while True:
                        try:
                            msvcrt.locking(self.f.fileno(), msvcrt.LK_LOCK, 1)
                            break
                        except OSError:          # LK_LOCK gives up after ten seconds: asked again
                            continue
            else:
                import fcntl
                try:
                    fcntl.flock(self.f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError:          # HERESY 3179: another check holds it: said, then waited for
                    self._said()
                    fcntl.flock(self.f.fileno(), fcntl.LOCK_EX)
        except (OSError, ImportError):
            pass
        return self

    def _said(self):
        if self.waiting:
            try:
                self.waiting()
            except Exception:  # noqa: BLE001 - a word that could not be said stops no check
                pass

    def __exit__(self, *exc):
        try:
            if self.f:
                if NT:
                    import msvcrt
                    self.f.seek(0)
                    msvcrt.locking(self.f.fileno(), msvcrt.LK_UNLCK, 1)
                self.f.close()                  # flock goes with the file
        except (OSError, ImportError):
            pass
        return False


def by_hand(env):
    if NT:
        return "python launcher/venvs_win.py art" if env == ".venv-art" else ".venv\\Scripts\\python launcher\\setup_win.py"
    return "bash lab/install-venv.sh --art" if env == ".venv-art" else "bash lab/install-venv.sh"


def kept_out(py):
    """HERESY 3558 (issue #58, 28.12.2026: in the AppImage pip found the image closed to writing and put torch, audio-separator and others, with --no-deps,
    into ~/.local/lib/python3.12/site-packages, the user's own; the look, which reads with -I, never saw them and asked again at each start, and the
    stems found an audio-separator without librosa): whether this environment is not ours to change. "image": the AppImage, whose packages are what its
    builder chose (no PyTorch); "closed": its site-packages takes no file; "" when it can be put right."""
    if os.environ.get("RUACH_LAUNCHER") == "appimage":
        return "image"
    env = Path(py).parent.parent
    for d in ([env / "Lib" / "site-packages"] if NT else sorted(env.glob("lib/python3*/site-packages"))):
        if d.is_dir() and not os.access(d, os.W_OK):
            return "closed"
    return ""


def check(env, pins, root=ROOT, dry=False, run=subprocess.run, roots=None, say=None):
    """One environment: {env, ok, wrong: [...], installed: [...], said, took}; said "" when all was in place. HERESY 3021 (the review): roots, what the
    environment is made from (roots_of): only those and what they need are looked at, a name with no pin by presence; one check at a time an environment.
    HERESY 3179: say(line), when given, hears what takes time before it starts (an install, a wait for the other check); its lines begin with env."""
    py = python_of(env, root)
    if not py.is_file():
        return {"env": env, "ok": True, "wrong": [], "installed": [], "said": "", "took": 0.0, "absent": True}
    shut = kept_out(py)                                 # HERESY 3558
    if shut == "image":
        return {"env": env, "ok": True, "wrong": [], "installed": [], "said": "", "took": 0.0, "image": True}
    if shut and not dry:                                # looked at and said, nothing installed: pip would put it into the user's own folder
        r = _check(env, py, pins, root, True, run, roots, say)
        if r["said"]:
            r["said"] += "; this environment takes no files (whose is it?), so nothing was installed"
        return r
    waiting = (lambda: say(f"{env}: waiting for its other check (the lab's or the start's), which may be putting packages back")) if say else None
    with _Lock(root, env, waiting):                     # the other checker may be installing: waited for, then looked at afresh
        r = _check(env, py, pins, root, dry, run, roots, say)
        if r["installed"] and roots:                    # what came in may need what was not here: looked at once more
            r2 = _check(env, py, pins, root, dry, run, roots, say)
            if r2["said"]:
                r.update(ok=r2["ok"], installed=r["installed"] + r2["installed"], said=r["said"] + "; then " + r2["said"].split(": ", 1)[-1],
                         took=round(r["took"] + r2["took"], 3))
        return r


# HERESY 3300 (the 2.1.2 Windows VM round 3: on a line of 50-80 KB/s uv gave up on PyTorch's index after its 30 s): a slow line's patience for
# the pip or uv that puts packages back, as the installers have it (launcher/setup_win.py NET): 300 s for a read (pip's own 15, uv's 30) and
# five retries; what the user set stays. HERESY 3350 (issue #31): uv four downloads at a time, as setup_win.NET
NET = {"PYTHONNOUSERSITE": "1", "PIP_DEFAULT_TIMEOUT": "300", "PIP_RETRIES": "5", "UV_HTTP_TIMEOUT": "300", "UV_HTTP_RETRIES": "5", "UV_CONCURRENT_DOWNLOADS": "4"}


def net_env(base=None):
    env = dict(os.environ if base is None else base)
    for k, v in NET.items():
        env.setdefault(k, v)
    return env


def _run(run, cmd, cwd=None):
    try:
        p = run(cmd, capture_output=True, text=True, timeout=3600, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, env=net_env(), cwd=cwd)
        return p.returncode, (p.stderr or "").strip().splitlines()
    except (OSError, subprocess.SubprocessError) as e:
        return -1, [str(e)]


def _check(env, py, pins, root, dry, run, roots, say=None):
    t0 = time.time()
    out = {"env": env, "ok": True, "wrong": [], "installed": [], "said": "", "took": 0.0}
    if roots:
        have, need, broken = closure(py, roots)
    else:
        have, need, broken = installed(py), None, {}
    if have is None:
        out.update(ok=False, said=f"{env}: its Python did not answer with its packages; to make it again: {by_hand(env)}")
        return out
    looked = [(n, v) for n, v in pins if need is None or n in need]
    label = torch_label(have, root)                     # HERESY 3303: a missing torch takes the install's own choice, never the lock's +cu128
    bad = wrong(looked, have, label)
    pinned = {n for n, _v in pins}
    # HERESY 3203 (the 2.1.0 Windows soak, round 7: «pip uninstall -y onnxruntime-gpu» took the onnxruntime/ folder both wheels share and left
    # onnxruntime's metadata; the metadata alone was read, so nothing was said and «import onnxruntime» failed): a package at its pin (or, unpinned,
    # at what it says it is) whose files are gone is installed again over itself, --force-reinstall --no-deps
    held = dict(looked)
    shed = [(n, held.get(n) or v, v) for n, v in sorted(broken.items()) if n not in {b[0] for b in bad} and n not in EDITABLE]
    spec = {n: sp for n, _e, sp in roots or []}
    gone = sorted(n for n in (need or ()) if n not in have and n not in pinned)   # named with no pin, or needed by one, and not here
    if MAC:                                             # HERESY 3592: what a Mac goes without (lab/constraints/mac-without.txt)
        gone = [n for n in gone if n != "diffq"]
    by_name = [n for n in gone if n not in EDITABLE]
    out["wrong"] = [{"name": n, "pinned": v, "here": h} for n, v, h in bad] + [{"name": n, "pinned": "", "here": None} for n in gone]
    out["wrong"] += [{"name": n, "pinned": v, "here": h, "files": "gone"} for n, v, h in shed]
    if not bad and not gone and not shed:
        out["took"] = round(time.time() - t0, 3)
        return out
    what = ", ".join([f"{n} {v}" + (f" (was {h})" if h else " (missing)") for n, v, h in bad] + [f"{n} (missing)" for n in by_name] +
                     [f"{n} {v} (its files gone, its metadata left)" for n, v, _h in shed])
    hand = [n for n in gone if n in EDITABLE]
    cmd = install_cmd(py, bad, have, root, label=label) if bad else []
    mcmd = missing_cmd(py, [spec.get(n) or n for n in by_name], pins, have, root, label=label)[0] if by_name else []
    fcmd = install_cmd(py, shed, have, root, force=True, label=label) if shed else []
    if dry:
        out.update(ok=False, said=f"{env}: not as its lock pins: {what}" + (f"; {', '.join(hand)} missing: {by_hand(env)}" if hand else ""),
                   command=cmd, missing_command=mcmd, reinstall_command=fcmd)
    elif cmd is None or mcmd is None or fcmd is None:
        out.update(ok=False, said=f"{env}: not as its lock pins ({what}), and it has no pip and no uv: {by_hand(env)} makes it")
    else:
        n = len(bad) + len(by_name) + len(shed)
        if say and n:                                   # HERESY 3179: said before it starts, so a long install is never a silent start
            say(f"{env}: putting back {n} package{'s' if n != 1 else ''} as its lock pins (a large one takes minutes): {what}")
        rc, err = _run(run, cmd, str(root)) if cmd else (0, [])
        if rc == 0 and mcmd:
            rc, err = _run(run, mcmd, str(root))
            if rc > 0 and tried(env, root, label):          # HERESY 3592: a tried version may be gone from the server: once by the pins alone
                rc, err = _run(run, missing_cmd(py, [spec.get(n) or n for n in by_name], pins, have, root, label=label, held=False)[0], str(root))
        if rc == 0 and fcmd:
            rc, err = _run(run, fcmd, str(root))
        if rc == 0 and what:
            out.update(installed=[f"{n}=={v}" for n, v, _h in bad] + by_name + [f"{n}=={v}" for n, v, _h in shed],
                       said=f"{env}: put back as its lock pins: {what}")
        elif rc:
            out.update(ok=False, said=f"{env}: the pinned {what} did not install ({(err or ['no word'])[-1][-300:]}); nothing else changed. "
                                      f"By hand: {by_hand(env)}")
        if hand:
            out.update(ok=False, said=(out["said"] + "; " if out["said"] else f"{env}: ") + f"{', '.join(hand)} missing (an editable install): {by_hand(env)}")
    out["took"] = round(time.time() - t0, 3)
    return out


def main(argv):
    import argparse
    ap = argparse.ArgumentParser(description="the Studio's Python environments against their locks")
    ap.add_argument("--only", default="", help="the environments to look at, by folder (.venv,.venv-art); all of them by default")
    ap.add_argument("--dry", action="store_true", help="say what is not in place, install nothing")
    ap.add_argument("--json", action="store_true", help="the result as JSON on one line")
    ap.add_argument("--root", default=str(ROOT))
    try:
        a = ap.parse_args(argv)
    except SystemExit:
        return 2
    root = Path(a.root)
    want = [x.strip() for x in a.only.split(",") if x.strip()]
    roots = roots_of(root)                              # HERESY 3021 (the review): what each is made from, and so what is looked at
    say = None if a.json else (lambda s: print("venv check · " + s, flush=True))   # HERESY 3179: what takes time, said before it starts
    rs = [check(env, pins, root, a.dry, roots=roots.get(env), say=say) for env, pins in locks(root).items() if not want or env in want]
    if a.json:
        print(json.dumps(rs, ensure_ascii=False))
    else:
        for r in rs:
            if r["said"]:
                print("venv check · " + r["said"], flush=True)
    return 0 if all(r["ok"] for r in rs) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
