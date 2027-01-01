#!/usr/bin/env python3
"""HERESY 3516: a hero from two photographs, on a studio of its own in a temporary folder (never this Studio's; the pictures drawn here, no person's):
turned upright, the camera's own words out of the file; both given whole, the figure first; the painter's call; a run without photos the same to the byte;
what words can tell of a child and what is refused then; the scenes refused of anyone from photographs; deleting leaves no copy, here or in the Artist's
runs; not in the editor's zip nor the settings' snapshots; no path from outside. The processor only, seconds.
  .venv/bin/python lab/test_hero_photos_3516.py"""
import io
import json
import shutil
import sys
import tempfile
import threading
import time
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import artist  # noqa: E402
import artist_qwen as aq  # noqa: E402
import backups  # noqa: E402
import frames_job as fj  # noqa: E402
import h3_shots  # noqa: E402
import hero_photos as H  # noqa: E402
import hero_rules as R  # noqa: E402
import videographer as v  # noqa: E402
import vg_film  # noqa: E402
from PIL import Image  # noqa: E402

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


def photo(w, h, top=(200, 40, 40), turned=False, fmt="JPEG"):
    """A made-up photograph: its top half one colour, its foot another; with a camera's words, a place and, turned, lying on its side."""
    im = Image.new("RGB", (w, h), (40, 60, 160))
    im.paste(top, (0, 0, w, h // 2))
    ex = Image.Exif()
    ex[0x010F], ex[0x0132] = "SECRETCAMERA", "2026:12:26 10:00:00"
    ex.get_ifd(0x8825)[2] = (32.0, 5.0, 1.0)
    if turned:
        im = im.transpose(Image.Transpose.ROTATE_90)
        ex[0x0112] = 6
    b = io.BytesIO()
    im.save(b, fmt, exif=ex)
    return b.getvalue()


kit = Path(tempfile.mkdtemp(prefix="claude-hero-"))
try:
    H.OPEN = True
    artist.setup(kit=kit, jobs={}, lock=threading.Lock())
    base = {"title": "a test", "seconds": 12, "look": {}, "seed": 7, "shots": [{"t0": i * 4.0, "t1": i * 4.0 + 4, "sung": True, "scene": {"shot": f"s{i}"}} for i in range(3)]}
    for n in ("t", "u"):
        v._write(kit, n, dict(base, name=n))
    d = kit / "user/videos/t.hero"

    print("the photographs")
    check("closed until its trial: refused, and nothing written", [setattr(H, "OPEN", False), refused(lambda: H.put(kit, "t", "face", photo(900, 1200)), "not open yet"), setattr(H, "OPEN", True)][1] and not d.exists())
    r = H.put(kit, "t", "figure", photo(3000, 4000, turned=True))
    im = Image.open(d / "figure.jpg")
    check("turned upright, 2048 at most", (r["w"], r["h"]) == im.size == (1536, 2048) and im.getpixel((700, 100))[0] > 150 and im.getpixel((700, 1900))[2] > 120, im.size)
    raw = (d / "figure.jpg").read_bytes()
    check("nothing of the camera's in it: no place, no device, no time", not im.getexif() and not im.info.get("icc_profile") and b"SECRETCAMERA" not in raw and b"Exif" not in raw and b"2026" not in raw)
    H.put(kit, "t", "face", photo(900, 1200, (40, 200, 40)))
    eps = io.BytesIO(); Image.new("RGB", (900, 1200)).save(eps, "EPS")
    check("a file that is a program (EPS, run by Ghostscript) is never opened", refused(lambda: H.put(kit, "t", "face", eps.getvalue()), "not a picture") and not list(d.glob("*.part")))
    check("too small, no picture, an empty one, a third slot: refused with the reason", refused(lambda: H.put(kit, "t", "face", photo(400, 900)), "512 px at least") and refused(lambda: H.put(kit, "t", "face", b"<svg/>"), "not a picture")
          and refused(lambda: H.put(kit, "t", "face", b""), "a picture of up to") and refused(lambda: H.put(kit, "t", "../x", photo(900, 900)), "face or figure"))
    H.put(kit, "t", "face", photo(800, 800, (10, 220, 220)))
    check("another in its place: the one before it aside, not lost", len(list((d / "off").glob("*-face.jpg"))) == 1 and Image.open(d / "face.jpg").size == (800, 800))
    check("the path is the lab's own to make", refused(lambda: H.path(kit, "t", "../../x"), "face or figure") and refused(lambda: H.path(kit, "../t", "face"), "no such take") and refused(lambda: H.path(kit, "u", "face"), "no such photo", FileNotFoundError))

    print("the hero")
    check("no line: asked for; no photo: said", refused(lambda: H.lay(kit, "t", {"photos": True, "words": "  "}), "in one line") and refused(lambda: H.lay(kit, "u", {"photos": True, "words": "a man"}), "a face or a full figure first"))
    p = H.lay(kit, "t", {"photos": True, "words": "a man of sixty,  grey beard,\nlinen shirt"})
    h = p["hero"]
    check("the plan's hero: both photos, his line, a person's skin, no child, when it was agreed", h["photos"] == {"figure": "figure.jpg", "face": "face.jpg"} and h["words"] == "a man of sixty, grey beard, linen shirt" and h["human"] and not h["child"] and time.time() - h["agreed"] < 60 and "run" not in h, h)
    check("a plan read again and saved keeps him", fj.hero_fill(kit, "t")["hero"] == h and v.save(kit, "t", {"brief": "x"})["hero"] == h and fj.human(h))
    check("one alone will do", list(H.lay(kit, "t", {"photos": ["face"], "words": "a man"})["hero"]["photos"]) == ["face"] and "face" in H.lead(v.get(kit, "t")["hero"]) and "figure" not in H.lead(v.get(kit, "t")["hero"]).split(".")[0])
    H.lay(kit, "t", {"photos": True, "words": "a man of sixty, grey beard"})

    print("the painter is given both, whole")
    asked = []
    fake = type("A", (), {"PROMPT_MAX": 4000, "H": {}, "NEED": artist.NEED, "STREAM_NEED": artist.STREAM_NEED, "QWEN": artist.QWEN, "qwen_ready": staticmethod(lambda p: p in ("qwen2512-q6", "qwen21")), "draw": staticmethod(lambda b: asked.append(b) or {"id": "r"}), "run_dir": staticmethod(lambda r: r), "read": staticmethod(lambda r: {"status": "done", "pictures": []})})
    fj.artist, fj.time = fake, type("T", (), {"time": staticmethod(time.time), "sleep": staticmethod(lambda s: None)})

    def ask(name, prompts, heroes):
        asked.clear()
        fj.start(kit, name, [int(i) for i in prompts], prompts, heroes)
        while fj.status(kit, name)["state"] == "running":
            threading.Event().wait(0.01)
        return asked[0]
    b = ask("t", {"0": "he walks by the sea"}, [0])
    check("2.1's question: both photos, the figure first and the face last, to edit", b["painter"] == fj.HERO and b["ref_as"] == "edit" and b["batch"][0]["ref"] == [{"hero": "t", "which": "figure"}, {"hero": "t", "which": "face"}], b)
    check("  says that both show one person, and wants him once", b["batch"][0]["prompt"].startswith("Both pictures show the same person: the full figure and the face. Keep this exact person") and "once" in b["batch"][0]["prompt"] and b["batch"][0]["prompt"].endswith("he walks by the sea"))
    artist.qwen_ready, real = (lambda p: True), artist.threading
    artist.threading = type("T", (), {"Thread": lambda **k: type("R", (), {"start": lambda s: None})()})
    run = artist.draw_batch(dict(b, batch=b["batch"] * 2))
    ask_f = json.loads((kit / "artist" / run["id"] / "ask.json").read_text())
    rd = kit / "artist" / run["id"]
    check("the run: each photo copied once, both named for every picture, whole; where they came from on the run alone", sorted(x.name for x in rd.glob("ref-*")) == ["ref-01.jpg", "ref-02.jpg"] and [x["ref"] for x in ask_f["batch"]] == [["ref-01.jpg", "ref-02.jpg"]] * 2
          and (rd / "ref-01.jpg").read_bytes() == raw and all(x["whole"] for x in ask_f["batch"]) and "_from" not in json.dumps(ask_f) and run["refs_from"] == {"ref-01.jpg": "hero:t/figure", "ref-02.jpg": "hero:t/face"}, ask_f)
    artist.H["jobs"].clear()
    for ref in ([{"path": "/etc/passwd"}], [{"hero": "../x", "which": "face"}], [{"hero": "t", "which": "../../t.json"}], [{"hero": "t", "which": "face", "file": "/x"}], [{"hero": "t", "which": "face"}] * 3):
        check(f"from outside: {json.dumps(ref)[:60]} refused", refused(lambda: artist.draw_batch({"batch": [{"prompt": "a", "ref": ref}], "painter": "qwen21", "ref_as": "edit"}), ""))
    check("2512 takes none", refused(lambda: artist.draw_batch({"batch": [{"prompt": "a", "ref": [{"hero": "t", "which": "face"}]}], "painter": "qwen2512-q6"}), "Qwen-Image 2.1's"))
    two = [Image.open(rd / "ref-01.jpg"), Image.open(rd / "ref-02.jpg")]
    kw = aq.kw21({"prompt": "a"}, {"ref_as": "edit"}, two, 928, 1664, 8, None)
    check("the pipeline's call: a list of two pictures at their own size, not cut to the frame's", kw["image"] is two and (kw["width"], kw["height"]) == (928, 1664))
    one = aq.kw21({"prompt": "a"}, {"ref_as": "edit"}, Image.new("RGB", (1920, 1080)), 1664, 928, 8, None)
    check("  one picture of the Artist's: cut to the frame, as before", one["image"].size == (1664, 928))
    src = (HERE / "artist_qwen.py").read_text(encoding="utf-8")
    check("  the batch opens each of the two", "return [ref_of({\"ref\": r}) for r in x[\"ref\"]]" in src)
    H.HOW = "sheet"
    check("the way round a card too small: one sheet, the two side by side", H.refs(kit, "t", v.get(kit, "t")["hero"]) == [{"hero": "t", "which": "sheet"}] and Image.open(d / "sheet.jpg").height == 1392 and "on the left" in H.lead(v.get(kit, "t")["hero"]))
    H.HOW = "both"
    v._write(kit, "u", dict(v.get(kit, "u"), hero={"run": "20261226-000000-aaaa", "file": "01-16x9-s1.png", "words": "a puppet"}))
    b = ask("u", {"0": "he walks in the bath"}, [0])
    check("a hero of the Artist's: the very question of before", b == {"ref_as": "edit", "strength": 0.6, "painter": fj.HERO, "by": "videographer", "cards": 1,
          "batch": [{"prompt": fj.EDIT_LEAD + "he walks in the bath", "seed": 7, "ref": {"id": "20261226-000000-aaaa", "file": "01-16x9-s1.png"}}]}, b)

    print("a child, as words can tell")
    young = ["a girl with red hair", "Anna, 12, red hair", "a 9-year-old in a yellow coat", "aged 15, tall", "my son, twelve years old", "teenager in a hoodie", "мальчик с веснушками", "Аня, 14 лет", "Петрик, 7 років", "хлопчик у кептарі",
             "дзяўчынка", "ребёнок в шапке", "двенадцать лет, светлые волосы", "παιδί 10 ετών", "ילדה בת 9", "un niño de 8 años", "bambina, 6 anni", "une fille de 11 ans", "menina, 13 anos", "Mädchen, 10 Jahre alt", "10歳の少女", "一个男孩", "a seventeen-year-old"]
    grown = ["a man of sixty with a grey beard", "a woman, 34, dark hair, a linen shirt", "мужчина 45 лет, борода", "Ольга, 31 рік, русява", "a singer in a red dress, 180 cm tall", "man of 18 years, tall", "two rings on her hand, 70 years old", "жінка, 50 років, 2 каблучки",
             "un hombre de 40 años", "a man with 3 tattoos", "eine Frau, 27 Jahre"]
    check("known", all(R.is_child(x) for x in young), [x for x in young if not R.is_child(x)])
    check("a grown person is not taken for one", not any(R.is_child(x) for x in grown), [x for x in grown if R.is_child(x)])
    young = ["пять лет","шесть лет","douze ans","five years old","she is five","п’ять років","she is 16, red hair","Anna (15), long braid","a tall person, just turned 14","בת 16, שיער ארוך","בן 12","16-річна з русявою косою","пятнадцатилетняя с косой","15 y/o, jeans","15 y.o.","15yo","age: 9","a 10 year old","quinze ans","sechzehnjährige Sängerin","16 ans","sixteen, freckles","a sixteen-year-old","aged sixteen","aged 7","шістнадцятирічна","ein Kind mit Hut","Kind mit blonden Haaren","a minor, brown hair","a minor in jeans","she is sixteen","a girl with a braid","мальчик","13 років","5 лет","16歳","18 months old","a baby","12, freckles","fifteen, a cap","шаснаццацігадовая","хлопчик","quince años"]
    grown = ["сорок пять лет","тридцать шесть лет, борода","forty five years old","soixante-seize ans","сорок п’ять років","one hundred","a kind man of sixty with a grey beard","an old woman with kind eyes, 70 years old","Kind eyes, grey beard, sixty","a man of 25","a woman, 17 rings on her hands","a woman in a baby blue dress","a man with a minor scar","мужчина 45 лет","a man, 6 feet tall, 40","a man of sixty, 1970s suit","he is 5 feet tall, 40, bald","she is 5'2, 33","is 18","aged 45","age 61","18, black hair","тридцатипятилетний мужчина","35-річна","вісімнадцятирічна","fünfunddreißigjährige Frau","בן 45","בת 18","a man of 30, one earring","is 9 months pregnant, 32","a woman, 35, long hair","one, two scarves","only one glove, 50 years old","1.80 m, 44 years old","a man in his forties, just one earring","quarante ans","cuarenta y cinco años","nineteen, slim","twenty-five years old","a man, seven rings", "a woman of thirty-one years"]
    check("  an age as people write it, in the page's languages: one word, a bare number, a bracket", all(R.is_child(x) for x in young), [x for x in young if not R.is_child(x)])
    check("  «a kind man», «a baby blue dress», «сорок пять лет» are grown: the box could not be taken off again", not any(R.is_child(x) for x in grown), [x for x in grown if R.is_child(x)])
    q = H.lay(kit, "t", {"photos": True, "words": "a girl of twelve, a braid", "child": False})
    check("on by itself, though the box came unticked", q["hero"]["child"] is True)
    q = v.save(kit, "t", {"hero_words": "a braid and a yellow coat"})
    check("his line rewritten without the word: still on", q["hero"]["child"] is True and q["hero"]["words"] == "a braid and a yellow coat")
    H.lay(kit, "t", {"photos": True, "words": "a man of sixty"})
    check("  and a line that turns to a child in the room's own field turns it on", v.save(kit, "t", {"hero_words": "a boy with a kite"})["hero"]["child"] is True)

    print("what is not painted")
    kid, man = {"photos": {"face": "face.jpg"}, "child": True}, {"photos": {"face": "face.jpg"}, "child": False}
    no = ["she kisses him under the lamp", "in her bedroom at night", "in the bath with foam", "a rifle in his hands", "blood on the snow", "in a bikini on the shore", "он целует её", "лежит на кровати", "с пистолетом в руке", "вона цілує, поцілунок", "a glass of wine", "lovers by the sea"]
    yes = ["she flies a kite with her father in a wheat field by day", "at the kitchen table with bread and milk, blood-red curtains", "the riverbed is dry; a boy runs along it", "ножки стула и душа песни", "a warm light over the hill", "he plays the guitar on the steps with his mother"]
    check("of a child: romance, undress, bed or bath, weapons, blood", all(R.refusal(kid, x) for x in no), [x for x in no if not R.refusal(kid, x)])
    check("  plain everyday scenes are", not any(R.refusal(kid, x) for x in yes), [(x, R.refusal(kid, x)) for x in yes if R.refusal(kid, x)])
    nude = ["a nude figure by the window", "she undresses slowly", "topless on the beach", "обнажённая у окна", "гола жінка", "in lingerie", "a sensual dance"]
    check("of anyone from photographs: undress and sex", all(R.refusal(man, x) and R.refusal(kid, x) for x in nude), [x for x in nude if not R.refusal(man, x)])
    check("  the rest of a grown person's life is his own", not any(R.refusal(man, x) for x in ("he kisses his wife", "a glass of wine by the bed")))
    check("  a painted hero is not held to it", not R.refusal({"run": "r", "file": "f"}, "a nude figure") and not R.refusal(None, "blood"))
    H.lay(kit, "t", {"photos": True, "words": "a girl with a braid"})
    st = fj.start(kit, "t", [0, 1], {"0": "she runs in the field", "1": "she lies on the bed"}, [0])
    while fj.status(kit, "t")["state"] == "running":
        threading.Event().wait(0.01)
    st = fj.status(kit, "t")
    e = [x for x in st["errors"] if x.get("refused")]
    check("the drawing goes on without that shot, and says why", len(e) == 1 and e[0]["i"] == 1 and "only plain everyday scenes" in e[0]["error"] and "bed" in e[0]["error"] and st["total"] == 2, st)
    check("  alone: refused at once", refused(lambda: fj.start(kit, "t", [1], {"1": "she lies on the bed"}, []), "shot 2: not painted"))
    h3_shots.not_here = lambda k: ""
    check("MiniMax H3 is held to the same", refused(lambda: h3_shots.shoot(kit, "t", 1, "she lies on the bed", "draft", [0]), "only plain everyday scenes"))

    print("gone when he says so")
    v.frame_set(kit, "t", 0, d / "sheet.jpg", "disk")
    wav = kit / "a.wav"
    import wave
    with wave.open(str(wav), "wb") as w:
        w.setparams((1, 2, 8000, 8000, "NONE", "")); w.writeframes(b"\0\0" * 8000)
    v.edit_bundle(kit, "t", wav, "a test", None)
    names = zipfile.ZipFile(v.edit_path(kit, "t")).namelist()
    check("no photo in the editor's zip", names and not any("hero" in n or "face" in n or "figure" in n for n in names), names)
    check("none in the settings' snapshots", "user/videos/*.json" in (HERE / "backups.py").read_text() and not any("hero" in str(x) for x in getattr(backups, "WHAT", [])))
    moved = kit / "trash/artist" / "20261226-111111-bbbb"
    shutil.copytree(rd, moved)
    (moved / "run.json").write_text(json.dumps(dict(run, id="20261226-111111-bbbb")))
    other = kit / "artist" / "20261226-222222-cccc"
    shutil.copytree(rd, other)
    o = json.loads((other / "run.json").read_text()); o["id"] = other.name
    o["refs_from"] = {k: y.replace("hero:t/", "hero:tt/") for k, y in o["refs_from"].items()}
    (other / "run.json").write_text(json.dumps(o))
    check("taking the hero off leaves the photos, and the page is told they are there", "hero" not in fj.hero_off(kit, "t") and H.here(kit, "t") == ["face", "figure"] and (d / "face.jpg").is_file() and len(list((kit / "user/videos").rglob("face.jpg"))) == 1)
    H.lay(kit, "t", {"photos": True, "words": "a man"})
    artist.H["jobs"]["artist:" + run["id"]] = {"status": "running"}
    check("while the Artist paints from them: refused, nothing half deleted", refused(lambda: H.delete(kit, "t"), "stop the drawing first") and (d / "face.jpg").is_file() and (rd / "ref-01.jpg").is_file())
    artist.H["jobs"].clear()
    out = H.delete(kit, "t")
    left = [p for p in kit.rglob("*") if p.is_file() and p.read_bytes() == raw and other not in p.parents]
    check("deleted: the folder with the ones replaced, and every copy in the runs, the trash's too", not d.exists() and not left and out["gone"] == 4 and "hero" not in out, (left, out.get("gone")))
    check("  another take's stay, and the pictures painted from them", (other / "ref-01.jpg").is_file() and v.get(kit, "t")["shots"][0].get("frame") and (rd / "run.json").is_file())
    check("  twice is no harm", H.delete(kit, "t")["gone"] == 0 and H.here(kit, "t") == [])

    print("the lab")
    src = (HERE / "lab.py").read_text(encoding="utf-8")
    check("its routes; the page told whether it is open", all(x in src for x in ('hero_photos.put(KIT, q.get("name", "")', "hero_photos.delete(KIT, name)", "hero_photos.lay(KIT, name, data)", "can=video_can(q.get(", '"private, no-store"')))
    check("closed as shipped", 'OPEN = os.environ.get("VG_TWO_PHOTOS") == "1"' in (HERE / "hero_photos.py").read_text())
    check("«Film it for me» knows the answer", "photos" in vg_film.HEROES)
finally:
    shutil.rmtree(kit, ignore_errors=True)
print(f"\ntest_hero_photos_3516  {n_ok} ok, {len(bad)} failed" + (": " + "; ".join(bad) if bad else ""))
sys.exit(1 if bad else 0)
