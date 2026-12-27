"""HERESY 3516 (Viktor 26.12.2026, the five things for the Videographer, the fourth: a hero from two photographs): the clip's hero from his own pictures, a
face and a full figure (either one is enough), in place of a picture of the Artist. They lie in user/videos/NAME.hero/ (face.jpg, figure.jpg), turned
upright, everything a camera writes into them left out (the place, the time, the device), at most 2048 px, and nowhere else: not in the settings'
snapshots (backups.py takes the plans' .json alone) and not in the editor's zip. Qwen-Image 2.1 is given both, whole, the figure first and the face
last, for each shot with the hero (frames_job, artist.draw_batch); its runs keep a copy as they keep any reference, and delete() takes those too.

The owner uploads his own photographs, or of a person who agreed to it: the page says so in one plain line. The Studio cannot tell a famous face, nor an
age from a picture, and does not pretend to; what words can tell, hero_rules.py keeps.

OPEN: hidden until hero2_probe.py has been through a card and Viktor has seen it on his own photographs; VG_TWO_PHOTOS=1 opens it for a trial. HOW:
«both» photographs in one question, or «sheet», the two side by side on one picture, should two not fit a 24 GB card (the probe says).

    put(kit, name, which, data) · path(kit, name, which) · lay(kit, name, data) · delete(kit, name) · refs(kit, name, hero) · lead(hero)"""
import io
import json
import os
import shutil
import time

import artist
import hero_rules
import videographer as vg

OPEN = os.environ.get("VG_TWO_PHOTOS") == "1"            # HERESY 3516: False until its script has passed on a card
HOW = os.environ.get("VG_TWO_PHOTOS_HOW") or "both"
WHICH = ("figure", "face")                               # the order they are given in: the last picture weighs the most
FORMATS = ("JPEG", "MPO", "PNG", "WEBP", "BMP", "TIFF")  # what a camera or a screen writes; nothing that is a program (EPS goes to Ghostscript)
SIDE, SHORT, HEAVY = 2048, 512, 64 * 2 ** 20
CLOSED = "a hero from two photos is not open yet: its trial on a card comes first"
KEEP = {"both": "Both pictures show the same person: the full figure and the face. ", "face": "The picture shows the person's face. ", "figure": "The picture shows the person's full figure. ",
        "sheet": "The picture shows the same person twice: the full figure on the left and the face on the right. "}
LEAD = ("Keep this exact person: the same face, the same eyes, the same nose, the same hair, the same clothes, colours and build. Show the person once, in a new scene, a "
        "new pose and a new framing: ")


def folder(kit, name):
    return vg._file(kit, name).with_name(name + ".hero")


def path(kit, name, which):
    if which not in WHICH + ("sheet",):
        raise ValueError("the hero's photos: face or figure")
    p = folder(kit, name) / (which + ".jpg")
    if not p.is_file():
        raise FileNotFoundError("no such photo")
    return p


def here(kit, name):
    """Which photographs lie there, whoever the hero is now: the page keeps «Delete the photos» in sight while any does."""
    try:
        d = folder(kit, name)
    except ValueError:
        return []
    return [w for w in ("face", "figure") if (d / (w + ".jpg")).is_file()]


def put(kit, name, which, data):
    """A photograph into its place, the one before it aside (off/) until the photos are deleted. {which, w, h}."""
    if not OPEN:
        raise ValueError(CLOSED)
    from PIL import Image, ImageOps, UnidentifiedImageError
    Image.init()
    if which not in WHICH:
        raise ValueError("the hero's photos: face or figure")
    if not vg.get(kit, name).get("exists"):
        raise ValueError("no plan for this take yet: Make the plan first")
    if not data or len(data) > HEAVY:
        raise ValueError("a picture of up to 64 MB, please")
    try:
        im = Image.open(io.BytesIO(data), formats=[f for f in FORMATS if f in Image.OPEN])
        im = _srgb(ImageOps.exif_transpose(im))
        im.load()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError, SyntaxError, ValueError) as e:
        raise ValueError(f"not a picture the Studio can read ({e})")
    if min(im.size) < SHORT:
        raise ValueError(f"the photo is too small: {im.width} × {im.height}, and its short side must be {SHORT} px at least")
    im.thumbnail((SIDE, SIDE), Image.LANCZOS)
    clean = Image.new("RGB", im.size)                    # a picture of its own: nothing of the file's own data goes with it
    clean.paste(im)
    d = folder(kit, name)
    d.mkdir(parents=True, exist_ok=True)
    tmp = d / f"{which}.{os.getpid()}-{time.time_ns()}.part"
    try:
        clean.save(tmp, "JPEG", quality=95)
    except BaseException:                                # a full disk: no half of a photograph left behind
        tmp.unlink(missing_ok=True)
        raise
    f = d / (which + ".jpg")
    if f.is_file():
        (d / "off").mkdir(exist_ok=True)
        f.replace(d / "off" / (time.strftime("%Y%m%d-%H%M%S-") + f"{time.time_ns() % 10 ** 9:09d}-{which}.jpg"))
    tmp.replace(f)
    return {"which": which, "w": clean.width, "h": clean.height}


