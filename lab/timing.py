"""HERESY 1056: karaoke timing. The lyrics are known; Whisper (with word times) says when each
heard word was sung. The lyric words and the heard words are aligned in order (difflib, accents
and punctuation removed, a near spelling counts); a line takes the time of its first and last
matched words. A line too little of which was heard (under 30 %, or half of a short one) gets a
time between its neighbours, shared by length, and is marked as guessed. Out: JSON rows, LRC, SRT.
"""
import difflib, re
from gloss_core import norm

LANGS = (("el", re.compile(r"[Ͱ-Ͽἀ-῿]")), ("he", re.compile(r"[֐-׿]")),
         ("uk", re.compile(r"[іїєґІЇЄҐ]")), ("ru", re.compile(r"[Ѐ-ӿ]")), ("en", re.compile(r"[A-Za-z]")))


def sung(lyrics):
    """HERESY 1391: the lines that are sung, without the [tags] and the (directions), inline ones too."""
    out = []
    for raw in lyrics.splitlines():
        s = raw.strip()
        if not s or s.startswith(("[", "(")):
            continue
        out.append(re.sub(r"\([^)]*\)|\[[^\]]*\]", " ", s))
    return "\n".join(out)


def language(lyrics):
    """The language Whisper is told, from the script of the sung lines (HERESY 1391: not the [tags] nor the English (directions)
    around Russian words, which had left Whisper to guess); the main one when it holds 60 % of their letters, else None (Whisper decides)."""
    lyrics = sung(lyrics) or lyrics
    counts = {code: len(rx.findall(lyrics)) for code, rx in LANGS}
    if counts["uk"] >= 3 or (counts["uk"] and counts["uk"] >= counts["ru"] * 0.003):   # і ї є ґ inside the Cyrillic
        counts["ru"], counts["uk"] = 0, counts["ru"]
    total = sum(counts.values()) or 1
    code, n = max(counts.items(), key=lambda kv: kv[1])
    return code if n / total >= 0.6 else None   # HERESY 1391: the main language (0.85 before)


# HERESY 3487: Chinese and Japanese are written without spaces, so a whole line was one word, and Whisper's signs never matched it: such a song was
# «heard» at 0 %, its karaoke all guessed. The line's words stay as they are (split at the spaces: every reader of "tt" counts on it); inside the
# alignment a word of such signs is compared sign by sign, and takes the time from its first heard sign to its last
CJK = re.compile(r"([\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\uff66-\uff9f])")


def signs(word):
    """a word as the alignment compares it: itself, or its Chinese and Japanese signs one by one (a Latin run between them stays whole)"""
    return [x for x in CJK.split(word) if x] if CJK.search(word) else [word]


def rows_of(lyrics):
    rows = []
    for raw in lyrics.splitlines():
        s = raw.strip()
        if not s or s.startswith(("[", "(")):
            continue
        toks = norm(re.sub(r"\([^)]*\)", "", s)).split()
        if toks:
            rows.append({"text": s, "toks": toks})
    return rows


def align(whisper, lyrics):
    heard = []                                           # (token, start, end), a word may give two tokens
    for seg in whisper.get("segments", []):
        for w in seg.get("words") or []:
            for word in norm(w["w"]).split():
                for t in signs(word):
                    heard.append((t, w["s"], w["e"]))
    rows = rows_of(lyrics)
    A, B = [t for r in rows for w in r["toks"] for t in signs(w)], [h[0] for h in heard]
    when = [None] * len(A)
    sm = difflib.SequenceMatcher(None, A, B, autojunk=False)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                when[i1 + k] = heard[j1 + k][1:]
        elif tag == "replace":                           # a near spelling, word for word
            for k in range(min(i2 - i1, j2 - j1)):
                if difflib.SequenceMatcher(None, A[i1 + k], B[j1 + k]).ratio() >= 0.6:
                    when[i1 + k] = heard[j1 + k][1:]
    out, at = [], 0
    for r in rows:
        parts = [len(signs(w)) for w in r["toks"]]       # HERESY 3487: how many signs each word has (1, but in Chinese and Japanese)
        n, mine = sum(parts), []
        for k in parts:
            mine.append([x for x in when[at:at + k] if x])
            at += k
        ts = [x for m in mine for x in m]
        share = len(ts) / n
        if share < (0.5 if n <= 3 else 0.3):             # a word or two of a long line: chance, not an anchor
            ts = []
        out.append({"text": r["text"], "start": ts[0][0] if ts else None, "end": ts[-1][1] if ts else None,
                    "heard": round(share, 2), "guessed": not ts, "n": n,
                    "tt": [[round(m[0][0], 2), round(m[-1][1], 2)] if m else None for m in mine]})   # HERESY 1646: each word's time
    last = -1.0                                          # a line earlier than the one before is a false match
    for r in out:
        if r["start"] is not None and r["start"] < last:
            r.update(start=None, end=None, guessed=True)
        elif r["start"] is not None:
            last = r["start"]
    duration = whisper.get("duration") or (heard[-1][2] if heard else 0)
    i = 0
    while i < len(out):                                  # runs of guessed lines, shared by length
        if out[i]["start"] is not None:
            i += 1
            continue
        j = i
        while j < len(out) and out[j]["start"] is None:
            j += 1
        a = out[i - 1]["end"] if i > 0 else 0.0
        b = out[j]["start"] if j < len(out) else duration
        n = sum(r["n"] for r in out[i:j]) or 1
        t = a
        for r in out[i:j]:
            d = (b - a) * r["n"] / n
            r["start"], r["end"] = round(t, 2), round(t + d, 2)
            t += d
        i = j
    for k, r in enumerate(out):                          # an end never runs past the next start
        if k + 1 < len(out) and r["end"] > out[k + 1]["start"]:
            r["end"] = out[k + 1]["start"]
        r.pop("n", None)
    return out


