"""HERESY 3573, its reader's review (29.12.2026: a recording being heard and an equalized version B, both stopped, worked on to their end and kept what they
made): one job of EVERY kind the lab has, stopped twice over: in the middle of its work (what it runs, and what it works in the lab's own thread, ends
now), and at the last moment, when all is made and only its place is left to take. Each time nothing of it is left on the disk, half made or whole, and it
is told as stopped. The kinds are read out of lab.py and reader.py: a new one without a row here fails the test. Then the other side of the gate: a job
whose result is in its place is refused with a word, never called stopped. Stand-in programs and a made-up engine; no card, no model.
    .venv/bin/python lab/test_job_stop_kinds_3573.py [a kind…]"""
import atexit
import contextlib
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

if not os.path.isdir("/proc/self"):
    print("skipped: its stand-ins are a shell's (Linux)")
    sys.exit(0)
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
os.environ["CUDA_VISIBLE_DEVICES"] = ""
TMP = Path(tempfile.mkdtemp(prefix="job-kinds-3573-"))
atexit.register(shutil.rmtree, TMP, ignore_errors=True)
os.environ["YUE2CPP_PORT"] = "9"                     # no Studio is asked anything
spec = importlib.util.spec_from_file_location("lab_under_test", HERE / "lab.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)
import numpy as np  # noqa: E402
import soundfile as sf  # noqa: E402
import eqlib  # noqa: E402
import jobtable  # noqa: E402
import midi_lanes  # noqa: E402
import muscriptor  # noqa: E402
import orchestra  # noqa: E402
import training  # noqa: E402
import videographer as V  # noqa: E402
import voiceguard  # noqa: E402

bad, only = [], sys.argv[1:]


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:500] + ")"), flush=True)
    if not ok:
        bad.append(what)


def until(fn, secs=15):
    t0 = time.time()
    while time.time() - t0 < secs:
        if fn():
            return True
        time.sleep(0.03)
    return False


KIT, OUT, CACHE = TMP / "kit", TMP / "outputs", TMP / "cache"
for p in (KIT / "user" / "videos", KIT / "tmp", OUT, CACHE, TMP / "bin", TMP / "whisper"):
    p.mkdir(parents=True)
(KIT / "VERSION").write_text("2", encoding="utf-8")
lab.KIT, lab.OUTPUTS, lab.CACHE, lab.PACE_FILE, lab.ACT_FILE = KIT, OUT, CACHE, TMP / "pace.json", TMP / "act.jsonl"
lab.config_dir = lambda *a: KIT / "user"

