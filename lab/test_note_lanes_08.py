"""DAW Ф3 · 08, the note lane (the DAW vision of 28.11.2026: «Правишь ноту — Голем перерендеривает кусок… Наружу ноты уходят в .rpp и DAWproject как
MIDI»): a lane of notes played by an instrument of the Studio. In a temporary take on the processor, with this machine's own renderers and banks
(the Bank Builder's Duduk, the General MIDI SF2 bank; a machine without them, as a clean clone of the release, skips the checks that render
with them, said, and keeps every check of the logic); Pianoteq through a stand-in program that writes what it was asked (its arguments: a copy of the
preferences, read only, a preset, never --no-prefs) and a tone per note, so nothing of the user's Pianoteq is run or written.
    python3 lab/test_note_lanes_08.py"""
import io
import json
import os
import re
import shutil
import stat
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import numpy as np
import soundfile as sf

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import daw  # noqa: E402
import daw_out  # noqa: E402
import dawproject  # noqa: E402
import note_lanes as nl  # noqa: E402
import no_train  # noqa: E402
import orchestra  # noqa: E402
import pianoteq_live  # noqa: E402
import rpp  # noqa: E402

KIT = Path(os.environ.get("RUACH_KIT") or HERE.parent)
bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:500] + ")"))
    if not ok:
        bad.append(what)


def dbfs(x):
    return 20 * np.log10(float(np.max(np.abs(x))) + 1e-12)


R, S = 48000, 30.0
N = int(R * S)
tmp = Path(tempfile.mkdtemp(prefix="ruach-tnotelane-"))
outputs = tmp / "outputs"
T = "20261203-010000-01-tnotes"
d = outputs / T
(d / "derived" / "stems-two").mkdir(parents=True)
(d / "meta.json").write_text(json.dumps({"title": "tnotes"}), encoding="utf-8")
(d / "request.json").write_text(json.dumps({"title": "tnotes", "style": "folk 90 bpm"}), encoding="utf-8")
rng = np.random.default_rng(8)
parts = {k: (rng.standard_normal((N, 2)) * 0.02).astype(np.float32) for k in ("vocals", "instrumental")}
sf.write(str(d / "audio.wav"), sum(parts.values()), R, subtype="FLOAT")
for k, x in parts.items():
    sf.write(str(d / "derived" / "stems-two" / f"{k}.wav"), x, R, subtype="FLOAT")
json.dump({"id": "stems-two", "kind": "stems", "mode": "two", "source": "the take", "created": "2026-12-03 01:00",
           "files": [{"name": k, "file": f"{k}.wav", "path": f"derived/stems-two/{k}.wav", "title": k.capitalize()} for k in parts]},
          open(d / "derived" / "stems-two" / "manifest.json", "w"))
SET = "derived/stems-two"


def derived():
    return rpp.derived_of(d)


def info():
    return daw.set_info(d, SET, derived())


before = json.dumps(info(), sort_keys=True)
EIGHT = [[1.0 + i * 3.4, 1.0 + i * 3.4 + 1.1, 57 + (i % 5) * 2, 72 + i * 6] for i in range(8)]


def onsets(x, rate, notes):
    """Each note's heard onset: the first sample after its start whose level rises past −40 dB under the note's own peak (out of the silence
    before it: the notes are 3.4 s apart, longer than a note and its release)."""
    env = np.abs(x).max(axis=1)
    out = []
    for n in notes:
        a, b = int(n[0] * rate) - int(0.05 * rate), int(n[1] * rate)
        seg = env[max(0, a):b]
        k = int(np.argmax(seg > 0.01 * seg.max())) if seg.max() > 0 else -1
        out.append((max(0, a) + k) / rate if k >= 0 else None)
    return out


