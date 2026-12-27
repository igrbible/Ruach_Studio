"""HERESY 3519 · the one gate of the Radio: what may never be heard outside, by the recipe and never by a flag, through each of its doors: the rota, the
stand-ins, a jingle, the Librarian's tag, the owner's own hand in the line, the air itself.   .venv/bin/python lab/test_radio_gate.py"""
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "2")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import soundfile as sf
import collection
import radio
import radio_prep as rp

BAD = 0


def check(ok, what):
    global BAD
    BAD += not ok
    print(("  ok   " if ok else "  FAIL ") + what, flush=True)


T = Path(tempfile.mkdtemp(prefix="radio-gate-"))
OUT, USER = T / "outputs", T / "user"
(T / "heresy" / "MISC").mkdir(parents=True)
USER.mkdir()
TERMS = T / "heresy" / "MISC" / "private-terms.txt"
TERMS.write_text("# names\nSecretSinger\n", encoding="utf-8")
rng = np.random.default_rng(1)
SND = (rng.standard_normal((48000 * 24, 2)) * 0.05).astype(np.float32)


def take(name, req=None, meta=None, files=None, where=None):
    d = (where or OUT) / name
    d.mkdir(parents=True, exist_ok=True)
    (d / "request.json").write_text(json.dumps(dict({"title": name, "style": "rock, female vocal", "lyrics": f"[verse]\nwords of {name} that are quite long enough"}, **(req or {}))) if not isinstance(req, str) else req, encoding="utf-8")
    (d / "meta.json").write_text(json.dumps(dict({"title": name.title(), "model": "RS-FTW-4.6B-BF16", "created": 1798000000}, **(meta or {}))), encoding="utf-8")
    sf.write(d / "audio.flac", SND, 48000)
    for k, v in (files or {}).items():
        p = d / k
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(v if isinstance(v, str) else json.dumps(v), encoding="utf-8")


VOICE, FREE = "voice-ru-m-somebody", "voice-ru-m-baritenor-117"
take("good")
take("published", {"loras": [{"id": FREE + "/x.safetensors", "scale": 0.5}]})
take("private-voice", {"loras": [{"id": VOICE + "/checkpoint-e8.0.safetensors", "scale": 1}]})
take("group-voice", {"lora_groups": {"verse": [{"id": VOICE, "scale": 1}]}})
take("adapter-voice", {"adapters": [{"name": VOICE + "-e2"}]})
take("term-voice", {"loras": [{"id": "secretsinger-v2", "scale": 1}]})
take("model-term", meta={"model": "RS-SecretSinger-Q8_0"})
take("flagged", {"private_voice": True})
take("child", {"parent": "private-voice", "semantic_keep": "1,2,3"})
take("grandchild", {"parent": "child"})
take("orphan", {"parent": "gone-for-good", "semantic_tokens": "1,2"})
take("reborn", {"parent": "gone-for-good"})
take("broken", "{not json")
take("mix", {"take_mix": {"take": "good", "branch": "daw-1"}})
take("good", files={"derived/daw-1/manifest.json": {"kind": "daw", "lanes": [{"path": "derived/stems-1/voc.flac"}]}, "derived/stems-1/manifest.json": {"kind": "stems", "voice_of": "private-voice"}})
take("clean-mix", {"take_mix": {"take": "published", "branch": "daw-2"}}, files={})
take("published", {"loras": [{"id": FREE + "/x.safetensors", "scale": 0.5}]}, files={"derived/daw-2/manifest.json": {"kind": "daw", "lanes": []}})
take("import", meta={"model": "import"})
take("from-import", {"parent": "import", "semantic_keep": "1"})
take("reading", {"reader": {"voices": {"a": "stock:one"}}}, {"model": "reader"})
take("cloned", {"reader": {"voices": {"a": "my-uncle"}}}, {"model": "reader"})
take("named", meta={"title": "Song for SecretSinger"})
take("workshop", meta={"title": "38a · Berlin Techno · 4.6B v1"})
take("binned", {"parent": "trashed"})
take("trashed", {"loras": [{"id": VOICE}]}, where=T / "trash" / "2026-12-20")
for n in ("down", "blind", "archived", "hidden"):
    take(n)
take("no-sound")
(OUT / "no-sound" / "audio.flac").unlink()
marks = {"gems": [], "ratings": {"down": -1}, "hidden": ["hidden"], "blind": ["B"], "archived": ["A"], "workspaces": {"B": ["blind"], "A": ["archived"]}, "radio": {}}
(USER / "collection.json").write_text(json.dumps(marks), encoding="utf-8")
M = collection.load(USER)
g = rp.Gate(T, OUT, M)

WHY = {"good": "", "published": "", "private-voice": "voice", "group-voice": "voice", "adapter-voice": "voice", "term-voice": "private", "model-term": "private", "flagged": "private", "child": "voice",
       "grandchild": "voice", "orphan": "parent", "reborn": "", "broken": "recipe", "mix": "voice", "clean-mix": "", "import": "import", "from-import": "import", "reading": "reading", "cloned": "reading",
       "named": "title", "workshop": "", "binned": "voice", "down": "down", "blind": "blind", "archived": "archived", "hidden": "hidden", "no-sound": "no_audio", "nowhere": "gone", "../good": "name"}
for t, w in WHY.items():
    r = g.may(t, "a")
    check(r["why"] == w and r["ok"] == (not w), f"{t}: {'may' if not w else 'may not (' + w + ')'}" + ("" if r["why"] == w else f" but the gate says {r['why'] or 'may'}"))
