"""HERESY 3571: a take sung to MP3 lives a whole life: Edit, Speed, the loop, the lifted stream, the music's changes and the DAW read its own sound.
And no reader of the lab spells «audio.wav» by itself again: every place that does is named here, with why it may."""
import ast
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.parse
from pathlib import Path

import numpy as np
import soundfile as sf

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import daw  # noqa: E402
import daw_resing  # noqa: E402
import lift_stream  # noqa: E402
import take_audio  # noqa: E402
import takeedit  # noqa: E402
import takeloop  # noqa: E402
import writer  # noqa: E402

bad = 0


def ok(what, yes, said=""):
    global bad
    bad += not yes
    print(("PASS  " if yes else "FAIL  ") + what + ("" if yes else f"  ({said})"))


with tempfile.TemporaryDirectory(prefix="m2-") as box:
    box = Path(box)
    outs, cache = box / "outputs", box / "cache"
    own, take_audio.CACHE = take_audio.CACHE, cache
    t = np.arange(48000 * 6) / 48000
    x = np.stack([0.4 * np.sin(2 * np.pi * 220 * t), 0.4 * np.sin(2 * np.pi * 330 * t)], 1).astype("float32")
    name = "20261228-120000-01-zz-mp3"
    d = outs / name
    d.mkdir(parents=True)
    sf.write(str(d / "audio.mp3"), x, 48000, format="MP3")
    (d / "meta.json").write_text(json.dumps({"title": "Песня", "seconds": 6.0, "format": "mp3"}), encoding="utf-8")
    (d / "request.json").write_text(json.dumps({"title": "Песня", "lyrics": "[Verse]\nla", "abc": ""}), encoding="utf-8")

    ok("the take's sound is found whatever its format", take_audio.of(d) == d / "audio.mp3" and take_audio.of(box) is None)
    w = take_audio.wav(d)
    info = sf.info(str(w))
    y, _ = sf.read(str(w), dtype="float32", always_2d=True)
    ok("as a WAV: 24 bits, its rate, its length, its level", w.suffix == ".wav" and info.subtype == "PCM_24" and info.samplerate == 48000 and abs(info.frames / 48000 - 6) < 0.1 and abs(float(np.abs(y[4800:-4800]).max()) - 0.4) < 0.05,
       (info, np.abs(y).max()))
    ok("  decoded once, kept in the cache, never beside the take", take_audio.wav(d) == w and w.parent == cache and sorted(f.name for f in d.iterdir()) == ["audio.mp3", "meta.json", "request.json"])
    ok("the lifted stream reads it", lift_stream.layout(w)[1:4] == (2, 48000, 24), lift_stream.layout(w))
    r = takeedit.make(outs, name, {"op": "crop", "spans": [[1.0, 3.0]], "title": "Песня · Verse"}, lambda n: outs / n)
    ok("Edit crops it: a new take, a WAV", abs(r["seconds"] - 2.0) < 0.05 and (outs / r["name"] / "audio.wav").is_file() and json.loads((outs / r["name"] / "meta.json").read_text(encoding="utf-8"))["format"] == "wav24", r)
    time.sleep(1.1)
    r = takeedit.make(outs, name, {"op": "speed", "factor": 1.25, "title": "Песня · faster"}, lambda n: outs / n)
    ok("  Speed too", abs(r["seconds"] - 4.8) < 0.15, r)
    takeloop.cut(take_audio.wav(d), 1.0, 2.0, box / "loop.wav")
    ok("a loop is cut from it", abs(sf.info(str(box / "loop.wav")).duration - 2.0) < 0.02)
    ok("the DAW and a line sung anew know its length", (daw_resing._audio(d) or [0])[0] > 5.9 and daw.take_sounds(name, d, []) and daw.take_sounds(name, d, [])[0]["spec"] == f"take:{name}")
    if shutil.which("ffmpeg"):
        (box / "out").mkdir()
        (box / "cfg.json").write_text("{}", encoding="utf-8")
        p = subprocess.run([sys.executable, str(HERE / "remaster_job.py"), str(d), str(box / "out"), str(box / "cfg.json")], capture_output=True, text=True, encoding="utf-8", timeout=300)
        (own / w.name).unlink(missing_ok=True)           # the job is a process of its own and decodes into the lab's cache
        ok("Remaster masters it", p.returncode == 0 and (box / "out" / "remaster_FINAL.wav").is_file(), p.stderr[-300:])
    # the Refiner's own steps that measure the song: a set of stems split from the MP3 take
    sd = d / "derived" / "stems-four"
    sd.mkdir(parents=True)
    for k in ("vocals", "drums"):
        sf.write(str(sd / f"{k}.flac"), x * 0.25, 48000, subtype="PCM_24")
    (sd / "manifest.json").write_text(json.dumps({"id": "stems-four", "kind": "stems", "mode": "four", "source": "the take", "files": [{"name": k, "file": k + ".flac"} for k in ("vocals", "drums")]}), encoding="utf-8")

    def step(script, src, params):
        out = box / ("step-" + script)
        out.mkdir()
        (box / "p.json").write_text(json.dumps(params), encoding="utf-8")
        p = subprocess.run([sys.executable, str(HERE / "builtin_steps" / "ruach" / script), str(src), str(out), str(box / "p.json")], capture_output=True, text=True, encoding="utf-8", timeout=300)
        return p.returncode, p.stdout + p.stderr[-300:]
    code, said = step("ambience.py", sd, {"layer": "thunder", "source": "synth", "level": -15, "strikes": 1, "place": "random", "public": True})
    ok("an ambient layer is laid under it", code == 0, said)
    code, said = step("report.py", sd / "vocals.flac", {})
    ok("Before and after holds a stem against it", code == 0 and "audio.mp3" in said, said)
    shutil.rmtree(d / "derived")

    # a backing sung to MP3: its score asked of the engine by the take's name (the engine reads its audio.mp3), not decoded and sent over
    code = next(n for n in ast.parse((HERE / "lab.py").read_text(encoding="utf-8")).body if isinstance(n, ast.FunctionDef) and n.name == "_backing_transcribe")
    asked = []
    ns = {"take_dir": lambda n: outs / n, "urllib": urllib, "os": os, "_wav_whole": lambda a: (b"RIFF", ""), "_engine_wait": lambda *a: None,
          "_engine_ask": lambda path, *a, **k: asked.append(path) or ({"abc": "X:1", "transcriber": "heretical"} if "result=1" in path else {"id": "j1"})}
    exec(compile(ast.Module(body=[code], type_ignores=[]), "lab.py", "exec"), ns)
    ns["_backing_transcribe"](name, "", take_audio.of(d), "heretical", {})
    ok("a backing sung to MP3 is transcribed by its take's name", asked[0].startswith("/transcribe?take=" + name), asked)
    asked.clear()
    ns["_backing_transcribe"](name, "derived/x/instrumental.flac", d / "derived/x/instrumental.flac", "heretical", {})
    ok("  a stem of it is sent as a sound", asked[0] == "/transcribe", asked)
    empty = outs / "20261228-120001-01-zz-none"
    empty.mkdir()
    try:
        take_audio.need(empty)
        ok("a folder without a sound: a plain refusal", False)
    except FileNotFoundError as e:
        ok("a folder without a sound: a plain refusal", "no sound of its own" in str(e))

    # the trash's day is the day it was thrown away, not the last save's (A-105)
    kit = box / "kit"
    kit.mkdir()
    doc = writer.post(kit, {"op": "put", "title": "Old one", "lyrics": "la"})
    f = next(p for p in kit.rglob(doc["id"] + ".json"))
    os.utime(f, (time.time() - 90 * 86400,) * 2)
    writer.post(kit, {"op": "delete", "id": doc["id"]})
    row = writer.post(kit, {"op": "trash"})["trash"][0]
    ok("the Writer's trash: dated by the throwing away", time.time() - row["deleted"] < 60, time.time() - row["deleted"])

