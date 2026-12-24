"""HERESY 3490: a language model writes a chosen part of the score. A stand-in for the model behind the lab's own OpenRouter route (llm_hosts.chat) answers
right, wrong, late, with prose around, with too many bars, with the whole score and a neighbour bar changed; the page's own module (heresy-scoreai.js, with
the Studio's parser and edit guard) asks, checks and asks again. No network, no card. python3 lab/test_score_llm_3490.py (RUACH_TREE: another tree's root)"""
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import llm_hosts  # noqa: E402

ROOT = Path(os.environ.get("RUACH_TREE") or HERE.parent)
JS = ROOT / "build/tools/console"
bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:600] + ")"))
    if not ok:
        bad.append(what)


# a little song of our own: a note held over a bar line, one of them off the key, a bar of 2/4, a run of resting bars, a chord a transcriber writes
SONG = "\n".join(["X:1", "T:", "M:4/4", "L:1/16", "Q:1/4=120", 'V: Vocal clef=treble name="Vocal Melody" snm="Vocal"', 'V: Ins clef=treble name="Ins Melody" snm="Inst."', "K:Dm",
                  "% intro", "V: Vocal", '"Dm"z16|"Gm"z16|', "V: Ins", "D4F4A4d4|d4B4G8-|",
                  "% verse", "V: Vocal", '"Dm"A4A4F4D4|"Gm7(9)"G4G4B8|"C"c4c4G4^F4-|"F"F4A8z4|', "V: Ins", "G4z12|Z3|",
                  "V: Vocal", "M:2/4", '"A7"A4^c4|', "V: Ins", "M:2/4", "Z|",
                  "% chorus", "V: Vocal", "M:4/4", '"Dm"d8A8|"Bb"B8F8|"C"c8G8|"Dm"A16|', "V: Ins", "M:4/4", "Z4|"]) + "\n"


class Model(BaseHTTPRequestHandler):
    script, seen, delay = [], [], 0.0

    def log_message(self, *a):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        Model.seen.append({"body": body, "auth": self.headers.get("Authorization", "")})
        text = Model.script.pop(0) if len(Model.script) > 1 else Model.script[0]
        time.sleep(Model.delay)
        out = json.dumps({"choices": [{"message": {"content": text}}], "usage": {"completion_tokens": 7}}).encode()
        try:
            self.send_response(200)
            self.send_header("Content-Length", str(len(out)))
            self.end_headers()
            self.wfile.write(out)
        except OSError:
            pass                                       # the page did not wait


tmp = tempfile.mkdtemp(prefix="score3490-")


class Lab(BaseHTTPRequestHandler):
    """what lab.py does with /llm/openrouter/chat/completions, nothing else"""
    def log_message(self, *a):
        pass

    def do_POST(self):
        code, out = llm_hosts.chat(tmp, "t", self.rfile.read(int(self.headers["Content-Length"])))
        try:
            self.send_response(code)
            self.send_header("Content-Length", str(len(out)))
            self.end_headers()
            self.wfile.write(out)
        except OSError:
            pass


def serve(h):
    s = ThreadingHTTPServer(("127.0.0.1", 0), h)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s, f"http://127.0.0.1:{s.server_address[1]}"


RUNNER = r"""
import fs from "node:fs"; import vm from "node:vm";
globalThis.window = globalThis; globalThis.document = { readyState: "loading", addEventListener() {} };
const o = JSON.parse(fs.readFileSync(0, "utf8")); for (const f of ["instrumental.js", "heresy-abc.js", "heresy-invariants.js", "heresy-recite.js", "heresy-scoreai.js"]) vm.runInThisContext(fs.readFileSync(o.js + "/" + f, "utf8"), { filename: f });
const X = globalThis.HeresyScoreAI, out = [];
const ask = (ms) => async (messages) => { const r = await fetch(o.url, { method: "POST", signal: AbortSignal.timeout(ms), body: JSON.stringify({ model: "stand/in", messages, max_tokens: 900 }) }), d = await r.json(); if (!r.ok) throw new Error(d.error); return d.choices[0].message.content; };
for (const t of o.tasks) { try { const S = X.song(t.abc), J = X.job(S, t.job); if (t.direct !== undefined) { const r = X.take(S, J, t.direct, t.last); out.push({ ok: true, abc: r.abc, notes: r.notes.map((n) => X.fill(n[0], n[1])), marks: r.marks, lyrics: t.lyrics ? X.lyricsWith(t.lyrics, S, J) : null }); continue; }
    if (t.only === "messages") { out.push({ messages: X.messages(S, J), grammar: X.grammar(S, J), schema: X.schema(S, J) }); continue; }
    const r = await X.run(S, J, ask(t.ms || 8000)); out.push({ ok: r.ok, tries: r.tries.map((x) => x.say), abc: r.ok ? r.result.abc : null, notes: r.ok ? r.result.notes.map((n) => X.fill(n[0], n[1])) : null }); } catch (e) { out.push({ error: e.message, ours: !!e.t }); } }
process.stdout.write(JSON.stringify(out));
"""
node = shutil.which("node") or (sorted(glob.glob(os.path.expanduser("~/.nvm/versions/node/v2*/bin/node"))) or [None])[-1]
if not node or not (JS / "heresy-scoreai.js").is_file():
    sys.exit(f"  FAIL  node and the page's heresy-scoreai.js are needed ({node}, {JS})")