# ── the stand-ins: ffmpeg (slow while TMP/slow stands, else the real one) and every program of the lab's (slow while TMP/slowpy stands)
real = shutil.which("ffmpeg")
(TMP / "bin" / "ffmpeg").write_text(f"#!/bin/bash\nif [ -e {TMP}/slow ]; then echo $$ >> {TMP}/pids; sleep 40 & echo $! >> {TMP}/pids; wait; fi\nexec {real} \"$@\"\n", encoding="utf-8")
FAKE = TMP / "fake.py"
FAKE.write_text(f"#!{sys.executable}\nTMP = {str(TMP)!r}\n" + '''
import json, os, sys, time, wave
a = sys.argv[1:]
def wav(p, s=2.0, r=48000):
    os.makedirs(os.path.dirname(p) or ".", exist_ok=True)
    w = wave.open(open(p, "wb"), "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(r); w.writeframes(b"\\1\\0" * int(r * s) * 2); w.close()
def put(p, d): open(p, "w").write(json.dumps(d))
what = "midi" if "--json" in a else os.path.basename(a[0])
if what in ("stems_job.py",): os.makedirs(a[2], exist_ok=True)
if os.path.exists(TMP + "/slowpy"):
    if what == "whisper_job.py": open(a[2], "w").write("{half")
    open(TMP + "/pids", "a").write("%d\\n" % os.getpid())
    time.sleep(40)
seg = {"segments": [{"start": 0.2, "end": 1.0, "text": "one two three", "words": [{"w": "one", "s": 0.2, "e": 0.4}, {"w": "two", "s": 0.5, "e": 0.7}, {"w": "three", "s": 0.8, "e": 1.0}]}], "language": "en", "duration": 2.0, "device": "cpu"}
r = {}
if what == "midi":
    put(a[a.index("--json") + 1], {"notes": [[0.1, 0.5, 60, 0, False]], "instruments": [{"program": 0, "label": "piano"}]}); open(a[a.index("--mid") + 1], "wb").write(b"MThd")
elif what == "whisper_job.py": put(a[2], seg)
elif what == "stems_job.py":
    for n in ("vocals", "instrumental"): wav(a[2] + "/" + n + ".flac")
    r = {"models": [], "model_rate": 44100, "stems": [{"name": n, "file": n + ".flac"} for n in ("vocals", "instrumental")], "took": 1}
elif what == "upscale_job.py": wav(a[2] + "/up.wav"); r = {"input_sr": 48000, "cutoff_hz": 1, "keep_low": True, "files": [{"file": "up.wav"}], "took": 1}
elif what == "remaster_job.py": wav(a[2] + "/r.wav"); r = {"lufs_in": -10, "lufs_out": -14, "files": [{"file": "r.wav", "format": "wav"}], "took": 1}
elif what == "debuzz.py": wav(a[2]); r = {"seconds": 2, "took": 1}
elif what == "digital_gate.py": wav(a[2]); r = {"settings": {"drive_db": 4}, "character": "tape", "seconds": 2, "took": 1}
elif what == "daw_job.py": wav(a[3] + "/mix.flac"); r = {"versions": {}, "report": {}, "loudness": {}, "lowered_db": 0, "gain_db": 0, "files": [{"file": "mix.flac"}], "took": 1}
elif what == "inspect_job.py": put(a[2], {"loudness": {}})
elif what == "spectrum_job.py": open(a[2], "wb").write(b"HSP1")
elif what == "textend_job.py": r = {"text_end": 1.0, "device": "cpu"}
elif what == "decode256_job.py": wav(a[2]); r = {"seconds": 2, "took": 1, "device": "cpu", "peak": 0.5, "gain_db": 0}
elif what == "art_job.py": open(a[2], "wb").write(b"jpg"); r = {"painter": "x", "took": {}}
elif what in ("backing.py", "arrangement.py"):
    if a[1] == "level": r = {"a": {"lufs": -20.0}, "b": {"lufs": -14.0}}
    elif a[1] == "grid": r = {"bars": [0.0, 1.0], "bar_numbers": [1, 2], "num": 4, "den": 4, "bpm": 120, "said": "", "phase_sure": True}
    else:
        for n in ("audio.wav", "vocals.flac", "instrumental.flac", "voice.flac"): wav(a[3] + "/" + n)
        r = {"seconds": 2.0, "took": 1}
else: wav(a[2] + "/step.flac"); r = {"files": [{"file": "step.flac", "name": "step"}], "took": 1, "measure": {}}
print(json.dumps(r))
''', encoding="utf-8")
for f in (FAKE, TMP / "bin" / "ffmpeg"):
    f.chmod(0o755)
os.environ["PATH"] = f"{TMP}/bin:" + os.environ["PATH"]
lab.LAB_PY = lab.WHISPER_PY = lab.NUMPY_PY = lab.ART_PY = FAKE
lab.WHISPER_DIR = TMP / "whisper"
lab.need_stems = lab.need_torch = lab.need_whisper = lambda *a, **k: None
lab.torch_sees_cards = lambda: False
lab.job_ceiling = lambda: (0, False)
lab.training_now = lambda: False
lab.free_gpu = lambda *a, **k: (0, 9999)
lab.wait_card = lambda *a, **k: (0, 9999)
lab.behind_training = lambda env, cmd: (env, cmd)

# ── the takes: a song with words, the one its voice goes over, both split before; one never split
ABC = "X:1\nM:4/4\nL:1/16\nQ:1/4=120\nK:C\n% verse\n\"C\"C16|\"G\"G16|\n"


def tone(p, secs, rate=48000):
    t = np.arange(int(secs * rate)) / rate
    p.parent.mkdir(parents=True, exist_ok=True)
    x = 0.2 * np.sin(2 * np.pi * 220 * t)
    sf.write(str(p), np.stack([x, x], 1), rate, subtype="PCM_24" if p.suffix == ".flac" else "PCM_16")


for name, secs in (("t1", 60), ("t2", 4), ("t3", 4)):
    d = OUT / name
    tone(d / "audio.wav", secs)
    (d / "request.json").write_text(json.dumps({"lyrics": "[Verse]\none two three\nfour five six", "style": "pop", "abc": ABC}), encoding="utf-8")
    (d / "meta.json").write_text(json.dumps({"title": name, "seconds": secs}), encoding="utf-8")
    (d / "latents.f32").write_bytes(b"\0" * 64)
    if name != "t3":
        for s in ("vocals", "instrumental"):
            tone(d / "derived" / "stems-vocals" / f"{s}.flac", 4)
        (d / "derived" / "stems-vocals" / "manifest.json").write_text(json.dumps({"id": "stems-vocals", "kind": "stems", "source": "the take", "files": [
            {"name": s, "file": f"{s}.flac", "path": f"derived/stems-vocals/{s}.flac"} for s in ("vocals", "instrumental")]}), encoding="utf-8")