# ---- the chips
ch = nl.instruments(KIT)
ids = [c["id"] for c in ch]
duduk = next((c for c in ch if c["kind"] == "sfz" and "Duduk" in c["id"] and "sample" not in c["id"]), None)
HAVE_SFZ = duduk is not None and orchestra.sfizz(KIT).is_file()                       # the Bank Builder's Duduk here, and sfizz_render built
HAVE_SF2 = bool(orchestra.gm_bank(KIT)) and orchestra.fluidsynth(KIT).is_file()      # the General MIDI bank here, and FluidSynth
if not HAVE_SFZ:
    print("  skip  skipped: no local SFZ bank (the Bank Builder's Duduk) or no sfizz_render here: the Duduk's lane and its edit")
if not HAVE_SF2:
    print("  skip  skipped: no local SF2 bank (General MIDI) or no FluidSynth here: the SF2 lane, its pieces against the whole render, its chip")
check("the chips: Pianoteq, the Bank Builder's SFZ banks (when there are any), the SF2 bank's programs, each saying whether it plays here",
      any(i.startswith("pianoteq:") for i in ids) and (duduk is not None or not any(i.startswith("sfz:user:Duduk") for i in ids)) and "sf2:0" in ids
      and all("ok" in c and "why" in c for c in ch), ids[:6])
win = nl.instruments(KIT, nt=True)
nosfz = not orchestra.sfizz(KIT, True).is_file()
check("on Windows (no sfizz_render in the package) the SFZ chips stay, refused in SFZ_NOT_HERE's words",
      not nosfz or all(not c["ok"] and c["why"] == orchestra.SFZ_NOT_HERE for c in win if c["kind"] == "sfz"), [c for c in win if c["kind"] == "sfz"][:1])
try:
    nl.instrument_of(KIT, duduk or {"id": "sfz:user:Duduk:Duduk.sfz"}, nt=True)
    refused = ""
except FileNotFoundError as e:
    refused = str(e)
check("on Windows an SFZ choice is refused with SFZ_NOT_HERE's words", not nosfz or refused == orchestra.SFZ_NOT_HERE, refused)

# ---- the logic, no bank needed
moved = [list(n) for n in nl.clean(EIGHT, S)[0]]
moved[3] = [moved[3][0] + 0.3, moved[3][1] + 0.3, moved[3][2] + 2, moved[3][3]]          # one note dragged: 11.2 s → 11.5 s, two semitones up
check("the pieces a dragged note touches: from its onset to its release, the 5 s piece 10–15 s", nl.touched(nl.clean(EIGHT, S)[0], moved, False, S) == [2])
check("contiguous pieces render as one stretch", nl.runs([0, 1, 3, 5, 6]) == [(0, 1), (3, 3), (5, 6)], nl.runs([0, 1, 3, 5, 6]))
cc = nl.pedal_cc([[1.0, 2.0, 60, 90], [2.1, 3.0, 62, 90], [5.0, 6.0, 64, 90]])
check("the pedal held by phrases: down at a phrase's first note, up just after its last; a note under it sounds to the lifting and its release",
      cc == [(1.0, 64, 127), (3.05, 64, 0), (5.0, 64, 127), (6.05, 64, 0)] and abs(nl.sounding_end([1.0, 2.0, 60, 90], cc) - (3.05 + nl.REL)) < 1e-9, cc)

# ---- a lane of 8 notes with the SFZ Duduk
if HAVE_SFZ:
    r = nl.create(KIT, d, info(), "Duduk", duduk, EIGHT, "notes")
    inf = info()
    lane = next((s for s in inf["strips"] if s["name"] == r["track"]), None)
    check("the lane is a strip of the set, a note lane, its version its own", lane is not None and lane.get("note_lane") and lane["versions"][0].get("note"), lane)
    x, sr = sf.read(str(d / r["version"]["path"]), dtype="float32", always_2d=True)
    check("8 notes with the SFZ Duduk: a WAV of the take's length (±0.05 s) at its rate", sr == R and abs(len(x) / sr - S) <= 0.05, (len(x) / sr, sr))
    on = onsets(x, sr, EIGHT)
    err = [abs(o - n[0]) * 1000 for o, n in zip(on, EIGHT) if o is not None]
    check("each onset within 10 ms of its note's start", len(err) == 8 and max(err) <= 10.0, [round(e, 1) for e in err])
    v1 = nl.version(d, r["version"]["path"])
    check("the version keeps its notes, instrument and pedal (a Duduk: none)", v1["notes"] == nl.clean(EIGHT, S)[0] and v1["instrument"]["kind"] == "sfz" and not v1["pedal"], v1)

