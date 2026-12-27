"""HERESY 3114 (Viktor 29.11.2026: «По Vulkan GPUs не проеби аналог nvidia-smi для наших мониторов видео ресурсов и подобного»): the cards that
nvidia-smi and the Arc's reader (gpu_live, 1680) do not see, read by what the machine itself has, for every monitor of the Studio: Engine → GPUs,
the server log's column, the system bar, Engine → Performance, the first start's scan, Topology and the tester's report. A number nobody could read
is None, and why is said beside it; never a 0 that only means «not read».

  Linux, an AMD card (amdgpu)   sysfs alone, no tool to install: device/gpu_busy_percent (the load), mem_info_vram_used and mem_info_vram_total
                                (the memory), hwmon's edge temperature and power1_average (power1_input where the kernel has that one), and who
                                holds the card from DRM fdinfo (drm-resident-vram, an older kernel's drm-memory-vram, each client once). The name
                                from product_name, else the engine's own Vulkan device on that card, else pci.ids
  Windows, any card (WDDM)      Windows' own GPU counters, through PowerShell's CIM classes (Win32_PerfFormattedData_GPUPerformanceCounters_*):
                                GPU Engine's Utilization Percentage per process and engine, GPU Adapter Memory's and GPU Process Memory's
                                Dedicated Usage. By class and not by counter path: Get-Counter's and typeperf's paths are in the system's own
                                language (a German or a Russian Windows names them in its words), the classes' names are not; Get-Counter's
                                English paths inside the same script where a class does not answer, typeperf's where PowerShell does not run.
                                The adapters' names and memory from the registry (HKLM\\SOFTWARE\\Microsoft\\DirectX: AdapterLuid, Description,
                                DedicatedVideoMemory, VendorId; the display class key's HardwareInformation.qwMemorySize beside it), never
                                Win32_VideoController.AdapterRAM (a 32-bit field: 4 GB at most). No temperature and no power: the counters
                                have none
  the engine, on any system     its /hardware: each GPU's free and total memory by ggml (ggml_backend_dev_memory, which Vulkan fills from
                                VK_EXT_memory_budget), for a Vulkan GPU nothing else reads. A driver without the budget says that all of its
                                memory is free, and that is said as «not told», not as an empty card

    OTHER_BASE                         the lab's index of the first such card (CUDA's from 0, the Arcs' from 100)
    amd_cards(sysfs, pci_ids) · amd_sample(card) · drm_holders(bdfs, proc)    Linux
    WIN_PS_LOOP · WIN_PS_ONCE · parse_ps_line(text) · parse_typeperf(text) · wddm(sample, reg, engine) · registry(reg)    Windows
    windows_cards() · vulkan_card(root)    HERESY 3535: the cards by the registry alone; the one the Vulkan engine will sing on (the install's quant)
    engine_devices(hw) · vendor_of(text) · match(cards, devices)    the engine's own report
"""
from pathlib import Path
import csv
import glob
import io
import json
import os
import re

OTHER_BASE = 200
VENDORS = {0x1002: "AMD", 0x1022: "AMD", 0x8086: "Intel", 0x10DE: "NVIDIA", 0x1414: "Microsoft", 0x5143: "Qualcomm", 0x13B5: "ARM", 0x106B: "Apple"}
PCI_IDS = ("/usr/share/hwdata/pci.ids", "/usr/share/misc/pci.ids", "/usr/share/pci.ids")

# why a number is not there, as the page says it beside the dash (its catalogs translate these)
NA_UTIL = "its driver gives no load (gpu_busy_percent)"
NA_HWMON = "its driver gives no sensors (hwmon)"
NA_TEMP = "its sensors give no temperature"
NA_POWER = "its sensors give no power"
NA_MEM = "its driver gives no memory figures (mem_info_vram)"
NA_WIN = "Windows' GPU counters do not tell it"
NA_WIN_TOTAL = "Windows did not name this adapter's memory"
NA_WIN_UTIL = "Windows' GPU counters gave no load"
NA_ENGINE = "only the engine's memory report reaches this card"
NA_BUDGET = "its Vulkan driver does not tell its free memory"


