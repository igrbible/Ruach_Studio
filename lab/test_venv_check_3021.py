"""HERESY 3021: the environments checked against their locks at start. A temporary venv (no network: two small packages made here as wheels) with one
pinned package missing and one at another version is put right with exactly the pins and nothing else; one with everything in place costs under a
second and changes nothing (timed); the locks' formats as they are read (a pip freeze with its editable line, a requirements file with its index,
extras and unpinned names, a shell script's TORCH and TRANSFORMERS); a local label (+cu128, +cpu) is no difference; a torch built for the
processor asks for no CUDA wheels; a failed install says how to make the environment by hand.   python3 lab/test_venv_check_3021.py"""
import base64
import hashlib
import os
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import venv_check  # noqa: E402

bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:400] + ")"))
    if not ok:
        bad.append(what)


TMP = Path(tempfile.mkdtemp(prefix="venv-check-3021-"))

# ---- the locks' formats
lock = TMP / "requirements-lock.txt"
lock.write_text("-e git+https://github.com/woongzip1/UniverSR.git@d8636623#egg=universr\nabsl-py==2.5.0\nAudio_Separator==0.47.0\n"
                "torch==2.11.0+cu128\n", encoding="utf-8")
check("a pip freeze: its pins, the editable line left out, names as pip compares them", venv_check.read_pins(lock) ==
      [("absl-py", "2.5.0"), ("audio-separator", "0.47.0"), ("torch", "2.11.0+cu128")], venv_check.read_pins(lock))
req = TMP / "requirements.txt"
req.write_text("# a comment\n--extra-index-url https://download.pytorch.org/whl/cu128\naudio-separator[gpu]==0.47.0\nsoundfile\n"
               "transformers>=4.45,<5        # a range is no pin\nh2==4.4.1                    # HTTP/2\n", encoding="utf-8")
check("a requirements file: the pins alone (extras dropped; the index, unpinned names and ranges are no pins)", venv_check.read_pins(req) ==
      [("audio-separator", "0.47.0"), ("h2", "4.4.1")], venv_check.read_pins(req))
sh = TMP / "setup.sh"
sh.write_text('#!/bin/bash\nDO=all\nTORCH=2.11.0; TRANSFORMERS=5.19.0             # what the Narrator was proven with\n', encoding="utf-8")
check("a shell script: its TORCH and TRANSFORMERS", venv_check.shell_pins(sh, ("TORCH", "TRANSFORMERS")) == {"TORCH": "2.11.0", "TRANSFORMERS": "5.19.0"})
kit = HERE.parent
L = venv_check.locks(kit, nt=False, mac=False)
both = {n for n, _v in venv_check.read_pins(kit / "lab" / "requirements.txt")} | {n for n, _v in venv_check.read_pins(kit / "lab" / "requirements-lock.txt")}
check("the Studio's own locks on Linux: .venv from requirements.txt's pins and requirements-lock.txt for the rest, .venv-art the same, no .venv-read (HERESY 3094)",
      set(L) >= {".venv", ".venv-art"} and len(L[".venv"]) == len(both) and len({n for n, _v in L[".venv"]}) == len(L[".venv"]) and
      ".venv-read" not in L, {k: len(v) for k, v in L.items()})
# HERESY 3021 (the review): the locks are older than the requirements; what the requirements name is looked at, their own pins first
check("  the requirements' own pins come first: c2pa-python 0.38.0 (not in the lock), omegaconf 2.4.0 and rotary-embedding-torch 0.9.1 for .venv-art",
      ("c2pa-python", "0.38.0") in L[".venv"] and ("omegaconf", "2.4.0") in L[".venv-art"] and ("rotary-embedding-torch", "0.9.1") in L[".venv-art"] and
      ("opencv-python-headless", "5.0.0.93") in L[".venv-art"], [x for x in L[".venv-art"] if x[0] in ("omegaconf", "rotary-embedding-torch")])
