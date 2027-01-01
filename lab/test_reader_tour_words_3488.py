"""HERESY 3488: the Guided Tour's words, docs/tour/ (rooms.json, <lang>/<room>.vtt and the voices recorded for them), held together: the page reads them as they are and has no check of its own.
rooms.json: a room and a step named once, what a step waits for (needs) known to the page, the room its last words lead to there. English and Russian: every told room; another language: the rooms
it has so far (HERESY 3541; the page reads the English for the rest and says so). In each file the steps are those of rooms.json in that order, a cue's id once, a title on each step, the times going forward (estimates and a recording's own alike), the words kept out of the guide. A file that says «Voice: NAME» has that recording
beside it, of a kind the lab serves by its type, no empty one, and as long as its words' times (an Opus or a Vorbis says its length on its last page). Nothing of the machine they were made on in any of it, the recordings' own tags too: a home
folder, a machine's address, a mail; and, in a tree that has the list of private names, none of those.
Named test_reader_*: the voice of the tour is the Narrator's, and the nightly runs every lab/test_reader*.py by itself. Standard library only. python3 lab/test_reader_tour_words_3488.py [ROOT]"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
TOUR = ROOT / "docs" / "tour"
KINDS = {".opus": (b"OggS",), ".ogg": (b"OggS",), ".mp3": (b"ID3", b"\xff"), ".m4a": ()}   # as lab.py names them under /guide/; how each begins
SLACK = 0.05   # a recording's cues may touch: the next begins this much before the last one ends, no more
# a language's words that stay out of the guide, as check-i18n keeps them out of the page; the Studio's name is written with its capital
BANNED = [(("ru", "uk", "be"), r"\b(?:за|пере|раз|об|со|по|вы|до|от|под|при|на|не)?(?:раб|роб)\w*", re.I), (("el",), r"\w*δουλ\w*", re.I), (("ru",), r"\bстуди[яиюейё]\w*", 0), (("en",), r"\bstudio\b", 0)]
MACHINE = r"/(?:home|Users|root)/[\w.]|[A-Za-z]:\\Users|\b192\.168\.\d|\b10\.\d+\.\d+\.\d|[\w.+-]+@[\w-]+\.[a-z]{2,}"
bad = []


def check(what, wrong):
    print(("  FAIL  " if wrong else "  ok    ") + what + ("".join("\n          " + str(w)[:300] for w in wrong[:12]) if wrong else ""))
    bad.extend(wrong)


def secs(t):
    v = 0.0
    for p in t.split(":"):
        v = v * 60 + float(p)
    return v


def ogg_seconds(p):
    """the length an Ogg Opus says on its last page (48 kHz whatever it holds, less what its head tells to skip), None for another kind"""
    b = p.read_bytes()
    head, last = b.find(b"OpusHead"), b.rfind(b"OggS")
    if head < 0 or last < 0:
        return None
    return (int.from_bytes(b[last + 6:last + 14], "little") - int.from_bytes(b[head + 10:head + 12], "little")) / 48000


def read(f):
    """{head: {name: value}, cues: [{id, a, b, text, title}]}, read as the page reads it (heresy-tour.js, parse); what it would pass over in silence is an error here"""
    blocks = re.split(r"\n{2,}", f.read_text(encoding="utf-8").lstrip("\ufeff").replace("\r\n", "\n").strip())
    lines = blocks[0].split("\n")
    if not lines[0].startswith("WEBVTT"):
        raise ValueError("it does not begin with WEBVTT")
    head = dict(m.groups() for m in (re.match(r"([A-Za-z]+):\s*(.*?)\s*$", x) for x in lines[1:]) if m)
    cues, title = [], ""
    for b in blocks[1:]:
        ls = b.split("\n")
        if ls[0].startswith("NOTE"):
            m = re.match(r"NOTE\s+title:\s*(.+)", ls[0])
            title = m[1].strip() if m else title
            continue
        m = re.match(r"([\d:.]+)\s+-->\s+([\d:.]+)", ls[1]) if len(ls) > 2 else None
        if not m:
            raise ValueError("not a cue with an id, its times and its words: " + b[:60].replace("\n", " / "))
        cues.append({"id": ls[0].strip(), "a": secs(m[1]), "b": secs(m[2]), "text": " ".join(ls[2:]).strip(), "title": title})
        title = ""
    if not cues:
        raise ValueError("no words in it")
    return {"head": {k.lower(): v for k, v in head.items()}, "cues": cues}


doc = json.loads((TOUR / "rooms.json").read_text(encoding="utf-8"))
rooms, WHOLE = doc["rooms"], tuple(doc.get("whole") or ())   # whole: the languages with every room; in any other the page says so first and offers English
told = {r["id"]: [s["id"] for s in r["steps"]] for r in rooms if r.get("steps")}
wrong = [f"a room twice: {i}" for i in {r["id"] for r in rooms} if [r["id"] for r in rooms].count(i) > 1]
wrong += [f"{r}: a step twice: {i}" for r, ids in told.items() for i in sorted(set(ids)) if ids.count(i) > 1]
wrong += [f"{r}: a step's id with a point in it: {i}" for r, ids in told.items() for i in ids if "." in i]
wrong += [f"{r['id']}: leads to «{r['next']}», which is not told" for r in rooms if r.get("next") and r["next"] not in told]
page = ROOT / "build" / "tools" / "console" / "heresy-tour.js"
if page.is_file():
    m = re.search(r"var NEEDS = \{(.*?)\n  \};", page.read_text(encoding="utf-8"), re.S)
    needs = set(re.findall(r"^\s*(\w+):", m[1], re.M)) if m else set()
    wrong += [f"{r['id']}/{s['id']}: waits for «{s['needs']}», which the page has no words for" for r in rooms for s in r.get("steps", []) if s.get("needs") and s["needs"] not in needs]
check(f"rooms.json: {len(told)} rooms told, {sum(map(len, told.values()))} steps, each named once, what they wait for and lead to known", wrong)

langs = sorted(p.name for p in TOUR.iterdir() if p.is_dir())
check("English is there, which every other language falls back on", [] if "en" in langs else ["no docs/tour/en"])
full = sorted(l for l in langs if all((TOUR / l / (r + ".vtt")).is_file() for r in told))
check("rooms.json says which languages are whole: " + ", ".join(WHOLE), [] if sorted(WHOLE) == full else [f"whole says {sorted(WHOLE)}, every room is there in {full}"])
voices = []
packs = TOUR / "voices.json"
PACKS = {l: {x["name"] for x in p["files"]} for l, p in json.loads(packs.read_text(encoding="utf-8"))["packs"].items()} if packs.is_file() else {}
for l in langs:
    wrong, total, spoken, here = [], 0.0, 0, 0
    wrong += [f"{l}/{f.name}: no such room in rooms.json" for f in sorted((TOUR / l).glob("*.vtt")) if f.stem not in told]
    for r, steps in told.items():
        f, at = TOUR / l / (r + ".vtt"), f"{l}/{r}"
        if not f.is_file():
            if l in WHOLE:
                wrong.append(f"{at}: no file (the page reads the English)")
            continue
        here += 1
        try:
            d = read(f)
        except ValueError as e:
            wrong.append(f"{at}: {e}")
            continue
        cues, head = d["cues"], d["head"]
        ids = [c["id"] for c in cues]
        total += cues[-1]["b"]
        if head.get("language") != l or not head.get("title"):
            wrong.append(f"{at}: its head says Language «{head.get('language')}», Title «{head.get('title')}»")
        order = list(dict.fromkeys(i.split(".")[0] for i in ids))
        if order != steps:
            wrong.append(f"{at}: its steps are not rooms.json's: " + (", ".join(sorted(set(order) ^ set(steps))) or "another order"))
        if len(set(ids)) != len(ids):
            wrong.append(f"{at}: an id twice: " + ", ".join(sorted(i for i in set(ids) if ids.count(i) > 1)))
        for c, n in zip(cues, cues[1:] + [None]):
            if c["b"] <= c["a"] or (n and n["a"] < c["b"] - SLACK):
                wrong.append(f"{at}/{c['id']}: its times do not go forward")
            if "." not in c["id"] and not c["title"]:
                wrong.append(f"{at}/{c['id']}: a step with no title")
            for ls, rx, how in BANNED:
                m = re.search(rx, c["text"] + " " + c["title"], how) if l in ls else None
                if m:
                    wrong.append(f"{at}/{c['id']}: «{m[0]}»")
        if "silent" in head and ("voice" not in head or not set(head["silent"].split()) <= set(steps)):
            wrong.append(f"{at}: Silent «{head['silent']}» names no steps of it, or it has no voice")
        if "voice" in head:
            v, spoken = head["voice"], spoken + 1
            p = TOUR / l / v
            if not v or "/" in v or "\\" in v or Path(v).suffix.lower() not in KINDS:
                wrong.append(f"{at}: Voice «{v}» is not the name of a recording beside it ({', '.join(KINDS)})")
            elif not p.is_file() and v in PACKS.get(l, ()):   # HERESY 3589: a voice fetched when it is asked for; its size and sum are held by test_tour_voice_3589.py
                pass
            elif not p.is_file():
                wrong.append(f"{at}: Voice «{v}», and no such file beside it")
            else:
                voices.append(p)
                begin, want = p.open("rb").read(4), KINDS[p.suffix.lower()]
                if p.stat().st_size < 1000 or (want and not begin.startswith(want)):
                    wrong.append(f"{at}: {v} is not a recording ({p.stat().st_size} bytes)")
                long = ogg_seconds(p)
                if long is not None and not cues[-1]["b"] - SLACK <= long <= cues[-1]["b"] + 2:
                    wrong.append(f"{at}: {v} is {long:.1f} s long, its words end at {cues[-1]['b']:.1f}")
    if not here:
        wrong.append(f"{l}: a folder with no room in it")
    check(f"{l}: {here} of {len(told)} rooms, {total / 60:.1f} min, {spoken} with a voice", wrong)

terms = ROOT / "heresy" / "MISC" / "private-terms.txt"   # in the dev tree alone: never shipped, so a shipped copy of this test names none of them
private = [x for x in terms.read_text(encoding="utf-8").splitlines() if x.strip() and not x.lstrip().startswith("#")] if terms.is_file() else []
wrong = []
for f in sorted(p for p in TOUR.rglob("*") if p.is_file()) + [Path(__file__).resolve()]:
    where = str(f.relative_to(TOUR)) if TOUR in f.parents else f.name
    if f.suffix in (".vtt", ".json", ".py", ".md", ".txt"):
        text = f.read_text(encoding="utf-8")
    else:   # a recording: its tags stand at its beginning, an MP3's old ones and an M4A's at its end; its words only, 5 letters and more
        b = f.read_bytes()
        text = "\n".join(x.decode("ascii") for x in re.findall(rb"[\x20-\x7e]{5,}", b[:65536] + b"\n" + b[-65536:]))
    m = re.search(MACHINE, text)
    if m and f != Path(__file__).resolve():
        wrong.append(f"{where}: «{m[0]}»")
    if f.suffix in (".vtt", ".json", ".py", ".md", ".txt"):   # a recording's bytes make short words by chance: these are for texts
        wrong += [f"{where}: a private name (line {n} of the list's own)" for n, rx in enumerate(private, 1) if re.search(rx.replace("[[:space:]]", r"\s"), text + "\n" + where, re.I)]
check("nothing of the machine they were made on" + (f", none of the {len(private)} private names" if private else ""), wrong)
print(f"\n{'FAIL' if bad else 'ok'}: {len(langs)} languages, {len(voices)} recordings, {len(bad)} wrong")
sys.exit(1 if bad else 0)
