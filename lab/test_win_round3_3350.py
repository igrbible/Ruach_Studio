"""HERESY 3350, 3351, 3352: what the 2.1.2 Windows VM round 3 (07.12.2026) and GitHub issue #31 (09.12.2026: a user near Moscow on a 5 Mb/s line,
uv 0.6.14 «Failed to fetch https://pypi.org/simple/pretty-midi/ … Request failed after 3 retries … operation timed out», then the same on
torchvision; through with UV_HTTP_TIMEOUT=300 and UV_CONCURRENT_DOWNLOADS=4 set by hand) left after HERESY 3300-3306:
  3350  uv takes four downloads at a time (its own 50), as the 300 s for a read, in every installer, what the user set kept; the packages' step says
        in the console what uv waits for, from where, how long and how many at once, before uv's own «Resolving dependencies»
  3351  PyTorch's CUDA wheels only where nvidia-smi names an NVIDIA card of compute 7.5 or newer: install.ps1 takes the processor's packages where
        nvidia-smi is here but names no card (a driver left after the card went, a card switched off, a driver too old to say a compute capability),
        and the venv check's guess with no record of the install follows the same rule
  3352  an install cut before its tools stood whole goes on at the next start: a uv in tmp\\uv that does not run is fetched again, a .venv without
        its pyvenv.cfg is made again
    python3 lab/test_win_round3_3350.py"""
import importlib.util
import io
import os
import re
import stat
import subprocess
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
KIT = HERE.parent
L = KIT / "launcher" if (KIT / "launcher" / "setup_win.py").is_file() else KIT / "heresy" / "root" / "launcher"
ROOTF = L.resolve().parent                            # the dev tree's launcher is a link into heresy/root
sys.path.insert(0, str(HERE))
sys.path.insert(1, str(L))
import venv_check  # noqa: E402

bad, good = [], []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:500] + ")"))
    (good if ok else bad).append(what)


