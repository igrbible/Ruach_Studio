"""HERESY 3361 (Viktor 05.12.2026: «на паспорт карточек Музыканта и Чтеца… добавить бы просчёт RTF… и в общую статистику в Движке можно добавить
аккумулятивные просчёты. Многих интересует, какая скорость генераций аудио»): the lab's half of a take's real-time factor, through the lab's own code
in a temporary Studio (no lab server, no engine, no card: the Narrator reads through the real worker on the processor with a made-up engine, as
test_reader_book does). The engine's half (a song's and a decode's run in meta.json, yue-server.cpp) is checked by a scratch engine in the kitchen.
- The Narrator: a reading's take keeps the reading that made it (meta.json «rtf»: its audio, its seconds = read_s, what the passport says «read in»,
  one take, the device CPU with the processor's own name, «reading»); a book's parts keep the book's one reading (every part's audio, the book's
  seconds, three takes); a copy whose pauses were shaped (joined again, not read) keeps none; the device named as the engine names its own (CUDAn,
  XPUn, CPU) with its card's name from the lab's look at the cards; no device or no time kept: none, never a guess.
- The take's card: «rtf» goes out with the card and comes back in the take made from it, marked as made in another Studio.
- Engine → Studio performance (perf.report()["speed"]): every take that keeps its run summed per kind of device (each card under its kind) and per
  room, a run of several takes once, the mean the audio over the seconds; decodes of kept latents, takes from another Studio, takes made before and a
  run that says no time left out, the first two counted apart.
- HERESY 3362 (the verifier of 3361): a take made from another by an edit (Crop, Remove, Arrange, Speed: takeedit.make) keeps no «rtf», its
  source keeps its own, and the run counts once; the Section editor's Repeat and Remove (section._arranged) keep the render's, the render going to
  the trash right after, so the run still counts once.
    .venv/bin/python lab/test_rtf_3361.py"""
import json
import re
import sys
import tempfile
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import collection  # noqa: E402
import numpy as np  # noqa: E402
import soundfile as sf  # noqa: E402
import perf  # noqa: E402
import reader as r  # noqa: E402
import section  # noqa: E402
import shutil  # noqa: E402
import take_card  # noqa: E402

bad, good = [], []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:600] + ")"))
    (good if ok else bad).append(what)


def near(a, b, eps=0.011):
    try:
        return abs(float(a) - float(b)) <= eps
    except (TypeError, ValueError):
        return False


def wait_run(jobs, rid, s=120.0):
    t0 = time.time()
    while time.time() - t0 < s and "reader:" + rid in jobs:
        time.sleep(0.1)
    return json.load(open(r.runs_home() / rid / "run.json", encoding="utf-8"))


def meta_of(outputs, name):
    return json.load(open(outputs / name / "meta.json", encoding="utf-8"))


ENGINE = ("import numpy as np, hashlib\n"
          "def load(device, kit):\n    return {'kit': kit}\n"
          "def reference(h, wav, sr, text):\n    return {'n': len(wav)}\n"
          "def say(h, text, ref, opts):\n"
          "    n = int(24000 * (0.6 + 0.04 * len(text)))\n"
          "    f = 150.0 + int(hashlib.md5(text.encode()).hexdigest()[:2], 16)\n"
          "    y = (0.25 * np.sin(2 * np.pi * f * np.arange(n) / 24000)).astype(np.float32)\n"
          "    return np.concatenate([np.zeros(2400, np.float32), y, np.zeros(2400, np.float32)]), 24000\n")
CARDS = {"cards": [{"index": 0, "name": "NVIDIA GeForce RTX 3090"}, {"index": 2, "name": "NVIDIA GeForce RTX 4070 Ti SUPER"}], "roles": {"jobs": [0, 2]},
         "arc": [{"index": 100, "name": "Intel(R) Arc(TM) Pro B50 Graphics"}]}

