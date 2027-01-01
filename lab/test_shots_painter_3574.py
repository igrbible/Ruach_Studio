"""HERESY 3574 (the audit of 28.12.2026, A-09, A-54): the shots are drawn by whatever painter is here: the Studio itself fetches Q4 for a card under 23 GB,
and the drawing asked for Q6 by name. With no painter the drawing is refused with its reason before it starts, by every way in. No card, no painter, a second.
    .venv/bin/python lab/test_shots_painter_3574.py"""
import shutil
import sys
import tempfile
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import artist  # noqa: E402
import frames_job as fj  # noqa: E402
import paths  # noqa: E402
import vg_film  # noqa: E402
import videographer as V  # noqa: E402
import weights  # noqa: E402

OK = [0, 0]


def check(name, ok, got=""):
    OK[0 if ok else 1] += 1
    print(("  ok    " if ok else "  FAIL  ") + name + ("" if ok else "  (" + str(got)[:500] + ")"))


def refused(fn, kind=Exception):
    try:
        fn()
    except kind as e:
        return str(e)
    return ""


kit = Path(tempfile.mkdtemp(prefix="painter-"))
real = artist.draw, artist.read, artist.picture, fj.time, artist.run_dir
try:
    CARDS = []
    asked = []
    artist.setup(kit=kit, jobs={}, lock=threading.Lock(), say=lambda s: None, painter=lambda p: str(p or ""), take_dir=lambda t: kit / t, job_cards=lambda: list(CARDS),
                 refusal=lambda painter, table, where="": "" if max(CARDS) >= table[painter] else "no card here can take it")
    q, q1 = paths.at(paths.ARTIST, kit) / "Qwen-Image-2512", paths.at(paths.ARTIST, kit) / "Qwen-Image-2.1"

    def here(*what):
        """The painters whose files stand in this kit."""
        for d in (q, q1):
            shutil.rmtree(d, ignore_errors=True)
        if any(w != "21" for w in what):
            for x in ("text_encoder", "vae", "tokenizer", "transformer", "gguf", "checkpoints"):
                (q / x).mkdir(parents=True, exist_ok=True)
            (q / "model_index.json").write_text("{}")
            (q / "transformer" / "config.json").write_text("{}")
        for w in what:
            if w == "21":
                (q1 / "transformer").mkdir(parents=True)
                (q1 / "model_index.json").write_text("{}")
            elif w.endswith(".safetensors"):
                (q / "checkpoints" / w).write_bytes(b"x")
            else:
                (q / "gguf" / f"qwen-image-2512-{w}.gguf").write_bytes(b"x")

    def pick(cards, *what):
        CARDS[:] = cards
        here(*what)
        return fj.painter()[0]

    Q4, Q6 = "Q4_K_M", "Q6_K"
    print("which painter")
    check("Q6 on a 24 GB card", pick([24000], Q6) == "qwen2512-q6")
    check("Q4 alone here: Q4, on a big card and on a small one", (pick([24000], Q4), pick([15900], Q4), pick([8000], Q4)) == ("qwen2512-q4",) * 3)
    check("both here: by the card", (pick([24000], Q4, Q6), pick([15900], Q4, Q6), pick([8000], Q4, Q6)) == ("qwen2512-q6", "qwen2512-q4", "qwen2512-q4"))
    check("an fp8 file alone: it, 2512's own before a fine-tune", pick([24000], "aJib.safetensors", "BASE QW2512.safetensors") == "qwen2512-fp8" and fj.painter()[1] == "BASE QW2512.safetensors")
    check("no 2512: Qwen-Image 2.1 paints from words too; beside 2512 it does not", (pick([24000], "21"), pick([15900], "21", Q4)) == ("qwen21", "qwen2512-q4"))
    check("cards that cannot be read: the first one here", pick([], Q4, Q6) == "qwen2512-q6")
    print("  what the Studio fetches for a card is what the shots are drawn with")
    was = weights._biggest_card_mb
    for mb, f in ((24576, Q6), (16376, Q4), (12288, Q4)):
        weights._biggest_card_mb = lambda mb=mb: mb
        v = dict(weights._picks(kit, "artist")[0])["qwen"]
        files = next(x for x in weights._entry("qwen")["variants"] if x["id"] == v)["files"]
        got = pick([mb - 300], *[x for x in (Q4, Q6) if any(x in str(y) for y in files)])
        check(f"  a card of {mb} MB: {v}", got == "qwen" + v and not fj.missing(False), (got, fj.missing(False)))
    weights._biggest_card_mb = was

    print("a drawing")
    V._write(kit, "t", {"name": "t", "title": "a test", "seconds": 8, "look": {}, "seed": 1000, "hero": {"run": "h", "file": "01-16x9-s1.png"},
                        "shots": [{"t0": i * 4.0, "t1": i * 4.0 + 4, "scene": {"shot": f"s{i}"}} for i in range(2)]})
    pic = kit / "p.png"
    from PIL import Image
    Image.new("RGB", (64, 36), (40, 90, 120)).save(pic)
    artist.draw = lambda b: asked.append(b) or {"id": f"20261228-000000-000{len(asked)}"}
    artist.run_dir = lambda rid: rid
    artist.read = lambda d: {"status": "done", "pictures": [{"n": k + 1, "kept": True, "file": "x.png"} for k in range(len(asked[-1]["batch"]))]}
    artist.picture = lambda rid, f: (pic, None)
    fj.time = type("T", (), {"time": staticmethod(time.time), "sleep": staticmethod(lambda s: None)})

    def drawn(heroes=()):
        asked.clear()
        fj.JOBS.clear()
        fj.start(kit, "t", [0, 1], {"0": "a", "1": "b"}, heroes)
        for _ in range(500):
            if fj.status(kit, "t")["state"] != "running":
                break
            time.sleep(0.01)
        return [b["painter"] for b in asked], fj.status(kit, "t")

    here(Q4)
    CARDS[:] = [15900]
    got = drawn()
    check("with Q4 alone every shot is drawn by it, and the line names it", got[0] == ["qwen2512-q4"] and got[1]["done"] == 2 and got[1]["painter"].endswith("Q4"), got)
    here(Q4, "21")
    got = drawn([0])
    check("a hero's shot: 2.1, then Q4 over it with the other", got[0] == ["qwen21", "qwen2512-q4"] and len(asked[1]["batch"]) == 2 and got[1]["done"] == 2, got)
    here("21")
    got = drawn([0])
    check("2.1 alone: its hero's shot stands as it drew it, no pass of its own over it, none of 2512's adapters", got[0] == ["qwen21", "qwen21"] and [len(b["batch"]) for b in asked] == [1, 1] and not asked[1]["loras"] and got[1]["done"] == 2, got)
    here("Jib.safetensors")
    got = drawn()
    check("an fp8 file is named to the Artist", got[0] == ["qwen2512-fp8"] and asked[0]["model"] == "Jib.safetensors", asked[:1])

    print("no painter")
    here()
    fj.JOBS.clear()
    CARDS[:] = [15900]
    no = refused(lambda: fj.start(kit, "t", [0, 1], {"0": "a", "1": "b"}, []), FileNotFoundError)
    check("refused before it starts, by the name this card would be given, with the way there", "Q4" in no and "Engine → Models" in no and fj.status(kit, "t")["state"] == "", no)
    CARDS[:] = [24000]
    check("a big card is told of Q6, a hero's shots of 2.1 too", "Q6" in fj.missing(False) and "2.1" in fj.missing(True) and "2.1" not in fj.missing(False))
    check("«Film it for me» asks the same question", vg_film.painters_missing(True) == fj.missing(True))
    here(Q4)
    check("a hero with 2512 alone: 2.1 is what is missing, and only it", "2.1" in fj.missing(True) and "2512" not in fj.missing(True) and vg_film.painters_missing(False) == "")

    print("the Artist's batch on a small card")
    artist.draw = real[0]
    CARDS[:] = [8000]
    worked, artist.work = [], lambda d, run, job: worked.append(run)
    r = artist.draw({"painter": "qwen2512-q4", "batch": [{"prompt": "a", "seed": 1}]})
    check("taken on where the painter streams from RAM, as a run of one's own is", r["painter"] == "qwen2512-q4")
    CARDS[:] = [3000]
    artist.H["jobs"].clear()
    check("refused where even that does not fit", "no card" in refused(lambda: artist.draw({"painter": "qwen2512-q4", "batch": [{"prompt": "a", "seed": 1}]})))
finally:
    artist.draw, artist.read, artist.picture, fj.time, artist.run_dir = real
    shutil.rmtree(kit, ignore_errors=True)
print(f"\ntest_shots_painter_3574  {OK[0]} ok, {OK[1]} failed")
sys.exit(1 if OK[1] else 0)
