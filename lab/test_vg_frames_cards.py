#!/usr/bin/env python3
"""G10-3 (Viktor 28.11.2026 on 2322's row «Ключевые кадры на всех картах сразу; Художник не перезагружается на каждый кадр»: «оставить опцией
(по умолчанию выключено)»): the Videographer's key frames go over every free card only when the room's «Every free card» asks it. On a studio of
its own in a temporary folder (never this Studio's), no card and no painter: frames_job asks each batch run for one card unless «all» was asked
(and then exactly what it asked before, no field added); a wrong value refused; the Artist's batch run keeps «cards» on its run, never in the
painter's ask, refuses what is not 1…4, and spreads over no other card at 1, one other at 2, as before without it; the night queue keeps the
option with its order and hands it to the drawing; the lab's route passes it. The processor only, a few seconds.
  .venv/bin/python lab/test_vg_frames_cards.py"""
import json
import shutil
import sys
import tempfile
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import artist  # noqa: E402
import frames_job as fj  # noqa: E402
import paths  # noqa: E402
import vg_night  # noqa: E402
import videographer as v  # noqa: E402

G, R, X = ("\033[32m", "\033[31m", "\033[0m") if sys.stdout.isatty() else ("", "", "")
passed = failed = 0


def check(name, ok, detail=""):
    global passed, failed
    passed += bool(ok)
    failed += not ok
    print(f"  {G + 'PASS' if ok else R + 'FAIL'}{X}  {name}" + (f"  ({detail})" if detail and not ok else ""))


def refused(fn, *a, **kw):
    try:
        fn(*a, **kw)
    except (ValueError, FileNotFoundError, TypeError) as e:
        return str(e) or type(e).__name__
    return ""


class Artist:
    """artist's stand-in for frames_job: every run done at once, its pictures all kept."""
    PROMPT_MAX = 4000
    H, NEED, STREAM_NEED, QWEN = {}, artist.NEED, artist.STREAM_NEED, artist.QWEN   # HERESY 3574: frames_job picks the painter that is here
    here = {"qwen2512-q6", "qwen21"}

    def qwen_ready(self, p):
        return p in self.here

    def __init__(self):
        self.asked, self.runs = [], {}

    def draw(self, body):
        rid = f"r{len(self.runs)}"
        self.asked.append(json.loads(json.dumps(body)))
        self.runs[rid] = {"status": "done", "pictures": [{"n": k + 1, "kept": True, "file": f"{k + 1:02d}.png"} for k in range(len(body["batch"]))]}
        return {"id": rid}

    def run_dir(self, rid):
        return rid

    def read(self, rid):
        return self.runs[rid]

    def picture(self, rid, f):
        p = kit / "pics" / f"{rid}-{f}"
        p.parent.mkdir(exist_ok=True)
        from PIL import Image
        Image.new("RGB", (64, 36), (40, 90, 120)).save(p, "PNG")
        return p, None

    def stop(self, rid):
        pass


def wait(name):
    for _ in range(400):
        s = fj.status(kit, name)
        if s["state"] != "running":
            return s
        time.sleep(0.02)
    return fj.status(kit, name)


def drawing(cards="unasked"):
    a = Artist()
    fj.artist = a
    kw = {} if cards == "unasked" else {"cards": cards}
    fj.start(kit, "t", [0, 1, 2, 3], {str(i): f"p{i}" for i in range(4)}, [0, 2], **kw)
    s = wait("t")
    return a.asked, s


