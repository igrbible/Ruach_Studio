// HERESY 3564 (Viktor 28.12.2026: «гони эту тройку идей»; the idea from a look at another studio that day, the code and the words our own): «Drop a
// folder of songs here», the door into the Trainer. A folder dropped anywhere in the room, chosen by its button, or named by its path on the Studio's own
// computer comes into datasets/raw/ (lab/train_intake.py): the songs, the words beside them (.txt, .lrc), a song's own style line. Then what was taken and
// what was not, each with its reason, and the next step. The files go one after another, straight from the disk, so a big folder holds nothing up; Cancel,
// or the page closed on the way, leaves nothing half-made. Large in the Material step and while there is neither a folder nor a run yet, one line in The set and Train.
//   HeresyTrainDrop.init({ api, toast, pick(name) → Promise, go(pane) }) · paint({ pane, folders, runs }) · take(files)   (the last for the checks)
(function () {
  "use strict";
  var SOUND = /\.(wav|flac|mp3|ogg|m4a|aac|amr|3gp|aiff?|wma|opus|mp2|ape|wv)$/i, WORDS = /\.(txt|lrc)$/i, SHOWN = 200, MOST = 5000, BIGGEST = 1000;   // MB a file, as lab/train_intake.py takes it
  var S = { h: null, pane: "raw", folders: 0, job: null, done: null, over: 0, path: false, said: "" };
  function $(id) { return document.getElementById(id); }
  function tr(s) { return window.RuachI18n ? window.RuachI18n.t(s) : s; }
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  function num(n) { return Number(n || 0).toLocaleString(window.RuachI18n && window.RuachI18n.locales ? window.RuachI18n.locales() : undefined); }
  function size(b) { return b >= 1e9 ? tr("{0} GB").replace("{0}", (b / 1e9).toFixed(1)) : tr("{0} MB").replace("{0}", num(Math.round(b / 1e6))); }
  function clock(s) { s = Math.round(s || 0); return Math.floor(s / 60) + ":" + ("0" + s % 60).slice(-2); }
  function scoped(p) { var m = /[?&]scope=([^&#]+)/.exec(location.search); return m ? p + (p.indexOf("?") < 0 ? "?" : "&") + "scope=" + m[1] : p; }
  function ico(n) { return window.HeresyIcons ? window.HeresyIcons.ui(n, "ib-svg") : ""; }
  function why(w) {                                   // the lab's words: one of them carries a name, the gate's carry their numbers
    var m = /^the same song as (.*)$/.exec(w || "");
    return m ? tr("the same song as {0}").replace("{0}", m[1]) : tr(w || "");
  }

  // ---- the files of a drop: folders walked in steps, a hundred names at a time, so the page never stands still
  function walk(entries, into) {
    var line = entries.slice(), skipped = 0;
    return new Promise(function (ok) {
      (function next() {
        if (!line.length || into.length > MOST) return ok(into);
        var e = line.shift();
        if (!e || e.name.charAt(0) === ".") { skipped += 1; return next(); }
        if (e.isFile) return e.file(function (f) { into.push({ file: f, path: e.fullPath.replace(/^\//, "") }); if (into.length % 50) next(); else setTimeout(next, 0); }, function () { into.push({ file: null, path: e.fullPath.replace(/^\//, "") }); next(); });
        var r = e.createReader();
        (function more() { r.readEntries(function (list) { if (!list.length) return next(); line = line.concat(Array.prototype.slice.call(list)); more(); }, function () { next(); }); })();
      })();
    });
  }
  function ofInput(list) {
    return Array.prototype.map.call(list, function (f) { return { file: f, path: f.webkitRelativePath || f.name }; })
      .filter(function (x) { return !x.path.split("/").some(function (p) { return p.charAt(0) === "."; }); });
  }

  // ---- the import
  function post(path, body) { return S.h.api(scoped(path), body); }
  function take(list) {
    if (S.job) return S.h.toast(tr("A folder is on its way in already: wait for its end, or cancel it"), true);
    if (!list.length) return say(tr("Nothing was in it."));
    if (list.length > MOST) return say(tr("Over {0} files at once: take a folder nearer to the songs.").replace("{0}", num(MOST)));
    if (!list.some(function (x) { return SOUND.test(x.path); })) return say(tr("No songs in it: WAV, FLAC, MP3, OGG and M4A are looked for, in its subfolders too."));
    // one folder dropped: its name is the set's, and its files stand under it; several things, or loose songs: the first folder's, else «songs»
    var tops = {}, one = "";
    list.forEach(function (x) { tops[x.path.indexOf("/") > 0 ? x.path.split("/")[0] : ""] = 1; });
    if (Object.keys(tops).length === 1 && !tops[""]) { one = Object.keys(tops)[0]; list.forEach(function (x) { x.path = x.path.slice(one.length + 1); }); }
    list.sort(function (a, b) { return a.path.localeCompare(b.path, undefined, { numeric: true }); });
    // a take's folder says «never for training» in its meta.json: that goes along, for the lab to read
    var big = function (x) { return x.file.size > BIGGEST * 1048576; };
    var send = list.filter(function (x) { return x.file && !big(x) && (SOUND.test(x.path) || WORDS.test(x.path) || /(^|\/)(meta|request)\.json$/i.test(x.path)); }), total = send.reduce(function (n, x) { return n + x.file.size; }, 0);
    var J = S.job = { id: "", name: one || Object.keys(tops).filter(Boolean)[0] || "songs", n: 0, of: send.length, bytes: 0, total: total, now: "", from: Date.now(), left: [], stop: window.AbortController ? new AbortController() : null };
    list.forEach(function (x) {
      if (!x.file) J.left.push({ file: x.path, why: "it could not be read from the disk" });
      else if (SOUND.test(x.path) && big(x)) J.left.push({ file: x.path, why: "Refused: the file is " + (x.file.size / 1048576).toFixed(1) + " MB, past the limit of " + BIGGEST + " MB" });
      else if (!SOUND.test(x.path) && !WORDS.test(x.path) && send.indexOf(x) < 0) J.left.push({ file: x.path, why: "not a song and not a text: the Trainer takes songs and their words" });
    });
    S.done = null; S.said = ""; paint();
    post("/train/intake/begin", { name: J.name, files: send.length, bytes: total }).then(function (d) {
      J.id = d.id;
      if (J.off) throw new Error("stopped");
      var at = 0;
      return (function next() {
        if (J.off) throw new Error("stopped");
        if (at >= send.length) return post("/train/intake/finish", { id: J.id });
        var x = send[at++];
        J.now = x.path; paint();
        var done = function () { J.n += 1; J.bytes += x.file.size; return next(); };
        if (!x.file.size) { J.left.push({ file: x.path, why: "the file is empty" }); return done(); }
        return fetch("/lab" + scoped("/train/intake/file?id=" + J.id + "&path=" + encodeURIComponent(x.path)), { method: "POST", headers: { "Content-Type": "application/octet-stream" }, body: x.file, signal: J.stop ? J.stop.signal : undefined })
          .then(function (r) { return r.status === 413 ? J.left.push({ file: x.path, why: "Refused: the file is " + (x.file.size / 1048576).toFixed(1) + " MB, past the limit of 1024 MB" }) : r.json().then(function (b) { if (!r.ok) throw new Error(b.error || "HTTP " + r.status); return b; }); }).then(done, function (e) {
            if (J.off || e.name === "AbortError") throw new Error("stopped");
            if (e instanceof TypeError) throw new Error(tr("The Studio did not take {0}: the line broke. Nothing half-made is left; drop the folder again.").replace("{0}", x.path));
            throw e;
          });
      })();
    }).then(function (d) { d.rows = d.rows.concat(J.left.map(function (x) { return { file: x.file, state: "left", why: x.why }; })); end(d); }, function (e) { fell(J, e); });
  }
  function fell(J, e) {
    if (S.job !== J) return;
    S.job = null;
    if (J.id && !J.off) post("/train/intake/stop", { id: J.id }).catch(function () { /* the lab's next start sweeps it */ });
    if (!J.off) say(tr(e.message || String(e))); else paint();
  }
  function path(p) {
    if (S.job) return;
    var J = S.job = { id: "", name: "", n: 0, of: 0, bytes: 0, total: 0, now: "", from: Date.now(), here: true };
    S.done = null; S.said = ""; paint();
    post("/train/intake/folder", { path: p }).then(function (d) {
      J.id = d.id;
      (function look() {
        if (S.job !== J) return;
        S.h.api("/train/intake?id=" + J.id).then(function (s) {
          if (S.job !== J) return;
          J.name = s.name; J.n = s.done; J.of = s.total; J.bytes = s.bytes; J.total = s.bytes_total; J.now = s.now;
          if (s.status === "open") { paint(); return setTimeout(look, 700); }
          if (s.status === "failed") return fell(J, new Error(s.error));
          end(s);
        }).catch(function (e) { fell(J, e); });
      })();
    }).catch(function (e) { fell(J, e); });
  }
  function end(d) {
    S.job = null;
    if (d.status === "stopped") return paint();
    S.done = d; S.path = false; paint();
    if (d.status === "done") S.h.pick(d.name);
    var b = document.querySelector("#trDrop .td-next .btn:not(:disabled)"); if (b) b.focus({ preventScroll: true });
  }
  function cancel() {
    var J = S.job;
    if (!J) return;
    J.off = true;
    if (J.stop) J.stop.abort();
    S.job = null;
    if (J.id) post("/train/intake/stop", { id: J.id }).catch(function () { /* the lab's next start sweeps it */ });
    say(tr("Cancelled: nothing of it is left in the Trainer. Your own folder is as it was."));
  }
  function say(t) { S.said = t; paint(); }

  // ---- the look
  function rows(list, cls) {
    return '<ul class="td-list ' + cls + '">' + list.slice(0, SHOWN).map(function (r) {
      return '<li><span class="td-file" translate="no">' + esc(r.file) + "</span>" + (r.why ? '<span class="td-why">' + esc(why(r.why)) + "</span>" : r.seconds ? '<span class="td-why mono">' + clock(r.seconds) + "</span>" : "") + "</li>";
    }).join("") + (list.length > SHOWN ? "<li>" + esc(tr("and {0} more").replace("{0}", num(list.length - SHOWN))) + "</li>" : "") + "</ul>";
  }
  function doneHtml(d) {
    var songs = d.rows.filter(function (r) { return r.state === "taken" && r.kind === "song"; }), words = d.rows.filter(function (r) { return r.state === "taken" && r.kind === "words"; }), left = d.rows.filter(function (r) { return r.state !== "taken"; });
    var ok = d.status === "done", few = songs.length < 2, secs = songs.reduce(function (n, r) { return n + (r.seconds || 0); }, 0);
    return '<div class="td-done"><div class="td-head"><b>' + (ok ? esc(tr("«{0}» is in the Trainer")).replace("{0}", '<span translate="no">' + esc(d.name) + "</span>") : esc(tr("No song could be taken"))) + "</b></div>" +
      '<div class="td-cols">' + (songs.length ? "<div><h4>" + esc(tr("Taken: {0}").replace("{0}", num(songs.length)) + " · " + clock(secs) + " · " + tr("with words beside them: {0}").replace("{0}", num(words.length))) + "</h4>" + rows(songs, "is-in") + "</div>" : "") +
      (left.length ? "<div><h4>" + esc(tr("Not taken: {0}").replace("{0}", num(left.length))) + "</h4>" + rows(left, "is-out") + "</div>" : "") + "</div>" +
      (ok && few ? '<p class="td-say">' + esc(tr("A set needs two songs at least: add one and drop the folder again.")) + "</p>" : "") +
      '<div class="td-next">' + (ok ? '<span' + (few ? ' tabindex="0" data-tip="' + esc(tr("A set needs two songs at least")) + '"' : "") + '><button type="button" class="btn primary" data-td="set"' + (few ? ' disabled data-grey="' + esc(tr("A set needs two songs at least")) + '"' : "") + ">" + esc(tr("Next: the set ›")) + "</button></span>" +
        '<button type="button" class="btn ghost" data-td="look">' + esc(tr("Look at the songs and their words")) + "</button>" : "") +
      '<button type="button" class="btn ghost" data-td="again">' + esc(tr(ok ? "Another folder" : "Choose another folder")) + "</button></div></div>";
  }
  function goingHtml(J) {
    var pct = J.total ? Math.min(100, Math.round(100 * J.bytes / J.total)) : null;
    return '<div class="td-going"><div class="td-head"><b>' + esc(tr("The songs come in…")) + '</b><span class="td-count mono">' + (J.of ? esc(tr("{0} of {1}").replace("{0}", num(J.n)).replace("{1}", num(J.of)) + " · " + size(J.total)) : "") + "</span></div>" +
      '<div class="wt-prog' + (pct == null ? " is-open" : "") + '" role="progressbar" aria-label="' + esc(tr("The songs come in…")) + '"' + (pct == null ? "" : ' aria-valuemin="0" aria-valuemax="100" aria-valuenow="' + pct + '"') + "><i" + (pct == null ? "" : ' style="width:' + pct + '%"') + "></i></div>" +
      '<div class="td-now" translate="no">' + esc(J.now) + '</div><p class="td-say">' + esc(tr("Each song is copied and listened through once, to be sure it is whole. You may go to another room meanwhile.")) + "</p>" +
      '<button type="button" class="btn ghost small" data-td="cancel" data-no-icon>' + esc(tr("Cancel")) + "</button></div>";
  }
  function restHtml(big) {
    var act = '<button type="button" class="btn ' + (big ? "primary" : "ghost small") + '" data-td="choose">' + esc(tr("Choose a folder…")) + "</button>";
    return big ? '<div class="td-rest"><span class="td-ico" aria-hidden="true">' + ico("folder-input") + '</span><b class="td-title">' + esc(tr("Drop a folder of songs here")) + "</b>" +
      '<p class="td-say">' + esc(tr("WAV, FLAC, MP3, OGG or M4A. The words of a song may lie beside it under its name, as .txt or .lrc. The songs are copied; your folder stays as it is.")) + "</p>" +
      '<div class="td-acts">' + act + '<button type="button" class="btn ghost" data-td="path" aria-expanded="' + S.path + '">' + esc(tr("It is on the Studio's computer…")) + "</button></div>" +
      (S.path ? '<form class="td-path"><label class="field grow"><span class="label">' + esc(tr("The folder's full path on the Studio's computer")) + '</span><input type="text" id="tdPath" dir="ltr" autocomplete="off" spellcheck="false" placeholder="/media/music/My songs" /></label><button type="submit" class="btn primary">' + esc(tr("Bring it in")) + "</button></form>" : "") +
      (S.noRuns ? '<p class="td-say">' + esc(tr("The set you make here can be carried to a Studio on Linux and trained there.")) + "</p>" : "") +   // HERESY 3601
      (S.said ? '<p class="td-say is-note" role="status">' + esc(S.said) + "</p>" : "") + "</div>"
      : '<div class="td-line"><span class="td-ico" aria-hidden="true">' + ico("folder-input") + "</span><span>" + esc(tr("A new set: drop a folder of songs here")) + "</span>" + act + (S.said ? '<span class="td-say is-note" role="status">' + esc(S.said) + "</span>" : "") + "</div>";
  }
  function paint(o) {
    var el = $("trDrop");
    if (!el) return;
    if (o) { S.pane = o.pane; S.folders = o.folders || o.runs; S.noRuns = !!o.noRuns; }
    var big = S.pane === "raw" || !S.folders, html = S.job ? goingHtml(S.job) : S.done ? doneHtml(S.done) : restHtml(big), at = $("tdPath"), typed = at ? at.value : "", held = at && document.activeElement === at;
    el.className = "tr-drop" + (S.job || S.done ? " is-busy" : big ? " is-big" : " is-line") + (S.over ? " is-over" : "");
    el.hidden = !!S.folders && !S.job && !S.done && !S.said && !S.over && (S.pane === "run" || S.pane === "stereo");   // a run's curves and the stereo guard keep their height; a drop is taken there too
    if (S.html === html || S.press) return;            // a button held down is not taken from under the hand
    S.html = html; el.innerHTML = html;
    if ($("tdPath")) { $("tdPath").value = typed; if (held) $("tdPath").focus(); }
  }
  function files(e) { return !!(e.dataTransfer && Array.prototype.indexOf.call(e.dataTransfer.types || [], "Files") >= 0); }
  function lora() { var b = document.querySelector('.tr-mode[data-trmode="lora"]'); return !b || b.classList.contains("is-on"); }   // the banks' half has its own way in
  function init(hooks) {
    var room = $("view-train"), el = $("trDrop");
    if (!room || !el) return;
    S.h = hooks;
    var inp = document.createElement("input");       // where a browser knows no folders (a phone), it chooses many files instead
    inp.type = "file"; inp.id = "tdFiles"; inp.multiple = true; inp.hidden = true; inp.setAttribute("webkitdirectory", "");
    el.insertAdjacentElement("afterend", inp);
    inp.addEventListener("change", function () { var list = ofInput(inp.files); inp.value = ""; if (list.length) take(list); });
    room.addEventListener("dragenter", function (e) { if (files(e) && lora()) { e.preventDefault(); S.over += 1; paint(); } });
    room.addEventListener("dragover", function (e) { if (files(e) && lora()) { e.preventDefault(); e.dataTransfer.dropEffect = S.job ? "none" : "copy"; } });
    room.addEventListener("dragleave", function (e) { if (files(e) && lora()) { S.over = Math.max(0, S.over - 1); paint(); } });
    room.addEventListener("drop", function (e) {
      if (!files(e) || !lora()) return;
      e.preventDefault();
      S.over = 0;
      var items = e.dataTransfer.items, ent = [], i;
      for (i = 0; items && i < items.length; i++) { var x = items[i].kind === "file" && items[i].webkitGetAsEntry ? items[i].webkitGetAsEntry() : null; if (x) ent.push(x); }
      if (!ent.length) return take(ofInput(e.dataTransfer.files));
      walk(ent, []).then(take);
    });
    el.addEventListener("click", function (e) {
      var b = e.target.closest("[data-td]"), k = b && b.dataset.td;
      if (!b) return;
      if (k === "choose") inp.click();
      else if (k === "path") { S.path = !S.path; paint(); if (S.path) $("tdPath").focus(); }
      else if (k === "cancel") cancel();
      else if (k === "again") { S.done = null; paint(); var c = el.querySelector('[data-td="choose"]'); if (c) c.focus(); }
      else if (k === "look") { S.done = null; S.h.go("raw"); }
      else if (k === "set") { S.done = null; S.h.go("set"); }
    });
    ["pointerdown", "keydown"].forEach(function (t) { el.addEventListener(t, function (e) { if (e.target.closest("button") && (t === "pointerdown" || e.key === " " || e.key === "Enter")) S.press = true; }); });
    ["pointerup", "pointercancel", "keyup", "blur", "dragend"].forEach(function (t) { window.addEventListener(t, function () { if (S.press) setTimeout(function () { S.press = false; paint(); }, 0); }); });
    el.addEventListener("submit", function (e) { e.preventDefault(); var v = $("tdPath").value.trim(); if (v) path(v); else say(tr("Write the folder's full path first")); });
    window.addEventListener("ruach-lang", function () { S.html = ""; paint(); });
    window.addEventListener("pagehide", function () {   // the page closed on the way: nothing half-made stays (a folder of the Studio's own computer goes on by itself)
      if (S.job && S.job.id && !S.job.here && navigator.sendBeacon) navigator.sendBeacon("/lab/train/intake/stop", new Blob([JSON.stringify({ id: S.job.id })], { type: "application/json" }));
    });
    paint();
  }
  window.HeresyTrainDrop = { init: init, paint: paint, take: take, path: path, cancel: cancel, state: function () { return S; } };
})();
