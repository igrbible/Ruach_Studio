"""HERESY 3118 (a tester's question, 29.11.2026): a MIDI file of one's own as the DAW's lanes. parse() reads the parts through the file's tempo map
with their own velocities; into_take() lays them beside a take's stems as lanes the DAW shows (their family with them), played by the GM bank;
the orchestra plays a lane again from its notes as written (its own velocities, no MuScriptor) and what it makes is a version of that lane;
a MIDI file alone becomes a take whose set of stems is its parts, a neutral mix the take again. Renders on the processor with the GM bank here
(FluidSynth), no card, no take of the Library. python3 lab/test_midi_lanes_3118.py"""
import io
import json
import shutil
import sys
import tempfile
from pathlib import Path

import mido
import numpy as np
import soundfile as sf

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import daw  # noqa: E402
import midi_lanes as ml  # noqa: E402
import orchestra  # noqa: E402

KIT = HERE.parent
bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:400] + ")"))
    if not ok:
        bad.append(what)


def song():
    """Two seconds at 120 bpm, then 60 bpm: a named bass (program 33), unnamed drums, a piano; a note on the drums never let go."""
    m = mido.MidiFile(type=1, ticks_per_beat=480)
    t0 = mido.MidiTrack(); m.tracks.append(t0)
    t0.append(mido.MetaMessage("set_tempo", tempo=500000, time=0))
    t0.append(mido.MetaMessage("set_tempo", tempo=1000000, time=1920))       # 4 beats at 120 = 2 s, then a beat is 1 s
    b = mido.MidiTrack(); m.tracks.append(b)
    b.append(mido.MetaMessage("track_name", name="Fat Bass", time=0))
    b.append(mido.Message("program_change", channel=0, program=33, time=0))
    for k, (p, v) in enumerate([(40, 100), (43, 60), (45, 127)]):
        b.append(mido.Message("note_on", channel=0, note=p, velocity=v, time=0 if k == 0 else 0))
        b.append(mido.Message("note_off", channel=0, note=p, velocity=0, time=960))   # each two beats
    dr = mido.MidiTrack(); m.tracks.append(dr)
    for k in range(4):
        dr.append(mido.Message("note_on", channel=9, note=36 if k % 2 == 0 else 38, velocity=90 + k, time=0 if k == 0 else 240))
        dr.append(mido.Message("note_on", channel=9, note=36 if k % 2 == 0 else 38, velocity=0, time=240))
    dr.append(mido.Message("note_on", channel=9, note=42, velocity=70, time=0))     # never let go: ends with its track
    dr.append(mido.Message("note_on", channel=9, note=36, velocity=80, time=480))
    dr.append(mido.Message("note_off", channel=9, note=36, velocity=0, time=240))
    pn = mido.MidiTrack(); m.tracks.append(pn)
    pn.append(mido.Message("note_on", channel=1, note=60, velocity=50, time=2400))
    pn.append(mido.Message("note_off", channel=1, note=60, velocity=0, time=480))
    buf = io.BytesIO(); m.save(file=buf)
    return buf.getvalue()


data = song()
print("the file read")
parts = ml.parse(data)
by = {p["lane"]: p for p in parts}
check("three parts, named and laned: the bass by its track, the drums and the piano by their family",
      [p["lane"] for p in parts] == ["midi_bass", "midi_drums", "midi_piano"] and by["midi_bass"]["name"] == "Fat Bass" and by["midi_drums"]["name"] == "Drums"
      and by["midi_piano"]["name"] == "Piano", [(p["lane"], p["name"]) for p in parts])
bn = by["midi_bass"]["notes"]
check("the bass through the tempo map: 0–1 s, 1–2 s, then two beats at 60 bpm, 2–4 s", [(n[0], n[1]) for n in bn] == [(0.0, 1.0), (1.0, 2.0), (2.0, 4.0)], bn)
check("  its own velocities kept (100, 60, 127) and its program 33, its family bass, the orchestra's bass",
      by["midi_bass"]["velocities"] == [100, 60, 127] and bn[0][3] == 33 and by["midi_bass"]["family"] == "bass" and by["midi_bass"]["orch"] == "bass", by["midi_bass"])
dn = by["midi_drums"]["notes"]
check("the drums on channel 10: drum notes, program 0; the hi-hat never let go ends with its track", all(n[4] for n in dn) and any(n[2] == 42 and n[1] > n[0] for n in dn), dn)
check("the piano after the tempo change: 2400 ticks = 2 s + 0 s… at 60 bpm, 3.0–4.0 s", [(n[0], n[1]) for n in by["midi_piano"]["notes"]] == [(3.0, 4.0)], by["midi_piano"]["notes"])
for raw, why in ((b"RIFF....WAVE", "not MThd"), (b"", "empty")):
    try:
        ml.parse(raw)
        check("refused: " + why, False, "accepted")
    except ValueError as e:
        check("refused: " + why + " («" + str(e)[:60] + "»)", True)
m2 = mido.MidiFile(type=1); m2.tracks.append(mido.MidiTrack([mido.MetaMessage("track_name", name="x", time=0)]))
b2 = io.BytesIO(); m2.save(file=b2)
try:
    ml.parse(b2.getvalue())
    check("refused: a file with no notes", False, "accepted")
