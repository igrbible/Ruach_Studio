"""HERESY 3543: the faults the first real reel of «Film it for me» left (27.12.2026), mended: the pictures of an order wait for a card as long as the filming
does; a shot that shows less than its video starts where the movement is alive, or where he moved it, and the clip, the reel and the editor's project obey;
a shot filmed again keeps the take before it; the writer's threads by the free cores; the time promised from what was measured. The processor only, half a minute.
    CUDA_VISIBLE_DEVICES="" .venv/bin/python lab/test_film_left_3543.py"""
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
os.environ.setdefault("CUDA_VISIBLE_DEVICES", "")
spec = importlib.util.spec_from_file_location("lab_under_test", HERE / "lab.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)
import artist  # noqa: E402
import cards_busy  # noqa: E402
import frames_job  # noqa: E402
import gpu_guard  # noqa: E402
import shot_start  # noqa: E402
import vg_film  # noqa: E402
import vg_night  # noqa: E402
import video_gone  # noqa: E402
import videographer as V  # noqa: E402
import writer_llm  # noqa: E402

n_ok, bad = 0, []


def check(name, ok, got=""):
    global n_ok
    n_ok += bool(ok)
    print(("  ok    " if ok else "  FAIL  ") + name + ("" if ok else "  (" + str(got)[:600] + ")"), flush=True)
    if not ok:
        bad.append(name)


def refused(fn, words):
    try:
        fn()
    except ValueError as e:
        return words in str(e)
    return False


kit = Path(tempfile.mkdtemp(prefix="film-left-"))
try:
    print("an order's pictures wait as long as it takes")
    lab.OUTPUTS, lab.ACT_FILE, lab.CACHE = kit, kit / "act.jsonl", kit / "cache"
    cards_busy.H["outputs"] = kit
    FREE = {"mb": 2000, "err": None}

    def snap(root=None):
        if FREE["err"]:
            raise RuntimeError(FREE["err"])
        return [{"index": 0, "total_mb": 24576, "free_mb": FREE["mb"], "limit_mb": None, "room_mb": FREE["mb"], "share": .1, "foreign": [], "ok": True, "why": ""}]
    gpu_guard.snapshot, lab.gpu_roles.load, lab.training.gpus, lab.engine_unload = snap, lambda *a: {"jobs": [0]}, lambda: [], lambda *a: False
    lab.ART_WAIT_S, lab.CARD_LOOK_S = 0.2, 0.05

    def waits(job, s):
        out = {}

        def go():
            try:
                out["got"] = lab.wait_card(job, 20000, "the Artist · r1")
            except Exception as e:  # noqa: BLE001
                out["e"] = e
        th = threading.Thread(target=go, daemon=True)
        th.start()
        th.join(s)
        return th, out
    th, out = waits({"status": "queued"}, 5)
    check("a run of the Artist's own gives up at its term, as before", "no card came free" in str(out.get("e")), out)
    job = {"status": "queued", "patient": True}
    th, out = waits(job, 0.8)
    check("an order's goes on waiting past it, and says why", th.is_alive() and "it needs 20000 MB" in job.get("waiting", ""), (out, job))
    FREE["err"] = "nvidia-smi did not answer: busy"
    time.sleep(1)
    check("  through cards that cannot be read for a while, as MiniMax H3's stage does, and says that", th.is_alive() and "did not answer" in job.get("waiting", ""), (out, job))
    FREE.update(mb=23000, err=None)
    th.join(5)
    check("  and goes when a card has room", out.get("got") == (0, 23000), out)
    FREE["mb"] = 2000
    job = {"status": "queued", "patient": True}
    th, out = waits(job, 0.5)
    job["cancel"] = True
    th.join(5)
    check("  a Stop ends it", isinstance(out.get("e"), lab.Cancelled), out)
    asked = []
    artist.setup(kit=kit, jobs={}, lock=threading.Lock())
    real = artist.draw, artist.read, artist.waiting, frames_job.time.sleep
    ready, artist.qwen_ready = artist.qwen_ready, lambda p: True   # HERESY 3574: a drawing with no painter here is refused before it starts
    busy = [1]

    def draw(body):
        if busy:
            busy.pop()
            raise ValueError("two runs at a time: the next one when one of them ends (2 going)")
        asked.append(body)
        raise ValueError("enough")
    seen = []
    artist.draw = draw
    frames_job.time.sleep = lambda s: seen.append(frames_job.JOBS["w"].get("waiting"))
    V._write(kit, "w", {"name": "w", "title": "w", "seconds": 8, "look": {}, "seed": 1, "shots": [{"t0": 0, "t1": 4, "scene": {}}, {"t0": 4, "t1": 8, "scene": {}}]})

    def drawn(**k):
        frames_job.start(kit, "w", [0, 1], {"0": "a", "1": "b"}, [], **k)
        for _ in range(200):
            if frames_job.JOBS["w"]["state"] != "running":
                break
            real[3](0.01)
    drawn(patient=True)
    check("two runs ahead of it are said as what it waits for", seen == [frames_job.TWO_RUNS], seen)
    check("the order's drawing asks to wait, the room's own does not", asked[-1].get("patient") is True and (drawn(), "patient" not in asked[-1])[1], asked)
    frames_job.time.sleep, artist.qwen_ready = real[3], ready
    artist.draw = real[0]
    src = (HERE / "vg_night.py").read_text(encoding="utf-8")
    check("the night queue asks for it, and says what each stage waits for", "patient=True" in src and "_waits(kit, o, DRAWN)" in src and "for SeedVR2 now" in src)

    print("where the movement is alive")
    F = 24
    S = shot_start.settled
    check("a slow start is skipped", 34 <= S([0.1] * 36 + [3.0] * 60) <= 38, S([0.1] * 36 + [3.0] * 60))
    ramp = [min(4.0, 0.05 * k) for k in range(110)]
    check("a movement that gathers: from half of what it reaches", 35 <= S(ramp) <= 45, S(ramp))
    check("an even one, and one that hardly moves: from the first frame", S([1.2] * 100) == 0 and S([0.05] * 60 + [0.3] * 40) == 0)
    check("one frame's jump is no movement", S([0.1] * 20 + [30] + [0.1] * 30 + [2.0] * 55) >= 46, S([0.1] * 20 + [30] + [0.1] * 30 + [2.0] * 55))
    check("a video of nothing", S([]) == 0 and shot_start.alive(kit / "none.mp4") is None)

    def ff(*a, **k):
        p = subprocess.run(["ffmpeg", "-v", "error", "-y", "-threads", "2", *a], capture_output=True, timeout=120, **k)
        assert p.returncode == 0, p.stderr[-300:]
        return p.stdout

    d = V.shots_dir(kit, "t")
    d.mkdir(parents=True)

    def film(n, still=0.0, frames=107, base=40):
        """A video whose grey says which frame it is; a square in it stands for `still` s, then goes."""
        f = d / f"20261227-0000{n:02d}-000-001.mp4"
        lv = b"".join(bytes([base + k]) * (64 * 36 * 3) for k in range(frames))
        ff("-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "64x36", "-r", "24", "-i", "-", "-c:v", "libx264", "-crf", "4", "-pix_fmt", "yuv420p", str(f), input=lv)
        return f
    go = d / "20261227-000099-000-001.mp4"
    ff("-f", "lavfi", "-i", "color=gray:s=320x180:r=24:d=4.5", "-f", "lavfi", "-i", "color=white:s=60x60:r=24:d=4.5", "-filter_complex", "[0][1]overlay=x='if(lt(t,1.5),20,20+(t-1.5)*70)':y=60",
       "-c:v", "libx264", "-pix_fmt", "yuv420p", str(go))
    a = shot_start.alive(go)
    check("in a real video: a square that stands for a second and a half", 1.4 <= a <= 1.65, a)

    print("the shot, the clip, the reel, the editor's project")
    song = kit / "a.wav"
    ff("-f", "lavfi", "-i", "sine=300:r=24000:d=24", str(song))
    shots = [{"t0": 4.0 * i, "t1": 4.0 * i + 4, "scene": {"shot": f"s{i}"}, "section": "verse", "words": "", "sung": False} for i in range(5)]
    shots[1:2] = [dict(shots[1], t1=6.0), dict(shots[1], t0=6.0)]      # shot 2 shows two seconds of a video of four and a half
    V._write(kit, "t", {"name": "t", "title": "T", "seconds": 20.0, "look": {}, "shots": shots})
    job = lambda f, **k: dict({"out": str(f), "t0": 4.0, "t1": 6.0, "mode": "draft", "seconds_made": 4.417, "alive": 0.5, "width": 704, "height": 1280, "took_s": 340}, **k)   # noqa: E731
    one, two, three = film(1), film(2, base=90), film(3, base=130)
    V.shot_video_set(kit, "t", job(one))
    get = lambda: V.get(kit, "t")["shots"][1]   # noqa: E731
    s = get()
    check("what the measure said is kept with the video; the first take has nothing beside it", s["video_from"]["alive"] == 0.5 and "tries" not in s, s)
    check("measured by itself when the worker's word has none", V.shot_video_set(kit, "t", {k: v for k, v in job(go, t0=16.0, t1=20.0).items() if k != "alive"})["shots"][5]["video_from"]["alive"] == a)
    V.shot_video_off(kit, "t", 5)
    at = V.starts_at
    check("it starts there; never so far that the video ends before the shot", at(s, 4.458) == 0.5 and at(s, 2.2) == 0.2 and at(s, 1.9) == 0 and at(dict(s, start=9), 4.458) == 2.458, at(s, 2.2))
    check("a dissolve keeps its half second, unless he chose the start himself", at(s, 2.7, 2.0, 0.5) == 0.2 and at(dict(s, start=0.6), 2.7, 2.0, 0.5) == 0.6)
    check("filmed to the voice: its lips have their own second, no start moves them", at(dict(s, start=1.0, video_from={"alive": 1.0, "lips": {"t0": 4.0}}), 4.458) == 0
          and (V.film_state(kit, "t", None, film=None), True)[1])

    def grey(f):
        p = ff("-i", str(f), "-vf", "scale=8:8:flags=area,format=gray", "-f", "rawvideo", "-")
        return [sum(p[k:k + 64]) / 64 for k in range(0, len(p), 64)]
    of = {x: grey(x) for x in (one, two, three)}

    def shown(f, at, n, src):
        """Which frame of its video the n frames of a film from `at` begin with: by their mean grey, since the encoder lags on so dark a slope."""
        got, w = sum(grey(f)[at:at + n]) / n, of[src]
        return min(range(len(w) - n + 1), key=lambda k: abs(sum(w[k:k + n]) / n - got))
    near = lambda x, y: abs(x - y) <= 2   # noqa: E731
    V.clip(kit, "t", song, None, {})
    c = V.clip_path(kit, "t")
    check("the clip shows the shot from its half second", near(shown(c, 96, 48, one), 12), shown(c, 96, 48, one))
    kept = json.loads(V.settings_path(c).read_text(encoding="utf-8"))
    check("  and says so in its settings", [x.get("start") for x in kept["videos"]] == [0.5], kept["videos"])
    p = V.shot_start_set(kit, "t", 1, 1.2)
    check("moved by hand: kept in the plan, a step of the history", p["shots"][1]["start"] == 1.2 and p["undo"][-1]["what"] == "start:1" and len(p["undo"]) == 1, p.get("undo"))
    p = V.shot_start_set(kit, "t", 1, 1.4)
    p = V.shot_start_set(kit, "t", 1, 99)
    check("  pressed again and again: one step; never past the video's end", p["shots"][1]["start"] == 2.45 and len(p["undo"]) == 1, (p["shots"][1], len(p["undo"])))
    p = V.shot_start_set(kit, "t", 1, 1.2)
    V.clip(kit, "t", song, None, {})
    check("  the clip obeys", near(shown(c, 96, 48, one), 29), shown(c, 96, 48, one))
    V.clip(kit, "t", song, None, {}, shape="9:16", span={"t0": 1.0, "t1": 18.0, "how": "hand", "section": "", "n": 0})
    r = V.reel_path(kit, "t")
    check("  the reel too", near(shown(r, 72, 48, one), 29), shown(r, 72, 48, one))
    V.clip(kit, "t", song, None, {}, shape="9:16", span={"t0": 4.9, "t1": 19.0, "how": "hand", "section": "", "n": 0})
    check("  and a reel begun inside the shot plays on from there", near(shown(r, 0, 26, one), 51), shown(r, 0, 26, one))
    tl = V.edit_timeline(kit, "t", song)
    clip = next(x for x in tl["otio"]["tracks"]["children"][0]["children"] if x["OTIO_SCHEMA"] == "Clip.1")
    check("  the editor's project: OTIO and EDL from the same frame", clip["source_range"]["start_time"]["value"] == 29 and "00:00:01:05 00:00:03:05 00:00:04:00 00:00:06:00" in tl["edl"], (clip["source_range"], tl["edl"][:400]))
    p = V.history(kit, "t")
    check("  Undo takes it back, Redo again", "start" not in p["shots"][1] and p["step"] == {"undone": "start:1"} and V.history(kit, "t", redo=True)["shots"][1]["start"] == 1.2)
    p = V.shot_start_set(kit, "t", 1, None)
    check("  let go: found by itself again", "start" not in p["shots"][1] and at(p["shots"][1], 4.458) == 0.5)
    check("  no sense is refused, and a shot with no video", refused(lambda: V.shot_start_set(kit, "t", 1, float("nan")), "seconds") and refused(lambda: V.shot_start_set(kit, "t", 0, 1), "no video"))
    q = V.get(kit, "t"); q.pop("exists"); q["shots"][1]["video_from"].pop("alive"); V._write(kit, "t", q)
    check("a video of before the measure starts at its first frame, as it did; asked, it is measured", at(get(), 4.458) == 0 and "alive" in V.shot_start_set(kit, "t", 1, None)["shots"][1]["video_from"])

    print("two takes of a shot")
    V.shot_start_set(kit, "t", 1, 0.8)
    up = d / (one.stem + "-up1080.mp4")
    shutil.copy(one, up)
    V.shot_up_set(kit, "t", one.name, up.name, {"res": 1080})
    V.shot_video_set(kit, "t", job(two, alive=0.2))
    s = get()
    check("filmed again: the new one in sight, the one before beside it, on the disk with its upscale", s["video"] == two.name and s["tries"] == [one.name, two.name] and one.is_file() and up.is_file(), s)
    check("  its start and its upscale are the old one's own, not the new one's", "start" not in s and "video_up" not in s and s["video_from"]["alive"] == 0.2 and s["tries_from"][one.name]["start"] == 0.8, s)
    V.save(kit, "t", {"scenes": [None, {"shot": "another"}]})
    s = V.shot_try(kit, "t", 1, one.name)["shots"][1]
    check("‹ the first again, with its start and its upscale", s["video"] == one.name and s["start"] == 0.8 and s["video_up"] == up.name, s)
    p = V.history(kit, "t")
    check("  an Undo of a scene changes no take in sight", p["shots"][1]["video"] == one.name and p["shots"][1]["scene"]["shot"] != "another" and p["shots"][1]["tries"] == [one.name, two.name], p["shots"][1])
    V.save(kit, "t", {"scenes": [None, {"shot": "a third"}]})
    V.shot_video_set(kit, "t", job(three, alive=0))
    s = get()
    check("filmed a third time: the one in sight stays beside the new one, the other is put aside, not deleted", s["tries"] == [one.name, three.name] and s["video"] == three.name and (d / "off" / two.name).is_file() and not two.is_file(), s)
    p = V.history(kit, "t")
    check("  an Undo of what came before it leaves the film", p["shots"][1]["video"] == three.name and three.is_file() and one.is_file(), p["shots"][1])
    V.shot_video_set(kit, "t", job(three, alive=0))
    check("  the worker's word read twice changes nothing", get()["tries"] == [one.name, three.name])
    V._shot_up_set(kit, "t", one.name, up.name, {"res": 1440})
    check("  an upscale that ends after he chose the other waits with its own", get()["tries_from"][one.name]["video_up_from"] == {"res": 1440} and "video_up" not in get())
    p = V.recut(kit, "t", [[x["t0"], x["t1"]] for x in V.get(kit, "t")["shots"]], list(range(6)))
    check("  a cut elsewhere keeps both", p["shots"][1]["tries"] == [one.name, three.name], p["shots"][1])
    V.clip(kit, "t", song, None, {})
    V.shot_try(kit, "t", 1, one.name)
    V.clip(kit, "t", song, None, {})
    check("  the clip takes the one in sight, from its own start", near(shown(c, 96, 48, one), 19), shown(c, 96, 48, one))
    lips = film(4)
    V.shot_video_set(kit, "t", job(lips, lips={"t0": 4.0, "stem": "x"}))
    s = get()
    check("filmed to the voice after that: its tries stand alone, the takes put aside", s["tries"] == [lips.name] and s["video"] == lips.name and "start" not in s and "alive" not in s["video_from"] and (d / "off" / one.name).is_file(), s)
    check("  and no hand moves its start", refused(lambda: V.shot_start_set(kit, "t", 1, 1), "its voice"))
    check("the Library's cards know which film holds a shot of MiniMax H3's", [x.get("h3") for x in V.clips_index(kit)["t"]] == [True, True], V.clips_index(kit))
    video_gone.forget(kit, ["t"])
    check("deleted with the take: every take of every shot, the ones aside too", not d.exists() and not V.get(kit, "t")["exists"], list(d.rglob("*")) if d.exists() else "")

    print("the writer's threads")
    T = writer_llm.threads
    check("a quiet machine: half of all, as before", T(60, 64) == 32 and T(4, 4) == 2)
    check("a busy one: what is free, and never fewer than an eighth", T(14.4, 64) == 14 and T(1, 64) == 8 and T(0, 4) == 2)
    check("it reads the machine itself", 2 <= T() <= max(2, (os.cpu_count() or 4) // 2))

    print("the time promised")
    new = Path(tempfile.mkdtemp(dir=kit))
    vg_film._TOOK.clear()
    vg_film.CARDS = lambda: ["NVIDIA GeForce RTX 3090"]
    check("a 3090 with nothing made: what was measured on one", vg_film.per(new) == {"words": 65, "hero": 100, "draft": 340, "how": "3090", "card": "NVIDIA GeForce RTX 3090", "slower": 1.0}, vg_film.per(new))
    for names, how, k in ((["NVIDIA GeForce RTX 3060"], "card", 2.8), (["NVIDIA RTX A5000", "NVIDIA GeForce RTX 3090"], "card", 1.3), (["NVIDIA GeForce RTX 4090"], "card", 1.0), (["NVIDIA A100-SXM4-40GB"], "card", 1.0), ([], "3090", 1.0)):
        vg_film._TOOK.clear()
        vg_film.CARDS = lambda names=names: names
        q = vg_film.per(new)
        check(f"  {', '.join(names) or 'no card read'}: {k} times, never a promise to be quicker", (q["how"], q["slower"], q["draft"]) == (how, k, round(340 * k)), q)
    vg_film._TOOK.clear()
    vg_film.CARDS = lambda: ["NVIDIA GeForce RTX 3060"]
    V._write(new, "a", {"name": "a", "shots": [{"t0": 0, "t1": 4, "video": f"2026122{k}-000000-000-000.mp4", "video_from": {"mode": "draft", "took_s": t, "width": w, "height": h}} for k, (t, w, h) in enumerate(((680, 704, 1280), (102, 832, 480)))]})
    q = vg_film.per(new)
    check("its own drafts are better than any table, the small ones of old left out; the pictures by the same pace", (q["draft"], q["words"], q["how"]) == (680, 130, "own"), q)
    vg_film._TOOK.clear()
    rd = new / "artist" / "20261227-000000-aaaa"
    rd.mkdir(parents=True)
    (rd / "run.json").write_text(json.dumps({"by": "videographer", "status": "done", "painter": frames_job.POLISH, "took": 30 + 2 * 18 + 65, "batch": [{"ref": "r"}, {"ref": "r"}, {"prompt": "x"}]}), encoding="utf-8")
    q = vg_film.per(new)
    check("  the pictures by its own runs once there are any", (q["words"], q["hero"], q["draft"]) == (65, 100, 680), q)
    src = (HERE / "lab.py").read_text(encoding="utf-8")
    check("the lab asks and answers for them", all(x in src for x in ('"/video/shot-start"', "per=vg_film.per(KIT)", "vg_film.CARDS = film_cards")))
finally:
    shutil.rmtree(kit, ignore_errors=True)
print(f"\ntest_film_left_3543  {n_ok} ok, {len(bad)} failed")
sys.exit(1 if bad else 0)
