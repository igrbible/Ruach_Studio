"""HERESY 3591, 3592 (28.12.2026: numpy 2.6.0 came out, numba refused it, uv went back to a numba from before Python 3.12, and no new Windows install found
its packages any more, while the box spoke of a slow line; a Mac with Apple Silicon had found none since 2.0.10): the packages go in under the versions that
were tried, a set that cannot be met falls back once to the loose list, a package with no version that fits is told from a line that broke, and a Mac gets
the audio-separator that takes our PyTorch, laying its windows as the newer one does. Nothing is fetched: uv's and pip's words are theirs, kept.
    .venv/bin/python lab/test_packages_held_3592.py"""
import contextlib
import io
import os
import re
import subprocess
import sys
import tempfile
import types
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
KIT = HERE.parent
L = KIT / "launcher" if (KIT / "launcher" / "setup_win.py").is_file() else KIT / "heresy" / "root" / "launcher"
sys.path[:0] = [str(HERE), str(L)]
import setup_win as W  # noqa: E402
import venvs_win as V  # noqa: E402
import venv_check as C  # noqa: E402
import stem_engines as S  # noqa: E402

bad, good = [], []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:600] + ")"))
    (good if ok else bad).append(what)


# ---- uv 0.6.14's own words, 30.12.2026
BUILD = """  × Failed to build `llvmlite==0.36.0`
  ├─▶ The build backend returned an error
  ╰─▶ Call to `setuptools.build_meta:__legacy__.build_wheel` failed (exit status: 1)
      RuntimeError: Cannot install on Python version 3.12.12; only versions >=3.6,<3.10 are supported.
  help: `llvmlite` (v0.36.0) was included because `numba` (v0.53.1) depends on `llvmlite`"""
NONE = """  × No solution found when resolving dependencies:
  ╰─▶ Because audio-separator==0.47.0 depends on torch{sys_platform == 'darwin'}>=2.13 and you require torch==2.11.0, we can conclude that your requirements are unsatisfiable."""
LINE = """error: Failed to fetch: `https://pypi.org/simple/pretty-midi/`
  Caused by: Request failed after 3 retries
  Caused by: error sending request for url (https://pypi.org/simple/pretty-midi/)
  Caused by: operation timed out"""
BUILD_LINE = """error: Failed to resolve requirements from `build-system.requires`
  Caused by: No solution found when resolving: `setuptools>=40.8.0`
  Caused by: Failed to fetch: `https://pypi.org/simple/setuptools/`
  Caused by: operation timed out"""
GONE = "error: Failed to fetch: `https://files.pythonhosted.org/x.whl`\n  Caused by: HTTP status client error (404 Not Found) for url (https://files.pythonhosted.org/x.whl)"
check("28.12.2026's own stop, a package that does not build here: no version fits", W.nofit(BUILD))
check("  «No solution found»: too", W.nofit(NONE))
check("  a wheel taken off the server: too", W.nofit(GONE))
check("  a line that timed out is the line", not W.nofit(LINE))
check("  a build whose own tools did not come through is the line", not W.nofit(BUILD_LINE))


def install(says, held=True):
    """packages() with uv's stand-in saying SAYS, a line a run: (rc, the commands, what was printed); the first run is the console's, unheard"""
    seen = []

    def one(cmd):
        seen.append(cmd)
        said = says[min(len(seen), len(says)) - 1]
        return (0, "") if said is None else (1, said)
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        rc = W.packages(["uv", "pip", "install", "-r", "r.txt"], {}, wait=0, held=W.ROOT / "lab" / "constraints" / "windows-cpu.txt" if held else None,
                        run=lambda cmd, env=None, **k: subprocess.CompletedProcess(cmd, one(cmd)[0]), hear=lambda cmd, env: one(cmd))
    return rc, ["-c" in c for c in seen], out.getvalue()


