// HERESY 3031 (PLAN «Музыкант»: «Правка партитуры с проверкой инвариантов (EXACT / PITCH / FREE), модулем»; Viktor 20.11.2026: «дальше читаю твоё
// „ловит тихий перепланировщик“ и начинаю понимать силу такого Сторожа. Да, берём, однозначно, и внедряем модульно»; «Правка, которая незаметно сдвинула
// такты, тональность или ноты вне правленного места, не уходит в генерацию»): the edit guard. One score before an edit and after it, the span the edit
// meant to touch (said by the caller, or read from where the two texts differ), and a level:
//   exact  outside the span nothing changes: each bar's written text in both voices, the key and the meter it stands in, the bar's place, the tempo
//   pitch  outside the span the sounding music stands: each bar's notes (voice, onset, pitch, length), its chords, its meter and its place, the tempo;
//          the spelling may change (^F for _G, a key line that writes the same pitches)
//   free   nothing checked
// What moved is said by bar numbers (1-based, as the score's own engraving counts them) and by kind: bars (added, removed, shifted in time), key,
// meter, tempo, notes, chords, spelling. Both scores must be the native two-voice dialect (YueInstrumental.parse); one that is not is said as
// unread, never passed as clean. Our own: a rival's guard was read for the idea only (heresy/MISC/watch-rivals).
//   HeresyInvariants.compare(before, after, { level, span }) -> { ok, level, read, why, moved: [{ kind, bars, voice, t, a, say }], span, say }
//     each moved item says itself in English (say) and as a template with its figures (t, a: «{0}»…), for the page to say in its language
//     span (optional): { before: [first, last], after: [first, last] }, bar indices from 0, inclusive; [n, n - 1] is an empty span at bar n;
//     without it the span is where the two texts differ (a header line touched: the span is the header, every bar outside it)
//   HeresyInvariants.LEVELS = ["exact", "pitch", "free"]
(function (root) {
  "use strict";
  var LEVELS = ["exact", "pitch", "free"];
  var VOICES = ["Vocal", "Ins"];

  // the score as bars: each bar's written text per voice (Z expanded), its key and meter, its notes and chords relative to its start, and where in
  // the text each bar lies (char ranges per voice line, the group's field lines and section comments counted to its first bar)
  function read(text) {
    var Y = root.YueInstrumental;
    if (!Y) throw new Error("YueInstrumental is not loaded");
    var s = Y.parse(text), lines = String(text).split(/\r\n|\n|\r/), offs = [], at = 0;
    for (var i = 0; i < lines.length; i++) { offs.push(at); at += lines[i].length + 1; }
    // X: T: M: L: Q: V: V: K:; with Q: absent (free tempo) the header is seven lines, and the parser, which puts a «Q:» in its own copy, counts one more
    var shift = lines[4] !== undefined && lines[4].indexOf("Q:") !== 0 ? 1 : 0, c = 8 - shift;
    var headEnd = offs[Math.min(c, offs.length - 1)] || 0, hdr = lines.slice(0, c);
    var bars = s.voices.Vocal.bars.map(function (b, k) {
      return { n: k, start: b[0], len: b[1], meter: b[2].join("/"), key: "", text: { Vocal: "", Ins: "" }, notes: [], chords: [], ranges: [] };
    });
    // the written text, voice by voice, line by line in the parser's order
    var count = { Vocal: 0, Ins: 0 }, pending = [];            // pending: char ranges (fields, comments) for the next group's first bar
    for (var L = c; L < lines.length; L++) {
      var line = lines[L], m = /^V: (Vocal|Ins)$/.exec(line);
      if (line.indexOf("% ") === 0 || /^[MK]:/.test(line) || m) { pending.push([offs[L], offs[L] + line.length + 1]); continue; }
      var name = s.musicLines[L + shift];
      if (!name) continue;
      var pos = offs[L], parts = line.slice(0, -1).split("|"), first = true;
      for (var p = 0; p < parts.length; p++) {
        var raw = parts[p], body = raw.trim(), r = [pos, pos + raw.length + 1];
        pos += raw.length + 1;
        var z = /^Z([2-4])?$/.exec(body), times = z ? parseInt(z[1] || "1", 10) : 1;
        for (var t = 0; t < times; t++) {
          var bar = bars[count[name]];
          if (!bar) break;
          bar.text[name] = z ? "Z" : body.replace(/\s+/g, "");
          bar.ranges.push(r);
          if (first) { bar.ranges = bar.ranges.concat(pending); pending = []; first = false; }
          count[name]++;
        }
      }
    }
    VOICES.forEach(function (name) {
      var v = s.voices[name];
      v.notes.forEach(function (x) {
        var k = barAt(bars, x[0]);
        if (k >= 0) bars[k].notes.push([name, round(x[0] - bars[k].start), x[1], round(x[2])]);
      });
      if (name === "Vocal") v.chords.forEach(function (x) { var k = barAt(bars, x[0]); if (k >= 0) bars[k].chords.push([round(x[0] - bars[k].start), x[1]]); });
    });
    var keys = s.voices.Vocal.keys;
    bars.forEach(function (b) {
      var key = keys[0][1];
      keys.forEach(function (kk) { if (kk[0] <= b.start + 1e-9) key = kk[1]; });
      var inner = keys.filter(function (kk) { return kk[0] > b.start + 1e-9 && kk[0] < b.start + b.len - 1e-9; }).map(function (kk) { return kk[1]; });
      b.key = key + (inner.length ? ">" + inner.join(">") : "");
    });
    return { bars: bars, header: hdr.join("\n"), headEnd: headEnd, tempo: s.free ? "free" : String(s.bpm), unit: s.unit, key0: keys[0][1], meter0: bars.length ? bars[0].meter : "" };
  }
  function round(x) { return Math.round(x * 1e6) / 1e6; }
  function barAt(bars, t) {
    for (var k = 0; k < bars.length; k++) if (t >= bars[k].start - 1e-9 && t < bars[k].start + bars[k].len - 1e-9) return k;
    return -1;
  }

  // the span from the texts: the common start and end, the bars the differing stretch touches in each
  function textSpan(a, b, ra, rb) {
    var p = 0, n = Math.min(a.length, b.length);
    while (p < n && a.charCodeAt(p) === b.charCodeAt(p)) p++;
    var s = 0;
    while (s < n - p && a.charCodeAt(a.length - 1 - s) === b.charCodeAt(b.length - 1 - s)) s++;
    function touched(r, from, to) {
      if (to <= from) { from = Math.max(0, from - 1); to = from + 2; }      // a pure insertion or deletion: the bars on both sides of its place
      var hit = [];
      r.bars.forEach(function (bar) { if (bar.ranges.some(function (x) { return x[0] < to && from < x[1]; })) hit.push(bar.n); });
      return { header: from < r.headEnd, first: hit.length ? hit[0] : -1, last: hit.length ? hit[hit.length - 1] : -2 };
    }
    var ta = touched(ra, p, a.length - s), tb = touched(rb, p, b.length - s);
    if (a === b) return { header: false, before: [0, -1], after: [0, -1], same: true };
    var header = ta.header || tb.header;
    function fix(t, other) {
      if (t.first >= 0) return [t.first, t.last];
      var at = other.first >= 0 ? other.first : 0;                           // touched nothing here (an insertion there): an empty span at its place
      return [at, at - 1];
    }
    return { header: header, before: fix(ta, tb), after: fix(tb, ta) };
  }

  function ranges(nums) {                              // [3, 4, 5, 9] -> "3–5, 9" (bar numbers 1-based)
    nums = nums.slice().sort(function (x, y) { return x - y; });
    var out = [], i = 0;
    while (i < nums.length) {
      var j = i;
      while (j + 1 < nums.length && nums[j + 1] === nums[j] + 1) j++;
      out.push(j > i ? (nums[i] + 1) + "–" + (nums[j] + 1) : String(nums[i] + 1));
      i = j + 1;
    }
    return out.join(", ");
  }
  function fill(t, a) { return String(t).replace(/\{(\d)\}/g, function (m, i) { return a[+i] !== undefined ? String(a[+i]) : m; }); }
  function item(kind, bars, t, a, voice) { return { kind: kind, bars: bars, voice: voice || "", t: t, a: a, say: fill(t, a) }; }
  function sameNotes(x, y) { return JSON.stringify(x.notes) === JSON.stringify(y.notes); }
  function sameChords(x, y) { return JSON.stringify(x.chords) === JSON.stringify(y.chords); }
  function sameText(x, y) { return x.text.Vocal === y.text.Vocal && x.text.Ins === y.text.Ins; }
  function voicesOf(x, y) {
    var v = [];
    VOICES.forEach(function (name) {
      var a = JSON.stringify(x.notes.filter(function (n) { return n[0] === name; })), b = JSON.stringify(y.notes.filter(function (n) { return n[0] === name; }));
      if (a !== b) v.push(name);
    });
    return v;
  }

  function compare(before, after, opts) {
    opts = opts || {};
    var level = LEVELS.indexOf(opts.level) >= 0 ? opts.level : "pitch";
    var out = { ok: true, level: level, read: true, why: "", moved: [], span: null, say: "" };
    if (level === "free") return out;
    var ra, rb, side = "before";
    // HERESY 3031 (the review): each side read on its own, so the page can tell an edit that broke a readable score («after») from one never native
    try { ra = read(before); side = "after"; rb = read(after); } catch (e) {
      out.ok = false; out.read = false; out.side = side; out.why = String(e && e.message || e);
      out.t = "The edit guard could not read the score ({0}): nothing was checked"; out.a = [out.why]; out.say = fill(out.t, out.a);
      return out;
    }
    var sp = opts.span && opts.span.before && opts.span.after ? { header: !!opts.span.header, before: opts.span.before, after: opts.span.after }
      : textSpan(String(before), String(after), ra, rb);
    out.span = sp;
    if (sp.same) return out;
    var nb = ra.bars.length, na = rb.bars.length, b0 = sp.before[0], b1 = sp.before[1], a0 = sp.after[0], a1 = sp.after[1];
    var moved = { notes: {}, chords: {}, key: {}, meter: {}, spelling: {}, voices: {} };
    function judge(x, y, shownAt) {                     // two bars that should be one: what differs, at the after-score's bar number
      if (x.meter !== y.meter || Math.abs(x.len - y.len) > 1e-9) moved.meter[shownAt] = 1;
      var notes = !sameNotes(x, y), chords = !sameChords(x, y);
      if (notes) { moved.notes[shownAt] = 1; voicesOf(x, y).forEach(function (v) { moved.voices[v] = 1; }); }
      if (chords) moved.chords[shownAt] = 1;
      if (level === "exact") {
        if (x.key !== y.key) moved.key[shownAt] = 1;
        else if (!sameText(x, y) && !notes && !chords) moved.spelling[shownAt] = 1;
      }
    }
    var pre = Math.min(b0, a0, nb, na);
    for (var i = 0; i < pre; i++) judge(ra.bars[i], rb.bars[i], i);
    var tailB = nb - 1 - b1, tailA = na - 1 - a1, tail = Math.min(tailB, tailA);
    for (var k = 1; k <= tail; k++) judge(ra.bars[nb - k], rb.bars[na - k], na - k);
    // the bars' places: a span that changed its bar count or its length moves every bar after it
    var lenB = 0, lenA = 0;
    for (var q = Math.max(0, b0); q <= b1 && q < nb; q++) lenB += ra.bars[q].len;
    for (var w = Math.max(0, a0); w <= a1 && w < na; w++) lenA += rb.bars[w].len;
    // said only when bars stand after the span: an edit or a plan that goes on to the end moves nothing past it
    if ((tailA > 0 || tailB > 0) && (nb !== na || Math.abs(lenB - lenA) > 1e-9)) {
      var d = na - nb, beats = round(lenA - lenB), from = b1 + 2, to = a1 + 2;
      if (d === 1) out.moved.push(item("bars", [], "Bars shifted: the edit added a bar; bar {0} is bar {1} now", [from, to]));
      else if (d > 1) out.moved.push(item("bars", [], "Bars shifted: the edit added {0} bars; bar {1} is bar {2} now", [d, from, to]));
      else if (d === -1) out.moved.push(item("bars", [], "Bars shifted: the edit removed a bar; bar {0} is bar {1} now", [from, to]));
      else if (d < -1) out.moved.push(item("bars", [], "Bars shifted: the edit removed {0} bars; bar {1} is bar {2} now", [-d, from, to]));
      else out.moved.push(item("bars", [], beats > 0 ? "Bars shifted: the edited bars are {0} beats longer; bars {1}–{2} start later"
                                                      : "Bars shifted: the edited bars are {0} beats shorter; bars {1}–{2} start earlier", [Math.abs(beats), to, na]));
    }
    // a tempo or a meter typed on the header line is the edit itself (its span the header) and said nowhere else; one moved by an edit elsewhere is said
    if (ra.tempo !== rb.tempo && !sp.header) out.moved.push(item("tempo", [], "The tempo changed: {0} → {1}", [ra.tempo, rb.tempo]));
    var keyBars = Object.keys(moved.key).map(Number);
    if (level === "exact" && ra.key0 !== rb.key0) out.moved.push(item("key", [], "The key changed: K:{0} → K:{1}", [ra.key0, rb.key0]));
    else if (level === "exact" && keyBars.length) out.moved.push(item("key", keyBars.map(function (n) { return n + 1; }), "The key changed outside the edit: bars {0}", [ranges(keyBars)]));
    if (ra.meter0 !== rb.meter0 && !Object.keys(moved.meter).length && !sp.header) out.moved.push(item("meter", [], "The meter changed: {0} → {1}", [ra.meter0, rb.meter0]));
    [["meter", "The meter changed outside the edit: bars {0}"], ["notes", "Notes changed outside the edit: bars {0}"], ["chords", "Chords changed outside the edit: bars {0}"],
     ["spelling", "The spelling changed outside the edit (the same pitches): bars {0}"]].forEach(function (pair) {
      var nums = Object.keys(moved[pair[0]]).map(Number);
      if (!nums.length) return;
      var voice = pair[0] === "notes" ? Object.keys(moved.voices).join(", ") : "", bars = nums.map(function (n) { return n + 1; });
      out.moved.push(voice ? item(pair[0], bars, "Notes changed outside the edit: bars {0} ({1})", [ranges(nums), voice], voice) : item(pair[0], bars, pair[1], [ranges(nums)]));
    });
    out.ok = !out.moved.length;
    out.say = out.moved.map(function (m) { return m.say; }).join("\n");
    return out;
  }

  root.HeresyInvariants = { compare: compare, read: read, LEVELS: LEVELS, ranges: ranges, fill: fill };
})(typeof window !== "undefined" ? window : globalThis);
