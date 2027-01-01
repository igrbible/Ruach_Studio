"""HERESY 3573 (the audit of 28.12.2026, A-126, A-100): every job the lab can show has a name a person understands, in every language of the page, and no
key of its table on the screen («ab aa5ef0…», « ·  · started»). Every way a job gets into the table is read out of the sources, so a new kind without a name
is caught here. No card, no model, nothing of the Studio's.    python3 lab/test_job_names_3573.py"""
import importlib.util
import json
import re
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
spec = importlib.util.spec_from_file_location("lab_under_test", HERE / "lab.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)
import cards_busy  # noqa: E402
import daw  # noqa: E402

bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:400] + ")"))
    if not ok:
        bad.append(what)


TMP = Path(tempfile.mkdtemp(prefix="job-names-3573-"))
lab.OUTPUTS = TMP
lab.ACT_FILE = TMP / "lab-activity.jsonl"
lab.ACT["lines"].clear()
TAKE = "20261228-101112-01-old-man"

# ── every key a job is put under, out of the sources: a table's key built from words in quotes
kinds, src = set(), {}
for f in ("lab.py", "artist.py", "reader.py", "voiceguard.py"):
    src[f] = (HERE / f).read_text(encoding="utf-8")
for m in re.finditer(r"""\b(?:key|jk)(?:, [\w, ]+)? = [^\n]*?f?["']([a-z][a-z0-9]*)[: ]""", src["lab.py"]):
    kinds.add(m.group(1))
for f in ("artist.py", "reader.py"):
    kinds |= set(re.findall(r"""H\["jobs"\]\[f?["']([a-z]+):""", src[f])) | set(re.findall(r"""\bkey = f?["']([a-z]+):""", src[f]))
kinds |= set(re.findall(r"""key, p, still, t0 = f["']([a-z]+):""", src["voiceguard.py"])) | set(re.findall(r"""key = f?["']([a-z]+):""", src["voiceguard.py"]))
kinds |= {"train", "listen"}                          # act_now's own rows
puts = len(re.findall(r"^ +(?:job = )?jobs\[\w+\] = ", src["lab.py"], re.M))
check("the sources were read: the kinds the lab has today are among them", {"stems", "upscale", "remaster", "debuzz", "gate", "daw", "plugin", "midi", "midiexport", "orchestra", "midilanes", "ab",
      "spectrum", "timing", "textend", "inspect", "art", "video", "backing", "arrangement", "decode256", "eqb", "artist", "reader", "voice"} <= kinds and puts > 20, (sorted(kinds), puts))
page = HERE.parent / "build" / "tools" / "console"
cats = {p.name[len("heresy-i18n-"):-3]: p.read_text(encoding="utf-8") for p in sorted(page.glob("heresy-i18n-*.js"))}
for k in sorted(kinds):
    says = lab.ACT_SAY.get(k)
    check(f"{k}: «{says}», its own words and not its key", bool(says) and (says != k or k in ("remaster", "debuzz", "spectrum")), says)   # these three are words
    if says and cats:
        lost = [c for c, t in cats.items() if f'\n"{says}":' not in t and "\n" + json.dumps(says) + ":" not in t]
        check("  in every language of the page", not lost, lost)
check("the twelve catalogs were there to look in", len(cats) == 12, sorted(cats))
# its reader's review (29.12.2026: in Russian and Ukrainian a lane's second bounce, «Вокал · сведение 2», read as its second mix): a bounce and a mix are told apart
for c, t in cats.items():
    said = [re.search(r'\n"\{0\} · ' + k + r'": "([^"]*)"', t) for k in ("bounce", r"mix \{1\}")]
    word = [re.sub(r"\{\d\}|[·\s]+", " ", m.group(1)).strip().lower() if m else "" for m in said]
    check(f"  {c}: a bounce («{word[0]}») and a mix («{word[1]}») are not one word", all(word) and word[0] != word[1], word)

