"""DAW Ф3 · 08 (the DAW vision of 28.11.2026, feature 08 «Нотная дорожка, которая звучит твоими инструментами»: «В DAW появляется дорожка нот с
инструментом: Pianoteq по твоей лицензии, банка SFZ из Сборщика (Дудук, Шофар), SF2 из библиотеки оркестра. Ноты приходят из партитуры, из MuScriptor
со стема или с Oxygen 61. Правишь ноту — Голем перерендеривает кусок, путь Forge играет его через секунду-две. Наружу ноты уходят в .rpp и DAWproject
как MIDI»; Viktor 02.12.2026: «Свою пятифазную ересь DAW закрой первостепенным приоритетом»): a lane of notes played by an instrument of the Studio,
beside a take's stems in the DAW. Dark until the page asks (Engine → Defaults → «DAW: next features»): nothing here runs unless a route of its own is
called, and a set without a note lane reads as before.

  · a note lane is a branch derived/notelane-<name>-<stamp>/ of kind "note-lane": each version of its sound a file of the take's length and rate that
    says its "track" (daw.added_strips, 1929: the first its own, the later ones its versions, the lane's chip steps through them), and beside each
    version its notes and instrument (vNNN.json, ruach.notelane/1), so a version chosen again brings its notes back (the page's undo);
  · its notes come from the score (bargrid's notes on the heard beats, 3111), from a MuScriptor transcription of a stem (the MIDI window's set, 2913,
    its velocities measured on the stem), from a MIDI file of the tree (midi_lanes.parse, 3118) or as given (the page's editor, the Oxygen's recording);
  · its instrument: Pianoteq with a preset (the program installed here, run on a copy of its preferences with --prefs-read-only, as 1970 runs it;
    the sustain pedal held by phrases, 1970), an SFZ bank of the Bank Builder (the Duduk, the Shofar: sfizz_render; on Windows refused in
    orchestra.SFZ_NOT_HERE's words) or the General MIDI SF2 bank on any program (FluidSynth, the orchestra's own render);
  · an edit renders only the pieces it touches: the song cut in daw_play's pieces (PIECE), a changed note's piece from its onset to its sounding end
    (its offset, or the pedal's lifting after it, and REL seconds of release); each piece is rendered from the onset of every note sounding in it,
    started on a grid where the renderers' blocks and ticks fall alike, so a piece is the whole render's own samples; laid over the version edited,
    with XF's crossfade at its edges (exact for the samplers, a seam smoothed for Pianoteq, whose strings ring with what came before);
  · a Pianoteq version is never for training (Modartt's licence §1.2 f): its manifest says so ("no_train", its licence's words) and its file's own
    comment tag carries no_train.MARK, so training.py refuses it by name wherever it is carried.

    instruments(kit)                 the chips: Pianoteq's presets as its catalog has them (never asked of Pianoteq here), the SFZ banks, the SF2 bank
    create(kit, d, info, ...)        a new lane, its first version rendered whole
    edit(kit, d, info, ...)          a new version from the one edited: its touched pieces, or whole when the instrument or the pedal changed
    version(d, path)                 a version's notes and instrument
    midi_of(notes, bpm, name, program)  a version's notes as a standard MIDI file at a project's tempo (daw_out.note_lanes)
"""
import json
import math
import os
import re
import shutil
import subprocess
import tempfile
import threading
import time
from pathlib import Path

import numpy as np
import soundfile as sf

import failwords
import daw
import daw_play
import orchestra

SCHEMA = "ruach.notelane/1"
KIND = "note-lane"
PIECE = daw_play.PIECE                     # the Forge way's pieces: an edit renders the pieces it touches
PRE = daw_play.PRE                         # the pieces' pre-roll there; here a piece starts at the onset of every note sounding in it
REL = 2.0                                  # seconds a note is heard past its end (or past the pedal's lifting after it)
XF = 0.010                                 # seconds of crossfade at a re-rendered stretch's edges
MAX_NOTES = 20000
MAX_VERSIONS = 40                          # a lane's versions kept (its first always); an older one goes when a new one comes
PEDAL_GAP = 0.6                            # a phrase ends where nothing sounds for this long (1970's pedal)
GM_PROGRAMS = ((0, "Piano"), (24, "Nylon guitar"), (32, "Acoustic bass"), (40, "Violin"), (42, "Cello"), (48, "Strings"), (52, "Choir aahs"),
               (56, "Trumpet"), (68, "Oboe"), (71, "Clarinet"), (73, "Flute"), (19, "Church organ"))
