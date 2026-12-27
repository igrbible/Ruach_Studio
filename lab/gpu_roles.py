"""HERESY 1091 (Viktor, 02.10.2026): which card does what. The Studio's synthesis runs on one card (start.sh
reads it from here); training only on the cards given to training; the lab's other jobs (the listener,
Whisper, stems, remaster, upscale) only on theirs. While a run trains on the Studio's own card, the page
does not start a synthesis: one card, one heavy job.

    user/gpus.json   {"studio": 0, "train": [1, 2], "jobs": [0, 1, 2], "limits": {"0": 14336}}

HERESY 1294 (Viktor 10.10.2026: «ползунка для выбора лимита VRAM по GPU»): "limits", MiB a card, the most the Studio's work may
hold on it (a laptop's desktop and browser keep the rest); a card without one has its whole memory. The page's Auto sets the
engine's knobs for the Studio card's limit; the guard (gpu_guard.py) gives a card to a job only when the job fits under it.

Defaults when the file is missing: the Studio on GPU0; training on every other card, or on GPU0 too when
it is the only one (then synthesis waits while it trains); jobs on every card.

HERESY 3109 (issue #19; Viktor 28.11.2026: «Можем как бета поддержку закоммитить в main и пусть чел потестит для следующего среза»): "engine",
the Studio's compute engine as Engine → GPUs → Compute engine chose it (auto, cuda, sycl, vulkan, cpu; lab/engine_kind.py reads it for start.sh
and launcher/start.py); kept by a save of the cards that does not name it, and saved alone by save_engine (a machine with no CUDA card has no roles
to save).

HERESY 3540 (Viktor 26.12.2026: «предусмотри экспериментальный переключатель в движке»): "amd_new": true, Engine → GPUs → «AMD: new paths»: what
changes an AMD card's speed or bits in the Vulkan engine; kept and saved as the engine is, absent when off."""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import winx                         # HERESY 2934: the engine found and read without systemd and /proc
import engine_kind                  # HERESY 3109: the compute engines and the choice among them


def path(kit):
    return Path(kit) / "user" / "gpus.json"


def indices(cards):
    return [c["index"] for c in cards] if isinstance(cards, list) else []


def defaults(cards):
    ids = indices(cards) or [0]
    studio = 0 if 0 in ids else ids[0]
    others = [i for i in ids if i != studio]
    return {"studio": studio, "train": others or [studio], "jobs": ids}


_LAST = {}                                           # HERESY 1430: the last user/gpus.json read whole


def load(kit, cards):
    roles = defaults(cards)
    try:
        saved = json.loads(Path(path(kit)).read_text(encoding="utf-8"))
        if not isinstance(saved, dict):
            raise ValueError("not an object")
        _LAST.clear()
        _LAST.update(saved)
    except FileNotFoundError:
        saved = {}                                   # never set: the defaults
    except (OSError, ValueError) as e:               # HERESY 1430: written by hand and broken: the roles read before, said
        print(f"[lab] {path(kit)} unreadable ({e}): " + ("keeping the roles read before" if _LAST else "the defaults: every card for the lab's jobs"),
              file=sys.stderr, flush=True)
        saved = dict(_LAST)
    ids = indices(cards)
    if isinstance(saved.get("studio"), int) and (not ids or saved["studio"] in ids or saved["studio"] >= ARC_BASE):   # HERESY 2029: an Arc too
        roles["studio"] = saved["studio"]
    for role in ("train", "jobs"):
        if isinstance(saved.get(role), list):
            keep = [i for i in saved[role] if isinstance(i, int) and (not ids or i in ids)]
            if keep:
                roles[role] = keep
    roles["limits"] = _limits(saved.get("limits"), cards)   # HERESY 1294
    roles["engine"] = _engine(saved.get("engine"))           # HERESY 3109
    roles["amd_new"] = saved.get("amd_new") is True          # HERESY 3540
    return roles


def _engine(v):
    """HERESY 3109: a compute engine's name as engine_kind knows it, else auto."""
    v = str(v or "").strip().lower()
    return v if v in engine_kind.KINDS else "auto"


def _saved(kit, key):
    """What user/gpus.json has under a key; a broken file: what it had when it was last read whole."""
    try:
        got = json.loads(Path(path(kit)).read_text(encoding="utf-8"))
        return got.get(key) if isinstance(got, dict) else None
    except (OSError, ValueError):
        return _LAST.get(key)