(KIT / "user" / "videos" / "t1.json").write_text(json.dumps({"name": "t1", "title": "t1", "seconds": 3, "look": {}, "shots": [
    {"i": 0, "t0": 0, "t1": 1.5, "text": "one", "scene": {}}, {"i": 1, "t0": 1.5, "t1": 3, "text": "two", "scene": {}}]}), encoding="utf-8")

# ── what the kinds ask of the machine, stood in for
muscriptor.binary, muscriptor.pick, muscriptor.weights = (lambda kit: FAKE), (lambda kit, size="": "small"), (lambda kit, size: "w")
lab.take_grid = lambda name, change=None: {"beats": [0, 0.5, 1, 1.5], "bars": [0, 2], "num": 4, "den": 4, "bpm": 120}
lab.vae256_status = lambda: {"torch": True, "ok": True, "have": {}}
lab.art_painter, lab.art_refusal, lab.art_pair = (lambda p=None: "qwen2512-q4"), (lambda p: ""), (lambda n: [])
lab._backing_transcribe = lambda *a: (ABC, "x")
lab.backing.bed = lambda abc: {"form": [], "key": "C", "meter": "4/4", "bpm": 120, "bars": 2, "chords": 2, "notes": 2, "abc": abc}
lab.AB_RUN = "import os,sys,json\na=json.loads(sys.argv[1])\nimport time\nif os.path.exists(%r):\n    open(%r,'a').write('%%d\\n'%%os.getpid()); time.sleep(40)\nos.makedirs(a[2]+'/pair1'); open(a[2]+'/pair1/compare.json','w').write('{}')" % (f"{TMP}/slowpy", f"{TMP}/pids")
lab.daw_info = lambda name, rel: (OUT / name, {"set": "derived/stems-vocals", "strips": [{"name": "vocals", "path": "derived/stems-vocals/vocals.flac", "versions": [], "title": "Vocals"}], "rate": 48000, "rest": None, "seconds": 4})
MIX = {"schema": lab.daw_mix.SCHEMA, "strips": {}}
READ = {"name": "t1", "path": "", "clean": "audio.wav", "grid": {"bars": [0, 1], "num": 4}, "transcriber": "x", "split": {}, "key": "C", "meter": "4/4", "bpm": 120, "bars": 2, "bed": ABC}
read0 = lab.backing_read_of
lab.backing_read_of = lambda name, *a: READ if name == "t1" else read0(name, *a)
lab.reel_song = lambda name: ([{"text": "one", "start": 0.1, "end": 1, "tt": [[0.1, 1]]}], "[Verse]\none", OUT / name / "audio.wav", 60.0, [1, 2, 3, 4])
lab.video_reel.listen = lambda audio: time.sleep(3 if (TMP / "slow").exists() else 0) or object()
lab.video_reel.pick = lambda *a, **k: {"parts": [], "why": ""}
STARTED = []
run0 = eqlib.Shaper.run
eqlib.Shaper.run = lambda self, x: (time.sleep(0.3 if (TMP / "slow").exists() else 0), run0(self, x))[1]       # the lab's own thread at work, block after block
orchestra.renderers_missing = lambda kit, nt=None: None


def played(kit, mid, use, out, rate):                  # an instrument that plays inside the lab: no program to end
    time.sleep(0.6 if (TMP / "slow").exists() else 0)
    tone(Path(out), 1.0, rate)


orchestra.render = played
orchestra.instrument_map = lambda kit, d=None: {}
orchestra.gm_bank = lambda kit: "x.sf2"
orchestra.prepare = lambda kit, notes, inst: notes
orchestra.velocities = lambda notes, stem: [90] * len(notes)
midi_lanes._instrument = lambda kit, d, part: {"kind": "sf2", "file": "x.sf2"}
builtin = {(p["id"], s["id"]): s for p in lab.plugin_kit.load_all(lab.PLUGINS, lab.BUILTIN_STEPS)[0] for s in p["steps"]}
STEP = next(k for k, s in builtin.items() if s["input"] != "stems" and not s["gpu"] and not s.get("hardware") and not any(q.get("required") for q in s.get("params") or []))