model, model_url = serve(Model)
labs, lab_url = serve(Lab)
llm_hosts.OPENROUTER = model_url
llm_hosts.set_key(tmp, "t", "sk-or-stand-in-key")
Path(tmp, "run.mjs").write_text(RUNNER, encoding="utf-8")


def run(tasks):
    p = subprocess.run([node, str(Path(tmp, "run.mjs"))], input=json.dumps({"js": str(JS), "url": lab_url, "tasks": tasks}), capture_output=True, text=True, timeout=120)
    if p.returncode:
        sys.exit("  FAIL  the runner stopped: " + p.stderr[-900:])
    return json.loads(p.stdout)


def one(script, job, delay=0.0, ms=8000, abc=SONG):
    Model.script, Model.seen, Model.delay = list(script), [], delay
    return run([{"abc": abc, "job": job, "ms": ms}])[0], list(Model.seen)


def bars(abc, voice):
    """each bar's text as written, the resting runs opened"""
    out, at = [], ""
    for line in abc.split("\n"):
        m = re.fullmatch(r"V: (\w+)", line)
        if m:
            at = m.group(1)
        elif at == voice and line.endswith("|"):
            for b in line[:-1].split("|"):
                z = re.fullmatch(r"Z([2-4])?", b)
                out += ["Z"] * int(z.group(1) or 1) if z else [b]
    return out


J = lambda *b: json.dumps({"bars": list(b)})   # noqa: E731
CH = {"act": "rewrite", "who": "ins", "first": 7, "last": 8, "text": "a short answer"}
GOOD = J({"ins": "d4f4a8"}, {"ins": "B4d4 f4 d2B2"})

print("the model answers")
r, seen = one([GOOD], CH)
check("right: taken at the first try", r.get("ok") and r["tries"] == [], r)
check("  only the two bars of the instruments changed, every other bar as it was written", bars(r["abc"], "Vocal") == bars(SONG, "Vocal")
      and [i for i, (a, b) in enumerate(zip(bars(SONG, "Ins"), bars(r["abc"], "Ins"))) if a != b] == [7, 8], r)
check("  the key goes with the call from the lab, never through the page", seen[0]["auth"] == "Bearer sk-or-stand-in-key" and "sk-or" not in json.dumps(seen[0]["body"]))
r, seen = one(["Of course! Here is a lively answer.\n```json\n" + GOOD + "\n```\nLet me know!"], CH)
check("with prose and a fence around: read all the same", r.get("ok") and r["tries"] == [], r)
r, seen = one(["<think>4+4+8 is 16 {\"bars\":[]}</think>" + GOOD], CH)
check("with its thinking in front: read all the same", r.get("ok"), r)
r, seen = one([J({"ins": "d4f4a8a8"}, {"ins": "B6"}), GOOD], CH)
check("wrong lengths: refused, asked again with the parser's figures, then taken", r.get("ok") and len(r["tries"]) == 1 and "bar 1, ins: its notes and rests add up to 24 units, and a bar here is 16" in r["tries"][0]
      and "bar 2" in seen[1]["body"]["messages"][-1]["content"], r)
r, seen = one([J({"ins": "d4f4a8"}, {"ins": "B4d4f8"}, {"ins": "c16"}, {"ins": "d16"})], CH)
check("too many bars: refused three times, nothing changed", r.get("ok") is False and len(seen) == 3 and r["abc"] is None and "4 bars came, 2 were asked for" in r["tries"][0], r)
whole = SONG.replace("d8A8", "d8f8").replace("Z4|", "d16|Z3|")
r, seen = one([whole, json.dumps({"abc": whole}), GOOD], CH)
check("the whole score back with a neighbour bar changed: refused, twice, and the bars asked for are taken alone", r.get("ok") and len(r["tries"]) == 2 and "d8f8" not in r["abc"], r)
r, seen = one([GOOD], CH, delay=2.5, ms=700)
check("late: the wait ends as an error of the host, not as an answer to correct", "error" in r and not r["ours"] and len(seen) == 1, r)
r, seen = one([J({"ins": "Z"}, {"ins": "z16"})], CH)
check("only rests from the instruments: refused", r.get("ok") is False and "nothing but rests" in r["tries"][0], r)
r, seen = one([J({"ins": "D4F4A4H4"}, {"ins": "[ceg]16"}), J({"ins": "(3def"}, {"ins": "d16"}), J({"ins": "D16"}, {"ins": "d16|e16"})], CH)
check("signs a score cannot hold, a triplet, two bars in one: each refused with its place", r.get("ok") is False and "«H4»" in r["tries"][0] and "bar 2" in r["tries"][0] and "several bars in one" in r["tries"][2], r)

