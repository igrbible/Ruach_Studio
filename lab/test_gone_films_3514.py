#!/usr/bin/env python3
"""HERESY 3514, 3516: a take deleted for good takes its films and its hero's photographs with it, and a take only in the trash keeps every one of them. In a
studio of its own in a temporary folder, over the lab's own forget_gone and the Library's own trash.   .venv/bin/python lab/test_gone_films_3514.py"""
import json
import os
import shutil
import sys
import tempfile
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import artist  # noqa: E402
import collection  # noqa: E402
import frames_job  # noqa: E402
import h3_shots  # noqa: E402
import hero_photos  # noqa: E402
import upscale_shots  # noqa: E402
import vg_night  # noqa: E402
import video_gone  # noqa: E402
import videographer as V  # noqa: E402

fails = 0


def check(what, ok, said=""):
    global fails
    fails += not ok
    print(("PASS " if ok else "FAIL ") + what + ("" if ok else f"  ({str(said)[:700]})"))


# the names every maker gives, asked of the makers themselves: a new kind of file that the list does not know fails here
def everything(kit, n):
    d = kit / "user/videos"
    out = [V._file(kit, n), V.animatic_path(kit, n), V.edit_path(kit, n), d / (n + ".animatic.part"), d / (n + ".edit.zip.part"), d / (n + ".json.123-456.part"), d / (n + ".clip.part")]
    for sh in V.SUFFIX:
        for draft in (False, True):
            c = V.clip_path(kit, n, sh, draft)
            out += [c, V.settings_path(c), V.view_path(c), V.settings_path(c).with_suffix(".settings-part")]
        v = V.view_path(V.clip_path(kit, n, sh))
        out.append(v.with_name(v.name[:-4] + ".part.mp4"))
    for sh in V.REEL_SUFFIX:
        c = V.reel_path(kit, n, sh)
        out += [c, V.settings_path(c), V.view_path(c)]
    dirs = [V.frames_dir(kit, n), V.shots_dir(kit, n), d / (n + ".reels"), hero_photos.folder(kit, n)]
    return out, dirs


def film(kit, n):
    fs, ds = everything(kit, n)
    for x in ds:
        (x / "off").mkdir(parents=True)
        (x / "a.jpg").write_bytes(b"x")
        (x / "off" / "b.jpg").write_bytes(b"x")
    for f in fs:
        if f.suffix == ".part" and "json" not in f.name and "zip" not in f.name:
            f.mkdir()
            (f / "f.jpg").write_bytes(b"x")
        else:
            f.write_text(json.dumps({"name": n, "title": n, "shots": [], "seconds": 10}) if f == V._file(kit, n) else "x")
    for w in ("face", "figure"):
        (hero_photos.folder(kit, n) / (w + ".jpg")).write_bytes(b"x")
    return len(fs) + len(ds)


def left(kit, n):
    return sorted(p.name for p in (kit / "user/videos").iterdir() if p.name.startswith(n + "."))


