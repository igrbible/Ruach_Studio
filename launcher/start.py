#!/usr/bin/env python3
"""HERESY 2649 (Viktor 16.11.2026: «Виндоуз порт не должен уступить нашей Linux кухне ни на йоту»): start.sh's twin in Python, for the
native Windows Studio (and any machine without bash). Linux keeps start.sh; this one reads the same files and picks the same way:

  the card      user/gpus.json's «studio» (YUE2CPP_GPU overrides), checked by lab/gpu_guard.py (no heavy stranger, 8 GB free), else the
                freest that passes; a card past 0 named to the engine as GGML_BACKEND=CUDAn (CUDA_DEVICE_ORDER=PCI_BUS_ID)
  the backbone  YUE2CPP_QUANT, else settings.json's «model», else the Studio's default (HERESY 3140: YuE2-RS-FTW-4.6B at Q8_0, Q6_K, BF16,
                then RS-TW 2.0x0.75 and RS-FW 2.4x0.75 at the fullest quant here: lab/default_model.py's DEFAULTS), else m-a-p's own (BF16,
                Q8_0, Q6_K, Q5_K_M); a named one gone starts the default, said. Before it is read, once per Studio, an old default (or none)
                in settings.json is switched to the 4.6B and the page told (lab/default_model.py, as start.sh does)
  the decoders  RS x3 v2 first (the default), v3.1, v3.2, v1, then Standard; every other backbone present, by its file's name
  the rest      the transcriber pair (F32, the Q8_0 one beside it), SheetSage2-Refined, LoRAs, FP16 matmul on compute 7.x, the batch
  the engine    HERESY 2686: the Windows package brings two, engine\\cuda when nvidia-smi answers with a card, else engine\\cpu (YUE2_ENGINE=cpu
                or cuda chooses); else engine/ itself (the Mac package, an engine unpacked by hand), else what was built here (build/build).
                HERESY 3109 (issue #19): lab/engine_kind.py decides, as for start.sh: YUE2_ENGINE, else Engine → GPUs → Compute engine, else Auto;
                a package with engine\\vulkan (AMD and other Vulkan GPUs, a beta) tries it before engine\\cpu where no NVIDIA card answers
                and the Vulkan engine's own look finds a GPU. HERESY 3540: AMD's new, experimental paths go to that engine as YUE2_AMD_NEW,
                off unless Engine → GPUs → «AMD: new paths» (user/gpus.json «amd_new») or YUE2_AMD_NEW=1 turned them on

    python launcher/start.py            run the engine (its log in this window)
    python launcher/start.py --dry-run  print the command only (YUE2CPP_DRY_RUN=1 too)
Extra arguments go to yue-server (for example --keep-loaded).
"""
import json
import time
import os
import shutil
import socket
import subprocess
import sys
from pathlib import Path

ROOT = Path(os.path.abspath(__file__)).parent.parent   # not resolve(): in the dev Studio launcher/ is a link into heresy/root
sys.path.insert(0, str(ROOT / "lab"))
import paths  # noqa: E402  the weights' places, as launcher/paths.sh says them
try:
    import engine_kind  # noqa: E402  HERESY 3109: which engine, one decision with start.sh
except ImportError:     # a lab/ older than 3109 under this launcher: the engines picked as before, said at the start
    engine_kind = None
try:
    import default_model  # noqa: E402  HERESY 3140: the Studio's default backbone, one decision with start.sh
except ImportError:       # a lab/ older than 3140 under this launcher: the defaults as before
    default_model = None
import winx  # noqa: E402
winx.utf8_console()   # HERESY 2935: this window in UTF-8 (code page 866 garbled yue-server's Cyrillic in it), this script's output too
winx.runtime_path(ROOT)   # HERESY 2989: the Windows package's programs (runtime/ffmpeg, runtime/fluidsynth) first on PATH
NT = os.name == "nt"
EXE = ".exe" if NT else ""


def say(s=""):
    print(s, flush=True)


def jload(p, default=None):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def mark(step, words=""):
    """HERESY 3562: a step of this start into the file RUACH_START_LOG names, as start.sh writes them (lab/engine_start.py reads it); the engine goes on in
    it. Never in the way: a line that cannot be written is left out."""
    f = os.environ.get("RUACH_START_LOG")
    if f:
        try:
            with open(f, "a", encoding="utf-8", newline="\n") as h:
                h.write(f"{time.time():.3f}\t{step}\t{words}\n")
        except OSError:
            pass


