#!/usr/bin/env python3
"""HERESY 3592: after the launcher's packages step on a fresh machine (the workflow's «Packages · …» jobs), run by the .venv it made: every package at the
version the Studio was tried with (lab/constraints/NAME.txt), and each one the lab's jobs open opened, with a sum or two done in it.

    .venv/bin/python tools/ci-packages.py windows-cpu|windows-cuda|mac|linux|art-windows-cpu|…
Exit 0: all as tried and all open; 1: not, and which."""
import importlib
import importlib.metadata
import re
import sys
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
name = sys.argv[1]
bad = []
for line in (ROOT / "lab" / "constraints" / f"{name}.txt").read_text(encoding="utf-8").splitlines():
    m = re.match(r"^([a-z0-9\-]+)==(\S+)$", line)
    if not m:
        continue
    try:
        here = importlib.metadata.version(m[1])
    except importlib.metadata.PackageNotFoundError:
        if m[1] not in ("coloredlogs", "humanfriendly", "pip", "wheel"):   # macOS 13's onnxruntime alone wants the first two
            bad.append(f"{m[1]} {m[2]} is not here")
        continue
    if here != m[2]:
        bad.append(f"{m[1]} is {here}, tried at {m[2]}")
print(f"{name}: " + ("every package at the version tried" if not bad else "; ".join(bad)))


def opened(what, do):
    try:
        print(f"  {what}: {do() or 'opens'}")
    except Exception:
        traceback.print_exc()
        bad.append(what)
        print(f"  {what}: DOES NOT OPEN")


def torch_():
    import torch
    x = torch.randn(64, 64)
    dev = "mps" if torch.backends.mps.is_available() else "cpu"
    assert torch.allclose((x.to(dev) @ x.to(dev)).cpu(), x @ x, atol=1e-2)
    return f"{torch.__version__}, a product on {dev}"


def separator():
    sys.path.insert(0, str(ROOT / "lab"))
    import stem_engines
    stem_engines.without_diffq()
    from audio_separator.separator import Separator  # noqa: F401
    for a in ("mdxc", "vr", "demucs"):                 # the three kinds stems_job.py loads
        importlib.import_module(f"audio_separator.separator.architectures.{a}_separator")
    return importlib.metadata.version("audio-separator") + ", with its Roformers, VR and Demucs"


def librosa_():
    import librosa
    import numpy as np
    y = np.sin(2 * np.pi * 440 * np.arange(22050) / 22050).astype("float32")
    f = float(np.median(librosa.yin(y, fmin=200, fmax=800, sr=22050)))   # goes through numba
    assert abs(f - 440) < 3, f
    return f"{librosa.__version__}, 440 Hz heard as {f:.1f}"


opened("torch", torch_)
if name.startswith("art-"):
    for n in ("torchvision", "transformers", "diffusers", "gguf", "accelerate", "peft", "spandrel", "omegaconf", "cv2", "rotary_embedding_torch"):
        opened(n, lambda n=n: getattr(importlib.import_module(n), "__version__", None))
else:
    opened("audio_separator", separator)
    opened("librosa", librosa_)
    opened("faster_whisper", lambda: importlib.import_module("faster_whisper").__version__)
    for n in ("torchaudio", "torchvision", "onnxruntime", "transformers", "soundfile", "soxr", "scipy.signal", "matplotlib", "pretty_midi", "mir_eval", "gguf",
              "timm", "torchdiffeq", "einops", "c2pa", "h2", "mutagen", "yt_dlp", "huggingface_hub"):
        opened(n, lambda n=n: getattr(importlib.import_module(n), "__version__", None))
print("packages: " + ("all as tried, all open" if not bad else f"{len(bad)} not: " + "; ".join(bad)))
sys.exit(1 if bad else 0)