# HERESY 3487 («sing again when words are lost»): when a take's words are lost. Measured 23.12.2026 on 42 songs sung by the model with their lyrics known
# (Whisper on the mix, then with the lyrics as hints, as the lab times a take): 29 had one line unheard at most and two had four or five of some
# fifty; the other eleven, all of 34 lines and more, lost eight lines or more
LOST_LINES, LOST_SHARE = 2, 0.9


def lost(rows):
    """the lines of a timing that no pass heard"""
    return [r["text"] for r in rows if r.get("guessed")]


def merge(base, more):
    """HERESY 1417: base's heard lines kept as they are; a line base only guessed takes more's time when more heard it, it lies between
    base's heard neighbours (half a second of slack), lasts a quarter second a word at least and does not start before the line before it
    ends. Such a line says so (hinted)."""
    out = []
    for i, r in enumerate(base):
        m = more[i] if i < len(more) else None
        if r.get("guessed") and m and not m.get("guessed"):
            lo = next((base[j]["end"] for j in range(i - 1, -1, -1) if not base[j].get("guessed")), 0.0)
            hi = next((base[j]["start"] for j in range(i + 1, len(base)) if not base[j].get("guessed")), float("inf"))
            prev = out[-1]["end"] if out else 0.0
            long_enough = m["end"] - m["start"] >= 0.25 * max(1, m.get("n") or 1)
            if lo - 0.5 <= m["start"] and m["end"] <= hi + 0.5 and long_enough and m["start"] >= prev - 0.2:
                out.append(dict(m, hinted=True))
                continue
        out.append(r)
    return out