kit = Path(tempfile.mkdtemp(prefix="claude-vgcards-"))
real_work = artist.work
try:
    fj.time = type("T", (), {"time": staticmethod(time.time), "sleep": staticmethod(lambda s: time.sleep(min(s, 0.02)))})
    v._write(kit, "t", {"name": "t", "title": "a test", "seconds": 16, "look": {}, "seed": 1000, "hero": {"run": "h", "file": "01-16x9-s1.png"},
                        "shots": [{"t0": i * 4.0, "t1": i * 4.0 + 4, "scene": {"shot": f"s{i}"}} for i in range(4)]})
    print("frames_job: one card unless «all» (G10-3)")
    one, s1 = drawing()
    check("unasked: both batch runs (2.1 for the hero's shots, then 2512) ask one card", s1["state"] == "done" and len(one) == 2 and all(b.get("cards") == 1 for b in one),
          [b.get("cards") for b in one])
    every, s2 = drawing("all")
    check("«all»: both runs ask no cap (every free card), the job says so", s2["state"] == "done" and len(every) == 2 and not any("cards" in b for b in every)
          and s2.get("every") is True and s1.get("every") is False, [sorted(b) for b in every])
    check("«all» asks byte for byte what one card asks, without its «cards» (the runs' words, seeds, references, strength and adapters the same)",
          json.dumps([{k: x for k, x in b.items() if k != "cards"} for b in one], sort_keys=True) == json.dumps(every, sort_keys=True))
    none_, _ = drawing(None)
    check("cards None (the page's request without the field) is one card", all(b.get("cards") == 1 for b in none_))
    check("a wrong value refused before anything is drawn", all(refused(fj.start, kit, "t", [0], {"0": "p0"}, [], cards=c) for c in (2, "every", True, ["all"])))
    print("the Artist's batch run: «cards» on its run (G10-3)")
    q = paths.at(paths.ARTIST, kit) / "Qwen-Image-2512"
    for x in ("text_encoder", "vae", "tokenizer", "transformer", "gguf"):
        (q / x).mkdir(parents=True, exist_ok=True)
    (q / "model_index.json").write_text("{}")
    (q / "transformer" / "config.json").write_text("{}")
    (q / "gguf" / "qwen-image-2512-Q6_K.gguf").write_bytes(b"x")
    (kit / "artist").mkdir(exist_ok=True)
    jobs = {}
    asked_more = []
    artist.setup(kit=kit, jobs=jobs, lock=threading.Lock(), say=lambda s: None, painter=lambda p: str(p or ""), take_dir=lambda t: kit / t,
                 more_gpus=lambda need, exclude=(), most=1: asked_more.append(most) or [5, 6, 7][:most])
    started = []
    artist.work = lambda d, run, job: started.append(run)
    body = {"painter": "qwen2512-q6", "batch": [{"prompt": f"p{i}", "seed": 10 + i} for i in range(4)]}
    if artist.qwen_ready("qwen2512-q6"):
        r1 = artist.draw(dict(body, cards=1))
        jobs.clear()
        ask1 = json.loads((kit / "artist" / r1["id"] / "ask.json").read_text(encoding="utf-8"))
        check("cards 1 kept on the run as «cards_max», never in the painter's ask", r1.get("cards_max") == 1 and "cards" not in ask1 and "cards_max" not in ask1, (r1.get("cards_max"), sorted(ask1)))
        r0 = artist.draw(dict(body))
        jobs.clear()
        check("no «cards»: the run as before, no cap on it", "cards_max" not in r0)
        bad = [c for c in (0, 5, True, "2", 1.5) if not refused(artist.draw, dict(body, cards=c))]
        jobs.clear()
        check("cards 0, 5, true, \"2\" and 1.5 refused in the run's words", not bad, bad)
    else:
        check("the stand-in Qwen-Image 2512 is ready", False, "qwen_ready said no")
    asked_more.clear()
    m1 = artist._more_cards({"of": 8, "painter": "qwen2512-q6", "cards_max": 1}, 1000, 0)
    m2 = artist._more_cards({"of": 8, "painter": "qwen2512-q6", "cards_max": 2}, 1000, 0)
    m0 = artist._more_cards({"of": 8, "painter": "qwen2512-q6"}, 1000, 0)
    check("at 1 no other card is asked; at 2 one other at most; without it up to four cards as before (RAM permitting)",
          m1 == [] and asked_more[:2] == [1, artist.CARDS_MAX - 1] and len(m2) <= 1, (m1, m2, m0, asked_more))
    print("the night queue keeps the option (G10-3)")
    plan = v.get(kit, "t")
    o1 = vg_night.clean(plan, {"frames": {"prompts": {"0": "p0"}, "cards": "all"}})
    o0 = vg_night.clean(plan, {"frames": {"prompts": {"0": "p0"}}})
    check("an order with «all» keeps it; one without keeps nothing new", o1["frames"].get("cards") == "all" and "cards" not in o0["frames"], (o1, o0))
    check("an order with a wrong value refused when given", bool(refused(vg_night.clean, plan, {"frames": {"prompts": {"0": "p0"}, "cards": 3}})))
    v._write(kit, "n", {"name": "n", "title": "a test", "seconds": 8, "look": {}, "seed": 1000,
                        "shots": [{"t0": i * 4.0, "t1": i * 4.0 + 4, "scene": {"shot": f"s{i}"}} for i in range(2)]})
    got = {}
    fj.start = lambda *a, **kw: got.update(kw) or {}
    fj.status = (lambda st: (lambda k, n: {"state": "done", "done": 1}))(fj.status)
    vg_night.stage_frames(kit, {"name": "n", "frames": {"prompts": {"0": "p0", "1": "p1"}, "heroes": [], "refine": 0.35, "cards": "all"}}, {})
    a_all = dict(got)
    got.clear()
    vg_night.stage_frames(kit, {"name": "n", "frames": {"prompts": {"0": "p0", "1": "p1"}, "heroes": [], "refine": 0.35}}, {})
    check("the night's drawing is handed «all» when the order has it, nothing when not", a_all.get("cards") == "all" and got.get("cards") is None, (a_all, got))
    src = (Path(__file__).resolve().parent / "lab.py").read_text(encoding="utf-8")
    check("the lab's /video/frames hands the page's «cards» to the drawing", 'data.get("refine", frames_job.REFINE), data.get("seed"), data.get("cards"))' in src)
finally:
    artist.work = real_work
    shutil.rmtree(kit, ignore_errors=True)
print(f"\ntest_vg_frames_cards  {passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
