// HERESY 3519 · the Radio's public page. No accounts, no cookies, nothing written on the listener's machine, no request to any other site.
// The rules of a phone (radio/DESIGN.md §9.4): a broken or a standing stream is opened anew at a fresh address after 0.5, 1, 2, 4… 30 s; Pause drops the
// source and Play opens it anew; a page back in sight asks at once what sounds; another channel is one tap, its source set in the tap's own handler.
(function () {
  "use strict";
  var $ = function (id) { return document.getElementById(id); };
  var W = {}, lang = "en", station = {}, channels = [], cur = null, now = null, word = "", es = null, audio = new Audio();
  var playing = false, tries = 0, again = 0, lastTime = 0, lastMove = 0, given = {}, sayTimer = 0, nowTimer = 0, lastSse = 0, drawn = null;
  audio.preload = "none";

  function t(k, v) {
    var s = (W[lang] && W[lang][k]) || (W.en && W.en[k]) || "";
    return v === undefined ? s : s.replace("{0}", v);
  }
  function say(words, keep) {
    clearTimeout(sayTimer);
    $("say").textContent = words || "";
    if (words && !keep) sayTimer = setTimeout(function () { $("say").textContent = ""; }, 6000);
  }
  function put(id, s) { var e = $(id); if (e.textContent !== s) e.textContent = s; }

  // ---- what stands on the page
  function tabs() {
    var n = $("tabs");
    n.hidden = channels.length < 2;
    n.textContent = "";
    channels.forEach(function (c) {
      var b = document.createElement("button");
      b.type = "button";
      b.setAttribute("role", "tab");
      b.setAttribute("aria-selected", c.id === cur ? "true" : "false");
      b.dataset.colour = known(c.colour);
      if (c.colour.charAt(0) === "#") b.style.setProperty("--c", c.colour);
      if (!c.on) b.dataset.off = "1";
      b.textContent = c.name;
      b.addEventListener("click", function () { if (c.id !== cur) go(c.id, true); });
      n.appendChild(b);
    });
  }
  function known(c) { return c.charAt(0) === "#" ? "own" : c; }
  function chan() { return channels.filter(function (c) { return c.id === cur; })[0] || null; }
  function dress() {
    var c = chan(), d = document.documentElement, s = station;
    d.dataset.theme = s.theme === "day" ? "day" : "night";
    if (c) {
      d.dataset.colour = known(c.colour);
      if (c.colour.charAt(0) === "#") d.style.setProperty("--c", c.colour); else d.style.removeProperty("--c");
      $("m3u").href = "/" + c.id + "/listen.m3u";
    }
    put("station", s.name || "");
    document.querySelector("#past h3").textContent = t("last");
    document.querySelector("#wordsbox summary").textContent = t("words");
    put("m3u", t("player"));
    document.querySelector("#about summary").textContent = t("about");
    if (c) { $("pls").href = "/" + c.id + "/listen.pls"; put("address", location.origin + "/" + c.id + "/live.mp3"); }
    put("ai", s.ai_line === false ? "" : t("ai"));
    put("privacy", t("privacy"));
    put("fish", c && c.fish ? t("fish") : "");                // its makers are named only where the Narrator's voice is on the air
    put("hours", s.schedule || "");
    var r = $("reach"), mail = s.contact && s.contact.indexOf("https://") !== 0;
    r.parentNode.hidden = !s.contact;
    if (s.contact) { r.href = (mail ? "mailto:" : "") + s.contact; r.textContent = mail ? s.contact : s.contact.replace(/^https:\/\/|\/$/g, ""); }
    put("reachw", t("contact") + ": ");
    var g = $("give"), don = s.donate;
    g.hidden = !(don && /^https:\/\//.test(don.url));
    if (!g.hidden) { g.href = don.url; g.textContent = don.words || t("give"); }
    $("heart").hidden = s.hearts === false;
    $("heart").setAttribute("aria-label", t("heart"));
    $("tabs").setAttribute("aria-label", t("channels"));
    face();
  }
  function face() {
    var c = chan(), n = now && now.now, title = (n && n.title) || (c ? c.name : station.name || "");
    put("title", title);
    put("line", c ? (n && n.title && channels.length < 2 ? c.name : c.line || (n && n.title && c.name !== station.name ? c.name : "")) : "");
    put("listeners", now ? String(now.listeners) : "");
    $("count").setAttribute("aria-label", t("listeners", now ? now.listeners : 0));
    put("hearts", n && n.hearts ? String(n.hearts) : "");
    $("heart").classList.toggle("given", !!(n && given[n.id]));
    var full = (n && n.model) || "";                           // to a stranger the family's name says enough; the file's whole name stands under «About this station»
    put("credit", station.credit === false ? "" : t("credit", /FTW/.test(full) ? "YuE2 FTW" : "YuE2"));
    put("model", station.credit === false || !full ? "" : t("model", full));
    var src = (n && n.cover) || "", img = $("cover");
    if (img.dataset.src !== src) {
      img.dataset.src = src;
      if (src) { img.onload = function () { img.hidden = false; $("nocover").setAttribute("hidden", ""); }; img.onerror = bare; img.src = src; } else bare();
    }
    if (drawn !== title) { drawn = title; $("nocover").innerHTML = window.RadioScenes ? window.RadioScenes.svg(title) : ""; }      // no cover: a picture drawn from the song's name
    var w = $("wordsbox");
    w.hidden = !(n && n.words);
    put("words", (n && n.words) || "");
    var ul = $("last"), last = (now && now.last) || [];
    ul.textContent = "";
    last.forEach(function (r) {
      var li = document.createElement("li"), at = document.createElement("span");
      li.textContent = r.title;
      at.textContent = new Date(r.at * 1000).toLocaleTimeString(lang, { hour: "2-digit", minute: "2-digit" });
      li.appendChild(at);
      ul.appendChild(li);
    });
    $("past").hidden = !last.length;
    document.title = (playing ? "▶ " : "") + title + (station.name && station.name !== title ? " · " + station.name : "");
    $("play").setAttribute("aria-label", playing ? t("stop") : t("play"));
    $("play").title = playing ? t("stop") : t("play");
    document.body.classList.toggle("on", playing);
    if ("mediaSession" in navigator && window.MediaMetadata) {
      navigator.mediaSession.metadata = new MediaMetadata({ title: title, artist: c ? c.name : "", album: station.name || "",
        artwork: src ? [{ src: src, sizes: "600x600", type: "image/jpeg" }] : [] });
    }
  }
  function bare() { $("cover").hidden = true; $("nocover").removeAttribute("hidden"); }

  // ---- the sound
  function open_() {
    clearTimeout(again);
    lastMove = Date.now();
    lastTime = 0;
    document.body.classList.add("wait");
    audio.src = "/" + cur + "/live.mp3?w=" + encodeURIComponent(word) + "&t=" + Date.now().toString(36) + Math.random().toString(36).slice(2, 6);
    var p = audio.play();
    if (p && p.catch) p.catch(function (e) { if (e && e.name === "NotAllowedError") { stop(); say(t("tap"), true); } });
  }
  function play() { playing = true; tries = 0; open_(); face(); }
  function stop() {
    playing = false;
    clearTimeout(again);
    audio.removeAttribute("src");
    audio.load();
    document.body.classList.remove("wait");
    say("");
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
  audio.addEventListener("playing", function () { document.body.classList.remove("wait"); say(""); lastMove = Date.now(); });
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

  // ---- what sounds, as it changes
  function lag() {                                    // how much sound lies between the tower and the ear: the title waits so long
    try { var b = audio.buffered; return playing && b.length ? Math.min(20, Math.max(0, b.end(b.length - 1) - audio.currentTime)) : 0; } catch (e) { return 0; }
  }
  function take(n, soon) {
    if (n.channel !== cur) return;
    clearTimeout(nowTimer);
    var other = now && now.now && n.now && now.now.id !== n.now.id;
    if (other && !soon) nowTimer = setTimeout(function () { now = n; face(); }, lag() * 1000);
    else { now = n; face(); }
  }
  function ask(then) {
    var c = cur;
    fetch("/" + c + "/now.json", { cache: "no-store" }).then(function (r) { return r.json(); }).then(function (n) { take(n, !playing); if (then) then(n); }).catch(function () { });
  }
  function listen() {
    if (es) es.close();
    es = null;
    lastSse = Date.now();
    if (document.hidden || !cur) return;
    es = new EventSource("/events?c=" + cur + (word ? "&w=" + encodeURIComponent(word) : ""));
    var got = function (name, f) { es.addEventListener(name, function (e) { lastSse = Date.now(); try { f(JSON.parse(e.data)); } catch (x) { } }); };
    got("word", function (w) {
      var was = word;
      word = w;
      if (playing && was !== w) open_();               // the server began anew, or Play came before the word: the stream says it, so that hearts are taken
    });
    got("station", function (s) { known_(s); tabs(); dress(); });
    got("now", function (n) { take(n); });
    got("listeners", function (n) { if (now) { now.listeners = n; put("listeners", String(n)); } });
    got("hearts", function (h) { if (now && now.now && now.now.id === h.id) { now.now.hearts = h.hearts; put("hearts", h.hearts ? String(h.hearts) : ""); } });
    es.onerror = function () { lastSse = Math.min(lastSse, Date.now() - 38000); };
  }
  document.addEventListener("visibilitychange", function () {
    if (document.hidden) { if (es && playing) return; if (es) es.close(); es = null; } else { ask(); listen(); }
  });

  // ---- the hands
  function go(id, byHand) {
    cur = id;
    now = null;
    if (playing) open_();                              // in the same tap, or a phone refuses it
    if (byHand) history.replaceState(null, "", "/" + id);
    tabs();
    dress();
    ask();
    listen();
  }
  $("play").addEventListener("click", function () { if (playing) stop(); else play(); });
  $("heart").addEventListener("click", function () {
    var n = now && now.now;
    if (!n || n.kind !== "song" || !n.title) return;
    if (given[n.id]) return say(t("thanks"));
    if (!playing) return say(t("tap"));
    if (!word) return say(t("listen"));
    fetch("/" + cur + "/love", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ w: word, a: n.id }) }).then(function (r) {
      if (r.ok) { given[n.id] = 1; say(t("thanks")); face(); } else say(t(r.status === 409 ? "gone" : "listen"));
    }).catch(function () { say(t("back")); });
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
    var want = (navigator.languages && navigator.languages.length ? navigator.languages : [navigator.language || "en"]);
    for (var i = 0; i < want.length; i++) { var k = String(want[i]).toLowerCase().split("-")[0]; if (k === "iw") k = "he"; if (W[k]) return k; }
    return "en";
  }
  function begin() {
    Promise.all([fetch("/words.json").then(function (r) { return r.json(); }), fetch("/channels.json", { cache: "no-store" }).then(function (r) { return r.json(); })]).then(function (a) {
      W = a[0];
      lang = tongue();
      document.documentElement.lang = lang;
      document.documentElement.dir = lang === "he" ? "rtl" : "ltr";
      known_(a[1]);
      if (!channels.length) { say(t("off"), true); return setTimeout(begin, 10000); }
      say("");
      var p = location.pathname.slice(1);
      go((channels.filter(function (c) { return c.id === p; })[0] || channels.filter(function (c) { return c.on; })[0] || channels[0]).id, false);
    }).catch(function () { setTimeout(begin, 4000); });
  }
  begin();
})();
