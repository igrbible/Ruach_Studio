"""HERESY 3475 (Viktor 19.12.2026: «видеограф, идея, чтобы сделать хороший, классный видеоклип»): the Videographer's designed looks for the words over a
clip. A look dresses five parts alike: the song's title card, the sung line, the lower third, a section's marker and the end card. One ASS file
holds them all and ffmpeg's libass draws it on the processor, as the plain titles and karaoke are drawn: no new dependency.

The lines are laid here, not by libass: each is measured with the very font that draws it (Pillow), wrapped evenly inside the safe margins of the
clip's shape, and set at its own place, so a rule, a strip or a frame fits the words it dresses. The Studio's own fonts only (lab/fonts): Raleway and
Lato for Latin and Cyrillic, GFS Didot or Lato for Greek, David CLM for Hebrew, DejaVu Sans for whatever those lack; or the font the user chose.
A right-to-left title stands at the right where a left-to-right one stands at the left.

The sung words (words=True): the word being sung in the look's own colour, the sung ones white, those to come dimmer, from the take's timing
(timing._word_times: Whisper's own time a word). A line none of whose words Whisper timed is shown as a whole line, and build() says how many were."""
import functools
import hashlib
import io
import re
import struct
import subprocess
import tempfile
import unicodedata
from pathlib import Path
import failwords

FONTS = Path(__file__).resolve().parent / "fonts"
PARTS = ("card", "lower", "marker", "end")              # the parts a clip's titles may show; the sung line is the lyrics' own switch
PARTS0 = ("card", "end")
SAFE = {"wide": (0.06, 0.07, 0.08), "tall": (0.08, 0.12, 0.18), "square": (0.07, 0.07, 0.09)}   # the sides, the top, the foot (a phone's own buttons)

# a face: (file, the name its ASS style gives, bold, italic): libass finds a font by its legacy family (name 1), as video_fonts measured
FACE = {"ral": ("Raleway-Regular.ttf", "Raleway", 0, 0), "ral-m": ("Raleway-Medium.ttf", "Raleway Medium", 0, 0),
        "ral-s": ("Raleway-SemiBold.ttf", "Raleway SemiBold", 0, 0), "ral-b": ("Raleway-Bold.ttf", "Raleway", 1, 0),
        "lato": ("Lato-Regular.ttf", "Lato", 0, 0), "lato-b": ("Lato-Bold.ttf", "Lato", 1, 0), "lato-i": ("Lato-Italic.ttf", "Lato", 0, 1),
        "didot": ("GFSDidot-Regular.ttf", "GFS Didot", 0, 0), "didot-b": ("GFSDidot-Bold.ttf", "GFS Didot Rg", 1, 0),
        "david": ("DavidCLM-Medium.ttf", "David CLM", 0, 0), "david-b": ("DavidCLM-Bold.ttf", "David CLM", 1, 0),
        "deja": ("DejaVuSans.ttf", "DejaVu Sans", 0, 0), "deja-b": ("DejaVuSans-Bold.ttf", "DejaVu Sans", 1, 0)}
OPTICAL = {"david": 1.14, "david-b": 1.14, "didot": 1.04, "didot-b": 1.04, "deja": 0.9, "deja-b": 0.9}   # to sit beside Raleway and Lato by eye

# each look: its faces (title, text, small), its colours (ink, accent, dim: RGB), its measures in hundredths of the picture's shorter side
# HERESY 3478 (Viktor 20.12.2026, by eye): Poster is the look a new plan starts with; Frame and Parchment went
LOOK0 = "poster"
LOOKS = {
    "strict": dict(name="Strict", title="ral-s", text="ral-s", small="ral-m", ink="FFFFFF", accent="F0C244", size=8.2, line=4.9),
    "column": dict(name="Column", title="lato-b", text="lato-b", small="lato", ink="FFFFFF", accent="FF6B4A", size=9.0, line=4.9),
    "cinema": dict(name="Cinema", title="ral-s", text="lato", small="ral-m", ink="F4EFE3", accent="E9C46A", size=5.6, line=4.3, upper=True, track=0.24),
    "stave": dict(name="Stave", title="ral-s", text="ral-s", small="ral-m", ink="FFFFFF", accent="8FD0F0", size=7.6, line=4.8, lead=1.46),
    "poster": dict(name="Poster", title="ral-b", text="ral-b", small="ral-s", ink="FFFFFF", accent="FFD23F", size=17.0, line=6.2, upper=True, track=-0.01),
}


def listing():
    return {"looks": [{"id": k, "name": v["name"]} for k, v in LOOKS.items()], "parts": list(PARTS), "default_parts": list(PARTS0), "default": LOOK0}


# ---- the fonts: measured as libass will draw them
class Face:
    def __init__(self, path, family, bold=0, italic=0, optical=1.0):
        from PIL import ImageFont
        self.path, self.family, self.bold, self.italic, self.optical = Path(path), family, int(bold), int(italic), optical
        self.data = self.path.read_bytes()
        self.f = ImageFont.truetype(io.BytesIO(self.data), 200)
        self.asc, self.desc = self._metrics()
        self.none = self._sig("\U0010fffe")

    def _metrics(self):
        """The font's ascent and descent over its em, as libass sizes by them (OS/2's usWin pair, else hhea's): its Fontsize is their sum."""
        d, t = self.data, {}
        try:
            for i in range(struct.unpack(">H", d[4:6])[0]):
                tag, _, off, _ = struct.unpack(">4sLLL", d[12 + 16 * i:28 + 16 * i])
                t[tag] = off
            em = struct.unpack(">H", d[t[b"head"] + 18:t[b"head"] + 20])[0]
            a, b = struct.unpack(">HH", d[t[b"OS/2"] + 74:t[b"OS/2"] + 78]) if b"OS/2" in t else (0, 0)
            if a + b == 0:
                a, b = struct.unpack(">hh", d[t[b"hhea"] + 4:t[b"hhea"] + 8])
                b = -b
            return a / em, b / em
        except (struct.error, KeyError, ZeroDivisionError):
            a, b = self.f.getmetrics()
            return a / 200, b / 200

    def _sig(self, ch):
        m = self.f.getmask(ch)
        return m.size, bytes(m)

    @functools.lru_cache(maxsize=4096)
    def has(self, ch):
        if unicodedata.category(ch) in ("Mn", "Cf"):
            return True
        if ch.isspace():
            return True
        s = self._sig(ch)
        return s != self.none and s[0] != (0, 0)

    def width(self, text, em):
        return self.f.getlength(text) / 200 * em * self.optical


