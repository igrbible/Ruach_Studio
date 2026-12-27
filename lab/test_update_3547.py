"""HERESY 3547: what an update and a package bring, from the hostile review before 2.2.3: the units start from a folder with a space in its name; a station with «Start with the
Studio» comes back after a reboot where no service is installed; the first model by an AMD card's memory on Linux; an update that says the Radio's service is new; the packages
carry every file of the room and of the listeners' page. No service, no card, no network is touched.
    .venv/bin/python lab/test_update_3547.py"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
KIT = HERE.parent
sys.path.insert(0, str(HERE))
import radio
import radio_keeper as rk
import radio_room

DEV = KIT / "heresy" / "root"                             # the workshop's tree; a release has the same files at its root
AT = DEV if (DEV / "systemd").is_dir() else KIT
T = Path(tempfile.mkdtemp(prefix="update-3547-"))
bad = []


def check(ok, what, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else f"  ({str(got)[:500]})"))
    if not ok:
        bad.append(what)


# ---- the units, from a folder with a space and Cyrillic in its name
R = T / "Мои песни" / "Ruach Studio"
for p in (".venv/bin/python", "start.sh", "systemd/reload-when-idle.sh"):
    (R / p).parent.mkdir(parents=True, exist_ok=True)
    (R / p).write_text("#!/bin/bash\n")
    (R / p).chmod(0o755)
(R / "lab").mkdir()
units = sorted((AT / "systemd").glob("*.service"))
if shutil.which("systemd-analyze"):
    for u in units:                                       # all four written first: one names another
        (T / u.name).write_text(u.read_text(encoding="utf-8").replace("@ROOT@", str(R)), encoding="utf-8")
    for u in units:
        r = subprocess.run(["systemd-analyze", "--user", "verify", "--recursive-errors=no", str(T / u.name)], capture_output=True, text=True, env=dict(os.environ, SYSTEMD_UNIT_PATH=f"{T}:"))
        said = [x for x in r.stderr.splitlines() if str(T) in x or u.name in x]
        check(r.returncode == 0 and not said, f"{u.name} is sound from a folder with a space in its name", said or r.stderr)
for u in units:
    lines = [x for x in u.read_text(encoding="utf-8").splitlines() if x.startswith("Exec")]
    check(lines and all(not re.search(r'(?<!")@ROOT@', x) for x in lines), f"{u.name}: every path of its commands in quotes", lines)

# ---- after a reboot, no service installed
USER = T / "user"
radio.setup(T, T / "outputs", lambda: USER)
S = radio.at("")
S.start_threads = lambda: None
rk.put(S.root / "channels" / "a" / "channel.json", {"id": "a", "name": "A"})
began = []
S.ensure_keeper = lambda: began.append(1) or "started"


def start(boot, **station):
    began.clear()
    rk.put(S.root / "station.json", {"name": "K", **station})
    rk.put(S.root / "run" / "orders.json", {"on": {"a": True}, "boot": boot})
    with mock.patch.object(radio.tw, "log_line", lambda x: None):
        radio.start()
    return len(began)


check(start(rk.boot_id()) == 1, "the lab restarted: the keeper of a station on the air is looked after, as before")
check(start("another-boot", autostart=True) == 1, "the machine started anew, «Start with the Studio» on: the lab starts the keeper")
check(start("another-boot") == 0, "  off: nothing is started")

# ---- launcher/env.sh on Linux with an AMD card
if sys.platform.startswith("linux"):
    kit, sys_ = T / "kit", T / "sys"
    (kit / "launcher").mkdir(parents=True)
    shutil.copy(AT / "launcher" / "env.sh", kit / "launcher")
    no_smi = T / "bin"
    no_smi.mkdir()
    (no_smi / "nvidia-smi").write_text("#!/bin/bash\n[ -n \"$SMI\" ] && echo \"$SMI\"\n")
    (no_smi / "nvidia-smi").chmod(0o755)

    def quant(*mib, smi="", built=None):
        shutil.rmtree(sys_, ignore_errors=True)
        shutil.rmtree(kit / "build", ignore_errors=True)
        for i, m in enumerate(mib):
            d = sys_ / "class" / "drm" / f"card{i}" / "device"
            d.mkdir(parents=True)
            if m is not None:
                (d / "mem_info_vram_total").write_text(f"{m * 2 ** 20}\n")
        if built:
            b = kit / "build" / built / "yue-server"
            b.parent.mkdir(parents=True)
            b.write_text("")
            b.chmod(0o755)
        return subprocess.run(["bash", "-c", '. "$1/launcher/env.sh"; ruach_quant', "_", str(kit)], capture_output=True, text=True,
                              env=dict(os.environ, RUACH_SYSFS=str(sys_), SMI=smi, PATH=f"{no_smi}:{os.environ['PATH']}")).stdout.strip() or "BF16"
    for what, got, want in (("a Radeon of 24 GB beside the processor's own graphics", quant(512, 24576), "Q8_0"), ("of 6 GB", quant(6144), "Q6_K"), ("of 4 GB", quant(4096), "Q5_K_M"),
                            ("a card that says no memory (Intel)", quant(None), "Q5_K_M"), ("no card", quant(), "Q5_K_M"), ("the Vulkan engine built", quant(24576, built="build-vulkan"), "Q8_0"),
                            ("CUDA's engine alone (the AppImage)", quant(24576, built="build"), "Q5_K_M"), ("an NVIDIA card of 24 GB beside it", quant(512, smi="24576"), "BF16"),
                            ("an NVIDIA card of 6 GB beside a bigger Radeon", quant(24576, smi="6144"), "Q6_K")):
        check(got == want, f"{what}: {want}", got)

    # ---- the end of launcher/update.sh
    end = (AT / "launcher" / "update.sh").read_text(encoding="utf-8").split("rm -rf ${old[*]}\"\nfi\n")[1]

    def told(*have):
        h = T / "home"
        shutil.rmtree(h, ignore_errors=True)
        (h / ".config/systemd/user").mkdir(parents=True)
        for n in have:
            (h / ".config/systemd/user" / n).write_text("")
        return "install-units.sh" in subprocess.run(["bash", "-c", end], env={"HOME": str(h), "PATH": os.environ["PATH"]}, capture_output=True, text=True, cwd=T).stdout
    check(told("heresy-lab.service") and not told("heresy-lab.service", "ruach-radio.service") and not told(),
          "an update of a Studio with services says that the Radio's is new; to one that has it, or has none, nothing")

# ---- the packages, as .github/workflows/windows.yml puts them together
yml = next((p for p in (KIT / "heresy/root/github/workflows/windows.yml", KIT / ".github/workflows/windows.yml") if p.is_file()), None)
if yml:
    y = yml.read_text(encoding="utf-8")
    page = y.split("  page:\n")[1].split("  natives:\n")[0]
    room = [f for f, _ in radio_room.FILES.values() if f != "favicon.ico"]
    made, sent = page.split("uses: actions/upload-artifact")
    check(all(f in made and (f in sent or f"{Path(f).parent}/\n" in sent) for f in room), "the page job makes, tries and hands on every file of the Broadcaster's room", room)
    lines = [x for x in y.splitlines() if "git archive" in x and "build/tools/console" in x]
    check(len(lines) == 2 and all(f" build/tools/console/{f}" in x for x in lines for f in ("pwa", "radio-public", "heresy-reader-i18n.js")),
          "both packages take the listeners' page and the words the lab reads from the page's sources", lines)
    check(y.count('cp -r page/. "$S/build/tools/public/"') == 2, "both take all the page job made")
shutil.rmtree(T, ignore_errors=True)
print("update:", "FAILED" if bad else "all good")
sys.exit(1 if bad else 0)
