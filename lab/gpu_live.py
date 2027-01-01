"""HERESY 1264 (Viktor 09.10.2026: «Добавь в страничку Engine в GPUs секцию под каждым btop-like монитор утилизации/VRAM usage в
реальном времени»; «btop ересь можно прикрутить и к фрейму лога сервера… живая шкала активных GPU, где главная карта особо
обрамлена. Пометки над блоками графов — какая роль карты»): the cards' load and memory second by second, for the page's live graphs.

One nvidia-smi in its loop mode (-lms 1000) while a page looks, ended a minute after the last look: each card's utilization, memory
used and total, temperature and power, the last two minutes kept. Without nvidia-smi the answer says so, and the page shows no graph.
HERESY 1680: the Intel cards beside it, from the kernel itself. HERESY 3114: the cards neither sees (an AMD card on Linux, any card on Windows, a
Vulkan GPU of the engine's), from gpu_other.py, where no NVIDIA card answers or the engine runs on Vulkan; others() lists them for the rest of the lab.
"""
from pathlib import Path
import collections
import glob
import json
import os
import shutil
import subprocess
import threading
import time
import urllib.request

import gpu_other   # HERESY 3114: the cards nvidia-smi and the Intel reader do not see
import winx   # HERESY 2934

KEEP = 120                       # samples a card keeps: four minutes at one every two seconds (HERESY 1625; two minutes at one a second before)
IDLE = 60                        # seconds without a look before the sampler stops
QUERY = "index,name,utilization.gpu,memory.used,memory.total,temperature.gpu,power.draw"
LOCK = threading.Lock()
RING = {}                        # card -> deque of [t, util %, used MB, total MB, °C, W]
NAMES = {}
STATE = {"running": False, "asked": 0.0, "error": ""}


def _num(s):
    s = s.strip()
    try:
        return float(s)
    except ValueError:
        return None              # [N/A], [Not Supported]: a card that does not say


def _run():
    try:
        p = subprocess.Popen(["nvidia-smi", "--query-gpu=" + QUERY, "--format=csv,noheader,nounits", "-lms", "2000"],
                             stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, bufsize=1, encoding="utf-8", errors="replace")
    except OSError as e:                               # HERESY 2934: no «[WinError 2]» in the words
        STATE.update(running=False, error=winx.NO_NVSMI if isinstance(e, FileNotFoundError) else f"nvidia-smi did not start ({winx.said(e)})")
        return
    read, words = 0, ""
    try:
        for line in p.stdout:
            parts = line.split(",")
            if len(parts) < 7:
                words = words or line.strip()          # HERESY 3574: a driver that does not answer says so here, and the graphs were empty without a word
                continue
            try:
                i = int(parts[0])
            except ValueError:
                continue
            row = [round(time.time(), 2)] + [_num(x) for x in parts[2:7]]
            read, STATE["error"] = read + 1, ""        # 3574: cleared by a row, not by each try: the page kept losing the words
            with LOCK:
                NAMES[i] = parts[1].strip()
                RING.setdefault(i, collections.deque(maxlen=KEEP)).append(row)
            if time.time() - STATE["asked"] > IDLE:
                break                                   # nobody looks any more
    finally:
        try:
            p.terminate()
            p.wait(timeout=5)
        except (OSError, subprocess.SubprocessError):
            pass
        winx.end_proc(p)                                # HERESY 3469: killed past its five seconds, its pipe closed
        if not read and words:
            STATE["error"] = winx.NO_CARDS if "no devices were found" in words.lower() else "nvidia-smi did not answer: " + words[:200]
        STATE["running"] = False


