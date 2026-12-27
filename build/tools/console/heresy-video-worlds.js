// HERESY 3515 (Viktor 26.12.2026, the five things for the Videographer, the third: looks as cards with a picture): the ready looks, twelve places with their
// colours and their pace (lab/video_worlds.py), beside «The look of the clip». A press fills Where, Colours and Through the song and never who is in it;
// words of his own there, or scenes already written, are asked about first, and one Undo takes either back. The plan keeps which look it is
(function () {
  "use strict";
  function $(id) { return document.getElementById(id); }
  var K = window.HeresyVideo && window.HeresyVideo.kit;
  if (!K) return;
  var S = K.state, tr = K.tr, esc = K.esc, KEYS = ["setting", "palette", "notes"], SCENE = ["shot", "camera", "motion", "light"], W = { list: null, busy: false };
  function flat(t) { return String(t || "").split(/\s+/).filter(Boolean).join(" "); }
  function look() { return KEYS.reduce(function (o, k) { var el = $("vdLook-" + k); o[k] = flat(el ? el.value : ""); return o; }, {}); }
  function same(w, l) { return KEYS.every(function (k) { return flat(w[k]) === l[k]; }); }
  function mine() { var l = look(); return KEYS.some(function (k) { return l[k]; }) && !(W.list || []).some(function (w) { return same(w, l); }); }   // words that are no card's
  function current() { var l = look(); return ((W.list || []).filter(function (w) { return same(w, l); })[0] || {}).id || ""; }
  function scenes() { return (S.plan && S.plan.exists ? K.collect().scenes : []).filter(function (s) { return SCENE.some(function (k) { return (s || {})[k]; }); }).length; }

  function close() { var b = $("vdWorldsWin"); if (b) b.remove(); document.removeEventListener("keydown", key, true); }
  function key(e) { if (e.key === "Escape" && $("vdWorldsWin") && !document.querySelector(".hd-box")) { e.preventDefault(); e.stopPropagation(); close(); } }
  function open() {
    if (!S.take || !S.plan || !S.plan.exists) return K.say(tr("No plan yet"), true);
    close();
    var back = document.createElement("div");
    back.className = "vdl-back"; back.id = "vdWorldsWin";
    back.innerHTML = '<div class="vdl-box" role="dialog" aria-modal="true" aria-label="' + esc(tr("Ready looks")) + '"><div class="vdl-head"><b class="vdl-title">' + esc(tr("Ready looks")) + "</b>" +
      '<button type="button" class="btn ghost small vdl-x" data-vdwx aria-label="' + esc(tr("Close")) + '" data-tip="' + esc(tr("Close")) + '">×</button></div>' +
      '<div class="vdl-grid vdw-grid" role="listbox"></div>' +
      '<div class="vdl-foot"><span class="vdl-about row-hint">' + esc(tr("A look fills Where, Colours and Through the song, in English, as the picture models read best. Who is in the clip stays as you wrote it.")) + "</span></div></div>";
    document.body.appendChild(back);
    back.addEventListener("click", function (e) {
      var b = e.target.closest && e.target.closest("button");
      if (e.target === back || (b && b.hasAttribute("data-vdwx"))) return close();
      if (b && b.dataset.vdworld) choose(b.dataset.vdworld);
    });
    document.addEventListener("keydown", key, true);
    draw();
    (W.list ? Promise.resolve({ worlds: W.list }) : K.api("/video/worlds")).then(function (d) { W.list = d.worlds || []; draw(); })
      .catch(function (e) { var g = back.querySelector(".vdw-grid"); if (g) g.innerHTML = '<p class="vdl-wait is-bad">' + esc(e.message) + "</p>"; });
  }
  function draw() {
    var g = document.querySelector("#vdWorldsWin .vdw-grid");
    if (!g) return;
    if (!W.list) { g.innerHTML = window.HeresyWait ? window.HeresyWait.panel(tr("Reading the looks…")) : ""; return; }
    var now = current();
    g.innerHTML = W.list.map(function (w) {
      var on = w.id === now, drawn = w.picture !== "jpg", pic = "/lab/video/world." + (w.picture || "svg") + "?id=" + encodeURIComponent(w.id) + "&k=" + (w.key || 0);
      return '<button type="button" class="vdl-tile" role="option" aria-selected="' + on + '" data-vdworld="' + esc(w.id) + '"' + (drawn ? ' data-tip="' + esc(tr("A drawing until the Artist has painted this look")) + '"' : "") + ">" +
        '<img loading="lazy" alt="" src="' + esc(pic) + '" /><span class="vdl-name">' + esc(tr(w.name)) + "</span></button>";
    }).join("");
    Array.prototype.forEach.call(g.querySelectorAll('[aria-selected="true"]'), function (b) { b.classList.add("is-on"); });
  }
  function choose(id) {
    var w = (W.list || []).filter(function (x) { return x.id === id; })[0], t = S.take;
    if (!w || W.busy || S.busy) return;
    if (current() === id) return close();
    var n = scenes(), own = mine(), D = window.HeresyDialog;
    if (!own && !n) return lay(w, false);
    if (!D) return;
    var said = own ? tr("These words of yours in Where, Colours and Through the song give way to the look «{0}».").replace("{0}", tr(w.name)) : tr("The look «{0}» for this clip.").replace("{0}", tr(w.name));
    D.choose(said + "\n\n" + (n ? tr("{0} scenes are written already, for the look before it.").replace("{0}", n) + " " : "") + tr("One Undo (Ctrl+Z) takes it back."),
      [{ label: tr("The look only"), value: "look" }].concat(n ? [{ label: tr("The look, and the scenes written again"), value: "scenes" }] : []), { cancel: "Cancel" }).then(function (how) {
      if (how && S.take === t) lay(w, how === "scenes");
    });
  }
  // the look laid and kept; with the scenes: the Writer asked first whether he is there, so no scene is emptied for nothing, then every scene written anew
  function lay(w, again) {
    var t = S.take, chat = window.ruachChat;
    W.busy = true;
    var ready = again ? (chat ? chat.refresh() : Promise.resolve({})).then(function (st) {
      if (!st.configured || !st.available || !st.use) throw new Error(tr("The Writer's chat server is not ready: Engine → Writer and Artwork"));
    }) : Promise.resolve();
    ready.then(K.settled).then(function () {
      if (S.take !== t || S.dirty) throw new Error(tr("what you changed could not be kept, so the look was not laid"));
      var l = {}, body = { name: t.name, world: w.id, look: l };
      KEYS.forEach(function (k) { l[k] = w[k]; });
      if (again) body.scenes = S.plan.shots.map(function () { return { shot: "", camera: "", motion: "", light: "" }; });
      return K.api("/video/save", body);
    }).then(function (p) {
      W.busy = false;
      if (S.take !== t) return;
      S.plan = p; close(); K.paint();
      K.say(tr("the look: {0}").replace("{0}", tr(w.name)));
      if (again) K.write({ sameStep: true });
    }).catch(function (e) { W.busy = false; if (S.take === t) { close(); K.say(e.message, true); } });
  }
  function paint() {
    var b = $("vdWorlds"), id = S.plan && S.plan.exists ? S.plan.world : "";
    if (!b) return;
    b.disabled = !S.plan || !S.plan.exists || S.busy;
    if (id && !W.list && !W.asked) { W.asked = true; K.api("/video/worlds").then(function (d) { W.list = d.worlds || []; paint(); }).catch(function () { /* the button says no name */ }); }
    var w = (W.list || []).filter(function (x) { return x.id === id; })[0];
    b.textContent = w ? tr("Ready look: {0}").replace("{0}", tr(w.name)) : tr("Ready looks…");
    b.setAttribute("aria-pressed", w ? "true" : "false");
  }
  function wire() {
    $("vdWorlds").addEventListener("click", open);
    $("view-video").addEventListener("input", function (e) { if (S.plan && S.plan.world && e.target.matches("#vdLook-setting, #vdLook-palette, #vdLook-notes") && W.list && !current()) { S.plan.world = ""; paint(); } });
  }
  K.plus({ wire: wire, paint: paint });
  window.HeresyVideo.worlds = { open: open, close: close, current: current };   // for the checks
})();
