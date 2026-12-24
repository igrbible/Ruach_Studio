// check-instrumental.mjs, HERESY 3486: YueInstrumental.roots, band and the key after the end, on small scores (node, no browser). For the suite beside 3030's
import { readFileSync } from "node:fs"; import vm from "node:vm";
const f = process.argv[2] || new URL("../../build/tools/console/instrumental.js", import.meta.url).pathname, c = { console }; c.globalThis = c; vm.runInNewContext(readFileSync(f, "utf8"), c); const Y = c.YueInstrumental;
let ok = 0, bad = 0; const check = (n, x, d) => { x ? ok++ : bad++; console.log(`  ${x ? "PASS" : "FAIL"}  ${n}${x ? "" : "  (" + JSON.stringify(d) + ")"}`); };
const S = (body, m = "4/4") => `X:1\nT:\nM:${m}\nL:1/16\nQ:1/4=120\nV: Vocal clef=treble name="Vocal Melody" snm="Vocal"\nV: Ins clef=treble name="Ins Melody" snm="Inst."\nK:Dm\n${body}`;
const G = (v, i, sec) => `${sec ? "% " + sec + "\n" : ""}V: Vocal\n${v}\nV: Ins\n${i}\n`, ins = (t) => Y.parse(t).voices.Ins.notes;
const said = (x) => Y.parse(x).voices.Vocal.chords.filter((h, i, a) => !i || a[i - 1][1] !== h[1]).join();   // a chord held on may be written again
const song = S(G('"Dm"z16|"Bb"c4d4z8|"F"f16|z8"C#m"e8|', "A4z12|Z3|", "verse") + G('"Dm"d16|"Gm"g8"A7/C#"a8|"Dm"z16|z16|', "Z4|", "chorus"));
const r = Y.rests(song), t = Y.roots(r);
check("roots: each empty bar has its chords' roots under middle C, a slash chord its own root, a chord held on into the next bar its root again; the bar with a note as it was",
  JSON.stringify(ins(t)) === JSON.stringify([[0, 69, 1], [4, 58, 4], [8, 53, 4], [12, 53, 2], [14, 49, 2], [16, 50, 4], [20, 55, 2], [22, 57, 2], [24, 50, 4], [28, 50, 4]]), ins(t));
check("  its chords, bars and sections as they were; it converts", said(t) === said(r) && Y.lyricTags(t) === Y.lyricTags(r) && Y.convert(t).check.insNotesAfter === 10, Y.lyricTags(t));
check("  a second time changes nothing", Y.roots(t) === t, 0);
let why = ""; try { Y.roots(song); } catch (e) { why = e.message; } check("  a voice still singing is refused in words", /not at rest/.test(why), why);
const none = S(G('"Dm"c16|"Gm"d16|', "Z2|", "verse")); let w2 = ""; try { Y.convert(Y.rests(none)); } catch (e) { w2 = e.message; } check("  a song whose instruments' voice is all rests can be played now (its rests alone were refused: no sounding notes)", /no sounding/.test(w2) && Y.convert(Y.roots(Y.rests(none))).check.insNotesAfter === 2, w2);
// the band's own line, from a score that missed the first bar and writes a lead in the voice's staff
const heard = S(G('"Bb"z16|"F"z16|z8"C#m"z8|', "B4c4d4B4|c16-|c8e8|", "verse") + G('"Dm"d4e4f4d4|"Gm"z8"A7"z8|"Dm"z16|z16|', "Z4|", "chorus"));
const b = Y.band(r, heard), bn = ins(b);
check("band: the bars found by their chords though the second score is a bar short; what it plays there, a note held over the bar line one note, a lead from the voice's staff",
  JSON.stringify(bn) === JSON.stringify([[0, 69, 1], [4, 70, 1], [5, 72, 1], [6, 74, 1], [7, 70, 1], [8, 72, 6], [14, 76, 2], [16, 74, 1], [17, 76, 1], [18, 77, 1], [19, 74, 1]]), bn);
check("  what it does not know stays empty, and the roots fill it", ins(Y.roots(b)).length === 11 + 4 && ins(Y.roots(b))[11][1] === 55, ins(Y.roots(b)));
check("  another song's score gives nothing", Y.band(r, S(G('"E"z16|"B"z16|"F#"z16|"G#m"z16|', "e16|e16|e16|e16|", "verse"))) === r, 0);
check("  the notes of the song's own bars never touched", bn.some((n) => n[0] === 0 && n[1] === 69), bn);
// a key inside a bar
const tail = S(G('"Dm"c16|"Gm"d8z4[K:F#m]z4|', "A16|G8z4[K:F#m]z4|", "outro")), mid = S(G('"Dm"c16|"Gm"d8[K:F#m]f8|', "A16|G8[K:F#m]z8|", "outro"));
let k1 = "", k2 = ""; try { Y.convert(tail); } catch (e) { k1 = e.message; } try { Y.convert(mid); } catch (e) { k2 = e.message; }
check("a key written after the last note and chord is passed over; one the music still follows is refused as before", k1 === "" && /inline key change/.test(k2), [k1, k2]);
console.log(`\ncheck-instrumental  ${ok} passed, ${bad} failed`); process.exit(bad ? 1 : 0);
