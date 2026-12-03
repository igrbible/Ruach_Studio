"""HERESY 3203: a package whose metadata is here and whose files are not is put back. The 2.1.0 Windows soak, round 7: «pip uninstall -y onnxruntime-gpu»
took the onnxruntime/ folder that onnxruntime and onnxruntime-gpu share and left onnxruntime-1.32.0.dist-info; the check read the metadata alone, said
nothing, and «import onnxruntime» failed. A temporary venv (no network: two wheels made here that ship the same package folder, as those two do): with
both in place nothing is said or run; with one uninstalled the other's files are gone, and the check says so in one line and installs it over itself,
--force-reinstall --no-deps, pinned or not; the import works after; a look with all in place stays under a second.   python3 lab/test_venv_check_files_3203.py"""
import base64
import hashlib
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


def wheel(dist, name, ver, files):
    """a pure-Python wheel of the given files (path: body), made here"""
    stem = f"{name.replace('-', '_')}-{ver}"
    path = dist / f"{stem}-py3-none-any.whl"
    files = dict(files)
    files[f"{stem}.dist-info/METADATA"] = f"Metadata-Version: 2.1\nName: {name}\nVersion: {ver}\n"
    files[f"{stem}.dist-info/WHEEL"] = "Wheel-Version: 1.0\nGenerator: test\nRoot-Is-Purelib: true\nTag: py3-none-any\n"
    rec = []
    with zipfile.ZipFile(path, "w") as z:
        for f, body in files.items():
            z.writestr(f, body)
            h = base64.urlsafe_b64encode(hashlib.sha256(body.encode()).digest()).rstrip(b"=").decode()
            rec.append(f"{f},sha256={h},{len(body.encode())}")
        rec.append(f"{stem}.dist-info/RECORD,,")
        z.writestr(f"{stem}.dist-info/RECORD", "\n".join(rec) + "\n")
    return path


TMP = Path(tempfile.mkdtemp(prefix="venv-check-files-"))
dist = TMP / "wheels"
dist.mkdir()
shared = {"ruachfakeort/__init__.py": "WHO = 'cpu'\n", "ruachfakeort/capi.py": "X = 1\n"}
wheel(dist, "ruachfake-ort", "1.0", shared)
wheel(dist, "ruachfake-ort-gpu", "1.0", dict(shared, **{"ruachfakeort/__init__.py": "WHO = 'gpu'\n"}))
wheel(dist, "ruachfake-one", "1.0", {"ruachfakeone.py": "V = 1\n"})
root = TMP / "studio"
root.mkdir()
subprocess.run([sys.executable, "-m", "venv", str(root / ".venv")], check=True)
py = venv_check.python_of(".venv", root)
pip = [str(py), "-m", "pip", "-q", "--disable-pip-version-check"]
subprocess.run(pip + ["install", "--no-index", "--find-links", str(dist), "--no-deps", "ruachfake-ort==1.0", "ruachfake-ort-gpu==1.0", "ruachfake-one==1.0"],
               check=True)
asked = []


def offline(cmd, **kw):
    asked.append(list(cmd))
    return subprocess.run(list(cmd) + ["--no-index", "--find-links", str(dist)], **kw)


def imports(mod):
    return subprocess.run([str(py), "-I", "-c", f"import {mod}"], capture_output=True).returncode == 0


pins = [("ruachfake-ort", "1.0")]
roots = [("ruachfake-ort", [], "ruachfake-ort==1.0"), ("ruachfake-one", [], "ruachfake-one")]   # one: named with no pin

t0 = time.time()
r = venv_check.check(".venv", pins, root, run=offline, roots=roots)
took = time.time() - t0
check(f"both wheels of the shared folder in place: nothing said, nothing run ({took:.2f} s, under a second)",
      r["ok"] and not r["said"] and not asked and took < 1.0, (r, asked))

subprocess.run(pip + ["uninstall", "-y", "ruachfake-ort-gpu"], check=True)
check("the soak's case made here: the other wheel uninstalled, the shared folder gone, ruachfake-ort's metadata left",
      not any(py.parent.parent.glob("**/site-packages/ruachfakeort/__init__.py")) and not imports("ruachfakeort") and venv_check.installed(py).get("ruachfake-ort") == "1.0", venv_check.installed(py))
r = venv_check.check(".venv", pins, root, dry=True, roots=roots)
check("a dry look says its files are gone and names the reinstall over itself", not r["ok"] and
      "ruachfake-ort 1.0 (its files gone, its metadata left)" in r["said"] and "--force-reinstall" in (r.get("reinstall_command") or []) and
      "--no-deps" in r["reinstall_command"] and r["reinstall_command"][-1] == "ruachfake-ort==1.0", r)
asked.clear()
r = venv_check.check(".venv", pins, root, run=offline, roots=roots)
check("the check puts it back: said in one line, --force-reinstall --no-deps at its pin, and it imports again",
      r["ok"] and r["said"] == ".venv: put back as its lock pins: ruachfake-ort 1.0 (its files gone, its metadata left)" and len(asked) == 1 and
      "--force-reinstall" in asked[0] and "--no-deps" in asked[0] and asked[0][-1] == "ruachfake-ort==1.0" and imports("ruachfakeort"), (r, asked))
asked.clear()
r = venv_check.check(".venv", pins, root, run=offline, roots=roots)
check("  the next look finds it in place: nothing said, nothing run", r["ok"] and not r["said"] and not asked, (r, asked))

# an unpinned package named by the requirements, its one module file gone: put back at the version its metadata says
mod = next((py.parent.parent).glob("**/site-packages/ruachfakeone.py"))
mod.unlink()
asked.clear()
r = venv_check.check(".venv", pins, root, run=offline, roots=roots)
check("a package with no pin whose file is gone: put back at what its metadata says, over itself",
      r["ok"] and "ruachfake-one 1.0 (its files gone, its metadata left)" in r["said"] and len(asked) == 1 and "--force-reinstall" in asked[0] and
      asked[0][-1] == "ruachfake-one==1.0" and imports("ruachfakeone"), (r, asked))

# uv, where the environment has no pip, is asked with its own flag
cmd = venv_check.install_cmd(TMP / "nopip" / "bin" / "python", [("ruachfake-ort", "1.0", "1.0")], {}, TMP, force=True)
check("  where there is no pip, uv's own --reinstall (or no command when there is no uv either)",
      cmd is None or ("--reinstall" in cmd and "--no-deps" in cmd), cmd)

print("FAILED: " + ", ".join(bad) if bad else "all passed")
sys.exit(1 if bad else 0)
