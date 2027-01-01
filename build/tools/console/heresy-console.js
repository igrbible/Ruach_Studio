// HERESY 1531 (Viktor 18.10.2026: «Преврати твой DAW начаток в профессиональный миксер как ты умеешь. У тебя есть на что смотреть»):
// the DAW's console, under its lanes. Every lane a strip of a mixing desk: its inserts (the EQ, its curve in small; the compressor,
// its reduction), the sends to the room and the delay, width and pan, polarity, mute and solo, the fader with its meter on the same
// scale; then the two returns and the master, with the loudness the master carries (momentary, short-term, integrated since play),
// its true peak and the correlation of its sides. A strip's devices open beside it: the input (trim, polarity, its version), the EQ
// drawn over the strip's own spectrum with its bands taken by the hand, the compressor with its curve and its reduction, the output.
// What the hand sets is heard at once (heresy-mixer.js wires it) and mixed on Forge the same (lab/daw_mix.py). No dropdowns: chips.
(function () {
  "use strict";

  var C = { sel: "", tab: "mixer", band: "", drag: null, wheelAt: 0, eqRaf: 0, lastFrame: 0 };
  // HERESY 1967: where the console stands: pinned on the right, on hover at the right edge, or floating; kept with the page
  var DOCK_MODES = ["pin", "hover", "float"];
  function dockMode() { try { var v = localStorage.getItem("yue2.mixer.dockMode"); return DOCK_MODES.indexOf(v) >= 0 ? v : "pin"; } catch (e) { return "pin"; } }
  // 1967: beside the lanes (docked, or on hover) only where they keep 1000 px; a narrower panel has the console under them, as before
  function dockRoom() {
    var panel = document.getElementById("dawPanel");
    if (!panel) return;
    var on = panel.clientWidth >= Math.min(900, Math.max(520, window.innerWidth * 0.34)) + 1000;   // the CSS's --mx-dock-w, and the lanes' 1000
    if ((panel.dataset.dockRoom === "1") === on) return;
    if (on) panel.dataset.dockRoom = "1"; else delete panel.dataset.dockRoom;
    window.dispatchEvent(new Event("resize"));      // the waves drawn again at their new width
  }
  var roomWatch = null;
  function dockPlace() {
    var panel = document.getElementById("dawPanel");
    if (!panel) return;
    panel.dataset.dock = POPW ? "window" : dockMode();   // HERESY 1983
    dockRoom();
    if (!roomWatch && window.ResizeObserver) { roomWatch = new ResizeObserver(dockRoom); roomWatch.observe(panel); }
    try { var xy = JSON.parse(localStorage.getItem("yue2.mixer.dockXY") || "null"); if (xy) { panel.style.setProperty("--mx-fx", xy[0] + "px"); panel.style.setProperty("--mx-fy", xy[1] + "px"); } } catch (e) { /* as it comes */ }
    requestAnimationFrame(floatFit);                 // HERESY 3285: after this paint's console is laid out
    if (!floatFit.on) { floatFit.on = true; window.addEventListener("resize", function () { requestAnimationFrame(floatFit); }); }
  }
  // HERESY 3285 (Viktor 04.12.2026: «Открепленное окно микшера обрезано внизу, без автосайза окна»): the floating console as tall as what it
  // holds, never past the screen's bottom above the player: where it would run over, it climbs (its place saved as it is when dragged); taller
  // than the room left, it scrolls inside (the CSS caps it from its own top). Docked, on hover or in a window: untouched
  function floatFit() {
    var panel = document.getElementById("dawPanel"), dock = document.getElementById("mxDock");
    if (POPW || !panel || !dock || dock.hidden || panel.dataset.dock !== "float") return;
    var pb = document.getElementById("playbar"), pr = pb && pb.getBoundingClientRect();
    var floor = (pr && pr.height && pr.top < innerHeight ? pr.top : innerHeight) - 8;   // the player's top edge, or the screen's
    panel.style.setProperty("--mx-fb", Math.max(8, Math.round(innerHeight - floor)) + "px");
    var r = dock.getBoundingClientRect(), need = Math.min(dock.scrollHeight + 2, floor - 8);
    if (r.top + need > floor) panel.style.setProperty("--mx-fy", Math.max(8, Math.round(floor - need)) + "px");
  }
  function K() { return window.HeresyMixer && window.HeresyMixer.k; }
  // HERESY 1983 (Viktor 01.11.2026: «детач миксера DAW не выходит за пределы браузерного окна»): a fourth place, a window of its own (Chrome's
  // Document Picture-in-Picture), over every other, to carry to another monitor. The mixer paints #mxDock afresh with its body, so the window holds
  // a console of its own (the same id in its own document); the console paints it and hears the hand there; closed, it is back where it stood
  var POPW = null;
  function D() { return POPW ? POPW.doc : document; }
  function dockEl() { return POPW ? POPW.el : document.getElementById("mxDock"); }
  function popOpen() {
    if (POPW) { try { POPW.win.focus(); } catch (e) { /* in front already */ } return; }
    var from = document.getElementById("mxDock"), r = from && !from.hidden ? from.getBoundingClientRect() : null;
    var size = { width: Math.max(720, Math.round(r && r.width ? r.width : 900) + 40), height: Math.max(520, Math.min(980, Math.round(r && r.height ? r.height : 640) + 60)) };
    if (window.HeresyScreens && window.HeresyScreens.many() === false) return;   // HERESY 2900: one screen: the console stays in the page (its button greyed)
    // HERESY 2900 (Viktor 20.11.2026, №70: the console's window as large as what it shows, no empty room under it or on its right): a popup window of the
    // browser's own, no longer Picture-in-Picture: Chrome lets a script size a popup it opened and refuses resizeTo in a Picture-in-Picture window
    // without a click in it, which left that window as large as it opened, empty below and on the right
    (new Promise(function (ok, no) {
      var w = window.open("", "ruach-console", "popup,width=" + size.width + ",height=" + size.height);
      if (w) ok(w); else no(new Error(tr("The browser kept the console's window from opening: allow pop-ups for the Studio")));
    })).then(function (win) {
        var d = win.document;
        d.head.innerHTML = ""; d.body.innerHTML = "";   // a window kept from an earlier time: filled afresh
        Array.prototype.forEach.call(document.querySelectorAll('style, link[rel="stylesheet"]'), function (x) { d.head.appendChild(x.cloneNode(true)); });
        d.documentElement.lang = document.documentElement.lang || "en";
        if (document.documentElement.dataset.theme) d.documentElement.dataset.theme = document.documentElement.dataset.theme;
        d.title = "Ruach Studio · " + tr("Console");
        d.body.className = "mx-pop";
        var el = d.createElement("div");
        el.className = "mx-dock"; el.id = "mxDock";
        d.body.appendChild(el);
        POPW = { win: win, doc: d, el: el };
        FIT = "";                                    // HERESY 1987: fitted to what it shows at once
        [400, 1200].forEach(function (ms) { setTimeout(function () { if (POPW && POPW.win === win) fitPop(); }, ms); });   // HERESY 2900: and once its styles have come
        wire(d.body);
        var back = function () { if (POPW && POPW.win === win) { POPW = null; paint(); window.dispatchEvent(new Event("resize")); } };
        win.addEventListener("pagehide", back);
        var watch = setInterval(function () { if (win.closed) { clearInterval(watch); back(); } }, 800);   // a pop-up's close says nothing else
        paint(); window.dispatchEvent(new Event("resize"));
      }).catch(function (e) { if (window.HeresyDialog && window.HeresyDialog.alert) window.HeresyDialog.alert(e.message); });
  }
  if (window.HeresyScreens) window.HeresyScreens.on(function () { if (document.getElementById("mxDock")) paint(); });   // HERESY 2900: a screen added or gone
  window.ruachConsoleFit = function () { return POPW ? { fit: POPW.fit || null, inner: [POPW.win.innerWidth, POPW.win.innerHeight] } : null; };   // for the checks
  function popClose() { var p = POPW; if (!p) return; POPW = null; try { p.win.close(); } catch (e) { /* gone already */ } }
  // HERESY 1987 (Viktor 01.11.2026: «По окну микшера DAW убедись, что оно в авто ресайзе»): the window as large as what it shows, measured at its natural
  // size (max-content), when it opens and whenever that changes; between those a size the hand gave it stays; never past the screen's free room
  var FIT = "";
  // HERESY 2900: keyed by the size it needs, measured, no longer by a list of what it shows: a change of the content that the list missed (a device
  // opened, a longer name) refits it, and the size a hand gave it stays until the content asks another
  function fitPop() {
    var p = POPW;
    if (!p) return;
    var el = p.el, w = p.win, keep = [el.style.width, el.style.height, el.style.overflow];
    el.style.width = "max-content"; el.style.height = "auto"; el.style.overflow = "visible";
    var needW = Math.ceil(el.getBoundingClientRect().width), needH = Math.ceil(el.getBoundingClientRect().height);
    el.style.width = keep[0]; el.style.height = keep[1]; el.style.overflow = keep[2];
    if (needW + "x" + needH === FIT) return;
    FIT = needW + "x" + needH;
    p.fit = [needW, needH];
    var dw = Math.max(0, (w.outerWidth || 0) - (w.innerWidth || 0)), dh = Math.max(0, (w.outerHeight || 0) - (w.innerHeight || 0));
    var sw = (w.screen && w.screen.availWidth) || 1920, sh = (w.screen && w.screen.availHeight) || 1080;
    try { w.resizeTo(Math.min(sw, Math.max(480, needW + dw)), Math.min(sh, Math.max(300, needH + dh))); } catch (e) { /* a window that may not be sized: as it is */ }
  }
  function $(id) { return document.getElementById(id); }
  function tr(s) { return window.RuachI18n ? window.RuachI18n.t(s) : s; }
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function clamp(v, a, b) { return Math.max(a, Math.min(b, v)); }
  function minus(s) { return String(s).replace(/^-/, "−"); }
  // HERESY 2013 (from the DAW research of 02.11.2026): the master's integrated loudness against the target of where the song goes, the services'
  // own: how many LU over it (the service turns the song down by as much) or under it. It is said, never applied: nothing is normalized by it
  var TARGETS = [["streaming", "Spotify, YouTube, Tidal, Amazon", -14], ["apple", "Apple Music", -16], ["deezer", "Deezer", -15], ["podcast", "A podcast", -16],
                 ["broadcast", "Broadcast (EBU R128)", -23], ["club", "A club, a CD", -9]];
  var TARGET_KEY = "yue2.mixTarget";
  function target() {
    var k = "";
    try { k = localStorage.getItem(TARGET_KEY) || ""; } catch (e) { /* a private window */ }
    return TARGETS.filter(function (t) { return t[0] === k; })[0] || TARGETS[0];
  }
  function targetTip() { var t = target(); return tr("The target: {0}, {1} LUFS. Beside it, how far the integrated loudness stands from it: over it, the service turns the song down by as much; nothing here changes the mix").replace("{0}", tr(t[1])).replace("{1}", minus(t[2])); }
  function targetHtml() {
    var t = target();
    return '<div class="mc-tgt"><span>' + esc(tr("Target")) + '</span><button type="button" class="mc-tgtb mono" data-act="target" aria-haspopup="listbox" data-tip="' + esc(targetTip()) + '">' +
      esc(minus(t[2])) + '</button><output class="mono" data-loud="tgt">—</output></div>';
  }
  function targetRead(i) {                           // the integrated loudness against the target, in LU, signed
    if (i == null) return "—";
    var v = i - target()[2];
    return (v > 0.05 ? "+" : "") + minus(v.toFixed(1)) + " LU";
  }
  function targetOpen(b) {
    var box = b.closest(".mc-tgt"), was = box.querySelector(".mc-tgtl"), t = target();
    if (was) { was.remove(); return; }
    var l = D().createElement("div");
    l.className = "mc-tgtl"; l.setAttribute("role", "listbox");
    l.innerHTML = TARGETS.map(function (x) {
      return '<button type="button" role="option" class="mc-tgto" data-tgt="' + x[0] + '" aria-selected="' + (x[0] === t[0]) + '"><span class="mono">' + esc(minus(x[2])) + "</span><span>" + esc(tr(x[1])) + "</span></button>";
    }).join("");
    box.appendChild(l);
    l.addEventListener("click", function (e) {
      var o = e.target.closest("[data-tgt]");
      if (!o) return;
      try { localStorage.setItem(TARGET_KEY, o.dataset.tgt); } catch (x) { /* a private window */ }
      l.remove();
      Array.prototype.forEach.call(D().querySelectorAll(".mc-tgtb"), function (bb) { bb.textContent = minus(target()[2]); bb.setAttribute("data-tip", targetTip()); });
    });
    var off = function (e) { if (!l.contains(e.target) && e.target !== b) { l.remove(); D().removeEventListener("mousedown", off, true); } };
    D().addEventListener("mousedown", off, true);
  }
  function fdb(v) { v = +v || 0; return (v > 0 ? "+" : "") + minus(v.toFixed(1)) + " dB"; }   // as the lanes say it
  function fsend(v) { return v <= 0 ? "−∞" : fdb(20 * Math.log10(v)); }
  function fpan(v) { return Math.abs(v) < 0.005 ? "C" : (v < 0 ? "L" : "R") + Math.round(Math.abs(v) * 100); }
  function fpct(v) { return Math.round(v * 100) + "%"; }
  function fratio(v) { return (+v).toFixed(v < 10 ? 1 : 0) + ":1"; }
  function fms(v) { return v >= 1000 ? (v / 1000).toFixed(2) + " s" : (v < 10 ? (+v).toFixed(1) : Math.round(v)) + " ms"; }
  function fhz(v) { return v >= 1000 ? (v / 1000).toFixed(v >= 10000 ? 1 : 2) + " kHz" : Math.round(v) + " Hz"; }
  function fq(v) { return (+v).toFixed(2); }
  function fdbtp(v) { return minus((+v).toFixed(1)) + " dBTP"; }   // HERESY 1544
  function fsec(v) { return (+v).toFixed(v < 10 ? 1 : 0) + " s"; }   // HERESY 1756
  function frange(v) { return minus((-v).toFixed(1)) + " dB"; }   // HERESY 1760: a gate's range, the floor it leaves
  function flowcut(v) { return v <= 20 ? tr("Off") : fhz(v); }   // HERESY 1762: a return's cuts, Off at their ends
  function fhighcut(v) { return v >= 20000 ? tr("Off") : fhz(v); }
  // HERESY 1758: a value typed in the knob's own words, read back to the value it keeps (a share for %, an amplitude for a send's dB)
  function typed(p, text) {
    var t = String(text == null ? "" : text).trim().toLowerCase().replace(/\u2212/g, "-").replace(/,/g, ".").replace(/\s+/g, "");
    if (!t) return NaN;
    if (p.fmt === fsend && /^-?(\u221e|inf)$/.test(t)) return 0;
    if (p.fmt === fpan) {
      if (t === "c") return 0;
      var m = /^([lr])(\d+(?:\.\d+)?)$/.exec(t);
      return m ? (m[1] === "l" ? -1 : 1) * parseFloat(m[2]) / 100 : parseFloat(t) / 100;   // −30 is L30
    }
    var mult = 1;
    if ((p.fmt === flowcut || p.fmt === fhighcut) && (t === "off" || t.replace(/\./g, "") === tr("Off").toLowerCase().replace(/[\s.]+/g, ""))) return p.fmt === flowcut ? 20 : 20000;   // HERESY 1762
    if ((p.fmt === fhz || p.fmt === flowcut || p.fmt === fhighcut) && /k(hz)?$/.test(t)) { mult = 1000; t = t.replace(/k(hz)?$/, ""); }
    else if (p.fmt === fms && /[0-9.]s$/.test(t)) { mult = 1000; t = t.replace(/s$/, ""); }
    t = t.replace(/(hz|dbtp|db|ms|s|%|:1)$/, "");
    var v = parseFloat(t) * mult;
    if (!isFinite(v)) return NaN;
    if (p.fmt === fpct) return v / 100;
    if (p.fmt === fsend) return Math.pow(10, v / 20);
    if (p.fmt === frange) return Math.abs(v);       // HERESY 1760: a range typed with or without its minus
    return v;
  }
  var EDIT = null;
  function editOpen(host, kind, first) {             // host: a knob (.kn), or a fader (.fd) whose number is the .mc-db under it
    editClose(false);
    var kt = host.dataset.kt, n = host.dataset.n, k = host.dataset.k;
    var p = kind === "fader" ? { min: +host.dataset.lo, max: +host.dataset.hi, step: 0.1, fmt: fdb } : P[k];
    var out = kind === "fader" ? host.parentNode.querySelector(".mc-db") : host.querySelector(".kn-out");
    if (!out || !p) return;
    var r = out.getBoundingClientRect(), w = Math.max(58, Math.round(r.width) + 12), inp = D().createElement("input");
    inp.type = "text"; inp.className = "kn-edit mono"; inp.spellcheck = false; inp.setAttribute("aria-label", tr("Type a value"));
    inp.value = first != null ? first : p.fmt(get(kt, n, k));
    inp.style.left = Math.round(r.left + r.width / 2 - w / 2) + "px"; inp.style.top = Math.round(r.top + r.height / 2 - 11) + "px"; inp.style.width = w + "px";
    D().body.appendChild(inp);
    EDIT = { inp: inp, host: host, kind: kind, kt: kt, n: n, k: k, p: p };
    RuachEsc.on(inp, function () { editClose(false); });
    inp.focus({ preventScroll: true });
    if (first == null) inp.select(); else inp.setSelectionRange(inp.value.length, inp.value.length);
    inp.addEventListener("keydown", function (e) {
      if (e.key === "Enter") { e.preventDefault(); editClose(true); }
      else if (e.key === "Escape") { e.preventDefault(); editClose(false); }   // a console on another screen: its own window; here RuachEsc has it
      e.stopPropagation();                            // the DAW's keys (Space, M, S, 0…) not while typing
    });
    inp.addEventListener("blur", function () { setTimeout(function () { if (EDIT && EDIT.inp === inp) editClose(true); }, 0); });
  }
  function editClose(commit) {
    var E = EDIT;
    if (!E) return;
    EDIT = null;
    var v = commit ? typed(E.p, E.inp.value) : NaN;
    E.inp.remove();
    var back = E.kind === "fader" ? E.host.querySelector(".fd-track") : E.host;
    if (isFinite(v) && E.host.ownerDocument.body.contains(E.host)) {
      K().mark();
      v = clamp(+(Math.round(v / E.p.step) * E.p.step).toFixed(4), E.p.min, E.p.max);
      put(E.kt, E.n, E.k, v);
      if (E.kind === "fader") { faderValue(E.host, v); var o = E.host.parentNode.querySelector(".mc-db"); if (o) o.textContent = fdb(v); }
      else { paintKnob(E.host); after(E.host); }
    }
    try { if (back && back.ownerDocument.body.contains(back)) back.focus({ preventScroll: true }); } catch (x) { /* gone */ }
  }

  // ---- what each knob turns: its range, how it moves (lin, log, send: the amount squared, so the middle is −12 dB) and how it reads
  var P = {
    trim_db: { min: -24, max: 24, def: 0, step: 0.1, fmt: fdb, lab: "Trim", tip: "Trim: the strip's level before its EQ and compressor" },
    pan: { min: -1, max: 1, def: 0, step: 0.01, fmt: fpan, lab: "Pan", bi: true, tip: "Pan: the strip between the sides (the browser's stereo panner, the render's law)" },
    width: { min: 0, max: 2, def: 1, step: 0.01, fmt: fpct, lab: "Width", bi: true, mid: 1, tip: "Width: 0 % mono, 100 % as it came, 200 % its sides doubled" },
    reverb: { min: 0, max: 1, def: 0, step: 0.005, fmt: fsend, lab: "Room", taper: "send", tip: "Send to the room, after the fader and the pan" },
    delay: { min: 0, max: 1, def: 0, step: 0.005, fmt: fsend, lab: "Delay", taper: "send", tip: "Send to the delay, after the fader and the pan" },
    "comp.threshold_db": { min: -60, max: 0, def: -18, step: 0.5, fmt: fdb, lab: "Threshold", tip: "Where the compressor starts" },
    "comp.ratio": { min: 1, max: 10, def: 2, step: 0.1, fmt: fratio, lab: "Ratio", taper: "log", tip: "How much it holds back above the threshold" },
    "comp.attack_ms": { min: 1, max: 200, def: 10, step: 0.5, fmt: fms, lab: "Attack", taper: "log", tip: "How fast it takes hold" },
    "comp.release_ms": { min: 10, max: 2000, def: 120, step: 5, fmt: fms, lab: "Release", taper: "log", tip: "How fast it lets go" },
    "comp.knee_db": { min: 0, max: 24, def: 6, step: 0.5, fmt: fdb, lab: "Knee", tip: "How softly it bends into the ratio" },
    "comp.makeup_db": { min: 0, max: 24, def: 0, step: 0.1, fmt: fdb, lab: "Make-up", tip: "The level given back after it" },
    "gate.threshold_db": { min: -90, max: 0, def: -50, step: 0.5, fmt: fdb, lab: "Threshold", tip: "Below it the gate closes, by its ratio" },   // HERESY 1760
    "gate.ratio": { min: 1, max: 20, def: 4, step: 0.1, fmt: fratio, lab: "Ratio", taper: "log", tip: "How much it lowers what is under the threshold: 4:1 takes 10 dB under it down 40" },
    "gate.range_db": { min: 0, max: 80, def: 40, step: 0.5, fmt: frange, lab: "Range", tip: "The most it lowers anything: the floor the bleed is left at" },
    "gate.attack_ms": { min: 0.1, max: 50, def: 2, step: 0.1, fmt: fms, lab: "Attack", taper: "log", tip: "How fast it opens when the sound comes back" },
    "gate.release_ms": { min: 5, max: 2000, def: 150, step: 5, fmt: fms, lab: "Release", taper: "log", tip: "How fast it closes after the sound: longer, the tails kept" },
    "comp.mix": { min: 0, max: 1, def: 1, step: 0.01, fmt: fpct, lab: "Blend", tip: "Parallel compression: the compressed sound blended with the dry one; 100 % the compressor alone" },   // HERESY 1759
    "reverb.return_db": { min: -60, max: 6, def: 0, step: 0.1, fmt: fdb, lab: "Return", tip: "The room's level into the master" },
    "delay.return_db": { min: -60, max: 6, def: 0, step: 0.1, fmt: fdb, lab: "Return", tip: "The delay's level into the master" },
    "delay.feedback": { min: 0, max: 0.8, def: 0.35, step: 0.01, fmt: fpct, lab: "Feedback", tip: "How much of each echo comes back as the next" },
    "delay.lowpass_hz": { min: 200, max: 20000, def: 4000, step: 10, fmt: fhz, lab: "Low-pass", taper: "log", tip: "Each echo darker than the one before, above this" },
    "delay.time_ms": { min: 5, max: 2000, def: 375, step: 1, fmt: fms, lab: "Time", taper: "log", tip: "The time between the echoes" },
    "reverb.predelay_ms": { min: 0, max: 250, def: 0, step: 1, fmt: fms, lab: "Pre-delay", tip: "The room comes in this much after the sound, on top of its own: the word clear before its room" },   // HERESY 1762
    "reverb.lowcut_hz": { min: 20, max: 2000, def: 20, step: 1, fmt: flowcut, lab: "Low cut", taper: "log", tip: "Below this the room is cut: no mud under the voice; Off at 20 Hz" },
    "reverb.highcut_hz": { min: 1000, max: 20000, def: 20000, step: 10, fmt: fhighcut, lab: "High cut", taper: "log", tip: "Above this the room is cut: a darker room, the sibilants out of it; Off at 20 kHz" },
    "delay.lowcut_hz": { min: 20, max: 2000, def: 20, step: 1, fmt: flowcut, lab: "Low cut", taper: "log", tip: "Below this the echoes are cut, all of them alike: no bass in them; Off at 20 Hz" },
    "delay.highcut_hz": { min: 1000, max: 20000, def: 20000, step: 10, fmt: fhighcut, lab: "High cut", taper: "log", tip: "Above this the echoes are cut, all of them alike (the low-pass darkens each one more than the last); Off at 20 kHz" },
    "master.gain_db": { min: -24, max: 12, def: 0, step: 0.1, fmt: fdb, lab: "Master", tip: "The master's level" },
    "master.fade_in_s": { min: 0, max: 60, def: 0, step: 0.1, fmt: fsec, lab: "Fade in", tip: "The song comes up from −60 dB over this many seconds; 0: no fade-in" },   // HERESY 1756
    "master.fade_out_s": { min: 0, max: 120, def: 0, step: 0.1, fmt: fsec, lab: "Fade out", tip: "The song goes down to −60 dB over this many seconds before its end; 0: no fade-out" },
    "limit.ceiling_db": { min: -12, max: -0.3, def: -1, step: 0.1, fmt: fdbtp, lab: "Ceiling", tip: "The highest true peak let through, 4× interpolated" },   // HERESY 1544
    "limit.drive_db": { min: -12, max: 24, def: 0, step: 0.1, fmt: fdb, lab: "Drive", tip: "How hard the mix is driven into the limiter: louder, and held under the ceiling" },
    "limit.release_ms": { min: 10, max: 1000, def: 100, step: 5, fmt: fms, lab: "Release", taper: "log", tip: "How fast it lets go: the time to give back 12 dB" },
    "band.frequency_hz": { min: 20, max: 20000, def: 1000, step: 1, fmt: fhz, lab: "Freq", taper: "log", tip: "The band's frequency" },
    "band.gain_db": { min: -12, max: 12, def: 0, step: 0.1, fmt: fdb, lab: "Gain", bi: true, mid: 0, tip: "The band's gain" },
    "band.q": { min: 0.2, max: 10, def: 0.707, step: 0.01, fmt: fq, lab: "Q", taper: "log", tip: "The band's width: a low Q wide, a high Q narrow" }
  };
  function toPos(p, v) {
    if (p.taper === "log") return Math.log(v / p.min) / Math.log(p.max / p.min);
    if (p.taper === "send") return Math.sqrt(clamp(v, 0, 1));
    return (v - p.min) / (p.max - p.min);
  }
  function fromPos(p, x) {
    x = clamp(x, 0, 1);
    var v = p.taper === "log" ? p.min * Math.pow(p.max / p.min, x) : p.taper === "send" ? x * x : p.min + x * (p.max - p.min);
    v = Math.round(v / p.step) * p.step;
    return clamp(+v.toFixed(4), p.min, p.max);
  }

  // ---- the value a control stands for, and setting it: "s" a strip's, "b" a bus's, "e" the selected EQ band's
  function band(n, id) { var s = K().strip(n); return s.eq ? s.eq.bands.filter(function (b) { return String(b.id) === String(id); })[0] : null; }
  function grp(n) { return K().groups().filter(function (x) { return "@" + x.id === n; })[0] || null; }   // HERESY 1543: a VCA by its strip's key
  function get(kt, n, k) {
    var M = K();
    if (kt === "b") { var bk = k.split("."); return M.S.buses[bk[0]][bk[1]]; }
    if (kt === "g") { var gx = grp(n); return gx ? gx[k] : 0; }   // HERESY 1543
    if (kt === "e") { var b = band(n, C.band); return b ? +b[k.slice(5)] : P[k].def; }
    var s = M.strip(n);
    if (k.indexOf("comp.") === 0) return (s.comp || {})[k.slice(5)] != null ? s.comp[k.slice(5)] : P[k].def;
    if (k.indexOf("gate.") === 0) return (s.gate || {})[k.slice(5)] != null ? s.gate[k.slice(5)] : P[k].def;   // HERESY 1760
    if (k.indexOf("limit.") === 0) return (s.limit || {})[k.slice(6)] != null ? s.limit[k.slice(6)] : P[k].def;   // HERESY 1544
    return s[k];
  }
  function put(kt, n, k, v) {
    var M = K();
    if (kt === "b") { var bk = k.split("."); M.setBus(bk[0], bk[1], v); return; }
    if (kt === "g") { M.groupSet(n.slice(1), k, v); return; }   // HERESY 1543
    if (kt === "e") { editBand(n, C.band, function (b) { b[k.slice(5)] = v; }); return; }
    if (k.indexOf("comp.") === 0 && !(M.strip(n).comp)) M.set(n, "comp", { on: true });
    if (k.indexOf("gate.") === 0 && !(M.strip(n).gate)) M.set(n, "gate", { on: true });   // HERESY 1760
    if (k.indexOf("limit.") === 0 && !(M.strip(n).limit)) M.set(n, "limit", { on: true });   // HERESY 1544
    M.set(n, k, v);
  }
  function editBand(n, id, fn) {
    var M = K(), eq = M.strip(n).eq || { on: true, bands: [] };   // HERESY 1544: the master's too
    eq = { on: eq.on !== false, bands: eq.bands.map(function (b) { return Object.assign({}, b); }) };
    var b = eq.bands.filter(function (x) { return String(x.id) === String(id); })[0];
    if (b) fn(b, eq); else fn(null, eq);
    M.set(n, "eq", eq);
  }

  // ---- a knob: a 270° arc, dragged up and down (Shift finer), the wheel, the arrows; a double-click puts it back
  function arc(cx, cy, r, a0, a1) {
    var p0 = [cx + r * Math.cos(a0), cy + r * Math.sin(a0)], p1 = [cx + r * Math.cos(a1), cy + r * Math.sin(a1)], large = Math.abs(a1 - a0) > Math.PI ? 1 : 0;
    return "M" + p0[0].toFixed(2) + " " + p0[1].toFixed(2) + "A" + r + " " + r + " 0 " + large + " " + (a1 > a0 ? 1 : 0) + " " + p1[0].toFixed(2) + " " + p1[1].toFixed(2);
  }
  var A0 = Math.PI * 0.75, SWEEP = Math.PI * 1.5;
  function knobSvg(p, x) {
    var from = p.bi ? toPos(p, p.mid != null ? p.mid : 0) : 0, a = A0 + SWEEP * x, a0 = A0 + SWEEP * Math.min(from, x), a1 = A0 + SWEEP * Math.max(from, x);
    return '<svg viewBox="0 0 40 40" aria-hidden="true"><path class="kn-track" d="' + arc(20, 20, 15, A0, A0 + SWEEP) + '"/>' +
      (a1 - a0 > 0.01 ? '<path class="kn-val" d="' + arc(20, 20, 15, a0, a1) + '"/>' : "") +
      '<line class="kn-ptr" x1="' + (20 + 6 * Math.cos(a)).toFixed(2) + '" y1="' + (20 + 6 * Math.sin(a)).toFixed(2) + '" x2="' + (20 + 13 * Math.cos(a)).toFixed(2) + '" y2="' + (20 + 13 * Math.sin(a)).toFixed(2) + '"/></svg>';
  }
  // HERESY 3570: a name of one long word may break in two under its knob («Rück-kopplung», «Пано-рама»): before a consonant with a vowel after it, the nearest to the middle
  function soft(w) {
    return String(w).replace(/[\p{L}]{8,}/gu, function (x) {
      var m = x.length / 2, at = 0;
      for (var i = 2; i < x.length - 2; i++) if (!VOWEL.test(x[i]) && VOWEL.test(x[i + 1]) && (!at || Math.abs(i - m) < Math.abs(at - m))) at = i;
      return at ? x.slice(0, at) + "\u00ad" + x.slice(at) : x;
    });
  }
  var VOWEL = /[aeiouyäöüáéíóúàèìòùâêîôûãõаеёиоуыэюяіїєўαεηιουωάέήίόύώ]/i;
  function knob(kt, n, k, opt) {
    opt = opt || {};
    var p = P[k], v = get(kt, n, k), lab = tr(opt.lab || p.lab);
    return '<div class="kn' + (opt.small ? " kn-s" : "") + '" role="slider" tabindex="0" data-kt="' + kt + '" data-n="' + esc(n) + '" data-k="' + k + '" aria-label="' + esc(lab) +
      '" aria-valuemin="' + p.min + '" aria-valuemax="' + p.max + '" aria-valuenow="' + v + '" aria-valuetext="' + esc(p.fmt(v)) + '" data-tip-head="' + esc(lab) + '" data-tip="' + esc(tr(p.tip)) + '">' +
      knobSvg(p, toPos(p, v)) + '<span class="kn-lab' + (String(lab).length > 5 ? " is-long" : "") + '">' + esc(soft(lab)) + '</span><output class="kn-out mono">' + esc(p.fmt(v)) + "</output></div>";
  }
  function paintKnob(el) {
    var p = P[el.dataset.k], v = get(el.dataset.kt, el.dataset.n, el.dataset.k);
    if (v == null) return;
    var svg = el.querySelector("svg");
    if (svg) svg.outerHTML = knobSvg(p, toPos(p, v));
    var o = el.querySelector(".kn-out");
    if (o) o.textContent = p.fmt(v);
    el.setAttribute("aria-valuenow", v); el.setAttribute("aria-valuetext", p.fmt(v));
  }
  // ---- a fader: dB on the same scale as its meter (heresy-mixer.js taper), the meter's two sides beside it
  var TICKS = [12, 6, 0, -6, -12, -24, -40, -60];
  function fader(kt, n, k, lo, hi, meterKey) {
    var M = K(), v = get(kt, n, k), p0 = M.taper(lo), p1 = M.taper(hi), at = (M.taper(v) - p0) / (p1 - p0);
    return '<div class="fd" data-kt="' + kt + '" data-n="' + esc(n) + '" data-k="' + k + '" data-lo="' + lo + '" data-hi="' + hi + '">' +
      '<div class="fd-scale" aria-hidden="true">' + TICKS.filter(function (t) { return t >= lo && t <= hi; }).map(function (t) {
        return '<span style="bottom:' + (((M.taper(t) - p0) / (p1 - p0)) * 100).toFixed(1) + '%">' + (t > 0 ? "+" : "") + minus(t) + "</span>"; }).join("") + "</div>" +
      '<div class="fd-track" role="slider" tabindex="0" aria-label="' + esc(tr("Level")) + '" aria-valuemin="' + lo + '" aria-valuemax="' + hi + '" aria-valuenow="' + v + '" aria-valuetext="' + esc(fdb(v)) +
        '" data-tip="' + esc(tr("The level: drag (Shift finer), the wheel or the arrows; a double-click puts it back at 0 dB")) + '"><i class="fd-cap" style="bottom:' + (at * 100).toFixed(2) + '%"></i></div>' +
      '<div class="fd-meter" data-meter="' + esc(meterKey) + '" aria-hidden="true"><i class="fd-rms"></i><i class="fd-pk"></i><i class="fd-rms"></i><i class="fd-pk"></i><b></b><b></b></div></div>';
  }
  function faderValue(el, v) {
    var M = K(), lo = +el.dataset.lo, hi = +el.dataset.hi, p0 = M.taper(lo), p1 = M.taper(hi);
    var cap = el.querySelector(".fd-cap"), track = el.querySelector(".fd-track");
    if (cap) cap.style.bottom = (((M.taper(v) - p0) / (p1 - p0)) * 100).toFixed(2) + "%";
    if (track) { track.setAttribute("aria-valuenow", v); track.setAttribute("aria-valuetext", fdb(v)); }
  }

  // ---- the console: the strips, the returns, the master
  function icon(n, alt) { return window.HeresyIcons ? window.HeresyIcons.ui(n) : alt; }
  function stripHtml(n) {
    var M = K(), s = M.strip(n), eqOn = s.eq && s.eq.on && s.eq.bands.some(function (b) { return b.enabled !== false; }), compOn = s.comp && s.comp.on, gateOn = s.gate && s.gate.on;   // 1760
    return '<div class="mc-strip' + (C.sel === n ? " is-sel" : "") + (M.audible(n) ? "" : " is-quiet") + '" data-n="' + esc(n) + '" style="--mc-hue:' + M.hue(n) + '">' +
      '<button type="button" class="mc-name" data-act="select" translate="no" data-tip="' + esc(M.title(n) + " \u00b7 " + tr("Its devices: input, EQ, compressor, output")) + '">' + esc(M.title(n)) + "</button>" +
      '<div class="mc-ins">' +
        '<button type="button" class="mc-slot' + (eqOn ? " is-on" : "") + '" data-act="eq" data-tip="' + esc(tr("The EQ: up to eight bands, drawn over the strip's own sound")) + '"><span>EQ</span><canvas class="mc-eqmini" width="60" height="18"></canvas></button>' +
        '<button type="button" class="mc-slot' + (gateOn ? " is-on" : "") + '" data-act="gate" data-tip="' + esc(tr("The gate: what it takes away between the phrases as it plays")) + '"><span>' + esc(tr("Gate")) + '</span><span class="mc-gr mc-ggr"><i></i></span></button>' +   // HERESY 1760
        '<button type="button" class="mc-slot' + (compOn ? " is-on" : "") + '" data-act="comp" data-tip="' + esc(tr("The compressor: its reduction as it plays")) + '"><span>' + esc(tr("Comp")) + '</span><span class="mc-gr"><i></i></span></button>' +
      "</div>" +
      '<div class="mc-row">' + knob("s", n, "reverb", { small: true }) + knob("s", n, "delay", { small: true }) + "</div>" +
      '<div class="mc-row">' + knob("s", n, "width", { small: true }) + knob("s", n, "pan", { small: true }) + "</div>" +
      '<div class="mc-btns">' +
        '<button type="button" class="mx-ms' + (s.invert ? " is-on" : "") + '" data-act="invert" aria-pressed="' + s.invert + '" data-tip="' + esc(tr("Polarity: the strip upside down")) + '">Ø</button>' +
        '<button type="button" class="mx-ms' + (s.mute ? " is-on" : "") + '" data-act="mute" aria-pressed="' + s.mute + '" data-tip="' + esc(tr("Mute")) + '">M</button>' +
        '<button type="button" class="mx-ms mx-solo' + (s.solo ? " is-on" : "") + '" data-act="solo" aria-pressed="' + s.solo + '" data-tip="' + esc(tr("Solo: only the soloed lanes are heard")) + '">S</button></div>' +
      fader("s", n, "gain_db", -60, 12, n) +
      '<div class="mc-read"><output class="mc-db mono">' + esc(fdb(s.gain_db)) + '</output><button type="button" class="mc-pk mono" data-act="peaks" data-meter-max="' + esc(n) + '" data-tip="' +
        esc(tr("The loudest peak since it was last cleared; a click clears every strip's")) + '">−∞</button></div></div>';
  }
  function vcaHtml(x) {                              // HERESY 1543: a VCA: no sound of its own, its fader adds to its members'
    var M = K(), n = "@" + x.id;
    return '<div class="mc-strip mc-vca' + (C.sel === n ? " is-sel" : "") + '" data-n="' + esc(n) + '">' +
      '<button type="button" class="mc-name" data-act="select" translate="no" data-tip="' + esc(x.name + " \u00b7 " + tr("A VCA: its fader adds its dB to each member's, M mutes them, S solos them; its devices name it and choose its members")) + '">' + esc(x.name) + "</button>" +
      '<div class="mc-ins mc-vca-mid"><span class="mc-vca-n mono" translate="no">' + esc(String(x.members.length)) + '</span><span class="row-hint">' + esc(tr("members")) + "</span>" +
        '<span class="mc-vca-who" translate="no">' + x.members.map(function (y) { return '<i style="--mc-hue:' + M.hue(y) + '"></i>'; }).join("") + "</span></div>" +
      '<div class="mc-btns"><button type="button" class="mx-ms' + (x.mute ? " is-on" : "") + '" data-act="gmute" aria-pressed="' + x.mute + '" data-tip="' + esc(tr("Mute its members")) + '">M</button>' +
        '<button type="button" class="mx-ms mx-solo' + (x.solo ? " is-on" : "") + '" data-act="gsolo" aria-pressed="' + x.solo + '" data-tip="' + esc(tr("Solo its members")) + '">S</button></div>' +
      fader("g", n, "gain_db", -60, 12, "") +
      '<div class="mc-read"><output class="mc-db mono">' + esc(fdb(x.gain_db)) + "</output></div></div>";
  }
  function busHtml(x) {                              // HERESY 1563: an audio bus: its members' sum through a strip's own chain
    var M = K(), n = "%" + x.id, s = M.strip(n), eqOn = s.eq && s.eq.on && s.eq.bands.some(function (b) { return b.enabled !== false; }), compOn = s.comp && s.comp.on;
    return '<div class="mc-strip mc-bus' + (C.sel === n ? " is-sel" : "") + (s.mute ? " is-quiet" : "") + '" data-n="' + esc(n) + '">' +
      '<button type="button" class="mc-name" data-act="select" translate="no" data-tip="' + esc(x.name + " \u00b7 " + tr("An audio bus: its members' sound summed and run through its own EQ, compressor, fader, width and pan into the master; its devices choose its members")) + '">' + esc(x.name) + "</button>" +
      '<div class="mc-ins">' +
        '<button type="button" class="mc-slot' + (eqOn ? " is-on" : "") + '" data-act="eq" data-tip="' + esc(tr("The EQ: up to eight bands, drawn over the strip's own sound")) + '"><span>EQ</span><canvas class="mc-eqmini" width="60" height="18"></canvas></button>' +
        '<button type="button" class="mc-slot' + (compOn ? " is-on" : "") + '" data-act="comp" data-tip="' + esc(tr("The compressor: its reduction as it plays")) + '"><span>' + esc(tr("Comp")) + '</span><span class="mc-gr"><i></i></span></button>' +
      "</div>" +
      '<div class="mc-ins mc-vca-mid"><span class="mc-vca-n mono" translate="no">' + esc(String(x.members.length)) + '</span><span class="row-hint">' + esc(tr("members")) + "</span>" +
        '<span class="mc-vca-who" translate="no">' + x.members.map(function (y) { return '<i style="--mc-hue:' + M.hue(y) + '"></i>'; }).join("") + "</span></div>" +
      '<div class="mc-row">' + knob("s", n, "width", { small: true }) + knob("s", n, "pan", { small: true }) + "</div>" +
      '<div class="mc-btns"><button type="button" class="mx-ms' + (s.mute ? " is-on" : "") + '" data-act="mute" aria-pressed="' + s.mute + '" data-tip="' + esc(tr("Mute the bus: its members are not heard")) + '">M</button></div>' +
      fader("s", n, "gain_db", -60, 12, n) +
      '<div class="mc-read"><output class="mc-db mono">' + esc(fdb(s.gain_db)) + '</output><button type="button" class="mc-pk mono" data-act="peaks" data-meter-max="' + esc(n) + '">−∞</button></div></div>';
  }
  function subOf2(n) { return n && n.charAt(0) === "%" ? K().subs().filter(function (x) { return "%" + x.id === n; })[0] || null : null; }
  var PRESETS = [["room", "1.2 s"], ["plate", "1.6 s"], ["hall", "2.4 s"]];
  function returnHtml(bus) {
    var M = K(), b = M.S.buses[bus], key = bus === "reverb" ? "~room" : "~delay";
    var mid = bus === "reverb"
      ? '<div class="mc-chips" role="group" aria-label="' + esc(tr("Room")) + '">' + PRESETS.map(function (p) {
          return '<button type="button" class="mc-chip' + (b.preset === p[0] ? " is-on" : "") + '" data-act="preset" data-v="' + p[0] + '" aria-pressed="' + (b.preset === p[0]) + '" data-tip="' + esc(tr("Its decay to −60 dB") + ": " + p[1]) + '">' + esc(tr(p[0])) + "</button>"; }).join("") + "</div>"
      : '<div class="mc-row">' + knob("b", "", "delay.time_ms", { small: true }) + "</div>" +
        '<div class="mc-row">' + knob("b", "", "delay.feedback", { small: true }) + knob("b", "", "delay.lowpass_hz", { small: true }) + "</div>";
    return '<div class="mc-strip mc-ret" data-bus="' + bus + '" data-n="' + key + '">' +
      '<button type="button" class="mc-name" data-act="select" data-tip="' + esc(tr(bus === "reverb" ? "The room: Plenio's convolution, the impulse the mix on Forge uses" : "The delay: Plenio's echoes, each through a low-pass")) + '">' + esc(tr(bus === "reverb" ? "Room" : "Delay")) + "</button>" +
      '<div class="mc-ins mc-ret-mid">' + mid + "</div>" +
      '<div class="mc-btns"><button type="button" class="mx-ms' + (b.mute ? " is-on" : "") + '" data-act="bmute" aria-pressed="' + b.mute + '" data-tip="' + esc(tr("Mute the return")) + '">M</button></div>' +
      fader("b", "", bus + ".return_db", -60, 6, key) +
      '<div class="mc-read"><output class="mc-db mono">' + esc(fdb(b.return_db)) + '</output><button type="button" class="mc-pk mono" data-act="peaks" data-meter-max="' + key + '">−∞</button></div></div>';
  }
  function masterHtml() {
    var M = K();
    var ms = M.strip("*"), eqOn = ms.eq && ms.eq.on && ms.eq.bands.some(function (b) { return b.enabled !== false; });
    return '<div class="mc-strip mc-master" data-n="*">' +
      '<button type="button" class="mc-name" data-act="select" data-tip="' + esc(tr("The master: everything heard, as the mix on Forge will be before its peak is kept under −0.3 dBFS")) + '">' + esc(tr("Master")) + "</button>" +
      '<div class="mc-ins mc-mins">' +                 // HERESY 1544: its chain
        '<button type="button" class="mc-slot' + (eqOn ? " is-on" : "") + '" data-act="eq" data-tip="' + esc(tr("The master's EQ: up to eight bands, before its compressor")) + '"><span>EQ</span><canvas class="mc-eqmini" width="60" height="18"></canvas></button>' +
        '<button type="button" class="mc-slot' + (ms.comp && ms.comp.on ? " is-on" : "") + '" data-act="comp" data-tip="' + esc(tr("The master's compressor: its reduction as it plays")) + '"><span>' + esc(tr("Comp")) + '</span><span class="mc-gr"><i></i></span></button>' +
        '<button type="button" class="mc-slot' + (ms.limit && ms.limit.on ? " is-on" : "") + '" data-act="lim" data-tip="' + esc(tr("The master's limiter, last before the fader: its reduction as it plays")) + '"><span>' + esc(tr("Lim")) + '</span><span class="mc-gr mc-lgr"><i></i></span></button>' +
      "</div>" +
      '<div class="mc-loud" data-tip="' + esc(tr("Loudness by BS.1770 as it plays: momentary (0.4 s), short-term (3 s), integrated since play was pressed; the true peak 4× interpolated; the sides' correlation (+1 mono, 0 wide, −1 out of phase)")) + '">' +
        '<div><span>M</span><output class="mono" data-loud="m">—</output></div><div><span>S</span><output class="mono" data-loud="s">—</output></div>' +
        '<div><span>I</span><output class="mono" data-loud="i">—</output></div><div><span>TP</span><output class="mono" data-loud="tp">—</output></div>' +
        '<div class="mc-lra" data-tip="' + esc(tr("The loudness range since play, by EBU Tech 3342: how far the song's short-term loudness moves, its quietest 10 % and its loudest 5 % left out; the mix on Forge says its own")) + '"><span>LRA</span><output class="mono" data-loud="lra">—</output></div>' +   // HERESY 1763: in the devices
        '<div class="mc-lra" data-tip="' + esc(tr("Peak to loudness: the true peak over the integrated loudness since play; the smaller, the more squashed the song")) + '"><span>PLR</span><output class="mono" data-loud="plr">—</output></div>' +
        targetHtml() +                                 // HERESY 2013
        '<div class="mc-corr" aria-hidden="true"><i></i></div><span class="mc-corr-lab"><span>−1</span><span>0</span><span>+1</span></span>' +
        '<button type="button" class="btn ghost small" data-act="loudreset" data-tip="' + esc(tr("Clear the loudness, the true peak and every peak held")) + '">' + icon("refresh", "↺") + "</button></div>" +
      '<div class="mc-btns mc-mon" role="group" aria-label="' + esc(tr("Monitor")) + '">' + [["mono", "Mono", "Listen in mono, never in the mix: the two sides summed, as one speaker hears it"], ["dim", "Dim", "Listen 20 dB lower, never in the mix"]].map(function (x) {   // HERESY 1536
        var on = !!M.monitor()[x[0]]; return '<button type="button" class="mx-ms mc-monb' + (on ? " is-on" : "") + '" data-act="mon" data-v="' + x[0] + '" aria-pressed="' + on + '" data-tip="' + esc(tr(x[2])) + '">' + esc(tr(x[1])) + "</button>"; }).join("") + "</div>" +
      // HERESY 2865: how the DAW plays, Live in the browser or rendered on Forge; kept in this browser
      '<div class="mc-btns mc-way" role="radiogroup" aria-label="' + esc(tr("How the DAW plays")) + '">' + [["live", "Live", "Live in this browser: every knob heard at once, through the browser's audio with larger buffers. Remembered in this browser"],
        ["forge", "Forge", "Rendered on Forge by the mix's own code, in pieces from the playhead, and played as a file: nothing in the browser between the sound and the speakers. A change is heard a second or two later. Remembered in this browser"]].map(function (x) {
        var on = (M.way ? M.way() : "live") === x[0]; return '<button type="button" class="mx-ms mc-wayb' + (on ? " is-on" : "") + '" role="radio" data-act="way" data-v="' + x[0] + '" aria-checked="' + on + '" data-tip="' + esc(tr(x[2])) + '">' + esc(tr(x[1])) + "</button>"; }).join("") + "</div>" +
      fader("b", "", "master.gain_db", -24, 12, "*") +
      '<div class="mc-read"><output class="mc-db mono">' + esc(fdb(M.S.buses.master.gain_db)) + '</output><button type="button" class="mc-pk mono" data-act="peaks" data-meter-max="*">−∞</button></div></div>';
  }
  function fitNames(dock) {                          // HERESY 1764: a strip's name whole: 12 px if it fits, else 11 and 10, else two lines at 10 in the same height
    Array.prototype.forEach.call(dock.querySelectorAll(".mc .mc-name"), function (b) {
      if (b.scrollWidth <= b.clientWidth) return;
      b.style.lineHeight = "15px";                    // the one line's height kept as it shrinks
      for (var px = 11; px >= 10; px--) { b.style.fontSize = px + "px"; if (b.scrollWidth <= b.clientWidth) return; }
      b.style.fontSize = ""; b.style.lineHeight = ""; b.classList.add("is-two");
    });
  }
  // HERESY 2203 (1797's finding, 25.10.2026): painted with the DAW's drawer shut the console measured 0 px, and over the whole window the lanes
  // kept their height while the console stood under the window's edge. Its height is written only when it has one, and written again whenever
  // it changes (its drawer opened, the whole window, a tab of another height), by a watch on the console the mixer painted last
  var dockHWatch = null, dockHEl = null;
  function dockHSet(dock) {
    var panel = $("dawPanel"), h = dock.offsetHeight;
    if (!panel || POPW || !h || dock !== document.getElementById("mxDock")) return;
    if (panel.style.getPropertyValue("--mx-dock-h") !== h + "px") panel.style.setProperty("--mx-dock-h", h + "px");
  }
  function dockH(dock) {
    dockHSet(dock);
    if (!window.ResizeObserver || POPW || dockHEl === dock) return;
    if (!dockHWatch) dockHWatch = new ResizeObserver(function () { if (dockHEl) dockHSet(dockHEl); });
    if (dockHEl) dockHWatch.unobserve(dockHEl);
    dockHEl = dock; dockHWatch.observe(dock);
  }
  function paint() {
    if (POPW) { var inPage = document.getElementById("mxDock"); if (inPage && inPage.hidden) popClose(); }   // HERESY 1983: the console turned off: its window goes
    var dock = dockEl(), M = K();
    if (!dock || !M || !M.info()) return;
    var panel = $("dawPanel");
    if (panel) panel.classList.toggle("has-dock", !POPW && !dock.hidden);
    dockPlace();                                     // HERESY 1967
    if (dock.hidden) return;
    var ns = M.names();
    if (C.sel && C.sel !== "*" && C.sel !== "~room" && C.sel !== "~delay" && ns.indexOf(C.sel) < 0 && !grp(C.sel) && !subOf2(C.sel)) C.sel = "";   // 1543: a VCA; 1563: a bus
    var tabs = '<div class="mc-tabs" role="tablist" data-tip="' + esc(tr("Knobs: drag up and down, Shift finer, a double-click back to where it was; a click on a number, or a digit, to type one")) + '">' +
      '<button type="button" role="tab" class="mc-tab' + (C.tab === "mixer" ? " is-on" : "") + '" aria-selected="' + (C.tab === "mixer") + '" data-act="tab" data-v="mixer">' + esc(tr("Console")) + "</button>" +
      '<button type="button" role="tab" class="mc-tab' + (C.tab === "devices" ? " is-on" : "") + '" aria-selected="' + (C.tab === "devices") + '" data-act="tab" data-v="devices"' + (C.sel ? "" : " disabled") + ">" +
        esc(tr("Devices")) + (C.sel ? ' · <b translate="no">' + esc(selTitle()) + "</b>" : "") + "</button>" +
      '<button type="button" role="tab" class="mc-tab' + (C.tab === "mixes" ? " is-on" : "") + '" aria-selected="' + (C.tab === "mixes") + '" data-act="tab" data-v="mixes">' +   // HERESY 1533
        esc(tr("Mixes")) + (M.mixes.list().length ? " \u00b7 " + M.mixes.list().length : "") + "</button>" +
      '<span class="row-hint mc-how">' + esc(tr("Knobs: drag up and down, Shift finer, a double-click back to where it was; a click on a number, or a digit, to type one")) + "</span>" +   // HERESY 1758
      // HERESY 1967: where it stands
      '<span class="mc-dockmode" role="group" aria-label="' + esc(tr("Where the console stands")) + '">' + [["pin", "Docked", "On the right, a column of its own beside the lanes"],
        ["hover", "On hover", "A strip at the right edge: the pointer on it slides the console out over the lanes, away again when it leaves"],
        ["float", "Floating", "A panel of its own, moved by this row; it stays with the page and hides with its room"],
        ["window", "In a window", "A window of its own, to carry to another monitor; closed, the console is back where it stood"]].map(function (m) {   // HERESY 1983
        var on = POPW ? m[0] === "window" : dockMode() === m[0];
        if (m[0] === "window") {                     // HERESY 2900: the detach a small icon; greyed with one screen, its tip says why
          var one = !POPW && window.HeresyScreens && window.HeresyScreens.many() === false;
          return '<button type="button" class="mc-tab mc-dm mc-detach' + (on ? " is-on" : "") + '" data-act="dockmode" data-v="window" aria-pressed="' + on + '" aria-label="' + esc(tr(m[1])) +
            '" data-tip="' + esc(tr(one ? "One screen: the console stays in the page. With a second screen it opens there in a window of its own" : m[2])) + '"' + (one ? " disabled" : "") + ">" + icon("monitor-up", esc(tr(m[1]))) + "</button>";
        }
        return '<button type="button" class="mc-tab mc-dm' + (on ? " is-on" : "") + '" data-act="dockmode" data-v="' + m[0] + '" aria-pressed="' + (dockMode() === m[0]) + '" data-tip="' + esc(tr(m[2])) + '">' + esc(tr(m[1])) + "</button>"; }).join("") + "</span></div>";
    var body = C.tab === "mixes" ? mixesHtml() : C.tab === "devices" && C.sel ? devicesHtml(C.sel)
      : '<div class="mc" role="group" aria-label="' + esc(tr("Console")) + '">' + ns.map(stripHtml).join("") + '<span class="mc-gap"></span>' +
        M.groups().map(vcaHtml).join("") +             // HERESY 1543: the VCAs, then the way to add one
        '<button type="button" class="mc-addvca" data-act="addvca"' + (M.groups().length >= 16 ? " disabled" : "") + ' data-tip="' + esc(tr("A VCA: one fader over a group of strips (the strip picked its first member)")) + '">+ VCA</button>' +
        M.subs().map(busHtml).join("") +              // HERESY 1563: the audio buses, then the way to add one
        '<button type="button" class="mc-addvca mc-addbus" data-act="addbus"' + (M.subs().length >= 8 ? " disabled" : "") + ' data-tip="' + esc(tr("An audio bus: the strips you choose summed and run through one chain of their own (the strip picked its first member)")) + '">+ ' + esc(tr("Bus")) + "</button>" +
        '<span class="mc-gap"></span>' + returnHtml("reverb") + returnHtml("delay") + masterHtml() + "</div>";
    dock.innerHTML = tabs + body;
    fitNames(dock);                                   // HERESY 1764
    dockH(dock);                                      // full screen: the lanes share what is left above it (2203: measured when it has a height)
    ns.forEach(eqMini); eqMini("*");                   // HERESY 1544
    M.subs().forEach(function (x) { eqMini("%" + x.id); });   // HERESY 1563
    if (C.tab === "devices" && C.sel) { drawEq(); drawComp(); }
    frame(true);
    if (POPW) fitPop();                               // HERESY 1987, 2900: by the size it needs
  }
  // HERESY 1533: the mixes of this set, kept on Forge beside its stems
  function when(ms) { var d = new Date(ms), z = function (n) { return (n < 10 ? "0" : "") + n; }; return z(d.getDate()) + "." + z(d.getMonth() + 1) + " " + z(d.getHours()) + ":" + z(d.getMinutes()); }
  function mixesHtml() {
    var M = K(), list = M.mixes.list().slice().reverse(), lab = M.mixes.lab();
    var kept = lab.broken ? '<p class="row-hint mm-kept is-bad">' + esc(tr("The mixes file of this set could not be read: it is set aside, as it was, when the next mix is kept")) + "</p>"
      : lab.err ? '<p class="row-hint mm-kept is-bad">' + esc(tr("Not kept on Forge")) + ": " + esc(lab.err) + "</p>"
      : lab.saved ? '<p class="row-hint mm-kept">' + esc(tr("Kept on Forge as you set it")) + " \u00b7 " + esc(when(lab.saved)) + "</p>" : "";
    return '<div class="mm"><p class="row-hint">' + esc(tr("The mixes of this set, kept on Forge beside its stems: the one you are setting follows you to any browser; the named ones come back with a click (and Undo)")) + "</p>" +
      '<div class="mm-save"><input type="text" class="mm-name" maxlength="80" placeholder="' + esc(tr("A name for this mix")) + '" aria-label="' + esc(tr("A name for this mix")) + '" />' +
      '<button type="button" class="btn primary small" data-act="msave">' + esc(tr("Save as")) + "</button></div>" + kept +
      (list.length ? '<div class="mm-list">' + list.map(function (x) {
        return '<div class="mm-row"><button type="button" class="mc-chip" data-act="mload" data-v="' + esc(x.name) + '" translate="no">' + esc(x.name) + '</button><span class="mono row-hint">' + esc(when((x.saved || 0) * 1000)) + "</span>" +
          '<button type="button" class="mx-ms" data-act="mdel" data-v="' + esc(x.name) + '" aria-label="' + esc(tr("Delete")) + '" data-tip="' + esc(tr("Delete")) + '">\u2715</button></div>'; }).join("") + "</div>"
        : '<p class="row-hint">' + esc(tr("No mixes kept by name yet: name the one you hear and save it")) + "</p>") + "</div>";
  }
  function selTitle() { var M = K(), gx = grp(C.sel), bx = subOf2(C.sel); if (bx) return bx.name; return gx ? gx.name : C.sel === "*" ? tr("Master") : C.sel === "~room" ? tr("Room") : C.sel === "~delay" ? tr("Delay") : M.title(C.sel); }

  // ---- the devices of the strip picked
  var TYPES = [["peak", "Bell"], ["low_shelf", "Low shelf"], ["high_shelf", "High shelf"], ["highpass", "Low cut"], ["lowpass", "High cut"], ["notch", "Notch"]];
  var COMP_PRESETS = [["Gentle", { threshold_db: -18, ratio: 2, attack_ms: 20, release_ms: 200, knee_db: 6, makeup_db: 1 }],
                      ["Voice", { threshold_db: -24, ratio: 3, attack_ms: 8, release_ms: 120, knee_db: 6, makeup_db: 3 }],
                      ["Punch", { threshold_db: -20, ratio: 4, attack_ms: 30, release_ms: 100, knee_db: 3, makeup_db: 2 }],
                      ["Glue", { threshold_db: -14, ratio: 1.5, attack_ms: 30, release_ms: 300, knee_db: 10, makeup_db: 0.5 }],
                      ["Squash", { threshold_db: -32, ratio: 8, attack_ms: 2, release_ms: 80, knee_db: 0, makeup_db: 8 }],
                      ["Parallel", { threshold_db: -30, ratio: 6, attack_ms: 5, release_ms: 120, knee_db: 0, makeup_db: 8, mix: 0.4 }]];   // HERESY 1759
  function card(cls, title, on, body, act) {
    return '<section class="dv-card ' + cls + '"><header>' + (act ? '<button type="button" class="mc-power' + (on ? " is-on" : "") + '" data-act="' + act + '" aria-pressed="' + !!on + '" data-tip="' + esc(tr("On and off: heard at once")) + '">' + POWER + "</button>" : "") +
      "<b>" + esc(title) + "</b></header>" + body + "</section>";
  }
  var POWER = '<svg viewBox="0 0 16 16" width="13" height="13" aria-hidden="true"><path d="M8 2v6M4.6 4.2a5 5 0 1 0 6.8 0" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/></svg>';
  // HERESY 1561: inserts: a strip's version through a processor on Forge, the result its new version; the master printed through the gateway
  var CHARS = [["tape", "Tape"], ["console", "Console"], ["tube", "Tube"], ["transformer", "Transformer"], ["vinyl", "Vinyl"]];
  var INS = { plugins: null, run: {}, timer: 0, orch: {}, mode: {} };   // HERESY 1885: the orchestra's offer a stem, its mode a strip
  function dawNext() {                               // HERESY 3172: the one switch (app.js window.ruachDawNext); 3176: on, /lab/plugins?next=1
    if (window.ruachDawNext) return window.ruachDawNext();
    try { return localStorage.getItem("yue2.daw.next") === "1"; } catch (e) { return false; }
  }
  function insPlugins() {                            // HERESY 3184: the list kept for the switch it was asked under; the switch moved, it is asked again
    var nx = !!dawNext();
    if ((INS.plugins && INS.plNext === nx) || !window.fetch) return;
    INS.plugins = []; INS.all = null; INS.plNext = nx;
    var ask = INS.plAsk = (INS.plAsk || 0) + 1;
    fetch("/lab/plugins" + (nx ? "?next=1" : ""), { priority: "low" }).then(function (r) { return r.ok ? r.json() : { plugins: [] }; }).then(function (d) {
      if (ask !== INS.plAsk) return;                 // a later ask (the switch moved meanwhile) answers instead
      var out = [];
      INS.all = (d.plugins || []).filter(function (pl) { return !window.HeresyPro || window.HeresyPro.keep(pl); });   // HERESY 3122: every step, for the chains
      (d.plugins || []).filter(function (pl) { return !window.HeresyPro || window.HeresyPro.keep(pl); }).forEach(function (pl) { (pl.steps || []).forEach(function (st) {   // HERESY 1599
        if (st.input === "file" && !(pl.builtin && (st.id === "report" || st.id === "match" || st.id === "vst"))) out.push({ pid: pl.id, sid: st.id, label: st.label, builtin: !!pl.builtin });
      }); });
      INS.plugins = out;
      if (out.length) paint();
    }).catch(function () { /* no lab: the gateway alone */ });
  }
  function insSay(n) {
    var r = INS.run[n];
    if (!r) return "";
    var el = Math.round((Date.now() - r.t0) / 1000), clock = el >= 60 ? Math.floor(el / 60) + ":" + ("0" + (el % 60)).slice(-2) : el + " s";
    return r.err ? "\u2715 " + r.label + ": " + r.err : r.done ? "\u2713 " + r.label + ": " + tr("the strip plays it") : r.label + "\u2026 " + clock;
  }
  function insHtml(n) {
    insPlugins();
    var r = INS.run[n], busy = !!(r && !r.done);
    return '<div class="dv-sub" data-tip="' + esc(tr("Insert: the strip's version as it plays, through a processor on Forge; what comes back is the strip's new version, heard as it will be rendered. Its versions keep the way back")) + '">' + esc(tr("Insert")) + "</div>" +
      '<div class="mc-chips dv-ins" role="group" aria-label="' + esc(tr("Digital Gateway")) + '"><span class="dv-ins-k">' + esc(tr("Digital Gateway")) + "</span>" + CHARS.map(function (c) {
        return '<button type="button" class="mc-chip" data-act="insgate" data-v="' + c[0] + '"' + (busy ? " disabled" : "") + ">" + esc(tr(c[1])) + "</button>"; }).join("") + "</div>" +
      ((INS.plugins || []).length ? '<div class="mc-chips dv-ins" role="group">' + INS.plugins.map(function (p) {
        return '<button type="button" class="mc-chip" data-act="insplug" data-v="' + esc(p.pid + "|" + p.sid) + '"' + (p.builtin ? "" : ' translate="no"') + (busy ? " disabled" : "") + ">" + esc(p.label) + "</button>"; }).join("") + "</div>" : "") +
      orchHtml(n, busy) +
      '<p class="row-hint dv-ins-say" data-ins="' + esc(n) + '"' + (r && r.err ? ' style="color:var(--bad,#c33)"' : "") + ">" + esc(insSay(n)) + "</p>";
  }
  function insTick() {
    clearTimeout(INS.timer);
    var any = false;
    Object.keys(INS.run).forEach(function (n) {
      var el = D().querySelector('#mxDock .dv-ins-say[data-ins="' + n + '"]');
      if (el) el.textContent = insSay(n);
      if (!INS.run[n].done) any = true;
    });
    if (any) INS.timer = setTimeout(insTick, 1000);
  }
  function runInsert(n, act, v) {
    var M = K(), take = M && M.S.take, src = M && M.versionOf(n);
    if (!take || !src || (INS.run[n] && !INS.run[n].done)) return;
    var url, body, label;
    if (act === "insgate") {
      url = "/lab/gate"; body = { name: take.name, source: src, params: { character: v } };
      label = tr("Digital Gateway") + " \u00b7 " + tr((CHARS.filter(function (c) { return c[0] === v; })[0] || [v, v])[1]);
    } else {
      var pp = v.split("|"), pl = (INS.plugins || []).filter(function (x) { return x.pid === pp[0] && x.sid === pp[1]; })[0];
      url = "/lab/plugin/run"; body = { name: take.name, source: src, plugin: pp[0], step: pp[1], params: {} };
      label = pl ? (pl.builtin ? tr(pl.label) : pl.label) : pp[1];
    }
    var run = INS.run[n] = { label: label, t0: Date.now(), id: "", err: "", done: false };
    paint(); insTick();
    fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) })
      .then(function (r) { return r.json().then(function (b) { if (!r.ok) throw new Error(b.error || r.status); return b; }); })
      .then(function (job) { run.id = job.id; insWatch(n, take.name, run); if (window.HeresyDerived) window.HeresyDerived.refresh(); })
      .catch(function (e) { run.err = e.message || String(e); run.done = true; paint(); });
  }
  // HERESY 1885: the stem into MIDI (MuScriptor, its own instruments), its notes' strength from the stem, played by a sampled instrument on
  // Forge; what comes back is a version of the strip: instead of it, over it, or an octave away (the lab's orchestra.make_version)
  var ORCH_MODES = [["instead", "instead"], ["over", "over"], ["up", "an octave up"], ["down", "an octave down"]];
  var ORCH_STEMS = ["piano", "bass", "drums", "guitar", "winds", "other", "lead_vocal", "vocals"];
  function orchStem(n) {                             // HERESY 3118: a stem's own kind, or the family a MIDI part's lane says
    if (ORCH_STEMS.indexOf(n) >= 0) return n;
    var M = K(), st = M && M.info && (M.info().strips || []).filter(function (x) { return x.name === n; })[0];
    return st && st.family && ORCH_STEMS.indexOf(st.family) >= 0 ? st.family : "";
  }
  function orchHtml(n, busy) {
    var os = orchStem(n);
    if (!os) return "";
    if (INS.orch[n] === undefined && window.fetch) {
      INS.orch[n] = null;
      fetch("/lab/orchestra/suggest?stem=" + encodeURIComponent(os), { priority: "low" }).then(function (r) { return r.ok ? r.json() : { offer: [] }; })
        .then(function (d) { INS.orch[n] = d.offer || []; paint(); }).catch(function () { INS.orch[n] = []; });
    }
    var offer = INS.orch[n] || [], mode = INS.mode[n] || "instead";
    if (!offer.length) return "";
    return '<div class="mc-chips dv-ins dv-orch" role="group" aria-label="' + esc(tr("MIDI orchestra")) + '" data-tip="' +
      esc(tr("MIDI orchestra: the stem into MIDI with its own instruments, each note as strong as in the stem, played by a sampled instrument on Forge; what comes back is the strip's new version, instead of it, over it or an octave away")) +
      '"><span class="dv-ins-k">' + esc(tr("MIDI orchestra")) + "</span>" + ORCH_MODES.map(function (m) {
        var on = m[0] === mode;
        return '<button type="button" class="mc-chip' + (on ? " is-on" : "") + '" data-act="orchmode" data-v="' + m[0] + '" aria-pressed="' + on + '">' + esc(tr(m[1])) + "</button>"; }).join("") + "</div>" +
      '<div class="mc-chips dv-ins dv-orch" role="group">' + offer.map(function (o, k) {
        return '<button type="button" class="mc-chip" data-act="insorch" data-v="' + k + '"' + (o.instrument ? ' translate="no"' : "") + (busy ? " disabled" : "") + ">" +
          esc(o.instrument ? o.label : tr("By the map")) + "</button>"; }).join("") + "</div>";
  }
  function runOrchestra(n, k) {
    var M = K(), take = M && M.S.take, st = take && (M.info().strips || []).filter(function (x) { return x.name === n; })[0], o = (INS.orch[n] || [])[k];
    if (!take || !st || !o || (INS.run[n] && !INS.run[n].done)) return;
    var mode = INS.mode[n] || "instead", q = { name: take.name, source: st.path, mode: mode === "up" || mode === "down" ? "octave" : mode };
    if (q.mode === "octave") q.shift = mode === "up" ? 12 : -12;
    if (o.instrument) q.instrument = JSON.stringify(o.instrument);
    var run = INS.run[n] = { label: tr("MIDI orchestra") + " \u00b7 " + (o.instrument ? o.label : tr("By the map")), t0: Date.now(), id: "", err: "", done: false };
    paint(); insTick();
    fetch("/lab/orchestra/render?" + Object.keys(q).map(function (x) { return x + "=" + encodeURIComponent(q[x]); }).join("&") + window.HeresyJobs.by(true))
      .then(function (r) { return r.json().then(function (b) { if (!r.ok) throw new Error(b.error || r.status); return b; }); })
      .then(function (job) { run.id = job.id; insWatch(n, take.name, run); if (window.HeresyDerived) window.HeresyDerived.refresh(); })
      .catch(function (e) { run.err = e.message || String(e); run.done = true; paint(); });
  }
  function insWatch(n, name, run) {
    fetch("/lab/derived?name=" + encodeURIComponent(name), { priority: "low" }).then(function (r) { return r.json(); }).then(function (d) {
      var job = (d.running || []).filter(function (j) { return j.id === run.id; })[0], man = (d.derived || []).filter(function (m) { return m.id === run.id; })[0];
      if (window.HeresyJobs.stoppedIn(d, run.id)) { run.err = tr("Stopped"); run.done = true; paint(); return; }   // HERESY 3573
      if (job && (job.status === "failed" || job.status === "cancelled")) { run.err = job.error || job.status; run.done = true; paint(); return; }
      // HERESY 3457b (the audit of 16.12.2026): neither its job nor its version (stopped, or the lab restarted and forgot it): said after a few looks,
      // not waited on for ever with the strip's next run held
      run.gone = !job && !man ? (run.gone || 0) + 1 : 0;
      if (run.gone >= 3) { run.err = tr("its job is gone (the lab restarted or it was stopped): run it again"); run.done = true; paint(); return; }
      if (!man) { setTimeout(function () { insWatch(n, name, run); }, 2000); return; }
      var f = (man.files || []).filter(function (x) { return x.kind !== "text" && x.kind !== "image" && /\.(flac|wav)$/i.test(x.path || x.file || ""); })[0];
      var path = f ? f.path || "derived/" + man.id + "/" + f.file : "";
      var M = K();
      if (window.HeresyDerived) window.HeresyDerived.refresh();
      M.refresh().then(function () {
        var st = (M.info().strips || []).filter(function (x) { return x.name === n; })[0];
        if (path && st && st.versions.some(function (x) { return x.path === path; })) { M.setVersion(n, path); run.done = true; }
        else { run.err = tr("it came back, but not as a version of this stem (another length or rate)"); run.done = true; }
        paint();
      });
    }).catch(function () { setTimeout(function () { insWatch(n, name, run); }, 4000); });
  }
  function printHtml() {
    return '<p class="row-hint">' + esc(tr("The mix as the DAW holds it (its versions, every knob) through the Digital Gateway on Forge: a branch in the tree, beside the DAW's own mixes")) + "</p>" +
      '<div class="mc-chips dv-ins" role="group">' + CHARS.map(function (c) { return '<button type="button" class="mc-chip" data-act="mprint" data-v="' + c[0] + '">' + esc(tr(c[1])) + "</button>"; }).join("") + "</div>" +
      '<p class="row-hint dv-print-say"></p>';
  }
  function runPrint(v) {
    var M = K(), take = M && M.S.take, say = D().querySelector("#mxDock .dv-print-say");
    if (!take || !M.S.set) return;
    var body = { name: take.name, pipeline: [{ step: "stems", set: M.S.set }, { step: "daw", mix: window.HeresyMixer.value(), versions: Object.assign({}, M.S.versions || {}) },
                                              { step: "gate", params: { character: v } }] };
    Object.keys(body.pipeline[1].versions).forEach(function (k2) { if (!/^derived\//.test(body.pipeline[1].versions[k2])) delete body.pipeline[1].versions[k2]; });
    fetch("/lab/chain", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) })
      .then(function (r) { return r.json().then(function (b) { if (!r.ok) throw new Error(b.error || r.status); return b; }); })
      .then(function () { if (say) say.textContent = tr("Started: the mix through the Digital Gateway; it lands in the tree"); },
            function (e) { if (say) say.textContent = "\u2715 " + (e.message || e); });
  }
  // HERESY 3122 (DAW Ф1 · 05, Viktor 28–29.11.2026: «самолично ты погонишь DAW ересь», «Жги свою DAW Ересь»): the Refiner's node chain as an insert. A lane,
  // a bus and the master each hold a chain of links: the Digital Gateway, the Refiner's steps on a file, the steps that work on one lane (the Voice tamer,
  // Voice attack and body, Amp (NAM), Bass under the kick on the bass), each with its bypass and its own settings as the Refiner's node shows them, its
  // defaults first; kept with the mix (Ctrl+Z, the mixes on Forge). Rendered on Forge by the chain runner (POST /lab/daw/insert), the lane gets one new
  // version, the way back its versions; rendered again it starts from the version the render was made from. A bus is bounced in place first (2316)
  // and its chain rendered on that lane; the master's chain is its Print (1561), the mix as the DAW holds it through the links, a branch in the tree.
  // Saved as a pipeline (a profile the Refiner's canvas opens); a pipeline of the canvas, or its way in hand, loaded into the slot. The knobs are not
  // live: a change is heard after the next render
  var CH = { run: {}, open: {}, note: {}, caps: null, pipes: null, pipesAsk: false, pipesOpen: {}, timer: 0, vst: null, vinfo: {}, vq: {}, vre: {}, vbig: {}, vwant: {}, vclip: null };   // HERESY 3262: vbig, a plugin whose state is too large to keep; vwant, links waiting for its state; vclip, a state copied   // HERESY 3248: vre, a plugin audited again (true while asked, the lab's words when refused)   // DAW Ф4 · 06: vst, vinfo, vq (the plugins here, their knobs, a knob looked for)
  var CH_HIDE = { stem: 1, lay: 1, voices: 1, which: 1 };   // a step on one lane: the lane is the insert's, never the step's own choice (HERESY 3264: Voice upscale's «which»)
  var CH_MAX = 12;
  function chTitle(key) { var c = K().insOf(key); return tr("Chain") + (c && c.name ? " \u00ab" + c.name + "\u00bb" : ""); }
  function chKind(key) { return key === "*" ? "master" : key.charAt(0) === "%" ? "bus" : "lane"; }
  function chStep(pid, sid) {
    var out = null;
    (INS.all || []).forEach(function (pl) { (pl.steps || []).forEach(function (st) { if (pl.id === pid && st.id === sid) out = { pid: pl.id, sid: st.id, builtin: !!pl.builtin, st: st }; }); });
    return out;
  }
  function chFits(st, kind, lane, builtin) {         // a step that can be a link here: it makes sound of the same length from one lane's sound
    if (builtin && st.id === "vupscale" && !dawNext()) return false;   // HERESY 3264: Voice upscale on a voice lane, dark until 2.2.0 (the step itself is 2.0's); the verifier's follow-up of 04.12: here, so neither the offer nor a pipeline or profile loaded (chFrom, chPipeList) puts it on a lane with the switch off
    if (st.group === "look" || st.realm === "reader") return false;   // a measure makes no sound; the Narrator's steps are for its takes
    if ((st.params || []).some(function (p) { return p.type === "file" && !p.blank; })) return false;   // a file chosen from the tree: the Refiner's own
    if (st.input === "file") return true;
    if (kind === "master") return false;               // the mix printed is one file, not a set
    return st.lane === true || (kind === "lane" && Array.isArray(st.lane) && st.lane.indexOf(lane) >= 0);
  }
  function chOffer(kind, lane) {
    var out = [];
    (INS.all || []).forEach(function (pl) { (pl.steps || []).forEach(function (st) {
      if (chFits(st, kind, lane, pl.builtin)) out.push({ pid: pl.id, sid: st.id, builtin: !!pl.builtin, st: st }); }); });
    return out;
  }
  function chGet(key) { var c = K().insOf(key); return c ? JSON.parse(JSON.stringify(c)) : { name: "", links: [] }; }
  function chChar(v) { return tr((CHARS.filter(function (c) { return c[0] === v; })[0] || ["", "Tape"])[1]); }
  function chName(l) {
    if (l.gate) return tr("Digital Gateway") + " · " + chChar((l.params || {}).character || "tape");
    var s = chStep(l.plugin, l.sid);
    return s ? (s.builtin ? tr(s.st.label) : s.st.label) : l.sid;
  }
  function chParams(s) { return s ? s.st.params.filter(function (p) { return !(s.st.input === "stems" && CH_HIDE[p.key]) && (p.type !== "text" || (s.builtin && s.sid === "nam" && p.key === "capture") || chIsVst(s, p)) && p.type !== "file"; }) : []; }
  function chIsVst(s, p) { return !!(s && s.builtin && s.sid === "vst" && (p.key === "plugin" || p.key === "state")); }   // DAW Ф4 · 06 (2.2.0): a plugin of the user's and its knobs
  function chVstAsk(url) {                           // DAW Ф4 · 06: a lab that fails says it failed, never «none here»
    return fetch(url, { priority: "low" }).then(function (r) {
      return r.json().then(function (b) { if (!r.ok) throw new Error(b.error || "HTTP " + r.status); return b; }, function () { throw new Error("HTTP " + r.status); });
    });
  }
  function chVstLoad() {                             // the plugins here with their audit (GET /lab/vst/plugins), once a page
    if (CH.vst !== null || !window.fetch) return;
    CH.vst = false; CH.vstErr = "";
    chVstAsk("/lab/vst/plugins").then(function (b) { CH.vst = b.plugins || []; paint(); }, function (e) { CH.vst = []; CH.vstErr = (e && e.message) || String(e); paint(); });
  }
  function chVstInfo(name) {                         // one plugin's knobs, read by the lab in the plugin's own sandboxed process (GET /lab/vst/info), kept a page
    if (!name || !window.fetch) return null;
    if (CH.vinfo[name] !== undefined) return CH.vinfo[name];
    CH.vinfo[name] = false;
    chVstAsk("/lab/vst/info?plugin=" + encodeURIComponent(name)).then(function (b) { CH.vinfo[name] = b; chVstWanted(name); paint(); }, function (e) { CH.vinfo[name] = { err: (e && e.message) || String(e) }; delete CH.vwant[name]; paint(); });
    return false;
  }
  // HERESY 3262 (3199 kept only the knobs): a link keeps the plugin's own state beside them, {"values": {…}, "raw": "z:…"} (the lab packs it: zlib, then
  // base64), as read with its knobs (GET /lab/vst/info) or as the render left it (each plugin link's raw in the insert's answer); copied from one link and
  // pasted on another, kept with the mix byte for byte. Over the 16 KB a link keeps (a step's text field holds 20 000 characters in all): said, never cut,
  // its knobs kept. ↺ puts its state back to the plugin's own with the knob (the state a render left holds the knob as it was set)
  var VST_RAW_MAX = 16 * 1024, VST_STATE_MAX = 20000;
  function chVstPack(values, raw) {
    var v = values || {};
    return !Object.keys(v).length && !raw ? "" : JSON.stringify(raw ? { values: v, raw: String(raw) } : { values: v });
  }
  function chVstRawPut(l, raw) {                     // true when the link holds it now
    var name = String((l.params || {}).plugin || ""), st = chVstState(l), text = chVstPack(st.values, raw);
    if (!raw || st.raw === raw) return false;
    if (String(raw).length > VST_RAW_MAX || text.length > VST_STATE_MAX) { CH.vbig[name] = Math.ceil(String(raw).length / 1024); return false; }
    delete CH.vbig[name];
    l.params.state = text;
    return true;
  }
  function chVstRawOf(name) { var b = CH.vinfo[name]; return b && !b.err && b.raw ? String(b.raw) : ""; }
  function chVstWanted(name) {                       // the links that chose this plugin before its knobs came: its state given them, no undo step of its own
    var want = CH.vwant[name] || [], raw = chVstRawOf(name);
    delete CH.vwant[name];
    if (!raw) return;
    var done = {};
    want.forEach(function (w) {
      var c = chGet(w.key), l = c.links[w.i];
      if (l && !l.gate && l.sid === "vst" && (l.params || {}).plugin === name && !chVstState(l).raw && chVstRawPut(l, raw)) { K().insSet(w.key, c, true); done[w.key] = 1; }
    });
  }
  function chVstState(l) { var t = (l.params || {}).state; try { var o = t ? JSON.parse(t) : {}; return o && typeof o === "object" ? o : {}; } catch (e) { return {}; } }
  function chVstSame(l, was, s) {                    // HERESY 3262, the verifier's follow-up of 04.12: the link a render's state belongs to: the plugin link sent, still the same plugin with the same state
    var lp = (l && l.params) || {}, wp = (was && was.params) || {}, sp = (s && s.params) || {};
    return !!(l && was && !l.gate && !was.gate && l.sid === "vst" && was.sid === "vst" && l.plugin === was.plugin && lp.plugin && lp.plugin === wp.plugin &&
      String(lp.state || "") === String(wp.state || "") && (sp.plugin === undefined || sp.plugin === lp.plugin));
  }
  function chVstName(id) {
    var parts = String(id || "").split("#"), hit = (CH.vst || []).filter(function (x) { return x.id === parts[0]; })[0];
    return (hit ? hit.name : parts[0].replace(/^.*\//, "")) + (parts[1] ? " · " + parts[1].replace(/^.*\//, "") : "");
  }
  function chVstPrm(i, l, p, head, tip) {            // the plugins here as chips (a bundle's own plugins inside it); its knobs: those set first, the rest found by name
    var bad = function (t) { return '<span class="row-hint" style="color:var(--bad,#c33)">' + esc(t) + "</span>"; };
    var hint = function (t) { return '<span class="row-hint">' + esc(t) + "</span>"; };
    var v = String((l.params || {}).plugin || ""), base = v.split("#")[0], box = function (inner) { return '<div class="dv-prm dv-caps"' + tip + ">" + head + inner + "</div>"; };
    if (p.key === "plugin") {
      chVstLoad();
      if (!CH.vst) return box(hint(tr("Loading…")));
      if (CH.vstErr) return box(bad(tr("The plugins did not load: {0}").replace("{0}", CH.vstErr)));
      var ok = CH.vst.filter(function (x) { return x.ok && x.hosted; }), no = CH.vst.filter(function (x) { return !x.ok; }), off = CH.vst.filter(function (x) { return x.ok && !x.hosted; });
      var chips = ok.length ? '<span class="mc-chips">' + ok.map(function (x) {
        var on = x.id === base;
        return '<button type="button" class="mc-chip' + (on ? " is-on" : "") + '" data-act="lnkprm" data-v="' + esc(i + "|plugin|" + x.id) + '" aria-pressed="' + on + '" translate="no" data-tip="' + esc(x.id) + '">' + esc(x.name) + ' <span class="dv-ins-k">' + esc(String(x.format).toUpperCase()) + "</span></button>"; }).join("") + "</span>" : "";
      var bi = base ? chVstInfo(base) : null, names = bi && bi.names && bi.names.length > 1 ? bi.names : [];
      var inner = names.length ? '<span class="mc-chips"><span class="dv-ins-k">' + esc(tr("Inside it")) + "</span>" + names.map(function (nm, j) {
        var on = v === base + "#" + nm || (v === base && j === 0);
        return '<button type="button" class="mc-chip' + (on ? " is-on" : "") + '" data-act="lnkprm" data-v="' + esc(i + "|plugin|" + base + "#" + nm) + '" aria-pressed="' + on + '" translate="no">' + esc(nm.replace(/^.*\//, "")) + "</button>"; }).join("") + "</span>" : "";
      var again = no.map(function (x) {             // HERESY 3248: each one refused (its audit, or a crash on record) audited again by a button; the verifier's follow-up of 04.12: a row of its own, said once, its why beside it (the lab's words when refused again), no list of them all above
        var re = CH.vre[x.id];
        return '<span class="mc-chips dv-vst-re"><span class="mc-chip" aria-disabled="true" style="opacity:.6;cursor:default" translate="no">' + esc(x.name) + ' <span class="dv-ins-k">' + esc(String(x.format).toUpperCase()) + "</span></span>" +
          '<button type="button" class="mc-chip" data-act="lnkvstre" data-v="' + esc(i + "|" + x.id) + '"' + (re === true ? " disabled" : "") + ' data-tip="' + esc(tr("Its files read again and its crash on record forgotten: if it passes, it can be chosen")) + '">' +
          esc(re === true ? tr("Auditing…") : tr("Audit again")) + "</button>" + bad(typeof re === "string" ? tr("Refused again: {0}").replace("{0}", re) : tr("Never loaded, its audit refused it: {0}").replace("{0}", x.why)) + "</span>";
      }).join("");
      var cp = '<span class="mc-chips dv-vstcp"><button type="button" class="mc-chip" data-act="lnkvstcp" data-v="' + i + '"' + (base ? ' data-tip="' + esc(tr("The plugin's whole state copied, its knobs and all it keeps beside them, to paste on another plugin link")) + '"' : " disabled") + ">" + esc(tr("Copy its state")) + "</button>" +   // HERESY 3262
        '<button type="button" class="mc-chip" data-act="lnkvstpa" data-v="' + i + '"' + (CH.vclip ? ' data-tip="' + esc(tr("Paste the state copied from {0}: the plugin, its knobs and all it keeps").replace("{0}", chVstName(CH.vclip.plugin))) + '"' : " disabled") + ">" + esc(tr("Paste a state")) + "</button></span>";
      return box(chips + inner + cp +
        again +
        (off.length ? hint(tr("Not played here: {0}").replace("{0}", off.map(function (x) { return x.name + " (" + x.not_hosted + ")"; }).join("; "))) : "") +
        (!CH.vst.length ? hint(tr("No plugin here yet: put a VST3 or LV2 bundle into user/audio-plugins/ or the system's plugin folders")) : !base && ok.length ? hint(tr("choose a plugin")) : ""));
    }
    if (!base) return "";
    var info = chVstInfo(v);
    if (!info) return box(hint(tr("Loading…")));
    if (info.err) return box(bad(tr("Its knobs did not load: {0}").replace("{0}", info.err)));
    var st = chVstState(l), vals = st.values || {}, q = String(CH.vq[i] || "").toLowerCase(), all = info.params || [];
    var set = all.filter(function (k) { return vals[k.key] !== undefined; });
    var found = all.filter(function (k) { return vals[k.key] === undefined && (!q || (k.name + " " + k.key).toLowerCase().indexOf(q) >= 0); }).slice(0, q ? 12 : Math.max(0, 8 - set.length));   // unasked, eight in all
    var knob = function (k) {
      var isSet = vals[k.key] !== undefined, cur = isSet ? vals[k.key] : k.value;
      var lab = '<span class="dv-sub" translate="no">' + esc(k.name + (k.unit ? ", " + k.unit : "") + (k.text && !k.words && !isSet ? ", " + tr("now {0}").replace("{0}", k.text) : "")) + "</span>";   // HERESY 3266, the verifier's follow-up of 04.12: the plugin's words for its value beside a knob not set, never stale once set
      var back = isSet ? '<button type="button" class="mx-ms" data-act="lnkvstx" data-v="' + esc(i + "|" + k.key) + '" aria-label="' + esc(tr("Back to its default")) + '" data-tip="' + esc(tr("Back to its default")) + '">↺</button>' : "";
      if (k.kind === "choice") return '<div class="dv-prm dv-vstp">' + lab + '<span class="mc-chips">' + (k.choices || []).map(function (c) {
        var on = String(c[0]) === String(cur);
        return '<button type="button" class="mc-chip' + (on ? " is-on" : "") + '" data-act="lnkvst" data-v="' + esc(i + "|" + k.key + "|" + c[0]) + '" aria-pressed="' + on + '" translate="no">' + esc(c[1]) + "</button>"; }).join("") + back + "</span></div>";
      if (k.kind === "bool") {
        var b = cur === true || cur === "true" || cur === 1 || cur === "1";
        return '<div class="dv-prm dv-vstp"><span class="dv-sub">&nbsp;</span><span class="mc-chips"><button type="button" class="mc-chip' + (b ? " is-on" : "") + '" data-act="lnkvst" data-v="' + esc(i + "|" + k.key + "|" + (b ? "0" : "1")) + '" aria-pressed="' + b + '" translate="no">' + esc(k.name) + "</button>" + back + "</span></div>";
      }
      if (k.words) return '<label class="dv-prm dv-vstp">' + lab + '<span class="mc-chips"><input type="text" class="dv-vstw" data-lnk="' + esc(i + "|" + k.key) + '" value="' + esc(isSet ? String(cur).replace(/^t:/, "") : k.text || "") + '" placeholder="' + esc(k.text || "") + '" maxlength="120" aria-label="' + esc(k.name) + '" data-tip="' +   // HERESY 3266, the verifier's follow-up of 04.12: a CLAP knob the plugin keeps as 0..1, set in its own words («t:180 Hz»)
        esc(tr("In the plugin's own words, as it writes them (now «{0}»): it reads them itself when it renders").replace("{0}", k.text || "")) + '" />' + back + "</span></label>";
      return '<label class="dv-prm dv-vstp">' + lab + '<span class="mc-chips"><input type="number" class="dv-vstk" data-lnk="' + esc(i + "|" + k.key) + '" min="' + k.min + '" max="' + k.max + '" step="' + (k.step || "any") + '" value="' + esc(cur) + '" aria-label="' + esc(k.name) + '" />' + back + "</span></label>";
    };
    var cp = CH.vbig[v] ? bad(tr("Its own state is too large to keep with the link ({0} KB, at most {1} KB): its knobs are kept, the rest of it stays the plugin's default").replace("{0}", CH.vbig[v]).replace("{1}", VST_RAW_MAX / 1024)) : "";   // HERESY 3262
    return box(cp + '<input type="search" class="dv-vstq" data-i="' + i + '" value="' + esc(CH.vq[i] || "") + '" placeholder="' + esc(tr("Find a knob…")) + '" aria-label="' + esc(tr("Find a knob…")) + '" />' +
      hint(tr("{0} of its {1} knobs here: find one by its name").replace("{0}", set.length + found.length).replace("{1}", all.length)) + (info.note ? hint(info.note) : "")) + set.concat(found).map(knob).join("");
  }
  // HERESY 3248 (DAW Ф4 · 06, the page's control of 3197b): a plugin that crashed or that its audit refused, audited anew (POST /lab/vst/reaudit {plugin}):
  // its crash on record dropped and its files read again; passed, the plugins asked again and it can be chosen; refused, the lab's words in the bad colour
  function chVstReaudit(id) {
    if (!id || CH.vre[id] === true || !window.fetch) return;
    CH.vre[id] = true; paint();
    fetch("/lab/vst/reaudit", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ plugin: id }) }).then(function (r) {
      return r.json().then(function (b) { if (!r.ok) throw new Error(b.error || "HTTP " + r.status); return b; }, function () { throw new Error("HTTP " + r.status); });
    }).then(function (b) {
      if (b && b.ok) {
        delete CH.vre[id]; CH.vst = null;
        Object.keys(CH.vinfo).forEach(function (k) { if (k.split("#")[0] === id) delete CH.vinfo[k]; });   // its knobs read anew too
      } else CH.vre[id] = String((b && b.why) || "HTTP 200");
      paint();
    }, function (e) { CH.vre[id] = (e && e.message) || String(e); paint(); });
  }
  function chVal(l, p) { var v = (l.params || {})[p.key]; return v === undefined || v === null ? p.default : v; }
  function chCapName(id) {
    var hit = null;
    (CH.caps || []).forEach(function (g) { (g.captures || []).forEach(function (c) { if (c.id === id) hit = c; }); });
    return hit ? hit.name : String(id || "").replace(/^[a-z]+:/, "").replace(/^.*\//, "").replace(/\.nam$/, "");
  }
  function chCapFirst() {
    var first = "";
    (CH.caps || []).forEach(function (g) { (g.captures || []).forEach(function (c) { if (c.ok && !first) first = c.id; }); });
    return first;
  }
  function chCapsLoad() {
    if (CH.caps !== null || !window.fetch) return;
    CH.caps = false;
    fetch("/lab/nam/captures", { priority: "low" }).then(function (r) { return r.ok ? r.json() : { groups: [] }; })
      .then(function (b) { CH.caps = b.groups || []; paint(); }, function () { CH.caps = []; paint(); });
  }
  function chSaid(l, s) {                            // what a link has of its own, in short; «its defaults» when nothing
    if (l.gate || !s) return "";
    var mine = chParams(s).filter(function (p) { var v = (l.params || {})[p.key]; return v !== undefined && v !== null && String(v) !== String(p.default); });
    if (!mine.length) return tr("its defaults");
    return mine.map(function (p) {
      var v = chVal(l, p), lab = s.builtin ? tr(p.label) : p.label;
      if (p.key === "capture") return chCapName(v);
      if (chIsVst(s, p)) return p.key === "plugin" ? chVstName(v) : tr("{0} knobs set").replace("{0}", Object.keys(chVstState(l).values || {}).length);   // DAW Ф4 · 06
      if (p.type === "select") { var o = p.options.filter(function (x) { return String(x[0]) === String(v); })[0]; return lab + " " + (o ? (s.builtin ? tr(o[1]) : o[1]) : v); }
      if (p.type === "check") return lab + " " + (v === true || v === "true" ? tr("on") : tr("off"));
      return lab + " " + v;
    }).join(" · ");
  }
  function chPrm(i, l, p, s) {
    var v = chVal(l, p), lab = s.builtin ? tr(p.label) : p.label, no = s.builtin ? "" : ' translate="no"', tip = p.tip ? ' data-tip="' + esc(s.builtin ? tr(p.tip) : p.tip) + '"' : "";
    var head = '<span class="dv-sub"' + no + ">" + esc(lab) + "</span>";
    if (chIsVst(s, p)) return chVstPrm(i, l, p, head, tip);   // DAW Ф4 · 06 (2.2.0): a plugin of the user's, its knobs
    if (p.key === "capture") {                        // Amp (NAM): the captures here, the Studio's and the user's (heresy-nam.js's list)
      chCapsLoad();
      return '<div class="dv-prm dv-caps"' + tip + ">" + head + (CH.caps ? CH.caps.map(function (g) {
        var ok = (g.captures || []).filter(function (c) { return c.ok; });
        return ok.length ? '<span class="mc-chips"><span class="dv-ins-k">' + esc(tr(g.label)) + "</span>" + ok.map(function (c) {
          var on = c.id === v;
          return '<button type="button" class="mc-chip' + (on ? " is-on" : "") + '" data-act="lnkprm" data-v="' + esc(i + "|capture|" + c.id) + '" aria-pressed="' + on + '" translate="no" data-tip="' + esc([c.gear, c.maker].filter(Boolean).join(" · ")) + '">' + esc(c.name) + "</button>"; }).join("") + "</span>" : ""; }).join("")
        : '<span class="row-hint">' + esc(tr("Loading…")) + "</span>") + (CH.caps && !v ? '<span class="row-hint">' + esc(tr("choose a capture")) + "</span>" : "") + "</div>";
    }
    if (p.type === "select") {
      return '<div class="dv-prm"' + tip + ">" + head + '<span class="mc-chips">' + p.options.map(function (o) {
        var on = String(o[0]) === String(v);
        return '<button type="button" class="mc-chip' + (on ? " is-on" : "") + '" data-act="lnkprm" data-v="' + esc(i + "|" + p.key + "|" + o[0]) + '" aria-pressed="' + on + '"' + no + ">" + esc(s.builtin ? tr(o[1]) : o[1]) + "</button>"; }).join("") + "</span></div>";
    }
    if (p.type === "check") {
      var c2 = v === true || v === "true";
      return '<div class="dv-prm"' + tip + '><span class="dv-sub">&nbsp;</span><button type="button" class="mc-chip' + (c2 ? " is-on" : "") + '" data-act="lnkprm" data-v="' + esc(i + "|" + p.key + "|" + (c2 ? "0" : "1")) + '" aria-pressed="' + c2 + '"' + no + ">" + esc(lab) + "</button></div>";
    }
    return '<label class="dv-prm"' + tip + ">" + head + '<input type="number" class="dv-lnum" data-lnk="' + esc(i + "|" + p.key) + '" min="' + p.min + '" max="' + p.max + '" step="' + p.step + '" value="' + esc(v) + '" aria-label="' + esc(lab) + '" /></label>';
  }
  function chLink(key, l, i, n, busy) {
    var s = l.gate ? { builtin: true, sid: "gate", st: { input: "file", params: [{ key: "character", label: "Character", type: "select", options: CHARS, default: "tape" }] } } : chStep(l.plugin, l.sid);
    var open = !!CH.open[key + "|" + i], dis = busy ? " disabled" : "";
    return '<li class="dv-link' + (l.off ? " is-off" : "") + '" data-i="' + i + '"><div class="dv-link-head">' +
      '<span class="dv-link-n mono">' + (i + 1) + "</span>" +
      '<button type="button" class="mc-power' + (l.off ? "" : " is-on") + '" data-act="lnkoff" data-v="' + i + '" aria-pressed="' + !l.off + '" data-tip="' + esc(tr("Bypass: off, the link is left out of the render")) + '"' + dis + ">" + POWER + "</button>" +
      '<b class="dv-link-name"' + (s && !s.builtin ? ' translate="no"' : "") + ">" + esc(chName(l)) + "</b>" +
      (s && s.st.gpu ? '<span class="row-hint mono" data-tip="' + esc(tr("It runs on a card of the lab's jobs; when the cards are busy, the Studio asks")) + '">GPU</span>' : "") +
      '<span class="row-hint dv-link-say"' + (s && !s.builtin ? ' translate="no"' : "") + ">" + esc(s ? chSaid(l, s) : tr("not here: its plugin is off or gone")) + "</span>" +
      '<button type="button" class="mx-ms' + (open ? " is-on" : "") + '" data-act="lnkset" data-v="' + i + '" aria-expanded="' + open + '" aria-label="' + esc(tr("Its settings")) + '" data-tip="' + esc(tr("Its settings")) + '">⚙</button>' +
      '<button type="button" class="mx-ms" data-act="lnkup" data-v="' + i + '"' + (i === 0 || busy ? " disabled" : "") + ' aria-label="' + esc(tr("Earlier in the chain")) + '" data-tip="' + esc(tr("Earlier in the chain")) + '">↑</button>' +
      '<button type="button" class="mx-ms" data-act="lnkdown" data-v="' + i + '"' + (i === n - 1 || busy ? " disabled" : "") + ' aria-label="' + esc(tr("Later in the chain")) + '" data-tip="' + esc(tr("Later in the chain")) + '">↓</button>' +
      '<button type="button" class="mx-ms" data-act="lnkdel" data-v="' + i + '"' + dis + ' aria-label="' + esc(tr("Remove")) + '" data-tip="' + esc(tr("Remove")) + '">✕</button></div>' +
      (open && s ? '<div class="dv-link-set">' + (l.gate ? s.st.params : chParams(s)).map(function (p) { return chPrm(i, l, p, s); }).join("") + "</div>" : "") + "</li>";
  }
  function chSay(key) {
    var r = CH.run[key];
    if (!r) return CH.note[key] || "";
    if (r.err) return "✕ " + r.err;
    if (r.done) return "✓ " + r.said;
    var el = Math.round((Date.now() - r.t0) / 1000), clock = el >= 60 ? Math.floor(el / 60) + ":" + ("0" + (el % 60)).slice(-2) : el + " s";
    return (r.step || "") + "…" + (r.of && r.at ? " " + tr("{0} of {1}").replace("{0}", r.at).replace("{1}", r.of) : "") + " · " + clock;
  }
  function chTick() {
    clearTimeout(CH.timer);
    var any = false;
    Object.keys(CH.run).forEach(function (k) {
      var el = D().querySelector('#mxDock .dv-insc-say[data-insc="' + k + '"]');
      if (el) el.textContent = chSay(k);
      if (!CH.run[k].done) any = true;
    });
    if (any) CH.timer = setTimeout(chTick, 1000);
  }
  var CH_TIP = { lane: "The Refiner's steps in a row on this lane, as on its canvas: each link works on what the one before gave, its bypass leaves it out, its settings are its own. Rendered on Forge, the lane gets one new version, and its versions keep the way back. The knobs here are not live: a change is heard after the next render",
    bus: "The bus is bounced in place into a lane of its own (its lanes muted, the mix as it was), then its chain is rendered on that lane as the lane's new version; rendered again, it renders on that lane",
    master: "The mix as the DAW holds it (its versions, every knob), then each link on the printed file in turn: a branch in the tree, beside the DAW's own mixes" };
  // DAW Ф4 · 06, stage B (2.2.0, «DAW: next features»): a chain of plugins only plays inside the Forge way's pieces (heresy-mixer.js plugChain), VST3 and
  // (HERESY 3308) LV2 and CLAP
  var CH_LIVE = "Its links are all VST3, LV2 or CLAP plugins: in the Forge way the chain plays inside the mix as it is set, a knob heard from the next piece without a render, and Mix mixes it so; Render makes it a version, which the Live way plays";
  function chainHtml(key) {
    insPlugins();
    var M = K(), kind = chKind(key), c = chGet(key), r = CH.run[key], busy = !!(r && !r.done), offer = chOffer(kind, kind === "lane" ? key : ""), n = c.links.length;
    if (CH.caps === null && offer.some(function (o) { return o.builtin && o.sid === "nam"; })) chCapsLoad();
    var st = kind === "lane" ? (M.info().strips || []).filter(function (x) { return x.name === key; })[0] : null, cur = st ? M.versionOf(key) : "";
    var vNow = st ? st.versions.filter(function (x) { return x.path === cur; })[0] : null, from = vNow && vNow.insert ? vNow.insert.from : "";
    var gpu = c.links.some(function (l) { var s = !l.off && !l.gate && chStep(l.plugin, l.sid); return !!(s && s.st.gpu); });
    var lane = kind === "bus" && c.lane && M.names().indexOf(c.lane) >= 0 ? c.lane : "";
    var go = kind === "master" ? "Print through the chain" : kind === "bus" ? (lane ? "Render on its lane" : "Bounce and render") : "Render to a version";
    var live = kind !== "master" && !!(M.plugLive && M.plugLive(kind === "bus" ? lane : key));   // DAW Ф4 · 06: heard in the Forge way's pieces
    return '<label class="dv-vname"><span class="dv-sub">' + esc(tr("Name")) + '</span><input type="text" class="dv-insname" maxlength="60" value="' + esc(c.name || "") + '" placeholder="' + esc(tr("A name for this chain")) + '" aria-label="' + esc(tr("A name for this chain")) + '" translate="no" /></label>' +
      (n ? '<ol class="dv-links">' + c.links.map(function (l, i) { return chLink(key, l, i, n, busy); }).join("") + "</ol>"
        : '<p class="row-hint">' + esc(tr("No links yet: add the Refiner's steps below, in the order they work")) + "</p>") +
      (n < CH_MAX ? '<div class="dv-sub">' + esc(tr("Add a link")) + '</div><div class="mc-chips dv-ins dv-addlink" role="group" aria-label="' + esc(tr("Add a link")) + '">' +
        '<button type="button" class="mc-chip" data-act="lnkadd" data-v="gate"' + (busy ? " disabled" : "") + ">" + esc(tr("Digital Gateway")) + "</button>" +
        offer.map(function (o) {
          return '<button type="button" class="mc-chip" data-act="lnkadd" data-v="' + esc(o.pid + "|" + o.sid) + '"' + (o.builtin ? "" : ' translate="no"') + (busy ? " disabled" : "") +
            (o.st.say ? ' data-tip="' + esc(o.builtin ? tr(o.st.say) : o.st.say) + '"' : "") + ">" + esc(o.builtin ? tr(o.st.label) : o.st.label) + "</button>"; }).join("") + "</div>" : "") +
      '<div class="dv-actions">' +
        '<button type="button" class="btn primary small" data-act="insrender"' + (busy || !c.links.some(function (l) { return !l.off; }) ? " disabled" : "") + ">" + esc(tr(go)) + "</button>" +
        (busy && !r.bounce ? '<button type="button" class="btn ghost small" data-act="insstop">' + esc(tr("Stop")) + "</button>" : "") +
        (kind === "lane" ? '<button type="button" class="btn ghost small" data-act="insback"' + (from && !busy ? "" : " disabled") + ' data-tip="' + esc(tr("The lane plays the version this chain was rendered from: its versions keep every render")) + '">↶ ' + esc(tr("The version before")) + "</button>" : "") +
        (lane ? '<button type="button" class="mc-chip" data-act="pick" data-v="' + esc(lane) + '" translate="no" data-tip="' + esc(tr("Its lane: the bus bounced in place, its chain rendered there")) + '">→ ' + esc(M.title(lane)) + "</button>" : "") +
        (lane ? '<button type="button" class="btn ghost small" data-act="insbounce"' + (busy ? " disabled" : "") + ' data-tip="' + esc(tr("The bus bounced in place again, as its lanes sound now, into a new lane, and its chain rendered there; the lane before is muted and keeps its versions (Ctrl+Z gives it back)")) + '">' + esc(tr("Bounce again")) + "</button>" : "") +   // HERESY 3165
        '<span class="row-hint">' + esc(tr(gpu ? "A link needs a card: when the cards are busy, the Studio asks" : "On the processor")) + "</span></div>" +
      '<p class="row-hint dv-insc-say" data-insc="' + esc(key) + '"' + (r && r.err ? ' style="color:var(--bad,#c33)"' : "") + ">" + esc(chSay(key)) + "</p>" +
      '<div class="dv-actions"><button type="button" class="btn ghost small" data-act="inspipes" aria-expanded="' + !!CH.pipesOpen[key] + '">' + esc(tr("Pipelines")) + (CH.pipesOpen[key] ? " ▾" : " ▸") + "</button>" +
        '<button type="button" class="btn ghost small" data-act="inssave"' + (n ? "" : " disabled") + ' data-tip="' + esc(tr("This chain as a pipeline of the Refiner: a profile its canvas opens, and a chain any lane, bus or the master loads")) + '">' + esc(tr("Save as a pipeline…")) + "</button></div>" +
      (CH.pipesOpen[key] ? chPipesHtml(key) : "") +
      '<p class="row-hint' + (live ? " dv-inslive" : "") + '">' + esc(tr(live ? CH_LIVE : CH_TIP[kind])) + "</p>";
  }
  // a pipeline as links here: its steps that can be links, in their order (a set it splits is the lane already, a look makes no sound), each step's
  // settings as its node keeps them in the profile, then as the way says them
  function chFrom(pipeline, fields, kind, lane) {
    var out = [], of = 0;
    (pipeline || []).forEach(function (x) {
      if (!x || x.step === "stems" || x.step === "inspect" || x.step === "spectrum" || x.step === "gloss") return;
      of++;
      if (x.step === "gate") { out.push({ gate: true, params: Object.assign({}, x.params || {}) }); return; }
      if (x.step !== "plugin") return;
      var s = chStep(x.plugin, x.sid);
      if (!s || !chFits(s.st, kind, lane, s.builtin)) return;
      var params = {}, pre = "pl:pl-" + x.plugin + "-" + x.sid + "Panel:";
      Object.keys(fields || {}).forEach(function (k) { if (k.indexOf(pre) === 0) params[k.slice(pre.length)] = fields[k]; });
      Object.keys(x.params || {}).forEach(function (k) { params[k] = x.params[k]; });
      if (s.st.input === "stems") Object.keys(CH_HIDE).forEach(function (k) { delete params[k]; });
      out.push({ plugin: x.plugin, sid: x.sid, params: params });
    });
    return { links: out.slice(0, CH_MAX), of: of };
  }
  function chPipeList(kind, lane) {                  // the canvas's way in hand, then the profiles that hold a way, each with a step that can be a link here
    var out = [], P = window.HeresyPost && window.HeresyPost.canvas, own = P && P.way && P.way.own ? P.way.own() : null;
    if (own && Array.isArray(own.pipeline) && own.pipeline.length) out.push({ name: "The canvas's way now", own: true, pipeline: own.pipeline, fields: null });
    ((CH.pipes && CH.pipes.list) || []).forEach(function (p) { var w = p.setup && p.setup.own; if (w && Array.isArray(w.pipeline) && w.pipeline.length) out.push({ name: p.name, pipeline: w.pipeline, fields: p.setup.fields || {} }); });
    return out.filter(function (x) { return chFrom(x.pipeline, x.fields, kind, lane).links.length; });
  }
  function chPipesLoad() {
    if (CH.pipesAsk || !window.fetch) return;
    CH.pipesAsk = true;
    fetch("/lab/refiner/profiles", { priority: "low" }).then(function (r) { return r.json().then(function (b) { if (!r.ok) throw new Error((b && b.error) || "HTTP " + r.status); return b; }); })
      .then(function (d) { CH.pipes = { list: d.profiles || [] }; CH.pipesAsk = false; paint(); }, function (e) { CH.pipes = { list: [], err: e.message || String(e) }; CH.pipesAsk = false; paint(); });
  }
  function chPipesHtml(key) {
    var kind = chKind(key);
    if (!CH.pipes) { chPipesLoad(); return '<p class="row-hint">' + esc(tr("Loading…")) + "</p>"; }
    var list = chPipeList(kind, kind === "lane" ? key : "");
    return (CH.pipes.err ? '<p class="row-hint" style="color:var(--bad,#c33)">' + esc(tr("The pipelines did not load: {0}").replace("{0}", CH.pipes.err)) + "</p>" : "") +
      (list.length ? '<div class="mc-chips dv-ins dv-pipes" role="group" aria-label="' + esc(tr("Pipelines")) + '">' + list.map(function (x, i) {
        return '<button type="button" class="mc-chip" data-act="insload" data-v="' + i + '"' + (x.own ? "" : ' translate="no"') + ' data-tip="' + esc(tr("Its steps that can be links, in place of this chain (Ctrl+Z gives it back)")) + '">' + esc(x.own ? tr(x.name) : x.name) + "</button>"; }).join("") + "</div>"
        : '<p class="row-hint">' + esc(tr("No pipeline with a step that can be a link here: compose one on the Refiner's canvas, or save this chain")) + "</p>");
  }
  function chLoad(key, i) {
    var kind = chKind(key), lane = kind === "lane" ? key : "", x = chPipeList(kind, lane)[i], P = window.HeresyPost && window.HeresyPost.canvas;
    if (!x) return;
    var got = chFrom(x.pipeline, x.own && P && P.setup ? P.setup().fields : x.fields, kind, lane), c = chGet(key);
    c.links = got.links;
    if (!x.own) c.name = String(x.name).slice(0, 60);
    K().insSet(key, c);
    delete CH.run[key];
    CH.note[key] = tr("{0}: {1} of its {2} steps are links here; the rest work on the whole take").replace("{0}", x.own ? tr(x.name) : x.name).replace("{1}", got.links.length).replace("{2}", got.of);
    paint();
  }
  function chSetup(c, kind, key) {                   // the chain as a profile of the Refiner: its way and its nodes' settings
    var fields = {}, pipe = [], on = c.links.filter(function (l) { return !l.off; }), mode = (K().info() || {}).mode;
    if (on.some(function (l) { var s = !l.gate && chStep(l.plugin, l.sid); return !!(s && s.st.input === "stems"); })) pipe.push({ step: "stems", mode: ["four", "six", "eight", "vocals"].indexOf(mode) >= 0 ? mode : "eight" });
    on.forEach(function (l) {
      if (l.gate) { pipe.push({ step: "gate", params: Object.assign({}, l.params) }); return; }
      var s = chStep(l.plugin, l.sid), params = Object.assign({}, l.params);
      if (kind === "lane" && s && s.st.params.some(function (p) { return p.key === "stem"; })) params.stem = key;   // the canvas's step plays the lane's stem
      Object.keys(params).forEach(function (k) { fields["pl:pl-" + l.plugin + "-" + l.sid + "Panel:" + k] = params[k]; });
      pipe.push({ step: "plugin", plugin: l.plugin, sid: l.sid, params: params });
    });
    return { fields: fields, canvas: {}, clones: [], own: { pipeline: pipe, source: "take" }, target: "", names: {} };
  }
  function chSave(key) {
    var c = chGet(key), kind = chKind(key), HD = window.HeresyDialog, P = window.HeresyPost && window.HeresyPost.canvas;
    if (!c.links.length || !HD || !HD.prompt) return;
    HD.prompt(tr("Save as a pipeline") + "\n\n" + tr("Its links become a way of the Refiner's canvas, with each node set as here; any lane, bus or the master loads it into its slot"), c.name || "", { name: { max: 60 }, ok: tr("Save") }).then(function (nm) {
      nm = String(nm || "").replace(/\s+/g, " ").trim().slice(0, 60);
      if (!nm) return;
      (window.HeresyNames ? window.HeresyNames.ask(nm, { max: 60 }) : Promise.resolve(nm)).then(function (v) {
        if (!v) return;
        // HERESY 3457b (the audit of 16.12.2026; the class of 2200): the kept profiles read now, not the list the Pipelines panel may never have
        // loaded (null) or failed to (empty): else a profile of the Refiner's by that name was replaced without a word. Unread, the name is not saved over
        fetch("/lab/refiner/profiles").then(function (r) { return r.json().then(function (b) { if (!r.ok) throw new Error((b && b.error) || "HTTP " + r.status); return b; }); })
          .then(function (d) { CH.pipes = { list: d.profiles || [] }; return true; },
                function (e) { delete CH.run[key]; CH.note[key] = "✕ " + tr("The pipeline could not be kept: {0}").replace("{0}", e.message || String(e)); paint(); return false; })
          .then(function (read) {
        if (!read) return;
        var had = ((CH.pipes && CH.pipes.list) || []).some(function (p) { return p.name === v; });
        (had && HD.confirm ? HD.confirm(tr("A profile «{0}» is kept already: put this chain in its place?").replace("{0}", v), { ok: tr("Replace"), cancel: tr("Cancel") }) : Promise.resolve(true)).then(function (yes) {
          if (yes !== true) return;
          fetch("/lab/refiner/profiles", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ op: "save", name: v, setup: chSetup(c, kind, key) }) })
            .then(function (r) { return r.json().then(function (b) { if (!r.ok) throw new Error(b.error || r.status); return b; }); })
            .then(function (d) { CH.pipes = { list: d.profiles || [] }; delete CH.run[key]; CH.note[key] = tr("Kept as the pipeline «{0}»: the Refiner's canvas opens it among its profiles").replace("{0}", v); paint(); if (P && P.loadProfiles) P.loadProfiles(); },
                  function (e) { delete CH.run[key]; CH.note[key] = "✕ " + tr("The pipeline could not be kept: {0}").replace("{0}", e.message || String(e)); paint(); });
        });
          });
      });
    });
  }
  function chEdit(key, act, v) {
    var c = chGet(key), i = parseInt(v, 10), l = c.links[i];
    if (act === "lnkadd") {
      if (c.links.length >= CH_MAX) return;
      if (v === "gate") c.links.push({ gate: true, params: { character: "tape" } });
      else {
        var pp = String(v).split("|"), nl = { plugin: pp[0], sid: pp.slice(1).join("|"), params: {} }, s0 = chStep(nl.plugin, nl.sid);
        if (s0 && s0.builtin && s0.sid === "nam" && chCapFirst()) nl.params.capture = chCapFirst();   // its first capture here: «choose a capture» is no sound
        c.links.push(nl);
      }
      CH.open[key + "|" + (c.links.length - 1)] = true;   // its settings open as it comes, its defaults first
    } else if (!l) return;
    else if (act === "lnkoff") l.off = !l.off;
    else if (act === "lnkdel" || act === "lnkup" || act === "lnkdown") {
      var j = act === "lnkup" ? i - 1 : i + 1;
      if (act === "lnkdel") c.links.splice(i, 1);
      else if (j >= 0 && j < c.links.length) { c.links[i] = c.links[j]; c.links[j] = l; }
      Object.keys(CH.open).forEach(function (k) { if (k.indexOf(key + "|") === 0) delete CH.open[k]; });
    } else if (act === "lnkprm") {
      var a = String(v).split("|"), pk = a[1], val = a.slice(2).join("|"), s = l.gate ? null : chStep(l.plugin, l.sid);
      var p = s ? s.st.params.filter(function (x) { return x.key === pk; })[0] : null;
      l.params = l.params || {};
      l.params[pk] = p && p.type === "check" ? val === "1" : val;
      if (s && s.builtin && s.sid === "vst" && pk === "plugin") {   // DAW Ф4 · 06: another plugin, its own knobs; HERESY 3262: and its own state, now or when its knobs come
        l.params.state = ""; CH.vq[i] = "";
        if (chVstRawOf(val)) chVstRawPut(l, chVstRawOf(val));
        else (CH.vwant[val] = CH.vwant[val] || []).push({ key: key, i: i });
      }
    } else if (act === "lnkvst" || act === "lnkvstn" || act === "lnkvstx") {   // DAW Ф4 · 06: a plugin's knob set (a choice or a switch as its text, a number as a number), or back to its default
      var kb = String(v).split("|"), kst = chVstState(l), kv = kst.values = kst.values || {}, kval = kb.slice(2).join("|");
      if (act === "lnkvstx") delete kv[kb[1]]; else kv[kb[1]] = act === "lnkvstn" ? parseFloat(kval) : kval;
      l.params = l.params || {};
      var kraw = act === "lnkvstx" ? chVstRawOf(l.params.plugin) : (kst.raw || chVstRawOf(l.params.plugin));   // HERESY 3262: ↺, its own state again
      l.params.state = chVstPack(kv, kraw && kraw.length <= VST_RAW_MAX && chVstPack(kv, kraw).length <= VST_STATE_MAX ? kraw : "");
    } else if (act === "lnkvstpa") {                  // HERESY 3262: a state copied from a link, pasted here as it was: the plugin, its knobs and all it keeps
      if (!CH.vclip) return;
      l.params = l.params || {};
      l.params.plugin = CH.vclip.plugin; l.params.state = CH.vclip.state; CH.vq[i] = "";
    }
    K().insSet(key, c);
    paint();
  }
  function chHeld() {                                // the versions the DAW plays of the other lanes (a link that listens to them: the kick under the bass)
    var M = K(), out = {};
    (M.info().strips || []).forEach(function (s) { var v = M.versionOf(s.name); if (v && v !== s.path && /^derived\//.test(v)) out[s.name] = v; });
    return out;
  }
  function chAsk(url, body) {
    return fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }).then(function (r) {
      var old = tr("This lab was started before the chain insert came: restart the lab for it");   // a lab before 3122 knows no such door
      return r.json().then(function (b) { if (r.status === 404 && (!b || b.error === "unknown path")) throw new Error(old); if (!r.ok) throw new Error((b && b.error) || r.status); return b; },
        function () { throw new Error(r.status === 404 ? old : String(r.status)); });
    });
  }
  function chRender(key, hw) {
    var M = K(), kind = chKind(key), c = chGet(key);
    if (!M.S.take || !M.S.set || (CH.run[key] && !CH.run[key].done)) return;
    var on = c.links.filter(function (l) { return !l.off; });
    if (!on.length) return;
    var nam = on.filter(function (l) { return !l.gate && l.plugin === "ruach" && l.sid === "nam" && !(l.params || {}).capture; })[0];
    if (nam) { delete CH.run[key]; CH.note[key] = "✕ " + tr("Amp (NAM)") + ": " + tr("choose a capture"); paint(); return; }
    if (kind === "lane") return chLane(key, key, c, hw);
    if (kind === "master") return chPrint(key, c, hw);
    var bx = subOf2(key), lane = c.lane && M.names().indexOf(c.lane) >= 0 ? c.lane : "";
    if (!bx) return;
    if (lane) return chOnLane(key, lane, c, hw);       // rendered into its lane before: again there, from the bounce as it was made
    chBounce(key, bx, "", hw);
  }
  // HERESY 3165 (the DAW follow-ups of 02.12.2026, 3122's open question «Bounce again on a bus»): a bus bounced once keeps rendering its chain on that
  // bounce, made as its lanes sounded then. Bounce again bounces it anew as its lanes sound now (those the first bounce muted heard again, those muted
  // before it still muted), into a new lane; its chain goes there and renders; the lane before is muted with its versions kept, Ctrl+Z gives it back
  function chBounce(key, bx, again, hw) {
    var M = K(), held = again ? (chGet(key).held || []) : bx.members.filter(function (n) { return !!(M.S.strips[n] && M.S.strips[n].mute); });   // muted by hand before it
    var run = CH.run[key] = { t0: Date.now(), take: M.S.take.name, step: tr("Bounce in place"), err: "", done: false, bounce: true };
    delete CH.note[key];
    paint(); chTick();
    window.HeresyMixer.bounce(bx.members.slice(), bx.name, function (track, why) {
      if (CH.run[key] !== run) return;
      if (!track) { run.err = why || tr("failed"); run.done = true; paint(); return; }
      var c2 = chGet(key); c2.lane = track; c2.held = held;
      K().insSet(key, c2);
      delete CH.run[key];
      chOnLane(key, track, c2, hw);
    }, again ? { again: again, held: held } : null);
  }
  function chRebounce(key) {
    var M = K(), c = chGet(key), bx = subOf2(key), old = c.lane && M.names().indexOf(c.lane) >= 0 ? c.lane : "";
    if (!bx || !old || !M.S.take || !M.S.set || (CH.run[key] && !CH.run[key].done)) return;
    chBounce(key, bx, old);
  }
  function chOnLane(key, lane, c, hw) {              // a bus's chain copied onto its lane and rendered there, its line on the bus's card
    var lc = chGet(lane);
    lc.links = JSON.parse(JSON.stringify(c.links)); lc.name = c.name || "";
    K().insSet(lane, lc);
    chLane(key, lane, lc, hw);
  }
  function chLane(key, lane, c, hw) {
    var M = K(), body = { name: M.S.take.name, set: M.S.set, lane: lane, version: M.versionOf(lane), links: c.links, label: c.name || "", versions: chHeld() };
    if (hw) body.hw = hw;
    var run = CH.run[key] = { t0: Date.now(), take: M.S.take.name, lane: lane, step: "", at: 0, of: c.links.filter(function (l) { return !l.off; }).length, err: "", done: false };
    run.sent = JSON.parse(JSON.stringify(c.links.filter(function (l) { return !l.off; })));   // HERESY 3262, the verifier's follow-up of 04.12: the links as rendered, so the state the render gives back finds its own link
    delete CH.note[key];
    paint(); chTick();
    chAsk("/lab/daw/insert", body).then(function () { chWatch(key, run, "/lab/daw/insert?name=", function (hw2) { chLane(key, lane, chGet(lane), hw2); }); },
      function (e) { run.err = e.message || String(e); run.done = true; paint(); });
  }
  function chPrint(key, c, hw) {                     // HERESY 1561's Print, through the chain: the set, the DAW's mix and its versions, then each link on the file
    var M = K(), versions = Object.assign({}, M.S.versions || {});
    Object.keys(versions).forEach(function (k2) { if (!/^derived\//.test(versions[k2])) delete versions[k2]; });
    var body = { name: M.S.take.name, pipeline: [{ step: "stems", set: M.S.set }, { step: "daw", mix: window.HeresyMixer.value(), versions: versions }] };
    c.links.filter(function (l) { return !l.off; }).forEach(function (l) { body.pipeline.push(l.gate ? { step: "gate", params: Object.assign({}, l.params) } : { step: "plugin", plugin: l.plugin, sid: l.sid, params: Object.assign({}, l.params) }); });
    if (hw) body.hw = hw;
    var run = CH.run[key] = { t0: Date.now(), take: M.S.take.name, step: "", at: 0, of: body.pipeline.length, err: "", done: false, print: true };
    delete CH.note[key];
    paint(); chTick();
    chAsk("/lab/chain", body).then(function (job) {
      var mine = (job.steps || []).length === body.pipeline.length && (job.steps[1] || {}).step === "daw";
      if (!mine) { run.err = tr("The Refiner's chain runs on this take now: print when it ends"); run.done = true; paint(); return; }
      chWatch(key, run, "/lab/chain?name=", function (hw2) { chPrint(key, chGet(key), hw2); });
    }, function (e) { run.err = e.message || String(e); run.done = true; paint(); });
  }
  function chStepWord(s) { return s.label ? (s.step === "plugin" ? chName({ plugin: s.plugin, sid: s.sid }) : tr(s.label)) : s.step === "gate" ? tr("Digital Gateway") : s.step === "daw" ? tr("DAW mix") : s.step === "stems" ? tr("Stems") : s.step; }
  function chWatch(key, run, url, again) {
    if (CH.run[key] !== run) return;
    fetch(url + encodeURIComponent(run.take), { priority: "low" }).then(function (r) { return r.json(); }).then(function (j) {
      if (CH.run[key] !== run) return;
      var steps = (j.steps || []).filter(function (s) { return s.step !== "lane"; }), now = steps.filter(function (s) { return s.status === "running"; })[0];
      if (j.status === "running") {
        run.step = now ? chStepWord(now) : ""; run.of = steps.length; run.at = steps.filter(function (s) { return s.status === "done"; }).length + (now ? 1 : 0);
        setTimeout(function () { chWatch(key, run, url, again); }, 1500);
        return;
      }
      if (j.status === "failed" && j.busy && window.HeresyDialog && window.HeresyDialog.cardsBusy) {   // HERESY 3020: who holds the cards, wait or cancel
        run.err = j.error || tr("failed"); run.done = true; paint();
        window.HeresyDialog.cardsBusy(j.busy).then(function (hw) { if (hw && CH.run[key] === run) { delete CH.run[key]; again(hw); } });
        return;
      }
      if (j.status === "failed" || j.status === "stopped" || j.status === "none") {
        run.err = j.status === "stopped" ? tr("stopped where it stood; what was made stays in the tree") : j.status === "none" ? tr("The render is no longer running on Forge") : j.error || tr("failed");
        run.done = true; paint(); return;
      }
      if (run.print) { run.said = tr("printed through the chain: it is in the tree"); run.done = true; if (window.HeresyDerived) window.HeresyDerived.refresh(); paint(); return; }
      var M = K();
      if (window.HeresyDerived) window.HeresyDerived.refresh();
      if (run.lane) {                                // HERESY 3262: each plugin link keeps the state its render left (the lab's raw), no undo step; the verifier's follow-up of 04.12: only the link rendered, the same plugin with the same state as sent (chVstSame), never one changed, moved or put in its place meanwhile
        var rc = chGet(run.lane), onl = rc.links.filter(function (l) { return !l.off; }), got = 0;
        steps.forEach(function (s, k) { var l = onl[k]; if (l && s.step === "plugin" && s.sid === "vst" && chVstSame(l, (run.sent || [])[k], s) && typeof s.raw === "string" && s.raw && chVstRawPut(l, s.raw)) got++; });
        if (got) K().insSet(run.lane, rc, true);
      }
      M.refresh().then(function () {
        var st = (M.info().strips || []).filter(function (x) { return x.name === run.lane; })[0], v = st && st.versions.filter(function (x) { return x.path === j.final; })[0];
        if (v) { M.setVersion(run.lane, j.final); run.said = tr("{0}: the lane plays it").replace("{0}", v.label); }
        else run.err = tr("it came back, but not as a version of this stem (another length or rate)");
        run.done = true; paint();
      });
    }).catch(function () { setTimeout(function () { chWatch(key, run, url, again); }, 4000); });
  }
  function chStop(key) {
    var r = CH.run[key];
    if (!r || r.done || r.bounce) return;
    chAsk(r.print ? "/lab/chain/stop" : "/lab/daw/insert/stop", { name: r.take }).catch(function (e) { r.err = e.message || String(e); r.done = true; paint(); });
  }
  // HERESY 1756: the song's fade on the master, after its fader: in, out, and where it ends
  function fclock(t) { var m = Math.floor(t / 60), s = t - m * 60; return m + ":" + (s < 10 ? "0" : "") + s.toFixed(1); }
  function fadeHtml() {
    var M = K(), m = M.S.buses.master, L = (M.info() || {}).seconds || 0, end = +m.end_s > 0 && +m.end_s < L ? +m.end_s : null;
    return '<div class="dv-knobs">' + knob("b", "", "master.fade_in_s") + knob("b", "", "master.fade_out_s") + "</div>" +
      '<div class="dv-sub">' + esc(tr("Ends at")) + '</div><div class="dv-fend"><output class="mono">' + esc(end == null ? tr("the song's end") : fclock(end)) + "</output>" +
      '<button type="button" class="btn ghost small" data-act="fend" data-tip="' + esc(tr("The song ends at the playhead: silent from there, the fade-out before it")) + '">' + esc(tr("At the playhead")) + "</button>" +
      '<button type="button" class="btn ghost small" data-act="fendclear"' + (end == null ? " disabled" : "") + ">" + esc(tr("At the song's end")) + "</button></div>" +
      '<p class="row-hint">' + esc(tr("Linear in dB from −60 dB and down to it, after the master's fader, as the mix on Forge has it; drawn dark over the lanes")) + "</p>";
  }
  function gateHtml(n) {                              // HERESY 1760: a strip's gate: its reduction as it plays, its five knobs
    return '<div class="dv-comp dv-gate"><div class="dv-grm dv-ggrm" data-tip="' + esc(tr("The gate's reduction as it plays")) + '"><i></i><span class="mono">0.0</span></div>' +
      '<div class="dv-knobs-gate">' + ["gate.threshold_db", "gate.ratio", "gate.range_db", "gate.attack_ms", "gate.release_ms"].map(function (k) { return knob("s", n, k); }).join("") + "</div></div>" +
      '<p class="row-hint">' + esc(tr("It listens to the strip itself, after its EQ: below the threshold the strip goes down by the ratio, never more than the range, so the bleed between the phrases falls away")) + "</p>";
  }
  function devicesHtml(n) {
    var M = K();
    var chooser = '<div class="dv-strips mc-chips" role="group" aria-label="' + esc(tr("Strip")) + '">' + M.names().concat(M.groups().map(function (x) { return "@" + x.id; }), M.subs().map(function (x) { return "%" + x.id; }), ["~room", "~delay", "*"]).map(function (x) {
      var gx = grp(x), bx2 = subOf2(x), t = bx2 ? bx2.name : gx ? gx.name : x === "*" ? tr("Master") : x === "~room" ? tr("Room") : x === "~delay" ? tr("Delay") : M.title(x);   // 1543: the VCAs; 1563: the buses
      return '<button type="button" class="mc-chip' + (x === n ? " is-on" : "") + '" data-act="pick" data-v="' + esc(x) + '" aria-pressed="' + (x === n) + '" translate="no" style="--mc-hue:' + (x.charAt(0) === "~" || x.charAt(0) === "%" || x === "*" ? "var(--dim)" : M.hue(x)) + '">' + esc(t) + "</button>"; }).join("") + "</div>";
    var mcard = n !== "*" ? "" : '<div class="dv-row">' + card("dv-master", tr("Master"), true, '<div class="dv-mrow"><div class="dv-loud">' + masterHtml().replace(/^<div class="mc-strip mc-master" data-n="\*">/, "").replace(/<\/div>$/, "") + "</div>" +
      '<canvas class="dv-spec" data-spec="*" width="640" height="220"></canvas>' +
      '<canvas class="dv-gonio" width="220" height="220" data-tip="' + esc(tr("The two sides as a picture: mid up, side across; a line up is mono, a wide cloud wide, a line across out of phase")) + '"></canvas></div>') + "</div>";   // HERESY 1538; 1544: under its chain
    var gv = grp(n);
    if (gv) {                                          // HERESY 1543: a VCA's devices: its name, its members, away
      return chooser + '<div class="dv-row" data-n="' + esc(n) + '">' + card("dv-vcac", "VCA", true,
        '<label class="dv-vname"><span class="dv-sub">' + esc(tr("Name")) + '</span><input type="text" class="dv-vcaname" maxlength="40" value="' + esc(gv.name) + '" aria-label="' + esc(tr("Name")) + '" /></label>' +
        '<div class="dv-sub">' + esc(tr("Members")) + '</div><div class="mc-chips" role="group" aria-label="' + esc(tr("Members")) + '">' + M.names().map(function (y) {
          var on = gv.members.indexOf(y) >= 0;
          return '<button type="button" class="mc-chip' + (on ? " is-on" : "") + '" data-act="gmember" data-v="' + esc(y) + '" aria-pressed="' + on + '" translate="no" style="--mc-hue:' + M.hue(y) + '">' + esc(M.title(y)) + "</button>"; }).join("") + "</div>" +
        '<p class="row-hint">' + esc(tr("Its fader adds its dB to each member's own (theirs stay where they are); M mutes them, S solos them; a strip may be in more than one, their dB add")) + "</p>" +
        '<div class="dv-actions"><button type="button" class="btn ghost small" data-act="gdel">' + esc(tr("Delete")) + "</button></div>") + "</div>";
    }
    if (n === "~room" || n === "~delay") {
      var bus = n === "~room" ? "reverb" : "delay", b = M.S.buses[bus];
      var body = bus === "reverb"
        ? '<div class="mc-chips" role="group">' + PRESETS.map(function (p) { return '<button type="button" class="mc-chip' + (b.preset === p[0] ? " is-on" : "") + '" data-act="preset" data-v="' + p[0] + '" aria-pressed="' + (b.preset === p[0]) + '">' + esc(tr(p[0])) + " · " + p[1] + "</button>"; }).join("") + "</div>" +
          '<div class="dv-knobs dv-knobs-2">' + knob("b", "", "reverb.predelay_ms") + knob("b", "", "reverb.return_db") + knob("b", "", "reverb.lowcut_hz") + knob("b", "", "reverb.highcut_hz") + "</div>"   // HERESY 1762
        : '<div class="mc-chips" role="group" aria-label="' + esc(tr("Time")) + '">' + [125, 250, 375, 500, 750, 1000].map(function (t) {
            return '<button type="button" class="mc-chip' + (Math.abs(b.time_ms - t) < 0.5 ? " is-on" : "") + '" data-act="dtime" data-v="' + t + '">' + t + " ms</button>"; }).join("") + "</div>" +
          '<div class="dv-tempo"><label>' + esc(tr("At a tempo")) + ' <input type="number" class="dv-bpm" min="20" max="400" step="1" value="' + (C.bpm || 120) + '" aria-label="BPM" /> BPM</label>' +
          '<span class="mc-chips">' + [["1/4", 1], ["1/8", 0.5], ["1/8.", 0.75], ["1/8t", 1 / 3], ["1/16", 0.25]].map(function (nv) {
            return '<button type="button" class="mc-chip" data-act="dnote" data-v="' + nv[1] + '">' + nv[0] + "</button>"; }).join("") + "</span></div>" +
          '<div class="dv-knobs dv-knobs-2">' + knob("b", "", "delay.time_ms") + knob("b", "", "delay.feedback") + knob("b", "", "delay.lowpass_hz") + knob("b", "", "delay.return_db") +
            knob("b", "", "delay.lowcut_hz") + knob("b", "", "delay.highcut_hz") + "</div>";   // HERESY 1762: its cuts under its own four
      return chooser + '<div class="dv-row">' + card("dv-bus", tr(bus === "reverb" ? "Room" : "Delay"), !b.mute, body, "bmute-dev") + "</div>";
    }
    var s = M.strip(n), st = (M.info().strips || []).filter(function (x) { return x.name === n; })[0], cur = n === "*" || n.charAt(0) === "%" ? "" : M.versionOf(n);   // 1544: the master has no versions (1563: nor a bus)
    var input = '<div class="dv-knobs">' + knob("s", n, "trim_db") + '<button type="button" class="mx-ms dv-inv' + (s.invert ? " is-on" : "") + '" data-act="invert" aria-pressed="' + s.invert + '" data-tip="' + esc(tr("Polarity: the strip upside down")) + '">Ø</button></div>' +
      (st ? '<div class="dv-sub">' + esc(tr("Version")) + '</div><div class="mc-chips dv-vers" role="group">' + st.versions.map(function (v) {
        return '<button type="button" class="mc-chip' + (v.path === cur ? " is-on" : "") + '" data-act="version" data-v="' + esc(v.path) + '" aria-pressed="' + (v.path === cur) + '" translate="no">' + esc(v.id ? v.label + (v.created ? " · " + v.created.slice(11) : "") : tr("as split")) + "</button>"; }).join("") + "</div>"
          : '<p class="row-hint">' + esc(tr("the source less the stems")) + "</p>");
    if (st) input += insHtml(n);                       // HERESY 1561
    var bands = s.eq ? s.eq.bands : [], sel = bands.filter(function (b) { return String(b.id) === String(C.band); })[0];
    if (!sel && bands.length) { C.band = String(bands[0].id); sel = bands[0]; }
    var eq = '<div class="dv-eqbar"><span class="mc-chips">' + bands.map(function (b, i) {
        return '<button type="button" class="mc-chip dv-band' + (String(b.id) === String(C.band) ? " is-on" : "") + (b.enabled === false ? " is-off" : "") + '" data-act="band" data-v="' + esc(b.id) + '" style="--band:' + BAND_HUES[i % 8] + '">' + (i + 1) + "</button>"; }).join("") + "</span>" +
        '<button type="button" class="btn ghost small" data-act="addband"' + (bands.length >= 8 ? " disabled" : "") + ">+ " + esc(tr("Band")) + "</button>" +
        '<button type="button" class="btn ghost small" data-act="flat"' + (bands.length ? "" : " disabled") + ">" + esc(tr("Flat")) + "</button></div>" +
      '<canvas class="dv-eq" width="640" height="230" data-tip="' + esc(tr("Double-click to add a band there; drag a band's point (Shift finer); the wheel over it sets its width; a right-click takes it away. Behind the curve: the strip's own sound as it plays")) + '"></canvas>' +
      (sel ? '<div class="dv-bandrow"><span class="mc-chips" role="group" aria-label="' + esc(tr("Shape")) + '">' + TYPES.map(function (t) {
          return '<button type="button" class="mc-chip' + (sel.type === t[0] ? " is-on" : "") + '" data-act="btype" data-v="' + t[0] + '" aria-pressed="' + (sel.type === t[0]) + '">' + esc(tr(t[1])) + "</button>"; }).join("") + "</span>" +
        '<span class="dv-knobs">' + knob("e", n, "band.frequency_hz", { small: true }) + (GAIN_TYPES[sel.type] ? knob("e", n, "band.gain_db", { small: true }) : "") +
          (sel.type.indexOf("shelf") < 0 ? knob("e", n, "band.q", { small: true }) : "") + "</span>" +
        '<button type="button" class="mx-ms' + (sel.enabled !== false ? " is-on" : "") + '" data-act="benable" aria-pressed="' + (sel.enabled !== false) + '" data-tip="' + esc(tr("This band on and off")) + '">' + POWER + "</button>" +
        '<button type="button" class="btn ghost small" data-act="bdel">' + esc(tr("Remove")) + "</button></div>"
        : '<p class="row-hint">' + esc(tr("No bands yet: double-click the curve where it should change, or + Band")) + "</p>");
    var c = s.comp || {};
    var others = M.names().filter(function (x) { return x !== n; }), key = (s.comp && s.comp.key) || "";   // HERESY 1537: the key
    var comp = '<div class="mc-chips dv-presets" role="group" aria-label="' + esc(tr("Starting points")) + '">' + COMP_PRESETS.map(function (pr) {
        return '<button type="button" class="mc-chip" data-act="cpreset" data-v="' + pr[0] + '">' + esc(tr(pr[0])) + "</button>"; }).join("") +
        (n !== "lead_vocal" && n !== "*" && n.charAt(0) !== "%" && M.names().indexOf("lead_vocal") >= 0 ? '<button type="button" class="mc-chip" data-act="cpreset" data-v="Duck" data-tip="' + esc(tr("Duck: this strip under the voice, its compressor listening to the lead vocal")) + '">' + esc(tr("Duck")) + "</button>" : "") + "</div>" +
      (n === "*" || n.charAt(0) === "%" ? "" : '<div class="dv-key"><span class="dv-sub" data-tip="' + esc(tr("Key: what the compressor listens to: its own strip, or another as it enters its own compressor (the band ducked under the voice)")) + '">' + esc(tr("Listens to")) + "</span>" +   // 1544: the master listens to itself
        '<span class="mc-chips" role="group" aria-label="' + esc(tr("Listens to")) + '">' + [""].concat(others).map(function (x) {
          return '<button type="button" class="mc-chip' + (x === key ? " is-on" : "") + '" data-act="ckey" data-v="' + esc(x) + '" aria-pressed="' + (x === key) + '" translate="no">' + esc(x ? M.title(x) : tr("own")) + "</button>"; }).join("") + "</span></div>") +
      '<div class="dv-comp"><canvas class="dv-curve" width="170" height="170" data-tip="' + esc(tr("In and out: the line bends at the threshold by the ratio, softly over the knee")) + '"></canvas>' +
        '<div class="dv-grm" data-tip="' + esc(tr("The reduction as it plays")) + '"><i></i><span class="mono">0.0</span></div>' +
        '<div class="dv-knobs dv-knobs-2">' + ["comp.threshold_db", "comp.ratio", "comp.attack_ms", "comp.release_ms", "comp.knee_db", "comp.makeup_db", "comp.mix"].map(function (k) { return knob("s", n, k); }).join("") + "</div></div>";
    var out = '<div class="dv-knobs">' + knob("s", n, "width") + knob("s", n, "pan") + knob("s", n, "reverb") + knob("s", n, "delay") + "</div>" +
      '<p class="row-hint dv-out-say">' + esc(tr("Then the fader, mute and solo; the sends leave after the pan")) + "</p>";
    var bx = subOf2(n);                               // HERESY 1563: a bus: its members, EQ, compressor, output
    if (bx) {
      var mem = '<div class="mc-chips" role="group" aria-label="' + esc(tr("Members")) + '">' + M.names().map(function (y) {
          var on = bx.members.indexOf(y) >= 0, other = !on && M.subOfStrip(y);
          return '<button type="button" class="mc-chip' + (on ? " is-on" : "") + '" data-act="smember" data-v="' + esc(y) + '" aria-pressed="' + on + '" translate="no"' +
            (other ? ' data-tip="' + esc(tr("In {0} now: a click moves it here").replace("{0}", other.name)) + '"' : "") + ">" + esc(M.title(y)) + (other ? " \u2192" : "") + "</button>"; }).join("") + "</div>" +
        '<label class="dv-vname"><span class="dv-sub">' + esc(tr("Name")) + '</span><input type="text" class="dv-busname" maxlength="40" value="' + esc(bx.name) + '" aria-label="' + esc(tr("Name")) + '" /></label>' +
        '<p class="row-hint"><button type="button" class="btn ghost small" data-act="sdel">' + esc(tr("Remove the bus")) + "</button> " + esc(tr("its members go back to the master as they are")) + "</p>";
      var bout = '<div class="dv-knobs">' + knob("s", n, "width") + knob("s", n, "pan") + "</div>" +
        '<p class="row-hint dv-out-say">' + esc(tr("Then its fader and mute, into the master; its members' sends leave from their own strips")) + "</p>";
      return chooser + '<div class="dv-row" data-n="' + esc(n) + '">' + card("dv-input", tr("Members"), true, mem) + card("dv-insc", chTitle(n), true, chainHtml(n)) + card("dv-eqc", "EQ", s.eq ? s.eq.on : false, eq, "eqon") +   // 3122: its chain
        card("dv-compc", tr("Compressor"), !!(s.comp && s.comp.on), comp, "compon") + card("dv-outc", tr("Output"), true, bout) + "</div>";
    }
    if (n === "*") {                                   // HERESY 1544: the master's chain, then its meters
      var lm = s.limit || {};
      var lim = '<div class="dv-comp dv-lim"><div class="dv-grm dv-lgrm" data-tip="' + esc(tr("The limiter's reduction as it plays")) + '"><i></i><span class="mono">0.0</span></div>' +
        '<div class="dv-knobs">' + ["limit.ceiling_db", "limit.drive_db", "limit.release_ms"].map(function (k) { return knob("s", n, k); }).join("") + "</div></div>" +
        '<p class="row-hint">' + esc(tr("Plenio's limiter, as on Forge: 4× oversampled, 3 ms ahead, both sides together; the true peak held at the ceiling")) + "</p>";
      return chooser + '<div class="dv-row" data-n="*">' + card("dv-eqc", "EQ", s.eq ? s.eq.on : false, eq, "eqon") + card("dv-compc", tr("Compressor"), !!(s.comp && s.comp.on), comp, "compon") +
        card("dv-limc", tr("Limiter"), !!lm.on, lim, "limon") + card("dv-fadec", tr("Fade"), true, fadeHtml()) +
        card("dv-printc dv-insc", tr("Print"), true, printHtml() + '<div class="dv-sub dv-print-chain">' + esc(chTitle("*")) + "</div>" + chainHtml("*")) + "</div>" + mcard;   // 1561: Print; 1756: Fade; 3122: its chain
    }
    return chooser + '<div class="dv-row" data-n="' + esc(n) + '">' + card("dv-input", tr("Input"), true, input) + (st ? card("dv-insc", chTitle(n), true, chainHtml(n)) : "") +   // HERESY 3122: its chain
      card("dv-eqc", "EQ", s.eq ? s.eq.on : false, eq, "eqon") +
      card("dv-gatec", tr("Gate"), !!(s.gate && s.gate.on), gateHtml(n), "gateon") +   // HERESY 1760
      card("dv-compc", tr("Compressor"), !!(s.comp && s.comp.on), comp, "compon") + card("dv-outc", tr("Output"), true, out) + "</div>";
  }
  var GAIN_TYPES = { peak: 1, low_shelf: 1, high_shelf: 1 };
  var BAND_HUES = ["#e0a030", "#d0613f", "#9b6ad6", "#4f9a4a", "#3f8fd2", "#2fa69a", "#c84f8f", "#b0b040"];

  // ---- the EQ's response, as the render designs it (Plenio's RBJ bands, a shelf's slope 1): the same numbers, drawn
  function coefs(b, rate) {
    var w = 2 * Math.PI * +b.frequency_hz / rate, c = Math.cos(w), s = Math.sin(w), a = Math.pow(10, (+b.gain_db || 0) / 40), alpha = s / (2 * +b.q), num, den = [1 + alpha, -2 * c, 1 - alpha];
    if (b.type === "peak") { num = [1 + alpha * a, -2 * c, 1 - alpha * a]; den = [1 + alpha / a, -2 * c, 1 - alpha / a]; }
    else if (b.type === "lowpass") num = [(1 - c) / 2, 1 - c, (1 - c) / 2];
    else if (b.type === "highpass") num = [(1 + c) / 2, -(1 + c), (1 + c) / 2];
    else if (b.type === "notch") num = [1, -2 * c, 1];
    else {
      alpha = s / 2 * Math.sqrt(2);
      var v = 2 * Math.sqrt(a) * alpha;
      if (b.type === "low_shelf") { num = [a * ((a + 1) - (a - 1) * c + v), 2 * a * ((a - 1) - (a + 1) * c), a * ((a + 1) - (a - 1) * c - v)]; den = [(a + 1) + (a - 1) * c + v, -2 * ((a - 1) + (a + 1) * c), (a + 1) + (a - 1) * c - v]; }
      else { num = [a * ((a + 1) + (a - 1) * c + v), -2 * a * ((a - 1) + (a + 1) * c), a * ((a + 1) + (a - 1) * c - v)]; den = [(a + 1) - (a - 1) * c + v, 2 * ((a - 1) - (a + 1) * c), (a + 1) - (a - 1) * c - v]; }
    }
    return [num[0] / den[0], num[1] / den[0], num[2] / den[0], den[1] / den[0], den[2] / den[0]];
  }
  function magDb(k, f, rate) {
    var w = 2 * Math.PI * f / rate, c1 = Math.cos(w), s1 = Math.sin(w), c2 = Math.cos(2 * w), s2 = Math.sin(2 * w);
    var nr = k[0] + k[1] * c1 + k[2] * c2, ni = -(k[1] * s1 + k[2] * s2), dr = 1 + k[3] * c1 + k[4] * c2, di = -(k[3] * s1 + k[4] * s2);
    return 10 * Math.log10((nr * nr + ni * ni) / (dr * dr + di * di) + 1e-30);
  }
  function response(n, f) {
    var s = K().strip(n), rate = (K().info() || {}).rate || 48000, d = 0;
    if (!s.eq || !s.eq.on) return 0;
    s.eq.bands.forEach(function (b) { if (b.enabled !== false) d += magDb(coefs(b, rate), f, rate); });
    return d;
  }
  var FMIN = 20, FMAX = 20000, DBR = 15;
  // HERESY 1536: a spectrum's scale floats: its own top (falling 0.25 dB a frame), 72 dB under it; tilted 4.5 dB an octave about 1 kHz
  var SPEC_TOP = {};
  function specCurve(key, bins, rate, w) {
    var pts = [], top = -300;
    for (var x = 0; x <= w; x += 2) {
      var f = xf(x, w), v = bins[Math.min(bins.length - 1, Math.round(f / (rate / 2) * bins.length))] + 4.5 * Math.log2(f / 1000);
      if (!isFinite(v)) v = -300;
      pts.push([x, v]); if (v > top) top = v;
    }
    var was = SPEC_TOP[key] == null ? top : SPEC_TOP[key], t = Math.max(top, was - 0.25);
    SPEC_TOP[key] = t;
    return { pts: pts, lo: t - 72, hi: t + 3 };
  }
  function fx(f, w) { return Math.log(f / FMIN) / Math.log(FMAX / FMIN) * w; }
  function xf(x, w) { return FMIN * Math.pow(FMAX / FMIN, clamp(x / w, 0, 1)); }
  function dy(d, h) { return h / 2 - d / DBR * (h / 2 - 6); }
  function yd(y, h) { return (h / 2 - y) / (h / 2 - 6) * DBR; }
  function css(el, name, d) { var v = getComputedStyle(el).getPropertyValue(name).trim(); return v || d; }
  function eqMini(n) {
    var c = D().querySelector('.mc-strip[data-n="' + CSS.escape(n) + '"] .mc-eqmini');
    if (!c) return;
    var g = c.getContext("2d"), w = c.width, h = c.height, s = K().strip(n);
    g.clearRect(0, 0, w, h);
    g.strokeStyle = css(c, "--dim", "#888"); g.globalAlpha = 0.5; g.beginPath(); g.moveTo(0, h / 2); g.lineTo(w, h / 2); g.stroke(); g.globalAlpha = 1;
    if (!s.eq || !s.eq.bands.length) return;
    g.strokeStyle = s.eq.on ? css(c, "--amber", "#d99d10") : css(c, "--dim", "#888"); g.lineWidth = 1.5; g.beginPath();
    for (var x = 0; x <= w; x += 2) { var y = h / 2 - response(n, xf(x, w)) / 12 * (h / 2 - 1); if (x) g.lineTo(x, clamp(y, 0, h)); else g.moveTo(x, clamp(y, 0, h)); }
    g.stroke();
  }
  function drawEq() {
    var c = D().querySelector("#mxDock canvas.dv-eq"), M = K();
    if (!c || !M) return;
    var n = C.sel, box = c.parentNode, w = Math.max(320, Math.min(900, box.clientWidth - 4)), h = 230, dpr = window.devicePixelRatio || 1;
    if (c.width !== Math.round(w * dpr)) { c.width = Math.round(w * dpr); c.height = Math.round(h * dpr); c.style.width = w + "px"; c.style.height = h + "px"; }
    var g = c.getContext("2d"), ink = css(c, "--ink", "#ddd"), dim = css(c, "--dim", "#888"), amber = css(c, "--amber", "#d99d10"), rate = (M.info() || {}).rate || 48000;
    g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, w, h);
    g.font = "10px " + (css(c, "--mono", "monospace")); g.textBaseline = "top";
    [50, 100, 200, 500, 1000, 2000, 5000, 10000].forEach(function (f) {
      var x = Math.round(fx(f, w)) + 0.5;
      g.fillStyle = dim; g.globalAlpha = 0.25; g.fillRect(x, 0, 1, h); g.globalAlpha = 0.8;
      g.fillText(f >= 1000 ? f / 1000 + "k" : String(f), x + 2, h - 12);
    });
    [12, 6, 0, -6, -12].forEach(function (d) {
      var y = Math.round(dy(d, h)) + 0.5;
      g.fillStyle = dim; g.globalAlpha = d === 0 ? 0.5 : 0.2; g.fillRect(0, y, w, 1); g.globalAlpha = 0.8;
      g.fillText((d > 0 ? "+" : "") + minus(d), 2, y + 1);
    });
    g.globalAlpha = 1;
    var an = M.analyser(n);                           // the strip's own sound after the EQ, as it plays
    if (an && M.S.playing) {
      var bins = new Float32Array(an.frequencyBinCount);
      an.getFloatFrequencyData(bins);
      g.beginPath(); g.moveTo(0, h);
      var sc = specCurve(n, bins, rate, w);            // HERESY 1536: on its own floating scale
      sc.pts.forEach(function (q) { g.lineTo(q[0], h - clamp((q[1] - sc.lo) / (sc.hi - sc.lo), 0, 1) * (h - 10)); });
      g.lineTo(w, h); g.closePath();
      g.fillStyle = css(c, "--mc-spec", "rgba(120,160,200,.22)"); g.fill();
    }
    var s = M.strip(n), bands = s.eq ? s.eq.bands : [];
    bands.forEach(function (b, i) {                    // each band's own shape, faint
      if (b.enabled === false || !(s.eq && s.eq.on)) return;
      var k = coefs(b, rate);
      g.beginPath();
      for (var x = 0; x <= w; x += 3) { var y = dy(magDb(k, xf(x, w), rate), h); if (x) g.lineTo(x, y); else g.moveTo(x, y); }
      g.strokeStyle = BAND_HUES[i % 8]; g.globalAlpha = 0.35; g.lineWidth = 1; g.stroke(); g.globalAlpha = 1;
    });
    g.beginPath();                                     // the whole of it
    for (var x2 = 0; x2 <= w; x2 += 1) { var y2 = dy(response(n, xf(x2, w)), h); if (x2) g.lineTo(x2, clamp(y2, -2, h + 2)); else g.moveTo(x2, clamp(y2, -2, h + 2)); }
    g.strokeStyle = s.eq && s.eq.on ? amber : dim; g.lineWidth = 2; g.stroke();
    bands.forEach(function (b, i) {
      var hx = fx(+b.frequency_hz, w), hy = dy(GAIN_TYPES[b.type] ? +b.gain_db || 0 : response(n, +b.frequency_hz), h), on = String(b.id) === String(C.band);
      g.beginPath(); g.arc(hx, clamp(hy, 7, h - 7), on ? 8 : 6.5, 0, Math.PI * 2);
      g.fillStyle = b.enabled === false ? dim : BAND_HUES[i % 8]; g.fill();
      if (on) { g.strokeStyle = ink; g.lineWidth = 2; g.stroke(); }
      g.fillStyle = "#111"; g.font = "bold 9px sans-serif"; g.textAlign = "center"; g.textBaseline = "middle"; g.fillText(String(i + 1), hx, clamp(hy, 7, h - 7) + 0.5); g.textAlign = "start"; g.textBaseline = "top";
    });
  }
  function drawComp() {
    var c = D().querySelector("#mxDock canvas.dv-curve"), M = K();
    if (!c || !M) return;
    var n = C.sel, s = M.strip(n), p = Object.assign({ threshold_db: -18, ratio: 2, knee_db: 6, makeup_db: 0 }, s.comp || {}), w = 170, h = 170, dpr = window.devicePixelRatio || 1;
    if (c.width !== w * dpr) { c.width = w * dpr; c.height = h * dpr; c.style.width = w + "px"; c.style.height = h + "px"; }
    var g = c.getContext("2d"), dim = css(c, "--dim", "#888"), amber = css(c, "--amber", "#d99d10"), soft = window.RuachMixDsp ? window.RuachMixDsp.kernel.softKnee : function () { return 0; };
    var X = function (d) { return (d + 60) / 60 * (w - 1); }, Y = function (d) { return h - 1 - (d + 60) / 60 * (h - 1); };
    g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, w, h);
    g.strokeStyle = dim; g.globalAlpha = 0.3; g.strokeRect(0.5, 0.5, w - 1, h - 1);
    g.beginPath(); g.moveTo(X(-60), Y(-60)); g.lineTo(X(0), Y(0)); g.stroke(); g.globalAlpha = 0.6;
    g.setLineDash([3, 3]); g.beginPath(); g.moveTo(X(p.threshold_db), 0); g.lineTo(X(p.threshold_db), h); g.stroke(); g.setLineDash([]); g.globalAlpha = 1;
    g.beginPath();
    var mx = p.mix != null ? clamp(+p.mix, 0, 1) : 1;   // HERESY 1759: the blend's curve, the dry beside the wet
    for (var d = -60; d <= 0; d += 0.5) { var gw = soft(d, p.threshold_db, p.ratio, p.knee_db) + p.makeup_db, o = d + (mx >= 1 ? gw : 20 * Math.log10(Math.max(1e-6, (1 - mx) + mx * Math.pow(10, gw / 20)))); if (d === -60) g.moveTo(X(d), Y(o)); else g.lineTo(X(d), Y(clamp(o, -60, 6))); }
    g.strokeStyle = s.comp && s.comp.on ? amber : dim; g.lineWidth = 2; g.stroke();
  }

  // ---- the meters, each frame
  function frame(force) {
    var M = K(), dock = dockEl();
    if (!M || !dock || dock.hidden) return;
    var now = performance.now();
    if (!force && now - C.lastFrame < 30) return;      // thirty a second is enough for the eye
    C.lastFrame = now;
    var lv = M.S.lv;
    Array.prototype.forEach.call(dock.querySelectorAll(".fd-meter[data-meter]"), function (el) {
      var key = el.dataset.meter, lo = +el.parentNode.dataset.lo, hi = +el.parentNode.dataset.hi, v = lv[key];
      if (!v) return;
      var p0 = M.taper(lo), p1 = M.taper(hi), sc = function (d) { return clamp((M.taper(d) - p0) / (p1 - p0), 0, 1); }, is = el.children;
      for (var c = 0; c < 2; c++) {                  // revealed from below, so the colours stay where the levels are
        is[2 * c].style.clipPath = "inset(" + (100 - sc(v.rms[c]) * 100).toFixed(1) + "% 0 0 0)";
        is[2 * c + 1].style.clipPath = "inset(" + (100 - sc(v.pk[c]) * 100).toFixed(1) + "% 0 0 0)";
        is[4 + c].style.bottom = (sc(v.hold[c]) * 100).toFixed(1) + "%";
        is[4 + c].classList.toggle("is-hot", v.hold[c] > -0.5);
      }
    });
    Array.prototype.forEach.call(dock.querySelectorAll("[data-meter-max]"), function (el) {
      var v = lv[el.dataset.meterMax];
      if (!v) return;
      el.textContent = v.max > -120 ? (v.max > 0 ? "+" : "") + minus(v.max.toFixed(1)) : "−∞";
      el.classList.toggle("is-hot", !!v.clip);
    });
    M.names().concat(M.subs().map(function (x) { return "%" + x.id; })).forEach(function (n) {   // 1563: the buses' too
      var v = lv[n], el = dock.querySelector('.mc-strip[data-n="' + CSS.escape(n) + '"] .mc-gr:not(.mc-ggr) i'), eg = dock.querySelector('.mc-strip[data-n="' + CSS.escape(n) + '"] .mc-ggr i');   // 1760: the gate's beside
      if (el && v) el.style.transform = "scaleX(" + clamp(v.gr / 20, 0, 1).toFixed(3) + ")";
      if (eg && v) eg.style.transform = "scaleX(" + clamp((v.gg || 0) / 40, 0, 1).toFixed(3) + ")";
    });
    var grm = dock.querySelector(".dv-grm:not(.dv-lgrm):not(.dv-ggrm)"), ggm = dock.querySelector(".dv-ggrm");   // HERESY 1760: the gate's its own
    if (ggm && lv[C.sel]) { ggm.firstChild.style.transform = "scaleY(" + clamp((lv[C.sel].gg || 0) / 40, 0, 1).toFixed(3) + ")"; ggm.lastChild.textContent = minus((-(lv[C.sel].gg || 0)).toFixed(1)); }
    if (grm && lv[C.sel]) { grm.firstChild.style.transform = "scaleY(" + clamp(lv[C.sel].gr / 24, 0, 1).toFixed(3) + ")"; grm.lastChild.textContent = minus((-lv[C.sel].gr).toFixed(1)); }
    var lgm = dock.querySelector(".dv-lgrm"), mv = lv["*"];   // HERESY 1544: the master's compressor and limiter
    if (lgm && mv) { lgm.firstChild.style.transform = "scaleY(" + clamp((mv.lim || 0) / 24, 0, 1).toFixed(3) + ")"; lgm.lastChild.textContent = minus((-(mv.lim || 0)).toFixed(1)); }
    var mgr = dock.querySelector('.mc-master .mc-gr:not(.mc-lgr) i'), mlr = dock.querySelector(".mc-master .mc-lgr i");
    if (mgr && mv) mgr.style.transform = "scaleX(" + clamp(mv.gr / 20, 0, 1).toFixed(3) + ")";
    if (mlr && mv) mlr.style.transform = "scaleX(" + clamp((mv.lim || 0) / 20, 0, 1).toFixed(3) + ")";
    var L = M.S.loud;
    Array.prototype.forEach.call(dock.querySelectorAll("[data-loud]"), function (el) {
      var k = el.dataset.loud, v = !L ? null : k === "tp" ? (L.tp > 0 ? 20 * Math.log10(L.tp) : null) : k === "plr" ? (L.tp > 0 && L.i != null ? 20 * Math.log10(L.tp) - L.i : null) : k === "tgt" ? (L.i != null ? L.i - target()[2] : null) : L[k];   // HERESY 1763: plr; 2013: tgt
      el.textContent = k === "tgt" ? targetRead(L ? L.i : null) : v == null ? "—" : minus(v.toFixed(1));
      el.classList.toggle("is-hot", (k === "tp" && v != null && v > -1) || (k === "tgt" && v != null && v > 1));
    });
    Array.prototype.forEach.call(dock.querySelectorAll(".mc-corr i"), function (el) {
      var cr = L ? clamp(L.corr, -1, 1) : 1;
      el.style.left = ((cr + 1) / 2 * 100).toFixed(1) + "%";
      el.classList.toggle("is-bad", cr < 0);
    });
    if (C.tab === "devices" && M.S.playing) {
      if (dock.querySelector("canvas.dv-eq")) drawEq();
      if (dock.querySelector('canvas.dv-spec[data-spec="*"]')) drawSpec();
      if (dock.querySelector("canvas.dv-gonio")) drawGonio();   // HERESY 1538
    }
  }
  // HERESY 1538: the goniometer: each pair of samples a dot, mid (L+R) up and side (L−R) across, scaled to the loudest of the block
  var GL = null, GR2 = null;
  function drawGonio() {
    var c = D().querySelector("#mxDock canvas.dv-gonio"), M = K(), aL = M && M.analyser("*L"), aR = M && M.analyser("*R");
    if (!c || !aL || !aR) return;
    if (!GL || GL.length !== aL.fftSize) { GL = new Float32Array(aL.fftSize); GR2 = new Float32Array(aR.fftSize); }
    aL.getFloatTimeDomainData(GL); aR.getFloatTimeDomainData(GR2);
    var w = c.width, h = c.height, g = c.getContext("2d"), pk = 1e-4;
    for (var i = 0; i < GL.length; i++) { var a = Math.abs(GL[i]) + Math.abs(GR2[i]); if (a > pk) pk = a; }
    var k = (w / 2 - 8) / Math.max(pk, 0.05);
    g.fillStyle = css(c, "--sunk", "#000"); g.globalAlpha = 0.35; g.fillRect(0, 0, w, h); g.globalAlpha = 1;
    g.strokeStyle = css(c, "--dim", "#888"); g.globalAlpha = 0.3; g.beginPath(); g.moveTo(w / 2, 4); g.lineTo(w / 2, h - 4); g.moveTo(4, h / 2); g.lineTo(w - 4, h / 2); g.stroke(); g.globalAlpha = 1;
    g.fillStyle = css(c, "--amber", "#d99d10"); g.globalAlpha = 0.5;
    for (var j = 0; j < GL.length; j += 2) { var mid = (GL[j] + GR2[j]) * 0.5, side = (GL[j] - GR2[j]) * 0.5; g.fillRect(w / 2 + side * k, h / 2 - mid * k, 1.5, 1.5); }
    g.globalAlpha = 1;
  }
  function drawSpec() {
    var c = D().querySelector('#mxDock canvas.dv-spec[data-spec="*"]'), M = K(), an = M && M.analyser("*");
    if (!c || !an) return;
    var w = c.width, h = c.height, g = c.getContext("2d"), bins = new Float32Array(an.frequencyBinCount), rate = (M.info() || {}).rate || 48000;
    an.getFloatFrequencyData(bins);
    g.clearRect(0, 0, w, h);
    g.fillStyle = css(c, "--dim", "#888"); g.globalAlpha = 0.25;
    [100, 1000, 10000].forEach(function (f) { g.fillRect(Math.round(fx(f, w)), 0, 1, h); });
    g.globalAlpha = 1; g.beginPath(); g.moveTo(0, h);
    var sc = specCurve("*", bins, rate, w);            // HERESY 1536: on its own floating scale
    sc.pts.forEach(function (q) { g.lineTo(q[0], h - clamp((q[1] - sc.lo) / (sc.hi - sc.lo), 0, 1) * (h - 6)); });
    g.lineTo(w, h); g.closePath(); g.fillStyle = css(c, "--amber", "#d99d10"); g.globalAlpha = 0.35; g.fill(); g.globalAlpha = 1;
  }

  // ---- what the hand does in the dock
  function stripOf(el) { var st = el.closest("[data-n]"); return st ? st.dataset.n : ""; }
  function select(n, tab) {
    C.sel = n;
    if (tab) C.tab = tab;
    if (n && n.charAt(0) !== "~" && n.charAt(0) !== "@" && n.charAt(0) !== "%" && n !== "*" && K().S.focus !== n) K().select(n);   // 1543: a VCA is no lane (1563: nor a bus)
    paint();
  }
  function onClick(e) {
    var num = e.target.closest && e.target.closest(".kn-out, .mc-db");   // HERESY 1758: a number clicked, a value typed
    if (num && K()) {
      var hk = num.closest(".kn"), rd = num.closest(".mc-read"), fd0 = rd && rd.previousElementSibling;
      if (hk) { editOpen(hk, "knob"); return; }
      if (fd0 && fd0.classList.contains("fd")) { editOpen(fd0, "fader"); return; }
    }
    var dm = e.target.closest && e.target.closest('[data-act="dockmode"]');   // HERESY 1967
    if (dm) {
      if (dm.disabled) return;                         // HERESY 2900: one screen
      if (dm.dataset.v === "window") { popOpen(); return; }   // HERESY 1983: the hand's click opens it (the browser asks for one)
      popClose();
      try { localStorage.setItem("yue2.mixer.dockMode", dm.dataset.v); } catch (x) { /* a private window */ }
      paint(); window.dispatchEvent(new Event("resize"));
      return;
    }
    var b = e.target.closest && e.target.closest("[data-act]"), M = K();
    if (!b || !M || b.disabled) return;
    var act = b.dataset.act, n = stripOf(b), v = b.dataset.v, s;
    if (act === "tab") { C.tab = v; paint(); return; }
    if (act === "select") { select(n, "devices"); return; }
    if (act === "pick") { select(v, "devices"); return; }
    if (act === "eq" || act === "comp" || act === "lim" || act === "gate") { C.focusCard = act; select(n, "devices"); var cd = D().querySelector("#mxDock .dv-" + (act === "eq" ? "eqc" : act === "lim" ? "limc" : act === "gate" ? "gatec" : "compc")); if (cd) cd.scrollIntoView({ block: "nearest", inline: "nearest" }); return; }   // 1544: lim; 1760: gate
    if (act === "msave") {                            // HERESY 1533
      var inp = D().querySelector("#mxDock .mm-name"), nm = inp ? inp.value.trim() : "";
      if (!nm) { if (inp) inp.focus(); return; }
      (window.HeresyNames ? window.HeresyNames.ask(nm, { max: 80 }) : Promise.resolve(nm)).then(function (v) {   // HERESY 2462: the names' rule, asked about
        if (!v) { if (inp) inp.focus(); return null; }
        // HERESY 3573 (A-47): a name kept already is asked about before it is written over
        return !M.mixes.list().some(function (m) { return m.name === v; }) || !window.HeresyDialog ? v
          : window.HeresyDialog.confirm(tr("A mix «{0}» is kept already: put this one in its place?").replace("{0}", v), { ok: tr("Replace"), cancel: tr("Cancel") }).then(function (yes) { return yes === true ? v : null; });
      }).then(function (v) {
        if (!v) return;
        M.mixes.saveAs(v).then(function () { paint(); }, function (e) { var k = M.mixes.lab(); k.err = e.message || String(e); paint(); });
      });
      return;
    }
    if (act === "mload") { M.mixes.load(v); C.tab = "mixes"; paint(); return; }
    if (act === "mdel") {
      var ask = window.HeresyDialog ? window.HeresyDialog.confirm(tr("Delete the mix «{0}»?").replace("{0}", v), { ok: tr("Delete"), cancel: tr("Cancel"), danger: true }) : Promise.resolve(window.confirm(v));
      ask.then(function (yes) { if (yes === true) M.mixes.del(v).then(function () { paint(); }, function (e) { var k = M.mixes.lab(); k.err = e.message || String(e); paint(); }); });
      return;
    }
    if (act === "mon") { M.monitor(v); Array.prototype.forEach.call(D().querySelectorAll('#mxDock [data-act="mon"][data-v="' + v + '"]'), function (x) { var on2 = !!M.monitor()[v]; x.classList.toggle("is-on", on2); x.setAttribute("aria-pressed", on2); }); return; }   // HERESY 1536
    if (act === "way") { M.way(v); Array.prototype.forEach.call(D().querySelectorAll('#mxDock [data-act="way"]'), function (x) { var on3 = x.dataset.v === M.way(); x.classList.toggle("is-on", on3); x.setAttribute("aria-checked", on3); }); return; }   // HERESY 2865
    if (act === "peaks") { M.resetLoud(); return; }
    if (act === "loudreset") { M.resetLoud(); return; }
    if (act === "target") { targetOpen(b); return; }   // HERESY 2013
    if (act === "insgate" || act === "insplug") { runInsert(C.sel, act, v); return; }   // HERESY 1561: a job on Forge, its undo the versions
    if (act === "orchmode") { INS.mode[C.sel] = v; paint(); return; }   // HERESY 1885: the orchestra's mode for this strip
    if (act === "insorch") { runOrchestra(C.sel, +v); return; }         // HERESY 1885: rendered on Forge, the strip's new version
    if (act === "mprint") { runPrint(v); return; }
    if (act === "lnkadd" || act === "lnkoff" || act === "lnkup" || act === "lnkdown" || act === "lnkdel" || act === "lnkprm" || act === "lnkvst" || act === "lnkvstx") { chEdit(C.sel, act, v); return; }   // HERESY 3122; DAW Ф4 · 06: a plugin's knobs
    if (act === "lnkvstre") { chVstReaudit(v.slice(v.indexOf("|") + 1)); return; }   // HERESY 3248
    if (act === "lnkvstcp") { var cl = (chGet(C.sel).links[+v] || {}).params || {}; if (cl.plugin) { CH.vclip = { plugin: String(cl.plugin), state: String(cl.state || "") }; paint(); } return; }   // HERESY 3262
    if (act === "lnkvstpa") { chEdit(C.sel, act, v); return; }
    if (act === "lnkset") { CH.open[C.sel + "|" + v] = !CH.open[C.sel + "|" + v]; paint(); return; }
    if (act === "insrender") { chRender(C.sel); return; }
    if (act === "insbounce") { chRebounce(C.sel); return; }   // HERESY 3165
    if (act === "insstop") { chStop(C.sel); return; }
    if (act === "insback") {                          // the version the lane's render was made from
      var stb = (M.info().strips || []).filter(function (x) { return x.name === C.sel; })[0], vb = stb && stb.versions.filter(function (x) { return x.path === M.versionOf(C.sel); })[0];
      if (vb && vb.insert && vb.insert.from) { M.setVersion(C.sel, vb.insert.from); paint(); }
      return;
    }
    if (act === "inspipes") { CH.pipesOpen[C.sel] = !CH.pipesOpen[C.sel]; if (CH.pipesOpen[C.sel]) CH.pipes = null; paint(); return; }   // asked anew each time it opens
    if (act === "insload") { chLoad(C.sel, +v); return; }
    if (act === "inssave") { chSave(C.sel); return; }
    if (act === "solo" && e.altKey && M.clearSolo) { M.clearSolo(); return; }   // HERESY 1754: Alt+click on an S, every solo off
    M.mark();
    if (act === "fend") { M.setBus("master", "end_s", Math.max(0.05, Math.round(M.pos() * 1000) / 1000)); paint(); return; }   // HERESY 1756
    if (act === "fendclear") { M.setBus("master", "end_s", null); paint(); return; }
    if (act === "addvca") { var gid = M.groupAdd(C.sel && M.names().indexOf(C.sel) >= 0 ? [C.sel] : []); if (gid) select("@" + gid, "devices"); return; }   // HERESY 1543
    if (act === "addbus") { var sid = M.subAdd(C.sel && M.names().indexOf(C.sel) >= 0 ? [C.sel] : []); if (sid) select("%" + sid, "devices"); return; }   // HERESY 1563
    if (act === "smember") { var sb2 = subOf2(C.sel); if (sb2) M.subSet(sb2.id, "members", sb2.members.indexOf(v) >= 0 ? sb2.members.filter(function (y) { return y !== v; }) : sb2.members.concat([v])); paint(); return; }
    if (act === "sdel") { var sd2 = subOf2(C.sel); if (sd2) { M.subDel(sd2.id); C.sel = ""; C.tab = "mixer"; } paint(); return; }
    if (act === "gmute" || act === "gsolo") { var gm = grp(n); if (gm) M.groupSet(gm.id, act.slice(1), !gm[act.slice(1)]); paint(); return; }
    if (act === "gmember") { var gg = grp(C.sel); if (gg) M.groupSet(gg.id, "members", gg.members.indexOf(v) >= 0 ? gg.members.filter(function (y) { return y !== v; }) : gg.members.concat([v])); paint(); return; }
    if (act === "gdel") { var gd = grp(C.sel); if (gd) { M.groupDel(gd.id); C.sel = ""; C.tab = "mixer"; } paint(); return; }
    if (act === "mute" || act === "solo" || act === "invert") { s = M.strip(n); M.set(n, act, !s[act]); return; }
    if (act === "bmute" || act === "bmute-dev") { var bus = b.closest("[data-bus]") ? b.closest("[data-bus]").dataset.bus : (C.sel === "~room" ? "reverb" : "delay"); M.setBus(bus, "mute", !M.S.buses[bus].mute); paint(); return; }
    if (act === "preset") { M.setBus("reverb", "preset", v); paint(); return; }
    if (act === "dtime") { M.setBus("delay", "time_ms", +v); paint(); return; }
    if (act === "dnote") { var bpm = clamp(+((D().querySelector("#mxDock .dv-bpm") || {}).value) || 120, 20, 400); C.bpm = bpm; M.setBus("delay", "time_ms", clamp(Math.round(+v * 60000 / bpm * 100) / 100, 5, 2000)); paint(); return; }
    if (act === "version") { M.setVersion(C.sel, v); paint(); return; }
    if (act === "eqon") { var had = !!M.strip(C.sel).eq; editBand(C.sel, "", function (x, eq) { eq.on = had ? !eq.on : true; }); paint(); return; }   // HERESY 3573 (A-96): a strip with no EQ yet: the first press turns it on
    if (act === "limon") { s = M.strip(C.sel); M.set(C.sel, "limit", Object.assign({}, s.limit || { on: false }, { on: !(s.limit && s.limit.on) })); paint(); return; }   // HERESY 1544
    if (act === "compon") { s = M.strip(C.sel); M.set(C.sel, "comp", Object.assign({}, s.comp || { on: false }, { on: !(s.comp && s.comp.on) })); paint(); return; }
    if (act === "gateon") { s = M.strip(C.sel); M.set(C.sel, "gate", Object.assign({}, s.gate || { on: false }, { on: !(s.gate && s.gate.on) })); paint(); return; }   // HERESY 1760
    if (act === "cpreset") {
      if (v === "Duck") { M.set(C.sel, "comp", { on: true, threshold_db: -28, ratio: 2.5, attack_ms: 15, release_ms: 250, knee_db: 6, makeup_db: 0, key: "lead_vocal" }); paint(); return; }   // HERESY 1537
      var pr = COMP_PRESETS.filter(function (x) { return x[0] === v; })[0]; if (pr) M.set(C.sel, "comp", Object.assign({ on: true }, pr[1])); paint(); return;
    }
    if (act === "ckey") { s = M.strip(C.sel); M.set(C.sel, "comp", Object.assign({}, s.comp || { on: true }, { on: true, key: v })); paint(); return; }   // HERESY 1537
    if (act === "band") { C.band = v; paint(); return; }
    if (act === "addband") { addBand(C.sel, 1000, 0); return; }
    if (act === "flat") { editBand(C.sel, "", function (x, eq) { eq.bands = []; }); C.band = ""; paint(); return; }
    if (act === "btype") { editBand(C.sel, C.band, function (x) { if (x) { x.type = v; if (!GAIN_TYPES[v]) x.gain_db = 0; } }); paint(); return; }
    if (act === "benable") { editBand(C.sel, C.band, function (x) { if (x) x.enabled = x.enabled === false; }); paint(); return; }
    if (act === "bdel") { editBand(C.sel, C.band, function (x, eq) { eq.bands = eq.bands.filter(function (y) { return String(y.id) !== String(C.band); }); }); C.band = ""; paint(); return; }
  }
  function addBand(n, f, gdb) {
    var M = K(), s = M.strip(n), bands = s.eq ? s.eq.bands : [], rate = (M.info() || {}).rate || 48000;
    if (bands.length >= 8) return;
    var id = "b" + Date.now().toString(36);
    var type = f < 60 ? "highpass" : f > 14000 ? "high_shelf" : "peak";
    M.mark();
    editBand(n, "", function (x, eq) { eq.on = true; eq.bands.push({ id: id, type: type, enabled: true, frequency_hz: Math.round(clamp(f, 20, 0.45 * rate)), gain_db: GAIN_TYPES[type] ? Math.round(clamp(gdb, -12, 12) * 10) / 10 : 0, q: type === "peak" ? 1 : 0.707 }); });
    C.band = id;
    paint();
  }
  // knobs and faders under the hand
  function onDown(e) {
    var M = K();
    if (!M || e.button !== 0) return;
    var row = e.target.closest && e.target.closest("#mxDock .mc-tabs"), panel = $("dawPanel");   // HERESY 1967: the floating console moved by its tabs' row
    if (row && dockMode() === "float" && panel && !e.target.closest("button, input, select")) {
      e.preventDefault();
      var dock = dockEl(), r = dock.getBoundingClientRect(), dx = e.clientX - r.left, dy = e.clientY - r.top, x = r.left, y = r.top;
      var mv = function (ev) {
        x = Math.max(0, Math.min(innerWidth - 120, ev.clientX - dx)); y = Math.max(0, Math.min(innerHeight - 60, ev.clientY - dy));
        panel.style.setProperty("--mx-fx", Math.round(x) + "px"); panel.style.setProperty("--mx-fy", Math.round(y) + "px");
      };
      var up = function () {
        document.removeEventListener("pointermove", mv); document.removeEventListener("pointerup", up);
        try { localStorage.setItem("yue2.mixer.dockXY", JSON.stringify([Math.round(x), Math.round(y)])); } catch (x2) { /* a private window */ }
        floatFit();                                  // HERESY 3285: let go too low, it climbs back into the screen
      };
      document.addEventListener("pointermove", mv); document.addEventListener("pointerup", up);
      return;
    }
    var kn = e.target.closest && e.target.closest(".kn"), fd = e.target.closest && e.target.closest(".fd-track"), eqc = e.target.closest && e.target.closest("canvas.dv-eq");
    if (kn) {
      e.preventDefault();
      // HERESY 3573 (A-46): the pointer captured on the press takes the click from the number under it, so it never opened: on the number it is captured
      // once the hand moves
      var num = !!e.target.closest(".kn-out");
      if (!num) M.mark();
      C.drag = { kind: "knob", el: kn, y: e.clientY, shift: e.shiftKey, wait: num, x0: toPos(P[kn.dataset.k], get(kn.dataset.kt, kn.dataset.n, kn.dataset.k)) };
      if (!num) try { kn.setPointerCapture(e.pointerId); } catch (x) { /* gone */ }
      kn.focus({ preventScroll: true });
      return;
    }
    if (fd) {
      e.preventDefault();
      M.mark();
      var el = fd.closest(".fd"), r = fd.getBoundingClientRect(), lo = +el.dataset.lo, hi = +el.dataset.hi, p0 = M.taper(lo), p1 = M.taper(hi);
      var capY = r.bottom - (M.taper(get(el.dataset.kt, el.dataset.n, el.dataset.k)) - p0) / (p1 - p0) * r.height;
      C.drag = { kind: "fader", el: el, y: e.clientY, h: r.height, shift: e.shiftKey, x0: (M.taper(get(el.dataset.kt, el.dataset.n, el.dataset.k)) - p0) / (p1 - p0) };
      if (Math.abs(e.clientY - capY) > 12) {       // a click off the cap puts it there
        C.drag.x0 = clamp((r.bottom - e.clientY) / r.height, 0, 1); C.drag.y = e.clientY;
        setFader(el, C.drag.x0);
      }
      try { fd.setPointerCapture(e.pointerId); } catch (x) { /* gone */ }
      fd.focus({ preventScroll: true });
      return;
    }
    if (eqc) eqDown(e, eqc);
  }
  function setFader(el, x) {
    var M = K(), lo = +el.dataset.lo, hi = +el.dataset.hi, p0 = M.taper(lo), p1 = M.taper(hi), v = M.untaper(p0 + clamp(x, 0, 1) * (p1 - p0));
    v = clamp(Math.round(v * 10) / 10, lo, hi);
    put(el.dataset.kt, el.dataset.n, el.dataset.k, v);
    faderValue(el, v);
    var o = el.parentNode.querySelector(".mc-db");
    if (o) o.textContent = fdb(v);
  }
  function onMove(e) {
    var d = C.drag;
    if (!d) return;
    var fine = e.shiftKey ? 0.2 : 1;
    if (d.kind === "knob") {
      if (d.wait) {
        if (Math.abs(e.clientY - d.y) < 4) return;
        d.wait = false; K().mark();
        try { d.el.setPointerCapture(e.pointerId); } catch (x2) { /* gone */ }
      }
      var p = P[d.el.dataset.k], x = d.x0 + (d.y - e.clientY) / 180 * fine;
      if (e.shiftKey !== d.shift) { d.shift = e.shiftKey; d.x0 = toPos(p, get(d.el.dataset.kt, d.el.dataset.n, d.el.dataset.k)); d.y = e.clientY; return; }
      put(d.el.dataset.kt, d.el.dataset.n, d.el.dataset.k, fromPos(p, x));
      paintKnob(d.el); after(d.el);
    } else if (d.kind === "fader") {
      if (e.shiftKey !== d.shift) { d.shift = e.shiftKey; var M = K(), lo = +d.el.dataset.lo, hi = +d.el.dataset.hi; d.x0 = (M.taper(get(d.el.dataset.kt, d.el.dataset.n, d.el.dataset.k)) - M.taper(lo)) / (M.taper(hi) - M.taper(lo)); d.y = e.clientY; return; }
      setFader(d.el, d.x0 + (d.y - e.clientY) / d.h * fine);
    } else if (d.kind === "band") eqMove(e);
  }
  function onUp() { if (C.drag && C.drag.kind === "band") paint(); C.drag = null; }
  function after(el) {                                // what else shows the value just turned
    var k = el.dataset.k;
    if (k.indexOf("comp.") === 0) drawComp();
    if (k.indexOf("band.") === 0) { drawEq(); eqMini(C.sel); }
  }
  function onDbl(e) {
    var kn = e.target.closest && e.target.closest(".kn"), fd = e.target.closest && e.target.closest(".fd-track"), eqc = e.target.closest && e.target.closest("canvas.dv-eq");
    if (kn) { K().mark(); put(kn.dataset.kt, kn.dataset.n, kn.dataset.k, P[kn.dataset.k].def); paintKnob(kn); after(kn); return; }
    if (fd) { var el = fd.closest(".fd"); K().mark(); put(el.dataset.kt, el.dataset.n, el.dataset.k, 0); faderValue(el, 0); var o = el.parentNode.querySelector(".mc-db"); if (o) o.textContent = fdb(0); return; }
    if (eqc) { var r = eqc.getBoundingClientRect(); if (!hitBand(eqc, e.clientX - r.left, e.clientY - r.top)) addBand(C.sel, xf(e.clientX - r.left, r.width), yd(e.clientY - r.top, r.height)); }
  }
  function onWheel(e) {
    var kn = e.target.closest && e.target.closest(".kn"), fd = e.target.closest && e.target.closest(".fd-track"), eqc = e.target.closest && e.target.closest("canvas.dv-eq"), M = K();
    if (!M || !(kn || fd || eqc)) return;
    e.preventDefault();
    var now = performance.now();
    if (now - C.wheelAt > 700) M.mark();
    C.wheelAt = now;
    var step = (e.deltaY < 0 ? 1 : -1) * (e.shiftKey ? 0.004 : 0.02);
    if (kn) { var p = P[kn.dataset.k]; put(kn.dataset.kt, kn.dataset.n, kn.dataset.k, fromPos(p, toPos(p, get(kn.dataset.kt, kn.dataset.n, kn.dataset.k)) + step)); paintKnob(kn); after(kn); return; }
    if (fd) { var el = fd.closest(".fd"), lo = +el.dataset.lo, hi = +el.dataset.hi; setFader(el, (M.taper(get(el.dataset.kt, el.dataset.n, el.dataset.k)) - M.taper(lo)) / (M.taper(hi) - M.taper(lo)) + step); return; }
    if (eqc) {
      var r = eqc.getBoundingClientRect(), hit = hitBand(eqc, e.clientX - r.left, e.clientY - r.top) || band(C.sel, C.band);
      if (!hit) return;
      C.band = String(hit.id);
      editBand(C.sel, hit.id, function (b) { if (b) b.q = clamp(Math.round(+b.q * (e.deltaY < 0 ? 1.12 : 1 / 1.12) * 1000) / 1000, 0.2, 10); });
      drawEq(); eqMini(C.sel);
      var qk = D().querySelector('#mxDock .kn[data-k="band.q"]'); if (qk) paintKnob(qk);
    }
  }
  function onKey(e) {
    var kn = e.target.closest && e.target.closest(".kn"), fd = e.target.closest && e.target.closest(".fd-track"), M = K();
    if (!M || !(kn || fd) || e.ctrlKey || e.metaKey || e.altKey) return;
    if (/^[0-9.\-\u2212]$/.test(e.key) || e.key === "Enter") {   // HERESY 1758: a digit typed opens the field with it; Enter with the value
      e.preventDefault(); e.stopPropagation();
      if (kn) editOpen(kn, "knob", e.key === "Enter" ? null : e.key); else editOpen(fd.closest(".fd"), "fader", e.key === "Enter" ? null : e.key);
      return;
    }
    var dir = { ArrowUp: 1, ArrowRight: 1, ArrowDown: -1, ArrowLeft: -1, PageUp: 5, PageDown: -5 }[e.key];
    if (e.key === "Home" || e.key === "End" || dir) { e.preventDefault(); e.stopPropagation(); } else return;
    M.mark();
    if (kn) {
      var p = P[kn.dataset.k], v = get(kn.dataset.kt, kn.dataset.n, kn.dataset.k);
      v = e.key === "Home" ? p.min : e.key === "End" ? p.max : p.taper ? fromPos(p, toPos(p, v) + dir * 0.01) : clamp(+(v + dir * p.step * (e.shiftKey ? 1 : 5)).toFixed(4), p.min, p.max);
      put(kn.dataset.kt, kn.dataset.n, kn.dataset.k, v); paintKnob(kn); after(kn);
    } else {
      var el = fd.closest(".fd"), cur = get(el.dataset.kt, el.dataset.n, el.dataset.k), lo = +el.dataset.lo, hi = +el.dataset.hi;
      var nv = e.key === "Home" ? lo : e.key === "End" ? hi : clamp(Math.round((cur + dir * (e.shiftKey ? 0.1 : 0.5)) * 10) / 10, lo, hi);
      put(el.dataset.kt, el.dataset.n, el.dataset.k, nv); faderValue(el, nv); var o = el.parentNode.querySelector(".mc-db"); if (o) o.textContent = fdb(nv);
    }
  }
  // the EQ's curve under the hand
  function hitBand(c, x, y) {
    var M = K(), s = M.strip(C.sel), w = c.getBoundingClientRect().width, h = c.getBoundingClientRect().height, best = null, bd = 14;
    (s.eq ? s.eq.bands : []).forEach(function (b) {
      var hx = fx(+b.frequency_hz, w), hy = clamp(dy(GAIN_TYPES[b.type] ? +b.gain_db || 0 : response(C.sel, +b.frequency_hz), h), 7, h - 7), d = Math.hypot(hx - x, hy - y);
      if (d < bd) { bd = d; best = b; }
    });
    return best;
  }
  function eqDown(e, c) {
    var r = c.getBoundingClientRect(), b = hitBand(c, e.clientX - r.left, e.clientY - r.top);
    if (!b) return;
    e.preventDefault();
    K().mark();
    C.band = String(b.id);
    C.drag = { kind: "band", c: c, id: String(b.id), x: e.clientX, y: e.clientY, f0: +b.frequency_hz, g0: +b.gain_db || 0 };
    try { c.setPointerCapture(e.pointerId); } catch (x) { /* gone */ }
    drawEq();
  }
  function eqMove(e) {
    var d = C.drag, r = d.c.getBoundingClientRect(), fine = e.shiftKey ? 0.2 : 1, rate = (K().info() || {}).rate || 48000;
    var x = fx(d.f0, r.width) + (e.clientX - d.x) * fine, f = clamp(Math.round(xf(x, r.width)), 20, Math.floor(0.45 * rate));
    var gdb = clamp(Math.round((d.g0 + (d.y - e.clientY) * fine / ((r.height / 2 - 6) / DBR)) * 10) / 10, -12, 12);
    editBand(C.sel, d.id, function (b) { if (b) { b.frequency_hz = f; if (GAIN_TYPES[b.type]) b.gain_db = gdb; } });
    drawEq(); eqMini(C.sel);
    Array.prototype.forEach.call(D().querySelectorAll('#mxDock .kn[data-kt="e"]'), paintKnob);
  }
  function onMenu(e) {
    var c = e.target.closest && e.target.closest("canvas.dv-eq");
    if (!c) return;
    var r = c.getBoundingClientRect(), b = hitBand(c, e.clientX - r.left, e.clientY - r.top);
    if (!b) return;
    e.preventDefault();
    K().mark();
    editBand(C.sel, b.id, function (x, eq) { eq.bands = eq.bands.filter(function (y) { return String(y.id) !== String(b.id); }); });
    if (C.band === String(b.id)) C.band = "";
    paint();
  }

  // ---- what the mixer says
  function changed(d) {
    var M = K(), dock = dockEl();
    if (!M || !dock || dock.hidden) return;
    if (C.drag) return;                               // the hand's own turn: drawn as it turns
    if (!d || (!d.n && !d.bus)) { paint(); return; }
    if (d.bus) {
      Array.prototype.forEach.call(dock.querySelectorAll('[data-kt="b"]'), function (el) {
        if (el.classList.contains("kn")) { paintKnob(el); return; }
        var v = get("b", "", el.dataset.k), o = el.parentNode.querySelector(".mc-db");
        faderValue(el, v);
        if (o) o.textContent = fdb(v);
      });
      return;
    }
    var n = d.n, st = dock.querySelector('.mc-strip[data-n="' + CSS.escape(n) + '"]'), s = M.strip(n);
    M.names().forEach(function (m) { var r = dock.querySelector('.mc-strip[data-n="' + CSS.escape(m) + '"]'); if (r) r.classList.toggle("is-quiet", !M.audible(m)); });
    if (st) {
      Array.prototype.forEach.call(st.querySelectorAll(".kn"), paintKnob);
      var fd = st.querySelector(".fd");
      if (fd) { faderValue(fd, s.gain_db); st.querySelector(".mc-db").textContent = fdb(s.gain_db); }
      ["mute", "solo", "invert"].forEach(function (k) { var b = st.querySelector('[data-act="' + k + '"]'); if (b) { b.classList.toggle("is-on", !!s[k]); b.setAttribute("aria-pressed", !!s[k]); } });
      var eqs = st.querySelector('[data-act="eq"]'), cps = st.querySelector('[data-act="comp"]');
      if (eqs) eqs.classList.toggle("is-on", !!(s.eq && s.eq.on && s.eq.bands.some(function (b) { return b.enabled !== false; })));
      if (cps) cps.classList.toggle("is-on", !!(s.comp && s.comp.on));
      var gts = st.querySelector('[data-act="gate"]'); if (gts) gts.classList.toggle("is-on", !!(s.gate && s.gate.on));   // HERESY 1760
      eqMini(n);
    }
    if (C.tab === "devices" && C.sel === n) {
      if (d.key === "version" || d.key === "muted") paint();
      else { Array.prototype.forEach.call(dock.querySelectorAll(".dv-row .kn"), paintKnob); drawEq(); drawComp(); }
    }
  }
  function wire(body) {                            // HERESY 1983: the page's body, or the console's own window's
    body.addEventListener("click", function (e) { if (e.target.closest && e.target.closest("#mxDock")) onClick(e); });
    body.addEventListener("pointerdown", function (e) { if (e.target.closest && e.target.closest("#mxDock")) onDown(e); });
    body.addEventListener("pointermove", function (e) { if (C.drag) onMove(e); });
    body.addEventListener("pointerup", function (e) { if (C.drag) onUp(e); });
    body.addEventListener("pointercancel", function () { C.drag = null; });
    body.addEventListener("dblclick", function (e) { if (e.target.closest && e.target.closest("#mxDock")) onDbl(e); });
    body.addEventListener("wheel", function (e) { if (e.target.closest && e.target.closest("#mxDock")) onWheel(e); }, { passive: false });
    body.addEventListener("keydown", function (e) { if (e.target.closest && e.target.closest("#mxDock")) onKey(e); });
    body.addEventListener("contextmenu", function (e) { if (e.target.closest && e.target.closest("#mxDock")) onMenu(e); });
    body.addEventListener("change", function (e) { if (e.target.classList && e.target.classList.contains("dv-bpm")) C.bpm = clamp(+e.target.value || 120, 20, 400); });
    body.addEventListener("change", function (e) {   // HERESY 1563: a bus's name, kept as it is left
      var inp = e.target.closest && e.target.closest("#mxDock .dv-busname"), bx = inp && subOf2(C.sel);
      if (!bx) return;
      var nm = inp.value.trim().slice(0, 40);
      if (nm && nm !== bx.name && window.HeresyNames && window.HeresyNames.refusal(nm, { max: 40 })) {   // HERESY 2462: asked about, else its name as it was
        window.HeresyNames.ask(nm, { max: 40 }).then(function (v) { if (v && v !== bx.name) { K().mark(); K().subSet(bx.id, "name", v); } paint(); });
        return;
      }
      if (nm && nm !== bx.name) { K().mark(); K().subSet(bx.id, "name", nm); paint(); }
    });
    body.addEventListener("change", function (e) {   // HERESY 1543: a VCA's name, kept as it is left
      var inp = e.target.closest && e.target.closest("#mxDock .dv-vcaname"), gx = inp && grp(C.sel);
      if (!gx) return;
      var nm = inp.value.trim().slice(0, 40);
      if (nm && nm !== gx.name && window.HeresyNames && window.HeresyNames.refusal(nm, { max: 40 })) {   // HERESY 2462
        window.HeresyNames.ask(nm, { max: 40 }).then(function (v) { if (v && v !== gx.name) { K().mark(); K().groupSet(gx.id, "name", v); } paint(); });
        return;
      }
      if (nm && nm !== gx.name) { K().mark(); K().groupSet(gx.id, "name", nm); paint(); }
    });
    body.addEventListener("change", function (e) {   // DAW Ф4 · 06: a plugin's number knob, kept as it is left; a knob looked for by its name
      var fq = e.target.closest && e.target.closest("#mxDock .dv-vstq");
      if (fq) { CH.vq[fq.dataset.i] = fq.value.trim().slice(0, 60); paint(); return; }
      var kw = e.target.closest && e.target.closest("#mxDock .dv-vstw");   // HERESY 3266, the verifier's follow-up of 04.12: a knob in the plugin's own words, kept as «t:» and its words
      if (kw) { var kt = kw.value.trim().slice(0, 120), kk = String(kw.dataset.lnk || "").split("|"); if (!kt || !K()) { paint(); return; } chEdit(C.sel, "lnkvst", kk[0] + "|" + kk[1] + "|t:" + kt); return; }
      var kn = e.target.closest && e.target.closest("#mxDock .dv-vstk");
      if (!kn || !K()) return;
      var ka = String(kn.dataset.lnk || "").split("|"), kx = parseFloat(kn.value);
      if (!isFinite(kx)) { paint(); return; }
      chEdit(C.sel, "lnkvstn", ka[0] + "|" + ka[1] + "|" + Math.min(+kn.max, Math.max(+kn.min, kx)));
    });
    body.addEventListener("change", function (e) {   // HERESY 3122: a link's number, kept as it is left
      var inp = e.target.closest && e.target.closest("#mxDock .dv-lnum");
      if (!inp || !K()) return;
      var a = String(inp.dataset.lnk || "").split("|"), c = chGet(C.sel), l = c.links[+a[0]], x = parseFloat(inp.value);
      if (!l || !isFinite(x)) { paint(); return; }
      l.params = l.params || {};
      l.params[a[1]] = Math.min(+inp.max, Math.max(+inp.min, x));
      K().insSet(C.sel, c);
      paint();
    });
    body.addEventListener("change", function (e) {   // HERESY 3122: a chain's name, kept as it is left
      var inp = e.target.closest && e.target.closest("#mxDock .dv-insname");
      if (!inp || !K()) return;
      var c = chGet(C.sel), nm = inp.value.replace(/\s+/g, " ").trim().slice(0, 60);
      if (nm === (c.name || "")) return;
      var put = function (v) { c.name = v; K().insSet(C.sel, c); paint(); };
      if (nm && window.HeresyNames && window.HeresyNames.refusal(nm, { max: 60 })) { window.HeresyNames.ask(nm, { max: 60 }).then(function (v) { if (v) put(v); else paint(); }); return; }
      put(nm);
    });
    body.addEventListener("keydown", function (e) {   // HERESY 3122: Enter in a chain's name or a link's number keeps it
      if (e.key === "Enter" && e.target.classList && (e.target.classList.contains("dv-insname") || e.target.classList.contains("dv-lnum") || e.target.classList.contains("dv-vstk") || e.target.classList.contains("dv-vstq"))) { e.preventDefault(); e.target.blur(); }
    });
    body.addEventListener("keydown", function (e) {   // HERESY 1533: Enter in the name saves
      if (e.key === "Enter" && e.target.classList && e.target.classList.contains("mm-name")) { e.preventDefault(); var b = D().querySelector('#mxDock [data-act="msave"]'); if (b) b.click(); }
    });
  }
  function init() {
    var M = K();
    if (!M) return;
    dockPlace();                                     // HERESY 1967
    M.on("paint", paint);
    M.on("frame", function () { frame(false); });
    M.on("change", changed);
    M.on("mixes", function () { if (C.tab === "mixes") paint(); else { var t = D().querySelector('#mxDock .mc-tab[data-v="mixes"]'); if (t) t.textContent = tr("Mixes") + (M.mixes.list().length ? " \u00b7 " + M.mixes.list().length : ""); } });   // HERESY 1533
    M.on("select", function (n) { if (n && n !== C.sel) { C.sel = n; if (C.tab === "devices") paint(); else Array.prototype.forEach.call(D().querySelectorAll("#mxDock .mc-strip[data-n]"), function (r) { r.classList.toggle("is-sel", r.dataset.n === n); }); var dt = D().querySelector('#mxDock .mc-tab[data-v="devices"]'); if (dt) { dt.disabled = false; dt.innerHTML = esc(tr("Devices")) + ' · <b translate="no">' + esc(selTitle()) + "</b>"; } } });
    var body = $("mxBody");
    if (!body) return;
    wire(body);
    if (window.ResizeObserver) new ResizeObserver(function () { if (C.tab === "devices") drawEq(); }).observe(body);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();

  window.addEventListener("ruach-lang", function () { var d = $("mxDock"); if (d && !d.hidden) paint(); });   // HERESY 3570: its names fitted to their boxes in the new language
  window.HeresyConsole = { targetHtml: targetHtml, targetOpen: targetOpen, targetRead: targetRead,   // HERESY 2013, for the checks
                           paint: paint, state: function () { return { sel: C.sel, tab: C.tab, band: C.band }; }, select: select, typed: function (k, t) { return typed(P[k], t); },   // HERESY 1758
    chains: { reset: function () { INS.plugins = null; INS.plNext = null; INS.all = null; INS.orch = {}; CH.caps = null; CH.pipes = null; CH.run = {}; CH.note = {}; CH.open = {}; CH.pipesOpen = {}; CH.vst = null; CH.vinfo = {}; CH.vq = {}; CH.vre = {}; CH.vbig = {}; CH.vwant = {}; CH.vclip = null; } },   // HERESY 3122: for the checks (DAW Ф4 · 06: the plugins asked again)
    response: response };
})();
