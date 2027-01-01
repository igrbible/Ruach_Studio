"""HERESY 3574 (the audit of 28.12.2026, A-36, A-112, A-113): a set and a run are named in any alphabet, each its own; a set never takes another's place in
silence; the old ones that stepped aside are not in the list; a track ffmpeg cannot read is named, without its command line. No card, some seconds.
    .venv/bin/python lab/test_trainer_names_3574.py"""
import json
import shutil
import subprocess
import sys
import tempfile
import time
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import cards_busy  # noqa: E402
import name_rule  # noqa: E402
import train_trends  # noqa: E402
import training as T  # noqa: E402

OK = [0, 0]


def check(name, ok, got=""):
    OK[0 if ok else 1] += 1
    print(("  ok    " if ok else "  FAIL  ") + name + ("" if ok else "  (" + str(got)[:600] + ")"))


def refused(fn):
    try:
        fn()
    except (ValueError, FileNotFoundError) as e:
        return str(e)
    return ""


print("the names")
GOOD = ["первый-набор", "другой-набор", "夜の歌", "שיר-ראשון", "Ελλάδα_2", "हिन्दी-गीत", "Ру́ах", "Café", "set-1.2", "FTW-4.6B-clean-2026-11-25"]
BAD = ["", "a b", "a/b", "..", ".hidden", "-x", "набор/../x", "🎧", "a\n", "x" * 65, "歌" * 61, "a:b", "a*"]
check("letters and digits of any alphabet, with their marks", all(name_rule.plain(n) for n in GOOD), [n for n in GOOD if not name_rule.plain(n)])
check("no spaces, slashes, dots at the head, controls, nor a name a file could not hold", not any(name_rule.plain(n) for n in BAD), [n for n in BAD if name_rule.plain(n)])
node = shutil.which("node") or next((str(p) for p in sorted((Path.home() / ".nvm/versions/node").glob("*/bin/node"))), "")
page = next((p for p in (HERE.parent / "build/tools/console/heresy-train.js", HERE.parent / "wt-m5-build/tools/console/heresy-train.js") if p.is_file()), None)
if node and page:
    src = page.read_text(encoding="utf-8")
    fn = src[src.index("  function plainName(s)"):src.index("  function nameOf(")]
    asked = GOOD + ["плохое имя / 🎧", "другой набор", "третий", "🎧 / *", "  . пробел в начале", "и" * 90, "夜" * 90, "e\u0301te\u0301", "../../etc"]
    got = json.loads(subprocess.run([node, "-e", fn + "\nprocess.stdout.write(JSON.stringify(" + json.dumps(asked) + ".map(plainName)))"], capture_output=True, text=True, check=True, encoding="utf-8").stdout)
    said = dict(zip(asked, got))
    check("the page makes a name the lab takes of anything written, or none", all(not n or name_rule.plain(n) for n in got) and all(said[g] == unicodedata.normalize("NFC", g) for g in GOOD), said)
    check("different names stay different; one with no letter is asked for again", len({said[x] for x in ("плохое имя / 🎧", "другой набор", "третий")}) == 3 and said["другой набор"] == "другой-набор" and said["🎧 / *"] == "", said)
else:
    print("  -     no node or no page here")
units = [T._unit(n) for n in GOOD]
check("a run's unit: ASCII, short, its own; a Latin name's as it was", all(u.isascii() and len(u) < 100 and " " not in u for u in units) and len(set(units)) == len(units) and T._unit("r1") == "ruach-train-r1", units)

