#!/usr/bin/env python3
"""HERESY 3517: the trial of lips to the voice, for a free 24 GB card (nothing of the Studio runs this by itself): MiniMax H3 with the song's own clean voice
held in the shot's sound (h3rt, shoot(voice=…)), on phrases of our own takes and a singer the Artist paints from words; nobody's face.

  --try    one phrase: three seeds to the voice, the first seed without it beside them, then the first again at 704 x 1280. A painting and five films,
           about half an hour on a 3090 (reckoned from this room's own drafts, not measured)
  (none)   the whole trial, 3½ to 4 hours: up to six phrases (Russian, Ukrainian, English; the slowest and the quickest line of each) x three seeds at
           480 x 832, (a) to the voice, (b) the same seed without it, (c) to the voice with no words in the prompt; then a seed of each at 28 steps
  --best   PHRASE:SEED …, chosen by eye from the ones above, again at 704 x 1280 (into the same --from DIR)

Each film gets the song under it, and a sheet that plays (a), (b) and (c) side by side. Judged by eye: lips to the voice are opened (h3_shots.LIPS_OPEN)
when at least four phrases of six have one good take in three. A mouth that leads the sound by a steady few frames is said, and a shift is added then.

  .venv/bin/python lab/lips_probe.py --dry [--try]             the phrases, the voices cut, the prompts and the files checked (no card)
  .venv/bin/python lab/lips_probe.py --gpu 1 [--try]           into tmp/lips-DATE/; --from DIR goes on where it stopped
  --take NAME --t0 SECONDS                                     a phrase of one's own (a take with its voice split and its lines timed)"""
import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import take_audio  # noqa: E402
import winx  # noqa: E402
TAKES = {"ru": "20261203-233033-4-6b", "en": "20261118-093125-neon-rivers-running-through-the-night", "uk": ""}   # "": the first take in that language with its voice split
SEEDS = (351701, 351702, 351703)
FAST, FULL = (480, 832), (704, 1280)
WHO = {"man": "a man of forty-five with a short dark beard and grey temples, a plain linen shirt", "woman": "a woman of forty with short dark hair, a plain linen shirt"}
SCENE = ("Close-up of {who}, singing into the evening light, the face straight to the camera, the mouth open on a vowel, lips and teeth clearly visible, a dim plain wall behind. "
         "One single still frame of a music video: one scene, one place, no text.")
SHOT = "{who} sings, the face straight to the camera, the head almost still.\nCamera: close-up, still\nLight and colour: soft evening light from the left"
STEP_S = {FAST: 13, FULL: 45}                            # seconds a step on a 3090, from this room's own drafts (8 steps: 102 s and about 400 s)


def timing(name):
    f = ROOT / "lab/cache" / f"{name}.timing.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}


def usable(name):
    """(the voice's file, the lines timed by the word that one pass holds) of a take."""
    import h3_shots
    stem = h3_shots.vocal(ROOT / "outputs" / name)
    rows = [r for r in timing(name).get("rows") or [] if not r.get("guessed") and r.get("tt") and all(r["tt"]) and 2.2 <= r["end"] - r["start"] <= 5.0]
    return stem, rows


def take_in(lang):
    if TAKES.get(lang):
        return TAKES[lang]
    for f in sorted((ROOT / "lab/cache").glob("*.timing.json")):
        n = f.name[:-len(".timing.json")]
        if (ROOT / "outputs" / n).is_dir() and timing(n).get("language") == lang and usable(n)[0] and usable(n)[1]:
            return n
    return ""


def phrases(small, take, t0):
    """[{id, take, t0, t1, words, lang, stem, who}], and what is missing, in words."""
    import h3_shots
    out, gone = [], []

    def add(name, r, tag):
        stem, _ = usable(name)
        T = timing(name)
        t1 = min(r["end"] + 0.3, r["start"] - 0.15 + h3_shots.LIPS_FRAMES / 24)
        a = max(0.0, r["start"] - 0.15)
        said = h3_shots.words_between(T["rows"], a, t1)
        style = json.loads((ROOT / "outputs" / name / "request.json").read_text(encoding="utf-8")).get("style", "").lower()
        out.append({"id": f"p{len(out) + 1}-{tag}", "take": name, "t0": round(a, 3), "t1": round(t1, 3), "words": said, "lang": h3_shots.tongue(T.get("language"), said), "stem": str(stem),
                    "who": "woman" if "female" in style else "man"})
    if take:
        stem, rows = usable(take)
        if not stem:
            return [], [f"{take}: its voice is not split from the song (Refiner → Stems)"]
        r = min(rows, key=lambda r: abs(r["start"] - (t0 if t0 is not None else rows[0]["start"])), default=None)
        if r is None:
            return [], [f"{take}: no line timed by the word that one pass holds"]
        add(take, r, "own")
        return out, gone
    for lang in ("ru",) if small else ("ru", "uk", "en"):
        name = take_in(lang)
        stem, rows = usable(name) if name else (None, [])
        if not stem or not rows:
            gone.append(f"no take in «{lang}» with its voice split and its lines timed: split one first (Refiner → Stems)")
            continue
        pace = sorted(rows, key=lambda r: len(r["text"]) / (r["end"] - r["start"]))
        add(name, pace[0], lang + "-slow")
        if not small and len(pace) > 1:
            add(name, pace[-1], lang + "-quick")
    return out, gone


