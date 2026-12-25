// HERESY 3485 (Viktor 23.12.2026: «внедри ВЕРНУТЬ ПАПКУ»; discussions 52 and 53): bring songs back from a folder, over the lab's restore.py. A window: the
// folder of an old Studio named (or picked from those the lab found nearby), looked into, and what it holds said: the songs, how many are here already, the
// size and the room, the workspaces, ratings, notes, playlist and albums that come with them, and what else can come, each on a tick of its own. Then, on a
// yes, the copy with its progress and a Stop. The window may be closed while it copies: opened again, it shows where the copy is.
//   HeresyRestore.init(hooks) · open() · close() · state()   (hooks: toast, reload; the last two for the checks)
//   any element with data-restore-open opens it (the Librarian's column, an empty library, Engine → Folders)
(function () {
  "use strict";
  var W = null, H = {}, toldEnd = "";
  function tr(s) { return window.RuachI18n ? window.RuachI18n.t(s) : s; }
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  function fill(s) { var a = arguments; return tr(s).replace(/\{(\d)\}/g, function (_, i) { return a[+i + 1]; }); }   // the names inside are never looked up
  function num(n) { return String(+n || 0).replace(/\B(?=(\d{3})+(?!\d))/g, "\u202f"); }
  // a size stands as one word left to right (U+2066…U+2069), in a Hebrew line too
  function size(b) { return "\u2066" + (b >= 1e12 ? (b / 1e12).toFixed(2) + " TB" : b >= 1e9 ? (b / 1e9).toFixed(1) + " GB" : b >= 1e6 ? Math.round(b / 1e6) + " MB" : Math.max(b ? 1 : 0, Math.round(b / 1e3)) + " KB") + "\u2069"; }
  function of(j) { return "\u2066" + size(j.done) + " / " + size(j.total) + "\u2069"; }
  function lab(path, body) {
    var m = /[?&]scope=([^&#]+)/.exec(location.search);
    return fetch("/lab" + path + (body && m ? "?scope=" + m[1] : ""), body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : {})
      .then(function (r) { return r.json().then(function (d) { if (!r.ok) throw new Error(d.error || "HTTP " + r.status); return d; }); });
  }
  var ALSO = [["writer", "The Writer's texts"], ["pictures", "The Artist's pictures"], ["narrator", "The Narrator's voices and readings"], ["adapters", "The adapters (LoRAs)"], ["banks", "The instrument banks"]];
  function live(j) { return !!j && (j.phase === "looking" || j.phase === "copying" || j.phase === "writing"); }

  function open() {
    if (W) return;
    var back = document.createElement("div");
    back.className = "hd-back rst-back";
    back.innerHTML = '<div class="hd-box rst-box" role="dialog" aria-modal="true" aria-label="' + esc(tr("Bring songs back from a folder")) + '">' +
      '<div class="hd-title">' + esc(tr("Bring songs back from a folder")) + '</div><div class="rst-body"></div><div class="hd-acts"></div></div>';
    document.body.appendChild(back);
    W = { back: back, before: document.activeElement, job: null, view: "", path: "", found: null, also: null, error: "", timer: 0 };
    requestAnimationFrame(function () { back.classList.add("is-on"); });
    back.addEventListener("mousedown", function (e) { if (e.target === back && !live(W.job)) close(); });
    back.addEventListener("click", click);
    back.addEventListener("input", function (e) { if (e.target.id === "rstPath") { W.path = e.target.value; W.error = ""; } });
    back.addEventListener("change", function (e) { if (e.target.dataset.rstAlso) { W.also[e.target.dataset.rstAlso] = e.target.checked; paint(); } });
    back.addEventListener("keydown", function (e) {
      if (e.key === "Enter" && e.target.id === "rstPath") { e.preventDefault(); look(); }
      if (e.key !== "Tab") return;
      var f = Array.prototype.filter.call(back.querySelectorAll("button, input, summary"), function (x) { return !x.disabled && x.offsetParent; }), at = f.indexOf(document.activeElement);
      if (!f.length) return;
      if (at < 0 || (e.shiftKey ? at === 0 : at === f.length - 1)) { e.preventDefault(); f[e.shiftKey ? f.length - 1 : 0].focus(); }
    });
    back.addEventListener("toggle", function (e) { if (W && e.target.classList.contains("rst-more")) W.more = e.target.open; }, true);
    paint();
    lab("/restore").then(function (d) {                    // one on its way already (this window closed, or another browser's): shown as it is
      if (!W) return;
      if (live(d.job)) { W.job = d.job; W.path = d.job.path; follow(); }
      paint();
      if (!live(d.job)) lab("/restore/find").then(function (f) { if (W) { W.nearby = f.found || []; paint(); } }, function () { /* none offered: the field is there */ });
    }, function (e) { if (W) { W.error = e.message; paint(); } });
  }
  function close() {
    if (!W) return;
    clearTimeout(W.timer);
    var b = W.back, f = W.before, on = live(W.job) && W.job.phase !== "looking";
    if (live(W.job) && W.job.phase === "looking") lab("/restore/stop", {}).catch(function () { /* it ends by itself */ });
    W = null;
    b.classList.remove("is-on"); b.classList.add("is-leaving");
    setTimeout(function () { b.remove(); }, 160);
    if (f && f.focus && document.contains(f)) f.focus();
    if (on) watch();
  }
  // the window closed while songs are copied: the end is said all the same
  function watch() {
    setTimeout(function () {
      if (W) return;
      lab("/restore").then(function (d) { if (live(d.job)) return watch(); if (d.job) ended(d.job, true); }, watch);
    }, 3000);
  }
  function click(e) {
    var b = e.target.closest("button");
    if (!b || b.disabled) return;
    if (b.dataset.near) { W.path = b.dataset.near; W.error = ""; return look(); }
    if (b.dataset.do === "close") return close();
    if (b.dataset.do === "look") return look();
    if (b.dataset.do === "again") { W.job = null; W.found = null; W.error = ""; return paint(); }
    if (b.dataset.do === "stop") { b.disabled = true; return lab("/restore/stop", {}).catch(said); }
    if (b.dataset.do === "go") return go();
  }
  function said(e) { if (W) { W.error = e.message; W.job = live(W.job) ? W.job : null; paint(); } }
  function look() {
    if (live(W.job)) return;
    W.error = ""; W.found = null;
    W.job = { phase: "looking", n: 0, of: 0 };
    paint();
    return lab("/restore/look", { from: W.path }).then(function (d) { if (W) { W.job = d.job; follow(); paint(); } }, function (e) { if (W) { W.job = null; said(e); } });
  }
  function ticked() { return ALSO.map(function (a) { return a[0]; }).filter(function (k) { return W.found && W.found.also[k] && W.also[k]; }); }
  function go() {
    var f = W.found;
    return lab("/restore/start", { id: f.id, also: ticked() }).then(function (d) { if (W) { W.job = d.job; W.error = ""; follow(); paint(); } }, said);
  }
  function follow() {
    clearTimeout(W.timer);
    W.timer = setTimeout(function () {
      if (!W) return;
      lab("/restore").then(function (d) {
        if (!W) return;
        W.job = d.job;
        if (live(d.job)) follow();
        else if (d.job && d.job.phase === "looked") {
          W.found = d.job.found;
          if (!W.also) { W.also = {}; ALSO.forEach(function (a) { W.also[a[0]] = true; }); }
        } else if (d.job && !d.job.at) ended(d.job, false);
        paint();
      }, function () { if (W) follow(); });                // the lab silent a moment: asked again
    }, W.job && W.job.phase === "looking" ? 300 : 700);
  }
  function ended(j, away) {
    if (toldEnd === j.id || !j.made) return;
    toldEnd = j.id;
    if (H.reload && (j.made.songs || j.made.marks)) H.reload();
    if (away && H.toast) H.toast(fill("Songs brought back: {0}", num(j.made.songs)), j.phase === "failed" ? "bad" : "good");
  }

  // ---- what the window says
  function row(name, value, tip) { return '<div class="rst-row"' + (tip ? ' data-tip="' + esc(tip) + '"' : "") + "><span>" + esc(tr(name)) + '</span><b translate="no">' + value + "</b></div>"; }
  function bar(frac) { return '<div class="rst-bar" role="progressbar" aria-valuemin="0" aria-valuemax="100"' + (frac == null ? "" : ' aria-valuenow="' + Math.round(frac * 100) + '"') + '><i style="width:' + (frac == null ? 0 : Math.round(Math.max(0, Math.min(1, frac)) * 1000) / 10) + '%"></i></div>'; }
  function btn(act, word, cls, off) { return '<button type="button" class="btn small ' + (cls || "ghost") + '" data-do="' + act + '"' + (off ? " disabled" : "") + ">" + esc(tr(word)) + "</button>"; }
  function names(list, more) { return list.map(function (n) { return "<bdi>" + esc(n) + "</bdi>"; }).join(", ") + (more > list.length ? " … (" + num(more) + ")" : ""); }
  function withNames(s, list, more) { return esc(tr(s)).replace("{0}", '<span translate="no">' + names(list, more) + "</span>"); }

  function paint() {
    if (!W) return;
    var j = W.job, f = W.found, body = "", acts = "", view = live(j) ? j.phase : f && j && j.phase === "looked" ? "found" : j && j.made ? "end" : "ask";
    if (view === "ask") {
      var err = W.error || (j && j.phase === "failed" ? j.error : "");
      body = '<p class="hd-body">' + esc(tr("Name the folder of an old Studio, or its outputs folder, on the computer where this Studio runs. Its songs are copied here with their workspaces, ratings, notes and playlist; the old folder stays as it is.")) + "</p>" +
        '<label class="field"><span class="label">' + esc(tr("The folder's full path")) + '</span><input type="text" id="rstPath" class="hd-input" dir="ltr" translate="no" autocomplete="off" spellcheck="false" maxlength="2000" placeholder="/mnt/old-disk/Ruach_Studio · D:\\Ruach_Studio" value="' + esc(W.path) + '"></label>' +
        (err ? '<p class="rst-bad" role="alert" translate="no">' + esc(tr(err)) + "</p>" : "") +
        (W.nearby && W.nearby.length ? '<div class="rst-near"><span class="label">' + esc(tr("Found on that computer")) + "</span>" + W.nearby.map(function (n) {
          return '<button type="button" class="hd-item" data-near="' + esc(n.path) + '"><span class="hd-item-label" dir="ltr" translate="no">' + esc(n.path) + '</span><span class="hd-item-note" translate="no">' + esc(fill("songs: {0}", num(n.songs))) + "</span></button>";
        }).join("") + "</div>" : "");
      acts = btn("close", "Cancel") + btn("look", "Look into the folder", "primary");
    } else if (view === "looking") {
      body = '<p class="rst-now" translate="no">' + esc(j.of ? fill("Looking: {0} of {1}", num(j.n), num(j.of)) : tr("Looking into the folder…")) + "</p>" + bar(j.of ? j.n / j.of : null);
      acts = btn("stop", "Stop");
    } else if (view === "found") {
      var m = f.marks || {}, also = ALSO.filter(function (a) { return f.also[a[0]]; }), on = ticked();
      var need = f.bytes + on.reduce(function (s, k) { return s + f.also[k].bytes; }, 0), tight = need && need + f.margin > f.free;
      var marks = (m.placed || 0) + (m.ratings || 0) + (m.notes || 0) + (m.playlist || 0) + (m.albums || 0), some = f.bring || marks || f.owed || on.length;   /* HERESY 3497: owed: songs a run cut short brought without their marks */
      body = '<p class="rst-path" dir="ltr" translate="no">' + esc(f.path) + '</p><div class="rst-rows">' +
        row("Songs in that folder", num(f.songs)) + (f.here ? row("Here already", num(f.here)) : "") + row("To bring back", num(f.bring) + (f.bytes ? " · " + size(f.bytes) : "")) +
        (m.workspaces ? row("Workspaces the songs go into", num(m.workspaces)) : "") + (m.ratings ? row("Songs with ratings and marks", num(m.ratings)) : "") + "</div>" +
        // the rest under a fold: the window stays short for the one who only wants the songs back
        '<details class="rst-more"' + (W.more ? " open" : "") + "><summary>" + esc(tr("More")) + '</summary><div class="rst-rows">' + row("Free on the disk", size(f.free)) +
        (f.trash ? row("In the Trash here, left there", num(f.trash)) : "") +
        (f.renamed.length ? row("Under a new name", num(f.renamed.length), tr("Another song here has the same folder name, or the name has letters the player does not take (not Latin): the song's folder is named anew, its title stays, and its children, workspaces and marks follow it")) : "") +
        (m.notes ? row("Notes of yours on songs", num(m.notes)) : "") + (m.playlist ? row("Added to the playlist", num(m.playlist)) : "") + (m.albums ? row("Albums", num(m.albums)) : "") +
        '</div><p class="row-hint">' + esc(tr("Not brought: the settings, the saved styles, the Videographer's plans, the models and the training sets.")) + "</p></details>" +
        (f.songs && !f.has_marks ? '<p class="row-hint">' + esc(tr("No workspaces or ratings were found with these songs: they will stand under “Not in a workspace”.")) + "</p>" : "") +
        (m.frozen && m.frozen.length ? '<p class="row-hint">' + withNames("Frozen here, so left as they are: {0}", m.frozen.slice(0, 5), m.frozen.length) + "</p>" : "") +
        (f.mended ? '<p class="row-hint">' + esc(fill("Damaged songs mended from the old Studio's own backups: {0}", num(f.mended))) + "</p>" : "") +
        (f.nbroken ? '<p class="rst-bad">' + withNames("These songs are damaged and cannot come: {0}", f.broken.slice(0, 5), f.nbroken) + "</p>" : "") +
        (also.length ? '<div class="rst-also"><span class="label">' + esc(tr("Bring with them")) + "</span>" + also.map(function (a) {
          return '<label class="check"><input type="checkbox" data-rst-also="' + a[0] + '"' + (W.also[a[0]] ? " checked" : "") + "> <span>" + esc(tr(a[1])) + '</span> <span class="rst-n" translate="no">' + num(f.also[a[0]].n) + " · " + size(f.also[a[0]].bytes) + "</span></label>";
        }).join("") + "</div>" : "") +
        (tight ? '<p class="rst-bad" role="alert" translate="no">' + esc(fill("Not enough room: {0} to copy, {1} free, and 1 GB is left to spare.", size(need), size(f.free))) + "</p>"
          // HERESY 3497: a folder with no songs, or with damaged ones alone, is not «here already»
          : some ? "" : !f.songs ? '<p class="rst-bad" role="alert" translate="no">' + esc(fill("No songs in {0}: name the old Studio's folder, or its outputs folder, where each song is a folder of its own", f.path)) + "</p>"
          : !f.nbroken ? '<p class="rst-good">' + esc(tr("Everything from this folder is here already.")) + "</p>" : "") +
        (W.error ? '<p class="rst-bad" role="alert" translate="no">' + esc(tr(W.error)) + "</p>" : "");
      acts = btn("again", "Another folder") + btn("close", some ? "Cancel" : "Close") + (some ? btn("go", "Bring them back", "primary", tight) : "");
    } else if (view === "copying" || view === "writing") {
      body = '<p class="rst-now" translate="no">' + esc(view === "writing" ? tr("Putting the songs into their workspaces…")
          : j.part ? tr((ALSO.filter(function (a) { return a[0] === j.part; })[0] || ["", ""])[1]) + " · " + of(j)
          : fill("Song {0} of {1}", num(Math.min(j.n + 1, j.of)), num(j.of)) + " · " + of(j)) + "</p>" + bar(j.total ? j.done / j.total : 1) +
        '<p class="rst-song" translate="no"><bdi>' + esc(j.title || "") + "</bdi></p>" +
        '<p class="row-hint">' + esc(tr("You may close this window: the copying goes on, and the same button shows it again.")) + "</p>";
      acts = btn("stop", "Stop", "ghost", view === "writing") + btn("close", "Close");
    } else {
      var d = j.made, k = d.marks || {};
      body = (j.phase === "failed" ? '<p class="rst-bad" role="alert" translate="no">' + esc(tr("It did not go through:")) + " " + esc(tr(j.error)) + "</p>" : "") +
        (j.phase === "stopped" ? '<p class="hd-body">' + esc(tr("Stopped. What came is whole; look into the folder again to bring the rest.")) + "</p>" : "") +
        '<div class="rst-rows">' + row("Songs brought back", num(d.songs)) + (k.workspaces ? row("Workspaces the songs went into", num(k.workspaces)) : "") +
        (k.ratings ? row("Songs with ratings and marks", num(k.ratings)) : "") + (k.notes ? row("Notes of yours on songs", num(k.notes)) : "") +
        (k.playlist ? row("Added to the playlist", num(k.playlist)) : "") + (k.albums ? row("Albums", num(k.albums)) : "") +
        ALSO.map(function (a) { return d.also[a[0]] ? row(a[1], num(d.also[a[0]])) : ""; }).join("") + "</div>" +
        (k.frozen && k.frozen.length ? '<p class="row-hint">' + withNames("Frozen here, so left as they are: {0}", k.frozen.slice(0, 5), k.frozen.length) + "</p>" : "") +
        (d.nfailed ? '<p class="rst-bad">' + withNames("Not copied: {0}", d.failed.slice(0, 5).map(function (x) { return x.name + " (" + x.why + ")"; }), d.nfailed) + "</p>" : "");
      acts = btn("again", "Another folder") + btn("close", "Close", "primary");
    }
    var box = W.back.querySelector(".rst-body"), was = document.activeElement, id = was && W.back.contains(was) ? was.id || (was.dataset.rstAlso ? "also:" + was.dataset.rstAlso : was.dataset.do ? "do:" + was.dataset.do : "") : "", pos = was && was.id === "rstPath" ? was.selectionStart : null;
    box.innerHTML = body;
    W.back.querySelector(".hd-acts").innerHTML = acts;
    var to = id === "rstPath" ? box.querySelector("#rstPath") : id.indexOf("also:") === 0 ? box.querySelector('[data-rst-also="' + id.slice(5) + '"]') : id.indexOf("do:") === 0 ? W.back.querySelector('[data-do="' + id.slice(3) + '"]') : null;
    if (!to && W.view !== view) to = view === "ask" ? box.querySelector("#rstPath") : W.back.querySelector('[data-do="go"]:not(:disabled)') || W.back.querySelector(".hd-acts .btn");
    if (to) { to.focus(); if (pos !== null && to.id === "rstPath") to.setSelectionRange(pos, pos); }
    W.view = view;
  }

  document.addEventListener("click", function (e) { var b = e.target.closest && e.target.closest("[data-restore-open]"); if (b) { e.preventDefault(); open(); } });
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape" && W && !document.querySelector(".hd-back.is-on:not(.rst-back)")) { e.preventDefault(); e.stopPropagation(); close(); }
  }, true);
  window.addEventListener("ruach-lang", function () { if (W) { W.back.querySelector(".hd-title").textContent = tr("Bring songs back from a folder"); paint(); } });
  window.HeresyRestore = { init: function (hooks) { H = hooks || {}; }, open: open, close: close, state: function () { return W ? { view: W.view, job: W.job, found: W.found, path: W.path } : null; } };
})();
