"""HERESY 3300 (the 2.1.2 Windows VM round 3, 07.12.2026: a new user on a line of 50-80 KB/s; uv gave up on PyTorch's index after its own 30 s for a
read, «operation timed out», and the first install stopped; before it, three minutes and more of the uv download with no word): every installer of
the Studio gives uv and pip a slow line's patience, 300 s for a read and five retries, and leaves what the user set: launcher/setup_win.py
(uv_env, and its packages' step tried again whole, since the pinned uv 0.6.14 reads no UV_HTTP_RETRIES), launcher/venvs_win.py, fetch_heresy's
uv, install.ps1 (before its uv venv), RuachStudio.command, launcher/install.sh, lab/install-venv.sh (pip) and lab/venv_check.py's pip or uv. The
uv download says what it is and how big, with curl's own progress and retries (Windows' curl.exe, PowerShell's silent download where there is
none; on a Mac curl without -s).
    python3 lab/test_slow_line_3300.py"""
import importlib.util
import io
import os
import re
import subprocess
import sys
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
WANT = {"UV_HTTP_TIMEOUT": "300", "UV_HTTP_RETRIES": "5"}


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:500] + ")"))
    (good if ok else bad).append(what)


def load(name):
    spec = importlib.util.spec_from_file_location(name + "_under_test", L / f"{name}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


sw, vw = load("setup_win"), load("venvs_win")
clean = {k: v for k, v in os.environ.items() if not k.startswith(("UV_HTTP", "PIP_DEFAULT_TIMEOUT", "PIP_RETRIES"))}

# ── the same patience everywhere
check("setup_win.NET: 300 s for a read, five retries", WANT.items() <= sw.NET.items(), sw.NET)   # 3350 adds four downloads at a time
check("venvs_win.NET is setup_win's", vw.NET == sw.NET, vw.NET)
check("venv_check.NET: uv's the same, and pip's 300 s and five retries", {k: v for k, v in venv_check.NET.items() if k.startswith("UV_")} == sw.NET
      and venv_check.NET.get("PIP_DEFAULT_TIMEOUT") == "300" and venv_check.NET.get("PIP_RETRIES") == "5", venv_check.NET)
with mock.patch.dict(os.environ, clean, clear=True):
    e = sw.uv_env(Path("/S"))
    check("uv_env: the cache, copies, UTF-8 and the patience", e["UV_CACHE_DIR"] == str(Path("/S/tmp/uv-cache")) and e["UV_LINK_MODE"] == "copy"
          and e["PYTHONUTF8"] == "1" and all(e[k] == v for k, v in WANT.items()), {k: e.get(k) for k in list(WANT) + ["UV_CACHE_DIR"]})
    e = vw.env_for(Path("/S"))
    check("venvs_win.env_for: the patience beside its Python and cache", all(e[k] == v for k, v in WANT.items()) and
          e["UV_PYTHON_INSTALL_DIR"] == str(Path("/S/tmp/python")), {k: e.get(k) for k in WANT})
with mock.patch.dict(os.environ, dict(clean, UV_HTTP_TIMEOUT="900", PIP_DEFAULT_TIMEOUT="60"), clear=True):
    check("what the user set stays (uv_env, env_for, venv_check)", sw.uv_env()["UV_HTTP_TIMEOUT"] == "900" and vw.env_for()["UV_HTTP_TIMEOUT"] == "900"
          and venv_check.net_env()["PIP_DEFAULT_TIMEOUT"] == "60" and venv_check.net_env()["UV_HTTP_RETRIES"] == "5")
src = (L / "fetch_heresy.py").read_text(encoding="utf-8")
check("fetch_heresy's uv takes setup_win.uv_env (the project packages' install)", "env = setup_win.uv_env(self.root)" in src and
      'UV_LINK_MODE="copy", PYTHONUTF8="1")\n        try:\n            r = subprocess.run([u, "pip"' not in src)

# ── setup_win: the packages' step tried again whole, and then said
runs = []


def runner(codes):                                    # HERESY 3592: a try after a stop is heard: (its exit code, its words)
    def run(cmd, env=None, **kw):
        runs.append(env)
        return subprocess.CompletedProcess(cmd, codes.pop(0))
    return {"run": run, "hear": lambda cmd, env: (run(cmd, env).returncode, "error: operation timed out")}


out = io.StringIO()
with redirect_stdout(out):
    rc = sw.packages(["uv", "pip", "install"], {"X": "1"}, **runner([2, 2, 0]), wait=0)
check("uv stopped twice, then went on: three tries, exit 0, each try said", rc == 0 and len(runs) == 3 and out.getvalue().count("one more try") == 2
      and "(3 of 3" in out.getvalue() and all(r == {"X": "1"} for r in runs), (rc, len(runs), out.getvalue()))
runs.clear()
with redirect_stdout(io.StringIO()):
    rc = sw.packages(["uv"], {}, **runner([2, 2, 2]), wait=0)
check("  stopped every time: its exit code after three tries", rc == 2 and len(runs) == 3, (rc, len(runs)))
runs.clear()
with redirect_stdout(io.StringIO()):
    rc = sw.packages(["uv"], {}, **runner([0]), wait=0)
check("  went at once: one try", rc == 0 and len(runs) == 1)
out = io.StringIO()
with mock.patch.dict(os.environ, clean, clear=True), mock.patch.object(sw, "uv", lambda: "uv"), mock.patch.object(sw, "requirements", lambda cpu: Path("r.txt")), \
        mock.patch.object(sw.subprocess, "run", lambda cmd, env=None, **kw: (runs.append(env), subprocess.CompletedProcess(cmd, 1))[1]), \
        mock.patch.object(sw, "heard", lambda cmd, env: (runs.append(env), (1, "error: operation timed out"))[1]), \
        mock.patch.object(sw.time, "sleep", lambda s: None), mock.patch.object(sw, "utf8_out", lambda: None), redirect_stdout(out):
    runs.clear()
    rc = sw.main(["--cpu"])
check("setup_win.main: uv stopped on every try, the install stops with its packages' own exit 3, said as before", rc == 3 and len(runs) == sw.TRIES
      and "ruach install stopped: the Python packages did not install" in out.getvalue(), (rc, len(runs), out.getvalue()[-300:]))
check("  and uv was given the patience", all(r and r.get("UV_HTTP_TIMEOUT") == "300" and r.get("UV_HTTP_RETRIES") == "5" for r in runs))

# ── venv_check: its pip or uv with the patience
seen = []


def fake_run(cmd, **kw):
    seen.append(kw.get("env") or {})
    return subprocess.CompletedProcess(cmd, 0, "", "")


with mock.patch.dict(os.environ, clean, clear=True):
    venv_check._run(fake_run, ["pip", "install", "x"])
check("venv_check: what it puts back is fetched with the patience", seen and seen[0].get("PIP_DEFAULT_TIMEOUT") == "300" and seen[0].get("UV_HTTP_TIMEOUT") == "300"
      and seen[0].get("PATH") == clean.get("PATH"), {k: seen[0].get(k) for k in venv_check.NET} if seen else None)

# ── the scripts
raw = (L / "install.ps1").read_bytes()
ps = raw.decode("utf-8-sig")
check("install.ps1 stays ASCII after its BOM (2998)", raw.startswith(b"\xef\xbb\xbf") and all(ord(c) < 128 for c in ps))
i_t, i_r = ps.find('$env:UV_HTTP_TIMEOUT = "300"'), ps.find('$env:UV_HTTP_RETRIES = "5"')
i_venv, i_setup = ps.find("& $Uv venv"), ps.find('launcher\\setup_win.py")')
check("install.ps1: the patience set (when the user set none) before its uv venv and setup_win.py", 0 < i_t < i_venv < i_setup and 0 < i_r < i_venv
      and "if (-not $env:UV_HTTP_TIMEOUT)" in ps and "if (-not $env:UV_HTTP_RETRIES)" in ps, (i_t, i_r, i_venv, i_setup))
dl = ps[ps.find("\n    if (-not $uvRuns) {\n"):ps.find("Expand-Archive")]     # 3352: the download's block, for a uv not here or not running
check("install.ps1: the uv download says what, from where and how big, then curl.exe with its progress and retries",
      "17 MB from github.com" in dl and 'System32\\curl.exe' in dl and "--retry 5" in dl and " -s" not in dl and "-fL" in dl
      and "throw" in dl and "Invoke-WebRequest $url -OutFile $zip -UseBasicParsing" in dl, dl)
cmd = (ROOTF / "RuachStudio.command").read_text(encoding="utf-8")
i_exp, i_uvv, i_sw = cmd.find('UV_HTTP_TIMEOUT="${UV_HTTP_TIMEOUT:-300}"'), cmd.find('"$UV" venv'), cmd.find('.venv/bin/python launcher/setup_win.py "$@"')
check("RuachStudio.command: the patience exported before its uv venv and setup_win.py", 0 < i_exp < i_uvv < i_sw and 'UV_HTTP_RETRIES="${UV_HTTP_RETRIES:-5}"' in cmd,
      (i_exp, i_uvv, i_sw))
cu = cmd[cmd.find("uv-aarch64-apple-darwin.tar.gz") - 300:cmd.find("uv-aarch64-apple-darwin.tar.gz")]
check("RuachStudio.command: its uv download sized and shown (no curl -s), tried again", "15 MB from github.com" in cmd and "curl -fL --progress-bar --retry 5" in cu
      and "curl -fsSL" not in cmd, cu)
sh = (L / "install.sh").read_text(encoding="utf-8")
i_exp, i_uvv, i_iv = sh.find('export UV_HTTP_TIMEOUT="${UV_HTTP_TIMEOUT:-300}"'), sh.find("uv venv --seed"), sh.find("bash lab/install-venv.sh")
check("install.sh (Linux): uv's and pip's patience before uv's Python and install-venv.sh", 0 < i_exp < i_uvv < i_iv and 'PIP_DEFAULT_TIMEOUT="${PIP_DEFAULT_TIMEOUT:-300}"' in sh,
      (i_exp, i_uvv, i_iv))
iv = (HERE / "install-venv.sh").read_text(encoding="utf-8")
check("lab/install-venv.sh: pip's 300 s and five retries before its first pip", 0 < iv.find('export PIP_DEFAULT_TIMEOUT="${PIP_DEFAULT_TIMEOUT:-300}" PIP_RETRIES="${PIP_RETRIES:-5}"')
      < iv.find('held "'))
r = subprocess.run(["bash", "-n", str(L / "install.sh")], capture_output=True, text=True)
r2 = subprocess.run(["bash", "-n", str(ROOTF / "RuachStudio.command")], capture_output=True, text=True)
r3 = subprocess.run(["bash", "-n", str(HERE / "install-venv.sh")], capture_output=True, text=True)
check("the three shell scripts parse", r.returncode == r2.returncode == r3.returncode == 0, (r.stderr, r2.stderr, r3.stderr))

print(f"\n{len(good)} passed, {len(bad)} failed")
sys.exit(1 if bad else 0)
