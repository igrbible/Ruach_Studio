"""HERESY 3303 (the 2.1.2 Windows VM round 3, 07.12.2026: an install stopped by a slow line left a .venv with pip alone, and the venv check put back
torch 2.11.0+cu128, torchaudio and torchvision from PyTorch's CUDA index on a VM with no NVIDIA card): with no torch in the .venv, the torch family's
label is what the Windows install itself chose, by its own record (tmp/requirements-win-cpu.txt or tmp/requirements-win.txt, the newer one), else
the processor's where no nvidia-smi is; a torch that is here keeps its own label; Linux and a Mac never ask. The check's own command on the VM's
.venv (its Python a script that lists pip alone, its pip a stub, nothing installed): the CPU index and +cpu pins, never cu128.
    python3 lab/test_venv_check_record_3303.py"""
import os
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import venv_check as v  # noqa: E402

bad, good = [], []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:600] + ")"))
    (good if ok else bad).append(what)


def record(root, *names):
    """the install's record: each name written in turn, a second apart in its time, so the last one is the newer"""
    (root / "tmp").mkdir(exist_ok=True)
    for f in (root / "tmp").glob("requirements-win*.txt"):
        f.unlink()
    t = time.time() - 100
    for i, n in enumerate(names):
        p = root / "tmp" / n
        p.write_text("torch==2.11.0\n", encoding="utf-8")
        os.utime(p, (t + i, t + i))


# ── the label by the install's own record
with tempfile.TemporaryDirectory() as t:
    k = Path(t)
    check("no record, no nvidia-smi: the processor's", v.install_label(k, nt=True, smi=False) == "cpu")
    check("no record, a card of compute 7.5+ named by nvidia-smi: the lock's own label (CUDA)", v.install_label(k, nt=True, smi=True) == "")
    record(k, "requirements-win-cpu.txt")
    check("the install's CPU file (--cpu, --torch-cpu): cpu, whatever nvidia-smi says", v.install_label(k, nt=True, smi=True) == "cpu")
    record(k, "requirements-win.txt")
    check("the install's CUDA file: the lock's own label, whatever nvidia-smi says", v.install_label(k, nt=True, smi=False) == "")
    record(k, "requirements-win.txt", "requirements-win-cpu.txt")
    check("both, the CPU one newer: cpu", v.install_label(k, nt=True, smi=True) == "cpu")
    record(k, "requirements-win-cpu.txt", "requirements-win.txt")
    check("both, the CUDA one newer: the lock's own", v.install_label(k, nt=True, smi=False) == "")
    check("off Windows never asked", v.install_label(k, nt=False, smi=False) == "")
    record(k, "requirements-win-cpu.txt")
    check("torch_label: a torch here keeps its own label (+cu128 beside a CPU record)",
          v.torch_label({"torch": "2.11.0+cu128"}, k, nt=True, mac=False) == "cu128")
    check("torch_label: no torch here, the install's record (cpu)", v.torch_label({"pip": "25.0"}, k, nt=True, mac=False) == "cpu")
    check("torch_label: Linux keeps the lock's label for a missing torch", v.torch_label({}, k, nt=False, mac=False) == "")
    check("torch_label: a Mac, no label (its locks carry none)", v.torch_label({}, k, nt=False, mac=True) == "")
    sp = k / ".venv" / "Lib" / "site-packages"
    sp.mkdir(parents=True)
    check("cpu_build: no torch dist-info, a CPU record: made for the processor (audio-separator[cpu])", v.cpu_build(k, nt=True, mac=False))
    record(k, "requirements-win.txt")
    check("cpu_build: no torch dist-info, a CUDA record: [gpu]", not v.cpu_build(k, nt=True, mac=False))
    (sp / "torch-2.11.0+cpu.dist-info").mkdir()
    check("cpu_build: a torch here decides as before (3179), the record aside", v.cpu_build(k, nt=True, mac=False))

# ── the VM's .venv: pip alone, the lock's CUDA pins; the check's own command (dry: nothing run)
PINS = [("torch", "2.11.0+cu128"), ("torchaudio", "2.11.0+cu128"), ("torchvision", "0.26.0+cu128"), ("numpy", "2.3.5"), ("pip", "25.0")]
real_nt, real_smi = v.NT, v.cuda_card
try:
    v.NT = True                                        # has_pip asks for pip.exe, install_label reads the record (python_of keeps bin/python here)
    root = Path(tempfile.mkdtemp(prefix="venv-check-record-"))
    sc = v.python_of(".venv", root).parent
    sc.mkdir(parents=True)
    (sc / v.python_of(".venv", root).name).write_text("#!/bin/sh\necho '{\"pip\": \"25.0\"}'\n", encoding="utf-8")
    (sc / "pip.exe").write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    os.chmod(v.python_of(".venv", root), 0o755)
    os.chmod(sc / "pip.exe", 0o755)

    def cmd_for(*names, smi=True):
        if names:
            record(root, *names)
        else:
            for f in (root / "tmp").glob("requirements-win*.txt"):
                f.unlink()
        v.cuda_card = lambda: smi                    # HERESY 3351: a card of 7.5+ named by nvidia-smi, no longer nvidia-smi merely here
        r = v.check(".venv", PINS, root, dry=True)
        return " ".join(r.get("command") or [])

    c = cmd_for("requirements-win-cpu.txt")
    check("the VM's case (the CPU record, torch missing): the CPU index and +cpu pins, no cu128",
          "--extra-index-url https://download.pytorch.org/whl/cpu" in c and "torch==2.11.0+cpu" in c and "torchaudio==2.11.0+cpu" in c
          and "torchvision==0.26.0+cpu" in c and "cu128" not in c and "numpy==2.3.5" in c, c)
    c = cmd_for(smi=False)
    check("no record and no nvidia-smi: the CPU index", "whl/cpu" in c and "+cpu" in c and "cu128" not in c, c)
    c = cmd_for("requirements-win.txt", smi=False)
    check("the CUDA record: cu128 as the lock pins it (a card's install that stopped)", "whl/cu128" in c and "torch==2.11.0+cu128" in c, c)
    c = cmd_for(smi=True)
    check("no record, a card of compute 7.5+ named by nvidia-smi: cu128 as before", "whl/cu128" in c and "torch==2.11.0+cu128" in c, c)
finally:
    v.NT, v.cuda_card = real_nt, real_smi

print(f"\n{len(good)} passed, {len(bad)} failed")
sys.exit(1 if bad else 0)