@functools.lru_cache(maxsize=64)
def _face(key):
    f, fam, b, i = FACE[key]
    return Face(FONTS / f, fam, b, i, OPTICAL.get(key, 1.0))


@functools.lru_cache(maxsize=16)
def _user(path, family):
    return Face(path, family)


def _script(ch):
    o = ord(ch)
    if 0x0590 <= o <= 0x05FF or 0xFB1D <= o <= 0xFB4F:
        return "he"
    if 0x0370 <= o <= 0x03FF or 0x1F00 <= o <= 0x1FFF:
        return "el"
    if 0x3040 <= o <= 0x30FF or 0x3400 <= o <= 0x9FFF or 0xAC00 <= o <= 0xD7AF or 0xF900 <= o <= 0xFAFF or 0x3000 <= o <= 0x303F or 0xFF00 <= o <= 0xFFEF:
        return "cjk"
    return "x" if unicodedata.category(ch)[0] == "L" else ""


class Stack:
    """The faces a part is written in: the first that holds a letter draws it."""
    def __init__(self, key, user=None):
        bold = key in ("ral-s", "ral-b", "lato-b")
        self.main = user or _face(key)
        self.el = user or (_face("didot-b" if bold else "didot") if key.startswith("ral") else self.main)
        self.he = user or _face("david-b" if bold else "david")
        self.rest = [self.main, self.he, _face("deja-b" if bold else "deja")]

    def of(self, ch, prev):
        s = _script(ch)
        first = {"he": self.he, "el": self.el, "x": self.main, "cjk": self.main}.get(s, prev or self.main)
        if s == "cjk":
            return first                                  # none of the Studio's fonts holds them: libass takes the system's
        for f in [first] + self.rest:
            if f.has(ch):
                return f
        return first

    def runs(self, text):
        out, prev = [], None
        for ch in text:
            f = prev if prev and unicodedata.category(ch) == "Mn" else self.of(ch, prev)
            if out and out[-1][0] is f:
                out[-1][1] += ch
            else:
                out.append([f, ch])
            prev = f
        return out

    def width(self, text, em, track=0.0):
        w = 0.0
        for f, t in self.runs(text):
            n = sum(1 for c in t if _script(c) == "cjk")
            w += (f.width("".join(c for c in t if _script(c) != "cjk"), em) + n * em) if n else f.width(t, em)
        return w + track * em * sum(1 for c in text if unicodedata.category(c) != "Mn")


def rtl(text):
    for ch in text:
        b = unicodedata.bidirectional(ch)
        if b in ("R", "AL"):
            return True
        if b == "L":
            return False
    return False


def _mixed(text):
    k = {unicodedata.bidirectional(c) for c in text}
    return bool(k & {"R", "AL"}) and bool(k & {"L", "EN"})


def upper(text):
    """Capitals; Greek ones without their accents, as Greek writes them (Άγιος: ΑΓΙΟΣ)."""
    out = []
    for w in re.split(r"(\s+)", text):
        if any(_script(c) == "el" for c in w):
            w = unicodedata.normalize("NFC", "".join(c for c in unicodedata.normalize("NFD", w) if c not in "\u0301\u0300\u0342\u0313\u0314\u0345"))
        out.append(w.upper())
    return "".join(out)


# ---- the wrap
def _tokens(text):
    """The words as they may be parted: [word, a space before it]; Chinese and Japanese by the letter, their punctuation held to the letter before."""
    out = []
    for w in text.split():
        space = True
        for part in re.findall(r"[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af\uf900-\ufaff][^\w\s]*|[^\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af\uf900-\ufaff]+", w):
            out.append([part, space])
            space = False
    return out


def wrap(text, width_of, maxw, most):
    """The text in at most `most` lines no wider than maxw, the lines as even as they can be; None when it does not fit."""
    toks = _tokens(text)
    if not toks:
        return []
    n = len(toks)
    join = lambda a, b: "".join((" " if sp and k > a else "") + w for k, (w, sp) in enumerate(toks[a:b], a))   # noqa: E731
    wid = {}

    def w_of(a, b):
        if (a, b) not in wid:
            wid[(a, b)] = width_of(join(a, b))
        return wid[(a, b)]
    for lines in range(1, most + 1):
        goal = w_of(0, n) / lines
        best = {0: (0.0, [])}                             # the cost of the first b words in k lines
        for k in range(lines):
            nxt = {}
            for a, (c, cut) in best.items():
                for b in range(a + 1, n + 1):
                    w = w_of(a, b)
                    if w > maxw:
                        break
                    cost = c + ((w - goal) / maxw) ** 2
                    last = toks[b - 1][0]
                    if b < n and len(re.sub(r"\W", "", last)) <= 2 and last[-1:].isalpha():
                        cost += 0.04                      # «в», «и», «of» left hanging at a line's end
                    if b not in nxt or cost < nxt[b][0]:
                        nxt[b] = (cost, cut + [(a, b)])
            best = nxt
        if n in best:
            return [join(a, b) for a, b in best[n][1]]
    return None