def _write(kit, out):
    path(kit).parent.mkdir(parents=True, exist_ok=True)
    tmp = path(kit).with_suffix(".json.part")
    with open(tmp, "w", encoding="utf-8") as fh:   # HERESY 2083: written whole and on the disk before it takes the file's place
        fh.write(json.dumps(out, indent=1))
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, path(kit))


def save_engine(kit, engine):
    """HERESY 3109: the compute engine alone into user/gpus.json, the cards' roles in it left as they are (written by hand and broken: the
    engine alone, said). The Studio takes it at its next start."""
    v = str(engine or "").strip().lower()
    if v != "auto" and v not in engine_kind.KINDS:
        raise ValueError(f"engine: one of auto, {', '.join(engine_kind.KINDS)}")
    return _engine(_save_alone(kit, "engine", None if v == "auto" else v, "the compute engine").get("engine"))


def save_amd_new(kit, on):
    """HERESY 3540: AMD's new paths on or off, alone into user/gpus.json as the engine is; off takes the key out. From the next start."""
    if not isinstance(on, bool):
        raise ValueError("on: true or false")
    return _save_alone(kit, "amd_new", on or None, "AMD's new paths").get("amd_new") is True


def _save_alone(kit, key, value, what):
    try:
        out = json.loads(Path(path(kit)).read_text(encoding="utf-8"))
        if not isinstance(out, dict):
            raise ValueError("not an object")
    except FileNotFoundError:
        out = {}
    except (OSError, ValueError) as e:
        print(f"[lab] {path(kit)} unreadable ({e}): {what} saved alone", file=sys.stderr, flush=True)
        out = {}
    if value is None:
        out.pop(key, None)
    else:
        out[key] = value
    _write(kit, out)
    return out


def engines(kit):
    """HERESY 3109: the compute engines this install has (built here or brought by the Windows package); the processor always, as any engine
    computes on it."""
    have = set(engine_kind.binaries(kit)) | set(engine_kind.binaries(kit, package=True))
    return [k for k in engine_kind.KINDS if k in have or k == "cpu"]


def _limits(got, cards):
    """{"0": MiB} kept for the cards there are, each between 4 GiB and the card's own size (its size or more: no limit)."""
    total = {c["index"]: c.get("total_mb") for c in cards} if isinstance(cards, list) else {}
    out = {}
    for k, v in (got.items() if isinstance(got, dict) else []):
        try:
            i, mb = int(k), int(v)
        except (TypeError, ValueError):
            continue
        if total and i not in total and i < ARC_BASE:   # HERESY 2029: an Arc's limit kept (its size is the lab's to know)
            continue
        if mb < 4096 or (total.get(i) and mb >= total[i]):
            continue
        out[str(i)] = mb
    return out


def save(kit, data, cards, arc=()):
    ids = indices(cards)
    studio = data.get("studio")
    if not isinstance(studio, int) or (ids and studio not in ids and studio not in arc):   # HERESY 2029: an Intel card may hold the Studio
        raise ValueError(f"the Studio needs one card of {ids + list(arc)}")
    out = {"studio": studio}
    for role in ("train", "jobs"):
        got = data.get(role)
        if not isinstance(got, list) or not got or any(not isinstance(i, int) or (ids and i not in ids) for i in got):
            raise ValueError(f"{role}: give it at least one card of {ids}")
        out[role] = sorted(set(got))
    out["limits"] = _limits(data.get("limits"), cards)       # HERESY 1294: a card's VRAM limit, MiB
    eng = _engine(data["engine"]) if "engine" in data else _engine(_saved(kit, "engine"))   # HERESY 3109: kept when the page does not name it
    if eng != "auto":
        out["engine"] = eng
    if _saved(kit, "amd_new") is True:                       # HERESY 3540: kept too
        out["amd_new"] = True
    _write(kit, out)
    return out


ARC_BASE = 100   # HERESY 1680: the Intel cards' indices (gpu_live), past any CUDA card's