def begin_marks(env):
    f = ROOT / "tmp" / f"engine-start-{env.get('YUE2CPP_PORT') or '7777'}.tsv"
    try:
        if f.is_file() and f.read_text(encoding="utf-8", errors="replace").rstrip("\n").rpartition("\n")[2].split("\t")[1:2] == ["ready"]:
            os.replace(f, str(f) + ".last")            # the last start that ended well: how long one usually takes
        f.write_text("", encoding="utf-8")
    except OSError:
        return
    env["RUACH_START_LOG"] = str(f)
    mark("begin", f"{os.getpid()} start.py")


def bb(name):
    """A backbone's file by its name (Q8_0, RS-TW-2.0x0.75-Q8_0, IRA-Q8_0), wherever under models/engine/ it lies."""
    return Path(paths.engine_gguf(f"YuE2-{name}.gguf" if name.startswith("RS-FTW-") or (name[:1].isdigit() and name.split("-", 1)[0].endswith("B")) else f"YuE2-3B-{name}.gguf", ROOT))   # HERESY 2660; 3129: <n.n>B-<name> of any grown size, RS-FTW-<size>-<quant>


def size(p):
    try:
        n = Path(p).stat().st_size
    except OSError:
        return "?"
    for u in ("B", "K", "M", "G", "T"):
        if n < 1024 or u == "T":
            return f"{n:.1f}{u}" if u not in ("B", "K") else f"{n:.0f}{u}"
        n /= 1024


def engine_bin(card=False):
    """The engine. HERESY 2686: the Windows package's engine\\cuda when a card answers (card), else its engine\\cpu; YUE2_ENGINE=cpu or
    cuda takes that one only. Then engine/ itself (the Mac package, an engine unpacked by hand), then build/build (Linux, built here) and
    the Windows build's folders."""
    want = os.environ.get("YUE2_ENGINE", "").strip().lower()
    kinds = (want,) if want in ("cpu", "cuda") else ("cuda", "cpu") if card else ("cpu", "cuda")
    for p in [ROOT / "engine" / k / f"yue-server{EXE}" for k in kinds] + [
              ROOT / "engine" / f"yue-server{EXE}", ROOT / "build" / "build" / f"yue-server{EXE}",
              ROOT / "build" / "build" / "Release" / f"yue-server{EXE}", ROOT / "build" / "build" / "bin" / f"yue-server{EXE}"]:
        if p.is_file():
            return p
    return ROOT / "engine" / kinds[0] / f"yue-server{EXE}" if NT else ROOT / "engine" / f"yue-server{EXE}"


def engine_choice(env, card):
    """HERESY 3109: (kind, binary, GGML_BACKEND to set, the Vulkan GPUs looked at, what to say) from lab/engine_kind.py over the package's
    engine/<kind> folders; card() asks nvidia-smi only when the decision needs it. Without those folders (the Mac package, an engine
    unpacked by hand, a build here) engine_bin's way as before, its kind empty."""
    if engine_kind is None:
        return "", engine_bin(card()), "", [], "lab/engine_kind.py is not here: the engine picked as before 3109 (no Vulkan)"
    bins = engine_kind.binaries(ROOT, package=True)
    if not bins:
        return "", engine_bin(card()), "", [], ""
    kind, gpus, why = engine_kind.choose(engine_kind.wanted(ROOT, env), {k: True for k in bins}, card,
                                         lambda: engine_kind.probe_vulkan(bins["vulkan"], env) if "vulkan" in bins else [])
    exe, backend = engine_kind.engine_for(kind, bins)
    return kind, exe or engine_bin(card()), backend, gpus, why


def smi():
    """nvidia-smi on PATH, or in Windows' System32; None without it (WSL's /usr/lib/wsl/lib went out with the WSL port, HERESY 2999)."""
    s = shutil.which("nvidia-smi")
    if not s and NT:
        c = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "nvidia-smi.exe"
        s = str(c) if c.is_file() else None
    return s


def card_answers(s):
    """HERESY 2686: nvidia-smi lists a card (a driver left behind without its card answers with an error, and gets the CPU engine)."""
    if not s:
        return False
    try:
        r = subprocess.run([s, "-L"], capture_output=True, text=True, timeout=30, encoding="utf-8", errors="replace")
    except (OSError, subprocess.SubprocessError):
        return False
    return r.returncode == 0 and "GPU " in r.stdout