# ---- the sheet
def _t(x):
    x = max(0.0, x)
    cs = round(x * 100)
    return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"


def _bgr(rgb):
    return f"&H{rgb[4:6]}{rgb[2:4]}{rgb[0:2]}&"


def _clean(t):
    return " ".join(str(t or "").replace("\\", "/").replace("{", "(").replace("}", ")").split())


class Block:
    """Lines of one size, wrapped and measured; y runs from its top."""
    def __init__(self, text, stack, em, maxw, most=3, least=0.55, track=0.0, lead=1.22, rows=None):
        text = _clean(text)
        if any(unicodedata.category(c) == "Mn" or _script(c) == "he" for c in text):
            track = 0.0                                   # libass spaces the points and the stress marks too: such words stand as they are
        self.stack, self.track, self.lead = stack, track, lead
        size, cap = em, most + 1
        while True:
            if rows is not None:                          # lines given (the credits): each shrunk with the rest to fit
                lines = rows if all(stack.width(r, size, track) <= maxw for r in rows) else None
            else:
                lines = wrap(text, lambda s: stack.width(s, size, track), maxw, most)
            if lines is not None or size <= em * 0.04:
                break
            if size <= em * least and most < cap:          # a line more before it grows small
                most += 1
            else:
                size *= 0.94
        self.lines, self.em = lines if lines is not None else [text], size
        self.widths = [stack.width(s, size, track) - track * size for s in self.lines]
        self.w = max(self.widths or [0])
        self.h = size * (0.98 + lead * (len(self.lines) - 1)) if self.lines else 0
        self.rtl = rtl(" ".join(self.lines))

    def base(self, i):
        return self.em * (0.76 + self.lead * i)           # a line's baseline under the block's top (the capitals and their accents above it)


class Sheet:
    def __init__(self, w, h, look, fonts=None):
        self.w, self.h, self.u = w, h, min(w, h)
        self.kind = "tall" if h > w else "square" if h == w else "wide"
        s, t, f = SAFE[self.kind]
        self.x0, self.x1, self.y0, self.y1 = w * s, w * (1 - s), h * t, h * (1 - f)
        self.id, self.look, self.ev, self.boxes, self.faces = look, LOOKS[look], [], [], set()
        self.user = fonts or {}

    def em(self, hundredths):
        k = 1.12 if self.kind == "tall" else 1.0          # a tall picture is read on a phone: a little larger
        return self.u * hundredths / 100 * k

    def stack(self, key, slot="titles"):
        return Stack(key, self.user.get(slot))

    def add(self, style, a, b, text, layer=2):
        if b - a >= 0.05:
            self.ev.append((layer, a, b, style, text))

    def rect(self, x, y, w, h, a, b, rgb, alpha=0.0, fade=(500, 500), layer=1, grow="", blur=0.0):
        """A filled box; grow: «x» widens from its middle, «l» from its left, «r» from its right, «y» from its top, over 0.7 s."""
        if w <= 0 or h <= 0:
            return
        an, px, py = {"x": (8, x + w / 2, y), "r": (9, x + w, y)}.get(grow, (7, x, y))
        tag = f"{{\\an{an}\\pos({px:.1f},{py:.1f})\\bord0\\shad0\\1c{_bgr(rgb)}\\1a&H{round(alpha * 255):02X}&" + (f"\\blur{blur:.1f}" if blur else "")
        if grow:
            ax = "fscy" if grow == "y" else "fscx"
            tag += f"\\{ax}0\\t(0,700,0.45,\\{ax}100)"
        tag += f"\\fad({fade[0]},{fade[1]})\\p4}}"
        self.add("S", a, b, tag + f"m 0 0 l {round(w * 8)} 0 {round(w * 8)} {round(h * 8)} 0 {round(h * 8)}", layer)

    def oval(self, cx, cy, rx, ry, a, b, rgb, fade=(60, 90), layer=3, tilt=0):
        k, R, Q = 0.5523, rx * 8, ry * 8
        p = [(0, Q), (0, Q - k * Q), (R - k * R, 0), (R, 0), (R + k * R, 0), (2 * R, Q - k * Q), (2 * R, Q), (2 * R, Q + k * Q), (R + k * R, 2 * Q), (R, 2 * Q),
             (R - k * R, 2 * Q), (0, Q + k * Q), (0, Q)]
        s = " ".join(f"{round(x)} {round(y)}" for x, y in p)
        first, rest = s.split(" ", 2)[:2], s.split(" ", 2)[2]
        self.add("S", a, b, f"{{\\an5\\pos({cx:.1f},{cy:.1f})\\frz{tilt}\\bord0\\shad0\\1c{_bgr(rgb)}\\fad({fade[0]},{fade[1]})\\p4}}m {first[0]} {first[1]} b {rest}", layer)

    def _runs(self, stack, text, em, prefix=""):
        out = []
        for f, t in stack.runs(text):
            self.faces.add(f)
            fs = em * (f.asc + f.desc) * f.optical
            out.append(f"{{\\fn{f.family}\\b{f.bold}\\i{f.italic}\\fs{fs:.2f}{prefix}}}{t}")
        return "".join(out)

    def text(self, blk, x, y, a, b, rgb, align="c", fade=(500, 500), rise=0.0, shadow=True, alpha=0.0, part="", delay=0.0, words=None, dim=None, accent=None, layer=2):
        """A block's lines, its top at y: align c, l or r of x. words: a line's [(word, from, to)] to light as they are sung."""
        k = 0
        for i, line in enumerate(blk.lines):
            lw = blk.widths[i]
            lx = x - lw / 2 if align == "c" else x if align == "l" else x - lw
            base = y + blk.base(i)
            desc = max(f.desc * f.optical for f, _ in blk.stack.runs(line)) * blk.em
            py = base + desc
            soft = self.u * 0.0038
            tags = ("\\an1" + (f"\\move({lx:.1f},{py + rise:.1f},{lx:.1f},{py:.1f},0,{600})" if rise else f"\\pos({lx:.1f},{py:.1f})") +
                    f"\\q2\\fsp{blk.track * blk.em:.2f}\\1c{_bgr(rgb)}\\1a&H{round(alpha * 255):02X}&" +
                    (f"\\bord{soft:.1f}\\blur{soft * 1.5:.1f}\\3c&H000000&\\3a&H38&\\shad0" if shadow else "\\bord0\\shad0") + f"\\fad({fade[0]},{fade[1]})")
            if words is not None:
                n = len(line.split())
                body, t0 = [], a + delay
                for (w, s, e), word in zip(words[k:k + n], line.split()):
                    ms = lambda t: max(0, round((t - t0) * 1000))   # noqa: E731
                    s1, e1 = ms(s), max(ms(s) + 80, ms(e))
                    body.append(self._runs(blk.stack, word, blk.em, f"\\1c{_bgr(rgb)}\\1a&H{round(dim * 255):02X}&\\t({max(0, s1 - 40)},{s1 + 40},\\1c{_bgr(accent)}\\1a&H00&)"
                                                                   f"\\t({e1},{e1 + 160},\\1c{_bgr(rgb)})"))
                k += n
                body = " ".join(body)
            else:
                body = self._runs(blk.stack, line, blk.em)
            self.add("T", a + delay, b, "{" + tags + "}" + body, layer)
            self.boxes.append((part, lx, base - blk.em * 0.80, lx + lw, base + blk.em * 0.26))

    def out(self):
        head = ["[Script Info]", "ScriptType: v4.00+", f"PlayResX: {self.w}", f"PlayResY: {self.h}", "WrapStyle: 2", "ScaledBorderAndShadow: yes", "",
                "[V4+ Styles]", "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, BorderStyle, Outline, "
                "Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
                "Style: T,DejaVu Sans,40,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,1,0,0,1,0,0,0,-1",   # -1: a line's direction from its own letters
                "Style: S,DejaVu Sans,40,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,1,0,0,7,0,0,0,1", "", "[Events]", "Format: Layer, Start, End, Style, Text"]
        return "\n".join(head + [f"Dialogue: {l},{_t(a)},{_t(b)},{s},{t}" for l, a, b, s, t in self.ev]) + "\n"


