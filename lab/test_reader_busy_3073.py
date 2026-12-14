"""HERESY 3073: the Reader's busy dialog offers the Reader's other tiers that can take a run now, without a card. A run waiting for a named card, or on
Auto through the lab's wait_card, carries an offer: who holds the cards, the processor where its engine reads there and the memory holds a tier, the
Intel card where it reads there (its Arc tier, the Studio's card said), a wait; each with this machine's own measure (its past readings of the same
engine, in the same quant, with the same ear: the median seconds a character times this text) or none when nothing was measured, never a guess.
POST /reader/place moves the waiting run there: its tier picked again for the new place; the processor's run reads through the real worker with a
made-up engine and lands, its run saying where it read and that it was moved. Auto with no room (no job card, too little memory for the processor)
waits with the offer instead of failing at once. Refusals: a way not offered, a run no longer waiting, a key that is not a reading.
    python3 lab/test_reader_busy_3073.py"""
import importlib.util
import json
import os
import sys
import tempfile
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
os.environ.setdefault("CUDA_VISIBLE_DEVICES", "")
import collection  # noqa: E402
import cards_busy  # noqa: E402
import reader as r  # noqa: E402

bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:500] + ")"))
    if not ok:
        bad.append(what)


def until(fn, s=20.0):
    t0 = time.time()
    while time.time() - t0 < s:
        v = fn()
        if v:
            return v
        time.sleep(0.05)
    return None


class Busy(RuntimeError):
    """free_gpu's refusal as the lab's CardsBusy gives it: its words, who holds the cards"""
    def __init__(self, need):
        super().__init__(f"no card can take this now (it needs {need} MB) · held by the training “FTW-test”")
        self.need, self.holders = need, HELD


class Cancelled(Exception):
    pass


class Turn:
    def __init__(self, job):
        self.job = job

    def __enter__(self):
        self.job["status"] = "running"
        return self

    def __exit__(self, *a):
        return False


HELD = [{"kind": "training", "who": "FTW-test", "gpus": [0, 1, 2], "mb": 67112}]
ROOM = {"free": False}


def free_gpu(need, why="", only=None, claim=True, unload=True, held=None, role="jobs"):
    if not ROOM["free"]:
        raise Busy(need)
    return (only if only is not None else 0), 24000


class Table(dict):
    """HERESY 3357: the lab's job table, watched: what a reading's run.json said on disk the moment its job left the table (its fix's
    job aside). Whoever sees a job gone reads its run: it must say there how it ended, never «running»."""
    left = {}

    def pop(self, key, *a):
        if str(key).startswith("reader:") and "~" not in str(key):
            try:
                with open(r.runs_home() / str(key)[7:] / "run.json", encoding="utf-8") as f:
                    Table.left[key] = json.load(f).get("status")
            except (OSError, ValueError) as e:
                Table.left[key] = repr(e)[:80]
        return super().pop(key, *a)


