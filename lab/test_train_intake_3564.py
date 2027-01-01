#!/usr/bin/env python3
"""HERESY 3564: a folder of songs brought into the Trainer (lab/train_intake.py), on a Studio of its own in a temporary folder: what is taken and what is not
and why, words beside a song (.txt, .lrc, a Windows text), the same song twice, a way that climbs out, a stop, a folder on this computer, a full disk, an
import cut off with its lab, and that the Trainer's own scan reads what came; words with no [Section] in them; names a disk does not take, names too long in
bytes, folders ten deep, two names that would become one; a disk that fills up on the way, or refuses; two imports at once; a take's folder that says
«never for training», from the page too. Real sounds, made and read by ffmpeg.
  .venv/bin/python lab/test_train_intake_3564.py"""
import os
import shutil
import subprocess
import sys
import tempfile
import time
from collections import namedtuple
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import train_intake as t  # noqa: E402
import training  # noqa: E402

bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:600] + ")"))
    if not ok:
        bad.append(what)


def refused(fn, words):
    try:
        fn()
    except (ValueError, FileNotFoundError) as e:
        return words in str(e) or print("     said:", e)
    return False


def sound(p, hz=220, s=2, *more):
    p.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"sine=frequency={hz}:duration={s}", "-ac", "2", *more, str(p)], check=True)
    return p.read_bytes()