# HERESY 1680 (Viktor 21.10.2026: «В Engine>Hardware вообще реально прикрутить метрику Arc карт ка у нас с CUDA? Знаю, что текущая версия xpu-smi
# - полнейшее говно»): the Intel cards (xe, i915) sampled from the kernel itself every two seconds, in the same rows as nvidia-smi's: the busiest
# engine class's share of time over every client of the card (DRM fdinfo: drm-cycles over drm-total-cycles, per engine of the class), the memory
# the clients hold on it (drm-resident-vram0), the package's temperature and the card's power (its energy counter over the interval) from hwmon;
# the name and the memory's size from xpu-smi once (its live numbers are N/A). Indices from ARC_BASE, past any CUDA card's.
ARC_BASE = 100
XE = {"cards": None, "at": 0.0, "fds": [], "fds_at": 0.0, "running": False}


def _xe_cards():
    """The Intel cards with sensors of their own: [(index, bdf, hwmon dir, name, total MB)], looked for again every five minutes."""
    if XE["cards"] is not None and time.time() - XE["at"] < 300:
        return XE["cards"]
    out = []
    for card in sorted(glob.glob("/sys/class/drm/card[0-9]*")):
        if "-" in os.path.basename(card):
            continue                                    # a connector, not a card
        dev = os.path.join(card, "device")
        try:
            drv = os.path.basename(os.path.realpath(os.path.join(dev, "driver")))
            vendor = Path(os.path.join(dev, "vendor")).read_text(encoding="utf-8").strip()
        except OSError:
            continue
        hw = sorted(glob.glob(os.path.join(dev, "hwmon", "hwmon*")))
        if drv not in ("xe", "i915") or vendor != "0x8086" or not hw:
            continue                                    # an integrated GPU has no sensors of its own
        bdf = os.path.basename(os.path.realpath(dev))
        name, total = "Intel GPU", None
        try:
            d = json.loads(subprocess.run(["xpu-smi", "discovery", "-d", bdf, "-j"], capture_output=True, text=True, timeout=20, encoding="utf-8", errors="replace").stdout or "{}")
            name = d.get("device_name") or name
            total = round(int(d["memory_physical_size_byte"]) / 2 ** 20) if d.get("memory_physical_size_byte") else None
        except (OSError, ValueError, subprocess.SubprocessError):
            pass
        out.append((ARC_BASE + len(out), bdf, hw[0], name, total))
    XE.update(cards=out, at=time.time())
    return out


def _drm_fds():
    """Every DRM file this user's processes hold, as their fdinfo paths; looked for again every ten seconds."""
    if time.time() - XE["fds_at"] < 10:
        return XE["fds"]
    out = []
    for fd in glob.glob("/proc/[0-9]*/fd/*"):
        try:
            if os.readlink(fd).startswith("/dev/dri/"):
                out.append(fd.replace("/fd/", "/fdinfo/"))
        except OSError:
            pass
    XE.update(fds=out, fds_at=time.time())
    return out


def _hwmon(hw, kind, label):
    """A hwmon reading by its label (pkg, card), else the first of its kind; None when there is none."""
    files = sorted(glob.glob(os.path.join(hw, kind + "*_input")))
    for f in files:
        try:
            if Path(f.replace("_input", "_label")).read_text(encoding="utf-8").strip() == label:
                return float(Path(f).read_text(encoding="utf-8"))
        except OSError:
            continue
    try:
        return float(Path(files[0]).read_text(encoding="utf-8")) if files else None
    except (OSError, ValueError):
        return None