def plan(ps, small):
    """The films: [{id, phrase, seed, way, size, steps}]."""
    out = []
    for p in ps:
        for k, seed in enumerate(SEEDS):
            for way in ("voice", "none", "silent-words"):
                if small and (way == "silent-words" or (way == "none" and k)):
                    continue
                out.append({"phrase": p["id"], "seed": seed, "way": way, "size": FAST, "steps": 8})
        out.append({"phrase": p["id"], "seed": SEEDS[0], "way": "voice", "size": FULL if small else FAST, "steps": 8 if small else 28})
    return [dict(x, id=f"{x['phrase']}-{x['way']}-s{x['seed']}-{x['size'][0]}x{x['size'][1]}-{x['steps']}") for x in out]


def prompt(p, way):
    import h3_shots
    scene = SHOT.format(who=WHO[p["who"]])
    if way == "none":
        return scene
    lead = h3_shots.LIPS_LEAD + (f"<d>{'[' + p['lang'] + '] ' if p['lang'] else ''}{p['words']}</d>" if way == "voice" else "a song")
    return lead + "\n" + scene


def reckon(todo):
    return sum(STEP_S[tuple(x["size"])] * x["steps"] + 30 for x in todo) / 60 + 4


def film(out, gpu):
    """In the Artist's environment: MiniMax H3 loaded once, every film not made yet, one after another."""
    os.environ.update(CUDA_DEVICE_ORDER="PCI_BUS_ID", CUDA_VISIBLE_DEVICES=str(gpu), HF_HUB_OFFLINE="1")
    os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")
    import torch
    import paths
    from h3rt.runtime import H3
    job = json.loads((out / "probe.json").read_text(encoding="utf-8"))
    ps = {p["id"]: p for p in job["phrases"]}
    h3 = H3(paths.at(paths.VIDEO_H3, ROOT), device="cuda:0", offload=0.7, status=lambda s: print(s, flush=True)).load()
    for k, x in enumerate(job["films"]):
        to = out / (x["id"] + ".mp4")
        if to.is_file():
            continue
        p, t0 = ps[x["phrase"]], time.time()
        torch.cuda.reset_peak_memory_stats()
        h3.shoot(x["prompt"], out / "being-made.mp4", width=x["size"][0], height=x["size"][1], frames=124, steps=x["steps"], seed=x["seed"], first=str(out / f"singer-{p['who']}.png"),
                 **({} if x["way"] == "none" else {"voice": str(out / (p["id"] + ".wav"))}))
        (out / "being-made.mp4").replace(to)
        print(f"{k + 1} of {len(job['films'])} · {x['id']} · {time.time() - t0:.0f} s · the card held {torch.cuda.max_memory_allocated() / 2 ** 30:.1f} GB", flush=True)