def midi_file():
    import mido
    m = mido.MidiFile(type=1, ticks_per_beat=480)
    for ch, prog in ((0, 33), (1, 0), (2, 48), (3, 24)):
        t = mido.MidiTrack()
        m.tracks.append(t)
        t.append(mido.Message("program_change", channel=ch, program=prog, time=0))
        t.append(mido.Message("note_on", channel=ch, note=40, velocity=100, time=0))
        t.append(mido.Message("note_off", channel=ch, note=40, velocity=0, time=480))
    b = io.BytesIO()
    m.save(file=b)
    return b.getvalue()


MID = midi_file()


def recording(secs=3):
    p = TMP / "rec.wav"
    tone(p, secs)
    return p.read_bytes()


def rec64():
    import base64
    return base64.b64encode(recording()).decode()


# ── the Narrator: its own folder, a made-up engine that says each piece after a while, an ear that waits
rd = lab.reader
if rd:
    rd.H.update(kit=KIT, outputs=OUT, whisper_py=FAKE, whisper_dir=TMP / "whisper", whisper_env=lambda gpu=None: (dict(os.environ), "cpu", ""), config_dir=lambda *a: KIT / "user")
    rd.runs_home().mkdir(parents=True, exist_ok=True)
    rd.voices_home().mkdir(parents=True, exist_ok=True)
    eng = KIT / "user/reader/engines/fake"
    eng.mkdir(parents=True)
    (eng / "engine.py").write_text("import numpy as np, os, time\ndef load(device, kit):\n    return {}\ndef reference(h, wav, sr, text):\n    return {}\ndef say(h, text, ref, opts):\n"
                                   f"    if os.path.exists({str(TMP / 'slow')!r}): time.sleep(40)\n    return (0.2 * np.sin(np.arange(24000) / 20)).astype(np.float32), 24000\n", encoding="utf-8")
    j = json.loads((HERE / "reader_engines/drama3/engine.json").read_text(encoding="utf-8"))
    j.update(id="fake", label="Fake", python={"cpu": sys.executable}, need_mb=100, sample_rate=24000)
    for k in ("stress_lang", "tiers"):
        j.pop(k, None)
    (eng / "engine.json").write_text(json.dumps(j), encoding="utf-8")

    class Ear:
        def __init__(self, lang, tag_re, threads=0):
            self.res, self.error = {}, ""

        def ref(self, said):
            return said

        def put(self, i, wav, said):
            self.res[i] = {"cer": 0.0, "edits": 0, "letters": 3, "werr": 0, "why": [], "heard": said}

        def wait(self, job, timeout=0):
            while (TMP / "slow").exists():
                if job.get("cancel"):
                    raise lab.Cancelled("stopped")
                time.sleep(0.1)
            return True

        def close(self):
            pass
    rd.Hearer = Ear


def said_run():
    """a finished reading, for its piece read again and its take checked"""
    if not RUN:
        r = rd.say({"mode": "narration", "text": "The first line of it. The second line of it.", "card": "cpu", "engine": "fake", "lang": "en", "seed": 3, "hear": False})
        until(lambda: "reader:" + r["id"] not in lab.jobs, 60)
        run = json.loads((rd.runs_home() / r["id"] / "run.json").read_text(encoding="utf-8"))
        assert run["status"] == "done", run
        RUN.append((r["id"], run["take"]))
    return RUN[0]


RUN = []

