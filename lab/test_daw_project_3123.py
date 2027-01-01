"""HERESY 3123 (DAW Ф2 · 01, Viktor 29.11.2026: «позволить пользователю использовать DAW как отдельно стоящий инструмент с чистым проектом»): a DAW
project of its own. Made in words and numbers (bars at a tempo in a meter, or seconds), a take of the Musician's world whose sound is silence and
whose set has no stem and no rest; the Library's row says «project» (a title holding «import» too); its grid is its own tempo and meter, never
heard, the hand's settings kept; a sound file of one's own becomes a lane (its rate and sides the project's, its family by its name), and one
longer than the project grows it to whole bars, every lane padded and still itself, refused while a job runs on it; on any other take a longer
file is cut at its end and says by how much; a MIDI file longer than the project grows it so none of its notes is cut; the DAW's mix of a project
is a take of its own, «· mix 1», the project its parent, the Musician's, filed where the project stands, its kind «projectmix». In a temporary
Studio (lab.py loaded with its outputs and user folders elsewhere), on the processor, no card, never Viktor's Library.
    python3 lab/test_daw_project_3123.py"""
import importlib.util
import io
import json
import math
import shutil
import sys
import tempfile
import time
import wave
from pathlib import Path

import numpy as np
import soundfile as sf

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import collection  # noqa: E402
import daw  # noqa: E402
import daw_project as dp  # noqa: E402
import orchestra  # noqa: E402

bad, n_ok = [], 0


def check(what, ok, got=""):
    global n_ok
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:500] + ")"))
    if ok:
        n_ok += 1
    else:
        bad.append(what)


def wav_body(secs, rate=44100, ch=1, hz=110.0):
    """A sine as 16-bit WAV bytes (a file of one's own: another rate, one side)."""
    n = int(round(secs * rate))
    x = (0.4 * np.sin(2 * np.pi * hz * np.arange(n) / rate) * 32767).astype("<i2")
    b = io.BytesIO()
    w = wave.open(b, "wb")
    w.setnchannels(ch)
    w.setsampwidth(2)
    w.setframerate(rate)
    w.writeframes(np.repeat(x[:, None], ch, axis=1).tobytes())
    w.close()
    return b.getvalue()


def refused(fn, what, words=""):
    try:
        fn()
        check("refused: " + what, False, "accepted")
    except (ValueError, FileNotFoundError) as e:
        check("refused: " + what + " («" + str(e)[:70] + "»)", words.lower() in str(e).lower(), str(e))


def derived_of(d):
    return [json.load(open(p, encoding="utf-8")) for p in sorted(Path(d).glob("derived/*/manifest.json"))]


