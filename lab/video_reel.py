"""HERESY 3513 (Viktor 26.12.2026, after Google Flow Music's and Suno's clips: the five things for the Videographer, the first of them a reel of the
chorus): which 15 to 30 seconds of a song make its reel, and where exactly they begin and end. The processor alone: the take's timing (Whisper's lines),
its lyrics' own section tags, its bar lines (lab/bargrid.py) and its loudness; nothing is made here, videographer.clip(span=…) cuts the picture.

A part is a run of whole sung lines. It begins on the last bar line before its first word (one bar before it at most) and after the last word before
it, else a breath before the word; it ends on the first bar line after its last word and before the next, else where the gap is quietest: never inside
a word. Of the parts the chorus comes first (at least CHORUS of the part sung in a chorus, a hook, a refrain, a drop or a post-chorus); among them the
better score wins: whole sections, repeated lines, loudness over the song's middle, how much of it is sung, how near TARGET it is. A chorus shorter than
LEAST grows by whole lines, after it first, and with none near by the music that follows it. Lines Whisper only guessed have no true time: never the first or the last of a part, and no more than
GUESSED of it while another part exists. All of them guessed: no choice is made (why «guessed») and the playhead says where.

    lines(rows, lyrics)                       the sung lines in time, each with its section, the section's number and which of its kind it is
    listen(audio)                             the sound's level as pick() reads it (ffmpeg, mono, 16 kHz)
    pick(rows, lyrics, seconds, bars, ear)    {"parts": [the chosen one first, five at most], "why": "" | "guessed" | "short" | "none"}
    at(rows, lyrics, seconds, bars, ear, t)   the part that starts at the playhead"""
import re
import subprocess
import failwords

LEAST, MOST, TARGET = 15.0, 30.0, 22.0
CHORUS = 0.6                                             # this much of a part in a chorus makes it a chorus's part
GUESSED = 0.25                                           # of a part's lines, no more were guessed while another part exists
BAR_BEFORE, BAR_AFTER = 3.5, 2.6                         # a bar line at most this far before the first word, after the last one
BREATH, TAIL, GAP = 0.3, 0.8, 0.1                        # without a bar line: before the first word; after the last; a gap too short to cut in
FADE_IN, FADE_OUT = 0.12, (0.15, 1.0)
UNSURE = 0.45                                            # a guessed line beside the cut has no true time (it begins where the one before it ends): this much is left
PARTS = 5
SR = 16000
CHORUSES = re.compile(r"chorus|hook|refrain|\bdrop\b|припев|приспів|прыпеў|פזמון|ρεφρ[εέ]ν|estribillo|ritornello|refr[aã]o|\bcoro\b|サビ|副歌")   # the page's twelve languages
BEFORE = re.compile(r"^(?:pr[eé]|before|перед|пред|перад|vor|προ|קדם|טרום|bサビ|导歌|導歌)")     # a pre-chorus is no chorus


def is_chorus(tag):
    t = str(tag or "").strip().lower()
    return bool(CHORUSES.search(t)) and not BEFORE.match(t)


def tag_name(tag):
    """A section's tag as the lyrics write it, its directions left out («chorus - louder» → «chorus»)."""
    return re.split(r"\s+[-–—]\s*|\s*[:|,;(]", str(tag or "").strip("[] "))[0].strip()


def key(text):
    return re.sub(r"\W+", " ", str(text or "").lower()).strip()


def lines(rows, lyrics, seconds=None):
    """[{i, a, b, text, guessed, tag, part, nth, of}] in time: the timing's rows with a time, each with its section (`part`, the section's place in the
    song, so two choruses one after another are two) and which of its kind it is (`nth` of `of`). The rows are timing.rows_of's of these very lyrics,
    so the lines it leaves out (a choir's «(…)», a line of no word) are left out here too. seconds, the song's length: a line timed past it is cut to it."""
    import timing
    tags, tag, part = [], "", 0
    for raw in str(lyrics or "").splitlines():
        m = re.fullmatch(r"\s*\[([^\]]+)\]\s*", raw)
        if m:
            tag, part = tag_name(m.group(1).strip().lower()), part + 1
        elif timing.rows_of(raw):
            tags.append((tag, part))
    fit = len(tags) == len(rows or [])                   # lyrics changed since they were timed: the lines without their sections
    out = []
    for i, r in enumerate(rows or []):
        a, b = r.get("start"), r.get("end")
        if a is None or b is None or not str(r.get("text") or "").strip():
            continue
        a, b = float(a), min(float(b), float(seconds or b))
        if b <= a:
            continue
        t, p = tags[i] if fit else ("", 0)
        out.append({"i": i, "a": a, "b": b, "text": str(r["text"]).strip(), "guessed": bool(r.get("guessed")), "tag": t, "part": p})
    out.sort(key=lambda x: x["a"])
    kinds = {}
    for x in out:
        k = kinds.setdefault(x["tag"], [])
        if x["part"] not in k:
            k.append(x["part"])
    for x in out:
        x["nth"], x["of"] = kinds[x["tag"]].index(x["part"]) + 1, len(kinds[x["tag"]])
    return out


