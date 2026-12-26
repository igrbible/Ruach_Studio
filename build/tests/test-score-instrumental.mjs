#!/usr/bin/env node
// HERESY 3499: the engine's instrumental (src/score-instrumental.h) against the page's own JavaScript (tools/console/instrumental.js, and
// instrumentalBody cut out of tools/console/app.js). Pure CPU, no model.
//   node tests/test-score-instrumental.mjs BIN OUTPUTS [FUZZ]   every distinct score of OUTPUTS/*/request.json (read only), then FUZZ scores more,
//                                                               real ones changed (a character, a line, the key and sections, the notes); exit 1 on any difference
//   node tests/test-score-instrumental.mjs --cases              writes tests/score-instrumental-cases.h, the cases below as the page answers them
import { existsSync, readFileSync, readdirSync, writeFileSync } from "node:fs";
import { spawnSync } from "node:child_process";
import path from "node:path";
import vm from "node:vm";
const here = path.dirname(new URL(import.meta.url).pathname), con = path.join(here, "..", "tools", "console");
const ctx = { console, field: {} };
ctx.globalThis = ctx;
vm.createContext(ctx);
vm.runInContext(readFileSync(path.join(con, "instrumental.js"), "utf8"), ctx);
const app = readFileSync(path.join(con, "app.js"), "utf8"), at = app.indexOf("  function instrumentalBody(body) {");
if (at < 0) throw new Error("app.js has no instrumentalBody any more");
vm.runInContext("function $() { return field; } function defaultCfg() { return 1.6; }\n" + app.slice(at, app.indexOf("\n  }\n", at) + 4), ctx);
const Y = ctx.YueInstrumental;
const said = (m) => m.replace(/[^\x20-\x7e\u2013]/g, (c) => "?".repeat(Buffer.byteLength(c)));   // the engine quotes a score in ASCII alone
const tryIt = (fn) => { try { return { ok: fn() }; } catch (e) { if (e.name !== "AbcError") throw e; return { error: said(e.message) }; } };

// what the page makes of one score: the converter's answer, the notes of its vocal line (-1: off the dialect), and the request it would send
function page(abc, style, cot) {
  const made = tryIt(() => Y.convert(abc)), read = tryIt(() => Y.parse(abc));
  const mapped = abc.replace(/^% silence$/gmi, "% intro");            // page_way.py's one step before the page's own
  const sent = tryIt(() => ctx.instrumentalBody({ style, lyrics: "[Verse]\nwords that are not sung\n", cot, abc: mapped, instrumental: true }).body);
  const row = { abc, style, cot, vocal: read.ok ? read.ok.voices.Vocal.notes.length : -1 };
  if (made.ok) Object.assign(row, { out: made.ok.abc, tags: Y.lyricTags(made.ok.abc), mode: Y.mode(made.ok.abc), moved: made.ok.check.vocalNotes, trimmed: made.ok.check.insNotesTrimmed });
  else row.error = made.error;
  if (sent.ok) row.request = JSON.stringify(sent.ok); else row.request_error = sent.error;
  return row;
}

const HEAD = (o = {}) => ["X:1", "T:", "M:" + (o.m || "4/4"), "L:1/" + (o.l || 16)].concat(o.q === null ? [] : ["Q:1/4=" + (o.q || 96)],
  ['V: Vocal clef=treble name="Vocal Melody" snm="Vocal"', 'V: Ins clef=treble name="Ins Melody" snm="Inst."', "K:" + (o.k || "C")]).join("\n") + "\n";
