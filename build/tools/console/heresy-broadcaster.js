// HERESY 3519 · the Broadcaster in the Studio's own page: its button in the bar of rooms, right of the Librarian (it opens the radio's room in a window of its own,
// at an address of its own: heresy-radio.js), and the headphones of the Librarian: on a take's card, in its menu, for the checked takes at once, in the filter.
// Nothing of the radio lives here: the switch, the tags and what may go on the air are the lab's (lab/radio.py). Off as shipped (Engine → Defaults).
//   HeresyBroadcaster.on() · cardBtn(row) · click(name, button) · item(names) · filters() · has(name, channel) · bulk(names) · open() · load()
(function () {
  "use strict";
  var S = { on: false, port: null, air: [], channels: [], takes: {}, no: {}, told: {}, at: 0, asking: null }, KEY = "ruach.radioKey";
  var SCOPE = (function () { try { return new URLSearchParams(location.search).get("scope") || ""; } catch (e) { return ""; } })();
  var DOT = { gold: "#dcb552", red: "#f58080", blue: "#82b9e6", green: "#7cc98a", violet: "#bd9df0", teal: "#66c8c0", rose: "#f09ac0", amber: "#f0a35c" };
  function $(id) { return document.getElementById(id); }
  function t(s) { return window.RuachI18n ? window.RuachI18n.t(s) : s; }
  function put(s, a, b) { return t(s).replace(/\{([01])\}/g, function (m, i) { return i === "0" ? a : b; }); }
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function say(w, bad) { if (window.HeresyToast) window.HeresyToast(w, bad ? "bad" : ""); }
  function ico(n) { return window.HeresyIcons && window.HeresyIcons.ui ? window.HeresyIcons.ui(n) : ""; }
  function kept() { try { return localStorage.getItem(KEY) || ""; } catch (e) { return ""; } }
  function keep(v) { try { if (v) localStorage.setItem(KEY, v); else localStorage.removeItem(KEY); } catch (e) { /* private */ } }
  function url(r) { return "/lab/radio/" + r + (SCOPE ? "?scope=" + encodeURIComponent(SCOPE) : ""); }
  function ask(route, body) {
    return fetch(url(route), body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(Object.assign({}, body, kept() ? { key: kept() } : {})) } : { cache: "no-store" }).then(function (r) {
      return r.json().catch(function () { return {}; }).then(function (j) {
        if (r.ok) return j;
        if (r.status === 401 && j.ask === "pair" && body) return pair().then(function (ok) { return ok ? ask(route, body) : null; });
        throw Object.assign(new Error(t(j.error || "HTTP " + r.status)), { status: r.status, ask: j.ask, why: j.why });
      });
    });
  }
  // a device that is not the Studio's own machine gets its key once, by the six digits that machine shows in the Broadcaster (the key at the top; More, Devices)
  function pair() {
    keep("");
    return window.HeresyDialog.prompt(t("The key to the radio") + "\n\n" + t("What reaches the public wants the owner's key, once a device. On the Studio's own machine open the Broadcaster and press the key at the top. Type the six digits it shows.") + "\n\n" + t("No screen on that machine? Ask it from a terminal on this one, the six digits stand after «code»:") + "\nssh " + location.hostname.replace(/^\[|\]$/g, "") + " curl -s http://127.0.0.1:" + (S.port || 7780) + "/api/radio/pair", "", { ok: t("Take the key"), max: 6, placeholder: "000000" }).then(function (code) {
      if (code == null || !String(code).trim()) return false;
      return fetch(url("pair"), { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ code: String(code).trim(), name: navigator.platform || "" }) }).then(function (r) { return r.json().then(function (j) {
        if (r.ok && j.key) { keep(j.key); return true; }
        say(t(j.error || "Not taken"), true);
        return false;
      }); });
    });
  }

  // ------------------------------------------------------------------ the button and the window
  function open() {
    if (!S.port) return say(t("The Broadcaster's room is not open yet: the lab opens it in a moment"), true);
    var night = /dark/.test(getComputedStyle(document.documentElement).colorScheme), q = new URLSearchParams({ lang: (window.RuachI18n && window.RuachI18n.lang ? (typeof window.RuachI18n.lang === "function" ? window.RuachI18n.lang() : window.RuachI18n.lang) : document.documentElement.lang.split("-")[0]) || "en", theme: night ? "night" : "day" });
    if (SCOPE) q.set("scope", SCOPE);
    window.open("http://" + location.hostname + ":" + S.port + "/?" + q, "ruach-broadcaster");       // one window: a second press brings it to the front
  }
  function button() {
    var side = $("tabsSide"), b = $("tabRadio");
    if (!side) return;
    if (!S.on) { if (b) b.remove(); return; }
    if (!b) {
      b = document.createElement("button");
      b.type = "button"; b.id = "tabRadio"; b.dataset.window = "radio";
      b.dataset.tip = "The Broadcaster: your own radio, its channels, their songs and their sound, in a window of its own; it plays on when every window is closed";
      b.textContent = "Broadcaster";
      b.addEventListener("click", open);
      var lib = side.querySelector('[data-tab="collection"]');
      side.insertBefore(b, lib ? lib.nextSibling : null);
    }
    b.classList.toggle("is-air", S.air.length > 0);
  }

  // ------------------------------------------------------------------ the tags
  function load() {
    return ask("switch").then(function (j) {
      S.on = !!j.on; S.port = j.port; S.air = j.air || [];
      if ($("radioOn")) { $("radioOn").disabled = false; $("radioOn").checked = S.on; }
      button();
      return S.on ? tags() : null;
    }, function (e) { if (e.status !== 404) setTimeout(load, 20000); });
  }
  function tags() {
    if (S.asking) return S.asking;
    S.asking = fetch(url("takes"), { cache: "no-store" }).then(function (r) { return r.ok ? r.json() : null; }).then(function (j) {
      S.asking = null; S.at = Date.now();
      if (!j) return;
      var was = JSON.stringify([S.channels, S.takes, S.no]);
      // HERESY 3575: the lab speaks of the takes that stand on a channel; what a hand was told of any other stays, until the lab says something of it or its order is taken
      Object.keys(j.takes).concat(Object.keys(j.no)).forEach(function (n) { delete S.told[n]; });
      S.channels = j.channels; S.takes = j.takes; S.no = Object.assign({}, S.told, j.no);
      S.air = j.channels.filter(function (c) { return c.on; }).map(function (c) { return c.id; });
      button();
      if (JSON.stringify([S.channels, S.takes, S.no]) !== was) paintAll();
    }, function () { S.asking = null; });
    return S.asking;
  }
  function stands(name, c) { return (S.takes[name] || {})[c]; }                                       // "in" · "by" (there by its mark) · "out" · "no" (tagged, and may not sound) · nothing
  function has(name, c) { return S.channels.some(function (x) { return (!c || x.id === c) && /^(in|by)$/.test(stands(name, x.id) || ""); }); }
  function colour(c) { return DOT[c.colour] || (/^#[0-9a-f]{6}$/i.test(c.colour) ? c.colour : DOT.gold); }
  function faceOf(name) {
    var on = S.channels.filter(function (c) { return has(name, c.id); }), no = S.no[name];
    var dots = on.map(function (c) { return '<i class="hp-dot' + (stands(name, c.id) === "by" ? " is-by" : "") + '" style="--hp:' + colour(c) + '"></i>'; }).join("");
    var tip = no && !on.length ? put("Not for the air: {0}", t(no.say)) : !S.channels.length ? t("On the air: the Broadcaster has no channel yet")
      : !on.length ? t("On no channel of the radio. A click puts it on the air")
        : on.map(function (c) { return c.name + ": " + (stands(name, c.id) === "by" ? t("there by its mark") : t("tagged by you")); }).join("\n");
    return { on: on.length > 0, no: !!no && !on.length, html: ico("headphones") + (dots ? '<span class="hp-dots">' + dots + "</span>" : ""), tip: tip };
  }
  function cardBtn(r) {
    if (!S.on || r.realm === "reader") return "";
    var f = faceOf(r.name);
    return '<button type="button" class="coll-act coll-hp' + (f.no ? " is-no" : "") + '" data-chp="' + esc(r.name) + '" aria-pressed="' + f.on + '" aria-label="' + esc(f.tip.replace(/\n/g, "; ")) + '" data-tip="' + esc(f.tip) + '" translate="no">' + f.html + "</button>";
  }
  function paintAll() {
    Array.prototype.forEach.call(document.querySelectorAll("[data-chp]"), function (b) {
      var f = faceOf(b.dataset.chp);
      b.innerHTML = f.html; b.setAttribute("aria-pressed", String(f.on)); b.classList.toggle("is-no", f.no); b.dataset.tip = f.tip; b.setAttribute("aria-label", f.tip.replace(/\n/g, "; "));
    });
    if ($("collRadio")) $("collRadio").hidden = !S.on || !window.HeresyCollection || !window.HeresyCollection.selected || !window.HeresyCollection.selected().length;
  }
  function byWord(w) { return w && /^(import|cover)$/.test(w.why); }                                     // goes out by the owner's word alone, and the word can be given here
  function tag(names, c, to, asked) {
    return ask("tag", { takes: names, channel: c, to: to }).then(function (r) {
      if (!r) return;
      r.tagged.forEach(function (n) { delete S.told[n]; });
      Object.keys(r.no).forEach(function (n) { if (byWord(r.no[n])) S.told[n] = r.no[n]; });
      // HERESY 3575: «say that you have the right» was said where nobody could say it. Asked at once, and what was wanted is done then
      var want = to === "in" && !asked ? Object.keys(r.no).filter(function (n) { return byWord(r.no[n]); }) : [];
      return want.length ? rights(want).then(function (yes) { return yes ? tag(names, c, to, true) : report(r, c, to); }) : report(r, c, to);
    }).catch(function (e) { say(e.message, true); });
  }
  function report(r, c, to) {
    var no = Object.keys(r.no), ch = S.channels.filter(function (x) { return x.id === c; })[0], many = r.tagged.length;
    if (no.length) S.no = Object.assign({}, S.no, r.no);
    if (many) say(to === "in" ? (many > 1 ? put("On «{0}»: {1} takes", ch ? ch.name : t("every channel"), many) : put("On «{0}»", ch ? ch.name : t("every channel"))) : many > 1 ? put("Off the air: {0} takes", many) : t("Off the air"));
    if (no.length) say(no.length > 1 ? put("{0} may not go out. The first: {1}", no.length, t(r.no[no[0]].say)) : put("Not for the air: {0}", t(r.no[no[0]].say)), true);
    return tags();
  }
  function nextOne(n, c, asked) {                       // the same question here: a recording brought in goes next after his word, not after a search for where to say it
    return ask("plan", { c: c.id, op: "add", take: n, to: "next" }).catch(function (e) {
      if (asked || !byWord(e)) throw e;
      return rights([n]).then(function (yes) { if (!yes) throw e; return nextOne(n, c, true); });
    });
  }
  function next(names, c) {
    return names.reduce(function (p, n) { return p.then(function () { return nextOne(n, c); }); }, Promise.resolve())
      .then(function (r) { if (r) say(put("It plays next on «{0}»", c.name)); }).catch(function (e) { say(e.message, true); });
  }
  function rights(names) {
    return window.HeresyDialog.confirm((names.length > 1 ? put("{0} may not go out. The first: {1}", names.length, t((S.told[names[0]] || S.no[names[0]] || {}).say || "")) + "\n\n" : "") + t("You have the right to broadcast this?") + "\n\n" + t("You say that you may broadcast these recordings: they are yours, or their owner lets you."), { ok: t("Yes, I may") }).then(function (yes) {
      if (yes) return ask("take", { op: "rights", names: names, on: true, sure: true }).then(function (r) { if (!r) return false; names.forEach(function (n) { delete S.told[n]; delete S.no[n]; }); say(t("They may go out now")); return tags().then(function () { return true; }); });
      return false;
    }).catch(function (e) { say(e.message, true); return false; });
  }
  function rows(names) {
    if (!S.channels.length) return [{ ui: "headphones", label: "Make a channel in the Broadcaster", action: open }];
    var many = names.length > 1, own = names.filter(function (n) { return byWord(S.no[n]); }), out = S.channels.map(function (c) {
      var all = names.every(function (n) { return has(n, c.id); });
      return { raw: true, icon: "\u25cf", dot: colour(c), label: c.name, checked: all, hint: !many && stands(names[0], c.id) === "by" ? "there by its mark; a click takes it off" : "", action: function () { tag(names, c.id, all ? "out" : "in"); } };
    });
    out.push({ sep: true });
    if (!many || names.length <= 12) out.push(S.channels.length > 1 ? { ui: "list-start", label: "Next on the air", items: S.channels.map(function (c) { return { raw: true, icon: "\u25cf", label: c.name, action: function () { next(names, c); } }; }) } : { ui: "list-start", label: "Next on the air", action: function () { next(names, S.channels[0]); } });
    if (own.length) out.push({ ui: "check", label: "I have the right to broadcast it", hint: "an imported recording or a cover goes out only by your word", action: function () { rights(own); } });
    out.push({ ui: "undo-2", label: "Leave it to its marks", hint: "no tag of yours: the channels take it, or not, by its marks", action: function () { tag(names, "all", null); } },
      { ui: "ban", label: "Never on the air", hint: "off every channel, whatever its marks", danger: true, action: function () { tag(names, "all", "out"); } });
    return out;
  }
  function item(names) { return S.on ? { ui: "headphones", icon: "\ud83c\udfa7", label: names.length > 1 ? "Radio: " + names.length : "Radio", items: rows(names) } : null; }
  function click(name, at) {
    if (S.no[name] && !has(name) && !/^(import|cover|silence)$/.test(S.no[name].why)) return say(put("Not for the air: {0}", t(S.no[name].say)), true);
    if (S.channels.length === 1 && (!S.no[name] || S.no[name].why === "silence" || byWord(S.no[name]))) return tag([name], S.channels[0].id, has(name) ? "out" : "in");
    var r = at.getBoundingClientRect();
    window.HeresyMenu.open(r.left, r.bottom + 4, rows([name]));
  }
  function bulk(names) { var b = $("collRadio"); if (b) b.hidden = !S.on || !names.length; }
  function filters() {
    if (!S.on) return [];
    return [{ label: "On the radio", items: [["__radio", "on the air", "headphones"]].concat(S.channels.length > 1 ? S.channels.map(function (c) { return ["__radio:" + c.id, c.name, "headphones"]; }) : []) }];
  }

  if ($("radioOn")) $("radioOn").addEventListener("change", function () {
    var b = this;
    ask("switch", { on: b.checked }).then(function () {
      if (b.checked) say(t("The Broadcaster stands in the bar now, right of the Librarian"));
      if (!b.checked && S.air.length) say(t("Its button and the headphones are gone; what is on the air plays on"));
      setTimeout(load, b.checked ? 400 : 0);
      setTimeout(cards, 900);
    }, function (e) { b.checked = S.on; say(e.message, true); });
  });
  if ($("defaultsReset")) $("defaultsReset").addEventListener("click", function () { if (S.on) ask("switch", { on: false }).then(load); });
  if ($("collRadio")) $("collRadio").addEventListener("click", function () { var r = this.getBoundingClientRect(); window.HeresyMenu.open(r.left, r.bottom + 4, rows(window.HeresyCollection.selected())); });
  document.addEventListener("visibilitychange", function () { if (!document.hidden && S.on && Date.now() - S.at > 15000) load(); });
  setInterval(function () { if (!document.hidden && S.on) load(); }, 60000);
  window.addEventListener("ruach-marks", function () { if (S.on) { clearTimeout(S.soon); S.soon = setTimeout(tags, 1500); } });   // a gem given or taken moves a take on or off a channel
  window.HeresyBroadcaster = { on: function () { return S.on; }, cardBtn: cardBtn, click: click, item: item, filters: filters, has: has, bulk: bulk, open: open, load: load, state: function () { return S; } };
  function cards() { if (window.HeresyCollection && window.HeresyCollection.repaint && document.querySelector("#collGrid .coll-card")) window.HeresyCollection.repaint(); }   // drawn before the switch was known, or with it another way
  load().then(function () { if (S.on) cards(); });
})();
