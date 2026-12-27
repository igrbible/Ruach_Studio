"""HERESY 3109 (issue #19; Viktor 28.11.2026: «Можем как бета поддержку закоммитить в main и пусть чел потестит для следующего среза»): which
engine the Studio starts, the Vulkan beta for AMD among them. lab/engine_kind.py's choice (Auto never takes the beta unless no NVIDIA card answers
and the Vulkan engine's own look finds a GPU; a SYCL or CUDA machine as before), its probe on made-up engines (a GPU, none, a crash, a hang),
the choice kept in user/gpus.json (lab/gpu_roles.py), AMD's new paths beside it (HERESY 3540: off unless turned on, handed to the Vulkan engine
alone), launcher/start.py over a made-up Windows package, and start.sh itself in a dry run over a
made-up Studio with a made-up nvidia-smi. Offline; no card is touched.
    .venv/bin/python lab/test_engine_kind_3109.py"""
import contextlib
import importlib.util
import json
import os
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

LAB = Path(__file__).resolve().parent
KIT = LAB.parent
sys.path.insert(0, str(LAB))
import engine_kind as K  # noqa: E402

ok = 0


def check(cond, what):
    global ok
    if not cond:
        print("FAIL", what)
        sys.exit(1)
    ok += 1
    print("ok  ", what)


class Asked:
    """A probe or nvidia-smi stand-in that counts its calls."""
    def __init__(self, answer):
        self.answer, self.n = answer, 0

    def __call__(self):
        self.n += 1
        return self.answer


AMD = "AMD Radeon RX 7900 XTX (RADV NAVI31)"
LINUX_ALL = {"cuda": True, "sycl": True, "vulkan": True}
PKG = {"cuda": True, "vulkan": True, "cpu": True}
PKG_OLD = {"cuda": True, "cpu": True}           # the 2.0.10 zip: no engine\vulkan

# ── the choice
card, vk = Asked(True), Asked([AMD])
check(K.choose("auto", LINUX_ALL, card, vk)[0] == "cuda" and vk.n == 0, "the Forge: an NVIDIA card answers, CUDA, the Vulkan engine never asked")
vk = Asked([AMD])
check(K.choose("auto", LINUX_ALL, Asked(True), vk, arc_pick=True)[0] == "sycl" and vk.n == 0, "an Arc given the Studio: SYCL, as 2029")
check(K.choose("auto", {"sycl": True}, Asked(False), Asked([AMD]))[0] == "sycl", "a SYCL engine alone: SYCL, as 1656")
check(K.choose("auto", {"sycl": True, "vulkan": True}, Asked(False), Asked([AMD]))[0] == "sycl", "a SYCL engine and a Vulkan one, no CUDA: SYCL first, as 1656")
kind, gpus, say = K.choose("auto", PKG, Asked(False), Asked([AMD]))
check(kind == "vulkan" and gpus == [AMD] and "beta" in say and AMD in say, "the Windows package, no NVIDIA card, an AMD card answers: Vulkan, said as a beta")
kind, gpus, say = K.choose("auto", PKG, Asked(False), Asked([]))
check(kind == "cpu" and "sees no Vulkan GPU" in say, "no Vulkan GPU either: the processor, said")
kind, gpus, say = K.choose("auto", PKG, Asked(False), Asked(None))
check(kind == "cpu" and "could not look" in say, "a Vulkan engine that crashed on its look: the processor, said")
vk = Asked([AMD])
check(K.choose("auto", PKG, Asked(True), vk)[0] == "cuda" and vk.n == 0, "the package beside an NVIDIA card: CUDA, the probe not run")
check(K.choose("auto", PKG_OLD, Asked(False), Asked([AMD]))[0] == "cpu" and K.choose("auto", PKG_OLD, Asked(True), Asked([AMD]))[0] == "cuda",
      "the 2.0.10 zip (no engine\\vulkan): CUDA with a card, the processor without, as 2686")