const CASES = [
  ["chords, a vocal line over a held instrument", "folk, solo cello", HEAD({ k: "Dm" }) + '% intro\nV: Vocal\n"Dm"z16|"Bb"z8"C"z8|\nV: Ins\nd16-|d16|\n% verse\nV: Vocal\n"Dm"d4f4a8|"Gm"g8z8|\nV: Ins\nF16|z8B,8|\n'],
  ["no chords: the melody mode", "techno, dark.", HEAD() + "% verse\nV: Vocal\nc4d4e4f4|\nV: Ins\nZ|\n% pre-chorus\nV: Vocal\nZ|\nV: Ins\nC,16|\n"],
  ["ties over the bar line, an accidental held with them", "Instrumental jazz", HEAD({ k: "F#m" }) + '% chorus\nV: Vocal\n"F#m"^e8=g8-|g4z12|\nV: Ins\nZ2|\n'],
  ["a key written inside the last bar after its last note: passed over (3486)", "INSTRUMENTAL, choir,", HEAD({ l: 32 }) + '% verse\nV: Vocal\n"C/E"c32|"G7sus4"d16[K:G]z16|\nV: Ins\nZ|z16[K:G]z16|\n% outro\nV: Vocal\nZ|\nV: Ins\nZ|\n'],
  ["a key written inside a bar with music after it", "choir", HEAD({ l: 32 }) + '% verse\nV: Vocal\n"C"c16[K:G]f16|\nV: Ins\nz16[K:G]z16|\n% outro\nV: Vocal\nZ|\nV: Ins\nZ|\n'],
  ["a key and a meter changed at a group's start", "", HEAD({ l: 32 }) + '% verse\nV: Vocal\n"C/E"c32|"G7sus4"d24z8|\nV: Ins\nZ2|\n% bridge\nV: Vocal\nM:3/4\nK:Eb\n"Ebm(maj7)"e12_g12|"Bb7"z24|\nV: Ins\nM:3/4\nK:Eb\nz12e12|Z|\n'],
  ["free tempo: read at the nominal 120", "drone", HEAD({ q: null }) + "% outro\nV: Vocal\nc'16|\nV: Ins\nC16|\nV: Vocal\nZ|\nV: Ins\nZ|\n"],
  ["«% silence» first", "Ambient, Drone", HEAD() + '% silence\nV: Vocal\n"Am"z16|\nV: Ins\nZ|\n% verse\nV: Vocal\n"Am"a16|\nV: Ins\nZ|\n'],
  ["nothing in the vocal line", "piano", HEAD() + '% intro\nV: Vocal\n"Am"z16|Z|\nV: Ins\nA16|e16|\n'],
  ["no note anywhere", "piano", HEAD() + '% intro\nV: Vocal\n"Am"z16|Z|\nV: Ins\nZ2|\n'],
  ["a section the recipe does not know", "piano", HEAD() + "% guitar solo\nV: Vocal\nc16|c16|\nV: Ins\nZ2|\n"],
  ["cut in the middle of a line", "piano", HEAD() + "% verse\nV: Vocal\nc16|c16|\nV: Ins\nZ2|\nV: Vocal\nc4d4"],
  ["a bar too long", "piano", HEAD() + "% verse\nV: Vocal\nc16|c16d4|\nV: Ins\nZ2|\n"],
  ["a chord outside the taught ones", "piano", HEAD() + '% verse\nV: Vocal\n"Cadd9"c16|c16|\nV: Ins\nZ2|\n'],
  ["no key line", "piano", HEAD().replace(/K:.*\n/, "") + "% verse\nV: Vocal\nc16|c16|\nV: Ins\nZ2|\nV: Vocal\nZ|\nV: Ins\nZ|\n"],
  ["a rhythm finer than the engine's line", "piano", HEAD({ l: 64 }) + '% verse\nV: Vocal\nc3"F"e48-e8-e3d2|\nV: Ins\nc,8z48z8|\n']
];

