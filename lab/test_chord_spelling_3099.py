"""HERESY 3099: chords spelled by the key (lab/chord_spelling.py), over real lines of P1's set (FTW-4.6B-P1-T12full-2026-11-10, our SheetSage2
GGUF's sheets, kept here verbatim): a flat key's sharp roots and slash basses become the flats of the same pitch, a sharp key and C/Am stay byte
for byte, a voice's own K: line and an inline [K:] are followed; nothing but names changes (check, abc_tools' own reading); a refused change is
said. When the prepared set is on this machine, a sample of its sheets the same way. The trainer's cache: a new set takes the spelling with its
first sheet and says so, a set with sheets keeps its sharps, and yue-transcribe's sheet is kept respelled or as written by that (a stand-in
transcriber, no model run).
    python3 lab/test_chord_spelling_3099.py"""
import json
import os
import random
import re
import stat
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import abc_tools as A  # noqa: E402
import chord_spelling as C  # noqa: E402

bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:600] + ")"))
    if not ok:
        bad.append(what)


HEAD = 'X:1\nT:\nM:4/4\nL:1/32\nQ:1/4=73\nV: Vocal clef=treble name="Vocal Melody" snm="Vocal"\nV: Ins clef=treble name="Ins Melody" snm="Inst."\n'

# ---- 1. real lines, a flat key: fma-train-00056-of-00972-28 (K:Bb)
bb = HEAD + "K:Bb\n% verse\nV: Vocal\n" + '"D#6"e4e4z16z4f4|"D#6"f4e8z16z4|"D#6"f4e8z16f4|"D#m6"f4f8z16z4|\n' + "V: Ins\nZ4|\nV: Vocal\n" + \
    '"Cm7"z16"F6"z16|"Cm7"z16"F6"z16|"Cm7"d4f8z4"F6"z8g2z2f4|"Cm7"d4z12"F6"z16|\nV: Ins\ne4c\'4b4b4z4a4d4f4|e4c\'4b4b4z4a4d4f4|Z2|\n'
out, n = C.respell(bb)
check("K:Bb (fma-train-00056-of-00972-28): D#6 → Eb6, D#m6 → Ebm6; Cm7 and F6 as they were; four changed",
      '"Eb6"e4e4z16z4f4|"Eb6"f4e8z16z4|"Eb6"f4e8z16f4|"Ebm6"f4f8z16z4|' in out and '"Cm7"z16"F6"z16|' in out and n == 4 and "#" not in out, (n, out))
check("  nothing else moved (check)", C.check(bb, out) == [], C.check(bb, out))

# ---- 2. real lines, a voice's own K: lines: jamendo-jamendo-be-1543366 (K:Cm, then K:Bm, then K:Fm)
jb = HEAD + "K:Cm\n% intro\nV: Vocal\n" + '"C"z32|\n' + "V: Ins\nD4_D4C,4D4C4C,4C4=B,4|\n% verse\nV: Vocal\nK:Bm\n" + \
    '"Bm"z8B8d4d8d4-|"Bm"d8z24|"G"z8d8c8z4g4-|"G"g8f8e8f4e4-|\n' + "V: Ins\nK:Bm\nZ4|\nV: Vocal\n" + '"F#"z32|\n' + "V: Ins\nZ|\n% chorus\nV: Vocal\nK:Fm\n" + \
    '"Fm"g12a12b8-|\n' + "V: Ins\nK:Fm\nZ|\nV: Vocal\n" + '"C#"d\'8d\'4d\'8d\'8d\'4|"C#maj7"c\'8c\'4c\'12c\'8|"G#maj7/B#"a16a8a8|"Cm"g24z8|\n' + "V: Ins\nZ4|\n"
out, n = C.respell(jb)
check("a voice's own K: lines (jamendo-be-1543366): in Bm, a sharp key, F# stays; in Fm C# → Db, C#maj7 → Dbmaj7, G#maj7/B# → Abmaj7/C",
      '"F#"z32|' in out and '"Db"d\'8' in out and '"Dbmaj7"c\'8' in out and '"Abmaj7/C"a16' in out and n == 3, (n, out))

# ---- 3. real lines, a sharp key and Am stay byte for byte
e = HEAD + "K:E\nV: Vocal\n" + '"A"z8|"G#m"z8|"C#m"z8|"B"z8|\n' + "V: Ins\nZ4|\n"   # jamendo-jamendo-ru-1218680
am = HEAD + "K:Am\nV: Vocal\n" + '"E"z8"Dm/A"z8|"A#6"z8"Dm/F"z8|"Gm6"z12"A7"z4|"Dm"z16|\n' + "V: Ins\nZ4|\n"   # fma-train-00055-of-00972-40
check("K:E (jamendo-ru-1218680): G#m and C#m kept, the sheet byte for byte", C.respell(e) == (e, 0))
check("  K:Am (fma-train-00055-of-00972-40): A#6 kept, as C and Am are (no signature to spell by)", C.respell(am) == (am, 0))

