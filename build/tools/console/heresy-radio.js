// HERESY 3519 · the Broadcaster: the radio's room, in a window and at an address of its own (lab/radio_room.py; heresy: radio/DESIGN.md §1).
// The page shows what the station says of itself and passes on what the hand says. No queue, no job and no clock of the station lives here: closed, asleep or
// broken, it changes nothing on the air. The state comes whole over one line of server-sent events, the needles with it; every order is a POST.
// Words from outside (titles, a server's answer) go into the page as text alone. The words of the page: heresy-radio-i18n.js, by their English.
(function () {
  "use strict";
  var $ = function (id) { return document.getElementById(id); }, Q = new URLSearchParams(location.search), SCOPE = Q.get("scope") || "";
  var S = { st: null, c: "", plan: null, tab: "station", open: {}, off: 0, lost: false, songs: null, lists: null, chain: null, play: false, sig: {}, make: false, liked: {}, draft: null, room: null, install: null };
  function keep(k, v) { try { if (v === null) localStorage.removeItem(k); else localStorage.setItem(k, v); } catch (e) { /* private */ } }
  function kept(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }

  // ------------------------------------------------------------------ words
  var LANGS = window.RadioWords.langs, lang = (function () {
    var want = [Q.get("lang"), kept("radio.lang")].concat(navigator.languages || [navigator.language || "en"]);
    for (var i = 0; i < want.length; i++) { var k = String(want[i] || "").toLowerCase().split("-")[0]; if (k === "iw") k = "he"; if (LANGS[k]) return k; }
    return "en";
  })();
  var CAT = {}, PAT = [], RULES = null, FSI = String.fromCharCode(0x2068), PDI = String.fromCharCode(0x2069);      // a name of Latin letters inside our sentence keeps to itself
  function speak(l) {
    lang = l;
    CAT = window.RadioWords.table(l);
    PAT = Object.keys(CAT).filter(function (k) { return k.indexOf("{0}") >= 0; }).map(function (k) {
      return { k: k, re: new RegExp("^" + k.split("¦")[0].replace(/[.*+?^${}()|[\]\\]/g, "\\$&").replace(/\\\{\d\\\}/g, "([\\s\\S]+?)") + "$") };
    }).sort(function (a, b) { return b.k.length - a.k.length; });
    RULES = new Intl.PluralRules(LANGS[l][1]);
    document.documentElement.lang = LANGS[l][1];
    document.documentElement.dir = l === "he" ? "rtl" : "ltr";
  }
  function fill(s, a) {
    var p = s.split("¦"), n = a[0];
    if (p.length > 1) { var k = RULES.select(Math.abs(+n)), i = p.length === 3 ? { one: 0, few: 1 }[k] : { one: 0 }[k]; s = p[i === undefined ? p.length - 1 : i]; }
    return s.replace(/\{(\d)\}/g, function (_, i) { var v = a[+i]; return v === undefined ? "" : typeof v === "number" ? v.toLocaleString(LANGS[lang][1]) : String(v); });
  }
  function t(en) { return fill(CAT[en] || en, Array.prototype.slice.call(arguments, 1)); }
  function said(s) {                                   // the server's own words, which come in English: whole, or by a pattern of the catalog
    s = String(s || "");
    if (CAT[s]) return CAT[s];
    for (var i = 0; i < PAT.length; i++) { var m = PAT[i].re.exec(s); if (m) return fill(CAT[PAT[i].k], m.slice(1).map(function (x) { return /^\d+$/.test(x) && PAT[i].k.slice(0, 5) !== "Port " ? +x : CAT[x] || x; })); }
    return s;
  }
  function join(a) { return a.filter(Boolean).join(" · "); }
  function cap(s) { return s ? s.charAt(0).toLocaleUpperCase(LANGS[lang][1]) + s.slice(1) : s; }
  function mmss(s) { s = Math.max(0, Math.round(s || 0)); return Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0"); }
  function hhmm(at) { return new Date(at * 1000).toLocaleTimeString(LANGS[lang][1], { hour: "2-digit", minute: "2-digit", hourCycle: "h23" }); }
  function span(min) {                                  // 94 → 1 h 34 min
    min = Math.max(0, Math.round(min));
    var d = Math.floor(min / 1440), h = Math.floor(min % 1440 / 60), m = min % 60;
    return d ? t("{0} d {1} h", d, h) : h ? (m ? t("{0} h {1} min", h, m) : t("{0} h", h)) : t("{0} min", m);
  }
  function now() { return Date.now() / 1000 + S.off; }

  // ------------------------------------------------------------------ the page's own small tools
  var ICO = {
    hp: '<path d="M3 15v-3a9 9 0 0 1 18 0v3"/><path d="M3 15.5A1.5 1.5 0 0 1 4.5 14H6a1 1 0 0 1 1 1v4a2 2 0 0 1-2 2 2 2 0 0 1-2-2zM21 15.5a1.5 1.5 0 0 0-1.5-1.5H18a1 1 0 0 0-1 1v4a2 2 0 0 0 2 2 2 2 0 0 0 2-2z"/>',
    play: '<path d="M7 4.5 19 12 7 19.5z"/>', pause: '<path d="M8 5v14M16 5v14" stroke-width="4"/>', next: '<path d="M5 5l10 7-10 7zM19 5v14"/>', ban: '<circle cx="12" cy="12" r="9"/><path d="M5.7 5.7l12.6 12.6"/>',
    heart: '<path d="M12 20.5C5 15.5 2.500 12 2.500 8.500A4.8 4.8 0 0 1 12 6.700a4.8 4.8 0 0 1 9.500 1.800c0 3.500-2.500 7-9.500 12z"/>', up: '<path d="M7 10v11M15 5.900 14 10h5.800a2 2 0 0 1 1.900 2.600l-2.300 7a2 2 0 0 1-1.900 1.400H4a2 2 0 0 1-2-2v-7a2 2 0 0 1 2-2h3l4-8a3 3 0 0 1 3 4z"/>',
    gem: '<path d="M6 4h12l4 6-10 11L2 10zM2 10h20M9 4l-1 6 4 11 4-11-1-6"/>', fire: '<path d="M12 3c1 4 5 5.500 5 11a5 5 0 0 1-10 0c0-2 1-3 1.500-4.500C10 10.500 11 11 11 12c1.500-2 1.500-6 1-9z"/>',
    star: '<path d="M12 3l2.700 5.800 6.300.7-4.700 4.200 1.300 6.300L12 16.800 6.400 20l1.300-6.300L3 9.500l6.300-.7z"/>', dots: '<path d="M5 12h.01M12 12h.01M19 12h.01" stroke-width="3"/>', ok: '<path d="M4 12.500 9.500 18 20 6.500"/>',
    x: '<path d="M6 6l12 12M18 6 6 18"/>', plus: '<path d="M12 5v14M5 12h14"/>', grip: '<path d="M9 6h.01M15 6h.01M9 12h.01M15 12h.01M9 18h.01M15 18h.01" stroke-width="2.600"/>', top: '<path d="M12 20V8M6 13l6-6 6 6M5 3.500h14"/>',
    list: '<path d="M4 6h16M4 12h16M4 18h9M17 15v6l4-3z"/>', deal: '<path d="M20 11a8 8 0 0 0-14.500-4L3 9.500M3 4v5.500h5.500M4 13a8 8 0 0 0 14.500 4l2.500-2.500M21 20v-5.500h-5.500"/>', sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2.500v2M12 19.500v2M2.500 12h2M19.500 12h2M5.300 5.300l1.400 1.400M17.300 17.300l1.400 1.400M5.300 18.700l1.400-1.400M17.300 6.700l1.400-1.400"/>',
    moon: '<path d="M20 14.500A8.500 8.500 0 0 1 9.500 4a8.500 8.500 0 1 0 10.500 10.500z"/>', copy: '<rect x="8" y="8" width="13" height="13" rx="2"/><path d="M4 16a1 1 0 0 1-1-1V5a2 2 0 0 1 2-2h10a1 1 0 0 1 1 1"/>', out: '<path d="M14 4h6v6M20 4l-9 9M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"/>',
    tube: '<path d="M7 17V8a5 5 0 0 1 10 0v9zM9 17v4M12 17v4M15 17v4M10 13V9h4v4"/>', down: '<path d="M12 4v12M6 11l6 6 6-6M4 20.500h16"/>', why: '<circle cx="12" cy="12" r="9"/><path d="M9.300 9.300a2.800 2.800 0 0 1 5.400 1c0 1.900-2.700 2.400-2.700 4M12 17.300h.01"/>', pen: '<path d="M4 20l1-4L16.500 4.500a2.100 2.100 0 0 1 3 3L8 19zM14 7l3 3"/>',
    shield: '<path d="M12 3l7.500 2.800v5.400c0 4.800-3.200 8.200-7.500 9.800-4.300-1.600-7.500-5-7.500-9.800V5.800z"/>', key: '<circle cx="8" cy="15" r="4.500"/><path d="M11.300 11.700 20 3M16 7l3 3M13.500 9.500l2 2"/>', app: '<rect x="3" y="4" width="18" height="13" rx="2"/><path d="M12 8v5M9.500 11l2.500 2.500 2.500-2.500M8 21h8"/>',
    chev: '<path d="M6 9.500l6 6 6-6"/>', vol: '<path d="M4 9.500v5h3.500L12 19V5L7.500 9.500zM15.500 9a4 4 0 0 1 0 6M18 6.500a7.500 7.500 0 0 1 0 11"/>', bell: '<path d="M6 17V11a6 6 0 0 1 12 0v6l1.500 2h-15zM10 21h4"/>'
  };
  function ico(n, cls) { var s = document.createElement("span"); s.style.display = "contents"; s.innerHTML = '<svg class="i ' + (cls || "") + '" viewBox="0 0 24 24" aria-hidden="true">' + ICO[n] + "</svg>"; return s; }
  function h(tag, a) {
    var e = document.createElement(tag), i, k;
    for (k in a || {}) {
      if (a[k] === null || a[k] === undefined || a[k] === false) continue;
      if (k.slice(0, 2) === "on") e.addEventListener(k.slice(2), a[k]);
      else if (k === "class") e.className = a[k];
      else if (k === "value") e.value = a[k];
      else if (k === "style") e.style.cssText = a[k];
      else e.setAttribute(k, a[k] === true ? "" : a[k]);
    }
    if (tag === "button" && !e.getAttribute("type")) e.type = "button";
    for (i = 2; i < arguments.length; i++) add(e, arguments[i]);
    return e;
  }
  function add(e, x) {
    if (x === null || x === undefined || x === false) return;
    if (Array.isArray(x)) x.forEach(function (y) { add(e, y); });
    else e.appendChild(x.nodeType ? x : document.createTextNode(String(x)));
  }
  function put(e, kids) { e.textContent = ""; add(e, kids); }
  function btn(words, icon, on, a) { return h("button", Object.assign({ "class": "b", onclick: on }, a || {}), icon && ico(icon), words); }
  function dotc(c) { return h("i", { "class": "dot " + c }); }
  function colour(c) { return c && c.charAt(0) === "#" ? { "data-c": "own", style: "--c:" + c } : { "data-c": c || "gold" }; }
  function cover(url, words, cls) {
    var e;
    if (url) {
      e = h("img", { "class": cls, src: url, alt: "", loading: "lazy" });
      e.addEventListener("error", function () { e.replaceWith(cover("", words, cls)); });
      return e;
    }
    e = document.createElement("div");
    e.innerHTML = window.RadioScenes.svg(words, cls);
    return e.firstChild;
  }
  function art(take) { return "/api/radio/cover?take=" + encodeURIComponent(take) + (SCOPE ? "&scope=" + encodeURIComponent(SCOPE) : ""); }
  function toast(words, bad) {
    if (!words) return;                                 // "only look": nothing to say
    var e = h("div", { "class": "toast" + (bad ? " bad" : "") }, words);
    $("toasts").appendChild(e);
    setTimeout(function () { e.remove(); }, bad ? 7000 : 2600);
  }
  function icontent(icon, words) { return [ico(icon), h("span", {}, words)]; }

  // ---- what stands over the page
  function veil(box, onclose) {
    var last = document.activeElement, v = h("div", { "class": "veil", onmousedown: function (e) { if (e.target === v) shut(); } }, box);
    function key(e) {
      if (e.key === "Escape" && v === $("over").lastElementChild) { e.stopPropagation(); shut(); }
      if (e.key === "Tab" && v === $("over").lastElementChild) {
        var f = box.querySelectorAll("button:not(:disabled),input,textarea,a[href]"), a = f[0], z = f[f.length - 1];
        if (!f.length) return;
        if (e.shiftKey && document.activeElement === a) { e.preventDefault(); z.focus(); } else if (!e.shiftKey && document.activeElement === z) { e.preventDefault(); a.focus(); }
      }
    }
    function shut(v_) { document.removeEventListener("keydown", key, true); v.remove(); if (last && last.focus) last.focus(); if (onclose) onclose(v_); }
    box.setAttribute("role", "dialog");
    box.setAttribute("aria-modal", "true");
    document.addEventListener("keydown", key, true);
    $("over").appendChild(v);
    var first = box.querySelector("input,textarea,.b.p,button");
    if (first) first.focus();
    return shut;
  }
  function sure(title, words, ok) {                     // → yes or no
    return new Promise(function (done) {
      var yes = false, shut = veil(h("div", { "class": "dlg" }, h("h3", {}, title), (Array.isArray(words) ? words : [words]).map(function (w) { return h("p", {}, w); }),
        h("div", { "class": "btns" }, btn(t("Leave it"), null, function () { shut(); }), btn(ok || t("Yes"), null, function () { yes = true; shut(); }, { "class": "b p" }))), function () { done(yes); });
    });
  }
  function asked(title, words, value, ok, rows) {
    return new Promise(function (done) {
      var got = null, f = rows ? h("textarea", { rows: rows, value: value || "", maxlength: 1000 }) : h("input", { type: "text", value: value || "", maxlength: 200 });
      var go = function () { got = f.value.trim(); shut(); }, shut = veil(h("div", { "class": "dlg" }, h("h3", {}, title), words && h("p", { "class": "sm" }, words), h("div", { "class": "f" }, f),
        h("div", { "class": "btns" }, btn(t("Leave it"), null, function () { shut(); }), btn(ok, null, go, { "class": "b p" }))), function () { done(got); });
      f.addEventListener("keydown", function (e) { if (e.key === "Enter" && !rows) go(); });
      f.select();
    });
  }
  var POP = null;
  function popShut() { if (POP) { POP.remove(); POP = null; } }
  function pop(at, items) {
    popShut();
    var e = h("div", { "class": "pop", role: "menu" }, items.filter(Boolean).map(function (i) {
      return i === "-" ? h("hr") : i.nodeType ? i : h("button", { role: "menuitem", disabled: i.off, onclick: function () { popShut(); i.go(); } }, ico(i.icon), i.words);
    })), r = at.getBoundingClientRect();
    document.body.appendChild(e);
    var w = e.offsetWidth, ht = e.offsetHeight, x = document.documentElement.dir === "rtl" ? r.left : r.right - w;
    e.style.left = Math.max(8, Math.min(innerWidth - w - 8, x)) + "px";
    e.style.top = (r.bottom + ht + 8 > innerHeight ? Math.max(8, r.top - ht - 4) : r.bottom + 4) + "px";
    POP = e;
    var b = e.querySelector("button:not(:disabled)");
    if (b) b.focus({ preventScroll: true });
    e.addEventListener("keydown", function (k) {
      var all = Array.prototype.slice.call(e.querySelectorAll("button:not(:disabled)")), i = all.indexOf(document.activeElement);
      if (k.key === "Escape") { popShut(); at.focus(); }
      if (k.key === "ArrowDown" || k.key === "ArrowUp") { k.preventDefault(); all[(i + (k.key === "ArrowDown" ? 1 : -1) + all.length) % all.length].focus(); }
    });
  }
  document.addEventListener("pointerdown", function (e) { if (POP && !POP.contains(e.target)) popShut(); }, true);
  addEventListener("resize", popShut);

  // ------------------------------------------------------------------ the station's ear
  function url(route, q) { q = Object.assign({}, q || {}); if (SCOPE) q.scope = SCOPE; var s = new URLSearchParams(q).toString(); return "/api/radio/" + route + (s ? "?" + s : ""); }
  function get(route, q) { return fetch(url(route, q), { cache: "no-store" }).then(function (r) { return r.json().then(function (j) { if (r.status === 401 && j.ask === "pair") return pair().then(function (ok) { if (!ok) throw new Error(""); return get(route, q); }); if (!r.ok) throw Object.assign(new Error(said(j.error)), { code: r.status }); return j; }); }); }
  function post(route, body, twice) {
    return fetch(url(route), { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body || {}) }).then(function (r) {
      return r.json().catch(function () { return {}; }).then(function (j) {
        if (r.ok) return j;
        if (r.status === 401 && j.ask === "pair") return pair().then(function (ok) { if (!ok) throw new Error(""); return post(route, body, twice); });
        if (r.status === 409 && j.ask === "sure") {
          var w = (typeof twice === "function" ? twice(j) : twice) || [t("This changes what the public meets"), t("Asked twice, so that nobody changes it in passing.")];
          return sure(w[0], w[1], w[2]).then(function (ok) { if (!ok) throw new Error(""); return post(route, Object.assign({}, body, { sure: true })); });
        }
        if (r.status === 409 && j.port && j.port.free) {      // HERESY 3575: a port another program holds is not saved; a free one is offered where the hand is
          return sure(said(j.error), t("Nothing was changed. Port {0} is free.", String(j.port.free)), t("Take port {0}", String(j.port.free))).then(function (ok) { if (!ok) throw new Error(""); return post(route, { stream: { port: j.port.free } }, twice); });
        }
        throw Object.assign(new Error(said(j.error) || t("The order was not taken")), { code: r.status });
      });
    }, function () { throw new Error(t("The Studio does not answer. What is on the air plays on.")); });
  }
  function tell(p, words) { return p.then(function (r) { if (words) toast(words); return r; }, function (e) { if (e.message) toast(e.message, true); paint(true); return null; }); }

  function pair() {                                     // six digits, once a device
    return new Promise(function (done) {
      var good = false, f = h("input", { "class": "code", type: "text", inputmode: "numeric", autocomplete: "one-time-code", maxlength: 6, "aria-label": t("Six digits") }), say = h("p", { "class": "r" });
      function go() {
        if (!/^\d{6}$/.test(f.value.trim())) { f.focus(); return; }
        fetch(url("pair"), { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ code: f.value.trim(), name: (navigator.userAgentData && navigator.userAgentData.platform) || navigator.platform || "" }) })
          .then(function (r) { return r.json().then(function (j) { if (r.ok) { good = true; if (S.st) S.st.me.key = true; shut(); toast(t("This device may command the station now")); listen(); } else { say.textContent = said(j.error); f.select(); } }); })
          .catch(function () { say.textContent = t("The Studio does not answer. What is on the air plays on."); });
      }
      f.addEventListener("input", function () { if (f.value.length === 6) go(); });
      f.addEventListener("keydown", function (e) { if (e.key === "Enter") go(); });
      var shut = veil(h("div", { "class": "dlg" }, h("h3", {}, t("The key to the station")),
        h("p", {}, t("Anybody at home may look. To command, this device needs a key, once. On the Studio's own machine open the Broadcaster and press the key at the top. Type the six digits it shows.")),
        f, say, h("p", { "class": "sm" }, t("No screen on that machine? Ask it from a terminal on this one, the six digits stand after «code»:")),
        adr("ssh " + location.hostname.replace(/^\[|\]$/g, "") + " curl -s http://127.0.0.1:" + (location.port || 7780) + "/api/radio/pair"),      // HERESY 3560 (Viktor, 28.12.2026: «хоть пальцем в глаз тыкни меня, но не вижу»): a Studio on a machine without a screen has nobody to show the digits to
        h("div", { "class": "btns" }, btn(t("Only look"), null, function () { shut(); }), btn(t("Take the key"), "key", go, { "class": "b p" }))), function () { done(good); });
    });
  }
  function digits() {                                   // HERESY 3546: the six digits another device types, at hand before there is a channel: the first evening is often begun from a laptop
    tell(get("pair")).then(function (p) {
      if (!p) return;
      var shut = veil(h("div", { "class": "dlg" }, h("h3", {}, t("Let a device in")), h("p", {}, t("Type these six digits on the other device when it asks for the key.")), h("div", { "class": "code" }, p.code),
        h("p", { "class": "sm", style: "text-align:center" }, t("Good for five minutes and for one device.")), h("div", { "class": "btns" }, btn(t("Done"), null, function () { shut(); }, { "class": "b p" }))), function () { clearTimeout(end); });
      var end = setTimeout(function () { shut(); }, p.seconds * 1000);
    });
  }

  var es = null, beat = 0;
  function listen() {
    if (es) es.close();
    es = null;
    if (document.hidden) return;
    es = new EventSource(url("events", { c: S.c || "" }));
    es.addEventListener("state", function (e) { beat = Date.now(); take(JSON.parse(e.data)); });
    es.addEventListener("level", function (e) { beat = Date.now(); level(JSON.parse(e.data)); });
    es.onopen = function () { beat = Date.now(); };
    es.onerror = function () { lost(true); };
  }
  function lost(v) { if (S.lost !== v) { S.lost = v; paint(); } }
  function take(st) {
    S.off = st.at - Date.now() / 1000;
    var first = !S.st;
    S.st = st;
    S.lost = false;
    var ids = st.channels.map(function (c) { return c.id; });
    if (ids.indexOf(S.c) < 0) { var was = S.c; S.c = ids.indexOf(kept("radio.c")) >= 0 ? kept("radio.c") : ids[0] || ""; if (S.c !== was && S.c) { S.plan = null; setTimeout(listen, 0); } }
    paint(first);
    lineSoon();
  }
  document.addEventListener("visibilitychange", function () { if (document.hidden) { if (es) es.close(); es = null; } else { listen(); tick(); } });
  setInterval(function () { if (!document.hidden && S.st && Date.now() - beat > 40000) { beat = Date.now(); lost(true); listen(); } }, 5000);

  function chan() { return S.st && S.st.channels.filter(function (c) { return c.id === S.c; })[0] || null; }
  function pick(id) {
    if (id === S.c) return;
    S.c = id; S.plan = null; S.songs = null; S.found = null; if (S.seek) S.seek.value = ""; S.conf = null;
    keep("radio.c", id);
    if (S.play) hear(true);
    paint(true);
    listen();
    lineSoon();
  }

  // the line of the channel is asked for when the state says that something of it moved
  var lineSig = "", lineT = 0;
  function lineSoon(force) {
    var c = chan();
    if (!c) return;
    var sig = JSON.stringify([c.id, c.now && c.now.id, c.next.map(function (i) { return i.id; }), S.st.rev, c.standins]);
    if (sig === lineSig && !force) return;
    clearTimeout(lineT);
    lineT = setTimeout(function () {
      var id = c.id;
      get("plan", { c: id }).then(function (p) { if (S.c === id) { lineSig = sig; S.plan = p; line(); foot(); } }).catch(function () { });
      if (!S.conf || S.confRev !== S.st.rev) conf();
    }, 120);
  }
  function conf() {                                     // the channel's own settings, for the desk
    var id = S.c, rev = S.st.rev;
    return get("channel", { c: id }).then(function (j) { if (S.c === id) { S.conf = j.channel; S.confRev = rev; desk(); } }).catch(function () { });
  }

  // ------------------------------------------------------------------ painting: a part is drawn anew only when what it shows is another
  function changed(name, what, force) { var s = JSON.stringify(what) + lang; if (!force && S.sig[name] === s) return false; S.sig[name] = s; return true; }
  function busyIn(e) { var a = document.activeElement; return a && e.contains(a) && /^(INPUT|TEXTAREA)$/.test(a.tagName) && a.type !== "range"; }
  function paint(force) {
    if (!S.st) return;
    var none = !S.st.channels.length || S.make;
    head(force); note(force);
    $("tiles").hidden = none; $("cols").hidden = none; $("foot").hidden = none;
    if (none) return start();
    var w = $("start");
    if (w) w.remove();
    tiles(force); onair(force); line(force); desk(force); foot(force);
  }

  function logo() {
    var w = { ru: "РУАХ", uk: "РУАХ", be: "РУАХ", he: "רוח" }[lang] || "RUACH";
    return h("span", { "class": "logo" }, w, h("span", {}, t("BROADCASTER")));
  }
  function lampsOf() {
    var s = S.st, on = s.channels.filter(function (c) { return c.on; }), c = chan(), L = [];
    L.push([S.lost ? "r" : "g", t("Lab"), S.lost ? t("The Studio does not answer. What is on the air plays on.") : t("The Studio's lab answers: it plans the songs ahead. When it rests, the air goes on by the plan and the stand-ins.")]);
    L.push([s.service.up ? "g" : on.length ? "r" : "off", t("Air service"), s.service.up ? t("The Radio's own service keeps the air: restarting the Studio or the lab is not heard.") : on.length ? t("the Radio's own service does not run") : t("It starts with the first channel you switch on.")]);
    if (s.measuring.left) L.push(["y", t("Measuring: {0}", s.measuring.left), t("Each song is measured once before it airs: its loudness, where it begins and how it ends.")]);
    var g = s.channels.filter(function (x) { return x.up && x.chain.kind !== "off"; });
    if (g.length) L.push([g.every(function (x) { return x.chain.in; }) ? "g" : "y", t("Gateway"), g.map(function (x) { return x.name + ": " + (x.chain.in ? t("the Digital Gateway colours the sound") : said(x.chain.why) || t("getting ready")); }).join(". ")]);
    L.push([s.tower.up ? "g" : s.port ? "r" : on.length ? "y" : "off", t("Page"), s.tower.up ? t("The listeners' page and the stream answer on port {0}.", String(s.tower.port)) : s.port ? said(s.port.say) + " " + t("Nobody can listen until the radio has a port of its own.") : on.length ? t("getting ready") : t("The listeners' page opens with the first channel on the air.")]);
    if (s.station.stream.feed.on) {
      var f = Object.keys(s.feed.channels || {}), ok = s.feed.up && f.length && f.every(function (k) { return s.feed.channels[k].up !== false && !s.feed.channels[k].say; });
      L.push([ok ? "g" : "y", t("My server"), ok ? t("The sound goes to {0}.", s.station.stream.feed.url) : f.map(function (k) { return said(s.feed.channels[k].say); }).filter(Boolean)[0] || said(s.feed.say) || t("getting ready")]);
    }
    return L;
  }
  function head(force) {
    var L = lampsOf();
    if (!changed("head", [L, S.st.station.name, S.st.me, !!S.install, document.documentElement.dataset.theme], force)) return;
    document.title = (S.st.station.name ? S.st.station.name + " · " : "") + t("Broadcaster");
    var night = document.documentElement.dataset.theme !== "day";
    put($("top"), [logo(), h("span", { "class": "sm station" }, S.st.station.name),
      h("div", { "class": "lamps" }, L.map(function (l) {
        return h("button", { onclick: function (e) { pop(e.currentTarget, [h("div", { "class": "say" }, h("b", {}, l[1]), h("span", {}, l[2]))]); }, "aria-label": l[1] + ". " + l[2] }, dotc(l[0]), l[1]);
      })),
      h("div", { "class": "tools" },
        !S.st.me.key && h("button", { "class": "ib", onclick: function () { pair(); }, title: t("The key to the station"), "aria-label": t("The key to the station") }, ico("key")),
        S.st.me.local && h("button", { "class": "ib", onclick: digits, title: t("Let a device in"), "aria-label": t("Let a device in") }, ico("key")),
        S.install && h("button", { "class": "ib", title: t("Install as an app of its own"), "aria-label": t("Install as an app of its own"), onclick: function () { S.install.prompt(); S.install = null; head(true); } }, ico("app")),
        h("button", { "class": "ib", title: t("The language of the room"), "aria-label": t("The language of the room"), onclick: function (e) {
          pop(e.currentTarget, Object.keys(LANGS).map(function (k) { return { icon: k === lang ? "ok" : "dots", words: LANGS[k][0], go: function () { keep("radio.lang", k); speak(k); S.sig = {}; paint(true); } }; }));
        } }, lang.toUpperCase()),
        h("button", { "class": "ib", title: night ? t("Day") : t("Night"), "aria-label": night ? t("Day") : t("Night"), onclick: function () {
          var d = night ? "day" : "night";
          document.documentElement.dataset.theme = d; keep("radio.theme", d); head(true);
        } }, ico(night ? "sun" : "moon")))]);
  }
  function note(force) {
    var s = S.st, old = s.channels.filter(function (c) { return c.old && c.up; }), rows = [], port;
    if (s.tower.up) S.port = null;
    port = s.port || S.port;                              // as the lab sees it now, or as it was said when the channel was switched on
    if (S.lost) rows.push(["bad", t("The Studio does not answer. What is on the air plays on."), null]);
    if (s.full) rows.push(["bad", t("The Studio's disk is full. What is on the air plays on, but nothing new can be saved: make room on it."), null]);
    if (!s.me.key) rows.push(["", t("This device only looks. To command the station it needs the key, once."), h("button", { "class": "b", onclick: function () { pair(); } }, t("Take the key"))]);
    if (old.length) rows.push(["", t("A newer edition of the air is here. It can take over at the end of a song; nobody's sound stops."), btn(t("Take it over"), "deal", function () { tell(post("air", { c: "all", again: true }), t("It takes over at the song's end")); })]);
    if (port) rows.push(["", port.by ? t("Port {0} is held by {1}.", String(port.taken), port.by) : t("Port {0} is held by another program.", String(port.taken)),
      port.free && btn(t("Take port {0}", String(port.free)), null, function () { tell(post("station", { stream: { port: port.free } }).then(function () { S.port = null; note(true); }), t("Saved")); })]);
    if (!changed("note", [S.lost, !!s.full, s.me.key, old.length, port], force)) return;
    put($("note"), rows.map(function (r) { return h("div", { "class": "bar " + r[0] }, h("span", {}, r[1]), r[2]); }));
  }

  // ---- the channels
  function listens(n) { return t("{0} listens¦{0} listen", n); }
  function switchAir(c) {
    if (c.on) {
      return sure(t("Take «{0}» off the air?", c.name), c.listeners ? t("{0} listens now.¦{0} listen now.", c.listeners) + " " + t("The song that sounds is played to its end first.") : t("The song that sounds is played to its end first."), t("Take it off the air"))
        .then(function (ok) { if (ok) tell(post("air", { c: c.id, on: false }), t("Off at the song's end")); });
    }
    tell(post("air", { c: c.id, on: true }).then(function (r) { S.port = r.port; note(true); }), t("On the air in a few seconds"));
  }
  function sw(on, words, go, wait, a) { return h("button", Object.assign({ "class": "sw" + (wait ? " wait" : ""), role: "switch", "aria-checked": on ? "true" : "false", "aria-label": words, title: words, onclick: function (e) { e.stopPropagation(); go(!on); } }, a || {})); }
  function tiles(force) {
    var rows = S.st.channels, most = (S.st.limits || {}).channels || 8;
    if (!changed("tiles", [S.c, rows.map(function (c) { return [c.id, c.name, c.colour, c.on, c.up, c.ending, c.now && [c.now.id, c.now.title, c.now.cover], c.listeners, c.ahead_min, c.pool.songs, c.trouble]; })], force)) return;
    var box = $("tiles"), many = rows.length > 3, more = rows.length < most;
    box.style.setProperty("--n", many ? 4 : rows.length);
    box.className = "tiles" + (many ? " many" : "") + (more && !many && rows.length > 1 ? " slim" : more && !many ? " one" : "");
    box.setAttribute("aria-label", t("Channels"));
    put(box, rows.map(function (c) {
      var words = c.up ? (c.now && atMic(c.now)) || t("getting ready") : c.on ? t("getting ready") : t("off the air");
      return h("div", Object.assign({ "class": "tile" + (c.id === S.c ? " sel" : "") + (c.up ? "" : " is-off"), role: "tab", tabindex: 0, "aria-selected": c.id === S.c ? "true" : "false", onclick: function () { pick(c.id); },
        onkeydown: function (e) { if (e.target === e.currentTarget && (e.key === "Enter" || e.key === " ")) { e.preventDefault(); pick(c.id); } } }, colour(c.colour)),
        cover(c.now && c.now.cover, (c.now && c.now.title) || c.name, "cov"), h("b", { title: c.name }, c.name),
        sw(c.on, c.on ? t("On the air: switch off") : t("Switch on"), function () { switchAir(c); }, c.on !== c.up),
        h("span", { "class": "s", title: words }, words), h("span", { "class": "n" }, c.up ? [h("span", {}, listens(c.listeners) + " · " + t("{0} ahead", span(c.ahead_min))), h("i", { "aria-hidden": "true" }, ico("hp"), String(c.listeners), " · " + span(c.ahead_min))] : t("{0} song¦{0} songs", c.pool.different || 0)));
    }).concat(more ? [h("button", { "class": "tile add", onclick: function () { S.make = true; S.draft = null; paint(true); }, title: t("Add a channel") }, ico("plus"), h("span", {}, t("Add a channel")))] : []));
  }

  // ---- what sounds
  function atMic(i) { return i.kind === "voice" && i.title ? t("{0} at the microphone", i.title) : i.title; }
  var CLASS = { hit: "hit", regular: "regular", "new": "new", gold: "gold", jingle: "jingle", interlude: "interlude", yours: "your choice", standin: "stand-in", link: "host", voice: "host" };
  var MARK = { gem: "your gem", fire: "your fire", star: "your star", like: "your like", "in": "tagged by you" };
  function why(i, on) {                                     // «hit · your gem · rested 3 hours»
    var w = i.why || {}, out = [t(CLASS[i.class] || CLASS[w.class] || "regular")];
    if (i.kind === "standin") return t("stand-in");
    if (i.kind === "back") return t("a soft bridge until a song is ready");
    if (i.kind === "voice") return t("the host speaks");
    if (w.by === "you") return t("put here by you");
    var m = ["gem", "fire", "star", "like", "in"].filter(function (k) { return (w.marks || []).indexOf(k) >= 0; })[0];
    if (m) out.push(t(MARK[m]));
    if (i.class === "new") out.push(t("airing {0} of {1}", (w.airings || 0) + 1, ((S.conf || {}).new || {}).airings || 6));
    else if (w.rest_h > 48) out.push(t("not heard for {0} day¦not heard for {0} days", Math.round(w.rest_h / 24)));
    else if (w.rest_h >= 1) out.push(t("rested {0}", span(Math.round(w.rest_h) * 60)));
    else if (!w.airings) out.push(on ? t("for the first time") : t("never aired yet"));
    if (w.love > 1.1) out.push(t("loved by listeners"));
    if (w.given_up && (w.given_up.indexOf("title") >= 0)) out.push(t("sooner than its rest: too few songs"));
    return out.join(" · ");
  }
  var HOW = { whole: "played to its end", skipped: "passed over", "never again": "taken off for good", silence: "cut: it fell silent", missing: "its file was gone", damaged: "its sound could not be read", "short": "its file ended too early", stalled: "its file was not read in time", off: "the air was switched off", over: "spoken over a song", dropped: "left unsaid" };
  function how(r) { var k = String(r.how || "").split(":")[0]; return t(HOW[k] || (r.kind === "voice" ? "left unsaid" : k === "refused" ? "it may not go out any more" : r.seconds ? "it ended early" : "it did not sound")); }      // HERESY 3575: what is not known is not called good
  function troubles(c) { return c.trouble.length > 1 ? c.trouble.filter(function (w) { return w !== "there is nothing to play"; }) : c.trouble; }
  function onair(force) {
    var c = chan(), box = $("onair"), n = c.now;
    if (!changed("onair", [c.id, c.name, c.on, c.up, c.ending, n && [n.id, n.hearts, n.cover, n.title], c.listeners, c.last, c.standins, c.trouble, c.since, c.pool, c.colour, S.st.me.key], force)) return;
    var a = colour(c.colour);
    box.dataset.c = a["data-c"]; box.style.cssText = a.style || "";
    var p = c.pool || {}, song = n && n.kind !== "back" && atMic(n);
    if (!c.up) {
      return put(box, [h("h4", {}, c.name), cover("", c.name, "bigcov"), h("div", { "class": "now-t" }, c.on ? t("The air is starting") : t("Off the air")),
        h("div", { "class": "sm" }, p.songs ? t("{0} different song¦{0} different songs", p.different) + ". " + back(p) : p.measuring || S.st.measuring.left ? t("The songs are being measured, one after another. The first ones are ready in a minute.") : t("No song may go out here yet.")),
        c.trouble.length ? h("div", { "class": "trouble" }, troubles(c).map(function (w) { return h("span", {}, cap(said(w))); })) : null,
        h("div", { "class": "btns" }, !c.on && btn(t("Go on the air"), "play", function () { switchAir(c); }, { "class": "b p big" }), !p.songs && btn(t("Which songs"), "list", songs))]);
    }
    put(box, [h("h4", {}, t("On the air")), cover(n && n.cover, song || c.name, "bigcov"), h("div", { "class": "now-t" }, song || t("Back in a moment")),
      n && n.model && h("div", { "class": "sm", dir: "ltr" }, join([n.model].concat(n.craft ? [n.craft.decoder, n.craft.solver, n.craft.steps ? t("{0} steps", n.craft.steps) : ""] : []))),      // HERESY 3577
      n && h("div", { "class": "sm" }, h("span", { id: "left" }), " ", cap(why(n, true)) + (n.hearts ? " · " + t("{0} heart¦{0} hearts", n.hearts) : "") + "."),
      c.ending && h("div", { "class": "trouble" }, t("This is the last song: the channel goes off at its end.")),
      c.trouble.length ? h("div", { "class": "trouble" }, troubles(c).map(function (w) { return h("span", {}, cap(said(w))); })) : null,
      h("div", { "class": "btns" }, btn(t("Next"), "next", function () { tell(post("plan", { c: c.id, op: "next" }), t("The next song in a second or two")); }, { "class": "b p" }),
        n && n.take && btn(t("I love it"), "heart", function (e) { var b = e.currentTarget; tell(post("take", { name: n.take, op: "love" }), t("Liked: it comes oftener now")).then(function (r) { if (r) { S.liked[n.take] = true; b.disabled = true; b.classList.add("on"); } }); }, S.liked[n.take] || ((n.why || {}).marks || []).indexOf("like") >= 0 ? { "class": "b on", disabled: true, title: t("your like") } : {}),
        n && n.take && btn(t("Never again"), "ban", function () {
          sure(t("Never play «{0}» here again?", n.title), t("The next song begins at once. The take stays in the Library, and its headphones there bring it back."), t("Never again")).then(function (ok) { if (ok) tell(post("take", { name: n.take, op: "never", c: c.id }), t("Off this channel")); });
        })),
      h("dl", { "class": "kv" }, h("dt", {}, t("Listening now")), h("dd", {}, String(c.listeners)),
        c.last && c.last.start ? [h("dt", {}, t("Heard the last one to its end")), h("dd", {}, Math.round(100 * Math.min(1, c.last.end / c.last.start)) + " %")] : null,
        h("dt", {}, t("Different songs")), h("dd", {}, String(p.different || 0)), h("dt", {}, t("Stand-ins")), h("dd", {}, String(c.standins)), h("dt", {}, t("On the air without a break")), h("dd", { id: "since" }))]);
    tick();
  }
  function back(p) { return p.returns_min ? t("Each comes back in about {0}.", span(p.returns_min)) : ""; }

  // HERESY 3577: a song is sought in the queue itself; what is not in it answers below from the channel and the whole Library, one touch puts it next
  var seekT = 0;
  function seekBox() {
    var f = S.seek;
    if (!f) {
      f = S.seek = h("input", { type: "search", id: "seek" });
      f.addEventListener("input", function () { line(true); clearTimeout(seekT); if (sought().length > 1) seekT = setTimeout(seekFar, 350); });
      f.addEventListener("keydown", function (e) { if (e.key === "Escape" && f.value) { e.stopPropagation(); f.value = ""; line(true); } });
    }
    f.placeholder = t("Find a song in the whole Library"); f.setAttribute("aria-label", f.placeholder);
    return f;
  }
  function sought() { return S.seek ? S.seek.value.trim().toLowerCase() : ""; }
  function seekFar() {
    var w = sought(), c = S.c;
    Promise.all([get("songs", { c: c }), get("songs", { find: w, c: c })]).then(function (r) { if (S.c === c && sought() === w) { S.found = { c: c, w: w, mine: r[0].rows, far: r[1].songs }; line(true); } }).catch(function (e) { toast(e.message, true); });
  }
  function foundRows(w, there) {
    var F = S.found, mine = {};
    if (w.length < 2 || !F || F.w !== w || F.c !== S.c) return w.length < 2 ? [] : null;
    F.mine.forEach(function (r) { mine[r.take] = r; });
    return F.mine.filter(function (r) { return r.class !== "no" && r.class !== "wait" && r.title.toLowerCase().indexOf(w) >= 0; }).concat(F.far.filter(function (r) { return !mine[r.take] || mine[r.take].class === "no"; })).filter(function (r) { return !there[r.take]; }).slice(0, 60).map(function (r) {
      var here = r.ok === undefined, may = here || r.ok;
      function to(where, words) { tell(post("plan", Object.assign({ c: S.c, op: "add", take: r.take, to: where }, here ? { jingle: r.kind === "jingle", interlude: r.kind === "interlude" } : { tag: true })), words).then(function (x) { if (x) { S.songs = null; seekFar(); lineSoon(true); } }); }
      return h("div", { "class": "q" }, h("span", { "class": "tm" }), h("div", {}, h("div", { "class": "nm" }, r.title), h("div", { "class": "wy" }, may ? here ? t(CLASS[r.class] || "regular") : t("From the rest of the Library") : said(r.say))),
        h("span", { "class": "end" }, may && [h("button", { "class": "act", title: t("Listen"), "aria-label": t("Listen") + ": " + r.title, onclick: function () { hearQ(r); } }, ico("play")),
          h("button", { "class": "act", title: t("Play it next"), "aria-label": t("Play it next") + ": " + r.title, onclick: function () { to("next", here ? t("It plays next") : t("On this channel now, and next in the line")); } }, ico("top")),
          h("button", { "class": "act", title: t("To the end of the line"), "aria-label": t("To the end of the line") + ": " + r.title, onclick: function () { to("end", t("At the end of the line")); } }, ico("down"))], r.seconds ? h("span", { "class": "du" }, mmss(r.seconds)) : null));
    });
  }

  // ---- the line
  function line(force) {
    var c = chan(), box = $("line"), p = S.plan;
    if (!c) return;
    var a = colour(c.colour);
    box.dataset.c = a["data-c"]; box.style.cssText = a.style || "";
    if (S.drag || !changed("line", [c.id, c.up, c.on, c.waiting, p && [p.items.map(function (i) { return [i.id, i.at, i.soon, i.title]; }), p.was.length, p.was.slice(-2), p.now && p.now.id, p.standins], S.st.me.key, !!S.conf], force)) return;
    var was = p ? p.was.filter(function (r) { return r.kind !== "voice" || r.seconds; }).slice(-2) : [], n = c.up && p && p.now, was_ = box.querySelector(".list"), top = was_ ? was_.scrollTop : 0, w = sought(), typing = S.seek && document.activeElement === S.seek, seen = 0;
    var list = h("div", { "class": "list" });
    if (!p) add(list, h("div", { "class": "empty" }, "…"));
    else {
      if (!w) add(list, was.map(function (r) { return row(r, "past", r.kind === "back" || r.kind === "voice" ? why(r) : join([t(CLASS[r.class] || CLASS[r.kind] || "regular"), how(r), r.hearts ? t("{0} heart¦{0} hearts", r.hearts) : ""])); }));
      if (n && !w) add(list, row(n, "on", why(n, true) + (c.now && c.now.hearts ? " · " + t("{0} heart¦{0} hearts", c.now.hearts) : "")));
      var few = innerWidth < 760 && !S.whole && !w ? 7 : p.items.length;            // on a phone the desk is not to lie under forty rows
      var clock = n ? n.at + n.seconds : 0;                                  // counted from what sounds now: the plan's own hours are those of the minute it was dealt
      add(list, p.items.slice(0, few).map(function (i, k) { if (clock) { i = Object.assign({}, i, { at: clock }); clock += i.seconds; } if (w && String(atMic(i) || "").toLowerCase().indexOf(w) < 0) return null; seen++; var sp = i.kind === "jingle" || i.kind === "interlude" || i.kind === "voice"; return row(i, "up" + (sp ? " sp" : ""), i.kind === "voice" ? i.text : sp ? "" : why(i), k, k ? p.items[k - 1] : n || null); }));
      if (few < p.items.length) add(list, h("div", { "class": "btns" }, btn(t("The whole queue"), "list", function () { S.whole = true; line(true); })));
      if (w) {
        var there = {}; p.items.forEach(function (i) { if (i.take) there[i.take] = 1; });
        var more = foundRows(w, there);
        if (more && more.length) add(list, [h("h4", { "class": "far" }, t("Add a song")), more]);
        else if (!seen) add(list, h("div", { "class": "empty" }, more ? t("Nothing here.") : "…"));
      } else if (!p.items.length) add(list, h("div", { "class": "empty" }, S.st.measuring.left ? t("The songs are being measured, one after another. The first ones are ready in a minute.") : t("Nothing is in the line yet. Tag songs with the headphones in the Librarian, or choose more marks under Channel.")));
    }
    put(box, [h("div", { "class": "lh" }, h("h4", {}, t("Queue")), c.waiting && S.st.me.key ? btn(t("New songs: {0}", c.waiting), "hp", tray, { "class": "b p", title: t("They wait for your ear") }) : null, btn(t("Add a song"), "plus", songs), btn(t("Deal anew"), "deal", function () {
      sure(t("Deal the line anew?"), t("What you put into it yourself stays; the rest is chosen again."), t("Deal anew")).then(function (ok) { if (ok) tell(post("plan", { c: c.id, op: "again" }).then(function () { lineSoon(true); })); });
    })), seekBox(), list, p && p.standins.length ? h("div", { "class": "stand" }, h("div", { "class": "sm" }, t("{0} stand-in: it lies apart and plays even with no Studio at all¦{0} stand-ins: they lie apart and play even with no Studio at all", p.standins.length) + (c.standins_min ? " (" + span(c.standins_min) + ")" : "")),
      h("div", { "class": "res" }, p.standins.slice(0, 12).map(function (r) {
        return h("button", { title: r.title, "aria-label": r.title, onclick: function (e) { var w = e.currentTarget; pop(w, [h("div", { "class": "say" }, h("b", {}, r.title), h("span", { "class": "mono" }, mmss(r.seconds))), { icon: "x", words: t("Not a stand-in any more"), go: function () { tell(post("take", { name: r.take, op: "reserve", on: false, c: c.id }), t("Another takes its place")); } }]); } }, cover(r.cover ? art(r.take) : "", r.title));
      }))) : null]);
    list.scrollTop = top;
    if (typing) S.seek.focus({ preventScroll: true });
  }
  function row(i, cls, words, k, prev) {
    var up = cls.slice(0, 2) === "up", e = h("div", { "class": "q " + cls, "data-id": i.id }, h("span", { "class": "tm" }, i.at && (!up || chan().up) ? hhmm(i.at) : ""),
      h("div", {}, h("div", { "class": "nm" }, i.kind === "jingle" ? t("Jingle: {0}", i.title) : i.kind === "interlude" ? t("Interlude: {0}", i.title) : i.kind === "back" ? t("Back in a moment") : atMic(i)), words && h("div", { "class": "wy", dir: i.kind === "voice" ? "auto" : null }, words)),
      h("span", { "class": "end" }, up && i.take && h("button", { "class": "act wide", title: t("Listen before the air"), "aria-label": t("Listen before the air") + ": " + i.title, onclick: function () { hearQ(i); } }, ico("play")), up && (i.soon ? h("span", { "class": "lock", title: t("It is mixed already and stays where it is") }, t("ready")) : [
        i.kind !== "voice" && h("button", { "class": "act wide", title: t("Play it next"), "aria-label": t("Play it next"), onclick: function () { move(i, "next"); } }, ico("top")),
        h("button", { "class": "act wide", title: t("Out of the line"), "aria-label": t("Out of the line"), onclick: function () { tell(post("plan", { c: S.c, op: "drop", id: i.id }).then(function () { lineSoon(true); })); } }, ico("x"))]),
        i.take && h("button", { "class": "act", title: t("More"), "aria-label": t("More"), onclick: function (ev) { songMenu(ev.currentTarget, i, up && !i.soon, up && prev); } }, ico("dots")),
        up && !sought() && !i.soon && i.kind !== "voice" && h("span", { "class": "act grip", title: t("Drag it to another place"), "aria-hidden": "true" }, ico("grip")), h("span", { "class": "du" }, mmss(i.speaks || i.seconds))));
    if (up && !sought() && !i.soon && i.kind !== "voice") drag(e, i, k);
    return e;
  }
  function move(i, to) { tell(post("plan", { c: S.c, op: "move", id: i.id, to: to }).then(function () { lineSoon(true); })); }
  function drag(e, i, k) {
    var g = e.querySelector(".grip");
    g.addEventListener("pointerdown", function (ev) {
      ev.preventDefault();
      g.setPointerCapture(ev.pointerId);
      S.drag = true;
      e.classList.add("drag");
      var rows = Array.prototype.slice.call($("line").querySelectorAll(".q.up")), mark = null, to = k, list = $("line").querySelector(".list"), roll = 0, y = ev.clientY;
      function clear() { if (mark) mark.classList.remove("above", "below"); mark = null; }
      function see() {
        clear();
        var j = rows.length;
        for (var n = 0; n < rows.length; n++) { var r = rows[n].getBoundingClientRect(); if (y < r.top + r.height / 2) { j = n; break; } }
        while (j < rows.length && rows[j].querySelector(".lock")) j++;
        to = j;
        mark = rows[Math.min(j, rows.length - 1)];
        mark.classList.add(j < rows.length ? "above" : "below");
      }
      var mv = function (m) { y = m.clientY; see(); };
      roll = setInterval(function () { var r = list.getBoundingClientRect(); if (y < r.top + 40) list.scrollTop -= 14; else if (y > r.bottom - 40) list.scrollTop += 14; else return; see(); }, 40);
      function end(ok) {
        clearInterval(roll); clear(); e.classList.remove("drag"); S.drag = false;
        g.removeEventListener("pointermove", mv); g.removeEventListener("pointerup", upf); g.removeEventListener("pointercancel", no);
        if (ok && to !== k && to !== k + 1) move(i, to > k ? to - 1 : to); else line(true);
      }
      var upf = function () { end(true); }, no = function () { end(false); };
      g.addEventListener("pointermove", mv); g.addEventListener("pointerup", upf); g.addEventListener("pointercancel", no);
    });
  }
  function hearQ(i) { if (i.kind !== "interlude") return hearIt(i.take, i.title); get("look", { take: i.take, c: S.c }).then(function (l) { hearIt(i.take, i.title, l.piece ? { from: l.piece[0], to: l.piece[1] } : {}); }).catch(function (e) { toast(e.message, true); }); }
  function songMenu(at, i, up, prev) {
    var c = chan();
    pop(at, [{ icon: "play", words: t("Listen before the air"), go: function () { hearQ(i); } }, prev && prev.take && { icon: "list", words: t("How it follows «{0}»", prev.title), go: function () { hearIt(i.take, i.title, { before: prev, kind: i.kind }); } }, "-", up && { icon: "top", words: t("Play it next"), go: function () { move(i, "next"); } }, up && { icon: "down", words: t("To the end of the line"), go: function () { move(i, "end"); } },
      up && { icon: "x", words: t("Out of the line"), go: function () { tell(post("plan", { c: S.c, op: "drop", id: i.id }).then(function () { lineSoon(true); })); } },
      { icon: "why", words: t("Why this song"), go: function () { reasons(i.take, i.title); } }, { icon: "pen", words: t("A title for the air"), go: function () { airTitle(i.take, i.title); } },
      { icon: "shield", words: t("Make it a stand-in"), go: function () { tell(post("take", { name: i.take, op: "reserve", on: true, c: c.id }), t("Copied apart: it plays even when all else is silent")); } }, "-",
      { icon: "ban", words: t("Never on this channel"), go: function () { tell(post("take", { name: i.take, op: "never", c: c.id }).then(function () { lineSoon(true); S.songs = null; }), t("Off this channel")); } }]);
  }
  function airTitle(take_, was) {
    asked(t("A title for the air"), t("What listeners read. The take keeps its own name in the Library. Empty: its own name again."), was, t("Save")).then(function (w) { if (w !== null) tell(post("take", { name: take_, op: "air_title", title: w === was ? w : w }).then(function () { S.songs = null; lineSoon(true); }), t("Saved")); });
  }
  function reasons(take_, title) {
    tell(get("why", { take: take_, c: S.c })).then(function (w) {
      if (!w) return;
      var s = w.stats || {}, from = { tagged: t("tagged by you"), gem: t("your gem"), fire: t("your fire"), star: t("your star"), like: t("your like"), album: t("an album"), workspace: t("a workspace"), own: t("made for this channel") };
      var shut = veil(h("div", { "class": "dlg" }, h("h3", {}, title), !w.gate.ok && h("p", { "class": "r" }, said(w.gate.say)),
        h("dl", { "class": "kv" }, h("dt", {}, t("It came by")), h("dd", {}, w.from.map(function (k) { return from[k] || k; }).join(", ") || "—"), w.class && [h("dt", {}, t("Its class today")), h("dd", {}, t(CLASS[w.class] || "resting"))],
          h("dt", {}, t("Airings")), h("dd", {}, String(s.n || 0)), s.last ? [h("dt", {}, t("Last heard")), h("dd", {}, new Date(s.last * 1000).toLocaleString(LANGS[lang][1], { dateStyle: "medium", timeStyle: "short" }))] : null,
          h("dt", {}, t("Hearts")), h("dd", {}, String(s.hearts || 0)), h("dt", {}, t("What listeners add")), h("dd", {}, "×" + (s.love || 1).toFixed(2)), w.vouched && w.vouched.at ? [h("dt", {}, t("You said who sings here")), h("dd", {}, new Date(w.vouched.at * 1000).toLocaleDateString(LANGS[lang][1], { dateStyle: "medium" }))] : null, w.ear && w.ear.at ? [h("dt", {}, w.ear.ok ? t("Your ear let it on") : t("Your ear put it away")), h("dd", {}, new Date(w.ear.at * 1000).toLocaleDateString(LANGS[lang][1], { dateStyle: "medium" }))] : null, w.cuts && w.cuts.length ? [h("dt", {}, t("Silences cut short")), h("dd", {}, String(w.cuts.length))] : null),
        h("p", { "class": "sm", style: "margin-top:14px" }, t("Your marks choose the songs; listeners shift them, never by more than half or double.")), h("div", { "class": "btns" }, btn(t("Close"), null, function () { shut(); }, { "class": "b p" }))));
    });
  }

  // ---- the songs of the channel: all it may play, with the class of each; and what may not go out, with the reason
  function songs() {
    var c = chan(), f = h("input", { type: "search", placeholder: t("Find a song in the whole Library"), "aria-label": t("Find a song in the whole Library") }), list = h("div", { "class": "songs" }), chips = h("div", { "class": "chips" }), cls = "", most = 120, far = { w: "", rows: [] }, farT = 0, title = h("h3", {}, t("The songs of «{0}»", c.name));
    var shut = veil(h("div", { "class": "dlg wide" }, h("div", { "class": "lh" }, title, h("button", { "class": "ib", style: "margin-inline-start:auto", "aria-label": t("Close"), onclick: function () { shut(); } }, ico("x"))), f, h("div", { "class": "prehost" }), h("p", { "class": "sm", style: "margin:8px 0 10px" }, t("Here are the songs of this channel. Type a word, and the rest of the Library answers below them.")), chips, list), function () { pre(); });
    pre();
    f.addEventListener("input", function () { most = 120; show(); clearTimeout(farT); farT = setTimeout(library, 350); });
    function library() {
      var w = f.value.trim();
      if (w.length < 2) { far = { w: "", rows: [] }; return show(); }
      get("songs", { find: w, c: c.id }).then(function (r) { if (f.value.trim() === w) { far = { w: w, rows: r.songs }; show(); } }).catch(function () { });
    }
    list.addEventListener("scroll", function () { if (list.scrollTop + list.clientHeight > list.scrollHeight - 400) { most += 120; show(true); } });
    function show(more) {
      var d = S.songs, w = f.value.trim().toLowerCase();
      if (!d) return put(list, h("div", { "class": "empty" }, "…"));
      var kinds = [["", t("all"), d.rows.filter(function (r) { return r.class !== "no"; }).length]].concat(["hit", "regular", "new", "gold", "jingle", "interlude", "rest", "wait"].map(function (k) { return [k, t({ rest: "resting", wait: "being measured" }[k] || CLASS[k]), d.rows.filter(function (r) { return r.class === k; }).length]; }), [["no", t("not for the air"), d.refused]]);
      if (!more) put(chips, kinds.filter(function (k) { return k[2] || !k[0]; }).map(function (k) { return h("button", { "class": "chip", "aria-pressed": cls === k[0] ? "true" : "false", onclick: function () { cls = k[0]; most = 120; show(); } }, k[1], h("span", { "class": "dimx" }, k[2].toLocaleString(LANGS[lang][1]))); }));
      var lost_ = d.rows.filter(function (r) { return r.why === "parent"; });
      if (!more && cls === "no" && lost_.length > 1) chips.appendChild(btn(t("I know who sings in all {0} whose source is gone", lost_.length), "ok", function () { vouch(lost_); }));
      var rows = d.rows.filter(function (r) { return (cls ? r.class === cls : r.class !== "no" || w) && (!w || r.title.toLowerCase().indexOf(w) >= 0); }), at = more ? list.querySelectorAll(".song").length : 0;
      if (!more) { list.textContent = ""; list.scrollTop = 0; }
      var here = {}, more_ = [];
      if (w && far.w.toLowerCase() === w) { d.rows.forEach(function (r) { here[r.take] = 1; }); more_ = far.rows.filter(function (r) { return !here[r.take]; }); }
      if (!rows.length && !more_.length) return put(list, h("div", { "class": "empty" }, t("Nothing here.")));
      rows.slice(at, most).forEach(function (r) { list.appendChild(one(r)); });
      if (most < rows.length || !more_.length || list.querySelector(".far")) return;
      list.appendChild(h("h4", { "class": "far" }, t("From the rest of the Library")));
      more_.forEach(function (r) { list.appendChild(stranger(r)); });
    }
    // «say that you have the right» is said beside every row it is asked of, those from the rest of the Library too (HERESY 3575)
    function byWord(r) { return r.why === "import" || r.why === "cover" || r.why === "cloned"; }
    function mayI(r, then) {
      return h("button", { "class": "b", onclick: function () {
        tell(post("take", { name: r.take, op: "rights", on: true }, [t("You have the right to broadcast this?"), t("You say that you may broadcast «{0}»: it is yours, or its owner lets you.", r.title), t("Yes, I may")]), t("It may go out now")).then(function (x) { if (x) then(); });
      } }, t("I have the right"));
    }
    function stranger(r) {                                 // a take that is on no list of this channel: one touch puts it on, and into the line
      function on(to, words) { tell(post("plan", { c: c.id, op: "add", take: r.take, to: to, tag: true }), words).then(function (x) { if (x) load(); lineSoon(true); }); }
      return h("div", { "class": "song" + (r.ok ? "" : " no") }, cover(r.cover ? art(r.take) : "", r.title, "cov"), h("div", {}, h("div", { "class": "nm" }, r.title), h("div", { "class": "wy" }, r.ok ? made(r.take) : said(r.say))), h("span"),
        h("span", { "class": "ends" }, h("button", { "class": "ib", title: t("Listen"), "aria-label": t("Listen") + ": " + r.title, onclick: function () { hearIt(r.take, r.title); } }, ico("play")), byWord(r) && mayI(r, function () { r.ok = true; r.why = r.say = ""; show(); }), r.ok && btn(t("Play it next"), "top", function () { on("next", t("On this channel now, and next in the line")); }), r.ok && h("button", { "class": "ib", title: t("To the end of the line"), "aria-label": t("To the end of the line"), onclick: function () { on("end", t("On this channel now, at the end of the line")); } }, ico("down"))));
    }
    function made(take_) { var m = /^(\d{4})(\d\d)(\d\d)-(\d\d)(\d\d)/.exec(take_); return m ? new Date(+m[1], m[2] - 1, +m[3], +m[4], +m[5]).toLocaleString(LANGS[lang][1], { dateStyle: "short", timeStyle: "short" }) : ""; }
    function day(r) {                                      // the same title twice: the hour each was made
      return S.songs.rows.filter(function (x) { return x.title === r.title; }).length > 1 ? made(r.take) : "";
    }
    function one(r) {
      var no = r.class === "no", words = no ? said(r.say) : join([t({ rest: "resting", wait: "being measured" }[r.class] || CLASS[r.class] || "regular"), ["gem", "fire", "star", "like", "in"].filter(function (k) { return r.marks.indexOf(k) >= 0; }).map(function (k) { return t(MARK[k]); })[0], day(r), r.n ? t("aired {0} time¦aired {0} times", r.n) : r.class === "wait" ? "" : t("never aired yet"), r.hearts ? t("{0} heart¦{0} hearts", r.hearts) : "", r.standin ? t("stand-in") : ""]);
      var again = function (p, w) { return tell(p, w).then(function (x) { if (x) load(); lineSoon(true); }); };
      return h("div", { "class": "song" + (no ? " no" : "") }, cover(r.cover ? art(r.take) : "", r.title, "cov"), h("div", {}, h("div", { "class": "nm" }, r.title), h("div", { "class": "wy" }, words)), h("span", { "class": "du mono" }, r.seconds ? mmss(r.seconds) : ""),
        h("span", { "class": "ends" }, r.why !== "gone" && r.why !== "no_audio" && r.why !== "damaged" && h("button", { "class": "ib", title: t("Listen"), "aria-label": t("Listen") + ": " + r.title, onclick: function () { if (r.kind === "interlude") hearQ(r); else hearIt(r.take, r.title); } }, ico("play")),
          (r.why === "ear" || r.why === "rejected") && h("button", { "class": "b", onclick: function () { verdict([r], "approved").then(function (x) { if (x) load(); }); } }, ico("ok"), t("Approve")), r.why === "ear" && h("button", { "class": "ib", title: t("Put it away"), "aria-label": t("Put it away"), onclick: function () { verdict([r], "rejected").then(function (x) { if (x) load(); }); } }, ico("x")),
          r.why === "parent" && h("button", { "class": "b", onclick: function () { vouch([r]); } }, t("I know who sings here")), !no && r.class !== "wait" && h("button", { "class": "ib", title: t("Play it next"), "aria-label": t("Play it next"), onclick: function () { again(post("plan", { c: c.id, op: "add", take: r.take, to: "next", jingle: r.kind === "jingle", interlude: r.kind === "interlude" }), t("It plays next")); } }, ico("top")),
          byWord(r) && mayI(r, function () { load(); lineSoon(true); }),
          h("button", { "class": "ib", title: t("More"), "aria-label": t("More"), onclick: function (e) {
            pop(e.currentTarget, [!no && { icon: "down", words: t("To the end of the line"), go: function () { again(post("plan", { c: c.id, op: "add", take: r.take, to: "end", jingle: r.kind === "jingle", interlude: r.kind === "interlude" }), t("At the end of the line")); } }, { icon: "why", words: t("Why this song"), go: function () { reasons(r.take, r.title); } },
              { icon: "pen", words: t("A title for the air"), go: function () { airTitle(r.take, r.title); } }, !no && { icon: "shield", words: r.standin ? t("Not a stand-in any more") : t("Make it a stand-in"), go: function () { again(post("take", { name: r.take, op: "reserve", on: !r.standin, c: c.id }), t("Saved")); } },
              (!no || r.why === "short") && { icon: "bell", words: r.kind === "jingle" ? t("Not a jingle: a song") : t("It is a jingle"), go: function () { again(post("take", { name: r.take, op: "jingle", on: r.kind !== "jingle", c: c.id }), t("Saved")); } }, (!no || r.why === "short") && r.kind !== "jingle" && { icon: "list", words: r.kind === "interlude" ? t("Another piece for the interlude") : t("Make an interlude of it"), go: function () { if (r.kind === "interlude") piece(r, "", load); else interlude(r, load); } },
              r.kind === "interlude" && { icon: "x", words: t("No interlude any more"), go: function () { again(post("take", { name: r.take, op: "interlude", on: false, c: c.id }), t("Saved")); } }, r.vouched && { icon: "x", words: t("Take my word back"), go: function () { again(post("take", { op: "vouch", names: [r.take], on: false }), t("Off the air until you say it again")); } }, "-",
              r.why === "out" ? { icon: "hp", words: t("Back on this channel"), go: function () { again(post("tag", { takes: [r.take], channel: c.id, to: "in" }), t("Saved")); } } : { icon: "ban", words: t("Never on this channel"), go: function () { again(post("take", { name: r.take, op: "never", c: c.id }), t("Off this channel")); } }]);
          } }, ico("dots"))));
    }
    function vouch(rows) {                                 // what a song was made from is gone: only the owner can know that no voice sings in it that may not go out
      tell(post("take", { op: "vouch", names: rows.map(function (r) { return r.take; }), on: true }, [t("Do you know who sings here?"), [rows.length > 1 ? t("What these {0} songs were made from is gone, so the Studio cannot know whose voice sings in them.", rows.length) : t("What «{0}» was made from is gone, so the Studio cannot know whose voice sings in it.", rows[0].title), t("Say yes only if you are sure that no voice sings there which may not be published. Your word is kept with its day; it falls if the song's recipe changes.")], t("Yes, I am sure")])).then(function (x) {
        if (!x) return;
        var still = Object.keys(x.still || {}), n = rows.length - still.length;
        toast(n ? t("{0} song may go out now¦{0} songs may go out now", n) : cap(said(x.still[still[0]].say)), !n);
        load(); lineSoon(true);
      });
    }
    function load() { return get("songs", { c: c.id }).then(function (d) { S.songs = d; show(); }).catch(function (e) { put(list, h("div", { "class": "empty" }, e.message)); }); }
    show();
    load();
  }

  // ------------------------------------------------------------------ the desk
  var saveT = {};
  function save(key, route, body, quiet) {                // a hand still writing is waited for
    clearTimeout(saveT[key]);
    saveT[key] = setTimeout(function () { tell(post(route, body()), quiet ? "" : t("Saved")); }, 500);
  }
  function setc(fields, words) { return tell(post("channel", { op: "set", c: S.c, fields: fields }), words === undefined ? t("Saved") : words); }
  function sets(fields, twice) { return tell(post("station", fields, twice), t("Saved")); }
  // a number typed by hand. HERESY 3575: an empty field is no number: it was read as the smallest one and saved; what stood there comes back
  function figure(e, was, lo, hi, go) {
    var raw = e.value.trim(), n = +raw;
    if (raw === "" || !isFinite(n)) { e.value = was; return; }
    n = Math.max(lo, Math.min(hi, n)); e.value = n;
    if (n !== +was) go(n);
  }
  function field(words, el) { return h("label", { "class": "f" }, h("span", {}, words), el); }
  function text(value, put_, a) { var e = h(a && a.rows ? "textarea" : "input", Object.assign(a && a.rows ? {} : { type: "text" }, a || {}, { value: value || "" })); e.addEventListener("change", function () { put_(e.value); }); return e; }
  function desk(force) {
    var c = chan(), box = $("desk"), k = S.conf;
    if (!c || busyIn(box) && !force) return;
    var a = colour(c.colour);
    box.dataset.c = a["data-c"]; box.style.cssText = a.style || "";
    if (!changed("desk", [S.tab, c.id, k, S.st.station, S.st.me, c.pool, c.dj, c.chain && [c.chain.kind, c.chain.in, c.chain.why], S.st.tower, S.st.feed, S.st.wall, S.chain && 1, c.on, c.waiting, c.send, S.numbers, S.log, S.pairing && S.pairing.code, S.nginx, S.token, S.reach, S.open], force)) return;
    var held = function (e) { return [e.id, e.tagName, e.getAttribute("aria-label") || e.textContent].join("|"); }, act = document.activeElement, hand = act && act !== document.body && box.contains(act) && !busyIn(box) ? held(act) : "";      // drawn anew under a keyboard's hand: the hand stays where it was
    var old = box.querySelector(".list"), top = old ? old.scrollTop : 0, body = h("div", { "class": "list" }, k ? { station: tabStation, host: tabHost, sound: tabSound, page: tabPage, more: tabMore }[S.tab](c, k) : null), vus = box.querySelector(".vus");
    if (!vus || S.sig.vus !== lang) { vus = h("div", { "class": "vus" }, needle("L"), needle("R")); S.sig.vus = lang; }
    put(box, [h("div", { "class": "tabs", role: "tablist" }, [["station", t("Channel")], ["host", t("Host")], ["sound", t("Sound")], ["page", t("Page")], ["more", t("More")]].map(function (x) {
      return h("button", { role: "tab", "aria-selected": S.tab === x[0] ? "true" : "false", onclick: function () { S.tab = x[0]; if (old) old.scrollTop = 0; desk(true); } }, x[1]);
    })), body, h("div", { "class": "stand" }, vus)]);
    body.scrollTop = top;
    if (hand) { act = Array.prototype.filter.call(box.querySelectorAll("button,a,summary"), function (e) { return held(e) === hand; })[0]; if (act) act.focus({ preventScroll: true }); }
  }
  // a part of the desk the hand was sent to: opened, and brought before the eye (HERESY 3575: it lay two windows further down, and the button seemed dead)
  function show_(id) { var e = $("fold-" + id); if (e) { e.scrollIntoView({ block: "start" }); e.focus({ preventScroll: true }); } }
  var COL = ["gold", "red", "blue", "green", "violet", "teal", "rose", "amber"], COLN = { gold: "Gold", red: "Red", blue: "Blue", green: "Green", violet: "Violet", teal: "Teal", rose: "Rose", amber: "Amber" };
  function swatches(now_, go) { return h("div", { "class": "sws" }, COL.map(function (x) { return h("button", { "data-c": x, "aria-pressed": now_ === x ? "true" : "false", title: t(COLN[x]), "aria-label": t(COLN[x]), onclick: function () { go(x); } }); })); }
  function marksChips(want, go) {
    return [["gem", "gem", t("Gems")], ["fire", "fire", t("Fires")], ["star", "star", t("Stars")], ["like", "up", t("Likes")]].map(function (m) {
      var on = want.indexOf(m[0]) >= 0;
      return h("button", { "class": "chip", "aria-pressed": on ? "true" : "false", onclick: function () { go(on ? want.filter(function (x) { return x !== m[0]; }) : want.concat([m[0]])); } }, ico(m[1]), m[2]);
    });
  }
  function refusedWords(by) {
    var W = { archived: t("archived"), "import": t("imported"), cover: t("covers"), blind: t("in blind listening"), hidden: t("hidden"), parent: t("source gone"), voice: t("a voice never published"), "private": t("a private name"), title: t("a private name"), down: t("disliked"), reading: t("readings"), damaged: t("damaged"), short: t("too short"), silence: t("breaks off and falls silent"), rejected: t("put away by your ear"), lora: t("with an adapter (LoRA)"), merge: t("by an IRA merge"), recipe: t("recipe does not read") };
    var out = {};
    Object.keys(by || {}).forEach(function (k) { var w = W[k] || k; if (k !== "out" && k !== "gone") out[w] = (out[w] || 0) + by[k]; });
    return Object.keys(out).map(function (w) { return w + " " + out[w].toLocaleString(LANGS[lang][1]); }).join(", ");
  }
  function counted(p, go) {
    var no = refusedWords(p.refused_by);
    return h("div", { "class": "count" }, h("b", {}, t("{0} different song¦{0} different songs", p.different || 0)), p.returns_min ? h("span", { "class": "sm" }, back(p)) : null,
      p.small && p.different ? h("span", { "class": "sm" }, t("Under twenty: they are simply shuffled, with gaps.")) : null, no && h("span", { "class": "sm" }, t("Kept off the air: {0}.", no)), go && h("div", { "class": "btns", style: "margin-top:6px" }, btn(t("Look through them"), "list", go)));
  }
  function tabStation(c, k) {
    var src = k.sources, mk = src.filter(function (s) { return s.kind === "marks"; })[0] || { kind: "marks", want: [], styles: [] }, lists = src.filter(function (s) { return s.kind === "workspace" || s.kind === "album"; });
    function sources(m, l) { return setc({ sources: [{ kind: "tagged" }, m].concat(l) }); }
    // HERESY 3575: how many songs these words leave, counted while they are typed; they are kept when the hand leaves the field
    var words = text((mk.styles || []).join(", "), function (v) { sources(Object.assign({}, mk, { styles: v.split(",").map(function (x) { return x.trim(); }).filter(Boolean) }), lists); }, { placeholder: t("psalm, worship, gospel") }), left_ = h("p", { "class": "sm", "aria-live": "polite", style: "margin-top:6px", id: "leaves" });
    words.addEventListener("input", function () {
      clearTimeout(S.countT);
      S.countT = setTimeout(function () {
        var turn = S.countN = (S.countN || 0) + 1;
        get("songs", { c: c.id, count: 1, want: (mk.want || []).join(","), styles: words.value.split(",").map(function (x) { return x.trim(); }).filter(Boolean).join(",") })
          .then(function (n) { if (turn === S.countN) left_.textContent = t("With these words: {0}", t("{0} different song¦{0} different songs", n.different)); }).catch(function () { });
      }, 350);
    });
    var st = S.st.station;
    return [field(t("The channel's name"), text(k.name, function (v) { if (v.trim()) setc({ name: v }); }, { maxlength: 60 })), field(t("A line under it"), text(k.line, function (v) { setc({ line: v }); }, { maxlength: 140, placeholder: t("songs of hope, day and night") })),
      field(t("What is it, and for whom?"), text(k.idea, function (v) { setc({ idea: v }); }, { rows: 4, placeholder: t("Songs of hope, warm and unhurried. Guitar, violin, a choir. Lighter by day, quieter by night.") })), h("p", { "class": "sm", style: "margin-top:6px" }, t("A note for yourself, or nothing for now: the songs are not chosen by it yet.")),
      h("div", { "class": "f" }, h("span", {}, t("Its colour")), swatches(k.colour, function (x) { setc({ colour: x }, ""); })),
      h("h4", {}, t("Which songs")), h("div", { "class": "sm" }, t("Those you tag with the headphones in the Librarian, always. And by your marks:")),
      h("div", { "class": "chips", style: "margin-top:10px" }, marksChips(mk.want || [], function (w) { sources(Object.assign({}, mk, { want: w }), lists); })),
      field(t("Only songs whose Style holds one of these words (empty: all)"), words), left_, h("p", { "class": "sm", style: "margin-top:6px" }, t("Write them as they stand in the songs' Style, mostly in English, with a comma between.")),
      h("div", { "class": "chips", style: "margin-top:12px" }, lists.map(function (s) {
        return h("button", { "class": "chip", "aria-pressed": "true", title: t("Take it out"), onclick: function () { sources(mk, lists.filter(function (x) { return x !== s; })); } }, ico(s.kind === "album" ? "star" : "list"), albumName(s), h("span", { "class": "x" }, "×"));
      }), h("button", { "class": "chip", onclick: function (e) { whole(e.currentTarget, function (s) { sources(mk, lists.concat([s])); }); } }, ico("plus"), t("A workspace or an album"))),
      counted(c.pool, songs),
      h("h4", {}, t("New songs")), h("div", { "class": "chips" }, [["own", t("The station's own wait for my ear")], ["new", t("Every new one waits")], ["none", t("Straight on the air")]].map(function (x) { return h("button", { "class": "chip", "aria-pressed": k.admit === x[0] ? "true" : "false", onclick: function () { if (k.admit !== x[0]) setc({ admit: x[0] }); } }, x[1]); })),
      h("p", { "class": "sm", style: "margin-top:8px" }, k.admit === "none" ? t("After the checks alone. For those who will not listen first.") : k.admit === "new" ? t("Whatever comes to this channel from now on, by a mark or a list. What you put on with the headphones you heard already.") : t("A song the Studio made for this channel by itself. What you marked goes out at once.")),
      c.waiting ? h("div", { "class": "btns" }, btn(t("Listen to them: {0}", c.waiting), "hp", tray, { "class": "b p" })) : null,
      h("h4", {}, t("The station")), field(t("Its name"), text(st.name, function (v) { sets({ name: v }); }, { maxlength: 80, placeholder: t("The name listeners see over all channels") })),
      row2(t("Start with the Studio"), t("After the machine starts, the channels that were on the air return by themselves."), st.autostart, function (v) { sets({ autostart: v }); }),
      row2(t("Archived songs too"), t("Marked songs that lie in an archived workspace may go out."), st.archived, function (v) { sets({ archived: v }); })];
  }
  function row2(words, small, on, go, off) { return h("div", { "class": "row" }, h("span", {}, words, small && h("small", {}, small)), sw(on, words, go, false, off ? { disabled: true } : null)); }
  function albumName(s) { if (s.kind === "workspace") return s.name; var a = ((S.lists || {}).albums || []).filter(function (x) { return x.id === s.id; })[0]; return a ? a.name : s.id; }
  function whole(at, go) {
    tell(S.lists ? Promise.resolve(S.lists) : get("lists")).then(function (l) {
      if (!l) return;
      S.lists = l;
      var f = h("input", { type: "search", placeholder: t("Find"), "aria-label": t("Find") }), box = h("div", { style: "max-height:46vh;overflow:auto;margin-top:8px" });
      function show() {
        var w = f.value.trim().toLowerCase(), rows = l.albums.map(function (a) { return { icon: "star", words: a.name, s: { kind: "album", id: a.id } }; }).concat(l.workspaces.map(function (x) { return { icon: "list", words: x, s: { kind: "workspace", name: x } }; })).filter(function (r) { return !w || r.words.toLowerCase().indexOf(w) >= 0; });
        put(box, rows.slice(0, 200).map(function (r) { return h("button", { role: "menuitem", onclick: function () { popShut(); go(r.s); } }, ico(r.icon), r.words); }));
        if (!rows.length) put(box, h("div", { "class": "empty" }, t("Nothing here.")));
      }
      f.addEventListener("input", show);
      show();
      pop(at, [f, box]);
      f.focus();
    });
  }

  // ---- the sound
  function needle(side) {                                // the scale of a real meter: 0 VU stands where the red begins
    var s = "", marks = [[-20, "20"], [-10, "10"], [-7, "7"], [-5, "5"], [-3, "3"], [-1, ""], [0, "0"], [1, ""], [2, ""], [3, "3"]];
    marks.forEach(function (m) {
      var a = (angle(m[0]) - 90) * Math.PI / 180, c = Math.cos(a), q = Math.sin(a), red = m[0] >= 0, k = red ? "var(--vu-red)" : "var(--vu-ink)";
      s += '<path d="M' + (100 + 80 * c).toFixed(1) + " " + (106 + 80 * q).toFixed(1) + "L" + (100 + 88 * c).toFixed(1) + " " + (106 + 88 * q).toFixed(1) + '" stroke="' + k + '" stroke-width="2.200"/>';
      if (m[1]) s += '<text x="' + (100 + 98 * c).toFixed(1) + '" y="' + (109 + 98 * q).toFixed(1) + '" text-anchor="middle" font-family="Tektur" font-size="9.500" fill="' + k + '">' + m[1] + "</text>";
    });
    function arc(a, b, r) { var p = function (x) { x = (x - 90) * Math.PI / 180; return (100 + r * Math.cos(x)).toFixed(1) + " " + (106 + r * Math.sin(x)).toFixed(1); }; return "M" + p(a) + "A" + r + " " + r + " 0 0 1 " + p(b); }
    var e = document.createElement("div");
    e.innerHTML = '<svg viewBox="0 0 200 112" role="img"><rect width="200" height="112" rx="6" fill="var(--vu)"/><path d="' + arc(angle(-20), angle(0), 80) + '" fill="none" stroke="var(--vu-ink)" stroke-width="1.200"/><path d="' + arc(angle(0), angle(3) + 1, 80) + '" fill="none" stroke="var(--vu-red)" stroke-width="5"/>' + s +
      '<g class="needle" data-side="' + side + '"><path d="M100 106V29" stroke="#1b1208" stroke-width="2.200"/></g><circle cx="100" cy="106" r="9" fill="#1b1208"/><text x="22" y="101" text-anchor="middle" font-family="Tektur" font-size="17" fill="var(--vu-ink)">' + side + '</text><circle class="pk" cx="181" cy="96" r="4.500"/></svg>';
    e.firstChild.setAttribute("aria-label", side === "L" ? t("Left needle") : t("Right needle"));
    return e.firstChild;
  }
  function angle(vu) { return -47 + 94 * Math.min(1.06, Math.pow(10, (vu - 3) / 20)); }
  var VU = { L: [0, 0], R: [0, 0], at: 0, raf: 0 };
  function level(m) { VU.L[1] = m[0]; VU.R[1] = m[1]; VU.at = performance.now(); VU.pk = m[2]; if (!VU.raf && document.querySelector(".needle")) VU.raf = requestAnimationFrame(swing); }
  function swing(ts) {                                     // a needle has a weight: some three tenths of a second to where it belongs
    var g = document.querySelectorAll(".needle"), dt = Math.min(0.1, (ts - (VU.ts || ts)) / 1000), still = true, dead = ts - VU.at > 600;
    VU.ts = ts;
    g.forEach(function (e) {
      var v = VU[e.dataset.side], want = dead ? 0 : Math.min(1.5, Math.pow(10, (v[1] + 14 - 3) / 20));
      v[0] += (want - v[0]) * (1 - Math.exp(-dt / 0.085));
      if (Math.abs(want - v[0]) > 0.003 || !dead) still = false;
      e.style.transform = "rotate(" + (-47 + 94 * Math.min(1.06, v[0])).toFixed(2) + "deg)";
    });
    document.querySelectorAll(".pk").forEach(function (e) { e.classList.toggle("hot", !dead && VU.pk > -1); });
    VU.raf = g.length && !still ? requestAnimationFrame(swing) : 0;
    if (!VU.raf) VU.ts = 0;
  }
  var CHAR = { tape: "Tape", console: "Console", tube: "Tube", transformer: "Transformer", vinyl: "Vinyl" };
  function tabSound(c, k) {
    var s = k.sound, on = s.chain, ch = c.chain || {};
    function chain(body) { S.sounding = true; desk(true); return tell(post("chain", Object.assign({ c: c.id }, body)), "").then(function (r) { S.sounding = false; S.confRev = -1; conf().then(function () { desk(true); }); return r; }); }
    if (!S.chain) get("chain").then(function (j) { S.chain = j; desk(true); }).catch(function () { });
    var g = s.gateway || {}, char = g.character || "tape", base = S.chain ? Object.assign({}, S.chain.common, S.chain.defaults[char]) : {}, val = function (x) { return g[x] !== undefined ? g[x] : base[x]; };
    var ranges = { drive_db: ["Drive", 0, 18, 0.5, " dB"], mix: ["How much of it", 0, 1, 0.05, "%"], wow: ["Wow", 0, 0.4, 0.01, ""], crackle: ["Crackle", 0, 1, 0.05, ""], sag: ["Sag", 0, 1, 0.05, ""] };
    function slider(x) {
      var d = ranges[x], v = val(x), show = function (n) { return d[4] === "%" ? Math.round(n * 100) + " %" : (+n).toFixed(d[3] < 0.1 ? 2 : 1).replace(/\.0$/, "") + d[4]; }, out = h("span", { "class": "mono" }, show(v));
      var e = h("input", { type: "range", min: d[1], max: d[2], step: d[3], value: v });
      e.addEventListener("input", function () { out.textContent = show(+e.value); });
      e.addEventListener("change", function () { var n = Object.assign({}, g); delete n.match_db; delete n.load; n[x] = +e.value; chain({ gateway: n }); });
      return h("label", { "class": "sl" }, h("span", {}, t(d[0])), out, e);
    }
    var body = [h("h4", {}, t("On the way out")),
      h("div", { "class": "seg" }, btn(t("Clean"), null, function () { chain({ chain: "off" }); }, { "aria-pressed": on === "off" ? "true" : "false", disabled: S.sounding }), btn(t("Digital Gateway"), "tube", function () { chain({ chain: "gateway" }); }, { "aria-pressed": on === "gateway" ? "true" : "false", disabled: S.sounding }),
        h("button", { "class": "b", disabled: true, title: t("Comes with the next stage") }, t("My hardware"))),
      h("p", { "class": "sm", style: "margin-top:12px" }, S.sounding ? t("The level is being matched on your own songs, so that only the colour changes.") : on === "off" ? t("The songs go out as they are, all at one loudness. No compressor, no limiter.") : ch.in ? t("It is in: what you hear is what listeners hear.") : ch.why ? cap(said(ch.why)) : c.up ? t("getting ready") : t("It comes in when the channel goes on the air.")),
      ch.why && !ch.in && on === "gateway" && btn(t("Try it again"), "deal", function () { chain({ again: true }); })];
    if (on === "gateway") body.push(h("div", { "class": "gwset" }, h("div", { "class": "chips" }, Object.keys(CHAR).map(function (x) { return h("button", { "class": "chip", "aria-pressed": char === x ? "true" : "false", disabled: S.sounding, onclick: function () { chain({ gateway: { character: x } }); } }, t(CHAR[x])); })),
      slider("drive_db"), slider("mix"), char === "tape" || char === "vinyl" ? slider("wow") : null, char === "vinyl" ? slider("crackle") : null, char === "tube" ? slider("sag") : null,
      h("p", { "class": "sm" }, t("If it ever falls behind or falls silent, the clean sound takes its place before anybody hears it."))));
    body.push(h("h4", {}, t("Loudness")), h("div", { "class": "sl" }, h("span", {}, t("Every song is brought to")), h("span", { "class": "mono" }, "−16 LUFS")), h("p", { "class": "sm" }, t("−16 is what internet radio is used to. Louder songs are only turned down.")),
      row2(t("A second stream, 192 kbit/s"), t("Finer sound for good loudspeakers, beside the usual 128."), S.st.station.stream.mp3_192, function (v) { sets({ stream: { mp3_192: v } }); }));
    return body;
  }

  // ---- the page for listeners
  function base() {
    var s = S.st, f = s.station.stream;
    if (f.feed.on && f.feed.url) return f.feed.url;
    return "http://" + (f.bind === "local" ? "127.0.0.1" : location.hostname === "localhost" || location.hostname === "127.0.0.1" ? s.address || location.hostname : location.hostname) + ":" + (s.tower.port || f.port);
  }
  function copy(text_) {
    var done = function () { toast(t("Copied")); };
    if (navigator.clipboard && window.isSecureContext) return navigator.clipboard.writeText(text_).then(done);
    var e = h("textarea", { value: text_, style: "position:fixed;opacity:0" });                   // over plain http a browser has no clipboard but this one
    document.body.appendChild(e); e.select(); document.execCommand("copy"); e.remove(); done();
  }
  function adr(u, a) { return h("div", { "class": "adr" }, h("code", { translate: "no" }, u), h("button", { "class": "ib", title: t("Copy"), "aria-label": t("Copy"), onclick: function () { copy(u); } }, ico("copy")), a); }
  function tabPage(c, k) {
    var st = S.st.station, p = st.page, f = st.stream, b = base(), pg = function (x) { return sets({ page: x }); }, d = p.donate, who = { local: t("This computer"), network: t("My network"), everybody: t("Everybody") };
    var bindWords = { local: t("Only this computer hears it."), network: t("Every device at home may listen; nobody from outside."), everybody: t("Whoever reaches this port may listen. The radio's part is walled in, so that nothing of the Studio is reached through it.") };
    function don(x) { return sets({ page: { donate: Object.assign({}, d, x) } }, [t("Change where gifts go?"), t("Listeners will see this address. Look at it once more: {0}", x.url || d.url || "—"), t("Yes, change it")]); }
    var port = h("input", { type: "number", min: 1024, max: 65535, value: f.port });
    port.addEventListener("change", function () { figure(port, f.port, 1024, 65535, function (v) { sets({ stream: { port: v } }, function (j) { return [t("Move the radio to port {0}?", String(v)), t("{0} listens now.¦{0} listen now.", j.listeners) + " " + t("Its addresses change: their sound stops, and every player needs the new one."), t("Move it")]; }); }); });
    var up = h("input", { type: "number", min: 1, max: 100000, step: 1, value: f.upload_mbit || "", placeholder: "20" });
    up.addEventListener("change", function () { if (up.validity.badInput) { up.value = f.upload_mbit || ""; return; } if (up.value.trim() === "") { if (f.upload_mbit) sets({ stream: { upload_mbit: null } }); return; } figure(up, f.upload_mbit || "", 0.1, 100000, function (v) { sets({ stream: { upload_mbit: v } }); }); });      // empty is an answer here: nobody knows the speed
    var far = f.bind === "local" && !S.st.me.local && !(f.feed.on && f.feed.url);       // HERESY 3546: from another device those addresses lead nowhere
    return [far ? h("p", { "class": "sm", style: "margin-top:0" }, t("Only the Studio's own machine hears it now. Choose «My network» below, and this device may listen too.")) : [h("div", { "class": "btns", style: "margin-top:0" }, h("a", { "class": "b p", href: b + "/" + c.id, target: "_blank", rel: "noopener noreferrer" }, ico("out"), t("Open the page")), btn(t("Copy the address for a player"), "copy", function () { copy(b + "/" + c.id + "/live.mp3"); }), phoneBtn(b, c, f)),
      h("h4", {}, t("The addresses")), h("div", { "class": "sm" }, t("The page")), adr(b + "/" + c.id), h("div", { "class": "sm", style: "margin-top:10px" }, t("The stream, for any radio player or a radio in the kitchen")), adr(b + "/" + c.id + "/live.mp3"),
      h("div", { "class": "btns" }, h("a", { "class": "b", href: b + "/" + c.id + "/listen.m3u" }, ".m3u"), h("a", { "class": "b", href: b + "/" + c.id + "/listen.pls" }, ".pls"))],
      h("h4", {}, t("Who may listen")), h("div", { "class": "seg" }, ["local", "network", "everybody"].map(function (x) {
        return btn(who[x], null, function () { if (f.bind !== x) sets({ stream: { bind: x } }, [t("Open the radio wider or narrower?"), [bindWords[x], S.st.tower.listeners ? t("{0} listens now.¦{0} listen now.", S.st.tower.listeners) + " " + t("Their sound stops for a second or two.") : ""].filter(Boolean), who[x]]); }, { "aria-pressed": f.bind === x ? "true" : "false", disabled: x === "everybody" && !S.st.wall });
      })), h("p", { "class": "sm", style: "margin-top:10px" }, far ? "" : bindWords[f.bind], !S.st.wall ? " " + t("This system cannot wall the radio in, so for everybody there is your own server, below.") : ""),
      h("div", { "class": "two" }, field(t("Port"), port), field(t("Upload speed of my internet, Mbit/s"), up)), h("p", { "class": "sm", style: "margin-top:8px" }, t("Up to {0} listener at once.¦Up to {0} listeners at once.", f.seats)),
      h("h4", {}, t("How it looks")), h("div", { "class": "looks" }, ["night", "day"].map(function (x) { return h("button", { "class": "look " + x, "aria-pressed": p.theme === x ? "true" : "false", onclick: function () { pg({ theme: x }); } }, h("i", {}, c.name), h("span", {}, x === "night" ? t("Night") : t("Day"))); })),
      h("div", { style: "height:10px" }),
      row2(t("Hearts"), t("Listeners give a heart; loved songs come oftener."), p.hearts, function (v) { pg({ hearts: v }); }), row2(t("The words of the song"), t("Listeners may open the lyrics."), p.words, function (v) { pg({ words: v }); }),
      row2(t("Show the style"), t("The style line a song was sung from goes to the public as it is written; the names of adapters, files and workspaces are left out."), p.style, function (v) { pg({ style: v }); }),
      row2(t("Show what comes next"), t("The names of the next songs, beside those just played. Nothing is promised: only what is mixed already stands there for certain."), p.upcoming !== false, function (v) { pg({ upcoming: v }); }),
      h("div", { "class": "f" }, h("span", {}, t("Show on the page how many listen")), h("div", { "class": "seg" }, [["three", t("From three up")], ["always", t("Always")], ["never", t("Never")]].map(function (x) { return btn(x[1], null, function () { if ((p.count || "three") !== x[0]) pg({ count: x[0] }); }, { "aria-pressed": (p.count || "three") === x[0] ? "true" : "false" }); }))),
      h("h4", {}, t("The songs' names")), c.pool.working ? [h("p", { "class": "sm" }, t("{0} song goes out under a working name, like «Gospel». Its own words can name it.¦{0} songs go out under working names, like «Gospel». Their own words can name them.", c.pool.working)), h("div", { "class": "btns" }, btn(t("Look at them"), "pen", callThem))] : h("p", { "class": "sm" }, t("Every song goes out under a name of its own.")),
      h("h4", {}, t("What strangers learn of you")), h("div", { "class": "sm" }, t("Your picture, for the page and for the lists")), logoRow(), field(t("How to reach you: a mail address or a page"), text(p.contact, function (v) { pg({ contact: v.trim() }); }, { maxlength: 200, placeholder: "radio@example.org" })),
      field(t("What plays when"), text(p.schedule, function (v) { pg({ schedule: v }); }, { rows: 2, maxlength: 1000, placeholder: t("Music day and night") })), field(t("What kind of music, in a few words of English"), text(k.genre, function (v) { setc({ genre: v }); }, { maxlength: 120, placeholder: "worship, folk, rock" })),
      h("div", { "class": "btns" }, btn(t("Be found"), "why", found, { "class": "b p" }), h("span", { "class": "sm" }, t("Where people and apps look for radio"))), h("div", { style: "height:14px" }),
      row2(t("Who sings, and where it was made"), t("Sung and played by the AI model {0}, made with Ruach Studio", /FTW/.test(st.model) ? "YuE2 FTW" : "YuE2"), p.credit, function (v) { pg({ credit: v }); }), row2(t("Say that the music is made with AI"), t("Said openly, it does no harm; hidden, it does."), p.ai_line, function (v) { pg({ ai_line: v }); }),
      h("h4", {}, t("A way to support you")), row2(t("A button for gifts"), t("Your own address: the Studio never puts its own in its place."), d.on, function (v) { if (v && !d.url) { toast(t("The address comes first"), true); return desk(true); } don({ on: v, url: d.url }); }),
      field(t("The address"), text(d.url, function (v) { don({ url: v.trim(), on: v.trim() ? d.on : false }); }, { type: "url", placeholder: "https://" })), field(t("The words on the button"), text(d.words, function (v) { don({ words: v }); }, { maxlength: 80, placeholder: t("Support us") })),
      counterRow(f), server(f), elsewhere(c, k)];
  }
  // HERESY 3583: the owner's counter of visits on the listeners' page. The lab reads the snippet and keeps its address, the website's number and the settings the service knows; what it understood stands under the field
  function counterRow(f) {
    var S_ = S.counter || (S.counter = { draft: "", why: "" }), n = S.st.station.counter, w = S.st.tower, e = h("textarea", { id: "counter", rows: 3, value: S_.draft, dir: "ltr", spellcheck: "false", autocomplete: "off", "class": "mono", placeholder: '<script defer src="https://umami.example.org/script.js" data-website-id="…"><\/script>' });
    var on = n && n.here && w.up && w.counter === n.host;
    function put_(v) {
      post("station", { page: { counter: v } }).then(function () { S.counter = null; toast(t("Saved")); }, function (x) { S_.why = v ? /^(data-|on[a-z]{3})/.test(x.message) ? x.message : cap(x.message) : ""; if (x.message && !v) toast(x.message, true); }).then(function () { desk(true); });
    }
    e.addEventListener("input", function () { S_.draft = e.value; if (S_.why) { S_.why = ""; put(why, ""); } });
    var why = h("p", { "class": "r", role: "alert", style: "margin-top:8px" }, S_.why);
    return [h("h4", {}, t("A counter of visits")), h("p", { "class": "sm" }, t("Umami and the like. Paste the snippet as the service gives it: what is kept is the script's address, the website's number and any other settings of the service. The listeners' page then says at its foot who counts; without a counter it asks no other site for anything.")),
      field(t("The snippet"), e), why, h("div", { "class": "btns", style: "margin-top:8px" }, btn(t("Save"), null, function () { var v = e.value.trim(); if (v) put_(v); else e.focus(); }, { "class": "b p" }), btn(t("Clear"), null, function () { S_.draft = e.value = ""; S_.why = ""; if (n) put_(""); else desk(true); })),
      n && h("div", { "class": "trouble", id: "counter-is", style: "border-inline-start-color:var(--" + (on ? "good" : "warn") + ")" }, h("b", {}, on ? t("It is on: {0}", n.service) : n.service + ": " + (!n.here ? said("a counter on this very computer counts only while this computer alone hears the radio") : w.up ? t("getting ready") : t("The listeners' page opens with the first channel on the air."))),
        h("span", {}, t("The script comes from {0}", FSI + n.host + PDI)), n.to !== n.host && h("span", {}, t("The counts go to {0}", FSI + n.to + PDI)), h("span", {}, t("The website's number there: {0}", FSI + n.id + PDI)),
        f.feed.on && h("span", {}, t("On your own server it is there too, once radio_tower.py and the folder public there are of this version of the Studio."))), h("div", { style: "height:14px" })];
  }
  // HERESY 3565: the listeners' page on the owner's phone, by its camera
  function phoneBtn(b, c, f) {
    var no = f.bind === "local" && !(f.feed.on && f.feed.url) ? t("Only this computer hears it now. Choose «My network» below first.") : "";
    return h("button", { "class": "b", disabled: !!no, title: no, onclick: function () {
      var u = b + "/" + c.id, pic = h("div", { "class": "qr" }), shut = veil(h("div", { "class": "dlg" }, h("h3", {}, t("On my phone")), h("p", {}, t("Point the phone's camera at it: the listeners' page opens.") + (/^https:/.test(u) ? "" : " " + t("The phone must be on the same network as this machine."))), pic, adr(u),
        h("div", { "class": "btns" }, btn(t("Done"), null, function () { shut(); }, { "class": "b p" }))));
      pic.innerHTML = window.RadioQR.svg(u);
    } }, ico("app"), t("On my phone"));
  }
  // songs under a working name, each with what its own words would call it: one touch gives the name, one takes it back, nothing is renamed by itself
  function callThem() {
    var c = chan(), list = h("div", { "class": "songs", tabindex: -1 }), shut = veil(h("div", { "class": "dlg wide" }, h("div", { "class": "lh" }, h("h3", {}, t("The songs' names")), h("button", { "class": "ib", style: "margin-inline-start:auto", "aria-label": t("Close"), onclick: function () { shut(); } }, ico("x"))),
      h("p", { "class": "sm" }, t("Listeners read these names. Touch the one you like; the take keeps its own name in the Library.")), h("div", { "class": "prehost" }), list), function () { pre(); }), done = {};
    pre();
    function name(r, w) { return tell(post("take", { name: r.take, op: "air_title", title: w })).then(function (x) { if (!x) return; if (w) done[r.take] = w; else delete done[r.take]; S.songs = null; lineSoon(true); show(); }); }
    var rows = null;
    function show() {
      if (!rows) return put(list, h("div", { "class": "empty" }, "…"));
      if (!rows.length) return put(list, h("div", { "class": "empty" }, t("Every song goes out under a name of its own.")));
      var top = list.scrollTop;
      put(list, rows.map(function (r) {
        var d = done[r.take];
        return h("div", { "class": "song call" }, cover(r.cover ? art(r.take) : "", r.title, "cov"), h("div", {}, h("div", { "class": "nm" }, d || r.title), d ? h("div", { "class": "wy" }, t("was: {0}", r.title)) : null),
          h("span", { "class": "ends names" }, d ? btn(t("Take it back"), "x", function () { name(r, ""); }) : [r.names.map(function (n) { return h("button", { "class": "chip", dir: "auto", title: { chorus: t("from the chorus"), often: t("a line that returns"), first: t("the first line") }[n.from], onclick: function () { name(r, n.name); } }, n.name); }),
            h("button", { "class": "chip dimx", onclick: function () { name(r, r.title); } }, t("Leave it"))]),
          h("span", { "class": "ends" }, h("button", { "class": "ib", title: t("Listen"), "aria-label": t("Listen") + ": " + r.title, onclick: function () { hearIt(r.take, r.title); } }, ico("play")), h("button", { "class": "ib", title: t("A name of my own"), "aria-label": t("A name of my own") + ": " + r.title, onclick: function () { asked(t("A name of my own"), "", d || (r.names[0] || {}).name || r.title, t("Save")).then(function (w) { if (w) name(r, w); }); } }, ico("pen"))));
      }));
      list.scrollTop = top;
    }
    show();
    get("names", { c: c.id }).then(function (j) { rows = j.rows; show(); }).catch(function (e) { put(list, h("div", { "class": "empty" }, e.message)); });
  }
  function elsewhere(c, k) {                               // the same sound to another station's Icecast; the other side never sees more than the sound and the titles
    var s = c.send || {}, own = k.send || {}, st_ = s.on ? s.up ? t("Your sound is there now") : cap(said(s.say)) || t("getting ready") : "", no = refusedWords(s.at_home_by);
    function put_(x, words) { x.c = c.id; return tell(post("send", x), words || t("Saved")); }
    function f(name, a) { return text(own[name], function (v) { var x = {}; x[name] = v.trim(); put_(x); }, a); }
    var pw = h("input", { type: "password", autocomplete: "new-password", placeholder: s.password ? t("One is kept here") : "", maxlength: 200 });
    pw.addEventListener("change", function () { if (pw.value) { put_({ password: pw.value }); pw.value = ""; } });
    return h("details", { open: !!S.open.elsewhere, ontoggle: function (e) { S.open.elsewhere = e.currentTarget.open; } }, h("summary", {}, t("To another station too")), h("div", { "class": "in" },
      h("p", { "class": "sm" }, t("Somebody carries your station further? Then «{0}» can go to his server as well: Icecast, AzuraCast and the like. He gives you these four things. Your own radio needs none of it.", c.name)),
      field(t("The address of his server"), f("url", { placeholder: "https://stream.example.org:8000", spellcheck: "false" })), h("div", { "class": "two" }, field(t("The place on it (mountpoint)"), f("mount", { placeholder: "/live", spellcheck: "false" })), field(t("The name"), f("user", { placeholder: "source", spellcheck: "false" }))),
      field(t("The password"), pw), field(t("Who stands before the titles there (empty: nobody)"), f("artist", { maxlength: 80 })),
      h("div", { "class": "f" }, h("span", {}, t("How fine")), h("div", { "class": "seg" }, [128, 192].map(function (x) { return btn(x + " kbit/s", null, function () { put_({ kbps: x }); }, { "aria-pressed": own.kbps === x ? "true" : "false" }); }))),
      row2(t("Send «{0}» there", c.name), st_, s.on, function (v) {
        tell(post("send", { c: c.id, on: v }, function (j) { return [t("Send «{0}» to another station?", c.name), [t("It will be heard there too, and there you answer for your songs yourself."), t("Songs made with an adapter (LoRA) or an IRA or IRAE merge stay at home, on your own air too while this is on."), t("Songs that go: {0}", j.songs) + (j.at_home ? ". " + t("Kept at home: {0}.", refusedWords(j.at_home_by)) : "")], t("Send it")]; }), v ? t("On its way there") : t("No longer sent"));
      }), s.on && s.at_home ? h("p", { "class": "sm" }, t("Kept at home: {0}.", no)) : null,
      h("div", { "class": "btns" }, btn(t("Try the line to it"), "ok", function () { tell(post("send/test", { c: c.id })).then(function (r) { if (r) toast(cap(said(r.say)), !r.ok); }); }))));
  }
  function server(f) {                                     // the edge: one's own rented server; the home machine calls out to it, nobody comes in
    var d = S.nginx || {}, dom = h("input", { type: "text", value: d.domain || (f.feed.url || "").replace(/^https?:\/\//, ""), placeholder: "radio.example.org", spellcheck: "false" });
    var twice = [t("Change where the sound goes?"), t("The station is sent to {0}.", f.feed.url || dom.value || "—"), t("Yes")];
    return h("details", { open: !!S.open.server, ontoggle: function (e) { S.open.server = e.currentTarget.open; } }, h("summary", { id: "fold-server" }, t("For the world: a server of your own")), h("div", { "class": "in" },
      h("p", { "class": "sm" }, t("A small rented server with nginx carries the listeners. This machine calls out to it; no door is opened at home, and if the line at home goes, the server plays the stand-ins.")),
      field(t("1. The server's name, as in DNS"), dom), h("div", { "class": "btns" }, btn(t("Make the files"), "pen", function () { tell(get("nginx", { domain: dom.value.trim(), where: "edge" })).then(function (r) { if (r) { S.nginx = Object.assign(r, { domain: dom.value.trim() }); desk(true); } }); })),
      d.conf && [h("p", { "class": "sm", style: "margin-top:12px" }, t("Everything for the server in one file; HOW.txt in it leads step by step:")), h("div", { "class": "btns", style: "margin-top:8px" }, h("a", { "class": "b p", href: url("edge.tar.gz", { domain: d.domain }) }, ico("down"), "ruach-radio-edge.tar.gz"), btn(t("Copy the nginx file"), "copy", function () { copy(d.conf); }))],
      h("div", { "class": "f" }, h("span", {}, t("2. The token: the server lets in only who knows it")), S.token ? [adr(S.token), h("span", { "class": "sm" }, t("Shown once. Put it on the server now."))] : h("div", { "class": "btns", style: "margin-top:4px" }, btn(S.st.feed.token ? t("A new token") : t("Make a token"), "key", function () {
        tell(post("feed", { "new": true })).then(function (r) { if (r) { S.token = r.token; desk(true); } });
      }), S.st.feed.token && h("span", { "class": "sm g" }, t("One is kept here")))),
      h("div", { "class": "f" }, h("span", {}, t("3. Send the station there")), h("div", { "class": "row" }, h("span", {}, f.feed.url || t("not yet")), sw(f.feed.on, t("Send the station there"), function (v) { var u = dom.value.trim(); tell(post("feed", { on: v, url: u && !/^https?:/.test(u) ? "https://" + u : u || f.feed.url }, twice), t("Saved")); })),
        h("div", { "class": "btns", style: "margin-top:4px" }, btn(t("Test the line to it"), "ok", function () { tell(post("feed/test", {})).then(function (r) { if (r) toast(cap(said(r.say)), !r.ok); }); }), btn(t("Look at it from outside"), "why", function () {
          var u = dom.value.trim(); tell(get("reach", { url: /^https?:/.test(u) ? u : "https://" + u })).then(function (r) { if (r) { S.reach = r; desk(true); } });
        }))), S.reach && h("div", { "class": "trouble" }, S.reach.danger.length ? h("b", { "class": "r" }, said(S.reach.say)) : h("b", {}, S.reach.ok ? t("Only the radio answers there. Good.") : t("It does not answer as it should yet:")), S.reach.rows.filter(function (r) { return !r.ok; }).map(function (r) { return h("span", { "class": "mono" }, r.path + "  " + (r.code || said(r.say))); }))));
  }

  // ---- the host (HERESY 3566): a voice between the songs. Nothing has to be set before he sounds right; what is missing is said before the switch
  var hostEar = new Audio();
  hostEar.addEventListener("ended", function () { desk(true); });
  function hostLook(c, k) {                               // asked for when the page of the host is open and something of his changed
    var key = JSON.stringify([c.id, k.dj, c.dj, S.st.station.limits]);
    if (S.hostKey === key || !S.st.me.key) return;
    S.hostKey = key;
    var turn = S.hostTurn;                                // an answer asked for before the hand's last order tells of the past
    get("dj", { c: c.id }).then(function (j) { if (turn !== S.hostTurn) { S.hostKey = ""; return desk(true); } if (S.c === c.id) { S.host = Object.assign(j, { c: c.id }); desk(true); } }).catch(function () { S.hostKey = ""; });
  }
  function langName(l) { try { return cap(new Intl.DisplayNames([LANGS[lang][1]], { type: "language" }).of(l)); } catch (e) { return (LANGS[l] || [l])[0]; } }
  function voiceName(v) {
    var m = /·\s*(low|middle|high)\s*$/.exec(v.name);
    return v.kind === "stock" && m ? join([langName(v.lang), t({ low: "low voice", middle: "middle voice", high: "high voice" }[m[1]])]) : v.name;
  }
  function choice(words, value, items) {                  // a field whose values stand in a list over the page
    return h("div", { "class": "f" }, h("span", {}, words), h("button", { "class": "b", style: "justify-content:space-between", "aria-haspopup": "menu", "aria-label": words + ": " + value, onclick: function (e) { pop(e.currentTarget, items()); } }, value, ico("chev")));
  }
  var UNSAID = { ear: "Whisper heard other words", file: "its sound could not be read", sound: "its sound could not be read", place: "the songs round it changed" };
  function tabHost(c, k) {
    if (!S.st.me.key) return [h("h4", {}, t("Host")), h("p", { "class": "sm" }, t("This device only looks. To command the station it needs the key, once.")), h("div", { "class": "btns" }, btn(t("Take the key"), "key", pair))];
    hostLook(c, k);
    var H = S.host && S.host.c === c.id ? S.host : null;
    if (!H) return [h("h4", {}, t("Host")), h("div", { "class": "empty" }, "…")];
    var d = H.dj, st = c.dj || {}, why = H.may, ear_ = st.ear || {}, plays = !hostEar.paused;
    function set(f, w) {                                  // seen at once under the hand; what the lab refuses comes back with the next look
      S.hostTurn = (S.hostTurn || 0) + 1;
      Object.assign(d, f); desk(true);
      return setc({ dj: f }, w).then(function (r) { S.hostTurn++; S.hostKey = ""; desk(true); return r; });
    }
    function pick_(on, words, go, a) { return h("button", Object.assign({ "class": "chip", "aria-pressed": on ? "true" : "false", onclick: go }, a || {}), words); }
    var say = !d.on ? "" : st.making ? t("The Narrator reads his next words.") : st.say ? cap(said(st.say)) + (/[.!?]$/.test(said(st.say)) ? "" : ".") : !c.up ? t("He speaks when the channel is on the air.") : st.next ? t("He speaks next at about {0}.", hhmm(st.next)) : t("His first words come in a quarter of an hour: they are made ahead.");
    var stock = H.voices.filter(function (v) { return v.kind === "stock"; }), other = H.voices.filter(function (v) { return v.kind !== "stock"; }), mine = H.voices.filter(function (v) { return v.id === H.now.voice; })[0], two = H.voices.filter(function (v) { return v.id === H.now.also_voice; })[0];
    var off = why || (!H.narrator.ok && H.narrator.say) || "";
    return [h("h4", {}, t("Host")),
      row2(t("A host speaks between the songs"), t("Two or three times an hour, a sentence or two: the song just heard, the one to come, the hour. Without him the channel is music alone."), d.on, function (v) { set({ on: v }); }, !!why && !d.on),
      why ? h("div", { "class": "trouble" }, cap(said(why))) : !d.on && H.narrator.say && H.narrator.ever ? h("p", { "class": "sm", style: "margin-top:8px" }, cap(said(H.narrator.say)) + ".") : null,
      say ? h("p", { "class": "sm", style: "margin-top:8px" }, say) : null,
      h("div", { "class": "btns" }, btn(ear_.state === "making" ? t("He is reading…") : t("Hear him"), "vol", function () { tell(post("dj", { c: c.id, op: "hear" }), t("A minute or two, and it is here. Only you hear it.")); }, { "class": "b p", disabled: ear_.state === "making" || !!off, title: off ? cap(said(off)) : t("One link made now, for your ear alone") }),
        ear_.state === "ready" ? btn(plays ? t("Stop") : t("Play"), plays ? "pause" : "play", function () {
          if (!hostEar.paused) { hostEar.pause(); return desk(true); }
          hostEar.src = url("dj/ear", { c: c.id, k: ear_.key }); hostEar.volume = ear.volume; sink(hostEar, "pre", true).then(function () { return hostEar.play(); }).then(function () { desk(true); }).catch(function () { });
        }) : null),
      ear_.text ? h("p", { "class": "sm", dir: "auto", style: "margin-top:8px" }, ear_.text) : null, ear_.state === "failed" ? h("div", { "class": "trouble" }, cap(said(ear_.say))) : null,
      field(t("The host's name"), text(d.name, function (v) { set({ name: v }); }, { maxlength: 40, placeholder: H.now.name })),
      choice(t("The language he speaks"), d.lang ? LANGS[d.lang][0] : t("As the songs: {0}", LANGS[H.now.lang][0]), function () {
        return [{ icon: "why", words: t("As most of the songs"), go: function () { set({ lang: "" }); } }, "-"].concat(Object.keys(LANGS).map(function (l) { return { icon: d.lang === l ? "ok" : "vol", words: LANGS[l][0], go: function () { set({ lang: l, voice: "" }); } }; }));
      }),
      choice(t("His voice"), mine ? voiceName(mine) : t("This voice is not in the Studio"), function () {
        return stock.concat(d.own_voice ? other : []).map(function (v) { return { icon: v.id === H.now.voice ? "ok" : "vol", words: voiceName(v), go: function () { set(d.own_voice ? { voice: v.id, own_voice: true } : { voice: v.id }); } }; });
      }),
      choice(t("A second language, by turns"), d.also ? LANGS[d.also][0] : t("None"), function () {                                          // HERESY 3581
        return [{ icon: d.also ? "dots" : "ok", words: t("None"), go: function () { set({ also: "" }); } }, "-"].concat(Object.keys(LANGS).filter(function (l) { return l !== H.now.lang; }).map(function (l) { return { icon: d.also === l ? "ok" : "vol", words: LANGS[l][0], go: function () { set({ also: l, also_voice: "", also_name: "" }); } }; }));
      }),
      H.now.also ? [field(t("His name in it"), text(d.also_name, function (v) { set({ also_name: v }); }, { maxlength: 40, placeholder: H.now.also_name })),
        choice(t("His voice in it"), two ? voiceName(two) : t("This voice is not in the Studio"), function () {
          return stock.concat(d.own_voice ? other : []).map(function (v) { return { icon: v.id === H.now.also_voice ? "ok" : "vol", words: voiceName(v), go: function () { set(d.own_voice ? { also_voice: v.id, own_voice: true } : { also_voice: v.id }); } }; });
        }), h("p", { "class": "sm", style: "margin-top:6px" }, t("A title written in other letters than this language's he leaves out."))] : null,
      other.length ? row2(t("Voices of your own too"), t("You say that you may use them on the air: your own voice, or that of one who agreed."), d.own_voice, function (v) { set(v ? { own_voice: true } : { own_voice: false, voice: "", also_voice: "" }); }) : null,
      field(t("His character, in a line"), text(d.character, function (v) { set({ character: v }); }, { maxlength: 300, placeholder: t("warm, unhurried, a little humour") })), h("p", { "class": "sm", style: "margin-top:6px" }, H.writer.ok ? t("The writer follows it; the ready phrases stay as they are.") : t("Only a writer follows it, and none is at hand now: the ready phrases stay as they are.")),
      h("h4", {}, t("How often he speaks")), h("div", { "class": "chips" }, [["rarely", t("Rarely")], ["shipped", t("Two or three times an hour")], ["often", t("Often")]].map(function (x) { return pick_(d.often === x[0], x[1], function () { if (d.often !== x[0]) set({ often: x[0] }); }); })),
      h("h4", {}, t("What he may talk about")), h("div", { "class": "chips" }, [["heard", t("the song just heard")], ["next", t("the one to come")], ["hour", t("the hour")], ["station", t("the station")], ["words", t("a line of the song's words")], ["greet", t("those who are awake")]].map(function (x) {
        var on = d.about.indexOf(x[0]) >= 0; return pick_(on, x[1], function () { set({ about: on ? d.about.filter(function (y) { return y !== x[0]; }) : d.about.concat([x[0]]) }); });
      })), h("p", { "class": "sm", style: "margin-top:8px" }, t("He invents nothing: no weather, no news, no names. Once an hour he says that the songs are made with AI in Ruach Studio.")),
      fold("said", t("What he said"), function () {
        return H.said.length ? h("table", { "class": "tab" }, H.said.slice(0, 60).map(function (r) {
          var live = r.state === "voiced" || r.state === "text";
          return h("tr", {}, h("td", { "class": "mono" }, hhmm(r.at)), h("td", { style: "text-align:start" }, h("div", { dir: "auto" }, r.text), h("div", { "class": "dimx" }, r.state === "struck" ? t("struck by you") : r.state === "dropped" ? cap(t("left unsaid")) + ": " + t(UNSAID[r.why] || UNSAID.place) : live ? t("still to come") : join([r.after, r.before]))),
            h("td", {}, r.state !== "struck" && h("button", { "class": "ib", title: t("Never say this again"), "aria-label": t("Never say this again"), onclick: function () { tell(post("dj", { c: c.id, op: "strike", id: r.id }).then(function () { S.hostKey = ""; }), t("He will not say it again")); } }, ico("x"))));
        })) : h("div", { "class": "empty" }, t("Nothing has been said yet."));
      }),
      fold("hostmore", t("Who writes his words, where he reads"), function () {
        var money = h("input", { type: "number", min: 0, max: 100, step: 0.05, value: H.money.day });
        money.addEventListener("change", function () { figure(money, H.money.day, 0, 100, function (v) { sets({ limits: { money_day: v } }); }); });
        return [h("div", { "class": "chips" }, [["own", t("The Studio's own writer")], ["none", t("Phrases written beforehand")], ["cloud", t("A writer in the cloud")]].map(function (x) { return pick_(d.writer === x[0], x[1], function () { set({ writer: x[0] }); }); })),
          h("p", { "class": "sm", style: "margin-top:8px" }, H.writer.say ? cap(said(H.writer.say)) + "." : d.writer === "cloud" ? t("The titles and some words of your songs go to OpenRouter.") : t("It writes on this machine; when it does not manage, the ready phrases speak.")),
          d.writer === "cloud" ? h("label", { "class": "row" }, h("span", {}, t("Dollars a day at most"), h("small", {}, t("Spent today: {0}", H.money.spent))), money) : null,
          choice(t("The card he reads on"), d.card === "auto" ? t("Whichever is free") : d.card === "cpu" ? t("The processor, slowly") : (H.cards.filter(function (x) { return x.index === d.card; })[0] || { name: "?" }).name, function () {
            return [{ icon: d.card === "auto" ? "ok" : "why", words: t("Whichever is free"), go: function () { set({ card: "auto" }); } }].concat(H.cards.map(function (x) { return { icon: d.card === x.index ? "ok" : "tube", words: x.name, go: function () { set({ card: x.index }); } }; }), [{ icon: d.card === "cpu" ? "ok" : "tube", words: t("The processor, slowly"), go: function () { set({ card: "cpu" }); } }]);
          }), h("p", { "class": "sm", style: "margin-top:8px" }, t("He reads half an hour ahead, and only when the Studio does nothing for you."))];
      })];
  }

  // ---- more
  function fold(id, words, body) { return h("details", { open: !!S.open[id], ontoggle: function (e) { var o = e.currentTarget.open; if (o !== !!S.open[id]) { S.open[id] = o; if (o) desk(true); } } }, h("summary", {}, words), S.open[id] ? h("div", { "class": "in" }, body()) : null); }
  function tabMore(c, k) {
    var r = k.rules, num = function (words, small, v, lo, hi, go) { var e = h("input", { type: "number", min: lo, max: hi, value: v }); e.addEventListener("change", function () { figure(e, v, lo, hi, go); }); return h("label", { "class": "row" }, h("span", {}, words, small && h("small", {}, small)), e); };
    return [fold("clock", t("The clock"), function () {
      var parts = k.clock.parts || [];
      return [h("p", { "class": "sm" }, t("This list repeats round the hour and alone decides how often anything comes. A class that is empty gives its place to the regular ones.")), slots(k.clock.default, function (v) { setc({ clock: { "default": v } }); }),
        parts.map(function (p, i) {
          var a = h("input", { type: "time", value: p.from }), b = h("input", { type: "time", value: p.to }), all = function (q) { return setc({ clock: { parts: q } }); }, chg = function () { all(parts.map(function (x, j) { return j === i ? Object.assign({}, x, { from: a.value, to: b.value }) : x; })); };
          a.addEventListener("change", chg); b.addEventListener("change", chg);
          return h("div", { "class": "count" }, h("div", { "class": "two" }, field(t("From"), a), field(t("To"), b)), slots(p.clock && p.clock.length ? p.clock : k.clock.default, function (v) { all(parts.map(function (x, j) { return j === i ? Object.assign({}, x, { clock: v }) : x; })); }), h("div", { "class": "btns" }, btn(t("Take this part of the day out"), "x", function () { all(parts.filter(function (x, j) { return j !== i; })); })));
        }), h("div", { "class": "btns" }, btn(t("Another list for a part of the day"), "plus", function () { setc({ clock: { parts: parts.concat([{ from: "22:00", to: "06:00", days: "all", idea: "", clock: k.clock.default }]) } }); }))];
    }), fold("rota", t("How often a song returns"), function () {
      return [num(t("An interlude after so many songs"), t("0: none. Half a minute to a minute with nobody singing. Make one of a song in the songs' window, under its three dots."), (k.interlude || {}).every || 0, 0, 50, function (v) { setc({ interlude: { every: v } }); }), num(t("The same title, minutes"), t("With few songs all gaps shrink by themselves."), r.title_gap_min, 0, 1440, function (v) { setc({ rules: { title_gap_min: v } }); }), num(t("The same hit, minutes"), "", r.hit_gap_min, 0, 1440, function (v) { setc({ rules: { hit_gap_min: v } }); }),
        num(t("Other versions of a song, minutes"), "", r.family_gap_min, 0, 1440, function (v) { setc({ rules: { family_gap_min: v } }); }), num(t("Voices of one kind in a row"), t("Then a man's voice follows a woman's, or the other way."), r.voice_run_max, 1, 50, function (v) { setc({ rules: { voice_run_max: v } }); }),
        num(t("Airings of a new song"), t("Then your marks and the listeners decide whether it stays."), k.new.airings, 1, 50, function (v) { setc({ "new": { airings: v } }); }), num(t("Stand-ins"), t("Forty-five carry a night alone."), k.reserve.want || 12, 1, 48, function (v) { setc({ reserve: { want: v } }); })];
    }), fold("numbers", t("Numbers"), function () {
      if (!S.numbers || S.numbers.c !== c.id) { get("numbers", { c: c.id, days: 14 }).then(function (n) { n.c = c.id; S.numbers = n; desk(true); }).catch(function () { }); return h("div", { "class": "empty" }, "…"); }
      var n = S.numbers;
      return [h("p", { "class": "sm" }, t("Sums alone: nobody's name or address is kept.")), n.days.length ? h("div", { "class": "scroll" }, h("table", { "class": "tab" }, h("tr", {}, [t("Day"), t("Songs"), t("Hours heard"), t("Most at once"), t("Hearts"), t("To the end")].map(function (w) { return h("th", {}, w); })),
        n.days.slice().reverse().map(function (d) { return h("tr", {}, h("td", {}, new Date(d.day + "T12:00").toLocaleDateString(LANGS[lang][1], { day: "numeric", month: "short" })), [d.songs, d.heard_h, d.peak, d.hearts].map(function (v) { return h("td", {}, v.toLocaleString(LANGS[lang][1])); }), h("td", {}, d.kept === null ? "—" : d.kept + " %")); }))) : h("div", { "class": "empty" }, t("Nothing has sounded yet.")),
        n.top.length ? [h("div", { "class": "sm", style: "margin-top:16px" }, t("The most loved")), h("table", { "class": "tab" }, n.top.slice(0, 8).map(function (x) { return h("tr", {}, h("td", {}, x.title), h("td", {}, x.hearts ? "♥ " + x.hearts : ""), h("td", {}, t("{0} time¦{0} times", x.n))); }))] : null];
    }), fold("log", t("What sounded"), function () {
      if (!S.log || S.log.c !== c.id) { get("log", { c: c.id }).then(function (n) { n.c = c.id; S.log = n; desk(true); }).catch(function () { }); return h("div", { "class": "empty" }, "…"); }
      return [h("div", { "class": "btns", style: "margin-top:0" }, h("a", { "class": "b", href: url("log", { c: c.id, csv: 1 }) }, ico("down"), "CSV"), btn(t("Look again"), "deal", function () { S.log = null; desk(true); })), h("p", { "class": "sm", style: "margin-top:8px" }, t("Some countries ask a station what it played: the CSV is that list.")),
        S.log.rows.length ? h("table", { "class": "tab" }, S.log.rows.slice(-40).reverse().map(function (x) { return h("tr", {}, h("td", { "class": "mono" }, hhmm(x.at)), h("td", { style: "text-align:start" }, x.kind === "back" ? t("Back in a moment") : atMic(x), h("div", { "class": "dimx" }, x.kind === "back" ? why(x) : how(x))), h("td", {}, mmss(x.seconds))); })) : h("div", { "class": "empty" }, t("Nothing has sounded yet."))];
    }), fold("devices", t("Devices"), function () {
      if (!S.st.me.local) return h("p", { "class": "sm" }, S.st.me.key ? t("This device has the key. New devices are let in on the Studio's own machine.") : t("This device only looks. To command the station it needs the key, once."));
      return [h("p", { "class": "sm" }, t("The Studio's own machine needs no key. Another device types six digits once.")), S.pairing ? [h("div", { "class": "code" }, S.pairing.code), h("p", { "class": "sm", style: "text-align:center" }, t("Good for five minutes and for one device."))] : null,
        h("div", { "class": "btns" }, btn(t("Let a device in"), "key", function () { tell(get("pair")).then(function (p) { if (p) { S.pairing = p; desk(true); setTimeout(function () { S.pairing = null; desk(true); }, p.seconds * 1000); } }); }), btn(t("Take every key back"), "x", function () {
          sure(t("Take every key back?"), t("Every device but this machine will need six new digits."), t("Take every key back")).then(function (ok) { if (ok) tell(post("forget", {}), t("Done")); });
        }))];
    }), fold("later", t("What comes next"), function () { return [[t("New songs by themselves"), t("The author writes them from the channel's idea, the Musician sings them, and they wait for your ear.")], [t("Your own hardware"), t("A lamp compressor or a tape machine on the way out.")], [t("Lists that take a station by themselves"), t("radio-browser.info and Icecast's own list, at one press.")]].map(function (x) { return h("div", { "class": "row" }, h("span", {}, x[0], h("small", {}, x[1]))); }); }),
      h("div", { "class": "btns", style: "margin-top:22px" }, btn(t("Close this channel for good"), "x", function () {
        if (c.on || c.up) return toast(t("It is on the air: switch it off first"), true);
        sure(t("Close «{0}» for good?", c.name), t("Its settings and its log are laid aside on the disk; no song is deleted."), t("Close it")).then(function (ok) { if (ok) tell(post("channel", { op: "remove", c: c.id }), t("Done")); });
      }))];
  }
  function slots(list, go) {
    var names = ["hit", "regular", "new", "gold", "jingle", "interlude", "link"];
    return h("div", { "class": "clock", style: "margin-top:12px" }, list.map(function (s, i) { return h("span", { "class": "slot", "data-s": s, title: s === "link" ? t("With this in the list the host may speak in these hours; how often, he is told under Host") : null }, t(CLASS[s] || s), h("button", { "aria-label": t("Out of the line"), onclick: function () { go(list.filter(function (x, j) { return j !== i; })); } }, "×")); }),
      h("button", { "class": "chip", onclick: function (e) { pop(e.currentTarget, names.map(function (n) { return { icon: "plus", words: cap(t(CLASS[n])), go: function () { go(list.concat([n])); } }; })); } }, ico("plus"), t("Add")));
  }

  // ------------------------------------------------------------------ the foot: the owner's own ears
  var ear = $("ear"), again = 0, tries = 0, wave = {}, moved = 0, lastT = 0;
  ear.volume = Math.max(0, Math.min(1, +(kept("radio.vol") || 0.9)));
  function hear(on) {
    clearTimeout(again);
    S.play = on;
    if (on) { sink(ear, "air", true); moved = Date.now(); lastT = 0; ear.src = url("monitor.mp3", { c: S.c, t: Date.now() }); var p = ear.play(); if (p && p.catch) p.catch(function (e) { if (e.name === "NotAllowedError") hear(false); }); } else { ear.removeAttribute("src"); ear.load(); tries = 0; }
    foot(true);
  }
  function broke() { if (!S.play) return; clearTimeout(again); again = setTimeout(function () { if (S.play) hear(true); }, Math.min(15, 0.7 * Math.pow(2, tries++)) * 1000); foot(true); }
  ear.addEventListener("error", function () { if (ear.getAttribute("src")) broke(); });
  ear.addEventListener("ended", broke);
  ear.addEventListener("playing", function () { tries = 0; moved = Date.now(); foot(true); });
  ear.addEventListener("timeupdate", function () { if (ear.currentTime !== lastT) { lastT = ear.currentTime; moved = Date.now(); } });
  setInterval(function () { if (S.play && Date.now() - moved > 9000) { moved = Date.now(); broke(); } }, 1000);

  function foot(force) {
    var c = chan();
    if (!c || S.make) return;
    var n = c.now, w = n && n.take && wave[n.take], a = colour(c.colour);
    if (n && n.take && !(n.take in wave)) { wave[n.take] = null; get("wave", { take: n.take }).then(function (j) { wave[n.take] = j.peaks; foot(); }).catch(function () { }); }
    if (!changed("foot", [c.id, c.up, n && n.id, !!w, S.play, ear.readyState > 2], force)) return tick();
    $("foot").dataset.c = a["data-c"]; $("foot").style.cssText = a.style || "";
    var shape = h("div", { "class": "wv", "aria-hidden": "true" });
    if (w) {
      var up = "", dn = "", N = w.length;
      for (var i = 0; i < N; i++) { var y = Math.max(1.5, w[i] * .3); up += (i ? " " : "") + i + "," + (32 - y).toFixed(1); dn = i + "," + (32 + y).toFixed(1) + " " + dn; }
      shape.innerHTML = '<svg viewBox="0 0 ' + (N - 1) + ' 64" preserveAspectRatio="none"><polygon points="' + up + " " + dn + '" fill="currentColor"/></svg><i class="cur" id="cur"></i>';
    } else add(shape, h("div", { "class": "m sm" }, c.up ? "" : t("Off the air")));
    var vol = h("input", { type: "range", min: 0, max: 1, step: .01, value: ear.volume, "aria-label": t("How loud here") });
    vol.addEventListener("input", function () { ear.volume = +vol.value; loud(); keep("radio.vol", vol.value); });
    loud();
    put($("foot"), [h("div", { "class": "ears" }, h("button", { "class": "pb" + (S.play && ear.readyState < 3 ? " wait" : ""), disabled: !c.up && !S.play, title: S.play ? t("Stop listening here") : t("Listen here"), "aria-label": S.play ? t("Stop listening here") : t("Listen here"), onclick: function () { hear(!S.play); } }, ico(S.play ? "pause" : "play", "f")), h("span", { "class": "sm", "aria-hidden": "true" }, S.play ? t("Stop listening here") : t("Listen here"))),
      shape, h("div", { "class": "side vol" }, outBtn(), ico("vol"), vol, h("span", { "class": "time", id: "time" }))]);
    if (innerWidth < 760) $("foot").lastElementChild.className = "side";
    tick();
  }
  function tick() {                                         // only what a second changes
    var c = chan(), n = c && c.now;
    if (!c) return;
    if (n) {
      var pos = Math.max(0, Math.min(n.seconds, now() - n.at)), e = $("left");
      if (e) e.textContent = t("{0} left.", mmss(n.seconds - pos));
      if ($("time")) $("time").textContent = mmss(pos) + " / " + mmss(n.seconds);
      if ($("cur")) $("cur").style.left = (100 * pos / Math.max(1, n.seconds)).toFixed(2) + "%";
    } else if ($("time")) $("time").textContent = "";
    if ($("since") && c.since) $("since").textContent = span((now() - c.since) / 60);
  }
  setInterval(function () { if (!document.hidden) tick(); }, 500);

  // ------------------------------------------------------------------ the owner's ear before the air: a song, a piece of it or a joint, heard here and nowhere else
  // One player, drawn where the hand is: over the foot, or in the window that lies over the page. The sound may go to another output than the air's (setSinkId).
  var taste = $("taste"), OUTK = { pre: "radio.out.pre", air: "radio.out.air" }, JUMP = { beginning: "Beginning", "first word": "First word", chorus: "Chorus", strongest: "Strongest place", end: "End" };
  function outOf(which) { try { return JSON.parse(kept(OUTK[which]) || "null") || { id: "", label: "" }; } catch (e) { return { id: "", label: "" }; } }
  function sink(el, which, loud) {
    var o = outOf(which);
    if (!el.setSinkId || el.sinkId === o.id) return Promise.resolve(true);
    return el.setSinkId(o.id).then(function () { return true; }, function () {              // unplugged: the system's own output takes it, and it is said once
      if (loud) toast(t("«{0}» is not there now: it sounds where this computer plays everything.", o.label || "?"), true);
      return el.setSinkId("").then(function () { return false; }, function () { return false; });
    });
  }
  function apart() { return !!taste.setSinkId && taste.sinkId !== ear.sinkId; }
  function hush() { var m = !taste.paused && !!taste.getAttribute("src") && !apart(); if (ear.muted !== m) { ear.muted = m; pre(true); } }
  function hearIt(take_, title, o) {                      // o: {from, to} a piece · {before: {take, title, kind}} the joint with the song before it · {row, rows} from the tray
    o = o || {};
    if (!S.st.me.key) return pair().then(function (ok) { if (ok) hearIt(take_, title, o); });      // a guest of the house looks; the ear before the air is the owner's
    var p = S.pre = { take: take_, title: title, from: o.from, to: o.to, before: o.before, row: o.row, id: Date.now(), look: null, at: 0 };
    taste.src = o.before ? url("hear", { take: o.before.take, next: take_, c: S.c, piece: o.kind === "interlude" ? take_ : o.before.kind === "interlude" ? o.before.take : "" }) : url("hear", { take: take_ });
    sink(taste, "pre", true).then(function () {
      if (S.pre !== p) return;
      loud();
      var go = taste.play();
      if (go && go.catch) go.catch(function (e) { if (S.pre === p && e.name !== "AbortError") { p.bad = true; pre(true); } });
    });
    if (!o.before) {
      if (o.from) taste.addEventListener("loadedmetadata", function () { if (S.pre === p) taste.currentTime = o.from; }, { once: true });
      get("look", { take: take_, c: S.c }).then(function (l) { if (S.pre === p) { p.look = l; loud(); if (!p.from && taste.currentTime < l.cue_in) taste.currentTime = l.cue_in; pre(true); } }).catch(function () { });
    }
    pre(true);
  }
  function loud() { var l = S.pre && S.pre.look; taste.volume = Math.max(0, Math.min(1, ear.volume * Math.min(1, l ? Math.pow(10, l.gain_db / 20) : 1))); }      // as loud as it will be on the air
  function hearNo() { if (!S.pre) return; S.pre = null; taste.pause(); taste.removeAttribute("src"); taste.load(); hush(); pre(true); }
  function hearOr() { if (!S.pre) return; if (!taste.paused) return taste.pause(); var p = S.pre, l = p.look; if (l && !p.before && taste.currentTime >= (p.to || l.cue_out) - .3) taste.currentTime = p.from || l.cue_in; taste.play().catch(function () { }); }
  function jump(at) { if (S.pre) { taste.currentTime = Math.max(0, Math.min(taste.duration || 1e9, at)); if (taste.paused) taste.play().catch(function () { }); } }
  taste.addEventListener("timeupdate", function () {
    var p = S.pre, at = taste.currentTime, l = p && p.look;
    if (!p) return;
    if (l && !p.before) {                                  // a long silence is skipped here as it is on the air
      var c = l.cuts.filter(function (c) { return at >= c[0] && at < c[1] - .05; })[0];
      if (c) { taste.currentTime = c[1]; return; }
      if (at >= (p.to || l.cue_out)) { taste.pause(); if (p.to) taste.currentTime = p.from; }
    }
    where();
  });
  ["play", "pause", "ended"].forEach(function (e) { taste.addEventListener(e, function () { hush(); pre(true); }); });
  taste.addEventListener("error", function () { if (S.pre && taste.getAttribute("src")) { S.pre.bad = true; pre(true); } });
  if (navigator.mediaDevices && navigator.mediaDevices.addEventListener) navigator.mediaDevices.addEventListener("devicechange", function () { sink(ear, "air", S.play); sink(taste, "pre", !!S.pre); });
  function bounds() { var p = S.pre, l = p && p.look; return !p || p.before || !l ? [0, isFinite(taste.duration) ? taste.duration : 0] : [l.cue_in, l.cue_out]; }
  function where() {
    var e = document.getElementById("preat"), b = bounds();
    if (!e) return;
    if (!e.dataset.held) { e.max = b[1]; e.min = b[0]; e.value = taste.currentTime; }
    $("pretime").textContent = mmss(taste.currentTime - b[0]) + " / " + mmss(b[1] - b[0]);
  }
  function pre() {
    var hosts = document.querySelectorAll(".prehost"), host = hosts[hosts.length - 1], p = S.pre;
    hosts.forEach(function (x) { if (x !== host || !p) { x.textContent = ""; x.classList.remove("on"); } });
    if (!p) return;
    var focus = document.activeElement && host.contains(document.activeElement) && document.activeElement.dataset.k;
    var seek = h("input", { type: "range", id: "preat", min: 0, max: 1, step: .1, value: 0, "aria-label": t("Where in the song") });
    seek.addEventListener("input", function () { seek.dataset.held = "1"; $("pretime").textContent = mmss(seek.value - bounds()[0]) + " / " + mmss(bounds()[1] - bounds()[0]); });
    seek.addEventListener("change", function () { delete seek.dataset.held; jump(+seek.value); });
    var l = p.look, sub = p.bad ? t("This sound does not open here.") : p.before ? t("How it follows «{0}», as the air will play it", p.before.title) : p.to ? t("The piece: {0}", mmss(p.to - p.from)) : ear.muted && S.play ? t("Before the air: only you hear it. The air is silent here meanwhile, for nobody else.") : t("Before the air: only you hear it");
    var places = h("div", { "class": "chips" }, !p.before && !p.to && l && l.places.map(function (x) { return h("button", { "class": "chip", "data-k": x.name, onclick: function () { jump(x.at); } }, t(JUMP[x.name] || x.name)); }),
      h("button", { "class": "chip mono", "data-k": "back", title: t("Ten seconds back"), "aria-label": t("Ten seconds back"), onclick: function () { jump(taste.currentTime - 10); } }, "−10"), h("button", { "class": "chip mono", "data-k": "on", title: t("Ten seconds on"), "aria-label": t("Ten seconds on"), onclick: function () { jump(taste.currentTime + 10); } }, "+10"));
    put(host, [h("div", { "class": "prerow" }, h("button", { "class": "pb", "data-k": "play", "aria-label": taste.paused ? t("Play") : t("Pause"), title: taste.paused ? t("Play") : t("Pause"), onclick: hearOr }, ico(taste.paused ? "play" : "pause", "f")),
      h("div", { "class": "prewhat" }, h("div", { "class": "nm" }, p.title), h("div", { "class": "wy" + (p.bad ? " r" : "") }, sub)), !p.row && places,
      h("div", { "class": "preend" }, outBtn(), h("button", { "class": "ib", "data-k": "shut", title: t("Enough"), "aria-label": t("Enough"), onclick: hearNo }, ico("x")))),
      p.row && h("div", { "class": "prerow" }, places, h("div", { "class": "preend verdict" }, h("button", { "class": "b", "data-k": "no", onclick: function () { verdict([p.row], "rejected"); } }, ico("x"), t("Put it away")), h("button", { "class": "b p", "data-k": "yes", onclick: function () { verdict([p.row], "approved"); } }, ico("ok"), t("Approve")))),
      h("div", { "class": "preseek" }, seek, h("span", { "class": "mono sm", id: "pretime" }))]);
    host.classList.add("on");
    if (focus) { var f = host.querySelector('[data-k="' + focus + '"]'); if (f) f.focus({ preventScroll: true }); }
    where();
  }
  // ---- which output: the headphones for one's own ear, the speakers for the air
  function outBtn() { var o = outOf("pre"); return h("button", { "class": "ib", "data-k": "out", title: t("Where it sounds") + (o.label ? ": " + o.label : ""), "aria-label": t("Where it sounds"), onclick: function (e) { outMenu(e.currentTarget); } }, ico("hp")); }
  function outMenu(at) {
    var md = navigator.mediaDevices;
    if (window.isSecureContext && !taste.setSinkId) return pop(at, [h("div", { "class": "say" }, h("b", {}, t("This browser cannot choose an output")), h("span", {}, t("Chrome, Edge and Firefox on a computer can. Here every sound goes where the system sends it: on a phone plug in the headphones.")))]);
    if (!md || !window.isSecureContext) return pop(at, [h("div", { "class": "say" }, h("b", {}, t("Over plain http a browser hides its outputs")), h("span", {}, t("Open the room on the Studio's own machine, at http://127.0.0.1:{0}.", String(S.st.room || location.port))))]);
    md.enumerateDevices().then(function (all) {
      var L = all.filter(function (d) { return d.kind === "audiooutput" && d.deviceId && d.deviceId !== "default" && d.deviceId !== "communications"; }), named = L.some(function (d) { return d.label; });
      function set(which, id, label) { keep(OUTK[which], id ? JSON.stringify({ id: id, label: label }) : null); sink(which === "pre" ? taste : ear, which, true).then(function () { hush(); pre(true); foot(true); }); }
      function rows(which) { var now_ = outOf(which).id; return [{ icon: now_ ? "dots" : "ok", words: t("As the computer plays everything"), go: function () { set(which, "", ""); } }].concat(L.map(function (d) { return { icon: d.deviceId === now_ ? "ok" : "dots", words: d.label, go: function () { set(which, d.deviceId, d.label); } }; })); }
      if (!named) return pop(at, [h("div", { "class": "say" }, h("b", {}, t("Where it sounds")), h("span", {}, t("A browser tells the names of the headphones and speakers only when it may use the microphone. It asks once; nothing is recorded, and the microphone is let go at once."))),
        { icon: "hp", words: t("Show me the outputs"), go: function () {
          if (md.selectAudioOutput) return md.selectAudioOutput().then(function (d) { set("pre", d.deviceId, d.label); }).catch(function () { });
          md.getUserMedia({ audio: true }).then(function (s) { s.getTracks().forEach(function (x) { x.stop(); }); outMenu(at.isConnected ? at : document.querySelector('[data-k="out"]') || $("foot")); }, function () { toast(t("The browser gave no list: it wants a microphone that is there and allowed. Every sound goes where the computer plays."), true); });
        } }]);
      pop(at, [h("div", { "class": "say" }, h("b", {}, t("Songs before the air")))].concat(rows("pre"), "-", h("div", { "class": "say" }, h("b", {}, t("The air, heard here"))), rows("air")));
    });
  }
  // ---- the new songs that wait for the owner's ear
  function verdict(rows, op, o) {
    var body = Object.assign({ c: S.c, takes: rows.map(function (r) { return r.take; }), op: op }, o || {}), T = S.tray, k = T ? T.rows.indexOf(rows[0]) : -1;
    var words = op === "approved" ? (o && o.next ? t("It plays next") : t("In the rotation now")) : op === "rejected" ? t("Put away: it stays in the Library") : t("It waits again");
    return tell(post("ear", body, [t("Into the trash?"), t("The take goes to the Studio's trash and off every channel. The Library brings it back from there."), t("Into the trash")]), words).then(function (r) {
      if (!r) return null;
      S.songs = null;
      if (T && S.tray === T) {
        var mine = S.pre && rows.some(function (x) { return x.take === S.pre.take; });
        T.rows = T.rows.filter(function (x) { return rows.indexOf(x) < 0; });
        if (mine) { var n = T.rows[Math.min(Math.max(k, 0), T.rows.length - 1)]; if (n) hearIt(n.take, n.title, { row: n }); else hearNo(); }
        T.show();
        T.load();
      }
      lineSoon(true);
      return r;
    });
  }
  function tray() {
    var list = h("div", { "class": "songs", tabindex: -1 }), all = h("div", { "class": "btns", style: "margin:0" }), away = h("div"), T = S.tray = { rows: null, put: [], n: 0, open: false, show: show, load: load };
    var box = h("div", { "class": "dlg wide" }, h("div", { "class": "lh" }, h("h3", {}, t("New songs")), all, h("button", { "class": "ib", style: "margin-inline-start:auto", "aria-label": t("Close"), onclick: function () { shut(); } }, ico("x"))),
      h("p", { "class": "sm" }, t("They wait for your ear. Approved, a song enters the channel's rotation; put away, it never goes out and stays in the Library.")), h("div", { "class": "prehost" }), list, away,
      h("p", { "class": "sm keys" }, t("Keys: Enter approves, Backspace puts away, Space plays and stops, the arrows go ten seconds and from song to song.")));
    var shut = veil(box, function () { document.removeEventListener("keydown", keys, true); S.tray = null; hearNo(); lineSoon(true); });
    function keys(e) {
      if (box.parentNode !== $("over").lastElementChild || POP || /^(INPUT|TEXTAREA)$/.test(e.target.tagName) && e.target.type !== "range" || e.ctrlKey || e.metaKey || e.altKey) return;
      var on = S.pre && S.pre.row, k = on ? T.rows.indexOf(on) : -1, f = { Enter: on && function () { verdict([on], "approved"); }, Backspace: on && function () { verdict([on], "rejected"); }, Delete: on && function () { verdict([on], "rejected"); }, " ": S.pre && hearOr,
        ArrowRight: S.pre && function () { jump(taste.currentTime + 10); }, ArrowLeft: S.pre && function () { jump(taste.currentTime - 10); }, ArrowDown: function () { go(k + 1); }, ArrowUp: function () { go(k - 1); } }[e.key];
      if (!f || (e.key === "Enter" || e.key === " ") && /^(BUTTON|SUMMARY|A)$/.test(e.target.tagName)) return;      // a button under the hand means itself, never «approve»
      e.preventDefault(); e.stopPropagation(); f();
    }
    document.addEventListener("keydown", keys, true);
    function go(k) { var r = (T.rows || [])[k], e; if (!r) return; hearIt(r.take, r.title, { row: r }); show(); list.focus({ preventScroll: true }); e = list.querySelector(".song.on"); if (e) e.scrollIntoView({ block: "nearest" }); }
    function one(r) {
      var on = S.pre && S.pre.take === r.take;
      return h("div", { "class": "song" + (on ? " on" : "") }, h("button", { "class": "ib", title: t("Listen"), "aria-label": t("Listen") + ": " + r.title, onclick: function () { go(T.rows.indexOf(r)); } }, ico("play", "f")), h("div", {}, h("div", { "class": "nm" }, r.title),
        h("div", { "class": "wy" }, join([r.made && new Date(r.made * 1000).toLocaleString(LANGS[lang][1], { dateStyle: "medium", timeStyle: "short" }), r.measured ? "" : t("being measured"), r.silent > 3 && t("a silence of {0} s inside, cut short on the air", Math.round(r.silent))]))), h("span", { "class": "du mono" }, r.seconds ? mmss(r.seconds) : ""),
        h("span", { "class": "ends" }, h("button", { "class": "ib", title: t("Put it away"), "aria-label": t("Put it away"), onclick: function () { verdict([r], "rejected"); } }, ico("x")), h("button", { "class": "ib yes", title: t("Approve"), "aria-label": t("Approve"), onclick: function () { verdict([r], "approved"); } }, ico("ok")),
          h("button", { "class": "ib", title: t("More"), "aria-label": t("More"), onclick: function (e) {
            pop(e.currentTarget, [{ icon: "top", words: t("Approve and play it next"), go: function () { verdict([r], "approved", { next: true }); } }, T.after && { icon: "list", words: t("How it would follow «{0}»", T.after.title), go: function () { hearIt(r.take, r.title, { before: T.after, row: r }); } }, { icon: "pen", words: t("A title for the air"), go: function () { airTitle(r.take, r.title, load); } }, "-",
              { icon: "ban", words: t("Put it away, into the trash"), go: function () { verdict([r], "rejected", { trash: true }); } }]);
          } }, ico("dots"))));
    }
    function show() {
      if (S.tray !== T) return;
      if (!T.rows) return put(list, h("div", { "class": "empty" }, "…"));
      var top = list.scrollTop;
      put(all, T.rows.length > 1 ? btn(t("Approve all: {0}", T.rows.length), "ok", function () { sure(t("Approve all: {0}", T.rows.length) + "?", t("They go out unheard, after the checks alone."), t("Yes")).then(function (ok) { if (ok) verdict(T.rows.slice(), "approved"); }); }) : null);
      put(list, T.rows.length ? T.rows.map(one) : h("div", { "class": "empty" }, t("Nothing waits for you.")));
      list.scrollTop = top;
      put(away, T.put.length ? h("details", { open: T.open, ontoggle: function (e) { T.open = e.currentTarget.open; } }, h("summary", {}, t("Put away: {0}", T.put.length)), h("div", { "class": "in away" }, T.put.slice(0, 200).map(function (r) {
        return h("div", { "class": "song" }, h("button", { "class": "ib", title: t("Listen"), "aria-label": t("Listen") + ": " + r.title, onclick: function () { hearIt(r.take, r.title); } }, ico("play", "f")), h("div", {}, h("div", { "class": "nm" }, r.title), h("div", { "class": "wy" }, r.at ? new Date(r.at * 1000).toLocaleDateString(LANGS[lang][1], { dateStyle: "medium" }) : "")), h("span"), h("span", { "class": "ends" }, btn(t("Let it on the air"), null, function () { verdict([r], "approved"); })));
      }))) : null);
    }
    function load() { return get("tray", { c: S.c, rejected: 1 }).then(function (d) { if (S.tray !== T) return; var on = S.pre && S.pre.row && S.pre.row.take; T.rows = d.rows; T.put = d.rejected; T.after = d.after; if (on) S.pre.row = T.rows.filter(function (r) { return r.take === on; })[0] || S.pre.row; show(); if (!S.pre && T.first !== false && T.rows.length) { T.first = false; go(0); } }).catch(function (e) { put(list, h("div", { "class": "empty" }, e.message)); }); }
    show();
    load();
  }
  // ---- a piece of a song that stands between two others
  function secs(s) { var m = /^\s*(?:(\d+):)?(\d+(?:[.,]\d+)?)\s*$/.exec(s); return m ? (+m[1] || 0) * 60 + parseFloat(m[2].replace(",", ".")) : NaN; }
  function clockOf(s) { var m = Math.floor(s / 60), x = (s - m * 60).toFixed(1); return m + ":" + (x.length < 4 ? "0" : "") + x; }
  function interlude(r, then) {
    tell(post("take", { name: r.take, op: "interlude", on: true, c: S.c }).catch(function (e) { if (e.code === 400) { piece(r, e.message, then); throw new Error(""); } throw e; })).then(function (x) {
      if (!x) return;
      toast(t("An interlude of {0}: listen to it", mmss(x.seconds)));
      if (then) then();
      hearIt(r.take, r.title, { from: x.piece.cue_in, to: x.piece.next_at });
    });
  }
  function piece(r, why_, then) {
    var a = h("input", { type: "text", inputmode: "decimal", "aria-label": t("From") }), b = h("input", { type: "text", inputmode: "decimal", "aria-label": t("To") });
    var say = h("p", { "class": "sm" }, why_ ? cap(why_) + "." : t("Half a minute to a minute with nobody singing stands best between two songs."));
    var shut = veil(h("div", { "class": "dlg" }, h("h3", {}, t("The piece for an interlude")), say, h("div", { "class": "prehost" }),
      [[t("From"), a], [t("To"), b]].map(function (x) { return h("div", { "class": "f pick2" }, h("span", {}, x[0]), x[1], btn(t("Here, where it sounds"), null, function () { x[1].value = clockOf(taste.currentTime); })); }),
      h("div", { "class": "btns" }, btn(t("Listen to the piece"), "play", function () { var p = both(); if (p) hearIt(r.take, r.title, { from: p[0], to: p[1] }); }), btn(t("Leave it"), null, function () { shut(); }), btn(t("Save"), null, function () {
        var p = both();
        if (p) tell(post("take", { name: r.take, op: "interlude", on: true, c: S.c, piece: p }), t("Saved")).then(function (x) { if (x) { shut(); if (then) then(); } });
      }, { "class": "b p" }))), hearNo);
    function both() { var p = [secs(a.value), secs(b.value)]; if (p[0] >= 0 && p[1] - p[0] >= 5 && p[1] - p[0] <= 120) return p; toast(t("From and to, as 1:05 and 1:40: five seconds to two minutes"), true); return null; }
    get("look", { take: r.take, c: S.c }).then(function (l) { if (l.piece) { a.value = clockOf(l.piece[0]); b.value = clockOf(l.piece[1]); } }).catch(function () { });
    hearIt(r.take, r.title);
  }


  // ------------------------------------------------------------------ «Be found»: is the station ready, what to copy, where to write. Nothing is sent from here by itself
  // What each register wants: heresy, radio/REGISTERS.md. A link opens its own form; the day one wrote to it is noted by the owner's hand.
  var REG = [
    { id: "radio-browser", name: "radio-browser.info", url: "https://www.radio-browser.info/add", asks: "Most free radio apps read this list. No account. Name, stream, page, country, tags; what stands there is public for good." },
    { id: "streema", name: "Streema · Simple Radio", url: "https://streema.com/request/search?type=request", asks: "No account. Name, stream, page, city, a square picture under 1 MB. One to two days." },
    { id: "radio-garden", name: "Radio Garden", url: "https://submit.radio.garden/", asks: "The globe one turns by hand. It wants a page with a schedule and a contact, day and night, and songs free for every country." },
    { id: "internet-radio", name: "Internet-Radio.com", url: "https://www.internet-radio.com/add/", asks: "It reads the status page, whose address stands above, and asks for a link back on your page. Some days, by hand." },
    { id: "airable", name: "airable", url: "https://airable.fm/support/content:stations", asks: "The list inside many hi-fi and Wi-Fi radios. A letter: name, page, stream, country, genre." },
    { id: "vtuner", name: "vTuner", url: "https://vtuner.com/setupapp/guide/asp/help/suggeststation.asp", asks: "The same for older receivers. A short form." },
    { id: "radiofm", name: "RadioFM", url: "https://appradiofm.com/suggest-station", asks: "An app for phones. Nine fields, no account." },
    { id: "radio-net", name: "radio.net", url: "https://radio.zendesk.com/hc/en-us/articles/224884947", asks: "Day and night, a page that is no social network, a picture of 2200 × 2200 with no holes." },
    { id: "online-radio-box", name: "Online Radio Box", url: "https://onlineradiobox.com/office/", asks: "Wants a login first, then the same fields." },
    { id: "mytuner", name: "myTuner Radio", url: "https://mytuner-radio.com/broadcasters/new-broadcaster/", think: true, asks: "Wants an account, and your signature that you hold every right in every song you play." },
    { id: "tunein", name: "TuneIn", url: "https://broadcasters.tunein.com/stations/add", think: true, asks: "The way to many speakers and cars. TuneIn may play its own advertising before and during your music, and you get nothing of it. In the USA it costs money." },
    { id: "alexa", name: "Amazon Alexa", url: "https://developer.amazon.com/en-US/docs/alexa/rsk/no-code-radio.html", think: true, asks: "Wants an Amazon developer account. Then: Alexa, play, and your name." }
  ];
  function ask1(title, words, value, go, lines_) { asked(title, words, value, t("Save"), lines_).then(function (v) { if (v !== null && v !== value) go(v); }); }
  function pickLogo(then) {                               // made smaller here first: a photograph of a phone weighs more than the room takes
    var f = h("input", { type: "file", accept: "image/png,image/jpeg,image/webp" });
    f.addEventListener("change", function () {
      if (!f.files[0]) return;
      tell(createImageBitmap(f.files[0]).then(function (b) {
        var k = Math.min(1, 2200 / Math.min(b.width, b.height)), c = document.createElement("canvas"), side = Math.round(Math.min(b.width, b.height) * k), g;
        c.width = c.height = side;
        g = c.getContext("2d"); g.imageSmoothingQuality = "high";
        g.drawImage(b, (side - b.width * k) / 2, (side - b.height * k) / 2, b.width * k, b.height * k);
        var d = c.toDataURL("image/png");
        if (d.length > 3800000) d = c.toDataURL("image/webp", .93);
        if (d.length > 3800000) d = c.toDataURL("image/jpeg", .9);
        return post("logo", { image: d });
      }, function () { throw new Error(t("this picture does not read")); }), t("Saved")).then(function (r) { if (r && then) then(); });
    });
    f.click();
  }
  function logoRow(then) {
    var at_ = S.st.station.logo;
    return h("div", { "class": "logorow" }, at_ ? h("img", { src: url("logo", { t: at_ }), alt: "" }) : cover("", S.st.station.name || "Radio", "nologo"), h("div", { "class": "btns", style: "margin:0" }, btn(at_ ? t("Another picture") : t("Choose a picture"), "pen", function () { pickLogo(then); }), at_ && btn(t("Take it away"), "x", function () { tell(post("logo", { image: "" }), t("Saved")).then(function (r) { if (r && then) then(); }); })));
  }
  function setSchedule(then) { ask1(t("What plays when"), t("One line for each part of the day or the week. Listeners read it at the foot of your page."), S.st.station.page.schedule, function (v) { sets({ page: { schedule: v } }).then(then); }, 5); }
  function setContact(then) { ask1(t("How to reach you"), t("A mail address or a page. Everybody will see it: better not your private one."), S.st.station.page.contact, function (v) { sets({ page: { contact: v.trim() } }).then(then); }); }
  function setGenre(then) { ask1(t("What kind of music"), t("A few words of English with a comma between: people search by them."), (S.conf || {}).genre, function (v) { setc({ genre: v }).then(then); }); }
  function found() {
    if (!S.st.me.key) return pair().then(function (ok) { if (ok) found(); });
    var c = chan(), k = S.conf || {}, body = h("div", { "class": "songs found" }), R = null, told = Object.assign({}, k.registers || {});
    var shut = veil(h("div", { "class": "dlg wide" }, h("div", { "class": "lh" }, h("h3", {}, t("Be found: «{0}»", c.name)), h("button", { "class": "ib", style: "margin-inline-start:auto", "aria-label": t("Close"), onclick: function () { shut(); } }, ico("x"))),
      h("p", { "class": "sm" }, t("There are lists where people and radio apps look for stations. You write to those you like; the Studio sends nothing by itself.")), body));
    function look() { R = null; show(); return get("ready", { c: c.id, url: base() }).then(function (r) { R = r; show(); }).catch(function (e) { put(body, h("div", { "class": "empty" }, e.message)); }); }
    function later() { conf().then(function () { k = S.conf || k; look(); }); }
    function toPage() { shut(); S.tab = "page"; S.open.server = true; desk(true); show_("server"); }
    function words(r) {                                    // → [what it is, what is so or what to do, a button]
      var ok = r.ok;
      return {
        open: [t("Strangers can reach it"), ok ? r.host : t("Only your home hears it. For the world it needs a name of its own and a server, under Page, «For the world»."), !ok && btn(t("Show me"), null, toPage)],
        https: [t("The stream over https"), ok ? r.url : r.say ? said(r.say) : t("Phones and web pages want it. It comes with a server of your own.")],
        plain: [t("The stream over plain http"), ok ? r.url : (r.say ? said(r.say) + ". " : "") + t("Old kitchen radios want it, and VLC shows titles only there. The nginx file of the Studio gives both.")],
        days: [t("On the air without a hole"), !c.up ? t("The channel is off the air.") : ok ? span(r.hours * 60) : t("{0} so far. Most lists want to see a week.", span(r.hours * 60))],
        name: [t("Its name"), r.value],
        line: [t("A line under it"), ok ? r.value : t("One line that says what plays here."), btn(ok ? t("Change") : t("Write it"), null, function () { ask1(t("A line under it"), "", r.value, function (v) { setc({ line: v }).then(later); }); })],
        genre: [t("What kind of music"), ok ? r.value : t("A few words of English with a comma between: people search by them."), btn(ok ? t("Change") : t("Write it"), null, function () { setGenre(later); })],
        logo: [t("A picture"), ok ? t("Square, as large as the lists want it.") : t("One square picture, best 2200 points wide or more. The Studio makes the sizes."), logoRow(look)],
        contact: [t("A way to reach you"), ok ? r.value : t("Radio Garden and others look for it on your page."), btn(ok ? t("Change") : t("Write it"), null, function () { setContact(later); })],
        schedule: [t("What plays when"), ok ? r.value : t("«Music day and night» is enough."), btn(ok ? t("Change") : t("Write it"), null, function () { setSchedule(later); })],
        ai: [t("It says that the music is made with AI"), ok ? t("On the page and in the stream. None of these lists forbids it; hidden, it gets a station thrown out.") : t("Say it: hidden, it gets a station thrown out."), !ok && btn(t("Say it"), null, function () { sets({ page: { ai_line: true } }).then(later); })],
        rights: [t("The rights in the songs"), ok ? t("All its songs were made here.") : t("{0} song here plays by your word alone. The lists ask you to promise that you hold its rights.¦{0} songs here play by your word alone. The lists ask you to promise that you hold their rights.", r.n)]
      }[r.id];
    }
    function card() {
      var line_ = k.line ? k.name + ": " + k.line + "." : k.name + ".", about = line_ + " " + t("Music day and night, made with AI. No advertising."), b = R.url, tls = R.rows[1].ok, L = [[t("Name"), k.name], [t("Stream"), b + "/" + c.id + "/live.mp3"]];
      if (tls && R.rows[2].ok) L.push([t("Stream for old radios"), R.rows[2].url]);
      L.push([t("Page"), b + "/" + c.id], [t("Status page"), b + "/status.xsl"], [t("Slogan"), k.line], [t("Genre, tags"), R.genre], [t("About it"), about], [t("Sound"), "MP3 · 128 kbit/s · 48 kHz"], [t("Contact"), S.st.station.page.contact]);
      return h("dl", { "class": "cards" }, L.filter(function (x) { return x[1]; }).map(function (x) { return [h("dt", {}, x[0]), h("dd", {}, adr(x[1]))]; }));
    }
    function reg(x) {
      var day = told[x.id];
      function mark(v) { told[x.id] = v; var r = {}; r[x.id] = v; setc({ registers: r }, ""); show(); }
      return h("div", { "class": "reg" }, h("div", {}, h("b", {}, x.name), h("div", { "class": "sm" }, t(x.asks))), h("span", { "class": "ends" }, h("a", { "class": "b", href: x.url, target: "_blank", rel: "noopener noreferrer" }, ico("out"), t("Its form")),
        h("button", { "class": "b", "aria-pressed": day ? "true" : "false", onclick: function () { var d = new Date(), z = function (n) { return String(n).padStart(2, "0"); }; mark(day ? "" : d.getFullYear() + "-" + z(d.getMonth() + 1) + "-" + z(d.getDate())); } }, day ? t("Written {0}", new Date(day + "T12:00").toLocaleDateString(LANGS[lang][1], { day: "numeric", month: "short" })) : t("I wrote to it"))));
    }
    function show() {
      if (!R) return put(body, h("div", { "class": "empty" }, t("Asking your station's own address…")));
      var top = body.scrollTop, must = R.rows.filter(function (r) { return !r.ok && !r.wish; }), pg = S.st.station.page;
      put(body, [h("h4", {}, must.length ? t("Ready: {0} of {1}", R.rows.length - R.rows.filter(function (r) { return !r.ok; }).length, R.rows.length) : t("Your station is ready")),
        h("div", { "class": "checks" }, R.rows.map(function (r) { var w = words(r); return h("div", { "class": "ck" }, h("span", { "class": r.ok ? "g" : "y", role: "img", "aria-label": r.ok ? t("Yes") : t("not yet") }, ico(r.ok ? "ok" : "why")), h("div", {}, h("b", {}, w[0]), h("div", { "class": "sm" + (r.id === "schedule" ? " pre" : "") }, w[1])), w[2] || null); })),
        h("div", { "class": "btns" }, btn(t("Look again"), "deal", look)),
        h("h4", {}, t("To copy into their forms")), !R.rows[0].ok && h("p", { "class": "sm y" }, t("These addresses are of your home: no list takes them yet.")), card(),
        h("h4", {}, t("Where to write")), REG.filter(function (x) { return !x.think; }).map(reg), h("h4", {}, t("To think over first")), REG.filter(function (x) { return x.think; }).map(reg),
        h("h4", {}, t("What the stream says of itself")), h("p", { "class": "sm" }, t("radio-browser.info believes a stream that vouches for its own entry: then nobody else can change it. The other switch takes you off the list within some two days.")),
        row2(t("My stream vouches for its entry"), "", pg.listed === "yes", function (v) { sets({ page: { listed: v ? "yes" : "" } }).then(look); }), row2(t("Take me off the list"), "", pg.listed === "leave", function (v) { sets({ page: { listed: v ? "leave" : "" } }).then(look); }),
        h("p", { "class": "sm", style: "margin-top:16px" }, t("An address you gave away stays: apps keep it among people's favourites. The guide leads step by step: docs/RADIO.md."))]);
      body.scrollTop = top;
    }
    look();
  }

  // ------------------------------------------------------------------ the first start, and every new channel: three questions
  function start() {
    if ($("start")) { if (S.startLang === lang) return; $("start").remove(); }
    S.startLang = lang;
    var first = !S.st.channels.length, d = S.draft = S.draft || { name: "", idea: "", want: ["gem", "fire", "star", "like"], picks: {}, newest: null, count: null };
    var name = h("input", { type: "text", maxlength: 60, value: d.name, placeholder: t("Living Water"), oninput: function () { d.name = name.value; go.disabled = !d.name.trim(); need.hidden = !go.disabled; } });
    var idea = h("textarea", { rows: 3, placeholder: t("Songs of hope, warm and unhurried. Guitar, violin, a choir. Lighter by day, quieter by night."), oninput: function () { d.idea = idea.value; } }); idea.value = d.idea;
    var which = h("div"), rest = h("div"), go = btn(first ? t("Go on the air") : t("Make the channel"), first ? "play" : "plus", make, { "class": "b p big", disabled: !d.name.trim() }), need = h("span", { "class": "sm", hidden: !!d.name.trim() }, t("Give it a name first"));
    var styles = h("input", { type: "text", value: d.styles || "", placeholder: t("psalm, worship, gospel"), oninput: function () { d.styles = styles.value; clearTimeout(S.countT); S.countT = setTimeout(count, 350); } });      // HERESY 3575: the count goes with the words as they are typed
    function words() { return !d.want.length ? [] : (d.styles || "").split(",").map(function (x) { return x.trim(); }).filter(Boolean); }
    function count() {
      var turn = S.countN = (S.countN || 0) + 1;
      get("songs", { want: d.want.join(","), styles: words().join(",") }).then(function (n) {
        if (turn !== S.countN) return;                      // an answer to words that were typed over
        d.count = n;
        if (!n.songs && !d.newest && !words().length) return get("songs", { newest: 1 }).then(function (x) { d.newest = x.songs; if (d.want.length) x.songs.slice(0, 20).forEach(function (r) { d.picks[r.take] = true; }); show(); });
        show();
      }).catch(function (e) { put(which, h("div", { "class": "sm" }, e.message)); });
    }
    function show() {
      var n = d.count;
      if (document.activeElement !== styles) put(which, [h("div", { "class": "chips" }, marksChips(d.want, function (w) { d.want = w; show(); count(); })),
        !first && d.want.length ? h("label", { "class": "f" }, h("span", {}, t("Only songs whose Style holds one of these words (empty: all)")), styles, h("p", { "class": "sm" }, t("Write them as they stand in the songs' Style, mostly in English, with a comma between."))) : null, rest]);
      put(rest, [n && (n.songs || words().length) ? h("div", { "class": "count" }, h("b", {}, t("{0} different song¦{0} different songs", n.different)), refusedWords(n.refused_by) && h("span", { "class": "sm" }, t("Kept off the air: {0}.", refusedWords(n.refused_by))), h("span", { "class": "sm" }, t("And whatever you tag with the headphones in the Librarian."))) : null,
        n && !n.songs && !words().length && d.newest ? [h("p", { "class": "sm", style: "margin-top:12px" }, d.newest.length ? !d.want.length ? t("No mark is chosen. These are your latest songs: tick those that should go out, or leave them all and use the headphones in the Librarian.") : t("None of your songs has these marks yet. These are your latest: untick what should not go out.") : t("There is no song yet that may go out. Sing one with the Musician first.")), h("div", { "class": "picks" }, d.newest.map(function (r) {
          return h("button", { "class": "pick", role: "checkbox", "aria-checked": d.picks[r.take] ? "true" : "false", onclick: function (e) { d.picks[r.take] = !d.picks[r.take]; e.currentTarget.setAttribute("aria-checked", d.picks[r.take] ? "true" : "false"); } }, h("span", { "class": "bx" }, ico("ok")), h("span", {}, r.title));
        }))] : null]);
    }
    function slug(s) {                                     // letters that have no Latin of their own here (Hebrew, Chinese, Japanese) leave it empty, and the lab counts: channel-2
      var from = "абвгґдеёєжзиіїйклмнопрстуўфхцчшщъыьэюяαβγδεζηθικλμνξοπρσςτυφχψω", to = "a b v g g d e e ye zh z i i yi y k l m n o p r s t u u f h ts ch sh sch - y - e yu ya a v g d e z i th i k l m n x o p r s s t y f ch ps o".split(" ");
      return s.toLowerCase().normalize("NFD").replace(/[\u0300-\u0305\u0307\u0309-\u036f]/g, "").normalize("NFC").replace(/[^\x00-\x7f]/g, function (x) { var i = from.indexOf(x); return i < 0 ? " " : to[i] === "-" ? "" : to[i]; }).replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "").slice(0, 24).replace(/-+$/, "");
    }
    function make() {
      go.disabled = true;
      var made = null, picks = Object.keys(d.picks).filter(function (x) { return d.picks[x]; });
      var p = post("channel", { op: "make", c: slug(d.name), fields: { name: d.name.trim(), idea: d.idea, sources: [{ kind: "tagged" }, { kind: "marks", want: d.want, styles: words() }] } }).then(function (r) {
        made = r.channel.id;
        return first && !S.st.station.name ? post("station", { name: d.name.trim() }) : null;
      }).then(function () { return d.count && !d.count.songs && !words().length && picks.length ? post("tag", { takes: picks, channel: made, to: "in" }) : null; })
        .then(function () { return first ? post("air", { c: made, on: true }) : null; }).then(function (r) { S.port = r && r.port; S.make = false; S.draft = null; S.c = made; keep("radio.c", made); S.plan = S.conf = null; listen(); return true; });
      tell(p, first ? t("On the air in a few seconds") : t("Done")).then(function (ok) { if (!ok && $("start")) go.disabled = false; });
    }
    var back_ = document.createElement("div");
    back_.innerHTML = window.RadioScenes.svg("Kinneret 3", "back", 0);
    var box = h("section", { "class": "start", id: "start" }, back_.firstChild, h("div", { "class": "startc" }, h("h2", {}, first ? t("Your radio in three questions") : t("A new channel")),
      first && h("p", { "class": "sm" }, t("Your own songs, day and night, on an address of your own. All of it can be changed later; nothing else has to be set.")),
      h("div", { "class": "step" }, h("h3", {}, h("i", {}, "1"), t("What is it called?")), name, first && h("p", { "class": "sm", style: "margin-top:6px" }, t("The station and its first channel both start with this name; each can be renamed."))), h("div", { "class": "step" }, h("h3", {}, h("i", {}, "2"), t("What is it, and for whom?")), idea, h("p", { "class": "sm", style: "margin-top:6px" }, t("A note for yourself, or nothing for now: the songs are not chosen by it yet."))),
      h("div", { "class": "step" }, h("h3", {}, h("i", {}, "3"), t("Which songs?")), which), h("div", { "class": "btns", style: "margin-top:30px" }, go, need, !first && btn(t("Leave it"), null, function () { S.make = false; S.draft = null; paint(true); }))));
    $("app").insertBefore(box, $("cols"));
    if (d.count) show(); else count();
    name.focus({ preventScroll: true });
  }

  // ------------------------------------------------------------------ an app of its own
  addEventListener("beforeinstallprompt", function (e) { e.preventDefault(); S.install = e; if (S.st) head(true); });
  if ("serviceWorker" in navigator && !SCOPE) navigator.serviceWorker.register("/radio-sw.js").catch(function () { });
  addEventListener("keydown", function (e) {
    if (/^(INPUT|TEXTAREA|BUTTON|A|SUMMARY)$/.test(e.target.tagName) || e.ctrlKey || e.metaKey || e.altKey || $("over").firstChild) return;
    if (e.key === " " && chan()) { e.preventDefault(); if (S.pre) hearOr(); else hear(!S.play); }
    if (e.key === "Escape") hearNo();
    if (/^[1-8]$/.test(e.key) && S.st && S.st.channels[+e.key - 1]) pick(S.st.channels[+e.key - 1].id);
  });
  speak(lang);
  if (Q.get("lang")) keep("radio.lang", lang);
  if (Q.get("theme")) keep("radio.theme", document.documentElement.dataset.theme);
  if ((Q.get("lang") || Q.get("theme")) && window.history.replaceState) { Q.delete("lang"); Q.delete("theme"); history.replaceState(null, "", location.pathname + (Q.toString() ? "?" + Q : "")); }
  window.RadioRoom = { state: function () { return S; }, said: said, t: t, speak: function (l) { speak(l); S.sig = {}; paint(true); } };      // for the checks
  listen();
})();
