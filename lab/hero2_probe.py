#!/usr/bin/env python3
"""HERESY 3516: the trial of a hero from two photographs, for a free 24 GB card (nothing of the Studio runs this by itself). The person is made up: the Artist
paints a portrait from words (a grown man, nobody's face) and a full figure of him, and these two stand for the photographs. Then eight scenes, each four
ways: from the face alone, from the figure alone, from both, and from the two side by side on one sheet; and the same 32 pictures with Qwen-Image 2512 over
them at 0.35, as the room paints a hero's shot. 66 pictures, about 2 hours on a 3090 (reckoned, not measured).

Measured after it on the processor: the likeness of the best face in each picture to the portrait (SFace's cosine; 0.363 is its own bar for one person), how
many faces there are (a doubled hero), and the most memory the card held. A hero from two photos is opened (hero_photos.OPEN) when «both» is no worse in
likeness than the face alone, his clothes hold in 7 of 8 by eye, nobody is doubled and the card held under 23 GB; if two do not fit, «sheet» (HOW). Then
Viktor, on his own photographs.

  .venv/bin/python lab/hero2_probe.py --dry                    what would be painted (no card)
  .venv/bin/python lab/hero2_probe.py --gpu 2                  paint, measure, a sheet of pictures, into tmp/hero2-DATE/ (goes on where it stopped with --from DIR)
  .venv/bin/python lab/hero2_probe.py --measure tmp/hero2-DATE     the measures again (no card)"""
import argparse
import json
import os
import shutil
import statistics
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import winx  # noqa: E402
import frames_job  # noqa: E402
import hero_photos  # noqa: E402

MAN = "a man of fifty-five with short grey hair, a trimmed grey beard, a scar through his left eyebrow, a dark green wool jacket with horn buttons and a white collarless shirt"
PORTRAIT = f"A plain photograph of {MAN}. Head and shoulders, facing the camera, soft daylight, a light grey wall. No text."
FIGURE = ("Show him in a full-length photograph from head to shoes, standing straight, his arms at his sides, brown trousers and black boots, the same jacket and shirt, against the same light "
          "grey wall in soft daylight. No text.")
SCENES = (("walks", "He walks along a stony shore towards the camera, wind in his jacket.", "full shot, eye level"), ("table", "He sits at a wooden table with bread and a cup.", "medium shot"),
          ("sings", "He sings with half-closed eyes, turned a little from the camera.", "close-up, 85 mm"), ("back", "He looks back over his shoulder from a doorway.", "medium close-up"),
          ("far", "He stands small on a hill under a wide sky.", "wide shot, low angle"), ("guitar", "He plays an old acoustic guitar on stone steps.", "medium full shot"),
          ("rain", "He runs through the rain holding his jacket over his head.", "full shot, from the side"), ("bench", "He planes a board at a workbench.", "medium shot, warm side light"))
WAYS = {"face": ["face"], "figure": ["figure"], "both": ["figure", "face"], "sheet": ["sheet"]}
SEED, SAME = 351601, 0.363
MODELS = Path(os.environ.get("HERO2_MODELS") or ROOT / "heresy/MISC/claude-arc/day-2026-11-25/video-quality/measure-models")   # YuNet and SFace, OpenCV's own


def items():
    out = []
    for k, (name, what, cam) in enumerate(SCENES):
        for way, which in WAYS.items():
            lead = hero_photos.KEEP["sheet" if way == "sheet" else "both" if len(which) == 2 else which[0]] + hero_photos.LEAD
            out.append({"n": len(out) + 1, "scene": name, "way": way, "seed": SEED + k, "ref": [w + ".jpg" for w in which], "whole": True,
                        "prompt": lead + what + f"\nFraming: {cam}\nOne single still frame of a music video: one scene, one place, no text."})
    return out


