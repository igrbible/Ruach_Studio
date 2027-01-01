// HERESY 3576 (GitHub #58, SanFranRan: «As I can split stems in my DAWs, how about a Refiner bridge … to make it usable with older cards like GTX 10xx?»):
// Bring your own stems. Files split or recorded elsewhere become a set of the Studio's, so every step made for stems takes them. The lab does the
// work (lab/stems_bring.py, POST /lab/stems/bring): it reads each file by its bytes, proposes what it is by its name, and lays the set.
//
//   HeresyBring.open({ files, fresh, refresh, say })   the dialog; files: a FileList dropped already; fresh: a new take proposed, not a set beside the take in hand
//
// Every [data-bring-stems] button opens it (its value "new": fresh), and so does a drop of files on the Refiner's Stems step (heresy-derived.js).
// The files go one at a time, each with its own line of progress: a set may weigh a gigabyte, and one refused file must not cost the others.
// Nothing is laid until the button is pressed; closed before that, the lab lets the files go.
(function () {
  "use strict";
  // the names the lab knows (stems_bring.NAMES), in plain words: what a file IS, for a DAW's own track names say it in every way there is
  var PARTS = [["vocals", "Voice, whole"], ["lead_vocal", "Lead voice"], ["backing_vocals", "Backing voices"], ["drums", "Drums and percussion"], ["bass", "Bass"],
    ["guitar", "Guitar"], ["piano", "Piano and keys"], ["winds", "Winds and brass"], ["other", "Everything else: strings, synths, effects"], ["instrumental", "Instrumental, whole"]];
  var VOICE = ["vocals", "lead_vocal", "backing_vocals"], MAX = 48, MAX_MB = 200;
  var ACCEPT = ".wav,.flac,.ogg,.opus,.mp3,.m4a,.aac";
  var S = null;                                        // the dialog open now

  function tr(s) { return window.RuachI18n ? window.RuachI18n.t(s) || s : s; }
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  function clock(t) { var s = Math.round(t), m = Math.floor(s / 60); return m + ":" + ("0" + s % 60).slice(-2); }
  function scope() { try { return new URLSearchParams(location.search).get("scope") || ""; } catch (e) { return ""; } }
  function hex() {
    var a = new Uint8Array(8);
    window.crypto.getRandomValues(a);
    return Array.prototype.map.call(a, function (b) { return ("0" + b.toString(16)).slice(-2); }).join("");
  }
  // the song's own name out of the files' («Nenka - Kick.wav», «Nenka - Bass.wav»: Nenka), a proposal for the new take
  function songOf(names) {
    if (names.length < 2) return "";
    var a = names.map(function (n) { return n.replace(/\.[^.]+$/, ""); }), k = a[0].length;
    a.forEach(function (n) { var i = 0; while (i < k && a[0].charAt(i) === n.charAt(i)) i++; k = i; });
    var cut = a[0].slice(0, k);
    if (a.some(function (n) { return n.length > k && /[^\s_\-.,(\[]/.test(n.charAt(k)); })) cut = cut.replace(/[^\s_\-.,(\[]*$/, "");   // never half a word both names begin with
    cut = cut.replace(/[\s_\-.,(\[]+$/, "");
    return /[^\d\s_\-.]{2}/.test(cut) ? cut : "";
  }

  // ---- what stands in the way, said before the button is pressed; the lab asks the same again (stems_bring.lay)
  function trouble() {
    var ready = S.rows.filter(function (r) { return r.state === "ready"; }), have = {};
    ready.forEach(function (r) { have[r.name] = 1; });
    if (S.rows.some(function (r) { return r.state === "wait" || r.state === "up" || r.state === "read"; })) return { wait: 1, say: tr("The files are on their way.") };
    if (!ready.length) return { say: tr("Bring one file at least.") };
    if (have.vocals && (have.lead_vocal || have.backing_vocals)) return { bad: 1, say: tr("the whole voice and its lead or backing are the same sound twice: bring one or the other") };
    if (have.instrumental && Object.keys(have).some(function (n) { return n !== "instrumental" && VOICE.indexOf(n) < 0; }))
      return { bad: 1, say: tr("the whole instrumental and its parts are the same sound twice: bring one or the other") };
    if (S.fresh && window.HeresyNames && S.title && window.HeresyNames.refusal(S.title, { max: 200 })) return { bad: 1, say: tr(window.HeresyNames.refusal(S.title, { max: 200 })) };
    return null;
  }

  // ---- the files, one after another
  function add(list) {
    Array.prototype.forEach.call(list || [], function (f) {
      var used = S.rows.map(function (r) { return r.n; }), n = S.next < MAX ? S.next++ : 0;   // a number of its own while there are any: the lab may still be reading a file taken off the list
      while (used.indexOf(n) >= 0) n++;
      if (n >= MAX) { S.say = tr(MAX + " stems at most"); S.bad = true; return; }
      var big = f.size > MAX_MB * 1048576;             // the lab's own limit (upload_guard.LIMIT_MB), told before the road, not after it
      S.rows.push({ n: n, file: f, label: f.name, state: big ? "bad" : "wait", pct: 0, name: "other",
        err: big ? tr("Refused: the file is {0} MB, past the limit of {1} MB").replace("{0}", (f.size / 1048576).toFixed(1)).replace("{1}", MAX_MB) : "" });
    });
    paint();
    next();
  }
  function next() {
    if (!S || S.rows.some(function (r) { return r.state === "up" || r.state === "read"; })) return;
    var r = S.rows.filter(function (x) { return x.state === "wait"; })[0];
    if (!r) return paint();
    var mine = S, x = r.xhr = new XMLHttpRequest(), sc = scope();
    r.state = "up"; r.pct = 0;
    mine.sent = true;
    x.open("POST", "/lab/stems/bring?id=" + mine.id + "&n=" + r.n + "&file=" + encodeURIComponent(r.label) + (sc ? "&scope=" + encodeURIComponent(sc) : ""));
    x.setRequestHeader("Content-Type", "application/octet-stream");
    x.upload.onprogress = function (e) { if (e.lengthComputable) { r.pct = Math.round(e.loaded / e.total * 100); progress(r); } };
    x.upload.onload = function () { if (r.state === "up") { r.state = "read"; r.pct = 100; progress(r); } };
    var end = function (err, d) {
      if (S !== mine || mine.rows.indexOf(r) < 0) return;                       // closed or taken off meanwhile
      r.xhr = null; r.file = err ? r.file : null;
      if (err) { r.state = "bad"; r.err = err; }
      else { r.state = "ready"; r.seconds = d.seconds; r.name = PARTS.some(function (p) { return p[0] === d.guess; }) ? d.guess : "other"; r.held = d.no_train ? d.no_train[0] : ""; }
      paint();
      next();
    };
    x.onerror = function () { end(tr("the upload broke off")); };
    x.onload = function () {
      var d = {};
      try { d = JSON.parse(x.responseText); } catch (e) { d = { error: x.statusText || String(x.status) }; }
      if (x.status === 404 && !d.seconds) return end(tr("This Studio's lab does not know this yet: restart the Studio"));   // the page newer than the lab running
      end(x.status === 200 ? "" : tr(d.error || String(x.status)), d);
    };
    x.send(r.file);
    paint();
  }
  function letGo() {                                   // closed without a set: the uploads end, the lab's copies go
    S.rows.forEach(function (r) { if (r.xhr) { try { r.xhr.abort(); } catch (e) { /* over already */ } } });
    if (S.sent) fetch("/lab/stems/bring?op=drop&id=" + S.id, { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" }).catch(function () { /* swept by the lab in six hours */ });
  }

  // ---- the set
  function make() {
    var mine = S, sc = scope(), body = { id: S.id, parts: S.rows.filter(function (r) { return r.state === "ready"; }).map(function (r) { return { n: r.n, name: r.name }; }) };
    if (S.fresh) body.title = S.title || S.song || ""; else body.take = S.take.name;
    S.making = true; S.say = ""; S.bad = false;
    paint();
    fetch("/lab/stems/bring?op=make" + (sc ? "&scope=" + encodeURIComponent(sc) : ""), { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) })
      .then(function (r) { return r.json().catch(function () { return {}; }).then(function (d) { if (!r.ok) throw new Error(d.error || "heresy-lab answered " + r.status); return d; }); })
      .then(function (d) { mine.made = d; mine.making = false; mine.done(true); }, function (e) {
        if (S !== mine) return;
        S.making = false; S.say = tr((e && e.message) || String(e)); S.bad = true;
        paint();
      });
  }
  // what the lab did to the sound on its way, said once it is done: nothing is lowered or cut in silence
  function told(d) {
    var m = d.stems || {}, out = [], cut = (m.files || []).filter(function (f) { return f.clipped_db; });
    out.push(tr("Your stems are in the tree: {0}").replace("{0}", (m.files || []).map(function (f) { return f.title || f.name; }).join(", ")));
    if (m.lowered_db) out.push(tr("together they went {0} dB over full scale, so all of them were lowered by as much").replace("{0}", m.lowered_db));
    if (cut.length) out.push(tr("over full scale and cut there: {0}").replace("{0}", cut.map(function (f) { return (f.title || f.name) + " " + tr(f.clipped_db + " dB"); }).join(", ")));
    return out.join(" \u00b7 ");
  }

  // ---- the dialog's body
  function rowHtml(r) {
    var t = S.take && S.take.seconds, off = !S.fresh && r.state === "ready" && t && Math.abs(r.seconds - t) > 0.06;
    var state = r.state === "wait" ? tr("waits its turn") : r.state === "up" ? r.pct + " %" : r.state === "read" ? tr("the lab reads it\u2026") : r.state === "bad" ? "" : clock(r.seconds);
    return '<li class="bs-row is-' + r.state + '" data-n="' + r.n + '"><span class="bs-file" translate="no" title="' + esc(r.label) + '">' + esc(r.label) + '</span><span class="bs-state mono">' + esc(state) + "</span>" +
      (r.state === "ready" ? '<select data-bs-name="' + r.n + '" aria-label="' + esc(tr("What it is: {0}").replace("{0}", r.label)) + '"' + (S.making ? " disabled" : "") + ">" + PARTS.map(function (p) {
        return '<option value="' + p[0] + '"' + (p[0] === r.name ? " selected" : "") + ">" + esc(tr(p[1])) + "</option>"; }).join("") + "</select>" : '<span class="bs-nosel"></span>') +
      '<button type="button" class="btn ghost small bs-off" data-bs-off="' + r.n + '" aria-label="' + esc(tr("Take it off the list")) + '" data-tip="' + esc(tr("Take it off the list")) + '"' + (S.making ? " disabled" : "") + ">\u2715</button>" +
      (r.state === "up" || r.state === "read" ? '<div class="job-bar"><i style="width:' + r.pct + '%"></i></div>' : "") +
      (r.err ? '<p class="bs-err" role="alert">' + esc(r.err) + "</p>" : "") +
      (off ? '<p class="bs-err">' + esc(tr("{0} s long, and the take {1} s: beside it a stem has to be as long as the take").replace("{0}", r.seconds.toFixed(2)).replace("{1}", t.toFixed(2))) + "</p>" : "") +
      (r.held ? '<p class="bs-note">' + esc(tr("never for training")) + ' \u00b7 <span translate="no">' + esc(r.held) + "</span></p>" : "") + "</li>";
  }
  function progress(r) {                               // the number and its line alone: the whole list drawn anew would shut a select in the hand
    var li = S && S.back.querySelector('.bs-row[data-n="' + r.n + '"]');
    if (!li || !li.classList.contains("is-" + r.state)) return paint();
    li.querySelector(".bs-state").textContent = r.state === "up" ? r.pct + " %" : tr("the lab reads it\u2026");
    var i = li.querySelector(".job-bar i");
    if (i) i.style.width = r.pct + "%";
  }
  function paint() {
    if (!S || !S.back) return;
    var b = S.back, box = b.querySelector(".bs-body"), a = document.activeElement, was = a && a.dataset && a.dataset.bsName, t = trouble();
    Array.prototype.forEach.call(box.querySelectorAll("[data-bs-to]"), function (c) { c.setAttribute("aria-pressed", String((c.dataset.bsTo === "new") === S.fresh)); c.disabled = S.making || (c.dataset.bsTo !== "new" && !S.take); });
    box.querySelector(".bs-to-say").textContent = S.fresh ? tr("A take of its own: its sound is the sum of the files, and a shorter one gets silence at its end.")
      : tr("A set of the take \u00ab{0}\u00bb: every file has to be as long as the take is.").replace("{0}", S.take.label);
    var tf = box.querySelector(".bs-title");
    tf.hidden = !S.fresh;
    S.song = songOf(S.rows.map(function (r) { return r.label; })) || (S.rows[0] ? S.rows[0].label.replace(/\.[^.]+$/, "") : "");
    tf.querySelector("input").placeholder = S.song;
    tf.querySelector("input").disabled = S.making;
    box.querySelector(".bs-rows").innerHTML = S.rows.map(rowHtml).join("");
    box.querySelector(".bs-rows").hidden = !S.rows.length;
    box.querySelector(".bs-hint").hidden = !S.rows.length;
    box.querySelector(".bs-drop").classList.toggle("is-small", !!S.rows.length);
    box.querySelector("[data-bs-pick]").disabled = S.making;
    var say = box.querySelector(".bs-say"), ask = box.querySelector(".bs-ask"), yes = b.querySelector(".hd-yes");
    say.textContent = S.making ? tr("The lab lays the stems\u2026") : S.say || (S.rows.length && t && !t.wait ? t.say : "");
    say.classList.toggle("is-bad", !S.making && !!(S.say ? S.bad : t && t.bad));
    ask.hidden = !S.asking;
    // under a long list the words would stand below the edge: brought into sight when they are new, never while one goes through the list
    if ((S.bad && S.say || "") !== (S.shown || "")) { S.shown = S.bad && S.say || ""; if (S.shown) say.scrollIntoView({ block: "nearest" }); }
    if (S.asking) ask.scrollIntoView({ block: "nearest" });
    b.querySelector(".hd-box > .hd-acts").hidden = !!S.asking;
    yes.textContent = S.fresh ? tr("Make the take") : tr("Make this set");
    yes.disabled = S.making || !!t;
    if (yes.disabled) { yes.dataset.grey = yes.dataset.tip = S.making ? tr("The lab lays the stems\u2026") : t.say; } else { delete yes.dataset.grey; delete yes.dataset.tip; }
    b.querySelector(".hd-no").disabled = S.making;
    if (was !== undefined && was !== null) { var s = box.querySelector('[data-bs-name="' + was + '"]'); if (s) s.focus(); }
  }
  // the dialog asks before it closes: true keeps it open (heresy-dialog.js, opts.hold)
  function hold(yes) {
    if (S.made) return false;
    if (S.making) return true;                         // seconds, and nothing to take back: the set is being written
    if (yes === true) {
      var a = document.activeElement, in2 = a && S.back.querySelector(".bs-body").contains(a);
      if (in2 && a.tagName === "BUTTON") { a.click(); return true; }           // Enter belongs to the button under the hand
      if (in2 && a.tagName === "SELECT") return true;
      if (!trouble()) make();
      return true;
    }
    if (!S.rows.some(function (r) { return r.state !== "bad"; })) { letGo(); return false; }
    S.asking = !S.asking;                              // files brought over a slow line are not lost to one stray click: asked; Esc once more goes back to them
    paint();
    if (S.asking) S.back.querySelector("[data-bs-back]").focus();
    return true;
  }

  function open(o) {
    o = o || {};
    if (S || !window.HeresyDialog) return Promise.resolve(null);
    var D = window.HeresyDerived, t = D && D.take ? D.take() : null;
    var mine = S = { id: hex(), next: 0, rows: [], take: t ? { name: t.name, label: t.label || t.name, seconds: +t.seconds || 0 } : null, fresh: !!o.fresh || !t, title: "", say: "", bad: false };
    var html = '<div class="bs-body"><p class="bs-lead">' + esc(tr("Stems made in your DAW or by another program become a set like one split here: the DAW, the Remaster and the voice's steps take them. No graphics card is needed.")) + "</p>" +
      '<div class="bs-to" role="group" aria-label="' + esc(tr("Where they go")) + '"><button type="button" class="chip" data-bs-to="take">' + esc(tr("Beside the take in hand")) + '</button><button type="button" class="chip" data-bs-to="new">' + esc(tr("As a new take")) + "</button></div>" +
      '<p class="bs-to-say row-hint"></p><label class="field bs-title" hidden><span class="label">' + esc(tr("Title")) + '</span><input type="text" autocomplete="off" maxlength="200" /></label>' +
      '<div class="bs-drop"><button type="button" class="btn small" data-bs-pick="1">' + esc(tr("Choose files\u2026")) + "</button><span>" + esc(tr("or drop them here")) + '</span><span class="bs-kinds">' +
      esc(tr("WAV, FLAC, OGG, MP3 or M4A, up to {0} MB each, every file from the song's very start").replace("{0}", MAX_MB)) + '</span><input type="file" multiple hidden accept="' + ACCEPT + '" /></div>' +
      '<p class="bs-hint row-hint" hidden>' + esc(tr("Say what each file is: the names are read as a first guess. Files of one kind, a kick and a snare, become one stem.")) + '</p><ul class="bs-rows" hidden></ul><p class="bs-say" role="status"></p>' +
      '<div class="bs-ask" role="alert" hidden><span>' + esc(tr("The files brought here would be let go.")) + '</span><button type="button" class="btn ghost small" data-bs-leave="1">' + esc(tr("Let them go")) +
      '</button><button type="button" class="btn small primary" data-bs-back="1">' + esc(tr("Back to the files")) + "</button></div></div>";
    return window.HeresyDialog.confirm(tr("Bring your own stems"), { html: html, cls: "bs-box", ok: tr("Make this set"), cancel: tr("Cancel"), hold: hold, onBox: function (back, done) {
      mine.back = back; mine.done = done;
      var box = back.querySelector(".bs-body"), inp = box.querySelector("input[type=file]"), over = 0;
      box.addEventListener("click", function (e) {
        var c = e.target.closest("[data-bs-to]"), off = e.target.closest("[data-bs-off]");
        if (c) { S.fresh = c.dataset.bsTo === "new"; S.say = ""; paint(); }
        else if (e.target.closest("[data-bs-pick]")) inp.click();
        else if (e.target.closest("[data-bs-back]")) { S.asking = false; paint(); }
        else if (e.target.closest("[data-bs-leave]")) { letGo(); done(false); }
        else if (off) {
          S.rows = S.rows.filter(function (r) { if (r.n !== +off.dataset.bsOff) return true; if (r.xhr) { try { r.xhr.abort(); } catch (x) { /* over */ } } return false; });
          S.say = ""; paint(); next();
        }
      });
      box.addEventListener("change", function (e) {
        if (e.target === inp) { add(inp.files); inp.value = ""; }
        else if (e.target.dataset.bsName !== undefined) { S.rows.forEach(function (r) { if (r.n === +e.target.dataset.bsName) r.name = e.target.value; }); S.say = ""; paint(); }
      });
      box.addEventListener("input", function (e) { if (e.target.closest(".bs-title")) { S.title = e.target.value.trim(); S.say = ""; paint(); } });
      // the whole window takes the drop while it is open: beside the box the browser would leave the Studio for the file
      back.addEventListener("dragenter", function (e) { if (has(e)) { over++; box.querySelector(".bs-drop").classList.add("is-over"); } });
      back.addEventListener("dragleave", function (e) { if (has(e) && --over <= 0) { over = 0; box.querySelector(".bs-drop").classList.remove("is-over"); } });
      back.addEventListener("dragover", function (e) { if (has(e)) e.preventDefault(); });
      back.addEventListener("drop", function (e) { if (!has(e)) return; e.preventDefault(); over = 0; box.querySelector(".bs-drop").classList.remove("is-over"); if (!S.making) add(e.dataTransfer.files); });
      paint();
      if (o.files && o.files.length) add(o.files);
    } }).then(function () {
      var d = mine.made;
      if (S === mine) S = null;
      if (!d) return null;
      var words = told(d);
      if (o.landed) o.landed(d, words, mine.fresh);
      return d;
    });
  }
  function has(e) { return !!e.dataTransfer && Array.prototype.indexOf.call(e.dataTransfer.types || [], "Files") >= 0; }

  window.HeresyBring = { open: open, has: has, songOf: songOf, parts: PARTS, state: function () { return S; } };
})();