def _srgb(im):
    """A phone's wide colours (Display P3) brought to the ones the painter reads; without a profile, as it is."""
    icc = im.info.get("icc_profile")
    if icc:
        try:
            from PIL import ImageCms
            return ImageCms.profileToProfile(im, ImageCms.ImageCmsProfile(io.BytesIO(icc)), ImageCms.createProfile("sRGB"), outputMode="RGB")
        except Exception:  # noqa: BLE001 — a profile that cannot be read: the numbers as they are
            pass
    return im.convert("RGB")


def lay(kit, name, data):
    """The photographs in place made the clip's hero: {photos: true | [face, figure], words, child}. The plan."""
    if not OPEN:
        raise ValueError(CLOSED)
    want = data.get("photos")
    want = [w for w in WHICH if (want is True or w in (want or [])) and (folder(kit, name) / (w + ".jpg")).is_file()]
    words = " ".join(str(data.get("words") or "").split())[:600]
    if not want:
        raise ValueError("the hero's photos: a face or a full figure first")
    if not words:
        raise ValueError("who is it, in one line: age, hair, clothes")
    with vg.SETTING:
        plan = vg.get(kit, name)
        if not plan.get("exists"):
            raise ValueError("no plan for this take yet: Make the plan first")
        plan.pop("exists")
        plan["hero"] = {"photos": {w: w + ".jpg" for w in want}, "words": words, "human": True, "child": bool(data.get("child")) or hero_rules.is_child(words),
                        "agreed": round(time.time(), 1)}
        vg._write(kit, name, plan)
    return vg.get(kit, name)


def _runs():
    """The Artist's runs, here and in its trash."""
    for root in (artist.home(), artist.trash_dir()):
        for f in sorted(root.glob("*/run.json")) if root.is_dir() else []:
            yield f


def delete(kit, name):
    """The photographs gone for good, the ones replaced too, and the copies the Artist's runs keep; what was painted from them stays, as it is a picture
    made here. The hero they were is taken off. The plan, with `gone`, how many copies went."""
    mark, live = f"hero:{name}/", set()
    with artist.H["lock"]:
        live = {k[7:] for k in artist.H["jobs"] if k.startswith("artist:")}
    hits = []
    for f in _runs():
        try:
            run = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        his = [r for r, src in (run.get("refs_from") or {}).items() if str(src).startswith(mark) and "/" not in r]
        if his and run.get("id") in live:
            raise ValueError("the Artist is painting from these photos now: stop the drawing first")
        hits += [f.parent / r for r in his]
    gone = 0
    for p in hits:
        if p.is_file():
            p.unlink()
            gone += 1
    shutil.rmtree(folder(kit, name), ignore_errors=True)
    if folder(kit, name).exists():
        raise OSError("the photos could not be deleted: a program holds them")
    with vg.SETTING:
        plan = vg.get(kit, name)
        if plan.get("exists") and isinstance(plan.get("hero"), dict) and plan["hero"].get("photos"):
            plan.pop("exists")
            plan.pop("hero")
            vg._write(kit, name, plan)
    return dict(vg.get(kit, name), gone=gone)


def sheet(kit, name):
    """HOW «sheet»: the figure and the face side by side on grey, one picture."""
    from PIL import Image
    ims = [Image.open(path(kit, name, w)).convert("RGB") for w in WHICH]
    h = 1328
    ims = [im.resize((round(im.width * h / im.height), h), Image.LANCZOS) for im in ims]
    out = Image.new("RGB", (sum(i.width for i in ims) + 96, h + 64), (128, 128, 128))
    x = 32
    for im in ims:
        out.paste(im, (x, 32))
        x += im.width + 32
    out.save(folder(kit, name) / "sheet.jpg", "JPEG", quality=95)


def refs(kit, name, hero):
    """What a shot with this hero is painted from: [{hero, which}] for artist.draw_batch, the figure first, the face last."""
    have = [w for w in WHICH if w in (hero.get("photos") or {})]
    for w in have:
        path(kit, name, w)                               # gone from the disk: said now, not by a painter half an hour on
    if HOW == "sheet" and len(have) == 2:
        sheet(kit, name)
        have = ["sheet"]
    return [{"hero": name, "which": w} for w in have]


def lead(hero):
    have = [w for w in WHICH if w in (hero.get("photos") or {})]
    return KEEP[("sheet" if HOW == "sheet" else "both") if len(have) == 2 else have[0]] + LEAD
