#!/usr/bin/env python3
"""HERESY 3109 (issue #19, an AMD card on Windows that got only CUDA or the processor; Viktor 28.11.2026: «Можем как бета поддержку
закоммитить в main и пусть чел потестит для следующего среза»): which engine the Studio starts. One decision for start.sh (Linux) and
launcher/start.py (Windows, macOS), so the two never pick differently.

  the kinds    cuda (NVIDIA), sycl (an Intel Arc on Linux, beta since 1656), vulkan (AMD and any other Vulkan GPU, beta since 3109), cpu
  the choice   YUE2_ENGINE, else user/gpus.json's «engine» (Engine → GPUs → Compute engine), else auto. A kind chosen but not built here
               falls back to auto, said in the log
  auto         an Intel card given the Studio in Engine → GPUs (Linux) → sycl; an NVIDIA card that answers → cuda; a SYCL engine alone
               (Linux, 1656) → sycl; then, before the processor, the Vulkan engine when its own look at the GPUs finds one (said in the
               log as a beta); then cpu (the Windows package's engine\\cpu), else whatever engine is here, which runs on the processor
               itself when it finds no device of its kind
  the probe    the Vulkan engine run with --device RuachProbe: it lists its devices and exits before loading anything. ggml leaves a
               Vulkan device of the CPU type out (Mesa's lavapipe), so only a real GPU answers; a driver that crashes on its first
               call answers nothing, and auto goes on to the processor instead of starting the Studio on it
  AMD's new    HERESY 3540 (Viktor 26.12.2026: «Внедряй все заплаты по AMD, и предусмотри экспериментальный переключатель в движке»): what
  paths        changes an AMD card's speed or its bits in the Vulkan engine (3525, 3526, 3528) is off unless YUE2_AMD_NEW=1, else
               user/gpus.json's «amd_new» (Engine → GPUs → «AMD: new paths»); the starts hand it to the Vulkan engine as YUE2_AMD_NEW

    python lab/engine_kind.py --root ROOT [--arc-pick] [--package]
        one line, its fields split by the unit separator (\x1f, so an empty one stays a field for bash's read): kind, engine binary,
        GGML_BACKEND to set (CPU for cpu, else empty), the Vulkan GPU it found, what to say
    python lab/engine_kind.py --root ROOT --amd
        1 or 0: AMD's new paths, for start.sh's Vulkan engine (asked apart, so a start.sh or a lab older than the other reads its line as before)
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

KINDS = ("cuda", "sycl", "vulkan", "cpu")
NAMES = {"cuda": "CUDA", "sycl": "SYCL (Intel Arc, beta)", "vulkan": "Vulkan (beta)", "cpu": "the processor"}
HOW = {"cuda": "./build.sh --server", "sycl": "./build.sh --sycl", "vulkan": "./build.sh --vulkan", "cpu": "an engine of any kind"}
PROBE_DEVICE = "RuachProbe"
EXE = ".exe" if os.name == "nt" else ""
SEP = "\x1f"


def wanted(root, env=None):
    """YUE2_ENGINE, else user/gpus.json's «engine», else auto; anything else is auto."""
    env = os.environ if env is None else env
    w = str(env.get("YUE2_ENGINE") or "").strip().lower()
    if not w:
        try:
            w = str(json.loads((Path(root) / "user" / "gpus.json").read_text(encoding="utf-8")).get("engine") or "").strip().lower()
        except (OSError, ValueError, AttributeError):
            w = ""
    return w if w in KINDS else "auto"


def amd_new(root, env=None):
    """HERESY 3540: AMD's new paths in the Vulkan engine, on or off: YUE2_AMD_NEW where it says 1 or 0, else user/gpus.json's «amd_new», else off
    (only true turns it on: anything else in a file written by hand is off)."""
    env = os.environ if env is None else env
    e = str(env.get("YUE2_AMD_NEW") or "").strip()
    if e in ("0", "1"):
        return e == "1"
    try:
        return json.loads((Path(root) / "user" / "gpus.json").read_text(encoding="utf-8")).get("amd_new") is True
    except (OSError, ValueError, AttributeError):
        return False


def binaries(root, package=False):
    """{kind: path} of the engines present. Built here (start.sh): build/build (CUDA, which also runs on the processor), build/build-sycl,
    build/build-vulkan. The Windows package (launcher/start.py): engine/cuda, engine/vulkan, engine/cpu."""
    root = Path(root)
    if package:
        places = {k: root / "engine" / k / f"yue-server{EXE}" for k in ("cuda", "vulkan", "cpu")}
    else:
        places = {"cuda": root / "build" / "build" / "yue-server", "sycl": root / "build" / "build-sycl" / "yue-server",
                  "vulkan": root / "build" / "build-vulkan" / "yue-server"}
    return {k: p for k, p in places.items() if p.is_file()}


