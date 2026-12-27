"""HERESY 3114 (Viktor 29.11.2026: «По Vulkan GPUs не проеби аналог nvidia-smi для наших мониторов видео ресурсов и подобного»): the cards nvidia-smi
and the Arc's reader do not see, read for every monitor of the Studio, on machines made up here (no AMD card exists on the Forge):

  amdgpu's sysfs     a fake /sys with a Radeon RX 7900 XTX (hwmon, edge and junction, power1_average), a Ryzen's own Radeon with no hwmon and no
                     gpu_busy_percent, a newer kernel's power1_input, an NVIDIA card, a connector and a radeon-driven old card left out; pci.ids'
                     board name; DRM fdinfo's holders (drm-memory-vram, drm-resident-vram, one client counted once)
  Windows            the PowerShell script's lines as Windows PowerShell 5.1 writes them (tab-joined rows, the {"value": [...]} of a list), Get-Counter's
                     rows inside it, typeperf's CSV: an AMD adapter, an Intel one, Microsoft's Basic Render Driver, a process on each; the registry's
                     LUIDs as a QWORD (decimal, signed) and as binary bytes, a stale entry of a LUID given again, qwMemorySize and the old MemorySize
  the engine         /hardware's Vulkan GPUs: memory from ggml's free and total, a driver without VK_EXT_memory_budget (free = total) said as not
                     told, CUDA and SYCL left to their readers; matched to the cards by vendor and memory
  gpu_live           only where no NVIDIA card answers or the engine runs on Vulkan; the rows and their «na» in live(), others(), the engine's card,
                     Engine → Performance's rows; the Windows sampler on a made-up PowerShell (its first load not read) and typeperf after it
  perf               an hour's load over the minutes that had one, its memory where one was read; an hour kept before as it was
  topology, lab.py   the AMD card on the bus; machine_state, live_roles and gpus_now as lab.py has them (their own text, run on stubs)

   python3 lab/test_gpu_other_3114.py"""
import ast
import json
import os
import sqlite3
import sys
import tempfile
import time
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gpu_other as go  # noqa: E402
import gpu_live  # noqa: E402
import perf  # noqa: E402
import topology  # noqa: E402
import winx  # noqa: E402
from proc_name import proc_name  # noqa: E402

bad, n = [], [0]


def ok(what, cond, got=""):
    n[0] += 1
    print(("  ok    " if cond else "  FAIL  ") + what + ("" if cond else f"   ({str(got)[:600]})"))
    if not cond:
        bad.append(what)


