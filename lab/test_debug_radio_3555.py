"""HERESY 3555: the debug journal brings the Broadcaster's own words: radio.log holds the keeper's log, the tower's and the air's of each channel, a channel
and the station only by their marks; a stream sent elsewhere (send-*.log, feed.log) stays out, and the README says so; no station, no radio.log.
    .venv/bin/python lab/test_debug_radio_3555.py"""
import json
import sys
import tempfile
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import debugbundle as db  # noqa: E402

bad = []


def check(what, ok, got=""):
    print(("PASS " if ok else "FAIL ") + what + ("" if ok else "  (" + str(got)[:600] + ")"))
    if not ok:
        bad.append(what)


def no_journalctl(*a, **k):
    raise FileNotFoundError("journalctl")


def made(k):
    b = db.bundle(k, k / "outputs", {"events": [], "salt": "5a175a17"})
    with zipfile.ZipFile(db.path(k, b["id"])) as z:
        return b, {n: z.read(n).decode("utf-8") for n in z.namelist()}


db.subprocess.run = no_journalctl
with tempfile.TemporaryDirectory() as d:
    k = Path(d)
    (k / "logs").mkdir()
    (k / "logs" / "lab.log").write_text("[lab] up\n", encoding="utf-8")
    b, f = made(k)
    check("no station: no radio.log, and the README says nothing of one", "radio.log" not in f and "radio.log" not in f["README.md"], list(f))
    r = k / "user" / "radio"
    for c, name in (("rock", "Наш рок"), ("a", "Quiet hours")):
        (r / "channels" / c).mkdir(parents=True)
        (r / "channels" / c / "channel.json").write_text(json.dumps({"name": name}), encoding="utf-8")
    (r / "station.json").write_text(json.dumps({"name": "Radio Secretgarden"}), encoding="utf-8")
    L = r / "run" / "log"
    L.mkdir(parents=True)
    (k / "logs" / "radio.log").write_text("[keeper] 03:03:11 on · radio · a process of its own\n[keeper] 03:04:00 air:rock gave no sign for 26 s: started anew\n", encoding="utf-8")
    (L / "tower.log").write_text("[tower] on 127.0.0.1:7781\n[tower] http://127.0.0.1:7781/rock/live.mp3: a rock in the way\n", encoding="utf-8")
    (L / "air-rock.log").write_text("[air rock] 03:05:00 disk: «Наш рок» waits\n", encoding="utf-8")
    (L / "air-a.log").write_text("x" * 400 + "\n" + "[air a] a hole: Radio Secretgarden\n", encoding="utf-8")
    (L / "air-rock.old.log").write_text("OLDWORDS\n", encoding="utf-8")
    (L / "send-rock.log").write_text("[send rock] up at elsewhere\n", encoding="utf-8")
    (L / "feed.log").write_text("[feed] to my.server\n", encoding="utf-8")
    was, db.CHILD_TAIL = db.CHILD_TAIL, 120
    b, f = made(k)
    db.CHILD_TAIL = was
    t = f.get("radio.log", "")
    check("the keeper's words are there", "gave no sign for 26 s" in t and "logs/radio.log" in t, t)
    check("the tower's and each air's too", "[tower] on 127.0.0.1:7781" in t and "disk:" in t and "a hole" in t, t)
    check("a long log: its end, from a whole line", "xxx" not in t, t)
    check("the channels only as marks, one mark a channel", "rock]" not in t and "air:rock" not in t and "/rock/" not in t and "[air a]" not in t and len({w for w in db.re.findall(r"ch#\w+", t)}) == 3, t)
    check("a word that only looks like a channel stays", "a rock in the way" in t, t)
    check("nor the names of a channel and of the station", "Наш рок" not in t and "Secretgarden" not in t, t)
    check("a stream sent elsewhere and an old log stay out", "elsewhere" not in t and "my.server" not in t and "OLDWORDS" not in t, t)
    check("the README tells of it", "- radio.log:" in f["README.md"] and "left out" in f["README.md"], f["README.md"])
    check("the page is told of the file", b["files"].get("radio.log", 0) > 0, b)
print(f"test_debug_radio_3555  {len(bad)} failed")
sys.exit(1 if bad else 0)
