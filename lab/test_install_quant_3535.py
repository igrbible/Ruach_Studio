"""HERESY 3535: the first model by the memory of an AMD or Intel card. A 7900 XTX of 24 GB began with m-a-p's 3B at Q5_K_M: launcher/setup_win.py forced it
where no NVIDIA card is, and fetch_models.py asked nvidia-smi alone. The registries are made up, as PowerShell prints them (their shapes are 3114's); the
Vulkan engine's look at the GPUs is a stand-in. Nothing is downloaded, no card touched.
    python3 lab/test_install_quant_3535.py"""
import contextlib
import io
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
KIT = HERE.parent
sys.path[:0] = [str(HERE), str(KIT / "launcher"), str(KIT / "heresy" / "root" / "launcher")]
import engine_kind  # noqa: E402
import gpu_other as G  # noqa: E402
import winx  # noqa: E402
winx.utf8_console = lambda *a: None
import fetch_models as F  # noqa: E402
import setup_win as W  # noqa: E402

bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:500] + ")"))
    if not ok:
        bad.append(what)


GB = 2 ** 30
BASIC = ("Microsoft Basic Render Driver\t68129\t0\t5140", "Microsoft Basic Display Adapter\troot\\basicdisplay\t\t")


def reg(*cards, gone=()):
    """cards: (name, vendor id, bytes); gone: adapters the DirectX key still names and the display class key no longer has"""
    a = [f"{n}\t{53685 + i}\t{b}\t{v}" for i, (n, v, b) in enumerate(cards)] + [f"{n}\t{53685 + i}\t{b}\t{v}" for i, (n, v, b) in enumerate(gone)] + [BASIC[0]]
    d = [f"{n}\tpci\\ven_{v:04x}&dev_744c\t{b}\t" for n, v, b in cards] + [BASIC[1]]
    return json.dumps({"adapters": a, "display": d})


def powershell(text):
    def run(cmd, **kw):
        assert cmd[0] == "powershell.exe" and "DirectX" in cmd[-1] and "RuachLook @(" not in cmd[-1], cmd[-1][-200:]
        return subprocess.CompletedProcess(cmd, 0, "\ufeff" + text + "\n", "")
    return run


XTX = ("AMD Radeon RX 7900 XTX", 0x1002, 24 * GB)
CASES = [
    ("RX 7900 XTX, 24 GB", [XTX], (), ["AMD Radeon RX 7900 XTX"], "Q8_0"),
    ("RX 7600, 8 GB (the registry's 8,176 MiB)", [("AMD Radeon RX 7600", 0x1002, 8573157376)], (), ["AMD Radeon RX 7600"], "Q8_0"),
    ("Intel Arc A380, 6 GB", [("Intel(R) Arc(TM) A380 Graphics", 0x8086, 6 * GB)], (), ["Intel(R) Arc(TM) A380 Graphics"], "Q6_K"),
    ("RX 6400, 4 GB", [("AMD Radeon RX 6400", 0x1002, 4 * GB)], (), ["AMD Radeon RX 6400"], "Q5_K_M"),
    ("Intel UHD 770 alone (128 MB of its own)", [("Intel(R) UHD Graphics 770", 0x8086, 128 * 2 ** 20)], (), ["Intel(R) UHD Graphics 770"], "Q5_K_M"),
    ("the 7900 XTX beside the processor's own graphics", [("AMD Radeon(TM) Graphics", 0x1002, 512 * 2 ** 20), XTX], (), ["AMD Radeon(TM) Graphics", "AMD Radeon RX 7900 XTX"], "Q8_0"),
    ("a 24 GB card that has gone, a 4 GB one here", [("AMD Radeon RX 6400", 0x1002, 4 * GB)], [("NVIDIA GeForce RTX 3090", 0x10DE, 24 * GB), XTX], ["AMD Radeon RX 6400"], "Q5_K_M"),
    ("the card in the registry and no GPU seen by the Vulkan engine (no driver)", [XTX], (), [], "Q5_K_M"),
    ("the engine's look failed", [XTX], (), None, "Q5_K_M"),
]
tmp = Path(tempfile.mkdtemp(prefix="quant-3535-"))
(tmp / "engine" / "vulkan").mkdir(parents=True)
(tmp / "engine" / "vulkan" / ("yue-server" + engine_kind.EXE)).write_bytes(b"x")
bare = Path(tempfile.mkdtemp(prefix="quant-3535-bare-"))
F.ROOT, F.nvidia_vram, F.SET_FILE = tmp, lambda: 0, tmp / "user" / "model-set"   # HERESY 3539: its answer is kept there, not in this Studio
real_cards, real_vk = G.windows_cards, G.vulkan_card


