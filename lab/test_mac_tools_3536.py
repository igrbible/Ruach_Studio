#!/usr/bin/env python3
"""HERESY 3536: the Mac package's ffmpeg (launcher/mac_tools.py) and CI's singer (tools/ci-sing.py). Nothing is downloaded, no song is sung, macOS is
faked where it is asked: the pins unpacked into runtime/ffmpeg with the licence and the source said, a build that does not come leaving nothing half
made; winx puts it first on PATH on macOS alone and its words say where ffmpeg comes from; the workflow brings it and sings on both systems; the
singer's floor passes music and refuses noise, silence, a clipped mix and a 24-bit file read as 16-bit (issue #41's own numbers).

    .venv/bin/python lab/test_mac_tools_3536.py"""
import importlib.util
import os
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import winx  # noqa: E402

BAD = 0


def check(ok, what):
    global BAD
    BAD += not ok
    print(("ok   " if ok else "FAIL ") + what)


# the public files: beside lab/ in a release, heresy/root/ in the workshop, the other worktree of a branch in work (RUACH_PUBLIC_ROOT)
ROOT = next((p for p in (Path(os.environ.get("RUACH_PUBLIC_ROOT") or "/nowhere"), HERE.parent, HERE.parent / "heresy" / "root") if (p / "launcher" / "mac_tools.py").is_file()), None)
if ROOT is None:
    print("skipped: launcher/mac_tools.py is not beside this lab")
    raise SystemExit(0)
sys.path.insert(0, str(ROOT / "launcher"))
import mac_tools  # noqa: E402

with tempfile.TemporaryDirectory() as t:
    def fake(url, dst, size, sha):
        dst.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(dst, "w") as z:
            z.writestr(url.rsplit("/", 1)[-1][:-4], b"\xcf\xfa\xed\xfe a program")
        return None
    why = mac_tools.bring(t, fake)
    d = Path(t) / "runtime" / "ffmpeg"
    check(why is None and all((d / n).is_file() and os.access(d / n, os.X_OK) for n in ("ffmpeg", "ffprobe")), "both programs in runtime/ffmpeg, executable")
    check((d / "GPL-3.0.txt").stat().st_size > 30000 and "ffmpeg-9.1.tar.xz" in (d / "SOURCE.txt").read_text(encoding="utf-8"), "the licence whole, the source said")
    check(sorted(p.name for p in Path(t).iterdir()) == ["runtime"], "nothing of the download stays in the package's folder")
    e = {"PATH": "/usr/bin"}
    check(winx.runtime_path(t, e, nt=False, mac=True) == [str(d)] and e["PATH"] == f"{d}:/usr/bin", "on macOS it stands first on PATH")
    check(winx.runtime_path(t, {"PATH": "/usr/bin"}, nt=False, mac=False) == [], "on Linux nothing changes")
    check(winx.runtime_dirs(t, nt=True, mac=False) == [], "Windows does not take a Mac's program")
    w = mac_tools.bring(Path(t) / "b", lambda *a: "the server did not give it")
    check(w and "did not give it" in w and not (Path(t) / "b" / "runtime" / "ffmpeg").exists() and not (Path(t) / "b" / "runtime" / "ffmpeg.part").exists(), "a build that does not come: said, nothing half made")
    check("brew install ffmpeg" in winx.no_program("ffprobe", nt=False, mac=True) and "apt" not in winx.no_program("ffmpeg", nt=False, mac=True), "a Mac without it is told of Homebrew, not of apt")

yml = next((p for p in (ROOT / ".github" / "workflows" / "windows.yml", ROOT / "github" / "workflows" / "windows.yml") if p.is_file()), None)
if yml:
    y = yml.read_text(encoding="utf-8")
    check('launcher/mac_tools.py --into "$S"' in y and "sing-macos:" in y and "sing-windows:" in y and "--expect MTL" in y, "the workflow brings the Mac's ffmpeg and sings on both systems")
f = ROOT / "tools" / "ci-sing.py"
spec = importlib.util.spec_from_file_location("ci_sing", f)
ci = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ci)
man = next((p for p in (HERE.parent / "heresy" / "hf-manifest.tsv", ROOT.parent / "hf-manifest.tsv", ROOT / "heresy" / "hf-manifest.tsv") if p.is_file()), None)
if man:
    rows = {tuple(l.split("\t")[:3]): l.rstrip("\n").split("\t")[3:5] for l in open(man, encoding="utf-8") if l.count("\t") >= 4}
    check(all(rows.get((ci.REPO, ci.REV, src)) == [str(size), sha] for src, _d, size, sha in ci.FILES), "the singer's pins are the manifest's")
r = subprocess.run([sys.executable, str(f), "selftest"], capture_output=True, text=True, encoding="utf-8")
check(r.returncode == 0, "the singer's floor: " + (r.stdout.strip().splitlines() or [r.stderr[-300:]])[-1][:120])
print("\n" + ("every check passed" if not BAD else f"{BAD} failed"))
sys.exit(1 if BAD else 0)
