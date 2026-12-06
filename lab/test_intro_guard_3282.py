"""HERESY 3282: the torn-intro guard and its fix (lab/intro_guard.py), and the page's twin (heresy-abc.js introGuard, introFill) held to it.
Fixtures (test_intro_guard_3282/): four scores the release planned for itself whose openings came out torn (round 5 of a friend's test,
02.12.2026: dark openings 56 · 40 · 31 · 17 % by holes.py), a cover's score given to the same release (clean, 0 %), and two written here:
a slow intro of held notes alone and one of arpeggios. The API's /score/intro-check and /songs' intro_guard and intro_fill through
api.handle, the engine a stand-in that keeps what it was sent.
    .venv/bin/python lab/test_intro_guard_3282.py [heresy-abc.js]"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import abc_tools as A  # noqa: E402
import api  # noqa: E402
import intro_guard as G  # noqa: E402

FIX = HERE / "test_intro_guard_3282"
bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:400] + ")"))
    if not ok:
        bad.append(what)


HEAD = 'X:1\nT:\nM:4/4\nL:1/16\nQ:1/4=66\nV: Vocal clef=treble name="Vocal Melody" snm="Vocal"\nV: Ins clef=treble name="Ins Melody" snm="Inst."\nK:Am\n'
VERSE = '% verse\nV: Vocal\n"Am"A4c4e8|"F"f4e4c8|"C"e4d4c8|"G"d16|\nV: Ins\nZ4|\n'
BALLAD_HELD = HEAD + '% intro\n' + ''.join('V: Vocal\n"Am"z16|"F"z16|"C"z16|"G"z16|\nV: Ins\n' + ins + '\n' for ins in
                                          ("A,16|F,8A,8|C16-|C8B,8|", "A,8E8|F,16|E8C8|D16|", "A,16|F,8A,8|C12E4|D16|")) + VERSE
BALLAD_ARP = HEAD + '% intro\n' + ''.join('V: Vocal\n"Am"z16|"F"z16|"C"z16|"G"z16|\nV: Ins\n' + ins + '\n' for ins in
                                         ("A,2C2E2A2E2C2A,2C2|F,2A,2C2F2C2A,2F,2A,2|C2E2G2c2G2E2C2E2|G,2B,2D2G2D2B,2G,2B,2|",) * 3) + VERSE
TORN = sorted(FIX.glob("torn-*.abc"))
COVER = (FIX / "cover-clean.abc").read_text(encoding="utf-8")


def voice_lines(text, name):
    lines, out = text.rstrip("\n").split("\n"), []
    for i, ln in enumerate(lines):
        if ln == f"V: {name}":
            out.append(lines[i + 1])
    return out


print("the guard on the scores")
check("four torn openings, four scores", len(TORN) == 4, [p.name for p in TORN])
for p in TORN:
    abc = p.read_text(encoding="utf-8")
    c = G.check(abc)
    check(f"{p.name}: flagged ({len(c['tears'])} tears, {c['share']:.0%} of its first {c['lead_s']:.0f} s still)", c["read"] and c["flagged"], c)
    f = G.fill(abc)
    after = G.check(f["abc"])
    check(f"{p.name}: filled ({f['filled']} gaps, {f['notes']} notes of {f['chord']}), not flagged after, no tear left", f["filled"] > 0 and not after["flagged"] and not after["tears"], after)
    s0, s1 = A.parse_abc(abc), A.parse_abc(f["abc"])
    check(f"{p.name}: the voice, its chord symbols, every bar and meter as they were", s0.voices["Vocal"].notes == s1.voices["Vocal"].notes and
          s0.voices["Vocal"].chords == s1.voices["Vocal"].chords and s0.voices["Ins"].bars == s1.voices["Ins"].bars and s0.bpm == s1.bpm)
    check(f"{p.name}: every Vocal line byte for byte", voice_lines(abc, "Vocal") == voice_lines(f["abc"], "Vocal"))
    voc = min(n[0] for n in s0.voices["Vocal"].notes)
    old = {(n[0], n[1]) for n in s0.voices["Ins"].notes if n[0] < voc}
    new = {(n[0], n[1]) for n in s1.voices["Ins"].notes}
    check(f"{p.name}: the riff kept: every note of the lead-in still starts where it did, on its pitch", old <= new, sorted(old - new)[:4])
    check(f"{p.name}: the Ins line after the voice comes in untouched", [n for n in s0.voices["Ins"].notes if n[0] >= voc] == [n for n in s1.voices["Ins"].notes if n[0] >= voc])
    key = G.tonic(s0.voices["Ins"].keys[0][1])
    added = [n for n in s1.voices["Ins"].notes if (n[0], n[1]) not in old and n[0] < voc]
    check(f"{p.name}: the notes added are the key chord's ({f['chord']})", added and all((n[1] - key[0]) % 12 in ((0, 3, 7) if key[1] else (0, 4, 7)) for n in added),
          [(str(n[0]), n[1]) for n in added[:6]])

for name, abc in (("the cover's score (sung clean)", COVER), ("a slow intro of held notes alone", BALLAD_HELD), ("an intro of arpeggios", BALLAD_ARP)):
    c = G.check(abc)
    f = G.fill(abc)
    check(f"{name}: read, not flagged, nothing to fill (the score as it was)", c["read"] and not c["flagged"] and f["filled"] == 0 and f["abc"] == abc, (c, f["filled"]))
c = G.check(BALLAD_HELD)
check("the held-notes intro: no tear at all (no riff before its long notes)", c["tears"] == [], c["tears"])

broken = BALLAD_HELD.replace("K:Am\n", "")
c = G.check(broken)
check("a score the lab's reader refuses: said unread with its reason, never «not torn»", c["read"] is False and c["why"] and c["flagged"] is False, c)

print("the API")
sent = []
api._engine = lambda path, body=None, timeout=60: (sent.append((path, body)), {"id": "job-1"})[1]
ctx = {"collection": None, "config_dir": lambda: HERE, "outputs": HERE}
torn = TORN[0].read_text(encoding="utf-8")
code, out = api.handle("POST", "/api/v1/score/intro-check", {}, json.dumps({"abc": torn}).encode(), {}, ctx)
check("/score/intro-check: flagged, the tears said, no score back unasked", code == 200 and out["flagged"] and out["tears"] and "abc" not in out, out)
code, out = api.handle("POST", "/api/v1/score/intro-check", {}, json.dumps({"abc": torn, "fill": True}).encode(), {}, ctx)
check("/score/intro-check with fill: the filled score, as intro_guard.fill writes it", code == 200 and out.get("abc") == G.fill(torn)["abc"] and out["filled"] > 0, out.get("filled"))
code, out = api.handle("POST", "/api/v1/score/intro-check", {}, json.dumps({"abc": COVER, "fill": True}).encode(), {}, ctx)
check("/score/intro-check with fill on a clean score: not flagged, nothing filled", code == 200 and not out["flagged"] and "abc" not in out, out)
code, out = api.handle("POST", "/api/v1/score/intro-check", {}, json.dumps({"abc": ""}).encode(), {}, ctx)
check("/score/intro-check without a score: 400 in words", code == 400 and "abc" in out.get("error", ""), out)
song = {"style": "rock", "lyrics": "[Verse]\nla", "mode": "full", "abc": torn, "duration": 45}
code, out = api.handle("POST", "/api/v1/songs", {}, json.dumps(song).encode(), {}, ctx)
check("/songs with a torn score: intro_guard flagged in the answer; sung as given (off by default)", code == 202 and out["intro_guard"]["flagged"] and
      "intro_filled" not in out and sent[-1][1]["abc"] == torn, {k: out.get(k) for k in ("intro_guard", "intro_filled")})
code, out = api.handle("POST", "/api/v1/songs", {}, json.dumps(dict(song, intro_fill=True)).encode(), {}, ctx)
check("/songs with intro_fill: the engine gets the filled score, the answer says what was filled", code == 202 and out["intro_filled"]["filled"] > 0 and
      sent[-1][1]["abc"] == G.fill(torn)["abc"], out.get("intro_filled"))
code, out = api.handle("POST", "/api/v1/songs", {}, json.dumps(dict(song, abc=COVER, intro_fill=True)).encode(), {}, ctx)
check("/songs with intro_fill on a clean score: sung as given, nothing said filled", code == 202 and not out["intro_guard"]["flagged"] and
      "intro_filled" not in out and sent[-1][1]["abc"] == COVER, out.get("intro_filled"))
spec = api.openapi()
check("the OpenAPI says /score/intro-check and intro_fill", "/score/intro-check" in spec["paths"] and
      "intro_fill" in spec["paths"]["/songs"]["post"]["requestBody"]["content"]["application/json"]["schema"]["properties"])

print("the page's twin (heresy-abc.js)")
js = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / "build/tools/console/heresy-abc.js"
node = shutil.which("node") or str(Path.home() / ".nvm/versions/node/v22.17.1/bin/node")
if js.is_file() and os.path.exists(node) and "introFill" in js.read_text(encoding="utf-8"):
    cases = [p.read_text(encoding="utf-8") for p in TORN] + [COVER, BALLAD_HELD, BALLAD_ARP, broken]
    with tempfile.TemporaryDirectory() as d:
        Path(d, "in.json").write_text(json.dumps(cases))
        Path(d, "run.js").write_text("""global.window = {};