# ── a kind: (the function that starts it, its start, how it works: «py» the lab's programs, «ff» ffmpeg or the lab's own thread, a finished pass of its own
#    that may stay: a set of another kind, whole)
KINDS = {
    "gloss": ("gloss_async", lambda: lab.gloss_async("t1"), "py", ()),
    "timing": ("timing_async", lambda: lab.timing_async("t1"), "py", ("words",)),   # what Whisper heard, whole, may serve the next press
    "timing of a recording": ("timing_recording", lambda: lab.timing_recording({"lyrics": "[Verse]\none two three", "audio": rec64()}), "py", ("rec-",)),   # the recording is the hand's; and its words as above
    "spectrum": ("spectrum_async", lambda: lab.spectrum_async("t1"), "py", ()),
    "stems": ("stems_async", lambda: lab.stems_async("t1", "four"), "py", ()),
    "upscale": ("upscale_async", lambda: lab.upscale_async("t1", "normal"), "py", ()),
    "remaster": ("remaster_async", lambda: lab.remaster_async("t1", "{}"), "py", ()),
    "debuzz": ("debuzz_async", lambda: lab.debuzz_async("t1"), "py", ()),
    "gate": ("gate_async", lambda: lab.gate_async("t1"), "py", ()),
    "plugin": ("plugin_async", lambda: lab.plugin_async("t1", STEP[0], STEP[1]), "py", ()),
    "inspect": ("inspect_async", lambda: lab.inspect_async("t1"), "py", ()),
    "textend": ("textend_async", lambda: lab.textend_async("t1"), "py", ()),
    "decode256": ("decode256_async", lambda: lab.decode256_async("t1"), "py", ()),
    "art": ("art_async", lambda: lab.art_async("t1"), "py", ()),
    "ab": ("ab_report", lambda: lab.ab_report([["t1", ""], ["t2", ""]], ["a", "b"], {}), "py", ()),
    "DAW mix, a take too": ("daw_async", lambda: lab.daw_async("t1", "s", MIX, {}, as_take=True), "py", ()),
    "bounce": ("bounce_async", lambda: lab.bounce_async("t1", "s", MIX, {}, ["vocals"]), "py", ()),
    "eqb": ("eqb_async", lambda: lab.eqb_async("t1", "tame_sand"), "ff", ()),
    "midi": ("midi_async", lambda: lab.midi_async("t1"), "py", ()),
    "midi export": ("midi_export_async", lambda: lab.midi_export_async("t2"), "py", ("derived/midi-small-",)),
    "orchestra": ("orchestra_async", lambda: lab.orchestra_async("t2", "derived/stems-vocals/instrumental.flac"), "ff", ("derived/midi-small-",)),
    "midi lanes": ("midi_lanes_async", lambda: lab.midi_lanes_async("t2", "x.mid", MID), "ff", ()),
    "backing read": ("backing_read_async", lambda: lab.backing_read_async("t3"), "py", ("derived/stems-vocals",)),
    "backing finish": ("backing_finish_async", lambda: lab.backing_finish_async("t1", sung="t2"), "py", ()),
    "arrangement": ("arrangement_voice_async", lambda: lab.arrangement_voice_async("t2", take="t1"), "py", ()),
    "arrangement, a lane": ("arrangement_voice_async", lambda: lab.arrangement_voice_async("t2", take="t1", lane=True), "py", ()),
    "animatic": ("animatic_async", lambda: lab.animatic_async("t1", {}), "ff", ()),
    "clip": ("clip_async", lambda: lab.clip_async("t1", {}, draft=True), "ff", ()),
    "clip's light copy": ("clip_view_async", lambda: lab.clip_view_async("t2"), "ff", ()),
    "reel": ("reel_ask", lambda: lab.reel_ask("t1", {"pick": {"t0": 0, "t1": 20}, "lyrics": False}), "ff", ()),
    "reel's parts": ("reel_parts", lambda: lab.reel_parts("t1"), "ff", ()),
    "a room's wait for a card": ("video_wait", lambda: lab.video_wait("t1", "MiniMax H3", 9000, lambda: None if (TMP / "slow").exists() else [0], STARTED.append), "ff", ()),
}
if rd:
    KINDS.update({
        "reader transcription, Whisper": ("transcribe", lambda: rd.transcribe(recording(), {"file": "a.wav", "lang": "en"}), "py", ("transcripts/",)),   # the recording and its word «stopped»
        "reader transcription, ffmpeg": ("transcribe", lambda: rd.transcribe(recording(), {"file": "a.wav", "lang": "en"}), "ff", ("transcripts/",)),
        "reader": ("say", lambda: rd.say({"mode": "narration", "text": "The first line of it. The second line of it.", "card": "cpu", "engine": "fake", "lang": "en", "seed": 3, "hear": False}), "ff", ("reader/runs/",)),
        "reader, a piece again": ("fix", lambda: rd.fix({"id": said_run()[0], "piece": 0, "text": "Another line."}), "ff", ("run.json",)),
        "reader's check": ("check", lambda: rd.check({"take": said_run()[1]}), "ff", ()),
    })
src = (HERE / "lab.py").read_text(encoding="utf-8")
have = {f for f, *_ in KINDS.values()}
if not only:
    for m in re.finditer(r"\ndef (\w+)\([^\n]*\n(.*?)(?=\ndef |\nclass )", src, re.S):
        if re.search(r"_spawn\(work, job\b", m.group(2)):
            check(f"{m.group(1)}: its kind is stopped in this test", m.group(1) in have, "a new kind: give it a row in KINDS")
    if rd:
        for fn in re.findall(r"\ndef (\w+)\([^\n]*\n(?:(?!\ndef ).)*?_go\(job, ", (HERE / "reader.py").read_text(encoding="utf-8"), re.S):
            check(f"reader.{fn}: its kind is stopped in this test", fn in have, "a new kind: give it a row in KINDS")
        check("no thread of the Narrator's works past _go (a Stop would not reach what it starts)", len(re.findall(r"Thread\(target=_\w*work", (HERE / "reader.py").read_text(encoding="utf-8"))) == 0)

