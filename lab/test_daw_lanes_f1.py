"""test_daw_lanes_f1.py · 28.11.2026 (Claude, DAW Ф1 · 01): the score's notes laid on the heard beats by bargrid.derive, as its chords are:
each voice apart, a tie one note, a note past the song's end left out, the end of the last one cut at it, none without a score or with a
broken one; and the grid as it was in every other field."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bargrid  # noqa: E402

bad = []


def check(what, ok, got=""):
    print(("ok   " if ok else "FAIL ") + what + ("" if ok else f"  · got {got!r}"))
    if not ok:
        bad.append(what)


def score(vocal, ins, meter="4/4", bpm=120, key="C"):
    """A native two-voice score: `vocal` and `ins` lists of bar bodies in 1/16 units."""
    lines = ["X:1", "T:", f"M:{meter}", "L:1/16", f"Q:1/4={bpm}", 'V: Vocal clef=treble name="Vocal Melody" snm="Vocal"',
             'V: Ins clef=treble name="Ins Melody" snm="Inst."', f"K:{key}"]
    for v, i in zip(vocal, ins):
        lines += ["V: Vocal", v + "|", "V: Ins", i + "|"]
    return "\n".join(lines) + "\n"


# beats drifting 2 % slow (0.51 s a quarter against the score's 0.5): the notes must follow the heard beats, not the score's clock
drift = [round(0.51 * k, 4) for k in range(80)]
hs = {"beats": drift, "strength": [2.0 if k % 4 == 0 else 1.0 for k in range(80)], "seconds": 40.0}
# bar 1: Vocal C4 a quarter, E4 a quarter, G4 a half; Ins a whole-bar rest. Bar 2: Vocal A4 tied over the bar line from a half to a half
# of bar 3 (one note of a whole), Ins C3 a whole. Bar 3: Vocal the tie's end, a half rest; Ins rest.
abc = score(['"C"C4E4G8', '"Am"z8A8-'+'', '"F"A8z8'], ["z16", "C,16", "z16"])
g = bargrid.derive(hs, (120.0, 4, 4, "score"), {}, abc, [], 40.0)
q = 0.51
v = g["notes"].get("Vocal")
check("Vocal's notes on the heard beats, the tie joined into one", v is not None and [n[2] for n in v] == [60, 64, 67, 69]
      and all(abs(a - b) < 2e-3 for a, b in zip([n[0] for n in v], [0, q, 2 * q, 6 * q]))
      and abs(v[3][1] - 10 * q) < 2e-3, v)
check("a note's end is the next beat's time, not its own clock", v and abs(v[0][1] - q) < 2e-3 and abs(v[2][1] - 4 * q) < 2e-3, v)
i = g["notes"].get("Ins")
check("Ins apart, its rests no notes", i is not None and len(i) == 1 and i[0][2] == 48 and abs(i[0][0] - 4 * q) < 2e-3 and abs(i[0][1] - 8 * q) < 2e-3, i)
check("the chords as before beside them", [c[2] for c in g["chords"]] == ["C", "Am", "F"], g["chords"])

short = bargrid.derive(hs, (120.0, 4, 4, "score"), {}, abc, [], 3.2)   # the song ends inside the tied A4 (it starts at 3.06 s)
vs = short["notes"].get("Vocal") or []
check("a note past the song's end left out, the last one cut at the end", [n[2] for n in vs] == [60, 64, 67, 69] and vs[-1][1] == 3.2, vs)
cut = bargrid.derive(hs, (120.0, 4, 4, "score"), {}, abc, [], 2.0)
check("a song that ends before a note begins: the note left out", [n[2] for n in cut["notes"].get("Vocal") or []] == [60, 64, 67], cut["notes"])

none = bargrid.derive(hs, (120.0, 4, 4, "style"), {}, "", [], 40.0)
check("no score: no notes", none["notes"] == {} and none["bars"], none["notes"])
broken = bargrid.derive(hs, (120.0, 4, 4, "score"), {}, "X:1\nT:\nnot a score", [], 40.0)
check("a broken score: no notes, said as before", broken["notes"] == {} and "could not be read" in broken["said"], broken["said"])
few = bargrid.derive({"beats": [0.5, 1.0], "strength": [1, 1], "seconds": 3}, (120.0, 4, 4, "style"), {}, abc, [], 3.0)
check("too few beats: no grid and no notes", few["how"] == "none" and few["notes"] == {}, few)
check("the score's own notes as the checker reads them", bargrid.score_notes(abc)["Vocal"][3][2] == 2 * 2, bargrid.score_notes(abc)["Vocal"])

print("test_daw_lanes_f1: " + ("all passed" if not bad else f"{len(bad)} FAILED"))
sys.exit(1 if bad else 0)