tmp = Path(tempfile.mkdtemp(prefix="dawproj-"))
spec = importlib.util.spec_from_file_location("lab_under_test", HERE / "lab.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)
lab.OUTPUTS = tmp / "outputs"
lab.OUTPUTS.mkdir(parents=True)
lab.USER_DIR = tmp / "user"
lab.USER_DIR.mkdir(parents=True)
(lab.USER_DIR / "settings.json").write_text("{}")
OUT = lab.OUTPUTS
try:
    print("the project asked for, in words and numbers")
    p = dp.plan({"bars": 8, "bpm": 120, "meter": "4/4"})
    check("8 bars of 4/4 at 120 bpm: 16 s, its bars kept", p == {"seconds": 16.0, "bpm": 120.0, "num": 4, "den": 4, "bars": 8}, p)
    p = dp.plan({"bars": 3, "bpm": 90, "meter": "6/8"})
    check("  3 bars of 6/8 at 90 (quarters) a minute: a bar of 2 s, 6 s", abs(p["seconds"] - 6.0) < 1e-9 and p["num"] == 6 and p["den"] == 8, p)
    p = dp.plan({"seconds": 30, "meter": "3/4"})
    check("  30 seconds in 3/4: no bars, 120 bpm when none is said", p["seconds"] == 30.0 and p["bars"] is None and p["bpm"] == 120.0 and p["num"] == 3, p)
    refused(lambda: dp.plan({"bars": 4, "meter": "5/3"}), "a meter of 5/3", "meter")
    refused(lambda: dp.plan({"bars": 4, "bpm": 10}), "a tempo of 10", "tempo")
    refused(lambda: dp.plan({"bars": 0}), "no bars", "one bar")
    refused(lambda: dp.plan({"seconds": "nan"}), "a length that is no number", "one second")
    refused(lambda: dp.plan({"seconds": 4000}), "more than an hour", "an hour")

    print("a project made")
    made = lab.daw_project.new(OUT, "Import of a groove", {"bars": 2, "bpm": 120, "meter": "4/4"}, lab.name_rule.check)
    P = made["name"]
    pd = OUT / P
    a, r = sf.read(str(pd / "audio.wav"), always_2d=True)
    fi = sf.info(str(pd / "audio.wav"))
    check("a take of its own named «…-project-…»: its sound silence, 4 s at 48 kHz, two sides, 24-bit",
          "-project-" in P and len(a) == 4 * 48000 and r == 48000 and a.shape[1] == 2 and not np.abs(a).max() and fi.subtype == "PCM_24", (P, a.shape, r, fi.subtype))
    meta = json.load(open(pd / "meta.json"))
    req = json.load(open(pd / "request.json"))
    check("  its meta the Musician's (realm creator, written on it) and made by the DAW; its request the project's block",
          meta["realm"] == "creator" and meta["model"] == "daw" and abs(meta["seconds"] - 4) < 1e-6 and req["project"]["bars"] == 2 and req["project"]["bpm"] == 120, (meta, req))
    sman = json.load(open(pd / "derived/stems-project/manifest.json"))
    check("  its set of stems: mode project, no stem", sman["kind"] == "stems" and sman["mode"] == "project" and sman["files"] == [], sman)
    refused(lambda: lab.daw_project.new(OUT, "a/b", {"bars": 2}, lab.name_rule.check), "a title the names' rule refuses", "cannot hold")
    check("  nothing made for the title refused", len([x for x in OUT.iterdir() if x.is_dir()]) == 1, sorted(x.name for x in OUT.iterdir()))
    row = collection._own_part(pd)
    check("the Library's row: kind «project» (though its title holds «import»), not an instrumental, the Musician's",
          row["kind"] == "project" and not row["instrumental"] and row["own_realm"] == "creator" and row["fixed_realm"], row)
    info = daw.set_info(pd, "derived/stems-project", derived_of(pd))
    check("the DAW's set: no strip, no rest, the project's tempo, meter and length", info["strips"] == [] and info["rest"] is None and info["project"]["num"] == 4
          and info["seconds"] == 4.0 and info["mode"] == "project", info)

    print("its bar grid, its own")
    g = lab.take_grid(P)
    check("bars every 2 s from 0 (4/4 at 120), beats every half second, «the project's 120 bpm», nothing heard",
          g["how"] == "project" and g["bars"][:2] == [0.0, 2.0] and g["beats"][:3] == [0.0, 0.5, 1.0] and g["bpm"] == 120.0 and g["said"].startswith("the project's 120 bpm")
          and g["prior"]["from"] == "project" and g["phase_how"] == "the project's", {k: g.get(k) for k in ("how", "bars", "bpm", "said", "phase_how")})
    g = lab.take_grid(P, {"num": 3})
    g2 = lab.take_grid(P)
    check("  the hand's three beats a bar: bars every 1.5 s, kept for the next reading", g["bars"][:3] == [0.0, 1.5, 3.0] and g2["bars"][:3] == [0.0, 1.5, 3.0] and g2["num"] == 3,
          (g["bars"], g2["bars"]))
    g = lab.take_grid(P, {"reset": True})
    check("  reset: the project's four again", g["bars"][:2] == [0.0, 2.0] and g["settings"] == {}, g["bars"])

    print("a sound file of one's own as a lane")
    m1 = lab.daw_audio_lane(P, "Bass line.wav", wav_body(3.0))
    f1 = m1["files"][0]
    x1, r1 = sf.read(str(pd / f1["path"]), always_2d=True)
    check("one lane «audio_bass_line», «Audio · Bass line», its family bass; at the project's 48 kHz on two sides, the project's 4 s",
          f1["track"] == "audio_bass_line" and f1["title"] == "Audio · Bass line" and f1.get("family") == "bass" and m1["kind"] == "audio-lane"
          and r1 == 48000 and x1.shape == (4 * 48000, 2), (f1, x1.shape, r1))
    check("  its sound where the file was (3 s), silence after it, nothing cut", np.abs(x1[: 3 * 48000 - 100]).max() > 0.3 and not np.abs(x1[3 * 48000 + 100:]).max()
          and m1["cut_seconds"] == 0 and "grown" not in m1, (np.abs(x1[:144000]).max(), m1.get("cut_seconds")))
    info = daw.set_info(pd, "derived/stems-project", derived_of(pd))
    st = {s["name"]: s for s in info["strips"]}
    check("  the DAW shows it as a lane a file added, with its family", list(st) == ["audio_bass_line"] and st["audio_bass_line"].get("added")
          and st["audio_bass_line"].get("family") == "bass", info["strips"])
    (pd / "peaks.json").write_text('{"peaks": [0.0], "seconds": 4}')
    print("a file longer than the project")
    m2 = lab.daw_audio_lane(P, "pad.wav", wav_body(9.3, rate=48000, ch=2, hz=220.0))
    x1b, _ = sf.read(str(pd / f1["path"]), always_2d=True)
    a2, _ = sf.read(str(pd / "audio.wav"), always_2d=True)
    req = json.load(open(pd / "request.json"))
    meta = json.load(open(pd / "meta.json"))
    check("the project grows to whole bars: 9.3 s held in 5 bars, 10 s; its silence, its meta and its block follow; its peaks drawn anew",
          m2.get("grown", {}).get("seconds") == 10.0 and len(a2) == 10 * 48000 and abs(meta["seconds"] - 10) < 1e-6 and req["project"]["bars"] == 5
          and abs(req["project"]["seconds"] - 10) < 1e-6 and not (pd / "peaks.json").exists(), (m2.get("grown"), len(a2), meta["seconds"], req["project"]))
    check("  the first lane padded with silence to 10 s, still itself in its first 4 s (24-bit, sample for sample)",
          len(x1b) == 10 * 48000 and np.abs(x1b[:4 * 48000] - x1).max() < 1e-6 and not np.abs(x1b[4 * 48000:]).max(), (len(x1b),))
    x2, _ = sf.read(str(pd / m2["files"][0]["path"]), always_2d=True)
    check("  the new lane whole: 9.3 s of it, nothing cut, a name of its own (audio_pad), no family", len(x2) == 10 * 48000 and m2["cut_seconds"] == 0
          and m2["files"][0]["track"] == "audio_pad" and "family" not in m2["files"][0] and np.abs(x2[int(9.2 * 48000):int(9.25 * 48000)]).max() > 0.3, m2)
    info = daw.set_info(pd, "derived/stems-project", derived_of(pd))
    check("  the DAW reads 10 s and both lanes", info["seconds"] == 10.0 and sorted(s["name"] for s in info["strips"]) == ["audio_bass_line", "audio_pad"], info["seconds"])
    m3 = lab.daw_audio_lane(P, "Bass line.wav", wav_body(1.0))
    check("  the same name again is another lane (audio_bass_line_2), never a version of the first", m3["files"][0]["track"] == "audio_bass_line_2", m3["files"][0])
    with lab.jobs_lock:
        lab.jobs[f"stems:{P}:x"] = {"status": "running", "kind": "stems"}
    before = sorted(x.name for x in (pd / "derived").iterdir())
    refused(lambda: lab.daw_audio_lane(P, "long.wav", wav_body(12.0)), "growing while a job runs on the project", "nothing runs")
    check("  nothing laid, nothing grown", sorted(x.name for x in (pd / "derived").iterdir()) == before and sf.info(str(pd / "audio.wav")).duration == 10.0, before)
    with lab.jobs_lock:
        lab.jobs.pop(f"stems:{P}:x", None)
    refused(lambda: lab.daw_audio_lane(P, "not.wav", b"RIFF0000WAVEnothing"), "bytes that are no sound", "")

    print("on a take that is no project")
    T = "20261129-120000-01-plain"
    td = OUT / T
    (td / "derived").mkdir(parents=True)
    sf.write(str(td / "audio.wav"), np.zeros((3 * 48000, 2)), 48000, subtype="PCM_24")
    json.dump({"title": "plain", "seconds": 3}, open(td / "meta.json", "w"))
    json.dump({"title": "plain", "lyrics": "la"}, open(td / "request.json", "w"))
    m4 = lab.daw_audio_lane(T, "loop.flac", wav_body(5.0))
    x4, _ = sf.read(str(td / m4["files"][0]["path"]), always_2d=True)
    check("a longer file is cut at the take's end, and says by how much (2 s); the take keeps its 3 s", len(x4) == 3 * 48000 and abs(m4["cut_seconds"] - 2.0) < 0.01
          and "grown" not in m4 and sf.info(str(td / "audio.wav")).duration == 3.0, m4)
    refused(lambda: dp.grow(td, 9), "a take that is no project grows", "only a DAW project")
    check("  its grid is heard as ever, not the project's (no project block)", dp.of(td) is None, dp.of(td))

    why = orchestra.renderers_missing(lab.KIT)
    if why or not orchestra.gm_bank(lab.KIT):
        print("  skip  the MIDI file's lanes: " + (why or "no GM bank here"))
    else:
        import mido
        print("a MIDI file longer than the project")
        mf = mido.MidiFile(type=1, ticks_per_beat=480)
        t = mido.MidiTrack()
        mf.tracks.append(t)
        t.append(mido.MetaMessage("set_tempo", tempo=500000, time=0))
        t.append(mido.Message("program_change", channel=0, program=33, time=0))
        t.append(mido.Message("note_on", channel=0, note=40, velocity=100, time=0))
        t.append(mido.Message("note_off", channel=0, note=40, velocity=0, time=480 * 4))
        t.append(mido.Message("note_on", channel=0, note=43, velocity=90, time=480 * 16))     # 10 s at 120
        t.append(mido.Message("note_off", channel=0, note=43, velocity=0, time=480 * 2))      # ends at 11 s
        buf = io.BytesIO()
        mf.save(file=buf)
        j = lab.midi_lanes_async(P, "late.mid", buf.getvalue())
        key = next(k for k in lab.jobs if k.startswith(f"midilanes:{P}:"))
        lab.job_stop(key)                                # HERESY 3573: stopped on its way: the project is as long as it was, no lane half laid
        for _ in range(100):
            if (key not in lab.jobs or lab.jobs[key].get("status") == "failed") and not list(pd.glob("derived/*.part")):
                break
            time.sleep(0.1)
        check("stopped on its way: the project not a second longer, nothing half laid", sf.info(str(pd / "audio.wav")).duration == 10.0 and not list(pd.glob("derived/*.part")),
              (sf.info(str(pd / "audio.wav")).duration, list(pd.glob("derived/*.part"))))
        with lab.asked_by("press"):
            j = lab.midi_lanes_async(P, "late.mid", buf.getvalue())
        man, t0 = None, time.time()
        while time.time() - t0 < 300:
            man = next((m for m in derived_of(pd) if m.get("id") == j.get("id")), None)
            with lab.jobs_lock:
                job = next((v for k, v in lab.jobs.items() if k.startswith(f"midilanes:{P}:")), None)
            if man or (job and job.get("status") == "failed"):
                break
            time.sleep(0.5)
        check("the project grew as the lanes landed (11 s and a tail of 2 s held in 7 bars, 14 s)", sf.info(str(pd / "audio.wav")).duration == 14.0, sf.info(str(pd / "audio.wav")).duration)
        check("  its lane laid, not one note cut", bool(man) and man.get("cut_notes") == 0, (man or {}).get("cut_notes") if man else job)
        if man:
            lane = next(f for f in man["files"] if f.get("track"))
            xl, _ = sf.read(str(pd / lane["path"]), always_2d=True)
            x1c, _ = sf.read(str(pd / f1["path"]), always_2d=True)
            check("  the lane and the lanes before it of the project's 14 s, the second note sounding at 10.5 s", len(xl) == 14 * 48000 and len(x1c) == 14 * 48000
                  and np.abs(xl[int(10.3 * 48000):int(10.7 * 48000)]).max() > 0.01, (len(xl), len(x1c)))

    print("the project's mix, a take of its own")
    lab.collection.collection_post(lab.config_dir(), OUT, {"op": "ws-create", "workspace": "Songs"})
    lab.collection.collection_post(lab.config_dir(), OUT, {"op": "ws-add", "workspace": "Songs", "names": [P]})
    secs = sf.info(str(pd / "audio.wav")).duration
    job = lab.daw_async(P, "derived/stems-project", {"schema": "ruach.mix/1", "strips": {"audio_pad": {"mute": True}}}, {})
    man, t0 = None, time.time()
    while time.time() - t0 < 300:
        man = next((m for m in derived_of(pd) if m.get("id") == job["id"]), None)
        with lab.jobs_lock:
            jj = lab.jobs.get(f"daw:{P}:{job['id']}")
        if man or (jj and jj.get("status") == "failed"):
            break
        time.sleep(0.5)
    tk = (man or {}).get("take") or {}
    check("the mix lands in the project's tree, and its take beside it: «Import of a groove · mix 1», filed into Songs where the project stands",
          bool(man) and tk.get("title") == "Import of a groove · mix 1" and tk.get("workspaces") == ["Songs"] and "take_error" not in man,
          {k: (man or {}).get(k) for k in ("take", "take_error")} if man else jj)
    if tk.get("name"):
        md = OUT / tk["name"]
        mreq = json.load(open(md / "request.json"))
        mmeta = json.load(open(md / "meta.json"))
        mx, _ = sf.read(str(pd / man["files"][0]["path"]), always_2d=True)
        ta, tr_ = sf.read(str(md / "audio.wav"), always_2d=True)
        check("  its sound the mix itself: the project's length at 48 kHz, 24-bit, sample for sample within 24-bit rounding; the bass line in it",
              tr_ == 48000 and len(ta) == len(mx) == int(round(secs * 48000)) and np.abs(ta - mx).max() < 2e-4 and np.abs(ta[:3 * 48000]).max() > 0.1
              and sf.info(str(md / "audio.wav")).subtype == "PCM_24", (len(ta), len(mx), float(np.abs(ta - mx).max())))
        check("  the project its parent, «what» mix, its request saying from which project and mix; the Musician's written on it",
              mreq["parent"] == P and mreq["what"] == "mix" and mreq["project_mix"] == {"project": P, "title": "Import of a groove", "branch": job["id"]}
              and mmeta["realm"] == "creator" and "-mix-" in tk["name"], (mreq, mmeta))
        mrow = collection._own_part(md)
        cat = collection.catalog(OUT, lab.config_dir())
        crow = next((x for x in cat["takes"] if x["name"] == tk["name"]), {})
        check("  the Library's row: kind «projectmix», its parent the project, in Songs, the Musician's", mrow["kind"] == "projectmix" and mrow["parent"] == P
              and "Songs" in crow.get("workspaces", []) and crow.get("realm", "creator") == "creator", (mrow, {k: crow.get(k) for k in ("workspaces", "realm", "kind")}))
        prow = next((x for x in cat["takes"] if x["name"] == P), {})
        check("  the project still a project, its tree holding the mix", prow.get("kind") == "project" and "daw" in prow.get("derived", []) and "audio-lane" in prow.get("derived", []),
              {k: prow.get(k) for k in ("kind", "derived")})
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print(f"{n_ok} passed, {len(bad)} failed" + ("" if not bad else ": " + "; ".join(bad)))
sys.exit(1 if bad else 0)