def _run_xe():
    prev, energy = {}, {}
    try:
        while time.time() - STATE["asked"] <= IDLE:
            cards = _xe_cards()
            if not cards:
                break
            now, busy, vram, seen = time.time(), {}, {}, {}
            for path in _drm_fds():
                try:
                    info = dict(line.split(":", 1) for line in Path(path).read_text(encoding="utf-8").splitlines() if ":" in line)
                except OSError:
                    continue
                bdf = info.get("drm-pdev", "").strip()
                if not bdf:
                    continue
                vram[bdf] = vram.get(bdf, 0) + int((info.get("drm-resident-vram0", "0").split() or ["0"])[0])
                for k, v in info.items():
                    if not k.startswith("drm-cycles-"):
                        continue
                    eng = k[len("drm-cycles-"):]
                    try:
                        cyc, tot = int(v.split()[0]), int(info.get("drm-total-cycles-" + eng, "0").split()[0])
                        cap = int(info.get("drm-engine-capacity-" + eng, "1").split()[0]) or 1
                    except (ValueError, IndexError):
                        continue
                    key = (path, eng)
                    if key in prev and tot > prev[key][1]:
                        d = busy.setdefault((bdf, eng), [0, 0, cap])
                        d[0] += max(0, cyc - prev[key][0]); d[1] = max(d[1], tot - prev[key][1])
                    seen[key] = (cyc, tot)
            prev = seen
            for i, bdf, hw, name, total in cards:
                util = None
                shares = [d[0] / d[1] / d[2] * 100 for (b, e), d in busy.items() if b == bdf and d[1] > 0]
                if shares:
                    util = round(min(100.0, max(shares)), 1)
                elif prev:
                    util = 0.0
                temp = _hwmon(hw, "temp", "pkg")
                e = _hwmon(hw, "energy", "card")
                watts = None
                if e is not None and bdf in energy and now > energy[bdf][1]:
                    watts = round((e - energy[bdf][0]) / 1e6 / (now - energy[bdf][1]), 1)
                if e is not None:
                    energy[bdf] = (e, now)
                row = [round(now, 2), util, round(vram.get(bdf, 0) / 1024), total, round(temp / 1000, 1) if temp is not None else None, watts]
                with LOCK:
                    NAMES[i] = name
                    RING.setdefault(i, collections.deque(maxlen=KEEP)).append(row)
            time.sleep(2)
    finally:
        XE["running"] = False


# HERESY 3114 (Viktor 29.11.2026: «По Vulkan GPUs не проеби аналог nvidia-smi для наших мониторов видео ресурсов и подобного»): the cards neither
# nvidia-smi nor the Intel reader sees, in the same rows (gpu_other.py reads them): an AMD card on Linux from amdgpu's sysfs every two seconds,
# any card on Windows from its GPU counters (one PowerShell that says a line every two seconds while a page looks, typeperf's English paths where
# PowerShell does not run), and a Vulkan GPU of the engine's that neither of those reaches from the engine's own /hardware (its memory alone). Read
# only where no NVIDIA card answers or the Studio runs its Vulkan engine: a machine whose nvidia-smi works keeps its monitors as they were. A number
# a reader cannot give is None, with why in the card's «na», never 0. Indices from OTHER_BASE (200), each card's kept for the lab's life.
OTHER_BASE = gpu_other.OTHER_BASE
ENGINE_URL = "http://127.0.0.1:" + os.environ.get("YUE2CPP_PORT", "7777")
OT = {"running": False, "keys": {}, "meta": {}, "wanted": None, "wanted_at": 0.0, "amd": None, "amd_at": 0.0, "hw": None, "hw_at": 0.0,
      "pid": None, "pid_at": 0.0, "holders": {}, "holders_at": 0.0, "reg": None, "error": "", "by": "", "once": None, "once_at": 0.0,
      "kind": None, "kind_at": 0.0, "empty_at": 0.0}
KEYS_LOCK = threading.Lock()
NO_WDDM = "Windows' GPU counters did not answer (they are there from Windows 10 1709 on)"


def _engine_kind():
    """The engine the Studio runs now (gpu_roles.engine_now), looked at once in 30 s."""
    if time.time() - OT["kind_at"] > 30:
        try:
            import gpu_roles
            kind = gpu_roles.engine_now()
        except Exception:  # noqa: BLE001   not known: as if it were not Vulkan
            kind = None
        OT.update(kind=kind, kind_at=time.time())
    return OT["kind"]