vk = Asked([AMD])
kind, gpus, say = K.choose("vulkan", PKG, Asked(True), vk)
check(kind == "vulkan" and vk.n == 1 and "as chosen" in say, "Vulkan chosen by hand: Vulkan even beside an NVIDIA card, looked at once for the log")
check(K.choose("vulkan", PKG, Asked(True), Asked([]))[2].endswith("it runs on the processor"), "Vulkan chosen but no GPU seen: started, and said")
kind, gpus, say = K.choose("vulkan", PKG_OLD, Asked(True), Asked([AMD]))
check(kind == "cuda" and "./build.sh --vulkan" in say and "Auto instead" in say, "Vulkan chosen where there is no Vulkan engine: Auto, said")
check(K.choose("sycl", PKG, Asked(False), Asked([]))[0] == "cpu", "SYCL chosen on a Windows package: Auto")
check(K.choose("cpu", LINUX_ALL, Asked(True), Asked([AMD]))[0] == "cpu", "the processor chosen: the processor")
check(K.engine_for("cpu", {"cuda": Path("/b/cuda")}) == (Path("/b/cuda"), "CPU") and K.engine_for("cpu", {"cpu": Path("/p/cpu")}) == (Path("/p/cpu"), "CPU"),
      "the processor: the package's engine\\cpu, else any engine told GGML_BACKEND=CPU")
check(K.choose("auto", {"cuda": True, "vulkan": True}, Asked(False), Asked([AMD]))[0] == "vulkan", "Linux, CUDA and Vulkan built, no NVIDIA card, a Vulkan GPU: Vulkan")
check(K.choose("auto", {"cuda": True, "vulkan": True}, Asked(False), Asked([]))[0] == "cuda", "and with no Vulkan GPU: the CUDA engine on the processor, as before")
check(K.choose("auto", {"vulkan": True}, Asked(False), Asked([]))[0] == "vulkan", "the Vulkan engine alone: it runs (on the processor by itself)")
check(K.choose("auto", {}, Asked(False), Asked([]))[0] == "cuda", "nothing built: cuda, so the start names what is missing")
# the property: Auto takes the beta only when the probe found a GPU and no CUDA engine has a card that answers (nor an Arc pick, nor a SYCL engine alone)
bad = []
for built in ({"cuda": True, "vulkan": True}, PKG, LINUX_ALL, {"vulkan": True, "cpu": True}, {"sycl": True, "vulkan": True}):
    for c in (True, False):
        for g in ([AMD], [], None):
            for arc in (True, False):
                k = K.choose("auto", built, Asked(c), Asked(g), arc_pick=arc)[0]
                if k == "vulkan" and not (g and not (c and built.get("cuda"))) and len([x for x in built if x != "vulkan"]) > 0:
                    bad.append((built, c, g, arc))
check(not bad, f"Auto never takes the Vulkan beta without a Vulkan GPU found, nor beside a CUDA engine with its card ({bad[:2]})")

# ── what was chosen
with tempfile.TemporaryDirectory(prefix="engine kind Тест ") as t:
    root = Path(t)
    check(K.wanted(root, {}) == "auto", "nothing chosen: auto")
    (root / "user").mkdir()
    (root / "user" / "gpus.json").write_text(json.dumps({"studio": 0, "engine": "Vulkan"}), encoding="utf-8")
    check(K.wanted(root, {}) == "vulkan" and K.wanted(root, {"YUE2_ENGINE": "sycl"}) == "sycl", "user/gpus.json's engine, YUE2_ENGINE above it")
    (root / "user" / "gpus.json").write_text("{broken", encoding="utf-8")
    check(K.wanted(root, {}) == "auto" and K.wanted(root, {"YUE2_ENGINE": "rocm"}) == "auto", "a broken file or a name we do not know: auto")

    # HERESY 3540: AMD's new paths, off unless the file says true or YUE2_AMD_NEW says 1
    check(K.amd_new(root, {}) is False and K.amd_new(root, {"YUE2_AMD_NEW": "1"}) is True, "a broken file: AMD's new paths off, YUE2_AMD_NEW=1 on")
    got = []
    for said in ({}, {"amd_new": True}, {"amd_new": False}, {"amd_new": "yes"}, {"amd_new": 1}, []):
        (root / "user" / "gpus.json").write_text(json.dumps(said), encoding="utf-8")
        got.append(K.amd_new(root, {}))
    check(got == [False, True, False, False, False, False], "user/gpus.json's amd_new: on only where it is true")
    (root / "user" / "gpus.json").write_text(json.dumps({"amd_new": True}), encoding="utf-8")
    check(K.amd_new(root, {"YUE2_AMD_NEW": "0"}) is False and K.amd_new(root, {"YUE2_AMD_NEW": ""}) is True and K.amd_new(root, {"YUE2_AMD_NEW": "x"}) is True,
          "YUE2_AMD_NEW=0 above the file; empty or anything else leaves it to the file")

