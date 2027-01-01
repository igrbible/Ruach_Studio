"""HERESY 3118 (Viktor 29.11.2026, a tester's question: «загрузить дорожку одного инструмента и чтобы… сгенерировал именно одну дорожку
инструмента… у меня есть миди или wav ударных или баса… чтобы студия создала по этой партитуре один инструмент»): a MIDI file of one's own as
the DAW's lanes, each part played by a sampled instrument of the MIDI orchestra (orchestra.py, its 3,800 patches and the GM bank).

  · parse(): the file's notes by part (a track's channel and program; the drums on channel 10), in seconds through its tempo map, each note's
    own velocity, the part named by its track or its General MIDI family;
  · into_take(): beside a take's stems: one lane a part (a file that says "track", daw.added_strips, 1929), of the take's length and rate,
    played by the GM bank (the drums by the kit the orchestra's map names, else GM's); each lane's notes a MIDI set of its own (its source the
    lane's file), so the orchestra plays them again with any instrument from the notes as written, not heard again (make_version reads them,
    their velocities with them);
  · new_take(): a MIDI file alone becomes a take: its parts rendered and summed into the take's sound (lab.py import_track), the parts its set
    of stems (derived/stems-midi), so the DAW opens on them and a neutral mix is the take again.
The file itself is kept beside the lanes (song.mid). Notes past the take's end are cut there, and the manifest says how many."""
import io
import json
import re
import shutil
import time
from pathlib import Path

import jobtable
import orchestra
import take_audio
import winx

FAMILIES = ((0, "piano"), (8, "keys"), (16, "organ"), (24, "guitar"), (32, "bass"), (40, "strings"), (48, "ensemble"), (56, "brass"),
            (64, "reed"), (72, "pipe"), (80, "lead"), (88, "pad"), (96, "fx"), (104, "ethnic"), (112, "percussive"), (120, "sfx"))
# a family → the stem kind the orchestra offers instruments for (orchestra.STEMS, the console's suggest)
ORCH = {"drums": "drums", "bass": "bass", "piano": "piano", "keys": "piano", "guitar": "guitar", "brass": "winds", "reed": "winds", "pipe": "winds"}
MAX_PARTS, MAX_BYTES, TAIL = 16, 4 * 1024 * 1024, 2.0


def family(program, drum):
    """A part's General MIDI family ("drums" on channel 10)."""
    if drum:
        return "drums"
    return next(f for lo, f in reversed(FAMILIES) if int(program) >= lo)


