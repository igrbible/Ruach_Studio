"""HERESY 3460 (kagefu, Discussions #42; the audit of 17.12.2026): the Models panel's fetch runs launcher/fetch_heresy.py, the twin the VM rounds
drove, wherever bash is not Linux's own: on Windows (Git Bash refused a map pattern, and its errors went into the data, so every group said
«N problem(s) in N expected file(s)») and on macOS (/bin/bash 3.2 kept quotes inside every path and has no mapfile). On Linux, bash as before.
fetch-heresy.sh keeps the map's stderr out of hf_into's data and puts the strip back without a sed program; the shell scripts parse
under bash 3.2's rules for the constructs 3460 removed."""
import os, re, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
KIT = HERE.parent
sys.path.insert(0, str(HERE))
import weights

G, R, X = ("", "", "") if os.environ.get("NO_COLOR") else ("\033[32m", "\033[31m", "\033[0m")
passed = failed = 0


def check(name, ok, detail=""):
    global passed, failed
    if ok:
        passed += 1
        print(f"  {G}PASS{X}  {name}")
    else:
        failed += 1
        print(f"  {R}FAIL{X}  {name}  {detail}")


class FakePopen:
    seen = []

    def __init__(self, cmd, **kw):
        FakePopen.seen.append(cmd)
        self.stdout = iter(())

    def wait(self):
        return 0


def run_as(osname, platform, bash="/usr/bin/bash", twin=True):
    FakePopen.seen.clear()
    kit = Path(tempfile.mkdtemp())
    (kit / "launcher").mkdir()
    if twin:
        (kit / "launcher" / "fetch_heresy.py").write_text("# the twin\n")
    saved = (os.name, sys.platform, weights._bash, subprocess.Popen, weights._base_only)
    try:
        weights.os.name = osname
        weights.sys.platform = platform
        weights._bash = lambda: bash
        weights._base_only = lambda args: False
        weights.subprocess.Popen = FakePopen
        weights._say(kit, ["--check"])
    finally:
        weights.os.name, weights.sys.platform, weights._bash, weights.subprocess.Popen, weights._base_only = saved
    return FakePopen.seen[0] if FakePopen.seen else None


cmd = run_as("nt", "win32")
check("Windows with Git Bash on the machine: the twin runs, not fetch-heresy.sh", bool(cmd) and cmd[1].endswith("fetch_heresy.py"), cmd)
cmd = run_as("posix", "darwin")
check("macOS: the twin runs, not /bin/bash 3.2", bool(cmd) and cmd[1].endswith("fetch_heresy.py"), cmd)
cmd = run_as("posix", "linux")
check("Linux: bash runs fetch-heresy.sh as before", bool(cmd) and cmd[0] == "/usr/bin/bash" and cmd[1].endswith("fetch-heresy.sh"), cmd)
cmd = run_as("nt", "win32", twin=False)
check("Windows without the twin in the install: Git Bash still runs the .sh (nothing refused that worked)", bool(cmd) and cmd[1].endswith("fetch-heresy.sh"), cmd)

sh = (KIT / "heresy" / "fetch-heresy.sh").read_text(encoding="utf-8")
check("hf_into keeps the map's stderr out of its data (no «hf_place … 2>&1» into place)", not re.search(r"place=\$\(hf_place \"\$@\" 2>&1\)", sh))
check("the strip goes back on the names as text, not as a sed program", 'sed "s|^|$strip|"' not in sh)
check("no mapfile/readarray in fetch-heresy.sh (bash 3.2 on macOS)", not re.search(r"^\s*[^#\n]*\b(mapfile|readarray)\b", sh, re.M))
check("no sha256sum in fetch-heresy.sh (absent on stock macOS)", "sha256sum" not in sh)
for f in ("heresy/root/build.sh", "build.sh"):
    p = KIT / f
    if p.is_file():
        t = p.read_text(encoding="utf-8")
        check(f"{f}: no «| grep … || true» followed by a PIPESTATUS check (true reset it: a failed build said «built»)",
              not re.search(r"\|\| true\n\s*(?:if )?\[ \"\$\{PIPESTATUS", t))
ns = (KIT / "tools" / "narrator-setup.sh").read_text(encoding="utf-8")
check("narrator-setup.sh: no case … esac inside $( ) (a syntax error to bash 3.2)", not re.search(r"\$\(case ", ns))

print(f"\ntest_fetch_twin_3460  {G if not failed else R}{passed} passed, {failed} failed{X}")
sys.exit(1 if failed else 0)