# ── the gate: a job held at the moment its result is whole
real_lands, GATE = jobtable.lands, {"job": None, "at": threading.Event(), "go": threading.Event(), "after": False}


def lands():
    mine = getattr(jobtable.MINE, "jobs", ())
    hold = bool(mine) and mine[-1] is GATE["job"]
    if hold and not GATE["after"]:
        GATE["at"].set()
        GATE["go"].wait(30)
    real_lands()
    if hold and GATE["after"]:
        GATE["at"].set()
        GATE["go"].wait(30)


jobtable.lands = lands


def tree(keeps):
    out = {}
    for base in (OUT, CACHE, KIT):
        for p in base.rglob("*"):
            rel = p.relative_to(TMP).as_posix()
            if p.is_file() and (".part" in rel or not any(k in rel for k in keeps)) and "/tmp/" not in rel and "said" not in rel and "stress" not in rel:
                out[rel] = (p.stat().st_size, p.stat().st_mtime_ns)
    return out


def begin(start):
    """(key, job) of the job that start() put in the table"""
    was = set(lab.jobs)
    start()
    found = [k for k in list(lab.jobs) if k not in was]
    return (found[0], lab.jobs[found[0]]) if found else (None, None)


def alive():
    out = []
    for p in (TMP / "pids").read_text(encoding="utf-8").split() if (TMP / "pids").is_file() else []:
        try:
            if Path(f"/proc/{p}/stat").read_text(encoding="utf-8").rsplit(")", 1)[-1].split()[0] != "Z":
                out.append(int(p))
        except OSError:
            pass
    return out


def over(key, job):
    return job is None or lab.jobs.get(key) is not job or job.get("status") in ("failed", "cancelled")


def told(key, job):
    """what whoever watches it reads: in the table, or remembered by it"""
    rec = lab.jobs.get(key) or lab.jobs.ended(key) or job or {}
    return (rec or {}).get("error"), (rec or {}).get("status")


subprocess.run([real, "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=red:s=320x180:d=1", str(V.clip_path(KIT, "t2", "16:9"))], check=True)
if rd and (not only or any("reader" in k for k in only)):
    said_run()
idle = threading.active_count()
WATCHED = ("gloss", "timing", "spectrum", "stems", "inspect", "textend", "decode256", "art", "ab", "midi", "midi export", "orchestra", "backing read", "reel's parts")
HAND = re.compile(r"(stopped( by hand)?|taken off the queue)$")


def ask(start, by):
    with lab.asked_by(by):
        r = start()
    return r[1] if isinstance(r, tuple) else r if isinstance(r, dict) else {"made": str(r)}


def going():
    return [k for k, v in list(lab.jobs.items()) if v.get("status") in ("queued", "running")]


