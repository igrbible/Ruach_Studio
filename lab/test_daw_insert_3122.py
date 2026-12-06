"""HERESY 3122 (DAW Ф1 · 05, Viktor 28–29.11.2026: «Жги свою DAW Ересь»): the Refiner's node chain as an insert on a lane. The built-in steps that work on
one lane say so (the Voice tamer, Voice attack and body and Amp (NAM) on any lane, Bass under the kick on the bass); chain_plan takes a lane as a
chain's start and refuses what works on the whole take; POST /daw/insert renders the lane's version through its links in turn on the chain runner,
each link's sound the next one's, a bypassed link left out, and the last link's sound is the lane's one new version, named by its chain, saying what
it was made from (the links inside are in the tree, never versions); rendered again from that render it starts from the same version, never from
itself; a lane a step added (a bounce) takes a chain the same way, and a step run on its file is its version now; a link that changes the length or
adds a lane stops the insert in words; one render a take at a time. Real renders on the processor (a six-second take of four stems made here, the
Studio's own NAM capture when it is here), no card, no take of the Library.
    .venv/bin/python lab/test_daw_insert_3122.py"""
import importlib.util
import json
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
import soundfile as sf

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
os.environ["CUDA_VISIBLE_DEVICES"] = ""
spec = importlib.util.spec_from_file_location("lab_under_test", HERE / "lab.py")
lab = importlib.util.module_from_spec(spec)
_reader = sys.modules.get("reader")
sys.modules["reader"] = None                           # the lab imported without its Reader: its setup never points the Reader at the real kit
try:
    spec.loader.exec_module(lab)
finally:
    if _reader is not None:
        sys.modules["reader"] = _reader
    else:
        sys.modules.pop("reader", None)
import chain_plan  # noqa: E402
import daw  # noqa: E402
import nam_amp  # noqa: E402
import paths  # noqa: E402   HERESY 2330: where the weights live
import plugins as plugin_kit  # noqa: E402

bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:600] + ")"))
    if not ok:
        bad.append(what)


TMP = Path(tempfile.mkdtemp(prefix="daw-insert-3122-"))
lab.OUTPUTS = TMP / "outputs"
lab.ACT_FILE = TMP / "lab-activity.jsonl"
lab.PACE_FILE = TMP / "user" / "refiner-pace.json"
lab.PLUGINS = TMP / "plugins"                          # the user's plugins: two of this test's own below, never the Studio's user/plugins
SR, SECS = 48000, 6.0
N = int(SR * SECS)
t = np.arange(N) / SR
rng = np.random.default_rng(7)


def stereo(x):
    return np.stack([x, x * 0.97], axis=1).astype(np.float32)