if (process.argv[2] === "--cases") {
  const s = (t) => '"' + String(t).replace(/\\/g, "\\\\").replace(/"/g, '\\"').replace(/\n/g, "\\n") + '"';
  const rows = CASES.map(([what, style, abc]) => { const p = page(abc, style, "full"), q = p.request ? JSON.parse(p.request) : {};
    return `    { ${s(what)},\n      ${s(abc)},\n      ${s(style)}, ${p.vocal},\n      ${s(p.out || "")},\n      ${s(p.error || "")},\n      ${s(q.abc || "")}, ${s(q.lyrics || "")}, ${s(q.style || "")}, ${s(q.cot || "")}, ${s(p.request_error || "")} }`; });
  writeFileSync(path.join(here, "score-instrumental-cases.h"), "// score-instrumental-cases.h: scores for test-score-instrumental with the page's own answers (HERESY 3499), written by\n" +
    "// node tests/test-score-instrumental.mjs --cases: never by hand\n#pragma once\n\nstruct Yue2InsCase {\n    const char * what;\n    const char * abc;\n    const char * style;\n" +
    "    int          vocal;    // the notes of its vocal line, -1 off the dialect\n    const char * out;      // YueInstrumental.convert, \"\" refused\n    const char * error;    // and why\n" +
    "    const char * sent_abc, * sent_lyrics, * sent_style, * sent_cot, * sent_error;   // the request the page would send («% silence» read as the intro)\n};\n\n" +
    "static const Yue2InsCase YUE2_INS_CASES[] = {\n" + rows.join(",\n") + "\n};\n");
  process.exit(0);
}

const [bin, outputs, fuzz] = process.argv.slice(2), seen = new Map();
for (const name of readdirSync(outputs).sort()) {
  const f = path.join(outputs, name, "request.json");
  if (!existsSync(f)) continue;
  let q;
  try { q = JSON.parse(readFileSync(f, "utf8")); } catch { continue; }
  if (typeof q.abc === "string" && q.abc && !seen.has(q.abc)) seen.set(q.abc, [q.abc, String(q.style || ""), q.cot === "melody" ? "melody" : "full"]);
}
const real = [...seen.values()], rows = real.map((r) => page(...r));
let seed = 3499;
const rnd = (n) => { seed = (Math.imul(seed, 1103515245) + 12345) >>> 0; return Math.floor(seed / 4294967296 * n); };
const BITS = ["", "z", "-", "|", "Z", "Z3", "c'", "=F", "__b", "[K:Eb]", '"', '"G7"', "K:Am\n", "M:3/4\n", "% bridge\n", "\r", "48", "3", ",", " ", "\u00a0", "\u041a", "x", "Q:"];
const NOTES = ["^F", "_B", "=c", "__e", "^^G", "A", "b", "C"], KEYS = ["Cb", "Gb", "Ebm", "F", "Am", "E", "F#", "A#m", "G#m"], PARTS = ["verse", "bridge", "pre-chorus", "instrumental", "silence"];
const good = real.filter((r, i) => rows[i].out);
for (let i = 0; good.length && i < Number(fuzz || 0); i++) {
  const [abc, style, cot] = good[rnd(good.length)], from = rnd(abc.length), bit = BITS[rnd(BITS.length)];
  const lines = abc.split("\n"), a = rnd(lines.length);
  const kind = rnd(8), note = (l) => /\|$/.test(l) ? l.replace(/"[^"]*"|\[[^\]]*\]|[A-Ga-g]/g, (t) => t.length > 1 || rnd(3) ? t : NOTES[rnd(NOTES.length)]) : l;
  const made = kind > 5 ? abc.slice(0, from) + bit + abc.slice(from + rnd(3))                             // a character or two
    : kind === 5 ? (lines.splice(a, 1 + rnd(2)), lines.join("\n"))                                        // a line gone
    : kind > 2 ? abc.replace(/^K:.*$/gm, "K:" + KEYS[rnd(KEYS.length)]).replace(/^% .*$/gm, () => "% " + PARTS[rnd(PARTS.length)])   // another key, other sections
    : lines.map(note).join("\n");                                                                        // other notes, their lengths and ties kept
  rows.push(page(made, style, cot));
}
const run = spawnSync(bin, ["--against", "-", String(real.length)], { input: rows.map((r) => JSON.stringify(r)).join("\n") + "\n", encoding: "utf8", maxBuffer: 1 << 28 });
process.stdout.write(run.stdout + run.stderr);
process.exit(run.status === null ? 2 : run.status);
