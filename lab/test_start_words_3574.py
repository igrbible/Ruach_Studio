"""HERESY 3574 (the audit of 28.12.2026, A-136, A-137, A-52): what start.sh and its twin launcher/start.py say before the engine: a run of the processor alone is not told that GPU0 may run
out of memory, a weight laid as a link has its file's size, and a driver that does not answer is no card's name. A Studio of stand-ins in a folder of its own,
the dry run of each; nothing is started. Linux and macOS, two seconds.
    .venv/bin/python lab/test_start_words_3574.py"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import paths  # noqa: E402  (lab/test_paths.py: no weight folder by hand)
ROOTS = [HERE.parent / "heresy" / "root", HERE.parent / HERE.name.replace("lab", "heresy") / "root", HERE.parent]
SRC = next((r for r in ROOTS if (r / "start.sh").is_file() and (r / "launcher" / "paths.sh").is_file()), None)
OK = [0, 0]


def check(name, ok, got=""):
    OK[0 if ok else 1] += 1
    print(("  ok    " if ok else "  FAIL  ") + name + ("" if ok else "  (" + str(got)[-900:] + ")"))


if SRC is None or not shutil.which("bash"):
    print("  -     no start.sh or no bash here")
    sys.exit(0)
with tempfile.TemporaryDirectory(prefix="start-words-") as d:
    kit = Path(d) / "kit"
    for x in ("lab", "tmp", "outputs", "loras", "user", "build/build", "build/tools/public", "build/tools/console", "heresy/examples", paths.ENGINE_YUE2, paths.ENGINE_VAE, paths.MISC):
        (kit / x).mkdir(parents=True)
    shutil.copy(SRC / "start.sh", kit / "start.sh")
    shutil.copytree(SRC / "launcher", kit / "launcher")
    (kit / "VERSION").write_text("2.2.4\n")
    (kit / "build/tools/public/index.html").write_text("x")
    for x in ("venv_check", "migrate_models", "engine_kind", "default_model"):
        (kit / "lab" / f"{x}.py").write_text("")
    for x in ("paths.py", "winx.py", "engine_kind.py"):  # start.py's own; start.sh's engine_kind.py goes by the same folder
        shutil.copy(HERE / x, kit / "lab" / x)
    (kit / "lab" / "default_model.py").write_text("def migrate(r): return None\ndef words(r, x): return ''\ndef studio_default(r): return ''\n")
    (kit / "lab" / "gpu_guard.py").write_text("import sys\nopen('%s', 'w').write('x')\nprint('the guard could not read the cards', file=sys.stderr)\nsys.exit(1)\n" % (kit / "asked"))
    engine = kit / "build/build/yue-server"
    engine.write_text("#!/bin/bash\n")
    engine.chmod(0o755)
    far = Path(d) / "far"
    far.mkdir()
    for name, to in (("YuE2-3B-Q8_0.gguf", paths.ENGINE_YUE2), ("YuE2-Vae-F32.gguf", paths.ENGINE_VAE)):
        (far / name).write_bytes(b"x" * 3_500_000)
        (kit / to / name).symlink_to(far / name)
    fake = Path(d) / "bin"
    fake.mkdir()
    smi = fake / "nvidia-smi"

    def start(words, **env):
        smi.write_text("#!/bin/bash\n" + words + "\n")
        smi.chmod(0o755)
        (kit / "asked").unlink(missing_ok=True)
        e = {k: v for k, v in os.environ.items() if k not in ("CUDA_VISIBLE_DEVICES", "GGML_BACKEND", "YUE2_ENGINE", "YUE2CPP_GPU", "YUE2CPP_QUANT")}
        p = subprocess.run(HOW, capture_output=True, text=True, timeout=60, env=dict(e, PATH=f"{fake}:{e['PATH']}", YUE2CPP_DRY_RUN="1", NO_COLOR="1", **env))
        return p.stdout + p.stderr, (kit / "asked").exists()

    CARD, NVML = 'echo "NVIDIA GeForce RTX 3090, 576, 24576, 8.6"', 'echo "Failed to initialize NVML: Insufficient Permissions"; exit 4'
    for who, HOW in (("start.sh", ["bash", str(kit / "start.sh")]), ("start.py", [sys.executable, str(kit / "launcher" / "start.py")])):
        print(who)
        out, asked = start(CARD)
        check("a card: the guard is asked, as before, and the card is named", asked and "RTX 3090" in out and "may run out of memory" in out, out)
        for env in ({"CUDA_VISIBLE_DEVICES": ""}, {"GGML_BACKEND": "CPU"}):
            out, asked = start(CARD, **env)
            check(f"the processor alone ({env}): no guard, no word of GPU0's memory", not asked and "may run out of memory" not in out and "this run uses the CPU" in out, out)
        out, _ = start(CARD)
        row = next((x for x in out.splitlines() if "backbones" in x), "")
        check("a weight laid as a link has its size", ("3.4M" in row or "3.3M" in row) and " 0 " not in row, row)
        out, _ = start(NVML)
        check("a driver that does not answer: said so, its words never a card with 0.0 GiB in use", "driver does not answer: Failed to initialize NVML" in out and "GiB in use" not in out, out)
        out, _ = start(NVML, CUDA_VISIBLE_DEVICES="")
        check("  and on the processor alone it is no matter", "this run uses the CPU" in out and "NVML" not in out, out)
    out, _ = start(NVML, YUE2_ENGINE="cpu")
    check("the CPU engine asked for by hand: a silent driver is no matter", "NVML" not in out and "no NVIDIA GPU" not in out, out)
print(f"\ntest_start_words_3574  {OK[0]} ok, {OK[1]} failed")
sys.exit(1 if OK[1] else 0)
