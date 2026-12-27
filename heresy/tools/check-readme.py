#!/usr/bin/env python3
"""HERESY 3538: README.ru.md and README.zh.md against README.md, line by line, and the README's download buttons against the version.

The three files go in step: line N of a translation is line N of the English. On every line the same heading level, the same links (a guide that
has a copy in the language, and our own site, may point there), the same pictures, the same code, the same numbers (a decimal comma, a thousands
space and a month's name are read as each language writes them), the same table cells, bold and HTML. Every heading of a translation carries the
English anchor, `## <a id="requirements"></a>Требования`, so one link serves all three. Every file and every #anchor linked is there. The Russian
keeps out the roots «раб» and «роб», as the page's catalogs do.

    python3 heresy/tools/check-readme.py [FOLDER]     the checks; FOLDER holds the READMEs (heresy/root here, the root in a release)
    python3 heresy/tools/check-readme.py --bump       the version of the release links, in the three files, from VERSION (a release's cut)
    python3 heresy/tools/check-readme.py --online     besides: GitHub has the release and each file linked, and its size is the one said

The links name one version: the last final release's, VERSION itself unless VERSION is an RC. Exit 0 when all agree, 1 when something does not.
"""
import json
import re
import sys
import urllib.request
from collections import Counter
from html import unescape
from pathlib import Path

HERE = Path(__file__).resolve()
LANGS = {"ru": "README.ru.md", "zh": "README.zh.md"}
FINAL = re.compile(r"^\d+\.\d+\.\d+$")
VER = re.compile(r"((?:RuachStudio-|Ruach_Studio-|releases/(?:tag|download)/v|\[(?:релиза )?v)(?=\d))(\d+\.\d+\.\d+(?:-rc\d+)?)(?=[-/)\]\"' .]|$)")
ANCHOR = re.compile(r'<a id="([^"]+)"></a>')
URL = re.compile(r'\]\(([^)\s]+)(?:\s+"[^"]*")?\)|(?:href|src|srcset)="([^"]+)"')
MONTHS = {"en": "January February March April May June July August September October November December".split(),
          "ru": r"январ\w* феврал\w* март\w* апрел\w* ма(?:й|я|е|ем|йск\w*) июн\w* июл\w* август\w* сентябр\w* октябр\w* ноябр\w* декабр\w*".split(),
          "zh": "一月 二月 三月 四月 五月 六月 七月 八月 九月 十月 十一月 十二月".split()}
ROOT = re.compile(r"роб|раб", re.I)   # the letters below are not the root (heresy/tools/check-i18n.mjs, OUT)
LETTERS = re.compile(r"проб|праб|дроб|драб|траб|бараб|^араб|храб|граб|ктроб|вороб|короб|кароб|гроб|утроб|кроб|роберт|робин|скараб", re.I)


def folder():
    for d in (HERE.parent.parent / "root", HERE.parent.parent.parent):
        if (d / "README.md").is_file():
            return d
    sys.exit("no README.md beside this script: name its folder")


def urls(s):
    return [a or b for a, b in URL.findall(s)]


def home(u, lang, root):
    """a translation's link as the English has it: docs/GUIDE.ru.md is docs/GUIDE.md, ruachstudio.art/ru/ is ruachstudio.art/"""
    if u.startswith("https://ruachstudio.art"):
        return re.sub(rf"^(https://ruachstudio\.art)/{lang}/?", r"\1/", u).rstrip("/")
    m = re.match(rf"^(docs/[^#]+)\.{lang}\.md(#.*)?$", u)
    return f"{m[1]}.md{m[2] or ''}" if m and (root / f"{m[1]}.md").is_file() else u


def words(s):
    """the line's own words: the links' addresses, the code and the HTML's marks taken out, the pictures' alt texts kept"""
    s = re.sub(r"`[^`\n]*`", " ", s)
    s = re.sub(r"\]\([^)]*\)", "] ", s)
    s = re.sub(r'<[^>]*?\balt="([^"]*)"[^>]*>', r" \1 ", s)
    return unescape(re.sub(r"<[^>]+>", " ", s))