# ---- the sound
class Ear:
    """The sound's power by hundredths of a second, summed once, so any stretch's level is one subtraction (and a song is a few hundred KB, not its samples)."""
    def __init__(self, y, sr=SR):
        import numpy as np
        y = np.asarray(y, dtype=np.float64)
        k = max(1, sr // 100)
        self.seconds, self.n = len(y) / sr, len(y) // k
        self.sum = np.concatenate([[0.0], np.cumsum((y[:self.n * k].reshape(-1, k) ** 2).mean(axis=1))])
        at = np.arange(0, max(1, self.n - 40), 10)       # 400 ms windows
        to = np.minimum(at + 40, self.n)
        db = 10 * np.log10((self.sum[to] - self.sum[at]) / np.maximum(1, to - at) + 1e-12)
        loud = db[db > -60]
        self.mid = float(np.median(loud)) if len(loud) else -60.0   # the song's own middle, its silence left out

    def db(self, a, b):
        import math
        i, j = (max(0, min(self.n, round(x * 100))) for x in (a, b))
        return 10 * math.log10((self.sum[j] - self.sum[i]) / (j - i) + 1e-12) if j > i else -120.0

    def quiet(self, a, b, w=0.05):
        """The middle of the quietest w seconds in [a, b]; b when there is no room for them."""
        best, at, t = None, b, a
        while t + w <= b + 1e-9:
            v = self.db(t, t + w)
            if best is None or v < best - 1e-6:
                best, at = v, t + w / 2
            t += 0.01
        return at


def listen(audio):
    import numpy as np
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", str(audio), "-map", "0:a:0", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, timeout=600)
    if p.returncode != 0 or len(p.stdout) < 4 * SR:
        raise RuntimeError("ffmpeg, the take's sound: " + failwords.cause(p.stderr, "no sound", code=p.returncode))
    return Ear(np.frombuffer(p.stdout, dtype="<f4"))


# ---- where a part begins and ends
def _bar_length(bars, near):
    around = [b - a for a, b in zip(bars, bars[1:]) if a <= near <= b] or [b - a for a, b in zip(bars, bars[1:])]
    return min(BAR_BEFORE, around[0]) if around else 0.0


def begin(ls, i, bars):
    """(where a part starting with line i begins, "bar" | "breath", the gap before it)."""
    a = ls[i]["a"]
    prev = max([min(x["b"], a - UNSURE) if x["guessed"] else x["b"] for x in ls[:i]] or [0.0])
    gap = a - prev
    if gap <= 0:
        return a, "breath", gap
    low = max(prev + 0.05 if i else 0.0, a - _bar_length(bars, a) - 0.1)
    on = [b for b in bars if low <= b <= a - 0.08]       # nearer, and the fade in would eat the word
    if on:
        return on[-1], "bar", gap if i else 1.0
    return max(0.0, a - min(BREATH, gap / 2)), "breath", gap if i else 1.0


def finish(ls, j, bars, seconds, ear=None):
    """(where a part ending with line j ends, "bar" | "breath", the gap after it)."""
    b = max(x["b"] for x in ls[:j + 1])
    nxt = min(float(seconds), (max(ls[j + 1]["a"], b + UNSURE) if ls[j + 1]["guessed"] else ls[j + 1]["a"]) if j + 1 < len(ls) else float(seconds))
    gap = nxt - b
    if gap <= 0:
        return min(b, float(seconds)), "breath", gap
    on = [x for x in bars if b + 0.15 <= x <= min(nxt - 0.02, b + BAR_AFTER)]
    if on:
        return on[0], "bar", gap
    far = min(nxt - 0.02, b + TAIL)
    if far - b < 0.12:
        return b + gap / 2, "breath", gap
    return (ear.quiet(b + 0.05, far) if ear else far), "breath", gap


# ---- the parts of a song
def _part(ls, i, j, bars, seconds, ear, seen):
    a, on_a, ga = begin(ls, i, bars)
    b, on_b, gb = finish(ls, j, bars, seconds, ear)
    rs, d = ls[i:j + 1], b - a
    in_chorus = sum(x["b"] - x["a"] for x in rs if is_chorus(x["tag"]))
    for x, y in zip(rs, rs[1:]):                         # a break inside a chorus is the chorus's: it never splits it
        if is_chorus(x["tag"]) and is_chorus(y["tag"]):
            in_chorus += max(0.0, y["a"] - x["b"])
    in_chorus += (rs[0]["a"] - a if is_chorus(rs[0]["tag"]) else 0) + (b - rs[-1]["b"] if is_chorus(rs[-1]["tag"]) else 0)
    opens = i == 0 or ls[i - 1]["part"] != ls[i]["part"]
    closes = j == len(ls) - 1 or ls[j + 1]["part"] != ls[j]["part"]
    chorus = min(1.0, in_chorus / d) if d > 0 else 0.0
    again = sum(1 for x in rs if seen[key(x["text"])] > 1) / len(rs)
    loud = ear.db(a, b) - ear.mid if ear else 0.0
    sung = min(1.0, sum(x["b"] - x["a"] for x in rs) / d) if d > 0 else 0.0
    guessed = sum(1 for x in rs if x["guessed"]) / len(rs)
    tagged = any(x["tag"] for x in ls)
    score = 1.2 * again + 0.8 * max(-1.0, min(1.0, loud / 4)) + 0.6 * sung - 3 * guessed - abs(d - TARGET) / 20
    if tagged:
        score += 3 * chorus + (1.0 if opens and is_chorus(rs[0]["tag"]) else 0) - (0 if opens else 0.8) + (0.4 if closes else 0)
    share = {}                                           # what the part is called by: the section most of it is, a chorus counting half as much again
    for x in rs:
        share[x["part"]] = share.get(x["part"], 0.0) + (x["b"] - x["a"]) * (1.5 if is_chorus(x["tag"]) else 1.0)
    head = max(rs, key=lambda x: (share[x["part"]], -x["a"]))
    return {"t0": round(a, 2), "t1": round(b, 2), "seconds": round(b - a, 1), "section": head["tag"], "n": head["nth"] if head["of"] > 1 else 0,
            "words": rs[0]["text"], "lines": len(rs), "chorus": round(chorus, 2), "guessed": round(guessed, 2), "loud": round(loud, 1),
            "score": round(score, 2), "bars": [on_a == "bar", on_b == "bar"], "tight": min(ga, gb) < GAP,
            "edge": rs[0]["guessed"] or rs[-1]["guessed"], "ij": (i, j)}


def _all(ls, bars, seconds, ear):
    seen = {}
    for x in ls:
        seen[key(x["text"])] = seen.get(key(x["text"]), 0) + 1
    out = []
    for i in range(len(ls)):
        for j in range(i, len(ls)):
            if ls[j]["b"] - ls[i]["a"] > MOST:
                break
            out.append(_part(ls, i, j, bars, seconds, ear, seen))
    return out


def _fits(p):
    return LEAST <= p["t1"] - p["t0"] <= MOST


def _played_on(p, ls, bars, seconds, ear):
    """A part too short with no line near enough to join it: played on into the music after it to a bar line (else a quiet place) past LEAST; None when the
    next line comes first."""
    j, t = p["ij"][1], p["t0"] + LEAST
    till = min(float(seconds), ls[j + 1]["a"] - 0.02 if j + 1 < len(ls) else float(seconds), t + BAR_BEFORE)
    if till < t:
        return None
    on = [b for b in bars if t <= b <= till]
    b = on[0] if on else ear.quiet(t, till) if ear and till - t > 0.1 else till
    return dict(p, t1=round(b, 2), seconds=round(b - p["t0"], 1), loud=round(ear.db(p["t0"], b) - ear.mid, 1) if ear else 0.0, bars=[p["bars"][0], bool(on)], tight=False)


def _grown(ls, by, bars, seconds, ear):
    """Each chorus shorter than LEAST, grown by whole lines, after it first and then before it, until it is long enough; with none near, by the music that
    follows it: [its part]."""
    out = []
    for p in sorted({x["part"] for x in ls if is_chorus(x["tag"])}):
        ij = [k for k, x in enumerate(ls) if x["part"] == p]
        i, j = ij[0], ij[-1]
        while (i, j) in by and by[(i, j)]["t1"] - by[(i, j)]["t0"] < LEAST:
            if (i, j + 1) in by and by[(i, j + 1)]["t1"] - by[(i, j + 1)]["t0"] <= MOST:
                j += 1
            elif (i - 1, j) in by and by[(i - 1, j)]["t1"] - by[(i - 1, j)]["t0"] <= MOST:
                i -= 1
            else:
                break
        q = by.get((i, j))
        if q and not _fits(q) and q["t1"] - q["t0"] < LEAST:
            q = _played_on(q, ls, bars, seconds, ear)
        if q and _fits(q):
            out.append(q)
    return out


def _apart(p, chosen):
    return all(min(p["t1"], q["t1"]) - max(p["t0"], q["t0"]) < 0.5 * min(p["seconds"], q["seconds"]) for q in chosen)


def _clean(p, **kw):
    return dict({k: v for k, v in p.items() if k not in ("ij", "edge", "tight")}, **kw)


def pick(rows, lyrics, seconds, bars=(), ear=None):
    """The song's parts for a reel, the chosen one first: {"parts": [{t0, t1, seconds, section, n, words, chorus, loud, how, loudest}], "why"}. how:
    «chorus» (a chorus's part) or «loud» (none could be told); `loudest` on the loudest of all. why: «short», the song is under LEAST and its whole is
    the one part; «guessed», no line has a true time to cut at; «none», no part of LEAST to MOST fits its lines."""
    seconds, bars = float(seconds or 0), sorted(float(b) for b in bars or [])
    ls = lines(rows, lyrics, seconds)
    if 0 < seconds < LEAST:
        return {"parts": [{"t0": 0.0, "t1": round(seconds, 2), "seconds": round(seconds, 1), "section": "", "n": 0, "words": ls[0]["text"] if ls else "", "lines": len(ls),
                           "chorus": 0.0, "guessed": 0.0, "loud": 0.0, "score": 0.0, "bars": [False, False], "how": "whole", "loudest": False}], "why": "short"}
    if not ls or all(x["guessed"] for x in ls):
        return {"parts": [], "why": "guessed"}
    every = _all(ls, bars, seconds, ear)
    by = {p["ij"]: p for p in every}
    fit = [p for p in every if _fits(p) and not p["edge"]]
    short = [p for p in _grown(ls, by, bars, seconds, ear) if not p["edge"] and p["guessed"] <= GUESSED and not p["tight"]]
    if not fit and not short:
        return {"parts": [], "why": "guessed" if any(_fits(p) for p in every) else "none"}
    fit = [p for p in fit if not p["tight"]] or fit      # a cut with no breath to cut in: only when there is no other
    sure = [p for p in fit if p["guessed"] <= GUESSED] or fit
    best = lambda ps: max(ps, key=lambda p: (p["score"], -p["t0"]))   # noqa: E731
    of = [p for p in sure if p["chorus"] >= CHORUS]
    short = short if not of else []
    first = best(of or short or sure)                    # a chorus, whole or grown, before anything else
    out, left = [first], [p for p in sure if p is not first]
    loudest = max(sure, key=lambda p: p["loud"]) if ear and sure else None
    if loudest and _apart(loudest, out):
        out.append(loudest)
    for p in sorted(left, key=lambda p: (-(p["chorus"] >= CHORUS), -p["score"], p["t0"])):
        if len(out) >= PARTS:
            break
        if _apart(p, out):
            out.append(p)
    out = [first] + sorted(out[1:], key=lambda p: p["t0"])   # the chosen one, then the others as the song sings them
    how = lambda p: "chorus" if p["chorus"] >= CHORUS or p in short else "loud"   # noqa: E731
    top = max(out, key=lambda p: p["loud"]) if ear else None
    return {"parts": [_clean(p, how=how(p), loudest=p is top) for p in out], "why": ""}


def at(rows, lyrics, seconds, bars=(), ear=None, t=0.0):
    """The part that starts at the playhead: with the line sung there (or the next one to come within a bar or two), as long as suits; where no line has
    a true time there, at the very second, and to the bar line (else the quietest place) nearest TARGET. The song's last LEAST seconds at the latest."""
    seconds, bars = float(seconds or 0), sorted(float(b) for b in bars or [])
    if seconds < LEAST:
        return dict(pick(rows, lyrics, seconds, bars, ear)["parts"][0], how="hand")
    t = max(0.0, min(float(t), seconds - LEAST))
    ls = lines(rows, lyrics, seconds)
    i = next((k for k, x in enumerate(ls) if x["b"] > t), None)
    if i is not None and ls[i]["a"] - t <= 6.0 and not ls[i]["guessed"]:
        mine = [p for p in _all(ls, bars, seconds, ear) if p["ij"][0] == i and _fits(p)]
        mine = [p for p in mine if not ls[p["ij"][1]]["guessed"]] or mine
        mine = [p for p in mine if not p["tight"]] or mine
        if mine:
            return _clean(max(mine, key=lambda p: (p["score"], p["t1"])), how="hand", loudest=False)
    ends = [b for b in bars if t + LEAST <= b <= min(seconds, t + MOST)]
    goal = min(seconds, t + TARGET)
    b = min(ends, key=lambda x: abs(x - goal)) if ends else ear.quiet(max(t + LEAST, goal - 2), min(seconds, goal + 2)) if ear and goal < seconds else goal
    near = [x for x in ls if x["b"] > t and x["a"] < b]
    return {"t0": round(t, 2), "t1": round(b, 2), "seconds": round(b - t, 1), "section": near[0]["tag"] if near else "", "n": near[0]["nth"] if near and near[0]["of"] > 1 else 0,
            "words": near[0]["text"] if near else "", "lines": len(near), "chorus": 0.0, "guessed": 0.0, "loud": round(ear.db(t, b) - ear.mid, 1) if ear else 0.0,
            "score": 0.0, "bars": [False, bool(ends)], "how": "hand", "loudest": False}


def fades(part, rows):
    """(the fade in, where the fade out begins, its length) in the reel's own seconds: in over FADE_IN (less when the first word comes sooner), out from
    the last word's end to the reel's end, 0.15 to 1 s of it."""
    a, b = float(part["t0"]), float(part["t1"])
    said = [r for r in rows or [] if r.get("start") is not None and r.get("end") is not None and a <= float(r["start"]) and float(r["end"]) <= b + 0.05]
    first = min([float(r["start"]) for r in said] or [a + 1])
    last = max([float(r["end"]) for r in said] or [b - FADE_OUT[1]])
    out = max(FADE_OUT[0], min(FADE_OUT[1], b - last))
    return round(max(0.02, min(FADE_IN, first - a)), 3), round(b - a - out, 3), round(out, 3)


def rows_in(rows, a, b):
    """The sung lines of a..b with every time shifted to the reel's own zero; a line that only looks in from outside is left out."""
    out = []
    for r in rows or []:
        s, e = r.get("start"), r.get("end")
        if s is None or e is None:
            continue
        if not a <= float(s) < b if float(e) <= float(s) else min(float(e), b) - max(float(s), a) < 0.5 * max(0.01, float(e) - float(s)):   # HERESY 3574: a line of no length is in or out by its moment
            continue
        q = dict(r, start=round(max(0.0, float(s) - a), 3), end=round(min(b, float(e)) - a, 3))
        if r.get("tt"):
            q["tt"] = [[round(min(max(float(x), a), b) - a, 3) for x in w[:2]] if w else w for w in r["tt"]]   # a word sung before the part: at its zero
        out.append(q)
    return out


def shots_in(shots, a, b, least=0.6):
    """The plan's shots cut to a..b and shifted to zero: each with `skip`, how far into it the reel starts (its own video plays on from there), `whole`,
    its full length (a video a little short of it is stretched as the clip stretches it), and `i`, its place in the plan. A piece shorter than `least`
    joins its neighbour; `early`: how much sooner than its own start a shot stands for the piece before it (lips wait there for their second)."""
    out = []
    for i, s in enumerate(shots or []):
        x, y = max(a, float(s["t0"])), min(b, float(s["t1"]))
        if y - x > 1e-3:
            out.append(dict(s, t0=x - a, t1=y - a, skip=round(x - float(s["t0"]), 3), whole=float(s["t1"]) - float(s["t0"]), i=i))
    if not out:
        return []
    out[-1]["t1"] = b - a                                # the plan's last shot may end a breath before the song
    while len(out) > 1 and out[0]["t1"] - out[0]["t0"] < least:
        out[1].update(t0=0.0, skip=0.0, early=round(out[1]["t0"], 3))   # the next one from its own first frame, that much longer
        out.pop(0)
    while len(out) > 1 and out[-1]["t1"] - out[-1]["t0"] < least:
        out[-2]["t1"] = out[-1]["t1"]
        out.pop()
    out[0]["t0"] = 0.0
    return out