R = venv_check.roots_of(kit, nt=False, mac=False)
rn = {e: {n for n, _x, _s in v} for e, v in R.items()}
check("what each is made from, and so looked at: matplotlib, c2pa-python and cryptography in .venv (and install-venv.sh's gguf, mir_eval, pretty_midi),"
      " omegaconf, rotary-embedding-torch and opencv-python-headless in .venv-art", {"matplotlib", "c2pa-python", "cryptography", "gguf", "mir-eval",
      "pretty-midi", "huggingface-hub"} <= rn.get(".venv", set()) and {"omegaconf", "rotary-embedding-torch", "opencv-python-headless"} <= rn.get(".venv-art", set()) and
      ("audio-separator", ["gpu"], "audio-separator[gpu]==0.47.0") in R[".venv"], rn)
check("  every name the requirements give is either pinned or looked for by presence (none falls between the two)",
      all(n in {p for p, _v in L[e]} or n in rn[e] for e in (".venv", ".venv-art") for n, _x, _s in R[e]))
W = venv_check.locks(kit, nt=True, mac=False)
names = [n for n, _v in W.get(".venv", [])]
check("on Windows: the pins its installer takes (requirements.txt, setup_win's EXTRA and UNIVERSR), never Linux's freeze",
      "torch" in names and "gguf" in names and "timm" in names and "nvidia-cublas-cu12" not in names and len(names) < len(L[".venv"]), names)

# ---- the local label is no difference; a processor's torch wants no CUDA wheels; a missing torch-family pin keeps the label already there
have = {"torch": "2.11.0+cpu", "absl-py": "2.5.0"}
w = venv_check.wrong([("torch", "2.11.0+cu128"), ("nvidia-cublas-cu12", "12.8.4.1"), ("triton", "3.5.0"), ("absl-py", "2.5.0"), ("torchaudio", "2.11.0+cu128")], have)
check("torch 2.11.0+cpu is torch 2.11.0; beside it no CUDA wheels asked for; only the missing torchaudio", w == [("torchaudio", "2.11.0+cu128", None)], w)
cmd = venv_check.install_cmd(TMP / "env" / "bin" / "python", w, have, TMP)
check("  installed with the label of the torch already there (+cpu, its index), --no-deps",
      cmd is None or (cmd[-1] == "torchaudio==2.11.0+cpu" and "--no-deps" in cmd and "https://download.pytorch.org/whl/cpu" in cmd), cmd)


# ---- a real environment, put right offline
def wheel(dist, name, ver, requires=()):
    """a pure-Python wheel of one module, made here (no network); requires, its Requires-Dist lines"""
    stem = f"{name.replace('-', '_')}-{ver}"
    path = dist / f"{stem}-py3-none-any.whl"
    files = {f"{name.replace('-', '_')}.py": f"VERSION = '{ver}'\n",
             f"{stem}.dist-info/METADATA": f"Metadata-Version: 2.1\nName: {name}\nVersion: {ver}\n" + "".join(f"Requires-Dist: {r}\n" for r in requires),
             f"{stem}.dist-info/WHEEL": "Wheel-Version: 1.0\nGenerator: test\nRoot-Is-Purelib: true\nTag: py3-none-any\n"}
    rec = []
    with zipfile.ZipFile(path, "w") as z:
        for f, body in files.items():
            z.writestr(f, body)
            h = base64.urlsafe_b64encode(hashlib.sha256(body.encode()).digest()).rstrip(b"=").decode()
            rec.append(f"{f},sha256={h},{len(body.encode())}")
        rec.append(f"{stem}.dist-info/RECORD,,")
        z.writestr(f"{stem}.dist-info/RECORD", "\n".join(rec) + "\n")
    return path


dist = TMP / "wheels"
dist.mkdir()
for n, v in (("ruachfake-a", "1.0"), ("ruachfake-a", "2.0"), ("ruachfake-b", "1.0"), ("ruachfake-c", "1.0")):
    wheel(dist, n, v)
root = TMP / "studio"
root.mkdir()
env = root / ".venv"
subprocess.run([sys.executable, "-m", "venv", str(env)], check=True)
py = venv_check.python_of(".venv", root)
pip = [str(py), "-m", "pip", "install", "-q", "--no-index", "--find-links", str(dist), "--disable-pip-version-check"]
subprocess.run(pip + ["ruachfake-a==2.0", "ruachfake-c==1.0"], check=True)     # a at another version, b missing, c not in the lock
pins = [("ruachfake-a", "1.0"), ("ruachfake-b", "1.0")]
asked = []


