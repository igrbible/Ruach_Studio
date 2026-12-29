"""HERESY 3558 (issue #58): stems and the upscale on an install with no PyTorch (the AppImage) are refused at once in plain words, in all the page's
languages, and not by «No module named 'librosa'» after the turn. The lab is imported (nothing started, no card touched).
    .venv/bin/python lab/test_torch_missing_3558.py"""
import importlib.util
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
spec = importlib.util.spec_from_file_location("lab_under_test", HERE / "lab.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)
bad = []


def check(what, ok, got=""):
    print(("PASS " if ok else "FAIL ") + what + ("" if ok else "  (" + str(got)[:300] + ")"))
    if not ok:
        bad.append(what)


def refused(f):
    try:
        f()
    except Exception as e:  # noqa: BLE001
        return str(e)
    return ""


lab._TORCH_HERE.update(at=time.time(), v=False)
for mode in ("vocals", "four", "six", "eight"):
    check(f"stems, {mode}: refused in those words", refused(lambda: lab.need_stems(mode)) == lab.TORCH_MISSING)
lab.take_dir, lab.source_of = lambda n: HERE, lambda n, s="": (HERE / "lab.py", "")
n = len(lab.jobs)
check("the upscale: refused before a job is made", refused(lambda: lab.upscale_async("a-take", "normal")) == lab.TORCH_MISSING and len(lab.jobs) == n)
lab._TORCH_HERE.update(at=time.time(), v=True)
check("with PyTorch here nothing is said", refused(lab.need_torch) == "")
con = HERE.parent / "build" / "tools" / "console"
if con.is_dir():
    gone = [c for c in "ru uk be el es it fr pt de ja zh he".split() if json.dumps(lab.TORCH_MISSING) + ":" not in (con / f"heresy-i18n-{c}.js").read_text(encoding="utf-8")]
    check("the words stand in all twelve catalogs", not gone, gone)
print(f"test_torch_missing_3558  {len(bad)} failed")
sys.exit(1 if bad else 0)
