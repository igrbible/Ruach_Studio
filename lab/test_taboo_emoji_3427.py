"""HERESY 3427 (Viktor 12.12.2026: «Удали из эмоджи Студии, отовсюду сатанинского козла 🤘. Этот эмоджи — табу в Руах Студии»): the sign of the
horns (U+1F918, with any skin tone after it) appears nowhere the Studio is made from or shows: the page's console sources and its built page,
the lab, the root files (README, guides, the visiting card and its eleven languages). Run: python3 lab/test_taboo_emoji_3427.py"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TABOO = "\U0001F918"
WHERE = ("build/tools/console", "build/tools/public", "build/src", "lab", "heresy/root", "heresy/docs")
SKIP = {".git", "node_modules", "__pycache__", ".venv", "tmp"}


def found():
    hits = []
    for w in WHERE:
        for r, ds, fs in os.walk(os.path.join(ROOT, w)):
            ds[:] = [d for d in ds if d not in SKIP]
            for f in fs:
                p = os.path.join(r, f)
                if f == os.path.basename(__file__) or not os.path.isfile(p) or os.path.islink(p):
                    continue
                try:
                    if os.path.getsize(p) > 64 << 20:
                        continue
                    s = open(p, encoding="utf-8").read()
                except (UnicodeDecodeError, OSError):
                    continue
                if TABOO in s:
                    hits.append(f"{os.path.relpath(p, ROOT)}: {s.count(TABOO)}")
    return hits


if __name__ == "__main__":
    h = found()
    print("\n".join(h) if h else "the horns are nowhere: clean")
    sys.exit(1 if h else 0)
