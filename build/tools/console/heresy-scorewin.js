// HERESY 3490 (Viktor 23.12.2026: «Имплементируем дописывание и переписывание партитуры LLM моделью»): the window of the score written by words. It opens
// over the Musician's score (its box, its notation full screen), from the Writing Room, and on a take's or a cover's score: 1. the bars, by the mouse on
// the engraved score, by a section, by numbers or by a time; 2. what should happen there; 3. the versions, engraved beside the score as it is, what is
// new in them marked, each heard on the roll's instruments with the bars around it (HeresyRoll.hear) before one is taken. The music's side, the
// question, the checks and the asking again are heresy-scoreai.js. Nothing changes before «Choose this one»; «Put the old score back» undoes it whole.
//   HeresyScoreWin.init(hooks); .open({ from: "form" | "take" }); .state() for the checks
(function () {
  "use strict";
  var H = {}, W = null, LAST = null, X = window.HeresyScoreAI;
  function $(id) { return document.getElementById(id); }
  function tr(s) { return window.RuachI18n && window.RuachI18n.t ? window.RuachI18n.t(s) : s; }
  function say(t, a) { return X.fill(tr(t), (a || []).map(function (x) { return typeof x === "string" ? tr(x) : x; })); }
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  function ico(n) { return window.HeresyIcons ? window.HeresyIcons.ui(n) : ""; }
  function clock(t) { t = Math.max(0, Math.round(t)); return Math.floor(t / 60) + ":" + (t % 60 < 10 ? "0" : "") + t % 60; }
  function range(a, b) { return a === b ? String(a + 1) : a + 1 + "\u2013" + (b + 1); }

  var ACTS = [["rewrite", "Write these bars anew"], ["insert", "Insert bars"], ["chords", "New chords"]];
  var PLACES = [["after", "After the chosen bars"], ["before", "Before the chosen bars"], ["start", "At the start of the song"], ["end", "At the end of the song"]];
  var WHO = [["ins", "The instruments only"], ["both", "The voice and the instruments"], ["vocal", "The voice only"]];
  var WHO_INS = [["ins", "The voice rests there"], ["both", "The voice sings there too"]];

  var CSS = [
    ".hd-back.sw-back { bottom: var(--playbar-h, 60px); z-index: 110; }",
    ".hd-box.sw-box { width: min(1240px, 100%); max-height: 100%; overflow: auto; gap: 12px; text-align: start; }",
    ".sw-head { display: flex; align-items: center; gap: 10px; }",
    ".sw-head .hd-title { flex: 1; min-width: 0; }",
    ".sw-step { display: flex; flex-direction: column; gap: 8px; }",
    ".sw-cap { display: flex; align-items: baseline; flex-wrap: wrap; gap: 4px 10px; margin: 0; font: 600 calc(13.5px + var(--fs, 0pt))/1.4 var(--sans); color: var(--ink); }",
    ".sw-cap b { color: var(--amber); } .sw-cap .dim { font-weight: 400; }",
    ".sw-box #swAct { grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); }",
    ".sw-row { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }",
    ".sw-row .field { margin: 0; } .sw-row label { display: inline-flex; align-items: center; gap: 6px; color: var(--muted); font-size: calc(12.5px + var(--fs, 0pt)); }",
    ".sw-row input[type=number] { width: 72px; } .sw-row input.sw-time { width: 78px; } .sw-row select { width: auto; max-width: 100%; font-size: calc(12.5px + var(--fs, 0pt)); }",
    ".sw-paper { position: relative; background: #fff; color: #111; border-radius: var(--r-md); box-shadow: inset 0 0 0 1px #e4e4e4; overflow: auto; direction: ltr; }",
    ".sw-paper svg { display: block; } .sw-paper svg text, .sw-paper svg path { fill: #111; }",
    ".sw-whole { max-height: min(330px, 38vh); touch-action: pan-y; cursor: crosshair; user-select: none; }",
    ".sw-sheet { min-width: 640px; } .sw-card .sw-sheet { min-width: 420px; }",
    ".sw-paper rect.sw-sel { fill: #e8a33d; opacity: .24; } .sw-paper rect.sw-new { fill: #3f9b8c; opacity: .14; } .sw-paper rect.sw-now { fill: #3f9b8c; opacity: .3; }",
    ".sw-paper svg .sw-ink path, .sw-paper svg path.sw-ink, .sw-paper svg text.sw-ink, .sw-paper svg .sw-ink text { fill: #b3400f; }",
    ".sw-paper rect.sw-seam { fill: #b3400f; opacity: .7; }",
    ".sw-text { min-height: 66px; resize: vertical; width: 100%; }",
    ".sw-cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(460px, 100%), 1fr)); gap: 12px; align-items: start; }",
    ".sw-cards.is-two .sw-card:first-child { grid-column: 1 / -1; } .sw-cards.is-two .sw-card:first-child .sw-paper { max-width: 640px; }",
    ".sw-card { display: flex; flex-direction: column; gap: 8px; padding: 10px; border: 1px solid var(--line-a); border-radius: var(--r-lg); background: var(--field); min-width: 0; }",
    ".sw-card.is-ok { border-color: var(--patina-dim, var(--line-strong-a)); } .sw-card.is-bad { border-color: var(--bad); }",
    ".sw-card-head { display: flex; align-items: center; flex-wrap: wrap; gap: 8px; } .sw-card-head strong { flex: 1; min-width: 0; font-size: calc(13px + var(--fs, 0pt)); }",
    ".sw-card-head .btn { display: inline-flex; align-items: center; gap: 6px; }",
    ".sw-note { margin: 0; color: var(--muted); font-size: calc(12px + var(--fs, 0pt)); line-height: 1.45; } .sw-note.is-bad { color: var(--bad); } .sw-note.is-good { color: var(--good); }",
    ".sw-host { margin: 0; color: var(--muted); font-size: calc(12px + var(--fs, 0pt)); line-height: 1.5; }",
    ".sw-host[data-s=cloud] { color: var(--ink); }",
    ".sw-step[hidden], .sw-row[hidden], .sw-row [hidden], .sw-box [hidden] { display: none !important; }",
    "@media (max-width: 700px) { .hd-back.sw-back { padding: 0; } .hd-box.sw-box { padding: 12px; border-radius: 0; min-height: 100%; } .sw-whole { max-height: 44vh; } }"
  ].join("\n");

  // ---------------------------------------------------------------- the paper
  // the small score engraved, each bar a measure: its geometry kept as boxes (in the svg's units), so a bar is found under the pointer and lit
  function engrave(host, S, a, b, wide) {
    var ex = X.excerpt(S, a, b, wide), sheet = document.createElement("div");
    host.textContent = "";
    sheet.className = "sw-sheet"; host.appendChild(sheet);
    if (!window.ABCJS) { sheet.textContent = ex.abc; return null; }
    window.ABCJS.renderAbc(sheet, ex.abc, { responsive: "resize", add_classes: true, staffwidth: wide > 4 ? 1050 : b - a > 3 ? 760 : 620, paddingtop: 2, paddingbottom: 6, foregroundColor: "#111111" });
    if (window.HeresyAbc.dress) window.HeresyAbc.dress(sheet);
    var svg = sheet.querySelector("svg"), P = { host: host, svg: svg, a: a, b: b, rows: ex.rows, box: {} };
    if (!svg) return null;
    ex.rows.forEach(function (row, k) {
      var staffs = Array.prototype.map.call(svg.querySelectorAll(".abcjs-staff.abcjs-l" + k), function (e) { return e.getBBox(); });
      if (!staffs.length) return;
      var top = Math.min.apply(null, staffs.map(function (r) { return r.y; })) - 16, end = Math.max.apply(null, staffs.map(function (r) { return r.y + r.height; })) + 12, x = staffs[0].x, right = x + staffs[0].width;
      for (var n = row[0]; n <= row[1]; n++) {
        var bar = svg.querySelector(".abcjs-bar.abcjs-l" + k + ".abcjs-m" + (n - row[0]) + ".abcjs-v0"), x2 = n === row[1] || !bar ? right : bar.getBBox().x + bar.getBBox().width;
        P.box[n] = { x: x, y: top, w: Math.max(4, x2 - x), h: end - top, k: k };
        x = x2;
      }
    });
    return P;
  }
  function boxes(P, cls, a, b) {                       // the bars a…b tinted; a cls stands once
    if (!P) return;
    Array.prototype.forEach.call(P.svg.querySelectorAll("rect." + cls), function (r) { r.remove(); });
    for (var n = Math.max(a, P.a); n <= Math.min(b, P.b); n++) {
      var q = P.box[n];
      if (!q) continue;
      var r = document.createElementNS("http://www.w3.org/2000/svg", "rect");
      r.setAttribute("class", cls); r.setAttribute("x", q.x); r.setAttribute("y", q.y); r.setAttribute("width", q.w); r.setAttribute("height", q.h);
      P.svg.insertBefore(r, P.svg.firstChild);
    }
  }
  function seam(P, bar) {                              // where the new bars would go in: a line before the bar
    if (!P) return;
    Array.prototype.forEach.call(P.svg.querySelectorAll("rect.sw-seam"), function (r) { r.remove(); });
    var q = P.box[bar], x = q ? q.x : 0;
    if (!q) { q = P.box[bar - 1]; if (!q) return; x = q.x + q.w; }
    var r = document.createElementNS("http://www.w3.org/2000/svg", "rect");
    r.setAttribute("class", "sw-seam"); r.setAttribute("x", x - 2); r.setAttribute("y", q.y); r.setAttribute("width", 4); r.setAttribute("height", q.h);
    P.svg.appendChild(r);
  }
  function ink(P, first, marks) {                      // the written notes and chords that are new, in their own ink
    if (!P) return;
    marks.forEach(function (m, i) {
      var q = P.box[first + i];
      if (!q) return;
      var row = P.rows[q.k], at = ".abcjs-l" + q.k + ".abcjs-m" + (first + i - row[0]);
      ["Vocal", "Ins"].forEach(function (v, vi) {
        Array.prototype.forEach.call(P.svg.querySelectorAll(".abcjs-note" + at + ".abcjs-v" + vi), function (e, k) { if (m[v][k]) e.classList.add("sw-ink"); });
      });
      Array.prototype.forEach.call(P.svg.querySelectorAll(".abcjs-chord" + at), function (e, k) { if (m.chords[k]) e.classList.add("sw-ink"); });
    });
  }
  function barUnder(P, e) {
    var pt = P.svg.createSVGPoint(), best = null, d0 = Infinity;
    pt.x = e.clientX; pt.y = e.clientY;
    var p = pt.matrixTransform(P.svg.getScreenCTM().inverse());
    Object.keys(P.box).forEach(function (n) {
      var q = P.box[n], dx = Math.max(q.x - p.x, 0, p.x - q.x - q.w), dy = Math.max(q.y - p.y, 0, p.y - q.y - q.h), d = dx + dy * 4;
      if (d < d0) { d0 = d; best = +n; }
    });
    return best;
  }

  // ---------------------------------------------------------------- the window
  function source(o) {
    if (o.from === "take") return Promise.resolve(H.take()).then(function (t) { if (!t || !t.abc) throw new Error(tr("This take has no score to change")); return Object.assign({ from: "take" }, t); });
    var f = H.form();
    return Promise.resolve({ from: "form", abc: f.abc, style: f.style, lyrics: f.lyrics, title: f.title, sel: o.sel === undefined ? f.sel : o.sel });
  }
  function open(o) {
    if (W) close();
    return source(o || {}).then(function (src) {
      var S;
      try { S = X.song(src.abc); } catch (e) { H.toast(e.t ? say(e.t, e.a) : e.message, "bad"); return false; }
      W = { src: src, S: S, first: 0, last: Math.min(3, S.bars.length - 1), act: "rewrite", place: "after", who: "ins", n: 4, name: null, versions: 2, cards: [], busy: false, chip: "" };
      build();
      var at = src.sel ? X.barsAt(S, src.sel[0], src.sel[1]) : null, sec = S.sections[1] || S.sections[0];
      if (at) pick(at[0], Math.min(at[1], at[0] + 15)); else pick(sec.first, Math.min(sec.last, sec.first + 3));
      host();
      return true;
    }, function (e) { H.toast(e.message, "bad"); return false; });
  }
  function whole() { W.whole = engrave($("swWhole"), W.S, 0, W.S.bars.length - 1, window.innerWidth > 900 ? 8 : 4); }   // the song over the window: eight bars a line where it is wide
  function options(list, on) { return list.map(function (x) { return '<option value="' + esc(x[0]) + '"' + (x[0] === on ? " selected" : "") + ">" + esc(tr(x[1])) + "</option>"; }).join(""); }
  function build() {
    if (!$("swCss")) { var st = document.createElement("style"); st.id = "swCss"; st.textContent = CSS; document.head.appendChild(st); }
    var S = W.S, back = document.createElement("div");
    back.className = "hd-back sw-back"; back.id = "swBack";
    back.innerHTML = '<div class="hd-box sw-box" role="dialog" aria-modal="true" aria-label="' + esc(tr("Change the score by words")) + '">' +
      '<div class="sw-head"><div class="hd-title">' + esc(tr("Change the score by words")) + '</div><button type="button" class="btn ghost small icon-btn" id="swClose" aria-label="' + esc(tr("Close")) + '" data-tip="' + esc(tr("Close (Esc)")) + '">' + ico("x") + "</button></div>" +
      '<p class="sw-note" id="swFrom" hidden></p><p class="sw-note" id="swMended" hidden></p>' +
      '<section class="sw-step"><h3 class="sw-cap"><b>1</b> ' + esc(tr("Where")) + ' <span class="dim" id="swWhere"></span></h3>' +
        '<div class="sw-row" id="swSecs">' + S.sections.map(function (s, i) { return '<button type="button" class="chip" data-sw-sec="' + i + '" translate="no">' + esc(s.name || "\u2026") + ' <span class="dim">' + range(s.first, s.last) + "</span></button>"; }).join("") + "</div>" +
        '<div class="sw-row"><label><span>' + esc(tr("The bars")) + '</span> <input type="number" id="swA" min="1" max="' + S.bars.length + '" step="1" /></label><label><span>\u2013</span> <input type="number" id="swB" aria-label="' + esc(tr("The last bar")) + '" min="1" max="' + S.bars.length + '" step="1" /></label>' +
          '<label data-tip="' + esc(S.free ? tr("This score is in free tempo: it has no clock, so choose by bars") : tr("A moment of the song (m:ss): the bar that sounds then, by the score's own tempo")) + '"><span>' + esc(tr("or the bar at")) + '</span> <input type="text" class="sw-time mono" id="swT" placeholder="3:20" inputmode="numeric" autocomplete="off"' + (S.free ? " disabled" : "") + ' /></label>' +
          '<span class="sw-note">' + esc(tr("or drag over the bars with the mouse")) + "</span></div>" +
        '<div class="sw-paper sw-whole" id="swWhole" translate="no"></div></section>' +
      '<section class="sw-step"><h3 class="sw-cap"><b>2</b> ' + esc(tr("What should happen there")) + "</h3>" +
        '<div class="src-switch" id="swAct" role="radiogroup" aria-label="' + esc(tr("What to do")) + '">' + ACTS.map(function (x) { return '<button type="button" role="radio" data-sw-act="' + x[0] + '" aria-checked="false">' + esc(tr(x[1])) + "</button>"; }).join("") + "</div>" +
        '<div class="sw-row" id="swInsert" hidden><label><span>' + esc(tr("How many bars")) + '</span> <input type="number" id="swN" min="1" max="' + X.MAX.insert + '" step="1" /></label><select id="swPlace" aria-label="' + esc(tr("Where the new bars go")) + '">' + options(PLACES, "after") + "</select>" +
          '<label data-tip="' + esc(tr("The new bars as a section of their own in the score, or as a part of the section they stand in")) + '"><span>' + esc(tr("Section name")) + '</span> <select id="swName"><option value="">' + esc(tr("none of its own")) + "</option>" + X.PARTS.map(function (p) { return '<option value="' + p + '" translate="no">' + p + "</option>"; }).join("") + "</select></label></div>" +
        '<div class="sw-row" id="swWhoRow"><label><span id="swWhoSay">' + esc(tr("May change")) + '</span> <select id="swWho"></select></label></div>' +
        '<div class="assist-chips" id="swChips">' + X.CHIPS.map(function (c) { return '<button type="button" class="chip" data-sw-chip="' + c.id + '">' + esc(tr(c.label)) + "</button>"; }).join("") + "</div>" +
        '<textarea id="swText" class="sw-text" rows="3" dir="auto" aria-label="' + esc(tr("What should happen there")) + '" placeholder="' + esc(tr("In your own words, in any language: a piano break that hesitates, runs up and lands on a long note…")) + '"></textarea>' +
        '<p class="sw-note" id="swHint" hidden></p>' +
        '<div class="sw-row"><label><span>' + esc(tr("Versions")) + '</span> <select id="swV"><option>1</option><option selected>2</option><option>3</option></select></label>' +
          '<button type="button" class="btn primary" id="swGo">' + ico("wand-sparkles") + " <span>" + esc(tr("Write it")) + '</span></button><button type="button" class="btn ghost" id="swStop" hidden>' + esc(tr("Stop")) + "</button></div>" +
        '<p class="sw-host" id="swHost" aria-live="polite"></p></section>' +
      '<section class="sw-step" id="swOut" hidden><h3 class="sw-cap"><b>3</b> ' + esc(tr("Listen and choose")) + ' <span class="dim">' + esc(tr("what is new is in red ink; nothing changes before you choose one")) + '</span></h3><div class="sw-cards" id="swCards"></div></section>' +
      '<section class="sw-step" id="swDone" hidden></section></div>';
    document.body.appendChild(back);
    W.back = back;
    requestAnimationFrame(function () { back.classList.add("is-on"); });
    if (W.src.from === "take") { $("swFrom").hidden = false; $("swFrom").textContent = say("The score of {0}. The take keeps its sound: the changed score goes into the Musician's form.", ["\u201c" + (W.src.title || "") + "\u201d"]); }
    if (S.mended) { $("swMended").hidden = false; $("swMended").textContent = say("{0} bars of this score are off their metre, as the song model wrote them: they are read evened here and stay as they were.", [S.mended]); }
    whole();
    back.addEventListener("click", clicked);
    back.addEventListener("change", changed);
    $("swText").addEventListener("input", function () { W.typed = true; });
    $("swT").addEventListener("keydown", function (e) { if (e.key === "Enter") { e.preventDefault(); toTime(); } });
    $("swText").addEventListener("keydown", function (e) { if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) { e.preventDefault(); if (!$("swGo").disabled) go(); } });
    RuachEsc.on(back, function () { if (window.HeresyRoll.hearing()) return window.HeresyRoll.hearStop(); close(); }, { asks: function (typed) { return typed && !window.HeresyRoll.hearing(); } });   // 3570: Esc while it plays stops the music, no more
    drag($("swWhole"));
    act("rewrite");
    if (window.HeresyChoices) window.HeresyChoices.within(back);
    if (window.RuachI18n && window.RuachI18n.apply) { try { window.RuachI18n.apply(back); } catch (e) { /* its observer does it */ } }
  }
  function close() {
    if (!W) return;
    if (W.stopper) W.stopper.abort();
    window.HeresyRoll.hearStop();
    var b = W.back;
    W = null;
    b.classList.add("is-leaving");
    setTimeout(function () { b.remove(); }, 160);
  }
  function drag(host) {
    var from = null;
    host.addEventListener("pointerdown", function (e) {
      if (e.button !== 0 || !W.whole || W.busy || (e.pointerType === "touch" && !e.isPrimary)) return;
      var b = barUnder(W.whole, e);
      if (b === null) return;
      if (e.shiftKey) return pick(Math.min(W.first, b), Math.max(W.last, b), true);
      from = b; pick(b, b, true);
      if (e.pointerType !== "touch") { host.setPointerCapture(e.pointerId); e.preventDefault(); }
    });
    host.addEventListener("pointermove", function (e) { if (from === null) return; var b = barUnder(W.whole, e); if (b !== null) pick(Math.min(from, b), Math.max(from, b), true); });
    ["pointerup", "pointercancel"].forEach(function (n) { host.addEventListener(n, function () { from = null; }); });
  }

  // ---------------------------------------------------------------- where
  function pick(a, b, still) {
    var n = W.S.bars.length;
    a = Math.max(0, Math.min(n - 1, a)); b = Math.max(a, Math.min(n - 1, b));
    W.first = a; W.last = b;
    $("swA").value = a + 1; $("swB").value = b + 1;
    var t0 = X.seconds(W.S, a), sec = X.sectionAt(W.S, a), k = b - a + 1;
    $("swWhere").textContent = say(k === 1 ? "bar {0}" : "bars {0}", [range(a, b)]) + (W.S.free ? "" : " \u00b7 " + clock(t0) + "\u2013" + clock(X.seconds(W.S, b + 1))) + (sec && sec.name ? " \u00b7 " + sec.name : "");
    Array.prototype.forEach.call(W.back.querySelectorAll("[data-sw-sec]"), function (x) { var s = W.S.sections[+x.dataset.swSec]; x.classList.toggle("is-on", s.first <= b && s.last >= a); });
    shown(still);
  }
  function placeAt() { return W.place === "start" ? 0 : W.place === "end" ? W.S.bars.length : W.place === "before" ? W.first : W.last + 1; }
  function shown(still) {                              // the choice on the paper, and the paper at it
    var ins = W.act === "insert", P = W.whole;
    boxes(P, "sw-sel", ins ? 1 : W.first, ins ? 0 : W.last);
    if (P) Array.prototype.forEach.call(P.svg.querySelectorAll("rect.sw-seam"), function (r) { r.remove(); });
    if (ins) { boxes(P, "sw-sel", W.first, W.last); seam(P, placeAt()); }
    if (P && !still) requestAnimationFrame(function () {
      var r = W && W.whole === P && P.svg.querySelector(ins ? "rect.sw-seam" : "rect.sw-sel"), h = $("swWhole");
      Array.prototype.forEach.call(P.svg.querySelectorAll("rect.sw-sel"), function (x) { if (!ins && r && x.getBBox().y * 1e4 + x.getBBox().x < r.getBBox().y * 1e4 + r.getBBox().x) r = x; });
      if (!r) return;
      var b = r.getBoundingClientRect(), c = h.getBoundingClientRect();
      h.scrollTop += b.top - c.top - 26; h.scrollLeft += b.left - c.left - 90;
    });
    hint();
  }
  function toTime() {
    var m = /^\s*(?:(\d+):)?(\d+(?:[.,]\d+)?)\s*$/.exec($("swT").value);
    if (!m) return H.toast(tr("A time is written m:ss, for example 3:20"), "bad");
    var t = (m[1] ? +m[1] * 60 : 0) + parseFloat(m[2].replace(",", ".")), total = X.seconds(W.S, W.S.bars.length), b = X.barAt(W.S, t);
    if (t > total) H.toast(say("By its tempo the score is {0} long: its last bar is taken", [clock(total)]), "warn");
    pick(b, W.act === "insert" ? b : Math.min(W.S.bars.length - 1, b + (W.last - W.first)));
  }

  // ---------------------------------------------------------------- what
  function act(a, who) {
    var same = W.act === a;
    W.act = a;
    Array.prototype.forEach.call(W.back.querySelectorAll("[data-sw-act]"), function (b) { var on = b.dataset.swAct === a; b.setAttribute("aria-checked", on ? "true" : "false"); b.classList.toggle("is-on", on); });
    $("swInsert").hidden = a !== "insert"; $("swWhoRow").hidden = a === "chords";
    $("swWhoSay").textContent = tr(a === "insert" ? "The singer" : "May change");
    var list = a === "insert" ? WHO_INS : WHO;
    W.who = who || (same ? W.who : "ins");
    if (!list.some(function (x) { return x[0] === W.who; })) W.who = "ins";
    $("swWho").innerHTML = options(list, W.who); $("swWho").value = W.who;
    $("swN").value = W.n; $("swPlace").value = W.place; name();
    if (window.HeresyChoices) window.HeresyChoices.within(W.back);
    if (W.S) shown(true);
  }
  function name() {                                    // the new part's usual name by its place, until the user names it
    var at = placeAt();
    if (W.name === null) $("swName").value = at === 0 ? "intro" : at >= W.S.bars.length ? "outro" : "interlude";
    else $("swName").value = W.name;
  }
  function chip(id) {
    var c = X.CHIPS.filter(function (x) { return x.id === id; })[0], mine = $("swText").value.trim();
    if (!c) return;
    if (c.n) W.n = c.n;
    if (c.place) { W.place = c.place; W.name = c.name; }
    act(c.act, c.who === "chords" ? "ins" : c.who);
    if (c.act === "rewrite" && W.last - W.first > 15) pick(W.first, W.first + 15);
    // the request fills the field; words of the user's own are kept in front of it
    var ready = X.CHIPS.map(function (x) { return tr(x.text); });
    $("swText").value = mine && ready.indexOf(mine) < 0 && W.typed && ready.every(function (t) { return mine.indexOf(t) < 0; }) ? mine + "\n" + tr(c.text) : tr(c.text);
    W.chip = id;
    Array.prototype.forEach.call(W.back.querySelectorAll("[data-sw-chip]"), function (b) { b.classList.toggle("is-on", b.dataset.swChip === id); });
    hint(); $("swText").focus();
  }
  function hint() {                                    // what this choice means for the song, said before the writing
    var S = W.S, el = $("swHint"), t = "", bad = false, n = W.last - W.first + 1, sung = S.bars.length && X.notesIn(S, "Vocal", W.first, W.last).length, at = placeAt();
    if (W.act === "chords" && !S.full) { t = tr("This score has no chord symbols (Melody only): chords under one part alone would leave the rest bare. Write the score in Full plan to have them"); bad = true; }
    else if (W.act === "chords" && n > X.MAX.chords) { t = say("New chords go under {0} bars at once at most: choose fewer", [X.MAX.chords]); bad = true; }
    else if (W.act === "rewrite" && n > X.MAX.rewrite) { t = say("{0} bars at once at most are written anew: choose fewer", [X.MAX.rewrite]); bad = true; }
    else if (W.act === "rewrite" && W.who !== "ins" && sung) t = tr("Words are sung in these bars: the new melody keeps about as many notes, so that they still fit. The lyrics do not change.");
    else if (W.act === "insert") {
      var border = at === 0 || at >= S.bars.length || S.sections.some(function (s) { return s.first === at; });
      t = !border && (W.name === null || W.name) ? tr("The place is inside a section: the words after it may be sung late or early. A break between two sections is safer.") : "";
    }
    if (W.chip === "rubato" && !t) t = tr("The song model knows one tempo for the whole song: a rubato here is written out in long and short notes over a steady beat. For a tempo that breathes everywhere, take the Q: line out of the score (free tempo).");
    el.hidden = !t; el.textContent = t; el.classList.toggle("is-bad", bad);
    $("swGo").disabled = bad || W.busy || !W.host || !W.host.use;
  }
  function host() {                                    // who writes, and where the bars go
    var el = $("swHost");
    el.textContent = tr("Asking which writer answers…");
    Promise.resolve(H.who()).then(function (w) {
      if (!W) return;
      W.host = w;
      el.textContent = ""; el.dataset.s = w.conn === "openrouter" ? "cloud" : "here";
      var s = document.createElement("span");
      s.textContent = !w.use ? tr("No writer answers now: tick one and check it under Engine → Writer and Artwork.")
        : w.conn === "own" ? tr("The Studio's own writer writes it on this computer; nothing leaves it. It is a small model: its bars always add up, but it often misses what was asked. New chords suit it best; for a break, a run or a second melody choose a bigger model in the Writing Room.")
        : w.conn === "openrouter" ? say("{0} on OpenRouter writes it: the chosen bars, a few bars around them and the style line are sent there over the internet. The lyrics and the title are not.", [w.use])
        : say("{0} at {1} writes it: it gets the chosen bars, a few bars around them and the style line, not the lyrics.", [w.use, w.base]);
      el.appendChild(s);
      if (w.instead) {                                 // app.js scoreWriter(): V4.1 Flash for the Writer's V4 Pro
        var slow = document.createElement("span");
        slow.textContent = " " + tr("It stands in for DeepSeek V4 Pro, the Writer's model, which thinks for minutes over a few bars. Any other model you pick in the Writing Room is used as it is.");
        el.appendChild(slow);
      }
      if (!w.use) {
        var b = document.createElement("button");
        b.type = "button"; b.className = "btn small"; b.dataset.swEngine = "1"; b.textContent = tr("Engine → Writer and Artwork");
        el.appendChild(document.createTextNode(" ")); el.appendChild(b);
      }
      hint();
    });
  }

  function clicked(e) {
    if (e.target === W.back) return;                   // a click beside it does not throw the versions away
    var b = e.target.closest("button");
    if (!b) return;
    if (b.id === "swClose") { window.HeresyRoll.hearStop(); return RuachEsc.leave(W.back); }
    if (b.dataset.swEngine) { window.HeresyRoll.hearStop(); return RuachEsc.leave(W.back).then(function (gone) { if (gone) H.engine(); }); }
    if (b.dataset.swSec !== undefined) { var s = W.S.sections[+b.dataset.swSec]; return pick(s.first, s.last); }
    if (b.dataset.swAct) { W.chip = ""; return act(b.dataset.swAct); }
    if (b.dataset.swChip) return chip(b.dataset.swChip);
    if (b.id === "swGo") return go();
    if (b.id === "swStop") { if (W.stopper) W.stopper.abort(); return; }
    if (b.dataset.swPlay !== undefined) return play(b.dataset.swPlay);
    if (b.dataset.swUse !== undefined) return use(+b.dataset.swUse);
    if (b.dataset.swDo === "undo") return undo();
    if (b.dataset.swDo === "form") { close(); return H.show(); }
    if (b.dataset.swDo === "regen") { var L = LAST; close(); return H.regen(L); }
  }
  function changed(e) {
    var t = e.target;
    if (t.id === "swA" || t.id === "swB") { var a = Math.round(+$("swA").value) - 1 || 0, b = Math.round(+$("swB").value) - 1 || 0; pick(t.id === "swA" ? a : Math.min(a, b), t.id === "swA" ? Math.max(a, b) : b); }
    else if (t.id === "swT") toTime();
    else if (t.id === "swN") { W.n = Math.max(1, Math.min(X.MAX.insert, Math.round(+t.value) || 4)); t.value = W.n; }
    else if (t.id === "swPlace") { W.place = t.value; W.name = null; name(); shown(); }
    else if (t.id === "swName") { W.name = t.value; hint(); }
    else if (t.id === "swWho") { W.who = t.value; hint(); }
  }

  // ---------------------------------------------------------------- written
  function go() {
    var J, S = W.S, me = W, n = +$("swV").value || 2;
    try { J = X.job(S, { act: W.act, first: W.first, last: W.last, n: W.n, place: W.place, name: $("swName").value, who: W.who, text: $("swText").value, style: W.src.style }); }
    catch (e) { return H.toast(e.t ? say(e.t, e.a) : e.message, "bad"); }
    window.HeresyRoll.hearStop();
    W.J = J; W.cards = []; W.busy = true; W.stopper = new AbortController();
    $("swGo").disabled = true; $("swStop").hidden = false; $("swOut").hidden = false; $("swDone").hidden = true;
    for (var i = 0; i < n; i++) W.cards.push({ i: i, state: "wait", t: 0, why: "", tries: 0 });
    paint();
    var chain = Promise.resolve(), many = W.host.many, all = W.cards.map(function (c) {
      var one = function () { return write(me, J, c); };
      if (many) return one();
      chain = chain.then(one);
      return chain;
    });
    var tick = setInterval(function () { if (W !== me) return clearInterval(tick); W.cards.forEach(function (c) { if (c.state === "run") words(c); }); }, 1000);
    $("swOut").scrollIntoView({ block: "nearest", behavior: "smooth" });
    return Promise.all(all).then(function () {
      clearInterval(tick);
      if (W !== me) return;
      W.busy = false; $("swStop").hidden = true; hint();
    });
  }
  function write(me, J, c) {
    if (me.stopper.signal.aborted) { c.state = "stopped"; if (W === me) card(c); return Promise.resolve(); }
    c.state = "run"; c.t = Date.now(); card(c);
    var S = me.S;
    return X.run(S, J, function (messages) {
      return H.ask({ messages: messages, schema: X.schema(S, J), grammar: X.grammar(S, J), temperature: c.i ? 0.9 : 0.7, max: 20000, stop: me.stopper.signal });
    }, function (k, e) { c.tries = k + 1; c.why = [e.t, e.a]; if (W === me) words(c); }).then(function (o) {
      if (o.ok) { c.state = "ok"; c.r = o.result; } else c.state = "bad";
    }, function (e) { c.state = me.stopper.signal.aborted || e.stopped ? "stopped" : "error"; c.error = e.message; }).then(function () { if (W === me) card(c); });
  }
  function words(c) {
    var el = $("swSay" + c.i), sec = Math.round((Date.now() - c.t) / 1000), t = "", bad = false;
    if (!el) return;
    if (c.state === "wait") t = tr("waits for its turn");
    else if (c.state === "run") t = (c.tries ? say("Its answer was refused, it is asked again ({0} of {1}): {2}", [c.tries, X.TRIES - 1, say(c.why[0], c.why[1])]) : tr("The model is writing…")) + " \u00b7 " + sec + " s";
    else if (c.state === "bad") { t = say("Three answers, none could be used: {0}. The score is as it was.", [say(c.why[0], c.why[1])]); bad = true; }
    else if (c.state === "error") { t = say("The model did not answer: {0}. The score is as it was.", [c.error]); bad = true; }
    else if (c.state === "stopped") t = tr("Stopped");
    else if (c.r) t = c.r.notes.map(function (x) { return say(x[0], x[1]); }).join(". ") || tr("Every bar adds up; nothing outside the chosen bars has changed.");
    el.textContent = t; el.classList.toggle("is-bad", bad);
  }
  function shell(id, title) {
    return '<article class="sw-card" id="' + id + '"><div class="sw-card-head"><strong>' + esc(title) + '</strong></div><p class="sw-note"></p><div class="sw-paper" translate="no" hidden></div></article>';
  }
  function playBtn(k) { return '<button type="button" class="btn ghost small" data-sw-play="' + k + '" data-tip="' + esc(tr("Hear it with the two bars before and after: the voice on the notes' names, the instruments and the chords on the piano")) + '">' + ico("play") + " <span>" + esc(tr("Listen")) + "</span></button>"; }
  function paint() {
    var S = W.S, J = W.J, el = $("swCards");
    el.innerHTML = shell("swCardOld", tr("As it is now")) + W.cards.map(function (c) { return shell("swCard" + c.i, say("Version {0}", [c.i + 1])); }).join("");
    var old = $("swCardOld"), a = J.act === "insert" ? J.at - 2 : J.first - 1, b = J.act === "insert" ? J.at + 1 : J.last + 1, paper = old.querySelector(".sw-paper");
    old.querySelector(".sw-card-head").insertAdjacentHTML("beforeend", playBtn("old"));
    old.querySelector(".sw-note").textContent = J.act === "insert" ? tr("The new bars go in at the red line.") : say(J.n === 1 ? "bar {0}" : "bars {0}", [range(J.first, J.last)]);
    paper.hidden = false;
    a = Math.max(0, a); b = Math.min(S.bars.length - 1, b);
    W.old = engrave(paper, S, a, b);
    if (J.act === "insert") seam(W.old, J.at); else boxes(W.old, "sw-sel", J.first, J.last);
    el.classList.toggle("is-two", W.cards.length === 2);   // the two stand side by side under the old one
    W.cards.forEach(card);
  }
  function card(c) {
    var el = $("swCard" + c.i);
    if (!el) return;
    el.classList.toggle("is-ok", c.state === "ok"); el.classList.toggle("is-bad", c.state === "bad" || c.state === "error");
    var note = el.querySelector(".sw-note");
    note.id = "swSay" + c.i;
    words(c);
    if (c.state !== "ok" || c.P) return;
    el.querySelector(".sw-card-head").insertAdjacentHTML("beforeend", playBtn(c.i) + '<button type="button" class="btn primary small" data-sw-use="' + c.i + '">' + ico("check") + " <span>" + esc(tr("Choose this one")) + "</span></button>");
    var paper = el.querySelector(".sw-paper"), S2 = c.r.song;
    paper.hidden = false;
    c.P = engrave(paper, S2, c.r.first - 1 < 0 ? 0 : c.r.first - 1, Math.min(S2.bars.length - 1, c.r.last + 1));
    boxes(c.P, "sw-new", c.r.first, c.r.last);
    ink(c.P, c.r.first, c.r.marks);
  }

  // ---------------------------------------------------------------- heard
  function play(k) {
    var on = W.playing === k, R = window.HeresyRoll, S = W.S, J = W.J, P, a, b, abc;
    R.hearStop();
    if (on) return;
    if (k === "old") { P = W.old; a = J.act === "insert" ? J.at - 2 : J.first - 2; b = J.act === "insert" ? J.at + 1 : J.last + 2; abc = S.lines.join("\n"); }
    else { var c = W.cards[+k]; P = c.P; S = c.r.song; a = c.r.first - 2; b = c.r.last + 2; abc = S.lines.join("\n"); }
    a = Math.max(0, a); b = Math.min(S.bars.length - 1, b);
    if (window.ruachOneSound) window.ruachOneSound();
    var btn = W.back.querySelector('[data-sw-play="' + k + '"]'), me = W, was = -1;
    var ok = R.hear(abc, S.bars[a].at, S.bars[b].at + S.bars[b].units, {
      at: function (u) { var n = a; while (n < b && S.bars[n + 1].at <= u) n++; if (n !== was) { was = n; boxes(P, "sw-now", n, n); } },
      end: function () { if (W !== me) return; boxes(P, "sw-now", 1, 0); W.playing = null; if (btn.isConnected) btn.innerHTML = ico("play") + " <span>" + esc(tr("Listen")) + "</span>"; }
    });
    if (!ok) return H.toast(tr("This browser plays no sound here"), "bad");
    W.playing = k;
    btn.innerHTML = ico("stop-circle") + " <span>" + esc(tr("Stop")) + "</span>";
  }

  // ---------------------------------------------------------------- taken, and taken back
  function use(i) {
    var c = W.cards[i], J = W.J, src = W.src, S = W.S, me = W;
    if (!c || !c.r) return;
    window.HeresyRoll.hearStop();
    var lyrics = X.lyricsWith(src.lyrics, S, J);
    return Promise.resolve(H.put({ abc: c.r.abc, lyrics: lyrics, from: src.from, was: src.abc })).then(function (back) {
      LAST = { abc: c.r.abc, lyrics: lyrics, back: back, take: src.take || "", scored: !!src.scored, seconds: src.seconds || 0, at: Math.max(0, X.seconds(S, c.r.first)), free: S.free };
      if (W !== me) return;
      if (W.stopper) W.stopper.abort();
      done(J, c, lyrics);
      paintUndo();
    }).catch(function (e) { H.toast(e.message, "bad"); });
  }
  function done(J, c, lyrics) {
    var el = $("swDone"), P = [], tag = J.name ? "[" + J.name.charAt(0).toUpperCase() + J.name.slice(1) + "]" : "";
    P.push(say("Version {0} is in the Musician's score.", [c.i + 1]));
    if (lyrics) P.push(say("Its place in the lyrics is marked with {0}.", [tag]));
    else if (J.act === "insert" && J.name) P.push(say("Put {0} into the lyrics yourself where the new part comes, if you want the words to wait for it.", [tag]));
    P.push(LAST.take ? tr("The song you have was sung from the old score: the change is heard only when it is sung again.") : tr("You will hear it when the song is sung: press Generate song."));
    el.innerHTML = '<h3 class="sw-cap">' + esc(tr("Done")) + '</h3><p class="sw-note is-good">' + P.map(esc).join(" ") + '</p><div class="sw-row"><button type="button" class="btn primary" data-sw-do="form">' + esc(tr("To the Musician's form")) + "</button>" +
      (LAST.take && LAST.scored && !LAST.free && LAST.at > 1 && LAST.at < LAST.seconds - 1 ? '<button type="button" class="btn ghost" data-sw-do="regen" data-tip="' + esc(tr("Regenerate from…: the take stays as it is up to this moment, and the music after it is sung anew from the changed score")) + '">' + esc(say("Keep the take up to {0} and sing on from the new score…", [clock(LAST.at)])) + "</button>" : "") +
      '<button type="button" class="btn ghost" data-sw-do="undo">' + ico("undo-2") + " <span>" + esc(tr("Put the old score back")) + "</span></button></div>";
    el.hidden = false; $("swOut").hidden = true;
    // the window goes on from the new score: another change may follow
    if (W.src.from === "form" || LAST) {
      W.src = Object.assign({}, W.src, { from: "form", abc: c.r.abc, lyrics: lyrics || W.src.lyrics });
      W.S = X.song(c.r.abc);
      whole();
      $("swSecs").innerHTML = W.S.sections.map(function (s, i) { return '<button type="button" class="chip" data-sw-sec="' + i + '" translate="no">' + esc(s.name || "\u2026") + ' <span class="dim">' + range(s.first, s.last) + "</span></button>"; }).join("");
      $("swA").max = $("swB").max = W.S.bars.length; $("swFrom").hidden = true;
      W.cards = []; W.busy = false; $("swStop").hidden = true; W.chip = "";
      Array.prototype.forEach.call(W.back.querySelectorAll("[data-sw-chip]"), function (b) { b.classList.remove("is-on"); });
      act("rewrite", "ins"); pick(c.r.first, c.r.last);
    }
    el.scrollIntoView({ block: "nearest", behavior: "smooth" });
  }
  function undo() {                                    // the score, the lyrics (and, for a take, the whole form) as they were before «Choose this one»
    var L = LAST;
    if (!L) return;
    if (H.form().abc !== L.abc) { LAST = null; paintUndo(); return H.toast(tr("The score has changed since: the old one is among the Musician's versions"), "warn"); }
    L.back();
    LAST = null; paintUndo();
    H.toast(tr("The old score is back"), "good");
    if (W) close();
  }
  function paintUndo() { var b = $("scoreWordsUndo"); if (b) b.hidden = !(LAST && H.form && H.form().abc === LAST.abc); }

  window.HeresyScoreWin = {
    init: function (hooks) { H = hooks; paintUndo(); }, open: open, close: close, undo: undo, paintUndo: paintUndo,
    state: function () { return W ? { first: W.first, last: W.last, act: W.act, who: W.who, place: W.place, n: W.n, busy: W.busy, playing: W.playing || null, host: W.host || null, bars: W.S.bars.length,
      cards: W.cards.map(function (c) { return { state: c.state, tries: c.tries, why: c.why, error: c.error, abc: c.r ? c.r.abc : "" }; }) } : null; },
    pick: function (a, b) { if (W) pick(a, b); }, last: function () { return LAST ? { abc: LAST.abc, take: LAST.take } : null; }
  };
})();
