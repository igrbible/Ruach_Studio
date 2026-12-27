#!/usr/bin/env python3
"""HERESY 3513: the reel of the chorus. Which part it takes (the best chorus; a short one grown; no tags; repeats; guessed lines; no breath to cut in),
where it begins and ends (never inside a word, over 200 songs of random lines), the shots and lines cut to it; then a real reel by ffmpeg from colour
pictures, a made-up shot video and a click track, on a studio of its own in a temporary folder (never this Studio's): its size and length, no black at
its first frame, the clicks where they fell in the song, the fade at its end, a pass at its own cut, the clip's file untouched, another part's reel kept
aside, Stop that leaves nothing half made. The processor only, about a minute.
  .venv/bin/python lab/test_video_reel_3513.py"""
import json
import random
import shutil
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import video_reel as R  # noqa: E402
import videographer as V  # noqa: E402

bad, n_ok = [], 0


def check(name, ok, got=""):
    global n_ok
    n_ok += bool(ok)
    print(("  ok    " if ok else "  FAIL  ") + name + ("" if ok else "  (" + str(got)[:500] + ")"), flush=True)
    if not ok:
        bad.append(name)


def song(parts, line=3.0, gap=0.8, at=8.0):
    """(rows, lyrics, seconds): parts [(tag, lines, words)]; every line `line` s, `gap` between."""
    rows, text, t, k = [], [], at, 0
    for tag, n, said in parts:
        text.append(f"[{tag}]" if tag else "")
        for i in range(n):
            k += 1
            w = said[i % len(said)] if said else f"line number {['one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten'][k % 10]} {k} here"
            m = len(w.split())
            rows.append({"text": w, "start": round(t, 2), "end": round(t + line, 2), "guessed": False, "tt": [[t + j * line / m, t + (j + .9) * line / m] for j in range(m)]})
            text.append(w)
            t += line + gap
    return rows, "\n".join(text), t + 6


def sound(seconds, loud=()):
    y = np.random.default_rng(1).normal(0, 0.05, int(seconds * R.SR))
    for a, b, g in loud:
        y[int(a * R.SR):int(b * R.SR)] *= g
    return R.Ear(y)


