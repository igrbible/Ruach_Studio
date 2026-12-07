// HERESY 1027: the page's settings (its yue2.* keys in the browser's storage) mirrored to disk on
// Forge through the lab: the Studio's user/settings.json (since 02.10.2026; before, ~/.config/yue2_os, which the lab
// copies once). A cleared browser, a private window or another device gets them back.
//
// Load: before app.js reads anything, the file is read at once (a synchronous request for one
// small local file). Keys this browser lacks come from the file. Where both hold a key, the
// newer side wins: the file when it was written after this browser last wrote it (another
// device, or this browser's own storage cleared), this browser otherwise.
// Afterwards: every few seconds and when the page goes away, the keys that changed are sent,
// with the ones removed on purpose. The file merges them; it never forgets a key it was not
// told to. When most keys vanish at once (site data cleared under a live page), that is not a
// choice to forget: no removals are sent. Only the Engine room's Reset empties the file.
// The Civitai key (HERESY 1360) and the running-jobs list stay in the browser only: the file is served to anyone on the network who
// opens the page, and the jobs belong to one session. HERESY 2097: the OpenRouter key lives in the lab (user/secrets.json, never served); a key a
// browser kept before that is moved there by the page once and leaves the browser, and until then it never goes into this file either.
(function () {
  "use strict";

  var PREFIX = "yue2.", STAMP = "yue2.savedAt";
  var KEEP_LOCAL = { "yue2.orKey": 1, "yue2.jobs": 1, "yue2.savedAt": 1, "yue2.civitaiKey": 1 };   // HERESY 1360: the Civitai key too
  // HERESY 2138 (the audit of 06.11.2026, 2.3): the move to https (heresy-https.js move) handed the whole storage over plain http, a key with Remember
  // too. Of what stays local here, the running jobs and the stamp are this browser's state and go with the page; everything else is a secret and stays
  // in the page it was typed into. One list, read there (HeresySettings.secrets): a key added to KEEP_LOCAL stays behind unless it is named below
  var MOVES_TO_HTTPS = { "yue2.jobs": 1, "yue2.savedAt": 1 };
  // HERESY 3288: the players' equalizer (heresy-eq.js) stays in this browser and out of the file: a curve is for the headphones or speakers of this
  // machine, and another device keeps its own; the Engine's Reset still clears it here
  var BROWSER_ONLY = /^yue2\.eq\./;
  var SECRETS = Object.freeze(Object.keys(KEEP_LOCAL).filter(function (k) { return !MOVES_TO_HTTPS[k]; }));
  // ?scope=NAME in the page address keeps a separate file (a test page must not write into yours)
  var SCOPE = (function () { try { return new URLSearchParams(location.search).get("scope") || ""; } catch (e) { return ""; } })();
  var URL = "/lab/settings" + (SCOPE ? "?scope=" + encodeURIComponent(SCOPE) : "");
  var known = {};           // what the file holds as far as this page knows: key -> value
  var ok = true, met = false, sending = false, toldRO = "";

  function ls() { try { return window.localStorage; } catch (e) { return null; } }
  function collect() {
    var s = ls(), keys = {};
    if (!s) return keys;
    for (var i = 0; i < s.length; i++) {
      var k = s.key(i);
      if (k && k.indexOf(PREFIX) === 0 && !KEEP_LOCAL[k] && !BROWSER_ONLY.test(k)) keys[k] = s.getItem(k);
    }
    return keys;
  }
  function send(payload, beacon) {
    var text = JSON.stringify(payload);
    if (beacon && navigator.sendBeacon) return Promise.resolve(navigator.sendBeacon(URL, new Blob([text], { type: "application/json" })));
    return fetch(URL, { method: "POST", headers: { "Content-Type": "application/json" }, body: text }).then(function (r) { ok = r.ok; return r.ok; });
  }

  // ---- 1. restore, before the page reads its settings
  (function restore() {
    var s = ls();
    if (!s) return;
    try {
      var x = new XMLHttpRequest();
      x.open("GET", URL, false);
      x.send();
      if (x.status !== 200) { ok = false; return; }
      var disk = JSON.parse(x.responseText) || {}, keys = disk.keys || {};
      met = true;
      var mine = parseFloat(s.getItem(STAMP) || "0"), diskNewer = (disk.saved_at || 0) > mine, local = collect();
      // A browser that holds settings but has never written the file (the first visit after this
      // patch) keeps its own where both have a key: the file may hold another browser's.
      if (!mine && Object.keys(local).length) diskNewer = false;
      Object.keys(keys).forEach(function (k) {
        if (k.indexOf(PREFIX) !== 0 || KEEP_LOCAL[k] || BROWSER_ONLY.test(k)) return;
        if (!(k in local) || diskNewer) s.setItem(k, keys[k]);
      });
      // HERESY 3023 (the review, 26.11.2026: a draft taken out of the claude scope's file came back from a probe page's storage, sent as new): a key the
      // file says was removed on purpose after this browser last wrote goes from this browser too, never sent back; one written here since stays
      var gone = disk.removed_at || {};
      Object.keys(local).forEach(function (k) {
        if (!(k in keys) && typeof gone[k] === "number" && gone[k] > mine) s.removeItem(k);
      });
      known = keys;
      if (keys["yue2.theme"] && (diskNewer || !("yue2.theme" in local))) document.documentElement.dataset.theme = keys["yue2.theme"];   // the head script ran first
    } catch (e) { ok = false; }
  })();

  // ---- 2. write back what changes
  function push(beacon) {
    if (!met) return;       // the lab was down at load: this page's defaults must not overwrite the file
    // HERESY 2099: one at a time: on a stalled line a send every 4 s piled up behind the first (the next push sends what is still not on disk)
    if (sending && !beacon) return;
    var now = collect(), changed = {}, removed = [];
    Object.keys(now).forEach(function (k) { if (known[k] !== now[k]) changed[k] = now[k]; });
    Object.keys(known).forEach(function (k) { if (!(k in now)) removed.push(k); });
    var before = Object.keys(known).length;
    if (removed.length > 3 && removed.length * 2 > before) removed = [];   // cleared, not chosen
    if (!Object.keys(changed).length && !removed.length) return;
    if (window.ruachLease && !window.ruachLease.mayWrite()) {   // HERESY 2081: a page that does not hold the Studio's lease (read-only, asking, left) sends nothing
      // HERESY 2098: and says so, once for each change, in a read-only window (nothing lost without a word)
      var sig = JSON.stringify([changed, removed]);
      if (window.ruachLease.state() === "read-only" && sig !== toldRO && !beacon && window.HeresyLink) { toldRO = sig; window.HeresyLink.refuse("the settings"); }
      return;
    }
    var at = Date.now() / 1000;
    try { ls().setItem(STAMP, String(at)); } catch (e) { /* storage off: the file is still written */ }
    var prev = known;
    known = Object.assign({}, known, changed);
    removed.forEach(function (k) { delete known[k]; });
    // HERESY 2011 (the audit, C9): an answer the lab refused (a full disk: 500) resolved as sent, and the keys were never sent again
    var back = function () { ok = false; known = prev; sending = false; };
    if (!beacon) sending = true;
    send({ saved_at: at, keys: changed, removed: removed }, beacon).then(function (sent) { sending = false; if (!sent) back(); }, back);
  }
  setTimeout(function () { push(false); }, 1500);   // a browser that has keys the file lacks writes them out
  setInterval(function () { push(false); }, 4000);
  window.addEventListener("pagehide", function () { push(true); });
  document.addEventListener("visibilitychange", function () { if (document.visibilityState === "hidden") push(true); });

  // ---- 3. reset (the Engine room's button): the browser's keys and the file, then a fresh page
  function reset() {
    var s = ls();
    met = false;            // nothing more from this page
    if (s) Object.keys(collect()).concat([STAMP]).forEach(function (k) { s.removeItem(k); });
    if (s) for (var i = s.length - 1; i >= 0; i--) { var bk = s.key(i); if (bk && BROWSER_ONLY.test(bk)) s.removeItem(bk); }   // HERESY 3288
    return send({ reset: true, saved_at: Date.now() / 1000, keys: {}, removed: [] })
      .then(function () { location.reload(); }, function () { location.reload(); });
  }

  window.HeresySettings = { reset: reset, flush: function () { push(false); }, reachable: function () { return ok && met; }, secrets: SECRETS };
})();
