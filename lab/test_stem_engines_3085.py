"""HERESY 3085: the Refiner's stemmer engines in the lab, no model run (stems_job.py is faked; its own run is checked on the processor apart).
The engines' words (stem_engines.parse, word, suffix, missing, here); a split that says none is the split as before (its command, its set, its
key); one that says some has its own set (stems-four-leapxe-kit), its command carries them and its manifest names them; the same split asked
again answers with that set; an engine whose files are not here refuses in words before its turn; the chain's classic step and a pipeline's
stems step carry the node's engines, a set given never; the DAW, its DAWproject and REAPER export keep the whole drums and let the kit wait
(3097: in the DAW on lanes of their own, muted).
    python3 lab/test_stem_engines_3085.py"""
import contextlib
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import time
import wave
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
os.environ.setdefault("CUDA_VISIBLE_DEVICES", "")
import stem_engines  # noqa: E402
import chain_plan  # noqa: E402
import daw  # noqa: E402
import dawproject  # noqa: E402
import rpp  # noqa: E402

bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:400] + ")"))
    if not ok:
        bad.append(what)


# ---- 1. the words
P = stem_engines.parse
check("none said: no engines (the split as before)", P("", "eight") == {} and P("voice=ep317,band=sw,lead=becruily,drums=none", "eight") == {})
check("  the ones away from the first, in the stages' order", P("drums=kit,voice=leapxe", "eight") == {"voice": "leapxe", "drums": "kit"})
check("  a stage the mode does not run is left out (lead in six, band and drums in vocals)",
      P("lead=aufr33,band=6s", "six") == {"band": "6s"} and P("band=6s,drums=kit,voice=leapxe", "vocals") == {"voice": "leapxe"})
for w in ("voice=nope", "colour=red", "voice"):
    try:
        P(w, "four")
        e = None
    except ValueError as x:
        e = x
    check(f"  {w!r} refused, naming what is known", e is not None and "voice=ep317|leapxe" in str(e), e)
check("  word and suffix", stem_engines.word({"voice": "leapxe", "drums": "kit"}) == "voice=leapxe,drums=kit" and stem_engines.suffix({"voice": "leapxe", "drums": "kit"}) == "-leapxe-kit"
      and stem_engines.suffix({}) == "")
EMPTY = Path(tempfile.mkdtemp(prefix="stem-engines-3085-"))
check("  missing: every file of an engine not here, none for the first of each", stem_engines.missing(EMPTY, {"drums": "kit"}) ==
      ["mdxc/MDX23C-DrumSep-aufr33-jarredou.ckpt", "mdxc/config_drumsep_mdx23c.yaml"] and stem_engines.missing(EMPTY, {}) == [])
h = stem_engines.here(EMPTY)
check("  here: the first of each always, the others by their files", h["voice"] == {"ep317": True, "leapxe": False} and h["drums"] == {"none": True, "kit": False}, h)
n = sum(size for files in stem_engines.WEIGHTS.values() for _r, size, _s, _u, _l in files)
check("  the part's size as weights.py says it (1.9 GB)", 1.85e9 < n < 1.95e9, n)

