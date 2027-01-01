"""HERESY 1074: a take as a DAWproject. DAWproject is the open project format of Bitwig and PreSonus;
Bitwig, Studio One and Cubase import it. (It was made for openDAW beside the Studio; openDAW left with
HERESY 1102, the format stays for the DAWs that read it.)

A track for the mix and one for every stem the take has (derived/stems-*/), each a clip from 0 over the
whole song. The tempo and the meter come from the score (Q:, M:) or "NN bpm" in the style, else 120 4/4;
the warp is linear (beats ↔ seconds at that tempo), so nothing is stretched. Audio goes in as 24-bit WAV.
The layout follows a Bitwig export, as openDAW's tests had it.

HERESY 1134: as full as the REAPER project (1104): the score as note tracks, one a voice (the page's MIDI of the
ABC, as REAPER gets it), the sections ([Verse], [Chorus] …) as markers once Whisper has timed the take, and the
lyrics with the style in the metadata's comment (DAWproject has no text on the timeline). Waveform 14 imports it
(File > Import Other > Import a DAWproject file), as Bitwig, Studio One and Cubase do. The schema followed is the
format's own Project.xsd: Notes inside a Clip, Markers after the Lanes in the Arrangement.

HERESY 2201: the markers of your own (K in the DAW) go in beside the sections, red as their flags on the Studio's
ruler, their names exactly as typed.

DAW Ф5 · 07 (the mix out, asked with the DAW's mix): the lanes as the DAW plays them in place of the stems (daw_out.py), each the version it plays
printed with what lies on the lane, its Volume, Pan (the Studio's value; a host's panner law is its own), Mute and solo, its fader's and pan's
automation as Points on them; the rest a lane, the take as it came muted, the master's Volume and the song's fade; what has no counterpart in the
metadata's comment."""
import json, re, subprocess, time, uuid, zipfile
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr
import lineage                                     # HERESY 3456: bad_take

COLORS = {"mix": "#d99d10", "vocals": "#e05d5d", "instrumental": "#5d8de0", "drums": "#e0a85d", "bass": "#7d5de0",
          "other": "#5de09a", "piano": "#c0c0c0", "guitar": "#5dd0e0"}



# HERESY 1475: what waits, muted, when the project opens: the mix beside stems; a set's instrumental or whole voice beside its own
# parts; every set less detailed than the most detailed one the take has (its parts would double the same sound)
PARTS = {"instrumental": ("drums", "bass", "other", "guitar", "piano", "winds"), "vocals": ("lead_vocal", "backing_vocals")}
KIT = ("kick", "snare", "toms", "hihat", "ride", "crash")   # HERESY 3085: the drum kit's pieces beside the whole drums: these wait while the drums play
RANK = {"vocals": 0, "four": 1, "six": 2, "eight": 3, "own": 4}   # HERESY 3576: own, the stems the user brought: they sound, a set split here waits beside them, never both at once


def waiting(sources, modes):
    top = max([RANK.get(m, 0) for m in modes[1:]] or [-1])
    have = {}
    for (label, kind, src), mode in zip(sources, modes):
        have.setdefault(mode, set()).add(kind)
    out = []
    for (label, kind, src), mode in zip(sources, modes):
        if mode == "mix":
            out.append(len(sources) > 1)
        else:
            out.append(RANK.get(mode, 0) < top or any(n in have[mode] for n in PARTS.get(kind, ())) or (kind in KIT and "drums" in have[mode]))
    return out

def tempo_meter(req):
    """(bpm, numerator, denominator): the score's Q: and M:, else a bpm in the style, else 120 4/4."""
    abc, bpm, num, den = req.get("abc") or "", None, 4, 4
    m = re.search(r"^Q:\s*(?:(\d+)/(\d+)\s*=\s*)?(\d+(?:\.\d+)?)", abc, re.M)
    if m:
        q = float(m.group(3))
        if m.group(1):                                   # Q:1/8=160 is 80 quarter notes a minute
            q *= float(m.group(1)) / float(m.group(2)) * 4
        bpm = q
    m = re.search(r"^M:\s*(\d+)\s*/\s*(\d+)", abc, re.M)
    if m:
        num, den = int(m.group(1)), int(m.group(2))
    if bpm is None:
        m = re.search(r"(\d{2,3}(?:\.\d+)?)\s*bpm", req.get("style") or "", re.I)
        bpm = float(m.group(1)) if m else 120.0
    return max(20.0, min(666.0, bpm)), num, den