# ---- an edit renders only the pieces it touches (the SF2 bank: FluidSynth renders the same samples every time)
if HAVE_SF2:
    r2 = nl.create(KIT, d, info(), "Piano", {"id": "sf2:0"}, EIGHT, "notes", pedal=False)
    want = nl.touched(nl.version(d, r2["version"]["path"])["notes"], moved, False, S)
    e = nl.edit(KIT, d, info(), r2["version"]["path"], moved)
    check("one note dragged: the pieces rendered are the pieces it touches (its onset to its release, 5 s pieces)", e["pieces"] == want == [2], (e["pieces"], want))
    check("the span answered covers those pieces only", e["span"] == [10.0, 15.0], e["span"])
    y, _ = sf.read(str(d / e["version"]["path"]), dtype="float32", always_2d=True)
    with tempfile.TemporaryDirectory() as t2:
        whole = nl.render_span(KIT, nl.instrument_of(KIT, {"id": "sf2:0"}), nl.clean(moved, S)[0], False, R, 0.0, S, t2)
    check("the version pieced together is the whole render of the new notes to −80 dBFS (each piece and the rest)", dbfs(y - whole) <= -80.0, round(dbfs(y - whole), 1))
    y1, _ = sf.read(str(d / r2["version"]["path"]), dtype="float32", always_2d=True)
    XM = int(nl.XF * R)                                       # the crossfade's margins at the stretch's edges
    check("outside the touched piece (and its 10 ms crossfades) the version edited, untouched", dbfs(np.concatenate([y[:10 * R - XM] - y1[:10 * R - XM], y[15 * R + XM:] - y1[15 * R + XM:]])) < -120,
          dbfs(y[:10 * R - XM] - y1[:10 * R - XM]))
    lane2 = next(s for s in info()["strips"] if s["name"] == r2["track"])
    check("the new version is the lane's next version, its notes beside it", [v["path"] for v in lane2["versions"]] == [r2["version"]["path"], e["version"]["path"]]
          and nl.version(d, e["version"]["path"])["notes"] == nl.clean(moved, S)[0], lane2["versions"])
    same = nl.edit(KIT, d, info(), e["version"]["path"], moved)
    check("an edit that changes nothing renders nothing", same["same"] and same["pieces"] == [], same)
    e3 = nl.edit(KIT, d, info(), e["version"]["path"], moved, instrument={"id": "sf2:48"})
    check("another instrument chip renders the whole lane anew with it", e3["whole"] and len(e3["pieces"]) == 6 and nl.version(d, e3["version"]["path"])["instrument"]["program"] == 48, e3)
    again = nl.version(d, r2["version"]["path"])
    check("the first version chosen again brings its notes back (the page's undo)", again["notes"] == nl.clean(EIGHT, S)[0], again["notes"][:2])
try:
    nl.edit(KIT, d, info(), "derived/stems-two/vocals.wav", moved)
    said = ""
except ValueError as ex:
    said = str(ex)
check("a stem is not a note lane's version: said", "not a version of a note lane" in said, said)
try:
    nl.clean([[2.0, 1.0, 60, 90]], S)
    said = ""
except ValueError as ex:
    said = str(ex)
check("a note that ends before it starts is refused in words", "ends after it starts" in said, said)

