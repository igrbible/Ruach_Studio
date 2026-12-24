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
