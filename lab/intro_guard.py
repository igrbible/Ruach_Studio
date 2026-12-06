"""HERESY 3282 (Viktor 04.12.2026, on a tester's «режет обрывками звук в начале»: «„Обрывки в начале", я уверен, это да, партитура … Да, можно
добавить сторожа и расширение интро одним ключевым аккордом.»): the score's guard over a torn intro, and its fix. The page's heresy-abc.js
(introGuard, introFill) is the same rule and the same fill, word for word (lab/test_intro_guard_3282.py holds the two to each other).

What it reads. A torn opening is written in the score before any note is sung (recipe 02.12, sections 13–14): in the lead-in, before the
voice's first note, the instruments play a riff and then stop dead — a note held or a rest — for two seconds or so, and again, and again,
every bar or two; the music half (AR) follows such a plan literally, its drums stopping with the line, and the sound tears: riff, near
silence, riff. The sound alone cannot tell such an opening from a quiet one (holes.py, 14.1), so the guard reads the score:

    a TEAR      the Ins line starts no new note for STILL_S seconds or more (held or resting), right after a riff: the RIFF gaps
                before it each at most a quarter note
    FLAGGED     in the lead-in's first WINDOW_S seconds (from the Ins line's first note; the lead-in at least LEAD_S long): TEARS
                tears or more, SAME of them about as long as each other (within SAME_TOL: the same gap repeated), their stillness
                at least SHARE of the window

Calibrated 04.12.2026 (heresy/MISC/claude-arc/day-2026-12-04/intro-guard): a tester's four «own synth» scores of round 5 (the dark openings
56 · 40 · 31 · 17 %) are all flagged; of the Library's other 1862 distinct scores it flags 6 of 105 given scores (5.7 %: covers,
transcriptions, MIDI) and 161 of 1757 plans the models wrote (9.2 %). A slow intro of held notes has no riff before its stillness and is
never a tear.

The fix (off unless asked): every tear of the lead-in (the whole lead-in, not only its first 30 s) is filled with the song's key chord:
the held note keeps its place and pitch but lasts one pulse (the riff's own: the middle of its gaps, at least an eighth), and the
stillness after it, up to the next note, plays the tonic triad (root, third, fifth, third…) at that pulse, in the octave of the held note.
The Ins line is one note at a time in this dialect, so the chord is spelled at the riff's pulse, not held as a block. Bars, meter, the
riff, every chord symbol and the whole Vocal line stay as they were; an Ins line no tear touches stays byte for byte."""
import re
from fractions import Fraction

import abc_tools as A

WINDOW_S = 30.0
STILL_S = 1.4
RIFF = 3
TEARS = 3
SAME = 3
SAME_TOL = 0.2
SHARE = 0.12
LEAD_S = 20.0
PASSES = 8
MODES_MINOR = ("m", "min", "dor", "phr", "aeo", "loc")


def tonic(key):
    """the key's tonic as a pitch class and whether its triad is minor ("D#m" -> 3, True); None for a key it cannot name"""
    m = re.fullmatch(r"\s*([A-G])(#|b)?\s*([A-Za-z]*)\s*", key or "")
    if not m:
        return None
    pc = (A.NATURAL[m.group(1)] + {"#": 1, "b": -1}.get(m.group(2) or "", 0)) % 12
    mode = m.group(3).lower()
    if mode and mode not in MODES_MINOR + ("maj", "major", "ion", "mix", "lyd", "minor"):
        return None
    return pc, mode in MODES_MINOR + ("minor",)


def _units(score):
    L = score.unit.denominator
    u = lambda q: int(q * L / 4)    # noqa: E731
    ins = [[u(n[0]), n[1], u(n[2])] for n in sorted(score.voices["Ins"].notes, key=lambda n: n[0])]
    voc = [u(n[0]) for n in score.voices["Vocal"].notes]
    return L, ins, (min(voc) if voc else None), u(score.voices["Vocal"].time)