check("it goes in under the versions tried", install([None])[:2] == (0, [True]))
rc, cs, out = install([NONE, NONE, None])
check("a set that cannot be met: once more with the loose list, said", rc == 0 and cs == [True, True, False] and W.LOOSE in out and "loose list" in out, (rc, cs, out))
rc, cs, out = install([BUILD])
check("  that has none either: exit 6, with no third try at anything", rc == W.NOFIT == 6 and cs == [True, True, False], (rc, cs))
rc, cs, out = install([LINE])
check("a line that is down: three tries at the same versions, never the loose list, uv's own exit", rc == 1 and cs == [True] * 3 and W.LOOSE not in out, (rc, cs))
rc, cs, out = install([LINE, LINE, None])
check("  back at the third: whole", rc == 0 and cs == [True] * 3, (rc, cs))
rc, cs, out = install([BUILD], held=False)
check("a folder with no set: exit 6 at the second word of it", rc == 6 and cs == [False, False], (rc, cs))
with contextlib.redirect_stdout(io.StringIO()) as o:
    rc, said = W.heard([sys.executable, "-c", "import sys; print('one'); print('två', file=sys.stderr); sys.exit(3)"], dict(os.environ, PYTHONUTF8="1"))
check("what uv says at a second try is shown and kept", rc == 3 and "one" in said and "två" in said and o.getvalue() == said, (rc, said))

# ---- a folder with spaces and Cyrillic in its name (the soak of 31.12.2026: uv parts -c, -b and --override at spaces, on the command line too): each installer,
# by a uv that parts them as the real one does, and by the real one where there is one (UV names it, else the Studio's own in tmp/uv)
FAKE_UV = """#!/usr/bin/env python3
import os, sys
a = sys.argv[1:]
with open(os.environ["SAID"], "a", encoding="utf-8") as f:
    f.write("run in " + os.getcwd() + chr(10))
if a[:1] == ["venv"]:
    d = os.path.join(a[-1], "bin"); os.makedirs(d, exist_ok=True); open(os.path.join(d, "python"), "w").write("#!/bin/sh" + chr(10)); os.chmod(os.path.join(d, "python"), 0o755); sys.exit(0)
for i, x in enumerate(a):
    if x in ("-c", "-b", "--override"):
        for p in a[i + 1].split(" "):
            if not os.path.isfile(p):
                print("error: File not found: `" + p + "`", file=sys.stderr); sys.exit(2)
            open(os.environ["SAID"], "a", encoding="utf-8").write(x + " " + p + chr(10))
"""