def probe_vulkan(exe, env=None, timeout=60):
    """The Vulkan GPUs the engine sees: a list of their descriptions (empty: none), or None when the look itself failed (a crash, a hang,
    an engine that printed no device list). YUE2_GGML_DEBUG=1 for the look alone: ggml says each device's line (its name, fp16, matrix
    cores) only at its debug level, which the engine keeps silent otherwise (2450)."""
    e = dict(os.environ if env is None else env)
    e["YUE2_GGML_DEBUG"] = "1"
    try:
        r = subprocess.run([str(exe), "--model", "probe", "--vae", "probe", "--device", PROBE_DEVICE], capture_output=True, text=True,
                           timeout=timeout, env=e, encoding="utf-8", errors="replace", creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except (OSError, subprocess.SubprocessError):
        return None
    return parse_probe((r.stdout or "") + (r.stderr or ""))


def parse_probe(text):
    """From the probe's output: the Vulkan devices by ggml's line for each (ggml_vulkan: 0 = AMD Radeon … | uma: 0 | fp16: 1 … | matrix
    cores: …), by name when it printed none; None when there is no device list at all."""
    avail = re.findall(r"Available:([^\n]*)", text)
    if not avail:
        return None
    names = [n for n in avail[-1].split() if n.startswith("Vulkan")]
    descs = [m.strip() for m in re.findall(r"^ggml_vulkan: \d+ = ([^\n]+)", text, re.M)]
    return descs[:len(names)] if len(descs) >= len(names) else names


def nvidia_card():
    """An NVIDIA card answers: nvidia-smi (on PATH, in Windows' System32, or WSL's) lists one."""
    s = shutil.which("nvidia-smi")
    for c in (Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "nvidia-smi.exe", Path("/usr/lib/wsl/lib/nvidia-smi")):
        if not s and c.is_file():
            s = str(c)
    if not s:
        return False
    try:
        r = subprocess.run([s, "-L"], capture_output=True, text=True, timeout=30, encoding="utf-8", errors="replace")
    except (OSError, subprocess.SubprocessError):
        return False
    return r.returncode == 0 and "GPU " in r.stdout


def choose(want, built, cuda_card, vulkan_gpus, arc_pick=False):
    """→ (kind, gpus, say). built: {kind: present}; cuda_card() and vulkan_gpus() are asked only when the decision reaches them
    (vulkan_gpus: a list, or None when the look failed). gpus: the Vulkan GPUs found, when they were looked at."""
    say = []
    looked = {}

    def vk():
        if "v" not in looked:
            looked["v"] = vulkan_gpus()
        return looked["v"]

    if want in KINDS and want != "auto":
        if built.get(want) or (want == "cpu" and any(built.values())):
            if want == "vulkan":
                g = vk()
                if g is None:
                    say.append("Vulkan (beta) as chosen; its look at the GPUs failed, so it may run on the processor")
                elif not g:
                    say.append("Vulkan (beta) as chosen, but it sees no Vulkan GPU: it runs on the processor")
                else:
                    say.append("Vulkan (beta) as chosen in Engine → GPUs or YUE2_ENGINE")
            return want, looked.get("v") or [], "; ".join(say)
        say.append(f"{NAMES[want]} was chosen, but no such engine is here ({HOW[want]} builds it): Auto instead")
    if arc_pick and built.get("sycl"):
        return "sycl", [], "; ".join(say)
    if built.get("cuda") and cuda_card():
        return "cuda", [], "; ".join(say)
    if built.get("sycl") and not built.get("cuda"):
        return "sycl", [], "; ".join(say)
    if built.get("vulkan"):
        g = vk()
        if g:
            say.append(f"Auto: no NVIDIA card answers and a Vulkan GPU does ({g[0].split(' |')[0]}): the Vulkan engine, a beta "
                       "(Engine → Hardware → GPUs → Compute engine changes it)")
            return "vulkan", g, "; ".join(say)
        say.append("Auto: the Vulkan engine " + ("could not look at the GPUs" if g is None else "sees no Vulkan GPU") + ": not tried")
    for k in ("cpu", "cuda", "vulkan", "sycl"):
        if built.get(k):
            return k, looked.get("v") or [], "; ".join(say)
    return "cuda", [], "; ".join(say)


def engine_for(kind, bins):
    """→ (binary, GGML_BACKEND to set). The processor is the package's own engine\\cpu where there is one, else any engine told
    GGML_BACKEND=CPU."""
    if kind in bins:
        return bins[kind], "CPU" if kind == "cpu" else ""
    if kind == "cpu":
        for k in ("cuda", "vulkan", "sycl"):
            if k in bins:
                return bins[k], "CPU"
    return None, ""


def pick(root, env=None, arc_pick=False, package=False):
    """The whole decision for this machine: (kind, binary or None, GGML_BACKEND, Vulkan GPUs, say)."""
    env = os.environ if env is None else env
    bins = binaries(root, package)
    kind, gpus, say = choose(wanted(root, env), {k: True for k in bins}, nvidia_card,
                             lambda: probe_vulkan(bins["vulkan"], env) if "vulkan" in bins else [], arc_pick)
    exe, backend = engine_for(kind, bins)
    return kind, exe, backend, gpus, say


def main(argv):
    a = argparse.ArgumentParser(description="which engine the Studio starts")
    a.add_argument("--root", required=True)
    a.add_argument("--arc-pick", action="store_true", help="Engine → GPUs gave the Studio an Intel card (start.sh reads user/gpus.json)")
    a.add_argument("--package", action="store_true", help="the Windows package's engine/<kind> folders")
    a.add_argument("--amd", action="store_true", help="only say whether AMD's new paths are on: 1 or 0 (HERESY 3540)")
    o = a.parse_args(argv)
    if o.amd:
        print(int(amd_new(o.root)))
        return 0
    kind, exe, backend, gpus, say = pick(o.root, arc_pick=o.arc_pick, package=o.package)
    clean = lambda s: str(s).replace(SEP, " ").replace("\n", " ")  # noqa: E731
    print(SEP.join(clean(x) for x in (kind, exe or "", backend, gpus[0] if gpus else "", say)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
