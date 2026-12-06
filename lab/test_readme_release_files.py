"""HERESY 3237 (G11-3, after the 2.1.0 release of 03.12.2026: the README still told a new user to download RuachStudio-2.0.10-core-x86_64.AppImage «from the
v2.0.10 release»): with VERSION a final (X.Y.Z), every file of a release the README tells you to download or run, and every link to a release tag in its
install part, is that VERSION's; an rc or a dev VERSION is said and not held (the README points at the last final then). History («Since 2.0.9…», «Done ›»)
is not looked at. Text only. python3 lab/test_readme_release_files.py [ROOT_WITH_README_AND_VERSION]"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent

bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:300] + ")"))
    if not ok:
        bad.append(what)


version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
readme = (ROOT / "README.md").read_text(encoding="utf-8")
install = readme.split("\n## Dependencies", 1)[0]          # the install part ends where the dependencies begin
files = re.findall(r"RuachStudio-(\d+\.\d+\.\d+(?:-rc\d+)?)-(?:core-x86_64\.AppImage|windows-x64-beta\.zip|macos-arm64-beta\.zip)", install)
tags = re.findall(r"releases/tag/v(\d+\.\d+\.\d+(?:-rc\d+)?)\)", install)
check("the README's install part names the AppImage and links a release", len(files) >= 4 and len(tags) >= 2, (files, tags))
if not re.fullmatch(r"\d+\.\d+\.\d+", version):
    print(f"  --    VERSION {version} is not a final: the README points at the last final, not held here")
else:
    check(f"every release file named is {version}'s", files and all(v == version for v in files), sorted(set(files)))
    check(f"every release linked is v{version}", tags and all(v == version for v in tags), sorted(set(tags)))
print("all good" if not bad else f"{len(bad)} failed")
sys.exit(1 if bad else 0)