def others_wanted():
    """Whether the other cards are read here: where no NVIDIA card answers (an AMD machine, an Intel one on Windows), or where the Studio runs its
    Vulkan engine; asked again every 30 s."""
    if OT["wanted"] is None or time.time() - OT["wanted_at"] > 30:
        try:
            want = not winx.nvidia_card() or _engine_kind() == "vulkan"
        except Exception:  # noqa: BLE001
            want = False
        OT.update(wanted=bool(want), wanted_at=time.time())
    return OT["wanted"]


def _engine_hw():
    """The engine's /hardware, looked at once in ten seconds; None when it does not answer."""
    if time.time() - OT["hw_at"] > 10:
        try:
            with urllib.request.urlopen(ENGINE_URL + "/hardware", timeout=3) as r:
                OT["hw"] = json.load(r)
        except (OSError, ValueError):
            OT["hw"] = None
        OT["hw_at"] = time.time()
    return OT["hw"]


def _engine_pid():
    """The Studio's engine: its unit's main process where systemd runs it, else whoever listens on its port; looked for once in 30 s."""
    if time.time() - OT["pid_at"] > 30:
        pid = None
        try:
            if not winx.NT and shutil.which("systemctl"):
                out = subprocess.run(["systemctl", "--user", "show", "-p", "MainPID", "--value", "ruach-studio"], capture_output=True, text=True,
                                     timeout=10, encoding="utf-8", errors="replace").stdout.strip()
                pid = int(out) if out.isdigit() and out != "0" else None
            if pid is None:
                pid = winx.listener_pid(int(os.environ.get("YUE2CPP_PORT") or 7777))
        except (OSError, ValueError, subprocess.SubprocessError):
            pid = None
        OT.update(pid=pid, pid_at=time.time())
    return OT["pid"]


def _index(key):
    with KEYS_LOCK:
        if key not in OT["keys"]:
            OT["keys"][key] = OTHER_BASE + len(OT["keys"])
        return OT["keys"][key]


def _amd():
    if OT["amd"] is None or time.time() - OT["amd_at"] > 300:
        OT.update(amd=gpu_other.amd_cards() if os.path.isdir("/sys/class/drm") else [], amd_at=time.time())
        for c in OT["amd"]:
            _index(c["key"])                            # their PCI order is their numbers'
    return OT["amd"]


def _holders(bdfs):
    if time.time() - OT["holders_at"] > 10:
        OT.update(holders=gpu_other.drm_holders(bdfs), holders_at=time.time())
    return OT["holders"]


def _engine_only(devs, matched, now):
    """The engine's Vulkan GPUs no reader matched: their memory as the engine says it, the rest not read."""
    out = []
    for k, d in enumerate(devs):
        if k in matched:
            continue
        na = dict(d["na"], util=gpu_other.NA_ENGINE, temp=gpu_other.NA_ENGINE, power=gpu_other.NA_ENGINE)
        out.append({"key": "engine:" + d["name"], "name": d["description"], "vendor": d["vendor"], "source": "engine", "engine": True,
                    "row": [now, None, d["used_mb"], d["total_mb"], None, None], "na": na, "procs": []})
    return out


def _look_linux():
    """One look at the other cards on Linux: the AMD ones by sysfs, the engine's other Vulkan GPUs by its report."""
    now, cards = round(time.time(), 2), []
    amd = _amd()
    hw = _engine_hw() if amd or _engine_kind() == "vulkan" else None
    devs = gpu_other.engine_devices(hw)
    held = _holders([c["bdf"] for c in amd]) if amd else {}
    pid = _engine_pid() if amd and devs else None
    matched = gpu_other.match(amd, devs)
    on = {key: k for k, key in matched.items()}
    for c in amd:
        row, na = gpu_other.amd_sample(c)
        procs = sorted(((p, gpu_other.proc_name(p), round(mb)) for p, mb in (held.get(c["bdf"]) or {}).items()), key=lambda x: -x[2])
        engine = (pid in (held.get(c["bdf"]) or {})) if pid and held else c["key"] in on
        name = c["name"]
        if c["named_by"] != "product_name" and c["key"] in on:
            name = devs[on[c["key"]]]["description"]   # the engine's Vulkan name over pci.ids' family
        cards.append({"key": c["key"], "name": name, "vendor": "AMD", "source": "amdgpu", "engine": bool(engine), "row": [now] + row, "na": na,
                      "procs": [list(p) for p in procs[:8]], "bdf": c["bdf"]})
    return cards + _engine_only(devs, matched, now)