with tempfile.TemporaryDirectory() as tmp:
    kit = Path(tmp)
    outputs, cfg = kit / "outputs", kit / "user"
    outputs.mkdir()
    jobs, lock, said = Table(), threading.Lock(), []
    STATE = {"cards": [{"index": 0, "name": "RTX 3090"}, {"index": 1, "name": "RTX 3090"}], "roles": {"jobs": [0, 1]},
             "arc": [{"index": 100, "name": "Intel Arc Pro B50"}], "studio_now": 100}
    r.setup(kit=kit, jobs=jobs, lock=lock, wait_card=None, turn=Turn, free_gpu=free_gpu, say=said.append, outputs=outputs, config_dir=lambda: cfg,
            collection=collection, slug=lambda s: "-".join(s.lower().split())[:40] or "x", gpus_state=lambda: STATE,
            studio_now=lambda: 100, engine_url="http://127.0.0.1:9", unload_engine=lambda why: 0, cancelled=Cancelled)
    r.PLACE_LOOK_S = 0.05
    ram = {"gb": 200.0}
    r._ram_gb = lambda: ram["gb"]
    for t in ("d/q8.gguf", "d/q4.gguf"):
        r.paths.narrator_file(t, kit).parent.mkdir(parents=True, exist_ok=True)
        r.paths.narrator_file(t, kit).write_bytes(b"gguf")
    tiers = r._tiers_of([{"id": "q8", "quant": "Q8_0", "device": "cuda", "model": "d/q8.gguf", "need_mb": 20000, "ram_gb": 20, "rtf": 1.4},
                         {"id": "arc-q4", "quant": "Q4_K", "device": "xpu", "model": "d/q4.gguf", "need_mb": 9000, "ram_gb": 24, "rtf": 2.2, "named": False},
                         {"id": "cpu", "quant": "Q8_0", "device": "cpu", "model": "d/q8.gguf", "ram_gb": 44, "rtf": 7.0},
                         {"id": "cpu-q4", "quant": "Q4_K", "device": "cpu", "model": "d/q4.gguf", "ram_gb": 28, "rtf": 7.8, "grade": "green"}])
    assert all(t["ready"] for t in tiers), tiers
    d3 = {"id": "d3", "label": "Drama · test", "devices": ["cuda", "xpu", "cpu"], "ready": {"cuda": True, "xpu": True, "cpu": True}, "missing": [],
          "need_mb": 12000, "tiers": tiers, "tier_auto": {"auto-quality": ["q8"], "auto-speed": ["q8"]}}   # the review: Auto tries its card tier, as Drama 3's manifest has it
    hg = {"id": "hg", "label": "Other · test", "devices": ["cuda", "cpu"], "ready": {"cuda": True, "cpu": True}, "missing": [], "need_mb": 16000, "tiers": []}

    # this machine's past readings: d3 on the processor in Q8_0 (heard), on a card, on the Intel card in Q4_K; hg on the processor; one unheard
    def past(rid, eng, where, quant, chars, read_s, hear=True, status="done", load_s=None):
        d = r.runs_home() / rid
        d.mkdir(parents=True, exist_ok=True)
        json.dump(dict({"id": rid, "status": status, "engine": eng, "where": where, "tier": {"quant": quant} if quant else None, "read_s": read_s, "hear": hear,
                        "pieces": [{"plain": "x" * (chars // 2)}, {"plain": "y" * (chars - chars // 2)}]}, **({"load_s": load_s} if load_s else {})),
                  open(d / "run.json", "w"))
    past("20261101-100000-aa01", "d3", "the processor", "Q8_0", 1000, 600.0)
    past("20261101-100000-aa02", "d3", "the processor", "Q8_0", 500, 350.0)
    past("20261101-100000-aa03", "d3", "GPU 1", "Q8_0", 1000, 100.0)
    past("20261101-100000-aa04", "d3", "the Intel card", "Q4_K", 1000, 300.0)
    past("20261101-100000-aa05", "d3", "the Intel card", "Q4_K", 2000, 600.0)
    past("20261101-100000-aa06", "d3", "the Intel card", "Q4_K", 1000, 900.0, status="failed")   # not a measure: it did not end
    past("20261101-100000-aa07", "hg", "the processor", "", 300, 120.0)
    past("20261101-100000-aa08", "d3", "the processor", "Q8_0", 1000, 200.0, hear=False)       # unheard: not the measure of a heard run

    run = {"id": "20261127-030000-bb01", "card": 0, "tier_ask": "q8", "hear": True}
    job = {"status": "queued"}
    o = r.busy_offer(run, job, d3, 20000, HELD, 2000)
    ways = [c["way"] for c in o["choices"]]
    check("a run waiting for GPU 0: the offer names the processor, the Intel card and a wait, who holds the cards, where the choice goes",
          ways == ["cpu", "arc", "wait"] and o["kind"] == "reader" and o["holders"] == HELD and o["move"] == "/reader/place" and o["need"] == 20000, o)
    cpu, arc = o["choices"][0], o["choices"][1]
    check("  the processor: its largest quant the memory holds (Q8_0), about 0.65 s a character from this machine's two heard readings there: 1300 s and its load (the review: the tier's 60 s, none measured): 1360 s, 6.5× a card in Q8_0",
          cpu.get("quant") == "Q8_0" and cpu.get("seconds") == 1360 and cpu.get("load_s") == 60 and cpu.get("runs") == 2 and cpu.get("slower") == 6.5 and
          "behind" not in cpu, cpu)
    check("  the Intel card: its own tier (Q4_K, quality first though Q8_0 was named for the card), the Studio's card said, 0.3 s a character and its load: 660 s; no «slower» (the review: no card reading in Q4_K here, never another quant's)",
          arc.get("card") == 100 and arc.get("studio") is True and arc.get("quant") == "Q4_K" and arc.get("seconds") == 660 and arc.get("runs") == 2 and
          "slower" not in arc, arc)
    o2 = r.busy_offer(dict(run, hear=False), job, d3, 20000, HELD, 2000)
    check("  a run without the ear: the one unheard reading on the processor is its measure; the Intel card unmeasured that way: said with no time, never a guess",
          o2["choices"][0].get("seconds") == 460 and o2["choices"][0].get("runs") == 1 and "slower" not in o2["choices"][0] and
          "seconds" not in o2["choices"][1] and o2["choices"][1]["way"] == "arc", o2["choices"])
    ram["gb"] = 22.0
    o3 = r.busy_offer(run, job, d3, 20000, HELD, 2000)
    check("  22 GB of memory free: neither the processor (28 GB its least) nor the Intel card's banks (24 GB): only the wait",
          [c["way"] for c in o3["choices"]] == ["wait"], o3["choices"])
    ram["gb"] = 30.0
    o4 = r.busy_offer(run, job, d3, 20000, HELD, 2000)
    check("  30 GB: the processor in Q4_K (unmeasured in that quant here: no time said), the Intel card",
          [c["way"] for c in o4["choices"]] == ["cpu", "arc", "wait"] and o4["choices"][0]["quant"] == "Q4_K" and "seconds" not in o4["choices"][0], o4["choices"])
    ram["gb"] = 200.0
    oh = r.busy_offer({"id": "x", "card": "auto", "hear": True}, {"status": "queued"}, hg, 16000, HELD, 600)
    check("an engine that reads on a card and the processor alone: the processor (240 s from its one reading there), a wait; no Intel card",
          [c["way"] for c in oh["choices"]] == ["cpu", "wait"] and oh["choices"][0].get("seconds") == 240 and oh["choices"][0].get("runs") == 1, oh["choices"])
    STATE["arc"] = []
    o5 = r.busy_offer(run, job, d3, 20000, HELD, 2000)
    check("  no Intel card on this machine: none offered", [c["way"] for c in o5["choices"]] == ["cpu", "wait"], o5["choices"])
    STATE["arc"] = [{"index": 100, "name": "Intel Arc Pro B50"}]
    o6 = r.busy_offer(run, job, dict(d3, missing=[{"id": "model", "say": "x"}]), 20000, HELD, 2000)
    check("  an engine still missing a part here: nothing but the wait", [c["way"] for c in o6["choices"]] == ["wait"], o6["choices"])
    # HERESY 3073 (the review): a load measured by the runs since the review is the load said, before the manifest's
    past("20261101-100000-aa09", "d3", "the processor", "Q8_0", 1000, 650.0, load_s=95.0)
    past("20261101-100000-aa10", "d3", "the processor", "Q8_0", 1000, 650.0, load_s=85.0)
    r._PACES["at"] = 0.0
    o7 = r.busy_offer(run, job, d3, 20000, HELD, 2000)
    check("  (the review) the load as this machine measured it (90 s, the median of two runs that kept it): 0.65 s a character from four readings, 1390 s",
          o7["choices"][0].get("seconds") == 1390 and o7["choices"][0].get("load_s") == 90 and o7["choices"][0].get("runs") == 4, o7["choices"][0])
    import shutil as _sh
    for x in ("aa09", "aa10"):
        _sh.rmtree(r.runs_home() / ("20261101-100000-" + x))
    r._PACES["at"] = 0.0

    # the tier picked again where it was moved: Q8_0 named for the card becomes the Intel card's own, the processor's largest that fits
    check("the tier where the dialog moved it: the Intel card's own (Q4_K), the processor's Q8_0; the form's card while not moved (Q8_0 on the card)",
          r._tier_for(run, d3, {"place": 100})["quant"] == "Q4_K" and r._tier_for(run, d3, {"place": "cpu"})["id"] == "cpu" and
          r._tier_for(run, d3, {})["id"] == "q8" and r._card(run, {"place": "cpu"}) == "cpu" and r._card(run, None) == 0)

    # a named card's wait: its offer kept in the job while it waits; the dialog's move to the processor ends the wait; the tier picked again
    job = {"status": "queued"}
    got = {}
    th = threading.Thread(target=lambda: got.update(v=r._place(run, job, d3, r._tier_for(run, d3, job), 2000)))
    th.start()
    until(lambda: job.get("busy"))
    check("  waiting for GPU 0: the job carries the offer for the page (its activity row reads job[\"busy\"])",
          [c["way"] for c in (job.get("busy") or {}).get("choices") or []] == ["cpu", "arc", "wait"] and job.get("waiting", "").startswith("no card"), job)
    try:
        r.place({"key": "artist:x", "way": "cpu"})
        refused1 = False
    except ValueError:
        refused1 = True
    jobs["reader:" + run["id"]] = job
    res = r.place({"key": "reader:" + run["id"], "way": "cpu"})
    th.join(5)
    check("  POST /reader/place {key, way: cpu}: the run moved, its wait ended (None: its tier picked again), the offer gone from its job; a key that is not a reading refused",
          res.get("place") == "cpu" and not th.is_alive() and got.get("v", 1) is None and "busy" not in job and refused1 and
          r._tier_for(run, d3, job)["device"] == "cpu", (res, got, job))
    try:
        r.place({"key": "reader:" + run["id"], "way": "arc"})
        refused2 = False
    except ValueError as e:
        refused2 = "not offered" in str(e)
    job["status"] = "running"
    try:
        r.place({"key": "reader:" + run["id"], "way": "cpu"})
        refused3 = False
    except ValueError as e:
        refused3 = "no longer waits" in str(e)
    check("  refused: a way no longer offered (its offer gone), a run that no longer waits", refused2 and refused3, (refused2, refused3))
    jobs.clear()

    # Auto through the lab's own wait_card: the Reader's offer in the job, and the move ends the wait (wait_card's until)
    spec = importlib.util.spec_from_file_location("lab_under_test", HERE / "lab.py")
    lab = importlib.util.module_from_spec(spec)
    sys.modules["reader"] = None                       # the lab imported without its Reader: its setup never points the Reader at the real kit
    try:
        spec.loader.exec_module(lab)
    finally:
        sys.modules["reader"] = r
    lab.ACT["lines"].clear()
    lab.ACT_FILE = kit / "lab-activity.jsonl"
    lab.gpu_roles.load = lambda k, gpus=None: {"jobs": [0, 1]}
    lab.training.gpus = lambda *a, **k: []
    lab.gpu_guard.snapshot = lambda root=None: [{"index": i, "total_mb": 24576, "free_mb": 1500, "limit_mb": None, "room_mb": 1500, "share": 0.06,
                                                  "foreign": [], "ok": True, "why": ""} for i in (0, 1)]
    lab.cards_busy.holders = lambda: HELD
    lab.engine_unload = lambda why: 0
    lab.CARD_LOOK_S = 0.05
    r.H["wait_card"] = lab.wait_card
    runh = {"id": "20261127-030000-bb02", "card": "auto", "tier_ask": None, "hear": True}
    jh = {"status": "queued"}
    got = {}
    th = threading.Thread(target=lambda: got.update(v=r._place(runh, jh, hg, None, 600)))
    th.start()
    until(lambda: jh.get("busy"))
    off = jh.get("busy") or {}
    check("Auto through the lab's wait_card: the Reader's own offer in the job (the processor with its measure, a wait), not the bare wait of other jobs",
          off.get("kind") == "reader" and [c["way"] for c in off.get("choices") or []] == ["cpu", "wait"] and off["choices"][0].get("seconds") == 240 and
          off.get("holders") == HELD, off)
    jobs["reader:" + runh["id"]] = jh
    r.place({"key": "reader:" + runh["id"], "way": "cpu"})
    th.join(5)
    check("  the move ends wait_card's wait (until): None, the offer gone", not th.is_alive() and got.get("v", 1) is None and "busy" not in jh, (got, jh))
    jobs.clear()
    jw = {"status": "queued", "kind": "art"}
    def art_wait():
        try:
            lab.wait_card(jw, 9000, "the Artist · r1")
        except lab.Cancelled:                          # taken off the queue below, as its Stop does
            jw["ended"] = "off the queue"
    tw = threading.Thread(target=art_wait)
    tw.start()
    until(lambda: jw.get("busy"))
    check("  another job's wait as before 3073: its bare offer, a wait (kind its own)",
          (jw.get("busy") or {}).get("choices") == [{"way": "wait"}] and jw["busy"].get("kind") == "art" and "move" not in jw["busy"], jw.get("busy"))
    jw["cancel"] = True
    tw.join(5)
    check("  and its Stop ends it as before", not tw.is_alive() and jw.get("ended") == "off the queue", jw)

    # Auto with no room: no job card, the memory too small for the processor: it waits with the offer (the Intel card, a wait), never fails at once
    ram["gb"] = 26.0
    runa = {"id": "20261127-030000-bb03", "card": "auto", "tier_ask": "auto-quality", "hear": True}
    try:
        r._tier_for(runa, d3, {})
        noroom = None
    except r.NoRoom as e:
        noroom = e
    check("Auto with no card room and 26 GB of memory: refused as before, a ValueError in its words (the preview says it)",
          isinstance(noroom, ValueError) and "processor wants more memory" in str(noroom), noroom)
    r.cards_busy = cards_busy
    cards_busy.holders = lambda: HELD
    ja = {"status": "queued"}
    th = threading.Thread(target=lambda: r._room_wait(runa, ja, d3, noroom, 1000))
    th.start()
    until(lambda: ja.get("busy"))
    check("  it waits instead, with the offer: the Intel card (Q4_K, 300 s here and its load), a wait; not the processor (its memory)",
          [c["way"] for c in (ja.get("busy") or {}).get("choices") or []] == ["arc", "wait"] and ja["busy"]["choices"][0].get("seconds") == 360 and
          "more memory" in ja.get("waiting", ""), ja)
    ram["gb"] = 30.0
    th.join(5)
    check("  the memory freed: the wait ends by itself (the processor's Q4_K fits now), the offer gone", not th.is_alive() and "busy" not in ja and
          r._tier_for(runa, d3, ja)["quant"] == "Q4_K", ja)

    # a whole run moved: a made-up engine reading on a card and the processor, GPU 0 named and busy, moved to the processor: read there and landed
    ed = kit / "user/reader/engines/twin"
    ed.mkdir(parents=True)
    (ed / "engine.py").write_text(
        "import numpy as np\n"
        "def load(device, kit):\n    return {'device': device}\n"
        "def reference(h, wav, sr, text):\n    return {'n': len(wav), 'text': text}\n"
        "def say(h, text, ref, opts):\n"
        "    n = int(24000 * (0.3 + 0.03 * len(text)))\n"
        "    return (0.2 * np.sin(2 * np.pi * 220.0 * np.arange(n) / 24000)).astype(np.float32), 24000\n")
    json.dump({"id": "twin", "label": "Twin · test", "python": {"cpu": sys.executable, "cuda": sys.executable}, "tag_re": "<\\|[a-z]+:[a-z_]+\\|>",
               "need_mb": 100}, open(ed / "engine.json", "w"))
    ram["gb"] = 200.0
    res = r.say({"mode": "narration", "text": "Первая фраза достаточно длинная, чтобы держать голос. Вторая.", "card": 0, "engine": "twin", "seed": 7,
                 "hear": False})
    key = "reader:" + res["id"]
    j = until(lambda: jobs.get(key) if (jobs.get(key) or {}).get("busy") else None)
    check("a whole run on GPU 0 while the cards train: queued, its job offers the processor and a wait (no Intel card for this engine)",
          j is not None and [c["way"] for c in j["busy"]["choices"]] == ["cpu", "wait"], j)
    r.place({"key": key, "way": "cpu"})
    until(lambda: key not in jobs, 120)
    rj = json.load(open(r.runs_home() / res["id"] / "run.json", encoding="utf-8"))
    check("  moved to the processor: read there through the real worker, landed in the Library, its run saying where it read and that it was moved",
          rj.get("status") == "done" and rj.get("where") == "the processor" and rj.get("placed") == "cpu" and rj.get("card") == 0 and
          (outputs / str(rj.get("take") or "-") / "audio.wav").is_file(), {k: rj.get(k) for k in ("status", "where", "placed", "card", "error", "take")})
    check("  said in the room's log: it waited for GPU 0, then moved to the processor",
          any("waits for GPU 0" in x for x in said) and any("moved to the processor" in x for x in said), said[-6:])
    check("  (3357) its job left the lab's table only once its run.json said done: whoever sees the job gone reads the run landed",
          Table.left.get(key) == "done", Table.left.get(key))

    # ---------------------------------------------------------------- HERESY 3073, the review's fixes
    # Auto's refusal for lack of room: a wait only where a job card could take a card tier once it frees; what no wait here can bring, at once
    ram["gb"] = 26.0
    STATE["cards"] = [{"index": 0, "name": "RTX 3090", "total_mb": 24576}, {"index": 1, "name": "RTX 3090", "total_mb": 24576}]
    try:
        r._tier_for(runa, d3, {})
        k1 = None
    except ValueError as e:
        k1 = e
    STATE["cards"] = [{"index": 0, "name": "RTX 3060", "total_mb": 12288}, {"index": 1, "name": "RTX 3060", "total_mb": 12288}]
    try:
        r._tier_for(runa, d3, {})
        k2 = None
    except ValueError as e:
        k2 = e
    STATE["cards"] = {"error": "no NVIDIA card or driver here (nvidia-smi is not on this machine)"}
    try:
        r._tier_for(runa, d3, {})
        k3 = None
    except ValueError as e:
        k3 = e
    STATE["cards"] = [{"index": 0, "name": "RTX 3090", "total_mb": 24576}, {"index": 1, "name": "RTX 3090", "total_mb": 24576}]
    real_total = r._ram_total_gb
    r._ram_total_gb = lambda: 16.0
    try:
        r._tier_for(runa, d3, {})
        k4 = None
    except ValueError as e:
        k4 = e
    r._ram_total_gb = real_total
    check("(the review) Auto with no room: NoRoom (a wait) where a job card of 24 GB could take Q8_0 once it frees",
          isinstance(k1, r.NoRoom), repr(k1))
    check("  refused at once (a ValueError, not NoRoom) where no job card could ever take a card tier (12 GB cards for a 20 GB tier), in its words",
          isinstance(k2, ValueError) and not isinstance(k2, r.NoRoom) and "even when free" in str(k2) and "12288 MiB" in str(k2), repr(k2))
    check("  refused at once on a machine without an NVIDIA card (as on Windows or macOS with none), saying so",
          isinstance(k3, ValueError) and not isinstance(k3, r.NoRoom) and "no NVIDIA card" in str(k3), repr(k3))
    check("  refused at once where the machine's memory in all (16 GB) is less than the card tier's banks (20 GB)",
          isinstance(k4, ValueError) and not isinstance(k4, r.NoRoom) and "memory in all" in str(k4), repr(k4))
    STATE["cards"] = [{"index": 0, "name": "RTX 3090"}, {"index": 1, "name": "RTX 3090"}]
    ram["gb"] = 200.0

    # a reading moved to the processor whose memory no longer holds a tier at its turn: back to waiting for its card, never failed outright
    real_engine = r._engine
    r._engine = lambda eid: d3 if eid == "d3" else real_engine(eid)
    dm = r.runs_home() / "20261127-030000-bb05"
    dm.mkdir(parents=True, exist_ok=True)
    runm = {"id": "20261127-030000-bb05", "card": 0, "tier_ask": "q8", "hear": True, "engine": "d3", "of": 1, "title": "moved",
            "pieces": [{"i": 0, "plain": "x" * 400, "text": "x" * 400, "speaker": ""}], "status": "queued"}
    jm = {"status": "queued", "place": "cpu"}
    jobs["reader:" + runm["id"]] = jm
    ram["gb"] = 20.0                                   # the processor's tiers want 28 and 44 GB: the move no longer fits
    tm = threading.Thread(target=r._work, args=(dm, runm, jm))
    tm.start()
    until(lambda: jm.get("busy"))
    check("(the review) a reading moved to the processor whose memory no longer holds a tier: back to waiting for GPU 0 (its offer again), said, not failed",
          jm.get("place") is None and "placed" not in runm and jm.get("busy") and runm.get("status") == "queued" and
          any("cannot take it now" in x and "waits for its card again" in x for x in said), (jm, runm.get("status"), said[-3:]))
    jm["cancel"] = True
    tm.join(10)
    r._engine = real_engine
    ram["gb"] = 200.0
    jobs.clear()

    # the worker's gate: an Intel card given away before its worker started: none starts
    try:
        r._worker({"id": "twin", "label": "x", "python": {}, "module": "x"}, "xpu", 100, None, gate=lambda: "the Studio's song")
        gated = None
    except r.ArcGave as e:
        gated = str(e)
    check("(the review) a worker whose Intel card was given away before it started never starts (ArcGave, nothing in the worker's place)",
          gated == "the Studio's song" and r.W["w"] is None, (gated, r.W["w"]))

    # the Intel card through the Arc's one door: a made-up engine reading there, the Studio's engine a stand-in that sings when told
    import http.server
    import fcntl
    ENG = {"busy": False, "loaded": 10 * 2 ** 30, "unload_works": True}
    calls = {"writer": 0, "unload": 0}

    class Hw(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            b = json.dumps({"busy": ENG["busy"], "loaded_bytes": ENG["loaded"]}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

        def log_message(self, *a):
            pass

    hs = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Hw)
    threading.Thread(target=hs.serve_forever, daemon=True).start()

    def unload(why):
        calls["unload"] += 1
        if ENG["unload_works"] and not ENG["busy"]:
            ENG["loaded"] = 0
        return 0

    class Turn2:
        held, lock = [], threading.Lock()

        def __init__(self, job):
            self.job = job

        def __enter__(self):
            Turn2.lock.acquire()
            Turn2.held.append(self.job)
            self.job["status"] = "running"
            return self

        def __exit__(self, *a):
            Turn2.held.remove(self.job)
            Turn2.lock.release()
            return False

    FLAG = {"on": False}
    arc_lock = kit / "arc.lock"
    r.H.update(engine_url=f"http://127.0.0.1:{hs.server_address[1]}", unload_engine=unload, turn=Turn2, arc_lock=str(arc_lock),
               yield_writer=lambda why: calls.__setitem__("writer", calls["writer"] + 1), arc_resetting=lambda: FLAG["on"])
    r.ARC_WATCH_S, r.ARC_HANDBACK_S = 0.05, 0.0

    def door_free():
        with open(arc_lock, "a") as f:
            try:
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                fcntl.flock(f, fcntl.LOCK_UN)
                return True
            except OSError:
                return False

    edx = kit / "user/reader/engines/twinx"
    edx.mkdir(parents=True)
    tlog = kit / "twinx.log"
    (edx / "engine.py").write_text(
        "import os, time\nimport numpy as np\n"
        "def load(device, kit):\n    return {'device': device}\n"
        "def reference(h, wav, sr, text):\n    return {'n': len(wav), 'text': text}\n"
        "def say(h, text, ref, opts):\n"
        "    open(os.environ['TWINX_LOG'], 'a', encoding='utf-8').write(str(os.getpid()) + ' ' + text[:12] + '\\n')\n"
        "    time.sleep(float(os.environ.get('TWINX_SLOW', '0')))\n"
        "    n = int(24000 * (0.3 + 0.03 * len(text)))\n"
        "    return (0.2 * np.sin(2 * np.pi * 220.0 * np.arange(n) / 24000)).astype(np.float32), 24000\n")
    json.dump({"id": "twinx", "label": "Twin X · test", "python": {"cpu": sys.executable, "xpu": sys.executable}, "tag_re": "<\\|[a-z]+:[a-z_]+\\|>",
               "need_mb": 100}, open(edx / "engine.json", "w"))
    os.environ["TWINX_LOG"], os.environ["TWINX_SLOW"] = str(tlog), "0.4"
    TEXT = "Первая фраза достаточно длинная, чтобы держать голос.\n\nВторая фраза тоже есть.\n\nТретья фраза.\n\nЧетвёртая фраза."   # a piece each

    def lines():
        return [x.replace("\u0301", "") for x in tlog.read_text(encoding="utf-8").splitlines()] if tlog.is_file() else []   # the stresses put in, taken out

    def xpu_alive():
        w = r.W["w"]
        return bool(w and w.device == "xpu" and w.alive())

    def given_back(k, why, *words):
        """HERESY 3357: the card given back whole. Two threads finish it: the watch (yield_arc: the worker killed, the door let go, its words
        said) and the reading (its worker released, its door let go, queued again with why, its words said); either may let the door go first,
        so a free door is no sign the rest is done. Waited for together, within the same moments."""
        j = jobs.get(k) or {}
        return (not xpu_alive() and door_free() and j.get("status") == "queued" and why in (j.get("waiting") or "") and
                all(any(w in x for x in said) for w in words))

    # the Studio sings on the card: the reading waits outside the heavy turn, takes nothing
    ENG.update(busy=True, loaded=10 * 2 ** 30)
    res = r.say({"mode": "narration", "text": TEXT, "card": 100, "engine": "twinx", "seed": 7, "hear": False, "split": "sentence"})
    ka = "reader:" + res["id"]
    ja = until(lambda: jobs.get(ka) if "the Studio sings on it" in (jobs.get(ka) or {}).get("waiting", "") else None)
    time.sleep(0.3)
    check("(the review) a reading for the Intel card while the Studio sings there: it waits outside the lab's heavy turn (the other jobs go on), queued, saying why; nothing of it on the card, its door untaken",
          ja is not None and ja.get("status") == "queued" and not Turn2.held and not xpu_alive() and door_free() and calls["writer"] == 0 and not lines(),
          (ja, Turn2.held, calls))
    # the song ends: the writer off the card, the door taken, the idle models let go and seen gone, then it reads
    ENG["busy"] = False
    until(lambda: len(lines()) >= 1)
    check("  the song ended: the writer off the card first, the Arc's lock taken (held while it reads), the Studio's idle models let go and seen gone, then it reads there",
          calls["writer"] >= 1 and calls["unload"] >= 1 and ENG["loaded"] == 0 and not door_free() and xpu_alive() and (jobs.get(ka) or {}).get("gpu") == "arc",
          (calls, ENG, jobs.get(ka)))
    # a song comes while it reads (sent by no door): the watch gives the card back at once; the reading waits and reads again from its start
    pid1 = r.W["w"].p.pid if r.W["w"] else None
    ENG.update(busy=True, loaded=10 * 2 ** 30)
    gone = until(lambda: given_back(ka, "waits for the Intel card", "gave the Intel card to the Studio's song", "reads again from its start"), 10)
    ja = jobs.get(ka) or {}
    check("  a song while it reads: the watch gives the card back within moments (its worker ended, the lock let go), the reading queued again, waiting for the card, said",
          gone and ja.get("status") == "queued" and "waits for the Intel card" in ja.get("waiting", "") and
          any("gave the Intel card to the Studio's song" in x for x in said) and any("reads again from its start" in x for x in said), (ja, said[-4:]))
    first = [x for x in lines() if x.split(" ", 1)[1].startswith("Перв")]
    n_before = len(lines())
    time.sleep(0.5)
    check("  nothing of it read while the song sings", len(lines()) == n_before and not xpu_alive(), (n_before, lines()))
    ENG["busy"] = False
    until(lambda: ka not in jobs, 120)
    rj = json.load(open(r.runs_home() / res["id"] / "run.json", encoding="utf-8"))
    again = [x for x in lines() if x.split(" ", 1)[1].startswith("Перв")]
    check("  the song done: read again from its first piece by a new worker, landed, its run saying it gave the card back once and where it read; the lock let go",
          rj.get("status") == "done" and rj.get("arc_gave") == 1 and rj.get("where") == "the Intel card" and len(again) == len(first) + 1 and
          again[-1].split(" ")[0] != str(pid1) and rj.get("done") == rj.get("of") and door_free() and (outputs / str(rj.get("take") or "-") / "audio.wav").is_file(),
          ({k: rj.get(k) for k in ("status", "arc_gave", "where", "done", "of", "error")}, lines()))

    # the page's Generate asks first (POST /lab/llm/yield → reader.yield_arc): the card given back, the reading again after
    check("  nothing held: yield_arc says so (False)", r.yield_arc("the Studio's song") is False)
    tlog.unlink()
    r.ARC_WATCH_S = 30.0                                # the watch slowed, so the Generate's own ask is the one that gives the card back
    res2 = r.say({"mode": "narration", "text": TEXT, "card": 100, "engine": "twinx", "seed": 9, "hear": False, "split": "sentence"})
    kb = "reader:" + res2["id"]
    until(lambda: len(lines()) >= 1)
    ENG["busy"] = True                                  # the Generate that asked is the song now
    y = r.yield_arc("the Studio's song")
    check("  the page's Generate first: yield_arc gives the card back at once (True), its worker ended, the lock let go",
          y is True and not xpu_alive() and door_free(), (y, xpu_alive()))
    ENG["busy"] = False
    until(lambda: kb not in jobs, 120)
    r.ARC_WATCH_S = 0.05
    rj2 = json.load(open(r.runs_home() / res2["id"] / "run.json", encoding="utf-8"))
    check("  and the reading done after the song, read again from its start", rj2.get("status") == "done" and rj2.get("arc_gave") == 1, rj2.get("error"))

    # another of ours on the door (a probe, the nightly songs): the reading waits for it, loads nothing
    tlog.unlink()
    other = open(arc_lock, "a")
    fcntl.flock(other, fcntl.LOCK_EX)
    res3 = r.say({"mode": "narration", "text": "Одна фраза достаточно длинная для голоса.", "card": 100, "engine": "twinx", "seed": 3, "hear": False})
    kc = "reader:" + res3["id"]
    jc = until(lambda: jobs.get(kc) if "its lock" in (jobs.get(kc) or {}).get("waiting", "") else None)
    time.sleep(0.3)
    check("  the Arc's lock held by another of ours: it waits (its lock said), nothing loaded",
          jc is not None and not lines() and not xpu_alive(), jc)
    fcntl.flock(other, fcntl.LOCK_UN)
    other.close()
    until(lambda: kc not in jobs, 120)
    check("  the lock let go: it reads and lands", json.load(open(r.runs_home() / res3["id"] / "run.json", encoding="utf-8")).get("status") == "done")

    # the engine still holds its models after the unload (a song came between its looks, or it did not let go): seen, the reading waits
    tlog.unlink()
    ENG.update(loaded=10 * 2 ** 30, unload_works=False)
    res4 = r.say({"mode": "narration", "text": "Одна фраза достаточно длинная для голоса.", "card": 100, "engine": "twinx", "seed": 4, "hear": False})
    kd = "reader:" + res4["id"]
    jd = until(lambda: jobs.get(kd) if "still holds" in (jobs.get(kd) or {}).get("waiting", "") else None)
    check("  the engine's unload not taken on trust: the engine seen still holding 10.0 GB of the card, the reading waits, its door let go, nothing loaded",
          jd is not None and "10.0 GB" in jd.get("waiting", "") and until(door_free, 3) and not lines() and not xpu_alive(), jd)
    ENG["unload_works"] = True
    until(lambda: kd not in jobs, 120)
    check("  the models let go: it reads and lands", json.load(open(r.runs_home() / res4["id"] / "run.json", encoding="utf-8")).get("status") == "done")

    # a piece read again on the Intel card while the Studio sings: it waits for the song (it failed at once before), then it is read
    ENG.update(busy=True, loaded=10 * 2 ** 30)
    fx = r.fix({"id": res["id"], "piece": 1, "text": "Вторая фраза тоже есть, исправленная.", "seed": 11})
    kf = "reader:" + res["id"] + "~fix"
    jf = until(lambda: jobs.get(kf) if "the Studio sings on it" in (jobs.get(kf) or {}).get("waiting", "") else None)
    time.sleep(0.3)
    rf = json.load(open(r.runs_home() / res["id"] / "run.json", encoding="utf-8"))
    check("(the review) a piece read again on the Intel card while the Studio sings: it waits for the song (queued, said), never fails at once",
          fx.get("status") == "queued" and jf is not None and jf.get("status") == "queued" and not rf.get("fix_error") and not Turn2.held, (jf, rf.get("fix_error")))
    ENG["busy"] = False
    until(lambda: kf not in jobs, 120)
    rf = json.load(open(r.runs_home() / res["id"] / "run.json", encoding="utf-8"))
    check("  the song done: the piece read again (its version 1 chosen), the door let go",
          [x["v"] for x in rf["pieces"][1].get("versions") or []] == [0, 1] and rf["pieces"][1].get("v") == 1 and not rf.get("fix_error") and door_free(),
          (rf["pieces"][1].get("versions"), rf.get("fix_error")))

    # the Arc's watchdog resetting the card: the reading gives it back too
    tlog.unlink()
    os.environ["TWINX_SLOW"] = "0.6"
    res5 = r.say({"mode": "narration", "text": TEXT, "card": 100, "engine": "twinx", "seed": 5, "hear": False, "split": "sentence"})
    ke = "reader:" + res5["id"]
    until(lambda: len(lines()) >= 1)
    FLAG["on"] = True
    gone = until(lambda: given_back(ke, "watchdog"), 10)
    je = jobs.get(ke) or {}
    check("  the Arc's watchdog resetting the card: given back as for a song, the reading waits (the watchdog said)",
          gone and je.get("status") == "queued" and "watchdog" in je.get("waiting", ""), je)
    FLAG["on"] = False
    until(lambda: ke not in jobs, 120)
    check("  the watchdog done: it reads again and lands", json.load(open(r.runs_home() / res5["id"] / "run.json", encoding="utf-8")).get("status") == "done")
    ends = {k: Table.left.get(k) for k in (key, "reader:" + runm["id"], ka, kb, kc, kd, ke)}
    check("(3357) every reading's job left the table only after its run.json said how it ended: the moved one and the five on the Intel card done, "
          "the one stopped while it waited stopped; never a run still «running» on disk with its job gone",
          list(ends.values()) == ["done", "stopped", "done", "done", "done", "done", "done"], ends)
    hs.shutdown()
    r.unload()
print("test_reader_busy_3073:", "FAILED " + ", ".join(bad) if bad else "all passed")
sys.exit(1 if bad else 0)