# ── the probe's words
LVP = ("ggml_vulkan: Found 1 Vulkan devices:\nggml_vulkan: 0 = llvmpipe (LLVM 20.1.2, 256 bits) (llvmpipe) | uma: 0 | fp16: 1 | bf16: 0 | warp size: 8 | "
       "shared memory: 32768 | int dot: 0 | matrix cores: none\n--device RuachProbe not found. Available: Vulkan0 CPU\nUsage: yue-server …\n")
check(K.parse_probe(LVP) == [LVP.splitlines()[1].split(" = ", 1)[1]], "the probe's output: each device by ggml's own line (name, fp16, matrix cores)")
check(K.parse_probe("--device RuachProbe not found. Available: CPU\n") == [], "only the processor: no Vulkan GPU")
check(K.parse_probe("Vulkan0 crashed\n") is None and K.parse_probe("") is None, "no device list at all: the look failed (None, not «none»)")
check(K.parse_probe("--device RuachProbe not found. Available: Vulkan0 Vulkan1 CPU\n") == ["Vulkan0", "Vulkan1"], "names when ggml said no description")
check(K.parse_probe("ggml_vulkan: No devices found.\n--device RuachProbe not found. Available: CPU\n") == [],
      "lavapipe alone, as the Forge's smoke saw it (ggml leaves a CPU-type device out): no Vulkan GPU")


def script(path, body):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("#!/usr/bin/env bash\n" + body, encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IEXEC | stat.S_IXGRP | stat.S_IXOTH)
    return path


SINGS = 'echo "fake engine AMD_NEW=[${YUE2_AMD_NEW-unset}] $*"; exit 0\n'
FAKE_VK = 'for a; do [ "$a" = RuachProbe ] && { printf "%s" "$PROBE_SAYS" >&2; exit 1; }; done\n' + SINGS
with tempfile.TemporaryDirectory(prefix="engine probe Тест ") as t:
    exe = script(Path(t) / "yue-server", FAKE_VK)
    got = K.probe_vulkan(exe, dict(os.environ, PROBE_SAYS=LVP.replace("llvmpipe (LLVM 20.1.2, 256 bits) (llvmpipe)", AMD)))
    check(len(got) == 1 and got[0].startswith(AMD + " | uma: 0 | fp16: 1"), "the probe runs the engine with --device RuachProbe and reads its devices")
    check(K.probe_vulkan(script(Path(t) / "dbg", '[ "$YUE2_GGML_DEBUG" = 1 ] && d=Vulkan0; echo "--device RuachProbe not found. Available: $d CPU" >&2; exit 1\n')) == ["Vulkan0"],
          "the probe asks ggml's debug lines (YUE2_GGML_DEBUG=1), where each device's line is said")
    check(K.probe_vulkan(script(Path(t) / "crash", "kill -SEGV $$\n")) is None, "an engine that crashes: None")
    check(K.probe_vulkan(script(Path(t) / "hang", "sleep 20\n"), timeout=1) is None, "an engine that hangs: None after the timeout")
    check(K.probe_vulkan(Path(t) / "absent") is None, "no engine there: None")