HOOK = ["we rise again tonight", "and nothing holds us down", "we rise again tonight", "until the morning comes", "sing it one more time", "we rise again tonight"]
print("which part")
rows, ly, secs = song([("Verse 1", 6, None), ("Chorus", 6, HOOK), ("Verse 2", 6, None), ("Chorus", 6, HOOK), ("Bridge", 3, None), ("Chorus - louder", 6, HOOK), ("Outro", 2, None)])
ch = [(rows[i]["start"], rows[i + 5]["end"]) for i in (6, 18, 27)]
ear = sound(secs, [(ch[2][0], ch[2][1], 3.0)])
bars = [round(k * 2.0, 3) for k in range(int(secs / 2) + 1)]
p = R.pick(rows, ly, secs, bars, ear)
one = p["parts"][0]
check("three choruses, one of them the loudest: that one, whole, called «chorus 3»", (one["section"], one["n"], one["how"]) == ("chorus", 3, "chorus") and one["chorus"] == 1.0 and one["t0"] <= ch[2][0] and one["t1"] >= ch[2][1] - 4, one)
check("up to five parts, the chosen one first, the loudest said, none half inside another", 3 <= len(p["parts"]) <= 5 and sum(q["loudest"] for q in p["parts"]) == 1 and one["loudest"], p["parts"])
check("15 to 30 s each", all(15 <= q["t1"] - q["t0"] <= 30 for q in p["parts"]))
r2, l2, s2 = song([("Verse", 4, None), ("Chorus", 6, HOOK), ("Verse", 4, None)], line=2.0, gap=0.5)
r2 = [dict(x, start=x["start"] + 5, end=x["end"] + 5) if i >= 7 else x for i, x in enumerate(r2)]   # five seconds of guitar after the chorus's third line
q = R.pick(r2, l2, s2 + 5, [], sound(s2 + 5))["parts"][0]
check("a chorus with a break inside it is one chorus still", q["chorus"] == 1.0 and q["lines"] == 6, q)
rows, ly, secs = song([("Verse", 8, None), ("Chorus", 3, HOOK), ("Verse", 8, None)], line=2.5, gap=0.5)
c = (rows[8]["start"], rows[10]["end"])
q = R.pick(rows, ly, secs, [], sound(secs))["parts"][0]
check("a chorus of 9 s grows by whole lines, after it first", q["t0"] <= c[0] and q["t0"] >= rows[7]["end"] and q["t1"] > c[1] and q["how"] == "chorus" and q["seconds"] >= 15, (q, c))
rows, ly, secs = song([("Verse", 6, None), ("Chorus", 4, HOOK)], line=2.4, gap=0.4)
rows = rows[:6] + [dict(r, start=r["start"] + 40, end=r["end"] + 40) for r in rows[6:]]   # a chorus of 11 s alone, music on both its sides
q = R.pick(rows, ly, secs + 100, [round(k * 2.0, 2) for k in range(120)], sound(secs + 100))["parts"][0]
check("a chorus of 11 s with no line near it plays on into the music, to a bar line", q["how"] == "chorus" and q["section"] == "chorus" and 15 <= q["t1"] - q["t0"] <= 18.6 and q["bars"][1] and q["t1"] % 2 == 0, q)
rows, ly, secs = song([("", 6, None), ("", 6, HOOK), ("", 6, None), ("", 6, HOOK)])
q = R.pick(rows, ly, secs, [], sound(secs, [(rows[18]["start"], rows[23]["end"], 1.8)]))["parts"][0]
check("no tags at all: the repeated, louder lines", q["t0"] > rows[15]["end"] and q["section"] == "" and q["how"] == "loud", q)
rows, ly, secs = song([("Verse", 6, None), ("Chorus", 6, HOOK)])
for r in rows[6:9]:
    r["guessed"] = True
q = R.pick(rows, ly, secs, [], sound(secs))["parts"]
ok = all(not next(r for r in rows if r["end"] > x["t0"] + 0.01)["guessed"] for x in q)
check("a line Whisper guessed never opens or closes a part", bool(q) and ok, q)
check("every line guessed: no choice is made, and why", R.pick([dict(r, guessed=True) for r in rows], ly, secs, [], sound(secs)) == {"parts": [], "why": "guessed"})
rows, ly, secs = song([("Verse", 1, None)], at=1)
q = R.pick(rows, ly, 10.0, [], None)
check("a song under 15 s: all of it", q["why"] == "short" and (q["parts"][0]["t0"], q["parts"][0]["t1"]) == (0.0, 10.0), q)
rows, ly, secs = song([("Verse", 2, None)], line=4, gap=60)
check("no run of lines of 15 to 30 s: none, and why", R.pick(rows, ly, secs, [], None) == {"parts": [], "why": "none"})
rows, ly, secs = song([("Verse", 5, None), ("Chorus", 6, HOOK)], gap=0.0)
q = R.pick(rows, ly, secs, [], sound(secs))["parts"]
check("lines with no breath between them: a part all the same, cut on the line's edge", q and all(x["t0"] <= rows[0]["start"] or any(abs(x["t0"] - r["start"]) < 0.01 for r in rows) for x in q), q)
r2, l2, s2 = song([("Verse", 4, None), ("Pre-Chorus", 4, None), ("Припев", 6, HOOK)])
q = R.pick(r2, l2, s2, [], sound(s2))["parts"][0]
check("a Russian tag is a chorus, a pre-chorus is none", q["section"] == "припев" and not R.is_chorus("pre-chorus") and not R.is_chorus("предприпев") and R.is_chorus("post-chorus"), q)
l3 = ly.replace("[Chorus]", "[Chorus]\n(ooh, ooh)")
check("a choir's (line) has no row of its own: the sections stay with their lines", [x["tag"] for x in R.lines(rows, l3)] == ["verse"] * 5 + ["chorus"] * 6)