# ---- 4. an inline [K:] change, the header's quotes, a name that is no chord
inl = HEAD + "K:E\nV: Vocal\n" + '"G#m"z8[K:Ab]"G#m"z8|"C#"z16"^text"z16|\n' + "V: Ins\nz8[K:Ab]z8|Z|\n"
out, n = C.respell(inl)
check("an inline [K:Ab] in E: the chord before it kept, after it G#m → Abm and C# → Db; an annotation and the header's quoted names untouched",
      '"G#m"z8[K:Ab]"Abm"z8|"Db"z16"^text"z16|' in out and 'name="Vocal Melody"' in out and n == 2, (n, out))
check("  F##, C##, E#, B# as slash basses in a flat key: G, D, F, C", C.respell_chord("D#/F##", True) == "Eb/G" and C.respell_chord("A#7/C##", True) == "Bb7/D"
      and C.respell_chord("C#/E#", True) == "Db/F" and C.respell_chord("G#/B#", True) == "Ab/C" and C.respell_chord("Bb/D", True) == "Bb/D", C.respell_chord("D#/F##", True))
check("  check says a change of pitch", C.check(bb, bb.replace('"D#6"', '"E6"', 1)) != [])

# ---- 5. a sample of the prepared set's own sheets, when it is here
P1 = HERE.parent / "datasets" / "prepared" / "FTW-4.6B-P1-T12full-2026-11-10" / "_ruach_cache"
if P1.is_dir():
    names = []
    with os.scandir(P1) as it:
        for x in it:
            if x.name.endswith(".full.abc"):
                names.append(x.name)
                if len(names) >= 20000:
                    break
    random.Random(3085).shuffle(names)
    seen = {"flat": 0, "sharp": 0, "changed": 0, "sheets": 0}
    probs = []
    for nm in names[:600]:
        t = (P1 / nm).read_text(encoding="utf-8")
        o, k = C.respell(t)
        seen["sheets"] += 1
        keys = re.findall(r"^K:(\S+)", t, re.M) + re.findall(r"\[K:([^\]]+)\]", t)
        if not any(C.flat_key(x) for x in keys):
            seen["sharp"] += 1
            if o != t:
                probs.append(nm + ": a sheet with no flat key changed")
            continue
        seen["flat"] += 1
        seen["changed"] += k
        why = C.check(t, o)
        if why:
            probs.append(nm + ": " + "; ".join(why))
        if all(C.flat_key(x) for x in keys) and re.search(r'"[A-G](?:##|#)[^"]*"', o):
            probs.append(nm + ": a sharp name left in an all-flat sheet")
    check(f"P1's sheets, 600 of them: those with no flat key byte for byte, the flat ones only renamed (notes the same by abc_tools), no sharp left where every key is flat ({seen})",
          not probs and seen["flat"] > 20 and seen["changed"] > 0, probs[:5])
else:
    print("  (P1's set is not on this machine: its sample skipped)")

# ---- 6. the trainer's cache: a new set takes it, an older set keeps its sharps
try:
    sys.path.insert(0, str(HERE / "trainer"))
    import cache  # noqa: E402
except Exception as x:                                  # noqa: BLE001  a machine without the trainer's packages
    cache = None
    print(f"  (the trainer's cache does not load here: {x}; its part skipped)")
if cache is not None:
    tmp = Path(tempfile.mkdtemp(prefix="chords-by-key-"))
    new, old = tmp / "new", tmp / "old"
    (old / "_ruach_cache").mkdir(parents=True)
    (old / "_ruach_cache" / "t1_ruach.full.abc").write_text(bb)
    check("a set with no sheet yet: by the key, and it says so in its cache", cache.chords_by_key(str(new)) and (new / "_ruach_cache" / cache.BY_KEY).is_file()
          and json.loads((new / "_ruach_cache" / cache.BY_KEY).read_text())["heresy"] == 3099)
    check("  asked again, still by the key (its sheets made since do not turn it)", ((new / "_ruach_cache" / "t1_ruach.full.abc").write_text(bb) or True) and cache.chords_by_key(str(new)))
    check("  a set whose sheets were written before: SheetSage2's sharps, and nothing written", not cache.chords_by_key(str(old)) and not (old / "_ruach_cache" / cache.BY_KEY).exists())
    exe = tmp / "fake-transcribe"
    src = tmp / "sheet.abc"
    src.write_text(bb)
    exe.write_text(f'#!/bin/sh\nwhile [ "$1" ]; do [ "$1" = --out ] && cp "{src}" "$2"; shift; done\n')
    exe.chmod(exe.stat().st_mode | stat.S_IEXEC)
    ok1, _ = cache._transcribe(str(exe), "x.gguf", "x.wav", str(tmp / "a.abc"), "full", "sheetsage2", True)
    ok2, _ = cache._transcribe(str(exe), "x.gguf", "x.wav", str(tmp / "b.abc"), "full", "sheetsage2", False)
    check("yue-transcribe's sheet kept respelled in a set by the key, as written in one that is not",
          ok1 and ok2 and (tmp / "a.abc").read_text() == C.respell(bb)[0] and (tmp / "b.abc").read_text() == bb and not (tmp / "a.abc.part").exists())

print(f"\n{len(bad)} failed" if bad else "\nall passed")
sys.exit(1 if bad else 0)
