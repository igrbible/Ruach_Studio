// HERESY 3488 (Viktor 20.11.2026, his memo 27: «Гайд делать не так, как делают все маленькими плашечками… написать для каждой комнаты текстовый
// скрипт… наговорить… прометить таймстемпами… чтобы за этой студией был живой голос»; 23.12.2026: «пусть начинает воплощать нашу идею интерактивного
// экскурсовода Студии»): the Guided Tour. A guide walks through a room, step by step: the thing it speaks of stands in the light, the text and the
// voice go together, and it remembers in each room where you stopped. ☰ › Guided Tour or Shift+F1 (F1 stays the written guide); a first start offers
// it once, in a window that takes a «Not now», and never again unasked.
// All of it behind one switch, Engine → Defaults → «Guided Tour (experimental)» (yue2.guidedTour, kept with the other settings, off until Viktor's word): off, there is
// no line in ☰, no key (Shift+F1 opens the written guide, as it did), no offer, and not one file of the tour is asked for.
//
// The words are files beside the guide (docs/tour/, served by the lab at /lab/guide/tour/), so a translation or a voice comes without code:
//   rooms.json            the rooms in the tour's order: {id, name, tab (one of the bar's, or «engine»), own (the bar's word for this tab is another room's: the DAW is the
//                         Refiner's), here (what is seen when one is in it), next (where its last words lead, when not to the next in the list), steps: [{id, on: [selectors, the first one seen is lit], needs (one of NEEDS below: what must be there first, said while it is not), run (a selector: with it in sight the page shows a training made already, said too), unless (a selector: with it in the page the step is passed over), show: [what to open first: a tab, a fold, a menu; «this | that»: a button and
//                         the one that puts it back]}]}
//                         One source for all languages; a room without steps is listed as not told yet
//   <lang>/<room>.vtt     WebVTT: under WEBVTT the lines «Title:» and, once recorded, «Voice: file»; a «NOTE title: …» names the step that follows;
//                         a cue's id is its step's, then .2, .3 for the next lines of the same step; the times are the voice's, or estimates before it
// A language without a file reads the English and says so; one without a voice of its own hears the English voice, its own text moving with it by the ids.
// No voice at all: the same tour in text; Play goes on by itself in the time it takes to read. The voice is fetched only when it is played.
//
//   HeresyTour.on() · apply() · open(room, step) · close() · offer() -> Promise<bool> · state() · parse(vtt)      for the ☰, the keys and the checks
(function () {
  "use strict";

  var KEY = "yue2.tour", SWITCH = "yue2.guidedTour", BASE = "/lab/guide/tour/", FIRST = "welcome";
  var S = { open: false, view: "", room: "", at: 0, playing: false, text: null, after: "", say: "" };
  var ROOMS = null, TEXTS = {}, box = null, audio = null, undo = [], timer = 0, track = 0, before = null, turn = 0, laid = "", slid = [];
  // what a step's thing waits for, said in the panel while it is not on the page; the page stays bright and open to the hand then, and the light comes with the thing
  var NEEDS = {
    song: "There is no song here yet. Make one in the Musician, and it will show.",
    doc: "No page is open. Open one, or begin a new one, and it will show.",
    voice: "The Narrator's engine is not on this computer yet. Once it is, this will show.",
    picture: "No picture has been painted yet. The first one will bring it.",
    stems: "The song in hand is not split into stems yet. Once it is, this will show.",
    plan: "There is no plan yet. Choose a song and press the wand, and it will show.",
    other: "It is not on the page now, so I only tell of it."
  };
  var MADE = "A training is open now, so this page only shows how it was made. Press New run, and the form I speak of opens.";
  function $(id) { return document.getElementById(id); }
  function on() { try { return localStorage.getItem(SWITCH) === "1"; } catch (e) { return false; } }
  function tr(s) { return window.RuachI18n ? window.RuachI18n.t(s) || s : s; }
  function lang() { return window.RuachI18n ? window.RuachI18n.lang() : "en"; }
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  function ico(n) { return window.HeresyIcons ? window.HeresyIcons.ui(n) : ""; }
  function speaker(on) {
    return '<svg class="ib-svg" viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 9.5h3.5L12 5.5v13l-4.5-4H4z"/>' +
      (on ? '<path d="M15.5 9a4.2 4.2 0 0 1 0 6M18 6.5a7.8 7.8 0 0 1 0 11"/>' : '<path d="M16 9.5l5 5M21 9.5l-5 5"/>') + "</svg>";
  }

  // ---- what it remembers: {offered, sound, rooms: {id: {at: the step's id, done}}}, mirrored with every yue2.* setting (heresy-settings.js)
  function memory() {
    var m = null;
    try { m = JSON.parse(localStorage.getItem(KEY) || "null"); } catch (e) { /* a private window, or a hand's edit */ }
    m = m && typeof m === "object" ? m : {};
    if (!m.rooms || typeof m.rooms !== "object") m.rooms = {};
    return m;
  }
  function remember(change) {
    var m = memory();
    change(m);
    try { localStorage.setItem(KEY, JSON.stringify(m)); } catch (e) { /* a private window */ }
  }
  function soundOn() { return memory().sound !== 0; }

  // ---- the words
  function get(file) { return fetch(BASE + file, { cache: "no-cache" }).then(function (r) { if (!r.ok) throw new Error(file + ": " + r.status); return r; }); }
  function rooms() {
    if (ROOMS) return Promise.resolve(ROOMS);
    return get("rooms.json").then(function (r) { return r.json(); }).then(function (d) { return (ROOMS = d.rooms); });
  }
  function room(id) { return (ROOMS || []).filter(function (r) { return r.id === id; })[0] || null; }
  function told(r) { return !!(r && r.steps && r.steps.length); }
  function clock(s) { var p = s.trim().split(":").map(parseFloat); return p.reduce(function (a, v) { return a * 60 + v; }, 0); }
  // a small WebVTT: the head's «Name: value» lines, NOTE title, cues; tags inside a cue are dropped
  function parse(vtt) {
    var blocks = String(vtt).replace(/^\uFEFF/, "").replace(/\r\n?/g, "\n").split(/\n{2,}/), out = { head: {}, steps: {}, order: [] }, title = "";
    blocks.forEach(function (b, i) {
      var lines = b.split("\n").filter(function (l) { return l.trim(); });
      if (!lines.length) return;
      if (i === 0) { lines.slice(1).forEach(function (l) { var m = /^([A-Za-z]+):\s*(.*)$/.exec(l); if (m) out.head[m[1].toLowerCase()] = m[2].trim(); }); return; }
      if (/^NOTE\b/.test(lines[0])) { var n = /^NOTE\s+title:\s*(.+)$/.exec(lines[0]); if (n) title = n[1].trim(); return; }
      var at = /-->/.test(lines[0]) ? 0 : 1, t = /^(\S+)\s+-->\s+(\S+)/.exec(lines[at] || "");
      if (!t || at === 0) return;                        // a cue without an id belongs to no step
      var id = lines[0].trim(), step = id.split(".")[0], st = out.steps[step];
      if (!st) { st = out.steps[step] = { title: title, cues: [] }; out.order.push(step); title = ""; }
      st.cues.push({ id: id, a: clock(t[1]), b: clock(t[2]), text: lines.slice(at + 1).join(" ").replace(/<[^>]*>/g, "").trim() });
    });
    out.order.forEach(function (k) { var c = out.steps[k].cues; out.steps[k].a = c[0].a; out.steps[k].b = c[c.length - 1].b; });
    return out;
  }
  function file(id, l) {
    var k = l + "/" + id;
    if (!TEXTS[k]) TEXTS[k] = get(k + ".vtt").then(function (r) { return r.text(); }).then(parse);
    TEXTS[k].catch(function () { delete TEXTS[k]; });     // a failed read is not kept: the next one reads again
    return TEXTS[k];
  }
  // a room's words in the page's language, else in English; its voice, else the English one with this text set on that voice's times
  function words(id) {
    var l = lang(), en = file(id, "en");
    return (l === "en" ? en : file(id, l).catch(function () { return en; })).then(function (t) {
      return en.catch(function () { return t; }).then(function (e) {
        var own = t === e ? "en" : l, out = { lang: own, voice: "", voiceLang: "", steps: t.steps };
        if (t.head.voice) { out.voice = BASE + own + "/" + t.head.voice; out.voiceLang = own; }
        else if (e.head.voice) { out.voice = BASE + "en/" + e.head.voice; out.voiceLang = "en"; out.steps = onto(t.steps, e.steps); }
        return out;
      });
    });
  }
  function onto(mine, voiced) {
    var out = {};
    Object.keys(mine).forEach(function (k) {
      var s = mine[k], v = voiced[k];
      if (!v) return;                                    // the voice says nothing of it: left out rather than out of step
      var chars = s.cues.reduce(function (n, c) { return n + c.text.length; }, 0) || 1, at = 0;
      out[k] = { title: s.title, a: v.a, b: v.b, cues: s.cues.map(function (c) {
        var same = v.cues.filter(function (x) { return x.id === c.id; })[0], a = v.a + (v.b - v.a) * at / chars;
        at += c.text.length;
        return s.cues.length === v.cues.length && same ? { id: c.id, a: same.a, b: same.b, text: c.text } : { id: c.id, a: a, b: v.a + (v.b - v.a) * at / chars, text: c.text };
      }) };
    });
    return out;
  }
  function steps() { var r = room(S.room), t = S.text; return r && t ? r.steps.filter(function (s) { return t.steps[s.id] && !(s.unless && document.querySelector(s.unless)); }) : []; }
  function step() { return steps()[S.at] || null; }
  function said() { var s = step(); return s ? S.text.steps[s.id] : null; }

  // ---- the clock: the voice's own time when it is heard, else a quiet one that runs at the same pace
  var quiet = { t: 0, from: 0 };
  function voiced() { return !!(S.text && S.text.voice && soundOn() && !S.mute); }
  function now() { return voiced() && audio ? audio.currentTime : quiet.t + (S.playing && quiet.from ? (performance.now() - quiet.from) / 1000 : 0); }
  function voice() {
    if (!audio) {
      audio = new Audio();
      audio.preload = "none";
      audio.dataset.oneSound = "tour";                  // app.js's one sound at a time: a song started pauses the voice, the voice a song
      audio.addEventListener("pause", function () { if (S.playing && voiced() && !audio.ended && !audio.seeking) halt(); });
      audio.addEventListener("error", function () {
        if (!S.open || !audio.getAttribute("src")) return;
        S.mute = true; S.say = "The voice could not be played: the tour goes on in text."; halt(); paint();
      });
    }
    if (audio.dataset.src !== S.text.voice) { audio.dataset.src = S.text.voice; audio.src = S.text.voice; }
    return audio;
  }
  function seek(t) {
    quiet.t = t; quiet.from = S.playing ? performance.now() : 0;
    if (voiced() && audio && audio.dataset.src === S.text.voice) { try { audio.currentTime = t; } catch (e) { /* not read yet: play() sets it */ } }
  }
  function songOn() {
    var a = $("audio"), m = window.HeresyMixer;
    return !!((a && !a.paused && !a.ended) || (m && m.state && m.state() && m.state().playing));
  }
  function play() {
    var s = said();
    if (!s || S.view !== "step") return;
    var t = now();
    if (t < s.a - 0.05 || t >= s.b - 0.05) t = s.a;
    S.say = "";
    S.playing = true;
    if (voiced()) {
      var v = voice(), mine = ++turn, set = function () { try { v.currentTime = t; } catch (e) { /* from its start */ } };
      if (v.readyState >= 1) set(); else v.addEventListener("loadedmetadata", set, { once: true });
      var p = v.play();
      if (p && p.catch) p.catch(function () { if (mine === turn && S.playing) { S.say = "Press Play to hear the voice."; halt(); paint(); } });
    } else seek(t);
    clearInterval(timer);
    timer = setInterval(tick, 100);
    paint();
  }
  function halt() {                                      // the clock stops where it is
    var t = now();
    S.playing = false; turn++;
    quiet.t = t; quiet.from = 0;
    clearInterval(timer); timer = 0;
    if (audio && !audio.paused) audio.pause();
    if (box) controls();
  }
  function tick() {
    var s = said(), t = now();
    if (!s) return;
    if (voiced() && audio.ended && t < s.b - 0.5) return halt();   // a recording shorter than its times
    if (t >= s.b - 0.03 || (voiced() && audio.ended)) { if (S.at < steps().length - 1) return go(S.at + 1, true); halt(); return past(); }
    lines(t);
  }

  // ---- the light: a ring round the thing spoken of, a hole in the veil under it (what is lit can be pressed), the panel where it covers it least
  // what of an element its frames let be seen, or null for nothing. reach: what a scroll could bring counts too (all but a node of the canvas moved out of sight)
  function shown(e, reach) {
    var r = e.getBoundingClientRect(), v = { l: r.left, t: r.top, r: r.right, b: r.bottom }, fixed = getComputedStyle(e).position === "fixed";
    for (var p = e.parentElement; p && !fixed && p !== document.body; p = p.parentElement) {
      var c = getComputedStyle(p), q = p.getBoundingClientRect();
      if (c.overflowX !== "visible") { var x = reach && /auto|scroll/.test(c.overflowX); v.l = x ? q.left : Math.max(v.l, q.left); v.r = x ? q.right : Math.min(v.r, q.right); }
      if (c.overflowY !== "visible") { var y = reach && /auto|scroll/.test(c.overflowY); v.t = y ? q.top : Math.max(v.t, q.top); v.b = y ? q.bottom : Math.min(v.b, q.bottom); }
      if (v.r <= v.l || v.b <= v.t) return null;
      fixed = c.position === "fixed";
    }
    return v;
  }
  function seen(sel, press) {                            // press: to be pressed, wherever it stands
    var all = [];
    try { all = Array.prototype.slice.call(document.querySelectorAll(sel)); } catch (e) { return null; }
    return all.filter(function (e) {
      if (box && box.contains(e)) return false;
      var r = e.getBoundingClientRect();
      return e.getClientRects().length && r.width > 3 && r.height > 3 && getComputedStyle(e).visibility !== "hidden" && (press || shown(e, true));
    })[0] || null;
  }
  function target(from) {                                 // from: the first of the step's selectors to ask
    var s = S.view === "step" && step();
    if (!s) return null;
    for (var i = from === undefined ? S.from || 0 : from; i < (s.on || []).length; i++) { var e = seen(s.on[i]); if (e) return e; }
    return null;
  }
  function place() {
    if (!box || !S.open) return;
    var W = document.documentElement.clientWidth, H = window.innerHeight, e = target(), r = null, st = S.view === "step" && step();
    var miss = box.querySelector(".tour-miss"), t0 = performance.now();
    if (miss) {                                          // the thing is not there: said after a moment (what a step opens needs one), never a dark page
      if (!e) { S.gone = S.gone || t0; if (t0 - S.gone > 700) miss.hidden = false; }
      else if (S.gone) { var came = !miss.hidden; S.gone = 0; miss.hidden = true; if (came) { reveal(st); return light(); } }   // it has come: into the light
    }
    var made = box.querySelector(".tour-made");
    if (made) made.hidden = !seen(st.run);
    var q = e && shown(e);
    if (q) {
      var p = 6;
      r = { x: Math.max(2, q.l - p), y: Math.max(2, q.t - p) };
      r.w = Math.min(W - 2, q.r + p) - r.x; r.h = Math.min(H - 2, q.b + p) - r.y;
      if (r.w < 8 || r.h < 8) r = null;                  // out of the window: no light rather than a sliver
    }
    var panel = box.querySelector(".tour-panel"), pw = panel.offsetWidth, ph = panel.offsetHeight;
    var key = [W, H, pw, ph, S.view, st ? st.id : "", r ? [r.x, r.y, r.w, r.h].map(Math.round) : "-"].join();
    if (key === laid) return;
    laid = key;
    box.classList.toggle("is-self", !!st && !(st.on || []).length);   // a step about the guide itself: its own window stands in the light
    var ring = box.querySelector(".tour-ring"), veil = box.querySelector(".tour-veil");
    ring.hidden = !r;
    veil.classList.toggle("is-dark", !r && S.view !== "step" && S.view !== "end");   // the list and the question stand over a dimmed page; with nothing to light the page is as it always is
    veil.classList.toggle("is-open", !r && (S.view === "step" || S.view === "end"));   // and the hand may make what is missing, or look round at the room's end
    if (r) {
      ring.style.left = r.x + "px"; ring.style.top = r.y + "px"; ring.style.width = r.w + "px"; ring.style.height = r.h + "px";
      var x1 = r.x + r.w, y1 = r.y + r.h;
      veil.style.clipPath = "polygon(evenodd, 0 0, " + W + "px 0, " + W + "px " + H + "px, 0 " + H + "px, 0 0, " + r.x + "px " + r.y + "px, " + x1 + "px " + r.y + "px, " + x1 + "px " + y1 + "px, " + r.x + "px " + y1 + "px, " + r.x + "px " + r.y + "px)";
    } else veil.style.clipPath = "";
    var bar = $("playbar"), foot = bar && bar.getClientRects().length ? bar.offsetHeight : 0, m = 12;
    var ys = [Math.max(m, H - foot - ph - m), m, Math.max(m, H - ph - m), Math.max(m, (H - ph) / 2)], xs = [(W - pw) / 2, m, W - pw - m], best = null;
    // where it must lie over what is lit, rather over the empty part of it than over a button, a field, a tick
    var knobs = r ? Array.prototype.slice.call(e.querySelectorAll("button, input, select, textarea, label"), 0, 400).map(function (k) {
      var q = k.getBoundingClientRect(), w = k.tagName === "LABEL" ? Math.min(q.width, 240) : q.width, rtl = document.documentElement.dir === "rtl";   // a choice as wide as its row: its words are what counts
      return { left: rtl ? q.right - w : q.left, right: rtl ? q.right : q.left + w, top: q.top, bottom: q.bottom, width: q.width, height: q.height };
    }).filter(function (k) {
      return k.width > 3 && k.height > 3 && k.right > r.x && k.left < r.x + r.w && k.bottom > r.y && k.top < r.y + r.h; }) : [];
    var hides = function (x, y) { return knobs.filter(function (k) { return k.right > x && k.left < x + pw && k.bottom > y && k.top < y + ph; }).length; };
    ys.forEach(function (y, i) {
      xs.forEach(function (x, j) {
        var over = r ? Math.max(0, Math.min(x + pw, r.x + r.w) - Math.max(x, r.x)) * Math.max(0, Math.min(y + ph, r.y + r.h) - Math.max(y, r.y)) : 0;
        var cost = over + (over ? hides(x, y) * 9000 : 0) + i * 40 + j * 30;
        if (!best || cost < best.cost) best = { x: x, y: y, cost: cost };
      });
    });
    panel.style.left = Math.round(best.x) + "px"; panel.style.top = Math.round(best.y) + "px";
  }
  // what a step opens (a tab, a fold, a menu), put back when the tour goes on to a step that does not want it
  function reveal(s) {
    var want = (s && s.show) || [], again = [];
    var drawers = function (e) { return Array.prototype.filter.call(e.parentNode ? e.parentNode.children : [], function (x) { return x !== e && x.tagName === "DETAILS" && x.open; }); };
    undo = undo.filter(function (u) { if (want.indexOf(u.sel) >= 0) return true; u.back(); again = again.concat(u.shut || []); return false; });
    want.forEach(function (sel) {
      var two = sel.split(" | "), e = seen(two[0], true), tabs, was, had = undo.filter(function (u) { return u.sel === sel; })[0];
      if (e && had && e.tagName === "DETAILS" && !e.open) e.open = true;   // another drawer of the row has shut it meanwhile
      if (!e || had) return;
      if (two[1]) { e.click(); undo.unshift({ sel: sel, back: function () { var b = seen(two[1], true); if (b) b.click(); } }); return; }   // «this | that»: pressed when it is there, that puts it back
      if (e.tagName === "DETAILS") {
        if (e.open) return;
        var shut = drawers(e);                           // the Writer keeps one drawer open at a time: those it shuts are opened again after
        e.open = true;
        if (again.indexOf(e) < 0) undo.unshift({ sel: sel, e: e, shut: shut, back: function () { e.open = false; } });
        return;
      }
      if (e.getAttribute("role") === "tab") {
        if (e.getAttribute("aria-selected") === "true") return;
        tabs = e.closest('[role="tablist"]'); was = tabs && tabs.querySelector('[role="tab"][aria-selected="true"]');
        e.click();
        if (was) undo.unshift({ sel: sel, back: function () { if (e.getAttribute("aria-selected") === "true") was.click(); } });
        return;
      }
      if (e.getAttribute("aria-expanded") === "false") { e.click(); undo.unshift({ sel: sel, back: function () { if (e.getAttribute("aria-expanded") === "true") e.click(); } }); }
    });
    again.forEach(function (d) {
      if (d.open) return;
      var u = undo.filter(function (x) { return x.shut && x.e !== d && x.e.parentNode === d.parentNode; })[0];
      if (u) u.shut.push(d); else d.open = true;         // while a step holds its neighbour open it waits
    });
  }
  function covered(e) {                                 // something of the page lies over its middle (a row that sticks to the column's foot)
    var r = shown(e), t = r && document.elementsFromPoint((r.l + r.r) / 2, (r.t + r.b) / 2).filter(function (x) { return !box.contains(x); })[0];
    return !!t && !e.contains(t) && !t.contains(e);
  }
  function bring(e, how) {                               // into sight, but no frame that only hides its edges is scrolled: the canvas has a place of its own
    var held = [];
    for (var p = e.parentElement; p && p !== document.body; p = p.parentElement) held.push([p, /hidden/.test(getComputedStyle(p).overflowX) ? p.scrollLeft : null, /hidden/.test(getComputedStyle(p).overflowY) ? p.scrollTop : null, p.scrollLeft]);
    e.scrollIntoView(how);
    held.forEach(function (h) {
      if (h[1] !== null) h[0].scrollLeft = h[1]; if (h[2] !== null) h[0].scrollTop = h[2];
      if (h[0].scrollLeft === h[3]) return;
      var s = slid.filter(function (x) { return x.e === h[0]; })[0];
      if (s) s.to = h[0].scrollLeft; else slid.push({ e: h[0], was: h[3], to: h[0].scrollLeft });
    });
  }
  function level() { slid.forEach(function (s) { if (s.e.scrollLeft === s.to) s.e.scrollLeft = s.was; }); slid = []; }   // a frame moved sideways for a step stands as it stood after it, unless a hand has moved it since
  function list(e) {                                    // the nearest frame round it that scrolls down
    for (var p = e.parentElement; p && p !== document.body; p = p.parentElement) if (/auto|scroll/.test(getComputedStyle(p).overflowY) && p.scrollHeight > p.clientHeight + 1) return p;
    return null;
  }
  function light(from) {
    S.from = from || 0;
    var e = target(), n = S.view === "step" && step() ? (step().on || []).length : 0;
    if (e) {
      var r = e.getBoundingClientRect(), H = window.innerHeight, foot = ($("playbar") || {}).offsetHeight || 0;
      var held = e.closest("#playbar, .topbar") && r.bottom > 0 && r.top < H;   // the bar and the player stand where they are (a phone's bar scrolls away)
      var narrow = document.documentElement.clientWidth <= 760, ph = box.querySelector(".tour-panel").offsetHeight;
      var v = shown(e), tall = !narrow && v && r.height > H - foot - 80 && r.top >= 60 && r.top < H / 2;   // taller than the window, and begun in sight: it stays (its head may be a line that sticks)
      if (held && (!v || v.r - v.l < r.width - 4)) bring(e, { block: "nearest", inline: "center", behavior: "auto" });   // a room's name scrolled out of the bar's own row
      if (!held && !tall && v && !narrow && r.top >= 60 && r.bottom <= H - foot && v.b - v.t < r.height - 4) { bring(e, { block: "nearest", inline: "nearest", behavior: "auto" }); r = e.getBoundingClientRect(); }   // half behind its own list's edge
      if (!held && !tall && (narrow || !v || r.top < 60 || r.bottom > H - foot || covered(e))) {   // a narrow page: the panel at its top, the thing it speaks of right under it
        var f = narrow && list(e), to = e, was;
        if (f && f.clientHeight < ph + 28 + Math.min(r.height, 160)) {   // in a list of its own too low to hold both: brought into that list, and the list under the panel
          bring(e, { block: r.height > f.clientHeight ? "start" : "nearest", inline: "nearest", behavior: "auto" });
          to = f;
        }
        was = to.style.scrollMarginTop;
        if (narrow) to.style.scrollMarginTop = ph + 28 + "px";
        bring(to, { block: narrow || r.height > H - foot - 80 ? "start" : "center", inline: "nearest", behavior: "auto" });
        to.style.scrollMarginTop = was;
      }
      if (!held && S.from < n - 1 && shown(e) && covered(e) && target(S.from + 1)) return light(S.from + 1);   // still under something else (a crowded card's last button on its neighbour): the next thing the step names
    }
    laid = "";
    place();
  }

  // ---- the panel
  function build() {
    box = document.createElement("div");
    box.className = "tour-back";
    box.innerHTML = '<div class="tour-veil"></div><div class="tour-ring" aria-hidden="true"></div>' +
      '<section class="tour-panel" role="dialog" aria-modal="true" aria-labelledby="tourName" tabindex="-1">' +
      '<header class="tour-head"><b class="tour-name" id="tourName"></b><span class="tour-count mono" translate="no"></span>' +
      '<button type="button" class="btn ghost small icon-btn" data-tour="rooms" aria-label="The list of rooms" data-tip="The list of rooms: what you have heard, and where you stopped">' + ico("list") + "</button>" +
      '<button type="button" class="btn ghost small icon-btn" data-tour="close" aria-label="Close the tour" data-tip="Close the tour (Esc): it remembers where you stopped">' + ico("x") + "</button></header>" +
      '<div class="tour-body"></div>' +
      '<div class="tour-line" aria-hidden="true"><i></i></div>' +
      '<footer class="tour-foot"><button type="button" class="btn ghost small" data-tour="back">Back</button>' +
      '<button type="button" class="btn ghost small icon-btn" data-tour="play"></button>' +
      '<button type="button" class="btn ghost small icon-btn" data-tour="sound"></button><span class="spacer"></span>' +
      '<button type="button" class="btn primary small" data-tour="next">Next</button></footer></section>';
    document.body.appendChild(box);
    box.addEventListener("click", function (e) {
      e.stopPropagation();                              // the page's menus close on a click outside them: the one a step has opened stays
      var b = e.target.closest("[data-tour]");
      if (!b || b.disabled) return;
      act(b.dataset.tour, b);
    });
    box.querySelector(".tour-veil").addEventListener("mousedown", function (e) { e.preventDefault(); });   // the focus stays where it is
  }
  function act(what, b) {
    if (what === "close") return close();
    if (what === "rooms") { halt(); return S.view === "rooms" && step() ? show("step") : show("rooms"); }
    if (what === "play") return S.playing ? halt() : play();
    if (what === "sound") { var run = S.playing, t = now(); halt(); remember(function (m) { m.sound = m.sound === 0 ? 1 : 0; }); seek(t); if (run) play(); else paint(); return; }
    if (what === "next") return next();
    if (what === "back") return S.at > 0 ? go(S.at - 1) : null;
    if (what === "go") return start(b.dataset.room, b.dataset.step || "");
  }
  function name(r) {                                     // the bar's own word for the room, in the page's language
    var b = r.tab && !r.own && document.querySelector('.topbar [data-tab="' + r.tab + '"]');
    return b ? b.textContent.trim() : tr(r.name || r.id);
  }
  function titleOf(id, at) { return TEXTS_NOW[id] && TEXTS_NOW[id].steps[at] ? TEXTS_NOW[id].steps[at].title : ""; }
  var TEXTS_NOW = {};
  function button(label, what, extra, primary) { return '<button type="button" class="btn small ' + (primary ? "primary" : "ghost") + '" data-tour="' + what + '" ' + (extra || "") + ">" + esc(label) + "</button>"; }
  function show(view) { S.view = view; paint(); light(); focusIn(); }
  function focusIn() {
    var p = box.querySelector(".tour-panel"), f = p.querySelector(S.view === "step" ? '[data-tour="next"]' : ".tour-body button:not(:disabled)") || p;
    if (!p.contains(document.activeElement) || document.activeElement.offsetParent === null || S.view !== "step") f.focus({ preventScroll: true });
  }
  function paint() {
    if (!box || !S.open) return;
    var r = room(S.room), body = box.querySelector(".tour-body"), m = memory(), s = step(), h = "";
    var dir = function (l) { return ((window.RuachI18n && window.RuachI18n.langs || []).filter(function (x) { return x.code === l; })[0] || {}).dir || "ltr"; };
    box.dataset.view = S.view;
    var nm = box.querySelector(".tour-name");
    nm.textContent = S.view === "rooms" ? tr("Guided Tour") : r ? name(r) : tr("Guided Tour");
    box.querySelector(".tour-count").textContent = S.view === "step" && s ? S.at + 1 + " / " + steps().length : "";
    if (S.view === "step" && s) {
      var t = said(), notes = [];
      if (S.say) notes.push(S.say);
      if (S.text.lang !== lang()) notes.push("This part is not in your language yet: it is in English.");
      else if (S.text.voice && S.text.voiceLang !== lang() && soundOn()) notes.push("The voice is in English for now; the text is in your language.");
      S.gone = 0;
      if ((s.on || []).length) h = '<p class="tour-note tour-miss" role="status" hidden>' + esc(tr(NEEDS[s.needs] || NEEDS.other)) + "</p>";
      if (s.run) h += '<p class="tour-note tour-made" role="status" hidden>' + esc(tr(MADE)) + "</p>";
      h += notes.map(function (n) { return '<p class="tour-note" role="status">' + esc(tr(n)) + "</p>"; }).join("") + '<div class="tour-text" translate="no" lang="' + S.text.lang + '" dir="' + dir(S.text.lang) + '"' + (voiced() && S.playing ? "" : ' aria-live="polite" aria-atomic="true"') + ">" +
        "<h3>" + esc(t.title) + "</h3><p>" + t.cues.map(function (c) { return '<span data-cue="' + esc(c.id) + '">' + esc(c.text) + "</span>"; }).join(" ") + "</p></div>";
    } else if (S.view === "again" && r) {
      var got = m.rooms[r.id] || {}, st = titleOf(r.id, got.at), go = !got.done && got.at;
      h = "<p>" + esc(got.done ? tr("You have heard this room to its end.") : st ? tr("You stopped at “{0}”.").replace("{0}", st) : tr("You have begun this room.")) + '</p><div class="tour-acts">' +
        (go ? button(tr("Go on"), "go", 'data-room="' + r.id + '" data-step="' + esc(got.at) + '"', true) : "") +
        button(tr("Hear this room again"), "go", 'data-room="' + r.id + '"', !go) + button(tr("All rooms"), "rooms") + "</div>";
    } else if (S.view === "end" && r) {
      var nx = after(r.id);
      h = "<p>" + esc(tr("That is the whole room. Look around as long as you like.")) + '</p><div class="tour-acts">' +
        (nx ? button(tr("Go on: {0}").replace("{0}", name(nx)), "go", 'data-room="' + nx.id + '"', true) : "") +
        button(tr("Hear this room again"), "go", 'data-room="' + r.id + '"') + button(tr("All rooms"), "rooms", "", !nx) + "</div>";
    } else if (S.view === "rooms") {
      h = (S.say ? '<p class="tour-note" role="status">' + esc(tr(S.say)) + "</p>" : "") + '<ul class="tour-rooms">' + (ROOMS || []).map(function (x) {
        var g = m.rooms[x.id], n = (x.steps || []).length, i = g ? x.steps.map(function (q) { return q.id; }).indexOf(g.at) + 1 : 0;
        var word = !told(x) ? tr("not told yet") : !opens(x) ? tr("needs a wider window") : !g ? "" : g.done ? tr("heard to the end") : i ? i + " / " + n : "";
        return '<li><button type="button" data-tour="go" data-room="' + x.id + '"' + (g && !g.done && g.at ? ' data-step="' + esc(g.at) + '"' : "") + (told(x) && opens(x) ? "" : " disabled") + (x.id === S.room ? ' aria-current="true"' : "") + ">" +
          "<span>" + esc(name(x)) + '</span><small class="' + (g && g.done ? "is-done" : "") + '">' + (g && g.done ? ico("check") : "") + esc(word) + "</small></button></li>";
      }).join("") + "</ul>";
    }
    body.innerHTML = h;
    controls();
    if (S.view === "step") lines(now());
    laid = "";
    place();
  }
  function controls() {
    var b = function (w) { return box.querySelector('.tour-foot [data-tour="' + w + '"]'); }, p = b("play"), v = b("sound"), has = !!(S.text && S.text.voice) && !S.mute, on = has && soundOn();
    box.querySelector(".tour-foot").hidden = box.querySelector(".tour-line").hidden = S.view !== "step";
    b("back").disabled = S.at === 0;
    p.innerHTML = ico(S.playing ? "pause" : "play");
    p.setAttribute("aria-label", S.playing ? "Pause" : "Play");
    p.dataset.tip = S.playing ? "Pause" : on ? "Play the voice from here" : "Go on by itself, in the time it takes to read";
    v.innerHTML = speaker(on);
    v.disabled = !has;
    v.setAttribute("aria-pressed", on ? "true" : "false");
    v.setAttribute("aria-label", "The voice");
    v.dataset.tip = !has ? "This room has no voice yet: the tour is in text" : on ? "The voice is on: press for text alone" : "Text alone: press for the voice";
    var t = box.querySelector(".tour-text");
    if (t) { if (S.playing && on) t.removeAttribute("aria-live"); else t.setAttribute("aria-live", "polite"); }   // a screen reader never talks over the voice
  }
  function lines(t) {                                    // the line spoken now, and how far the step has gone
    var s = said();
    if (!s || !box) return;
    s.cues.forEach(function (c) {
      var e = box.querySelector('[data-cue="' + c.id + '"]'), on = S.playing && t >= c.a - 0.05 && t < c.b;
      if (e) e.classList.toggle("is-now", on);
    });
    var i = box.querySelector(".tour-line i");
    i.style.width = Math.max(0, Math.min(100, 100 * (t - s.a) / Math.max(0.1, s.b - s.a))) + "%";
  }

  // ---- the way through
  function opens(r) { return !window.ruachRoomOpens || window.ruachRoomOpens(r.tab); }   // a narrow page has three of the rooms (app.js, PHONE_ROOMS)
  // the room that follows: the one its last words lead to, else the next in the list not heard to its end, round to the first
  function after(id) {
    var m = memory().rooms, at = (ROOMS || []).indexOf(room(id)), lead = room((room(id) || {}).next);
    return [lead].concat((ROOMS || []).slice(at + 1), (ROOMS || []).slice(0, Math.max(0, at))).filter(function (r) { return told(r) && opens(r) && r.id !== FIRST && !(m[r.id] || {}).done; })[0] || null;
  }
  function go(i, running) {                              // running: the voice went on by itself into this step
    var list = steps();
    if (!list[i]) return;
    S.at = i; S.view = "step"; S.say = "";
    var id = S.room, st = list[i].id;
    remember(function (m) { m.rooms[id] = { at: st, done: m.rooms[id] && m.rooms[id].done ? 1 : 0 }; });
    if (!running) seek(said().a);
    level();
    reveal(list[i]);
    paint();
    light();
    hush();
    setTimeout(function () { if (S.open && S.room === id && S.at === i) { hush(); light(); } }, 260);   // what it opened has taken its place
    focusIn();
  }
  function next() {
    if (S.view !== "step") return;
    if (S.at < steps().length - 1) return go(S.at + 1);
    halt();
    past();
  }
  function past() {                                      // the room's end: the welcome goes straight on into the room it was opened for
    var id = S.room;
    remember(function (m) { m.rooms[id] = { at: "", done: 1 }; });
    if (id === FIRST) { var to = room(S.after); return start(told(to) ? to.id : (after(FIRST) || {}).id); }
    reveal(null);
    show("end");
  }
  var engine = false;                                    // the Engine's panel opened by the tour: shut again when the tour is closed in the midst of it
  function engineOn() { var v = $("view-engine"); return !!v && !v.classList.contains("is-hidden"); }
  function enter(r) {                                    // the room opened as the bar opens it; asks what the bar asks (unsaved GPU roles)
    if (r.tab === "engine") {                            // a panel over the room in hand; its button shuts it when it is open
      if (!engineOn() && $("engineToggle")) { $("engineToggle").click(); engine = true; }
      return Promise.resolve();
    }
    engine = false;
    var b = r.tab && document.querySelector('.topbar [data-tab="' + r.tab + '"]');
    var there = function () { return document.body.dataset.tab === r.tab && !engineOn(); };
    if (!b || there()) return Promise.resolve();
    b.click();
    return new Promise(function (done) { var n = 0, w = setInterval(function () { if (there() || ++n > 40) { clearInterval(w); done(); } }, 50); });
  }
  function narrow() { halt(); reveal(null); S.say = "This room needs a wider window. These open here:"; show("rooms"); }
  function start(id, at) {
    var r = room(id);
    if (!told(r)) return;
    if (!opens(r)) return narrow();
    halt();
    reveal(null);
    S.room = id; S.at = 0; S.text = null; S.mute = false; S.say = "";
    var mine = ++turn;
    return Promise.all([enter(r), words(id)]).then(function (x) {
      if (!S.open || S.room !== id || mine !== turn) return;
      S.text = TEXTS_NOW[id] = x[1];
      var i = steps().map(function (s) { return s.id; }).indexOf(at || "");
      go(Math.max(0, i));
      if (!voiced()) return;                             // in text one reads at one's own pace; the voice begins at once, but never over a song
      if (songOn()) { S.say = "A song is playing. Play here pauses it and starts the voice."; paint(); } else play();
    }, function (e) { fail(e); });
  }
  function fail(e) {
    console.warn("the tour:", e && e.message);
    S.say = "The tour's words could not be read. The written guide is under F1.";
    S.view = "rooms"; paint(); focusIn();
  }
  function hereRoom() {
    var t = document.body.dataset.tab || "create", all = ROOMS || [];
    return all.filter(function (r) { return r.here && seen(r.here, true); })[0] || all.filter(function (r) { return r.tab === t; })[0] || null;
  }
  // Viktor 23.12.2026: «Built with Fish Audio» is not to stand beside the tour: while the tour is open these words of the Narrator's engine stand nowhere on the page (a reading's
  // card, its passport, the Engine's credits and models); each text is given back as it was when the tour closes
  var hushed = [], CREDIT = /[\s,:\u00b7]*«?Built with Fish Audio»?/g;
  function hush() {
    var x = document.evaluate("//body//*[not(self::script or self::style or self::textarea)]/text()[contains(., 'Built with Fish Audio')]", document, null, 7, null), i, n, was;
    for (i = 0; i < x.snapshotLength; i++) { n = x.snapshotItem(i); was = n.data; n.data = was.replace(CREDIT, ""); hushed.push([n, was, n.data]); }
  }
  function unhush() { hushed.forEach(function (h) { if (h[0].data === h[2]) h[0].data = h[1]; }); hushed = []; }
  function onTop() {                                     // a dialog or the written guide stands over the tour: its keys are its own
    return Array.prototype.some.call(document.querySelectorAll(".hd-back:not(.is-leaving), .hg-back.is-on, .hz-view"), function (e) { return e.getClientRects().length > 0; });
  }
  function open(id, at) {
    if (!on()) return Promise.resolve();
    if (S.open && !id) return close();
    if (onTop() && !S.open) { if (window.HeresyGuide) window.HeresyGuide.close(); if (onTop()) return; }
    if (!S.open) {
      if (document.body.dataset.frame) window.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape" }));   // a lifted frame back in its place
      before = document.activeElement;
      if (!box) build();
      S.open = true; S.room = ""; S.after = ""; S.say = ""; S.text = null; S.view = "";
      box.hidden = false;
      document.body.classList.add("tour-on");
      laid = "";
      clearInterval(track);
      var tick2 = 0;
      hush();
      track = setInterval(function () { if (++tick2 % 6 === 0) hush(); place(); }, 150);
    }
    remember(function (m) { m.offered = 1; });
    paint();
    return rooms().then(function () {
      if (!S.open) return;
      var m = memory(), r = id ? room(id) : hereRoom();
      if (id && told(r)) return start(id, at || "");
      if (!Object.keys(m.rooms).length) { S.after = r ? r.id : ""; return start(FIRST); }
      if (r && m.rooms[r.id] && told(r)) return words(r.id).then(function (t) { TEXTS_NOW[r.id] = t; S.room = r.id; show("again"); });
      if (told(r)) return start(r.id);
      S.say = "This room is not told yet. These are:";
      show("rooms");
    }).catch(fail);
  }
  function close() {
    if (!S.open) return;
    halt();
    reveal(null);
    level();
    if (engine && S.view !== "end" && engineOn()) $("engineBack").click();   // at the room's end one was told to look around: it stays
    engine = false;
    S.open = false;
    clearInterval(track);
    unhush();
    if (audio) { audio.removeAttribute("src"); delete audio.dataset.src; }   // nothing more is fetched
    box.hidden = true;
    document.body.classList.remove("tour-on");
    if (before && before.isConnected && before !== document.body) { try { before.focus({ preventScroll: true }); } catch (e) { /* gone */ } }
    before = null;
  }

  // ---- the keys, before the page's own (this file runs before app.js): in the panel nothing falls through to the player or the frames
  window.addEventListener("keydown", function (e) {
    if (!on()) return;                                  // the switch off: no key of the tour's
    if (e.key === "F1" && e.shiftKey && !e.ctrlKey && !e.altKey && !e.metaKey) { e.preventDefault(); e.stopImmediatePropagation(); if (!e.repeat) open(); return; }
    if (!S.open || onTop()) return;
    if (e.key === "Escape") { e.preventDefault(); e.stopImmediatePropagation(); return close(); }
    if (e.ctrlKey || e.metaKey || e.altKey || /^F\d+$/.test(e.key)) return;
    var p = box.querySelector(".tour-panel"), here = p.contains(document.activeElement);
    if (e.key === "Tab") {
      e.preventDefault(); e.stopImmediatePropagation();
      var f = Array.prototype.filter.call(p.querySelectorAll("button"), function (b) { return !b.disabled && b.getClientRects().length; });
      var i = f.indexOf(document.activeElement);
      (f[here ? (i + (e.shiftKey ? -1 : 1) + f.length) % f.length : e.shiftKey ? f.length - 1 : 0] || p).focus({ preventScroll: true });
      return;
    }
    if (!here) return;                                  // the lit field is being written in
    e.stopImmediatePropagation();
    if (S.view !== "step") return;
    var rtl = document.documentElement.dir === "rtl";
    if (e.key === (rtl ? "ArrowLeft" : "ArrowRight")) { e.preventDefault(); next(); }
    else if (e.key === (rtl ? "ArrowRight" : "ArrowLeft")) { e.preventDefault(); if (S.at > 0) go(S.at - 1); }
    else if (e.key === " " && document.activeElement === p) { e.preventDefault(); if (S.playing) halt(); else play(); }
  }, true);
  document.addEventListener("focusin", function (e) { if (S.open && S.playing && box && !box.contains(e.target)) halt(); });   // you press what is lit: the guide waits
  window.addEventListener("resize", function () {
    if (!S.open) return;
    var r = room(S.room);
    if (S.view === "step" && r && !opens(r)) return narrow();   // narrowed in a wide room: the page has left it for another
    laid = ""; place();
  });
  window.addEventListener("ruach-lang", function () {
    if (!S.open || !S.room) return;
    var id = S.room, st = step() ? step().id : "", view = S.view;
    halt();
    words(id).then(function (t) {
      if (!S.open || S.room !== id) return;
      S.text = TEXTS_NOW[id] = t;
      S.at = Math.max(0, steps().map(function (s) { return s.id; }).indexOf(st));
      S.view = view;
      if (said()) seek(said().a);
      paint();
    }, fail);
  });

  // ---- the first start: offered once, when nothing else asks and the hands are still; any answer is the last word
  function offer() {
    if (!on()) return Promise.resolve(false);
    remember(function (m) { m.offered = 1; });
    return window.HeresyDialog.confirm("Shall I show you round?\n\nI am the Studio's guide. I walk with you from room to room, show what is where, and say what each room is for. A few minutes a room; you can stop at any moment, and I remember where." +
      "\n\nLater I am under ☰ › Guided Tour, or Shift+F1.", { ok: "Show me round", cancel: "Not now" }).then(function (yes) { if (yes) open(); return !!yes; });
  }
  function first() {
    if (!on() || navigator.webdriver || /[?&]scope=/.test(location.search) || memory().offered) return;
    var still = 0, touched = function () { still = 0; };
    ["keydown", "pointerdown", "wheel"].forEach(function (k) { window.addEventListener(k, touched, true); });
    var w = setInterval(function () {
      if (!on() || memory().offered) return clearInterval(w);     // opened by hand meanwhile, or answered in another tab
      if (document.hidden || onTop() || songOn() || document.querySelector(".hd-back, .se-back, .cmp-back")) { still = 0; return; }
      if (++still < 8) return;
      still = 0;
      var ask = window.ruachAccess ? window.ruachAccess.refresh() : Promise.resolve(null);
      ask.then(function (a) {                            // who may open the Studio is asked first (app.js accessFirst)
        if (memory().offered || onTop() || (a && a.kept && !a.acknowledged && !a.public)) return;
        return rooms().then(function () { clearInterval(w); return offer(); });   // no tour here (the lab away): nothing is offered
      }).catch(function () { /* asked again */ });
    }, 1000);
  }

  function apply() {                                     // the switch turned, by hand or by «The Studio's defaults» (app.js defaultsChanged): the line in ☰ comes and goes with it
    if ($("tourRow")) $("tourRow").hidden = !on();
    if (!on()) close();
  }
  window.HeresyTour = { on: on, apply: apply, open: open, close: close, offer: offer, parse: parse,
    state: function () { var s = step(); return { open: S.open, view: S.view, room: S.room, step: s ? s.id : "", at: S.at, of: steps().length, playing: S.playing, lang: S.text ? S.text.lang : "", voice: S.text ? S.text.voice : "", lit: !!target(), t: S.text ? now() : 0 }; } };
  function init() {
    var b = $("tourOpenMenu");
    if (b) b.addEventListener("click", function () { var m = $("headMore"); if (m && m.getAttribute("aria-expanded") === "true") { m.click(); m.focus(); } open(); });
    apply();
    setTimeout(first, 6000);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})();