for was, now in (("Gospel · №23 · золотая середина · посыл −9 дБ, сырой", "Gospel"), ("Bossa (pt-BR) · шаг 55000 (золотая цепочк", "Bossa"), ("Song (Live)", "Song (Live)"), ("Тело · золотая осень", "Тело · золотая осень"), ("Aulos (Ancient Double Pipe)", "Aulos (Ancient Double Pipe)")):
    check(rp.air_title(was) == now, f"«{was}» is read on the air as «{now}»")
check(g.may("workshop")["title"] == "Berlin Techno" and "title" in g.may("workshop")["warn"], "a workshop's title is replaced for the air")
check(g.may("archived", "a", tag="in")["ok"] and g.may("hidden", "a", tag="in")["ok"] and not g.may("down", "a", tag="in")["ok"] and not g.may("blind", "a", tag="in")["ok"],
      "his own tag lifts the archive and the hidden, never a thumb down or a blind probe")
check(not g.may("private-voice", "a", tag="in")["ok"], "no tag opens a private voice")
check(rp.Gate(T, OUT, M, rights=["import"]).may("import")["ok"] and not rp.Gate(T, OUT, M, rights=["import"]).may("from-import")["ok"], "the right is said for each source")
check(not rp.Gate(T, OUT, M, own_voices=[VOICE]).may("private-voice")["ok"], "the private list opens for nobody, not for an own voice either")
check(g.may("cloned", kind="programme")["why"] == "cloned" and g.may("reading", kind="programme")["ok"], "a reading airs as a programme, a cloned voice only with consent")
TERMS.write_text("ok\n(broken[\n", encoding="utf-8")
check(rp.Gate(T, OUT, M).may("good")["why"] == "list", "a list that does not read lets nothing out")
TERMS.unlink()
check(rp.Gate(T, OUT, M, own_voices=[VOICE]).may("private-voice")["ok"] and not rp.Gate(T, OUT, M).may("private-voice")["ok"], "an owner without a list may allow his own voice by its name, and only so")
TERMS.write_text("SecretSinger\n", encoding="utf-8")
(OUT / "good" / "request.json").write_text(json.dumps({"title": "good", "loras": [{"id": VOICE}]}), encoding="utf-8")
check(not g.may("good")["ok"], "a recipe that changed is read again")
take("good")
(OUT / "good" / "derived" / "stems-1" / "manifest.json").write_text("{}", encoding="utf-8")
check(g.may("good")["ok"] and g.may("mix")["ok"], "and a mix of clean stems may")
(OUT / "good" / "derived" / "stems-1" / "manifest.json").write_text(json.dumps({"kind": "stems", "voice_of": "private-voice"}), encoding="utf-8")

# through every door, as the lab opens them
radio.setup(T, OUT, lambda: USER)
os.environ["RUACH_RADIO_DIR"] = str(USER / "radio")
s = radio.at("")
s.start_threads = lambda: None
no = [t for t, w in WHY.items() if w in ("voice", "private", "parent", "recipe", "title")]
for t in ("good", "published"):
    rp.prep(OUT / t)
for t in no:
    if t != "broken":
        rp.prep(OUT / t)
_, x = s.post_channel({"op": "make", "fields": {"name": "A"}})
c = x["channel"]["id"]
_, r = s.post_tag({"takes": no + ["good"], "channel": c, "to": "in"})
check(r["tagged"] == ["good"] and set(r["no"]) == set(no), "the Librarian's tag: refused with the reason, each of them")
m = collection.load(USER)
m["radio"] = {t: {c: "in"} for t in no + ["good", "published"]}                # written by a hand past the door
m["gems"] = list(no)
collection.save(USER, m)
for t in no:
    s.post_take({"name": t, "op": "jingle", "c": c})
    s.post_take({"name": t, "op": "reserve", "c": c})
s.turn(c, force=True)
air = {i["take"] for i in s.plan(c)["items"]}
check(air == {"good", "published"}, f"the rota: only what may ({sorted(air)})")
s.reserve(c)
stand = {i["take"] for i in rp.get_json(s.cdir(c) / "reserve" / "reserve.json")["items"]}
check(stand and stand <= {"good", "published"}, f"the stand-ins: only what may ({sorted(stand)})")
bad = [s.post_plan({"c": c, "op": "add", "take": t})[0] for t in no]
check(set(bad) == {409}, "the owner's own hand in the line: refused, with words")
import onair
a = onair.Air.__new__(onair.Air)
a.id, a.outputs, a.dir, a.gate_ = c, OUT, s.cdir(c), rp.Gate(T, OUT, None)
check(all(a.file_of({"id": "x", "kind": "song", "take": t})[0] is None for t in no) and a.file_of({"id": "x", "kind": "song", "take": "good"})[0], "the air itself, with a plan written by hand")
check(a.file_of({"id": "x", "kind": "voice", "file": "../../../../outputs/private-voice/audio.flac", "air": {}})[0] is None, "a file outside the channel's own folder is not opened")
tk = s.takes()
check(set(tk["no"]) >= set(no) - {"broken"} and all(tk["no"][t]["say"] for t in tk["no"]), "the headphones say why")
pub = json.dumps(rp.get_json(s.cdir(c) / "plan.json"))
check(VOICE not in pub and "RS-FTW-4.6B-BF16" not in pub, "no adapter's or working model's name goes into the plan")
for raw, want in (("RS-FTW-4.6B-BF16", "YuE2-RS-FTW-4.6B"), ("RS-FTW-4.6B-Q8_0", "YuE2-RS-FTW-4.6B"), ("4.6B-secret-merge", "YuE2"), ("P2-ear-0.8", "YuE2"), ("", "YuE2")):
    check(rp.public_model(raw) == want, f"model {raw or '(none)'} is said {want}")
shutil.rmtree(T)
print("radio_gate:", "FAILED" if BAD else "all good")
sys.exit(1 if BAD else 0)