def quant(cards, gone, seen, root=tmp, **kw):
    G.windows_cards = lambda: real_cards(run=powershell(reg(*cards, gone=gone)))
    G.vulkan_card = lambda r: real_vk(root, nt=True, probe=lambda exe: seen)
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        q = F.card_quant(**kw)
    return q, out.getvalue()


for what, cards, gone, seen, want in CASES:
    q, said = quant(cards, gone, seen)
    check(f"{what}: {want}", q == want, (q, said))
q, said = quant([XTX], (), ["AMD Radeon RX 7900 XTX"])
check("  the card, its memory and the quant are said before anything is asked", "AMD Radeon RX 7900 XTX, 24.0 GB" in said and "Q8_0" in said, said)
q, said = quant([XTX], (), ["AMD Radeon RX 7900 XTX"], root=bare)
check("no Vulkan engine in this package: the processor sings, its quant as before", q == "Q5_K_M", q)
F.nvidia_vram = lambda: 24576
check("an NVIDIA card is asked first: BF16 at 24 GB, as before", quant([XTX], (), ["AMD Radeon RX 7900 XTX"])[0] == "BF16")
check("  8 GB of it: Q8_0; 6 GB: Q6_K; 4 GB: Q5_K_M", [setattr(F, "nvidia_vram", lambda v=v: v) or quant([], (), [])[0] for v in (8188, 6144, 4096)] == ["Q8_0", "Q6_K", "Q5_K_M"])
F.nvidia_vram = lambda: 24576
check("  the install without NVIDIA (--no-nvidia) looks past a driver left behind", quant([XTX], (), ["AMD Radeon RX 7900 XTX"], nvidia=False)[0] == "Q8_0")
check("PowerShell that does not answer: nothing guessed", real_cards(run=lambda *a, **k: (_ for _ in ()).throw(FileNotFoundError("powershell.exe"))) == [])

# ---- the install itself: setup_win.py no longer names the smallest, and the plan holds the 4.6B at the card's quant
calls = []
W.uv, W.requirements, W.packages, W.msvc_runtime = lambda: "uv", lambda cpu: tmp / "req.txt", lambda *a, **k: 0, lambda: None
W.subprocess.call = lambda cmd, **k: calls.append([str(c) for c in cmd]) or 0
with contextlib.redirect_stdout(io.StringIO()):
    W.main(["--cpu", "--yes"])
line = next(c for c in calls if c[1].endswith("fetch_models.py"))
check("setup_win.py --cpu (no NVIDIA card): fetch_models.py asked without a quant of its own", "--quant" not in line and "--no-nvidia" in line, line)
calls.clear()
with contextlib.redirect_stdout(io.StringIO()):
    W.main(["--torch-cpu"])
check("  an old NVIDIA card (--torch-cpu): that card's quant, as before", "--no-nvidia" not in calls[0] and "--quant" not in calls[0], calls[0])
ASKED = []
F.plan = lambda entries: (ASKED.append(entries) or [("get", 1, *e) for e in entries], (len(entries), len(entries), -1))
F.rev = lambda repo: "pin"
quant([XTX], (), ["AMD Radeon RX 7900 XTX"])
with contextlib.redirect_stdout(io.StringIO()):
    F.main(["--plan", "--no-nvidia"])
names = [e[2] for e in ASKED[-1]]
check("the plan on the 7900 XTX: the 4.6B at Q8_0 first, not the smallest 3B", names[0] == "YuE2-RS-FTW-4.6B-Q8_0.gguf" and not any("Q5_K_M" in n for n in names), names)