def numbers(s, lang):
    s = words(s)
    if lang == "en":
        s = re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", s)
        for i, m in enumerate(MONTHS["en"], 1):
            s = re.sub(rf"\b{m}\b", f" {i} ", s) if m != "May" else re.sub(r"\bMay(?= \d{4})", " 5 ", s)
    elif lang == "ru":
        s = re.sub(r"(?<=\d)[\u00a0\u202f](?=\d{3}(?!\d))", "", s)
        s = re.sub(r"(?<=\d),(?=\d)", ".", s)
        for i, m in enumerate(MONTHS["ru"], 1):
            s = re.sub(rf"(?<!\w){m}(?!\w)", f" {i} ", s, flags=re.I)
    else:
        s = re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", s)
        for i, m in reversed(list(enumerate(MONTHS["zh"], 1))):   # 十二月 before 二月
            s = s.replace(m, f" {i} ")
    s = re.sub(r"\b(\d\d?)\.(\d\d)\.(20\d\d)\b", r"\1 \2 \3", s)     # 26.12.2026 is 2026 年 12 月 26 日
    return Counter(re.sub(r"^0+(?=\d)", "", x) for x in re.findall(r"\d+(?:[.:]\d+)*", s))


def slug(h):
    h = re.sub(r"<[^>]+>", "", re.sub(r"[*`]", "", h)).strip().lower()
    return re.sub(r"\s", "-", re.sub(r"[^\w\s-]", "", h))


def shape(s):
    """what a line is made of: the table's bars, the bold marks, the HTML's tags without their words"""
    bare = re.sub(r"`[^`\n]*`", "", ANCHOR.sub("", s))
    return {"list or quote": re.match(r"^(\s*(?:>\s?)?(?:[-*] |\d+\. )?)", s)[1], "table cells": bare.count("|"), "bold marks": bare.count("**"),
            "HTML": re.findall(r"</?[a-z0-9]+", bare)}


def diff(a, b):
    lost, more = list((a - b).elements()), list((b - a).elements())
    return (f"missing {lost} " if lost else "") + (f"extra {more}" if more else "")


def check(root):
    bad, en = [], (root / "README.md").read_text(encoding="utf-8").split("\n")
    texts = {"en": en}
    for lang, name in LANGS.items():
        if not (root / name).is_file():
            bad.append(f"{name}: not here")
            continue
        tr = texts[lang] = (root / name).read_text(encoding="utf-8").split("\n")
        if len(tr) != len(en):
            bad.append(f"{name}: {len(tr)} lines, the English has {len(en)}: they go line by line")
        fence = False
        for n, (a, b) in enumerate(zip(en, tr), 1):
            say = lambda what: bad.append(f"{name}:{n}: {what} · {b.strip()[:70]}")
            if a.startswith("```") or fence:                      # a command is the same in every language
                fence = fence != a.startswith("```")
                if a != b:
                    say("the code differs")
                continue
            if bool(a.strip()) != bool(b.strip()):
                say("an empty line on one side only")
                continue
            ha, hb = re.match(r"^(?:> )?(#+) (.*)", a), re.match(r"^(?:> )?(#+) (.*)", b)
            if (ha and ha[1]) != (hb and hb[1]):
                say("the heading's level differs")
            elif ha and ANCHOR.findall(b) != [slug(ha[2])] and slug(ha[2]) and len(ha[1]) < 4 and n > 5:
                say(f'the heading has no <a id="{slug(ha[2])}"></a>')
            if n == 1:                                            # the languages' own line
                if {u for u in urls(b)} != {"README.md", *LANGS.values()} - {name}:
                    say("the other two languages are not linked")
                continue
            d = diff(Counter(home(u, "en", root) for u in urls(a)), Counter(home(u, lang, root) for u in urls(b)))
            if d:
                say("links: " + d)
            d = diff(Counter(re.findall(r"`[^`\n]+`", a)), Counter(re.findall(r"`[^`\n]+`", b)))
            if d:
                say("code: " + d)
            d = diff(numbers(a, "en"), numbers(b, lang))
            if d:
                say("numbers: " + d)
            sa, sb = shape(a), shape(b)
            for k in sa:
                if sa[k] != sb[k]:
                    say(f"{k}: the English {sa[k]!r}, here {sb[k]!r}")
            if lang == "ru":
                for w in re.findall(r"[^\W\d_]+", words(b)):
                    if ROOT.search(LETTERS.sub("", w)):
                        say(f"the root kept out: «{w}»")
    version = (root / "VERSION").read_text(encoding="utf-8").strip() if (root / "VERSION").is_file() else ""
    seen = Counter()
    for lang, lines in texts.items():
        name = LANGS.get(lang, "README.md")
        t = "\n".join(lines)
        ids = set(ANCHOR.findall(t)) | {slug(m) for m in re.findall(r"^(?:> )?#+ (.*)$", t, flags=re.M)}
        for u in urls(t):
            if u.startswith("#"):
                if u[1:] not in ids:
                    bad.append(f"{name}: no heading for {u}")
            elif not re.match(r"^[a-z]+:", u):
                f = u.split("#")[0]
                if f.split("/")[0] in ("build", "lab", "heresy", "tools") and not (root / f.split("/")[0]).is_dir():
                    continue                                      # another repository of the dev studio; a release holds them all
                if not (root / f).exists():
                    bad.append(f"{name}: {u} is not here")
        seen.update(v for _, v in VER.findall(t))
    if len(seen) != 1:
        bad.append(f"the release links name {dict(seen)}: one version, please (--bump)")
    elif FINAL.match(version) and version not in seen:
        bad.append(f"the release links say {next(iter(seen))}, VERSION says {version}: --bump, once the release is cut")
    return bad, texts, next(iter(seen), "")


