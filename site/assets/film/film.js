// film.js · 31.12.2026 · HERESY 3594: the film in our own player, on ruachstudio.art and ftw.ruachstudio.art alike (its markup and the list of languages: site/i18n/film).
// Native <video> underneath; without this script it stands with the browser's own controls. Nothing of the film is asked for before the press. The sound: Opus 256 kbit/s where the
// browser plays it in MP4, AAC where not. The picture: 1080p, or 720p at 1.5 Mbit/s where the browser says 3G or that data is saved (its downlink figure is not asked: a
// fresh Chrome says 1.5 on any line), or once the film has stopped to
// wait; a choice by hand is kept (ruach.film.q). Another language goes on from the same place of the same chapter. One sound at a time with the page's other players:
// «ruach:solo» and, on the model's page, window.ftwAudios. Keys: Space or K, ← → 5 s, J L 10 s, Page Up / Page Down a chapter, Home, End, M, C, F; ↑ ↓ the volume in full screen.
(function () {
  "use strict";
  var $ = function (id) { return document.getElementById(id); }, box = $("fm-play"), v = $("fm-video"), raw = $("fm-data");
  if (!box || !v || !raw || !v.canPlayType) return;
  var D = JSON.parse(raw.textContent), root = $("fm"), pic = box.querySelector(".fm-pic"), deck = $("fm-deck"), line = $("fm-line"), knob = line.querySelector(".fm-knob"), tip = line.querySelector(".fm-tip");
  var all = function (q, b) { return Array.prototype.slice.call((b || document).querySelectorAll(q)); };
  var say = {}; all("#fm-say li").forEach(function (li) { say[li.dataset.w] = li.textContent.trim(); });
  var CH = all("#fm-list li span").map(function (s) { return s.textContent.trim(); });
  var keep = function (k, x) { try { localStorage.setItem(k, x); } catch (e) {} }, kept = function (k) { try { return localStorage.getItem(k) || ""; } catch (e) { return ""; } };
  var fmt = function (t) { t = Math.max(0, Math.floor(t || 0)); return Math.floor(t / 60) + ":" + ("0" + t % 60).slice(-2); };
  var times = function (r) { return String(r).replace(".", /en|ja|zh|he/.test(D.page) ? "." : ",") + "×"; };
  var clamp = function (x, a, b) { return Math.max(a, Math.min(b, x)); };
  var opus = !!v.canPlayType('video/mp4; codecs="avc1.640032, opus"'), net = navigator.connection || {}, touch = !!window.matchMedia && matchMedia("(pointer: coarse)").matches;
  var lang = D.film, sub = D.page !== D.film ? D.page : "", rate = 1, started = false, want = null, tracks = {}, drag = false, stalls = 0, timer = 0, tried = 0;
  var hand = kept("ruach.film.q"), q = hand === "hd" || hand === "light" ? hand : net.saveData || /2g|3g/.test(net.effectiveType || "") ? "light" : "hd";
  var F = function () { return D.films[lang]; }, dur = function () { return started && isFinite(v.duration) && v.duration > 0 ? v.duration : F().sec; };
  var pos = function () { return want !== null ? want : v.currentTime || 0; };
  var chapter = function (t) { var c = F().ch, i = c.length - 1; while (i > 0 && t < c[i]) i--; return i; };
  var url = function () { return D.base + "ftw46-v2-" + lang + (q === "light" ? "-720" : "") + (opus ? "-opus" : "") + ".mp4"; };

  // ── the film itself ──
  // the address given to the player: only once it was pressed; then the film goes on from second t
  function open(t, go) {
    clearTimeout(timer); timer = 0; started = true; want = t || 0; box.classList.add("begun");
    v.preload = "auto"; v.src = url(); v.playbackRate = v.defaultPlaybackRate = rate; words();
    if (go) { var p = v.play(); if (p) p.catch(function () {}); } else v.load();
  }
  function toggle() { note(""); if (!started) open(0, true); else if (v.paused) { if (v.ended) v.currentTime = 0; v.play().catch(function () {}); } else v.pause(); }
  function seek(t) { t = clamp(t, 0, dur() - 0.3); if (!started) return open(t, true); if (v.readyState < 1) want = t; else { want = null; v.currentTime = t; } paint(); subtitle(); }
  function note(w) { var n = $("fm-note"); clearTimeout(note.t); n.textContent = w; n.hidden = !w; if (w) note.t = setTimeout(function () { n.hidden = true; }, 7000); }
  // the line is slow: the lighter picture, unless the visitor chose the full one himself
  function slow() { timer = 0; if (q === "light" || kept("ruach.film.q") === "hd" || v.paused) return; q = "light"; open(pos(), true); note(say.slow); }
  v.addEventListener("loadedmetadata", function () { if (want !== null) { if (want > 0.05) v.currentTime = Math.min(want, v.duration - 0.3); want = null; } paint(); });
  v.addEventListener("waiting", function () { box.classList.add("waits"); if (timer) return; stalls++; timer = setTimeout(slow, stalls > 2 ? 2000 : 7000); });
  ["playing", "canplay", "pause"].forEach(function (e) { v.addEventListener(e, function () { clearTimeout(timer); timer = 0; box.classList.remove("waits"); }); });
  // what does not play: the AAC in place of the Opus, then the lighter picture, then the word that it is on YouTube
  v.addEventListener("error", function () {
    if (!started) return; var t = pos(); box.classList.remove("waits");
    if (tried === 0 && opus) { opus = false; tried = 1; open(t, true); } else if (tried < 2 && q !== "light") { q = "light"; tried = 2; open(t, true); } else { started = false; box.classList.remove("begun"); want = null; words(); note(say.fail); note.t = clearTimeout(note.t); }
  });
  v.addEventListener("play", function () {
    (window.ftwAudios || []).forEach(function (a) { if (a !== v && !a.paused) a.pause(); });
    window.dispatchEvent(new CustomEvent("ruach:solo", { detail: "film" })); state(); wake();
  });
  window.addEventListener("ruach:solo", function (e) { if (e.detail !== "film" && started) v.pause(); });
  (window.ftwAudios = window.ftwAudios || []).push(v);
  ["pause", "ended"].forEach(function (e) { v.addEventListener(e, function () { state(); wake(); }); });
  ["timeupdate", "progress", "durationchange", "seeked"].forEach(function (e) { v.addEventListener(e, paint); });
  v.addEventListener("volumechange", loud);

  // ── subtitles: the browser reads them, we set them, over the deck in full screen; on an iPhone's own full screen it sets them itself ──
  function retrack() {
    all("track", v).forEach(function (t) { t.remove(); }); tracks = {};
    D.subs.forEach(function (c) {
      var t = document.createElement("track"); t.kind = "subtitles"; t.srclang = c; t.label = D.names[c]; t.src = "/assets/film/ftw46-v2-" + lang + "." + c + ".vtt" + D.v;
      v.appendChild(t); tracks[c] = t; t.track.mode = "disabled"; t.track.addEventListener("cuechange", subtitle); t.addEventListener("load", subtitle);
    });
    show();
  }
  function show(native) { Object.keys(tracks).forEach(function (c) { tracks[c].track.mode = started && c === sub ? native ? "showing" : "hidden" : "disabled"; }); subtitle(); }
  function subtitle() {
    var b = $("fm-cc"), t = sub && started && tracks[sub] && tracks[sub].track, c = t && t.mode === "hidden" && t.activeCues, w = "";
    if (c) for (var i = 0; i < c.length; i++) w += (w ? "\n" : "") + c[i].text.replace(/<[^>]*>/g, "").replace(/\s*\n\s*/g, /ja|zh/.test(sub) ? "" : " ");      // a phrase is not broken where the file breaks it: the window's width does
    b.hidden = !w; if (b.firstChild.textContent !== w) { b.firstChild.textContent = w; b.lang = sub; }
  }
  v.addEventListener("webkitbeginfullscreen", function () { show(true); }); v.addEventListener("webkitendfullscreen", function () { show(); });

  // ── the deck ──
  function paint() {
    var t = pos(), d = dur(), at = clamp(t / d, 0, 1), got = 0, b = v.buffered, i, c = chapter(t);
    if (started && !drag) for (i = 0; i < b.length; i++) if (b.start(i) <= t + 1) got = Math.max(got, b.end(i));
    if (!drag) { line.style.setProperty("--at", at); line.style.setProperty("--got", clamp(got / d, 0, 1)); }
    $("fm-time").textContent = fmt(t) + " / " + fmt(d); $("fm-now-name").textContent = CH[c];
    line.setAttribute("aria-valuemax", Math.round(d)); line.setAttribute("aria-valuenow", Math.round(t)); line.setAttribute("aria-valuetext", fmt(t) + " · " + CH[c]);
    if (paint.c === (c = started ? c : -1)) return; paint.c = c;
    all("#fm-list button").forEach(function (x, n) { if (n !== c) return x.removeAttribute("aria-current"); x.setAttribute("aria-current", "true"); var L = $("fm-list"); if (L.scrollHeight > L.clientHeight) L.scrollTop = x.parentNode.offsetTop - L.clientHeight / 2; });
  }
  function state() { var on = started && !v.paused && !v.ended, p = $("fm-pp"); box.classList.toggle("playing", on); p.title = on ? say.pause : say.play; p.setAttribute("aria-label", p.title); paint(); }
  function loud() { var m = v.muted || v.volume === 0, b = $("fm-mute"); box.classList.toggle("mute", m); b.setAttribute("aria-pressed", m ? "true" : "false"); b.title = m ? say.sound : say.mute; b.setAttribute("aria-label", b.title); $("fm-vol").value = m ? 0 : Math.round(v.volume * 100); }
  function marks() {
    all(".fm-tick", line).forEach(function (x) { x.remove(); });
    F().ch.slice(1).forEach(function (t) { var i = document.createElement("i"); i.className = "fm-tick"; i.style.left = t / F().sec * 100 + "%"; line.firstChild.appendChild(i); });
    all("#fm-list time").forEach(function (x, n) { x.textContent = fmt(F().ch[n]); });
  }
  function words() {
    $("fm-sub-v").textContent = sub; $("fm-rate").firstChild.textContent = times(rate); $("fm-q").firstChild.textContent = q === "light" ? "720p" : "1080p";
    $("fm-tech").textContent = opus ? "Opus 256 kbit/s · 48 kHz" : (q === "light" ? "AAC 192" : "AAC 304") + " kbit/s · 48 kHz"; $("fm-len").textContent = fmt(F().sec);
    all(".fm-chips a").forEach(function (a) { if (a.dataset.film === lang) a.setAttribute("aria-current", "true"); else a.removeAttribute("aria-current"); });
    var y = $("fm-yt"); y.hidden = !F().yt; if (F().yt) y.href = "https://youtu.be/" + F().yt; paint();
  }
  // the same place of the same chapter: the films in different languages are of different lengths
  function speak(c) {
    if (c === lang || !D.films[c]) return; var t = pos(), i = chapter(t), a = F().ch, on = started && !v.paused, f = (t - a[i]) / ((a[i + 1] || F().sec) - a[i]);
    if (sub === lang && c !== D.page) sub = D.page; else if (sub === c) sub = "";
    lang = c; a = F().ch; t = a[i] + clamp(f, 0, 0.98) * ((a[i + 1] || F().sec) - a[i]); D.subs.sort(function (x, y) { return order(x) - order(y); });
    marks(); if (started) open(t, on); retrack(); words();
  }
  var order = (function () { var was = D.subs.slice().sort(function (a, b) { var k = Object.keys(D.names); return k.indexOf(a) - k.indexOf(b); }); return function (c) { return c === lang ? -2 : c === D.page ? -1 : was.indexOf(c); }; })();

  // ── the menus, over the picture ──
  var pop = null, by = null;
  function shut(back) { if (!pop) return; pop.remove(); pop = null; by.setAttribute("aria-expanded", "false"); if (back) by.focus({ preventScroll: true }); by = null; wake(); }
  function menu(b, rows, now, pick) {
    var was = by; shut(); if (was === b) return; by = b; b.setAttribute("aria-expanded", "true");
    pop = document.createElement("div"); pop.className = "fm-pop"; pop.setAttribute("role", "menu"); pop.setAttribute("aria-label", b.getAttribute("aria-label") || b.title);
    rows.forEach(function (r) {
      var x = document.createElement("button"); x.type = "button"; x.setAttribute("role", "menuitemradio"); x.setAttribute("aria-checked", r[0] === now ? "true" : "false"); x.tabIndex = -1;
      if (r[2]) { var t = document.createElement("time"); t.dir = "ltr"; t.textContent = r[2]; x.appendChild(t); }
      var s = document.createElement("span"); s.textContent = r[1]; if (r[3]) s.lang = r[3]; x.appendChild(s); x.addEventListener("click", function () { shut(true); pick(r[0]); }); pop.appendChild(x);
    });
    deck.appendChild(pop);
    var r = b.getBoundingClientRect(), d = deck.getBoundingClientRect(), w = pop.offsetWidth; pop.style.left = clamp(r.left + r.width / 2 - w / 2 - d.left, 8, Math.max(8, d.width - w - 8)) + "px"; pop.style.bottom = d.bottom - r.top + 8 + "px";
    pop.style.maxHeight = Math.max(160, Math.min(440, r.top - (full() ? 16 : 74))) + "px"; var on = pop.querySelector('[aria-checked="true"]') || pop.firstChild; on.focus({ preventScroll: true }); pop.scrollTop = on.offsetTop - pop.clientHeight / 2 + on.offsetHeight / 2;
  }
  $("fm-now").addEventListener("click", function () { menu(this, CH.map(function (n, i) { return [i, n, fmt(F().ch[i])]; }), started ? chapter(pos()) : -1, function (i) { seek(F().ch[i]); }); });
  $("fm-sub").addEventListener("click", function () { menu(this, [["", say.off]].concat(D.subs.map(function (c) { return [c, D.names[c], "", c]; })), sub, function (c) { setSub(c); }); });
  $("fm-rate").addEventListener("click", function () { menu(this, [0.75, 1, 1.25, 1.5, 2].map(function (r) { return [r, times(r)]; }), rate, function (r) { rate = r; v.playbackRate = v.defaultPlaybackRate = r; words(); }); });
  $("fm-q").addEventListener("click", function () { menu(this, [["hd", say.hd], ["light", say.light]], q, function (x) { keep("ruach.film.q", x); if (x === q) return; q = x; if (started) open(pos(), !v.paused); words(); }); });
  function setSub(c) { sub = c; if (c) setSub.last = c; show(); words(); }
  document.addEventListener("pointerdown", function (e) { if (pop && !pop.contains(e.target) && !by.contains(e.target)) shut(); });

  // ── the line: a press, a drag, the name of the chapter under the finger ──
  var share = function (e) { var r = line.getBoundingClientRect(); return clamp((e.clientX - r.left) / r.width, 0, 1); };
  function hint(x) { var t = x * dur(); tip.hidden = false; tip.textContent = fmt(t) + " · " + CH[chapter(t)]; var w = tip.offsetWidth, W = line.offsetWidth; tip.style.left = clamp(x * W - w / 2, 0, Math.max(0, W - w)) + "px"; }
  line.addEventListener("pointerdown", function (e) { if (e.button) return; drag = true; line.setPointerCapture(e.pointerId); var x = share(e); line.style.setProperty("--at", x); hint(x); });
  line.addEventListener("pointermove", function (e) { var x = share(e); hint(x); if (drag) line.style.setProperty("--at", x); });
  line.addEventListener("pointerup", function (e) { if (!drag) return; drag = false; seek(share(e) * dur()); if (e.pointerType !== "mouse") tip.hidden = true; });
  line.addEventListener("pointercancel", function () { drag = false; tip.hidden = true; paint(); });
  line.addEventListener("pointerleave", function () { if (!drag) tip.hidden = true; });

  // ── full screen: the deck over the picture, gone while nobody moves ──
  var full = function () { return (document.fullscreenElement || document.webkitFullscreenElement) === box; }, idle = 0;
  function screen() {
    if (full()) return (document.exitFullscreen || document.webkitExitFullscreen).call(document);
    var f = box.requestFullscreen || box.webkitRequestFullscreen; if (f) { var p = f.call(box); if (p && p.catch) p.catch(function () {}); } else if (v.webkitEnterFullscreen) { if (!started) open(0, true); v.webkitEnterFullscreen(); }
  }
  function wake() { box.classList.remove("still"); clearTimeout(idle); if (full() && !v.paused && !pop) idle = setTimeout(function () { box.classList.add("still"); }, 2800); }
  ["fullscreenchange", "webkitfullscreenchange"].forEach(function (e) { document.addEventListener(e, function () { shut(); var b = $("fm-full"), on = full(); box.classList.toggle("full", on); b.title = on ? say.back : say.full; b.setAttribute("aria-label", b.title); wake(); }); });
  box.addEventListener("pointermove", wake); box.addEventListener("focusin", wake);
  $("fm-full").addEventListener("click", screen);

  $("fm-big").addEventListener("click", function () { toggle(); box.focus({ preventScroll: true }); }); $("fm-pp").addEventListener("click", toggle);
  var tapped = "";
  pic.addEventListener("pointerdown", function (e) { tapped = e.pointerType; });
  pic.addEventListener("click", function (e) {      // a press on the picture; in full screen a finger only calls the deck
    if (e.target.closest("button") || !started) return; if (pop) return shut(); box.focus({ preventScroll: true });
    if (full() && tapped === "touch") { if (box.classList.contains("still")) wake(); else if (!v.paused) box.classList.add("still"); else toggle(); return; }
    toggle();
  });
  pic.addEventListener("dblclick", function (e) { if (tapped !== "touch" && !e.target.closest("button")) screen(); });
  $("fm-mute").addEventListener("click", function () { if (v.volume === 0) { v.volume = 1; v.muted = false; } else v.muted = !v.muted; });
  $("fm-vol").addEventListener("input", function () { v.muted = false; v.volume = this.value / 100; });
  all(".fm-chips a").forEach(function (a) { a.addEventListener("click", function (e) { if (e.metaKey || e.ctrlKey || e.shiftKey) return; e.preventDefault(); speak(a.dataset.film); }); });
  all("#fm-list li").forEach(function (li, i) { var b = document.createElement("button"); b.type = "button"; while (li.firstChild) b.appendChild(li.firstChild); li.appendChild(b); b.addEventListener("click", function () { seek(F().ch[i]); if (started && v.paused) v.play().catch(function () {}); }); });

  box.addEventListener("keydown", function (e) {
    if (e.altKey || e.ctrlKey || e.metaKey) return; var k = e.code || e.key, b = e.target, i, L;
    if (pop && pop.contains(b)) {
      L = all("button", pop); i = L.indexOf(b); var to = { ArrowDown: i + 1, ArrowUp: i - 1, Home: 0, End: L.length - 1 }[k];
      if (k === "Escape" || k === "Tab") { e.preventDefault(); e.stopPropagation(); shut(true); } else if (to !== undefined) { e.preventDefault(); L[(to + L.length) % L.length].focus(); }
      return;
    }
    if (b.id === "fm-vol" || b.tagName === "BUTTON" && (k === "Space" || k === "Enter")) return;
    var c = F().ch, t = pos(), n = chapter(t), act = {
      Space: toggle, KeyK: toggle, Enter: b === line || b === box ? toggle : null, ArrowLeft: function () { seek(t - 5); }, ArrowRight: function () { seek(t + 5); }, KeyJ: function () { seek(t - 10); }, KeyL: function () { seek(t + 10); },
      PageUp: function () { seek(c[t - c[n] > 3 || !n ? n : n - 1]); }, PageDown: function () { if (n < c.length - 1) seek(c[n + 1]); }, Home: function () { seek(0); }, End: function () { seek(dur()); },
      KeyM: function () { v.muted = !v.muted; }, KeyF: screen, KeyC: function () { setSub(sub ? "" : setSub.last || (D.page !== lang ? D.page : lang)); },
      ArrowUp: full() && function () { v.muted = false; v.volume = clamp(v.volume + 0.05, 0, 1); }, ArrowDown: full() && function () { v.volume = clamp(v.volume - 0.05, 0, 1); }
    }[k];
    if (act) { e.preventDefault(); act(); wake(); }
  });

  // ── ready ──
  v.controls = false; all("source", v).forEach(function (s) { s.remove(); }); box.tabIndex = -1; root.classList.add("js"); if (touch) box.classList.add("touch");
  $("fm-big").hidden = false; deck.hidden = false; setSub.last = sub; marks(); retrack(); loud(); state(); words();
  v.addEventListener("loadstart", function () { show(); });
  window.addEventListener("resize", function () { shut(); });
})();
