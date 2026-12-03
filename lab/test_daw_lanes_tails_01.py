"""DAW Ф1 · 01's tails (the DAW vision of 28.11.2026: «Слова (строки и слоги по таймингу Whisper)… страница говорит, где тайминг угадан»; «ноты ABC
могут расходиться со спетым, по желанию рядом — ноты MuScriptor со стема»): (a) where Whisper heard nothing of a run of lines (its VAD deaf on
singing), the DAW asks them placed by the take's sections and the voice's rests (timing.by_sections, POST /timing/sections), never in the karaoke's
own timing; (b) the take's MuScriptor transcriptions as the notes lane draws them beside the score's (GET /daw/notes). In a temporary folder.
    python3 lab/test_daw_lanes_tails_01.py"""
import json
import sys
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import timing  # noqa: E402

bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:400] + ")"))
    if not ok:
        bad.append(what)


# ---- (a) a 12 s hole: lines 3–5 unheard between 10 s and 22 s
LYR = "\n".join(["[Verse]", "light comes over the hill", "and the river answers", "[Chorus]", "again the light again", "we rise with the morning",
                 "we sing the whole day long", "[Verse]", "dust on the road behind", "the road goes on"])
words = []
for line, t0 in (("light comes over the hill", 1.0), ("and the river answers", 5.0), ("dust on the road behind", 22.5), ("the road goes on", 26.0)):
    for k, w in enumerate(line.split()):
        words.append({"w": w, "s": t0 + 0.5 * k, "e": t0 + 0.5 * k + 0.4})
whisper = {"duration": 30.0, "segments": [{"words": words}]}
rows = timing.align(whisper, LYR)
check("the karaoke's timing: three lines guessed, shared evenly between 6.9 s and 22.5 s",
      [r["guessed"] for r in rows] == [False, False, True, True, True, False, False] and rows[2]["start"] == 6.9 and "placed" not in rows[2], [(r["start"], r["guessed"]) for r in rows])
sections = [[0.0, 9.8, "Verse"], [9.8, 21.9, "Chorus"], [21.9, 30.0, "Verse"]]
stretches = [[1.0, 3.4], [5.0, 6.9], [11.2, 13.9], [14.6, 17.3], [18.2, 21.4], [22.5, 25.4], [26.0, 27.9]]   # the voice's phrases, rests between
placed = timing.by_sections(rows, sections, stretches, 30.0)
g = [r for r in placed if r["guessed"]]
check("the guessed lines placed inside the chorus's span (9.8–21.9 s), not from the verse's last word", all(9.8 <= r["start"] and r["end"] <= 21.9 for r in g), [(r["start"], r["end"]) for r in g])
check("each starting where the voice comes back after a rest", [r["start"] for r in g] == [11.2, 14.6, 18.2], [r["start"] for r in g])
check("each ending where the next starts, the last where the voice falls quiet", [r["end"] for r in g] == [14.6, 18.2, 21.4], [r["end"] for r in g])
check("still guessed, and saying it was placed by sections", all(r["guessed"] and r.get("placed") == "sections" for r in g))
check("the heard lines not moved", [(r["start"], r["end"]) for r in placed if not r["guessed"]] == [(r["start"], r["end"]) for r in rows if not r["guessed"]])
check("the rows given are left as they were (the karaoke's own)", "placed" not in rows[2] and rows[2]["start"] == 6.9)
none = timing.by_sections(rows, sections, [[1.0, 3.4], [22.5, 25.4]], 30.0)
check("a hole with no rest of the voice in it keeps the even share", [(r["start"], r.get("placed")) for r in none if r["guessed"]] == [(r["start"], None) for r in rows if r["guessed"]])

# the voiced stretches of a stem: three phrases with rests between
R = 16000
x = np.zeros(R * 10, np.float32)
for a, b in ((1.0, 3.0), (4.0, 6.5), (7.0, 9.0)):
    k = np.arange(int(a * R), int(b * R))
    x[k] = 0.3 * np.sin(2 * np.pi * 220 * k / R)
with tempfile.TemporaryDirectory() as td:
    sf.write(td + "/vocals.flac", x, R)
    v = timing.voiced(td + "/vocals.flac")
check("a vocal stem's voiced stretches: its three phrases, the rests between them", len(v) == 3 and all(abs(p[0] - q[0]) <= 0.03 and abs(p[1] - q[1]) <= 0.03 for p, q in zip(v, [[1, 3], [4, 6.5], [7, 9]])), v)

# ---- (b) the MuScriptor notes through the lab's own route function
tmp = Path(tempfile.mkdtemp(prefix="ruach-ttails-"))
out = tmp / "outputs"
T = "20261203-020000-01-ttails"
d = out / T
for did, src, eng, notes in (("midi-small-20261203-010000", "derived/stems-six/piano.flac", "MuScriptor (Mirelo, Kyutai; CC BY-NC 4.0) via muscriptor.cpp",
                              [[1.0, 1.5, 60, 0, False], [2.0, 2.4, 64, 0, False], [3.0, 3.1, 36, 0, True]]),
                             ("midi-small-20261203-010500", "the take", "MuScriptor (Mirelo, Kyutai; CC BY-NC 4.0) via muscriptor.cpp", [[0.5, 1.0, 55, 0, False]]),
                             ("midi-bass-20261203-011000", "derived/midilanes-x/midi_bass.flac", "the file", [[0.5, 1.0, 40, 33, False]])):
    (d / "derived" / did).mkdir(parents=True)
    json.dump({"id": did, "kind": "midi", "source": src, "engine": eng}, open(d / "derived" / did / "manifest.json", "w"))
    json.dump({"notes": notes}, open(d / "derived" / did / "notes.json", "w"))
import importlib.util  # noqa: E402
spec = importlib.util.spec_from_file_location("lab_under_test", HERE / "lab.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)
lab.take_dir = lambda name: d
got = lab.daw_notes(T)
ms = got["notes"]["muscriptor"]
check("GET /daw/notes: each stem's MuScriptor notes in seconds as heard, the mix's as «mix», the drums left out", ms == {"piano": [[1.0, 1.5, 60], [2.0, 2.4, 64]], "mix": [[0.5, 1.0, 55]]}, ms)
check("a MIDI file's own set (3118's, not MuScriptor's) is not offered as a transcription", all(s["stem"] != "midi_bass" for s in got["sets"]) and len(got["sets"]) == 2, got["sets"])

import shutil  # noqa: E402
shutil.rmtree(tmp, ignore_errors=True)
print(f"\n{'FAILED: ' + str(len(bad)) if bad else 'all passed'}")
sys.exit(1 if bad else 0)