print("small slips are the code's to mend")
r = run([{"abc": SONG, "job": CH, "direct": J({"ins": "d8f8a16"}, {"ins": "B4 d4 f4 d2"})}, {"abc": SONG, "job": CH, "direct": J({"ins": "|d10 a6|"}, {"ins": '"Bb"B4d4f8'})}])
check("a bar in doubled lengths is halved, a short one filled with a rest and said", r[0].get("ok") and bars(r[0]["abc"], "Ins")[7:9] == ["d4f4a8", "B4d4f4d2z2"] and r[0]["notes"] == ["2 bars were evened to their length"], r[0])
check("an odd length is tied, a chord symbol in the instruments' line dropped", r[1].get("ok") and bars(r[1]["abc"], "Ins")[7] == "d8-d2a6" and '"' not in bars(r[1]["abc"], "Ins")[8], r[1])

print("the held notes")
r = run([{"abc": SONG, "job": {"act": "rewrite", "who": "ins", "first": 2, "last": 2, "text": "x"}, "direct": J({"ins": "A8d8"})},
         {"abc": SONG, "job": {"act": "rewrite", "who": "ins", "first": 2, "last": 2, "text": "x"}, "direct": J({"ins": "G4d12"})},
         {"abc": SONG, "job": {"act": "insert", "first": 4, "last": 4, "n": 1, "place": "after", "name": "", "text": "x"}, "direct": J({"chords": [["C", 1]], "ins": "c16"})}])
check("a note held into the new bar ends at the bar line, and it is said", r[0].get("ok") and bars(r[0]["abc"], "Ins")[1] == "d4B4G8" and any("held over the edge" in n for n in r[0]["notes"]), r[0])
check("  the new bar carries it on as long as before: the tie stays", r[1].get("ok") and bars(r[1]["abc"], "Ins")[1] == "d4B4G8-" and r[1]["notes"] == [], r[1])
v = bars(r[2]["abc"], "Vocal") if r[2].get("ok") else []
check("a bar put into a held F sharp: the note after it keeps its pitch", v[4:7] == ['"C"c4c4G4^F4', '"C"z16', '"F"^F4A8z4'], r[2])

print("inserted bars")
r = run([{"abc": SONG, "job": {"act": "insert", "first": 2, "last": 6, "n": 2, "place": "after", "text": "a break"}, "direct": J({"chords": [["D#", 1], ["F", 2]], "ins": "d8"}, {"chords": [], "ins": "Z"}), "lyrics": "[Intro]\n\n[Verse]\nla la\n\n[Chorus]\nla"},
         {"abc": SONG, "job": {"act": "insert", "first": 0, "last": 0, "n": 1, "place": "start", "name": "intro", "text": "a prelude"}, "direct": J({"chords": [["Dm", 1]], "ins": "D16"})},
         {"abc": SONG, "job": {"act": "insert", "first": 3, "last": 3, "n": 1, "place": "after", "text": "x"}, "direct": J({"chords": [["F", 1]], "ins": "f16"})}])
t = r[0].get("abc") or ""
check("two bars after the verse, in the 2/4 it ended in: the voice rests, the chords are the code's, spelled by the key", r[0].get("ok") and '% interlude\nV: Vocal\n"Eb"z4"F"z4|Z|\nV: Ins\nd8|Z|\n% chorus' in t, t)
check("  the lyrics get [Interlude] before [Chorus]", (r[0].get("lyrics") or "").index("[Interlude]") < (r[0].get("lyrics") or "").index("[Chorus]") if r[0].get("lyrics") else False, r[0].get("lyrics"))
check("a prelude goes under the intro's own name, once", r[1].get("ok") and r[1]["abc"].count("% intro") == 1 and bars(r[1]["abc"], "Ins")[:2] == ["D16", "D4F4A4d4"], r[1])
check("inside a verse the verse is named again after the break", r[2].get("ok") and [x for x in r[2]["abc"].split("\n") if x.startswith("% ")] == ["% intro", "% verse", "% interlude", "% verse", "% chorus"], r[2])