# ---- the parts, each look its own hand
def _small(sh, text, em=3.0, track=0.16, most=2, maxw=None, caps=True, key=None):
    return Block(upper(_clean(text)) if caps else text, sh.stack(key or sh.look["small"]), sh.em(em), maxw or (sh.x1 - sh.x0), most, track=track, lead=1.5)


def _title(sh, text, size=None, maxw=None, most=3):
    L = sh.look
    size = size if size is not None else L["size"]
    return Block(upper(_clean(text)) if L.get("upper") else text, sh.stack(L["title"]), sh.em(size), maxw or (sh.x1 - sh.x0), most, track=L.get("track", 0.0),
                 lead=1.04 if sh.id == "poster" else 1.18)


def _stave(sh, yc, gap, a, b, holes, fade=(700, 600)):
    """Five hairlines across the whole picture about yc, parted where the words stand."""
    L, th = sh.look, max(1.0, sh.u * 0.0016)
    for k in range(5):
        y = yc + (k - 2) * gap
        cut = sorted((x0, x1) for x0, y0, x1, y1 in holes if y0 <= y <= y1)
        x = 0.0
        for x0, x1 in cut + [(sh.w, sh.w)]:
            sh.rect(x, y, x0 - x, th, a, b, L["ink"], 0.45, fade)
            x = max(x, x1)


def _bars(sh):
    return {"wide": (0.128, 0.128), "tall": (0.12, 0.27), "square": (0.10, 0.15)}[sh.kind]