def _seconds(p):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                         capture_output=True, text=True, timeout=60, encoding="utf-8", errors="replace").stdout.strip()
    return float(out or 0)


def _points(nid, param, unit, pts, bpm):
    """DAW Ф5 · 07: a parameter's automation, its points straight lines, their times in beats as the arrangement's."""
    return (f'                <Points id="{nid()}" unit="{unit}">\n                    <Target parameter="{param}"/>\n' +
            "".join(f'                    <RealPoint time="{a * bpm / 60.0:.6f}" value="{v:.6f}" interpolation="linear"/>\n' for a, v in pts) +
            "                </Points>\n")


def mix_parts(work, p, ref, bpm, nid, master_ch, files):
    """DAW Ф5 · 07: the DAW's mix (daw_out.plan) as DAWproject tracks and their lanes: the take as it came, muted (a project's silence left out);
    each lane printed as the version it plays (24-bit at the set's rate, 32-bit float over full scale) with its Volume, Pan, Mute, solo and their automation; the note lanes
    (Ф3 · 08) as note tracks."""
    import numpy as np
    import soundfile as sf
    tracks, lanes, names = [], [], []

    def audio(label, kind, wav, secs, rate, mute, solo, vol, pan, vol_pts=None, pan_pts=None):
        beats = secs * bpm / 60.0
        names.append(label)
        tid, cid, vid, pid = nid(), nid(), nid(), nid()
        tracks.append(
            f'        <Track contentType="audio" loaded="true" id="{tid}" name={quoteattr(label)} color="{COLORS.get(kind, "#a0a0a0")}" comment="">\n'
            f'            <Channel audioChannels="2" destination="{master_ch}" role="regular" solo="{"true" if solo else "false"}" id="{cid}">\n'
            f'                <Mute value="{"true" if mute else "false"}" id="{nid()}" name="Mute"/>\n'
            f'                <Pan max="1.000000" min="0.000000" unit="normalized" value="{(pan + 1) / 2:.6f}" id="{pid}" name="Pan"/>\n'
            f'                <Volume max="{max(2.0, vol, *(vol * g for _a, g in vol_pts or [])):.6f}" min="0.000000" unit="linear" value="{vol:.6f}" id="{vid}" name="Volume"/>\n'   # its points are vol × g
            f'            </Channel>\n        </Track>\n')
        lanes.append(
            f'            <Lanes track="{tid}" id="{nid()}">\n                <Clips id="{nid()}">\n'
            f'                    <Clip time="0.0" duration="{beats:.6f}" playStart="0.0" loopStart="0.0" loopEnd="{beats:.6f}" fadeTimeUnit="beats" fadeInTime="0.0" fadeOutTime="0.0" enable="true" name={quoteattr(label)}>\n'
            f'                        <Clips id="{nid()}">\n'
            f'                            <Clip time="0.0" duration="{beats:.6f}" contentTimeUnit="beats" playStart="0.0" fadeTimeUnit="beats" fadeInTime="0.0" fadeOutTime="0.0">\n'
            f'                                <Warps contentTimeUnit="seconds" timeUnit="beats" id="{nid()}">\n'
            f'                                    <Audio algorithm="stretch" channels="2" sampleRate="{rate}" duration="{secs:.6f}" id="{nid()}">\n'
            f'                                        <File path="audio/{wav.name}"/>\n'
            f'                                    </Audio>\n'
            f'                                    <Warp time="0.0" contentTime="0.0"/>\n'
            f'                                    <Warp time="{beats:.6f}" contentTime="{secs:.6f}"/>\n'
            f'                                </Warps>\n                            </Clip>\n                        </Clips>\n'
            f'                    </Clip>\n                </Clips>\n' +
            (_points(nid, vid, "linear", [(a, vol * g) for a, g in vol_pts], bpm) if vol_pts else "") +
            (_points(nid, pid, "normalized", [(a, (x + 1) / 2) for a, x in pan_pts], bpm) if pan_pts else "") +
            "            </Lanes>\n")
    if ref is not None and not p["project"]:
        label, kind, src = ref
        wav = work / f"{len(files):02d}-{kind}.wav"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-ar", "48000", "-c:a", "pcm_s24le", str(wav)], check=True, timeout=600)
        files.append(wav)
        audio(label, kind, wav, _seconds(wav), 48000, True, False, 1.0, 0.0)
    for ln in p["lanes"]:
        safe = re.sub(r"[^\w.-]+", "_", ln["name"])
        wav = work / f"{len(files):02d}-{safe}.wav"
        y = np.asarray(ln["audio"]).T.astype(np.float32)
        sf.write(str(wav), y, p["rate"], subtype="PCM_24" if float(np.abs(y).max(initial=0.0)) <= 1.0 else "FLOAT")   # over full scale (its width, its trim): floating point
        files.append(wav)
        audio(ln["title"] + (" \u00b7 " + ln["version"] if ln["version"] else ""), "other" if ln["rest"] else ln["name"], wav, p["frames"] / p["rate"], p["rate"],
              ln["mute"], ln["solo"], ln["gain"], ln["pan"], ln["vol"], ln["pan_line"])
    for title, data in p["notes"]:                      # Ф3 · 08's note lanes (daw_out.note_lanes), a note track a voice, as the score's
        from rpp import midi_tracks
        div, voices = midi_tracks(data)
        for v in voices:
            notes, on = [], {}
            for tt, ev in v["events"]:
                kind, ch = ev[0] >> 4, ev[0] & 0x0F
                if kind == 9 and len(ev) > 2 and ev[2] > 0:
                    on.setdefault((ch, ev[1]), []).append((tt, ev[2]))
                elif kind in (8, 9) and len(ev) > 2 and on.get((ch, ev[1])):
                    t0, vel = on[(ch, ev[1])].pop(0)
                    if tt > t0:
                        notes.append((t0 / div, (tt - t0) / div, ch, ev[1], vel / 127.0))
            if not notes:
                continue
            notes.sort()
            end = max(n[0] + n[1] for n in notes)
            tid, cid = nid(), nid()
            label = title + " \u00b7 " + v["name"]
            names.append(label)
            tracks.append(
                f'        <Track contentType="notes" loaded="true" id="{tid}" name={quoteattr(label)} color="#a078c8" comment="">\n'
                f'            <Channel audioChannels="2" destination="{master_ch}" role="regular" solo="false" id="{cid}">\n'
                f'                <Mute value="false" id="{nid()}" name="Mute"/>\n'
                f'                <Pan max="1.000000" min="0.000000" unit="normalized" value="0.500000" id="{nid()}" name="Pan"/>\n'
                f'                <Volume max="2.000000" min="0.000000" unit="linear" value="1.000000" id="{nid()}" name="Volume"/>\n'
                f'            </Channel>\n        </Track>\n')
            lanes.append(
                f'            <Lanes track="{tid}" id="{nid()}">\n                <Clips id="{nid()}">\n'
                f'                    <Clip time="0.0" duration="{end:.6f}" playStart="0.0" enable="true" name={quoteattr(label)}>\n'
                f'                        <Notes id="{nid()}">\n'
                + "".join(f'                            <Note time="{a:.6f}" duration="{b:.6f}" channel="{c}" key="{k}" vel="{v_:.6f}" rel="{v_:.6f}"/>\n'
                          for a, b, c, k, v_ in notes) +
                f'                        </Notes>\n                    </Clip>\n                </Clips>\n            </Lanes>\n')
    return tracks, lanes, names