# a voice with a ringing overtone, a guitar of sawtooth chords, a bass at 55 Hz, a kick every half second
f0 = 220 * (1 + 0.01 * np.sin(2 * np.pi * 5 * t))
voice = sum(np.sin(2 * np.pi * k * np.cumsum(f0) / SR) / k for k in range(1, 12)) * 0.15 + 0.05 * np.sin(2 * np.pi * 3520 * t) * (np.sin(2 * np.pi * 0.5 * t) > 0)
guitar = sum(((t * f * SR % SR) / SR * 2 - 1) for f in (196.0, 246.9, 293.7)) * 0.08 * (0.6 + 0.4 * np.abs(np.sin(2 * np.pi * 1.5 * t)))
bass = 0.3 * np.sin(2 * np.pi * 55 * t)
kick = np.zeros(N)
for k0 in range(0, N, SR // 2):
    n = min(N - k0, 4800)
    kick[k0:k0 + n] += 0.8 * np.sin(2 * np.pi * 60 * np.arange(n) / SR) * np.exp(-np.arange(n) / 900)
STEMS = {"vocals": voice, "drums": kick + 0.01 * rng.standard_normal(N), "bass": bass, "other": guitar}
T = "t-insert"
d = lab.OUTPUTS / T
sd = d / "derived" / "stems-four"
sd.mkdir(parents=True)
(d / "request.json").write_text("{}", encoding="utf-8")
sf.write(str(d / "audio.wav"), stereo(sum(STEMS.values())), SR, subtype="PCM_24")
for n, x in STEMS.items():
    sf.write(str(sd / f"{n}.flac"), stereo(x), SR, subtype="PCM_24")
json.dump({"kind": "stems", "mode": "four", "source": "the take", "created": "2026-11-29 10:00", "files": [{"name": n, "file": f"{n}.flac"} for n in STEMS]},
          open(sd / "manifest.json", "w", encoding="utf-8"))
SET = "derived/stems-four"
# two plugins of the test's own: a step on a file that makes it half a second longer, and one that adds a lane
pl = lab.PLUGINS / "x-test"
pl.mkdir(parents=True)
(pl / "longer.py").write_text('''import json, sys
import numpy as np, soundfile as sf
x, sr = sf.read(sys.argv[1], always_2d=True)
sf.write(sys.argv[2] + "/longer.flac", np.concatenate([x, np.zeros((sr // 2, x.shape[1]))]), sr)
print(json.dumps({"files": [{"name": "longer", "file": "longer.flac"}]}))
''', encoding="utf-8")
(pl / "lane.py").write_text('''import json, sys, shutil
shutil.copy(sys.argv[1], sys.argv[2] + "/lane.flac")
print(json.dumps({"files": [{"name": "a lane", "file": "lane.flac", "track": "x_lane"}]}))
''', encoding="utf-8")
json.dump({"id": "x-test", "name": "X test", "steps": [{"id": "longer", "label": "Longer", "script": "longer.py"},
                                                        {"id": "lane", "label": "A lane", "script": "lane.py"}]}, open(pl / "plugin.json", "w"))


def info():
    lab.DAW_SEEN.clear()
    return lab.daw_info(T, SET)[1]


def strip(name):
    return next(s for s in info()["strips"] if s["name"] == name)


def wait_insert(s=600):
    t0 = time.time()
    while time.time() - t0 < s:
        j = lab.daw_insert_state(T)
        if j.get("status") != "running":
            return j
        time.sleep(0.2)
    return lab.daw_insert_state(T)


def manifest(path):
    return json.load(open(d / Path(path).parent / "manifest.json", encoding="utf-8"))


def rms_db(a, b):
    x, _ = sf.read(str(d / a), always_2d=True)
    y, _ = sf.read(str(d / b), always_2d=True)
    m = min(len(x), len(y))
    return 10 * np.log10(np.mean((x[:m] - y[:m]) ** 2) / (np.mean(x[:m] ** 2) + 1e-12) + 1e-12)


# ---- the steps that say they work on one lane
plugs = plugin_kit.load_all(lab.PLUGINS, lab.BUILTIN_STEPS)[0]
ru = {s["id"]: s for p in plugs if p["id"] == "ruach" for s in p["steps"]}
pub = {s["id"]: s for p in plugin_kit.public(plugs) if p["id"] == "ruach" for s in p["steps"]}
check("the built-in steps on one lane: the Voice tamer, Voice attack and body and Amp (NAM) any lane, Bass under the kick the bass; Whole lead, Pianoteq, Ambient none; the page sees it",
      ru["tamer"]["lane"] is True and ru["shape"]["lane"] is True and ru["nam"]["lane"] is True and ru["duck"]["lane"] == ["bass"] and ru["lead"]["lane"] is False
      and ru["pianoteq"]["lane"] is False and ru["ambient"]["lane"] is False and pub["nam"]["lane"] is True and pub["duck"]["lane"] == ["bass"],
      {k: ru[k]["lane"] for k in ("tamer", "shape", "nam", "duck", "lead", "pianoteq", "ambient")})
check("  a plugin's step says no lane unless it says so (lane: false)", all(s["lane"] is False for p in plugs if p["id"] == "x-test" for s in p["steps"]))

# ---- chain_plan: a lane starts the chain
LANE = {"step": "lane", "set": SET, "lane": "other", "file": SET + "/other.flac", "origin": SET + "/other.flac", "label": "Dirty guitar"}


def plan(*rest, first=None):
    return chain_plan.pipeline({"pipeline": [dict(first or LANE)] + list(rest)}, plugs)


p = plan({"step": "plugin", "plugin": "ruach", "sid": "tamer"}, {"step": "plugin", "plugin": "ruach", "sid": "glue"}, {"step": "gate", "params": {"character": "tape"}})
check("a lane's chain: the lane, a step on one lane, a step on a file, the gateway; the label and the lane kept",
      [x["step"] for x in p] == ["lane", "plugin", "plugin", "gate"] and p[0]["label"] == "Dirty guitar" and p[0]["lane"] == "other" and p[1]["label"] == "Voice tamer", p)
for rest, why in ((({"step": "debuzz"},), "the Debuzz works on the whole take"), (({"step": "plugin", "plugin": "ruach", "sid": "lead"},), "Whole lead works on the whole set"),
                  (({"step": "plugin", "plugin": "ruach", "sid": "duck"},), "Bass under the kick on the guitar"), (({"step": "remaster"},), "the remaster"),
                  (({"step": "plugin", "plugin": "ruach", "sid": "pianoteq"},), "Pianoteq plays the set's own stem, not the lane in hand"),
                  (tuple({"step": "gate"} for _ in range(13)), "thirteen links")):
    try:
        plan(*rest)
        check("refused: " + why, False, "accepted")
    except ValueError as e:
        check("refused: " + why + " («" + str(e)[:90] + "»)", True)
for first, why in ((dict(LANE, lane="rest"), "the rest is no lane"), (dict(LANE, file="../x.flac"), "a file outside the take"), (dict(LANE, set="derived/a/b"), "a set that is no set")):
    try:
        plan({"step": "gate"}, first=first)
        check("refused: " + why, False, "accepted")
    except ValueError as e:
        check("refused: " + why + " («" + str(e)[:70] + "»)", True)
try:
    chain_plan.pipeline({"pipeline": [{"step": "gate"}, LANE]}, plugs)
    check("refused: a lane in the middle", False, "accepted")
except ValueError as e:
    check("refused: a lane in the middle («" + str(e)[:50] + "»)", True)
check("  the bass lane takes Bass under the kick", [x["step"] for x in plan({"step": "plugin", "plugin": "ruach", "sid": "duck"}, first=dict(LANE, lane="bass"))] == ["lane", "plugin"])

# ---- a render: tamer, shape bypassed, NAM, glue on the guitar
have_nam = nam_amp.listing(lab.KIT)["count"] > 0
cap = ""
if have_nam:
    cap = next((c["id"] for g in nam_amp.listing(lab.KIT)["groups"] for c in g["captures"] if c.get("ok") and c["id"].startswith("studio:guitar/")), "")
    have_nam = bool(cap)
links = [{"plugin": "ruach", "sid": "tamer", "params": {"depth": 6, "colour": "all"}}, {"plugin": "ruach", "sid": "shape", "params": {}, "off": True}]
if have_nam:
    links.append({"plugin": "ruach", "sid": "nam", "params": {"capture": cap, "drive": 3, "cab": "generic"}})
links.append({"plugin": "ruach", "sid": "glue", "params": {}})
t0 = time.time()
r = lab.daw_insert_async(T, {"set": SET, "lane": "other", "version": "", "links": links, "label": "Dirty guitar", "versions": {}})
j = wait_insert()
print(f"  (the first render took {time.time() - t0:.1f} s, NAM {'with ' + cap if have_nam else 'not here: left out'})")
ran = [s for s in j.get("steps", []) if s["step"] != "lane"]
check("POST /daw/insert: the chain runs on the runner under the take's insert key, apart from its Refiner chain; done, the bypassed link left out",
      r.get("status") == "running" and j.get("status") == "done" and [s.get("sid") for s in ran] == [x["sid"] for x in links if not x.get("off")] and T not in lab.CHAINS, j)
fin = j.get("final", "")
mans = [manifest(s["file"]) for s in ran]
check("  each link marked: which insert, its place, the last one final; each made from the one before (the first from the lane as split)",
      all(m.get("insert", {}).get("link") == i + 1 and m["insert"]["of"] == len(ran) and m["insert"]["final"] == (i == len(ran) - 1) for i, m in enumerate(mans))
      and mans[0]["source"] == SET and mans[-1]["source"] == ran[-2]["file"] and all(m["insert"]["from"] == SET + "/other.flac" for m in mans), [m.get("insert") for m in mans])
check("  every link's sound names the lane's own file as its source (a version of the lane), the stems step's from the lane given alone",
      all(f.get("source") == SET + "/other.flac" for m in mans for f in m["files"]) and mans[0]["files"][0]["file"] == "other.flac", [m["files"] for m in mans])
vs = strip("other")["versions"]
ins = [v for v in vs if v.get("insert")]
check("the lane gets ONE version, the last link's, named by its chain («INS · Dirty guitar»), saying what it was made from; the links inside are no versions",
      len(vs) == 2 and len(ins) == 1 and ins[0]["path"] == fin and ins[0]["label"] == "INS · Dirty guitar" and ins[0]["insert"]["from"] == SET + "/other.flac"
      and ins[0]["insert"]["links"] == [x.get("label") for x in ran], vs)
fi = sf.info(str(d / fin))
check("  of the lane's length and rate, and changed (tamer, NAM, glue heard: the difference over the input above −30 dB)",
      abs(fi.frames / fi.samplerate - SECS) < 0.05 and fi.samplerate == SR and rms_db(SET + "/other.flac", fin) > -30, (fi.frames / fi.samplerate, fi.samplerate, rms_db(SET + "/other.flac", fin)))
others = {s["name"]: len(s["versions"]) for s in info()["strips"] if s["name"] != "other"}
check("  no other lane got a version (the tamer worked on the guitar alone, not on the voices)", all(v == 1 for v in others.values()), others)

# ---- rendered again from the render: from the same version, never from itself; the gateway as a link
links2 = [{"plugin": "ruach", "sid": "tamer", "params": {}, "off": True}, {"gate": True, "params": {"character": "tape"}}]
lab.daw_insert_async(T, {"set": SET, "lane": "other", "version": fin, "links": links2, "label": "Dirty guitar"})
j2 = wait_insert()
fin2 = j2.get("final", "")
m2 = manifest(fin2) if fin2 else {}
vs2 = strip("other")["versions"]
check("rendered again while the lane plays the render: made from the version the render was made from (as split), not from the render; the gateway a link of its own",
      j2.get("status") == "done" and m2.get("kind") == "gate" and m2.get("source") == SET + "/other.flac" and m2["insert"]["from"] == SET + "/other.flac"
      and m2["insert"]["final"] and m2["files"][0]["source"] == SET + "/other.flac", (j2.get("error"), m2.get("insert"), m2.get("source")))
check("  the lane has two renders now, each a version (the way back is every version before)", len([v for v in vs2 if v.get("insert")]) == 2 and len(vs2) == 3, [v["label"] for v in vs2])

# ---- a lane a step added (a bounce): a chain on it, and a step run on its file its version
bd = d / "derived" / "bounce-x"
bd.mkdir()
sf.write(str(bd / "bounce.flac"), stereo(0.5 * (guitar + bass)), SR, subtype="PCM_24")
json.dump({"id": "bounce-x", "kind": "bounce", "label": "Bounce in place", "source": SET, "track": "bounce_1", "created": "2026-11-29 10:01",
           "files": [{"name": "Guitar bus", "file": "bounce.flac", "path": "derived/bounce-x/bounce.flac", "track": "bounce_1", "title": "Guitar bus"}]},
          open(bd / "manifest.json", "w"))
lab.daw_insert_async(T, {"set": SET, "lane": "bounce_1", "links": [{"plugin": "ruach", "sid": "shape", "params": {"attack": 4}}, {"plugin": "ruach", "sid": "mono", "params": {}}], "label": "Bus"})
j3 = wait_insert()
b = strip("bounce_1")
check("a bounce's lane (a bus in place) takes a chain the same way: a step on one lane and a step on a file, the render its version",
      j3.get("status") == "done" and [v["label"] for v in b["versions"]] == ["Guitar bus", "INS · Bus"] and b["versions"][1]["path"] == j3.get("final"), (j3.get("error"), b["versions"]))
od = d / "derived" / "plugin-ruach-glue-x"                # the console's one-step insert on that lane: a step run on its file, no source of its own on the file
od.mkdir()
shutil.copy(bd / "bounce.flac", od / "glue.flac")
json.dump({"id": "plugin-ruach-glue-x", "kind": "plugin", "label": "Peak glue", "source": "derived/bounce-x/bounce.flac", "created": "2099-01-01 00:00",
           "files": [{"name": "glued", "file": "glue.flac", "path": "derived/plugin-ruach-glue-x/glue.flac"}]}, open(od / "manifest.json", "w"))
check("  a step run on a lane's file (the console's one-step insert) is that lane's version now, as a stem's is",
      [v["label"] for v in strip("bounce_1")["versions"]] == ["Guitar bus", "INS · Bus", "glued"], [v["label"] for v in strip("bounce_1")["versions"]])
sp = d / "derived" / "stems-x"                            # a split of that file is no version of it
sp.mkdir()
shutil.copy(bd / "bounce.flac", sp / "vocals.flac")
json.dump({"id": "stems-x", "kind": "stems", "source": "derived/bounce-x/bounce.flac", "created": "2026-11-29 10:06", "files": [{"name": "vocals", "file": "vocals.flac"}]},
          open(sp / "manifest.json", "w"))
check("  a set split from it is not its version (only a step's or the gateway's branch)", len(strip("bounce_1")["versions"]) == 3, [v["label"] for v in strip("bounce_1")["versions"]])
shutil.rmtree(sp)

# ---- the bass under the kick, on the bass lane, the drums as the DAW plays them
lab.daw_insert_async(T, {"set": SET, "lane": "bass", "links": [{"plugin": "ruach", "sid": "duck", "params": {"depth": 6}}], "label": ""})
j4 = wait_insert()
vb = [v for v in strip("bass")["versions"] if v.get("insert")]
check("Bass under the kick on the bass lane: its version, named by its link when the chain has no name («INS · Bass under the kick»)",
      j4.get("status") == "done" and len(vb) == 1 and vb[0]["label"] == "INS · Bass under the kick" and rms_db(SET + "/bass.flac", vb[0]["path"]) > -40, (j4.get("error"), vb))

# ---- refused in words
lab.daw_insert_async(T, {"set": SET, "lane": "vocals", "links": [{"plugin": "ruach", "sid": "glue"}, {"plugin": "x-test", "sid": "longer"}]})
j5 = wait_insert()
check("a link that makes the lane longer stops the insert in words; the lane gets no version",
      j5.get("status") == "failed" and "cannot be a link" in (j5.get("error") or "") and "6.50 s" in (j5.get("error") or "")
      and len(strip("vocals")["versions"]) == 1, (j5.get("error"), [v["label"] for v in strip("vocals")["versions"]]))
lab.daw_insert_async(T, {"set": SET, "lane": "vocals", "links": [{"plugin": "x-test", "sid": "lane"}]})
j6 = wait_insert()
check("  a link that adds a lane of its own stops it too", j6.get("status") == "failed" and "adds a lane of its own" in (j6.get("error") or ""), j6.get("error"))
for body, why in (({"lane": "rest", "links": [{"gate": True}]}, "the rest"), ({"lane": "other", "version": "derived/nowhere.flac", "links": [{"gate": True}]}, "a version not the lane's"),
                  ({"lane": "other", "links": [{"gate": True, "off": True}]}, "every link bypassed"), ({"lane": "other", "links": []}, "no links"),
                  ({"lane": "other", "links": [{"plugin": "ruach", "sid": "duck"}]}, "Bass under the kick on the guitar"),
                  ({"lane": "other", "links": [{"gate": True}], "versions": {"bass": "derived/nowhere.flac"}}, "a held version not of its lane")):
    try:
        lab.daw_insert_async(T, dict({"set": SET}, **body))
        check("refused at once: " + why, False, "accepted")
    except ValueError as e:
        check("refused at once: " + why + " («" + str(e)[:80] + "»)", True)
lab.CHAINS[T + lab.INSERT_KEY] = {"status": "running", "insert": {"lane": "bass"}, "steps": []}
try:
    lab.daw_insert_async(T, {"set": SET, "lane": "other", "links": [{"gate": True}]})
    check("one render a take: a second refused while one runs", False, "accepted")
except ValueError as e:
    check("one render a take: a second refused while one runs, the lane running named («" + str(e)[:70] + "»)", "the lane bass" in str(e))
lab.CHAINS.pop(T + lab.INSERT_KEY, None)
check("  the take's Refiner chain is its own: GET /chain says none while the inserts ran", lab.CHAINS.get(T) is None)

# ---- HERESY 3264 (DAW Ф4 · 06's tail of 05): Voice upscale a link of a voice lane's chain: it says the voice lanes; with the cards busy the insert stops in
# the card guard's words with its offer (3019, 3020); on an empty 3090 (none taken that is not empty) the lane's version at its length and rate
import subprocess as _sp  # noqa: E402
import cards_busy  # noqa: E402
check("Voice upscale works on one voice lane (vocals, lead_vocal, backing_vocals), and the page sees it", ru["vupscale"]["lane"] == ["vocals", "lead_vocal", "backing_vocals"]
      and pub["vupscale"]["lane"] == ["vocals", "lead_vocal", "backing_vocals"] and ru["vupscale"]["gpu"] is True, ru["vupscale"].get("lane"))
try:
    lab.daw_insert_async(T, {"set": SET, "lane": "other", "links": [{"plugin": "ruach", "sid": "vupscale", "params": {}}]})
    check("refused at once: Voice upscale on the guitar", False, "accepted")
except ValueError as e:
    check("refused at once: Voice upscale on the guitar («" + str(e)[:80] + "»)", True)
_free_gpu, _unload = lab.free_gpu, lab.engine_unload
lab.engine_unload = lambda why="": False                # never the live Studio's models asked to go by a test
held = [{"card": 0, "who": "a test's stand-in", "mb": 23000}]
def _busy(need=None, **kw):
    raise cards_busy.CardsBusy(f"no card can take this now (it needs {need} MB): card 0 holds 23000 MB of a test's stand-in", need, held)
lab.free_gpu = _busy
before_v = len(strip("vocals")["versions"])
lab.daw_insert_async(T, {"set": SET, "lane": "vocals", "links": [{"plugin": "ruach", "sid": "vupscale", "params": {"mode": "subtle"}}], "label": "Air"})
j7 = wait_insert(120)
check("  the cards busy: the insert stops in the card guard's words with its offer (who holds them, wait), no version made",
      j7.get("status") == "failed" and "no card can take this now (it needs 11000 MB)" in (j7.get("error") or "") and (j7.get("busy") or {}).get("need") == 11000
      and {"way": "wait"} in ((j7.get("busy") or {}).get("choices") or []) and len(strip("vocals")["versions"]) == before_v, (j7.get("error"), j7.get("busy")))
lab.free_gpu = _free_gpu
try:
    q = _sp.run(["nvidia-smi", "--query-gpu=index,memory.used,memory.total", "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=20).stdout
    empty = [int(r.split(",")[0]) for r in q.strip().splitlines() if r.strip() and int(r.split(",")[1]) < 400 and int(r.split(",")[2]) >= 20000]
except (OSError, _sp.SubprocessError, ValueError):
    empty = []
if paths.at(paths.REFINER_UNIVERSR, lab.KIT).is_dir() and empty:   # where upscale_job.OWN reads the weights
    card = empty[0]
    lab.free_gpu = lambda need=None, **kw: (card, 24000)  # that empty card, no other
    lab.daw_insert_async(T, {"set": SET, "lane": "vocals", "links": [{"plugin": "ruach", "sid": "vupscale", "params": {"mode": "subtle"}}], "label": "Air"})
    t0 = time.time()
    j8 = wait_insert(1500)
    vv = [v for v in strip("vocals")["versions"] if v.get("insert") and v["label"] == "INS · Air"]
    ok8 = j8.get("status") == "done" and len(vv) == 1
    if ok8:
        a8, b8 = sf.info(str(sd / "vocals.flac")), sf.info(str(d / vv[0]["path"]))
        m8 = manifest(vv[0]["path"])
    check(f"  on the empty card {card}: the voice lane's version, its length and rate kept ({time.time() - t0:.0f} s), made from the lane's file, its top drawn anew",
          ok8 and abs(b8.frames - a8.frames) <= 1 and b8.samplerate == a8.samplerate and all(f.get("source") == SET + "/vocals.flac" for f in m8["files"] if f.get("file", "").endswith(".flac"))
          and "top drawn anew" in (m8.get("summary") or ""), (j8.get("error"), vv[:1]))
    lab.free_gpu = _free_gpu
else:
    print("  --    no empty 3090 here now (or no UniverSR): the real render of Voice upscale on a lane not taken")
lab.engine_unload = _unload

shutil.rmtree(TMP, ignore_errors=True)
print(f"test_daw_insert_3122: {'all passed' if not bad else str(len(bad)) + ' FAILED'}")
sys.exit(1 if bad else 0)