def offline(cmd, **kw):
    """the check's own command, run for real, offline: the wheels made here in place of the index"""
    asked.append(list(cmd))
    return subprocess.run(list(cmd) + ["--no-index", "--find-links", str(dist)], **kw)


r = venv_check.check(".venv", pins, root, run=offline)
after = venv_check.installed(py)
check("a pinned package missing and one at another version: said in one line, both put right", r["ok"] and after.get("ruachfake-a") == "1.0" and
      after.get("ruachfake-b") == "1.0" and r["said"].startswith(".venv: put back as its lock pins: ruachfake-a 1.0 (was 2.0), ruachfake-b 1.0 (missing)"), (r, after))
check("  exactly those pins with --no-deps, the environment's own pip; nothing the lock does not name touched (c stays, nothing upgraded)",
      len(asked) == 1 and asked[0][:3] == [str(py), "-m", "pip"] and "--no-deps" in asked[0] and asked[0][-2:] == ["ruachfake-a==1.0", "ruachfake-b==1.0"] and
      after.get("ruachfake-c") == "1.0", (asked, after))
before = venv_check.installed(py)
asked.clear()
t0 = time.time()
r = venv_check.check(".venv", pins, root, run=offline)
took = time.time() - t0
check(f"everything in place: {took:.2f} s (under a second), nothing said, nothing run, nothing changed",
      took < 1.0 and r["ok"] and r["said"] == "" and not asked and venv_check.installed(py) == before, (took, r, asked))
check("a dry look says what is not in place and installs nothing", venv_check.check(".venv", [("ruachfake-a", "2.0")], root, dry=True)["said"].startswith(
      ".venv: not as its lock pins: ruachfake-a 2.0 (was 1.0)") and venv_check.installed(py).get("ruachfake-a") == "1.0")


def refuse(cmd, **kw):
    return subprocess.CompletedProcess(cmd, 1, "", "ERROR: No matching distribution found for ruachfake-a==3.0")


r = venv_check.check(".venv", [("ruachfake-a", "3.0")], root, run=refuse)
check("an install that fails: said, with how to make it by hand; nothing else changed", not r["ok"] and "did not install (ERROR: No matching distribution" in r["said"] and
      "lab/install-venv.sh" in r["said"] and venv_check.installed(py).get("ruachfake-a") == "1.0", r)
check("an environment that is not there is not looked at", venv_check.check(".venv-art", pins, root).get("absent") is True)
p = subprocess.run([sys.executable, str(HERE / "venv_check.py"), "--root", str(root), "--only", ".venv-art"], capture_output=True, text=True)
check("the command line: exit 0 and silent when there is nothing to say", p.returncode == 0 and p.stdout == "", (p.returncode, p.stdout, p.stderr))
# ---- HERESY 3021 (the review): what the requirements name and what that needs, nothing else; a name with no pin by presence, under the pins
for n, v, req in (("ruachfake-e", "1.0", ("ruachfake-a",)), ("ruachfake-d", "1.0", ()), ("ruachfake-f", "1.0", ("ruachfake-g", "ruachfake-h")),
                  ("ruachfake-g", "1.0", ()), ("ruachfake-h", "1.0", ()), ("ruachfake-h", "2.0", ()), ("ruachfake-x", "1.0", ('ruachfake-d; extra == "more"',))):
    wheel(dist, n, v, req)
root2 = TMP / "studio2"
root2.mkdir()
subprocess.run([sys.executable, "-m", "venv", str(root2 / ".venv")], check=True)
py2 = venv_check.python_of(".venv", root2)
subprocess.run([str(py2), "-m", "pip", "install", "-q", "--no-index", "--find-links", str(dist), "--disable-pip-version-check", "--no-deps",
                "ruachfake-e==1.0", "ruachfake-a==2.0", "ruachfake-x==1.0"], check=True)