def spaced(uv, real=False):
    """each installer once in such a folder: [(which, went well, what was said)]"""
    out = []
    with tempfile.TemporaryDirectory() as d:
        root = Path(d) / "Ruach Studio Тест" / "Тестер Иванов" / "RuachStudio"
        for f in ("lab/constraints", "launcher", "tools", "tmp"):
            (root / f).mkdir(parents=True)
        # real: one small pure package under each set's own version, so that the true uv resolves and installs it in seconds
        for f in (HERE / "constraints").glob("*.txt"):
            (root / "lab" / "constraints" / f.name).write_text(f.read_text(encoding="utf-8"), encoding="utf-8")
        for f, t in (("lab/requirements.txt", "six\n"), ("lab/requirements-art.txt", "idna\n"), ("tools/downloader-requirements.txt", "certifi\n")):
            (root / f).write_text(t, encoding="utf-8")
        said = Path(d) / "said.txt"
        said.write_text("")
        env = dict(os.environ, SAID=str(said), UV_NO_CONFIG="1", UV_CACHE_DIR=os.environ.get("UV_CACHE_DIR", str(Path(d) / "cache")))
        py = root / ".venv" / "bin" / "python"
        if real:
            subprocess.run([uv, "venv", "-q", str(root / ".venv")], env=env, check=True, capture_output=True)
        else:
            py.parent.mkdir(parents=True)
            py.symlink_to(sys.executable)
        for mac in (False, True):
            said.write_text("")
            o = io.StringIO()
            tried_ = []
            real_run = subprocess.run
            with mock.patch.object(W, "ROOT", root), mock.patch.object(W, "MAC", mac), mock.patch.object(W, "uv", lambda: uv), mock.patch.object(W, "EXTRA", []), \
                    mock.patch.object(W, "UNIVERSR", []), mock.patch.object(W, "msvc_runtime", lambda: None), mock.patch.object(W.sys, "executable", str(py)), \
                    mock.patch.object(W, "uv_env", lambda *a, **k: env), mock.patch.object(W.time, "sleep", lambda s: None), \
                    mock.patch.object(W.subprocess, "run", lambda c, **k: tried_.append(real_run(c, **dict(k, capture_output=True, text=True))) or tried_[-1]), contextlib.redirect_stdout(o):
                rc = W.main(["--cpu", "--no-models"])
            out.append((f"setup_win, {'a Mac' if mac else 'Windows'}", rc == 0 and len(tried_) == 1 and W.LOOSE not in o.getvalue(), (rc, len(tried_), tried_[0].stderr[-300:], o.getvalue()[-200:])))
        notes = []
        with mock.patch.object(V, "env_for", lambda root: env), mock.patch.object(V, "ENVS", {"art": dict(V.ENVS["art"], check="import sys")}):
            why = V.make("art", root, "cpu", notes.append, subprocess.run, uv, nt=False)
        out.append(("venvs_win, the Artist's", why is None and not any(W.LOOSE in x for x in notes), (why, notes)))
        (root / "tmp" / "uv").mkdir()
        (root / "tmp" / "uv" / "uv").symlink_to(uv)
        for p in (root / ".venv" / "bin").glob("pip*"):
            p.unlink()
        cmd, _cons = C.missing_cmd(py, ["packaging"], [("six", "1.17.0")], {"torch": "2.11.0+cpu"}, root)
        with mock.patch.object(C, "net_env", lambda base=None: env):
            rc, err = C._run(subprocess.run, [x for x in cmd if x != "-q"], str(root))
        out.append(("venv_check's uv", cmd[0].endswith("uv") and rc == 0, (cmd, rc, err)))
        ps = subprocess.run([sys.executable, "-c", f"import sys; sys.path[:0] = [{str(HERE)!r}, {str(L)!r}]\nimport setup_win as W, fetch_heresy as H, types\nfrom pathlib import Path\n"
                             f"W.uv = lambda: {uv!r}\nW.sys = types.SimpleNamespace(executable={str(py)!r}, platform='linux')\nH.sys = W.sys\nH.py_lack = lambda l: []\n"
                             f"me = types.SimpleNamespace(root=Path({str(root)!r}), p=print, say=lambda *a: print('SAY', *a))\nH.Fetch.py_in(me, {{'what': 'x'}}, ['einops==0.8.2'], 'at')" .replace("H.Fetch", "getattr(H, [n for n, c in vars(H).items() if isinstance(c, type) and hasattr(c, 'py_in')][0])")],
                            capture_output=True, text=True, env=env)
        out.append(("fetch_heresy's uv", "SAY fetched" in ps.stdout and W.LOOSE not in ps.stdout, ps.stdout[-300:] + ps.stderr[-500:]))
    return out


with tempfile.TemporaryDirectory() as d:
    fake = Path(d) / "uv"
    fake.write_text(FAKE_UV, encoding="utf-8")
    fake.chmod(0o755)
    r = subprocess.run([str(fake), "pip", "install", "-c", "/x y/z.txt"], capture_output=True, text=True, env=dict(os.environ, SAID=os.devnull))
    check("the stand-in parts a path at its space, as uv 0.6.14 does", r.returncode == 2 and "File not found: `/x`" in r.stderr, r.stderr)
    for which, ok, got in spaced(str(fake)):
        check(f"in «Ruach Studio Тест/Тестер Иванов»: {which}", ok, got)
real = os.environ.get("UV") or next((str(p) for p in (KIT / "tmp" / "uv" / "uv",) if p.is_file()), "")
if real and os.environ.get("RUACH_TEST_ONLINE") == "1":
    for which, ok, got in spaced(real, real=True):
        check(f"  the real uv there: {which}", ok, got)