def build(kit, outputs, name, midi=None, cache=None, marks=None, midi_label="Score", daw=None):   # HERESY 2913: «MuScriptor» for a transcription
    """The take NAME as derived/dawproject/TITLE.dawproject inside the take (one, made again on each ask):
    the engine serves derived/ files itself (/library/file), whole and seekable, where the lab's proxy
    fails on files this big. Returns its path and what went in. DAW (Ф5 · 07): the DAW's mix ({set, mix, versions}, daw_out.plan): the lanes
    as they play in place of the stems; None, the take's stems as ever."""
    d = outputs / name
    if lineage.bad_take(name) or not (d / "meta.json").is_file():
        raise FileNotFoundError(f"no take {name}")
    meta = json.loads(Path(d / "meta.json").read_text(encoding="utf-8"))
    req = json.loads(Path(d / "request.json").read_text(encoding="utf-8")) if (d / "request.json").is_file() else {}
    title = meta.get("title") or name
    bpm, num, den = tempo_meter(req)
    # the take's own audio, whatever the engine wrote (WAV from the page, MP3 by the engine's default): HERESY 1116
    sources = [("Mix", "mix", next((d / f for f in ("audio.wav", "audio.flac", "audio.mp3") if (d / f).is_file()), d / "audio.wav"))]
    # HERESY 1169: a take may hold several sets of one kind (split from the take, from its debuzzed or upscaled file):
    # the newest of each kind goes in, the others would only double its tracks
    newest = {}
    for man in sorted(d.glob("derived/stems-*/manifest.json")):
        m = json.loads(Path(man).read_text(encoding="utf-8"))
        kind = m.get("mode") or "vocals"
        if kind not in newest or str(m.get("created") or "") >= str(newest[kind].get("created") or ""):
            newest[kind] = m
    modes = ["mix"]                                      # HERESY 1475: each track's set, for what sounds when the project opens
    for m in (newest[k] for k in sorted(newest)):
        for f in m.get("files", []):
            p = d / f["path"]
            if p.is_file():
                sources.append(((f.get("title") or f["name"].capitalize()) + ("" if m.get("mode") in (None, "vocals") else f" ({m['mode']})"), f["name"], p))   # 1463
                modes.append(m.get("mode") or "vocals")
    mutes = waiting(sources, modes)
    rows = None                                          # the lyric lines on Whisper's times, as the REAPER project reads them
    tpath = Path(cache) / f"{name}.timing.json" if cache else None
    if tpath and tpath.is_file() and tpath.stat().st_mtime >= sources[0][2].stat().st_mtime:
        t = json.loads(Path(tpath).read_text(encoding="utf-8"))
        rows = t.get("rows") if isinstance(t, dict) else t
    out_dir = d / "derived" / "dawproject"
    out_dir.mkdir(parents=True, exist_ok=True)
    safe = re.sub(r"[^\w.-]+", "_", title, flags=re.UNICODE).strip("_") or name
    work = out_dir / f".{safe}-{uuid.uuid4().hex[:8]}"
    work.mkdir()
    ids = iter(range(10 ** 6))
    nid = lambda: f"id{next(ids)}"
    tracks, lanes, files = [], [], []
    master_track, master_ch = nid(), nid()
    mixp, master_vol, master_points = None, 1.0, ""
    if daw is not None:                                  # DAW Ф5 · 07: the DAW's mix out
        import daw_out
        from rpp import derived_of
        mixp = daw_out.plan(d, daw, derived_of(d))
        tracks, lanes, mix_names = mix_parts(work, mixp, sources[0], bpm, nid, master_ch, files)
        master_vol = mixp["master"]["gain"]
    for (label, kind, src), muted in (() if mixp else zip(sources, mutes)):
        wav = work / f"{len(files):02d}-{kind}.wav"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-ar", "48000", "-c:a", "pcm_s24le", str(wav)], check=True, timeout=600)
        secs = _seconds(wav)
        beats = secs * bpm / 60.0
        files.append(wav)
        tid, cid = nid(), nid()
        tracks.append(
            f'        <Track contentType="audio" loaded="true" id="{tid}" name={quoteattr(label)} color="{COLORS.get(kind, "#a0a0a0")}" comment="">\n'
            f'            <Channel audioChannels="2" destination="{master_ch}" role="regular" solo="false" id="{cid}">\n'
            f'                <Mute value="{"true" if muted else "false"}" id="{nid()}" name="Mute"/>\n'   # the parts sound; the rest waits, muted (1475)
            f'                <Pan max="1.000000" min="0.000000" unit="normalized" value="0.500000" id="{nid()}" name="Pan"/>\n'
            f'                <Volume max="2.000000" min="0.000000" unit="linear" value="1.000000" id="{nid()}" name="Volume"/>\n'
            f'            </Channel>\n        </Track>\n')
        lanes.append(
            f'            <Lanes track="{tid}" id="{nid()}">\n                <Clips id="{nid()}">\n'
            f'                    <Clip time="0.0" duration="{beats:.6f}" playStart="0.0" loopStart="0.0" loopEnd="{beats:.6f}" fadeTimeUnit="beats" fadeInTime="0.0" fadeOutTime="0.0" enable="true" name={quoteattr(label)}>\n'
            f'                        <Clips id="{nid()}">\n'
            f'                            <Clip time="0.0" duration="{beats:.6f}" contentTimeUnit="beats" playStart="0.0" fadeTimeUnit="beats" fadeInTime="0.0" fadeOutTime="0.0">\n'
            f'                                <Warps contentTimeUnit="seconds" timeUnit="beats" id="{nid()}">\n'
            f'                                    <Audio algorithm="stretch" channels="2" sampleRate="48000" duration="{secs:.6f}" id="{nid()}">\n'
            f'                                        <File path="audio/{wav.name}"/>\n'
            f'                                    </Audio>\n'
            f'                                    <Warp time="0.0" contentTime="0.0"/>\n'
            f'                                    <Warp time="{beats:.6f}" contentTime="{secs:.6f}"/>\n'
            f'                                </Warps>\n                            </Clip>\n                        </Clips>\n'
            f'                    </Clip>\n                </Clips>\n            </Lanes>\n')
    said = [f"{len(sources)} audio track{'s' if len(sources) > 1 else ''}"] if mixp is None else \
        [mixp["said"][0] + (f"; not carried over: {len(mixp['untranslated'])} (the project's comment says what)" if mixp["untranslated"] else "")]
    if midi:                                             # HERESY 1134: the score, a note track a voice
        from rpp import midi_tracks
        div, voices = midi_tracks(midi)
        for v in voices:
            notes, on = [], {}
            for t, ev in v["events"]:
                kind, ch = ev[0] >> 4, ev[0] & 0x0F
                if kind == 9 and len(ev) > 2 and ev[2] > 0:
                    on.setdefault((ch, ev[1]), []).append((t, ev[2]))
                elif kind in (8, 9) and len(ev) > 2 and on.get((ch, ev[1])):
                    t0, vel = on[(ch, ev[1])].pop(0)
                    if t > t0:
                        notes.append((t0 / div, (t - t0) / div, ch, ev[1], vel / 127.0))
            if not notes:
                continue
            notes.sort()
            end = max(n[0] + n[1] for n in notes)
            tid, cid = nid(), nid()
            label = midi_label + " · " + v["name"]
            tracks.append(
                f'        <Track contentType="notes" loaded="true" id="{tid}" name={quoteattr(label)} color="#a078c8" comment="">\n'
                f'            <Channel audioChannels="2" destination="{master_ch}" role="regular" solo="false" id="{cid}">\n'
                f'                <Mute value="false" id="{nid()}" name="Mute"/>\n'
                f'                <Pan max="1.000000" min="0.000000" unit="normalized" value="0.500000" id="{nid()}" name="Pan"/>\n'
                f'                <Volume max="2.000000" min="0.000000" unit="linear" value="1.000000" id="{nid()}" name="Volume"/>\n'
                f'            </Channel>\n        </Track>\n')
            lanes.append(
                f'            <Lanes track="{tid}" id="{nid()}">\n                <Clips id="{nid()}">\n'
                f'                    <Clip time="0.0" duration="{end:.6f}" playStart="0.0" enable="true" name={quoteattr(label)}>\n'
                f'                        <Notes id="{nid()}">\n'
                + "".join(f'                            <Note time="{a:.6f}" duration="{b:.6f}" channel="{c}" key="{k}" vel="{v_:.6f}" rel="{v_:.6f}"/>\n'
                          for a, b, c, k, v_ in notes) +
                f'                        </Notes>\n                    </Clip>\n                </Clips>\n            </Lanes>\n')
        said.append(f"the score: {len(voices)} voice{'s' if len(voices) != 1 else ''} as notes")
    else:
        said.append("no score (the take has none, or the page sent none)")
    markers, pins = "", []                               # pins: (seconds, name, colour), the sections' and your own, in time order
    if rows:                                             # the sections, where Whisper heard them begin
        from rpp import sections
        secs_ = sections(req.get("lyrics") or "", rows)
        pins += [(a, sec, "#9e9e9e") for sec, a, b in secs_]
        said.append(f"sections: {len(secs_)} markers")
    else:
        said.append("no sections (the take is not timed yet: Refiner → Lyrics check)")
    from rpp import user_marks, marks_said               # HERESY 2201: the markers of your own, red as on the ruler
    mine, refused = user_marks(marks)
    pins += [(t, n, "#e05d5d") for t, n in mine]
    if marks_said(mine, refused):
        said.append(marks_said(mine, refused))
    if pins:
        markers = (f'        <Markers id="{nid()}">\n' +
                   "".join(f'            <Marker time="{a * bpm / 60.0:.6f}" name={quoteattr(n)} color="{c}"/>\n' for a, n, c in sorted(pins, key=lambda p: p[0])) +
                   '        </Markers>\n')
    master_vid = nid() if mixp else None
    if mixp and mixp["master"]["vol"]:                   # DAW Ф5 · 07: the song's fade on the master's Volume
        master_points = _points(nid, master_vid, "linear", [(a, master_vol * g) for a, g in mixp["master"]["vol"]], bpm)
    project = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Project version="1.0">\n'
        '    <Application name="Ruach Studio" version="2.0"/>\n    <Transport>\n'
        f'        <Tempo max="666.000000" min="20.000000" unit="bpm" value="{bpm:.6f}" id="{nid()}" name="Tempo"/>\n'
        f'        <TimeSignature denominator="{den}" numerator="{num}" id="{nid()}"/>\n    </Transport>\n    <Structure>\n'
        + "".join(tracks) +
        f'        <Track contentType="audio notes" loaded="true" id="{master_track}" name="Master" comment="">\n'
        f'            <Channel audioChannels="2" role="master" solo="false" id="{master_ch}">\n'
        f'                <Mute value="false" id="{nid()}" name="Mute"/>\n'
        f'                <Pan max="1.000000" min="0.000000" unit="normalized" value="0.500000" id="{nid()}" name="Pan"/>\n'
        f'                <Volume max="{max(2.0, master_vol):.6f}" min="0.000000" unit="linear" value="{master_vol:.6f}" id="{master_vid or nid()}" name="Volume"/>\n'
        f'            </Channel>\n        </Track>\n    </Structure>\n'
        f'    <Arrangement id="{nid()}">\n        <Lanes timeUnit="beats" id="{nid()}">\n' + "".join(lanes) +
        f'            <Lanes track="{master_track}" id="{nid()}">\n                <Clips id="{nid()}"/>\n{master_points}            </Lanes>\n'
        '        </Lanes>\n' + markers + '    </Arrangement>\n</Project>\n')
    metadata = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<MetaData>\n'
                f'    <Title>{escape(title)}</Title>\n    <Comment>{escape(("Style: " + (req.get("style") or "")[:2000] + ("\n\nLyrics:\n" + req["lyrics"][:20000] if (req.get("lyrics") or "").strip() else "")) + ("\n".join(daw_out.notes(mixp)) if mixp else ""))}</Comment>\n'
                f'    <Year>{time.strftime("%Y")}</Year>\n    <Website>Ruach Studio</Website>\n</MetaData>\n')
    if mixp:                                             # DAW Ф5 · 07 (the skeptic, 02.12.2026): MetaData.xsd's own order, Comment last (Title, Year,
        head, rest = metadata.split("    <Comment>", 1)   # Website, Comment); the export without the DAW's mix keeps 2.1.0's bytes until its tag
        comment, tail = rest.split("</Comment>\n", 1)
        metadata = head + tail.replace("</MetaData>\n", f"    <Comment>{comment}</Comment>\n</MetaData>\n")
    for old in out_dir.glob("*.dawproject"):            # one at a time: the last one made
        old.unlink()
    target = out_dir / f"{safe}.dawproject"
    with zipfile.ZipFile(target, "w", zipfile.ZIP_STORED) as z:        # WAV does not compress: stored is fast
        z.writestr("project.xml", project)
        z.writestr("metadata.xml", metadata)
        for f in files:
            z.write(f, "audio/" + f.name)
    for f in files:
        f.unlink()
    work.rmdir()
    if mixp:                                             # DAW Ф5 · 07: what went as the host's own, what has no counterpart
        return target, {"tracks": mix_names, "bpm": round(bpm, 2), "meter": f"{num}/{den}", "said": said,
                        "marks": len(mine), "mix": {"lanes": len(mixp["lanes"]), "untranslated": mixp["untranslated"], "set": mixp["set"],
                                "printed": {ln["name"]: ln["printed"] for ln in mixp["lanes"] if not ln.get("rest")}}}   # what each lane carries, kept by the lab
    return target, {"tracks": [s[0] for s in sources], "bpm": round(bpm, 2), "meter": f"{num}/{den}", "said": said, "marks": len(mine)}