pins2 = [("ruachfake-a", "1.0"), ("ruachfake-d", "1.0"), ("ruachfake-e", "1.0"), ("ruachfake-h", "1.0"), ("ruachfake-x", "1.0")]   # the lock, d a leftover
roots2 = [("ruachfake-e", [], "ruachfake-e==1.0"), ("ruachfake-f", [], "ruachfake-f"), ("ruachfake-x", [], "ruachfake-x")]   # f: no pin, not in the lock
asked.clear()
r = venv_check.check(".venv", pins2, root2, run=offline, roots=roots2)
after = venv_check.installed(py2)
check("a requirement's need (e needs a) is held to its pin: a put back from 2.0 to 1.0", after.get("ruachfake-a") == "1.0", (r, after))
check("  a name the requirements give with no pin and the lock lacks (f) installed as they write it, with what it needs (g), under the pins (h at 1.0, not 2.0)",
      after.get("ruachfake-f") == "1.0" and after.get("ruachfake-g") == "1.0" and after.get("ruachfake-h") == "1.0" and
      any("-c" in a and a[-1] == "ruachfake-f" for a in asked), (after, asked))
check("  a name the lock alone holds and nothing here needs (d; x asks it only under an extra no one asked) is never installed", "ruachfake-d" not in after, after)
check("  said in one line", r["ok"] and r["said"].startswith(".venv: put back as its lock pins: ruachfake-a 1.0 (was 2.0), ruachfake-f (missing)"), r)
asked.clear()
t0 = time.time()
r = venv_check.check(".venv", pins2, root2, run=offline, roots=roots2)
took = time.time() - t0
check(f"  then in place: {took:.2f} s (under a second) with what each needs read, nothing said or run", took < 1.0 and r["said"] == "" and not asked, (took, r, asked))

# ---- HERESY 3021 (the review): two checkers at once (the lab's start and start.sh's) never install into one environment together
import threading  # noqa: E402
subprocess.run([str(py2), "-m", "pip", "install", "-q", "--no-index", "--find-links", str(dist), "--disable-pip-version-check", "--no-deps", "ruachfake-a==2.0"], check=True)
asked.clear()
inside = {"now": 0, "most": 0}


def slow(cmd, **kw):
    inside["now"] += 1
    inside["most"] = max(inside["most"], inside["now"])
    time.sleep(1.0)
    try:
        return offline(cmd, **kw)
    finally:
        inside["now"] -= 1


res = []
ts = [threading.Thread(target=lambda: res.append(venv_check.check(".venv", pins2, root2, run=slow, roots=roots2))) for _ in range(2)]
for t in ts:
    t.start()
for t in ts:
    t.join(60)
check("two checks at once: one installs, the other waits and finds it in place (one install, never two side by side)",
      len(asked) == 1 and inside["most"] == 1 and sorted(bool(x["said"]) for x in res) == [False, True] and venv_check.installed(py2).get("ruachfake-a") == "1.0",
      (asked, inside, res))

# ---- HERESY 3558 (issue #58): an environment that is not ours to change is not changed, and nothing goes into the user's own ~/.local
subprocess.run([str(py2), "-m", "pip", "install", "-q", "--no-index", "--find-links", str(dist), "--disable-pip-version-check", "--no-deps", "ruachfake-a==2.0"], check=True)
asked.clear()
os.environ["RUACH_LAUNCHER"] = "appimage"
try:
    r = venv_check.check(".venv", pins2, root2, run=offline, roots=roots2)
finally:
    del os.environ["RUACH_LAUNCHER"]
check("in the AppImage the packages are what the image has: nothing run, nothing said", r["ok"] and r["said"] == "" and not asked, (r, asked))
sp = next((root2 / ".venv").glob("lib/python3*/site-packages"))
mode = sp.stat().st_mode
sp.chmod(0o555)
try:
    if not os.access(sp, os.W_OK):                      # root writes everywhere: nothing to see then
        r = venv_check.check(".venv", pins2, root2, run=offline, roots=roots2)
        check("an environment closed to writing: said, nothing installed", not r["ok"] and "takes no files" in r["said"] and not asked, (r, asked))
finally:
    sp.chmod(mode)
check("pip never looks at the user's own packages", venv_check.net_env({})["PYTHONNOUSERSITE"] == "1")
r = venv_check.check(".venv", pins2, root2, run=offline, roots=roots2)
check("open again: put right as before", r["ok"] and len(asked) == 1, (r, asked))
print("FAILED: " + ", ".join(bad) if bad else "all passed")
sys.exit(1 if bad else 0)