# ── each of them in the table, as the strip, the queue, the log and the busy cards say it
RAW = re.compile(r"\b[0-9a-f]{12,}\b|\b\d{8}-\d{6}-[0-9a-f]{4}\b")
KEYS = {"ab": ("ab " + "a5ef0" * 4, {"kind": "ab", "says": "Old Man, Old Man (2)"}), "gloss": (TAKE + ".derived_x_vocals.flac", {"kind": "gloss", "says": TAKE}),
        "artist": ("artist:20261228-101010-ab12", {"kind": "artist", "says": "a lighthouse in the snow"}), "reader": ("reader:20261228-101010-ab12", {"label": "The Book of Jonah"}),
        "daw": (f"daw:{TAKE}:daw-20261228-101010", {"kind": "daw", "label": "DAW mix"}), "bounce": (f"daw:{TAKE}:bounce-20261228-101010", {"kind": "bounce", "label": "Bounce in place, dry"}),
        "recording": ("timing:rec-07342b42c980c5f9-7d3adba5", {"kind": "timing"}),   # Match sections' timing, in the table since the review
        "plugin": (f"plugin:{TAKE}:plugin-ruach-match-20261228-101010", {"kind": "plugin", "label": "Match to a reference"})}
for k in sorted(kinds | {"bounce", "gloss", "recording"} - {"train", "listen"}):
    if k in ("train", "listen"):
        continue
    key, job = KEYS.get(k, (f"{k}:{TAKE}:x", {"kind": k}))
    lab.jobs.clear(); lab.ACT["seen"].clear(); lab.ACT["lines"].clear()
    lab.jobs[key] = dict(job, status="running", started=time.time() - 9, since=time.time() - 9)
    r = lab.act_now()[0]
    shown = " · ".join(str(x) for x in (r["what"], r.get("label"), r.get("title")) if x)
    check(f"{k} shown: «{shown}»", shown and not RAW.search(shown) and key not in shown and "None" not in shown and r["what"] != k or k in ("remaster", "debuzz", "spectrum"), r)
    check("  its words once", not (r.get("label") and str(r["label"]).startswith(r["what"])), r)
    lab.act_look()
    line = (lab.ACT["lines"] or [[0, ""]])[-1][1]
    check(f"  in the log: {line[9:]}", " ·  · " not in line and not RAW.search(line) and line.rstrip().endswith("started"), line)
    lab.jobs[key]["gpu"] = 1
    held = cards_busy._lab_job_on(1)
    check("  and among those who hold a card", held and not RAW.search(held), held)
lab.jobs.clear()
key = KEYS["ab"][0]
lab.jobs[key] = dict(KEYS["ab"][1], status="failed", error="one of them has no sound", started=time.time())
lab.ACT["lines"].clear(); lab.ACT["seen"].clear()
lab.act_look()
check("a failure is said with its name too", "First and second" in lab.ACT["lines"][-1][1] and not RAW.search(lab.ACT["lines"][-1][1]), lab.ACT["lines"][-1])
lab.jobs.clear()
lab.jobs["stems:t1:four"] = {"status": "running"}
lab.jobs["stems:t10:four"] = {"status": "running"}
(TMP / "t1").mkdir()
(TMP / "t1" / "request.json").write_text("{}", encoding="utf-8")
got = [j["key"] for j in lab.derived_list("t1")["running"]]
check("a take's own jobs alone hang on its tree, not those of a take whose name goes on from it", got == ["stems:t1:four"], got)
lab.jobs.clear()
for k in ("remaster", "debuzz", "gate"):
    lab.jobs[f"{k}:{TAKE}:x"] = {"status": "queued", "started": time.time(), "kind": k}
check("a job of the processor waits its turn, not a card", all(r.get("turn") for r in lab.act_now()), lab.act_now())
lab.jobs.clear()

# ── A-100: a lane's version as a person reads it
for m, f, mine, want in (({"kind": "gate"}, {"name": "tape 4 dB"}, True, "Digital Gateway \u00b7 tape 4 dB"), ({"kind": "debuzz", "strength": 0.8}, {"name": "debuzz 80 %"}, False, "Debuzz \u00b7 80 %"),
                         ({"kind": "upscale", "mode": "high"}, {"name": "x"}, False, "Upscale \u00b7 high"), ({"kind": "plugin", "label": "Match"}, {"name": "Vocals, matched"}, True, "Vocals, matched"),
                         ({"kind": "plugin", "label": "Match"}, {}, False, "Match")):
    check(f"a version made by {m['kind']}: «{want}»", daw.version_word(m, f, mine) == want, daw.version_word(m, f, mine))
import shutil  # noqa: E402
shutil.rmtree(TMP, ignore_errors=True)
print("all good" if not bad else f"{len(bad)} failed: {bad}")
sys.exit(bool(bad))
