// HERESY 3519, 3565 · the Radio's public page. No accounts, no cookies; on the listener's machine only his volume is kept. No request to any other site, unless the
// owner has set a counter of visits (HERESY 3583): the tower writes its tag then, the page's foot says so, and count() below tells it a few bare words.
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
  // HERESY 3590: a letter and its mark written apart become the one letter the face has drawn (e and an acute, é), where there is such a letter; Hebrew is left as it is written
  function whole(s) { return String(s || "").replace(/[A-Za-z\u00C0-\u052F][\u0300-\u036F]+/g, function (x) { return x.normalize ? x.normalize("NFC") : x; }); }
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

  // ---- HERESY 3583: the owner's counter of visits, when the tower has written one (<script id="counter" async>). It hears a word (radio-play…) and the channel's own
  // name in the address, nothing of the listener; what is said before it has come waits for it. Cloudflare's takes no words and counts views alone: twenty wait, the rest go. Without one, or with one that is blocked or dead, nothing happens
  var counter = $("counter"), waits = [];
  function count(what, c) {
    if (!counter) return;
    var u = window.umami, p = window.plausible, g = window.goatcounter, f = window.fathom, n = "radio-" + what, d = c ? { c: c } : undefined, r;
    try {
      if (u && u.track) r = u.track(n, d);
      else if (typeof p === "function") p(n, d && { props: d });
      else if (g && g.count) g.count({ path: n, title: n, event: true });
      else if (f && f.trackEvent) f.trackEvent(n);
      else if (waits.length < 20) waits.push([what, c]);
      if (r && r.catch) r.catch(function () { });
    } catch (e) { /* a counter's trouble is its own */ }
  }
  function viewed(title) {                            // another channel, another address without a load: Umami and Cloudflare see it by themselves, and a word of ours would count it twice
    if (!counter) return;
    try {
      if (window.umami) return;
      if (typeof window.plausible === "function") window.plausible("pageview");
      else if (window.goatcounter && window.goatcounter.count) window.goatcounter.count({ title: title });
      else if (window.fathom && window.fathom.trackPageview) window.fathom.trackPageview();
    } catch (e) { /* the same */ }
  }
  if (counter) counter.addEventListener("load", function () { var w = waits; waits = []; w.forEach(function (x) { count(x[0], x[1]); }); });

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
    document.querySelector("#up h3 span").textContent = t("upcoming");
    document.querySelector("#up h3 small").textContent = t("maychange");
    document.querySelector("#wordsbox summary").textContent = t("words");
    document.querySelector("#stylebox summary").textContent = t("style");
    document.querySelector("#tech summary").textContent = t("about");
    put("ai", s.ai_line === false ? "" : t("ai"));
    put("privacy", t("privacy"));
    if ($("counted") && t("counted")) put("counted", t("counted", FSI + $("counted").dataset.h + PDI));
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
    put("craft", station.credit === false || !full || n.kind === "voice" ? "" : [full, made.decoder, made.solver, made.steps ? t("steps", made.steps) : ""].filter(Boolean).map(function (x) { return String(x).replace(/ /g, "\u00a0"); }).join(" · "));      // 30.12.2026: on a phone «шаги:» stood on one line and its number on the next
    var src = (n && n.cover) || "", img = $("cover");
    if (img.dataset.src !== src) {
      img.dataset.src = src;
      if (src) { img.onload = function () { bare(false); tint(); }; img.onerror = function () { bare(true); }; img.src = src; } else bare(true);
    }
    if (drawn !== title + (n && n.scene)) {                    // no cover: a scene the tower chose by the song's mood, never the one before it
      drawn = title + (n && n.scene);
      scene($("nocover"), title, n && n.title ? n.scene : undefined);
      scene($("noglow"), title, n && n.title ? n.scene : undefined);
    }
    words();
    style_();
    upnext();
    past();
    tint();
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
  function opened(e, has) {                           // a sheet of the song's: open by itself where there is room for it, else as he left it
    if (has && e.hidden && !e.dataset.met) { e.dataset.met = "1"; e.open = !!(window.matchMedia && matchMedia("(min-width: 860px)").matches); }
    e.hidden = !has;
    $("sheets").hidden = $("wordsbox").hidden && $("stylebox").hidden;
  }
  function words() {
    var n = now && now.now, w = $("wordsbox"), has = !!(n && n.words);
    opened(w, has);
    put("words", whole(n && n.words));
    aim($("words"));
  }
  // HERESY 3586: the style the song was sung from, where the owner shows it: only that there is one comes with the song, the line itself is asked for when the sheet is open
  var styles = {}, styleOf = "";
  function style_() {
    var n = now && now.now, b = $("stylebox"), p = $("styleline"), id = n && n.styled ? n.id : "", s, rows;
    opened(b, !!id);
    if (!id) { styles = {}; styleOf = ""; p.textContent = ""; return; }
    if (!b.open || styleOf === id) return;
    s = styles[id];
    if (s === undefined) {
      styles[id] = p.textContent = "";
      return fetch("/" + cur + "/style/" + id).then(function (r) { if (!r.ok) throw 0; return r.json(); }).then(function (j) { if (id in styles) { styles[id] = whole(j.style); style_(); } }).catch(function () { delete styles[id]; });
    }
    if (!s) return;
    styleOf = id;
    p.textContent = "";
    rows = s.split(/[,;\n]+/).map(function (x) { return x.trim(); }).filter(Boolean);
    var chips = rows.length > 1 && rows.length < 31 && rows.every(function (x) { return x.length < 41 && !/[.!?]\s/.test(x); });      // a list of words stands as chips, a told style as it was told
    p.classList.toggle("chips", chips);
    if (chips) rows.forEach(function (x) { p.appendChild(el("span", "", x)); }); else p.textContent = s;
    p.dir = way(s);
  }
  $("stylebox").addEventListener("toggle", function () { style_(); });

  // ---- the last songs: a cover, a heart still for some minutes, the words where the owner shows them
  var HEART = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 20.5C5 15.4 2.6 12 2.6 8.6 2.6 5.8 4.7 4 7 4c2 0 3.8 1.1 5 3 1.2-1.9 3-3 5-3 2.300 0 4.400 1.800 4.400 4.600 0 3.400-2.400 6.800-9.400 11.900z"/></svg>';
  var PAGE = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 6h14M5 10.500h14M5 15h9M5 19.500h6"/></svg>';
  var open = {}, sung = {}, notes = {}, pastSig = "";
  function past() {
    var rows = (now && now.last) || [], ul = $("last"), t0 = Date.now(), sig;
    rows.forEach(function (r) { if (r.love && !r.till) r.till = t0 + r.love * 1000; });
    sig = JSON.stringify([lang, rows.map(function (r) { return [r.id, r.title, r.hearts, given[r.id], open[r.id], r.words, sung[r.id] && 1, r.till > t0, sung_s[r.id] >= late(), notes[r.id]]; }), station.hearts, $("sheets").hidden, $("up").hidden]);
    if (sig === pastSig) return;
    pastSig = sig;
    $("past").hidden = !rows.length;
    $("low").classList.toggle("alone", ($("sheets").hidden && $("up").hidden) || !rows.length);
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
  // ---- HERESY 3590: what comes next, by the ear: a song that has left the tower and has not come to the ear yet stands here still. No hour, no button; what is dropped from
  // the line folds away, what is new unfolds, and all else stays where it is
  var nexts = [], UP = 3;
  function upnext() {
    var ul = $("nextup"), here = now && now.now ? now.now.id : "", seen = {}, rows = [], old = {}, first = !ul.children.length, at = null;
    line.forEach(function (n) { var x = n.now; if (x && x.kind === "song" && x.title) rows.push({ id: x.id, title: x.title, style: x.style, scene: x.scene, cover: x.cover, sure: true }); });
    rows = rows.concat(nexts).filter(function (r) { if (!r.title || r.id === here || seen[r.id]) return false; return (seen[r.id] = true); }).slice(0, UP);
    if (!now || !now.now || now.standin) rows = [];
    [].forEach.call(ul.children, function (li) { if (!li.dataset.gone) old[li.dataset.id] = li; });
    rows.forEach(function (r, i) {
      var li = old[r.id], sig = JSON.stringify([lang, r.title, r.style, r.cover, r.scene]), row, th, what, img;
      delete old[r.id];
      if (!li) { li = el("li"); li.dataset.id = r.id; li.appendChild(el("div", "row")); }
      if (li.dataset.sig !== sig) {
        li.dataset.sig = sig;
        row = li.firstChild; row.textContent = "";
        th = el("div", "th"); what = el("div");
        if (r.cover) { img = el("img"); img.alt = ""; img.src = r.cover; img.onerror = function () { th.textContent = ""; scene(th, r.title, r.scene); }; th.appendChild(img); } else scene(th, r.title, r.scene);
        what.appendChild(aim(el("b", "", r.title)));
        if (kinds(r.style)) what.appendChild(el("small", "", kinds(r.style)));
        [th, what, el("i")].forEach(function (x) { row.appendChild(x); });
      }
      li.classList.toggle("sure", !!r.sure);
      var w = li.firstChild.lastChild, s = t(i ? "then" : "next");
      if (w.textContent !== s) w.textContent = s;
      if (at ? at.nextElementSibling !== li : ul.firstElementChild !== li) { var fresh = !li.parentNode; ul.insertBefore(li, at ? at.nextElementSibling : ul.firstElementChild); if (fresh && !first) fold(li, true); }
      at = li;
    });
    Object.keys(old).forEach(function (k) { fold(old[k], false); });
    if (rows.length) $("up").hidden = false; else if (!ul.children.length) $("up").hidden = true;
  }
  function fold(li, open) {                          // a row's height goes to nothing, or grows from it; where the browser cannot, or less movement is asked for, at once
    var end = function () { if (open) return; li.remove(); if (!$("nextup").children.length) { $("up").hidden = true; past(); } }, a;
    if (!open) li.dataset.gone = "1";
    if (still.matches || !li.animate || document.hidden || !li.offsetHeight) return end();
    var low = { height: "0px", paddingTop: "0px", paddingBottom: "0px", opacity: 0 }, full = { height: li.offsetHeight + "px", paddingTop: "6px", paddingBottom: "6px", opacity: 1 };
    a = li.animate(open ? [low, full] : [full, low], { duration: 380, easing: "ease-in-out" });
    a.onfinish = a.oncancel = end;
  }
  function note(id, words) {                         // said where he touched: on a phone the page's own line is out of sight there
    notes[id] = words;
    past();
    setTimeout(function () { if (notes[id] === words) { delete notes[id]; past(); } }, 6000);
  }
  function lyrics(id) {
    if (sung[id]) return;
    fetch("/" + cur + "/words/" + id).then(function (r) { if (!r.ok) throw 0; return r.json(); }).then(function (j) { sung[id] = whole(j.words); past(); }).catch(function () { open[id] = false; past(); });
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
    wave(false);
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
  function lift(v) { return Math.max(0, Math.min(1, (v - Math.max(low_, top_ - 16)) / Math.max(6, Math.min(16, top_ - low_)))); }      // a level among those of the last minutes, 0 to 1
  function sway() {
    raf = 0;
    if (!playing || document.hidden || still.matches) { $("halo").style.opacity = 0; wave(true); return; }
    var f = ear(), v = f === null ? undefined : lv[Math.floor(f / 4)], x = 0;
    if (v !== undefined) {
      top_ = Math.max(v, top_ - 0.004); low_ = Math.min(v, low_ + 0.004);
      x = lift(v);
    }
    was += (x - was) * (x > was ? 0.35 : 0.09);
    $("halo").style.transform = "scale(" + (1 + 0.24 * was).toFixed(3) + ")";
    $("halo").style.opacity = (0.34 * was).toFixed(3);
    if (performance.now() - drew > 62) { drew = performance.now(); breathe(f); }      // fifteen times a second: the eye asks no more of it, and a phone's battery thanks
    raf = requestAnimationFrame(sway);
  }

  // ---- HERESY 3586: the song's shape, whole: what was heard is lit in the colour of its picture, and where the ear is it breathes with the sound. Who has no shape (the host,
  // a jingle, a song nobody measured) has a still row of points, and while it is heard the last seconds of its sound go out from the middle. Two looks at the clock at
  // most a frame, and only the few bars about the ear are drawn anew: the sound has the processor first
  var cv = $("wave"), cx = cv.getContext ? cv.getContext("2d") : null, shapes = {}, drew = 0, hue = "", hueOf = "", ink = "", box_ = [0, 0, 1], bars = [], barsOf = "", at_ = -1, rose = 1, roseAt = 0;
  var BAR = 2.5, STEP = 4;
  function measure() {
    var w = cv.clientWidth, h = cv.clientHeight, k = Math.min(3, (window.devicePixelRatio || 1) * (w ? cv.getBoundingClientRect().width / w : 1));
    if (w === box_[0] && h === box_[1] && k === box_[2]) return;
    box_ = [w, h, k];
    cv.width = Math.round(w * k); cv.height = Math.round(h * k);
    barsOf = "";
  }
  function heights(s, n) {                            // n bars out of the shape's letters, the loudest of each piece; the quiet and the loud drawn further apart than they are
    var out = [], i, j, m;
    for (i = 0; i < n; i++) { m = 0; for (j = Math.floor(i * s.length / n); j < Math.max(Math.floor(i * s.length / n) + 1, Math.floor((i + 1) * s.length / n)); j++) m = Math.max(m, parseInt(s.charAt(j), 36) / 35); out.push(Math.pow(m, 1.5)); }
    return out;
  }
  function bar(i, v, colour, a) {
    var h = Math.max(BAR, Math.min(1, v) * box_[1]), x = i * STEP + (box_[0] - bars.length * STEP + STEP - BAR) / 2, y = (box_[1] - h) / 2;
    if (a <= 0) return;
    cx.globalAlpha = a; cx.fillStyle = colour;
    if (cx.roundRect) { cx.beginPath(); cx.roundRect(x, y, BAR, h, BAR / 2); cx.fill(); } else cx.fillRect(x, y, BAR, h);
  }
  function piece(from, to, x, breath) {               // the bars from..to, the ear at x (in bars); breath: how loud it is there now
    var i, d, v, lit = playing ? 1 : 0.6, left = (box_[0] - bars.length * STEP) / 2;
    from = Math.max(0, from); to = Math.min(bars.length, to);
    cx.setTransform(box_[2], 0, 0, box_[2], 0, 0);
    cx.clearRect(from * STEP + left, 0, (to - from) * STEP, box_[1]);
    for (i = from; i < to; i++) {
      d = i + 0.5 - x;
      v = bars[i] * 0.86 * rose + (breath ? breath * (0.1 + 0.3 * bars[i]) * Math.exp(-d * d / 7) : 0);
      if (i < x - 1) bar(i, v, hue, lit);
      else { bar(i, v, ink, 0.26); if (i < x) bar(i, v, hue, lit * Math.min(1, x - i)); }
    }
  }
  function wave(all) {                                // four times a second, and at every change
    if (!cx || document.hidden) return;
    if (!hueOf) return tint();
    measure();
    var n = now && now.now, id = n && n.id !== "-" ? n.id : "", s = shapes[id] || "", s_ = gone_(), count_ = Math.max(1, Math.floor((box_[0] + STEP - BAR) / STEP)), sig = id + "|" + s.length + "|" + count_, x, i;
    document.body.classList.toggle("waved", !!s && s_ !== null);
    if (sig !== barsOf) {
      if (s && playing && !still.matches && barsOf) { rose = 0; roseAt = performance.now(); } else rose = 1;
      barsOf = sig; all = true;
      bars = s ? heights(s, count_) : [];
      if (!s) for (i = 0; i < count_; i++) bars.push(0);
    }
    x = s && s_ !== null ? s_ / n.seconds * count_ : 0;
    if (raf && !all) return;                          // it breathes: the movement draws it
    if (!raf) rose = 1;
    if (!all && Math.abs(x - at_) < 0.12) return;
    piece(0, count_, x, 0);
    at_ = x;
  }
  function breathe(f) {
    if (!cx || !bars.length || !barsOf) return;
    var n = now && now.now, c = bars.length, s = n && shapes[n.id], x, i, d, k, a, b, v, half = c / 2;
    if (s) {
      if (f === null || typeof n.frame !== "number") return;
      x = Math.max(0, Math.min(c, (f - n.frame) * FRAME / n.seconds * c));
      if (rose < 1) { k = Math.min(1, (performance.now() - roseAt) / 500); rose = 1 - Math.pow(1 - k, 3); piece(0, c, x, was); }
      else if (Math.abs(x - at_) > 6) piece(0, c, x, was);
      else piece(Math.floor(Math.min(x, at_)) - 7, Math.ceil(Math.max(x, at_)) + 8, x, was);
      at_ = x;
      return;
    }
    cx.setTransform(box_[2], 0, 0, box_[2], 0, 0);
    cx.clearRect(0, 0, box_[0], box_[1]);
    for (i = 0; i < c; i++) {
      d = Math.abs(i + 0.5 - half); k = 1 - d / half; v = 0;
      if (f !== null) { a = f / 4 - d * 0.7; b = Math.floor(a); a -= b; if (lv[b] !== undefined) v = lift(lv[b]) * (1 - a) + lift(lv[b + 1] === undefined ? lv[b] : lv[b + 1]) * a; }
      bar(i, 0.8 * v * v * Math.pow(k, 0.7), v > 0.05 ? hue : ink, 0.26 + 0.6 * v * k);
    }
  }
  // its colour: the liveliest one of the picture that stands there, as light or as dark as this ground asks for; a grey picture leaves the channel's own
  function rgb(s) { var m = /^#([0-9a-f]{6})$/i.exec(s.trim()), v = m && parseInt(m[1], 16); return m ? [v >> 16, v >> 8 & 255, v & 255] : null; }
  function shine(c) { var v = c.map(function (x) { x /= 255; return x <= 0.04045 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4); }); return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]; }
  function lively(rows) {
    var bins = [], best = null, all = 0;
    rows.forEach(function (c) {
      var hi = Math.max(c[0], c[1], c[2]), lo = Math.min(c[0], c[1], c[2]), d = hi - lo, h, k;
      all += 1;
      if (d < 36) return;
      h = hi === c[0] ? (c[1] - c[2]) / d + 6 : hi === c[1] ? (c[2] - c[0]) / d + 2 : (c[0] - c[1]) / d + 4;
      k = Math.floor(h * 2) % 12;
      var b = bins[k] = bins[k] || [0, 0, 0, 0];
      d = d * d; b[0] += c[0] * d; b[1] += c[1] * d; b[2] += c[2] * d; b[3] += d;
      if (!best || b[3] > best[3]) best = b;
    });
    return best && best[3] / all > 160 ? [best[0] / best[3], best[1] / best[3], best[2] / best[3]] : null;
  }
  function tint() {
    if (!cx) return;
    var img = $("cover"), own = getComputedStyle(document.documentElement), day = document.documentElement.dataset.theme === "day", sig = [img.hidden ? drawn : img.src, day, own.getPropertyValue("--c")].join("|"), rows = [], c = null, g, i, d;
    if (sig === hueOf || !img.hidden && !img.complete) return;      // it is on its way: asked again when it has come
    hueOf = sig;
    try {
      if (img.hidden) rows = ($("nocover").innerHTML.match(/#[0-9a-f]{6}\b/gi) || []).map(rgb);
      else {
        g = document.createElement("canvas"); g.width = g.height = 24;
        g = g.getContext("2d"); g.drawImage(img, 0, 0, 24, 24); d = g.getImageData(0, 0, 24, 24).data;
        for (i = 0; i < d.length; i += 4) rows.push([d[i], d[i + 1], d[i + 2]]);
      }
      c = lively(rows);
    } catch (e) { /* a picture that will not be read: the channel's colour */ }
    ink = own.getPropertyValue("--ink").trim() || "#888"; hue = own.getPropertyValue("--c").trim() || ink;
    if (c) {
      var ground = shine(rgb(own.getPropertyValue("--ground")) || (day ? [251, 250, 247] : [30, 30, 30])), far_ = function () { var a = shine(c); return (Math.max(a, ground) + 0.05) / (Math.min(a, ground) + 0.05); };
      for (i = 0; i < 24 && far_() < (day ? 4.5 : 6); i++) c = c.map(function (x) { return day ? x * 0.92 : x + (255 - x) * 0.09; });
      hue = "rgb(" + c.map(Math.round).join(",") + ")";
    }
    wave(true);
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
  function play() { if (!playing) count("play", cur || document.body.dataset.c); playing = true; tries = 0; open_(); face(); moving(); listen_(); }
  function stop() {
    if (playing) count("stop", cur);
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
  $("credit").addEventListener("click", function () { count("open-studio"); });
  $("give").addEventListener("click", function () { count("gift"); });
  $("share").addEventListener("click", function () {
    count("share", cur);
    var u = location.origin + "/" + cur, c = chan(), touch = window.matchMedia && matchMedia("(pointer: coarse)").matches;
    if (navigator.share && touch) navigator.share({ title: station.name || (c && c.name) || "", url: u }).catch(function () { });
    else copy(u).then(function (ok) { if (!ok) { var k = el("code", "", u); box(t("share"), [k]); } });
  });
  $("other").addEventListener("click", function () {
    count("player", cur);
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
    if (n.upcoming) nexts = n.upcoming;
    if (x && /^[0-9a-z]{160,240}$/.test(x.wave || "")) {      // kept beyond its song: who has just begun to listen hears the end of the one before
      shapes[x.id] = x.wave;
      Object.keys(shapes).slice(0, -12).forEach(function (k) { delete shapes[k]; });
    }
    if (x && typeof x.frame === "number") mark(x.frame + x.pos / FRAME);
    else if (!x) edge = edge || null;
    line = line.filter(function (l) { return !(x && l.now.id === x.id); });
    if (now && now.now && x && now.now.id !== x.id && playing && !soon) { n.came = performance.now(); line.push(n); upnext(); return; }      // it is on its way to the ear: shown when it comes there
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
    got("upcoming", function (x) { nexts = x || []; if (W.en) { upnext(); past(); } });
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
    line = []; edge = null; tuned = null; lv = {}; nexts = [];
    if (timer && !timer.min) setTimer(null);
    if (playing && (byHand || !audio.getAttribute("src"))) open_();      // in the same tap, or a phone refuses it
    if (byHand) { history.replaceState(null, "", "/" + id); viewed((chan() || {}).name); count("channel", id); }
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
      if (r.ok) { count("heart", cur); given[id] = 1; tell(t("thanks")); face(); } else tell(t(r.status === 409 ? "gone" : old ? "unheard" : "listen"));
    }).catch(function () { tell(t("back")); });
  }
  window.addEventListener("resize", function () { fit(); wave(true); });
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
