// HERESY 3313 (Viktor 07.12.2026: «В этот режим одного трека, и с несколькими треками, если выделен только один, прикрутить полный спектр анализатор и сводку по
// гармоникам трека. У нас в одной из нод Огранщика вроде бы всё уже есть по этому заказу.»): the compare window's analyzer of one version, shown with
// Engine → Defaults → «Compare window with one take» on, when the window holds one take, or one version is picked among several. All of it is the lab's,
// as the Refiner's nodes measure it, and the page only draws: the full spectrum as it plays is the Spectrum node's spectrogram (lab/spectrum_job.py, the
// /lab/spectrum block the player's live spectrum and the wave's scope already fetch, one cache for them all), its frame at the version's own second drawn
// on a log axis from 20 Hz to the file's Nyquist with a peak held a moment, in step with the plain <audio> (no AudioContext, no analyser: HERESY 3290);
// beside it the Spectrum node's average power spectrum and its six bands (heresy-spectrum.js's own drawing); the harmonics' summary is the Artifacts
// node's measure (lab/inspect_job.py: the tones held in a third of the song or more, named as notes, the mains hum by its multiple of 50 or 60 Hz, the VAE's
// frame buzz at 25 Hz and its multiples), the held tones grouped here by the fundamental whose multiples they stand at, and marked over the live spectrum.
// HERESY 3331 (Viktor 08.12.2026 ~13:54: «сделать его закреплённым в сравнителе… Чтобы на каждом треке, который выбран и проигрывается, этот блок был
// видим»): mounted in every compare window for the version heard and mounted again as it changes (heresy-derived.js). The lab is asked only once
// ctx.rest ms have passed and ctx.mayAsk() lets it (the version heard whole in memory first, nothing while «two ears» covers the window); while
// ctx.covered() nothing is drawn and frames still on their way are let go; the cells keep their heights from the first frame, so a switch never moves
// the list under them.
(function () {
  "use strict";

  var DB_TOP = -10, DB_BOT = -110;      // the live axis, dB of the spectrogram's own scaling (scipy's stft: a full-scale sine's bin about −6 dB)
  var STEP = 2;                         // px between the curve's points
  var RISE = 0.03, FALL = 0.22;         // s: the curve up quickly and down softly, as an analyser shows it
  var HOLD_FALL = 14;                   // dB a second the held peak falls
  var BANDS = [["SUB", 20, 80], ["LOW", 80, 300], ["MID", 300, 2000], ["HI-MID", 2000, 6000], ["HIGH", 6000, 12000], ["AIR", 12000, 20000]];   // the Spectrum node's
  var BUZZ_WARN = 13, BUZZ_BAD = 15;    // the Artifacts node's thresholds (HERESY 2852)
  var NOTES = "C C# D D# E F F# G G# A A# B".split(" ");

  function tt(x) { return window.RuachI18n && window.RuachI18n.t ? window.RuachI18n.t(x) : x; }
  function esc(s) { return String(s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function clock(t) { t = Math.max(0, t || 0); var m = Math.floor(t / 60), s = Math.floor(t % 60); return m + ":" + (s < 10 ? "0" : "") + s; }
  function khz(f) { return f >= 1000 ? (Math.round(f / 100) / 10) + "k" : String(Math.round(f)); }
  function note(f) { var m = 69 + 12 * Math.log2(f / 440), r = Math.round(m); return NOTES[((r % 12) + 12) % 12] + (Math.floor(r / 12) - 1); }
  function css(el, k, d) { var v = getComputedStyle(el).getPropertyValue(k).trim(); return v || d; }
  function signed(v, k) { return (v > 0 ? "+" : v < 0 ? "−" : "") + Math.abs(v).toFixed(k == null ? 1 : k); }

  // ---- the harmonics: the Artifacts node's held tones grouped by the fundamental whose multiples they stand at
  function families(tones) {
    var list = (tones || []).slice().sort(function (a, b) { return a.hz - b.hz; }), used = {}, out = [];
    list.forEach(function (f, i) {
      if (used[i]) return;
      var fam = { f: f, kids: [{ k: 1, t: f }] };
      list.forEach(function (g, j) {
        if (j <= i || used[j]) return;
        var k = Math.round(g.hz / f.hz);
        if (k >= 2 && k <= 16 && Math.abs(g.hz / f.hz - k) < 0.02 * k) { fam.kids.push({ k: k, t: g }); used[j] = 1; }
      });
      out.push(fam);
    });
    return out;
  }
  function kindOf(t) { return t.mains ? ["bad", tt("mains {0}"), t.mains] : t.musical ? ["ok", tt("music")] : ["warn", t.hz > 12000 ? tt("high whine") : tt("suspect")]; }
  // HERESY 3332 (the verifier of 3331: in Hebrew «60.0-»): a number and its unit kept left to right inside a sentence of any direction (app.css: .cmp-ana bdi)
  function info(x) { return ' <span class="info" tabindex="-1" role="img" aria-label="' + esc(x) + '" data-tip="' + esc(x) + '"></span>'; }   // HERESY 3434
  function ltr(x) { return '<bdi dir="ltr">' + esc(x) + "</bdi>"; }
  function kindTag(kd) { return kd.length > 2 ? esc(kd[1]).replace("{0}", ltr(kd[2])) : esc(kd[1]); }
  function harmonicsHtml(r) {
    var fams = families(r.tones), fb = r.framebuzz || {}, h = "";
    h += '<div class="ana-h">' + esc(tt("Harmonics")) + info(tt("tones held in a third of the song or more, 8+ dB over their ±1/6 octave, grouped by the fundamental they are multiples of")) + "</div>";   // HERESY 3434: the words in (i)
    if (!fams.length) h += '<p class="ana-none">' + esc(tt("No held tone: nothing stands 8 dB over its neighbours in a third of the song")) + "</p>";
    else h += '<div class="ana-fams">' + fams.map(function (fm) {
      var f = fm.f, kd = kindOf(f);
      return '<div class="ana-fam"><span class="ana-f0 mono" translate="no">' + esc(String(f.note || "").split(" ")[0] || note(f.hz)) + '</span><span class="ana-hz mono">' + f.hz.toFixed(1) + " Hz</span>" +
        '<span class="ana-kids">' + fm.kids.map(function (c) {
          return '<span class="ana-kid mono" data-tip="' + esc(c.t.hz.toFixed(1) + " Hz · " + (c.t.note || "") + " · " + Math.round(c.t.share * 100) + "% · +" + c.t.above_db.toFixed(1) + " dB") + '">×' + c.k +
            '<i style="height:' + Math.max(3, Math.min(16, Math.round(c.t.above_db))) + 'px"></i></span>';
        }).join("") + '</span><span class="in-tag is-' + kd[0] + '">' + kindTag(kd) + "</span></div>";
    }).join("") + "</div>";
    if (fb.hz && fb.windows && fb.windows.length) {
      var mean = fb.hz.map(function (z, i) { var s = 0; fb.windows.forEach(function (w) { s += w.by_hz[i] || 0; }); return s / fb.windows.length; });
      var nw = fb.ctrl === 2, bw = nw ? 2 : BUZZ_WARN, bb = nw ? 4 : BUZZ_BAD, hw = nw ? 5 : BUZZ_WARN, hb = nw ? 8 : BUZZ_BAD;   // HERESY 3422: over the rhythm's control
      var lv = fb.mean_db > bb ? "bad" : fb.mean_db > bw ? "warn" : "ok";
      // HERESY 3434: every line the lab read (25…350 Hz; an older reading 25…150) full width about one zero axis, each value over its bar, the scale ± the
      // largest; the words in (i); the verdict the lab's mean of 25…150 Hz (mean_of), as before
      var top = Math.max(nw ? 4 : 16, Math.ceil(mean.reduce(function (m, x) { return Math.max(m, Math.abs(x)); }, 0))), PX = 34;
      h += '<div class="ana-h ana-h2">' + esc(tt("Frame buzz at 25 Hz and its multiples")) + info(tt(nw ? "the 4–12 kHz envelope at 25 Hz and its multiples over a control where rhythm puts the same, dB; plain music shows −2 to +2"
                       : "the 4–12 kHz envelope, dB over its neighbours; music without a buzz shows about 8, at most 12")) +
        ' <span class="in-tag is-' + lv + ' mono">' + (fb.mean_db != null ? fb.mean_db.toFixed(1) + " dB" : "—") + "</span></div>" +
        '<div class="ana-buzz"><span class="ana-bzaxis mono" aria-hidden="true"><span class="ana-bzscale"><span>+' + top + '</span><span>0</span><span>−' + top + '</span></span><em>Hz</em></span>' +
        mean.map(function (v, i) {
          var px = Math.max(2, Math.round(Math.min(1, Math.abs(v) / top) * PX)), up = v >= 0, at = "calc(50% + " + (px + 1) + "px)";
          return '<span class="ana-bz is-' + (v > hb ? "bad" : v > hw ? "warn" : "ok") + (up ? "" : " is-neg") + '" data-tip="' + fb.hz[i] + " Hz: " + signed(v) + ' dB"><span class="ana-bzbar">' +
            '<i style="height:' + px + 'px"></i><b class="mono" style="' + (up ? "bottom:" : "top:") + at + '">' + signed(v) + '</b></span><em class="mono">' + fb.hz[i] + "</em></span>";
        }).join("") + "</div>";
    }
    h += '<p class="ana-from">' + esc(tt("Measured on Forge by the Refiner's Artifacts node")) + " · " + ltr(clock(r.seconds || 0)) + (r.took ? " · " + ltr(r.took + " s") : "") + "</p>";
    return h;
  }

  // ---- the panel
  function mount(slot, ctx) {
    var H = window.HeresySpectrum, v = ctx.version, alive = true, data = null, tones = [], raf = 0, last = 0, label = v.label || "";
    var disp = null, hold = null, hover = -1;
    var bandCells = function (vals) { return BANDS.map(function (b, i) { return '<span class="ana-band"><b>' + b[0] + '</b><span class="mono">' + (vals && vals[i] != null ? vals[i].toFixed(1) : "—") + "</span></span>"; }).join(""); };
    slot.innerHTML = '<div class="ana-head"><span class="ana-title">' + esc(tt("Spectrum and harmonics")) + '</span><span class="ana-of" translate="no">' + esc(label) + '</span><span class="ana-state"></span></div>' +
      '<div class="ana-grid"><div class="ana-cell ana-live"><canvas class="ana-cv" aria-label="' + esc(tt("The full spectrum as it plays")) + '"></canvas><span class="ana-read mono" hidden></span></div>' +
      '<div class="ana-cell ana-avg"><canvas class="ana-avgcv" aria-label="' + esc(tt("Average power spectrum")) + '"></canvas><div class="ana-bands">' + bandCells(null) + '</div></div>' +   // HERESY 3331: the six cells from the start
      '<div class="ana-cell ana-harm"><div class="ana-hbody"><p class="ana-none">' + esc(tt("Forge is listening for held tones…")) + "</p></div></div></div>";
    var cv = slot.querySelector(".ana-cv"), read = slot.querySelector(".ana-read"), st = slot.querySelector(".ana-state");
    function say(x, bad) { x = x || ""; if (st.textContent !== x) st.textContent = x; st.classList.toggle("is-bad", !!bad); }   // HERESY 3331: written only when it changes (3324)

    // HERESY 3331: the lab asked once the choice has rested (ctx.rest) and the window lets it (ctx.mayAsk: the version heard whole in memory first, nothing
    // while «two ears» covers the window). The frames are asked as an ask of the analyzer's own (live): given up (HeresySpectrum.abandon) when «two ears»
    // opens or the analyzer moves on before they came, and asked again once the window is uncovered; one the live spectrum or the scope joined is theirs too
    var specAsked = false, harmAsked = false, gaveUp = 0, restUntil = performance.now() + (ctx.rest || 0), started = 0, ticker = 0;   // gaveUp: its own asks let go
    function begin() {
      if ((specAsked && harmAsked) || !alive || performance.now() < restUntil) return;
      if (ctx.mayAsk && !ctx.mayAsk()) { say(ctx.waits && ctx.waits() ? tt("Asked of Forge once this version is in memory: its sound comes first") : ""); return; }
      if (!specAsked && !data) askSpectrum();
      if (!harmAsked) askHarmonics();
    }
    // the version's frames still on their way let go (HeresySpectrum.abandon: an ask made live, never one the scope or the DAW joined). Moving on or
    // closing, the analyzer's own ask (made, or the live spectrum's it joined: that version no longer sounds here); under «two ears», whoever made it, so
    // the mode's line carries none of it (the mode paused the version, and the live spectrum asks again only once it sounds: heresy-livespec.js due())
    function giveUp(covered) {
      if (data) return;
      var mine = specAsked;
      if (mine) { specAsked = false; gaveUp++; }
      if ((mine || covered) && H && H.abandon) H.abandon(v.url);
    }

    // the Spectrum node's spectrogram, from the lab alone (never decoded here: that would need Web Audio)
    function askSpectrum() {
      specAsked = true;
      say(tt("Forge is measuring its spectrum…"));
      var ask = H && H.labData ? H.labData({ name: v.take || v.name, source: v.path || "", url: v.url, shape: "" }, function () {}, true) : Promise.reject(new Error("no spectrum module"));
      ask.then(function (d) {
        if (!alive) return;
        data = d;
        say("");
        paintAvg();
        draw(true);
      }, function (e) {
        if (!alive) return;
        if (e && e.name === "AbortError") { specAsked = false; say(""); return; }   // let go (by «two ears», or by the player's new take): asked again when free
        say(tt("The lab gave no spectrum") + (e && e.message ? ": " + e.message : ""), true);
      });
    }

    function paintAvg() {
      var ac = slot.querySelector(".ana-avgcv"), bands = slot.querySelector(".ana-bands");
      if (!data || !data.avg || !H.draw) return;
      var w = Math.max(240, ac.parentNode.clientWidth);
      H.draw.average(ac, [{ data: data, label: label, color: "#ff8c28" }], w, 116, tt("Average power spectrum (Welch, dB)"));   // HERESY 3331: 116 px (150 before), ten rows in sight under it at 1080
      bands.innerHTML = bandCells(data.bands);
    }

    // the Artifacts node's measure: kept by the lab, or measured now (a job of the lab's, 202 while it runs)
    var q = "/lab/inspect?name=" + encodeURIComponent(v.take || v.name) + (v.path ? "&source=" + encodeURIComponent(v.path) : "");
    function askHarmonics() {
      harmAsked = true;
      started = Date.now();
      ticker = setInterval(function () { if (!alive) return clearInterval(ticker); var p = slot.querySelector(".ana-hbody .ana-none.is-wait"); if (p) p.textContent = tt("Forge is listening for held tones…") + " " + Math.round((Date.now() - started) / 1000) + " s"; }, 1000);
      measure(true).then(function (r) { if (r) harm(r); }, function (e) {
        clearInterval(ticker);
        if (alive) slot.querySelector(".ana-hbody").innerHTML = '<p class="ana-none is-bad">' + esc(tt("The lab gave no measure of the harmonics")) + (e && e.message ? ": " + esc(e.message) : "") + "</p>";
      });
    }
    function harm(r) {
      clearInterval(ticker);
      if (!alive) return;
      tones = r.tones || [];
      slot.querySelector(".ana-hbody").innerHTML = harmonicsHtml(r);
      draw(true);
    }
    function measure(first, begin) {                       // first: is it kept already; begin: measured for this window; then looked at (HERESY 3573)
      return fetch(q + (first ? "&cached=1" : window.HeresyJobs.by(begin)), { priority: "low" }).then(function (r) {
        if (first && r.status === 204) { slot.querySelector(".ana-hbody").innerHTML = '<p class="ana-none is-wait">' + esc(tt("Forge is listening for held tones…")) + "</p>"; return measure(false, true); }
        return r.json().then(function (b) {
          if (r.status === 202) return later();
          if (!r.ok) throw new Error(b.error || r.status);
          return b;
        });
      });
    }
    function later() {                                   // HERESY 3331: asked again in 2 s, and not while «two ears» covers the window (not a byte on its line)
      return new Promise(function (res) { setTimeout(res, 2000); }).then(function () { return !alive ? null : ctx.covered && ctx.covered() ? later() : measure(false); });
    }

    // ---- the live spectrum: the frame at the version's own second, drawn from memory. HERESY 3313 (Viktor 07.12.2026 ~23:40: «Живой спектр с гармониками
    // лагает в реал тайме»): the whole take's frames came in one ask (the lab's block, kept by the lab, and by the page for the players too), and a frame asks
    // nothing, lays nothing out and reads no style: the canvas's size comes from a ResizeObserver, the colours are read once (and again when the theme
    // changes), the grid, the bands and their names stand drawn once on a canvas of their own, each point's bins are worked out once per size; a frame
    // draws that layer, the curve, the held peak and the tones' marks. Paused, the quarter-second watch draws only when the second has moved.
    var G = null, bg = null, cols = null, pts = null, lastT = -1, drawn = 0, curFrame = 0, curPeak = 0, perf = { n: 0, sum: 0, max: 0 };
    function colours() {
      cols = { ink: css(cv, "--ink", "#ddd"), line: css(cv, "--line", "#555"), amber: css(cv, "--amber", "#e8a33a"), sunk: css(cv, "--sunk", "#111"),
               bad: css(cv, "--bad", "#e5484d"), good: css(cv, "--good", "#46a758") };
      bg = null;
    }
    function size(w) {                   // the canvas's CSS width, from the observer: its backing store, the points and the still layer made again
      var dpr = window.devicePixelRatio || 1, W = Math.max(200, Math.round(w)), Hh = 160;   // HERESY 3331: 160 px (170 before), ten rows in sight under it at 1080
      G = { W: W, H: Hh, dpr: dpr, l: 34, r: 8, t: 16, b: 18 };
      G.pw = W - G.l - G.r; G.ph = Hh - G.t - G.b;
      cv.width = Math.round(W * dpr); cv.height = Math.round(Hh * dpr); cv.style.width = W + "px"; cv.style.height = Hh + "px";
      disp = hold = null; pts = null; bg = null; lastT = -1;
    }
    function axes() {                    // the log axis for this file's rate, and each point's bins: two around a narrow point, the loudest under a wide one
      var nyq = (data.sr || 48000) / 2, lf = Math.log(20), span = Math.log(nyq) - lf, bins = data.spec.bins, n = Math.floor(G.pw / STEP) + 1;
      G.nyq = nyq; G.lf = lf; G.span = span; G.n = n;
      G.X = function (f) { return G.l + G.pw * (Math.log(f) - lf) / span; };
      G.Y = function (db) { return G.t + G.ph * (DB_TOP - Math.max(DB_BOT, Math.min(DB_TOP, db))) / (DB_TOP - DB_BOT); };
      pts = { a: new Int32Array(n), b: new Int32Array(n), w: new Float32Array(n), wide: new Uint8Array(n), hz: new Float32Array(n) };
      for (var i = 0; i < n; i++) {
        var fa = Math.exp(lf + span * (i * STEP) / G.pw), fb = Math.exp(lf + span * Math.min(G.pw, (i + 1) * STEP) / G.pw);
        var ka = fa / nyq * (bins - 1), kb = fb / nyq * (bins - 1);
        pts.hz[i] = fa;
        if (kb - ka < 1) { var k0 = Math.floor(ka); pts.a[i] = Math.min(bins - 1, k0); pts.b[i] = Math.min(bins - 1, k0 + 1); pts.w[i] = ka - k0; }
        else { pts.wide[i] = 1; pts.a[i] = Math.floor(ka); pts.b[i] = Math.min(bins - 1, Math.ceil(kb)); }
      }
      disp = new Float32Array(n).fill(DB_BOT); hold = new Float32Array(n).fill(DB_BOT);
    }
    function still() {                   // the layer that never moves: the ground, the Spectrum node's six bands, the grid and its numbers
      bg = document.createElement("canvas"); bg.width = cv.width; bg.height = cv.height;
      var g = bg.getContext("2d"), X = G.X, Y = G.Y;
      g.setTransform(G.dpr, 0, 0, G.dpr, 0, 0);
      g.fillStyle = cols.sunk; g.fillRect(G.l, G.t, G.pw, G.ph);
      g.font = "600 9.5px 'IBM Plex Sans', sans-serif"; g.textBaseline = "top"; g.textAlign = "center";
      BANDS.forEach(function (b, j) {
        var x0 = X(Math.max(20, b[1])), x1 = X(Math.min(G.nyq, b[2]));
        if (j % 2) { g.fillStyle = cols.line; g.globalAlpha = 0.18; g.fillRect(x0, G.t, x1 - x0, G.ph); g.globalAlpha = 1; }
        g.fillStyle = cols.ink; g.globalAlpha = 0.55; g.fillText(b[0], (x0 + x1) / 2, 2); g.globalAlpha = 1;
      });
      g.strokeStyle = cols.line; g.lineWidth = 1; g.fillStyle = cols.ink; g.font = "10px 'IBM Plex Mono', monospace";
      for (var db = DB_TOP; db >= DB_BOT; db -= 20) {
        var y = Math.round(Y(db)) + 0.5;
        g.globalAlpha = 0.35; g.beginPath(); g.moveTo(G.l, y); g.lineTo(G.l + G.pw, y); g.stroke(); g.globalAlpha = 0.75;
        g.textAlign = "right"; g.textBaseline = "middle"; g.fillText(String(db), G.l - 4, y); g.globalAlpha = 1;
      }
      [50, 100, 200, 500, 1000, 2000, 5000, 10000, 20000].forEach(function (f) {
        if (f > G.nyq) return;
        var x = Math.round(X(f)) + 0.5;
        g.globalAlpha = 0.3; g.beginPath(); g.moveTo(x, G.t); g.lineTo(x, G.t + G.ph); g.stroke(); g.globalAlpha = 0.75;
        g.textAlign = "center"; g.textBaseline = "top"; g.fillText(khz(f), x, G.t + G.ph + 3); g.globalAlpha = 1;
      });
    }
    function draw(force) {
      if (!alive || !data || !data.spec || !G) return;
      if (ctx.covered && ctx.covered()) return;         // HERESY 3331: under «two ears» nothing is drawn (3320)
      var t = ctx.time ? ctx.time() : 0, playing = ctx.playing ? ctx.playing() : false;
      if (!force && !playing && t === lastT && hover < 0) return;   // paused and still: the picture already says it
      var t0 = performance.now();
      if (!cols) colours();
      if (!pts) axes();
      if (!bg) still();
      var now = t0, dt = last ? Math.min(0.25, (now - last) / 1000) : 0.016;
      last = now; lastT = t;
      var s = data.spec, bins = s.bins, db = s.db, p = Math.max(0, Math.min(s.frames - 1, t * (data.sr || 48000) / s.hop)), f0 = Math.floor(p), w = p - f0;
      var fa = f0 * bins, fb = Math.min(s.frames - 1, f0 + 1) * bins, n = G.n, up = 1 - Math.exp(-dt / RISE), down = 1 - Math.exp(-dt / FALL), top = 0;
      for (var i = 0; i < n; i++) {
        var val, k;
        if (pts.wide[i]) { val = -1e9; for (k = pts.a[i]; k <= pts.b[i]; k++) { var x = db[fa + k] + (db[fb + k] - db[fa + k]) * w; if (x > val) val = x; } }   // the loudest bin under the point
        else { var ka = pts.a[i], kb = pts.b[i], va = db[fa + ka] + (db[fb + ka] - db[fa + ka]) * w, vb = db[fa + kb] + (db[fb + kb] - db[fa + kb]) * w; val = va + (vb - va) * pts.w[i]; }
        if (!playing || force) disp[i] = val; else disp[i] += (val - disp[i]) * (val > disp[i] ? up : down);
        hold[i] = Math.max(disp[i], hold[i] - HOLD_FALL * dt);
        if (disp[i] > disp[top]) top = i;
      }
      var g = cv.getContext("2d"), Y = G.Y;
      g.setTransform(1, 0, 0, 1, 0, 0);
      g.clearRect(0, 0, cv.width, cv.height);
      g.drawImage(bg, 0, 0);
      g.setTransform(G.dpr, 0, 0, G.dpr, 0, 0);
      var path = new Path2D();
      for (var j2 = 0; j2 < n; j2++) { var px = G.l + j2 * STEP, py = Y(disp[j2]); if (j2) path.lineTo(px, py); else path.moveTo(px, py); }
      var fill = new Path2D(path); fill.lineTo(G.l + (n - 1) * STEP, G.t + G.ph); fill.lineTo(G.l, G.t + G.ph); fill.closePath();
      g.fillStyle = cols.amber; g.globalAlpha = 0.22; g.fill(fill); g.globalAlpha = 1;
      g.strokeStyle = cols.amber; g.lineWidth = 1.6; g.stroke(path); g.lineWidth = 1;
      var hp = new Path2D();
      for (var j3 = 0; j3 < n; j3++) { var hx = G.l + j3 * STEP, hy = Y(hold[j3]); if (j3) hp.lineTo(hx, hy); else hp.moveTo(hx, hy); }
      g.strokeStyle = cols.ink; g.globalAlpha = 0.45; g.stroke(hp); g.globalAlpha = 1;
      tones.forEach(function (tn) {                     // the held tones (the Artifacts node's) as marks over the curve
        if (tn.hz < 20 || tn.hz > G.nyq) return;
        var tx = G.X(tn.hz);
        g.fillStyle = tn.mains ? cols.bad : tn.musical ? cols.good : cols.amber;
        g.beginPath(); g.moveTo(tx - 4, G.t); g.lineTo(tx + 4, G.t); g.lineTo(tx, G.t + 7); g.closePath(); g.fill();
      });
      if (hover >= 0 && hover < n) {
        g.strokeStyle = cols.ink; g.globalAlpha = 0.6; g.beginPath(); g.moveTo(G.l + hover * STEP + 0.5, G.t); g.lineTo(G.l + hover * STEP + 0.5, G.t + G.ph); g.stroke(); g.globalAlpha = 1;
        read.hidden = false;
        read.textContent = khz(pts.hz[hover]) + " Hz · " + note(pts.hz[hover]) + " · " + disp[hover].toFixed(1) + " dB";
      }
      curPeak = Math.round(pts.hz[top]); curFrame = Math.round(t * (data.sr || 48000) / s.hop); drawn++;   // for the checks: kept here, not written on the canvas each frame
      var ms = performance.now() - t0;
      perf.n++; perf.sum += ms; if (ms > perf.max) perf.max = ms;
    }
    // HERESY 3331: always in the window now, it draws every other animation frame on a fast screen (60 Hz: 30 a second; the lab's frames stand 42.7 ms
    // apart), every one when frames come 25 ms apart or more (a busy machine): its cost halved where it can be, never its pace starved
    var lastLoop = 0, FRAME_MS = 25;
    function loop(now) {
      raf = 0;
      if (!alive) return;
      if (!lastLoop || !(now > 0) || now - lastLoop >= FRAME_MS) { lastLoop = now || 0; draw(false); }
      if (ctx.playing && ctx.playing() && !document.hidden && !(ctx.covered && ctx.covered())) raf = requestAnimationFrame(loop);
    }
    function wake() { if (!raf && alive) raf = requestAnimationFrame(loop); }
    var poll = setInterval(function () {                // a play, a pause or a seek seen within a quarter of a second
      if (!alive) return clearInterval(poll);
      if (ctx.covered && ctx.covered()) { giveUp(true); return; }   // HERESY 3331: «two ears» over the window: its frames let go, nothing drawn, nothing woken
      begin();                                           // HERESY 3331: the lab asked once the choice has rested and the window lets it
      if (ctx.playing && ctx.playing()) wake(); else draw(false);
    }, 250);
    var restTimer = setTimeout(begin, Math.max(0, ctx.rest || 0));
    cv.addEventListener("pointermove", function (e) { var r = cv.getBoundingClientRect(); hover = Math.round((e.clientX - r.left - 34) / STEP); if (!raf) draw(true); });
    cv.addEventListener("pointerleave", function () { hover = -1; read.hidden = true; if (!raf) draw(true); });
    size(cv.parentNode.clientWidth || 600);
    var seenW = 0, ro = typeof ResizeObserver === "function" ? new ResizeObserver(function (en) {
      var w = Math.round(en[0].contentRect.width);
      if (!alive || !w || w === seenW) return;
      seenW = w; size(w); draw(true); paintAvg();
    }) : null;
    if (ro) ro.observe(cv.parentNode);
    var onResize = function () { size(cv.parentNode.clientWidth || 600); draw(true); paintAvg(); };
    if (!ro) window.addEventListener("resize", onResize);
    var mo = new MutationObserver(function () { if (alive) { colours(); draw(true); } });   // the theme changed: its colours read again
    mo.observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme", "class", "style"] });
    return {
      stop: function () { giveUp(); alive = false; clearInterval(poll); clearInterval(ticker); clearTimeout(restTimer); if (raf) cancelAnimationFrame(raf); if (ro) ro.disconnect(); mo.disconnect(); window.removeEventListener("resize", onResize); slot.innerHTML = ""; },
      state: function () {                             // ms: a frame's drawing time; bytes: the take's frames in memory (the players' cache, shared)
        var sp = data && data.spec, by = sp ? sp.db.byteLength + (data.spec2 ? data.spec2.db.byteLength : 0) + (data.pan ? data.pan.byteLength : 0) : 0;
        return { data: !!data, frames: sp ? sp.frames : 0, tones: tones.length, frame: curFrame, peak: curPeak, drawn: drawn, running: !!raf, asked: specAsked, harmAsked: harmAsked, gaveUp: gaveUp, label: label, name: v.take || v.name, said: st.textContent,
                 ms: { n: perf.n, avg: perf.n ? Math.round(perf.sum / perf.n * 100) / 100 : 0, max: Math.round(perf.max * 100) / 100 }, bytes: by, seconds: data ? data.seconds : 0 };
      },
      redraw: function () { draw(true); paintAvg(); },
      label: function (x) {                              // HERESY 3331: Blind turned on or off: the row's name now (its letter), here and in the average's legend
        x = x || "";
        if (x === label) return;
        label = x;
        var o = slot.querySelector(".ana-of"); if (o) o.textContent = x;
        paintAvg();
      }
    };
  }
  window.HeresyCmpSpec = { mount: mount, families: families };
})();