# ── user/gpus.json keeps the choice (lab/gpu_roles.py)
import gpu_roles  # noqa: E402
with tempfile.TemporaryDirectory(prefix="engine roles Тест ") as t:
    kit = Path(t)
    cards = [{"index": 0, "total_mb": 24576}, {"index": 1, "total_mb": 24576}]
    check(gpu_roles.save_engine(kit, "vulkan") == "vulkan" and json.loads((kit / "user" / "gpus.json").read_text()) == {"engine": "vulkan"},
          "the engine saved alone, on a machine with no roles saved (an AMD one has no CUDA card)")
    gpu_roles.save(kit, {"studio": 1, "train": [0], "jobs": [0, 1]}, cards)
    got = json.loads((kit / "user" / "gpus.json").read_text())
    check(got.get("engine") == "vulkan" and got["studio"] == 1, "a save of the cards that does not name the engine keeps it")
    check(gpu_roles.load(kit, cards)["engine"] == "vulkan", "load gives the engine with the roles")
    gpu_roles.save_engine(kit, "auto")
    got = json.loads((kit / "user" / "gpus.json").read_text())
    check("engine" not in got and got["studio"] == 1 and got["train"] == [0], "Auto takes the key out and leaves the roles as they were")
    try:
        gpu_roles.save_engine(kit, "rocm")
        check(False, "an engine we do not know is refused")
    except ValueError:
        check(True, "an engine we do not know is refused (400 from the lab)")
    check(gpu_roles.load(kit, cards)["engine"] == "auto", "nothing saved: auto")
    # HERESY 3540: AMD's new paths kept and saved the same way
    read = lambda: json.loads((kit / "user" / "gpus.json").read_text())  # noqa: E731
    check(gpu_roles.load(kit, cards)["amd_new"] is False, "AMD's new paths: off where nothing was saved")
    check(gpu_roles.save_amd_new(kit, True) is True and read().get("amd_new") is True and read()["studio"] == 1, "turned on, saved alone, the roles left as they were")
    gpu_roles.save(kit, {"studio": 0, "train": [1], "jobs": [0, 1]}, cards)
    gpu_roles.save_engine(kit, "vulkan")
    check(read().get("amd_new") is True and read()["studio"] == 0 and read()["engine"] == "vulkan" and gpu_roles.load(kit, cards)["amd_new"] is True,
          "a save of the cards or of the engine keeps it")
    check(gpu_roles.save_amd_new(kit, False) is False and "amd_new" not in read() and read()["engine"] == "vulkan", "turned off: the key goes, the engine stays")
    for wrong in (None, "true", 1):
        try:
            gpu_roles.save_amd_new(kit, wrong)
            check(False, "only true or false is taken")
        except ValueError:
            pass
    check("amd_new" not in read(), "only true or false is taken (400 from the lab)")
    gpu_roles.save_engine(kit, "auto")
    was = gpu_roles._running
    try:
        seen = []
        for env, exe in ((None, ""), ({"YUE2_ENGINE": "vulkan", "YUE2_AMD_NEW": "1"}, ""), ({"YUE2_ENGINE": "vulkan", "YUE2_AMD_NEW": "0"}, ""),
                         ({}, "/x/build/build-vulkan/yue-server"), ({"YUE2_ENGINE": "cuda", "YUE2_AMD_NEW": "1"}, "")):
            gpu_roles._running = lambda env=env, exe=exe: (env, exe)
            seen.append((gpu_roles.engine_now(), gpu_roles.amd_new_now()))
        check(seen == [(None, None), ("vulkan", True), ("vulkan", False), ("vulkan", False), ("cuda", None)],
              "what the running engine was started with: on, off, or nothing to say for another engine")
    finally:
        gpu_roles._running = was
    check(gpu_roles.kind_of({"YUE2_ENGINE": "vulkan"}, "/x/build/build-vulkan/yue-server") == "vulkan" and
          gpu_roles.kind_of({}, r"C:\RS\engine\vulkan\yue-server.exe".replace("\\", "/")) == "vulkan" and
          gpu_roles.kind_of({}, "/x/build/build-sycl/yue-server") == "sycl" and gpu_roles.kind_of({}, "/x/build/build/yue-server") == "cuda" and
          gpu_roles.kind_of({"YUE2_ENGINE": "cuda", "GGML_BACKEND": "CPU"}, "/x/build/build/yue-server") == "cpu",
          "the running engine's kind, from its YUE2_ENGINE or its folder")
    check(gpu_roles.engines(kit) == ["cpu"], "no engine here: the processor alone offered")
    script(kit / "build" / "build-vulkan" / "yue-server", "exit 0\n")
    script(kit / "engine" / "cuda" / ("yue-server" + K.EXE), "exit 0\n")
    check(gpu_roles.engines(kit) == ["cuda", "vulkan", "cpu"], "the engines this install has, built here or brought by the package")


# ── launcher/start.py over a made-up Windows package
def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


