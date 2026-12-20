"""HERESY 3462 (the audit of 17.12.2026): a derived folder made whole goes into its place by winx.replace_dir (the old one aside first,
deleted last, back when the new one cannot go in), never by «rmtree(dst, ignore_errors=True); tmp.rename(dst)», which on Windows left a
file held open and then failed the rename (WinError 5, 32 or 183) with the old folder half gone."""
import os, re, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import winx

passed = failed = 0


def check(name, ok, detail=""):
    global passed, failed
    passed, failed = passed + bool(ok), failed + (not ok)
    print(("  PASS  " if ok else "  FAIL  ") + name + ("" if ok else f"  {detail}"))


d = Path(tempfile.mkdtemp())
t = d / "x"
t.mkdir()
(t / "a").write_text("old")
n = d / "x.part"
n.mkdir()
(n / "a").write_text("new")
winx.replace_dir(n, t)
check("an old folder replaced whole: the new one in its place, nothing else left beside it", (t / "a").read_text() == "new" and sorted(os.listdir(d)) == ["x"],
      sorted(os.listdir(d)))
n = d / "y.part"
n.mkdir()
winx.replace_dir(n, d / "y")
check("a folder not there yet: the new one put in", (d / "y").is_dir() and not n.exists())
try:
    winx.replace_dir(d / "none", t)
    check("a new folder that is not there is refused", False)
except OSError:
    check("a new folder that cannot go in: refused, and the old one back in its place", (t / "a").read_text() == "new" and sorted(os.listdir(d)) == ["x", "y"],
          sorted(os.listdir(d)))

pair = re.compile(r"^(\s*)shutil\.rmtree\((\w+)(?:, ignore_errors=True)?\)\n\1(?:tmp\.rename\(\2\)|os\.replace\(tmp, \2\))", re.M)
left = [f"{p.name}:{s[:m.start()].count(chr(10)) + 1}" for p in sorted(HERE.glob("*.py")) if not p.name.startswith("test_")
        for s in [p.read_text(encoding="utf-8")] for m in pair.finditer(s)]
check("no «rmtree(dst) then tmp.rename(dst)» left in the lab", not left, left)

print(f"\ntest_replace_dir_3462  {passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