with tempfile.TemporaryDirectory(prefix="rtf3361-") as tmp:
    kit = Path(tmp)
    # ─────────────────────────────────────────────── the Narrator
    eng = kit / "user/reader/engines/fake"
    eng.mkdir(parents=True)
    (eng / "engine.py").write_text(ENGINE)
    j = json.load(open(HERE / "reader_engines/drama3/engine.json"))
    j.update(id="fake", label="Fake · test", python={"cpu": sys.executable}, need_mb=100, sample_rate=24000)
    j.pop("stress_lang", None)
    j.pop("tiers", None)
    json.dump(j, open(eng / "engine.json", "w"))
    said, jobs, lock = [], {}, threading.Lock()

    class Cancelled(Exception):
        pass

    class Turn:
        def __init__(self, job):
            self.job = job

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    outputs, cfg = kit / "outputs", kit / "user"
    outputs.mkdir()
    r.setup(kit=kit, jobs=jobs, lock=lock, wait_card=None, turn=Turn, free_gpu=None, say=said.append, outputs=outputs, config_dir=lambda: cfg,
            collection=collection, slug=lambda s: "-".join(s.lower().split())[:40] or "x", gpus_state=lambda: CARDS,
            studio_now=lambda: None, engine_url="http://127.0.0.1:9", unload_engine=lambda why: 0, cancelled=Cancelled)
    try:
        # the device's names, as the engine names its own
        check("the device a reading reads on, named as the engine names its own: CUDA2, XPU0 for the first Intel card, CPU",
              getattr(r, "_backend_of", None) is not None and r._backend_of("cuda", 2) == "CUDA2" and r._backend_of("xpu", 100) == "XPU0"
              and r._backend_of("cpu", "cpu") == "CPU", "no _backend_of" if not hasattr(r, "_backend_of") else [r._backend_of("cuda", 2), r._backend_of("xpu", 100)])
        dn = getattr(r, "_device_name", lambda b: None)
        check("its card's own name from the lab's look at the cards (CUDA2 → the card at index 2, XPU0 → the Intel card at 100); a card not there, none",
              dn("CUDA2") == "NVIDIA GeForce RTX 4070 Ti SUPER" and dn("XPU0") == "Intel(R) Arc(TM) Pro B50 Graphics" and dn("CUDA7") == "" and len(dn("CPU") or "") > 0,
              [dn("CUDA2"), dn("XPU0"), dn("CUDA7"), dn("CPU")])
        rr = getattr(r, "run_rtf", lambda *a: "none")
        check("a run that kept no device or no time gives none, never a guess",
              rr({"read_s": 12.0}, 10.0, 1) is None and rr({"read_s": 0, "backend": "CPU"}, 10.0, 1) is None and rr({"read_s": 9, "backend": "CPU"}, 0, 1) is None,
              [rr({"read_s": 12.0}, 10.0, 1), rr({"read_s": 0, "backend": "CPU"}, 10.0, 1)])

        # a reading: one take
        res = r.say({"mode": "narration", "text": "Первая фраза чтения звучит долго и ровно. Вторая фраза короче.", "card": "cpu", "engine": "fake", "seed": 3,
                     "hear": False, "stress": False, "title": "Проба скорости"})
        run = wait_run(jobs, res["id"])
        check("the reading ran to its take", run.get("status") == "done" and bool(run.get("take")), (run.get("status"), run.get("error"), said[-3:]))
        m = meta_of(outputs, run["take"]) if run.get("take") else {}
        rt = m.get("rtf") or {}
        check("its take keeps the reading that made it (meta.json «rtf»: «reading», one take)", rt.get("run") == "reading" and rt.get("takes") == 1, m.get("rtf"))
        check("its audio is the take's length, its seconds the reading's read_s, the «read in» of its passport (render_seconds)",
              near(rt.get("audio"), m.get("seconds")) and near(rt.get("seconds"), run.get("read_s")) and near(rt.get("seconds"), m.get("render_seconds")) and rt.get("seconds", 0) > 0,
              {"rtf": rt, "seconds": m.get("seconds"), "read_s": run.get("read_s"), "render_seconds": m.get("render_seconds")})
        check("the device it read on: CPU, with the processor's own name; the run says it too", rt.get("backend") == "CPU" and len(rt.get("device") or "") > 0
              and run.get("backend") == "CPU", (rt.get("backend"), rt.get("device"), run.get("backend")))

        # a book: three parts, one reading
        text = ("Пролог\n\nПервая фраза держит голос книги и долго звучит. Вторая фраза пролога.\n\n[split]\n\n"
                "Глава первая\n\nТретья фраза уже в главе. Четвёртая фраза главы.\n\n[split]\n\nГлава вторая\n\nПятая фраза. Шестая фраза книги.")
        res2 = r.say({"mode": "narration", "text": text, "card": "cpu", "engine": "fake", "seed": 5, "hear": False, "stress": False, "title": "Книга скорости"})
        book = wait_run(jobs, res2["id"])
        parts = book.get("takes") or []
        check("the book ran to three parts", book.get("status") == "done" and len(parts) == 3, (book.get("status"), book.get("error"), said[-3:]))
        pm = [meta_of(outputs, p["take"]) for p in parts]
        total = sum(float(x["seconds"]) for x in pm)
        rts = [x.get("rtf") for x in pm]
        check("every part keeps the book's one reading: the same «rtf», three takes, «reading»",
              len(rts) == 3 and all(isinstance(x, dict) for x in rts) and rts[0] == rts[1] == rts[2] and rts[0].get("takes") == 3 and rts[0].get("run") == "reading", rts)
        check("its audio every part's together, its seconds the book's read_s", bool(rts) and isinstance(rts[0], dict) and near(rts[0].get("audio"), total, 0.03)
              and near(rts[0].get("seconds"), book.get("read_s")), {"rtf": rts[0] if rts else None, "parts": total, "read_s": book.get("read_s")})

        # a copy whose pauses were shaped: joined again, not read
        cp = r.fix_gaps({"id": res["id"], "gaps": {"0": 1.5}, "copy": True})
        cm = meta_of(outputs, cp["take"]) if cp.get("take") else None
        check("a copy whose pauses were shaped keeps no «rtf» (it was joined again, not read), its parent keeps its own",
              cm is not None and "rtf" not in cm and "rtf" in meta_of(outputs, run["take"]), cm and cm.get("rtf"))
    finally:
        r.unload()

    # ─────────────────────────────────────────────── the take's card, out and in
    d = outputs / run["take"]
    text_card, why = take_card.card_of(d, "9.9.9", kit)
    card = json.loads(text_card) if text_card else {}
    check("the take's card carries its «rtf» out", isinstance((card.get("meta") or {}).get("rtf"), dict) and (card.get("meta") or {}).get("rtf") == meta_of(outputs, run["take"]).get("rtf"),
          (why, (card.get("meta") or {}).get("rtf")))
    got, how = take_card.accept(text_card) if text_card else (None, "no card")
    rec, extra = take_card.made_here(got, "brought in", "x.flac", 1000, "2026-12-10 03:00") if got else ({}, {})
    back = extra.get("rtf") or {}
    check("a take made from the card keeps it, marked as made in another Studio",
          bool(back) and back.get("imported") is True and {k: v for k, v in back.items() if k != "imported"} == meta_of(outputs, run["take"]).get("rtf"), (how, back))

