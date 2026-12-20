"""HERESY 3019 · 3020: the cards busy (a training on all three), never a silent failure and never an endless wait. The guard's snapshot and the list of
processes on the cards are faked (no card is touched, no model runs: the jobs' programs are faked too). The MIDI export by stems of 26.11.2026 ends
failed with the guard's words and its offer, and the activity says FAILED, never «done», and files nothing into «Refined»; the stems, the upscale,
Whisper, a plugin's card step and the Artist's wait name who holds the cards; the processor's estimate comes from this machine's past runs or is said
unknown; a job sent to the processor beside a training goes behind it; one that waits for a card runs when a card frees, and its Stop ends it.
    python3 lab/test_cards_busy_3020.py"""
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
spec = importlib.util.spec_from_file_location("lab_under_test", HERE / "lab.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)
import cards_busy  # noqa: E402
import gpu_guard  # noqa: E402

bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:400] + ")"))
    if not ok:
        bad.append(what)


TMP = Path(tempfile.mkdtemp(prefix="cards-busy-3020-"))
lab.OUTPUTS = TMP
lab.ACT_FILE = TMP / "lab-activity.jsonl"
lab.ACT["lines"].clear()                                   # the lab's own log, read at its import, is not this test's
cards_busy.H["outputs"] = TMP


