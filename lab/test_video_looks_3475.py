"""HERESY 3475: the Videographer's designed looks of the words and the captions by words. Every look, every part, 16:9, 9:16 and 1:1, in Cyrillic, Greek,
Hebrew and Latin, long and short: every line inside the safe margins by its measure, and the ink libass drew where the measure said (so the fonts measured
are the fonts drawn); the parts' times; the words lit by Whisper's times, a line without them whole and counted; the plan keeps the look; a still.
python3 lab/test_video_looks_3475.py"""
import re, subprocess, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import videographer as V  # noqa: E402
import video_looks as L  # noqa: E402
from PIL import Image, ImageChops  # noqa: E402

bad, seen = [], []


def check(what, ok, got=""):
    seen.append(what)
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:600] + ")"))
    if not ok:
        bad.append(what)


SAY = {"ru": ("Свет во тьме светит, и тьма не объяла его, ибо в Нём была жизнь", "И Слово стало плотью, и обитало с нами, полное благодати и истины; и мы видели славу Его, славу, как Единородного"),
       "el": ("Ἐν ἀρχῇ ἦν ὁ λόγος, καὶ ὁ λόγος ἦν πρὸς τὸν θεόν", "καὶ ὁ λόγος σὰρξ ἐγένετο καὶ ἐσκήνωσεν ἐν ἡμῖν, καὶ ἐθεασάμεθα τὴν δόξαν αὐτοῦ, δόξαν ὡς μονογενοῦς"),
       "he": ("בְּרֵאשִׁית בָּרָא אֱלֹהִים אֵת הַשָּׁמַיִם וְאֵת הָאָרֶץ", "וְהָאָרֶץ הָיְתָה תֹהוּ וָבֹהוּ, וְחֹשֶׁךְ עַל פְּנֵי תְהוֹם, וְרוּחַ אֱלֹהִים מְרַחֶפֶת עַל פְּנֵי הַמָּיִם."),
       "en": ("Amazing Grace", "Amazing grace, how sweet the sound that saved a wretch like me, I once was lost but now am found"),
       "long": ("Donaudampfschifffahrtselektrizitätenhauptbetriebswerkbauunterbeamtengesellschaft", "Donaudampfschifffahrtselektrizitätenhauptbetriebswerkbauunterbeamtengesellschaft")}
SHAPES = {"16:9": (1920, 1080), "9:16": (1080, 1920), "1:1": (1080, 1080)}


def row(text, a=0.5, b=7.0):
    n = len(__import__("timing").norm(re.sub(r"\([^)]*\)", "", text)).split())
    return {"start": a, "end": b, "text": text, "tt": [[a + i * (b - a) / n, a + (i + 0.9) * (b - a) / n] for i in range(n)]}


def built(k, shape, lang, parts=L.PARTS, end=40.0, lyrics=True, words=True, sections=((9.0, "chorus"),)):
    t, s = SAY[lang]
    w, h = SHAPES[shape]
    return L.build(k, w, h, end, t, "Виктор" if lang == "ru" else "", "1:1", "Music: Ruach Studio\nWords: John 1", [row(s, 8, 14)], list(sections), parts, True, lyrics, words)


check("five looks, each with its faces among the Studio's own fonts", list(L.LOOKS) == ["strict", "column", "cinema", "stave", "poster"] and L.listing()["default"] == "poster" and all((L.FONTS / v[0]).is_file() for v in L.FACE.values()))
out = []
for k in L.LOOKS:
    for sh in SHAPES:
        for lang in SAY:
            b = built(k, sh, lang)
            x0, y0, x1, y1 = b["safe"]
            w, h = SHAPES[sh]
            if {p for p, *_ in b["boxes"]} != {"card", "lower", "marker", "end", "line"}:
                out.append((k, sh, lang, "parts", {p for p, *_ in b["boxes"]}))
            for p, a, t, c, d in b["boxes"]:
                low = h if k == "cinema" and p == "line" else y1      # the bar holds the sung line there
                top = 0 if k == "cinema" else y0
                if a < x0 - 2 or c > x1 + 2 or t < top - h * 0.012 or d > low + h * 0.008:
                    out.append((k, sh, lang, p, [round(v) for v in (a, t, c, d)], [round(v) for v in b["safe"]]))
check(f"every line of every part inside the safe margins: {len(L.LOOKS)} looks × 3 shapes × Cyrillic, Greek, Hebrew, Latin and one 81-letter word", not out, out[:6])
hit = []
for k in L.LOOKS:
    for sh in SHAPES:
        b = built(k, sh, "ru", parts=("card", "lower", "end"), end=60.0)
        t = L.line_top(L.Sheet(*SHAPES[sh], k), 2)
        hit += [(k, sh, p, round(d), round(t)) for p, _, _, _, d in b["boxes"] if p in ("card", "lower") and d > t + SHAPES[sh][1] * 0.01]