START_PY = next((p for p in (KIT / "heresy" / "root" / "launcher" / "start.py", KIT / "launcher" / "start.py") if p.is_file()), None)
if START_PY:
    keep_path = os.environ.get("PATH", "")
    start = load("ruach_start_under_test", START_PY)
    os.environ["PATH"] = keep_path                # start.py puts the package's runtime folders first: not ours to keep
    with tempfile.TemporaryDirectory(prefix="engine start Тест ") as t:
        root = Path(t)
        for k in ("cuda", "cpu"):
            script(root / "engine" / k / ("yue-server" + K.EXE), "exit 0\n")
        old_root = start.ROOT
        start.ROOT = root
        try:
            got = start.engine_choice({}, Asked(False))
            check(got[0] == "cpu" and got[1].parent.name == "cpu", "start.py, the 2.0.10 zip, no card: engine\\cpu, as 2686")
            got = start.engine_choice({}, Asked(True))
            check(got[0] == "cuda" and got[1].parent.name == "cuda", "start.py, the 2.0.10 zip, a card: engine\\cuda")
            script(root / "engine" / "vulkan" / ("yue-server" + K.EXE), FAKE_VK)
            got = start.engine_choice({"PROBE_SAYS": LVP.replace("llvmpipe (LLVM 20.1.2, 256 bits) (llvmpipe)", AMD), "PATH": keep_path}, Asked(False))
            check(got[0] == "vulkan" and got[1].parent.name == "vulkan" and got[3][0].startswith(AMD) and "beta" in got[4] and AMD + ")" in got[4],
                  "start.py, a package with engine\\vulkan, no NVIDIA card, an AMD GPU answers: engine\\vulkan, said")
            got = start.engine_choice({"PROBE_SAYS": "--device RuachProbe not found. Available: CPU\n", "PATH": keep_path}, Asked(False))
            check(got[0] == "cpu", "start.py: engine\\vulkan that sees no GPU is left alone, engine\\cpu sings")
            got = start.engine_choice({"YUE2_ENGINE": "cpu", "PATH": keep_path}, Asked(True))
            check(got[0] == "cpu" and got[2] == "CPU", "start.py: YUE2_ENGINE=cpu beside a card, as before")
            # HERESY 3540: start.py whole over this package: what its engine is started with
            import paths as P
            for f in (Path(P.at(P.ENGINE_YUE2, root)) / "YuE2-3B-Q8_0.gguf", Path(P.at(P.ENGINE_VAE, root)) / "YuE2-Vae-F32.gguf"):
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_text("x", encoding="utf-8")
            script(root / "engine" / "cpu" / ("yue-server" + K.EXE), SINGS)
            (root / "user").mkdir(exist_ok=True)
            (root / "lab").mkdir(exist_ok=True)
            for n in ("migrate_models.py", "gpu_guard.py"):
                (root / "lab" / n).write_text("", encoding="utf-8")

            def sung(saved, **env):
                (root / "user" / "gpus.json").write_text(json.dumps(saved), encoding="utf-8")
                e = {k: v for k, v in os.environ.items() if k not in ("YUE2_ENGINE", "YUE2_AMD_NEW", "GGML_BACKEND", "YUE2CPP_GPU", "YUE2CPP_DRY_RUN")}
                e.update(PROBE_SAYS=LVP.replace("llvmpipe (LLVM 20.1.2, 256 bits) (llvmpipe)", AMD), PYTHONPATH=str(LAB), **env)
                code = ("import importlib.util, sys; from pathlib import Path; s = importlib.util.spec_from_file_location('st', sys.argv[1]); m = importlib.util.module_from_spec(s); "
                        "s.loader.exec_module(m); m.ROOT = Path(sys.argv[2]); m.smi = lambda: None; m.default_model = None; sys.exit(m.main([]))")
                r = subprocess.run([sys.executable, "-c", code, str(START_PY), str(root)], capture_output=True, text=True, env=e, timeout=120)
                return r.stdout + r.stderr
            out = sung({"engine": "vulkan"})
            check("AMD_NEW=[0]" in out and "new paths are on" not in out, "start.py, Vulkan, nothing turned on: the engine is told 0")
            out = sung({"engine": "vulkan", "amd_new": True})
            check("AMD_NEW=[1]" in out and "  gpu          AMD's new paths are on" in out, "start.py, Engine → GPUs turned them on: told 1, said in the log")
            out = sung({"engine": "vulkan", "amd_new": True}, YUE2_AMD_NEW="0")
            check("AMD_NEW=[0]" in out, "start.py, YUE2_AMD_NEW=0 above the page's choice")
            out = sung({"engine": "cpu", "amd_new": True})
            check("AMD_NEW=[unset]" in out, "start.py, another engine: told nothing")
            for k in ("cuda", "cpu", "vulkan"):
                (root / "engine" / k / ("yue-server" + K.EXE)).unlink()
            script(root / "engine" / ("yue-server" + K.EXE), "exit 0\n")
            got = start.engine_choice({}, Asked(False))
            check(got[0] == "" and got[1] == root / "engine" / ("yue-server" + K.EXE), "start.py, the Mac package (engine/ alone): engine_bin's way, as before")
        finally:
            start.ROOT = old_root