# every «audio.wav» written out in a module of the lab, how many times and why it may stand there; a reader asks take_audio
MAY = {
    "take_audio.py": (1, "the helper itself"),
    "backing.py": (1, "written by the job"),
    "daw_project.py": (4, "a DAW project's own sound is always the WAV the lab wrote"),
    "dawproject.py": (2, "every format, by its own list"), "rpp.py": (2, "every format, by its own list"), "peakedge.py": (1, "every format, the engine's order"),
    "collection.py": (1, "every format, by its own list"), "radio_prep.py": (1, "every format, by its own list"), "stereo_guard.py": (1, "every format, by its own list"),
    "lab.py": (9, "written by the lab's own jobs, a project's, and two fallbacks beside take_audio"),
    "midi_lanes.py": (1, "a take the lab has just made from a MIDI file"),
    "reader.py": (4, "a reading, always written as a WAV"),
    "section.py": (3, "a fallback beside take_audio, and the joined take it writes"), "takeedit.py": (3, "the new take it writes"),
}
lit = re.compile(r"""["']audio\.wav["']""")
over = []
for p in sorted([*HERE.glob("*.py"), *(HERE / "builtin_steps").rglob("*.py")]):   # the Refiner's steps too: four of them knew WAV and FLAC alone
    if p.name.startswith("test_"):
        continue
    n = sum(len(lit.findall(line.split("  #")[0])) for line in p.read_text(encoding="utf-8").splitlines() if not line.lstrip().startswith("#"))
    if n > MAY.get(p.name, (0, ""))[0]:
        over.append(f"{p.name}: {n}, {MAY.get(p.name, (0, ''))[0]} may")
ok("no module spells the take's WAV by itself (ask take_audio)", not over, "; ".join(over))
print("bad:", bad)
sys.exit(1 if bad else 0)
