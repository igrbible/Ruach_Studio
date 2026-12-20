"""HERESY 3471 (the audit of 17.12.2026): a path compared or stripped in any of its Windows spellings: the long-path prefix \\\\?\\ (and \\\\?\\UNC\\),
a drive letter in either case, Git Bash's MSYS /d/…, either slash. Run on Linux with nt=True, the Windows reading forced.
- lab/weights.py _strip takes the Studio's folder out of a downloader's line in every form (before: /d/RuachStudio/ and \\\\?\\D:\\… stayed);
- tools/hf_expect.py plain/under/repo_prefix/native_dir, and launcher/setup_win.py's twins of plain/under, agree on a matrix of spellings;
- under() never takes «out-x» for a folder inside «out» (fetch_heresy.py's zip check said so by a bare startswith);
- tools/hf_guard.py local_rel reads a --strip with backslashes or ./ as the repo's prefix;
- no path compared by a bare str(…).startswith(str(…)) left in launcher/*.py and tools/hf_*.py.
    .venv/bin/python lab/test_win_paths_3471.py"""
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for d in (HERE, ROOT / "tools", ROOT / "launcher"):
    sys.path.insert(0, str(d))
import weights  # noqa: E402
import hf_expect  # noqa: E402
import hf_guard  # noqa: E402
import setup_win  # noqa: E402

fails = []


def check(name, ok, *more):
    print(("OK   " if ok else "FAIL ") + name + ("" if ok or not more else f"  {more}"))
    if not ok:
        fails.append(name)


# 1. weights._strip, Windows' reading
kit = r"D:\RuachStudio"
lines = {r"fetched \\?\D:\RuachStudio\tmp\x.gguf": r"fetched tmp\x.gguf",
         "fetched /d/RuachStudio/tmp/x": "fetched tmp/x",
         "fetched /D/RuachStudio/tmp/x": "fetched tmp/x",
         "fetched D:/RuachStudio/tmp/x": "fetched tmp/x",
         r"fetched d:\ruachstudio\models\x": r"fetched models\x",
         r"fetched D:\RuachStudio\models\x and D:/RuachStudio/y": r"fetched models\x and y"}
for line, want in lines.items():
    got = weights._strip(kit, line, nt=True)
    check(f"_strip (Windows): {line}", got == want, got)
check("_strip: a kit given as /d/… strips D:\\ and \\\\?\\D:\\ too",
      weights._strip("/d/RuachStudio", r"x D:\RuachStudio\m \\?\D:\RuachStudio\n", nt=True) == "x m n")
check("_strip: a share", weights._strip(r"\\srv\s\R", r"x \\?\UNC\srv\s\R\m //srv/s/R/n", nt=True) == "x m n")
check("_strip (Linux): the folder, a neighbour untouched",
      weights._strip("/srv/v/R", "a /srv/v/R/tmp/x b /srv/v/Rx/y", nt=False) == "a tmp/x b /srv/v/Rx/y")

# 2. plain / under, both copies alike
spell = [r"\\?\D:\RuachStudio\models", "/d/RuachStudio/models", "d:/RuachStudio/models", r"D:\RuachStudio\models", "D:/RuachStudio/models/"]
for mod in (hf_expect, setup_win):
    n = mod.__name__
    check(f"{n}.plain: every spelling of one folder alike",
          len({mod.plain(s, True).rstrip("/") for s in spell}) == 1, {mod.plain(s, True) for s in spell})
    check(f"{n}.under: each spelling inside each other's parent",
          all(mod.under(a + r"\engines\x.gguf", b[:-len("models")] if b.endswith("models") else b.rstrip("/\\")[:-len("models")], True)
              for a in spell for b in spell))
    check(f"{n}.under: a sibling with the same start is not inside", not mod.under("/t/out-x/a", "/t/out", False)
          and not mod.under(r"C:\t\out-x\a", r"C:\t\out", True))
    check(f"{n}.under: a path climbing out is not inside", not mod.under(r"C:\t\out\..\evil", r"C:\t\out", True)
          and not mod.under("/t/out/../evil", "/t/out", False))
    check(f"{n}.under: the folder itself and a file in it", mod.under("/t/out", "/t/out/", False) and mod.under("/t/out/a", "/t/out", False))
    check(f"{n}.plain off Windows: only the prefix", mod.plain("/d/x", False) == "/d/x" and mod.plain(r"\\?\C:\x", False) == r"C:\x")
check("hf_expect.repo_prefix: backslashes and ./", hf_expect.repo_prefix(r".\checkpoints" + "\\") == "checkpoints/"
      and hf_expect.repo_prefix("checkpoints/") == "checkpoints/" and hf_expect.repo_prefix("") == "")
check("hf_expect.native_dir: Git Bash's /d/… for Windows' Python", hf_expect.native_dir("/d/no-such-RuachStudio/m", nt=True) == "D:/no-such-RuachStudio/m")
check("hf_expect.native_dir: as it is off Windows", hf_expect.native_dir("/d/x", nt=False) == "/d/x")
check("hf_guard.local_rel: a strip with backslashes", hf_guard.local_rel("sub/Qwen/x.gguf", "sub\\") == "Qwen/x.gguf")

# 3. no bare startswith between paths left
bad = []
for f in sorted((ROOT / "launcher").glob("*.py")) + sorted((ROOT / "tools").glob("hf_*.py")):
    for i, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
        if re.search(r"str\([^)]*\)(\.lower\(\))?\.startswith\(str\(", line):
            bad.append(f"{f.name}:{i}")
check("no path compared by a bare str().startswith(str())", not bad, bad)
fh = (ROOT / "launcher" / "fetch_heresy.py").read_text(encoding="utf-8")
check("fetch_heresy.py's zip check by under()", "setup_win.under(t, out.resolve())" in fh)

print(f"\n{'FAILED ' + str(len(fails)) if fails else 'all passed'}")
sys.exit(1 if fails else 0)
