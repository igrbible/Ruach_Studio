"""HERESY 3176 (DAW Ф3 · 04 «ИИ-инструмент из твоей записи»): the step «Instrument (DDSP)», a lane played by an instrument of one's own
(lab/ddsp_synth.py: a DDSP model learnt from a recording of it). What leads it: the lane's own pitch and loudness (a voice sings a phrase, the duduk
plays it with its glides, vibrato and breath), or the lane's notes (a MIDI lane of 3118, a stem the orchestra transcribed: the notes as written,
the top one where they stack, the instrument silent between them); Auto takes the notes when the lane has them. Transposed by semitones, its
breath (the model's noise) from 0 to 200 %, its vibrato the voice's own, half of it or none, the recording's room or dry; the result at the lane's
length and rate and at its loudness (the output knob on top), never over −1 dBFS. In the DAW's insert (HERESY 3122) the lane's version; in the
Refiner a lane of its own beside the stem, or the stem's version. Behind the page's «DAW: next features» until 2.1.1. Every failure said in words.

    python ddsp.py SET_DIR OUTDIR PARAMS.json
"""
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]
KIT = LAB.parent
sys.path.insert(0, str(LAB))
import ddsp_synth as ds  # noqa: E402

FIRST = ("lead_vocal", "vocals", "other", "instrumental")    # a set without the stem asked plays the first of these it has
THREADS = min(8, os.cpu_count() or 1)                       # HERESY 3184: the render on the processor takes 8 threads at most (the detector's way), not all 64 of Forge's


def stem_file(set_dir, want, versions):
    have = {p.stem: p for p in Path(set_dir).iterdir() if p.suffix.lower() in (".flac", ".wav")}
    for name in [want] + [x for x in FIRST if x != want]:
        if name in have:
            v = versions.get(name) if isinstance(versions, dict) else None
            return (Path(v) if v and Path(v).is_file() else have[name]), have[name], name
    raise ds.Refused(f"the set has no {want} stem (it has {', '.join(sorted(have)) or 'none'})")


def take_of(set_dir):
    """The take's folder a set of stems lies in (…/<take>/derived/<set>)."""
    p = Path(set_dir).resolve()
    for q in [p] + list(p.parents):
        if q.name == "derived":
            return q.parent
    return None