except ValueError as e:
    check("refused: a file with no notes («" + str(e)[:40] + "»)", True)

why = orchestra.renderers_missing(KIT)
if why or not orchestra.gm_bank(KIT):
    print("  skip  the renders: " + (why or "no GM bank here"))
else:
    d = Path(tempfile.mkdtemp(prefix="midi3118-"))
    try:
        sr, secs = 48000, 3.5
        n = int(sr * secs)
        sf.write(str(d / "audio.wav"), np.zeros((n, 2), dtype=np.float32) + 1e-4, sr, subtype="PCM_24")
        sd = d / "derived" / "stems-vocals"
        sd.mkdir(parents=True)
        sf.write(str(sd / "vocals.flac"), np.zeros((n, 2), dtype=np.float32), sr, subtype="PCM_24")
        json.dump({"id": "stems-vocals", "kind": "stems", "mode": "vocals", "source": "the take",
                   "files": [{"name": "vocals", "file": "vocals.flac", "path": "derived/stems-vocals/vocals.flac"}]}, open(sd / "manifest.json", "w"))
        print("laid beside a take of 3.5 s")
        man = ml.into_take(KIT, d, data, "groove.mid", oid="midilanes-20261129-120000")
        lanes = [f for f in man["files"] if f.get("track")]
        check("three lanes and the file itself; one note past the take's end cut there (the piano's ends at 3.5)",
              [f["track"] for f in lanes] == ["midi_bass", "midi_drums", "midi_piano"] and (d / "derived/midilanes-20261129-120000/song.mid").read_bytes() == data,
              man)
        for f in lanes:
            a, r = sf.read(str(d / f["path"]), always_2d=True)
            check(f"  {f['track']}: the take's length and rate, sounding (peak {np.abs(a).max():.3f})", len(a) == n and r == sr and np.abs(a).max() > 0.01, (len(a), r))
        derived = [json.load(open(p)) for p in sorted(d.glob("derived/*/manifest.json"))]
        info = daw.set_info(d, "derived/stems-vocals", derived)
        st = {s["name"]: s for s in info["strips"]}
        check("the DAW shows them as lanes of their own beside the voice, each with its family", all(k in st and st[k].get("added") for k in ("midi_bass", "midi_drums", "midi_piano"))
              and st["midi_bass"].get("family") == "bass" and st["midi_drums"].get("family") == "drums", sorted(st))
        bass_path = st["midi_bass"]["path"]
        folder = orchestra.midi_set_of(d, bass_path, orchestra.only_for(bass_path))
        check("the bass lane's notes a MIDI set of its own (its source the lane's file), with their velocities",
              folder is not None and orchestra.given_velocities(folder, 3) == [100, 60, 127], folder)
        print("the orchestra plays the bass lane again")
        o = orchestra.make_version(KIT, d, bass_path, {"kind": "sf2", "file": orchestra.gm_bank(KIT), "bank": 0, "preset": 0, "label": "GM piano"}, "instead")
        check("from the notes as written: no MuScriptor set made, its midi the lane's own", o["midi"] == str(folder.relative_to(d)) and len(list(d.glob("derived/midi-small-*"))) == 0, o)
        derived = [json.load(open(p)) for p in sorted(d.glob("derived/*/manifest.json"))]
        st = {s["name"]: s for s in daw.set_info(d, "derived/stems-vocals", derived)["strips"]}
        check("what it made is a version of the bass lane", any(v["path"] == o["files"][0]["path"] for v in st["midi_bass"]["versions"]), st["midi_bass"]["versions"])
        print("a MIDI file alone as a take")
        lanes2, mix, parts2, lowered = ml.new_take_sound(KIT, data)
        t = d / "take2"
        (t / "derived").mkdir(parents=True)
        sf.write(str(t / "audio.wav"), mix, 48000, subtype="PCM_24")
        man2 = ml.stems_of(t, data, "groove.mid", lanes2, parts2, lowered)
        info2 = daw.set_info(t, "derived/stems-midi", [json.load(open(p)) for p in sorted(t.glob("derived/*/manifest.json"))])
        check("its set of stems is its parts, the take's length its last note's end and 2 s",
              [s["name"] for s in info2["strips"]] == ["midi_bass", "midi_drums", "midi_piano"] and abs(info2["seconds"] - 6.0) < 0.01, (info2["seconds"], [s["name"] for s in info2["strips"]]))
        rest, _ = sf.read(daw.io.BytesIO(daw.chunk(t, info2, daw.REST, "", 0, 5)))
        check("a neutral mix is the take again: the rest is silence (below −80 dBFS)", np.abs(rest).max() < 1e-4, np.abs(rest).max())
        check("  each part's MIDI set beside them", len(man2["midi_sets"]) == 3 and all((t / "derived" / s / "notes.json").is_file() for s in man2["midi_sets"]), man2.get("midi_sets"))
    finally:
        shutil.rmtree(d, ignore_errors=True)
print(("FAIL " + str(len(bad))) if bad else "all ok")
sys.exit(1 if bad else 0)