def _tears(ins, end, L, k):
    """the riff→stillness spans before `end`: [index of the held note, its start, the next note's start (or end), the riff's pulse]"""
    on = [n[0] for n in ins if n[0] < end] + [end]
    out = []
    for i in range(RIFF, len(on) - 1):
        gap = on[i + 1] - on[i]
        if gap * k < STILL_S:
            continue
        gaps = [on[j + 1] - on[j] for j in range(i - RIFF, i)]
        if all(g <= L / 4 for g in gaps):
            out.append([i, on[i], on[i + 1], sorted(gaps)[len(gaps) // 2]])
    return out


def check(abc):
    """{read, flagged, tears [{bar, at_s, still_s}], share, lead_s, same, key, why}: what the guard sees in the score's lead-in. A score
    the lab's reader refuses is said so (read False, why), never «not torn»."""
    try:
        s = A.parse_abc(str(abc or "").replace("\r", ""))
    except (ValueError, KeyError, IndexError) as e:
        return {"read": False, "flagged": False, "why": str(e)}
    L, ins, voc, total = _units(s)
    k = 60.0 / s.bpm * 4 / L
    key = s.voices["Ins"].keys[0][1]
    out = {"read": True, "flagged": False, "tears": [], "share": 0.0, "lead_s": 0.0, "same": 0, "key": key,
           "rule": {"window_s": WINDOW_S, "still_s": STILL_S, "riff": RIFF, "tears": TEARS, "same": SAME, "share": SHARE, "lead_s": LEAD_S}}
    if not ins:
        return out
    t0 = ins[0][0]
    end = t0 + WINDOW_S / k
    if voc is not None:
        end = min(end, voc)
    if end <= t0:
        return out
    bars = [int(b[0] * L / 4) for b in s.voices["Ins"].bars]
    tears = _tears([n for n in ins if n[0] >= t0], end, L, k)
    lead = (end - t0) * k
    still = [(b - a) * k for _, a, b, _ in tears]
    same = max((sum(1 for y in still if abs(y - x) <= SAME_TOL * x) for x in still), default=0)
    out.update(lead_s=round(lead, 2), share=round(sum(still) / lead, 3) if lead else 0.0, same=same,
               tears=[{"bar": sum(1 for b in bars if b <= a), "at_s": round(a * k, 2), "still_s": round(st, 2)} for (_, a, _, _), st in zip(tears, still)])
    out["flagged"] = lead >= LEAD_S and len(tears) >= TEARS and same >= SAME and sum(still) / lead >= SHARE
    return out


# ---------------------------------------------------------------- the writer (heresy-abc.js writeLine, for the Ins line)

_ACC = {-2: "__", -1: "_", 0: "=", 1: "^", 2: "^^"}


def _spell(pitch, key):
    sig, sharp, pc, best = A.key_accidentals(key), A.KEYS[key] >= 0, pitch % 12, None
    for l in "CDEFGAB":
        for a in range(-2, 3):
            if (A.NATURAL[l] + a) % 12 != pc:
                continue
            sc = (0 if a == sig[l] else 10) + abs(a) + (1 if a < 0 and sharp else 0) + (1 if a > 0 and not sharp else 0)
            if best is None or sc < best[2]:
                best = (l, a, sc)
    l, a, _ = best
    return l, a, (pitch - A.NATURAL[l] - a) // 12 - 1


def _written(l, octave):
    s = l.lower() if octave >= 5 else l
    return s + "'" * max(0, octave - 5) + "," * max(0, 4 - octave)


def _pieces(units):
    out = []
    while units > 0:
        d = next(x for x in (48, 32, 24, 16, 12, 8, 6, 4, 3, 2, 1) if x <= units)
        out.append(d)
        units -= d
    return out


def _clip(notes, a, b):
    return [[max(n[0], a), n[1], min(n[0] + n[2], b) - max(n[0], a), n[0] < a, n[0] + n[2] > b] for n in notes if n[0] < b and n[0] + n[2] > a]


def _key_at(keys, t):
    k = keys[0][1]
    for x in keys:
        if x[0] <= t:
            k = x[1]
    return k


def _write_line(bars, keys, b0, n, notes):
    made = []
    for b in range(b0, b0 + n):
        S, E = bars[b][0], bars[b][0] + bars[b][1]
        key = _key_at(keys, S)
        sig, local, toks, at, events = A.key_accidentals(key), {}, [], S, []
        segs = _clip(notes, S, E)
        for x in segs:
            if x[0] > at:
                events.append([at, None, x[0] - at])
            events.append(x)
            at = x[0] + x[2]
        if at < E:
            events.append([at, None, E - at])
        for ev in events:
            if ev[1] is None:
                toks += ["z" + ("" if q == 1 else str(q)) for q in _pieces(ev[2])]
                continue
            l, a, octave = _spell(ev[1], key)
            accs = ""
            if a != local.get(l, sig[l]):
                accs, local[l] = _ACC[a], a
            parts = _pieces(ev[2])
            for j, q in enumerate(parts):
                toks.append((accs if j == 0 else "") + _written(l, octave) + ("" if q == 1 else str(q)) + ("-" if j < len(parts) - 1 or ev[4] else ""))
        made.append("".join(toks) if segs else "Z")
    out, i = [], 0
    while i < len(made):
        if made[i] != "Z":
            out.append(made[i])
            i += 1
            continue
        j = i
        while j < len(made) and made[j] == "Z":
            j += 1
        r = j - i
        while r > 0:
            out.append("Z4" if r >= 4 else "Z" if r == 1 else f"Z{r}")
            r -= 4
        i = j
    return "|".join(out) + "|"


def _groups(lines):
    cursor, bar, out = (8 if lines[4].startswith("Q:") else 7), 0, []
    while cursor < len(lines):
        while cursor < len(lines) and lines[cursor].startswith("% "):
            cursor += 1
        if cursor >= len(lines):
            break
        g = {"bar0": bar, "at": {}, "n": 0}
        for name in A.VOICES:
            cursor += 1
            while cursor < len(lines) and re.match(r"^(M|K):", lines[cursor]):
                cursor += 1
            n = 0
            for b in lines[cursor][:-1].split("|"):
                z = re.fullmatch(r"Z([2-4])?", b.strip())
                n += int(z.group(1) or 1) if z else 1
            g["at"][name], g["n"] = cursor, n
            cursor += 1
        bar += g["n"]
        out.append(g)
    return out


def fill(abc):
    """{abc, filled, notes, key, chord}: the lead-in's tears filled with the key chord (see above); filled 0 and the score as it was when
    there is none. Raises ValueError for a score the lab's reader refuses, a key it cannot name, or a line it would have to rewrite with
    a key change inside it; what it writes must read back to exactly the notes asked, the Vocal line and the bars untouched."""
    text = str(abc or "").replace("\r", "")
    s = A.parse_abc(text)
    L, ins, voc, total = _units(s)
    k = 60.0 / s.bpm * 4 / L
    end = voc if voc is not None else (ins[0][0] + int(WINDOW_S / k) if ins else 0)
    keys = [[int(t * L / 4), key] for t, key in s.voices["Ins"].keys]
    want, filled, added = [list(n) for n in ins], 0, 0
    for _ in range(PASSES):     # a filled gap is a riff itself: a long note after it, not a tear before, may be one now
        tears = _tears(want, end, L, k)
        if not tears:
            break
        filled += len(tears)
        more = []
        for i, a, b, pulse in tears:
            key = _key_at(keys, a)
            t = tonic(key)
            if t is None:
                raise ValueError(f"the key {key} names no tonic chord")
            pc, minor = t
            pulse = int(max(pulse, max(1, L // 8)))
            held = want[i][1]
            root = held - ((held - pc) % 12)
            tones = [root, root + (3 if minor else 4), root + 7, root + (3 if minor else 4)]
            want[i][2] = min(want[i][2], pulse)
            at, j = a + pulse, 0
            while at < b:
                ln = min(pulse, b - at)
                p = tones[j % len(tones)]
                if not 0 <= p <= 127:
                    raise ValueError(f"the key chord leaves the MIDI range at {p}")
                more.append([at, p, ln])
                at += ln
                j += 1
        added += len(more)
        want = sorted(want + more, key=lambda n: n[0])
    if not filled:
        return {"abc": str(abc), "filled": 0, "notes": 0, "key": keys[0][1], "chord": ""}
    lines = text.rstrip("\n").split("\n")
    bars = [[int(b[0] * L / 4), int(b[1] * L / 4)] for b in s.voices["Ins"].bars]
    for g in _groups(lines):
        a, last = bars[g["bar0"]][0], bars[g["bar0"] + g["n"] - 1]
        b = last[0] + last[1]
        if _clip(want, a, b) == _clip(ins, a, b):
            continue
        if "[K:" in lines[g["at"]["Ins"]]:
            raise ValueError("an Ins line that changes key inside itself is not rewritten")
        lines[g["at"]["Ins"]] = _write_line(bars, keys, g["bar0"], g["n"], want)
    out = "\n".join(lines) + ("\n" if str(abc).endswith("\n") else "")
    back = A.parse_abc(out.replace("\r", ""))
    L2, ins2, _, _ = _units(back)
    if ins2 != want:
        raise ValueError("the filled score does not read back to the notes asked")
    if back.voices["Vocal"].notes != s.voices["Vocal"].notes or back.voices["Vocal"].chords != s.voices["Vocal"].chords or back.voices["Ins"].bars != s.voices["Ins"].bars:
        raise ValueError("the fill moved the voice, a chord symbol or a bar")
    return {"abc": out, "filled": filled, "notes": added, "key": keys[0][1], "chord": _chord_name(keys[0][1])}


def _chord_name(key):
    t = tonic(key)
    m = re.match(r"\s*([A-G](?:#|b)?)", key or "")
    return (m.group(1) + ("m" if t and t[1] else "")) if m and t else ""