def paint(gpu, d, painter, batch, shape, **ask):
    """A run of the Artist's own painter on this card, outside the Studio's queue; its pictures {n: file}. One finished before is not painted again."""
    done = d / "done.json"
    if done.is_file():
        return json.loads(done.read_text(encoding="utf-8"))
    keys = ("n", "prompt", "seed", "ref", "whole")
    (d / "ask.json").write_text(json.dumps(dict({"prompt": batch[0]["prompt"], "shapes": [shape], "seed": batch[0]["seed"], "count": len(batch), "preview": False,
                                                  "batch": [{k: x[k] for k in keys if k in x} for x in batch]}, **ask), indent=1), encoding="utf-8")
    env = dict(os.environ, CUDA_DEVICE_ORDER="PCI_BUS_ID", CUDA_VISIBLE_DEVICES=str(gpu), ART_PAINTER=painter)
    got, t0 = {"pictures": {}}, time.time()
    p = subprocess.Popen([str(winx.venv_python(ROOT, ".venv-art")), str(HERE / "artist_job.py"), str(d)], env=env, stdout=subprocess.PIPE, text=True, encoding="utf-8", errors="replace", cwd=str(ROOT))
    try:
        for line in p.stdout:
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if r.get("n"):
                got["pictures"][str(r["n"])] = r.get("file") if r.get("kept") else None
                print(f"{d.name} · {len(got['pictures'])} of {len(batch)} · {r.get('took')} s" + ("" if r.get("kept") else " · NOT KEPT by the content filter"), flush=True)
            if r.get("done"):
                got.update(peak_gb=r.get("peak_gb"), took_min=round((time.time() - t0) / 60, 1))
    finally:
        if p.poll() is None and sys.exc_info()[0]:
            p.terminate()
    if p.wait() != 0:
        raise SystemExit(f"{d.name}: the painter ended with an error, its words are above (out of memory with two photos: HOW is «sheet» then)")
    done.write_text(json.dumps(got, indent=1), encoding="utf-8")
    return got


def jpg(src, to, most=2048):
    from PIL import Image
    im = Image.open(src).convert("RGB")
    im.thumbnail((most, most))
    im.save(to, quality=95)


def trial(gpu, out):
    import artist_loras
    from PIL import Image
    for x in ("portrait", "figure", "edit", "polish"):
        (out / x).mkdir(parents=True, exist_ok=True)
    loras = artist_loras.chosen(ROOT, frames_job.POLISH, frames_job._real(ROOT))
    real = {"strength": frames_job.REFINE, **({"loras": loras} if loras else {})}
    a = paint(gpu, out / "portrait", frames_job.WORDS, [{"n": 1, "prompt": PORTRAIT, "seed": SEED}], "1:1", **dict(real, strength=0.6))
    face = out / "portrait" / a["pictures"]["1"]
    jpg(face, out / "figure" / "face.jpg")
    b = paint(gpu, out / "figure", frames_job.HERO, [{"n": 1, "prompt": hero_photos.KEEP["face"] + hero_photos.LEAD + FIGURE, "seed": SEED, "ref": ["face.jpg"], "whole": True}], "9:16", ref_as="edit")
    jpg(face, out / "edit" / "face.jpg")
    jpg(out / "figure" / b["pictures"]["1"], out / "edit" / "figure.jpg")
    ims = [Image.open(out / "edit" / f"{w}.jpg") for w in ("figure", "face")]      # as hero_photos.sheet lays them
    ims = [im.resize((round(im.width * 1328 / im.height), 1328), Image.LANCZOS) for im in ims]
    s = Image.new("RGB", (sum(i.width for i in ims) + 96, 1392), (128, 128, 128))
    s.paste(ims[0], (32, 32))
    s.paste(ims[1], (64 + ims[0].width, 32))
    s.save(out / "edit" / "sheet.jpg", quality=95)
    todo = items()
    e = paint(gpu, out / "edit", frames_job.HERO, todo, "16:9", ref_as="edit")
    over = []
    for x in todo:
        f = e["pictures"].get(str(x["n"]))
        if f:
            shutil.copyfile(out / "edit" / f, out / "polish" / f"from-{x['n']:02d}.png")
            over.append({"n": x["n"], "seed": x["seed"], "ref": f"from-{x['n']:02d}.png", "prompt": x["prompt"].split(hero_photos.LEAD)[1]})
    paint(gpu, out / "polish", frames_job.POLISH, over, "16:9", **real)