check("a chorus is known in the page's twelve languages, a pre-chorus in none, a backdrop is no drop", all(R.is_chorus(t) for t in ("Refrão", "Estribillo", "פזמון", "Ρεφρέν", "サビ", "副歌", "Ritornello", "Refrain", "Final Chorus", "Beat Drop"))
      and not any(R.is_chorus(t) for t in ("Pré-Refrão", "Pré-refrain", "Pre Chorus", "Vorrefrain", "Backdrop", "טרום פזמון")))
check("  and with the plan's shots; words nobody sings are no lyrics", V.sections_of(l3) == ["verse"] * 5 + ["chorus"] * 6 and V.sections_of("[Intro]\n(guitar alone)\n(ooh)") == [])
rows, ly, secs = song([("Verse", 5, None), ("Chorus", 6, HOOK)])
q = R.pick(rows + [dict(rows[-1], start=rows[-1]["end"] + 0.1, end=rows[-1]["end"] + 9)], ly, rows[-1]["end"] + 0.6, [], None)["parts"]
check("a line timed past the song's end: no part goes past it", q and all(x["t1"] <= rows[-1]["end"] + 0.61 for x in q), q)

print("from the playhead")
rows, ly, secs = song([("Verse 1", 6, None), ("Chorus", 6, HOOK), ("Verse 2", 6, None)])
q = R.at(rows, ly, secs, [], sound(secs), rows[4]["start"] + 1)
check("inside a line: from that line's start", rows[3]["end"] < q["t0"] <= rows[4]["start"] and 15 <= q["seconds"] <= 30 and q["how"] == "hand", q)
q = R.at([dict(r, guessed=True) for r in rows], ly, secs, bars[:30], sound(secs), 21.3)
check("guessed lines: at the very second, to a bar line", q["t0"] == 21.3 and any(abs(q["t1"] - b) < 0.01 for b in bars) and 15 <= q["seconds"] <= 30, q)
q = R.at(rows, ly, secs, [], sound(secs), secs)
check("at the song's end: its last 15 s at least", q["t1"] <= secs + 0.01 and q["t1"] - q["t0"] >= 14.9, (q, secs))

print("where it begins and ends")
rnd, cut, off, far, count = random.Random(3513), 0, 0, 0, 0
for _ in range(200):
    rows, t = [], rnd.uniform(0, 12)
    for k in range(rnd.randint(8, 40)):
        d = rnd.uniform(0.8, 6)
        rows.append({"text": f"line {k} of this song", "start": t, "end": t + d, "guessed": rnd.random() < 0.08})
        t += d + rnd.choice((0, 0.05, 0.2, 0.6, 1.5, 3, 9))
    secs = t + rnd.uniform(0, 8)
    beat = rnd.uniform(1.6, 3.4)
    first = rnd.uniform(0, beat)
    bs = [first + i * beat for i in range(int(secs / beat) + 1)]
    for q in R.pick(rows, "", secs, bs if rnd.random() < 0.7 else [], None)["parts"] + [R.at(rows, "", secs, bs, None, rnd.uniform(0, secs))]:
        if q["how"] == "hand" and not q["score"]:
            continue                                     # a second named by hand among guessed lines
        count += 1
        cut += any(r["start"] + 0.011 < x < r["end"] - 0.011 for r in rows if not r["guessed"] for x in (q["t0"], q["t1"]))
        off += not 14.9 <= q["t1"] - q["t0"] <= 30.1 or q["t0"] < 0 or q["t1"] > secs + 0.01
        f = min(r["start"] for r in rows if r["end"] > q["t0"] + 0.02)
        far += f - q["t0"] > 3.65