for kind, (fn, start, way, keeps) in KINDS.items():
    if only and kind not in only:
        continue
    REELS = dict(lab.REEL_HEARD)
    # in the middle of its work
    (TMP / "pids").unlink(missing_ok=True)
    before = tree(keeps)
    flag = TMP / ("slowpy" if way == "py" else "slow")
    flag.touch()
    key, job = begin(start)
    begun = until(lambda: alive() if way == "py" else lab.jobs.get(key) is job, 20) and not time.sleep(0.8)
    lab.act_look()
    row = next((x for x in lab.act_now() if x["key"] == key), {})
    said, t0 = "", time.time()
    try:
        lab.job_stop(key)
    except FileNotFoundError as e:
        said = str(e)
    ended = until(lambda: over(key, job), 6)
    took = time.time() - t0
    flag.unlink(missing_ok=True)
    until(lambda: not alive() and key not in [k for k, v in lab.jobs.items() if v.get("status") == "running"], 6)
    time.sleep(0.3)                                    # what goes on behind the Stop would write now
    left = {k for k, v in tree(keeps).items() if before.get(k) != v}
    err, st = told(key, job)
    check(f"{kind}: in the middle, shown in the activity, ended in {took:.1f} s, nothing left", bool(begun) and not said and ended and took < 4 and not alive() and not left and bool(row), (begun, row, said, took, alive(), left, job))
    check("  told as stopped", err in (lab.STOPPED, lab.OFF_QUEUE, "stopped") or st == "cancelled", (err, st, job))
    lab.act_look()
    said = [x for _n, x in list(lab.ACT["lines"])[-4:]]
    check("  the activity never says it is done, nor failed", not any(re.search(r"· done$|FAILED", x) for x in said), said)
    lab.ACT["lines"].clear()
    if kind in WATCHED:                                # whoever waits for it asks with the address that starts it
        n = len(lab.jobs)
        lab.REEL_EAR.clear()
        two = [ask(start, "look"), ask(start, "look")]
        check("  a page that watches it, and a second one, hear «stopped», and nothing starts", all(HAND.match(str(r.get("error"))) for r in two) and not going(), (two, n, dict(lab.jobs)))
        lab.act_look()
        two = [ask(start, "look"), ask(start, "self")]
        check("  so does one that looks late, the job let go of, and the Studio's own wish is not begun over a hand's Stop", all(HAND.match(str(r.get("error"))) for r in two) and not going(), (two, dict(lab.jobs)))
        lab.jobs._ended.clear()
        r = ask(start, "look")
        check("  a look at what nobody remembers starts nothing either, and says so", r.get("gone") and r.get("status") == "failed" and not going(), (r, dict(lab.jobs)))
        flag.touch()
        r = ask(start, "press")
        check("  a hand's press begins anew", r.get("status") in ("queued", "running"), r)
        for k in going():
            with contextlib.suppress(FileNotFoundError):
                lab.job_stop(k)
        flag.unlink(missing_ok=True)
        lab.REEL_HEARD.clear(), lab.REEL_EAR.clear()
        until(lambda: not going() and not alive() and threading.active_count() <= idle + 2, 8)
    lab.jobs.clear()
    lab.REC_JOBS.clear()
    # at the last moment
    GATE.update(at=threading.Event(), go=threading.Event(), job=None)
    before = tree(keeps)
    held = threading.Lock()
    spawn0 = lab._spawn

    def spawn(fn_, job_=None, *parts, _s=spawn0):       # the gate knows its job before the job's thread runs
        if GATE["job"] is None:
            GATE["job"] = job_
        return _s(fn_, job_, *parts)
    lab._spawn = spawn
    if rd:
        rd.H["spawn"] = spawn
    key, job = begin(start)
    lab._spawn = spawn0
    if rd:
        rd.H["spawn"] = spawn0
    at = until(GATE["at"].is_set, 60)
    said = ""
    try:
        lab.job_stop(key)
    except FileNotFoundError as e:
        said = str(e)
    GATE["go"].set()
    until(lambda: over(key, job), 10)
    time.sleep(0.2)
    left = {k for k, v in tree(keeps).items() if before.get(k) != v}
    check(f"{kind}: at the last moment, all made and nothing in its place: nothing left", at and not said and over(key, job) and not left and lab.REEL_HEARD == REELS and not STARTED, (at, said, left, STARTED, job))
    if fn == "transcribe":
        rows = [json.loads(p.read_text(encoding="utf-8")) for p in rd.transcripts_home().glob("*/meta.json")]
        check("  its row says stopped, no words and no half-heard file beside it", rows and all(r["status"] == "stopped" for r in rows) and not list(rd.transcripts_home().glob("*/transcript.txt"))
              and not list(rd.transcripts_home().glob("*/whisper.json")) and not list(rd.transcripts_home().glob("*/audio16k.wav")), rows)
    if fn == "say":
        run = sorted(rd.runs_home().glob("*/run.json"), key=lambda p: p.stat().st_mtime)[-1]
        check("  its run says stopped", json.loads(run.read_text(encoding="utf-8"))["status"] == "stopped", run.read_text(encoding="utf-8")[-300:])
    lab.jobs.clear()
    lab.REC_JOBS.clear()