_LOCK = threading.Lock()
_LANE_LOCKS = {}


def _lane_lock(key):
    with _LOCK:
        return _LANE_LOCKS.setdefault(str(key), threading.Lock())


# ---- the notes

def clean(notes, seconds):
    """[[onset, offset, pitch, velocity]] checked (numbers, an onset before its offset, a pitch 0–127, a velocity 1–127, 90 when not given) and
    sorted; a note starting after the take's end left out, one running past it shortened. Returns (notes, left out)."""
    if not isinstance(notes, list):
        raise ValueError("notes: a list of [onset, offset, pitch, velocity]")
    if len(notes) > MAX_NOTES:
        raise ValueError(f"{len(notes)} notes: {MAX_NOTES} at most on a lane")
    out, gone = [], 0
    for n in notes:
        if not isinstance(n, (list, tuple)) or len(n) < 3:
            raise ValueError("a note is [onset, offset, pitch, velocity]")
        try:
            on, off, p = float(n[0]), float(n[1]), int(n[2])
            v = int(n[3]) if len(n) > 3 and n[3] is not None else 90
        except (TypeError, ValueError):
            raise ValueError(f"a note of numbers, not {n!r}"[:120])
        if not (math.isfinite(on) and math.isfinite(off)) or off <= on or on < 0:
            raise ValueError(f"a note starts at 0 s or later and ends after it starts: {n!r}"[:120])
        if not 0 <= p <= 127:
            raise ValueError(f"a pitch is 0–127, not {p}")
        if on >= seconds - 0.01:
            gone += 1
            continue
        out.append([round(on, 4), round(min(off, seconds), 4), p, max(1, min(127, v))])
    out.sort(key=lambda x: (x[0], x[2], x[1]))
    return out, gone


def pedal_cc(notes, gap=PEDAL_GAP):
    """CC 64 held through each phrase, as 1970's Pianoteq step holds it: down at its first note, up just after its last note ends."""
    cc, start, end = [], None, -1.0
    for on, off, *_ in sorted(notes, key=lambda n: n[0]):
        if start is not None and on - end > gap:
            cc += [(round(start, 4), 64, 127), (round(end + 0.05, 4), 64, 0)]
            start = None
        if start is None:
            start = on
        end = max(end, off)
    if start is not None:
        cc += [(round(start, 4), 64, 127), (round(end + 0.05, 4), 64, 0)]
    return cc


def _down_at(cc, t):
    """Whether the pedal is down at t, and when it lifts after t (None when it is up)."""
    down = None
    for a, _c, v in cc:
        if a > t:
            if down is not None and v == 0:
                return a
            if v == 0:
                down = None
            continue
        down = a if v else None
    return None


def sounding_end(n, cc):
    """When a note is last heard: its offset, or the pedal's lifting after it, and REL seconds of release."""
    up = _down_at(cc, n[1]) if cc else None
    return max(n[1], up or 0.0) + REL