def card(sh, title, sub, a, b, foot, end=False, rows=None):
    """The title card, and the end card (end: the picture dimmed, the credits under the title). foot: the lowest place free above the sung line."""
    L, k = sh.look, sh.id
    mid = (sh.x0 + sh.x1) / 2
    size = L["size"] * (0.78 if end else 1.0)
    inner = sh.x1 - sh.x0
    pad = sh.u * 0.055
    if k == "column":
        inner = min(inner, sh.w * 0.72 if sh.kind == "wide" else inner) - sh.u * 0.04
    if k == "stave":
        inner -= sh.u * 0.08
    t = _title(sh, title, size, inner, 4 if sh.kind != "wide" else 3)
    while t.h > min(foot, sh.y1) - sh.y0 - sh.u * (0.32 if rows else 0.2) and size > 1.5:
        size *= 0.92
        t = _title(sh, title, size, inner, 4 if sh.kind != "wide" else 3)
    s = _small(sh, sub, 3.3 if k != "poster" else 3.8, 0.16 if k != "column" else 0.02, 2, inner, k != "column") if sub else None
    c = None
    if rows:
        c = Block("", sh.stack("lato"), sh.em(3.3), inner, rows=[_clean(r) for r in rows], lead=1.48)
    if end:
        sh.rect(-4, -4, sh.w + 8, sh.h + 8, a, b, "000000", 0.42, (900, 300), layer=0)
    g1, g2 = sh.u * 0.035, sh.u * 0.05
    hs = t.h + (g1 * (2 if k == "strict" else 1) + s.h + (sh.u * 0.035 if k == "stave" else 0) if s else 0) + (g2 + c.h if c else 0)
    right = t.rtl                                         # a Hebrew title: the side looks mirrored
    if k in ("column",) or (k == "poster" and not end):
        y = min(foot, sh.y1) - hs
        if k == "poster":
            y = min(y, (sh.h - hs) / 2) if sh.kind == "wide" else y
        al = "r" if right else "l"
        bar = sh.u * 0.012
        x = (sh.x1 if right else sh.x0) + (0 if k == "poster" else (-1 if right else 1) * sh.u * 0.04)
        if k == "column":
            sh.rect(sh.x1 - bar if right else sh.x0, y - sh.u * 0.005, bar, hs + sh.u * 0.015, a, b, L["accent"], 0, (200, 500), grow="y")
            if not end:
                sh.rect(-sh.w * 0.1, y - sh.u * 0.12, sh.w * 1.2, sh.h - y + sh.u * 0.4, a, b, "000000", 0.36, (600, 600), layer=0, blur=sh.u * 0.06)
    else:
        y, al, x = (min(sh.y1, foot if not end else sh.y1) + sh.y0 - hs) / 2, "c", mid
        if sh.kind != "tall":
            y = min(max(sh.y0, (sh.h - hs) / 2), max(sh.y0, min(sh.y1, foot) - hs))
    part = "end" if end else "card"
    if k == "stave":
        gap = max(sh.u * 0.018, t.em * 0.3)
        holes = [(mid - w / 2 - t.em * 0.45, y + t.base(i) - t.em * 1.02, mid + w / 2 + t.em * 0.45, y + t.base(i) + t.em * 0.5) for i, w in enumerate(t.widths)]
        _stave(sh, y + t.h * 0.5, gap, a, b, holes)
    if k in ("strict", "stave", "cinema", "poster") and not end:      # a soft dark about the words, so a bright picture does not eat them
        cx = mid if al == "c" else x + (-1 if right else 1) * t.w / 2
        sh.rect(cx - t.w / 2 - pad, y - pad * 0.3, t.w + 2 * pad, hs + pad * 0.6, a, b, "000000", 0.3, (600, 500), layer=0, blur=sh.u * 0.06)
    sh.text(t, x, y, a, b, L["ink"], al, (600, 500), sh.u * 0.012, True, part=part)
    yy = y + t.h
    if s:
        if k == "strict":
            rw = sh.u * 0.14
            sh.rect(mid - rw / 2, yy + g1, rw, max(2, sh.u * 0.003), a + 0.25, b, L["accent"], 0, (300, 500), grow="x", layer=2)
            yy += g1
        yy += g1 + (sh.u * 0.035 if k == "stave" else 0)
        sh.text(s, x, yy, a + 0.25, b, L["accent"] if k == "poster" else L["ink"], al, (600, 500), 0, True, part=part)
        yy += s.h
    if c:
        sh.text(c, x, yy + g2, a + 0.4, b, L["ink"], al, (600, 500), 0, True, 0.08, part)


def lower(sh, title, sub, a, b, foot):
    """The lower third: the song and its author, small at the side, above the sung line."""
    L, k = sh.look, sh.id
    maxw = (sh.x1 - sh.x0) * (0.56 if sh.kind == "wide" else 0.86)
    t = Block(upper(_clean(title)) if L.get("upper") else title, sh.stack(L["title"]), sh.em(4.3 if k != "poster" else 6.0), maxw, 2,
              track=min(0.08, L.get("track", 0.0)), lead=1.15)
    s = _small(sh, sub, 2.9, 0.12 if k != "column" else 0.01, 1, maxw, k != "column") if sub else None
    g = sh.u * 0.014
    hs = t.h + (g + s.h if s else 0)
    right = t.rtl
    wide, pad = max(t.w, s.w if s else 0), sh.u * 0.026
    y = min(foot, sh.y1) - hs
    edge, d = (sh.x1, -1) if right else (sh.x0, 1)
    al = "r" if right else "l"
    ink, box = L["ink"], lambda p: (edge - wide - 2 * p if right else edge)   # noqa: E731
    x = edge
    if k in ("strict", "cinema", "stave", "poster"):
        x = edge if k == "poster" else edge + d * sh.u * 0.028
        sh.rect(box(pad) - sh.u * 0.04, y - pad, wide + 4 * pad, hs + 2 * pad, a, b, "000000", 0.3, layer=0, blur=sh.u * 0.045)
        th = max(2, sh.u * 0.0035)
        if k == "stave":
            for i in range(5):
                yy = y + hs * (0.08 + 0.21 * i)
                sh.rect(0 if not right else edge, yy, sh.x0 + sh.u * 0.006, max(1, sh.u * 0.0016), a, b, L["accent"], 0.1, grow="r" if right else "l")
        elif k != "poster":
            sh.rect(edge - (th if right else 0), y + sh.u * 0.002, th, hs, a, b, L["accent"], 0, grow="y", layer=2)
    elif k == "column":
        x = edge + d * sh.u * 0.032
        sh.rect(box(pad), y - pad * 0.7, wide + 2.1 * pad, hs + pad * 1.4, a, b, "000000", 0.3, layer=0)
        sh.rect(edge - (sh.u * 0.01 if right else 0), y - pad * 0.7, sh.u * 0.01, hs + pad * 1.4, a, b, L["accent"], 0, (150, 500), grow="y", layer=2)
    sh.text(t, x, y, a, b, ink, al, (450, 450), 0, True, part="lower", delay=0.1)
    if s:
        sh.text(s, x, y + t.h + g, a, b, L["accent"] if k == "poster" else L["ink"], al, (450, 450), 0, True, part="lower", delay=0.25)


