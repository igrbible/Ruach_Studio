// HERESY 3483 (after the prototype of Fixou, fixou5576, PR #44 and discussion 43; the code is the Studio's own): Send to VirtualDJ. The lab copies a take
// and the original it was made from into the export folder and asks VirtualDJ over OSC to load them on deck A and deck B (lab/virtualdj.py); playback is
// never started. UDP gives no answer, so the page says «commands sent», never «loaded». Here: the switch and its four fields in Engine → Defaults (kept by
// the lab, off until turned on), the take's menu row, and the checked takes' button while exactly two are checked.
(function () {
  "use strict";
  var S = null, busy = false, SCOPE = (function () { try { return new URLSearchParams(location.search).get("scope") || ""; } catch (e) { return ""; } })();
  var FIELDS = { vdjHost: "host", vdjPort: "port", vdjFolder: "folder", vdjSeen: "seen_as" };

  function $(id) { return document.getElementById(id); }
  function t(s) { return window.RuachI18n && window.RuachI18n.t ? window.RuachI18n.t(s) : s; }
  function fill(s, a, b) { return s.replace(/\{([01])\}/g, function (m, i) { return i === "0" ? a : b; }); }
  function put(s, a, b) { return fill(t(s), a, b); }
  function say(text, kind) { if (window.HeresyToast) window.HeresyToast(text, kind); }
  function url(path) { return "/lab/virtualdj" + path + (SCOPE ? "?scope=" + encodeURIComponent(SCOPE) : ""); }
  function ask(path, body) {
    return fetch(url(path), body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : undefined).then(function (r) {
      return r.json().catch(function () { return {}; }).then(function (j) {
        if (r.ok) return j;
        var e = new Error(j.error || "HTTP " + r.status); e.status = r.status; throw e;
      });
    });
  }
  function on() { return !!(S && S.enabled); }

  // ------------------------------------------------------------------ Engine → Defaults
  function status(text, bad) {                         // in English: the page's language is laid over it, and again when it changes
    var p = $("vdjSay");
    if (!p) return;
    p.textContent = text;
    p.classList.toggle("is-bad", !!bad);
  }
  function paint() {
    if (!$("vdjOn")) return;
    $("vdjOn").disabled = !S;
    $("vdjOn").checked = on();
    $("vdjSet").hidden = !on();
    if (!S) return;
    Object.keys(FIELDS).forEach(function (id) { if (document.activeElement !== $(id)) $(id).value = S[FIELDS[id]]; });
    if (S.why) status(S.why, true);
    else status(fill("Commands go to {0}, files to {1}. VirtualDJ sends no answer, so the Studio cannot tell whether a deck has loaded", S.host + ":" + S.port, S.folder));
    $("vdjNote").textContent = S.note;
    $("vdjNote").hidden = !S.note;
  }
  function taken(state) { S = state; paint(); if (window.HeresyCollection && window.HeresyCollection.selected) bar(window.HeresyCollection.selected()); }
  function save(change) {
    return ask("", change).then(taken, function (e) {
      if (change.enabled !== undefined) { paint(); say(put("Not saved: {0}", t(e.message)), "bad"); }
      else status(fill("Not saved: {0}", e.message), true);   // what was typed stays in its field, to be put right
    });
  }
  function load(left) {
    ask("").then(taken, function (e) { if (e.status !== 404 && left > 0) setTimeout(function () { load(left - 1); }, 20000); });   // a lab still starting is asked again
  }

  // ------------------------------------------------------------------ the sending
  function send(names) {
    if (busy) return Promise.resolve(null);
    busy = true;
    var slow = setTimeout(function () { say(t("Copying the audio for VirtualDJ…")); }, 800);
    return ask("/send", names.length > 1 ? { a: names[0], b: names[1] } : { a: names[0] }).then(function (d) {
      // HERESY 3584: what went that is not the take as it was sung, or not the take it was made from
      var also = [d.a_remaster && "Deck A has this take's own Remaster", d.b_recording && "Deck B has the recording it was made from", d.b_remaster && "Deck B has that take's own Remaster"].filter(Boolean);
      say(put(d.sent > 1 ? "Commands sent to VirtualDJ at {0}: deck A and deck B. It sends no answer: look at its decks"
                         : "Commands sent to VirtualDJ at {0}: deck A only, since the Studio has no original of this take. It sends no answer: look at its deck", d.host + ":" + d.port) + also.map(function (x) { return ". " + t(x); }).join(""), "good");
      if (d.note) say(t(d.note), "bad");
      return d;
    }, function (e) { say(put("Not sent to VirtualDJ: {0}", t(e.message)), "bad"); return null; })
      .then(function (d) { clearTimeout(slow); busy = false; return d; });
  }
  function title(name) {
    var r = window.HeresyCollection && window.HeresyCollection.row ? window.HeresyCollection.row(name) : null, s = Array.from(String(r && r.title || name));
    return s.length > 24 ? s.slice(0, 23).join("") + "…" : s.join("");
  }
  // a take's menu row; two checked: the first checked on deck A, the second on deck B; more: none
  function item(names) {
    if (!on() || names.length > 2) return null;
    return { icon: "\u25c9", ui: "disc", label: names.length > 1 ? "Send 2 to VirtualDJ" : "Send to VirtualDJ",
             hint: names.length > 1 ? put("deck A: {0} · deck B: {1}", title(names[0]), title(names[1])) : "deck A: this take · deck B: the one it was made from",
             action: function () { send(names.slice()); } };
  }
  function bar(names) { if ($("collVdj")) $("collVdj").hidden = !on() || names.length !== 2; }

  if ($("vdjOn")) {
    $("vdjOn").addEventListener("change", function () { save({ enabled: this.checked }); });
    Object.keys(FIELDS).forEach(function (id) {
      $(id).addEventListener("change", function () { var c = {}; c[FIELDS[id]] = this.value; save(c); });
    });
  }
  if ($("defaultsReset")) $("defaultsReset").addEventListener("click", function () { if (on()) save({ enabled: false }); });   // off again; its address and folders stay
  if ($("collVdj")) $("collVdj").addEventListener("click", function () { var n = window.HeresyCollection.selected(); if (n.length === 2) send(n); });
  window.HeresyVirtualDJ = { on: on, item: item, send: send, bar: bar, load: function () { load(0); } };
  load(15);
})();
