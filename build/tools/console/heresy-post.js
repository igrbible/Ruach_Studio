// HERESY 1029: Post as numbered steps in a row instead of a stack of drawers (Viktor, 01.10.2026):
// one tool on screen at a time, in the order the work goes, and a step lights up once it has
// been done for the take in hand: measured, checked, split, remastered, upscaled.
// The tools tell it themselves with a "heresy-step" event {name, step}; the tree of files made
// from the take ("heresy-derived") tells which of stems, remaster and upscale exist.
(function () {
  "use strict";

  // HERESY 1461: in three groups, in the chain's order (Debuzz › Upscale › Stems › Remaster); a plugin's steps finish
  var STEPS = [
    { id: "spectrumPanel", step: "spectrum", label: "Spectrum", say: "look", group: "look" },
    { id: "inspectPanel", step: "inspect", label: "Artifacts", say: "find faults", group: "look" },
    { id: "glossPanel", step: "gloss", label: "Lyrics", say: "check the words", group: "look" },
    { id: "midiPanel", step: "midi", label: "MIDI", say: "the notes out", group: "look" },   // HERESY 1834: sound to MIDI (MuScriptor), the last of the looks
    { id: "debuzzPanel", step: "debuzz", label: "Debuzz", say: "the frame buzz out", group: "mend" },
    { id: "upscalePanel", step: "upscale", label: "Upscale", say: "redraw the top", group: "mend" },
    { id: "derivedPanel", step: "stems", label: "Stems", say: "split", group: "mend" },
    { id: "dawPanel", step: "daw", label: "DAW", say: "mix the stems", group: "finish" },   // HERESY 1471
    { id: "gatePanel", step: "gate", label: "Digital Gateway", say: "tape, console, tube", group: "finish" },   // HERESY 1547
    { id: "remasterPanel", step: "remaster", label: "Remaster", say: "the Debunker", group: "finish" },
    { id: "audioPanel", step: "audio", label: "Audio I/O", say: "the interfaces", group: "setup" }   // HERESY 1512
  ];
  var GROUPS = { look: "Hear and look", mend: "Mend", finish: "Finish", setup: "Setup" };   // 1512: the machine's own
  var KEY = "yue2.postStep";
  var TREE = "treePanel", treeFrom = "";            // HERESY 1540: the tree as a place of the column, not a step of the chain
  var CMP = "comparePanel";                          // HERESY 2949: the Compare node, a place of the column as the tree is (two inputs, no step of a way)
  var state = { take: null, done: {}, current: "" };
  var saveKeyOf = null;                              // HERESY 3573: the canvas's Ctrl+S, once it is wired
  function $(id) { return document.getElementById(id); }
  function recall() { try { return localStorage.getItem(KEY); } catch (e) { return null; } }
  function store(v) { try { localStorage.setItem(KEY, v); } catch (e) { /* private mode */ } }

  function paint() {
    var bar = $("postSteps");
    if (!bar) return;
    Array.prototype.forEach.call(bar.querySelectorAll("[data-step-panel]"), function (b) {
      var s = STEPS.filter(function (x) { return x.id === b.dataset.stepPanel; })[0];
      var done = !!state.done[s.step];
      b.classList.toggle("is-active", s.id === state.current);
      b.classList.toggle("is-done", done);
      b.setAttribute("aria-selected", s.id === state.current ? "true" : "false");
      b.querySelector(".ps-mark").textContent = done ? "✓" : String(STEPS.indexOf(s) + 1);
    });
    paintTree();
  }
  function treeBox() { return document.querySelector("#view-post > .dv-tree-box"); }
  function paintTree() {                             // HERESY 1540: its count, its light
    var b = document.querySelector('#postSteps [data-tree-step]');
    if (!b) return;
    var D = window.HeresyDerived, n = D && D.list ? D.list().length : 0, live = !!document.querySelector("#derivedTree .dv-group.is-running:not(.is-failed)");
    b.classList.toggle("is-active", state.current === TREE);
    b.setAttribute("aria-selected", state.current === TREE ? "true" : "false");
    b.classList.toggle("is-running", live);
    b.querySelector(".ps-mark").textContent = String(n);
    var cb = document.querySelector('#postSteps [data-cmp-step]');   // HERESY 2949
    if (cb) { cb.classList.toggle("is-active", state.current === CMP); cb.setAttribute("aria-selected", state.current === CMP ? "true" : "false"); }
  }

  function select(id) {
    var tree = id === TREE, cmp = id === CMP && !!$(CMP);   // HERESY 1540; 2949: the Compare node's place
    if (!tree && !cmp && !STEPS.some(function (s) { return s.id === id; })) id = STEPS[0].id;
    if ((tree || cmp) && state.current && state.current !== TREE && state.current !== CMP) treeFrom = state.current;
    state.current = id;
    store(id);
    STEPS.forEach(function (s) {
      var p = $(s.id);
      if (!p) return;
      p.classList.toggle("is-step-off", tree || cmp || s.id !== id);
      if (s.id === id && !p.open) p.open = true;           // its own toggle draws it
    });
    var box = treeBox();
    if (box) box.classList.toggle("is-step-off", !tree);
    if ($(CMP)) { $(CMP).classList.toggle("is-step-off", !cmp); if (cmp) { $(CMP).open = true; if (window.HeresyDerived && window.HeresyDerived.cmpPaint) window.HeresyDerived.cmpPaint(); } }
    paint();
    window.dispatchEvent(new CustomEvent("heresy-post-step", { detail: { panel: tree || cmp ? (treeFrom || id) : id } }));   // HERESY 1129: the tree lights its branches (1540: the step one came from)
    window.dispatchEvent(new Event("resize"));             // a picture shown measures its new width
  }

  // ---- HERESY 1054: the chain (Viktor): Debuzz -> Upscale (optional) -> Remaster, then the checks;
  // run on Forge as one job (POST /lab/chain), watched here; closing the page stops nothing.
  // HERESY 1169 (Viktor 08.10.2026: «перепроверить пайплайн и его логичность. Апскейлер нужен в двух местах - перед
  // разделением на стемы и в конце после ремастера… По дефолту стеммер - four»): Debuzz › Upscale › Stems › Remaster ›
  // Upscale, then the checks. The stems are split from the debuzzed (and upscaled) take, no longer from the raw one at the
  // end, and the remaster mixes them, so its preset and de-esser work in the chain too
  var CHAIN_KEY = "yue2.chain", chain = { timer: 0, hooks: null, watching: "" };
  function chainPrefs() {
    var p;
    try { p = JSON.parse(localStorage.getItem(CHAIN_KEY) || "{}") || {}; } catch (e) { p = {}; }
    // the stems' kind was «vocals» only because that was the default: once, four takes its place; the upscale at the end
    // starts as the one before the stems is
    if (p.v !== 2) { p.stemsMode = "four"; if (p.upEnd == null) p.upEnd = !!p.upscale; p.v = 2; }
    return p;
  }
  function saveChainPrefs() {
    var p = { v: 2, strength: $("pcStrength").value, upscale: $("pcUpscale").checked, upMode: $("pcUpMode").value, stems: $("pcStems").checked,
              stemsMode: $("pcStemsMode").value, upEnd: $("pcUpEnd").checked, upEndMode: $("pcUpEndMode").value, inspect: $("pcInspect").checked,
              spectrum: $("pcSpectrum").checked, gloss: $("pcGloss").checked };
    try { localStorage.setItem(CHAIN_KEY, JSON.stringify(p)); } catch (e) { /* private mode */ }
  }
  function upModes(id, pick) {
    return '<select id="' + id + '">' + ["subtle", "normal", "high"].map(function (m) { return "<option" + (pick === m ? " selected" : "") + ">" + m + "</option>"; }).join("") + "</select>";
  }
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  function chainMarkup() {
    var p = chainPrefs(), box = document.createElement("section");
    box.className = "post-chain"; box.id = "postChain";
    box.innerHTML =
      '<div class="pc-row"><button type="button" class="pc-fold" id="pcFold" aria-expanded="true" data-tip="Fold the chain\'s row">\u25be</button><strong class="pc-cap">Chain</strong>' +   // HERESY 1569
      '<span class="pc-fold-say" id="pcFoldSay"></span>' +
      // HERESY 1553: the profile: the classic chain, or a pipeline the Studio or a plugin brings
      '<span class="pc-prof" data-tip="The chain\'s profile: the classic chain (its steps fixed, each checked or not), or a pipeline the Studio or a plugin brings, its steps in their own order. Uncheck a step of a pipeline to bypass it">' +
        '<select id="pcProfile" data-hc-row="1" data-tip="The way in hand: My way, drawn on the canvas node to node, or a pipeline the Studio or a plugin brings to start from"><option value="">Classic chain</option></select></span>' +
      '<button type="button" class="btn ghost small icon-act pc-way-new" id="pcWayNew" aria-label="New way" data-tip="A new way from nothing: the take alone, then drag from its dot onto the first step (Ctrl+Z gives the way before back)">' +   // HERESY 1598
        (window.HeresyIcons && window.HeresyIcons.ui ? window.HeresyIcons.ui("eraser") : "\u2715") + "</button>" + '<span class="pc-break" aria-hidden="true"></span><span class="pc-classic">' +
      '<label class="pc-node is-req" data-tip="The VAE frame buzz out: needed for every YuE2 take; off for a track imported from elsewhere"><input type="checkbox" id="pcDebuzz" checked /> Debuzz ' +
        '<select id="pcStrength">' + [50, 60, 70, 80, 90, 100].map(function (v) { return '<option value="' + v / 100 + '"' + ((p.strength || "0.8") == v / 100 ? " selected" : "") + ">" + v + " %</option>"; }).join("") + "</select></label>" +
      '<span class="pc-arrow">›</span><label class="pc-node" data-tip="UniverSR redraws the top of the spectrum after Debuzz and before the stems are split: the separators hear the whole song, and every stem keeps its share of the top (without stems, it goes before the remaster). Subtle above 12 kHz, normal above 8, high above 6; one variant, the original kept below the cutoff; about 1.6 times the length of the song on a 3090."><input type="checkbox" id="pcUpscale"' + (p.upscale ? " checked" : "") + " /> Upscale " +
        upModes("pcUpMode", p.upMode) + "</label>" +
      '<span class="pc-arrow">›</span><label class="pc-node" data-tip="The debuzzed (and upscaled) take split into stems: four (vocals, drums, bass and the rest, with the instrumental: BS-Roformer, then htdemucs_ft) or vocals (voice and instrumental). The remaster then mixes them: its preset balances them, and the de-esser works on the voice alone. They stay in the tree, for your DAW too."><input type="checkbox" id="pcStems"' + (p.stems ? " checked" : "") + ' /> Stems <select id="pcStemsMode"><option value="four"' + (p.stemsMode !== "vocals" ? " selected" : "") +
        '>four</option><option value="six"' + (p.stemsMode === "six" ? " selected" : "") + '>six</option><option value="eight"' + (p.stemsMode === "eight" ? " selected" : "") + '>eight</option><option value="vocals"' + (p.stemsMode === "vocals" ? " selected" : "") + ">vocals</option></select></label>" +
      '<span class="pc-arrow">›</span><span class="pc-node is-req" data-tip="With the settings of the Remaster step below: from the stems when the chain splits them (the preset and the de-esser at work), else from the file before it">Remaster <em id="pcRmSay"></em></span>' +
      '<span class="pc-arrow">›</span><label class="pc-node" data-tip="UniverSR once more, on the remaster: the stems leave a hiss above 20 kHz and the remaster keeps almost nothing above 22 (measured on a take), so the top is drawn anew, near the first upscale\'s. If the new top passes the remaster\'s true-peak ceiling, the whole file is turned down to it."><input type="checkbox" id="pcUpEnd"' + (p.upEnd ? " checked" : "") + " /> Upscale " +
        upModes("pcUpEndMode", p.upEndMode) + "</label>" +
      '<span class="pc-then">then</span>' +
      '<label class="pc-check" data-tip="Then the final file is measured for faults: a tone that will not leave, the frame buzz of the VAE, clicks, clipping, dropouts, stereo that fights itself. The Artifacts step shows them."><input type="checkbox" id="pcInspect"' + (p.inspect !== false ? " checked" : "") + " /> Artifacts</label>" +
      '<label class="pc-check" data-tip="Then the spectrum of the final file, ready in the Spectrum step."><input type="checkbox" id="pcSpectrum"' + (p.spectrum ? " checked" : "") + " /> Spectrum</label>" +
      '<label class="pc-check" data-tip="Whisper on the take: are the words the lyrics"><input type="checkbox" id="pcGloss"' + (p.gloss ? " checked" : "") + " /> Lyrics</label>" +
      '</span><span class="pc-pipe" id="pcPipe"></span>' +   // HERESY 1553: a pipeline's steps
      '<span class="spacer"></span><button type="button" class="btn ghost small pc-bucket" id="pcBatch" aria-label="Bucket" data-tip="The bucket: up to ten takes the way runs on, one after another on Forge. Tune the way on one take first, then put the takes in">' +
        (window.HeresyIcons && window.HeresyIcons.ui ? window.HeresyIcons.ui("layers") : "Bucket") + '<b class="pc-bk-n mono" id="pcBucketN">0</b></button>' +   // HERESY 2570 (the UIX audit, item 61): an icon with its count   // HERESY 1562; 1955 (Viktor 30.10.2026: «Никому не нужно это «Прогнать на пространстве»»): the bucket
      '<button type="button" class="btn primary small" id="pcRun" data-tip="Run the way in hand on this take, up to the target \u25ce when one is set">Run the chain</button></div>' +
      '<div class="pc-prof-say row-hint" id="pcProfSay"></div>' +
      '<div class="pc-batch row-hint" id="pcBatchSay" hidden></div>' +
      '<div class="pc-status" id="pcStatus"></div>';
    return box;
  }
  function paintRemasterSay() {
    var D = window.HeresyDerived, s = D && D.remasterSettings ? D.remasterSettings() : null;
    if (!s || !$("pcRmSay")) return;
    // HERESY 1148, 1169: the preset balances stems and the de-esser works on a voice stem: said only when the chain splits them
    var stems = $("pcStems") && $("pcStems").checked;
    $("pcRmSay").textContent = (stems ? (s.preset || "balanced") + (s.deess ? " · de-ess" : "") + " · " : "") +
      (s.hz432 === false ? "440" : "432") + " Hz · " + (s.loudnorm === false ? "no loudnorm" : s.lufs + " LUFS");
  }
  var MARK = { waiting: "·", running: "…", done: "✓", failed: "✕", stopped: "■" };   // HERESY 1962: stopped by hand
  var NAMES = { gate: "Digital Gateway", debuzz: "Debuzz", upscale: "Upscale", remaster: "Remaster", inspect: "Artifacts", spectrum: "Spectrum", gloss: "Lyrics", stems: "Stems", daw: "DAW" };
  function stepWord(s) { return s.step === "plugin" ? (s.label || s.sid) : NAMES[s.step] || s.step; }   // HERESY 1553: a plugin's step by its label
  function paintChain(job) {
    chain.job = job;                                 // HERESY 1510: for the chain's node
    chain.got = Date.now();                          // HERESY 1962: the lab's clock (job.now) read at this moment
    if (typeof progTick === "function") setTimeout(progTick, 0);
    if (typeof cvPaint === "function") setTimeout(cvPaint, 0);
    var box = $("pcStatus");
    if (!box) return;
    if (!job || job.status === "none" || !Array.isArray(job.steps)) { box.innerHTML = ""; $("pcRun").disabled = false; $("pcRun").textContent = runWord(); $("pcRun").classList.remove("is-magic"); return; }   // 1598: an answer that is no run paints as none
    var done = job.steps.filter(function (s) { return s.status === "done"; }).length, n = job.steps.length;
    var cur = job.steps.filter(function (s) { return s.status === "running"; })[0];
    box.innerHTML = '<div class="pc-bar' + (job.status === "running" ? " is-running" : job.status === "failed" ? " is-failed" : "") + '"><i style="width:' +
      Math.round(100 * (done + (cur ? 0.5 : 0)) / n) + '%"></i></div>' + job.steps.map(function (s) {
      return '<span class="pc-st is-' + s.status + '" title="' + esc(s.error || s.file || "") + '">' + MARK[s.status] + " " + esc(stepWord(s)) + "</span>";
    }).join('<span class="pc-arrow">›</span>') +
      (job.status === "done" ? '<span class="pc-say">done' + (job.final ? (job.steps.some(function (s) { return s.end; }) ? ": the remaster, its top drawn anew, is in the tree" : ": the remaster is in the tree") : "") + "</span>" : "") +
      (job.status === "failed" ? '<span class="pc-say is-bad">' + esc(job.error || "failed") + " · what was made before stays</span>" : "") +
      (job.status === "stopped" ? '<span class="pc-say">' + esc(tr("stopped by hand · what was made before stays")) + "</span>" : "");   // HERESY 1962
    $("pcRun").disabled = job.status === "running";
    $("pcRun").textContent = job.status === "running" ? "\u2728 Enjoy the magic\u2026 " + (done + 1) + " / " + n + (cur ? " \u00b7 " + stepWord(cur) : "") : runWord();
    $("pcRun").classList.toggle("is-magic", job.status === "running");
  }
  function runWord() { return CV.on ? "Run the way" : "Run the chain"; }   // HERESY 1598: on the canvas it runs the way drawn there
  // HERESY 1962 (Viktor 30.10.2026: «На активную работающую ноду можно приделать индикатор прогресса с примерным просчётом ETA. ETA можно вычислять по
  // движению самого прогресса бара. И явная кнопка остановки работающего процесса… прогрессы на каждую ноду прикрутить в стиле Комфи»): the running
  // node's bar. A job that says how far it is moves it, and its ETA comes from that movement; else the pace this kind of step kept before on a song
  // this long (said as such), past it «longer than usual»; with neither, the time so far and a bar that only breathes
  var PROG = { key: "", seen: [] };
  function clockOf(s) { s = Math.max(0, Math.round(s)); return Math.floor(s / 60) + ":" + ("0" + (s % 60)).slice(-2); }
  function progTick() {
    var job = chain.job, cur = job && job.status === "running" && Array.isArray(job.steps) ? job.steps.filter(function (s) { return s.status === "running"; })[0] : null;
    var el = CV.runId ? document.querySelector('#postCanvas .pcv-node[data-node="' + CV.runId + '"] .pcv-run') : null;
    if (!cur || !el) return;
    var el0 = (job.now || 0) - (cur.started || 0), at = Math.max(0, (job.now && cur.started ? el0 : 0) + (Date.now() - (chain.got || Date.now())) / 1000);
    var bar = el.querySelector(".pcv-prog"), fill = bar.querySelector("i"), eta = el.querySelector(".pcv-eta"), key = (cur.started || 0) + ":" + cur.step;
    if (PROG.key !== key) { PROG.key = key; PROG.seen = []; }
    var p = typeof cur.progress === "number" ? Math.max(0, Math.min(1, cur.progress)) : null, frac = null, say = "";
    if (p !== null && p > 0.02) {
      frac = p; say = tr("≈ {0} left").replace("{0}", clockOf(at * (1 - p) / p));
    } else if (cur.expect > 0) {
      frac = Math.min(0.97, at / cur.expect);
      say = at <= cur.expect ? tr("≈ {0} left, by its past runs").replace("{0}", clockOf(cur.expect - at)) : tr("longer than usual · {0}").replace("{0}", clockOf(at));
    } else {
      say = tr("{0} · its first run here, no pace yet").replace("{0}", clockOf(at));
    }
    bar.classList.toggle("is-unknown", frac === null);
    bar.classList.toggle("is-over", frac !== null && p === null && at > cur.expect);
    fill.style.width = frac === null ? "" : (100 * frac).toFixed(1) + "%";
    if (eta.textContent !== say) eta.textContent = say;
    var stop = el.querySelector(".pcv-stop");
    if (stop) { stop.classList.toggle("is-stopping", !!job.stopping); stop.setAttribute("aria-disabled", job.stopping ? "true" : "false"); }   // HERESY 3570: it says «stopping already»
  }
  setInterval(function () { if (CV.on && CV.runId && document.body.dataset.tab === "post") progTick(); }, 1000);
  function chainStopAsk() {
    var t = state.take;
    if (!t || !chain.job || chain.job.status !== "running") return;
    var ask = window.HeresyDialog ? window.HeresyDialog.confirm(tr("Stop the way here?") + "\n\n" + tr("The step running ends now and the steps after it are left; what was made before stays."), { ok: tr("Stop"), danger: true }) : Promise.resolve(true);
    ask.then(function (yes) {
      if (!yes) return;
      fetch("/lab/chain/stop", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ name: t.name }) })
        .then(function (r) { return r.json(); }).then(function () { watchChain(t.name); }, function () { /* said by the next look */ });
    }, function () { /* left running */ });
  }   // HERESY 1598: on the canvas it runs the way drawn there
  // HERESY 2127 (audit 06.11.2026): the way in hand is a pipeline the lab's list has not brought yet (the lab answers it in seconds after F5), or
  // could not bring: nothing runs in its stead (the classic chain was sent), and the way is neither tested nor edited from the classic chain; said
  function wayPending() { return !!PIPE.on && !pipeOf(); }
  // HERESY 2198 (06.11.2026, refiner-NOTES open): a fetch that got no answer at all is said in the page's language, not as the browser's own
  // English «Failed to fetch»; a refusal with a reason (the door's 502 body, an HTTP code) is said as it came
  var NO_ANSWER = "not answering";
  function failOf(e) { return !e || e.name === "TypeError" || !e.message ? NO_ANSWER : String(e.message); }
  function failWord(f) { return f === NO_ANSWER ? tr(NO_ANSWER) : f; }
  function waitWord() { return PIPE.failed ? tr("The pipeline did not load") + ": " + failWord(PIPE.failed) : tr("Loading the pipeline…"); }
  function wayHeld() {
    if (!wayPending()) return false;
    var say = chain.hooks && chain.hooks.toast;
    if (PIPE.failed) { if (say) say(tr("The pipelines did not load ({0}): nothing done; asking the lab again").replace("{0}", failWord(PIPE.failed)), "bad"); PIPE.tries = 0; pipeLoad(); }
    else if (say) say(tr("The pipeline in hand is still loading: nothing done; try again in a moment"), "bad");
    return true;
  }
  function wayEmpty() {                            // HERESY 1598: a way with no step on it: said, nothing sent
    var p = pipeOf();
    if (!p || pipeSteps().length) return false;
    chain.hooks.toast && chain.hooks.toast(tr("Your way is empty: drag from the take's dot onto the first step"), "bad");
    return true;
  }
  function watchChain(name) {
    clearTimeout(chain.timer);
    chain.watching = name;
    fetch("/lab/chain?name=" + encodeURIComponent(name), { priority: "low" }).then(function (r) { return r.json().then(function (b) { if (!r.ok) throw new Error(b.error || "HTTP " + r.status); return b; }); }).then(function (job) {   // HERESY 3463: an error body is no «no run»
      if (chain.watching !== name) return;
      if (state.take && state.take.name === name) paintChain(job);
      if (job.status === "running") { chain.timer = setTimeout(function () { watchChain(name); }, 2000); return; }
      if (window.HeresyDerived) window.HeresyDerived.refresh();
      if (job.status === "done" && chain.started === name) {
        chain.started = "";
        chain.hooks && chain.hooks.toast && chain.hooks.toast("The chain is done: " + job.steps.length + " steps; Artifacts now shows the final file");
        if (window.RuachChime) window.RuachChime.ring(true);   // HERESY 1275
        // HERESY 1059: the checks were made on the final file: the Artifacts step shows that one, not the take
        if (job.final && window.HeresyInspect && window.HeresyInspect.useSource && job.steps.some(function (s) { return s.step === "inspect"; })) window.HeresyInspect.useSource(job.final);
      }
      if (job.status === "stopped" && chain.started === name) {   // HERESY 1962
        chain.started = "";
        chain.hooks && chain.hooks.toast && chain.hooks.toast(tr("The way stopped where it stood: what was made before stays"));
      }
      if (job.status === "failed" && chain.started === name) {
        chain.started = "";
        chain.hooks && chain.hooks.toast && chain.hooks.toast("The chain stopped at " + (job.error || "a step"), "bad");
        if (window.RuachChime) window.RuachChime.ring(false);   // HERESY 1275
        // HERESY 3020 (the review: the way's stems or a card step refused by busy cards ended the way, offering nothing): who holds the cards, and what
        // its card steps can do instead (the processor where they run there, a wait for a card); the choice runs the same way again
        var body = chain.lastBody;
        if (job.busy && body && body.name === name && window.HeresyDialog && window.HeresyDialog.cardsBusy) {
          window.HeresyDialog.cardsBusy(job.busy).then(function (hw) { if (hw && state.take && state.take.name === name) startChain(Object.assign({}, body, { hw: hw })); });
        }
      }
    }).catch(function () {                         // HERESY 3463 (the audit of 17.12.2026): a lab away a moment while a run goes: asked again, not left frozen
      if (chain.watching === name && chain.started === name) chain.timer = setTimeout(function () { watchChain(name); }, 5000);
    });
  }
  function chainBody() {                             // HERESY 1508: the chain's request, for the whole chain and «up to here»
    var D = window.HeresyDerived, body = {
      name: state.take ? state.take.name : "", debuzz: $("pcDebuzz").checked, strength: parseFloat($("pcStrength").value),   // 1562: a batch has none
      upscale: $("pcUpscale").checked, upscale_mode: $("pcUpMode").value, stems: $("pcStems").checked, stems_mode: $("pcStemsMode").value,
      stems_engines: D && D.stemEngines ? D.stemEngines($("pcStemsMode").value) : "",   // HERESY 3085: the stemmer node's engines
      // HERESY 1148, 1169: the de-esser as the Remaster step has it when the chain splits stems (a voice of its own); without
      // them a single file has none, and the record says off instead of a de-ess that never ran
      remaster: D && D.remasterSettings ? Object.assign(D.remasterSettings(), { deess: $("pcStems").checked && !!D.chainDeess && D.chainDeess() }) : {},
      upscale_end: $("pcUpEnd").checked, upscale_end_mode: $("pcUpEndMode").value,
      inspect: $("pcInspect").checked, spectrum: $("pcSpectrum").checked, gloss: $("pcGloss").checked };
    var fr = chain.hooks.frame ? chain.hooks.frame() : null;   // HERESY 1055
    if (fr) { body.period = fr.period; body.rate = fr.rate; }
    return body;
  }
  function runChain() {
    if (!state.take) return;
    if (wayHeld()) return;                           // HERESY 2127
    if (wayEmpty()) return;                          // HERESY 1598
    if (CV.target && chainNode(CV.target) && runUntil(CV.target)) return;   // HERESY 1571: up to the target
    if (pipeOf()) { var pb = pipeBody(); if (pb) startChain(pb); return; }   // HERESY 1553
    saveChainPrefs();
    startChain(chainBody());
  }

  // ---- HERESY 1562: the chain on many takes, one after another on Forge
  var BATCH = { timer: 0, was: "" };
  function batchBody(names) {
    if (wayHeld()) return null;                      // HERESY 2127
    var b = pipeOf() ? pipeBody() : (saveChainPrefs(), chainBody());
    if (!b) return null;
    delete b.name;
    b.names = names;
    b.profile = PIPE.on || "classic";
    return b;
  }
  // HERESY 1795: the DAW is a beta (Viktor 25.10.2026): its badge, one tip
  var BETA_TIP = "Beta: we make our songs here every day, and it is all still growing; what it keeps and how it looks may change in a later release.";
  function betaBadge(cls) { return '<span class="beta-badge' + (cls ? " " + cls : "") + '" data-tip="' + esc(tr(BETA_TIP)) + '">' + esc(tr("beta")) + "</span>"; }
  function titleOf(n) { var t = (window.ruachTakes ? window.ruachTakes() : []).filter(function (x) { return x.name === n; })[0]; return t ? t.title : n; }
  // ---- HERESY 1955 (Viktor 30.10.2026: «в моём примере 13 треков в пространстве. Это сколько времени всё это будет херачиться?… ограничиться,
  // как и в Видеографе, выбором одного трека, настроить и протестить под ним воркфлоу, а вот потом… бакета, в который пользователь может сложить от
  // одного… до 10 треков, и вот тогда только гнать батчем»): the bucket, up to ten takes kept in this browser; the take in hand put in from here,
  // checked takes from the Librarian's menu; the way runs on them one after another, asked first
  var BK = { names: [], max: 10, el: null }, BK_KEY = "yue2.refinerBucket";
  function bucketRecall() { try { BK.names = (JSON.parse(localStorage.getItem(BK_KEY) || "[]") || []).filter(function (n) { return typeof n === "string" && n; }).slice(0, BK.max); } catch (e) { BK.names = []; } }
  function bucketStore() { try { localStorage.setItem(BK_KEY, JSON.stringify(BK.names)); } catch (e) { /* private mode */ } }
  function bucketCount() { var n = $("pcBucketN"); if (n) n.textContent = String(BK.names.length); if (BK.el && !BK.el.hidden) bucketPaint(); }
  function bucketAdd(names) {                         // the number put in; what did not fit said
    var put = 0, full = 0;
    (names || []).forEach(function (n) { if (!n || BK.names.indexOf(n) >= 0) return; if (BK.names.length >= BK.max) { full++; return; } BK.names.push(n); put++; });
    bucketStore(); bucketCount();
    var say = tr("{0} into the bucket ({1} of {2})").replace("{0}", put).replace("{1}", BK.names.length).replace("{2}", BK.max) +
      (full ? " \u00b7 " + tr("{0} did not fit: ten at most").replace("{0}", full) : "");
    if (chain.hooks && chain.hooks.toast) chain.hooks.toast(say, full && !put ? "bad" : "");
    return put;
  }
  function bucketOut(name) { BK.names = BK.names.filter(function (n) { return n !== name; }); bucketStore(); bucketCount(); }
  function bucketPaint() {
    var b = BK.el;
    if (!b) return;
    var inHand = state.take && state.take.name, can = !!inHand && BK.names.indexOf(inHand) < 0 && BK.names.length < BK.max;
    b.querySelector(".bk-n").textContent = BK.names.length + " / " + BK.max;
    b.querySelector(".bk-list").innerHTML = BK.names.length ? BK.names.map(function (n) {
      return '<div class="bk-row"><span class="bk-title" translate="no">' + esc(titleOf(n)) + '</span><button type="button" class="btn ghost small" data-bk-out="' + esc(n) + '" data-tip="' + esc(tr("Out of the bucket")) + '">\u2715</button></div>';
    }).join("") : '<p class="row-hint">' + esc(tr("Empty. Tune the way on one take, then put it in here, or check takes in the Librarian and put them in from its menu.")) + "</p>";
    b.querySelector("[data-bk=add]").disabled = !can;
    b.querySelector("[data-bk=empty]").disabled = !BK.names.length;
    var run = b.querySelector("[data-bk=run]");
    run.disabled = !BK.names.length || chainBusy();
    run.textContent = tr("Run the way on {0}").replace("{0}", BK.names.length);
  }
  function bucketOpen() {
    if (!BK.el) {
      var veil = document.createElement("div"), b = document.createElement("div");
      veil.className = "bk-veil"; veil.hidden = true;
      b.className = "bk-box"; b.hidden = true; b.setAttribute("role", "dialog"); b.setAttribute("aria-modal", "true");
      b.innerHTML = '<div class="bk-head"><strong>' + esc(tr("The bucket")) + '</strong><span class="bk-n mono"></span><span class="spacer"></span>' +
        '<button type="button" class="btn ghost small" data-bk="close">' + esc(tr("Close")) + '</button></div><div class="bk-list"></div>' +
        '<div class="bk-acts"><button type="button" class="btn ghost small" data-bk="add">' + esc(tr("+ The take in hand")) + '</button>' +
        '<button type="button" class="btn ghost small" data-bk="empty">' + esc(tr("Empty it")) + '</button><span class="spacer"></span>' +
        '<button type="button" class="btn primary small" data-bk="run"></button></div>' +
        '<p class="row-hint">' + esc(tr("One after another on Forge, the way in hand as it is set now; Stop lets the take in hand finish.")) + "</p>";
      document.body.appendChild(veil); document.body.appendChild(b);
      var shut = function () { b.hidden = true; veil.hidden = true; };
      veil.addEventListener("click", shut);
      b.addEventListener("click", function (e) {
        var out = e.target.closest("[data-bk-out]"), k = e.target.closest("[data-bk]");
        if (out) { bucketOut(out.dataset.bkOut); return; }
        if (!k) return;
        if (k.dataset.bk === "close") shut();
        else if (k.dataset.bk === "add" && state.take) bucketAdd([state.take.name]);
        else if (k.dataset.bk === "empty") { BK.names = []; bucketStore(); bucketCount(); }
        else if (k.dataset.bk === "run") { shut(); batchAsk(BK.names.slice()); }
      });
      RuachEsc.on(b, shut);
      BK.el = b; BK.veil = veil;
    }
    BK.el.hidden = false; BK.veil.hidden = false;
    bucketPaint();
  }
  function batchAsk(names) {                          // HERESY 1955: the bucket's takes, asked first
    if (!Array.isArray(names)) { bucketOpen(); return; }
    if (wayHeld()) return;                           // HERESY 2127
    if (wayEmpty()) return;                          // HERESY 1598
    if (!names.length) { chain.hooks.toast && chain.hooks.toast(tr("No takes here to refine"), "bad"); return; }
    var text = tr(CV.on ? "Run this way on {0} takes?" : "Run this chain on {0} takes?").replace("{0}", names.length) + "\n\n" + tr("The bucket:") + " " +
      names.map(titleOf).join(" \u00b7 ") + "\n\n" + tr("One after another on Forge; Stop lets the take in hand finish.");
    window.HeresyDialog.confirm(text, { ok: tr("Run on {0}").replace("{0}", names.length), cancel: tr("Cancel") }).then(function (yes) { if (yes === true) startBatch(names); });
  }
  function startBatch(names) {
    var body = batchBody(names);
    if (!body) return Promise.resolve(null);
    return fetch("/lab/chain/batch", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) })
      .then(function (r) { return r.json().then(function (b) { if (!r.ok) throw new Error(b.error || r.status); return b; }); })
      .then(function (b) { paintBatch(b); watchBatch(); return b; })
      .catch(function (e) { chain.hooks.toast && chain.hooks.toast(tr("The batch did not start: {0}").replace("{0}", e.message), "bad"); return null; });
  }
  function paintBatch(b) {
    var box = $("pcBatchSay");
    if (!box) return;
    if (!b || b.status === "none" || !b.items) { box.hidden = true; box.innerHTML = ""; return; }
    var items = b.items, done = items.filter(function (x) { return x.status === "done"; }).length, bad = items.filter(function (x) { return x.status === "failed"; }).length,
        cur = items.filter(function (x) { return x.status === "running"; })[0], run = b.status === "running";
    var left = (b.left || []).length, held = !run && !!b.busy && left > 0;   // HERESY 3074: stopped where the cards were busy, what is left kept for one answer
    BATCH.last = b;
    box.hidden = false;
    box.innerHTML = '<span class="pc-bar' + (run ? " is-running" : bad ? " is-failed" : "") + '"><i style="width:' + Math.round(100 * (done + bad) / Math.max(1, items.length)) + '%"></i></span>' +
      "<span>" + esc(run ? tr("Batch: {0} of {1} done").replace("{0}", done + bad).replace("{1}", items.length) : b.status === "stopped" ? tr("Batch stopped: {0} of {1} done").replace("{0}", done + bad).replace("{1}", items.length)
        : tr("Batch done: {0} takes").replace("{0}", items.length)) + "</span>" +
      (bad ? '<span class="is-bad"> \u00b7 ' + esc(tr("{0} failed").replace("{0}", bad)) + "</span>" : "") +
      (cur ? '<span> \u00b7 ' + esc(tr("now:")) + ' <b translate="no">' + esc(titleOf(cur.name)) + "</b></span>" : "") +
      (held ? '<span class="is-bad"> \u00b7 ' + esc(tr("the cards are busy: {0} left").replace("{0}", left)) + '</span> <button type="button" class="btn ghost small" id="pcBatchBusy">' +
        esc(tr("Choose…")) + "</button>" : "") +
      (run && !b.stop ? ' <button type="button" class="btn ghost small" id="pcBatchStop">' + esc(tr("Stop")) + "</button>" : "");
  }
  function watchBatch() {
    clearTimeout(BATCH.timer);
    fetch("/lab/chain/batch", { priority: "low" }).then(function (r) { return r.json().then(function (b) { if (!r.ok) throw new Error(b.error || "HTTP " + r.status); return b; }); }).then(function (b) {   // HERESY 3463
      paintBatch(b);
      if (b.status === "running") { BATCH.was = b.id; BATCH.timer = setTimeout(watchBatch, 3000); return; }
      if (BATCH.was && BATCH.was === b.id) {           // the end of the one watched: said once
        BATCH.was = "";
        if (b.busy && (b.left || []).length) {         // HERESY 3074: a way refused by busy cards: one question for it and the takes after it
          if (window.HeresyDerived) window.HeresyDerived.refresh();
          batchBusy(b);
          return;
        }
        var bad = (b.items || []).filter(function (x) { return x.status === "failed"; }).length;
        chain.hooks.toast && chain.hooks.toast(tr("Batch done: {0} takes").replace("{0}", (b.items || []).length) + (bad ? " \u00b7 " + tr("{0} failed").replace("{0}", bad) : ""), bad ? "bad" : "");
        if (window.RuachChime) window.RuachChime.ring(!bad);
        if (window.HeresyDerived) window.HeresyDerived.refresh();
      }
    }).catch(function () { if (BATCH.was) BATCH.timer = setTimeout(watchBatch, 5000); });   // HERESY 3463: a batch going is asked again; an older lab: no batches
  }
  // HERESY 3074 (the batch passed no card choice to its ways, and a way refused by busy cards failed with no offer, the next takes failing the same way):
  // the batch stopped where a way was refused, its offer and what is left kept; asked once in the Studio's dialog, the choice (the processor, a wait
  // for a card) runs what is left, the same way as sent, with it (POST /lab/chain/batch/again); Cancel leaves them, said on the batch's line
  function batchBusy(b) {
    if (!b || !b.busy || !(b.left || []).length || BATCH.asking || !window.HeresyDialog || !window.HeresyDialog.cardsBusy) return;
    BATCH.asking = true;
    var n = b.left.length, first = titleOf(b.left[0]);
    var more = n > 1 ? tr("The batch stopped at “{0}”: your choice goes for it and the takes after it ({1} in all).").replace("{0}", first).replace("{1}", n)
      : tr("The batch stopped at “{0}”: your choice goes for it.").replace("{0}", first);
    window.HeresyDialog.cardsBusy(b.busy, { more: more }).then(function (hw) {
      BATCH.asking = false;
      if (hw !== "cpu" && hw !== "wait") return;
      fetch("/lab/chain/batch/again", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ hw: hw }) })
        .then(function (r) { return r.json().then(function (x) { if (!r.ok) throw new Error(x.error || r.status); return x; }); })
        .then(function (x) { paintBatch(x); watchBatch(); })
        .catch(function (e) { chain.hooks.toast && chain.hooks.toast(tr("The batch did not start: {0}").replace("{0}", e.message), "bad"); });
    }, function () { BATCH.asking = false; });
  }
  window.ruachBatchBusy = batchBusy;                   // for the checks

  // ---- HERESY 1553: the chain's profiles. The pipelines the Studio ships and the plugins bring (the lab's GET /refiner/profiles,
  // «pipelines»), checked there against the steps that are here; the one chosen and its bypassed steps kept in this browser
  // HERESY 2127 (audit 06.11.2026): loaded once the lab's list has come (a 404 of an older lab counts: no pipelines there); failed, the reason
  // the last ask got no list (the lab down or restarting), the one in hand kept and asked for again
  var PIPE = { list: [], on: "", off: {}, loaded: false, failed: "", tries: 0, timer: 0 }, PIPE_KEY = "yue2.chainPipe";
  function pipeRecall() { try { var p = JSON.parse(localStorage.getItem(PIPE_KEY) || "{}") || {}; PIPE.on = String(p.on || ""); PIPE.off = p.off || {}; } catch (e) { /* none kept */ } }
  function pipeStore() { try { localStorage.setItem(PIPE_KEY, JSON.stringify({ on: PIPE.on, off: PIPE.off })); } catch (e) { /* private mode */ } }
  function pipeOf() { return PIPE.on ? PIPE.list.filter(function (p) { return p.id === PIPE.on; })[0] || null : null; }
  function pipeOff() { var p = pipeOf(); return p ? PIPE.off[p.id] || [] : []; }
  function pipeSteps() { var off = pipeOff(), p = pipeOf(); return p ? p.pipeline.filter(function (x, i) { return off.indexOf(i) < 0; }) : []; }
  function pipeNode(st) { return st.step === "plugin" ? "pl-" + st.plugin + "-" + st.sid + "Panel" : KIND_NODE[st.step] || st.step + "Panel"; }
  function pipeRealm(p) {                                // HERESY 2336: the realm a pipeline's steps are bound to ("" for none), from the lab's /plugins
    var r = "";
    (p.pipeline || []).forEach(function (x) { var s = x.step === "plugin" && plug ? plug.steps[pipeNode(x)] : null; if (s && s.spec && s.spec.realm) r = s.spec.realm; });
    return r;
  }
  function pipeIdx(id) { var p = pipeOf(), out = []; if (p) p.pipeline.forEach(function (x, i) { if (pipeNode(x) === id) out.push(i); }); return out; }
  function pipeStep(x) { return STEPS.filter(function (s) { return s.id === pipeNode(x); })[0] || null; }
  function pipeBuiltin(x) { var s = pipeStep(x); return !!(s && s.builtin); }
  function pipeName(x) { if (x.step !== "plugin") return NAMES[x.step] || x.step; var s = pipeStep(x); return s ? s.label : x.sid; }
  var PIPE_MODE = { four: "four stems", six: "six stems", eight: "eight stems", vocals: "vocals" }, PIPE_PRESET = { balanced: "balanced", flat: "flat", vocal_forward: "vocal forward", instrumental_focus: "instrumental focus", shamanic: "shamanic" };
  function pipeModes(x) {
    if (x.step === "debuzz") return [Math.round((x.strength || 0.8) * 100) + " %"];
    if (x.step === "upscale") return [x.mode || "subtle"].concat(x.end ? ["at the end"] : []);
    if (x.step === "stems") return [x.set ? "the set in hand" : PIPE_MODE[x.mode || "eight"] || x.mode];
    if (x.step === "daw") return [x.mix === "current" ? "as the DAW is set" : "neutral"];
    if (x.step === "gate") return [(x.params || {}).character || "tape"];
    if (x.step === "remaster") return [PIPE_PRESET[(x.settings || {}).preset || "balanced"] || (x.settings || {}).preset];
    return [];
  }
  function pipeToggle(ix) {
    var p = pipeOf();
    if (!p || !ix.length) return;
    var off = (PIPE.off[p.id] || []).slice(), all = ix.every(function (i) { return off.indexOf(i) >= 0; });
    ix.forEach(function (i) { var k = off.indexOf(i); if (all && k >= 0) off.splice(k, 1); else if (!all && k < 0) off.push(i); });
    PIPE.off[p.id] = off;
    pipeStore();
    pipePaint();
  }
  var FOLD_KEY = "yue2.chainFold";                  // HERESY 1569
  function foldKept() { try { return localStorage.getItem(FOLD_KEY) === "1"; } catch (e) { return false; } }
  function foldSet(on) {
    var c = $("postChain"), b = $("pcFold"), say = $("pcFoldSay");
    if (!c || !b) return;
    c.classList.toggle("is-folded", !!on);
    b.setAttribute("aria-expanded", String(!on)); b.textContent = on ? "\u25b8" : "\u25be";
    b.dataset.tip = on ? tr("Unfold the chain's row") : tr("Fold the chain's row");
    if (say) say.textContent = on ? chainSay() : "";
    try { localStorage.setItem(FOLD_KEY, on ? "1" : ""); } catch (e) { /* private mode */ }
  }
  function pipePaint() {
    var box = $("postChain"), p = pipeOf(), row = $("pcPipe"), say = $("pcProfSay"), wait = wayPending();
    if (!box || !row) return;
    box.classList.toggle("is-pipe", !!p || wait);     // HERESY 2127: a pipeline still coming is no classic chain either
    var own = p && p.group !== "public" && p.group !== "builtin" && p.group !== "own", off = pipeOff();   // 1570: My way in the page's words
    row.innerHTML = !p ? "" : p.pipeline.map(function (x, i) {
      var mine = x.step === "plugin" && !pipeBuiltin(x), out = off.indexOf(i) >= 0;
      return '<label class="pc-node pc-pipe-node' + (out ? " is-off" : "") + (x.step === "remaster" ? " is-req" : "") + '" data-pipe-i="' + i + '"><input type="checkbox" data-pipe-on="' + i + '"' + (out ? "" : " checked") + " /> " +
        "<span" + (mine ? ' translate="no"' : "") + ">" + esc(pipeName(x)) + "</span>" + pipeModes(x).map(function (w) { return " <em>" + esc(w) + "</em>"; }).join("") + "</label>";
    }).join('<span class="pc-arrow">\u203a</span>');
    if (say) {
      say.textContent = p ? p.tip || p.say || "" : wait ? waitWord() : "";
      if (own) say.setAttribute("translate", "no"); else say.removeAttribute("translate");
    }
    var sel = $("pcProfile");
    if (sel && sel.value !== PIPE.on) sel.value = PIPE.on;
    if ($("postChain") && $("postChain").classList.contains("is-folded") && $("pcFoldSay")) $("pcFoldSay").textContent = chainSay();   // 1569
    if (typeof cvPaint === "function") cvPaint();
  }
  // HERESY 2570 (the UIX audit, item 64): a plugin's pipeline under its plugin's name, unless its own name says whose it is (a plugin's name is not repeated before its own pipeline's name)
  function pipeLabel(p) {
    var pn = p.plugin_name || "", nm = String(p.name || ""), head = nm.split(/\s*\u00b7\s*/)[0];
    return pn && nm.indexOf(pn) !== 0 && head !== pn.split(/\s+/).pop() ? pn + " \u00b7 " + nm : nm;
  }
  function pipeFill() {
    var sel = $("pcProfile");
    if (!sel) return;
    // HERESY 2336: a pipeline of one realm's steps (the Reader's speech chain) is offered only for a take of that realm; the one in hand always stays
    var fits = function (p) { var r = pipeRealm(p); return !r || r === (state.takeRealm || "") || p.id === PIPE.on; };
    var ours = PIPE.list.filter(function (p) { return (p.group === "public" || p.group === "builtin") && fits(p); }),
      theirs = PIPE.list.filter(function (p) { return p.group !== "public" && p.group !== "builtin" && p.id !== "own" && fits(p); });
    sel.innerHTML = (CV.on ? "" : '<option value="">Classic chain</option>') + (PIPE.own ? '<option value="own">My way</option>' : "") + ours.map(function (p) { return '<option value="' + esc(p.id) + '">' + esc(p.name) + "</option>"; }).join("") +
      theirs.map(function (p) {
        return '<option value="' + esc(p.id) + '" translate="no">' + esc(pipeLabel(p)) + "</option>"; }).join("") +
      (!PIPE.loaded && wayPending() ? '<option value="' + esc(PIPE.on) + '" disabled>' + esc(waitWord()) + "</option>" : "") +   // HERESY 2127: the one in hand, still coming (once the list is here it is decided below, nothing left saying it loads)
      // HERESY 2199 (the neutral-value pass): the lab's list refused while the way in hand is the classic chain or My way: the list says the
      // pipelines did not load and why, in the list's row and in the canvas's pick alike (the say line under the row is hidden outside is-pipe)
      (PIPE.failed && !wayPending() ? '<option value="-pipes-failed" disabled>' + esc(tr("The pipelines did not load: {0}").replace("{0}", failWord(PIPE.failed))) + "</option>" : "");
    // HERESY 2127 (audit 06.11.2026: after F5 the way in hand was lost and Run the way sent the classic chain): nothing is decided about the way in
    // hand before the lab's list has come; until then it stays in hand as it was kept (My way is in the list from the start: ownRecall)
    if (!pipeOf() && PIPE.loaded) {                   // HERESY 1599: a pipeline gone (own plugins off) leaves My way in hand on the canvas
      if (CV.on && PIPE.on && PIPE.on !== "own") { if (!PIPE.own) PIPE.own = { pipeline: [], source: "take" }; PIPE.on = "own"; ownSync(); return; }
      PIPE.on = "";
    }
    sel.value = PIPE.on;
    pipePaint();
  }
  function pipeLoad() {
    if (!window.fetch) return;
    clearTimeout(PIPE.timer);
    fetch("/lab/refiner/profiles", { priority: "low" }).then(function (r) {
      if (r.status === 404) return {};                // an older lab: the classic chain only
      // HERESY 2127: any other refusal is no answer that there are no pipelines (an empty list kept the one in hand from coming back)
      return r.json().then(function (b) { if (!r.ok) throw new Error((b && b.error) || "HTTP " + r.status); return b; }, function () { throw new Error("HTTP " + r.status); });
    }).then(function (d) {
      PIPE.list = (Array.isArray(d.pipelines) ? d.pipelines : []).filter(function (p) { return !(window.HeresyPro && window.HeresyPro.off()) || p.group === "public" || p.group === "builtin"; });   // HERESY 1599
      if (PIPE.own) PIPE.list.push(ownEntry());     // HERESY 1570
      PIPE.loaded = true; PIPE.failed = ""; PIPE.tries = 0;
      pipeFill();
    }, function (e) {                                 // HERESY 2127: the lab down or restarting: the way in hand kept as it is, said, asked again
      PIPE.failed = failOf(e);                        // HERESY 2198: no answer said in the page's language
      if (!PIPE.loaded && PIPE.tries++ < 12) PIPE.timer = setTimeout(pipeLoad, 10000);
      pipeFill();
    }).catch(function () { /* a paint that failed is no list that failed */ });
  }
  function dawNow() {                                // the DAW «as set now»: the mix it holds for this take, else the lab mixes neutrally
    var M = window.HeresyMixer, s = M && M.state ? M.state() : null;
    return s && state.take && s.take === state.take.name && s.strips && s.strips.length ? M.value() : "current";
  }
  function pipeBody(untilNode) {
    var p = pipeOf(), off = pipeOff(), D = window.HeresyDerived, out = [], until = null;
    if (!p) return null;                              // 1562: a batch has no take in hand
    var stop = false;                                 // HERESY 1954: a muted step stops the way there (what follows takes its output); a muted check is left out
    p.pipeline.forEach(function (x, i) {
      if (off.indexOf(i) >= 0 || stop) return;
      if (CV.muted[pipeNode(x)]) { if (!CHECKS[x.step]) stop = true; return; }
      var s = JSON.parse(JSON.stringify(x));
      if (s.step === "daw" && s.mix === "current") s.mix = dawNow();
      if (s.step === "remaster") s.settings = Object.assign(D && D.remasterSettings ? D.remasterSettings() : {}, s.settings || {});   // the profile's preset over the step's own settings
      if (s.step === "stems" && !s.set && D && D.stemEngines && D.stemEngines(s.mode || "eight")) s.engines = D.stemEngines(s.mode || "eight");   // HERESY 3085: the node's engines
      if (untilNode && pipeNode(x) === untilNode) until = out.length;
      out.push(s);
    });
    if (!out.length || (untilNode && until === null)) return null;
    var body = { name: state.take ? state.take.name : "", pipeline: out };
    if (untilNode) body.until = until;
    var fr = chain.hooks.frame ? chain.hooks.frame() : null;   // HERESY 1055: the model's frame for the Debuzz
    if (fr) { body.period = fr.period; body.rate = fr.rate; }
    return body;
  }
  function startChain(body) {
    chain.lastBody = body;                           // HERESY 3020 (the review): run again with the card steps' choice
    $("pcRun").disabled = true;
    fetch("/lab/chain", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) })
      .then(function (r) { return r.json().then(function (b) { if (!r.ok) throw new Error(b.error || r.status); return b; }); })
      .then(function (job) { chain.started = body.name; if (state.take && state.take.name === body.name) paintChain(job); watchChain(body.name); })   // HERESY 3463: the take it was asked for
      .catch(function (e) { $("pcRun").disabled = false; chain.hooks && chain.hooks.toast && chain.hooks.toast("The chain did not start: " + e.message, "bad"); });
  }

  // HERESY 2105 (Viktor's debug journal of 05.11.2026: refiner/profiles, chain/batch and audio/devices, with section/live, ended last on every load and
  // held the line while the page came up): what only the Refiner shows is asked when the Refiner is open, after the page's first paint; never before
  var OPENED = { done: false, wait: [] };
  function whenOpen(fn) {
    if (OPENED.done) return fn();
    OPENED.wait.push(fn);
    if (OPENED.wait.length > 1) return;
    var go = function () {
      if (OPENED.done || document.body.dataset.tab !== "post") return;
      OPENED.done = true;
      var list = OPENED.wait.splice(0);
      list.forEach(function (f) { try { f(); } catch (e) { if (window.console) console.warn("Refiner:", e); } });
    };
    var after = window.ruachAfterPaint || function (f) { setTimeout(f, 0); };
    after(go);
    if (window.MutationObserver) new MutationObserver(function (m, obs) { if (document.body.dataset.tab === "post") { obs.disconnect(); after(go); } })
      .observe(document.body, { attributes: true, attributeFilter: ["data-tab"] });
  }
  window.ruachRefinerAsked = function () { return OPENED.done; };   // for the checks

  function init(hooks) {
    chain.hooks = hooks || {};
    var bar = $("postSteps");
    if (!bar) return;
    bar.parentNode.insertBefore(chainMarkup(), bar);
    $("pcRun").addEventListener("click", runChain);
    foldSet(foldKept());                              // HERESY 1569: the chain's row folded or not, as it was left
    $("pcFold").addEventListener("click", function () { foldSet(!$("postChain").classList.contains("is-folded")); });
    pipeRecall();                                    // HERESY 1553: the chain's profiles
    ownRecall();                                     // HERESY 1570
    $("pcProfile").addEventListener("change", function () {
      var was = flowKey();
      if (CV.on && CV.posBy) CV.posBy[was] = CV.pos;   // HERESY 1957: the flow left keeps its layout
      PIPE.on = this.value; pipeStore();
      if (CV.on) { CV.pos = (CV.posBy && CV.posBy[flowKey()]) || {}; cvStore(); var h = $("postCanvas") && $("postCanvas").querySelector(".pcv-nodes"); if (h) h.dataset.html = ""; }   // HERESY 1951: laid out anew by its way (1957: its own when it has one)
      pipePaint();
    });
    $("pcPipe").addEventListener("change", function (e) { var b = e.target.closest("[data-pipe-on]"); if (b) pipeToggle([+b.dataset.pipeOn]); });
    whenOpen(pipeLoad);                              // HERESY 2105: the Refiner's three asks once the Refiner is open, after the first paint
    $("pcBatch").addEventListener("click", function () { bucketOpen(); });  // HERESY 1562; 1955: the bucket
    bucketRecall(); bucketCount();
    $("pcWayNew").addEventListener("click", wayNew);   // HERESY 1598
    $("postChain").addEventListener("click", function (e) { if (e.target.closest("#pcBatchBusy")) batchBusy(BATCH.last); });   // HERESY 3074: asked again from its line
    $("postChain").addEventListener("click", function (e) {
      if (!e.target.closest("#pcBatchStop")) return;
      e.target.disabled = true;
      fetch("/lab/chain/batch/stop", { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" }).then(function (r) { return r.json(); }).then(paintBatch, function () { /* said on the next look */ });
    });
    whenOpen(watchBatch);                            // a batch running when the page opened (HERESY 2105: asked as the Refiner opens)
    // HERESY 2118: a batch running through a reload is watched from the boot, the Refiner opened or not: one low ask after the first paint, and only
    // a running one is followed (every 3 s, as watchBatch does), so its end is said, rung and its takes refreshed (2105 asked only as the Refiner opened)
    (window.ruachAfterPaint || function (f) { setTimeout(f, 0); })(function () {
      if (OPENED.done) return;                       // the Refiner opened as the page came up: its own ask has it
      fetch("/lab/chain/batch", { priority: "low" }).then(function (r) { return r.ok ? r.json() : null; }).then(function (b) {
        if (!b || b.status !== "running" || BATCH.was) return;
        paintBatch(b);
        BATCH.was = b.id;
        clearTimeout(BATCH.timer); BATCH.timer = setTimeout(watchBatch, 3000);
      }).catch(function () { /* an older lab: no batches; the Refiner asks again as it opens */ });
    });
    $("postChain").addEventListener("change", function (e) { if (e.target.id !== "pcDebuzz") saveChainPrefs(); if (e.target.id === "pcStems") paintRemasterSay(); cvPaint(); });
    $("postChain").addEventListener("mouseenter", paintRemasterSay);
    if ($("remasterPanel")) { $("remasterPanel").addEventListener("change", paintRemasterSay); $("remasterPanel").addEventListener("input", paintRemasterSay); }
    paintRemasterSay();
    paintBar();
    bar.addEventListener("click", function (e) {
      var b = e.target.closest("[data-step-panel]");
      if (b) select(b.dataset.stepPanel);
      else if (e.target.closest("[data-tree-step]")) select(TREE);   // HERESY 1540
      else if (e.target.closest("[data-cmp-step]")) select(CMP);     // HERESY 2949
    });
    auPanel();                                       // HERESY 1512: the Audio I/O's panel, made here (the lab answers it)
    STEPS.forEach(function (s) { var p = $(s.id); if (p) p.classList.add("is-step"); });
    window.addEventListener("heresy-step", function (e) {
      if (!state.take || e.detail.name !== state.take.name) return;
      state.done[e.detail.step] = true;
      paint();
    });
    window.addEventListener("heresy-derived", function (e) {
      if (!state.take || e.detail.name !== state.take.name) return;
      var kinds = {};
      e.detail.files.forEach(function (f) { kinds[f.kind] = true; if (f.step) kinds[f.step] = true; });   // 1460: a plugin's step
      STEPS.forEach(function (s) { if (s.plugin) state.done[s.step] = !!kinds[s.step]; });
      paintPluginSources();
      state.done.stems = !!kinds.stems;
      state.done.remaster = !!kinds.remaster;
      state.done.upscale = !!kinds.upscale;
      state.done.debuzz = !!kinds.debuzz;
      state.done.gate = !!kinds.gate;                 // HERESY 1547
      paint();
    });
    select(recall() || STEPS[0].id);
    window.addEventListener("heresy-derived", paintTree);   // HERESY 1540: its count as the branches come
    document.addEventListener("click", function (e) { var mb = e.target.closest && e.target.closest("#derivedTree [data-dv-mon], .nd-out [data-dv-mon]"); if (mb) monRow(mb); });   // HERESY 1548; 1964: a node's output too
    window.addEventListener("heresy-derived", function () { if (MON.on) monPaintRows(MON.on); });
    whenOpen(function () {                           // HERESY 2105: the monitor's device, asked as the Refiner opens
      fetch("/lab/audio/devices", { priority: "low" }).then(function (r) { return r.json(); }).then(function (d) { monSet((d.monitor || {}).out || ""); }, function () { /* no lab: no monitor */ });
    });
    loadPlugins();                                   // HERESY 1460
    document.addEventListener("change", function (e) { if (e.target.closest && e.target.closest('[data-def-check="yue2.daw.next"]')) plugNextMoved(); });   // HERESY 3242: the switch moved
    document.addEventListener("click", function (e) { if (e.target.closest && e.target.closest("#defaultsReset")) setTimeout(plugNextMoved, 0); });   // its Reset too
    window.addEventListener("storage", function (e) { if (!e.key || e.key === "yue2.daw.next") plugNextMoved(); });   // another tab of the Studio moved it
    cvInit();                                        // HERESY 1506
  }

  function paintBar() {
    var bar = $("postSteps");
    bar.innerHTML = STEPS.map(function (s, i) {
      var own = s.plugin && !s.builtin ? ' translate="no"' : "";   // HERESY 1460: a plugin's words are its own (1553: the Studio's translated)
      var head = !i || STEPS[i - 1].group !== s.group ? '<span class="ps-group">' + GROUPS[s.group || "finish"] + "</span>" : "";   // HERESY 1461
      return head + (i ? '<span class="ps-arrow" aria-hidden="true">›</span>' : "") +
        '<button type="button" role="tab" class="ps-step' + (s.plugin ? " is-plugin" : "") + '" data-step-panel="' + s.id + '"><span class="ps-mark">' + (i + 1) +
        '</span><span class="ps-text"' + own + '><span class="ps-name">' + esc(s.label) + (s.id === "dawPanel" ? betaBadge() : "") + '</span><span class="ps-say">' + esc(s.say) + "</span></span></button>";
    }).join("") +
      // HERESY 1540: what is made from the take, its own place at the column's end
      '<span class="ps-group">This Take</span>' +
      ($(CMP) ? '<button type="button" role="tab" class="ps-step ps-tree ps-cmp" data-cmp-step="1"><span class="ps-mark" aria-hidden="true">\u21c4</span>' +   // HERESY 2949: before the tree, which ends the column (1540)
        '<span class="ps-text"><span class="ps-name">Compare</span><span class="ps-say">A and B side by side</span></span></button>' : "") +
      '<button type="button" role="tab" class="ps-step ps-tree" data-tree-step="1"><span class="ps-mark">0</span>' +
      '<span class="ps-text"><span class="ps-name">Made from This Take</span><span class="ps-say">the branches of every step</span></span></button>' +
      (plug && plug.failed ? '<p class="row-hint ps-plug-failed" role="status">' + esc(plugWord()) + "</p>" : "");   // HERESY 2339
    cvPaint();                                       // HERESY 1506: a plugin's steps are nodes too
  }

  // ---- HERESY 1506 (Viktor 16.10.2026: «По нодам Огранщика… идею ComfyUI расположения нод на канвасе. Вертикально страница на 1080p
  // разрешении не прокручивается, всё под рукой и на глазах. Щёлк по ноде - модальное окно как в Творце с Композитором и музыкантом,
  // навигация вперёд-назад по нодам»): the Refiner as a canvas of nodes beside its list (Canvas / List in the room's head, kept per
  // browser). The take, the import, every step (the Studio's and the plugins') a node where the work flows; thin wires the chain's
  // way, bright ones the way the take in hand went (each branch's source); a node its number, name, what it does, ✓ when done for
  // the take, how many branches it made, a pulse while it runs. A click lifts its panel over the room (moved there while open and
  // put back where it stood: a fixed box inside a transformed ancestor would not hold, 1499); ‹ › and Alt+← → go to the step before
  // and after, Esc or a click beside it back. Dragged nodes stay where put (Arrange lays them out anew)
  var CV = { on: false, pos: {}, open: "", el: null, hold: null, drag: null, quietUntil: 0, timer: 0 };
  var CV_KEY = "yue2.refinerView", CV_POS = "yue2.refinerCanvasPos", NODE_W = 196, NODE_H = 84;
  var NODE_W_SIMPLE = 196, NODE_W_FULL = 300;           // HERESY 1969: FULL's nodes carry their settings, so they are wider (1974: 248…340 as their rows ask, about 300)
  var KIND_NODE = { debuzz: "debuzzPanel", upscale: "upscalePanel", stems: "derivedPanel", remaster: "remasterPanel", daw: "dawPanel", gate: "gatePanel", midi: "midiPanel" };   // 1547; 1834
  var LANE = { debuzzPanel: [1, 0], upscalePanel: [2, 0], derivedPanel: [3, 0], dawPanel: [4, 0], remasterPanel: [4, 1], gatePanel: [3, 1],   // 1547
               spectrumPanel: [1, 2], inspectPanel: [2, 2], glossPanel: [3, 2], audioPanel: [4, 2],   // 1512: the Audio I/O under the Remaster
               "pl-ruach-leadPanel": [1, 1], "pl-ruach-vupscalePanel": [2, 1] };   // HERESY 1553: the stems mended, the second row's way to the gateway
  // HERESY 1569: the nodes laid out by the way the work flows: the take and the chain, the file mended before the split, the split and its
  // stems mended, the stems mixed, the file finished, the looks at it; each column a kind of step in the steps' order, a row as tall as the
  // tallest node and a gap (none over another), the canvas's whole width; the setup and a track from elsewhere at the left's bottom; every
  // place on the canvas's 10 px grid, a drag as well
  var GRID = 10;
  CV.rowH = 110; CV.nodeH = 94; CV.needH = 0;
  // HERESY 1951 (Viktor 30.10.2026: «По вертикали при автовыстройке нод в два раза расстояние между ними можно уменьшить»; «зафиксировать
  // прокрутки как в Комфи… Ctrl+Колесо… до -50 - +150% разрешить скейлинг»): a row as tall as the nodes mostly are and a gap of 24 px (a taller one
  // pushes the next in its column down); the canvas a window as tall as the room has left over a world the nodes stand in, moved by the wheel or
  // a drag on its empty ground, scaled by Ctrl+wheel from 50 % to 250 % about the pointer, kept as it was left
  CV.gap = 24; CV.hs = null; CV.worldW = 0; CV.worldH = 0; CV.z = 1; CV.px = 0; CV.py = 0;
  CV.sel = {}; CV.way = null;                          // HERESY 1951: the nodes selected (Ctrl+drag a frame, Ctrl+click), the way's own nodes
  CV.muted = {}; CV.hover = "";                         // HERESY 1954: the nodes muted (Ctrl+M), the node under the pointer
  var MUTE_KEY = "yue2.refinerMuted", LEG_AT = "yue2.pcvLegendAt";
  try { CV.muted = JSON.parse(localStorage.getItem(MUTE_KEY) || "{}") || {}; } catch (e) { CV.muted = {}; }
  var ZOOM_KEY = "yue2.refinerZoom", ZMIN = 0.5, ZMAX = 2;   // HERESY 1953 (Viktor: «zoom out до 50% от чистого 100%… до 200% общего - потолок»)
  function snap(v) { return Math.round(v / GRID) * GRID; }
  function cvColOf(nd) {
    if (nd.id === "take" || nd.id === "chain") return 0;
    if (nd.id === "importPanel" || nd.id === "audioPanel") return -1;
    if (nd.id === "madePanel" || nd.id === CMP) return 6;   // HERESY 1581; 1951; 2949: the Compare node under it («в последнюю дополнительную колонку вверх»): a column of its own, the last
    // HERESY 1993 (Viktor 01.11.2026: «Статистические и финальные ноды без выходных проводов в авто организации канваса раздели на две колонки и выстрой
    // выходные последней, а статистические предпоследней колонками»): what ends a way, no wire going out of it and a file made (MIDI), under the made node
    if (nd.id === "midiPanel" || (nd.step && nd.step.spec && nd.step.spec.final)) return 6;   // HERESY 1997: a plugin's step that says it ends a way
    var st = nd.step || {}, g = st.group || "finish", stems = !!(st.spec && st.spec.input === "stems") || !!(st.spec && st.spec.stem);
    if (g === "look") return 5;
    if (nd.id === "debuzzPanel" || nd.id === "upscalePanel") return 1;
    if (nd.id === "derivedPanel" || g === "mend") return 2;
    if (nd.id === "dawPanel" || stems) return 3;
    return 4;
  }
  // HERESY 1951 (Viktor 30.10.2026: «чтобы перестраивались ноды в красивый порядок. Всё, что не подключено, смещалось вниз со своей сортировкой»):
  // the way chosen or drawn as the canvas lays it out: its nodes in its order, each check under the step it hangs off (the last step's beside it)
  function wayShape() {
    if (!pipeOf()) return null;                       // the classic chain (the list's) keeps the columns
    var src = waySource(), main = [src], hang = {}, on = {}, last = src;
    on[src] = 1;
    wayNow().forEach(function (st) {
      var id = pipeNode(st);
      if (CHECKS[st.step]) { if (!on[id]) { (hang[last] = hang[last] || []).push(id); on[id] = 1; } return; }
      if (!on[id]) { main.push(id); on[id] = 1; }
      last = id;
    });
    return main.length + Object.keys(hang).length > 1 ? { main: main, hang: hang, on: on } : null;
  }
  function cvLayout(nodes, W, H) {
    var PADX = 20, PADY = 20, rh = CV.rowH, gap = CV.gap, at = {}, byId = {}, top = PADY;
    var fits = function (n) { return (W - 2 * PADX - NODE_W) / (n - 1) >= NODE_W + 16; };
    var hOf = function (nd) { return (CV.hs && CV.hs[nd.id]) || CV.nodeH; };   // HERESY 1951: each node's own height, as last drawn
    nodes.forEach(function (nd) { byId[nd.id] = nd; });
    var ws = wayShape();
    CV.way = ws ? ws.on : null;
    if (ws) {                                         // HERESY 1951: the way along the top, left to right, in rows when it is long
      var main = ws.main.filter(function (id) { return byId[id]; }), hangOf = function (id) { return (ws.hang[id] || []).filter(function (h) { return byId[h]; }); };
      var n = main.length + (hangOf(main[main.length - 1]).length ? 1 : 0), sx = Math.min(NODE_W + 80, (W - 2 * PADX - NODE_W) / Math.max(1, n - 1)), perRow = n;
      if (sx < NODE_W + 24) { sx = NODE_W + 40; perRow = Math.max(1, Math.floor((W - 2 * PADX - NODE_W) / sx) + 1); }
      var rowTop = PADY, rowBottom = PADY;
      main.forEach(function (id, i) {
        var c = i % perRow;
        if (i && !c) rowTop = rowBottom + 40;
        var x = snap(PADX + c * sx), y = snap(rowTop), yb = y + hOf(byId[id]), hs = hangOf(id), yy;
        at[id] = [x, y];
        nodes.forEach(function (nd) { if (nd.clone === id) { at[nd.id] = [x, snap(yb + gap)]; yb = snap(yb + gap) + hOf(nd); } });   // its clones right under it
        if (i === main.length - 1 && hs.length && c + 1 < perRow) {   // the last step's checks beside it
          yy = y; hs.forEach(function (h) { at[h] = [snap(PADX + (c + 1) * sx), snap(yy)]; yy = snap(yy) + hOf(byId[h]) + gap; });
        } else {                                      // the others' under their step
          yy = yb + gap; hs.forEach(function (h) { at[h] = [x, snap(yy)]; yy = snap(yy) + hOf(byId[h]) + gap; });
        }
        rowBottom = Math.max(rowBottom, yb, yy - gap);
      });
      top = snap(rowBottom + 50);                     // what is off the way, under it in its columns
    }
    var rest = nodes.filter(function (nd) { return !at[nd.id]; }), cols = [[], [], [], [], [], [], []], low = [];   // the seventh, the made node's own
    rest.forEach(function (nd) { if (nd.clone) return; var c = cvColOf(nd); if (c < 0) low.push(nd); else cols[c].push(nd); });
    cols[6].sort(function (x, y) { return (x.id === "madePanel" ? 0 : 1) - (y.id === "madePanel" ? 0 : 1); });   // HERESY 1993: the made node atop the outputs
    rest.forEach(function (nd) {                      // a clone right under its own (and its own clones before it)
      if (!nd.clone) return;
      for (var c = 0; c < cols.length; c++) {
        var ids = cols[c].map(function (x) { return x.id; }), i = ids.indexOf(nd.clone);
        if (i < 0) continue;
        var j = i + 1; while (j < cols[c].length && cols[c][j].clone === nd.clone) j++;
        cols[c].splice(j, 0, nd); return;
      }
      cols[4].push(nd);
    });
    if (!fits(cols.length)) { cols[0] = cols[0].concat(cols[1]); cols.splice(1, 1); }   // a narrower canvas: the file mended before the split under the take (1993: the looks and the outputs stay two columns)
    var per = fits(cols.length) ? cols.length : 3;    // too narrow: two bands of three
    var step = (W - 2 * PADX - NODE_W) / Math.max(1, per - 1), bands = [], y0 = top;
    for (var b0 = 0; b0 < cols.length; b0 += per) bands.push(cols.slice(b0, b0 + per));
    bands.forEach(function (band, bi) {
      var bottom = y0;
      band.forEach(function (list, c) {
        var y = y0;
        list.forEach(function (nd, r) {               // on its row, or under a taller one above it with the gap
          y = snap(Math.max(y0 + r * rh, y));
          at[nd.id] = [snap(PADX + c * step), y];
          y += hOf(nd) + gap;
        });
        if (list.length) bottom = Math.max(bottom, y - gap);
      });
      y0 = bottom + (bi < bands.length - 1 ? 30 : 0);
    });
    // HERESY 3570: the zoom's two buttons stand still over the world's top right corner (1951): a node laid out there begins under them
    if (Object.keys(at).some(function (k) { return at[k][0] + NODE_W > W - 130 && at[k][1] < 44; })) {
      Object.keys(at).forEach(function (k) { at[k][1] = snap(at[k][1] + 28); });
      y0 += 28; top += 28;
    }
    var lowH = low.reduce(function (t, nd) { return t + hOf(nd) + gap; }, 0) - (low.length ? gap : 0);
    var under = bands.length > 1 ? y0 + 30 : (cols[0].length ? at[cols[0][cols[0].length - 1].id][1] + hOf(cols[0][cols[0].length - 1]) + gap : top);   // the import and the setup under the first column, or under everything
    CV.needH = snap(Math.max(y0 + PADY, under + lowH + PADY));
    CV.worldH = Math.max(H, CV.needH);                // HERESY 1951: the world the nodes stand in, at least the window's height
    var ly = bands.length > 1 ? under : Math.max(under, CV.worldH - PADY - lowH);   // at the world's bottom left, the legend between them and the take
    low.forEach(function (nd) { at[nd.id] = [snap(PADX), snap(ly)]; ly = snap(ly) + hOf(nd) + gap; });
    return at;
  }
  // HERESY 1508: the chain's nodes: what «up to here» names, and the chain's own check a node is bypassed by (the Remaster always runs)
  var CHAIN_NODE = { debuzzPanel: { until: "debuzz", box: "pcDebuzz", key: "debuzz" }, upscalePanel: { until: "upscale", box: "pcUpscale", key: "upscale" },
                     derivedPanel: { until: "stems", box: "pcStems", key: "stems" }, remasterPanel: { until: "remaster" } };
  function bypassed(id) {
    if (pipeOf()) { var ix = pipeIdx(id), off = pipeOff(); return ix.length > 0 && ix.every(function (i) { return off.indexOf(i) >= 0; }); }   // HERESY 1553
    var c = CHAIN_NODE[id], b = c && c.box && $(c.box); return !!b && !b.checked;
  }
  function chainNode(id) { return pipeOf() ? (pipeIdx(id).length ? { pipe: true, box: true } : null) : CHAIN_NODE[id]; }   // HERESY 1553
  function chainBusy() { return !!($("pcRun") && $("pcRun").disabled); }
  function toggleBypass(id) {
    if (pipeOf()) { pipeToggle(pipeIdx(id)); return; }   // HERESY 1553
    var c = CHAIN_NODE[id], b = c && c.box && $(c.box);
    if (!b) return;
    b.checked = !b.checked;
    b.dispatchEvent(new Event("change", { bubbles: true }));   // kept as a click on the chain's own check is: its prefs, the remaster's line
    cvPaint();
  }
  function runUntil(id) {
    if (wayHeld()) return false;                     // HERESY 2127
    if (pipeOf()) {                                  // HERESY 1553: the pipeline up to this node's last step in it
      var pb = state.take && !chainBusy() ? pipeBody(id) : null;
      if (!pb) return false;
      startChain(pb);
      return true;
    }
    var c = CHAIN_NODE[id];
    if (!c || !state.take || chainBusy()) return false;
    saveChainPrefs();
    var body = chainBody();
    body.until = c.until;
    if (c.key) body[c.key] = true;                   // the node run up to runs, bypassed or not
    body.inspect = body.spectrum = body.gloss = false;   // up to here and no further
    startChain(body);
    return true;
  }
  // HERESY 1523: how the room opens, the Engine's Refiner Room tab: as it was left (the default), always the list, always the canvas
  var OPENS_KEY = "yue2.refinerOpens";
  function recallOpens() { try { return localStorage.getItem(OPENS_KEY) || "last"; } catch (e) { return "last"; } }
  function openAs() {                                // HERESY 1959: the list when chosen, else the canvas (1581's room; «as it was left» gone)
    return recallOpens() !== "list";
  }
  function opensInit() {
    var box = $("refinerOpens");
    if (!box) return;
    var now = recallOpens();
    Array.prototype.forEach.call(box.querySelectorAll('input[name="refinerOpens"]'), function (r) { r.checked = r.value === (now === "list" ? "list" : "canvas"); });
    box.addEventListener("change", function (e) {
      var r = e.target.closest('input[name="refinerOpens"]');
      if (!r) return;
      try { localStorage.setItem(OPENS_KEY, r.value); } catch (x) { /* private mode */ }
      if ((r.value === "canvas") !== CV.on) cvSet(r.value === "canvas");   // the room as chosen, at once
    });
  }
  // HERESY 1969 (Viktor 30.10.2026: «ComfyUI-style nodes with all parameters on the node face… a click then shows only the input and output…
  // SIMPLE with Options Pop-Up / FULL in ComfyUI Style… под „Всегда холстом“»): how a node shows its settings, the Engine's Refiner card
  var NODES_KEY = "yue2.refinerNodes";
  function nodesFull() { try { return localStorage.getItem(NODES_KEY) === "full"; } catch (e) { return false; } }
  function nodesInit() {
    var box = $("refinerNodes");
    CV.full = nodesFull();
    if (CV.full) CV.pos = (CV.posBy && CV.posBy[flowKey()]) || {};   // FULL's own places: its nodes wider and taller than SIMPLE's
    if (!box) return;
    Array.prototype.forEach.call(box.querySelectorAll('input[name="refinerNodes"]'), function (r) { r.checked = r.value === (CV.full ? "full" : "simple"); });
    box.addEventListener("change", function (e) {
      var r = e.target.closest('input[name="refinerNodes"]');
      if (!r) return;
      try { localStorage.setItem(NODES_KEY, r.value); } catch (x) { /* private mode */ }
      nodesSet(r.value === "full");
    });
  }
  function nodesSet(on) {                           // at once: the faces put on, or every panel home
    if (CV.posBy) CV.posBy[flowKey()] = CV.pos;     // each mode its own places
    CV.full = !!on;
    CV.pos = (CV.posBy && CV.posBy[flowKey()]) || {};
    cvStore();
    cvClose(true);
    if (!CV.full) facesOff();
    var holder = $("postCanvas") && $("postCanvas").querySelector(".pcv-nodes");
    if (holder) holder.dataset.html = "";
    CV.hs = null;
    cvPaint();
  }
  // a node with a face: a step of its own panel (not a clone, which shares its own's), but the DAW and the Audio I/O, too big for one
  var FACE = {}, FACE_NOT = { dawPanel: 1, audioPanel: 1 };
  function faceKind(id) { return !!CV.full && !cloneOf(id) && !FACE_NOT[id] && STEPS.some(function (st) { return st.id === id; }) && (!!FACE[id] || !!$(id)); }
  function faceable(id) { return faceKind(id) && !CV.fold[id]; }   // HERESY 1971: a face folded away is drawn as SIMPLE draws it
  // HERESY 1971 (my proposal 31.10.2026, ComfyUI's Collapse): FULL's tall canvas made shorter node by node: ▾ on a face's head folds its
  // settings away (the panel home, the node a SIMPLE one, its window its settings), ▸ brings them back; kept in yue2.refinerFold
  var NODE_FOLD_KEY = "yue2.refinerFold";
  CV.fold = (function () { try { return JSON.parse(localStorage.getItem(NODE_FOLD_KEY) || "{}") || {}; } catch (e) { return {}; } })();
  function foldToggle(id) {
    if (CV.fold[id]) delete CV.fold[id]; else CV.fold[id] = 1;
    try { localStorage.setItem(NODE_FOLD_KEY, JSON.stringify(CV.fold)); } catch (e) { /* private mode */ }
    if (CV.fold[id]) faceOff(id);
    if (CV.open === id) cvClose(true);
    var holder = $("postCanvas") && $("postCanvas").querySelector(".pcv-nodes");
    if (holder) holder.dataset.html = "";
    CV.hs = null;
    cvPaint();
  }   // a face's panel is out of the page while its node is drawn anew
  function facesMount() {                          // each face given its panel (moved, so its fields and their handlers stay its own); a face gone, its panel home
    var box = $("postCanvas"), want = {};
    if (box && CV.on && CV.full) Array.prototype.forEach.call(box.querySelectorAll(".pcv-face[data-face]"), function (f) { want[f.dataset.face] = f; });
    Object.keys(FACE).forEach(function (id) { if (!want[id]) faceOff(id); });
    var act = document.activeElement, keep = act && act.closest && act.closest(".pcv-face") ? { el: act, s: act.selectionStart, e: act.selectionEnd } : null;
    Object.keys(want).forEach(function (id) {
      var el = FACE[id] ? FACE[id].el : $(id);       // by the panel kept: drawn anew, the old face took it out of the page
      if (!el) return;
      if (!FACE[id]) {
        var hold = document.createComment("face " + id);
        el.parentNode.insertBefore(hold, el);
        FACE[id] = { el: el, hold: hold };
        if (el.tagName === "DETAILS") el.open = true;
      }
      if (el.parentNode !== want[id]) {
        want[id].appendChild(el);
        if (window.HeresyChoices) window.HeresyChoices.within(el);   // HERESY 1509: its choices in sight, as in a node's window (1974: on a face a row each)
        faceNumbers(el);
      }
    });
    if (keep && keep.el.isConnected && document.activeElement !== keep.el) {   // a field in hand stays in hand when the canvas is drawn anew
      try { keep.el.focus({ preventScroll: true }); if (keep.s != null && keep.el.setSelectionRange) keep.el.setSelectionRange(keep.s, keep.e); } catch (x) { /* a field that takes no range */ }
    }
  }
  function faceOff(id) {
    var f = FACE[id]; delete FACE[id];
    if (f && f.hold.parentNode) { f.hold.parentNode.insertBefore(f.el, f.hold); f.hold.remove(); if (window.HeresyChoices) window.HeresyChoices.within(f.el); }   // 1974: its lists again
  }
  // HERESY 1974 (Viktor 31.10.2026, ComfyUI's nodes): a number on a face is «name … ◀ value ▶»: the arrows a step down or up, a drag along the value
  // moves it a step for every 6 px, a click on it without a drag types it. The arrows sit in the panel and show only on a face (app.css)
  function faceNumbers(root) {
    Array.prototype.forEach.call(root.querySelectorAll('.field > input[type="number"]'), function (inp) {
      if (inp.dataset.nstep) return;
      inp.dataset.nstep = "1";
      ["-1", "1"].forEach(function (d) {
        var s = document.createElement("span");
        s.className = "pcv-nstep"; s.dataset.d = d; s.setAttribute("aria-hidden", "true"); s.textContent = d === "1" ? "\u25b6" : "\u25c0";
        inp.parentNode.insertBefore(s, d === "1" ? inp.nextSibling : inp);
      });
    });
  }
  function numSet(inp, v, done) {
    var st = parseFloat(inp.step) || 1, dec = ((String(inp.step).split(".")[1]) || "").length;
    v = Math.round(v / st) * st;                      // on its step, then within its bounds
    if (inp.min !== "" && !isNaN(parseFloat(inp.min))) v = Math.max(parseFloat(inp.min), v);
    if (inp.max !== "" && !isNaN(parseFloat(inp.max))) v = Math.min(parseFloat(inp.max), v);
    var s = String(+v.toFixed(Math.max(dec, 0)));
    if (s !== inp.value) { inp.value = s; inp.dispatchEvent(new Event("input", { bubbles: true })); }
    if (done) inp.dispatchEvent(new Event("change", { bubbles: true }));
  }
  document.addEventListener("click", function (e) {
    var s = e.target.closest && e.target.closest(".pcv-face .pcv-nstep");
    if (!s) return;
    e.preventDefault();                                // the label around it focuses nothing
    var inp = s.parentNode.querySelector('input[type="number"]');
    if (inp && !inp.disabled) numSet(inp, (parseFloat(inp.value) || 0) + (+s.dataset.d) * (parseFloat(inp.step) || 1), true);
  });
  document.addEventListener("pointerdown", function (e) {
    var inp = e.target.closest && e.target.closest('.pcv-face .field > input[type="number"]');
    if (!inp || inp.disabled || e.button !== 0 || document.activeElement === inp) return;   // in hand already: the caret is its own
    e.preventDefault();
    var x0 = e.clientX, v0 = parseFloat(inp.value) || 0, st = parseFloat(inp.step) || 1, moved = false;
    function mv(ev) {
      var dx = ev.clientX - x0;
      if (!moved && Math.abs(dx) < 4) return;
      moved = true;
      numSet(inp, v0 + Math.round(dx / 6) * st, false);
    }
    function up() {
      window.removeEventListener("pointermove", mv);
      if (moved) numSet(inp, parseFloat(inp.value) || 0, true);
      else { inp.focus({ preventScroll: true }); try { inp.select(); } catch (x) { /* a field without a selection */ } }
    }
    window.addEventListener("pointermove", mv);
    window.addEventListener("pointerup", up, { once: true });
  }, true);
  function facesOff() { Object.keys(FACE).forEach(faceOff); }
  function cvRecall() {
    try { CV.on = openAs(); CV.pos = JSON.parse(localStorage.getItem(CV_POS) || "{}") || {}; } catch (e) { CV.pos = {}; }
    try { CV.posBy = JSON.parse(localStorage.getItem("yue2.refinerPosBy") || "{}") || {}; } catch (e) { CV.posBy = {}; }   // HERESY 1957: each flow's layout
    try { CV.names = JSON.parse(localStorage.getItem(NAMES_KEY) || "{}") || {}; } catch (e) { CV.names = {}; }   // HERESY 2012: the nodes' own names
    clRecall();                                       // HERESY 1516
  }
  function flowKey() { return (PIPE.on || "classic") + (CV.full ? ":full" : ""); }
  // HERESY 2012 (Viktor 01.11.2026: «в стиле Комфи дай возможность в кастомном воркфлоу переименовывать ноды, но с лимитом до… 40-50 знаков, чтобы не
  // разбухли по ширине»): a node's name of your own, ComfyUI's way: Rename in its menu, up to 48 characters, kept for the flow in hand (each flow its
  // own, SIMPLE and FULL one), and in a profile with the rest of the way; its own name stays in its tip, and an empty name gives it back
  var NAMES_KEY = "yue2.refinerNames", NAME_MAX = 48;
  function namesNow() { return (CV.names && CV.names[PIPE.on || "classic"]) || {}; }
  function namesStore() { try { localStorage.setItem(NAMES_KEY, JSON.stringify(CV.names || {})); } catch (e) { /* private mode */ } }
  function nameSet(id, v) {
    var k = PIPE.on || "classic";
    CV.names = CV.names || {};
    var m = CV.names[k] = CV.names[k] || {};
    if (v) m[id] = v; else delete m[id];
    if (!Object.keys(m).length) delete CV.names[k];
    namesStore();
  }
  function cvRename(id) {
    var nd = cvNodes().filter(function (x) { return x.id === id; })[0];
    if (!nd || !window.HeresyDialog) return Promise.resolve(false);
    var own = nd.ownName || nd.name, ownSaid = nd.step && nd.step.plugin && !nd.step.builtin || nd.clone ? own : tr(own);
    return window.HeresyDialog.prompt(tr("Rename the node\n\nIts own name: {0}. Up to {1} characters; an empty name gives its own back.").replace("{0}", ownSaid).replace("{1}", NAME_MAX),
                                      nd.ownName ? nd.name : "", { max: NAME_MAX, ok: tr("Rename"), placeholder: ownSaid, name: true }   /* HERESY 2462 */).then(function (v) {
      if (v === null) return false;
      v = String(v).replace(/\s+/g, " ").trim().slice(0, NAME_MAX);
      nameSet(id, v === own || v === ownSaid ? "" : v);
      pfDirty();
      var h = $("postCanvas") && $("postCanvas").querySelector(".pcv-nodes"); if (h) h.dataset.html = "";
      cvPaint();
      return true;
    });
  }   // HERESY 1957: the flow in hand, whose layout the canvas shows (1969: FULL's own)
  function cvStore() {
    if (CV.posBy) CV.posBy[flowKey()] = CV.pos;
    try {
      localStorage.setItem(CV_KEY, CV.on ? "canvas" : "list"); localStorage.setItem(CV.full ? CV_POS + "Full" : CV_POS, JSON.stringify(CV.pos));   // 1969: FULL's places its own
      if (CV.posBy) localStorage.setItem("yue2.refinerPosBy", JSON.stringify(CV.posBy));
    } catch (e) { /* private mode */ }
  }
  function cvNodes() {
    var title = state.take ? (($("postTitle") && $("postTitle").textContent.trim()) || state.take.name) : "";   // 1506b: the head's title, the name only without it
    var out = [{ id: "take", name: "The take", say: state.take ? title : "pick a take on the right", col: 0, row: 0, own: !!state.take },
               { id: "importPanel", name: "Import a Track", say: "a track from elsewhere", col: 0, row: 2 }];
    var pl = 0;
    STEPS.forEach(function (st, i) {
      var at = LANE[st.id] || [5, pl++];
      out.push({ id: st.id, name: st.label, say: st.say, n: String(i + 1), col: at[0], row: at[1], step: st, own: !!st.plugin && !st.builtin });
    });
    out.push({ id: "madePanel", name: "Made from This Take", say: "every file made from it", col: 6, row: 0 });   // HERESY 1581; 1951: the top of a column of its own
    if ($(CMP)) out.push({ id: CMP, name: "Compare", say: "A and B side by side", col: 6, row: 1 });   // HERESY 2949
    CV.num = flowNumbers(out);                        // HERESY 1581: numbered as the work flows
    out.forEach(function (nd) { nd.n = CV.num[nd.id] ? String(CV.num[nd.id]) : ""; });
    CV.clones.forEach(function (c) {                  // HERESY 1516: a clone beside its own, its own choice said
      var o = out.filter(function (x) { return x.id === c.of; })[0];
      if (!o) return;
      var at = clPlace(o, out);
      out.push({ id: c.id, name: (o.step.plugin && !o.step.builtin ? o.step.label : tr(o.step.label)) + " " + clMark(c.n), say: clSay(c), n: o.n, col: at[0], row: at[1], step: o.step, clone: c.of, own: true });
    });
    var mine = namesNow();                            // HERESY 2012: a name of your own over its own
    out.forEach(function (nd) { if (mine[nd.id]) { nd.ownName = nd.name; nd.name = mine[nd.id]; } });
    return out;
  }
  // HERESY 1582: a node's slots, ComfyUI's way: [class, name] in and out. file: an audio file (the take, a mix, a remaster); set: a set
  // of stems; stem: one stem (a version of it). A set feeds a stem input (the step takes its stem out of it).
  var PORTS = { take: [[], [["file", "take"]]], importPanel: [[], [["file", "track"]]],
                debuzzPanel: [[["file", "file"]], [["file", "file"]]], upscalePanel: [[["file", "file"]], [["file", "file"]]],
                derivedPanel: [[["file", "file"]], [["set", "stems"]]],
                dawPanel: [[["set", "stems"], ["stem", "versions"]], [["file", "mix"]]],
                gatePanel: [[["file", "file"]], [["file", "file"]]],
                remasterPanel: [[["file", "file"], ["set", "stems"], ["stem", "versions"]], [["file", "master"]]],
                spectrumPanel: [[["file", "file"]], []], inspectPanel: [[["file", "file"]], []], glossPanel: [[["file", "file"]], []],
                midiPanel: [[["file", "file"]], []],   // HERESY 1834: its MIDI feeds no other step
                comparePanel: [[["file", "A"], ["file", "B"]], []] };   // HERESY 2949: two files in, nothing out: it is listened to
  function portsOf(nd) {
    var id = nd.clone || nd.id;
    if (PORTS[id]) return PORTS[id];
    var st = nd.step;
    if (!st || !st.plugin) return [[], []];
    var sp = st.spec || {}, g = st.group || "finish", ins, outs;
    if (sp.stem) ins = [["stem", sp.stem]];
    else if (sp.input === "stems") ins = [["set", "stems"]];
    else ins = [["file", "file"]];
    if (g === "look") outs = [];
    else if (sp.stem) outs = [["stem", sp.stem]];
    else if (sp.input === "stems") outs = g === "mend" ? [["stem", "versions"]] : [["file", "mix"]];
    else outs = [["file", "file"]];
    return [ins, outs];
  }
  var SLOT_WORD = { file: "a file", set: "a set of stems", stem: "one stem" };
  function takes(inClass, outClass) { return inClass === outClass || (inClass === "stem" && outClass === "set"); }
  function portsHtml(nd) {
    var p = portsOf(nd), rows = Math.max(p[0].length, p[1].length), out = "";
    if (!rows) return "";
    for (var i = 0; i < rows; i++) {
      var a = p[0][i], b = p[1][i];
      out += '<span class="pcv-prow">' +
        (a ? '<span class="pcv-pin t-' + a[0] + '"><i class="pcv-port is-in t-' + a[0] + '" data-in="' + a[0] + '" aria-hidden="true"></i>' + esc(tr(a[1])) + "</span>" : "<span></span>") +
        (b ? '<span class="pcv-pout t-' + b[0] + '">' + esc(tr(b[1])) + '<i class="pcv-port is-out t-' + b[0] + '" data-port="' + esc(nd.id) + '" data-type="' + b[0] +
             '" data-tip="Drag onto another node: that step goes after this one on your way, and takes this one\'s newest as its source"></i></span>' : "") + "</span>";
    }
    return '<span class="pcv-ports">' + out + "</span>";
  }
  // HERESY 1581: the numbers as the work flows: the way's steps 1…N in its order, then the rest column by column (the setup none)
  function flowNumbers(nodes) {
    var num = {}, k = 0;
    // HERESY 2197: while the pipeline in hand is still coming no way is known: the nodes go column by column, never numbered as the classic chain
    if (!wayPending()) try { wayNow().forEach(function (st) { var id = pipeNode(st); if (!(id in num)) num[id] = ++k; }); } catch (e) { /* no way yet */ }
    nodes.filter(function (n) { return n.step && !n.clone && n.id !== "audioPanel" && !(n.id in num); })
      .sort(function (a, b) { return cvColOf(a) - cvColOf(b) || STEPS.indexOf(a.step) - STEPS.indexOf(b.step); })
      .forEach(function (n) { num[n.id] = ++k; });
    return num;
  }
  var NODE_TIP = { "comparePanel": "Two versions of the take side by side, A and B: the original, a step's file, a mix; Compare opens them in the Compare window, switched in the same second. A wire from the take goes to A, from a step to B", "midiPanel": "MuScriptor: the file into multi-instrument MIDI, 34 named instrument groups and the drums; each run a set of the tree", "take": "The take in hand: what every step starts from. A click opens the Takes, to pick another", "importPanel": "A track from anywhere (WAV, FLAC, MP3…) into the library as a take, marked imported; a way wired from here runs on each one imported next", "madePanel": "Every file made from this take, each under the one it came from: play, compare, rate, delete", "spectrumPanel": "The spectrum of the take or of a file made from it: how loud each band is, over time", "inspectPanel": "Faults measured in a file: clicks, clipping, the frame buzz, a hum", "glossPanel": "The lyrics held against what is sung (Whisper): which lines came and which did not", "debuzzPanel": "The frame buzz of YuE2's sound out of the take: needed for every YuE2 take, off for a track from elsewhere", "upscalePanel": "UniverSR redraws the top of the spectrum above a cutoff, the original kept below it", "derivedPanel": "The file split into stems: four, six, eight, or the voice and the rest", "dawPanel": "The stems on lanes: levels, versions, buses and automation, then a mix", "gatePanel": "The Digital Gateway: tape, console and tube in numbers, on a file or a mix", "remasterPanel": "The Debunker: a file or a set of stems balanced, compressed, toned and brought to a loudness", "audioPanel": "This machine's interfaces: the gateway's out and in, the monitor" };
  function nodeTip(nd) {                             // HERESY 2012: a node renamed says its own name first
    var t = nodeTipOwn(nd);
    if (!nd.ownName) return t;
    var own = nd.step && nd.step.plugin && !nd.step.builtin || nd.clone ? nd.ownName : tr(nd.ownName);
    return tr("Its own name: {0}").replace("{0}", own) + (t ? " \u00b7 " + t : "");
  }
  function nodeTipOwn(nd) {
    if (NODE_TIP[nd.id]) return tr(NODE_TIP[nd.id]);
    var st = nd.step;
    return st && st.tip ? (st.plugin && !st.builtin ? st.tip : tr(st.tip)) : "";
  }
  // HERESY 1510: the chain's node: its steps as they are set (bypassed ones out), its run on it
  function chainSay() {
    var pp = pipeOf();                               // HERESY 1553: a pipeline's steps as they are set
    if (pp) return pipeSteps().map(function (x) { return x.step === "plugin" && !pipeBuiltin(x) ? pipeName(x) : tr(pipeName(x)); }).join(" \u203a ");
    if (wayPending()) return waitWord();             // HERESY 2127
    var on = [["pcDebuzz", "Debuzz"], ["pcUpscale", "Upscale"], ["pcStems", "Stems"], [null, "Remaster"], ["pcUpEnd", "Upscale"]].filter(function (x) { return !x[0] || ($(x[0]) && $(x[0]).checked); });
    return on.map(function (x) { return tr(x[1]); }).join(" \u203a ");
  }
  function chainMeta() {
    var j = chain.job;
    if (!j || !j.steps || j.status === "none") return "";
    var done = j.steps.filter(function (x) { return x.status === "done"; }).length, cur = j.steps.filter(function (x) { return x.status === "running"; })[0];
    if (j.status === "running") return '<span class="pcv-made mono">' + done + "/" + j.steps.length + "</span>" + (cur ? '<span class="pcv-made">' + esc(tr(stepWord(cur))) + "</span>" : "");
    var bad = j.steps.filter(function (x) { return x.status === "failed"; })[0];
    if (j.status === "failed") return '<span class="pcv-by">\u2715 ' + esc(tr(bad ? stepWord(bad) : "failed")) + "</span>";
    return '<span class="pcv-done">\u2713</span><span class="pcv-made mono">' + done + "/" + j.steps.length + "</span>";
  }
  function cvNodeOf(m) { return !m ? "take" : m.kind === "plugin" ? "pl-" + m.plugin + "-" + m.step + "Panel" : KIND_NODE[m.kind] || ""; }
  function cvById() { var D = window.HeresyDerived, by = {}; (D && D.list ? D.list() : []).forEach(function (m) { by[m.id] = m; }); return by; }
  function cvNodeOfValue(v, by) {                       // an option of a Source: the take, a branch's file or a set of stems
    if (v === "") return "take";
    var d = /^derived\/([^/]+)/.exec(String(v || ""));
    return d && by[d[1]] ? cvNodeOf(by[d[1]]) : "";
  }
  var SRC_SEL = { comparePanel: "cmpA", midiPanel: "mdSource", gatePanel: "gtSource", debuzzPanel: "dbSource", upscalePanel: "upSource", derivedPanel: "stSource", remasterPanel: "rmSource", inspectPanel: "inSource", glossPanel: "glossSource" };
  function srcSelect(id) { return SRC_SEL[id] ? $(SRC_SEL[id]) : /^pl-/.test(id) ? document.querySelector("#" + id + " .pl-source") : null; }
  var OUT_NODES = { take: 1, debuzzPanel: 1, upscalePanel: 1, derivedPanel: 1, remasterPanel: 1, dawPanel: 1, gatePanel: 1 };   // 1547
  function cvLink(from, to, quiet) {                    // the newest branch of «from» as «to»'s source, as a pick in its Source would make it
    // HERESY 2949: onto the Compare node the take goes to A, anything else to B (the usual pair: the take against what a step made of it)
    var sel = to === CMP ? $(from === "take" ? "cmpA" : "cmpB") : srcSelect(to), by = cvById(), best = null, say = !quiet && chain.hooks && chain.hooks.toast;   // 1570: quiet when the way took the wire
    if (!sel || from === to) { if (say) say(tr("{0} takes no source").replace("{0}", tr(cvTitle(to).replace(/^\d+ \u00b7 /, ""))), "bad"); return false; }
    Array.prototype.forEach.call(sel.options, function (o) {
      if (o.disabled || cvNodeOfValue(o.value, by) !== from) return;
      var d = /^derived\/([^/]+)/.exec(o.value), t = d && by[d[1]] ? String(by[d[1]].created || "") : "";
      if (!best || t > best.t) best = { v: o.value, t: t };
    });
    if (!best) { if (say) say(tr("Nothing from {0} for this take yet").replace("{0}", from === "take" ? tr("The take") : tr(cvTitle(from).replace(/^\d+ \u00b7 /, ""))), "bad"); return false; }
    sel.value = best.v;
    sel.dataset.touched = "1";                          // a plugin's source his pick from now on (1465)
    sel.dispatchEvent(new Event("change", { bubbles: true }));
    cvPaint();
    return true;
  }
  function cvFlows() {
    var D = window.HeresyDerived, list = D && D.list ? D.list() : [], byId = {}, flows = {}, count = {};
    list.forEach(function (m) { byId[m.id] = m; });
    var nodeOf = cvNodeOf;
    list.forEach(function (m) {
      var to = nodeOf(m);
      if (!to) return;
      count[to] = (count[to] || 0) + 1;
      var src = String(m.source || m.set || ""), dir = /^derived\/([^/]+)/.exec(src), from = dir ? nodeOf(byId[dir[1]]) : "take";
      if (from && from !== to) flows[from + ">" + to] = true;
    });
    return { flows: flows, count: count, total: list.length };
  }
  function cvWireList(f) {
    var w = [["take", "debuzzPanel"], ["debuzzPanel", "upscalePanel"], ["upscalePanel", "derivedPanel"], ["derivedPanel", "dawPanel"], ["derivedPanel", "remasterPanel"],
             ["dawPanel", "gatePanel", 1], ["gatePanel", "remasterPanel", 1],   // HERESY 1547: a mix through the gateway, the gateway's into the Remaster
             ["take", "spectrumPanel", 1], ["take", "inspectPanel", 1], ["take", "glossPanel", 1], ["take", "midiPanel", 1], ["importPanel", "take", 1]];   // 1834
    STEPS.forEach(function (st) { if (st.plugin) w.push(st.spec && st.spec.input === "stems" ? ["derivedPanel", st.id] : ["take", st.id, 1]); });
    if (wayPending()) w.forEach(function (x) { x[2] = 1; });   // HERESY 2127: a pipeline still coming: no way drawn, the classic chain's neither
    if (pipeOf()) {                                  // HERESY 1553: the pipeline's way, step to step (the checks hang off the file before them)
      w.forEach(function (x) { x[2] = 1; });
      var last = waySource(), seen = {};             // 1570: from the take, or from the import
      pipeSteps().forEach(function (st) {
        var id = pipeNode(st), check = st.step === "inspect" || st.step === "spectrum" || st.step === "gloss";
        if (id !== last && !seen[last + ">" + id]) { seen[last + ">" + id] = 1; w = w.filter(function (x) { return !(x[0] === last && x[1] === id); }); w.push([last, id, 0]); }
        if (!check) last = id;
      });
    }
    CV.clones.forEach(function (c) { w.filter(function (x) { return x[1] === c.of; }).forEach(function (x) { w.push([x[0], c.id, 1]); }); });   // HERESY 1516: a clone's way is its own's
    var have = {};
    w.forEach(function (x) { have[x[0] + ">" + x[1]] = x; x[3] = !!f.flows[x[0] + ">" + x[1]]; });
    Object.keys(f.flows).forEach(function (k) { if (!have[k]) { var a = k.split(">"); have[k] = [a[0], a[1], 0, true]; w.push(have[k]); } });   // the way it went, where the chain's way does not run
    var by = cvById();                                   // HERESY 1510: each step's Source as it is set, the way its next run will take
    Object.keys(SRC_SEL).concat(STEPS.filter(function (st) { return st.plugin; }).map(function (st) { return st.id; })).forEach(function (id) {
      var sel = srcSelect(id), from = sel ? cvNodeOfValue(sel.value, by) : "";
      if (!from || from === id) return;
      var k = from + ">" + id;
      if (have[k]) have[k][4] = true; else { have[k] = [from, id, 0, false, true]; w.push(have[k]); }
    });
    var cb = $("cmpB"), fb = cb ? cvNodeOfValue(cb.value, by) : "";   // HERESY 2949: the Compare node's second input, wired as its first
    if (fb && fb !== CMP) { var kb = fb + ">" + CMP; if (have[kb]) have[kb][4] = true; else { have[kb] = [fb, CMP, 0, false, true]; w.push(have[kb]); } }
    return w;
  }
  // ---- HERESY 1570 (Viktor 19.10.2026: «В wiring не возможно разорвать цепь для построения собственного воркфлоу»): the chain's wires
  // are a way of one's own. A click on a wire of the chain cuts it there (from there on the steps are off the way); a drag from a node's dot
  // onto another puts that step right after it (from the take's dot: first), and that node takes this one's newest as its source as before
  // (1510). The pipeline in hand, or the classic chain, edited so becomes «My way»: a copy kept in this browser and in a profile kept by
  // name; Ctrl+Z on the canvas gives back the way before the last cut or wire
  var OWN_KEY = "yue2.chainPipeOwn", TARGET_KEY = "yue2.refinerTarget", CHECKS = { inspect: 1, spectrum: 1, gloss: 1 };
  PIPE.own = null; PIPE.undo = null; CV.target = ""; CV.test = null;
  function ownRecall() {
    try { var o = JSON.parse(localStorage.getItem(OWN_KEY) || "null"); PIPE.own = o && Array.isArray(o.pipeline) ? o : null; } catch (e) { PIPE.own = null; }
    try { CV.target = localStorage.getItem(TARGET_KEY) || ""; } catch (e) { CV.target = ""; }
    // HERESY 2127 (audit 06.11.2026): My way in the list at once, so a kept «own» is the way in hand before the lab's list comes (it came seconds
    // after the canvas asked, and «own» not found was taken for none: the classic chain in hand)
    PIPE.list = PIPE.list.filter(function (x) { return x.id !== "own"; });
    if (PIPE.own) PIPE.list.push(ownEntry());
    // HERESY 2198 (refiner-NOTES open): a kept «own» with its way missing or broken is no pipeline the lab will bring: none in hand at once (as
    // it fell after the list before), never «still loading» for what will not come
    else if (PIPE.on === "own") PIPE.on = "";
  }
  function ownEntry() {
    return { id: "own", name: "My way", group: "own", pipeline: PIPE.own.pipeline,
             tip: "Your own way, drawn on the canvas: drag from a node's dot onto another to put that step after it; a click on a wire of the chain cuts it there; Ctrl+Z gives back the way before" };
  }
  function ownSync() {
    try { localStorage.setItem(OWN_KEY, JSON.stringify(PIPE.own)); } catch (e) { /* private mode */ }
    PIPE.list = PIPE.list.filter(function (x) { return x.id !== "own"; });
    if (PIPE.own) PIPE.list.push(ownEntry());
    pipeStore(); pipeFill();
  }
  function classicPipe() {                            // the classic chain as it is checked, as a pipeline
    var on = function (id) { var e = $(id); return !!(e && e.checked); }, v = function (id, d) { var e = $(id); return e && e.value ? e.value : d; }, out = [];
    if (on("pcDebuzz")) out.push({ step: "debuzz", strength: +v("pcStrength", 0.8) || 0.8 });
    if (on("pcUpscale")) out.push({ step: "upscale", mode: v("pcUpMode", "subtle") });
    if (on("pcStems")) out.push({ step: "stems", mode: v("pcStemsMode", "four") });
    out.push({ step: "remaster", settings: {} });
    if (on("pcUpEnd")) out.push({ step: "upscale", mode: v("pcUpEndMode", "subtle"), end: true });
    ["inspect", "spectrum", "gloss"].forEach(function (k) { if (on("pc" + k.charAt(0).toUpperCase() + k.slice(1))) out.push({ step: k }); });
    return out;
  }
  function wayNow() { return pipeOf() ? pipeSteps() : classicPipe(); }
  function waySource() { return PIPE.on === "own" && PIPE.own && PIPE.own.source === "import" ? "importPanel" : "take"; }
  function isSource(id) { return id === "take" || id === "importPanel"; }
  function ownStart() {                               // the way in hand as «My way» (its bypassed steps left out), kept for Ctrl+Z first
    PIPE.undo = { on: PIPE.on, own: PIPE.own ? JSON.parse(JSON.stringify(PIPE.own)) : null };
    PIPE.own = { pipeline: JSON.parse(JSON.stringify(wayNow())), source: waySource() === "importPanel" ? "import" : "take" };
    PIPE.on = "own"; PIPE.off.own = [];
    return PIPE.own.pipeline;
  }
  // HERESY 1598: on the canvas the way is My way or a pipeline, never the classic chain. Once, when the room opens as its canvas: the classic
  // chain as it was set becomes My way (a studio that never touched the chain starts with an empty one, drawn from the take). The list,
  // only in the checks' hands since 1581, gets the classic chain back as it was
  function wayInit() {
    if (PIPE.on !== "") return;
    var had = false;
    try { had = localStorage.getItem(CHAIN_KEY) !== null || localStorage.getItem(PIPE_KEY) !== null; } catch (e) { /* private mode */ }
    PIPE.auto = { on: PIPE.on, own: PIPE.own ? JSON.parse(JSON.stringify(PIPE.own)) : null };
    if (!PIPE.own) PIPE.own = { pipeline: had ? classicPipe() : [], source: "take" };
    PIPE.on = "own"; PIPE.off.own = PIPE.off.own || [];
    ownSync();
  }
  function wayNew() {                                 // a new way from nothing: the take alone (Ctrl+Z gives the way before back)
    pfDirty();                                        // HERESY 1957
    ownStart();
    PIPE.own.pipeline = []; PIPE.own.source = "take";
    CV.target = "";
    try { localStorage.setItem(TARGET_KEY, ""); } catch (e) { /* private mode */ }
    ownSync();
    pfSay(tr("The way is empty now: drag from the take's dot onto the first step") + " \u00b7 " + tr("Ctrl+Z gives it back"));
  }
  function wayBar(on) {                               // the chain's row as the way's bar in the room's head, or back over the steps
    var c = $("postChain"), head = document.querySelector("#view-post > .post-head"), bar = $("postSteps");
    if (!c || !head) return;
    if (on && c.parentNode !== head) { head.insertBefore(c, $("pcvHead") || $("postView") || $("postDaw") || null); c.classList.remove("is-folded"); }
    if (!on && c.parentNode === head && bar) {
      bar.parentNode.insertBefore(c, bar);
      foldSet(foldKept());
      if (PIPE.auto) { PIPE.on = PIPE.auto.on; PIPE.own = PIPE.auto.own; PIPE.auto = null; ownSync(); }
    }
    c.classList.toggle("is-head", !!on);
    if ($("pcProfile")) $("pcProfile").dataset.hcPick = on ? "1" : "";   // a button with its list in the head; a row of choices in the list
    pipeFill();
    paintChain(chain.job);
  }
  function ownBack() { if (!PIPE.undo) return; PIPE.own = PIPE.undo.own; PIPE.on = PIPE.undo.on; PIPE.undo = null; }
  function ownUndo() {
    if (!PIPE.undo) return false;
    ownBack(); ownSync(); pfDirty(); pfSay(tr("The way before is back"));   // 1957
    return true;
  }
  var NODE_STEP = { debuzzPanel: { step: "debuzz", strength: 0.8 }, upscalePanel: { step: "upscale", mode: "subtle" }, derivedPanel: { step: "stems", mode: "eight" },
                    dawPanel: { step: "daw", mix: "current" }, gatePanel: { step: "gate", params: {} }, remasterPanel: { step: "remaster", settings: {} },
                    inspectPanel: { step: "inspect" }, spectrumPanel: { step: "spectrum" }, glossPanel: { step: "gloss" } };
  function stepFor(id) {                              // the step a node puts on the way, as a pipeline names it
    if (NODE_STEP[id]) return JSON.parse(JSON.stringify(NODE_STEP[id]));
    var st = STEPS.filter(function (x) { return x.id === id; })[0];
    if (!st || !st.plugin) return null;
    var x = { step: "plugin", plugin: st.plugin, sid: st.pstep, params: {} };
    if (st.spec && st.spec.stem) x.stem = st.spec.stem;   // a step that mends one stem (a voice step: the lead voice)
    return x;
  }
  function nodeWord(id) { return id === "take" ? tr("The take") : id === "importPanel" ? tr("Import a Track") : tr(cvTitle(id).replace(/^\d+ \u00b7 /, "")); }
  // HERESY 1580: where a step's kind stands on the way: the file mended, the split, what mends a stem, the DAW, what finishes, the looks
  function needsStems(id) {
    if (id === "dawPanel") return true;
    var st = STEPS.filter(function (x) { return x.id === id; })[0];
    return !!(st && st.spec && (st.spec.input === "stems" || st.spec.stem));
  }
  function rankOf(id) {
    var R0 = { debuzzPanel: 1, upscalePanel: 1.5, derivedPanel: 2, dawPanel: 3, gatePanel: 3.5, remasterPanel: 4.5 };
    if (id in R0) return R0[id];
    var st = STEPS.filter(function (x) { return x.id === id; })[0] || {}, g = st.group || "finish";
    if (g === "look") return 5;
    if (needsStems(id)) return g === "mend" ? 2.6 : 3.2;
    return g === "mend" ? 1.7 : 4;
  }
  function placeOnWay(pl, id) {                        // the index it was put at
    var r = rankOf(id), at = 0;
    pl.forEach(function (s, i) { if (!CHECKS[s.step] && rankOf(pipeNode(s)) <= r) at = i + 1; });
    if (needsStems(id) && !pl.slice(0, at).some(function (s) { return s.step === "stems"; })) { pl.splice(at, 0, stepFor("derivedPanel")); at++; }
    pl.splice(at, 0, stepFor(id));
    return at;
  }
  // HERESY 1580: a wire into the DAW: on the way the chain carries the files to it; when the DAW holds this take, its lanes take the
  // step's newest files at once (a stem's version, as the lane's choice would set it)
  function dawTake(from, onWay) {
    var M = window.HeresyMixer && window.HeresyMixer.k, by = cvById(), newest = null, n = 0;
    Object.keys(by).forEach(function (id) { var m = by[id]; if (cvNodeOf(m) === from && (!newest || String(m.created || "") > String(newest.created || ""))) newest = m; });
    if (M && M.S && M.S.info && M.S.take && state.take && M.S.take.name === state.take.name && newest) {
      var pre = "derived/" + newest.id + "/";
      M.S.info.strips.forEach(function (s) {
        var v = (s.versions || []).filter(function (x) { return String(x.path).indexOf(pre) === 0; })[0];
        if (v) { M.setVersion(s.name, v.path); n++; }
      });
    }
    if (n) pfSay(tr("The DAW's lanes take {0}'s newest: {1} of them").replace("{0}", nodeWord(from)).replace("{1}", n));
    else if (!onWay && chain.hooks && chain.hooks.toast) chain.hooks.toast(tr("Nothing of {0} for the DAW's lanes yet: run it, or put it on the way").replace("{0}", nodeWord(from)), "bad");
    return n;
  }
  function lastAt(pl, id) { for (var i = pl.length - 1; i >= 0; i--) if (pipeNode(pl[i]) === id) return i; return -1; }
  function wayPairs() {                               // the wires of the chain's way, as cvWireList draws them: the checks hang off the step before
    var pairs = {}, last = waySource();
    if (wayPending()) return pairs;                  // HERESY 2127: no way drawn (nor cut) while the pipeline in hand is still coming
    wayNow().forEach(function (st) {
      var id = pipeNode(st);
      if (id !== last) pairs[last + ">" + id] = 1;
      if (!CHECKS[st.step]) last = id;
    });
    return pairs;
  }
  function ownCut(from, to) {
    if (wayHeld()) return;                           // HERESY 2127: My way is never made from the classic chain in a pipeline's stead
    pfDirty();                                        // HERESY 1957
    var pl = ownStart(), start = isSource(from) ? 0 : lastAt(pl, from) + 1, at = -1;
    for (var i = Math.max(0, start); i < pl.length; i++) if (pipeNode(pl[i]) === to) { at = i; break; }
    if (start < 0 || at < 0) { ownBack(); pfSay(tr("{0} is not on the chain's way").replace("{0}", nodeWord(to)), true); return; }
    if (CHECKS[pl[at].step]) { pl.splice(at, 1); ownSync(); pfSay(tr("Cut: {0} is off the way").replace("{0}", nodeWord(to))); return; }
    pl.splice(at);
    ownSync();
    pfSay(tr("Cut: the way now ends at {0}").replace("{0}", nodeWord(from)) + " \u00b7 " + tr("Ctrl+Z gives it back"));
  }
  function ownLink(from, to) {
    if (!stepFor(to)) return false;
    if (wayHeld()) return false;                     // HERESY 2127
    pfDirty();                                        // HERESY 1957                   // the take, the chain, an import, Audio I/O: no step to put on the way
    var pl = ownStart(), at = isSource(from) ? 0 : lastAt(pl, from) + 1;
    if (isSource(from)) PIPE.own.source = from === "importPanel" ? "import" : "take";   // the way's first wire: from which source
    var placed = false;
    if (at <= 0 && !isSource(from)) {                 // HERESY 1580: not on the way yet: it goes where its kind stands, then the other after it
      if (!stepFor(from)) { ownBack(); pfSay(tr("{0} is not on the way yet: wire it from the take or from a step on it first").replace("{0}", nodeWord(from)), true); return false; }
      at = placeOnWay(pl, from) + 1; placed = true;
    }
    var moved = null;
    for (var j = pl.length - 1; j >= 0; j--) if (pipeNode(pl[j]) === to) { if (j < at) at--; moved = pl.splice(j, 1)[0]; }
    pl.splice(at, 0, moved || stepFor(to));           // a step on the way already keeps its own settings where it goes
    ownSync();
    pfSay((placed ? tr("{0} was not on your way: it stands where its kind goes").replace("{0}", nodeWord(from)) + " \u00b7 " : "") +   // HERESY 1580
          tr("{0} goes after {1} on your way").replace("{0}", nodeWord(to)).replace("{1}", nodeWord(from)) +
          (from === "importPanel" ? " \u00b7 " + tr("your way runs by itself on each track imported next") : ""));
    return true;
  }
  function ownOff(id) {                               // a step off the way, the steps around it joined (1957: the canvas changed)
    if (wayHeld()) return;                           // HERESY 2127
    pfDirty();
    var pl = ownStart(), n = pl.length;
    for (var i = pl.length - 1; i >= 0; i--) if (pipeNode(pl[i]) === id) pl.splice(i, 1);
    if (pl.length === n) { ownBack(); return; }
    ownSync(); pfSay(tr("{0} is off the way").replace("{0}", nodeWord(id)) + " \u00b7 " + tr("Ctrl+Z gives it back"));
  }
  // ---- HERESY 1571 (Viktor 19.10.2026: «правый клик на ноде, команда "тест цепочки". Визуальная прорисовка потока… Также пометка "таргетной
  // ноды"»): the way tested up to a node, drawn as it flows: step by step along its wires, each node lit as what comes to it fits it (a set
  // of stems for the DAW and the stems' steps, the very stem a step mends, the gateway's interfaces for a step through the gear), red with
  // the reason where it does not. Nothing runs. The target: the node the chain runs up to and the test goes to, ◎ on it
  var STEM_NAMES = { four: ["vocals", "drums", "bass", "other", "instrumental"], six: ["vocals", "drums", "bass", "guitar", "piano", "other", "instrumental"],
                     eight: ["lead_vocal", "backing_vocals", "drums", "bass", "guitar", "piano", "winds", "other", "instrumental"], vocals: ["vocals", "instrumental"] };
  function kitOf(set) {                              // HERESY 3085: the drum kit's pieces, when the stemmer node splits the drums once more
    var D = window.HeresyDerived, e = D && D.engines ? D.engines() : null;
    return e && /(^|,)drums=kit(,|$)/.test(D.stemEngines(set)) ? e.kit || [] : [];
  }
  function wayCheck(untilId, gate) {
    var way = wayNow(), end = untilId ? lastAt(way, untilId) : way.length - 1, set = null, out = [];
    if (untilId && end < 0) return { off: true, steps: [] };
    for (var i = 0; i <= end && i < way.length; i++) {
      var st = way[i], id = pipeNode(st), why = "", spec = st.step === "plugin" ? ((pipeStep(st) || {}).spec || {}) : {};
      if (st.step === "stems") set = st.set ? "" : st.mode || "eight";
      else if (st.step === "daw" && set === null) why = tr("it mixes a set of stems: put Stems before it");
      else if (st.step === "plugin") {
        if (spec.input === "stems" && set === null) why = tr("it works on a set of stems: put Stems before it");
        else if (st.stem && set === null) why = tr("it takes the stem {0}: put Stems before it").replace("{0}", st.stem);
        else if (st.stem && set && STEM_NAMES[set] && STEM_NAMES[set].concat(kitOf(set)).indexOf(st.stem) < 0) why = tr("{0}: no {1} among them").replace("{0}", tr(PIPE_MODE[set] || set)).replace("{1}", st.stem);
        else if (spec.hardware && gate !== true) why = gate && gate.failed ? tr("the gateway's interfaces could not be read: {0}").replace("{0}", gate.failed)   // HERESY 2339
          : tr("it goes through the gateway: choose its interfaces in Audio I/O");
      }
      out.push({ id: id, step: st, why: why });
      if (why) break;
    }
    return { steps: out };
  }
  function wayTest(untilId) {
    if (wayHeld()) return;                           // HERESY 2127
    clearTimeout(CV.testTimer);
    var go = function (gate) {
      var r = wayCheck(untilId, gate);
      if (r.off) { pfSay(tr("{0} is not on the way").replace("{0}", nodeWord(untilId)), true); return; }
      CV.test = { ok: {}, bad: {}, flow: {} };
      var last = waySource(), k = 0;
      function tick() {
        if (k >= r.steps.length) {
          var bad = r.steps.filter(function (x) { return x.why; })[0];
          pfSay(bad ? tr("The way stops at {0}: {1}").replace("{0}", nodeWord(bad.id)).replace("{1}", bad.why)
                    : tr("The way holds: {0} steps up to {1}").replace("{0}", r.steps.length).replace("{1}", nodeWord(untilId || (r.steps.length ? r.steps[r.steps.length - 1].id : "take"))), !!bad);
          CV.testTimer = setTimeout(function () { CV.test = null; cvPaint(); }, 6000);
          return;
        }
        var x = r.steps[k++];
        if (x.id !== last) CV.test.flow[last + ">" + x.id] = 1;
        if (x.why) CV.test.bad[x.id] = x.why; else CV.test.ok[x.id] = 1;
        if (!CHECKS[x.step.step]) last = x.id;
        cvPaint();
        CV.testTimer = setTimeout(tick, 420);
      }
      tick();
    };
    var needGate = wayNow().some(function (st) { return st.step === "plugin" && ((pipeStep(st) || {}).spec || {}).hardware; });
    if (!needGate) { go(true); return; }
    // HERESY 2339 (the neutral-value pass): a refusal of the lab is no answer that the gateway has no interfaces: the test says they could not be read
    fetch("/lab/audio/devices", { priority: "low" }).then(function (q) { return q.json().then(function (d) { if (!q.ok) throw new Error((d && d.error) || "HTTP " + q.status); return d; }, function () { throw new Error("HTTP " + q.status); }); })
      .then(function (d) { var g = d.gateway || {}; go(!!(g.out && g.in)); }, function (e) { go({ failed: failWord(failOf(e)) }); });
  }
  window.addEventListener("heresy-imported", function (e) {   // HERESY 1570: the way from the import runs on the track as soon as it is in hand
    var name = e.detail && e.detail.name, t0 = Date.now();
    if (!name || waySource() !== "importPanel") return;
    (function wait() {
      if (state.take && state.take.name === name && !chainBusy()) { pfSay(tr("Your way runs on the imported track")); runChain(); return; }
      if (Date.now() - t0 < 15000) setTimeout(wait, 300);
    })();
  });
  function targetSet(id) {
    CV.target = CV.target === id ? "" : id;
    try { localStorage.setItem(TARGET_KEY, CV.target); } catch (e) { /* private mode */ }
    pfSay(CV.target ? tr("The target: Run the way runs up to {0}").replace("{0}", nodeWord(id)) : tr("No target: Run the way runs the whole way"));
    pipePaint();
  }
  function cvBox() {
    var box = $("postCanvas");
    if (box) return box;
    box = document.createElement("section");
    box.className = "post-canvas"; box.id = "postCanvas"; box.hidden = true;
    box.innerHTML = '<div class="pcv-world"><svg class="pcv-wires" aria-hidden="true"></svg><div class="pcv-nodes"></div>' +   // 1517: its tools in the row above, not over a node; 1951: in a world of their own
      '<div class="pcv-legend" id="pcvLegend"><button type="button" class="pcv-leg-fold" id="pcvLegFold" data-tip="Fold the legend">\u25be</button>' +   // HERESY 1580: what each wire says
      '<span class="pcv-leg-row"><i class="pcv-leg is-way"></i>The way: what Run the way runs, step to step</span>' +   // HERESY 1598
      '<span class="pcv-leg-row"><i class="pcv-leg is-made"></i>Made: which file came from which</span>' +
      '<span class="pcv-leg-row"><i class="pcv-leg is-src"></i>A step\'s own source, for a run from its window</span>' +
      '<span class="pcv-leg-row pcv-leg-slots"><i class="pcv-dot t-file"></i>a file<i class="pcv-dot t-set"></i>a set of stems<i class="pcv-dot t-stem"></i>one stem</span>' +   // HERESY 1582
      '<span class="pcv-leg-row is-hint">Drag from a node\'s dot onto another: it joins the way after it; the nodes that can take it light up</span>' +
      '<span class="pcv-leg-row is-hint">Ctrl+M mutes, Ctrl+B bypasses the nodes selected or the one under the pointer; drag this legend where it suits</span></div></div>' +   // HERESY 1954, 1956
      '<button type="button" class="pcv-leg-open" id="pcvLegOpen" hidden data-tip="Unfold the legend: what each wire says"><svg viewBox=\"0 0 24 24\" aria-hidden=\"true\"><circle cx=\"12\" cy=\"12\" r=\"9.5\"/><path d=\"M9.3 9.4a2.8 2.8 0 0 1 5.4 1c0 1.9-2.7 2.3-2.7 4.1\"/><circle cx=\"12\" cy=\"17.4\" r=\".6\"/></svg></button>' +   // HERESY 1956
      '<div class="pcv-zoom"><button type="button" class="btn ghost small" id="pcvZoomFit" data-tip="The whole canvas in sight. Ctrl+wheel scales it (50–200 %), the wheel or a drag on its empty ground moves it">⤢</button>' +   // HERESY 1951
      '<button type="button" class="btn ghost small mono" id="pcvZoom100" data-tip="Back to 100 %">100 %</button></div>';
    var legFold = function (on) {                       // HERESY 1580: the legend folded or not, as it was left
      var lg = box.querySelector(".pcv-legend"), b = box.querySelector(".pcv-leg-fold");
      lg.classList.toggle("is-folded", on); b.textContent = "\u25be"; b.dataset.tip = "Fold the legend";
      box.querySelector(".pcv-leg-open").hidden = !on;   // HERESY 1956 (Viktor: «при сворачивании… кнопочку со значком вопроса влево вниз на канвасе, и побольше её»)
      try { localStorage.setItem("yue2.pcvLegend", on ? "1" : "0"); } catch (e) { /* private mode */ }
    };
    box.querySelector(".pcv-leg-fold").addEventListener("click", function (e) { e.stopPropagation(); legFold(!box.querySelector(".pcv-legend").classList.contains("is-folded")); });
    box.querySelector(".pcv-leg-open").addEventListener("click", function (e) { e.stopPropagation(); legFold(false); });
    var lgEl = box.querySelector(".pcv-legend");
    lgEl.addEventListener("pointerdown", function (e) {   // HERESY 1956 (Viktor: «подсказки с легендами… переносить их не получается»): dragged where it suits, kept until Arrange
      if (e.button !== 0 || e.target.closest(".pcv-leg-fold")) return;
      e.preventDefault(); e.stopPropagation();
      var z = CV.z || 1, d = { x0: e.clientX, y0: e.clientY, left: lgEl.offsetLeft, top: lgEl.offsetTop, moved: false };
      var move = function (ev) {
        var dx = (ev.clientX - d.x0) / z, dy = (ev.clientY - d.y0) / z;
        if (!d.moved && Math.abs(dx) + Math.abs(dy) < 4) return;
        d.moved = true; lgEl.classList.add("is-dragged");
        lgEl.style.left = Math.round(Math.max(0, Math.min((CV.worldW || box.clientWidth) - lgEl.offsetWidth, d.left + dx))) + "px";
        lgEl.style.top = Math.round(Math.max(0, Math.min((CV.worldH || box.clientHeight) - lgEl.offsetHeight, d.top + dy))) + "px";
      };
      var up = function () {
        window.removeEventListener("pointermove", move, true); window.removeEventListener("pointerup", up, true);
        lgEl.classList.remove("is-dragged");
        if (d.moved) { try { localStorage.setItem(LEG_AT, JSON.stringify([lgEl.offsetLeft, lgEl.offsetTop])); } catch (x) { /* private mode */ } }
      };
      window.addEventListener("pointermove", move, true); window.addEventListener("pointerup", up, true);
    });
    try { legFold(localStorage.getItem("yue2.pcvLegend") === "1"); } catch (e) { /* private mode */ }
    var chain = $("postChain"), view = $("view-post");
    if (chain && chain.parentNode) chain.parentNode.insertBefore(box, chain.nextSibling); else if (view) view.appendChild(box);
    var bar = document.createElement("div");            // HERESY 1515: the setups by name, a row of their own above the canvas (the chain's row, empty there)
    bar.className = "pcv-bar"; bar.id = "pcvBar"; bar.hidden = true;
    bar.innerHTML = '<span class="pcv-profiles" id="pcvProfiles"></span>' +
      '<span class="pcv-tools"><span class="row-hint">drag a node where you want it; a click opens it</span>' +   // HERESY 1517
      '<button type="button" class="btn ghost small" id="pcvArrange" data-tip="Lay the nodes out anew">Arrange</button></span>';
    box.parentNode.insertBefore(bar, box);
    pfPaint();                                        // 1516: Save as… at once, the chips when the lab answers
    bar.addEventListener("click", function (e) {
      if (e.target.closest("#pcvArrange")) { if (CV.arrange) CV.arrange(); return; }   // HERESY 1517
      if (e.target.closest("#pcvSaveAs")) { pfSaveAs(); return; }
      var b = e.target.closest(".pcv-prof"); if (b) pfSet(b.dataset.prof);
    });
    bar.addEventListener("contextmenu", function (e) {   // a profile's own menu
      var b = e.target.closest(".pcv-prof");
      if (!b || !window.HeresyMenu) return;
      e.preventDefault();
      var name = b.dataset.prof;
      window.HeresyMenu.open(e.clientX, e.clientY, [
        { label: "Set it", icon: "\u21ba", action: function () { pfSet(name); } },
        { label: "Keep the setup as it is now under this name", icon: "\u2913", action: function () { pfSave(name); } },
        { sep: true },
        { label: "Delete", icon: "\u2715", danger: true, action: function () { pfDelete(name); } }]);
    });
    return box;
  }
  function cvFit() {
    var box = $("postCanvas");
    if (!box || box.hidden) return;
    var bar = parseFloat(getComputedStyle(document.documentElement).getPropertyValue("--playbar-h")) || 0;
    var top = box.getBoundingClientRect().top + (window.scrollY || 0);   // HERESY 1951: where it stands on the page, not on the screen: a scroll grows it no more
    box.style.height = Math.max(420, Math.floor(window.innerHeight - top - bar - 16)) + "px";   // 1569; 1951: the room's height left, the world in it
  }
  function zClamp(v, a, b) { return Math.max(a, Math.min(b, v)); }
  function zRecall() {
    try { var v = JSON.parse(localStorage.getItem(ZOOM_KEY) || "null"); if (v && +v.z) { CV.z = zClamp(+v.z, ZMIN, ZMAX); CV.px = +v.x || 0; CV.py = +v.y || 0; } } catch (e) { /* none kept */ }
  }
  function zStore() {
    clearTimeout(CV.zTimer);
    CV.zTimer = setTimeout(function () { try { localStorage.setItem(ZOOM_KEY, JSON.stringify({ z: CV.z, x: Math.round(CV.px), y: Math.round(CV.py) })); } catch (e) { /* private mode */ } }, 300);
  }
  function zApply() {                                 // HERESY 1951: the world in its window: scaled, moved, never out of it
    var box = $("postCanvas"), w = box && box.querySelector(".pcv-world");
    if (!w) return;
    var bw = box.clientWidth, bh = box.clientHeight, ww = (CV.worldW || bw) * CV.z, wh = (CV.worldH || bh) * CV.z;
    CV.px = ww <= bw ? zClamp(CV.px, 0, bw - ww) : zClamp(CV.px, bw - ww, 0);
    CV.py = wh <= bh ? zClamp(CV.py, 0, bh - wh) : zClamp(CV.py, bh - wh, 0);
    w.style.transform = "translate(" + Math.round(CV.px) + "px, " + Math.round(CV.py) + "px) scale(" + CV.z + ")";
    box.style.backgroundSize = 10 * CV.z + "px " + 10 * CV.z + "px";   // the grid goes with it
    box.style.backgroundPosition = Math.round(CV.px) + "px " + Math.round(CV.py) + "px";
    box.classList.toggle("is-small", CV.z < 0.75);   // HERESY 2570 (the UIX audit, item 66): under 75 % the values' arrows hide (8 px high); a click on the value still opens its list
    var b = $("pcvZoom100");
    if (b) b.textContent = Math.round(CV.z * 100) + " %";
  }
  function zTo(z, mx, my) {                            // scaled about a point of the window (its middle when none)
    var box = $("postCanvas");
    if (!box) return;
    if (mx == null) { mx = box.clientWidth / 2; my = box.clientHeight / 2; }
    z = zClamp(z, ZMIN, ZMAX);
    CV.px = mx - (mx - CV.px) * z / CV.z; CV.py = my - (my - CV.py) * z / CV.z; CV.z = z;
    zApply(); zStore();
  }
  function zFit() {                                    // the whole world in sight, never above 100 %
    var box = $("postCanvas");
    if (!box) return;
    CV.z = zClamp(Math.min(1, box.clientWidth / Math.max(1, CV.worldW), box.clientHeight / Math.max(1, CV.worldH)), ZMIN, ZMAX);
    CV.px = 0; CV.py = 0; zApply(); zStore();
  }
  function selPaint() {                               // HERESY 1951: the selection's outline, without drawing the canvas anew
    var box = $("postCanvas");
    if (box) Array.prototype.forEach.call(box.querySelectorAll(".pcv-node"), function (n) { n.classList.toggle("is-selected", !!CV.sel[n.dataset.node]); });
    var h = box && box.querySelector(".pcv-nodes");
    if (h) h.dataset.html = "";                       // the next paint writes it into the nodes' own markup
  }
  function selClear() { if (Object.keys(CV.sel).length) { CV.sel = {}; selPaint(); } }
  // HERESY 1954 (Viktor 30.10.2026: «давай как в Comfy настоящий Mute с шорткатами Комфи»): Ctrl+M mutes the nodes selected (else the one under the
  // pointer, or the one whose window is open): a muted node does not run, from its window or on the way (the way stops before it, what follows it
  // takes its output); Ctrl+B bypasses them on the way, as their right-click does. Kept in this browser
  function mutable(id) {
    if (!id || id === "take" || id === "importPanel" || id === "madePanel" || id === CMP || id === "audioPanel") return false;
    var st = STEPS.filter(function (x) { return x.id === id; })[0];
    return !!(st || cloneOf(id));
  }
  function targets() {
    if (CV.open) return [CV.open];
    var sel = Object.keys(CV.sel);
    return sel.length ? sel : CV.hover ? [CV.hover] : [];
  }
  function muteToggle(ids) {
    ids = (ids || []).filter(mutable);
    if (!ids.length) return false;
    var all = ids.every(function (id) { return CV.muted[id]; });
    ids.forEach(function (id) { if (all) delete CV.muted[id]; else CV.muted[id] = 1; });
    try { localStorage.setItem(MUTE_KEY, JSON.stringify(CV.muted)); } catch (e) { /* private mode */ }
    pfDirty();                                        // HERESY 1957
    pfSay(tr(all ? "{0} unmuted" : "{0} muted: it does not run, nor what follows it on the way").replace("{0}", ids.map(nodeWord).join(", ")));
    if (CV.open && $("ndBox")) ndMuted($("ndBox"), CV.open);
    var h = $("postCanvas") && $("postCanvas").querySelector(".pcv-nodes"); if (h) h.dataset.html = "";
    cvPaint();
    return true;
  }
  function bypassMany(ids) {
    ids = (ids || []).filter(function (id) { return !!chainNode(id); });
    ids.forEach(toggleBypass);
    return ids.length > 0;
  }
  function ndMuted(box, id) {                          // the window of a muted node says so, its runs held
    var on = !!CV.muted[id], say = box.querySelector(".nd-muted");
    box.classList.toggle("is-muted", on);
    if (say) say.hidden = !on;
    var until = box.querySelector(".nd-until");
    if (until && on) until.disabled = true;
  }
  function legPlace() {                               // HERESY 1951 («Подсказки проводкой подними вертикально в центр между этими нодами»)
    var box = $("postCanvas"), lg = box && box.querySelector(".pcv-legend"), tk = box && box.querySelector('.pcv-node[data-node="take"]'),
        im = box && box.querySelector('.pcv-node[data-node="importPanel"]');
    if (!lg) return;
    var kept = null;                                   // HERESY 1956: where it was dragged, kept until Arrange
    try { kept = JSON.parse(localStorage.getItem(LEG_AT) || "null"); } catch (e) { kept = null; }
    if (Array.isArray(kept)) {
      lg.style.left = Math.round(Math.max(0, Math.min((CV.worldW || box.clientWidth) - lg.offsetWidth, +kept[0] || 0))) + "px";
      lg.style.top = Math.round(Math.max(0, Math.min((CV.worldH || box.clientHeight) - lg.offsetHeight, +kept[1] || 0))) + "px";
      return;
    }
    if (!tk || !im) return;
    var rs = Array.prototype.map.call(box.querySelectorAll(".pcv-node"), function (n) { return [n.offsetLeft - 8, n.offsetTop - 8, n.offsetLeft + n.offsetWidth + 8, n.offsetTop + n.offsetHeight + 8]; });
    var w = lg.offsetWidth, h = lg.offsetHeight, free = function (x, y) { return rs.every(function (r) { return x + w <= r[0] || x >= r[2] || y + h <= r[1] || y >= r[3]; }); };
    var x = im.offsetLeft, a = tk.offsetTop + tk.offsetHeight + 10, b = im.offsetTop - h - 10, mid = Math.round((a + b) / 2), at = null;
    for (var d = 0; a <= b && !at && d <= (b - a) / 2 + 10; d += 10) {   // the middle between the take and the import, else the nearest free place in that column
      if (mid - d >= a && free(x, mid - d)) at = [x, mid - d]; else if (mid + d <= b && free(x, mid + d)) at = [x, mid + d];
    }
    if (!at) at = [im.offsetLeft + im.offsetWidth + 20, im.offsetTop];   // no room there: beside the import
    lg.style.left = Math.round(at[0]) + "px"; lg.style.top = Math.round(Math.max(0, at[1])) + "px";
  }
  // HERESY 1998 (Viktor 01.11.2026: «К нодам, как в Комфи, в строку с заголовкам… лучше без пёстрости, а нашим SVG стилем»): a node's outline before
  // its name, in the head's own colour: the Studio's own nodes by name, its built-in steps by id, a plugin's by its group
  var NODE_ICO = { take: "disc", chain: "layers", importPanel: "import", audioPanel: "vol-hi", debuzzPanel: "waveform", upscalePanel: "chevrons-up",
                   derivedPanel: "rows-2", dawPanel: "sliders", gatePanel: "activity", remasterPanel: "gauge", spectrumPanel: "spectrum", inspectPanel: "scope",
                   glossPanel: "spell-check", midiPanel: "music", madePanel: "folder", treePanel: "folder", comparePanel: "git-compare" };   // 2949
  var STEP_ICO = { lead: "ear", tamer: "shield", shape: "activity", duck: "vol-lo", ambient: "sparkles", pianoteq: "music", organteq: "music", airteq: "music", vupscale: "chevrons-up",
                   report: "cols-2", match: "swap", lift: "text-larger", mono: "scaling", glue: "layers", ceiling: "gauge", analog: "plug-zap", "analog-stems": "plug-zap" };   // 3518
  var GROUP_ICO = { mend: "eraser", finish: "sparkles", look: "eye", setup: "cog" };
  function nodeIco(nd) {
    var id = nd.clone || nd.id, st = nd.step, n = NODE_ICO[id] || (st && st.builtin && STEP_ICO[st.pstep]) || (st && GROUP_ICO[st.group || "finish"]) || "";
    return n && window.HeresyIcons && window.HeresyIcons.ui ? '<span class="pcv-ico" aria-hidden="true">' + window.HeresyIcons.ui(n) + "</span>" : "";
  }
  // HERESY 2725 (the resource audit of 18.11.2026, R1a: the canvas drawn whole every second while nothing ran, 43 ms a tick, 4.8 s of the
  // browser's minute): the pulses' second paints only while something runs (the chain's job, a step's panel), once more when a node is still
  // drawn running (its pulse put out), and once when the take's length comes in from the Library (that sends no event of its own)
  function cvLive() {
    var box = $("postCanvas"), row = state.take && window.HeresyCollection && window.HeresyCollection.row ? window.HeresyCollection.row(state.take.name) : null;
    var k = (state.take ? state.take.name : "") + "|" + (row ? row.seconds : "");
    if (k !== CV.liveKey) { CV.liveKey = k; return true; }
    return !!((chain.job && chain.job.status === "running") || document.querySelector("#postSteps [data-step-panel].is-running") ||
      (box && box.querySelector(".pcv-node.is-running")));
  }
  function cvPulse() { if (CV.on && !document.hidden && $("view-post") && !$("view-post").classList.contains("is-hidden") && cvLive()) cvPaint(); }
  function cvPaint() {
    var box = $("postCanvas");
    if (!box || box.hidden || CV.drag) return;
    cvFit();
    var nodes = cvNodes(), f = cvFlows(), W = box.clientWidth * (CV.full ? 2 : 1), H = box.clientHeight, PAD = 22;   // 1969: FULL's world twice the window's width, its tall nodes in more columns
    NODE_W = CV.full ? NODE_W_FULL : NODE_W_SIMPLE;   // HERESY 1969
    var cur = chain.job && chain.job.status === "running" && Array.isArray(chain.job.steps) ? chain.job.steps.filter(function (s) { return s.status === "running"; })[0] : null;
    CV.runId = cur ? pipeNode(cur) : "";              // HERESY 1953: the step the way runs now, its node alive
    var L = cvLayout(nodes, W, H);                   // HERESY 1569
    var WH = CV.worldH, world = box.querySelector(".pcv-world");   // HERESY 1951: the world as wide as the window, as tall as its columns need
    CV.worldW = W;
    if (world) { world.style.width = W + "px"; world.style.height = WH + "px"; }
    var row = state.take && window.HeresyCollection && window.HeresyCollection.row ? window.HeresyCollection.row(state.take.name) : null, secs = row && row.seconds;
    var html = nodes.map(function (nd) {
      var p = CV.pos[nd.id], x = p ? snap(p[0] * (W - NODE_W)) : L[nd.id][0], y = p ? snap(p[1] * (WH - NODE_H)) : L[nd.id][1];   // 1569: on the grid
      var st = nd.step, done = st && !nd.clone && state.done[st.step], tab = st && !nd.clone && document.querySelector('#postSteps [data-step-panel="' + st.id + '"]');   // 1516: the step's marks on its own
      var made = nd.id === "take" ? f.total : nd.id === "chain" ? 0 : f.count[nd.id] || 0, own = nd.own ? ' translate="no"' : "";
      var meta = (done ? '<span class="pcv-done">\u2713</span>' : "") + (made ? '<span class="pcv-made">' + esc(tr("{0} made").replace("{0}", made)) + "</span>" : "") +
        (nd.id === "take" && secs ? '<span class="pcv-made mono">' + Math.floor(secs / 60) + ":" + ("0" + Math.floor(secs % 60)).slice(-2) + "</span>" : "");
      if (nd.id === "chain") meta = chainMeta();          // HERESY 1510
      var by = bypassed(nd.id);                         // HERESY 1508
      if (by) meta = '<span class="pcv-by">bypassed</span>' + meta;
      if (CV.muted[nd.id]) meta = '<span class="pcv-mute">muted</span>' + meta;   // HERESY 1954
      var tst = CV.test || {};                         // HERESY 1571
      var cls = (tst.ok && tst.ok[nd.id] ? "is-test-ok " : "") + (tst.bad && tst.bad[nd.id] ? "is-test-bad " : "") + (nd.id === CV.target ? "is-target " : "") + "pcv-node pcv-" + (st ? st.group || "finish" : nd.id === "take" ? "take" : "import") + (st && st.plugin ? " is-plugin" : "") + (done ? " is-done" : "") + (by ? " is-bypassed" : "") +
        ((tab && tab.classList.contains("is-running")) || (nd.id === "chain" && chain.job && chain.job.status === "running") || nd.id === CV.runId ? " is-running" : "") + (st && !nd.clone && st.id === state.current ? " is-active" : "") + (nd.id === CV.open ? " is-open" : "") + (nd.clone ? " is-clone" : "") +
        (CV.way && st && st.group !== "setup" && !CV.way[nd.clone || nd.id] ? " is-off-way" : "") + (CV.sel[nd.id] ? " is-selected" : "") + (CV.muted[nd.id] ? " is-muted" : "");   // HERESY 1951; 1954
      var face = faceable(nd.id);                      // HERESY 1969: FULL: its settings on its face, the node a group (a button holds no fields)
      return (face ? '<div role="group" class="' + cls + ' is-full"' : '<button type="button" class="' + cls + '"') + ' data-node="' + esc(nd.id) + '"' + (nodeTip(nd) && !face ? ' data-tip="' + esc(nodeTip(nd)) + '"' : "") + ' style="left:' + Math.round(x) + "px;top:" + Math.round(y) + 'px">' +
        '<span class="pcv-top"' + (face && nodeTip(nd) ? ' data-tip="' + esc(nodeTip(nd)) + '"' : "") + '>' + (nd.n ? '<span class="pcv-n">' + nd.n + "</span>" : "") +   // 1969: a face's tip on its head
         nodeIco(nd) + '<span class="pcv-name"' + (st && st.plugin && !st.builtin || nd.clone || nd.ownName ? ' translate="no"' : "") + ">" + esc(nd.name) + "</span>" + (nd.id === "dawPanel" ? betaBadge() : "") +
        (nd.id === CV.target ? '<span class="pcv-target" data-tip="The target: Run the way runs up to here">\u25ce</span>' : "") +   // HERESY 1571
        (faceKind(nd.id) ? '<span class="pcv-fold" role="button" tabindex="-1" data-pcv-fold="' + esc(nd.id) + '" data-tip="' +   // HERESY 1971
          esc(tr(face ? "Fold its settings away: a click on its name opens them in its window" : "Its settings back on its face")) + '">' + (face ? "\u25be" : "\u25b8") + "</span>" : "") +
        '<i class="pcv-live" aria-hidden="true"></i></span><span class="pcv-say"' + own + ">" + esc(nd.say) + '</span><span class="pcv-meta">' + meta + "</span>" +
        (nd.id === CV.runId && CV.runId ? '<span class="pcv-run"><span class="pcv-prog is-unknown"><i></i></span><span class="pcv-eta mono"></span>' +   // HERESY 1962
          '<span class="pcv-stop" role="button" tabindex="-1" data-pcv-stop="1" data-tip="' + esc(tr("Stop the way here: the step running ends now, what was made before stays")) + '" aria-label="' + esc(tr("Stop")) + '">\u25a0</span></span>' : "") +
        (face ? portsHtml(nd) + '<div class="pcv-face" data-face="' + esc(nd.id) + '"></div>' : portsHtml(nd)) +   // 1974: on a face the slots under its head, as ComfyUI's
        (face ? "</div>" : "</button>");   // HERESY 1582: its slots, named, of a class each (1510, 1570: where a wire is drawn to, and from)
    }).join("");
    var holder = box.querySelector(".pcv-nodes");
    if (holder.dataset.html !== html) { holder.innerHTML = html; holder.dataset.html = html; }
    facesMount();                                    // HERESY 1969: before the heights are measured, as tall as their settings make them
    var hs = {}, seen = [], moved = !CV.hs;          // HERESY 1951: each node's height as drawn; a row as tall as most are and the gap
    Array.prototype.forEach.call(holder.children, function (n) {
      var h = n.offsetHeight; hs[n.dataset.node] = h; seen.push(h);
      if (CV.hs && Math.abs((CV.hs[n.dataset.node] || 0) - h) >= GRID) moved = true;
    });
    seen.sort(function (a, b) { return a - b; });
    var mid = seen.length ? seen[seen.length >> 1] : 0, rh = mid ? Math.max(100, snap(mid + CV.gap)) : CV.rowH;
    if (mid && (moved || rh !== CV.rowH) && !CV.relaid) { CV.hs = hs; CV.nodeH = mid; CV.rowH = rh; CV.relaid = true; holder.dataset.html = ""; cvPaint(); CV.relaid = false; return; }
    CV.wires = cvWireList(f);
    cvWires();
    legPlace();                                     // HERESY 1951
    zApply();
  }
  function cvWorldRect() {                            // HERESY 1951: the world's own box on the screen (its scale and its move in it)
    var box = $("postCanvas"), w = box && box.querySelector(".pcv-world");
    return (w || box).getBoundingClientRect();
  }
  function cvWires() {
    var box = $("postCanvas"), svg = box && box.querySelector(".pcv-wires");
    if (!svg) return;
    var at = {}, B = cvWorldRect(), z = CV.z || 1;     // HERESY 1951: places in the world, whatever its scale
    Array.prototype.forEach.call(box.querySelectorAll(".pcv-node"), function (n) {
      var slots = { ins: [], outs: [] };               // HERESY 1582: each slot's place on the canvas
      Array.prototype.forEach.call(n.querySelectorAll(".pcv-port"), function (p) {
        var r = p.getBoundingClientRect(), c = { x: (r.left + r.width / 2 - B.left) / z, y: (r.top + r.height / 2 - B.top) / z };
        if (p.classList.contains("is-out")) slots.outs.push({ t: p.dataset.type, x: c.x, y: c.y }); else slots.ins.push({ t: p.dataset.in, x: c.x, y: c.y });
      });
      at[n.dataset.node] = { x: n.offsetLeft, y: n.offsetTop, w: n.offsetWidth, h: n.offsetHeight, ins: slots.ins, outs: slots.outs };
    });
    function slotPath(a, b) {                          // HERESY 1582: out of a's slot of its class into b's slot that takes it
      var o = a.outs[0], cls = o ? o.t : "file";
      var i = b.ins.filter(function (s) { return s.t === cls; })[0] || b.ins.filter(function (s) { return takes(s.t, cls); })[0];
      if (!o || !i) return null;
      var d = Math.max(40, Math.abs(i.x - o.x) / 2);
      return { d: "M" + o.x + "," + o.y + " C" + (o.x + d) + "," + o.y + " " + (i.x - d) + "," + i.y + " " + i.x + "," + i.y, t: cls };
    }
    function path(a, b) {
      if (Math.abs(a.x - b.x) < a.w * .6) {                // one above the other: from the edge that faces the other
        var up = b.y < a.y, y1 = up ? a.y : a.y + a.h, y2 = up ? b.y + b.h : b.y, cx = a.x + a.w / 2, bx = b.x + b.w / 2, k = Math.max(24, Math.abs(y2 - y1) / 2) * (up ? -1 : 1);
        return "M" + cx + "," + y1 + " C" + cx + "," + (y1 + k) + " " + bx + "," + (y2 - k) + " " + bx + "," + y2;
      }
      var ltr = b.x >= a.x, x1 = ltr ? a.x + a.w : a.x, x2 = ltr ? b.x : b.x + b.w, y1 = a.y + a.h / 2, y2 = b.y + b.h / 2, d = Math.max(40, Math.abs(x2 - x1) / 2) * (ltr ? 1 : -1);
      return "M" + x1 + "," + y1 + " C" + (x1 + d) + "," + y1 + " " + (x2 - d) + "," + y2 + " " + x2 + "," + y2;
    }
    var way = wayPairs(), flow = (CV.test && CV.test.flow) || {};   // HERESY 1570, 1571
    var onWay = {};                                      // HERESY 1580: a step on the way takes from the way, its own Source is not drawn
    Object.keys(way).forEach(function (k) { onWay[k.split(">")[1]] = 1; });
    svg.innerHTML = (CV.wires || []).map(function (w) {
      var a = at[w[0]], b = at[w[1]], k = w[0] + ">" + w[1];
      if (!a || !b) return "";
      if (w[4] && !way[k] && onWay[w[1]] && !w[3]) return "";
      var hint = !way[k] && !w[3] && !w[4] && !flow[k];   // HERESY 1580: a road it may take, drawn only while a wire is dragged
      var sp = slotPath(a, b), d = sp ? sp.d : path(a, b), cls = sp ? " t-" + sp.t : "";   // HERESY 1582: a node with no slot keeps the old way
      return '<path class="pcv-wire' + cls + (way[k] && CV.runId && w[1] === CV.runId ? " is-live" : "") + (w[2] ? " is-any" : "") + (hint ? " is-hint" : "") + (w[3] ? " is-lit" : "") + (w[4] ? " is-chosen" : "") + (bypassed(w[0]) || bypassed(w[1]) ? " is-bypass" : "") + (way[k] ? " is-way" : "") + (flow[k] ? " is-flow" : "") + '" data-wire="' + esc(k) + '" d="' + d + '"/>' +
        (way[k] ? '<path class="pcv-hit" data-cut="' + esc(k) + '" d="' + d + '"><title>' + esc(tr("A click cuts the way here")) + "</title></path>" : "");
    }).join("");
  }
  // ---- HERESY 1515 (Viktor 16.10.2026: «Профили по сетапу нод»): the Refiner's setups by name, kept by the lab (every browser of the Studio):
  // what its steps are set to and where the canvas's nodes stand, never a take's own sources; a click on one sets every step as a hand would
  // (each control says change, its own prefs kept by its own module), its right-click sets it, keeps the setup as it is now under its name,
  // or deletes it (asked first)
  var PF = { list: [], loaded: false, failed: "" };   // HERESY 2200: failed, why the last ask got no list
  // HERESY 1957 (Viktor 30.10.2026: «При F5 моя раскладка исчезла из канваса Огранщика… продумай кеширование в браузере и сохранение состояния в
  // файлах пользователя в Студии. Предложение сохранить текущий изменённый воркфлоу, если нет уже сохранения, и если этот же редактируется,
  // предложить перезаписать. Ctrl+S те же действия»): the profile in hand (the lab keeps profiles in the user's files: the way, its steps' settings,
  // where the nodes stand, the clones) and whether the canvas changed since it was set or kept; Ctrl+S keeps it, overwriting the one in hand when
  // asked; another profile set over changes not kept asks first
  PF.cur = ""; PF.dirty = false;
  try { PF.cur = localStorage.getItem("yue2.refinerProfileCur") || ""; PF.dirty = localStorage.getItem("yue2.refinerDirty") === "1"; } catch (e) { /* private mode */ }
  function pfMark(on) {
    PF.dirty = !!on;
    try { localStorage.setItem("yue2.refinerDirty", PF.dirty ? "1" : "0"); } catch (e) { /* private mode */ }
    var b = $("pcvProfBtn");
    if (!b) return;
    if (b.dataset.tipBase == null) b.dataset.tipBase = (window.RuachI18n && window.RuachI18n.enAttr ? window.RuachI18n.enAttr(b, "data-tip") : "") || b.dataset.tip || "";   // HERESY 2570: its English, so a language changed later says it anew
    b.classList.toggle("is-dirty", PF.dirty);
    b.dataset.tip = tr(b.dataset.tipBase) + "\n" + (PF.cur ? tr("In hand: «{0}»").replace("{0}", PF.cur) : tr("No profile in hand")) +
      (PF.dirty ? " \u00b7 " + tr("changed, not kept: Ctrl+S keeps it") : "");
  }
  function pfCur(name) { PF.cur = name || ""; try { localStorage.setItem("yue2.refinerProfileCur", PF.cur); } catch (e) { /* private mode */ } pfMark(false); }
  function pfDirty() { if (!PF.dirty) pfMark(true); }
  window.addEventListener("ruach-lang", function () { if ($("pcvProfBtn")) pfMark(PF.dirty); });   // HERESY 2570 (the UIX audit, item 65): its two lines in the new language
  function pfKeepAsk() {                              // Ctrl+S: the profile in hand overwritten, or the way kept under a new name
    if (!PF.cur || !window.HeresyDialog || !window.HeresyDialog.choose) { pfSaveAs(); return; }
    window.HeresyDialog.choose(tr("Keep the way as it is now?") + "\n\n" + tr("The way, its steps' settings, where the nodes stand and the clones, in the Studio's files."), [
      { label: tr("Overwrite «{0}»").replace("{0}", PF.cur), value: "over" }, { label: tr("Save as a new profile\u2026"), value: "new" }], { cancel: tr("Cancel") })
      .then(function (v) { if (v === "over") pfSave(PF.cur); else if (v === "new") pfSaveAs(); });
  }
  var PF_SKIP = /Source$|^specCompare$|^rmTrim|^mx|^au|^imp|^pcv|^hc/;   // a take's own: its sources and its cut points
  function fieldsOf(root, into) {                   // 1516: a root's settings (the page's, a panel's), by id, a plugin's by its key
    var fields = into || {};
    Array.prototype.forEach.call(root.querySelectorAll("input[id], select[id], textarea[id]"), function (el) {
      if (PF_SKIP.test(el.id) || /^(file|button|search|submit)$/.test(el.type)) return;
      fields[el.id] = el.type === "checkbox" || el.type === "radio" ? el.checked : el.value;
    });
    Array.prototype.forEach.call(root.querySelectorAll("[data-pl-key]"), function (el) {
      var panel = el.closest(".pl-panel");
      if (panel) fields["pl:" + panel.id + ":" + el.dataset.plKey] = el.type === "checkbox" ? el.checked : el.dataset.want || el.value;   // 3242's follow-up: a choice waiting for its list kept as chosen
    });
    return fields;
  }
  function fieldsSet(f) {                            // as a hand would: each control says change; a choice this Studio has not is skipped
    var n = 0;
    Object.keys(f || {}).forEach(function (k) {
      var el;
      if (k.indexOf("pl:") === 0) {
        var a = k.split(":"), panel = $(a[1]);
        el = panel ? panel.querySelector('[data-pl-key="' + a.slice(2).join(":").replace(/"/g, "") + '"]') : null;
      } else el = $(k);
      if (!el || (el.id && PF_SKIP.test(el.id))) return;
      if (el.type === "checkbox" || el.type === "radio") { if (el.checked === !!f[k]) return; el.checked = !!f[k]; }
      else {
        var v = String(f[k]);
        if (el.value === v) return;
        if (el.tagName === "SELECT" && !Array.prototype.some.call(el.options, function (o) { return o.value === v; })) {
          if (el.dataset.plWait) { el.dataset.want = v; n++; }   // HERESY 3242, the verifier's follow-up of 04.12: a choice whose list the lab has not given yet, set when it comes (plugPick), counted
          return;
        }
        el.value = v;
      }
      el.dispatchEvent(new Event("input", { bubbles: true })); el.dispatchEvent(new Event("change", { bubbles: true }));
      n++;
    });
    return n;
  }
  function setupNow() {
    var fields = {};
    [$("view-post"), $("ndBox")].filter(Boolean).forEach(function (root) { fieldsOf(root, fields); });
    if (CV.swap) {                                    // 1516: a clone open: its settings are the clone's, the step's own are those kept aside
      var cl = cloneOf(CV.swap.id);
      if (cl && CV.el) cl.fields = fieldsOf(CV.el);
      Object.keys(CV.swap.keep).forEach(function (k) { fields[k] = CV.swap.keep[k]; });
    }
    return { fields: fields, canvas: JSON.parse(JSON.stringify(CV.pos || {})), clones: JSON.parse(JSON.stringify(CV.clones)), own: PIPE.own ? JSON.parse(JSON.stringify(PIPE.own)) : null, target: CV.target,   // 1570, 1571
             names: JSON.parse(JSON.stringify(namesNow())) };   // HERESY 2012
  }
  function setupApply(setup) {
    if (CV.swap) cvClose();                           // 1516: the step's own settings back in their panel first
    if (setup && setup.own) { PIPE.own = JSON.parse(JSON.stringify(setup.own)); ownSync(); }   // HERESY 1570: before the profile's choice is set
    if (setup && typeof setup.target === "string") { CV.target = setup.target; try { localStorage.setItem(TARGET_KEY, CV.target); } catch (e) { /* private mode */ } }
    var n = fieldsSet(setup && setup.fields);
    if (setup && setup.names && typeof setup.names === "object") {   // HERESY 2012: the profile's names for its flow; one from before them leaves them
      CV.names = CV.names || {};
      var nk = PIPE.on || "classic";
      if (Object.keys(setup.names).length) CV.names[nk] = JSON.parse(JSON.stringify(setup.names)); else delete CV.names[nk];
      namesStore();
    }
    if (setup && Array.isArray(setup.clones)) { CV.clones = JSON.parse(JSON.stringify(setup.clones)); clStore(); }   // 1516; a profile from before the clones leaves them
    if (setup && setup.canvas) { CV.pos = JSON.parse(JSON.stringify(setup.canvas)); cvStore(); var h = $("postCanvas") && $("postCanvas").querySelector(".pcv-nodes"); if (h) h.dataset.html = ""; }
    cvPaint();
    return n;
  }
  // ---- HERESY 1516 (Viktor 16.10.2026: «Клонирование некоторых нод»): a step's node cloned: a second Remaster (an Upscale, a Debuzz, a plugin's
  // step) with its own settings, beside its own. Its window is the step's own panel with the clone's settings in it while it is open (the
  // step's own are put back on closing), so a run from there runs with them and its file lands in the tree as the step's always does
  var CLONES_KEY = "yue2.refinerClones", CLONABLE = { debuzzPanel: 1, upscalePanel: 1, remasterPanel: 1, gatePanel: 1 }, CLONE_MAX = 8;   // 1547
  CV.clones = []; CV.swap = null;
  function clRecall() {
    try { CV.clones = (JSON.parse(localStorage.getItem(CLONES_KEY) || "[]") || []).filter(function (c) { return c && c.id && c.of && c.n; }); } catch (e) { CV.clones = []; }
  }
  function clStore() { try { localStorage.setItem(CLONES_KEY, JSON.stringify(CV.clones)); } catch (e) { /* private mode */ } }
  function clonable(id) { return !!CLONABLE[id] || /^pl-/.test(id); }
  function cloneOf(id) { return CV.clones.filter(function (c) { return c.id === id; })[0] || null; }
  function clMark(n) { return n >= 2 && n <= 20 ? String.fromCharCode(0x2460 + n - 1) : "#" + n; }   // the step's own is \u2460, its clones \u2461…
  function clSay(c) {                                // the clone's own choice, as its panel names it: the remaster's preset, the upscale's mode…
    var f = c.fields || {}, keys = Object.keys(f), num = "";
    for (var i = 0; i < keys.length; i++) {
      var el = $(keys[i]);
      if (!el) continue;
      if (el.tagName === "SELECT") {
        var o = Array.prototype.filter.call(el.options, function (x) { return x.value === String(f[keys[i]]); })[0];
        if (o) return o.textContent.trim();
      } else if (!num && el.type === "number") {
        var lab = el.closest("label"), cap = lab && lab.querySelector(".label");
        num = (cap ? cap.textContent.trim() + " " : "") + f[keys[i]];
      }
    }
    return num || tr("its own settings");
  }
  function clPlace(o, out) {                         // beside its own in its column: half a row down, then further, then up
    var maxRow = Math.max(2, out.reduce(function (m, x) { return Math.max(m, Math.ceil(x.row)); }, 0));
    var taken = out.filter(function (x) { return x.col === o.col; }).map(function (x) { return x.row; });
    var tries = [0.5, 1, 1.5, 2, -0.5, -1, -1.5, -2];
    for (var i = 0; i < tries.length; i++) {
      var r = o.row + tries[i];
      if (r < 0 || r > maxRow) continue;
      if (taken.every(function (t) { return Math.abs(t - r) >= 0.5; })) return [o.col, r];
    }
    return [o.col, Math.min(maxRow, o.row + 0.25)];
  }
  function cvClone(id) {
    pfDirty();                                        // HERESY 1957
    var src = cloneOf(id), of = src ? src.of : id, el = $(of);
    if (!el || !clonable(of)) return "";
    if (CV.clones.filter(function (c) { return c.of === of; }).length >= CLONE_MAX) { pfSay(tr("Eight clones of one step are enough"), true); return ""; }
    var used = CV.clones.filter(function (c) { return c.of === of; }).map(function (c) { return c.n; }), n = 2;
    while (used.indexOf(n) >= 0) n++;
    var cl = { id: "clone-" + of + "-" + n, of: of, n: n, fields: src ? JSON.parse(JSON.stringify(src.fields || {})) : fieldsOf(el) };
    CV.clones.push(cl); clStore(); cvPaint();
    pfSay(tr("{0} cloned: its window holds its own settings").replace("{0}", cvTitle(cl.id).replace(/^\d+ \u00b7 /, "")));
    return cl.id;
  }
  function cvUnclone(id, asked) {
    var cl = cloneOf(id);
    if (!cl) return;
    var go = asked || !window.HeresyDialog ? Promise.resolve(true)
      : window.HeresyDialog.confirm(tr("Delete the clone «{0}»? Its settings go with it.").replace("{0}", cvTitle(id).replace(/^\d+ \u00b7 /, "")), { ok: tr("Delete"), cancel: tr("Cancel"), danger: true });
    go.then(function (yes) {
      if (yes !== true) return;
      if (CV.open === id) cvClose();
      CV.clones = CV.clones.filter(function (c) { return c.id !== id; });
      delete CV.pos[id]; pfDirty();                   // 1957
      clStore(); cvStore(); cvPaint();
    });
  }
  function pfSay(text, bad) { if (chain.hooks && chain.hooks.toast) chain.hooks.toast(text, bad ? "bad" : undefined); }
  function pfPaint() {
    var box = $("pcvProfiles");
    if (!box) return;
    box.innerHTML = '<span class="pcv-prof-cap">Profiles</span>' + PF.list.map(function (p) {
      return '<button type="button" class="btn ghost small pcv-prof" data-prof="' + esc(p.name) + '" translate="no" data-tip="' + esc(tr("Set every step as it was kept under this name") + " \u00b7 " + p.saved) + '">' + esc(p.name) + "</button>";
    }).join("") + '<button type="button" class="btn ghost small" id="pcvSaveAs" data-tip="The setup as it is now (the steps\' settings and where the nodes stand, never a take\'s sources) under a name">Save as\u2026</button>';
  }
  function pfAsk(body) {
    return fetch("/lab/refiner/profiles", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) })
      .then(function (r) { return r.json().then(function (j) { if (!r.ok) throw new Error(j.error || r.status); return j; }); })
      .then(function (d) { PF.list = d.profiles || []; pfPaint(); return d; });
  }
  // HERESY 2200 (the neutral-value pass): a refusal of the lab (the door's 502 while it restarts, a 500, no answer) was taken for «no profiles»:
  // the list empty and loaded, the menu offering only Save as…, and Save as… asking nothing before it overwrote a name kept there. Now a 404 (an
  // older lab) is still none; any other refusal leaves the list not loaded, said in the menu with its reason and Ask again, and asked again as the
  // canvas opens next
  function pfLoad() {
    PF.failed = "";
    fetch("/lab/refiner/profiles", { priority: "low" }).then(function (r) {
      if (r.status === 404) return {};
      return r.json().then(function (b) { if (!r.ok) throw new Error((b && b.error) || "HTTP " + r.status); return b; }, function () { throw new Error("HTTP " + r.status); });
    }).then(function (d) { PF.list = (d && d.profiles) || []; PF.loaded = true; pfPaint(); },
      function (e) { PF.failed = failOf(e); PF.asked = false; pfPaint(); });
  }
  function pfHeld() {                                 // HERESY 2200: the names kept are not known: nothing kept under a name, said
    if (PF.loaded) return false;
    pfSay(PF.failed ? tr("The profiles did not load: {0}").replace("{0}", failWord(PF.failed)) : tr("Loading the profiles…"), true);
    if (PF.failed) pfLoad();
    return true;
  }
  function pfSave(name) {
    return pfAsk({ op: "save", name: name, setup: setupNow() }).then(function () { pfCur(name); pfSay(tr("Profile «{0}» kept").replace("{0}", name)); },   // 1957: in hand now
      function (e) { pfSay(tr("The profiles could not be kept: {0}").replace("{0}", e.message), true); });
  }
  function pfSaveAs(then) {
    if (!window.HeresyDialog || pfHeld()) return;     // HERESY 2200
    window.HeresyDialog.prompt(tr("A name for this setup"), PF.cur || "", { ok: tr("Keep it"), cancel: tr("Cancel"), max: 60, name: true }).then(function (name) {   // HERESY 2462
      name = String(name || "").trim();
      if (!name) return;
      var there = PF.list.some(function (x) { return x.name === name; });   // HERESY 1957: a name kept already, overwritten only when asked
      var go = there ? window.HeresyDialog.confirm(tr("The profile «{0}» is there already: overwrite it?").replace("{0}", name), { ok: tr("Overwrite"), cancel: tr("Cancel") }) : Promise.resolve(true);
      go.then(function (yes) { if (yes === true) pfSave(name).then(function () { if (typeof then === "function") then(); }); });
    });
  }
  function pfSet(name, sure) {
    var p = PF.list.filter(function (x) { return x.name === name; })[0];
    if (!p) return 0;
    if (PF.dirty && !sure && window.HeresyDialog && window.HeresyDialog.choose) {   // HERESY 1957: changes not kept, asked first
      window.HeresyDialog.choose(tr("The way in hand has changes not kept") + "\n\n" + tr("Setting «{0}» puts its own in their place.").replace("{0}", name), [
        { label: PF.cur ? tr("Overwrite «{0}» first").replace("{0}", PF.cur) : tr("Keep them under a name first\u2026"), value: "keep" }, { label: tr("Drop them"), value: "drop" }], { cancel: tr("Cancel") })
        .then(function (v) {
          if (v === "drop") pfSet(name, true);
          else if (v === "keep" && PF.cur) pfSave(PF.cur).then(function () { pfSet(name, true); });
          else if (v === "keep") pfSaveAs(function () { pfSet(name, true); });
        });
      return 0;
    }
    var n = setupApply(p.setup);
    pfCur(name);                                      // HERESY 1957
    pfSay(tr("Profile «{0}» set: {1} settings changed").replace("{0}", name).replace("{1}", n));
    return n;
  }
  function pfDelete(name) {
    var go = window.HeresyDialog ? window.HeresyDialog.confirm(tr("Delete the profile «{0}»?").replace("{0}", name), { ok: tr("Delete"), cancel: tr("Cancel"), danger: true }) : Promise.resolve(true);
    go.then(function (yes) {
      if (yes !== true) return;
      pfAsk({ op: "delete", name: name }).then(function () { if (PF.cur === name) pfCur(""); pfSay(tr("Profile «{0}» deleted").replace("{0}", name)); },
        function (e) { pfSay(tr("The profiles could not be kept: {0}").replace("{0}", e.message), true); });
    });
  }
  function cvSet(on) {
    CV.on = !!on;
    if (!CV.on) facesOff();                          // HERESY 1969: the list has its panels back
    if (CV.on && !PF.loaded && !PF.asked) { PF.asked = true; whenOpen(pfLoad); }   // HERESY 1515; 2105: asked as the Refiner opens, not at the page's boot
    cvStore();
    if (!CV.on) cvClose();
    var view = $("view-post"), box = cvBox(), btn = $("postView");
    if (view) view.classList.toggle("is-canvas", CV.on);
    box.hidden = !CV.on;
    if ($("pcvBar")) $("pcvBar").hidden = true;       // HERESY 1515; 1573: its profiles and Arrange are icons in the head now
    if ($("pcvHead")) $("pcvHead").hidden = !CV.on;
    wayBar(CV.on);                                    // HERESY 1598
    if (btn) {
      btn.textContent = CV.on ? "List" : "Canvas";
      btn.setAttribute("aria-pressed", String(CV.on));
      btn.dataset.tip = CV.on ? "The Refiner as its list of steps" : "The Refiner as a canvas of nodes: where the work flows, what each step takes and makes; a click on a node opens it";
    }
    cvPaint();
    // the pulses: a job of the page's modes (HERESY 2721), set once: every second while the Refiner is the room in front, every 15 s seen but untouched,
    // never in another room or hidden; 2725: only while something runs
    if (!CV.timer) CV.timer = window.HeresyIdle ? window.HeresyIdle.every(1000, cvPulse, { room: "post", idle: 15000 }) : setInterval(cvPulse, 1000);
    window.dispatchEvent(new Event("resize"));
  }
  function cvOrder() {                               // 1510: the chain second; 1516: a clone after its own
    var out = [];                                     // HERESY 1581: the take's node opens the Takes; the made node at the end (1598: no Chain node)
    var num = CV.num || {}, ids = STEPS.map(function (st) { return st.id; }).sort(function (a, b) { return (num[a] || 99) - (num[b] || 99); });
    ids.forEach(function (id) { out.push(id); CV.clones.forEach(function (c) { if (c.of === id) out.push(c.id); }); });
    out.push("madePanel");
    if ($(CMP)) out.push(CMP);                        // HERESY 2949
    return out;
  }
  function cvTitle(id) {
    if (id === "take" || id === "madePanel") return tr("Made from This Take");
    if (id === CMP) return tr("Compare");             // HERESY 2949
    if (id === "chain") return tr("Chain");
    var cl = cloneOf(id);                             // HERESY 1516
    if (cl) return cvTitle(cl.of) + " " + clMark(cl.n);
    var st = STEPS.filter(function (x) { return x.id === id; })[0];
    return st ? ((CV.num && CV.num[id]) ? CV.num[id] + " \u00b7 " : "") + tr(st.label) : id === "importPanel" ? tr("Import a Track") : id;   // HERESY 1581: the flow's number
  }
  function cvModal() {
    var back = $("ndVeil"), box = $("ndBox");
    if (box) return { back: back, box: box, body: box.querySelector(".nd-body") };
    back = document.createElement("div"); back.className = "nd-veil"; back.id = "ndVeil"; back.hidden = true;
    box = document.createElement("div"); box.className = "nd-box"; box.id = "ndBox"; box.hidden = true;
    RuachEsc.on(box, function () { cvClose(); });       // HERESY 3570: what is open inside it, or over it, closes first (it knew them by a list of classes)
    box.setAttribute("role", "dialog"); box.setAttribute("aria-modal", "true");
    box.innerHTML = '<div class="nd-head"><button type="button" class="btn ghost small nd-prev" data-nd="prev"></button><strong class="nd-title"></strong>' +
      '<button type="button" class="btn ghost small nd-next" data-nd="next"></button>' +
      '<button type="button" class="btn primary small nd-until" data-nd="until" hidden data-tip="The way up to this node and no further: a step bypassed on it is skipped, this one runs">Run up to here</button>' +
      '<span class="nd-muted" hidden>muted: Ctrl+M unmutes</span>' +   // HERESY 1954
      '<span class="spacer"></span>' +
      '<span class="row-hint nd-keys">Alt+\u2190 \u2192 the step before and after \u00b7 Esc back</span>' +
      '<button type="button" class="btn ghost small" data-nd="close">Close</button></div>' +
      // HERESY 1964 (Viktor 30.10.2026: «вкладку "Выхлоп ноды"»): a step's window in two tabs, its settings and what it made
      '<div class="nd-tabs" role="tablist" aria-label="The node\'s window"><button type="button" role="tab" class="btn ghost small" data-ndtab="set" aria-selected="true">Its settings</button>' +
      '<button type="button" role="tab" class="btn ghost small" data-ndtab="out" aria-selected="false">The node\'s output</button></div>' +
      '<div class="nd-body"></div><div class="nd-out" hidden></div>';
    document.body.appendChild(back); document.body.appendChild(box);
    back.addEventListener("click", function () { cvClose(); });
    box.addEventListener("click", function (e) {      // HERESY 1954: a muted node's own runs held
      if (!CV.open || !CV.muted[CV.open]) return;
      var run = e.target.closest(".nd-body .btn.primary, .nd-body .pl-run, [data-nd=until]");
      if (!run) return;
      e.preventDefault(); e.stopPropagation();
      pfSay(tr("{0} is muted: Ctrl+M unmutes it").replace("{0}", nodeWord(CV.open)), true);
    }, true);
    box.addEventListener("click", function (e) {
      var tb = e.target.closest("[data-ndtab]");       // HERESY 1964
      if (tb) { ndTab(tb.dataset.ndtab); return; }
      var b = e.target.closest("[data-nd]");
      if (!b) return;
      if (b.dataset.nd === "until") { if (runUntil(CV.open)) b.disabled = true; return; }   // HERESY 1508
      if (b.dataset.nd === "close") cvClose(); else cvStep(b.dataset.nd === "next" ? 1 : -1);
    });
    return { back: back, box: box, body: box.querySelector(".nd-body") };
  }
  // HERESY 1964 (Viktor 30.10.2026: «вкладку "Выхлоп ноды"… только её вход и то, что эта нода сделала, с богатыми плеерами дерева»): a step's
  // window in two tabs; the output one draws, in the tree's own rows, what went in and what this node made from the take, newest first
  function ndOutIds(id) {
    var cl = cloneOf(id), own = cl ? cl.of : id, D = window.HeresyDerived;
    return (D && D.list ? D.list() : []).filter(function (m) { return cvNodeOf(m) === own; }).map(function (m) { return m.id; });
  }
  function ndOutPaint(force) {
    var m = cvModal(), out = m.box.querySelector(".nd-out"), ids = ndOutIds(CV.open), key = (state.take ? state.take.name : "") + "|" + ids.join(",");
    if (!force && out.dataset.ids === key) return;     // the same branches: a player that plays keeps playing
    out.dataset.ids = key;
    if (window.HeresyDerived && window.HeresyDerived.renderInto) window.HeresyDerived.renderInto(out, ids);
  }
  function ndTab(k) {
    var m = cvModal(), out = m.box.querySelector(".nd-out"), tabs = m.box.querySelector(".nd-tabs");
    if (k === "out" && tabs.hidden && !CV.faceOnly) k = "set";
    CV.ndTab = k;
    Array.prototype.forEach.call(m.box.querySelectorAll("[data-ndtab]"), function (b) { b.setAttribute("aria-selected", b.dataset.ndtab === k ? "true" : "false"); });
    m.body.hidden = k === "out"; out.hidden = k !== "out";
    if (k === "out") ndOutPaint(true); else { out.innerHTML = ""; out.dataset.ids = ""; }
  }
  window.addEventListener("heresy-derived", function () { var m = cvModal(); if (CV.open && !m.box.hidden && !m.box.querySelector(".nd-out").hidden) ndOutPaint(false); });
  // HERESY 1573: a node's window as large as what it holds: a column of 1100 px for a step's settings, the window's width for what is wide;
  // as tall as its panel up to the room's height, centred in it, and centred again as the panel grows or folds
  var ND_WIDE = { dawPanel: 1 };                     // HERESY 1953: only the DAW the window's width, its lanes a timeline
  // HERESY 1953 (Viktor 30.10.2026: «На 2K мониторе всё растянуто, куча воды в модалке… адаптивные высоты и ширины модалок нод, чтобы не было
  // слишком тесно, и не разбухало окно на всю ширину экрана»): a node's window as wide as what it holds: a few settings a narrow column, a step
  // of many a middle one, a tree of waves, a spectrum or the lyrics a large one; never past 96 % of the screen
  var ND_SIZE = { comparePanel: "s", madePanel: "l", spectrumPanel: "l", glossPanel: "l", remasterPanel: "m", audioPanel: "m", derivedPanel: "m", gatePanel: "m", inspectPanel: "m",
                  midiPanel: "m", debuzzPanel: "s", upscalePanel: "s", importPanel: "s" };
  function ndSize(pid, el) {
    if (ND_WIDE[pid]) return "";
    if (ND_SIZE[pid]) return ND_SIZE[pid];
    return el && el.querySelectorAll("[data-pl-key]").length > 6 ? "m" : "s";   // a plugin's step: by the settings it has
  }
  function ndPlace(box) {
    var go = function () {
      if (box.hidden) return;
      var bar = parseFloat(getComputedStyle(document.documentElement).getPropertyValue("--playbar-h")) || 0, avail = window.innerHeight - bar;
      box.style.top = Math.max(Math.round(avail * 0.015), Math.round((avail - box.offsetHeight) / 2)) + "px";
    };
    requestAnimationFrame(go);
    if (!box._ndRo && window.ResizeObserver) { box._ndRo = new ResizeObserver(go); box._ndRo.observe(box); }
  }
  function cvOpen(id) {
    var cl = cloneOf(id), pid = cl ? cl.of : id;      // HERESY 1516: a clone's window is its own's panel
    if (id === "take") { pickTake(); return true; }  // HERESY 1581: the take's node opens the Takes, to pick another
    if (id === "chain") return false;               // HERESY 1598: no Chain node (and #chain is the Creator's run strip)
    var el = id === "madePanel" ? document.querySelector("#view-post > .dv-tree-box") : $(pid);   // 1581: the tree its own node's (1598: the chain's strip no node of its own)
    var faced = !cl && !!FACE[pid];                   // HERESY 1969: its settings on its face: the window its output only, the panel left there
    if (!el && CV.open === id) el = CV.el;
    if (!el) return false;
    cvClose(true);
    if (STEPS.some(function (st) { return st.id === pid; }) || pid === CMP) select(pid);   // the step's own: its events, its place in the list (2949: the Compare node's too)
    if (cl) { CV.swap = { id: id, keep: fieldsOf(el) }; fieldsSet(cl.fields); }   // 1516: the clone's settings in, the step's own kept aside
    var m = cvModal();
    CV.faceOnly = faced;
    if (!faced) {
      CV.hold = document.createComment("node " + id);
      el.parentNode.insertBefore(CV.hold, el);
      m.body.appendChild(el);
      if (el.tagName === "DETAILS") el.open = true;
    }
    CV.open = id; CV.el = faced ? null : el;
    var order = cvOrder(), i = order.indexOf(id), prev = order[(i - 1 + order.length) % order.length], next = order[(i + 1) % order.length];
    m.box.querySelector(".nd-title").textContent = cvTitle(id);
    var betaWas = m.box.querySelector(".nd-beta"); if (betaWas) betaWas.remove();   // HERESY 1795: beside the title, its text as it was
    if (pid === "dawPanel") m.box.querySelector(".nd-title").insertAdjacentHTML("afterend", betaBadge("nd-beta"));
    m.box.classList.toggle("is-clone", !!cl);          // HERESY 1516
    m.box.classList.toggle("is-wide", !!ND_WIDE[pid]); // HERESY 1573: what is wide the window's width (1953: the DAW alone)
    var sz = faced ? "l" : ndSize(pid, el);       // 1969: a face's window is its output, the tree's rows: large
    ["s", "m", "l"].forEach(function (k) { m.box.classList.toggle("nd-" + k, sz === k); });   // HERESY 1953
    m.box.querySelector(".nd-prev").textContent = "\u2039 " + cvTitle(prev).replace(/^\d+ \u00b7 /, "");
    m.box.querySelector(".nd-next").textContent = cvTitle(next).replace(/^\d+ \u00b7 /, "") + " \u203a";
    if (window.HeresyChoices && !faced) window.HeresyChoices.within(el);   // HERESY 1509: its choices in sight, no dropdowns in a node's window
    var until = m.box.querySelector(".nd-until");    // HERESY 1508: the chain's nodes run up to themselves from here too
    until.hidden = !chainNode(id);                   // HERESY 1553: a pipeline's node too
    until.disabled = !state.take || chainBusy();
    ndMuted(m.box, id);                               // HERESY 1954
    var hasOut = STEPS.some(function (st) { return st.id === pid; });   // HERESY 1964: a step's window has its output; the take, the import, the tree none
    m.box.querySelector(".nd-tabs").hidden = !hasOut || faced;   // 1969: a face's window has its output alone
    var keep = CV.ndTab || "set";                    // 1964: a node with nothing made opens on its settings; the tab chosen stays for the next
    ndTab(faced || (hasOut && keep === "out" && ndOutIds(id).length) ? "out" : "set");
    CV.ndTab = keep;
    m.back.hidden = false; m.box.hidden = false;
    document.body.dataset.node = id;
    ndPlace(m.box);                                   // HERESY 1573
    cvPaint();
    window.dispatchEvent(new Event("resize"));            // a picture shown measures its new width
    return true;
  }
  function pickTake() {                             // HERESY 1581: the Takes column unfolded (when folded), its search in hand
    var lib = $("library"), unfold = $("libUnfold");
    if (lib && unfold && getComputedStyle(unfold).display !== "none") unfold.click();
    setTimeout(function () { if ($("libSearch")) $("libSearch").focus(); }, 60);
  }
  function cvClose(quiet) {
    if (!CV.open) return;
    if (CV.swap) {                                    // HERESY 1516: the clone's settings kept, the step's own back in its panel
      var cl = cloneOf(CV.swap.id), keep = CV.swap.keep;
      if (cl && CV.el) { cl.fields = fieldsOf(CV.el); clStore(); }
      CV.swap = null;
      fieldsSet(keep);
    }
    if (window.HeresyChoices) window.HeresyChoices.close();   // HERESY 1509: a list opened from it goes with it
    if (CV.hold && CV.hold.parentNode) { CV.hold.parentNode.insertBefore(CV.el, CV.hold); CV.hold.remove(); }
    CV.open = ""; CV.el = null; CV.hold = null; CV.faceOnly = false;
    var mo = cvModal(), oo = mo.box.querySelector(".nd-out");   // HERESY 1964: its players gone with it
    if (oo) { oo.innerHTML = ""; oo.dataset.ids = ""; }
    if (!quiet) {
      var m = cvModal();
      m.back.hidden = true; m.box.hidden = true;
      delete document.body.dataset.node;
      cvPaint();
      window.dispatchEvent(new Event("resize"));
    }
  }
  function cvStep(d) {
    var order = cvOrder(), i = order.indexOf(CV.open);
    if (i < 0) return;
    cvOpen(order[(i + d + order.length) % order.length]);
  }
  function cvInit() {
    cvRecall();
    opensInit();                                      // HERESY 1523
    nodesInit();                                      // HERESY 1969
    var head = document.querySelector("#view-post > .post-head"), daw = $("postDaw");
    if (head && !$("postView")) {
      var b = document.createElement("button");
      b.type = "button"; b.className = "btn ghost small post-view"; b.id = "postView";
      if (daw) head.insertBefore(b, daw); else head.appendChild(b);
      b.addEventListener("click", function () { cvSet(!CV.on); });
      b.hidden = true;                                // HERESY 1581: no List / Canvas button: one room, the canvas
      var ui = function (n) { return window.HeresyIcons && window.HeresyIcons.ui ? window.HeresyIcons.ui(n) : ""; };   // HERESY 1573: the profiles and Arrange as icons in the head
      var tools = document.createElement("span"); tools.className = "pcv-head"; tools.id = "pcvHead"; tools.hidden = true;
      tools.innerHTML = '<button type="button" class="btn ghost small icon-act" id="pcvProfBtn" aria-label="Profiles" data-tip="Profiles: the Refiner\'s setups by name (what the steps are set to and where the nodes stand, never a take\'s sources): set one, keep the setup under a name">' + ui("sliders-horizontal") + "</button>" +
        '<button type="button" class="btn ghost small icon-act" id="pcvArrBtn" aria-label="Arrange" data-tip="Lay the nodes out anew. A node is dragged where you want it, on the grid; a click opens it">' + ui("layout-grid") + "</button>";
      head.insertBefore(tools, b);
      tools.addEventListener("click", function (e) {
        if (e.target.closest("#pcvArrBtn")) { if (CV.arrange) CV.arrange(); return; }
        var pb = e.target.closest("#pcvProfBtn");
        if (!pb || !window.HeresyMenu) return;
        var r = pb.getBoundingClientRect(), names = PF.list.map(function (x) { return x.name; }), sub = function (fn) { return names.map(function (n) { return { label: n, raw: true, action: function () { fn(n); } }; }); };
        var items = names.map(function (n) { return { label: n, raw: true, action: function () { pfSet(n); } }; });
        if (!PF.loaded && PF.failed) items.push({ label: tr("The profiles did not load: {0}").replace("{0}", failWord(PF.failed)), raw: true, muted: true }, { label: "Ask again", action: pfLoad });   // HERESY 2200
        else if (!PF.loaded) items.push({ label: "Loading the profiles\u2026", muted: true });   // HERESY 2200
        if (items.length) items.push({ sep: true });
        items.push({ label: "Save as\u2026", icon: "\u2913", action: pfSaveAs });
        if (names.length) items.push({ label: "Keep the setup as it is now under", icon: "\u21bb", items: sub(pfSave) }, { label: "Delete", icon: "\u2715", items: sub(pfDelete) });
        window.HeresyMenu.open(r.left, r.bottom + 4, items);
      });
    }
    var box = cvBox();
    box.addEventListener("pointerdown", function (e) {
      if (e.target.closest("[data-pcv-stop]")) { e.stopPropagation(); return; }   // HERESY 1962: Stop is pressed, the node not dragged
      if (e.target.closest(".pcv-face")) return;       // HERESY 1969: a face's field in hand, the node stays
      if (e.target.closest("[data-pcv-fold]")) { e.stopPropagation(); return; }   // HERESY 1971: the chevron is pressed, the node not dragged
      var port = e.target.closest(".pcv-port.is-out");   // HERESY 1510: a wire drawn from here
      if (port && e.button === 0) {
        e.preventDefault(); e.stopPropagation();
        var r = cvWorldRect(), pr = port.getBoundingClientRect(), z = CV.z || 1;   // HERESY 1951: in the world's places
        CV.link = { from: port.dataset.port, x: (pr.left + pr.width / 2 - r.left) / z, y: (pr.top + pr.height / 2 - r.top) / z };
        box.classList.add("is-linking");               // HERESY 1580: the roads drawn, the nodes that can take it lit, the others faded
        CV.link.t = port.dataset.type || "file";         // HERESY 1582: only an input of its class takes it
        Array.prototype.forEach.call(box.querySelectorAll(".pcv-node"), function (n) {
          var id = n.dataset.node, ok = id !== CV.link.from && !!(stepFor(id) || srcSelect(id)) &&
                   Array.prototype.some.call(n.querySelectorAll(".pcv-port.is-in"), function (p) { return takes(p.dataset.in, CV.link.t); });
          n.classList.toggle("can-take", ok); n.classList.toggle("cannot-take", !ok && id !== CV.link.from);
        });
        try { port.setPointerCapture(e.pointerId); } catch (x) { /* gone */ }
        return;
      }
      var nd = e.target.closest(".pcv-node");
      if (!nd && e.button === 0 && (e.ctrlKey || e.metaKey) && !e.target.closest(".pcv-legend, .pcv-zoom")) {   // HERESY 1951: Ctrl+drag a frame, as ComfyUI's
        var wr = cvWorldRect(), z0 = CV.z || 1, mq = document.createElement("div");
        mq.className = "pcv-marquee";
        box.querySelector(".pcv-world").appendChild(mq);
        CV.marq = { x0: (e.clientX - wr.left) / z0, y0: (e.clientY - wr.top) / z0, add: e.shiftKey, el: mq };
        try { box.setPointerCapture(e.pointerId); } catch (x) { /* gone */ }
        return;
      }
      if (!nd && (e.button === 0 || e.button === 1) && !e.target.closest(".pcv-legend, .pcv-zoom, .pcv-hit, .pcv-leg-open")) {   // HERESY 1951: the empty ground moves the world
        if (e.button === 1) e.preventDefault();
        CV.pan = { x0: e.clientX, y0: e.clientY, px: CV.px, py: CV.py, moved: false };
        try { box.setPointerCapture(e.pointerId); } catch (x) { /* gone */ }
        return;
      }
      if (!nd || e.button !== 0) return;
      if (e.ctrlKey || e.metaKey) {                      // HERESY 1951: Ctrl+click puts a node into the selection or takes it out
        var sid = nd.dataset.node;
        if (CV.sel[sid]) delete CV.sel[sid]; else CV.sel[sid] = 1;
        selPaint();
        return;
      }
      if (!CV.sel[nd.dataset.node]) selClear();         // a node not selected moves alone
      var group = Object.keys(CV.sel).length > 1 ? Array.prototype.filter.call(box.querySelectorAll(".pcv-node"), function (n) { return CV.sel[n.dataset.node]; })
        .map(function (n) { return { el: n, id: n.dataset.node, left: n.offsetLeft, top: n.offsetTop }; }) : null;   // HERESY 1951: the selected move together
      CV.drag = { el: nd, id: nd.dataset.node, x0: e.clientX, y0: e.clientY, left: nd.offsetLeft, top: nd.offsetTop, moved: false, group: group };
      try { nd.setPointerCapture(e.pointerId); } catch (x) { /* gone */ }
    });
    box.addEventListener("pointermove", function (e) {
      if (CV.link) {                                     // HERESY 1510: the wire follows the pointer
        var r = cvWorldRect(), x = (e.clientX - r.left) / (CV.z || 1), y = (e.clientY - r.top) / (CV.z || 1), svg = box.querySelector(".pcv-wires"), t = svg.querySelector(".pcv-temp");
        if (!t) { t = document.createElementNS("http://www.w3.org/2000/svg", "path"); t.setAttribute("class", "pcv-wire pcv-temp"); svg.appendChild(t); }
        var k = Math.max(40, Math.abs(x - CV.link.x) / 2);
        t.setAttribute("d", "M" + CV.link.x + "," + CV.link.y + " C" + (CV.link.x + k) + "," + CV.link.y + " " + (x - k) + "," + y + " " + x + "," + y);
        return;
      }
      if (CV.marq) {                                     // HERESY 1951: the frame follows the pointer
        var q = CV.marq, qr = cvWorldRect(), qz = CV.z || 1, qx = (e.clientX - qr.left) / qz, qy = (e.clientY - qr.top) / qz;
        q.x1 = qx; q.y1 = qy;
        q.el.style.left = Math.min(q.x0, qx) + "px"; q.el.style.top = Math.min(q.y0, qy) + "px";
        q.el.style.width = Math.abs(qx - q.x0) + "px"; q.el.style.height = Math.abs(qy - q.y0) + "px";
        return;
      }
      if (CV.pan) {                                      // HERESY 1951
        var pm = CV.pan, mx = e.clientX - pm.x0, my = e.clientY - pm.y0;
        if (!pm.moved && Math.abs(mx) + Math.abs(my) < 4) return;
        pm.moved = true; box.classList.add("is-panning");
        CV.px = pm.px + mx; CV.py = pm.py + my; zApply();
        return;
      }
      var d = CV.drag;
      if (!d) return;
      var z = CV.z || 1, dx = (e.clientX - d.x0) / z, dy = (e.clientY - d.y0) / z;   // HERESY 1951: the pointer's move in the world's pixels
      if (!d.moved && (Math.abs(dx) + Math.abs(dy)) * z < 5) return;
      d.moved = true;
      d.el.classList.add("is-dragged");
      (d.group || [d]).forEach(function (g) {          // 1951: the selected with it
        g.el.style.left = snap(Math.max(0, Math.min((CV.worldW || box.clientWidth) - g.el.offsetWidth, g.left + dx))) + "px";   // 1569: on the grid
        g.el.style.top = snap(Math.max(0, Math.min((CV.worldH || box.clientHeight) - g.el.offsetHeight, g.top + dy))) + "px";
      });
      cvWires();
    });
    function linkDrop(e) {                               // HERESY 1510: dropped on a node, it takes this one's newest as its source
      var l = CV.link;
      CV.link = null;
      box.classList.remove("is-linking");               // HERESY 1580
      Array.prototype.forEach.call(box.querySelectorAll(".can-take, .cannot-take"), function (n) { n.classList.remove("can-take", "cannot-take"); });
      var t = box.querySelector(".pcv-temp");
      if (t) t.remove();
      CV.quietUntil = Date.now() + 300;
      var at = e && document.elementFromPoint(e.clientX, e.clientY), nd = at && at.closest && at.closest(".pcv-node");
      if (l && nd && nd.dataset.node !== l.from && !nd.classList.contains("cannot-take") &&
          !Array.prototype.some.call(nd.querySelectorAll(".pcv-port.is-in"), function (p) { return takes(p.dataset.in, l.t || "file"); })) {
        pfSay(tr("{0} takes no {1}").replace("{0}", nodeWord(nd.dataset.node)).replace("{1}", tr(SLOT_WORD[l.t || "file"])), true);   // HERESY 1582
        return;
      }
      if (l && nd && nd.dataset.node !== l.from && !nd.classList.contains("cannot-take")) {
        var to = nd.dataset.node;
        if (stepFor(to) && wayHeld()) return;          // HERESY 2127: a pipeline still coming: the wire neither on the way nor a Source, as the toast says
        var onWay = ownLink(l.from, to);               // HERESY 1570
        if (to === "dawPanel") dawTake(l.from, onWay);           // HERESY 1580: the DAW's lanes, not a Source
        else cvLink(l.from, to, onWay);
      }
    }
    box.addEventListener("pointerup", function (e) { if (CV.link) linkDrop(e); }, true);
    box.addEventListener("pointercancel", function () { if (CV.link) linkDrop(null); }, true);
    function drop() {
      if (CV.marq) {                                     // HERESY 1951: the nodes the frame touches selected (Shift: added to those already)
        var q = CV.marq; CV.marq = null; q.el.remove();
        if (q.x1 == null) return;
        var x0 = Math.min(q.x0, q.x1), x1 = Math.max(q.x0, q.x1), y0 = Math.min(q.y0, q.y1), y1 = Math.max(q.y0, q.y1);
        if (!q.add) CV.sel = {};
        Array.prototype.forEach.call(box.querySelectorAll(".pcv-node"), function (n) {
          if (n.offsetLeft < x1 && n.offsetLeft + n.offsetWidth > x0 && n.offsetTop < y1 && n.offsetTop + n.offsetHeight > y0) CV.sel[n.dataset.node] = 1;
        });
        CV.quietUntil = Date.now() + 300;
        selPaint();
        return;
      }
      if (CV.pan) {                                      // HERESY 1951: the world left where it was moved to; a click on the ground clears the selection
        var pm = CV.pan; CV.pan = null; box.classList.remove("is-panning");
        if (pm.moved) { CV.quietUntil = Date.now() + 300; zStore(); } else selClear();
        return;
      }
      var d = CV.drag;
      CV.drag = null;
      if (!d || !d.moved) return;
      d.el.classList.remove("is-dragged");
      pfDirty();                                      // HERESY 1957: where the nodes stand changed
      (d.group || [d]).forEach(function (g) {          // 1951: each of the selected kept where it was put
        CV.pos[g.id] = [g.el.offsetLeft / Math.max(1, (CV.worldW || box.clientWidth) - NODE_W), g.el.offsetTop / Math.max(1, (CV.worldH || box.clientHeight) - NODE_H)];
      });
      CV.quietUntil = Date.now() + 300;                  // the click that ends a drag opens nothing (by time: the node it fell on is drawn anew)
      cvStore();
      box.querySelector(".pcv-nodes").dataset.html = "";
      cvPaint();
    }
    box.addEventListener("pointerup", drop);
    box.addEventListener("pointercancel", drop);
    function arrange() { CV.pos = {}; pfDirty(); cvStore(); try { localStorage.removeItem(LEG_AT); } catch (e) { /* private mode */ } box.querySelector(".pcv-nodes").dataset.html = ""; cvPaint(); }   // 1956: the legend too
    CV.arrange = arrange;                             // HERESY 1517: its button is in the row above the canvas
    // HERESY 1508: a node's right-click, as ComfyUI's: open it, run the chain up to it, bypass it in the chain, lay the canvas out anew
    box.addEventListener("contextmenu", function (e) {
      var nd = e.target.closest(".pcv-node");
      if (!nd || !window.HeresyMenu || e.target.closest(".pcv-face")) return;   // 1969: a face's field keeps its own menu
      e.preventDefault();
      // HERESY 2197: while the pipeline in hand is still coming the menu offers nothing of the classic chain's in its stead: no Run up to here
      // nor Bypass (chainNode would read the classic chain), Test the way greyed saying it loads, no Off the way
      var wait = wayPending(), id = nd.dataset.node, c = wait ? null : chainNode(id), items = [{ label: "Open", icon: "\u2197", action: function () { cvOpen(id); } },
        { label: "Rename", icon: "\u270e", action: function () { cvRename(id); }, hint: "A name of your own for this node, up to 48 characters; its own name stays in its tip" }];   // HERESY 2012
      if (c) items.push({ label: "Run up to here", icon: "\u25b6", disabled: !state.take || chainBusy(), action: function () { runUntil(id); },
                          hint: "The way up to this node and no further: a step bypassed on it is skipped, this one runs" });
      if (c && c.box) items.push({ label: bypassed(id) ? "Back onto the way" : "Bypass on the way", icon: "\u2933", action: function () { toggleBypass(id); },
                                   hint: "Run the way passes this node by: its step skipped, or taken back" });
      if (clonable(id) || cloneOf(id)) items.push({ label: "Clone", icon: "\u2750", action: function () { cvClone(id); },   // HERESY 1516
                                                    hint: "A second node of this step with its own settings, beside it: its window holds them, and a run from there runs with them" });
      if (cloneOf(id)) items.push({ label: "Delete the clone", icon: "\u2715", danger: true, action: function () { cvUnclone(id); } });
      if (mutable(id)) items.push({ label: CV.muted[id] ? "Unmute" : "Mute", icon: "\u2298", action: function () { muteToggle(Object.keys(CV.sel).length && CV.sel[id] ? Object.keys(CV.sel) : [id]); },   // HERESY 1954
                                    hint: "Ctrl+M: it does not run, nor what follows it on the way; Ctrl+B bypasses" });
      if (stepFor(id) || id === "take") {               // HERESY 1570, 1571
        items.push({ sep: true }, { label: "Test the way up to here", icon: "\u2713", action: function () { wayTest(id === "take" ? "" : id); }, muted: wait,
                     hint: wait ? waitWord() : "The way drawn as it flows up to this node, each step checked against what comes to it: a set of stems, the stem it mends, the gateway. Nothing runs" });
        if (id !== "take") items.push({ label: CV.target === id ? "No target" : "Make it the target", icon: "\u25ce", action: function () { targetSet(id); },
                     hint: "Run the way runs up to the target, and a test goes to it" });
        if (id !== "take" && !wait && lastAt(wayNow(), id) >= 0) items.push({ label: "Off the way", icon: "\u2702", action: function () { ownOff(id); },
                     hint: "This step out of your way, the steps around it joined; Ctrl+Z gives it back" });
      }
      if (id === "take" && state.take && window.ruachSoundItems) { var sx = window.ruachSoundItems(state.take.name); if (sx.length) items.push({ sep: true }, { label: "Edit", icon: "\u2702", items: sx }); }   // HERESY 2692: Re-denoise and Re-decode here too
      if (faceKind(id)) items.push({ label: CV.fold[id] ? "Unfold" : "Fold", icon: CV.fold[id] ? "\u25b8" : "\u25be", action: function () { foldToggle(id); } });   // HERESY 1971
      items.push({ sep: true }, { label: "Arrange", icon: "\u2316", action: arrange });
      window.HeresyMenu.open(e.clientX, e.clientY, items);
    });
    box.addEventListener("click", function (e) {
      if (e.target.closest("#pcvArrange")) { arrange(); return; }
      if (e.target.closest("[data-pcv-stop]")) { e.stopPropagation(); if (!e.target.closest("[aria-disabled=true]")) chainStopAsk(); return; }   // HERESY 1962: the running node's Stop
      var fo = e.target.closest("[data-pcv-fold]");    // HERESY 1971: folded away or back
      if (fo) { e.stopPropagation(); foldToggle(fo.dataset.pcvFold); return; }
      var cut = e.target.closest(".pcv-hit");          // HERESY 1570
      if (cut) { var kk = cut.getAttribute("data-cut").split(">"); ownCut(kk[0], kk[1]); return; }
      var nd = e.target.closest(".pcv-node");
      if (!nd || e.target.closest(".pcv-face")) return;   // 1969: a click on a face's field opens nothing
      if (Date.now() < CV.quietUntil || e.ctrlKey || e.metaKey) return;   // 1951: Ctrl+click selects, it opens nothing
      cvOpen(nd.dataset.node);
    });
    document.addEventListener("keydown", function (e) {   // HERESY 1570: Ctrl+Z on the canvas, no window open, no field in hand
      if (!CV.open && CV.on && (e.ctrlKey || e.metaKey) && !e.shiftKey && (e.key === "z" || e.key === "Z") && document.body.dataset.tab === "post" &&
          !/^(INPUT|TEXTAREA|SELECT)$/.test((document.activeElement || {}).tagName || "") && !document.querySelector(".hd-back, .hm-menu") && ownUndo()) { e.preventDefault(); return; }
    });
    // HERESY 1581: 1…9 and 0 open the node of that number in the flow; 1598: two digits within half a second open one past ten (1 then 2:
    // the twelfth). A digit that begins no number past ten opens its node at once, one that does waits half a second for the second
    var DIG = { first: "", timer: 0 };
    function numNode(n) { return Object.keys(CV.num || {}).filter(function (k) { return CV.num[k] === n; })[0] || ""; }
    function digOpen(n) { var id = numNode(n); if (id && CV.open !== id) cvOpen(id); }
    document.addEventListener("keydown", function (e) {
      if (!CV.on || document.body.dataset.tab !== "post" || e.ctrlKey || e.metaKey || e.altKey || !/^[0-9]$/.test(e.key)) return;
      if (/^(INPUT|TEXTAREA|SELECT)$/.test((document.activeElement || {}).tagName || "") || (document.activeElement || {}).isContentEditable) return;
      if (document.querySelector(".hd-back, .cmp-back, .ds-back, .hc-pop, .hm-menu, .roll-back") || document.fullscreenElement || document.body.classList.contains("daw-full")) return;
      if (CV.open === "dawPanel") return;           // HERESY 1968: the DAW's own keys there (0 fits its view)
      clearTimeout(DIG.timer);
      if (DIG.first) { var two = +(DIG.first + e.key); DIG.first = ""; e.preventDefault(); e.stopPropagation(); digOpen(two); return; }
      var d = +e.key, one = d === 0 ? 10 : d, more = d > 0 && Object.keys(CV.num || {}).some(function (k) { return CV.num[k] >= d * 10 && CV.num[k] < d * 10 + 10; });
      if (!more && (!numNode(one) || CV.open === numNode(one))) return;
      e.preventDefault(); e.stopPropagation();
      if (!more) { digOpen(one); return; }
      DIG.first = e.key;
      DIG.timer = setTimeout(function () { DIG.first = ""; digOpen(one); }, 500);
    }, true);
    // HERESY 1957: Ctrl+S keeps the way (Shift: under a new name), not the browser's page; 3573 (A-14): asked by app.js, whose Ctrl+S listens on the window and
    // never let the key come to the listener that stood here: it said «Saved», and the way was not
    saveKeyOf = function (as) {
      if (!CV.on || document.body.dataset.tab !== "post") return false;
      if (document.querySelector(".hd-back")) return true;
      if (as) pfSaveAs(); else pfKeepAsk();
      return true;
    };
    document.addEventListener("change", function (e) {   // HERESY 1957: a step's setting changed by hand (its sources and cut points are the take's own)
      var t = e.target;
      if (!e.isTrusted || !t || !t.closest || !t.closest("#view-post, #ndBox") || t.closest("#postChain") || (t.id && PF_SKIP.test(t.id))) return;
      if (t.id || (t.dataset && t.dataset.plKey)) pfDirty();
    }, true);
    pfMark(PF.dirty);
    document.addEventListener("keydown", function (e) {   // HERESY 1954: Ctrl+M mutes, Ctrl+B bypasses, as ComfyUI's
      if (!CV.on || document.body.dataset.tab !== "post" || !(e.ctrlKey || e.metaKey) || e.shiftKey || e.altKey) return;
      var k = (e.key || "").toLowerCase();
      if (k !== "m" && k !== "b") return;
      if (/^(INPUT|TEXTAREA|SELECT)$/.test((document.activeElement || {}).tagName || "") || (document.activeElement || {}).isContentEditable) return;
      if (document.querySelector(".hd-back, .hc-pop, .hm-menu") || (BK.el && !BK.el.hidden)) return;
      var ids = targets();
      if (!ids.length) return;
      e.preventDefault(); e.stopPropagation();
      if (k === "m") muteToggle(ids); else if (!CV.open) bypassMany(ids);
    }, true);
    box.addEventListener("pointerover", function (e) { var n = e.target.closest(".pcv-node"); CV.hover = n ? n.dataset.node : ""; });
    box.addEventListener("pointerleave", function () { CV.hover = ""; });
    RuachEsc.on(function () { return CV.on && !CV.open && Object.keys(CV.sel).length > 0 && document.body.dataset.tab === "post"; }, selClear, { id: "nodes picked" });   // HERESY 1951
    document.addEventListener("keydown", function (e) {
      if (!CV.open) return;
      if (document.querySelector(".hd-back, .cmp-back, .ds-back, .hc-pop, .hm-menu") || document.fullscreenElement || document.body.classList.contains("daw-full")) return;   // theirs first (1509: a list, a menu)
      if (e.altKey && (e.key === "ArrowLeft" || e.key === "ArrowRight")) { e.preventDefault(); e.stopPropagation(); cvStep(e.key === "ArrowRight" ? 1 : -1); }
    }, true);
    window.addEventListener("heresy-derived", function () { cvPaint(); });
    // another room puts the lifted node back, as the Creator's frames are (a run started there, a tab, a key)
    if (window.MutationObserver) new MutationObserver(function () { if (CV.open && document.body.dataset.tab !== "post") cvClose(); }).observe(document.body, { attributes: true, attributeFilter: ["data-tab"] });
    window.addEventListener("heresy-step", function () { cvPaint(); });
    window.addEventListener("resize", function () { if (!CV.drag) { var h = box.querySelector(".pcv-nodes"); if (h) h.dataset.html = ""; cvPaint(); } });
    // HERESY 1951: the wheel moves the world (Shift: sideways), Ctrl+wheel (a touchpad's pinch too) scales it about the pointer instead of the
    // browser's page; ⤢ the whole of it in sight, the percent back to 100 %
    box.addEventListener("wheel", function (e) {
      e.preventDefault();
      var k = e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? box.clientHeight : 1;
      if (e.ctrlKey || e.metaKey) {
        var r = box.getBoundingClientRect();
        zTo(CV.z * Math.exp(-e.deltaY * k * 0.0015), e.clientX - r.left - box.clientLeft, e.clientY - r.top - box.clientTop);
        return;
      }
      var side = e.shiftKey && !e.deltaX;
      CV.px -= (side ? e.deltaY : e.deltaX) * k; CV.py -= (side ? 0 : e.deltaY) * k;
      zApply(); zStore();
    }, { passive: false });
    box.querySelector(".pcv-zoom").addEventListener("click", function (e) {
      e.stopPropagation();
      if (e.target.closest("#pcvZoomFit")) zFit();
      else if (e.target.closest("#pcvZoom100")) { CV.z = 1; CV.px = 0; CV.py = 0; zApply(); zStore(); }
    });
    zRecall();
    if (CV.on) wayInit();                             // HERESY 1598
    cvSet(CV.on);
  }

  // ---- HERESY 1460 (Viktor 15.10.2026: «написать всё как единый плагин, который мы не выложим в паблик, но он будет висеть у меня
  // в пайплайне»): the steps of the plugins in the Studio's user/plugins/ (the lab's GET /plugins), after the Studio's own. Each
  // panel is drawn from what its plugin says: a source (the take or a file of its tree) and its fields; Run asks the lab
  // (POST /plugin/run), the branch lands in the tree like any other. Without a plugin nothing here shows.
  var plug = { steps: {}, timer: 0, failed: "", tries: 0 };
  // HERESY 2339 (the neutral-value pass, the audit of 06.11.2026 §7 item 16): a refusal of the lab (the door's 502 while it restarts, a 500, no answer)
  // read as «no plugins», and the steps the plugins bring, the Studio's own among them (the stems mended, the voice's upscale…), were left off the list
  // and the canvas without a word until F5. Now a 404 (an older lab) is none; any other refusal is said under the steps and asked again every 10 s
  // for two minutes, then said once more with F5 as the way
  // HERESY 3242 (DAW Ф4 · 06 and Ф3 · 04 on the Refiner's canvas, 2.2.0 dark): asked with next=1 while Engine → Defaults → «DAW: next features» is
  // on, as the DAW's Chain card asks (3176), so «Plugin (VST3, LV2)» is a node too; the switch moved with the page open, asked
  // again, and a step the new answer no longer lists (the next release's, the switch off) leaves the list and the canvas, no reload
  function plugNext() { return !!(window.ruachDawNext && window.ruachDawNext()); }
  function plugNextMoved() { if (plug.asked !== undefined && plug.asked !== plugNext()) loadPlugins(); }
  function plugDrop(id) {
    var s = plug.steps[id], el = $(id), at = STEPS.indexOf(s);
    if (FACE[id]) faceOff(id);
    if (CV.open === id) cvClose(true);
    if (el) el.remove();
    if (at >= 0) STEPS.splice(at, 1);
    delete plug.steps[id];
  }
  function loadPlugins() {
    if (!window.fetch) return;
    clearTimeout(plug.timer);
    var nx = plug.asked = plugNext(), ask = plug.ask = (plug.ask || 0) + 1;   // HERESY 3242
    fetch("/lab/plugins" + (nx ? "?next=1" : ""), { priority: "low" }).then(function (r) {
      if (r.status === 404) return { plugins: [] };
      return r.json().then(function (b) { if (!r.ok) throw new Error((b && b.error) || "HTTP " + r.status); return b; }, function () { throw new Error("HTTP " + r.status); });
    }).then(function (d) {
      if (ask !== plug.ask) return;                  // HERESY 3242: a later ask (the switch moved meanwhile) answers instead
      var was = plug.failed, wasNext = plug.next;
      plug.failed = ""; plug.tries = 0; plug.next = nx;
      if (was) paintBar();                           // HERESY 2339: the word under the steps goes with the failure
      var added = 0, after = $("debuzzPanel") || $("upscalePanel"), listed = {};
      (d.plugins || []).filter(function (pl) { return !window.HeresyPro || window.HeresyPro.keep(pl); }).forEach(function (pl) {   // HERESY 1599
        (pl.steps || []).filter(function (st) { return st.canvas !== false; }).forEach(function (st) {   // HERESY 2006: a step another room runs is no node
          var id = "pl-" + pl.id + "-" + st.id + "Panel";
          listed[id] = 1;
          if ($(id)) return;
          var s = { id: id, step: "plugin:" + pl.id + ":" + st.id, label: st.label, say: st.say || pl.name, plugin: pl.id, pstep: st.id, spec: st, name: pl.name,
                    group: st.group || "finish", builtin: !!pl.builtin };   // HERESY 1553: the Studio's own, its words translated
          var ai = st.after ? STEPS.map(function (x) { return x.id; }).indexOf(st.after) : -1;
          if (ai >= 0) {                                 // HERESY 1553: where it belongs, after the step it follows
            while (STEPS[ai + 1] && STEPS[ai + 1].afterOf === st.after) ai++;
            s.afterOf = st.after;
            STEPS.splice(ai + 1, 0, s);
          } else {
            var at = STEPS.map(function (x) { return x.group; }).indexOf("setup");   // HERESY 1512: a plugin's steps before the Setup's
            if (at < 0) STEPS.push(s); else STEPS.splice(at, 0, s);
          }
          plug.steps[id] = s;
          var panel = pluginPanel(s);
          var box = document.querySelector("#view-post > .dv-tree-box"), ref = s.afterOf && (FACE[s.afterOf] ? FACE[s.afterOf].hold : $(s.afterOf));   // HERESY 1461: before what is made, as the Studio's own (1969: a step on a face: after its place in the list)
          if (ref && ref.parentNode) ref.parentNode.insertBefore(panel, ref.nextSibling);   // HERESY 1553
          else if (box) box.parentNode.insertBefore(panel, box); else if (after && after.parentNode) after.parentNode.appendChild(panel);
          panel.classList.add("is-step");
          if (st.realm) { panel.hidden = true; STEPS.splice(STEPS.indexOf(s), 1); }   // HERESY 2312: a step of one realm joins once the take is known to be of it
          added++;
        });
      });
      var gone = wasNext && !nx ? Object.keys(plug.steps).filter(function (id) { return !listed[id]; }) : [];   // HERESY 3242: the switch off, the next release's steps out
      gone.forEach(plugDrop);
      if (!added && !gone.length) return;
      paintBar();
      pipePaint();                                   // HERESY 1553: a pipeline's chips name the steps now here
      var want = recall();
      select(STEPS.some(function (s) { return s.id === want; }) ? want : state.current);
      paintPluginSources();
      plugRealm(state.take && state.take.name);       // HERESY 2312: the take in hand already: its realm's own steps
    }, function (e) {                                 // HERESY 2339: said and asked again, never taken for no plugins
      if (ask !== plug.ask) return;                  // HERESY 3242
      plug.failed = failOf(e);
      if (plug.tries++ < 12) plug.timer = setTimeout(loadPlugins, 10000);
      else if (chain.hooks && chain.hooks.toast) chain.hooks.toast(plugWord(), "bad");
      paintBar();
    }).catch(function () { /* a paint that failed is no list that failed */ });
  }
  function plugWord() {                               // HERESY 2339: what the steps' list lacks while the lab does not say its plugins
    return (plug.tries > 12 ? tr("The plugins' steps did not load: {0}; F5 asks again") : tr("The plugins' steps are not here yet: {0}; the Studio asks the lab again"))
      .replace("{0}", failWord(plug.failed));
  }
  function field(s, p) {
    var key = ' data-pl-key="' + esc(p.key) + '"', tip = p.tip ? ' data-tip="' + esc(p.tip) + '"' : "", no = s.builtin ? "" : ' translate="no"';   // HERESY 1553
    if (p.type === "check") {
      return '<label class="field pl-check"' + tip + '><input type="checkbox"' + key + (p.default ? " checked" : "") + ' /> <span' + no + ">" + esc(p.label) + "</span></label>";
    }
    if (p.type === "file") {                            // HERESY 1557: a file of this take's tree or another take, filled with the tree
      var blank = p.blank || "choose a file";        // HERESY 1991: what the empty choice means, when the step says
      return '<label class="field"' + tip + '><span class="label"' + no + ">" + esc(p.label) + '</span><select class="pl-file"' + key + ' data-blank="' + esc(blank) + '"><option value="">' + esc(blank) + "</option></select></label>";
    }
    if (p.type === "text") return '<input type="hidden"' + key + ' value="' + esc(String(p.default || "")) + '" />';   // HERESY 1977: a step's own state, its panel keeps it
    var input = p.type === "select"
      ? "<select" + key + ">" + p.options.map(function (o) { return '<option value="' + esc(o[0]) + '"' + (o[0] === p.default ? " selected" : "") + no + ">" + esc(o[1]) + "</option>"; }).join("") + "</select>"
      : '<input type="number"' + key + ' min="' + p.min + '" max="' + p.max + '" step="' + p.step + '" value="' + p.default + '" />';
    return '<label class="field rm-num"' + tip + '><span class="label"' + no + ">" + esc(p.label) + "</span>" + input + "</label>";
  }
  function pluginPanel(s) {
    var d = document.createElement("details");
    d.className = "drawer pl-panel";
    d.id = s.id;
    var no = s.builtin ? "" : ' translate="no"';         // HERESY 1553: the Studio's own steps speak the page's language
    d.innerHTML = '<summary><span class="chev" aria-hidden="true"></span><span class="sum-head"' + no + '><span class="sum-name">' + esc(s.label) +
      '</span><span class="sum-say">' + esc(s.say) + "</span></span></summary>" +
      '<div class="drawer-body rm-body"><div class="rm-grid">' +
      (s.spec.input === "stems"                       // HERESY 1464: a step on a set of stems picks a set, not a file
        ? '<label class="field" data-tip="Which set of the take\'s stems the step works on"><span class="label">A set of stems</span><select class="pl-source pl-stems"></select></label>'   // HERESY 2003
        : '<label class="field" data-tip="What the step works on: the take or a file of its tree"><span class="label">Source</span><select class="pl-source" data-prefer="' + esc((s.spec.prefer || []).join(",")) +
          '"><option value="">the take</option></select></label>') +
      s.spec.params.map(function (p) { return field(s, p); }).join("") + "</div>" +
      '<div class="dv-actions"><button type="button" class="btn primary small pl-run"' + no + ">" + esc(s.label) + '</button><span class="row-hint mono pl-state"></span>' +
      (s.spec.gpu ? '<span class="row-hint mono pl-gpu" data-tip="Runs on a card of the lab\'s jobs, in their turn">GPU</span>' : "") + "</div>" +
      (s.spec.tip ? '<p class="row-hint"' + no + ">" + esc(s.spec.tip) + "</p>" : "") + "</div>";
    d.querySelector(".pl-run").addEventListener("click", function () { runPlugin(s, d); });
    d.querySelector(".pl-source").addEventListener("change", function () { this.dataset.touched = "1"; });   // HERESY 1465: his pick stays
    if (s.builtin && /^(pianoteq|organteq|airteq)$/.test(s.pstep) && window.HeresyPianoteq) window.HeresyPianoteq.mount(d, s.pstep);   // HERESY 1977, 2036: Modartt's own panel
    if (s.builtin && s.pstep === "nam" && window.HeresyNam) window.HeresyNam.mount(d, s);   // HERESY 2987: the Amp (NAM) step's captures, read anew at each opening
    if (s.builtin && s.pstep === "vst") plugPick(d, s);   // HERESY 3242: its plugin chosen from what the lab has here
    return d;
  }
  // HERESY 3242: «Plugin (VST3, LV2)» on the Refiner's canvas: the text field a step's panel keeps hidden (its plugin) a choice of what the lab
  // has here (GET /lab/vst/plugins with each one's audit), asked once the panel is
  // made (only with «DAW: next features» on, the only time the steps are listed); a plugin refused, not hosted here, or the lab failing said in
  // words, never as «none here»; a plugin's knobs stay its own defaults here (a lane's chain in the DAW sets them). No plugin chosen, no run
  function plugPick(d, s) {
    var key = "plugin", hid = d.querySelector('input[type="hidden"][data-pl-key="' + key + '"]');
    var spec = (s.spec.params || []).filter(function (p) { return p.key === key; })[0];
    if (!hid || !spec || !window.fetch) return;
    var lab = document.createElement("label");
    lab.className = "field pl-pick";
    if (spec.tip) lab.dataset.tip = spec.tip;
    lab.innerHTML = '<span class="label">' + esc(spec.label) + '</span><select data-pl-key="' + key + '"><option value="">' + esc(tr("Loading…")) + "</option></select>";
    hid.parentNode.replaceChild(lab, hid);
    var sel = lab.querySelector("select"), run = d.querySelector(".pl-run"), grid = d.querySelector(".rm-grid"), say = document.createElement("p");
    sel.dataset.plWait = "1";                       // the verifier's follow-up of 04.12: a setup, clone or profile set before the list comes is kept (fieldsSet), set when it comes
    say.className = "row-hint pl-pick-say";
    grid.parentNode.insertBefore(say, grid.nextSibling);
    var words = function (good, bad) {
      say.innerHTML = good.map(function (t) { return "<span>" + esc(t) + "</span>"; }).concat(bad.map(function (t) { return '<span class="is-bad" style="color:var(--bad,#c33)">' + esc(t) + "</span>"; })).join(" ");
    };
    var gate = function () { run.disabled = !sel.value; };
    sel.addEventListener("change", gate);
    gate();
    fetch("/lab/vst/plugins", { priority: "low" }).then(function (r) {
      return r.json().then(function (b) { if (!r.ok) throw new Error((b && b.error) || "HTTP " + r.status); return b; }, function () { throw new Error("HTTP " + r.status); });
    }).then(function (b) {
      var want = sel.dataset.want || "";
      delete sel.dataset.plWait; delete sel.dataset.want;
      var all = b.plugins || [], ok = all.filter(function (x) { return x.ok && x.hosted; });
      var no = all.filter(function (x) { return !x.ok; }), off = all.filter(function (x) { return x.ok && !x.hosted; });
      sel.innerHTML = '<option value="">' + esc(tr("choose a plugin")) + "</option>" + ok.map(function (x) {
        return '<option value="' + esc(x.id) + '" translate="no">' + esc(x.name + " · " + String(x.format || "").toUpperCase()) + "</option>"; }).join("");
      if (want && ok.some(function (x) { return x.id === want; })) sel.value = want;   // the setup's choice, set now its list came
      var good = [], bad = [];
      if (want && sel.value !== want) bad.push(tr("The setup's choice is not here: {0}").replace("{0}", want.replace(/^.*\//, "")));
      if (ok.length) good.push(tr("Its knobs stay the plugin's own here; a lane's chain in the DAW sets them"));
      if (!all.length) good.push(tr("No plugin here yet: put a VST3 or LV2 bundle into user/audio-plugins/ or the system's plugin folders"));
      if (no.length) bad.push(tr("Never loaded, its audit refused it: {0}").replace("{0}", no.map(function (x) { return x.name + " (" + (x.why || "") + ")"; }).join("; ")));
      if (off.length) good.push(tr("Not played here: {0}").replace("{0}", off.map(function (x) { return x.name + " (" + x.not_hosted + ")"; }).join("; ")));
      words(good, bad);
      gate();
      if (want && sel.value === want) { sel.dispatchEvent(new Event("input", { bubbles: true })); sel.dispatchEvent(new Event("change", { bubbles: true })); }
    }, function (e) {
      delete sel.dataset.plWait;                    // the setup's choice stays kept (fieldsOf), its list never came
      sel.innerHTML = '<option value="">\u2014</option>';
      words([], [tr("The plugins did not load: {0}").replace("{0}", (e && e.message) || String(e))]);
      gate();
    });
  }
  function paintPluginSources() {
    var D = window.HeresyDerived, files = D && D.files ? D.files() : [];
    var sets = [], seen = {};                        // HERESY 1464: the take's sets of stems, each once, by its folder
    files.forEach(function (f) {
      if (f.kind !== "stems") return;
      var dir = String(f.source).split("/").slice(0, 2).join("/"), m = /\(([^)]*)\)\s*$/.exec(f.label || "");
      if (seen[dir]) return;
      seen[dir] = true;
      sets.push({ dir: dir, label: (m ? m[1] : dir).replace(/^Stems, /, "") });
    });
    Array.prototype.forEach.call(document.querySelectorAll(".pl-panel .pl-stems"), function (sel) {
      var keep = sel.value, run = sel.closest(".pl-panel").querySelector(".pl-run");
      sel.innerHTML = sets.length ? sets.map(function (x) { return '<option value="' + esc(x.dir) + '" translate="no">' + esc(x.label) + "</option>"; }).join("")
        : '<option value="">' + esc(tr("Split the take into stems first")) + "</option>";
      sel.value = sets.some(function (x) { return x.dir === keep; }) ? keep : sets.length ? sets[sets.length - 1].dir : "";
      run.disabled = !sets.length;
    });
    paintPluginFiles(files.filter(function (f) { return f.kind !== "stems" || !/instrumental/i.test(f.label); }));   // HERESY 1557
    Array.prototype.forEach.call(document.querySelectorAll(".pl-panel .pl-source:not(.pl-stems)"), function (sel) {
      var keep = sel.value;
      sel.innerHTML = '<option value="">the take</option>' + files.filter(function (f) { return f.kind !== "stems" || !/instrumental/i.test(f.label); }).map(function (f) {
        return '<option value="' + esc(f.source) + '" translate="no">' + esc(f.label.replace(/^↳ /, "")) + "</option>";
      }).join("");
      sel.value = Array.prototype.some.call(sel.options, function (o) { return o.value === keep; }) ? keep : "";
      var want = (sel.dataset.prefer || "").split(",").filter(Boolean), hit = "";
      if (!sel.dataset.touched && want.length) {       // HERESY 1465: the step's own kind of source (a voice stem…), the last of it
        want.some(function (w) {
          files.forEach(function (f) { if (String(f.source).split("/").pop().replace(/\.[^.]+$/, "") === w) hit = f.source; });
          return !!hit;
        });
        if (hit) sel.value = hit;
      }
    });
  }
  function paintPluginFiles(files) {                // HERESY 1557: a step's file field: this take's tree, then the other takes
    var mine = state.take ? state.take.name : "", others = window.ruachTakes ? window.ruachTakes().filter(function (t) { return t.name !== mine; }) : [];
    Array.prototype.forEach.call(document.querySelectorAll(".pl-panel .pl-file"), function (sel) {
      var keep = sel.value;
      sel.innerHTML = '<option value="">' + esc(sel.dataset.blank || "choose a file") + "</option>" + files.map(function (f) {
        return '<option value="' + esc(f.source) + '" translate="no">' + esc(f.label.replace(/^↳ /, "")) + "</option>"; }).join("") +
        others.map(function (t) { return '<option value="take:' + esc(t.name) + '" translate="no">\u2197 ' + esc(t.title) + "</option>"; }).join("");
      sel.value = Array.prototype.some.call(sel.options, function (o) { return o.value === keep; }) ? keep : "";
    });
  }
  function pluginSay(d, text, bad) { var el = d.querySelector(".pl-state"); el.textContent = text || ""; el.classList.toggle("is-bad", !!bad); }
  function runPlugin(s, d) {
    if (!state.take) return;
    var bad = window.HeresyFields.wrong(d);          // HERESY 3573: a number out of its bounds said before the start
    if (bad) { pluginSay(d, bad, true); return; }
    var params = {};
    Array.prototype.forEach.call(d.querySelectorAll("[data-pl-key]"), function (el) {
      params[el.dataset.plKey] = el.type === "checkbox" ? el.checked : el.value;
    });
    var body = { name: state.take.name, source: d.querySelector(".pl-source").value, plugin: s.plugin, step: s.pstep, params: params };
    var run = d.querySelector(".pl-run"), name = state.take.name;
    run.disabled = true;
    pluginSay(d, tr("Started: {0}").replace("{0}", s.label));
    fetch("/lab/plugin/run", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) })
      .then(function (r) { return r.json().then(function (b) { if (!r.ok) throw new Error(b.error || r.status); return b; }); })
      .then(function (job) {
        if (window.HeresyDerived) window.HeresyDerived.refresh();
        watchPlugin(s, d, name, job.id);
      })
      .catch(function (e) { run.disabled = false; pluginSay(d, tr("It did not start: {0}").replace("{0}", e.message), true); });
  }
  function watchPlugin(s, d, name, id) {
    fetch("/lab/derived?name=" + encodeURIComponent(name), { priority: "low" }).then(function (r) { return r.json(); }).then(function (r) {
      var job = (r.running || []).filter(function (j) { return j.id === id; })[0], made = (r.derived || []).some(function (m) { return m.id === id; });
      if (job && job.status === "failed") { d.querySelector(".pl-run").disabled = false; var hand = window.HeresyJobs && window.HeresyJobs.byHand(job.error); pluginSay(d, hand ? tr("Stopped") : job.error || tr("failed"), !hand); return; }   // 3573
      if (made || !job) {
        d.querySelector(".pl-run").disabled = false;
        pluginSay(d, made ? tr("Done: it is in the tree") : window.HeresyJobs.stoppedIn(r, id) ? tr("Stopped") : "");
        if (window.HeresyDerived) window.HeresyDerived.refresh();
        if (made && window.RuachChime) window.RuachChime.ring(true);
        return;
      }
      var el = Math.round(Date.now() / 1000 - (job.started || Date.now() / 1000));
      pluginSay(d, tr("Running… {0}").replace("{0}", el >= 60 ? Math.floor(el / 60) + ":" + ("0" + (el % 60)).slice(-2) : el + " s"));
      setTimeout(function () { watchPlugin(s, d, name, id); }, 2000);
    }).catch(function () { setTimeout(function () { watchPlugin(s, d, name, id); }, 4000); });
  }
  function tr(s) { return window.RuachI18n && window.RuachI18n.t ? window.RuachI18n.t(s) : s; }   // (1562: the batch's words too)

  // ---- HERESY 1512 (Viktor 16.10.2026: «Предлагаю отдельной вкладкой в Огранщике создать детект и настройку аудио интерфейсов как физических,
  // так и виртуальных»): the machine's audio interfaces as the lab sees them (GET /lab/audio/devices), the analog gateway's output, input and
  // rate kept (POST /lab/audio/gateway, user/audio.json, where a plugin's analog step reads them), an input's floor (POST /lab/audio/probe)
  var au = { data: null, loading: false };
  var RATES = [44100, 48000, 88200, 96000, 176400, 192000];
  function auPanel() {
    if ($("audioPanel")) return;
    var d = document.createElement("details");
    d.className = "drawer au-panel";
    d.id = "audioPanel";
    d.innerHTML = '<summary><span class="chev" aria-hidden="true"></span><span class="sum-head"><span class="sum-name">Audio I/O</span>' +
      '<span class="sum-say">The machine\'s audio interfaces, physical and virtual, and the analog gateway\'s choice of them</span></span></summary>' +
      '<div class="drawer-body au-body"><div class="au-head"><button type="button" class="btn ghost small" id="auLook" data-tip="Read the machine\'s audio interfaces again (one plugged in since)">Look again</button><span class="row-hint" id="auSaid"></span></div>' +
      '<div class="au-cols"><section class="au-col"><div class="peek-cap">Physical</div><div id="auPhysical" class="au-list"></div></section>' +
      '<section class="au-col"><div class="peek-cap">Virtual</div><div id="auVirtual" class="au-list"></div></section></div>' +
      '<div class="au-gate"><div class="peek-cap">The analog gateway</div><div class="rm-grid">' +
      '<label class="field" data-tip="The interface the gateway plays a take out through, to the gear"><span class="label">Out to the gear</span><select id="auOut"></select></label>' +
      '<label class="field" data-tip="The interface the gateway records the gear back from"><span class="label">In from the gear</span><select id="auIn"></select></label>' +
      '<label class="field" data-tip="The rate both run at: the ones the chosen output and input both take"><span class="label">Rate</span><select id="auRate"></select></label></div>' +
      '<div class="dv-actions"><button type="button" class="btn primary small" id="auKeep" data-tip="Keep the gateway\'s output, input and rate, for the steps that print through it">Keep</button>' +
      '<button type="button" class="btn ghost small" id="auProbe" data-tip="Two seconds from the input: with nothing playing into it, the converter\'s own noise">Measure the input\'s floor</button>' +
      '<button type="button" class="btn ghost small" id="auLoop" data-tip="A 1 kHz tone at −20 dBFS out through the output and back from the input: did it come back, its gain, the noise before it, its THD">Loop test</button>' +
      '<span class="row-hint mono" id="auState"></span></div>' +
      '<div class="au-bal" id="auBal"></div>' +   // HERESY 2002: the channels' balance, asked after the loop test
      '<p class="row-hint">Experimental. The Analog Gateway plays a take through the output chosen here, to your own gear, and records it back from the input, at this rate.</p>' +
      '<div id="auDesk"></div></div>' +                 // HERESY 3518: what the gear is, find the loop, its passport (heresy-analog.js)
      // HERESY 1548: the monitor, a second output on Forge
      '<div class="au-gate au-mon"><div class="peek-cap">The monitor</div>' +
      '<p class="row-hint">A second output on Forge, to listen there: the analog gateway\'s return plays through it live while it prints, and any file of the tree plays through it from its «On Forge». The browser\'s own output stays as it is.</p><div class="rm-grid">' +
      '<label class="field" data-tip="The interface you listen through on Forge; not the gateway\'s own output"><span class="label">Monitor out</span><select id="auMon"></select></label>' +
      '<label class="field" data-tip="The rate it runs at"><span class="label">Rate</span><select id="auMonRate"></select></label></div>' +
      '<div class="dv-actions"><button type="button" class="btn primary small" id="auMonKeep" data-tip="Keep the monitor\'s output and rate">Keep</button>' +
      '<button type="button" class="btn ghost small" id="auMonTone" data-tip="A 1 kHz tone at −20 dBFS through the monitor for a second and a half">Tone</button>' +
      '<button type="button" class="btn ghost small" id="auMonStop" data-tip="Stop what plays through the monitor">Stop</button>' +
      '<span class="row-hint mono" id="auMonState"></span></div></div></div>';
    var box = document.querySelector("#view-post > .dv-tree-box");
    if (box) box.parentNode.insertBefore(d, box); else if ($("view-post")) $("view-post").appendChild(d);
    $("auLook").addEventListener("click", function () { auLoad(true); });
    $("auKeep").addEventListener("click", auKeep);
    $("auProbe").addEventListener("click", auProbe);
    $("auLoop").addEventListener("click", auLoop);   // HERESY 1514
    if (window.HeresyAnalog) window.HeresyAnalog.mount($("auDesk"));   // HERESY 3518
    $("auMonKeep").addEventListener("click", monKeep);   // HERESY 1548
    $("auMonTone").addEventListener("click", monTone);
    $("auMonStop").addEventListener("click", function () { monCall("/lab/audio/monitor/stop", {}).then(function () { monSay(tr("Stopped")); monPaintRows(false); }); });
    $("auMon").addEventListener("change", function () { monRates(0); });
    ["auOut", "auIn"].forEach(function (id) { $(id).addEventListener("change", function () { if (window.HeresyAnalog) window.HeresyAnalog.sockets(); }); });   // 3518
    $("auOut").addEventListener("change", function () { auRates(); monFill($("auMon") && $("auMon").value, 0, false); });   // HERESY 1568
    $("auIn").addEventListener("change", function () { auRates(); monFill($("auMon") && $("auMon").value, 0, false); });
    window.addEventListener("heresy-post-step", function (e) { if (e.detail && e.detail.panel === "audioPanel") auLoad(false); });
  }
  // HERESY 1548: the monitor: kept, a tone, and the tree's «On Forge»
  var MON = { out: "", on: "", timer: 0 };
  function monSay(text, bad) { var el = $("auMonState"); if (el) { el.textContent = text || ""; el.classList.toggle("is-bad", !!bad); } }
  function monCall(url, body) {
    return fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body || {}) })
      .then(function (r) { return r.json().then(function (j) { if (!r.ok) throw new Error(j.error || r.status); return j; }); });
  }
  // HERESY 1568: the gateway's card opens once: the monitor is offered every output but those on the card the gateway plays out of or
  // records from, as the gateway is chosen in its selects right now; a monitor kept there is said and offered none
  function cardOf(a) { var m = /CARD=([^,]+)/.exec(a || "") || /^(?:plug)?hw:(\d+)/.exec(a || ""); return m ? m[1] : ""; }
  function monFill(want, rate, say) {
    var sel = $("auMon"); if (!sel) return;
    var busy = [$("auOut") && $("auOut").value, $("auIn") && $("auIn").value].map(cardOf).filter(Boolean);
    var list = (au.outs || []).filter(function (o) { return busy.indexOf(cardOf(o[0])) < 0; });
    sel.innerHTML = '<option value="">\u2014 none \u2014</option>' + list.map(function (o) { return '<option value="' + esc(o[0]) + '" translate="no">' + esc(o[1]) + "</option>"; }).join("");
    sel.value = list.some(function (o) { return o[0] === want; }) ? want : "";
    sel._formats = {}; list.forEach(function (o) { if (o[2]) sel._formats[o[0]] = o[2]; });
    if (want && busy.indexOf(cardOf(want)) >= 0) monSay(tr("{0} is the gateway's own card, which opens once: choose another output for the monitor").replace("{0}", want), true);
    else if (say) monSay(want ? tr("Kept: {0}").replace("{0}", want + (rate ? " \u00b7 " + khz(rate) : "")) : "");
  }
  function monSet(out) { MON.out = out; document.body.classList.toggle("has-monitor", !!out); }
  function monRates(want) {
    var sel = $("auMonRate"), f = $("auMon")._formats && $("auMon")._formats[$("auMon").value], ok = RATES.filter(function (r) { return !f || !f.rates.length || f.rates.indexOf(r) >= 0; });
    var keep = want || +sel.value;
    sel.innerHTML = ok.map(function (r) { return '<option value="' + r + '">' + khz(r) + "</option>"; }).join("");
    sel.value = ok.indexOf(keep) >= 0 ? String(keep) : ok.indexOf(48000) >= 0 ? "48000" : String(ok[0] || "");
  }
  function monKeep() {
    monCall("/lab/audio/monitor", { out: $("auMon").value, rate: +$("auMonRate").value || 0 }).then(function (j) {
      if (au.data) au.data.monitor = j.monitor;
      monSet(j.monitor.out || "");
      monSay(j.monitor.out ? tr("Kept: {0}").replace("{0}", j.monitor.out + (j.monitor.rate ? " \u00b7 " + khz(j.monitor.rate) : "")) : tr("No monitor: the tree plays in the browser only"));
    }, function (e) { monSay(tr("Not kept: {0}").replace("{0}", e.message), true); });
  }
  function monTone() {
    if (!MON.out) { monSay(tr("Keep a monitor first"), true); return; }
    var go = window.HeresyDialog ? window.HeresyDialog.confirm(tr("A 1 kHz tone at \u221220 dBFS plays through {0} for a second and a half. Turn the monitors down if they are on.").replace("{0}", MON.out),
                                                             { ok: tr("Play it"), cancel: tr("Cancel") }) : Promise.resolve(true);
    go.then(function (yes) {
      if (yes !== true) return;
      monSay(tr("The tone plays\u2026"));
      monCall("/lab/audio/monitor/tone", {}).then(function () { monSay(tr("The tone went out through {0}").replace("{0}", MON.out)); }, function (e) { monSay(e.message, true); });
    });
  }
  function monPaintRows(on) {
    MON.on = on || "";
    Array.prototype.forEach.call(document.querySelectorAll("#derivedTree [data-dv-mon], .nd-out [data-dv-mon]"), function (b) { var x = b.dataset.dvMon === MON.on; b.classList.toggle("is-on", x); b.setAttribute("aria-pressed", x); });
    clearInterval(MON.timer);
    if (on !== false && MON.on !== "") MON.timer = setInterval(function () {   // ended by itself: the button goes dark
      fetch("/lab/audio/devices", { priority: "low" }).then(function (r) { return r.json(); }).then(function (d) { if (!d.playing || !d.playing.playing) monPaintRows(false); }, function () { /* try again */ });
    }, 2000);
  }
  function monRow(b) {
    if (!state.take) return;
    var path = b.dataset.dvMon, row = b.closest(".dv-node"), au2 = row && row.querySelector("audio");
    if (MON.on === path) { monCall("/lab/audio/monitor/stop", {}).then(function () { monPaintRows(false); }); return; }
    monCall("/lab/audio/monitor/play", { name: state.take.name, source: path, at: au2 ? au2.currentTime || 0 : 0, label: (row && row.querySelector(".dv-name") || {}).textContent || "" })
      .then(function () { monPaintRows(path); }, function (e) { if (chain.hooks && chain.hooks.toast) chain.hooks.toast(tr("Not on Forge: {0}").replace("{0}", e.message), "bad"); });
  }
  function auSay(text, bad) { var el = $("auState"); if (el) { el.textContent = text || ""; el.classList.toggle("is-bad", !!bad); } }
  function khz(r) { return (r / 1000).toString().replace(/\.0$/, "") + " kHz"; }
  function fmt(f) {
    if (!f) return "";
    var r = f.rates || [];
    return [f.channels ? f.channels + " ch" : "", f.bits ? f.bits + "-bit" : "", r.length ? khz(r[0]) + (r.length > 1 ? "\u2013" + khz(r[r.length - 1]) : "") : ""].filter(Boolean).join(" \u00b7 ");
  }
  function auLoad(again) {
    if (au.loading || (au.data && !again)) return;
    au.loading = true;
    $("auSaid").textContent = tr("Looking\u2026");
    fetch("/lab/audio/devices", { priority: "low" }).then(function (r) { return r.json().then(function (j) { if (!r.ok) throw new Error(j.error || r.status); return j; }); })
      .then(function (d) { au.data = d; au.loading = false; auPaint(); }, function (e) { au.loading = false; $("auSaid").textContent = tr("The lab did not answer: {0}").replace("{0}", e.message); });
  }
  function auPaint() {
    var d = au.data, cards = {}, order = [];
    (d.physical || []).forEach(function (p) { if (!cards[p.id]) { cards[p.id] = { name: p.card_name, driver: p.driver, devs: [] }; order.push(p.id); } cards[p.id].devs.push(p); });
    $("auPhysical").innerHTML = order.length ? order.map(function (id) {
      var c = cards[id], ways = c.devs.map(function (p) {
        var w = (p.in ? "in" : "") + (p.in && p.out ? " \u00b7 " : "") + (p.out ? "out" : ""), f = p.formats || {};
        return '<li translate="no"><b>' + esc(p.name) + '</b> <span class="au-way">' + esc(w) + "</span>" + (f.in || f.out ? ' <span class="row-hint">' + esc(fmt(f.in || f.out)) + "</span>" : "") + "</li>";
      });
      return '<div class="au-card"><div class="au-card-name" translate="no">' + esc(c.name) + ' <span class="row-hint">' + esc(id + " \u00b7 " + c.driver) + '</span></div><ul class="au-devs">' + ways.join("") + "</ul></div>";
    }).join("") : '<p class="row-hint">No sound card is seen here.</p>';
    var v = d.virtual || [];
    $("auVirtual").innerHTML = v.length ? '<ul class="au-devs">' + v.map(function (x) {
      return '<li><span class="au-kind">' + esc(x.kind) + '</span> <b translate="no">' + esc(x.name) + '</b> <span class="au-way">' + esc((x.in ? "in" : "") + (x.in && x.out ? " \u00b7 " : "") + (x.out ? "out" : "")) + "</span>" +
        (x.description ? ' <span class="row-hint" translate="no">' + esc(x.description) + "</span>" : "") + "</li>";
    }).join("") + "</ul>" : '<p class="row-hint">None.</p>';
    $("auSaid").textContent = (d.said || []).map(tr).join(" \u00b7 ");
    var ins = [], outs = [];
    // HERESY 3016: Windows' devices are shown by their own names, but the gateway and the monitor are Linux's: no choice is made of them
    if (!d.linux_only) (d.physical || []).forEach(function (p) { var lab = p.card_name + " \u00b7 " + p.name; if (p.out) outs.push([p.alsa, lab, p.formats && p.formats.out]); if (p.in) ins.push([p.alsa, lab, p.formats && p.formats.in]); });
    if (!d.linux_only) v.forEach(function (x) { var a = x.alsa || x.name, lab = x.kind + " \u00b7 " + a; if (x.out) outs.push([a, lab]); if (x.in) ins.push([a, lab]); });   // 1514: by its ALSA address
    // HERESY 3518: Windows and macOS: the gateway's choices are PortAudio's devices; the tone, the floor and the monitor stay ALSA's
    (d.gate_devices || []).forEach(function (x) { if (x.out) outs.push([x.id, x.label, { channels: x.out, rates: [] }]); if (x.in) ins.push([x.id, x.label, { channels: x.in, rates: [] }]); });
    ["auProbe", "auLoop", "auMonKeep", "auMonTone", "auMonStop"].forEach(function (id) { if ($(id)) $(id).disabled = !!d.linux_only; });
    var g = d.gateway || {};
    function fill(sel, list, want) {
      sel.innerHTML = '<option value="">\u2014 none \u2014</option>' + list.map(function (o) { return '<option value="' + esc(o[0]) + '" translate="no">' + esc(o[1]) + "</option>"; }).join("");
      sel.value = list.some(function (o) { return o[0] === want; }) ? want : "";
      sel._formats = {};
      list.forEach(function (o) { if (o[2]) sel._formats[o[0]] = o[2]; });
    }
    fill($("auOut"), outs, g.out); fill($("auIn"), ins, g.in);
    var mo = d.monitor || {};                         // HERESY 1548
    au.outs = d.linux_only ? [] : outs;
    if ($("auMon")) { monFill(mo.out, mo.rate, true); monRates(mo.rate); }
    monSet(mo.out || "");
    auRates(g.rate);
    if (window.HeresyAnalog) window.HeresyAnalog.paint(d);   // HERESY 3518
    auSay(g.out || g.in ? tr("Kept: {0}").replace("{0}", [g.out || "\u2014", g.in || "\u2014", g.rate ? khz(g.rate) : ""].filter(Boolean).join(" \u00b7 ")) : "");
  }
  function auRates(want) {
    var o = $("auOut")._formats && $("auOut")._formats[$("auOut").value], i = $("auIn")._formats && $("auIn")._formats[$("auIn").value];
    var ok = RATES.filter(function (r) { return (!o || !o.rates.length || o.rates.indexOf(r) >= 0) && (!i || !i.rates.length || i.rates.indexOf(r) >= 0); });
    var sel = $("auRate"), keep = typeof want === "number" && want ? want : +sel.value;
    sel.innerHTML = ok.map(function (r) { return '<option value="' + r + '">' + khz(r) + "</option>"; }).join("");
    sel.value = ok.indexOf(keep) >= 0 ? String(keep) : ok.indexOf(48000) >= 0 ? "48000" : String(ok[0] || "");
  }
  function auKeep() {
    var body = { out: $("auOut").value, in: $("auIn").value, rate: +$("auRate").value || 0 };
    if (window.HeresyAnalog) Object.assign(body, window.HeresyAnalog.shape());   // HERESY 3518: what is not the usual insert on sockets 1 and 2
    fetch("/lab/audio/gateway", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) })
      .then(function (r) { return r.json().then(function (j) { if (!r.ok) throw new Error(j.error || r.status); return j; }); })
      .then(function (j) { if (au.data) { au.data.gateway = j.gateway; if (window.HeresyAnalog) window.HeresyAnalog.paint(au.data); } auSay(tr("Kept: {0}").replace("{0}", [j.gateway.out || "\u2014", j.gateway.in || "\u2014", j.gateway.rate ? khz(j.gateway.rate) : ""].filter(Boolean).join(" \u00b7 "))); },
            function (e) { auSay(tr("Not kept: {0}").replace("{0}", e.message), true); });
  }
  // HERESY 1514: the gateway's loop: a tone out and back, measured by the lab; a physical output asked first (somebody's monitors)
  function auLoop() {
    var out = $("auOut").value, inp = $("auIn").value, rate = +$("auRate").value || 48000;
    if (!out || !inp) { auSay(tr("Choose the output and the input first"), true); return; }
    var phys = (au.data && au.data.physical || []).some(function (p) { return p.alsa === out; });
    var go = phys && window.HeresyDialog ? window.HeresyDialog.confirm(tr("A 1 kHz tone at \u221220 dBFS plays through {0} for two seconds. Turn the monitors down if they are on.").replace("{0}", out),
                                                                       { ok: tr("Play it"), cancel: tr("Cancel") }) : Promise.resolve(true);
    go.then(function (yes) {
      if (yes !== true) return;
      $("auLoop").disabled = true;
      auSay(tr("The tone goes out and comes back\u2026"));
      fetch("/lab/audio/loop", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ out: out, in: inp, rate: rate, level: -20 }) })
        .then(function (r) { return r.json().then(function (j) { if (!r.ok) throw new Error(j.error || r.status); return j; }); })
        .then(function (j) {
          $("auLoop").disabled = false;
          if (!j.answered) { auSay(tr("Nothing came back: the noise is {0} dBFS").replace("{0}", (j.noise_db || []).map(function (x) { return x == null ? "\u2014" : x.toFixed(1); }).join(" / ")), true); return; }
          var ch = function (arr, f) { return arr.map(function (x, k) { return (arr.length === 2 ? (k ? "R " : "L ") : "") + (x == null ? "\u2014" : f(x)); }).join(" \u00b7 "); };
          auSay(tr("It came back: gain {0} dB, noise {1} dBFS, THD {2} %")
            .replace("{0}", ch(j.gain_db, function (x) { return (x > 0 ? "+" : "") + x.toFixed(2); }))
            .replace("{1}", ch(j.noise_db, function (x) { return x <= -199 ? "silence" : x.toFixed(1); }))
            .replace("{2}", ch(j.thd_pct, function (x) { return x.toFixed(3); })));
          au.offer = j.gain_db.length === 2 && j.gain_db[0] != null && j.gain_db[1] != null ? j.gain_db[0] - j.gain_db[1] : null;   // HERESY 2002
          balPaint();
        }, function (e) { $("auLoop").disabled = false; auSay(tr("The loop did not run: {0}").replace("{0}", e.message), true); });
    });
  }
  // HERESY 2002 (Viktor 01.11.2026: «балансируем каналы именно в микро значениях, которые не удалось регистрами точно выставить в паритет, и не
  // более, как опцию»): after a loop test whose two sides came back 0.05 to 1.5 dB apart, the balance asked; a quiet tone (−36 dBFS, under the gear's
  // knee) measures it and the hotter side is lowered by the difference; kept with the gateway, taken off by a click
  var BAL_MAX = 1.5, BAL_LEVEL = -36;
  function sideDb(b) { return (b[0] < 0 ? "L " + b[0].toFixed(2) : "R " + b[1].toFixed(2)) + " dB"; }
  function balPaint() {
    var el = $("auBal"), g = au.data && au.data.gateway || {}, kept = g.balance_db, d = au.offer;
    if (!el) return;
    if (kept && (kept[0] || kept[1])) {
      el.innerHTML = '<span class="au-bal-say">' + esc(tr("The channels balanced on the way back: {0} (measured at {1} dBFS)").replace("{0}", sideDb(kept)).replace("{1}", String(g.balance_level_db != null ? g.balance_level_db : BAL_LEVEL))) + "</span>" +
        '<button type="button" class="btn ghost small" id="auBalOff" data-tip="' + esc(tr("The return as the gear gives it, both sides as they came")) + '">' + esc(tr("Take the balance off")) + "</button>";
    } else if (d != null && Math.abs(d) >= 0.05 && Math.abs(d) <= BAL_MAX) {
      el.innerHTML = '<span class="au-bal-say">' + esc(tr("The channels came back {0} dB apart, {1} hotter: what one click of a knob cannot set. Balance them on the way back?")
        .replace("{0}", Math.abs(d).toFixed(2)).replace("{1}", d > 0 ? "L" : "R")) + "</span>" +
        '<button type="button" class="btn primary small" id="auBalGo" data-tip="' + esc(tr("A quiet tone at −36 dBFS, under the gear's knee so its compression does not enter, measures each side's gain; the hotter one is lowered by the difference, never the quieter lifted")) + '">' + esc(tr("Balance the channels")) + "</button>";
    } else if (d != null && Math.abs(d) > BAL_MAX) {
      el.innerHTML = '<span class="au-bal-say is-bad">' + esc(tr("The channels came back {0} dB apart: more than a knob's click, set them by the knobs").replace("{0}", Math.abs(d).toFixed(2))) + "</span>";
    } else el.innerHTML = "";
    var go = $("auBalGo"), off = $("auBalOff");
    if (go) go.addEventListener("click", balMeasure);
    if (off) off.addEventListener("click", function () { balKeep([0, 0], null); });
  }
  function balKeep(b, level) {
    return fetch("/lab/audio/balance", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ balance: b, level: level }) })
      .then(function (r) { return r.json().then(function (j) { if (!r.ok) throw new Error(j.error || r.status); return j; }); })
      .then(function (j) { if (au.data) au.data.gateway = j.gateway; au.offer = null; balPaint();
        auSay(b[0] || b[1] ? tr("Balanced: {0} on the way back").replace("{0}", sideDb(b)) : tr("The balance is off: the return as it comes")); },
            function (e) { auSay(tr("Not kept: {0}").replace("{0}", e.message), true); });
  }
  function balMeasure() {
    var out = $("auOut").value, inp = $("auIn").value, rate = +$("auRate").value || 48000, go = $("auBalGo");
    if (go) go.disabled = true;
    auSay(tr("A quiet tone measures the balance\u2026"));
    fetch("/lab/audio/loop", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ out: out, in: inp, rate: rate, level: BAL_LEVEL }) })
      .then(function (r) { return r.json().then(function (j) { if (!r.ok) throw new Error(j.error || r.status); return j; }); })
      .then(function (j) {
        var g = j.gain_db || [];
        if (!j.answered || g.length !== 2 || g[0] == null || g[1] == null) { if (go) go.disabled = false; auSay(tr("The quiet tone did not come back on both sides"), true); return; }
        var d = g[0] - g[1];
        if (Math.abs(d) > BAL_MAX) { au.offer = d; balPaint(); return; }
        if (Math.abs(d) < 0.05) { au.offer = null; balPaint(); auSay(tr("Under the knee the two sides are level: nothing to balance")); return; }
        balKeep(d > 0 ? [-Math.round(d * 100) / 100, 0] : [0, -Math.round(-d * 100) / 100], BAL_LEVEL);
      }, function (e) { if (go) go.disabled = false; auSay(tr("The loop did not run: {0}").replace("{0}", e.message), true); });
  }
  function auProbe() {
    var dev = $("auIn").value;
    if (!dev) { auSay(tr("Choose the input first"), true); return; }
    $("auProbe").disabled = true;
    auSay(tr("Listening to the input for two seconds\u2026"));
    fetch("/lab/audio/probe", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ device: dev, rate: +$("auRate").value || 48000, seconds: 2 }) })
      .then(function (r) { return r.json().then(function (j) { if (!r.ok) throw new Error(j.error || r.status); return j; }); })
      .then(function (j) {
        $("auProbe").disabled = false;
        var ch = j.rms_db.map(function (x, k) { return (j.rms_db.length === 2 ? (k ? "R " : "L ") : (k + 1) + ": ") + (x <= -199 ? "silence" : x.toFixed(1)) + " / " + (j.peak_db[k] <= -199 ? "\u2014" : j.peak_db[k].toFixed(1)); });
        auSay(tr("The input's floor, RMS / peak dBFS: {0}").replace("{0}", ch.join(" \u00b7 ")));
      }, function (e) { $("auProbe").disabled = false; auSay(tr("Not measured: {0}").replace("{0}", e.message), true); });
  }

  // HERESY 2312 (Viktor 09.11.2026: «TTS Voice Upscaler… строго в мире Чтеца»): a step bound to one realm (the lab's /plugins says it) shows
  // only on a take of that realm, as the lab's /derived tells it; the lab refuses it on any other take whatever the page shows
  function plugRealm(name) {
    var bound = Object.keys(plug.steps).filter(function (id) { return plug.steps[id].spec && plug.steps[id].spec.realm; });
    if (!bound.length || !window.fetch) return;
    var show = function (realm) {
      var moved = false;
      if ((state.takeRealm || "") !== (realm || "")) { state.takeRealm = realm || ""; if (PIPE.loaded) pipeFill(); }   // HERESY 2336: its realm's pipelines
      bound.forEach(function (id) {
        var s = plug.steps[id], want = !!realm && s.spec.realm === realm, at = STEPS.indexOf(s), el = $(id);
        if (el) el.hidden = !want;
        if (want && at < 0) {                          // back at its place: after the step it follows, else before the Setup's
          var ai = s.afterOf ? STEPS.map(function (x) { return x.id; }).indexOf(s.afterOf) : -1;
          if (ai >= 0) STEPS.splice(ai + 1, 0, s);
          else { var g = STEPS.map(function (x) { return x.group; }).indexOf("setup"); if (g < 0) STEPS.push(s); else STEPS.splice(g, 0, s); }
          moved = true;
        } else if (!want && at >= 0) { STEPS.splice(at, 1); moved = true; }
      });
      if (!moved) return;
      paintBar();
      if (!STEPS.some(function (x) { return x.id === state.current; })) select(STEPS[0].id);
    };
    if (!name) { show(""); return; }
    fetch("/lab/derived?name=" + encodeURIComponent(name), { priority: "low" }).then(function (r) { return r.ok ? r.json() : {}; })
      .then(function (r) { if (state.take && state.take.name === name) show(r.realm || ""); }, function () { show(""); });
  }

  function setTake(take) {
    if (state.take && take && state.take.name === take.name) return;
    state.take = take;
    state.done = {};
    plugRealm(take && take.name);
    paint();
    cvPaint();                                       // HERESY 1506
    if (take && $("pcDebuzz")) {                         // HERESY 1054: an imported track has no YuE2 buzz
      $("pcDebuzz").checked = !/-import-/.test(take.name);
      paintChain(null);
      paintRemasterSay();
      watchChain(take.name);
    }
  }

  function unplug() {                              // HERESY 1460, for the checks: the plugins' steps out again
    Object.keys(plug.steps).forEach(function (id) { var el = $(id); if (el) el.remove(); });
    STEPS = STEPS.filter(function (s) { return !s.plugin; });
    plug.steps = {};
    paintBar();
    select(STEPS.some(function (s) { return s.id === state.current; }) ? state.current : STEPS[0].id);
  }
  window.HeresyPost = { saveKey: function (as) { return !!(saveKeyOf && saveKeyOf(as)); },   // HERESY 3573
    init: init, setTake: setTake, select: select, has: function (id) { return STEPS.some(function (s) { return s.id === id; }); },
    plugins: loadPlugins, unplug: unplug,   // HERESY 1460
    pipes: function () { return { list: PIPE.list, on: PIPE.on, off: pipeOff(), body: pipeOf() ? pipeBody() : null, loaded: PIPE.loaded, failed: PIPE.failed }; }, pipeLoad: pipeLoad,   // HERESY 1553; 2127: loaded, failed
    batch: startBatch, batchAsk: batchAsk, watchBatch: watchBatch, bucketAdd: bucketAdd, bucketOpen: bucketOpen, bucket: function () { return BK.names.slice(); },   // HERESY 1955   // HERESY 1562
    audio: { load: function () { au.data = null; auLoad(true); }, data: function () { return au.data; } },   // HERESY 1512
    canvas: { rename: cvRename, names: function () { return JSON.parse(JSON.stringify(namesNow())); },   // HERESY 2012
              set: function (on) { cvSet(on); }, on: function () { return CV.on; }, open: cvOpen, close: function () { cvClose(); }, opened: function () { return CV.open; },
              step: cvStep, paint: cvPaint, until: runUntil, bypass: toggleBypass, bypassed: bypassed, link: cvLink,
              setup: setupNow, apply: setupApply, profiles: function () { return PF.list.slice(); }, loadProfiles: pfLoad,
              clone: cvClone, unclone: cvUnclone, clones: function () { return JSON.parse(JSON.stringify(CV.clones)); },
              wires: function () { return cvWireList(cvFlows()).map(function (x) { return x[0] + ">" + x[1] + (x[4] ? "*" : ""); }); },   // HERESY 2949: for the checks (* a Source as set)
              openAs: openAs,   // HERESY 1523
              way: { fresh: wayNew, init: wayInit, bar: function () { var c = $("postChain"); return !!(c && c.classList.contains("is-head")); },   // HERESY 1598
                     now: wayNow, pairs: wayPairs, cut: ownCut, link: ownLink, off: ownOff, undo: ownUndo, check: wayCheck, test: wayTest,   // HERESY 1570, 1571
                     target: function (id) { if (id !== undefined && id !== CV.target) targetSet(id); return CV.target; }, tested: function () { return CV.test ? JSON.parse(JSON.stringify(CV.test)) : null; },
                     layout: function () { return { rowH: CV.rowH, needH: CV.needH, worldW: CV.worldW, worldH: CV.worldH, z: CV.z, x: CV.px, y: CV.py, gap: CV.gap }; },
                     selected: function () { return Object.keys(CV.sel).sort(); }, muted: function () { return Object.keys(CV.muted).sort(); }, mute: muteToggle,   // HERESY 1954
                     bucket: function () { return BK.names.slice(); }, bucketAdd: bucketAdd, bucketOpen: bucketOpen,   // HERESY 1955
                     wayNodes: function () { return CV.way ? Object.keys(CV.way).sort() : null; },   // HERESY 1951
                     profile: function () { return { cur: PF.cur, dirty: PF.dirty }; }, profileClean: function (all) { if (all) pfCur(""); else pfMark(false); }, keep: pfKeepAsk,   // HERESY 1957
                     zoom: function (z, x, y) { CV.z = Math.max(ZMIN, Math.min(ZMAX, +z || 1)); CV.px = +x || 0; CV.py = +y || 0; zApply(); zStore(); return { z: CV.z, x: CV.px, y: CV.py }; },   // HERESY 1951
                     reset: function () { PIPE.own = null; PIPE.undo = null; CV.target = ""; CV.test = null; if (PIPE.on === "own") PIPE.on = "";
                       try { localStorage.removeItem(OWN_KEY); localStorage.removeItem(TARGET_KEY); } catch (e) { /* private mode */ } ownSync(); },
                     own: function () { return PIPE.own ? JSON.parse(JSON.stringify(PIPE.own)) : null; } } } };   // HERESY 1506, 1508, 1510, 1515, 1516, 1569
})();
