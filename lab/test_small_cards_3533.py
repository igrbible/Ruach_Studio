"""HERESY 3533, 3534, 3537: a card too small told apart from a busy one, no NVIDIA card told apart from both, the 256 chain offered only where it can run.
The guard's snapshot is faked for cards of 24, 12, 8 and 6 GB and for a computer with none; no card is touched, no model runs.
    python3 lab/test_small_cards_3533.py"""
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
import wave
from http.server import ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
os.environ.setdefault("CUDA_VISIBLE_DEVICES", "")
spec = importlib.util.spec_from_file_location("lab_under_test", HERE / "lab.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)
import card_needs  # noqa: E402
import cards_busy  # noqa: E402
import gpu_guard  # noqa: E402
import winx  # noqa: E402

bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:500] + ")"))
    if not ok:
        bad.append(what)


TMP = Path(tempfile.mkdtemp(prefix="small-3533-"))
lab.OUTPUTS, lab.ACT_FILE, lab.CACHE = TMP, TMP / "act.jsonl", TMP / "cache"
cards_busy.H["outputs"] = TMP
d = TMP / "t1"
(d / "derived").mkdir(parents=True)
(d / "request.json").write_text("{}", encoding="utf-8")
with wave.open(str(d / "audio.wav"), "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(8000); w.writeframes(b"\0\0" * 16000)

REAL_SNAP = gpu_guard.snapshot
CARD = {"mb": 8192, "free": None, "limit": None, "err": None}


def snap(root=None):
    if CARD["err"]:
        raise RuntimeError(CARD["err"])
    t = CARD["mb"]
    free = t - 300 if CARD["free"] is None else CARD["free"]
    lim = CARD["limit"]
    return [{"index": 0, "total_mb": t, "free_mb": free, "limit_mb": lim, "room_mb": max(0, free - (t - lim)) if lim else free, "share": free / t, "foreign": [], "ok": True, "why": ""}]


gpu_guard.snapshot = snap
gpu_guard.YIELDERS.clear()
cards_busy.gpu_apps = lambda: []
lab.gpu_roles.load = lambda kit, gpus=None: {"jobs": [0]}
lab.training.gpus = lambda *a, **k: {"error": CARD["err"]} if CARD["err"] else [{"index": 0, "name": "X", "total_mb": CARD["mb"], "free_mb": CARD["mb"]}]
lab.torch_sees_cards = lambda: True
lab.need_stems = lambda *a: None
UNLOADS = []
lab.engine_unload = lambda why: UNLOADS.append(why) or 0
lab.training_now = lambda: False
cards_busy.H["training_now"] = lambda: False
lab.CARD_LOOK_S = 0.05
RUNS, FAIL = [], {"err": ""}
real_run = subprocess.run


def fake_run(cmd, *a, **kw):
    words = [str(c) for c in cmd] if isinstance(cmd, (list, tuple)) else [str(cmd)]
    job = next((w for w in words if w.endswith(("stems_job.py", "upscale_job.py"))), None)
    if not job:
        return real_run(cmd, *a, **kw)
    env = dict(kw.get("env") or {})
    RUNS.append((words, env))
    if FAIL["err"] and env.get("CUDA_VISIBLE_DEVICES"):
        return subprocess.CompletedProcess(cmd, 1, "", FAIL["err"])
    out = Path(words[words.index(job) + 2])
    out.mkdir(parents=True, exist_ok=True)
    (out / "a.wav").write_bytes(b"RIFF")
    r = {"models": ["fake"], "stems": [{"name": "vocals", "file": "a.wav", "title": "Vocals"}], "took": 1.0} if job.endswith("stems_job.py") else \
        {"input_sr": 44100, "cutoff_hz": 16000, "keep_low": True, "files": [{"file": "a.wav", "title": "A"}], "took": 1.0}
    return subprocess.CompletedProcess(cmd, 0, json.dumps(r) + "\n", "")


lab.subprocess.run = fake_run


def until(fn, ok, secs=15):
    t0, r = time.time(), None
    while time.time() - t0 < secs:
        r = fn()
        if ok(r):
            return r
        time.sleep(0.1)
    return r


def split(mode, hw=""):
    import shutil
    shutil.rmtree(d / "derived" / ("stems-" + mode), ignore_errors=True)
    lab.CLAIMS.clear()
    RUNS.clear()
    return until(lambda: lab.stems_async("t1", mode, hw=hw), lambda r: r.get("status") in (None, "failed"))


# ---- the numbers: a stage each, measured or marked
rows = card_needs.rows()
check("every need is measured with its peak, or a documented number, and says whose it is", all(r.get("how") and (r.get("peak_mb") if r.get("measured") else r.get("need_mb"))
      for r in rows.values()), rows)
check("every stage a split can read has its row", all(card_needs.need(k) for m in ("vocals", "four", "six", "eight") for e in
      ({}, {"voice": "leapxe", "band": "6s", "lead": "aufr33", "drums": "kit"}) for k in card_needs.stages(m, e)))
# from here on the numbers are this test's own (the file's change when a stage is measured): two pieces of the upscale, one tile of the chain
fixed = {"stems.voice.ep317": 3244, "stems.voice.leapxe": 4692}
asked = {"stems.htdemucs_ft": 7168, "stems.band.6s": 7168, "upscale.20": 11000, "upscale.5": 3900, "decode256.750": 6000}
FIX = TMP / "needs.json"
FIX.write_text(json.dumps({"rows": {k: {"peak_mb": fixed[k], "measured": True, "how": "t"} if k in fixed else {"need_mb": asked.get(k, 8000), "measured": False, "how": "t"}
                                    for k in [*(k for k in rows if k.startswith("stems.")), "upscale.20", "upscale.5", "decode256.750"]}}), encoding="utf-8")
card_needs.FILE = FIX
check("a need written beside a measured peak is the one asked (a stage that passed held down to less)", (FIX.write_text(FIX.read_text().replace('"peak_mb": 4692', '"peak_mb": 4692, "need_mb": 5200')) and
      card_needs.stems("vocals", {"voice": "leapxe"})) == 5200)
check("a need is a tenth over its peak and 256 MB", card_needs.margin(3244) == 3900 and card_needs.stems("vocals") == 3900, card_needs.stems("vocals"))
check("the largest piece the card can hold, as before from 12 GB; shorter ones under it; the whole where the cards are unread",
      [card_needs.upscale(m) for m in (24064, 11776, 0)] == [(11000, 20)] * 3 and card_needs.upscale(7680)[0] <= 7680 and card_needs.upscale(5632)[0] <= 5632)
check("a piece never measured is never chosen", all(card_needs.need(f"upscale.{s}") for s in [card_needs.upscale(r)[1] for r in (24064, 7680, 5632, 1000)]))

# ---- 8 GB, empty: the voice split runs there (it was refused for ever), the upscale in pieces of its size
CARD.update(mb=8192)
r = split("vocals")
check("8 GB: the voice split runs on the card", r.get("gpu") == 0 and RUNS[-1][1].get("CUDA_VISIBLE_DEVICES") == "0", r)
r = lab.upscale_async("t1", "subtle")
key = "upscale:t1:" + r["id"]
until(lambda: lab.jobs.get(key), lambda j: j is None or j.get("status") == "failed")
check("8 GB: the upscale runs on the card, its pieces shorter", lab.jobs.get(key) is None and RUNS[-1][1].get("CUDA_VISIBLE_DEVICES") == "0" and
      RUNS[-1][1].get("UPSCALE_CHUNK_S") == str(card_needs.upscale(7680)[1]), (lab.jobs.get(key), RUNS[-1][1].get("UPSCALE_CHUNK_S")))
CARD.update(mb=24576)
r = lab.upscale_async("t1", "normal")
key = "upscale:t1:" + r["id"]
until(lambda: lab.jobs.get(key), lambda j: j is None or j.get("status") == "failed")
check("24 GB: the upscale as it always was, no length said", lab.jobs.get(key) is None and "UPSCALE_CHUNK_S" not in RUNS[-1][1], RUNS[-1][1].get("UPSCALE_CHUNK_S"))

# ---- a job refused before its first answer is out: said in that answer and let go, or the processor chosen next was answered with the old refusal
was_spawn, lab._spawn = lab._spawn, lambda fn, *a: fn()
CARD.update(mb=6144)
r1 = lab.stems_async("t1", "eight")
left = [k for k in lab.jobs if k.startswith("stems:")]
lab._spawn = was_spawn
r2 = split("eight", "cpu")
check("refused in no time: the first answer says it, and the choice after it is a new job, on the processor", r1.get("status") == "failed" and r1.get("busy", {}).get("small") and not left
      and r2.get("status") is None and RUNS and RUNS[-1][1].get("CUDA_VISIBLE_DEVICES") == "", (r1, left, r2))
CARD.update(mb=24576)

# ---- too small: said so, at once, with no wait among the choices, the engine's models left alone
CARD.update(mb=6144)
for hw in ("", "wait"):
    UNLOADS.clear()
    t0 = time.time()
    r = split("eight", hw)
    b = r.get("busy") or {}
    check(f"6 GB, eight stems{' (a wait asked)' if hw else ''}: refused within seconds, «too small», never «busy» nor «no card can take this now»", r.get("status") == "failed" and
          "too small" in r["error"] and "now" not in r["error"] and time.time() - t0 < 5 if not hw else r.get("status") == "failed" and "no card here can take this" in r["error"], r)
    check("  its offer: the processor and no wait, the card's size beside the need", [c["way"] for c in b.get("choices", [])] == ["cpu"] and b.get("small", {}).get("card") == 5632
          and b.get("need") == 8000, b)
    check("  the idle engine keeps its models: no unloading makes the card larger", not UNLOADS, UNLOADS)
a = lab.cards_ask("stems", "t1", "eight")
check("GET /cards/ask says small too, by the mode asked", a.get("busy", {}).get("small") and lab.cards_ask("stems", "t1", "vocals").get("free") is True, a)
r = split("eight", "cpu")
check("  and the processor chosen: made there", r.get("gpu") == "processor", r)
CARD.update(mb=24576, limit=6000)
r = split("eight")
check("a VRAM limit is a ceiling as well, and is named", r.get("status") == "failed" and "under its limit" in r["error"] and r["busy"]["small"]["limited"] is True, r)
CARD.update(limit=None, free=1500)
r = split("vocals")
check("a large card with no room now is still «busy», with a wait", r.get("status") == "failed" and "no card can take this now" in r["error"] and "small" not in r["busy"] and
      [c["way"] for c in r["busy"]["choices"]] == ["cpu", "wait"], r)
CARD.update(free=None)

# ---- the need was wrong for this song: the card's memory ran out: words and the processor, not a traceback's last line
FAIL["err"] = "Traceback…\ntorch.OutOfMemoryError: CUDA out of memory. Tried to allocate 1.34 GiB. GPU 0 has…"
r = split("vocals")
check("the card's memory ran out in the job: said in words, the processor offered", r.get("status") == "failed" and "ran out of memory" in r["error"] and r["busy"].get("ranout") is True and
      [c["way"] for c in r["busy"]["choices"]] == ["cpu"], r)
FAIL["err"] = ""

# ---- no NVIDIA card: the model jobs go to the processor; what cannot is refused at once, saying what does work
for err in (winx.NO_NVSMI, winx.NO_CARDS):
    CARD["err"] = err
    r = split("vocals")
    check(f"no card («{err[:32]}…»): the split on the processor", r.get("gpu") == "processor", r)
    job, t0 = {"status": "queued"}, time.time()
    try:
        lab.wait_card(job, 9000, "the Artist · r1")
        e = None
    except RuntimeError as x:
        e = x
    check("  a job that wants a card does not wait for one: it waited three hours", isinstance(e, cards_busy.NoCard) and time.time() - t0 < 2 and "waiting" not in job, (e, job))
    why = lab.art_refusal("qwen2512-q4")
    check("  the Artist refuses at once and names what works here", why.startswith("The Artist runs on an NVIDIA card only, and this computer has none") and "What works here: songs" in why, why)
CARD["err"] = "nvidia-smi did not answer: Failed to initialize NVML: Driver/library version mismatch"
job, t0 = {"status": "queued"}, time.time()
try:
    lab.wait_card(job, 9000, "the Artist · r1")
    e = None
except RuntimeError as x:
    e = x
check("a driver that does not answer: said after a minute of looks, not after three hours; it is not «no card»", e is not None and "could not be read 6 times" in str(e) and not isinstance(e, cards_busy.NoCard), e)
CARD["err"] = None

srv = ThreadingHTTPServer(("127.0.0.1", 0), lab.Handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()


def ask(path, body=None):
    req = urllib.request.Request(f"http://127.0.0.1:{srv.server_address[1]}{path}", None if body is None else json.dumps(body).encode(), {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


lab.h3_shots.not_here = lambda kit: "MiniMax H3 is not here: x (Engine → Models and LoRAs fetches them)"     # HERESY 3551: as on a computer with no card, where nobody
lab.upscale_shots.not_here = lambda kit, model="7b": "SeedVR2 is not here: x (Engine → Models and LoRAs fetches them)"   # fetched them: the card is spoken of first
lab.h3_shots.has_worker = lambda *a: False
ROOMS = (("/artist/draw", {"prompt": "a cat", "painter": "qwen2512-q4"}), ("/artist/upscale", {"id": "r", "file": "a.png"}), ("/video/shoot", {"name": "t1", "shots": [0]}),
         ("/video/upscale", {"name": "t1", "shots": [0]}), ("/video/frames", {"name": "t1", "shots": [0]}), ("/video/night", {"name": "t1", "shoot": {"mode": "draft"}}),
         ("/plugin/run", {"name": "t1", "plugin": "ruach", "step": "vupscale", "source": "derived/x"}))
CARD["err"] = winx.NO_NVSMI
for path, body in ROOMS:
    t0 = time.time()
    st, r = ask(path, body)
    check(f"no card: POST {path} is refused at once with the plain sentence, no 500 and nothing queued", st == 400 and "runs on an NVIDIA card only" in r.get("error", "") and
          "What works here" in r["error"] and time.time() - t0 < 5 and not lab.jobs, (st, r, dict(lab.jobs)))
lab.h3_shots.not_here = lambda kit: ""
lab.upscale_shots.not_here = lambda kit, model="7b": ""
CARD.update(err=None, mb=8192)
for path, body in ROOMS[2:4]:
    st, r = ask(path, body)
    check(f"8 GB: POST {path}: too small, a dialog with no wait, not «no card free now»", st == 409 and "too small" in r.get("error", "") and r["busy"]["choices"] == [] and r["busy"]["small"]["card"] == 7680, (st, r))

# ---- the 256 chain: offered where a card can run it
lab.gpus_state = lambda *a, **k: {"cards": {"error": "x"} if CARD["err"] else [{"index": 0}]}
lab.VAE256_DIR = TMP / "vae256"
lab.VAE256_DIR.mkdir()
for f in lab.VAE256_FILES.values():
    (lab.VAE256_DIR / f).write_bytes(b"x")
lab._TORCH_HERE.update(v=True)
for mb, err, want in ((24576, None, (True, "")), (8192, None, (True, "")), (4096, None, (False, "small")), (0, winx.NO_NVSMI, (False, "none"))):
    CARD.update(mb=mb, err=err)
    v = lab.vae256_status()
    check(f"the chain with {str(mb) + ' MB' if mb else 'no card'}: {'the decoder' if want[0] else 'not offered: ' + want[1]}", (v["cuda"], v["why"], v["ok"]) == (*want, True), v)
CARD.update(mb=6144)
v = lab.vae256_status()
check("  6 GB: offered only when a piece that fits is measured (it was offered and could never run)", v["cuda"] is (card_needs.decode256(5632)[0] <= 5632) and v["need"] == card_needs.decode256(5632)[0], v)
CARD.update(mb=24576, err=None)
lab.torch_sees_cards = lambda: False
v = lab.vae256_status()
check("  a card with the processor's PyTorch (an old one): not the Studio's decoder there, still there by hand", v["cuda"] is False and v["why"] == "cpu" and v["ok"], v)
lab.torch_sees_cards = lambda: True
lab._TORCH_HERE.update(v=False, at=time.time())
v = lab.vae256_status()
check("no PyTorch (the AppImage): the chain is not offered at all", v["ok"] is False and v["cuda"] is False and v["why"] == "torch", v)
st, r = ask("/decode256?name=t1")
check("  and asked for all the same: 404 with the reason, no job that fails later", st == 404 and "PyTorch" in r.get("error", "") and not lab.jobs, (st, r))
lab.LAB_PY = Path(sys.executable)
lab._TORCH_HERE.update(v=None)
check("  whether it is here is asked of the lab's own Python", lab.torch_here() is bool(importlib.util.find_spec("torch")), lab._TORCH_HERE)

# ---- nvidia-smi that answers «No devices were found» (a card taken out, its driver left)
gpu_guard.snapshot = REAL_SNAP
for rc, out, err in ((6, "No devices were found\n", ""), (0, "No devices were found\n", "")):
    gpu_guard.subprocess.run = lambda cmd, **k: subprocess.CompletedProcess(cmd, rc, out, err)
    try:
        gpu_guard.snapshot()
        e = None
    except RuntimeError as x:
        e = x
    check(f"nvidia-smi with no card listed (exit {rc}): «no card», not a traceback nor «did not answer»", e is not None and winx.no_card(e), e)
print("all passed" if not bad else f"{len(bad)} FAILED")
sys.stdout.flush()
os._exit(1 if bad else 0)