check(f"200 random songs, {count} parts: no start and no end inside a word", count > 300 and cut == 0, cut)
check("  all within 15–30 s and the song, none begins more than a bar before its first word", off == 0 and far == 0, (off, far))
rows, ly, secs = song([("Chorus", 6, HOOK), ("Verse", 3, None)], gap=2.5, line=2.5, at=10)
b = [rows[0]["start"] - 1.0, rows[0]["start"] - 0.01, rows[4]["end"] + 1.2, rows[4]["end"] + 2.49]
q = R.pick(rows, ly, secs, [b[0] - 2] + b, None)["parts"][0]
check("on the bar line before the word (one that would cut into it left out), and on the first after the last word", abs(q["t0"] - b[0]) < 0.01 and q["bars"][0], (q, b))
fi, fo, fd = R.fades({"t0": 10.0, "t1": 30.0}, [{"start": 10.05, "end": 14}, {"start": 26, "end": 29.6}])
check("the fades: in before the first word, out from the last word's end", fi == 0.05 and abs(fo - 19.6) < 0.01 and abs(fd - 0.4) < 0.01, (fi, fo, fd))
sh = [{"t0": 0, "t1": 4, "x": 0}, {"t0": 4, "t1": 8, "x": 1}, {"t0": 8, "t1": 12, "x": 2}, {"t0": 12, "t1": 16, "x": 3}]
s = R.shots_in(sh, 3.7, 14)
check("the shots cut to the part: a piece of 0.3 s joins its neighbour, the rest play on from where it finds them", [(round(x["t0"], 2), round(x["t1"], 2), x["i"], x["skip"]) for x in s] == [(0, 4.3, 1, 0), (4.3, 8.3, 2, 0), (8.3, 10.3, 3, 0)] or
      [(round(x["t0"], 2), round(x["t1"], 2), x["i"], x["skip"]) for x in s] == [(0.0, 4.3, 1, 0.0), (4.3, 8.3, 2, 0.0), (8.3, 10.3, 3, 0.0)], s)
s = R.shots_in(sh, 5.5, 10)
check("  a shot begun before the part: 1.5 s into its own video", s[0]["skip"] == 1.5 and s[0]["whole"] == 4, s)

q = R.rows_in([{"text": "one two three", "start": 10.0, "end": 14.0, "tt": [[10.0, 11.0], [11.2, 12.4], [12.5, 14.0]]}], 12.0, 27.0)
check("a line the part begins inside of: no word ends before it begins", q[0]["tt"] == [[0.0, 0.0], [0.0, 0.4], [0.5, 2.0]], q)
check("a shot that stands for the piece before it says how much sooner", R.shots_in(sh, 3.7, 14)[0]["early"] == 0.3)

print("a real reel")


def ff(*a, **k):
    return subprocess.run(["ffmpeg", "-v", "error", "-y", *a], capture_output=True, timeout=300, **k)


def ask(f, what, stream="v:0"):
    return subprocess.run(["ffprobe", "-v", "error", "-select_streams", stream, "-show_entries", what, "-of", "csv=p=0", str(f)], capture_output=True, text=True).stdout.strip().split("\n")[0]


def frame(f, at):
    """A frame, 9 by 16: rows of (r, g, b)."""
    p = ff("-ss", f"{at:.3f}", "-i", str(f), "-frames:v", "1", "-vf", "scale=9:16:flags=area", "-pix_fmt", "rgb24", "-f", "rawvideo", "-")
    return np.frombuffer(p.stdout, dtype=np.uint8).reshape(16, 9, 3).astype(int)