with tempfile.TemporaryDirectory() as tmp:
    kit = Path(tmp)
    out, cfg, vids = kit / "outputs", kit / "user", kit / "user/videos"
    vids.mkdir(parents=True)
    jobs, lock = {}, threading.Lock()
    artist.setup(kit=kit, jobs=jobs, lock=lock, say=lambda s: None, outputs=out)
    src = (HERE / "lab.py").read_text(encoding="utf-8")
    ns = dict(KIT=kit, OUTPUTS=out, collection=collection, artist=artist, reader=None, video_gone=video_gone, config_dir=lambda: cfg, jobs=jobs, jobs_lock=lock, sys=sys)
    exec(compile(src[src.index("def films_stopped("):src.index("def prune_loop(")], "lab.py", "exec"), ns)
    forget_gone = ns["forget_gone"]

    def take(n):
        (out / n).mkdir(parents=True)
        (out / n / "meta.json").write_text(json.dumps({"title": n.upper()}))

    def purge(n):
        day = [i for i in collection.trash_list(kit)["items"] if i["name"] == n][0]["day"]
        r = collection.trash_empty(kit, [{"day": day, "name": n}], config_dir=cfg)["emptied"]
        return r, forget_gone(r)
    names = ("song", "song.v2", "song-2", "20261226-101010-01-a", "keep")
    for n in names:
        take(n)
        many = film(kit, n)
    whole = {n: left(kit, n) for n in names}
    check(f"every name a maker gives is known as the take's own ({many} of them)", all(len(video_gone.files(kit, n)) == many for n in names), {n: len(video_gone.files(kit, n)) for n in names})
    check("  and a take whose name begins with another's is not taken for it", not any(p.name.startswith("song.v2") for p in video_gone.files(kit, "song")))

    # the copies of the photographs in the Artist's runs, and a run of another hero
    run = artist.home() / "20261226-100000-aaaa"
    run.mkdir(parents=True)
    for r in ("ref-01.jpg", "ref-02.jpg", "01-16x9-s1.png"):
        (run / r).write_bytes(b"x")
    (run / "run.json").write_text(json.dumps({"id": run.name, "refs_from": {"ref-01.jpg": "hero:song/figure", "ref-02.jpg": "hero:keep/face"}, "status": "done"}))
    up = upscale_shots._root(kit) / "song--20261226-0-gpu0"
    (up / "in").mkdir(parents=True)
    (up / "in" / "a.mp4").write_bytes(b"x")
    (up / "job.json").write_text(json.dumps({"name": "song", "pid": 0, "items": []}))

    collection.trash_move(kit, out, ["song"], cfg)
    said = forget_gone()
    check("in the trash: every film, picture and photograph stays, through the hourly pass too", left(kit, "song") == whole["song"] and (run / "ref-01.jpg").is_file() and not said, (said, left(kit, "song")))
    day = collection.trash_list(kit)["items"][0]["day"]
    collection.trash_restore(kit, out, [{"day": day, "name": "song"}], cfg)
    check("  given back from the trash, whole", left(kit, "song") == whole["song"] and V.get(kit, "song").get("exists"))

    collection.trash_move(kit, out, ["song"], cfg)
    got, said = purge("song")
    mine = [n for n in left(kit, "song") if not n.startswith("song.v2.")]
    check("deleted for good: nothing of it is left", got == ["song"] and mine == [] and not up.exists(), mine)
    check("  the Artist's copy of its photograph gone, the other hero's and the painted picture there", not (run / "ref-01.jpg").exists() and (run / "ref-02.jpg").is_file() and (run / "01-16x9-s1.png").is_file())
    check("  said in the log", any("the films of 1 take(s) deleted (song)" in x for x in said), said)
    check("  every other take's untouched: song.v2, song-2, keep", all(left(kit, n) == whole[n] for n in ("song.v2", "song-2", "keep")))
    check("  nothing written down to try again", not (vids / ".gone").exists())

    # two copies of a name in the trash; one deleted
    collection.trash_move(kit, out, ["song-2"], cfg)
    old = collection.trash_dir(kit) / "2000-01-01"
    old.mkdir()
    os.replace(collection.trash_dir(kit) / day / "song-2", old / "song-2")
    take("song-2")
    collection.trash_move(kit, out, ["song-2"], cfg)
    r = collection.trash_empty(kit, [{"day": "2000-01-01", "name": "song-2"}], config_dir=cfg)["emptied"]
    forget_gone(r)
    check("one of two copies in the trash deleted: the films stay for the other", left(kit, "song-2") == whole["song-2"])
    got, said = purge("song-2")
    check("  the last one deleted: they go", left(kit, "song-2") == [])

    # HERESY 3548: the trash emptied by itself after its term asks nobody: one turn of the lab's own hourly loop, the take gone and its films there
    n = "20261101-090000-01-old"
    take(n)
    film(kit, n)
    before = left(kit, n)
    collection.trash_move(kit, out, [n], cfg)
    marks = collection.load(cfg)
    marks["trash_days"] = 30
    collection.save(cfg, marks)

    class Turn(Exception):
        pass

    def turn(days):                                       # the clock `days` on; the sleep at the turn's end stops the loop
        def stop(_):
            raise Turn
        real = time.time
        loop = dict(ns, prune_cache=lambda: 0, time=type("T", (), {"sleep": staticmethod(stop)}))
        exec(compile(src[src.index("def forget_gone("):src.index('if __name__ == "__main__":', src.index("def prune_loop("))], "lab.py", "exec"), loop)
        time.time = lambda: real() + days * 86400
        try:
            loop["prune_loop"]()
        except Turn:
            pass
        finally:
            time.time = real
    turn(3)
    check("the trash's own term, not yet come: the take is there", [i["name"] for i in collection.trash_list(kit)["items"]] == [n] and left(kit, n) == before)
    turn(31)
    check("  come: the take is emptied, its plan, clips and reels stay and the room lists them, through the next hour too",
          not collection.trash_list(kit)["items"] and left(kit, n) == before and n in {p["name"] for p in V.listing(kit)["plans"]}, left(kit, n))
    turn(32)
    check("  and the hour after", left(kit, n) == before)
    marks = collection.load(cfg)
    marks["trash_days"] = 0
    collection.save(cfg, marks)
    for f in [f for f in (vids).iterdir() if f.name.startswith(n + ".")]:
        shutil.rmtree(f) if f.is_dir() else f.unlink()

    # deleted past the trash by the engine, and a name of nothing; films whose take went before 3514
    film(kit, "orphan")
    forget_gone()
    check("the hourly pass sweeps no films by itself: those whose take went long ago stay", len(left(kit, "orphan")) == many)
    said = forget_gone(["keep", "../x", "", "never"])
    check("a name still in the library, a path, a name of nothing: nothing goes, nothing said", left(kit, "keep") == whole["keep"] and not said, said)
    a = src.index('if op == "gone":')
    route = src[a:src.index('raise ValueError("move, restore', a)]
    check("the lab's «gone» asks the library and the trash first, and never when the library is not there", "OUTPUTS.is_dir()" in route and "trash_names" in route and "exists()" in route)

    # at work: an order in the night queue, a clip being cut, a shot on a card, the photographs being painted from
    n = "20261226-101010-01-a"
    vg_night._write(kit, {"orders": [{"name": n, "state": "waiting", "film": True}, {"name": "keep", "state": "waiting"}], "done": []})
    frames_job.JOBS[n] = {"state": "running", "todo": [1, 2], "total": 2, "done": 0, "errors": [], "started": time.time()}
    jobs[f"video:{n}:clip"] = {"status": "running"}
    jobs["video:keep:clip"] = {"status": "running"}
    sp = h3_shots._root(kit) / "gpu1-h3"
    sp.mkdir(parents=True)
    (sp / f"{n}--001--1.json").write_text(json.dumps({"name": n, "out": str(V.shots_dir(kit, n) / "001-1.mp4")}))
    (sp / f"{n}--002--1.run").write_text(json.dumps({"name": n}))
    h3_shots._alive = lambda d: {"pid": 1}                # a worker at the shot
    run2 = artist.home() / "20261226-100001-bbbb"
    run2.mkdir()
    (run2 / "ref-01.jpg").write_bytes(b"x")
    (run2 / "run.json").write_text(json.dumps({"id": run2.name, "refs_from": {"ref-01.jpg": f"hero:{n}/face"}}))
    jobs["artist:" + run2.name] = {"status": "running"}
    collection.trash_move(kit, out, [n], cfg)
    got, said = purge(n)
    check("at work: its order off the queue, its drawing, its clip and its waiting shot stopped, the other take's not",
          [o["name"] for o in vg_night._read(kit)["orders"]] == ["keep"] and frames_job.JOBS[n]["cancel"] and jobs[f"video:{n}:clip"].get("cancel") and not jobs["video:keep:clip"].get("cancel") and not (sp / f"{n}--001--1.json").exists(), said)
    check("  the room's list of plans reads on beside what is written down", {p["name"] for p in V.listing(kit)["plans"]} == {"song.v2", "keep", "orphan"}, V.listing(kit))
    check("  the films gone at once; the photographs wait whole while they are painted from, and it is written down", left(kit, n) == [n + ".hero"] and (run2 / "ref-01.jpg").is_file()
          and json.loads((vids / ".gone").read_text()) == [n] and any("not all deleted yet" in x for x in said), (left(kit, n), said))
    (sp / f"{n}--002--1.run").unlink()                    # the shot in hand is finished, and its worker made the folder again
    V.shots_dir(kit, n).mkdir()
    (V.shots_dir(kit, n) / "002-1.mp4").write_bytes(b"x")
    jobs.pop("artist:" + run2.name), jobs.pop(f"video:{n}:clip")
    frames_job.JOBS[n]["state"] = "stopped"
    said = forget_gone()
    check("  the next hourly pass takes the rest: the late shot, the photographs, the Artist's copy", left(kit, n) == [] and not (run2 / "ref-01.jpg").exists() and not (vids / ".gone").exists(), (left(kit, n), said))
    (vids / ".gone").write_text(json.dumps(["keep"]))
    forget_gone()
    check("  a name written down that is in the library again is left alone", left(kit, "keep") == whole["keep"] and not (vids / ".gone").exists())
print(("FAILED " if fails else "all passed ") + str(fails))
sys.exit(1 if fails else 0)