def listen_host(env):
    """HERESY 2936 (Viktor 21.11.2026: «Для Windows по умолчанию только этот компьютер, конечно… Тогда запроса нет»): where the engine
    listens. On this computer alone (127.0.0.1) while user/access.json says «this computer only», and a first start on Windows or macOS
    writes that there, so neither system's firewall asks anything; private networks or a list, chosen in Engine → Security, on every
    address (0.0.0.0) from the next start, the firewall asking once. A broken file is private networks, as the engine reads it. Linux
    keeps start.sh (every address, the engine's gate deciding). YUE2CPP_HOST overrides."""
    if env.get("YUE2CPP_HOST"):
        return env["YUE2CPP_HOST"]
    p = Path(env.get("RUACH_ACCESS") or ROOT / "user" / "access.json")
    try:
        mode = json.loads(p.read_text(encoding="utf-8")).get("mode")
    except FileNotFoundError:
        if not (NT or sys.platform == "darwin"):
            return "0.0.0.0"                       # no decision yet: private networks, as the engine answers them
        try:
            p.parent.mkdir(parents=True, exist_ok=True)
            # HERESY 3014 (Viktor 25.11.2026, of the window «Who may open this Studio?» in his Windows VM: «Ты же сам предложил залочить
            # виндозную сборку под локалхост онли»; his 21.11: «Для Windows по умолчанию только этот компьютер… Тогда запроса нет»): the first
            # start's decision is written as made, so the page never asks; Engine → Security still changes it
            p.write_text(json.dumps({"mode": "local", "nets": [], "acknowledged": time.strftime("%Y-%m-%d %H:%M")}, indent=1) + "\n",
                         encoding="utf-8")
            say("  access       this computer only, written to user/access.json (a first start here: no firewall question); "
                "Engine → Security opens it to your network")
        except OSError as e:
            say(f"  access       user/access.json could not be written ({e}): this computer only all the same")
        return "127.0.0.1"
    except (OSError, ValueError, AttributeError):
        mode = "private"
    return "127.0.0.1" if mode == "local" else "0.0.0.0"