def load(name):
    spec = importlib.util.spec_from_file_location(name + "_under_test", L / f"{name}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


sw, vw = load("setup_win"), load("venvs_win")
clean = {k: v for k, v in os.environ.items() if not k.startswith(("UV_", "PIP_DEFAULT_TIMEOUT", "PIP_RETRIES"))}
raw = (L / "install.ps1").read_bytes()
ps = raw.decode("utf-8-sig")

print("── 3350: four downloads at a time, and the console says what uv waits for")
check("setup_win.NET: four downloads at a time beside the 300 s and five retries",
      getattr(sw, "NET", {}).get("UV_CONCURRENT_DOWNLOADS") == "4" and sw.NET.get("UV_HTTP_TIMEOUT") == "300", getattr(sw, "NET", None))
check("venvs_win.NET and venv_check.NET's uv part are setup_win's", vw.NET == sw.NET and
      {k: v for k, v in venv_check.NET.items() if k.startswith("UV_")} == sw.NET, (vw.NET, venv_check.NET))
with mock.patch.dict(os.environ, clean, clear=True):
    e1, e2, e3 = sw.uv_env(Path("/S")), vw.env_for(Path("/S")), venv_check.net_env()
check("uv_env, env_for and the venv check's environment: UV_CONCURRENT_DOWNLOADS=4 where nothing was set",
      e1.get("UV_CONCURRENT_DOWNLOADS") == e2.get("UV_CONCURRENT_DOWNLOADS") == e3.get("UV_CONCURRENT_DOWNLOADS") == "4",
      (e1.get("UV_CONCURRENT_DOWNLOADS"), e2.get("UV_CONCURRENT_DOWNLOADS"), e3.get("UV_CONCURRENT_DOWNLOADS")))
with mock.patch.dict(os.environ, dict(clean, UV_CONCURRENT_DOWNLOADS="1"), clear=True):
    e1, e2, e3 = sw.uv_env(), vw.env_for(), venv_check.net_env()
check("  the user's own UV_CONCURRENT_DOWNLOADS stays (#31's 4, or 1)",
      e1["UV_CONCURRENT_DOWNLOADS"] == e2["UV_CONCURRENT_DOWNLOADS"] == e3["UV_CONCURRENT_DOWNLOADS"] == "1")


def main_said(env_over, argv):
    runs, out = [], io.StringIO()

    def run(cmd, env=None, **kw):
        runs.append((cmd, dict(env or {}), out.getvalue()))
        return subprocess.CompletedProcess(cmd, 1)
    with mock.patch.dict(os.environ, dict(clean, **env_over), clear=True), mock.patch.object(sw, "uv", lambda: "uv"), \
            mock.patch.object(sw, "requirements", lambda cpu: Path("r.txt")), mock.patch.object(sw.subprocess, "run", run), \
            mock.patch.object(sw, "heard", lambda cmd, env: (run(cmd, env).returncode, "error: operation timed out")), \
            mock.patch.object(sw.time, "sleep", lambda s: None), mock.patch.object(sw, "utf8_out", lambda: None), redirect_stdout(out):
        rc = sw.main(argv)
    return rc, runs, out.getvalue()


rc, runs, said = main_said({}, [])
before = runs[0][2] if runs else ""
check("setup_win (CUDA): before uv runs, the console says it asks pypi.org and download.pytorch.org, waits up to 300 s, 4 at a time",
      "pypi.org" in before and "download.pytorch.org" in before and "300 s" in before and re.search(r"\b4 at a time", before)
      and "Resolving dependencies" in before, before[-600:])
check("  uv itself was given UV_CONCURRENT_DOWNLOADS=4 and UV_HTTP_TIMEOUT=300 on every try",
      runs and all(r[1].get("UV_CONCURRENT_DOWNLOADS") == "4" and r[1].get("UV_HTTP_TIMEOUT") == "300" for r in runs) and rc == 3,
      [(r[1].get("UV_CONCURRENT_DOWNLOADS"), r[1].get("UV_HTTP_TIMEOUT")) for r in runs])
rc, runs, said = main_said({"UV_HTTP_TIMEOUT": "900", "UV_CONCURRENT_DOWNLOADS": "2"}, ["--cpu"])
before = runs[0][2] if runs else ""
check("  the user's own numbers are the ones said (900 s, 2 at a time)", "900 s" in before and re.search(r"\b2 at a time", before)
      and "300 s" not in before, before[-600:])
check("install.ps1 stays ASCII after its BOM (2998)", raw.startswith(b"\xef\xbb\xbf") and all(ord(c) < 128 for c in ps))
i_c, i_venv, i_setup = ps.find('$env:UV_CONCURRENT_DOWNLOADS = "4"'), ps.find("& $Uv venv"), ps.find('launcher\\setup_win.py")')
check("install.ps1: four at a time set (when the user set none) before its uv venv and setup_win.py",
      0 < i_c < i_venv < i_setup and "if (-not $env:UV_CONCURRENT_DOWNLOADS)" in ps, (i_c, i_venv, i_setup))
for name, path, uvcall in (("RuachStudio.command", ROOTF / "RuachStudio.command", '"$UV" venv'), ("install.sh", L / "install.sh", "uv venv --seed")):
    src = path.read_text(encoding="utf-8")
    m = re.search(r'^\s*export [^\n]*(?:\\\n[^\n]*)*UV_CONCURRENT_DOWNLOADS="\$\{UV_CONCURRENT_DOWNLOADS:-4\}"', src, re.M)
    check(f"{name}: exports UV_CONCURRENT_DOWNLOADS (4 unless set) before its uv", bool(m) and m.start() < src.find(uvcall), src.find(uvcall))
    if m:
        line = m.group(0).strip().replace("\\\n", " ")
        line = re.sub(r'\$ROOT', "/R", line)
        got = [subprocess.run(["bash", "-c", line + '; printf %s "$UV_CONCURRENT_DOWNLOADS"'], capture_output=True, text=True,
                              env=dict(clean, **over)).stdout for over in ({}, {"UV_CONCURRENT_DOWNLOADS": "1"})]
        check(f"  {name}'s export run by bash: 4 when unset, the user's 1 kept", got == ["4", "1"], got)

print("── 3351: CUDA wheels only where nvidia-smi names a card of compute 7.5 or newer")
smi_block = ps[ps.find("$TorchCpu = $false"):ps.find("$a = @()")]
check("install.ps1: only nvidia-smi's lines that are a compute capability are read (a warning or a failure line is not a card)",
      "-match '^\\d+\\.\\d+$'" in smi_block, smi_block)
i_none, i_old = smi_block.find("if (-not $caps.Count)"), smi_block.find("-not ($caps | Where-Object { $_ -ge 7.5 })")
check("install.ps1: nvidia-smi here but no card named: the processor's packages ($Cpu), said, before the older card's rule",
      0 < i_none < i_old and "$Cpu = $true" in smi_block[i_none:i_old] and "names no NVIDIA card" in smi_block[i_none:i_old], smi_block)


def fake_smi(d, text, code=0):
    p = Path(d) / "nvidia-smi"
    # bash's own read and printf only: the PATH here holds this folder alone, so the machine's real nvidia-smi is never found
    p.write_text("#!/bin/bash\nwhile IFS= read -r l; do printf '%s\\n' \"$l\"; done <<'EOF'\n" + text + "\nEOF\nexit %d\n" % code, encoding="utf-8")
    p.chmod(p.stat().st_mode | stat.S_IEXEC)


with tempfile.TemporaryDirectory() as t:
    k, b = Path(t) / "k", Path(t) / "bin"
    k.mkdir()
    b.mkdir()
    cases = [("no nvidia-smi", None, 0, "cpu"),
             ("nvidia-smi failing, no card (a driver left after the card went)",
              "NVIDIA-SMI has failed because it couldn't communicate with the NVIDIA driver. Make sure that the latest NVIDIA driver is installed and running.", 9, "cpu"),
             ("nvidia-smi whose driver cannot say a compute capability", 'Field "compute_cap" is not a valid field to query.', 2, "cpu"),
             ("a Pascal card, compute 6.1 (install.ps1's --torch-cpu)", "6.1", 0, "cpu"),
             ("an RTX 3090, compute 8.6", "8.6", 0, ""),
             ("a warning line, then a card of 12.0", "WARNING: infoROM is corrupted at gpu 0000:01:00.0\n12.0", 0, ""),
             ("two cards, 6.1 and 8.9", "6.1\n8.9", 0, "")]
    for what, text, code, want in cases:
        for f in b.iterdir():
            f.unlink()
        if text is not None:
            fake_smi(b, text, code)
        with mock.patch.dict(os.environ, {"PATH": str(b), "SystemRoot": str(Path(t) / "nowin")}):
            got = venv_check.install_label(k, nt=True)
        check(f"venv_check.install_label with no record of the install, {what}: {want or 'the lock (cu128)'}", got == want, repr(got))
    (k / "tmp").mkdir()
    (k / "tmp" / "requirements-win-cpu.txt").write_text("x\n", encoding="utf-8")
    fake_smi(b, "8.6", 0)
    with mock.patch.dict(os.environ, {"PATH": str(b), "SystemRoot": str(Path(t) / "nowin")}):
        got = venv_check.install_label(k, nt=True)
    check("venv_check.install_label: the install's own record still decides first (a CPU record beside an RTX 3090)", got == "cpu", repr(got))

print("── 3352: an install cut before its tools stood whole goes on")
uvb = ps[ps.find("$Uv = Join-Path"):ps.find("$env:UV_PYTHON_INSTALL_DIR")]
i_run, i_dl = uvb.find("& $Uv --version"), uvb.find("\n    if (-not $uvRuns) {\n")             # the download's own block
check("install.ps1: a uv in tmp\\uv is taken only when it runs (& $Uv --version in a try), else fetched again, said",
      0 < i_run < i_dl and "try {" in uvb[:i_dl] and "$uvRuns = ($LASTEXITCODE -eq 0)" in uvb[:i_dl] and "does not run" in uvb[:i_dl], uvb[-900:])
vb = ps[ps.find("$Py = Join-Path"):ps.find("$TorchCpu = $false")]
i_cfg, i_make = vb.find("pyvenv.cfg"), vb.find("if (-not (Test-Path $Py))")
check("install.ps1: a .venv whose pyvenv.cfg is missing (cut while uv made it) is put away and made again before the make",
      0 < i_cfg < i_make and "Remove-Item" in vb[i_cfg:i_make] and "-Recurse" in vb[i_cfg:i_make], vb)

print("── 3352 on a Mac: RuachStudio.command run with stand-ins (macOS's uname, sw_vers, xattr, open; curl; uv; the .venv's Python)")
import shutil  # noqa: E402
import tarfile  # noqa: E402
t = Path(tempfile.mkdtemp(prefix="cut-mac-"))
S, fake = t / "Ruach Studio" / "RuachStudio", t / "bin"
(S / "tmp" / "uv").mkdir(parents=True)
fake.mkdir()
shutil.copyfile(ROOTF / "RuachStudio.command", S / "RuachStudio.command")
(S / "VERSION").write_text("2.2.0\n", encoding="utf-8")
calls = t / "calls.txt"


def script(p, body):
    p.write_text("#!/bin/bash\n" + body + "\n", encoding="utf-8")
    p.chmod(0o755)


for n, body in (("uname", "echo arm64"), ("sw_vers", "echo 14.5"), ("xattr", "exit 0"), ("open", "exit 0")):
    script(fake / n, body)
script(fake / "fakepy", 'echo "python $*" >> "%s"; exit 0' % calls)
good_uv = t / "uv-good"
script(good_uv, '[ "$1" = --version ] && { echo "uv 0.6.14"; exit 0; }; echo "uv $*" >> "%s"; if [ "$1" = venv ]; then '
       'mkdir -p .venv/bin && cp "%s" .venv/bin/python && echo "home = /x" > .venv/pyvenv.cfg; fi; exit 0' % (calls, fake / "fakepy"))
tgz = t / "uv-aarch64-apple-darwin.tar.gz"
with tarfile.open(tgz, "w:gz") as tf:
    tf.add(good_uv, arcname="uv-aarch64-apple-darwin/uv")
# curl: GitHub's uv release is the tarball above (logged), anything else (the lab's and the engine's health) answers
script(fake / "curl", 'for a in "$@"; do case "$a" in *astral-sh/uv/releases*) echo "curl uv" >> "%s"; cat "%s"; exit 0 ;; esac; done; exit 0'
       % (calls, tgz))


def start():
    calls.write_text("", encoding="utf-8")
    r = subprocess.run(["bash", str(S / "RuachStudio.command")], cwd=S, env=dict(clean, PATH=f"{fake}:{os.environ['PATH']}"),
                       stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)
    return r, calls.read_text(encoding="utf-8").splitlines()


(S / "tmp" / "uv" / "uv").write_bytes(b"\xcf\xfa\xed\xfe cut here")        # a Mach-O's first bytes and no more: what a cut download leaves
(S / "tmp" / "uv" / "uv").chmod(0o755)
r, c = start()
check("a uv cut on its way (tmp/uv/uv there, executable, not running): said, fetched again, then .venv and the packages",
      r.returncode == 0 and "does not run" in r.stdout and c[:2] == ["curl uv", "uv venv --python 3.12 --seed .venv"]
      and any("launcher/setup_win.py" in x for x in c), (r.returncode, c, r.stdout[-400:]))
shutil.rmtree(S / ".venv", ignore_errors=True)
(S / ".venv" / "bin").mkdir(parents=True)
shutil.copyfile(fake / "fakepy", S / ".venv" / "bin" / "python")
(S / ".venv" / "bin" / "python").chmod(0o755)
r, c = start()
check("a .venv cut while uv made it (its Python, no pyvenv.cfg): said, made again, then the packages; the uv that runs not fetched again",
      r.returncode == 0 and "cut before its end" in r.stdout and c[:1] == ["uv venv --python 3.12 --seed .venv"] and "curl uv" not in c
      and (S / ".venv" / "pyvenv.cfg").is_file() and any("launcher/setup_win.py" in x for x in c), (r.returncode, c, r.stdout[-400:]))
r, c = start()
check("  and the start after an install that ended whole installs nothing", r.returncode == 0 and not any("setup_win" in x or x.startswith("uv ") for x in c), c)
shutil.rmtree(t, ignore_errors=True)

print("── the guide for Windows")
iw = (ROOTF / "INSTALL_WINDOWS.md").read_text(encoding="utf-8")
check("INSTALL_WINDOWS.md: «Failed to fetch … operation timed out» has its row: the numbers to set by hand, the firewall's uv.exe and python.exe",
      "operation timed out" in iw and "UV_HTTP_TIMEOUT" in iw and "UV_CONCURRENT_DOWNLOADS" in iw and "uv.exe" in iw and "HTTPS_PROXY" in iw)
check("INSTALL_WINDOWS.md: the CUDA packages only where nvidia-smi names a card of compute 7.5 or newer", "7.5" in iw and "nvidia-smi" in iw
      and re.search(r"names no (NVIDIA )?card", iw))
for f in (L / "install.sh", ROOTF / "RuachStudio.command"):
    r = subprocess.run(["bash", "-n", str(f)], capture_output=True, text=True)
    check(f"{f.name} parses", r.returncode == 0, r.stderr)

print(f"\n{len(good)} passed, {len(bad)} failed")
sys.exit(1 if bad else 0)