def measure(out):
    if not (MODELS / "face_recognition_sface_2021dec.onnx").is_file():
        return print(f"no measure: OpenCV's YuNet and SFace are not in {MODELS} (HERO2_MODELS says where); the pictures are there to look at")
    try:
        import cv2
    except ImportError:
        return print("no measure: this Python has no OpenCV (run --measure with .venv-art/bin/python)")
    det = cv2.FaceDetectorYN.create(str(MODELS / "face_detection_yunet_2023mar.onnx"), "", (320, 320), 0.6, 0.3, 5000)
    rec = cv2.FaceRecognizerSF.create(str(MODELS / "face_recognition_sface_2021dec.onnx"), "")

    def faces(p):
        im = cv2.imread(str(p))
        det.setInputSize((im.shape[1], im.shape[0]))
        _, f = det.detect(im)
        return [(float(x[2]), rec.feature(rec.alignCrop(im, x)).copy()) for x in (f if f is not None else []) if x[2] >= 32]
    ref = max(faces(out / "edit" / "face.jpg"), key=lambda x: x[0])[1]
    got = {}
    for stage in ("edit", "polish"):
        done = json.loads((out / stage / "done.json").read_text(encoding="utf-8"))
        for x in items():
            f = done["pictures"].get(str(x["n"]))
            fs = faces(out / stage / f) if f else []
            got.setdefault((stage, x["way"]), []).append({"scene": x["scene"], "faces": len(fs), "like": round(max(float(rec.match(ref, y, cv2.FaceRecognizerSF_FR_COSINE)) for _, y in fs), 3) if fs else None})
        print(f"{stage}: {done.get('took_min')} min, the card held {done.get('peak_gb')} GB at the most")
    print(f"\n{'':8}{'from':8}{'likeness':>10}{'same person':>13}{'two faces':>11}")
    for (stage, way), rows in got.items():
        like = [r["like"] for r in rows if r["like"] is not None]
        print(f"{stage:8}{way:8}{statistics.median(like) if like else float('nan'):>10.3f}{sum(x >= SAME for x in like):>9} of {len(rows)}{sum(r['faces'] > 1 for r in rows):>11}")
    (out / "measures.json").write_text(json.dumps([{"stage": s, "way": w, "rows": r} for (s, w), r in got.items()], indent=1), encoding="utf-8")


def sheet(out):
    """The scenes down, the four ways across; the two he was painted from on top."""
    from PIL import Image, ImageDraw
    done, todo = json.loads((out / "polish" / "done.json").read_text(encoding="utf-8"))["pictures"], items()
    s = Image.new("RGB", (4 * 480, 300 + len(SCENES) * 290), (24, 24, 24))
    d = ImageDraw.Draw(s)
    for k, w in enumerate(("face", "figure")):
        im = Image.open(out / "edit" / f"{w}.jpg")
        im.thumbnail((400, 280))
        s.paste(im, (10 + k * 420, 10))
    for x in todo:
        k, f = x["n"] - 1, done.get(str(x["n"]))
        at = (k % 4 * 480, 300 + k // 4 * 290)
        if f:
            s.paste(Image.open(out / "polish" / f).convert("RGB").resize((480, 270)), at)
        d.text((at[0] + 6, at[1] + 272), f"{x['n']} · {x['scene']} · {x['way']}" + ("" if f else " · none"), fill=(230, 220, 200))
    s.save(out / "sheet.jpg", quality=88)
    print(out / "sheet.jpg")


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--gpu")
    a.add_argument("--dry", action="store_true")
    a.add_argument("--measure")
    a.add_argument("--from", dest="src")
    o = a.parse_args()
    if o.measure:
        return measure(Path(o.measure))
    if o.dry:
        print("the portrait\n" + PORTRAIT + "\n\nthe figure\n" + hero_photos.KEEP["face"] + hero_photos.LEAD + FIGURE + "\n")
        for x in items()[:4]:
            print(f"── {x['scene']} · {x['way']} · {x['ref']}\n{x['prompt']}\n")
        return print(f"{2 + 2 * len(items())} pictures, about 2 h on a 3090; the measures: " + ("ready" if (MODELS / "face_recognition_sface_2021dec.onnx").is_file() else f"no models in {MODELS}"))
    if o.gpu is None:
        raise SystemExit("--gpu N: which card (or --dry)")
    out = Path(o.src) if o.src else ROOT / "tmp" / ("hero2-" + time.strftime("%Y%m%d-%H%M"))
    trial(o.gpu, out)
    sheet(out)
    subprocess.run([str(winx.venv_python(ROOT, ".venv-art")), str(HERE / "hero2_probe.py"), "--measure", str(out)], check=False)   # OpenCV lives there


if __name__ == "__main__":
    main()