def marker(sh, name, a, b):
    """A section's marker at the top: its tag as the lyrics write it ([chorus]), never translated."""
    L, k = sh.look, sh.id
    top = sh.y0 if k != "cinema" else max(sh.y0, sh.h * _bars(sh)[0] + sh.u * 0.035)
    m = _small(sh, name, 2.9 if k != "poster" else 4.4, 0.2 if k != "poster" else 0.0, 1, caps=k != "column", key=L["title"] if k == "poster" else None)
    pad, al, x = sh.u * 0.018, "l", sh.x0
    if k == "strict":
        sh.rect(x, top + m.h * 0.42, sh.u * 0.05, max(2, sh.u * 0.003), a, b, L["accent"], 0, (200, 400), grow="l", layer=2)
        x += sh.u * 0.066
    elif k == "column":
        sh.rect(x, top - pad * 0.3, sh.u * 0.008, m.h + pad * 0.6, a, b, L["accent"], 0, (200, 400), grow="y", layer=2)
        x += sh.u * 0.024
    elif k == "stave":
        g = m.h * 0.42
        for i in range(5):
            sh.rect(0, top + m.h * 0.5 + (i - 2) * g, sh.x0 - sh.u * 0.016, max(1, sh.u * 0.0015), a, b, L["ink"], 0.25, (300, 400), grow="l")
        sh.oval(sh.x0 - sh.u * 0.034, top + m.h * 0.5 + 0.5 * g, g * 0.72, g * 0.52, a + 0.2, b, L["accent"], (250, 400), tilt=20)
    elif k == "cinema":
        al, x = "c", sh.w / 2
    sh.rect((sh.w / 2 - m.w / 2 if al == "c" else x) - sh.u * 0.02, top, m.w + sh.u * 0.04, m.h, a, b, "000000", 0.34, (350, 400), layer=0, blur=sh.u * 0.03)
    sh.text(m, x, top, a, b, L["accent"] if k in ("strict", "poster") else L["ink"], al, (350, 400), 0, True, part="marker", delay=0.1)


def _line_block(sh, text):
    L = sh.look
    inner = (sh.x1 - sh.x0) * (0.86 if sh.kind == "wide" else 1.0)
    if sh.id == "column":
        inner -= sh.u * 0.032                                  # the bar at the side
    return Block(text, sh.stack(L["text"], "lyrics"), sh.em(L["line"]), inner, 3 if sh.kind == "tall" else 2, 0.72, lead=L.get("lead", 1.24))


def line_top(sh, rows=2):
    """Where the sung lines' zone begins: everything else stands above it."""
    if sh.id == "cinema":
        return sh.h * (1 - _bars(sh)[1]) - sh.u * 0.04
    return sh.y1 - sh.em(sh.look["line"]) * (0.98 + sh.look.get("lead", 1.24) * (rows - 1)) - sh.u * 0.075


def _sung_top(sh, blk):
    if sh.id != "cinema":
        return sh.y1 - blk.h
    y0 = sh.h * (1 - _bars(sh)[1])
    return y0 + (sh.h * _bars(sh)[1] - blk.h) / 2 if sh.kind != "tall" else y0 + sh.u * 0.045


def asides(sh, rows, lines):
    """HERESY 3574: where timing.placed's asides stand: [(block, its top, from, to)], in the look's own letter at two thirds of its size, over whatever is
    sung under them (lines: [(text, from, to)]) and on the picture, not in the cinema look's black bar."""
    out = []
    for r in rows:
        a, b = float(r["start"]), float(r["end"])
        full = _line_block(sh, r["text"])
        blk = Block(_clean(r["text"]), full.stack, sh.em(sh.look["line"]) * 0.66, (sh.x1 - sh.x0) * (0.86 if sh.kind == "wide" else 1.0), 3 if sh.kind != "wide" else 2, 0.8,
                    lead=sh.look.get("lead", 1.24))
        top = min([_sung_top(sh, _line_block(sh, t)) for t, x, y in lines if x < b and y > a] + [line_top(sh, 1) + sh.u * 0.075])
        if sh.id == "cinema":
            top = min(top, sh.h * (1 - _bars(sh)[1]))
        out.append((blk, top - sh.u * 0.03 - blk.h, a, b))
    return out


def aside(sh, blk, y, a, b):
    left = sh.id == "column"
    al = ("r" if blk.rtl else "l") if left else "c"
    x = (sh.x1 - sh.u * 0.032 if blk.rtl else sh.x0 + sh.u * 0.032) if left else sh.w / 2
    cx = sh.w / 2 if al == "c" else (x - blk.w / 2 if al == "r" else x + blk.w / 2)
    sh.rect(cx - blk.w / 2 - sh.u * 0.03, y, blk.w + sh.u * 0.06, blk.h, a, b, "000000", 0.3, (180, 200), layer=0, blur=sh.u * 0.04)
    sh.text(blk, x, y, a, b, sh.look["ink"], al, (180, 200), 0, True, 0.12, part="aside")


def sung(sh, text, a, b, spans=None):
    L, k = sh.look, sh.id
    blk = _line_block(sh, text)
    y = _sung_top(sh, blk)
    left = k == "column"
    al = ("r" if blk.rtl else "l") if left else "c"
    x = (sh.x1 - sh.u * 0.032 if blk.rtl else sh.x0 + sh.u * 0.032) if left else sh.w / 2
    fade = (180, 200)
    if k == "column":
        sh.rect(sh.x1 - sh.u * 0.008 if blk.rtl else sh.x0, y, sh.u * 0.008, blk.h, a, b, L["accent"], 0, fade, layer=2)
    if k in ("strict", "column", "stave", "poster"):     # the same soft dark under the line
        cx = sh.w / 2 if al == "c" else (x - blk.w / 2 if al == "r" else x + blk.w / 2)
        sh.rect(cx - blk.w / 2 - sh.u * 0.03, y, blk.w + sh.u * 0.06, blk.h, a, b, "000000", 0.3, fade, layer=0, blur=sh.u * 0.04)
    sh.text(blk, x, y, a, b, L["ink"], al, fade, 0, True, part="line", words=spans, dim=0.36, accent=L["accent"])
    if spans and k == "stave":                           # a note's head over the word being sung
        n = 0
        for i, line in enumerate(blk.lines):
            ws = line.split()
            x0 = x - blk.widths[i] / 2
            if not _mixed(line):
                for j, w in enumerate(ws):
                    pre = blk.stack.width(" ".join(ws[:j]) + (" " if j else ""), blk.em)
                    wc = pre + blk.stack.width(w, blk.em) / 2
                    cx = x0 + blk.widths[i] - wc if blk.rtl else x0 + wc
                    s, e = spans[n + j][1], spans[n + j][2]
                    sh.oval(cx, y + blk.base(i) - blk.em * 1.06, blk.em * 0.17, blk.em * 0.12, max(a, s), min(b, max(e, s + 0.12)), L["accent"], tilt=20)
            n += len(ws)


