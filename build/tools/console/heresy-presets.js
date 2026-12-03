// HERESY 1032: a library of styles and profiles, kept by the lab on Forge in the user config folder
// (user/presets.json): every browser and device sees the same, and a cleared browser loses none.
// A style is a text. A profile is every knob but the texts and seeds (app.js captures and applies it).
// Two profiles are built in: Music, as the engine's defaults, and Viktor's own, editable (HERESY 1401). HERESY 2942 (Viktor 22.11.2026: «наши самые ранние
// профили МУЗЫКА/НАРРАЦИЯ, их нужно подчистить. В Музыкальной модели, думаю, нужно убрать профили наррации»): Speech · up to 15:00 is gone: readings live in the
// Narrator now, and the music model sings up to 10:00
// HERESY 3124 (Viktor 29.11.2026, the Compose room's mockup: «Ахуй дизайнерский. Просто супер. Жги.»; «Да, всё так как ты описал»; «Всё, кроме LoRA»): the profiles
// are the presets at the head of the Musician's Sampling: ten built in (each up to 8:00 but his own ear, 10:00 by 1401), his saved ones below; picking one puts
// it in the form at once, everything it carries but the LoRAs (and the sliders); a number touched after it reads «name · changed» with ↺ back to it
(function () {
  "use strict";

  // HERESY 1167 (Viktor: «Мы изменили дефолты… а тексты остались старые»): the floors as the engine has them since 1088
  // (the music not under 0:30 = 750 tokens, a score not under 200), not the release's 200 and 32
  // HERESY 3112: the temperatures as 3110 set them in the engine (0.92 the music, 0.98 the score); his own profile sets its own over them
  var SEM = { temperature: 0.92, top_p: 0.95, top_k: 100, repetition_penalty: 1.3, penalty_window: 100, min_tokens: 750 };
  var ABC = { temperature: 0.98, top_p: 0.95, top_k: 50, repetition_penalty: 1.005, penalty_window: 100, min_tokens: 200, max_tokens: 6144 };
  var EAR = "Musical Heresy of Creator's Ear";
  // HERESY 3124: a built-in preset: the mode, the length (8:00), both stages' sampling (its temperature and top-p over the Studio's own), the two guidances, the
  // steps and the solver. tag: what its numbers are known for (ok: sung and kept; ear: still to be heard; blind: in the blind test of 29.11; beyond: past the tested)
  function preset(name, note, tag, sc, mu, cfg, lyr) {
    return { name: name, note: note, tag: tag, builtin: true, request: { cot: "full", duration: 480, cfg_scale: cfg, cfg_lyrics: lyr, steps: 48, solver: "multistep",
      abc_sampling: Object.assign({}, ABC, { temperature: sc[0], top_p: sc[1] }),
      semantic_sampling: Object.assign({ max_tokens: 12000 }, SEM, { temperature: mu[0], top_p: mu[1] }) } };
  }
  var BUILT_IN = [
    // HERESY 1401: every built-in profile with the two guidances apart, 1.6 / 2.2 (1397, 1400); 3112: Music at the Studio's own two (app.js GUIDANCE_CFG and
    // LYRICS_CFG, read below when the profile is read), his own as he set it. HERESY 3124: Music's sound too (AB2 at 48, 1710)
    { name: "Music · up to 8:00", note: "the Studio's own default", tag: "ok", builtin: true, request: { cot: "full", duration: 480, steps: 48, solver: "multistep", abc_sampling: ABC,
      semantic_sampling: Object.assign({ max_tokens: 12000 }, SEM) } },
    // HERESY 1169 (Viktor 08.10.2026: «Запиши эти параметры как максимально консервативные, но в русском языке весьма идеальные.
    // Нет ускорений, умеренная речь в рЕпе, просто чудеса»): Composition low, Performance low, Style influence high; 32 Midpoint
    // HERESY 1401: renamed and his to set: «Я подберу для него идеальные параметры» (was «Russian · conservative (Viktor's)», CFG 1.8)
    // (Viktor: «выставь в нём макс музыку с 8 до 10 минут. Мне уже и 8 минут иногда в Крике не хватает»): 600 s, 15000 music tokens
    { name: EAR, note: "Viktor's own ear: edit it and save over it by its name", tag: "ok", builtin: true, editable: true,
      request: { cot: "full", duration: 600, cfg_scale: 1.6, cfg_lyrics: 2.2, steps: 48, solver: "multistep",   // HERESY 1710: AB2 48 (Midpoint 32 before)
      abc_sampling: Object.assign({}, ABC, { temperature: 0.85, top_p: 0.92, top_k: 40 }),
      semantic_sampling: Object.assign({ max_tokens: 15000 }, SEM, { temperature: 0.85, top_p: 0.93, top_k: 80 }) } },
    // HERESY 3124: the mockup's eight more, their numbers proposed and labelled until his ear has heard them (the labelled samples, «Пресеты · на слух · 29.11»);
    // Weirdness as two presets, not a slider: the score's composer freer (its temperature and top-p alone), the music and the guidances the Studio's
    preset("Restrained", "a calmer score and delivery, steadier", "ear", [0.85, 0.92], [0.85, 0.93], 2.4, 1.6),
    preset("Bolder delivery", "the same score, a livelier voice", "ear", [0.98, 0.95], [1.0, 0.95], 2.4, 1.6),
    preset("Brighter style", "the style louder, the words as they were", "blind", [0.98, 0.95], [0.92, 0.95], 3.2, 1.6),
    preset("Bright and dense", "the style and the words both louder", "blind", [0.98, 0.95], [0.92, 0.95], 3.2, 2.2),
    preset("Words forward", "clearer words, the style a little louder", "ear", [0.95, 0.94], [0.88, 0.94], 2.8, 2.2),
    preset("Recitative", "dense lyrics, an even rhythm", "ear", [0.9, 0.93], [0.85, 0.92], 2.4, 2.0),
    preset("Weirdness", "a free composer: a bolder score", "ear", [1.1, 0.97], [0.92, 0.95], 2.4, 1.6),
    preset("Weirdness ++", "a wild composer: the melody may wander off", "beyond", [1.2, 0.98], [0.92, 0.95], 2.4, 1.6)
  ];
  // HERESY 3112: the Music profile's guidances are the Studio's own, read from the page when the profile is read (app.js loads after this file)
  ["cfg_scale", "cfg_lyrics"].forEach(function (k) {
    Object.defineProperty(BUILT_IN[0].request, k, { enumerable: true, get: function () {
      var own = window.ruachStudioCfg ? window.ruachStudioCfg() : null;
      return own ? own[k === "cfg_scale" ? "guidance" : "lyrics"] : undefined;
    } });
  });
  var state = { styles: [], setups: [], hooks: null };
  // HERESY 2498 (Viktor 12.11.2026: «в редактор стилей нужно подтянуть и теги инструментов, и остальное»): the saved styles serve any Style box:
  // each row is its select, its save and delete buttons, and how to read and write its box (the Musician's first, the Writer's beside its STYLE)
  var ROWS = [];
  // HERESY 1401: a built-in profile as it is now: an editable one's saved values when they are on Forge
  function builtIn(i) {
    var p = BUILT_IN[i], own = p && p.editable ? state.setups.filter(function (s) { return s.name === p.name; })[0] : null;
    return own ? { name: p.name, note: p.note, tag: p.tag, builtin: true, editable: true, own: true, request: own.request } : p;
  }
  function saved() { return state.setups.filter(function (s) { return !BUILT_IN.some(function (b) { return b.editable && b.name === s.name; }); }); }
  var SCOPE = (function () { try { return new URLSearchParams(location.search).get("scope") || ""; } catch (e) { return ""; } })();
  var URL = "/lab/presets" + (SCOPE ? "?scope=" + encodeURIComponent(SCOPE) : "");
  function $(id) { return document.getElementById(id); }
  function esc(s) { return String(s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function toast(t, bad) { if (state.hooks) state.hooks.toast(t, bad ? "bad" : ""); }

  function send(payload) {
    return fetch(URL, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) })
      .then(function (r) { return r.json().then(function (b) { if (!r.ok) throw new Error(b.error || r.status); return b; }); });
  }
  function load() {
    return fetch(URL).then(function (r) { return r.ok ? r.json() : { styles: [], setups: [] }; })
      .then(take, function () { take({ styles: [], setups: [] }); toast("The library is on Forge's lab, which does not answer: only the built-in presets for now", true); });
  }
  function take(d) {
    state.styles = d.styles || [];
    state.setups = d.setups || [];
    paint();
  }

  function paintRow(r) {
    var lib = $(r.lib), keepS = lib.value;
    lib.innerHTML = '<option value="">' + (state.styles.length ? "Saved styles…" : "No saved styles yet") + "</option>" +
      state.styles.map(function (s) { return '<option value="' + esc(s.name) + '">' + esc(s.name) + "</option>"; }).join("");
    lib.value = state.styles.some(function (s) { return s.name === keepS; }) ? keepS : "";
    $(r.del).disabled = !lib.value;
  }
  function paint() {
    var keepP = $("setupLib").value;
    ROWS.forEach(paintRow);
    $("setupLib").innerHTML = '<optgroup label="built in">' + BUILT_IN.map(function (p, i) { return '<option value="b' + i + '"' + (p.editable ? ' translate="no"' : "") + ">" + esc(p.name) + (builtIn(i).own ? " \u270e" : "") + "</option>"; }).join("") +
      "</optgroup>" + (saved().length ? '<optgroup label="saved">' + saved().map(function (p) {
        return '<option value="s:' + esc(p.name) + '">' + esc(p.name) + "</option>"; }).join("") + "</optgroup>" : "");
    if (!keepP) keepP = (state.hooks && state.hooks.recall(PICK_KEY)) || "b0";   // HERESY 3124: the preset picked last, the Studio's default the first time
    $("setupLib").value = Array.prototype.some.call($("setupLib").options, function (o) { return o.value === keepP; }) ? keepP : "b0";
    syncDel();
    paintPick();
  }
  // Delete: a saved profile; an editable built-in one back to its built-in values (HERESY 1401)
  function syncDel() {
    var v = $("setupLib").value, b = v.charAt(0) === "b" ? builtIn(+v.slice(1)) : null;
    $("setupDel").disabled = !(v.indexOf("s:") === 0 || (b && b.own));
    $("setupDel").dataset.tip = b && b.own ? "Back to its built-in values (what you saved over it goes)" : "Delete the saved preset";
  }

  function chosenSetup() {
    var v = $("setupLib").value;
    if (v.charAt(0) === "b") return builtIn(+v.slice(1));
    var name = v.slice(2);
    return state.setups.filter(function (p) { return p.name === name; })[0];
  }

  function init(hooks) {
    if (!$("styleLib")) return;
    state.hooks = hooks;
    styleRow({ lib: "styleLib", save: "styleSave", del: "styleDel" }, hooks.style, hooks.setStyle);   // HERESY 2498: the Musician's row
    $("setupLib").addEventListener("change", function () { syncDel(); paintPick(); });   // HERESY 3106: the text profile's row it greyed is gone
    // HERESY 3124: the pick opens the list (Enter, Space and ↓ too); ↺ and «Back to the preset» put the preset in again; a form changed anywhere repaints it
    $("presetPick").addEventListener("click", function (e) { e.stopPropagation(); if (pop) closeList(); else openList(); });   // the page's menus' closer would mark it shut (app.js closeMenus)
    $("presetPick").addEventListener("keydown", function (e) { if (e.key === "ArrowDown" && !pop) { e.preventDefault(); openList(); } });
    ["presetBack", "presetReset"].forEach(function (id) { if ($(id)) $(id).addEventListener("click", function () { var p = chosenSetup(); if (p) putIn(p, $("setupLib").value, true); }); });
    ["input", "change"].forEach(function (t) { document.addEventListener(t, function (e) {   // the words and the seeds are no preset's: typing them repaints nothing
      var el = e.target;
      if (el && el.closest && el.closest("#composeForm, #cvSetup") && el.tagName !== "TEXTAREA" && !(el.tagName === "INPUT" && el.type === "text")) paintSoon();
    }, true); });
    document.addEventListener("click", function (e) { if (e.target && e.target.closest && e.target.closest("#composeForm .dice, #cvSetup .dice, #vaeSeg, #versionsSeg, #variationsSeg")) paintSoon(); }, true);
    $("setupSave").addEventListener("click", function () {
      var data;
      try { data = hooks.capture(); } catch (e) { return toast("The form does not read: " + e.message, true); }
      var name, cur = chosenSetup(), ear = cur && cur.editable;   // HERESY 1401: his own profile, saved over by its name
      window.HeresyDialog.prompt("Save the preset\n\nEvery knob of the form but the texts and seeds.", ear ? cur.name : "", { ok: "Save", placeholder: "its name", name: { max: 120 } }).then(function (v) {   // HERESY 2462
        name = (v || "").trim();
        if (!name) return false;
        if (BUILT_IN.some(function (b) { return !b.editable && b.name === name; })) { toast("“" + name + "” is built in: save it under another name", true); return false; }
        var over = BUILT_IN.some(function (b) { return b.editable && b.name === name; });
        return over ? window.HeresyDialog.confirm("Save the form over “" + name + "”?\n\nDelete brings its built-in values back.", { ok: "Save over it" })
          : state.setups.some(function (s) { return s.name === name; }) ? window.HeresyDialog.confirm("“" + name + "” exists. Replace it?", { ok: "Replace" }) : true;
      }).then(function (ok) {
        if (!ok) return;
        return send({ op: "put", kind: "setup", name: name, data: data }).then(function (d) {
          take(d);
          var i = BUILT_IN.map(function (b) { return b.editable ? b.name : null; }).indexOf(name);
          $("setupLib").value = i >= 0 ? "b" + i : "s:" + name;
          hooks.store(PICK_KEY, $("setupLib").value);
          syncDel();
          paintPick();
          toast("Preset “" + name + "” saved on Forge");
        });
      }).catch(function (e) { toast("Not saved: " + e.message, true); });
    });
    $("setupDel").addEventListener("click", function () {
      var v = $("setupLib").value, b = v.charAt(0) === "b" ? builtIn(+v.slice(1)) : null;
      if (v.indexOf("s:") !== 0 && !(b && b.own)) return;
      var name = b ? b.name : v.slice(2);
      window.HeresyDialog.confirm(b ? "Bring “" + name + "” back to its built-in values?" : "Delete the saved preset “" + name + "”?", { danger: true }).then(function (ok) {
        if (ok) return send({ op: "delete", kind: "setup", name: name }).then(function (d) { take(d); toast(b ? "“" + name + "” has its built-in values again" : "Preset “" + name + "” deleted"); });
      }).catch(function (e) { toast("Not deleted: " + e.message, true); });
    });
    paint();
    load();
  }


  /* -------- HERESY 3124: the preset at the Sampling's head */
  var PICK_KEY = "yue2.presetPick", pop = null, soon = 0;
  // what a preset's numbers are known for, said on its pill
  var PILL = { ok: "✓ tested", ear: "to be heard", blind: "in the blind test", beyond: "past the tested", mine: "yours", over: "longer than 8:00" };
  function byValue(v) {
    if (!v) return null;
    if (v.charAt(0) === "b") return BUILT_IN[+v.slice(1)] ? builtIn(+v.slice(1)) : null;
    return state.setups.filter(function (p) { return p.name === v.slice(2); })[0] || null;
  }
  function own(p) { return !p.builtin || p.editable; }   // a name of his own: never translated
  function all() {
    return BUILT_IN.map(function (p, i) { return { v: "b" + i, p: builtIn(i) }; }).concat(saved().map(function (p) { return { v: "s:" + p.name, p: p }; }));
  }
  function paintSoon() { if (soon) return; soon = requestAnimationFrame(function () { soon = 0; paintPick(); }); }
  // the pick: the preset's name, «· changed» and ↺ when the form left it, the form's own numbers; the touched fields marked against it (app.js)
  function paintPick() {
    var h = state.hooks, b = $("presetPick");
    if (!h || !b) return;
    var v = $("setupLib").value, p = byValue(v), diff = p ? h.diff(p.request) : [];
    var nm = $("presetName");
    nm.textContent = p ? p.name : "—";
    if (p && own(p)) nm.setAttribute("translate", "no"); else nm.removeAttribute("translate");
    $("presetMod").hidden = !diff.length;
    $("presetBack").hidden = !diff.length;
    if ($("presetReset")) $("presetReset").disabled = !diff.length;
    b.classList.toggle("is-changed", !!diff.length);
    b.dataset.changed = diff.join(" ");
    $("presetNums").innerHTML = h.nums(null);
    h.mark(p ? p.request : null);
  }
  // a preset into the form: asked first when the form's numbers were changed from the one in hand; the LoRAs stay (app.js apply)
  function putIn(p, v, back) {
    var cur = byValue($("setupLib").value), touched = cur && state.hooks.diff(cur.request).length;
    var ask = touched ? window.HeresyDialog.confirm(back ? "Back to “" + cur.name + "”?\n\nThe numbers you changed here go." : "Put “" + p.name + "” in the form?\n\nThe numbers you changed here go.", { ok: back ? "Back to it" : "Put it in" }) : Promise.resolve(true);
    return ask.then(function (ok) {
      if (!ok) return false;
      $("setupLib").value = v;
      state.hooks.store(PICK_KEY, v);
      syncDel();
      try { state.hooks.apply(JSON.parse(JSON.stringify(p.request))); }
      catch (e) { toast("Not applied: " + e.message, true); return false; }
      paintPick();
      toast(back ? "Back to “" + p.name + "”" : "Preset “" + p.name + "” in the form; the texts, the seeds and the LoRAs stay");
      return true;
    });
  }
  // HERESY 3137 (the Compose room seen on 01.12.2026: a fresh page read «Music · up to 8:00 · changed» with nothing touched): a fresh page (no draft yet)
  // starts from the preset in hand, its numbers put in the form as they are, nothing asked or said, so «· changed» shows only once a number is moved.
  // The form had the engine's own defaults instead, and where they were not the preset's (the mock's engine: a length of 6:00 against the presets' 8:00)
  // the pick read «changed» untouched
  function fresh() {
    var p = chosenSetup();
    if (p && state.hooks && state.hooks.apply) { try { state.hooks.apply(JSON.parse(JSON.stringify(p.request))); } catch (e) { /* the form as it is */ } }
    paintPick();
  }
  // a take, a draft, a prompt file put into the form: the preset whose numbers it holds exactly, if any, is the one in hand; else the one picked stays, changed
  function formLoaded() {
    var h = state.hooks;
    if (!h) return;
    var cur = byValue($("setupLib").value);
    if (!(cur && !h.diff(cur.request).length)) {
      var hit = all().filter(function (x) { return !h.diff(x.p.request).length; })[0];
      if (hit) { $("setupLib").value = hit.v; h.store(PICK_KEY, hit.v); syncDel(); }
    }
    paintPick();
  }
  function closeList() {
    if (!pop) return;
    pop.remove(); pop = null;
    document.removeEventListener("mousedown", outside, true);
    document.removeEventListener("keydown", onKey, true);
    window.removeEventListener("resize", closeList);
    if ($("presetPick")) $("presetPick").setAttribute("aria-expanded", "false");
  }
  function outside(e) { if (pop && !pop.contains(e.target) && !$("presetPick").contains(e.target)) closeList(); }
  function onKey(e) {
    if (!pop) return;
    var rows = Array.prototype.slice.call(pop.querySelectorAll(".smp-pi")), at = rows.indexOf(document.activeElement);
    if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); closeList(); $("presetPick").focus(); }
    else if (e.key === "ArrowDown" || e.key === "ArrowUp") { e.preventDefault(); var n = rows[Math.max(0, Math.min(rows.length - 1, at + (e.key === "ArrowDown" ? 1 : -1)))]; if (n) n.focus(); }
    else if (e.key === "Tab") closeList();
  }
  function item(x, cur) {
    var p = x.p, q = p.request || {}, tag = p.tag || ((+q.duration || 0) > 480 ? "over" : "mine");
    var note = p.note || state.hooks.soundSay(q);
    return '<button type="button" role="option" class="smp-pi' + (x.v === cur ? " is-on" : "") + '" data-v="' + esc(x.v) + '" aria-selected="' + (x.v === cur) + '">' +
      '<i class="smp-rd" aria-hidden="true"></i><b' + (own(p) ? ' translate="no"' : "") + ">" + esc(p.name) + '</b><span class="smp-pill is-' + tag + '">' + esc(PILL[tag]) + "</span>" +
      '<span class="smp-pnote"' + (p.note ? "" : ' translate="no"') + ">" + esc(note) + '</span><span class="smp-pnums mono">' + state.hooks.nums(q) + "</span></button>";
  }
  function openList() {
    closeList();
    var b = $("presetPick"), r = b.getBoundingClientRect(), cur = $("setupLib").value, list = all();
    var mine = list.filter(function (x) { return x.v.charAt(0) === "s"; });
    pop = document.createElement("div");
    pop.className = "hc-pop smp-plist";
    pop.id = "presetList";
    pop.setAttribute("role", "listbox");
    pop.setAttribute("aria-label", "Presets");
    pop.innerHTML = '<div class="smp-pgrp"><span>Built in</span><span class="smp-pkey">Score · its temperature / top-p; Music · its own; Guidance / lyrics; length</span></div>' +
      list.filter(function (x) { return x.v.charAt(0) === "b"; }).map(function (x) { return item(x, cur); }).join("") +
      (mine.length ? '<div class="smp-pgrp is-mine"><span>Saved on Forge</span></div>' + mine.map(function (x) { return item(x, cur); }).join("") : "") +
      '<div class="smp-pfoot"><em class="mono" translate="no">1.10</em> <span>past what has been tested</span></div>';
    document.body.appendChild(pop);
    var w = Math.min(Math.max(r.width, 520), window.innerWidth - 24), room = window.innerHeight - r.bottom - 12, hgt = pop.offsetHeight;
    pop.style.width = w + "px";
    pop.style.left = Math.max(12, Math.min(r.left, window.innerWidth - w - 12)) + "px";
    if (hgt > room && r.top > room) { pop.style.maxHeight = Math.min(hgt, r.top - 12) + "px"; pop.style.top = Math.max(12, r.top - 4 - Math.min(hgt, r.top - 12)) + "px"; }
    else { pop.style.maxHeight = Math.max(200, room) + "px"; pop.style.top = (r.bottom + 4) + "px"; }
    b.setAttribute("aria-expanded", "true");
    pop.addEventListener("click", function (e) {
      var row = e.target.closest(".smp-pi");
      if (!row) return;
      var v = row.dataset.v, p = byValue(v);
      closeList();
      if (p) putIn(p, v, false);
    });
    document.addEventListener("mousedown", outside, true);
    document.addEventListener("keydown", onKey, true);
    window.addEventListener("resize", closeList);
    var on = pop.querySelector(".smp-pi.is-on") || pop.querySelector(".smp-pi");
    if (on) { on.focus(); if (on.scrollIntoView) on.scrollIntoView({ block: "nearest" }); }
  }

  // HERESY 2498: one row of saved styles, wired to its own Style box (read by get, written by set)
  function styleRow(r, get, set) {
    if (!$(r.lib) || $(r.lib).dataset.wired) return;
    $(r.lib).dataset.wired = "1";
    ROWS.push(r);
    $(r.lib).addEventListener("change", function () {
      var s = state.styles.filter(function (x) { return x.name === this.value; }, this)[0];
      $(r.del).disabled = !s;
      if (!s) return;
      var now = get().trim(), sel = this;
      (now && now !== s.text.trim() ? window.HeresyDialog.confirm("Replace the style in the form with “" + s.name + "”?", { ok: "Replace" }) : Promise.resolve(true)).then(function (ok) {
        if (!ok) { sel.value = ""; $(r.del).disabled = true; return; }
        set(s.text);
        toast("Style “" + s.name + "” in the form");
      });
    });
    $(r.save).addEventListener("click", function () {
      var text = get().trim();
      if (!text) return toast("The style field is empty", true);
      var name;
      window.HeresyDialog.prompt("Save the style\n\nA name to find it by under the style field.", $(r.lib).value || "", { ok: "Save", placeholder: "its name", name: { max: 120 } }).then(function (v) {
        name = (v || "").trim();
        if (!name) return false;
        return state.styles.some(function (s) { return s.name === name; }) ? window.HeresyDialog.confirm("“" + name + "” exists. Replace it?", { ok: "Replace" }) : true;
      }).then(function (ok) {
        if (!ok) return;
        return send({ op: "put", kind: "style", name: name, data: text }).then(function (d) { take(d); $(r.lib).value = name; $(r.del).disabled = false; toast("Style “" + name + "” saved on Forge"); });
      }).catch(function (e) { toast("Not saved: " + e.message, true); });
    });
    $(r.del).addEventListener("click", function () {
      var name = $(r.lib).value;
      if (!name) return;
      window.HeresyDialog.confirm("Delete the saved style “" + name + "”?", { danger: true }).then(function (ok) {
        if (ok) return send({ op: "delete", kind: "style", name: name }).then(function (d) { take(d); toast("Style “" + name + "” deleted"); });
      }).catch(function (e) { toast("Not deleted: " + e.message, true); });
    });
    if (state.styles.length) paintRow(r);
  }
  window.HeresyPresets = { init: init, reload: load, styleRow: styleRow,
    // HERESY 3124: the presets as they are, the form loaded, the pick repainted; the passport finds a take's nearest by its numbers (app.js)
    list: function () { return all().map(function (x) { return { v: x.v, name: x.p.name, builtin: !!x.p.builtin, own: own(x.p), request: x.p.request }; }); },
    formLoaded: formLoaded, fresh: fresh, paint: paintPick, open: openList, close: closeList,   // HERESY 3137: fresh
    // HERESY 3169: the preset in hand and whether a number of the form left it, as a song goes out (the take keeps both: its passport names it)
    inHand: function () { var p = byValue($("setupLib").value); return p && state.hooks ? { name: p.name, changed: !!state.hooks.diff(p.request).length } : null; } };
})();
