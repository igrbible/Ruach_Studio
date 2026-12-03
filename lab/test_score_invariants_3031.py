"""HERESY 3031: the edit guard (build/tools/console/heresy-invariants.js) on real scores the Studio planned (three Ring plans of 25.11.2026, copied from
outputs/ into test_score_invariants_3031/): bars shifted, the key changed, a note changed outside the span, a clean edit in its span, the spelling
(exact against pitch), the free level, a score it cannot read, and the opening a re-plan must keep (Only the opening).
python3 lab/test_score_invariants_3031.py"""
import glob
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIX = HERE / "test_score_invariants_3031"
CON = HERE.parent / "build/tools/console"
bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:400] + ")"))
    if not ok:
        bad.append(what)


HARNESS = r"""
import { readFileSync } from "node:fs";
await import(process.argv[2]); await import(process.argv[3]);
const Y = globalThis.YueInstrumental, I = globalThis.HeresyInvariants;
const abc = readFileSync(process.argv[4], "utf8");
const lines = abc.split("\n");
const out = {};
const cmp = (a, b, o) => { const r = I.compare(a, b, o); return { ok: r.ok, read: r.read, side: r.side, kinds: r.moved.map((m) => m.kind), bars: r.moved.map((m) => m.bars), say: r.say, span: r.span }; };
// the music lines: [line index, voice]
const music = [];
let voice = null;
lines.forEach((l, i) => { const v = /^V: (Vocal|Ins)$/.exec(l); if (v) { voice = v[1]; return; } if (i >= 8 && voice && /\|$/.test(l)) music.push([i, voice]); });
const s0 = I.read(abc), nb = s0.bars.length;
// a note of a line to change: outside the chord names ("…"), with no accidental of its own, not tied and not tied into: the index of its letter, or -1
const pickNote = (text, last) => {
  const re = /"[^"]*"|\[K:[^\]]*\]|([=^_]*)([a-gA-Gz])([,']*)(\d*)(-?)/g; let m, prevTie = false, found = -1;
  while ((m = re.exec(text))) {
    if (m[2] === undefined) continue;
    if (m[2] !== "z" && !m[1] && !m[5] && !prevTie) { found = m.index; if (!last) return found; }
    prevTie = m[2] !== "z" && m[5] === "-";
  }
  return found;
};
const step = { c: "d", d: "e", e: "f", f: "g", g: "a", a: "b", b: "a", C: "D", D: "E", E: "F", F: "G", G: "A", A: "B", B: "A" };
// 1 · a clean edit in its span: the first sounding Vocal note of a middle line one step up (its length kept), the span read from the texts
const vocals = music.filter((m) => m[1] === "Vocal" && pickNote(lines[m[0]]) >= 0);
{
  // from the middle on, the first such note whose change reads (a tie from the line before would carry another pitch into it)
  let ed = abc;
  for (let j = Math.floor(vocals.length / 2); j < vocals.length && ed === abc; j++) {
    const L = lines.slice(), li = vocals[j][0], at = pickNote(L[li]);
    L[li] = L[li].slice(0, at) + step[L[li][at]] + L[li].slice(at + 1);
    try { Y.parse(L.join("\n")); ed = L.join("\n"); } catch (e) { /* the next line */ }
  }
  out.clean = { pitch: cmp(abc, ed, { level: "pitch" }), exact: cmp(abc, ed, { level: "exact" }), changed: ed !== abc, parses: (() => { try { Y.parse(ed); return true; } catch (e) { return e.message; } })() };
}
// 2 · bars shifted: a whole group (its Vocal and its Ins lines) copied in after itself
{
  // the first group after the first whose copy reads (a tie into the next group would land on the copy's first note, another pitch)
  let ed = null;
  for (let v = 2; v + 1 < music.length && ed === null; v += 2) {
    const gv = music[v], gi = music[v + 1];
    const t = lines.slice(0, gi[0] + 1).concat(["V: Vocal", lines[gv[0]], "V: Ins", lines[gi[0]]], lines.slice(gi[0] + 1)).join("\n");
    try { Y.parse(t); ed = t; } catch (e) { /* the next group */ }
  }
  out.shift = { pitch: cmp(abc, ed, { level: "pitch" }), exact: cmp(abc, ed, { level: "exact" }), free: cmp(abc, ed, { level: "free" }), added: I.read(ed).bars.length - nb };
}
// 3 · the key changed on the header line: the same notes read in another key
{
  const key = lines[7].slice(2), other = key === "C" ? "G" : key.endsWith("m") ? (key === "Am" ? "Em" : "Am") : "C";
  const L = lines.slice(); L[7] = "K:" + other;
  const ed = L.join("\n");
  out.key = { from: key, to: other, pitch: cmp(abc, ed, { level: "pitch" }), exact: cmp(abc, ed, { level: "exact" }) };
}
// 4 · a note changed outside the span: the span said (bars 2–3, as a caller that knows its edit says it), a note of the last Vocal line moved
{
  const last = vocals[vocals.length - 1];
  const L = lines.slice(); const text = L[last[0]], at = pickNote(text, true);
  L[last[0]] = text.slice(0, at) + step[text[at]] + text.slice(at + 1);
  const ed = L.join("\n"), s1 = I.read(ed);
  const changedBar = s0.bars.findIndex((b, k) => JSON.stringify(b.notes) !== JSON.stringify(s1.bars[k].notes));
  const span = { before: [1, 2], after: [1, 2] };
  out.outside = { pitch: cmp(abc, ed, { level: "pitch", span }), exact: cmp(abc, ed, { level: "exact", span }), changedBar: changedBar + 1,
    inside: cmp(abc, ed, { level: "pitch", span: { before: [changedBar, changedBar], after: [changedBar, changedBar] } }) };
}
// 5 · the spelling: a note written with a natural sign its key already gives (the same pitch), outside a said span
{
  const sig = { C: "", G: "F", D: "FC", A: "FCG", E: "FCGD", B: "FCGDA", F: "B", Bb: "BE", Eb: "BEA", Ab: "BEAD", Am: "", Em: "F", Bm: "FC", Dm: "B", Gm: "BE", Cm: "BEA", Fm: "BEAD" }[lines[7].slice(2)] || "";
  let done = null;
  for (const m of music) {
    if (done) break;
    const parts = lines[m[0]].split("|");
    for (let k = 0; k < parts.length && !done; k++) {
      const mm = parts[k].replace(/"[^"]*"/g, (x) => " ".repeat(x.length)).match(/^\s*([a-gA-G])/);
      if (mm && sig.indexOf(mm[1].toUpperCase()) < 0) {
        const pos = parts[k].search(/[a-gA-G](?![^"]*")/);
        const at2 = parts[k].replace(/"[^"]*"/g, (x) => " ".repeat(x.length)).search(/[a-gA-G]/);
        parts[k] = parts[k].slice(0, at2) + "=" + parts[k].slice(at2);
        const L = lines.slice(); L[m[0]] = parts.join("|");
        done = L.join("\n");
      }
    }
  }
  out.spelling = done ? { pitch: cmp(abc, done, { level: "pitch", span: { before: [0, -1], after: [0, -1] } }), exact: cmp(abc, done, { level: "exact", span: { before: [0, -1], after: [0, -1] } }) } : null;
}
// 6 · the opening a re-plan keeps: the first two groups as the opening, the whole score as the plan made on from it
{
  // the first groups up to one whose end leaves no tie open (an opening ends whole)
  let opening = null;
  for (let g = 3; g < music.length && opening === null; g += 2) {
    const t = lines.slice(0, music[g][0] + 1).join("\n") + "\n";
    try { Y.parse(t); opening = t; } catch (e) { /* one group more */ }
  }
  const n = I.read(opening).bars.length;
  const span = { before: [n, n - 1], after: [n, nb - 1] };
  out.opening = { n, kept: cmp(opening, abc, { level: "exact", span }) };
  const L = lines.slice(), li = music.slice(0, 2).map((m) => m[0]).find((i) => pickNote(lines[i]) >= 0), p = pickNote(L[li]);
  L[li] = L[li].slice(0, p) + step[L[li][p]] + L[li].slice(p + 1);
  out.opening.touched = cmp(opening, L.join("\n"), { level: "pitch", span });
}
// 7 · the tempo moved by an edit with a said span; 8 · a score it cannot read
{
  const L = lines.slice(); L[4] = "Q:1/4=" + (parseInt(lines[4].split("=")[1], 10) + 10);
  out.tempo = cmp(abc, L.join("\n"), { level: "pitch", span: { before: [0, 0], after: [0, 0] } });
  out.tempoTyped = cmp(abc, L.join("\n"), { level: "pitch" });
  out.unread = cmp(abc, "X:1\nnot a native score", { level: "pitch" });
  out.same = cmp(abc, abc, { level: "exact" });
}
// 9 · HERESY 3031 (the review of 26.11.2026): an edit that breaks a score that read, each side read on its own («after»), the parser's place in why:
// one note too many in the first Vocal bar, an inline key in one voice, a meter typed on the header; a score never native is «before»
{
  const li = vocals[0][0], why = (r) => ({ read: r.read, side: r.side, ok: r.ok });
  const one = (f) => { const L = lines.slice(); f(L); const r = I.compare(abc, L.join("\n"), { level: "pitch" }); return Object.assign(why(r), { why: r.why }); };
  out.broke = {
    note: one((L) => { L[li] = L[li].replace("|", "A4|"); }),
    inlineKey: one((L) => { L[li] = "[K:Am]" + L[li]; }),
    meter: one((L) => { L[2] = "M:3/4"; }),
    before: why(I.compare("X:1\nnot a native score", abc, { level: "pitch" })),
  };
}
console.log(JSON.stringify(out));
"""