def touched(old, new, pedal, seconds):
    """The pieces (daw_play's PIECE) where the old notes and the new ones sound differently: each note taken or added, from its onset to its
    sounding end; where the phrases' pedal moved, from the first moved event to REL past the last."""
    a, b = {tuple(n) for n in old}, {tuple(n) for n in new}
    ca, cb = (pedal_cc(old), pedal_cc(new)) if pedal else ([], [])
    spans = [(n[0], sounding_end(n, ca)) for n in a - b] + [(n[0], sounding_end(n, cb)) for n in b - a]
    moved = sorted(set(ca) ^ set(cb))
    if moved:
        spans.append((moved[0][0], moved[-1][0] + REL))
    last = max(0, int(math.ceil(seconds / PIECE)) - 1)
    out = set()
    for lo, hi in spans:
        k0, k1 = int(max(0.0, lo) // PIECE), int(max(0.0, min(hi, seconds) - 1e-9) // PIECE)
        out.update(range(max(0, k0), min(last, max(k0, k1)) + 1))
    return sorted(out)


def runs(pieces):
    """Contiguous pieces as [(first, last)]."""
    out = []
    for k in pieces:
        if out and k == out[-1][1] + 1:
            out[-1][1] = k
        else:
            out.append([k, k])
    return [tuple(r) for r in out]


# ---- the instruments

def _nt(nt):
    return os.name == "nt" if nt is None else nt


def _catalog(kit):
    try:
        return json.loads(Path(Path(kit) / "user" / "pianoteq-catalog.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def instruments(kit, nt=None):
    """The chips a note lane offers here, each {id, kind, label, …, ok, why}: Pianoteq's presets (the first of each instrument that plays in full
    here, by the catalog the Refiner's Pianoteq built; Pianoteq is never started for this list), the Bank Builder's SFZ instruments, the General
    MIDI SF2 bank on a dozen programs. A choice that cannot play here says why instead of being left out."""
    import banks
    import pianoteq_live
    out = []
    try:
        pt = pianoteq_live.find(kit)
    except Exception:  # noqa: BLE001 — a broken place file is «not here», said
        pt = None
    if pt:
        c = _catalog(kit)
        seen = {}
        for p in (c or {}).get("presets") or []:
            if p.get("ok") is False or not p.get("name") or (p.get("bank") or ""):
                continue
            seen.setdefault(p.get("instr") or p["name"], p)
        chosen = sorted(seen.items(), key=lambda kv: (0 if re.search(r"Steinway D|B[öo]sendorfer|Bechstein", kv[0]) else 1, kv[0]))[:16]
        if chosen:
            out += [{"id": "pianoteq:" + p["name"], "kind": "pianoteq", "preset": p["name"], "label": "Pianoteq · " + re.sub(r"^Grand ", "", instr),
                     "ok": True, "why": "", "licence": "Pianoteq (Modartt): its sound is not for training", "pedal": True} for instr, p in chosen]
        else:
            out.append({"id": "pianoteq:", "kind": "pianoteq", "preset": "", "label": "Pianoteq", "ok": False, "pedal": True,
                        "why": "Pianoteq's presets are listed once its catalog is built: open Pianoteq in the Refiner once"})
    else:
        out.append({"id": "pianoteq:", "kind": "pianoteq", "preset": "", "label": "Pianoteq", "ok": False, "pedal": True,
                    "why": "no Pianoteq here: the guide's Pianoteq says where to put the one you bought"})
    no_sfz = orchestra.SFZ_NOT_HERE if _nt(nt) and not orchestra.sfizz(kit, True).is_file() else (
        "" if _nt(nt) or orchestra.sfizz(kit, False).is_file() else "sfizz_render is not built here: heresy/MISC/claude-tc/midi/build-renderers.sh builds it")
    try:
        shelf = banks.shelf(kit)
    except Exception as e:  # noqa: BLE001 — the shelf unread is said, never «no banks»
        shelf = []
        out.append({"id": "sfz:", "kind": "sfz", "label": "SFZ", "ok": False, "why": f"the bank shelf did not read: {e}"[:200]})
    for b in shelf:
        if not b.get("own") or b.get("kind") != "instrument":
            continue
        for s in b.get("sfz") or []:
            word = Path(s).stem.replace(b["name"], "").strip(" ·-_")
            out.append({"id": f"sfz:{b['id']}:{s}", "kind": "sfz", "bank": b["id"], "sfz": s, "label": "SFZ · " + b["name"] + (" · " + word if word else ""),
                        "ok": not no_sfz, "why": no_sfz, "pedal": False})
    gm = orchestra.gm_bank(kit)
    why = "" if gm else "no General MIDI bank here: Engine → Models → the MIDI orchestra's instruments fetch one"
    if not why and _nt(nt) and not orchestra.fluidsynth(kit, True).is_file():
        why = orchestra.renderers_missing(kit, True) or ""
    for prog, word in GM_PROGRAMS:
        out.append({"id": f"sf2:{prog}", "kind": "sf2", "file": gm or "", "program": prog, "label": "SF2 · " + word, "ok": not why, "why": why,
                    "pedal": prog == 0})
    return out


def instrument_of(kit, spec, nt=None):
    """The chip asked for ({id} or its fields), checked against this machine; ValueError or FileNotFoundError in words."""
    if not isinstance(spec, dict):
        raise ValueError('an instrument is {"id": …} from GET /daw/notelane/instruments')
    sid = str(spec.get("id") or "")
    kind = spec.get("kind") or sid.split(":", 1)[0]
    if kind == "pianoteq":
        preset = str(spec.get("preset") or sid.partition(":")[2]).strip()
        if not preset:
            raise ValueError("Pianoteq plays with a preset: choose one of its chips")
        return {"id": "pianoteq:" + preset, "kind": "pianoteq", "preset": preset, "label": "Pianoteq · " + preset}
    if kind == "sfz":
        bank, sfz = spec.get("bank"), spec.get("sfz")
        if (not bank or not sfz) and sid.count(":") >= 3:   # sfz:<bank id, itself kind:name>:<its .sfz>
            _k, b1, b2, sfz = sid.split(":", 3)
            bank = b1 + ":" + b2
        if not bank or not sfz:
            raise ValueError("an SFZ instrument names its bank and its .sfz: choose one of its chips")
        if _nt(nt) and not orchestra.sfizz(kit, True).is_file():
            raise FileNotFoundError(orchestra.SFZ_NOT_HERE)
        return {"id": f"sfz:{bank}:{sfz}", "kind": "sfz", "bank": str(bank), "sfz": str(sfz), "label": "SFZ · " + Path(str(sfz)).stem}
    if kind == "sf2":
        prog = spec.get("program")
        if prog is None:
            prog = sid.partition(":")[2] or 0
        prog = int(prog)
        if not 0 <= prog <= 127:
            raise ValueError("a General MIDI program is 0–127")
        gm = orchestra.gm_bank(kit)
        if not gm:
            raise FileNotFoundError("no General MIDI bank here: Engine → Models → the MIDI orchestra's instruments fetch one")
        word = dict(GM_PROGRAMS).get(prog, f"program {prog}")
        return {"id": f"sf2:{prog}", "kind": "sf2", "file": gm, "program": prog, "label": "SF2 · " + word}
    raise ValueError(f"an instrument is Pianoteq, SFZ or SF2, not {kind or sid!r}")


def _sfz_file(kit, inst):
    import banks
    card = banks.card(kit, inst["bank"])
    root = (Path(kit) / card["where"]).resolve()
    f = (root / inst["sfz"]).resolve()
    if root not in f.parents or not f.is_file() or f.suffix.lower() != ".sfz":
        raise FileNotFoundError(f"no instrument {inst['sfz']} in the bank {card['name']}")
    return f


def _pianoteq(kit, preset, mid, wav, rate):
    """Pianoteq plays the MIDI with the preset, on its own copy of the preferences, read only (1970's way: a bought Pianoteq keeps its activation
    there; the user's file is never written, never --no-prefs); silence is refused."""
    import pianoteq_live
    binary = pianoteq_live.find(kit)
    if not binary:
        raise FileNotFoundError("no Pianoteq here: the guide's Pianoteq says where to put the one you bought")
    dd, prefs = pianoteq_live._prefs_copy(kit)
    try:
        r = subprocess.run([str(binary), "--headless", "--quiet", "--prefs", str(prefs), "--prefs-read-only", "--preset", preset, "--midi", str(mid),
                            "--wav", str(wav), "--rate", str(rate)], capture_output=True, text=True, timeout=1800, encoding="utf-8", errors="replace")
    finally:
        shutil.rmtree(dd, ignore_errors=True)
    if not Path(wav).is_file():
        raise RuntimeError("Pianoteq made no sound: " + failwords.cause(r.stderr or r.stdout, code=r.returncode))
    return Path(wav)


def _play(kit, inst, mid, wav, rate):
    if inst["kind"] == "sf2":
        return orchestra.render(kit, mid, {"kind": "sf2", "file": inst["file"]}, wav, rate)
    if inst["kind"] == "sfz":
        f = _sfz_file(kit, inst)
        p = subprocess.run([str(orchestra.sfizz(kit)), "--sfz", str(f), "--midi", str(mid), "--wav", str(wav), "--samplerate", str(rate), "--use-eot"],
                           capture_output=True, text=True, timeout=1800, encoding="utf-8", errors="replace")
        if p.returncode != 0 or not Path(wav).is_file():
            raise RuntimeError("sfizz_render: " + failwords.cause(p.stderr or p.stdout, code=p.returncode))
        return wav
    if inst["kind"] == "pianoteq":
        return _pianoteq(kit, inst["preset"], mid, wav, rate)
    raise ValueError(f"an instrument is pianoteq, sfz or sf2, not {inst['kind']}")


def grid(rate, kind):
    """The samples a piece's render may start on: for the SF2 bank a whole number of MIDI ticks (orchestra.TICKS a second), of milliseconds
    (FluidSynth's player runs on whole ones) and of 1,024-sample blocks, so a piece is the whole render's own samples (−84 dBFS apart, measured
    02.12.2026). Pianoteq and SFZ: the ticks alone. Pianoteq's strings ring with what came before; sfizz_render picks a bank's round robins anew
    each run (the Duduk's whole lane rendered twice: −14.8 dBFS apart, measured 03.12.2026), so their pieces are laid with XF's crossfade, and the
    rest of the lane is the version edited, untouched."""
    s = 1
    while True:
        ok = (s * orchestra.TICKS) % rate == 0
        if kind == "sf2":
            ok = ok and (s * 1000) % rate == 0 and s % 1024 == 0
        if ok:
            return s
        s += 1


def render_span(kit, inst, notes, pedal, rate, a, b, tmp):
    """The lane's sound between a and b seconds (float32, (frames, 2)): every note sounding in it, rendered from the earliest of their onsets
    (on the grid), as the whole render plays them."""
    fa, fb = int(round(a * rate)), int(round(b * rate))
    cc = pedal_cc(notes) if pedal else []
    sel = [n for n in notes if n[0] < b and sounding_end(n, cc) > a]
    out = np.zeros((max(0, fb - fa), 2), dtype=np.float32)
    if not sel or fb <= fa:
        return out
    g = grid(rate, inst["kind"])
    s0 = (min(fa, int(round(min(n[0] for n in sel) * rate))) // g) * g
    start = s0 / rate
    prog = int(inst.get("program") or 0) if inst["kind"] == "sf2" else 0
    shifted = [[round(n[0] - start, 6), round(n[1] - start, 6), n[2], prog, False] for n in sel]
    ccs = []
    if pedal:
        held = False
        for t, _c, v in cc:                             # the pedal as it stands when the render starts
            if t < start:
                held = v > 0
        ccs = ([(0.0, 64, 127)] if held else []) + [(round(t - start, 6), c, v) for t, c, v in cc if t >= start]
    mid = orchestra.write_mid(shifted, [n[3] for n in sel], Path(tmp) / "span.mid", tail=REL, cc=ccs)
    wav = Path(tmp) / "span.wav"
    _play(kit, inst, mid, wav, rate)
    x, sr = sf.read(str(wav), dtype="float32", always_2d=True)
    if sr != rate:
        raise RuntimeError(f"the instrument played at {sr} Hz, not {rate}")
    x = x[:, :2] if x.shape[1] >= 2 else np.repeat(x, 2, axis=1)
    piece = x[fa - s0:fb - s0]
    out[:len(piece)] = piece
    return out


# ---- the lane on disk

def _slug(text):
    s = re.sub(r"[^a-z0-9]+", "_", (text or "").lower()).strip("_")[:24]
    return s or "notes"


def _write_version(folder, n, audio, rate, lane, note):
    """vNNN.flac (24-bit, its comment tag never-for-training when Pianoteq played it) and vNNN.json beside it."""
    name = f"v{n:03d}"
    part = folder / (name + ".part.flac")
    sf.write(str(part), np.clip(audio, -1.0, 1.0), rate, subtype="PCM_24", format="FLAC")
    if lane["instrument"]["kind"] == "pianoteq":
        import no_train
        tagged = folder / (name + ".tag.flac")
        p = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(part), "-c", "copy", "-metadata",
                            "comment=" + no_train.comment("Pianoteq (Modartt)", "its licence: not for training a neural network"), str(tagged)],
                           capture_output=True, text=True, timeout=600, encoding="utf-8", errors="replace")
        if p.returncode != 0 or not tagged.is_file():
            part.unlink(missing_ok=True)
            raise RuntimeError("the never-for-training tag could not be written: " + failwords.cause(p.stderr, code=p.returncode))
        part.unlink()
        part = tagged
    os.replace(part, folder / (name + ".flac"))
    Path(folder / (name + ".json")).write_text(json.dumps(dict(lane, schema=SCHEMA, note=note, created=time.strftime("%Y-%m-%d %H:%M:%S")), ensure_ascii=False), encoding="utf-8")
    return name + ".flac"


def _bump(d):
    try:
        os.utime(Path(d) / "derived", None)          # lab.py's daw_info reads the set again when derived/ changes, and a file inside a branch does not change it
    except OSError:
        pass


def _over(audio):
    return int(np.count_nonzero(np.abs(audio) > 1.0))


def _branch_of(d, path):
    """The note lane's folder that holds `path`, and its manifest; ValueError for any other file."""
    p = daw._inside(d, path)
    folder = p.parent
    man_f = folder / "manifest.json"
    try:
        man = json.loads(Path(man_f).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise ValueError(f"{path} is not a version of a note lane")
    if man.get("kind") != KIND or not any(f.get("file") == p.name for f in man.get("files") or []):
        raise ValueError(f"{path} is not a version of a note lane")
    return folder, man


def version(d, path):
    """A version's notes, instrument, pedal and source (its vNNN.json)."""
    folder, man = _branch_of(d, path)
    j = daw._inside(d, path).with_suffix(".json")
    try:
        v = json.loads(Path(j).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise ValueError(f"{path} has no notes beside it")
    return {"path": path, "track": man["track"], "title": man.get("title", ""), "notes": v.get("notes") or [], "instrument": v.get("instrument"),
            "pedal": bool(v.get("pedal")), "source": v.get("source", ""), "note": v.get("note", ""), "created": v.get("created", "")}


def _frames(d, info):
    fi = sf.info(str(daw._inside(d, info["source"])))
    return fi.frames, int(fi.samplerate)


def notes_from(kit, d, source, given=None, grid_notes=None):
    """A new lane's notes by where they come from: "score:<voice>" (grid_notes, the take's grid's notes on the heard beats), "muscriptor:<set id>"
    (a MIDI set of the take, its velocities measured on its stem), "midi:<path>" (a MIDI file of the tree, its melodic parts), "notes" (given)."""
    kind, _, what = str(source or "notes").partition(":")
    if kind == "notes":
        return list(given or []), "notes"
    if kind == "score":
        row = (grid_notes or {}).get(what)
        if not row:
            raise ValueError(f"the score has no notes for {what or 'that voice'} on this take's grid")
        return [[x[0], x[1], int(x[2]), 96 if what == "Vocal" else 84] for x in row], f"score:{what}"
    if kind == "muscriptor":
        if not re.fullmatch(r"midi-[\w.-]+", what):
            raise ValueError("a MuScriptor set is derived/midi-…")
        folder = Path(d) / "derived" / what
        try:
            nj = json.loads(Path(folder / "notes.json").read_text(encoding="utf-8"))
            man = json.loads(Path(folder / "manifest.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            raise ValueError(f"no MIDI set {what} in this take")
        raw = [n for n in nj.get("notes") or [] if not (len(n) > 4 and n[4])]          # the drums stay out of a note lane
        vel = nj.get("velocities")
        if not vel or len(vel) != len(nj.get("notes") or []):
            stem = man.get("source") if str(man.get("source") or "").startswith("derived/") else ""
            try:
                vel = orchestra.velocities(nj.get("notes") or [], daw._inside(d, stem)) if stem else None
            except Exception:  # noqa: BLE001 — a stem unread plays at one velocity, said by the note's source
                vel = None
        allv = vel or [90] * len(nj.get("notes") or [])
        keep = [i for i, n in enumerate(nj.get("notes") or []) if not (len(n) > 4 and n[4])]
        return [[float(raw[k][0]), float(raw[k][1]), int(raw[k][2]), int(allv[i])] for k, i in enumerate(keep)], f"muscriptor:{what}"
    if kind == "midi":
        import midi_lanes
        f = daw._inside(d, what)
        if f.suffix.lower() not in (".mid", ".midi"):
            raise ValueError("a MIDI file of the tree is .mid")
        parts = [p for p in midi_lanes.parse(f.read_bytes()) if not p["drum"]]
        if not parts:
            raise ValueError("the MIDI file has no melodic part (its drums stay out of a note lane)")
        out = []
        for p in parts:
            out += [[n[0], n[1], int(n[2]), int(v)] for n, v in zip(p["notes"], p["velocities"])]
        return out, f"midi:{what}"
    raise ValueError(f"notes come from score:…, muscriptor:…, midi:… or notes, not {source!r}")


def create(kit, d, info, title, instrument, notes, source="notes", pedal=None, nt=None):
    """A new note lane beside the set's stems: its first version rendered whole. Returns {track, version, notes, left_out, said}."""
    inst = instrument_of(kit, instrument, nt)
    frames, rate = _frames(d, info)
    seconds = frames / rate
    notes, gone = clean(notes, seconds)
    title = " ".join(str(title or "").split())[:60] or {"pianoteq": "Piano", "sfz": "Instrument", "sf2": "Notes"}[inst["kind"]]
    taken = {s["name"] for s in info["strips"]}
    track = "notes_" + _slug(title)
    k = 2
    while track in taken:
        track = f"notes_{_slug(title)}_{k}"
        k += 1
    stamp = time.strftime("%Y%m%d-%H%M%S")
    oid = f"notelane-{track[6:].replace('_', '')[:20] or 'notes'}-{stamp}"
    folder = Path(d) / "derived" / oid
    if folder.exists():
        raise ValueError("a note lane was made this second: once more in a moment")
    pedal = (inst["kind"] == "pianoteq" or (inst["kind"] == "sf2" and inst.get("program") == 0)) if pedal is None else bool(pedal)
    lane = {"track": track, "title": title, "instrument": inst, "pedal": pedal, "source": source, "notes": notes}
    tmpd = folder.with_name(oid + ".part")
    shutil.rmtree(tmpd, ignore_errors=True)
    tmpd.mkdir(parents=True)
    t0 = time.time()
    try:
        with tempfile.TemporaryDirectory(dir=str(tmpd)) as tmp:
            audio = render_span(kit, inst, notes, pedal, rate, 0.0, seconds, tmp)
        audio = np.pad(audio, ((0, max(0, frames - len(audio))), (0, 0)))[:frames]
        f = _write_version(tmpd, 1, audio, rate, lane, "made")
        man = {"id": oid, "kind": KIND, "parent": Path(d).name, "source": "notes", "track": track, "title": title, "set": info["set"],
               "label": f"{title} · {inst['label']}", "created": time.strftime("%Y-%m-%d %H:%M"),
               "files": [{"file": f, "path": f"derived/{oid}/{f}", "kind": "audio", "track": track, "title": title, "note_lane": True,
                          "name": f"{inst['label']} · 1"}]}
        if inst["kind"] == "pianoteq":
            man.update(no_train=True, licence="Pianoteq (Modartt): played by the copy installed here; by its licence its sound is not for training a neural network")
        Path(tmpd / "manifest.json").write_text(json.dumps(man, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmpd, folder)
    finally:
        shutil.rmtree(tmpd, ignore_errors=True)
    _bump(d)
    over = _over(audio)
    said = f"{len(notes)} note{'s' if len(notes) != 1 else ''} played by {inst['label']} in {time.time() - t0:.1f} s"
    if gone:
        said += f"; {gone} after the take's end left out"
    if over:
        said += f"; {over} samples over full scale cut: turn its velocities down"
    return {"track": track, "id": oid, "version": {"path": f"derived/{oid}/{f}", "label": man["files"][0]["name"]}, "notes": len(notes),
            "left_out": gone, "over": over, "said": said}


def edit(kit, d, info, path, notes, instrument=None, pedal=None, nt=None):
    """A new version of the note lane from the version at `path`: only the pieces the change touches rendered and laid over it; the whole lane
    when the instrument or the pedal changed. Returns {version, pieces, span, whole, said} (or {same: true} when nothing changed)."""
    folder, man = _branch_of(d, path)
    with _lane_lock(folder):
        folder, man = _branch_of(d, path)
        cur = version(d, path)
        frames, rate = _frames(d, info)
        seconds = frames / rate
        new, gone = clean(notes, seconds)
        inst = instrument_of(kit, instrument, nt) if instrument else cur["instrument"]
        if inst and inst.get("kind") == "sfz":
            instrument_of(kit, inst, nt)                 # a Windows run refuses an SFZ lane in SFZ_NOT_HERE's words, as a new choice would be
        ped = cur["pedal"] if pedal is None else bool(pedal)
        whole = inst != cur["instrument"] or ped != cur["pedal"]
        pieces = list(range(int(math.ceil(seconds / PIECE)))) if whole else touched(cur["notes"], new, ped, seconds)
        if not pieces:
            return {"same": True, "version": {"path": path}, "pieces": [], "span": None, "whole": False, "said": "nothing changed"}
        t0 = time.time()
        lane = {"track": man["track"], "title": man.get("title", ""), "instrument": inst, "pedal": ped, "source": cur["source"], "notes": new}
        with tempfile.TemporaryDirectory(dir=str(folder)) as tmp:
            if whole:
                audio = render_span(kit, inst, new, ped, rate, 0.0, seconds, tmp)
                audio = np.pad(audio, ((0, max(0, frames - len(audio))), (0, 0)))[:frames]
            else:
                audio, _sr = sf.read(str(daw._inside(d, path)), dtype="float32", always_2d=True)
                audio = audio[:, :2] if audio.shape[1] >= 2 else np.repeat(audio, 2, axis=1)
                audio = np.pad(audio, ((0, max(0, frames - len(audio))), (0, 0)))[:frames].copy()
                xf = int(round(XF * rate))
                for k0, k1 in runs(pieces):
                    a, b = k0 * PIECE, min(seconds, (k1 + 1) * PIECE)
                    fa, fb = int(round(a * rate)), min(frames, int(round(b * rate)))
                    ga, gb = max(0, fa - xf), min(frames, fb + xf)
                    seg = render_span(kit, inst, new, ped, rate, ga / rate, gb / rate, tmp)[:gb - ga]
                    w = np.ones(gb - ga, dtype=np.float32)
                    if fa - ga:
                        w[:fa - ga] = np.linspace(0.0, 1.0, fa - ga, endpoint=False, dtype=np.float32)
                    if gb - fb:
                        w[gb - ga - (gb - fb):] = np.linspace(1.0, 0.0, gb - fb, endpoint=False, dtype=np.float32)
                    audio[ga:gb] = audio[ga:gb] * (1.0 - w[:, None]) + seg * w[:, None]
        n = 1 + max(int(m.group(1)) for m in (re.match(r"v(\d+)\.flac$", f.get("file", "")) for f in man["files"]) if m)
        span = [round(pieces[0] * PIECE, 3), round(min(seconds, (pieces[-1] + 1) * PIECE), 3)]
        f = _write_version(folder, n, audio, rate, lane, "instrument" if inst != cur["instrument"] else "pedal" if whole else f"{span[0]:.1f}-{span[1]:.1f}")
        man["files"].append({"file": f, "path": f"derived/{folder.name}/{f}", "kind": "audio", "track": man["track"], "title": man.get("title", ""),
                             "note_lane": True, "name": f"{inst['label']} · {n}"})
        if inst["kind"] == "pianoteq":
            man.update(no_train=True, licence="Pianoteq (Modartt): played by the copy installed here; by its licence its sound is not for training a neural network")
        dropped = []
        while len(man["files"]) > MAX_VERSIONS:            # the first kept (the lane's own), the oldest after it goes
            old = man["files"].pop(1)
            dropped.append(old["path"])
            for ext in (".flac", ".json"):
                (folder / Path(old["file"]).with_suffix(ext).name).unlink(missing_ok=True)
        tmp_man = folder / "manifest.json.part"
        Path(tmp_man).write_text(json.dumps(man, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp_man, folder / "manifest.json")
    _bump(d)
    over = _over(audio)
    said = (f"whole lane rendered again ({inst['label']})" if whole else
            f"{len(pieces)} piece{'s' if len(pieces) != 1 else ''} rendered again, {span[0]:.1f}–{span[1]:.1f} s") + f" in {time.time() - t0:.1f} s"
    if gone:
        said += f"; {gone} after the take's end left out"
    if over:
        said += f"; {over} samples over full scale cut: turn its velocities down"
    return {"same": False, "version": {"path": f"derived/{folder.name}/{f}", "label": man["files"][-1]["name"]}, "pieces": pieces, "span": span,
            "whole": whole, "dropped": dropped, "over": over, "seconds": round(time.time() - t0, 3), "said": said}


# ---- out to the host projects (daw_out.note_lanes)

def midi_of(notes, bpm, name, program=0):
    """The notes as a type-1 standard MIDI file at the project's one tempo (480 ticks a quarter): seconds to ticks at bpm, as the REAPER project
    lays the lyrics, so a note falls on the project's own beats; its track named."""
    import mido
    mid = mido.MidiFile(ticks_per_beat=480)
    meta = mido.MidiTrack()
    meta.append(mido.MetaMessage("set_tempo", tempo=int(round(60e6 / bpm)), time=0))
    mid.tracks.append(meta)
    tr = mido.MidiTrack()
    tr.append(mido.MetaMessage("track_name", name=str(name)[:60], time=0))
    tr.append(mido.Message("program_change", channel=0, program=int(program) & 127, time=0))
    tps = 480 * bpm / 60.0
    ev = []
    for on, off, p, v in notes:
        a = int(round(on * tps))
        ev.append((a, 1, int(p), int(v)))
        ev.append((max(a + 1, int(round(off * tps))), 0, int(p), 0))
    ev.sort(key=lambda e: (e[0], e[1]))
    t = 0
    for tick, kind, p, v in ev:
        tr.append(mido.Message("note_on" if kind else "note_off", channel=0, note=p, velocity=v, time=tick - t))
        t = tick
    tr.append(mido.MetaMessage("end_of_track", time=0))
    mid.tracks.append(tr)
    import io
    b = io.BytesIO()
    mid.save(file=b)
    return b.getvalue()
