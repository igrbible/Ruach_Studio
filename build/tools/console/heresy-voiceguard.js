// HERESY 3530: «A voice is heard in this instrumental». A new instrumental, once it is ready, is asked of the lab (GET /lab/voice, lab/voiceguard.py): its
// voice split off as the Refiner splits it and weighed, the last of the Studio's jobs. Where one is heard, the take's card says so in words with two
// buttons: sung again with new seeds (the library's own Regenerate: the new take in its place, the old one kept), or fine as it is, which the lab
// remembers. The switch stands in Engine → Defaults; by itself it is on only where a card the engine does not sing on has room for the split
// (the lab says so: way «card»; «own», the engine's own card alone, between the songs, and «processor» wait for the user's word). Nothing is asked of a sung song. The page only asks and shows: closed meanwhile, the lab goes on, and the marks are there later.
(function () {
  "use strict";
  var KEY = "yue2.voiceGuard", EVERY = 15000;
  var S = { marks: {}, pending: [], way: null, timer: 0, asking: false };

  function $(id) { return document.getElementById(id); }
  function t(s) { return window.RuachI18n && window.RuachI18n.t ? window.RuachI18n.t(s) : s; }
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function recall() { try { return localStorage.getItem(KEY); } catch (e) { return null; } }
  function say(text, kind, act) { if (window.HeresyToast) window.HeresyToast(text, kind, act); }
  function HC() { return window.HeresyCollection; }
  function clock(s) { var m = Math.floor(s / 60), r = Math.floor(s - m * 60); return m + ":" + (r < 10 ? "0" : "") + r; }
  function title(name) { var r = HC() && HC().row ? HC().row(name) : null; return (r && r.title) || name; }
  function on() { var v = recall(); return S.way !== "" && (v === "on" || (v !== "off" && S.way === "card")); }

  // ------------------------------------------------------------------ the switch: its rest is the lab's word, what is chosen is kept as every default is
  function paintSwitch() {
    var c = $("voiceGuard");
    if (!c) return;
    if (S.way === "card") { delete c.dataset.defOn; c.dataset.defOff = "off"; } else { delete c.dataset.defOff; c.dataset.defOn = "on"; }
    c.checked = on();
    c.disabled = S.way === "";                       // the stems' models are not here: nothing to hear with
    if (S.way === "") c.closest("label").dataset.tip = "It hears with the stems' models, and they are not here yet: Engine → Models and LoRAs brings them";
    if (window.HeresyInstru) window.HeresyInstru.paint();   // HERESY 3584: said on the Musician's card too
  }

  // ------------------------------------------------------------------ what the lab has heard
  function refresh() {
    if (S.asking) return Promise.resolve();
    S.asking = true;
    clearTimeout(S.timer);
    return fetch("/lab/voice/marks").then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; }).then(function (d) {
      S.asking = false;
      if (!d) { if (S.pending.length) S.timer = setTimeout(refresh, EVERY); return; }   // the lab away for a moment, or one without the guard
      var was = S.pending, before = JSON.stringify(S.marks);
      S.marks = d.marks || {}; S.pending = d.pending || []; S.way = typeof d.way === "string" ? d.way : null;
      was.filter(function (n) { return S.marks[n]; }).forEach(function (n) {
        say(t("A voice is heard in the instrumental “{0}”").replace("{0}", title(n)), "warn", { label: t("Sing again with another seed"), fn: function () { again(n); } });
      });
      if (JSON.stringify(S.marks) !== before) repaint();
      paintSwitch();
      if (S.pending.length) S.timer = setTimeout(refresh, EVERY);
    });
  }
  function repaint() {
    if (window.ruachPaintLibrary) window.ruachPaintLibrary();
    if (HC() && HC().repaint) HC().repaint();
  }

  // ------------------------------------------------------------------ a run ended here
  function instrumental(req) {                         // as the Librarian reads a take: the box, the style's first word, or no word to sing
    if (!req) return true;                             // not known here: the lab decides
    if (typeof req.instrumental === "boolean") return req.instrumental;
    return /^\s*instrumental\b/i.test(req.style || "") || !String(req.lyrics || "").replace(/\[[^\]]*\]/g, "").trim();
  }
  function landed(job, names) {
    if (!on() || !instrumental(job.request)) return;
    Promise.all(names.map(function (n) { return fetch("/lab/voice?run=1&name=" + encodeURIComponent(n)).catch(function () {}); })).then(refresh);
  }

  // ------------------------------------------------------------------ the mark and its two buttons
  function badge(name) {
    var m = S.marks[name];
    if (!m) return "";
    return '<span class="voice-ask"><span class="coll-badge voice" data-tip="' + esc(t("The guard split off what it takes for a voice: at {0} its loudest ten seconds stand {1} dB beside the whole. It can be wrong: a lead synth, a flute or a choir pad may pass for a voice. Of 120 clean instrumentals it named 10; of 72 with a voice it missed 1").replace("{0}", clock(m.at)).replace("{1}", String(m.db).replace("-", "−"))) + '">' +
      esc(t("A voice is heard in this instrumental")) + "</span>" +
      '<button type="button" class="btn ghost small" data-voice-again="' + esc(name) + '" data-tip="' + esc(t("The same style and settings with new seeds. The new take takes this one's place, and this one is kept in “Sourced for Regeneration”")) + '">' + esc(t("Sing again with another seed")) + "</button>" +
      '<button type="button" class="btn ghost small" data-voice-fine="' + esc(name) + '" data-tip="' + esc(t("The mark goes, and this take is not asked about again")) + '">' + esc(t("It is fine")) + "</button></span>";
  }
  function again(name) {
    if (window.ruachRegenAsk) window.ruachRegenAsk([name]);
    setTimeout(refresh, EVERY);
  }
  function fine(name) {
    var kept = S.marks[name];
    delete S.marks[name];
    repaint();
    fetch("/lab/collection", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ op: "voice-fine", names: [name] }) }).then(function (r) {
      if (!r.ok) return r.json().catch(function () { return {}; }).then(function (j) { throw new Error(j.error || "HTTP " + r.status); });
    }).catch(function (e) { if (kept) S.marks[name] = kept; repaint(); say(e.message, "bad"); });
  }
  window.addEventListener("click", function (e) {      // before the card's own click (it plays the take)
    var b = e.target && e.target.closest ? e.target.closest("[data-voice-again], [data-voice-fine]") : null;
    if (!b) return;
    e.preventDefault(); e.stopPropagation();
    if (b.dataset.voiceFine) fine(b.dataset.voiceFine); else again(b.dataset.voiceAgain);
  }, true);
  document.addEventListener("change", function (e) {
    if (e.target && e.target.id === "voiceGuard" && !e.target.checked) fetch("/lab/voice/off", { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" }).then(refresh, function () {});
  });

  window.HeresyVoice = { on: on, landed: landed, badge: badge, refresh: refresh, paintSwitch: paintSwitch, state: S };
})();
