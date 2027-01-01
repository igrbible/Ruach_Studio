"""HERESY 3574 (the audit of 28.12.2026, A-08): no word of a song is lost on its way into the shots, the edits of the timeline, the lips, the words on the
clip and the editor's subtitles. The first case is the take the audit found it on, its timing as Whisper gave it: the Name was unheard and went from the scenes.
    .venv/bin/python lab/test_clip_words_3574.py"""
import random
import re
import sys
import tempfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import h3_shots  # noqa: E402
import timing  # noqa: E402
import video_looks  # noqa: E402
import video_reel  # noqa: E402
import videographer as V  # noqa: E402

OK = [0, 0]


def check(name, ok, got=""):
    OK[0 if ok else 1] += 1
    print(("  ok    " if ok else "  FAIL  ") + name + ("" if ok else "  (" + str(got)[:500] + ")"))


def bag(*texts):
    return Counter(w for w in " ".join(texts).replace(" / ", " ").split() if re.search(r"\w", w))


NAME = "יְהוֹשׁוּעַ"
OLD_MAN = [
    {"text": f"ЙеГуда, невольник {NAME} Машиаха, но брат Йакова, тем самым, в среде Эль-Ав отделённым и в среде {NAME} Машиаха наконец-то убережённым, приглашённым.",
     "start": 0.0, "end": 10.06, "heard": 0.91, "guessed": False,
     "tt": [[0.0, 0.42], [0.6, 1.72], None, [2.16, 2.9], [2.9, 3.02], [3.02, 3.22], [3.22, 3.86], [3.86, 4.34], [4.34, 4.94], [4.94, 5.28], [5.28, 5.64], [5.64, 5.74],
            [5.74, 5.92], [5.92, 6.52], [6.52, 6.64], [6.64, 6.68], [6.68, 6.96], None, [7.24, 7.88], [7.88, 8.12], [8.12, 8.36], [8.36, 9.06], [9.08, 10.06]]},
    {"text": "Милость для вас, Шалом и Любовь пусть таки будет приумножена!", "start": 10.16, "end": 13.62, "heard": 1.0, "guessed": False,
     "tt": [[10.16, 10.76], [10.76, 10.88], [10.88, 11.12], [11.16, 11.62], [11.62, 11.68], [11.68, 12.12], [12.12, 12.3], [12.3, 12.58], [12.58, 12.76], [12.76, 13.62]]}]

print("the Name in the shots")
S = V.shots(OLD_MAN, 32.0)
said = " ".join(s["words"] for s in S)
check("both times, beside «Машиаха»", said.count(f"{NAME} Машиаха") == 2, said)
check("and every other word, once", bag(said) == bag(*(r["text"] for r in OLD_MAN)), said)


def cut(rows, end, step):
    t, out = 0.0, []
    while t < end:
        out.append(V._words_in(rows, [], t, min(end, t + step), end)[0])
        t = min(end, t + step)
    return out


for step in (0.9, 2.3, 3.4):
    got = cut(OLD_MAN, 32.0, step)
    check(f"cut on the timeline every {step} s: each word in one piece", bag(*got) == bag(*(r["text"] for r in OLD_MAN)), got)
lips = [h3_shots.words_between(OLD_MAN, a, a + 3.354) for a in (0.0, 3.354, 6.708)]
check("the lips are given the words of their own shot, the unheard Name with its neighbour", NAME in lips[0] and NAME in lips[1] + lips[2] and "приглашённым." not in lips[0] and bag(*lips) == bag(OLD_MAN[0]["text"]), lips)

print("lines with no time of their own")
tight = [{"text": "Первая строка поётся", "start": 1.0, "end": 4.0, "guessed": False, "tt": [[1.0, 2.0], [2.0, 3.0], [3.0, 4.0]]},
         {"text": "вторую не услышали", "start": 4.0, "end": 4.0, "guessed": True, "tt": [None, None, None]},
         {"text": "и третью тоже", "start": 4.0, "end": 4.05, "guessed": True, "tt": [None, None, None]},
         {"text": "А четвёртая слышна", "start": 4.1, "end": 7.0, "guessed": False, "tt": [[4.1, 5.0], [5.0, 6.0], [6.0, 7.0]]},
         {"text": "не спета вовсе", "start": 20.0, "end": 20.0, "guessed": True, "tt": [None, None, None]}]