print("chords and the voice")
r = run([{"abc": SONG, "job": {"act": "chords", "first": 7, "last": 8, "text": "x"}, "direct": J({"chords": [["Dm", 1], ["A#maj9", 3]]}, {"chords": ["Gm7"]})},
         {"abc": SONG, "job": {"act": "chords", "first": 7, "last": 7, "text": "x"}, "direct": J({"chords": [["Qm", 1]]})},
         {"abc": SONG, "job": {"act": "rewrite", "who": "both", "first": 7, "last": 7, "text": "x"}, "direct": J({"vocal": "d''8A8", "ins": "Z"})},
         {"abc": SONG, "job": {"act": "rewrite", "who": "both", "first": 7, "last": 7, "text": "x"}, "direct": J({"vocal": "f8d8", "ins": "Z"})},
         {"abc": "\n".join(re.sub(r'"[^"]*"', "", x) if x.endswith("|") else x for x in SONG.split("\n")), "job": {"act": "chords", "first": 7, "last": 7, "text": "x"}, "direct": "{}"}])
check("new chords: the melody stands, a far name comes to one the song model knows", r[0].get("ok") and bars(r[0]["abc"], "Vocal")[7:9] == ['"Dm"d8"Bbmaj7"A8', '"Gm7"B8F8'], r[0])
check("a name that is no chord: refused", "not a chord" in r[1].get("error", ""), r[1])
check("the voice an octave too high: refused with this singer's own range", "singer stays between" in r[2].get("error", ""), r[2])
check("the voice anew without chords given: the old ones stand", r[3].get("ok") and bars(r[3]["abc"], "Vocal")[7] == '"Dm"f8d8', r[3])
check("a melody-only score: new chords refused with why", "no chord symbols" in r[4].get("error", ""), r[4])

print("other scores")
FREE, MODE = SONG.replace("Q:1/4=120\n", ""), SONG.replace("K:Dm", "K:Ddor")
OFF = SONG.replace('"Bb"B8F8|', '"Bb"B8F8z2|')              # a bar the song model wrote longer than its metre
START = {"act": "insert", "first": 0, "last": 0, "n": 1, "place": "start", "name": "outro", "text": "x"}
r = run([{"abc": FREE, "job": START, "direct": J({"chords": [["Dm", 1]], "ins": "D16"})}, {"abc": MODE, "job": CH, "direct": GOOD}, {"abc": OFF, "job": START, "direct": J({"chords": [["Dm", 1]], "ins": "D16"})},
         {"abc": "words, not a score", "job": CH, "direct": GOOD}, {"abc": SONG.replace("A4A4F4D4", "A4[K:Am]A4F4D4").replace("G4z12|Z3|", "G4[K:Am]z12|Z3|"), "job": dict(CH, first=2, last=3), "direct": GOOD}])
check("a score in free tempo", r[0].get("ok") and "Q:" not in r[0]["abc"] and bars(r[0]["abc"], "Ins")[0] == "D16" and r[0]["abc"].index("% outro") < r[0]["abc"].index("% intro"), r[0])
check("a transcription's key with its mode", r[1].get("ok") and "K:Ddor" in r[1]["abc"], r[1])
check("a bar the song model wrote off its metre goes back as it wrote it", r[2].get("ok") and '"Bb"B8F8z2|' in r[2]["abc"], r[2])
check("words that are no score, and a key change in the middle of a bar: refused with why", "cannot be read" in r[3].get("error", "") and "key changes in the middle" in r[4].get("error", ""), r[3:])

print("the question")
r = run([{"abc": SONG, "only": "messages", "job": {"act": "insert", "first": 7, "last": 10, "n": 4, "place": "after", "text": "a long end", "style": "folk, flute"}}])[0]
q = "\n".join(m["content"] for m in r["messages"])
check("it holds the key with its flats, the tempo, the metre, the style, the bars around; no bar further off", all(x in q for x in ("every B is flat", "120 quarter notes", "metre 4/4", "folk, flute", "bar 11", "bar 8")) and "bar 1:" not in q, q)
check("the grammar holds four bars of sixteen units", r["grammar"].startswith("root ::=") and r["grammar"].split("\n")[0].count("b16-4-4") == 4 and 'i-16 ::= i-t "16"' in r["grammar"], r["grammar"][:300])

model.shutdown()
labs.shutdown()
shutil.rmtree(tmp, ignore_errors=True)
print(f"\ntest_score_llm_3490: {len(bad)} failed" + ("" if not bad else ": " + "; ".join(bad)))
sys.exit(1 if bad else 0)