# ── those with a Stop of their own, by the same key
if not only:
    p = subprocess.Popen(["sleep", "40"])
    lab.jobs["artist:r1"] = {"status": "running", "started": time.time(), "kind": "artist", "procs": [p]}
    lab.job_stop("artist:r1")
    check("the Artist: its painter ended", until(lambda: p.poll() is not None, 5))
    lab.jobs.clear()
    p = subprocess.Popen(["sleep", "40"])
    training.LISTEN["s"], training.PROC["s"] = {"status": "running"}, p
    lab.job_stop("listen:s")
    check("the listener: its program ended, told so", until(lambda: p.poll() is not None, 5) and training.LISTEN["s"].get("stopped"))
    asked = []
    training._unit_state, training._systemctl = (lambda run: "active"), (lambda *a: (asked.append(a), subprocess.CompletedProcess(a, 0, "id", ""))[1])
    (training.paths(KIT)["runs"] / "r").mkdir(parents=True)
    (training.paths(KIT)["runs"] / "r" / "run.json").write_text("{}", encoding="utf-8")
    lab.job_stop("train:r")
    check("a training: its unit asked to save and end", any("--signal=SIGINT" in a for a in asked), asked)
    voiceguard.H.update(py=FAKE, take_dir=lab.take_dir, cache=CACHE, kit=KIT, ready=lambda: None, own_part=lambda d: {"instrumental": True, "kind": "generated"}, engine=lambda: {})
    voiceguard._place, at, go = (lambda: "cpu"), threading.Event(), threading.Event()
    voiceguard.measure = lambda *a: (at.set(), go.wait(20), {"db": -1.0, "at": 0})[2]
    before = tree(())
    voiceguard.ask("t2", True)
    ready = until(at.is_set)
    lab.job_stop("voice:t2")
    go.set()
    until(lambda: not voiceguard.WORK["on"], 5)
    check("the guard of instrumentals: let go while it was measured, nothing of it kept", ready and not [k for k in tree(()) if k not in before], [k for k in tree(()) if k not in before])

# ── the other side of the gate: made and on its way into its place, it is refused with a word and stands whole
if not only:
    for kind in ("stems", "eqb"):
        fn, start, way, keeps = KINDS[kind]
        GATE.update(at=threading.Event(), go=threading.Event(), after=True, job=None)
        spawn0 = lab._spawn
        lab._spawn = lambda f, j=None, *p: (GATE.update(job=GATE["job"] or j), spawn0(f, j, *p))[1]
        key, job = begin(start)
        lab._spawn = spawn0
        until(GATE["at"].is_set, 60)
        try:
            lab.job_stop(key)
            said = "taken"
        except FileNotFoundError as e:
            said = str(e)
        GATE["go"].set()
        until(lambda: key not in lab.jobs, 10)
        made = {p.name for p in (OUT / "t1" / "derived").iterdir()} - {"stems-vocals"}   # and nothing of all the stopped ones before it
        check(f"{kind}, stopped a moment too late: said so, and it stands", said == lab.ENDED_ALREADY and len(made) == 1 and not any(m.endswith(".part") for m in made), (said, made, dict(lab.jobs)))
        for m in made:
            shutil.rmtree(OUT / "t1" / "derived" / m)

# ── over HTTP, as the page asks: the address says by whom; the tree says which of its works a hand stopped
if not only:
    import urllib.error
    import urllib.request
    srv = lab.ThreadingHTTPServer(("127.0.0.1", 0), lab.Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()

    def http(path, body=None):
        try:
            with urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{srv.server_port}{path}", data=body), timeout=20) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())
    GATE["job"] = None
    (TMP / "slowpy").touch()
    a = http("/stems?name=t1&mode=four&by=press")
    b = http("/remaster?name=t1&s={}")
    keys = going()
    [http("/jobs/stop", json.dumps({"key": k}).encode()) for k in keys]
    until(lambda: not going(), 8)
    look = [http("/stems?name=t1&mode=four&by=look") for _ in range(2)]
    [lab.jobs.pop(k) for k in list(lab.jobs)]          # let go of, as fifteen seconds after a Stop
    d = http("/derived?name=t1")[1]
    look.append(http("/stems?name=t1&mode=four&by=look"))
    check("GET /stems by=press starts, by=look never: two readers and a late one hear the Stop", a[0] == 202 and len(keys) == 2 and [(c, r["error"]) for c, r in look[:2]] == [(500, lab.STOPPED)] * 2 and look[2][0] == 500
          and not going(), (a, keys, look))
    check("GET /derived: which of this take's works a hand stopped, after the table let go of them", b[1]["id"] in d["stopped"] and not d["running"], (b, d["stopped"]))
    a = http("/video/plan", json.dumps({"name": "t3", "by": "press"}).encode())
    [lab.job_stop(k) for k in going()]
    until(lambda: not going(), 8)
    b = http("/video/plan", json.dumps({"name": "t3", "by": "look"}).encode())
    check("POST /video/plan: its first ask times the take, the ones that wait for it never do", a[0] == 202 and b[0] in (400, 422, 500) and HAND.search(b[1]["error"]) and not going(), (a, b))
    (TMP / "slowpy").unlink()
    srv.shutdown()
if rd:
    rd.unload()
for p in alive():
    with contextlib.suppress(OSError):
        os.kill(p, 9)
shutil.rmtree(TMP, ignore_errors=True)
print("all good" if not bad else f"{len(bad)} failed: {bad}")
sys.exit(bool(bad))
