// HERESY 1063 / 1090: the LoRA Trainer, LoRAs for YuE2 from your own songs (lab/training.py does the work: the
// studio's own trainer, lab/trainer, or Ostris' AI-Toolkit as the reference). Viktor, 02.10.2026: on par with the
// other rooms. So:
//   on top     the runs that are training, each a line with its progress, time left and loss
//   a row      1 Material › 2 The set › 3 Train › 4 Telemetry, as Post's steps: one open at a time, each
//              step summed up in its pill, the next one opened when a step is done
//   Telemetry  one run: progress, the numbers, the curves of both halves (what they mean said under them),
//              its epochs: one picked, into loras/ or out of it, or downloaded
//   the column every run a card, as the takes are in the Creator: Active · All · Archived · Trash, searched; a
//              running one lit as a playing take; archive, delete (to the trash, its adapters asked about),
//              restore, delete for good. Folds to a strip on the right.
(function () {
  "use strict";

  var KINDS = {
    style:    { label: "Style", say: "genre, production, a band's sound", o: { rank: 32, epochs: 40, ar_loss_weight: 0.5, ar_kl_weight: 0.2, ar_lr_multiplier: 0.5 } },
    voice:    { label: "Voice", say: "one singer's timbre", o: { rank: 32 /* HERESY 1496 (Viktor: «нужно r32»): r16 did not carry a voice's texture */, epochs: 30, ar_loss_weight: 0.3, ar_kl_weight: 0.3, ar_lr_multiplier: 0.5 } },
    language: { label: "Language", say: "diction of a language; exact lyrics, many voices", o: { rank: 32, epochs: 20, ar_loss_weight: 1.0, ar_kl_weight: 0.1, ar_lr_multiplier: 1.0 } },
    artist:   { label: "Artist", say: "all of it; a large, varied catalogue", o: { rank: 32, epochs: 20, ar_loss_weight: 0.7, ar_kl_weight: 0.2, ar_lr_multiplier: 0.7 } }
  };
  var PANES = ["raw", "set", "train", "run", "stereo"];   // HERESY 2340: the stereo guard, a step of its own
  var state = {
    hooks: null, data: null, trash: [], raw: null, rows: [], kind: "style",
    set: recall("yue2.trSet") || "", pane: recall("yue2.trPane") || "", sel: recall("yue2.trRun") || "", epoch: "", cmp: "",
    filter: recall("yue2.trFilter") || "all", search: "", folded: recall("yue2.trFolded") === "1", timer: 0, first: true,
    st: recall("yue2.trState") || "",              // HERESY 1659: a state the runs are seen by
    newRun: false,                                 // HERESY 2960: the wizard is a new run's; never kept, a reload shows the chosen run again
    stacked: recall("yue2.trStacked") === "1",      // HERESY 1299: the Telemetry's curves one under the other
    view: ({ "1": "stacked", "2": "combined" })[recall("yue2.trStacked")] || "side"   // HERESY 2623: side by side, one under the other, together
  };
  function $(id) { return document.getElementById(id); }
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  function recall(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function keep(k, v) { try { if (v == null || v === "") localStorage.removeItem(k); else localStorage.setItem(k, v); } catch (e) { /* private window */ } }
  // HERESY 3281: the Studio's two bases by their names, the 4.6B the default (askBase below)
  var B46 = "YuE2-RS-FTW-4.6B", B3 = "YuE2-3B";
  var LACK46 = "YuE2-RS-FTW-4.6B, the Trainer's default base: its trainer weights are not here. Engine → Models → LoRA trainer's base fetches them (12.5 GB), or choose YuE2 3B in Base.";
  function toast(t, bad) { state.hooks && state.hooks.toast(t, bad ? "bad" : ""); }
  function api(path, body) {
    var opt = body === undefined ? {} : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) };
    return fetch("/lab" + path, opt).then(function (r) { return r.json().then(function (b) {
      // HERESY 3020 (the review: the Trainer's start refused by busy cards in a toast that named no one): who holds them, in the Studio's dialog
      if (r.status === 409 && b.busy && window.HeresyDialog && window.HeresyDialog.cardsBusy) window.HeresyDialog.cardsBusy(b.busy, { cancel: "Close" });
      if (!r.ok && r.status !== 202) throw new Error(b.error || r.status); return b;
    }); });
  }
  function confirmBox(text, opts) { return window.HeresyDialog.confirm(text, opts); }
  function clock(s) { s = Math.round(s || 0); return Math.floor(s / 60) + ":" + ("0" + (s % 60)).slice(-2); }
  function gb(b) { return b >= 1e9 ? (b / 1e9).toFixed(1) + " GB" : Math.round(b / 1e6) + " MB"; }
  // HERESY 3574 (the audit of 28.12.2026, A-36: «первый набор» and «другой набор» both became «set», the second in the first one's place): a name in any
  // alphabet, as lab/name_rule.py's plain() takes it; "" when nothing of it is a letter or a digit, and then a name is asked for, never made up
  function plainName(s) {
    var out = "", n = 0, size = new TextEncoder();
    Array.from(String(s || "").normalize("NFC").replace(/[^\p{L}\p{N}\p{M}_.-]+/gu, "-").replace(/^[^\p{L}\p{N}]+/u, "")).forEach(function (c) {
      n += size.encode(c).length;
      if (out.length < 60 && n <= 180) out += c;
    });
    return out.replace(/[-.]+$/, "");
  }
  function nameOf(id, other) {                            // the field's name as it will be, written back into it; "" said
    var el = $(id), name = plainName(el.value || other || "");
    if (name && el.value && el.value !== name) el.value = name;
    if (!name) { toast(tr("Give it a name first: letters and digits of any alphabet, without spaces"), true); el.focus(); }
    return name;
  }
  function span(sec) { sec = Math.round(sec || 0); var h = Math.floor(sec / 3600), m = Math.floor(sec % 3600 / 60); return h ? h + " h " + ("0" + m).slice(-2) + " min" : m + " min"; }
  function ago(t) {
    if (!t) return "";
    var s = Date.now() / 1000 - t;
    return s < 90 ? "just now" : s < 3600 ? Math.round(s / 60) + " min ago" : s < 86400 ? Math.round(s / 3600) + " h ago" : Math.round(s / 86400) + " d ago";
  }
  // HERESY 1165: a tip glued from pieces is translated piece by piece here (the page's translator matches whole texts)
  function tr(s) { return window.RuachI18n ? window.RuachI18n.t(s) : s; }
  function when(t) { var d = new Date((t || 0) * 1000); return t ? d.toLocaleDateString(window.RuachI18n ? window.RuachI18n.locales() : undefined) + " " + d.toTimeString().slice(0, 5) : ""; }   // 1165, 1166
  function runs() { return (state.data && state.data.runs) || []; }
  function procs(g) { return window.HeresyProc ? window.HeresyProc.short(g) : "GPU" + (Array.isArray(g) ? g.join("+") : g); }   // HERESY 2733: GPU0, XPU0
  function runOf(name) { return runs().filter(function (r) { return r.name === name; })[0] || null; }
  function isLive(r) { return r && (r.status === "running" || r.status === "stopping" || r.status === "pausing"); }   // HERESY 1659: pausing too
  function stateOf(r) { return isLive(r) ? "running" : r.status; }
  function engineOf(r) { var e = ((r && r.options) || {}).engine; return e === "ruach" ? "ruach" : r && r.plugin ? String(e) : "ai-toolkit"; }   // HERESY 2321: a plugin's trainer by its id
  function epochs(r) { return r.tracks ? (r.steps || 0) / r.tracks : 0; }
  // HERESY 2875 (Viktor 19.11.2026, about 23:25, on the 4.6B run's «e2.1/4»): a run that goes on from an earlier phase's epoch (options.epoch0)
  // is said in that phase's own, absolute epochs, as he and the lead say them, with the run's own beside them; the planned epochs in tenths
  // (43,006 steps are 4.5 epochs, not «4»). A run without epoch0 reads as before
  function epTot(r) { return Math.round(epochs(r) * 10) / 10; }
  function ep0(r) { var e = parseFloat(((r && r.options) || {}).epoch0); return isFinite(e) && e > 0 ? e : 0; }
  function fx(v, d) { return String(+v.toFixed(d)); }
  function epAt(r, step, d) { var b = ep0(r), own = step / r.tracks; return b ? "e" + (b + own).toFixed(2) + " (" + tr("this run") + " " + own.toFixed(2) + ")" : "e" + own.toFixed(d == null ? 1 : d); }
  function epOf(r, step) {                                 // «e3.56 / 6 (this run 2.06 / 4.5)», or «e2.1/4.5» for a run of its own
    var b = ep0(r), own = step / r.tracks, tot = epTot(r);
    return b ? "e" + (b + own).toFixed(2) + " / " + (b + tot).toFixed(1) + " (" + tr("this run") + " " + own.toFixed(2) + " / " + tot.toFixed(1) + ")" : "e" + own.toFixed(1) + "/" + fx(tot, 1);   // as said: e3.58 / 6.0 (2.08 / 4.5)
  }
  // HERESY 2875: a plugin's run said by its own trainer (a plugin trainer's own name), never «AI-Toolkit»
  function engineName(r) { return engineOf(r) === "ruach" ? "Ruach" : r && r.plugin ? (r.engine_label || r.plugin) + (((r.options || {}).engine) ? " · " + r.options.engine : "") : "AI-Toolkit"; }
  // HERESY 2875: a run that logged each tower's rate (the 4.6B's lr_ar, lr_nar) draws both, each by its tower, in its tower's colours
  var TOWERS = [["lr_ar", "Music half · AR", "#4f86d0"], ["lr_nar", "Sound half · NAR", "#3fa35a"]];
  // HERESY 2875 (Viktor 19.11.2026, about 23:35: «Я хочу видеть правильные данные»): a plugin's run as it goes now, from its own facts (what learns, the
  // towers' rates, its epochs), before the note it was started with, which may be old (the 4.6B's of 17.11 said the AR frozen)
  function nowLine(r) {
    if (!r || !r.plugin || !r.facts || !r.facts.length) return "";
    var want = ["learns", "LR AR", "LR NAR", "epochs", "goes on"], got = r.facts.filter(function (f) { return want.indexOf(f[0]) >= 0; });
    return got.length ? '<p class="row-hint tr-now"><b>' + esc(tr("Now")) + ":</b> " + got.map(function (f) { return '<span translate="no">' + esc(f[0] + " " + f[1]) + "</span>"; }).join(" · ") + "</p>" : "";
  }
  // HERESY 2878 (20.11.2026, the live 4.6B: «9.2 s/step» against 13.35 by the clock, the fast NAR-only stretch of P1 in its average): a live run's
  // pace is the lab's mean over its last stretch, evals and saves in it; a run that ended keeps its whole-run average
  function spsOf(r, ser) { return +(r && r.sec_per_step) || +((ser || {}).sec_per_step) || 0; }
  function vramNow(ser) { var v = Object.keys((ser || {}).vram || {}).map(function (k) { return ser.vram[k].last; }).filter(function (x) { return x > 0; }); return v.length ? Math.max.apply(null, v) : 0; }
  function towers(ser) { return TOWERS.every(function (t) { var s = (ser || {})[t[0]]; return s && s.curve && s.curve.length > 1; }); }
  // HERESY 2209 (the audit of 06.11.2026: a resumed run that ended in its first minute read «step 0 / 107310, epoch 0.0», its saves half an epoch on): a run stands
  // at least at its last numbered save, the one its trainer goes on from (run.json written before 2.0.7 said 0 after such a resume)
  function stepOf(r) {
    var saved = (r.checkpoints || []).reduce(function (m, c) { return /_\d{6,}\.safetensors$/.test(c.file || "") && c.step > m ? c.step : m; }, 0);
    return Math.max(r.step || 0, saved) || loggedStep(r);   // HERESY 2347: nothing on disk says it: the trainer's own log does
  }
  // HERESY 2347 (the audit of 06.11.2026 §7 item 15, checked again 10.11 on a run of ours of before 2209): a run whose run.json said step 0 (written before 2209) and
  // whose saves were deleted since read «0.0 % · step 0 / 107310 · e0/2» though it trained to step 27174, half an epoch, as its own step log says:
  // the last step of its curves (or of a save deleted in the room) is where it stood when nothing else is left to say it
  function loggedStep(r) {
    var ser = r.series || {}, last = 0;
    ["loss", "flow", "ar_ce"].forEach(function (k) { (((ser[k] || {}).curve) || []).forEach(function (p) { if (p && p[0] > last) last = p[0]; }); });
    (r.gone || []).forEach(function (g) { if (g.step > last) last = g.step; });
    return last;
  }
  function tookOf(r, live) { return (r.took_before || 0) + Math.max(0, (r.ended || (live ? Date.now() / 1000 : r.started)) - r.started); }   // HERESY 2209: every sitting
  // HERESY 2347: a run of before 2209 kept only its last sitting's time (56 s for one run after hours of training): its logged steps at its measured speed
  // say about how long it trained, shown with ≈ and said so in the tile's tip; nothing is guessed for a run that recorded its sittings
  function tookEst(r, live) {
    var sps = (r.series || {}).sec_per_step, n = stepOf(r), had = tookOf(r, live);
    if (live || r.took_before || r.first_started || !sps || !n) return 0;
    var est = n * sps;
    return est > had * 1.5 && est - had > 600 ? est : 0;
  }

  // ------------------------------------------------------------------ loading
  // HERESY 2726 (the resource audit of 18.11.2026, R2: while a run trained the room took the whole list every 5.7 s, 751 KB and 0.76 s of the lab's
  // time each, about 100 MB an hour for one window left open; Viktor 17.11.2026: «каскадно прогоны подгружались в тренер: активный, пачками со свежего
  // до старого завершённые (в архиве), а затем только удалённые»): the room is read in a cascade, each part painted as it comes: the runs training now,
  // the folders and sets, the other runs three at a time newest first, the trash last. While a run trains the room asks only for the live runs every
  // 5 s; the rest once a minute, and at once when a run stops training
  var PAGE = 3;
  function byStart(a, b) { return (b.started || 0) - (a.started || 0); }
  function liveInto(list) {                          // the live runs as given, the others as last read; true when a run that trained is not among them
    var on = {}, was = runs();
    (list || []).forEach(function (r) { on[r.name] = 1; });
    state.data = state.data || {};
    state.data.runs = (list || []).concat(was.filter(function (r) { return !on[r.name] && !isLive(r); })).sort(byStart);
    return was.some(function (r) { return isLive(r) && !on[r.name]; });
  }
  function setsInto(d) { Object.keys(d || {}).forEach(function (k) { if (k !== "part" && k !== "runs") state.data[k] = d[k]; }); }
  function load() {
    // HERESY 2573 (the UIX audit, item 85): the first look says the runs are being read (the lab's list takes 3 to 4 s), never an empty room
    if (!state.data) {
      var lw = window.HeresyWait ? window.HeresyWait.panel(tr("Reading the runs…")) : '<p class="row-hint tr-empty">' + esc(tr("Reading the runs…")) + "</p>";   // HERESY 3105
      if ($("trRunList")) $("trRunList").innerHTML = lw;
      if ($("trRunPane") && state.pane === "run") { $("trRunPane").innerHTML = lw; var rp = $("trRunPane").closest(".tr-pane"); if (rp) rp.classList.add("is-on"); }
    }
    var seen = {};
    state.reading = true; state.fullAt = Date.now();
    return api("/train/datasets?part=live").then(function (d) {
      var first = !state.data;
      liveInto(d.runs);
      if (state.first) {                       // the first look: a training run comes to the front
        state.first = false;
        var live = runs().filter(isLive)[0];
        // HERESY 2656: the remembered run gives way to a training one unless it trains itself
        if (live && (!state.sel || !runOf(state.sel) || !isLive(runOf(state.sel)))) state.sel = live.name;
        if (!state.pane) state.pane = live ? "run" : "raw";
      }
      if (first) { paintLive(); if (state.pane === "run" && isLive(runOf(state.sel))) paintRun(); }   // 2726: the training run before the rest is read
      return api("/train/datasets?part=sets");
    }).then(function (d) {
      setsInto(d);
      paint();
      var next = function (start) {                  // 2726: the other runs, newest first, a page at a time, each page painted
        return api("/train/datasets?part=done&start=" + start + "&count=" + PAGE).then(function (p) {
          var fresh = {};
          (p.runs || []).forEach(function (r) { fresh[r.name] = seen[r.name] = 1; });
          if (!p.part) state.data.runs = (p.runs || []).slice().sort(byStart);   // a lab of before 2726: it gave every run at once
          else state.data.runs = runs().filter(function (r) { return !fresh[r.name]; }).concat(p.runs || []).sort(byStart);
          paintList();
          if (state.pane === "run" && fresh[state.sel]) paintRun();
          return p.part && start + PAGE < (p.total || 0) ? next(start + PAGE) : null;
        });
      };
      return next(0);
    }).then(function () {
      state.data.runs = runs().filter(function (r) { return isLive(r) || seen[r.name]; });   // a run deleted elsewhere leaves the list
      // HERESY 2208: a trash the lab could not list is said so, never «The trash is empty»
      return api("/train/trash").catch(function (e) { return { trash: [], error: e.message || String(e) }; });
    }).then(function (t) {
      state.reading = false;
      state.trash = t.trash || []; state.trashErr = t.error || "";
      if (state.sel && !runOf(state.sel)) state.sel = "";
      paint();
    }).catch(function (e) {
      state.reading = false;
      state.loadFailed = true;                         // HERESY 2339: the room is painted whole once the lab answers (a tick only refreshed its lists)
      $("trWarn").innerHTML = '<p class="tr-warn">The lab does not answer: ' + esc(e.message) + "</p>";
    }).then(schedule);
  }
  function reread() {                                // 2726: the whole room again in its parts, side by side, painted once all is in
    state.fullAt = Date.now();
    return Promise.all([api("/train/datasets?part=live"), api("/train/datasets?part=sets"), api("/train/datasets?part=done"),
                        api("/train/trash").catch(function (e) { return { trash: state.trash, error: e.message || String(e) }; })]).then(function (d) {
      var all = {}, list = (d[0].runs || []).concat(d[0].part ? d[2].runs || [] : []);   // a lab of before 2726 gives every run in each answer
      state.data = {};
      setsInto(d[1]);
      state.data.runs = list.filter(function (r) { if (all[r.name]) return false; all[r.name] = 1; return true; }).sort(byStart);
      state.trash = d[3].trash || []; state.trashErr = d[3].error || "";
    });
  }
  // while the room is open: every 5 s when something trains (2726: the live runs; the rest once a minute), else all every 30 s; nothing when another room is open.
  // HERESY 2721: by the page's mode: the room in front as said; the page seen but untouched (idle_ui) once a minute; hidden, or the Engine over the room
  // (unfocused_room), nothing; awake again or in front again, looked at once
  function schedule() {
    clearTimeout(state.timer);
    if (document.body.dataset.tab !== "train") return;
    var M = window.HeresyIdle ? window.HeresyIdle.mode("train") : "focused_room";
    state.timer = setTimeout(look, M === "idle_ui" && !document.hidden ? 60000 : runs().some(isLive) ? 5000 : 30000);
  }
  if (window.HeresyIdle) window.HeresyIdle.on(function (why, before) {
    if ((why === "awake" || (why === "room" && before === "engine")) && document.body.dataset.tab === "train" && state.data && !state.reading && !state.asking &&
        window.HeresyIdle.mode("train") === "focused_room") { clearTimeout(state.timer); look(); }
  });
  function look() {
    if (document.hidden || document.body.dataset.tab !== "train" || state.asking || (window.HeresyIdle && window.HeresyIdle.mode("train") === "unfocused_room")) return schedule();
    state.asking = true;
    var wasLive = runs().filter(isLive).map(function (r) { return r.name; });   // HERESY 1275: a run that ends while the room looks on
    var ask = !wasLive.length || Date.now() - (state.fullAt || 0) >= 60000 ? reread()
      : api("/train/datasets?part=live").then(function (d) { return d.part && liveInto(d.runs) ? reread() : d.part ? null : reread(); });
    ask.then(function () {
      wasLive.forEach(function (name) {
        var r = runOf(name);
        if (!r || isLive(r) || (r.status !== "done" && r.status !== "failed")) return;   // stopped by hand: nothing to say
        toast(r.status === "done" ? "Training " + name + " is done" : "Training " + name + " failed" + (r.error ? ": " + r.error : ""), r.status !== "done");
        if (window.RuachChime) window.RuachChime.ring(r.status === "done");
      });
      paintEngines(); paintLive(); paintList(); paintPills(); gate();
      if (state.pane === "run") paintRun();
      // HERESY 2339 (the neutral-value pass): the room read again after a refusal: painted whole (the sets and the trainer's warnings too), and the
      // line saying the numbers were old goes
      if (state.loadFailed || state.staleSince) { state.loadFailed = false; state.staleSince = 0; paint(); }
    }).catch(function () {                         // the next tick tries again; HERESY 2339: meanwhile the room says its numbers stopped
      if (state.staleSince || !$("trWarn")) return;
      state.staleSince = Date.now();
      $("trWarn").insertAdjacentHTML("afterbegin", '<p class="tr-warn tr-stale">' + esc(tr("The lab does not answer since {0}: what you see is from then").replace("{0}", new Date(state.staleSince).toTimeString().slice(0, 5))) + "</p>");
    }).then(function () { state.asking = false; schedule(); });
  }

  window.addEventListener("ruach-lang", function () { if (state.data) paint(); });   // HERESY 1165: its tips in the new language
  function paint() {
    paintEngines(); warn(); paintRaw(); paintSets(); paintLive(); paintList(); paintPills(); gate(); listenPanel();
    showPane(state.pane || "raw", true);
  }

  // ------------------------------------------------------------------ the steps in a row
  function showPane(p, quiet) {
    if (PANES.indexOf(p) < 0) p = "raw";
    if (p === "run" && !state.sel) { var any = runs()[0]; if (any) state.sel = any.name; }
    state.pane = p; keep("yue2.trPane", p);
    Array.prototype.forEach.call(document.querySelectorAll("#view-train .tr-pane"), function (el) { el.classList.toggle("is-on", el.dataset.pane === p); });
    paintPills();
    if (window.HeresyTrainDrop) window.HeresyTrainDrop.paint({ pane: p, folders: ((state.data || {}).raw || []).length, runs: runs().length, noRuns: !!(state.data || {}).no_runs });   // HERESY 3564
    if (p === "run") paintRun();
    if (p === "stereo") sgPaint();                    // HERESY 2340
    if (!quiet) { var el = document.querySelector('#view-train .tr-pane[data-pane="' + p + '"]'); if (el) el.scrollIntoView({ block: "nearest", behavior: "smooth" }); }
  }
  // HERESY 1101: what a rank costs, measured on YuE2's shapes (224 matrices, 2048 wide; 1.41 B weights a half);
  // said whenever the pills are, so a kind's preset is said too, not only a typed rank
  function rankSay() {
    // HERESY 1300 (Viktor 10.10.2026: «В тренере смотри на RANK - подсказка под полем инлайн»): the tip's first line, not a line under it
    var r = parseFloat($("tr_rank").value) || 0, el = $("tr_rank");
    if (r) el.dataset.tipHead = (r * 1.04 / 16).toFixed(r < 32 ? 1 : 0) + " % of what it adapts · " + Math.round(r * 1.835) + " MB a half" + (r > 64 ? " · for large many-voice sets" : "");
    else delete el.dataset.tipHead;
  }
  // HERESY 1410: the epochs asked, the steps worked out from the set picked (batch 1: a step a track)
  function setTracks() { var d = state.data || {}; return ((d.prepared || []).filter(function (p) { return p.name === state.set; })[0] || {}).tracks || 0; }
  function stepsSay() {
    var el = $("trStepsSay"), n = setTracks(), ep = Math.max(1, parseInt($("tr_epochs").value, 10) || 0);
    if (el) el.textContent = n ? "= " + tr(ep * n + " steps") : "";
  }
  // HERESY 2960 (Viktor 23.11.2026, about 13:50, through the lead: with the live run chosen, steps 1–3 said a set and knobs of a voice run of a month
  // before, the wizard's set kept in the settings): a run chosen in the column, steps 1–3 are that run's: what its set was made from, its set, what
  // it was given; each pane its page, read only. The wizard is a new run's, begun fresh or from the run chosen, and shows only then
  function setRec(name) { return ((state.data || {}).prepared || []).filter(function (p) { return p.name === name; })[0] || null; }
  function num(n) { return Number(n).toLocaleString(window.RuachI18n ? window.RuachI18n.locales() : undefined); }
  function factOf(r, k) { var f = (r.facts || []).filter(function (x) { return x[0] === k; })[0]; return f ? String(f[1]) : ""; }
  function runEpochs(r) { var e = factOf(r, "epochs").split(" · ")[0]; return e !== "" && isFinite(+e) ? +e : +(r.options || {}).epochs || epTot(r); }
  function runKind(r) { return KINDS[r.kind] ? tr(KINDS[r.kind].label.toLowerCase()) : r.kind || ""; }
  function runRank(r) { var o = r.options || {}; return o.rank ? tr("rank " + (o.rank_ar || Math.max(4, Math.floor(o.rank / 2))) + " · " + (o.rank_nar || o.rank)) : ""; }
  function runSaid(r) {
    var o = r.options || {}, set = setRec(r.dataset), n = set ? set.tracks : r.plugin ? 0 : r.tracks, ep = runEpochs(r);
    var parts = r.plugin ? [r.kind || "", factOf(r, "learns"), factOf(r, "LR AR") ? "LR AR " + factOf(r, "LR AR") : o.lr ? "lr " + o.lr : "", factOf(r, "LR NAR") ? "LR NAR " + factOf(r, "LR NAR") : ""]
      : [runKind(r), runRank(r), o.lr ? "lr " + o.lr : ""];
    parts.push(ep ? tr(fx(ep, 2) + " epochs") : "", engineName(r));
    return { raw: set ? set.from || set.name : tr("not recorded"), set: r.dataset + (n ? " · " + tr(num(n) + " tracks") : ""), train: parts.filter(Boolean).join(" · ") };
  }
  var RUNOF_SAY = { raw: "The material this run's set was made from, as the set remembers it.", set: "The set this run trains on.",
    train: "What this run was given: its kind, its trainer and its knobs." };
  function runOfHtml(r, p) {
    var o = r.options || {}, set = setRec(r.dataset), raw = set ? rawOf(set.from) : null, ep = runEpochs(r);
    var row = function (k, v, keep) { return v === "" || v == null ? "" : "<span><em>" + esc(k) + "</em> " + (keep ? '<span translate="no">' + esc(v) + "</span>" : esc(v)) + "</span>"; };
    var setRow = "<span><em>set</em> <span translate=\"no\">" + esc(r.dataset) + "</span>" + (set ? " · <span>" + esc(tr(num(set.tracks) + " tracks")) + "</span>" : "") + "</span>";
    var gone = set ? "" : "<span>" + esc(tr("The set {0} is no longer among the prepared sets.").replace("{0}", r.dataset)) + "</span>";
    var grid = p === "raw" ? setRow + (set ? (raw ? "<span><em>folder</em> <span translate=\"no\">datasets/raw/" + esc(set.from) + "</span> · <span>" + esc(tr(num(raw.tracks) + " tracks")) + "</span></span>"
        : row("made from", set.from, true)) + row("made on", set.made) + row("length", set.seconds ? span(set.seconds) : "") : gone)
      : p === "set" ? setRow + (set ? row("made on", set.made) + row("length", set.seconds ? span(set.seconds) : "") + row("sheets by", set.sheets_by, true) : gone) +
        (r.plugin ? row("in the run", factOf(r, "set"), true) : (r.tracks && (!set || r.tracks !== set.tracks) ? row("in the run", tr(num(r.tracks) + " tracks")) : "") +
          (r.val && (r.val.held_out || []).length ? row("held out", tr(num(r.val.held_out.length) + " tracks")) : ""))
      : row("kind", runKind(r)) + row("trainer", engineName(r)) + (r.plugin ? "" : row("rank", runRank(r).replace(/^\S+ /, "")) + row("epochs", ep ? fx(ep, 2) : "")) + givenGrid(r);
    var like = r.plugin ? !!extOf(o.engine) : engineOf(r) === "ruach";   // a template only for a trainer this Studio has
    return '<div class="tr-runof-head"><span class="tag tr-ro">read only</span><b translate="no">' + esc(r.name) + '</b><span class="tag tr-st is-' + esc(r.status) + '">' + esc(r.status) + "</span>" +
      '<span class="spacer"></span><button type="button" class="btn ghost small" data-go="run">Telemetry ›</button>' +
      (like ? '<button type="button" class="btn ghost small" data-newrun="like" data-tip="' + esc(tr("The form for a new run with this run's set, kind and knobs; its name is yours to give")) + '">New run from this one</button>' : "") +
      '<button type="button" class="btn small primary" data-newrun="fresh" data-tip="' + esc(tr("The form for a new run, fresh: nothing an earlier form left")) + '">New run</button></div>' +
      '<p class="row-hint"><span>' + esc(RUNOF_SAY[p]) + "</span> <span>" + esc("The form for another run opens with “New run”.") + "</span></p>" +
      '<div class="tr-fgrid">' + grid + "</div>";
  }
  var runOfSig = {};
  function paintRunOf(shown, r) {
    ["raw", "set", "train"].forEach(function (p) {
      var pane = document.querySelector('#view-train .tr-pane[data-pane="' + p + '"]'), box = pane && pane.querySelector(".tr-runof");
      if (!box) return;
      var html = shown ? runOfHtml(shown, p) : r ? '<div class="tr-newbar"><span>' + esc(tr("The form for a new run: {0} stays as it is.").replace("{0}", r.name)) + "</span>" +
        '<button type="button" class="btn ghost small" data-runof-back>Back to the run</button></div>' : "";
      pane.classList.toggle("is-runof", !!shown);
      if (runOfSig[p] !== html) { runOfSig[p] = html; box.innerHTML = html; }
    });
  }
  // a new run's form: fresh (none of what an earlier form left: its folder, its tracks, its set, its knobs), or from the run chosen as a template (its
  // set, its kind, its knobs; for a plugin's run its trainer and its knobs); its name is left to be given (the same name would go on with that run)
  function newRun(like) {
    state.newRun = true;
    state.raw = null; state.rows = []; state.voiceMode = null; state.voiceSex = ""; state.transcriberFor = "";
    state.set = ""; keep("yue2.trSet", null);
    Array.prototype.forEach.call(document.querySelectorAll('#view-train .tr-pane[data-pane="set"] input, #trKnobs input, #trKnobs select'), function (el) {
      if (el.type === "checkbox" || el.type === "radio") el.checked = el.defaultChecked;
      else if (el.tagName === "SELECT") { var d0 = Array.prototype.filter.call(el.options, function (op) { return op.defaultSelected; })[0] || el.options[0]; if (d0) el.value = d0.value; }
      else el.value = el.defaultValue;
    });
    var rb = recall("yue2.trBaseRemember"), bsl = $("tr_base");   // HERESY 3281: a remembered base, else the first, the 4.6B
    if (bsl && rb && Array.prototype.some.call(bsl.options, function (op) { return op.value === rb; })) bsl.value = rb;
    var cards = recall("yue2.trCards"), c = $("tr_cards");   // the cards this browser gives a run: a habit, not a leftover
    if (c && cards && Array.prototype.some.call(c.options, function (op) { return op.value === cards; })) c.value = cards;
    var o = (like && like.options) || {}, ext = like && like.plugin ? extOf(o.engine) : null, sel = $("tr_engine");
    var has = function (el, v) { return el && v != null && Array.prototype.some.call(el.options, function (op) { return op.value === String(v); }); };
    if (ext && has(sel, o.engine)) sel.value = o.engine;
    sel.dispatchEvent(new Event("change"));
    if (like && setRec(like.dataset)) { state.set = like.dataset; keep("yue2.trSet", state.set); }
    if (ext) {
      Array.prototype.forEach.call(document.querySelectorAll("#trExtKnobs [data-ext]"), function (el) {
        var v = o[el.dataset.ext];
        if (v == null) return;
        if (el.type === "checkbox") el.checked = !!v; else if (el.tagName !== "SELECT" || has(el, v)) el.value = v;
      });
    } else {
      setKind(like && KINDS[like.kind] ? like.kind : "style");
      ["tr_lr_curve_ar", "tr_lr_curve_nar"].forEach(function (id) { if ($(id)) $(id).value = ""; });   // G9-2: a new run starts with none
      if (like) {
        var put = function (id, v) { var el = $(id); if (el && v != null && v !== "") el.value = v; };
        ["save_epochs", "rank", "lr", "ar_loss_weight", "ar_kl_weight", "ar_lr_multiplier", "lr_tail_epochs", "ar_cap_tokens"].forEach(function (k) { put("tr_" + k, o[k]); });
        if (o.lr_tail_floor != null) put("tr_lr_tail_floor", Math.round(o.lr_tail_floor * 100));
        var lc = o.lr_curve && typeof o.lr_curve === "object" ? o.lr_curve : {};   // G9-2: a run's curve again, or none (an old run had none)
        if ($("tr_lr_curve_ar")) $("tr_lr_curve_ar").value = lrCurveText(lc.ar);
        if ($("tr_lr_curve_nar")) $("tr_lr_curve_nar").value = lrCurveText(lc.nar);
        ["cot", "quant", "transcriber", "base", "cards"].forEach(function (k) { if (has($("tr_" + k), o[k])) $("tr_" + k).value = String(o[k]); });
        if ($("tr_base") && !has($("tr_base"), o.base) && has($("tr_base"), B3)) $("tr_base").value = B3;   // HERESY 3281: no base in its options (or a merge's file): the 3B's line
        paintQuant();
        [["tr_sep", o.do_separation], ["tr_vram_meter", o.vram_meter], ["tr_long_off_card0", o.long_off_card0], ["tr_plateau", +o.val_fraction > 0], ["tr_preview_saves", o.preview_saves]].forEach(function (b) { if ($(b[0])) $(b[0]).checked = !!b[1]; });   // G9-4
        if (like.tracks && (o.steps || like.steps)) put("tr_epochs", Math.max(1, Math.round((o.steps || like.steps) / like.tracks)));
        engineKnobs();
      }
    }
    paintRaw(); paintVoice(); paintTracks(); paintSets(); warn(); gate(); paintPills();
  }

  function paintPills() {
    rankSay();
    stepsSay();
    var d = state.data || {}, r = runOf(state.sel), included = state.rows.filter(function (x) { return x.include; }).length;
    var set = (d.prepared || []).filter(function (p) { return p.name === state.set; })[0];
    // HERESY 1166: the names as typed, the words translated piece by piece
    $("trSayRaw").textContent = state.raw ? state.raw + (state.rows.length ? " · " + tr(included + " of " + state.rows.length) : "") : tr("a folder of datasets/raw/");
    $("trSaySet").textContent = set ? set.name + " · " + tr(set.tracks + " tracks") : tr("a caption for every track");
    var extSay = extOf($("tr_engine").value);
    $("trSayTrain").textContent = extSay ? extSay.label : tr(KINDS[state.kind].label.toLowerCase()) + " · " + tr("rank " + (parseInt($("tr_rank").value, 10) ? Math.max(4, Math.floor(parseInt($("tr_rank").value, 10) / 2)) + " · " + $("tr_rank").value : "?"))   /* HERESY 1668: music · sound, 1:2 */ + " · " + $("tr_quant").value +
      ($("tr_engine").value === "ruach" ? "" : " · AI-Toolkit");
    // HERESY 2876 (Viktor 19.11.2026, about 23:35: steps 2 and 3 showed the form's set and knobs under the 4.6B run, as if they were its own): with a run
    // open, steps 1–3 say they are the form for a new run; the run's own set, trainer and model are in its Telemetry
    if (r) ["trSayRaw", "trSaySet", "trSayTrain"].forEach(function (id) { $(id).textContent = tr("new run") + ": " + $(id).textContent; });
    // HERESY 2960: a run chosen and no new run begun: steps 1–3 are that run's, each its whole line in its tip (the step cuts it short)
    var shown = r && !state.newRun ? r : null, said = shown ? runSaid(shown) : null;
    [["trSayRaw", "raw"], ["trSaySet", "set"], ["trSayTrain", "train"]].forEach(function (p) {
      if (said) { $(p[0]).textContent = said[p[1]]; $(p[0]).setAttribute("data-tip", said[p[1]]); } else $(p[0]).removeAttribute("data-tip");
    });
    $("trSayRun").textContent = r ? r.name + (isLive(r) && r.steps ? " · " + Math.floor(100 * stepOf(r) / r.steps) + " %" : " · " + tr(r.status)) : tr("a run: its curves and epochs");
    var done = { raw: !!state.raw, set: !!set, train: runs().some(function (x) { return x.dataset === state.set; }), run: !!(r && r.status === "done") };
    if (shown) done.raw = done.set = done.train = true;   // HERESY 2960: the run's own steps, all taken
    paintRunOf(shown, r);
    Array.prototype.forEach.call(document.querySelectorAll("#trPills .ps-step"), function (b) {
      b.classList.toggle("is-active", b.dataset.pane === state.pane);
      b.classList.toggle("is-done", !!done[b.dataset.pane]);
      b.setAttribute("aria-selected", b.dataset.pane === state.pane ? "true" : "false");
    });
  }

  // HERESY 1086: what the chosen trainer lacks, said by name; the Studio's own needs no AI-Toolkit
  function warn() {
    var d = state.data || {}, own = d.own || {}, q = $("tr_quant").value, html = "";
    if (d.no_runs) {                                     // HERESY 2932: no systemd here (Windows, macOS): no weights to fetch, no run to start
      $("trWarn").innerHTML = '<p class="tr-warn">' + esc(tr("Training runs on Linux for now: the Trainer starts each run as a systemd unit, and this machine (Windows, macOS) has none.")) + "</p>";
      return;
    }
    if (extOf($("tr_engine").value)) { $("trWarn").innerHTML = ""; return; }   // HERESY 2321: a plugin's trainer, not the Studio's
    var lack = [];                                       // HERESY 1422: the Studio's own trainer, the only one
    var on46 = ($("tr_base") ? $("tr_base").value : "") === B46;   // HERESY 3281: the 4.6B's own trainer file, not the 3B's, when it is the base
    if (on46 && !baseHere(B46)) html += '<p class="tr-warn"><span class="pack-say">' + esc(tr(LACK46)) + "</span> " + (window.HeresyWeights ? window.HeresyWeights.packButton("trainer", "ftw-bf16") : "") + "</p>";
    if (!on46 && !own[q]) lack.push("Comfy-Org's YuE2 " + q + " weights");
    if (!own.mert) lack.push("MERT-v2-FullSong");
    if (!own.head) lack.push("the realaudio tokenizer head");
    // HERESY 1672: each name in the page's language before the join (the pattern's «{0}» is the whole list, which no key knows)
    // HERESY 2962 (2955's class: no command line for a missing model): said in words, with the button that opens Engine → Models at the trainer's
    // base, its variant the weights asked; MERT-v2-FullSong and the tokenizer head come with it
    if (lack.length) html += '<p class="tr-warn"><span class="pack-say">' + esc(tr("The Studio’s trainer is missing {0}: they come with its base in Engine → Models.").replace("{0}", lack.map(tr).join(", "))) +
      "</span> " + (window.HeresyWeights ? window.HeresyWeights.packButton("trainer", on46 ? "ftw-bf16" : q) : "") + "</p>";
    $("trWarn").innerHTML = html;
  }

  // ------------------------------------------------------------------ on top: what trains now
  function paintLive() {
    var live = runs().filter(isLive), el = $("trLive");
    el.hidden = !live.length;
    el.innerHTML = live.map(function (r) {
      var pct = r.steps ? 100 * stepOf(r) / r.steps : 0, ser = r.series || {};
      var loss = ser.flow ? ser.flow.last : r.loss, ar = ser.ar_ce ? ser.ar_ce.last : r.ar_ce;
      return '<button type="button" class="tr-liverow' + (r.name === state.sel && state.pane === "run" ? " is-on" : "") + '" data-open="' + esc(r.name) + '" data-tip="Its telemetry">' +
        '<span class="tr-lname"><i class="tr-pulse"></i><b translate="no">' + esc(r.name) + "</b><em>" + esc(r.kind || "") + " · " + esc(engineName(r)) + " · GPU" + esc(r.gpus && r.gpus.length > 1 ? r.gpus.join("+") : r.gpu) + "</em></span>" +
        '<span class="tr-lnums mono">' + pct.toFixed(0) + " % · " + stepOf(r) + "/" + (r.steps || "?") +
          (r.tracks ? " · " + epOf(r, stepOf(r)) : "") +   // HERESY 2875
          (r.eta_s != null ? " · " + tr("{0} left").replace("{0}", tr(span(r.eta_s))) : "") + (spsOf(r, ser) ? " · " + spsOf(r, ser) + " s/step" : "") +
          (loss != null ? " · flow " + Number(loss).toFixed(3) : "") + (ar != null ? " · ar_ce " + Number(ar).toFixed(2) : "") + "</span>" +
        (function (m) { return '<span class="tr-lprog"><span class="tr-lbar"><i style="width:' + pct.toFixed(1) + '%"></i>' + m.over + "</span>" + m.under + "</span>"; })(liveMarks(r, ser)) +   // HERESY 1819
        "</button>";
    }).join("");
  }
  // HERESY 1819 (Viktor 28.10.2026: «…прогресс с пометками… ожидаемые/готовые сохранения чекпоинтов, и дубляж зелёных»): the saves along the progress:
  // on disk (amber in loras/), to come (hollow, each with when it is due at this speed), deleted (a red ring), worth hearing first green, on the bar too
  function liveMarks(r, ser) {
    var total = r.steps || 0, now = stepOf(r), every = +((r.options || {}).save_every) || 0, per = r.tracks || 0;
    if (!total) return { under: "", over: "" };
    var cand = candidates(r), marks = [], at = function (s) { return Math.min(100, 100 * s / total).toFixed(2) + "%"; };
    var sps = spsOf(r, ser) || (r.eta_s && total > now ? r.eta_s / (total - now) : 0);   // HERESY 2878
    var said = function (s, e) { return e != null ? "e" + epochSaid(e) : per ? "e" + epochSaid(s / per) : tr("step " + s); };
    (r.checkpoints || []).forEach(function (k) {
      if (!k.step) return;
      marks.push({ s: k.step, c: "is-done" + (k.lora ? " is-in" : "") + (cand[k.file] ? " is-cand" : ""),
        t: [said(k.step, k.epoch), tr("step " + k.step), tr("saved") + " " + when(k.saved), k.lora ? tr("in loras/") : "", cand[k.file] ? tr("worth hearing first: " + cand[k.file]) : ""] });
    });
    (r.gone || []).forEach(function (g) { marks.push({ s: g.step, c: "is-gone", t: [said(g.step, g.epoch), tr("step " + g.step), tr("deleted from disk")] }); });
    if (every > 0 && total / every <= 400) {
      var due = []; for (var s = every; s <= total; s += every) due.push(s);
      if (due[due.length - 1] !== total) due.push(total);           // the run's end saves too
      due.forEach(function (s) {
        if (s <= now || marks.some(function (m) { return Math.abs(m.s - s) < every / 2; })) return;
        marks.push({ s: s, c: "is-next", t: [said(s), tr("step " + s), sps ? tr("due in {0}").replace("{0}", tr(span((s - now) * sps))) : tr("to come")] });
      });
    }
    marks.sort(function (a, b) { return (a.c.indexOf("is-cand") >= 0) - (b.c.indexOf("is-cand") >= 0) || a.s - b.s; });   // the green ones drawn last, on top
    return {
      under: '<span class="tr-lmarks">' + marks.map(function (m) { return '<i class="' + m.c + '" style="left:' + at(m.s) + '" data-tip="' + esc(m.t.filter(Boolean).join(" · ")) + '"></i>'; }).join("") + "</span>",
      over: marks.filter(function (m) { return m.c.indexOf("is-cand") >= 0; }).map(function (m) { return '<b style="left:' + at(m.s) + '"></b>'; }).join("")
    };
  }

  // ------------------------------------------------------------------ the column of runs
  function inFilter(r) {
    if (state.st && stateOf(r) !== state.st) return false;   // HERESY 1659
    if (state.filter === "active") return isLive(r);
    if (state.filter === "archived") return !!r.archived;
    return !r.archived;                                     // All: everything not archived
  }
  function spark(r) {
    var c = ((r.series || {}).flow || (r.series || {}).loss || {}).curve;
    if (!c || c.length < 3) return "";
    var W = 100, H = 18, lo = Infinity, hi = -Infinity, last = c[c.length - 1][0] || 1;
    c.forEach(function (p) { lo = Math.min(lo, p[1]); hi = Math.max(hi, p[1]); });
    if (hi === lo) hi = lo + 1;
    var sm = ema(c, 0.15);
    return '<svg class="tr-spark" viewBox="0 0 ' + W + " " + H + '" preserveAspectRatio="none"><path d="' + sm.map(function (p, i) {
      return (i ? "L" : "M") + (W * p[0] / last).toFixed(1) + " " + (H - 2 - (H - 4) * (p[1] - lo) / (hi - lo)).toFixed(1);
    }).join(" ") + '" /></svg>';
  }
  function paintList() {
    var q = state.search.trim().toLowerCase(), html;
    Array.prototype.forEach.call(document.querySelectorAll("#trFilters [data-filter]"), function (b) { b.setAttribute("aria-pressed", b.dataset.filter === state.filter ? "true" : "false"); });
    Array.prototype.forEach.call(document.querySelectorAll("#trStates [data-state]"), function (b) {   // HERESY 1659: each state with its count
      var n = runs().filter(function (r) { return stateOf(r) === b.dataset.state; }).length;
      b.setAttribute("aria-pressed", b.dataset.state === state.st ? "true" : "false");
      b.dataset.n = n; b.classList.toggle("is-none", !n);
    });
    if (state.filter === "trash") {
      var t = state.trash.filter(function (x) { return !q || (x.name + " " + (x.dataset || "") + " " + (x.kind || "")).toLowerCase().indexOf(q) >= 0; });
      html = t.length ? t.map(function (x) {
        return '<article class="tr-rcard is-trash"><div class="tr-rtitle" translate="no">' + esc(x.name) + '</div><div class="tr-rsub">' + rsub([x.kind, x.dataset]) +
          "</div>" + '<div class="take-foot"><span>' + gb(x.bytes) + "</span><span>deleted " + esc(ago(x.trashed)) + "</span>" + (x.loras.length ? "<span>" + x.loras.length + " adapters with it</span>" : "") + "</div>" +
          '<div class="tr-racts"><button type="button" class="btn ghost small" data-restore="' + esc(x.id) + '">Restore</button>' +
          '<button type="button" class="btn ghost small danger" data-purge="' + esc(x.id) + '" data-size="' + x.bytes + '" data-name="' + esc(x.name) + '">Delete for good</button></div></article>';
      }).join("") : '<p class="row-hint tr-empty">' + (state.trashErr ? esc(tr("The trash could not be read: {0}").replace("{0}", state.trashErr)) : "The trash is empty.") + "</p>";
    } else {
      var list = runs().filter(inFilter).filter(function (r) { return !q || (r.name + " " + (r.dataset || "") + " " + (r.kind || "") + " " + (r.note || "")).toLowerCase().indexOf(q) >= 0; });
      html = list.length ? list.map(card).join("") : state.reading && window.HeresyWait ? window.HeresyWait.panel(tr("Reading the runs…"))   // HERESY 3105
        : '<p class="row-hint tr-empty">' + (state.reading ? esc(tr("Reading the runs…")) : state.filter === "active" ? "Nothing trains now." : state.filter === "archived" ? "Nothing archived." : "No runs yet: steps 1 to 3.") + "</p>";
    }
    $("trRunList").innerHTML = html;
    var n = state.data && !state.reading ? runs().filter(function (r) { return !r.archived; }).length : "\u2026";   // HERESY 2034: not 0 before the runs are known (2726: all of them)
    $("trRunCount").textContent = n;
    $("trUnfoldCount").textContent = n;
    $("trLayout").classList.toggle("is-folded", state.folded);
  }
  // HERESY 1166: a run's kind, its set (a name, kept) and its tracks, each its own text
  function rsub(p) {
    return p.map(function (x, i) { return x ? "<span" + (i === 1 ? ' translate="no"' : "") + ">" + esc(x) + "</span>" : ""; }).filter(Boolean).join(" · ");
  }
  function card(r) {
    var pct = r.steps ? 100 * stepOf(r) / r.steps : 0, live = isLive(r);
    var ep = r.tracks ? (ep0(r) ? epOf(r, stepOf(r)) : "e" + epochSaid(Math.floor(10 * stepOf(r) / r.tracks) / 10) + "/" + fx(epTot(r), 1)) : stepOf(r) + "/" + (r.steps || "?");   // HERESY 1736: its tenths; 2875
    return '<article class="tr-rcard' + (live ? " is-running" : "") + (r.name === state.sel ? " is-selected" : "") + (r.archived ? " is-archived" : "") + '" data-open="' + esc(r.name) + '" tabindex="0">' +
      '<div class="tr-rtitle" translate="no">' + esc(r.name) + "</div>" +
      '<div class="tr-rsub">' + rsub([r.kind, r.dataset, r.tracks ? r.tracks + " tracks" : ""]) + "</div>" +
      spark(r) +
      (live || (r.status !== "done" && pct > 0) ? '<div class="tr-rbar"><i style="width:' + pct.toFixed(1) + '%"></i></div>' : "") +
      '<div class="take-foot"><span class="tag tr-st is-' + esc(r.status) + '">' + esc(r.status) + "</span>" +
        '<span class="tag">' + (engineOf(r) === "ruach" ? "Ruach" : r.plugin ? esc(r.engine_label || r.plugin) : "AITK") + "</span>" +
        "<span>" + ep + "</span>" + (r.loras && r.loras.length ? '<span data-tip="In loras/, ready in the Musician">' + r.loras.length + " in loras/</span>" : "") +
        "<span>" + esc(ago(r.started)) + "</span>" + (r.protected ? '<span class="tag tr-lock" data-tip="' + esc(tr(LOCK_TIP)) + '">🔒</span>' : "") + "</div>" +   // HERESY 1817
      '<button type="button" class="tr-rmenu" data-menu="' + esc(r.name) + '" aria-label="Run actions" data-tip="Run actions">' + ZI("ellipsis", "\u22ef") + "</button></article>";   // HERESY 2572
  }
  function menu(btn) {
    closeMenu();
    var r = runOf(btn.dataset.menu);
    if (!r) return;
    var pop = document.createElement("div"), box = btn.getBoundingClientRect();
    pop.className = "menu-pop tr-menu";
    pop.setAttribute("role", "menu");
    // over the page, not inside the column (its edge would cut the last items off)
    pop.style.position = "fixed"; pop.style.right = "auto"; pop.style.top = Math.round(box.bottom + 4) + "px";
    pop.style.left = Math.max(8, Math.round(box.right - 190)) + "px";
    pop.innerHTML = '<button type="button" role="menuitem" data-act="open">Telemetry</button>' +
      '<button type="button" role="menuitem" data-act="log">The log</button>' +   // HERESY 1167: at the page's foot
      (canGoOn(r) ? '<button type="button" role="menuitem" data-act="goon">Go on to more epochs…</button>' : "") +   // HERESY 1300
      '<button type="button" role="menuitem" data-act="' + (r.archived ? "unarchive" : "archive") + '">' + (r.archived ? "Out of the archive" : "Archive") + "</button>" +
      (r.status === "running" ? '<button type="button" role="menuitem" data-act="pause">' + esc(tr("Pause")) + "</button>" : "") +   // HERESY 1659
      (r.status === "paused" ? '<button type="button" role="menuitem" data-act="resume">' + esc(tr("Resume")) + "</button>" : "") +
      '<button type="button" role="menuitem" data-act="' + (r.protected ? "unprotect" : "protect") + '">' + (r.protected ? "Unprotect…" : "Protect") + "</button>" +   // HERESY 1817
      (isLive(r) ? '<button type="button" role="menuitem" class="danger" data-act="stop">Stop…</button>'
                 : r.protected ? "" : '<button type="button" role="menuitem" class="danger" data-act="delete">Delete…</button>');
    document.body.appendChild(pop);
    RuachEsc.on(pop, closeMenu);
    pop.dataset.run = r.name;
    pop.addEventListener("click", function (e) { var b = e.target.closest("[data-act]"); if (b) { closeMenu(); act(r.name, b.dataset.act); } });
    var under = window.innerHeight - pop.getBoundingClientRect().bottom;
    if (under < 8) pop.style.top = Math.round(box.top - pop.offsetHeight - 4) + "px";
    setTimeout(function () { document.addEventListener("click", closeMenu, { once: true }); }, 0);
  }
  function closeMenu() { Array.prototype.forEach.call(document.querySelectorAll(".tr-menu"), function (m) { m.remove(); }); }
  // HERESY 1167 (Viktor: «The log открывает новую вкладку. Вынеси это вниз в подвальный фрейм»): the run's log in a panel at
  // the page's foot, its tail following a live run (every 3 s, only while it is open); ✕ or Esc closes it
  var logDock = null;
  function showLog(name) {
    if (!logDock) {
      logDock = document.createElement("section");
      logDock.className = "tr-logdock";
      logDock.innerHTML = '<div class="tr-logdock-head"><b>The log</b> <span class="mono dim tr-logdock-name" translate="no"></span>' +
        '<span class="spacer"></span><a class="btn ghost small tr-logdock-dl" download>Download</a>' +
        '<button type="button" class="btn ghost small tr-logdock-x" aria-label="Close" data-tip="Close (Esc)">✕</button></div>' +
        '<pre class="mono tr-logdock-body"></pre>';
      document.body.appendChild(logDock);
      logDock.querySelector(".tr-logdock-x").addEventListener("click", hideLog);
      RuachEsc.on(logDock, hideLog);
      // HERESY 1298: placed again when the window or the server log's dock changes (folded, unfolded, full height, the other side)
      window.addEventListener("resize", placeLog);
      var dock = document.getElementById("logDock");
      if (dock && window.ResizeObserver) new ResizeObserver(placeLog).observe(dock);
      if (dock && window.MutationObserver) new MutationObserver(placeLog).observe(dock, { attributes: true, attributeFilter: ["class", "style"] });
    }
    logDock.hidden = false;
    placeLog();
    if (logDock.dataset.run !== name) {   // (the integration's suite, 2208) another run's lines never stand under this one's name: its failed read says why
      var was = logDock.querySelector(".tr-logdock-body"); was.textContent = ""; delete was.dataset.failed;
    }
    logDock.dataset.run = name;
    logDock.querySelector(".tr-logdock-name").textContent = name;
    logDock.querySelector(".tr-logdock-dl").href = "/lab/train/log?name=" + encodeURIComponent(name);
    logDock.querySelector(".tr-logdock-dl").setAttribute("download", name + ".log");
    pullLog();
  }
  function hideLog() { if (logDock) { logDock.hidden = true; clearTimeout(logDock.timer); } }
  // HERESY 1298 (Viktor 10.10.2026: «The LOG перекрывает серверный фрейм. Сделай утяжку»): the panel is as wide as its lines
  // (app.css: max-content) and no wider than the room beside the server log's dock, on the side the dock leaves free; with
  // less than 360 px there (a narrow window) it takes the width as before
  function placeLog() {
    if (!logDock || logDock.hidden) return;
    // HERESY 2271: the page is a block of 2560 px at most, centred; px is its gutter on each side
    var dock = document.getElementById("logDock"), vw = document.documentElement.clientWidth, px = Math.max(0, (vw - 2560) / 2), room = vw - 2 * px - 32, right = false;
    if (dock && getComputedStyle(dock).display !== "none") {
      var r = dock.getBoundingClientRect();
      if (r.width) {
        var dockLeft = r.left + r.width / 2 < vw / 2, beside = dockLeft ? vw - px - 16 - (r.right + 12) : r.left - px - 12 - 16;
        if (beside >= 360) { room = Math.floor(beside); right = dockLeft; }
      }
    }
    logDock.style.setProperty("--tr-log-room", room + "px");
    logDock.classList.toggle("is-right", right);
  }
  function pullLog() {
    if (!logDock || logDock.hidden) return;
    var name = logDock.dataset.run, body = logDock.querySelector(".tr-logdock-body");
    clearTimeout(logDock.timer);
    // HERESY 2208 (the audit of 06.11.2026, item 16): the last 400 lines, cut by the lab (the whole train.log was 5.6 MB every 3 s); a log the lab could
    // not give is said with its HTTP code, never «(the log is empty)»
    fetch("/lab/train/log?tail=400&name=" + encodeURIComponent(name)).then(function (r) {
      return r.text().then(function (text) { if (!r.ok) throw new Error(tr("the log could not be read: HTTP {0}").replace("{0}", r.status)); return text; });
    }).then(function (text) {
      if (!logDock || logDock.dataset.run !== name) return;
      var lines = text.split(/\r?\n|\r/).filter(function (l) { return l.trim(); }), atEnd = body.scrollTop + body.clientHeight >= body.scrollHeight - 8;
      body.textContent = lines.slice(-400).join("\n") || "(the log is empty)"; delete body.dataset.failed;
      if (atEnd) body.scrollTop = body.scrollHeight;
      var r = runs().filter(function (x) { return x.name === name; })[0];
      if (r && isLive(r)) logDock.timer = setTimeout(pullLog, 3000);
    }).catch(function (e) {
      if (!logDock || logDock.dataset.run !== name) return;
      if (!body.textContent.trim() || body.dataset.failed) { body.textContent = e.message || String(e); body.dataset.failed = "1"; }   // what it showed stays; a log never shown says why
      logDock.timer = setTimeout(pullLog, 6000);
    });
  }
  // HERESY 1300 (Viktor 10.10.2026: «можно ли на завершённом тренинге продолжить по большему количеству эпох?»): a run of the Studio's
  // own trainer that has ended with a save goes on to more epochs: the lab's run of the same name takes its last save and its
  // optimizer's state (lab/trainer/train.py), the same set and knobs, only the steps more
  function canGoOn(r) {
    return !!r && !isLive(r) && engineOf(r) === "ruach" && (r.checkpoints || []).some(function (k) { return k.step; }) && !!(r.tracks || (r.options || {}).steps_per_epoch);
  }
  function goOn(name) {
    var r = runOf(name), o = (r && r.options) || {};
    if (!canGoOn(r)) return toast("This run has no save to go on from", true);
    var tracks = r.tracks || o.steps_per_epoch, at = Math.max.apply(null, (r.checkpoints || []).map(function (k) { return k.step || 0; })) / tracks;
    var now = at % 1 ? at.toFixed(1) : String(at), first = Math.floor(at) + 4;
    window.HeresyDialog.prompt(tr("Go on with " + name + " to how many epochs in all?") + "\n\n" + tr("It has " + now + " now; it goes on from its last save with the same set and knobs, on a card of its own."),
      String(first), { ok: "Go on", placeholder: String(first) }).then(function (v) {
      if (v === null) return;
      var n = parseInt(v, 10);
      if (!(n > at && n <= 1000)) return toast(tr("More epochs than " + now + ", please"), true);
      // HERESY 1752: every knob the run was given (its held-out tracks, its average's span, its AR tokens, its cards, its fade…), the steps more:
      // the lab takes a knob not sent from its defaults, so naming eight of them let a run gone on lose the rest
      var spec = Object.assign({}, o, { dataset: r.dataset, name: r.name, kind: r.kind || "", engine: "ruach", steps: n * tracks, save_epochs: o.save_epochs || 1,
        cot: o.cot || "off", quant: o.quant || "bf16", do_separation: !!o.do_separation, note: r.note || "" });   // HERESY 1422: the run's own separation kept
      return api("/train/run", spec).then(function () {
        toast(tr(name + " goes on to " + n + " epochs"));
        state.sel = name; keep("yue2.trRun", name); state.newRun = false;   // HERESY 2960
        return load().then(function () { showPane("run"); });
      });
    }).catch(function (e) { toast(e.message, true); });
  }
  function act(name, what) {
    if (what === "goon") return goOn(name);          // HERESY 1300
    if (what === "log") return showLog(name);        // HERESY 1167
    if (what === "open") return openRun(name);
    if (what === "archive" || what === "unarchive")
      return api("/train/archive", { name: name, archived: what === "archive" }).then(function () { toast(what === "archive" ? name + " is archived" : name + " is back from the archive"); load(); }).catch(function (e) { toast(e.message, true); });
    if (what === "stop") return stopRun(name);
    if (what === "pause") return api("/train/pause", { name: name }).then(function () { toast(tr("Pausing {0}: it saves what it has learned and waits for Resume").replace("{0}", name)); load(); }).catch(function (e) { toast(e.message, true); });   // HERESY 1659
    if (what === "resume") return api("/train/resume", { name: name }).then(function () { toast(tr("Resuming {0} from its last save").replace("{0}", name)); load(); }).catch(function (e) { toast(e.message, true); });
    if (what === "delete") return deleteRun(name);
    if (what === "protect") return api("/train/protect", { name: name, on: true }).then(function () { toast(tr("{0} is protected").replace("{0}", name)); load(); }).catch(function (e) { toast(e.message, true); });   // HERESY 1817
    if (what === "unprotect") return confirmBox(tr("Unprotect {0}? Its saves and the run itself can then be deleted.").replace("{0}", name), { ok: "Unprotect", danger: true })
      .then(function (ok) { if (ok) return api("/train/protect", { name: name, on: false }).then(function () { toast(tr("{0} is no longer protected").replace("{0}", name)); load(); }); }).catch(function (e) { toast(e.message, true); });
  }
  // HERESY 1817: the saves chosen one by one, for an unprotected, stopped run
  var LOCK_TIP = "Protected: neither its saves nor the run itself can be deleted; ⋯ → Unprotect to change that";
  function pickOn(r) { return !!(state.pick && state.pick.run === r.name); }
  function pickGo(r) {
    var chosen = (r.checkpoints || []).filter(function (c) { return state.pick.files[c.file]; });
    if (!chosen.length) return;
    var bytes = chosen.reduce(function (s, c) { return s + (c.bytes || 0); }, 0), pub = chosen.filter(function (c) { return c.lora; });
    var list = chosen.map(function (c) { return c.epoch != null ? "e" + epochSaid(c.epoch) : "final"; }).join(", ");
    confirmBox(tr("Delete {0} saves of {1} for good?").replace("{0}", chosen.length).replace("{1}", r.name) + "\n\n" + list + " · " + gb(bytes), { ok: "Delete", danger: true })
      .then(function (ok) {
        if (!ok) return null;
        if (!pub.length) return { loras: false };
        return confirmBox(tr("{0} of them are in loras/, in the Musician's LoRAs. Take them out too (the space comes back), or keep them usable?").replace("{0}", pub.length),
          { ok: "Take them out", cancel: "Keep them" }).then(function (out) { return { loras: !!out }; });
      })
      .then(function (how) {
        if (!how) return;
        return api("/train/delete-saves", { name: r.name, files: chosen.map(function (c) { return c.file; }), loras: how.loras }).then(function (d) {
          state.pick = null;
          toast(tr("{0} saves deleted, {1} back on the disk").replace("{0}", (d.deleted || []).length).replace("{1}", gb(d.freed || 0)));
          load();
        });
      }).catch(function (e) { toast(e.message, true); });
  }
  function stopRun(name) {
    var r = runOf(name);
    confirmBox("Stop " + name + "?\n\n" + (engineOf(r) === "ruach" ? "The Studio’s trainer" : "AI-Toolkit") + " saves what it has learned on the way out; the epochs saved so far stay.", { ok: "Stop", danger: true })
      .then(function (ok) { if (ok) return api("/train/stop", { name: name }).then(function () { toast("Stopping " + name); load(); }); }).catch(function (e) { toast(e.message, true); });
  }
  function deleteRun(name) {
    var r = runOf(name), cks = r.checkpoints || [], bytes = cks.reduce(function (s, c) { return s + (c.bytes || 0); }, 0), own = r.loras || [];
    confirmBox("Delete " + name + "?\n\nIts folder (" + cks.length + " checkpoints, " + gb(bytes) + ") goes to the trash: the Trash filter here brings it back, or deletes it for good.", { ok: "To the trash", danger: true })
      .then(function (ok) {
        if (!ok) return;
        if (!own.length) return false;
        return confirmBox("And its " + own.length + " adapter" + (own.length > 1 ? "s" : "") + " in loras/?\n\n" + own.join(", ") + "\n\nThey are in the Musician’s LoRAs now. Take them out with the run (into the trash beside it), or keep them usable in the Musician.",
          { ok: "Take them out", cancel: "Keep them" }).then(function (takeOut) {
          return api("/train/delete", { name: name, loras: !!takeOut }).then(function (d) { return d; });
        });
      })
      .then(function (d) {
        if (d === undefined) return;
        var go = d === false ? api("/train/delete", { name: name, loras: false }) : Promise.resolve(d);
        return go.then(function (res) {
          toast(name + " is in the trash" + (res.loras && res.loras.length ? " with " + res.loras.length + " adapter" + (res.loras.length > 1 ? "s" : "") : ""));
          if (state.sel === name) state.sel = "";
          load();
        });
      }).catch(function (e) { toast(e.message, true); });
  }
  function restore(id) {
    api("/train/restore", { id: id }).then(function (d) { toast(d.name + " is back" + (d.loras.length ? " with its adapters" : "")); load(); }).catch(function (e) { toast(e.message, true); });
  }
  function purge(id, name, size) {
    confirmBox("Delete " + name + " for good?\n\n" + gb(+size || 0) + " freed. This cannot be undone.", { ok: "Delete for good", danger: true })
      .then(function (ok) { if (ok) return api("/train/purge", { id: id }).then(function (d) { toast(name + " is gone: " + gb(d.freed) + " freed"); load(); }); }).catch(function (e) { toast(e.message, true); });
  }
  function openRun(name) {
    if (state.sel !== name) state.cmp = "";
    state.sel = name; state.epoch = ""; keep("yue2.trRun", name); state.newRun = false;   // HERESY 2960: a run chosen, steps 1–3 are its own
    paintList(); paintLive(); showPane("run");
  }

  // ------------------------------------------------------------------ 4 Telemetry
  function ema(curve, a) {
    var out = [], v = null;
    curve.forEach(function (p) { v = v == null ? p[1] : v + a * (p[1] - v); out.push([p[0], v]); });
    return out;
  }
  // HERESY 2943 (Viktor read the live run's curves together on 22.11.2026 and took the NAR for going bad: the AR's freeze at step 33450 took its CE out of
  // the loss, 2.4 → 0.88 in one step, and the running average drew it as a slope of 2000 steps crossing the flow): the average begins anew at each of
  // the run's events (lab/training.py _events: a freeze, a resume, a tower's learning rate changed), so a step change stays a step
  // The lab's curve is averaged into at most 400 points (training.py _curve), so the point that straddles an event mixes both sides (at the freeze,
  // 2.2 of 2.4 and 0.88): the average starts at it and again at the point after it, the first wholly past the event
  function emaCut(curve, a, cuts) {
    var out = [], v = null, c = 0, fresh = 0;
    curve.forEach(function (p) {
      while (c < cuts.length && cuts[c] <= p[0]) { fresh = 2; c++; }
      v = v == null || fresh > 0 ? p[1] : v + a * (p[1] - v);
      if (fresh > 0) fresh--;
      out.push([p[0], v]);
    });
    return out;
  }
  // HERESY 2943c (Viktor 22.11.2026: «добавить глобальный ползунок для сглаживания пиков в графах. Такое все тренеры практикуют»): one smoothing for every
  // chart of every view, as TensorBoard's: 0 the logged points as they are, up to 0.99; 0.92 by default, the look the charts had (the running average's
  // 0.08), kept in this browser. The points themselves drawn faintly under the smoothed line; the learning rate, the memory and the held-out dots are never
  // smoothed, nor across the run's events (emaCut)
  var SMOOTH_KEY = "yue2.trSmooth", SMOOTH_DEF = 0.92;
  var SMOOTH_TIP = "The curves' smoothing, as TensorBoard's: 0 draws the logged points as they are, 0.99 the smoothest (0.92 by default); the faint line under each is the points themselves. The learning rate, the memory and the held-out dots are never smoothed, nor across the run's events. Kept in this browser.";
  function smoothK() { var v = parseFloat(recall(SMOOTH_KEY)); return isFinite(v) && v >= 0 && v <= 0.99 ? v : SMOOTH_DEF; }
  function smoothed(curve, r) { return emaCut(curve, 1 - smoothK(), r ? cutsOf(r) : []); }
  function cutsOf(r) {
    var seen = {};
    return (r.events || []).map(function (e) { return e.step; }).filter(function (st) { if (!(st > 0) || seen[st]) return false; seen[st] = 1; return true; }).sort(function (a, b) { return a - b; });
  }
  // HERESY 2961 (Q4 of 22.11.2026: «не больше ~120, среднее по корзине, полные значения в подсказке», by consent): the held-out dots in view, at most
  // HELD_MAX: past that, the saves in order a bucket each dot (the bucket's mean step and value), its tip every step and value of it
  var HELD_MAX = 120;
  function heldDots(hist, key, x0, x1) {
    var pts = (hist || []).filter(function (h) { return h.step >= x0 && h.step <= x1 && isFinite(+h[key]); }).sort(function (a, b) { return a.step - b.step; });
    var size = Math.max(1, Math.ceil(pts.length / HELD_MAX)), out = [];
    for (var i = 0; i < pts.length; i += size) {
      var b = pts.slice(i, i + size), mean = function (f) { return b.reduce(function (s, h) { return s + f(h); }, 0) / b.length; };
      out.push({ step: mean(function (h) { return h.step; }), v: mean(function (h) { return +h[key]; }), all: b });
    }
    return out;
  }
  function heldTip(d, key) {
    if (d.all.length === 1) return tr("held out at step {0}: {1} {2}").replace("{0}", Number(d.all[0].step).toLocaleString()).replace("{1}", key).replace("{2}", fmtV(d.v));
    return tr("held out, {#0} saves from step {1} to {2}: {3} {4} on average").replace("{#0}", d.all.length).replace("{1}", Number(d.all[0].step).toLocaleString())
      .replace("{2}", Number(d.all[d.all.length - 1].step).toLocaleString()).replace("{3}", key).replace("{4}", fmtV(d.v)) + "\n" +
      d.all.map(function (h) { return tr("step {0}: {1}").replace("{0}", Number(h.step).toLocaleString()).replace("{1}", fmtV(+h[key])); }).join("\n");
  }
  // HERESY 2961 (Q3 of 22.11.2026, by consent): the run's events as thin lines with their words in a chart of any view
  function eventLines(r, x, x0, x1, H) {
    return cutsOf(r).filter(function (st) { return st >= x0 && st <= x1; }).map(function (st) {
      var xx = x(st).toFixed(1);
      return '<line class="ev" x1="' + xx + '" x2="' + xx + '" y1="0" y2="' + H + '"/><line class="evh" data-tip="' + esc(eventSaid(r, st)) + '" x1="' + xx + '" x2="' + xx + '" y1="0" y2="' + H + '"/>';
    }).join("");
  }
  // HERESY 2943: what happened at a step, in words: each event of the run there, one line
  function eventSaid(r, step) {
    var at = (r.events || []).filter(function (e) { return e.step === step; }), tw = function (t) { return String(t || "").toUpperCase(); };
    return tr("Step {0}").replace("{0}", Number(step).toLocaleString()) + ": " + at.map(function (e) {
      if (e.kind === "freeze") return tr("the {0} frozen: its loss leaves the sum").replace("{0}", tw(e.tower));
      if (e.kind === "resume") return tr("went on from its save");
      return tr("the {0}'s learning-rate curve {1} → {2}").replace("{0}", tw(e.tower)).replace("{1}", e.was || "\u2014").replace("{2}", e.now || "\u2014");
    }).join("; ") + ". " + tr("The running average begins anew here.");
  }
  // HERESY 1736: an epoch as it is said: its tenths (0.7, 1.3), a whole one without a point (1, 2)
  function epochSaid(e) { var x = Math.round(e * 10) / 10; return Math.abs(x - Math.round(x)) < 1e-9 ? String(Math.round(x)) : x.toFixed(1); }
  // HERESY 1736: the held-out measure (1497) when the run has one: the saves it rates best, each with why (else null)
  function heldOutBest(r) {
    var hist = ((r.val || {}).history || []).filter(function (h) { return h && h.step && h.flow != null; });
    if (!hist.length) return null;
    var byStep = {}, out = {};
    (r.checkpoints || []).forEach(function (k) { if (k.step) byStep[k.step] = k; });
    var mark = function (h, why) {
      var k = byStep[h.step]; if (!k) return;
      out[k.file] = (out[k.file] ? out[k.file] + "; " : "") + tr(why + " (flow " + Number(h.flow).toFixed(4) + (h.ar_ce != null ? ", ar_ce " + Number(h.ar_ce).toFixed(3) : "") + ")");
    };
    var f = hist.reduce(function (b, h) { return h.flow < b.flow ? h : b; }, hist[0]), ce = hist.filter(function (h) { return h.ar_ce != null; });
    var m = ce.length ? ce.reduce(function (b, h) { return h.ar_ce < b.ar_ce ? h : b; }, ce[0]) : null;
    if (m && m.step === f.step) mark(f, "the lowest sound and music loss on the held-out tracks");
    else { mark(f, "the lowest sound loss on the held-out tracks"); if (m) mark(m, "the lowest music loss on the held-out tracks"); }
    return Object.keys(out).length ? out : null;
  }
  // a curve over the steps: the raw points faint, their running average bold, the epochs as ticks (a filled one
  // is in loras/), the chosen epoch as a line; y labelled at its top, middle and bottom
  // HERESY 1093 (Viktor, 02.10.2026): the epochs worth hearing first, read off the curves (a guess; the ear
  // decides). At each saved epoch: the averaged sound loss (flow) and music loss (ar_ce) there. A candidate has
  // the sound half settled (its average within 15 % of the run's span above its floor, the first fast fall left
  // out) and the music half not yet knowing the songs by heart (ar_ce 0.3 or more). Lit: the first such epoch,
  // the one with the lowest sound loss, and the last before the music half learns the songs by heart.
  // HERESY 2917: a save's tick on the grid's bottom edge (the one picked keeps its dashed line up the chart), green when worth hearing, amber when it
  // is the one in loras/; a wider line no one sees takes the pointer and holds the tip: the step, the epoch, the held-out values, why it is worth hearing
  function saveTicks(r, x, H, cand, keep) {
    var hist = {};
    ((r.val || {}).history || []).forEach(function (h) { if (h && h.step) hist[h.step] = h; });
    var tracks = r.tracks || (r.options || {}).steps_per_epoch;
    return (r.checkpoints || []).filter(function (k) { return k.step && keep(k); }).map(function (k) {
      var xx = x(k.step).toFixed(1), h = hist[k.step], ep = k.epoch != null ? k.epoch : tracks ? k.step / tracks : null, sel = k.file === state.epoch;
      var tip = tr("Saved at step {0}").replace("{0}", Number(k.step).toLocaleString()) + (ep != null ? " · " + tr("epoch {0}").replace("{0}", (Math.round(ep * 100) / 100).toString()) : "") +
        (h ? " · " + tr("held out:") + " " + ["flow", "ar_ce", "kl"].filter(function (q) { return h[q] != null; }).map(function (q) { return q + " " + Number(h[q]).toFixed(q === "flow" ? 4 : 3); }).join(", ") : "") +
        (k.lora ? " · " + tr("in loras/") : "") + (cand[k.file] ? " · " + tr("worth hearing") + (typeof cand[k.file] === "string" ? ": " + cand[k.file] : "") : "");
      var cls = "t" + (k.lora ? " on" : "") + (cand[k.file] ? " cand" : "") + (sel ? " sel" : "");
      return '<line class="' + cls + '" x1="' + xx + '" x2="' + xx + '" y1="' + (sel ? 0 : H - 10) + '" y2="' + H + '"/>' +
        '<line class="th" data-tip="' + esc(tip) + '" x1="' + xx + '" x2="' + xx + '" y1="' + (H - 14) + '" y2="' + H + '"/>';
    }).join("");
  }
  function candidates(r) {
    var held = heldOutBest(r);                            // HERESY 1736: measured on the held-out tracks, not guessed off the curves
    if (held) return held;
    var ser = r.series || {}, f = (ser.flow || ser.loss || {}).curve, c = (ser.ar_ce || {}).curve;
    if (!f || f.length < 8) return {};
    var fa = ema(f, 0.08), ca = c && c.length > 1 ? ema(c, 0.08) : null;
    var at = function (curve, step) { var v = curve[0][1]; curve.forEach(function (p) { if (p[0] <= step) v = p[1]; }); return v; };
    var skip = Math.floor(fa.length * 0.05), vals = fa.slice(skip).map(function (p) { return p[1]; });
    var lo = Math.min.apply(null, vals), span = (Math.max.apply(null, vals) - lo) || 1e-9;
    var ok = (r.checkpoints || []).filter(function (k) { return k.step && k.epoch != null; })
      .sort(function (a, b) { return a.step - b.step; })
      .map(function (k) { return { k: k, flow: at(fa, k.step), ce: ca ? at(ca, k.step) : null }; })
      .filter(function (x) { return x.flow <= lo + 0.15 * span && (x.ce == null || x.ce >= 0.3); });
    var out = {};
    if (!ok.length) return out;
    // HERESY 1167: each reason translated by itself: joined first, a catalog pattern for the first swallowed the second
    var add = function (x, why) { out[x.k.file] = (out[x.k.file] ? out[x.k.file] + "; " : "") + tr(why + " (flow " + x.flow.toFixed(3) + (x.ce != null ? ", ar_ce " + x.ce.toFixed(2) : "") + ")"); };
    add(ok[0], "the first with the sound settled");
    add(ok.reduce(function (b, x) { return x.flow < b.flow ? x : b; }, ok[0]), "the lowest sound loss");
    add(ok[ok.length - 1], "the last before the music half knows the songs by heart");
    return out;
  }
  // HERESY 1855 (Viktor 29.10.2026: «в графики кривых добавь увеличение/ресет скейла»): the steps in view, both curves alike, kept while the run stays
  // chosen; the y scale fits what is in view
  function zoomOf(r, last) {
    var z = state.zoom && state.zoom.run === r.name ? state.zoom : null;
    if (!z) return [0, last];
    var a = Math.max(0, Math.min(z.a, last - 1));
    return [a, Math.max(a + 1, Math.min(z.b, last))];
  }
  function zoomSet(a, b, last) {
    var min = Math.max(10, last / 500);
    if (b - a < min) { var m = (a + b) / 2; a = m - min / 2; b = m + min / 2; }
    if (a < 0) { b -= a; a = 0; }
    if (b > last) { a -= b - last; b = last; }
    a = Math.max(0, a);
    state.zoom = a <= 0 && b >= last ? null : { run: state.sel, a: a, b: b };
    paintRun();
  }
  function ZI(n, g) { return window.HeresyIcons && window.HeresyIcons.ui ? window.HeresyIcons.ui(n) : g; }   // HERESY 2572: a glyph drawn, the glyph where the set is missing
  function zoomBar(z, last) {
    var on = z[0] > 0 || z[1] < last;
    return '<span class="tr-zoom">' + (on ? '<span class="mono tr-zspan">' + esc(tr("steps {0}–{1}").replace("{0}", Math.round(z[0])).replace("{1}", Math.round(z[1]))) + "</span>" : "") +
      '<button type="button" class="btn ghost small tr-zbtn" data-zoom="out"' + (on ? "" : " disabled") + ' aria-label="' + esc(tr("Zoom out")) + '" data-tip="' + esc(tr("Zoom out: twice the steps")) + '">' + ZI("zoom-out", "\u2212") + "</button>" +
      '<button type="button" class="btn ghost small tr-zbtn" data-zoom="in" aria-label="' + esc(tr("Zoom in")) + '" data-tip="' + esc(tr("Zoom in on the steps: half of them, around the middle. Or drag across a curve; Ctrl and the wheel zoom where the pointer is")) + '">' + ZI("zoom-in", "+") + "</button>" +
      '<button type="button" class="btn ghost small tr-zbtn" data-zoom="reset"' + (on ? "" : " disabled") + ' aria-label="' + esc(tr("The whole run")) + '" data-tip="' + esc(tr("The whole run again (a double-click on a curve does it too)")) + '">' + ZI("text-reset", "\u27f2") + "</button></span>";
  }
  // HERESY 2442 (Viktor 12.11.2026: «сделай восемь графиков стандартным набором для Тренера, для всех ранов»): every run's card draws the same
  // eight, from whatever the run logged (lab/training.py: _series): the whole loss, the sound half's flow, the music half's ar_ce and its KL to
  // the base, the learning rate, the gradient's norm, the seconds a step, and each card's memory by its name. A curve a run did not log is an
  // empty chart that says so, never a line at zero
  var CHARTS = [
    ["loss", "All together · loss", "The whole loss the trainer lowers: the sound half's and the music half's, weighted as the run was told. Lower is better."],
    ["flow", "Sound half · flow loss (NAR)", "How well the sound half predicts the noise it has to take away. Lower is better. It jumps from step to step with the random noise level of each step: read the bold line, the running average."],
    ["ar_ce", "Music half · ar_ce (AR)", "How well the music half predicts the song’s own tokens. Lower is better; close to 0 it knows the songs by heart, and an earlier epoch is then the better adapter."],
    ["ar_kl", "Music half · KL to the base (ar_kl)", "How far the music half's predictions have moved from the base model's. Lower stays closer to the base."],
    ["lr", "Learning rate", "The rate each step used, as the run logged it: its warmup, its plateau and its fade."],
    ["grad_norm", "Gradient norm", "The size of each step's gradient, before the clip. A spike is a hard batch; a norm that keeps rising is a run going unstable."],
    ["step_s", "Seconds a step", "How long a step took along the run, each stretch's median: a pause between sittings is not a step."],
    ["vram", "Memory per card · peak GB", "Each card's highest memory along the run, by its name, as the run's meter logged it."]
  ];
  var PLAIN = { lr: 1, vram: 1 };                          // drawn as they are: no running average over a schedule or a peak
  function fmtV(v) { var a = Math.abs(v); return a && a < 0.01 ? v.toExponential(1) : v.toFixed(a < 10 ? 3 : 2); }
  function cardName(r, rank) {                             // a card by its index on the machine and its model
    var idx = (r.gpus || [])[+rank];
    if (idx == null && +rank === 0 && r.gpu != null) idx = r.gpu;
    var g = (((state.data || {}).gpus) || []).filter(function (x) { return x && x.index === idx; })[0];
    return (idx != null ? (window.HeresyProc ? window.HeresyProc.short(idx) : "GPU" + idx) : tr("card {0}").replace("{0}", rank)) + (g && g.name ? " · " + String(g.name).replace(/^NVIDIA (GeForce )?/, "") : "");
  }
  function curvesOf(ser, key) {
    if (key === "lr" && towers(ser)) return TOWERS.map(function (t) { return { k: t[0], s: ser[t[0]], name: tr(t[1]), col: t[2] }; });   // HERESY 2875
    if (key !== "vram") return ser[key] && ser[key].curve && ser[key].curve.length ? [{ k: "", s: ser[key] }] : [];
    return Object.keys(ser.vram || {}).sort(function (a, b) { return a - b; }).map(function (k) { return { k: k, s: ser.vram[k] }; })
      .filter(function (x) { return x.s && x.s.curve && x.s.curve.length; });
  }
  function whyEmpty(key, ser, r, lines) {                 // HERESY 2657: said by an empty chart and by a multigraph's box for a curve not logged
    return ser.error ? "The step log could not be read (said above): nothing to draw"
      : lines.length ? tr("One step logged so far: {0}").replace("{0}", fmtV(lines[0].s.curve[0][1]))
      : key === "vram" && !(r.options || {}).vram_meter && !r.plugin ? "Not logged: the run's VRAM meter was off (step 3, “Measure each card's VRAM”)"
      : "Not in this run's logs: its trainer did not record it. An empty chart, not a zero";
  }
  function emptyChart(key, ser, r, title, say, lines) {
    return '<figure class="tr-chart is-empty" data-key="' + key + '"><figcaption><b>' + esc(tr(title)) + "</b></figcaption>" +
      '<p class="tr-none">' + esc(tr(whyEmpty(key, ser, r, lines))) + '</p><p class="tr-say">' + esc(tr(say)) + "</p></figure>";
  }
  function clipTo(pts, x0, x1) {                          // the points in view, and one on each side for the line to run out of it
    var i0 = 0, i1 = pts.length - 1;
    for (var i = 0; i < pts.length; i++) { if (pts[i][0] <= x0) i0 = i; if (pts[i][0] >= x1) { i1 = i; break; } }
    return pts.slice(i0, i1 + 1);
  }
  // HERESY 2657: a chart's last step (the run's, the compare run's, its curves' last) and the y range it draws its curve in, each in one place:
  // the together view's curves take the very same, so each lies there at the height it has in its own chart
  // HERESY 2943b (Viktor 22.11.2026: «в графиках подправь пустое место после последнего шага. Можно автоужим делать, оставляя 10% пустоты с хвоста, чтобы
  // дорисовывались шаги, а как до конца доходит, снова на 10% ужимать кривые по ширине»): every chart's steps end in one place, for every view (side,
  // stacked, together, the LR and memory pair): a finished or stopped run at its last logged step; a run training at its last logged step and a tenth of
  // the span shown more (step / 0.9), kept while the new steps draw into that tail, set again when they reach its edge (at the planned last step when
  // that comes first). It was the planned last step for every run, a live one's charts half empty. The zoom works inside it; «the whole run» comes back
  // to it. The save ticks and the compare run's dashed average are drawn within it
  function loggedLast(r) {
    var ser = r.series || {}, m = 0, last = function (v) { if (v && v.curve && v.curve.length) m = Math.max(m, +v.curve[v.curve.length - 1][0] || 0); };
    Object.keys(ser).forEach(function (k) {
      var v = ser[k];
      if (k === "vram" && v && typeof v === "object") Object.keys(v).forEach(function (c) { last(v[c]); });
      else last(v);
    });
    return m;
  }
  function runEnd(r) {
    var last = loggedLast(r), plan = +r.steps || 0;
    if (!last) return plan || 1;
    if (!isLive(r)) return last;
    var a = state.autoEnd && state.autoEnd.run === r.name ? state.autoEnd.end : 0;
    if (!(a > last)) {                                    // the curve at the tail's edge (or a first look): a tenth of the span again
      a = Math.ceil(last / 0.9);
      if (plan > last && plan < a) a = plan;
      state.autoEnd = { run: r.name, end: a };
    }
    return a;
  }
  function lastOf(key, ser, r) { return runEnd(r); }
  function scaleOf(key, ser, r, x0, x1) {
    var lines = curvesOf(ser, key), plain = !!PLAIN[key], lo = Infinity, hi = -Infinity;
    var other = key === "vram" ? null : runOf(state.cmp), oc = other && other !== r ? (((other.series || {})[key] || {}).curve || []) : [];
    var cmpAvg = oc.length > 1 ? (plain ? oc : smoothed(oc, other)) : [];   // HERESY 2943c
    lines.forEach(function (l) { l.s.curve.concat(cmpAvg).forEach(function (p) { if (p[0] >= x0 && p[0] <= x1) { lo = Math.min(lo, p[1]); hi = Math.max(hi, p[1]); } }); });
    // HERESY 2622: the held-out tracks at each save, dots over the curve (flow, ar_ce, KL), in the y range too
    var HOK = { flow: "flow", ar_ce: "ar_ce", ar_kl: "kl" }[key], hist = HOK ? ((r.val || {}).history || []).filter(function (h) { return h && h.step && h[HOK] != null; }) : [];
    if (!isFinite(lo)) lines.forEach(function (l) { clipTo(l.s.curve, x0, x1).forEach(function (p) { lo = Math.min(lo, p[1]); hi = Math.max(hi, p[1]); }); });
    if (key === "vram" || key === "lr" || key === "step_s") lo = Math.min(lo, 0);   // memory, a rate and a time read from zero
    var pad = (hi - lo) * 0.06 || Math.abs(hi) * 0.05 || 0.05; hi += pad; if (lo !== 0) lo -= pad;
    return { lo: lo, hi: hi, other: other, cmpAvg: cmpAvg, HOK: HOK, hist: hist };
  }
  function chart(key, ser, r, title, say) {
    var lines = curvesOf(ser, key), multi = key === "vram" || lines.length > 1, plain = !!PLAIN[key];
    if (lines.reduce(function (m, l) { return Math.max(m, l.s.curve.length); }, 0) < 2) return emptyChart(key, ser, r, title, say, lines);
    var W = 600, H = 150, L = 0, last = lastOf(key, ser, r);
    var z = zoomOf(r, last), x0 = z[0], x1 = z[1];        // HERESY 1855: the steps in view
    var clip = function (pts) { return clipTo(pts, x0, x1); };
    var sc = scaleOf(key, ser, r, x0, x1), lo = sc.lo, hi = sc.hi, other = sc.other, cmpAvg = sc.cmpAvg, HOK = sc.HOK, hist = sc.hist;
    var x = function (st) { return L + (W - L) * (st - x0) / (x1 - x0); }, y = function (v) { return H - 6 - (H - 14) * (v - lo) / (hi - lo); };
    var path = function (pts) { return clip(pts).map(function (p, i) { return (i ? "L" : "M") + x(p[0]).toFixed(1) + " " + y(p[1]).toFixed(1); }).join(" "); };
    var grid = [0, 0.5, 1].map(function (f) { var v = lo + (hi - lo) * (1 - f), yy = y(v); return '<line class="g" x1="0" x2="' + W + '" y1="' + yy.toFixed(1) + '" y2="' + yy.toFixed(1) + '"/>'; }).join("");
    var cand = candidates(r);
    var ticks = saveTicks(r, x, H, cand, function (k) { return k.step >= x0 && k.step <= x1; });   // HERESY 2943b: within the range drawn
    var labels = [hi, (hi + lo) / 2, lo].map(function (v, i) { return '<span style="top:' + [2, 46, 90][i] + '%">' + fmtV(v) + "</span>"; }).join("");
    var s = lines[0].s, av = multi || plain ? null : smoothed(s.curve, r);   // HERESY 2622: the head read off the bold line, as the eye reads it; 2943c: the smoothing
    var hd = av ? { first: av[0][1], last: av[av.length - 1][1], min: Math.min.apply(null, av.map(function (p) { return p[1]; })), max: Math.max.apply(null, av.map(function (p) { return p[1]; })) } : s;
    var said = multi ? lines.map(function (l, i) { return '<span class="tr-ck k' + (i % 4) + '"' + (l.col ? ' style="--tw:' + l.col + '"' : "") + '><i' + (l.col ? ' style="border-color:' + l.col + '"' : "") + "></i>" + esc(l.name || cardName(r, l.k)) + " " + fmtV(l.s.last) + (l.name ? "" : " GB") + "</span>"; }).join("")
      : '<span class="mono">' + fmtV(hd.first) + " → " + fmtV(hd.last) + " · min " + fmtV(hd.min) + (key === "grad_norm" || key === "step_s" ? " · max " + fmtV(hd.max) : "") + "</span>" +
        ((r.checkpoints || []).some(function (k) { return k.step; }) ? '<span class="tr-ho-key"><i></i>' + esc(tr("the ticks under the grid: the saves (green worth hearing, amber in loras/); the pointer on one says its held-out values")) + "</span>" : "");
    var paths = multi ? lines.map(function (l, i) { return '<path class="card k' + (i % 4) + '"' + (l.col ? ' style="stroke:' + l.col + '"' : "") + ' d="' + path(l.s.curve) + '"/>'; }).join("")
      : plain ? '<path class="avg" d="' + path(s.curve) + '"/>' : '<path class="raw" d="' + path(s.curve) + '"/>';
    return '<figure class="tr-chart" data-key="' + key + '" data-last="' + last + '" data-x0="' + x0 + '" data-x1="' + x1 + '" data-lo="' + lo + '" data-hi="' + hi + '">' +
      '<figcaption><b>' + esc(tr(title)) + '</b>' + zoomBar(z, last) + said + '<span class="tr-read mono is-hint">over the curve: the step, its epoch, the value there</span></figcaption>' +
      '<div class="tr-plot"><div class="tr-ylab mono">' + labels + "</div>" +
      '<svg viewBox="0 0 ' + W + " " + H + '" preserveAspectRatio="none">' + grid + eventLines(r, x, x0, x1, H) + ticks + paths +   // HERESY 2961: the run's events (no dots on the curves still, 2917)
        (cmpAvg.length ? '<path class="cmp" d="' + path(cmpAvg) + '"/>' : "") +
        (multi || plain ? "" : '<path class="avg" d="' + path(av) + '"/>') +
        '<line class="cur" x1="-10" x2="-10" y1="0" y2="' + H + '"/></svg></div>' +
      (cmpAvg.length ? '<div class="tr-cmpkey"><span class="k-this"></span>' + esc(r.name) + '<span class="k-cmp"></span>' + esc(other.name) + " (its average, dashed)</div>" : "") +
      '<p class="tr-say">' + esc(tr(say)) + "</p></figure>";
  }
  // HERESY 2623 (Viktor 14.11.2026: «объединить все шесть карточек с кривыми в одну единую, с наложениями в разных цветах, выключением слоёв…
  // А LR и пик по памяти оставить как есть»): the Telemetry's third view, the curves over one another in their colours, the held-out dots in
  // them, the zoom the others'. HERESY 2657 (Viktor 17.11.2026: «кривые в совмещённом графе держались своих индивидуальных отметок шкал, а не
  // упирались каждый в потолок… LR и VRAM… объединить отдельной парой… чекбоксы»): two multigraphs, the six curves, and LR with each card's
  // memory. Each curve is drawn in the y range of its own chart (scaleOf), no longer stretched floor to ceiling, so it lies at the height it has
  // there; each shown scale's numbers stand in a column of its colour left of the plot, one gutter for both charts, so their steps line up; the
  // cards share the memory chart's one scale, from zero. A box a curve, its colour and its value now, shows it or hides it, kept in this browser
  // (yue2.trLayersOff, yue2.trLayersOff2); a curve the run did not log is a box that cannot be ticked and says why
  var VIEWS = { side: ["stacked", "The curves one under the other, each the whole width", "rows-2"],
                stacked: ["combined", "All the curves in two charts, each in its own chart's scale", "layers"],
                combined: ["side", "The curves side by side", "cols-2"] };
  var LAYERS = [["loss", "#d0573c"], ["flow", "#3fa35a"], ["ar_ce", "#4f86d0"], ["ar_kl", "#b06ad0"], ["grad_norm", "#c9971f"], ["step_s", "#8f8f8f"]];
  var LR_COL = "#3fa35a", CARD_COL = ["var(--ink)", "var(--amber)", "#4fa3c7", "#b07cc6"];   // the memory chart's own colours (k0 to k3)
  var CW = 1200;
  var MULTI = [   // its key, its title, the words under it, its height, the key its hidden curves are kept under
    ["combined", "The curves together", "Each curve keeps the scale of its own chart, its numbers in its colour on the left: the boxes show a curve or hide it (kept in this browser); under the cursor, every shown curve's value at that step.", 320, "yue2.trLayersOff"],
    ["combined2", "Learning rate and memory", "The learning rate and each card's peak memory, each in the scale of its own chart (the cards share one, from zero): the boxes show a curve or hide it; under the cursor, every shown curve's value at that step.", 220, "yue2.trLayersOff2"]];
  function multiOf(id) { return MULTI.filter(function (m) { return m[0] === id; })[0] || MULTI[0]; }
  function layersOff(id) { var o = {}; (recall(multiOf(id)[4]) || "").split(",").forEach(function (k) { if (k) o[k] = 1; }); return o; }
  function titleOf(key) { var c = CHARTS.filter(function (x) { return x[0] === key; })[0]; return c ? c[1] : key; }
  // a multigraph's curves, each with the points its own chart draws (the running average; LR and memory as logged), the key of its scale, its
  // colour and the name the cursor gives it; one the run did not log, a box with why
  function layersOf(id, ser, r) {
    var none = function (key, col) { return { key: key, col: col, name: tr(titleOf(key)), none: whyEmpty(key, ser, r, curvesOf(ser, key)) }; };
    var logged = function (key) { var s = ser[key]; return !!(s && s.curve && s.curve.length > 1); };
    var cuts = cutsOf(r);                                 // HERESY 2943: no average across the run's events
    if (id === "combined") return LAYERS.map(function (l) {
      return logged(l[0]) ? { key: l[0], scale: l[0], col: l[1], name: tr(titleOf(l[0])), read: l[0], pts: emaCut(ser[l[0]].curve, 1 - smoothK(), cuts), raw: ser[l[0]].curve } : none(l[0], l[1]);   // HERESY 2943c
    });
    var cards = curvesOf(ser, "vram"), out = towers(ser) ? TOWERS.map(function (t) {   // HERESY 2875: each tower's rate, its own box
      return { key: t[0], scale: "lr", col: t[2], name: tr("Learning rate") + " · " + tr(t[1]), read: "LR " + (t[0] === "lr_ar" ? "AR" : "NAR"), pts: ser[t[0]].curve };
    }) : [logged("lr") ? { key: "lr", scale: "lr", col: LR_COL, name: tr(titleOf("lr")), read: "lr", pts: ser.lr.curve } : none("lr", LR_COL)];
    if (cards.reduce(function (m, l) { return Math.max(m, l.s.curve.length); }, 0) < 2) return out.concat([none("vram", CARD_COL[0])]);
    return out.concat(cards.map(function (l, i) {
      var n = cardName(r, l.k); return { key: "vram" + l.k, scale: "vram", col: CARD_COL[i % 4], name: n, read: n.split(" · ")[0], pts: l.s.curve, gb: true };
    }));
  }
  // HERESY 2943: a curve's held-out values in view (2622's dots over flow, ar_ce and KL), inside its scale: the range grows to hold them (the live run's
  // held-out flow 0.9163–0.9178 stood above its curve's 0.882–0.916, so a dot would have been off the plot); the side and stacked views keep theirs
  function heldIn(sc, z) {
    var vals = (sc.hist || []).filter(function (h) { return h.step >= z[0] && h.step <= z[1]; }).map(function (h) { return +h[sc.HOK]; }).filter(isFinite);
    if (!vals.length) return sc;
    var lo = Math.min(sc.lo, Math.min.apply(null, vals)), hi = Math.max(sc.hi, Math.max.apply(null, vals));
    if (lo === sc.lo && hi === sc.hi) return sc;
    var pad = (hi - lo) * 0.04;
    return Object.assign({}, sc, { lo: lo < sc.lo ? lo - pad : lo, hi: hi > sc.hi ? hi + pad : hi });
  }
  function valOf(it, v) { return it.gb ? tr("{0} GB").replace("{0}", fmtV(v)) : fmtV(v); }   // a card in the page's own GB, whole
  function together(ser, r) {
    state.multi = {};
    return MULTI.map(function (m) {
      var items = layersOf(m[0], ser, r), drawn = items.filter(function (it) { return it.pts; }), off = layersOff(m[0]);
      if (!drawn.length) return emptyChart(m[0], ser, r, m[1], m[2], []);
      var last = runEnd(r), z = zoomOf(r, last), sc = {}, axes = [];   // HERESY 2943b: the one end of every chart
      drawn.forEach(function (it) {
        if (!sc[it.scale]) sc[it.scale] = heldIn(scaleOf(it.scale, ser, r, z[0], z[1]), z);   // HERESY 2943: the held-out dots in its range
        it.on = !off[it.key];
        if (it.on && axes.indexOf(it.scale) < 0) axes.push(it.scale);
      });
      return multiFig({ m: m, items: items, drawn: drawn, last: last, z: z, sc: sc, axes: axes }, r);
    }).join("");
  }
  // HERESY 2657b (Viktor 17.11.2026, on the first look: «Давай чище сделаем: значения с равномерным отступом сверху и снизу расположим в их
  // цветовых окрасках. Одна короткая полоска сверху и снизу. Те, что посередине, оставить также горизонтально как и верхние, нижние. Под самими
  // этими тремя блоками со значениями полупрозрачный белый бекграунд с размытием, поверх самих графов»): the shown scales as three rows over the
  // plot, at its top, middle and floor, as far from the top as from the floor, each value in its curve's colour (the memory's shared one muted), a
  // short tick at the top and at the floor; a box under the mouse lights its curve and its values and dims the rest (state.hot, kept through a repaint)
  var EDGE = 18;
  function multiFig(f, r) {
    var id = f.m[0], H = f.m[3], x0 = f.z[0], x1 = f.z[1], top = EDGE, bot = EDGE;
    var x = function (st) { return CW * (st - x0) / (x1 - x0); };
    var yIn = function (s) { return function (v) { return H - bot - (H - top - bot) * (v - s.lo) / (s.hi - s.lo); }; };
    var hot = state.hot && state.hot.fig === id ? hotOf(f.drawn.filter(function (it) { return it.on; }), state.hot.key) : null;
    var lit = function (k) { return hot && hot[k] ? " is-hot" : ""; };
    var paths = "", boxes = "", dots = "";
    f.items.forEach(function (it) {
      var s = it.pts && f.sc[it.scale], on = !!s && it.on, y = s && yIn(s);
      // HERESY 2943c: the points themselves faintly under a smoothed curve
      if (on && it.raw && smoothK() > 0) paths += '<path class="clr' + lit(it.key) + '" data-k="' + esc(it.key) + '" style="--lc:' + it.col + '" d="' + clipTo(it.raw, x0, x1).map(function (p, j) { return (j ? "L" : "M") + x(p[0]).toFixed(1) + " " + y(p[1]).toFixed(1); }).join(" ") + '"/>';
      if (on) paths += '<path class="cl' + lit(it.key) + '" data-k="' + esc(it.key) + '" style="--lc:' + it.col + '" d="' + clipTo(it.pts, x0, x1).map(function (p, j) { return (j ? "L" : "M") + x(p[0]).toFixed(1) + " " + y(p[1]).toFixed(1); }).join(" ") + '"/>';
      // HERESY 2943: its held-out dots (2622, promised by 2623 and never drawn here), each at its save's step in the curve's own scale, its values in its tip
      if (on && s.HOK && s.hist) dots += heldDots(s.hist, s.HOK, x0, x1).map(function (d) {   // HERESY 2961: at most HELD_MAX, a bucket's mean where denser
        return '<path class="hod' + lit(it.key) + '" data-k="' + esc(it.key) + '" style="--lc:' + it.col + '" data-tip="' + esc(heldTip(d, s.HOK)) +
          '" d="M' + x(d.step).toFixed(1) + " " + y(d.v).toFixed(1) + 'l0.01 0"/>';
      }).join("");
      // HERESY 2943: the scale's span on the box and in its tip, so the eye knows how small a move is (the flow's whole height 0.034, ar_ce's 1.0)
      var span = s ? fmtV(s.hi - s.lo) : "";
      boxes += '<label class="check tr-layer' + (on ? "" : " is-off") + (s ? "" : " is-none") + '" style="--lc:' + it.col + '" data-tip="' + esc(s ? it.name + " · " + fmtV(s.lo) + " – " + fmtV(s.hi) + " · " + tr("span {0}").replace("{0}", span) : tr(it.none)) + '">' +
        '<input type="checkbox" data-layer="' + esc(it.key) + '" data-fig="' + id + '"' + (on ? " checked" : "") + (s ? "" : " disabled") + " /><i></i><span>" + esc(it.name) + "</span>" +
        '<span class="mono">' + (s ? valOf(it, it.pts[it.pts.length - 1][1]) : "—") + "</span>" + (s ? '<span class="tr-span mono">' + esc(tr("span {0}").replace("{0}", span)) + "</span>" : "") + "</label>";
    });
    var levels = [top, (H - bot + top) / 2, H - bot];
    var row = function (i) {                              // the shown scales' values at one height, in the boxes' order
      return f.axes.map(function (k) {
        var s = f.sc[k], of = f.drawn.filter(function (it) { return it.scale === k; });
        return '<b class="' + (lit(k) + (of.length > 1 ? " is-shared" : "")).trim() + '" data-k="' + k + '"' + (i ? "" : ' data-scale="' + k + '" data-lo="' + s.lo + '" data-hi="' + s.hi + '"') +
          ' style="--lc:' + of[0].col + '">' + fmtV([s.hi, (s.hi + s.lo) / 2, s.lo][i]) + "</b>";
      }).join("");
    };
    var scales = f.axes.length ? levels.map(function (yy, i) { return '<div class="tr-scl mono" style="top:' + yy.toFixed(1) + 'px">' + row(i) + "</div>"; }).join("") +
      '<i class="tr-tick" style="top:' + top + 'px"></i><i class="tr-tick" style="top:' + (H - bot) + 'px"></i>' : "";
    var grid = levels.map(function (yy) { return '<line class="g" x1="0" x2="' + CW + '" y1="' + yy.toFixed(1) + '" y2="' + yy.toFixed(1) + '"/>'; }).join("");
    var ticks = saveTicks(r, x, H, candidates(r), function (k) { return k.step >= x0 && k.step <= x1; });
    // HERESY 2943: the run's events as thin lines over both charts, each with its words (a wider line no one sees takes the pointer); 2961: one drawer for every view
    var events = eventLines(r, x, x0, x1, H);
    state.multi[id] = f.drawn.filter(function (it) { return it.on; });
    return '<figure class="tr-chart tr-combined' + (hot ? " has-hot" : "") + '" data-key="' + id + '" data-last="' + f.last + '" data-x0="' + x0 + '" data-x1="' + x1 + '" style="--ch:' + H + 'px">' +
      "<figcaption><b>" + esc(tr(f.m[1])) + "</b>" + zoomBar(f.z, f.last) + '<span class="tr-read mono is-hint">over the curve: the step, its epoch, the value there</span></figcaption>' +
      '<div class="tr-layers">' + boxes + "</div>" +
      '<div class="tr-plot"><svg viewBox="0 0 ' + CW + " " + H + '" preserveAspectRatio="none">' + grid + events + ticks + paths + dots +
      '<line class="cur" x1="-10" x2="-10" y1="0" y2="' + H + '"/></svg>' + scales + '</div><p class="tr-say">' + esc(tr(f.m[2])) + "</p></figure>";
  }
  // HERESY 2657b, 2664: what a key lights among the shown curves: a box's curve and its scale; a value in the scale rows (its key a scale's), the
  // curves drawn in that scale (the cards share the memory's one) and the scale; nothing lit, null
  function hotOf(shown, key) {
    var its = shown.filter(function (it) { return it.key === key; }), o = null;
    if (!its.length) its = shown.filter(function (it) { return it.scale === key; });
    its.forEach(function (it) { o = o || {}; o[it.key] = o[it.scale] = 1; });
    return o;
  }
  function lightLayer(fig, key) {                         // HERESY 2657b, 2664: a box's or a value's curve and its values lit, the rest dimmed; no key, all as drawn
    var hot = key ? hotOf((state.multi || {})[fig.dataset.key] || [], key) : null;
    state.hot = hot ? { fig: fig.dataset.key, key: key } : null;
    fig.classList.toggle("has-hot", !!hot);
    Array.prototype.forEach.call(fig.querySelectorAll("[data-k]"), function (el) { el.classList.toggle("is-hot", !!hot && !!hot[el.dataset.k]); });
  }
  function unlight() { var f = state.hot && document.querySelector('#trRunPane .tr-combined[data-key="' + state.hot.fig + '"]'); if (f) lightLayer(f, null); else state.hot = null; }
  function combinedRead(g, r, step) {                     // HERESY 2623, 2657: every shown curve of a multigraph at the step, as it is drawn
    var parts = [], at = null;
    ((state.multi || {})[g.dataset.key] || []).forEach(function (it) {
      var p = it.pts.reduce(function (b, q) { return Math.abs(q[0] - step) < Math.abs(b[0] - step) ? q : b; }, it.pts[0]);
      if (at == null) at = p[0];
      parts.push(it.read + " " + valOf(it, p[1]));
    });
    if (at == null) return;
    var xx = (CW * (at - +g.dataset.x0) / (+g.dataset.x1 - +g.dataset.x0)).toFixed(1), line = g.querySelector("line.cur");
    line.setAttribute("x1", xx); line.setAttribute("x2", xx);
    var rd = g.querySelector(".tr-read"); rd.classList.remove("is-hint");
    rd.textContent = "step " + at + (r.tracks ? " · " + epAt(r, at) : "") + " · " + parts.join(" · ");   // HERESY 2875
  }
  function chartsHtml(ser, r) {                          // HERESY 2442: the eight, for every run; 2623, 2657: or the two multigraphs
    return state.view === "combined" ? together(ser, r) : CHARTS.map(function (c) { return chart(c[0], ser, r, c[1], c[2]); }).join("");
  }
  function repaintCharts() {                             // HERESY 2943c: the charts alone, the slider in the hand left where it is
    var r = runOf(state.sel), host = document.querySelector("#trRunPane .tr-charts");
    if (r && host) host.innerHTML = chartsHtml(r.series || {}, r);
  }
  // G9-4: a save's preview (lab/save_preview.py) on its chip: its state in the chip's tip, and ▶ beside it once sung (the take from the engine's
  // library, played here; a second click stops it); one not sung says why
  var previewAudio = null, previewOn = "";
  function previewSaid(p) {
    if (!p || !p.status) return "";
    // the verifier of 04.12: why it was not sung in the page's language (the lab's sentence and its one value, p.said), not the lab's English
    var why = Array.isArray(p.said) && p.said[0] ? tr(String(p.said[0])).replace("{0}", p.said[1] == null ? "" : String(p.said[1])) : p.why || "";
    return p.status === "done" ? "" : p.status === "waiting" ? tr("preview waiting") : p.status === "queued" ? tr("preview queued in the Studio")
      : p.status === "singing" ? tr("preview singing") : why ? tr("preview not sung: {0}").replace("{0}", why) : tr("preview not sung");
  }
  function previewChip(c) {
    var p = c && c.preview;
    if (!p || p.status !== "done" || !p.take) return "";
    var on = previewOn === p.take;
    return '<button type="button" class="coll-chip tr-prev' + (on ? " is-on" : "") + '" data-prev="' + esc(p.take) + '" aria-label="' + esc(tr("Play this save's preview")) + '" data-tip="' + esc(tr("Play this save's preview")) + '">' + (on ? "\u25a0" : "\u25b6") + "</button>";
  }
  function previewPlay(take) {
    if (previewAudio && previewOn === take) { previewAudio.pause(); previewOn = ""; return paintRun(); }
    if (!previewAudio) { previewAudio = new Audio(); previewAudio.addEventListener("ended", function () { previewOn = ""; paintRun(); }); }
    previewOn = take;
    previewAudio.src = "/library/listen?name=" + encodeURIComponent(take);
    var go = previewAudio.play();
    if (go && go.catch) go.catch(function (e) { previewOn = ""; paintRun(); toast(tr("The preview did not play: {0}").replace("{0}", e.message || String(e)), true); });
    paintRun();
  }
  function paintRun() {
    var el = $("trRunPane"), r = runOf(state.sel);
    if (!r && state.reading && state.sel) { el.innerHTML = window.HeresyWait ? window.HeresyWait.panel(tr("Reading the runs…")) : '<p class="row-hint tr-empty">' + esc(tr("Reading the runs…")) + "</p>"; return; }   // HERESY 3105   // 2726: its page not in yet
    if (!r) { el.innerHTML = '<p class="row-hint">No run chosen: pick one in the column on the right, or start one in step 3.</p>'; return; }
    var o = r.options || {}, ser = r.series || {}, live = isLive(r);
    var cks = (r.checkpoints || []).slice().sort(function (a, b) {        // by step; the run's final file after its last numbered one
      return (a.step || 0) - (b.step || 0) || (/_\d{6,}\.safetensors$/.test(b.file) ? 1 : 0) - (/_\d{6,}\.safetensors$/.test(a.file) ? 1 : 0);
    });
    var pct = r.steps ? 100 * stepOf(r) / r.steps : 0, took = tookOf(r, live);
    var ar = ser.ar_ce ? ser.ar_ce.last : r.ar_ce, memo = ar != null && ar < 0.3;
    var bytes = cks.reduce(function (s, c) { return s + (c.bytes || 0); }, 0);
    var tile = function (k, v, hint, wide) { return '<div class="tr-tile' + (wide ? " tr-tile-wide" : "") + '"' + (hint ? ' data-tip="' + esc(hint) + '"' : "") + "><span>" + k + "</span><b>" + v + "</b></div>"; };
    var pick = cks.filter(function (c) { return c.file === state.epoch; })[0], cand = candidates(r);
    el.innerHTML =
      '<div class="tr-rhead"><div class="tr-rname"><b translate="no">' + esc(r.name) + '</b><span class="tag tr-st is-' + esc(r.status) + '">' + esc(r.status) + "</span>" +
        (r.kind ? '<span class="tag">' + esc(r.kind) + "</span>" : "") + '<span class="tag">' + (engineOf(r) === "ruach" ? "Ruach trainer" : r.plugin ? esc(r.engine_label || r.plugin) : "AI-Toolkit") + "</span>" +
        (r.archived ? '<span class="tag">archived</span>' : "") + "</div>" +
        '<div class="tr-racts"><select class="tr-cmp" id="trCmp" data-hc-pick="1" aria-label="Compare with another run" data-tip="Another run\u2019s curves, dashed, on the same steps">' +
          '<option value="">Compare with\u2026</option>' + runs().filter(function (x) { return x.name !== r.name && x.series && x.series.flow; })
            .sort(function (x, y) { return (y.dataset === r.dataset) - (x.dataset === r.dataset); })
            .map(function (x) { return '<option value="' + esc(x.name) + '"' + (x.name === state.cmp ? " selected" : "") + ">" + esc(x.name) + (x.dataset === r.dataset ? " \u00b7 same set" : "") + "</option>"; }).join("") + "</select>" +
          (r.status === "running" ? '<button type="button" class="btn ghost small" data-act="pause" data-run="' + esc(r.name) + '" data-tip="' + esc(tr("Pause: the run saves what it has learned and waits; Resume goes on from that save, with the same set, knobs and cards.")) + '">' + esc(tr("Pause")) + "</button>" : "") +   // HERESY 1659
          (r.status === "paused" ? '<button type="button" class="btn ghost small" data-act="resume" data-run="' + esc(r.name) + '" data-tip="' + esc(tr("Resume: the run goes on from its last save, with the same set, knobs and cards.")) + '">' + esc(tr("Resume")) + "</button>" : "") +
          (live ? '<button type="button" class="btn ghost small danger" data-act="stop" data-run="' + esc(r.name) + '">Stop</button>' : "") +
          '<button type="button" class="btn ghost small tr-hico" data-act="log" data-run="' + esc(r.name) + '" aria-label="The log" data-tip="The log">' + ZI("scroll-text", "The log") + "</button>" +   // HERESY 2572   // HERESY 1167
          // HERESY 2943c: the curves' smoothing, as TensorBoard's
          '<label class="tr-smooth" data-tip="' + esc(tr(SMOOTH_TIP)) + '"><span>' + esc(tr("Smoothing")) + '</span><input type="range" id="trSmooth" min="0" max="0.99" step="0.01" value="' + smoothK() +
            '" aria-label="' + esc(tr("Smoothing")) + '"><b class="mono" id="trSmoothV">' + smoothK().toFixed(2) + "</b></label>" +
          // HERESY 1299 (Viktor: «выстраивать в одну колонку оба блока живого графа»): the face shows what a click makes
          '<button type="button" class="btn ghost small tr-stack" data-stack aria-pressed="' + (state.view !== "side") + '" data-tip="' +   // HERESY 2623: three views
            esc(tr(VIEWS[state.view][1])) + '" aria-label="' + esc(tr(VIEWS[state.view][1])) + '">' +
            (window.HeresyIcons ? window.HeresyIcons.ui(VIEWS[state.view][2]) : "") + "</button>" +
          '<button type="button" class="btn ghost small tr-hico" data-menu="' + esc(r.name) + '" aria-label="More" data-tip="More">' + ZI("ellipsis", "\u22ef") + "</button></div></div>" +
      nowLine(r) +   // HERESY 2875
      (r.note ? '<p class="row-hint tr-note' + (nowLine(r) ? " is-old" : "") + '" translate="no" data-tip-own="1" data-tip="' + esc(r.note) + '">' + (nowLine(r) ? '<em>' + esc(tr("Its note from its start")) + ":</em> " : "") + esc(r.note) + "</p>" : "") +
      '<div class="tr-prog' + (live ? " is-live" : "") + '"><div class="tr-pbar"><i style="width:' + pct.toFixed(1) + '%"></i></div>' +
        '<span class="mono">' + pct.toFixed(1) + " % · step " + stepOf(r) + " / " + (r.steps || "?") + (r.tracks ? " · " + tr("epoch {0}").replace("{0}", epOf(r, stepOf(r)).replace(/^e/, "")) : "") + "</span></div>" +   // HERESY 2875
      '<div class="tr-tiles">' +
        tile("speed", spsOf(live ? r : null, ser) ? spsOf(live ? r : null, ser) + " s/step" : "—") +   // HERESY 2878
        (tookEst(r, live) ? tile("took", "≈ " + span(tookEst(r, live)), tr("About: its logged steps at its measured speed; the time of its earlier sittings was not recorded (a run of before 2.0.7)"))   // HERESY 2347
          : tile(live ? "running" : "took", span(r.elapsed_s != null && live ? r.elapsed_s : took))) +
        tile("left", live && r.eta_s != null ? span(r.eta_s) : "—") +
        tile("flow now", ser.flow ? ser.flow.last.toFixed(3) : "—", "the sound half's loss, averaged over the last 25 steps") +
        tile("ar_ce now", ar != null ? Number(ar).toFixed(3) : "—", "the music half's loss, averaged over the last 25 steps") +
        tile("ar_kl now", ser.ar_kl ? ser.ar_kl.last.toFixed(4) : "—", "how far the music half has moved from the base model") +
        // HERESY 2875: the whole run's peak (all its sittings), and now (each card's highest of the last 25 steps), so a sitting is not read off an old one
        tile("VRAM peak", r.vram_peak_mb ? tr("{0} GB").replace("{0}", (r.vram_peak_mb / 1024).toFixed(1)) + (vramNow(ser) ? " · " + tr("now") + " " + tr("{0} GB").replace("{0}", vramNow(ser).toFixed(1)) : "") : "—",
          vramNow(ser) ? "the highest over the whole run, all its sittings; now: the highest of each card over the last 25 steps" : "the card's peak while it ran") +
        tile("GPU", r.gpus && r.gpus.length > 1 ? esc(procs(r.gpus)) : r.gpu != null ? esc(procs(r.gpu)) : "—") +   // HERESY 2733: GPU0+1+2, XPU0   // HERESY 1631
        // HERESY 1736: the held-out best (1497), its epoch
        (r.val && r.val.best && r.val.best.flow != null ? tile("held-out best", Number(r.val.best.flow).toFixed(4) + (r.tracks && r.val.best.step ? " · e" + epochSaid(ep0(r) + r.val.best.step / r.tracks) : ""),
          "The sound half's loss on " + ((r.val.held_out || []).length || 16) + " tracks it never trains on, measured at each save: the lowest so far, and the epoch it came at", true) : "") +   // HERESY 1833: two tiles wide
      "</div>" +
      (memo ? '<p class="tr-err">ar_ce ' + Number(ar).toFixed(3) + ": the music half is learning the songs by heart; an earlier epoch may be the better adapter.</p>" : "") +
      (ser.error ? '<p class="tr-err">' + esc(ser.error) + "</p>" : "") + (r.error ? '<p class="tr-err">' + esc(r.error) + "</p>" : "") +
      '<div class="tr-charts' + (state.view === "stacked" ? " is-stacked" : state.view === "combined" ? " is-combined" : "") + '">' + chartsHtml(ser, r) + "</div>" +
      // HERESY 3113: «Trends», under the curves (a plugin's card with its table lays itself above this row)
      '<div class="tr-trow"><button type="button" class="btn ghost small tr-trends" data-trends data-tip="' + esc(tr(TT_TIP)) + '">' + ZI("trending-down", "") + "<span>" + esc(tr("Trends")) + "</span></button></div>" +
      (cks.length || (r.gone || []).length ? '<div class="tr-epochs"><div class="tr-ehead"><span class="label">Epochs · ' + cks.length + " saved · " + gb(bytes) + "</span>" +
          ((r.gone || []).length ? '<span class="tr-gone-n">' + r.gone.length + " deleted from disk</span>" : "") +   // HERESY 1816
          // HERESY 1817: choosing saves to delete, one by one; none for a protected or a running run
          (r.protected ? '<span class="tag tr-lock" data-tip="' + esc(tr(LOCK_TIP)) + '">🔒 protected</span>'
            : live ? "" : pickOn(r) ? (function () {
              var ch = cks.filter(function (c) { return state.pick.files[c.file]; }), bb = ch.reduce(function (s, c) { return s + (c.bytes || 0); }, 0);
              return '<span class="tr-pickbar"><button type="button" class="btn small danger" data-pickgo' + (ch.length ? "" : " disabled") + ">" + esc(tr("Delete {0} chosen · {1}").replace("{0}", ch.length).replace("{1}", gb(bb))) + "</button>" +
                '<button type="button" class="btn ghost small" data-pickoff>Cancel</button></span>';
            })() : '<button type="button" class="btn ghost small tr-pickon" data-pickon>Choose saves to delete…</button>') +
          (r.no_adapter ? '<span class="row-hint">' + esc(tr("Its saves are weights of their own, not adapters: a click says what one is, a right-click gives its file")) + ' \u00b7 <span class="tr-key-cand"></span> ' + esc(tr("the held-out best")) : '<span class="row-hint">a click: into the Musician’s LoRAs or out of them; a right-click: its file \u00b7 <span class="tr-key-cand"></span>' + (heldOutBest(r) ? " worth hearing first, by the held-out tracks (the ear decides) \u00b7 \u2713 in loras/" : " worth hearing first, read off the curves (a guess: the ear decides) \u00b7 \u2713 in loras/")) + "</span></div>" +   // HERESY 1736
        // HERESY 1816: the saves no longer on disk, struck through in the same row, by step
        '<div class="tr-echips">' + cks.concat((r.gone || []).map(function (g) { return { gone: true, step: g.step, epoch: g.epoch }; })).sort(function (a, b) {
          return (a.step || 0) - (b.step || 0) || (a.gone ? -1 : 0) - (b.gone ? -1 : 0);
        }).map(function (c) {
          if (c.gone) return '<span class="coll-chip is-gone" data-tip="' + esc([tr("step " + c.step), tr("deleted from disk")].join(" · ")) + '">' + (c.epoch != null ? "e" + epochSaid(c.epoch) : tr("step " + c.step)) + "</span>";
          var why = cand[c.file];
          return '<button type="button" class="coll-chip' + (c.lora ? " is-in" : "") + (why ? " is-cand" : "") + (c.file === state.epoch ? " is-on" : "") + (pickOn(r) && state.pick.files[c.file] ? " is-pick" : "") + '" data-epoch="' + esc(c.file) + '" data-tip="' + esc([tr("step " + c.step), when(c.saved), c.lora ? tr("in loras/") : "", why ? tr("worth hearing first: " + why) : "", previewSaid(c.preview)].filter(Boolean).join(" · ")) + '">' + (c.epoch != null ? "e" + epochSaid(c.epoch) : "final") + (c.lora ? " ✓" : "") + "</button>" + previewChip(c);   // G9-4
        }).join("") + "</div>" +
        "</div>" : "") +
      '<div class="tr-facts"><div class="tr-facts-head">What it was given</div><div class="tr-fgrid">' + givenGrid(r) + "</div></div>";   // HERESY 1833: open always; 2960: drawn by givenGrid
    // HERESY 2572 (the UIX audit, item 88): the run to compare with in the Studio's picker (51 runs: its Find); a choice made in a list opened before the
    // card was drawn again still counts (the select it came from is no longer in the room, so its change is taken here)
    var cmp = $("trCmp");
    if (cmp && window.HeresyChoices) {
      window.HeresyChoices.enhance(cmp);
      cmp.addEventListener("change", function () { if (!cmp.isConnected) { state.cmp = cmp.value; paintRun(); } });
    }
  }
  // HERESY 2960: what a run was given, the Telemetry's and step 3's page alike
  function givenGrid(r) {
    var o = r.options || {}, ser = r.series || {};
    return (r.facts ? factsOf(r) :                         // HERESY 2321: a plugin's run says its own
        "<span><em>set</em> <span translate=\"no\">" + esc(r.dataset) + "</span>" + (r.tracks ? " · <span>" + r.tracks + " tracks</span>" : "") + "</span>" +   // HERESY 1166
        "<span><em>rank</em> " + esc(o.rank) + " · lr " + esc(o.lr) + "</span>" +
        (+o.lr_tail_epochs > 0 ? "<span><em>fade</em> " + esc(tr("the last {0} epochs to {1} %").replace("{0}", o.lr_tail_epochs).replace("{1}", Math.round((+o.lr_tail_floor || 0) * 100))) + "</span>" : "") +   // HERESY 1752
        (o.lr_curve && ((o.lr_curve.ar || []).length || (o.lr_curve.nar || []).length) ? "<span class=\"tr-lrcurve\"><em>LR curve</em> <span translate=\"no\">" + esc([["AR", o.lr_curve.ar], ["NAR", o.lr_curve.nar]].filter(function (c) { return (c[1] || []).length; }).map(function (c) { return c[0] + " " + lrCurveSay(c[1]); }).join("; ")) + "</span></span>" : "") +   // G9-2
        "<span><em>music half</em> AR " + esc(o.ar_loss_weight) + " · KL " + esc(o.ar_kl_weight) + " · <span>speed ×" + esc(o.ar_lr_multiplier) + "</span></span>" +
        "<span><em>mode</em> <span>" + esc(o.cot) + "</span> · " + esc(o.quant) + (o.do_separation ? " · <span>separated</span>" : "") + "</span>" +
        "<span><em>window</em> " + Math.round((o.train_window_frames || 0) / 25) + " s</span>" +
        (guardSaid(o) ? "<span><em>guard</em> " + esc(guardSaid(o)) + "</span>" : "")) +   // HERESY 1832
        (ser.vram_cards ? "<span><em>VRAM peaks</em> " + Object.keys(ser.vram_cards).map(function (k) {
          var c = ser.vram_cards[k], card = (r.gpus || [])[+k];
          return procs(card != null ? card : k) + " " + esc(tr("{0} GB at step {1}").replace("{0}", c.gb).replace("{1}", c.step));
        }).join(" · ") + "</span>" : "") +
        "<span><em>started</em> " + esc(when(r.first_started || r.started)) + "</span>" +
        (r.first_started && r.first_started !== r.started ? "<span><em>resumed</em> " + esc(when(r.started)) + "</span>" : "");   // HERESY 2209
  }
  // the reading under the cursor: the step, its epoch and each chart's value there (HERESY 2442: each card's on the memory chart; an empty
  // chart says nothing)
  function readout(e) {
    var fig = e.target.closest(".tr-chart"), r = runOf(state.sel);
    if (!fig || !r || fig.classList.contains("is-empty")) return;
    // HERESY 2653: the plot's own svg; the caption's zoom icons are svgs too (since 13.11), and the first of them is 14 px wide
    var svg = fig.querySelector(".tr-plot svg"), box = svg && svg.getBoundingClientRect();
    if (!box || !box.width) return;
    var f = Math.max(0, Math.min(1, (e.clientX - box.left) / box.width)), step = +fig.dataset.x0 + f * (+fig.dataset.x1 - +fig.dataset.x0);   // HERESY 1855: in view
    var near = function (cc) { return cc.reduce(function (b, p) { return Math.abs(p[0] - step) < Math.abs(b[0] - step) ? p : b; }, cc[0]); };
    Array.prototype.forEach.call(document.querySelectorAll("#trRunPane .tr-chart:not(.is-empty)"), function (g) {
      if (g.classList.contains("tr-combined")) return combinedRead(g, r, step);   // HERESY 2623, 2657: both multigraphs
      var ls = curvesOf(r.series || {}, g.dataset.key);
      if (!ls.length) return;
      var pt = near(ls[0].s.curve), line = g.querySelector("line.cur");
      var xx = (600 * (pt[0] - +g.dataset.x0) / (+g.dataset.x1 - +g.dataset.x0)).toFixed(1);   // HERESY 1855
      line.setAttribute("x1", xx); line.setAttribute("x2", xx);
      var val;
      if (ls.length > 1 || g.dataset.key === "vram") val = ls.map(function (l) { return (l.name || cardName(r, l.k)) + " " + fmtV(near(l.s.curve)[1]); }).join(" · ");
      else if (PLAIN[g.dataset.key]) val = fmtV(pt[1]);
      else { var avg = smoothed(ls[0].s.curve, r).filter(function (p) { return p[0] === pt[0]; })[0]; val = fmtV(pt[1]) + (avg ? " (avg " + fmtV(avg[1]) + ")" : ""); }   // HERESY 2943c
      var rd = g.querySelector(".tr-read");
      rd.classList.remove("is-hint");
      rd.textContent = "step " + pt[0] + (r.tracks ? " · " + epAt(r, pt[0]) : "") + " · " + val;   // HERESY 2875
    });
  }
  function publish(file) {
    var r = runOf(state.sel);
    api("/train/publish", { name: r.name, file: file }).then(function (d) { toast("In loras/: " + d.lora + " — ready in the Musician"); load(); }).catch(function (e) { toast(e.message, true); });
  }
  function unpublish(lora) {                        // HERESY 1496: OUT in the epoch's question is the word; no second one
    var r = runOf(state.sel);
    api("/train/unpublish", { name: r.name, lora: lora }).then(function () { toast(lora + " is out of loras/"); load(); }).catch(function (e) { toast(e.message, true); });
  }
  // HERESY 1496 (Viktor 16.10.2026: «Предлагаю вообще убрать тот блок, и по клику на эпоху выводить модальное диалоговое окно с опциями действий -
  // IN/OUT/Cancel»): an epoch's click asks what to do with it; its file to download by a right-click
  function epochOf(file) { var r = runOf(state.sel); return r ? (r.checkpoints || []).filter(function (k) { return k.file === file; })[0] : null; }
  function epochAsk(file) {
    var r = runOf(state.sel), c = epochOf(file);
    if (!r || !c) return;
    if (r.no_adapter) return window.HeresyDialog.confirm((c.epoch != null ? tr("Epoch " + epochSaid(c.epoch)) : tr("The final file")) + " \u00b7 " + r.name + "\n\n" +   // HERESY 2321
      [tr("step " + c.step), when(c.saved), gb(c.bytes)].filter(Boolean).join(" \u00b7 ") + "\n" + "training/" + r.name + "/" + c.file + "\n\n" +
      tr("Weights of their own, not an adapter: a LoRA on them is the Studio's trainer with this save as its Base.") + (candidates(r)[file] ? "\n" + tr("worth hearing first: " + candidates(r)[file]) : ""), { ok: tr("Close") });
    var why = candidates(r)[file], as = c.lora ? c.lora.split("/").pop().replace(/\.safetensors$/, "") : "";
    window.HeresyDialog.confirm((c.epoch != null ? tr("Epoch " + epochSaid(c.epoch)) : tr("The final file")) + " \u00b7 " + r.name + "\n\n" +
      [tr("step " + c.step), when(c.saved), gb(c.bytes)].filter(Boolean).join(" \u00b7 ") + "\n" +
      (c.lora ? tr("In loras/ now, in the Musician as " + as + ".") : tr("Not in loras/ now.")) + (why ? "\n" + tr("worth hearing first: " + why) : ""),
      { ok: tr("IN: into loras/"), alt: tr("OUT: out of loras/"), cancel: tr("Cancel") }).then(function (a) {
      if (a === true) {
        if (c.lora) return toast(tr("Already in loras/ as " + as));
        if (c.epoch == null) return toast(tr("The final file goes into loras/ by its epoch: pick the last one"), true);
        publish(file);
      } else if (a === "alt") {
        if (!c.lora) return toast(tr("Not in loras/: nothing to take out"));
        unpublish(c.lora.split("/").pop());
      }
    });
  }

  // ------------------------------------------------------------------ 1 Material
  function paintRaw() {
    var d = state.data;
    $("trRaw").innerHTML = d.raw.length ? d.raw.map(function (r) {
      return '<button type="button" class="tr-pick' + (state.raw === r.name ? " is-on" : "") + '" data-raw="' + esc(r.name) + '"><b translate="no">' + esc(r.name) + "</b><span>" +   // HERESY 1166
        "<span>" + r.tracks + " tracks</span> · <span>" + gb(r.bytes) + "</span>" + (r.captions ? " · <span>" + r.captions + " captions</span>" : "") +
        (voiceShort(r.voice) ? ' · <span translate="no">' + sexIcon(r.voice) + esc(voiceShort(r.voice)) + "</span>" : "") + "</span></button>";   // HERESY 1169, 1314
    }).join("") : '<p class="row-hint">No folder yet: drop one above, or put it into <code>datasets/raw/</code> by hand and press Reload.</p>';   // HERESY 3564
  }
  function pickRaw(name) {
    var kept = (rawOf(name) || {}).voice;                 // HERESY 1169: a sex said before is said again
    state.raw = name; state.voiceMode = null; state.voiceSex = kept && kept.voice_by === "given" ? kept.voice : "";
    paintRaw(); paintPills(); paintVoice();
    $("trTracks").innerHTML = '<p class="row-hint">Reading the folder…</p>';
    return api("/train/scan?name=" + encodeURIComponent(name)).then(function (d) {
      state.rows = d.tracks.map(function (t) {
        return { file: t.file, seconds: t.seconds, include: (t.seconds || 0) >= 30 || !!t.style, style: t.style || "", lyrics: t.lyrics || "", from: t.lyrics_from || "", hints: t.hints || [] };
      });
      $("trSetName").value = plainName(name);
      paintTracks(); paintPills(); paintVoice();
    }).catch(function (e) { $("trTracks").innerHTML = '<p class="tr-warn">' + esc(e.message) + "</p>"; });
  }
  function paintTracks() {
    var n = state.rows.filter(function (r) { return r.include; }).length, secs = state.rows.reduce(function (s, r) { return s + (r.include ? r.seconds || 0 : 0); }, 0);
    $("trTracksNote").textContent = state.rows.length ? n + " of " + state.rows.length + " in · " + clock(secs) + " · " + state.rows.filter(function (r) { return r.include && r.lyrics; }).length + " with lyrics" : "";
    $("trTracks").innerHTML = state.rows.map(function (r, i) {
      var long = (r.seconds || 0) > 360, short = (r.seconds || 0) < 30;
      return '<div class="tr-track' + (r.include ? "" : " is-out") + '"><label class="tr-in"><input type="checkbox" data-in="' + i + '"' + (r.include ? " checked" : "") + " /></label>" +
        '<div class="tr-tbody"><div class="tr-thead"><span class="tr-file">' + esc(r.file) + '</span><span class="tr-sec' + (long || short ? " is-bad" : "") + '">' + clock(r.seconds) +
        (long ? " · long: the music half trains on the whole song" : short ? " · under 0:30" : "") + (r.lyrics ? "" : " · no lyrics") + '</span><button type="button" class="btn ghost small" data-lyr="' + i + '">' + (r.lyrics ? "Lyrics ✓" : "Lyrics") + "</button></div>" +
        '<div class="tr-edit" data-edit="' + i + '" hidden>' + (r.from ? '<span class="row-hint">lyrics from ' + esc(r.from) + (r.hints.length ? " · hints (not in the caption): " + esc(r.hints.join(" · ")) : "") + "</span>" : "") +
        '<input type="text" data-style="' + i + '" value="' + esc(r.style) + '" placeholder="a style of its own (empty: the shared one)" />' +
        '<textarea rows="8" data-lyrics="' + i + '" placeholder="[Verse]\nthe lyrics exactly as sung (empty for an instrumental)">' + esc(r.lyrics) + "</textarea></div></div></div>";
    }).join("");
  }

  // ------------------------------------------------------------------ 1b The voice
  // HERESY 1169 (Viktor 05.10.2026: «Ты можешь у Тренера прикрутить… что определяет тип голоса? Мужской или женский,
  // регистр? Нам не нужны Имена человеков, а нужны именно их тональности»): the picked folder's voice by measure
  // (lab/voice_kind.py, pYIN over up to twelve tracks). On speech: male or female and the register, and a name for the set
  // made of them, as the published voice adapters are named (voice-ru-m-baritenor-117: the language of the lyrics, the
  // middle pitch in Hz last). On singing: the range sung, the voice left to the ear. Kept beside the songs, shown on the
  // folder and beside the sets made from it. A draft by measure: the ear decides.
  function rawOf(name) { return ((state.data && state.data.raw) || []).filter(function (r) { return r.name === name; })[0] || null; }
  // HERESY 1314 (Viktor 10.10.2026: «♂ и ♀ сделай как svg — текстовые снова дают проблему со сдвигом»): male and female drawn
  // (Lucide's mars and venus, as the Creator's), the text signs sat off the line; in words where only text goes (a toast)
  function sexIcon(v) {
    var n = v && v.voice === "male" ? "mars" : v && v.voice === "female" ? "venus" : "";
    return n && window.HeresyIcons ? window.HeresyIcons.ui(n, "tr-sex") : "";
  }
  function voiceShort(v, words) {
    if (!v || v.error || !v.median_hz) return "";
    var known = v.voice === "male" || v.voice === "female", sex = known ? (words ? v.voice + " " : "") : "? ";
    if (v.mode === "sung") return sex + "sung " + (v.low || "") + "–" + (v.high || "");
    return sex + (v.register || "?") + " · " + Math.round(v.median_hz) + " Hz";
  }
  function voiceLang() {   // the lyrics' letters: Cyrillic is ru, Latin en
    var cy = 0, la = 0;
    state.rows.forEach(function (r) { var t = r.lyrics || ""; cy += (t.match(/[а-яёіїєґў]/gi) || []).length; la += (t.match(/[a-z]/gi) || []).length; });
    return cy > la * 2 ? "ru" : la > cy * 2 ? "en" : "";
  }
  function voiceName(v) {
    if (!v || v.mode === "sung" || !v.register || (v.voice !== "male" && v.voice !== "female")) return "";
    var l = voiceLang();
    return "voice-" + (l ? l + "-" : "") + (v.voice === "female" ? "f" : "m") + "-" + v.register + "-" + Math.round(v.median_hz);
  }
  function sungGuess() { return state.rows.some(function (r) { return /^\s*\[(verse|chorus|bridge|intro|outro|pre-chorus)/im.test(r.lyrics || ""); }); }
  function voiceMode() { var v = (rawOf(state.raw) || {}).voice; return state.voiceMode || (v && v.mode) || (sungGuess() ? "sung" : "speech"); }
  function paintVoice() {
    var el = $("trVoice"), v = (rawOf(state.raw) || {}).voice, j = state.voiceJob && state.voiceJob.name === state.raw ? state.voiceJob : null;
    el.hidden = !state.raw;
    if (!state.raw) return;
    var mode = voiceMode(), name = voiceName(v), running = !!j && j.status === "running", say;
    if (running) say = '<span class="row-hint">measuring the pitch of up to twelve tracks, twenty seconds of each…</span>';
    else if (j && j.status === "failed") say = '<span class="tr-warn">' + esc(j.error || "the measure failed") + "</span>";
    else if (!v || !v.median_hz) say = '<span class="row-hint">not measured yet</span>';
    else if (v.mode === "sung") say = "<b>" + esc(v.voice === "uncertain" ? "a voice the pitch alone does not name" : v.voice) + "</b> <span>· sung " + esc(v.low) + "–" + esc(v.high) +
      ", the middle " + esc(v.mid) + " (" + Math.round(v.median_hz) + " Hz)</span>";
    else if (v.voice === "uncertain") say = "<b>" + Math.round(v.median_hz) + " Hz</b> <span>· a low woman (" + esc(v.register_if_female) + ") or a high man (" +
      esc(v.register_if_male) + "): say which, and measure again</span>";
    else say = "<b>" + esc(v.voice) + " · " + esc(v.register) + "</b> <span>· speaking at " + Math.round(v.median_hz) + " Hz" + (v.mid ? " (" + esc(v.mid) + ")" : "") + ", most of it " +
      Math.round(v.p10_hz) + "–" + Math.round(v.p90_hz) + " Hz</span>" + (v.voice_by === "given" ? ' <span class="row-hint">(male or female as you said)</span>' : "");
    el.innerHTML = '<span class="tr-voice-cap">Voice</span>' + say + '<span class="spacer"></span>' +
      '<span class="tr-voice-opts" role="group" aria-label="What the folder holds">' + [["speech", "speech"], ["sung", "singing"]].map(function (m) {
        return '<button type="button" class="btn ghost small tr-chip' + (mode === m[0] ? " is-on" : "") + '" data-voice-mode="' + m[0] + '" aria-pressed="' + (mode === m[0]) + '">' + m[1] + "</button>";
      }).join("") + "</span>" +
      '<span class="tr-voice-opts" role="group" aria-label="Male or female">' + [["", "by pitch"], ["male", sexIcon({ voice: "male" }) || "male"], ["female", sexIcon({ voice: "female" }) || "female"]].map(function (s) {   // HERESY 1314: drawn
        return '<button type="button" class="btn ghost small tr-chip' + (s[0] ? " tr-chip-sex" : "") + ((state.voiceSex || "") === s[0] ? " is-on" : "") + '" data-voice-sex="' + s[0] + '" aria-pressed="' + ((state.voiceSex || "") === s[0]) + '"' +
          (s[0] ? ' aria-label="' + s[0] + '" data-tip="' + (s[0] === "male" ? "A male voice: the register named among the male ones" : "A female voice: the register named among the female ones") + '"' : "") + ">" + s[1] + "</button>";
      }).join("") + "</span>" +
      '<button type="button" class="btn ghost small" data-voice-go' + (running ? " disabled" : "") + ' data-tip="The pitch of the voiced moments, measured on this computer (pYIN); about half a minute">' +
      (v && v.median_hz ? "Measure again" : "Measure the voice") + "</button>" +
      (name ? '<button type="button" class="btn ghost small" data-voice-name="' + esc(name) + '" data-tip="The set named by its voice, as the published voice adapters are: no person\'s name">Name the set ' + esc(name) + "</button>" : "");
  }
  function measureVoice() {
    var name = state.raw;
    state.voiceJob = { name: name, status: "running" };
    paintVoice();
    api("/train/voice", { name: name, voice: state.voiceSex || "", mode: voiceMode() }).then(function poll() {
      return api("/train/voice?name=" + encodeURIComponent(name)).then(function (j) {
        if (j.status === "running") return new Promise(function (ok) { setTimeout(ok, 1500); }).then(poll);
        state.voiceJob = { name: name, status: j.status, error: j.error };
        var r = rawOf(name);
        if (r && j.kept) r.voice = j.kept;
        paintRaw(); paintSets();
        if (state.raw === name) paintVoice();
        if (j.status === "done") toast("The voice of " + name + ": " + voiceShort(j.kept, true));   // HERESY 1314: in words
        else toast(j.error || "The measure failed", true);
      });
    }).catch(function (e) { state.voiceJob = { name: name, status: "failed", error: e.message }; paintVoice(); });
  }

  // HERESY 2093 (Viktor 05.11.2026: «Давай вообще удалим … Слишком много услужливости. У нас есть гайды по тренеру… Ничего по стартовым датасетам не даём»): the ready sets
  // (HERESY 1100, 2078) are gone; the Material step reads one's own folders in datasets/raw/

  // ------------------------------------------------------------------ 2 The set
  function makeSet() {
    if (!state.raw) { showPane("raw"); return toast("Pick a raw folder first", true); }
    var style = $("trStyle").value.trim(), trigger = $("trTrigger").value.trim();
    if (!style) return toast("Write the shared style line: what is heard, in the words you will generate with", true);
    var name = nameOf("trSetName");
    if (!name) return;
    var tracks = state.rows.map(function (r) { return { file: r.file, include: r.include, style: r.style ? (trigger ? trigger + ", " : "") + r.style : "", lyrics: r.lyrics }; });
    // HERESY 3574: a set of this name is not moved aside unasked
    var there = ((state.data && state.data.prepared) || []).filter(function (p) { return p.name === name; })[0];
    var may = there ? confirmBox(tr("A set named {0} is there already: {1} tracks from {2}.").replace("{0}", function () { return name; }).replace("{1}", there.tracks).replace("{2}", function () { return there.from || "?"; }) + "\n\n" +
      tr("Make it again? The old one steps aside whole, out of this list."), { ok: "Make it again" }) : Promise.resolve(true);
    may.then(function (yes) { if (yes) go(); });
    function go() {
    $("trMake").disabled = true;
    api("/train/prepare", { from: state.raw, name: name, style: (trigger ? trigger + ", " : "") + style, tracks: tracks, replace: !!there }).then(function () {
      (function poll() {
        api("/train/prepare?name=" + encodeURIComponent(name)).then(function (j) {
          $("trMakeState").textContent = j.status === "running" ? "making… " + j.done + " / " + j.total : j.status === "done" ? "made: datasets/prepared/" + name : "failed: " + (j.error || "");
          if (j.status === "running") return setTimeout(poll, 1500);
          $("trMake").disabled = false;
          if (j.status === "done") { state.set = name; keep("yue2.trSet", name); toast("The set " + name + " is made"); load().then(function () { showPane("train"); }); }
        }).catch(function (e) { $("trMake").disabled = false; $("trMakeState").textContent = "failed: " + e.message; toast(e.message, true); });   // HERESY 3463: a lab restarted mid-set
      })();
    }).catch(function (e) { $("trMake").disabled = false; toast(e.message, true); });
    }
  }

  // ------------------------------------------------------------------ 3 Train
  function paintSets() {
    var d = state.data;
    if (state.set && !(d.prepared || []).some(function (p) { return p.name === state.set; })) state.set = "";
    $("trSets").innerHTML = d.prepared.length ? d.prepared.map(function (p) {
      return '<label class="tr-setpick' + (p.name === state.set ? " is-on" : "") + '"><input type="radio" name="trSet" value="' + esc(p.name) + '"' + (p.name === state.set ? " checked" : "") + ' /><b translate="no">' + esc(p.name) + "</b><span>" +   // HERESY 1166
        "<span>" + p.tracks + " tracks</span> · <span>" + clock(p.seconds) + "</span> · <span>from</span> <span translate=\"no\">" + esc(p.from) + "</span> · <span>" + esc(p.made) + "</span>" +
        (voiceShort((rawOf(p.from) || {}).voice) ? ' · <span translate="no">' + sexIcon(rawOf(p.from).voice) + esc(voiceShort(rawOf(p.from).voice)) + "</span>" : "") + "</span></label>";   // HERESY 1169, 1314
    }).join("") : '<p class="row-hint">No set made yet: step 2.</p>';
    // HERESY 2359: a set keeps the transcriber its sheets were written by; a set with none yet gets SheetSage2 with bf16 angles (picked
    // once a set, so a choice made after stays until another set is picked)
    var picked = (d.prepared || []).filter(function (p) { return p.name === state.set; })[0];
    if (picked && state.transcriberFor !== picked.name && $("tr_transcriber")) {
      state.transcriberFor = picked.name;
      var own = picked.sheets_by || "sheetsage2-bf16";
      if ($("tr_transcriber").querySelector('option[value="' + own + '"]')) $("tr_transcriber").value = own;
      // HERESY 2377: Standard (exact angles) left the page; a set whose sheets it wrote shows it, read-only, and keeps it
      $("tr_transcriber").disabled = own === "sheetsage2";
    }
  }
  function setKind(k) {
    state.kind = k;
    Array.prototype.forEach.call(document.querySelectorAll("#trKinds [data-kind]"), function (b) { b.classList.toggle("is-on", b.dataset.kind === k); });
    var o = KINDS[k].o;
    Object.keys(o).forEach(function (key) { var el = $("tr_" + key); if (el) el.value = o[key]; });
    $("trKindSay").textContent = KINDS[k].say;
    paintPills();
  }
  // HERESY 1076: the VRAM gate on measured peaks only; HERESY 1086: a peak counts for its own trainer only
  function gate() {
    var d = state.data;
    if (!d) return;
    var ext = extOf($("tr_engine").value);
    if (ext) {                                          // HERESY 2321: a plugin's trainer says for itself what it needs
      $("trRun").disabled = !!ext.error;
      $("trRunSay").innerHTML = ext.error ? '<span class="tr-err">' + esc(ext.error) + "</span>" : esc(tr(ext.say || ""));
      return;
    }
    var on46 = ($("tr_base") ? $("tr_base").value : "") === "YuE2-RS-FTW-4.6B";   // G9-5: the 4.6B's peaks apart from the 28-layer models' (theirs as before)
    var quant = on46 ? "bf16" : $("tr_quant").value, engine = $("tr_engine").value, gbm = function (mb) { return (mb / 1024).toFixed(1) + " GB"; };   // HERESY 3281: the 4.6B trains in bf16
    var measured = (d.runs || []).filter(function (r) { return r.vram_peak_mb > 0 && r.options; });
    var same = measured.filter(function (r) { return r.options.quant === quant && engineOf(r) === engine && (String(r.options.base || "") === "YuE2-RS-FTW-4.6B") === on46; });
    var need = same.reduce(function (m, r) { return Math.max(m, r.vram_peak_mb); }, 0);
    var cards = Array.isArray(d.gpus) ? d.gpus : [], big = cards.reduce(function (m, c) { return c.total_mb > m.total_mb ? c : m; }, { total_mb: 0 });
    var free = cards.filter(function (c) { return need && c.free_mb >= need; });
    var shut = need && big.total_mb && big.total_mb < need, say;
    $("trRun").disabled = !!shut;
    // HERESY 1166: each sentence translated whole where it is made
    if (!Array.isArray(d.gpus)) say = '<span class="tr-err">' + esc(tr(d.gpus && d.gpus.error || "the cards could not be read")) + "</span>";
    else if (shut) say = '<span class="tr-err">' + esc(tr(quant + " needed " + gbm(need) + " on one card (measured); the largest here has " + gbm(big.total_mb) + ".")) + "</span>";   // HERESY 3354: never «choose int8 weights»: int8 takes the same memory on the card
    else if (need) say = esc(tr(quant + " · " + gbm(need) + " at the peak (measured).")) + " " + esc(free.length ? tr("Free enough now: " + free.map(function (c) { return procs(c.index); }).join(", ")) : tr("No card has that free now (" + cards.map(function (c) { return "GPU" + c.index + " " + gbm(c.free_mb); }).join(", ") + ")"));
    else say = esc(tr(quant + " · not measured yet for this trainer: the first run measures its peak"));
    $("trRunSay").innerHTML = say;
  }
  function engineKnobs() {
    // HERESY 1420 (Viktor: «Режим можно выбрать только с AI-Toolkit. Это твоя недоработка в коде?»): Mode is the Studio's own trainer's
    // too (Direct, Full, Melody); HERESY 1422: and Separate (AI-Toolkit left the Studio: the Studio's own is the only trainer)
    $("tr_cot").disabled = false; $("tr_sep").disabled = false;
    // HERESY 2321: a plugin's trainer shows its own knobs in place of the adapter's; the Base only when a plugin offers one
    var ext = extOf($("tr_engine").value), knobs = $("trKnobs"), bases = $("tr_base") ? $("tr_base").options.length : 0;
    Array.prototype.forEach.call(knobs.children, function (el) {
      if (el.querySelector("#trRunName, #tr_engine")) return;
      el.hidden = !!ext || (el.id === "trBaseField" && bases < 2) || (el.contains($("tr_transcriber")) && $("tr_cot").value === "off");   // HERESY 2359: Direct writes no sheets
    });
    // HERESY 3539 (a first start with «Sing now» has no transcriber): Full and Melody write a sheet from every song, so without it the line says so, with
    // the button that fetches it here; it was the start that refused, naming files
    var lackT = !ext && $("tr_cot").value !== "off" && window.RuachTranscriber && window.RuachTranscriber.lack ? window.RuachTranscriber.lack() : "", missT = $("trScoreMiss");
    if (!missT) { missT = document.createElement("div"); missT.id = "trScoreMiss"; missT.className = "tr-warn"; knobs.insertAdjacentElement("afterend", missT); }
    missT.hidden = !lackT;
    if (window.HeresyWeights && window.HeresyWeights.packSay) window.HeresyWeights.packSay(missT, lackT, "transcriber");
    if ($("trKinds")) $("trKinds").parentNode.hidden = !!ext;
    var box = $("trExtKnobs");
    if (!box) { box = document.createElement("div"); box.id = "trExtKnobs"; box.className = "tr-knobs"; knobs.insertAdjacentElement("afterend", box); }
    box.hidden = !ext;
    var sig = ext ? ext.id + JSON.stringify(ext.fields || []) : "";
    if (ext && box.dataset.sig !== sig) {
      var was = {};                                       // what was typed stays when the fields come again (a new save in Start from)
      Array.prototype.forEach.call(box.querySelectorAll("[data-ext]"), function (el) { was[el.dataset.ext] = el.type === "checkbox" ? el.checked : el.value; });
      box.innerHTML = (ext.fields || []).map(extField).join("");
      box.dataset.sig = sig;
      Array.prototype.forEach.call(box.querySelectorAll("[data-ext]"), function (el) {
        var v = was[el.dataset.ext];
        if (v === undefined) return;
        if (el.type === "checkbox") el.checked = !!v;
        else if (el.tagName !== "SELECT" || el.querySelector('option[value="' + CSS.escape(String(v)) + '"]')) el.value = v;
      });
    }
  }
  // HERESY 2321 (Viktor 10.11.2026: «Тренер должен уметь прямо из Студии работать с этими весами, и все LoRA адаптеры»): the trainers a plugin brings
  // (lab/training.py: plugin_trainers), beside the Studio's own; their knobs from their own fields, their bases offered for a LoRA
  function engines() { return (state.data && state.data.engines) || []; }
  function extOf(id) { return id && id !== "ruach" ? engines().filter(function (e) { return e.id === id; })[0] || null : null; }
  function extField(f) {
    var id = "trx_" + f.key, tip = f.tip ? ' data-tip="' + esc(tr(f.tip)) + '"' : "", lab = '<span class="label">' + esc(tr(f.label || f.key)) + "</span>";
    if (f.type === "select") return '<label class="field' + (f.key === "init" ? " tr-wide" : "") + '"' + tip + ">" + lab + '<select id="' + esc(id) + '" data-ext="' + esc(f.key) + '">' +
      (f.options || []).map(function (o) { return '<option value="' + esc(o[0]) + '"' + (String(o[0]) === String(f.default) ? " selected" : "") + ">" + esc(tr(o[1])) + "</option>"; }).join("") + "</select></label>";
    if (f.type === "check") return '<label class="check"' + tip + '><input type="checkbox" id="' + esc(id) + '" data-ext="' + esc(f.key) + '"' + (f.default ? " checked" : "") + " /> <span>" + esc(tr(f.label || f.key)) + "</span></label>";
    return '<label class="field"' + tip + ">" + lab + '<input type="' + (f.type === "number" ? "number" : "text") + '" id="' + esc(id) + '" data-ext="' + esc(f.key) + '"' +
      ["min", "max", "step"].map(function (k) { return f[k] != null ? " " + k + '="' + esc(f[k]) + '"' : ""; }).join("") + ' value="' + esc(f.default == null ? "" : f.default) + '" /></label>';
  }
  function paintEngines() {
    var sel = $("tr_engine"), want = sel.value || recall("yue2.trEngine") || "ruach";
    var opts = [["ruach", "Ruach Studio"]].concat(engines().map(function (e) { return [e.id, e.label + (e.error ? " (" + tr("unavailable") + ")" : "")]; }));
    if (sel.dataset.sig !== JSON.stringify(opts)) {
      sel.innerHTML = opts.map(function (o) { return '<option value="' + esc(o[0]) + '">' + esc(o[1]) + "</option>"; }).join("");
      sel.dataset.sig = JSON.stringify(opts);
      sel.value = opts.some(function (o) { return o[0] === want; }) ? want : "ruach";
    }
    var bases = [];
    // G9-5: the Studio's own bases, said when their trainer file is not here. HERESY 3281 (Viktor 04.12.2026: «База у Тренера по умолчанию - 4.6B»): the
    // 4.6B first and the default, chosen even when its file is not here (the room says so, with its fetch: never the 3B in its place), then YuE2 3B by its name
    ((state.data && state.data.bases) || []).forEach(function (b) {
      bases.push([b.id, b.id === B3 ? tr("YuE2 3B, the Studio's own") : b.here ? tr("{0}, the Studio's default model").replace("{0}", b.label) : tr("{0}: its trainer weights are not here").replace("{0}", b.label)]);
    });
    if (!bases.some(function (b) { return b[0] === B3; })) bases.push([B3, tr("YuE2 3B, the Studio's own")]);
    engines().forEach(function (e) { (e.bases || []).forEach(function (b) { bases.push(["plugin:" + e.id + ":" + b.id, b.label]); }); });
    if (!$("trBaseField")) {
      $("tr_engine").closest("label").insertAdjacentHTML("afterend", '<label class="field" id="trBaseField" data-tip="' + esc(tr("The weights the adapter learns on: YuE2-RS-FTW-4.6B, the Studio's default model (its trainer weights from Engine → Models), YuE2 3B, the Studio's own (Base weights says which file), or a model a plugin's trainer made. An adapter is used on the weights it learnt on.")) + '"><span class="label">' + esc(tr("Base")) + '</span><select id="tr_base"></select></label>');
      $("tr_base").addEventListener("change", function () { keep("yue2.trBase", this.value); paintQuant(); if (state.data) { warn(); gate(); } });   // HERESY 3281: the 4.6B's lack said
    }
    var bs = $("tr_base");
    if (bs.dataset.sig !== JSON.stringify(bases)) {
      var b0 = bs.value || recall("yue2.trBaseRemember") || recall("yue2.trBase") || B46;   // HERESY 3281: a remembered base, the last chosen, else the 4.6B
      bs.innerHTML = bases.map(function (b) { return '<option value="' + esc(b[0]) + '">' + esc(b[1]) + "</option>"; }).join("");
      bs.dataset.sig = JSON.stringify(bases);
      bs.value = bases.some(function (b) { return b[0] === b0; }) ? b0 : bases.some(function (b) { return b[0] === B46; }) ? B46 : bases[0][0];
    }
    paintQuant();
    engineKnobs();
  }
  function factsOf(r) {
    return (r.facts || []).map(function (f) { return "<span><em>" + esc(tr(f[0])) + "</em> " + esc(f[1]) + "</span>"; }).join("") +
      // HERESY 2876: a live run's command line as its unit runs it (the flags a resume took are only there), its paths short
      (r.cmdline && r.cmdline.length ? '<span class="tr-cmd"><em>' + esc(tr("runs as")) + '</em> <code translate="no">' + esc(r.cmdline.slice(1).join(" ").replace(/\/home\/[^ ]*?\/Ruach_Studio\//g, "")) + "</code></span>" : "");
  }
  // HERESY 3281 (Viktor 04.12.2026: «База у Тренера по умолчанию - 4.6B. Но лучше прикрутить диалоговое окно.»): the Studio's two bases, the 4.6B the
  // default. When a run of the Studio's own trainer starts with both offered, the Studio's dialog asks on which: each its why and what it took at the peak on
  // this machine (the gate's measured peaks), «Remember my choice» kept as yue2.trBaseRemember (Engine → Defaults → The Trainer's base asks again)
  function baseRow(id) { return ((state.data && state.data.bases) || []).filter(function (b) { return b.id === id; })[0] || null; }
  function baseHere(id) {
    var b = baseRow(id), own = (state.data && state.data.own) || {};
    return b ? !!b.here : id === B3 ? !!(own.bf16 || own.int8) : false;
  }
  function paintQuant() {                              // Base weights is the 3B's: the 4.6B and a plugin's base train in bf16
    var bs = $("tr_base"), q = $("tr_quant");
    if (bs && q) q.disabled = !!bs.value && bs.value !== B3;
  }
  function peakOf(base, quant) {
    var on46 = base === B46;
    return ((state.data && state.data.runs) || []).filter(function (r) {
      return r.vram_peak_mb > 0 && r.options && r.options.quant === quant && engineOf(r) === "ruach" && (String(r.options.base || "") === B46) === on46;
    }).reduce(function (m, r) { return Math.max(m, r.vram_peak_mb); }, 0);
  }
  function baseMemSaid(base) {
    var q = base === B46 ? "bf16" : $("tr_quant").value, need = peakOf(base, q), gbm = function (mb) { return (mb / 1024).toFixed(1) + " GB"; };
    var cards = Array.isArray(state.data && state.data.gpus) ? state.data.gpus : [], big = cards.reduce(function (m, c) { return Math.max(m, c.total_mb || 0); }, 0);
    return (need ? tr("{0}: {1} at the peak on this machine (measured)").replace("{0}", q).replace("{1}", gbm(need)) : tr("{0}: not measured on this machine yet, the first run measures its peak").replace("{0}", q)) +
      (big ? "; " + tr("the largest card here has {0}").replace("{0}", gbm(big)) : "") + ".";
  }
  // HERESY 3491: said before a run starts: whether the set's longest song fits the largest card given to training whole (the lab's count, bases[].song:
  // MiB at the start, MiB a minute), or how much of one does; "" when the lab does not say, for a plugin's base, and for a run whose music half learns nothing
  function songSaid(spec, set, roles) {
    var row = baseRow(spec.base), p = ((state.data && state.data.prepared) || []).filter(function (x) { return x.name === set; })[0];
    if (!row || !row.song || !p || !p.longest || !(spec.ar_loss_weight > 0)) return "";
    var given = (Array.isArray(state.data.gpus) ? state.data.gpus : []).filter(function (c) { return !roles || !roles.train || roles.train.indexOf(c.index) >= 0; });
    var big = given.reduce(function (m, c) { return Math.max(m, c.total_mb || 0); }, 0), nar = spec.rank || 32, ar = Math.max(4, Math.floor(nar / 2));
    if (!big) return "";
    var mins = (big - 600 - Math.max(0, ar + nar - 48) * 16 * (row.layers || 28) / 28 - row.song[0]) / row.song[1];   // 600: what a card never gives; 16 min: the model's own reach
    if (spec.cot && spec.cot !== "off") mins /= 1.5;     // HERESY 3497: Full and Melody read the sheet beside the song (the lab's SHEET_ROOM)
    var clock = Math.floor(p.longest / 60) + ":" + ("0" + Math.round(p.longest % 60)).slice(-2);
    if (p.longest / 60 <= mins) return tr("The longest song of the set, {0}, fits the card whole.").replace("{0}", clock);
    return tr("The largest card takes in a song of about {0} min whole on this base; of the set's longest, {1}, the music half hears the first part, as much as fits.").replace("{0}", Math.max(0, Math.min(16, Math.floor(mins)))).replace("{1}", clock);
  }
  function askBase() {
    var cur = $("tr_base").value, keepIt = false;
    var items = [[B46, tr("The Studio's default model (38 layers): an adapter learnt on it sings on the model the Studio sings with.")],
                 [B3, tr("For adapters meant for YuE2-3B and its merges (28 layers), and for a card smaller than the 4.6B needs.")]];
    var pick = items.some(function (it) { return it[0] === cur && baseHere(it[0]); }) ? cur : null;   // a base not here is never chosen for you
    var html = '<div class="tr-bask" role="radiogroup" aria-label="' + esc(tr("Base")) + '">' + items.map(function (it) {
      var here = baseHere(it[0]);
      return '<div class="tr-bask-row"><button type="button" role="radio" class="tr-bask-opt" data-base="' + esc(it[0]) + '" aria-checked="false"' + (here ? "" : " disabled") + ">" +
        '<span class="tr-bask-name"><b translate="no">' + esc(it[0]) + "</b>" + (it[0] === B46 ? " <em>" + esc(tr("the default, recommended")) + "</em>" : "") + "</span>" +
        '<span class="tr-bask-why">' + esc(it[1]) + '</span><span class="tr-bask-mem">' + esc(baseMemSaid(it[0])) + "</span></button>" +
        (here ? "" : '<p class="tr-warn"><span class="pack-say">' + esc(tr("Its trainer weights are not here: Engine → Models fetches them.")) + "</span> " +
          (window.HeresyWeights ? window.HeresyWeights.packButton("trainer", it[0] === B46 ? "ftw-bf16" : $("tr_quant").value) : "") + "</p>") + "</div>";
    }).join("") + "</div>" +
      '<label class="check tr-bask-keep"><input type="checkbox" class="tr-bask-remember" /> <span>' + esc(tr("Remember my choice")) + "</span></label>" +
      '<p class="row-hint">' + esc(tr("Remembered, a run starts on it without asking; Base among the knobs still changes it for one run, and Engine → Defaults → The Trainer's base asks again.")) + "</p>";
    return window.HeresyDialog.confirm(tr("On which base to train?"), { html: html, ok: "Choose this base", cls: "tr-bask-box", onBox: function (back, done) {
      var yes = back.querySelector(".hd-yes");
      function paint() {
        Array.prototype.forEach.call(back.querySelectorAll(".tr-bask-opt"), function (b) { var on = b.dataset.base === pick; b.classList.toggle("is-on", on); b.setAttribute("aria-checked", on ? "true" : "false"); });
        if (yes) yes.disabled = !pick;
      }
      back.addEventListener("click", function (e) {
        var b = e.target.closest(".tr-bask-opt");
        if (b && !b.disabled) { pick = b.dataset.base; paint(); }
        if (e.target.closest("button[data-pack]")) done(false);   // Engine → Models opens at the base's row (heresy-weights.js); this dialog closes
      });
      back.querySelector(".tr-bask-remember").addEventListener("change", function () { keepIt = this.checked; });
      paint();
    } }).then(function (ok) {
      if (!ok || !pick) return null;
      $("tr_base").value = pick; keep("yue2.trBase", pick);
      if (keepIt) keep("yue2.trBaseRemember", pick);
      paintQuant(); warn(); gate();
      return pick;
    });
  }
  function startExt(set, ext) {
    var spec = { dataset: set, name: nameOf("trRunName", set + "-" + ext.id), engine: ext.id };
    if (!spec.name) return;
    Array.prototype.forEach.call(document.querySelectorAll("#trExtKnobs [data-ext]"), function (el) {
      spec[el.dataset.ext] = el.type === "checkbox" ? el.checked : el.type === "number" ? parseFloat(el.value) : el.value;
    });
    var again = runOf(spec.name);
    if (again && isLive(again)) return toast(tr("{0} is running now").replace("{0}", spec.name), true);
    if (again && engineOf(again) !== ext.id) return toast("A run named " + spec.name + " is there already: give this one its own name", true);
    var said = (ext.fields || []).map(function (f) {
      var v = spec[f.key];
      if (f.type === "select") { var o = (f.options || []).filter(function (x) { return String(x[0]) === String(v); })[0]; v = o ? tr(o[1]) : v; }
      return tr(f.label || f.key) + ": " + (v === "" || v == null ? "\u2014" : v);
    }).join("\n");
    return confirmBox(tr("Train " + spec.name + "?") + "\n\n" + ext.label + " \u00b7 " + set + (again ? "\n" + tr("A run of this name goes on from its last save, with these knobs.") : "") + "\n\n" + said + (ext.confirm ? "\n\n" + tr(ext.confirm) : ""), { ok: "Start training" })
      .then(function (ok) {
        if (!ok) return;
        keep("yue2.trEngine", ext.id);
        return api("/train/run", spec).then(function () { toast("Training " + spec.name); state.sel = spec.name; keep("yue2.trRun", spec.name); state.newRun = false; return load().then(function () { showPane("run"); }); });
      }).catch(function (e) { toast(e.message, true); });
  }
  // HERESY 1631: the cards asked last time, kept in this browser
  (function () { var c = $("tr_cards"), v = recall("yue2.trCards"); if (c && v && c.querySelector('option[value="' + v + '"]')) c.value = v; })();
  // HERESY 1832: 1815's meter and guard as a run was given them, in words (its confirmation, its card)
  function guardSaid(o) {
    var said = [];
    if (o.vram_meter) said.push(tr("each card's VRAM measured"));
    if (+o.ar_cap_tokens > 0) said.push(tr("over {0} AR tokens a track trains Direct").replace("{0}", +o.ar_cap_tokens));
    if (o.long_off_card0) said.push(tr("the shortest tracks to the first card"));
    return said.join(", ");
  }
  // G9-2 (PLAN, Заказы 16.11.2026: «кривая LR по точкам «эпоха → LR» отдельно для AR и NAR, между точками плавно, сторож держит каждое значение
  // в 1e-6…1e-4»): a half's field «0:5e-5, 2:1e-5» as the lab takes it, [[epoch, lr], …] sorted, or a refusal in words (the lab's guard says the same)
  function lrCurveOf(text, half) {
    var parts = String(text || "").split(/[,;]/).map(function (x) { return x.trim(); }).filter(Boolean), out = [], seen = {};
    for (var i = 0; i < parts.length; i++) {
      var m = /^([0-9]*\.?[0-9]+)\s*:\s*([0-9]*\.?[0-9]+(?:e[-+]?[0-9]+)?)$/i.exec(parts[i]);
      if (!m) return { error: tr("LR curve, {0}: «{1}» is not epoch:rate (for example 0:1e-4, 2:5e-5).").replace("{0}", half).replace("{1}", parts[i]) };
      var e = parseFloat(m[1]), r = parseFloat(m[2]);
      if (!(e >= 0 && e <= 1000)) return { error: tr("LR curve, {0}: epoch {1} is outside 0…1000.").replace("{0}", half).replace("{1}", m[1]) };
      if (!(r >= 1e-6 * (1 - 1e-9) && r <= 1e-4 * (1 + 1e-9))) return { error: tr("LR curve, {0}: the rate at epoch {1} is outside 1e-6…1e-4.").replace("{0}", half).replace("{1}", m[1]) };
      if (seen[e]) return { error: tr("LR curve, {0}: epoch {1} twice.").replace("{0}", half).replace("{1}", m[1]) };
      seen[e] = 1; out.push([e, r]);
    }
    if (out.length > 32) return { error: tr("LR curve, {0}: at most 32 points.").replace("{0}", half) };
    return { points: out.sort(function (a, b) { return a[0] - b[0]; }) };
  }
  function lrCurveSay(pts) {                             // «0→5e-5 · 2→1e-5», as the trainer's log says it
    return (pts || []).map(function (p) { return (+p[0]) + "\u2192" + (+p[1]).toExponential(0).replace("e-0", "e-").replace("e+0", "e+"); }).join(" \u00b7 ");
  }
  function lrCurveText(pts) { return (pts || []).map(function (p) { return (+p[0]) + ":" + (+p[1]); }).join(", "); }
  function startRun(asked) {
    var set = state.set;
    if (!set) return toast("Pick a set (made in step 2)", true);
    var ext = extOf($("tr_engine").value);
    if (ext) return startExt(set, ext);                 // HERESY 2321
    var spec = { dataset: set, name: nameOf("trRunName", set + "-" + state.kind), kind: state.kind, engine: $("tr_engine").value };
    if (!spec.name) return;
    ["save_epochs", "rank", "lr", "ar_loss_weight", "ar_kl_weight", "ar_lr_multiplier"].forEach(function (k) { spec[k] = parseFloat($("tr_" + k).value); });
    // HERESY 1752: the rate's fade over the run's last epochs, down to a per cent of itself (the lab and the trainer take it as a share)
    spec.lr_tail_epochs = Math.max(0, parseFloat($("tr_lr_tail_epochs") && $("tr_lr_tail_epochs").value) || 0);
    spec.lr_tail_floor = Math.max(0, Math.min(100, parseFloat($("tr_lr_tail_floor") && $("tr_lr_tail_floor").value) || 0)) / 100;
    var cAr = lrCurveOf($("tr_lr_curve_ar") && $("tr_lr_curve_ar").value, "AR"), cNar = lrCurveOf($("tr_lr_curve_nar") && $("tr_lr_curve_nar").value, "NAR");   // G9-2
    if (cAr.error || cNar.error) return toast(cAr.error || cNar.error, true);
    if (cAr.points.length || cNar.points.length) spec.lr_curve = { ar: cAr.points, nar: cNar.points };
    // the verifier of 04.12: at AR speed 0 the AR stays still and its curve is not used (the trainer's rule), so the confirmation says that, not the curve
    var arStill = !(spec.ar_lr_multiplier > 0) && cAr.points.length > 0;
    var curveSaid = spec.lr_curve ? [["AR", arStill ? [] : cAr.points], ["NAR", cNar.points]].filter(function (c) { return c[1].length; }).map(function (c) { return c[0] + " " + lrCurveSay(c[1]); }).join("; ") : "";
    spec.cot = $("tr_cot").value; spec.quant = $("tr_quant").value; spec.do_separation = $("tr_sep").checked;
    spec.transcriber = $("tr_transcriber") ? $("tr_transcriber").value : "";   // HERESY 2328: the sheets' transcriber (2359: none said, the set's own)
    var baseSel = $("tr_base"), baseSaid = "";            // HERESY 2321: a plugin's base, bf16 always
    if (baseSel && baseSel.value) { spec.base = baseSel.value; if (spec.base !== B3) spec.quant = "bf16"; baseSaid = baseSel.options[baseSel.selectedIndex] ? baseSel.options[baseSel.selectedIndex].textContent : spec.base; }   // HERESY 3281: the 3B by its name, at the quant asked
    spec.cards = Math.max(1, parseInt($("tr_cards") && $("tr_cards").value, 10) || 1);   // HERESY 1631
    spec.vram_meter = !!($("tr_vram_meter") && $("tr_vram_meter").checked);   // HERESY 1832: 1815's meter and guard
    if ($("tr_preview_saves") && $("tr_preview_saves").checked) spec.preview_saves = true;   // G9-4: off, the run is sent as before
    spec.long_off_card0 = !!($("tr_long_off_card0") && $("tr_long_off_card0").checked);
    spec.ar_cap_tokens = Math.max(0, Math.min(65536, parseInt($("tr_ar_cap_tokens") && $("tr_ar_cap_tokens").value, 10) || 0));
    var guard = guardSaid(spec);
    keep("yue2.trCards", String(spec.cards));
    if ($("tr_plateau") && $("tr_plateau").checked) { spec.val_fraction = 0.02; spec.patience = 3; }   // HERESY 1622: the plateau, then the sound half alone
    if (runOf(spec.name)) return toast("A run named " + spec.name + " is there already: give this one its own name", true);
    // HERESY 3281: «На какой базе учить?» when both of the Studio's bases are offered and no choice is remembered; then this start again, on the base chosen
    if (asked !== true && (spec.base === B46 || spec.base === B3) && baseRow(B46) && !recall("yue2.trBaseRemember")) return askBase().then(function (b) { if (b) startRun(true); });
    if (spec.base === B46 && !baseHere(B46)) return toast(tr(LACK46), true);   // its trainer file not here: said, with its fetch in the room, never the 3B in its place
    var tracks = ((state.data.prepared || []).filter(function (p) { return p.name === set; })[0] || {}).tracks || 1;
    var ep = Math.max(1, parseInt($("tr_epochs").value, 10) || 1);   // HERESY 1410: epochs asked, the steps the set's tracks times them
    spec.steps = ep * tracks;
    // HERESY 1091: said when the run may take the Studio's own card (synthesis then waits while it trains)
    api("/gpus").catch(function (e) { return { failed: e.message || String(e) }; }).then(function (g) {   // HERESY 2339: unread is not «not shared»
      var shared = g && g.roles && g.roles.train.indexOf(g.roles.studio) >= 0;
      // HERESY 1166: its sentences translated each where they are made
      return confirmBox(tr("Train " + spec.name + "?") + "\n\n" + tr(ep * tracks + " steps (" + ep + " epochs of " + tracks + " tracks) on " + set + ", rank " + spec.rank + ", AR weight " + spec.ar_loss_weight + ", " + spec.quant + " weights, " +
        (spec.engine === "ruach" ? "the Studio’s trainer" : "AI-Toolkit") + "; a checkpoint every " + (spec.save_epochs > 1 ? spec.save_epochs + " epochs" : "epoch") + ", all kept.") + " " +
        tr("It takes a GPU of its own for hours" + (spec.engine === "ruach" ? "; a set without its latent cache gets one first (a second or two a track)." : "; the first run also fetches Comfy-Org’s YuE2 weights.")) +
        (g && g.failed ? "\n\n" + tr("The cards' roles could not be read ({0}): whether training may take the Studio's own card is not known").replace("{0}", g.failed) : "") +   // HERESY 2339
        (shared ? "\n\n" + tr("Training may take GPU" + g.roles.studio + ", the Studio’s own card: if it does, synthesis waits until the run ends (Engine → GPUs gives training another card).") : "") +
        (spec.cards > 1 ? "\n\n" + tr("On {0} cards at once: each learns its own songs, their lessons averaged every step.").replace("{0}", spec.cards) : "") +
        (spec.lr_tail_epochs > 0 ? "\n\n" + tr("The learning rate fades over the last {0} epochs to {1} % of itself.").replace("{0}", spec.lr_tail_epochs).replace("{1}", Math.round(spec.lr_tail_floor * 100)) : "") +
        (curveSaid ? "\n\n" + tr("The learning rate follows its curve: {0}.").replace("{0}", curveSaid) : "") +   // G9-2
        (arStill ? "\n\n" + tr("The AR's LR curve is not used: at AR speed 0 the AR does not learn.") : "") +
        (guard ? "\n\n" + tr("The meter and the guard: {0}.").replace("{0}", guard) : "") +
        (spec.preview_saves ? "\n\n" + tr("Each save sings a 20 s preview through the Studio's queue.") : "") +   // G9-4
        (baseSaid ? "\n\n" + tr("On the base {0}.").replace("{0}", baseSaid) + " " + songSaid(spec, set, g && g.roles) : ""), { ok: "Start training" });   // HERESY 2321   // HERESY 1752   // HERESY 1631   // 1166: "Train" is the step's name
    }).then(function (ok) {
      if (!ok) return;
      return api("/train/run", spec).then(function () { toast("Training " + spec.name); state.sel = spec.name; keep("yue2.trRun", spec.name); state.newRun = false; return load().then(function () { showPane("run"); }); });
    }).catch(function (e) { toast(e.message, true); });
  }

  // ---- HERESY 1078: the listener. Omni hears the chosen set and drafts each track's style; you correct the
  // drafts here; they go into the captions as "trigger, the track's tags. the shared line".
  function listenPanel() {
    var el = $("trListen"), set = state.set;
    if (!el) { el = document.createElement("div"); el.id = "trListen"; el.className = "tr-listen"; $("trSets").insertAdjacentElement("afterend", el); }
    if (!set) { el.innerHTML = ""; el.hidden = true; return; }
    el.hidden = false;
    api("/train/listen?name=" + encodeURIComponent(set)).then(function (d) {
      var ok = d.listeners.filter(function (l) { return l.present && l.fits; }), running = d.status === "running";
      var cap0 = (d.rows[0] && d.rows[0].caption) || "", trig = (cap0.split(",")[0] || "").trim();
      var dot = cap0.indexOf(". "), sharedNow = dot >= 0 ? cap0.slice(dot + 2) : cap0.slice(trig.length).replace(/^,\s*/, "");
      var lines = d.listeners.map(function (l) { return (l.present ? (l.fits ? "✓ " : "– ") : "✗ ") + l.what + " · " + (l.peak_mb / 1024).toFixed(1) + " GB" + (l.present ? (l.fits ? "" : " (no card big enough)") : " (not downloaded)"); });
      el.innerHTML = '<details' + (d.rows.some(function (r) { return r.tags; }) || running ? " open" : "") + '><summary><b>Listener</b> <span class="row-hint">drafts each track’s style from what it hears; a draft, read and correct it</span></summary>' +
        '<div class="tr-bar"><span class="row-hint">' + lines.map(esc).join(" · ") + (d.styles_model ? " · drafts here by " + esc(d.styles_model) : "") + (d.error ? ' <span class="tr-err">' + esc(d.error) + "</span>" : "") + "</span>" +
        '<span class="spacer"></span><button type="button" class="btn ghost small" id="trListenGo"' + (ok.length && !running ? "" : " disabled") + ">" + (running ? "Listening… " + d.done + " / " + d.total : "Listen to " + esc(set)) + "</button></div>" +
        (d.rows.some(function (r) { return r.tags; }) ? '<div class="field-row wrap"><label class="field"><span class="label">Trigger</span><input type="text" id="trLTrigger" value="' + esc(trig) + '" /></label>' +
          '<label class="field grow"><span class="label">Shared line <em>after the track’s tags</em></span><input type="text" id="trLShared" value="' + esc(sharedNow) + '" placeholder="the album’s vibe" /></label></div>' +
          '<div class="tr-ltable">' + d.rows.map(function (r) {
            return '<div class="tr-lrow"><span class="tr-file" title="' + esc(r.file) + '">' + esc(r.stem) + " · " + esc(r.file) + '</span><input type="text" data-ltag="' + esc(r.stem) + '" value="' + esc(r.tags) + '" /></div>';
          }).join("") + '</div><div class="tr-bar"><span class="spacer"></span><button type="button" class="btn primary small" id="trLApply">Write into the captions</button></div>' : "") + "</details>";
      if (running) setTimeout(function () { if (state.set === set) listenPanel(); }, 3000);
    }).catch(function (e) { el.innerHTML = '<p class="tr-err">' + esc(e.message) + "</p>"; });
  }
  function listenGo() {
    var set = state.set;
    confirmBox("Listen to " + set + "?\n\nOmni hears 120 s of every track and drafts its style. Drafts heard before are kept aside (styles.DATE.json); the captions change only when you write them.", { ok: "Listen" })
      .then(function (ok) { if (ok) return api("/train/listen", { dataset: set }).then(function () { toast("Listening to " + set); listenPanel(); }); })
      .catch(function (e) { toast(e.message, true); });
  }
  function listenApply() {
    var set = state.set, tags = {};
    Array.prototype.forEach.call(document.querySelectorAll("[data-ltag]"), function (i) { tags[i.dataset.ltag] = i.value; });
    var trigger = $("trLTrigger").value.trim(), shared = $("trLShared").value.trim();
    confirmBox("Write " + Object.keys(tags).length + " styles into the captions of " + set + "?\n\nEach first line becomes: " + (trigger ? trigger + ", " : "") + "the track’s tags" + (shared ? ". " + shared.slice(0, 80) + (shared.length > 80 ? "…" : "") : "") + "\nThe lyrics stay.", { ok: "Write" })
      .then(function (ok) { if (ok) return api("/train/styles", { dataset: set, trigger: trigger, shared: shared, tags: tags }).then(function (d) { toast(d.captions + " captions written"); listenPanel(); }); })
      .catch(function (e) { toast(e.message, true); });
  }

  // ------------------------------------------------------------------ HERESY 2340: the stereo guard
  // (Viktor 05.11.2026: «Нам нужно убедиться, что мы не убили стерео нашими тренировками… если так, Тренера придётся фиксить и дописывать»): a workspace
  // of probes measured against the base model on the same cards (lab/stereo_guard.py, the measure of 05.11.2026 number for number): each fine-tune,
  // adapter or merge by the side against the middle in four bands and by the panorama's spread; past the first line «narrower», past the second «too
  // narrow». Asked only on Measure (it measures for minutes the first time, then keeps each take's numbers); the lines are a proposal for his ear
  var SG = { res: null, err: "", timer: 0, list: [], ws: "" };
  var SG_KEY = "yue2.trStereoWs", SG_BASE = "yue2.trStereoBase";
  function sgAsk(url) {
    return fetch(url, { priority: "low" }).then(function (r) {
      if (r.status === 404) { var no = new Error(tr("This lab has no stereo guard yet (it was started before the guard came): restart the lab")); no.noGuard = true; throw no; }
      return r.json().then(function (b) { if (!r.ok && r.status !== 202) throw new Error((b && b.error) || "HTTP " + r.status); b.__status = r.status; return b; },
        function () { throw new Error(tr("The lab does not answer: {0}").replace("{0}", "HTTP " + r.status)); });
    });
  }
  function sgSay(t, bad) { var el = $("trSgSay"); if (el) { el.textContent = t || ""; el.classList.toggle("is-bad", !!bad); } }
  function sgMake() {
    var box = $("trStereoPane");
    if (!box || box.dataset.made) return box;
    box.dataset.made = "1";
    box.innerHTML = '<p class="row-hint">' + esc(tr("The stereo of a workspace's probes against the base model on the same cards: a fine-tune, an adapter or a merge that narrows the bass, the air or the panorama shows here.")) + "</p>" +
      '<div class="tr-sg-form"><label class="field" data-tip="' + esc(tr("Its sections too: the probes, sung by each model on the same cards (the Ring's twenty, a probe set)")) + '"><span class="label">' + esc(tr("Workspace")) + '</span><select id="trSgWs" data-hc-pick="1"></select></label>' +
      '<label class="field" data-tip="' + esc(tr("What the others are held against: a stock YuE2 or FTW 4.6B on the same cards, in this workspace or anywhere in the library, the same seed first")) + '"><span class="label">' + esc(tr("Base")) + '</span><select id="trSgBase"><option value="">' + esc(tr("auto: a stock YuE2, else FTW 4.6B")) + "</option></select></label>" +
      '<button type="button" class="btn primary small" id="trSgRun" data-tip="' + esc(tr("Each take measured once (its numbers kept), the takes that came since measured too")) + '">' + esc(tr("Measure")) + "</button>" +
      '<span class="row-hint mono" id="trSgSay" role="status"></span></div><div class="tr-sg-table" id="trSgTable"></div>';
    $("trSgRun").addEventListener("click", function () { sgRun(true); });
    $("trSgWs").addEventListener("change", function () { keep(SG_KEY, this.value); SG.res = null; SG.err = ""; sgPeek(); });
    $("trSgBase").addEventListener("change", function () { keep(SG_BASE, this.value); SG.res = null; SG.err = ""; sgPeek(); });
    return box;
  }
  function sgPaint() {
    if (!sgMake()) return;
    if (!$("trSgWs").options.length) { sgSay(tr("Reading the workspaces…")); if (window.HeresyWait) window.HeresyWait.lead($("trSgSay")); }   // 2892   // the list on its way, said
    var ask = window.ruachCatalog ? window.ruachCatalog() : Promise.reject(new Error(tr("The Librarian is not here")));
    ask.then(function (d) {
      SG.list = (d.workspaces || []).slice();
      // HERESY 2956: the Librarian's tree (its order), each option its emoji and level for the picker's emoji column (heresy-menu.js)
      var Cn = window.HeresyCollection, T = Cn && Cn.wsTree ? Cn.wsTree({ realm: "both" }) : null;
      if (T) { var inT = T.main.concat(T.archived); SG.list = inT.filter(function (w) { return SG.list.indexOf(w) >= 0; }).concat(SG.list.filter(function (w) { return inT.indexOf(w) < 0; })); }
      var sel = $("trSgWs"), was = sel.value || recall(SG_KEY) || "", probe = SG.list.filter(function (w) { return /Ринг|Ring|🧪/.test(w) && w.indexOf(" / ") < 0; })[0] || "";
      sel.innerHTML = SG.list.map(function (w) {
        var f = Cn && Cn.wsFace ? Cn.wsFace(w, true) : null;
        return '<option value="' + esc(w) + '" translate="no"' + (f ? ' data-em="' + esc(f.em) + '" data-label="' + esc(f.label) + '" data-depth="' + (w.split(" / ").length - 1) + '"' + (f.sec ? ' data-sec="1"' : "") : "") + ">" + esc(w) + "</option>";
      }).join("");
      sel.value = SG.list.indexOf(was) >= 0 ? was : probe || SG.list[0] || "";
      sgSay("");                                       // the list came: «Reading…» goes
      sgPeek();
    }, function (e) { sgSay(tr("The workspaces could not be read: {0}").replace("{0}", e.message || String(e)), true); });   // never an empty choice without a word
  }
  function sgQuery(extra) {
    var b = $("trSgBase").value;
    return "/lab/stereo/guard?ws=" + encodeURIComponent($("trSgWs").value) + (b ? "&base=" + encodeURIComponent(b) : "") + (extra || "");
  }
  function sgPeek() {                                // a guard measured already (or measuring) shows as the pane opens; nothing is started here
    if (!$("trSgWs").value) return sgTable();
    sgAsk(sgQuery("&peek=1")).then(sgGot, function (e) { SG.err = e.message || String(e); SG.noGuard = !!e.noGuard; SG.res = null; sgTable(); });
  }
  function sgRun(again) {
    if (!$("trSgWs").value) return;
    clearTimeout(SG.timer);
    $("trSgRun").disabled = true;
    sgAsk(sgQuery(again ? "&again=1" : "")).then(sgGot, function (e) { $("trSgRun").disabled = false; SG.err = e.message || String(e); SG.noGuard = !!e.noGuard; SG.res = null; sgTable(); });
  }
  function sgGot(b) {
    clearTimeout(SG.timer);
    if (b.status === "none") { $("trSgRun").disabled = false; SG.res = null; SG.err = ""; sgSay(""); return sgTable(); }
    if (b.__status === 202 || b.status === "running") {
      $("trSgRun").disabled = true;
      sgSay(tr("Measuring: {0} of {1} takes").replace("{0}", b.done || 0).replace("{1}", b.of || "…"));
      if (document.body.dataset.tab === "train" && state.pane === "stereo") SG.timer = setTimeout(function () { sgRun(false); }, 2000);
      return;
    }
    $("trSgRun").disabled = false;
    if (b.status === "failed") { SG.err = b.error || "failed"; SG.res = null; return sgTable(); }
    SG.err = ""; SG.res = b.result || null;
    var r = SG.res || {};
    sgSay(r.asked != null ? tr("{0} takes, {1} of {2} measured").replace("{0}", r.takes).replace("{1}", r.measured).replace("{2}", r.asked) : "");
    var bs = $("trSgBase"), cur = bs.value || recall(SG_BASE) || "";
    bs.innerHTML = '<option value="">' + esc(tr("auto: a stock YuE2, else FTW 4.6B")) + "</option>" + (r.groups || []).map(function (g) {
      return '<option value="' + esc(g.subject) + '" translate="no">' + esc(g.subject) + "</option>"; }).join("");
    bs.value = (r.groups || []).some(function (g) { return g.subject === cur; }) ? cur : "";
    sgTable();
  }
  function sgCell(g, k, line) {
    var v = (g.delta || {})[k];
    if (v == null) return '<td class="mono tr-sg-none">—</td>';
    var cls = v <= line[k].alarm ? " is-alarm" : v <= line[k].note ? " is-note" : "";
    var shown = Math.abs(v).toFixed(k === "pan" ? 0 : 1), zero = +shown === 0;   // a −0.0 is a 0.0
    return '<td class="mono' + cls + '">' + (zero ? "" : v > 0 ? "+" : "−") + shown + (k === "pan" ? " %" : " dB") + "</td>";
  }
  function sgTable() {
    var t = $("trSgTable"), r = SG.res;
    if (!t) return;
    if (SG.err) { t.innerHTML = '<p class="tr-warn">' + esc(SG.noGuard ? SG.err : tr("The stereo guard failed: {0}").replace("{0}", SG.err)) + "</p>"; return; }
    if (!r) { t.innerHTML = '<p class="row-hint">' + esc(tr("Measure says how each model here sings the stereo against the base.")) + "</p>"; return; }
    var L = r.lines || {}, head = ["What sang it", "Takes", "Pairs", "Bass", "Middle", "High", "Air", "Panorama", ""];
    var failed = [];
    var rows = (r.groups || []).slice().sort(function (a, b) { return (b.is_base ? 1 : 0) - (a.is_base ? 1 : 0); }).map(function (g) {
      (g.failed || []).forEach(function (f) { failed.push(f); });
      if (g.is_base) {
        var a = g.abs || {}, ab = function (k) { return a[k] == null ? "—" : String(a[k].toFixed(1)).replace("-", "−") + " dB"; };
        return '<tr class="is-base"><td translate="no">' + esc(g.subject) + "</td><td class=\"mono\">" + g.takes + '</td><td class="mono">—</td>' +
          ["sm_low", "sm_mid", "sm_high", "sm_air"].map(function (k) { return '<td class="mono tr-sg-abs" data-tip="' + esc(tr("Its own side against its middle")) + '">' + ab(k) + "</td>"; }).join("") +
          '<td class="mono tr-sg-abs">' + (a.ild_spread == null ? "—" : a.ild_spread.toFixed(1) + " dB") + "</td><td>" + esc(tr("the base")) + "</td></tr>";
      }
      var word = tr(g.word || ""), few = g.few ? " · " + tr("few pairs: a hint, not a measure") : "",
        other = g.vae_other ? " · " + tr("decoded by another VAE than the base: the decoder's own stereo is in these numbers") : "";
      return '<tr class="' + (g.word === "too narrow" ? "is-alarm" : g.word === "narrower" ? "is-note" : "") + '"><td translate="no">' + esc(g.subject) + '</td><td class="mono">' + g.takes + "</td>" +
        '<td class="mono" data-tip="' + esc(tr("{0} by the same seed, {1} by the card alone").replace("{0}", g.pairs_seed || 0).replace("{1}", g.pairs_card || 0)) + '">' + (g.pairs || 0) + "</td>" +
        ["low", "mid", "high", "air", "pan"].map(function (k) { return sgCell(g, k, L); }).join("") + "<td>" + esc(word + few + other) + "</td></tr>";
    }).join("");
    var lines = function (w) { return tr("bass {0}, middle {1}, high {2}, air {3} dB, panorama {4} %").replace("{0}", L.low[w]).replace("{1}", L.mid[w]).replace("{2}", L.high[w]).replace("{3}", L.air[w]).replace("{4}", L.pan[w]).replace(/-/g, "−"); };
    t.innerHTML = (r.said ? '<p class="tr-warn">' + esc(tr(r.said)) + "</p>" : "") +
      '<table class="tr-sg"><thead><tr>' + head.map(function (h) { return "<th>" + esc(h ? tr(h) : "") + "</th>"; }).join("") + "</tr></thead><tbody>" + rows + "</tbody></table>" +
      (failed.length ? '<p class="tr-warn">' + esc(tr("{0} takes could not be measured: {1}").replace("{0}", failed.length).replace("{1}", failed[0].error)) + "</p>" : "") +
      '<p class="row-hint">' + esc(tr("The side against the middle, each take against the base on its card (the same seed first); the panorama in % of the base's spread. Below zero is narrower.")) + " " +
      esc(tr("Narrower past {0}; too narrow past {1}. user/stereo-guard.json moves the lines.").replace("{0}", lines("note")).replace("{1}", lines("alarm"))) + "</p>";
  }

  // HERESY 3113 (Viktor 29.11.2026: «В Тренера можешь описать код, который будет просчитывать и измерять тренды? Можно отдельной кнопкой в оверлей с +2pt
  // размером шрифта выводить. Весьма полезно. Там есть у тебя таблица внизу страницы рана, но она сложна для чтения.»): «Trends», under the run's curves (and
  // under the 4.6B's own card with its table, which lays itself there): the run's trends in words and numbers, as the lab reads them off its logs (GET
  // /train/trends, train_trends.py): the held-out measures' way (the first, the best, now), their slope now beside the first stretch's and a verdict, each
  // group the most gained first; a frozen measure said frozen, never a flat trend; the train loss's spread said as the noise between batches; the step, the
  // pace, the end, the gradient norm, the skipped tracks, the rates and the saves. What the run did not log says «not logged». The Studio's dialog frame,
  // its words 2 pt over the page's; ✕, Esc or a click beside it closes; a run that trains is read again each minute while it is open
  var TT_TIP = "The run's trends in words and numbers: the held-out tracks' way and their slope now, the train loss's noise between batches, the pace and the end";
  var TT_TITLE = { flow: "Sound half · flow loss (NAR)", ce: "Music half · ar_ce (AR)", kl: "Music half · KL to the base (ar_kl)" };
  var TT_VERDICT = { improving: ["Still improving", "is-good"], flattening: ["Flattening", "is-flat"], plateau: ["Plateau", "is-flat"], rising: ["Rising", "is-bad"],
    too_few: ["Too few measures", "is-dim"], still: ["Its tower frozen", "is-dim"], away: ["Moving away from the base", "is-flat"],
    back: ["Coming back toward the base", "is-flat"], steady: ["Steady", "is-flat"] };
  var TT_WAY = { warmup: "warming up", rising: "rising", falling: "falling", steady: "steady" };
  var TT = null;
  function ttV(v) { if (v == null || !isFinite(v)) return "—"; var a = Math.abs(v); return a >= 100 ? v.toFixed(1) : a >= 0.001 || a === 0 ? v.toFixed(4) : v.toExponential(2); }
  function ttSign(s) { return String(s).replace(/^-/, "−"); }
  function ttS(v) { if (v == null || !isFinite(v)) return "—"; return (v > 0 ? "+" : v < 0 ? "−" : "") + (v === 0 ? "0" : Math.abs(v).toPrecision(2)); }
  function ttP(v) { if (v == null || !isFinite(v)) return "—"; var a = Math.abs(v); return (v > 0 ? "+" : v < 0 ? "−" : "") + a.toFixed(a < 0.1 ? 3 : 2) + " %"; }
  function ttU(v) { return ttP(v).replace(/^\+/, ""); }   // a share or a distance above: no sign
  function ttLr(v) { return v == null ? "—" : v === 0 ? "0" : ttSign(Number(v).toExponential(2).replace(/\.?0+e/, "e")); }
  // a sentence: its English filled first, then looked up whole (a key's {#0} is matched by the number in its place, and picks the language's plural form)
  function ttF(pat, args) { var s = String(pat); args.forEach(function (a, i) { s = s.split("{#" + i + "}").join(a).split("{" + i + "}").join(a); }); return tr(s); }
  function ttPara(text, cls) { return "<p" + (cls ? ' class="' + cls + '"' : "") + ">" + esc(text) + "</p>"; }
  function ttChip(v) { var x = TT_VERDICT[v] || [v, "is-dim"]; return '<span class="tt-v ' + x[1] + '">' + esc(tr(x[0])) + "</span>"; }
  // a measure's verdict in a sentence: where its best stands against now
  function ttWhy(m, win) {
    if (m.verdict === "rising") return ttF("Climbing over the last {#0} measures, now {1} above its best at step {2}: the run may be learning its set by heart, and an earlier save may be the better one.", [num(m.recent.n), ttU(m.above_best_pct), num(m.best_step)]);
    if (m.best_age === 0) return tr("A new best at the last measure.");
    if (m.verdict === "plateau") return ttF("No new best in the last {#0} measures: the best at step {1}, now {2} above it.", [num(Math.min(win, m.n)), num(m.best_step), ttU(m.above_best_pct)]);
    if (m.best_age === 1) return ttF("Its best one measure back, at step {0}; now {1} above it.", [num(m.best_step), ttU(m.above_best_pct)]);
    return ttF("Its best {#0} measures back, at step {1}; now {2} above it.", [num(m.best_age), num(m.best_step), ttU(m.above_best_pct)]);
  }
  // its slope now (± its standard error) beside the first stretch's, and how much of that pace is left
  function ttSlopes(m) {
    var r = m.recent, s = m.start, out = "";
    if (!r) return ttPara(ttF("Too few measures for a slope: {#0} so far, three are needed.", [num(m.n)]));
    var clear = r.se500 != null && (r.se500 === 0 ? r.per500 !== 0 : Math.abs(r.per500) > 2 * r.se500);
    out += ttPara(ttF("Slope now: {1} ± {2} per 500 steps ({3}), over the last {#0} measures, steps {4}–{5}", [num(r.n), ttS(r.per500), r.se500 == null ? "?" : Math.abs(r.se500).toPrecision(2), ttP(r.pct500), num(r.from), num(r.to)]) +
      ": " + tr(!clear ? "within noise" : r.per500 < 0 ? "clearly down" : "clearly up") + ".");
    if (s) out += ttPara(ttF("At the start: {1} per 500 steps over the first {#0} measures, steps {2}–{3}.", [num(s.n), ttS(s.per500), num(s.from), num(s.to)]) +
      (m.pace != null ? " " + ttF("Now at {0} of that pace.", [ttU(m.pace * 100)]) : ""));
    return out;
  }
  function ttMetric(m, win) {
    var head = '<div class="tt-mh"><b>' + esc(tr(TT_TITLE[m.key] || m.key)) + "</b>", out;
    if (m.frozen) {
      var fz = m.frozen, tw = String(m.tower || "").toUpperCase();
      head += '<span class="tt-v is-dim">' + esc(tr("Frozen, unchanged")) + "</span></div>";
      if (fz.whole) out = fz.since != null ? ttF("Frozen, unchanged: {1} at all {#0} of its measures, its tower ({2}) frozen since step {3}. It says nothing of this run's learning.", [num(fz.evals), ttV(fz.value), tw, num(fz.since)])
        : ttF("Frozen, unchanged: {1} at all {#0} of its measures, its tower ({2}) frozen in this sitting (its rate 0). It says nothing of this run's learning.", [num(fz.evals), ttV(fz.value), tw]);
      else out = ttF("Frozen, unchanged since step {1}: {2} over its last {#0} measures, its tower ({3}) frozen there. Before it: {4} → {5} ({6}).",
        [num(fz.evals), num(fz.since != null ? fz.since : fz.from), ttV(fz.value), tw, ttV((m.before || {}).first), ttV((m.before || {}).now), ttP((m.before || {}).change_pct)]);
      return '<div class="tt-m" data-key="' + esc(m.key) + '" data-frozen="1">' + head + ttPara(out) + "</div>";
    }
    head += ttChip(m.verdict) + "</div>";
    var loss = m.kind === "loss", line = loss ? ttF("{0} → best {1} at step {2} → now {3} ({4})", [ttV(m.first), ttV(m.best), num(m.best_step), ttV(m.now), ttP(m.change_pct)])
      : ttF("{0} → now {1} ({2})", [ttV(m.first), ttV(m.now), m.change_pct != null ? ttP(m.change_pct) : ttS(m.change)]);
    out = '<p class="tt-line" translate="no">' + esc(line) + "</p>";
    if (loss && m.verdict !== "too_few" && m.verdict !== "still") out += ttPara(ttWhy(m, win), m.verdict === "rising" ? "tt-warn" : "");
    if (m.verdict === "still") out += ttPara(ttF("Its tower ({0}) is frozen: it moved {1} over the run, not by its own learning.", [String(m.tower || "").toUpperCase(), ttU(m.range_pct)]));
    if (m.unchanged) out += ttPara(ttF("Unchanged to the last digit: {1} over its last {#0} measures.", [num(m.unchanged.evals), ttV(m.unchanged.value)]));
    out += ttSlopes(m);
    if ((m.groups || []).length) {
      out += '<div class="tt-groups"><p class="tt-sub">' + esc(tr(loss ? "By group, the most gained first" : "By group, the most moved first")) + "</p>" + m.groups.map(function (g) {
        var gl = loss ? ttF("{0} → {1} ({2}), its best {3} at step {4}", [ttV(g.first), ttV(g.now), ttP(g.change_pct), ttV(g.best), num(g.best_step)])
          : ttF("{0} → {1} ({2})", [ttV(g.first), ttV(g.now), g.change_pct != null ? ttP(g.change_pct) : ttS(g.change)]);
        return '<div class="tt-g" data-group="' + esc(g.name) + '"><b translate="no">' + esc(g.name) + '</b><span class="tt-gl">' + esc(gl) + "</span>" + ttChip(g.verdict) +
          (g.recent ? '<span class="tt-gs">' + esc(ttF("{0} per 500 steps", [ttS(g.recent.per500)])) + "</span>" : "") + "</div>";
      }).join("") + "</div>";
    }
    return '<div class="tt-m" data-key="' + esc(m.key) + '">' + head + out + "</div>";
  }
  function ttPaint() {
    if (!TT) return;
    var box = TT.back.querySelector(".tt-body"), d = TT.data;
    if (TT.err) { box.innerHTML = '<p class="tr-err">' + esc(ttF("The trends could not be read: {0}", [TT.err])) + "</p>"; return; }
    if (!d) { box.innerHTML = '<p class="tt-read">' + esc(tr("Reading the run's logs…")) + "</p>"; return; }
    var h = d.held, win = d.window || 8, html = '<p class="tt-read">' + esc(ttF("Read off {0} at {1}.", [(d.read || []).join(", ") || "—", new Date((d.t || 0) * 1000).toTimeString().slice(0, 5)])) + "</p>";
    // the held-out tracks
    html += '<section class="tt-sec" data-sec="held"><h4 class="tt-h">' + esc(tr("Held out: the real signal")) + "</h4>";
    if (!h) html += ttPara(tr("This run measures no held-out tracks: the train loss below is all its log says."));
    else {
      html += ttPara(h.every ? ttF("Measured {#0} times on tracks it never trains on, every {1} steps, from step {2} to step {3}. Lower is better.", [num(h.evals), num(h.every), num(h.first_step), num(h.last_step)])
        : ttF("Measured once on tracks it never trains on, at step {0}. Lower is better.", [num(h.last_step)]));
      html += (h.metrics || []).map(function (m) { return ttMetric(m, win); }).join("");
    }
    html += "</section>";
    // the train loss
    var t = d.train;
    html += '<section class="tt-sec" data-sec="train"><h4 class="tt-h">' + esc(tr("Train loss: the noise between batches")) + "</h4>";
    if (!t) html += ttPara(tr("Train loss: not logged."));
    else {
      html += '<p class="tt-line">' + esc(ttF("Over the last {#0} steps ({1}–{2}): {3} ± {4} (mean ± sd; median {5}).", [num(t.n), num(t.from), num(t.to), ttV(t.mean), ttV(t.sd), ttV(t.median)])) + "</p>";
      if (t.max > t.mean + 6 * t.sd || t.sd > 0.5 * Math.abs(t.mean)) html += ttPara(ttF("Spikes in it: the highest {0}, the median {1}.", [ttV(t.max), ttV(t.median)]));
      html += ttPara(tr("Each step learns from other songs at other noise levels, so the train loss leaps from step to step: that spread is the noise between batches, not a trend.") + " " +
        tr(h ? "The held-out tracks above are the real signal." : "This run has no held-out tracks: compare this mean with an earlier stretch's, never one step with another."));
    }
    html += "</section>";
    // the run: where it stands, its pace and end, the gradient, the skips, the rates, the saves
    var p = d.progress || {}, li = [], pc = d.pace, gn = d.grad, sk = d.skips, sv = d.saves || {};
    if (p.past_total) li.push(ttF("Step {0}, past the {1} its plan said.", [num(p.step), num(p.total)]));
    else if (p.step != null && p.total) li.push(ttF("Step {0} of {1} ({2}), epoch {3} of {4}.", [num(p.step), num(p.total), ttU(p.pct), p.epoch != null ? p.epoch.toFixed(2) : "—", p.epochs != null ? epochSaid(p.epochs) : "—"]) +
      (p.epoch0 && p.epoch != null ? " " + ttF("Counted from where it started: epoch {0} of {1}.", [(p.epoch0 + p.epoch).toFixed(2), p.epochs != null ? (p.epoch0 + p.epochs).toFixed(2) : "—"]) : ""));
    li.push(d.step_s ? ttF("Seconds a step: {1}, the median of the last {#0} steps (the trainer's own).", [num(d.step_s.n), d.step_s.median.toFixed(2)]) : tr("Seconds a step, the trainer's own: not logged."));
    if (pc) li.push(ttF("By the clock: {1} s a step over the last {#0} steps, the measures and saves in it.", [num(pc.steps), pc.s.toFixed(2)]) +
      (d.live && pc.end_at ? " " + ttF("Ends about {0} (in {1}), at the clock's pace.", [when(pc.end_at), span(pc.left_s)]) : d.live ? "" : " " + tr("Not training now: no end to foresee.")));
    li.push(gn ? ttF("Gradient norm: {1}, the median of the last {#0} steps; the highest {2}.", [num(gn.n), ttV(gn.median), ttV(gn.max)]) : tr("Gradient norm: not logged."));
    li.push(!sk ? tr("Skipped tracks: not logged.") : !sk.tracks ? ttF("Skipped tracks: none in {#0} logged steps.", [num(sk.of)]) : ttF("Skipped tracks: {#0}, in {#1} of {#2} logged steps.", [num(sk.tracks), num(sk.steps), num(sk.of)]));
    (d.lr || []).forEach(function (x) {
      var tw = x.tower ? String(x.tower).toUpperCase() : "";
      if (x.throughout) return li.push(ttF("Learning rate, {0}: 0, frozen throughout.", [tw]));
      if (x.frozen) return li.push(ttF("Learning rate, {0}: 0 now, frozen.", [tw]));
      var way = tr(TT_WAY[x.way] || x.way || "—") + (x.end != null && x.end_epoch != null ? ", " + ttF("toward {0} at epoch {1}", [ttLr(x.end), String(x.end_epoch)]) : "");
      li.push(tw ? ttF("Learning rate, {0}: {1} now, {2}.", [tw, ttLr(x.now), way]) : ttF("Learning rate: {0} now, {1}.", [ttLr(x.now), way]));
    });
    if (!d.lr) li.push(tr("Learning rate: not logged."));
    li.push(!sv.n ? tr("No save yet.") : sv.next != null ? ttF("Saves: {#0}, the last at step {1}; the next at step {2}.", [num(sv.n), num(sv.last), num(sv.next)]) : ttF("Saves: {#0}, the last at step {1}.", [num(sv.n), num(sv.last)]));
    html += '<section class="tt-sec" data-sec="run"><h4 class="tt-h">' + esc(tr("The run")) + '</h4><ul class="tt-list">' + li.map(function (x) { return "<li>" + esc(x) + "</li>"; }).join("") + "</ul></section>";
    var top = box.scrollTop;
    box.innerHTML = html;
    box.scrollTop = top;
  }
  function ttLoad() {
    if (!TT) return;
    var me = TT;
    fetch("/lab/train/trends?name=" + encodeURIComponent(me.name), { cache: "no-store" }).then(function (x) {
      return x.json().then(function (b) { if (!x.ok) throw new Error(b.error || x.status); return b; });
    }).then(function (d) { if (TT !== me) return; me.data = d; me.err = ""; ttPaint(); }).catch(function (e) { if (TT !== me) return; me.err = e.message || String(e); ttPaint(); });
  }
  function ttClose() {
    if (!TT) return;
    var back = TT.back;
    clearInterval(TT.timer);
    TT = null;
    back.classList.add("is-leaving");
    setTimeout(function () { back.remove(); }, 140);
  }
  function ttOpen(name) {
    if (!name) return;
    ttClose();
    var back = document.createElement("div");
    back.className = "hd-back tt-back";
    back.innerHTML = '<div class="hd-box hd-trends" role="dialog" aria-modal="true" aria-label="' + esc(tr("Trends")) + '">' +
      '<div class="hd-title">' + esc(tr("Trends")) + ' · <span translate="no">' + esc(name) + "</span></div>" +
      '<div class="tt-body"></div><div class="hd-acts"><button type="button" class="btn ghost small tt-close">Close</button></div></div>';
    document.body.appendChild(back);
    TT = { back: back, name: name, data: null, err: "", timer: 0 };
    RuachEsc.on(back, ttClose);
    back.addEventListener("mousedown", function (e) { if (e.target === back) ttClose(); });
    back.addEventListener("click", function (e) { if (e.target.closest(".tt-close")) ttClose(); });
    requestAnimationFrame(function () { back.classList.add("is-on"); });
    ttPaint();
    ttLoad();
    // a run that trains: read again each minute while the overlay is open and the Trainer in front
    TT.timer = setInterval(function () { var r = runOf(name); if (TT && r && isLive(r) && !document.hidden && document.body.contains(back)) ttLoad(); }, 60000);
  }

  // ------------------------------------------------------------------ wiring
  function init(hooks) {
    if (!$("view-train")) return;
    state.hooks = hooks;
    $("trReload").addEventListener("click", load);
    if ($("trGuide")) $("trGuide").addEventListener("click", function () { if (window.HeresyGuide) window.HeresyGuide.open("lora"); });   // HERESY 2571: the guide's own part for the Trainer (F1 opens the same)
    $("trPills").addEventListener("click", function (e) { var b = e.target.closest("[data-pane]"); if (b) showPane(b.dataset.pane); });
    $("view-train").addEventListener("input", function (e) {   // HERESY 2943c: the smoothing, drawn as the slider moves
      if (e.target.id !== "trSmooth") return;
      var v = Math.max(0, Math.min(0.99, parseFloat(e.target.value) || 0));
      keep(SMOOTH_KEY, v === SMOOTH_DEF ? null : String(v));
      var out = $("trSmoothV"); if (out) out.textContent = v.toFixed(2);
      repaintCharts();
    });
    $("view-train").addEventListener("click", function (e) {
      var t = e.target, b;
      if ((b = t.closest("[data-newrun]"))) return newRun(b.dataset.newrun === "like" ? runOf(state.sel) : null);   // HERESY 2960
      if (t.closest("[data-runof-back]")) { state.newRun = false; return paintPills(); }
      if ((b = t.closest("[data-go]"))) return showPane(b.dataset.go);
      if (t.id === "trListenGo") return listenGo();
      if (t.id === "trLApply") return listenApply();
      if ((b = t.closest("[data-menu]"))) { e.stopPropagation(); return menu(b); }
      if (t.closest("[data-stack]")) { state.view = VIEWS[state.view][0]; state.stacked = state.view === "stacked"; keep("yue2.trStacked", state.view === "stacked" ? "1" : state.view === "combined" ? "2" : null); return paintRun(); }   // HERESY 1299; 2623 three views
      if (t.closest(".tr-layer")) return;                  // HERESY 2657: a curve's box is a checkbox, kept by its change (below)
      if ((b = t.closest("[data-zoom]"))) {               // HERESY 1855: −, +, the whole run
        var zf = b.closest(".tr-chart"), za = +zf.dataset.x0, zb = +zf.dataset.x1, zm = (za + zb) / 2, zs = zb - za;
        if (b.dataset.zoom === "reset") { state.zoom = null; return paintRun(); }
        return b.dataset.zoom === "in" ? zoomSet(zm - zs / 4, zm + zs / 4, +zf.dataset.last) : zoomSet(zm - zs, zm + zs, +zf.dataset.last);
      }
      if (t.closest("[data-trends]")) return ttOpen(state.sel);   // HERESY 3113
      if ((b = t.closest("[data-act][data-run]"))) return act(b.dataset.run, b.dataset.act);
      if ((b = t.closest("[data-restore]"))) return restore(b.dataset.restore);
      if ((b = t.closest("[data-purge]"))) return purge(b.dataset.purge, b.dataset.name, b.dataset.size);
      if ((b = t.closest("[data-pickon]"))) { state.pick = { run: state.sel, files: {} }; return paintRun(); }   // HERESY 1817
      if (t.closest("[data-pickoff]")) { state.pick = null; return paintRun(); }
      if (t.closest("[data-pickgo]")) { var pr = runOf(state.sel); if (pr) pickGo(pr); return; }
      if ((b = t.closest("[data-prev]"))) return previewPlay(b.dataset.prev);   // G9-4
      if ((b = t.closest("[data-epoch]")) && state.pick && state.pick.run === state.sel) { var pf = state.pick.files; pf[b.dataset.epoch] = !pf[b.dataset.epoch]; return paintRun(); }
      if ((b = t.closest("[data-epoch]"))) { state.epoch = b.dataset.epoch; paintRun(); return epochAsk(b.dataset.epoch); }   // HERESY 1496
      if ((b = t.closest("[data-pub]"))) return publish(b.dataset.pub);
      if ((b = t.closest("[data-unpub]"))) return unpublish(b.dataset.unpub);
      if ((b = t.closest("[data-open]"))) return openRun(b.dataset.open);
    });
    $("trRunList").addEventListener("keydown", function (e) { var c = e.target.closest(".tr-rcard[data-open]"); if (c && (e.key === "Enter" || e.key === " ")) { e.preventDefault(); openRun(c.dataset.open); } });
    $("trRunPane").addEventListener("mousemove", function (e) { if (e.target.closest(".tr-plot")) readout(e); });
    // HERESY 1855: a drag across a curve zooms both to its steps; a double-click shows the whole run; Ctrl and the wheel zoom where the pointer is
    var zd = null;
    $("trRunPane").addEventListener("mousedown", function (e) {
      var svg = e.button === 0 && e.target.closest(".tr-plot svg"), fig = svg && svg.closest(".tr-chart");
      if (!fig) return;
      e.preventDefault();
      zd = { fig: fig, box: svg.getBoundingClientRect(), x: e.clientX, x0: +fig.dataset.x0, x1: +fig.dataset.x1, last: +fig.dataset.last, band: null };
    });
    document.addEventListener("mousemove", function (e) {
      if (!zd || Math.abs(e.clientX - zd.x) < 4) return;
      var plot = zd.fig.querySelector(".tr-plot");
      if (!plot || !plot.isConnected) return;
      if (!zd.band) { zd.band = document.createElement("i"); zd.band.className = "tr-band"; plot.appendChild(zd.band); }
      var lft = Math.max(zd.box.left, Math.min(zd.x, e.clientX)), rgt = Math.min(zd.box.right, Math.max(zd.x, e.clientX)), pb = plot.getBoundingClientRect();
      zd.band.style.left = (lft - pb.left) + "px"; zd.band.style.width = Math.max(0, rgt - lft) + "px";
    });
    document.addEventListener("mouseup", function (e) {
      if (!zd) return;
      var d = zd; zd = null;
      if (d.band) d.band.remove();
      if (Math.abs(e.clientX - d.x) < 6) return;
      var at = function (cx) { return d.x0 + (d.x1 - d.x0) * Math.max(0, Math.min(1, (cx - d.box.left) / d.box.width)); };
      zoomSet(at(Math.min(d.x, e.clientX)), at(Math.max(d.x, e.clientX)), d.last);
    });
    $("trRunPane").addEventListener("dblclick", function (e) { if (e.target.closest(".tr-plot svg") && state.zoom) { state.zoom = null; paintRun(); } });
    $("trRunPane").addEventListener("wheel", function (e) {
      var svg = (e.ctrlKey || e.metaKey) && e.target.closest(".tr-plot svg"), fig = svg && svg.closest(".tr-chart");
      if (!fig) return;
      e.preventDefault();
      var box = svg.getBoundingClientRect(), a = +fig.dataset.x0, b = +fig.dataset.x1, k = e.deltaY < 0 ? 0.8 : 1.25;
      var at = a + (b - a) * Math.max(0, Math.min(1, (e.clientX - box.left) / box.width));
      zoomSet(at - (at - a) * k, at + (b - at) * k, +fig.dataset.last);
    }, { passive: false });
    // HERESY 1496: an epoch's file by a right-click (what to do with it, by a click)
    $("trRunPane").addEventListener("contextmenu", function (e) {
      var b = e.target.closest("[data-epoch]"), r = runOf(state.sel), c = b && epochOf(b.dataset.epoch);
      if (!c || !r || !window.HeresyMenu) return;
      e.preventDefault();
      window.HeresyMenu.open(e.clientX, e.clientY, [
        { label: tr("Download"), icon: "\u2193", action: function () {
          var a = document.createElement("a");
          a.href = "/lab/train/file?name=" + encodeURIComponent(r.name) + "&file=" + encodeURIComponent(c.file); a.download = "";
          document.body.appendChild(a); a.click(); a.remove();
        } },
        { label: tr("IN or OUT\u2026"), action: function () { epochAsk(c.file); } }
      ]);
    });
    $("trRunPane").addEventListener("change", function (e) {
      if (e.target.id === "trCmp") { state.cmp = e.target.value; paintRun(); }
      var lay = e.target.dataset && e.target.dataset.layer, fig = lay && e.target.dataset.fig;   // HERESY 2657: a curve's box, kept for its chart
      if (!lay) return;
      var off = layersOff(fig);
      if (e.target.checked) delete off[lay]; else off[lay] = 1;
      keep(multiOf(fig)[4], Object.keys(off).join(",") || null);
      paintRun();
      var back = document.querySelector('#trRunPane input[data-layer="' + lay + '"][data-fig="' + fig + '"]');
      if (back) back.focus({ preventScroll: true });     // the keyboard stays on the box it ticked
    });
    // HERESY 2657b: a box under the mouse lights its curve and its values; the mouse anywhere else in the pane, or out of it, puts the light out.
    // HERESY 2664 (Viktor 17.11.2026: «Можно таким же макаром и на маркеры значений, что в строках»): so does a value in the three scale rows
    $("trRunPane").addEventListener("mouseover", function (e) {
      var lab = e.target.closest(".tr-combined .tr-layer"), inp = lab && lab.querySelector("input[data-layer]:not(:disabled)");
      if (inp) { if (!state.hot || state.hot.key !== inp.dataset.layer || state.hot.fig !== inp.dataset.fig) lightLayer(lab.closest(".tr-combined"), inp.dataset.layer); return; }
      var val = e.target.closest(".tr-combined .tr-scl b[data-k]"), vf = val && val.closest(".tr-combined");
      if (val) { if (!state.hot || state.hot.key !== val.dataset.k || state.hot.fig !== vf.dataset.key) lightLayer(vf, val.dataset.k); return; }
      if (state.hot) unlight();
    });
    $("trRunPane").addEventListener("mouseleave", function () { if (state.hot) unlight(); });
    $("trFilters").addEventListener("click", function (e) { var b = e.target.closest("[data-filter]"); if (b) { state.filter = b.dataset.filter; keep("yue2.trFilter", state.filter); paintList(); } });
    $("trStates").addEventListener("click", function (e) {   // HERESY 1659: one state at a time; the lit one again: all
      var b = e.target.closest("[data-state]");
      if (b) { state.st = state.st === b.dataset.state ? "" : b.dataset.state; keep("yue2.trState", state.st); paintList(); }
    });
    $("trSearch").addEventListener("input", function () { state.search = this.value; paintList(); });
    $("trFold").addEventListener("click", function () { state.folded = true; keep("yue2.trFolded", "1"); paintList(); });
    $("trUnfold").addEventListener("click", function () { state.folded = false; keep("yue2.trFolded", null); paintList(); });
    $("trRaw").addEventListener("click", function (e) { var b = e.target.closest("[data-raw]"); if (b) pickRaw(b.dataset.raw); });
    $("trVoice").addEventListener("click", function (e) {                 // HERESY 1169
      var b = e.target.closest("[data-voice-mode], [data-voice-sex], [data-voice-go], [data-voice-name]");
      if (!b || b.disabled) return;
      if (b.dataset.voiceMode) { state.voiceMode = b.dataset.voiceMode; return paintVoice(); }
      if (b.hasAttribute("data-voice-sex")) { state.voiceSex = b.dataset.voiceSex; return paintVoice(); }
      if (b.hasAttribute("data-voice-go")) return measureVoice();
      $("trSetName").value = b.dataset.voiceName;
      toast("The set's name: " + b.dataset.voiceName);
    });
    $("trTracks").addEventListener("change", function (e) { var i = e.target.dataset.in; if (i !== undefined) { state.rows[+i].include = e.target.checked; paintTracks(); paintPills(); } });
    $("trTracks").addEventListener("input", function (e) {
      if (e.target.dataset.style !== undefined) state.rows[+e.target.dataset.style].style = e.target.value;
      if (e.target.dataset.lyrics !== undefined) state.rows[+e.target.dataset.lyrics].lyrics = e.target.value;
    });
    $("trTracks").addEventListener("click", function (e) { var b = e.target.closest("[data-lyr]"); if (b) { var ed = document.querySelector('[data-edit="' + b.dataset.lyr + '"]'); ed.hidden = !ed.hidden; } });
    $("trAllIn").addEventListener("click", function () { state.rows.forEach(function (r) { r.include = true; }); paintTracks(); paintPills(); });
    $("trNoneIn").addEventListener("click", function () { state.rows.forEach(function (r) { r.include = false; }); paintTracks(); paintPills(); });
    $("trMake").addEventListener("click", makeSet);
    $("trSets").addEventListener("change", function (e) { if (e.target.name === "trSet") { state.set = e.target.value; keep("yue2.trSet", state.set); paintSets(); paintPills(); listenPanel(); } });
    $("trKinds").innerHTML = Object.keys(KINDS).map(function (k) { return '<button type="button" class="coll-chip" data-kind="' + k + '">' + KINDS[k].label + "</button>"; }).join("");
    $("trKinds").addEventListener("click", function (e) { var b = e.target.closest("[data-kind]"); if (b) setKind(b.dataset.kind); });
    $("tr_quant").addEventListener("change", function () { if (state.data) { warn(); gate(); paintPills(); } });
    $("tr_cot").addEventListener("change", engineKnobs);   // HERESY 2359: the transcriber only where sheets are written
    $("tr_engine").addEventListener("change", function () {
      $("tr_quant").value = "bf16";                       // Viktor: nothing quantized in our trainer; HERESY 2321: a plugin's trainer says its own
      keep("yue2.trEngine", this.value);
      engineKnobs(); if (state.data) { warn(); gate(); paintPills(); }
    });
    $("tr_rank").addEventListener("input", paintPills);
    $("tr_epochs").addEventListener("input", stepsSay);   // HERESY 1410
    $("trRankHow").addEventListener("click", function (e) { e.preventDefault(); if (window.HeresyGuide) window.HeresyGuide.open("lora", "Rank and the other knobs"); });
    // HERESY 1300: the AR knobs, explained with what was measured
    $("trArHow").addEventListener("click", function (e) { e.preventDefault(); if (window.HeresyGuide) window.HeresyGuide.open("lora", "The music half's three knobs"); });
    $("trRun").addEventListener("click", startRun);
    setKind("style");
    engineKnobs();
    if (window.HeresyTrainDrop) window.HeresyTrainDrop.init({ api: api, toast: toast, go: showPane,   // HERESY 3564: a folder of songs dropped here
      pick: function (name) { state.newRun = true; return load().then(function () { return pickRaw(name); }); } });
  }

  window.HeresyTrain = { init: init, reload: load, log: showLog, unlog: hideLog, goOn: goOn, newRun: newRun };   // HERESY 2960: newRun for the suite   // HERESY 1298, 1300: for the suite
})();
