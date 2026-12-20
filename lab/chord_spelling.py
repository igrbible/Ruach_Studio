"""HERESY 3099 (PLAN «Аккорды набора — по тональности (A# → B♭ в бемольных)», 22.11.2026): SheetSage2 (our GGUF, yue-transcribe) names every
chord root with a sharp, in any key: over P1's 105 475 sheets 3.03 million roots against 7 flats. The song model reads them beside the base's
key-aware flats and mixes the two (C##m, F##dim7). Here a sheet's chord symbols are spelled by its key signature, mechanically, the sound
unchanged: in a key whose signature has flats (F, Bb, Eb, Ab, Db, Gb, Cb and their relative minors) a root or slash bass written with a sharp
becomes the flat of the same pitch (A# → Bb, D#m6 → Ebm6, G#maj7/B# → Abmaj7/C, E# → F, C## → D); a key with sharps keeps its sharps, and C
and Am, which have neither, are left as written. The key is followed as the sheet sets it: the header's K:, a voice's own K: line and an
inline [K:…]. Only a quoted name the native dialect knows as a chord (abc_tools.CHORD) is touched; notes, rests, bars and every other
character stay as they were.

    respell(text) -> (text, changed)      check(before, after) -> [] or what differs
    python3 chord_spelling.py IN.abc OUT.abc
"""
from pathlib import Path
import re
import sys

import abc_tools as A

FLAT = ("C", "Db", "D", "Eb", "E", "F", "Gb", "G", "Ab", "A", "Bb", "B")
PARTS = re.compile(r"(?P<root>[A-G](?:##|bb|#|b)?)(?P<quality>[^/]*)(?:/(?P<bass>[A-G](?:##|bb|#|b)?))?")
BODY = re.compile(r'"(?P<chord>[^"\n]*)"|\[K:(?P<key>[^\]\n]+)\]')
VOICE = re.compile(r"V:\s*(\S+)\s*")                    # a voice's own line in the body, "V: Vocal" (the header's definitions say more)


def pitch_class(name):
    m = re.fullmatch(r"([A-G])(##|bb|#|b)?", name)
    return (A.NATURAL[m.group(1)] + {"##": 2, "#": 1, "b": -1, "bb": -2}.get(m.group(2) or "", 0)) % 12


def flat_key(key):
    """True for a key whose signature has flats; a key the dialect does not know is left alone (False)."""
    return A.KEYS.get(str(key or "").strip(), 0) < 0


def respell_name(name, flat):
    return FLAT[pitch_class(name)] if flat and "#" in name else name


def respell_chord(chord, flat):
    """One chord symbol as the key spells it; anything that is not a native chord name, as it was."""
    if not flat or not A.CHORD.fullmatch(chord):
        return chord
    m = PARTS.fullmatch(chord)
    if not m:
        return chord
    out = respell_name(m.group("root"), True) + m.group("quality")
    return out + ("/" + respell_name(m.group("bass"), True) if m.group("bass") else "")


def respell(text):
    """The sheet with its chord symbols spelled by the key, and how many changed."""
    keys, default, voice, changed, out = {}, None, None, 0, []
    for line in text.split("\n"):
        v = VOICE.fullmatch(line)
        if line.startswith("K:"):
            k = line[2:].strip()
            if voice is None:                             # the header's key: every voice's
                default, keys = k, {}
            else:
                keys[voice] = k
            out.append(line)
            continue
        if v:
            voice = v.group(1)
            out.append(line)
            continue
        if re.match(r"[A-Za-z]:", line) or line.startswith("%"):
            out.append(line)
            continue
        state = {"key": keys.get(voice, default)}

        def one(m):
            nonlocal changed
            if m.group("key") is not None:
                state["key"] = m.group("key").strip()
                if voice is not None:
                    keys[voice] = state["key"]
                return m.group(0)
            new = respell_chord(m.group("chord"), flat_key(state["key"]))
            if new != m.group("chord"):
                changed += 1
            return '"' + new + '"'
        out.append(BODY.sub(one, line))
    return "\n".join(out), changed


def check(before, after):
    """What a respelling changed beyond the spelling of its chords: [] when nothing. The text outside the quotes the same, every chord the same
    pitch classes and quality, and the sheet's sounding notes, meters and keys the same by abc_tools' own reading."""
    why = []
    strip = lambda t: BODY.sub(lambda m: '""' if m.group("chord") is not None else m.group(0), t)   # noqa: E731
    if strip(before) != strip(after):
        why.append("text outside the chord symbols differs")
    a, b = [m.group("chord") for m in BODY.finditer(before) if m.group("chord") is not None], [m.group("chord") for m in BODY.finditer(after) if m.group("chord") is not None]
    if len(a) != len(b):
        why.append(f"{len(a)} chord symbols became {len(b)}")
    for x, y in zip(a, b):
        if x == y:
            continue
        mx, my = PARTS.fullmatch(x), PARTS.fullmatch(y)
        if not (mx and my and pitch_class(mx.group("root")) == pitch_class(my.group("root")) and mx.group("quality") == my.group("quality")
                and bool(mx.group("bass")) == bool(my.group("bass")) and (not mx.group("bass") or pitch_class(mx.group("bass")) == pitch_class(my.group("bass")))):
            why.append(f"{x} became {y}")
    try:
        sa = A.parse(before)
    except A.AbcError:
        return why                                        # a sheet the dialect does not read: the text and chord checks above stand
    try:
        cmp = A.compare(sa, A.parse(after))
        if not cmp["match"]:
            why.append(f"the notes differ: {cmp['differences'][:2]}")
    except A.AbcError as e:
        why.append(f"the respelled sheet does not read: {e}")
    return why


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__.rsplit("\n\n", 1)[-1])
    src = Path(sys.argv[1]).read_text(encoding="utf-8")
    out, n = respell(src)
    bad = check(src, out)
    if bad:
        sys.exit("refused: " + "; ".join(bad))
    with open(sys.argv[2], "x", encoding="utf-8") as f:
        f.write(out)
    print(f"{n} chord symbols respelled")
