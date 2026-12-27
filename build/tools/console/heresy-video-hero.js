// HERESY 3516 (Viktor 26.12.2026, the five things for the Videographer, the fourth): a hero from two photographs, a face and a full figure, beside «Pick
// the hero». The photographs lie with the plan on this Studio's own disk (lab/hero_photos.py) and are deleted for good when he says so; whose they may be
// is said in one plain line. Nothing is sent until «Use these photos». Shown only where the lab says it is open (plan.can.photos)
(function () {
  "use strict";
  function $(id) { return document.getElementById(id); }
  var K = window.HeresyVideo && window.HeresyVideo.kit;
  if (!K) return;
  var S = K.state, tr = K.tr, esc = K.esc, SLOTS = [["face", "Face"], ["figure", "Full figure"]], W = null, SHORT = 512, asked = 0;
  function open_() { return !!(S.can && S.can.photos); }
  function mine() { var h = S.plan && S.plan.exists && S.plan.hero; return h && h.photos ? h : null; }
  function there() { return (S.can && S.can.here) || []; }    // which lie on the disk, whoever the hero is now
  function url(which) { var h = mine() || {}; return "/lab/video/hero-photo?name=" + encodeURIComponent(S.take.name) + "&which=" + which + "&k=" + Math.round((h.agreed || 0) * 10); }
  function img(src, name) { return '<img class="vdh-thumb" alt="' + esc(tr(name)) + '" data-tip="' + esc(tr(name)) + '" src="' + esc(src) + '" />'; }
  // the photographs small: the ones chosen and not laid yet, else the plan's own
  function thumbs(got) {
    var h = mine();
    if (got) return SLOTS.map(function (s) { return got[s[0]] ? img(got[s[0]].url, s[1]) : ""; }).join("");
    return h ? SLOTS.map(function (s) { return h.photos[s[0]] ? img(url(s[0]), s[1]) : ""; }).join("") : '<span class="row-hint">' + esc(tr("No photos chosen yet")) + "</span>";
  }

  function close(keep) {
    if (!W) return;
    document.removeEventListener("keydown", key, true);
    if (!keep) SLOTS.forEach(function (s) { var x = W.a[s[0]]; if (x && x.file && x !== W.was[s[0]]) URL.revokeObjectURL(x.url); });
    W.el.remove(); W = null;
  }
  function key(e) { if (e.key === "Escape" && W && !document.querySelector(".hd-box")) { e.preventDefault(); e.stopPropagation(); close(); } }
  // choose(what was chosen before or null, then(got)): got = {face: {file, url} | {url}, figure, words, child}; a slot without a file keeps the photo on disk
  function choose(was, then) {
    close();
    var h = mine() || {}, on = h.photos ? Object.keys(h.photos) : there(), back = document.createElement("div"), a = was ? Object.assign({}, was) : { words: h.words || "", child: !!h.child };
    if (!was) on.forEach(function (k) { a[k] = { url: url(k) }; });   // those of a hero taken off lie there still
    back.className = "vdl-back vdh-back"; back.id = "vdHeroWin";
    back.innerHTML = '<div class="vdl-box vdf-box vdh-box" role="dialog" aria-modal="true" aria-label="' + esc(tr("A hero from two photos")) + '"><div class="vdl-head"><b class="vdl-title">' + esc(tr("A hero from two photos")) + "</b>" +
      '<button type="button" class="btn ghost small vdl-x" data-vdhx aria-label="' + esc(tr("Close")) + '" data-tip="' + esc(tr("Close")) + '">×</button></div><div class="vdf-body">' +
      '<div class="vdh-slots">' + SLOTS.map(function (s) {
        return '<div class="vdh-slot" data-vdhslot="' + s[0] + '"><button type="button" class="vdh-drop" data-vdhpick="' + s[0] + '"></button><button type="button" class="btn ghost small vdh-off" data-vdhoff="' + s[0] + '" hidden>' + esc(tr("Take it out")) + "</button></div>"; }).join("") + "</div>" +
      '<label class="field"><span class="label">' + esc(tr("Who is it, in one line: age, hair, clothes")) + '</span><input type="text" id="vdhWords" maxlength="600" autocomplete="off" translate="no" data-tip="' +
        esc(tr("A photo has no words to read: this line goes into every prompt about the hero. In English the picture models read it best")) + '" /></label>' +
      '<button type="button" class="vdf-opt vdh-child" id="vdhChild" aria-pressed="false" aria-describedby="vdhSure"></button><p class="row-hint vdh-sure" id="vdhSure" hidden>' + esc(tr("On by itself: the line speaks of someone under eighteen")) + "</p>" +
      '<p class="vdh-law">' + esc(tr("Only your own photos, or those of a person who agreed to it; never a famous face; a child only in plain everyday scenes.")) + "</p>" +
      '<p class="row-hint vdh-say" id="vdhSay"></p></div>' +
      '<div class="vdl-foot"><span class="row-hint vdl-about" data-tip="' + esc(tr("Qwen-Image 2.1 paints him, and its licence is for research and evaluation, not for commercial use")) + '">' +
        esc(tr("The photos stay on this Studio's disk: not in the backups' snapshots, not in the editor's zip.")) + '</span><button type="button" class="btn primary" id="vdhUse">' + esc(tr("Use these photos")) + "</button></div>" +
      '<input type="file" id="vdhFile" accept="image/*" hidden /></div>';
    document.body.appendChild(back);
    W = { el: back, a: a, was: was || {}, then: then, sure: !!a.child };
    $("vdhWords").value = a.words || "";
    back.addEventListener("click", function (e) {
      var b = e.target.closest && e.target.closest("button");
      if (e.target === back || (b && b.hasAttribute("data-vdhx"))) return close();
      if (!b || b.disabled) return;
      if (b.dataset.vdhpick) { $("vdhFile").dataset.which = b.dataset.vdhpick; $("vdhFile").click(); return; }
      if (b.dataset.vdhoff) { W.a[b.dataset.vdhoff] = null; return paint(); }
      if (b.id === "vdhChild" && !W.sure) { W.a.child = !W.a.child; return paint(); }
      if (b.id === "vdhUse") return use();
    });
    $("vdhFile").addEventListener("change", function () { var f = this.files && this.files[0], w = this.dataset.which; this.value = ""; if (f) take(w, f); });
    $("vdhWords").addEventListener("input", function () { W.a.words = this.value; paint(); sureSoon(); });
    ["dragover", "drop"].forEach(function (n) {
      back.addEventListener(n, function (e) {
        e.preventDefault();
        var s = e.target.closest && e.target.closest("[data-vdhslot]"), f = n === "drop" && e.dataTransfer && e.dataTransfer.files[0];
        Array.prototype.forEach.call(back.querySelectorAll(".vdh-slot"), function (x) { x.classList.toggle("is-over", n === "dragover" && x === s); });
        if (s && f) take(s.dataset.vdhslot, f);
      });
    });
    document.addEventListener("keydown", key, true);
    paint(); sureSoon();
    setTimeout(function () { var b = back.querySelector("[data-vdhpick]"); if (b) b.focus(); }, 0);
  }
  // whether the line speaks of a child: the lab knows the words, in one place
  function sureSoon() {
    var w = W, n = ++asked, line = W.a.words;
    setTimeout(function () {
      if (W !== w || n !== asked) return;
      K.api("/video/hero-child?words=" + encodeURIComponent(line || "")).then(function (b) { if (W === w && n === asked) { W.sure = !!b.child; if (b.child) W.a.child = true; paint(); } }).catch(function () { /* the lab decides again when the photos are laid */ });
    }, 250);
  }
  function take(which, f) {
    var w = W, u = URL.createObjectURL(f), im = new Image();
    im.onload = function () {
      if (W !== w) return URL.revokeObjectURL(u);
      if (Math.min(im.naturalWidth, im.naturalHeight) < SHORT) {
        URL.revokeObjectURL(u);
        return said(tr("the photo is too small: {0} × {1}, and its short side must be {2} px at least").replace("{0}", im.naturalWidth).replace("{1}", im.naturalHeight).replace("{2}", SHORT));
      }
      W.a[which] = { file: f, url: u }; said(""); paint();
    };
    im.onerror = function () { URL.revokeObjectURL(u); if (W === w) said(tr("This file is not a picture the browser can show: a JPEG, a PNG or a WebP, please")); };
    im.src = u;
  }
  function said(t) { var el = $("vdhSay"); if (el) { el.textContent = t; el.classList.toggle("is-bad", !!t); } }
  function paint() {
    var a = W.a;
    SLOTS.forEach(function (s) {
      var box = W.el.querySelector('[data-vdhslot="' + s[0] + '"]'), x = a[s[0]], b = box.querySelector(".vdh-drop"), html = (x ? '<img alt="" src="' + esc(x.url) + '" />' : '<span class="vdh-plus" aria-hidden="true">+</span>') + "<b>" + esc(tr(s[1])) + "</b>" +
        (x ? "" : "<small>" + esc(tr(s[0] === "face" ? "straight on, in even light" : "from head to shoes")) + "</small><small>" + esc(tr("a click, or drop it here")) + "</small>");
      if (b.dataset.sig !== html) { b.dataset.sig = html; b.innerHTML = html; }
      box.classList.toggle("is-set", !!x);
      box.querySelector(".vdh-off").hidden = !x;
    });
    var c = $("vdhChild");
    c.setAttribute("aria-pressed", a.child ? "true" : "false"); c.classList.toggle("is-on", !!a.child); c.disabled = W.sure;
    c.textContent = tr("A child");
    $("vdhSure").hidden = !W.sure;                          // why it stands there and cannot be turned off, without a pointer over it
    c.dataset.tip = tr(W.sure ? "On by itself: the line speaks of someone under eighteen" : "Pressed: plain everyday scenes alone, in ordinary clothes, by day, with family or friends");
    $("vdhUse").disabled = W.busy || !(a.face || a.figure) || !String(a.words || "").trim();
  }
  function use() {
    var a = W.a, then = W.then, w = W;
    a.words = String(a.words || "").replace(/\s+/g, " ").trim();
    if (then) { close(true); return then(a); }
    W.busy = true; paint();
    var t = S.take;
    K.settled().then(function () { return lay(t.name, a); }).then(function (p) {
      if (W === w) close();
      if (S.take !== t) return;
      S.plan = p; K.paint(); K.say(tr("the hero is set"));
    }).catch(function (e) { if (W === w) { W.busy = false; paint(); said(e.message); } else K.say(e.message, true); });
  }
  // the photographs chosen sent, then the hero made of them; the plan as it is then
  function lay(name, got) {
    var send = SLOTS.map(function (s) { return s[0]; }).filter(function (k) { return got[k] && got[k].file; });
    return send.reduce(function (before, k) {
      return before.then(function () {
        return fetch("/lab/video/hero-photo?name=" + encodeURIComponent(name) + "&which=" + k, { method: "POST", body: got[k].file })
          .then(function (r) { return r.json().then(function (b) { if (!r.ok) throw new Error(b.error || r.status); }); });
      });
    }, Promise.resolve()).then(function () {
      return K.api("/video/hero", { name: name, photos: SLOTS.map(function (s) { return s[0]; }).filter(function (k) { return got[k]; }), words: got.words, child: !!got.child });
    }).then(function (p) {
      if (S.take && S.take.name === name) S.can = Object.assign({}, S.can, { here: SLOTS.map(function (s) { return s[0]; }).filter(function (k) { return got[k] || there().indexOf(k) >= 0; }) });
      return p;
    });
  }
  function drop() {                                         // the photographs gone for good: asked, and said what stays
    var t = S.take;
    window.HeresyDialog.confirm(tr("Delete the hero's photos?") + "\n\n" + tr("They go for good, with every copy the Artist's runs keep. The pictures painted from them stay."), { ok: "Delete", danger: true }).then(function (ok) {
      if (!ok) return;
      K.settled().then(function () { return K.api("/video/hero", { name: t.name, delete_photos: true }); }).then(function (p) {
        if (S.take !== t) return;
        S.plan = p; S.can = Object.assign({}, S.can, { here: [] }); K.paint(); K.say(tr("the photos are deleted"));
      }).catch(function (e) { K.say(e.message, true); });
    });
  }
  // the hero's row in «The idea and the look»: what stands for him, the photographs' own buttons
  function row() {
    var h = mine();
    return { pics: h ? thumbs() + (h.child ? '<span class="tag">' + esc(tr("a child")) + "</span>" : "") : "", more: (open_() ? '<button type="button" class="btn ghost small" data-vdhopen>' + esc(tr(h ? "The photos…" : "Two photos…")) + "</button>" : ""),
      gone: h || there().length ? '<button type="button" class="btn ghost small" data-vdhdrop>' + esc(tr("Delete the photos")) + "</button>" : "" };
  }
  function wire() {
    $("vdHero").addEventListener("click", function (e) {
      if (e.target.closest("[data-vdhopen]")) choose(null, null);
      else if (e.target.closest("[data-vdhdrop]")) drop();
    });
  }
  K.plus({ wire: wire });
  window.HeresyVideo.photos = { open: open_, thumbs: thumbs, choose: choose, lay: lay, row: row, close: close };
})();