node = shutil.which("node") or (sorted(glob.glob(os.path.expanduser("~/.nvm/versions/node/v2*/bin/node"))) or [None])[-1]
scores = sorted(FIX.glob("*.abc"))
check("node, the module and three real scores are here", bool(node) and (CON / "heresy-invariants.js").is_file() and len(scores) == 3, (node, len(scores)))
if not bad:
    tmp = HERE / "cache" / "test_score_invariants_3031.mjs"
    tmp.parent.mkdir(parents=True, exist_ok=True)
    tmp.write_text(HARNESS, encoding="utf-8")
    for sc in scores:
        print(sc.name)
        p = subprocess.run([node, str(tmp), str(CON / "instrumental.js"), str(CON / "heresy-invariants.js"), str(sc)], capture_output=True, text=True, timeout=120)
        if p.returncode:
            check("the harness ran", False, p.stderr.strip().splitlines()[-3:])
            continue
        r = json.loads(p.stdout.strip().splitlines()[-1])
        c = r["clean"]
        check("a clean edit in its span passes, pitch and exact (the span read from the texts)", c["changed"] and c["parses"] is True and c["pitch"]["ok"] and c["exact"]["ok"], c)
        s = r["shift"]
        check(f"a group copied in ({s['added']} bars): «bars» stops it, pitch and exact, with the bar numbers; free lets it go",
              s["added"] > 0 and not s["pitch"]["ok"] and "bars" in s["pitch"]["kinds"] and "bars" in s["exact"]["kinds"] and s["free"]["ok"] and "is bar" in s["pitch"]["say"], s)
        k = r["key"]
        check(f"the key line changed K:{k['from']} → K:{k['to']}: exact says the key; pitch says the notes that sound otherwise, by bars",
              not k["exact"]["ok"] and "key" in k["exact"]["kinds"] and not k["pitch"]["ok"] and "notes" in k["pitch"]["kinds"] and "K:" + k["from"] in k["exact"]["say"], k)
        o = r["outside"]
        check(f"a note changed outside a said span (bar {o['changedBar']}): stopped, its bar named; the same edit inside its span passes",
              not o["pitch"]["ok"] and o["pitch"]["kinds"] == ["notes"] and [o["changedBar"]] in o["pitch"]["bars"] and "(Vocal)" in o["pitch"]["say"] and o["inside"]["ok"], o)
        sp = r["spelling"]
        check("a redundant natural outside the span: exact says the spelling, pitch lets it go (the same pitch)",
              sp is not None and sp["pitch"]["ok"] and not sp["exact"]["ok"] and sp["exact"]["kinds"] == ["spelling"], sp)
        op = r["opening"]
        check(f"a re-plan on from a {op['n']}-bar opening that keeps it passes (bars added after the span move nothing)", op["kept"]["ok"], op["kept"])
        check("  one that changed a note of the opening is stopped, bar 1 or 2 named", not op["touched"]["ok"] and op["touched"]["kinds"] == ["notes"] and
              (op["touched"]["bars"][0][0] in (1, 2, 3, 4)), op["touched"])
        check("the tempo moved by an edit elsewhere is said; typed on its own header line it is the edit itself",
              not r["tempo"]["ok"] and "tempo" in r["tempo"]["kinds"] and r["tempoTyped"]["ok"], (r["tempo"], r["tempoTyped"]))
        check("a score it cannot read is said unread, never passed; the same score passes", r["unread"]["read"] is False and r["unread"]["ok"] is False and r["same"]["ok"], (r["unread"], r["same"]))
        b = r["broke"]
        check("an edit that broke a score that read (a note too many in a bar, an inline key in one voice, a meter typed on the header) is said unread «after», "
              "its place in why; a score never native is «before»",
              all(b[k]["read"] is False and b[k]["ok"] is False and b[k]["side"] == "after" and b[k]["why"] for k in ("note", "inlineKey", "meter")) and
              b["before"]["side"] == "before" and b["before"]["read"] is False, b)
    tmp.unlink(missing_ok=True)

print(f"\n{len(bad)} failed" if bad else "\nall passed")
sys.exit(1 if bad else 0)