check("the title card and the lower third stand above the sung line's place", not hit, hit[:6])

with tempfile.TemporaryDirectory(prefix="vdlooks-test-") as tmp:
    tmp = Path(tmp)

    def ink(b, t, w, h):
        """The box of what libass drew in white on black at second t: the text events alone."""
        ass = "\n".join(l for l in b["ass"].splitlines() if not re.match(r"Dialogue: \d+,[^,]+,[^,]+,S,", l))
        ass = re.sub(r"\\1c&H[0-9A-F]{6}&", r"\\1c&HFFFFFF&", re.sub(r"\\1a&H[0-9A-F]{2}&", r"\\1a&H00&", ass))
        (tmp / "t.ass").write_text(ass, encoding="utf-8")
        L.lay(b["faces"], tmp / "fonts")
        p = subprocess.run(["ffmpeg", "-v", "info", "-y", "-f", "lavfi", "-i", f"color=black:s={w}x{h}:r=5:d={t + 1}", "-vf", f"trim=start={t},subtitles=t.ass:fontsdir=fonts", "-frames:v", "1", "t.png"],
                           cwd=tmp, capture_output=True, text=True)
        im = Image.open(tmp / "t.png").convert("L").point(lambda v: 255 if v > 90 else 0)
        return im.getbbox(), re.findall(r"fontselect: \((.*?)\) -> (\S+)", p.stderr)
    off, wrong = [], []
    for k in L.LOOKS:
        for sh in ("16:9", "9:16"):
            for lang in ("ru", "el", "he", "en"):
                b = built(k, sh, lang, lyrics=False, parts=("card",))
                got, picks = ink(b, 3, *SHAPES[sh])
                xs = [x for p, *x in b["boxes"] if p == "card"]
                want = [min(x[0] for x in xs), min(x[1] for x in xs), max(x[2] for x in xs), max(x[3] for x in xs)]
                u = 1080 * 0.02
                if not got or abs(got[0] - want[0]) > u or abs(got[2] - want[2]) > u or got[1] < want[1] - u or got[3] > want[3] + u:
                    off.append((k, sh, lang, got, [round(v) for v in want]))
                wrong += [(k, lang, x) for x in picks if not x[1].split("/")[-1].startswith(("Raleway", "Lato", "GFSDidot", "GFS", "David", "DejaVu"))]
    check("libass draws the words where they were measured, within 2 % of the height: every look, two shapes, four scripts", not off, off[:5])
    check("  and with the Studio's own fonts alone", not wrong, wrong[:5])

    kit = tmp / "kit"
    n1 = V.make(kit, "n", {"title": "New", "seconds": 8.0}, {"lyrics": ""}, [row("Amazing grace", 1, 4)])
    V.save(kit, "n", {"titles_look": ""})
    n2 = V.make(kit, "n", {"title": "New", "seconds": 8.0}, {"lyrics": ""}, [row("Amazing grace", 1, 4)])
    check("HERESY 3478: a new plan starts in Poster; the plain words, once chosen, stay plain when it is cut again", n1.get("titles_look") == "poster" and not n2.get("titles_look"), (n1.get("titles_look"), n2.get("titles_look")))
    V._write(kit, "t", {"name": "t", "title": "Amazing Grace", "seconds": 8.0, "look": {}, "shots": [{"t0": 0.0, "t1": 8.0, "section": "verse", "scene": {}, "words": "Amazing grace"}]})
    p = V.save(kit, "t", {"titles_look": "strict", "titles_parts": ["end", "card", "nonsense"]})
    check("the plan keeps the look and its parts; an unknown part left out", p["titles_look"] == "strict" and p["titles_parts"] == ["card", "end"], p.get("titles_parts"))
    try:
        V.save(kit, "t", {"titles_look": "neon"}); said = ""
    except ValueError as e:
        said = str(e)
    check("  an unknown look refused", "no such look" in said, said)
    p = V.make(kit, "t", {"title": "Amazing Grace", "seconds": 8.0}, {"lyrics": ""}, [row("Amazing grace", 1, 4)])
    check("  a plan cut again keeps them", p.get("titles_look") == "strict" and p.get("titles_parts") == ["card", "end"], (p.get("titles_look"), p.get("titles_parts")))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=f=220:d=8", str(kit / "a.wav")], check=True)
    two = [row("Amazing grace how sweet", 1, 4), dict(row("the sound", 5, 7), guessed=True)]
    r = V.clip(kit, "t", kit / "a.wav", None, {}, {}, rows=two, lyrics=True, words=True, titles=True, draft=True)
    c = V.clip_info(kit, "t", "16:9", True)["settings"]
    check("a clip in a look: two lines, one lit by its words and one whole, and its settings say so (the page reads them)",
          r["lines"] == 2 and r["by_word"] == 1 and c["titles_look"] == "strict" and c["lines"] == 2 and c["lines_by_word"] == 1 and c["titles_parts"] == ["card", "end"], (r, c))
    r = V.clip(kit, "t", kit / "a.wav", None, {}, {}, rows=[two[1]], lyrics=True, words=True, draft=True)
    check("  no word timed: all whole, none lit", r["lines"] == 1 and r["by_word"] == 0 and r["words"] == 0, r)
    V.save(kit, "t", {"titles_look": ""})
    r = V.clip(kit, "t", kit / "a.wav", None, {}, {}, rows=two, lyrics=True, words=True, titles=True, draft=True)
    check("  the plain words as before, the guessed line whole there too", r["titles_look"] is None and r["lines"] == 2 and r["by_word"] == 1, r)
    a, b = (L.still(kit, "stave", "line", s, None, "Amazing Grace", line="Amazing grace how sweet the sound") for s in ("16:9", "9:16"))
    A, B = Image.open(a), Image.open(b)
    plain = Image.open(L.still(kit, "strict", "line", "16:9", None, "Amazing Grace", line=""))
    check("a still of a look, wide and tall, kept for the next asking", A.width > A.height and B.width < B.height and L.still(kit, "stave", "line", "16:9", None, "Amazing Grace",
          line="Amazing grace how sweet the sound") == a and ImageChops.difference(A.convert("RGB"), plain.convert("RGB")).getbbox(), (A.size, B.size))

