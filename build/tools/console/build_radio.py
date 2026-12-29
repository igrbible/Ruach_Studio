"""HERESY 3519 · the Broadcaster's page: one file of its own (radio.html) with its style, its words, its script and the faces' addresses inside, beside the
Studio's page in build/tools/public, with what makes it an app: its manifest, its worker, its icons. build.sh calls it; lab/radio_room.py serves these names.

    build_radio.py CONSOLE PUBLIC LAB      standard library only"""
import json
import re
import shutil
import sys
from pathlib import Path

FACES = ("Raleway", "Jura", "Tektur", "Noto Sans", "Noto Sans Mono", "Noto Sans Hebrew")


def faces(console, lab):
    """the @font-face rules of the page's own faces, their files at the room's address (/fonts/NAME); one whose file is not here is left out"""
    out = []
    for m in re.finditer(r"@font-face\s*\{[^}]*\}", (console / "vendor" / "fonts.css").read_text(encoding="utf-8")):
        rule = m.group(0)
        family = re.search(r"font-family:\s*['\"]?([^'\";]+)", rule).group(1).strip()
        files = re.findall(r"/lab/fonts/([A-Za-z0-9._-]+)", rule)
        if family not in FACES or "italic" in rule or not files or not all((lab / "fonts" / f).is_file() for f in files):
            continue
        out.append(re.sub(r"\s+", " ", rule.replace("/lab/fonts/", "/fonts/")))
    return "\n".join(out)


def main(console, public, lab):
    console, public, lab = Path(console), Path(public), Path(lab)
    html = (console / "radio.html").read_text(encoding="utf-8")
    css = faces(console, lab) + "\n" + (console / "heresy-radio.css").read_text(encoding="utf-8")
    js = [(console / f).read_text(encoding="utf-8") for f in ("radio-public/scenes.js", "heresy-radio-qr.js", "heresy-radio-i18n.js", "heresy-radio.js")]
    for text, end in [(css, "</style")] + [(j, "</script") for j in js]:
        if end in text.lower():
            sys.exit(f"a part of the Broadcaster's page holds {end}>, which would end its block")
    for mark in ("<!-- @style -->", "<!-- @script -->"):
        if html.count(mark) != 1:
            sys.exit(f"radio.html holds {mark} {html.count(mark)} times (want 1)")
    html = html.replace("<!-- @style -->", "<style>\n" + css + "</style>").replace("<!-- @script -->", "\n".join("<script>\n" + j + "</script>" for j in js))
    if "/home/" in html:
        sys.exit("the Broadcaster's page holds a home path")
    (public / "pwa").mkdir(parents=True, exist_ok=True)
    part = public / ".radio.html.part"
    part.write_text(html, encoding="utf-8")
    part.replace(public / "radio.html")
    json.loads((console / "pwa" / "radio.webmanifest").read_text(encoding="utf-8"))
    for name, to in (("radio.webmanifest", "radio.webmanifest"), ("radio-sw.js", "radio-sw.js"), ("radio-192.png", "pwa/radio-192.png"), ("radio-512.png", "pwa/radio-512.png")):
        shutil.copyfile(console / "pwa" / name, public / to)
    print(f"  the Broadcaster: {len(html.encode()) // 1024} KB, {html.count('@font-face')} faces by address")


if __name__ == "__main__":
    main(*sys.argv[1:4])