def parse(data):
    """The MIDI file's parts: [{name, family, orch, program, drum, notes: [[onset, offset, pitch, program, drum]], velocities}] in seconds
    (every track read through the file's one tempo map), in the order they first sound. ValueError aloud for what it cannot read."""
    import mido
    if not data or len(data) > MAX_BYTES:
        raise ValueError(f"a MIDI file of 1 byte to {MAX_BYTES // 1048576} MB")
    if bytes(data[:4]) != b"MThd":
        raise ValueError("not a MIDI file: it does not start with MThd")
    try:
        m = mido.MidiFile(file=io.BytesIO(bytes(data)))
    except Exception as e:                              # mido's own reasons, said
        raise ValueError(f"the MIDI file could not be read: {e}")
    if m.type == 2:
        raise ValueError("a MIDI file of type 2 (each track a song of its own) is not read: save it as type 0 or 1")
    tpb = m.ticks_per_beat or 480
    tempos = sorted({(t, msg.tempo) for tr in m.tracks for t, msg in _abs(tr) if msg.type == "set_tempo"})
    marks, sec, last, cur = [(0, 0.0, 500000)], 0.0, 0, 500000          # (tick, seconds at it, tempo from it)
    for t, tempo in tempos:
        sec += (t - last) * cur / 1e6 / tpb
        marks.append((t, sec, tempo))
        last, cur = t, tempo

    def at(tick):
        k = max(i for i, mk in enumerate(marks) if mk[0] <= tick)
        t0, s0, tp = marks[k]
        return s0 + (tick - t0) * tp / 1e6 / tpb

    parts = {}
    for ti, tr in enumerate(m.tracks):
        title, prog, held = "", {}, {}
        for t, msg in _abs(tr):
            if msg.type == "track_name" and not title:
                title = str(msg.name).strip()[:60]
            elif msg.type == "program_change":
                prog[msg.channel] = msg.program
            elif msg.type in ("note_on", "note_off"):
                ch, drum = msg.channel, msg.channel == 9
                p = 0 if drum else prog.get(ch, 0)
                key = (ti, ch, -1 if drum else p)
                if msg.type == "note_on" and msg.velocity > 0:
                    held.setdefault((ch, msg.note), []).append((t, msg.velocity, key))
                elif held.get((ch, msg.note)):
                    t0, vel, key0 = held[(ch, msg.note)].pop(0)
                    on, off = at(t0), at(max(t, t0 + 1))
                    part = parts.setdefault(key0, {"title": title, "program": key0[2], "drum": key0[1] == 9, "notes": [], "velocities": []})
                    part["notes"].append([round(on, 4), round(off, 4), int(msg.note), 0 if part["drum"] else int(key0[2]), part["drum"]])
                    part["velocities"].append(int(vel))
        for (ch, note), left in held.items():          # a note never let go ends with its track
            for t0, vel, key0 in left:
                part = parts.setdefault(key0, {"title": title, "program": key0[2], "drum": key0[1] == 9, "notes": [], "velocities": []})
                part["notes"].append([round(at(t0), 4), round(at(max(t0 + 1, _end(tr))), 4), int(note), 0 if part["drum"] else int(key0[2]), part["drum"]])
                part["velocities"].append(int(vel))
        for part in parts.values():
            part["title"] = part["title"] or title
    out = [p for p in parts.values() if p["notes"]]
    if not out:
        raise ValueError("the MIDI file has no notes")
    if len(out) > MAX_PARTS:
        raise ValueError(f"{len(out)} parts: {MAX_PARTS} at most (one lane a part)")
    out.sort(key=lambda p: min(n[0] for n in p["notes"]))
    seen = {}
    for p in out:
        order = sorted(range(len(p["notes"])), key=lambda i: (p["notes"][i][0], p["notes"][i][2]))
        p["notes"] = [p["notes"][i] for i in order]
        p["velocities"] = [p["velocities"][i] for i in order]
        p["family"] = family(p["program"], p["drum"])
        p["orch"] = ORCH.get(p["family"], "other")
        seen[p["family"]] = seen.get(p["family"], 0) + 1
        p["lane"] = "midi_" + p["family"] + ("" if seen[p["family"]] == 1 else f"_{seen[p['family']]}")
        word = re.sub(r"\s+", " ", p["title"]).strip()
        p["name"] = word or (p["family"].capitalize() + ("" if seen[p["family"]] == 1 else f" {seen[p['family']]}"))
    return out


def _abs(track):
    t = 0
    for msg in track:
        t += msg.time
        yield t, msg


def _end(track):
    return sum(msg.time for msg in track)


def _instrument(kit, d, part):
    """The instrument a part first plays on: the drums as the orchestra's map says (a take's own over the Studio's), else the GM bank (its own
    program for a melodic part)."""
    gm = orchestra.gm_bank(kit)
    if part["drum"]:
        own = orchestra.instrument_map(kit, d).get("drums")
        if own:
            return own
    if not gm:
        raise FileNotFoundError("no General MIDI bank here: Engine → Models → the MIDI orchestra's instruments fetch one")
    return {"kind": "sf2", "file": gm}


def render_part(kit, d, part, rate, frames, tmp):
    """A part through its first instrument into float32 (frames, 2) at rate, cut or padded to frames."""
    import numpy as np
    import soundfile as sf
    inst = _instrument(kit, d, part)
    k = part["lane"]
    if inst.get("kind") == "split":
        orchestra.render_split(kit, part["notes"], part["velocities"], [(lo, hi, x) for lo, hi, x in inst["ranges"]], Path(tmp) / f"{k}.wav", rate)
    else:
        mid = orchestra.write_mid(orchestra.prepare(kit, part["notes"], inst), part["velocities"], Path(tmp) / f"{k}.mid")
        orchestra.render(kit, mid, inst, Path(tmp) / f"{k}.wav", rate)
    a, _ = sf.read(str(Path(tmp) / f"{k}.wav"), always_2d=True, dtype="float32")
    a = a[:, :2] if a.shape[1] >= 2 else np.repeat(a, 2, axis=1)
    return np.pad(a, ((0, max(0, frames - len(a))), (0, 0)))[:frames], inst