def lane_notes(take, source):
    """The notes a lane carries: the MIDI set whose source is the lane's file (3118's MIDI lanes, the orchestra's transcriptions) as
    [(start, end, midi, velocity)] made one voice (the top note where they stack, a note cut where the next one starts); None when it has none."""
    if take is None or not source:
        return None
    best = None
    for m in sorted((take / "derived").glob("midi-*/manifest.json")):
        try:
            man = json.loads(m.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if man.get("source") == source and (m.parent / "notes.json").is_file():
            best = m.parent / "notes.json"
    if best is None:
        return None
    d = json.loads(best.read_text(encoding="utf-8"))
    notes, vel = d.get("notes") or [], d.get("velocities") or []
    rows = [(float(n[0]), float(n[1]), int(n[2]), int(vel[i]) if i < len(vel) else 96) for i, n in enumerate(notes) if not (len(n) > 4 and n[4])]
    rows.sort(key=lambda r: (r[0], -r[2]))
    mono = []
    for r in rows:
        if mono and abs(r[0] - mono[-1][0]) < 0.01:              # one onset, several notes: the top one already stands
            continue
        if mono and r[0] < mono[-1][1]:
            mono[-1] = (mono[-1][0], r[0], mono[-1][2], mono[-1][3])
        mono.append(r)
    return mono or None


def main(set_dir, outdir, params_file):
    import soundfile as sf
    t0 = time.time()
    p = json.load(open(params_file, encoding="utf-8"))
    set_dir, outdir = Path(set_dir), Path(outdir)
    try:
        one = p.get("_lane") if isinstance(p.get("_lane"), dict) else None   # HERESY 3122: the DAW's insert: one lane's file alone, its version back
        if one:
            stem, name, source = Path(str(one["file"])), str(one["name"]), str(one.get("source") or "")
        else:
            stem, own, name = stem_file(set_dir, str(p.get("stem") or "vocals"), p.get("_versions") or {})
            source = f"derived/{set_dir.name}/{own.name}"
        x, rate = sf.read(str(stem), always_2d=True, dtype="float32")
        lead = str(p.get("lead") or "auto")
        notes = lane_notes(take_of(set_dir), source) if lead in ("auto", "notes") else None
        if lead == "notes" and not notes:
            raise ds.Refused(f"the {name} lane has no notes to lead the instrument (a MIDI lane or a stem the orchestra transcribed has): lead it by its sound")
        used = "notes" if notes else "sound"
        mono = x.mean(axis=1)
        y, said = ds.render(KIT, str(p.get("instrument") or ""), used, x=mono, rate=rate, notes=notes, n=len(mono),
                            transpose=float(p.get("transpose") or 0), breath=float(p.get("breath") if p.get("breath") is not None else 100),
                            vibrato=str(p.get("vibrato") or "voice"), room=str(p.get("room") or "recorded") != "dry", threads=THREADS)
    except ds.Refused as e:
        raise SystemExit(str(e)) from None
    # the lane's own loudness (its sounding part), the output knob on top, never over −1 dBFS
    def level(a):
        a = np.asarray(a, np.float64)
        fr = a[:len(a) // 2048 * 2048].reshape(-1, 2048) if len(a) >= 2048 else a[None]
        r = np.sqrt((fr ** 2).mean(axis=1))
        on = r > r.max() * 10 ** (-40 / 20) if r.max() > 0 else r > 0
        return float(np.sqrt((r[on] ** 2).mean())) if on.any() else 0.0
    want, have = level(mono), level(y)
    if have <= 0:
        raise SystemExit("the instrument played nothing here (the lane is silent where it should lead)")
    gain = (want / have if want > 0 else 1.0) * 10 ** (float(p.get("level") or 0) / 20)
    y = y * gain
    peak = float(np.abs(y).max())
    lowered = 0.0
    if peak > 10 ** (-1 / 20):
        lowered = 20 * np.log10(10 ** (-1 / 20) / peak)
        y = y * 10 ** (lowered / 20)
    out = "ddsp.flac"
    y2 = np.repeat(y[:, None], x.shape[1], axis=1) if x.shape[1] > 1 else y[:, None]
    sf.write(str(outdir / out), y2, rate, subtype="PCM_24")
    lane = not one and str(p.get("lay") or "lane") == "lane"
    f = {"name": f"DDSP · {said['instrument']} · {name}", "file": out, "seconds": round(len(y) / rate, 2)}
    if lane:
        f["track"] = "ddsp"                              # a strip of its own in the DAW, beside the stem it follows (NAM's way)
    else:
        f["source"] = str(one["source"]) if one else source   # the lane's version: the DAW plays it instead
    led = f"{said.get('notes', 0)} notes of the lane" if used == "notes" else f"the {name} lane's pitch and loudness"
    hint = f"; the instrument sounds more at home {said['suggest_transpose']:+d} semitones away" if said.get("suggest_transpose") else ""
    print(json.dumps({"files": [f],
                      "measure": dict(said, lead=used, stem=name, transpose=float(p.get("transpose") or 0),
                                      breath=float(p.get("breath") if p.get("breath") is not None else 100), vibrato=str(p.get("vibrato") or "voice"),
                                      room=str(p.get("room") or "recorded"), gain_db=round(20 * np.log10(gain), 1), lowered_db=round(lowered, 1)),
                      "summary": f"{said['instrument']} led by {led}" + (f", {float(p.get('transpose')):+g} semitones" if p.get("transpose") else "")
                                 + ("; a lane of its own in the DAW" if lane else "; the lane's version in the DAW") + hint
                                 + (f"; lowered {-lowered:.1f} dB under the ceiling" if lowered else ""),
                      "took": round(time.time() - t0, 1)}))


if __name__ == "__main__":
    main(*sys.argv[1:4])