# ─────────────────────────────────────────────── Engine → Studio performance
with tempfile.TemporaryDirectory(prefix="rtf3361p-") as tmp:
    kit = Path(tmp)
    out = kit / "outputs"
    now = int(time.time())

    def take(name, seconds, rtf=None, model="RS-FTW-4.6B-BF16", **extra):
        (out / name).mkdir(parents=True)
        m = dict({"title": name, "created": now - 3600, "seconds": seconds, "render_seconds": (rtf or {}).get("seconds", 0), "model": model}, **extra)
        if rtf is not None:
            m["rtf"] = rtf
        json.dump(m, open(out / name / "meta.json", "w"))

    R = lambda audio, secs, takes, backend, device="", run="song", **k: dict({"audio": audio, "seconds": secs, "takes": takes, "backend": backend, "device": device, "run": run}, **k)
    take("s1", 10.0, R(20.0, 10.0, 2, "CUDA0", "NVIDIA GeForce RTX 3090"))          # one run, two takes
    take("s2", 10.0, R(20.0, 10.0, 2, "CUDA0", "NVIDIA GeForce RTX 3090"))
    take("s3", 30.0, R(30.0, 60.0, 1, "CUDA1", "NVIDIA GeForce RTX 3090"))
    take("s4", 12.0, R(12.0, 24.0, 1, "SYCL0", "Intel(R) Arc(TM) Pro B50 Graphics"))
    take("vk", 5.0, R(5.0, 10.0, 1, "Vulkan0", "AMD Radeon RX 7800 XT"))
    take("r1", 60.0, R(60.0, 120.0, 1, "XPU0", "Intel(R) Arc(TM) Pro B50 Graphics", "reading"), model="reader")
    take("r2", 10.0, R(10.0, 50.0, 1, "CPU", "Intel(R) Xeon(R)", "reading"), model="reader")
    for k in (1, 2, 3):                                                             # a book of three parts, one reading
        take(f"b{k}", 30.0, R(90.0, 45.0, 3, "CUDA2", "NVIDIA GeForce RTX 4070 Ti SUPER", "reading"), model="reader")
    take("dec", 100.0, R(100.0, 2.0, 1, "CUDA0", "NVIDIA GeForce RTX 3090", "decode"))   # the decoder alone
    take("imp", 40.0, R(40.0, 10.0, 1, "CUDA0", "elsewhere", imported=True))          # brought in with its card
    take("old", 200.0, None, render_seconds=100.0)                                    # made before: no run kept
    take("bad", 8.0, {"audio": "x", "seconds": 0})                                    # a run that says no time
    perf.STATE.update(kit=kit, outputs=out, takes={})
    rep = perf.report()
    sp = rep.get("speed") or {}
    fam = {b["family"]: b for b in sp.get("backends") or []}
    check("the kinds of device in their order, CUDA, Arc, Vulkan, CPU", [b["family"] for b in sp.get("backends") or []] == ["CUDA", "Arc", "Vulkan", "CPU"], list(fam))
    cu = fam.get("CUDA") or {}
    check("CUDA: a run of two takes once (each its share), a card of its own, a book's three parts once: 6 takes, 140 s of audio in 115 s, ×1.217",
          cu.get("takes") == 6 and near(cu.get("audio"), 140.0, 0.06) and near(cu.get("compute"), 115.0, 0.06) and near(cu.get("rtf"), 140 / 115, 0.001), cu)
    check("each card under its kind: CUDA0, CUDA1, CUDA2 with their names and their own sums",
          [(c["backend"], c["takes"], c["audio"], c["compute"]) for c in cu.get("cards") or []] == [("CUDA0", 2, 20.0, 10.0), ("CUDA1", 1, 30.0, 60.0), ("CUDA2", 3, 90.0, 45.0)]
          and (cu.get("cards") or [{}])[0].get("device") == "NVIDIA GeForce RTX 3090", cu.get("cards"))
    arc = fam.get("Arc") or {}
    check("Arc: the engine's SYCL0 and the Narrator's XPU0 one kind, each its card: 72 s in 144 s, ×0.5",
          arc.get("takes") == 2 and near(arc.get("audio"), 72.0) and near(arc.get("compute"), 144.0) and near(arc.get("rtf"), 0.5, 0.001)
          and sorted(c["backend"] for c in arc.get("cards") or []) == ["SYCL0", "XPU0"], arc)
    check("Vulkan and CPU each their own", (fam.get("Vulkan") or {}).get("takes") == 1 and near((fam.get("Vulkan") or {}).get("rtf"), 0.5, 0.001)
          and (fam.get("CPU") or {}).get("takes") == 1 and near((fam.get("CPU") or {}).get("rtf"), 0.2, 0.001), [fam.get("Vulkan"), fam.get("CPU")])
    rooms = {x["room"]: x for x in sp.get("rooms") or []}
    check("per room: the Musician's 5 takes (67 s in 104 s), the Narrator's 5 (160 s in 215 s)",
          [x["room"] for x in sp.get("rooms") or []] == ["musician", "narrator"] and (rooms.get("musician") or {}).get("takes") == 5
          and near((rooms.get("musician") or {}).get("audio"), 67.0) and near((rooms.get("musician") or {}).get("compute"), 104.0)
          and (rooms.get("narrator") or {}).get("takes") == 5 and near((rooms.get("narrator") or {}).get("audio"), 160.0) and near((rooms.get("narrator") or {}).get("compute"), 215.0), sp.get("rooms"))
    check("left out and said: 1 decode of kept latents, 1 take from another Studio; 10 counted (a take made before and a run with no time in none)",
          sp.get("decodes") == 1 and sp.get("elsewhere") == 1 and sp.get("counted") == 10 and sp.get("since") == now - 3600,
          {k: sp.get(k) for k in ("decodes", "elsewhere", "counted", "since")})
    check("the rest of the report as it was: 14 takes, the month's median from render_seconds", (rep.get("takes") or {}).get("all") == 14 and (rep.get("takes") or {}).get("rtf_month"),
          rep.get("takes"))
    if perf.STATE.get("db") is not None:
        perf.STATE["db"].close()
        perf.STATE["db"] = None