else:
    print("  skip    the real uv in that folder: UV=…/uv RUACH_TEST_ONLINE=1 asks it (the package servers too)")
check("a list that is not where it is said to be is no slow line: never tried three times", W.nofit("error: File not found: `C:\\Users\\runneradmin\\Ruach`"))

# ---- setup_win.main: the words and the exit
for mac, name in ((False, "windows-cpu"), (True, "mac")):
    got = {}
    out = io.StringIO()
    with mock.patch.object(W, "MAC", mac), mock.patch.object(W, "uv", lambda: "uv"), mock.patch.object(W, "requirements", lambda cpu: Path("r.txt")), \
            mock.patch.object(W, "packages", lambda cmd, env, held=None: got.update(cmd=cmd, held=held) or 6), contextlib.redirect_stdout(out):
        rc = W.main(["--cpu", "--no-models"])
    check(f"setup_win on {name}: exit 6, whose it is to mend, no slow line", rc == 6 and "ours to mend, not your internet line" in out.getvalue() and
          "Start Ruach Studio again" not in out.getvalue() and got["held"].name == f"{name}.txt" and "-b" in got["cmd"], (rc, got, out.getvalue()[-400:]))
    check("  " + ("a Mac goes without diffq, by uv's override" if mac else "no override on Windows"), ("--override" in got["cmd"]) == mac, got["cmd"])
with mock.patch.object(W, "MAC", False), mock.patch.object(W, "uv", lambda: "uv"), mock.patch.object(W, "requirements", lambda cpu: Path("r.txt")), \
        mock.patch.object(W, "packages", lambda cmd, env, held=None: got.update(held=held) or 6), contextlib.redirect_stdout(io.StringIO()):
    W.main(["--no-models"])
check("  a card's own set where the card's PyTorch goes in", got["held"].name == "windows-cuda.txt", got["held"])

# ---- the sets: each pin of a list is in its set, as that system asks for it
D = HERE / "constraints"
pins = lambda lines: {re.sub(r"[-_.]+", "-", m.group(1)).lower(): m.group(2) for m in (re.match(r"^([A-Za-z0-9][\w.\-]*)(?:\[[^\]]*\])?==([^\s;#]+)", x) for x in lines) if m}
read = lambda n: (D / f"{n}.txt").read_text(encoding="utf-8").splitlines()
more = (KIT / "tools" / "downloader-requirements.txt").read_text(encoding="utf-8").splitlines()
with tempfile.TemporaryDirectory() as d:
    lists = {}
    root = Path(d)
    (root / "lab").mkdir()
    for f in ("requirements.txt", "requirements-art.txt"):
        (root / "lab" / f).write_text((HERE / f).read_text(encoding="utf-8"), encoding="utf-8")
    for n, mac, cpu in (("windows-cpu", False, True), ("windows-cuda", False, False), ("mac", True, True)):
        with mock.patch.object(W, "MAC", mac), mock.patch.object(W, "ROOT", root):
            lists[n] = W.requirements(cpu).read_text(encoding="utf-8").splitlines() + more
    lists["linux"] = (HERE / "requirements.txt").read_text(encoding="utf-8").splitlines() + more
    lists["art-windows-cpu"], lists["art-windows-cuda"] = V.art_requirements(root, "cpu"), V.art_requirements(root, "cuda")
    lists["art-linux"] = lists["art-windows-cuda"]
for n, lines in lists.items():
    have, want = pins(read(n)), pins(lines)
    off = {k: (v, have.get(k)) for k, v in want.items() if have.get(k, "").split("+")[0] != v.split("+")[0] or ("+" in v and have.get(k) != v)}
    check(f"{n}: its {len(want)} pins as the list has them, {len(have)} versions held, numpy {have.get('numpy')}", want and not off and have["numpy"].startswith("2.5."), off)
    check("  no home, no address and nothing but names and versions in it", all(x.startswith("#") or re.match(r"^[a-z0-9\-]+(==|<=|>=)[\w.+,<>=]+$", x) for x in read(n)), n)