kit = Path(tempfile.mkdtemp(prefix="claude-reel-"))
try:
    from PIL import Image
    (kit / "user/videos").mkdir(parents=True)
    rows, ly, secs = song([("Verse", 3, None), ("Chorus", 6, HOOK), ("Verse", 3, None)], at=6)   # a line every 3.8 s from 6 s
    secs = round(secs, 2)
    shots = V.shots(rows, secs, V.sections_of(ly))
    plan = {"name": "t", "title": "A reel's test", "author": "Ruach", "seconds": secs, "look": {}, "shots": [dict(s, scene={}) for s in shots], "titles_look": "poster"}
    V._write(kit, "t", plan)
    COL = [(200, 60, 40), (50, 150, 60), (50, 80, 190), (190, 170, 50)]
    for i in range(len(shots)):
        im = Image.new("RGB", (1600, 900), (128, 128, 128))
        im.paste(COL[i % 4], (0, 0, 1600, 900))
        im.save(kit / "p.png")
        V.frame_set(kit, "t", i, kit / "p.png", "disk")
    y = np.zeros(int(secs * 48000), dtype=np.float32)
    for k in range(int(secs)):                            # a click on every second of the song
        y[k * 48000:k * 48000 + 480] = 0.8 * np.sin(np.arange(480) * 2 * np.pi * 1000 / 48000)
    ff("-f", "f32le", "-ar", "48000", "-ac", "1", "-i", "-", str(kit / "a.wav"), input=y.tobytes())
    part = R.pick(rows, ly, secs, [], R.listen(kit / "a.wav"))["parts"][0]
    job = {}
    clip9 = V.clip_path(kit, "t", "9:16")
    clip9.write_bytes(b"the upright clip")
    r = V.clip(kit, "t", kit / "a.wav", None, job, rows=rows, lyrics=True, words=True, titles=True, shape="9:16", reframe="subject", span=part)
    f = V.reel_path(kit, "t")
    want = round((part["t1"] - part["t0"]) * V.FPS)
    check("NAME.reel.mp4, 1080 × 1920 at 24, as long as its part to a frame", f.is_file() and ask(f, "stream=width,height,r_frame_rate") == "1080,1920,24/1" and abs(int(ask(f, "stream=nb_frames")) - want) <= 1, (ask(f, "stream=width,height,r_frame_rate,nb_frames"), want))
    check("  its sound as long as its picture", abs(float(ask(f, "stream=duration", "a:0")) - want / V.FPS) < 0.06, ask(f, "stream=duration", "a:0"))
    i0 = next(i for i, s in enumerate(shots) if s["t1"] > part["t0"] + 0.6)
    got = frame(f, 0)[1:6].reshape(-1, 3).mean(0)
    check("  its first frame the shot's picture in full, no black", np.abs(got - COL[i0 % 4]).max() < 25, (got, COL[i0 % 4]))
    w = np.frombuffer(ff("-i", str(f), "-map", "0:a", "-ac", "1", "-ar", "48000", "-f", "f32le", "-").stdout, dtype="<f4")
    hit = [np.argmax(np.abs(w[max(0, int((k - part["t0"] - .2) * 48000)):int((k - part["t0"] + .2) * 48000)]) > 0.2) / 48000 - .2 for k in range(int(part["t0"]) + 2, int(part["t1"]) - 2)]
    check("  every click where the song has it (to 5 ms)", max(abs(h) for h in hit) < 0.005, hit)
    tail = np.abs(w[int((part["t1"] - part["t0"] - 0.03) * 48000):]).max() if len(w) else 1
    check("  faded out at its end", tail < 0.02, tail)
    info = V.reel_info(kit, "t")
    check("  its part and settings beside it, the words lit where they were timed", info["reel"]["t0"] == part["t0"] and info["settings"]["titles_parts"] == ["lower"] and info["settings"]["lines_by_word"] == info["settings"]["lines"] > 3, info)
    check("  the upright clip's own file untouched; no working folder left", clip9.read_bytes() == b"the upright clip" and not list((kit / "user/videos").glob("*.part")))
    steps = len(V.get(kit, "t").get("undo") or [])
    V.reel_kept(kit, "t", r["reel"])
    check("  the plan keeps the part, no step of the history; a plan cut again keeps it", V.get(kit, "t")["reel"]["t0"] == part["t0"] and len(V.get(kit, "t").get("undo") or []) == steps and
          V.make(kit, "t", {"seconds": secs, "title": "x"}, {"lyrics": ly}, rows)["reel"]["t0"] == part["t0"])
    clip9.unlink()
    check("  the Library's clips name it a reel, with its own length", [(c["kind"], c["shape"], c["seconds"]) for c in V.clips_index(kit)["t"]] == [("reel", "9:16", round(part["t1"] - part["t0"], 1))], V.clips_index(kit))
    check("  and the light copy and the parts aside are no clips", V.REEL_RE.match("t.reel.mp4") and V.REEL_RE.match("t.reel-1x1.mp4") and not V.REEL_RE.match("t.reel.view.mp4") and not V.CLIP_RE.match("t.reel.mp4"))

    print("another part, a pass, a shot's own video, Stop")
    p2 = V.get(kit, "t")
    j = next(i for i, s in enumerate(p2["shots"]) if s["t0"] > 9 and i > 1)   # a cut inside the second part: it goes through black
    a = p2["shots"][j]["t0"] - 3.0
    p2["shots"][j]["into"] = "black"
    vid = "20261226-120000-000-000.mp4"                   # the shot before it has a video: 24 grey levels a second, so a frame says when it is
    d = V.shots_dir(kit, "t")
    d.mkdir()
    vl = p2["shots"][j]["t1"] - p2["shots"][j]["t0"]
    levels = b"".join(bytes([40 + k]) * (64 * 36 * 3) for k in range(round(5.17 * 24)))
    ff("-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "64x36", "-r", "24", "-i", "-", "-c:v", "libx264", "-crf", "4", "-pix_fmt", "yuv420p", str(d / vid), input=levels)
    p2["shots"][j - 1]["video"] = vid
    p2.pop("exists")
    V._write(kit, "t", p2)
    into0 = p2["shots"][j - 1]["t0"]
    a = max(into0 + 1.0, a)
    two = {"t0": a, "t1": a + 16.0, "how": "hand", "section": "", "n": 0}
    V.clip(kit, "t", kit / "a.wav", None, {}, rows=rows, shape="9:16", span=two)
    cutat = p2["shots"][j]["t0"] - a
    dark = [frame(f, cutat + x)[:].mean() for x in (-0.8, -0.03, 0.06, 0.9)]
    check("a pass at its own cut, in the reel's time", dark[1] < 0.35 * dark[0] and dark[2] < 0.6 * dark[3], (dark, cutat))
    lv = frame(f, 0.0).mean()
    check("a shot begun before the reel plays on from there, not from its start", abs(lv - (40 + (a - into0) * 24)) < 6, (lv, 40 + (a - into0) * 24))
    aside = sorted((kit / "user/videos/t.reels").glob("*"))
    check("the reel of the first part is kept in t.reels/, its settings with it", [x.suffix for x in aside] == [".mp4", ".settings"] and json.loads(aside[1].read_text())["reel"]["t0"] == part["t0"], aside)
    before = f.read_bytes()
    job = {}
    threading.Timer(1.2, lambda: job.update(cancel=True)).start()
    try:
        V.clip(kit, "t", kit / "a.wav", None, job, rows=rows, lyrics=True, titles=True, shape="9:16", span=part)
        stopped = False
    except V.Stopped:
        stopped = True
    check("Stop: the reel in place stands as it was, nothing half made", stopped and f.read_bytes() == before and not list((kit / "user/videos").glob("*.part")), stopped)
    try:
        V.clip(kit, "t", kit / "no.wav", None, {}, rows=rows, shape="9:16", span=part)
        fell = False
    except RuntimeError:
        fell = True
    check("a cut that falls leaves no half-made folder either, and the reel stands", fell and f.read_bytes() == before and not list((kit / "user/videos").glob("*.part")))
    p2 = V.get(kit, "t"); p2.pop("exists"); s0 = p2["shots"][j - 1]
    keep = json.dumps(p2)
    for q in p2["shots"][j:]:                             # its cut moved on after it was filmed: 25 s, its video still 5.17
        q["t0"], q["t1"] = max(q["t0"], s0["t0"] + 25), max(q["t1"], s0["t0"] + 25.1)
    s0["t1"] = s0["t0"] + 25
    V._write(kit, "t", p2)
    V.clip(kit, "t", kit / "a.wav", None, {}, rows=rows, shape="9:16", span=dict(two, t0=s0["t0"] + 8, t1=s0["t0"] + 23))
    lv = (frame(f, 0.0).mean(), frame(f, 14.0).mean())
    check("a reel begun past the end of a shot's short video: its last frame held, as the clip holds it", abs(int(ask(f, "stream=nb_frames")) - 15 * 24) <= 1 and all(abs(x - (40 + 122)) < 6 for x in lv), lv)
    p2 = json.loads(keep); s0 = p2["shots"][j - 1]
    s0["video_from"] = {"lips": {"t0": s0["t0"], "seed": 1, "stem": "x"}}
    V._write(kit, "t", p2)
    V.clip(kit, "t", kit / "a.wav", None, {}, rows=rows, shape="9:16", span=dict(two, t0=s0["t0"] - 0.5, t1=s0["t0"] + 14.5))
    lv = [frame(f, x).mean() for x in (0.0, 0.4, 1.5)]
    check("lips after a piece too short to stand wait for their own second of the song", abs(lv[0] - 40) < 6 and abs(lv[1] - 40) < 6 and abs(lv[2] - 64) < 6, lv)
    V._write(kit, "t", json.loads(keep))
    for s, wh in (("1:1", "1080,1080"), ("16:9", "1920,1080")):
        V.clip(kit, "t", kit / "a.wav", None, {}, rows=rows, lyrics=True, titles=True, shape=s, span=dict(two, t1=a + 15))
        check(f"  {s}: a file of its own, {wh}", ask(V.reel_path(kit, "t", s), "stream=width,height") == wh)
    src = (Path(V.__file__).parent / "lab.py").read_text(encoding="utf-8")
    import time as T
    ns = dict(jobs={"k": {"status": "failed", "error": "ffmpeg: no"}, "s": {"status": "cancelled"}}, jobs_lock=threading.Lock(), time=T)
    exec(src[src.index("def film_state("):src.index("# ---- HERESY 3513: a reel of the chorus")], ns)
    two_pages = [ns["film_state"]("k", lambda: {"exists": True})[0] for _ in range(2)]
    ns["jobs"]["k"]["told"] -= 11
    check("a cut that failed is said to a second page too, not «ready» of the film before; then forgotten", two_pages == [500, 500] and ns["film_state"]("k", lambda: {"exists": True}) == (200, {"exists": True}) and "k" not in ns["jobs"]
          and ns["film_state"]("s", lambda: {"exists": False})[1].get("stopped"), two_pages)
    p3 = V.get(kit, "t")
    p3.pop("exists")
    p3.pop("titles_look")
    for q in p3["shots"]:
        q.pop("frame", None), q.pop("video", None)
    V._write(kit, "t", p3)
    V.clip(kit, "t", kit / "a.wav", None, {}, rows=rows, lyrics=True, titles=True, shape="9:16", span=part)
    fr = frame(f, 8.0)
    check("no picture and no cover: a quiet ground, never the storyboard's card; the plain words too", 15 < fr[2:8].mean() < 90 and V._kept(f)["titles"] and V._kept(f)["lines"] > 3, fr[2:8].mean())
finally:
    shutil.rmtree(kit, ignore_errors=True)
print(f"{n_ok} ok, {len(bad)} failed" + (": " + "; ".join(bad) if bad else ""))
sys.exit(1 if bad else 0)
