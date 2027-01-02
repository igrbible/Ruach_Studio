"""The film about YuE2-RS-FTW-4.6B v2 in our own player, on both sites (31.12.2026, HERESY 3594; Viktor: «И ролики обязательно выложим и на сайты визитки, в своём
плеере без ютубовского сжатия аудио»). Both build.py ask here: section(kind) is its markup in English, put into the template at {{FILM}} before its units are
found; words(code) its translations, <code>.json beside this file; fill(page, code) puts in what differs by language: the films, the subtitles, the JSON-LD.
What is served with the pages is in assets/film (film.css, film.js, the posters, the subtitles); the films themselves are not in git: they live in tmp/film-site/film and go
to ftw.ruachstudio.art/film/ by «sh MISC/claude-arc/ring/ring40/deploy.sh dry film», then «go film».

A LANGUAGE IS SWITCHED ON BY ONE LINE HERE: its code and its address on YouTube ("" while it has none). Then both build.py, deploy «film», deploy «card ftw»."""
import json
import re
import sys
from pathlib import Path

# A language comes on by MISC/claude-arc/day-2027-01-01/films-on.sh, after its premiere on YouTube: it writes the line here and its hour below. (The first es, fr, de, it and pt of
# 31.12.2026 are off for good: read anew by voices of their own tongue, at new addresses.)
FILMS = [
    ("en", "rnWueGdv5bg"),
    ("ru", "BnugTA22ooo"),
    ("uk", "P94B1BkRPGs"),
    ("pt", "QB--TF3zsUI"),
    ("de", "f63sBb0_A94"),
]
WHEN = {      # the day a film came out, when it is not PUBLISHED
    "uk": "2027-01-01T11:00:00-06:00",
    "pt": "2027-01-01T17:00:00-06:00",
    "de": "2027-01-01T13:00:00-06:00",
}
BASE = "https://ftw.ruachstudio.art/film/"      # one home for the films, both sites play them from it; each serves its own copy of the subtitles
PUBLISHED = "2026-12-31T01:25:00-06:00"
V = "?v=3594b"                                  # raise it when the player, a poster or subtitles change under the same name
SUBS = ("en", "ru", "uk", "be", "el", "es", "it", "fr", "pt", "de", "ja", "zh", "he")

here = Path(__file__).resolve().parent
DATA = json.loads((here / "data.json").read_text(encoding="utf-8"))      # each film's seconds and the second each chapter begins at: MISC/claude-arc/film-site/film_data.py
NAMES = {"en": "English", "ru": "Русский", "uk": "Українська", "be": "Беларуская", "el": "Ελληνικά", "es": "Español", "it": "Italiano", "fr": "Français",
         "pt": "Português", "de": "Deutsch", "ja": "日本語", "zh": "中文", "he": "עברית"}
for _c, _y in FILMS:
    if _c not in DATA:
        raise SystemExit("film: %s is switched on, and data.json does not know it (film_data.py)" % _c)
if "en" not in dict(FILMS):
    raise SystemExit("film: the English one must stay on, the pages without a film of their own play it")


def section(kind):
    """The section in English; kind «ftw» (the wide one, its chapters beside it) or «card» (the small one, its words beside it)."""
    return (here / "section.html").read_text(encoding="utf-8").strip("\n").replace("{{KIND}}", kind)


def words(code):
    f = here / (code + ".json")
    return json.loads(f.read_text(encoding="utf-8")) if code != "en" and f.is_file() else {}


def clock(s):
    return "%d:%02d" % (s // 60, s % 60)


def fill(page, code):
    """What depends on the page's language: the film in it, the English one where there is none."""
    films = dict(FILMS)
    own = code if code in films else "en"
    w = words(code)
    say = lambda s: w.get(s, s)
    sec = DATA[own]["sec"]
    src = lambda l, tail: "%sftw46-v2-%s%s.mp4" % (BASE, l, tail)
    subs = [own] + [c for c in (code,) if c != own] + [c for c in SUBS if c not in (own, code)]
    tracks = "".join('<track kind="subtitles" srclang="%s" label="%s" src="/assets/film/ftw46-v2-%s.%s.vtt%s">' % (c, NAMES[c], own, c, V) for c in subs)
    sources = '<source src="%s" type=\'video/mp4; codecs="avc1.640032, opus"\'><source src="%s" type=\'video/mp4; codecs="avc1.640032, mp4a.40.2"\'>' % (src(own, "-opus"), src(own, ""))
    chips = "".join('<a href="%s" data-film="%s" lang="%s" hreflang="%s"%s data-umami-event="film-language" data-umami-event-language="%s">%s</a>'
                    % (src(c, ""), c, c, c, ' aria-current="true"' if c == own else "", c, NAMES[c]) for c, _ in FILMS)
    data = {"page": code, "film": own, "base": BASE, "v": V, "subs": subs, "names": NAMES,
            "films": {c: {"yt": y, "sec": DATA[c]["sec"], "ch": DATA[c]["ch"]} for c, y in FILMS}}
    title = say("YuE2-RS-FTW-4.6B v2: a music model that sings on your own computer")
    ld = {"@context": "https://schema.org", "@type": "VideoObject", "name": title,
          "description": say("Viktor and Claude show what our own model can do and what it cannot: ten new layers, a fair comparison with SUNO and the others on the same words, a whole song with nothing touched up."),
          "thumbnailUrl": "https://ftw.ruachstudio.art/assets/film/poster-%s.webp" % code, "uploadDate": WHEN.get(own, PUBLISHED), "duration": "PT%dM%dS" % (sec // 60, sec % 60),
          "inLanguage": own, "contentUrl": src(own, ""), "isFamilyFriendly": True,
          "publisher": {"@type": "Organization", "name": "Ruach Studio", "url": "https://ruachstudio.art"}}
    if films[own]:
        ld["embedUrl"] = "https://www.youtube.com/embed/" + films[own]
        ld["sameAs"] = "https://youtu.be/" + films[own]
    safe = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    if "{{FILM_DATA}}" not in page:
        raise SystemExit("film: the section is not in the page")
    page = re.sub(r'(<time data-ch="(\d+)" dir="ltr">)(?=</time>)', lambda m: m.group(1) + clock(DATA[own]["ch"][int(m.group(2))]), page)
    page = page.replace('href="{{FILM_YT}}"', 'href="https://youtu.be/%s"' % films[own] if films[own] else "hidden")
    page = (page.replace("{{FILM_POSTER}}", "/assets/film/poster-%s.webp%s" % (code, V)).replace("{{FILM_SOURCES}}", sources).replace("{{FILM_TRACKS}}", tracks)
            .replace("{{FILM_PLAIN}}", '<a href="%s">%s</a>' % (src(own, ""), say("The film as a file"))).replace("{{FILM_CHIPS}}", chips).replace("{{FILM_DATA}}", safe(data)))
    head = '<link rel="stylesheet" href="/assets/film/film.css%s">\n<script defer src="/assets/film/film.js%s"></script>\n<script type="application/ld+json">%s</script>\n</head>' % (V, V, safe(ld))
    return page.replace("</head>", head, 1)


if __name__ == "__main__" and sys.argv[1:] == ["files"]:      # the films the pages ask for, a name a line: deploy.sh
    print("\n".join("ftw46-v2-%s%s.mp4" % (c, tail) for c, _ in FILMS for tail in ("", "-opus", "-720", "-720-opus")))