check("a Mac: the audio-separator whose PyTorch is ours", "audio-separator[cpu]==0.45.0" in lists["mac"] and pins(read("mac"))["torch"] == "2.11.0" and "diffq" not in pins(read("mac")))
check("the loose list keeps numpy below 2.6 (3591)", any(x.startswith("numpy<2.6") for x in lists["windows-cpu"]))
check("YouTube's reader is held nowhere: an old one is shut out", not any(x.startswith("yt-dlp") for n in lists for x in read(n)))

# ---- the Artist's Python, and Linux's pip
with tempfile.TemporaryDirectory() as d:
    root = Path(d)
    (root / "lab" / "constraints").mkdir(parents=True)
    (root / "launcher").mkdir()
    for f in ("requirements-art.txt", "constraints/art-windows-cpu.txt", "constraints/build.txt"):
        (root / "lab" / f).write_text((HERE / f).read_text(encoding="utf-8"), encoding="utf-8")
    seen, said = [], []

    def run(c, **k):
        seen.append(c)
        fail = c[1:2] == ["pip"] and (deny == "all" or (deny == "held" and "-c" in c))
        return subprocess.CompletedProcess(c, 1 if fail else 0, "", NONE if fail else "")
    for deny, runs, word in (("held", 4, None), ("all", 3, "ours to mend, not your internet line")):
        seen.clear(); said.clear()
        (root / ".venv-art").mkdir(exist_ok=True)
        why = V.make("art", root, "cpu", said.append, run, "uv", nt=True)
        check(f"the Artist's Python on Windows, {'the set gone' if deny == 'held' else 'and the loose list too'}: " + ("made with the loose list, said" if not word else "said as it is"),
              (why is None if word is None else word in (why or "")) and len(seen) == runs and any(W.LOOSE in x for x in said), (why, len(seen)))
        for m in (root / ".venv-art").glob("*"):
            m.unlink()

    sh = (HERE / "install-venv.sh").read_text(encoding="utf-8")
    fn = sh[sh.index("held() {"):sh.index("\nart_venv() {")]
    (root / "lab" / "constraints" / "linux.txt").write_text("six==1.17.0\n")
    pip = root / "pip"
    PIP_NONE = "ERROR: Could not find a version that satisfies the requirement six==99 (from versions: 1.16.0, 1.17.0)\nERROR: No matching distribution found for six==99"
    PIP_LINE = "WARNING: Retrying (Retry(total=4)) after connection broken by 'ReadTimeoutError(\"Read timed out. (read timeout=300)\")'\nERROR: No matching distribution found for six"
    for deny, words, runs, rc_want in (("-c", PIP_NONE, 2, 0), ("install", PIP_NONE, 2, 1), ("install", PIP_LINE, 1, 1), ("never", "", 1, 0)):
        log = root / "pip.log"
        log.unlink(missing_ok=True)
        (root / "words").write_text(words + "\n")
        pip.write_text(f'#!/bin/bash\necho "$*" >> "{log}"\ncase " $* " in *" {deny} "*) cat "{root}/words" >&2; exit 1 ;; esac\n')
        pip.chmod(0o755)
        r = subprocess.run(["bash", "-c", f'set -euo pipefail\nROOT="{root}"\n{fn}\nheld "{pip}" linux -r list.txt'], capture_output=True, text=True)
        n = len(log.read_text().splitlines())
        check(f"Linux's pip, {'the set gone' if deny == '-c' else 'no version at all' if words == PIP_NONE else 'the line down' if words else 'all well'}: {n} run(s), exit {r.returncode}",
              n == runs and r.returncode == rc_want and ("loose list" in r.stdout) == (runs == 2) and ("ours to mend" in r.stdout) == (runs == 2 and rc_want == 1), (r.stdout, r.stderr))

    # ---- venv_check: a missing package comes at the version tried, not at the newest of that day
    env = root / ".venv" / "bin"
    env.mkdir(parents=True)
    (env / "pip").write_text("")
    (root / "lab" / "constraints" / "linux.txt").write_text("# x\nmatplotlib==3.11.2\nnumpy==2.5.3\n")
    with mock.patch.object(C, "NT", False), mock.patch.object(C, "MAC", False):
        cmd, cons = C.missing_cmd(env / "python", ["matplotlib"], [("numpy", "2.5.9")], {"torch": "2.11.0+cu128"}, root)
        check("venv_check holds a missing package to the version tried, its own pins first", cons.read_text().split() == ["numpy==2.5.9", "matplotlib==3.11.2"], cons.read_text())
        C.missing_cmd(env / "python", ["matplotlib"], [("numpy", "2.5.9")], {"torch": "2.11.0+cu128"}, root, held=False)
        check("  and without them when they cannot be had", cons.read_text().split() == ["numpy==2.5.9"], cons.read_text())