def take(name, secs=2.0):
    d = TMP / name
    (d / "derived").mkdir(parents=True, exist_ok=True)
    (d / "request.json").write_text("{}", encoding="utf-8")
    with wave.open(str(d / "audio.wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(8000)
        w.writeframes(b"\0\0" * int(8000 * secs))
    return d


take("t1")
STATE = {"free": False}


def snap(root=None):
    room = 24000 if STATE["free"] else 1500
    return [{"index": i, "total_mb": 24576, "free_mb": room, "limit_mb": None, "room_mb": room, "share": room / 24576, "foreign": [], "ok": True,
             "why": ""} for i in range(3)]


gpu_guard.snapshot = snap
try:
    gpu_guard.YIELDERS.clear()
except AttributeError:
    pass
cards_busy.gpu_apps = lambda: [] if STATE["free"] else [(101, 0, 22000), (102, 1, 22650), (103, 2, 21958)]
cards_busy.unit_of = lambda pid: "ruach-train-FTW-test"
lab.gpu_roles.load = lambda kit, gpus=None: {"jobs": [0, 1, 2]}
lab.training.gpus = lambda *a, **k: []
lab.torch_sees_cards = lambda: True
lab.need_stems = lambda mode: None
lab.engine_unload = lambda why: 0
lab.training_now = lambda: True
lab.CARD_LOOK_S = 0.2
cards_busy.H["training_now"] = lambda: True

RUNS = []
real_run = subprocess.run


def fake_run(cmd, *a, **kw):
    words = [str(c) for c in cmd] if isinstance(cmd, (list, tuple)) else [str(cmd)]
    job = next((w for w in words if w.endswith(("stems_job.py", "upscale_job.py"))), None)
    if not job:
        return real_run(cmd, *a, **kw)
    RUNS.append((words, dict(kw.get("env") or {})))
    out = Path(words[words.index(job) + 2])
    out.mkdir(parents=True, exist_ok=True)
    (out / "a.wav").write_bytes(b"RIFF")
    if job.endswith("stems_job.py"):
        r = {"models": ["fake"], "stems": [{"name": "vocals", "file": "a.wav", "title": "Vocals"}], "took": 1.0}
    else:
        r = {"input_sr": 44100, "cutoff_hz": 16000, "keep_low": True, "files": [{"file": "a.wav", "title": "A"}], "took": 1.0}
    return subprocess.CompletedProcess(cmd, 0, json.dumps(r) + "\n", "")


lab.subprocess.run = fake_run


def lines(since=0):
    return [l[1] for l in lab.ACT["lines"] if l[0] > since]


def poll(fn, until, secs=15, look=True):
    t0, r = time.time(), None
    while time.time() - t0 < secs:
        if look:
            lab.act_look()
        r = fn()
        if until(r):
            return r
        time.sleep(0.25)
    return r


# ---- 1. free_gpu: the same words as before, and who holds the cards after them; still a RuntimeError for every caller that caught it
try:
    lab.free_gpu(8000)
    e = None
except RuntimeError as x:
    e = x
check("free_gpu refuses busy cards with a CardsBusy, a RuntimeError", isinstance(e, cards_busy.CardsBusy), type(e))
check("  its words as before (the need, the verdict, Engine → GPUs) and the holder after them, by the training unit's name",
      str(e).startswith("no card can take this now (it needs 8000 MB): GPU0: free, 1500 MiB") and "Engine → GPUs says which card does what" in str(e)
      and "held by the training “FTW-test” on GPU0, GPU1, GPU2 (65.0 GB)" in str(e), e)
check("  its holders as data: one training on the three cards", e.holders == [{"kind": "training", "who": "FTW-test", "gpus": [0, 1, 2], "mb": 66608}], e.holders)

# ---- 2. the MIDI export by stems of 26.11.2026: refused, said failed, its offer with it, never «done», nothing filed into «Refined»
lab.muscriptor.binary = lambda kit: Path(sys.executable)
lab.muscriptor.pick = lambda kit, size="": "small"
lab.midi_export.kept = lambda *a, **k: None
lab._export_stems = lambda d: None
# HERESY 3019 (the review): the take's beats already known, so the refusal comes in its first second, before any look sees the export running
# (the look said only the end of a job seen running past 3 s or seen queued, and this one left no line at all)
lab.take_grid = lambda name: {}
filed = []
lab.refined_section = lambda name: filed.append(name)
n0 = lab.ACT["seq"]
r = poll(lambda: lab.midi_export_async("t1", "stems"), lambda r: r.get("status") in ("failed", "cancelled"), 25)
for _ in range(3):
    lab.act_look()
    time.sleep(0.2)
said = lines(n0)
check("the export ends failed (the page's poll gets it), not running for ever", r.get("status") == "failed", r)
check("  with the guard's words and the holder", "no card can take this now" in (r.get("error") or "") and "FTW-test" in (r.get("error") or ""), r.get("error"))
busy = r.get("busy") or {}
check("  and the offer: the stems' choices for the export (the processor, a wait), who holds the cards", busy.get("kind") == "midiexport" and
      [c["way"] for c in busy.get("choices") or []] == ["cpu", "wait"] and busy.get("holders", [{}])[0].get("who") == "FTW-test", busy)
check("the activity says the export FAILED, with its words", any("MIDI export (MuScriptor) · t1 · FAILED: no card can take this now" in l for l in said), said)
check("  and never «done»: not for the export, not for its stems", not any(l.endswith("· done") for l in said), said)
check("  nothing filed into «Refined» by a split that made nothing", not filed and not any("refined ·" in l for l in said), (filed, said))

# ---- 3. the Refiner's stems: refused with the offer; the processor's estimate unknown with no past run, from this machine's runs when there are
cards_busy._PACES.update(at=0.0, v={})
n0 = lab.ACT["seq"]
r = poll(lambda: lab.stems_async("t1", "four"), lambda r: r.get("status") == "failed", look=False)
cpu = ((r.get("busy") or {}).get("choices") or [{}])[0]
check("the stems refused: failed with the offer (kind stems)", r.get("status") == "failed" and r["busy"]["kind"] == "stems" and cpu.get("way") == "cpu", r)
lab.act_look()
lab.act_look()
check("  the activity says the Refiner's stems FAILED once, though no look saw them run (popped by their poller in the same second)",
      [l for l in lines(n0) if "stems (BS-Roformer, htdemucs) · t1 · FAILED: no card can take this now" in l].__len__() == 1, lines(n0))
check("  no run on the processor measured here: no estimate made up, only that a training runs", "seconds" not in cpu and cpu.get("behind") is True, cpu)
for nm, gpu, took in (("p1", 0, 1.4), ("p2", "processor", 14.0)):     # 2 s takes: a card at 0.7 s a second, the processor at 7
    d = take(nm)
    (d / "derived" / "stems-vocals").mkdir(parents=True, exist_ok=True)
    (d / "derived" / "stems-vocals" / "manifest.json").write_text(json.dumps({"kind": "stems", "mode": "vocals", "gpu": gpu, "took": took}), encoding="utf-8")
cards_busy._PACES.update(at=0.0, v={})
a = lab.cards_ask("stems", "t1", "vocals")
cpu = a["busy"]["choices"][0]
check("GET /cards/ask: busy, the processor 10× slower by this machine's own runs, the estimate a card's times that",
      cpu.get("slower") == 10.0 and cpu.get("runs") == 1 and cpu.get("seconds") == round(lab.act_expect("stems", "t1", {"mode": "vocals"}) * 10), cpu)
STATE["free"] = True
check("  and free when a card has room (nothing claimed by the ask)", lab.cards_ask("stems", "t1", "vocals").get("free") is True and not lab.CLAIMS, lab.CLAIMS)
STATE["free"] = False

# ---- 4. the processor chosen: the split runs there, behind the training (nice 19, 8 threads), its manifest says so
RUNS.clear()
r = poll(lambda: lab.stems_async("t1", "four", hw="cpu"), lambda r: not r.get("status"), look=False)
words, env = RUNS[-1] if RUNS else ([], {})
check("the processor chosen: a set made, its manifest «processor»", r.get("gpu") == "processor" and r.get("files"), r)
check("  no card seen, behind the training: nice 19, 8 threads", env.get("CUDA_VISIBLE_DEVICES") == "" and words[:3] == ["nice", "-n", "19"] and
      env.get("OMP_NUM_THREADS") == "8", (words[:3], env.get("CUDA_VISIBLE_DEVICES"), env.get("OMP_NUM_THREADS")))

# ---- 5. the upscale: refused with its offer; a wait for a card says why in the queue, and runs on the card when one frees
r = lab.upscale_async("t1", "subtle")
key = next(k for k in lab.jobs if k.startswith("upscale:t1:"))
n0 = lab.ACT["seq"]
job = poll(lambda: lab.jobs.get(key) or {}, lambda j: j.get("status") == "failed", look=False)
check("the upscale refused: failed with its offer (the processor, a wait)", job.get("busy", {}).get("kind") == "upscale" and
      [c["way"] for c in job["busy"]["choices"]] == ["cpu", "wait"], job)
lab.act_look()
lab.act_look()
check("  the activity says the upscale FAILED once, in the table still and never seen running", [l for l in lines(n0) if "upscale (UniverSR) · t1 · FAILED:" in l].__len__() == 1, lines(n0))
lab.jobs.pop(key, None)
n0 = lab.ACT["seq"]
r = lab.upscale_async("t1", "subtle", hw="wait")
key = next(k for k in lab.jobs if k.startswith("upscale:t1:") and lab.jobs[k].get("hw") == "wait")
job = poll(lambda: lab.jobs.get(key) or {}, lambda j: j.get("waiting"))
check("a wait for a card: in the queue, saying who holds the cards", job.get("status") == "queued" and "held by the training “FTW-test”" in job.get("waiting", ""), job)
lab.act_look()
check("  the activity says it waits for a card, and why", any("upscale (UniverSR) · t1 · waits for a card" in l for l in lines(n0)) and
      any("upscale (UniverSR) · t1 · no card can take this now" in l for l in lines(n0)), lines(n0))
RUNS.clear()
STATE["free"] = True
gone = poll(lambda: lab.jobs.get(key), lambda j: j is None, 15)
STATE["free"] = False
mans = sorted((TMP / "t1" / "derived").glob("upscale-*/manifest.json"))
m = json.loads(mans[-1].read_text(encoding="utf-8")) if mans else {}
check("  a card freed: it ran there by itself, on the card", gone is None and m.get("gpu") == 0 and RUNS and RUNS[-1][1].get("CUDA_VISIBLE_DEVICES") == "0", (gone, m))

# ---- 6. a MIDI export that waits for a card, stopped: its stems come off the queue, the export stopped, the activity says so
r = lab.midi_export_async("t1", "stems", again=True, hw="wait")
skey = "stems:t1:six"
sj = poll(lambda: lab.jobs.get(skey) or {}, lambda j: j.get("waiting"), 20)
check("the export's stems wait for a card (asked with the export's choice)", sj.get("status") == "queued" and sj.get("hw") == "wait", sj)
n0 = lab.ACT["seq"]
lab.midi_export_cancel("t1")
r = poll(lambda: lab.midi_export_async("t1", "stems"), lambda r: r.get("status") in ("failed", "cancelled"), 20)
for _ in range(3):
    lab.act_look()
    time.sleep(0.25)
check("  Stop: the export stopped, its stems off the queue", r.get("status") == "cancelled" and (lab.jobs.get(skey) or {}).get("status") in (None, "failed"), (r, lab.jobs.get(skey)))
check("  the activity says it stopped, not done", any("MIDI export (MuScriptor) · t1 · stopped" in l for l in lines(n0)) and
      not any(l.endswith("· done") for l in lines(n0)), lines(n0))

# ---- 7. three more kinds: Whisper goes to the processor saying why; a plugin's card step and the Artist's wait name the holder
env, device, why = lab.whisper_env()
check("Whisper: the processor, behind the training, saying who holds the cards", device == "cpu" and "behind the training" in why and "FTW-test" in why, why)
try:
    lab.free_gpu(6000, why="a plugin's step")
    e = None
except RuntimeError as x:
    e = x
check("a plugin's card step (free_gpu as it asks): refused with the holder's name", e is not None and "held by the training “FTW-test”" in str(e), e)
art = {"status": "queued"}
import threading  # noqa: E402


def art_wait():
    try:
        lab.wait_card(art, 9000, "artwork · t1")
    except lab.Cancelled:
        pass


t = threading.Thread(target=art_wait, daemon=True)
t.start()
poll(lambda: art, lambda j: j.get("waiting"), 5, look=False)
check("the Artist's wait for a card: its reason names the training", "FTW-test" in art.get("waiting", ""), art)
check("  and its offer for the page: the training as holder, a wait (Off the queue is the dialog's Cancel)", art.get("busy", {}).get("holders", [{}])[0].get("who") == "FTW-test" and
      [c["way"] for c in art["busy"]["choices"]] == ["wait"], art.get("busy"))
lab.jobs["artist:r9"] = art
row = next((x for x in lab.act_now() if x["key"] == "artist:r9"), {})
check("  the bar's activity carries it, so the page asks once", row.get("busy", {}).get("kind") == art["busy"]["kind"], row)
art["hw"] = "wait"
row = next((x for x in lab.act_now() if x["key"] == "artist:r9"), {})
check("  but not for a job the user chose to wait for", "busy" not in row, row)
lab.jobs.pop("artist:r9", None)
art["cancel"] = True
t.join(3)

# ---- 8. HERESY 3019 (the review): MuScriptor runs on the processor alone: queued, it waits its turn, never «a card»
n0 = lab.ACT["seq"]
lab.jobs["midi:t1:small"] = {"status": "queued", "started": time.time(), "kind": "midi"}
lab.act_look()
check("MuScriptor queued: «waits its turn», not «waits for a card»", any(l.endswith("sound to MIDI (MuScriptor) · t1 · waits its turn") for l in lines(n0)) and
      not any("MuScriptor) · t1 · waits for a card" in l for l in lines(n0)), lines(n0))
lab.jobs.pop("midi:t1:small", None)
lab.act_look()

# ---- 9. HERESY 3020 (the review): «Waits for a card» only while the stems wait: a card came, the export's record no longer says it
NOTES = TMP / "t1" / "derived" / "midi-fake"
NOTES.mkdir(parents=True, exist_ok=True)
(NOTES / "notes.json").write_text(json.dumps({"notes": []}), encoding="utf-8")
CALLS = {"n": 0}


def fake_midi(name, size, source="", only="", fresh=False):
    CALLS["n"] += 1
    if CALLS["n"] < 6:
        return {"status": "running", "progress": 0.5}
    return {"id": "midi-fake", "files": [{"path": "derived/midi-fake/x.mid"}, {"path": "derived/midi-fake/notes.json"}]}


real_midi = lab.midi_async
lab.midi_async = fake_midi
for m in (TMP / "t1" / "derived").glob("stems-six*"):
    import shutil  # noqa: E402
    shutil.rmtree(m, ignore_errors=True)
lab.jobs.pop("stems:t1:six", None)
r = lab.midi_export_async("t1", "stems", again=True, hw="wait")
ej = poll(lambda: lab.jobs.get("midiexport:t1") or {}, lambda j: j.get("waiting"), 20)
check("an export whose stems wait: its record says so", "held by the training" in (ej.get("waiting") or ""), ej)
STATE["free"] = True
ej = poll(lambda: dict(lab.jobs.get("midiexport:t1") or {}), lambda j: str(j.get("stage", "")).startswith("MuScriptor on"), 20)
STATE["free"] = False
check("  a card came: in MuScriptor's pass the record no longer says it waits for a card", str(ej.get("stage", "")).startswith("MuScriptor on") and
      "waiting" not in ej, ej)
poll(lambda: lab.jobs.get("midiexport:t1"), lambda j: j is None or j.get("status") in ("failed", "cancelled"), 20)
lab.midi_async = real_midi

# ---- 10. HERESY 3020 (the review): the ask says free for the engine only when its models leaving would make room
import urllib.request  # noqa: E402
ENGINE = {"busy": False, "loaded_bytes": 2 * 2 ** 30}


class _Answer:
    def __init__(self, body):
        self.body = json.dumps(body).encode()

    def read(self, *a):
        return self.body

    def __enter__(self):                       # HERESY 3469: the lab reads an answer in a with, as http.client's response is
        return self

    def __exit__(self, *a):
        return False


real_open = urllib.request.urlopen
urllib.request.urlopen = lambda url, *a, **k: _Answer(ENGINE)
cards_busy.gpu_apps = lambda: [(101, 0, 22000), (102, 1, 22650), (201, 2, 6000)]
cards_busy.unit_of = lambda pid: "ruach-studio" if pid == 201 else "ruach-train-FTW-test"
a = lab.cards_ask("upscale", "t1", "subtle")
check("the engine holds 6 GB of GPU2 beside the training: its leaving makes no room for 11 GB: busy, not «free»", "busy" in a and not a.get("free"), a)
cards_busy.gpu_apps = lambda: [(101, 0, 22000), (102, 1, 22650), (201, 2, 12000)]
check("  12 GB of it there, the engine idle: free (its models make room when the job asks)", lab.cards_ask("upscale", "t1", "subtle") == {"free": True, "engine": True})
ENGINE["busy"] = True
check("  the engine rendering: busy (it cannot let its models go)", "busy" in lab.cards_ask("upscale", "t1", "subtle"))
ENGINE["busy"] = False
cards_busy.gpu_apps = lambda: [(101, 0, 22000), (102, 1, 22650), (201, 2, 12000), (103, 2, 3000)]
check("  a training beside the engine on that card: busy", "busy" in lab.cards_ask("upscale", "t1", "subtle"))
urllib.request.urlopen = real_open
cards_busy.gpu_apps = lambda: [] if STATE["free"] else [(101, 0, 22000), (102, 1, 22650), (103, 2, 21958)]
cards_busy.unit_of = lambda pid: "ruach-train-FTW-test"

# ---- 11. HERESY 3020 (the review): the Videographer's SeedVR2 and H3: the holders said and a wait offered; the wait a job of the queue
b = lab.video_busy("video-upscale", "t1", 21000, "no card free for SeedVR2 now: it needs about 21 GB of one card")
check("SeedVR2 with no card: its words name the training, its offer a wait (no processor, no Arc)", "held by the training “FTW-test”" in b["error"] and
      b["busy"]["kind"] == "video-upscale" and [c["way"] for c in b["busy"]["choices"]] == ["wait"], b)
# HERESY 3464 (the audit): nvidia-smi failing is no busy card: more_gpus gives none, and the refusal says why
real_snap = lab.gpu_guard.snapshot
def _no_smi():
    raise RuntimeError("nvidia-smi failed: NVML driver/library version mismatch")
lab.gpu_guard.snapshot = _no_smi
none = lab.more_gpus(21000, most=3)
b2 = lab.video_busy("video-upscale", "t1", 21000, "no card free for SeedVR2 now: it needs about 21 GB of one card")
lab.gpu_guard.snapshot = real_snap
check("  3464: the cards unread: none given, the refusal names nvidia-smi's words", none == [] and "the cards could not be read" in b2["error"] and
      "version mismatch" in b2["error"], b2)
lab.more_gpus(1, most=1)
check("  3464: read again, the reason is gone", lab.CARDS_UNREAD == "", lab.CARDS_UNREAD)
lab.CLAIMS.clear()
started = []
n0 = lab.ACT["seq"]
w = lab.video_wait("t1", "SeedVR2", 21000, lambda: [0] if STATE["free"] else [], lambda cards: started.append(cards))
vkey = "video:t1:SeedVR2"
vj = poll(lambda: lab.jobs.get(vkey) or {}, lambda j: j.get("waiting"))
check("  a wait chosen: in the queue, saying who holds the cards", vj.get("status") == "queued" and "FTW-test" in vj.get("waiting", ""), vj)
lab.act_look()
check("  the bar says it waits for a card", any("the Videographer (animatic, clip) · t1 · waits for a card" in l for l in lines(n0)), lines(n0))
STATE["free"] = True
gone = poll(lambda: lab.jobs.get(vkey), lambda j: j is None, 10)
STATE["free"] = False
lab.act_look()
check("  a card freed: the room's own start ran on it, the wait left the queue, no «done» said for a wait", gone is None and started == [[0]] and
      not any(l.endswith("· done") for l in lines(n0)), (started, lines(n0)))
w = lab.video_wait("t1", "MiniMax H3", 17000, lambda: [], lambda cards: started.append(cards))
poll(lambda: lab.jobs.get("video:t1:MiniMax H3") or {}, lambda j: j.get("waiting"))
lab.job_cancel("video:t1:MiniMax H3")
gone = poll(lambda: lab.jobs.get("video:t1:MiniMax H3"), lambda j: j is None, 10)
check("  its Stop (off the queue) ends it, nothing started", gone is None and started == [[0]], started)

# ---- 12. HERESY 3020 (the review): a plugin's card step and the Refiner's chain: refused with the offer, or waiting for a card as chosen
PL = TMP / "plugins" / "gpuplug"
PL.mkdir(parents=True)
(PL / "g.py").write_text("print('{}')", encoding="utf-8")
(PL / "plugin.json").write_text(json.dumps({"id": "gpuplug", "steps": [{"id": "a", "script": "g.py", "gpu": True, "need_mb": 6000}]}), encoding="utf-8")
lab.PLUGINS = TMP / "plugins"
r = lab.plugin_async("t1", "gpuplug", "a")
pk = "plugin:t1:" + r["id"]
pj = poll(lambda: lab.jobs.get(pk) or {}, lambda j: j.get("status") == "failed", look=False)
check("a plugin's card step refused: failed with the holder and a wait offered", "FTW-test" in (pj.get("error") or "") and
      pj.get("busy", {}).get("kind") == "plugin" and [c["way"] for c in pj["busy"]["choices"]] == ["wait"], pj)
lab.jobs.pop(pk, None)
r = lab.plugin_async("t1", "gpuplug", "a", hw="wait")
pk = "plugin:t1:" + r["id"]
pj = poll(lambda: lab.jobs.get(pk) or {}, lambda j: j.get("waiting"), look=False)
check("  a wait chosen: in the queue for a card, saying why", pj.get("status") == "queued" and "FTW-test" in pj.get("waiting", ""), pj)
lab.job_cancel(pk)
lab.jobs.pop(pk, None)
lab.CHAINS.pop("t1", None)
lab.jobs.pop("stems:t1:eight", None)
c = lab.chain_async("t1", {"debuzz": False, "stems": True, "stems_mode": "eight"})
cj = poll(lambda: lab.CHAINS.get("t1") or {}, lambda j: j.get("status") == "failed", 15, look=False)
check("the chain's stems refused: the chain failed, the stems' offer on it for the page's dialog", (cj.get("busy") or {}).get("kind") == "stems" and
      [x["way"] for x in cj["busy"]["choices"]] == ["cpu", "wait"], cj)

print("FAILED: " + ", ".join(bad) if bad else "all passed")
sys.exit(1 if bad else 0)
