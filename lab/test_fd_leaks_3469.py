"""HERESY 3469 (the audit of 17.12.2026): every file and pipe the lab opens is closed on every path, the error paths first.
1. winx.end_proc: a program that still runs is killed, waited and its pipes closed; one that ended by itself is not killed (its status kept);
   readers=True leaves stdout and stderr to the threads that read them.
2. weights._say_py: a throw while its lines are read (a scrub that fails) no longer leaves the download running with its pipe open: the program
   is ended and the lab's file descriptors are as before.
3. reader._let_go: a worker let go is waited for and its stdin closed.
4. The pattern kept out of the lab (an AST scan of lab/*.py and its trainer/, builtin_steps/, vae256/, reader_engines/): json.load(open(…)),
   json.dump(…, open(…)), open(…).read(), for … in open(…), stdout=open(…) inline, json.load(urlopen(…)) and urlopen(…).read().
    .venv/bin/python lab/test_fd_leaks_3469.py"""
import ast
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import winx  # noqa: E402

fails = []


def check(name, ok, *more):
    print(("OK   " if ok else "FAIL ") + name + ("" if ok or not more else f" {more}"))
    if not ok:
        fails.append(name)


def fds():
    d = Path("/proc/self/fd")
    return len(list(d.iterdir())) if d.is_dir() else None


# 1. winx.end_proc
p = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
t0 = time.monotonic()
rc = winx.end_proc(p)
check("end_proc: a running program killed at once", p.returncode is not None and time.monotonic() - t0 < 10, rc)
check("end_proc: its three pipes closed", p.stdin.closed and p.stdout.closed and p.stderr.closed)
p = subprocess.Popen([sys.executable, "-c", "print('x'); raise SystemExit(3)"], stdout=subprocess.PIPE)
p.stdout.read()
p.wait()
check("end_proc: one that ended keeps its own status", winx.end_proc(p) == 3 and p.stdout.closed)
p = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
winx.end_proc(p, readers=True)
check("end_proc(readers=True): stdin closed, stdout left to its reader", p.stdin.closed and not p.stdout.closed)
p.stdout.close()
check("end_proc(None) is None", winx.end_proc(None) is None)

# 2. weights._say_py: the scrub throws on the first line
import hf_access  # noqa: E402
import weights  # noqa: E402

kit = Path(tempfile.mkdtemp())
(kit / "launcher").mkdir()
pidf = kit / "pid"
(kit / "launcher" / "fetch_models.py").write_text(
    "import os, sys, time\n"
    f"open({str(pidf)!r}, 'w').write(str(os.getpid()))\n"
    "print('fetching', flush=True)\n"
    "time.sleep(60)\n", encoding="utf-8")


def boom(line):
    raise RuntimeError("scrub failed")


before = fds()
scrub = hf_access.scrub
hf_access.scrub = boom
t0 = time.monotonic()
try:
    weights._say_py(kit, dict(os.environ))
    raised = False
except RuntimeError:
    raised = True
finally:
    hf_access.scrub = scrub
took = time.monotonic() - t0
check("_say_py: the throw comes through", raised)
check("_say_py: no wait for the download's minute", took < 20, round(took, 1))
pid = int(pidf.read_text()) if pidf.is_file() else None
check("_say_py: the download ended, not left running", pid is not None and not winx.alive(pid), pid)
if before is not None:
    check("_say_py: the lab's file descriptors as before", fds() == before, before, fds())

# 3. reader._let_go
import reader  # noqa: E402

p = subprocess.Popen([sys.executable, "-c", "import sys; sys.stdin.read()"], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
reader._let_go(p, p.stdout)
check("reader._let_go: the worker ended (its stdin closed: EOF) and waited", p.returncode == 0 and p.stdin.closed and p.stdout.closed, p.returncode)

# 4. the pattern kept out of the lab
dirs = [HERE] + [HERE / d for d in ("trainer", "vae256", "reader_engines")] + sorted((HERE / "builtin_steps").glob("*"))
found = []
for d in dirs:
    for f in sorted(d.glob("*.py")) if d.is_dir() else []:
        if f.name.startswith("test_"):
            continue
        try:
            t = ast.parse(f.read_text(encoding="utf-8"))
        except (SyntaxError, UnicodeDecodeError):
            continue
        parents = {c: n for n in ast.walk(t) for c in ast.iter_child_nodes(n)}

        def is_open(n):
            return isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "open"

        def is_urlopen(n):
            return isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "urlopen"

        for n in ast.walk(t):
            if not (is_open(n) or is_urlopen(n)):
                continue
            par = parents.get(n)
            bad = None
            if isinstance(par, ast.Call) and n in par.args:
                bad = "passed into " + ast.unparse(par.func)
            elif isinstance(par, ast.keyword):
                bad = f"inline as {par.arg}="
            elif isinstance(par, ast.Attribute) and par.attr in ("read", "readlines", "write"):
                bad = "." + par.attr + "() on it"
            elif isinstance(par, ast.For) and par.iter is n:
                bad = "a for over it"
            if bad:
                found.append(f"{f.relative_to(HERE)}:{n.lineno} {'open' if is_open(n) else 'urlopen'} {bad}")
check("no file nor answer left open to the collector in the lab", not found, found[:12], len(found))

print(f"\n{'FAILED ' + str(len(fails)) if fails else 'all passed'}")
sys.exit(1 if fails else 0)