def bump(root):
    v = (root / "VERSION").read_text(encoding="utf-8").strip()
    if not FINAL.match(v):
        sys.exit(f"VERSION is {v}: the README's links stay at the last final release")
    for name in ("README.md", *LANGS.values()):
        f = root / name
        t = f.read_text(encoding="utf-8")
        new, n = VER.subn(lambda m: m[1] + v, t)
        if new != t:
            f.write_text(new, encoding="utf-8")
        print(f"{name}: {n} links at {v}{'' if new != t else ', nothing to change'}")


def online(text, version):
    """each file the README links, on GitHub, with the size its button's alt text says"""
    bad = []
    req = urllib.request.Request(f"https://api.github.com/repos/igrbible/Ruach_Studio/releases/tags/v{version}", headers={"User-Agent": "ruach-readme-check"})
    with urllib.request.urlopen(req, timeout=30) as r:
        have = {a["name"]: a["size"] for a in json.load(r)["assets"]}
    links = re.findall(r'href="[^"]*/releases/download/v[^/"]+/([^"]+)"><img [^>]*alt="([^"]*)"', text)
    if len(links) < 3:
        bad.append(f"three download buttons expected, {len(links)} found")
    for f, alt in links:
        size = have.get(f)
        said = re.search(r"([\d.]+) (GB|MB)", alt)
        if size is None:
            bad.append(f"the release v{version} has no {f}")
        elif not said or said[0] not in (f"{size / 1e9:.1f} GB", f"{size / 1e6:.0f} MB"):
            bad.append(f"{f} is {size / 1e9:.2f} GB, its button says «{alt}»")
        else:
            print(f"  {f}: {said[0]}")
    return bad


def main(argv):
    flags, rest = {a for a in argv if a.startswith("--")}, [a for a in argv if not a.startswith("--")]
    root = Path(rest[0]).resolve() if rest else folder()
    if flags - {"--bump", "--online"}:
        sys.exit(__doc__)
    if "--bump" in flags:
        bump(root)
    bad, texts, version = check(root)
    if "--online" in flags:
        bad += online("\n".join(texts["en"]), version)
    for b in bad:
        print("  ✗ " + b)
    print(f"check-readme: {'the three READMEs agree, ' + str(len(texts['en'])) + ' lines, the links at v' + version if not bad else str(len(bad)) + ' to mend'}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