sung = [r["text"] for r in tight[:4]]
got = [s["words"] for s in V.shots(tight, 20.0)]
check("their words go with a neighbour's shot; a line guessed past the song's end was never sung", bag(*got) == bag(*sung), got)
got = [r["text"] for r in timing.shown(tight, 20.0)]
check("and stand beside it on the clip", bag(*got) == bag(*sung) and len(got) == 2, got)
with tempfile.TemporaryDirectory() as d:
    for words in (False, True):
        f = Path(d) / "l.ass"
        V.lyrics_ass(tight, f, 20.0, words=words)
        text = re.sub(r"\{[^}]*\}", "", "\n".join(x.split(",,", 1)[-1].split("Line,")[-1] for x in f.read_text(encoding="utf-8").splitlines() if x.startswith("Dialogue")))
        check("the plain words of the clip" + (", word by word" if words else ""), bag(text.replace("\\N", " ")) == bag(*sung), text)
first = [dict(tight[1], start=0.0, end=0.0), dict(tight[0], start=0.1)]
check("an unheard first line goes with the one after it", bag(*(s["words"] for s in V.shots(first, 9.0))) == bag(*(r["text"] for r in first)) and len(timing.shown(first, 9.0)) == 1)
run = [tight[0]] + [dict(tight[1], text=f"строка {i} о том и о сём", start=4.0, end=4.01) for i in range(30)] + [tight[3]]
check("thirty lines in a tenth of a second: the sung lines stay readable, the scenes keep them all",
      max(len(r["text"]) for r in timing.shown(run, 20.0)) <= 121 and bag(*(s["words"] for s in V.shots(run, 20.0))) == bag(*(r["text"] for r in run)))


def drawn_in(ass):
    """the words of an ASS sheet, its shapes left out"""
    return " ".join(re.sub(r"\{[^}]*\}", "", x.split(",", 4)[4]) for x in ass.splitlines() if x.startswith("Dialogue") and "\\p4" not in x)


def written(rows, end):
    """the words on the clip, plain and word by word, in every look, and in the editor's subtitles"""
    out = {}
    with tempfile.TemporaryDirectory() as d:
        for words in (False, True):
            V.lyrics_ass(rows, Path(d) / "l.ass", end, words=words)
            out["plain", words] = bag(drawn_in((Path(d) / "l.ass").read_text(encoding="utf-8")))
    for look in video_looks.LOOKS:
        for w, h in ((1280, 720), (720, 1280)):
            out[look, w] = bag(drawn_in(video_looks.build(look, w, h, end, "", "", "", "", rows, [], (), False, True, True, None)["ass"]))
    return out


# the reader's own case (29.12.2026): a run of unheard lines longer than any card between two heard ones; four of the six were on no picture and in no SRT
six = [tight[0]] + [dict(tight[1], text=f"нес{i} услышанная строка этой песни, номер{i}", start=4.0, end=4.01) for i in range(6)] + [tight[3]]
for what, rows, end in (("six unheard lines", six, 40.0), ("thirty", run, 40.0)):
    want = bag(*(r["text"] for r in rows))
    got = {k: want - v for k, v in written(rows, end).items() if want - v}
    check(f"{what} between two heard ones: every one is on the clip, in every look", not got, got)
    subs = timing.cues(rows, end)
    check(f"{what}: and in the editor's subtitles, no two at once", not want - bag(*(r["text"] for r in subs)) and all(x["end"] <= y["start"] for x, y in zip(subs, subs[1:])), subs)
    cards, asides, left = timing.placed(rows, end)
    check(f"{what}: none is left, a heard line keeps its moment, a card of them can be read",
          not left and sum(r["of"] for r in asides) + 2 >= 6 and [r["start"] for r in cards] == [1.0, 4.1] and
          all(len(r["text"]) / (r["end"] - r["start"]) <= timing.HURRY + 0.5 for r in asides) and all(x["end"] <= y["start"] for x, y in zip(asides, asides[1:])), (left, asides))
short = timing.placed(run, 7.2)
check("a song with no time for them says which it leaves: none is on the clip and among the left, none in neither",
      short[2] and bag(*(r["text"] for r in short[0] + short[1]), *short[2]) == bag(*(r["text"] for r in run)), short[2])
