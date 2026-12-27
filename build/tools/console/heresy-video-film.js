// HERESY 3514 (Viktor 26.12.2026, after Google Flow Music's and Suno's clips, the five things for the Videographer, the second): «Film it for me». Four
// questions in one window (who the hero is, what look, what shape, the words on the screen or not) and the Studio goes on by itself: the plan and the
// scenes here, with the Writer; then one order to the lab (vg_film.py over the night queue), on one card, with the page open or closed: the pictures, the
// motion, the clip or the reel. The shape is asked, never guessed. A line under the bar says where it stands, with Stop and Go on, which does only what
// is missing. And the shape itself, «Shape of the pictures», beside «Places in a frame»
(function () {
  "use strict";
  function $(id) { return document.getElementById(id); }
  var K = window.HeresyVideo && window.HeresyVideo.kit;
  if (!K) return;
  var S = K.state, tr = K.tr, esc = K.esc, LOOKS = ["setting", "palette", "notes"], F = { st: null, of: null, timer: 0, run: null, a: null, win: null, worlds: null, hidden: "" };
  var SHAPES = [["16:9", "song", "Wide, the whole song"], ["9:16", "song", "Upright, the whole song"], ["9:16", "reel", "Upright, a reel of the chorus"]];
  function flat(t) { return String(t || "").split(/\s+/).filter(Boolean).join(" "); }
  function wait(ms) { return new Promise(function (ok) { setTimeout(ok, ms); }); }
  function plan() { return S.plan && S.plan.exists ? S.plan : null; }
  function other(fmt) {                                    // the shots whose picture is of another shape: [i]
    var w = { "16:9": 16 / 9, "9:16": 9 / 16, "1:1": 1 }[fmt || "16:9"];
    return ((plan() || {}).shots || []).map(function (s, i) { return s.frame && s.frame_wh && Math.abs(s.frame_wh[0] / s.frame_wh[1] / w - 1) > 0.05 ? i : -1; }).filter(function (i) { return i >= 0; });
  }
  // «about 25 min», «about 7½ h»: to five minutes, then to half an hour
  function about(s) {
    var m = Math.max(5, Math.round(s / 300) * 5), h = Math.round(s / 1800) / 2;
    return m < 60 ? tr("about {0} min").replace("{0}", m) : tr("about {0} h").replace("{0}", (Math.floor(h) || "") + (h % 1 ? "½" : ""));
  }
  function own(l) { return LOOKS.some(function (k) { return flat(l[k]); }) && !(F.worlds || []).some(function (w) { return LOOKS.every(function (k) { return flat(w[k]) === flat(l[k]); }); }); }
  function scope(pick) {                                   // the shots under the reel, the whole song's without one
    var ss = plan().shots, out = ss.map(function (s, i) { return !pick || (s.t1 > pick.t0 + 0.001 && s.t0 < pick.t1 - 0.001) ? i : -1; }).filter(function (i) { return i >= 0; });
    if (!pick) return out;                                 // a sliver under 0.6 s at an end joins its neighbour in the reel (video_reel.shots_in): it is not written, painted or filmed
    while (out.length > 1 && ss[out[0]].t1 - pick.t0 < 0.6) out.shift();
    while (out.length > 1 && pick.t1 - ss[out[out.length - 1]].t0 < 0.6) out.pop();
    return out;
  }

  // ---- the shape of the pictures, in «The idea and the look»
  function shape(fmt) {
    var t = S.take, was = (plan() || {}).format || "16:9";
    if (!plan() || fmt === was) return;
    K.settled().then(function () { return K.api("/video/save", { name: t.name, format: fmt }); }).then(function (p) {
      if (S.take !== t) return;
      S.plan = p; K.paint();
      var n = other(fmt);
      if (!n.length || !window.HeresyDialog) return;
      window.HeresyDialog.choose(tr("Pictures of another shape: {0}.").replace("{0}", n.length) + "\n\n" + tr("Cropped, each is cut around its subject when it is filmed and when the clip is made. Drawn again, the ones they had are put aside, not deleted."),
        [{ label: tr("Crop them"), value: "crop", current: true }, { label: tr("Draw them again"), value: "again" }], { cancel: "Cancel" }).then(function (how) {
        if (how !== "again" || S.take !== t) return;
        var body = { name: t.name, shots: n, prompts: {}, heroes: plan().hero ? n.filter(K.heroIn) : [] };
        n.forEach(function (i) { body.prompts[i] = K.picture(i); });
        K.api("/video/frames", body).then(K.jobs).catch(function (e) { K.say(e.message, true); });
      });
    }).catch(function (e) { K.say(e.message, true); paint(); });
  }

  // ---- the window: four questions on one page
  function close() { if (F.win) { F.win.remove(); K.unpick(); } F.win = null; F.ask = null; document.removeEventListener("keydown", key, true); }
  function key(e) { if (e.key === "Escape" && F.win && !document.querySelector(".hd-box, #vdHeroWin") && !document.querySelector("#vdPick:not([hidden])")) { e.preventDefault(); e.stopPropagation(); close(); } }
  function open() {
    var t = S.take;
    if (!t || t.session || S.busy) return;
    close();
    var p = plan(), was = (p && p.film) || {}, l = p ? K.collect().look : {};
    F.a = { hero: p && p.hero ? (p.hero.photos ? "photos" : "picture") : l.characters ? "words" : "none", words: l.characters || "", picked: null, photos: null,
      world: "", shape: -1, lyrics: was.lyrics !== false, again: !!was.again, anew: true };
    if (was.scope) SHAPES.forEach(function (x, i) { if (x[0] === (p.format || "16:9") && x[1] === was.scope) F.a.shape = i; });   // his own answer of before, never a guess
    F.ask = null; F.writer = null;
    var back = document.createElement("div");
    back.className = "vdl-back"; back.id = "vdFilmWin";
    back.innerHTML = '<div class="vdl-box vdf-box" role="dialog" aria-modal="true" aria-label="' + esc(tr("Film it for me")) + '"><div class="vdl-head"><b class="vdl-title">' + esc(tr("Film it for me")) + "</b>" +
      '<button type="button" class="btn ghost small vdl-x" data-vdfx aria-label="' + esc(tr("Close")) + '" data-tip="' + esc(tr("Close")) + '">×</button></div><div class="vdf-body"></div><div class="vdl-foot vdf-foot"></div></div>';
    document.body.appendChild(back); F.win = back;
    back.addEventListener("click", press);
    back.addEventListener("input", function (e) { if (e.target.id === "vdfWords") { F.a.words = e.target.value; foot(); } });
    document.addEventListener("keydown", key, true);
    draw(); foot();
    K.api("/video/film?window=1&name=" + encodeURIComponent(t.name)).then(function (b) { if (F.win === back) { F.ask = b; if (b.can) S.can = b.can; draw(); foot(); } })
      .catch(function (e) { if (F.win === back) { F.ask = { error: e.message }; foot(); } });
    (F.worlds ? Promise.resolve() : K.api("/video/worlds").then(function (d) { F.worlds = d.worlds || []; })).then(function () {
      if (F.win !== back) return;
      if (p && p.world) F.a.world = p.world;
      draw();
    }).catch(function () { /* the song's own words are offered alone */ });
    writer().then(function (ok) { if (F.win === back) { F.writer = ok; foot(); } });
  }
  function writer() {
    var chat = window.ruachChat;
    return (chat ? chat.refresh() : Promise.resolve({})).then(function (st) { return !!(st.configured && st.available && st.use); }, function () { return false; });
  }
  // what is made already for another hero or another look than the ones chosen now: {scenes, pics, videos}, null when nothing differs or nothing is there
  function there() {
    var p = plan(), a = F.a;
    if (!p) return null;
    var l = K.collect().look, h = p.hero ? (p.hero.photos ? "photos" : "picture") : l.characters ? "words" : "none", n = function (fn) { return p.shots.filter(fn).length; };
    var other = a.hero !== h || (a.hero === "words" && flat(a.words) !== flat(l.characters)) || !!a.picked || !!a.photos || a.world !== (p.world || "");
    var t = { scenes: n(function (s) { return K.written(s.scene); }), pics: n(function (s) { return s.frame; }), videos: n(function (s) { return s.video; }) };
    return other && (t.scenes || t.pics) ? t : null;
  }
  function opt(q, v, on, body, cls, tip) {
    return '<button type="button" role="radio" aria-checked="' + !!on + '" class="vdf-opt' + (on ? " is-on" : "") + (cls ? " " + cls : "") + '" data-vdfq="' + q + '" data-vdfv="' + esc(v) + '"' + (tip ? ' data-tip="' + esc(tip) + '"' : "") + ">" + body + "</button>";
  }
  function row(n, name, inner, more) {
    return '<section class="vdf-q"><h4 class="mini" id="vdfQ' + n + '">' + n + " · " + esc(tr(name)) + '</h4><div class="vdf-row" role="radiogroup" aria-labelledby="vdfQ' + n + '">' + inner + "</div>" + (more || "") + "</section>";
  }
  function heroPic() {
    var a = F.a, h = a.picked || (plan() && plan().hero && plan().hero.file ? plan().hero : null);
    return h ? '<img class="vd-hero-pic" alt="" src="/lab/artist/file?id=' + encodeURIComponent(h.run) + "&file=" + encodeURIComponent("thumbs/" + String(h.file).replace(/\.png$/, ".jpg")) + '" />' : "";
  }
  function draw() {
    var box = F.win && F.win.querySelector(".vdf-body"), a = F.a;
    if (!box) return;
    var at = document.activeElement && document.activeElement.id === "vdfWords" ? document.activeElement.selectionStart : -1, top = box.scrollTop;
    var p = plan(), l = p ? K.collect().look : {}, mine = own(l), T = there(), wide = T && a.anew ? 0 : a.shape >= 0 ? other(SHAPES[a.shape][0]).length : 0, HP = window.HeresyVideo.photos;
    var hero = [["none", "Nobody, places and things"], ["words", "In words"], ["picture", "A picture…"]].concat(HP && HP.open() ? [["photos", "Two photos…"]] : []).map(function (x) { return opt("hero", x[0], a.hero === x[0], esc(tr(x[1]))); }).join("");
    var more = a.hero === "words" ? '<input type="text" id="vdfWords" maxlength="600" translate="no" autocomplete="off" value="' + esc(a.words) + '" placeholder="' + esc(tr("a man of sixty with a grey beard, a linen shirt and a straw hat")) + '" aria-label="' + esc(tr("The hero in words")) + '" />'
      : a.hero === "picture" ? '<div class="vdf-more">' + (heroPic() || '<span class="row-hint">' + esc(tr("Choose a picture of the Artist")) + "</span>") + '<button type="button" class="btn ghost small" data-vdfpick="1">' + esc(tr(heroPic() ? "Another picture…" : "Choose…")) + "</button></div>"
      : a.hero === "photos" && HP ? '<div class="vdf-more">' + HP.thumbs(a.photos) + '<button type="button" class="btn ghost small" data-vdfphotos="1">' + esc(tr("The photos…")) + "</button></div>" : "";
    var looks = opt("world", "", !a.world, '<span class="vdf-song">' + esc(tr("From the song's own words")) + "</span>", "is-look") + (F.worlds || []).map(function (w) {
      return opt("world", w.id, a.world === w.id, '<img loading="lazy" alt="" src="/lab/video/world.' + (w.picture || "svg") + "?id=" + encodeURIComponent(w.id) + "&k=" + (w.key || 0) + '" /><span>' + esc(tr(w.name)) + "</span>", "is-look");
    }).join("");
    var over = a.world && mine ? '<p class="row-hint">' + esc(tr("Your words in Where, Colours and Through the song give way to this look; one Undo takes them back.")) + "</p>" : "";
    var made = T ? '<div class="vdf-row vdf-crop vdf-made" role="radiogroup"><span class="row-hint">' + esc(tr("Made already, for the hero and the look before: scenes {0}, pictures {1}.").replace("{0}", T.scenes).replace("{1}", T.pics)) + "</span>" +
      opt("anew", "1", a.anew, esc(tr("Make them again")), "", tr("The ones they had are put aside, not deleted")) + opt("anew", "", !a.anew, esc(tr("Keep them"))) + "</div>" : "";
    var fr = SHAPES.map(function (x, i) { return opt("shape", i, a.shape === i, '<i class="vdf-frame" data-f="' + x[0] + '" data-s="' + x[1] + '" aria-hidden="true"></i><span>' + esc(tr(x[2])) + "</span>"); }).join("");
    var crop = wide ? '<div class="vdf-row vdf-crop" role="radiogroup"><span class="row-hint">' + esc(tr("Pictures of another shape: {0}.").replace("{0}", wide)) + "</span>" + opt("again", "", !a.again, esc(tr("Crop them"))) +
      opt("again", "1", a.again, esc(tr("Draw them again")), "", tr("The ones they had are put aside, not deleted")) + "</div>" : "";
    box.innerHTML = row(1, "Who is the hero?", hero, more) + row(2, "What look?", looks, over + made) + row(3, "What shape?", fr, crop) +
      row(4, "The words on the screen?", opt("lyrics", "1", a.lyrics, esc(tr("Yes"))) + opt("lyrics", "", !a.lyrics, esc(tr("No"))));
    box.scrollTop = top;
    if (at >= 0 && $("vdfWords")) { $("vdfWords").focus(); $("vdfWords").setSelectionRange(at, at); }
  }
  function lack() {                                         // why it cannot start yet: [words, the way there]
    var a = F.a, b = F.ask || {}, W = window.HeresyWeights, p = plan();
    var pack = function (n) { return W && W.packButton ? W.packButton(n) : ""; };
    if (b.error) return [b.error];
    if (!F.ask) return [tr("Looking at this take…"), ""];
    if (!b.lyrics) return [tr("This take has no lyrics: the shots are cut where the lines are sung, so there is nothing to cut them by yet.")];
    if (b.film && (b.now && b.now !== "writing")) return [tr("This take is being filmed already: the line under the bar says where it stands.")];
    if ((b.painters || {})[heroes() ? "hero" : "words"]) return [tr("The pictures need Qwen-Image, which is not all here."), pack("qwen")];
    if (F.writer === false && !(p && !(a.anew && there()) && p.shots.every(function (s) { return K.written(s.scene); }))) return [tr("The Writer's chat server is not ready: Engine → Writer and Artwork"), '<button type="button" class="btn ghost small" data-vdfwriter>' + esc(tr("Engine → Writer")) + "</button>"];
    if (a.shape < 0) return [tr("Choose the shape first.")];
    if (a.hero === "words" && !flat(a.words)) return [tr("Say who the hero is, in a line.")];
    if (a.hero === "picture" && !heroPic()) return [tr("Choose the hero's picture.")];
    if (a.hero === "photos" && !(a.photos || (p && p.hero && p.hero.photos))) return [tr("Choose the hero's photos.")];
    return null;
  }
  function heroes() { return F.a.hero === "picture" || F.a.hero === "photos"; }
  function foot() {
    var box = F.win && F.win.querySelector(".vdf-foot");
    if (!box) return;
    var no = lack(), b = F.ask || {}, e = b.estimate && b.estimate[F.a.shape >= 0 ? SHAPES[F.a.shape][1] : "song"], h3 = b.h3 && b.h3.ready, W = window.HeresyWeights;
    var who = heroes() ? "hero" : "words", song = b.estimate && b.estimate.song, T = F.a.anew ? there() : null, share = e && b.per ? e.shots / song.shots : 0;
    var more = share && (T || F.a.again) ? (T ? T.pics : other(SHAPES[F.a.shape][0]).length) * share * b.per[who] : 0;   // the ones drawn again, as many of them as this shape shows
    var time = function (m) { return F.a.shape >= 0 && e ? '<small>' + esc(tr("{0} on one card, once a card is free").replace("{0}", about(e[m][who] + more + (m === "draft" && T ? T.videos * share * (b.per.draft || 0) : 0)))) + "</small>" : F.a.shape < 0 && F.ask && !F.ask.error ? "<small>" + esc(tr("choose the shape")) + "</small>" : "<small>&nbsp;</small>"; };
    var go = function (m, name, tip) { return '<button type="button" class="btn vdf-go' + (m === "still" ? " primary" : "") + '" data-vdfgo="' + m + '"' + (no ? " disabled" : "") + ' data-tip="' + esc(tr(tip)) + '"><b>' + esc(tr(name)) + "</b>" + time(m) + "</button>"; };
    // HERESY 3543: by what the time is known: what this Studio has made here, else the first real reel on a 3090, and how this machine's card stands to it
    var P = b.per || {}, by = F.a.shape < 0 || !e ? "" : P.how === "own" ? tr("The time is reckoned from what this Studio has painted and filmed here.") : P.slower > 1.05 ? tr("The time was measured on an RTX 3090; {0} is slower, so it is counted {1} times longer.").replace("{0}", P.card).replace("{1}", P.slower)
      : P.how === "card" ? tr("The time was measured on an RTX 3090; for {0} there is no measure yet.").replace("{0}", P.card) : tr("The time was measured on an RTX 3090; a slower card takes longer.");
    box.innerHTML = '<p class="vdf-say row-hint' + (no && F.ask ? " is-said" : "") + '">' + (no ? esc(no[0]) + " " + (no[1] || "")
      : esc(tr("Keep this tab open until the scenes are written; after that the Studio goes on by itself.")) + (h3 ? " " + esc(tr("MiniMax H3's licence does not allow showing its films in the EU, the UK, South Korea or the USA.")) : "")) + (by ? ' <span class="vdf-by">' + esc(by) + "</span>" : "") + "</p>" +
      go("still", "Film as moving stills", "Each shot is a picture of the Artist with a slow camera move") +
      (h3 || !F.ask || !W ? go("draft", "Film with MiniMax H3 (draft)", "Each shot's picture is its first frame, and MiniMax H3 moves it: a draft of 8 steps; a shot you like less is filmed again from its 🎬")
        : '<span class="vdf-go vdf-h3"><b>' + esc(tr("Film with MiniMax H3 (draft)")) + "</b><small>" + esc(tr("not downloaded yet")) + "</small>" + W.packButton("h3") + "</span>");
  }
  function press(e) {
    var b = e.target.closest && e.target.closest("button"), a = F.a;
    if (e.target === F.win || (b && b.hasAttribute("data-vdfx"))) return close();
    if (!b || b.disabled) return;
    if (b.dataset.pack) return close();                      // the way to Engine
    if (b.hasAttribute("data-vdfwriter")) { close(); if (window.ruachOpenEngineAt) window.ruachOpenEngineAt("rooms"); return; }
    if (b.dataset.vdfpick) return picture(b);
    if (b.dataset.vdfphotos) return photos();
    if (b.dataset.vdfgo) return begin(b.dataset.vdfgo);
    if (!b.dataset.vdfq) return;
    var q = b.dataset.vdfq, v = b.dataset.vdfv;
    a[q] = q === "shape" ? +v : q === "lyrics" || q === "again" || q === "anew" ? !!v : v;
    draw(); foot();
    if (q === "hero" && v === "words" && $("vdfWords")) $("vdfWords").focus();
    if (q === "hero" && v === "picture" && !heroPic()) picture(F.win.querySelector("[data-vdfpick]"));
    if (q === "hero" && v === "photos" && !a.photos && !(plan() && plan().hero && plan().hero.photos)) photos();
  }
  function picture(anchor) { if (anchor) K.pick(anchor, function (run, file) { if (F.win) { F.a.picked = { run: run, file: file }; F.a.hero = "picture"; draw(); foot(); } }); }
  function photos() { window.HeresyVideo.photos.choose(F.a.photos, function (got) { if (F.win) { F.a.photos = got; F.a.hero = "photos"; draw(); foot(); } }); }

  // ---- the way: the answers into the room's own fields, the plan and the scenes here, then one order to the lab
  function begin(motion) {
    if (lack()) return foot();
    var a = F.a, x = SHAPES[a.shape], w = (F.worlds || []).filter(function (y) { return y.id === a.world; })[0], anew = a.anew && !!there();
    close();
    go({ hero: a.hero, world: a.world, scope: x[1], lyrics: a.lyrics, motion: motion, again: !anew && a.again && other(x[0]).length > 0, anew: anew }, { format: x[0], words: flat(a.words), world: w, picked: a.picked, photos: a.photos });
  }
  function answers(f) { var o = {}; ["hero", "world", "scope", "lyrics", "motion", "again", "anew", "since", "emptied", "pick"].forEach(function (k) { if (f[k] !== undefined) o[k] = f[k]; }); return o; }
  function go(ans, first) {
    var t = S.take, r = F.run = { t: t, on: true, at: "plan" };
    var alive = function () { return F.run === r && r.on && S.take === t; };
    var need = function () { if (!alive()) { var x = new Error(tr("stopped: what is made stays")); x.quiet = S.take !== t; x.mine = !r.on; throw x; } };
    var fold = false;                                        // the scenes emptied and written again are one step of the history
    F.hidden = ""; paint();
    var fresh = !plan();
    return (fresh ? K.make() : K.settled().then(function () { return !S.dirty; })).then(function (ok) {
      need();
      if (!ok || !plan()) throw new Error((($("vdStatus") || {}).textContent) || tr("the plan could not be made"));
      if (!first) return;
      var p = plan(), l = K.collect().look, body = { name: t.name, format: first.format, look: {} };
      if (fresh && first.format === "9:16") body.places = "one";   // slices would be 230 pixels wide
      if (first.world) { LOOKS.forEach(function (k) { body.look[k] = first.world[k]; }); body.world = first.world.id; }
      else if (ans.anew && p.world) { LOOKS.forEach(function (k) { body.look[k] = ""; }); body.world = ""; }   // from the song's own words again: the card's go, his own would stay
      if (ans.hero === "words") body.look.characters = first.words;
      if (ans.hero === "none" && l.characters) body.look.characters = "";
      return K.api("/video/save", body).then(function (q) {
        S.plan = q;
        if (ans.hero === "picture" && first.picked) return K.api("/video/hero", { name: t.name, run: first.picked.run, file: first.picked.file });
        if (ans.hero === "photos" && first.photos) return window.HeresyVideo.photos.lay(t.name, first.photos);
        if ((ans.hero === "none" || ans.hero === "words") && p.hero) return K.api("/video/hero", { name: t.name, off: true });
      }).then(function (q) { if (q && S.take === t) S.plan = q; });
    }).then(function () {
      need();
      return K.api("/video/film", { name: t.name, answers: ans });
    }).then(function (st) {
      need();
      S.plan.film = st.film; F.st = st; r.at = "writing"; K.paint();
      if (st.film.since) ans.since = st.film.since;
      var own = S.plan.reel;                                // the part he chose for his reel before stays his
      return ans.scope === "reel" && !ans.pick ? (own && own.t1 ? { t0: own.t0, t1: own.t1, how: own.how, section: own.section, n: own.n } : part(t, need)) : null;
    }).then(function (pick) {
      need();
      if (pick) ans.pick = pick;
      r.pick = ans.pick; paint();                           // from here the line counts the scenes under the reel
      if (!ans.anew || ans.emptied) return null;
      return writer().then(function (ok) {                   // no scene emptied for a Writer who is not there
        need();
        if (!ok) throw new Error(tr("The Writer's chat server is not ready: Engine → Writer and Artwork"));
        var mine = scope(ans.pick);
        return K.api("/video/save", { name: t.name, scenes: plan().shots.map(function (s, i) { return mine.indexOf(i) >= 0 ? { shot: "", camera: "", motion: "", light: "" } : null; }) });
      }).then(function (q) { need(); S.plan = q; ans.emptied = fold = true; return K.api("/video/film", { name: t.name, answers: ans }); })
        .then(function (st) { need(); S.plan.film = st.film; F.st = st; K.paint(); });
    }).then(function () {
      need();
      return K.write({ only: scope(ans.pick), alive: alive, sameStep: fold });
    }).then(function () {
      need();
      var mine = scope(ans.pick), p = plan();
      if (!mine.every(function (i) { return K.written(p.shots[i].scene); })) throw new Error(($("vdStatus") || {}).textContent || tr("the scenes were not all written"));
      return K.settled();
    }).then(function () {
      need();
      return K.api("/video/film", order(t, ans));
    }).then(function (st) {
      if (!r.on && S.take === t) need();                     // Stop came while the order was on its way: it is taken off below
      F.run = null; F.st = st;
      if (S.take !== t) return;
      S.plan.film = st.film; K.paint(); K.say(tr("the order is given: the Studio goes on by itself, this page may be closed")); poll(t, 1500);
    }).catch(function (e) {
      var here = F.run === r;
      if (here) F.run = null;
      K.api("/video/film-off", { name: t.name }).then(function (st) { if (S.take === t) { F.st = st; if (S.plan && st.film) S.plan.film = st.film; paint(); } }).catch(function () { /* no plan yet: nothing kept */ });
      if (S.take === t && !e.quiet) { K.paint(); K.say(e.mine ? "" : e.message, !e.mine); }   // his own Stop is no error: the line says it
    });
  }
  function part(t, need) {                                  // which part the reel shows: the song's best; where the words' times are guesses, from the playhead
    var at = Math.round((K.now() || 0) * 100) / 100;
    K.say(tr("hearing the song, its chorus and its bars…"));
    return (function ask(n) {
      return K.api("/video/reel?parts=1&name=" + encodeURIComponent(t.name) + (at > 0 ? "&from=" + at : "")).then(function (b) {
        need();
        if (b.__status === 202) { if (n > 200) throw new Error(tr("the timing did not come")); return wait(1000).then(function () { return ask(n + 1); }); }
        var p = (b.parts || [])[0] || b.at;
        if (!p) throw new Error(tr("The words' times are guesses: put the playhead where the reel should start, then press «Go on»"));
        return { t0: p.t0, t1: p.t1, how: p.how, section: p.section, n: p.n };
      });
    })(0);
  }
  function order(t, ans) {
    var p = plan(), fmt = p.format || "16:9", mine = scope(ans.pick), body = { name: t.name, answers: ans, frames: { prompts: {}, heroes: p.hero ? mine.filter(K.heroIn) : [] } };
    mine.forEach(function (i) { body.frames.prompts[i] = K.picture(i); });
    if (ans.motion === "draft") { body.shoot = { prompts: {} }; mine.forEach(function (i) { body.shoot.prompts[i] = K.prompt(i); }); }
    if (ans.scope === "reel") body.reel = { pick: ans.pick, shape: fmt, lyrics: ans.lyrics, look: K.lookSent(t.name), between: K.clipVal("vdClipBetween", "cut"), every: K.clipVal("vdClipEvery", "sections") === "every", upscale: K.clipVal("vdClipUp", "lanczos") };
    else body.clip = Object.assign(K.clipBody(t), { shape: fmt, lyrics: ans.lyrics, words: true, titles: true, draft: false, match: null, reframe: "subject" });
    return body;
  }
  function stop() {
    var t = S.take;
    if (F.run) { F.run.on = false; K.say(tr("stopping…")); }
    K.api("/video/film-off", { name: t.name }).then(function (st) {
      if (S.take !== t) return;
      F.st = st; if (S.plan && st.film) S.plan.film = st.film;
      paint(); if (st.now) poll(t, 1500);
    }).catch(function (e) { K.say(e.message, true); });
  }

  // ---- the line under the bar
  function poll(t, ms) { clearTimeout(F.timer); F.timer = setTimeout(function () { load(t); }, ms); }
  function load(t) {
    clearTimeout(F.timer);
    if (F.of !== t) { F.of = t; F.st = null; F.hidden = ""; if (F.run && F.run.t !== t) F.run.on = false; paint(); }
    if (!t || t.session) return;
    K.api("/video/film?name=" + encodeURIComponent(t.name)).then(function (st) {
      if (S.take !== t || (F.run && F.run.t === t)) return;   // a run still ending on the take he left holds up no other's line
      var was = F.st, sum = function (x) { return JSON.stringify(((x && x.stages) || []).map(function (y) { return y.at; })); };
      F.st = st; paint();
      if (st.film && st.film.state === "sent") {
        poll(t, 4000);
        if (was && sum(was) !== sum(st)) { K.jobs(); if (!S.dirty) K.api("/video/plan?name=" + encodeURIComponent(t.name)).then(function (p) { if (S.take === t && !S.dirty && !S.busy) { S.plan = p; K.paint(); } }).catch(function () { /* the next look */ }); }
        return;
      }
      if (!was || !was.film || was.film.state !== "sent" || !st.film) return;
      if (S.plan) S.plan.film = st.film;
      K.jobs();
      if (st.film.state !== "done") return K.say(tr("stopped: what is made stays"));
      K.say(tr("the film is ready"));
      if (st.film.scope === "reel") window.HeresyVideo.reel.load(t);
      else {                                                  // the clip it made: whole, never the room's draft of before
        if (S.clipDraft) { S.clipDraft = false; if ($("vdClipDraft")) $("vdClipDraft").setAttribute("aria-pressed", "false"); }
        K.clipLoad();
      }
      K.show(st.film.scope === "reel" ? "reel" : "clip"); K.one("src"); K.side(); K.films();
      K.api("/video/plan?name=" + encodeURIComponent(t.name)).then(function (p) { if (S.take === t && !S.dirty) { S.plan = p; K.paint(); } }).catch(function () { /* painted at the next look */ });
    }).catch(function (e) { if (S.take === t && F.st && F.st.film && F.st.film.state === "sent" && e.status !== 404) poll(t, 10000); });   // away for a moment: asked again; a lab before it (404): no line
  }
  // HERESY 3543: what is waited for, when it is no card: the lab's own words, known to the catalogs; and how much of a card is needed
  var WAITS = { "two other drawings of the Artist go first": 1, "the pictures asked for in the room are drawn first": 1 };
  function need(w) {
    var m = /needs (?:about )?(\d+) (GB|MB)/.exec(w), n = m ? (m[2] === "GB" ? +m[1] : Math.ceil(m[1] / 1024)) : 0;
    return n ? " \u00b7 " + tr("{0} GB of one card are needed").replace("{0}", n) : "";
  }
  var STAGE = { plan: "Plan", scenes: "Scenes", pictures: "Pictures", motion: "Motion", clip: "Clip", reel: "Reel" };
  var SAID = { "MiniMax H3 is not here any more: the shots left stay moving stills": 1 };
  function said(w) {
    var m = String(w).match(/^(\d+) shot\(s\) without a picture stay stills$/);
    return m ? tr("shots without a picture: {0}, the clip shows the cover there").replace("{0}", m[1]) : SAID[w] ? tr(w) : w;
  }
  function filming() { return !!(F.run && F.run.t === S.take) || !!(F.of === S.take && F.st && F.st.film && F.st.film.state === "sent"); }   // for the empty viewer's words
  function paint() {
    var line = $("vdFilmLine"), b = $("vdFilm"), p = plan(), st = F.st || {}, f = st.film, run = F.run && F.run.t === S.take ? F.run : null;
    if (b) { b.hidden = !S.take || !!S.take.session; b.disabled = S.busy || !!run || !!(f && f.state === "sent"); }
    if ($("vdFormat")) { $("vdFormat").value = (p && p.format) || "16:9"; if (window.HeresyChoices && window.HeresyChoices.refresh) window.HeresyChoices.refresh($("vdFormat")); }
    if (F.seen !== filming()) { F.seen = filming(); K.srcPaint(); }
    if (!line) return;
    var fails = (st.failed || []).filter(function (x) { return x.i >= 0; }), why = (st.failed || []).filter(function (x) { return x.i < 0; }).pop(), notes = (st.said || []).filter(function (w) { return !(fails.length && /without a picture/.test(w) && parseInt(w, 10) === fails.length); }).map(said);   // the same shots said once
    var over = !run && f && f.state === "done", shown = run || (f && !(over && !fails.length && !notes.length) && F.hidden !== String(f.at));
    line.hidden = !shown;
    if (!shown) { line.innerHTML = ""; line.dataset.sig = ""; return; }
    var now = run ? (run.at === "plan" ? "plan" : "scenes") : st.now === "writing" ? "" : st.now, list = [{ k: "plan", at: p ? 1 : 0, of: 1, bare: true }].concat(st.stages || []);
    if (run && run.at === "writing" && p && list[1]) { var pk = run.pick || (S.plan.film || {}).pick, mine = scope(pk); list[1] = (S.plan.film || {}).scope === "reel" && !pk ? { k: "scenes", at: 0, of: 1, bare: true }   // which part is not known yet: no number of the whole song
      : { k: "scenes", at: mine.filter(function (i) { return K.written(p.shots[i].scene); }).length, of: mine.length }; }
    var bits = list.map(function (x) {
      var full = x.k === "clip" || x.k === "reel" ? x.progress >= 1 : x.at >= x.of, on = now === x.k, name = tr(STAGE[x.k]);
      var say = full ? name + " ✓" : on && x.progress !== undefined ? name + " " + Math.round(x.progress * 100) + " %" : x.at && !x.bare || (on && !x.bare) ? name + " " + tr("{0} of {1}").replace("{0}", x.at || 0).replace("{1}", x.of) : name;
      return '<span class="vdf-st' + (on ? " is-now" : "") + (full ? " is-full" : "") + '">' + esc(say) + "</span>";
    });
    var going = run || (f && f.state === "sent"), tail = [];
    if (st.after && going) tail.push('<span>' + esc(tr("after «{0}»")).replace("{0}", '<span translate="no">' + esc(st.after) + "</span>") + "</span>");
    else if (st.waiting && going) tail.push('<span data-tip="' + esc(tr("It starts by itself once a card has room") + need(st.waiting)) + '">' + esc(WAITS[st.waiting] ? tr(st.waiting) : tr("waits for a free card")) + "</span>");
    if (going && !run && st.left_s) tail.push("<span>" + esc(tr("time left: {0}").replace("{0}", about(st.left_s))) + "</span>");
    if (fails.length) tail.push('<button type="button" class="btn ghost small" data-vdfshot="' + fails[0].i + '" data-tip="' + esc((fails[0].i + 1) + ": " + tr(fails[0].error)) + '">' + esc(tr("shots failed: {0}").replace("{0}", fails.length)) + "</button>");
    if (!going && why && !over) tail.push('<span class="is-bad">' + esc(tr(why.error)) + "</span>");
    notes.forEach(function (w) { tail.push("<span>" + esc(w) + "</span>"); });
    if (!going && !over) tail.push("<span>" + esc(tr(f.state === "writing" ? "the page was closed before the scenes were written" : "stopped: what is made stays")) + "</span>");
    var html = '<b class="vdf-name">' + esc(tr("Film it for me")) + "</b>" + bits.join('<i aria-hidden="true">·</i>') + '<span class="vdf-tail">' + tail.join("") + "</span>" +
      (going ? '<button type="button" class="btn ghost small" data-vdfstop' + (st.stopping || (run && !run.on) ? " disabled" : "") + ' data-tip="' + esc(tr("Stops as the stage's own Stop does: a shot on the card is finished, and all that is made stays")) + '">' + esc(tr("Stop")) + "</button>"
        : (over ? "" : '<button type="button" class="btn small primary" data-vdfon data-tip="' + esc(tr("Goes on with the same answers and makes only what is missing")) + '">' + esc(tr("Go on")) + "</button>") +
          '<button type="button" class="btn ghost small" data-vdfhide aria-label="' + esc(tr("Close")) + '" data-tip="' + esc(tr("Close")) + '">×</button>');
    if (line.dataset.sig === html) return;                  // the button in hand stays under it
    line.dataset.sig = html; line.innerHTML = html;
  }
  function wire() {
    $("vdFilm").addEventListener("click", open);
    $("vdEmptyFilm").addEventListener("click", open);
    $("vdFormat").addEventListener("change", function () { shape(this.value); });
    $("vdFilmLine").addEventListener("click", function (e) {
      var b = e.target.closest("button");
      if (!b) return;
      if (b.hasAttribute("data-vdfstop")) return stop();
      if (b.hasAttribute("data-vdfhide")) { F.hidden = String(((F.st || {}).film || {}).at); return paint(); }
      if (b.dataset.vdfshot) { K.pane("shots"); K.shot(+b.dataset.vdfshot); return; }
      if (b.hasAttribute("data-vdfon")) {
        var f = F.st.film;
        if (S.busy) return;
        b.disabled = true;
        // the Writer asked for first, unless every scene is there: nothing starts that would stop at once
        var left = plan() && scope(f.pick).some(function (i) { return !K.written(plan().shots[i].scene); });
        (left || (f.scope === "reel" && !f.pick) ? writer() : Promise.resolve(true)).then(function (ok) {
          if (!ok) { b.disabled = false; return K.say(tr("The Writer's chat server is not ready: Engine → Writer and Artwork"), true); }
          go(answers(f), null);
        });
      }
    });
  }
  K.plus({ wire: wire, load: load, paint: paint });
  window.HeresyVideo.film = { open: open, close: close, filming: filming, about: about, state: function () { return F.st; }, order: function (a) { return order(S.take, a); } };   // for the checks
})();