def _read(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read().strip()
    except OSError:
        return None


def _int(s):
    try:
        return int(str(s).strip().split()[0], 0)
    except (ValueError, IndexError, AttributeError, TypeError):
        return None


def vendor_of(text):
    """A vendor from a device's description (the engine's Vulkan device, an adapter's name): AMD, Intel, NVIDIA, Apple, or ""."""
    t = str(text or "")
    if re.search(r"\b(AMD|Radeon|ATI)\b", t, re.I):
        return "AMD"
    if re.search(r"\b(Intel|Arc)\b", t, re.I):
        return "Intel"
    if re.search(r"\b(NVIDIA|GeForce|Quadro|Tesla|RTX)\b", t, re.I):
        return "NVIDIA"
    if re.search(r"\bApple\b", t, re.I):
        return "Apple"
    return ""


def clean_name(text):
    """A driver's own words in brackets off a device's name: «AMD Radeon RX 7900 XTX (RADV NAVI31)» → «AMD Radeon RX 7900 XTX»."""
    return re.sub(r"\s*\((RADV|AMD|Intel|NVIDIA|LLVM|llvmpipe|Mesa)[^)]*\)\s*$", "", str(text or "").strip(), flags=re.I).strip()


# ── Linux: amdgpu's sysfs ───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────


def _pci_name(vendor, device, sub_vendor=None, sub_device=None, files=PCI_IDS):
    """The device's name in pci.ids (its board's own where the subsystem is listed), None when no file has it."""
    for path in files:
        try:
            f = open(path, encoding="utf-8", errors="replace")
        except OSError:
            continue
        with f:
            in_vendor = in_device = False
            name = None
            for line in f:
                if line.startswith("#") or not line.strip():
                    continue
                if not line.startswith("\t"):
                    if in_vendor:
                        break
                    in_vendor = line[:4].lower() == vendor
                    continue
                if not in_vendor:
                    continue
                if not line.startswith("\t\t"):
                    if in_device:
                        break
                    in_device = line[1:5].lower() == device
                    if in_device:
                        name = line[5:].strip()
                    continue
                if in_device and sub_vendor and sub_device and line[2:11].lower() == f"{sub_vendor} {sub_device}":
                    return line[11:].strip() or name
            if name:
                return name
    return None


def amd_cards(sysfs="/sys", pci_ids=PCI_IDS):
    """Linux: each card the amdgpu driver drives, in PCI order: [{key, bdf, dev, hwmon, name, named_by, pci, total_mb}]; [] where there is none
    (or no sysfs: Windows, macOS). named_by: product_name (the board's own), pci.ids, or id (neither had it)."""
    out = []
    for card in glob.glob(os.path.join(sysfs, "class", "drm", "card[0-9]*")):
        if "-" in os.path.basename(card):
            continue                                    # a connector (card1-DP-1), not a card
        dev = os.path.join(card, "device")
        if (_read(os.path.join(dev, "vendor")) or "").lower() != "0x1002":
            continue
        if os.path.basename(os.path.realpath(os.path.join(dev, "driver"))) != "amdgpu":
            continue                                    # radeon (before GCN) has none of these files
        bdf = os.path.basename(os.path.realpath(dev))
        if any(c["bdf"] == bdf for c in out):
            continue
        hw = sorted(glob.glob(os.path.join(dev, "hwmon", "hwmon*")))
        did = (_read(os.path.join(dev, "device")) or "").lower().replace("0x", "")
        sv = (_read(os.path.join(dev, "subsystem_vendor")) or "").lower().replace("0x", "")
        sd = (_read(os.path.join(dev, "subsystem_device")) or "").lower().replace("0x", "")
        name, by = (_read(os.path.join(dev, "product_name")) or "").strip(), "product_name"
        if not name:
            name, by = _pci_name("1002", did, sv, sd, pci_ids), "pci.ids"
        if not name:
            name, by = f"AMD GPU [1002:{did or '?'}]", "id"
        total = _int(_read(os.path.join(dev, "mem_info_vram_total")))
        out.append({"key": "amd:" + bdf, "bdf": bdf, "dev": dev, "hwmon": hw[0] if hw else None, "name": name, "named_by": by,
                    "pci": f"1002:{did}", "vendor": "AMD", "total_mb": round(total / 2 ** 20) if total else None})
    return sorted(out, key=lambda c: c["bdf"])


def _hwmon(hw, kind, label):
    """A hwmon reading by its label (edge, PPT), else the first of its kind; None when it has none."""
    files = sorted(glob.glob(os.path.join(hw, kind + "*_input")))
    for f in files:
        if (_read(f.replace("_input", "_label")) or "").lower() == label:
            return _int(_read(f))
    return _int(_read(files[0])) if files else None


def amd_sample(card):
    """One look at an AMD card: ([util %, used MB, total MB, °C, W], {field: why} for each None). The power: power1_average (µW), else
    power1_input, which RDNA3 on newer kernels gives in its place."""
    dev, hw, na = card["dev"], card.get("hwmon"), {}
    util = _int(_read(os.path.join(dev, "gpu_busy_percent")))
    if util is None:
        na["util"] = NA_UTIL
    used, total = _int(_read(os.path.join(dev, "mem_info_vram_used"))), _int(_read(os.path.join(dev, "mem_info_vram_total")))
    if used is None or not total:
        na["used"] = NA_MEM
        used = None
    temp = watts = None
    if not hw:
        na["temp"] = na["power"] = NA_HWMON
    else:
        t = _hwmon(hw, "temp", "edge")
        temp = round(t / 1000, 1) if t is not None else None
        p = _int(_read(os.path.join(hw, "power1_average")))
        if p is None:
            p = _int(_read(os.path.join(hw, "power1_input")))
        watts = round(p / 1e6, 1) if p is not None else None
        if temp is None:
            na["temp"] = NA_TEMP
        if watts is None:
            na["power"] = NA_POWER
    return [None if util is None else max(0, min(100, util)), None if used is None else round(used / 2 ** 20),
            round(total / 2 ** 20) if total else card.get("total_mb"), temp, watts], na


def drm_holders(bdfs, proc="/proc"):
    """{bdf: {pid: MiB}} the processes hold on these cards, by DRM fdinfo (amdgpu: drm-resident-vram on newer kernels, drm-memory-vram on older
    ones, both in KiB), each client (drm-client-id) counted once however many files it holds."""
    want, out, seen = set(bdfs), {}, set()
    if not want:
        return out
    for pdir in glob.glob(os.path.join(proc, "[0-9]*")):
        pid = os.path.basename(pdir)
        try:
            fds = os.listdir(os.path.join(pdir, "fd"))
        except OSError:
            continue
        for fd in fds:
            try:
                if not os.readlink(os.path.join(pdir, "fd", fd)).startswith("/dev/dri/"):
                    continue
                text = Path(os.path.join(pdir, "fdinfo", fd)).read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            info = dict((k.strip(), v.strip()) for k, _, v in (ln.partition(":") for ln in text.splitlines()) if _)
            bdf, client = info.get("drm-pdev", ""), info.get("drm-client-id", fd)
            if bdf not in want or (bdf, client) in seen:
                continue
            seen.add((bdf, client))
            kib = _int(info.get("drm-resident-vram") or info.get("drm-memory-vram"))
            if kib:
                d = out.setdefault(bdf, {})
                d[int(pid)] = d.get(int(pid), 0) + kib / 1024
    return out


def proc_name(pid, proc="/proc"):
    return _read(os.path.join(proc, str(pid), "comm")) or str(pid)


# ── Windows: WDDM's GPU counters and the registry ───────────────────────────────────────────────────────────────────────────────────────────────

# Each row goes as one string, its fields split by a tab: Windows PowerShell 5.1's ConvertTo-Json writes an array that went through a pipeline as
# {"value": [...], "Count": n}, a string as itself. Numbers in the invariant culture (a German Windows writes 12,5)
_PS_HEAD = (
    "[Console]::OutputEncoding = [Text.Encoding]::UTF8; $ErrorActionPreference = 'SilentlyContinue'; $T = [string][char]9; "
    "$IC = [Globalization.CultureInfo]::InvariantCulture; "
    "function RuachReg($v) { if ($v -is [byte[]]) { 'hex:' + (($v | ForEach-Object { $_.ToString('x2') }) -join '') } elseif ($v -eq $null) { '' } "
    "elseif ($v -is [IFormattable]) { $v.ToString($null, $IC) } else { [string]$v } }; "
    "$ad = @(); foreach ($k in @(Get-ChildItem 'HKLM:\\SOFTWARE\\Microsoft\\DirectX')) { $p = Get-ItemProperty -LiteralPath $k.PSPath; "
    "if ($p -and $p.AdapterLuid -ne $null) { $ad += ((RuachReg $p.Description), (RuachReg $p.AdapterLuid), (RuachReg $p.DedicatedVideoMemory), (RuachReg $p.VendorId)) -join $T } }; "
    "$dc = @(); foreach ($k in @(Get-ChildItem 'HKLM:\\SYSTEM\\CurrentControlSet\\Control\\Class\\{4d36e968-e325-11ce-bfc1-08002be10318}')) { "
    "$p = Get-ItemProperty -LiteralPath $k.PSPath; if ($p -and $p.DriverDesc) { $dc += ((RuachReg $p.DriverDesc), (RuachReg $p.MatchingDeviceId), "
    "(RuachReg $p.'HardwareInformation.qwMemorySize'), (RuachReg $p.'HardwareInformation.MemorySize')) -join $T } }; "
    "[Console]::Out.WriteLine((ConvertTo-Json -InputObject @{ adapters = [string[]]$ad; display = [string[]]$dc } -Compress)); [Console]::Out.Flush(); "
    "$cls = @{ eng = 'Win32_PerfFormattedData_GPUPerformanceCounters_GPUEngine'; mem = 'Win32_PerfFormattedData_GPUPerformanceCounters_GPUAdapterMemory'; "
    "proc = 'Win32_PerfFormattedData_GPUPerformanceCounters_GPUProcessMemory' }; "
    "$fld = @{ eng = 'UtilizationPercentage'; mem = 'DedicatedUsage'; proc = 'DedicatedUsage' }; "
    "$pth = @{ eng = '\\GPU Engine(*)\\Utilization Percentage'; mem = '\\GPU Adapter Memory(*)\\Dedicated Usage'; proc = '\\GPU Process Memory(*)\\Dedicated Usage' }; "
    "function RuachLook($names) { $o = @{ t = [DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds() / 1000.0 }; foreach ($n in $names) { "
    "try { $o[$n] = [string[]]@(Get-CimInstance -ClassName $cls[$n] -ErrorAction Stop | ForEach-Object { [string]$_.Name + $T + ([double]$_.($fld[$n])).ToString($IC) }); "
    "$o[$n + '_by'] = 'cim' } "
    "catch { try { $o[$n] = [string[]]@((Get-Counter -Counter $pth[$n] -ErrorAction Stop).CounterSamples | ForEach-Object { [string]$_.InstanceName + $T + ([double]$_.CookedValue).ToString($IC) }); "
    "$o[$n + '_by'] = 'counter' } catch { $o[$n + '_err'] = [string]$_.Exception.Message } } }; "
    "[Console]::Out.WriteLine((ConvertTo-Json -InputObject $o -Compress)); [Console]::Out.Flush() }; ")
# the sampler: the registry once, then a line every two seconds until the lab ends it
WIN_PS_LOOP = _PS_HEAD + "while ($true) { RuachLook @('eng', 'mem', 'proc'); Start-Sleep -Seconds 2 }"
# one look (the list of cards, the tester's report): the memory alone, a load needs two looks
WIN_PS_ONCE = _PS_HEAD + "RuachLook @('mem', 'proc')"
# HERESY 3535: the registry alone, its line and nothing after it (the install asks before any lab is up; no counter is touched)
WIN_PS_REG = _PS_HEAD
TYPEPERF_PATHS = ["\\GPU Engine(*)\\Utilization Percentage", "\\GPU Adapter Memory(*)\\Dedicated Usage", "\\GPU Process Memory(*)\\Dedicated Usage"]

_INST = re.compile(r"^(?:pid_(\d+)_)?luid_0x([0-9a-f]+)_0x([0-9a-f]+)_phys_(\d+)(?:_eng_(\d+)_engtype_(.*))?$", re.I)


def luid_key(hi, lo):
    """An adapter's LUID as the counters name it, one spelling: luid_0x00000000_0x0000D1B5."""
    return "luid_0x%08X_0x%08X" % (int(hi) & 0xFFFFFFFF, int(lo) & 0xFFFFFFFF)


def parse_instance(name):
    """«pid_1234_luid_0x00000000_0x0000D1B5_phys_0_eng_3_engtype_Compute_0» → (pid or None, luid key, phys, engine or None, engine type);
    None for a name of another shape."""
    m = _INST.match(str(name or "").strip())
    if not m:
        return None
    return (int(m.group(1)) if m.group(1) else None, luid_key(int(m.group(2), 16), int(m.group(3), 16)), int(m.group(4)),
            int(m.group(5)) if m.group(5) is not None else None, m.group(6) or "")


def parse_ps_line(text):
    """One line of the PowerShell script: a dict, or None when it is no JSON object (a console's BOM taken off)."""
    try:
        o = json.loads(str(text or "").lstrip("﻿").strip() or "null")
    except ValueError:
        return None
    return o if isinstance(o, dict) else None


def _fields(r):
    """A row as the script or typeperf gives it: «name<TAB>value» (the script's own), [name, value], or Windows PowerShell 5.1's
    {"value": [...], "Count": n} of a list that went through a pipeline."""
    if isinstance(r, dict) and isinstance(r.get("value"), list):
        r = r["value"]
    if isinstance(r, str):
        return r.split("\t")
    return [str(x) if x is not None else "" for x in r] if isinstance(r, list) else None


def _rows(v):
    """[(instance, number)] of a class's rows (a single row may come as a string of its own)."""
    if isinstance(v, (str, dict)):
        v = [v]
    if not isinstance(v, list):
        return []
    out = []
    for r in v:
        f = _fields(r)
        if not f or len(f) < 2:
            continue
        try:
            out.append((f[0], float(f[1].replace(",", "."))))
        except ValueError:
            continue
    return out


def parse_typeperf(text):
    """typeperf's CSV («(PDH-CSV 4.0)», then a row of values for each sample) as the script's own sample: {"eng", "mem", "proc"} from the last row
    that has values; English object names alone (typeperf's paths are the system language's)."""
    rows = [r for r in csv.reader(io.StringIO(str(text or "").lstrip("﻿"))) if r]
    head = next((r for r in rows if r and r[0].startswith("(PDH-CSV")), None)
    if not head:
        return None
    data = [r for r in rows[rows.index(head) + 1:] if len(r) == len(head) and re.match(r"^\d", r[0])]
    if not data:
        return None
    last = data[-1]
    out = {"eng": [], "mem": [], "proc": [], "by": "typeperf"}
    kinds = {"gpu engine": "eng", "gpu adapter memory": "mem", "gpu process memory": "proc"}
    for path, v in zip(head[1:], last[1:]):
        m = re.match(r"^\\\\[^\\]*\\(.+?)\((.*)\)\\(.+)$", path)
        if not m or not v.strip():
            continue
        k = kinds.get(m.group(1).strip().lower())
        try:
            if k:
                out[k].append([m.group(2), float(v)])
        except ValueError:
            continue
    return out


def _regint(s):
    """A registry value as PowerShell's script gave it: a decimal (a QWORD comes as a signed Int64) or «hex:…», a binary value's bytes
    (little-endian); None when it is neither."""
    s = str(s or "").strip()
    if s.startswith("hex:"):
        try:
            return int.from_bytes(bytes.fromhex(s[4:]), "little")
        except ValueError:
            return None
    try:
        return int(s) & 0xFFFFFFFFFFFFFFFF
    except ValueError:
        return None


def _many(v):
    """A list of rows, one row alone (an old PowerShell writes a list of one as its element) made a list of one."""
    if isinstance(v, (str, dict)):
        return [v]
    return v if isinstance(v, list) else []


def registry(reg):
    """The adapters as the registry names them: ({luid key: {name, vendor, total_mb}}, [{name, vendor, total_mb}] of the display class key).
    reg: the script's first line ({"adapters": [[Description, AdapterLuid, DedicatedVideoMemory, VendorId]], "display": [[DriverDesc,
    MatchingDeviceId, qwMemorySize, MemorySize]]}). Where two of the DirectX key's entries name one LUID (an adapter that has gone, its LUID
    given again at a later boot), the one whose name the display class key still has is kept."""
    reg = reg if isinstance(reg, dict) else {}
    display = []
    for r in _many(reg.get("display")):
        r = _fields(r)
        if not r or len(r) < 2:
            continue
        mid = str(r[1] or "").lower()
        m = re.search(r"ven_([0-9a-f]{4})", mid)
        q = _regint(r[2]) if len(r) > 2 else None
        if not q and len(r) > 3:
            q = _regint(r[3])                           # an older driver's HardwareInformation.MemorySize, 4 GB at most
        display.append({"name": str(r[0]).strip(), "vendor": VENDORS.get(int(m.group(1), 16), "") if m else ("Microsoft" if "basic" in mid else ""),
                        "total_mb": round(q / 2 ** 20) if q else None, "basic": "basicrender" in mid or "basicdisplay" in mid})
    present = {d["name"] for d in display}
    out = {}
    for r in _many(reg.get("adapters")):
        r = _fields(r)
        if not r or len(r) < 4:
            continue
        luid = _regint(r[1])
        if luid is None:
            continue
        key = luid_key(luid >> 32, luid & 0xFFFFFFFF)
        ded, ven = _regint(r[2]), _regint(r[3])
        e = {"name": str(r[0] or "").strip(), "vendor": VENDORS.get(ven or -1, ""), "total_mb": round(ded / 2 ** 20) if ded else None}
        if key in out and out[key]["name"] in present and e["name"] not in present:
            continue
        out[key] = e
    for e in out.values():
        if not e["total_mb"]:
            e["total_mb"] = next((d["total_mb"] for d in display if d["name"] == e["name"] and d["total_mb"]), None)
    return out, display


def windows_cards(run=None):
    """HERESY 3535: the adapters of this Windows with a memory of their own, by the registry alone: [{name, vendor, total_mb}], the largest first; [] when
    PowerShell does not answer. An adapter that has gone but is still named by the DirectX key is left out (the display class key no longer has it)."""
    import subprocess
    try:
        r = (run or subprocess.run)(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", WIN_PS_REG], capture_output=True, text=True, timeout=60,
                                    stdin=subprocess.DEVNULL, encoding="utf-8", errors="replace")
    except (OSError, subprocess.SubprocessError):
        return []
    reg = next((o for o in map(parse_ps_line, (r.stdout or "").splitlines()) if o), {})
    named, display = registry(reg)
    here = {d["name"]: d for d in display if not d["basic"]}
    out = {}
    for e in list(named.values()) + display:
        if e.get("total_mb") and (not here or e["name"] in here) and e.get("vendor") != "Microsoft":
            out[e["name"]] = {"name": e["name"], "vendor": e["vendor"], "total_mb": max(e["total_mb"], out.get(e["name"], {}).get("total_mb") or 0)}
    return sorted(out.values(), key=lambda e: -e["total_mb"])


def vulkan_card(root, nt=None, probe=None, cards=None):
    """HERESY 3535: the AMD or Intel card the Studio's own Vulkan engine will sing on: {name, vendor, total_mb}, or None where no such engine is here, it sees
    no GPU, or nobody can say the card's memory (never a guess). Windows by the registry, Linux by amdgpu's sysfs."""
    import engine_kind
    nt = os.name == "nt" if nt is None else nt
    exe = engine_kind.binaries(root, package=nt).get("vulkan")
    if not exe:
        return None
    seen = [clean_name(d.split(" |")[0]) for d in (probe or engine_kind.probe_vulkan)(exe) or []]
    if not seen:
        return None
    have = [c for c in (cards() if cards else windows_cards() if nt else amd_cards()) if c.get("total_mb") and c.get("vendor") in ("AMD", "Intel")]
    vendors = {vendor_of(s) for s in seen}
    return max((c for c in have if c["vendor"] in vendors), key=lambda c: c["total_mb"], default=None)


def wddm(sample, reg=None, engine=None, engine_pid=None):
    """One look of Windows' counters as cards: {luid key: {util, used_mb, procs: {pid: MiB}, name, vendor, total_mb, engine, named_by}}.
    The load: each engine's (luid, phys, eng_N) utilization summed over its processes, the adapter's the busiest engine (as Task Manager reads it),
    None where the counters gave no engine row for it. The memory: GPU Adapter Memory's Dedicated Usage. The names: the registry's; an adapter
    it does not name takes the one display class entry left when only one is left, and the adapter the engine holds most of (its pid's Dedicated
    Usage) takes the engine's own Vulkan device (engine: engine_devices()). Microsoft's Basic Render Driver and an adapter with no name and nothing
    on it are left out."""
    sample = sample if isinstance(sample, dict) else {}
    named, display = registry(reg)
    cards, busy = {}, {}
    for inst, v in _rows(sample.get("mem")):
        p = parse_instance(inst)
        if p and p[0] is None:
            c = cards.setdefault(p[1], {"util": None, "used_mb": 0.0, "procs": {}})
            c["used_mb"] += v / 2 ** 20
    for inst, v in _rows(sample.get("proc")):
        p = parse_instance(inst)
        if p and p[0] is not None:
            c = cards.setdefault(p[1], {"util": None, "used_mb": None, "procs": {}})
            c["procs"][p[0]] = c["procs"].get(p[0], 0) + v / 2 ** 20
    for inst, v in _rows(sample.get("eng")):
        p = parse_instance(inst)
        if p:
            cards.setdefault(p[1], {"util": None, "used_mb": None, "procs": {}})
            k = (p[1], p[2], p[3])
            busy[k] = busy.get(k, 0.0) + v
    for (luid, _phys, _eng), v in busy.items():
        c = cards[luid]
        c["util"] = round(min(100.0, max(c["util"] or 0.0, v)), 1)
    for luid, c in cards.items():
        c.update(named.get(luid) or {"name": "", "vendor": "", "total_mb": None})
        c["named_by"] = "registry" if c["name"] else ""
        c["engine"] = False
        if c["used_mb"] is not None:
            c["used_mb"] = round(c["used_mb"])
        c["procs"] = {pid: round(mb) for pid, mb in c["procs"].items()}
    claimed = {c["name"] for c in cards.values() if c["name"]}
    left = [d for d in display if not d["basic"] and d["name"] not in claimed]
    unnamed = [k for k, c in cards.items() if not c["name"] and ((c["used_mb"] or 0) > 0 or c["procs"])]
    if len(unnamed) == 1 and len(left) == 1:
        c = cards[unnamed[0]]
        c.update(name=left[0]["name"], vendor=left[0]["vendor"], total_mb=left[0]["total_mb"], named_by="display class")
    if engine_pid is not None:
        holds = sorted(((c["procs"].get(int(engine_pid), 0), k) for k, c in cards.items()), reverse=True)
        if holds and holds[0][0] > 0:
            c = cards[holds[0][1]]
            c["engine"] = True
            dev = next((d for d in (engine or []) if not c["vendor"] or d["vendor"] in ("", c["vendor"])), None)
            if dev and not c["name"]:
                c.update(name=dev["description"], vendor=dev["vendor"], named_by="engine")
            if dev and not c["total_mb"] and dev.get("total_mb"):
                c["total_mb"] = dev["total_mb"]
    for k in list(cards):
        c = cards[k]
        basic = c["vendor"] == "Microsoft" or "basic render" in c["name"].lower()
        if basic or (not c["name"] and not c["used_mb"] and not c["procs"] and not c["engine"]):
            del cards[k]
    return cards


# ── the engine's own report (/hardware) ────────────────────────────────────────────────────────────────────────────────────────────────────────


def engine_devices(hw, kinds=("Vulkan",)):
    """The engine's GPUs of these backends from its /hardware: [{name, description, vendor, total_mb, used_mb, na}]. used_mb is the total less
    what ggml says is free; None where the driver says all of it is free (no VK_EXT_memory_budget: ggml then gives the heap's size as free) or
    tells no size at all."""
    out = []
    for g in (hw.get("gpus") or []) if isinstance(hw, dict) else []:
        if not isinstance(g, dict):
            continue
        name = str(g.get("name") or "")
        if kinds and not any(name.startswith(k) for k in kinds):
            continue
        total, free = int(g.get("total_bytes") or 0), int(g.get("free_bytes") or 0)
        na = {}
        used = None
        if total and 0 <= free < total:
            used = round((total - free) / 2 ** 20)
        else:
            na["used"] = NA_BUDGET
        desc = clean_name(g.get("description") or name)
        out.append({"name": name, "description": desc, "vendor": vendor_of(desc), "total_mb": round(total / 2 ** 20) if total else None,
                    "used_mb": used, "na": na})
    return out


def match(cards, devices):
    """{device index: card key}: each engine device to the card it is, by vendor and memory (within 6 % or 512 MiB); a card or a device
    is matched once. cards: [{key, vendor, total_mb}]."""
    out, taken = {}, set()
    for i, d in enumerate(devices):
        best = None
        for c in cards:
            if c["key"] in taken or (c.get("vendor") and d["vendor"] and c["vendor"] != d["vendor"]):
                continue
            if c.get("total_mb") and d.get("total_mb"):
                diff = abs(c["total_mb"] - d["total_mb"])
                if diff > max(512, 0.06 * c["total_mb"]):
                    continue
            elif c.get("vendor") and c["vendor"] == d["vendor"]:
                diff = 10 ** 9                          # no size to compare: the same vendor, only where nothing better is
            else:
                continue                                # neither a size nor a vendor to go by: not this card
            if best is None or diff < best[0]:
                best = (diff, c["key"])
        if best:
            out[i] = best[1]
            taken.add(best[1])
    return out