# ─────────────────────────────────────────────── HERESY 3362: a take made from another
import takeedit  # noqa: E402
with tempfile.TemporaryDirectory(prefix="rtf3362-") as tmp:
    kit = Path(tmp)
    out = kit / "outputs"
    out.mkdir()
    RUN0 = {"audio": 20.0, "seconds": 10.0, "takes": 1, "backend": "CUDA0", "device": "NVIDIA GeForce RTX 3090", "run": "song"}

    def sung(name, rtf):
        (out / name).mkdir()
        sf.write(str(out / name / "audio.wav"), (0.1 * np.sin(2 * np.pi * 220 * np.arange(44100 * 20) / 44100)).astype("float32")[:, None].repeat(2, 1),
                 44100, subtype="PCM_24")
        json.dump({"title": name, "created": int(time.time()) - 60, "seconds": 20.0, "render_seconds": rtf["seconds"], "model": "RS-FTW-4.6B-BF16", "rtf": rtf},
                  open(out / name / "meta.json", "w"))
        json.dump({"title": name, "semantic_tokens": ",".join(["7"] * 500)}, open(out / name / "request.json", "w"))

    sung("20261210-010101-01-song", dict(RUN0))
    made, why = [], []
    for op, body in (("crop", {"spans": [[0, 5]]}), ("remove", {"spans": [[2, 4]]}), ("arrange", {"spans": [[0, 2], [0, 2]]}), ("speed", {"factor": 1.25})):
        try:
            made.append(takeedit.make(out, "20261210-010101-01-song", dict(body, op=op), lambda x: out / x)["name"])
        except Exception as e:  # noqa: BLE001
            why.append(f"{op}: {type(e).__name__}: {e}")
    kept = [meta_of(out, n).get("rtf") for n in made]
    check("a take made from another by Crop, Remove, Arrange or Speed keeps no «rtf» (its sound cut on the processor, not made by its source's run)",
          len(made) == 4 and kept == [None] * 4, (why, kept))
    check("  its source keeps its own", meta_of(out, "20261210-010101-01-song").get("rtf") == RUN0, meta_of(out, "20261210-010101-01-song").get("rtf"))
    perf.STATE.update(kit=kit, outputs=out, takes={})
    sp = perf.speed(perf.takes())
    cu = (sp.get("backends") or [{}])[0]
    check("  Engine → Studio performance counts the run once: 1 take, 20 s of audio in 10 s (not one more take of it for each edit)",
          sp.get("counted") == 1 and cu.get("takes") == 1 and near(cu.get("audio"), 20.0) and near(cu.get("compute"), 10.0), sp)
    # the Section editor's Repeat and Remove: an arrangement of the chain's render, the render to the trash right after (_phase_e)
    RUN1 = {"audio": 20.0, "seconds": 8.0, "takes": 1, "backend": "CUDA1", "device": "NVIDIA GeForce RTX 3090", "run": "song"}
    sung("20261210-010202-01-render", dict(RUN1))
    section.setup(outputs=out, takeedit=takeedit)
    try:
        arr, _ = section._arranged({"render": "20261210-010202-01-render", "name": "20261210-010101-01-song", "title": "repeated"}, [[0.0, 4.0], [0.0, 4.0]])
        arr_rtf = meta_of(out, arr).get("rtf")
    except Exception as e:  # noqa: BLE001
        arr, arr_rtf = None, f"{type(e).__name__}: {e}"
    check("the Section editor's arrangement keeps its render's «rtf» (the render goes to the trash: this take is the one its run leaves)", arr_rtf == RUN1, arr_rtf)
    (kit / "trash").mkdir()
    shutil.move(str(out / "20261210-010202-01-render"), str(kit / "trash" / "20261210-010202-01-render"))
    perf.STATE.update(takes={})
    sp = perf.speed(perf.takes())
    cards = [(c["backend"], c["takes"], c["audio"], c["compute"]) for c in ((sp.get("backends") or [{}])[0].get("cards") or [])]
    check("  with its render in the trash, both runs once: CUDA0 20 s in 10 s, CUDA1 20 s in 8 s", sp.get("counted") == 2 and cards == [("CUDA0", 1, 20.0, 10.0), ("CUDA1", 1, 20.0, 8.0)],
          (sp.get("counted"), cards))
    if perf.STATE.get("db") is not None:
        perf.STATE["db"].close()
        perf.STATE["db"] = None

print(f"test_rtf_3361: {len(good)} of {len(good) + len(bad)}" + (f", failed: {bad}" if bad else ""))
sys.exit(1 if bad else 0)