else:
    print("skip  launcher/start.py (not here)")

# ── start.sh in a dry run over a made-up Studio
START_SH = next((p for p in (KIT / "heresy" / "root" / "start.sh", KIT / "start.sh") if p.is_file()), None)
PATHS_SH = next((p for p in (KIT / "heresy" / "root" / "launcher" / "paths.sh", KIT / "launcher" / "paths.sh") if p.is_file()), None)


def dry(root, smi_answers, env=None, run=False):
    b = root / "fakebin"
    if smi_answers:
        script(b / "nvidia-smi", 'case "$*" in *-L*) echo "GPU 0: NVIDIA GeForce RTX 3090 (UUID: GPU-x)";; '
                                 f'*query-gpu*) echo "NVIDIA GeForce RTX 3090, 1000, 24576, ${{SMI_CC:-8.6}}";; esac\nexit 0\n')
    else:
        script(b / "nvidia-smi", 'echo "NVIDIA-SMI has failed because it couldn\'t communicate with the NVIDIA driver" >&2; exit 9\n')
    e = {k: v for k, v in os.environ.items() if k not in ("YUE2_ENGINE", "YUE2_AMD_NEW", "GGML_BACKEND", "YUE2CPP_GPU", "YUE2CPP_BATCH", "CUDA_VISIBLE_DEVICES")}
    e.update(PATH=f"{b}:{e.get('PATH', '')}", YUE2CPP_DRY_RUN="" if run else "1", NO_COLOR="1", RUACH_CUDA_HOME=str(root / "no-cuda"), HOME=str(root))
    e.update(env or {})
    r = subprocess.run(["bash", str(root / "start.sh")], capture_output=True, text=True, env=e, timeout=120, cwd=str(root))
    return r.returncode, r.stdout + r.stderr