check("venv_check: a build of the day at another day's is in place, a missing one is not", C.wrong([("onnx-weekly", "1.24.0.dev20260928")], {"onnx-weekly": "1.25.0.dev20261228"}) == []
      and C.wrong([("onnx-weekly", "1.24.0.dev20260928")], {}) == [("onnx-weekly", "1.24.0.dev20260928", None)])
mac = dict(C.locks(KIT, nt=False, mac=True)[".venv"])
check("venv_check on a Mac looks for the Mac's audio-separator, with its processor's extra", mac["audio-separator"] == "0.45.0" and
      [(e, s) for n, e, s in C.roots_of(KIT, nt=False, mac=True)[".venv"] if n == "audio-separator"] == [(["cpu"], "audio-separator[cpu]==0.45.0")], mac["audio-separator"])

# ---- the windows of a Mac's audio-separator (0.45: seconds between them, and no look at the config)
NS = types.SimpleNamespace


def sep(new=False, roformer=True, windows=4, hop=441, dim=801):
    m = NS(is_roformer=roformer, segment_size=256, override_model_segment_size=False, overlap=8, batch_size=1,
           model_data_cfgdict=NS(inference=NS(num_overlap=windows, batch_size=2, dim_t=dim), model=NS(stft_hop_length=hop), audio=NS(sample_rate=44100, hop_length=512)))
    if new:
        m._roformer_chunk_starts = lambda *a: []
    return NS(model_instance=m)


step = lambda s: min(int(s.model_instance.overlap * 44100), 352800)
check("0.45 as it comes: its 8 are seconds, longer than ep317's window: no overlap at all", step(sep()) == 352800)
for n, w in ((4, 0), (2, 0), (8, 0), (4, 2)):
    want = 352800 // (w or n)
    check(f"  own_windows: {w or n} windows over each other" + (" (asked for)" if w else ""), step(S.own_windows(sep(windows=n), w)) == want)
s = S.own_windows(sep(roformer=False))
check("  MDX23C (the drum kit): the config's 4 windows, its batch", s.model_instance.overlap == 4 and s.model_instance.batch_size == 2)
s = S.own_windows(sep(new=True))
check("  0.47 is left as it is", s.model_instance.overlap == 8 and s.model_instance.batch_size == 1)
check("  Demucs and VR too", S.own_windows(NS(model_instance=NS())) and S.own_windows(NS()))
r = subprocess.run([sys.executable, "-c", f"import sys; sys.path.insert(0, {str(HERE)!r})\nimport importlib.util as u; f = u.find_spec\nu.find_spec = lambda n, *a: None if n == 'diffq' else f(n, *a)\n"
                    "import stem_engines; stem_engines.without_diffq()\nfrom diffq import DiffQuantizer, UniformQuantizer, restore_quantized_state\n"
                    "try: DiffQuantizer(None)\nexcept ModuleNotFoundError as e: print('said', 'diffq' in str(e))"], capture_output=True, text=True)
check("a Mac without diffq: its three names there, and one that is used says so", r.stdout.strip() == "said True", r.stdout + r.stderr)

print(f"\n{len(good)} passed, {len(bad)} failed")
sys.exit(1 if bad else 0)