eval(require("fs").readFileSync(%s, "utf8"));
const A = global.window.HeresyAbc, list = JSON.parse(require("fs").readFileSync(%s, "utf8"));
console.log(JSON.stringify(list.map(abc => { const g = A.introGuard(abc); let f = null; try { f = A.introFill(abc); } catch (e) { f = { error: e.message }; } return { g, f }; })));
""" % (json.dumps(str(js)), json.dumps(str(Path(d, "in.json")))))
        r = subprocess.run([node, str(Path(d, "run.js"))], capture_output=True, text=True)
    check("node read the page's module", r.returncode == 0, r.stderr[-600:])
    if r.returncode == 0:
        for abc, o in zip(cases, json.loads(r.stdout)):
            p = G.check(abc)
            same = p["read"] == o["g"]["read"] and p["flagged"] == o["g"]["flagged"] and len(p.get("tears", [])) == len(o["g"].get("tears", []))
            if p["read"]:
                pf = G.fill(abc)
                same = same and pf["abc"] == o["f"]["abc"] and pf["filled"] == o["f"]["filled"] and pf["chord"] == o["f"]["chord"]
            check(f"the page's guard and fill as the lab's: {'flagged' if p['flagged'] else 'read' if p['read'] else 'unread'}, filled byte for byte", same, (p.get("flagged"), o["g"].get("flagged")))
else:
    print("  --    the page's twin not checked here (no node, or heresy-abc.js without introFill)")

print(f"\ntest_intro_guard_3282: {'FAIL ' + str(len(bad)) if bad else 'all green'}")
sys.exit(1 if bad else 0)