def clock_lrc(t):
    return "%02d:%05.2f" % (int(t // 60), t % 60)


def clock_srt(t):
    ms = int(round(t * 1000))
    return "%02d:%02d:%02d,%03d" % (ms // 3600000, ms // 60000 % 60, ms // 1000 % 60, ms % 1000)


def lrc(rows, title=""):
    head = [f"[ti:{title}]"] if title else []
    return "\n".join(head + [f"[{clock_lrc(r['start'])}]{r['text']}" for r in rows]) + "\n"


def _word_times(r):
    """HERESY 1646: [(word, time)] of a line as written: a word at the time Whisper heard its first token; a word unheard, and a choir's (words), in
    between its heard neighbours by its place; a guessed line (or a timing made before 1646) shares its span evenly. Never earlier than the word before."""
    words, depth = [], 0
    for m in re.finditer(r"\S+", r["text"]):
        w = m.group(0)
        inside = depth > 0 or w.startswith("(")
        depth = max(0, depth + w.count("(") - w.count(")"))
        words.append((w, 0 if inside else len(norm(re.sub(r"\([^)]*\)", "", w)).split())))
    tt = r.get("tt") if not r.get("guessed") else None
    if tt is not None and sum(n for _, n in words) != len(tt):
        tt = None                                        # the words and the tokens do not line up: no word's own time
    known, k = {}, 0
    for i, (w, n) in enumerate(words):
        if n and tt and tt[k]:
            known[i] = tt[k][0]
        k += n
    start = r["start"] if r.get("start") is not None else 0.0
    end = r["end"] if r.get("end") is not None and r["end"] > start else start + 2.0
    known.setdefault(0, start)
    out, last = [], start
    for i, (w, _) in enumerate(words):
        if i in known:
            t = known[i]
        else:
            pl = max(j for j in known if j < i)
            nr = [j for j in known if j > i]
            pr, tr = (min(nr), known[min(nr)]) if nr else (len(words), end)
            t = known[pl] + (tr - known[pl]) * (i - pl) / (pr - pl)
        t = max(t, last)
        out.append((w, round(t, 2)))
        last = t
    return out


def word_places(r, even=False):
    """HERESY 3574: every word of a line as written with its moment in the song, [(word, seconds)], none left out: the middle of its own time where Whisper
    heard it; a word unheard, a dash, a choir's (words) go with the word before them. A line none of whose words was timed, or whose words and tokens do
    not line up: None, or with `even` its words shared over its span. Whoever cuts a line in pieces (a shot, an edit of the timeline, the lips) cuts it by this, so that each word is in
    exactly one piece: the name יְהוֹשׁוּעַ, unheard by Whisper, was dropped from the shots and with them from the clip."""
    ws = str(r.get("text") or "").split()
    a, b = float(r["start"]), float(r["end"])
    depth, counts = 0, []
    for w in ws:                                         # as _word_times counts them
        inside = depth > 0 or w.startswith("(")
        depth = max(0, depth + w.count("(") - w.count(")"))
        counts.append(0 if inside else len(norm(re.sub(r"\([^)]*\)", "", w)).split()))
    tt = (r.get("tt") or []) if not r.get("guessed") else []
    if sum(counts) != len(tt) and len(ws) == len(tt):    # a time (or none) a word as written, the dash too
        counts = [1] * len(ws)
    if not any(tt) or sum(counts) != len(tt):
        return [(w, a + (b - a) * (i + 0.5) / len(ws)) for i, w in enumerate(ws)] if even else None
    out, k, at = [], 0, a
    for w, n in zip(ws, counts):
        mine = [x for x in tt[k:k + n] if x]
        k += n
        if mine:
            at = (float(mine[0][0]) + float(mine[-1][1])) / 2
        out.append((w, max(a, min(at, b - (b - a) / 100))))   # inside its line, whose end may have been drawn in to the next one's start
    return out


READ, HURRY = 22.0, 40.0                              # signs a second an unheard line stands for: as one reads at ease, and the fastest that is still read


def placed(rows, end, least=0.3, most=120):
    """HERESY 3574: where a clip writes each line of a song: (cards, asides, left).
    cards: the lines in time order, each at the foot of the picture. A line with no time to be read (Whisper did not hear it and its heard neighbours
    stand close) was left off the picture; it stands with the line before it now, or else with the next, while the two are no longer than `most` signs.
    asides: [{start, end, text, of}], the longer runs, `of` lines each: they had no place at all, and a heard line is never moved for them, so they stand
    above it in smaller type, a card after a card, in the time that follows (the lines and the rests after the run); a run the song leaves no time for
    begins with the line before it. Never two asides at once.
    left: the texts that found no place even so: guessed past the song's end, or squeezed so close to it that nobody could read them. The page says how
    many they are."""
    has = [r for r in rows or [] if str(r.get("text") or "").strip()]
    gone = [r for r in has if r.get("start") is None or r.get("end") is None or r.get("guessed") and end and float(r["start"]) >= end - 0.05]
    skip = {id(r) for r in gone}
    rs = sorted((r for r in has if id(r) not in skip), key=lambda r: float(r["start"]))

    def one(a, b):
        ta, tb = [([None] * len(r["tt"]) if r.get("guessed") else r["tt"]) if r.get("tt") else None for r in (a, b)]
        return dict(a, text=str(a["text"]).strip() + " " + str(b["text"]).strip(), end=max(float(a["end"]), float(b["end"])),
                    guessed=bool(a.get("guessed") and b.get("guessed")), tt=ta + tb if ta and tb else None)

    out, wait, runs = [], [], []                         # wait: squeezed lines on their way to the next one

    def aside():
        """the waiting lines as asides of up to `most` signs, from their own first moment, or if need be from the card before them"""
        for r in wait:
            t = str(r["text"]).strip()
            if r is not wait[0] and len(runs[-1]["text"]) + len(t) < most:
                runs[-1].update(text=runs[-1]["text"] + " " + t, of=runs[-1]["of"] + [t])
            else:
                runs.append({"text": t, "of": [t], "at": float(wait[0]["start"]), "from": float(out[-1]["start"]) if out else float(wait[0]["start"])})

    for i, r in enumerate(rs):
        b = float(r["end"]) + 0.3
        if i + 1 < len(rs):
            b = min(b, float(rs[i + 1]["start"]) - 0.05)
        tight = (min(b, end) if end else b) - (float(r["start"]) - 0.1) < least
        if not tight:
            if wait:
                w = wait[0]
                for x in wait[1:]:
                    w = one(w, x)
                if len(w["text"]) + len(r["text"]) < most:
                    r = one(w, r)
                else:
                    aside()
            out.append(r)
            wait = []
        elif out and not wait and len(out[-1]["text"]) + len(r["text"]) < most:
            out[-1] = one(out[-1], r)
        else:
            wait.append(r)
    if wait:
        aside()

    # The asides stand one after another, each read before the song's end. What does not fit is let go from the end of the song: most often a take cut
    # short, whose last lines were never sung; the asides before them are not hurried for their sake.
    stop, asides = float(end) if end else float("inf"), []
    need = [max(1.0, len(r["text"]) / HURRY) for r in runs]
    while runs:
        last = [stop] * len(runs)                        # when an aside has to be gone for all after it to have their time
        for i in range(len(runs) - 2, -1, -1):
            last[i] = min(stop, last[i + 1] - need[i + 1])
        asides, free = [], 0.0
        for r, to, n in zip(runs, last, need):
            a = max(free, r["at"] if r["at"] + n <= to else max(r["from"], min(r["at"], to - n)))
            free = min(stop, a + max(n, min(max(1.5, len(r["text"]) / READ), to - a)))
            asides.append({"start": round(a, 2), "end": round(free, 2), "text": r["text"], "of": len(r["of"])})
            if a + n > stop + 0.001:
                break
        else:
            break
        gone += [{"text": t} for t in runs.pop()["of"]]
        asides = []
    return out, asides, [str(r["text"]).strip() for r in gone]


def shown(rows, end, least=0.3, most=120):
    """HERESY 3574: the lines at the foot of the picture alone; what stands above them, and what is left off, is in placed()"""
    return placed(rows, end, least, most)[0]


def cues(rows, end):
    """HERESY 3574: the lines as subtitles of a file, never two at once, for an editor takes no overlapping ones: an aside is written over the line sung
    under it, which is given again with each aside that stands above it."""
    cards, asides, _ = placed(rows, end)
    cards = [dict(r) for r in cards]
    for i, r in enumerate(cards):                        # a line of no length with room after it: seen, as the clip shows it
        if float(r["end"]) - float(r["start"]) < 0.3:
            r["end"] = min(float(r["end"]) + 0.3, float(cards[i + 1]["start"]) if i + 1 < len(cards) else float("inf"), end or float("inf"))
    if not asides:
        return cards
    main = [[float(r["start"]), float(r["end"]), str(r["text"]).strip()] for r in cards]
    for x, y in zip(main, main[1:]):
        x[1] = min(x[1], y[0])
    main = [x for x in main if x[1] > x[0]]
    over = [[r["start"], r["end"], r["text"]] for r in asides]
    marks = sorted({round(t, 2) for x in main + over for t in x[:2]})
    out = []
    for a, b in zip(marks, marks[1:]):
        t = [next((x[2] for x in lane if x[0] <= (a + b) / 2 < x[1]), "") for lane in (over, main)]
        if not any(t):
            continue
        if out and out[-1]["t"] == t and abs(out[-1]["end"] - a) < 0.005:
            out[-1]["end"] = b
        else:
            out.append({"start": a, "end": b, "t": t})
    i = 0
    while i < len(out):                                  # a blink between two changes: its time goes to a neighbour, when they show all it has
        r = out[i]
        beside = [x for x, touch in ((out[i - 1] if i else None, i and abs(out[i - 1]["end"] - r["start"]) < 0.005),
                                     (out[i + 1] if i + 1 < len(out) else None, i + 1 < len(out) and abs(out[i + 1]["start"] - r["end"]) < 0.005)) if touch]
        if r["end"] - r["start"] < 0.3 and all(not x or any(x == y["t"][k] for y in beside) for k, x in enumerate(r["t"])):
            if beside[0]["end"] <= r["start"] + 0.005:
                beside[0]["end"] = r["end"]
            else:
                beside[0]["start"] = r["start"]
            out.pop(i)
        else:
            i += 1
    return [{"start": r["start"], "end": r["end"], "text": "\n".join(x for x in r["t"] if x)} for r in out]


def lrc_words(rows, title=""):
    """HERESY 1646: the enhanced LRC, a time on every word (players that sing along light each word as it is sung)"""
    head = [f"[ti:{title}]"] if title else []
    return "\n".join(head + [f"[{clock_lrc(r['start'])}]" + " ".join(f"<{clock_lrc(t)}>{w}" for w, t in _word_times(r)) for r in rows]) + "\n"


def srt(rows):
    out = []
    for k, r in enumerate(rows, 1):
        end = r["end"] if r["end"] > r["start"] else r["start"] + 2
        out.append(f"{k}\n{clock_srt(r['start'])} --> {clock_srt(end)}\n{r['text']}\n")
    return "\n".join(out)


# ---- DAW Ф1 · 01's tail (the DAW vision of 28.11.2026: «Слова (строки и слоги по таймингу Whisper)… страница говорит, где тайминг угадан»; the
# gap map's critic of 02.12.2026: «snap guessed lines to section bounds and rests»): where Whisper's VAD is deaf on singing, a run of lines it did
# not hear is placed by the take's sections and the voice's rests instead of an even share between its heard neighbours. Asked by the DAW alone
# (POST /timing/sections); the karaoke's timing, its LRC and SRT are align()'s as before.
REST = 0.25                                          # seconds of quiet the voice takes a breath in, at least
VOICED_MIN = 0.15                                    # a voiced stretch shorter than this is a click or a breath, not a phrase


def voiced(path, hop=0.02):
    """[[on, off]] where the voice sounds in a vocal stem: its level every hop seconds over max(−45 dBFS, its loud end − 35 dB), gaps under REST
    closed, stretches under VOICED_MIN dropped."""
    import numpy as np
    import soundfile as sf
    x, sr = sf.read(str(path), dtype="float32", always_2d=True)
    x = x.mean(axis=1)
    h = max(1, int(sr * hop))
    n = len(x) // h
    if n == 0:
        return []
    rms = np.sqrt(np.mean(x[:n * h].reshape(n, h) ** 2, axis=1) + 1e-12)
    db = 20 * np.log10(rms)
    on = db > max(-45.0, float(np.percentile(db, 95)) - 35.0)
    out, start = [], None
    for i, v in enumerate(on):
        if v and start is None:
            start = i
        elif not v and start is not None:
            out.append([start * hop, i * hop])
            start = None
    if start is not None:
        out.append([start * hop, n * hop])
    merged = []
    for a, b in out:
        if merged and a - merged[-1][1] < REST:
            merged[-1][1] = b
        else:
            merged.append([a, b])
    return [[round(a, 3), round(b, 3)] for a, b in merged if b - a >= VOICED_MIN]


def by_sections(rows, sections, stretches, duration):
    """The timing rows with each run of guessed lines placed inside the sections that span its hole (a section counts when a second of it lies
    in the hole), each line starting where the voice comes back after a rest (the onset of a voiced stretch nearest its share of the span by its
    words, never before the line before it), ending where the next starts or the voice last falls quiet in the span; such a line keeps its
    "guessed" and says "placed": "sections". A heard line is never moved; a hole with no rest of the voice in it keeps its even share."""
    import copy
    out = copy.deepcopy(rows)
    secs = sorted([float(s[0]), float(s[1])] for s in sections or [] if len(s) >= 2 and float(s[1]) > float(s[0]))
    i = 0
    while i < len(out):
        if not out[i].get("guessed"):
            i += 1
            continue
        j = i
        while j < len(out) and out[j].get("guessed"):
            j += 1
        a = out[i - 1]["end"] if i > 0 and out[i - 1].get("end") is not None else 0.0
        b = out[j]["start"] if j < len(out) and out[j].get("start") is not None else duration
        span = [s for s in secs if min(s[1], b) - max(s[0], a) >= 1.0]
        lo, hi = (max(a, span[0][0]), min(b, span[-1][1])) if span else (a, b)
        ons = [st[0] for st in stretches if lo - 0.05 <= st[0] < hi - 0.3]
        if hi - lo < 0.5 or not ons:
            i = j
            continue
        words = [max(1, len(r.get("tt") or []) or len(str(r.get("text", "")).split())) for r in out[i:j]]
        total, cum, prev, starts = sum(words), 0, lo - 1.0, []
        for w in words:
            want = lo + (hi - lo) * cum / total
            cand = [t for t in ons if t >= prev + 0.3]
            t = min(cand, key=lambda t: abs(t - want)) if cand else max(prev + 0.3, want)
            starts.append(round(min(t, hi - 0.1), 2))
            prev = starts[-1]
            cum += w
        quiet = max([st[1] for st in stretches if lo < st[1] <= hi + 0.05] or [hi])
        for k, r in enumerate(out[i:j]):
            end = starts[k + 1] if k + 1 < len(starts) else min(hi, max(quiet, starts[k] + 0.25))
            r.update(start=starts[k], end=round(max(end, starts[k] + 0.1), 2), placed="sections")
        i = j
    return out