kit = Path(tempfile.mkdtemp(prefix="trainer-names-"))
try:
    P = T.paths(kit)
    for x in ("raw", "prepared", "runs"):
        P[x].mkdir(parents=True, exist_ok=True)
    for name in ("первый-набор", "r1"):
        (P["runs"] / name).mkdir()
        (P["runs"] / name / "run.json").write_text(json.dumps({"name": name}), encoding="utf-8")
    rest = T._unit("первый-набор")[len("ruach-train-"):]
    check("a unit alive is known by its run's own name", T.run_of_unit(kit, rest) == "первый-набор" and T.run_of_unit(kit, "r1") == "r1" and T.run_of_unit(kit, "gone") == "gone", rest)
    cards_busy.H.update(training=T, kit=kit)
    cards_busy.gpu_apps, cards_busy.unit_of = lambda: [(1, 0, 9000)], lambda pid: "ruach-train-" + rest
    check("and so is who holds a card", cards_busy.holders()[0]["who"] == "первый-набор", cards_busy.holders())
    check("its trends open by it", train_trends.run_dir(P["runs"], "первый-набор").name == "первый-набор" and "no run named" in refused(lambda: train_trends.run_dir(P["runs"], "../r1")))

    if not shutil.which("ffmpeg"):
        print("  -     no ffmpeg here")
        sys.exit(1 if OK[1] else 0)
    for d in ("голоса", "other"):
        (P["raw"] / d).mkdir()
        for i in range(2):
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"sine=frequency={220 + 110 * i}:duration=1", str(P["raw"] / d / f"песня {i}.wav")], check=True)
    whole = [{"file": f"песня {i}.wav", "include": True} for i in range(2)]

    def made(**spec):
        T.prepare(kit, dict({"from": "голоса", "style": "folk", "tracks": whole}, **spec))
        for _ in range(600):
            j = T.prepare_status(unicodedata.normalize("NFC", spec["name"]))
            if j["status"] != "running":
                return j
            time.sleep(0.05)

    names = lambda: [x["name"] for x in T.datasets(kit, with_runs=False)["prepared"]]   # noqa: E731
    print("the sets")
    a, b = made(name="первый-набор"), made(name="другой-набор")
    check("two names, two sets", a["status"] == b["status"] == "done" and sorted(names()) == ["другой-набор", "первый-набор"], (a, b, names()))
    no = refused(lambda: made(name="другой-набор", **{"from": "other"}))
    check("a set of another folder under a name taken: refused, the one there untouched", "is there already" in no and json.loads((P["prepared"] / "другой-набор" / "dataset.json").read_text(encoding="utf-8"))["from"] == "голоса", no)
    made(name="другой-набор", replace=True, **{"from": "other"})
    left = [d.name for d in P["prepared"].iterdir() if d.name.startswith(".")]
    check("asked for by name, it goes in, the old one aside whole", json.loads((P["prepared"] / "другой-набор" / "dataset.json").read_text(encoding="utf-8"))["from"] == "other" and len(left) == 1 and (P["prepared"] / left[0] / "001.wav").is_file(), left)
    check("and the old one is not among the sets to train on", sorted(names()) == ["другой-набор", "первый-набор"], names())
    made(name="первый-набор")
    check("the same folder made again, as before", sorted(names()) == ["другой-набор", "первый-набор"])

    print("a broken track")
    (P["raw"] / "голоса" / "мусор.wav").write_bytes(b"not a sound at all" * 40)
    (P["raw"] / "голоса" / "пусто.mp3").write_bytes(b"")
    j = made(name="с-мусором", tracks=whole + [{"file": "мусор.wav"}, {"file": "пусто.mp3"}])
    e = j.get("error", "")
    check("both named at once with what is wrong, and what to do", j["status"] == "failed" and "мусор.wav (" in e and "пусто.mp3 (" in e and e.startswith("2 of 4 tracks") and "untick" in e, e)
    check("no command line, no paths", "ffmpeg'" not in e and "-ar" not in e and str(kit) not in e, e)
    check("nothing half made is left", not (P["prepared"] / "с-мусором").exists() and not list(P["prepared"].glob("*.part")))
finally:
    shutil.rmtree(kit, ignore_errors=True)
print(f"\ntest_trainer_names_3574  {OK[0]} ok, {OK[1]} failed")
sys.exit(1 if OK[1] else 0)