def main(argv):
    dry = "--dry-run" in argv or bool(os.environ.get("YUE2CPP_DRY_RUN"))
    extra = [a for a in argv if a != "--dry-run"]
    env = os.environ
    env["CUDA_DEVICE_ORDER"] = "PCI_BUS_ID"
    env["PYTHONUNBUFFERED"] = "1"
    env["TMPDIR"] = env["TMP"] = env["TEMP"] = str(ROOT / "tmp") if not NT else env.get("TEMP", str(ROOT / "tmp"))
    (ROOT / "tmp").mkdir(exist_ok=True)
    py = sys.executable

    env.pop("RUACH_START_LOG", None)
    if not dry:
        begin_marks(env)                                # HERESY 3562
    mark("environment")
    # HERESY 3021: .venv against the pins its installer took (launcher/setup_win.py's lists), silent when all is in place; a pin missing or at
    # another version put back, said in one line; a failed install stops nothing
    if (ROOT / "lab" / "venv_check.py").is_file():
        subprocess.run([py, str(ROOT / "lab" / "venv_check.py"), "--only", ".venv"], cwd=str(ROOT))
    # the weights moved into models/<room>/ once (an install of 2.0.6), before anything is read
    mark("files")
    subprocess.run([py, str(ROOT / "lab" / "migrate_models.py"), "--auto"], cwd=str(ROOT))
    mark("card")

    # the card (HERESY 1091, 1109, 1112, 1113)
    studio_gpu = env.get("YUE2CPP_GPU", "")
    if not studio_gpu:
        studio_gpu = str(int((jload(ROOT / "user" / "gpus.json", {}) or {}).get("studio", 0) or 0))
    if studio_gpu.isdigit() and int(studio_gpu) >= 100:
        studio_gpu = "0"                                # an Arc's index (SYCL is the Linux engine's for now)
    guard_say = ""
    s = smi()
    asked_cpu = (engine_kind.wanted(ROOT, env) if engine_kind and hasattr(engine_kind, "wanted") else env.get("YUE2_ENGINE", "").strip().lower()) == "cpu"
    answers = {}
    card = lambda: answers.setdefault("card", card_answers(s))   # noqa: E731  nvidia-smi asked once, and only when needed
    kind, binp, backend, vk_gpus, kind_say = engine_choice(env, card)
    cpu_engine = kind == "cpu" or (not kind and binp.parent.name == "cpu")   # HERESY 2686: the package's CPU engine takes no card, so no guard and no CUDAn
    vulkan = kind == "vulkan"                           # HERESY 3109: nor the Vulkan engine, which counts its devices its own way
    if backend:
        env["GGML_BACKEND"] = backend
    elif vulkan and env.get("GGML_BACKEND", "") and not env["GGML_BACKEND"].startswith(("Vulkan", "CPU")):
        env.pop("GGML_BACKEND")                         # a CUDAn left from another start names no Vulkan device
    env["YUE2_ENGINE"] = kind or env.get("YUE2_ENGINE", "")   # the engine's environment says what it is (lab/gpu_roles.py reads it)
    amd_new = vulkan and hasattr(engine_kind, "amd_new") and engine_kind.amd_new(ROOT, env)   # HERESY 3540: as start.sh hands it over
    if vulkan:
        env["YUE2_AMD_NEW"] = "1" if amd_new else "0"
    # HERESY 3574, as start.sh has it: a run of the processor alone (an empty CUDA_VISIBLE_DEVICES, GGML_BACKEND=CPU, the CPU engine) asks no card, and is
    # not told that GPU0 may run out of memory
    hidden = env.get("CUDA_VISIBLE_DEVICES", "all") == "" or env.get("GGML_BACKEND", "").startswith("CPU")
    on_gpu = not hidden and not cpu_engine and not vulkan
    card_here = bool(s) and card()
    if not env.get("YUE2CPP_GPU") and s and on_gpu:
        r = subprocess.run([py, str(ROOT / "lab" / "gpu_guard.py"), "--pick", studio_gpu or "0", "8000"], capture_output=True, text=True, encoding="utf-8", errors="replace")
        pick, told = r.stdout.strip(), r.stderr.strip()
        if pick and pick != (studio_gpu or "0"):
            guard_say, studio_gpu = f"GPU{studio_gpu or 0} did not pass the guard; GPU{pick} instead · {told}", pick
        elif not pick:
            guard_say = f"no card passes the guard; GPU{studio_gpu or 0} all the same, it may run out of memory · {told}"
    if studio_gpu and studio_gpu != "0" and not env.get("GGML_BACKEND") and not cpu_engine and not vulkan:
        env["GGML_BACKEND"] = "CUDA" + studio_gpu

    if hidden or cpu_engine or not (vulkan or card_here or sys.platform == "darwin"):
        mark("on", "processor")                         # HERESY 3601: the page names no card where none sings
    mark("model")
    port = env.get("YUE2CPP_PORT", "7777")
    batch = env.get("YUE2CPP_BATCH", "1" if vulkan else "2")   # HERESY 3109: one song a pass on the Vulkan beta, as on the Arc

    # the backbone (HERESY 1794, 2065, 2183; 3140: the 4.6B, and the update's switch to it once, before settings.json is read)
    if default_model:
        try:
            line = default_model.words(ROOT, default_model.migrate(ROOT))
            if line:
                say(line)
        except OSError as e:                        # said, never a silent gap; the Studio starts all the same
            say(f"the switch to the Studio's new default did not run: {e}")
    quant = env.get("YUE2CPP_QUANT", "") or str((jload(ROOT / "settings.json", {}) or {}).get("model") or "")

    def studio_default():
        if default_model:
            return default_model.studio_default(ROOT)
        for m in ("RS-TW-2.0x0.75", "RS-FW-2.4x0.75"):
            for q in ("BF16", "Q8_0", "Q6_K"):
                if bb(f"{m}-{q}").is_file():
                    return f"{m}-{q}"
        return ""
    if not quant:
        quant = studio_default()
    if quant and not bb(quant).is_file():
        wanted, quant = quant, studio_default() or quant
        if quant != wanted:
            say(f"no {bb(wanted).name}: using {quant}, the Studio's default")
    if not quant or not bb(quant).is_file():
        wanted = quant
        quant = next((q for q in ("BF16", "Q8_0", "Q6_K", "Q5_K_M") if bb(q).is_file()), "") or wanted or "BF16"
        if wanted and quant != wanted:
            say(f"no {bb(wanted).name}: using {quant}")

    model = bb(quant)
    vae_dir, misc = Path(paths.at(paths.ENGINE_VAE, ROOT)), Path(paths.at(paths.MISC, ROOT))
    vae = vae_dir / "YuE2-Vae-F32.gguf"
    outputs = ROOT / "outputs"
    transcriber = misc / "SheetSage2-F32.gguf"
    if not (transcriber.is_file() and (misc / "MERT-v2-FullSong-F32.gguf").is_file()):
        transcriber = misc / "SheetSage2-Q8_0.gguf"
    if not transcriber.is_file():
        transcriber = misc / "SheetSage2-F32.gguf"
    small = misc / "SheetSage2-Q8_0.gguf" if (transcriber.name == "SheetSage2-F32.gguf" and (misc / "SheetSage2-Q8_0.gguf").is_file()
                                              and (misc / "MERT-v2-FullSong-Q8_0.gguf").is_file()) else None
    missing = [p for p in (binp, model, vae) if not p.is_file()]
    for p in missing:
        say(f"missing {p.relative_to(ROOT) if ROOT in p.parents else p}")
    if missing:
        mark("fail", "missing " + (str(missing[0].relative_to(ROOT)) if ROOT in missing[0].parents else missing[0].name))
        say("the engine comes with the package (engine\\cuda and engine\\cpu on Windows, engine\\vulkan beside them in a package that brings it, engine/ on a Mac), the models from the installer or Engine -> Models")
        return 1

    host = listen_host(env)                            # HERESY 2936: this computer alone on Windows and macOS until Engine → Security opens it
    args = ["--host", host, "--port", port, "--model", f"{quant}={model}"]
    # HERESY 3449 (the 2.2.0 Windows soak: a CPU song on the 4.6B decoded by x3 v1 with x3 v2 beside it): the order of start.sh since 3431,
    # Viktor 13.12.2026 «1. U1+D256… 2. x3-v2 (нейтральный стабильный) 3. x3-v3.1»: the first --vae is the engine's default decoder, x3 v2
    # when it is here (HERESY 3597: on every card, the 256 chain only where it is chosen); then v3.1, v3.2, v1
    for rs in ("v2", "v3.1", "v3.2", "v1"):
        f = vae_dir / f"YuE2-VAE-RS-x3_{rs}-F32.gguf"
        if f.is_file():
            args += ["--vae", f"rs-x3-{rs}={f}"]
    if not (vae_dir / "YuE2-VAE-RS-x3_v2-F32.gguf").is_file():   # HERESY 3597: an update that fetched nothing sings with what is here, and says so
        say("RS x3 v2, the Studio's decoder, is not here: " + (args[args.index("--vae") + 1].split("=")[0] if "--vae" in args else "standard") + " decodes the songs; Engine -> Models brings it (0.8 GB)")
    args += ["--vae", f"standard={vae}", "--outputs", str(outputs), "--max-batch", batch, "--settings", str(ROOT / "settings.json")]
    models = [f"{quant} {size(model)} starts"]
    others = ["BF16", "Q8_0", "Q6_K", "Q5_K_M"]
    for f in paths.backbones(ROOT):                     # HERESY 1490, 2330: every merge present, by its file's name
        n = Path(f).name
        n = n[len("YuE2-3B-"):] if n.startswith("YuE2-3B-") else n[len("YuE2-"):] if n.startswith("YuE2-") else n   # HERESY 2660: «4.6B-X»
        n = n[:-5] if n.endswith(".gguf") else n
        if "-" in n:
            others.append(n)
    for q in others:
        if q != quant and bb(q).is_file():
            args += ["--model", f"{q}={bb(q)}"]
            models.append(f"{q} {size(bb(q))}")

    # the card's name, memory and compute capability; FP16 matmul on compute 7.x (RTX 20, Volta)
    gpu_name = cc = smi_said = ""
    gpu_used = gpu_total = 0.0
    if s:
        r = subprocess.run([s, "-i", studio_gpu or "0", "--query-gpu=name,memory.used,memory.total,compute_cap", "--format=csv,noheader,nounits"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        line = (r.stdout.strip().splitlines() or [""])[0]
        parts = [x.strip() for x in line.split(",")]
        try:
            gpu_used, gpu_total = float(parts[1]), float(parts[2])
            gpu_name, cc = parts[0], parts[3]
        except (IndexError, ValueError):                # HERESY 3574: a driver that does not answer says so on the same line («Failed to initialize NVML…»):
            gpu_used, smi_said = 0.0, line               # its words, never a card's name and never «no NVIDIA GPU found»
    fp16 = env.get("YUE2CPP_FP16_MATMUL", "auto")
    if fp16 == "auto":
        fp16 = "1" if (on_gpu and cc.startswith("7.")) else "0"
    if fp16 == "1":
        args.append("--fp16-matmul")

    loras = ROOT / "loras"
    if loras.is_dir():
        args += ["--loras", str(loras)]
    mert = misc / ("MERT-v2-FullSong-" + transcriber.name.rsplit("-", 1)[-1])
    if transcriber.is_file() and mert.is_file() and transcriber.stat().st_size < 500_000_000:
        args += ["--transcriber", str(transcriber)]
        if small:
            args += ["--transcriber-small", str(small)]
        refined = misc / "SheetSage2-Refined-F16.gguf"
        if refined.is_file():
            args += ["--transcriber-refined", str(refined)]

    # what this start is, said as start.sh says it
    try:
        lan = socket.gethostbyname(socket.gethostname())
    except OSError:
        lan = "127.0.0.1"
    version = (ROOT / "VERSION").read_text(encoding="utf-8").strip() if (ROOT / "VERSION").is_file() else "?"
    if host.startswith("127."):                         # HERESY 2936
        say(f"Ruach Studio {version} · {ROOT.name}  http://127.0.0.1:{port}")
        say(f"The Studio's port: {port}  · this computer only: http://127.0.0.1:{port}  · Engine → Security opens it to your network")
    else:
        say(f"Ruach Studio {version} · {ROOT.name}  http://{lan}:{port}")
        say(f"The Studio's port: {port}  · this machine: http://127.0.0.1:{port}  · your network: http://{lan}:{port}")
    if guard_say:
        say("guard " + guard_say)
    if kind_say:                                        # HERESY 3109: why this engine, when it is not the plain one
        say("engine " + kind_say)
    if vulkan and not env.get("GGML_BACKEND", "").startswith("CPU"):   # HERESY 3109: issue #19, the beta a tester reports from
        say("  gpu          " + (vk_gpus[0] if vk_gpus else "no Vulkan GPU seen: the processor") +
            " · Vulkan (beta, no guarantees; reports to github.com/igrbible/Ruach_Studio/issues/19)")
        if amd_new:                                     # HERESY 3540; «gpu» first, so the Tester's report takes the line too
            say("  gpu          AMD's new paths are on (experimental; Engine → Hardware → GPUs turns them off)")
    elif gpu_name and on_gpu:
        say(f"  gpu          {gpu_name} · {gpu_used / 1024:.1f} of {gpu_total / 1024:.1f} GiB in use · compute {cc}")
    elif gpu_name and not on_gpu or smi_said and (hidden or asked_cpu):
        say("  gpu          hidden: this run uses the CPU (" + ("the CPU engine, YUE2_ENGINE=cpu" if cpu_engine else
                                                               "GGML_BACKEND=CPU or an empty CUDA_VISIBLE_DEVICES") + ")")
    elif sys.platform == "darwin":
        say("  gpu          Apple GPU (Metal) · memory shared with macOS")
    elif smi_said:
        say(f"  gpu          NVIDIA's driver does not answer: {smi_said} · what the engine computes on, its own lines below say")
    else:
        say("  gpu          no NVIDIA GPU found: runs on the CPU (slow)")
    if fp16 == "1":
        say(f"  matmul       FP16 tensor cores (compute {cc} has no BF16 tensor cores; YUE2CPP_FP16_MATMUL=0 turns it off)")
    say("  backbones    " + ", ".join(models))
    shown = binp.parent.name if binp.parent.name in ("cuda", "vulkan", "cpu") else ""   # HERESY 2686: which of the package's engines runs (3109: three)
    say("  engine       " + (f"engine{os.sep}{shown} · " if shown else "") + "up to " + (f"{batch} songs" if batch != "1" else "1 song") + " per pass")
    page = ROOT / "build" / "tools" / "public" / "index.html"
    env["RUACH_PAGE"] = str(page)
    if not page.is_file():
        say("the page is missing (build/tools/public/index.html): the Windows package brings it built")
    cmd = [str(binp)] + args + extra
    if dry:
        say(subprocess.list2cmdline(cmd) if NT else " ".join(cmd))
        return 0
    try:                                                # HERESY 2936: where it listens, for Engine → Security's words (lab/listen.py)
        (ROOT / "tmp" / "engine-listen.json").write_text(json.dumps({"host": host, "port": int(port), "pid": os.getpid()}) + "\n", encoding="utf-8")
    except (OSError, ValueError):
        pass
    os.chdir(str(ROOT))
    mark("engine", f"{quant} {size(model)}")
    if NT:                                              # Windows has no exec: the engine runs as this script's child, its exit is ours
        return subprocess.call(cmd, env=env)
    os.execvpe(cmd[0], cmd, env)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
