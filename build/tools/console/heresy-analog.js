// HERESY 3518 (Viktor 26.12.2026: «За аналоговый шлюз по рукам»): the analog gateway's desk in the Refiner's
// Audio I/O. What the gear is and which sockets it hangs on; «Find the loop» (two quiet chirps, the answer in a line of plain words); the gear's
// passport with its picture; Stop for whatever goes through the gear now. The lab does the work (lab/analog_desk.py, lab/analog_gate.py) and is asked
// how far it is; heresy-post.js keeps the panel, its devices and Keep, and calls mount, paint and shape here.
(function () {
  "use strict";
  var S = { st: null, dev: null, timer: 0, say: null, ends: 0 };
  // the lab's codes in the page's words (lab/analog_gate.py FIND says the same in English): {0}, {1} are the facts named beside
  var FIND = {
    fine: ["The loop is whole: each output comes back on its own input, the right way up."],
    nothing: ["Nothing came back up to {0} dBFS; the input hears {1} dBFS of its own. Is the gear on and not muted, are the cables in, is this the right input?", "level", "noise"],
    zeros: ["The input gives nothing but zeros: a muted input, or a program without the permission to use the microphone (Windows, macOS)."],
    one_missing: ["Channel {0} does not come back: its cable, or the gear's switch for that side.", "channel"],
    crossed: ["The cables are crossed: output 1 comes back on input 2. A pass puts it right by itself; better swap the two plugs."],
    both_on_one: ["Both outputs come back on input {0}: a mono cable, or the gear sums its two sides.", "input"],
    inverted: ["Channel {0} comes back upside down: a cable's pins, or the gear's phase switch. A pass turns it right by itself.", "channels"],
    leak: ["Each side is heard on the other at {0} dB: the two channels mix somewhere on the way.", "db"],
    hum: ["The loop hums at {0} Hz, {1} dBFS: a ground loop, or a cable beside a transformer.", "hz", "db"],
    noisy: ["The loop's noise is {0} dBFS: high for a take; is an input's gain far up?", "db"],
    hot: ["The gear gives {0} dB more than it gets: turn its output or the input's gain down, or the input will clip.", "db"],
    faint: ["The return is {0} dB under the send: turn the gear's output up, or see whether its line level is −10 dBV against +4 dBu.", "db"],
    apart: ["The two sides come back {0} dB apart, {1} louder: set them by the gear's knobs, the last decibel by Balance.", "db", "side"],
    lost_samples: ["The interface lost samples during the test: a larger buffer, another USB port, less load on the computer."]
  };
  var BAD = { nothing: 1, zeros: 1, one_missing: 1, both_on_one: 1, leak: 1, hum: 1, lost_samples: 1 };
  function $(id) { return document.getElementById(id); }
  function tr(s) { return window.RuachI18n && window.RuachI18n.t ? window.RuachI18n.t(s) : s; }
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  function num(v) { return String(v == null ? "\u2014" : v).replace(/^-/, "\u2212"); }
  function put(s) { var a = arguments; return tr(s).replace(/\{(\d)\}/g, function (_m, i) { return a[+i + 1]; }); }
  function clock(s) { s = Math.max(0, Math.round(s)); return Math.floor(s / 60) + ":" + ("0" + (s % 60)).slice(-2); }
  function ask(url, body) {
    return Promise.resolve().then(function () { return fetch(url, body === undefined ? { priority: "low" } : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }); })   // whatever asking brings, it never breaks who called (Keep)
      .then(function (r) { return r.json().catch(function () { return {}; }).then(function (j) { if (!r.ok) throw new Error(j.error || "HTTP " + r.status); return j; }); });
  }
  function opt(v, label, own) { return '<option value="' + esc(v) + '"' + (own ? ' translate="no"' : "") + ">" + esc(label) + "</option>"; }

  function mount(host) {
    if (!host || $("anKind")) return;
    host.innerHTML = '<div class="rm-grid an-shape">' +
      '<label class="field" data-tip="Two channels: one pass. One channel: the take goes twice, the left and then the right. An effect send gives back its effect alone, with its tail"><span class="label">What the gear is</span><select id="anKind">' +
        opt("stereo", "two channels: a compressor, an equalizer") + opt("mono", "one channel: the left, then the right") + opt("send", "an effect send: a reverb, a delay") + "</select></label>" +
      '<label class="field" data-tip="Which sockets of the interface the cables to the gear are in"><span class="label">Out sockets</span><select id="anOut"></select></label>' +
      '<label class="field" data-tip="Which sockets of the interface the cables from the gear are in"><span class="label">In sockets</span><select id="anIn"></select></label>' +
      '<label class="field" id="anTailBox" data-tip="How long the effect rings on after the take ends"><span class="label">Tail, s</span><input type="number" id="anTail" min="0.5" max="20" step="0.5" value="3" /></label></div>' +
      '<p class="an-warn" id="anWarn"></p>' +
      '<div class="dv-actions"><button type="button" class="btn primary small" id="anFind" data-tip="Two quiet chirps go out and come back: the gain, the noise, crossed cables, a side missing or upside down, said in plain words">Find the loop</button>' +
      '<button type="button" class="btn ghost small" id="anStop" hidden data-tip="Ends at once what goes through the gear now: a test or a pass. Nothing is written, the source stays">Stop</button>' +
      '<span class="row-hint mono" id="anState"></span></div>' +
      '<div class="an-found" id="anFound" aria-live="polite"></div>' +
      '<div class="an-pass"><div class="dv-actions"><button type="button" class="btn ghost small" id="anMeasure" data-tip="About half a minute: its response, its harmonics by level, its noise and balance, with a picture">Measure the gear</button>' +
      '<label class="field an-inline"><span class="label">Its name</span><input type="text" id="anGear" maxlength="80" /></label>' +
      '<label class="field an-inline" data-tip="No tone goes louder than this. Under a compressor\'s threshold it shows the box at rest; higher, at work"><span class="label">Tones up to</span><select id="anTop">' +
      ["-24", "-18", "-12", "-6"].map(function (v) { return '<option value="' + v + '"' + (v === "-18" ? " selected" : "") + ' translate="no">' + num(v) + " dBFS</option>"; }).join("") + "</select></label></div>" +
      '<div id="anPassports"></div></div>';
    $("anKind").addEventListener("change", function () { sockets(); tail(); });
    $("anFind").addEventListener("click", function () { start("find"); });
    $("anMeasure").addEventListener("click", function () { start("passport"); });
    $("anStop").addEventListener("click", stop);
    sockets(); tail(); warn();
    window.addEventListener("ruach-lang", redraw);
  }
  function tail() { $("anTailBox").hidden = $("anKind").value !== "send"; }
  function have(way) {                                   // how many sockets the chosen device has that way, when the lab knows
    var sel = $(way === "out" ? "auOut" : "auIn"), v = sel && sel.value, f = sel && sel._formats && sel._formats[v];
    var d = S.dev && (S.dev.gate_devices || []).filter(function (x) { return x.id === v; })[0];
    return d ? d[way] : f && f.channels || 0;
  }
  function sockets(wantOut, wantIn) {
    var one = $("anKind").value === "mono";
    [["anOut", "out", wantOut], ["anIn", "in", wantIn]].forEach(function (x) {
      var sel = $(x[0]), n = have(x[1]) || 8, keep = x[2] ? x[2].join(",") : sel.value, list = [];
      if (one) for (var k = 1; k <= Math.min(32, n); k++) list.push([String(k), String(k)]);
      else for (var p = 1; p + 1 <= Math.min(32, Math.max(2, n)); p += 2) list.push([p + "," + (p + 1), p + " / " + (p + 1)]);
      if (keep && !list.some(function (o) { return o[0] === keep; }) && x[2]) list.push([keep, keep.replace(",", " / ")]);
      sel.innerHTML = list.map(function (o) { return opt(o[0], o[1], true); }).join("");
      sel.value = list.some(function (o) { return o[0] === keep; }) ? keep : list[0][0];
    });
  }
  function shape() {                                     // what Keep sends beside the devices: only what is not the usual, as the lab keeps it
    var o = {}, kind = $("anKind") ? $("anKind").value : "stereo";
    if (!$("anKind")) return o;
    if (kind !== "stereo") o.kind = kind;
    [["anOut", "out_ch"], ["anIn", "in_ch"]].forEach(function (x) {
      var v = $(x[0]).value.split(",").map(Number);
      if (v.join(",") !== (kind === "mono" ? "1" : "1,2")) o[x[1]] = v;
    });
    if (kind === "send") o.tail_s = +$("anTail").value || 3;
    if ($("anGear").value.trim()) o.gear = $("anGear").value.trim();
    return o;
  }
  function paint(dev) {                                  // Audio I/O read its devices: the kept gateway into the fields, then what the lab knows of its loop
    if (!$("anKind")) return;
    S.dev = dev;
    var g = dev.gateway || {};
    $("anKind").value = g.kind || "stereo";
    $("anTail").value = g.tail_s || 3;
    if (document.activeElement !== $("anGear")) $("anGear").value = g.gear || "";
    sockets(g.out_ch, g.in_ch); tail();
    refresh();
  }
  function warn() {
    var el = $("anWarn"), one = S.st && S.st.one_pair;
    if (!el) return;
    el.classList.toggle("is-one", !!one);
    el.textContent = tr(one ? "This interface has one pair of outputs: monitors and headphones on it play what the gear is given. Turn them down before a test and before a pass, or listen through another card."
      : "Monitors and headphones on the gear's own interface may play what the gear is given: turn them down before a test and before a pass.");
  }
  function refresh() {
    return ask("/lab/audio/gateway").then(function (st) { S.st = st; redraw(); return st; }, function () { /* a lab from before this, or silent: the devices' own word says it */ });
  }
  function redraw() {
    if (!$("anKind")) return;
    warn(); found(); passports(); running();
  }
  function lines(r) {
    var c = (r && r.codes) || [];
    if (!c.length) c = [["fine", {}]];
    return c.filter(function (x) { return FIND[x[0]]; }).map(function (x) {
      var f = FIND[x[0]], t = tr(f[0]);
      f.slice(1).forEach(function (k, i) { t = t.replace("{" + i + "}", num(x[1][k])); });
      return { text: t, bad: !!BAD[x[0]], fine: x[0] === "fine" };
    });
  }
  function found() {
    var el = $("anFound"), r = S.st && S.st.found;
    if (!r) { el.innerHTML = ""; return; }
    var html = lines(r).map(function (l) { return '<p class="an-line' + (l.bad ? " is-bad" : l.fine ? " is-fine" : " is-note") + '" translate="no">' + esc(l.text) + "</p>"; }).join("");
    if (r.gain_db && r.noise_dbfs) {
      var n = function (a, sign) { return a.map(function (v) { return v == null ? "\u2014" : (sign && v > 0 ? "+" : "") + num(v); }).join(" / "); };
      html += '<p class="row-hint mono" translate="no">' + esc(put("gain {0} dB, noise {1} dBFS, heard at {2} dBFS", n(r.gain_db, true), n(r.noise_dbfs), num(r.level_db)) +
        (r.latency_ms != null ? " \u00b7 " + put("latency {0} ms", num(r.latency_ms)) : "") + " \u00b7 " + r.at) + "</p>";
    }
    el.innerHTML = html;
  }
  function passports() {
    var el = $("anPassports"), list = (S.st && S.st.passports) || [];
    var key = (window.RuachI18n ? window.RuachI18n.lang() : "") + JSON.stringify(list);
    if (key === S.listed) return;                      // the picture is not asked again at every look at the loop
    S.listed = key;
    if (!list.length) { el.innerHTML = ""; return; }
    var p = list[0], src = function (q, pic) { return "/lab/audio/passport?id=" + encodeURIComponent(q.id) + (pic ? "&picture=1" : ""); };
    var old = list.slice(1).map(function (q) { return '<a href="' + src(q, q.picture) + '" target="_blank" rel="noopener" translate="no">' + esc((q.gear ? q.gear + " \u00b7 " : "") + q.at) + "</a>"; }).join("");
    el.innerHTML = '<figure class="an-fig">' + (p.picture ? '<a href="' + src(p, true) + '" target="_blank" rel="noopener"><img loading="lazy" src="' + src(p, true) + '" alt="' + esc(tr("The gear's passport")) + '" /></a>' : "") +
      '<figcaption class="row-hint"><span translate="no">' + esc((p.gear ? p.gear + " \u00b7 " : "") + p.at) + '</span> \u00b7 <a href="' + src(p) + '" target="_blank" rel="noopener">' + esc(tr("the numbers")) + "</a></figcaption></figure>" +
      (old ? '<div class="an-old"><span class="row-hint">' + esc(tr("Earlier passports:")) + "</span> " + old + "</div>" : "");
  }
  function say(text, bad) { var el = $("anState"); el.textContent = text || ""; el.classList.toggle("is-bad", !!bad); }
  function running() {
    var j = S.st && S.st.job, q = (S.st && S.st.queue) || [], mine = j && (j.status === "queued" || j.status === "running"), other = !mine && q.filter(function (e) { return e.holding; })[0];
    $("anFind").disabled = $("anMeasure").disabled = !!mine;
    $("anStop").hidden = !(mine || other);
    clearTimeout(S.timer);
    if (mine) {
      if (j.status === "queued" && j.lamp) say(put("the lamp's queue: number {0}, about {1}", j.lamp.position, clock(j.lamp.eta || 0)));
      else say(tr(j.op === "find" ? "The chirps go out and come back\u2026" : "The gear is being measured\u2026") + " " + clock(Date.now() / 1000 - j.started));
      S.timer = setTimeout(refresh, 700);
    } else if (j && j.ended && j.ended !== S.ends) {
      S.ends = j.ended;
      say(j.status === "failed" ? put(j.op === "find" ? "The loop did not run: {0}" : "Not measured: {0}", tr(j.error || "")) : "", j.status === "failed");
    } else if (other) {
      say(put("Through the gear now: {0}", tr(other.label || "")));
      S.timer = setTimeout(refresh, 3000);
    } else if (!(j && j.ended)) say("");
  }
  function start(op) {
    var out = $("auOut"), g = (S.dev && S.dev.gateway) || {}, name = out && out.selectedOptions[0] ? out.selectedOptions[0].textContent : g.out;
    // the test plays through what is kept: another choice standing in the fields (the monitors' card, sockets 1 and 2) is kept first, never named instead
    var now = shape(), same = function (k, usual) { return JSON.stringify(now[k] || usual) === JSON.stringify(g[k] || usual); };
    if (!g.out || !g.in || out && out.value !== g.out || $("auIn") && $("auIn").value !== g.in || !same("kind", "stereo") || !same("out_ch", 0) || !same("in_ch", 0)) {
      say(tr("Keep the gateway's output and input first"), true); return;
    }
    var top = $("anTop").value, text = op === "find"
      ? put("Two quiet chirps go out through {0}, from \u221248 dBFS and never over \u221224. Turn down the monitors and headphones on this interface.", name)
      : put("A slow sweep and tones up to {0} dBFS go out through {1} for about half a minute. Turn down the monitors and headphones on this interface.", num(top), name);
    var go = window.HeresyDialog ? window.HeresyDialog.confirm(text, { ok: tr("Play it"), cancel: tr("Cancel") }) : Promise.resolve(true);
    go.then(function (yes) {
      if (yes !== true) return;
      $("anFind").disabled = $("anMeasure").disabled = true;   // at once, before the lab has answered
      say(tr(op === "find" ? "The chirps go out and come back\u2026" : "The gear is being measured\u2026"));
      ask("/lab/audio/" + op, op === "find" ? { top: -24 } : { top: +top, gear: $("anGear").value.trim() }).then(refresh, function (e) { $("anFind").disabled = $("anMeasure").disabled = false; say(tr(e.message), true); });
    });
  }
  function stop() {
    ask("/lab/audio/stop", {}).then(function (j) { say(j.stopped ? tr("Stopped") : ""); setTimeout(refresh, 400); }, function (e) { say(e.message, true); });
  }
  window.HeresyAnalog = { mount: mount, paint: paint, shape: shape, sockets: function () { if ($("anKind")) sockets(); }, refresh: refresh, lines: lines, state: function () { return S.st; } };
})();