def w(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def card_dir(sysfs, card, bdf, vendor, driver, files, hwmon=None):
    """a DRM card as sysfs lays it: class/drm/cardN/device → devices/…/BDF, its driver a link into bus/pci/drivers"""
    dev = Path(sysfs) / "devices" / "pci0000:00" / bdf
    dev.mkdir(parents=True, exist_ok=True)
    w(dev / "vendor", vendor + "\n")
    drv = Path(sysfs) / "bus" / "pci" / "drivers" / driver
    drv.mkdir(parents=True, exist_ok=True)
    if not (dev / "driver").exists():
        (dev / "driver").symlink_to(drv)
    for k, v in files.items():
        w(dev / k, str(v) + "\n")
    if hwmon:
        for k, v in hwmon.items():
            w(dev / "hwmon" / "hwmon3" / k, str(v) + "\n")
    c = Path(sysfs) / "class" / "drm" / card
    c.mkdir(parents=True, exist_ok=True)
    (c / "device").symlink_to(dev)
    return dev


PCI_IDS = ("# a made-up pci.ids, its shape as hwdata's\n"
           "10de  NVIDIA Corporation\n\t2204  GA102 [GeForce RTX 3090]\n"
           "1002  Advanced Micro Devices, Inc. [AMD/ATI]\n"
           "\t164e  Raphael\n"
           "\t744c  Navi 31 [Radeon RX 7900 XT/7900 XTX/7900M]\n\t\t1002 0e3b  Radeon RX 7900 XTX\n\t\t1da2 471e  NITRO+ RX 7900 XTX Vapor-X\n"
           "1022  Advanced Micro Devices, Inc. [AMD]\n")


def machine(root):
    """the made-up AMD machine: a 7900 XTX at 03:00.0, a Ryzen's Radeon at 0c:00.0 (no hwmon, no load), an RTX 3090, an old radeon card, a connector"""
    s = Path(root) / "sys"
    card_dir(s, "card1", "0000:03:00.0", "0x1002", "amdgpu",
             {"device": "0x744c", "subsystem_vendor": "0x1002", "subsystem_device": "0x0e3b", "gpu_busy_percent": 37,
              "mem_info_vram_used": 9663676416, "mem_info_vram_total": 25753026560, "mem_info_gtt_used": 52428800},
             {"temp1_input": 54000, "temp1_label": "edge", "temp2_input": 71000, "temp2_label": "junction", "power1_average": 187000000, "power1_label": "PPT"})
    card_dir(s, "card2", "0000:0c:00.0", "0x1002", "amdgpu",
             {"device": "0x164e", "subsystem_vendor": "0x1043", "subsystem_device": "0x8877", "mem_info_vram_used": 268435456, "mem_info_vram_total": 536870912})
    card_dir(s, "card0", "0000:01:00.0", "0x10de", "nvidia", {"device": "0x2204"})
    card_dir(s, "card4", "0000:05:00.0", "0x1002", "radeon", {"device": "0x6798"})
    (s / "class" / "drm" / "card1-DP-1").mkdir(parents=True)
    w(Path(root) / "pci.ids", PCI_IDS)
    return str(s), (str(Path(root) / "pci.ids"),)


def proc_tree(root):
    """/proc with DRM files: the engine (4242) holding 9 GiB on the 7900 XTX through two files of one client, Xorg (999) 300 MiB by a newer kernel's
    key, a browser on the Ryzen's Radeon, a process with a file that is no DRM one"""
    p = Path(root) / "proc"

    def fd(pid, num, target, info=None, comm="x"):
        d = p / str(pid)
        (d / "fd").mkdir(parents=True, exist_ok=True)
        (d / "fdinfo").mkdir(parents=True, exist_ok=True)
        (d / "fd" / str(num)).symlink_to(target)
        w(d / "comm", comm + "\n")
        if info is not None:
            w(d / "fdinfo" / str(num), info)
    fd(4242, 5, "/dev/dri/renderD128", "pos:\t0\ndrm-driver:\tamdgpu\ndrm-pdev:\t0000:03:00.0\ndrm-client-id:\t12\ndrm-memory-vram:\t9437184 KiB\n", "yue-server")
    fd(4242, 6, "/dev/dri/renderD128", "drm-driver:\tamdgpu\ndrm-pdev:\t0000:03:00.0\ndrm-client-id:\t12\ndrm-memory-vram:\t9437184 KiB\n", "yue-server")
    fd(999, 9, "/dev/dri/card1", "drm-driver:\tamdgpu\ndrm-pdev:\t0000:03:00.0\ndrm-client-id:\t3\ndrm-resident-vram:\t307200 KiB\ndrm-memory-vram:\t1 KiB\n", "Xorg")
    fd(1500, 4, "/dev/dri/renderD129", "drm-driver:\tamdgpu\ndrm-pdev:\t0000:0c:00.0\ndrm-client-id:\t7\ndrm-memory-vram:\t102400 KiB\n", "firefox")
    fd(1600, 3, "/dev/null", "flags:\t02\n", "cat")
    return str(p)


# ── amdgpu's sysfs ───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
with tempfile.TemporaryDirectory() as tmp:
    sysfs, ids = machine(tmp)
    cards = go.amd_cards(sysfs, ids)
    ok("amdgpu's cards alone, in PCI order: the 7900 XTX and the Ryzen's Radeon (NVIDIA's, radeon's and the connector left out)",
       [c["bdf"] for c in cards] == ["0000:03:00.0", "0000:0c:00.0"], cards)
    x, r = cards
    ok("the 7900 XTX named by pci.ids' own board line (1002:0e3b), its memory 24 560 MiB", x["name"] == "Radeon RX 7900 XTX" and x["named_by"] == "pci.ids"
       and x["total_mb"] == 24560 and x["pci"] == "1002:744c" and x["hwmon"], x)
    ok("the Ryzen's Radeon by its family where its board is not listed (Raphael), no hwmon", r["name"] == "Raphael" and r["hwmon"] is None, r)
    row, na = go.amd_sample(x)
    ok("a look at the 7900 XTX: load 37 %, 9 216 of 24 560 MiB, edge 54 °C (not the junction's 71), 187 W from power1_average, nothing missing",
       row == [37, 9216, 24560, 54.0, 187.0] and na == {}, (row, na))
    row, na = go.amd_sample(r)
    ok("the Ryzen's Radeon: no load and no sensors said with why, never 0", row == [None, 256, 512, None, None] and na == {
        "util": go.NA_UTIL, "temp": go.NA_HWMON, "power": go.NA_HWMON}, (row, na))
    os.remove(Path(x["hwmon"]) / "power1_average")
    w(Path(x["hwmon"]) / "power1_input", "203500000\n")
    os.remove(Path(x["hwmon"]) / "temp1_label")
    os.remove(Path(x["hwmon"]) / "temp2_label")
    w(Path(x["dev"]) / "gpu_busy_percent", "100\n")
    row, na = go.amd_sample(x)
    ok("a newer kernel's power1_input in power1_average's place (203.5 W); with no labels the first temperature; load 100", row[0] == 100 and row[3] == 54.0
       and row[4] == 203.5 and na == {}, (row, na))
    w(Path(x["dev"]) / "product_name", "AMD Radeon RX 7900 XTX MBA\n")
    ok("the board's own product_name over pci.ids", go.amd_cards(sysfs, ids)[0]["name"] == "AMD Radeon RX 7900 XTX MBA")
    ok("a fake pci.ids missing: the card by its ids", go.amd_cards(sysfs, ("/nonexistent",))[1]["name"] == "AMD GPU [1002:164e]")
    ok("no sysfs at all (Windows, macOS): none", go.amd_cards(os.path.join(tmp, "nothing")) == [])
    procs = proc_tree(tmp)
    held = go.drm_holders(["0000:03:00.0", "0000:0c:00.0"], procs)
    ok("DRM fdinfo: the engine's 9 GiB once though it holds two files of one client, Xorg by drm-resident-vram, the browser on the other card",
       held == {"0000:03:00.0": {4242: 9216.0, 999: 300.0}, "0000:0c:00.0": {1500: 100.0}}, held)
    ok("only the cards asked", go.drm_holders(["0000:0c:00.0"], procs) == {"0000:0c:00.0": {1500: 100.0}} and go.drm_holders([], procs) == {})
    ok("a process's name from its comm", go.proc_name(4242, procs) == "yue-server" and go.proc_name(7, procs) == "7")

    # ── topology: the AMD card on the bus beside the others
    import test_topology as tt
    topo_root = tt.forge(os.path.join(tmp, "topo"))
    d = topology.gather(run=tt.smi(nvidia=False), sysfs=topo_root, arc=tt.ARC, other=[(200, "0000:05:00.0", "Radeon RX 7900 XTX")])
    amd = [c for c in d["cards"] if c["kind"] == "amd"]
    ok("Topology lists the AMD card as GPU0 with its link read at its slot, the Arc still there", len(amd) == 1 and amd[0]["label"] == "GPU0"
       and amd[0]["index"] == 200 and amd[0]["link"] and [c["kind"] for c in d["cards"]] == ["intel", "amd"], d["cards"])
    d2 = topology.gather(run=tt.smi(nvidia=False), sysfs=topo_root, arc=tt.ARC, other=lambda: (_ for _ in ()).throw(RuntimeError("no")))
    ok("a failing list of other cards leaves the rest as it was", [c["kind"] for c in d2["cards"]] == ["intel"])

# ── Windows: the script's lines, typeperf, the registry ─────────────────────────────────────────────────────────────────────────────────────────
AMD, INTEL, BASIC = "luid_0x00000000_0x0000D1B5", "luid_0x00000000_0x0000E2C7", "luid_0x00000000_0x00010A21"
# the DirectX key: the 7900 XTX by a QWORD (decimal), the Intel iGPU's LUID as binary bytes, the Basic Render Driver, and a stale entry of a card
# gone whose LUID was given to the 7900 XTX at a later boot (its name is no longer in the display class key)
REG = {"adapters": ["AMD Radeon RX 7900 XTX\t53685\t25753026560\t4098",
                    "Intel(R) UHD Graphics 770\thex:c7e2000000000000\t134217728\t32902",
                    "Microsoft Basic Render Driver\t68129\t0\t5140",
                    "NVIDIA GeForce GTX 1060 6GB\t53685\t6442450944\t4318"],
       "display": ["AMD Radeon RX 7900 XTX\tpci\\ven_1002&dev_744c&subsys_0e3b1002\t25753026560\t",
                   "Intel(R) UHD Graphics 770\tpci\\ven_8086&dev_4680\t\thex:00000008",
                   "Microsoft Basic Display Adapter\troot\\basicdisplay\t\t"]}
ENG = {"t": 1764400000.0, "eng_by": "cim", "mem_by": "cim", "proc_by": "cim",
       "eng": [f"pid_4242_{AMD}_phys_0_eng_0_engtype_3D\t12.5", f"pid_4242_{AMD}_phys_0_eng_1_engtype_Compute_0\t61", f"pid_777_{AMD}_phys_0_eng_1_engtype_Compute_0\t20",
               f"pid_777_{AMD}_phys_0_eng_2_engtype_Copy\t3", f"pid_9_{INTEL}_phys_0_eng_0_engtype_3D\t4", f"pid_9_{BASIC}_phys_0_eng_0_engtype_3D\t0",
               "something else entirely\t50"],
       "mem": [f"{AMD}_phys_0\t9898557440", f"{INTEL}_phys_0\t104857600", f"{BASIC}_phys_0\t0"],
       "proc": [f"pid_4242_{AMD}_phys_0\t9663676416", f"pid_777_{AMD}_phys_0\t209715200", f"pid_9_{INTEL}_phys_0\t52428800"]}

ok("an instance's name read: pid, LUID in one spelling, engine and its type", go.parse_instance("pid_4242_luid_0x00000000_0x0000d1b5_phys_0_eng_1_engtype_Compute_0")
   == (4242, AMD, 0, 1, "Compute_0") and go.parse_instance(f"{AMD}_phys_0") == (None, AMD, 0, None, "") and go.parse_instance("_Total") is None)
named, display = go.registry(REG)
ok("the registry: the 7900 XTX's LUID from a QWORD, the iGPU's from binary bytes, the stale GTX 1060 of the same LUID left out",
   named[AMD] == {"name": "AMD Radeon RX 7900 XTX", "vendor": "AMD", "total_mb": 24560} and named[INTEL]["name"] == "Intel(R) UHD Graphics 770"
   and named[INTEL]["total_mb"] == 128 and named[BASIC]["vendor"] == "Microsoft", named)
ok("the display class key: qwMemorySize, an older driver's binary MemorySize (128 MiB), the basic display adapter marked", [(d["name"][:9], d["total_mb"], d["basic"])
   for d in display] == [("AMD Radeo", 24560, False), ("Intel(R) ", 128, False), ("Microsoft", None, True)], display)
neg = go.registry({"adapters": ["X\t-4294967296\t1\t4098"]})[0]
ok("a QWORD that PowerShell gives as a negative Int64 is the same LUID", list(neg) == ["luid_0xFFFFFFFF_0x00000000"], neg)
cards = go.wddm(ENG, REG, engine=[], engine_pid=4242)
a, i = cards.get(AMD), cards.get(INTEL)
ok("the 7900 XTX: load 81 % (Compute_0's 61 + 20 over its processes, the busiest engine), 9 440 MiB used of 24 560, two processes, the engine's",
   a and a["util"] == 81.0 and a["used_mb"] == 9440 and a["total_mb"] == 24560 and a["procs"] == {4242: 9216, 777: 200} and a["engine"], a)
ok("the Intel iGPU: load 4 %, 100 MiB, not the engine's", i and i["util"] == 4.0 and i["used_mb"] == 100 and not i["engine"], i)
ok("Microsoft's Basic Render Driver and a name of another shape left out", set(cards) == {AMD, INTEL}, list(cards))
legacy = dict(ENG, mem=[{"value": [f"{AMD}_phys_0", 9898557440], "Count": 2}], eng=f"pid_4242_{AMD}_phys_0_eng_1_engtype_Compute_0\t55,5")
c2 = go.wddm(legacy, REG)
ok("Windows PowerShell 5.1's {\"value\": [...]} of a list, a single row as itself, a decimal comma: read alike", c2[AMD]["used_mb"] == 9440 and c2[AMD]["util"] == 55.5, c2.get(AMD))
c3 = go.wddm(ENG, {"display": REG["display"]}, engine=[{"description": "AMD Radeon RX 7900 XTX", "vendor": "AMD", "total_mb": 24560}], engine_pid=4242)
ok("no DirectX key: the 7900 XTX named by the engine's own Vulkan device (it holds the most there), the iGPU by the display class key's one left",
   c3[AMD]["name"] == "AMD Radeon RX 7900 XTX" and c3[AMD]["named_by"] in ("engine", "display class") and c3[AMD]["total_mb"] == 24560, c3)
c4 = go.wddm(dict(ENG, eng=[]), {}, engine=[], engine_pid=None)
ok("no engine rows and no registry: the load not read (None), the adapters named by nothing still listed by their memory", c4[AMD]["util"] is None
   and c4[AMD]["name"] == "" and c4[AMD]["used_mb"] == 9440, c4.get(AMD))
line = "﻿" + json.dumps(ENG)
ok("a line of the script, its console's BOM taken off", go.parse_ps_line(line)["mem_by"] == "cim" and go.parse_ps_line("garbage") is None
   and go.parse_ps_line("[1, 2]") is None)
counter = dict(ENG, eng_by="counter", eng=[[f"pid_4242_{AMD}_phys_0_eng_1_engtype_Compute_0".lower(), 70.0]])
ok("Get-Counter's rows inside the script (lower-case instance names, pairs): read as the classes'", go.wddm(counter, REG)[AMD]["util"] == 70.0)
host = "\\\\WIN-TESTER\\"
TYPEPERF = ("\r\n\"(PDH-CSV 4.0)\",\"" + host + f"GPU Engine(pid_4242_{AMD}_phys_0_eng_1_engtype_Compute_0)\\Utilization Percentage\",\"" + host +
            f"GPU Engine(pid_9_{INTEL}_phys_0_eng_0_engtype_3D)\\Utilization Percentage\",\"" + host + f"GPU Adapter Memory({AMD}_phys_0)\\Dedicated Usage\",\"" +
            host + f"GPU Adapter Memory({INTEL}_phys_0)\\Dedicated Usage\",\"" + host + f"GPU Process Memory(pid_4242_{AMD}_phys_0)\\Dedicated Usage\"\r\n"
            "\"11/29/2026 10:00:01.120\",\"0.000000\",\"0.000000\",\"9898557440.000000\",\"104857600.000000\",\"9663676416.000000\"\r\n"
            "\"11/29/2026 10:00:02.131\",\"64.250000\",\"2.000000\",\"9898557440.000000\",\"104857600.000000\",\"9663676416.000000\"\r\n"
            "\r\nExiting, please wait...\r\nThe command completed successfully.\r\n")
tp = go.parse_typeperf(TYPEPERF)
c5 = go.wddm(tp, REG, engine=[], engine_pid=4242)
ok("typeperf's CSV: its last sample (64.25 %, not the first look's 0), the memory and the engine's process", tp["by"] == "typeperf" and c5[AMD]["util"] == 64.2
   and c5[AMD]["used_mb"] == 9440 and c5[AMD]["procs"] == {4242: 9216} and c5[INTEL]["util"] == 2.0, c5)
ok("typeperf that printed no table (a localized Windows: its paths are its language's) is none", go.parse_typeperf("Error: No valid counters.\r\n") is None)
ok("both scripts are one PowerShell line with no double quote (passed whole to -Command), the loop and the single look", "\"" not in go.WIN_PS_LOOP
   and "\n" not in go.WIN_PS_LOOP and go.WIN_PS_ONCE.endswith("RuachLook @('mem', 'proc')") and "Win32_PerfFormattedData_GPUPerformanceCounters_GPUEngine" in go.WIN_PS_LOOP
   and "AdapterRAM" not in go.WIN_PS_LOOP and "HardwareInformation.qwMemorySize" in go.WIN_PS_LOOP)

# ── the engine's own report ─────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
HW = {"gpus": [{"name": "Vulkan0", "description": "AMD Radeon RX 7900 XTX (RADV NAVI31)", "total_bytes": 25753026560, "free_bytes": 15032385536},
               {"name": "Vulkan1", "description": "Intel(R) Arc(TM) A380 Graphics (Intel open-source Mesa driver)", "total_bytes": 6442450944, "free_bytes": 6442450944},
               {"name": "CUDA0", "description": "NVIDIA GeForce RTX 3090", "total_bytes": 25438126080, "free_bytes": 1000},
               {"name": "SYCL0", "description": "Intel(R) Arc(TM) Pro B50 Graphics", "total_bytes": 17095983104, "free_bytes": 4648960},
               {"name": "Vulkan2", "description": "llvmpipe", "total_bytes": 0, "free_bytes": 0}], "loaded_bytes": 9174831360, "busy": True}
devs = go.engine_devices(HW)
ok("the engine's Vulkan GPUs alone (CUDA's and SYCL's have their readers): 10 224 MiB used on the 7900 XTX, the driver's own words off its name",
   [d["name"] for d in devs] == ["Vulkan0", "Vulkan1", "Vulkan2"] and devs[0]["description"] == "AMD Radeon RX 7900 XTX" and devs[0]["used_mb"] == 10224
   and devs[0]["vendor"] == "AMD" and devs[0]["na"] == {}, devs)
ok("a driver that says all its memory is free (no VK_EXT_memory_budget): used not told, said so; no size at all: neither", devs[1]["used_mb"] is None
   and devs[1]["na"] == {"used": go.NA_BUDGET} and devs[1]["total_mb"] == 6144 and devs[2]["total_mb"] is None and devs[2]["used_mb"] is None, devs[1:])
ok("an engine that does not answer, or answers no list: none", go.engine_devices(None) == [] and go.engine_devices({"gpus": "x"}) == [] and go.engine_devices([]) == [])
amdc = [{"key": "amd:0000:03:00.0", "vendor": "AMD", "total_mb": 24560}, {"key": "amd:0000:0c:00.0", "vendor": "AMD", "total_mb": 512}]
ok("matched by vendor and memory: Vulkan0 is the 7900 XTX, the Intel GPU none of the AMD cards", go.match(amdc, devs) == {0: "amd:0000:03:00.0"}, go.match(amdc, devs))
ok("memory more than 6 % apart is another card", go.match([{"key": "k", "vendor": "AMD", "total_mb": 16384}], devs[:1]) == {})
ok("vendors read from names", [go.vendor_of(s) for s in ("AMD Radeon RX 7900 XTX", "Radeon RX 6600", "Intel(R) Arc(TM) A770", "NVIDIA GeForce RTX 4090", "Apple M3", "llvmpipe")]
   == ["AMD", "AMD", "Intel", "NVIDIA", "Apple", ""])
ok("the lab's names for the cards from 200: GPU0, GPU1 (the Arcs' XPU and CUDA's GPU as they were)", [proc_name(x) for x in (200, 201, 100, 0, "0+1")]
   == ["GPU0", "GPU1", "XPU0", "GPU0", "GPU0+1"])


# ── gpu_live on made-up machines ────────────────────────────────────────────────────────────────────────────────────────────────────────────────
def reset(nvidia, kind, nt=False):
    """gpu_live as a fresh lab on a machine of this shape: its samplers marked running so that nothing is started (no nvidia-smi here)"""
    gpu_live.RING.clear()
    gpu_live.NAMES.clear()
    gpu_live.OT.update(keys={}, meta={}, wanted=None, wanted_at=0.0, amd=None, amd_at=0.0, hw=None, hw_at=0.0, pid=None, pid_at=0.0, holders={},
                       holders_at=0.0, reg=None, error="", by="", once=None, once_at=0.0, kind=kind, kind_at=time.time() + 3600, empty_at=0.0)
    winx._CARD[:] = [nvidia]
    winx.NT = nt
    gpu_live.STATE.update(running=True, asked=time.time(), error="" if nvidia else winx.NO_NVSMI)
    gpu_live.XE.update(running=True, cards=[])
    gpu_live.OT["running"] = True


NT0 = winx.NT
with tempfile.TemporaryDirectory() as tmp:
    sysfs, ids = machine(tmp)
    procs = proc_tree(tmp)
    amd_list = go.amd_cards(sysfs, ids)
    real = (go.amd_cards, go.drm_holders, go.proc_name, gpu_live._engine_pid, gpu_live._engine_hw)
    go.amd_cards = lambda *a, **k: amd_list
    go.drm_holders = lambda bdfs, proc=procs: real[1](bdfs, procs)
    go.proc_name = lambda pid, proc=procs: real[2](pid, procs)
    gpu_live._engine_pid = lambda: 4242
    hw = {"gpus": [HW["gpus"][0], HW["gpus"][1]]}
    gpu_live._engine_hw = lambda: hw
    isdir = os.path.isdir
    os.path.isdir = lambda p: True if p == "/sys/class/drm" else isdir(p)
    try:
        reset(True, "sycl")
        ok("a CUDA machine whose Studio runs SYCL (the Forge): the other cards not read, nothing listed", not gpu_live.others_wanted() and gpu_live.others() == []
           and gpu_live.engine_card() is None and gpu_live.perf_rows() is None)
        reset(True, "vulkan")
        ok("a CUDA machine whose Studio runs the Vulkan engine: read", gpu_live.others_wanted())
        reset(False, "vulkan")
        ok("no NVIDIA card answers: read", gpu_live.others_wanted())
        looked = gpu_live._look_linux()
        by = {c["key"]: c for c in looked}
        x = by["amd:0000:03:00.0"]
        ok("the 7900 XTX: GPU0 (index 200), the engine's by its own process's memory there, named by the engine's Vulkan device, its holders",
           gpu_live._index("amd:0000:03:00.0") == 200 and x["engine"] and x["name"] == "AMD Radeon RX 7900 XTX" and x["row"][1:] == [37, 9216, 24560, 54.0, 187.0]
           and x["procs"][:2] == [[4242, "yue-server", 9216], [999, "Xorg", 300]] and x["source"] == "amdgpu", x)
        y = by["amd:0000:0c:00.0"]
        ok("the Ryzen's Radeon: GPU1, not the engine's, its load and sensors not read and why", gpu_live._index("amd:0000:0c:00.0") == 201 and not y["engine"]
           and y["row"][1] is None and y["na"]["util"] == go.NA_UTIL and y["na"]["temp"] == go.NA_HWMON, y)
        e = by.get("engine:Vulkan1")
        ok("the engine's other Vulkan GPU, which no sysfs reader matched: its memory size alone, its load not read (no budget: no use either)", e and e["source"] == "engine"
           and e["row"][1:] == [None, None, 6144, None, None] and e["na"]["util"] == go.NA_ENGINE and e["na"]["used"] == go.NA_BUDGET, e)
        gpu_live._put(looked)
        out = gpu_live.live()
        cs = {c["index"]: c for c in out["cards"]}
        ok("live(): the other cards in the rows with their reader, their «na» and the engine's mark; no «no nvidia-smi» once they are there",
           cs[200]["source"] == "amdgpu" and cs[200]["engine"] and cs[201]["na"]["util"] == go.NA_UTIL and cs[202]["source"] == "engine"
           and out["error"] == "" and cs[200]["samples"][-1][1:] == [37, 9216, 24560, 54.0, 187.0], out)
        lst = gpu_live.others()
        ok("others(): from the sampler's last rows, the engine's card 200, Engine → Performance's rows (load or None, memory %)",
           [c["index"] for c in lst] == [200, 201, 202] and lst[0]["bdf"] == "0000:03:00.0" and gpu_live.engine_card() == 200
           and gpu_live.perf_rows()[0] == (37, 100.0 * 9216 / 24560) and gpu_live.perf_rows()[2] == (None, None), lst)
        for i in list(gpu_live.RING):
            gpu_live.RING[i][-1][0] -= 60                # a minute old: the sampler stopped
        lst2 = gpu_live.others()
        ok("the sampler stopped: one look of its own, the same cards", [c["index"] for c in lst2] == [200, 201, 202] and lst2[0]["used_mb"] == 9216, lst2)
        rep = gpu_live.report()
        ok("/gpus/read: nvidia-smi not answering, the engine's kind, the cards and what sysfs had", rep["nvidia_smi"] is False and rep["engine_now"] == "vulkan"
           and rep["others_read"] and len(rep["cards"]) == 3 and "drm" in rep["seen"], rep)
        hw["gpus"] = []
        reset(False, "cpu")
        gpu_live._put(gpu_live._look_linux())
        ok("the engine on the processor: no card is the engine's, the AMD cards still read", gpu_live.engine_card() is None
           and [c["index"] for c in gpu_live.others()] == [200, 201])

        # Windows: the made-up PowerShell, then typeperf
        reset(False, "vulkan", nt=True)
        hw["gpus"] = [HW["gpus"][0]]
        real_popen, real_run = gpu_live.subprocess.Popen, gpu_live.subprocess.run
        reg_line = json.dumps(REG)

        class FakePS:
            def __init__(self, args, **kw):
                assert args[0] == "powershell.exe" and args[-1] == go.WIN_PS_LOOP, args
                self.stdout = iter(["﻿" + reg_line + "\n", json.dumps(ENG) + "\n", "\n", json.dumps(dict(ENG, eng=ENG["eng"][1:])) + "\n"])

            def terminate(self):
                pass

            def wait(self, timeout=None):
                return 0
        gpu_live.subprocess.Popen = FakePS
        gpu_live._run_win()
        idx = gpu_live._index("wddm:" + AMD)
        ring = list(gpu_live.RING[idx])
        ok("Windows' sampler: the registry from its first line, the first look's load not read (a CIM class's first look says 0), then 61+20 = 81 %",
           len(ring) == 2 and ring[0][1] is None and ring[1][1] == 81.0 and ring[1][2] == 9440 and ring[1][3] == 24560, ring)
        meta = gpu_live.OT["meta"][idx]
        ok("its card: the engine's (pid 4242 holds the most there), no temperature nor power and why, read from wddm", meta["engine"] and meta["source"] == "wddm"
           and meta["na"]["temp"] == go.NA_WIN and meta["na"]["power"] == go.NA_WIN and gpu_live.OT["by"] == "cim", meta)
        ok("the Intel iGPU beside it, the Basic Render Driver not", gpu_live._index("wddm:" + INTEL) in gpu_live.RING and gpu_live.NAMES[gpu_live._index("wddm:" + INTEL)]
           == "Intel(R) UHD Graphics 770" and gpu_live._index("wddm:" + BASIC) not in gpu_live.RING)
        reset(False, "vulkan", nt=True)
        calls = []

        def no_ps(args, **kw):
            raise FileNotFoundError(2, "powershell.exe not found")

        def typeperf(args, **kw):
            calls.append(args[0])
            return types.SimpleNamespace(stdout=TYPEPERF if len(calls) == 1 else "Error: No valid counters.", returncode=0)
        gpu_live.subprocess.Popen, gpu_live.subprocess.run = no_ps, typeperf
        sleep = gpu_live.time.sleep
        gpu_live.time.sleep = lambda s: None
        gpu_live._run_win()
        gpu_live.time.sleep = sleep
        idx = gpu_live._index("wddm:" + AMD)
        ok("no PowerShell: typeperf's English paths, a look every round until it gives no table (then said)", calls == ["typeperf", "typeperf"]
           and list(gpu_live.RING[idx])[-1][1] == 64.2 and gpu_live.OT["error"] == gpu_live.NO_WDDM, (calls, gpu_live.OT["error"]))
        gpu_live.subprocess.Popen, gpu_live.subprocess.run = real_popen, real_run
    finally:
        go.amd_cards, go.drm_holders, go.proc_name, gpu_live._engine_pid, gpu_live._engine_hw = real
        os.path.isdir = isdir
        winx.NT = NT0
        winx._CARD[:] = []

# ── perf: an hour honest about the minutes nobody read ─────────────────────────────────────────────────────────────────────────────────────────
with tempfile.TemporaryDirectory() as kit:
    (Path(kit) / "outputs").mkdir()
    perf.STATE.update(db=None, kit=Path(kit), outputs=Path(kit) / "outputs", cpu=(0, 0))
    real = (perf._cpu, perf._ram, perf._gpus, perf._others)
    perf._cpu, perf._ram, perf._gpus = (lambda: 10.0), (lambda: 20.0), (lambda: None)
    feed = [[(50.0, 30.0)], [(None, 40.0)], None]
    perf._others = lambda: feed.pop(0)
    for _ in range(3):
        perf.sample()
    m = perf.report()["machine"][-1]
    ok("three minutes, a load in one of them: the hour's load 50 % (not 16.7 %), its memory's highest 40 %", m["gpu"] == 50.0 and m["vram"] == 40.0, m)
    c = sqlite3.connect(str(Path(kit) / "user" / "perf.sqlite"))
    h = int(time.time() // 3600)
    c.execute("INSERT OR REPLACE INTO hours (hour, n, cpu, ram, gpu, vram, gpus, gn, vn) VALUES (?, 4, 40, 80, 100, 60, 1, NULL, NULL)", (h - 1,))
    c.commit()
    m0 = perf.report()["machine"][-2]
    ok("an hour kept before (gn NULL): as it always was, the load over every minute", m0["gpu"] == 25.0 and m0["vram"] == 60.0, m0)
    perf._others = lambda: None
    c.close()
    perf.STATE["db"].close()
    perf.STATE.update(db=None, kit=Path(kit) / "second")
    perf.sample()
    m2 = perf.report()["machine"][-1]
    ok("a minute with no card read at all: no load and no memory for the hour, never 0 %", m2["gpu"] is None and m2["vram"] is None, m2)
    perf._cpu, perf._ram, perf._gpus, perf._others = real
    perf.STATE["db"] = None


# ── lab.py's own text: machine_state, live_roles, gpus_now on stubs ─────────────────────────────────────────────────────────────────────────────
def lab_funcs(names, ns):
    tree = ast.parse((HERE / "lab.py").read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name in names:
            exec(compile(ast.Module(body=[node], type_ignores=[]), "lab.py", "exec"), ns)
    return ns


AMDC = {"index": 200, "name": "Radeon RX 7900 XTX", "vendor": "AMD", "source": "amdgpu", "engine": True, "total_mb": 24560, "used_mb": 9216, "util": 37,
        "temp": 54.0, "watts": 187.0, "na": {}, "procs": [], "bdf": "0000:03:00.0"}


def no_cuda():
    raise RuntimeError(winx.NO_NVSMI)


ns = lab_funcs({"machine_state", "live_roles", "gpus_now", "gpus_state"}, {
    "machine": types.SimpleNamespace(cards=no_cuda, has_bf16_cores=lambda c: True), "gpu_live": types.SimpleNamespace(others=lambda: [AMDC], _xe_cards=lambda: []),
    "artist": types.SimpleNamespace(qwen_ready=lambda q: False), "ART_NEED": {"qwen2512-q6": 20480, "qwen2512-q4": 15872}, "ART_STREAM_NEED": {"qwen2512-q4": 6144},
    "gpu_roles": types.SimpleNamespace(studio_now=lambda: None, engine_now=lambda: "vulkan", amd_new_now=lambda: False, engines=lambda k: ["vulkan", "cpu"], load=lambda k, c: {"studio": 0, "train": [0], "jobs": [0]},
                                       path=lambda k: Path("/nonexistent")),
    "training": types.SimpleNamespace(gpus=lambda: {"error": winx.NO_NVSMI}, RUNS={}), "gpu_guard": types.SimpleNamespace(snapshot=no_cuda, HEAVY_MB=2048),
    "KIT": "/nonexistent", "subprocess": __import__("subprocess"), "sys": sys, "time": time, "threading": __import__("threading"),
    "LIVE_ROLES": {"at": 0.0, "value": None}, "GPUS": {"at": 0.0, "value": None}, "GPUS_LOCK": __import__("threading").Lock(), "GPUS_TTL_S": 2.0})
m = ns["machine_state"]()
ok("the first start's scan on an AMD machine: its card (GPU0 · its memory, compute unknown, read from amdgpu), the Studio's, the painters CUDA's",
   m["cards"] == [{"index": 200, "name": "Radeon RX 7900 XTX", "total_mb": 24560, "compute": None, "limit_mb": None, "bf16_cores": None, "kind": "amdgpu"}]
   and m["studio"] == 200 and m["painter"]["suggest"] == "" and "NVIDIA" in m["painter"]["why"] and winx.NO_NVSMI in m["cuda_error"], m)
ns["gpu_live"].others = lambda: []
ok("and with no card of any kind: the error as before", ns["machine_state"]() == {"cards": [], "error": winx.NO_NVSMI})
ns["gpu_live"].others = lambda: [AMDC]
g = ns["gpus_now"]()
ok("GET /gpus: the other cards and the one the engine computes on (studio_vk), the CUDA cards' error as before", g["others"] == [AMDC] and g["studio_vk"] == 200
   and g["cards"] == {"error": winx.NO_NVSMI} and g["guard"] == {"error": winx.NO_NVSMI}, g)
r = ns["live_roles"]()
ok("the live graphs' roles: the Vulkan GPU the engine holds is the Studio's card (framed in the log's column)", r.get("studio") == 200, r)
ns["gpu_live"].others = lambda: (_ for _ in ()).throw(OSError("sysfs gone"))
ns["GPUS"]["value"] = None
g2 = ns["gpus_now"]()
ok("a failing look at the other cards leaves GET /gpus as it was", g2["others"] == [] and g2["studio_vk"] is None and g2["cards"] == {"error": winx.NO_NVSMI}, g2)

print(("FAILED: " + "; ".join(bad)) if bad else f"all {n[0]} checks pass")
sys.exit(1 if bad else 0)
