// DAW Ф3 · 08 (the DAW vision of 28.11.2026, feature 08 «Нотная дорожка, которая звучит твоими инструментами»: «В DAW появляется дорожка нот с
// инструментом: Pianoteq по твоей лицензии, банка SFZ из Сборщика (Дудук, Шофар), SF2 из библиотеки оркестра. Ноты приходят из партитуры, из
// MuScriptor со стема или с Oxygen 61. Правишь ноту — Голем перерендеривает кусок, путь Forge играет его через секунду-две»; Viktor 02.12.2026:
// «Свою пятифазную ересь DAW закрой первостепенным приоритетом»): the note lane's page half. Dark until Engine → Defaults → «DAW: next features»
// (window.ruachDawNext): with the switch off nothing here is drawn or asked.
//   · New note lane… (the DAW head's ♪): its notes from the score, a MuScriptor transcription of a stem, a MIDI file of the tree, nothing (draw them,
//     or play them on the Oxygen); its instrument a chip of the lab's (GET /lab/daw/notelane/instruments: one that cannot play here stays, saying
//     why); POST /lab/daw/notelane renders it whole and the DAW takes it in as a lane;
//   · its editor (the lane's menu → Edit notes…): a piano roll on the DAW's own time, under the lanes: a click on empty space draws a note (dragged,
//     its length), a note dragged moves, its right edge dragged lengthens it, the wheel over it its velocity, a right-click or Delete takes it away;
//     each gesture is one POST /lab/daw/notelane/edit with the span of the 5 s pieces it touches, the lab renders those pieces only and the lane plays
//     the new version («edited · re-rendered 0:42–0:47»); Ctrl+Z brings the notes and the version before back without a render;
//   · the Oxygen 61 (any MIDI keyboard) through Web MIDI against the transport: Record plays the song from the playhead and lays what is played as notes
//     at the song's time, quantised to the heard grid when asked; nothing sounds under the fingers (the vision: no live monitoring): the lane
//     renders when the take stops.
(function () {
  "use strict";
  var PIECE = 5.0, REL = 2.0;                        // the lab's pieces (daw_play.PIECE) and a note's release past its end (note_lanes.REL)
  var NL = { lane: "", path: "", notes: [], inst: null, pedal: false, undo: [], redo: [], busy: false, pending: null, box: null, chips: null,
             drag: null, sel: -1, rec: null, q: "off", said: "", bad: false, key: "", raf: 0, wheelT: 0, ms: null };
  function M() { return window.HeresyMixer; }
  function K() { return M() && M().k; }
  function tr(s) { return window.RuachI18n ? window.RuachI18n.t(s) : s; }
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function on() { return !!(window.ruachDawNext && window.ruachDawNext()); }
  function clock(t) { return K() ? K().clock(t) : String(t); }
  function take() { var k = K(); return k && k.S && k.S.take ? k.S.take.name : ""; }
  function set() { var k = K(); return k && k.S ? k.S.set : ""; }
  function strip(n) { var i = K() && K().info(); return i ? i.strips.filter(function (s) { return s.name === n; })[0] || null : null; }
  function post(path, body) {
    return fetch(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) })
      .then(function (r) { return r.json().catch(function () { return {}; }).then(function (b) { if (!r.ok) throw new Error(b.error || ("HTTP " + r.status)); return b; }); });
  }
  function getJson(path) {
    return fetch(path).then(function (r) { return r.json().catch(function () { return {}; }).then(function (b) { if (!r.ok) throw new Error(b.error || ("HTTP " + r.status)); return b; }); });
  }
  function chips() {                                  // the lab's instrument chips, asked once a page
    if (NL.chips) return Promise.resolve(NL.chips);
    return getJson("/lab/daw/notelane/instruments").then(function (d) { NL.chips = d.instruments || []; NL.windows = !!d.windows; return NL.chips; });
  }
  function names(p) { var N = ["C", "C♯", "D", "E♭", "E", "F", "F♯", "G", "A♭", "A", "B♭", "B"]; return N[((p % 12) + 12) % 12] + (Math.floor(p / 12) - 1); }
  function r3(t) { return Math.round(t * 1000) / 1000; }
  function sorted(ns) { return ns.slice().sort(function (a, b) { return a[0] - b[0] || a[2] - b[2] || a[1] - b[1]; }); }
  function same(a, b) { return a[0] === b[0] && a[1] === b[1] && a[2] === b[2] && a[3] === b[3]; }

  // ---- the pieces an edit touches (the lab's note_lanes.touched without the pedal: its own answer is the one that counts)
  function touched(old, neu) {
    var ka = {}, kb = {}, spans = [], ks = {}, out = [];
    old.forEach(function (n) { ka[n.join(",")] = n; });
    neu.forEach(function (n) { kb[n.join(",")] = n; });
    Object.keys(ka).forEach(function (k) { if (!kb[k]) spans.push([ka[k][0], ka[k][1] + REL]); });
    Object.keys(kb).forEach(function (k) { if (!ka[k]) spans.push([kb[k][0], kb[k][1] + REL]); });
    var L = K() && K().info() ? K().info().seconds : 0, last = Math.max(0, Math.ceil(L / PIECE) - 1);
    spans.forEach(function (s) { var k0 = Math.floor(Math.max(0, s[0]) / PIECE), k1 = Math.floor((Math.min(s[1], L) - 1e-9) / PIECE); for (var k = k0; k <= Math.min(last, Math.max(k0, k1)); k++) ks[k] = 1; });
    Object.keys(ks).forEach(function (k) { out.push(+k); });
    return out.sort(function (a, b) { return a - b; });
  }
  function spanOf(pieces) { var L = K().info().seconds; return pieces.length ? [r3(pieces[0] * PIECE), r3(Math.min(L, (pieces[pieces.length - 1] + 1) * PIECE))] : null; }

  // ---- the grid: the heard beats, subdivided, for drawing and for the quantise
  function beats() { var g = M().grid.data(); return g && g.beats && g.beats.length > 1 ? g.beats : null; }
  function stepOf() { var b = beats(); return b ? (b[b.length - 1] - b[0]) / (b.length - 1) : 0.5; }
  function snap(t) {
    if (NL.q === "off") return r3(t);
    var b = beats(), div = NL.q === "1/4" ? 4 : NL.q === "1/2" ? 2 : 1;
    if (!b) return r3(Math.round(t / (0.5 / div)) * (0.5 / div));
    var best = t, d = 1e9;
    for (var i = 0; i + 1 < b.length; i++) {
      if (b[i + 1] < t - 2 || b[i] > t + 2) continue;
      for (var j = 0; j < div; j++) { var x = b[i] + (b[i + 1] - b[i]) * j / div, dd = Math.abs(x - t); if (dd < d) { d = dd; best = x; } }
    }
    return r3(best);
  }

  // ---- the editor's panel
  function view() { var k = K(); return k && k.view ? k.view() : { t0: 0, span: 1 }; }
  function waveRect() { var c = document.querySelector("#mxLanes canvas[data-mx-wave]"); return c ? c.getBoundingClientRect() : null; }
  function rangeOf() {
    var lo = 127, hi = 0;
    NL.notes.forEach(function (n) { if (n[2] < lo) lo = n[2]; if (n[2] > hi) hi = n[2]; });
    if (hi < lo) { lo = 55; hi = 79; }
    var mid = (lo + hi) / 2, half = Math.max(12, (hi - lo) / 2 + 3);
    return [Math.max(0, Math.floor(mid - half)), Math.min(127, Math.ceil(mid + half))];
  }
  function geo() {
    var c = NL.box && NL.box.querySelector("canvas.nl-roll");
    if (!c) return null;
    var v = view(), rg = NL.rg || (NL.rg = rangeOf()), w = c.clientWidth || 600, h = c.clientHeight || 180, rows = rg[1] - rg[0] + 1;
    return { c: c, w: w, h: h, t0: v.t0, span: v.span, lo: rg[0], hi: rg[1], rh: h / rows,
             x: function (t) { return (t - v.t0) / v.span * w; }, t: function (x) { return v.t0 + x / Math.max(1, w) * v.span; },
             y: function (p) { return h - (p - rg[0] + 1) * (h / rows); }, p: function (y) { return Math.max(0, Math.min(127, rg[0] + Math.floor((h - y) / (h / rows)))); } };
  }
  function draw() {
    var G = geo();
    if (!G) return;
    var c = G.c, dpr = window.devicePixelRatio || 1;
    c.width = Math.round(G.w * dpr); c.height = Math.round(G.h * dpr);
    var g = c.getContext("2d"), css = getComputedStyle(c), ink = css.getPropertyValue("--ink").trim() || "#ccc", acc = css.getPropertyValue("--accent").trim() || "#b5163a";
    g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, G.w, G.h);
    for (var p = G.lo; p <= G.hi; p++) {               // the black keys' rows faint, the C's line
      var k = p % 12;
      if ([1, 3, 6, 8, 10].indexOf(k) >= 0) { g.fillStyle = ink; g.globalAlpha = 0.05; g.fillRect(0, G.y(p), G.w, G.rh); }
      if (k === 0) { g.globalAlpha = 0.18; g.fillStyle = ink; g.fillRect(0, G.y(p) + G.rh - 1, G.w, 1); g.globalAlpha = 0.6; g.font = "10px sans-serif"; g.fillText(names(p), 3, G.y(p) + G.rh - 3); }
    }
    var b = beats();
    if (b) { g.fillStyle = ink; b.forEach(function (t, i) { var x = Math.round(G.x(t)) + 0.5; if (x < 0 || x > G.w) return; g.globalAlpha = i % 4 ? 0.06 : 0.14; g.fillRect(x, 0, 1, G.h); }); }
    NL.notes.forEach(function (n, i) {
      var a = G.x(n[0]), e = G.x(n[1]);
      if (e < 0 || a > G.w) return;
      g.globalAlpha = 0.35 + 0.65 * (n[3] / 127); g.fillStyle = i === NL.sel ? ink : acc;
      g.fillRect(a, G.y(n[2]) + 1, Math.max(2, e - a - 1), Math.max(2, G.rh - 2));
    });
    if (NL.rec && NL.rec.got.length) { g.fillStyle = ink; NL.rec.got.forEach(function (n) { g.globalAlpha = 0.5; g.fillRect(G.x(n[0]), G.y(n[2]) + 1, Math.max(2, G.x(n[1]) - G.x(n[0])), Math.max(2, G.rh - 2)); }); }
    var at = K().pos(), px = G.x(at);
    if (px >= 0 && px <= G.w) { g.globalAlpha = 0.9; g.fillStyle = acc; g.fillRect(Math.round(px), 0, 1, G.h); }
    g.globalAlpha = 1;
  }
  function loop() {                                   // drawn again when the DAW's view, the playhead or the lane's version moves (only while open)
    if (!NL.box) { NL.raf = 0; return; }
    var v = view(), k = K(), key = v.t0 + "|" + v.span + "|" + Math.round(k.pos() * 20) + "|" + (k.S.playing ? 1 : 0);
    var r = waveRect();
    if (!r || !r.width) { close(); NL.raf = 0; return; }   // HERESY 3573 (A-48): the DAW went out of sight (its window closed, another room): its editor goes with it
    if (r && NL.box) { NL.box.style.left = Math.max(0, r.left - 8) + "px"; NL.box.style.width = (r.width + 16) + "px"; }
    var cur = k.versionOf(NL.lane);
    if (cur && NL.path && cur !== NL.path && !NL.busy) load(NL.lane, cur);   // its chip or the DAW's undo chose another version: its notes come with it
    if (key !== NL.key) { NL.key = key; draw(); }
    NL.raf = requestAnimationFrame(loop);
  }
  function sayIt(t, bad) {
    NL.said = t || ""; NL.bad = !!bad;
    var el = NL.box && NL.box.querySelector(".nl-say");
    if (el) { el.textContent = NL.said; el.classList.toggle("is-bad", NL.bad); }
  }
  function headHtml() {
    var st = strip(NL.lane), list = NL.chips || [];
    return '<div class="nl-head"><b class="nl-title" translate="no">' + esc(st ? st.title : NL.lane) + "</b>" +
      '<span class="nl-chips" role="group" aria-label="' + esc(tr("Instrument")) + '">' + list.map(function (c) {
        var cur = NL.inst && NL.inst.id === c.id;
        return '<button type="button" class="mx-ms nl-chip' + (cur ? " is-on" : "") + '" data-nl-inst="' + esc(c.id) + '" aria-pressed="' + cur + '"' + (c.ok ? "" : " disabled") +
          ' translate="no" data-tip="' + esc(c.ok ? (c.licence ? tr("Played by the Pianoteq installed here; by its licence its sound is never for training") : tr("Plays the lane with this instrument (the whole lane renders again)")) : c.why) + '">' + esc(c.label) + "</button>";
      }).join("") + "</span>" +
      '<button type="button" class="btn ghost small nl-x" data-nl="close" aria-label="' + esc(tr("Close")) + '">×</button></div>' +
      '<div class="nl-bar">' +
      '<button type="button" class="mx-ms nl-rec' + (NL.rec ? " is-on" : "") + '" data-nl="rec" aria-pressed="' + !!NL.rec + '" data-tip="' + esc(tr("Record from a MIDI keyboard (the Oxygen 61): the song plays from the playhead and what you play lands as notes at its time; nothing sounds under the fingers, the lane renders when you stop")) + '">● ' + esc(tr("Record")) + "</button>" +
      '<label class="nl-q" data-tip="' + esc(tr("Notes drawn, moved and recorded snap to the heard grid: off, every beat, half a beat, a quarter")) + '">' + esc(tr("Snap")) + ' <select data-nl="q">' +
      [["off", "off"], ["1", "beat"], ["1/2", "1/2"], ["1/4", "1/4"]].map(function (o) { return '<option value="' + o[0] + '"' + (NL.q === o[0] ? " selected" : "") + ">" + esc(tr(o[1])) + "</option>"; }).join("") + "</select></label>" +
      '<button type="button" class="mx-ms" data-nl="from" data-tip="' + esc(tr("The lane's notes taken anew from the score or a MuScriptor transcription (one render, Ctrl+Z brings these back)")) + '">' + esc(tr("Notes from…")) + "</button>" +
      '<button type="button" class="mx-ms" data-nl="undo"' + (NL.undo.length ? "" : " disabled") + ' data-tip="' + esc(tr("Undo (Ctrl+Z): the notes and the version before, no render")) + '">↶</button>' +
      '<button type="button" class="mx-ms" data-nl="redo"' + (NL.redo.length ? "" : " disabled") + ' data-tip="' + esc(tr("Redo (Ctrl+Shift+Z)")) + '">↷</button>' +
      '<span class="nl-say row-hint" role="status"></span></div>' +
      '<canvas class="nl-roll" tabindex="0" data-tip="' + esc(tr("A click draws a note (dragged: its length), a note dragged moves, its right edge lengthens it, the wheel over it sets its velocity, a right-click or Delete takes it away. Not a synth under the fingers: you hear an edit once its piece has rendered")) + '"></canvas>';
  }
  function paint() {
    if (!NL.box) return;
    var had = document.activeElement && document.activeElement.classList && document.activeElement.classList.contains("nl-roll") && NL.box.contains(document.activeElement);
    NL.box.innerHTML = headHtml();
    if (had) NL.box.querySelector("canvas.nl-roll").focus();   // the keys stay the editor's across its repaint
    sayIt(NL.said, NL.bad);
    draw();
  }
  // HERESY 3570: closed while it records (the cross, another lane's notes, the DAW gone from sight), it writes down what was played, as Record again does; it
  // was thrown away without a word. A recording of a take no longer in the DAW has no lane to go to
  function close() {
    if (NL.rec) recStop(NL.of !== take() + "|" + set());
    if (NL.box) { NL.box.remove(); NL.box = null; window.removeEventListener("keydown", onKey, true); }
    NL.lane = ""; NL.path = ""; NL.undo = []; NL.redo = []; NL.sel = -1;
  }
  function load(n, path) {
    NL.busy = true;
    return getJson("/lab/daw/notelane?" + "name=" + encodeURIComponent(take()) + "&path=" + encodeURIComponent(path)).then(function (v) {
      NL.busy = false;
      if (NL.lane !== n) return;
      NL.path = path; NL.notes = sorted(v.notes || []); NL.inst = v.instrument; NL.pedal = !!v.pedal; NL.rg = null; NL.sel = -1; paint();
    }, function (e) { NL.busy = false; NL.path = path; sayIt(tr("Its notes did not load: {0}").replace("{0}", e.message), true); });
  }
  function open(n) {
    if (!on() || !K()) return;
    var st = strip(n);
    if (!st || !st.note_lane) return;
    if (NL.lane !== n) close();
    NL.lane = n; NL.of = take() + "|" + set();
    if (!NL.box) {
      var b = NL.box = document.createElement("div");
      b.id = "nlPanel"; b.className = "mx-fadebox nl-panel"; b.setAttribute("role", "region"); b.setAttribute("aria-label", tr("Notes"));
      b.addEventListener("click", onClick);
      b.addEventListener("change", onChange);
      b.addEventListener("pointerdown", onDown);
      b.addEventListener("contextmenu", onMenu);
      b.addEventListener("wheel", onWheel, { passive: false });
      window.addEventListener("keydown", onKey, true);   // before the page's own shortcuts: Ctrl+Z here is the editor's while it is in hand
      document.body.appendChild(b);
      RuachEsc.on(b, function () { if (NL.rec) recStop(); else close(); });   // HERESY 3570: it had no Esc at all and stayed over every room (A-48); while it records, Esc ends the recording and keeps its notes
    }
    paint();
    chips().then(paint, function (e) { sayIt(tr("The instruments did not load: {0}").replace("{0}", e.message), true); });
    load(n, K().versionOf(n) || st.path);
    if (!NL.raf) NL.raf = requestAnimationFrame(loop);
  }

  // ---- an edit: one request for the pieces it touches; a later edit waits for it and goes from the version it makes
  function commit(neu, extra) {
    neu = sorted(neu);
    var old = NL.notes, pieces = touched(old, neu);
    if (!extra && !pieces.length) { NL.notes = neu; draw(); return; }
    NL.undo.push({ notes: old, path: NL.path }); NL.redo = [];
    NL.notes = neu; draw();
    send(Object.assign({ notes: neu, span: extra ? null : spanOf(pieces) }, extra || {}));
  }
  function send(body) {
    if (!body.lane) { body.lane = NL.lane; body.path = NL.path; }   // HERESY 3570: an edit that waits is its own lane's, also when another one is open by then
    if (NL.busy) { NL.pending = body; return; }
    NL.busy = true; paint();
    var lane = body.lane, path = lane === NL.lane ? NL.path : body.path, sp = body.span, of = take() + "|" + set();
    sayIt(body.instrument ? tr("Rendering the whole lane with {0}…").replace("{0}", body.label || "") : sp ? tr("Re-rendering {0}–{1}…").replace("{0}", clock(sp[0])).replace("{1}", clock(sp[1])) : tr("Rendering…"));
    post("/lab/daw/notelane/edit", { name: take(), set: set(), path: path, notes: body.notes, instrument: body.instrument || null, span: sp })
      .then(function (r) {
        if (r.same) return r;
        if (NL.lane !== lane && of !== take() + "|" + set()) return null;
        return K().refresh().then(function () {        // HERESY 3570: the editor closed meanwhile: the lane still takes the version made of its last edit
          if (NL.lane === lane) { NL.path = r.version.path; if (body.instrument) NL.inst = body.instrument; }
          if (of === take() + "|" + set()) K().setVersion(lane, r.version.path);
          return r;
        });
      })
      .then(function (r) {
        NL.busy = false;
        var p = NL.pending; NL.pending = null;
        if (p && p.lane === lane && r && !r.same) p.path = r.version.path;   // it goes on from the version just made
        if (!r) return;
        if (NL.lane !== lane) { if (p) send(p); return; }
        sayIt(r.same ? tr("Nothing changed") : r.whole ? tr("edited · the whole lane re-rendered") : tr("edited · re-rendered {0}–{1}").replace("{0}", clock(r.span[0])).replace("{1}", clock(r.span[1])));
        paint();
        if (p) send(p);
      }, function (e) {
        NL.busy = false; NL.pending = null;
        if (NL.lane !== lane) { if (window.HeresyToast) window.HeresyToast(tr("Not rendered: {0}").replace("{0}", e.message), "bad"); return; }   // its editor is closed: said on the page
        var u = NL.undo.pop();
        if (u) { NL.notes = u.notes; NL.path = u.path; }
        paint(); sayIt(tr("Not rendered: {0}").replace("{0}", e.message), true);
      });
  }
  function undo() {
    if (!NL.undo.length || NL.busy) return;
    var u = NL.undo.pop();
    NL.redo.push({ notes: NL.notes, path: NL.path });
    NL.notes = u.notes; NL.path = u.path; K().setVersion(NL.lane, u.path); paint(); sayIt(tr("Undone: the notes and the version before"));
  }
  function redo() {
    if (!NL.redo.length || NL.busy) return;
    var r = NL.redo.pop();
    NL.undo.push({ notes: NL.notes, path: NL.path });
    NL.notes = r.notes; NL.path = r.path; K().setVersion(NL.lane, r.path); paint(); sayIt(tr("Redone"));
  }

  // ---- the pointer on the roll
  function hit(G, e) {
    var r = G.c.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top, p = G.p(y), t = G.t(x);
    for (var i = NL.notes.length - 1; i >= 0; i--) {
      var n = NL.notes[i];
      if (n[2] === p && t >= n[0] && t <= n[1] + 3 / G.w * G.span) return { i: i, edge: G.x(n[1]) - G.x(n[0]) > 12 && G.x(n[1]) - x < 6, x: x, y: y, t: t, p: p };   // a short note moves; a long one's last 6 px lengthen it
    }
    return { i: -1, x: x, y: y, t: t, p: p };
  }
  function onDown(e) {
    if (e.button !== 0 || !e.target.classList.contains("nl-roll") || NL.rec) return;
    var G = geo();
    if (!G) return;
    e.preventDefault(); G.c.focus();
    var h = hit(G, e);
    if (h.i < 0) {                                    // a new note: from the click, as long as it is dragged (a beat at least)
      var t0 = snap(h.t), n = [t0, r3(t0 + Math.max(0.1, stepOf())), h.p, 90];
      NL.notes = sorted(NL.notes.concat([n])); NL.sel = NL.notes.indexOf(n);
      NL.drag = { kind: "new", i: NL.sel, before: NL.notes.filter(function (x) { return x !== n; }), t0: t0 };
    } else {
      NL.sel = h.i;
      NL.drag = { kind: h.edge ? "edge" : "move", i: h.i, before: NL.notes.map(function (x) { return x.slice(); }), x0: h.x, t: h.t, p: h.p, n: NL.notes[h.i].slice() };
    }
    draw();
    try { G.c.setPointerCapture(e.pointerId); } catch (x) { /* a pointer the browser no longer holds: the moves still come to the roll */ }
    G.c.onpointermove = onMove; G.c.onpointerup = onUp;
  }
  function onMove(e) {
    var d = NL.drag, G = geo();
    if (!d || !G) return;
    var h = hit(G, e), n = NL.notes[d.i];
    if (!n) return;
    if (d.kind === "new") n[1] = Math.max(r3(d.t0 + 0.05), snap(Math.max(h.t, d.t0 + 0.05)));
    else if (d.kind === "edge") n[1] = Math.max(r3(n[0] + 0.05), snap(h.t));
    else {
      var dt = h.t - d.t, len = d.n[1] - d.n[0], a = Math.max(0, snap(d.n[0] + dt));
      n[0] = a; n[1] = r3(a + len); n[2] = Math.max(0, Math.min(127, d.n[2] + (h.p - d.p)));
    }
    draw();
  }
  function onUp(e) {
    var d = NL.drag, G = geo();
    NL.drag = null;
    if (G) { G.c.onpointermove = null; G.c.onpointerup = null; try { G.c.releasePointerCapture(e.pointerId); } catch (x) { /* already let go */ } }
    if (!d) return;
    var now = NL.notes.map(function (x) { return x.slice(); });
    NL.notes = d.before;
    commit(now);
  }
  function onMenu(e) {
    if (!e.target.classList.contains("nl-roll")) return;
    e.preventDefault();
    var G = geo(), h = G ? hit(G, e) : null;
    if (h && h.i >= 0) { var keep = NL.notes.filter(function (x, i) { return i !== h.i; }); NL.sel = -1; commit(keep); }
  }
  function onWheel(e) {
    if (!e.target.classList.contains("nl-roll")) return;
    var G = geo(), h = G ? hit(G, e) : null;
    if (!h || h.i < 0) return;
    e.preventDefault();
    if (!NL.wheel) NL.wheel = NL.notes.map(function (x) { return x.slice(); });
    var n = NL.notes[h.i];
    n[3] = Math.max(1, Math.min(127, n[3] + (e.deltaY < 0 ? 6 : -6)));
    NL.sel = h.i; draw(); sayIt(tr("Velocity {0}").replace("{0}", n[3]));
    clearTimeout(NL.wheelT);
    NL.wheelT = setTimeout(function () { var before = NL.wheel, now = NL.notes.map(function (x) { return x.slice(); }); NL.wheel = null; NL.notes = before; commit(now); }, 600);
  }
  function onKey(e) {
    var k = e.key, inside = NL.box && (NL.box.contains(e.target) || NL.box.matches(":hover"));
    if (!inside || /^(INPUT|SELECT|TEXTAREA)$/.test(e.target.tagName || "")) return;
    if ((e.ctrlKey || e.metaKey) && /^z$/i.test(k)) { e.preventDefault(); e.stopImmediatePropagation(); if (e.shiftKey) redo(); else undo(); return; }
    if ((k === "Delete" || k === "Backspace") && NL.sel >= 0 && e.target.classList.contains("nl-roll")) {
      e.preventDefault(); e.stopImmediatePropagation();
      var i = NL.sel; NL.sel = -1; commit(NL.notes.filter(function (x, j) { return j !== i; }));
    }
  }
  function onChange(e) { if (e.target.dataset.nl === "q") NL.q = e.target.value; }
  function onClick(e) {
    var t = e.target.closest && e.target.closest("button");
    if (!t) return;
    if (t.dataset.nl === "close") { close(); return; }
    if (t.dataset.nl === "undo") { undo(); return; }
    if (t.dataset.nl === "redo") { redo(); return; }
    if (t.dataset.nl === "rec") { if (NL.rec) recStop(); else recStart(); return; }
    if (t.dataset.nl === "from") { fromMenu(t); return; }
    if (t.dataset.nlInst) {
      var c = (NL.chips || []).filter(function (x) { return x.id === t.dataset.nlInst; })[0];
      if (!c || !c.ok || (NL.inst && NL.inst.id === c.id) || NL.busy) return;
      NL.undo.push({ notes: NL.notes, path: NL.path }); NL.redo = [];
      send({ notes: NL.notes, instrument: c, label: c.label });
    }
  }
  function fromRows(cb) {                             // the sources a lane's notes may come from: the score's two voices, each stem's MuScriptor notes
    var g = M().grid.data(), out = [];
    if (g && g.notes) [["Vocal", "Score · the voice"], ["Ins", "Score · the instrument"]].forEach(function (v) { if ((g.notes[v[0]] || []).length) out.push({ label: tr(v[1]), notes: g.notes[v[0]], src: "score:" + v[0] }); });
    var ms = function (d) {
      Object.keys((d && d.notes && d.notes.muscriptor) || {}).forEach(function (s) { out.push({ label: "MuScriptor · " + s, notes: d.notes.muscriptor[s], src: "muscriptor:" + s, set: ((d.sets || []).filter(function (x) { return x.stem === s; }).pop() || {}).id }); });
      cb(out);
    };
    if (NL.ms && NL.ms.name === take()) ms(NL.ms.d);
    else getJson("/lab/daw/notes?name=" + encodeURIComponent(take())).then(function (d) { NL.ms = { name: take(), d: d }; ms(d); }, function () { cb(out); });
  }
  function fromMenu(btn) {
    var r = btn.getBoundingClientRect();
    fromRows(function (rows) {
      window.HeresyMenu.open(r.left, r.bottom + 2, rows.length ? rows.map(function (s) {
        return { label: s.label, raw: true, action: function () { commit(s.notes.map(function (x) { return [x[0], x[1], x[2], x[3] || 90]; }), { span: null }); } };
      }) : [{ label: "No score notes and no MuScriptor transcription for this take", muted: true }]);
    });
  }

  // ---- the Oxygen 61 (any MIDI keyboard) through Web MIDI, against the transport; nothing sounds under the fingers
  function now() { return NL.clock ? NL.clock() : K().pos(); }
  function recMsg(ev) {
    var R = NL.rec, d = ev.data;
    if (!R || !d || d.length < 3) return;
    var st = d[0] & 0xf0, t = now();
    if (st === 0x90 && d[2] > 0) R.held[d[1]] = { t: t, v: d[2] };
    else if ((st === 0x80 || st === 0x90) && R.held[d[1]]) {
      var h = R.held[d[1]];
      delete R.held[d[1]];
      R.got.push([r3(h.t), r3(Math.max(t, h.t + 0.05)), d[1], h.v]);
      draw();
    }
  }
  function recAttach(acc) {
    var names0 = [];
    acc.inputs.forEach(function (inp) { if (NL.rec.inputs.indexOf(inp) < 0) { inp.addEventListener("midimessage", recMsg); NL.rec.inputs.push(inp); } names0.push(inp.name || "MIDI"); });
    return names0;
  }
  function recStart() {
    if (NL.busy) return;
    if (!navigator.requestMIDIAccess) { sayIt(tr("Web MIDI is not in this browser: Chrome has it"), true); return; }
    navigator.requestMIDIAccess().then(function (acc) {
      if (!NL.box) return;
      NL.rec = { acc: acc, held: {}, got: [], inputs: [] };
      var ins = recAttach(acc);
      acc.onstatechange = function () { if (NL.rec) recAttach(acc); };
      if (!ins.length) { NL.rec = null; sayIt(tr("No MIDI keyboard is plugged in"), true); paint(); return; }
      paint();
      sayIt(tr("Recording from {0}: play along; Record again stops").replace("{0}", ins.join(", ")));
      if (!K().S.playing) { NL.rec.started = true; K().play(K().pos()); }   // against the transport: the song from the playhead
    }, function (e) { sayIt(tr("MIDI was not allowed: {0}").replace("{0}", e.message || String(e)), true); });
  }
  function recStop(quiet) {
    var R = NL.rec;
    if (!R) return;
    NL.rec = null;
    R.inputs.forEach(function (inp) { inp.removeEventListener("midimessage", recMsg); });
    if (R.acc) R.acc.onstatechange = null;
    var t = now();
    Object.keys(R.held).forEach(function (p) { var h = R.held[p]; R.got.push([r3(h.t), r3(Math.max(t, h.t + 0.05)), +p, h.v]); });
    if (R.started || K().S.playing) K().stop();
    paint();
    if (quiet || !R.got.length) { if (!quiet) sayIt(tr("Nothing was played")); return; }
    var laid = R.got.map(function (n) { var a = snap(n[0]), len = Math.max(0.05, n[1] - n[0]); return [a, r3(NL.q === "off" ? a + len : Math.max(a + 0.05, snap(a + len))), n[2], n[3]]; });
    commit(NL.notes.concat(laid));
  }

  // ---- a new note lane
  function create() {
    if (!on() || !K() || !take() || !set()) return;
    var old = document.getElementById("nlNew");
    if (old) old.remove();
    var back = document.createElement("div");
    back.className = "mxl-back"; back.id = "nlNew";
    back.innerHTML = '<div class="mxl-box nl-new" role="dialog" aria-modal="true" aria-label="' + esc(tr("New note lane")) + '"><div class="mxl-head"><b class="mxl-title">' + esc(tr("New note lane")) + "</b>" +
      '<button type="button" class="btn ghost small mxl-x" data-nn="close" aria-label="' + esc(tr("Close")) + '">×</button></div>' +
      '<div class="nl-new-body"><label class="field"><span class="label">' + esc(tr("Name")) + '</span><input type="text" class="nn-title" maxlength="60" value="" placeholder="' + esc(tr("Piano")) + '" /></label>' +
      '<label class="field"><span class="label">' + esc(tr("Notes from")) + '</span><select class="nn-src"><option value="notes">' + esc(tr("nothing yet: draw them or play them on a MIDI keyboard")) + "</option></select></label>" +
      '<div class="field"><span class="label">' + esc(tr("Instrument")) + '</span><div class="nl-chips nn-chips">' + (window.HeresyWait ? window.HeresyWait.panel(tr("Reading the instruments…")) : "…") + "</div></div>" +
      '<p class="row-hint">' + esc(tr("Not a synth under the fingers: the lane renders on Forge and you hear it once its piece is made. SFZ banks do not play on Windows yet (no sfizz_render in its package); Pianoteq renders offline everywhere, its preview needs a silent output only Linux has")) + "</p>" +
      '<div class="mxl-acts"><button type="button" class="btn primary small" data-nn="make" disabled>' + esc(tr("Make the lane")) + '</button><span class="nn-say row-hint" role="status"></span></div></div></div>';
    document.body.appendChild(back);
    RuachEsc.on(back, function () { back.remove(); });
    var pick = null, srcs = {};
    var say = function (t, bad) { var el = back.querySelector(".nn-say"); if (el) { el.textContent = t; el.classList.toggle("is-bad", !!bad); } };
    chips().then(function (list) {
      back.querySelector(".nn-chips").innerHTML = list.map(function (c) {
        return '<button type="button" class="mx-ms nl-chip" data-nn-inst="' + esc(c.id) + '"' + (c.ok ? "" : " disabled") + ' translate="no" data-tip="' + esc(c.ok ? c.licence || "" : c.why) + '">' + esc(c.label) + "</button>";
      }).join("");
    }, function (e) { say(tr("The instruments did not load: {0}").replace("{0}", e.message), true); });
    fromRows(function (rows) {
      var sel = back.querySelector(".nn-src"), html = "";
      rows.forEach(function (r) { var v = r.src.indexOf("muscriptor:") === 0 && r.set ? "muscriptor:" + r.set : r.src; srcs[v] = r; html += '<option value="' + esc(v) + '" translate="no">' + esc(r.label) + "</option>"; });
      sel.insertAdjacentHTML("beforeend", html + '<option value="rec">' + esc(tr("Oxygen 61 · played now (Record)")) + "</option>");
    });
    back.addEventListener("mousedown", function (e) { if (e.target === back) back.remove(); });
    back.addEventListener("click", function (e) {
      var b = e.target.closest && e.target.closest("button");
      if (!b) return;
      if (b.dataset.nn === "close") { back.remove(); return; }
      if (b.dataset.nnInst) {
        pick = (NL.chips || []).filter(function (c) { return c.id === b.dataset.nnInst; })[0] || null;
        Array.prototype.forEach.call(back.querySelectorAll("[data-nn-inst]"), function (x) { x.classList.toggle("is-on", x === b); x.setAttribute("aria-pressed", x === b); });
        back.querySelector('[data-nn="make"]').disabled = !pick;
        if (!back.querySelector(".nn-title").value) back.querySelector(".nn-title").placeholder = pick.label.split(" · ").pop();
        return;
      }
      if (b.dataset.nn === "make" && pick) {
        var src = back.querySelector(".nn-src").value, title = back.querySelector(".nn-title").value || back.querySelector(".nn-title").placeholder, rec = src === "rec";
        b.disabled = true; say(tr("Rendering the lane…"));
        post("/lab/daw/notelane", { name: take(), set: set(), title: title, instrument: pick, source: rec ? "notes" : src, notes: [] })
          .then(function (r) {
            say(r.said);
            return K().reread().then(function () { back.remove(); open(r.track); if (rec) setTimeout(recStart, 300); });
          }, function (e) { b.disabled = false; say(tr("The lane was not made: {0}").replace("{0}", e.message), true); });
      }
    });
  }

  window.HeresyNoteLane = { open: open, close: close, create: create, touched: touched, state: function () {
    return { lane: NL.lane, path: NL.path, notes: NL.notes.map(function (n) { return n.slice(); }), inst: NL.inst && NL.inst.id, busy: NL.busy, undo: NL.undo.length, redo: NL.redo.length,
             rec: !!NL.rec, got: NL.rec ? NL.rec.got.length : 0, said: NL.said, q: NL.q };
  }, quantise: function (q) { NL.q = q; }, clock: function (f) { NL.clock = f || null; },
    at: function (t, p) { var G = geo(); if (!G) return null; var r = G.c.getBoundingClientRect(); return { x: r.left + G.x(t), y: r.top + G.y(p) + G.rh / 2 }; } };   // for the checks
})();