def show(out):
    """The song under each film, and the ways of a phrase side by side, a row a seed."""
    job = json.loads((out / "probe.json").read_text(encoding="utf-8"))
    (out / "watch").mkdir(exist_ok=True)
    made = []
    for p in job["phrases"]:
        sound = ["-ss", str(p["t0"]), "-t", "5.17", "-i", str(take_audio.need(ROOT / "outputs" / p["take"]))]
        for x in [x for x in job["films"] if x["phrase"] == p["id"] and (out / (x["id"] + ".mp4")).is_file()]:
            to = out / "watch" / (x["id"] + ".mp4")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(out / (x["id"] + ".mp4")), *sound, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", str(to)], check=True)
        rows = {}
        for x in job["films"]:
            if x["phrase"] == p["id"] and x["steps"] == 8 and tuple(x["size"]) == FAST and (out / (x["id"] + ".mp4")).is_file():
                rows.setdefault(x["seed"], []).append(out / (x["id"] + ".mp4"))
        tiles = [f for r in rows.values() for f in r] if job["small"] else [f for r in rows.values() if len(r) == 3 for f in r]
        across = len(tiles) if job["small"] else 3
        if len(tiles) > 1:
            grid = "|".join(f"{k % across * 480}_{k // across * 832}" for k in range(len(tiles)))
            to = out / "watch" / f"side-by-side-{p['id']}.mp4"
            subprocess.run(["ffmpeg", "-v", "error", "-y", *[a for f in tiles for a in ("-i", str(f))], *sound, "-filter_complex", "".join(f"[{k}:v]" for k in range(len(tiles))) + f"xstack=inputs={len(tiles)}:layout={grid}[v]",
                            "-map", "[v]", "-map", f"{len(tiles)}:a", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", str(to)], check=True)
            made.append(f"{to}\n    " + " · ".join(f.stem.split("-", 2)[2].rsplit("-", 2)[0] for f in tiles) + f"\n    «{p['words']}»")
    print("\nto watch, with the song:\n" + "\n".join(made) + f"\nand each alone in {out / 'watch'}")


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--gpu")
    a.add_argument("--dry", action="store_true")
    a.add_argument("--try", dest="small", action="store_true")
    a.add_argument("--best", nargs="+", metavar="PHRASE:SEED")
    a.add_argument("--take")
    a.add_argument("--t0", type=float)
    a.add_argument("--from", dest="src")
    a.add_argument("--film", help=argparse.SUPPRESS)
    a.add_argument("--show")
    o = a.parse_args()
    if o.film:
        return film(Path(o.film), o.gpu)
    if o.show:
        return show(Path(o.show))
    import h3_shots
    out = Path(o.src) if o.src else ROOT / "tmp" / ("lips-" + time.strftime("%Y%m%d-%H%M"))
    old = out / "probe.json"
    if old.is_file():
        job = json.loads(old.read_text(encoding="utf-8"))
        if o.best:
            for b in o.best:
                ph, seed = b.split(":")
                x = {"phrase": next(p["id"] for p in job["phrases"] if p["id"].startswith(ph)), "seed": int(seed), "way": "voice", "size": FULL, "steps": 8}
                x["id"] = f"{x['phrase']}-voice-s{seed}-{FULL[0]}x{FULL[1]}-8"
                x["prompt"] = prompt(next(p for p in job["phrases"] if p["id"] == x["phrase"]), "voice")
                if x["id"] not in [y["id"] for y in job["films"]]:
                    job["films"].append(x)
    else:
        ps, gone = phrases(o.small, o.take, o.t0)
        for g in gone:
            print("missing · " + g)
        if not ps:
            raise SystemExit(1)
        job = {"small": o.small or bool(o.take), "phrases": ps, "films": [dict(x, prompt=prompt(next(p for p in ps if p["id"] == x["phrase"]), x["way"])) for x in plan(ps, o.small or bool(o.take))]}
        out.mkdir(parents=True, exist_ok=True)
        old.write_text(json.dumps(job, ensure_ascii=False, indent=1), encoding="utf-8")
    for p in job["phrases"]:
        if not (out / (p["id"] + ".wav")).is_file():
            h3_shots.cut_voice(p["stem"], p["t0"], out / (p["id"] + ".wav"))
        print(f"{p['id']} · {p['take']} · {p['t0']}–{p['t1']} s · {p['lang'] or 'its language unknown'} · {p['who']} · «{p['words']}»")
    ready, todo = h3_shots.ready(ROOT), [x for x in job["films"] if not (out / (x["id"] + ".mp4")).is_file()]
    print(f"\n{len(todo)} films to make, about {reckon(todo) / 60:.1f} h on a 3090; MiniMax H3: " + ("here" if ready["ready"] else "MISSING " + ", ".join(ready["missing"])))
    if o.dry:
        print("\nthe first prompt\n" + job["films"][0]["prompt"] + "\n\nthe singer's\n" + SCENE.format(who=WHO[job["phrases"][0]["who"]]) + f"\n\n{out}")
        return None
    if not ready["ready"]:
        raise SystemExit(1)
    if o.gpu is None:
        raise SystemExit("--gpu N: which card (or --dry)")
    import frames_job
    from hero2_probe import paint                        # the Artist's own painter, outside the Studio's queue
    for who in dict.fromkeys(p["who"] for p in job["phrases"]):
        if not (out / f"singer-{who}.png").is_file():
            d = out / f"painting-{who}"
            d.mkdir(exist_ok=True)
            import artist_loras
            loras = artist_loras.chosen(ROOT, frames_job.WORDS, frames_job._real(ROOT))
            got = paint(o.gpu, d, frames_job.WORDS, [{"n": 1, "prompt": SCENE.format(who=WHO[who]), "seed": SEEDS[0]}], "9:16", strength=0.6, **({"loras": loras} if loras else {}))
            if not got["pictures"].get("1"):
                raise SystemExit("the singer was not painted: the content filter kept the picture back; another seed is wanted")
            (d / got["pictures"]["1"]).replace(out / f"singer-{who}.png")
    r = subprocess.run([str(winx.venv_python(ROOT, ".venv-art")), "-u", str(HERE / "lips_probe.py"), "--film", str(out), "--gpu", str(o.gpu)], check=False)
    show(out)
    return r.returncode


if __name__ == "__main__":
    sys.exit(main())
