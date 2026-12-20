// HERESY 3288 (Viktor 06.12.2026: «About my new ADAM Audio H200 headphones: they have a DAW plugin that is really nothing more than an EQ preset. How
// about adding post-processing to the mega-player and the comparator: a 20-band equalizer with a few dozen presets? An SVG button; in an overlay
// popup, a preset choice or manual EQ setting; bypass by default.»): the players' equalizer, its button, its popup and its setting. One setting for
// the footer's player and every version of the compare window, so a comparison stays fair.
// HERESY 3289 (Viktor 06.12.2026: «Херово, что нужна перезагрузка страницы для сброса EQ. Напоминаю, мы договорились месяц назад не использовать Web
// Audio в плеерах, кроме как в DAW миксере. Web Audio нам постоянно рвал звук. Помнишь? Эту хрень нужно убрать и использовать стабильный аудиостример
// браузера, как у нас и было уже многие релизы… Я абсолютно против Web Audio»): 3288 put the curve in a Web Audio graph beside the element, which the
// players had left for good (2835, 2837: under-runs of 512 frames), and a MediaElementSource cannot be undone, so Bypass needed a reload. Now there is
// no Web Audio here at all, engaged or not: the curve is made into the take as the lift is made (heresy-rsaudio.js: the take whole in the page made
// once more with the curve in a worker; streamed, the lab's stream made with it, lab/lift_stream.py), and the element plays that copy through the
// browser's media pipeline as it plays any take. A preset, a fader let go or the preamp asks for a new copy (app.js and heresy-derived.js swap it in
// at the same second, as the lift's); Bypass puts the take's own file back at once (or its lifted copy with +dB), no reload ever. This module keeps
// the setting and draws the popup; the bands, the presets and the arithmetic are the Studio's one equalizer library (heresy-eqlib.js, its twin
// lab/eqlib.py): 30 third-octave bands, one row for both channels (linked stereo), the curve drawn from the bands' own analytic response.
// Viktor's critique of the first build of 3289 (06.12.2026, by hand in the compare window, the preamp at −5.3 dB for a band at +4.5): «zero does
// not hold across presets: the whole track's gain sometimes drops below the highest fader, which gets recalculated as the zero position… The base
// loudness of the wave must not change with fader movements, neither up nor down», and «to pull the neighbouring faders along with one fader into one
// smooth sinusoid», and «+ and − to adjust the sharpness of the curves' rise and fall». So: 0 dB is 0 dB. The preamp starts at 0.0 dB and stays
// where the hand leaves it; a fader or a preset never moves it (Auto followed the curve before, and took the level down with every boost). Auto is
// now a press, once: headroom made for the curve as it is then, and left there. A boost past full scale is cut flat by the lift's own clip, and
// the popup says by how much («over», measured in the copy made). Linked faders: a fader dragged takes its neighbours along a raised cosine, each at
// distance d of w bands moved by Δ·cos²(π·d/(2·(w+1))), so the curve stays one smooth wave; − and + make w narrower or wider (1 to 8, 3 first).
//
// Kept in this browser only (yue2.eq.on, .preset, .gains, .pre, .link, .w; heresy-settings.js leaves them out of the Studio's settings file: a
// curve belongs to the headphones or speakers of this machine). A first visit has none of them: bypassed, flat, the preamp at 0 dB, single faders.
// 3288's 20 gains kept are not 30: flat again; its «auto» preamp kept is 0 dB now.
// HERESY 3307 (Viktor 07.12.2026: «Увеличим немного оверлей эквалайзера и добавим возможность сохранять пользовательские пресеты?», «И в EQ графе допиши
// ещё разделители зон: sub-low, low, low-mid, mid, low-high, high ...»): the popup a little larger (1180 px wide, its faders and its curve taller as the
// window allows); his own presets, the curve's 30 bands and its preamp under a name, kept by the lab in the library of presets (user/presets.json, kind
// «eq», presets-SCOPE.json for a test page: every device of his sees them), listed first as «My presets», saved, renamed and deleted in the page's own
// dialogs; one of them chosen puts its bands and its preamp back (a built-in preset moves the bands only, as before). The curve's seven zones (Sub 20–60 Hz,
// Low to 250, Low-mid to 500, Mid to 2k, High-mid to 6k, High to 12k, Air to 20k) between thin dividers, their names in a strip over the curve, never
// over its dots. The same library and the same list for the footer's player and the compare window (and the Musician and the Refiner when they take it).
(function () {
  "use strict";
  var L = window.RuachEq;
  if (!L) return;
  var BANDS = L.bands, N = BANDS.length, LIST = L.presets;
  var K_ON = "yue2.eq.on", K_PRESET = "yue2.eq.preset", K_GAINS = "yue2.eq.gains", K_PRE = "yue2.eq.pre", K_LINK = "yue2.eq.link", K_W = "yue2.eq.w";
  var G_MAX = L.G_MAX, PRE_LO = L.PRE_LO, PRE_HI = L.PRE_HI, W_LO = 1, W_HI = 8, W_FIRST = 3;
  var S = { on: false, preset: "flat", gains: zeros(), pre: 0, link: false, w: W_FIRST, drag: null, over: null, ver: 0, peakAt: -1, peak: 0, timer: 0, mine: [], mineAt: 0, lastMine: "", zones: null,
            making: 0, why: "", sent: "", pop: null, anchor: null, btns: [], chips: [], query: "" };

  function t(s) { return window.RuachI18n && window.RuachI18n.t ? window.RuachI18n.t(s) : s; }
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function zeros() { var a = []; for (var i = 0; i < N; i++) a.push(0); return a; }
  function recall(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function keep(k, v) { try { if (v === null) localStorage.removeItem(k); else localStorage.setItem(k, v); } catch (e) { /* a private window: this page only */ } }
  function clampG(x) { x = +x; if (!isFinite(x)) x = 0; return Math.max(-G_MAX, Math.min(G_MAX, Math.round(x * 2) / 2)); }   // a fader's own step
  function clampN(x) { x = +x; if (!isFinite(x)) x = 0; return Math.max(-G_MAX, Math.min(G_MAX, Math.round(x * 10) / 10)); }   // a neighbour moved along: 0.1 dB
  function clampPre(x) { x = +x; if (!isFinite(x)) x = 0; return Math.max(PRE_LO, Math.min(PRE_HI, Math.round(x * 10) / 10)); }
  // HERESY 3307: his own presets, as the lab's library keeps them ({name, saved, curve: {pre, gains}}), «u:NAME» among the ids
  var SCOPE = (function () { try { return new URLSearchParams(location.search).get("scope") || ""; } catch (e) { return ""; } })();
  var P_GET = "/lab/presets?kind=eq" + (SCOPE ? "&scope=" + encodeURIComponent(SCOPE) : ""), P_POST = "/lab/presets" + (SCOPE ? "?scope=" + encodeURIComponent(SCOPE) : "");
  var MINE_WHY = "Your own preset: its 30 bands and its preamp as you saved them";
  function mineOf(id) {
    if (typeof id !== "string" || id.indexOf("u:") !== 0) return null;
    var n = id.slice(2), m = S.mine.filter(function (x) { return x.name === n; })[0], c = m && m.curve;
    if (!c || !Array.isArray(c.gains) || c.gains.length !== N) return null;
    return { id: id, name: n, group: "My presets", why: MINE_WHY, source: "", gains: c.gains.map(clampN), pre: clampPre(c.pre), mine: true };
  }
  function presetOf(id) { for (var i = 0; i < LIST.length; i++) if (LIST[i].id === id) return LIST[i]; return mineOf(id); }
  function nameOf() { var p = presetOf(S.preset); return p ? p.name : "Your own curve"; }
  function signed(x, d) { var s = (Math.abs(x) < 0.05 ? 0 : x).toFixed(d == null ? 1 : d); return (x > 0.05 ? "+" : x < -0.05 ? "−" : "") + s.replace("-", ""); }
  function icon(n) { return window.HeresyIcons && window.HeresyIcons.ui ? window.HeresyIcons.ui(n) : ""; }

  // ------------------------------------------------------------------ what is kept
  function load() {
    S.on = recall(K_ON) === "1";
    var id = recall(K_PRESET), g = null;
    try { g = JSON.parse(recall(K_GAINS) || "null"); } catch (e) { g = null; }
    if (Array.isArray(g) && g.length === N && g.every(function (x) { return typeof x === "number" && isFinite(x); })) S.gains = g.map(clampN);
    else if (presetOf(id)) S.gains = presetOf(id).gains.slice();
    else S.gains = zeros();                            // 3288's twenty, or nothing kept
    S.preset = id && (presetOf(id) || id.indexOf("u:") === 0) ? id : (S.gains.some(Boolean) ? "custom" : "flat");   // 3307: his own, named once the lab answers
    var p = recall(K_PRE);
    S.pre = p === null || p === "auto" ? 0 : clampPre(parseFloat(p));   // «auto» kept by the first build: 0 dB, as every first visit
    S.link = recall(K_LINK) === "1";
    var w = parseInt(recall(K_W), 10);
    S.w = w >= W_LO && w <= W_HI ? w : W_FIRST;
    S.ver++;
  }
  function save() {
    var first = !S.on && S.preset === "flat" && !S.pre && !S.link && S.w === W_FIRST && S.gains.every(function (x) { return x === 0; });
    if (first) { [K_ON, K_PRESET, K_GAINS, K_PRE, K_LINK, K_W].forEach(function (k) { keep(k, null); }); return; }   // as a first visit: nothing kept
    keep(K_ON, S.on ? "1" : null);
    keep(K_PRESET, S.preset);
    keep(K_GAINS, JSON.stringify(S.gains));
    keep(K_PRE, S.pre ? String(S.pre) : null);
    keep(K_LINK, S.link ? "1" : null);
    keep(K_W, S.w === W_FIRST ? null : String(S.w));
  }

  // ------------------------------------------------------------------ the curve (the library's analytic response)
  var DRAW = (function () { var a = []; for (var i = 0; i < 300; i++) a.push(20 * Math.pow(1000, i / 299)); return a; })();
  // HERESY 3307 (his «sub-low, low, low-mid, mid, low-high, high ...»): the zones marked on the curve, the edges the engineers' usual ones
  var ZONES = [["Sub", 20, 60], ["Low", 60, 250], ["Low-mid", 250, 500], ["Mid", 500, 2000], ["High-mid", 2000, 6000], ["High", 6000, 12000], ["Air", 12000, 20000]];
  function peak() { if (S.peakAt !== S.ver) { S.peak = L.peak(S.gains); S.peakAt = S.ver; } return S.peak; }
  function preDb() { return S.pre; }                  // where the hand left it, 0 dB first: never the curve's
  // what the players make into the take: null while bypassed, or with a flat curve and no preamp (the take's own file then, bit for bit)
  function params() {
    if (S.pv) return S.pv.g ? { pre: S.pv.pre, f: BANDS.slice(), g: S.pv.g.slice() } : null;   // HERESY 3476: the EQ Transformation Preview's curve, or none
    if (!S.on) return null;
    var pre = preDb();
    if (!pre && !S.gains.some(Boolean)) return null;
    return { pre: pre, f: BANDS.slice(), g: S.gains.slice() };
  }
  function sig() { var p = params(); return p ? L.param(p.pre, p.g) : ""; }

  // ------------------------------------------------------------------ changes: the setting at once, a new copy once the hand lets go
  // HERESY 3476: while the EQ Transformation Preview is open, the players make its preset with the version's own gain into the take ({pre, g}; g null: the
  // take's own file); null: the setting here again, which it never touches
  function preview(o) { S.pv = o ? { pre: +o.pre || 0, g: Array.isArray(o.g) ? o.g.map(Number) : null } : null; emit(); }
  function emit() {
    var s = sig();
    if (s === S.sent) return;                          // the same curve as the players have: nothing to make
    S.sent = s; S.why = "";
    try { window.dispatchEvent(new CustomEvent("ruach-eq", { detail: { sig: s, on: S.on } })); } catch (e) { /* an old browser */ }
  }
  function changed(final) {                            // final: a choice, or a fader or the preamp let go; a drag only redraws
    S.ver++;
    save();
    clearTimeout(S.timer); S.timer = 0;
    if (final === "now") emit();
    else if (final) S.timer = setTimeout(emit, 250);
    paintAll();
  }
  function setOn(v) { S.on = !!v; changed("now"); }   // Bypass: the take's own sound back at once
  function choose(id) {   // a built-in one: its gains only, the preamp stays; his own (3307): its gains and its preamp, as he saved them
    var p = presetOf(id); if (!p) return;
    S.preset = id; S.gains = p.gains.slice(); S.on = true; S.drag = null;
    if (p.mine) { S.pre = p.pre; S.lastMine = p.name; }
    changed("now");
  }
  // HERESY 3307: his own presets from the lab and back (the page's own dialogs ask the names and the deletion)
  function say(text, kind) { if (window.HeresyToast) window.HeresyToast(text, kind); }
  function mineLoad() {
    return fetch(P_GET).then(function (r) { return r.json().then(function (j) { if (!r.ok) throw new Error(j.error || "HTTP " + r.status); return j; }); })
      .then(function (j) { S.mine = Array.isArray(j.eqs) ? j.eqs : []; S.mineAt = Date.now(); S.mineErr = ""; paintList(); paintButtons(); },
            function (e) { S.mineErr = e.message; paintList(); });
  }
  function mineSend(o) {
    return fetch(P_POST, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(Object.assign({ kind: "eq" }, o)) })
      .then(function (r) { return r.json().then(function (j) { if (!r.ok) throw new Error(j.error || "HTTP " + r.status); return j; }, function () { throw new Error("HTTP " + r.status); }); })
      .then(function (j) { S.mine = Array.isArray(j.eqs) ? j.eqs : S.mine; S.mineAt = Date.now(); paintList(); return j; });
  }
  function nextName() {
    var used = {}; S.mine.forEach(function (m) { used[m.name] = 1; });
    for (var i = 1; ; i++) { var n = t("My curve {0}").replace("{0}", i); if (!used[n]) return n; }
  }
  function saveMine() {
    var Dg = window.HeresyDialog; if (!Dg) return null;
    var base = S.lastMine && S.mine.some(function (m) { return m.name === S.lastMine; }) ? S.lastMine : nextName(), curve = { pre: S.pre, gains: S.gains.slice() };
    return Dg.prompt(t("Save the curve as a preset") + "\n\n" + t("Its 30 bands and its preamp under a name of yours, for every device of yours"), base, { name: true, max: 60, ok: t("Save") })
      .then(function (name) {
        name = String(name || "").trim();
        if (!name) return null;
        var had = S.mine.some(function (m) { return m.name === name; });
        return (had ? Dg.confirm(t("«{0}» is one of your presets already").replace("{0}", name) + "\n\n" + t("Replace its curve with this one?"), { ok: t("Replace") }) : Promise.resolve(true))
          .then(function (yes) {
            if (!yes) return null;
            return mineSend({ op: "put", name: name, data: curve }).then(function () {
              S.preset = "u:" + name; S.lastMine = name; changed(false); say(t("Saved: «{0}»").replace("{0}", name)); return name;
            });
          });
      }).catch(function (e) { say(t("Your presets could not be kept: {0}").replace("{0}", e.message), "bad"); return null; });
  }
  function renameMine(name) {
    var Dg = window.HeresyDialog; if (!Dg) return null;
    return Dg.prompt(t("Rename the preset «{0}»").replace("{0}", name), name, { name: true, max: 60, ok: t("Rename") })
      .then(function (to) {
        to = String(to || "").trim();
        if (!to || to === name) return null;
        if (S.mine.some(function (m) { return m.name === to; })) { say(t("Another of your presets is named «{0}»").replace("{0}", to), "bad"); return null; }
        return mineSend({ op: "rename", name: name, to: to }).then(function () {
          if (S.preset === "u:" + name) S.preset = "u:" + to;
          if (S.lastMine === name) S.lastMine = to;
          changed(false); say(t("Renamed: «{0}»").replace("{0}", to)); return to;
        });
      }).catch(function (e) { say(t("Your presets could not be kept: {0}").replace("{0}", e.message), "bad"); return null; });
  }
  function deleteMine(name) {
    var Dg = window.HeresyDialog; if (!Dg) return null;
    return Dg.confirm(t("Delete your preset «{0}»?").replace("{0}", name) + "\n\n" + t("Its curve goes from every device of yours; what plays now stays as it is"), { danger: true, ok: t("Delete") })
      .then(function (yes) {
        if (!yes) return false;
        return mineSend({ op: "delete", name: name }).then(function () {
          if (S.preset === "u:" + name) S.preset = "custom";   // the curve playing stays, now his own unnamed one
          if (S.lastMine === name) S.lastMine = "";
          changed(false); say(t("Deleted: «{0}»").replace("{0}", name)); return true;
        });
      }).catch(function (e) { say(t("Your presets could not be kept: {0}").replace("{0}", e.message), "bad"); return false; });
  }
  // linked: the fader dragged at its step, each neighbour at distance d (1…w) moved by Δ·cos²(π·d/(2·(w+1))) from where it stood as the drag began,
  // a raised cosine centred on the fader, so the curve stays one smooth wave; at d = w + 1 the weight is 0
  function linked(i, v) {
    if (!S.drag || S.drag.i !== i) S.drag = { i: i, base: S.gains.slice() };
    var base = S.drag.base, g = base.slice(), to = clampG(v), dv = to - base[i];
    g[i] = to;
    for (var d = 1; d <= S.w; d++) {
      var k = Math.pow(Math.cos(Math.PI * d / (2 * (S.w + 1))), 2);
      if (i - d >= 0) g[i - d] = clampN(base[i - d] + dv * k);
      if (i + d < N) g[i + d] = clampN(base[i + d] + dv * k);
    }
    return g;
  }
  function setBand(i, v, final) {
    if (S.link) S.gains = linked(i, v); else S.gains[i] = clampG(v);
    if (final) S.drag = null;                          // let go: the next drag starts from here
    S.preset = "custom"; S.on = true; changed(final);
  }
  function setOne(i, v) { S.drag = null; S.gains[i] = clampG(v); S.preset = "custom"; S.on = true; changed(true); }   // a double click: that fader alone
  function setPre(v, final) { S.pre = clampPre(v); changed(final); }
  function headroom() { setPre(L.autoPre(S.gains), true); }   // Auto, once: the curve's highest boost taken away now, and left there
  function setLink(v) { S.link = !!v; S.drag = null; changed(false); }
  function setW(v) { S.w = Math.max(W_LO, Math.min(W_HI, Math.round(+v) || W_FIRST)); S.drag = null; changed(false); }
  function reset() { S.on = false; S.preset = "flat"; S.gains = zeros(); S.pre = 0; S.link = false; S.w = W_FIRST; S.drag = null; changed("now"); }
  // what the players say of the copy they make (app.js, heresy-derived.js): being made, or why it could not be, and the copy itself: how far past
  // full scale its highest sample went before the cut (RuachStudioAudio's «over», in full scales: 1.2 is 1.6 dB past), for the curve it was made with
  function report(o) {
    o = o || {};
    if ("making" in o) S.making = Math.max(0, S.making + (o.making ? 1 : -1));
    if ("why" in o) S.why = o.why || "";
    if (o.copy && o.copy.eq) S.over = { sig: o.copy.eq, db: o.copy.over > 1 ? 20 * Math.log(o.copy.over) / Math.LN10 : 0 };
    paintAll();
  }
  function overDb() { var s = sig(); return S.over && s && S.over.sig === s ? S.over.db : null; }   // null: not measured (a stream, or not made yet)

  // ------------------------------------------------------------------ the popup
  var CMP_TIP = "The player's equalizer, one setting for every version, so the comparison stays fair. Grey, the default: bypassed, the raw sound, untouched. Lit: each version plays its copy made with the curve";
  function build() {
    var p = document.createElement("div");
    p.className = "eq-pop"; p.id = "eqPop"; p.hidden = true; p.tabIndex = -1;
    p.setAttribute("role", "dialog"); p.setAttribute("aria-label", "Equalizer");
    var fad = BANDS.map(function (f, i) {
      var hz = f >= 1000 ? (f / 1000) + "k" : String(f);
      return '<div class="eq-band"><span class="eq-v mono" translate="no">0</span>' +
        '<input type="range" class="eq-f" min="-' + G_MAX + '" max="' + G_MAX + '" step="0.5" value="0" data-band="' + i + '" aria-label="Band at ' + f + ' Hz">' +
        '<span class="eq-hz mono" translate="no">' + hz + "</span></div>";
    }).join("");
    p.innerHTML =
      '<div class="eq-head"><strong class="eq-title">Equalizer</strong>' +
        '<button type="button" class="eq-bypass" data-eq="bypass" aria-pressed="true" data-tip="Bypass: lit, the raw sound, untouched, the take\'s own file (the default); dark, the take plays its copy made with the curve">Bypass</button>' +
        '<span class="eq-linkbox"><button type="button" class="eq-hbtn eq-link" data-eq="link" aria-pressed="false" aria-label="Linked faders" data-tip="Linked faders: lit, a fader dragged takes its neighbours along a smooth bell, the curve one smooth wave; grey, the default: each fader alone. A double click still puts one fader back to 0 dB">' + icon("link") + "</button>" +
          '<button type="button" class="eq-hbtn eq-wb" data-eq="w-" aria-label="Sharper" data-tip="Sharper: a narrower bell, fewer neighbours go along with the fader you drag next (linked faders)">−</button>' +
          '<span class="eq-w mono" translate="no" data-tip="How many neighbours on each side go along with a linked fader">3</span>' +
          '<button type="button" class="eq-hbtn eq-wb" data-eq="w+" aria-label="Smoother" data-tip="Smoother: a wider bell, more neighbours go along with the fader you drag next (linked faders)">+</button></span>' +
        '<span class="eq-fill"></span>' +
        '<button type="button" class="eq-hbtn" data-eq="reset" data-tip="Back to the start: every band at 0 dB, the preamp at 0 dB, single faders, bypassed">Reset</button>' +
        '<button type="button" class="eq-hbtn eq-x" data-eq="close" aria-label="Close" data-tip="Close (Esc)">' + icon("x") + "</button></div>" +
      '<div class="eq-state" aria-live="polite"></div>' +
      '<div class="eq-body"><div class="eq-side"><div class="eq-findrow"><input type="search" class="eq-find" placeholder="Find a preset" aria-label="Find a preset" autocomplete="off" spellcheck="false">' +
        '<button type="button" class="eq-hbtn eq-save" data-eq="save" aria-label="Save the curve as a preset" data-tip="Save the curve as your own preset: its 30 bands and its preamp under a name, for every device of yours (the phone too)">' + icon("floppy") + "</button></div>" +   // HERESY 3307
        '<div class="eq-list" role="listbox" aria-label="Presets"></div></div>' +
        '<div class="eq-main" dir="ltr"><div class="eq-now"><span class="eq-name"></span></div><canvas class="eq-curve" aria-hidden="true"></canvas>' +
          '<div class="eq-faders" data-tip="One row for both channels: each band moves the left and the right together (linked stereo)">' + fad + "</div>" +
          '<div class="eq-prerow"><span class="eq-prek">Preamp</span><input type="range" class="eq-pref" min="' + PRE_LO + '" max="' + PRE_HI + '" step="0.1" value="0" aria-label="Preamp" data-tip="Preamp: 0 dB first, and where you leave it: no fader and no preset moves it, so the take keeps its own level. A boost past full scale is cut flat there, as the lift cuts, and «over» says by how much">' +
          '<span class="eq-prev mono" translate="no">0.0 dB</span>' +
          '<span class="eq-over mono" hidden data-tip="The copy playing went past full scale by this much at its highest and is cut flat there (the lift\'s own clip); lower the preamp by as much, or press Auto, to keep it whole"></span>' +
          '<button type="button" class="eq-auto" data-eq="auto" data-tip="Auto, once: the preamp set to take away the curve\'s highest boost, so nothing passes full scale for it; it stays there, a fader or a preset moved later does not move it">Auto</button></div></div></div>' +
      '<div class="eq-foot"><span class="eq-why"></span><span class="eq-srcbox"><span class="eq-srck">Source</span>: <span class="eq-src"></span></span></div>';
    document.body.appendChild(p);
    S.pop = p;
    paintList();
    p.addEventListener("click", function (e) {
      var b = e.target.closest("[data-eq]"), it = e.target.closest(".eq-item");
      if (it) return choose(it.dataset.id);
      if (!b) return;
      var a = b.dataset.eq;
      if (a === "close") return close();
      if (a === "bypass") return setOn(!S.on);
      if (a === "reset") return reset();
      if (a === "auto") return headroom();
      if (a === "link") return setLink(!S.link);
      if (a === "w-") return setW(S.w - 1);
      if (a === "w+") return setW(S.w + 1);
      if (a === "save") return saveMine();               // HERESY 3307: his own presets
      if (a === "ren") return renameMine(b.dataset.name);
      if (a === "del") return deleteMine(b.dataset.name);
    });
    p.addEventListener("input", function (e) {           // while the hand moves: the setting and the curve, no copy yet
      var f = e.target.closest(".eq-f");
      if (f) return setBand(+f.dataset.band, +f.value, false);
      if (e.target.classList.contains("eq-pref")) return setPre(+e.target.value, false);
      if (e.target.classList.contains("eq-find")) { S.query = e.target.value; paintList(); }
    });
    p.addEventListener("change", function (e) {          // let go: the copy is made
      var f = e.target.closest(".eq-f");
      if (f) return setBand(+f.dataset.band, +f.value, true);
      if (e.target.classList.contains("eq-pref")) return setPre(+e.target.value, true);
    });
    p.addEventListener("dblclick", function (e) { var f = e.target.closest(".eq-f"); if (f) setOne(+f.dataset.band, 0); });   // a fader back to 0 dB, alone even when linked
    return p;
  }
  function paintList() {
    var host = S.pop && S.pop.querySelector(".eq-list");
    if (!host) return;
    var q = S.query.trim().toLowerCase(), html = "", any = false;
    var mine = S.mine.filter(function (m) { return m && typeof m.name === "string" && (!q || m.name.toLowerCase().indexOf(q) >= 0 || t("My presets").toLowerCase().indexOf(q) >= 0); });
    if (S.mineErr) html += '<div class="eq-none eq-mine-err">' + esc(t("Your presets could not be read: {0}").replace("{0}", S.mineErr)) + "</div>";   // 3307: said, never an empty list that lies
    if (mine.length) {                                  // HERESY 3307: his own first, each with its rename and its delete
      any = true;
      html += '<div class="eq-grp eq-grp-mine" role="presentation">My presets</div>' + mine.map(function (m) {
        return '<div class="eq-mrow"><button type="button" role="option" class="eq-item eq-mine" data-id="' + esc("u:" + m.name) + '" aria-selected="false" translate="no" data-tip="' + esc(t(MINE_WHY)) + '">' + esc(m.name) + "</button>" +
          '<button type="button" class="eq-mact" data-eq="ren" data-name="' + esc(m.name) + '" aria-label="Rename" data-tip="Rename">' + icon("pencil") + "</button>" +
          '<button type="button" class="eq-mact" data-eq="del" data-name="' + esc(m.name) + '" aria-label="Delete" data-tip="Delete">' + icon("trash-2") + "</button></div>";
      }).join("");
    }
    L.groups.forEach(function (g) {
      var items = LIST.filter(function (p) {
        return p.group === g && (!q || p.name.toLowerCase().indexOf(q) >= 0 || t(p.name).toLowerCase().indexOf(q) >= 0 || t(g).toLowerCase().indexOf(q) >= 0);
      });
      if (!items.length) return;
      any = true;
      html += '<div class="eq-grp" role="presentation">' + esc(g) + "</div>" + items.map(function (p) {
        return '<button type="button" role="option" class="eq-item" data-id="' + esc(p.id) + '" aria-selected="false" data-tip="' + esc(p.why) + '">' + esc(p.name) + "</button>";
      }).join("");
    });
    host.innerHTML = any ? html : '<div class="eq-none">No preset matches</div>';
    paintPop();
  }
  function stateWords() {
    if (!S.on) return "Bypassed: the raw sound, untouched";
    if (!params()) return "Flat: the take's own file, untouched";
    if (S.why) return "The take plays as it is, without the curve: {0}".replace("{0}", S.why);
    if (S.making) return "Making the take's copy with the curve…";
    return "In the path: the take plays its copy made with the curve";
  }
  function paintPop() {
    var p = S.pop;
    if (!p || p.hidden) return;
    p.querySelector('[data-eq="bypass"]').setAttribute("aria-pressed", String(!S.on));
    p.classList.toggle("is-on", S.on);
    p.querySelector(".eq-state").textContent = stateWords();
    p.querySelector(".eq-name").textContent = nameOf();
    Array.prototype.forEach.call(p.querySelectorAll(".eq-item"), function (b) { b.setAttribute("aria-selected", String(b.dataset.id === S.preset)); });
    Array.prototype.forEach.call(p.querySelectorAll(".eq-band"), function (row, i) {
      var f = row.querySelector(".eq-f");
      if (+f.value !== S.gains[i]) f.value = String(S.gains[i]);
      row.querySelector(".eq-v").textContent = signed(S.gains[i]).replace(".0", "");   // 30 narrow columns: +3, −3.5, −12
      row.classList.toggle("is-set", S.gains[i] !== 0);
    });
    var pv = preDb(), pf = p.querySelector(".eq-pref");
    if (Math.abs(+pf.value - pv) > 1e-6) pf.value = String(pv);
    p.querySelector(".eq-prev").textContent = signed(pv) + " dB";
    var ov = overDb(), oe = p.querySelector(".eq-over");
    oe.hidden = !(S.on && ov !== null && ov >= 0.05);
    if (!oe.hidden) oe.textContent = "over {0} dB".replace("{0}", "+" + ov.toFixed(1));
    p.querySelector('[data-eq="link"]').setAttribute("aria-pressed", String(S.link));
    p.querySelector(".eq-w").textContent = String(S.w);
    p.querySelector('[data-eq="w-"]').disabled = S.w <= W_LO;
    p.querySelector('[data-eq="w+"]').disabled = S.w >= W_HI;
    var pr = presetOf(S.preset);
    p.querySelector(".eq-why").textContent = pr ? pr.why : "Set with the faders";
    p.querySelector(".eq-srcbox").hidden = !pr || !pr.source;   // 3307: his own have no source
    p.querySelector(".eq-src").textContent = pr ? pr.source : "";
    drawCurve();
    place();                                           // its words grew or shrank: still over its button, growing upward
  }
  function drawCurve() { var z = drawOn(S.pop.querySelector(".eq-curve"), S.gains, preDb(), S.on); if (z) S.zones = z; }
  function drawOn(c, gains, pre, lit) {                // HERESY 3476: on any canvas (the auto-EQ's windows), the zones as drawn given back
    var w = c.clientWidth, h = c.clientHeight;
    if (!w || !h) return null;
    var dpr = window.devicePixelRatio || 1;
    if (c.width !== Math.round(w * dpr) || c.height !== Math.round(h * dpr)) { c.width = Math.round(w * dpr); c.height = Math.round(h * dpr); }
    var g = c.getContext("2d"), cs = getComputedStyle(c);
    g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, w, h);
    var ink = cs.getPropertyValue("--ink").trim() || "#ccc", accent = cs.getPropertyValue("--amber").trim() || "#e8a33d", dim = cs.getPropertyValue("--muted").trim() || "#888";
    var r = L.respDb(gains, DRAW), most = 0, k;
    for (k = 0; k < r.length; k++) most = Math.max(most, Math.abs(r[k]), Math.abs(r[k] + pre));
    // HERESY 3307: a strip of ZH px over the curve for the zones' names; the curve and its dots below it, the scale they need
    var ZH = 14, PH = h - ZH;
    var TOP = Math.max(15, Math.ceil(most + 1)), X = function (f) { return w * Math.log(f / 20) / Math.log(1000); }, Y = function (db) { return ZH + PH / 2 - db / TOP * (PH / 2 - 4); };
    var zs = { strip: ZH, plotTop: ZH, w: w, h: h, items: [] };
    g.globalAlpha = 1; g.fillStyle = ink; g.globalAlpha = 0.045; g.fillRect(0, 0, w, ZH);
    g.globalAlpha = 0.3; g.fillStyle = ink;
    ZONES.forEach(function (z, i) {
      var x0 = X(z[1]), x1 = X(z[2]);
      if (i) { g.save(); g.globalAlpha = 0.26; g.strokeStyle = ink; g.lineWidth = 1; g.setLineDash([2, 3]); g.beginPath(); g.moveTo(Math.round(x0) + 0.5, 0); g.lineTo(Math.round(x0) + 0.5, h); g.stroke(); g.restore(); }
      var label = t(z[0]);
      g.font = "600 9.5px " + (cs.getPropertyValue("--sans").trim() || "sans-serif");
      var tw = g.measureText(label).width, cx = (x0 + x1) / 2, shown = tw + 6 <= x1 - x0;
      if (shown) { g.globalAlpha = 0.85; g.fillStyle = dim; g.textAlign = "center"; g.textBaseline = "middle"; g.fillText(label, cx, ZH / 2 + 0.5); }
      zs.items.push({ key: z[0], label: label, f0: z[1], f1: z[2], x0: Math.round(x0), x1: Math.round(x1), shown: shown, box: shown ? [Math.round(cx - tw / 2), 0, Math.ceil(tw), ZH] : null });
    });
    g.font = "9px " + (cs.getPropertyValue("--mono").trim() || "monospace"); g.fillStyle = dim; g.textBaseline = "middle";
    [-12, -6, 0, 6, 12].forEach(function (db) {
      g.font = "9px " + (cs.getPropertyValue("--mono").trim() || "monospace");
      g.globalAlpha = db ? 0.12 : 0.32; g.fillStyle = ink; g.fillRect(0, Math.round(Y(db)), w, 1);
      if (db === 12 || db === -12) { g.globalAlpha = 0.6; g.fillStyle = dim; g.textAlign = "left"; g.fillText(signed(db, 0), 3, Math.max(ZH + 6, Y(db) + (db > 0 ? -6 : 6))); }
    });
    [100, 1000, 10000].forEach(function (f, i) {
      g.globalAlpha = 0.12; g.fillStyle = ink; g.fillRect(Math.round(X(f)), 0, 1, h);
      g.globalAlpha = 0.6; g.fillStyle = dim; g.textAlign = "left"; g.textBaseline = "bottom"; g.fillText(["100", "1k", "10k"][i], X(f) + 3, h - 1);
    });
    var col = lit ? accent : dim;
    g.globalAlpha = 1; g.textBaseline = "middle";
    g.font = "9px " + (cs.getPropertyValue("--mono").trim() || "monospace");
    g.beginPath(); g.moveTo(0, Y(0));
    for (k = 0; k < r.length; k++) g.lineTo(X(DRAW[k]), Y(r[k]));
    g.lineTo(w, Y(0)); g.closePath(); g.globalAlpha = 0.14; g.fillStyle = col; g.fill();
    g.beginPath();
    for (k = 0; k < r.length; k++) { if (k) g.lineTo(X(DRAW[k]), Y(r[k])); else g.moveTo(X(DRAW[k]), Y(r[k])); }
    g.globalAlpha = 1; g.strokeStyle = col; g.lineWidth = 1.6; g.lineJoin = "round"; g.stroke();
    if (Math.abs(pre) > 0.05) {                         // with the preamp: what is heard, dashed
      g.beginPath();
      for (k = 0; k < r.length; k++) { if (k) g.lineTo(X(DRAW[k]), Y(r[k] + pre)); else g.moveTo(X(DRAW[k]), Y(r[k] + pre)); }
      g.setLineDash([3, 3]); g.globalAlpha = 0.55; g.lineWidth = 1; g.stroke(); g.setLineDash([]);
    }
    g.globalAlpha = 1;
    BANDS.forEach(function (f, i) { if (!gains[i]) return; g.beginPath(); g.arc(X(f), Y(gains[i]), 2, 0, 2 * Math.PI); g.fillStyle = col; g.fill(); });   // each fader's own height at its centre
    return zs;
  }
  function place() {                                    // pinned by its bottom over its button (over the player when the fit stepped the button aside): it grows upward
    var p = S.pop, a = S.anchor;
    if (!p || p.hidden || !a || !a.isConnected) return;
    var bar = document.getElementById("playbar"), r = (a.getClientRects().length || !bar ? a : bar).getBoundingClientRect();
    var w = p.offsetWidth, h = p.offsetHeight, vw = window.innerWidth, vh = window.innerHeight;
    var left = Math.max(8, Math.min(r.left + r.width / 2 - w / 2, vw - w - 8));
    p.style.left = Math.round(left) + "px";
    if (r.top - 8 - h >= 8) { p.style.top = "auto"; p.style.bottom = Math.round(vh - r.top + 8) + "px"; }
    else { p.style.bottom = "auto"; p.style.top = Math.round(Math.max(8, Math.min(r.bottom + 8, vh - h - 8))) + "px"; }   // no room above: under it
  }
  function onKey(e) {                                   // before the page's keys and the compare window's (theirs listen on the document)
    if (!S.pop || S.pop.hidden) return;
    if (document.querySelector(".hd-back:not([hidden]):not(.is-leaving)")) return;   // 3307: a dialog over it (a name, a deletion) takes the keys, wherever the focus is (its listener is the document's, after this one)
    if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); close(); return; }
    if (S.pop.contains(e.target)) e.stopPropagation();   // typed into the popup: its own (Space on a fader is not Play)
  }
  function onDown(e) {
    if (!S.pop || S.pop.hidden) return;
    if (S.pop.contains(e.target) || (S.anchor && S.anchor.contains(e.target))) return;
    if (e.target && e.target.closest && e.target.closest(".hd-back")) return;   // 3307: its own dialog over it
    close();
  }
  function open(anchor) {
    var p = S.pop || build();
    S.anchor = anchor || document.getElementById("eqBtn");
    p.hidden = false;
    p.classList.toggle("in-cmp", !!(S.anchor && S.anchor.closest(".cmp-box")));
    S.query = ""; p.querySelector(".eq-find").value = ""; paintList();
    mineLoad();                                        // 3307: his own presets as the lab has them now (another device may have changed them)
    window.addEventListener("keydown", onKey, true);
    window.addEventListener("pointerdown", onDown, true);
    window.addEventListener("resize", place);
    try { p.focus({ preventScroll: true }); } catch (e) { p.focus(); }
    paintButtons();
  }
  function close() {
    if (!S.pop || S.pop.hidden) return;
    S.pop.hidden = true;
    window.removeEventListener("keydown", onKey, true);
    window.removeEventListener("pointerdown", onDown, true);
    window.removeEventListener("resize", place);
    var a = S.anchor;
    S.anchor = null;
    paintButtons();
    if (a && a.isConnected && S.pop.contains(document.activeElement)) a.focus();
  }
  function toggle(anchor) { if (S.pop && !S.pop.hidden && S.anchor === anchor) close(); else open(anchor); }

  // ------------------------------------------------------------------ the buttons and the compare window's sign
  function paintButtons() {
    S.btns = S.btns.filter(function (b) { return b.isConnected; });
    S.chips = S.chips.filter(function (c) { return c.isConnected; });
    S.btns.forEach(function (b) {
      b.setAttribute("aria-pressed", String(S.on));
      b.classList.toggle("is-on", S.on);
      b.setAttribute("aria-expanded", String(!!(S.pop && !S.pop.hidden && S.anchor === b)));
    });
    S.chips.forEach(function (c) { c.hidden = !S.on; var w = "EQ: " + nameOf(); if (c.textContent !== w) c.textContent = w; });
  }
  function paintAll() { paintButtons(); paintPop(); }
  function wireButton(b) {
    if (!b || S.btns.indexOf(b) >= 0) return;
    S.btns.push(b);
    b.addEventListener("click", function (e) { e.preventDefault(); toggle(b); });
    paintButtons();
  }
  // the compare window (heresy-derived.js openCompare): its button after the volume, its sign in the head; its versions make their copies with the
  // curve themselves (heresy-derived.js). The function returned takes them away as the window closes
  function compare(box) {
    var vol = box.querySelector(".cmp-volbox"), b = document.createElement("button");
    b.type = "button"; b.className = "cmp-keep cmp-mode cmp-eq"; b.dataset.cmp = "eq";
    b.setAttribute("aria-pressed", "false"); b.setAttribute("aria-expanded", "false"); b.setAttribute("aria-label", "Equalizer");
    b.dataset.tipHead = "Equalizer"; b.dataset.tip = CMP_TIP; b.innerHTML = icon("eq");
    if (vol && vol.parentNode) vol.parentNode.insertBefore(b, vol.nextSibling);
    var chip = document.createElement("span"), head = box.querySelector(".cmp-head-r");
    chip.className = "cmp-eq-on mono"; chip.hidden = true; chip.dataset.tip = "Every version plays its copy made with the same curve";
    if (head) head.insertBefore(chip, head.firstChild);
    S.chips.push(chip);
    wireButton(b);
    return function release() {
      if (S.anchor === b) close();
      S.btns = S.btns.filter(function (x) { return x !== b; });
      S.chips = S.chips.filter(function (x) { return x !== chip; });
    };
  }

  // ------------------------------------------------------------------ for the players and the checks
  function state() {
    var p = params();
    return { on: S.on, preset: S.preset, name: nameOf(), gains: S.gains.slice(), pre: preDb(), peak: Math.round(peak() * 100) / 100, link: S.link, w: S.w, mine: S.mine.map(function (m) { return m.name; }),
      over: overDb(), sig: p ? L.param(p.pre, p.g) : "", sent: S.sent, making: S.making, why: S.why, webAudio: false,
      open: !!(S.pop && !S.pop.hidden), anchor: S.anchor ? (S.anchor.id || S.anchor.dataset.cmp || "") : "" };
  }

  load();
  S.sent = sig();                                      // what the players will make from the start (app.js reads params())
  setTimeout(mineLoad, 0);                             // 3307: his own presets' names for the popup and the compare window's sign
  window.addEventListener("ruach-lang", function () { if (S.pop && !S.pop.hidden) { paintList(); drawCurve(); } });   // 3307: the zones' names are drawn, not walked
  wireButton(document.getElementById("eqBtn"));
  window.HeresyEq = { bands: BANDS, presets: LIST, state: state, params: params, report: report, preview: preview, draw: drawOn,
    set: function (o) {                                // for the checks: as a hand would, the copy asked at once
      o = o || {};
      if (o.preset) { var pr = presetOf(o.preset); if (pr) { S.preset = o.preset; S.gains = pr.gains.slice(); S.on = true; } }
      if (Array.isArray(o.gains)) { S.gains = o.gains.map(clampN); S.preset = "custom"; }
      if ("pre" in o) S.pre = clampPre(o.pre);
      if ("link" in o) S.link = !!o.link;
      if ("w" in o) S.w = Math.max(W_LO, Math.min(W_HI, Math.round(+o.w) || W_FIRST));
      if ("on" in o) S.on = !!o.on;
      changed("now");
      return state();
    },
    open: open, close: close, toggle: toggle, reset: reset, compare: compare, curvePeak: peak, W: [W_LO, W_HI, W_FIRST],
    // HERESY 3307: his own presets (for the checks, and for the Musician and the Refiner when they take the same library): the list, read again,
    // saved, renamed, deleted (each through the page's dialogs), a curve by its id; the curve's zones as last drawn
    mine: function () { return S.mine.map(function (m) { return { name: m.name, saved: m.saved, pre: m.curve && m.curve.pre, gains: m.curve && m.curve.gains }; }); },
    mineLoad: mineLoad, save: saveMine, rename: renameMine, remove: deleteMine, curveOf: function (id) { var p = presetOf(id); return p ? { name: p.name, gains: p.gains.slice(), pre: p.mine ? p.pre : null } : null; },
    zones: function () { return S.zones; }, ZONES: ZONES };
})();
