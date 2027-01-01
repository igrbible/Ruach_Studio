#!/usr/bin/env node
// HERESY 2291: every key of every catalog compiles into its pattern, and a text made from the key is read back by it.
// Loads tools/console/heresy-i18n.js as the page does (no DOM: its top level only defines), then the eleven catalogs and
// the Reader's own (heresy-reader-i18n.js), in the page's order. A key whose pattern does not compile is reported by the
// module itself (console.error, the key left out); a key whose made text no pattern reads back is reported here.
// Run: node tests/test-i18n-patterns.js   (exit 1 on any failure)
"use strict";
const fs = require("fs"), path = require("path"), vm = require("vm");
const dir = path.join(__dirname, "..", "tools", "console");
const errors = [];
const sandbox = {
  console: { log() {}, warn() {}, error: (...a) => errors.push(a.join(" ")) },
  navigator: { languages: ["en"], language: "en" },
  Intl, Map, WeakMap, Set, JSON
};
sandbox.window = sandbox;
vm.createContext(sandbox);
function load(file) {
  try { vm.runInContext(fs.readFileSync(path.join(dir, file), "utf8"), sandbox, { filename: file }); }
  catch (e) { errors.push(file + " threw while loading: " + e.message); }
}
load("heresy-i18n.js");
const I = sandbox.RuachI18n;
if (!I) { console.error("heresy-i18n.js did not define RuachI18n"); process.exit(1); }
const keys = [], realAdd = I.add;
I.add = function (code, table) { Object.keys(table).forEach((k) => keys.push([code, k])); return realAdd.apply(this, arguments); };
const langs = I.langs.map((l) => l.code).filter((c) => c !== "en");
langs.forEach((c) => load("heresy-i18n-" + c + ".js"));
load("heresy-reader-i18n.js");

let made = 0;
const norm = (s) => String(s).replace(/\s+/g, " ").trim();
keys.forEach(([code, raw]) => {
  const en = norm(raw);
  if (!/\{#?\d\}/.test(en)) return;
  if (errors.some((e) => e.indexOf(JSON.stringify(raw)) >= 0)) return;   // already reported as not compiling
  const num = {};
  en.replace(/\{#(\d)\}/g, (_, n) => { num[n] = 1; });
  const text = en.replace(/\{#?(\d)\}/g, (_, n) => (num[n] ? "4" + n + "2" : "Zq" + n));
  made++;
  if (I.look(text, code) === null) errors.push(code + " key not read back by its pattern: " + JSON.stringify(raw) + " (made: " + JSON.stringify(text) + ")");
});

// HERESY 3572 (the reader of 2.2.4): a line of the lab is said whole, in the language or in English, never half and half: a small key («{0} of {1}»,
// «{0} copied») took a piece of a sentence no key knows, and «Not undone: … take takes out из it» stood in the toast
let whole = 0;
const Q = "\u201cКольцо\u201d", latin = (s) => (s.replace(/\u201c[^\u201d]*\u201d|\u00ab[^\u00bb]*\u00bb/g, " ").match(/[a-z]{2,}/g) || []);
[["Not undone: this change can no longer be undone", []], ["Not undone: " + Q + " is locked: unlock it first to take takes out of it (right-click on its name)", []], ["say what each stem is: 1 to 7 of them", []],
 ["the level of 7 is 7: it goes from -60 to 24 dB", []], ["12.3 GB to copy and 4.0 GB free there (with 1 GB to spare); nothing was copied", []], ["the loudness is 3 LUFS: it goes from -70 LUFS to -5 LUFS", []],
 ["3 moved to " + Q + " (out of every other workspace)", []], ["The sections found by ear (84 % of the lines heard)", []], ["A new workspace for its takes", []],
 ["the split failed: it was stopped", []], ["the remaster stopped: its source has no sound to work on", []], ["Trim start is -1 s: it goes from 0 s up", ["rim"]]].forEach(([en, may]) => ["ru", "uk", "be", "el", "he", "ja", "zh"].forEach((c) => {
  const out = I.look(en, c), left = out === null ? ["(no key)"] : latin(out).filter((w) => may.indexOf(w) < 0 && w !== "stem" && w !== "remaster");
  whole++;
  if (left.length) errors.push(c + " says it in English, or half in it: " + JSON.stringify(en) + " -> " + JSON.stringify(out));
}));
["a layer is one of oxen, gulls", "the zebra of this hedge has no hat", "its burrow is frozen: its moles are never changed", "the picture to upscale is not here any more", "the badger failed: no oats",
 "a size of your own: width and height in multiples of 16", "the reference picture is larger than 5 MB", "no such mole of the hedge"].forEach((en) => langs.forEach((c) => {
  whole++;
  const out = I.look(en, c);
  if (out !== null) errors.push(c + " gives half of a sentence it has no key for: " + JSON.stringify(en) + " -> " + JSON.stringify(out));
}));
[["Delete Love in the Rain?", "Love in the Rain"], ["3 of 7", "7"], ["take 2 of Not Your Song", "Not Your Song"], ["Saved to \u201cthe house that is not\u201d", "the house that is not"], ["the split failed: CUDA out of memory, there is none left", "CUDA out of memory"]].forEach(([en, keep]) => langs.forEach((c) => {
  const out = I.look(en, c);
  whole++;
  if (out === null ? en.indexOf("take 2") < 0 : out.indexOf(keep) < 0) errors.push(c + " no longer says " + JSON.stringify(en) + ": " + JSON.stringify(out));
}));
const total = keys.length;
if (errors.length) {
  errors.forEach((e) => console.log("\x1b[1;31mFAIL\x1b[0m " + e));
  console.log(errors.length + " failing; " + total + " keys in " + (langs.length) + " catalogs and the Reader's, " + made + " patterns made and read");
  process.exit(1);
}
console.log("\x1b[1;32mOK\x1b[0m " + total + " keys in " + langs.length + " catalogs and the Reader's; " + made + " patterns compile and read back what they were made from; " + whole + " lines said whole");