# ---- HERESY 3547: an update whose bigger model does not come, in a folder that has a model to sing with, stops no Studio
E = tmp / "models" / "engine"


def update(free, answer, *more, flags=("--in-install", "--no-nvidia"), kept=""):
    F.plan = lambda entries: ([("get", 10 ** 9, *e) for e in entries], (10 ** 9 * len(entries), len(entries), free))
    F.subprocess.run = lambda *a, **k: subprocess.CompletedProcess(a, 1, "", "no line")
    F.input = lambda q: (_ for _ in ()).throw(EOFError()) if answer is None else answer
    sleep = F.time.sleep
    F.time.sleep = lambda s: None
    F.SET_FILE.unlink(missing_ok=True)
    if kept:                                           # HERESY 3539: the choice made once: the plain question, not the one with two sets
        F.keep_set(kept)
    out = io.StringIO()
    try:
        with contextlib.redirect_stdout(out):
            return F.main([*flags, *more]), out.getvalue().strip().splitlines()[-1]
    finally:
        F.time.sleep = sleep


run_ = F.subprocess.run
WAYS = (("«n»", 10 ** 13, "n", 5), ("a full disk", 10 ** 6, "y", 1), ("nobody to answer", 10 ** 13, None, 5), ("a line that is down", 10 ** 13, "y", 1))
for what, free, answer, code in WAYS:
    check(f"a folder with no model, {what}: the install stops, code {code}, as before", update(free, answer)[0] == code)
(E / "yue2").mkdir(parents=True)
(E / "yue2" / "YuE2-3B-Q5_K_M.gguf").write_bytes(b"x")
check("  a backbone and no decoder: too", update(10 ** 13, "n")[0] == 5)
(E / "vae").mkdir()
(E / "vae" / "YuE2-Vae-F32.gguf").write_bytes(b"x")
for kept, words in (("", "asked «Sing now» or «Everything»"), ("song", "«Sing now» chosen before"), ("all", "«Everything» chosen before")):
    for what, free, answer, code in WAYS:
        got = update(free, answer, kept=kept)
        check(f"the 2.2.2 set here, {words}, {what}: the install ends whole and the Studio starts", got[0] == 0 and "goes on with the model that is here" in got[1], got)
    check("  asked by hand, as before", update(10 ** 13, "n", flags=(), kept=kept)[0] == 5 and update(10 ** 6, "y", flags=(), kept=kept)[0] == 1)
got = update(10 ** 13, "2")
check("  the line down after «Everything»: the same", got[0] == 0 and "goes on with the model" in got[1] and F.kept_set() == "all", got)
(E / "yue2" / "YuE2-3B-Q5_K_M.gguf").write_bytes(b"")
check("  an empty file is no model", update(10 ** 13, "n")[0] == 5)
F.subprocess.run = run_

# ---- Linux: amdgpu's sysfs
d = tmp / "sys" / "class" / "drm" / "card1" / "device"
d.mkdir(parents=True)
(tmp / "sys" / "amdgpu").mkdir()
(d / "driver").symlink_to(tmp / "sys" / "amdgpu")
for n, v in (("vendor", "0x1002"), ("device", "0x744c"), ("product_name", "AMD Radeon RX 7900 XTX"), ("mem_info_vram_total", str(24 * GB))):
    (d / n).write_text(v + "\n")
b = tmp / "build" / "build-vulkan"
b.mkdir(parents=True)
(b / "yue-server").write_bytes(b"x")
c = real_vk(tmp, nt=False, probe=lambda exe: ["AMD Radeon RX 7900 XTX (RADV NAVI31)"], cards=lambda: G.amd_cards(sysfs=str(tmp / "sys"), pci_ids=()))
check("Linux with a Vulkan engine built: the card by amdgpu's own files", c and c["total_mb"] == 24576, c)
print("all passed" if not bad else f"{len(bad)} FAILED")
sys.exit(1 if bad else 0)
