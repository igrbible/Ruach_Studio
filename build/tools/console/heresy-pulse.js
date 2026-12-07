// HERESY 2901 (Viktor's evening answers of 20.11.2026, item 3: a keep-alive pulse for the installed app only, a user default on, its waking and its
// lifecycle in the debug journal): the installed app (display-mode standalone, window-controls-overlay or minimal-ui) kept awake by a pulse no one
// hears, and its waking told in the order a hand needs.
//   The pulse: a sine of 12 Hz at a peak of 0.001 (-60 dBFS), straight to the output. Chrome freezes, throttles
//   and in the end discards a page in the background unless it counts it audible, and it counts a stream audible from -72.25 dBFS
//   (services/audio/output_stream.cc, kSilenceThresholdDBFS, polled 15 times a second). Measured, not guessed (kitchen pulse-thr2.mjs, a Chrome not
//   muted, playing into ALSA's null device, the hidden page's 50 ms timer as the witness): a 12 Hz sine is silent to Chrome at a gain of 0.000265
//   and audible from 0.00028, so 0.001 stands 11 dB over that line; 12 Hz at -60 dBFS is far under hearing (and under what most speakers can move).
//   Only in the installed app, only while Engine → Defaults keeps «Keep the installed app awake» (on unless turned off: yue2.pwaPulse "off"), started
//   by the first click or key (Chrome lets nothing sound before one), stopped and let go when the switch goes off.
//   HERESY 3290 (Viktor 06.12.2026: «мы договорились месяц назад не использовать Web Audio в плеерах, кроме как в DAW миксере… Я абсолютно против
//   Web Audio»): the pulse is no longer an oscillator in an AudioContext but a looping <audio> of a WAV made once in the page (24-bit mono, 48 kHz,
//   2 s: 24 whole cycles, so the loop's seam falls on a zero), played by the browser's media pipeline as any sound. Measured again for an element
//   (kitchen pulse-thr3.mjs, the same witness): audible to Chrome at 0.001, 0.0003 and 0.00028, silent at 0.00025, as the oscillator was. Two seconds keeps it a
//   transient sound by Chromium's reading (its media session counts a player as content from 5 s; a shorter one takes no media controls), so the
//   media keys should stay the player's; read in Chromium's code, not measured here.
//   The waking: on the tab shown again, a page shown from the back-forward cache and a frozen page resumed, «ruach-wake» is told; app.js answers it with
//   the active card and the player first and the library and the hardware in the idle time after. Each step goes into the debug journal (when it is
//   on): freeze, resume, pageshow, a page the browser had discarded, each wake with the pulse's state, and the long tasks of the first 3 s after it
(function () {
  "use strict";
  var KEY = "yue2.pwaPulse", HZ = 12, GAIN = 0.001, SECS = 2, RATE = 48000, AFTER_WAKE_MS = 3000, MODES = ["standalone", "window-controls-overlay", "minimal-ui"];
  var el = null, wav = "", armed = false, wokeAt = -1e9, wokeWhy = "";
  function installed() {
    if (typeof window.ruachInstalledApp === "function") return window.ruachInstalledApp();
    return !!window.matchMedia && MODES.some(function (m) { return window.matchMedia("(display-mode: " + m + ")").matches; });
  }
  function wanted() { var v = null; try { v = localStorage.getItem(KEY); } catch (e) { /* private window: on */ } return v !== "off"; }
  function note(e) { try { if (window.HeresyDebug && window.HeresyDebug.note) window.HeresyDebug.note(e); } catch (x) { /* the journal never stops the pulse */ } }
  function pulseWav() {                                // the sine as a WAV, made once: 24-bit little-endian, mono
    if (wav) return wav;
    var n = SECS * RATE, b = new ArrayBuffer(44 + n * 3), dv = new DataView(b), i, v;
    var put = function (at, t) { for (var k = 0; k < t.length; k++) dv.setUint8(at + k, t.charCodeAt(k)); };
    put(0, "RIFF"); dv.setUint32(4, 36 + n * 3, true); put(8, "WAVE"); put(12, "fmt "); dv.setUint32(16, 16, true); dv.setUint16(20, 1, true); dv.setUint16(22, 1, true);
    dv.setUint32(24, RATE, true); dv.setUint32(28, RATE * 3, true); dv.setUint16(32, 3, true); dv.setUint16(34, 24, true); put(36, "data"); dv.setUint32(40, n * 3, true);
    for (i = 0; i < n; i++) {
      v = Math.round(GAIN * 8388607 * Math.sin(2 * Math.PI * HZ * i / RATE));
      dv.setUint8(44 + i * 3, v & 255); dv.setUint8(45 + i * 3, (v >> 8) & 255); dv.setUint8(46 + i * 3, (v >> 16) & 255);
    }
    wav = URL.createObjectURL(new Blob([b], { type: "audio/wav" }));
    return wav;
  }
  function pulseState() { return el ? (el.paused ? "suspended" : "running") : "off"; }
  function play() {
    if (!el) return;
    var p = el.play();
    if (p && p.catch) p.catch(function (e) { note({ k: "pulse", state: pulseState(), why: String(e && e.name || e) }); });   // the next gesture asks again
  }
  function start() {
    if (el || typeof window.Audio !== "function") return;
    try {
      el = new Audio();
      el.dataset.oneSound = "aside";                     // HERESY 3292: app.js's one sound at a time leaves it be, and it the song
      el.loop = true; el.preload = "auto"; el.src = pulseWav();
      el.addEventListener("playing", function () { note({ k: "pulse", state: "running" }); });
      el.addEventListener("pause", function () { if (el) note({ k: "pulse", state: "suspended" }); });
      play();
      note({ k: "pulse", on: true, state: pulseState() });
    } catch (e) { el = null; note({ k: "pulse", on: false, why: String(e && e.name || e) }); }
  }
  function stop(why) {
    if (!el) return;
    var a = el; el = null;
    try { a.pause(); a.removeAttribute("src"); a.load(); } catch (e) { /* gone already */ }
    note({ k: "pulse", on: false, why: why });
  }
  function sync(why) {
    if (!installed()) return stop(why || "not the installed app");
    if (!wanted()) return stop(why || "turned off");
    if (!armed) return;                                  // before a hand: Chrome would keep it suspended
    if (!el) start();
    else if (el.paused) play();
  }
  function gesture() {
    armed = true;
    sync();
    if (!installed() || !wanted() || (el && !el.paused)) {
      ["pointerdown", "keydown", "touchstart"].forEach(function (t) { window.removeEventListener(t, gesture, true); });
    }
  }
  ["pointerdown", "keydown", "touchstart"].forEach(function (t) { window.addEventListener(t, gesture, { capture: true, passive: true }); });
  // the switch in Engine → Defaults, another window's switch, the window becoming the installed app or a tab again
  document.addEventListener("change", function (e) {
    var t = e.target;
    if (t && t.matches && t.matches('[data-def-check="' + KEY + '"]')) setTimeout(function () { sync(wanted() ? "" : "turned off"); }, 0);
  });
  window.addEventListener("storage", function (e) { if (e.key === KEY) sync(wanted() ? "" : "turned off"); });
  if (window.matchMedia) MODES.forEach(function (m) {
    var q = window.matchMedia("(display-mode: " + m + ")");
    if (q.addEventListener) q.addEventListener("change", function () { sync(); });
  });
  // the waking, told once per wake; the journal's lifecycle
  function wake(why) {
    var now = performance.now();
    if (now - wokeAt < 500) return;                      // pageshow and visibilitychange of one return come together: one wake
    wokeAt = now; wokeWhy = why;
    if (el && el.paused) play();
    note({ k: "life", ev: "wake", why: why, app: installed() || undefined, pulse: pulseState() });
    window.dispatchEvent(new CustomEvent("ruach-wake", { detail: { why: why } }));
  }
  document.addEventListener("visibilitychange", function () { if (document.visibilityState === "visible") wake("visible"); });
  window.addEventListener("pageshow", function (e) { if (e.persisted) { note({ k: "life", ev: "pageshow", persisted: true }); wake("pageshow"); } });
  document.addEventListener("freeze", function () { note({ k: "life", ev: "freeze", pulse: pulseState() }); });
  document.addEventListener("resume", function () { note({ k: "life", ev: "resume" }); wake("resume"); });
  window.addEventListener("load", function () {
    if (document.wasDiscarded) note({ k: "life", ev: "discarded", app: installed() || undefined });   // the browser had thrown this page away
  });
  if (window.PerformanceObserver) {
    try {
      new PerformanceObserver(function (list) {
        list.getEntries().forEach(function (x) {
          var after = x.startTime - wokeAt;
          if (after >= 0 && after < AFTER_WAKE_MS && x.duration >= 50) note({ k: "life", ev: "long", ms: Math.round(x.duration), after: Math.round(after), why: wokeWhy });
        });
      }).observe({ type: "longtask" });
    } catch (e) { /* a browser without long tasks */ }
  }
  // HERESY 3168 (Viktor, late November 2026: Chrome's Memory Saver put the installed Studio to sleep in the middle of a long render, and the page lost
  // its live view of the queue): while something renders (the engine's lamp says Generating, Queued or the lab's jobs: #engineLamp's data-s busy,
  // loading or working) the page holds a Web Lock (navigator.locks, shared, one name for every window), and Chrome does not freeze a page that holds
  // one (its freezing policy's kHoldingWebLock: Energy Saver and the background's freezing pass it by); it is let go the moment nothing renders.
  // Memory Saver's discarding counts no lock (Chromium's discard_eligibility_policy: a page in an installed app's window it never discards, a tab it
  // may). A page the browser did discard says so once when it comes back. The screen's own Wake Lock is not asked: it keeps the screen lit, which
  // is not what a render needs.
  // HERESY 3291 (Viktor 07.12.2026: «по неусыпанию вкладки вот что я заметил. Как только в Хром (chrome://settings/performance) добавил по рецепту из
  // Движка айпи адрес, у меня Хром начал тормозить. Раз уж у нас играет вавка неслышимо, то к хуям вырежь тот рецепт, потому что это костыль по
  // производительности всего компьютера»): 3168's recipe in Engine → Defaults (the Studio's address on Chrome's «Always keep these sites active», and
  // 3212's Edge twin), its copy buttons and the toast's way to it are gone; the inaudible pulse keeps the installed app awake, the lock stays
  var LOCK = "ruach-studio-render", held = null;
  function rendering() { var l = document.getElementById("engineLamp"); return !!l && /^(busy|loading|working)$/.test(l.dataset.s || ""); }
  function holdLock() {
    var want = rendering();
    if (want && !held && navigator.locks && navigator.locks.request) {
      var release, h = new Promise(function (r) { release = r; });
      held = { release: release, got: false };
      var me = held;
      navigator.locks.request(LOCK, { mode: "shared" }, function () { me.got = true; note({ k: "lock", on: true }); return h; })
        .then(function () { note({ k: "lock", on: false }); }, function (e) { if (held === me) held = null; note({ k: "lock", on: false, why: String(e && e.name || e) }); });
    } else if (!want && held) {
      held.release();
      held = null;
    }
  }
  (function () {
    var lamp = document.getElementById("engineLamp");
    if (lamp && window.MutationObserver) new MutationObserver(holdLock).observe(lamp, { attributes: true, attributeFilter: ["data-s"] });
    holdLock();
  })();
  function trp(t) { return window.RuachI18n ? window.RuachI18n.t(t) : t; }
  // HERESY 3212: the browser named by its own brands (navigator.userAgentData), else by «Edg/» in its user agent, for the toast below
  function edgeHere() {
    var b = navigator.userAgentData && navigator.userAgentData.brands;
    if (b && b.length) return b.some(function (x) { return /Microsoft Edge/i.test(x.brand || ""); });
    return /\bEdg\//.test(navigator.userAgent || "");
  }
  window.addEventListener("load", function () {
    if (!document.wasDiscarded || /[?&]scope=/.test(location.search)) return;
    setTimeout(function () {                             // after the page's own start: the toast in its language
      if (window.HeresyToast) window.HeresyToast(trp(edgeHere() ? "Edge had put this page to sleep while it stood in the background; the Studio's work went on." : "Chrome had put this page to sleep while it stood in the background; the Studio's work went on."), "");
    }, 4000);
  });
  window.HeresyPulse = {
    state: function () { return { app: installed(), wanted: wanted(), armed: armed, ctx: pulseState(), hz: HZ, gain: GAIN, secs: SECS, el: el, wav: wav, lock: !!(held && held.got), rendering: rendering() }; },   // 3168: the lock; 3290: ctx is the element's state (the name kept for the journal's readers), el the element for the checks
    sync: sync, wake: wake, holdLock: holdLock
  };
})();
