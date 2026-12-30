// HERESY 3519, 3565 · the Radio's public page. No accounts, no cookies, no request to any other site; on the listener's machine only his volume is kept.
// The rules of a phone (radio/DESIGN.md §9.4): a broken or a standing stream is opened anew at a fresh address after 0.5, 1, 2, 4… 30 s; Pause drops the
// source and Play opens it anew; a page back in sight asks at once what sounds; another channel is one tap, its source set in the tap's own handler.
// WHERE THE EAR IS. The tower counts the frames of its sound (24 ms each) and says with which one this very stream begins («tuned»), and with which one a
// song began. So the ear's place is that frame and the player's own clock, whatever lies in the buffer: the ring round the button, the change of the
// title, the end of the sleep timer and the movement (the levels the tower reads out of the frames) all go by it. The sound itself is never touched.
(function () {
  "use strict";
  var $ = function (id) { return document.getElementById(id); };
  var W = {}, STY = {}, lang = "en", loc = "en", station = {}, channels = [], cur = null, now = null, word = "", es = null, audio = new Audio();
  var playing = false, tries = 0, again = 0, lastTime = 0, lastMove = 0, given = {}, sung_s = {}, sayTimer = 0, lastSse = 0, drawn = null, goneTimer = 0, goneSaid = false;
  var FRAME = 0.024, line = [], edge = null, tuned = null, token = "", lv = {}, still = window.matchMedia ? matchMedia("(prefers-reduced-motion: reduce)") : { matches: false };
  audio.preload = "none";
  audio.setAttribute("x-webkit-airplay", "allow");

  var FSI = String.fromCharCode(0x2068), PDI = String.fromCharCode(0x2069);
  // HERESY 3578: which way a song's words read is said by most of its letters, not by the first of them: a Russian song that opens on one Hebrew letter stays left to right
  function way(s) { var he = (String(s).match(/[\u0590-\u08FF\uFB1D-\uFDFF\uFE70-\uFEFC]/g) || []).length, all = (String(s).match(/\p{L}/gu) || []).length; return he * 2 > all ? "rtl" : "ltr"; }
  function aim(e) {                                    // two scripts in it: our count rules; one alone: the page's own style knows its way
    var s = e.textContent;
    e.dir = way(s); e.style.unicodeBidi = /[\u0590-\u08FF\uFB1D-\uFDFF]/.test(s) && /[A-Za-z\u00C0-\u052F]/.test(s) ? "isolate" : ""; return e;
  }
  function apart(s) { return /[\u0590-\u08FF]/.test(s) !== (lang === "he") ? FSI + s + PDI : s; }      // a name in a script of the other direction inside our sentence keeps to itself
  function t(k, a, b) {
    var s = (W[lang] && W[lang][k]) || (W.en && W.en[k]) || "";
    return s.replace("{0}", a === undefined ? "" : a).replace("{1}", b === undefined ? "" : b);
  }
  function say(words, keep) {
    clearTimeout(sayTimer);
    $("say").textContent = words || "";
    if (words && !keep) sayTimer = setTimeout(function () { $("say").textContent = ""; }, 6000);
  }
  function put(id, s) { var e = $(id); if (e.textContent !== s) e.textContent = s; }
  function el(tag, cls, words) { var e = document.createElement(tag); if (cls) e.className = cls; if (words !== undefined) e.textContent = words; return e; }
  function name(e, s) { e.setAttribute("aria-label", s); e.title = s; }
  function mmss(s) { s = Math.max(0, Math.floor(s)); return Math.floor(s / 60) + ":" + ("0" + s % 60).slice(-2); }
  function clock(at) { return new Date(at * 1000).toLocaleTimeString(loc, { hour: "numeric", minute: "2-digit" }); }

  // ---- what stands on the page
  function tabs() {
    var n = $("tabs");
    n.hidden = channels.length < 2;
    n.textContent = "";
    channels.forEach(function (c) {
      var b = el("button", "", c.name);
      b.type = "button";
      b.setAttribute("role", "tab");
      b.setAttribute("aria-selected", c.id === cur ? "true" : "false");
      b.dataset.colour = known(c.colour);
      if (c.colour.charAt(0) === "#") b.style.setProperty("--c", c.colour);
      if (!c.on) b.dataset.off = "1";
      b.addEventListener("click", function () { if (c.id !== cur) go(c.id, true); });
      n.appendChild(b);
    });
  }
  function known(c) { return c.charAt(0) === "#" ? "own" : c; }
  function chan() { return channels.filter(function (c) { return c.id === cur; })[0] || null; }
  function dress() {
    if (!W.en) return;
    var c = chan(), d = document.documentElement, s = station;
    d.dataset.theme = s.theme === "day" ? "day" : "night";
    if (c) {
      d.dataset.colour = known(c.colour);
      if (c.colour.charAt(0) === "#") d.style.setProperty("--c", c.colour); else d.style.removeProperty("--c");
      var app = document.querySelector("link[rel=manifest]");
      if (app) app.href = "/" + c.id + "/app.webmanifest";
    }
    put("station", s.name || (c ? c.name : ""));
    if (c && s.name && channels.length < 2 && c.name !== s.name) $("station").appendChild(el("small", "", c.name));      // with several the tabs say it
    document.querySelector("#past h3").textContent = t("last");
    document.querySelector("#wordsbox summary").textContent = t("words");
    document.querySelector("#tech summary").textContent = t("about");
    put("ai", s.ai_line === false ? "" : t("ai"));
    put("privacy", t("privacy"));
    put("fish", c && c.fish ? t("fish") : "");                // its makers are named only where the Narrator's voice is on the air
    // who stands behind the station: only what he filled in
    var mail = s.contact && s.contact.indexOf("https://") !== 0, r = $("reach"), pic = $("pic");
    $("who").hidden = !(s.contact || s.schedule || s.picture);
    put("name", s.name || (c ? c.name : ""));
    put("about1", c && c.line ? c.line : "");
    put("hoursw", s.schedule ? t("hours") : "");
    put("hours", s.schedule || "");
    r.parentNode.hidden = !s.contact;
    if (s.contact) { r.href = (mail ? "mailto:" : "") + s.contact; r.textContent = mail ? s.contact : s.contact.replace(/^https:\/\/|\/$/g, ""); }
    put("reachw", t("contact") + ": ");
    pic.hidden = !s.picture;
    if (s.picture && pic.dataset.src !== s.picture) { pic.dataset.src = s.picture; pic.onerror = function () { pic.hidden = true; }; pic.src = s.picture; }
    var g = $("give"), don = s.donate;
    g.hidden = !(don && /^https:\/\//.test(don.url));
    if (!g.hidden) { g.href = don.url; g.textContent = don.words || t("give"); }
    $("heart").hidden = s.hearts === false;
    name($("heart"), t("heart"));
    $("tabs").setAttribute("aria-label", t("channels"));
    [["timer", "timer"], ["share", "share"], ["other", "other"], ["cast", "cast"]].forEach(function (x) { if (x[0] !== "timer" || !timer) $(x[0]).lastElementChild.textContent = t(x[1]); });
    name($("mute"), t("volume"));
    $("volume").setAttribute("aria-label", t("volume"));
    put("boxx", t("close"));
    face();
  }
  function kinds(rows) {                              // «Industrial metal · male voice»: the words of the closed list, in the reader's language
    var s = (rows || []).map(function (w) { var x = STY[w] || {}; return (lang === "en" ? "" : x[lang]) || x.en || w; }).join(" · ");
    return s.charAt(0).toLocaleUpperCase(lang) + s.slice(1);
  }
  function scene(e, title, k) {
    var sig = title + "|" + k;
    if (e.dataset.of === sig) return;
    e.dataset.of = sig;
    e.innerHTML = window.RadioScenes ? window.RadioScenes.svg(title, "", k) : "";
  }
  function late() { return ((now && now.heart_s) || 45) + 8; }      // so long one hears a song before a heart for it after its end; the tower counts the same, some seconds ahead of the ear
  function fit() {                                    // on a phone the cover gives way, so that every button stands on the first screen, however long the song's name is
    var d = document.documentElement, over;
    d.style.removeProperty("--less");
    if (window.matchMedia && matchMedia("(min-width: 860px), (min-width: 560px) and (max-height: 500px)").matches) return;
    over = Math.ceil($("tools").getBoundingClientRect().bottom + window.pageYOffset + 6 - d.clientHeight);
    // the cover may stand narrower than its rule by height allows (a phone's width): that much of --less would be spent on nothing (HERESY 3577)
    if (over > 0) d.style.setProperty("--less", over + Math.max(0, Math.max(200, d.clientHeight - 460) - document.querySelector(".cover").offsetWidth) + "px");
  }
  function face() {
    document.body.classList.toggle("on", playing);
    if (!W.en) return;                                 // our words are not here yet: what the tower wrote stands
    var c = chan(), n = now && now.now, host = n && n.kind === "voice" && n.host, title = host ? t("mic", apart(n.host)) : (n && n.title) || (c ? c.name : station.name || "");
    put("title", title);
    aim($("title"));
    $("title").parentNode.classList.toggle("long", title.length > 26);
    put("line", speaks() ? t("mic", apart(n.host)) : (n && !host && kinds(n.style)) || (c && c.line) || "");
    heads(now ? now.listeners : null);
    put("hearts", n && n.hearts ? String(n.hearts) : "");
    $("heart").classList.toggle("given", !!(n && given[n.id]));
    $("heart").setAttribute("aria-disabled", n && n.kind === "song" && n.title ? "false" : "true");
    name($("heart"), t(n && n.kind === "song" && n.title ? "heart" : "nosong"));
    var full = (n && n.model) || "";                           // to a stranger the family's name says enough; the file's whole name stands under «About this station»
    put("credit", station.credit === false ? "" : full ? t("credit", /FTW/.test(full) ? "YuE2 FTW" : "YuE2") : t("made"));
    put("model", station.credit === false || !full ? "" : t("model", full));
    var made = (n && n.craft) || {};                           // HERESY 3577: which model sang it, by which decoder, sampler and steps; the owner's switch for the model's name rules it all
    put("craft", station.credit === false || !full || n.kind === "voice" ? "" : [full, made.decoder, made.solver, made.steps ? t("steps", made.steps) : ""].filter(Boolean).join(" · "));
    var src = (n && n.cover) || "", img = $("cover");
    if (img.dataset.src !== src) {
      img.dataset.src = src;
      if (src) { img.onload = function () { bare(false); }; img.onerror = function () { bare(true); }; img.src = src; } else bare(true);
    }
    if (drawn !== title + (n && n.scene)) {                    // no cover: a scene the tower chose by the song's mood, never the one before it
      drawn = title + (n && n.scene);
      scene($("nocover"), title, n && n.title ? n.scene : undefined);
      scene($("noglow"), title, n && n.title ? n.scene : undefined);
    }
    words();
    past();
    document.title = (playing ? "▶ " : "") + title + (station.name && station.name !== title ? " · " + station.name : "");
    name($("play"), playing ? t("stop") : t("play"));
    fit();
    if ("mediaSession" in navigator && window.MediaMetadata) {
      navigator.mediaSession.metadata = new MediaMetadata({ title: title, artist: (n && kinds(n.style)) || (c ? c.name : ""), album: station.name || "",
        artwork: [src ? { src: src, sizes: "600x600", type: "image/jpeg" } : { src: "/icon-512.png", sizes: "512x512", type: "image/png" }] });
      try { navigator.mediaSession.playbackState = playing ? "playing" : "paused"; } catch (e) { }
    }
    far();
  }
  function bare(v) {
    var img = $("cover"), g = $("glow");
    img.hidden = v;
    $("nocover").hidden = !v;
    if (!v) g.src = img.src;
    g.hidden = v;
    $("noglow").hidden = !v;
  }
  function heads(n) {
    $("count").hidden = n === null || n === undefined;
    if (!$("count").hidden) { put("listeners", String(n)); name($("count"), t("listeners", n)); }
  }
  function words() {
    var n = now && now.now, w = $("wordsbox"), has = !!(n && n.words);
    if (has && w.hidden && !w.dataset.met) { w.dataset.met = "1"; w.open = !!(window.matchMedia && matchMedia("(min-width: 860px)").matches); }
    w.hidden = !has;
    put("words", (n && n.words) || "");
    aim($("words"));
  }

  // ---- the last songs: a cover, a heart still for some minutes, the words where the owner shows them
  var HEART = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 20.5C5 15.4 2.6 12 2.6 8.6 2.6 5.8 4.7 4 7 4c2 0 3.8 1.1 5 3 1.2-1.9 3-3 5-3 2.300 0 4.400 1.800 4.400 4.600 0 3.400-2.400 6.800-9.400 11.900z"/></svg>';
  var PAGE = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 6h14M5 10.500h14M5 15h9M5 19.500h6"/></svg>';
  var open = {}, sung = {}, notes = {}, pastSig = "";
  function past() {
    var rows = (now && now.last) || [], ul = $("last"), t0 = Date.now(), sig;
    rows.forEach(function (r) { if (r.love && !r.till) r.till = t0 + r.love * 1000; });
    sig = JSON.stringify([lang, rows.map(function (r) { return [r.id, r.title, r.hearts, given[r.id], open[r.id], r.words, sung[r.id] && 1, r.till > t0, sung_s[r.id] >= late(), notes[r.id]]; }), station.hearts, $("wordsbox").hidden]);
    if (sig === pastSig) return;
    pastSig = sig;
    $("past").hidden = !rows.length;
    $("low").classList.toggle("alone", $("wordsbox").hidden || !rows.length);
    var had = document.activeElement && ul.contains(document.activeElement) ? document.activeElement.dataset.k : "";
    ul.textContent = "";
    rows.forEach(function (r) {
      var li = el("li"), row = el("div", "row"), th = el("div", "th"), what = el("div"), acts = el("div", "acts"), b, img;
      if (r.cover) {
        img = el("img");
        img.alt = ""; img.loading = "lazy"; img.src = r.cover;
        img.onerror = function () { th.textContent = ""; scene(th, r.title, r.scene); };
        th.appendChild(img);
      } else scene(th, r.title, r.scene);
      what.appendChild(aim(el("b", "", r.title)));
      if (notes[r.id]) { var nt = el("small", "nt", notes[r.id]); nt.setAttribute("role", "status"); what.appendChild(nt); }
      else if (kinds(r.style)) what.appendChild(el("small", "", kinds(r.style)));
      if (r.words) {
        b = el("button");
        b.type = "button"; b.dataset.k = "w" + r.id; b.innerHTML = PAGE; name(b, t("words") + ": " + r.title);
        b.setAttribute("aria-expanded", open[r.id] ? "true" : "false");
        b.addEventListener("click", function () { open[r.id] = !open[r.id]; past(); if (open[r.id]) lyrics(r.id); });
        acts.appendChild(b);
      }
      if (station.hearts !== false && (r.till > t0 || r.hearts || given[r.id])) {
        var may = given[r.id] || sung_s[r.id] >= late();                // who came after this song is told so, and is not sent to listen to what is over
        b = el(r.till > t0 ? "button" : "span", "hb" + (given[r.id] ? " given" : ""));
        b.innerHTML = HEART;
        if (r.hearts) b.appendChild(el("span", "", String(r.hearts)));
        if (r.till > t0) {
          b.type = "button"; b.dataset.k = "h" + r.id;
          name(b, t("heart") + ": " + r.title + (may ? "" : ". " + t("unheard")));
          b.setAttribute("aria-disabled", may ? "false" : "true");
          b.addEventListener("click", function () { if (given[r.id] || sung_s[r.id] >= late()) love(r.id, true); else note(r.id, t("unheard")); });
        }
        acts.appendChild(b);
      }
      var at = el("time", "", clock(r.at));
      at.dateTime = new Date(r.at * 1000).toISOString();
      acts.appendChild(at);
      [th, what, acts].forEach(function (x) { row.appendChild(x); });
      li.appendChild(row);
      if (r.words && open[r.id] && sung[r.id]) { var p = el("p", "lw", sung[r.id]); li.appendChild(aim(p)); }
      ul.appendChild(li);
    });
    if (had) { var e = ul.querySelector('[data-k="' + had + '"]'); if (e) e.focus(); }
  }
  function note(id, words) {                         // said where he touched: on a phone the page's own line is out of sight there
    notes[id] = words;
    past();
    setTimeout(function () { if (notes[id] === words) { delete notes[id]; past(); } }, 6000);
  }
  function lyrics(id) {
    if (sung[id]) return;
    fetch("/" + cur + "/words/" + id).then(function (r) { if (!r.ok) throw 0; return r.json(); }).then(function (j) { sung[id] = j.words; past(); }).catch(function () { open[id] = false; past(); });
  }

  // ---- where the ear is, in frames of the station
  function live() { return edge ? edge.f + (performance.now() - edge.at) / 1000 / FRAME : null; }      // what leaves the tower now
  function mark(f) { if (typeof f === "number") edge = { f: f, at: performance.now() }; }
  function lag() {                                    // how much sound lies between the tower and the ear, by the buffer: when the tower has not said where the stream began
    try { var b = audio.buffered; return playing && b.length ? Math.min(20, Math.max(0, b.end(b.length - 1) - audio.currentTime)) : 0; } catch (e) { return 0; }
  }
  function ear() {
    var l = live(), by;
    if (!playing) return l;
    by = l === null ? null : l - lag() / FRAME;
    if (tuned && tuned.t === token) {
      var f = tuned.f + audio.currentTime / FRAME;
      if (by === null || Math.abs(f - by) < 40 / FRAME) return f;
    }
    return by;
  }
  function start(n) { return typeof n.from === "number" ? n.from : n.frame; }      // since when it is heard here: later than its own beginning, when it was broken off and goes on
  function gone_() {                                  // seconds of the song heard by now, or null
    var n = now && now.now, f = ear();
    return n && typeof n.frame === "number" && f !== null && n.seconds > 0 && n.title ? Math.max(0, Math.min(n.seconds, (f - n.frame) * FRAME)) : null;
  }
  function behind() {                                 // just begun to listen: what comes first is the end of the song before, for some seconds yet
    var n = now && now.now, f = ear(), l = n && now.last && now.last[0];
    if (!playing || !l || f === null || typeof n.frame !== "number" || typeof l.frame !== "number" || f >= start(n) - 8 || f < l.frame) return;
    var short_ = f > l.frame + l.seconds / FRAME + 8;      // or of the jingle, or the host's words, between the two
    line.unshift(Object.assign(now, { came: performance.now() }));
    now = Object.assign({}, now, { last: short_ ? now.last : now.last.slice(1),
      now: short_ ? { id: "-", kind: "jingle", title: "", frame: l.frame, seconds: 0 } : Object.assign({}, l, { kind: "song", words: "" }) });
    face();
  }
  function speaks() { var n = now && now.now, s = n && n.host_s ? gone_() : null; return s !== null && s < n.host_s; }      // the host over the song's beginning
  var farSig = "";
  function far() {
    var s = gone_(), n = now && now.now, r = $("ring"), sig = s === null ? "" : mmss(s) + "/" + mmss(n.seconds);
    r.classList.toggle("none", s === null || s < 0.5);
    if (s !== null) $("gone").style.strokeDasharray = (100 * s / n.seconds).toFixed(2) + " 100";
    if (sig === farSig) return;
    farSig = sig;
    put("far", s === null ? "" : mmss(s) + " / " + mmss(n.seconds));
    r.setAttribute("aria-label", s === null ? "" : t("far", mmss(s), mmss(n.seconds)));
  }
  setInterval(function () {                           // what waits for the ear: a new song, the host's words; how far it is; the sleep timer
    var f = ear(), m = now && now.now && now.now.host_s, had = !!m && $("line").textContent === t("mic", apart(now.now.host));
    while (line.length && (f === null || !playing || !line[0].now || f >= start(line[0].now) || performance.now() - line[0].came > 45000)) { now = line.shift(); face(); }
    behind();
    if (m && had !== speaks()) face();
    far();
    sleep_();
  }, 250);
  setInterval(function () { if (now && !document.hidden) past(); }, 10000);
  var tick = "", tickAt = 0;
  setInterval(function () {                           // how long each song was heard here, by the player's own clock: a heart after its end is for those only
    var n = now && now.now, id = playing && n && n.kind === "song" ? n.id : "", d = audio.currentTime - tickAt;
    if (id && id === tick && d > 0) sung_s[id] = (sung_s[id] || 0) + d;
    tick = id; tickAt = audio.currentTime;
  }, 1000);

  // ---- a quiet movement with the sound
  var top_ = 40, low_ = 10, was = 0, raf = 0;
  function sway() {
    raf = 0;
    if (!playing || document.hidden || still.matches) { $("halo").style.opacity = 0; return; }
    var f = ear(), v = f === null ? undefined : lv[Math.floor(f / 4)], x = 0;
    if (v !== undefined) {
      top_ = Math.max(v, top_ - 0.004); low_ = Math.min(v, low_ + 0.004);
      x = Math.max(0, Math.min(1, (v - Math.max(low_, top_ - 16)) / Math.max(6, Math.min(16, top_ - low_))));
    }
    was += (x - was) * (x > was ? 0.35 : 0.09);
    $("halo").style.transform = "scale(" + (1 + 0.24 * was).toFixed(3) + ")";
    $("halo").style.opacity = (0.34 * was).toFixed(3);
    raf = requestAnimationFrame(sway);
  }
  function moving() { if (!raf && playing) raf = requestAnimationFrame(sway); }

  // ---- the sound
  function open_() {
    clearTimeout(again);
    if (!cur) cur = document.body.dataset.c || null;   // pressed before the page knew its channels: the tower wrote this one into it
    if (!cur) return document.body.classList.add("wait");      // go() begins the sound as soon as there is one
    lastMove = Date.now();
    lastTime = 0;
    token = Date.now().toString(36) + Math.random().toString(36).slice(2, 6);
    document.body.classList.add("wait");
    audio.src = "/" + cur + "/live.mp3?w=" + encodeURIComponent(word) + "&t=" + token;
    var p = audio.play();
    if (p && p.catch) p.catch(function (e) { if (e && e.name === "NotAllowedError") { stop(); say(t("tap"), true); } });
  }
  function play() { playing = true; tries = 0; open_(); face(); moving(); listen_(); }
  function stop() {
    playing = false;
    goneSaid = false;
    clearTimeout(again);
    audio.removeAttribute("src");
    audio.load();
    document.body.classList.remove("wait");
    say("");
    setTimer(null);
    while (line.length) now = line.shift();
    face();
  }
  function broke() {                                  // the line went: called anew, later and later, never all at once
    if (!playing) return;
    clearTimeout(again);
    document.body.classList.add("wait");
    var wait = Math.min(30, 0.5 * Math.pow(2, tries)) * (0.7 + 0.6 * Math.random());
    if (++tries > 1) say(t("back"), true);
    again = setTimeout(function () {
      ask(function (n) { if (n && n.now === null && !n.last.length) say(t("off"), true); });
      open_();
    }, wait * 1000);
  }
  ["error", "ended"].forEach(function (e) { audio.addEventListener(e, function () { if (audio.getAttribute("src")) broke(); }); });
  audio.addEventListener("playing", function () { document.body.classList.remove("wait"); say(""); lastMove = Date.now(); moving(); });
  audio.addEventListener("timeupdate", function () {
    if (audio.currentTime !== lastTime) {
      lastTime = audio.currentTime;
      lastMove = Date.now();
      if (lastTime > 5) tries = 0;
    }
  });
  setInterval(function () {
    if (playing && Date.now() - lastMove > 8000) { lastMove = Date.now(); broke(); }
    if (!document.hidden && Date.now() - lastSse > 45000) listen();
  }, 1000);
  window.addEventListener("online", function () {     // the net is back: at once, not at the end of a long wait
    if (playing && (document.body.classList.contains("wait") || audio.error)) { tries = 0; open_(); }
    if (cur) { ask(); listen(); }
  });

  // ---- how loud: kept for the next time in this browser alone
  var loud = 1, quiet = false;
  function volume(v, keep) {
    loud = v;
    if (keep) { quiet = false; try { localStorage.setItem("radio.volume", String(Math.round(v * 100))); } catch (e) { } }
    audio.muted = quiet;
    if (!timer || !timer.fade) audio.volume = v;
    $("volume").value = Math.round(v * 100);
    $("volume").style.setProperty("--v", Math.round(v * 100) + "%");
    document.body.classList.toggle("quiet", quiet || v === 0);
  }
  function mute() { quiet = !quiet; if (!quiet && loud === 0) loud = 0.5; volume(loud, false); }
  (function () { var v = null; try { v = localStorage.getItem("radio.volume"); } catch (e) { } volume(/^\d{1,3}$/.test(v || "") ? Math.min(100, +v) / 100 : 1, false); })();
  $("volume").addEventListener("input", function () { volume($("volume").value / 100, true); });
  $("mute").addEventListener("click", mute);

  // ---- the sleep timer: the music fades away by itself
  var timer = null, FADE = 20, FADE_END = 5;
  function setTimer(x) {
    timer = x;
    audio.volume = loud;
    $("timer").setAttribute("aria-pressed", x ? "true" : "false");
    $("timer").lastElementChild.textContent = !x ? t("timer") : x.min ? t("min", x.min) : t("end");
  }
  function sleep_() {
    if (!timer) return;
    var left, n = now && now.now, s = gone_();
    if (timer.min) {
      left = (timer.at - performance.now()) / 1000;
      $("timer").lastElementChild.textContent = t("min", Math.max(1, Math.ceil(left / 60)));
    } else {
      if (!timer.id || timer.stand && n && n.id !== timer.id) {      // the host speaks: to the end of the song after him; what stood in for the air gave way: to the end of the song that goes on
        if (!n || n.kind === "voice" || !n.title) return;
        timer.id = n.id; timer.stand = n.kind === "standin";
      }
      left = n && n.id === timer.id ? s === null ? 1e9 : n.seconds - s : n && n.kind === "standin" ? 1e9 : 0;      // the air stumbled: the song comes back, or another stands there
    }
    if (left <= 0.12) { stop(); say(t("slept"), true); return; }
    var f = timer.min ? FADE : FADE_END;
    timer.fade = left < f;
    if (timer.fade) audio.volume = Math.max(0, Math.min(1, loud * Math.pow(left / f, 1.6)));
  }
  $("timer").addEventListener("click", function () {
    if (!playing) return say(t("tap"));
    var rows = el("div", "three"), all = [];
    function b(words, on, go_) { var x = el("button", "", words); x.type = "button"; x.setAttribute("aria-pressed", on ? "true" : "false"); x.addEventListener("click", function () { go_(); shut(); }); return x; }
    [15, 30, 60].forEach(function (m) { rows.appendChild(b(t("min", m), timer && timer.min === m, function () { setTimer({ min: m, at: performance.now() + m * 60000 }); say(t("fades", m)); })); });
    all.push(rows, b(t("end"), timer && !timer.min, function () { setTimer({}); }));
    if (timer) all.push(b(t("notimer"), false, function () { setTimer(null); }));
    box(t("timer"), all);
  });

  // ---- a sheet over the page
  function box(title, kids) {
    var d = $("box");
    put("boxh", title);
    $("boxb").textContent = "";
    kids.forEach(function (k) { $("boxb").appendChild(k); });
    if (d.showModal) d.showModal(); else d.setAttribute("open", "");
  }
  function shut() { var d = $("box"); if (d.close) d.close(); else d.removeAttribute("open"); }
  $("boxx").addEventListener("click", shut);
  $("box").addEventListener("click", function (e) { if (e.target === $("box")) shut(); });
  function copy(s) {
    function old() {                                  // a page without https has no clipboard of the new kind
      var a = el("textarea"), d = $("box").open ? $("box") : document.body, ok = false;
      a.value = s; a.className = "lw"; a.setAttribute("readonly", "");
      d.appendChild(a); a.select();
      try { ok = document.execCommand("copy"); } catch (e) { }
      a.remove();
      return ok;
    }
    var done = function (ok) { if (ok) say(t("copied")); return ok; };
    if (navigator.clipboard && window.isSecureContext) return navigator.clipboard.writeText(s).then(function () { return done(true); }, function () { return done(old()); });
    return Promise.resolve(done(old()));
  }
  $("share").addEventListener("click", function () {
    var u = location.origin + "/" + cur, c = chan(), touch = window.matchMedia && matchMedia("(pointer: coarse)").matches;
    if (navigator.share && touch) navigator.share({ title: station.name || (c && c.name) || "", url: u }).catch(function () { });
    else copy(u).then(function (ok) { if (!ok) { var k = el("code", "", u); box(t("share"), [k]); } });
  });
  $("other").addEventListener("click", function () {
    var u = location.origin + "/" + cur + "/live.mp3", b = el("button", "", t("copy")), two = el("div", "two"), k = el("code", "", u);
    k.dir = "ltr";
    b.type = "button";
    b.addEventListener("click", function () { copy(u).then(function (ok) { b.textContent = ok ? t("copied") : t("copy"); if (!ok) getSelection().selectAllChildren(k); }); });
    [".m3u", ".pls"].forEach(function (x) { var a = el("a", "", x); a.href = "/" + cur + "/listen" + x; two.appendChild(a); });
    box(t("player"), [el("p", "", t("how")), k, b, two]);
  });
  // another device, where the browser itself offers one: AirPlay in Safari, Cast in Chrome
  if (window.WebKitPlaybackTargetAvailabilityEvent) {
    audio.addEventListener("webkitplaybacktargetavailabilitychanged", function (e) { $("cast").hidden = e.availability !== "available"; });
    $("cast").addEventListener("click", function () { audio.webkitShowPlaybackTargetPicker(); });
  } else if (audio.remote && audio.remote.watchAvailability) {
    audio.remote.watchAvailability(function (on) { $("cast").hidden = !on; }).catch(function () { });
    $("cast").addEventListener("click", function () { audio.remote.prompt().catch(function () { }); });
  }

  // ---- what sounds, as it changes
  function take(n, soon) {
    if (n.channel !== cur) return;
    var x = n.now;
    if (x && typeof x.frame === "number") mark(x.frame + x.pos / FRAME);
    else if (!x) edge = edge || null;
    line = line.filter(function (l) { return !(x && l.now.id === x.id); });
    if (now && now.now && x && now.now.id !== x.id && playing && !soon) { n.came = performance.now(); line.push(n); return; }      // it is on its way to the ear: shown when it comes there
    line = [];
    now = n;
    face();
  }
  function ask(then) {
    var c = cur;
    if (!c) return;
    fetch("/" + c + "/now.json", { cache: "no-store" }).then(function (r) { return r.json(); }).then(function (n) { take(n, !playing); if (then) then(n); }).catch(function () { });
  }
  // HERESY 3557: who only looks at the page is told as well when the station is no longer there (the one who listens hears it, and broke() speaks): the
  // station is asked twice, five seconds apart, for a line may break and come back by itself; the first sign of life takes the words away
  function gone() {
    if (playing || goneSaid || goneTimer || document.hidden) return;
    var left = 2, look = function () {
      goneTimer = 0;
      if (playing || document.hidden) return;
      fetch("/channels.json", { cache: "no-store" }).then(function (r) { if (!r.ok) throw 0; }).catch(function () {
        if (playing) return;
        if (--left) goneTimer = setTimeout(look, 5000); else { goneSaid = true; say(t("off"), true); }
      });
    };
    goneTimer = setTimeout(look, 1000);
  }
  function alive() { if (goneSaid) { goneSaid = false; if (!playing) say(""); } }
  function listen_() { if (!es) listen(); }
  function listen() {
    if (es) es.close();
    es = null;
    lastSse = Date.now();
    if ((document.hidden && !playing) || !cur) return;
    es = new EventSource("/events?c=" + cur + (word ? "&w=" + encodeURIComponent(word) : ""));
    var got = function (name, f) { es.addEventListener(name, function (e) { lastSse = Date.now(); alive(); try { f(JSON.parse(e.data)); } catch (x) { } }); };
    got("word", function (w) {
      var had = word;
      word = w;
      if (playing && had !== w) open_();               // the server began anew, or Play came before the word: the stream says it, so that hearts are taken
    });
    got("station", function (s) { known_(s); tabs(); dress(); });
    got("now", function (n) { take(n); });
    got("tuned", function (x) { tuned = { t: x.t, f: x.frame }; lv = {}; });
    got("levels", function (x) {
      var k = x.f / 4, i;
      for (i = 0; i < x.v.length; i++) lv[k + i] = x.v.charCodeAt(i) - 48;
      for (i in lv) { if (+i < k - 600) delete lv[i]; else break; }
      mark(x.f + 4 * x.v.length);
    });
    got("listeners", function (n) { if (now) { now.listeners = n; heads(n); } });
    got("hearts", function (h) {
      line.concat(now ? [now] : []).forEach(function (n) {
        if (n.now && n.now.id === h.id) n.now.hearts = h.hearts;
        (n.last || []).forEach(function (r) { if (r.id === h.id) r.hearts = h.hearts; });
      });
      if (now && now.now) put("hearts", now.now.hearts ? String(now.now.hearts) : "");
      past();
    });
    es.onerror = function () { lastSse = Math.min(lastSse, Date.now() - 38000); gone(); };
  }
  document.addEventListener("visibilitychange", function () {
    if (document.hidden) { if (es && playing) return; if (es) es.close(); es = null; } else { ask(); listen(); moving(); }
  });

  // ---- the hands
  function go(id, byHand) {
    cur = id;
    now = null;
    line = []; edge = null; tuned = null; lv = {};
    if (timer && !timer.min) setTimer(null);
    if (playing && (byHand || !audio.getAttribute("src"))) open_();      // in the same tap, or a phone refuses it
    if (byHand) history.replaceState(null, "", "/" + id);
    tabs();
    dress();
    ask();
    listen();
  }
  function toggle() { if (playing) stop(); else play(); }
  function love(id, old) {
    var tell = old ? function (w) { note(id, w); } : say;
    if (given[id]) return tell(t("thanks"));
    if (!playing) return tell(t("tap"));
    if (!word) return tell(t("listen"));
    fetch("/" + cur + "/love", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ w: word, a: id }) }).then(function (r) {
      if (r.ok) { given[id] = 1; tell(t("thanks")); face(); } else tell(t(r.status === 409 ? "gone" : old ? "unheard" : "listen"));
    }).catch(function () { tell(t("back")); });
  }
  window.addEventListener("resize", fit);
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(fit);
  $("play").addEventListener("click", toggle);
  $("heart").addEventListener("click", function () { var n = now && now.now; if (n && n.kind === "song" && n.title) love(n.id); else say(t("nosong")); });
  document.addEventListener("keydown", function (e) {
    if (e.ctrlKey || e.metaKey || e.altKey || e.repeat || $("box").open) return;
    var on = e.target && e.target.closest ? e.target.closest("button,a,summary,textarea,input:not([type=range])") : null;
    if (e.key === " " && !on) { e.preventDefault(); toggle(); }
    if (e.code === "KeyM") mute();
  });
  if ("mediaSession" in navigator) {
    var step = function (d) {
      var on = channels.filter(function (c) { return c.on || c.id === cur; }), i = on.map(function (c) { return c.id; }).indexOf(cur);
      if (on.length > 1) go(on[(i + d + on.length) % on.length].id, true);
    };
    [["play", play], ["pause", stop], ["stop", stop], ["nexttrack", function () { step(1); }], ["previoustrack", function () { step(-1); }]].forEach(function (a) {
      try { navigator.mediaSession.setActionHandler(a[0], a[1]); } catch (e) { }
    });
  }

  // ---- the beginning
  function known_(s) { station = s.station || {}; channels = s.channels || []; }
  function tongue() {
    var want = (navigator.languages && navigator.languages.length ? navigator.languages : [navigator.language || "en"]), i, k;
    for (i = 0; i < want.length; i++) { k = String(want[i]).toLowerCase().split("-")[0]; if (k === "iw") k = "he"; if (W[k]) { loc = String(want[i]); return k; } }
    return "en";
  }
  function begin() {
    Promise.all([fetch("/words.json").then(function (r) { return r.json(); }), fetch("/channels.json", { cache: "no-store" }).then(function (r) { return r.json(); }),
      fetch("/styles.json").then(function (r) { return r.json(); }).catch(function () { return {}; })]).then(function (a) {
      W = a[0];
      STY = a[2].words || {};
      lang = tongue();
      document.documentElement.lang = lang;
      document.documentElement.dir = lang === "he" ? "rtl" : "ltr";
      known_(a[1]);
      if (!channels.length) { say(t("off"), true); return setTimeout(begin, 10000); }
      say("");
      var p = location.pathname.slice(1);
      go((channels.filter(function (c) { return c.id === p; })[0] || channels.filter(function (c) { return c.on; })[0] || channels[0]).id, false);
    }).catch(function () {
      var title = $("title").textContent;
      if (!W.en && title && drawn === null) { scene($("nocover"), title); scene($("noglow"), title); }      // our words do not come: a picture meanwhile, the sound and the names are there
      setTimeout(begin, 4000);
    });
  }
  begin();
})();
