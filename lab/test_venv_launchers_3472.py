"""HERESY 3472 (kagefu, discussion #42; the audit of 17.12.2026): a program of the Studio's Python environment is run by that environment's
Python (python -m …, or its module's entry), never by the launcher pip or uv wrote beside it: on Windows .venv\\Scripts\\NAME.exe is uv's
trampoline, which keeps the path of the python.exe it was made beside («uv trampoline failed to canonicalize script path», 3429's hf.exe), and
on Linux bin/NAME's first line names the Python of the folder it was made in.
1. The scripts and the launcher's Python run no .venv*/bin/NAME nor Scripts\\NAME.exe but python (words for a human, a check that a file is
   there, and the documented Linux hf of tools/hf_guard.py aside); fetch-heresy.sh asks venv_exe for python alone.
2. fetch-heresy.sh's audio-separator, as it runs it (SEP_PY "${SEP[@]}"), answers --help through this .venv's Python.
3. fetch-heresy.sh's clone(): a code folder the Python twin or the package brought from GitHub's archive (.ruach-commit, no .git) is here, as the
   twin says (kagefu's vendor/UniverSR stayed «missing», then «failed»: git clone into a folder that is not empty); one that is neither is said.
    .venv/bin/python lab/test_venv_launchers_3472.py"""
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
fails = []


def check(name, ok, *more):
    print(("OK   " if ok else "FAIL ") + name + ("" if ok or not more else f"  {more}"))
    if not ok:
        fails.append(name)


files = ([ROOT / "heresy" / "fetch-heresy.sh"] + sorted((ROOT / "heresy" / "root" / "launcher").glob("*.sh"))
         + sorted((ROOT / "heresy" / "root" / "launcher").glob("*.py")) + sorted((ROOT / "heresy" / "root" / "tools").glob("*.sh"))
         + sorted((ROOT / "heresy" / "root" / "tools").glob("*.py")) + sorted(HERE.glob("*.sh"))
         + [f for f in sorted(HERE.glob("*.py")) if not f.name.startswith("test_")])
LAUNCHER = re.compile(r"\.venv[\w-]*[/\\]+(?:bin|Scripts)[/\\]+(?!python)([A-Za-z][\w.-]*)")
VENV_EXE = re.compile(r"venv_exe \S+ (?!python\b)([\w-]+)")
WORDS = re.compile(r"""(print|echo|row |note |_cvet|return "|install -r|say_miss|#|\"\"\"|^\s+\S.*(?:launcher|trampoline|keep))""")
ALLOWED = {("fetch_heresy.py", "hf.exe"), ("fetch_heresy.py", "hf"),   # hf_program(): is the downloader there (it is run by tools/hf_guard.py)
           ("hf_guard.py", "hf.exe")}                                    # hf_cmd()'s docstring, which says why it is not run
bad = []
for f in files:
    for i, line in enumerate(f.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
        code = line.split("  #")[0] if f.suffix == ".py" else line
        for m in list(LAUNCHER.finditer(code)) + list(VENV_EXE.finditer(code)):
            if WORDS.search(code[:m.start()]) or (f.name, m.group(1)) in ALLOWED or '"""' in line or line.lstrip().startswith(("#", "«")):
                continue
            bad.append(f"{f.relative_to(ROOT)}:{i} {m.group(0)}")
check("no venv launcher but python run by the scripts and the launcher", not bad, bad)

sh = (ROOT / "heresy" / "fetch-heresy.sh").read_text(encoding="utf-8")
check("fetch-heresy.sh: audio-separator by SEP_PY, its launcher never asked", '"$SEP_PY" "${SEP[@]}"' in sh and "venv_exe .venv audio-separator" not in sh)
m = re.search(r"^SEP=\(-c '([^']*)'\)", sh, re.M)
check("fetch-heresy.sh: SEP is the module's entry", bool(m))
if m:
    r = subprocess.run([sys.executable, "-c", m.group(1), "--help"], capture_output=True, text=True, timeout=300,
                       env=dict(os.environ, CUDA_VISIBLE_DEVICES=""))
    check("audio-separator's entry answers through this .venv's Python", r.returncode == 0 and "usage: audio-separator" in r.stdout,
          r.returncode, (r.stderr or "")[-300:])

# 3. clone(), run as fetch-heresy.sh has it, with its words stood in for
import tempfile  # noqa: E402

body = re.search(r"^clone\(\) \{.*?^\}", sh, re.M | re.S)
check("fetch-heresy.sh: clone() found", bool(body))
if body:
    t = Path(tempfile.mkdtemp())
    (t / "arch").mkdir()
    (t / "arch" / ".ruach-commit").write_text("d8636623fe0c0704296239c1d3d3c5b911ecb2e0\n")
    (t / "other").mkdir()
    (t / "other" / "x.py").write_text("")
    stub = ('say_here() { echo "here $*"; }; say_miss() { echo "missing $*"; }; say_got() { echo "fetched $*"; }; say_fail() { echo "failed $*"; }\n'
            'git() { echo "git called" >&2; return 1; }\n' + body.group(0) + "\n")

    def run(mode, d):
        r = subprocess.run(["bash", "-c", stub + f'MODE={mode}; clone https://example.invalid/x.git "$1"', "_", str(d)], capture_output=True, text=True)
        return r.stdout.strip(), r.stderr
    out, err = run("check", t / "arch")
    check("clone(): an archive's code folder is here in a check", out.startswith("here") and "d863662" in out, out)
    out, err = run("fetch", t / "arch")
    check("clone(): and in a fetch, with no git clone tried", out.startswith("here") and "git called" not in err, out, err)
    out, err = run("fetch", t / "other")
    check("clone(): a folder that is neither: said, no git clone into it", out.startswith("failed") and "no git clone" in out and "git called" not in err, out)

print(f"\n{'FAILED ' + str(len(fails)) if fails else 'all passed'}")
sys.exit(1 if fails else 0)
