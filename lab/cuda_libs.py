"""HERESY 3532 (the plan of 26.12.2026, read in the code and in the wheels; PLAN.md's table: «Whisper · Windows + NVIDIA: fails, likely»): the CUDA
libraries CTranslate2 (faster-whisper) needs on Windows, found and loaded before the model is made, and the processor where the card cannot be used.

CTranslate2 4.8.2's Windows wheel names cublas64_12.dll and loads it by its bare name at the model's first step; it does not carry it. It carries cuDNN's
small dispatcher (cudnn64_9.dll) and not the parts that work (cudnn_ops64_9.dll and the others): without them NVIDIA's code prints «Could not locate
cudnn_ops64_9.dll» and ends the whole process, which no except catches. Both lie in torch\\lib of PyTorch's CUDA wheel; the Windows package's engine\\cuda
has cuBLAS alone. Neither folder is on the PATH, and faster_whisper is imported before torch. On Linux the lab names the folders in LD_LIBRARY_PATH
(lab.py whisper_env) and nothing here does anything.

    folders(root)            the folders that may hold them: torch\\lib (found without importing torch), engine\\cuda
    ready(root)              "" when the libraries are loaded, else why not, in words; "" off Windows
    guard(script, args)      on Windows, a job on a card runs in a child of its own: when the child is ended by the libraries, or fails, the same job
                             runs again on the processor, saying why. None where this process is the one to do the work (off Windows, on the processor, or
                             the child itself), else the exit code to end with
    note(e)                  a card's failure in words, for WHISPER_WHY
    python lab/cuda_libs.py  which libraries load here, for a person and for the packages' check: exit 0 when all do

WHISPER_WHY carries the reason on to the job's answer («why», beside «device»); WHISPER_NO_CPU=1 (the automatic check, HERESY 2056) forbids the processor."""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NT = os.name == "nt"
# loaded in this order: each after what it asks for; cuBLAS and cuDNN's part with the operations are the two Whisper cannot do without
NAMES = ("cublasLt64_12.dll", "cublas64_12.dll", "cudnn64_9.dll", "cudnn_graph64_9.dll", "cudnn_ops64_9.dll", "cudnn_cnn64_9.dll")
MUST = ("cublas64_12.dll", "cudnn_ops64_9.dll")
CHILD = "RUACH_CUDA_CHILD"
_HELD = []                                             # the libraries and the folders' cookies: held while the process lives


def folders(root=None):
    out = []
    try:
        import importlib.util
        spec = importlib.util.find_spec("torch")       # found, not imported
        if spec and spec.origin:
            out.append(Path(spec.origin).parent / "lib")
    except (ImportError, ValueError):
        pass
    out.append(Path(root or ROOT) / "engine" / "cuda")
    return [p for p in out if p.is_dir()]


def _load(path):
    import ctypes
    return ctypes.WinDLL(str(path))                    # by its whole path: its own folder is searched for what it asks for


def _load_by_name(name):
    import ctypes
    return ctypes.WinDLL(name, winmode=0)              # as CTranslate2 itself does: what is loaded already, then the PATH (a CUDA toolkit's own)


def ready(root=None, nt=None, load=None, by_name=None, add_dir=None, where=None):
    """"" when CTranslate2 will find every library it cannot do without, else the words why the card cannot be used for Whisper."""
    if not (NT if nt is None else nt):
        return ""
    load, by_name = load or _load, by_name or _load_by_name
    add_dir = add_dir or getattr(os, "add_dll_directory", None)
    dirs = folders(root) if where is None else [Path(p) for p in where]
    for d in dirs:
        try:
            if add_dir:
                _HELD.append(add_dir(str(d)))
        except OSError:
            pass
    if dirs:                                           # cuDNN's dispatcher asks for its other parts by the PATH
        os.environ["PATH"] = os.pathsep.join([str(d) for d in dirs] + [os.environ.get("PATH", "")])
    bad = {}
    for name in NAMES:
        at = next((d / name for d in dirs if (d / name).is_file()), None)
        try:
            _HELD.append(load(at) if at else by_name(name))
        except OSError as e:
            bad[name] = "it is not here" if at is None else str(e).strip()[:160]
    lost = [n for n in MUST if n in bad]
    if lost:
        return "the card cannot be used for Whisper: " + "; ".join(f"{n}: {bad[n]}" for n in lost) + (
            " (this Studio's PyTorch is the processor's, and it is PyTorch's CUDA package that brings them)" if not any((d / "cudnn_ops64_9.dll").is_file() for d in dirs) else "")
    return ""


def note(e):
    t = " ".join(str(e).split())
    return "the card could not be used for Whisper: " + (t[:240] or type(e).__name__)


def _end_with_parent(ppid):
    """The child ends when the job that started it is ended (a Stop, a timeout): on Windows an ended parent leaves its children running."""
    import threading
    import time
    import winx

    def look():
        while winx.alive(ppid):
            time.sleep(2)
        os._exit(1)
    threading.Thread(target=look, daemon=True).start()


def guard(script, args, device="cuda", nt=None, run=None):
    """The exit code this process ends with once the job was done in a child (on the card, then on the processor when the card's child failed), or None:
    this process does the work itself."""
    if not (NT if nt is None else nt):
        return None
    if os.environ.get(CHILD):                          # the processor's child too: it ends with the job that started it (the check of 3532)
        if nt is None:
            _end_with_parent(int(os.environ[CHILD]))
        return None
    if device != "cuda":
        return None
    cmd = [sys.executable, str(script)] + [str(a) for a in args]
    p = (run or subprocess.run)(cmd, env=dict(os.environ, **{CHILD: str(os.getpid())}), stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if p.returncode == 0:
        sys.stdout.buffer.write(p.stdout)
        sys.stderr.buffer.write(p.stderr)
        return 0
    lines = [x.strip() for x in (p.stderr or b"").decode("utf-8", "replace").splitlines() if x.strip()]
    why = note((lines or [f"its libraries ended the process (exit {p.returncode & 0xFFFFFFFF:#x})"])[-1])
    print(why, file=sys.stderr, flush=True)
    if os.environ.get("WHISPER_NO_CPU") == "1":
        return p.returncode or 1
    q = (run or subprocess.run)(cmd, env=dict(os.environ, **{CHILD: str(os.getpid())}, WHISPER_DEVICE="cpu", CUDA_VISIBLE_DEVICES="", WHISPER_WHY=why))
    return q.returncode


if __name__ == "__main__":
    for d in folders():
        print("folder", d, *[n for n in NAMES if (d / n).is_file()])
    said = ready()
    print(said or ("the CUDA libraries Whisper needs are loaded" if NT else "Linux and macOS: nothing to load here"))
    sys.exit(1 if said else 0)
