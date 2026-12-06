"""HERESY 3257 (G11-4, the PLAN's «Переснять скрины… остальные комнаты — впереди»): the README's table of rooms shows all eight rooms (the Narrator and the
Videographer were missing), every picture it names is there as a 1920 × 1080 PNG (Viktor's screen at 100 %, never recompressed), and every room shot by night
is offered to GitHub's dark theme through <picture>, its night file there and of the same size. Text and PNG headers only. python3 lab/test_readme_room_shots.py [ROOT]"""
import re
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent
ROOMS = ["Musician", "Narrator", "Writer", "Refiner", "Artist", "Videographer", "Librarian", "LoRA Trainer"]

bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:300] + ")"))
    if not ok:
        bad.append(what)


def png_size(p):
    with open(p, "rb") as f:
        h = f.read(24)
    return struct.unpack(">II", h[16:24]) if h[:8] == b"\x89PNG\r\n\x1a\n" else None


readme = (ROOT / "README.md").read_text(encoding="utf-8")
a = readme.find('<img src="docs/guide/studio-create.png" alt="Musician">')
table = readme[readme.rfind("<table>", 0, a):readme.find("</table>", a)] if a >= 0 else ""
check("the README has its table of rooms", bool(table))
alts = re.findall(r'<img src="docs/guide/[^"]+" alt="([^"]+)">', table)
check("the table shows all eight rooms", all(r in alts for r in ROOMS), [r for r in ROOMS if r not in alts])
for src in re.findall(r'<img src="(docs/guide/[^"]+\.png)"', table):
    p = ROOT / src
    check(f"{src}: there, a PNG of 1920 × 1080", p.exists() and png_size(p) == (1920, 1080), png_size(p) if p.exists() else "missing")
nights = re.findall(r'<source media="\(prefers-color-scheme: dark\)" srcset="(docs/guide/[^"]+-night\.png)"><img src="(docs/guide/[^"]+\.png)"', table)
check("the rooms by night offered to the dark theme (at least the eight with a night shot)", len(nights) >= 8, len(nights))
# the verifier of 3257 (04.12.2026): the Trainer kept its 25.10 picture and no night while the CHANGELOG said every room was shot again; every
# room the table names is offered by night, each by its own night file
days = set(re.findall(r'<img src="(docs/guide/studio-[^"]+\.png)" alt="(?:' + "|".join(ROOMS) + ')">', table))
check("every room of the table offered by night (the Trainer too)", bool(days) and days <= {d for _, d in nights}, sorted(days - {d for _, d in nights}))
for night, day in nights:
    p = ROOT / night
    check(f"{night}: the night of {day}, there, 1920 × 1080", night == day[:-4] + "-night.png" and p.exists() and png_size(p) == (1920, 1080), png_size(p) if p.exists() else "missing")
print("all good" if not bad else f"{len(bad)} failed")
sys.exit(1 if bad else 0)
