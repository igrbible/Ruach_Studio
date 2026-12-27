#!/usr/bin/env python3
"""HERESY 3517: lips to the voice, without a card. The sampler itself with a stand-in transformer: the voice's rows the same from the first step to the last,
their time held at 1.0 (clean), the picture's noise the same with a voice and without; without one, the sound sampled as ever. The voice cut at the
sample from the take's own stem, silence past its end; the words and the language said to H3; what is refused; three jobs on one card; the tries kept in
the shot, one in sight, none deleted; a cut that moved: the video from its own second of the song, else the picture. A studio of its own in a temporary
folder. The processor only, about half a minute.
  .venv/bin/python lab/test_lips_3517.py"""
import json
import shutil
import subprocess
import sys
import tempfile
import time
import types
import wave
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np  # noqa: E402
import soundfile as sf  # noqa: E402
import torch  # noqa: E402
import h3_queue  # noqa: E402
import h3_shots as S  # noqa: E402
import videographer as v  # noqa: E402
from h3rt.minimax_h3 import packing  # noqa: E402
from h3rt.minimax_h3.pipeline import MiniMaxH3Pipeline  # noqa: E402

bad, n_ok = [], 0


def check(name, ok, got=""):
    global n_ok
    n_ok += bool(ok)
    print(("  ok    " if ok else "  FAIL  ") + name + ("" if ok else "  (" + str(got)[:600] + ")"), flush=True)
    if not ok:
        bad.append(name)


def refused(fn, words, kind=ValueError):
    try:
        fn()
    except kind as e:
        return words in str(e)
    return False


print("the sampler")