def _midi_set(d, lane_path, part, inst, stamp):
    """The lane's notes as a MIDI set of its own (derived/midi-<lane>-<stamp>/): its source the lane's file, so orchestra.make_version plays
    them again as written (their velocities with them), never heard again by MuScriptor."""
    did = f"midi-{re.sub(r'[^a-z]', '', part['lane'])}-{stamp}"
    f = Path(d) / "derived" / did
    tmp = f.with_name(did + ".part")
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    orchestra.write_mid(part["notes"], part["velocities"], tmp / "song.mid")
    label = "drums" if part["drum"] else part["family"]
    Path(tmp / "notes.json").write_text(json.dumps({"notes": part["notes"], "instruments": [{"program": -1 if part["drum"] else part["program"], "label": label}],
               "velocities": part["velocities"]}), encoding="utf-8")
    man = {"id": did, "kind": "midi", "parent": Path(d).name, "source": lane_path, "size": "import", "only": orchestra.only_for(lane_path),
           "engine": "the file", "notes": len(part["notes"]), "instruments": [{"program": part["program"], "label": label}],
           "files": [{"file": "song.mid", "path": f"derived/{did}/song.mid", "kind": "midi", "title": "MIDI"},
                     {"file": "notes.json", "path": f"derived/{did}/notes.json", "kind": "text", "title": "the notes"}],
           "created": time.strftime("%Y-%m-%d %H:%M")}
    Path(tmp / "manifest.json").write_text(json.dumps(man, ensure_ascii=False, indent=2), encoding="utf-8")
    winx.replace_dir(tmp, f)   # HERESY 3462: the old aside first, deleted last (Windows held files)
    return did


def _cut(parts, seconds):
    """Each part's notes within the take's length (a note running past its end is shortened); how many were left out."""
    gone = 0
    for p in parts:
        keep = [i for i, n in enumerate(p["notes"]) if n[0] < seconds - 0.01]
        gone += len(p["notes"]) - len(keep)
        p["notes"] = [[n[0], min(n[1], seconds), n[2], n[3], n[4]] for n in (p["notes"][i] for i in keep)]
        p["velocities"] = [p["velocities"][i] for i in keep]
    return [p for p in parts if p["notes"]], gone


def into_take(kit, d, data, filename, job=None, oid=None, frames=0, grow=None):
    """The MIDI file's parts as lanes beside the take's stems (derived/<oid>/): a part a file of the take's length and rate that says its
    "track", the file itself as song.mid; each lane's MIDI set beside it. Returns the branch's manifest. HERESY 3573: a project that has to grow for the file grows at
    the very end (frames: the length it will have; grow(): it grown), so a file stopped on its way leaves neither a lane nor a longer project."""
    import soundfile as sf
    d = Path(d)
    src = take_audio.need(d)                             # HERESY 3571
    info = sf.info(str(src))
    rate, frames = info.samplerate, max(info.frames, int(frames))
    seconds = frames / rate
    parts, gone = _cut(parse(data), seconds)
    if not parts:
        raise ValueError("every note of the MIDI file starts after the take's end")
    oid = oid or "midilanes-" + time.strftime("%Y%m%d-%H%M%S")
    stamp = oid.split("-", 1)[1]
    tmp = d / "derived" / (oid + ".part")
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    try:
        return _lay(kit, d, data, filename, job, oid, stamp, tmp, parts, gone, rate, frames, grow)
    except BaseException:
        shutil.rmtree(tmp, ignore_errors=True)           # HERESY 3573: a stopped or a failed one left its half-made lanes
        raise