check("the song's end guessed past it is among them", timing.placed(tight, 20.0)[2] == ["не спета вовсе"], timing.placed(tight, 20.0)[2])
for look in video_looks.LOOKS:
    for w, h in ((1280, 720), (720, 1280), (960, 960)):
        sheet = video_looks.Sheet(w, h, look)
        cards, over, _ = timing.placed(six, 40.0)
        under = [(r["text"], r["start"], r["end"]) for r in cards]
        for blk, y, x0, x1 in video_looks.asides(sheet, over, under):
            tops = [video_looks._sung_top(sheet, video_looks._line_block(sheet, t)) for t, a, b in under if a < x1 and b > x0]
            if y < 0 or any(y + blk.h > t for t in tops) or blk.w > w:
                check(f"{look} {w}x{h}: the unheard lines stand above the sung one, inside the picture", False, (y, blk.h, tops))
check("they stand above the sung line, inside the picture, in every look and shape", True)
src = (HERE / "videographer.py").read_text(encoding="utf-8")
check("the clip's settings, its answer and the editor's project say how many lines are left", src.count('"lines_left": left') == 2 and src.count('"lines_left": tl["lines_left"]') == 1)
got = video_reel.rows_in(tight, 3.0, 8.0)
check("a line of no length inside a reel is in it", [r["text"] for r in got] == [r["text"] for r in tight[1:4]], got)
b = video_looks.build(video_looks.LOOK0, 1280, 720, 20.0, "", "", "", "", tight, [], (), False, True, True, None)
check("the designed words too", b["lines"] == 2, b["lines"])

print("the animatic's card")
try:
    from PIL import ImageDraw
    drawn, real = [], ImageDraw.ImageDraw.text
    ImageDraw.ImageDraw.text = lambda self, xy, text, *a, **k: (drawn.append((xy[1], str(text))), real(self, xy, text, *a, **k))[1]
    long = " / ".join(["Плоть священного Огня и дыхание Вселенной"] * 11)
    V._frame(V._ground(None), 0, 1, {"t0": 0, "t1": 5, "words": long, "scene": {k: "a scene" for k in V.SCENE_KEYS}}, "Song", {})
    ImageDraw.ImageDraw.text = real
    check("a shot's words stand whole, not «…» after three lines", bag(*(t for _, t in drawn)) >= bag(long) and not any("…" in t for _, t in drawn), drawn)
    check("inside the picture", max(y for y, _ in drawn) < V.AH - 30, max(y for y, _ in drawn))
except ImportError:
    print("  -     Pillow is not here")

print("any song")
rnd, bad, amiss = random.Random(3574), [], []
for n in range(400):
    rows, t = [], 0.0
    for i in range(rnd.randint(1, 14)):
        t += rnd.choice((0, 0, 0.2, 1.5, 6))
        ws = [f"w{n}.{i}.{k}" if rnd.random() < 0.85 else rnd.choice(("—", "(ooh)", "a-b", NAME)) for k in range(rnd.randint(1, 16))]
        length = rnd.choice((0, 0.05, 1.0, 4.0, 11.0))
        toks = sum(len(timing.norm(re.sub(r"\([^)]*\)", "", w)).split()) for w in ws)
        at = sorted(rnd.uniform(t, t + length) for _ in range(toks + 1))
        rows.append({"text": " ".join(ws), "start": round(t, 2), "end": round(t + length, 2), "guessed": rnd.random() < 0.3,
                     "tt": [None if rnd.random() < 0.25 else [a, b] for a, b in zip(at, at[1:])]})
        t = round(t + length, 2)
    want, end = bag(*(r["text"] for r in rows)), t + 3
    cards, asides, left = timing.placed(rows, end)
    if bag(*(r["text"] for r in cards + asides), *left) != want or bag(*(r["text"] for r in cards + asides)) - bag(*(r["text"] for r in timing.cues(rows, end))):
        amiss.append((n, left))
    for got in ([s["words"] for s in V.shots(rows, end)], cut(rows, end, 2.7)):
        if want - bag(*got):
            bad.append((n, want - bag(*got)))
check("400 made-up timings: nothing is lost in the shots or in the cuts", not bad, bad[:2])
check("nor on the clip and in the subtitles: what is not there is counted among the left", not amiss, amiss[:2])

print(f"\ntest_clip_words_3574  {OK[0]} ok, {OK[1]} failed")
sys.exit(1 if OK[1] else 0)