class Model:
    """What the sampler asks of the runtime; its transformer answers a velocity made of what it was given, and keeps it."""
    device_torch, torch_dtype, max_text_length = torch.device("cpu"), torch.float32, 512

    def __init__(self):
        self.seen = []

    def transformer(self, hidden_states, audio_hidden_states, row_timesteps, audio_indices, video_indices, **k):
        self.seen.append((hidden_states.clone(), audio_hidden_states.clone(), row_timesteps[0, audio_indices].clone(), row_timesteps[0, video_indices].clone()))
        return hidden_states * 0.5, audio_hidden_states * 0.25 + 0.1

    def _pdd_weights(self, a, b=None):
        return None

    def encode_keyframe_latents(self, frame):
        return torch.zeros(1, 24, 1, frame.shape[-2] // 16, frame.shape[-1] // 16)

    def decode_latents(self, lat):
        return torch.zeros(1, 3, 22, 8, 8)

    def decode_audio_latents(self, lat):
        self.sound = lat.clone()
        return torch.zeros(2, 1, 100)


def run(voice=None, **k):
    m = Model()
    emb = types.SimpleNamespace(text_embeds=[torch.zeros(4, 8)], text_token_tags=[torch.ones(4)])
    out = MiniMaxH3Pipeline(m)(emb, height=64, width=64, num_frames=22, num_inference_steps=4, generator=torch.manual_seed(5), **({"voice_latents": voice} if voice is not None else {}), **k)
    return m, out


a_lat = packing.audio_latent_num_frames(22)
voice = torch.randn(1, 2, 32, a_lat, generator=torch.Generator().manual_seed(1))
m1, _ = run(voice, with_audio=False)
rows = packing.pack_audio_latents(voice)
check("the voice's rows are the very same at every step", len(m1.seen) == 4 and all(torch.equal(a, rows) for _, a, _, _ in m1.seen))
check("their time is 1.0, clean, at every step; the picture's runs from noise", all(bool((t == 1.0).all()) for _, _, t, _ in m1.seen) and float(m1.seen[0][3][0]) == 0.0 and float(m1.seen[-1][3][0]) > 0)
m0, out0 = run()
check("the picture begins from the same noise with a voice and without", torch.equal(m0.seen[0][0], m1.seen[0][0]))
sig = packing.remap_sigma(packing.build_sigma_schedule(4, packing.VIDEO_SIGMA_SHIFT), packing.VIDEO_SIGMA_SHIFT, packing.AUDIO_SIGMA_SHIFT)
x, good = m0.seen[0][1], True
for i in range(3):                                       # the released step, by hand
    d = x + sig[i] * (x * 0.25 + 0.1)
    r = sig[i + 1] / sig[i]
    x = r * x + (1 - r) * d
    good = good and torch.allclose(x, m0.seen[i + 1][1], atol=1e-5) and abs(float(m0.seen[i][2][0]) - (1 - float(sig[i]))) < 1e-6
check("without one the sound is sampled as ever, and decoded", good and out0["audio"] is not None and not torch.equal(m0.seen[0][1], m0.seen[1][1]))
check("a voice of another length is refused", refused(lambda: run(voice[..., :-1]), "this shot takes"))
src = (HERE / "h3rt/runtime.py").read_text(encoding="utf-8")
from h3rt import runtime as RT  # noqa: E402
rt = RT.H3.__new__(RT.H3)
rt.fast, rt.device_torch, rt.sample_audio = False, torch.device("cpu"), True
rt.audio_vae = types.SimpleNamespace(encode=lambda w: torch.stack([w[c, 0].reshape(-1, 800)[:, :32].T for c in range(2)]))
kit = Path(tempfile.mkdtemp(prefix="claude-lips-"))
real = subprocess.run
try:
    pcm = (np.stack([np.arange(40000) % 1000, -(np.arange(40000) % 1000)], 1)).astype("<i2")
    with wave.open(str(kit / "v.wav"), "wb") as w:
        w.setparams((2, 2, 32000, 0, "NONE", "")); w.writeframes(pcm.tobytes())
    lat = rt.voice_latents(kit / "v.wav", 124)
    check("the runtime: left and right each encoded, silence after the voice's end", tuple(lat.shape) == (1, 2, 32, 207) and torch.allclose(lat[0, 1], -lat[0, 0]) and float(lat[0, 0, 5, 0]) == 5 / 32768 and float(lat[0, 0, :, 60:].abs().max()) == 0, lat.shape)
    with wave.open(str(kit / "m.wav"), "wb") as w:
        w.setparams((1, 2, 48000, 0, "NONE", "")); w.writeframes(b"\0\0")
    check("  a WAV of another kind refused", refused(lambda: rt.voice_latents(kit / "m.wav", 124), "stereo, 32 kHz"))
    rt.prompt_embeds = lambda *a: None
    check("  a shot past one pass refused before it is begun", refused(lambda: rt.shoot("x", kit / "o.mp4", width=1280, height=704, frames=243, voice=kit / "v.wav"), "one pass"))
    check("  no sound of H3's own beside a voice; the worker hands the voice on", "and voice is None" in src and 'spec.get("voice")' in (HERE / "h3_worker.py").read_text())

    print("the voice, the words")
    n = "t"
    take = kit / "outputs" / n
    (take / "derived/stems-vocals").mkdir(parents=True)
    rate = 48000
    y = np.zeros((rate * 20, 2), "f4")
    y[int(9.0 * rate)] = 0.9                             # a click at the ninth second
    sf.write(str(take / "derived/stems-vocals/vocals.flac"), y, rate, subtype="PCM_24")
    S.cut_voice(S.vocal(take), 8.5, kit / "cut.wav")
    c, r = sf.read(str(kit / "cut.wav"))
    check("cut at the sample: the click where it was, half a second in", r == 32000 and c.shape == (165333, 2) and abs(int(np.argmax(np.abs(c[:, 0]))) - 16000) <= 1, (c.shape, int(np.argmax(np.abs(c[:, 0])))))
    S.cut_voice(S.vocal(take), 18.0, kit / "end.wav")
    c, _ = sf.read(str(kit / "end.wav"))
    check("  past the song's end: silence, the same length", c.shape == (165333, 2) and not c[64100:].any())
    (take / "derived/stems-eight").mkdir()
    sf.write(str(take / "derived/stems-eight/lead_vocal.flac"), y, rate)
    check("the lead alone before the voices together", S.vocal(take).name == "lead_vocal.flac" and S.vocal(kit) is None)
    rows = [{"text": "we rise again tonight", "start": 8.0, "end": 10.0, "tt": [[8.0, 8.4], [8.4, 8.9], [9.0, 9.4], [9.5, 10.0]]}, {"text": "и ветер гонит волны", "start": 10.5, "end": 13.0, "tt": [None] * 4},
            {"text": "far away", "start": 20.0, "end": 21.0}]
    check("exactly the words sung in the shot: by the word where they are timed, else by the line", S.words_between(rows, 8.5, 13.5) == "rise again tonight и ветер гонит волны" and S.words_between(rows, 14, 19) == "")
    check("the language: as heard, else by its letters", (S.tongue("ru", "x"), S.tongue("auto", "вітер їде"), S.tongue("", "ён ішоў"), S.tongue("auto", "ветер"), S.tongue(None, "שלום"), S.tongue("auto", "wind")) == ("Russian", "Ukrainian", "Belarusian", "Russian", "Hebrew", ""))

    print("asked for")
    from PIL import Image
    plan = {"name": n, "title": "a test", "seconds": 20, "look": {}, "seed": 1, "format": "9:16", "shots": [
        {"t0": 0.0, "t1": 8.0, "sung": True, "words": "long", "scene": {}}, {"t0": 8.0, "t1": 13.0, "sung": True, "words": "we rise again tonight / и ветер гонит волны", "scene": {"shot": "he sings"}},
        {"t0": 13.0, "t1": 17.0, "sung": False, "words": "", "scene": {}}, {"t0": 17.0, "t1": 20.0, "sung": True, "words": "end", "scene": {}}]}
    v._write(kit, n, plan)
    pic = kit / "p.png"
    Image.new("RGB", (1080, 1920), (90, 60, 40)).save(pic)
    for i in range(3):
        v.frame_set(kit, n, i, pic, "disk")
    S.not_here = lambda k: ""
    ask = lambda i, stem="", **k: S.shoot_lips(kit, n, i, "he sings\nCamera: close", rows, "auto", S.vocal(take) if stem == "" else stem, [1], **k)   # noqa: E731
    check("closed as shipped: refused", not S.LIPS_OPEN and refused(lambda: ask(1), "not open yet"))
    S.LIPS_OPEN = True
    check("refused, each with its reason: no picture, nothing sung, too long, no voice", refused(lambda: ask(3), "no picture") and refused(lambda: ask(2), "nothing is sung") and refused(lambda: ask(0), "5.17 s") and refused(lambda: ask(1, None), "its stems first"))
    started = []
    S._spawn = lambda k, g, m: (started.append(g), (S._root(k) / f"gpu{g}-h3").mkdir(parents=True, exist_ok=True), (S._root(k) / f"gpu{g}-h3/worker.json").write_text(json.dumps({"status": "loading", "pid": 0, "gpu": g, "at": time.time()})))
    js = ask(1)
    files = sorted((S._root(kit) / "gpu1-h3").glob("t--001--*.json"))
    specs = [json.loads(f.read_text()) for f in files]
    check("three jobs, three seeds, on one card and kept to it", len(js) == 3 == len(files) and len({j["seed"] for j in specs}) == 3 and started == [1] and all(h3_queue.capped(f) for f in files), specs)
    j = specs[0]
    check("one pass, the plan's shape, its picture first, the voice beside it", j["frames"] == 124 and (j["width"], j["height"]) == (704, 1280) and j["steps"] == 8 and j["first"] and Path(j["voice"]).is_file() and j["lips"] == {"t0": 8.0, "stem": "stems-eight/lead_vocal.flac"}, j)
    check("the prompt: the mouth, real time and the very words first, then the shot's own", j["prompt"] == S.LIPS_LEAD + "<d>[Russian] we rise again tonight и ветер гонит волны</d>\nhe sings\nCamera: close", j["prompt"])

    print("the tries")
    vids = []

    def made(spec, lips=True, secs=5.1667):
        o = Path(spec["out"])
        o.parent.mkdir(exist_ok=True)
        real(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"testsrc2=s=90x160:r=24:d={secs}", "-pix_fmt", "yuv420p", str(o)], check=True)
        vids.append(o.name)
        return v.shot_video_set(kit, n, dict(spec, took_s=300, **({} if lips else {"lips": None})))
    old = dict(js[0], out=str(v.shots_dir(kit, n) / "20261226-000000-000-001.mp4"))
    made(old, lips=False)
    p = made(specs[0])["shots"][1]
    check("the first to come is seen, the video before it put off, kept", p["video"] == vids[1] and p["tries"] == [vids[1]] and p["video_from"]["lips"]["t0"] == 8.0 and (v.shots_dir(kit, n) / "off" / vids[0]).is_file(), p)
    v.save(kit, n, {"brief": "an idea"})
    made(specs[1])
    v.history(kit, n)
    p = made(specs[2])["shots"][1]
    check("the others wait beside it, the one in sight stays; an Undo of something else between them loses none", p["tries"] == vids[1:] and p["video"] == vids[1] and all((v.shots_dir(kit, n) / f).is_file() for f in vids[1:]))
    up = Path(vids[1]).stem + "-up1080.mp4"
    shutil.copyfile(v.shots_dir(kit, n) / vids[1], v.shots_dir(kit, n) / up)
    v.shot_up_set(kit, n, vids[1], up, {"res": 1080})
    p = v.shot_try(kit, n, 1, vids[3])["shots"][1]
    check("another in sight: its own seed, no upscale of the other's", p["video"] == vids[3] and p["video_from"]["seed"] == specs[2]["seed"] and "video_up" not in p and "undo" in v.get(kit, n))
    p = v.shot_try(kit, n, 1, vids[1])["shots"][1]
    check("  and back, with its upscale", p["video"] == vids[1] and p["video_up"] == up and refused(lambda: v.shot_try(kit, n, 1, vids[0]), "no such try"))
    for f in files:
        f.unlink()
    import os
    for w in (S._root(kit) / "voice").glob("*.wav"):
        os.utime(w, (time.time() - 60,) * 2)
    S.cancel(kit, n)
    check("no shot needs the voice's cut any more: it goes", not list((S._root(kit) / "voice").glob("*.wav")))

    print("the cut moves")
    wav = kit / "song.wav"
    sf.write(str(wav), np.zeros((20 * 8000, 1), "f4"), 8000)

    def clip():
        cmds.clear()
        v.clip(kit, n, wav)
        k = json.loads(v.settings_path(v.clip_path(kit, n)).read_text())
        return k, [c for c in cmds if "ffmpeg" in c and any(str(x).endswith((vids[1], up)) for x in c)]
    cmds = []
    v.subprocess = types.SimpleNamespace(**{k: getattr(subprocess, k) for k in ("PIPE", "Popen", "TimeoutExpired", "SubprocessError")}, run=lambda c, **k: cmds.append(list(c)) or real(c, **k))
    k, c = clip()
    check("as filmed: the clip takes it from its first frame", k["live"] == 1 and "lips_moved" not in k and "trim=" not in " ".join(c[0]), c)
    cuts = [[0, 8.0], [8.0, 9.0], [9.0, 13.0], [13.0, 17.0], [17.0, 20.0]]
    q = v.recut(kit, n, [[0, 9.0], [9.0, 13.0], [13.0, 17.0], [17.0, 20.0]], [0, 1, 2, 3], rows)
    s = q["shots"][1]
    k, c = clip()
    check("begun a second later: the video stays, all three tries, and starts a second in", s["video"] == vids[1] and s["tries"] == vids[1:] and "trim=start_frame=24," in " ".join(c[0]) and k["live"] == 1 and k["videos"][0]["stretch"] == 1.0, c)
    tl = v.edit_timeline(kit, n, wav)["otio"]["tracks"]["children"][0]["children"]
    one = [x for x in tl if x["OTIO_SCHEMA"] == "Clip.1" and not x["metadata"]["ruach"]["still"]][0]
    check("  the editor's project the same", one["source_range"]["start_time"]["value"] == round(1.0 * tl[0]["source_range"]["duration"]["rate"]), one["source_range"])
    r = v.clip(kit, n, wav, span={"t0": 10.0, "t1": 15.5}, rows=rows, shape="16:9")
    k = json.loads(v.settings_path(v.reel_path(kit, n, "16:9")).read_text())
    check("  a reel cut inside it: from its own second too", k["live"] == 1 and any("trim=start_frame=48," in " ".join(map(str, x)) for x in cmds))
    v.recut(kit, n, [[0, 7.0], [7.0, 13.0], [13.0, 17.0], [17.0, 20.0]], [0, 1, 2, 3], rows)
    s = v.get(kit, n)["shots"][1]
    k, c = clip()
    check("begun before it was filmed from: its picture in the clip, and said; the video is not lost", k["live"] == 0 and k["lips_moved"] == [1] and s["video"] == vids[1] and (v.shots_dir(kit, n) / vids[1]).is_file(), k)
    v.history(kit, n); q = v.history(kit, n)
    check("Undo, twice: as filmed, its tries with it", q["shots"][1]["t0"] == 8.0 and q["shots"][1]["tries"] == vids[1:] and clip()[0]["live"] == 1)
    p = v.shot_video_off(kit, n, 1)["shots"][1]
    check("taken off: the shot has none, every try kept aside", not any(k in p for k in v.MADE) and all((v.shots_dir(kit, n) / "off" / f).is_file() for f in vids[1:]) and (v.shots_dir(kit, n) / "off" / up).is_file(), p)
    p = made(specs[0])
    p = made(dict(specs[1], out=str(v.shots_dir(kit, n) / "20261226-010000-000-001.mp4")), lips=False)["shots"][1]
    check("filmed anew without the voice: the tries off, kept", p["video"].startswith("20261226-010000") and "tries" not in p and (v.shots_dir(kit, n) / "off" / vids[1]).is_file(), p)
    src = (HERE / "lab.py").read_text(encoding="utf-8")
    check("the lab's routes", all(x in src for x in ('"/video/shot-try"', "lips_shoot(name, data, cards)", '"lips": h3_shots.LIPS_OPEN')))
finally:
    shutil.rmtree(kit, ignore_errors=True)
print(f"\ntest_lips_3517  {n_ok} ok, {len(bad)} failed" + (": " + "; ".join(bad) if bad else ""))
sys.exit(1 if bad else 0)