def _lay(kit, d, data, filename, job, oid, stamp, tmp, parts, gone, rate, frames, grow):
    """into_take's work: each part rendered into tmp, the branch put in its place, each lane's MIDI set beside it."""
    import soundfile as sf
    (tmp / "song.mid").write_bytes(bytes(data))
    files = [{"file": "song.mid", "path": f"derived/{oid}/song.mid", "kind": "midi", "title": "MIDI", "name": "MIDI · " + Path(filename).name}]
    sets = []
    for i, p in enumerate(parts):
        jobtable.still()
        if job is not None:
            job.update(status="running", stage=f"{p['name']} ({i + 1}/{len(parts)})", progress=round(i / len(parts), 3))
        a, inst = render_part(kit, d, p, rate, frames, tmp)
        name = p["lane"] + ".flac"
        sf.write(str(tmp / name), a, rate, subtype="PCM_24")
        path = f"derived/{oid}/{name}"
        files.append({"file": name, "path": path, "kind": "audio", "track": p["lane"], "title": "MIDI · " + p["name"], "name": "MIDI · " + p["name"],
                      "family": p["orch"], "notes": len(p["notes"]), "instrument": inst})
        sets.append((path, p, inst))
    for f in tmp.glob("midi_*.wav"):
        f.unlink()
    for f in tmp.glob("midi_*.mid"):
        f.unlink()
    man = {"id": oid, "kind": "midi-lanes", "parent": d.name, "source": "import:" + Path(filename).name, "label": "MIDI · " + Path(filename).name,
           "parts": len(parts), "cut_notes": gone, "files": files, "created": time.strftime("%Y-%m-%d %H:%M")}
    if grow is not None:
        grow()
    else:
        jobtable.lands()
    # HERESY 3573: written after the growing, which may wait for other jobs: whoever lists derived/*/manifest.json meanwhile read of lanes not in their place yet
    Path(tmp / "manifest.json").write_text(json.dumps(man, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.rename(d / "derived" / oid)
    man["midi_sets"] = [_midi_set(d, path, p, inst, stamp) for path, p, inst in sets]
    return man


def new_take_sound(kit, data, rate=48000):
    """A MIDI file alone as sound: its parts rendered ({lane: float32 (frames, 2)}), their sum, the parts; the length its last note's end and
    TAIL seconds."""
    import tempfile
    parts = parse(data)
    seconds = max(n[1] for p in parts for n in p["notes"]) + TAIL
    frames = int(round(seconds * rate))
    out, mix = {}, None
    with tempfile.TemporaryDirectory(prefix="midilanes-") as tmp:
        for p in parts:
            a, inst = render_part(kit, None, p, rate, frames, tmp)
            p["instrument"] = inst
            out[p["lane"]] = a
            mix = a.copy() if mix is None else mix + a
    import numpy as np
    peak = float(np.abs(mix).max()) if mix is not None else 0.0
    scale = 0.98 / peak if peak > 0.98 else 1.0         # parts and sum lowered alike: the sum stays their sum
    return {k: v * scale for k, v in out.items()}, mix * scale, parts, round(20 * np.log10(scale), 2) if scale < 1 else 0.0


def stems_of(d, data, filename, lanes, parts, lowered_db):
    """A take made from a MIDI file: its parts as its set of stems (derived/stems-midi, mode "midi", the take's sound their sum), the file
    beside them, each part's MIDI set. Returns the set's manifest."""
    import soundfile as sf
    d = Path(d)
    rate = sf.info(str(d / "audio.wav")).samplerate
    did, stamp = "stems-midi", time.strftime("%Y%m%d-%H%M%S")
    tmp = d / "derived" / (did + ".part")
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    (tmp / "song.mid").write_bytes(bytes(data))
    files = []
    for p in parts:
        name = p["lane"] + ".flac"
        sf.write(str(tmp / name), lanes[p["lane"]], rate, subtype="PCM_24")
        files.append({"name": p["lane"], "file": name, "path": f"derived/{did}/{name}", "title": "MIDI · " + p["name"], "family": p["orch"],
                      "notes": len(p["notes"]), "instrument": p.get("instrument")})
    man = {"id": did, "kind": "stems", "parent": d.name, "mode": "midi", "source": "the take", "models": ["the MIDI file " + Path(filename).name],
           "files": files, "midi": f"derived/{did}/song.mid", "lowered_db": lowered_db, "created": time.strftime("%Y-%m-%d %H:%M")}
    Path(tmp / "manifest.json").write_text(json.dumps(man, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.rename(d / "derived" / did)
    man["midi_sets"] = [_midi_set(d, f"derived/{did}/{p['lane']}.flac", p, p.get("instrument"), stamp) for p in parts]
    return man
