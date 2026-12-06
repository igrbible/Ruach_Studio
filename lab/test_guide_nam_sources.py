"""HERESY 3236 (G11-2, the PLAN's «NAM рядом с Pianoteq»: «гайд со ссылками на снимки, которые нельзя везти, как у Higgs»): every guide (GUIDE.md and its
twelve translations) has «NAM Captures: Where to Get Them» between the Pianoteq section and the Artist: the ten captures the Studio carries and their README,
where the others are found (TONE3000, NAM's own site), that each keeps its maker's terms, user/nam/ as the step reads it (nam_amp.USER), its group named as the
step names it (nam_amp.YOURS), Add capture…, the Refiner's step 25 and the DAW's chain. Reads text only: no torch, no lab. python3 lab/test_guide_nam_sources.py [DOCS]"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import paths  # noqa: E402   HERESY 2330: where the weights live (plain text, no torch)
DOCS = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / "docs"
LANGS = ["en", "ru", "uk", "be", "el", "es", "it", "fr", "pt", "de", "ja", "zh", "he"]
ANCHOR = "#nam-captures-where-to-get-them"

bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:300] + ")"))
    if not ok:
        bad.append(what)


nam = (HERE / "nam_amp.py").read_text(encoding="utf-8")
user = re.search(r'^USER = "([^"]+)"', nam, re.M).group(1)
yours = re.search(r'^YOURS = \("yours", "([^"]+)"\)', nam, re.M).group(1)
check("nam_amp.py still reads user/nam/ and names its group «Yours, from user/nam/»", user == "user/nam" and yours == "Yours, from user/nam/", (user, yours))
readme = paths.at(paths.REFINER_NAM, HERE.parent) / "README.md"
if readme.exists():
    check("the README the guide names lists ten captures", len(re.findall(r"^## .+\.nam$", readme.read_text(encoding="utf-8"), re.M)) == 10)

for lang in LANGS:
    p = DOCS / ("GUIDE.md" if lang == "en" else f"GUIDE.{lang}.md")
    t = p.read_text(encoding="utf-8")
    lines = t.split("\n")
    head = [i for i, l in enumerate(lines) if l.startswith("### ") and ((lang == "en" and l == "### NAM Captures: Where to Get Them") or l.endswith("<!-- " + ANCHOR + " -->"))]
    piano = [i for i, l in enumerate(lines) if l.startswith("### Pianoteq")]
    artist = [i for i, l in enumerate(lines) if l.startswith("## ") and (l == "## Artist" or "<!-- #artist -->" in l)]
    ok = len(head) == 1 and piano and artist and piano[0] < head[0] < artist[0]
    check(f"{lang}: the section once, after Pianoteq and before the Artist", ok, (head, piano[:1], artist[:1]))
    if not ok:
        continue
    sec = "\n".join(lines[head[0]:artist[0]])
    paras = [l for l in lines[head[0] + 1:artist[0]] if l.strip()]
    check(f"{lang}: four paragraphs, each one line", len(paras) == 4, len(paras))
    need = [f"`{paths.REFINER_NAM}/README.md`", "`user/nam/`", "`.nam`", "TONE3000", "tone3000.com", "ToneHunt", "neuralampmodeler.com", "GitHub", "MIT", "DAW"]
    check(f"{lang}: names the README, user/nam/, .nam, TONE3000 (once ToneHunt), NAM's site, GitHub, MIT, the step 25 and the DAW", all(n in sec for n in need), [n for n in need if n not in sec])
    check(f"{lang}: the step Amp (NAM) in bold and its number 25", bool(re.search(r"[（(]NAM[）)]\*\*", sec)) and bool(re.search(r"\b25\b", sec)))
    check(f"{lang}: the group named as the step names it ({user}/)", (yours if lang == "en" else user + "/") in sec)
    check(f"{lang}: no digit for the ten (the translated guides keep the English numbers)", not re.search(r"\b10\b", sec))
print("all good" if not bad else f"{len(bad)} failed")
sys.exit(1 if bad else 0)
