// HERESY 3490 (Viktor 23.12.2026: «Дописать в нашего писателя и объединить с музыкантом, чтобы либо локальной, либо облачной моделью переписывать
// определённые части… в 3 минуте 20 секунды поставить проигрыш, прелюдию, instrumental break… А если модель проебётся и партитура будет сломанная?»;
// «Имплементируем дописывание и переписывание партитуры LLM моделью»): a language model writes a chosen part of the score, asked in words. This file
// is the music's side, without a window (heresy-scorewin.js is the window; the bench and lab/test_score_llm_3490.py run this file as it is).
//   The model never sees nor returns the whole score. It gets the key, the tempo, the metre, the style line and the bars around the place, and writes
//   ONLY its own bars as JSON; what it may not touch it is not asked for at all: with the voice left alone there is no «vocal» in its answer, new
//   chords are a list of names and beats which the code sets under the melody (HeresyAbc.rewrite), an inserted break's rests are the code's.
//   Each answer is then read: a small slip of a bar's length is evened (HeresyAbc.mend), the bars are set into the score, the score is read by the
//   Studio's own parser (HeresyAbc.parse) and the edit guard (HeresyInvariants, exact) says that not one character of any other bar has moved; the
//   voice stays within what this song's singer sings. An answer refused goes back with the reason, twice at most; after that nothing is changed.
// The description of YuE2's ABC dialect in system() leans on SCORE_CONTRACT of timoncool's YuE2-Studio (MIT), with thanks; there the model returns the
// whole score, here only its bars.
//   HeresyScoreAI.song(abc) -> the score read: bars, sections, units, the voice's range (throws {t, a}: a sentence and its figures)
//   .job(song, {act, first, last, n, place, name, who, text, style}) -> the task checked (bars from 0; act: rewrite | insert | chords)
//   .messages(song, job) .grammar(song, job) .schema(song, job) -> the question; the grammar holds a local model to whole bars
//   .take(song, job, answer, last) -> { abc, bars, first, last, notes, marks } or throws {t, a, message}
//   .run(song, job, ask) -> asks, checks, asks again: { ok, result, tries: [why…] }
(function (root) {
  "use strict";
  var MAX_REWRITE = 16, MAX_CHORDS = 32, MAX_INSERT = 16, TRIES = 3, AROUND = 4;
  var LENGTHS = [48, 32, 24, 16, 12, 8, 6, 4, 3, 2, 1], VOICES = ["Vocal", "Ins"];
  var PARTS = ["intro", "verse", "pre-chorus", "chorus", "bridge", "interlude", "instrumental", "outro"];
  var NAT = { C: 0, D: 2, E: 4, F: 5, G: 7, A: 9, B: 11 }, FLAT = ["C", "Db", "D", "Eb", "E", "F", "Gb", "G", "Ab", "A", "Bb", "B"];
  var BASE = ["", "m", "dim", "aug", "7", "maj7", "m7", "dim7", "m7b5", "sus4", "sus2", "6", "m6", "7sus4", "m(maj7)"];   // what the song model learnt
  function A() { return root.HeresyAbc; }

  // the ready requests: they fill the field, and are edited there. act, who, n, place: how the window stands for each
  var CHIPS = [
    { id: "break", act: "insert", who: "ins", n: 8, place: "after", name: "interlude", label: "Instrumental break",
      text: "An instrumental break: a clear theme that grows out of the song's own melody, a rise in the second half, and a long note at the end that leads back." },
    { id: "prelude", act: "insert", who: "ins", n: 4, place: "start", name: "intro", label: "Prelude",
      text: "A quiet prelude: a few held notes first, then a short phrase that hints at the song's melody and opens the door for it." },
    { id: "run", act: "rewrite", who: "ins", label: "A run",
      text: "A fast run of the instruments through these bars: short even notes that climb by the scale and roll back, ending on a held note." },
    { id: "rubato", act: "rewrite", who: "ins", label: "Rubato",
      text: "Let the instruments play rubato, written out in the lengths: linger on the first note, hurry the next ones, hold back again before the end." },
    { id: "attack", act: "rewrite", who: "ins", label: "Hard attack",
      text: "A hard attack: the instruments strike on the first beat of each bar with short, accented, syncopated notes and rests between them." },
    { id: "build", act: "rewrite", who: "ins", label: "Build-up",
      text: "A build-up: the instruments begin low and sparse, and each bar has more and shorter notes, higher and higher, up to the last bar." },
    { id: "stop", act: "rewrite", who: "ins", label: "A stop",
      text: "A stop: the instruments play until the last bar, strike its first beat once, and are silent to its end." },
    { id: "quiet", act: "rewrite", who: "both", label: "Quieter",
      text: "Make this part quieter and closer: keep the shape of the voice's tune, a little lower and simpler, with as many sung notes as now; the instruments play only a few long notes." },
    { id: "second", act: "rewrite", who: "ins", label: "Second melody",
      text: "A second melody for the instruments: short answers in the voice's rests, long calm notes while it sings, below it for the most part." },
    { id: "chords", act: "chords", who: "chords", label: "Richer chords",
      text: "Richer chords under the same melody: two in most bars, one surprising turn, and the last one leading into what follows." }
  ];

  function fill(t, a) { return String(t).replace(/\{(\d)\}/g, function (m, i) { return a && a[+i] !== undefined ? String(a[+i]) : m; }); }
  function stop(t, a) { var e = new Error(fill(t, a)); e.t = t; e.a = a || []; throw e; }
  function clone(x) { return JSON.parse(JSON.stringify(x)); }

  // ---------------------------------------------------------------- the score as bars
  // a music line as its cells: [body, how many bars it stands for] (Z3: three)
  function cells(line) {
    return String(line).replace(/\|\s*$/, "").split("|").map(function (b) { var z = /^\s*Z([2-4])?\s*$/.exec(b); return [z ? "Z" : b.trim(), z ? +(z[1] || 1) : 1, b]; });
  }
  function bodies(line) { var out = []; cells(line).forEach(function (c) { for (var i = 0; i < c[1]; i++) out.push(c[0]); }); return out; }
  function joined(list) {                              // bodies back into a line, resting bars in a run as Z2…Z4
    var out = [], i = 0;
    while (i < list.length) {
      if (list[i] !== "Z") { out.push(list[i]); i++; continue; }
      var j = i; while (j < list.length && list[j] === "Z" && j - i < 4) j++;
      out.push(j - i > 1 ? "Z" + (j - i) : "Z"); i = j;
    }
    return out.join("|") + "|";
  }
  function put(line, from, list) {                     // list over the bars from…; a cell it does not touch stays as it was written
    var out = [], at = 0;
    cells(line).forEach(function (c) {
      var end = at + c[1], hit = at < from + list.length && end > from;
      if (!hit) out.push(c[2]);
      else if (c[1] === 1) out.push(list[at - from]);
      else {                                          // a run of resting bars opened where the list goes in
        var run = [];
        for (var k = at; k < end; k++) run.push(k >= from && k < from + list.length ? list[k - from] : "Z");
        out.push(joined(run).slice(0, -1));
      }
      at = end;
    });
    return out.join("|") + "|";
  }

  function song(abc) {
    var text = String(abc || "").replace(/\r/g, ""), m = null;
    if (!text.trim()) stop("There is no score yet: write one with Create ABC Score, bring your own, or take one from a song");
    try { A().parse(text); } catch (e) {
      m = A().mend(text);                              // HERESY 1600: YuE2 itself may write a bar off its metre: read evened, given back as it was
      try { if (!m.said.length) throw e; A().parse(m.abc); } catch (e2) { stop("This score cannot be read ({0}), so no part of it can be written here", [String(e2.message || e2)]); }
    }
    var strict = m ? m.abc : text, G = A().grid(strict), g = A().groups(strict), lines = g.lines, was = {};
    if (m) Object.keys(m.was).forEach(function (k) { was[k] = m.was[k]; });
    var S = { abc: text, G: G, L: G.unit, bpm: G.bpm, free: !!G.free, key: G.key, groups: g.groups, lines: lines, was: was, mended: m ? m.said.length : 0, tail: /\n$/.test(text) };
    S.bars = G.bars.map(function (b, i) { return { n: i, at: b[0], units: b[1], meter: b[2], key: keyAt(G.keys, b[0]), Vocal: "", Ins: "", inline: false }; });
    g.groups.forEach(function (gr) {
      VOICES.forEach(function (v) { bodies(lines[gr.at[v]]).forEach(function (b, i) { var bar = S.bars[gr.bar0 + i]; if (bar) { bar[v] = b; if (b.indexOf("[K:") >= 0) bar.inline = true; } }); });
    });
    var secs = [], byAt = {};
    S.bars.forEach(function (b) { byAt[b.at] = b.n; });
    G.sections.forEach(function (s) { var n = byAt[s[0]]; if (n !== undefined) secs.push({ name: s[1], first: n, last: S.bars.length - 1 }); });
    secs.forEach(function (s, i) { if (secs[i + 1]) s.last = secs[i + 1].first - 1; });
    if (!secs.length || secs[0].first > 0) secs.unshift({ name: "", first: 0, last: secs.length ? secs[0].first - 1 : S.bars.length - 1 });
    S.sections = secs.filter(function (s) { return s.last >= s.first; });
    S.full = G.chords.length > 0;
    var ps = G.voices.Vocal.map(function (n) { return n[1]; }), qs = G.voices.Ins.map(function (n) { return n[1]; });
    S.vocal = ps.length ? [Math.min.apply(null, ps), Math.max.apply(null, ps)] : null;
    S.ins = qs.length ? [Math.min.apply(null, qs), Math.max.apply(null, qs)] : null;
    return S;
  }
  function keyAt(keys, t) { var k = keys.length ? keys[0][1] : ""; keys.forEach(function (x) { if (x[0] <= t) k = x[1]; }); return k; }
  function seconds(S, bar) { var b = S.bars[bar], at = b ? b.at : S.G.end; return at / (S.L / 4) * 60 / S.bpm; }
  function barAt(S, sec) {                             // the bar a second of the song falls into, by the score's own tempo
    var u = sec * S.bpm / 60 * (S.L / 4), k = 0;
    for (var i = 0; i < S.bars.length; i++) if (S.bars[i].at <= u + 1e-6) k = i;
    return k;
  }
  function sectionAt(S, bar) { return S.sections.filter(function (s) { return bar >= s.first && bar <= s.last; })[0] || S.sections[S.sections.length - 1]; }
  function notesIn(S, v, a, b) {                       // the notes that start in bars a…b
    var t0 = S.bars[a].at, t1 = S.bars[b].at + S.bars[b].units;
    return S.G.voices[v].filter(function (n) { return n[0] >= t0 && n[0] < t1; });
  }

  // ---------------------------------------------------------------- the task
  function job(S, o) {
    var J = { act: o.act, who: o.who || "ins", text: String(o.text || "").trim(), style: String(o.style || "").replace(/\s+/g, " ").trim().slice(0, 600) }, total = S.bars.length;
    if (["rewrite", "insert", "chords"].indexOf(J.act) < 0) stop("Choose what to do: write these bars anew, insert bars, or new chords");
    if (!J.text) stop("Say in a few words what should happen there");
    J.first = Math.max(0, Math.min(total - 1, Math.round(+o.first || 0)));
    J.last = Math.max(J.first, Math.min(total - 1, Math.round(o.last === undefined ? J.first : +o.last)));
    if (J.act === "insert") {
      J.n = Math.max(1, Math.min(MAX_INSERT, Math.round(+o.n || 4)));
      J.at = o.place === "start" ? 0 : o.place === "end" ? total : o.place === "before" ? J.first : J.last + 1;
      J.name = o.name === "" || o.name === null ? "" : PARTS.indexOf(o.name) >= 0 ? o.name : J.at === 0 ? "intro" : J.at === total ? "outro" : "interlude";
      if (J.who !== "both") J.who = "ins";
      // the bar whose metre and key the new ones take: the one before the place
      var b = S.bars[Math.max(0, J.at - 1)];
      if (J.at === 0) b = S.bars[0];
      if (b.inline && J.at > 0) b = S.bars[J.at] || b;
      J.bars = []; for (var i = 0; i < J.n; i++) J.bars.push({ units: b.units, meter: b.meter, key: b.key });
      return J;
    }
    J.n = J.last - J.first + 1;
    if (J.act === "chords") {
      J.who = "chords";
      if (!S.full) stop("This score has no chord symbols (Melody only): chords under one part alone would leave the rest bare. Write the score in Full plan to have them");
      if (J.n > MAX_CHORDS) stop("New chords go under {0} bars at once at most: choose fewer", [MAX_CHORDS]);
    } else {
      if (["ins", "vocal", "both"].indexOf(J.who) < 0) J.who = "ins";
      if (J.n > MAX_REWRITE) stop("{0} bars at once at most are written anew: choose fewer", [MAX_REWRITE]);
    }
    J.bars = S.bars.slice(J.first, J.last + 1);
    if (J.bars.some(function (x) { return x.inline; })) stop("The key changes in the middle of one of these bars: choose the bars before it or after it");
    return J;
  }
  function fields(S, J) {                              // what the answer holds for a bar
    if (J.act === "chords") return ["chords"];
    if (J.act === "insert") return (S.full ? ["chords"] : []).concat(J.who === "both" ? ["vocal", "ins"] : ["ins"]);
    return J.who === "ins" ? ["ins"] : J.who === "vocal" ? ["vocal"] : (S.full ? ["chords"] : []).concat(["vocal", "ins"]);
  }

  // ---------------------------------------------------------------- the question
  function lengthName(L, u) { var n = { 1: "whole", 2: "half", 4: "quarter", 8: "eighth", 16: "sixteenth", 32: "thirty-second" }[L / u]; return n || ""; }
  function keyWords(key) {
    if (!key) return "no key signature";
    var sig = A().signature ? A().signature(key) : null, f = [], s = [];
    if (sig) Object.keys(sig).forEach(function (l) { if (sig[l] < 0) f.push(l); if (sig[l] > 0) s.push(l); });
    return key + (f.length ? " (every " + f.join(", ") + " is flat by itself)" : s.length ? " (every " + s.join(", ") + " is sharp by itself)" : " (no sharps or flats)");
  }
  function example(S, J) {                             // one bar's shape, by the fields: figures of lengths, never a melody to copy
    var U = J.bars[0].units, q = S.L / 4, k = Math.max(1, Math.round(U / q)), f = {}, F = fields(S, J), beats = +J.bars[0].meter.split("/")[0];
    var chord = J.bars[0].key || "C";
    if (F.indexOf("chords") >= 0) f.chords = beats > 2 ? [[chord, 1], ["…", Math.floor(beats / 2) + 1]] : [[chord, 1]];
    if (F.indexOf("vocal") >= 0) f.vocal = "…";
    if (F.indexOf("ins") >= 0) f.ins = "…";
    return { shape: JSON.stringify({ bars: [f] }).replace(/\]\}$/, ",…]}"), sum: k >= 2 ? "C" + q + " z" + (q / 2) + "D" + (q / 2) + (k > 2 ? " E" + (U - 2 * q) : "") + " = " + [q, q / 2, q / 2].concat(k > 2 ? [U - 2 * q] : []).join("+") + " = " + (k > 2 ? U : 2 * q) : "" };
  }
  function system(S, J) {
    var L = S.L, F = fields(S, J), notes = F.indexOf("ins") >= 0 || F.indexOf("vocal") >= 0, ex = example(S, J), out = [];
    out.push("You write music for the YuE2 song model in its own ABC dialect. You are given the bars around a place in a song and a request. You write only the bars you are asked for.");
    out.push("Answer with ONLY one JSON object of this shape, one entry for each bar, in order: " + ex.shape);
    if (F.indexOf("vocal") >= 0) out.push("\"vocal\" is the singer's line, one note at a time" + (F.indexOf("chords") >= 0 ? ", without chord symbols" : "") + ".");
    if (F.indexOf("ins") >= 0) out.push("\"ins\" is the instruments' line: a theme, an answer or a solo, one note at a time, never a chord of stacked notes.");
    if (notes) {
      out.push("Lengths: L is 1/" + L + ". A length is a number after the note: " + [1, 2, 4, 8, 16, 32].filter(function (k) { return L / k >= 1; }).map(function (k) { return (L / k) + (k === 8 ? " is an " : " is a ") + lengthName(L, L / k); }).join(", ") +
        "; also " + [3, 6, 12, 24].filter(function (u) { return u < L; }).join(", ") + " (dotted); a note without a number is 1. No other numbers: a longer or odd length is tied with a minus, for example B" + (L / 4) + "-B" + (L / 16 || 1) + ".");
      out.push("The lengths of the notes and rests of every bar add up to exactly the bar's number of units, in each line. Write each beat apart with a space, so that you can count: " + ex.sum + ". A whole bar of rest is Z.");
      out.push("Notes: C D E F G A B is the octave from middle C, c d e f g a b the octave above it; a comma lowers by an octave, an apostrophe raises. A rest is z with a length. ^ _ = before a note is a sharp, a flat, a natural and lasts to the end of its bar. The key signature holds by itself: do not mark its own sharps and flats.");
      out.push("No bar lines, tuplets, grace notes, slurs, repeats or words.");
      out.push("Write what a musician would play: a short idea that comes back changed, breath between the phrases, chord notes on the strong beats, as busy as the bars around unless the request says otherwise. Do not run up and down a scale without a reason.");
    }
    if (F.indexOf("chords") >= 0) {
      out.push("\"chords\" lists the bar's chords as [name, beat]: the beat is counted from 1, a half after it is .5. Names: a root C D E F G A B with # or b, then one of: nothing (major), m, dim, aug, 7, maj7, m7, dim7, m7b5, sus4, sus2, 6, m6, 7sus4; a bass after a slash is allowed (Am7/G). A chord lasts until the next one" + (J.act === "chords" ? "; the melody you see stays as it is, choose chords that carry its long notes." : "."));
    } else if (S.full && J.act === "rewrite") out.push("The chords stand as they are: play with them.");
    return out.join("\n");
  }
  function barLine(S, i, withIns) { var b = S.bars[i]; return "bar " + (i + 1) + ": " + b.Vocal + (withIns === false ? "" : "  /  " + b.Ins); }
  function theme(S, a, b) {                            // the first chorus's melody, for a break to grow from, when it does not stand beside the place
    var c = S.sections.filter(function (s) { return s.name === "chorus"; })[0];
    if (!c || (c.first <= b && c.last >= a)) return "";
    var last = Math.min(c.last, c.first + 3), out = [];
    for (var i = c.first; i <= last; i++) out.push(S.bars[i].Vocal);
    return out.join(" | ");
  }
  function noteName(p) { var n = Math.floor(p / 12) - 5, l = { 0: "C", 1: "^C", 2: "D", 3: "_E", 4: "E", 5: "F", 6: "^F", 7: "G", 8: "_A", 9: "A", 10: "_B", 11: "B" }[p % 12]; return n >= 1 ? l.toLowerCase() + new Array(n).join("'") : l + new Array(-n + 1).join(","); }
  function user(S, J) {
    var F = fields(S, J), out = [], ins = J.act === "insert", a = ins ? J.at : J.first, b = ins ? J.at - 1 : J.last, sec = sectionAt(S, Math.min(S.bars.length - 1, Math.max(0, ins ? J.at - 1 : J.first)));
    if (J.style) out.push("The song's style: " + J.style);
    out.push("Key " + keyWords(J.bars[0].key) + "; " + (S.free ? "free tempo" : S.bpm + " quarter notes a minute (a sixteenth lasts " + (15 / S.bpm).toFixed(2) + " s)") + "; metre " + J.bars[0].meter + ".");
    var uneven = J.bars.some(function (x) { return x.units !== J.bars[0].units || x.key !== J.bars[0].key; });
    out.push("In what follows a bar is written as: the voice with its chord symbols  /  the instruments.");
    var from = Math.max(0, a - AROUND), upto = Math.min(S.bars.length - 1, b + AROUND), i;
    if (from < a) { out.push("Before the place" + (sec && sec.name ? " (" + sec.name + ")" : "") + ":"); for (i = from; i < a; i++) out.push(barLine(S, i)); }
    if (!ins) {
      out.push(J.act === "chords" ? "The bars that get new chords (their notes stay):" : "The bars to write anew, as they are now" + (J.who === "ins" ? " (the voice and its chords stay, write only the instruments)" : J.who === "vocal" ? " (the instruments stay, write only the voice)" : "") + ":");
      for (i = J.first; i <= J.last; i++) out.push(barLine(S, i));
    } else out.push(J.at === 0 ? "The new bars open the song." : J.at === S.bars.length ? "The new bars close the song." : "The new bars go here, between bar " + J.at + " and bar " + (J.at + 1) + ".");
    if (upto > b) { out.push("After the place" + (ins && S.bars[J.at] ? " (" + sectionAt(S, J.at).name + ")" : "") + ":"); for (i = b + 1; i <= upto; i++) out.push(barLine(S, i)); }
    if (ins || (J.act === "rewrite" && J.who === "ins")) { var th = theme(S, from, upto); if (th) out.push("The melody of the chorus, for reference: " + th); }
    out.push("");
    out.push("Request: " + J.text);
    var n = J.n, units = J.bars[0].units;
    out.push("Write " + n + (n === 1 ? " bar" : " bars") + (uneven ? ": " + J.bars.map(function (x, k) { return "bar " + (k + 1) + " has " + x.units + " units (" + x.meter + (x.key ? ", key " + x.key : "") + ")"; }).join("; ") + "."
      : F.join("") === "chords" ? "." : ", each of exactly " + units + " units."));
    if (ins && J.who !== "both") out.push("The voice rests there: write no line for it.");
    if (F.indexOf("vocal") >= 0) {
      var r = singable(S), c = ins ? 0 : notesIn(S, "Vocal", J.first, J.last).length;
      out.push("The singer's notes stay between " + noteName(r[0]) + " and " + noteName(r[1]) + "." + (c ? " The words stay: keep about " + c + " sung notes, one for a syllable." : ""));
    }
    return out.join("\n");
  }
  function singable(S) { return S.vocal ? [Math.max(40, S.vocal[0] - 3), Math.min(84, S.vocal[1] + 3)] : [52, 76]; }
  function messages(S, J) { return [{ role: "system", content: system(S, J) }, { role: "user", content: user(S, J) }]; }

  // the shape as a JSON schema (a host that keeps one), and as llama.cpp's grammar (the Studio's own writer): there every bar adds up by construction,
  // a chord is one the song model knows, the voice stays in its octaves: a small model spends itself on the music alone
  function schema(S, J) {
    var p = {}, F = fields(S, J);
    F.forEach(function (f) { p[f] = f === "chords" ? { type: "array", items: { type: "array", items: { type: ["string", "number"] } } } : { type: "string" }; });
    return { type: "object", additionalProperties: false, required: ["bars"], properties: { bars: { type: "array", minItems: J.n, maxItems: J.n, items: { type: "object", additionalProperties: false, required: F, properties: p } } } };
  }
  function grammar(S, J) {
    var F = fields(S, J), rules = {}, q = S.L / 4, out = [];
    var step = Math.max(1, q / 4);                     // sixteenths are the finest it writes: a grid it can keep
    function lens(U) { return LENGTHS.filter(function (l) { return l <= U && l % step === 0; }); }
    function bar(v, U) {                               // «U units left» as a rule of its own
      var name = v + "-" + U;
      if (rules[name] !== undefined) return name;
      rules[name] = "";
      rules[name] = lens(U).map(function (l) { return v + "-t \"" + (l === 1 ? "" : l) + "\"" + (U - l ? " " + bar(v, U - l) : ""); }).join(" | ");
      return name;
    }
    function tone(lo, hi) {                            // the written notes between two pitches, naturals and marked ones
      var n = [];
      for (var p = lo; p <= hi; p++) { var w = noteName(p); if (/^[A-Ga-g]/.test(w)) n.push(w); }
      return "[_^=]? (" + n.map(function (x) { return "\"" + x + "\""; }).join(" | ") + ") | \"z\"";
    }
    var r = singable(S);
    if (F.indexOf("vocal") >= 0) rules["v-t"] = tone(r[0], r[1]);
    if (F.indexOf("ins") >= 0) rules["i-t"] = tone(S.ins ? Math.max(40, Math.min(55, S.ins[0])) : 52, S.ins ? Math.min(91, Math.max(79, S.ins[1])) : 86);
    if (F.indexOf("chords") >= 0) {
      var flat = (A().signature && J.bars[0].key ? Object.keys(A().signature(J.bars[0].key)).reduce(function (s, l) { return s + A().signature(J.bars[0].key)[l]; }, 0) : 0) < 0;
      rules.root1 = (flat ? FLAT : ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]).map(function (x) { return "\"" + x + "\""; }).join(" | ");
      rules.chord = "\"\\\"\" root1 (\"m\" | \"7\" | \"m7\" | \"maj7\" | \"sus4\" | \"dim\" | \"m7b5\" | \"7sus4\")? (\"/\" root1)? \"\\\"\"";
    }
    var entries = J.bars.map(function (b, i) {
      var name = "b" + b.units + "-" + b.meter.replace("/", "-");
      if (rules[name] === undefined) {
        var beats = +b.meter.split("/")[0], mid = Math.floor(beats / 2) + 1;
        rules[name] = "\"{\" " + F.map(function (f) {
          if (f === "chords") return "\"\\\"chords\\\":[[\" chord \",1]\"" + (beats > 1 ? " (\",[\" chord \"," + mid + "]\")?" : "") + " \"]\"";
          return "\"\\\"" + f + "\\\":\\\"\" " + bar(f === "vocal" ? "v" : "i", b.units) + " \"\\\"\"";
        }).join(" \",\" ") + " \"}\"";
      }
      return name;
    });
    out.push("root ::= \"{\\\"bars\\\":[\" " + entries.join(" \",\" ") + " \"]}\"");
    Object.keys(rules).forEach(function (k) { out.push(k + " ::= " + rules[k]); });
    return out.join("\n") + "\n";
  }

  // ---------------------------------------------------------------- the answer
  function readJson(text) {
    var s = String(text || "").replace(/<think>[\s\S]*?<\/think>/g, "").replace(/```(?:json)?/gi, ""), tries = [];
    var a = s.indexOf("{"), z = s.lastIndexOf("}"), k = s.lastIndexOf("{\"bars\"");
    if (a >= 0 && z > a) tries.push(s.slice(a, z + 1));
    if (k >= 0 && z > k) tries.push(s.slice(k, z + 1));
    for (var i = 0; i < tries.length; i++) {
      var t = [tries[i], tries[i].replace(/,\s*([\]}])/g, "$1")];
      for (var j = 0; j < 2; j++) { try { var o = JSON.parse(t[j]); if (o && typeof o === "object") return Array.isArray(o) ? { bars: o } : o; } catch (e) { /* the next reading of it */ } }
    }
    stop(s.trim() ? "The answer is not the list of bars that was asked for" : "The model answered nothing");
  }
  var TOK = /"[^"]*"|(\^\^|__|\^|_|=)?([A-Ga-gzx])([,']*)([0-9]*)(-?)/y;
  function tokens(body, bar, voice) {
    var out = [], at = 0;
    while (at < body.length) {
      if (/\s/.test(body.charAt(at))) { at++; continue; }
      TOK.lastIndex = at;
      var m = TOK.exec(body);
      if (!m) stop("bar {0}, {1}: «{2}» is not something a score of YuE2 can hold", [bar, voice, body.slice(at, at + 12)]);
      at = TOK.lastIndex;
      if (m[2]) out.push({ acc: m[2] === "z" || m[2] === "x" ? "" : m[1] || "", n: m[2] === "x" ? "z" : m[2], o: m[2] === "z" || m[2] === "x" ? "" : m[3], u: +(m[4] || 1), tie: m[2] === "z" || m[2] === "x" ? "" : m[5] });
    }
    return out;
  }
  function written(ts) { return ts.map(function (t) { return t.acc + t.n + t.o + (t.u === 1 ? "" : t.u) + t.tie; }).join(""); }
  // one line of one bar as the score takes it: chord symbols and bar lines the model added are dropped, a bar written in halved or doubled lengths is
  // brought to its size, an odd length is tied, a bar off by no more than `slack` is evened (HeresyAbc.mend: cut at its end, or filled with a rest)
  function evened(raw, B, bar, voice, slack, notes) {
    var s = String(raw === undefined || raw === null ? "" : raw).replace(/\u2212|\u2013/g, "-").trim().replace(/^\|+|\|+$/g, "").trim(), U = B.units;
    if (/^Z1?$/.test(s) || (Array.isArray(raw) && !raw.length)) return "Z";
    if (!s) stop("bar {0}, {1}: it is empty", [bar, voice]);
    if (s.indexOf("|") >= 0) stop("bar {0}, {1}: several bars in one", [bar, voice]);
    var ts = tokens(s, bar, voice), sum = ts.reduce(function (n, t) { return n + t.u; }, 0), k;
    if (!ts.length) stop("bar {0}, {1}: it is empty", [bar, voice]);
    ts.forEach(function (t, i) { if (t.tie && ts[i + 1] && ts[i + 1].n === "z") t.tie = ""; });   // a tie into a rest is only a longer wish
    for (k = 2; sum !== U && k <= 4; k *= 2) {
      if (sum * k === U && ts.length > 1) { ts.forEach(function (t) { t.u *= k; }); sum = U; notes.scaled = (notes.scaled || 0) + 1; }
      else if (sum === U * k && ts.every(function (t) { return t.u % k === 0; })) { ts.forEach(function (t) { t.u /= k; }); sum = U; notes.scaled = (notes.scaled || 0) + 1; }
    }
    if (Math.abs(sum - U) > slack) stop("bar {0}, {1}: its notes and rests add up to {2} units, and a bar here is {3}", [bar, voice, sum, U]);
    s = written(ts);
    if (sum === U && ts.every(function (t) { return LENGTHS.indexOf(t.u) >= 0; })) return ts.every(function (t) { return t.n === "z"; }) ? "Z" : s;
    var mini = ["X:1", "T:", "M:" + B.meter, "L:1/" + (U * +B.meter.split("/")[1] / +B.meter.split("/")[0]), "Q:1/4=100", 'V: Vocal clef=treble name="Vocal Melody" snm="Vocal"',
      'V: Ins clef=treble name="Ins Melody" snm="Inst."', "K:" + (B.key || "C"), "V: Vocal", "Z|", "V: Ins", s + "|"].join("\n");
    if (sum !== U) notes.evened = (notes.evened || 0) + 1;
    return A().mend(mini).abc.split("\n")[11].replace(/\|$/, "");
  }
  // a chord's name as the song model knows it, its root by the key (lab/chord_spelling.py's rule: flats in a key of flats); null for «no chord»
  var ALIAS = [[/^(maj|M|major)$/, ""], [/^(min|minor|mi|-)$/, "m"], [/^(M7|Maj7|major7|Δ7?|j7|maj9|maj11|maj13|M9)$/, "maj7"], [/^(min7|-7|mi7|m9|m11|m13|min9)$/, "m7"],
    [/^(9|11|13|7b9|7#9|7#11|7b13|7alt|dom7|7b5|7\+)$/, "7"], [/^(sus|sus4add9)$/, "sus4"], [/^(7sus|9sus4?)$/, "7sus4"], [/^(add9|5|add2|2|add11|add4|madd4)$/, ""], [/^(madd9|m\(add9\)|m5)$/, "m"],
    [/^(°|o|dim5)$/, "dim"], [/^(°7|o7)$/, "dim7"], [/^(ø7?|m7\(b5\)|min7b5|-7b5)$/, "m7b5"], [/^(\+|aug5|#5)$/, "aug"], [/^(6\/?9|69|maj6|M6)$/, "6"], [/^(min6|m69|m6\/9)$/, "m6"], [/^(mM7|mmaj7|minmaj7|m\(M7\)|mMaj7)$/, "m(maj7)"]];
  function chordName(raw, key) {
    var s = String(raw || "").replace(/"/g, "").replace(/\u266d/g, "b").replace(/\u266f/g, "#").replace(/\s+/g, "");
    if (!s || /^(N\.?C\.?|none|-|z)$/i.test(s)) return null;
    var m = /^([A-G])(##|bb|#|b)?(.*?)(?:\/([A-G])(##|bb|#|b)?)?$/.exec(s), sig = A().signature && key ? A().signature(key) : null, flat = false, q;
    if (!m) return undefined;
    if (sig) flat = Object.keys(sig).some(function (l) { return sig[l] < 0; });
    q = m[3];
    if (BASE.indexOf(q) < 0) ALIAS.some(function (x) { if (x[0].test(q)) { q = x[1]; return true; } return false; });
    if (BASE.indexOf(q) < 0) return undefined;
    function pc(l, acc) { return (NAT[l] + ({ "#": 1, "##": 2, b: -1, bb: -2 }[acc] || 0) + 12) % 12; }
    function name(l, acc) { return flat && /#/.test(acc || "") ? FLAT[pc(l, acc)] : l + (acc || ""); }
    return name(m[1], m[2]) + q + (m[4] ? "/" + name(m[4], m[5]) : "");
  }
  function chordList(raw, B, bar) {                    // [[units from the bar's start, name]…]
    var out = [], beats = +B.meter.split("/")[0], beat = B.units / beats, list = Array.isArray(raw) ? raw : typeof raw === "string" ? raw.split(/[\s,|]+/).filter(Boolean) : [];
    if (list.length && list.every(function (x) { return typeof x === "string"; })) {   // names alone: spread evenly over the bar
      if (list.length === 2 && /^\d/.test(list[1])) list = [[list[0], +list[1]]];
      else list = list.map(function (x, i) { return [x, 1 + Math.floor(i * beats / list.length)]; });
    } else if (list.length === 2 && typeof list[0] === "string" && typeof list[1] === "number") list = [list];
    list.forEach(function (c) {
      var nm = Array.isArray(c) ? c[0] : c && (c.name || c.chord), bt = Array.isArray(c) ? +c[1] : c && +(c.beat || c.at || 1), name = chordName(nm, B.key);
      if (name === null) return;
      if (name === undefined) stop("bar {0}: «{1}» is not a chord the song model knows", [bar, String(nm).slice(0, 14)]);
      if (!(bt >= 1 && bt < beats + 1)) stop("bar {0}: the chord {1} stands on beat {2}, and the bar has {3}", [bar, name, c && c[1], beats]);
      var at = Math.round((bt - 1) * beat);
      out = out.filter(function (x) { return x[0] !== at; }); out.push([at, name]);
    });
    return out.sort(function (x, y) { return x[0] - y[0]; });
  }
  function restOf(U) { var out = "", left = U; LENGTHS.forEach(function (l) { while (left >= l) { out += "z" + (l === 1 ? "" : l); left -= l; } }); return out; }

  // ---------------------------------------------------------------- into the score
  function lineOf(S, bar) { for (var i = S.groups.length - 1; i >= 0; i--) if (S.groups[i].bar0 <= bar) return S.groups[i]; return null; }
  function endsTied(body) { return /-\s*$/.test(body || ""); }
  // the tie out of a bar taken off, in place; the note it held then starts anew in the bar after it, at the pitch it had (its accidental written when
  // the key alone would sound another)
  function untie(S, lines, bar, v, next) {
    var g = lineOf(S, bar), body = bodies(lines[g.at[v]])[bar - g.bar0];
    lines[g.at[v]] = put(lines[g.at[v]], bar - g.bar0, [body.replace(/-\s*$/, "")]);
    if (!next || !S.bars[bar + 1]) return;
    var t = S.bars[bar + 1].at, held = S.G.voices[v].filter(function (n) { return n[0] < t && n[0] + n[2] > t; })[0], g2 = lineOf(S, bar + 1), b2 = bodies(lines[g2.at[v]])[bar + 1 - g2.bar0];
    if (!held) return;
    var m = /^((?:"[^"]*"|\s)*)(\^\^|__|\^|_|=)?([A-Ga-g])([,']*)/.exec(b2);
    if (!m || m[2]) return;
    var nat = 60 + NAT[m[3].toUpperCase()] + (m[3] === m[3].toLowerCase() ? 12 : 0) + 12 * ((m[4].match(/'/g) || []).length - (m[4].match(/,/g) || []).length), key = S.bars[bar + 1].key;
    var sig = A().signature && key ? A().signature(key)[m[3].toUpperCase()] : 0, alt = held[1] - nat;
    if (alt === sig) return;
    var again = new RegExp("[" + m[3].toUpperCase() + m[3].toLowerCase() + "]").test(b2.slice(m[0].length).replace(/"[^"]*"/g, ""));
    if (again) stop("A held note crosses into bar {0} there: choose one bar more, or one less", [bar + 2]);
    lines[g2.at[v]] = put(lines[g2.at[v]], bar + 1 - g2.bar0, [m[1] + ({ "-2": "__", "-1": "_", 0: "=", 1: "^", 2: "^^" }[alt] || "") + b2.slice(m[1].length)]);
  }
  function packed(list) { var out = []; for (var i = 0; i < list.Vocal.length; i += 4) out.push("V: Vocal", joined(list.Vocal.slice(i, i + 4)), "V: Ins", joined(list.Ins.slice(i, i + 4))); return out; }
  // the lines with the new cells in them; J.act «insert»: new groups, the group they fall into parted, its section named again after a named part
  function build(S, J, lines, list) {
    lines = lines.slice();
    if (J.act !== "insert") {
      S.groups.forEach(function (g) {
        if (g.bar0 + g.n <= J.first || g.bar0 > J.last) return;
        var from = Math.max(J.first, g.bar0), to = Math.min(J.last + 1, g.bar0 + g.n);
        VOICES.forEach(function (v) { lines[g.at[v]] = put(lines[g.at[v]], from - g.bar0, list[v].slice(from - J.first, to - J.first)); });
      });
      return lines;
    }
    var fresh = (J.name ? ["% " + J.name] : []).concat(packed(list)), total = S.bars.length;
    if (J.at >= total) { while (lines.length && !lines[lines.length - 1].trim()) lines.pop(); return lines.concat(fresh); }
    var gi = S.groups.filter(function (g) { return g.bar0 <= J.at; }).length - 1, g = S.groups[gi], start = gi ? S.groups[gi - 1].at.Ins + 1 : lines.findIndex(function (l) { return l === "V: Vocal" || l.indexOf("% ") === 0; });
    if (g.bar0 === J.at) {
      var hasName = lines.slice(start, g.at.Vocal).some(function (l) { return l.indexOf("% ") === 0; }), back = [], at = start;
      if (J.at === 0) {                               // before everything: under the song's own first name, or before it with one of its own
        var same = J.name === "" || (lines[start] || "") === "% " + J.name;
        if (same) { while (at < lines.length && lines[at].indexOf("% ") === 0) at++; fresh = packed(list); }
      } else if (!hasName && J.name) back = ["% " + sectionAt(S, J.at).name].filter(function (l) { return l !== "% "; });
      return lines.slice(0, at).concat(fresh, back, lines.slice(at));
    }
    var cut = J.at - g.bar0, vi = lines.lastIndexOf("V: Vocal", g.at.Vocal), ii = lines.lastIndexOf("V: Ins", g.at.Ins), V = bodies(lines[g.at.Vocal]), I = bodies(lines[g.at.Ins]);
    return lines.slice(0, vi).concat(lines.slice(vi, g.at.Vocal), [joined(V.slice(0, cut))], lines.slice(ii, g.at.Ins), [joined(I.slice(0, cut))], fresh,
      J.name ? ["% " + sectionAt(S, J.at).name].filter(function (l) { return l !== "% "; }) : [], ["V: Vocal", joined(V.slice(cut)), "V: Ins", joined(I.slice(cut))], lines.slice(g.at.Ins + 1));
  }
  // the edit guard reads the song model's fifteen qualities and plain keys; a transcriber's finer chords and modes are said to it by their plain names, on both sides alike
  function plain(text) {
    var lines = String(text).split("\n"), at = lines[4] && lines[4].indexOf("Q:") === 0 ? 7 : 6;
    if ((lines[at] || "").indexOf("K:") !== 0) lines.splice(at, 0, "K:C");
    return lines.map(function (l) {
      l = l.replace(/(^K:|\[K:)([A-G][#b]?)(dor|phr|lyd|mix|loc)/g, function (m, k, tonic, mode) {
        var pc = (NAT[tonic.charAt(0)] + (tonic.charAt(1) === "#" ? 1 : tonic.charAt(1) === "b" ? -1 : 0) - { dor: 2, phr: 4, lyd: 5, mix: 7, loc: 11 }[mode] + 24) % 12;
        return k + ["C", "Db", "D", "Eb", "E", "F", "Gb", "G", "Ab", "A", "Bb", "B"][pc];
      });
      return /^[A-Za-z]:|^%/.test(l) ? l : l.replace(/"([A-G](?:bb|##|b|#)?)([^"\/]*)((?:\/[^"]*)?)"/g, function (m, r, q, bass) {
        if (BASE.indexOf(q) >= 0) return m;
        return '"' + r + (/^m(?!aj)/.test(q) ? (/7/.test(q) ? "m7" : "m") : /^maj/.test(q) ? "maj7" : /^aug/.test(q) ? "aug" : /^6/.test(q) ? "6" : /7/.test(q) ? "7" : "") + bass + '"';
      });
    }).join("\n");
  }
  function guard(before, after, span, insert) {
    var r = root.HeresyInvariants.compare(plain(before), plain(after), { level: "exact", span: span });
    if (!r.read) stop("The edit guard could not read the result ({0})", [r.why]);
    var bad = r.moved.filter(function (m) { return !(insert && m.kind === "bars"); });
    if (bad.length) stop("Something outside the chosen bars would change: {0}", [bad.map(function (m) { return m.say; }).join("; ")]);
  }

  function sounding(G, v, t0, t1) { return G.voices[v].filter(function (n) { return n[0] < t1 && n[0] + n[2] > t0; }).map(function (n) { return [Math.max(n[0], t0) - t0, n[1], Math.min(n[0] + n[2], t1) - Math.max(n[0], t0)]; }); }
  function chordsIn(G, t0, t1) { return G.chords.filter(function (c) { return c[0] >= t0 && c[0] < t1; }).map(function (c) { return [c[0] - t0, c[1]]; }); }

  function take(S, J, answer, last) {
    var o = readJson(answer), F = fields(S, J), said = {}, first = J.act === "insert" ? J.at : J.first, i;
    var bars = Array.isArray(o.bars) ? o.bars : null;
    if (!bars) stop("The answer is not the list of bars that was asked for");
    if (bars.length !== J.n) stop("{0} bars came, {1} were asked for", [bars.length, J.n]);
    var cellsV = [], cellsI = [], chords = [], err = null, wrong = [];
    bars.forEach(function (b, k) {                    // every bar is read, so that one refusal names all that is wrong
      var B = J.bars[k], slack = B.units / (last ? 4 : 8);
      function one(f) { try { return f(); } catch (e) { if (!e.t) throw e; err = err || e; wrong.push(e.message); return ""; } }
      b = b && typeof b === "object" ? b : {};
      cellsV.push(F.indexOf("vocal") >= 0 ? one(function () { return evened(b.vocal, B, k + 1, "vocal", slack, said); }) : J.act === "insert" ? "Z" : B.Vocal);
      cellsI.push(F.indexOf("ins") >= 0 ? one(function () { return evened(b.ins, B, k + 1, "ins", slack, said); }) : B.Ins);
      chords.push(F.indexOf("chords") >= 0 && b.chords !== undefined ? one(function () { return chordList(b.chords, B, k + 1); }) : J.act === "insert" || J.act === "chords" ? [] : null);
    });
    if (err) { err.message = wrong.slice(0, 6).join("; "); throw err; }
    if (said.evened > Math.max(1, J.n / 2)) stop("The lengths are wrong in {0} bars of {1}", [said.evened, J.n]);
    if (F.indexOf("ins") >= 0 && J.who === "ins" && cellsI.every(function (c) { return c === "Z"; })) stop("The instruments have nothing but rests in the answer");
    if (J.act === "insert" && S.full && !(chords[0] || []).length && !chords.some(function (c) { return c && c.length; })) stop("The new bars have no chords");
    // a break that opens without a chord goes on with the one that sounded before it: written, so that nothing is left to chance
    if (J.act === "insert" && S.full && (!chords[0].length || chords[0][0][0] > 0)) {
      var t = S.bars[Math.min(J.at, S.bars.length - 1)].at, was = S.G.chords.filter(function (c) { return J.at >= S.bars.length || c[0] < t; });
      if (was.length) chords[0].unshift([0, was[was.length - 1][1]]);
    }
    if (J.act === "chords" && chords.every(function (c) { return !c.length; })) stop("The new bars have no chords");

    // ties over the edges: kept when the new bars carry them on, else the held note ends at the bar line, and it is said
    var writes = VOICES.filter(function (v) { return J.act === "insert" || F.indexOf(v === "Vocal" ? "vocal" : "ins") >= 0; }), list = { Vocal: cellsV, Ins: cellsI }, ways, got = null, bad = null;
    var tiedIn = first > 0 ? writes.filter(function (v) { return endsTied(S.bars[first - 1][v]); }) : [], tiedOut = J.act === "insert" ? [] : writes.filter(function (v) { return J.last + 1 < S.bars.length && endsTied(S.bars[J.last][v]); });
    writes.forEach(function (v) { if (endsTied(list[v][J.n - 1]) && tiedOut.indexOf(v) < 0) list[v][J.n - 1] = list[v][J.n - 1].replace(/-\s*$/, ""); });
    var held = tiedOut.filter(function (v) { return endsTied(list[v][J.n - 1]); }), loose = tiedOut.filter(function (v) { return held.indexOf(v) < 0; });
    ways = J.act === "insert" ? [{ inn: tiedIn, out: [] }] : [{ inn: [], out: loose }];
    if (J.act !== "insert" && (tiedIn.length || held.length)) ways.push({ inn: tiedIn, out: tiedOut });
    for (i = 0; i < ways.length && !got; i++) {
      try { got = settle(S, J, list, chords, ways[i], first); } catch (e) { bad = bad && !ways[i].inn.length ? bad : e; }
    }
    if (!got) { if (bad.t) throw bad; stop("The score cannot be read with these bars in it: {0}", [bad.message]); }

    // what the ear and the singer need, by the notes that sound
    var G = got.G, t0 = G.bars[first][0], lb = G.bars[first + J.n - 1], t1 = lb[0] + lb[1], out = { abc: got.abc, first: first, last: first + J.n - 1, n: J.n, act: J.act, notes: [], said: said };
    var nv = sounding(G, "Vocal", t0, t1), ni = sounding(G, "Ins", t0, t1);
    if (F.indexOf("vocal") >= 0 && nv.length) {
      var r = singable(S), off = nv.filter(function (n) { return n[1] < r[0] || n[1] > r[1]; });
      if (off.length) stop("The voice goes to {0}, and this song's singer stays between {1} and {2}", [A().noteName(off[0][1]), A().noteName(r[0]), A().noteName(r[1])]);
      if (J.act === "rewrite") {
        var c0 = notesIn(S, "Vocal", J.first, J.last).length, c1 = nv.length;
        if (c0 && (c1 < c0 * 0.7 || c1 > c0 * 1.4)) { if (!last) stop("The voice has {0} notes where the words need about {1}", [c1, c0]); out.notes.push(["The voice has {0} notes here now, and had {1}: the words will be set otherwise", [c1, c0]]); }
      }
    }
    if (F.indexOf("ins") >= 0 && ni.some(function (n) { return n[1] < 33 || n[1] > 100; })) stop("The instruments leave the staff: their notes stay between {0} and {1}", [A().noteName(33), A().noteName(100)]);
    if (J.act !== "insert") {
      var o0 = S.bars[J.first].at, o1 = S.bars[J.last].at + S.bars[J.last].units;
      if (JSON.stringify([sounding(S.G, "Vocal", o0, o1), sounding(S.G, "Ins", o0, o1), chordsIn(S.G, o0, o1)]) === JSON.stringify([nv, ni, chordsIn(G, t0, t1)])) stop("The same bars came back, nothing changed");
    }
    var mended = (said.evened || 0) + (said.scaled || 0);
    if (mended) out.notes.push([mended === 1 ? "One bar was evened to its length" : "{0} bars were evened to their length", [mended]]);
    if (got.cut) out.notes.push(["A note held over the edge now ends at the bar line", []]);
    var nb = G.bars[first + J.n], hasC = G.chords.length && nb && F.indexOf("chords") >= 0;
    if (hasC && !G.chords.some(function (c) { return c[0] === nb[0]; })) {
      var lastC = G.chords.filter(function (c) { return c[0] < nb[0]; }).pop(), oldC = J.act === "insert" ? null : S.G.chords.filter(function (c) { return c[0] < nb[0]; }).pop();
      if (lastC && (!oldC || oldC[1] !== lastC[1])) out.notes.push(["Bar {0} has no chord of its own: {1} goes on into it", [first + J.n + 1, lastC[1]]]);
    }
    if (F.indexOf("chords") < 0 || J.act !== "chords") out.outside = strange(G, ni, t0);
    out.song = song(out.abc);
    out.marks = marks(S, J, G, out.song, first);
    return out;
  }
  // the share of the instruments' notes that belong neither to the key nor to the chord that sounds (said by the bench, never a reason to refuse)
  function strange(G, ni, t0) {
    var bad = 0;
    ni.forEach(function (n) {
      var key = keyAt(G.keys, t0 + n[0]), sig = A().signature && key ? A().signature(key) : null, pc = n[1] % 12;
      var inKey = !sig || Object.keys(NAT).some(function (l) { return (NAT[l] + sig[l] + 12) % 12 === pc; });
      var ch = G.chords.filter(function (c) { return c[0] <= t0 + n[0]; }).pop(), tones = ch && root.HeresyRecite ? root.HeresyRecite.chordTones(ch[1]) : null;
      if (!inKey && !(tones && tones.indexOf(pc) >= 0)) bad++;
    });
    return ni.length ? bad / ni.length : 0;
  }
  function settle(S, J, list, chords, way, first) {
    var insert = J.act === "insert", ref = S.lines.slice(), given = clone(list);
    way.inn.forEach(function (v) { untie(S, ref, first - 1, v, insert); });
    way.out.forEach(function (v) { untie(S, ref, J.last, v, true); });
    way.out.forEach(function (v) { given[v][J.n - 1] = given[v][J.n - 1].replace(/-\s*$/, ""); });
    var lines = build(S, J, ref, given), text = lines.join("\n"), any = chords.some(function (c) { return c; });
    A().parse(text);
    if (any) {                                         // the chords set by the code: into the read score, then only the new bars' cells taken from it
      var G1 = A().grid(text), all = [], keep = G1.chords.filter(function (c) { return !(c[0] >= G1.bars[first][0] && c[0] < G1.bars[first + J.n - 1][0] + G1.bars[first + J.n - 1][1]); });
      chords.forEach(function (c, k) {
        var at = G1.bars[first + k][0], own = c === null ? (insert ? [] : chordsIn(S.G, S.bars[J.first + k].at, S.bars[J.first + k].at + S.bars[J.first + k].units)) : c;
        own.forEach(function (x) { all.push([at + x[0], x[1]]); });
      });
      var T = A().grid(text), done = A().rewrite(text, { chords: keep.concat(all) }).abc, g2 = A().groups(done), dl = done.split("\n");
      g2.groups.forEach(function (g) { bodies(dl[g.at.Vocal]).forEach(function (b, i2) { var n = g.bar0 + i2 - first; if (n >= 0 && n < J.n) given.Vocal[n] = b; }); });
      lines = build(S, J, ref, given); text = lines.join("\n");
      var G2 = A().grid(text);
      if (JSON.stringify([T.voices.Vocal, T.voices.Ins]) !== JSON.stringify([G2.voices.Vocal, G2.voices.Ins])) stop("The melody did not stand under the new chords");
    } else if (J.act === "rewrite" && J.who !== "ins") {   // the voice written anew without chords given: the old ones stand where they stood
      var old = chordsIn(S.G, S.bars[J.first].at, S.bars[J.last].at + S.bars[J.last].units);
      if (old.length) return settle(S, J, list, J.bars.map(function (x, k) { return chordsIn(S.G, S.bars[J.first + k].at, S.bars[J.first + k].at + S.bars[J.first + k].units); }), way, first);
    }
    guard(ref.join("\n"), text, insert ? { before: [first, first - 1], after: [first, first + J.n - 1] } : { before: [J.first, J.last], after: [J.first, J.last] }, insert);
    var G = A().grid(text), outLines = lines;
    if (S.mended) {                                    // a bar the song model wrote off its metre goes back as it wrote it, wherever nothing was changed
      var orig = {};
      Object.keys(S.was).forEach(function (k) { if (ref[k] === S.lines[k]) (orig[S.lines[k]] = orig[S.lines[k]] || []).push(S.was[k]); });
      outLines = lines.map(function (l) { return orig[l] && orig[l].length ? orig[l].shift() : l; });
    }
    return { abc: outLines.join("\n").replace(/\n+$/, "") + (S.tail ? "\n" : ""), G: G, cut: way.inn.length + way.out.length > 0 };
  }

  // which written notes and chords of the new bars are new: for each bar and voice a mark for every written note (a tied one is written twice; rests have
  // none), and one for every chord symbol
  function marks(S, J, G, S2, first) {
    var out = [];
    for (var k = 0; k < J.n; k++) {
      var b = G.bars[first + k], t0 = b[0], t1 = t0 + b[1], m = {}, B = J.act === "insert" ? null : S.bars[J.first + k];
      VOICES.forEach(function (v) {
        var now = sounding(G, v, t0, t1), old = B ? sounding(S.G, v, B.at, B.at + B.units).map(String) : [], at = 0, body = S2.bars[first + k][v];
        m[v] = [];
        if (body !== "Z") tokens(body, k + 1, v).forEach(function (t) {
          if (t.n !== "z") { var n = now.filter(function (x) { return x[0] <= at && at < x[0] + x[2]; })[0]; m[v].push(!n || old.indexOf(String(n)) < 0); }
          at += t.u;
        });
      });
      var oc = B ? chordsIn(S.G, B.at, B.at + B.units).map(String) : [];
      m.chords = chordsIn(G, t0, t1).map(function (c) { return oc.indexOf(String(c)) < 0; });
      out.push(m);
    }
    return out;
  }

  // a stretch of a score as a small score of its own, every bar a measure of its own (for the engraver): { abc, rows: [[first, last]…], a system each }
  function excerpt(S, a, b, wide) {
    var rows = [];
    a = Math.max(0, a); b = Math.min(S.bars.length - 1, b);
    var f = S.bars[a], out = ["X:1", "T:", "M:" + f.meter, "L:1/" + S.L].concat(S.free ? [] : ["Q:1/4=" + S.bpm], ['V: Vocal clef=treble name="Vocal Melody" snm="Vocal"', 'V: Ins clef=treble name="Ins Melody" snm="Inst."', "K:" + (f.key || "C")]);
    var i = a, prev = f;
    while (i <= b) {
      var sec = S.sections.filter(function (s) { return s.first === i; })[0], j = i + 1;
      while (j <= b && j - i < (wide || 4) && S.bars[j].meter === S.bars[i].meter && S.bars[j].key === S.bars[i].key && !S.sections.some(function (s) { return s.first === j; })) j++;
      if (sec && sec.name) out.push("% " + sec.name);
      VOICES.forEach(function (v) {
        out.push("V: " + v);
        if (S.bars[i].meter !== prev.meter) out.push("M:" + S.bars[i].meter);
        if (S.bars[i].key !== prev.key) out.push("K:" + S.bars[i].key);
        out.push(S.bars.slice(i, j).map(function (x, k) { return i + k === b ? x[v].replace(/-\s*$/, "") : x[v]; }).join("|") + "|");
      });
      rows.push([i, j - 1]); prev = S.bars[j - 1]; i = j;
    }
    return { abc: out.join("\n") + "\n", rows: rows };
  }
  // the bars a stretch of the score's text touches (the caret or the selection in its box): [first, last], or null in the header
  function barsAt(S, from, to) {
    var at = 0, lo = -1, hi = -1, starts = S.abc.split("\n").map(function (l) { var x = at; at += l.length + 1; return x; }), src = S.abc.split("\n");
    S.groups.forEach(function (g) {
      VOICES.forEach(function (v) {
        var p = starts[g.at[v]], n = g.bar0;
        cells(src[g.at[v]] || "").forEach(function (c) {
          var e = p + c[2].length + 1;
          if (p <= to && e > from) { if (lo < 0 || n < lo) lo = n; hi = Math.max(hi, n + c[1] - 1); }
          p = e; n += c[1];
        });
      });
    });
    return lo < 0 ? null : [lo, Math.min(hi, S.bars.length - 1)];
  }

  // the lyrics with the new part's tag where the score has it: only between two sections, and only when the lyrics' tags go with the score's up to there
  function lyricsWith(lyrics, S, J) {
    if (J.act !== "insert" || !J.name) return null;
    var k = S.sections.findIndex(function (s) { return s.first === J.at; }), lines = String(lyrics || "").split("\n"), tags = [];
    if (J.at >= S.bars.length) k = S.sections.length;
    if (k < 0 || !String(lyrics || "").trim()) return null;
    lines.forEach(function (l, i) { var m = /^\s*\[([^\]:]+?)(?:\s+\d+)?\]\s*$/.exec(l); if (m) tags.push([m[1].toLowerCase(), i]); });
    for (var i = 0; i < k; i++) if (!tags[i] || !S.sections[i] || tags[i][0].indexOf(S.sections[i].name) !== 0) return null;
    if (k < S.sections.length && !tags[k]) return null;
    if (J.name === "intro" && tags[0] && tags[0][0] === "intro") return null;   // the opening has its tag already
    var tag = "[" + J.name.charAt(0).toUpperCase() + J.name.slice(1) + "]", at = k < tags.length ? tags[k][1] : lines.length;
    if (at >= lines.length) return String(lyrics).replace(/\s+$/, "") + "\n\n" + tag + "\n";
    return lines.slice(0, at).concat([tag, ""], lines.slice(at)).join("\n");
  }

  // ---------------------------------------------------------------- asked, checked, asked again
  function again(S, J, said, answer, why) {
    return said.concat([{ role: "assistant", content: String(answer || "").slice(0, 6000) || "(nothing)" },
      { role: "user", content: "This was refused: " + why + ". Correct it and answer with the whole JSON object again, all " + J.n + " bars, nothing else." + (/add up to/.test(why) ? " Count each bar's units beat by beat before you write it." : /answered nothing/.test(why) ? " Your thinking took all the room there was: think briefly this time and write the answer." : "") }]);
  }
  // ask(messages, attempt) -> a promise of the answer's text; a refusal goes back with its reason, twice at most. An error of the host itself (no answer,
  // no key, stopped) is not an answer to correct: it ends the run and is said as it is
  function run(S, J, ask, onTry) {
    var first = messages(S, J), tries = [];
    function step(said, n) {
      return Promise.resolve(ask(said, n)).then(function (text) {
        var r;
        try { r = take(S, J, text, n === TRIES - 1); } catch (e) {
          if (!e.t) { e.t = "The score cannot be read with these bars in it: {0}"; e.a = [e.message]; }
          tries.push({ t: e.t, a: e.a, say: e.message });
          if (onTry) onTry(n, e);
          if (n >= TRIES - 1) return { ok: false, tries: tries };
          return step(again(S, J, first, text, e.message), n + 1);
        }
        return { ok: true, result: r, tries: tries };
      });
    }
    return step(first, 0);
  }

  root.HeresyScoreAI = { CHIPS: CHIPS, PARTS: PARTS, TRIES: TRIES, MAX: { rewrite: MAX_REWRITE, chords: MAX_CHORDS, insert: MAX_INSERT }, song: song, job: job, fields: fields, messages: messages, grammar: grammar, schema: schema,
    take: take, run: run, again: again, excerpt: excerpt, barsAt: barsAt, lyricsWith: lyricsWith, barAt: barAt, seconds: seconds, sectionAt: sectionAt, notesIn: notesIn, fill: fill, chordName: chordName };
})(typeof window !== "undefined" ? window : globalThis);
