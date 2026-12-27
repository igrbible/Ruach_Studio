#!/usr/bin/env python3
"""HERESY 3515: the ready looks' own trial and pictures, for a free 24 GB card (nothing of the Studio runs this by itself). Each look (video_worlds.py) painted
by Qwen-Image 2512 on four fixed scenes and two seeds, through the very wording the room gives the Artist (video.js picturePromptOf, «One place per
frame»): the place alone; an adult singer in medium close-up; hands on an instrument; a wide shot with a figure. 96 pictures, about 1.6 hours on a 3090
(reckoned from a minute a picture, not measured). A look passes when its place is known at once in 7 of its 8, with no lettering, no split screen and no
neon; one that fails gets new words in video_worlds.py and is painted again.

  .venv/bin/python lab/worlds_paint.py --dry                       what would be painted (no card)
  .venv/bin/python lab/worlds_paint.py --gpu 2 [stage rain …]      paint them (all twelve when none is named) into tmp/worlds-DATE/, a sheet a look
  .venv/bin/python lab/worlds_paint.py --keep shore 14 --from tmp/worlds-DATE     picture 14 becomes the look's own: worlds/shore.jpg, its day in tried.json"""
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
import winx  # noqa: E402
import video_worlds as W  # noqa: E402

WHO = "a woman of forty with short dark hair, a plain linen shirt and a grey wool coat"
SCENES = (("the place", "The place itself, empty and waiting.", "", "wide shot, eye level", "as the place gives it"),
          ("the singer", "The singer sings with half-closed eyes, turned a little from the camera.", WHO, "medium close-up, 50 mm", "as the place gives it, soft on the face"),
          ("the hands", "Her hands on the strings of an old acoustic guitar.", WHO, "close-up, shallow depth of field", "as the place gives it, on the hands"),
          ("the figure", "She walks through the place, small in the frame.", WHO, "wide shot, low angle", "as the place gives it"))
SEEDS = (351501, 351502)
SIZE, HEAVY = (640, 360), 60_000


def prompt(w, scene):
    """As picturePromptOf writes it."""
    _, shot, who, camera, light = scene
    return "\n".join(x for x in (shot, who, "Setting: " + w["setting"], "Framing: " + camera, "Light and colour: " + light, "Palette: " + w["palette"],
                                 "One single still frame of a music video: one scene, one place, no text.") if x)


def items(ids):
    out = []
    for wid in ids:
        for k, scene in enumerate(SCENES):
            for seed in SEEDS:
                out.append({"n": len(out) + 1, "prompt": prompt(W.words(wid), scene), "seed": seed + k, "look": wid, "scene": scene[0]})
    return out


def paint(ids, gpu, out):
    import frames_job
    import artist_loras
    todo = items(ids)
    out.mkdir(parents=True, exist_ok=True)
    loras = artist_loras.chosen(ROOT, frames_job.WORDS, frames_job._real(ROOT))   # as the room's own shots are painted
    (out / "ask.json").write_text(json.dumps({"prompt": todo[0]["prompt"], "shapes": ["16:9"], "seed": SEEDS[0], "count": len(todo), "preview": False, "strength": 0.6,
                                              "batch": [{k: x[k] for k in ("n", "prompt", "seed")} for x in todo], **({"loras": loras} if loras else {})}, indent=1), encoding="utf-8")
    (out / "looks.json").write_text(json.dumps(todo, indent=1), encoding="utf-8")
    env = dict(os.environ, CUDA_DEVICE_ORDER="PCI_BUS_ID", CUDA_VISIBLE_DEVICES=str(gpu), ART_PAINTER=frames_job.WORDS)
    t0, n = time.time(), 0
    p = subprocess.Popen([str(winx.venv_python(ROOT, ".venv-art")), str(HERE / "artist_job.py"), str(out)], env=env, stdout=subprocess.PIPE, text=True, encoding="utf-8", errors="replace", cwd=str(ROOT))
    try:
        for line in p.stdout:
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if r.get("n"):
                n += 1
                print(f"{n} of {len(todo)} · {todo[r['n'] - 1]['look']} · {todo[r['n'] - 1]['scene']} · {r.get('took')} s" + ("" if r.get("kept") else " · NOT KEPT by the content filter"), flush=True)
    finally:
        if p.poll() is None and sys.exc_info()[0]:
            p.terminate()
    if p.wait() != 0:
        raise SystemExit("the painter ended with an error: its words are above")
    print(f"{n} pictures in {(time.time() - t0) / 60:.0f} min")
    sheets(out)


def file_of(out, x):
    f = out / f"{x['n']:02d}-16x9-s{x['seed']}.png"
    return f if f.is_file() else None


def sheets(out):
    """A contact sheet a look: its eight pictures with their numbers, for --keep."""
    from PIL import Image, ImageDraw
    todo = json.loads((out / "looks.json").read_text(encoding="utf-8"))
    for wid in dict.fromkeys(x["look"] for x in todo):
        mine = [x for x in todo if x["look"] == wid]
        s = Image.new("RGB", (4 * 480, 2 * 300), (24, 24, 24))
        d = ImageDraw.Draw(s)
        for k, x in enumerate(mine):
            f, at = file_of(out, x), ((k // 2) * 480, (k % 2) * 300)
            if f:
                s.paste(Image.open(f).convert("RGB").resize((480, 270)), at)
            d.text((at[0] + 6, at[1] + 276), f"{x['n']} · {x['scene']}" + ("" if f else " · not kept"), fill=(230, 220, 200))
        s.save(out / f"sheet-{wid}.jpg", quality=88)
        print(out / f"sheet-{wid}.jpg")


def keep(wid, n, out):
    from PIL import Image
    x = next(x for x in json.loads((out / "looks.json").read_text(encoding="utf-8")) if x["n"] == n)
    if x["look"] != wid:
        raise SystemExit(f"picture {n} is of the look {x['look']}, not {wid}")
    im = Image.open(file_of(out, x)).convert("RGB").resize(SIZE, Image.LANCZOS)
    to = W.HERE / (wid + ".jpg")
    for q in range(90, 40, -4):                          # under 60 KB: twelve of them open at once
        im.save(to, quality=q, optimize=True, progressive=True)
        if to.stat().st_size < HEAVY:
            break
    done = dict(W.tried(), **{wid: time.strftime("%Y-%m-%d")})
    (W.HERE / "tried.json").write_text(json.dumps(done, indent=1) + "\n", encoding="utf-8")
    print(to, to.stat().st_size, "bytes")


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("ids", nargs="*")
    a.add_argument("--gpu")
    a.add_argument("--dry", action="store_true")
    a.add_argument("--keep", nargs=2, metavar=("ID", "N"))
    a.add_argument("--from", dest="src")
    o = a.parse_args()
    if o.keep:
        return keep(o.keep[0], int(o.keep[1]), Path(o.src))
    ids = o.ids or list(W.WORLDS)
    if [i for i in ids if i not in W.WORLDS]:
        raise SystemExit("the looks: " + ", ".join(W.WORLDS))
    if o.dry:
        todo = items(ids)
        for x in todo[:: 2 * len(SCENES)]:
            print(f"── {x['look']}\n{x['prompt']}\n")
        return print(f"{len(todo)} pictures, about {len(todo) / 60:.1f} h on a 3090 at a minute each")
    if o.gpu is None:
        raise SystemExit("--gpu N: which card (or --dry)")
    paint(ids, o.gpu, Path(o.src) if o.src else ROOT / "tmp" / ("worlds-" + time.strftime("%Y%m%d-%H%M")))


if __name__ == "__main__":
    main()