# ---- the SFZ bank: an edit's pieces laid with the crossfade (sfizz_render's round robins differ run to run)
if HAVE_SFZ:
    XM = int(nl.XF * R)
    e4 = nl.edit(KIT, d, info(), r["version"]["path"], moved)
    z, _ = sf.read(str(d / e4["version"]["path"]), dtype="float32", always_2d=True)
    check("the Duduk's edit renders its touched piece only and leaves the rest as it was", e4["pieces"] == [2] and dbfs(z[:10 * R - XM] - x[:10 * R - XM]) < -120
          and dbfs(z[15 * R + XM:] - x[15 * R + XM:]) < -120, (e4["pieces"], dbfs(z[:10 * R - XM] - x[:10 * R - XM]), dbfs(z[15 * R + XM:] - x[15 * R + XM:])))

# ---- Pianoteq through a stand-in
fake = tmp / "pianoteq-standin"
log = tmp / "pianoteq-args.json"
fake.write_text(f"""#!{sys.executable}
import json, sys
import numpy as np, soundfile as sf, mido
a = sys.argv[1:]
json.dump(a, open({str(log)!r}, "w"))
m = mido.MidiFile(a[a.index("--midi") + 1]); rate = int(a[a.index("--rate") + 1])
t, notes, held = 0.0, [], {{}}
for msg in m:
    t += msg.time
    if msg.type == "note_on" and msg.velocity:
        held[msg.note] = t
    elif msg.type in ("note_on", "note_off") and msg.note in held:
        notes.append((held.pop(msg.note), t, msg.note))
y = np.zeros((int((t + 0.5) * rate), 2), np.float32)
for on, off, p in notes:
    k = np.arange(int(on * rate), min(len(y), int(off * rate)))
    y[k] += (0.2 * np.sin(2 * np.pi * 440 * 2 ** ((p - 69) / 12) * (k - k[0]) / rate))[:, None]
sf.write(a[a.index("--wav") + 1], y, rate)
""", encoding="utf-8")
fake.chmod(fake.stat().st_mode | stat.S_IEXEC)
prefs_dir = tmp / "prefs-copy"
real_find, real_copy = pianoteq_live.find, pianoteq_live._prefs_copy


def fake_copy(kit):
    prefs_dir.mkdir(exist_ok=True)
    (prefs_dir / "prefs").write_text("copy", encoding="utf-8")
    return prefs_dir, prefs_dir / "prefs"


pianoteq_live.find, pianoteq_live._prefs_copy = (lambda kit: fake), fake_copy
try:
    rp = nl.create(KIT, d, info(), "Steinway", {"id": "pianoteq:NY Steinway D Classical"}, EIGHT, "notes")
finally:
    pianoteq_live.find, pianoteq_live._prefs_copy = real_find, real_copy
args = json.load(open(log))
check("Pianoteq: its own copy of the preferences, read only, the preset by name, never --no-prefs, headless, offline to a WAV",
      args[args.index("--prefs") + 1] == str(prefs_dir / "prefs") and "--prefs-read-only" in args and args[args.index("--preset") + 1] == "NY Steinway D Classical"
      and "--no-prefs" not in args and "--headless" in args and "--wav" in args, args)
check("Pianoteq: the copy goes with the render", not prefs_dir.exists())
pm = json.load(open(d / Path(rp["version"]["path"]).parent / "manifest.json"))
check("Pianoteq: never for training, by its manifest and by its file's own tag", pm.get("no_train") and "not for training" in pm.get("licence", "")
      and no_train.of_file(d / rp["version"]["path"]) is not None, (pm.get("no_train"), no_train.of_file(d / rp["version"]["path"])))
pv = nl.version(d, rp["version"]["path"])
check("Pianoteq holds the sustain pedal by phrases unless asked not to", pv["pedal"] is True)