if START_SH and PATHS_SH and sys.platform != "win32":
    with tempfile.TemporaryDirectory(prefix="engine startsh Тест ") as t:
        root = Path(t)
        (root / "start.sh").write_text(START_SH.read_text(encoding="utf-8"), encoding="utf-8")
        (root / "launcher").mkdir()
        (root / "launcher" / "paths.sh").write_text(PATHS_SH.read_text(encoding="utf-8"), encoding="utf-8")
        (root / "lab").mkdir()
        (root / "lab" / "engine_kind.py").write_text((LAB / "engine_kind.py").read_text(encoding="utf-8"), encoding="utf-8")
        for n in ("venv_check.py", "migrate_models.py"):
            (root / "lab" / n).write_text("import sys\nsys.exit(0)\n", encoding="utf-8")
        (root / "lab" / "gpu_guard.py").write_text("print(0)\n", encoding="utf-8")
        import paths                              # the weights' places from the one source (test_paths.py)
        for f in (Path(paths.at(paths.ENGINE_YUE2, root)) / "YuE2-3B-Q8_0.gguf", Path(paths.at(paths.ENGINE_VAE, root)) / "YuE2-Vae-F32.gguf",
                  root / "build" / "tools" / "public" / "index.html", root / "VERSION"):
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text("x", encoding="utf-8")
        (root / "tmp").mkdir()
        (root / "outputs").mkdir()                # start.sh counts the Library under pipefail: a Studio always has it
        script(root / "build" / "build" / "yue-server", "exit 0\n")
        code, out = dry(root, True)
        check(code == 0 and "/build/build/yue-server " in out and "--max-batch 2" in out and not any(l.startswith("engine ") for l in out.splitlines()),
              "start.sh, the CUDA engine and an NVIDIA card: build/build, two songs a pass, nothing said of engines")
        code, out = dry(root, True, {"SMI_CC": "7.5"})
        check(code == 0 and "--fp16-matmul" in out, "start.sh, the CUDA engine on compute 7.5: FP16 matmul, as before")
        script(root / "build" / "build-vulkan" / "yue-server", FAKE_VK)
        code, out = dry(root, True, {"PROBE_SAYS": LVP.replace("llvmpipe (LLVM 20.1.2, 256 bits) (llvmpipe)", AMD)})
        check(code == 0 and "/build/build/yue-server " in out, "start.sh, a Vulkan engine beside, an NVIDIA card answers: still CUDA")
        code, out = dry(root, False, {"PROBE_SAYS": LVP.replace("llvmpipe (LLVM 20.1.2, 256 bits) (llvmpipe)", AMD)})
        check(code == 0 and "/build/build-vulkan/yue-server " in out and "--max-batch 1" in out and "the Vulkan engine, a beta" in out and AMD in out,
              "start.sh, no NVIDIA card, an AMD GPU answers the Vulkan engine: build-vulkan, one song a pass, said, the card named")
        code, out = dry(root, False, {"PROBE_SAYS": "--device RuachProbe not found. Available: CPU\n"})
        check(code == 0 and "/build/build/yue-server " in out and "sees no Vulkan GPU" in out, "start.sh, no GPU at all: the CUDA engine on the processor, as before, said")
        code, out = dry(root, True, {"YUE2_ENGINE": "vulkan", "SMI_CC": "7.5", "PROBE_SAYS": LVP.replace("llvmpipe (LLVM 20.1.2, 256 bits) (llvmpipe)", AMD)})
        check(code == 0 and "/build/build-vulkan/yue-server " in out and "--fp16-matmul" not in out,
              "start.sh, YUE2_ENGINE=vulkan beside an NVIDIA card of compute 7.5: build-vulkan, no FP16 matmul (the CUDA engine's)")
        (root / "user").mkdir()
        (root / "user" / "gpus.json").write_text(json.dumps({"studio": 0, "engine": "vulkan"}), encoding="utf-8")
        code, out = dry(root, True, {"PROBE_SAYS": LVP.replace("llvmpipe (LLVM 20.1.2, 256 bits) (llvmpipe)", AMD)})
        check(code == 0 and "/build/build-vulkan/yue-server " in out, "start.sh, Engine → GPUs → Compute engine: Vulkan, from user/gpus.json")
        # HERESY 3540: the engine itself started (a made-up one), what it is told
        says = {"PROBE_SAYS": LVP.replace("llvmpipe (LLVM 20.1.2, 256 bits) (llvmpipe)", AMD)}
        code, out = dry(root, False, says, run=True)
        check(code == 0 and "AMD_NEW=[0]" in out and "new paths are on" not in out, "start.sh, Vulkan, nothing turned on: the engine is told 0")
        code, out = dry(root, False, dict(says, YUE2_AMD_NEW="1"), run=True)
        check(code == 0 and "AMD_NEW=[1]" in out, "start.sh, YUE2_AMD_NEW=1 by hand")
        (root / "user" / "gpus.json").write_text(json.dumps({"studio": 0, "engine": "vulkan", "amd_new": True}), encoding="utf-8")
        code, out = dry(root, False, says, run=True)
        check(code == 0 and "AMD_NEW=[1]" in out and "AMD's new paths are on" in out, "start.sh, Engine → GPUs turned them on: told 1, said in the log")
        code, out = dry(root, False, dict(says, YUE2_AMD_NEW="0"), run=True)
        check(code == 0 and "AMD_NEW=[0]" in out and "new paths are on" not in out, "start.sh, YUE2_AMD_NEW=0 above the page's choice")
        script(root / "build" / "build" / "yue-server", SINGS)
        code, out = dry(root, True, {"YUE2_ENGINE": "cuda"}, run=True)
        check(code == 0 and "AMD_NEW=[unset]" in out, "start.sh, the CUDA engine: told nothing")
        (root / "user" / "gpus.json").write_text(json.dumps({"studio": 100}), encoding="utf-8")
        script(root / "build" / "build-sycl" / "yue-server", "exit 0\n")
        code, out = dry(root, True)
        check(code == 0 and "/build/build-sycl/yue-server " in out and "--max-batch 1" in out, "start.sh, an Arc given the Studio: SYCL, as 2029")
        (root / "lab" / "engine_kind.py").write_text("raise SystemExit(3)\n", encoding="utf-8")
        code, out = dry(root, True)
        check(code == 0 and "/build/build-sycl/yue-server " in out, "start.sh without a working engine_kind.py: the old rule (the Arc pick still SYCL)")
        (root / "user" / "gpus.json").unlink()
        code, out = dry(root, False)
        check(code == 0 and "/build/build/yue-server " in out, "and without it, no pick: the CUDA engine, as before")
else:
    print("skip  start.sh (not here, or Windows)")

print(f"\n{ok} passed")
