// HERESY 2892 (Viktor 15.11.2026: «Прогресс бар нашей звуковой волны, или колёсико загрузки в такие ожидания как закон»; «корявая и неуклюжая» of
// the loader's wave): a wait says itself with the Studio's own small sound wave before its words, never with words alone. Nine slender bars, a
// swell travelling along them (still under reduced motion), in the theme's accent; the markup only, so it goes into any line a room draws.
//   HeresyWait.wave() → '<span class="wait-wave" aria-hidden="true">…</span>' · HeresyWait.lead(el) puts one before an element's words
(function () {
  "use strict";
  var BARS = "";
  for (var i = 0; i < 9; i++) BARS += '<b style="--h:' + (0.3 + 0.7 * Math.pow(Math.sin(Math.PI * (i + 0.5) / 9), 1.2)).toFixed(3) + ";--d:" + (-i * 0.12).toFixed(2) + 's"></b>';
  function wave() { return '<span class="wait-wave" aria-hidden="true">' + BARS + "</span>"; }
  function lead(el) { if (el && !el.querySelector(".wait-wave")) el.insertAdjacentHTML("afterbegin", wave()); }

  // HERESY 3105 (Viktor 28.11.2026: «В окнах, когда что-то подгружается, что в Тренере, что в Музыканте, где у тебя маленькая волна и сообщение…
  // оно всё так некрасиво в одну строку… Сделай красиво отцентрованно, крупно и такой же красивой волной, как у нас на странице загрузки Студии»):
  // a window or a panel whose content is on its way says it with the veil's own trace (index.html, HERESY 2001 and 2892: one slender sine of three
  // and a half waves tapered at both ends, a faint graticule, dim ahead of the beam, lit in the theme's accent behind it and brighter toward it, the
  // beam a glowing dot), large and centred both ways in its box, its words under it. The beam sweeps on and on (a wait has no measure), the lit
  // trace fading before it starts again; under reduced motion the trace stands lit and still. The small wave above stays for a line's own wait (a
  // status line, a button). HeresyWait.panel(words, cls) → '<div class="wait-panel cls" role="status">…</div>' (words as text, escaped here)
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  function panel(words, cls) {
    kick();
    return '<div class="wait-panel' + (cls ? " " + cls : "") + '" role="status"><canvas class="wait-scope" aria-hidden="true"></canvas><span class="wait-say">' + esc(words) + "</span></div>";
  }
  var SWEEP = 2.6, raf = 0, idle = 0, t0 = 0;
  function still() { return !!(window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches); }
  function y(x, t, W, H) {                               // the veil's own sine (index.html, 2892)
    var u = x / W, s = Math.sin(Math.PI * u), a = (0.82 + 0.1 * Math.sin(t * 1.3)) * s * s;
    return H / 2 - (H / 2 - 3) * a * Math.sin(u * Math.PI * 7 - t * 2.6);
  }
  function colors(cv) {                                  // the theme's, read again each second (a theme switched while it waits)
    var now = Date.now();
    if (cv._col && now - cv._col.at < 1000) return cv._col;
    var s = getComputedStyle(cv), v = function (n, d) { return (s.getPropertyValue(n) || "").trim() || d; };
    cv._col = { at: now, lit: v("--amber", "#c8102e"), dim: v("--dim", "#8b8b8b"), grid: v("--line-a", "rgba(127,127,127,.3)") };
    return cv._col;
  }
  function draw(cv, t, p, fade) {
    var g = cv.getContext && cv.getContext("2d");
    if (!g) return;
    var dpr = window.devicePixelRatio || 1, cw = cv.clientWidth || 360, ch = cv.clientHeight || 34;
    if (cv.width !== Math.round(cw * dpr) || cv.height !== Math.round(ch * dpr)) { cv.width = Math.round(cw * dpr); cv.height = Math.round(ch * dpr); }
    var W = cv.width, H = cv.height, col = colors(cv), px = Math.max(0, Math.min(1, p)) * W, k, x;
    var trace = function (x0, x1) { g.beginPath(); g.moveTo(x0, y(x0, t, W, H)); for (x = x0 + 2; x < x1; x += 2) g.lineTo(x, y(x, t, W, H)); g.lineTo(x1, y(x1, t, W, H)); g.stroke(); };
    g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, W, H);
    g.lineCap = "round"; g.lineJoin = "round";
    g.globalAlpha = 0.32; g.strokeStyle = col.grid; g.lineWidth = Math.max(1, dpr * 0.5);   // the graticule
    g.beginPath();
    for (k = 1; k < 10; k++) { x = Math.round(W * k / 10) + 0.5; g.moveTo(x, 0); g.lineTo(x, H); }
    g.moveTo(0, Math.round(H / 2) + 0.5); g.lineTo(W, Math.round(H / 2) + 0.5); g.stroke();
    g.lineWidth = 1.3 * dpr;
    g.globalAlpha = 0.4; g.strokeStyle = col.dim; trace(px, W);                           // ahead of the beam (all of it when nothing is lit)
    if (px > 0) {
      g.strokeStyle = col.lit; g.shadowColor = col.lit; g.shadowBlur = 4 * dpr;
      for (k = 0; k < 24; k++) {                                                           // behind it, brighter toward it
        g.globalAlpha = (0.35 + 0.65 * (k + 1) / 24) * fade;
        trace(px * k / 24, px * (k + 1) / 24);
      }
      if (px < W) { g.globalAlpha = fade; g.fillStyle = col.lit; g.shadowBlur = 10 * dpr; g.beginPath(); g.arc(px, y(px, t, W, H), 2.4 * dpr, 0, Math.PI * 2); g.fill(); }
    }
    g.shadowBlur = 0; g.globalAlpha = 1;
  }
  function frame(now) {
    raf = 0;
    var list = document.querySelectorAll("canvas.wait-scope"), calm = still(), t = (now - t0) / 1000, shown = 0;
    // the beam crosses in SWEEP seconds, then the lit trace fades in a fifth of it before the next crossing
    var c = t % (SWEEP * 1.2), p = Math.min(1, c / SWEEP), fade = c <= SWEEP ? 1 : 1 - (c - SWEEP) / (SWEEP * 0.2);
    Array.prototype.forEach.call(list, function (cv) {
      if (!cv.getClientRects().length) return;
      shown++;
      if (calm) { if (cv.dataset.drawn !== cv.clientWidth + "x" + cv.clientHeight) { draw(cv, 1.2, 1, 1); cv.dataset.drawn = cv.clientWidth + "x" + cv.clientHeight; } return; }
      draw(cv, t, p, fade);
    });
    idle = list.length ? 0 : idle + 1;
    if (idle < 40) raf = requestAnimationFrame(frame);    // a panel's markup may land a few frames after it was made: the loop waits for it a little
    window.HeresyWait.shown = shown;                      // for the checks
  }
  function kick() { idle = 0; if (!t0) t0 = performance.now(); if (!raf) raf = requestAnimationFrame(frame); }
  window.HeresyWait = { wave: wave, lead: lead, panel: panel, kick: kick, shown: 0 };
})();