# ---- out to the host projects
inf = info()
check("a set with no note lane read before reads as before (nothing added to its strips)", json.loads(before)["strips"] == [s for s in inf["strips"] if not s.get("note_lane")])
LANES = [t for t, have in (("Duduk", HAVE_SFZ), ("Piano", HAVE_SF2), ("Steinway", True)) if have]
OUTL, WANT = ("Piano", nl.clean(moved, S)[0]) if HAVE_SF2 else ("Steinway", nl.clean(EIGHT, S)[0])   # the edited SF2 lane, else the Pianoteq one as made
mixspec = {"set": SET, "mix": {"schema": "ruach.mix/1", "strips": {}}, "versions": {r2["track"]: e["version"]["path"]} if HAVE_SF2 else {}}
nlx = daw_out.note_lanes(d, inf, mixspec["versions"])
check("the hook: each note lane as a MIDI file, the version each plays", [t for t, _ in nlx] == LANES, [t for t, _ in nlx])
bpm = dawproject.tempo_meter(json.load(open(d / "request.json")))[0]
div, voices = rpp.midi_tracks(dict(nlx)[OUTL])
got = []
for v in voices:
    held = {}
    for tt, ev in v["events"]:
        if ev[0] >> 4 == 9 and ev[2] > 0:
            held[ev[1]] = (tt, ev[2])
        elif ev[0] >> 4 in (8, 9) and ev[1] in held:
            t0, vel = held.pop(ev[1])
            got.append([round(t0 / div * 60 / bpm, 3), round(tt / div * 60 / bpm, 3), ev[1], vel])
check("the MIDI's notes are the lane's notes (the version it plays), on the project's beats", sorted(got) == [[round(a, 3), round(b, 3), p, v] for a, b, p, v in WANT],
      (sorted(got)[:3], WANT[:3]))
z, rinfo = rpp.build(None, outputs, T, cache=tmp / "cache", daw=mixspec)
with zipfile.ZipFile(z) as zf:
    text = zf.read(next(n for n in zf.namelist() if n.endswith(".RPP"))).decode("utf-8")
check("REAPER: each note lane a MIDI track beside its sound", all(f"NAME \"{t} · " in text for t in LANES) and text.count("<SOURCE MIDI") >= len(LANES),
      [ln for ln in text.splitlines() if "NAME" in ln][:12])
z2, _ = dawproject.build(None, outputs, T, cache=tmp / "cache", daw=mixspec)
with zipfile.ZipFile(z2) as zf:
    xml = zf.read("project.xml")
root = ET.fromstring(xml)
ptrack = next((t for t in root.iter("Track") if t.get("name", "").startswith(OUTL + " · ") and t.get("contentType") == "notes"), None)
lanes_el = [ln for ln in root.iter("Lanes") if ptrack is not None and ln.get("track") == ptrack.get("id")]
dn = sorted([round(float(n.get("time")) * 60 / bpm, 3), round((float(n.get("time")) + float(n.get("duration"))) * 60 / bpm, 3), int(n.get("key")), round(float(n.get("vel")) * 127)]
            for ln in lanes_el for n in ln.iter("Note"))
check("DAWproject: the note lane a note track whose Notes are the lane's notes", ptrack is not None and dn == [[round(a, 3), round(b, 3), p, v] for a, b, p, v in WANT],
      (dn[:3], WANT[:3]))
xsd = next((p for p in (HERE.parent / "heresy" / "MISC" / "claude-arc" / "day-2026-12-02" / "daw-f07").rglob("Project.xsd")), None) if (HERE.parent / "heresy" / "MISC" / "claude-arc" / "day-2026-12-02" / "daw-f07").is_dir() else None
if xsd and shutil.which("xmllint"):
    import subprocess
    (tmp / "project.xml").write_bytes(xml)
    p = subprocess.run(["xmllint", "--noout", "--schema", str(xsd), str(tmp / "project.xml")], capture_output=True, text=True)
    check("DAWproject: still valid by its Project.xsd with the note lanes in it", p.returncode == 0, p.stderr[-400:])
else:
    print("  skip  DAWproject's XSD: no Project.xsd or xmllint here")
noh = daw_out.note_lanes(outputs / T, {"strips": [s for s in inf["strips"] if not s.get("note_lane")]})
check("a set without a note lane gives the projects none, as before", noh == [], noh)

shutil.rmtree(tmp, ignore_errors=True)
print(f"\n{'FAILED: ' + str(len(bad)) if bad else 'all passed'}")
sys.exit(1 if bad else 0)
