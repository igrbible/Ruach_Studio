// HERESY 3476 (Viktor 06.12.2026, step 3 of his four: «auto-EQ on denoise» in the Composer by the style; the picker «like the EQ overlay but read-only…
// the same faders drawn semi-transparent»; on takes already made an overlay «EQ Transformation Preview»; on the cards «an EQ button like the workspaces
// button, holding the EQ variations under it, so no new cards are spawned»; the Refiner gets «only the original A», with a word that its EQ node can apply
// the preset). The take as decoded is version A; a version B is A through one preset of the Studio's one equalizer library and one plain gain, made and kept
// by the lab (lab/autoeq.py) in the take's own folder. Here: the Composer's switch and its picker, the preview, the card's button. What is heard goes
// through the footer's player alone (app.js: ruachEqb): in the preview the player's own equalizer holds the preset and B's very gain (heresy-eq.js
// preview()), so the preview is the version to come; no Web Audio.
(function () {
  "use strict";
  var E = window.HeresyEq, K_ON = "yue2.autoEq", K_PRESET = "yue2.autoEqPreset";
  if (!E || !E.draw) return;
  var SCOPE = (function () { try { return new URLSearchParams(location.search).get("scope") || ""; } catch (e) { return ""; } })();
  var S = { wishes: {}, back: null, mode: "", names: [], at: 0, id: "", ws: "", pick: null, plan: null, info: {}, side: "B", seq: 0, query: "", busy: false, said: {}, before: null };

  function $(id) { return document.getElementById(id); }
  function t(s) { return window.RuachI18n && window.RuachI18n.t ? window.RuachI18n.t(s) : s; }
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function icon(n) { return window.HeresyIcons && window.HeresyIcons.ui ? window.HeresyIcons.ui(n) : ""; }
  function recall(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function keep(k, v) { try { if (v === null) localStorage.removeItem(k); else localStorage.setItem(k, v); } catch (e) { /* a private window: this page only */ } }
  function say(text, kind, act) { if (window.HeresyToast) window.HeresyToast(text, kind, act); }
  function q(path, o) { var p = Object.keys(o || {}).map(function (k) { return k + "=" + encodeURIComponent(o[k]); }); if (SCOPE) p.push("scope=" + encodeURIComponent(SCOPE)); return "/lab/autoeq" + path + (p.length ? "?" + p.join("&") : ""); }
  function ask(url, body) {
    return fetch(url, body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : undefined).then(function (r) {
      return r.json().catch(function () { return {}; }).then(function (j) { if (!r.ok) throw new Error(j.error || "HTTP " + r.status); return j; });
    });
  }
  function db(x) { return (x > 0.004 ? "+" : x < -0.004 ? "−" : "") + Math.abs(x || 0).toFixed(2) + " dB"; }
  function HC() { return window.HeresyCollection; }
  function row(name) { var c = HC(); return c && c.row ? c.row(name) : null; }
  function title(name) { return window.ruachEqb ? window.ruachEqb.title(name) : name; }
  function nameOf(id) { var c = id && E.curveOf(id); return c ? c.name : ""; }

  // ------------------------------------------------------------------ the Composer's switch
  function on() { return recall(K_ON) === "1"; }
  function preset() { var id = recall(K_PRESET) || ""; return id && id !== "flat" ? id : ""; }   // "": by the style
  function setOn(v) { keep(K_ON, v ? "1" : null); paint(); }
  function setPreset(id) { keep(K_PRESET, id || null); paint(); }
  var styleSeen = null, styleTimer = 0;
  function readStyle() {                               // the preset this style asks for, as the lab's table says it (one table, the lab's)
    var f = $("style"), v = f ? f.value : "";
    if (v === styleSeen) return;
    styleSeen = v;
    clearTimeout(styleTimer);
    styleTimer = setTimeout(function () {
      ask(q("/pick", { style: v })).then(function (p) { if (styleSeen === v) { S.pick = p; paint(); if (S.mode === "pick") paintBox(); } }, function () { if (styleSeen === v) styleSeen = null; });
    }, 350);
  }
  function paint() {
    var b = $("autoEq"), c = $("autoEqPreset");
    if (!b || !c) return;
    b.setAttribute("aria-pressed", String(on()));
    c.hidden = !on();
    if (on()) readStyle();
    var id = preset(), nm = id ? nameOf(id) || id.replace(/^u:/, "") : S.pick ? nameOf(S.pick.preset) : "", k = c.querySelector(".aeq-how"), v = c.querySelector(".aeq-what");
    k.textContent = id ? "" : "By style";
    v.textContent = nm || "…";
    if (id.indexOf("u:") === 0) v.setAttribute("translate", "no"); else v.removeAttribute("translate");
  }

  // ------------------------------------------------------------------ the wish goes with the job; its versions shown as they come
  function sent(job) {
    if (!on() || job === undefined || job === null) return;
    S.wishes[String(job)] = true;
    ask(q("/watch"), { job: String(job), preset: preset() }).catch(function (e) {
      delete S.wishes[String(job)];
      say(t("The song is sung without its equalized version: {0}").replace("{0}", e.message), "bad");
    });
  }
  function landed(job, names) {
    if (!S.wishes[String(job)]) return;
    delete S.wishes[String(job)];
    wait((names || []).filter(function (n) { return !/^session-/.test(n); }), 0);
  }
  function wait(names, had) {                          // until none of them is being made: the library read again, a failure said
    if (!names.length) return Promise.resolve();
    var n = 0;
    return new Promise(function (done) {
      (function look() {
        Promise.all(names.map(function (x) { return ask(q("", { name: x })).catch(function () { return { versions: [], running: [] }; }); })).then(function (all) {
          var busy = all.some(function (a) { return a.running.some(function (r) { return r.status === "queued" || r.status === "running"; }); });
          var none = !had && n < 8 && all.some(function (a) { return !a.versions.length && !a.running.length; });   // the lab looks at the job every two seconds
          if ((busy || none) && n++ < 600) { setTimeout(look, 1000); return; }
          all.forEach(function (a) { a.running.forEach(function (r) { if (r.status === "failed") say(t("The equalized version was not made: {0}").replace("{0}", r.error), "bad"); }); });
          var c = HC();
          (c && c.reload ? Promise.resolve(c.reload()) : Promise.resolve()).then(function () { if (window.ruachEqb) window.ruachEqb.repaint(); done(all); }, done);
        });
      })();
    });
  }

  // ------------------------------------------------------------------ the card's button and its menu
  function cardBtn(r) {
    var v = (r && r.eqb) || [];
    if (!v.length) return "";
    var tip = t("Version A, as it was decoded, and its equalized versions B:") + "\n" + v.map(function (x) { return x.preset.indexOf("u:") === 0 ? x.name : t(x.name); }).join("\n");
    return '<button type="button" class="coll-act coll-eqb" data-eqb-of="' + esc(r.name) + '" aria-label="' + esc(tip.replace(/\n/g, "; ")) + '" data-tip="' + esc(tip) + '" translate="no">' + icon("eq") + '<b class="coll-ws-n">' + v.length + "</b></button>";
  }
  function menu(name, x, y) {
    ask(q("", { name: name })).then(function (d) {
      var now = window.ruachEqb.playing(), mine = now.name === name, word = function (v) { return v.preset.id.indexOf("u:") === 0 ? v.preset.name : t(v.preset.name); };
      var items = [{ head: title(name) }, { ui: "play", raw: true, label: "A · " + t("as it was decoded"), checked: mine && !now.eqb, action: function () { window.ruachEqb.play(name, null); } }];
      d.versions.forEach(function (v) {
        var g = t("{0} of plain gain, so the peaks stay at A's; no compressor, no limiter").replace("{0}", db(v.measure.gain_db));
        items.push({ ui: "eq", raw: true, label: "B · " + word(v), checked: mine && now.eqb === v.id, items: [
          { ui: "play", label: "Play", action: function () { window.ruachEqb.play(name, v); } },
          { ui: "info", raw: true, label: t("Gain {0}").replace("{0}", db(v.measure.gain_db)) + (v.auto && v.auto.word ? " · " + t("picked by «{0}»").replace("{0}", v.auto.word) : ""), hint: g + " · " + v.created, muted: true },
          { ui: "download", label: "Download · FLAC", action: function () { window.ruachEqb.download(name, v, word(v)); } },
          { ui: "trash", label: "Delete this version", danger: true, action: function () { remove(name, v, word(v)); } }
        ] });
      });
      items.push({ sep: true }, { ui: "sliders", label: "EQ Transformation Preview…", hint: "hear the presets on this take and keep one as a version B", action: function () { open([name]); } });
      if (d.trash.length) items.push({ ui: "undo-2", label: "Bring back", items: d.trash.map(function (x) { var v = x.manifest; return { raw: true, label: "B · " + word(v), disabled: d.versions.some(function (y) { return y.id === v.id; }), action: function () { restore(name, x.trash_id); } }; }) });
      window.HeresyMenu.open(x, y, items);
    }).catch(function (e) { say(e.message, "bad"); });
  }
  function remove(name, v, word) {
    return ask("/lab/derived/delete", { name: name, id: v.id }).then(function () {
      var now = window.ruachEqb.playing();
      if (now.name === name && now.eqb === v.id) window.ruachEqb.play(name, null, true);   // its sound is gone from under the player: A at the same second
      say(t("Version B «{0}» deleted; A stays").replace("{0}", word), "good", { label: t("Bring back"), fn: function () { restore(name, v.id); } });
      return wait([name], 1);
    }).catch(function (e) { say(e.message, "bad"); });
  }
  function restore(name, tid) { return ask("/lab/derived/restore", { name: name, id: tid }).then(function () { return wait([name], 1); }).catch(function (e) { say(e.message, "bad"); }); }
  document.addEventListener("click", function (e) {    // on every card, before the card's own click
    var b = e.target && e.target.closest && e.target.closest("[data-eqb-of]");
    if (!b) return;
    e.preventDefault(); e.stopPropagation();
    var r = b.getBoundingClientRect();
    menu(b.dataset.eqbOf, r.left, r.bottom + 4);
  }, true);

  // ------------------------------------------------------------------ the Refiner gets A
  function remind(name) {
    var r = name && row(name), v = (r && r.eqb) || [];
    if (!v.length || S.said[name]) return;
    S.said[name] = true;
    say(t("The Refiner takes version A, the original. Its Equalizer applies the same preset: {0}").replace("{0}", v.map(function (x) { return x.preset.indexOf("u:") === 0 ? x.name : t(x.name); }).join(", ")));
  }

  // ------------------------------------------------------------------ the overlay: the picker (the Composer's) and the preview (a take's)
  function boxHtml() {
    var fad = E.bands.map(function (f) { return '<div class="eq-band"><span class="eq-v mono" translate="no">0</span><input type="range" class="eq-f" min="-12" max="12" step="0.1" value="0" disabled tabindex="-1" aria-hidden="true">' +
      '<span class="eq-hz mono" translate="no">' + (f >= 1000 ? f / 1000 + "k" : f) + "</span></div>"; }).join("");
    var pv = S.mode === "preview";
    return '<div class="hd-box aeq-box eq-pop is-on" role="dialog" aria-modal="true" aria-label="' + (pv ? "EQ Transformation Preview" : "Auto-EQ on denoise") + '" tabindex="-1">' +
      '<div class="eq-head"><strong class="eq-title">' + (pv ? "EQ Transformation Preview" : "Auto-EQ on denoise") + '</strong><span class="eq-fill"></span>' +
        '<button type="button" class="eq-hbtn eq-x" data-aeq="close" aria-label="Close" data-tip="Close (Esc)">' + icon("x") + "</button></div>" +
      (pv ? '<div class="aeq-takes"><button type="button" class="eq-hbtn eq-x" data-aeq="prev" aria-label="Previous">' + icon("chevron-left") + '</button><span class="aeq-title" translate="no"></span><span class="aeq-count mono" translate="no"></span>' +
        '<button type="button" class="eq-hbtn eq-x" data-aeq="next" aria-label="Next">' + icon("chevron-right") + "</button></div>" : "") +
      '<div class="eq-state" aria-live="polite"></div>' +
      '<div class="eq-body"><div class="eq-side"><input type="search" class="eq-find" placeholder="Find a preset" aria-label="Find a preset" autocomplete="off" spellcheck="false"><div class="eq-list" role="listbox" aria-label="Presets"></div></div>' +
        '<div class="eq-main" dir="ltr"><div class="eq-now"><span class="eq-name"></span></div><canvas class="eq-curve" aria-hidden="true"></canvas><div class="eq-faders aeq-ghost">' + fad + "</div></div></div>" +
      '<div class="eq-foot"><span class="eq-why"></span></div>' +
      '<div class="aeq-acts">' + (pv ? '<button type="button" class="btn ghost small" data-aeq="play">' + icon("play") + "<span>Play</span></button>" +
        '<span class="aeq-ab"><button type="button" class="eq-hbtn" data-aeq="A" translate="no">A</button><button type="button" class="eq-hbtn" data-aeq="B" translate="no">B</button></span><span class="aeq-gain mono"></span>' : "") +
        '<span class="eq-fill"></span><button type="button" class="btn ghost small" data-aeq="close">Cancel</button><button type="button" class="btn small primary" data-aeq="ok"></button></div></div>';
  }
  function take() { return S.names[S.at] || ""; }
  function info() { return S.info[take()] || null; }
  function pickNow() { return S.mode === "pick" ? S.pick : info() && info().pick; }
  function shownId() { var p = pickNow(); return S.id || (p ? p.preset : ""); }   // "": by the style
  function show(mode, id) {
    if (S.back) close();
    S.mode = mode; S.id = id; S.query = ""; S.plan = null; S.side = "B"; S.before = document.activeElement;
    var back = S.back = document.createElement("div");
    back.className = "hd-back aeq-back";
    back.innerHTML = boxHtml();
    document.body.appendChild(back);
    requestAnimationFrame(function () { back.classList.add("is-on"); });
    back.addEventListener("click", function (e) {
      if (e.target === back) return close();
      var it = e.target.closest(".eq-item"), b = e.target.closest("[data-aeq]");
      if (it) return choose(it.dataset.id);
      if (!b) return;
      var a = b.dataset.aeq;
      if (a === "close") close();
      else if (a === "prev" || a === "next") go(S.at + (a === "next" ? 1 : -1));
      else if (a === "play") play();
      else if (a === "A" || a === "B") side(a);
      else if (a === "ok") ok();
    });
    back.querySelector(".eq-find").addEventListener("input", function () { S.query = this.value; paintList(); });
    window.addEventListener("keydown", onKey, true);
    window.addEventListener("resize", paintBox);
    if (E.mineLoad) E.mineLoad().then(function () { if (S.back === back) { paintList(); paintBox(); } });
    paintList(); paintBox();
    back.querySelector(".aeq-box").focus({ preventScroll: true });
    if (mode === "preview") go(0);
  }
  function close() {
    if (!S.back) return;
    S.back.remove(); S.back = null; S.seq++;
    if (S.mode === "preview") E.preview(null);         // the player's own equalizer as the hand left it
    S.mode = "";
    window.removeEventListener("keydown", onKey, true);
    window.removeEventListener("resize", paintBox);
    if (S.before && S.before.isConnected) S.before.focus();
  }
  function onKey(e) {
    if (!S.back || document.querySelector(".hd-back:not(.aeq-back):not(.is-leaving)")) return;
    if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); return close(); }
    if (e.key === "Tab") {                             // the focus stays in the window
      var f = Array.prototype.filter.call(S.back.querySelectorAll("button, input"), function (x) { return !x.disabled && x.offsetParent; }), i = f.indexOf(document.activeElement);
      e.preventDefault(); e.stopPropagation();
      if (f.length) f[(i + (e.shiftKey ? f.length - (i < 0 ? 0 : 1) : 1)) % f.length].focus();
      return;
    }
    if (S.mode === "preview" && e.key === " " && !/^(BUTTON|INPUT)$/.test(e.target.tagName)) { e.preventDefault(); e.stopPropagation(); return play(); }
    if (S.back.contains(e.target) || e.target === document.body) e.stopPropagation();
  }
  function paintList() {
    var host = S.back && S.back.querySelector(".eq-list");
    if (!host) return;
    var f = S.query.trim().toLowerCase(), hit = function (n) { return !f || n.toLowerCase().indexOf(f) >= 0 || t(n).toLowerCase().indexOf(f) >= 0; };
    var have = {}; ((info() && info().versions) || []).forEach(function (v) { have[v.preset.id] = 1; });
    var item = function (id, name, why, own) {
      return '<button type="button" role="option" class="eq-item" data-id="' + esc(id) + '" aria-selected="' + (id === S.id) + '"' + (own ? ' translate="no"' : "") + (why ? ' data-tip="' + esc(why) + '"' : "") + ">" + esc(name) + (have[id] ? '<i class="aeq-has" translate="no">B</i>' : "") + "</button>";
    };
    var html = hit("By the style") ? item("", "By the style", "The preset picked by the style's words: the first genre named decides, then an instrument; the guide (F1) has the table") : "";
    var mine = (E.mine ? E.mine() : []).filter(function (m) { return hit(m.name); });
    if (mine.length) html += '<div class="eq-grp eq-grp-mine" role="presentation">My presets</div>' + mine.map(function (m) { return item("u:" + m.name, m.name, "", true); }).join("");
    (window.RuachEq.groups || []).forEach(function (g) {
      var l = E.presets.filter(function (p) { return p.group === g && p.id !== "flat" && (hit(p.name) || hit(g)); });
      if (l.length) html += '<div class="eq-grp" role="presentation">' + esc(g) + "</div>" + l.map(function (p) { return item(p.id, p.name, p.why); }).join("");
    });
    host.innerHTML = html || '<div class="eq-none">No preset matches</div>';
    var sel = host.querySelector('[aria-selected="true"]');
    if (sel) host.scrollTop = Math.max(0, sel.offsetTop - host.offsetTop - host.clientHeight / 2);
  }
  function say1(el, text) { if (el.textContent !== text) el.textContent = text; }
  function paintBox() {
    if (!S.back) return;
    var box = S.back, id = shownId(), c = id && E.curveOf(id), p = pickNow(), g = c ? c.gains : E.bands.map(function () { return 0; }), $q = function (s) { return box.querySelector(s); };
    Array.prototype.forEach.call(box.querySelectorAll(".eq-item"), function (b) { b.setAttribute("aria-selected", String(b.dataset.id === S.id)); });
    var nm = $q(".eq-name");
    say1(nm, c ? c.name : "");
    if (id.indexOf("u:") === 0) nm.setAttribute("translate", "no"); else nm.removeAttribute("translate");
    Array.prototype.forEach.call(box.querySelectorAll(".eq-band"), function (b, i) { b.querySelector(".eq-f").value = g[i]; b.querySelector(".eq-v").textContent = (g[i] > 0 ? "+" : g[i] < 0 ? "−" : "") + Math.abs(g[i]); b.classList.toggle("is-set", !!g[i]); });
    E.draw($q(".eq-curve"), g, S.mode === "preview" && S.plan ? S.plan.pre + S.plan.gain_db : (c && c.pre) || 0, true);
    var pr = E.presets.filter(function (x) { return x.id === id; })[0];
    say1($q(".eq-why"), pr ? pr.why : "");
    var st = S.id ? "" : !p ? "…" : p.by === "default" ? t("No genre or instrument of the table in this style: the lightest cut") : t("Picked by «{0}» in the style").replace("{0}", p.word);
    if (S.mode === "pick") {
      say1($q(".eq-state"), st || t("This preset for every new song, whatever its style"));
      say1($q('[data-aeq="ok"]'), "Choose");
      return;
    }
    var inf = info(), has = inf && inf.versions.some(function (v) { return v.preset.id === id && (id.indexOf("u:") !== 0 || String(v.preset.gains) === String(g)); }), n = S.names.length, now = window.ruachEqb.playing();
    say1($q(".aeq-title"), title(take())); say1($q(".aeq-count"), n > 1 ? S.at + 1 + " / " + n : "");
    $q('[data-aeq="prev"]').hidden = $q('[data-aeq="next"]').hidden = n < 2;
    $q('[data-aeq="prev"]').disabled = S.at <= 0; $q('[data-aeq="next"]').disabled = S.at >= n - 1;
    say1($q(".eq-state"), (st ? st + " · " : "") + t(S.side === "A" ? "You hear A, as it was decoded" : "You hear the version B to come: the take's copy made with the preset"));
    $q('[data-aeq="A"]').setAttribute("aria-pressed", String(S.side === "A")); $q('[data-aeq="B"]').setAttribute("aria-pressed", String(S.side === "B"));
    say1($q(".aeq-gain"), S.plan ? t("Gain {0}").replace("{0}", db(S.plan.gain_db)) : "…");
    var on1 = now.name === take() && now.on && !now.eqb, pb = $q('[data-aeq="play"]');
    if (pb.dataset.on !== String(on1)) { pb.dataset.on = String(on1); pb.innerHTML = icon(on1 ? "pause" : "play") + "<span>" + (on1 ? "Pause" : "Play") + "</span>"; }
    var okb = $q('[data-aeq="ok"]');
    say1(okb, n > 1 ? t("Apply as B to {0} takes").replace("{0}", n) : has ? "Already a version B" : "Apply as B");
    okb.disabled = S.busy || !c || (n < 2 && has);
  }
  function choose(id) {
    S.id = id; S.plan = null; S.side = "B";
    paintBox();
    if (S.mode === "preview") plan();
  }
  function go(i) {                                     // another of the takes: its versions, its style's preset, its gain
    if (i < 0 || i >= S.names.length) return;
    var was = window.ruachEqb.playing(), on1 = was.on && S.names.indexOf(was.name) >= 0 && i !== S.at;
    S.at = i; S.plan = null; paintBox();
    var name = take(), seq = ++S.seq;
    ask(q("", { name: name })).then(function (d) {
      S.info[name] = d;
      if (seq !== S.seq) return;
      paintList(); paintBox();
      plan().then(function () { if (on1 && seq <= S.seq && take() === name && S.back) { hear(true); window.ruachEqb.play(name, null); } });
    }).catch(function (e) { if (seq === S.seq) fail(e); });
  }
  function fail(e) { if (S.back) S.back.querySelector(".eq-state").textContent = t("This preset cannot be heard: {0}").replace("{0}", e.message); }
  function plan() {                                    // the gain the version would have, then the player's copy made with both: what plays is the version to come
    var id = shownId(), name = take(), seq = ++S.seq;
    if (!id) return Promise.resolve();
    return ask(q("/plan", { name: name, preset: id })).then(function (p) { if (seq !== S.seq || !S.back) return; S.plan = p; hear(); paintBox(); }, function (e) { if (seq === S.seq) fail(e); });
  }
  // the curve goes over this take's A alone: a B of it playing gives way to A at the same second, another song in the player keeps its own sound
  function hear(starts) {
    var now = window.ruachEqb.playing();
    if (!starts && now.name !== take()) return E.preview(null);
    if (!starts && now.eqb) window.ruachEqb.play(take(), null, true);
    E.preview(S.side === "A" || !S.plan ? { pre: 0, g: null } : { pre: Math.round((S.plan.pre + S.plan.gain_db) * 100) / 100, g: S.plan.gains });
  }
  function side(a) { S.side = a; hear(); paintBox(); }
  function play() {
    var now = window.ruachEqb.playing();
    if (S.plan) hear(now.name !== take() || !!now.eqb);
    if (now.name === take() && !now.eqb) window.ruachEqb.toggle(); else window.ruachEqb.play(take(), null);
    setTimeout(paintBox, 60);
  }
  ["play", "pause", "ended"].forEach(function (ev) { document.addEventListener(ev, function () { if (S.mode !== "preview") return; if (S.plan) hear(); paintBox(); }, true); });
  function ok() {
    if (S.mode === "pick") { setPreset(S.id); return close(); }
    var names = S.names.slice();
    S.busy = true; paintBox();
    ask(q("/make"), { names: names, preset: S.id, workspace: S.ws }).then(function () {
      S.busy = false; close();
      say(t("Making the version B…"));
      return wait(names, 1).then(function (all) {
        if ((all || []).some(function (a) { return a.running.some(function (r) { return r.status === "failed"; }); })) return;
        say(t("Version B is under the card's EQ button; A is as it was"), "good");
      });
    }).catch(function (e) { S.busy = false; say(e.message, "bad"); paintBox(); });
  }
  // one take anywhere; several only as the selected ones of a workspace of the user's own, never of the root (the lab refuses them too)
  function userWs() { var c = HC(), p = c && c.place ? c.place() : ""; return p && p.charAt(0) !== "_" ? p : ""; }
  function open(names) {
    names = (names || []).filter(function (n) { return n && !/^session-/.test(n); });
    if (!names.length) return;
    if (names.length > 1 && !userWs()) return say(t("Several takes at once only in a workspace of your own, never in All Workspaces: open one and select them there"), "warn");
    S.names = names; S.at = 0; S.ws = names.length > 1 ? userWs() : ""; S.info = {};
    show("preview", "");
  }
  function openPick() { styleSeen = null; readStyle(); show("pick", preset()); }

  function init() {
    if ($("autoEq")) $("autoEq").addEventListener("click", function (e) { e.preventDefault(); setOn(!on()); });
    if ($("autoEqPreset")) $("autoEqPreset").addEventListener("click", function (e) { e.preventDefault(); openPick(); });
    if ($("style")) ["input", "change"].forEach(function (ev) { $("style").addEventListener(ev, function () { if (on()) readStyle(); }); });
    document.addEventListener("click", function () { if (on()) setTimeout(readStyle, 0); }, true);   // a style put in by a button (a take reused, a saved style) says no input event
    paint();
    if (on() && preset().indexOf("u:") === 0 && E.mineLoad) E.mineLoad().then(paint);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
  window.HeresyAutoEq = { on: on, preset: preset, setOn: setOn, setPreset: setPreset, sent: sent, landed: landed, cardBtn: cardBtn, menu: menu, open: open, openPick: openPick, close: close, remind: remind, userWs: userWs,
                          state: function () { return { mode: S.mode, id: S.id, names: S.names.slice(), at: S.at, side: S.side, plan: S.plan, pick: S.pick }; } };   // the last for the checks
})();
