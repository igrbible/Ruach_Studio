// HERESY 3562 (Viktor 28.12.2026: «гони эту тройку идей»; the idea from a look at another studio that day, the code and the words our own): the
// engine's start, step by step with seconds, in a strip above the player: while the engine starts or starts again, and while the model is read for the
// first song. Every step is a real one: start.sh's (or launcher/start.py's) and the engine's own marks, which the lab reads (GET /lab/engine/start,
// lab/engine_start.py); the model's reading is the engine's log ([WeightCtx] Reading 640.0 of 4131.5 MB). A step that is slow or fails says so and what
// to do. The strip goes by itself and lies over nothing: at the foot of the first column where that place is empty, else as a band
// above the player, the room ending above it; it never moves the player. While the engine is down its door to the lab is shut too: a page on the Studio's own
// computer asks the lab's port for the steps; a page on another one says how long it has waited and how long a start usually takes, and gives the steps when the engine is back.
//   HeresyStart.online(bool) · dropped() · line(text, backlog)   from app.js · state() for the checks
(function () {
  "use strict";
  var LAB_PORT = 41870, STAY = 7000, FOLD = "yue2.startFold", SEEN = "yue2-start-seen";
  var S = { mode: "", up: true, misses: 0, since: 0, d: null, usual: null, system: "", service: false, labDown: 0, timer: 0, hideAt: 0, load: null, loads: 0, job: false, id: "", again: false, file: "", spot: null, room: 0, says: "", asked: false };
  var NAMES = { environment: "The Studio's Python packages", files: "The models' folders", card: "The graphics card", model: "The model to start with", page: "The page",
                engine: "The engine opens the model's file", device: "The first sums on the card", lab: "The lab, the rooms beside the Musician" };
  var ON_CPU = { card: "What it computes on: the processor", device: "The first sums on the processor" };   // HERESY 3601: no card here, or none that sings
  var LATE = {
    environment: "A Python package that is missing is being fetched: on a slow line this takes minutes. With no network it gives up by itself, and the Studio starts with what is here.",
    files: "The models of an older Studio move into their rooms, once. Let it finish.",
    card: "The driver of the graphics card answers slowly. If this stays, restart the computer.",
    model: "The disk answers slowly. If the models lie on another disk, see that it is connected.",
    page: "The page is built from its sources, once after an update.",
    engine: "The disk answers slowly. If the models lie on another disk, see that it is connected.",
    device: "The card does its first sums; an Intel Arc prepares its programs here at each start. If this stays, restart the computer: its driver may have been updated.",
    lab: "The lab answers later than usual. Its log says why: {0}"
  };
  var LATE_S = { environment: 60, page: 60, device: 45, lab: 45 };   // the first start of a step, before we know how long it takes here
  function $(id) { return document.getElementById(id); }
  function tr(s) { return window.RuachI18n ? window.RuachI18n.t(s) : s; }
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  function recall(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function num(n, d) { return Number(n).toLocaleString(window.RuachI18n && window.RuachI18n.locales ? window.RuachI18n.locales() : undefined, { minimumFractionDigits: d, maximumFractionDigits: d }); }
  function secs(s) {
    if (s == null) return "";
    s = Math.max(0, s);
    if (s < 60) return tr("{0} s").replace("{0}", num(s, s < 10 ? 1 : 0));
    return tr("{0} min {1} s").replace("{0}", num(Math.floor(s / 60), 0)).replace("{1}", num(Math.floor(s % 60), 0));
  }
  function gb(mb) { return num(mb * 1048576 / 1e9, 1); }                       // decimal, as every size of a model is said here
  function folded() { var f = recall(FOLD); return f ? f === "1" : window.innerWidth < 760; }   // a phone: one line until it is opened
  function local() { return location.protocol === "http:" && /^(localhost|127\.0\.0\.1|\[::1\])$/.test(location.hostname); }
  function log() { return S.service ? "journalctl --user -u ruach-studio -n 60" : ""; }
  function labLog() { return S.service ? "journalctl --user -u heresy-lab -n 60" : ""; }

  // ---- what is known
  function json(url, ms) {
    var c = window.AbortController ? new AbortController() : null, t = setTimeout(function () { if (c) c.abort(); }, ms || 3000);
    return fetch(url, { cache: "no-store", signal: c ? c.signal : undefined }).then(function (r) {
      if (!r.ok) { var e = new Error("HTTP " + r.status); e.status = r.status; throw e; }
      return r.json();
    }).then(function (d) { clearTimeout(t); return d; }, function (e) { clearTimeout(t); throw e; });
  }
  function keep(d) {                                  // what an answer of the lab leaves for the next start
    if (!d || typeof d !== "object") return;
    if (d.lab && d.lab.port) LAB_PORT = d.lab.port;
    if (d.usual && d.usual.took) S.usual = d.usual;
    if (d.state === "up" && d.took != null) S.usual = S.usual || { took: d.took, steps: {} };
    if (d.system) { S.system = d.system; S.service = !!d.service; }
  }
  function ask() { return json("/lab/engine/start"); }
  function askHere() { return local() ? json("http://" + location.hostname + ":" + LAB_PORT + "/engine/start") : Promise.reject(new Error("not on this computer")); }

  // ---- the engine goes and comes back
  function online(on) {
    if (!on) { if (S.up) look(); return; }
    S.misses = 0;
    if (S.up) return;
    if (S.mode === "start") tick(); else S.up = true;   // the strip was put away while the engine was gone: it is back, and nothing is told
  }
  function dropped() { if (S.up) look(); }
  function look() {                                   // one lost answer is the line's; two in a row, the engine's
    if (S.looking) return;
    S.looking = true;
    json("/health", 4000).then(function () { S.misses = 0; }, function () { S.misses += 1; if (S.misses === 1) S.first = Date.now(); }).then(function () {
      S.looking = false;
      if (S.misses >= 2) return down();
      if (S.misses) setTimeout(look, 700);
    });
  }
  function show(mode) { S.mode = mode; S.hideAt = 0; S.html = ""; S.spot = null; beat(); }
  function away() { clearTimeout(S.timer); S.turn = (S.turn || 0) + 1; S.mode = ""; S.hideAt = 0; S.load = null; beat(); paint(); }   // nothing is asked and nothing ticks from here on
  function down() {
    if (!S.up) return;
    S.up = false; S.since = S.first || Date.now(); S.d = null; S.load = null; S.job = false; S.labDown = 0;
    show("start"); tick();
  }
  // how soon to ask again: at once at first, seldom once it has been long (a Studio stopped for the night, a Studio with no lab)
  function pace() { var s = (Date.now() - (S.labDown || S.since)) / 1000; return s < 45 ? 1000 : s < 300 ? 4000 : s < 1800 ? 15000 : 60000; }
  function tick() {
    clearTimeout(S.timer);
    if (S.mode !== "start" || S.hideAt || document.hidden) return;   // a page nobody sees asks nothing; seen again, it asks at once (below)
    var turn = S.turn = (S.turn || 0) + 1, again = function (ms) { if (turn !== S.turn || S.mode !== "start") return; clearTimeout(S.timer); S.timer = setTimeout(tick, ms); };
    if (!S.up) {
      askHere().then(function (d) { keep(d); S.d = d; }, function () { S.d = null; }).then(function () { return json("/health", 4000); }).then(function () {
        S.up = true; S.misses = 0; again(50);
      }, function () { again(pace()); }).then(paint);
      return;
    }
    ask().then(function (d) {
      if (turn !== S.turn) return;
      keep(d); S.d = d; S.labDown = 0;
      if (d.state === "starting") return again(700);
      // the line was lost, not the engine: it began long before this page missed it, and there is no start to tell of; nor where the lab knows of none
      done(d.state === "none" || !!(d.begun && d.now - d.begun > (Date.now() - S.since) / 1000 + 60));
    }, function (e) {
      if (turn !== S.turn) return;
      if (e.status === 404) return done(true);        // a lab from before 3562: nothing to tell
      if (!S.labDown) S.labDown = Date.now();
      again(pace());
    }).then(paint);
  }
  document.addEventListener("visibilitychange", function () { if (!document.hidden && S.mode) { beat(); tick(); paint(); } });
  function done(quiet) {
    if (quiet) { S.d = null; return away(); }
    if (S.d && S.d.begun) { try { sessionStorage.setItem(SEEN, String(S.d.begun)); } catch (e) { /* private */ } }
    S.hideAt = Date.now() + STAY; later();
  }
  function later() {                                  // it goes by itself, not from under a pointer that reads it
    clearTimeout(S.bye);
    S.bye = setTimeout(function () {
      if (!S.hideAt) return;
      if (S.over) { S.hideAt = Date.now() + 2500; return later(); }
      if (Date.now() >= S.hideAt - 50) away(); else later();
    }, Math.max(100, S.hideAt - Date.now()));
  }

  // ---- the model read for the first song: the engine's own log. A song's job is «[Server] Job ID: {»; a transcription, a tokenizing and a decode have
  // lines of their own and read models of their own, which are no song's. A job ends with its last line, also when that line is only seen as the log is
  // told anew after a broken line (backlog): the job's own number says from where on it is told again
  var OTHERS = /^\[Server\] (Transcribe|Tokenize|VAE encode|VAE decode) job /, ENDED = /^\[Pipeline\] Done|^\[Server\] Job \S+: cancelled|Cancelled at |^\[Server\] Job \S+ failed|^\[Library\] Saved /;
  function backbone(path) { var f = path.split(/[\\/]/).pop().replace(/\.gguf$/i, ""); return /^YuE2-(?!VAE)/i.test(f) ? f : ""; }   // start.sh's names; not a decoder, not MERT
  function over() { S.job = false; S.again = false; S.file = ""; if (S.load && !S.load.ended) { if (S.mode === "load") away(); else S.load = null; } }
  function line(text, backlog) {
    var m, L;
    if (!backlog) S.again = false;
    if (/^\[Server\] yue-server |^\[Server\] Idle \d+ s: the models left/.test(text)) { S.loads = 0; if (!backlog) over(); return; }
    if ((m = /^\[Server\] Job (\S+): \{/.exec(text))) {
      if (backlog) { if (S.again && m[1] !== S.id) over(); S.again = S.job && m[1] === S.id; return; }
      over();
      if (S.mode === "load") away();                  // the last one's failure has been read, or is no news any more
      S.job = true; S.id = m[1];
      return;
    }
    if (OTHERS.test(text)) { if (!backlog || S.again) over(); return; }
    if ((m = /^\[Store\] Load (LM|NAR): (\d+) ms/.exec(text))) S.loads += 1;
    if ((backlog && !S.again) || !S.job) return;
    L = S.load;
    if (/^\[GGUF\] /.test(text)) { S.file = backbone((/^\[GGUF\] (.*?): \d+ tensors/.exec(text) || ["", ""])[1]); return; }
    if (!L && !S.loads && S.file && !backlog && /^\[WeightCtx\] Reading [\d.]+ of [\d.]+ MB/.test(text)) {
      L = S.load = { file: S.file, from: Date.now(), last: Date.now(), read: null, notes: null, a: 0, b: 0 };
      show("load");
    }
    if (L && !L.ended) {
      var r = /^\[WeightCtx\] Reading ([\d.]+) of ([\d.]+) MB/.exec(text);
      if (r && L.read == null) { L.a = +r[1]; L.b = +r[2]; L.last = Date.now(); return paint(); }
      if (m && L.read == null) { L.read = +m[2] / 1000; L.half = m[1]; L.a = L.b; L.mid = Date.now(); return paint(); }
      if ((/^\[AR\] .*tokens prefilled/.test(text) || /^\[NAR\] Step /.test(text)) && L.read != null) { L.notes = (Date.now() - L.mid) / 1000; L.ended = true; S.hideAt = Date.now() + 2500; later(); return paint(); }
      if (/FATAL|^\[Store\] No room for|^\[Server\] Job \S+ failed/.test(text) && !/once more/.test(text)) {
        L.failed = text.replace(/^\[\w+\]\s*/, "").replace(/^FATAL:\s*/, "").replace(/[.\s]*$/, "."); L.ended = true; L.last = Date.now(); return paint();
      }
    }
    if (ENDED.test(text)) over();
  }
  function beat() {                                   // the seconds run on while the strip stands, and nothing ticks when it does not
    clearInterval(S.beat); S.beat = 0;
    if (S.mode && !document.hidden) S.beat = setInterval(function () { if (!S.mode || document.hidden) return beat(); paint(); }, 500);
  }

  // ---- the strip
  function box() {
    var el = $("startStrip");
    if (el) return el;
    el = document.createElement("section");
    el.id = "startStrip"; el.className = "job-strip start-strip"; el.hidden = true;
    el.setAttribute("aria-label", tr("The engine's start"));
    el.innerHTML = '<div class="ss-body"></div><div class="ss-live" role="status" aria-live="polite"></div>';
    document.body.appendChild(el);
    el.addEventListener("click", function (e) {
      var b = e.target.closest("button");
      if (!b) return;
      if (b.classList.contains("js-fold")) { try { localStorage.setItem(FOLD, folded() ? "0" : "1"); } catch (x) { /* private */ } }
      else if (b.classList.contains("ss-shut")) return away();
      else if (b.dataset.pack && window.HeresyWeights) window.HeresyWeights.openAt(b.dataset.pack);
      paint();
      var f = el.querySelector(".js-fold"); if (f && b.classList.contains("js-fold")) f.focus();
    });
    // a button held down is not taken from under the hand: the strip is written anew only once it is let go
    ["pointerdown", "keydown"].forEach(function (t) { el.addEventListener(t, function (e) { if (e.target.closest("button") && (t === "pointerdown" || e.key === " " || e.key === "Enter")) S.press = true; }); });
    ["pointerup", "pointercancel", "keyup", "blur"].forEach(function (t) { window.addEventListener(t, function () { if (S.press) setTimeout(function () { S.press = false; paint(); }, 0); }); });
    return el;
  }
  // where it stands: the foot of the first column, when nothing to read or to press lies there; else a band of its own right above the player, and the
  // room ends above it (--playbar-h, by which every room, panel and note knows where the player begins; the player keeps its own)
  function bare(e) {
    if (!e) return true;
    if (e.closest("button, input, select, textarea, a[href], label, summary, img, svg, canvas, video, [role=slider], [role=button], [role=tab], [contenteditable], .chip, .take, .toast")) return false;
    return !Array.prototype.some.call(e.childNodes, function (n) { return n.nodeType === 3 && /\S/.test(n.nodeValue); });
  }
  function free(el) {
    var r = el.getBoundingClientRect(), was = el.style.visibility, ok = true, x, y;
    if (window.innerWidth <= 1150) return false;
    el.style.visibility = "hidden";
    for (y = r.top + 4; ok && y < r.bottom; y += 14) for (x = r.left + 4; ok && x < r.right; x += 22) ok = bare(document.elementFromPoint(x, y));
    el.style.visibility = was;
    return ok;
  }
  function room(h) {                                  // the height the band takes from the room (app.css, --start-band); 0 gives it back
    if (S.room === h) return;
    S.room = h;
    document.body.classList.toggle("has-start-band", h > 0);
    document.body.style.setProperty("--start-band", h + "px");
    if (window.HeresyTrainStrip) window.HeresyTrainStrip.paint();   // the jobs' strip stands above it
  }
  window.addEventListener("resize", function () { S.spot = null; if (S.mode) paint(); });
  function row(st, name, detail, time, bar) {
    return '<li class="ss-step is-' + st + '"><span class="ss-mark" aria-hidden="true">' + (st === "done" ? "✓" : st === "failed" ? "✕" : "") + '</span><span class="ss-name">' + esc(tr(name)) + "</span>" +
      (detail ? '<span class="ss-what" translate="no">' + esc(detail) + "</span>" : "") + '<span class="ss-time mono">' + esc(time) + "</span>" +
      (bar == null ? "" : '<span class="ar-progress-bar js-bar"><i style="width:' + bar + '%"></i></span>') + "</li>";
  }
  function late(key, s) {
    var u = S.usual && S.usual.steps ? S.usual.steps[key] : null;
    return s > (u != null ? Math.max(15, 3 * u) : LATE_S[key] || 30);
  }
  function startView() {
    var d = S.d, out = { head: "", time: "", rows: [], say: "", bad: false, ok: false }, now = Date.now(), wait = (now - S.since) / 1000, cur = null;
    var names = function (x) { return (x.detail || "").replace(/^(\S+) ([\d.]+)G$/, function (_, n, g) { return n; }); };
    // HERESY 3601: the engine says it is up and this page has not reached it yet (some seconds after a start): the steps stay, not «not running»
    var joins = !!(d && d.state === "up" && !S.up && d.ready && d.now - d.ready < 45);
    if (d && d.steps && d.state !== "none" && !(d.state === "stopped") && !(d.state === "up" && !S.up && !joins)) {
      d.steps.forEach(function (x) { out.rows.push([x.state, (d.processor && ON_CPU[x.key]) || NAMES[x.key] || x.key, x.key === "engine" ? names(x) : "", secs(x.s), x.key]); if (x.state !== "done") cur = x; });
    }
    var l = d && d.lab && d.lab.at && d.begun && d.lab.at > d.begun - 60 ? d.lab : null;   // the lab began with this start, not days ago
    if (l && out.rows.length) out.rows.push(["done", NAMES.lab, "", secs(l.s), "lab"]);
    if (S.up && S.labDown) { out.rows.push(["now", NAMES.lab, "", secs((now - S.labDown) / 1000), "lab"]); cur = { key: "lab", s: (now - S.labDown) / 1000, state: "now" }; }
    if (joins) { out.head = "The engine is up, the page is joining it"; out.time = secs(d.took); }
    else if (!S.up && (!d || d.state === "none" || d.state === "stopped" || d.state === "up")) {
      out.head = d ? "The engine is not running" : "The Studio does not answer"; out.time = secs(wait);
      if (S.usual && wait < Math.max(60, 3 * S.usual.took)) out.say = tr("A start takes about {0} here.").replace("{0}", secs(S.usual.took)) + (d ? "" : " " + tr("Its steps show here when it is up."));
      else if (wait > 45) out.say = tr("It should have been up by now. On the Studio's computer, start it again") + (S.system === "linux" || !S.system ? ": systemctl --user start ruach-studio, " + tr("or") + " ./start.sh" : ": " + (S.system === "windows" ? "RuachStudio.exe" : "RuachStudio")) + (log() ? ". " + tr("Its log says why: {0}").replace("{0}", log()) : "");
      else out.say = tr("If it is being started, its steps show here in a moment.");
    } else if (d && d.state === "failed") {
      out.head = "The engine did not start"; out.bad = true; out.time = secs(d.steps.reduce(function (a, x) { return a + (x.s || 0); }, 0));
      var w = d.failed || "", m;
      if ((m = /^missing (.*)$/.exec(w))) out.say = tr("A file is not here: {0}. ./fetch-models.sh brings the models, ./build.sh the engine and the page (on Windows and a Mac, RuachStudio does both). Then start the Studio again.").replace("{0}", m[1]);
      else if ((m = /^port (\d+) is taken/.exec(w))) out.say = tr("Another program holds port {0}: close it, then start the Studio again.").replace("{0}", m[1]);
      else out.say = tr(log() ? "It ended at this step. Its log says why: {0}" : "It ended at this step. The last lines of its log say why.").replace("{0}", log());
    } else if (S.up && !S.labDown && d && d.state === "up") {
      out.head = "The engine is ready"; out.ok = true; out.time = secs(d.took);
    } else { out.head = S.up && S.labDown ? "The engine is ready, the lab is on its way" : "The engine starts"; out.time = secs(d && d.begun && !S.up ? Math.max(0, d.now - d.begun) : wait); }
    if (!out.say && cur && cur.state === "now" && late(cur.key, cur.s)) out.say = tr(cur.key === "lab" && !labLog() ? "The lab answers later than usual: the last lines of its log say why." : LATE[cur.key] || "").replace("{0}", labLog());
    out.cur = cur;
    return out;
  }
  function loadView() {
    var L = S.load, now = Date.now(), out = { head: "The model is read for the first song", time: secs((now - L.from) / 1000), rows: [], say: "", bad: false, ok: false };
    var pct = L.b ? Math.min(100, Math.round(100 * L.a / L.b)) : null, t = L.read != null ? L.read : ((L.failed ? L.last : now) - L.from) / 1000;
    out.rows.push([L.read != null ? "done" : L.failed ? "failed" : "now", "The model's file", L.file, tr("{0} of {1} GB").replace("{0}", gb(L.a)).replace("{1}", gb(L.b)) + " · " + secs(t), "read", L.read != null ? null : pct]);
    if (L.read != null) out.rows.push([L.notes != null ? "done" : L.failed ? "failed" : "now", L.half === "NAR" ? NAMES.device : "The first notes", "", secs(L.notes != null ? L.notes : (now - L.mid) / 1000), "notes"]);
    out.cur = out.rows.filter(function (r) { return r[0] !== "done"; }).map(function (r) { return { key: r[4], state: r[0] }; })[0] || null;
    if (L.failed) {
      out.bad = true; out.head = "The model did not load";
      out.say = tr("The engine said: {0}").replace("{0}", L.failed) + " " + tr("If the card is short of room, let go what else runs on it, or take a smaller copy of the model in Engine → Models and LoRAs.");
      out.pack = "backbone";
    } else if (L.notes != null) { out.ok = true; out.head = "The model is here"; out.time = secs(L.read + L.notes); }
    else if (L.read == null && now - L.from > 60000) out.say = tr("The disk reads slowly. The next song finds the model on the card or in the computer's memory and begins sooner.");
    return out;
  }
  function paint() {
    var el = $("startStrip");
    if (S.mode === "load" && !S.load) S.mode = "";
    if (!S.mode) { if (el) el.hidden = true; room(0); return; }
    if (S.press) return;
    el = box();
    if (S.mode === "start" && !S.up && Date.now() - S.since < 1200) return;            // a blink is not a start
    var v = S.mode === "load" ? loadView() : startView(), fo = folded() && !v.bad, bar = $("playbar"), jobs = $("jobStrip");
    var cur = v.rows.filter(function (r) { return r[0] !== "done"; })[0];
    var head = '<div class="js-head"><span class="ss-dot" aria-hidden="true"></span><b>' + esc(tr(v.head)) + "</b>" +
      '<span class="js-name">' + (fo && cur ? esc(tr(cur[1]) + (cur[3] ? " · " + cur[3] : "")) : "") + '</span><span class="js-time mono">' + esc(v.time) + "</span></div>";
    var acts = '<span class="ss-acts"><button type="button" class="js-fold" aria-expanded="' + !fo + '" aria-label="' + esc(tr(fo ? "Unfold" : "Fold")) + '" data-tip="' + esc(tr(fo ? "Unfold" : "Fold")) + '">' + (fo ? "▴" : "▾") + "</button>" +
      '<button type="button" class="ss-shut" aria-label="' + esc(tr("Hide")) + '" data-tip="' + esc(tr("Hide")) + '">✕</button></span>';
    var html = head + acts + (fo ? "" : (v.rows.length ? '<ol class="ss-steps">' + v.rows.map(function (r) { return row(r[0], r[1], r[2], r[3], r[5]); }).join("") + "</ol>" : "")) +
      (v.say && !(fo && !v.bad) ? '<p class="ss-say">' + esc(v.say) + (v.pack ? ' <button type="button" class="btn ghost small" data-pack="' + v.pack + '">Engine → Models</button>' : "") + "</p>" : "");
    var body = el.querySelector(".ss-body");
    if (S.html !== html || !body.firstChild) {
      var held = document.activeElement && body.contains(document.activeElement) ? document.activeElement.className : "";
      S.html = html; body.innerHTML = html;
      if (held) { var h = body.querySelector("." + held.split(" ")[0]); if (h) h.focus(); }
    }
    el.classList.toggle("is-folded", fo); el.classList.toggle("is-bad", v.bad); el.classList.toggle("is-ok", v.ok); el.classList.toggle("is-load", S.mode === "load");
    el.hidden = false;
    // looked for anew when the strip is another one, taller than when its place was found, in another room or another window
    var tab = document.body.dataset.tab + "|" + fo + "|" + !!document.querySelector("#view-engine:not(.is-hidden)") + !!(jobs && !jobs.hidden), foot = function () {
      var br = bar ? bar.getBoundingClientRect() : null;
      return br && br.height ? Math.max(0, window.innerHeight - br.top) : 0;
    };
    if (!S.spot || S.spot.tab !== tab || el.offsetHeight > S.spot.h) {
      el.classList.remove("is-band"); room(0);
      var jb = jobs && !jobs.hidden ? jobs.getBoundingClientRect() : null, me;
      el.style.bottom = Math.round(foot() + 10) + "px"; me = el.getBoundingClientRect();
      S.spot = { tab: tab, h: me.height, band: !free(el) || !!(jb && jb.left < me.right && me.left < jb.right && jb.top < me.bottom) };
      el.classList.toggle("is-band", S.spot.band);
      if (S.spot.band) S.spot.h = el.offsetHeight;
    }
    if (S.spot.band) { el.style.bottom = Math.round(foot()) + "px"; room(el.offsetHeight); }
    var says = tr(v.head) + (cur ? ". " + tr(cur[1]) : "") + (v.bad && v.say ? ". " + v.say : "");   // told to a reader at a new step, never each second
    if (says !== S.says) { S.says = says; el.querySelector(".ss-live").textContent = says; }
  }
  document.addEventListener("pointermove", function (e) {   // read by the pointer, it does not go away from under it
    if (!S.mode) return;
    var el = $("startStrip"), r = el && !el.hidden ? el.getBoundingClientRect() : null;
    S.over = !!r && e.clientX >= r.left && e.clientX <= r.right && e.clientY >= r.top && e.clientY <= r.bottom;
  }, { passive: true });

  // a page opened while the start is still going, or right after it: its steps; a start long over says nothing
  function begin() {
    if (S.asked) return;
    S.asked = true;
    ask().then(function (d) {
      keep(d);
      var seen = ""; try { seen = sessionStorage.getItem(SEEN) || ""; } catch (e) { /* private */ }
      if (S.mode || !(d.state === "up" && d.ready && d.now - d.ready < 45) || seen === String(d.begun)) return;
      S.up = true; S.since = d.begun * 1000; S.d = d; show("start"); done(); paint();
    }, function (e) {
      if (e.status !== 502 || S.mode) return;          // the engine is here and its lab is not yet
      S.labDown = Date.now(); S.since = Date.now(); S.up = true; show("start");
      S.timer = setTimeout(tick, 1000);
    });
  }
  window.HeresyStart = { online: online, dropped: dropped, line: line, begin: begin, paint: paint, band: function () { return S.room; },
                         state: function () { return { mode: S.mode, up: S.up, d: S.d, load: S.load, loads: S.loads, usual: S.usual, job: S.job, band: S.room, beats: !!S.beat }; } };
})();