base = Path(tempfile.mkdtemp(prefix="ruach-3564-"))
try:
    kit, src = base / "kit", base / "Мои песни"
    raw = kit / "datasets" / "raw"
    one = sound(src / "01 Утро.flac", 220)
    sound(src / "Album" / "02 Road.mp3", 330)
    sound(src / "03 Phone.m4a", 440)
    sound(src / "04 Old.aiff", 550)
    sound(src / "05 Never.flac", 660, 2, "-metadata", "comment=" + __import__("no_train").MARK)
    (src / "00 copy.flac").write_bytes(one)
    (src / "01 Утро.txt").write_bytes("[Verse]\r\nСвет над рекой".encode("cp1251"))
    (src / "Album" / "02 Road.lrc").write_text("[ar: me]\n[00:01.00][Verse]\n[00:02.50]Night road, <00:03.10>carry me\n", encoding="utf-8")
    (src / "03 Phone.style.txt").write_text("folk, soft", encoding="utf-8")
    (src / "Lost.txt").write_text("lost", encoding="utf-8")
    (src / "cover.jpg").write_bytes(b"\xff\xd8\xff\xe0 a picture")
    (src / "06 Broken.wav").write_bytes(b"RIFF\x24\x00\x00\x00WAVEfmt ")
    (src / ".hidden.flac").write_bytes(one)
    before = {p: p.read_bytes() for p in src.rglob("*") if p.is_file()}

    def end(j):
        for _ in range(300):
            s = t.state(j["id"])
            if s["status"] != "open":
                return s
            time.sleep(0.1)
        raise SystemExit("the import never ended")

    d = end(t.folder(kit, {"path": str(src)}))
    took = {r["file"]: r for r in d["rows"] if r["state"] == "taken"}
    left = {r["file"]: r["why"] for r in d["rows"] if r["state"] == "left"}
    check("a folder of this computer comes in under its own name, its subfolders too", d["status"] == "done" and d["name"] == "Мои песни" and (raw / "Мои песни" / "Album" / "02 Road.mp3").is_file(), d)
    check("  taken: three songs, two with words, a style line", d["songs"] == 3 and d["words"] == 2 and "03 Phone.style.txt" in took, d)
    check("  the same song twice: the one with words beside it is kept, the other said", "01 Утро.flac" in took and left.get("00 copy.flac") == "the same song as 01 Утро.flac", left)
    check("  left out, each with its reason", left.get("05 Never.flac") == t.W_NEVER and left.get("Lost.txt") == t.W_LOOSE and left.get("cover.jpg") == t.W_KIND and
          left.get("04 Old.aiff", "").startswith("Refused") and left.get("06 Broken.wav", "").startswith("Refused"), left)
    check("  what lies in the Trainer's folder is what was taken, nothing hidden, nothing half-made", {str(p.relative_to(raw / "Мои песни")) for p in (raw / "Мои песни").rglob("*") if p.is_file()} ==
          {"01 Утро.flac", "01 Утро.txt", "03 Phone.m4a", "03 Phone.style.txt", os.path.join("Album", "02 Road.mp3"), os.path.join("Album", "02 Road.lrc"), os.path.join("Album", "02 Road.txt")} and
          not list(raw.glob(".incoming-*")))
    check("  the folder named is as it was", before == {p: p.read_bytes() for p in src.rglob("*") if p.is_file()})
    s = {r["file"].replace("\\", "/"): r for r in training.scan(kit, "Мои песни")["tracks"]}
    check("the Trainer's own scan reads them: the words, an .lrc's without its times, the song's own style", s["01 Утро.flac"]["lyrics"] == "[Verse]\nСвет над рекой" and
          s["Album/02 Road.mp3"]["lyrics"] == "[Verse]\nNight road, carry me" and s["03 Phone.m4a"]["style"] == "folk, soft", s)
    check("a second time: a name of its own, the first one left alone", end(t.folder(kit, {"path": str(src)}))["name"] == "Мои песни 2" and (raw / "Мои песни").is_dir())

    j = t.begin(kit, {"name": "../up/ and: out", "files": 3, "bytes": 1000})
    check("a page's folder: its name made a plain one; not in the Trainer's list until it is whole", "/" not in j["name"] and ":" not in j["name"] and not j["name"].startswith(".") and
          [r["name"] for r in training.datasets(kit, False)["raw"]] == ["Мои песни", "Мои песни 2"], j)
    r = t.put(kit, j["id"], "../../../../etc/01.flac", one)
    check("  a way that climbs out stays inside", r["state"] == "taken" and not (base / "etc").exists() and all(".incoming-" in str(p) for p in raw.rglob("01.flac")), r)
    check("  a stop leaves nothing", t.stop(kit, j["id"])["status"] == "stopped" and not list(raw.glob(".incoming-*")) and refused(lambda: t.put(kit, j["id"], "2.flac", one), "was stopped"))
    j = t.begin(kit, {"name": "empty", "files": 1, "bytes": 1})
    t.put(kit, j["id"], "a.txt", b"words")
    e = t.finish(kit, j["id"])
    check("no song in it: nothing is made, said", e["status"] == "empty" and not (raw / "empty").exists() and not list(raw.glob(".incoming-*")), e)

    check("a folder that is not there; the Trainer's own; one with no songs; a test page: each refused in words", refused(lambda: t.folder(kit, {"path": str(base / "no")}), "There is no folder") and
          refused(lambda: t.folder(kit, {"path": str(raw / "Мои песни")}), "the Trainer's already") and refused(lambda: t.folder(kit, {"path": str(kit)}), "") and
          refused(lambda: t.folder(kit, {"path": str(src)}, "claude"), "a test page") and refused(lambda: t.folder(kit, {"path": "relative"}), "There is no folder"))
    (base / "texts").mkdir()
    (base / "texts" / "a.txt").write_text("x")
    check("  nor a folder of texts alone", refused(lambda: t.folder(kit, {"path": str(base / "texts")}), "No songs in"))
    real, t.shutil.disk_usage = t.shutil.disk_usage, lambda p: namedtuple("U", "total used free")(1, 1, 10 ** 9)
    check("a full disk: refused before a byte is copied", refused(lambda: t.begin(kit, {"name": "x", "files": 1, "bytes": 5}), "not enough room") and not list(raw.glob(".incoming-*")))
    t.shutil.disk_usage = real
    j = t.begin(kit, {"name": "cut", "files": 2, "bytes": 10})
    (raw / ".incoming-notours").mkdir()
    check("an import cut off with its lab is swept at the next start, and only it", t.sweep(kit) == 1 and (raw / ".incoming-notours").is_dir() and (raw / "Мои песни").is_dir())
    shutil.rmtree(raw / ".incoming-notours")

    # ---- the hostile reader's list (28.12.2026)
    def page(name, files, end_=True):                  # as the page brings a folder: file by file
        j = t.begin(kit, {"name": name, "files": len(files), "bytes": sum(len(b) for _, b in files)})
        rows = [t.put(kit, j["id"], n, b) for n, b in files]
        return (t.finish(kit, j["id"]) if end_ else j), rows

    tones = [sound(base / f"tone{i}.flac", 200 + 37 * i, 1) for i in range(8)]
    lrc = "[ar: me]\n[00:01.00]Night road carry me\n[00:02.50]Carry me home\n".encode()
    plain = "Свет над рекой\nИ тишина\n".encode()
    d, _ = page("untagged", [("a.flac", tones[0]), ("a.lrc", lrc), ("b.flac", tones[1]), ("B.TXT", plain), ("c.flac", tones[2]), ("c.txt", b"folk, soft, male voice\n"), ("d.flac", tones[3]),
                             ("d.txt", b"(only a cue)\n"), ("e.flac", tones[4]), ("e.lrc", b"[00:01.00]First words\n[00:03.00][Chorus]\n[00:04.00]More\n"), ("f.flac", tones[5]), ("f.txt", b"folk, soft\n[Lyrics]\nHere it goes\n")])
    s = {r["file"]: r for r in training.scan(kit, "untagged")["tracks"]}
    check("words with no [Section] are words to the Trainer: an .lrc's, a .txt's, an ending in capitals", s["a.flac"]["lyrics"] == "[Verse]\nNight road carry me\nCarry me home" and
          s["b.flac"]["lyrics"] == "[Verse]\nСвет над рекой\nИ тишина", [(x["file"], x["lyrics"], x["hints"]) for x in s.values()])
    check("  the words of an .lrc before its first section are kept too; a caption's style line stays a hint", s["e.flac"]["lyrics"] == "[Verse]\nFirst words\n[Chorus]\nMore" and
          s["f.flac"]["lyrics"] == "Here it goes" and s["f.flac"]["hints"] == ["folk, soft"], (s["e.flac"], s["f.flac"]))
    check("  one line of tags is the song's style, not its words", s["c.flac"]["style"] == "folk, soft, male voice" and s["c.flac"]["lyrics"] == "", s["c.flac"])
    check("  a text the Trainer would read nothing from is said, and what is counted is what it reads", {r["file"]: r["why"] for r in d["rows"] if r["state"] == "left"} == {"d.txt": t.W_EMPTY} and
          d["words"] == sum(1 for r in s.values() if r["lyrics"]) == 4, d)
    hand = base / "by hand"
    hand.mkdir()
    (hand / "a.flac").write_bytes(tones[0]); (hand / "b.flac").write_bytes(tones[1]); (hand / "a.lrc").write_bytes(lrc); (hand / "b.txt").write_bytes(plain)   # noqa: E702
    e = end(t.folder(kit, {"path": str(hand)}))
    s = {r["file"]: r["lyrics"] for r in training.scan(kit, e["name"])["tracks"]}
    check("  so from a folder of this computer, whose own files stay as they are", all(v.startswith("[Verse]\n") for v in s.values()) and len(s) == 2 and (hand / "a.lrc").read_bytes() == lrc and
          (hand / "b.txt").read_bytes() == plain, s)

    long = "あ" * 100
    d, rows = page("names", [(f"{long}.flac", tones[0]), (f"{long}.txt", plain), (f"{long}い.flac", tones[1]), (f"{long}い.lrc", lrc), ("what?.flac", tones[2]), ("what?.txt", plain),
                             ("what*.flac", tones[3]), ("what*.lrc", lrc), ("n" * 180 + ".FLAC", tones[4])])
    s = [r for r in training.scan(kit, "names")["tracks"]]
    check("names of 300 bytes, names of signs a disk does not take: all in, each song with its own words", d["songs"] == 5 and d["words"] == 4 and d["left"] == 0 and
          sorted(r["lyrics"].count("\n") for r in s) == [0, 2, 2, 2, 2] and sum("Night" in r["lyrics"] for r in s) == 2, d)
    check("  the report keeps the person's names; no ending is lost", d["rows"][0]["file"] == long + ".flac" and all(Path(r["file"]).suffix == ".flac" for r in s))
    deep = "/".join("abcdefgh")
    d, rows = page("deep", [(f"x/{deep}/1.flac", tones[0]), (f"y/{deep}/1.flac", tones[1]), (f"y/{deep}/1.txt", plain)])
    s = training.scan(kit, "deep")["tracks"]
    check("folders nine deep do not fall together, and a song without words takes none from another album's song of its number", d["songs"] == 2 and len({r["file"] for r in s}) == 2 and sum(bool(r["lyrics"]) for r in s) == 1, s)
    d, rows = page("takes", [("one/audio.flac", tones[0]), ("one/meta.json", b'{"no_train": true}'), ("two/audio.flac", tones[1]), ("two/meta.json", b'{"title": "x"}'), ("three/audio.flac", tones[0])])
    check("a take's folder that says «never for training», brought by the page: its song stays out, wherever its copy lies", d["songs"] == 1 and
          {r["file"]: r["why"] for r in d["rows"] if r["file"].endswith("flac") and r["state"] == "left"} == {"one/audio.flac": t.W_NEVER, "three/audio.flac": t.W_NEVER}, d)

    import errno
    keep, calls = t.upload_guard.keep, []

    def filling(code):
        def f(*a, **k):
            calls.append(1)
            if len(calls) > 2:
                raise OSError(code, os.strerror(code))
            return keep(*a, **k)
        return f

    four = base / "four"
    four.mkdir()
    for i in range(4):
        (four / f"{i}.flac").write_bytes(tones[i])
    for code, words in ((errno.ENOSPC, t.W_FULL), (errno.EIO, t.W_DISK.format(os.strerror(errno.EIO)))):
        calls.clear()
        t.upload_guard.keep = filling(code)
        e = end(t.folder(kit, {"path": str(four)}))
        check(f"the disk that {'fills up' if code == errno.ENOSPC else 'fails'} on the way: the whole import is off, with the true reason, and nothing of it stays", e["status"] == "failed" and e["error"] == words and
              not (raw / "four").exists() and not list(raw.glob(".incoming-*")), e)
        calls.clear()
        j = t.begin(kit, {"name": "four", "files": 4, "bytes": 10})
        t.put(kit, j["id"], "0.flac", tones[0]); t.put(kit, j["id"], "1.flac", tones[1])   # noqa: E702
        check("  the page is told the same, and at its next file too", refused(lambda: t.put(kit, j["id"], "2.flac", tones[2]), words) and refused(lambda: t.put(kit, j["id"], "3.flac", tones[3]), words) and
              refused(lambda: t.finish(kit, j["id"]), words) and not list(raw.glob(".incoming-*")))
    t.upload_guard.keep = keep
    read, t.Path.read_bytes = t.Path.read_bytes, lambda p: (_ for _ in ()).throw(OSError(errno.EIO, "x")) if p.name == "1.flac" else read(p)
    e = end(t.folder(kit, {"path": str(four)}))
    t.Path.read_bytes = read
    check("  a file that cannot be read is one row, and the rest comes in", e["status"] == "done" and e["songs"] == 3 and [r["why"] for r in e["rows"] if r["state"] == "left"] == [t.W_READ], e)
    real, t.shutil.disk_usage = t.shutil.disk_usage, lambda p: namedtuple("U", "total used free")(1, 1, 10 ** 10)
    a = t.begin(kit, {"name": "a", "files": 1, "bytes": 6 * 10 ** 9})
    check("two at once do not count the same free space", refused(lambda: t.begin(kit, {"name": "b", "files": 1, "bytes": 6 * 10 ** 9}), "4.0 GB are free"))
    t.stop(kit, a["id"])
    b = t.begin(kit, {"name": "b", "files": 1, "bytes": 6 * 10 ** 9})
    t.stop(kit, b["id"])
    t.shutil.disk_usage = real
finally:
    shutil.rmtree(base, ignore_errors=True)
print("all good" if not bad else f"{len(bad)} failed")
sys.exit(1 if bad else 0)