def _look_windows(sample, skip_util=False):
    """Cards from one sample of Windows' counters (the script's line or typeperf's), the engine's adapter named by its own report."""
    now = round(time.time(), 2)
    hw = _engine_hw()
    devs = gpu_other.engine_devices(hw)
    got = gpu_other.wddm(sample, OT["reg"], devs, _engine_pid() if devs else None)
    cards = []
    for luid, c in sorted(got.items()):
        na = {"temp": gpu_other.NA_WIN, "power": gpu_other.NA_WIN}
        util = None if skip_util else c["util"]
        if util is None:
            na["util"] = gpu_other.NA_WIN_UTIL
        if not c["total_mb"]:
            na["total"] = gpu_other.NA_WIN_TOTAL
        if c["used_mb"] is None:
            na["used"] = gpu_other.NA_WIN
        names = {}
        try:
            import psutil
            for p in c["procs"]:
                try:
                    names[p] = psutil.Process(p).name()
                except Exception:  # noqa: BLE001   gone, or another user's
                    names[p] = str(p)
        except ImportError:
            pass
        procs = sorted(((p, names.get(p, str(p)), mb) for p, mb in c["procs"].items() if mb > 0), key=lambda x: -x[2])
        cards.append({"key": "wddm:" + luid, "name": c["name"] or "GPU (" + luid + ")", "vendor": c["vendor"], "source": "wddm", "engine": c["engine"],
                      "row": [now, util, c["used_mb"], c["total_mb"], None, None], "na": na, "procs": [list(p) for p in procs[:8]], "luid": luid})
    matched = {k: True for k, d in enumerate(devs) if any(c["engine"] for c in cards)}
    return cards + _engine_only(devs, matched, now)


def _put(cards):
    """The look's cards into the rings, each under its own index."""
    with LOCK:
        for c in cards:
            i = _index(c["key"])
            NAMES[i] = c["name"]
            OT["meta"][i] = dict({k: c[k] for k in ("key", "vendor", "source", "engine", "na", "procs")}, bdf=c.get("bdf"))
            RING.setdefault(i, collections.deque(maxlen=KEEP)).append(c["row"])