def word_spans(r, a, b):
    """A line's words as [(word, from, to)] in the song's time, and how many Whisper timed; ([], 0) when it timed none (a guessed line, or tokens that
    do not line up with the words): the caller shows the line whole."""
    import timing
    tt = r.get("tt") if not r.get("guessed") else None
    if not tt or not any(tt) or any(_script(c) == "cjk" for c in str(r.get("text") or "")):
        return [], 0
    rr = dict(r, text=_clean(r["text"]))
    n = 0
    depth = 0
    for m in re.finditer(r"\S+", rr["text"]):              # as timing._word_times counts them
        w = m.group(0)
        inside = depth > 0 or w.startswith("(")
        depth = max(0, depth + w.count("(") - w.count(")"))
        n += 0 if inside else len(timing.norm(re.sub(r"\([^)]*\)", "", w)).split())
    if n != len(tt):
        return [], 0
    ws = timing._word_times(rr)
    out = []
    for i, (w, s) in enumerate(ws):
        e = ws[i + 1][1] if i + 1 < len(ws) else min(b, float(r["end"]) + 0.05)
        out.append((w, max(a, float(s)), max(float(s) + 0.08, float(e))))
    return out, sum(1 for x in tt if x)


def sections_of(shots):
    """Where a section of the song begins, by the plan's shots: [(second, name)]."""
    out, last = [], None
    for s in shots or []:
        n = re.split(r"\s*[-–—:|,;(]\s*", str(s.get("section") or "").strip("[] "))[0] if s.get("section") else ""
        if s.get("section") != last and n:
            out.append((float(s["t0"]), n))
        last = s.get("section")
    return out


def spans(end, parts, title=True):
    """When the title's parts stand, in seconds: {part: (from, to)}; a clip too short for a part goes without it."""
    out, parts = {}, set(parts)
    if not title:
        parts -= {"card", "lower", "end"}
    c1 = min(5.0, max(1.5, end * 0.5))
    if "card" in parts:
        out["card"] = (0.4, c1)
    e0 = max(end - 7.0, (c1 if "card" in parts else 0.0) + 0.3)
    if "end" in parts and end - e0 >= 2.0:
        out["end"] = (e0, end - 0.15)
    if "lower" in parts:
        if "card" not in parts:
            out["lower"] = (1.0, min(8.0, max(2.0, end * 0.6)))
        else:                                             # the card has said it: once more on the way out, as a music channel does
            b = out["end"][0] - 1.0 if "end" in out else end - 1.0
            if b - 7.0 > c1 + 4:
                out["lower"] = (b - 7.0, b)
    return out


def build(look, w, h, end, title="", author="", verse="", credits="", rows=None, sections=None, parts=PARTS0, titles=True, lyrics=False, words=False, fonts=None,
          at=None):
    """The clip's words dressed by a look: {ass, faces, boxes, titles (the parts drawn), lines, timed, whole, heard}: of the sung lines, timed were lit
    word by word and whole were shown as lines. fonts: {titles, lyrics: Face} of the user's own. HERESY 3513: at, a part's own (from, to) in place of
    spans()'s (a reel's title stands from its first moments and goes)."""
    if look not in LOOKS:
        raise ValueError("no such look of the titles")
    sh = Sheet(w, h, look, fonts)
    got = {"titles": [], "lines": 0, "timed": 0, "whole": 0, "heard": 0}
    title, sub = _clean(title), " · ".join(x for x in (_clean(author), _clean(verse)) if x)
    foot = line_top(sh) if lyrics or look == "cinema" else sh.y1
    if look == "cinema" and (titles or lyrics):
        top, low = _bars(sh)
        sh.rect(-4, -4, w + 8, h * top + 4, 0.0, end + 1, "000000", 0, (0, 0), layer=1)
        sh.rect(-4, h * (1 - low), w + 8, h * low + 4, 0.0, end + 1, "000000", 0, (0, 0), layer=1)
    small, lines = [], []                                 # HERESY 3574: the unheard runs above the sung line, and the titles above both
    if lyrics:
        import timing
        rows, over, _ = timing.placed([r for r in rows or [] if _clean(r.get("text"))], end)   # a line with no time of its own stands with its neighbour
        for i, r in enumerate(rows):
            a, b = max(0.0, float(r["start"]) - 0.1), float(r["end"]) + 0.3
            if i + 1 < len(rows):
                b = min(b, float(rows[i + 1]["start"]) - 0.05)
            lines.append((r, a, min(b, end)))
        small = asides(sh, over, [(_clean(r["text"]), a, b) for r, a, b in lines])
        got["lines"] = got["whole"] = len(small)
    above = lambda a, b: min([foot] + [y - sh.u * 0.03 for _, y, x0, x1 in small if x0 < b and x1 > a])   # noqa: E731
    own, at = at or {}, spans(end, parts if titles else (), bool(title))
    at = {k: own.get(k, v) for k, v in at.items()}
    if "card" in at:
        card(sh, title, sub, *at["card"], above(*at["card"]))
        got["titles"].append("card")
    if "lower" in at:
        lower(sh, title, sub, *at["lower"], above(*at["lower"]))
        got["titles"].append("lower")
    if "end" in at:
        cr = [x for x in str(credits or "").splitlines() if x.strip()]
        card(sh, title, sub, *at["end"], sh.y1 if not lyrics else above(*at["end"]), True, cr[:12])
        got["titles"].append("end")
    if titles and "marker" in parts:
        busy = [at[k] for k in ("card", "end") if k in at]
        for t, name in sections or []:
            a, b = max(0.2, t), min(end - 0.2, max(0.2, t) + 2.8)
            if b - a > 1 and not any(a < y and b > x for x, y in busy):
                marker(sh, name, a, b)
                got["titles"].append("marker")
    for r, a, b in lines:
        if b - a < 0.3:
            continue
        ws, n = word_spans(r, a, b) if words else ([], 0)
        sung(sh, _clean(r["text"]), a, b, ws or None)
        got["lines"] += 1
        got["heard"] += n
        got["timed" if ws else "whole"] += 1
    for x in small:
        aside(sh, *x)
    return dict(got, ass=sh.out(), faces=sorted(sh.faces, key=lambda f: str(f.path)), boxes=sh.boxes, safe=(sh.x0, sh.y0, sh.x1, sh.y1))


