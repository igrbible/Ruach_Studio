// HERESY 1549 (Viktor 18.10.2026: «Порогресс бары повсюду прикрути где только возможно. Сделай как в Художнике… снизу прямо над
// плеером отцентрованно, примерно 800px шириной полосу»): what the lab is doing now, in every room, a bar each, centred above the
// player: a training run and the listener by their steps, a job of the Refiner by its time against what it is expected to take (the
// lab counts both, so the page's clock does not matter), a job that says nothing of its length striped, its time running. The
// Artist's own runs keep their bar in its room and are left out there.
(function () {
  "use strict";
  var P = { rows: [], at: 0, hid: {} };
  function $(id) { return document.getElementById(id); }
  function tr(s) { return window.RuachI18n ? window.RuachI18n.t(s) : s; }
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function clock(s) { s = Math.max(0, Math.round(s)); return s >= 3600 ? Math.floor(s / 3600) + ":" + ("0" + Math.floor(s % 3600 / 60)).slice(-2) + ":" + ("0" + s % 60).slice(-2) : Math.floor(s / 60) + ":" + ("0" + s % 60).slice(-2); }
  // HERESY 3573 (the audit of 28.12.2026, A-43: «a job begun from a step's window can be stopped nowhere»): every job of the lab stopped where it is shown,
  // the strip, the Refiner's live rows and tree, and from the queue under the lamp, one way for all of them: a ✕ pressed twice (the first press asks), then
  // the lab's POST /jobs/stop; a training asks as the Trainer does. {heresy-job-stopped} says which one, for whoever watches it
  var J = { armed: "", timer: 0, gone: {} };
  function toast(t, k) { if (window.HeresyToast) window.HeresyToast(t, k); }
  function byHand(e) { return /^(stopped( by hand)?|cancelled|taken off the queue)$/.test(String((e && e.message) || e || "")); }
  function stopSend(key) {
    var ask = /^train:/.test(key) && window.HeresyDialog
      ? window.HeresyDialog.confirm(tr("Stop {0}?").replace("{0}", key.slice(6)) + "\n\n" + tr("The training saves what it has learned on the way out; the epochs saved so far stay."), { ok: tr("Stop"), cancel: tr("Stay"), danger: true })
      : Promise.resolve(true);
    return ask.then(function (yes) {
      if (yes !== true) return null;
      return fetch("/lab/jobs/stop", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ key: key }) })
        .then(function (r) { return r.json().then(function (b) { if (!r.ok) throw new Error(b.error || r.status); return b; }, function () { throw new Error(String(r.status)); }); })
        .then(function (b) { window.dispatchEvent(new CustomEvent("heresy-job-stopped", { detail: { key: key, was: b.was } })); return b; });
    });
  }
  function stopSays(key) { return J.gone[key] ? "gone" : J.armed === key ? "armed" : ""; }   // for the key of whoever paints it
  function stopBtn(key, stopping) {
    if (J.gone[key] || stopping) return '<span class="js-stopping">' + esc(tr("stopping\u2026")) + "</span>";
    var armed = J.armed === key;
    return '<button type="button" class="q-off js-stop' + (armed ? " is-armed" : "") + '" data-job-stop="' + esc(key) + '" aria-label="' + esc(tr(armed ? "Press again to stop it" : "Stop it")) + '" data-tip="' +
      esc(tr(armed ? "Press again to stop it" : "Stop it: what waits leaves the queue, what runs ends now and leaves nothing half made")) + '">' + (armed ? esc(tr("Stop it?")) : "\u2715") + "</button>";
  }
  function stopRepaint() { paint(); window.dispatchEvent(new CustomEvent("heresy-job-arm")); }
  function stopPress(key) {
    if (J.gone[key]) return;
    clearTimeout(J.timer);
    if (J.armed !== key) {
      J.armed = key;
      J.timer = setTimeout(function () { J.armed = ""; stopRepaint(); }, 4000);
      stopRepaint();
      return;
    }
    J.armed = ""; J.gone[key] = 1;
    stopRepaint();
    var back = function () { delete J.gone[key]; stopRepaint(); };
    stopSend(key).then(function (b) { if (!b) { back(); return; } toast(tr(b.was === "queued" ? "Taken off the queue" : "Stopped")); setTimeout(back, 4000); },
                       function (e) { back(); toast(tr("Could not: {0}").replace("{0}", tr(e.message || String(e))), "bad"); });
  }
  document.addEventListener("click", function (e) {
    var b = e.target && e.target.closest && e.target.closest("[data-job-stop]");
    if (b) { e.preventDefault(); e.stopPropagation(); stopPress(b.dataset.jobStop); }
  }, true);
  // HERESY 3573 (its reader's review: a second page's look, or a late one, began a stopped work anew): a long work of the lab is waited for by asking the very
  // address that starts it, so the ask says by whom: &by=press a hand's, which starts it; self the Studio's own wish, never over a hand's Stop; look
  // whoever waits, which starts nothing. first: this ask is the press (or the wish), the ones after it look
  function by(first, self) { return "&by=" + (first ? self ? "self" : "press" : "look"); }
  // of a take's tree (GET /lab/derived): whether a hand stopped its work of this id, also when the job itself is long let go of
  function stoppedIn(d, id) { return (d && d.stopped || []).indexOf(id) >= 0 || (d && d.running || []).some(function (j) { return j.id === id && (j.status === "failed" || j.status === "cancelled") && byHand(j.error || j.status); }); }
  window.HeresyJobs = { by: by, stoppedIn: stoppedIn, btn: stopBtn, says: stopSays, press: stopPress, send: stopSend, byHand: byHand, who: who,
    UNUSED: "A card of yours could do this, but the Studio's packages here are the processor's (the card's driver came after the install). Quit the Studio and start it again: RuachStudio.exe offers to bring the card's, about 3 GB" };   // HERESY 3599
  // whose a job is, as the strip and the queue write it: a take's name without its stamp, a picture's words, a reading's title (its label)
  function who(r) { return r.title != null ? title(r.title) : title(r.name); }
  function title(name) { return String(name || "").replace(/^\d{8}-\d{6}-(\d+-)?/, ""); }
  function strip() {
    var el = $("jobStrip");
    if (!el) {
      el = document.createElement("div"); el.id = "jobStrip"; el.className = "job-strip"; el.setAttribute("aria-live", "polite"); el.hidden = true; document.body.appendChild(el);
      el.addEventListener("click", function (e) { if (e.target.closest(".js-fold")) { foldKeep(!folded()); paint(); } });   // HERESY 1569
    }
    return el;
  }
  // HERESY 1569 (Viktor 19.10.2026, his picture of the canvas under the strip): the strip folds to one thin line, kept so in this browser
  var FOLD = "yue2.jobStripFold";
  function folded() { try { return localStorage.getItem(FOLD) === "1"; } catch (e) { return false; } }
  function foldKeep(on) { try { localStorage.setItem(FOLD, on ? "1" : ""); } catch (e) { /* private mode */ } }
  function artRoom() { var v = document.getElementById("view-artist"); return !!v && !v.classList.contains("is-hidden") && v.offsetParent !== null; }
  // HERESY 1617 (Viktor 20.10.2026: «LoRA training progress bar сделай уже и размести прямо над свёрнутым Server Log фреймом»): the
  // training runs in a bar of their own over the Server log, wherever it stands; a run a line; a click opens the Trainer
  function trainStrip() {
    var el = $("trainStrip");
    if (!el) {
      el = document.createElement("div"); el.id = "trainStrip"; el.className = "train-strip"; el.setAttribute("aria-live", "polite"); el.hidden = true;
      el.dataset.tip = "LoRA training now: a click opens the Trainer";
      document.body.appendChild(el);
      el.addEventListener("click", function () { var t = document.querySelector('.topbar [data-tab="train"]'); if (t) t.click(); });
    }
    return el;
  }
  // HERESY 2723 (the resource audit of 18.11.2026, R1d: both strips built whole every second while anything ran, and a training runs for days, 23 to
  // 45 ms a tick, a hidden tab too): a hidden tab paints nothing and paints at once when seen again; the boxes are measured before anything is
  // written; a word, a mark or a width is written only when it changed (in this page a text written again, the same or not, costs a style pass of 5
  // to 9 ms); a strip's rows are built anew only when they are other rows, between that only their words and their bars move
  function put(el, text) { if (el && el.textContent !== text) el.textContent = text; }
  function shown(el, on) { if (el && el.hidden === on) el.hidden = !on; }
  function width(row, pct) { var i = row && row.querySelector(".js-bar i"), w = (pct == null ? 100 : Math.round(pct * 100)) + "%"; if (i && i.style.width !== w) i.style.width = w; }
  function lang() { return window.RuachI18n && window.RuachI18n.lang ? window.RuachI18n.lang() : ""; }
  function proc(g) { return window.HeresyProc ? window.HeresyProc.short(g) : "GPU " + g; }   // HERESY 2733: GPU0, XPU0, GPU0+1+2
  function rowsInto(el, key, build, move) {
    if (el._rows === key && el.firstChild) { move(); return; }
    el._rows = key; el.innerHTML = build();
  }
  function empty(el) { if (el.firstChild) { el.innerHTML = ""; el._rows = ""; } }
  function paintTrain(list, since, d) {
    var el = trainStrip(), dock = $("logDock"), eng = $("view-engine");
    // HERESY 1862: the log folded to a chip carries the training: its percent and a thin line along its foot; the bar itself waits for the unfold
    var chipped = !!(dock && dock.classList.contains("is-chip")), cp = $("logDockChipPct"), t0 = list[0], tp = t0 && t0.steps ? Math.min(1, (t0.step || 0) / t0.steps) : null;
    if (dock) { dock.classList.toggle("has-train", !!list.length); dock.style.setProperty("--chip-train", tp != null ? (tp * 100).toFixed(1) + "%" : "0%"); }
    if (cp) { shown(cp, chipped && tp != null); put(cp, tp != null ? Math.round(tp * 100) + "%" : ""); }
    // HERESY 2522 (the UIX audit 13.11.2026, №2: the training's card over the rooms' fields): the log folded (a chip or not) is the player's button;
    // the training is the system bar's job and that button's percent then, and its card stands only over the log unfolded
    var pb = $("pbLog"), pp = $("pbLogPct"), shut = chipped || !!(dock && dock.classList.contains("is-folded"));
    if (pb) { pb.classList.toggle("has-train", !!list.length && tp != null); pb.style.setProperty("--pb-train", tp != null ? (tp * 100).toFixed(1) + "%" : "0%"); }
    if (pp) { shown(pp, tp != null); put(pp, tp != null ? Math.round(tp * 100) + "%" : ""); }
    if (shut) { shown(el, false); roomFor(null); return; }
    if (!list.length) { shown(el, false); empty(el); roomFor(null); return; }
    // HERESY 1630 (Viktor 20.10.2026: «При открытом Engine прогресс бары Тренера поверх идут и не скрываются»): Engine has the log and the cards of its own
    if (eng && !eng.classList.contains("is-hidden")) { shown(el, false); roomFor(null); return; }
    // the dock is fixed: no offsetParent, its box (measured before this paint wrote anything) says whether it stands
    if (d && d.width && d.height) { el.style.left = Math.round(d.left) + "px"; el.style.right = "auto"; el.style.width = Math.round(d.width) + "px"; el.style.bottom = Math.round(window.innerHeight - d.top + 6) + "px"; }
    else { el.style.left = "auto"; el.style.right = "16px"; el.style.width = "min(420px, calc(100vw - 32px))"; el.style.bottom = "120px"; }
    shown(el, true);
    var says = list.map(function (r) {
      var pct = r.steps ? Math.min(1, (r.step || 0) / r.steps) : null, left = r.eta != null ? Math.max(0, r.eta - since) : null;
      return [pct, (r.steps ? tr("step {0} of {1}").replace("{0}", r.step || 0).replace("{1}", r.steps) : "") + (pct != null ? " · " + Math.round(pct * 100) + "%" : "") +
        (left != null ? " · " + tr("about {0} left").replace("{0}", clock(left)) : "")];
    });
    rowsInto(el, lang() + "|" + list.map(function (r) { return r.name + "\u0001" + r.gpu; }).join("\u0002"), function () {
      return list.map(function (r, k) {
        return '<div class="js-row ts-row"><div class="js-head"><b>' + esc(tr("LoRA training")) + '</b><span class="js-name" translate="no">' + esc(r.name) + "</span>" +
          (r.gpu != null ? '<span class="js-gpu mono">' + esc(proc(r.gpu)) + "</span>" : "") + "</div>" +
          '<span class="ar-progress-bar js-bar"><i style="width:' + (says[k][0] == null ? 100 : Math.round(says[k][0] * 100)) + '%"></i></span>' +
          '<span class="ts-say mono">' + esc(says[k][1]) + "</span></div>";   // the step and the time under the bar: the name keeps its room
      }).join("");
    }, function () {
      Array.prototype.forEach.call(el.children, function (row, k) { if (says[k]) { put(row.querySelector(".ts-say"), says[k][1]); width(row, says[k][0]); } });
    });
    roomFor(el);
  }
  // HERESY 1652: the bars' height as room on the page (--train-strip-room): under the takes and the runs, and above the Artist's Paint
  function roomFor(el) {
    var h = el && !el.hidden ? Math.ceil(el.getBoundingClientRect().height) + 6 : 0;
    if (document.body.style.getPropertyValue("--train-strip-room") !== h + "px") document.body.style.setProperty("--train-strip-room", h + "px");
    document.body.classList.toggle("has-train-strip", h > 0);   // HERESY 1653: the columns' spacer, only while the bars stand
  }
  window.HeresyTrainStrip = { paint: function () { paint(); }, el: trainStrip };
  function stripRoom(px) { if (document.body.style.getPropertyValue("--jobs-strip-room") !== px + "px") document.body.style.setProperty("--jobs-strip-room", px + "px"); }
  function paint() {
    if (document.hidden) return;                                // HERESY 2723: nothing for a hidden tab; seen again, painted at once (below)
    var el = strip(), since = (Date.now() - P.at) / 1000, art = artRoom(), dock = $("logDock"), bar = $("playbar");
    var d = dock ? dock.getBoundingClientRect() : null, br = bar ? bar.getBoundingClientRect() : null, gr = document.querySelector(".submit-bar"), gen = gr ? gr.getBoundingClientRect() : null;   // 2723: measured before anything is written
    var rows = P.rows.filter(function (r) { return !(art && /^(art|artist)\b/.test(r.key || "")); });
    paintTrain(rows.filter(function (r) { return /^train:/.test(r.key || ""); }), since, d);   // HERESY 1617: over the Server log
    rows = rows.filter(function (r) { return !/^train:/.test(r.key || ""); });
    // HERESY 3570: over the Musician's row of Probes, Variations and Generate song where that row stands on the player: the strip lay on its buttons (1588's
    // dissolving under the pointer stays for the rest); the Undo stands over the strip. HERESY 3562: a start's band lies between the player and all of that
    var ground = br && br.height ? br.top - (window.HeresyStart ? window.HeresyStart.band() : 0) : 0, over = ground ? window.innerHeight - ground : 0;
    if (gen && gen.height && ground && gen.bottom <= ground + 4 && ground - gen.bottom < 40) over = window.innerHeight - gen.top;
    el.style.bottom = (Math.max(0, over) + 10) + "px";   // the player is fixed, so no offsetParent: its box says where it stands
    if (!rows.length) { shown(el, false); empty(el); stripRoom(0); return; }
    shown(el, true);
    var fo = folded(), fold = '<button type="button" class="js-fold" aria-expanded="' + !fo + '" data-tip="' + esc(tr(fo ? "Unfold the jobs\' strip" : "Fold the jobs\' strip")) + '">' + (fo ? "▴" : "▾") + "</button>";
    el.classList.toggle("is-folded", fo);
    var list = rows.slice(0, fo ? 1 : 4);
    var says = list.map(function (r) {
      var pct = null, say = "";
      if (r.status !== "running") say = tr("waiting");
      else if (r.steps) { pct = Math.min(1, (r.step || 0) / r.steps); say = tr("step {0} of {1}").replace("{0}", r.step || 0).replace("{1}", r.steps); }
      else if (r.expect) {
        var el2 = (r.elapsed || 0) + since;
        pct = Math.min(0.97, el2 / r.expect);
        say = clock(el2) + (el2 < r.expect ? " · " + tr("about {0} left").replace("{0}", clock(r.expect - el2)) : " · " + tr("longer than usual"));
      } else if (r.elapsed != null) say = clock(r.elapsed + since);
      return [pct, say + (pct != null ? " · " + Math.round(pct * 100) + "%" : "")];
    });
    var key = fo + "|" + lang() + "|" + rows.length + "|" + list.map(function (r, k) { return [r.key, r.what, r.label, r.name, r.gpu, r.where, r.packages, r.status, says[k][0] == null, stopSays(r.key), !!r.stopping].join("\u0001"); }).join("\u0002");
    rowsInto(el, key, function () {
      return fold + list.map(function (r, k) {
        var what = String(r.what || "").split(" · ").map(tr).join(" · ") + (r.label ? " · " + r.label : ""), pct = says[k][0];
        return '<div class="js-row' + (pct == null ? " is-open" : "") + (r.status !== "running" ? " is-waiting" : "") + '">' +
          '<div class="js-head"><b>' + esc(what) + '</b><span class="js-name" translate="no">' + esc(who(r)) + "</span>" +
          (r.gpu != null && r.gpu !== "cpu" ? '<span class="js-gpu mono">' + esc(proc(r.gpu)) + "</span>"
            : r.status === "running" && (r.gpu === "cpu" || r.where === "processor") ? '<span class="js-gpu"' + (r.packages ? ' data-tip="' + esc(tr(window.HeresyJobs.UNUSED)) + '"' : "") + ">" + esc(tr("on the processor")) + "</span>" : "") +   // HERESY 3599
          '<span class="js-time mono">' + esc(says[k][1]) + "</span>" + (/^arc:/.test(r.key) ? "" : stopBtn(r.key, r.stopping)) + "</div>" +   // HERESY 3573
          '<span class="ar-progress-bar js-bar"><i style="width:' + (pct == null ? 100 : Math.round(pct * 100)) + '%"></i></span></div>';
      }).join("") + (!fo && rows.length > 4 ? '<div class="js-more row-hint">' + esc(tr("and {0} more").replace("{0}", rows.length - 4)) + "</div>" : "") +
        (fo && rows.length > 1 ? '<span class="js-also">' + esc(tr("and {0} more").replace("{0}", rows.length - 1)) + "</span>" : "");
    }, function () {
      Array.prototype.forEach.call(el.querySelectorAll(".js-row"), function (row, k) { if (says[k]) { put(row.querySelector(".js-time"), says[k][1]); width(row, says[k][0]); } });
    });
    key += "|" + el.style.bottom + "|" + ground;          // HERESY 3598: and when what it stands on changes (the launch row in two lines): the Undo lay on it
    stripRoom(el._h && el._hk === key ? el._h : (el._hk = key, el._h = Math.round(el.offsetHeight + parseFloat(el.style.bottom) - (ground ? window.innerHeight - ground : 0))));   // measured when its rows change alone
  }
  window.addEventListener("heresy-activity", function (e) {
    P.rows = ((e.detail && e.detail.running) || []).slice();
    P.at = Date.now();
    paint();
  });
  // the seconds run on between the lab's answers; HERESY 2721/2723: by the page's mode, every second awake, every 15 s seen but untouched (idle_ui),
  // nothing hidden, and at once when it wakes
  var tickStrips = function () { if (P.rows.length) paint(); };
  if (window.HeresyIdle) window.HeresyIdle.every(1000, tickStrips, { idle: 15000 }); else setInterval(tickStrips, 1000);
  // HERESY 1588 (Viktor 19.10.2026: «Прогресс бар закрывает кнопки синтеза в Творце. Давай при наведении указателя мыши в область этих
  // кнопок и движков временно растворять этот оверлей прогресса»): the strip takes no click but its fold button, so what lies under it
  // always worked, only unseen; a control under the pointer there (a button, a slider, a box, a chip) dissolves the strip until the
  // pointer leaves it
  var UNDER = "button, input, select, textarea, a[href], label, summary, [role=slider], [role=button], [role=tab], .chip";
  document.addEventListener("pointermove", function (e) {
    var el = document.getElementById("jobStrip");
    if (!el || el.hidden) return;
    var r = el.getBoundingClientRect(), m = 12, thin = false;
    if (e.clientX >= r.left - m && e.clientX <= r.right + m && e.clientY >= r.top - m && e.clientY <= r.bottom + m) {
      if (el.classList.contains("is-thin")) thin = true;
      else { var u = document.elementFromPoint(e.clientX, e.clientY); thin = !!u && !el.contains(u) && !!u.closest(UNDER); }
    }
    if (thin !== el.classList.contains("is-thin")) el.classList.toggle("is-thin", thin);
  }, { passive: true });
})();