# ---- 2. the lab: the split's command, set, key and manifest
spec = importlib.util.spec_from_file_location("lab_under_test", HERE / "lab.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)
TMP = Path(tempfile.mkdtemp(prefix="stems-3085-"))
lab.OUTPUTS = TMP
lab.ACT_FILE = TMP / "lab-activity.jsonl"
d = TMP / "t1"
(d / "derived").mkdir(parents=True)
(d / "request.json").write_text("{}", encoding="utf-8")
with wave.open(str(d / "audio.wav"), "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(8000); w.writeframes(b"\0\0" * 8000)


@contextlib.contextmanager
def turn(job, mb, kind, name, say, cpu=False, mode=None):
    yield None


lab.card_turn = turn
lab.behind_training = lambda env, cmd: (env, cmd)
NEEDS = []
real_need = lab.need_stems
lab.need_stems = lambda mode, eng=None: NEEDS.append((mode, eng))
RUNS = []
real_run = subprocess.run


def fake_run(cmd, *a, **kw):
    words = [str(c) for c in cmd]
    if not words[1:2] or not words[1].endswith("stems_job.py"):
        return real_run(cmd, *a, **kw)
    RUNS.append(words)
    out = Path(words[3])
    out.mkdir(parents=True, exist_ok=True)
    (out / "vocals.flac").write_bytes(b"fLaC")
    r = {"models": ["fake"], "stems": [{"name": "vocals", "file": "vocals.flac", "title": "Vocals"}], "took": 1.0}
    return subprocess.CompletedProcess(cmd, 0, json.dumps(r) + "\n", "")


lab.subprocess.run = fake_run


def done(fn, secs=10):
    t0 = time.time()
    while time.time() - t0 < secs:
        r = fn()
        if not r.get("status"):
            return r
        if r.get("status") == "failed":
            return r
        time.sleep(0.1)
    return r


r = done(lambda: lab.stems_async("t1", "four"))
check("a split that says none: set stems-four, the command as before (no fourth argument), no engines in its manifest",
      r.get("id") == "stems-four" and RUNS[-1][4:] == ["four"] and "engines" not in r and NEEDS[-1] == ("four", None), (r, RUNS[-1:], NEEDS[-1:]))
r = done(lambda: lab.stems_async("t1", "four", engines="drums=kit,voice=leapxe,lead=aufr33"))
check("  one that says some: a set of its own, the command carries them in order, the manifest names them, lead dropped in four",
      r.get("id") == "stems-four-leapxe-kit" and RUNS[-1][4:] == ["four", "voice=leapxe,drums=kit"] and r.get("engines") == {"voice": "leapxe", "drums": "kit"}
      and NEEDS[-1] == ("four", {"voice": "leapxe", "drums": "kit"}), (r, RUNS[-1:]))
n0 = len(RUNS)
r2 = lab.stems_async("t1", "four", engines="voice=leapxe,drums=kit")
check("  asked again: the set it gave, nothing run", r2.get("id") == "stems-four-leapxe-kit" and len(RUNS) == n0, r2)
check("  the default set is still its own", json.load(open(d / "derived/stems-four/manifest.json")).get("id") == "stems-four")
try:
    lab.stems_async("t1", "four", engines="voice=nope")
    e = None
except ValueError as x:
    e = x
check("  an engine not known: refused at once (ValueError, the route's 400)", e is not None, e)
lab.need_stems = real_need
lab.STEMS_SPLIT = EMPTY
try:
    lab.need_stems("eight", {"lead": "aufr33"})
    e = None
except RuntimeError as x:
    e = x
check("  an engine whose files are not here: refused in words, naming the file and where to fetch it",
      e is not None and "mel_band_roformer_karaoke_aufr33_viperx_sdr_10.1956.ckpt" in str(e) and "Engine → Models" in str(e), e)

# ---- 3. the chain
st = chain_plan.steps({"stems": True, "stems_mode": "eight", "stems_engines": "voice=leapxe,band=6s"})
check("the classic chain's stems step carries the node's engines", {"step": "stems", "mode": "eight", "engines": "voice=leapxe,band=6s"} in st, st)
st = chain_plan.steps({"stems": True, "stems_mode": "four"})
check("  none said: the step as before", {"step": "stems", "mode": "four"} in st, st)
pl = chain_plan.pipeline({"pipeline": [{"step": "stems", "mode": "six", "engines": "band=6s,lead=aufr33"}, {"step": "remaster"}]})
check("  a pipeline's stems step: its engines (lead left out in six)", pl[0] == {"step": "stems", "mode": "six", "engines": "band=6s"}, pl)
pl = chain_plan.pipeline({"pipeline": [{"step": "stems", "mode": "six", "set": "derived/stems-six", "engines": "band=6s"}]})
check("  a set given is split already: no engines", pl[0] == {"step": "stems", "mode": "six", "set": "derived/stems-six"}, pl)
try:
    chain_plan.pipeline({"pipeline": [{"step": "stems", "mode": "six", "engines": "band=11s"}]})
    e = None
except ValueError as x:
    e = x
check("  an engine not known: the step named", e is not None and str(e).startswith("step 1:"), e)

# ---- 4. the DAW keeps the whole drums, the kit waits
sd = d / "derived" / "stems-four-kit"
sd.mkdir()
names = ["vocals", "drums", "bass", "other", "instrumental", "kick", "snare", "toms", "hihat", "ride", "crash"]
for x in names:
    (sd / f"{x}.flac").write_bytes(b"fLaC")
json.dump({"id": "stems-four-kit", "kind": "stems", "mode": "four", "source": "the take", "files": [{"name": x, "file": f"{x}.flac"} for x in names]},
          open(sd / "manifest.json", "w"))
rule = [x for x in names if not any(n in names for n in daw.PARTS.get(x, ()))]   # HERESY 3097: the kit's lanes of their own, muted (test_daw_kit_3097.py)
check("the DAW's lanes: the whole drums, bass, other, vocals and the kit beside them; the instrumental left out", rule == ["vocals", "drums", "bass", "other", *daw.KIT], rule)
srcs = [("", x, "") for x in names]
for mod in (dawproject, rpp):
    w = dict(zip(names, mod.waiting(srcs, ["four"] * len(names))))
    check(f"  {mod.__name__}: the kit waits while the drums play", all(w[k] for k in daw.KIT) and not w["drums"] and w["instrumental"], w)

print(f"\n{len(bad)} failed" if bad else "\nall passed")
sys.exit(1 if bad else 0)
