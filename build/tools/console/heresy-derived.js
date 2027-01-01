// HERESY 1021: what is made from a take — stems now, remasters and upscales next — as a tree
// under it, in the Refiner. heresy-lab keeps each derived thing in outputs/TAKE/derived/ID/ with a
// manifest.json (kind, models, files, when), so deleting the take deletes its children.
// Every file in the tree can be played, laid over the take in the spectrum, and given to
// the lyrics check (a vocal stem is what Whisper hears best).
(function () {
  "use strict";

  var state = { take: null, list: [], running: [], token: 0, hooks: null, lit: "", innerOpen: {} };   // HERESY 3164: innerOpen, a chain's links shown
  function $(id) { return document.getElementById(id); }
  function esc(s) { return String(s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function clock(t) { var m = Math.floor(t / 60), s = Math.floor(t % 60); return m + ":" + (s < 10 ? "0" : "") + s; }
  // HERESY 2296: a flag's time to the millisecond, «0:11.347» (clock() floored it: a flag set at 11.8 s stood at 11.0, before the click)
  function clockMs(t) { var q = Math.max(0, Math.round((+t || 0) * 1000)), m = Math.floor(q / 60000), s = Math.floor(q % 60000 / 1000), r = q % 1000; return m + ":" + (s < 10 ? "0" : "") + s + "." + (r < 10 ? "00" : r < 100 ? "0" : "") + r; }
  // HERESY 1061: from the engine itself (native Range); the lab proxy failed on big files and on seeks
  // HERESY 1484: a step's report (read, not played)
  function isText(f) { return f.kind === "text" || /\.(txt|json|md|csv)$/i.test(f.file || f.path || ""); }
  function isImage(f) { return f.kind === "image" || /\.(png|jpe?g|webp|svg)$/i.test(f.file || f.path || ""); }   // HERESY 1557: a step's picture
  function isMidi(f) { return f.kind === "midi" || /\.midi?$/i.test(f.file || f.path || ""); }   // HERESY 1834: a MIDI set's file: downloaded, not played
  // HERESY 1489: a download signed on the way when Content Credentials are on (app.js holds the switch)
  function signed(url, fmt, take, path) { return window.HeresyC2pa ? window.HeresyC2pa.url(url, fmt, take, path) : url; }
  function fileUrl(name, path) { return "/library/file?name=" + encodeURIComponent(name) + "&path=" + encodeURIComponent(path); }
  var KIND = { stems: "Stems", remaster: "Remaster", upscale: "Upscale", debuzz: "Debuzz", daw: "DAW mix", gate: "Digital Gateway", midi: "Sound to MIDI", bounce: "Bounce in place", "midi-lanes": "MIDI lanes", "audio-lane": "Audio lane", "return": "Stem from another DAW", resing: "Re-sung stretch" };   // resing: DAW Ф2·02 (3171)   // DAW Ф5 · 07   // HERESY 3118; 3123   // HERESY 2316   // HERESY 1471; 1547; 1834
  // HERESY 1834: a MIDI set in a line: its size, its notes, its instruments by how many notes each played
  function midiSummary(m) {
    var size = tt(m.size === "large" ? "Large" : m.size === "medium" ? "Medium" : "Small");
    return [size, tt("{0} notes").replace("{0}", m.notes || 0)].concat((m.instruments || []).slice().sort(function (a, b) { return b.notes - a.notes; }).slice(0, 5)
      .map(function (i) { return String(i.label).replace(/_/g, " ") + " " + i.notes; })).join(" · ");
  }
  // HERESY 1471: a DAW mix in a line: its set, its loudness, the stems it played in another version
  function dawSummary(m) {
    var l = m.loudness || {}, v = m.versions || {}, other = Object.keys(v).filter(function (k) { return !/^derived\/stems-/.test(v[k]); });
    return ["from " + String(m.source || "").replace("derived/", "")].concat(l.integrated_lufs != null ? [l.integrated_lufs + " LUFS, " + l.true_peak_dbtp + " dBTP"] : [])
      .concat(other.length ? [other.join(", ") + " in another version"] : []).concat(m.lowered_db ? ["lowered " + m.lowered_db + " dB"] : []).join(", ");
  }
  function kindName(m) { return m.kind === "plugin" ? (m.label || "Plugin") : KIND[m.kind] || m.kind; }   // HERESY 1460: a plugin's step names itself (1553: the Studio's own translated)
  function pluginSummary(m) {
    var p = m.params || {}, from = m.source && m.source !== "the take" ? "from " + String(m.source).replace("derived/", "") : "from the take";
    return [from].concat(Object.keys(p).map(function (k) { return k + " " + (p[k] === true ? "on" : p[k] === false ? "off" : p[k]); })).join(", ");
  }
  var MODE = { vocals: "vocals + instrumental", four: "four stems", six: "six stems", eight: "eight stems", own: "your own stems" };   // HERESY 1462, 1463; own: brought by the user (3576)
  function title(f) {                                 // HERESY 1463: a stem's proper title (Lead Vocal, Backing Vocals…) where the lab gives one
    var m = !f.title && /^re-sung ([A-Z]) \u00b7 (\S+)$/.exec(String(f.name || ""));   // a re-sung stretch's stem (daw_resing), in the page's language
    return m ? tt("re-sung {0} · {1}").replace("{0}", m[1]).replace("{1}", m[2]) : f.title || f.name;
  }
  // HERESY 1169: a set of stems split from a file of the tree (the chain splits the debuzzed or upscaled take) says which
  function fromWhat(src) {
    var dir = String(src || "").replace(/^derived\//, "").split("/")[0];
    var m = /^(debuzz|upscale)-([a-z0-9]+)-\d{8}-(\d\d)(\d\d)/.exec(dir);
    return !m ? dir : (m[1] === "debuzz" ? "debuzzed " + m[2] + " %" : "upscaled, " + m[2]) + " \u00b7 " + m[3] + ":" + m[4];
  }
  function stemsFrom(m) { return m.kind === "stems" && m.source && m.source !== "the take" ? ", from " + fromWhat(m.source) : ""; }

  function say(text, bad, pack) {
    var el = $("derivedState"), W = window.HeresyWeights;
    if (pack && W && W.packSay) W.packSay(el, text, pack);   // HERESY 3329: a split refused for a part not here, with the button to its row
    else { el.textContent = text || ""; delete el.dataset.pack; delete el.dataset.packSaid; }
    el.classList.toggle("is-bad", !!bad);
  }
  // HERESY 3329: the part a split was refused for, by the lab's own words (lab/lab.py: STEMS_MISSING, the stems' models; STEMS_ENGINES_MISSING
  // and STEMS_BASE_MISSING, the Stemmer engines), for the button to its row in Engine → Models and LoRAs; "" for any other refusal
  function stemPack(msg) {
    msg = String(msg || "");
    return msg.indexOf("(Stemmer engines, ") >= 0 ? "stemmers" : msg.indexOf("The stems' models are not whole in this Studio") >= 0 ? "stems" : "";
  }

  // every playable file of the shown take: [{name, source, url, label, kind}]
  function files() {
    var take = state.take, out = [];
    if (!take) return out;
    state.list.forEach(function (m) {
      (m.files || []).forEach(function (f) {
        if (isText(f) || isImage(f) || isMidi(f)) return;   // HERESY 1484: a report is no source (1557: nor a picture; 1834: nor MIDI)
        out.push({ name: take.name, source: f.path, url: fileUrl(take.name, f.path), kind: m.kind,
                   step: m.kind === "plugin" ? "plugin:" + m.plugin + ":" + m.step : undefined,   // HERESY 1460
                   label: "↳ " + title(f) + " (" + kindName(m) + (m.mode ? ", " + (MODE[m.mode] || m.mode) : "") + stemsFrom(m) + ")" });
      });
    });
    return out;
  }

  // a remaster's settings in a line: where from, preset, the steps on, loudness in -> out (HERESY 1022)
  function summary(m) {
    var s = m.settings || {}, from = m.source && m.source !== "the take" ? String(m.source).replace("derived/", "") : "";
    var parts = [from ? "from " + from : "from the take"];
    if (from) parts.push(s.preset || "balanced");
    if (s.cleanup !== false) parts.push("cleanup");
    if (s.fade) parts.push("fade " + s.fade + " s");
    if (s.deess) parts.push("de-ess " + (s.deess_mode || "subtle"));
    parts.push(s.hz432 === false ? "440 Hz" : "432 Hz");
    if (s.loudnorm !== false) parts.push((s.lufs || -14) + " LUFS");
    if (m.lufs_in != null && m.lufs_out != null) parts.push("measured " + m.lufs_in + " → " + m.lufs_out + " LUFS");
    return parts.join(", ");
  }

  // HERESY 1547: the gateway in a line: its character and drive, what it adds to a −12 dBFS tone, its loudness
  var GATE_CH = { tape: "tape", console: "console", tube: "tube", transformer: "transformer", vinyl: "vinyl" };
  function gateSummary(m) {
    var s = m.settings || {}, r = m.measure || {}, h = r.harmonics || {}, parts = ["from " + String(m.source || "the take").replace("derived/", "")];
    parts.push((GATE_CH[m.character] || m.character) + (m.character === "tape" ? " " + s.speed + " ips" : "") + ", drive " + s.drive_db + " dB" + (s.mix < 1 ? ", " + Math.round(s.mix * 100) + " % in parallel" : ""));
    if (h.h2_db != null) parts.push("2nd " + h.h2_db + " dB, 3rd " + h.h3_db + " dB at −12 dBFS");
    if (r.lufs_out != null) parts.push(r.lufs_out + " LUFS" + (s.level === "came" ? " as it came" : "") + (r.lowered_db ? ", lowered " + r.lowered_db + " dB to −0.3 dBTP" : ""));
    return parts.join(" · ");
  }
  // HERESY 1030: the frame ripple in and out, against the controls
  function debuzzSummary(m) {
    var r = m.measure || {}, b = r.before || {}, a = r.after || {};
    var from = "from " + String(m.source || "the take").replace("derived/", "") + ", " + Math.round((m.strength || 0) * 100) + " %";
    if (!r.found) return from + " · no frame ripple found (" + (b.frame || 0).toFixed(1) + " % at 1920 against " + (b.control || 0).toFixed(1) + " % by chance)";
    return from + " · ripple " + b.frame.toFixed(1) + " % → " + a.frame.toFixed(1) + " % (by chance " + b.control.toFixed(1) + " %)";
  }

  // HERESY 1487 (Viktor 15.10.2026: the tree's players as the compare window's: our own wave, its top half, the lower half on
  // hover): a play button, the wave (the played part lit, a click seeks); the row's own <audio>, hidden, sounds it (1476 hands over)
  function player(url, peaksUrl, secsOf) {             // HERESY 2232: secsOf, the take whose sections its wave shows (the original's row)
    return '<span class="dv-player" data-dv-peaks="' + esc(peaksUrl) + '"' + (secsOf ? ' data-dv-secs="' + esc(secsOf) + '"' : "") + '><button type="button" class="dv-play" aria-label="Play"></button>' +
      '<canvas class="dv-wave" role="slider" aria-label="Position"></canvas><audio preload="none" src="' + esc(url) + '"></audio></span>';
  }
  var PEAKS = {};
  function playIcon(n) { return window.HeresyIcons && window.HeresyIcons.ui ? window.HeresyIcons.ui(n) : (n === "pause" ? "\u275a\u275a" : "\u25b6"); }
  // HERESY 1513 (Viktor 16.10.2026: «в равномерную ширину оформи все волны, чтобы они не бегали вправо-влево»): the buttons' column as wide as
  // the widest set of them, the names' column narrowed by each row's own indent: every wave starts and ends where the others do
  function alignTree(host) {
    if (!host || !host.offsetWidth) return;
    var rows = host.querySelectorAll(".dv-node:not(.is-text)"), acts = 0, hr = host.getBoundingClientRect();
    host.style.removeProperty("--dv-acts");
    Array.prototype.forEach.call(rows, function (r) { var a = r.querySelector(".dv-acts"); if (a) acts = Math.max(acts, a.scrollWidth); });
    host.style.setProperty("--dv-acts", Math.ceil(acts) + "px");
    host.style.setProperty("--dv-name", Math.round(Math.max(220, Math.min(440, hr.width * 0.26))) + "px");
    Array.prototype.forEach.call(rows, function (r) { r.style.setProperty("--dv-off", Math.max(0, Math.round(r.getBoundingClientRect().left - hr.left)) + "px"); });
  }
  window.addEventListener("resize", function () { var h = $("derivedTree"); if (h) alignTree(h); });
  if (window.ResizeObserver) setTimeout(function () { var h = $("derivedTree"); if (h) new ResizeObserver(function () { alignTree(h); }).observe(h); }, 0);
  function initPlayers(host) {
    var io = window.IntersectionObserver ? new IntersectionObserver(function (es) {
      es.forEach(function (e) { if (e.isIntersecting) { io.unobserve(e.target); loadPeaks(e.target); } });
    }) : null;
    Array.prototype.forEach.call(host.querySelectorAll(".dv-player"), function (el) {
      var a = el.querySelector("audio"), btn = el.querySelector(".dv-play"), cv = el.querySelector(".dv-wave");
      var draw = function () { drawPlayer(el); };
      var mark = function () {
        btn.innerHTML = playIcon(a.paused ? "play" : "pause");
        btn.setAttribute("aria-label", a.paused ? "Play" : "Pause");
        el.classList.toggle("is-playing", !a.paused);
        draw();
      };
      mark();
      btn.addEventListener("click", function () { if (a.paused) a.play().catch(function () {}); else a.pause(); });
      ["play", "pause", "ended"].forEach(function (k) { a.addEventListener(k, mark); });
      a.addEventListener("timeupdate", draw);
      a.addEventListener("loadedmetadata", draw);
      el.addEventListener("mouseenter", function () { el.classList.add("is-hover"); draw(); });
      el.addEventListener("mouseleave", function () { el.classList.remove("is-hover"); el._hover = null; draw(); });
      // HERESY 2260: where the pointer is on the wave, for its time and the whole name of its section (a name cut short on the wave reads whole here)
      cv.addEventListener("mousemove", function (ev) { var r = cv.getBoundingClientRect(); el._hover = Math.max(0, Math.min(1, (ev.clientX - r.left) / (r.width || 1))); draw(); });
      cv.addEventListener("click", function (ev) {
        var r = cv.getBoundingClientRect(), f = Math.max(0, Math.min(1, (ev.clientX - r.left) / (r.width || 1)));
        var go = function () {
          if (!(isFinite(a.duration) && a.duration > 0)) return;
          var t = f * a.duration, near = el._secList && state.hooks.sectionNear ? state.hooks.sectionNear(el._secList, t, a.duration, r.width) : null;   // HERESY 2232: by a line, its start
          a.currentTime = near ? near.t : t; draw();
        };
        if (isFinite(a.duration) && a.duration > 0) go(); else { a.preload = "metadata"; a.addEventListener("loadedmetadata", go, { once: true }); a.load(); }
      });
      if (io) io.observe(el); else loadPeaks(el);
      if (el.dataset.dvSecs) loadSections(el);
    });
  }
  // HERESY 2232 (TODO.md, from SUNO v6: «The same over the take's own waveform in the room»): the take's sections over the original's wave in the
  // Refiner, from app.js (the player's placing, its painter, its click by a line); asked once a take, again when the player places them anew or its ear is turned
  var SECS = {};
  function loadSections(el) {
    var name = el.dataset.dvSecs, h = state.hooks, cv = el.querySelector(".dv-wave");
    if (!h.sections || !h.paintSections) return;
    var put = function (list) { el._secList = list; drawPlayer(el); };
    if (Array.isArray(SECS[name])) return put(SECS[name]);
    (SECS[name] = SECS[name] || h.sections(name).then(function (list) { SECS[name] = list || []; return SECS[name]; }, function (e) { delete SECS[name]; throw e; }))
      .then(function (list) { if (el.isConnected) { cv.removeAttribute("data-tip"); put(list); } }, function (e) {
        // said on the wave itself: a wave without lines because they could not be read is not a take without sections
        if (el.isConnected) cv.setAttribute("data-tip", tt("The take's sections could not be read for this wave: {0}").replace("{0}", tt((e && e.message) || String(e))));
      });
  }
  window.addEventListener("heresy-sections", function (e) {
    var name = e.detail && e.detail.name;
    if (name) delete SECS[name]; else SECS = {};
    Array.prototype.forEach.call(document.querySelectorAll(".dv-player[data-dv-secs]"), function (el) { if (!name || el.dataset.dvSecs === name) loadSections(el); });   // the tree and a node window's Output
  });
  // HERESY 2997 (Viktor 25.11.2026: «Наша waveform в плеерах не похожа на стерео волну»): a wave's two channels (its peaks' "channels", each as long
  // as its peaks), the left drawn above the middle and the right below; null for one channel or none known: mirrored as before
  function twoOf(p) { var c = p && p.channels; return Array.isArray(c) && c.length === 2 && (c[0] || []).length === p.peaks.length && (c[1] || []).length === p.peaks.length ? c : null; }
  function loadPeaks(el) {
    var u = el.dataset.dvPeaks;
    if (!u) return;
    if (PEAKS[u]) { el._peaks = PEAKS[u].peaks; el._two = twoOf(PEAKS[u]); el._secs = PEAKS[u].seconds; return drawPlayer(el); }
    fetch(u).then(function (r) { return r.ok ? r.json() : null; }).then(function (p) {
      if (!p || !p.peaks || !p.peaks.length) return;
      PEAKS[u] = p; el._peaks = p.peaks; el._two = twoOf(p); el._secs = p.seconds; drawPlayer(el);
      var take = /^\/library\/peaks\?name=([^&]+)$/.exec(u);   // HERESY 2997: a take's wave with no channels yet: the lab adds them, drawn again
      if (!el._two && take && window.ruachPeakChannels) window.ruachPeakChannels(decodeURIComponent(take[1]), p).then(function (q) {
        if (!twoOf(q)) return;
        PEAKS[u] = q;
        Array.prototype.forEach.call(document.querySelectorAll(".dv-player"), function (o) { if (o.dataset.dvPeaks === u && o._peaks) { o._two = twoOf(q); drawPlayer(o); } });
      });
    }).catch(function () { /* no wave: the line stays */ });
  }
  // HERESY 2260 (Viktor 08.11.2026: «ДА, по возможности»): the names on a 38 px wave, larger (10.5 px against 9) in one row, nearly opaque on a
  // firmer ground; a name with no room is cut with «…» as before, and the pointer says it whole with its time
  function ROOM_MARKS(el) { return { size: 10.5, rows: 1, ink: 0.94, back: 0.9, at: el._hover }; }
  // HERESY 2260: a stem's or a remaster's wave carries the take's sections when it keeps the take's own time (its length the take's, within half a
  // second or a hundredth), the lines and names where the original's wave has them; a file of another length, or of no known length, stays bare
  function secsFor(m, f, take) {
    var a = +f.seconds || 0, b = +take.seconds || 0;
    return (m.kind === "stems" || m.kind === "remaster") && a > 0 && b > 0 && Math.abs(a - b) <= Math.max(0.5, b * 0.01) ? take.name : "";
  }
  function drawPlayer(el) {
    var cv = el.querySelector(".dv-wave"), a = el.querySelector("audio");
    var w = cv.clientWidth, h = cv.clientHeight, dpr = window.devicePixelRatio || 1;
    if (!w || !h) return;
    if (cv.width !== Math.round(w * dpr) || cv.height !== Math.round(h * dpr)) { cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr); }
    var ctx = cv.getContext("2d"), css = getComputedStyle(el), lit = css.getPropertyValue("--amber").trim() || "#d9a441", dim = css.getPropertyValue("--dim").trim() || "#888";
    var d = isFinite(a.duration) && a.duration > 0 ? a.duration : (el._secs || 0), at = d ? Math.min(1, (a.currentTime || 0) / d) : 0;
    var base = h / 2, p = el._peaks;                 // HERESY 1491: the whole wave about its middle, always
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, w, h);
    if (!p) { ctx.fillStyle = dim; ctx.fillRect(0, base - 0.5, w, 1); ctx.fillStyle = lit; ctx.fillRect(0, base - 1, w * at, 2); if (window.ruachCrease) window.ruachCrease(ctx, cv, false); return; }
    var max = 0, k;
    for (k = 0; k < p.length; k++) if (p[k] > max) max = p[k];
    var amp = (base - 1) / (max || 1), bw = w / p.length, two = el._two;   // HERESY 2997: the left above the middle, the right below
    var pan = two && window.ruachPan ? window.ruachPan.of(two, p.length, el) : null;   // HERESY 3011: each stretch tinted by its pan
    for (k = 0; k < p.length; k++) {
      var x = k * bw, v = Math.max(0.5, (two ? two[0][k] : p[k]) * amp), vd = Math.max(0.5, (two ? two[1][k] : p[k]) * amp), c0 = (k + 0.5) / p.length <= at ? lit : dim;
      ctx.fillStyle = pan && (pan[k] > 0.02 || pan[k] < -0.02) ? window.ruachPan.mix(ctx, c0, pan[k]) : c0;
      ctx.fillRect(x, base - v, Math.max(1, bw - 0.5), v + vd);
    }
    if (window.ruachCrease) window.ruachCrease(ctx, cv, !!two);   // HERESY 3133: the stereo's zero, the player's crease
    if (el._secList && el._secList.length && d && state.hooks.paintSections) state.hooks.paintSections(ctx, el._secList, d, w, h, ROOM_MARKS(el));   // HERESY 2232: the player's painter; 2260: at the room's measure
  }

  // HERESY 1486 (Viktor 15.10.2026: «"Сделано из этого семпла" хаотично»): the branches in the chain's order, each under the branch
  // its source lies in (derived/<id>/…), deeper by one; siblings keep the lab's order (the newest first); a branch whose source is
  // gone stands at the top
  // HERESY 3164 (the DAW follow-ups of 02.12.2026, 3122's open question «fold the chain's inner branches under the final version»): an insert's chain
  // renders each of its links as a branch of the tree (3122), and only the last is the lane's version (daw.py's inner: the others never are). The tree
  // draws that last one where the chain began, its links folded under it behind one button that opens them, each still a branch of its own (played,
  // compared, deleted). A chain stopped before its last link, or one whose inner link was taken further by hand, is drawn as it was
  function folds(list) {
    var by = {}, out = {};
    list.forEach(function (m) { var ins = m && m.insert; if (ins && typeof ins === "object" && ins.id) (by[ins.id] = by[ins.id] || []).push(m); });
    Object.keys(by).forEach(function (id) {
      var g = by[id], fin = g.filter(function (m) { return m.insert.final; })[0], inner = g.filter(function (m) { return !m.insert.final; }), mine = {};
      if (!fin || !inner.length) return;
      g.forEach(function (m) { mine[m.id] = true; });
      var further = list.some(function (m) { var p = /^derived\/([^/]+)/.exec(String(m.source || "")); return !mine[m.id] && !!p && inner.some(function (x) { return x.id === p[1]; }); });
      if (further) return;
      inner.sort(function (a, b) { return (+a.insert.link || 0) - (+b.insert.link || 0); });
      out[id] = { fin: fin, inner: inner };
    });
    return out;
  }
  // HERESY 3573 (A-101: a node's output and the tree stood in the order of the folders' names, the oldest first): when a branch was made, to the second by
  // the stamp its folder carries, else as its manifest says it (to the minute); the newest first wherever branches are listed
  function madeAt(m) {
    var s = /(\d{8})-(\d{6})(?:-(\d+))?$/.exec(String(m.id || ""));
    return s ? s[1] + s[2] + ("00" + (s[3] || "0")).slice(-3) : (String(m.created || "").replace(/\D/g, "") + "00000000000000").slice(0, 14) + "000";
  }
  function newestFirst(list) {
    return list.map(function (m, i) { return { m: m, k: madeAt(m), i: i }; }).sort(function (a, b) { return a.k < b.k ? 1 : a.k > b.k ? -1 : a.i - b.i; }).map(function (x) { return x.m; });
  }
  function chain(list) {
    list = newestFirst(list);
    var ids = {}, kids = {}, out = [], seen = {}, F = folds(list), hide = {}, finOf = {};
    Object.keys(F).forEach(function (id) { finOf[F[id].fin.id] = F[id]; F[id].inner.forEach(function (m) { hide[m.id] = F[id]; }); });   // HERESY 3164
    list.forEach(function (m) { ids[m.id] = true; });
    var upOf = function (m) { var p = /^derived\/([^/]+)/.exec(String(m.source || "")); return p && ids[p[1]] && p[1] !== m.id ? p[1] : ""; };
    list.forEach(function (m) {
      if (hide[m.id]) return;                         // HERESY 3164: a link inside a chain, drawn under its last
      var up = finOf[m.id] ? upOf(finOf[m.id].inner[0]) : upOf(m);   // the chain's last where the chain began
      if (hide[up]) up = hide[up].fin.id;
      (kids[up] = kids[up] || []).push(m);
    });
    (function walk(up, depth) {
      (kids[up] || []).forEach(function (m) { if (seen[m.id]) return; seen[m.id] = true; out.push({ m: m, depth: depth, inner: finOf[m.id] ? finOf[m.id].inner : null }); walk(m.id, depth + 1); });
    })("", 0);
    return out;
  }

  // HERESY 1964: the original's row and one branch as the tree draws them, for the tree and for a node window's Output
  function origHtml(take) {
    var orig = "/library/listen?name=" + encodeURIComponent(take.name);
    return '<div class="dv-node dv-root dv-orig"><span class="dv-name"><span translate="no">' + esc(take.label || take.name) + '</span> <em class="dv-orig-tag">the original</em></span>' +
      '<span class="dv-meta mono">' + (take.seconds ? clock(take.seconds) : "") + "</span>" +
      player(orig, "/library/peaks?name=" + encodeURIComponent(take.name), take.name) +   // HERESY 1487; 2232: its sections over it
      '<span class="dv-acts"><button type="button" class="btn small primary dv-compare" data-dv-compare="0" data-tip="Every version of this take in one player: switch between them at the same second (1–9, Space)">Compare all</button>' +
      '<button type="button" class="btn ghost small dv-mon" data-dv-mon="' + esc("") + '" aria-pressed="false" data-tip="Play it through Forge\'s monitor (Audio I/O), from where its player stands; again to stop. The browser plays as before">On Forge</button>' +   // HERESY 1548
      '<a class="btn ghost small" href="' + esc(signed("/library/flac?name=" + encodeURIComponent(take.name), "flac", take)) + '" download="' + esc((take.label || take.name) + ".flac") + '">FLAC</a></span></div>';   // HERESY 1489; 1513: its buttons one column
  }
  function branchHtml(c, take) {
    var h = "";
    var m = c.m;
    h += '<div class="dv-group' + (c.link ? " dv-inlink" : "") + '" data-dv-id="' + esc(m.id || "") + '" data-kind="' + esc(m.kind || "") + '"' +   // HERESY 3164: a chain's link, unfolded
      (c.depth ? ' data-depth="' + c.depth + '" style="--dv-depth:' + c.depth + '"' : "") + '><div class="dv-group-head">' +
      (c.link ? '<span class="dv-link-of mono">' + esc(tt("link {0} of {1}").replace("{0}", m.insert.link || "?").replace("{1}", m.insert.of || "?")) + "</span> " : "") + "<strong" + (m.kind === "plugin" && !m.builtin ? ' translate="no"' : "") + ">" + esc(kindName(m)) + "</strong>" +
      (m.kind === "plugin" ? '<span translate="no"> · ' + esc(pluginSummary(m)) + "</span>" : "") +
      (m.kind === "plugin" && m.summary ? '<span class="dv-say" translate="no"> · ' + esc(m.summary) + "</span>" : "") +   // HERESY 1484
      (m.mode ? " · " + esc(MODE[m.mode] || m.mode) : "") + (engNames(m) ? '<span class="dv-eng" translate="no"> · ' + esc(engNames(m)) + "</span>" : "") +   // HERESY 3085
      esc(stemsFrom(m).replace(", from", " · from")) + (m.kind === "remaster" ? " · " + esc(summary(m)) : "") +
      (m.kind === "debuzz" ? " · " + esc(debuzzSummary(m)) : "") +
      (m.kind === "gate" ? " · " + esc(gateSummary(m)) : "") +   // HERESY 1547
      (m.kind === "midi" ? ' · <span translate="no">' + esc(midiSummary(m)) + "</span>" : "") +   // HERESY 1834
      (m.kind === "daw" ? " · " + esc(dawSummary(m)) : "") +   // HERESY 1471
      (m.kind === "upscale" ? " · from " + esc(String(m.source || "the take").replace("derived/", "")) + ", above " + Math.round((m.cutoff_hz || 0) / 1000) + " kHz" + (m.keep_low ? ", original kept below" : "") : "") +
      '<span class="dv-meta">' + esc((m.models || []).map(function (x) { return m.mode === "own" ? tt(x) : x; }).join(" + ")) + " · " + esc(m.created || "") + (m.took ? " · " + Math.round(m.took) + " s" : "") + "</span>" +
      (m.kind === "plugin" && m.plugin === "ruach" && m.step === "match" && m.measure && (m.measure.bands || []).length ?   // HERESY 1558
        '<button type="button" class="btn ghost small" data-dv-eq="' + esc(m.id || "") + '" data-tip="Put the match\'s bands on the DAW\'s master EQ, to hear the match live on the mix in hand">Onto the DAW\'s master</button>' : "") +
      (c.inner ? '<button type="button" class="btn ghost small dv-inner" data-dv-inner="' + esc(m.insert.id) + '" aria-expanded="' + !!state.innerOpen[m.insert.id] + '" data-tip="' +   // HERESY 3164
        esc(tt("The chain «{0}» rendered each of its links as a branch; the lane plays this one, the last. Open them to hear each link").replace("{0}", m.insert.label || (m.insert.links || []).join(" \u2192 "))) + '">' +
        esc(tt("Its chain's links ({0})").replace("{0}", c.inner.length)) + (state.innerOpen[m.insert.id] ? " \u25be" : " \u25b8") + "</button>" : "") +
      '<button type="button" class="btn ghost small dv-del" data-dv-del="' + esc(m.id || "") + '" data-tip="Into this take\'s trash, from where it comes back">Delete</button></div>';   // HERESY 1527
    (m.files || []).forEach(function (f) {
      var url = fileUrl(take.name, f.path);
      var nm = m.builtin ? '<span class="dv-name">↳ <span>' + esc(title(f)) + "</span></span>" : '<span class="dv-name" translate="no">↳ ' + esc(title(f)) + "</span>";   // HERESY 1557: the Studio's own in the page's words
      if (isImage(f)) {                               // HERESY 1557: a step's picture, looked at here, or its file
        h += '<div class="dv-node is-image">' + nm + '<button type="button" class="dv-pic" data-zoom-pic="' + esc(url) + '" data-zoom-title="' + esc(title(f)) + '"><img src="' + esc(url) + '" alt="" loading="lazy" /></button>' +
          '<a class="btn ghost small" translate="no" href="' + esc(url) + '" download="' + esc((take.label || take.name) + " - " + (f.file || title(f))) + '">' +
          esc(String(f.file || f.path).split(".").pop().toUpperCase()) + "</a></div>";
        return;
      }
      if (isMidi(f)) {                                // HERESY 1834: a MIDI file: downloaded (a DAW, the roll), not played here
        h += '<div class="dv-node is-midi">' + nm + '<a class="btn ghost small" translate="no" href="' + esc(url) + '" download="' + esc((take.label || take.name) + " · " + (m.size || "midi") + ".mid") + '">MIDI</a></div>';
        return;
      }
      if (isText(f)) {                                // HERESY 1484: a report: read here, or its file
        h += '<div class="dv-node is-text">' + nm +
          '<button type="button" class="btn ghost small" data-dv-read="' + esc(f.path) + '" data-dv-read-title="' + esc(title(f)) + '">Read</button>' +
          '<a class="btn ghost small" translate="no" href="' + esc(url) + '" download="' + esc((take.label || take.name) + " - " + (f.file || title(f))) + '">' +
          esc(String(f.file || f.path).split(".").pop().toUpperCase()) + "</a></div>";
        return;
      }
      h += '<div class="dv-node">' + nm + '<span class="dv-meta mono">' + (f.seconds ? clock(f.seconds) : "") + "</span>" +
        player(url, "/lab/peaks?name=" + encodeURIComponent(take.name) + "&path=" + encodeURIComponent(f.path) + "&n=400", secsFor(m, f, take)) +   // HERESY 1487; 2260: the take's sections
        '<span class="dv-acts"><button type="button" class="btn ghost small" data-dv-compare-path="' + esc(f.path) + '" data-tip="Compare it with the original and every other version, at the same second">Compare</button>' +
        '<button type="button" class="btn ghost small" data-dv-spectrum="' + esc(f.path) + '" data-tip="Lay this file over the take in the spectrum">Spectrum</button>' +
        (window.HeresyPost && window.HeresyPost.has && window.HeresyPost.has("pl-ruach-reportPanel") ?   // HERESY 1557
          '<button type="button" class="btn ghost small" data-dv-report="' + esc(f.path) + '" data-tip="Measure this file against what it was made from: loudness, true peak, range, width, bands, the spectra at equal loudness; a page and a picture in the tree">Before / after</button>' : "") +
        '<button type="button" class="btn ghost small dv-mon" data-dv-mon="' + esc(f.path) + '" aria-pressed="false" data-tip="Play it through Forge\'s monitor (Audio I/O), from where its player stands; again to stop. The browser plays as before">On Forge</button>' +   // HERESY 1548
        (/vocal/i.test(f.name) ? '<button type="button" class="btn ghost small" data-dv-gloss="' + esc(f.path) + '" data-tip="Whisper on this file against the lyrics">Lyrics check</button>' : "") +
        '<a class="btn ghost small" href="' + esc(signed(url, String(f.file || f.path).split(".").pop().toLowerCase(), take, f.path)) + '" download="' + esc((take.label || take.name) + " - " + title(f) + ".flac") + '">FLAC</a></span></div>';   // HERESY 1489; 1513
    });
    h += "</div>";
    return h;
  }
  function paint() {
    var host = $("derivedTree"), take = state.take;
    if (!take) { host.innerHTML = '<p class="row-hint">Pick a take on the right.</p>'; return; }
    // HERESY 1138: the take itself is a node of the tree like its branches: it plays, it downloads, and it opens the
    // comparison of every version (the original first)
    var html = origHtml(take), list = state.list.filter(function (m) { return !(m.kind === "stems" && m.mode === "project"); });   // HERESY 3123: a project's own set, never drawn
    if (!list.length && !state.running.length) html += state.reading ? '<p class="row-hint dv-empty is-reading">Reading what was made from this take…</p>' : state.unread ? '<p class="row-hint dv-empty is-unread">What was made from this take could not be read: the lab\'s answer broke off or did not parse. Open the take again; if it stays, a branch\'s manifest.json is at fault (Engine → Server and log)</p>'   // HERESY 1576: not an empty that lies
      : '<p class="row-hint dv-empty">Nothing made from this take yet.</p>';
    // HERESY 1129: what runs now stands first: the tree grows upward, the newest on top
    state.running.forEach(function (j, i) {
      var failed = j.status === "failed", p = progress(j);
      html += '<div class="dv-group is-running' + (failed && !handOf(j) ? " is-failed" : "") + '" data-job="' + i + '" data-kind="' + esc(j.kind || "") + '"><div class="dv-group-head"><strong' + (j.kind === "plugin" && !j.builtin ? ' translate="no"' : "") + ">" + esc(kindName(j) || "Job") + "</strong>" +
        (j.mode ? " · " + esc(MODE[j.mode] || j.mode) : "") + '<span class="dv-meta">' + (failed ? failSay(j) : esc(p.say)) + "</span>" + (failed ? "" : stopOf(j)) + "</div>" +
        (failed ? "" : '<div class="job-bar' + (j.status === "queued" ? " is-queued" : "") + '"><i style="width:' + p.pct + '%"></i></div>') + "</div>";
    });
    chain(list).forEach(function (c) {
      html += branchHtml(c, take);                    // HERESY 1486: in the chain's order (1964: each branch drawn by branchHtml)
      if (c.inner && state.innerOpen[c.m.insert.id]) c.inner.forEach(function (x) { html += branchHtml({ m: x, depth: c.depth + 1, link: true }, take); });   // HERESY 3164
    });
    var bin = state.trash || [];                        // HERESY 1527: the take's trash, under its tree
    if (bin.length) {
      html += '<div class="dv-trash"><button type="button" class="btn ghost small" data-dv-trash="1" aria-expanded="' + !!state.trashOpen + '">' + esc(tt("Trash ({0})").replace("{0}", bin.length)) + "</button>" +
        (state.trashOpen ? bin.map(function (x) {
          var m = x.manifest || {};
          return '<div class="dv-trash-row"><span class="dv-name"><strong' + (m.kind === "plugin" && !m.builtin ? ' translate="no"' : "") + ">" + esc(kindName(m)) + "</strong>" + (m.mode ? " · " + esc(MODE[m.mode] || m.mode) : "") + (engNames(m) ? '<span translate="no"> · ' + esc(engNames(m)) + "</span>" : "") +
            '</span><span class="dv-meta">' + esc(m.created || "") + (x.with ? " · " + esc(tt("deleted with {0}").replace("{0}", x.with)) : "") + "</span>" +
            '<button type="button" class="btn ghost small" data-dv-back="' + esc(x.trash_id) + '">Bring back</button></div>';
        }).join("") + '<button type="button" class="btn ghost small danger dv-empty" data-dv-empty="1">Empty the trash</button>' : "") + "</div>";
    }
    host.innerHTML = html;
    alignTree(host);                                    // HERESY 1513: every wave from one x to one x
    initPlayers(host);                                  // HERESY 1487
    if (!state.lit) {                                   // the step open when the page loaded lights its branches too
      var open = document.querySelector("#postSteps .is-active[data-step-panel]");
      if (open) state.lit = STEP_KIND[open.dataset.stepPanel] || "";
    }
    host.dataset.lit = state.lit || "";
    paintLive();
    paintMade();
    window.dispatchEvent(new CustomEvent("heresy-derived", { detail: { name: take.name, files: files() } }));
  }

  // ---- HERESY 1060: progress, estimated: the lab says running or queued, not how far. The rates are
  // measured on Forge (seconds of work per second of audio); the bar stops at 95 % until the file lands.
  var RATE = { debuzz: 0.18, remaster: 0.12, upscale: 1.8, stems: 0.7, daw: 0.05, gate: 0.12 };   // 1547: 36–50 s for 6:37 at 4×   // HERESY 1471: 18 s for 6:37 of eight stems
  function progress(j) {
    var el = Math.max(0, Math.round(Date.now() / 1000 - (j.started || Date.now() / 1000)));
    if (j.kind === "midi" && j.status === "running" && j.progress != null)   // HERESY 1834: the program says how far: the real bar
      return { pct: Math.max(3, Math.round(j.progress * 100)), say: tt("{0} % · {1} notes").replace("{0}", Math.round(j.progress * 100)).replace("{1}", j.notes || 0) };
    var len = state.take && state.take.seconds || 0, rate = RATE[j.kind] * (j.kind === "stems" && j.mode === "four" ? 1.8 : j.kind === "stems" && j.mode === "six" ? 1.1 : j.kind === "stems" && j.mode === "eight" ? 2.1 : 1);   // 1462: six measured 0.75 s a second
    var clockS = function (s) { return s >= 60 ? Math.floor(s / 60) + ":" + ("0" + (s % 60)).slice(-2) : s + " s"; };
    if (j.status === "queued" && j.lamp)               // HERESY 2301: the analog gateway's line, one stream on the machine: the place and the time ahead
      return { pct: 3, say: tt("the lamp's queue: number {0}, about {1}").replace("{0}", j.lamp.position).replace("{1}", clockS(Math.max(0, Math.round(j.lamp.eta || 0)))) };
    if (j.status === "queued") return { pct: 3, say: "waiting for Forge\u2026 " + clockS(el) };
    if (!len || !rate) return { pct: 50, say: "running\u2026 " + clockS(el) };
    var est = Math.max(5, len * rate), pct = Math.min(95, Math.round(100 * el / est));
    return { pct: pct, say: clockS(el) + (el < est ? " \u00b7 about " + clockS(Math.round(est - el)) + " left" : " \u00b7 longer than usual") };
  }
  // HERESY 3573: a job that ended by a hand is «Stopped», no failure in red; one that lives has its Stop beside its words
  function handOf(j) { return j.status === "failed" && !!window.HeresyJobs && window.HeresyJobs.byHand(j.error); }
  function failSay(j) { return handOf(j) ? esc(tt("Stopped")) : "failed: " + esc(j.error || ""); }
  function stopOf(j) { return j.key && window.HeresyJobs ? " " + window.HeresyJobs.btn(j.key, j.stopping) : ""; }
  function liveKey(list) { return list.map(function (j) { return [j.key, j.status, j.error || "", !!j.stopping, window.HeresyJobs ? window.HeresyJobs.says(j.key) : ""].join("\u0001"); }).join("\u0002"); }
  function liveInto(host, list) {                     // built anew only when it says something else: a Stop replaced every second would lose its click
    var key = liveKey(list) + (window.RuachI18n && window.RuachI18n.lang ? window.RuachI18n.lang() : "");
    if (host._key !== key) { host._key = key; host.innerHTML = list.map(liveRow).join(""); return; }
    list.forEach(function (j, i) {
      var row = host.children[i], p = progress(j), say = row && row.querySelector(".dv-live-say"), bar = row && row.querySelector(".job-bar i");
      if (j.status === "failed" || !row) return;
      if (say && say._t !== p.say) { say._t = p.say; say.textContent = p.say; }
      if (bar) bar.style.width = p.pct + "%";
    });
  }
  // HERESY 1129: what runs, where the eye already is. The room's head (always in sight) names every job with its bar;
  // the step's own block carries its jobs at its top, its tab a beating dot; each step shows what it has made for the
  // take (a click finds it in the tree), and the step open lights its own branches in the tree. The floating card of
  // 1060 (it sat over the server log and the takes) is retired.
  var PANEL = { stems: "derivedPanel", remaster: "remasterPanel", upscale: "upscalePanel", debuzz: "debuzzPanel", gate: "gatePanel", midi: "midiPanel" };   // 1547; 1834
  var STEP_KIND = { derivedPanel: "stems", remasterPanel: "remaster", upscalePanel: "upscale", debuzzPanel: "debuzz", dawPanel: "daw", gatePanel: "gate", midiPanel: "midi" };   // 1471; 1547; 1834
  function slots(kind) {
    var p = $(PANEL[kind]), body = p && p.querySelector(".drawer-body");
    if (!body) return null;
    var live = body.querySelector(":scope > .dv-live"), made = body.querySelector(":scope > .dv-made");
    if (!live) { live = document.createElement("div"); live.className = "dv-live"; body.insertBefore(live, body.firstChild); }
    if (!made) { made = document.createElement("div"); made.className = "dv-made"; live.after(made); }
    return { live: live, made: made };
  }
  function liveRow(j) {
    var p = progress(j), failed = j.status === "failed";
    return '<div class="dv-live-row' + (failed && !handOf(j) ? " is-failed" : "") + '"><div class="dv-live-head"><b>' + esc(KIND[j.kind] || j.kind || "Job") + (j.mode ? " \u00b7 " + esc(MODE[j.mode] || j.mode) : "") + "</b>" +
      '<span class="dv-live-say">' + (failed ? failSay(j) : esc(p.say)) + "</span>" + (failed ? "" : stopOf(j)) + "</div>" +
      (failed ? "" : '<div class="job-bar' + (j.status === "queued" ? " is-queued" : "") + '"><i style="width:' + p.pct + '%"></i></div>') + "</div>";
  }
  function paintLive() {
    var head = $("postLive"), live = state.running.filter(function (j) { return j.status !== "failed"; });
    if (!head) {
      var ch = document.querySelector("#view-post .col-head");
      if (ch) { head = document.createElement("div"); head.id = "postLive"; head.className = "post-live"; ch.appendChild(head); }
    }
    if (head) { liveInto(head, live); head.hidden = !live.length; }
    Object.keys(PANEL).forEach(function (kind) {
      var s = slots(kind);
      if (!s) return;
      var mine = state.running.filter(function (j) { return j.kind === kind; });
      liveInto(s.live, mine);
      s.live.hidden = !mine.length;
      var tab = document.querySelector('#postSteps [data-step-panel="' + PANEL[kind] + '"]');
      if (tab) tab.classList.toggle("is-running", mine.some(function (j) { return j.status !== "failed"; }));
    });
    var old = document.getElementById("postJobs");
    if (old) old.remove();
  }
  function madeLabel(m) {
    var s = m.settings || {}, at = String(m.created || "").slice(11, 16);
    var what = m.kind === "stems" ? (MODE[m.mode] || m.mode || "stems") + stemsFrom(m)
      : m.kind === "remaster" ? (m.source && m.source !== "the take" ? (s.preset || "balanced") + " from stems" : "from the take") + (s.loudnorm !== false ? ", " + (s.lufs || -14) + " LUFS" : "")
      : m.kind === "upscale" ? (m.mode || "upscale") + ", " + ((m.files || []).length) + " file" + ((m.files || []).length === 1 ? "" : "s")
      : m.kind === "debuzz" ? Math.round((m.strength || 0) * 100) + " %" : m.kind;
    return what + (at ? " \u00b7 " + at : "");
  }
  function paintMade() {
    Object.keys(PANEL).forEach(function (kind) {
      var s = slots(kind);
      if (!s) return;
      var mine = newestFirst(state.list.filter(function (m) { return m.kind === kind; }));   // HERESY 3573
      s.made.innerHTML = !state.take ? "" : '<span class="dv-made-cap">Made here</span>' + (mine.length ? mine.map(function (m) {
        return '<button type="button" class="dv-chip" data-dv-go="' + esc(m.id || "") + '" data-tip="Find it in the tree below">' + esc(madeLabel(m)) + "</button>";
      }).join("") : '<span class="dv-made-none">nothing yet for this take</span>');
    });
  }
  function lightStep(panel) {
    state.lit = STEP_KIND[panel] || "";
    var host = $("derivedTree");
    if (host) host.dataset.lit = state.lit;
  }
  // each second: only the bars and their words, never the tree (its players would start over)
  setInterval(function () {
    state.running.forEach(function (j, i) {
      var g = document.querySelector('#derivedTree [data-job="' + i + '"]');
      if (!g || j.status === "failed") return;
      var p = progress(j), meta = g.querySelector(".dv-meta"), bar = g.querySelector(".job-bar i");
      if (meta) meta.textContent = p.say;
      if (bar) bar.style.width = p.pct + "%";
    });
    if (state.running.length) paintLive();
  }, 1000);

  // HERESY 1504: the marks on the files made from each take, as the lab keeps them ({take: {path: {rating, fav}}})
  var MARKS = {};
  function markOf(m) { return (MARKS[m.take] || {})[m.path] || {}; }
  function putMark(m, change) {
    var was = markOf(m), now = Object.assign({}, was, change);
    if (!now.rating) delete now.rating;
    if (!now.fav) delete now.fav;
    MARKS[m.take] = Object.assign({}, MARKS[m.take] || {});
    if (now.rating || now.fav) MARKS[m.take][m.path] = now; else delete MARKS[m.take][m.path];
    return fetch("/lab/derived/mark", { method: "POST", headers: { "Content-Type": "application/json" },
                                         body: JSON.stringify(Object.assign({ name: m.take, path: m.path }, change)) })
      .then(function (r) { return r.json().then(function (j) { if (!r.ok) throw new Error(j.error || r.status); return j; }); })
      .then(function (j) { MARKS[m.take] = j.marks || {}; }, function (e) {
        MARKS[m.take] = Object.assign({}, MARKS[m.take] || {});
        if (was.rating || was.fav) MARKS[m.take][m.path] = was; else delete MARKS[m.take][m.path];
        (state.hooks.toast || say)("The mark was not kept: " + (e && e.message || e), true);   // said, never kept only on the page
      });
  }

  function tt(x) { return window.RuachI18n && window.RuachI18n.t ? window.RuachI18n.t(x) : x; }   // HERESY 1527
  var LANDED_SEEN = {};                             // HERESY 2298: each branch that landed with a Reader's take said once
  function refresh() {
    if (!state.take) { paint(); return Promise.resolve(); }
    var token = state.token, name = state.take.name;
    return fetch("/lab/derived?name=" + encodeURIComponent(name), { priority: "low" }).then(function (r) { return r.ok ? r.json() : null; })
      .then(function (d) {
        if (token !== state.token) return;
        state.reading = false;                        // HERESY 1906
        if (!d) { state.unread = true; if (!state.list.length) paint(); return; }   // HERESY 1576
        state.unread = false;
        state.list = d.derived || [];
        MARKS[name] = d.marks || {};                    // HERESY 1504
        state.running = d.running || [];
        state.stopped = d.stopped || [];                // HERESY 3573: what a hand stopped this day
        sentCheck();                                    // HERESY 3573
        upCheck();                                      // HERESY 3020 (the review): the upscale just sent, refused after the ask said free
        state.trash = d.trash || [];                    // HERESY 1527
        // HERESY 2298: made here with a Reader's take in it, it is the Reader's and landed with that take: said, or it would seem lost
        (d.landed || []).forEach(function (l) {
          if (!l || LANDED_SEEN[l.id]) return;
          LANDED_SEEN[l.id] = 1;
          (window.HeresyToast || say)(tt("Made with the Narrator's take, so it is the Narrator's: it landed with \u201c{0}\u201d").replace("{0}", l.title || l.take));
        });
        paint();
        paintSources();
        paintUpSources();
        paintDbSources();
        paintStSources();
        paintMdSources();                               // HERESY 1834
        paintCmpSources();                              // HERESY 2949
        // while Forge works on this take, look again every three seconds
        clearTimeout(state.watch);
        if (state.running.some(function (j) { return j.status !== "failed"; })) state.watch = setTimeout(refresh, 3000);
      }).catch(function () {
        if (token === state.token) { state.reading = false; state.unread = true; if (!state.list.length) paint(); }   // HERESY 1576: an answer that did not parse is said, not shown as nothing
        // a dropped answer on a slow line: keep watching while something was running
        if (token === state.token && state.running.some(function (j) { return j.status !== "failed"; })) {
          clearTimeout(state.watch);
          state.watch = setTimeout(refresh, 5000);
        }
      });
  }

  // HERESY 1169: the stems from the take or from a debuzzed or upscaled file of it (the chain splits them so)
  function paintStSources() {
    var sel = $("stSource");
    if (!sel) return;
    var keep = sel.value;
    sel.innerHTML = '<option value="">the take</option>' + files().filter(function (f) { return f.kind === "debuzz" || f.kind === "upscale"; }).map(function (f) {
      return '<option value="' + esc(f.source) + '">' + esc(f.label.replace(/^↳ /, "")) + "</option>";
    }).join("");
    sel.value = Array.prototype.some.call(sel.options, function (o) { return o.value === keep; }) ? keep : "";
  }
  // HERESY 3085 (Viktor 28.11.2026: «давай заберём все сепараторы, которых у нас нет, в ноду стеммера Огранщика»; «чтобы в ноде Огранщика стеммера
  // юзер смог выбрать подходящий для него движок»): the engine of each stage, kept in this browser (yue2.stemEngines), sent with a split and with the
  // chain's stems step only where it is away from the first of each (so a split that says none is the split as before). The lab says which engines
  // it knows and which are here (GET /lab/stems/engines); a lab that does not know the path (before its restart) keeps the node as it was
  var ENG_KEY = "yue2.stemEngines", ENG_NAME = { leapxe: "Leap Xe", "6s": "HTDemucs 6s", aufr33: "Karaoke aufr33", kit: "DrumSep" }, engInfo = null;
  function engPrefs() { try { return JSON.parse(localStorage.getItem(ENG_KEY) || "{}") || {}; } catch (e) { return {}; } }
  function stemEngines(mode) {                       // "voice=leapxe,drums=kit": what a split in MODE sends
    if (!engInfo) return "";
    var p = engPrefs();
    return Object.keys(engInfo.engines).filter(function (k) {
      var all = engInfo.engines[k];
      return p[k] && p[k] !== all[0] && all.indexOf(p[k]) >= 0 && (!mode || (engInfo.modes[k] || []).indexOf(mode) >= 0);
    }).map(function (k) { return k + "=" + p[k]; }).join(",");
  }
  function engNames(m) {                             // a set's engines away from the first, by their names
    var e = m && m.engines || {};
    return ["voice", "band", "lead", "drums"].filter(function (k) { return e[k] && ENG_NAME[e[k]]; }).map(function (k) { return ENG_NAME[e[k]]; }).join(" \u00b7 ");
  }
  function paintEngines() {
    var box = $("stEngines");
    if (!box || !engInfo) return;
    var p = engPrefs(), gone = [];
    Array.prototype.forEach.call(box.querySelectorAll("select[data-eng]"), function (sel) {
      var k = sel.dataset.eng, here = engInfo.here[k] || {};
      Array.prototype.forEach.call(sel.options, function (o) {
        if (!o.dataset.name) o.dataset.name = o.textContent;
        var ok = here[o.value] !== false;
        o.disabled = !ok;
        o.textContent = o.dataset.name + (ok ? "" : " \u00b7 " + tt("not here"));
        if (!ok) gone.push(o.dataset.name);
      });
      var want = p[k] && (engInfo.engines[k] || []).indexOf(p[k]) >= 0 ? p[k] : (engInfo.engines[k] || [""])[0];
      if (sel.value !== want) sel.value = want;
    });
    box.hidden = false;
    var say = $("stEngSay"), W = window.HeresyWeights;   // where the ones not here come from, under the row (the list's width cuts a long option)
    if (say) {                                         // HERESY 3329: with the button that opens Engine → Models and LoRAs at the Stemmer engines' row
      var words = gone.length ? tt("Not here yet: {0}. Engine \u2192 Models and LoRAs fetches them").replace("{0}", gone.join(", ")) : "";
      say.hidden = !gone.length;
      if (W && W.packSay) W.packSay(say, words, "stemmers"); else say.textContent = words;
    }
  }
  function loadEngines() {
    return fetch("/lab/stems/engines").then(function (r) { return r.ok ? r.json() : null; }).then(function (j) {
      if (j && j.engines && j.here) { engInfo = j; paintEngines(); }
    }).catch(function () { /* the lab down: the node as it was */ });
  }
  function split(mode, hw) {
    if (!state.take) return;
    var token = state.token, name = state.take.name, started = Date.now(), src = $("stSource") ? $("stSource").value : "", waiting = "", slow = "";
    // HERESY 3020 (the review): a split that waits for a card (the user chose it) says so, not «splitting», until a card takes it
    var ticker = setInterval(function () {
      var secs = Math.round((Date.now() - started) / 1000);
      say(waiting ? tt("Waits for a card") + " \u00b7 " + secs + "s" : "Forge is splitting (" + MODE[mode] + ")… " + secs + "s" + slow);
    }, 1000);
    all(true);
    function ask(first) {
      var eng = stemEngines(mode);                     // HERESY 3085
      return fetch("/lab/stems?name=" + encodeURIComponent(name) + "&mode=" + mode + (src ? "&source=" + encodeURIComponent(src) : "") + (hw ? "&hw=" + hw : "") +
        (eng ? "&engines=" + encodeURIComponent(eng) : "") + window.HeresyJobs.by(first)).then(function (r) {   // HERESY 3573
        return r.json().then(function (body) {
          if (r.status === 202) {
            waiting = body.waiting || "";                // HERESY 3020 (the review)
            slow = body.where === "processor" ? " · " + tt("on the processor: slower than a card") + (body.packages ? ". " + tt(window.HeresyJobs.UNUSED) : "") : "";   // HERESY 3599
            if (token === state.token && !state.running.length) refresh();
            return new Promise(function (resolve) { setTimeout(resolve, 3000); }).then(function () { return ask(false); });
          }
          if (!r.ok) { var e = new Error(body.error || "heresy-lab answered " + r.status); e.busy = body.busy; throw e; }
          return body;
        });
      });
    }
    ask(true).then(function (m) {
      if (token === state.token) say("Done: " + (m.files || []).map(function (f) { return f.name; }).join(", ") + " in " + Math.round(m.took || 0) + " s");
    }).catch(function (error) {
      if (token === state.token && window.HeresyJobs && window.HeresyJobs.byHand(error)) { say(tt("Stopped")); return; }   // HERESY 3573
      if (token === state.token) say("Could not split: " + (error && error.message || error), true, stemPack(error && error.message));   // HERESY 3329
      // HERESY 3020: the cards busy: the lab's offer asked (the processor, a wait for a card, or Cancel); the choice splits again
      if (token === state.token && error && error.busy && window.HeresyDialog && window.HeresyDialog.cardsBusy) {
        window.HeresyDialog.cardsBusy(error.busy).then(function (choice) { if (choice && token === state.token) split(mode, choice); });
      }
    }).then(function () { clearInterval(ticker); all(false); refresh(); });
  }
  function bring(o) {                                // HERESY 3576: a set beside the take in hand, or a take of its own that opens here
    if (!window.HeresyBring) return;
    var token = state.token;
    window.HeresyBring.open(Object.assign({ landed: function (d, words, fresh) {
      if (fresh && state.hooks.brought) state.hooks.brought(d, words);
      else { if (token === state.token) say(words); refresh(); }
    } }, o));
  }
  function all(busy) {
    Array.prototype.forEach.call(document.querySelectorAll("[data-dv-split]"), function (b) { b.disabled = busy; });
  }

  // ---- remaster (HERESY 1022): the Debunker v6 on the take or one of its stem sets
  function paintSources() {
    var sel = $("rmSource");
    if (!sel) return;
    var keep = sel.value, stems = state.list.filter(function (m) { return m.kind === "stems"; });
    // HERESY 1030: a debuzzed file is a source too (the stems as a set, a debuzzed one as it is)
    var single = files().filter(function (f) { return f.kind === "debuzz"; });
    sel.innerHTML = '<option value="">the take</option>' + stems.map(function (m) {
      return '<option value="derived/' + esc(m.id) + '">stems: ' + esc((MODE[m.mode] || m.mode) + stemsFrom(m)) + "</option>";
    }).join("") + single.map(function (f) {
      return '<option value="' + esc(f.source) + '">' + esc(f.label.replace(/^↳ /, "")) + "</option>";
    }).join("");
    sel.value = Array.prototype.some.call(sel.options, function (o) { return o.value === keep; }) ? keep : "";
    paintLevels();
  }
  // HERESY 1148: the preset and the de-esser act on stems before the Debunker mixes them; on a single file (the take, a
  // debuzzed file) it goes straight on and they would do nothing, so they are off there, and the tip says why. HERESY 1169:
  // the chain's Stems splits a set before its remaster, so while it is on they are live for the chain as well
  function stemsPicked() {
    var src = $("rmSource") ? $("rmSource").value : "";
    return state.list.some(function (x) { return x.kind === "stems" && "derived/" + x.id === src; });
  }
  function paintRmLocks() {
    var on = stemsPicked() || !!($("pcStems") && $("pcStems").checked);
    ["rmPreset", "rmDeess", "rmDeessMode"].forEach(function (id) { if ($(id)) $(id).disabled = !on; });
  }
  function paintLevels() {
    var src = $("rmSource").value, box = $("rmLevels");
    var m = state.list.filter(function (x) { return "derived/" + x.id === src; })[0];
    box.classList.toggle("is-hidden", !m);
    paintRmLocks();
    if (!m) { box.innerHTML = ""; return; }
    var names = (m.files || []).map(function (f) { return f.name; });
    var drums = names.indexOf("drums") >= 0;
    if (drums) names = names.filter(function (n) { return n !== "instrumental"; });   // the sum of the others
    var KIT = ["kick", "snare", "toms", "hihat", "ride", "crash"];   // HERESY 3097: beside the whole drums a piece of the kit stays out unless given a level
    box.innerHTML = '<span class="label">Levels, dB <em>blank: the preset decides</em></span><div class="rm-grid">' + names.map(function (n) {
      var kit = drums && KIT.indexOf(n) >= 0;
      return '<label class="field rm-num"><span class="label">' + esc(n) + '</span><input type="number" step="0.5" min="-24" max="12" data-rm-level="' + esc(n) + '" placeholder="' + (kit ? "Off" : "preset") + '"' +
        (kit ? ' data-tip="' + esc("A piece of the drum kit: the whole drums hold it already, so it stays out of the mix; a level brings it in on top of them") + '"' : "") + " /></label>";
    }).join("") + "</div>";
  }
  // ---- upscale (HERESY 1024): any file of the tree, or the take
  function paintUpSources() {
    var sel = $("upSource");
    if (!sel) return;
    var keep = sel.value;
    sel.innerHTML = '<option value="">the take</option>' + files().filter(function (f) { return f.kind !== "upscale"; }).map(function (f) {
      return '<option value="' + esc(f.source) + '">' + esc(f.label.replace(/^↳ /, "")) + "</option>";
    }).join("");
    sel.value = Array.prototype.some.call(sel.options, function (o) { return o.value === keep; }) ? keep : "";
  }
  function upscale() {
    if (!state.take) return;
    var q = "name=" + encodeURIComponent(state.take.name) + "&mode=" + $("upMode").value + "&variants=" + $("upVariants").value +
      "&keep=" + ($("upKeep").checked ? "1" : "0") + ($("upSource").value ? "&source=" + encodeURIComponent($("upSource").value) : "");
    $("upRun").disabled = true;
    $("upState").textContent = "sending to Forge…";
    // HERESY 3020: would it find a card now? busy: the lab's offer asked first (the processor, a wait for a card, or Cancel)
    fetch("/lab/cards/ask?kind=upscale&name=" + encodeURIComponent(state.take.name) + "&mode=" + encodeURIComponent($("upMode").value))
      .then(function (r) { return r.ok ? r.json() : {}; }, function () { return {}; })
      .then(function (a) {
        if (!a || !a.busy || !window.HeresyDialog || !window.HeresyDialog.cardsBusy) return sendUpscale(q);
        return window.HeresyDialog.cardsBusy(a.busy).then(function (hw) {
          if (!hw) { $("upState").textContent = tt(a.busy.small ? "Not sent: the card is too small" : "Not sent: the cards are busy"); $("upRun").disabled = false; return; }
          return sendUpscale(q + "&hw=" + hw);
        });
      });
  }
  function sendUpscale(q) {
    var name = state.take ? state.take.name : "";
    fetch("/lab/upscale?" + q).then(function (r) { return r.json().then(function (b) { if (!r.ok && r.status !== 202) throw new Error(b.error || r.status); return b; }); })
      .then(function (b) {
        sent("upState", b);                             // HERESY 3573
        if (b && b.id) state.upWatch = { key: "upscale:" + name + ":" + b.id, q: q.replace(/&hw=\w+/, ""), token: state.token };   // HERESY 3020 (the review)
        refresh();
      })
      .catch(function (e) { $("upState").textContent = "Could not: " + (e.message || e); })
      .then(function () { $("upRun").disabled = false; });
  }

  // HERESY 3020 (the review, 26.11.2026: the ask said free, the upscale was refused when it asked itself, and «running on Forge…» stayed with nothing
  // said): the job just sent is watched in the take's running jobs; refused, its reason replaces the words and the lab's offer is asked (the processor,
  // a wait for a card, or Cancel), the choice sent again; landed or gone, the watch ends
  // HERESY 3573 (A-91: «running on Forge…» stood for ever once the step was done): a step just sent is watched in the take's running jobs, and its line says
  // how it ended: in the tree, stopped, or why it could not. Another take in hand: the line is that take's no more
  var SENT = {}, SENT_ON = {};
  function sentClear() { Object.keys(SENT_ON).forEach(function (el) { var x = $(el); if (x) { x.textContent = ""; x.classList.remove("is-bad"); } }); SENT = {}; SENT_ON = {}; }
  function sent(el, b, words) {                       // {el: the line's id}, the lab's answer; words: the line while it goes on
    if (!b || !b.id) return;
    SENT[el] = { id: b.id, gone: 0 }; SENT_ON[el] = 1;
    var x = $(el);
    if (x) { x.textContent = tt(b.again ? "It runs already, asked the moment before: one press, one job" : words || "running on Forge: the bar above says how far; it lands in the tree"); x.classList.remove("is-bad"); }
  }
  function sentCheck() {
    Object.keys(SENT).forEach(function (el) {
      var w = SENT[el], x = $(el), put = function (t, bad) { if (x) { x.textContent = t; x.classList.toggle("is-bad", !!bad); } };
      var j = state.running.filter(function (r) { return r.id === w.id; })[0];
      if (j && j.status !== "failed") return;
      if (!j && !state.list.some(function (m) { return m.id === w.id; }) && w.gone++ < 1) { setTimeout(refresh, 1200); return; }   // it ended between the lab's two looks
      delete SENT[el];
      if (j && !handOf(j) && !window.HeresyJobs.stoppedIn({ stopped: state.stopped }, w.id)) put(tt("Could not: {0}").replace("{0}", tt(j.error || "failed")), true);
      else put(tt(j || !state.list.some(function (m) { return m.id === w.id; }) ? "Stopped" : "Done: it is in the tree"));
    });
  }
  function upCheck() {
    var w = state.upWatch;
    if (!w) return;
    if (w.token !== state.token) { state.upWatch = null; return; }
    var j = state.running.filter(function (x) { return x.key === w.key; })[0];
    if (j && j.status !== "failed") return;
    state.upWatch = null;
    if (!j) return;
    if ($("upState")) $("upState").textContent = handOf(j) ? tt("Stopped") : tt("Could not: {0}").replace("{0}", j.error || tt("failed"));
    if (j.busy && window.HeresyDialog && window.HeresyDialog.cardsBusy) {
      window.HeresyDialog.cardsBusy(j.busy).then(function (hw) {
        if (hw && w.token === state.token) sendUpscale(w.q + "&hw=" + hw);
      });
    }
  }

  // ---- HERESY 1834: sound to MIDI (MuScriptor): the take or any file of the tree, at a size the lab has (the suggested first)
  function paintMdSources() {
    var sel = $("mdSource");
    if (!sel) return;
    var keep = sel.value;
    sel.innerHTML = '<option value="">the take</option>' + files().map(function (f) {
      return '<option value="' + esc(f.source) + '">' + esc(f.label.replace(/^↳ /, "")) + "</option>";
    }).join("");
    sel.value = Array.prototype.some.call(sel.options, function (o) { return o.value === keep; }) ? keep : "";
  }
  function paintMdSizes() {
    var sel = $("mdSize");
    if (!sel) return Promise.resolve();
    return fetch("/lab/midi/status").then(function (r) { return r.json(); }).then(function (st) {
      var keep = sel.value, here = st.here || [];
      sel.innerHTML = here.map(function (s) {
        // HERESY 2570 (the UIX audit, item 65): English here, the catalog's «Small · suggested» where it shows, so a language changed later changes it too
        return '<option value="' + s + '">' + esc((s === "large" ? "Large" : s === "medium" ? "Medium" : "Small") + (s === st.suggest ? " \u00b7 suggested" : "")) + "</option>";
      }).join("");
      sel.value = here.indexOf(keep) >= 0 ? keep : here.indexOf(st.suggest) >= 0 ? st.suggest : (here[0] || "");
      $("mdRun").disabled = !st.built || !here.length;
      $("mdState").textContent = !st.built ? tt("The transcriber is not built: ./build.sh builds it") :
        !here.length ? tt("No MuScriptor model here: Engine → Models and LoRAs → Sound to MIDI fetches one") : "";
    }).catch(function () { /* the lab answers later: asked again when the step opens */ });
  }
  function midi() {
    if (!state.take) return;
    var q = "name=" + encodeURIComponent(state.take.name) + "&size=" + encodeURIComponent($("mdSize").value || "") +
      ($("mdSource").value ? "&source=" + encodeURIComponent($("mdSource").value) : "");
    $("mdRun").disabled = true;
    $("mdState").textContent = "sending to Forge…";
    fetch("/lab/midi?" + q + window.HeresyJobs.by(true)).then(function (r) { return r.json().then(function (b) { if (!r.ok && r.status !== 202) throw new Error(b.error || r.status); return b; }); })
      .then(function (b) { if (b.status) sent("mdState", b); else $("mdState").textContent = tt("Done: it is in the tree"); refresh(); })   // 3573: a set made before answers at once
      .catch(function (e) { $("mdState").textContent = "Could not: " + (e.message || e); })
      .then(function () { $("mdRun").disabled = false; });
  }

  // ---- debuzz (HERESY 1030): the take or any file of the tree but a debuzzed or upscaled one
  function paintDbSources() {
    var sel = $("dbSource");
    if (!sel) return;
    var keep = sel.value;
    sel.innerHTML = '<option value="">the take</option>' + files().filter(function (f) { return f.kind !== "debuzz" && f.kind !== "upscale"; }).map(function (f) {
      return '<option value="' + esc(f.source) + '">' + esc(f.label.replace(/^↳ /, "")) + "</option>";
    }).join("");
    sel.value = Array.prototype.some.call(sel.options, function (o) { return o.value === keep; }) ? keep : "";
  }
  function debuzz() {
    if (!state.take) return;
    var fr = state.hooks.frame ? state.hooks.frame() : null;    // HERESY 1055: the model's frame, from /props
    var q = "name=" + encodeURIComponent(state.take.name) + "&strength=" + $("dbStrength").value +
      (fr ? "&period=" + fr.period + "&rate=" + fr.rate : "") +
      ($("dbSource").value ? "&source=" + encodeURIComponent($("dbSource").value) : "");
    $("dbRun").disabled = true;
    $("dbState").textContent = "sending to Forge…";
    fetch("/lab/debuzz?" + q).then(function (r) { return r.json().then(function (b) { if (!r.ok && r.status !== 202) throw new Error(b.error || r.status); return b; }); })
      .then(function (b) { sent("dbState", b); refresh(); })
      .catch(function (e) { $("dbState").textContent = "Could not: " + (e.message || e); })
      .then(function () { $("dbRun").disabled = false; });
  }

  function numOf(id, d) { var x = parseFloat(String(($(id) || {}).value || "").replace(",", ".")); return isFinite(x) ? x : d; }   // HERESY 3573: 0 is a number: a True peak of 0 dB went out as −1
  function remasterSettings() {            // HERESY 1054: the form's settings, for the Remaster button and the chain
    var levels = {};
    Array.prototype.forEach.call(document.querySelectorAll("[data-rm-level]"), function (i) {
      if (i.value.trim() !== "") levels[i.dataset.rmLevel] = parseFloat(i.value);
    });
    var s = { source: $("rmSource").value, preset: $("rmPreset").value, levels: levels,
              cleanup: $("rmCleanup").checked, fade: numOf("rmFade", 0),
              trim_start: numOf("rmTrimStart", 0), trim_end: numOf("rmTrimEnd", 0),
              deess: $("rmDeess").checked && stemsPicked(), deess_mode: $("rmDeessMode").value, hz432: $("rm432").checked,
              loudnorm: $("rmLoud").checked, lufs: numOf("rmLufs", -14), tp: numOf("rmTp", -1),
              colour: $("rmColour") ? $("rmColour").value : "", colour_db: numOf("rmColourDb", -36),   // HERESY 1425
              formats: $("rmMp3").checked ? ["wav", "flac", "mp3"] : ["wav", "flac"] };
    return s;
  }
  function remaster() {
    if (!state.take) return;
    var bad = window.HeresyFields.wrong($("remasterPanel")), s = remasterSettings();   // HERESY 3573: refused here, before anything is sent
    if (!bad && state.take.seconds && s.trim_start >= state.take.seconds) bad = tt("Trim start is at {0} s and the take ends at {1} s: nothing would be left").replace("{0}", s.trim_start).replace("{1}", state.take.seconds.toFixed(1));
    if (!bad && s.trim_end && s.trim_end <= s.trim_start) bad = tt("Trim end is at {0} s, before the start at {1} s: nothing would be left (0: to the end)").replace("{0}", s.trim_end).replace("{1}", s.trim_start);
    $("rmState").classList.toggle("is-bad", !!bad);
    if (bad) { $("rmState").textContent = bad; return; }
    $("rmRun").disabled = true;
    $("rmState").textContent = "sending to Forge…";
    fetch("/lab/remaster?name=" + encodeURIComponent(state.take.name) + "&s=" + encodeURIComponent(JSON.stringify(s)))
      .then(function (r) { return r.json().then(function (b) { if (!r.ok && r.status !== 202) throw new Error(b.error || r.status); return b; }); })
      .then(function (b) { sent("rmState", b); refresh(); })
      .catch(function (e) { $("rmState").textContent = "Could not: " + (e.message || e); })
      .then(function () { $("rmRun").disabled = false; });
  }

  // HERESY 1964: the tree's own handlers, kept to be put on a node window's Output as well
  var TREE_ON = [];
  function onTree(type, fn, cap) { TREE_ON.push([type, fn, !!cap]); $("derivedTree").addEventListener(type, fn, !!cap); }
  function wire(host) {
    if (!host || host.dataset.dvWired) return;
    host.dataset.dvWired = "1";
    TREE_ON.forEach(function (x) { host.addEventListener(x[0], x[1], x[2]); });
  }
  // what went into a branch: the take, one of its files, or a set of the tree
  function sourceHtml(take, src) {
    src = String(src || "");
    if (!src || src === "the take") return origHtml(take);
    var dir = /^derived\/([^/]+)$/.exec(src), byId = {};
    state.list.forEach(function (x) { byId[x.id] = x; });
    if (dir && byId[dir[1]]) return branchHtml({ m: byId[dir[1]], depth: 0 }, take);
    var f = null;
    state.list.forEach(function (x) { (x.files || []).forEach(function (y) { if (y.path === src) f = y; }); });
    var url = fileUrl(take.name, src), nm = f ? title(f) : src.split("/").pop();
    return '<div class="dv-node"><span class="dv-name" translate="no">' + esc(nm) + '</span><span class="dv-meta mono">' + (f && f.seconds ? clock(f.seconds) : "") + "</span>" +
      player(url, "/lab/peaks?name=" + encodeURIComponent(take.name) + "&path=" + encodeURIComponent(src) + "&n=400") +
      '<span class="dv-acts"><button type="button" class="btn ghost small" data-dv-compare-path="' + esc(src) + '">Compare</button>' +
      '<button type="button" class="btn ghost small dv-mon" data-dv-mon="' + esc(src) + '" aria-pressed="false">On Forge</button></span></div>';
  }
  // a node window's Output: what went in, then what the node made (by the branches' ids, newest first)
  function renderInto(host, ids) {
    var take = state.take;
    if (!host) return 0;
    var want = {}, cs;
    (ids || []).forEach(function (i) { want[i] = 1; });
    cs = newestFirst(state.list.filter(function (m) { return want[m.id]; }));   // HERESY 3573
    if (!take || !cs.length) {
      host.innerHTML = '<p class="row-hint nd-out-none">' + esc(tt(take ? "Nothing made by this node from this take yet: run it, and what it makes comes here." : "Pick a take first.")) + "</p>";
      return 0;
    }
    host.innerHTML = '<div class="nd-out-part"><span class="label">' + esc(tt("What went in")) + '</span><div class="dv-tree nd-out-tree">' + sourceHtml(take, cs[0].source || cs[0].set || "") + "</div></div>" +
      '<div class="nd-out-part"><span class="label">' + esc(tt("What this node made")) + " · " + cs.length + '</span><div class="dv-tree nd-out-tree">' +
      cs.map(function (m) { return branchHtml({ m: m, depth: 0 }, take); }).join("") + "</div></div>";
    wire(host);
    var ts = host.querySelectorAll(".nd-out-tree"), align = function () {   // the two parts one column, as the tree's: every wave ends where the take's does
      var w = 0;
      Array.prototype.forEach.call(ts, function (t) { alignTree(t); w = Math.max(w, parseInt(t.style.getPropertyValue("--dv-acts"), 10) || 0); });
      if (w) Array.prototype.forEach.call(ts, function (t) { t.style.setProperty("--dv-acts", w + "px"); });
      Array.prototype.forEach.call(host.querySelectorAll(".dv-player"), drawPlayer);
    };
    if (host.offsetWidth) align(); else requestAnimationFrame(align);   // a window opened straight on its output is still hidden here: once it shows
    Array.prototype.forEach.call(ts, function (t) { initPlayers(t); });
    return cs.length;
  }
  function init(hooks) {
    if (!$("derivedPanel")) return;
    state.hooks = hooks || {};
    if ($("upRun")) $("upRun").addEventListener("click", upscale);
    if ($("mdRun")) {                                   // HERESY 1834
      $("mdRun").addEventListener("click", midi);
      $("midiPanel").addEventListener("toggle", function () { if (this.open) paintMdSizes(); });
      paintMdSizes();
    }
    if ($("dbRun")) $("dbRun").addEventListener("click", debuzz);   // HERESY 1030
    if ($("cmpGo")) {                                   // HERESY 2949: the Compare node's two and its button
      ["cmpA", "cmpB"].forEach(function (id) { $(id).addEventListener("change", paintCmpSay); });
      $("cmpGo").addEventListener("click", function () { compareTwo($("cmpA").value, $("cmpB").value); });
      paintCmpSources();
    }
    if ($("rmRun")) {
      $("rmRun").addEventListener("click", remaster);
      $("rmSource").addEventListener("change", paintLevels);
      paintLevels();                                      // HERESY 1148: the take is the source until stems exist
      document.addEventListener("change", function (event) { if (event.target && event.target.id === "pcStems") paintRmLocks(); });
    }
    Array.prototype.forEach.call(document.querySelectorAll("[data-dv-split]"), function (b) {
      b.addEventListener("click", function () { split(b.dataset.dvSplit); });
    });
    // HERESY 3576: stems split elsewhere, brought by a button (here, in the DAW with no stems, in the import) or dropped on the step
    document.addEventListener("click", function (e) {
      var b = e.target.closest && e.target.closest("[data-bring-stems]");
      if (b && !b.disabled) bring({ fresh: b.dataset.bringStems === "new" });
    });
    // the step's window, its row in the list, or its node on the canvas: what a hand aims at when it says «the stems»
    var bringTo = null, bringAt = function (e) { return window.HeresyBring && window.HeresyBring.has(e) && e.target.closest ? e.target.closest('#derivedPanel, .pcv-node[data-node="derivedPanel"]') : null; };
    var bringOver = function (el) { if (bringTo !== el) { if (bringTo) bringTo.classList.remove("is-dropping"); if (el) el.classList.add("is-dropping"); bringTo = el; } };
    document.addEventListener("dragover", function (e) { var el = bringAt(e); if (el) e.preventDefault(); bringOver(el); });
    document.addEventListener("dragleave", function (e) { if (!e.relatedTarget) bringOver(null); });
    document.addEventListener("drop", function (e) {
      var el = bringAt(e);
      bringOver(null);
      if (el) { e.preventDefault(); bring({ files: e.dataTransfer.files }); }
    });
    if ($("stEngines")) {                               // HERESY 3085: each choice kept as it is made; the list asked of the lab
      $("stEngines").addEventListener("change", function (e) {
        var sel = e.target && e.target.closest ? e.target.closest("select[data-eng]") : null;
        if (!sel) return;
        var p = engPrefs(); p[sel.dataset.eng] = sel.value;
        try { localStorage.setItem(ENG_KEY, JSON.stringify(p)); } catch (x) { /* private mode: for this page */ }
      });
      loadEngines();
      // HERESY 3329: a fetch in Engine → Models ended (the Stemmer engines, the stems' models): the list asked again, so an engine that came is
      // offered at once, not after the page is loaded anew (heresy-weights.js says each of its loads with «ruach-weights»)
      var fetchSeen = 0;
      window.addEventListener("ruach-weights", function (e) {
        var j = e.detail && e.detail.job;
        if (!j || j.kind !== "fetch" || j.status === "running" || !j.ended || j.ended === fetchSeen) return;
        fetchSeen = j.ended;
        loadEngines();
      });
    }
    // HERESY 1527 (Viktor 17.10.2026: «удаление ненужного артефакта, чтобы не плодить мусорку в пайплайне»): a branch into the take's
    // trash, asked; one others were made from asks again, naming them, and goes with them; the trash: Bring back, Empty (asked, for good)
    function trashCall(path, body) {
      return fetch("/lab/derived/" + path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(Object.assign({ name: state.take.name }, body)) })
        .then(function (r) { return r.json().then(function (j) { if (!r.ok) { var e = new Error(j.error || r.status); e.children = j.children; throw e; } return j; }); });
    }
    function named(id) { var m = state.list.filter(function (x) { return x.id === id; })[0]; return m ? kindName(m) + (m.mode ? " · " + (MODE[m.mode] || m.mode) : "") + (engNames(m) ? " · " + engNames(m) : "") + " · " + (m.created || "") : id; }
    function delBranch(id, withKids) {
      if (!state.take) return;
      var ask = window.HeresyDialog;
      (withKids ? Promise.resolve(true) : ask.confirm(tt("Delete the branch «{0}»?").replace("{0}", named(id)) + "\n\n" + tt("It goes into this take's trash, from where it comes back."),
        { ok: tt("Delete"), cancel: tt("Cancel"), danger: true })).then(function (yes) {
        if (yes !== true) return;
        trashCall("delete", { id: id, with_children: !!withKids }).then(function (d) {
          say(tt("Into the trash: {0}").replace("{0}", (d.moved || []).length));
          return refresh();
        }, function (e) {
          if (!e.children) { say(e.message, true); return; }
          ask.confirm(tt("Branches were made from «{0}»: {1}.").replace("{0}", named(id)).replace("{1}", e.children.map(named).join("; ")) + "\n\n" +
            tt("They go into the trash with it, and come back from it each on its own."), { ok: tt("Delete them too"), cancel: tt("Cancel"), danger: true })
            .then(function (yes) { if (yes === true) delBranch(id, true); });
        });
      });
    }
    onTree("click", function (event) {
      var del = event.target.closest("[data-dv-del]"), tg = event.target.closest("[data-dv-trash]"), back = event.target.closest("[data-dv-back]"), em = event.target.closest("[data-dv-empty]");
      if (del) { delBranch(del.dataset.dvDel, false); return; }
      if (tg) { state.trashOpen = !state.trashOpen; paint(); return; }
      var inb = event.target.closest("[data-dv-inner]");   // HERESY 3164: a chain's links opened under its last, or folded again
      if (inb) { state.innerOpen[inb.dataset.dvInner] = !state.innerOpen[inb.dataset.dvInner]; paint(); return; }
      if (back) { trashCall("restore", { id: back.dataset.dvBack }).then(function () { say(tt("Back on the tree")); return refresh(); }, function (e) { say(e.message, true); }); return; }
      if (em) {
        window.HeresyDialog.confirm(tt("Empty this take's trash?") + "\n\n" + tt("Branches gone for good: {0}. This cannot be undone.").replace("{0}", (state.trash || []).length),
          { ok: tt("Empty the trash"), cancel: tt("Cancel"), danger: true }).then(function (yes) {
          if (yes !== true) return;
          trashCall("empty", {}).then(function (d) { state.trashOpen = false; say(tt("The take's trash emptied: {0}").replace("{0}", d.emptied || 0)); return refresh(); }, function (e) { say(e.message, true); });
        });
      }
    });
    // HERESY 1484: a report read in the Studio's dialog
    onTree("click", function (event) {
      var rd = event.target.closest("[data-dv-read]");
      if (!rd || !state.take) return;
      var head = rd.dataset.dvReadTitle || "";
      fetch(fileUrl(state.take.name, rd.dataset.dvRead)).then(function (r) { if (!r.ok) throw new Error("HTTP " + r.status); return r.text(); })
        .then(function (text) { return window.HeresyDialog.alert(head + "\n\n" + text.trim(), { ok: "Close" }); })
        .catch(function (e) { say(head + ": " + e.message, true); });
    });
    // HERESY 1557: Before / after on a file of the tree; 1558: a match's bands onto the DAW's master EQ
    onTree("click", function (event) {
      var rp = event.target.closest("[data-dv-report]"), eq = event.target.closest("[data-dv-eq]");
      if (rp && state.take) {
        rp.disabled = true;
        fetch("/lab/plugin/run", { method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ name: state.take.name, source: rp.dataset.dvReport, plugin: "ruach", step: "report", params: {} }) })
          .then(function (r) { return r.json().then(function (b) { if (!r.ok) throw new Error(b.error || r.status); return b; }); })
          .then(function () { say(tt("Started: {0}").replace("{0}", tt("Before and after"))); return refresh(); }, function (e) { rp.disabled = false; say(e.message, true); });
      }
      if (eq && state.take) {
        var m = state.list.filter(function (x) { return x.id === eq.dataset.dvEq; })[0], M = window.HeresyMixer, st = M && M.state ? M.state() : null;
        if (!m || !st || st.take !== state.take.name || !st.strips.length) { say(tt("Open this take's set in the DAW first"), true); return; }
        if (M.k.mark) M.k.mark();                      // one step of the DAW's undo: the master's own EQ comes back
        M.k.set("*", "eq", { on: true, bands: m.measure.bands.map(function (b) { return Object.assign({}, b); }) });
        say(tt("The match's bands are on the DAW's master EQ"));
      }
    });
    onTree("click", function (event) {
      var sp = event.target.closest("[data-dv-spectrum]"), gl = event.target.closest("[data-dv-gloss]");
      if (sp && state.hooks.compare) state.hooks.compare(sp.dataset.dvSpectrum);
      if (gl && state.hooks.gloss) state.hooks.gloss(gl.dataset.dvGloss);
    });
    // HERESY 1138: the comparison, from the original's row or any branch's
    onTree("click", function (event) {
      var all = event.target.closest("[data-dv-compare]"), one = event.target.closest("[data-dv-compare-path]");
      if (all) compare("");
      if (one) compare(one.dataset.dvComparePath);
    });
    // HERESY 1129: a step's chips find what it made in the tree; the step open lights its own branches
    document.addEventListener("click", function (event) {
      var go = event.target.closest("[data-dv-go]");
      if (!go) return;
      var g = document.querySelector('#derivedTree [data-dv-id="' + go.dataset.dvGo + '"]');
      if (!g) return;
      g.scrollIntoView({ block: "center", behavior: "smooth" });
      g.classList.remove("is-flash"); void g.offsetWidth; g.classList.add("is-flash");
    });
    document.addEventListener("mouseover", function (event) {
      var go = event.target.closest && event.target.closest("[data-dv-go]");
      Array.prototype.forEach.call(document.querySelectorAll("#derivedTree .dv-group.is-lit"), function (g) { g.classList.remove("is-lit"); });
      if (go) { var g = document.querySelector('#derivedTree [data-dv-id="' + go.dataset.dvGo + '"]'); if (g) g.classList.add("is-lit"); }
    });
    window.addEventListener("heresy-post-step", function (e) { lightStep(e.detail && e.detail.panel); });
    // one player at a time: starting a stem pauses the others
    onTree("play", function (event) {
      Array.prototype.forEach.call(document.querySelectorAll(".dv-player audio"), function (a) { if (a !== event.target) a.pause(); });   // 1964: the windows' players too
      if (state.hooks.pauseMain) state.hooks.pauseMain();
    }, true);
  }

  // ---- HERESY 1138: every version of the take in one player, as SUNO switches versions: the original, then each
  // branch of the tree (debuzz, remasters, upscales, stems), one transport; a click on another version (or its number)
  // plays it from the same second. Each version is its own audio element, so a switch seeks only the one coming in,
  // which starts before the one going out stops: no gap to hear, no restart.
  // HERESY 2949: the take's own versions as the Compare window lists them (the original, then each branch's files), one code for the window and the Compare node
  var CMP_GROUP = { debuzz: "Debuzz", remaster: "Remaster", upscale: "Upscale", stems: "Stems", daw: "DAW mix", gate: "Digital Gateway", plugin: "" };   // 1547   // 1504: the DAW's mixes
  function takeVersions(take) {
    var out = [{ label: "The original", group: "", url: "/library/listen?name=" + encodeURIComponent(take.name), path: "", seconds: take.seconds, take: take.name }];
    ["debuzz", "remaster", "upscale", "stems", "daw", "gate", "plugin"].forEach(function (kind) {   // HERESY 1460: a plugin's too; 1504: the DAW's; 1547: the gateway's
      state.list.filter(function (m) { return m.kind === kind; }).forEach(function (m) {
        (m.files || []).forEach(function (f) {
          if (isText(f) || isImage(f)) return;          // HERESY 1484: a report is no version (1557: nor a picture)
          out.push({ label: title(f), group: (kind === "plugin" ? kindName(m) : CMP_GROUP[kind]) + (m.mode ? " · " + (MODE[m.mode] || m.mode) : "") + (engNames(m) ? " · " + engNames(m) : "") + (m.created ? " · " + String(m.created).slice(11, 16) : ""),
                     url: fileUrl(take.name, f.path), path: f.path, seconds: f.seconds, mark: { take: take.name, path: f.path }, created: String(m.created || ""), midi: isMidi(f) });   // 1504
        });
      });
    });
    return out;
  }
  function compare(startPath) {
    var take = state.take;
    if (!take) return;
    if (state.hooks.pauseMain) state.hooks.pauseMain();
    Array.prototype.forEach.call(document.querySelectorAll("#derivedTree audio"), function (a) { a.pause(); });
    var own = takeVersions(take), versions = [own[0]];
    // HERESY 1311: the take's family (the same music in other takes), the disliked left out, after the original
    (state.hooks.family ? state.hooks.family(take.name) : []).forEach(function (t) {
      versions.push({ label: t.label || t.name, group: t.group || "The same music", url: t.url, path: "take:" + t.name, seconds: t.seconds, take: t.name });
    });
    versions = versions.concat(own.slice(1));
    var active = Math.max(0, versions.findIndex(function (v) { return v.path === startPath; }));
    openCompare(take.label || take.name, versions, active);
  }
  // HERESY 2949 (the agent's item E19 after 2.1.0-rc1; Viktor 05.11.2026: «две стороны одной медали в двух разных комнатах»): the Compare node, two
  // inputs A and B, each any version of the take the Compare window lists (the original, a branch's file; MIDI none, it is not heard); Compare
  // hands the two to the Compare window itself (openCompare), A first. A new take: A the original, B its newest file; a pick kept while it is there
  function cmpChoices() { return state.take ? takeVersions(state.take).filter(function (v) { return !v.midi; }) : []; }
  function cmpWord(v) { return v.path ? (v.group ? tt(v.group) + " \u00b7 " : "") + v.label : tt("The original"); }
  function paintCmpSources() {
    var a = $("cmpA"), b = $("cmpB");
    if (!a || !b) return;
    var vs = cmpChoices(), html = vs.map(function (v) { return '<option value="' + esc(v.path) + '">' + esc(cmpWord(v)) + "</option>"; }).join("");
    var newest = vs.slice(1).sort(function (x, y) { return x.created < y.created ? 1 : x.created > y.created ? -1 : 0; })[0];
    [[a, ""], [b, newest ? newest.path : ""]].forEach(function (p) {
      var sel = p[0], keep = sel.dataset.take && sel.dataset.take === (state.take ? state.take.name : "") ? sel.value : null;
      if (sel.dataset.opts !== html) { sel.innerHTML = html; sel.dataset.opts = html; }
      sel.value = keep !== null && vs.some(function (v) { return v.path === keep; }) ? keep : p[1];
      sel.dataset.take = state.take && !state.reading ? state.take.name : "";   // a pick is the take's once its versions are read (a paint before that leaves the defaults to come)
    });
    paintCmpSay();
  }
  function paintCmpSay() {
    var a = $("cmpA"), b = $("cmpB"), go = $("cmpGo"), sayEl = $("cmpSay");
    if (!a || !go) return;
    var n = cmpChoices().length, same = a.value === b.value;
    go.disabled = !state.take || n < 2 || same;
    if (sayEl) sayEl.textContent = !state.take ? tt("Pick a take: its versions come here") : n < 2 ? tt("Only the original so far: make a file from it in a step, then compare the two")
      : same ? tt("A and B are the same file: pick another for one of them") : "";
  }
  function compareTwo(pa, pb) {                       // the two versions (by path; «» the original) in the Compare window, A first
    var take = state.take;
    if (!take) return false;
    var vs = cmpChoices(), va = vs.filter(function (v) { return v.path === (pa || ""); })[0], vb = vs.filter(function (v) { return v.path === (pb || ""); })[0];
    if (!va || !vb || va === vb) return false;
    if (state.hooks.pauseMain) state.hooks.pauseMain();
    var two = [Object.assign({}, va, { label: "A \u00b7 " + tt(va.label) }), Object.assign({}, vb, { label: "B \u00b7 " + tt(vb.label) })];
    if (cmpIsOrig(va)) two[0].label = va.label;        // HERESY 2063: «the original» stays first and named so, Blind leaves it as it is
    if (cmpIsOrig(vb)) two[1].label = vb.label;
    openCompare(take.label || take.name, two, 0);
    return true;
  }
  // HERESY 1415: the same player for any takes (a take's namesakes, the Librarian's checked ones): versions [{label, group, url, path, seconds, take}]
  // HERESY 1425 (Viktor 13.10.2026: «Попап сравнения можешь сделать на 1200px ширины и с wavesurfer wave? Стяжка ширины при утирании в ширину
  // заскейленного экрана»; «добавь лайк, дизлайк и заезду. Галочку "скрыть дизлайк" как в Суно»): 1200 px wide, narrower with the window; the
  // playing version's wave (the server's peaks of a take, a file's own read in the page) is the seek bar, played part lit; each take its
  // thumbs and star (the Librarian's own), the disliked hidden when so ticked (kept for the next time); a version disliked while it plays
  // gives way to the next one shown, from the same second
  var CMP_HIDE = "yue2.cmpHideDisliked";
  // HERESY 1995 (Viktor 01.11.2026: «"Скрыть дизлайкнутые" с его чекбоксом переделай на пальчик вниз. Если нажат - показываем, если грейскейлом -
  // скрыто… По умолчанию сделай нескрытыми, но в локал сторидж память о позиции кнопки»)
  var CMP_SHOW = "yue2.cmpShowDisliked", CMP_KEEP = "yue2.cmpKeepSecond";
  var CMP_BLIND = "yue2.cmpBlind";                     // HERESY 2009 (Viktor 01.11.2026: «Кнопка ВСЛЕПУЮ не запоминается в сравнении»)
  // HERESY 2063 (Viktor 05.11.2026: «если есть в названии трека `the original`, мы не скрываем его, а тасуем только остальные, что выбраны. Тогда я точно буду видеть, где оригинал в слепой прослушке»): a version whose title
  // holds «the original», in any case, is the original: Blind leaves it as it is, first
  // HERESY 2074 (Viktor 05.11.2026: «Давай, быстрецом гоним всё до и для среза 2.0.6»): «the original» as whole words, any case («Breathe Original», «The Originality» are none)
  function cmpIsOrig(v) { return /\bthe\s+original\b/i.test(String((v && v.label) || "")); }
  function cmpGet(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function cmpPut(k, v) { try { if (v == null) localStorage.removeItem(k); else localStorage.setItem(k, v); } catch (e) { /* private */ } }
  function cmpHide() { return cmpGet(CMP_SHOW) === "0"; }
  function cmpKeep() { return cmpGet(CMP_KEEP) !== "0"; }   // a switch keeps the second unless told to start from the start
  // where a switch starts the other version: the second it left, or 0 when told so or when the one left had ended
  function cmpStartAt(t, d, ended, keep) { return !keep || ended || (d > 0 && t >= d - 0.25) ? 0 : t; }
  // ⏪ ⏩ as the player's own: to the last or the next mark of every step seconds (Engine → Defaults, 15 s)
  function cmpStep() { var v = +cmpGet("yue2.seekBtn"); return v > 0 && v <= 600 ? v : 15; }
  function cmpSeek(t, step, dir, d) { var x = dir > 0 ? (Math.floor(t / step + 1e-6) + 1) * step : Math.floor((t - 0.5) / step) * step; return Math.max(0, d > 0 ? Math.min(x, Math.max(0, d - 0.05)) : x); }
  // the ruler's ticks: a minute the tallest, then 30 s and 15 s, the seconds the lowest, thinned on a long take (every 2, 3 or 5 s, or none)
  // HERESY 2000: the marks a take's note holds, «1:23 — a word» each on a line: [seconds, its word]
  // HERESY 2296 (Viktor 09.11.2026: «Добавь миллисекунды сюда в волну… И можно тоже с флажком выделять и флаговать целый сегмент»): «0:11.347 — a word»
  // to the millisecond (the old «1:23 — a word» read as before), and a stretch «0:11.347–0:12.120 — a word»: [start, word] or [start, word, end]
  var MARK_RE = /^(\d+):(\d\d)(?:\.(\d{1,3}))?(?:\s*[\u2013-]\s*(\d+):(\d\d)(?:\.(\d{1,3}))?)?\s+\u2014\s*(.*)$/;
  function cmpSec(m, s, ms) { return +m * 60 + +s + (ms ? +("0." + ms) : 0); }
  function cmpMarkLines(note) {
    var out = [];
    String(note || "").split("\n").forEach(function (ln, i) {
      var m = MARK_RE.exec(ln.replace(/\r$/, ""));
      if (!m) return;
      var t = cmpSec(m[1], m[2], m[3]), e = m[4] != null ? cmpSec(m[4], m[5], m[6]) : null;
      if (e != null && e < t) { var x = t; t = e; e = x; }
      out.push({ line: i, t: t, e: e != null && e > t ? e : null, word: m[7] });
    });
    return out;
  }
  function cmpMarks(note) { return cmpMarkLines(note).map(function (k) { return k.e != null ? [k.t, k.word, k.e] : [k.t, k.word]; }); }
  // a second of one version as the same music's second in another, each placed by its sound against the first (off: its lag, seconds)
  function cmpShift(t, offFrom, offTo) { return Math.max(0, t - offFrom + offTo); }
  function cmpTicks(d, w) {
    var pps = d > 0 ? w / d : 0, every = pps >= 4 ? 1 : pps >= 2 ? 2 : pps >= 1.2 ? 3 : pps >= 0.6 ? 5 : 0, out = [];
    for (var s = 0; s <= Math.floor(d); s++) {
      var k = s % 60 === 0 ? 4 : s % 30 === 0 ? 3 : s % 15 === 0 ? 2 : every && s % every === 0 ? 1 : 0;
      if (k) out.push([s, k]);
    }
    return out;
  }
  function cmpPeaks(v) {
    var decode = function () {
      var Off = window.OfflineAudioContext || window.webkitOfflineAudioContext;
      if (!Off) return null;
      return fetch(v.url).then(function (r) { if (!r.ok) throw new Error(r.status); return r.arrayBuffer(); })
        .then(function (buf) { return new Off(1, 1, 44100).decodeAudioData(buf); })
        .then(function (au) {                          // HERESY 2997: each channel (the left alone before), the louder of the two as the one list
          var chs = [au.getChannelData(0)].concat(au.numberOfChannels > 1 ? [au.getChannelData(1)] : []), n = 900, step = Math.max(1, Math.floor(chs[0].length / n)), out = [], two = [[], []];
          for (var k = 0; k < n; k++) {
            var mm = [0, 0];
            for (var c = 0; c < chs.length; c++) { var ch = chs[c]; for (var j = k * step, e = Math.min(ch.length, j + step); j < e; j += 4) { var x = Math.abs(ch[j]); if (x > mm[c]) mm[c] = x; } }
            out.push(Math.max(mm[0], mm[1])); two[0].push(mm[0]); two[1].push(mm[1]);
          }
          if (chs.length > 1) out.ch = two;
          return out;
        });
    };
    if (!v.take) return Promise.resolve().then(decode);
    return fetch("/library/peaks?name=" + encodeURIComponent(v.take)).then(function (r) { return r.ok ? r.json() : null; })
      .then(function (p) {
        if (!(p && p.peaks && p.peaks.length)) return decode();
        var ask = window.ruachPeakChannels ? window.ruachPeakChannels(v.take, p) : Promise.resolve(p);   // HERESY 2997: its channels, the lab's when the file has none
        return Promise.race([ask, new Promise(function (ok) { setTimeout(function () { ok(p); }, 4000); })]).then(function (q) {
          var out = p.peaks.slice(), c = q && Array.isArray(q.channels) && q.channels.length === 2 ? q.channels : null;
          if (c && (c[0] || []).length === out.length && (c[1] || []).length === out.length) out.ch = c;
          return out;
        });
      }, decode);
  }
  function openCompare(title, versions, active) {
    if (!versions || !versions.length) return;
    var hk = state.hooks || {};
    // HERESY 2044: the player's take, playing, goes on here from its second (and the version playing goes back there when the window closes)
    var main = hk.playingAt ? hk.playingAt() : null, mainAt = -1;
    if (main && main.playing) versions.forEach(function (v, i) { if (mainAt < 0 && v.take && v.take === main.name) mainAt = i; });
    if (hk.pauseMain) hk.pauseMain();
    active = Math.max(0, Math.min(versions.length - 1, mainAt >= 0 ? mainAt : active || 0));
    var audios = versions.map(function (v) { var a = new Audio(); a.preload = "metadata"; a.src = v.url; a.dataset.oneSound = "compare"; a.dataset.take = v.take || ""; a.dataset.specUrl = v.url; return a; });   // HERESY 1476: they hand over among themselves; HERESY 2849: the take and its address for the live spectrum
    // HERESY 1871: a take's Opus the lab cannot make: its FLAC, as the footer's player does. HERESY 3313 (the coordinator 08.12.2026, after 3314: a version
    // stayed silent after a Studio restart until the window was opened again): a stream cut is no missing route. The address that failed is asked again
    // first (two bytes, 5 s); a refusal (a 4xx, a 500 or 501) goes to the FLAC as before; no answer, or the engine's 502, 503 or 504 for a lab away, is
    // the Studio gone for a moment: asked every 2 s (90 s at most, 15 s for a lab that stays away), and once it answers the same address plays again from
    // its second, playing if it is the version heard and the window means to play. An address mended in the last minute that fails again, or a 200 for an
    // element that did not lose its connection (a file the browser cannot play), goes to the FLAC at once
    var cutBack = {};
    function cutAnswer(url) {
      var ctl = new AbortController(), timer = setTimeout(function () { ctl.abort(); }, 5000);
      return fetch(url, { headers: { Range: "bytes=0-1" }, cache: "no-store", signal: ctl.signal }).then(function (r) {
        clearTimeout(timer);
        if (r.body) r.body.cancel().catch(function () { /* gone already */ });
        return r.status;
      }, function () { clearTimeout(timer); return 0; });
    }
    audios.forEach(function (a, i) {
      a.addEventListener("error", function () {
        var v = versions[i];
        var src = a.getAttribute("src") || "";
        if (/^blob:/.test(src)) return;                  // a version in memory (its flag stays when a network address comes back: the address is what failed)
        var t = a.currentTime || 0, was = !a.paused || (i === active && wantPlay), wantAt = wantPlay, t0 = Date.now(), lab = 0, waited = false;
        var net = !!a.error && a.error.code === 2;
        var flac = function () {
          if (!v.flac || v.url === v.flac || a.dataset.cached === "1") return;
          v.url = v.flac; a.src = v.flac;
          if (t) a.addEventListener("loadedmetadata", function () { try { a.currentTime = t; } catch (e) { /* not seekable yet */ } }, { once: true });
          if (was) a.play().catch(function () {});
        };
        if (!/^\/(?:lab|library)\//.test(src) || t0 - (cutBack[src] || 0) < 60000) return flac();
        (function ask() {
          cutAnswer(src).then(function (st) {
            if (!back.isConnected || (a.getAttribute("src") || "") !== src) return;   // closed, or another address since
            var away = st === 0 || st === 502 || st === 503 || st === 504;
            lab = away && st ? lab || Date.now() : 0;
            if (away && Date.now() - t0 < 90000 && !(lab && Date.now() - lab > 15000)) { waited = true; setTimeout(ask, 2000); return; }
            if (away || st >= 400 || !(waited || net)) return flac();
            cutBack[src] = Date.now();
            a.src = src;
            a.addEventListener("loadedmetadata", function () {
              try { if (t > 0) a.currentTime = t; } catch (e) { /* not seekable yet */ }
              if (i === active && (wantPlay || (was && wantPlay === wantAt))) a.play().catch(function () {});   // playing as the error came, and no pause asked since
            }, { once: true });
          });
        })();
      });
    });
    // HERESY 1504: a take rated through the Librarian's hooks, a file made from one through the lab's marks
    var byTake = !!(hk.rating && hk.rate);
    var rated = (byTake && versions.some(function (v) { return v.take; })) || versions.some(function (v) { return v.mark; });
    var rateable = function (v) { return (byTake && v.take) || v.mark; };
    var rOf = function (v) { return v.take ? (byTake ? hk.rating(v.take) || 0 : 0) : v.mark ? markOf(v.mark).rating || 0 : 0; };
    var favAsked = {};                                   // HERESY 1724: a star as asked, painted at once while the lab answers
    var fOf = function (v) { var k = v.take || v.mark; if (k && k in favAsked) return favAsked[k]; return v.take ? !!(hk.favorite && hk.favorite(v.take)) : v.mark ? !!markOf(v.mark).fav : false; };
    var setFav = function (v, on) {
      var k = v.take || v.mark; favAsked[k] = !!on;
      var p = v.take ? (hk.setFavorite ? hk.setFavorite(v.take, !!on) : (fOf(v) !== !!on && hk.toggleFavorite ? hk.toggleFavorite(v.take) : null)) : putMark(v.mark, { fav: !!on });
      var done = function () { delete favAsked[k]; paintRates(); };
      if (p && p.then) p.then(done, done); else done();
      return p;
    };
    var noteOf = function (v) { return v.take && hk.note ? hk.note(v.take) || "" : ""; };
    var hideDis = rated && cmpHide();
    var ico = function (n) { return window.HeresyIcons && window.HeresyIcons.ui ? window.HeresyIcons.ui(n) : (n === "pause" ? "❚❚" : "▶"); };
    var rateHtml = function (v) {
      if (!rated || !rateable(v)) return "";
      return '<span class="cmp-rate"><button type="button" class="coll-act" data-cmp-rate="1" aria-label="Like">' + ico("like") + "</button>" +
        (v.take && window.HeresyCollection && window.HeresyCollection.markBtns ? window.HeresyCollection.markBtns(v.take) : "") +   // HERESY 1871: 🔥 💎 after 👍, as on the cards
        // HERESY 2063 (Viktor 04.11.2026: «В сравнении поменяй местами на треках кнопку дизлайка и звезды. И со сторон дизлайка дай отступ в 5px»): ☆ before 👎, 👎 5 px off each side (app.css)
        (v.mark || hk.favorite ? '<button type="button" class="coll-act fav" data-cmp-fav="1" aria-label="Favourite">' + ico("star") + "</button>" : "") +
        '<button type="button" class="coll-act" data-cmp-rate="-1" aria-label="Dislike">' + ico("dislike") + "</button>" +
        (v.take && hk.note && hk.setNote ? '<button type="button" class="coll-act cmp-note" data-cmp-note="1" aria-label="Note" data-tip="A note on this take">' + ico("note") + "</button>" : "") + "</span>";   // HERESY 1724
    };
    // HERESY 1995 (Viktor: «переключатель "при переключении на другой трек держаться текущего таймстемпа или другой трек с самого начала"»)
    var KEEP_SVG = '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true">' +
      '<path d="M3 7h7M3 17h7M14 7h7M14 17h7M12 3v18"/></svg>';
    var KEEP_TIP = "Lit: a switch to another version keeps the second. Grey: the other version starts from its start";
    var DIS_TIP = "The disliked versions: lit, they are in the list; grey, they are hidden. Remembered";
    var CMP_ALIGN = "yue2.cmpAlign", ALIGN_SVG = '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true">' +
      '<path d="M2 8h3l2-3 2 6 2-3h4M9 16h3l2-3 2 6 2-3h4M5 3v18"/></svg>';
    // HERESY 2281 · 2286: a version picked for First and second on its row (its order in the square, 1 to 4: the others measured against 1), and the strip's button that runs it
    // HERESY 3340: the window puts the original first when one is picked, and any can be made 1 there
    var PICK_HTML = '<button type="button" class="coll-act cmp-pick" data-cmp-pick="1" aria-pressed="false" aria-label="Pick for First and second" data-tip="Pick it for First and second, up to four: numbered 1 to 4 as picked, 1 the one the others are measured against (the original first, if one is picked); in its window any can be made 1; a fifth takes the place of the oldest">' +
      '<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><rect x="4" y="4" width="16" height="16" rx="3.5" fill="none" stroke="currentColor" stroke-width="1.8"/></svg><span class="cmp-pick-n mono" aria-hidden="true"></span></button>';
    var AB_SVG = '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><path d="M3 19V10M6.5 19V6M10 19v-5M12 3v18M14 19v-8M17.5 19V8M21 19v-4"/></svg>';
    // HERESY 3313: «two ears», centred in the strip's free room and shown only while the two versions picked share their latents (two decoders of one music,
    // the lab's /ears says so); its button opens the mode (heresy-ears.js), L R M beside it say what each ear takes from its version (kept)
    function cmpTitle(title) {                         // HERESY 3313: «Compare · {0}» translated around the title, the title the user's (translate="no")
      var f = tt("Compare · {0}"), k = f.indexOf("{0}");
      if (k < 0) f = "Compare · {0}", k = f.indexOf("{0}");
      return esc(f.slice(0, k)) + '<span class="cmp-title-name" translate="no">' + esc(title) + "</span>" + esc(f.slice(k + 3));
    }
    var EARS_TIP = "Both versions picked at once: the first in the left ear, the second in the right, from one second and at equal loudness; beside it what each ear takes from its version: its left channel, its right or its mono sum. Lit for two versions of the same latents or the same music tokens (two decoders, or two NAR saves, of one music)";
    // HERESY 3313 (Viktor 07.12.2026 ~23:30: «Чтобы не гадать, если нет матчинга, пусть они висят в баре, но неактивные, и поясняющий тултип»): why the group is grey,
    // in its tips and on a click
    var EARS_WHY = {
      pick: "Two ears: pick two versions with their squares on the rows, two of the same latents or the same music tokens (two decoders, or two NAR saves, of one music)",
      many: "Two ears takes two versions, no more: leave two picked",
      take: "Two ears takes two takes of the library: a file of a tree or a mark keeps neither latents nor music tokens",
      ask: "Asking the lab whether the two share their latents or their music tokens…",
      other: "These two share neither latents nor music tokens: two ears is for one music, decoded twice or through two NAR saves",
      "no-latents": "One of the two keeps neither latents nor music tokens (made before they were kept, or imported): the lab cannot tell it is the same music",
      rate: "The two are at different sample rates: two ears plays them on one timeline",
      audio: "One of the two has no sound the lab can read",
      route: "The lab does not know this route yet: restart the lab (it was started before two ears came)",
      lab: "The lab did not answer: two ears needs the lab"
    };
    var EARS_SRC = { L: "The left channel of each version: the first one's in the left ear, the second one's in the right", R: "The right channel of each version", M: "The mono sum of each version, (L+R)/2: nothing of the stereo lost" };
    var EARS_HTML = '<span class="ears-grp" role="group" aria-label="Two ears" data-why="pick"><button type="button" class="ears-go" data-cmp="ears" aria-label="Two ears" aria-disabled="true" data-tip-head="Two ears" data-tip="' + EARS_WHY.pick + '">' +
      (window.HeresyEars ? window.HeresyEars.PHONES : "") + '</button><span class="ears-seg" role="group" aria-label="What each ear takes from its version">' +
      ["L", "R", "M"].map(function (s) { return '<button type="button" data-ears-src="' + s + '" aria-pressed="false" aria-disabled="true" data-tip="' + EARS_WHY.pick + '">' + s + "</button>"; }).join("") + "</span></span>";
    var AB_TIP = "First and second of the versions picked on their rows, two to four, measured against 1: the measures side by side, the spectrograms of each, the difference of a chosen pair, a verdict";
    var ALIGN_TIP = "Lit: each version placed by its own sound against the first (a print through gear comes back late), so a switch keeps the music. Grey: by the clock";
    var MARK_TIP = "Mark this moment (M): a word at this moment goes into the take's note to the millisecond, and a flag stands on the wave. Shift+drag on the wave flags a stretch; a double click on a flag or a stretch changes its word";   // HERESY 2296
    var BLIND_TIP = "Blind: the versions shuffled and named A, B, C…, all that tells them apart hidden; off, their names come back";
    var LOUD_WAVE = '<svg class="loud-wave" viewBox="0 0 44 18" preserveAspectRatio="none" aria-hidden="true"><path class="loud-body" d="M0 18 L0 13 L2 10 L4 12 L6 8 L8 11 L10 6 L12 10 L14 3 L16 9 L18 7 L20 11 L22 5 L24 9 L26 8 L28 12 L30 2 L32 8 L34 6 L36 10 L38 4 L40 9 L42 7 L44 12 L44 18Z"/><path class="loud-tips" d="M13.43 5 L14 3 L14.67 5Z M29.4 5 L30 2 L31 5Z M37.67 5 L38 4 L38.4 5Z"/></svg>';   // HERESY 2044b: the top of a wave, its tips red
    var LOUD_TIP = "As loud as before the cut came out: each take raised by its own measure (the level the old Peak clip raised to full scale, about 2 dB), the few peaks over it cut flat at full scale as that clip cut them; nothing else touches the sound, and the file stays as it is";   // HERESY 2037; 2835: no limiter
    // HERESY 2044 (Viktor 03.11.2026, «Для попапа сравнения»): Play on, Ring, Shuffle (off until lit, remembered), the window's volume to 150 %,
    // the wave coloured by its bands, the memory a graph (its ×2 wave and its Wide went with HERESY 3331)
    var CMP_ON = "yue2.cmpPlayOn", CMP_RING = "yue2.cmpRing", CMP_SHUF = "yue2.cmpShuffle", CMP_VOL = "yue2.cmpVol", CMP_SPEC = "yue2.cmpSpec";
    var ON_TIP = "Play on: when a version ends, the next one in the list plays from its start. Off by default; remembered";
    var RING_TIP = "Ring: after the last version the first comes again (Play on lights with it)";
    var SHUF_TIP = "Shuffle: each version once, by chance, then it stops; with Ring it goes round again (Play on lights with it)";
    var VOL_TIP = "Volume of this window, to 150 %: past 100 % it turns red and is heard once you let go, the peaks over full scale cut flat there as the old Peak clip cut them; a drag from below stops at 100 %, let go and drag again to go past it";   // HERESY 2835
    // HERESY 2996 (Viktor 25.11.2026: «волна без x2 высоты слишком низкая. Сделай дефолтной нашу 2x высоту…»): the wave 164 px (2094's ×2).
    // HERESY 3331 (Viktor 08.12.2026 ~13:54: «Предлагаю убрать x2 увеличитель волны waveform, с его кнопкой в шапке оверлея. Это будет оверкилл с x2 волны…
    // удали кнопку полного экрана в этом оверлее, и пусть этот режим будет единственным, с макс шириной в 1800 пикселов»): no ×2 and no Wide; the wave
    // 164 px, the window as wide as the screen lets it up to 1800 px (app.css, .cmp-back.is-cmp), so «Spectrum and harmonics» has its room under the strip
    // HERESY 2057 (Viktor 04.11.2026: «убери регулировку скорости воспроизведения. Для того оно и сравнение, чтобы углы не срезать»): every version at its own pace
    var SPEC_TIP = "The wave coloured by its bands: warm where the bass leads, amber in the middle, cold where the highs lead (against the take's own balance); remembered";
    var back = document.createElement("div");
    back.className = "cmp-back is-cmp";                 // HERESY 3331: this window's own width (the family tree and the playlist wear .cmp-back too)
    back.innerHTML = '<div class="cmp-box" role="dialog" aria-modal="true" aria-label="Compare the versions">' +
      // HERESY 3412 (Viktor 10.12.2026: «В сравнителе, из-за того, что у нас появился более внятный живой спектр, предлагаю убрать из шапки оверлея нашу копию спектра, что берём из мегаплеера.»): the head holds the title and its buttons only; 3010's and 3082's copy of
      // the player's live spectrum is gone, «Spectrum and harmonics» under the strip (3313, 3331) is the window's live spectrum
      '<div class="cmp-head">' +
      '<div class="cmp-head-t"><div class="cmp-title">' + cmpTitle(title) + '<span class="cmp-now-dot"></span><span class="cmp-now" translate="no"></span></div>' +   // HERESY 2043: the version playing
      '<div class="row-hint">' + (versions.length === 1 ? "One take · Space plays and pauses · ← → five seconds" : versions.length + " versions · a click (or its number) plays it from the same second · Space plays and pauses · ← → five seconds") + "</div></div>" +   // HERESY 3313: one take
      '<span class="cmp-head-r"><span class="cmp-head-b"><button type="button" class="cmp-loud mono" data-cmp="loud" aria-pressed="' + (cmpGet("yue2.oldLoud") === "1") + '" aria-label="As loud as before the cut" data-tip="' + LOUD_TIP + '">' +   // HERESY 2044b: in the head, its wave under it
      LOUD_WAVE + '<span class="loud-t">+dB</span></button></span>' +
      '<button type="button" class="btn ghost small" data-cmp="close">Close</button></span></div>' +
      '<div class="cmp-wavebox"><canvas class="cmp-wave" role="slider" aria-label="Position" tabindex="-1"></canvas><canvas class="cmp-over" aria-hidden="true"></canvas><span class="cmp-hover mono" hidden></span><span class="cmp-db mono" aria-hidden="true" translate="no"></span>' +
        '<span class="cmp-grip" data-grip="a" role="slider" tabindex="0" hidden aria-label="Loop start" data-tip="The loop\'s start: drag it, or ← → while it has the focus (0.1 s, with Shift 1 s)"></span>' +
        '<span class="cmp-grip" data-grip="b" role="slider" tabindex="0" hidden aria-label="Loop end" data-tip="The loop\'s end: drag it, or ← → while it has the focus (0.1 s, with Shift 1 s)"></span></div>' +   // HERESY 2289: the loop's grips   // HERESY 1995: the second under the pointer
      '<canvas class="cmp-ruler" aria-hidden="true"></canvas>' +   // HERESY 1995: a minute, 30 s, 15 s, a second
      '<div class="cmp-transport"><button type="button" class="cmp-play" data-cmp="play" aria-label="Play"></button>' +
      '<button type="button" class="cmp-skip" data-cmp="rew" aria-label="Back" data-tip="Back to the last mark, by the player\'s own step (Engine → Defaults)">' + ico("rewind") + "</button>" +
      '<button type="button" class="cmp-skip" data-cmp="fwd" aria-label="On" data-tip="On to the next mark, by the player\'s own step (Engine → Defaults)">' + ico("forward") + "</button>" +
      '<button type="button" class="cmp-keep cmp-mode" data-cmp="playon" aria-pressed="' + (cmpGet(CMP_ON) === "1") + '" aria-label="Play on" data-tip-head="Play on" data-tip="' + ON_TIP + '">' + ico("playon") + "</button>" +   // HERESY 2044
      '<button type="button" class="cmp-keep cmp-mode" data-cmp="ring" aria-pressed="' + (cmpGet(CMP_RING) === "1") + '" aria-label="Ring" data-tip-head="Ring" data-tip="' + RING_TIP + '">' + ico("repeat") + "</button>" +
      '<button type="button" class="cmp-keep cmp-mode" data-cmp="shuffle" aria-pressed="' + (cmpGet(CMP_SHUF) === "1") + '" aria-label="Shuffle" data-tip-head="Shuffle" data-tip="' + SHUF_TIP + '">' + ico("shuffle") + "</button>" +
      '<span class="cmp-time mono">0:00 / 0:00</span>' +   // HERESY 1724: now / length, one place
      '<span class="cmp-volbox" data-cmp="vol"><input type="range" class="cmp-vol" min="0" max="1.5" step="0.01" value="1" aria-label="Volume" data-tip="' + VOL_TIP + '"><span class="cmp-vol-n mono" hidden></span></span>' +   // HERESY 2044
      '<button type="button" class="cmp-keep cmp-g2" data-cmp="keep" aria-pressed="' + cmpKeep() + '" aria-label="Keep the second" data-tip-head="Keep the second" data-tip="' + KEEP_TIP + '">' + KEEP_SVG + "</button>" +   // HERESY 1995
      '<button type="button" class="cmp-keep" data-cmp="align" aria-pressed="' + (cmpGet(CMP_ALIGN) !== "0") + '" aria-label="Sync by sound" data-tip-head="Sync by sound" data-tip="' + ALIGN_TIP + '">' + ALIGN_SVG + "</button>" +   // HERESY 2000
      (hk.sheet && versions.some(function (v) { return v.take; }) ? '<button type="button" class="cmp-skip cmp-sheet-btn" data-cmp="sheet" aria-pressed="false" aria-label="Style and lyrics" data-tip="Its style and lyrics in a sheet beside the window: the version playing">' + ico("sheet-portrait") + "</button>" : "") +   // HERESY 1872, 2043: one, in the strip
      '<button type="button" class="cmp-skip" data-cmp="mark" aria-label="Mark this moment" data-tip="' + MARK_TIP + '">' + ico("flag") + "</button>" +
      '<button type="button" class="cmp-dis cmp-blind" data-cmp="blind" aria-pressed="' + (cmpGet(CMP_BLIND) === "1") + '" aria-label="Blind" data-tip="' + BLIND_TIP + '">' + ico("blind") + "</button>" +   // HERESY 2000; 2043: 🫣, by the flag
      '<button type="button" class="cmp-keep cmp-mode" data-cmp="spec" aria-pressed="' + (cmpGet(CMP_SPEC) === "1") + '" aria-label="Colours of the bands" data-tip-head="Colours of the bands" data-tip="' + SPEC_TIP + '">' + ico("spectrum") + "</button>" +   // HERESY 2044
      '<button type="button" class="cmp-skip cmp-ab" data-cmp="ab" aria-disabled="true" aria-label="First and second" data-tip="' + AB_TIP + '">' + AB_SVG + "</button>" +   // HERESY 2281
      // HERESY 3435: the picked rows into a workspace, moved, or to the trash, as the library's bar does it (its tips, its dialogs, its undo)
      '<button type="button" class="cmp-skip cmp-bulk" data-cmp="wsadd" aria-disabled="true" aria-label="Add to a workspace" data-tip="Add the checked to a workspace: the tree to choose from, a new one too">' +
        '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><path d="M12 10v6M9 13h6"/></svg></button>' +
      '<button type="button" class="cmp-skip cmp-bulk" data-cmp="wsmove" aria-disabled="true" aria-label="Move to a workspace" data-tip="Move the checked into a workspace and out of this one (out of every other in All Workspaces): the tree to choose from">' +
        '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><path d="M9 13h6M13 10l3 3-3 3"/></svg></button>' +
      '<button type="button" class="cmp-skip cmp-bulk" data-cmp="trash" aria-disabled="true" aria-label="To the trash" data-tip="To the trash: it gives them back until it is emptied">' +
        '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13M10 11v6M14 11v6"/></svg></button>' +
      '<span class="cmp-fill"></span>' + EARS_HTML + '<span class="cmp-fill"></span>' +   // HERESY 3313
      (rated ? '<button type="button" class="cmp-dis" data-cmp="dis" aria-pressed="' + !hideDis + '" aria-label="Disliked" data-tip="' + DIS_TIP + '">' + ico("dislike") + "</button>" : "") +   // HERESY 1995
      '<span class="cmp-cache cmp-mem" data-tip="Each version fetched whole into memory as the window opens: a switch plays from memory, not the network">' +   // HERESY 1621; 2044: a graph, its words in the tip
      '<svg class="cmp-mem-g" viewBox="0 0 4 18" aria-hidden="true"></svg><span class="cmp-mem-t"></span></span>' +
      "</div>" +
      '<div class="cmp-ana" hidden></div>' +   // HERESY 3313: one version's spectrum and harmonics (heresy-cmpspec.js)
      '<ol class="cmp-list">' + versions.map(function (v, i) {
        return '<li class="cmp-li" data-cmp-li="' + i + '"><button type="button" class="cmp-row" data-cmp-i="' + i + '"><span class="cmp-n mono">' + (i + 1) + '</span><span class="cmp-name" translate="no">' + esc(v.label) + '<span class="cmp-off mono" data-cmp-off="' + i + '" hidden></span></span>' +   // HERESY 2000: its lag
          '<span class="cmp-group">' + esc(v.group || "as YuE2 made it") + '</span><span class="cmp-lufs mono" data-cmp-lufs="' + i + '">\u2026</span><span class="cmp-dur mono">' + (v.seconds ? clock(v.seconds) : "") + "</span></button>" + PICK_HTML + rateHtml(v) + "</li>";   // 1550
      }).join("") + "</ol></div>";
    document.body.appendChild(back);
    var box = back.querySelector(".cmp-box"), wave = box.querySelector(".cmp-wave"), playBtn = box.querySelector(".cmp-play"), dragging = false;
    // HERESY 3288: the player's equalizer here too, one setting for every version (heresy-eq.js puts its button after the volume and its sign in the
    // head); taken away as the window closes. HERESY 3289: each version makes its copy with the curve as with its lift (ldMake, below), no Web Audio
    var eqOff = window.HeresyEq && window.HeresyEq.compare ? window.HeresyEq.compare(box) : null;
    // HERESY 3313 (Viktor 07.12.2026: «разрешить запускать сравнитель даже при выделении одного единственного трека и в таком режиме отключить функционал,
    // который для сравнения»): one take, Engine → Defaults → «Compare window with one take» on: what switches among versions and compares them put away
    box.classList.toggle("is-single", versions.length === 1);
    // HERESY 2057 (Viktor: «куда подевалась кнопка вывода второго оверлея листовкой сравниваемых треков?»): in Blind the sheet hid with the titles; it stays
    // when every version has the same style and lyrics (it tells nothing apart then), its name masked
    if (hk.sheet) Promise.all(versions.map(function (v) { return v.take ? Promise.resolve(hk.sheet(v.take)).catch(function () { return null; }) : Promise.resolve(null); })).then(function (ds) {
      var key = function (d) { return d ? String(d.style || "") + "\u0000" + String(d.lyrics || "") : null; }, k0 = key(ds[0]);
      box.classList.toggle("sheet-same", k0 !== null && ds.every(function (d) { return key(d) === k0; }));
    });
    if (cmpGet("yue2.cmpSpeed")) cmpPut("yue2.cmpSpeed", null);   // HERESY 2057: a speed kept by 2044d let go
    ["yue2.cmpTall", "yue2.cmpWide"].forEach(function (k) { if (cmpGet(k)) cmpPut(k, null); });   // HERESY 3331: ×2 and Wide gone, what they kept let go
    // HERESY 1550: each version's loudness, and the louder ones turned down to the quietest while «Equal loudness» is on
    var lufs = versions.map(function () { return null; });
    function levels() {
      var on = false, known = lufs.filter(function (x) { return x != null; }), lo = known.length ? Math.min.apply(null, known) : null;
      audios.forEach(function (a, i) {
        var l = lufs[i], g = on && l != null && lo != null ? Math.pow(10, (lo - l) / 20) : 1, el = box.querySelector('[data-cmp-lufs="' + i + '"]');
        a.volume = Math.max(0, Math.min(1, g * Math.min(1, VOL.v)));   // HERESY 2044: the window's own volume
        if (el) el.textContent = l == null ? (el.textContent === "\u2014" ? "\u2014" : "\u2026") : String(l.toFixed(1)).replace("-", "\u2212") + " LUFS" + (on && g < 0.994 ? " \u00b7 " + String((20 * Math.log10(g)).toFixed(1)).replace("-", "\u2212") + " dB" : "");
      });
    }
    versions.forEach(function (v, i) {
      var nm = v.take || (state.take && state.take.name) || "", p = v.take ? "" : v.path || "";
      if (!nm) return;
      fetch("/lab/loudness?name=" + encodeURIComponent(nm) + (p ? "&path=" + encodeURIComponent(p) : ""), { priority: "low" })
        .then(function (r) { return r.ok ? r.json() : null; })
        .then(function (j) { lufs[i] = j && j.lufs != null ? j.lufs : null; if (lufs[i] == null) { var el = box.querySelector('[data-cmp-lufs="' + i + '"]'); if (el) el.textContent = "\u2014"; } levels(); }, function () { /* no lab: as they are */ });
    });

    // HERESY 2000: each version placed by its sound against the first; a lag shown on its row when it is the same music
    var offs = versions.map(function () { return 0; });
    function off(i) { return cmpGet(CMP_ALIGN) !== "0" ? offs[i] || 0 : 0; }
    (function () {
      var r0 = versions[0], rn = r0.take || (state.take && state.take.name) || "", rp = r0.take ? "" : r0.path || "";
      if (!rn) return;
      versions.forEach(function (v, i) {
        var nm = v.take || (state.take && state.take.name) || "", p = v.take ? "" : v.path || "";
        if (!i || !nm) return;
        fetch("/lab/align?name=" + encodeURIComponent(nm) + (p ? "&path=" + encodeURIComponent(p) : "") + "&ref=" + encodeURIComponent(rn) + (rp ? "&ref_path=" + encodeURIComponent(rp) : ""), { priority: "low" })
          .then(function (r) { return r.ok ? r.json() : null; })
          .then(function (j) {
            if (!j || !(j.likeness >= 0.6) || Math.abs(j.lag_ms) < 20 || !back.isConnected) return;
            offs[i] = j.lag_ms / 1000;
            var el = box.querySelector('[data-cmp-off="' + i + '"]');
            if (el) { el.textContent = (offs[i] > 0 ? "+" : "\u2212") + Math.abs(offs[i]).toFixed(2) + " s"; el.hidden = false; el.dataset.tip = tt("Its sound comes this much later than the first version's; a switch keeps the music"); }
          }, function () { /* no lab: by the clock */ });
      });
    })();
    // HERESY 2000: an A–B loop dragged on the ruler (kept in the first version's clock, so it follows the music), a click there takes it off
    var loopA = null, loopB = null, rDrag = null;
    // HERESY 2281 (Viktor 09.11.2026: «…чекбоксами или SVG иконкой выбираешь два семпла в сравнении, и получаешь тот же анализ и графы, что в ноде
    // Огранщика»): two versions picked on their rows, the first before and the second after (a third takes the oldest one's place), the strip's
    // button runs 1991's analyzer on them; each named as its row names it now, so Blind's letters while Blind is on
    var abPick = [];
    function abPaint() {
      Array.prototype.forEach.call(box.querySelectorAll("[data-cmp-pick]"), function (p) {
        var at = abPick.indexOf(+p.closest("[data-cmp-li]").dataset.cmpLi);
        p.setAttribute("aria-pressed", String(at >= 0));
        p.querySelector(".cmp-pick-n").textContent = at >= 0 ? String(at + 1) : "";
      });
      var abBtn = box.querySelector('[data-cmp="ab"]');
      if (abBtn) abBtn.setAttribute("aria-disabled", String(abPick.length < 2));
      var withTake = abPick.some(function (i) { return versions[i] && versions[i].take; });   // HERESY 3435: a take's version, not a file of a tree
      Array.prototype.forEach.call(box.querySelectorAll(".cmp-bulk"), function (b) { b.setAttribute("aria-disabled", String(!withTake || !(window.HeresyCollection && window.HeresyCollection.bulkOn))); });
      earsGate(); anaGate();                             // HERESY 3313
    }
    function abToggle(i) {
      var at = abPick.indexOf(i);
      if (at >= 0) abPick.splice(at, 1); else { abPick.push(i); if (abPick.length > 4) abPick.shift(); }   // HERESY 2286: up to four
      abPaint();
    }
    function abSide(i) {
      var v = versions[i], nm = box.querySelector('[data-cmp-li="' + i + '"] .cmp-name'), c = nm ? nm.cloneNode(true) : null;
      if (c) Array.prototype.forEach.call(c.querySelectorAll(".cmp-off"), function (x) { x.remove(); });
      return { name: v.take || (state.take && state.take.name) || "", path: v.take ? "" : v.path || "", label: (c ? c.textContent : "").trim() || v.label };
    }
    // HERESY 3313: «two ears» for the two versions picked, when the lab says they share their latents; a file of a tree (no latents) never
    var earsAsk = 0, ears = { same: false, key: "", why: "", basis: "" };
    function earsSet(g, why) {                           // lit (why ""), or grey with its reason in every tip of the group and on a click
      var on = !why, say = on ? "" : tt(EARS_WHY[why] || EARS_WHY.lab);
      g.classList.toggle("on", on); g.dataset.why = why || "";
      var go = g.querySelector(".ears-go");
      go.setAttribute("aria-disabled", String(!on)); go.dataset.tip = on ? tt(EARS_TIP) : say;
      Array.prototype.forEach.call(g.querySelectorAll("[data-ears-src]"), function (b) { b.setAttribute("aria-disabled", String(!on)); b.dataset.tip = on ? tt(EARS_SRC[b.dataset.earsSrc]) : say; });
    }
    function earsGate() {
      var g = box.querySelector(".ears-grp"), tok = ++earsAsk;
      if (!g) return;
      if (abPick.length < 2) return earsSet(g, "pick");
      if (abPick.length > 2) return earsSet(g, "many");
      if (!abPick.every(function (i) { return versions[i].take && !versions[i].mark; })) return earsSet(g, "take");
      var pr = abPick.map(abSide), key = pr[0].name + "\n" + pr[1].name;
      if (ears.key === key) return earsSet(g, ears.same ? "" : ears.why || "other");
      earsSet(g, "ask");
      fetch("/lab/ears?v1=" + encodeURIComponent(pr[0].name) + "&v2=" + encodeURIComponent(pr[1].name), { priority: "low" })
        .then(function (r) {                             // a lab started before 2.2.0 answers «unknown path»; a take with no sound 404 too
          if (r.ok) return r.json();
          return r.json().catch(function () { return {}; }).then(function (j) { return { same: false, why: r.status === 404 ? (j && j.error === "unknown path" ? "route" : "audio") : "lab" }; });
        })
        .then(function (j) {
          if (tok !== earsAsk || !back.isConnected) return;
          var why = j && j.same ? "" : (j && j.why) || "lab";
          ears = { same: !why, key: why === "route" || why === "lab" ? "" : key, why: why, basis: (j && j.basis) || (j && j.same ? "latents" : "") };   // a lab not there is asked again
          earsSet(g, why);
        }, function () { if (tok === earsAsk) { ears = { same: false, key: "", why: "lab", basis: "" }; earsSet(g, "lab"); } });
    }
    function earsWhy() {                                 // a click on the grey group: its reason said
      var g = box.querySelector(".ears-grp");
      (window.HeresyToast || say)(tt(EARS_WHY[(g && g.dataset.why) || "pick"] || EARS_WHY.pick));
    }
    function earsSrcPaint() {
      var s = cmpGet("yue2.earsSrc") || "M";
      Array.prototype.forEach.call(box.querySelectorAll("[data-ears-src]"), function (b) { b.setAttribute("aria-pressed", String(b.dataset.earsSrc === s)); });
    }
    function earsOpen() {
      if (!window.HeresyEars) return;
      if (abPick.length !== 2 || !ears.same) return earsWhy();
      var picks = abPick.slice(), i1 = picks[0], pr = picks.map(abSide), a = cur();
      var t = cmpShift(a.readyState >= 1 ? a.currentTime || 0 : lastT, off(active), off(i1));   // the first one's own second
      wantPlay = false; a.pause(); paint();
      // HERESY 3324 (the verifier of 3320, 08.12.2026, at 3 Mbit/s: while the mode waited for its layouts the window went on with other versions, never with
      // the two picked, and its own paused element went on buffering 3–4 MB of its stream): while the mode is open the line is the two picked versions' (the
      // queue below), and the element heard here, not yet on its copy in memory, stops buffering its stream (its address back as the mode closes)
      earsPicks = picks.slice();
      if (!/^blob:/.test(a.getAttribute("src") || "")) { parked = { a: a, src: a.getAttribute("src") || "" }; a.removeAttribute("src"); a.load(); }
      if (cacheKick) cacheKick();
      var codec = /codec=opus192/.test(versions[i1].url) ? "opus192" : /codec=opus(&|$)/.test(versions[i1].url) ? "opus" : "";   // the player's own choice (1851)
      window.HeresyEars.open({ versions: [{ take: pr[0].name, path: pr[0].path }, { take: pr[1].name, path: pr[1].path }], labels: [pr[0].label, pr[1].label],
        at: t, seconds: versions[i1].seconds || 0, codec: codec, play: true, src: cmpGet("yue2.earsSrc") || "M", basis: ears.basis || "latents",
        volume: function () { return Math.min(1, VOL.v); },
        mark: function (which, at, word) {               // a line in the notes of the versions heard, each at its own second
          which.forEach(function (k) { var vi = picks[k - 1]; if (vi != null && versions[vi].take && hk.setNote) addMarkLine(versions[vi], clockMs(cmpShift(at, off(i1), off(vi))) + " \u2014 " + word); });
        },
        onSrc: earsSrcPaint,
        // HERESY 3320: a versions whole copy in this windows memory, for «only 1» and «only 2» (their own stereo): the mode fetches none of it again
        whole: function (k) { var vi = picks[k]; return vi != null && cached[vi] && /^blob:/.test(cached[vi]) ? cached[vi] : null; },
        // HERESY 3324: how far its copy has come (in, on its way, waiting its turn, or none to be had: then the mode asks the lab), for the mode's bar
        wholeLoad: function (k) { var vi = picks[k]; return vi == null ? null : { got: got[vi], size: size[vi], state: cached[vi] ? "in" : noWhole[vi] ? "none" : flight[vi] && !flight[vi].gone ? "loading" : "queued" }; },
        onClose: function (at) {                         // the window stays, at the second the mode was at
          earsPicks = null;
          if (!back.isConnected) return;
          if (parked) {                                  // HERESY 3324: its address back, or its copy if that came meanwhile
            var pa = parked.a, pi = audios.indexOf(pa);
            if (!pa.getAttribute("src")) { if (pi >= 0 && cached[pi]) useCached(pi); else if (parked.src) pa.src = parked.src; }
            parked = null;
          }
          if (cacheKick) setTimeout(cacheKick, 0);       // HERESY 3320: the versions not yet in memory fetched again (3324: those let go asked on where they stopped)
          var to = cur(), t2 = cmpShift(at, off(i1), off(active));
          try { to.currentTime = t2; } catch (e) { /* not seekable yet */ }
          if (to.readyState < 1) to.addEventListener("loadedmetadata", function () { try { to.currentTime = t2; } catch (e) { /* not seekable yet */ } }, { once: true });
          lastT = t2; paint(); box.focus();
        } });
    }
    // HERESY 3313 (Viktor 07.12.2026: «прикрутить полный спектр анализатор и сводку по гармоникам трека»): a version's spectrum as it plays and its harmonics
    // (heresy-cmpspec.js, the lab's own measures). HERESY 3331 (Viktor 08.12.2026 ~13:54: «Мне так понравился этот новый блок "Спектр и гармоники" в сравнителе,
    // что я бы попросил тебя сделать его закреплённым в сравнителе как прописанный в этом домике. Чтобы на каждом треке, который выбран и проигрывается, этот
    // блок был видим»): always in the window, for the version heard (active), whatever is picked and whatever Engine → Defaults says (its «Compare window with
    // one take» only lets one take open the window now). A switch names the new version at once and lets the one before go; the lab is asked for the new
    // one's measures only once the choice has rested ANA_REST ms (digits run through ten versions asking nothing) and once the version heard is whole in
    // memory (its own sound first: the window plays from memory, and on a slow line the frames, ~4 MB for three minutes, wait behind it), and never while
    // «two ears» is open over the window (3320, 3324: the line is the mode's; frames still on their way are let go, and nothing is drawn under it)
    var ana = null, anaAt = -1, ANA_REST = 350;
    function anaCovered() { return !!earsPicks || !!document.querySelector(".ear-back"); }
    function anaGate() {
      var slot = box.querySelector(".cmp-ana"), i = active, first = anaAt < 0;
      if (!slot) return;
      if (!window.HeresyCmpSpec) { slot.hidden = true; return; }
      if (ana && anaAt === i) return;
      if (ana) ana.stop();
      anaAt = i; slot.hidden = false;
      var sd = abSide(i);
      ana = window.HeresyCmpSpec.mount(slot, { version: { take: versions[i].take || "", name: sd.name, path: sd.path, label: sd.label, url: versions[i].url },
        rest: first ? 0 : ANA_REST, covered: anaCovered,
        mayAsk: function () { return !anaCovered() && !!(cached && (cached[i] || noWhole[i])); },
        waits: function () { return !(cached && (cached[i] || noWhole[i])); },
        time: function () { var c = cur(); return cmpShift(c.readyState >= 1 ? c.currentTime || 0 : lastT, off(active), off(i)); },
        playing: function () { return !cur().paused; } });
    }
    function anaLabel() {                                // HERESY 3331: the name as the version's row says it now (Blind's letter while Blind is on)
      if (ana && ana.label && anaAt >= 0) ana.label(abSide(anaAt).label);
    }
    function abRun() {
      if (abPick.length < 2) return (window.HeresyToast || say)(tt("Pick two to four versions on their rows first"));
      abOpen(abPick.map(abSide));
    }
    // HERESY 2000: blind: the shown order of the versions (a digit and ↑ ↓ follow it)
    var order = versions.map(function (v, i) { return i; });
    var peaks = [];
    // HERESY 2037: +dB here too, the player's setting: a version that is a take played as loud as the old Peak clip made it (its own measure),
    // its peaks over that level red at the wave's edges
    // HERESY 2835 (Viktor 18.11.2026: «Не режь наш плеер как маньяк!… к хуям выключая все обработки»): no graph any more (each version's
    // MediaElementSource and gain into one DynamicsCompressor, for the window's life once lifted): a version raised past its file plays a copy of its
    // whole copy in memory, every sample times its gain and cut flat at full scale as the old Peak clip cut (heresy-rsaudio.js), through its own <audio>
    // as before. The one playing is made first and put in at the same second; another when it is played (each version made ahead while there are
    // four or fewer); Play and a switch wait for a version's copy as they wait for its whole (2627); up to 100 % the elements' own volume
    var LD = { on: cmpGet("yue2.oldLoud") === "1", db: versions.map(function () { return 0; }), hot: versions.map(function () { return null; }),
               known: versions.map(function (v) { return !v.take; }), copies: versions.map(function () { return null; }), stale: [], used: versions.map(function () { return 0; }),
               making: {}, swaps: 0, why: "", timer: 0 };
    var LD_KEEP = 4;                                    // copies kept at most (a 6-minute take's is about 105 MB)
    // HERESY 3289 (Viktor 06.12.2026: «Я абсолютно против Web Audio»): the equalizer's curve made into each version's copy with its gain, one curve
    // for all (heresy-eq.js); a version needs a copy when its gain passes 1 or a curve is on, and a copy is its own only with the same gain and curve
    function ldEq() { return window.HeresyEq && window.HeresyEq.params ? window.HeresyEq.params() : null; }
    function ldSig() { var e = ldEq(); return e && window.RuachEq ? window.RuachEq.param(e.pre, e.g) : ""; }
    function ldNeed(g) { return g > 1 + 1e-6 || !!ldEq(); }
    function ldOwn(c, u, g) { return !!c && c.src === u && Math.abs(c.g - g) < 1e-9 && (c.eq || "") === ldSig(); }
    // HERESY 2044: the window's volume, to 150 %: to 100 % the elements' own, past it the lift's (2835)
    var VOL = { v: 1, from: null }, volKept = parseFloat(cmpGet(CMP_VOL));
    if (isFinite(volKept)) VOL.v = Math.max(0, Math.min(1.5, volKept));
    audios.forEach(function (a) { a.volume = Math.min(1, VOL.v); });
    function ldGain(i) { return (LD.on ? Math.pow(10, (LD.db[i] || 0) / 20) : 1) * Math.max(1, VOL.v); }
    // HERESY 2838 (Viktor 18.11.2026: «волна при переключении плашки в сравнителе не изменяется»): the wave drawn as the version is heard: its peaks
    // times its gain, cut at full scale as its copy cuts them (none when the lift cannot be made); the scale is the one the lifted versions need, lit or
    // dark, so +dB grows and shrinks the bars against marks that stay where they are (a take's +dB brings its loudest peaks to full scale: 0 dB, the scale +2)
    function ldLevel(i) { return window.RuachStudioAudio && !LD.why ? ldGain(i) : 1; }
    function ldReach(i) { return window.RuachStudioAudio && !LD.why ? Math.pow(10, (LD.db[i] || 0) / 20) * Math.max(1, VOL.v) : 1; }
    function ldSrc(i) {                                 // what version i plays: its whole copy, or that lifted (null while the lift is made or its +dB asked)
      var u = cached[i], g = ldGain(i), c = LD.copies[i];
      if (!u) return null;
      if (!window.RuachStudioAudio || LD.why) return u;
      if (LD.on && !LD.known[i]) return null;          // its +dB still on its way
      if (!ldNeed(g)) return u;
      return ldOwn(c, u, g) ? c.url : null;
    }
    function ldTrim() {                                 // past four copies the least played one goes (never the one playing, nor one waited for)
      LD.stale = LD.stale.filter(function (c) {
        var used = audios.some(function (a) { return a.getAttribute("src") === c.url; });
        if (!used) window.RuachStudioAudio.revoke(c.url);
        return used;
      });
      var have = [];
      LD.copies.forEach(function (c, i) { if (c) have.push(i); });
      have.sort(function (x, y) { return LD.used[x] - LD.used[y]; });
      while (have.length > LD_KEEP) {
        var j = have.filter(function (x) { return x !== active && x !== waitFor; })[0];
        if (j == null) break;
        have.splice(have.indexOf(j), 1);
        LD.stale.push(LD.copies[j]); LD.copies[j] = null;
      }
    }
    function ldMake(i) {                                // version i's copy at its gain and the curve now, one at a time, then put in (ldLanded)
      var u = cached[i], g = ldGain(i), eq = ldEq(), key = i + "|" + g + "|" + ldSig(), c0 = LD.copies[i];
      if (!u || !window.RuachStudioAudio || LD.why || (LD.on && !LD.known[i]) || !ldNeed(g)) return;
      var mine = !!eq && i === active && !!window.HeresyEq;   // the popup says the copy being made for the version playing, and its «over»
      if (ldOwn(c0, u, g)) { if (mine) window.HeresyEq.report({ copy: c0 }); return; }
      if (LD.making[key]) return;
      LD.making[key] = true;
      if (mine) window.HeresyEq.report({ making: true });
      window.RuachStudioAudio.render(u, g, eq).then(function (c) {
        delete LD.making[key];
        if (mine) window.HeresyEq.report({ making: false, copy: c });
        if (!back.isConnected) { window.RuachStudioAudio.revoke(c.url); return; }
        if (LD.copies[i]) LD.stale.push(LD.copies[i]);
        LD.copies[i] = c; LD.used[i] = Date.now();
        ldLanded(i); ldTrim(); ldAhead();
      }, function (e) {                                 // said, never silent: the versions play as they are
        delete LD.making[key];
        LD.why = String((e && e.message) || e);
        if (mine) window.HeresyEq.report({ making: false, why: LD.why });
        (window.HeresyToast || say)(tt(eq ? "The take plays as it is, without the curve: {0}" : "The take plays as it is, without its lift: {0}").replace("{0}", LD.why));
        ldLanded(i);
      });
    }
    function ldAhead() {                                // with four versions or fewer, each made ahead in the list's order once the one playing has its own
      if (versions.length > LD_KEEP || Object.keys(LD.making).length) return;
      for (var k = 0; k < order.length; k++) { var i = order[k]; if (cached[i] && (!LD.on || LD.known[i]) && ldSrc(i) === null) return ldMake(i); }
    }
    function ldPut(i, at, play) {                       // version i on its sound now, at a second, played on when it was
      var a = audios[i], u = ldSrc(i);
      if (!u || a.getAttribute("src") === u) return false;
      LD.swaps++;
      if (play) wantPlay = true;                        // playing: the window means to play on (a pause meanwhile says otherwise)
      a.src = u; a.dataset.cached = "1";
      a.addEventListener("loadedmetadata", function () {
        try { a.currentTime = at; } catch (e) { /* not seekable yet */ }
        if (play && a === cur() && wantPlay) a.play().catch(function () {});
      }, { once: true });
      paintCached(); ldTrim();
      return true;
    }
    function ldLanded(i) {                              // a copy made, or its +dB known: where it is waited for, it plays; the version playing goes on with it
      var a = audios[i];
      if (waitFor === i) return wholeIn(i);
      if (a === cur() && !a.paused) { if (!ldPut(i, a.currentTime || 0, true) && ldSrc(i) === null) ldMake(i); }
      else useCached(i);
      ldAhead();
    }
    function ldSync() {                                 // after +dB or the volume: the one playing at its new gain first, the others as they are played
      clearTimeout(LD.timer); LD.timer = 0;
      ldPaint(); drawWave();                            // HERESY 2838: the wave at its new level at once
      if (cached[active]) ldLanded(active);
      audios.forEach(function (x, j) { if (j !== active) useCached(j); });
      ldAhead();
    }
    function ldPaint() {
      var b = box.querySelector('[data-cmp="loud"]'), db = LD.db[active] || 0;
      if (!b) return;
      b.setAttribute("aria-pressed", String(LD.on));
      (b.querySelector(".loud-t") || b).textContent = LD.on && db >= 0.05 && !box.classList.contains("is-blind") ? "+" + db.toFixed(1) + " dB" : "+dB";   // HERESY 2044b
    }
    versions.forEach(function (v, i) {
      if (!v.take) return;
      fetch("/lab/take/wave?name=" + encodeURIComponent(v.take) + "&n=600").then(function (r) { return r.ok ? r.json() : null; }).then(function (w) {
        if (!w) return;
        LD.hot[i] = { n: 600, hot: w.hot || [], flats: w.over > 0 ? [] : (w.flats || []) };
        LD.db[i] = w.cut > 0 && w.cut < 1 ? Math.min(6, -20 * Math.log10(w.cut)) : 0;
        ldPaint(); drawWave();
      }, function () { /* no lab: no marks, no +dB */ }).then(function () {
        if (LD.known[i] || !back.isConnected) return;
        LD.known[i] = true; ldLanded(i);                // HERESY 2835: known (or not to come): its sound now
      });
      setTimeout(function () { if (!LD.known[i] && back.isConnected) { LD.known[i] = true; ldLanded(i); } }, 5000);   // HERESY 2835: five seconds at most
    });
    function cur() { return audios[active]; }
    function dur() { var a = cur(); return isFinite(a.duration) && a.duration > 0 ? a.duration : (versions[active].seconds || 0); }
    function shown(i) { return !(gone && gone[i]) && !(hideDis && rateable(versions[i]) && rOf(versions[i]) < 0); }   // 1504: a disliked branch too; 3435: a take gone
    // HERESY 3435: a version whose take is no longer in the library (to the trash from here or anywhere, or taken away) leaves the window: its row hidden,
    // its pick let go, the one playing handed to the next shown; asked at every library read («ruach-library») and when a version is chosen
    var gone = {};
    function dropGone() {
      var has = window.HeresyCompare && window.HeresyCompare.has, any = false;
      if (!has || !box.isConnected) return;
      versions.forEach(function (v, i) { if (v.take && !gone[i] && !has(v.take)) { gone[i] = 1; any = true; } });
      if (!any) return;
      Array.prototype.forEach.call(box.querySelectorAll(".cmp-li"), function (li) { if (gone[+li.dataset.cmpLi]) li.hidden = true; });
      abPick = abPick.filter(function (i) { return !gone[i]; });
      abPaint();
      if (gone[active]) {
        for (var k = 1; k < versions.length; k++) { var j = (active + k) % versions.length; if (shown(j)) return pick(j); }
        cur().pause();
      }
    }
    window.addEventListener("ruach-library", dropGone);
    // HERESY 1421 (Viktor 13.10.2026: «кликание обратно со второго трека на первый останавливает воспроизведение»): a version's play
    // resolves when it has loaded, and the old callback paused the one it had been switched from, which by then could be the
    // chosen one again; now whatever resolves last, every version but the chosen one is paused. And the second the switch
    // goes from is the last one known, not the 0:00 of a version whose length has not loaded yet
    var lastT = 0;
    function settle() { audios.forEach(function (a, i) { if (a !== cur()) { a.pause(); useCached(i); } }); paint(); }
    // HERESY 1621: every version whole in memory, the chosen one first; a version takes its copy unless it is the one playing
    var cached = versions.map(function () { return null; });
    // HERESY 2627 (Viktor 15.11.2026, on a bad road: «Рвёт звук, сука, даже в сравнителе»): a version plays from its whole copy, never from the
    // network: Play (or a switch while playing) waits until the copy is in, the button pulsing; a copy that cannot come streams as before
    var noWhole = versions.map(function () { return false; }), waitFor = -1;
    function useCached(i) {
      var a = audios[i], u = ldSrc(i);                 // HERESY 2835: its lifted copy when one is asked (none yet: it keeps what it has)
      if (!u || a.getAttribute("src") === u || (a === cur() && !a.paused)) return;
      var t = a.currentTime || 0;
      a.src = u; a.dataset.cached = "1";
      if (t) a.addEventListener("loadedmetadata", function () { try { a.currentTime = t; } catch (e) { /* not seekable yet */ } }, { once: true });
      paintCached();
      if (window.RuachStudioAudio) ldTrim();
    }
    function paintCached() {
      var n = audios.filter(function (a) { return a.dataset.cached === "1"; }).length, el = box.querySelector(".cmp-mem-t");   // HERESY 2044: the words under the graph, in its tip
      var mb = function (x) { return (x / 1048576).toFixed(x < 10485760 ? 1 : 0); }, have = (typeof got !== "undefined" ? got : []).reduce(function (s, x) { return s + x; }, 0),
          tot = (typeof size !== "undefined" ? size : []).reduce(function (s, x) { return s + x; }, 0);   // HERESY 1716: the megabytes in
      var words = (n === audios.length ? tt("all {0} in memory").replace("{0}", n) : tt("in memory: {0} of {1}").replace("{0}", n).replace("{1}", audios.length)) +
        (n < audios.length && have ? " \u00b7 " + (tot ? tt("{0} of {1} MB").replace("{0}", mb(have)).replace("{1}", mb(tot)) : tt("{0} MB").replace("{0}", mb(have))) : "");
      if (el) el.textContent = words;
      var wrap = box.querySelector(".cmp-mem");
      if (wrap) wrap.dataset.tip = words + " \u00b7 " + tt("Each version fetched whole into memory as the window opens: a switch plays from memory, not the network");
    }
    audios.forEach(function (a, i) { a.addEventListener("pause", function () { if (a === cur() && !a.ended) useCached(i); }); });   // HERESY 2044c: not at its end (the swap ate its «ended»)
    // HERESY 1716 (Viktor 22.10.2026: «Форсированную загрузку треков для сравнения, кеширование и прогресс бар, пока не загрузится, чтобы переключение
    // было моментальным»): every version fetched whole as the window opens, three at a time, the chosen one first, each read as it comes so a bar shows
    // the bytes and the line says the megabytes; a version streams as before only until its copy is in
    // HERESY 3289 (Viktor 06.12.2026: a dozen at once is forever on remote access, and their bars grew far too thin): two at a time, in the list's order
    // after the chosen one; each bar 4 px wide and 2 px apart, never squeezed, past 24 a second row; a version whole in memory a green dot in its row
    var got = versions.map(function () { return 0; }), size = versions.map(function () { return 0; }), cacheKick = null;
    // HERESY 3324: what came of a fetch let go (kept, asked on by Range), the fetches under way, the two versions «two ears» has the line for, the element
    // whose stream it stopped
    var part = versions.map(function () { return null; }), flight = {}, earsPicks = null, parked = null;
    function earsTell() { if (earsPicks && window.HeresyEars && window.HeresyEars.wholeChanged) window.HeresyEars.wholeChanged(); }
    function paintLoad() {                               // HERESY 2044 (Viktor: «динамичный SVG граф 1x3… полупрозрачно… не кнопка, а статистика»): a column a version, filled as it comes
      var g = box.querySelector(".cmp-mem-g");
      if (!g) return;
      var n = versions.length, H = 18, cw = 4, gap = 2, ROW = 24, cols = Math.min(n, ROW), rows = Math.ceil(n / ROW) || 1,   // HERESY 3289: 4 px, 2 apart
          W = cols * (cw + gap) - gap, HH = rows * (H + gap) - gap, out = "";
      for (var i = 0; i < n; i++) {
        var fr = cached[i] ? 1 : size[i] > 0 ? Math.min(1, got[i] / size[i]) : 0, x = (i % ROW) * (cw + gap), y0 = Math.floor(i / ROW) * (H + gap), fh = fr * H;
        out += '<rect class="cmp-mem-bg" x="' + x + '" y="' + y0 + '" width="' + cw + '" height="' + H + '" rx="1"/>' +
          '<rect class="cmp-mem-in' + (cached[i] ? " is-in" : "") + '" x="' + x + '" y="' + (y0 + H - fh).toFixed(2) + '" width="' + cw + '" height="' + fh.toFixed(2) + '" rx="1"/>';
      }
      g.setAttribute("viewBox", "0 0 " + W + " " + HH); g.style.width = W + "px"; g.style.height = HH + "px";
      g.innerHTML = out;
      Array.prototype.forEach.call(box.querySelectorAll(".cmp-row"), function (r) { r.classList.toggle("is-in", !!cached[+r.dataset.cmpI]); });   // HERESY 3289: the green dot
      box.querySelector(".cmp-mem").classList.toggle("is-full", cached.every(Boolean));
    }
    function fetchWhole(i) {
      // HERESY 3324: one let go (the line given to «two ears») keeps what came and is asked on from there by Range; a 200 to that: the whole again
      var ctl = window.AbortController ? new AbortController() : null, p = part[i] || (part[i] = { parts: [], type: "" }), from = got[i];
      var opt = function () { var o = ctl ? { signal: ctl.signal } : {}; if (from) o.headers = { Range: "bytes=" + from + "-" }; return o; };
      flight[i] = { ctl: ctl, gone: false };
      return fetch(versions[i].url, opt()).then(function (r) {
        if (!r.ok && !from && versions[i].flac && versions[i].url !== versions[i].flac) { versions[i].url = versions[i].flac; return fetch(versions[i].flac, opt()); }   // HERESY 1871
        return r;
      }).then(function (r) {
        if (!r.ok) throw new Error(r.status);
        if (from && r.status !== 206) { p.parts = []; got[i] = 0; from = 0; }
        p.type = p.type || r.headers.get("Content-Type") || "";
        var cr = /\/(\d+)\s*$/.exec(r.headers.get("Content-Range") || "");
        size[i] = cr ? +cr[1] : (+r.headers.get("Content-Length") || 0) + from;
        var whole = function () { return new Blob(p.parts, p.type ? { type: p.type } : undefined); };
        if (!r.body || !r.body.getReader) return r.arrayBuffer().then(function (b) { p.parts.push(new Uint8Array(b)); got[i] += b.byteLength; return whole(); });
        var reader = r.body.getReader();
        var pump = function () {
          return reader.read().then(function (x) {
            if (x.done) return whole();
            if (!back.isConnected) { try { reader.cancel(); } catch (e) { /* gone */ } throw new Error("closed"); }
            p.parts.push(x.value); got[i] += x.value.length; paintLoad(); paintCached();
            return pump();
          });
        };
        return pump();
      });
    }
    (function cacheAll() {
      // HERESY 3320: none begun while «two ears» is open over the window, so its layouts have the line; begun again as it closes. HERESY 3324 (the verifier of
      // 3320, 08.12.2026: eight versions, two picked on rows 4 and 6: the window went on with two others, 7.7 MB, while the mode waited, and never fetched the
      // picked ones, so the mode had the lab make them again): while the mode is open the two picked are fetched before anything else and any other under way
      // is let go (what came of it kept, asked on once the mode closes); with two picked they come right after the chosen one whenever the window fetches
      var live = function () { return Object.keys(flight).filter(function (k) { return !flight[k].gone; }).length; };
      var go = function () {
        if (!back.isConnected) return;
        if (earsPicks) Object.keys(flight).forEach(function (k) { if (earsPicks.indexOf(+k) < 0 && !flight[k].gone) { flight[k].gone = true; if (flight[k].ctl) flight[k].ctl.abort(); } });
        var rank = function (i) { return earsPicks ? 0 : i === active ? 0 : abPick.length === 2 && abPick.indexOf(i) >= 0 ? 1 : 2; };
        var order = versions.map(function (v, i) { return i; }).filter(function (i) { return !cached[i] && !noWhole[i] && !flight[i] && (!earsPicks || earsPicks.indexOf(i) >= 0); })
          .sort(function (x, y) { return rank(x) - rank(y) || x - y; });
        while (live() < 2 && order.length) start(order.shift());   // HERESY 3289: two at a time (three, a dozen were forever far away)
      };
      var start = function (i) {
        fetchWhole(i).then(function (b) {
          delete flight[i];
          if (!back.isConnected) return;
          cached[i] = URL.createObjectURL(b); part[i] = null; useCached(i); wantPeaks(i); wholeIn(i); if (window.RuachStudioAudio) ldAhead();   // HERESY 2835: lifted ahead
          earsTell();
        }, function () {
          var f = flight[i]; delete flight[i];
          if (f && f.gone) return;                       // HERESY 3324: let go for «two ears», its bytes kept
          noWhole[i] = true; part[i] = null; wholeIn(i); earsTell();   // this one streams as before
        }).then(function () { paintCached(); paintLoad(); go(); });
      };
      cacheKick = go;
      paintCached(); paintLoad(); go();
    })();
    function wantPeaks(i) {
      if (peaks[i] !== undefined) return;
      peaks[i] = null;
      cmpPeaks(cached[i] && !versions[i].take ? Object.assign({}, versions[i], { url: cached[i] }) : versions[i]).then(function (p) {   // HERESY 2094: a copy in memory read there
         peaks[i] = p && p.length ? p : "none"; drawWave(); }, function () { peaks[i] = "none"; drawWave(); });
    }
    // HERESY 2044 (Viktor: «где тектоника басов, а где сверлящая нежность верхов»): a take's three bands a stretch from the lab, each against the
    // take's own mean and squared to tell them apart, as shares: warm for the bass, amber for the middle, cold for the highs
    var bands = [], SPEC_LO = [214, 78, 52], SPEC_MID = [226, 168, 66], SPEC_HI = [92, 184, 236];
    function bandsNorm(B) {
      var mean = [0, 0, 0], k = 0;
      B.forEach(function (r) { if (r[0] + r[1] + r[2] > 0) { mean[0] += r[0]; mean[1] += r[1]; mean[2] += r[2]; k++; } });
      if (!k) return "none";
      mean = mean.map(function (x) { return x / k || 1e-6; });
      return B.map(function (r) {
        if (!(r[0] + r[1] + r[2] > 0)) return null;
        var w = r.map(function (x, j) { var q = x / mean[j]; return q * q; }), s = w[0] + w[1] + w[2];
        return s > 0 ? [w[0] / s, w[1] / s, w[2] / s] : null;
      });
    }
    function wantBands(i) {
      var v = versions[i];
      if (bands[i] !== undefined) return;
      if (!v.take) { bands[i] = "none"; return; }
      bands[i] = null;
      fetch("/lab/take/bands?name=" + encodeURIComponent(v.take) + "&n=600", { priority: "low" }).then(function (r) { return r.ok ? r.json() : null; })
        .then(function (j) { bands[i] = j && j.bands && j.bands.length ? bandsNorm(j.bands) : "none"; drawWave(); }, function () { bands[i] = "none"; });
    }
    // HERESY 2044 (Viktor: «кнопка автоплея с текущего и до конца, повтор по кольцу, плей в перемешку. По умолчанию всё выключено здесь»)
    function modeOn(k) { return cmpGet(k) === "1"; }
    function modePaint() {
      [["playon", CMP_ON], ["ring", CMP_RING], ["shuffle", CMP_SHUF]].forEach(function (p) { var b = box.querySelector('[data-cmp="' + p[0] + '"]'); if (b) b.setAttribute("aria-pressed", String(modeOn(p[1]))); });
    }
    function modeFlip(which) {
      var k = which === "playon" ? CMP_ON : which === "ring" ? CMP_RING : CMP_SHUF, on = !modeOn(k);
      cmpPut(k, on ? "1" : null);
      if (on && k !== CMP_ON) cmpPut(CMP_ON, "1");               // Ring and Shuffle play on
      if (!on && k === CMP_ON) { cmpPut(CMP_RING, null); cmpPut(CMP_SHUF, null); }   // and go out with it
      if (k === CMP_SHUF) heard = {};
      modePaint();
    }
    var heard = {};                                      // Shuffle: the versions heard in this round
    function nextUp() {                                  // the version after the one that ended, by the shown order; null at the end without Ring
      var list = order.filter(function (i) { return shown(i); });
      if (!list.length) return null;
      if (modeOn(CMP_SHUF)) {
        heard[active] = true;
        var left = list.filter(function (i) { return !heard[i]; });
        if (!left.length) {
          if (!modeOn(CMP_RING)) return null;
          heard = {}; heard[active] = true;
          left = list.filter(function (i) { return i !== active; });
          if (!left.length) return active;
        }
        return left[Math.floor(Math.random() * left.length)];
      }
      var at = list.indexOf(active);
      if (at < list.length - 1) return list[at + 1];
      return modeOn(CMP_RING) ? list[0] : null;
    }
    // HERESY 2094 (Viktor 05.11.2026: «зафиксим скейл волны с максимальным пиком в 4–6 dB… градации по dB прорисовать слева от волны и 1px рисочки
    // светлосерые через всю волну как слой-подложку. Мега плееры не трогаем»): every version drawn on one scale, not each against its own loudest peak (a
    // quieter original looked as «fat» as the decoders): the top a whole dB 4 to 5 dB over the loudest peak among the versions loaded (the server's peaks
    // and the page's own read are both full-scale levels); marks every 6 dB under the top, at the wave's left (.cmp-db), their lines 1 px under the bars
    // HERESY 2096 (Viktor 05.11.2026: «волна x2 даже меньше, чем раньше. И много свободного места сверху и снизу. Увеличь её на 10px сверху и
    // снизу»): the top 2 to 3 dB over the loudest peak (was 4 to 5): in the double-height box its bars reach 10 to 15 px further each way
    function scaleTop() {
      var top = 0;
      peaks.forEach(function (p, i) { if (p && p !== "none") { var g = ldReach(i); for (var k = 0; k < p.length; k++) if (Math.min(1, p[k] * g) > top) top = Math.min(1, p[k] * g); } });   // HERESY 2838
      if (!(top > 0)) return { amp: 1, db: 0 };
      var db = Math.ceil(20 * Math.log10(top) + 2);   // HERESY 2096
      return { amp: Math.pow(10, db / 20), db: db };
    }
    var dbKey = "";
    function dbMarks(ctx, w, h, top, dim) {
      var half = (h - 6) / 2, mid = h / 2, marks = [];
      for (var m = Math.floor((top.db - 1) / 6) * 6; m > top.db - 96; m -= 6) {
        var off = half * Math.pow(10, (m - top.db) / 20);
        if (off < 5) break;
        marks.push([m, off]);
      }
      ctx.globalAlpha = 0.3; ctx.fillStyle = dim;
      marks.forEach(function (mk) { ctx.fillRect(0, Math.round(mid - mk[1]), w, 1); ctx.fillRect(0, Math.round(mid + mk[1]) - 1, w, 1); });
      ctx.globalAlpha = 1;
      var el = box.querySelector(".cmp-db"), key = h + ":" + top.db;
      if (el && key !== dbKey) {
        dbKey = key;
        var lastY = -1e9;   // HERESY 2096: a label that would touch the one above it is left out (its line stays)
        el.innerHTML = marks.filter(function (mk) { var y = Math.round(mid - mk[1]); if (y - lastY < 10) return false; lastY = y; return true; }).map(function (mk) {
          return '<i style="top:' + Math.round(mid - mk[1]) + 'px">' + (mk[0] > 0 ? "+" + mk[0] : mk[0] < 0 ? "\u2212" + -mk[0] : "0") + "</i>";
        }).join("");
      }
      return marks;
    }
    function drawWave() {
      gripPaint();                                       // HERESY 2289
      var w = wave.clientWidth, h = wave.clientHeight, dpr = window.devicePixelRatio || 1;
      if (!w || !h) return;
      if (wave.width !== Math.round(w * dpr) || wave.height !== Math.round(h * dpr)) { wave.width = Math.round(w * dpr); wave.height = Math.round(h * dpr); }
      var ctx = wave.getContext("2d"), css = getComputedStyle(box), p = peaks[active], d = dur(), at = d ? Math.min(1, (cur().currentTime || 0) / d) : 0;
      var lit = css.getPropertyValue("--amber").trim() || "#d9a441", dim = css.getPropertyValue("--dim").trim() || "#888";
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, w, h);
      if (!p || p === "none") {
        if (dbKey) { dbKey = ""; var dbEl = box.querySelector(".cmp-db"); if (dbEl) dbEl.innerHTML = ""; }   // HERESY 2094: no wave, no marks
        var ocx = box.querySelector(".cmp-over");                           // HERESY 2920: nothing past full scale without a wave
        if (ocx && ocx.width) { ocx.getContext("2d").clearRect(0, 0, ocx.width, ocx.height); ocx.dataset.over = "0"; ocx.dataset.past = "0"; }
        ctx.fillStyle = dim; ctx.fillRect(0, h / 2 - 0.5, w, 1);
        ctx.fillStyle = lit; ctx.fillRect(0, h / 2 - 1, w * at, 2);
        if (window.ruachCrease) window.ruachCrease(ctx, wave, false);   // HERESY 3133
      } else {
        var k, top = scaleTop(), max = top.amp, lv = ldLevel(active);   // HERESY 2094: one scale for every version, its marks under the bars; 2838: its level as heard
        dbMarks(ctx, w, h, top, dim);
        var bars = Math.max(1, Math.floor(w / 3)), SB = cmpGet(CMP_SPEC) === "1" ? bands[active] : null;   // HERESY 2044: the bands' colours
        // HERESY 2920 (Viktor 20.11.2026, his screenshot of the window at ×2 and +2.4 dB: «Можно ли, не увеличивая высоту полоски, в которой волна,
        // выносить её пики, которые обрезаются, за пределы полосы?»): a peak the lift takes past full scale (the part the copy cuts flat as it plays) is
        // drawn whole, its part past full scale in the warning's colour, past the lane's own edges too, over what stands above and below it (.cmp-over, a
        // canvas OVER_E px taller each way that takes no click); the lane, its scale and its marks stay as they were
        var oc = box.querySelector(".cmp-over"), OVER_E = 40, octx = null, bad = css.getPropertyValue("--bad").trim() || "#d0563c", overN = 0, overMax = 0;
        if (oc) {
          var ow = w, oh = h + 2 * OVER_E;
          if (oc.width !== Math.round(ow * dpr) || oc.height !== Math.round(oh * dpr)) { oc.width = Math.round(ow * dpr); oc.height = Math.round(oh * dpr); }
          octx = oc.getContext("2d");
          octx.setTransform(dpr, 0, 0, dpr, 0, 0);
          octx.clearRect(0, 0, ow, oh);
        }
        if (SB === "none") SB = null;
        var two = p.ch && p.ch.length === 2 && p.ch[0].length === p.length && p.ch[1].length === p.length ? p.ch : null;   // HERESY 2997: the left above, the right below
        var PAN = !SB && two && window.ruachPan ? window.ruachPan.of(two, bars, p) : null;   // HERESY 3011: each stretch tinted by its pan (the bands' colours, lit, take its place)
        for (var x = 0; x < bars; x++) {
          var k0 = Math.floor(x * p.length / bars), k1 = Math.max(k0 + 1, Math.floor((x + 1) * p.length / bars)), m = 0, mu = 0, md = 0;
          for (k = k0; k < k1 && k < p.length; k++) { if (p[k] > m) m = p[k]; if (two) { if (two[0][k] > mu) mu = two[0][k]; if (two[1][k] > md) md = two[1][k]; } }
          if (!two) mu = md = m;
          var hu = Math.max(0.5, Math.min(1, mu * lv) / max * (h - 6) / 2), hd = Math.max(0.5, Math.min(1, md * lv) / max * (h - 6) / 2), played = (x + 0.5) / bars <= at, col = null;
          if (SB) {
            var q0 = Math.floor(x * SB.length / bars), q1 = Math.max(q0 + 1, Math.floor((x + 1) * SB.length / bars)), cl = 0, cm = 0, ch = 0, cn = 0;
            for (var q = q0; q < q1 && q < SB.length; q++) if (SB[q]) { cl += SB[q][0]; cm += SB[q][1]; ch += SB[q][2]; cn++; }
            if (cn) col = "rgb(" + [0, 1, 2].map(function (c) { return Math.round((cl * SPEC_LO[c] + cm * SPEC_MID[c] + ch * SPEC_HI[c]) / cn); }).join(",") + ")";
          }
          ctx.fillStyle = col || (PAN && (PAN[x] > 0.02 || PAN[x] < -0.02) ? window.ruachPan.mix(ctx, played ? lit : dim, PAN[x]) : played ? lit : dim);   // HERESY 3011
          ctx.globalAlpha = col && !played ? 0.45 : 1;
          ctx.fillRect(x * 3, h / 2 - hu, 2, hu + hd);
          ctx.globalAlpha = 1;
          if (octx && Math.max(mu, md) * lv > 1) {        // HERESY 2920: past full scale, the part the lift cuts: drawn on, past the lane if it reaches; 2997: each side its channel's
            var fu = mu * lv / max * (h - 6) / 2, fd = md * lv / max * (h - 6) / 2, y0 = h / 2 - fu + OVER_E, y1 = h / 2 - hu + OVER_E, top0 = Math.max(0, y0);
            var b1 = h / 2 + hd + OVER_E, b0 = Math.min(h + 2 * OVER_E, h / 2 + fd + OVER_E);
            octx.fillStyle = bad; octx.globalAlpha = played ? 0.95 : 0.6;
            if (mu * lv > 1 && y1 - top0 > 0.5) octx.fillRect(x * 3, top0, 2, y1 - top0);
            if (md * lv > 1 && b0 - b1 > 0.5) octx.fillRect(x * 3, b1, 2, b0 - b1);
            octx.globalAlpha = 1;
            overN++; overMax = Math.max(overMax, Math.max(0, Math.max(fu, fd) - h / 2));
          }
        }
        if (oc) { oc.dataset.over = String(overN); oc.dataset.past = String(Math.round(overMax)); }   // for the checks: bars cut, how far past the lane
        if (window.ruachCrease) window.ruachCrease(ctx, wave, !!two);   // HERESY 3133: the stereo's zero, the player's crease
        var H = LD.hot[active];                           // HERESY 2037: over the old cut's level, red at the top (2053); a flat top cut before 2007, amber
        if (H) {
          var hw = Math.max(1, Math.ceil(w / H.n)), bad = css.getPropertyValue("--bad").trim() || "#d0563c";
          [[H.flats, lit], [H.hot, bad]].forEach(function (mk2) {
            ctx.fillStyle = mk2[1];
            mk2[0].forEach(function (i) { var hx = Math.floor(i / H.n * w); ctx.fillRect(hx, 0, hw, 3); });   // HERESY 2053: at the top only
          });
        }
      }
      if (loopA != null && d) {                         // HERESY 2000: the loop's stretch
        var la = (loopA + off(active)) / d, lb = (loopB + off(active)) / d;
        ctx.globalAlpha = 0.16; ctx.fillStyle = lit; ctx.fillRect(Math.round(w * la), 0, Math.max(2, Math.round(w * (lb - la))), h); ctx.globalAlpha = 1;
      }
      if (d) {                                           // HERESY 2000: its marked moments; 2296: each with its time to the millisecond, a stretch a band
        var band = css.getPropertyValue("--patina").trim() || "#6fb3a8", lastX = -1e9;
        var bandDraw = function (a, b, alpha) {
          var x0 = Math.round(w * Math.min(1, a / d)), bw = Math.max(2, Math.round(w * Math.min(1, b / d)) - x0);
          ctx.fillStyle = band; ctx.globalAlpha = alpha; ctx.fillRect(x0, 0, bw, h);
          ctx.globalAlpha = 0.85; ctx.fillRect(x0, 0, bw, 3); ctx.globalAlpha = 1; ctx.fillRect(x0, 0, 1, h); ctx.fillRect(x0 + bw - 1, 0, 1, h);
          return x0;
        };
        ctx.font = "10px " + (css.getPropertyValue("--mono").trim() || "monospace"); ctx.textBaseline = "top";
        marksNow().sort(function (p, q) { return p.t - q.t; }).forEach(function (k) {
          var lx, label;
          if (k.e != null) { lx = bandDraw(k.t, k.e, 0.14) + 3; label = clockMs(k.t) + "\u2013" + clockMs(k.e); ctx.fillStyle = band; }
          else {
            var mx = Math.round(w * Math.min(1, k.t / d));
            ctx.fillStyle = lit; ctx.fillRect(mx, 0, 1, h);
            ctx.beginPath(); ctx.moveTo(mx, 0); ctx.lineTo(mx + 7, 3.5); ctx.lineTo(mx, 7); ctx.closePath(); ctx.fill();
            lx = mx + 9; label = clockMs(k.t);
          }
          var tw = ctx.measureText(label).width;
          if (lx > lastX + 4 && lx + tw <= w) { ctx.fillText(label, lx, k.e != null ? 5 : 0); lastX = lx + tw; }
        });
        var sel = segDrag || segPend;
        if (sel) bandDraw(Math.min(sel.a, sel.b), Math.max(sel.a, sel.b), 0.26);
      }
      ctx.fillStyle = lit; ctx.fillRect(Math.round(w * at) - 1, 0, 2, h);
      drawRuler();
    }
    function drawRuler() {                               // HERESY 1995
      var c = box.querySelector(".cmp-ruler"), w = c ? c.clientWidth : 0, h = c ? c.clientHeight : 0, dpr = window.devicePixelRatio || 1, d = dur();
      if (!w || !h) return;
      if (c.width !== Math.round(w * dpr) || c.height !== Math.round(h * dpr)) { c.width = Math.round(w * dpr); c.height = Math.round(h * dpr); }
      var ctx = c.getContext("2d"), css = getComputedStyle(box), ink = css.getPropertyValue("--muted").trim() || "#777", dim = css.getPropertyValue("--dim").trim() || "#aaa";
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, w, h);
      if (!d) return;
      var pps = w / d, LEN = [0, 0.22, 0.42, 0.6, 1];
      ctx.font = "10.5px " + (css.getPropertyValue("--mono").trim() || "monospace");
      ctx.textBaseline = "bottom";
      cmpTicks(d, w).forEach(function (tk) {
        var x = Math.min(w - 1, Math.round(tk[0] * pps));
        ctx.fillStyle = tk[1] >= 2 ? ink : dim;
        ctx.fillRect(x, 0, 1, Math.round(LEN[tk[1]] * (h - 1)));
        if (tk[0] && (tk[1] === 4 || (tk[1] === 3 && pps * 30 >= 70))) { ctx.fillStyle = ink; ctx.fillText(clock(tk[0]), x + 3, h); }
      });
    }
    function blindRow(v) { return box.classList.contains("is-blind") && !cmpIsOrig(v); }
    function paintRates() {
      if (!rated) return;
      Array.prototype.forEach.call(box.querySelectorAll(".cmp-li"), function (li) {
        var v = versions[+li.dataset.cmpLi];
        li.hidden = !shown(+li.dataset.cmpLi);
        if (!rateable(v)) return;
        // HERESY 3572 (A-17): in Blind a like, a star, a 🔥 or a note set before told which version was which: they show unlit until set anew here
        var veil = blindRow(v) && !v.blindSet, r = veil ? 0 : rOf(v);
        if (li.classList.contains("is-veiled") && !veil) { li.classList.remove("is-veiled"); if (v.take && window.HeresyCollection && window.HeresyCollection.paintMarks) window.HeresyCollection.paintMarks(v.take); }
        li.classList.toggle("is-veiled", veil);
        if (veil) li.querySelectorAll("[data-hmark]").forEach(function (b) { b.setAttribute("aria-pressed", "false"); });
        li.querySelectorAll("[data-cmp-rate]").forEach(function (b) { b.setAttribute("aria-pressed", String(+b.dataset.cmpRate === 1 ? r > 0 : r < 0)); });
        var f = li.querySelector("[data-cmp-fav]");
        if (f) f.setAttribute("aria-pressed", String(!veil && fOf(v)));
        var nb = li.querySelector("[data-cmp-note]");
        if (nb) { var nt = veil ? "" : noteOf(v); nb.dataset.tipOwn = nt ? "1" : ""; nb.setAttribute("aria-pressed", String(!!nt)); nb.dataset.tip = nt ? (nt.length > 1200 ? nt.slice(0, 1200) + "\n\u2026" : nt) : "A note on this take"; }   // HERESY 2043: 600, not 160; 2404: 1200
      });
      if (!shown(active)) {                                 // the one playing disliked and hidden: the next shown one goes on from its second
        for (var k = 1; k < versions.length; k++) { var j = (active + k) % versions.length; if (shown(j)) { pick(j); break; } }
      }
    }
    // HERESY 2362 (Viktor 11.11.2026: «Синхронизация сравнителя с мегаплеером… принял твоё решение. Так и сделай»): the footer's player under the veil
    // follows this window's clock without playing: the version in hand (a take; not Blind, its name would say which) loaded there paused, its wave,
    // playhead and time moving with this window's, the live spectrum hearing this window (2357); closed, the player goes on from this second in the same
    // moment, or stands paused there when this window was paused. One sound: this window's, then the player's
    function followMain() {
      if (!hk.follow || !back.isConnected) return;
      var v = versions[active], a = cur();
      hk.follow(v && v.take && !box.classList.contains("is-blind") ? v.take : "", a.readyState >= 1 ? (a.currentTime || 0) : lastT, !a.paused && !a.ended);
    }
    function paint() {
      var a = cur(), d = dur();
      if (a.readyState >= 1) lastT = a.currentTime || 0;
      var waiting = waitFor >= 0;                      // HERESY 2627: Play waits for the version's whole copy
      playBtn.innerHTML = ico(a.paused && !waiting ? "play" : "pause");
      playBtn.setAttribute("aria-label", waiting ? "Waiting for the whole version" : a.paused ? "Play" : "Pause");
      playBtn.classList.toggle("is-wait", waiting);
      box.querySelector(".cmp-time").textContent = clock(a.currentTime || 0) + " / " + (d ? clock(d) : "0:00");   // HERESY 1724
      wave.setAttribute("aria-valuenow", String(Math.round(a.currentTime || 0)));
      box.dataset.t = (a.currentTime || 0).toFixed(2);   // HERESY 2285: the playhead to the hundredth, for the checks
      var nowEl = box.querySelector(".cmp-now"), nowName = box.querySelector('[data-cmp-li="' + active + '"] .cmp-name');   // HERESY 2043: the head names it
      // HERESY 3332 (the verifier of 3331: in Hebrew the name ran into the title, its dot on the far side): the dot apart, outside the name's own direction, so it
      // stands between the two in a page of either direction; written only when it changes (3324)
      var nowTx = nowName ? nowName.textContent : "", nowDot = nowEl && nowEl.previousElementSibling;
      if (nowEl && nowEl.textContent !== nowTx) nowEl.textContent = nowTx;
      if (nowDot && nowDot.textContent !== (nowTx ? " \u00b7 " : "")) nowDot.textContent = nowTx ? " \u00b7 " : "";
      Array.prototype.forEach.call(box.querySelectorAll(".cmp-row"), function (r) {   // HERESY 2033: by the version a row holds, not its place (blind shuffles)
        var on = +r.dataset.cmpI === active;
        r.classList.toggle("is-on", on);
        r.classList.toggle("is-playing", on && !a.paused);
      });
      wantPeaks(active);
      if (cmpGet(CMP_SPEC) === "1") wantBands(active);  // HERESY 2044
      drawWave();
      ldPaint();                                         // HERESY 2037
      followMain();                                      // HERESY 2362
    }
    // HERESY 1872: a take's sheet beside the window: its style (five lines, scrolling) over its lyrics, the window a fifth narrower to its left,
    // the pair centred; its corner makes it wider and taller (kept), its text − + ⟲ (kept); it follows the version playing
    var sheet = null, SHEET_SIZE = "yue2.cmpSheetSize", SHEET_Z = "yue2.cmpSheetZoom";
    function sheetGet(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
    function sheetPut(k, v) { try { if (v == null) localStorage.removeItem(k); else localStorage.setItem(k, v); } catch (e) { /* the session's own */ } }
    function sheetZoom() { var k = parseInt(sheetGet(SHEET_Z) || "0", 10); return isFinite(k) ? Math.max(-2, Math.min(2, k)) : 0; }
    function sheetPaintZoom() {
      if (!sheet) return;
      var k = sheetZoom();
      sheet.el.style.setProperty("--sheet-t", String(Math.round(Math.pow(1.1, k) * 1000) / 1000));
      sheet.el.querySelector('[data-sheet-z="-1"]').disabled = k <= -2;
      sheet.el.querySelector('[data-sheet-z="1"]').disabled = k >= 2;
      sheet.el.querySelector('[data-sheet-z="0"]').disabled = k === 0;
    }
    function sheetFill(i) {
      if (!sheet) return;
      var v = versions[i], my = sheet.seq = (sheet.seq || 0) + 1, el = sheet.el;
      sheet.i = i;
      Array.prototype.forEach.call(box.querySelectorAll("[data-cmp-sheet]"), function (b) { b.setAttribute("aria-pressed", String(+b.closest("[data-cmp-li]").dataset.cmpLi === i)); });
      var sbOn = box.querySelector('[data-cmp="sheet"]'); if (sbOn) sbOn.setAttribute("aria-pressed", "true");   // HERESY 2043
      el.querySelector(".cmp-sheet-name").textContent = box.classList.contains("is-blind") && !cmpIsOrig(v) ? "\ud83e\udee3" : v.label;   // HERESY 2057: Blind, its name masked; 2063: an original's shown
      var put = function (d) {
        if (!sheet || sheet.seq !== my) return;
        var st = el.querySelector(".cmp-sheet-style"), ly = el.querySelector(".cmp-sheet-lyrics"), style = d && d.style ? String(d.style) : "", lyrics = d && d.lyrics ? String(d.lyrics) : "";
        st.classList.toggle("is-empty", !style);
        st.textContent = style || tt("No style");
        ly.classList.toggle("is-empty", !lyrics);
        ly.innerHTML = lyrics ? lyrics.replace(/\r\n?/g, "\n").split("\n").map(function (line) {
          return /^\s*\[[^\]]*\]\s*$/.test(line) ? '<span class="cmp-sheet-tag">' + esc(line) + "</span>" : esc(line);
        }).join("\n") : esc(tt("No lyrics"));
        ly.scrollTop = 0; st.scrollTop = 0;
      };
      var p = v.take && hk.sheet ? hk.sheet(v.take) : null;
      if (p && p.then) p.then(put, function () { put(null); }); else put(null);
    }
    function sheetOpen(i) {
      if (sheet) { if (sheet.i === i) return sheetClose(); return sheetFill(i); }
      var el = document.createElement("aside");
      el.className = "cmp-sheet";
      el.setAttribute("aria-label", "Style and lyrics");
      var ui = function (n) { return window.HeresyIcons && window.HeresyIcons.ui ? window.HeresyIcons.ui(n) : ""; };
      el.innerHTML = '<div class="cmp-sheet-head" data-tip="Drag its corner to make it wider and taller; a double click here puts its size back"><div class="cmp-sheet-title">' +
        '<span class="cmp-sheet-k">Style and lyrics</span><b class="cmp-sheet-name" translate="no"></b></div>' +
        '<span class="lyr-over-fs" role="group" aria-label="Text size"><button type="button" class="btn ghost small icon-btn" data-sheet-z="-1" aria-label="Smaller text" data-tip="Smaller text here">' + ui("text-smaller") +
        '</button><button type="button" class="btn ghost small icon-btn" data-sheet-z="1" aria-label="Larger text" data-tip="Larger text here">' + ui("text-larger") +
        '</button><button type="button" class="btn ghost small icon-btn" data-sheet-z="0" aria-label="The text as it starts" data-tip="The text as it starts">' + ui("text-reset") + "</button></span>" +
        '<button type="button" class="btn ghost small icon-btn" data-sheet="close" aria-label="Close the sheet (Esc)" data-tip="Close the sheet (Esc)">' + ui("x") + "</button></div>" +
        '<div class="cmp-sheet-label">Style</div><div class="cmp-sheet-style" translate="no"></div>' +
        '<div class="cmp-sheet-label">Lyrics</div><div class="cmp-sheet-lyrics" translate="no"></div>';
      var kept = null;
      try { kept = JSON.parse(sheetGet(SHEET_SIZE) || "null"); } catch (e) { kept = null; }
      if (kept && kept.w > 0 && kept.h > 0) { el.style.width = Math.round(kept.w) + "px"; el.style.height = Math.round(kept.h) + "px"; }
      back.appendChild(el);
      back.classList.add("has-sheet");
      sheet = { el: el, i: -1, w0: 0, h0: 0 };
      var r0 = el.getBoundingClientRect();
      sheet.w0 = r0.width; sheet.h0 = r0.height;
      if (window.ResizeObserver) {                       // its corner dragged: the size kept for the next time
        sheet.ro = new ResizeObserver(function () {
          if (!sheet || sheet.el !== el) return;
          var r = el.getBoundingClientRect();
          if (Math.abs(r.width - sheet.w0) > 2 || Math.abs(r.height - sheet.h0) > 2) { sheetPut(SHEET_SIZE, JSON.stringify({ w: Math.round(r.width), h: Math.round(r.height) })); sheet.w0 = r.width; sheet.h0 = r.height; }
          drawWave();
        });
        sheet.ro.observe(el);
      }
      el.querySelector(".cmp-sheet-head").addEventListener("dblclick", function (e) {
        if (e.target.closest("button")) return;
        sheetPut(SHEET_SIZE, null); el.style.width = ""; el.style.height = "";
        var r = el.getBoundingClientRect(); sheet.w0 = r.width; sheet.h0 = r.height;
      });
      el.addEventListener("click", function (e) {
        var z = e.target.closest("[data-sheet-z]"), c = e.target.closest('[data-sheet="close"]');
        if (c) return sheetClose();
        if (z) { var k = +z.dataset.sheetZ === 0 ? 0 : Math.max(-2, Math.min(2, sheetZoom() + +z.dataset.sheetZ)); sheetPut(SHEET_Z, k ? String(k) : null); sheetPaintZoom(); }
      });
      sheetPaintZoom();
      sheetFill(i);
      requestAnimationFrame(drawWave);
    }
    function sheetClose() {
      if (!sheet) return;
      if (sheet.ro) sheet.ro.disconnect();
      sheet.el.remove();
      sheet = null;
      back.classList.remove("has-sheet");
      Array.prototype.forEach.call(box.querySelectorAll("[data-cmp-sheet]"), function (b) { b.setAttribute("aria-pressed", "false"); });
      var sbOff = box.querySelector('[data-cmp="sheet"]'); if (sbOff) sbOff.setAttribute("aria-pressed", "false");   // HERESY 2043
      requestAnimationFrame(drawWave);
      box.focus();
    }
    function pick(i) {
      if (i < 0 || i >= audios.length || i === active) return;
      if (sheet && versions[i].take) sheetFill(i);       // HERESY 1872: the sheet follows the version playing
      var from = cur(), to = audios[i], t = from.readyState >= 1 ? (from.currentTime || 0) : lastT, playing = !from.paused;
      var tFrom = t;
      t = cmpStartAt(t, isFinite(from.duration) ? from.duration : 0, from.ended, cmpKeep());   // HERESY 1995
      if (t > 0) t = cmpShift(t, off(active), off(i));   // HERESY 2000: the same music's second, not the clock's
      // HERESY 2285 (Viktor 09.11.2026: «Когда в сравнителе выключена синхронизация по времени, риска выскакивает из сегмента выделения и становится на ноль в
      // другом треке. Это закон — держать риску в сегменте по всем переключениям и режимам синхронизации», and then: «При отключенном синхроне в сегменте …
      // должна спрыгивать в таком режиме без синхронизации по таймстемпам на начало сегмента, вровень повторяя общую задумку, а когда синхронизация включена,
      // двигаться при перемещении по трекам как задумано, синхронизируясь»): a loop on, a switch (a click, a digit, ↑ ↓, Blind or not) lands in it: with Keep
      // the second off at its start, as a switch without a loop starts from the start; with it on at the same second of the music (Sync by sound's lag
      // when that is on), and at the loop's start when that second is out of the loop
      if (loopA != null) {
        var LA = loopA + off(i), LB = loopB + off(i), tm = cmpShift(tFrom, off(active), off(i));
        t = cmpKeep() && tm >= LA && tm < LB - 0.05 ? tm : LA;
      }
      lastT = t;
      var place = function () { try { to.currentTime = Math.min(t, isFinite(to.duration) ? Math.max(0, to.duration - 0.05) : t); } catch (e) { /* not seekable yet */ } };
      active = i; LD.used[i] = Date.now();
      anaGate();                                         // HERESY 3331: «Spectrum and harmonics» follows the version heard
      var want = cached[i] ? ldSrc(i) : null;          // HERESY 2835: its sound for now (its whole, or that lifted) in before its second
      if (want && to.getAttribute("src") !== want) { to.src = want; to.dataset.cached = "1"; paintCached(); }
      if (want && LD.copies[i] && want === LD.copies[i].url && LD.copies[i].eq && window.HeresyEq) window.HeresyEq.report({ copy: LD.copies[i] });   // HERESY 3289: its own «over»
      if (to.readyState >= 1) place(); else to.addEventListener("loadedmetadata", place, { once: true });
      if (playing && ((!cached[i] && !noWhole[i]) || (cached[i] && !want))) {   // HERESY 2627: the switch waits for the copy (2835: or its lift), the one it leaves silent meanwhile
        from.pause(); wantPlay = true; waitFor = i;
        if (cached[i]) ldMake(i);
      } else if (playing) {
        to.play().then(settle, settle);
      } else { from.pause(); }
      paint();
    }
    // HERESY 2092 (Viktor 05.11.2026: «в Compare очень часто, по факту загрузки треков не начинается проигрывание, висит кнопка в проигрывание, но нужно два
    // раза кликнуть»): a play that does not take is played again. A version whose source failed (an error, no source: the Opus stream's seeks answered 416
    // over the engine, 2088) takes its copy in memory, or its address again, before it plays; a version at its end plays from its start (the swap to
    // memory as it stopped kept it there, so a click played nothing and only the second began again); a play a load cut short (AbortError: the swap
    // under it) goes again once the version can play, while the window still means to play (Pause means it no longer does)
    var wantPlay = false;
    function wholeIn(i) {                            // HERESY 2627: the copy a Play waited for is in (or will not come): play it now
      if (waitFor !== i) return;
      if (cached[i] && !ldSrc(i)) { ldMake(i); return; }   // HERESY 2835: and its lift, when one is asked
      waitFor = -1;
      if (wantPlay && audios[i] === cur()) playNow(audios[i]); else paint();
    }
    function playNow(a) {
      wantPlay = true;
      var i = audios.indexOf(a);
      if (i >= 0 && !cached[i] && !noWhole[i]) { waitFor = i; paint(); return; }   // HERESY 2627: from memory only
      if (i >= 0 && cached[i] && !ldSrc(i)) { waitFor = i; ldMake(i); paint(); return; }   // HERESY 2835: lifted, when one is asked
      var want = i >= 0 && cached[i] ? ldSrc(i) : null;
      if (want && a.getAttribute("src") !== want) {    // HERESY 2835: its sound now, at the second it stood, then played
        var t1 = a.readyState >= 1 ? (a.currentTime || 0) : lastT;
        LD.swaps++;
        a.src = want; a.dataset.cached = "1"; paintCached();
        a.addEventListener("loadedmetadata", function () { try { a.currentTime = isFinite(a.duration) && t1 >= a.duration - 0.25 ? 0 : t1; } catch (e) { /* not seekable yet */ } }, { once: true });
      } else if (a.error || a.networkState === 3) {
        if (i >= 0 && cached[i] && a.getAttribute("src") !== cached[i]) {
          var t0 = lastT;
          a.src = cached[i]; a.dataset.cached = "1";
          if (t0) a.addEventListener("loadedmetadata", function () { try { a.currentTime = isFinite(a.duration) && t0 >= a.duration - 0.25 ? 0 : t0; } catch (e) { /* not seekable yet */ } }, { once: true });
          paintCached();
        } else a.load();
      }
      var d = a.duration;                            // at its end (its copy swapped in there as it stopped): from the start, as a switch does (1995)
      if (isFinite(d) && d > 0 && (a.ended || a.currentTime >= d - 0.25)) { try { a.currentTime = 0; } catch (e) { /* not seekable yet */ } }
      return a.play().catch(function (e) {
        if (!e || e.name !== "AbortError") return;
        a.addEventListener("canplay", function () { if (wantPlay && a === cur() && a.paused) a.play().catch(function () {}); }, { once: true });
      });
    }
    function toggle() { var a = cur(); if (waitFor >= 0) { waitFor = -1; wantPlay = false; } else if (a.paused) playNow(a); else { wantPlay = false; a.pause(); } paint(); }
    function hear(i) {                                  // HERESY 2835: after a switch: as before, or through playNow when the version is to be lifted (its copy first)
      var a = audios[i];
      if (cached[i] && ldSrc(i) !== cached[i]) { var p = playNow(a); if (p && p.then) p.then(settle, settle); return; }
      a.play().then(settle, settle);
    }
    function close() {
      var v0 = versions[active], a0 = cur(), on0 = !a0.paused && !a0.ended,   // HERESY 2044: a take playing goes on in the player (not blind: its name would say which)
          handBack = v0 && v0.take && hk.takeOver && !box.classList.contains("is-blind") && (on0 || hk.follow) ? { name: v0.take, at: a0.readyState >= 1 ? (a0.currentTime || 0) : lastT, play: on0 } : null;   // HERESY 2362: a paused one too, paused there
      clearInterval(tick);                               // HERESY 2362: the hand-over first: this window silent and the player on in the same moment
      audios.forEach(function (a) { a.pause(); });
      if (handBack) hk.takeOver(handBack.name, handBack.at, handBack.play); else if (hk.follow) hk.follow("", 0, false);
      if (sheet && sheet.ro) sheet.ro.disconnect();     // HERESY 1872
      sheet = null;
      setTimeout(function () {                           // HERESY 2362: after the hand-over's task, so the player's start waits for none of it
        audios.forEach(function (a) { a.pause(); a.removeAttribute("src"); a.load(); });
        if (window.RuachStudioAudio) { LD.copies.concat(LD.stale).forEach(function (c) { if (c) window.RuachStudioAudio.revoke(c.url); }); cached.forEach(function (u) { if (u) window.RuachStudioAudio.forget(u); }); }   // HERESY 2835
        cached.forEach(function (u) { if (u) URL.revokeObjectURL(u); });   // HERESY 1621: the memory given back
      }, 0);
      document.removeEventListener("keydown", key, true);
      window.removeEventListener("resize", drawWave);
      window.removeEventListener("ruach-marks", onMarks);   // HERESY 3009
      window.removeEventListener("ruach-library", dropGone);   // HERESY 3435
      clearInterval(tick);
      back.remove();
      if (eqOff) eqOff();                                // HERESY 3288
      if (ana) { ana.stop(); ana = null; }               // HERESY 3313
      if (window.HeresyEars && document.querySelector(".ear-back")) window.HeresyEars.close();
    }
    function key(e) {
      if (document.querySelector(".hd-back")) return;   // HERESY 1724: a dialog over the window (the note) has the keys
      if (document.querySelector(".ear-back")) return;  // HERESY 3313: the «two ears» mode over the window has them
      var shOver = document.getElementById("collSheet");   // HERESY 2043: the sheet or the datasheet opened over it close first
      if (document.querySelector(".ds-back") || (shOver && !shOver.hidden)) return;
      if (e.target && box.contains(e.target) && /^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName) && e.target.type !== "checkbox") return;
      if (e.target && e.target.dataset && e.target.dataset.grip && loopA != null && gripKey(e)) return;   // HERESY 2289: a grip in focus moves its edge
      if (e.key === " ") { e.preventDefault(); return toggle(); }
      if (e.key === "ArrowRight" || e.key === "ArrowLeft") { e.preventDefault(); var a = cur(), t5 = a.currentTime || 0; a.currentTime = inLoop(t5, Math.max(0, t5 + (e.key === "ArrowRight" ? 5 : -5))); return paint(); }   // HERESY 2279: inside the loop
      if (/^[1-9]$/.test(e.key)) { e.preventDefault(); var vi = order[+e.key - 1]; if (vi != null && shown(vi)) pick(vi); }   // HERESY 2000: by the shown order
      if (e.key === "m" || e.key === "M") { e.preventDefault(); return markMoment(); }
      if (e.key === "ArrowUp" || e.key === "ArrowDown") {   // HERESY 1982 (Viktor 01.11.2026): the next or the previous version, as its digit picks it
        e.preventDefault();
        var n = audios.length, d = e.key === "ArrowDown" ? 1 : -1, at0 = order.indexOf(active);   // HERESY 2000: by the shown order
        for (var j = 1; j < n; j++) { var k = order[((at0 + d * j) % n + n) % n]; if (shown(k)) { pick(k); break; } }
      }
    }
    var seekAt = function (e) {
      var r = wave.getBoundingClientRect(), d = dur();
      if (!d || !r.width) return;
      cur().currentTime = Math.max(0, Math.min(1, (e.clientX - r.left) / r.width)) * d;
      paint();
    };
    // HERESY 2296: a stretch flagged by Shift+drag on the wave (a plain drag seeks), its band's top (12 px) plays it once, or loops it with Ring on; a double
    // click on a flag or in a band asks its word again (empty takes it away); the time read where the pointer is, to the millisecond
    var segDrag = null, segPend = null, bandStop = null;
    function marksNow() { return cmpMarkLines(noteOf(versions[active])); }
    function waveT(e) { var r = wave.getBoundingClientRect(), d = dur(); return d && r.width ? Math.max(0, Math.min(1, (e.clientX - r.left) / r.width)) * d : 0; }
    function flagAt(e) {
      var r = wave.getBoundingClientRect(), d = dur(), near = null;
      if (d && r.width) marksNow().forEach(function (k) { if (k.e == null && Math.abs(k.t / d * r.width - (e.clientX - r.left)) <= 5) near = k; });
      return near;
    }
    function bandAt(e, capOnly) {
      var r = wave.getBoundingClientRect(), d = dur(), hit = null;
      if (!d || !r.width || (capOnly && e.clientY - r.top > 12)) return null;
      var t = waveT(e), pad = 3 / r.width * d;
      marksNow().forEach(function (k) { if (k.e != null && t >= k.t - pad && t <= k.e + pad) hit = k; });
      return hit;
    }
    function spanOf(k) { return k.e != null ? clockMs(k.t) + "\u2013" + clockMs(k.e) : clockMs(k.t); }
    function playBand(k) {
      var a = cur(), o = off(active);
      if (modeOn(CMP_RING)) { loopA = Math.max(0, k.t - o); loopB = Math.max(loopA + 0.05, k.e - o); bandStop = null; }
      else { loopA = loopB = null; bandStop = { i: active, e: k.e }; }
      try { a.currentTime = k.t; } catch (x) { /* not seekable yet */ }
      if (a.paused) playNow(a);
      paintLoop(); paint();
    }
    function addMarkLine(v, line) {
      var note = noteOf(v), p = hk.setNote(v.take, note ? note.replace(/\s+$/, "") + "\n" + line : line);
      var done = function () { paintRates(); drawWave(); box.focus(); };
      if (p && p.then) p.then(done, done); else done();
    }
    function flagStretch(a, b) {
      var v = versions[active];
      if (!v.take || !hk.setNote) { (window.HeresyToast || say)(tt("A moment is marked in a take's note: this version is a file of a tree")); return; }
      var span = clockMs(a) + "\u2013" + clockMs(b);
      segPend = { a: a, b: b }; drawWave();
      window.HeresyDialog.prompt(tt("Flag this stretch {0}").replace("{0}", span) + "\n\n" + tt("A word or two: it goes into the take's note as a line with the stretch's start and end, and a shaded band stands on the wave; a click on the band's top plays it."), "",
        { ok: tt("Flag it"), max: 200 }).then(function (word) {
          segPend = null;
          if (word === null) { drawWave(); return box.focus(); }
          addMarkLine(v, span + " \u2014 " + (String(word).trim() || "\u2605"));
        });
    }
    function editFlag(k) {
      var v = versions[active];
      if (!v.take || !hk.setNote) return;
      window.HeresyDialog.prompt(tt("Change the flag at {0}").replace("{0}", spanOf(k)) + "\n\n" + tt("Its word, or empty to take the flag away."), k.word,
        { ok: tt("Keep it"), max: 200 }).then(function (word) {
          if (word === null) return box.focus();
          var lines = noteOf(v).split("\n"), ln = lines[k.line] || "", w = String(word).trim();
          if (!MARK_RE.test(ln.replace(/\r$/, ""))) return box.focus();   // the note changed meanwhile: its line is not there
          if (w) lines[k.line] = ln.replace(/\s+\u2014[\s\S]*$/, "") + " \u2014 " + w; else lines.splice(k.line, 1);
          var p = hk.setNote(v.take, lines.join("\n")), done = function () { paintRates(); drawWave(); box.focus(); };
          if (p && p.then) p.then(done, done); else done();
        });
    }
    function segUp() {
      var sd = segDrag; segDrag = null; drawWave();
      if (!sd) return;
      var a = Math.min(sd.a, sd.b), b = Math.max(sd.a, sd.b);
      if (b - a >= 0.05) flagStretch(a, b);
    }
    wave.addEventListener("pointerdown", function (e) {
      bandStop = null;
      if (e.button === 0 && e.shiftKey) { var t0 = waveT(e); segDrag = { a: t0, b: t0 }; try { wave.setPointerCapture(e.pointerId); } catch (x) { /* none */ } return drawWave(); }
      var bd = e.button === 0 ? bandAt(e, true) : null;
      if (bd) return playBand(bd);
      dragging = true; try { wave.setPointerCapture(e.pointerId); } catch (x) { /* none */ } seekAt(e);
    });
    wave.addEventListener("pointermove", function (e) { if (segDrag) { segDrag.b = waveT(e); return drawWave(); } if (dragging) seekAt(e); });
    wave.addEventListener("pointerup", function () { dragging = false; if (segDrag) segUp(); });
    wave.addEventListener("dblclick", function (e) { var k = flagAt(e) || bandAt(e, false); if (k) { e.preventDefault(); editFlag(k); } });
    var hov = box.querySelector(".cmp-hover");          // HERESY 1995: the second under the pointer
    wave.addEventListener("pointermove", function (e) {
      var r = wave.getBoundingClientRect(), d = dur();
      if (!d || !r.width) return;
      var fr = Math.max(0, Math.min(1, (e.clientX - r.left) / r.width)), near = flagAt(e) || bandAt(e, false);   // HERESY 2000: a mark's word; 2296: a stretch's too
      hov.textContent = segDrag ? clockMs(Math.min(segDrag.a, segDrag.b)) + "\u2013" + clockMs(Math.max(segDrag.a, segDrag.b)) : near ? spanOf(near) + " \u2014 " + near.word : clock(fr * d);
      hov.hidden = false; hov.style.left = Math.round(fr * r.width) + "px";
    });
    // HERESY 2000: the A–B loop on the ruler: dragged, it loops the stretch (in the first version's clock, so a switch keeps it on the music)
    var ruler = box.querySelector(".cmp-ruler");
    ruler.dataset.tip = tt("Drag here for an A–B loop; a click here or Esc takes it off");
    function rulerT(e) { var r = ruler.getBoundingClientRect(), d = dur(); return d && r.width ? Math.max(0, Math.min(1, (e.clientX - r.left) / r.width)) * d : 0; }
    function paintLoop() { box.dataset.loop = loopA == null ? "" : loopA.toFixed(2) + "-" + loopB.toFixed(2); drawWave(); }
    // HERESY 2279 (Viktor 09.11.2026: «как только выделил сегмент, риска сразу в него, и кнопками влево/вправо пять секунд перемотку, и ни в коем случае, чтобы
    // клавиши не выгоняли риску из сегмента»): a step of the arrows or of ⏪ ⏩ while a loop is on stays in it: past its end it goes round to its start, before
    // its start it stops there, and from outside the loop (a click on the wave out of it) it comes to the start; without a loop the step as it was
    function inLoop(t, to) {
      if (loopA == null) return to;
      var A = loopA + off(active), B = loopB + off(active);
      if (t < A - 0.05 || t > B + 0.05) return A;
      return to >= B - 0.05 ? A : Math.max(A, to);
    }
    ruler.addEventListener("pointerdown", function (e) { rDrag = { a: rulerT(e), moved: false }; try { ruler.setPointerCapture(e.pointerId); } catch (x) { /* none */ } });
    ruler.addEventListener("pointermove", function (e) {
      if (!rDrag) return;
      var tq = rulerT(e);
      if (Math.abs(tq - rDrag.a) < 0.25) return;
      rDrag.moved = true;
      loopA = Math.min(rDrag.a, tq) - off(active); loopB = Math.max(rDrag.a, tq) - off(active);
      paintLoop();
    });
    // HERESY 2279: a loop made (either way, to the very end too) takes the playhead to its start at once, playing on if it played (before, only a playhead
    // out of it moved: one at the end, where a loop dragged to the end also ends, stayed there); a lost capture ends the drag as the release does
    function rulerUp() {
      if (!rDrag) return;
      if (!rDrag.moved) { loopA = loopB = null; }
      else if (loopA != null) { try { cur().currentTime = loopA + off(active); } catch (x) { /* not seekable yet */ } paint(); }
      rDrag = null;
      paintLoop();
    }
    ruler.addEventListener("pointerup", rulerUp);
    ruler.addEventListener("lostpointercapture", rulerUp);
    // HERESY 2289 (Viktor 09.11.2026: «На края (левый и правый) сегмента выделения прикрути шторки для сдвига краёв вправо/влево»): a grip on each edge of
    // the loop, dragged to move that edge (a quarter of a second from the other at least), or ← → while it has the focus (0.1 s, Shift 1 s); the playhead
    // kept in the loop as its edges move (2285's law): one an edge passes is put at the nearest second inside
    function gripPaint() {
      var d = dur();
      Array.prototype.forEach.call(box.querySelectorAll(".cmp-grip"), function (g) {
        var on = loopA != null && d > 0;
        g.hidden = !on;
        if (on) { var t = (g.dataset.grip === "a" ? loopA : loopB) + off(active); g.style.left = (Math.max(0, Math.min(1, t / d)) * 100) + "%"; g.setAttribute("aria-valuenow", t.toFixed(1)); }
      });
    }
    function gripTo(which, t) {                         // t in the playing version's clock
      var d = dur(), o = off(active);
      if (which === "a") loopA = Math.max(0, Math.min(t - o, loopB - 0.25));
      else loopB = Math.min(Math.max(t - o, loopA + 0.25), Math.max(loopA + 0.25, d - o));
      var a = cur(), A = loopA + o, B = loopB + o, at = a.currentTime || 0;
      try { if (at < A) a.currentTime = A; else if (at > B) a.currentTime = Math.max(A, B - 0.05); } catch (x) { /* not seekable yet */ }
      paintLoop(); paint();
    }
    var gDrag = null;
    Array.prototype.forEach.call(box.querySelectorAll(".cmp-grip"), function (g) {
      g.addEventListener("pointerdown", function (e) { e.preventDefault(); e.stopPropagation(); gDrag = g.dataset.grip; try { g.setPointerCapture(e.pointerId); } catch (x) { /* none */ } g.focus(); });
      g.addEventListener("pointermove", function (e) {
        if (gDrag !== g.dataset.grip) return;
        var r = wave.getBoundingClientRect(), d = dur();
        if (d && r.width) gripTo(gDrag, Math.max(0, Math.min(1, (e.clientX - r.left) / r.width)) * d);
      });
      var up = function () { gDrag = null; };
      g.addEventListener("pointerup", up); g.addEventListener("lostpointercapture", up);
    });
    function gripKey(e) {
      if (e.key !== "ArrowLeft" && e.key !== "ArrowRight") return false;
      e.preventDefault();
      var which = e.target.dataset.grip;
      gripTo(which, (which === "a" ? loopA : loopB) + off(active) + (e.key === "ArrowRight" ? 1 : -1) * (e.shiftKey ? 1 : 0.1));
      return true;
    }
    (function keepLoop() {
      if (!back.isConnected) return;
      if (loopA != null) { var a = cur(), B = loopB + off(active); if (!a.paused && a.currentTime >= B) a.currentTime = loopA + off(active); }
      if (bandStop) {                                    // HERESY 2296: a stretch played once ends at its end
        var ab = cur();
        if (bandStop.i !== active || loopA != null) bandStop = null;
        else if (!ab.paused && ab.currentTime >= bandStop.e) { bandStop = null; wantPlay = false; ab.pause(); try { ab.currentTime = ab.currentTime; } catch (x) { /* none */ } paint(); }
      }
      requestAnimationFrame(keepLoop);
    })();
    // HERESY 2000: blind: shuffled, named A, B, C…, what tells them apart hidden (the CSS); off, the names and the order back
    function setBlind(on) {
      var list = box.querySelector(".cmp-list");
      if (on && sheet && !box.classList.contains("sheet-same")) sheetClose();   // HERESY 2057: a sheet that would tell them apart goes
      // HERESY 2063 (Viktor 05.11.2026: «если есть в названии трека `the original`, мы не скрываем его, а тасуем только остальные, что выбраны. Тогда я точно буду видеть, где оригинал в слепой прослушке»):
      // the originals first, as they are (their name, their group, their whole row); only the others shuffled and named A, B, C…
      var all = versions.map(function (v, i) { return i; }), origs = on ? all.filter(function (i) { return cmpIsOrig(versions[i]); }) : [];
      var rest = all.filter(function (i) { return origs.indexOf(i) < 0; });
      if (on) for (var k = rest.length - 1; k > 0; k--) { var j = Math.floor(Math.random() * (k + 1)), x = rest[k]; rest[k] = rest[j]; rest[j] = x; }
      order = origs.concat(rest);
      order.forEach(function (vi, pos) {
        var li = list.querySelector('[data-cmp-li="' + vi + '"]'), nm = li.querySelector(".cmp-name"), orig = origs.indexOf(vi) >= 0;
        list.appendChild(li);
        li.classList.toggle("is-orig", orig);
        li.querySelector(".cmp-n").textContent = pos + 1;   // HERESY 2627: every row; the digits pick 1 to 9
        if (nm.dataset.real == null) nm.dataset.real = nm.innerHTML;
        nm.innerHTML = on && !orig ? esc(tt("Version {0}").replace("{0}", String.fromCharCode(65 + (pos - origs.length) % 26))) : nm.dataset.real;
      });
      box.classList.toggle("is-blind", on);
      versions.forEach(function (v) { v.blindSet = false; });
      paintRates();                                      // HERESY 3572
      anaLabel();                                        // HERESY 3331
      // HERESY 2074 (Viktor 05.11.2026: «Давай, быстрецом гоним всё до и для среза 2.0.6»): a sheet 2057 keeps (every version has the same style and lyrics) is not
      // shut here after all; its name masked in Blind (an original's shown, 2063) and back when Blind is off
      if (sheet) sheet.el.querySelector(".cmp-sheet-name").textContent = on && !cmpIsOrig(versions[sheet.i]) ? "\ud83e\udee3" : versions[sheet.i].label;
    }
    // HERESY 2000: a moment marked: a word at this second into the take's note, «1:23 — the word», a flag on the wave
    function markMoment() {
      var v = versions[active], a = cur(), at = a.currentTime || 0;
      if (!v.take || !hk.setNote) { (window.HeresyToast || say)(tt("A moment is marked in a take's note: this version is a file of a tree")); return; }
      window.HeresyDialog.prompt(tt("Mark this moment at {0}").replace("{0}", clockMs(at)) + "\n\n" + tt("A word or two: it goes into the take's note as a line with its second, and a flag stands on the wave."), "",
        { ok: tt("Mark it"), max: 200 }).then(function (word) {
          if (word === null) return box.focus();
          addMarkLine(v, clockMs(at) + " \u2014 " + (String(word).trim() || "\u2605"));   // HERESY 2296: to the millisecond
        });
    }
    wave.addEventListener("pointerleave", function () { hov.hidden = true; });
    box.addEventListener("contextmenu", function (e) {   // HERESY 1995: a take's own menu on its row; a way out of the room closes the window
      var li = e.target.closest("[data-cmp-li]"), v = li ? versions[+li.dataset.cmpLi] : null;
      if (!v || !v.take || !hk.menu) return;
      e.preventDefault();
      var tab = document.body.dataset.tab;
      hk.menu(v.take, e.clientX, e.clientY);
      [400, 1200, 2500].forEach(function (ms) { setTimeout(function () { if (back.isConnected && document.body.dataset.tab !== tab) close(); }, ms); });
    });
    wave.addEventListener("pointercancel", function () { dragging = false; if (segDrag) { segDrag = null; drawWave(); } });
    window.addEventListener("resize", drawWave);
    document.addEventListener("keydown", key, true);
    RuachEsc.on(back, function () { if (loopA != null) { loopA = loopB = null; return drawWave(); } if (sheet) sheetClose(); else close(); });   // HERESY 1872: the sheet first; 2000: the loop before it
    // HERESY 3009: 🔥 or 💎 liking a take and 👎 taking them off (2902, the cards' own setMark and rate, the same writes) drawn on this window's 👍 👎
    var onMarks = function (e) { var n = e && e.detail && e.detail.name; if (!n || versions.some(function (v) { return v.take === n; })) paintRates(); };
    window.addEventListener("ruach-marks", onMarks);
    back.addEventListener("mousedown", function (e) { if (e.target === back) close(); });
    box.addEventListener("cmp-unveil", function (e) { var li = e.target.closest("[data-cmp-li]"); if (li) { versions[+li.dataset.cmpLi].blindSet = true; paintRates(); } });   // HERESY 3572
    box.addEventListener("click", function (e) {
      if (e.target.closest('[data-cmp="loud"]')) {        // HERESY 2037: the player's setting, from here
        LD.on = !LD.on;
        cmpPut("yue2.oldLoud", LD.on ? "1" : null);
        ldSync();                                        // HERESY 2835: the version playing at its new gain, the same second
        window.dispatchEvent(new Event("ruach-loud"));
        return;
      }
      var rb = e.target.closest("[data-cmp-rate]"), fb = e.target.closest("[data-cmp-fav]"), nb = e.target.closest("[data-cmp-note]"), sb = e.target.closest("[data-cmp-sheet]");
      var pk = e.target.closest("[data-cmp-pick]");   // HERESY 2281
      if (pk) return abToggle(+pk.closest("[data-cmp-li]").dataset.cmpLi);
      if (sb) return sheetOpen(+sb.closest("[data-cmp-li]").dataset.cmpLi);   // HERESY 1872
      if (nb) {                                          // HERESY 1724: the take's note, as its card's menu writes it
        var vn = versions[+nb.closest("[data-cmp-li]").dataset.cmpLi];
        if (blindRow(vn) && !vn.blindSet && noteOf(vn)) return (window.HeresyToast || say)(tt("Blind: this version has a note, and it would tell which it is. Turn Blind off to read it"));   // HERESY 3572
        window.HeresyDialog.prompt("A note on “" + vn.label + "”\n\nEmpty removes it.", noteOf(vn), { ok: "Keep the note", max: 6000, area: true, rows: 6, cls: "hd-note" })
          .then(function (t) { if (t !== null) { var p = hk.setNote(vn.take, t); if (p && p.then) p.then(paintRates, paintRates); else paintRates(); } box.focus(); });
        return;
      }
      if (rb || fb) {
        var v = versions[+(rb || fb).closest("[data-cmp-li]").dataset.cmpLi];
        if (rb) {
          var want = +rb.dataset.cmpRate, now = blindRow(v) && !v.blindSet ? 0 : rOf(v), to = now === want ? 0 : want;   // HERESY 3572: veiled, a press sets, never takes back
          v.blindSet = true;
          var done = v.take ? hk.rate(v.take, to) : putMark(v.mark, { rating: to });   // 1504
          if (to < 0 && fOf(v)) setFav(v, false);        // HERESY 1724: a dislike takes the star off
          paintRates();
          if (done && done.then) done.then(paintRates, paintRates);
        } else {
          var on = (blindRow(v) && !v.blindSet) || !fOf(v);
          v.blindSet = true;
          setFav(v, on);
          if (on && rOf(v) < 0) { var un = v.take ? hk.rate(v.take, 0) : putMark(v.mark, { rating: 0 }); if (un && un.then) un.then(paintRates, paintRates); }   // and a star the dislike
          paintRates();
        }
        return;
      }
      var esb = e.target.closest("[data-ears-src]");     // HERESY 3313: what each ear takes, kept for the mode
      if (esb) { if (esb.getAttribute("aria-disabled") === "true") return earsWhy(); cmpPut("yue2.earsSrc", esb.dataset.earsSrc === "M" ? null : esb.dataset.earsSrc); return earsSrcPaint(); }
      var row = e.target.closest("[data-cmp-i]"), b = e.target.closest("[data-cmp]");
      if (row) {
        var i = +row.dataset.cmpI;
        if (i === active) return toggle();
        var wasPaused = cur().paused;
        pick(i);
        if (wasPaused) hear(i);                         // a click on a version means: hear it
        return;
      }
      if (b && b.dataset.cmp === "close") return close();
      if (b && b.dataset.cmp === "play") return toggle();
      if (b && (b.dataset.cmp === "rew" || b.dataset.cmp === "fwd")) { var sa = cur(); sa.currentTime = inLoop(sa.currentTime || 0, cmpSeek(sa.currentTime || 0, cmpStep(), b.dataset.cmp === "fwd" ? 1 : -1, dur())); return paint(); }   // HERESY 1995; 2279: inside the loop
      if (b && b.dataset.cmp === "keep") { cmpPut(CMP_KEEP, cmpKeep() ? "0" : null); b.setAttribute("aria-pressed", String(cmpKeep())); return; }
      if (b && b.dataset.cmp === "align") { cmpPut(CMP_ALIGN, cmpGet(CMP_ALIGN) !== "0" ? "0" : null); b.setAttribute("aria-pressed", String(cmpGet(CMP_ALIGN) !== "0")); return drawWave(); }   // HERESY 2000
      if (b && b.dataset.cmp === "mark") return markMoment();
      if (b && b.dataset.cmp === "ab") return abRun();   // HERESY 2281
      if (b && /^(wsadd|wsmove|trash)$/.test(b.dataset.cmp || "")) {   // HERESY 3435
        if (b.getAttribute("aria-disabled") === "true") return;
        var ns = abPick.map(function (i) { return versions[i].take; }).filter(Boolean);
        if (ns.length) window.HeresyCollection.bulkOn(ns, b.dataset.cmp);
        return;
      }
      if (b && b.dataset.cmp === "ears") return earsOpen();   // HERESY 3313
      if (b && b.dataset.cmp === "sheet") { if (sheet) return sheetClose(); return versions[active].take ? sheetOpen(active) : (window.HeresyToast || say)(tt("This version is a file of a tree: it has no style and lyrics of its own")); }   // HERESY 2043
      if (b && b.dataset.cmp === "blind") { var bl = b.getAttribute("aria-pressed") !== "true"; b.setAttribute("aria-pressed", String(bl)); cmpPut(CMP_BLIND, bl ? "1" : null); return setBlind(bl); }   // 2009: kept
      if (b && (b.dataset.cmp === "playon" || b.dataset.cmp === "ring" || b.dataset.cmp === "shuffle")) return modeFlip(b.dataset.cmp);   // HERESY 2044
      if (b && b.dataset.cmp === "spec") { var sp = cmpGet(CMP_SPEC) !== "1"; cmpPut(CMP_SPEC, sp ? "1" : null); b.setAttribute("aria-pressed", String(sp)); if (sp) wantBands(active); return drawWave(); }
      if (b && b.dataset.cmp === "dis") { hideDis = !hideDis; cmpPut(CMP_SHOW, hideDis ? "0" : null); b.setAttribute("aria-pressed", String(!hideDis)); return paintRates(); }
    });
    audios.forEach(function (a, i) {
      a.addEventListener("ended", function () {
        if (i !== active) return;
        if (loopA != null) {                             // 09.11.2026: a loop dragged to the very end: the audio ends before keepLoop sees B
          a.currentTime = loopA + off(active); a.play().catch(function () {}); return paint();
        }
        if (modeOn(CMP_ON) && loopA == null) {           // HERESY 2044: on to the next one, from its start
          var nx = nextUp();
          if (nx === active) { a.currentTime = 0; a.play().catch(function () {}); return paint(); }
          if (nx != null) { pick(nx); hear(nx); return; }
        }
        useCached(i);                                    // HERESY 2044d: its copy in now that it has ended (2044c kept it off the «pause»)
        paint();
      });
    });
    // HERESY 2044: the window's volume slider: to 150 %, red past 100 %; a drag that starts below 100 % stops there (the player's detent, 1700)
    var volEl = box.querySelector(".cmp-vol");
    function volPaint() {
      var over = VOL.v > 1.0001, vn = box.querySelector(".cmp-vol-n");
      volEl.value = String(VOL.v);
      volEl.classList.toggle("is-over", over);
      volEl.style.setProperty("--vol", (VOL.v / 1.5 * 100).toFixed(1) + "%");
      volEl.setAttribute("aria-valuetext", Math.round(VOL.v * 100) + " %");
      vn.textContent = Math.round(VOL.v * 100) + " %"; vn.hidden = Math.abs(VOL.v - 1) < 0.005; vn.classList.toggle("is-over", over);
    }
    volEl.addEventListener("pointerdown", function () { VOL.from = parseFloat(volEl.value); });
    var volUp = function () { if (VOL.from === null) return; VOL.from = null; volEl.blur(); box.focus(); };   // the keys go back to the window
    volEl.addEventListener("pointerup", volUp);
    volEl.addEventListener("pointercancel", volUp);
    volEl.addEventListener("input", function () {
      var v = parseFloat(volEl.value);
      if (VOL.from !== null && VOL.from < 1 && v > 1) v = 1;
      VOL.v = Math.max(0, Math.min(1.5, isFinite(v) ? v : 1));
      cmpPut(CMP_VOL, Math.abs(VOL.v - 1) < 0.005 ? null : String(VOL.v));
      audios.forEach(function (a) { a.volume = Math.min(1, VOL.v); });
      volPaint();
    });
    volEl.addEventListener("change", function () { clearTimeout(LD.timer); LD.timer = setTimeout(ldSync, 250); });   // HERESY 2835: the lift past 100 % once the hand lets go
    var onEq = function () { if (!back.isConnected) return window.removeEventListener("ruach-eq", onEq); LD.why = ""; ldSync(); };   // HERESY 3289: a new curve, or Bypass: the one playing at once
    window.addEventListener("ruach-eq", onEq);
    volPaint();
    var tick = setInterval(function () { if (!document.querySelector(".ear-back")) paint(); }, 250);   // HERESY 3320: under «two ears» (paused, covered) its wave is not drawn again four times a second
    back.cmpChecks = { audio: function () { return cur(); },
      ears: function () { var g = box.querySelector(".ears-grp"), go = g && g.querySelector(".ears-go"); return { same: ears.same, why: ears.why, basis: ears.basis, on: !!box.querySelector(".ears-grp.on"), picks: abPick.slice(), grey: g ? g.dataset.why : null, tip: go ? go.dataset.tip : null, disabled: go ? go.getAttribute("aria-disabled") : null, shown: !!(g && g.getClientRects().length && getComputedStyle(g).display !== "none") }; }, ana: function () { return ana ? Object.assign({ at: anaAt }, ana.state()) : null; }, wants: function () { return wantPlay; }, scale: function () { return typeof scaleTop === "function" ? scaleTop() : null; },   // HERESY 2092 · 2094 · 3313: for the checks
      level: function () { return { level: ldLevel(active), reach: ldReach(active), scale: scaleTop() }; },   // HERESY 2838: for the checks
      lift: function () {                               // HERESY 2835: for the checks
        var a = cur(), src = a.getAttribute("src") || "", c = window.RuachStudioAudio ? window.RuachStudioAudio.of(src) : null;
        return { on: LD.on, v: VOL.v, active: active, gain: ldGain(active), db: LD.db[active], known: LD.known[active], volume: a.volume, plays: c ? "copy" : src && src === cached[active] ? "file" : src ? "other" : "",
                 copy: c ? { g: c.g, clipped: c.clipped, over: c.over, bytes: c.bytes, ms: c.ms, decodeMs: c.decodeMs, packMs: c.packMs, src: c.src === cached[active] } : null, copies: LD.copies.filter(Boolean).length, making: Object.keys(LD.making).length,
                 swaps: LD.swaps, waitFor: waitFor, why: LD.why, cached: cached.map(Boolean), eq: c ? c.eq || "" : "", eqWanted: ldSig(), src: src };   // HERESY 3289
      } };
    if (cmpGet(CMP_BLIND) === "1") setBlind(true);       // HERESY 2009: blind as it was left
    earsSrcPaint(); anaGate();                           // HERESY 3313
    paintRates();
    paint();
    box.setAttribute("tabindex", "-1");                  // the keys are the popup's now, not the field left behind it
    box.focus();
    if (mainAt >= 0 && main.at > 0) {                    // HERESY 2044: from the player's second
      var a0 = cur(), at0 = main.at;
      lastT = at0;
      var put0 = function () { try { a0.currentTime = Math.min(at0, isFinite(a0.duration) ? Math.max(0, a0.duration - 0.05) : at0); } catch (e) { /* not seekable yet */ } };
      var go0 = function () { put0(); playNow(a0); };   // HERESY 2092: played as a click plays   // HERESY 2044f: it plays once it stands at that second (no blip of 0:00)
      if (a0.readyState >= 1) go0(); else a0.addEventListener("loadedmetadata", go0, { once: true });
    } else playNow(cur());   // HERESY 2092
  }

  // take: { name, label }
  function setTake(take) {
    if (!$("derivedPanel")) return;
    if (state.take && take && state.take.name === take.name) return;
    state.take = take;
    state.token++;
    clearTimeout(state.watch);
    sentClear();                                    // HERESY 3573
    state.list = [];
    state.running = [];
    state.reading = !!take;                         // HERESY 1906: until the lab answers, «Reading…», never «Nothing made»
    say("");
    paint();
    refresh();
  }

  // HERESY 1169: the de-esser as set, for the chain when it splits stems (remasterSettings says it for this step's own source)
  function chainDeess() { return !!($("rmDeess") && $("rmDeess").checked); }
  // HERESY 2281 · 2286 (Viktor 09.11.2026: «Для пользователя в сравнителе название "До и После" — это вообще непонятная фигня… заменить название на "Первый и
  // второй"… Нет переводов в этой ноде и её выхлопах… замеры оформить структурированно с колонками… можно ли дописать сравнение более чем двух? Скажем, до
  // четырёх?»): First and second, 1991's analyzer (the Refiner's node keeps its Before and after) on two to four versions ({name, path, label} each, a take
  // or a file of a take's tree), each measured against the first. The measures open it, a column a version (a row a measure, its unit in its name, the
  // difference where two); past two, the spectrograms of all side by side; then for the pair chosen (1 ↔ 2 first) the verdict, the tone by zone, the
  // spectrograms of both and their difference, the measures' picture. Every word in the page's language: the lab's templates said here, the pictures
  // drawn in the words the page gives; its files to download (the page and the numbers made here, in that language)
  // HERESY 3414 (Viktor 10.12.2026: «замеры с большим объёмом измерений и показателей… та правая колонка в гармонике… средний спектр мощности по
  // частотным полосам… кадровый гул… в таблицу добавить как дополнительные факторы в сравнении, и то, что ты внутренней кухней замеряешь»): the
  // analyzer's new measures (lab/ab_compare.py more_measures and distances), the rows in sections; a section is ["#", its name], a header row
  var AB_ROWS = [["#", "Loudness and peaks"], ["lufs", "Integrated loudness, LUFS"], ["true_peak_dbtp", "True peak, dBTP"], ["peak_dbfs", "Sample peak, dBFS"],
    ["plr_db", "Peak over loudness, dB"], ["lra_lu", "Loudness range, LU"], ["crest_db", "Crest, dB"], ["attack_db", "Crest of the loudest 10 ms, dB"],
    ["loud3s_lufs", "The loudest 3 s, LUFS"], ["quiet_dbfs", "The quietest moments, dBFS"], ["clipped_runs", "Clipped runs"],
    ["#", "Stereo"], ["width_db", "Width (side over mid), dB"], ["width_low_db", "Width under 200 Hz, dB"], ["width_high_db", "Width over 4 kHz, dB"],
    ["correlation", "Correlation"], ["balance_db", "Left over right, dB"],
    ["#", "The spectrum by band, dB of the whole"], ["band_sub_db", "SUB 20–80 Hz"], ["band_low_db", "LOW 80–300 Hz"], ["band_mid_db", "MID 300 Hz – 2 kHz"],
    ["band_himid_db", "HI-MID 2–6 kHz"], ["band_high_db", "HIGH 6–12 kHz"], ["band_air_db", "AIR 12–20 kHz"], ["centroid_hz", "Spectral centroid, Hz"],
    ["top_db", "Highs 16–20 kHz against the mids, dB"],
    ["#", "Highs and artifacts"], ["hf_texture_db", "Highs' texture 8–16 kHz, dB"],
    ["buzz_db", "Frame buzz at 25 Hz and multiples, dB"], ["lowhum_db", "Bass frame hum at 25–300 Hz, dB"]];   // HERESY 3423
  var AB_REL = [["#", "Against 1"], ["lag_ms", "Later than 1, ms"], ["likeness", "Likeness to 1"], ["level_db", "Loudness against 1, LU"],
    ["mrstft", "Spectral distance to 1 (MR-STFT)"], ["canvas_db", "Difference picture, mean |Δ|, dB"], ["canvas_hi_db", "Difference picture over 6 kHz, dB"],
    ["null_db", "Null test: what is left of 1, dB"], ["tone_mean_db", "Tone against 1, mean |Δ|, dB"],
    ["tone_worst_db", "Tone against 1, the worst band, dB"], ["tone_worst_hz", "The worst band at, Hz"], ["side_tone_db", "Side against 1, mean |Δ|, dB"],
    ["zone_sub_db", "SUB against 1, dB"], ["zone_low_db", "LOW against 1, dB"], ["zone_mid_db", "MID against 1, dB"], ["zone_himid_db", "HI-MID against 1, dB"],
    ["zone_high_db", "HIGH against 1, dB"], ["zone_air_db", "AIR against 1, dB"], ["glue_db", "Glue against 1, dB"],
    ["peak_shave_db", "The sharpest 10 ms against 1, dB"], ["nonlinear_db", "Non-linear against 1, dB"]];
  var AB_ZONES = { sub: "sub-bass", low: "bass", mid: "mids", "hi-mid": "upper mids", high: "highs", air: "air" };
  var AB_PIC = { eq: "{0} (at equal loudness)", diff: "{1} − {0}: red where it is louder, blue where it is quieter (±6 dB)", time: "time, s",
    spec: "Average spectrum at equal loudness", tone: "What changed in the tone (grey: ±1 dB) · blue: what no filter makes", nolin: "no filter makes it, dB under the music",
    dynx: "the level of {0} in 50 ms windows, dBFS", dyny: "{1} − {0}, dB", dyn: "Dynamics: glue {0} dB, peaks {1} dB", st: "Short-term loudness",
    same: "No difference: under ±0.1 dB everywhere" };   // HERESY 2629: the difference picture when there is none
  function abNum(v, k, signed) {
    if (v == null || v === "" || !isFinite(+v)) return "—";
    var x = +v, s = k === "clipped_runs" || /_hz$/.test(k) ? String(Math.round(x)) : x.toFixed(3);   // 3414: Hz whole, MR-STFT to 3; 11.12.2026: every dB to 3 as well (Viktor: «с 1e2 до 1e3»)
    return (signed && x >= 0 ? "+" : "") + s.replace("-", "−");
  }
  function abSay(s) {   // a sentence of the verdict: its template in the page's language, a zone's name too
    var args = s[1] || [];
    return tt(s[0]).replace(/\{(\d+)\}/g, function (m, i) {
      var a = args[+i];
      if (a == null) return m;
      if (a.zones) return a.zones.map(function (z) { return tt(AB_ZONES[z[0]] || z[0]) + " " + String(z[1]).replace("-", "−") + " dB"; }).join(", ");
      return String(a).replace(/^-(?=\d)/, "−");
    });
  }
  // HERESY 2640 (Viktor 15.11.2026: «Многие не поймут, что за пустое окно с кнопкой»): the comparison's wait, said
  function abWait(names) {
    var bars = "";                                       // the Studio's own sound wave (the boot veil's bars), a smooth swell travelling along
    for (var i = 0; i < 28; i++) bars += '<b style="--h:' + (0.28 + 0.72 * Math.pow(Math.sin(Math.PI * (i + 0.5) / 28), 1.4)).toFixed(3) + ";--d:" + (-i * 0.07).toFixed(2) + 's"></b>';
    return '<div class="ab-wait" role="status" aria-live="polite"><div class="ab-wait-head"><span class="ab-wave" aria-hidden="true">' + bars + "</span><b>" +
      esc(tt("Building the comparison sheet")) + '</b><span class="ab-wait-t mono">0:00</span></div>' +
      "<p>" + esc(tt("Each version is measured against the first at equal loudness: loudness and peaks, the tone zone by zone, the stereo width and the dynamics; then their spectrograms and difference curves are drawn.")) + "</p>" +
      "<p>" + esc(tt("Two to four versions take 10 to 60 seconds. The sheet fills this window when its charts are ready; Close leaves it unmade.")) + "</p>" +
      '<ol class="ab-wait-list">' + names.map(function (n) { return "<li><bdi>" + esc(n.replace(/^\d+ · /, "")) + "</bdi></li>"; }).join("") + "</ol></div>";   // HERESY 3380: its own direction in a Hebrew page
  }
  // HERESY 3340 (Viktor 09.12.2026 ~13:30: «Братко, в сравнителе при вызове сравнения Первый/второй, у нас до четырёх треков сравнивается. Нужно дописать
  // функционал. При вызове компаратора/измерителя иметь возможность выставлять тот или другой трек как Первый. Иначе как ни крути, у нас оригинал где-то,
  // да не на первом месте.»): which version is the original, by what the Studio knows of them; the first rule that singles one out decides, none or several
  // leave the order as it came. made: the one the others were made from (a file of a take's tree from the take's own sound; a take from its parent or the
  // take it was made again from, up the family), nothing among them it came from itself; imported: the only take brought in (its model «import», the
  // Library's kind «imported»); named: the only one whose own name (what the names do not share, so a song's title holding the word counts for none) holds
  // the Studio's word for «the original» in one of its languages, as its catalogs write it (2063's «the original» in English, «оригинал» in Russian…)
  var AB_BY = { made: "1 by default: the original, the others were made from it", imported: "1 by default: the original, the only one imported",
    named: "1 by default: the original, its name says so" };
  var AB_W = /[\p{L}\p{N}]/u;
  function abShared(ls) {                              // the head and the tail all the names share, in letters (a: each name's), never half a word
    var a = ls.map(function (s) { return Array.from(String(s || "")); }), n0 = a[0], p = 0, q = 0;
    var min = Math.min.apply(null, a.map(function (x) { return x.length; }));
    while (p < min && a.every(function (x) { return x[p] === n0[p]; })) p++;
    while (p > 0 && AB_W.test(n0[p - 1]) && a.some(function (x) { return p < x.length && AB_W.test(x[p]); })) p--;
    while (q < min - p && a.every(function (x) { return x[x.length - 1 - q] === n0[n0.length - 1 - q]; })) q++;
    while (q > 0 && AB_W.test(n0[n0.length - q]) && a.some(function (x) { var k = x.length - 1 - q; return k >= p && AB_W.test(x[k]); })) q--;
    return { a: a, p: p, q: q };
  }
  function abOwnNames(ls) {                            // each name without the head and the tail all of them share; the whole name when nothing is left
    var c = abShared(ls);
    return c.a.map(function (x, i) { return x.slice(c.p, x.length - c.q).join("").trim() || String(ls[i] || ""); });
  }
  // HERESY 3342 (Viktor 09.12.2026 ~13:30: «когда переключаю отображение графиков между 1>2, 1>3, сохранение предлагается только для 1>2 варианта»):
  // every file was named «First and second - all the names…» cut at 180 characters, so a 1 ↔ 3 picture went under a name that read as 1 ↔ 2 (and was
  // too long for the disk, 3342 in heresy-history.js). Now a name says what the file holds: «First and second · 1 ↔ 3 · the title they share · the
  // first — the third» for a pair's pictures, «First and second · the title they share · each one's own name — …» for the sheet, its JSON and the grid;
  // the shared head once (a song's title), the rest as written; cut to what a disk takes (HeresyHistory.fitName)
  function abFileName(ls, pair) {
    var c = abShared(ls), own = c.a.map(function (x) { return x.slice(c.p).join("").trim(); });
    var head = c.p && own.every(Boolean) ? c.a[0].slice(0, c.p).join("").replace(/[\s·\-—–:|,]+$/u, "").trim() : "";
    if (!head) own = ls.map(function (s) { return String(s || "").trim(); });
    return [tt("First and second"), pair || "", head, own.join(" — ")].filter(Boolean).join(" · ").replace(/[\\/:*?"<>|]+/g, " ").replace(/\s{2,}/g, " ");
  }
  function abOrigWords() {                             // «the original» in each of the page's languages, lower case, as the catalogs write it
    var I = window.RuachI18n, out = ["the original"];
    ((I && I.langs) || []).forEach(function (l) {
      ["the original", "The original"].forEach(function (k) {
        var w = I.look ? I.look(k, l.code) : null;
        if (w && out.indexOf(w.toLowerCase()) < 0) out.push(w.toLowerCase());
      });
    });
    return out;
  }
  function abSays(text, w) {                           // a whole word in any case; a word of Chinese or Japanese (written without spaces) anywhere
    if (/[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]/.test(w)) return String(text).toLowerCase().indexOf(w) >= 0;
    return new RegExp("(?<![\\p{L}\\p{N}])" + w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + "(?![\\p{L}\\p{N}])", "iu").test(String(text));
  }
  function abOrigin(sides) {                           // {i, by} or null
    var HC = window.HeresyCollection, T = function (n) { return (n && window.ruachFindTakeFull && window.ruachFindTakeFull(n)) || null; };
    var Rw = function (n) { return (n && HC && HC.row && HC.row(n)) || null; };
    var only = function (hit) { var k = []; sides.forEach(function (s, i) { if (hit(s, i)) k.push(i); }); return k.length === 1 ? k[0] : -1; };
    var key = function (n, p) { return n + "\n" + (p || ""); }, keys = sides.map(function (s) { return key(s.name, s.path); });
    var from = sides.map(function (s) {                // what each version was made from, nearest first
      var out = [], todo = [s.name], seen = {};
      if (s.path) out.push(key(s.name, ""));
      seen[s.name] = 1;
      while (todo.length && out.length < 64) {
        var n = todo.shift(), t = T(n), r = Rw(n);
        [t && t.parent, r && r.parent, r && r.regen_of].forEach(function (p) { if (p && !seen[p]) { seen[p] = 1; out.push(key(p, "")); todo.push(p); } });
      }
      return out;
    });
    var i = only(function (s, k) {
      return from.some(function (f, j) { return j !== k && f.indexOf(keys[k]) >= 0; }) && !keys.some(function (x, j) { return j !== k && from[k].indexOf(x) >= 0; });
    });
    if (i >= 0) return { i: i, by: "made" };
    i = only(function (s) { var t = !s.path && T(s.name), r = !s.path && Rw(s.name); return !!((t && t.model === "import") || (r && r.kind === "imported")); });
    if (i >= 0) return { i: i, by: "imported" };
    var words = abOrigWords(), own = abOwnNames(sides.map(function (s) { return s.label || s.name; }));
    i = only(function (s, k) { return words.some(function (w) { return abSays(own[k], w); }); });
    return i >= 0 ? { i: i, by: "named" } : null;
  }
  function abOpen(sides) {
    sides = (sides || []).slice(0, 4);
    if (sides.length < 2) return;
    // HERESY 3340: the original, when the Studio knows which it is, stands 1 wherever the window is opened from (a take's menu on the checked, the strip's
    // picks); a chip a version over the sheet makes any of them 1 and measures again, the others after it in the chips' order
    var org = abOrigin(sides);
    if (org && org.i > 0) sides = [sides[org.i]].concat(sides.filter(function (s, i) { return i !== org.i; }));
    var orig = org ? sides[0] : null, chips = sides.slice(), own = abOwnNames(chips.map(function (s) { return s.label || s.name; }));
    var was = document.activeElement, stop = false, timer = 0, enc = encodeURIComponent, blobs = [], R = null, at = 0, gen = 0, made = {}, waitT0 = 0, waitTick = 0;
    var names = [], q = "", words = {};
    Object.keys(AB_PIC).forEach(function (k) { var w = tt(AB_PIC[k]); if (w !== AB_PIC[k]) words[k] = w; });
    function order(list) {                             // HERESY 3340: the versions in this order, their numbers and the lab's question (the lab keys each order apart)
      sides = list;
      names = sides.map(function (s, i) { return (i + 1) + " · " + (s.label || s.name); });
      q = "/lab/abcompare?s=" + enc(JSON.stringify(sides.map(function (s) { return [s.name, s.path || ""]; }))) + "&names=" + enc(JSON.stringify(names)) +
        (Object.keys(words).length ? "&words=" + enc(JSON.stringify(words)) : "");
    }
    order(sides);
    var back = document.createElement("div");
    back.className = "hd-back ab-back";
    back.innerHTML = '<div class="hd-box hd-ab" role="dialog" aria-modal="true" aria-label="First and second"><div class="hd-title">First and second</div>' +
      '<div class="ab-first" role="group" translate="no" aria-label="' + esc(tt("Which version is 1, the one the others are measured against")) + '"><span class="ab-first-k">' +
      esc(tt("1 is")) + "</span>" + chips.map(function (s, k) {   // HERESY 3340: a chip a version, its number now; lit, the 1
        return '<button type="button" class="chip ab-first-v" data-ab-first="' + k + '" aria-pressed="false" data-tip-head="' + esc(s.label || s.name) + '"><b class="ab-first-n mono"></b>' +
          '<bdi class="ab-first-name">' + esc(own[k]) + "</bdi></button>";   // its own direction in a Hebrew page
      }).join("") + '<span class="ab-first-why"></span></div>' +
      '<div class="ab-body" translate="no"></div>' +   // HERESY 2640: the wait says what it does (run, below)
      '<div class="hd-acts"><span class="ab-files" translate="no"></span><span class="hd-spacer"></span><button type="button" class="btn small primary hd-yes">Close</button></div></div>';
    document.body.appendChild(back);
    var body = back.querySelector(".ab-body");
    function unblob() { blobs.forEach(function (u) { URL.revokeObjectURL(u); }); blobs = []; }
    function shut() {
      stop = true; clearTimeout(timer); clearInterval(waitTick); unblob();
      back.classList.remove("is-on"); back.classList.add("is-leaving");
      setTimeout(function () { back.remove(); }, 120);
      if (was && was.focus && was.isConnected) was.focus();
    }
    RuachEsc.on(back, shut);
    back.addEventListener("mousedown", function (e) { if (e.target === back) shut(); });
    back.querySelector(".hd-yes").addEventListener("click", shut);
    body.addEventListener("click", function (e) {
      var zp = e.target.closest("[data-zoom-pic]");      // HERESY 2641: a chart full screen in the tab
      if (zp && window.HeresyZoom) { window.HeresyZoom.picture(zp.dataset.zoomPic, tt("First and second")); return; }
      var pb = e.target.closest("[data-ab-pair]");
      if (!pb || !R) return;
      at = +pb.dataset.abPair;
      body.querySelector(".ab-pair").innerHTML = pairHtml();
      files();
    });
    back.querySelector(".ab-first").addEventListener("click", function (e) {   // HERESY 3340: this one 1, the others after it as the chips stand, measured again
      var b = e.target.closest("[data-ab-first]"), s = b ? chips[+b.dataset.abFirst] : null;
      if (!s || s === sides[0]) return;
      order([s].concat(chips.filter(function (x) { return x !== s; })));
      run();
    });
    requestAnimationFrame(function () { back.classList.add("is-on"); back.querySelector(".hd-yes").focus(); });
    function tick() {                                  // HERESY 2640: the seconds gone, till the sheet takes the window
      var t = back.isConnected && !stop && body.querySelector(".ab-wait-t");
      if (!t) { clearInterval(waitTick); return; }
      var s = Math.round((Date.now() - waitT0) / 1000);
      t.textContent = Math.floor(s / 60) + ":" + ("0" + (s % 60)).slice(-2);
    }
    function url(f) { return "/lab/abcompare/file?key=" + R.key + "&f=" + f; }
    function col(i, k) { var p = R.pairs[Math.max(0, i - 1)]; return p ? (i ? p.after : p.before)[k] : null; }
    function cells() {                                   // the measures: [head, [a value a version…], the difference or null]; a section: [its name, null, null, "sec"] (3414)
      var two = R.n === 2, rows = AB_ROWS.map(function (r) {
        if (r[0] === "#") return [tt(r[1]), null, null, "sec"];
        var v = names.map(function (n, i) { return abNum(col(i, r[0]), r[0]); }), a = col(0, r[0]), b = col(1, r[0]);
        return [tt(r[1]), v, two ? (a == null || b == null ? "—" : abNum(b - a, r[0], true)) : null];
      });
      return rows.concat(AB_REL.map(function (r) {
        if (r[0] === "#") return [tt(r[1]), null, null, "sec"];
        return [tt(r[1]), ["—"].concat(R.pairs.map(function (p) { return abNum(p[r[0]], r[0], r[0] !== "likeness" && r[0] !== "mrstft" && !/_hz$/.test(r[0])) + (r[0] === "lag_ms" && p.polarity === "inverted" ? " ⇅" : ""); })), two ? "" : null];
      }));
    }
    function abHeadHtml(n) {                           // HERESY 3380: «1 · » then the name in its own direction: a Hebrew page kept a Cyrillic name's numbers in place
      var m = /^(\d+ · )([\s\S]*)$/.exec(n);
      return m ? esc(m[1]) + "<bdi>" + esc(m[2]) + "</bdi>" : "<bdi>" + esc(n) + "</bdi>";
    }
    function table() {
      var two = R.n === 2;
      return '<table class="ab-tbl"><tr><th></th>' + names.map(function (n) { return '<th title="' + esc(n) + '">' + abHeadHtml(n) + "</th>"; }).join("") + (two ? '<th class="ab-d">Δ</th>' : "") + "</tr>" +
        cells().map(function (c, i) {
          if (c[3] === "sec") return '<tr class="ab-sec"><th colspan="' + (1 + names.length + (two ? 1 : 0)) + '">' + esc(c[0]) + "</th></tr>";   // 3414: a section's header
          return "<tr" + (i >= AB_ROWS.length ? ' class="ab-rel"' : "") + "><th>" + esc(c[0]) + "</th>" + c[1].map(function (v) { return "<td>" + esc(v) + "</td>"; }).join("") + (c[2] == null ? "" : '<td class="ab-d">' + esc(c[2]) + "</td>") + "</tr>";
        }).join("") + "</table>";   // HERESY 3298: Δ a column of its own
    }
    function pic(f) { return '<button type="button" class="ab-pic" data-zoom-pic="' + esc(url(f)) + '"><img src="' + esc(url(f)) + '" alt="" /></button>'; }   // HERESY 2641: in the page
    function zones(p) { var z = p.zones_db || {}; return Object.keys(z).map(function (k) { return [tt(AB_ZONES[k] || k), abNum(z[k], k, true)]; }); }
    function pairHtml() {
      var p = R.pairs[at], z = zones(p);
      return (R.n > 2 ? '<div class="ab-pairs" role="group">' + R.pairs.map(function (q2, i) {
        return '<button type="button" class="btn ghost small" data-ab-pair="' + i + '" aria-pressed="' + (i === at) + '">' + q2.nums[0] + " ↔ " + q2.nums[1] + "</button>";
      }).join("") + "</div>" : "") +
        '<h3 class="ab-h">' + esc(tt("Verdict")) + " · " + p.nums[0] + " ↔ " + p.nums[1] + '</h3><ul class="ab-verdict">' +
        (p.verdict12 || []).map(function (s) { return "<li>" + esc(abSay(s)) + "</li>"; }).join("") + "</ul>" +
        '<table class="ab-tbl ab-zones"><caption>' + esc(tt("The tone by zone at equal loudness, dB against 1")) + "</caption><tr><th></th>" + z.map(function (c) { return "<th>" + esc(c[0]) + "</th>"; }).join("") + "</tr>" +
        "<tr><th>" + p.nums[1] + " − " + p.nums[0] + "</th>" + z.map(function (c) { return "<td>" + esc(c[1]) + "</td>"; }).join("") + "</tr></table>" +
        pic("pair" + (at + 1) + "/spectrograms.jpg") + pic("pair" + (at + 1) + "/measures.png");
    }
    function md() {
      var two = R.n === 2, row = function (c) { return "| " + c.join(" | ") + " |"; };
      var dash = function (n) { var a = []; while (a.length < n) a.push("---"); return row(a); };
      var L = ["# " + tt("First and second"), "", row([""].concat(names, two ? ["\u0394"] : [])), dash(1 + names.length + (two ? 1 : 0))];
      cells().forEach(function (c) { L.push(c[3] === "sec" ? row(["**" + c[0] + "**"].concat(names.map(function () { return ""; }), two ? [""] : [])) : row([c[0]].concat(c[1], c[2] == null ? [] : [c[2]]))); });   // 3414: a section in bold
      R.pairs.forEach(function (p) {
        var z = zones(p);
        L.push("", "## " + tt("Verdict") + " · " + p.nums[0] + " ↔ " + p.nums[1], "");
        (p.verdict12 || []).forEach(function (s) { L.push("- " + abSay(s)); });
        L.push("", row([tt("The tone by zone at equal loudness, dB against 1")].concat(z.map(function (c) { return c[0]; }))), dash(1 + z.length),
          row([p.nums[1] + " − " + p.nums[0]].concat(z.map(function (c) { return c[1]; }))));
      });
      return L.join("\n") + "\n";
    }
    function files() {                                 // HERESY 3342: the pair's pictures under the pair's name (and the pair on their buttons past two), the rest the set's
      unblob();
      var HH = window.HeresyHistory, fit = HH && HH.fitName ? HH.fitName : function (x) { return x; }, lab = function (s) { return s.label || s.name; };
      var nums = R.pairs[at].nums, pair = nums[0] + " ↔ " + nums[1];
      var set = abFileName(sides.map(lab)), two = abFileName([sides[nums[0] - 1], sides[nums[1] - 1]].map(lab), pair);
      set = fit(set + ".json").replace(/\.json$/, ""); two = fit(two + ".jpg").replace(/\.jpg$/, "");   // cut once for the longest extension: one name a kind
      var blob = function (text, type) { var u = URL.createObjectURL(new Blob([text], { type: type })); blobs.push(u); return u; };
      var link = function (href, stem, ext, label) {
        var f = fit(stem + "." + ext);
        return '<a class="btn ghost small" href="' + esc(href) + '" download="' + esc(f) + '" data-tip="' + esc(tt("Downloads as “{0}”").replace("{0}", f)) + '">' + esc(label) + "</a>";
      };
      var p = "pair" + (at + 1) + "/", tag = R.n > 2 ? " " + pair : "";
      back.querySelector(".ab-files").innerHTML = link(blob(md(), "text/markdown"), set, "md", "MD") + link(blob(JSON.stringify(R, null, 1), "application/json"), set, "json", "JSON") +
        link(url(p + "spectrograms.jpg"), two, "jpg", "JPG" + tag) + link(url(p + "measures.png"), two, "png", "PNG" + tag) + (R.grid ? link(url("grid.jpg"), set, "jpg", "JPG ▦") : "");
    }
    function paintFirst() {                            // HERESY 3340: each chip its number in this order, the 1 lit; why the original is 1 while it is
      Array.prototype.forEach.call(back.querySelectorAll("[data-ab-first]"), function (b) {
        var n = sides.indexOf(chips[+b.dataset.abFirst]) + 1;
        b.setAttribute("aria-pressed", String(n === 1));
        b.querySelector(".ab-first-n").textContent = String(n);
        b.dataset.tip = tt(n === 1 ? "1: the others are measured against it" : "Make it 1: the others are measured against it, the sheet made again");
      });
      back.querySelector(".ab-first-why").textContent = orig && sides[0] === orig ? tt(AB_BY[org.by]) : "";
    }
    function sheet(j) {
      R = j; made[q] = j;
      back.querySelector(".hd-ab").classList.add("is-sheet");   // HERESY 3298: the box widens to the sheet; the wait and a failure keep the narrow one
      body.innerHTML = table() + (R.grid ? pic("grid.jpg") : "") + '<div class="ab-pair">' + pairHtml() + "</div>";
      files();
    }
    function poll(g, first) {                                 // HERESY 3340: an order left behind is not drawn (its sheet stays in the lab under its own key)
      fetch(q + window.HeresyJobs.by(first)).then(function (r) { return r.json().then(function (j) { return { s: r.status, j: j }; }, function () { return { s: r.status, j: null }; }); })
        .then(function (o) {
          if (stop || g !== gen) return;
          if (o.s === 202) { timer = setTimeout(function () { poll(g); }, 1500); return; }
          if (o.s !== 200 || !o.j || !o.j.key || !(o.j.pairs || []).length) throw new Error((o.j && o.j.error) || "HTTP " + o.s);
          sheet(o.j);
        })
        .catch(function (e) {
          if (stop || g !== gen) return;
          back.querySelector(".hd-ab").classList.remove("is-sheet");   // HERESY 3380: a failure keeps the narrow box (3298), after a chip's switch too
          var hand = window.HeresyJobs.byHand(e);         // HERESY 3573
          body.innerHTML = '<p class="' + (hand ? "ab-stopped" : "ab-err") + '">' + esc(hand ? tt("Stopped") : tt("First and second did not run: {0}").replace("{0}", e.message)) + "</p>";
        });
    }
    function run() {                                   // HERESY 3340: this order's sheet: one measured in this window comes back at once, else the wait and the lab
      gen++; clearTimeout(timer); clearInterval(waitTick); R = null; at = 0; unblob();
      back.querySelector(".ab-files").innerHTML = "";
      paintFirst();
      if (made[q]) return sheet(made[q]);
      back.querySelector(".hd-ab").classList.remove("is-sheet");   // HERESY 3380: the wait keeps the narrow box (3298), after a chip's switch as on opening
      body.innerHTML = abWait(names);
      waitT0 = Date.now(); waitTick = setInterval(tick, 1000);
      poll(gen, true);
    }
    run();
  }
  window.HeresyAB = { open: abOpen, origin: abOrigin, ownNames: abOwnNames, fileName: abFileName };   // HERESY 3340: the original's rules, for the checks; 3342: the files' names
  window.HeresyDerived = { cmp: { startAt: cmpStartAt, seek: cmpSeek, ticks: cmpTicks, keep: cmpKeep, hide: cmpHide, marks: cmpMarks, clockMs: clockMs, shift: cmpShift, isOrig: cmpIsOrig },   // HERESY 1995 · 2000: for the checks; 2063: isOrig
    init: init, setTake: setTake, take: function () { return state.take; } /* HERESY 3576 */, files: files, refresh: refresh, mdSizes: paintMdSizes, remasterSettings: remasterSettings, chainDeess: chainDeess, compareList: openCompare,
                           compareTwo: compareTwo, versions: function () { return cmpChoices(); }, cmpPaint: paintCmpSources,   // HERESY 2949: the Compare node
                           list: function () { return state.list.slice(); }, renderInto: renderInto,   // HERESY 1964   // 1506: the branches as the lab names them (kind, source), for the Refiner's canvas
                           marks: function (name) { return Object.assign({}, MARKS[name] || {}); },   // 1415; 1504
                           stemEngines: stemEngines, engines: function () { return engInfo; }, loadEngines: loadEngines,   // HERESY 3085: the stemmer's engines, for the chain
                           sent: sent, made: madeAt,   // HERESY 3573: a step's line followed to its end (the gateway's); when a branch was made
                           stemPack: stemPack,   // HERESY 3329: the part a refused split needs, for the DAW's split too
                           stemPrefs: engPrefs, stemPref: function (k, v) {   // HERESY 3116: the DAW's first split chooses as the node does, one choice
                             var p = engPrefs(); p[k] = v;
                             try { localStorage.setItem(ENG_KEY, JSON.stringify(p)); } catch (x) { /* private mode: for this page */ }
                             paintEngines();
                           } };
})();

// HERESY 2641: a lineage step's picture full screen in the tab, not in a window of its own
document.addEventListener("click", function (e) {
  var zp = e.target.closest && e.target.closest(".dv-pic[data-zoom-pic]");
  if (zp && window.HeresyZoom) { e.preventDefault(); window.HeresyZoom.picture(zp.dataset.zoomPic, zp.dataset.zoomTitle || ""); }
});