def _run_win():
    """Windows: the PowerShell sampler, typeperf where it gives nothing."""
    lines = bad = 0
    try:
        p = subprocess.Popen(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", gpu_other.WIN_PS_LOOP], stdout=subprocess.PIPE,
                             stderr=subprocess.DEVNULL, text=True, bufsize=1, encoding="utf-8", errors="replace",
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except OSError as e:
        OT["error"] = f"PowerShell did not start ({winx.said(e)})"
        p = None
    if p is not None:
        try:
            for line in p.stdout:
                o = gpu_other.parse_ps_line(line)
                if o is None:
                    continue
                if "adapters" in o or "display" in o:
                    OT["reg"] = o
                    continue
                if time.time() - STATE["asked"] > IDLE:
                    break                                # nobody looks any more
                if not any(k in o for k in ("eng", "mem", "proc")):
                    OT["error"] = NO_WDDM + ": " + "; ".join(str(o.get(k)) for k in ("eng_err", "mem_err", "proc_err") if o.get(k))[:300]
                    bad += 1
                    if not lines and bad >= 3:
                        break                            # three looks and no class answered: typeperf below
                    continue
                lines += 1
                OT.update(error="", by=o.get("mem_by") or o.get("eng_by") or "")
                _put(_look_windows(o, skip_util=lines == 1))   # a CIM class's first look gives every load as 0: not read yet
        finally:
            try:
                p.terminate()
                p.wait(timeout=5)
            except (OSError, subprocess.SubprocessError):
                pass
            winx.end_proc(p)                             # HERESY 3469: killed past its five seconds, its pipe closed
    if lines:
        return
    while time.time() - STATE["asked"] <= IDLE:        # no PowerShell, or no line from it: typeperf's English paths
        try:
            r = subprocess.run(["typeperf"] + gpu_other.TYPEPERF_PATHS + ["-si", "1", "-sc", "2"], capture_output=True, text=True, timeout=30,
                               encoding="utf-8", errors="replace", creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            o = gpu_other.parse_typeperf(r.stdout)
        except (OSError, subprocess.SubprocessError) as e:
            o, OT["error"] = None, f"typeperf did not run ({winx.said(e)})"
        if not o:
            OT["error"] = OT["error"] or NO_WDDM
            return
        OT.update(error="", by="typeperf")
        _put(_look_windows(o))
        time.sleep(2)


def _run_other():
    try:
        if winx.NT:
            _run_win()
            return
        while time.time() - STATE["asked"] <= IDLE:
            cards = _look_linux()
            if not cards:
                OT["empty_at"] = time.time()             # none here: looked for again in 30 s, not at every ask
                break
            _put(cards)
            time.sleep(2)
    except Exception as e:  # noqa: BLE001   said, and looked at again at the next ask
        OT["error"] = f"the other cards' reader stopped: {e}"
    finally:
        OT["running"] = False


def _once():
    """One look at the other cards without the sampler (the list of cards, Engine → Performance, the report), kept for 15 s: Linux's sysfs as the
    sampler reads it; on Windows the memory alone (a load needs two looks of the counters)."""
    if OT["once"] is not None and time.time() - OT["once_at"] < 15:
        return OT["once"]
    cards = []
    if winx.NT:
        try:
            r = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", gpu_other.WIN_PS_ONCE], capture_output=True, text=True,
                               timeout=40, encoding="utf-8", errors="replace", creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            looks = [o for o in (gpu_other.parse_ps_line(x) for x in (r.stdout or "").splitlines()) if o]
            reg = next((o for o in looks if "adapters" in o or "display" in o), None)
            if reg is not None:
                OT["reg"] = reg
            sample = next((o for o in looks if "mem" in o or "proc" in o), None)
            if sample:
                cards = _look_windows(sample, skip_util=True)
            else:
                OT["error"] = NO_WDDM
        except (OSError, subprocess.SubprocessError) as e:
            OT["error"] = f"PowerShell did not answer ({winx.said(e)})"
            devs = gpu_other.engine_devices(_engine_hw())
            cards = _engine_only(devs, {}, round(time.time(), 2))
    else:
        cards = _look_linux()
    for c in cards:
        _index(c["key"])
    OT.update(once=cards, once_at=time.time())
    return cards


def others(fresh=False):
    """The other cards as one list, for Engine → GPUs, the first start's scan, Engine → Performance and the report: [{index, name, vendor,
    source, engine, total_mb, used_mb, util, temp, watts, na, procs}]; [] where they are not read. From the sampler's last row when it ran in the
    last ten seconds, else from one look (fresh: a new one)."""
    if not others_wanted():
        return []
    out = []
    with LOCK:
        recent = {i: RING[i][-1] for i in OT["meta"] if i in RING and RING[i] and time.time() - RING[i][-1][0] < 10}
        for i, row in sorted(recent.items()):
            m = OT["meta"][i]
            out.append(dict(index=i, name=NAMES.get(i, ""), vendor=m["vendor"], source=m["source"], engine=m["engine"], util=row[1], used_mb=row[2],
                            total_mb=row[3], temp=row[4], watts=row[5], na=m["na"], procs=m["procs"], bdf=m.get("bdf")))
    if out and not fresh:
        return out
    if fresh:
        OT["once_at"] = 0.0
    return [dict(index=_index(c["key"]), name=c["name"], vendor=c["vendor"], source=c["source"], engine=c["engine"], util=c["row"][1],
                 used_mb=c["row"][2], total_mb=c["row"][3], temp=c["row"][4], watts=c["row"][5], na=c["na"], procs=c["procs"], bdf=c.get("bdf")) for c in _once()]


def engine_card():
    """The index of the other card the Studio's engine computes on (its Vulkan GPU), None when it runs on none of them."""
    return next((c["index"] for c in others() if c["engine"]), None)


def perf_rows():
    """Engine → Performance's look at the other cards: [(load % or None, memory % or None)], None when there are none."""
    rows = [(c["util"], 100.0 * c["used_mb"] / c["total_mb"] if c["used_mb"] is not None and c["total_mb"] else None) for c in others()]
    return rows or None


def report():
    """GET /lab/gpus/read, for the tester's report: what reads which card here and what each reader saw, the other cards looked at now."""
    out = {"nvidia_smi": bool(winx.nvidia_card()), "engine_now": _engine_kind(), "others_read": others_wanted(), "cards": [], "error": "", "seen": {}}
    if out["others_read"]:
        out["cards"] = others(fresh=True)
        out["error"] = OT["error"]
        out["seen"]["windows_counters_by"] = OT["by"] or None
    out["seen"]["engine_hardware"] = _engine_hw()
    if winx.NT:
        reg = OT["reg"] or {}
        out["seen"]["registry"] = {"adapters": reg.get("adapters"), "display": reg.get("display")}
    elif os.path.isdir("/sys/class/drm"):
        drm = []
        for card in sorted(glob.glob("/sys/class/drm/card[0-9]*")):
            if "-" in os.path.basename(card):
                continue
            dev = os.path.join(card, "device")
            files = [f for f in ("gpu_busy_percent", "mem_info_vram_used", "mem_info_vram_total", "product_name") if os.path.exists(os.path.join(dev, f))]
            drm.append({"card": os.path.basename(card), "vendor": gpu_other._read(os.path.join(dev, "vendor")),
                        "driver": os.path.basename(os.path.realpath(os.path.join(dev, "driver"))), "files": files,
                        "hwmon": bool(glob.glob(os.path.join(dev, "hwmon", "hwmon*")))})
        out["seen"]["drm"] = drm
    return out


def live(since=0.0):
    """The samples newer than `since` (all kept ones for 0), card by card; the samplers started when they are not running (HERESY 1680:
    the Intel cards' beside nvidia-smi's)."""
    STATE["asked"] = time.time()
    with LOCK:
        if not STATE["running"]:
            STATE["running"] = True
            threading.Thread(target=_run, daemon=True).start()
        if not XE["running"] and (XE["cards"] is None or XE["cards"]):
            XE["running"] = True
            threading.Thread(target=_run_xe, daemon=True).start()
    if not OT["running"] and time.time() - OT["empty_at"] > 30 and others_wanted():   # HERESY 3114: the other cards' reader (asked outside the lock: it may ask nvidia-smi once)
        with LOCK:
            if not OT["running"]:
                OT["running"] = True
                threading.Thread(target=_run_other, daemon=True).start()
    with LOCK:
        cards = [{"index": i, "name": NAMES.get(i, ""), "samples": [r for r in RING[i] if r[0] > since]} for i in sorted(RING)]
        for c in cards:                                # HERESY 3114: which reader, what it cannot tell and why, whether the engine computes there
            m = OT["meta"].get(c["index"])
            if m:
                c.update(source=m["source"], na=m["na"], engine=m["engine"])
    err = STATE["error"] if not any(i >= ARC_BASE for i in RING) else ""
    if err and OT["error"] and not any(i >= OTHER_BASE for i in RING):
        err += "; " + OT["error"]
    return {"cards": cards, "error": err, "now": time.time(), "keep": KEEP}
