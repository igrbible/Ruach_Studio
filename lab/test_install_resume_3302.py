"""HERESY 3302 (the 2.1.2 Windows VM round 3, 07.12.2026: «Start Ruach Studio again and it goes on where it stopped» did not; the console's «or
Engine -> Models in the Studio» pointed where the user could not go): the Python halves of a stopped install going on. fetch_models.py asked by
the install (--in-install, as setup_win.py asks it) says a «no» to the models in the install's words, by hand as before; setup_win.py stops on
its packages with exit 3, the code RuachStudio.exe asks after (launcher/win: resume_3302_test.go); RuachStudio.command keeps the exe's mark
(.venv/ruach-install-done) and goes on with a stopped install at its next start, its .venv kept, a new version installed once (run here with
stand-ins for macOS's tools, uv and Python); RuachStudio-console.cmd keeps the same mark (read here, as cmd cannot run on Linux).
    python3 lab/test_install_resume_3302.py"""
import builtins
import importlib.util
import io
import os
import shutil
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
bad, good = [], []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:600] + ")"))
    (good if ok else bad).append(what)


def load(name):
    spec = importlib.util.spec_from_file_location(name + "_under_test", L / f"{name}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


# ── fetch_models.py: a «no» said in the install's words when the install asked
fm = load("fetch_models")
row = ("get", 2_600_000_000, "goldhub/YuE2-RS-FTW-4.6B", "abc", "YuE2-RS-FTW-4.6B-Q8_0.gguf", "models", "song")


def declined(*flags):
    out = io.StringIO()
    with mock.patch.object(fm, "plan", lambda entries: ([row], (row[1], 1, 10 ** 13))), mock.patch.object(builtins, "input", lambda q: "n"), \
            redirect_stdout(out):
        rc = fm.main(["--quant", "Q8_0", *flags])
    return rc, out.getvalue().strip().splitlines()[-1]


rc, said = declined("--in-install")
check("asked by the install: exit 5, and how its next start goes on, no Engine -> Models (the Studio does not start without them)",
      rc == 5 and "Start Ruach Studio again when you want them" in said and "Engine" not in said, (rc, said))
rc, said = declined()
check("run by hand: as before", rc == 5 and said == "not downloaded: run this again, or Engine -> Models in the Studio, when you want them", (rc, said))

# ── setup_win.py asks fetch_models.py as the install
sw = load("setup_win")
calls = []
with mock.patch.object(sw, "uv", lambda: "uv"), mock.patch.object(sw.subprocess, "run", lambda *a, **k: mock.Mock(returncode=0)), \
        mock.patch.object(sw, "msvc_runtime", lambda: None), mock.patch.object(sw, "utf8_out", lambda: None), \
        mock.patch.object(sw, "requirements", lambda cpu: Path("r.txt")), \
        mock.patch.object(sw.subprocess, "call", lambda cmd: calls.append(cmd) or 0), redirect_stdout(io.StringIO()):
    sw.main(["--yes"])
check("setup_win.py runs fetch_models.py with --in-install", calls and Path(calls[0][1]).name == "fetch_models.py" and "--in-install" in calls[0], calls[:1])

# ── RuachStudio.command: run with stand-ins (macOS's uname, sw_vers, xattr, open; curl; uv; the .venv's Python)
t = Path(tempfile.mkdtemp(prefix="resume-mac-"))
S, fake = t / "Ruach Studio" / "RuachStudio", t / "bin"
(S / "tmp" / "uv").mkdir(parents=True)
fake.mkdir()
shutil.copyfile(ROOTF / "RuachStudio.command", S / "RuachStudio.command")
(S / "VERSION").write_text("2.2.0\n", encoding="utf-8")
calls = t / "calls.txt"


def script(p, body):
    p.write_text("#!/bin/bash\n" + body + "\n", encoding="utf-8")
    p.chmod(0o755)


script(fake / "uname", 'echo arm64')
script(fake / "sw_vers", 'echo 14.5')
script(fake / "xattr", 'exit 0')
script(fake / "open", 'exit 0')
script(fake / "curl", 'exit 0')                                     # the lab and the engine answer: the start ends after its install
script(fake / "fakepy", 'echo "python $*" >> "%s"; exit "${FAKE_RC:-0}"' % calls)       # the .venv's Python uv makes
# uv as the real one: --version answers (HERESY 3352 asks it before taking tmp/uv/uv), venv writes its pyvenv.cfg beside the Python
script(S / "tmp" / "uv" / "uv", '[ "$1" = --version ] && { echo "uv 0.6.14"; exit 0; }; echo "uv $*" >> "%s"; if [ "$1" = venv ]; then '
       'mkdir -p .venv/bin && cp "%s" .venv/bin/python && echo "home = /x" > .venv/pyvenv.cfg; fi; exit 0' % (calls, fake / "fakepy"))


def start(rc=0):
    calls.write_text("", encoding="utf-8")
    r = subprocess.run(["bash", str(S / "RuachStudio.command")], cwd=S, env=dict(os.environ, PATH=f"{fake}:{os.environ['PATH']}", FAKE_RC=str(rc)),
                       stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)
    return r, calls.read_text(encoding="utf-8").splitlines()


r, c = start(rc=3)
mark = S / ".venv" / "ruach-install-done"
check("the first start: .venv made, setup_win.py stops (exit 3): the start stops, no mark", r.returncode == 1 and c[:1] == ["uv venv --python 3.12 --seed .venv"]
      and any("launcher/setup_win.py" in x for x in c) and not mark.exists(), (r.returncode, c, r.stdout[-300:]))
r, c = start(rc=0)
check("the next start goes on with the install (was: skipped it, its .venv being there), its .venv kept, then marked for this version",
      r.returncode == 0 and not any(x.startswith("uv venv") for x in c) and any("launcher/setup_win.py" in x for x in c)
      and mark.read_text(encoding="utf-8").splitlines()[0] == "2.2.0", (r.returncode, c, r.stdout[-300:]))
r, c = start(rc=0)
check("a start after the install ended whole: no install", r.returncode == 0 and not any("setup_win" in x for x in c), c)
(S / "VERSION").write_text("2.2.1\n", encoding="utf-8")
r, c = start(rc=0)
check("a folder that now holds a new version: its install runs once, as RuachStudio.exe does (2933)", any("setup_win" in x for x in c)
      and mark.read_text(encoding="utf-8").splitlines()[0] == "2.2.1", c)
shutil.rmtree(t, ignore_errors=True)

# ── RuachStudio-console.cmd: the same mark (cmd does not run here)
raw = (L / "RuachStudio-console.cmd").read_bytes()
cmd = raw.decode("ascii")
check("RuachStudio-console.cmd stays ASCII with CRLF lines", all(c < 128 for c in raw) and raw.count(b"\r\n") == raw.count(b"\n"))
i_py, i_cmp = cmd.find('if not exist ".venv\\Scripts\\python.exe" set "RUACH_INSTALL=1"'), cmd.find("(Get-Content .venv\\ruach-install-done -TotalCount 1")
i_if, i_inst = cmd.find('if "%RUACH_INSTALL%"=="1" ('), cmd.find('%~dp0install.ps1" %*')
i_mark, i_lab = cmd.find("Set-Content -Encoding ascii .venv\\ruach-install-done"), cmd.find("lab\\lab.py")
check("RuachStudio-console.cmd: installs when .venv has no Python or the mark is not this version's, marks it after an install that ended whole, then starts",
      0 < i_py < i_cmp < i_if < i_inst < i_mark < i_lab and "(Get-Content VERSION -TotalCount 1)" in cmd and "exit /b 1" in cmd[i_inst:i_mark],
      (i_py, i_cmp, i_if, i_inst, i_mark, i_lab))

check("  it works in the folder above its own, with that folder's Python, lab and keeper, and no path of the old place (3593)",
      'cd /d "%~dp0.."\r\nset "RUACH_HOME_DIR=%CD%"' in cmd and cmd.count("%RUACH_HOME_DIR%\\") == 7 and all(f'%~dp0{x}' not in cmd for x in (".venv", "lab", "launcher")), cmd.count("%RUACH_HOME_DIR%\\"))
check("  and there is no second RuachStudio beside the exe (3593)", not (ROOTF / "RuachStudio.cmd").exists())

print(f"\n{len(good)} passed, {len(bad)} failed")
sys.exit(1 if bad else 0)