def studio_now():
    """The card the running studio computes on, or None when it is not running: GGML_BACKEND=CUDAn names it
    (HERESY 1109), an older start's CUDA_VISIBLE_DEVICES did; neither means the first card, the engine's own choice.
    The saved choice may wait for a restart."""
    try:
        if shutil.which("systemctl"):
            pid = subprocess.run(["systemctl", "--user", "show", "-p", "MainPID", "--value", "ruach-studio"],
                                 capture_output=True, text=True, timeout=10, encoding="utf-8", errors="replace").stdout.strip()
        else:                                          # HERESY 2934: no systemd (RuachStudio.exe on Windows, macOS): the engine is who listens on its port
            pid = str(winx.listener_pid(int(os.environ.get("YUE2CPP_PORT") or 7777)) or "")
        if not pid or pid == "0":
            return None
        env = {k.encode(): v.encode() for k, v in winx.proc_environ(pid).items()}   # HERESY 2934: /proc on Linux, psutil elsewhere
        # HERESY 1680: a studio on the Intel Arc (start.sh's YUE2_ENGINE=sycl, or the SYCL engine alone, 1656) computes on no CUDA card: the
        # Arc's index, so a run training on GPU0 never makes its syntheses wait and the live graphs frame the Arc
        try:
            exe = os.readlink(f"/proc/{pid}/exe") if winx.PROC else winx.proc_exe(pid)   # HERESY 2934
        except OSError:
            exe = ""
        if not winx.PROC and (sys.platform == "darwin" or os.path.basename(os.path.dirname(exe)).lower() == "cpu"):
            return None                                # HERESY 2934: the Windows package's engine\cpu, a Mac's Metal engine: no CUDA card of ours
        if "build-vulkan" in exe or os.path.basename(os.path.dirname(exe)).lower() == "vulkan" or env.get(b"YUE2_ENGINE", b"").strip() == b"vulkan":
            return None                                # HERESY 3109: the Vulkan engine (beta) holds no CUDA card of ours by its index
        if "build-sycl" in exe or env.get(b"YUE2_ENGINE", b"").strip() == b"sycl":
            sel = env.get(b"ONEAPI_DEVICE_SELECTOR", b"").decode().strip()      # HERESY 2029: level_zero:N is the N-th Intel card
            n = sel.split(":", 1)[1] if sel.startswith("level_zero:") else ""
            return ARC_BASE + (int(n) if n.isdigit() else 0)
        backend = env.get(b"GGML_BACKEND", b"").decode().strip()
        if backend.startswith("CUDA") and backend[4:].isdigit():
            return int(backend[4:])
        if backend:                                    # CPU, Vulkan…: no CUDA card of ours
            return None
        old = env.get(b"CUDA_VISIBLE_DEVICES")
        if old is not None:
            v = old.decode().split(",")[0].strip()
            return int(v) if v.isdigit() else None
        return 0
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def engine_now():
    """HERESY 3109: the compute engine the running Studio is (cuda, sycl, vulkan, cpu; metal on a Mac), or None when it is not running: what
    start.sh or launcher/start.py put in its YUE2_ENGINE, else read from its binary's folder."""
    env, exe = _running()
    return None if env is None else kind_of(env, exe)


def amd_new_now():
    """HERESY 3540: whether the running Studio's Vulkan engine was started with AMD's new paths; None when it is not running or not that engine."""
    env, exe = _running()
    return None if env is None or kind_of(env, exe) != "vulkan" else str(env.get("YUE2_AMD_NEW") or "").strip() not in ("", "0")


def _running():
    """The running Studio's environment and its binary's path, or (None, "")."""
    try:
        if shutil.which("systemctl"):
            pid = subprocess.run(["systemctl", "--user", "show", "-p", "MainPID", "--value", "ruach-studio"],
                                 capture_output=True, text=True, timeout=10, encoding="utf-8", errors="replace").stdout.strip()
        else:
            pid = str(winx.listener_pid(int(os.environ.get("YUE2CPP_PORT") or 7777)) or "")
        if not pid or pid == "0":
            return None, ""
        env = winx.proc_environ(pid)
        try:
            exe = os.readlink(f"/proc/{pid}/exe") if winx.PROC else winx.proc_exe(pid)
        except OSError:
            exe = ""
    except (OSError, ValueError, subprocess.SubprocessError):
        return None, ""
    return env or {}, exe


def kind_of(env, exe):
    """HERESY 3109: the engine's kind from its environment and its binary's path."""
    said = str((env or {}).get("YUE2_ENGINE") or "").strip().lower()
    if said in engine_kind.KINDS:
        return "cpu" if str((env or {}).get("GGML_BACKEND") or "").startswith("CPU") else said
    folder = os.path.basename(os.path.dirname(str(exe or ""))).lower()
    if sys.platform == "darwin":
        return "metal"
    if "build-sycl" in str(exe):
        return "sycl"
    if "build-vulkan" in str(exe) or folder == "vulkan":
        return "vulkan"
    if folder == "cpu" or str((env or {}).get("GGML_BACKEND") or "").startswith("CPU"):
        return "cpu"
    return "cuda"