w, n = L.word_spans(row("So breathe, breathe (through it) now", 1, 5), 0.9, 5.3)
check("a line's words by their times: the choir's in brackets shared between, each starting where the one before ends", n == 4 and [x[0] for x in w] == ["So", "breathe,", "breathe", "(through", "it)", "now"]
      and all(w[i][2] <= w[i + 1][1] + 0.081 for i in range(5)), (n, w))
check("  none for a guessed line, for tokens that do not line up, for no times", all(L.word_spans(r, 0, 9) == ([], 0) for r in
      ({"start": 1, "end": 2, "text": "one two", "tt": [[1, 2], [2, 3]], "guessed": True}, {"start": 1, "end": 2, "text": "one two", "tt": [[1, 2]]}, {"start": 1, "end": 2, "text": "one two"})))
b = built("strict", "16:9", "en")
l = [x for x in b["ass"].splitlines() if "grace," in x][0]
check("the word being sung in the look's colour and white again after it; those to come dimmer", l.count("\\t(") == 2 * len(re.findall(r"\\fs[\d.]+\\1c", l)) and "\\1a&H5C&" in l and "44C2F0" in l, l[:400])
s = L.spans(200, L.PARTS)
check("the parts' times: the card first, the lower third on the way out, the end card last; a short clip without what it has no room for",
      s["card"] == (0.4, 5.0) and s["lower"] == (185.0, 192.0) and s["end"] == (193.0, 199.85) and "lower" not in L.spans(12, L.PARTS) and "end" not in L.spans(3, L.PARTS) and L.spans(60, ("lower",))["lower"] == (1.0, 8.0), s)
check("the sections from the plan's shots: where one begins, its tag as the lyrics write it", L.sections_of([{"t0": 0, "section": "intro"}, {"t0": 3, "section": "verse 1 - whispered"}, {"t0": 5, "section": "verse 1 - whispered"},
      {"t0": 9, "section": "chorus"}]) == [(0.0, "intro"), (3.0, "verse 1"), (9.0, "chorus")])
check("Greek capitals without their accents, a Hebrew title told right to left", L.upper("Άγιος ὁ θεός") == "ΑΓΙΟΣ Ο ΘΕΟΣ" and L.rtl("«בראשית» ok") and not L.rtl("Ruach בראשית"), L.upper("Άγιος ὁ θεός"))
check("Chinese wraps by the letter, its punctuation never first on a line", (lambda x: x and len(x) == 2 and not x[1].startswith("，"))(L.wrap("起初神创造天地，地是空虚混沌", len, 8, 3)), L.wrap("起初神创造天地，地是空虚混沌", len, 8, 3))
check("braces and backslashes in the words never reach libass as tags", "{\\pos" not in L._clean("{\\pos(1,1)} x") and L._clean("{\\an8} a\nb") == "(/an8) a b", L._clean("{\\an8} a\nb"))
print(f"{len(seen) - len(bad)}/{len(bad)}")
sys.exit(1 if bad else 0)