def lay(faces, into):
    """The fonts of these faces copied into libass's folder."""
    into = Path(into)
    into.mkdir(parents=True, exist_ok=True)
    for f in faces:
        (into / f.path.name).write_bytes(f.data)


def user_face(path, family):
    return _user(str(path), family)


# ---- the still previews
SIZES = {"16:9": (1280, 720), "9:16": (720, 1280), "1:1": (960, 960), "4k": (1280, 720), "tg": (1280, 720)}


def still(kit, look, part="card", shape="16:9", src=None, title="", author="", verse="", credits="", line="", section="chorus", fonts=None, width=None):
    """A JPEG of one part of a look over a picture (the take's cover, else a quiet test ground), drawn by the same libass; kept by what it shows: its path."""
    from PIL import Image
    if look not in LOOKS or part not in PARTS + ("line",):
        raise ValueError("no such look of the titles")
    W, H = SIZES.get(shape) or SIZES["16:9"]
    kit, src = Path(kit), Path(src) if src else None
    width = width or (640 if W >= H else 360)
    mtime = src.stat().st_mtime_ns if src and src.is_file() else 0
    me = Path(__file__).stat().st_mtime_ns
    key = hashlib.sha256(repr((me, look, part, W, H, width, str(src), mtime, title, author, verse, credits, line, section,
                               sorted((k, str(f.path)) for k, f in (fonts or {}).items()))).encode()).hexdigest()[:24]
    out = kit / "cache" / "titlelooks" / (key + ".jpg")
    if out.is_file():
        return out
    ws = _clean(line).split()
    row = {"start": 0.2, "end": 9.0, "text": " ".join(ws)}
    b = build(look, W, H, 10.0, title, author, verse, credits, [row], [(1.0, section)], (part,) if part in PARTS else (), part != "line", part == "line", False, fonts)
    if part == "line" and ws:                             # the middle word as if it were being sung
        sh = Sheet(W, H, look, fonts)
        if look == "cinema":
            for y0, y1 in ((-4, H * _bars(sh)[0]), (H * (1 - _bars(sh)[1]), H + 4)):
                sh.rect(-4, y0, W + 8, y1 - y0, 0, 11, "000000", 0, (0, 0), layer=1)
        m = max(range(len(ws)), key=lambda i: (len(ws[i]) >= 4, -abs(i - len(ws) // 2)))
        sung(sh, " ".join(ws), 0.0, 10.0, [(w, i * 0.1, i * 0.1 + 0.1) if i < m else (w, 1.0, 9.0) if i == m else (w, 9.5, 9.9) for i, w in enumerate(ws)])
        b = {"ass": sh.out(), "faces": sh.faces}
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="vdlook-") as tmp:
        tmp = Path(tmp)
        if src and src.is_file():
            im = Image.open(src).convert("RGB")
            k = max(W / im.width, H / im.height)
            im = im.resize((max(W, round(im.width * k)), max(H, round(im.height * k))), Image.LANCZOS)
            im = im.crop(((im.width - W) // 2, (im.height - H) // 2, (im.width - W) // 2 + W, (im.height - H) // 2 + H))
        else:
            g = Image.new("RGB", (2, 3))
            g.putdata([(86, 98, 122), (58, 66, 92), (128, 112, 104), (84, 78, 92), (44, 42, 52), (30, 32, 42)])
            im = g.resize((W, H), Image.BICUBIC)
        im.save(tmp / "in.png")
        (tmp / "t.ass").write_text(b["ass"], encoding="utf-8")
        lay(b["faces"], tmp / "fonts")
        at = {"end": 7.0, "marker": 2.4}.get(part, 3.2)
        p = subprocess.run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-framerate", "5", "-t", "10", "-i", "in.png", "-vf",
                            f"trim=start={at},subtitles=t.ass:fontsdir=fonts,scale={width}:-2:flags=lanczos", "-frames:v", "1", "-q:v", "3", "out.jpg"],
                           cwd=str(tmp), capture_output=True, text=True, timeout=60, encoding="utf-8", errors="replace")
        if p.returncode != 0 or not (tmp / "out.jpg").is_file():
            raise RuntimeError("ffmpeg, the look's still: " + failwords.cause(p.stderr, "no output", code=p.returncode))
        part_f = out.with_suffix(f".{id(b):x}.part")
        part_f.write_bytes((tmp / "out.jpg").read_bytes())
        part_f.replace(out)
    return out
