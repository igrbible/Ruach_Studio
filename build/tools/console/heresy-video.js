// HERESY 1824 (Viktor 28.10.2026: «Я помню Видеографа на примере Maestro репо + воркфлоу китайца… можно закодить и LLM интеракцию в создании видео
// роликов + hyperframes»; «Пишем своим кодом то, что берём из Maestro»; «Именно MiniMax H3… Уведомление о лицензии и ограничениях по странам - в
// предупреждение в видеографе, и не более»): the Videographer, its first room. A take's song cut into shots at its sung lines (lab/videographer.py,
// from its Whisper timing), the look of the whole clip and each shot's scene written by the Writer (the chat server the Studio writes with), a dozen
// shots a question; everything editable, kept in user/videos/, and a storyboard to take away. The moving pictures come with MiniMax H3.
(function () {
  "use strict";
  function $(id) { return document.getElementById(id); }
  function tr(s) { return window.RuachI18n ? window.RuachI18n.t(s) : s; }
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  function clock(t) { t = Math.max(0, t || 0); var m = Math.floor(t / 60), s = t - m * 60; return m + ":" + (s < 10 ? "0" : "") + s.toFixed(1); }
  var SCENE = ["shot", "camera", "motion", "light"], LOOK = ["characters", "setting", "palette", "notes"], BATCH = 12;
  var state = { take: null, plan: null, busy: false, dirty: false };
  function api(path, body) {
    var opt = body === undefined ? {} : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) };
    return fetch("/lab" + path, opt).then(function (r) {
      return r.json().catch(function () { var x = new Error(tr("The lab does not answer: {0}").replace("{0}", "HTTP " + r.status)); x.status = r.status; throw x; })   // HERESY 2265: a door's 502 page is no JSON
        .then(function (b) { if (!r.ok && r.status !== 202) { var e = new Error(b.error || r.status); e.status = r.status; e.busy = b.busy; e.why = b.why; throw e; } b.__status = r.status; return b; });   // 2346: its status kept, a 404 is «not here»; HERESY 3020: the lab's offer when the cards are busy
    });
  }
  // HERESY 2590 (UIX audit №82: no take, or a take without a plan, left a black field at 1920 and 2560 without a word): said in the room's middle
  // with its one next step, a take found or the plan made; its words English here, the page's walker gives them the language
  function emptyPaint(t, has) {
    var box = $("vdEmpty");
    if (!box) return;
    box.hidden = has;
    if (has) return;
    var go = $("vdEmptyGo"), make = !!t && !t.session;
    if ($("vdEmptyFilm")) { $("vdEmptyFilm").hidden = !make; $("vdEmptyFilm").disabled = $("vdMake").disabled; }   // HERESY 3514
    Array.prototype.forEach.call(box.querySelectorAll(".row-hint"), function (h) { h.hidden = !make; });   // what tells the two ways apart
    $("vdEmptySay").textContent = !t ? "Choose a take first" : "No plan yet";
    go.textContent = make ? "Make the plan" : "Find a take";
    go.dataset.how = make ? "make" : "find";
    go.hidden = !!t && !!t.session;
    go.disabled = make && $("vdMake").disabled;
  }
  // HERESY 3513: the small door for the room's newer parts, each a file of its own (heresy-video-reel.js, heresy-video-worlds.js): what they need of the
  // room (kit, at the foot), and a place in its life: {wire, load(take), paint}
  var PLUS = [];
  function plus(k, a) { PLUS.forEach(function (m) { if (m[k]) m[k](a); }); }
  function vdIco(n, glyph) { return window.HeresyIcons && window.HeresyIcons.ui ? window.HeresyIcons.ui(n) || glyph : glyph; }   // HERESY 2588
  function say(t, bad) { var el = $("vdStatus"); if (el) { el.textContent = t || ""; el.classList.toggle("bad", !!bad); } }

  // HERESY 2963 (the plan's G27; question 11 of 22.11.2026 by consent: «A, −12 дБ, до первой строки, свой стиль, ссылкой»): the Narrator's voice over
  // the clip. A take of the Narrator's world named by link (it stays home: the clip only names it), from the song's start (before its first sung line)
  // unless moved, the song −12 dB under it (down in 0.3 s, back in 0.8 s); the clip cut next mixes it and writes its words in their own style (lab)
  function narratorTakes() {
    var Cn = window.HeresyCollection, all = window.ruachTakes ? window.ruachTakes() : [];
    return all.filter(function (t) { var r = Cn && Cn.row ? Cn.row(t.name) : null; return !!r && r.realm === "reader"; });
  }
  function voicePaint() {
    tlkPaint();                                           // HERESY 3475: the look of the words is the plan's too
    var box = $("vdVoice"), p = state.plan;
    if (!box) return;
    var v = p && p.exists && p.voice && p.voice.take ? p.voice : null, took = v ? narratorTakes().filter(function (t) { return t.name === v.take; })[0] : null;
    box.hidden = !(p && p.exists) || !window.HeresyReader;   // the Narrator not in this Studio: no voice to lay
    if (box.hidden) return;
    var sig = JSON.stringify([v, took && took.title]);
    if (box.dataset.sig === sig) return;                 // the fields in hand stay as typed while the room repaints
    box.dataset.sig = sig;
    box.innerHTML = '<span class="label">' + esc(tr("The Narrator's voice")) + "</span>" + (v
      ? '<span class="vd-voice-take" translate="no" data-tip="' + esc(v.take) + '">🎙 ' + esc(took ? took.title : v.take) + "</span>" +
        '<label class="vd-voice-k"><span>' + esc(tr("Starts at")) + '</span><input type="number" id="vdVoiceAt" min="0" step="0.1" value="' + esc(v.at || 0) + '" /><span translate="no">s</span></label>' +
        '<label class="vd-voice-k" data-tip="' + esc(tr("How far the song goes down under the voice: down in 0.3 s before it, back in 0.8 s after it")) + '"><span>' + esc(tr("The song under it")) +
          '</span><input type="number" id="vdVoiceDuck" min="-30" max="0" step="1" value="' + esc(v.duck != null ? v.duck : -12) + '" /><span translate="no">dB</span></label>' +
        '<button type="button" class="btn ghost small" data-vdvoice="pick">' + esc(tr("Change…")) + '</button><button type="button" class="btn ghost small" data-vdvoice="off">' + esc(tr("Remove")) + "</button>" +
        (took ? "" : '<span class="row-hint is-bad">' + esc(tr("This take is not in the library now: the clip cannot be cut with it")) + "</span>")
      : '<span class="row-hint">' + esc(tr("none")) + '</span><button type="button" class="btn ghost small" data-vdvoice="pick" data-tip="' +
        esc(tr("A take of the Narrator over the clip, by link (it stays in the Narrator's world): from the song's start, before its first sung line, unless moved; the song goes down under it and back after it; its words as titles of their own, in italics below the sung lines")) +
        '">' + esc(tr("Add the Narrator's voice…")) + "</button>");
  }
  function voiceSend(body) {
    var t = state.take;
    if (!t) return Promise.resolve();
    return api("/video/voice", Object.assign({ name: t.name }, body)).then(function (b) {
      if (state.plan) { if (b.voice) state.plan.voice = b.voice; else delete state.plan.voice; }
      voicePaint();
      say(b.voice ? tr("The clip's voice is laid on: the next clip cut mixes it") : tr("The clip's voice is taken off"));
    }).catch(function (e) { say(e.message, true); });
  }
  function voicePick() {
    var list = narratorTakes(), v = (state.plan && state.plan.voice) || {};
    if (!list.length) { say(tr("No take of the Narrator in the library yet: read one in the Narrator first"), true); return; }
    window.HeresyDialog.choose(tr("The Narrator's voice over the clip") + "\n\n" + tr("A take of the Narrator's world, by link: it stays home, the clip only names it."),
      list.map(function (t) { return { label: t.title, value: t.name, em: "🎙", on: t.name === v.take }; }), { cancel: "Cancel", filter: "Filter the takes" }).then(function (name) {
      if (!name || name === v.take) return;
      voiceSend({ take: name, at: v.take ? v.at : 0, duck: v.take && v.duck != null ? v.duck : -12 });
    });
  }
  function voiceKnob() {
    var v = (state.plan && state.plan.voice) || null, at = parseFloat($("vdVoiceAt") && $("vdVoiceAt").value), duck = parseFloat($("vdVoiceDuck") && $("vdVoiceDuck").value);
    if (!v || !v.take) return;
    voiceSend({ take: v.take, at: isFinite(at) ? Math.max(0, at) : v.at, duck: isFinite(duck) ? Math.max(-30, Math.min(0, duck)) : v.duck });
  }
  window.ruachVoiceTakes = narratorTakes;   // for the checks

  function paint() {
    var p = state.plan, t = state.take;
    $("vdTake").textContent = t ? (t.title || t.name) : "";   // HERESY 1940; 2590: no take is said in the room's middle (#vdEmpty), not with a 🔍 here
    $("vdMake").disabled = !t || !!t.session || state.busy;
    writePaint();                                         // HERESY 3574: while the Writer writes, the button is his Stop
    $("vdSave").disabled = !p || !p.exists || state.busy || !state.dirty;
    $("vdExport").disabled = !p || !p.exists;
    if ($("vdCutsOn")) {                                  // HERESY 1947: on the beats, or back as sung; 2262: how strictly, as the lab cut them
      var co = $("vdCutsOn");
      co.disabled = !p || !p.exists || state.busy || state.beating;
      if (!state.beating) co.value = cutsLevel(p);        // while the lab works, his pick stays in sight
      co.classList.toggle("is-on", co.value !== "off");
    }
    if ($("vdEditZip")) $("vdEditZip").disabled = !p || !p.exists || state.editing;   // HERESY 1946
    if ($("vdAnimatic")) $("vdAnimatic").disabled = !p || !p.exists || state.busy || state.anim === "running";   // HERESY 1837
    if ($("vdClip")) $("vdClip").disabled = !p || !p.exists || state.busy || state.clip === "running";   // HERESY 1838
    if ($("vdShootAll")) $("vdShootAll").disabled = !p || !p.exists || state.busy;   // HERESY 1868
    if ($("vdDrawAll")) $("vdDrawAll").disabled = !p || !p.exists || (state.busy && !(state.frames && state.frames.state === "running"));   // HERESY 1913
    if ($("vdUpAll")) $("vdUpAll").disabled = !p || !p.exists || state.busy || !p.shots.some(function (s) { return s.video && !s.video_up; });   // HERESY 1876b
    var mk = p && p.exists ? "Cut it again" : "Make the plan";   // HERESY 2589 (UIX audit №79): an icon, its name in its label and its tip (the walker translates them)
    $("vdMake").setAttribute("aria-label", mk); $("vdMake").dataset.tip = mk;
    var has = !!(p && p.exists);
    $("vdBody").hidden = !has;
    emptyPaint(t, has);                                   // HERESY 2590
    if ($("vdFilmStop")) $("vdFilmStop").hidden = !(state.clip === "running" || state.reel === "running");   // HERESY 3513
    srcPaint();                                           // HERESY 3514: the empty viewer says what goes on now
    plus("paint");
    if (!has) { $("vdStrip").innerHTML = ""; $("vdShots").innerHTML = ""; if ($("vdEdit")) $("vdEdit").hidden = true; return; }   // HERESY 1864
    LOOK.forEach(function (k) { var el = $("vdLook-" + k); if (el && document.activeElement !== el) el.value = (p.look || {})[k] || ""; });
    shapeFit(p);                                          // HERESY 3514
    if ($("vdPlaces") && !state.dirty) $("vdPlaces").value = p.places === "one" ? "one" : "slices";   // HERESY 2356: slices unless one place was chosen
    if ($("vdSplitLong")) $("vdSplitLong").disabled = state.busy || !p.shots.some(function (s) { return s.t1 - s.t0 > LONG_S; });   // HERESY 2356
    if ($("vdBrief") && document.activeElement !== $("vdBrief")) $("vdBrief").value = p.brief || "";   // HERESY 1913
    if ($("vdClipTitle") && document.activeElement !== $("vdClipTitle")) { $("vdClipTitle").value = p.clip_title || ""; $("vdClipTitle").placeholder = p.title || ""; }   // HERESY 1948
    if ($("vdCredits") && document.activeElement !== $("vdCredits")) $("vdCredits").value = p.credits || "";
    ["author", "verse"].forEach(function (k) { var el = $(k === "author" ? "vdAuthor" : "vdVerse"); if (el && document.activeElement !== el) el.value = p[k] || ""; });   // HERESY 2246
    heroPaint(); framesPaint(); voicePaint();   // HERESY 2963
    var total = p.seconds || (p.shots.length ? p.shots[p.shots.length - 1].t1 : 1);
    $("vdStrip").innerHTML = p.shots.map(function (s, i) {
      var written = SCENE.some(function (k) { return (s.scene || {})[k]; });
      return '<button type="button" class="vd-block' + (s.sung ? " is-sung" : "") + (written ? " is-written" : "") + (s.frame ? " is-pictured" : "") + '" data-vdgo="' + i + '" style="flex:' + ((s.t1 - s.t0) / total).toFixed(4) +
        '" data-tip="' + esc((i + 1) + " · " + clock(s.t0) + "–" + clock(s.t1) + " · " + (s.section || "") + (s.words ? " · " + s.words : "") + " · " + tr("a double click plays from here")) + '"></button>';
    }).join("") + '<i class="vd-now" id="vdNow" hidden></i>';   // HERESY 1830: where the player stands
    $("vdShots").innerHTML = p.shots.map(function (s, i) {
      var sc = s.scene || {};
      return '<article class="vd-shot" id="vdShot' + i + '"><header><b class="mono">' + (i + 1) + "</b><span class=\"mono\">" + clock(s.t0) + "–" + clock(s.t1) + " · " + (s.t1 - s.t0).toFixed(1) + " s</span>" +
        '<span class="tag">' + esc(s.section || "") + "</span>" + (s.words ? '<span class="vd-words" translate="no">' + esc(s.words) + "</span>" : '<span class="vd-words is-bare">' + esc(tr("no words: the music alone")) + "</span>") +
        moveSelect(s, i) + intoSelect(s, i) +             // HERESY 1844; 2243: the pass into it
        '<span class="vd-acts">' + heroToggle(i) + '<button type="button" class="btn ghost small icon-only" data-vdplay="' + i + '" data-tip="' + esc(tr("Play from this shot")) + '" aria-label="' + esc(tr("Play from this shot")) + '">' + vdIco("play", "▶") + "</button>" +
        (window.HeresyArtist && window.HeresyArtist.form ? '<button type="button" class="btn ghost small icon-only" data-vdart="' + i + '" data-tip="' + esc(tr("Draw this shot's picture in the Artist: its prompt into the form, wide")) + '" aria-label="' + esc(tr("Draw this shot's picture in the Artist: its prompt into the form, wide")) + '">' + vdIco("palette", "🎨") + "</button>" : "") +   // HERESY 1839
        '<button type="button" class="btn ghost small icon-only vd-shoot' + (s.video ? " has-video" : "") + '" data-vdshoot="' + i + '" data-tip="' + esc(tr("Shoot this shot with MiniMax H3: a draft (8 steps) or the final (28 steps); its picture, when it has one, is its first frame")) + '" aria-label="' + esc(tr("Shoot this shot with MiniMax H3: a draft (8 steps) or the final (28 steps); its picture, when it has one, is its first frame")) + '">' + vdIco("clapperboard", "\ud83c\udfac") + '</button><span class="vd-h3" translate="no" data-vdh3="' + i + '"></span>' +   // HERESY 1868; 2588: icons; 2591: the chips speak through tr(), their raw words in the tip
        '<span class="vd-h3 vd-sr" translate="no" data-vdsr="' + i + '"></span>' + (s.video_up ? '<span class="vd-up" data-tip="' + esc(tr("Upscaled by SeedVR2 to {0}p").replace("{0}", (s.video_up_from && s.video_up_from.res) || "")) + '">' +
        esc(String((s.video_up_from && s.video_up_from.res) || "") + "p") + "</span>" : "") +   // HERESY 1876b
        '<button type="button" class="btn ghost small icon-only" data-vdcopy="' + i + '" data-tip="' + esc(tr("Copy this shot's prompt for a video model")) + '" aria-label="' + esc(tr("Copy this shot's prompt for a video model")) + '">' + vdIco("copy", "⧉") + "</button></span>" + (window.HeresyVideo && window.HeresyVideo.lips ? window.HeresyVideo.lips.chip(s, i) : "") + "</header>" +
        '<div class="vd-row">' + picSlot(s, i) + vidSlot(s) + '<div class="vd-scene">' + SCENE.map(function (k) {
          return '<label class="field"><span class="label">' + esc(tr(LABEL[k])) + '</span><textarea rows="2" data-vdi="' + i + '" data-vdk="' + k + '" translate="no">' + esc(sc[k] || "") + "</textarea></label>";
        }).join("") + "</div></div></article>";
    }).join("");
    Array.prototype.forEach.call($("vdShots").querySelectorAll("video.vd-shotvid"), function (v) { vpAttach(v, true); });   // HERESY 2890
    shotCur(state.cur || 0);                              // HERESY 1940: one shot in sight
    nowAt = -2; follow();
    vpRefresh();                                          // HERESY 1860: the shots as the films' chapters
    sideSoon();                                           // HERESY 1861: the mini library after what changed
    tlPaint();                                            // HERESY 1864: the edit page
    h3Paint();                                            // HERESY 1868: the shots on their way
    srPaint();                                            // HERESY 1876b: and their upscales
  }
  // HERESY 1940: the shots as tabs: one card in sight, the strip its tabs, ‹ › and Alt+← → beside it; the sections below the canvas, one in sight
  function shotCur(i) {
    var p = state.plan, n = p && p.shots ? p.shots.length : 0;
    if (!n) return;
    i = Math.max(0, Math.min(n - 1, i | 0)); state.cur = i;
    Array.prototype.forEach.call(document.querySelectorAll("#vdShots .vd-shot.is-cur, #vdStrip .is-cur"), function (el) { el.classList.remove("is-cur"); });
    var card = $("vdShot" + i), b = document.querySelector('#vdStrip [data-vdgo="' + i + '"]');
    if (card) card.classList.add("is-cur");
    if (b) b.classList.add("is-cur");
    if ($("vdShotAt")) $("vdShotAt").textContent = (i + 1) + " / " + n;
    if ($("vdPrev")) $("vdPrev").disabled = i <= 0;
    if ($("vdNext")) $("vdNext").disabled = i >= n - 1;
  }
  // HERESY 1961: the edit page an inner room too, the first: one room in sight, as tall as the column; the timeline laid out again when it comes into sight
  var PANES = ["edit", "shots", "look", "films"];
  function paneShow(k) {
    if (PANES.indexOf(k) < 0) k = "edit";
    var was = state.pane;
    state.pane = k; sideKeep("yue2.vdPane", k === "edit" ? "" : k);
    if ($("vdBody")) $("vdBody").dataset.pane = k;        // HERESY 2392: the viewers above as large as this room under them lets
    Array.prototype.forEach.call(document.querySelectorAll("#vdTabs [data-vdtab]"), function (b) { b.setAttribute("aria-selected", b.dataset.vdtab === k ? "true" : "false"); });
    Array.prototype.forEach.call(document.querySelectorAll("#vdBody [data-vdpane]"), function (s) { s.classList.toggle("is-on", s.dataset.vdpane === k); });
    if (k === "edit" && was !== "edit" && state.plan && state.plan.exists) requestAnimationFrame(function () { if (TL.fit) TL.pps = 0; tlPaint(); });
    if (was !== k) requestAnimationFrame(function () { vpRefresh(); tlHead(); });   // HERESY 2392: the viewers resized with the room under them
  }
  var LABEL = { shot: "What is seen", camera: "Camera", motion: "Motion", light: "Light and colour" };
  // HERESY 1844: how the shot moves in the clip: «Auto» (the lab's word for it, from its scene's camera) or a choice kept with the plan
  var MOVES = [["", "Auto"], ["in", "Push in"], ["out", "Pull back"], ["right", "Pan right"], ["left", "Pan left"], ["still", "Still"]];
  var MOVE_NAME = { "in": "Push in", out: "Pull back", right: "Pan right", left: "Pan left", still: "Still" };
  function moveSelect(s, i) {
    var say = tr("The camera's move in the clip");
    return '<select class="vd-move" data-vdmove="' + i + '" aria-label="' + esc(say) + '" data-tip="' + esc(say) + '">' + MOVES.map(function (m) {
      return '<option value="' + m[0] + '"' + ((s.move || "") === m[0] ? " selected" : "") + ">" + esc(m[0] ? tr(m[1]) : tr("Auto: {0}").replace("{0}", tr(MOVE_NAME[s.auto] || "Push in"))) + "</option>";
    }).join("") + "</select>";
  }

  // HERESY 2243: the pass into a shot (none for the first): the clip's own (as «Between sections» and «Where the passes fall» say) or its own
  var INTOS = [["cut", "a cut"], ["black", "through black"], ["flash", "a flash"], ["dissolve", "a dissolve"], ["white", "through white"], ["push", "a push"], ["zoom", "a zoom"]];
  function intoSelect(s, i) {
    if (!i) return "";
    var say = tr("The pass into this shot");
    return '<select class="vd-into" data-vdinto="' + i + '" aria-label="' + esc(say) + '" data-tip="' + esc(say) + '"><option value="">' + esc(tr("Pass: the clip's")) + "</option>" +
      INTOS.map(function (m) { return '<option value="' + m[0] + '"' + (s.into === m[0] ? " selected" : "") + ">" + esc(tr(m[1])) + "</option>"; }).join("") + "</select>";
  }

  function load() {
    var t = state.take;
    state.plan = null; state.dirty = false; state.cur = 0;   // HERESY 1940: a new take from its first shot
    state.busy = false; state.h3 = null; state.sr = null; state.frames = null;   // HERESY 3463: the last take's wait and its jobs not carried over
    clearTimeout(state.h3timer); clearTimeout(state.srtimer); clearTimeout(state.frtimer);
    state.clipOthers = [];                            // HERESY 3514
    state.readErr = "";                               // HERESY 2346: what of this take could not be read, kept over the shots' count
    TRK.rowsOf = "";                                  // HERESY 2432: its timing asked again (a take opened before Whisper timed it kept K1 empty after)
    lookPaint();                                      // HERESY 2010: the take's own look on its button
    if (!t || t.session) { plus("load", null); paint(); return; }
    animLoad();                                       // HERESY 1837: its animatic, if it has one
    plus("load", t);                                  // HERESY 3513
    clipLoad();                                       // HERESY 1838: its clip
    api("/video/plan?name=" + encodeURIComponent(t.name)).then(function (p) { if (state.take === t) { state.plan = p; state.can = p.can || state.can || {}; paint(); h3Load(); srLoad(); framesLoad(); say(state.readErr || (p.exists ? tr("{0} shots").replace("{0}", p.shots.length) : ""), !!state.readErr); } })
      .catch(function (e) { say(e.message, true); });
  }
  function make() {                                       // HERESY 3514: a promise: true once the plan stands («Film it for me» goes on from there)
    var t = state.take;
    if (!t) return Promise.resolve(false);
    state.busy = true; paint(); say(tr("hearing the take: its lines in time…"));
    return new Promise(function (done) {
      (function ask(n) {
        api("/video/plan", { name: t.name, by: n ? "look" : "press" }).then(function (p) {
          if (state.take !== t) { state.busy = false; paint(); return done(false); }   // HERESY 3463 (the audit of 17.12.2026): another take opened meanwhile: the room not held
          if (p.__status === 202) { if (n > 240) throw new Error(tr("the timing did not come")); return setTimeout(function () { ask(n + 1); }, 2500); }
          state.busy = false; state.plan = p; state.dirty = false; paint(); say(tr("{0} shots").replace("{0}", p.shots.length)); done(true);
        }).catch(function (e) { state.busy = false; paint(); say(e.message, true); done(false); });
      })(0);
    });
  }
  function collect() {
    var p = state.plan, look = {}, scenes = p.shots.map(function (s) { return Object.assign({}, s.scene || {}); });
    LOOK.forEach(function (k) { look[k] = $("vdLook-" + k).value; });
    Array.prototype.forEach.call(document.querySelectorAll("#vdShots textarea[data-vdi]"), function (el) { scenes[+el.dataset.vdi][el.dataset.vdk] = el.value; });
    var moves = p.shots.map(function (s, i) { var el = document.querySelector('#vdShots [data-vdmove="' + i + '"]'); return el ? el.value : (s.move || ""); });   // HERESY 1844
    var brief = $("vdBrief") ? $("vdBrief").value : (p.brief || "");   // HERESY 1913: the clip's idea; whether the hero is in each shot (null: the page's own choice)
    var heroes = p.shots.map(function (s) { return typeof s.hero === "boolean" ? s.hero : null; });
    var clipTitle = $("vdClipTitle") ? $("vdClipTitle").value : (p.clip_title || ""), credits = $("vdCredits") ? $("vdCredits").value : (p.credits || "");   // HERESY 1948
    var intos = p.shots.map(function (s, i) { var el = document.querySelector('#vdShots [data-vdinto="' + i + '"]'); return el ? el.value : (s.into || ""); });   // HERESY 2243
    var author = $("vdAuthor") ? $("vdAuthor").value : (p.author || ""), verse = $("vdVerse") ? $("vdVerse").value : (p.verse || "");   // HERESY 2246
    var hw = $("vdHeroWords") ? $("vdHeroWords").value : ((p.hero && p.hero.words) || "");   // HERESY 2356: the hero's words, his skin, the places
    var hh = state.heroHuman !== undefined ? state.heroHuman : (p.hero && typeof p.hero.human === "boolean" ? p.hero.human : null);
    return { look: look, scenes: scenes, moves: moves, brief: brief, heroes: heroes, clip_title: clipTitle, credits: credits, intos: intos, author: author, verse: verse,
             places: placesOf(p), hero_words: String(hw || "").replace(/\s+/g, " ").trim(), hero_human: hh };
  }
  function save() {
    var p = state.plan;
    if (!p || !p.exists) return Promise.resolve();
    var c = collect();
    var body = { name: p.name, look: c.look, scenes: c.scenes, moves: c.moves, brief: c.brief, heroes: c.heroes, clip_title: c.clip_title, credits: c.credits, intos: c.intos, author: c.author, verse: c.verse, places: c.places };
    if (state.fontDirty) { body.font_titles = p.font_titles || ""; body.font_lyrics = p.font_lyrics || ""; state.fontDirty = false; }   // HERESY 2394: sent when chosen (a lab before it keeps the rest)
    if (p.hero) { body.hero_words = c.hero_words; body.hero_human = c.hero_human; }   // HERESY 2356 (2361's hero_last removed by 2995)
    return api("/video/save", body).then(function (q) { state.plan = q; state.dirty = false; state.heroHuman = undefined; paint(); say(tr("kept")); })
      .catch(function (e) { say(e.message, true); });
  }

  // the Writer, a dozen shots a question: the look first (when it is empty), then the scenes, each answer kept as it comes
  // HERESY 2356 (Viktor 10.11.2026 on «Буратино»: «Писатель очень классно сделал весь сюжет. Очень классно идёт вот, по два, по три разных как бы слайса
  // на картинке… красиво»): the places a look choice, «slices» his taste and the default (the Writer free to lay several places, as before 2325),
  // «one» 2325's (one place in the look, one scene a shot)
  var SYSTEM_HEAD = [
    "You direct a music video. You are given a song (title, style) and its shots: each with its time, its section and the words sung in it.",
    "When a brief is given, it is the maker's idea of the clip: the look and every scene serve it.",
    "When a hero is given, the words are his as his own picture was drawn from them: write him with exactly those words in the look's characters.",
    "Answer with JSON only: {\"look\": {\"characters\": \"…\", \"setting\": \"…\", \"palette\": \"…\", \"notes\": \"…\"}, \"scenes\": [{\"i\": 1, \"shot\": \"…\", \"camera\": \"…\", \"motion\": \"…\", \"light\": \"…\"}]}",
    "look: who is in the clip (each person as they look, the same in every shot), where it happens, its colours, and how it moves through the song. Keep the look you are given; write one only when it is empty.",
    // HERESY 3514: a clip nobody described must not turn into a neon street by itself
    "Take the world from the song's own words, time and land. No neon city, no cyberpunk, no holograms, unless the brief, the look or the lyrics ask for it."
  ];
  var SYSTEM_TAIL = [
    "Follow the words of each shot without illustrating them word for word; let the clip have a line from shot to shot. A shot without words is music alone: show the place, the hands on the instruments, the light.",
    // HERESY 3543 (the first real reel, 26.12.2026: three actions to a shot of two seconds, almost every shot a middle one; and MiniMax H3 drew a second
    // lantern when the one in the hand was whirled round or changed hands): one action by the shot's seconds, a thing stays in its hand, the sizes change
    "seconds: how long the shot lasts. One shot is one action, never a chain of them («runs, stops, looks up» are three shots). Under 3 seconds: a single movement, already under way as the shot opens. From 3 to 5 seconds: one movement with its beginning and its end.",
    "A thing held stays in the same hand through the whole shot, one of it, plainly seen; whoever holds it moves calmly with it: fast turning and whirling are for empty hands.",
    "camera begins with the size of the shot: wide, middle or close. Change the size from shot to shot, so that two neighbours differ and all three come round again and again. before, when it is given, is the shot just before yours: go on from it.",
    "Write in English, whatever the song's language: the video model reads English best. No commentary, no markdown fences."
  ];
  var SYSTEM_PLACES = {
    slices: ["scenes: one for every shot you are given, by its number i. shot: what is seen, concrete and visual, in one or two sentences. camera: the framing and lens (wide, close-up, low angle…). motion: how the camera or the people move within the shot. light: light and colour."],
    // HERESY 2325 (10.11.2026: a setting of three places one after another, and 2512 painted the shots as split screens of them): one place in the look
    one: ["setting: ONE place, the clip's main location, in one phrase. Never a list of places or a journey (no «then», no «finally»): where a shot happens somewhere else, its own shot says where.",
      "scenes: one for every shot you are given, by its number i. shot: what is seen, concrete and visual, in one or two sentences: one moment in one place, never two scenes, a split screen or a before and after in one shot. camera: the framing and lens (wide, close-up, low angle…). motion: how the camera or the people move within the shot. light: light and colour."]
  };
  // HERESY 3514 (its first real run, 26.12.2026: one answer of two from the Studio's own writer was no JSON, and four minutes of his work were thrown away):
  // the answer's form asked with the question, and a chat server that can holds him to it (the Studio's writer does); one that refuses it is asked without
  var SCENES_SCHEMA = (function () {
    var of = function (keys, more) { var o = { type: "object", properties: Object.assign({}, more), required: Object.keys(more || {}).concat(keys), additionalProperties: false }; keys.forEach(function (k) { o.properties[k] = { type: "string" }; }); return o; };
    return { type: "object", properties: { look: of(LOOK), scenes: { type: "array", minItems: 1, items: of(SCENE, { i: { type: "integer" } }) } }, required: ["look", "scenes"], additionalProperties: false };
  })();
  // HERESY 3574 (the audit of 28.12.2026, A-55: «0 of 7 · 0 s» stood for eight minutes, and nothing stopped it): the line counts by a timer, and the button
  // that began the writing ends it: the question in flight is given up here and in the lab, what is written stays
  var WRITING = null;                                     // {stop: AbortController, by: his press}
  function writePaint() {
    var b = $("vdWrite"), p = state.plan, on = !!WRITING, word = on ? "Stop writing" : "Write the scenes";
    b.disabled = !on && (!p || !p.exists || state.busy);
    b.setAttribute("aria-label", word); b.dataset.tip = word;
    if (b.dataset.ico !== (on ? "stop" : "write")) { b.dataset.ico = on ? "stop" : "write"; b.innerHTML = vdIco(on ? "stop-circle" : "pen-line", on ? "\u25a0" : "\u270e"); }
  }
  function writeStop() {
    if (!WRITING || WRITING.stop.signal.aborted) return;
    WRITING.stop.abort();
    fetch("/lab/llm/cancel", { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" }).catch(function () { /* the page's own stop holds */ });
  }
  function placesOf(p) { var el = $("vdPlaces"); return el && el.value ? el.value : (p && p.places === "one" ? "one" : "slices"); }
  function systemOf(places) { return SYSTEM_HEAD.concat(SYSTEM_PLACES[places === "one" ? "one" : "slices"], SYSTEM_TAIL).join("\n"); }
  function loose(text) {
    var s = String(text || "").replace(/^```[a-z]*\s*|\s*```$/g, ""), a = s.indexOf("{"), b = s.lastIndexOf("}");
    if (a < 0 || b <= a) return null;
    try { return JSON.parse(s.slice(a, b + 1)); } catch (e) { return null; }
  }
  // HERESY 2207 (the audit of 06.11.2026, item 15): what he changed and had not kept is kept first (settled()); each part keeps what he typed while the
  // Writer wrote (settled() again, then the plan as the lab has it) and fills only its own shots, and only what is still empty in them and in the look;
  // the lab merges the part (videographer.save: a shot sent as null, a field left out, stays as it was); another take opened meanwhile ends it
  function written(sc) { return SCENE.some(function (k) { return (sc || {})[k]; }); }
  // HERESY 3515: {sameStep: true} after a ready look: its scenes are one step of the history with it. HERESY 3514: {only: [i], alive()}: these shots alone,
  // and no longer than alive() says; a promise: true once they are written, false when they could not be (said in the bar)
  function write(how) {
    var p0 = state.plan, chat = window.ruachChat, t = state.take;
    if (!p0 || !p0.exists || !chat || state.busy) return Promise.resolve(false);
    var c0 = collect(), todo = [], joined = !!(how && how.sameStep), only = how && how.only;
    p0.shots.forEach(function (s, i) { if (!written(c0.scenes[i]) && (!only || only.indexOf(i) >= 0)) todo.push(i); });
    if (!todo.length) { say(tr("every shot has its scene: empty one to have it written again")); return Promise.resolve(true); }
    var started = Date.now(), done = 0;
    var mine = function () { return state.take === t && state.plan && state.plan.exists && state.plan.name === p0.name; };
    var stop = new AbortController(), line = "", tick = 0;   // HERESY 3574
    var stopped = function () { return stop.signal.aborted; };
    var count = function () {
      if (!mine() || (how && how.alive && !how.alive())) return writeStop();   // another take opened, or the film's own Stop: not minutes later
      if (line && !stopped()) say(line + " · " + Math.round((Date.now() - started) / 1000) + " s");
    };
    return settled().then(function () {
      if (state.dirty) throw new Error(tr("what you changed could not be kept, so the Writer did not start"));
      state.busy = true; WRITING = { stop: stop }; tick = setInterval(count, 1000); paint();
      return chat.refresh();
    }).then(function (st) {
      if (!st.configured || !st.available || !st.use) throw new Error(tr("The Writer's chat server is not ready: Engine → Writer and Artwork"));
      var model = st.use;
      var next = function () {
        if (!todo.length) return Promise.resolve();
        if (!mine()) throw new Error(tr("another take was opened: the Writer stopped"));
        if (stopped() || (how && how.alive && !how.alive())) throw new Error(tr("the Writer stopped: what he wrote stays"));   // HERESY 3514
        var p = state.plan, c = collect();               // as the page stands now: what he typed meanwhile is the Writer's look too
        var part = todo.splice(0, BATCH).filter(function (i) { return !written(c.scenes[i]); });   // a shot he wrote meanwhile is his
        if (!part.length) return next();
        line = tr("writing the scenes: {0} of {1}").replace("{0}", done).replace("{1}", done + part.length + todo.length); count();
        var msg = { title: p.title, style: p.style, brief: c.brief || "", look: c.look, shots: part.map(function (i) { var s = p.shots[i]; return { i: i + 1, time: clock(s.t0) + "–" + clock(s.t1), seconds: Math.round((s.t1 - s.t0) * 10) / 10, section: s.section, words: s.words || "(music alone)" }; }) };
        var ahead = part[0] ? c.scenes[part[0] - 1] : null;   // HERESY 3543: so the sizes change over the seam of two questions too
        if (written(ahead)) msg.before = { shot: ahead.shot || "", camera: ahead.camera || "" };
        if (c.hero_words) msg.hero = c.hero_words;          // HERESY 2356: the hero in his picture's own words
        if (p.hero && p.hero.photos && p.hero.child) msg.hero_is = "the hero is a child: plain everyday scenes, ordinary clothes, by day, with family or friends";   // HERESY 3516: as lab/hero_rules.py says it
        var bare = p.film && p.film.hero === "none" && !p.hero && !c.look.characters;   // HERESY 3514: «Nobody» was the answer
        if (bare) msg.people = "Nobody is in this clip: places and things alone, in every shot. Leave the look's characters empty.";
        return chat.complete([{ role: "system", content: systemOf(c.places) }, { role: "user", content: JSON.stringify(msg) }], model, 4096, SCENES_SCHEMA, 0.8, stop.signal).then(function (r) {
          var got = loose((((r.choices || [])[0] || {}).message || {}).content);
          if (!got) throw new Error(tr("The Writer did not answer in JSON. Try again, or load another model."));
          if (!mine()) throw new Error(tr("another take was opened: the Writer stopped"));
          return settled().then(function () {             // what he typed while the Writer wrote, kept before the part comes in
            if (state.dirty) throw new Error(tr("what you changed could not be kept, so the Writer stopped"));
            var now = state.plan, look = {}, scenes = now.shots.map(function () { return null; }), n = 0;
            if (got.look) LOOK.forEach(function (k) { if (!(now.look || {})[k] && got.look[k] && !(bare && k === "characters")) look[k] = String(got.look[k]); });
            (got.scenes || []).forEach(function (sc) {
              var i = (+sc.i || 0) - 1;
              if (part.indexOf(i) < 0 || !now.shots[i] || written(now.shots[i].scene) || scenes[i]) return;
              var one = {};
              SCENE.forEach(function (k) { one[k] = sc[k] ? String(sc[k]) : ""; });
              if (written(one)) { scenes[i] = one; n++; }
            });
            done += part.length;
            if (!n && !Object.keys(look).length) return next();
            return api("/video/save", Object.assign({ name: now.name, look: look, scenes: scenes }, joined ? { same_step: true } : {})).then(function (q) {
              if (!mine()) return;
              state.plan = q;
              if (!state.dirty) return paint();
              // typed while the part was kept: the part's fields patched in place (a repaint would drop what he types), the next settled() keeps his
              scenes.forEach(function (sc, i) { if (sc) SCENE.forEach(function (k) { var el = document.querySelector('#vdShots textarea[data-vdi="' + i + '"][data-vdk="' + k + '"]'); if (el && !el.value) el.value = sc[k]; }); });   // a field he began is his
              Object.keys(look).forEach(function (k) { var el = $("vdLook-" + k); if (el && !el.value) el.value = look[k]; });
            }).then(next);
          });
        });
      };
      return next();
    }).then(function () { over(); say(tr("the scenes are written ({0} s)").replace("{0}", Math.round((Date.now() - started) / 1000))); return true; })
      .catch(function (e) {
        over();
        if (stopped() && mine()) say(tr("the Writer stopped: what he wrote stays"));   // HERESY 3574: his own Stop is no error
        else say(stopped() ? tr("another take was opened: the Writer stopped") : e.message, true);
        return false;
      });
    function over() { clearInterval(tick); if (WRITING && WRITING.stop === stop) WRITING = null; state.busy = false; paint(); }
  }
  // HERESY 3574: the lines of the lyrics the song leaves no time for (a take cut short, most often): never missing from its words unsaid
  function linesLeft(b) { return b.lines_left > 0 ? " · " + tr(b.lines_left + " lines of the lyrics found no time in this song: left off the subtitles") : ""; }
  // HERESY 1946: the plan as an editor's project: the lab gathers it (OTIO, EDL, SRT, the shots' media, the sound) into a zip, the page saves it
  function editExport() {
    var t = state.take;
    if (!t || state.editing) return;
    state.editing = true; paint(); say(tr("the editor's project: gathering the shots…"));
    settled().then(function () { return api("/video/edit", { name: t.name }); }).then(function (b) {
      state.editing = false; paint();
      if (state.take !== t) return;
      say(tr("the editor's project: {0} shots, {1} MB").replace("{0}", b.shots).replace("{1}", (b.size / 1048576).toFixed(1)) + linesLeft(b));
      var a = document.createElement("a");
      a.href = "/lab/video/edit.zip?name=" + encodeURIComponent(t.name) + "&t=" + Date.now();
      a.download = (t.title || t.name) + " · edit.zip";
      document.body.appendChild(a); a.click(); a.remove();
    }).catch(function (e) { state.editing = false; paint(); say(e.message, true); });
  }
  // HERESY 1947: the cuts between shots on the take's beats, or back where they were sung. HERESY 2262: how strictly, picked: as sung; on the
  // sections (each change of section where the take's music itself changes, on its bar or beat, else on the bar); on the beat (the sections so,
  // then every other cut on its beat). The lab cuts each from the times as sung and keeps the beats and bars it heard for the ruler
  function cutsLevel(p) {
    if (!p || !p.exists) return "off";
    var how = p.beats && p.beats.how, sh = p.shots || [];
    if (how === "sections" || how === "beats") return how;
    if (!sh.some(function (s) { return s.as_sung; })) return "off";
    return sh.some(function (s, i) {                      // a plan cut before 2262: a cut moved inside a section is the beats'
      var n = sh[i + 1];
      return n && s.as_sung && Math.abs(s.t1 - s.as_sung[1]) > 0.005 && (s.section || "") === (n.section || "");
    }) ? "beats" : "sections";
  }
  function cutsOn(how) {
    var t = state.take, p = state.plan;
    if (!t || !p || !p.exists || state.beating) return;
    if (how === cutsLevel(p)) return paint();
    state.beating = true; paint(); if (how !== "off") say(tr("hearing the take's beats…"));
    settled().then(function () { return api("/video/beats", { name: t.name, how: how, undo: how === "off" }); }).then(function (b) {   // undo: a lab before 2262 takes it back too
      state.beating = false;
      if (state.take !== t) return paint();
      if (b.plan) { state.plan = b.plan; state.dirty = false; }
      paint();
      if (how === "off") return say(tr("{0} cuts back where they were sung").replace("{0}", b.undone));
      var grid = b.grid === "daw" ? tr("the DAW's grid") : tr("bars heard in the take"), parts = [];
      if (how === "beats") parts.push(tr("{0} of {1} cuts on the beat ({2} bpm), moved {3} ms on average").replace("{0}", b.moved).replace("{1}", b.cuts).replace("{2}", b.tempo).replace("{3}", b.mean_ms));
      if (how === "sections" || b.sections) parts.push(b.by_change   // HERESY 2247; 2262: where the music itself changes first
        ? tr("{0} of {1} section changes where the music itself changes, {2} more on the bar ({3})").replace("{0}", b.by_change).replace("{1}", b.sections).replace("{2}", b.on_bar).replace("{3}", grid)
        : tr("{0} of {1} section changes on the bar ({2})").replace("{0}", b.on_bar).replace("{1}", b.sections).replace("{2}", grid));
      if (b.changes_error) parts.push(tr("the music's own changes could not be heard: {0}").replace("{0}", b.changes_error));   // never «none heard»
      say(parts.join("; "), !!b.changes_error);
    }).catch(function (e) { state.beating = false; paint(); say(e.message, true); });
  }
  function storyboard() {
    var p = state.plan;
    if (!p || !p.exists) return;
    var c = collect(), lines = ["# " + p.title, "", "Style: " + p.style, "", "## Look", ""];
    LOOK.forEach(function (k) { if (c.look[k]) lines.push("- **" + k + "**: " + c.look[k]); });
    lines.push("", "## Shots", "");
    p.shots.forEach(function (s, i) {
      var sc = c.scenes[i];
      lines.push("### " + (i + 1) + " · " + clock(s.t0) + "–" + clock(s.t1) + " · " + (s.section || ""), "", s.words ? "> " + s.words : "> (music alone)", "");
      SCENE.forEach(function (k) { if (sc[k]) lines.push("- **" + k + "**: " + sc[k]); });
      if (SCENE.some(function (k) { return sc[k]; })) lines.push("", "Prompt:", "", "```", promptOf(i), "```");   // HERESY 1830: as ⧉ copies it
      lines.push("");
    });
    var a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([lines.join("\n")], { type: "text/markdown" }));
    a.download = (p.title || p.name).replace(/[\\/:*?"<>|]+/g, " ").trim() + " · storyboard.md";
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(function () { URL.revokeObjectURL(a.href); }, 4000);
  }

  // HERESY 1827: a take found by words of its title or style, from the room itself
  // HERESY 1940 («Оформи поиск модалкой, с навигацией по воркспейсам»): in a window: the Library's workspaces on the left (its tree), the takes of the one
  // chosen on the right, words narrowing them; Enter takes the first, ↓ ↑ walk the list, Esc closes
  var FIND = { ws: "" };
  try { FIND.ws = localStorage.getItem("yue2.vdFindWs") || ""; } catch (e) { /* private window */ }
  function wsOf(name) { var Cn = window.HeresyCollection, r = Cn && Cn.row ? Cn.row(name) : null; return r && r.workspaces ? r.workspaces : []; }
  function find(q) {
    var box = $("vdFound"), takes = window.ruachTakes ? window.ruachTakes() : [], words = String(q || "").toLowerCase().split(/\s+/).filter(Boolean), ws = wsKnown() ? FIND.ws : "", seen = {};
    var all = window.ruachFindTakeFull || null, hits = takes.filter(function (t) {
      if (seen[t.name]) return false;
      seen[t.name] = 1;
      if (ws && !wsOf(t.name).some(function (w) { return w === ws || w.indexOf(ws + " / ") === 0; })) return false;
      if (!words.length) return true;
      var full = all ? all(t.name) : null, hay = (t.title + " " + t.name + " " + (full && full.style ? full.style : "")).toLowerCase();
      return words.every(function (w) { return hay.indexOf(w) >= 0; });
    }).slice(0, 200);
    box.innerHTML = hits.length ? hits.map(function (t) {
      return '<button type="button" class="vd-hit" data-vdtake="' + esc(t.name) + '" translate="no"><span class="vd-hit-name">' + esc(t.title) + '</span><span class="vd-hit-sub mono">' + esc(String(t.name).slice(0, 15)) + "</span></button>";
    }).join("") : '<div class="vd-none">' + esc(tr("no take found")) + "</div>";
    box.hidden = false;
  }
  // HERESY 2265 (the neutral-value pass): the workspaces unread (the lab away) are said so under «All takes», and a workspace kept from before
  // filters nothing then: before, every take fell out of it and the list read «no take found»
  function wsKnown() { var Cn = window.HeresyCollection; return !(Cn && Cn.loaded && !Cn.loaded()); }
  function findWs() {
    // HERESY 2956: the Librarian's own tree (its order, its filters, the realm's), each row its emoji in a column of its own as the column draws it
    var Cn = window.HeresyCollection, list = Cn && Cn.workspaces ? Cn.workspaces() : [], T = Cn && Cn.wsTree ? Cn.wsTree() : null;
    var inT = T ? T.main.concat(T.archived) : [], HE = window.HeresyWsEmoji;
    var order = T ? inT.filter(function (w) { return list.indexOf(w) >= 0; }).concat(list.filter(function (w) { return inT.indexOf(w) < 0; }))
      : window.ruachTreeOrder ? window.ruachTreeOrder(list) : list.slice().sort();
    var em = function (w) {
      if (!Cn || !Cn.wsFace) return "";
      var f = Cn.wsFace(w, true);
      return '<i class="vd-ws-em' + (f.em ? "" : " is-faint") + (f.sec ? " is-sec" : "") + '" aria-hidden="true">' + (f.em ? esc(f.em) : HE && HE.faint ? HE.faint(f.sec) : "") + "</i>";
    };
    var name = function (w) { return Cn && Cn.wsFace ? Cn.wsFace(w, true).label : w.split(" / ").pop(); };
    if (FIND.ws && list.length && list.indexOf(FIND.ws) < 0) FIND.ws = "";
    var on = wsKnown() ? FIND.ws : "";
    $("vdFindWs").innerHTML = '<button type="button" class="vd-ws' + (on ? "" : " is-on") + '" data-vdws="">' + esc(tr("All takes")) + "</button>" + order.map(function (w) {
      var p = w.split(" / ");
      return '<button type="button" class="vd-ws has-em d' + p.length + (on === w ? " is-on" : "") + '" style="--depth:' + (p.length - 1) + '" data-vdws="' + esc(w) + '" translate="no">' + em(w) + '<span class="vd-ws-name">' + esc(name(w)) + "</span></button>";   // HERESY 2956
    }).join("") + (FIND.err && !wsKnown() ? '<p class="row-hint vd-side-none vd-findfail">' + esc(tr("The workspaces could not be read: {0}").replace("{0}", FIND.err)) + "</p>" : "");
  }
  function findOpen() {
    var Cn = window.HeresyCollection, win = $("vdFindWin");
    win.hidden = false; findWs(); find($("vdFind").value);
    if (Cn && Cn.loaded && !Cn.loaded() && Cn.reload) Cn.reload().then(function () { FIND.err = ""; if (!win.hidden) { findWs(); find($("vdFind").value); } })
      .catch(function (e) { FIND.err = (e && e.message) || "?"; if (!win.hidden) { findWs(); find($("vdFind").value); } });   // HERESY 2265: said, All takes still
    setTimeout(function () { $("vdFind").focus(); $("vdFind").select(); }, 0);
  }
  function findClose() { $("vdFindWin").hidden = true; }
  // HERESY 1940 («Возможность распашки на полный экран как в DAW и Piano Roll»): the room over the whole screen as the DAW goes (1499), the window full screen
  // when the browser lets it; the button, F11 in the room, Esc back; another room leaves it
  function vdIsFull() { return document.body.classList.contains("vd-full"); }
  function vdSetFull(on) {
    var root = document.documentElement;
    document.body.classList.toggle("vd-full", !!on);
    if (on) RuachEsc.on(function () { return vdIsFull() && document.body.dataset.tab === "video"; }, function () { vdSetFull(false); }, { id: "vd-full", box: function () { return $("view-video"); } });
    if (on) { if (root.requestFullscreen && !document.fullscreenElement) root.requestFullscreen().catch(function () { /* the window alone */ }); }
    else if (document.fullscreenElement && document.exitFullscreen) document.exitFullscreen().catch(function () { /* gone already */ });
    fullPaint();
    setTimeout(function () { if (state.plan && state.plan.exists) { tlPaint(); vpRefresh(); } }, 80);
  }
  function fullPaint() {
    var b = $("vdFull"), on = vdIsFull(), I = window.HeresyIcons;
    if (!b) return;
    b.setAttribute("aria-pressed", on ? "true" : "false"); b.setAttribute("aria-label", tr(on ? "Back from full screen" : "Full screen"));
    b.innerHTML = I && I.ui ? I.ui(on ? "minimize" : "maximize") : (on ? "\u2921" : "\u26f6");
  }
  // HERESY 1837: the animatic: the plan in the song's time, a frame a shot over the take's cover, with its sound (the lab draws it on the processor)
  function animShow(info) {
    var box = $("vdAnim"), v = $("vdAnimVideo"), get = $("vdAnimGet"), t = state.take;
    if (!box) return;
    box.dataset.has = info && info.exists && t ? "1" : "";   // HERESY 2392: there is one; the left viewer's switch says whether it is in sight
    if (!box.dataset.has) { if (!v.paused) v.pause(); return srcPaint(); }
    var src = "/lab/video/animatic.mp4?name=" + encodeURIComponent(t.name) + "&t=" + Math.round(info.made || 0);
    if (v.getAttribute("src") !== src) v.setAttribute("src", src);
    get.href = src; get.download = (t.title || t.name) + " · animatic.mp4";
    srcPaint();
  }
  // HERESY 2392 (Viktor 11.11.2026: «Плеер монтажа всегда единый в правой половине, а аниматик с клипом — слева с переключением»; «одновременно не
  // должно играть два плеера»; under 1600 px one viewer with a switch, «обязательно»; «На 2K мониторах наш Видеограф должен явиться во всей своей
  // красе и славе»): two viewers as DaVinci Resolve's over the room's inner rooms, the source on the left (the animatic or the clip, a switch between
  // them, remembered) and the edit's program on the right, always; under 1600 px one of them at a time, a switch in each head, the one that starts
  // playing comes into sight. One sound in the room: whatever starts playing in it pauses every other player of the page, the Studio's own too,
  // and the Studio's player starting pauses the room's films
  var MON = { src: "clip", one: "src", light: false, heavy: false, view: false, stalls: [] };
  // HERESY 3513: a third film, the reel, its tab in sight only once there is one: {its box, its player, its download}
  var FILMS = { animatic: ["vdAnim", "vdAnimVideo", "vdAnimGet"], clip: ["vdClipBox", "vdClipVideo", "vdClipGet"], reel: ["vdReelBox", "vdReelVideo", "vdReelGet"] };
  try { MON.src = FILMS[localStorage.getItem("yue2.vdSrc")] ? localStorage.getItem("yue2.vdSrc") : "clip"; } catch (e) { /* private window */ }
  function filmHas(k) { var b = $(FILMS[k][0]); return !!(b && b.dataset.has); }
  function srcNow() { return MON.src === "reel" && !filmHas("reel") ? "clip" : MON.src; }   // a take with no reel: its clip
  function srcPaint() {
    if (!$("vdAnim") || !$("vdClipBox") || !$("vdMonSrc")) return;
    var hasA = filmHas("animatic"), hasC = filmHas("clip"), k = srcNow();
    Object.keys(FILMS).forEach(function (f) {
      var b = $(FILMS[f][0]), g = $(FILMS[f][2]), on = filmHas(f) && k === f;
      if (b) b.hidden = !on;
      if (g) g.hidden = !on;
    });
    Array.prototype.forEach.call(document.querySelectorAll("#vdMonSrc [data-vdsrc]"), function (b) {
      var f = b.dataset.vdsrc, on = f === k, has = filmHas(f);
      if (f === "reel") b.hidden = !has;
      b.setAttribute("aria-selected", on ? "true" : "false"); b.classList.toggle("is-empty", !has);
    });
    if ($("vdReelBar")) $("vdReelBar").hidden = k !== "reel";
    // MiniMax H3's licence, V.4 and Exhibit A.12, said where the film to be posted stands
    if ($("vdH3Say")) $("vdH3Say").hidden = !(k !== "animatic" && filmHas(k) && $(FILMS[k][0]).dataset.h3);
    var none = $("vdSrcNone");
    if (none) {
      none.hidden = filmHas(k);
      if (!none.hidden) nonePaint(none, k);
    }
    var lb = $("vdLight");
    if (lb) {                                              // HERESY 2395: the light copy's switch, for a heavy clip
      lb.hidden = !(hasC && k === "clip" && (MON.heavy || MON.view));
      lb.setAttribute("aria-pressed", MON.light ? "true" : "false");
      lb.textContent = tr(MON.making ? "Light copy: making…" : "Light copy");
    }
    var fn = document.querySelector(".vd-films-none");
    if (fn) fn.hidden = hasA || hasC || filmHas("reel");
  }
  // HERESY 3514 (the walk as a user): what the empty viewer says. A film being made is not «press Clip»; and a clip of another shape (or its draft) is on the
  // disk still when the list goes to a shape that has none: it is named here and one press away, never as if it were lost
  function nonePaint(none, k) {
    var going = window.HeresyVideo && window.HeresyVideo.film && window.HeresyVideo.film.filming(), more = k === "clip" ? state.clipOthers || [] : [], same = more.some(function (o) { return o.shape === clipShape(); });
    var say = k !== "clip" ? "No animatic yet: «Animatic» in «Animatic and clip» makes it" : going ? "The film is being made: the line above says where it stands." : state.clip === "running" ? "The clip is being cut: the bar above says how far it is."
      : more.length && !same ? "No clip in this shape yet." : "No clip yet: «Clip» in «Animatic and clip» cuts it";
    var html = "<span>" + esc(tr(say)) + "</span>" + (more.length ? '<span class="vd-others"><span>' + esc(tr("There is another one:")) + "</span>" + more.map(function (o) {
      var op = $("vdClipShape") && $("vdClipShape").querySelector('option[value="' + o.shape + '"]');
      return '<button type="button" class="btn small" data-vdother="' + esc(o.shape) + '" data-vddraft="' + (o.draft ? 1 : "") + '">' + esc((op ? op.textContent : o.shape) + (o.draft ? " · " + tr("draft") : "")) + "</button>";
    }).join("") + "</span>" : "");
    if (none.dataset.sig !== html) { none.dataset.sig = html; none.innerHTML = html; }   // the button in hand stays under it
  }
  function otherShow(shape, draft) {                       // the clip there is, in sight: the list and the draft's button go to it
    var s = $("vdClipShape"), d = $("vdClipDraft");
    if (!s) return;
    if (!!state.clipDraft !== draft) { state.clipDraft = draft; if (d) d.setAttribute("aria-pressed", draft ? "true" : "false"); sideKeep("yue2.vdClipDraft", draft ? "1" : ""); }
    s.value = shape;
    if (window.HeresyChoices && window.HeresyChoices.refresh) window.HeresyChoices.refresh(s);
    s.dispatchEvent(new Event("change", { bubbles: true }));
  }
  function srcShow(kind) {
    kind = FILMS[kind] ? kind : "clip";
    if (kind !== MON.src) {
      var was = $(FILMS[MON.src][1]);
      if (was && !was.paused) was.pause();               // the film switched away from stops
      MON.src = kind; sideKeep("yue2.vdSrc", kind === "clip" ? "" : kind);
    }
    srcPaint(); vpRefresh();
  }
  function monOne(k) {                                     // under 1600 px: the viewer in sight («src» or «prog»)
    var m = $("vdMonitors");
    if (!m) return;
    MON.one = k === "prog" ? "prog" : "src";
    m.dataset.one = MON.one;
    Array.prototype.forEach.call(m.querySelectorAll("[data-vdone]"), function (b) { b.setAttribute("aria-pressed", b.dataset.vdone === MON.one ? "true" : "false"); });
    if (MON.one === "prog") requestAnimationFrame(tlHead); else requestAnimationFrame(vpRefresh);
  }
  function owner(e) {                                      // one sound in the room (capturing every media element's «play»)
    var el = e.target, room = $("view-video"), au = $("audio");
    if (!el || !el.tagName || !/^(AUDIO|VIDEO)$/.test(el.tagName) || el.muted || !room) return;
    var mine = room.contains(el);
    Array.prototype.forEach.call(document.querySelectorAll("audio, video"), function (m) {
      if (m === el || m.paused || m.muted) return;
      if (mine || room.contains(m)) m.pause();
    });
    if (mine) { var mon = el.closest(".vd-mon"); if (mon) monOne(mon.id === "vdMonProg" ? "prog" : "src"); }
    else if (el === au && document.body.dataset.tab === "video" && tlMine()) monOne("prog");   // the edit's program sounds through the Studio's player
  }
  // HERESY 2395 (Viktor 11.11.2026: «клип застрял на 0:22, хотя прогружен»; the lab's log: his laptop over the VPN asked the 867 MB clip again and
  // again): a clip heavier than the link carries plays its light copy (720 p, under 3 Mbit/s) when he asks, or by itself after two stalls within
  // 20 s while it plays; the master stays the one downloaded. A clip without a copy yet asks the lab for one
  function lightUrl(src, on) { return on ? (src.indexOf("&view=1") < 0 ? src + "&view=1" : src) : src.replace("&view=1", ""); }
  function lightSet(on, said) {
    var v = $("vdClipVideo"), src = v ? v.getAttribute("src") || "" : "";
    if (!v || !src) return;
    if (on && !MON.view) return lightMake();
    MON.light = !!on;
    var to = lightUrl(src, MON.light);
    if (to !== src) {
      var t = v.currentTime || 0, go = !v.paused;
      v.setAttribute("src", to);
      v.addEventListener("loadedmetadata", function back() { v.removeEventListener("loadedmetadata", back); try { v.currentTime = t; } catch (x) { /* not yet */ } if (go) v.play().catch(function () {}); });
    }
    srcPaint();
    if (said) say(said);
  }
  function lightMake() {
    var t = state.take;
    if (!t || MON.making) return;
    MON.making = true; srcPaint(); say(tr("the light copy: on its way"));
    api("/video/clip-view", { name: t.name, shape: clipShape() }).then(function poll() {
      return new Promise(function (ok) { setTimeout(ok, 2000); }).then(function () { return api("/video/clip-view?name=" + encodeURIComponent(t.name) + "&shape=" + encodeURIComponent(clipShape())); })
        .then(function (b) {
          if (state.take !== t) { MON.making = false; srcPaint(); return; }   // HERESY 3463: another take opened: the button not left «making…» for good
          if (b.__status === 202) return poll();
          if (b.status === "failed") throw new Error(b.error || "failed");
          MON.making = false; MON.view = !!(b.view && b.view.exists);
          if (MON.view) lightSet(true, tr("The light copy plays: 720 p, for a slow link; the download stays the full clip"));
          else srcPaint();
        });
    }).catch(function (e) { MON.making = false; srcPaint(); say(tr("The light copy could not be made: {0}").replace("{0}", e.message), true); });
  }
  function stallWatch(v) {
    v.addEventListener("waiting", function () {
      if (MON.light || v.paused || v.seeking || !(MON.view || MON.heavy)) return;
      var now = Date.now();
      MON.stalls = MON.stalls.filter(function (x) { return now - x < 20000; }).concat(now);
      if (MON.stalls.length < 2) return;
      MON.stalls = [];
      if (MON.view) lightSet(true, tr("The link is slower than the clip: its light copy plays (720 p); «Light copy» gives the full one back"));
      else say(tr("The link is slower than the clip: «Light copy» makes one for watching (720 p)"));
    });
  }
  function animLoad() {
    var t = state.take;
    if (!t || t.session) return animShow(null);
    api("/video/animatic?name=" + encodeURIComponent(t.name)).then(function (b) {
      if (state.take !== t) return;
      if (b.__status === 202) {
        state.anim = "running"; paint(); say(tr("the animatic: {0} %").replace("{0}", Math.round((b.progress || 0) * 100)));
        return setTimeout(animLoad, 2000);
      }
      var was = state.anim; state.anim = ""; animShow(b); paint();
      if (was === "running" && b.exists) { say(tr("the animatic: {0} %").replace("{0}", 100)); srcShow("animatic"); }   // HERESY 2392: the one just made in sight
    }).catch(function (e) {                            // said only when one was being drawn: a lab without it (404) says nothing
      if (state.take !== t) return;
      var was = state.anim; state.anim = ""; animShow(null); paint();
      if (was === "running") say(e.message, true);
      else if (e.status !== 404) say(state.readErr = tr("The animatic could not be read: {0}").replace("{0}", e.message), true);   // HERESY 2346: never «no animatic» unsaid
    });
  }
  function animMake() {
    var t = state.take, labels = {};
    if (!t) return;
    SCENE.forEach(function (k) { labels[k] = tr(LABEL[k]); });
    state.anim = "running"; paint(); say(tr("the animatic: {0} %").replace("{0}", 0));
    api("/video/animatic", { name: t.name, labels: labels }).then(function () { setTimeout(animLoad, 1200); })
      .catch(function (e) { state.anim = ""; paint(); say(e.message, true); });
  }
  // HERESY 1838: a shot's own picture (one of the Artist's, or from the disk) and the clip cut from them in the song's time (the lab, on the processor)
  function picUrl(f) { return "/lab/video/frame?name=" + encodeURIComponent(state.take.name) + "&f=" + encodeURIComponent(f); }
  function picSlot(s, i) {
    var tip = tr(s.frame ? "This shot's picture: a click changes it" : "Give this shot a picture");
    return '<button type="button" class="vd-pic' + (s.frame ? " is-set" : "") + '" data-vdpic="' + i + '" data-tip="' + esc(tip) + '" aria-label="' + esc(tip) + '">' +
      (s.frame ? '<img src="' + esc(picUrl(s.frame)) + '" alt="" loading="lazy" />' : '<span aria-hidden="true">🖼</span>') + "</button>";
  }
  var pickAt = -1, pickThen = null;                       // HERESY 3514: pickThen(run, file): the picture chosen handed to who asked, not set
  function pickClose() { var el = $("vdPick"); if (el) { el.hidden = true; el.classList.remove("is-over"); } pickAt = -1; pickThen = null; }
  function pickPlace(el, anchor) {
    var r = anchor.getBoundingClientRect(), w = Math.min(600, window.innerWidth - 24), below = window.innerHeight - r.bottom;
    el.style.width = w + "px";
    el.style.left = Math.max(12, Math.min(r.left, window.innerWidth - w - 12)) + "px";
    if (below > 360 || below > r.top) { el.style.top = (r.bottom + 6) + "px"; el.style.bottom = ""; }
    else { el.style.bottom = (window.innerHeight - r.top + 6) + "px"; el.style.top = ""; }
  }
  function pickOpen(i, anchor, then) {
    var hero = i === HERO_PICK, el = $("vdPick"), s = hero ? (then || (state.plan && state.plan.exists) ? {} : null) : state.plan && state.plan.shots[i];   // HERESY 1913: the hero's picture too
    if (!s) return;
    if (!el) {
      el = document.createElement("div"); el.id = "vdPick"; el.className = "vd-pick"; el.hidden = true; el.setAttribute("role", "dialog");
      $("view-video").appendChild(el);
    }
    pickAt = i; pickThen = then || null;
    el.classList.toggle("is-over", !!then);
    el.innerHTML = '<div class="vd-pick-head"><b>' + esc(tr(hero ? "The hero: a picture of the Artist" : "Pictures of the Artist")) + "</b>" +
      (hero ? "" : '<button type="button" class="btn ghost small" data-vdpickdisk="1">' + esc(tr("From disk…")) + "</button>") +
      (s.frame ? '<button type="button" class="btn ghost small" data-vdpickoff="1">' + esc(tr("Take the picture off")) + "</button>" : "") +
      '<button type="button" class="btn ghost small" data-vdpickx="1" data-tip="' + esc(tr("Close (Esc)")) + '" aria-label="' + esc(tr("Close (Esc)")) + '">✕</button></div>' +
      '<div class="vd-pick-grid" id="vdPickGrid"><span class="vd-none">…</span></div>';
    RuachEsc.on(el, pickClose);
    pickPlace(el, anchor); el.hidden = false;
    api("/artist/runs").then(function (b) {
      if (pickAt !== i) return;
      var pics = [];
      (b.runs || []).forEach(function (r) {
        (r.pictures || []).forEach(function (p) { if (p.file && p.kept !== false && !p.aside) pics.push({ run: r.id, file: p.file, thumb: p.thumb || p.file, shape: p.shape || "", wide: p.shape === "16:9" ? 1 : 0 }); });
      });
      pics.sort(function (a, b) { return b.wide - a.wide; });   // the wide ones first, each kind the newest first
      $("vdPickGrid").innerHTML = pics.length ? pics.map(function (p) {
        return '<button type="button" class="vd-pick-it" data-vdrun="' + esc(p.run) + '" data-vdfile="' + esc(p.file) + '" data-tip="' + esc(p.shape + " · " + p.file) + '">' +
          '<img src="/lab/artist/file?id=' + encodeURIComponent(p.run) + "&file=" + encodeURIComponent(p.thumb) + '" alt="" loading="lazy" /><span class="tag">' + esc(p.shape) + "</span></button>";
      }).join("") : '<span class="vd-none">' + esc(tr(hero ? "No pictures in the Artist yet: draw the hero there first" : "No pictures in the Artist yet: draw them there, or take one from disk")) + "</span>" +
        (hero ? '<button type="button" class="btn small" data-vdpickgo="1">' + esc(tr("Open the Artist")) + "</button>" : "");   // HERESY 3514: the hero has no «From disk…»
    }).catch(function (e) { if (pickAt === i) $("vdPickGrid").innerHTML = '<span class="vd-none">' + esc(e.message) + "</span>"; });
  }
  function settled() { return state.dirty ? save() : Promise.resolve(); }   // the scenes being written are kept before the plan comes back
  function framed(t, i, said) {
    return function (q) { if (state.take !== t) return; state.plan = q; paint(); say(tr(said).replace("{0}", i + 1)); };
  }
  function pickRun(run, file) {
    var i = pickAt, t = state.take, then = pickThen;
    pickClose();
    if (then) return then(run, file);                     // HERESY 3514
    if (i === HERO_PICK) {                                // HERESY 1913: the clip's hero
      settled().then(function () { return api("/video/hero", { name: t.name, run: run, file: file }); })
        .then(function (q) { if (state.take !== t) return; state.plan = q; paint(); say(tr("the hero is set")); }).catch(function (e) { say(e.message, true); });
      return;
    }
    settled().then(function () { return api("/video/frame", { name: t.name, i: i, run: run, file: file }); })
      .then(framed(t, i, "shot {0}: its picture is set")).catch(function (e) { say(e.message, true); });
  }
  function pickOff() {
    var i = pickAt, t = state.take;
    pickClose();
    settled().then(function () { return api("/video/frame", { name: t.name, i: i, off: true }); })
      .then(framed(t, i, "shot {0}: its picture is taken off")).catch(function (e) { say(e.message, true); });
  }
  function pickDisk() {
    var inp = $("vdPickFile"), t = state.take;
    if (!inp) {
      inp = document.createElement("input"); inp.type = "file"; inp.accept = "image/*"; inp.id = "vdPickFile"; inp.hidden = true;
      $("view-video").appendChild(inp);
      inp.addEventListener("change", function () {
        var f = inp.files && inp.files[0], i = +inp.dataset.i, tk = state.take;
        inp.value = "";
        if (!f || !tk) return;
        settled().then(function () {
          return fetch("/lab/video/frame-upload?name=" + encodeURIComponent(tk.name) + "&i=" + i, { method: "POST", body: f })
            .then(function (r) { return r.json().then(function (b) { if (!r.ok) throw new Error(b.error || r.status); return b; }); });
        }).then(framed(tk, i, "shot {0}: its picture is set")).catch(function (e) { say(e.message, true); });
      });
    }
    inp.dataset.i = pickAt;
    pickClose();
    if (t) inp.click();
  }
  function clipShape() { var s = $("vdClipShape"); return s && s.value ? s.value : "16:9"; }   // HERESY 1917
  function clipVal(id, dflt) { var s = $(id); return s && s.value ? s.value : dflt; }   // HERESY 2243–2246: the clip's pickers
  function clipQuery(sh) { return (sh === "16:9" ? "" : "&shape=" + encodeURIComponent(sh)) + (state.clipDraft ? "&draft=1" : ""); }   // HERESY 2245: the draft its own file
  function clipShow(info) {
    var box = $("vdClipBox"), v = $("vdClipVideo"), get = $("vdClipGet"), t = state.take;
    if (!box) return;
    box.dataset.has = info && info.exists && t ? "1" : "";   // HERESY 2392
    state.clipOthers = (info && !info.exists && info.others) || [];   // HERESY 3514: its clips of other shapes, when this one has none
    box.dataset.h3 = info && info.settings && info.settings.live ? "1" : "";   // HERESY 3513: a shot of it filmed by MiniMax H3
    MON.heavy = !!(info && info.heavy); MON.view = !!(info && info.view && info.view.exists);   // HERESY 2395
    if (!MON.view) MON.light = false;
    if (!box.dataset.has) { if (!v.paused) v.pause(); return srcPaint(); }
    var sh = clipShape(), tag = sh === "16:9" ? "" : sh.replace(":", "x");   // HERESY 1917: the shape's own clip, standing as it is
    var src = "/lab/video/clip.mp4?name=" + encodeURIComponent(t.name) + clipQuery(sh) + "&t=" + Math.round(info.made || 0);
    var shown = lightUrl(src, MON.light && !state.clipDraft);   // HERESY 2395: the light copy when it was chosen; the link below stays the master
    if (lightUrl(v.getAttribute("src") || "", false) !== src || v.getAttribute("src") !== shown) v.setAttribute("src", shown);
    srcPaint();
    v.className = tag ? "is-" + tag : "";
    get.href = src; get.download = (t.title || t.name) + " · clip" + (tag ? " " + tag : "") + (state.clipDraft ? " · draft" : "") + ".mp4";
  }
  // HERESY 2326 (Viktor 10.11.2026: the render showed no progress): «the clip: 63 % · 12 of 40» while the shots are cut, «· the final pass 2:31 / 5:37»
  // while the last pass writes the song's length, and the time left once a few percent are done
  function clipSay(b, words) {                             // HERESY 3513: words: the reel's own «the reel: {0} %»
    var mss = function (t) { t = Math.max(0, Math.round(+t || 0)); return Math.floor(t / 60) + ":" + ("0" + t % 60).slice(-2); };
    var p = +b.progress || 0, msg = tr(words || "the clip: {0} %").replace("{0}", Math.round(p * 100));
    if (b.stage === "shots" && b.of) msg += " · " + tr("{0} of {1}").replace("{0}", b.at || 0).replace("{1}", b.of);
    else if (b.stage === "melt") msg += " · " + tr("the dissolves");
    else if (b.stage === "final" && b.of) msg += " · " + tr("the final pass") + " " + mss(b.at) + " / " + mss(b.of);
    var el = +b.elapsed || 0;
    if (p >= 0.03 && p < 1 && el >= 15) msg = tr("{0} · about {1} left").replace("{0}", msg).replace("{1}", mss(el * (1 - p) / p));
    return msg;
  }
  function clipLoad() {
    var t = state.take;
    if (!t || t.session) return clipShow(null);
    var sh = clipShape();                              // HERESY 1917: the clip of the shape chosen
    api("/video/clip?name=" + encodeURIComponent(t.name) + clipQuery(sh)).then(function (b) {
      if (state.take !== t || clipShape() !== sh) return;
      if (b.__status === 202) {
        state.clip = "running"; state.clipRun = { shape: sh, draft: !!state.clipDraft }; paint(); say(clipSay(b));   // HERESY 2326: where the render is, and the time left
        return setTimeout(clipLoad, 2000);
      }
      var was = state.clip; state.clip = ""; clipShow(b); paint();
      if (b.stopped) return say(tr("stopped: nothing half made is left"));   // HERESY 3513
      if (was === "running" && b.exists) {
        srcShow("clip");                                  // HERESY 2392: the clip just cut in sight
        var shots = (state.plan && state.plan.shots) || [];
        var made = b.settings || {}, whole = made.words && made.lines ? made.lines - (made.lines_by_word || 0) : 0;   // HERESY 3475: asked word by word, shown by the line: said
        say(tr("the clip: {0} of {1} shots with their own picture").replace("{0}", shots.filter(function (s) { return s.frame; }).length).replace("{1}", shots.length) +
          (whole > 0 ? " · " + (whole === made.lines ? tr("no word timings: the sung lines show whole") : tr("{0} of {1} sung lines have no word timings: shown whole").replace("{0}", whole).replace("{1}", made.lines)) : "") + linesLeft(made));
      }
    }).catch(function (e) {                            // said only when one was being cut: a lab without it (404) says nothing
      if (state.take !== t || clipShape() !== sh) return;
      var was = state.clip; state.clip = ""; clipShow(null); paint();
      if (was === "running") say(e.message, true);
      else if (e.status !== 404) say(state.readErr = tr("The clip could not be read: {0}").replace("{0}", e.message), true);   // HERESY 2346: never «no clip» unsaid (a render is 18 minutes)
    });
  }

  // HERESY 2010 (Viktor 01.11.2026: «исследуй Davinci Resolve и вычлени самое лучшее… библиотеку с Luts'ами для применения цветовых эффектов»): the
  // clip's look, a 3D LUT over every picture as Resolve's colourist lays one, its strength from a breath to all of it, under the lyrics and the
  // titles. The window: each look a picture of the take's cover through it (a test card for a take with none), the packs (the Studio's own sixteen,
  // CC0; the RawTherapee film stocks, CC BY-SA 4.0, fetched on asking; yours in user/luts/), the words. A take keeps its own in this browser.
  var LOOK_KEY = "yue2.vdClipLook", LK = { shelf: null, pack: "", q: "", busy: false };
  function looksAll() { try { return JSON.parse(localStorage.getItem(LOOK_KEY) || "{}") || {}; } catch (e) { return {}; } }
  function lookOf(name) { var l = looksAll()[name]; return l && l.id ? { id: l.id, strength: typeof l.s === "number" ? l.s : 1 } : { id: "none", strength: 1 }; }
  // HERESY 2017 (from Resolve, §2.4 of the research of 02.11.2026): the film over the clip, a grain that moves and a vignette, each 0–100 %, laid after
  // the look and under the words; a take keeps its own in this browser, beside its look (a film needs no look); sent with the clip only when there
  var FILM_KEY = "yue2.vdClipFilm";
  function filmAll() { try { return JSON.parse(localStorage.getItem(FILM_KEY) || "{}") || {}; } catch (e) { return {}; } }
  function filmOf(name) { var f = filmAll()[name] || {}; return { grain: +f.g || 0, vignette: +f.v || 0, halation: +f.h || 0, jitter: Math.min(JITTER_MAX, +f.j || 0) }; }   // 2242: halation, jitter; 2356: the weave at most 0.3
  var JITTER_MAX = 0.3;                              // HERESY 2356: at 1.0 «Буратино» swayed ±5 px and shook the faces
  function filmSet(name, g, v, h, j) {
    var all = filmAll();
    h = +h || 0; j = +j || 0;
    if (g > 0 || v > 0 || h > 0 || j > 0) { all[name] = { g: g, v: v }; if (h > 0) all[name].h = h; if (j > 0) all[name].j = j; } else delete all[name];
    sideKeep(FILM_KEY, Object.keys(all).length ? JSON.stringify(all) : "");
    lookPaint();
  }
  // HERESY 2250 (the note of 02.11.2026, §2 item 3): the primaries before the look, lift, gamma, gain, contrast and saturation, each −100…100
  var PRIM_KEY = "yue2.vdClipPrimary", PRIM = ["lift", "gamma", "gain", "contrast", "saturation"];
  function primAll() { try { return JSON.parse(localStorage.getItem(PRIM_KEY) || "{}") || {}; } catch (e) { return {}; } }
  function primOf(name) { var p = primAll()[name] || {}, o = {}; PRIM.forEach(function (k) { o[k] = +p[k] || 0; }); return o; }
  function primOn(p) { return PRIM.some(function (k) { return p[k]; }); }
  function primSet(name, p) {
    var all = primAll();
    if (primOn(p)) all[name] = p; else delete all[name];
    sideKeep(PRIM_KEY, Object.keys(all).length ? JSON.stringify(all) : "");
    lookPaint();
  }
  function lookSent(name) {                          // the look as the clip takes it: its film only when there is one
    var l = lookOf(name), f = filmOf(name), pr = primOf(name);
    if (primOn(pr)) l.primary = pr;                       // HERESY 2250
    if (f.grain > 0) l.grain = f.grain;
    if (f.vignette > 0) l.vignette = f.vignette;
    if (f.halation > 0) l.halation = f.halation;          // HERESY 2242
    if (f.jitter > 0) l.jitter = f.jitter;
    return l;
  }
  function lookSet(name, id, label, s) {
    var all = looksAll();
    if (!id || id === "none") delete all[name]; else all[name] = { id: id, name: label || "", s: s };
    sideKeep(LOOK_KEY, Object.keys(all).length ? JSON.stringify(all) : "");
    lookPaint();
  }
  function lookPaint() {
    var b = $("vdClipLook");
    if (!b) return;
    var l = state.take ? looksAll()[state.take.name] : null, f = state.take ? filmOf(state.take.name) : { grain: 0, vignette: 0 }, fm = f.grain > 0 || f.vignette > 0 || f.halation > 0 || f.jitter > 0;
    var pm = state.take ? primOn(primOf(state.take.name)) : false;   // HERESY 2250
    b.textContent = (l && l.id ? tr("LUT: {0}").replace("{0}", (l.name || l.id) + (l.s < 0.999 ? " · " + Math.round(l.s * 100) + " %" : "")) : "LUT") + (fm ? " + " + tr("film") : "") + (pm ? " + " + tr("correction") : "");   // 2017; 2443: «LUT» in every language (Viktor 12.11.2026: «законная аббревиатура»)
    b.setAttribute("aria-pressed", (l && l.id) || fm || pm ? "true" : "false");
    if (state.plan && state.plan.exists && $("tlO1")) tlPaint();   // HERESY 2393: O1 as the look now stands
  }
  function looksClose() { var b = $("vdLooks"); if (b) b.remove(); }
  function looksOpen() {
    if (!state.take) return say(tr("Choose a take first"), true);
    looksClose();
    var cur = lookOf(state.take.name), fm0 = filmOf(state.take.name), back = document.createElement("div");
    back.className = "vdl-back"; back.id = "vdLooks";
    back.innerHTML = '<div class="vdl-box" role="dialog" aria-modal="true" aria-label="' + esc(tr("The clip's look")) + '">' +
      '<div class="vdl-head"><b class="vdl-title">' + esc(tr("The clip's look")) + "</b>" +
      '<input type="search" class="vdl-q" placeholder="' + esc(tr("Search the looks")) + '" autocomplete="off" />' +
      '<span class="vdl-packs" role="group"></span>' +
      '<label class="vdl-s" data-tip="' + esc(tr("How much of the look: a breath of it at the left, all of it at the right")) + '"><span>' + esc(tr("Strength")) + '</span><input type="range" min="0" max="100" step="5" class="vdl-range" value="' + Math.round(cur.strength * 100) + '" /><b class="vdl-sv mono">' + Math.round(cur.strength * 100) + " %</b></label>" +
      [["g", "Grain", "A film's grain over the whole clip, a new pattern each frame: none at the left, heavy at the right", fm0.grain],   // HERESY 2017
       ["v", "Vignette", "The corners darkened, as an old lens darkens them: none at the left, deep at the right", fm0.vignette],
       ["h", "Halation", "A red glow round the brightest lights, as film lays it: none at the left, strong at the right", fm0.halation],   // HERESY 2242
       ["j", "Jitter", "The frame's gentle weave in the gate, as a film projector's: none at the left, a clear sway at the right", fm0.jitter]].map(function (x) {
        return '<label class="vdl-s" data-tip="' + esc(tr(x[2])) + '"><span>' + esc(tr(x[1])) + '</span><input type="range" min="0" max="' + (x[0] === "j" ? Math.round(JITTER_MAX * 100) : 100) + '" step="5" class="vdl-film" data-film="' + x[0] +
          '" value="' + Math.round(x[3] * 100) + '" /><b class="vdl-fv mono">' + Math.round(x[3] * 100) + " %</b></label>"; }).join("") +
      [["lift", "Lift", "The blacks: deeper at the left, lifted at the right, before the look"],   // HERESY 2250: the primaries
       ["gamma", "Gamma", "The middle tones: darker at the left, brighter at the right, before the look"],
       ["gain", "Gain", "The whites: dimmer at the left, brighter at the right, before the look"],
       ["contrast", "Contrast", "Contrast round the middle grey: flatter at the left, harder at the right, before the look"],
       ["saturation", "Saturation", "The colours: towards grey at the left, richer at the right, before the look"]].map(function (x) {
        var v = primOf(state.take.name)[x[0]] || 0;
        return '<label class="vdl-s" data-tip="' + esc(tr(x[2])) + '"><span>' + esc(tr(x[1])) + '</span><input type="range" min="-100" max="100" step="5" class="vdl-prim" data-prim="' + x[0] +
          '" value="' + Math.round(v * 100) + '" /><b class="vdl-fv mono">' + Math.round(v * 100) + "</b></label>"; }).join("") +
      '<button type="button" class="btn ghost small vdl-x" data-vdl="close" aria-label="' + esc(tr("Close")) + '" data-tip="' + esc(tr("Close")) + '">×</button></div>' +
      '<div class="vdl-grid" role="listbox">' + (window.HeresyWait ? window.HeresyWait.panel(tr("Reading the looks…")) : '<p class="vdl-wait">' + esc(tr("Reading the looks…")) + "</p>") + "</div>" +   // HERESY 3105
      '<div class="vdl-foot"><span class="vdl-about row-hint"></span><span class="vdl-fetch"></span></div></div>';
    document.body.appendChild(back);
    back.addEventListener("click", function (e) {
      if (e.target === back) return looksClose();
      var t = e.target.closest && e.target.closest("button");
      if (!t) return;
      if (t.dataset.vdl === "close") return looksClose();
      if (t.dataset.vdl === "fetch") return looksFetch();
      if (t.dataset.vdlPack != null) { LK.pack = t.dataset.vdlPack; return looksPaint(); }
      if (t.dataset.vdlId) {
        var s = +back.querySelector(".vdl-range").value / 100;
        lookSet(state.take.name, t.dataset.vdlId, t.dataset.vdlName, s);
        Array.prototype.forEach.call(back.querySelectorAll(".vdl-tile"), function (x) { var on = x === t; x.classList.toggle("is-on", on); x.setAttribute("aria-selected", on); });
      }
    });
    back.querySelector(".vdl-q").addEventListener("input", function () { LK.q = this.value.trim().toLowerCase(); looksPaint(); });
    var timer = null;
    back.querySelector(".vdl-range").addEventListener("input", function () {
      var s = +this.value / 100, l = looksAll()[state.take.name];
      back.querySelector(".vdl-sv").textContent = Math.round(s * 100) + " %";
      if (l && l.id) lookSet(state.take.name, l.id, l.name, s);
      clearTimeout(timer); timer = setTimeout(looksPaint, 350);   // the pictures again at the new strength, once the hand stops
    });
    Array.prototype.forEach.call(back.querySelectorAll(".vdl-film"), function (r) {   // HERESY 2017: the film, kept as the hand moves
      r.addEventListener("input", function () {
        this.nextElementSibling.textContent = this.value + " %";
        var fv = function (k) { return +back.querySelector('.vdl-film[data-film="' + k + '"]').value / 100; };
        filmSet(state.take.name, fv("g"), fv("v"), fv("h"), fv("j"));
      });
    });
    Array.prototype.forEach.call(back.querySelectorAll(".vdl-prim"), function (r) {   // HERESY 2250: the primaries, kept as the hand moves
      r.addEventListener("input", function () {
        this.nextElementSibling.textContent = this.value;
        var p = {};
        PRIM.forEach(function (k) { p[k] = +back.querySelector('.vdl-prim[data-prim="' + k + '"]').value / 100; });
        primSet(state.take.name, p);
      });
    });
    RuachEsc.on(back, looksClose);
    getShelf(false);
    back.querySelector(".vdl-q").focus();
  }
  function getShelf(again) {
    if (LK.shelf && !again) return looksPaint();
    api("/luts").then(function (d) { LK.shelf = d; looksPaint(); },   // HERESY 3463: an error said, not painted as an empty shelf
      function (e) { var g = $("vdLooks") && $("vdLooks").querySelector(".vdl-grid"); if (g) g.innerHTML = '<p class="vdl-wait is-bad">' + esc(e.message) + "</p>"; });
  }
  function looksPaint() {
    var box = $("vdLooks"), d = LK.shelf;
    if (!box || !d || !state.take) return;
    var packs = d.packs || [], cur = lookOf(state.take.name), s = +box.querySelector(".vdl-range").value / 100;
    box.querySelector(".vdl-packs").innerHTML = [{ id: "", name: "All" }].concat(packs.filter(function (p) { return p.present; })).map(function (p) {
      return '<button type="button" class="mx-ms vdl-pack' + (LK.pack === p.id ? " is-on" : "") + '" data-vdl-pack="' + esc(p.id) + '">' + esc(tr(p.name)) + "</button>"; }).join("");
    var list = (d.luts || []).filter(function (x) { return (!LK.pack || x.pack === LK.pack) && (!LK.q || (x.name + " " + x.group).toLowerCase().indexOf(LK.q) >= 0); });
    var pic = function (id) { return "/lab/luts/preview?id=" + encodeURIComponent(id) + "&name=" + encodeURIComponent(state.take.name) + "&s=" + s.toFixed(2); };
    var tile = function (id, name, meta) {
      var on = cur.id === id;
      return '<button type="button" class="vdl-tile' + (on ? " is-on" : "") + '" role="option" aria-selected="' + on + '" data-vdl-id="' + esc(id) + '" data-vdl-name="' + esc(name) + '">' +
        '<img loading="lazy" alt="" src="' + pic(id) + '" /><span class="vdl-name" translate="no">' + esc(name) + "</span>" + (meta ? '<span class="vdl-meta">' + esc(meta) + "</span>" : "") + "</button>";
    };
    box.querySelector(".vdl-grid").innerHTML = (LK.q ? "" : tile("none", tr("As it is"), "")) + (list.length ? list.map(function (x) {
      return tile(x.id, x.name, x.group && x.pack !== "ruach" ? x.group : ""); }).join("") : '<p class="vdl-wait">' + esc(tr("No look with these words")) + "</p>");
    var film = packs.filter(function (p) { return p.id === "rawtherapee"; })[0], f = d.fetch || {};
    box.querySelector(".vdl-about").textContent = tr("Lay your own .cube or HaldCLUT .png in user/luts/ (a folder a pack)");
    var fe = box.querySelector(".vdl-fetch");
    if (film && !film.present) {
      if (f.state === "running") {
        fe.innerHTML = '<span class="row-hint">' + esc(tr("Downloading the film looks… {0} %").replace("{0}", Math.round(100 * (f.done || 0) / (f.total || 1)))) + "</span>";
        setTimeout(function () { getShelf(true); }, 2000);
      } else {
        fe.innerHTML = (f.state === "failed" ? '<span class="row-hint is-bad">' + esc(tr("The film looks did not come: {0}").replace("{0}", f.error || "")) + "</span> " : "") +
          '<button type="button" class="btn ghost small" data-vdl="fetch" data-tip="' + esc(tr("{0} MB, CC BY-SA 4.0: film stocks by Pat David, Pavlov Dmitry and Michael Ezra (RawTherapee Film Simulation Collection)").replace("{0}", Math.round((film.bytes || 0) / 1e6))) + '">' +
          esc(tr("Download the film looks")) + "</button>";
      }
    } else fe.innerHTML = "";
  }
  function looksFetch() {
    api("/luts/fetch", {}).then(function () { getShelf(true); }, function (e) { say(e.message, true); getShelf(true); });   // HERESY 3463: a refusal said
  }
  // HERESY 3475 (Viktor 19.12.2026: a good, handsome video out of the box): the words' designed look, chosen per clip and kept in its plan: the title
  // card, the sung line, the lower third, a section's marker and the end card drawn alike (lab/video_looks.py). The window: a still of each look over
  // this clip's own picture, drawn by the renderer itself, any of the five parts in sight; which parts the titles show; whether the words can be lit
  var TLK = { d: null, part: "card", n: 0 };
  var TLK_NAME = { card: "Title card", line: "Sung line", lower: "Lower third", marker: "Section marker", end: "End card" };
  function tlkOf() { return (state.plan && state.plan.titles_look) || ""; }
  function tlkParts() { var p = state.plan; return (p && p.titles_parts) || ["card", "end"]; }
  function tlkName(id) { var l = ((TLK.d && TLK.d.looks) || []).filter(function (x) { return x.id === id; })[0]; return l ? l.name : id.charAt(0).toUpperCase() + id.slice(1); }
  function tlkPaint() {                                   // the button by the titles' template, which the plain titles alone use
    var b = $("vdTitleLook"), s = $("vdClipTitleStyle"), id = tlkOf();
    if (!b) return;
    b.textContent = tr("Look of the words: {0}").replace("{0}", id ? tr(tlkName(id)) : tr("plain"));
    b.setAttribute("aria-pressed", id ? "true" : "false");
    b.disabled = !(state.plan && state.plan.exists);
    if (s && s.disabled !== !!id) { s.disabled = !!id; if (window.HeresyChoices && window.HeresyChoices.refresh) window.HeresyChoices.refresh(s); }
  }
  function tlkClose() { var b = $("vdTitleLooks"); if (b) b.remove(); }
  function tlkTimed() {                                   // how many sung lines Whisper timed by the word
    var rows = tlRows();
    if (!rows && TRK.asked !== state.take.name) return "";
    if (!rows) return tr("This take has no timing yet: make the plan or the lyrics' timing first, and the sung lines show");
    var n = rows.filter(function (x) { return !x.guessed && (x.tt || []).some(function (y) { return !!y; }); }).length;
    return n ? tr("Word by word: {0} of {1} sung lines have the words' own times; the others show whole").replace("{0}", n).replace("{1}", rows.length)
      : tr("Whisper timed no word of this take: the sung lines show whole, not word by word");
  }
  function tlkSave(body) {
    var t = state.take;
    return settled().then(function () { return api("/video/save", Object.assign({ name: t.name }, body)); }).then(function (q) {
      if (state.take !== t) return;
      state.plan = q; paint(); tlkPaint(); tlkDraw();
    }).catch(function (e) { say(e.message, true); });
  }
  function tlkOpen() {
    if (!state.take || !state.plan || !state.plan.exists) return say(tr("No plan yet"), true);
    tlkClose();
    var back = document.createElement("div");
    back.className = "vdl-back"; back.id = "vdTitleLooks";
    back.innerHTML = '<div class="vdl-box" role="dialog" aria-modal="true" aria-label="' + esc(tr("The look of the words")) + '"><div class="vdl-head"><b class="vdl-title">' + esc(tr("The look of the words")) + "</b>" +
      '<span class="vdl-packs" role="group" data-tlk="parts" aria-label="' + esc(tr("The part in sight")) + '"></span>' +
      '<button type="button" class="btn ghost small vdl-x" data-tlkx aria-label="' + esc(tr("Close")) + '" data-tip="' + esc(tr("Close")) + '">×</button></div>' +
      '<div class="vdl-grid tlk-grid" role="listbox"></div>' +
      '<div class="vdl-foot"><span class="label">' + esc(tr("On the clip")) + '</span><span class="vdl-packs" role="group" data-tlk="shown"></span><span class="vdl-about row-hint"></span></div></div>';
    document.body.appendChild(back);
    back.addEventListener("click", function (e) {
      var b = e.target.closest && e.target.closest("button");
      if (e.target === back || (b && b.hasAttribute("data-tlkx"))) return tlkClose();
      if (!b) return;
      if (b.dataset.tlkPart) { TLK.part = b.dataset.tlkPart; return tlkDraw(); }
      if (b.dataset.tlkOn) {
        var k = b.dataset.tlkOn;
        if (k === "line") { $("vdClipLyrics").click(); return tlkDraw(); }
        if (!state.clipTitles) $("vdClipTitles").click();
        var now = tlkParts().slice(), at = now.indexOf(k);
        if (at >= 0) now.splice(at, 1); else now.push(k);
        return tlkSave({ titles_parts: now });
      }
      if (b.dataset.tlkId && !state.clipTitles && !state.clipLyrics) $("vdClipTitles").click();   // a look chosen is a look seen
      if (b.dataset.tlkId != null) tlkSave({ titles_look: b.dataset.tlkId });
    });
    RuachEsc.on(back, tlkClose);
    tlkDraw();
    settled().then(function () { return TLK.d || api("/video/title-looks"); }).then(function (d) { TLK.d = d; TLK.n++; tlkDraw(); tlkPaint(); },
      function (e) { var g = back.querySelector(".tlk-grid"); if (g) g.innerHTML = '<p class="vdl-wait is-bad">' + esc(e.message) + "</p>"; });
  }
  function tlkDraw() {
    var box = $("vdTitleLooks"), d = TLK.d, t = state.take;
    if (!box || !t) return;
    var tab = function (attr, k, on, off) { return '<button type="button" class="mx-ms vdl-pack' + (on ? " is-on" : "") + '" ' + attr + '="' + k + '" aria-pressed="' + on + '"' + (off ? " disabled" : "") + ">" + esc(tr(TLK_NAME[k])) + "</button>"; };
    var cur = tlkOf(), shown = tlkParts(), all = ["card", "line", "lower", "marker", "end"];
    box.querySelector('[data-tlk="parts"]').innerHTML = all.map(function (k) { return tab("data-tlk-part", k, TLK.part === k); }).join("");
    box.querySelector('[data-tlk="shown"]').innerHTML = all.map(function (k) { return tab("data-tlk-on", k, k === "line" ? !!state.clipLyrics : !!state.clipTitles && shown.indexOf(k) >= 0, !cur && k !== "line"); }).join("");
    box.querySelector(".vdl-about").textContent = tlkTimed();
    var g = box.querySelector(".tlk-grid"), p = state.plan, sh = clipShape();
    if (!d) { g.innerHTML = window.HeresyWait ? window.HeresyWait.panel(tr("Reading the looks…")) : ""; return; }
    var key = [TLK.n, p.clip_title, p.author, p.verse, p.credits, p.font_titles, p.font_lyrics].join("|"), h = 0;
    for (var i = 0; i < key.length; i++) h = (h * 31 + key.charCodeAt(i)) | 0;   // what the stills say: another title, another address
    g.dataset.shape = sh;
    g.innerHTML = [{ id: "", name: "plain" }].concat(d.looks).map(function (x) {
      var on = cur === x.id, pic = x.id ? '<img loading="lazy" alt="" src="/lab/video/title-look.jpg?name=' + encodeURIComponent(t.name) + "&id=" + x.id + "&part=" + TLK.part + "&shape=" + encodeURIComponent(sh) + "&k=" + h + '" />' :
        '<span class="tlk-plain">' + esc(tr("White letters with a dark edge, as before")) + "</span>";
      return '<button type="button" class="vdl-tile' + (on ? " is-on" : "") + '" role="option" aria-selected="' + on + '" data-tlk-id="' + x.id + '">' + pic + '<span class="vdl-name">' + esc(tr(x.name)) + "</span></button>";
    }).join("");
  }
  // HERESY 3513: Stop for the film being cut, the clip or the reel (a clip had none: eighteen minutes to wait out); what stood there before stays
  function filmStop() {
    var t = state.take;
    if (!t) return;
    api("/video/clip-stop", Object.assign({ name: t.name }, state.reel === "running" ? { reel: true } : state.clipRun || { shape: clipShape(), draft: !!state.clipDraft }))
      .then(function () { say(tr("stopping…")); }).catch(function (e) { say(e.message, true); });
  }
  function clipMake() {
    var t = state.take;
    if (!t) return;
    state.clip = "running"; state.clipRun = { shape: clipShape(), draft: !!state.clipDraft }; paint(); say(tr("the clip: {0} %").replace("{0}", 0));
    settled().then(function () { return api("/video/clip", clipBody(t)); }).then(function () { setTimeout(clipLoad, 1200); })
      .catch(function (e) { state.clip = ""; paint(); say(e.message, true); });
  }
  function clipBody(t) {                                  // HERESY 3514: the clip as the room's pickers stand, for «Clip» and for «Film it for me»
    var labels = {};
    SCENE.forEach(function (k) { labels[k] = tr(LABEL[k]); });   // a shot with nothing to show, in a take with no cover, shows its scene
    var lyr = !!state.clipLyrics, btw = $("vdClipBetween") ? $("vdClipBetween").value : "cut";   // HERESY 1916
    var more = { every: clipVal("vdClipEvery", "sections") === "every", reframe: clipVal("vdClipReframe", "hand"), draft: !!state.clipDraft, title_style: clipVal("vdClipTitleStyle", "centre"),   // HERESY 2243–2246
                 words: clipVal("vdClipWords", "lines") === "words", match: clipVal("vdClipMatch", "none") === "cur" ? (state.cur || 0) : null,   // HERESY 2248, 2249
                 upscale: clipVal("vdClipUp", "lanczos") };   // HERESY 2356: Lanczos unless SeedVR2 is chosen
    return Object.assign({ name: t.name, labels: labels, lyrics: lyr, between: btw, shape: clipShape(), titles: !!state.clipTitles, look: lookSent(t.name) }, more);
  }
  // HERESY 3514: a plan with a shape of its own opens with the clip's list on it, for that plan alone; one without keeps this browser's choice
  function ownShape(p) { return (p && (p.format || (p.film && p.film.scope === "song" ? "16:9" : ""))) || ""; }   // a wide film has no format of its own: 16:9 is none
  function shapeFit(p) {
    var s = $("vdClipShape"), k = p.name + "|" + ownShape(p), kept = "";
    if (!s || state.shapeOf === k) return;
    state.shapeOf = k;
    try { kept = localStorage.getItem("yue2.vdClipShape") || ""; } catch (e) { /* private window */ }
    var want = ownShape(p) || kept || "16:9";
    if (s.value === want) return;
    s.value = want;
    if (window.HeresyChoices && window.HeresyChoices.refresh) window.HeresyChoices.refresh(s);
    clipLoad();
  }
  // HERESY 2325: the look's setting as a shot's prompt carries it: one place, as written; several one after another («…, then …, and finally …», or
  // parts split by «;»): left out, the shot's own words saying where (a look written before 2325 made 2512 paint diptychs of its three places)
  function settingLine(s, places) {
    s = String(s || "").trim();
    if (!s) return "";
    if (places !== "one") return "Setting: " + s;         // HERESY 2356: slices: the places as written, several in a frame as he likes them
    return /;|\b(?:and then|then|later|finally|afterwards|followed by)\b/i.test(s) ? "" : "Setting: " + s;
  }
  // HERESY 2356 (the diagnosis of «Буратино», 10.11.2026: the plan's line said «sharp wooden nose… puppet», the hero's picture «a long sharp wooden
  // nose… boy»; «long» was in none of H3's forty prompts and its nose went button): the hero picture's own words, one fixed line in every prompt
  // (2.1's, 2512's and H3's): the part of the look's characters that names him replaced by them, else set before them
  function charLine(c) {
    var chars = String((c.look || {}).characters || "").trim(), words = String(c.hero_words || "").trim();
    if (!words || !(state.plan && state.plan.hero)) return chars;
    if (chars.toLowerCase().indexOf(words.toLowerCase()) >= 0) return chars;   // HERESY 3458: his words already the look's characters (a first part past four words): once, not twice
    var first = words.split(",")[0].trim(), name = first.split(/\s+/).length <= 4 ? first.toLowerCase() : "";
    var parts = chars.split(";").map(function (x) { return x.trim(); }).filter(Boolean);
    for (var k = 0; name && k < parts.length; k++) if (parts[k].toLowerCase().indexOf(name) >= 0) { parts[k] = words; return parts.join("; "); }
    return [words].concat(parts).join("; ");
  }
  // HERESY 1830: a shot as a video model reads it: its scene, then the clip's look, then its length (the fields as they stand, saved or not)
  function promptOf(i) {
    var c = collect(), s = state.plan.shots[i], sc = c.scenes[i] || {}, L = c.look, out = [];
    if (sc.shot) out.push(sc.shot);
    if (sc.camera) out.push("Camera: " + sc.camera);
    if (sc.motion) out.push("Motion: " + sc.motion);
    if (sc.light) out.push("Light and colour: " + sc.light);
    var who = charLine(c), where = settingLine(L.setting, c.places);   // HERESY 2356: the hero's own words; 2325, 2356: the places
    if (who) out.push("Characters: " + who);
    if (where) out.push(where);
    if (L.palette) out.push("Palette: " + L.palette);
    if (L.notes) out.push("Notes: " + L.notes);
    out.push("Length: " + (s.t1 - s.t0).toFixed(1) + " s");
    return out.join("\n");
  }
  // HERESY 1839: a shot as a picture model reads it: what is seen, who and where, the framing, the light and colours (no motion, no length)
  function picturePromptOf(i) {
    var c = collect(), sc = c.scenes[i] || {}, L = c.look, out = [];
    var who = charLine(c), where = settingLine(L.setting, c.places);   // HERESY 2356
    if (sc.shot) out.push(sc.shot);
    if (who) out.push(who);
    if (where) out.push(where);
    if (sc.camera) out.push("Framing: " + sc.camera);
    if (sc.light) out.push("Light and colour: " + sc.light);
    if (L.palette) out.push("Palette: " + L.palette);
    out.push(c.places === "one" ? "One single still frame of a music video: one scene, one place, no text." : "A still frame of a music video, no text.");   // HERESY 2325; 2356: slices as before it
    return out.join("\n");
  }
  function toArtist(i) {
    if (!state.plan || !state.plan.shots[i] || !window.HeresyArtist || !window.HeresyArtist.form) return;
    var f = state.plan.format || "16:9";                  // HERESY 3514
    window.HeresyArtist.form(picturePromptOf(i), f, tr(f === "16:9" ? "In the form: shot {0}'s picture, wide. Once drawn, give it to the shot from its slot in the Videographer"
      : "In the form: shot {0}'s picture, in the clip's shape. Once drawn, give it to the shot from its slot in the Videographer").replace("{0}", i + 1));
    var tab = document.querySelector('.topbar [data-tab="artist"]');
    if (tab) tab.click();
  }
  function play(i) {
    var s = state.plan && state.plan.shots[i];
    if (s && state.take && window.ruachSeekTake) window.ruachSeekTake(state.take, s.t0);
  }
  function copyPrompt(i) {
    if (!state.plan || !state.plan.shots[i] || !window.ruachCopyText) return;
    window.ruachCopyText(promptOf(i)).then(function () { say(tr("shot {0}: its prompt is copied").replace("{0}", i + 1)); }, function (e) { say(e.message, true); });
  }
  // HERESY 1830: the strip follows the player on this take: a line where it stands, its shot lit there and in the list, the list scrolled to it
  // while it plays unless a scene is being written. A number given is a time to show (the checks)
  var nowAt = -2;
  function follow(at) {
    var p = state.plan, head = $("vdNow"), a = $("audio"), pt = window.ruachPlayerTake ? window.ruachPlayerTake() : null;
    if (!head || !p || !p.exists) return;
    var test = typeof at === "number", t = test ? at : (a ? a.currentTime || 0 : 0), i = -1;
    var on = test || !!(a && pt && state.take && pt.name === state.take.name && a.getAttribute("src"));
    if (on) for (var k = 0; k < p.shots.length; k++) if (t >= p.shots[k].t0 && t < p.shots[k].t1) { i = k; break; }
    var b = i >= 0 ? document.querySelector('#vdStrip [data-vdgo="' + i + '"]') : null;
    head.hidden = !b;
    if (b) head.style.left = (b.offsetLeft + Math.min(1, (t - p.shots[i].t0) / Math.max(0.01, p.shots[i].t1 - p.shots[i].t0)) * b.offsetWidth).toFixed(1) + "px";
    if (i === nowAt) return;
    nowAt = i;
    Array.prototype.forEach.call(document.querySelectorAll("#vdStrip .is-now, #vdShots .is-now"), function (el) { el.classList.remove("is-now"); });
    var card = i >= 0 ? $("vdShot" + i) : null;
    if (b) b.classList.add("is-now");
    if (!card) return;
    card.classList.add("is-now");
    if (!test && a && !a.paused && !$("vdShots").contains(document.activeElement) && document.body.dataset.tab === "video") shotCur(i);   // HERESY 1940: its tab, no scrolling
  }
  // HERESY 1860 (Viktor 29.10.2026: «Плеер сейчас обычный браузерный. Прикрути удобный в YT стиле»): the animatic's and the clip's player in the manner
  // of YouTube: a big ▶ while it stands, the bar with what has come and the shots as its chapters, the time and the shot's words under the pointer, the
  // shot before and after, the sound, the speed, the theatre and the full screen; YouTube's keys on it; the bar fades while it plays and the pointer rests
  var VPI = {
    play: '<path d="M8 5.5v13l10.5-6.5z"/>',
    pause: '<path d="M7 5h3.6v14H7zM13.4 5H17v14h-3.6z"/>',
    prev: '<path d="M6 6h2v12H6zM9.5 12L18 6v12z"/>',
    next: '<path d="M16 6h2v12h-2zM6 6l8.5 6L6 18z"/>',
    vol: '<path d="M4 9.5h3.5L12 5.5v13l-4.5-4H4z"/><path d="M15 9a4 4 0 0 1 0 6M17.5 6.5a7.5 7.5 0 0 1 0 11" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/>',
    mute: '<path d="M4 9.5h3.5L12 5.5v13l-4.5-4H4z"/><path d="M15.5 9.5l5 5M20.5 9.5l-5 5" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/>',
    theatre: '<rect x="3" y="7" width="18" height="10" rx="1.5" fill="none" stroke="currentColor" stroke-width="1.8"/>',
    full: '<path d="M4 9V4h5M15 4h5v5M20 15v5h-5M9 20H4v-5" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>',
    unfull: '<path d="M9 4v5H4M20 9h-5V4M15 20v-5h5M4 15h5v5" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>'
  };
  // HERESY 2873: ▶ ⏸ ⏮ ⏭ the player bar's own (heresy-icons.js), its sound and screen buttons its own
  function vpSvg(k) { var H = window.HeresyIcons; if (H && H.paths && H.paths(k) && /^(play|pause|prev|next)$/.test(k)) return H.ui(k); return '<svg viewBox="0 0 24 24" aria-hidden="true">' + VPI[k] + "</svg>"; }
  function vpBtn(k, label) { return '<button type="button" class="vp-btn" data-vp="' + k + '" aria-label="' + esc(tr(label)) + '" data-tip="' + esc(tr(label)) + '">' + vpSvg(k) + "</button>"; }
  function vpClock(t) { t = Math.max(0, Math.floor(t || 0)); var m = Math.floor(t / 60), s = t % 60; return m + ":" + (s < 10 ? "0" : "") + s; }
  function vpShots() { var p = state.plan; return p && p.exists && p.shots ? p.shots : []; }
  function vpShotAt(t, of) {                              // HERESY 3513: of: a player's own shots (the reel's, in its time)
    var sh = of || vpShots();
    for (var i = 0; i < sh.length; i++) if (t >= sh[i].t0 && t < sh[i].t1) return i;
    return sh.length && t >= sh[sh.length - 1].t1 ? sh.length - 1 : -1;
  }
  function vpTheatre(on) {                                // HERESY 2392: the theatre, the left viewer over the whole width (the program's half given to it)
    var f = $("vdMonitors");
    if (!f) return;
    f.classList.toggle("is-theatre", on);
    try { if (on) localStorage.setItem("yue2.vdTheatre", "1"); else localStorage.removeItem("yue2.vdTheatre"); } catch (e) { /* private window */ }
    Array.prototype.forEach.call(f.querySelectorAll(".vp"), function (b) { if (b._vp) b._vp.paint(); });
  }
  // HERESY 2890 (the UIX audit of 13.11, №77: a shot's card showed the browser's own <video controls>, ▶ 0:00, ⛶ and ⋮, a look not the Studio's):
  // mini, the card's own small player: ▶ and the time, the rail, the sound and the full screen; no shots as chapters (the card is one shot), no
  // theatre, no speed. The box takes the video's place and its class (vd-shotvid), so the card's grid holds it as it held the video
  function vpAttach(v, mini) {
    if (!v || v.dataset.vp) return;
    v.dataset.vp = "1"; v.removeAttribute("controls");
    var box = document.createElement("div");
    box.className = "vp is-paused" + (mini ? " is-mini vd-shotvid" : ""); box.tabIndex = 0;
    if (mini) { v.classList.remove("vd-shotvid"); v.classList.add("vd-shotvid-v"); if (v.dataset.tip) { box.dataset.tip = v.dataset.tip; v.removeAttribute("data-tip"); } }
    v.parentNode.insertBefore(box, v); box.appendChild(v);
    box.insertAdjacentHTML("beforeend",
      '<button type="button" class="vp-big" data-vp="play" aria-label="' + esc(tr("Play")) + '">' + vpSvg("play") + "</button>" +
      '<div class="vp-ctl"><div class="vp-rail"><div class="vp-chaps"></div><i class="vp-buf"></i><i class="vp-done"></i><i class="vp-knob"></i>' +
        '<span class="vp-tip"><b class="mono"></b><span translate="no"></span></span></div>' +
      '<div class="vp-row">' + vpBtn("play", "Play (k)") + vpBtn("prev", "The shot before (Shift+P)") + vpBtn("next", "The shot after (Shift+N)") +
        '<span class="vp-vol">' + vpBtn("vol", "Mute (m)") + '<input type="range" class="vp-volr" min="0" max="1" step="0.05" aria-label="' + esc(tr("Volume")) + '"></span>' +
        '<span class="vp-time mono"></span><span class="vp-chap" translate="no"></span><span class="vp-gap"></span>' +
        '<button type="button" class="vp-btn vp-rate mono" data-vp="rate" aria-label="' + esc(tr("Speed")) + '" data-tip="' + esc(tr("Speed")) + '">1×</button>' +
        vpBtn("theatre", "Theatre (t)") + vpBtn("full", "Full screen (f)") + "</div></div>");
    var q = function (s) { return box.querySelector(s); }, rail = q(".vp-rail"), idle = 0, drag = false;
    var label = function (b, text) { b.setAttribute("aria-label", tr(text)); b.dataset.tip = tr(text); };
    var shotsOf = function () { return v.vpShots ? v.vpShots() : vpShots(); }, num = function (s, i) { return (s.i != null ? s.i : i) + 1; };   // HERESY 3513
    function paint() {
      var d = isFinite(v.duration) ? v.duration : 0, t = v.currentTime || 0, f = d ? Math.min(1, t / d) : 0, pb = q('.vp-row [data-vp="play"]');
      box.classList.toggle("is-paused", v.paused);
      pb.innerHTML = vpSvg(v.paused ? "play" : "pause"); label(pb, v.paused ? "Play (k)" : "Pause (k)");
      q(".vp-done").style.width = (100 * f).toFixed(3) + "%"; q(".vp-knob").style.left = (100 * f).toFixed(3) + "%";
      var got = 0;
      for (var i = 0; i < v.buffered.length; i++) if (v.buffered.start(i) <= t + 0.5) got = Math.max(got, v.buffered.end(i));
      q(".vp-buf").style.width = (d ? Math.min(100, 100 * got / d) : 0).toFixed(3) + "%";
      q(".vp-time").textContent = vpClock(t) + " / " + vpClock(d);
      var at = mini ? -1 : vpShotAt(t, shotsOf()), sh = shotsOf()[at];
      q(".vp-chap").textContent = sh ? "· " + num(sh, at) + " · " + (sh.section || "") + (sh.words ? " · " + sh.words : "") : "";
      var hush = v.muted || v.volume === 0, vb = q('[data-vp="vol"]');
      vb.innerHTML = vpSvg(hush ? "mute" : "vol"); label(vb, hush ? "Unmute (m)" : "Mute (m)");
      if (document.activeElement !== q(".vp-volr")) q(".vp-volr").value = hush ? 0 : v.volume;
      q('[data-vp="rate"]').textContent = (v.playbackRate || 1) + "×";
      var fs = document.fullscreenElement === box, fb = q('[data-vp="full"]'), films = box.closest(".vd-monitors"), th = !!(films && films.classList.contains("is-theatre"));
      fb.innerHTML = vpSvg(fs ? "unfull" : "full"); label(fb, fs ? "Exit full screen (f)" : "Full screen (f)");
      label(q('[data-vp="theatre"]'), th ? "Default view (t)" : "Theatre (t)");
    }
    function chaps() {
      var d = isFinite(v.duration) ? v.duration : 0, sh = mini ? [] : shotsOf();
      q(".vp-chaps").innerHTML = d && sh.length > 1 ? sh.slice(1).map(function (s) { return '<i style="left:' + (100 * s.t0 / d).toFixed(3) + '%"></i>'; }).join("") : "";
    }
    function seek(t) { var d = isFinite(v.duration) ? v.duration : 0; if (d) v.currentTime = Math.max(0, Math.min(d - 0.05, t)); paint(); }
    function shot(dir) {
      var sh = shotsOf(), at = vpShotAt(v.currentTime, sh);
      if (!sh.length) return seek(v.currentTime + dir * 10);
      if (dir < 0 && at >= 0 && v.currentTime - sh[at].t0 > 2) return seek(sh[at].t0);   // as YouTube: back to this shot's start first
      seek(sh[Math.max(0, Math.min(sh.length - 1, at + dir))].t0 + 0.01);
    }
    function toggle() { if (v.paused) v.play().catch(function () {}); else v.pause(); }
    function wake() {
      box.classList.add("is-awake"); clearTimeout(idle);
      idle = setTimeout(function () { if (!v.paused && !drag) box.classList.remove("is-awake"); }, 2500);
    }
    function full() { if (document.fullscreenElement === box) document.exitFullscreen().catch(function () {}); else if (box.requestFullscreen) box.requestFullscreen().catch(function () {}); }
    function rate() {
      var rates = [0.25, 0.5, 0.75, 1, 1.25, 1.5, 1.75, 2], now = v.playbackRate || 1;
      if (document.fullscreenElement || !window.HeresyMenu) { v.playbackRate = rates[(rates.indexOf(now) + 1) % rates.length] || 1; return; }   // no menu over a full screen: the next speed
      var b = q('[data-vp="rate"]').getBoundingClientRect();
      window.HeresyMenu.open(b.left, b.top, rates.map(function (r) {
        return { label: r === 1 ? "Normal" : r + "×", raw: r !== 1, checked: r === now, action: function () { v.playbackRate = r; } };
      }));
    }
    function at(e) { var r = rail.getBoundingClientRect(); return Math.max(0, Math.min(1, (e.clientX - r.left) / (r.width || 1))); }
    ["play", "pause", "timeupdate", "progress", "volumechange", "ratechange", "seeked", "emptied", "loadedmetadata", "durationchange"].forEach(function (n) {
      v.addEventListener(n, function () { if (n === "loadedmetadata" || n === "durationchange" || n === "emptied") chaps(); paint(); if (n === "play") wake(); });
    });
    v.addEventListener("click", toggle);
    v.addEventListener("dblclick", full);
    if (mini) box.addEventListener("fullscreenchange", paint); else document.addEventListener("fullscreenchange", paint);   // 2890: a card's player, drawn anew with its card, leaves no listener on the page
    box.addEventListener("mousemove", wake);
    box.addEventListener("mouseleave", function () { if (!v.paused && !drag) box.classList.remove("is-awake"); });
    box.addEventListener("click", function (e) {
      var b = e.target.closest("[data-vp]");
      if (!b || !box.contains(b)) return;
      var k = b.dataset.vp;
      if (k === "play") toggle();
      else if (k === "prev") shot(-1);
      else if (k === "next") shot(1);
      else if (k === "vol") { v.muted = !v.muted; if (!v.muted && !v.volume) v.volume = 1; }
      else if (k === "rate") rate();
      else if (k === "theatre") vpTheatre(!(box.closest(".vd-monitors") || { classList: { contains: function () { return true; } } }).classList.contains("is-theatre"));
      else if (k === "full") full();
    });
    q(".vp-volr").addEventListener("input", function () { v.volume = +this.value; v.muted = +this.value === 0; });
    rail.addEventListener("pointerdown", function (e) { drag = true; box.classList.add("is-dragging"); try { rail.setPointerCapture(e.pointerId); } catch (x) { /* gone */ } seek(at(e) * (v.duration || 0)); });
    rail.addEventListener("pointermove", function (e) {
      var d = isFinite(v.duration) ? v.duration : 0, t = at(e) * d, i = mini ? -1 : vpShotAt(t, shotsOf()), sh = shotsOf()[i], tip = q(".vp-tip"), r = rail.getBoundingClientRect();
      tip.querySelector("b").textContent = vpClock(t);
      tip.querySelector("span").textContent = sh ? num(sh, i) + " · " + (sh.words || sh.section || "") : "";
      tip.style.left = Math.max(60, Math.min(r.width - 60, at(e) * r.width)) + "px";
      if (drag) seek(t);
    });
    rail.addEventListener("pointerup", function () { drag = false; box.classList.remove("is-dragging"); wake(); });
    box.addEventListener("keydown", function (e) {
      if (e.ctrlKey || e.altKey || e.metaKey) return;
      var k = e.key, d = isFinite(v.duration) ? v.duration : 0, done = true;
      if (e.target.classList && e.target.classList.contains("vp-volr") && /^Arrow/.test(k)) return;   // the slider's own arrows
      if (k === " " || k === "k" || k === "K") toggle();
      else if (k === "j" || k === "J") seek(v.currentTime - 10);
      else if (k === "l" || k === "L") seek(v.currentTime + 10);
      else if (k === "ArrowLeft") seek(v.currentTime - 5);
      else if (k === "ArrowRight") seek(v.currentTime + 5);
      else if (k === "ArrowUp") { v.muted = false; v.volume = Math.min(1, Math.round((v.volume + 0.05) * 100) / 100); }
      else if (k === "ArrowDown") v.volume = Math.max(0, Math.round((v.volume - 0.05) * 100) / 100);
      else if (k === "m" || k === "M") v.muted = !v.muted;
      else if (k === "f" || k === "F") full();
      else if ((k === "t" || k === "T") && !mini) vpTheatre(!(box.closest(".vd-monitors") && box.closest(".vd-monitors").classList.contains("is-theatre")));
      else if (k === "N" && e.shiftKey && !mini) shot(1);
      else if (k === "P" && e.shiftKey && !mini) shot(-1);
      else if (/^[0-9]$/.test(k)) seek(d * +k / 10);
      else if (k === "Home") seek(0);
      else if (k === "End") seek(d);
      else if ((k === "," || k === ".") && v.paused) seek(v.currentTime + (k === "." ? 1 : -1) / 24);
      else done = false;
      if (done) { e.preventDefault(); e.stopPropagation(); wake(); }
    });
    box._vp = { paint: paint, chaps: chaps };
    chaps(); paint();
  }
  function vpRefresh() { Array.prototype.forEach.call(document.querySelectorAll("#view-video .vp"), function (b) { if (b._vp) { b._vp.chaps(); b._vp.paint(); } }); }
  // HERESY 1861 (Viktor 29.10.2026: «схлопывающуюся правую колонку по примеру Тренера/Художника, но именно для видеоклипов, их компонентов и прочего, —
  // мини библиотеку. И распахивать на пол экрана, с тайлами»): every take with a plan on the right, its clip, its animatic and its shots' pictures;
  // folded to a strip as the Trainer's runs, or opened to half the screen as tiles (both remembered)
  var SIDE = { plans: [], filter: "all", q: "", timer: 0, wide: false, folded: true };   // HERESY 1940: folded at first, out under the pointer
  try { SIDE.wide = localStorage.getItem("yue2.vdSideWide") === "1"; SIDE.filter = localStorage.getItem("yue2.vdSideFilter") || "all"; } catch (e) { /* private window */ }
  function sideKeep(k, v) { try { if (v) localStorage.setItem(k, v); else localStorage.removeItem(k); } catch (e) { /* private window */ } }
  // HERESY 1940 («Колонку с клипами справа сделай автоскрывающейся и канвас стабильным»): the clips slide out over the room under the pointer and hide when it
  // leaves (a moment later; never while their search is typed in: then a click elsewhere hides them); the canvas keeps its width
  function sideShow(on) {
    clearTimeout(SIDE.show); clearTimeout(SIDE.hide);
    if (SIDE.folded === !on) return;
    SIDE.folded = !on; sidePaint();
    if (on) sideLoad();
  }
  // HERESY 2208 (the audit of 06.11.2026, item 16): a list the lab could not give is said so, never «No plans yet»; the plans shown before stay
  // (2221: under a line that says the read failed, so a kept list never passes for a fresh one)
  function sideLoad() { api("/video/plans").then(function (b) { SIDE.plans = b.plans || []; SIDE.err = ""; sidePaint(); }).catch(function (e) { SIDE.err = e.message || String(e); sidePaint(); }); }
  function sideSoon() { clearTimeout(SIDE.timer); SIDE.timer = setTimeout(function () { if (document.body.dataset.tab === "video") sideLoad(); }, 800); }
  function frameUrl(name, f) { return "/lab/video/frame?name=" + encodeURIComponent(name) + "&f=" + encodeURIComponent(f); }
  // HERESY 2139: a take's cover by its key, as the Librarian's (app.js HeresyArt.url: kept a year under it); a take /arts does not list yet, as it was
  function artOf(name) { return (window.HeresyArt && window.HeresyArt.url(name)) || "/lab/art?name=" + encodeURIComponent(name); }
  function sidePaint() {
    var lay = $("vdLayout"), list = $("vdSideList");
    if (!lay || !list) return;
    lay.classList.toggle("is-folded", SIDE.folded); lay.classList.toggle("is-wide", SIDE.wide && !SIDE.folded);
    var wl = tr(SIDE.wide ? "Back to a column" : "Half the screen, as tiles");
    $("vdWide").setAttribute("aria-pressed", SIDE.wide ? "true" : "false"); $("vdWide").dataset.tip = wl; $("vdWide").setAttribute("aria-label", wl);
    Array.prototype.forEach.call(document.querySelectorAll("#vdSideTabs [data-vdside]"), function (b) { b.setAttribute("aria-pressed", b.dataset.vdside === SIDE.filter ? "true" : "false"); });
    var words = SIDE.q.toLowerCase().split(/\s+/).filter(Boolean), cur = state.take && state.take.name;
    var plans = SIDE.plans.filter(function (p) { var hay = String(p.title || p.name).toLowerCase(); return words.every(function (w) { return hay.indexOf(w) >= 0; }); });
    if (SIDE.filter === "clips") plans = plans.filter(function (p) { return (p.clip && p.clip.exists) || (p.animatic && p.animatic.exists) || (p.reel && p.reel.exists); });
    var unknown = SIDE.err && !SIDE.plans.length;          // HERESY 2208: not 0 when the list could not be read
    // HERESY 2221: the plans kept from before a failed read stand under the failure's own line
    var stale = SIDE.err && SIDE.plans.length ? '<p class="row-hint vd-side-none">' + esc(tr("The plans could not be read: {0}").replace("{0}", SIDE.err)) + "</p>" : "";
    $("vdSideCount").textContent = unknown ? "\u2014" : String(plans.length); $("vdUnfoldCount").textContent = unknown ? "\u2014" : String(SIDE.plans.length);
    list.classList.toggle("is-tiles", SIDE.wide || SIDE.filter === "pics");
    if (SIDE.filter === "pics") {
      var pics = [];
      plans.forEach(function (p) { (p.frames || []).forEach(function (fr) { pics.push({ p: p, fr: fr }); }); });
      list.innerHTML = stale + (pics.length ? pics.map(function (x) {
        return '<button type="button" class="vd-tile is-pic" data-vdside-take="' + esc(x.p.name) + '" data-vdside-shot="' + x.fr.i + '" data-pic="' + esc(frameUrl(x.p.name, x.fr.f)) + '">' +
          '<img src="' + esc(frameUrl(x.p.name, x.fr.f)) + '" alt="" loading="lazy"><span class="vd-tile-name" translate="no">' + esc(x.p.title || x.p.name) + "</span>" +
          '<span class="vd-tile-sub mono">' + esc(tr("shot {0}").replace("{0}", x.fr.i + 1)) + "</span></button>";
      }).join("") : '<p class="row-hint vd-side-none">' + esc(unknown ? tr("The plans could not be read: {0}").replace("{0}", SIDE.err) : tr("No shot has a picture of its own yet")) + "</p>");
      return;
    }
    list.innerHTML = stale + (plans.length ? plans.map(function (p) {
      var fr = (p.frames || [])[0], img = fr ? frameUrl(p.name, fr.f) : artOf(p.name);
      var films = (p.clip && p.clip.exists ? '<button type="button" class="vd-film-btn" data-vdside-play="clip" data-tip="' + esc(tr("Play the clip")) + '">▶ ' + esc(tr("Clip")) + "</button>" : "") +
        (p.animatic && p.animatic.exists ? '<button type="button" class="vd-film-btn" data-vdside-play="animatic" data-tip="' + esc(tr("Play the animatic")) + '">▶ ' + esc(tr("Animatic")) + "</button>" : "");
      if (p.reel && p.reel.exists) films += '<button type="button" class="vd-film-btn" data-vdside-play="reel" data-tip="' + esc(tr("Play the reel")) + '">▶ ' + esc(tr("Reel")) + "</button>";   // HERESY 3513
      return '<div class="vd-tile' + (p.name === cur ? " is-on" : "") + '" data-vdside-take="' + esc(p.name) + '" role="button" tabindex="0">' +
        '<span class="vd-tile-pic"><img src="' + esc(img) + '" alt="" loading="lazy"></span>' +
        '<span class="vd-tile-name" translate="no">' + esc(p.title || p.name) + "</span>" +
        '<span class="vd-tile-sub mono">' + esc(tr("{0} shots · {1} written · {2} pictures").replace("{0}", p.shots || 0).replace("{1}", p.written || 0).replace("{2}", (p.frames || []).length)) + "</span>" +
        (films ? '<span class="vd-tile-films">' + films + "</span>" : "") + "</div>";
    }).join("") : '<p class="row-hint vd-side-none">' + esc(unknown ? tr("The plans could not be read: {0}").replace("{0}", SIDE.err) : tr(SIDE.plans.length ? "Nothing here for these words" : "No plans yet: find a take above and make its plan")) + "</p>");
  }
  function sideOpen(name, then) {
    if (!window.ruachOpenTake || !window.ruachFindTakeFull || !window.ruachFindTakeFull(name)) return say(tr("This take is not in the Studio's list"), true);
    window.ruachOpenTake(name);
    var t = window.ruachCurrentTake ? window.ruachCurrentTake() : null;
    if (t) window.HeresyVideo.take(t);
    sidePaint();
    if (!then) return;
    var n = 0, go = function () { if (then() || ++n > 40) return; setTimeout(go, 150); };
    setTimeout(go, 150);
  }
  // HERESY 2392 (Viktor 11.11.2026: «Клип» in the Clips tab played the clip but left it out of sight): the film asked for comes into the left viewer
  // (and, under 1600 px, the left viewer into sight) before it plays
  function sidePlay(kind) {                               // the room's own film, once it is the take's
    var v = $(FILMS[kind][1]), box = $(FILMS[kind][0]), src = v ? v.getAttribute("src") || "" : "";
    if (!v || !box || !box.dataset.has || !state.take || src.indexOf("name=" + encodeURIComponent(state.take.name) + "&") < 0) return false;
    srcShow(kind); monOne("src");
    var mon = $("vdMonSrc"); if (mon) mon.scrollIntoView({ behavior: "smooth", block: "nearest" });
    v.play().catch(function () {});
    return true;
  }
  function sideShot(i) { var el = $("vdShot" + i); if (!el) return false; el.scrollIntoView({ behavior: "smooth", block: "center" }); return true; }
  // HERESY 1864 (Viktor 29.10.2026: «Davinci Resolve стиль — это будет ахуй. Сразу предусмотри работу на двух мониторах»): the edit page. A program
  // monitor (the shot under the playhead: its picture, else the take's cover; its words; the timecode at 24 frames) beside the shot chosen; under
  // them the timeline: the ruler, the sections, V1 the shots, L1 their words, A1 the song's wave, the playhead. Resolve's tools and keys: A select,
  // B blade, Ctrl+B a cut at the playhead, an edit point dragged moves the cut, chosen and Delete joins the two, Ctrl+Z undoes (twenty steps, kept
  // by the lab); Space, J K L, ← → a frame (Shift: a second), ↑ ↓ the edit points, Home End, + − and Shift+Z the zoom, Ctrl and the wheel too.
  // «Program on another screen»: the monitor in a window of its own, on the other screen where the browser can place it
  var FPS = 24, TL = { pps: 0, fit: true, tool: "select", sel: -1, cut: -1, at: 0, peaks: null, peaksOf: "", win: null, mirror: "", drag: null, scrub: false };
  function tlTc(t) {
    t = Math.max(0, t || 0);
    var f = Math.floor(t * FPS + 1e-6), s = Math.floor(f / FPS), p2 = function (n) { return (n < 10 ? "0" : "") + n; };
    return p2(Math.floor(s / 3600)) + ":" + p2(Math.floor(s / 60) % 60) + ":" + p2(s % 60) + ":" + p2(f % FPS);
  }
  function tlShort(t) { var m = Math.floor(t / 60), s = Math.round(t - m * 60); return m + ":" + (s < 10 ? "0" : "") + s; }
  function tlShots() { var p = state.plan; return p && p.exists && p.shots ? p.shots : []; }
  function tlEnd() { var p = state.plan, sh = tlShots(); return (p && p.seconds) || (sh.length ? sh[sh.length - 1].t1 : 0); }
  function tlMine() { var au = $("audio"), pt = window.ruachPlayerTake ? window.ruachPlayerTake() : null; return !!(au && pt && state.take && pt.name === state.take.name && au.getAttribute("src")); }
  function tlNow() { return tlMine() ? $("audio").currentTime || 0 : TL.at; }
  function tlAt(t) { var sh = tlShots(); for (var i = 0; i < sh.length; i++) if (t >= sh[i].t0 && t < sh[i].t1) return i; return sh.length - 1; }
  function tlPps() {
    var box = $("tlScroll"), end = tlEnd();
    if (TL.fit || !TL.pps) TL.pps = end ? Math.max(2, ((box && box.clientWidth) || 800) - 4) / end : 10;
    return TL.pps;
  }
  function tlKind(sec) {
    var s = String(sec || "").toLowerCase();
    return /pre/.test(s) ? "pre" : /chorus|hook|refrain/.test(s) ? "chorus" : /verse/.test(s) ? "verse" : /bridge/.test(s) ? "bridge" :
      /intro/.test(s) ? "intro" : /outro|end/.test(s) ? "outro" : /instrumental|interlude|solo|break/.test(s) ? "inst" : "other";
  }
  function tlSeek(t) {
    t = Math.max(0, Math.min(tlEnd(), t)); TL.at = t;
    if (tlMine()) { try { $("audio").currentTime = t; } catch (e) { /* not seekable yet */ } }
    tlHead();
  }
  function tlZoom(pps) { TL.fit = false; TL.pps = Math.max(2, Math.min(512, pps)); if ($("tlZoom")) $("tlZoom").value = (Math.log(TL.pps) / Math.LN2).toFixed(1); tlPaint(); }
  function tlTool(k) {
    TL.tool = k;
    Array.prototype.forEach.call(document.querySelectorAll('#vdEdit [data-tlact="select"], #vdEdit [data-tlact="blade"]'), function (b) { b.setAttribute("aria-pressed", b.dataset.tlact === k ? "true" : "false"); });
    if ($("tl")) $("tl").classList.toggle("is-blade", k === "blade");
  }
  function tlPaint() {
    var box = $("vdEdit"), sh = tlShots();
    if (!box) return;
    box.hidden = !sh.length;
    if (!sh.length) return;
    if (TL.sel >= sh.length) TL.sel = -1;
    if (TL.cut >= sh.length - 1) TL.cut = -1;
    var pps = tlPps(), end = tlEnd(), W = Math.ceil(end * pps) + 2, px = function (t) { return (t * pps).toFixed(1) + "px"; };
    $("tlInner").style.width = W + "px";
    if (TL.fit && $("tlZoom")) $("tlZoom").value = (Math.log(pps) / Math.LN2).toFixed(1);
    var step = [1, 2, 5, 10, 15, 30, 60, 120].filter(function (s) { return s * pps >= 64; })[0] || 120, ticks = "";
    for (var t = 0; t <= end + 1e-6; t += step) ticks += '<span class="tl-tick mono" style="left:' + px(t) + '">' + tlShort(t) + "</span>";
    var rh = state.plan.rhythm, bt = rh && rh.beats ? rh.beats : [], bl = rh && rh.bars ? rh.bars : [];   // HERESY 2262: the beats and bars heard
    if (bt.length > 1 && (bt[bt.length - 1] - bt[0]) / (bt.length - 1) * pps >= 5) bt.forEach(function (b) { ticks += '<i class="tl-beat" style="left:' + px(b) + '"></i>'; });
    if (bl.length > 1 && (bl[1] - bl[0]) * pps >= 4) bl.forEach(function (b) { if (b <= end) ticks += '<i class="tl-barln" style="left:' + px(b) + '"></i>'; });
    $("tlRuler").innerHTML = ticks;
    var runs = [];
    sh.forEach(function (s) { var r = runs[runs.length - 1]; if (r && r.sec === (s.section || "")) r.t1 = s.t1; else runs.push({ sec: s.section || "", t0: s.t0, t1: s.t1 }); });
    $("tlMarks").innerHTML = runs.map(function (r) {
      return '<span class="tl-sec" data-sec="' + tlKind(r.sec) + '" style="left:' + px(r.t0) + ";width:" + ((r.t1 - r.t0) * pps).toFixed(1) + 'px" translate="no">' + esc(r.sec) + "</span>";
    }).join("");
    $("tlV1").innerHTML = sh.map(function (s, i) {
      var pic = s.video ? shotThumb(s.video) : s.frame ? picUrl(s.frame) : "";   // HERESY 1868: its video's first frame first
      return '<div class="tl-clip' + (i === TL.sel ? " is-sel" : "") + (s.sung ? " is-sung" : "") + (pic ? " has-pic" : "") + (s.video ? " has-video" : "") + '" data-tl="' + i + '" style="left:' + px(s.t0) +
        ";width:" + Math.max(2, (s.t1 - s.t0) * pps - 1).toFixed(1) + "px" + (pic ? ";background-image:url(" + esc(pic) + ")" : "") + '"><b class="mono">' + (i + 1) + "</b></div>";
    }).join("") + sh.slice(0, -1).map(function (s, i) {
      var on = tlOn(s.t1), tip = on ? ' data-tip="' + esc(tr(on === "bar" ? "On a bar line" : "On a beat")) + '"' : "";   // HERESY 2262: a cut on one, lit
      return '<i class="tl-cut' + (i === TL.cut ? " is-sel" : "") + (on ? " on-" + on : "") + '" data-tlcut="' + i + '"' + tip + ' style="left:' + px(s.t1) + '"></i>';
    }).join("");
    tlTracks(px, pps);                                    // HERESY 2393: ST1, K1 (the old L1, its words as sung when the take is timed), O1
    tlWave(W); tlHead(); if (!$("tlInspect").contains(document.activeElement)) tlInspect(); histPaint();   // HERESY 2393: never under the hand typing in it
  }
  function tlWave(W) {
    var cv = $("tlWave"), take = state.take;
    if (!cv || !take) return;
    if (TL.peaksOf !== take.name && !take.session) {
      TL.peaksOf = take.name; TL.peaks = null;
      fetch("/library/peaks?name=" + encodeURIComponent(take.name)).then(function (r) { return r.ok ? r.json() : null; }).then(function (d) {
        if (TL.peaksOf === take.name && d && d.peaks && d.peaks.length) { TL.peaks = d.peaks; tlWave(Math.ceil(tlEnd() * tlPps()) + 2); }
      }).catch(function () { /* no wave: the track stays bare */ });
    }
    var H = 44, dpr = window.devicePixelRatio || 1, w = Math.max(1, Math.min(W, 32000));
    cv.width = Math.round(w * dpr); cv.height = Math.round(H * dpr); cv.style.width = w + "px"; cv.style.height = H + "px";
    var g = cv.getContext("2d");
    if (!g) return;
    g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, w, H);
    var pk = TL.peaks;
    if (!pk || !pk.length) return;
    g.fillStyle = getComputedStyle(cv).color;
    for (var x = 0; x < w; x++) { var v = Math.min(1, Math.abs(pk[Math.floor(x / w * pk.length)]) || 0), hh = Math.max(1, v * (H - 4)); g.fillRect(x, (H - hh) / 2, 1, hh); }
  }
  // HERESY 2393 (Viktor 11.11.2026: «Не компактуй всё в одну дорожку в редакторе»; a separate text track over or under the video, karaoke, titles,
  // templates): the edit's tracks each its own, as an editor lays them: V1 the shots, ST1 the titles (the title with its template, the author and the
  // verse under it, the credits at the end, where the lab puts them), K1 the karaoke (each sung line in its own time from the take's Whisper timing,
  // its words as heard: 2248's word by word), O1 the overlays over the whole song (the look, the film, the correction), A1 the song. ST1 and K1 say on
  // their heads whether the clip burns them in (the same switches as «Titles on the clip» and «Lyrics on the clip»); a title, the credits or a line
  // chosen opens in the inspector, with its template, its way of lighting and its font. The program monitor shows them as the clip will
  var TRK = { rows: null, rowsOf: "", item: null, fonts: null, faces: {} };
  function tlRows() {                                     // the take's timing as the lab keeps it; never asked to run Whisper from here
    var take = state.take;
    if (!take || take.session) return null;
    if (TRK.rowsOf !== take.name) {
      TRK.rowsOf = take.name; TRK.rows = null;
      fetch("/lab/timing?cached=1&name=" + encodeURIComponent(take.name), { priority: "low" }).then(function (r) { return r.status === 200 ? r.json() : null; })
        .then(function (d) {
          if (TRK.rowsOf !== take.name || !d || !d.rows) return;
          TRK.rows = d.rows.filter(function (r) { return r && r.start != null && r.end != null && String(r.text || "").trim(); })
            .sort(function (a, b) { return a.start - b.start; });
          tlPaint();
        }).catch(function () { /* not timed: K1 shows the shots' words */ }).then(function () { if (TRK.rowsOf === take.name) { TRK.asked = take.name; tlkDraw(); } });
    }
    return TRK.rows;
  }
  function fieldOr(id, dflt) { var el = $(id); return el ? el.value : dflt; }
  function titleSpans() {                                 // where the lab's titles_ass puts them (videographer.py), from the fields as they stand
    var p = state.plan, end = tlEnd(), style = clipVal("vdClipTitleStyle", "centre"), out = [];
    var title = String(fieldOr("vdClipTitle", p.clip_title || "") || p.title || "").replace(/\s+/g, " ").trim();
    var credits = String(fieldOr("vdCredits", p.credits || "")).split("\n").map(function (x) { return x.trim(); }).filter(Boolean);
    var sub = [fieldOr("vdAuthor", p.author || ""), fieldOr("vdVerse", p.verse || "")].map(function (x) { return String(x || "").replace(/\s+/g, " ").trim(); }).filter(Boolean).join(" · ");
    var a = 0.4, te = Math.min(5, Math.max(1.5, end * 0.5));
    if (p.titles_look) {                                  // HERESY 3475: a designed look's parts, where lab/video_looks.py spans() puts them
      var on = function (k) { return tlkParts().indexOf(k) >= 0; }, e0 = Math.max(end - 7, (on("card") ? te : 0) + 0.3), last = on("end") && end - e0 >= 2;
      if (!title) return out;
      if (on("card")) out.push({ k: "title", t0: a, t1: te, text: title, sub: sub, style: "centre" });
      if (on("lower") && !on("card")) out.push({ k: "title", t0: 1, t1: Math.min(8, Math.max(2, end * 0.6)), text: title, sub: sub, style: "lower" });
      if (on("lower") && on("card")) { var lb = (last ? e0 : end) - 1; if (lb - 7 > te + 4) out.push({ k: "title", t0: lb - 7, t1: lb, text: title, sub: sub, style: "lower" }); }
      if (last) out.push({ k: "credits", t0: e0, t1: end - 0.15, text: [title].concat(credits).join(" · "), lines: [title].concat(sub ? [sub] : [], credits) });
      return out;
    }
    if (style === "lower") { a = 1.0; te = Math.min(8, Math.max(2, end * 0.6)); } else if (style === "corner") te = Math.min(6, Math.max(1.5, end * 0.5));
    if (title) out.push({ k: "title", t0: a, t1: te, text: title, sub: sub, style: style });
    if (credits.length) { var c0 = Math.max(end - 7, title ? te + 0.2 : 0); out.push({ k: "credits", t0: c0, t1: Math.max(c0 + 1, end - 0.2), text: credits.join(" · "), lines: credits }); }
    return out;
  }
  function lineSpans(rows) {                              // lyrics_ass's own times: a little before, a little after, never into the next
    var end = tlEnd(), out = [];
    (rows || []).forEach(function (r, i) {
      var a = +r.start - 0.1, b = +r.end + 0.3;
      if (i + 1 < rows.length) b = Math.min(b, +rows[i + 1].start - 0.05);
      b = Math.min(b, end);
      if (b - a < 0.3) return;
      var words = String(r.text).replace(/\s+/g, " ").trim().split(" "), tt = !r.guessed && r.tt && r.tt.length === words.length ? r.tt : null;
      out.push({ k: "line", i: i, t0: a, t1: b, text: words.join(" "), words: words, tt: tt, guessed: !!r.guessed });
    });
    return out;
  }
  function overSpans() {                                  // the look, the film and the correction: each over the whole song, as the clip lays them
    var t = state.take, out = [];
    if (!t) return out;
    var l = looksAll()[t.name], f = filmOf(t.name), names = [];
    if (l && l.id) names.push(tr("LUT: {0}").replace("{0}", (l.name || l.id) + (l.s < 0.999 ? " · " + Math.round(l.s * 100) + " %" : "")));
    if (f.grain > 0 || f.vignette > 0 || f.halation > 0 || f.jitter > 0) names.push(tr("film"));
    if (primOn(primOf(t.name))) names.push(tr("correction"));
    if (names.length) out.push({ k: "over", t0: 0, t1: tlEnd(), text: names.join(" + ") });
    return out;
  }
  function trackSet(k, on) {                              // ST1 and K1 on their heads: the same switches as the films' room
    var b = $(k === "titles" ? "vdClipTitles" : "vdClipLyrics");
    var now = k === "titles" ? !!state.clipTitles : !!state.clipLyrics;
    if (b && now !== !!on) b.click();
    tlPaint();
  }
  function tlTracks(px, pps) {
    var w = function (s) { return Math.max(2, (s.t1 - s.t0) * pps - 1).toFixed(1) + "px"; }, it = TRK.item;
    var sel = function (k, i) { return it && it.k === k && (it.i === undefined || it.i === i) ? " is-sel" : ""; };
    $("tlT1").innerHTML = titleSpans().map(function (s) {
      return '<div class="tl-item tl-t' + sel(s.k) + '" data-tlitem="' + s.k + '" style="left:' + px(s.t0) + ";width:" + w(s) + '" translate="no" data-tip="' + esc(s.k === "title" ? tr("The title") + " · " + tr(TPL[s.style] || "") : tr("Credits")) + '">' +
        esc(s.text) + (s.sub ? ' <i>' + esc(s.sub) + "</i>" : "") + "</div>";
    }).join("");
    var rows = tlRows();
    if (rows) {
      var lit = clipVal("vdClipWords", "lines") === "words";
      $("tlL1").innerHTML = lineSpans(rows).map(function (s) {
        var ws = s.tt && lit ? s.tt.map(function (x, k) {
          return x ? '<i class="tl-w" style="left:' + ((x[0] - s.t0) * pps).toFixed(1) + "px;width:" + Math.max(1, (x[1] - x[0]) * pps - 1).toFixed(1) + 'px"></i>' : "";
        }).join("") : "";
        return '<div class="tl-item tl-k' + (s.guessed ? " is-guessed" : "") + sel("line", s.i) + '" data-tlitem="line" data-tli="' + s.i + '" style="left:' + px(s.t0) + ";width:" + w(s) + '" translate="no">' +
          ws + "<span>" + esc(s.text) + "</span></div>";
      }).join("");
    } else {
      $("tlL1").innerHTML = tlShots().map(function (s) {
        return s.words ? '<div class="tl-word" style="left:' + px(s.t0) + ";width:" + Math.max(2, (s.t1 - s.t0) * pps - 1).toFixed(1) + 'px" translate="no">' + esc(s.words) + "</div>" : "";
      }).join("");
    }
    $("tlO1").innerHTML = overSpans().map(function (s) {
      return '<div class="tl-item tl-o" data-tlitem="over" style="left:' + px(s.t0) + ";width:" + w(s) + '" translate="no">' + esc(s.text) + "</div>";
    }).join("");
    var heads = { titles: !!state.clipTitles, lyrics: !!state.clipLyrics };
    Array.prototype.forEach.call(document.querySelectorAll("#tl [data-tltrack]"), function (b) { b.setAttribute("aria-pressed", heads[b.dataset.tltrack] ? "true" : "false"); });
    $("tlT1").classList.toggle("is-off", !heads.titles); $("tlL1").classList.toggle("is-off", !heads.lyrics);
  }
  var TPL = { centre: "in the middle", lower: "a lower third", corner: "small in the corner" };
  // HERESY 2394 (Viktor 11.11.2026: the user's own installed font, by the Local Font Access API, its file sent to the Studio for the render): a font
  // for the titles and one for the karaoke, each chosen from the Studio's own (DejaVu Sans), the fonts given before, a font of this computer (Chrome
  // asks once to read the installed fonts; it needs https or this machine) or a .ttf/.otf file. The lab keeps it and libass draws the clip with it;
  // the program monitor shows it at once (a FontFace from the lab's copy)
  function fontsLoad(again) {
    if (TRK.fonts && !again) return Promise.resolve(TRK.fonts);
    return api("/video/fonts").then(function (b) { TRK.fonts = b.fonts || []; return TRK.fonts; }).catch(function () { TRK.fonts = TRK.fonts || []; return TRK.fonts; });
  }
  function fontFace(fid) {                                // the page's own face of a lab font, by id; the CSS family to use
    if (!fid) return "";
    var fam = "vdf-" + fid.replace(/\W/g, "");
    if (!TRK.faces[fid] && window.FontFace && document.fonts) {
      TRK.faces[fid] = true;
      var f = new FontFace(fam, "url(/lab/video/font?id=" + encodeURIComponent(fid) + ")");
      f.load().then(function (x) { document.fonts.add(x); tlHead(); }).catch(function () { TRK.faces[fid] = false; });
    }
    return '"' + fam + '", ';
  }
  function fontOf(slot) { var p = state.plan; return (p && p["font_" + slot]) || ""; }
  function localFonts() { return !!(window.queryLocalFonts && window.isSecureContext); }
  function fontRow(slot) {
    var cur = fontOf(slot), list = TRK.fonts || [];
    var opts = '<option value="">' + esc(tr("DejaVu Sans (the Studio's)")) + "</option>" + list.map(function (f) {
      return '<option value="' + esc(f.id) + '"' + (f.id === cur ? " selected" : "") + ">" + esc(f.family + (f.style && !/^regular$/i.test(f.style) ? " " + f.style : "")) + "</option>";
    }).join("") + (cur && !list.some(function (f) { return f.id === cur; }) ? '<option value="' + esc(cur) + '" selected>' + esc(tr("a font not found: {0}").replace("{0}", cur)) + "</option>" : "") +
      (localFonts() ? '<option value="__local">' + esc(tr("A font of this computer…")) + "</option>" : "") + '<option value="__file">' + esc(tr("From a file (.ttf, .otf)…")) + "</option>";
    var tip = tr(slot === "titles" ? "The titles' font: the clip is drawn in it, the program monitor shows it" : "The karaoke's font: the clip is drawn in it, the program monitor shows it") +
      (localFonts() ? "" : " · " + tr("This computer's fonts are offered in Chrome over https or on the Studio's own machine; here pick the font's file"));
    return '<label class="field tl-font"><span class="label">' + esc(tr("Font")) + '</span><select data-tlfont="' + slot + '" data-tip="' + esc(tip) + '" aria-label="' + esc(tr("Font")) + '">' + opts + "</select></label>";
  }
  function fontChosen(slot, fid) {
    var p = state.plan;
    if (!p) return;
    if (fid) p["font_" + slot] = fid; else delete p["font_" + slot];
    state.fontDirty = true; state.dirty = true; $("vdSave").disabled = state.busy;
    save(); tlInspect(); tlHead();
  }
  function fontSend(slot, bytes, hint) {
    say(tr("the font: sent to the Studio"));
    return fetch("/lab/video/font-upload?hint=" + encodeURIComponent(hint || ""), { method: "POST", headers: { "Content-Type": "application/octet-stream" }, body: bytes })
      .then(function (r) { return r.json().then(function (b) { if (!r.ok) throw new Error(b.error || r.status); return b; }); })
      .then(function (f) { return fontsLoad(true).then(function () { say(tr("the font: {0}").replace("{0}", f.family + (f.style ? " " + f.style : ""))); fontChosen(slot, f.id); }); })
      .catch(function (e) { say(tr("The font could not be kept: {0}").replace("{0}", e.message), true); tlInspect(); });
  }
  function fontFile(slot) {
    var inp = document.createElement("input");
    inp.type = "file"; inp.accept = ".ttf,.otf,font/ttf,font/otf";
    inp.addEventListener("change", function () { var f = inp.files && inp.files[0]; if (f) f.arrayBuffer().then(function (b) { fontSend(slot, b, f.name); }); else tlInspect(); });
    inp.click();
  }
  function fontLocal(slot) {                              // Chrome's Local Font Access: the installed fonts, one chosen, its file sent
    window.queryLocalFonts().then(function (all) {
      if (!all.length) throw new Error(tr("the browser gave no fonts (the permission refused?)"));
      fontPick(all, function (fd) { fd.blob().then(function (b) { return b.arrayBuffer(); }).then(function (buf) { fontSend(slot, buf, fd.fullName); }); });
    }).catch(function (e) { say(tr("This computer's fonts could not be read: {0}").replace("{0}", e.message), true); tlInspect(); });
  }
  function fontPick(all, then) {                          // a window: the families found, by name, each written in itself
    var seen = {}, rows = all.filter(function (f) { var k = f.postscriptName; if (seen[k]) return false; seen[k] = 1; return true; });
    var w = document.createElement("div");
    w.className = "vd-findwin vd-fontwin"; w.id = "vdFontWin";
    w.innerHTML = '<div class="vd-findbox" role="dialog" aria-modal="true" aria-label="' + esc(tr("A font of this computer")) + '"><div class="vd-findmain"><div class="vd-find">' +
      '<input type="search" autocomplete="off" placeholder="' + esc(tr("Find a font: its name")) + '" aria-label="' + esc(tr("Find a font: its name")) + '">' +
      '<div class="vd-found vd-fonts"></div></div></div></div>';
    document.body.appendChild(w);
    var inp = w.querySelector("input"), list = w.querySelector(".vd-fonts");
    var close = function () { w.remove(); tlInspect(); };
    var draw = function () {
      var q = inp.value.toLowerCase().split(/\s+/).filter(Boolean);
      var hit = rows.filter(function (f) { var h = (f.fullName + " " + f.family).toLowerCase(); return q.every(function (x) { return h.indexOf(x) >= 0; }); }).slice(0, 300);
      list.innerHTML = hit.map(function (f, i) {
        return '<button type="button" class="vd-hit vd-fonthit" data-fi="' + rows.indexOf(f) + '" style="font-family:&quot;' + esc(f.family) + '&quot;, sans-serif" translate="no">' + esc(f.fullName) + "</button>";
      }).join("") || '<p class="row-hint">' + esc(tr("No font of these words")) + "</p>";
    };
    inp.addEventListener("input", draw);
    w.addEventListener("click", function (e) { if (e.target === w) return close(); var b = e.target.closest("[data-fi]"); if (b) { w.remove(); then(rows[+b.dataset.fi]); } });
    RuachEsc.on(w, close);
    draw(); inp.focus();
  }
  function tlHead() {
    var h = $("tlHead"), box = $("vdEdit");
    if (!h || !box || box.hidden) return;
    var t = tlNow(), x = t * tlPps(), sc = $("tlScroll");
    h.style.left = x.toFixed(1) + "px";
    $("tlTc").textContent = tlTc(t);
    if (tlMine() && !$("audio").paused && (x < sc.scrollLeft + 20 || x > sc.scrollLeft + sc.clientWidth - 40)) sc.scrollLeft = Math.max(0, x - sc.clientWidth * 0.2);   // it follows the playing
    var i = tlAt(t), s = tlShots()[i], take = state.take;
    var src = s && s.frame ? picUrl(s.frame) : take && !take.session ? artOf(take.name) : "";
    var pic = $("tlPic");
    if (pic.dataset.src !== src) { pic.dataset.src = src; pic.style.backgroundImage = src ? "url(" + src + ")" : ""; }
    var tv = $("tlVid"), au = $("audio"), vsrc = s && s.video ? shotVid(s.video) : "";   // HERESY 1868: the shot's video in step with the song
    if (tv) {
      if (tv.dataset.src !== vsrc) { tv.dataset.src = vsrc; if (vsrc) tv.src = vsrc; else tv.removeAttribute("src"); }
      tv.hidden = !vsrc;
      if (vsrc) {
        var want = Math.max(0, window.HeresyVideo.lips ? window.HeresyVideo.lips.late(s, t) : t - s.t0), playing = tlMine() && au && !au.paused;
        if (playing && tv.paused) { try { tv.currentTime = want; } catch (e) { /* not ready */ } tv.play().catch(function () {}); }
        else if (playing && Math.abs(tv.currentTime - want) > 0.3) { try { tv.currentTime = want; } catch (e) { /* not ready */ } }
        else if (!playing) { if (!tv.paused) tv.pause(); if (Math.abs((tv.currentTime || 0) - want) > 0.05) { try { tv.currentTime = want; } catch (e) { /* not ready */ } } }
      } else if (!tv.paused) tv.pause();
    }
    tlProgText(t, s);                                     // HERESY 2393: the karaoke's line (its words lit as sung) and the titles, as the clip will show them
    $("tlPTc").textContent = tlTc(t) + (s ? "  ·  " + (i + 1) + "/" + tlShots().length : "");
    tlMirror(src, s ? s.words || "" : "", $("tlPTc").textContent);
  }
  function tlInspect() {
    var el = $("tlInspect"), s = tlShots()[TL.sel];
    if (!el) return;
    if (TRK.item && !s) return itemInspect(el, TRK.item);   // HERESY 2393: a title, the credits, a sung line or the overlays
    if (!s) { el.innerHTML = '<p class="row-hint">' + esc(tr("Click a shot on the timeline to see it here")) + "</p>"; return; }
    var sc = s.scene || {};
    el.innerHTML = '<div class="tl-ihead"><b class="mono">' + (TL.sel + 1) + '</b><span class="mono">' + tlTc(s.t0) + " – " + tlTc(s.t1) + " · " + (s.t1 - s.t0).toFixed(2) + ' s</span>' +
      '<span class="tag" translate="no">' + esc(s.section || "") + "</span></div>" + (s.words ? '<p class="tl-iwords" translate="no">' + esc(s.words) + "</p>" : "") +
      SCENE.map(function (k) { return sc[k] ? '<p class="tl-iscene"><span class="label">' + esc(tr(LABEL[k])) + '</span> <span translate="no">' + esc(sc[k]) + "</span></p>" : ""; }).join("") +
      '<button type="button" class="btn ghost small" data-tlcard="' + TL.sel + '">' + esc(tr("Its card in Shots")) + "</button>";   // HERESY 1961: the room beside, not below
  }
  function itemInspect(el, it) {
    var head = function (name, a, b) { return '<div class="tl-ihead"><b>' + esc(name) + '</b><span class="mono">' + tlTc(a) + " – " + tlTc(b) + " · " + (b - a).toFixed(2) + " s</span></div>"; };
    var bind = function (label, id, tag) {
      var src = $(id), v = src ? src.value : "";
      return '<label class="field"><span class="label">' + esc(tr(label)) + "</span>" + (tag === "textarea" ? '<textarea rows="3" data-tlbind="' + id + '" translate="no">' + esc(v) + "</textarea>" :
        '<input type="text" data-tlbind="' + id + '" translate="no" value="' + esc(v) + '"' + (src && src.placeholder ? ' placeholder="' + esc(src.placeholder) + '"' : "") + ">") + "</label>";
    };
    var pick = function (label, id) {
      var src = $(id);
      return src ? '<label class="field"><span class="label">' + esc(tr(label)) + '</span><select data-tlbind="' + id + '">' + Array.prototype.map.call(src.options, function (o) {
        return '<option value="' + esc(o.value) + '"' + (o.value === src.value ? " selected" : "") + ">" + esc(o.textContent) + "</option>"; }).join("") + "</select></label>" : "";
    };
    var on = function (k) { var x = k === "titles" ? !!state.clipTitles : !!state.clipLyrics; return '<p class="row-hint">' + esc(tr(x ? "Burnt into the clip" : "Not in the clip: its track's head puts it in")) + "</p>"; };
    if (!TRK.fonts) fontsLoad().then(tlInspect);
    var sp, html = "";
    if (it.k === "title" || it.k === "credits") {
      sp = titleSpans().filter(function (x) { return x.k === it.k; })[0];
      if (!sp) { TRK.item = null; return tlInspect(); }
      html = it.k === "title" ? head(tr("The title"), sp.t0, sp.t1) + on("titles") + bind("The title shown", "vdClipTitle") + bind("Author", "vdAuthor") + bind("Bible verse", "vdVerse") + pick("Template", "vdClipTitleStyle") + fontRow("titles")
        : head(tr("Credits"), sp.t0, sp.t1) + on("titles") + bind("Credits", "vdCredits", "textarea") + fontRow("titles");
    } else if (it.k === "line") {
      sp = lineSpans(TRK.rows).filter(function (x) { return x.i === it.i; })[0];
      if (!sp) { TRK.item = null; return tlInspect(); }
      html = head(tr("A sung line"), sp.t0, sp.t1) + on("lyrics") + '<p class="tl-iwords" translate="no">' + esc(sp.text) + "</p>" +
        '<p class="row-hint">' + esc(sp.tt ? tr("{0} words, each at the time Whisper heard it").replace("{0}", sp.words.length) : tr("Its words' times shared out: Whisper did not hear them one by one")) + "</p>" +
        pick("How the lyrics show", "vdClipWords") + fontRow("lyrics");
    } else {
      html = head(tr("Overlays"), 0, tlEnd()) + '<p class="row-hint">' + esc(tr("The look, the film and the correction over every shot: «Look» opens them")) + "</p>";
    }
    el.innerHTML = html;
  }
  function tlProgText(t, s) {
    var pw = $("tlPWords"), pt = $("tlPTitle");
    if (!pw) return;
    var rows = TRK.rows, lyr = !!state.clipLyrics, html = "", line = null;
    if (rows) lineSpans(rows).some(function (x) { if (t >= x.t0 && t < x.t1) { line = x; return true; } return false; });
    if (line) {
      var lit = clipVal("vdClipWords", "lines") === "words";
      html = line.words.map(function (w, k) {
        var at = line.tt ? line.tt[k] : null, done = lit && at ? t >= at[0] : !lit;
        if (lit && state.plan && state.plan.titles_look && line.tt) { var nx = line.tt.slice(k + 1).filter(Boolean)[0]; done = !!at && t >= at[0] && t < (nx ? nx[0] : line.t1); }   // HERESY 3475: a look lights the word being sung alone
        return '<span class="' + (done ? "is-lit" : "") + '">' + esc(w) + "</span>";
      }).join(" ");
    } else if (!rows) html = esc(s ? s.words || "" : "");
    if (pw.dataset.html !== html) { pw.dataset.html = html; pw.innerHTML = html; }
    pw.classList.toggle("is-guide", !lyr); pw.classList.toggle("is-words", clipVal("vdClipWords", "lines") === "words");
    pw.style.fontFamily = fontFace(fontOf("lyrics")) ? fontFace(fontOf("lyrics")) + "sans-serif" : "";
    if (!pt) return;
    var ti = titleSpans().filter(function (x) { return t >= x.t0 && t < x.t1; })[0];
    var th = ti ? (ti.k === "title" ? "<b>" + esc(ti.text) + "</b>" + (ti.sub ? "<small>" + esc(ti.sub) + "</small>" : "") : (ti.lines || []).map(esc).join("<br>")) : "";
    if (pt.dataset.html !== th) { pt.dataset.html = th; pt.innerHTML = th; }
    pt.dataset.style = ti ? (ti.k === "credits" ? "credits" : ti.style) : "";
    pt.classList.toggle("is-guide", !state.clipTitles);
    pt.style.fontFamily = fontFace(fontOf("titles")) ? fontFace(fontOf("titles")) + "sans-serif" : "";
  }
  function tlOn(t) {                                     // HERESY 2262: «bar» or «beat» for a cut on one the lab heard, «» on neither
    var rh = state.plan && state.plan.rhythm, near = function (xs) { return (xs || []).some(function (x) { return Math.abs(x - t) < 0.02; }); };
    return !rh ? "" : near(rh.bars) ? "bar" : near(rh.beats) ? "beat" : "";
  }
  function tlCuts() { return tlShots().map(function (s) { return [s.t0, s.t1]; }); }
  function tlParents() { return tlShots().map(function (s, i) { return i; }); }
  function tlPost(cuts, parents, said, redo) {
    var t = state.take;
    if (!t || state.busy) return;
    state.busy = true; paint();
    settled().then(function () { return api("/video/cuts", cuts ? { name: t.name, cuts: cuts, parents: parents } : redo ? { name: t.name, redo: true } : { name: t.name, undo: true }); })
      .then(function (p) {
        state.busy = false; if (state.take !== t) return; state.plan = p; state.dirty = false; paint();
        var st = p.step || {}, w = st.undone || st.redone;   // HERESY 2268: the step named
        if (w) say(tr(st.redone ? "Redone: {0}" : "Undone: {0}").replace("{0}", stepName(w))); else if (said) say(said);
      })
      .catch(function (e) { state.busy = false; paint(); say(e.message, true); });
  }
  // HERESY 2268: the plan's history (kept by the lab with the plan: a reload, a restart or another browser keep it): every edit of the plan a step,
  // named; Undo and Redo on the timeline's bar, Ctrl+Z and Ctrl+Shift+Z (Ctrl+Y) on the timeline and anywhere in the room but a field
  var STEPS = { split: "a shot cut in two", join: "two shots joined", move: "a cut moved", "cuts:off": "the cuts back as sung", "cuts:sections": "the cuts on the sections",
    "cuts:beats": "the cuts on the beat", edit: "the scenes, the look and the titles", remake: "the plan cut again", timeline: "an edit of the timeline" };
  function stepName(w) {
    var m = /^(picture|picture-off|start):(\d+)$/.exec(String(w || ""));
    if (m) return tr(m[1] === "start" ? "where shot {0} starts in its video" : m[1] === "picture" ? "the picture of shot {0}" : "the picture of shot {0} taken off").replace("{0}", +m[2] + 1);   // HERESY 3543: the start
    return tr(STEPS[w] || STEPS.timeline);
  }
  function histPaint() {
    var p = state.plan, un = (p && p.undo) || [], re = (p && p.redo) || [];
    var last = function (a) { var x = a[a.length - 1]; return stepName(x && !Array.isArray(x) ? x.what : "timeline"); };
    Array.prototype.forEach.call(document.querySelectorAll('#vdEdit [data-tlact="undo"], #vdEdit [data-tlact="redo"]'), function (b) {
      var redo = b.dataset.tlact === "redo", list = redo ? re : un;
      b.disabled = !list.length || state.busy;
      b.dataset.tip = list.length ? tr(redo ? "Redo: {0}" : "Undo: {0}").replace("{0}", last(list)) + (redo ? " (Ctrl+Shift+Z)" : " (Ctrl+Z)") : tr(redo ? "Nothing to redo" : "Nothing to undo");
    });
  }
  function histKey(e) {                                   // the room's own Ctrl+Z, outside its fields and its timeline (which has its keys)
    if (document.body.dataset.tab !== "video" || e.defaultPrevented || !(e.ctrlKey || e.metaKey) || e.altKey) return;
    var k = e.key, redo = ((k === "z" || k === "Z") && e.shiftKey) || k === "y" || k === "Y";
    if (!redo && !(k === "z" || k === "Z")) return;
    if (e.target.closest && e.target.closest("input, textarea, select, [contenteditable], #tl, .hd-win, [role=dialog]")) return;
    if (!state.plan || !state.plan.exists || $("vdBody").hidden) return;
    e.preventDefault();
    tlPost(null, null, "", redo);
  }
  function tlSplit(t) {
    var i = tlAt(t), s = tlShots()[i];
    t = Math.round(t * FPS) / FPS;
    if (!s || t - s.t0 < 0.4 || s.t1 - t < 0.4) return say(tr("A cut at least 0.4 s from the shot's ends"), true);
    var cuts = tlCuts(), par = tlParents(), c = +t.toFixed(2);
    cuts.splice(i, 1, [s.t0, c], [c, s.t1]); par.splice(i, 1, i, i);
    TL.sel = i + 1; TL.cut = -1;
    tlPost(cuts, par, tr("Shot {0} cut in two").replace("{0}", i + 1));
  }
  function tlJoin(c) {
    var sh = tlShots();
    if (!(c >= 0 && c < sh.length - 1)) return say(tr("Choose an edit point first: a click on the line between two shots"), true);
    var cuts = tlCuts(), par = tlParents();
    cuts.splice(c, 2, [sh[c].t0, sh[c + 1].t1]); par.splice(c, 2, c);
    TL.cut = -1; TL.sel = c;
    tlPost(cuts, par, tr("Shots {0} and {1} joined").replace("{0}", c + 1).replace("{1}", c + 2));
  }
  function tlMove(c, t) {
    var sh = tlShots(), s1 = sh[c], s2 = sh[c + 1];
    if (!s1 || !s2) return;
    t = +Math.max(s1.t0 + 0.4, Math.min(s2.t1 - 0.4, Math.round(t * FPS) / FPS)).toFixed(2);
    var cuts = tlCuts();
    cuts[c] = [s1.t0, t]; cuts[c + 1] = [t, s2.t1];
    tlPost(cuts, tlParents(), tr("The cut moved to {0}").replace("{0}", tlTc(t)));
  }
  function tlPlay(on) {                                   // true plays, false stops, null either
    var au = $("audio"), t = tlNow();
    if (!tlMine()) { if (on !== false && state.take && window.ruachSeekTake) window.ruachSeekTake(state.take, t); return; }
    if (on === null) on = au.paused;
    if (on) au.play().catch(function () {}); else au.pause();
  }
  // HERESY 2644: after an F5 the program window asks the page loaded anew to take it back (as the log's, 1958)
  var PROGRAM_EPOCH = Date.now() + "-" + Math.random().toString(36).slice(2);
  window.ruachProgramEpoch = PROGRAM_EPOCH;
  window.ruachProgramAdopt = function (w) {
    if (!w || w.closed || (TL.win && !TL.win.closed && TL.win !== w)) return false;
    TL.win = w; TL.mirror = ""; w.__ruachEpoch = PROGRAM_EPOCH;
    try { tlHead(); } catch (e) { /* the timeline not drawn yet: the next frame mirrors */ }
    return true;
  };
  // HERESY 2900 (Viktor 20.11.2026, №70): with one screen the program monitor stays in the page and its button is greyed, its tip says why; with two
  // or more it opens in a popup window of its own, sized freely, its size and place kept and given back at the next opening (on the screen it stood on,
  // when that screen is still there)
  var PROGRAM_KEY = "yue2.programWin", ONE_SCREEN_PROGRAM = "One screen: the program monitor stays in the page. With a second screen it opens there in a window of its own";
  function tlScreenPaint() {
    var b = document.querySelector('[data-tlact="screen"]'), m = window.HeresyScreens ? window.HeresyScreens.many() : null;
    if (!b) return;
    if (b.dataset.tipMany === undefined) b.dataset.tipMany = window.RuachI18n ? window.RuachI18n.enAttr(b, "data-tip") : b.dataset.tip || "";
    b.disabled = m === false && !(TL.win && !TL.win.closed);
    b.dataset.tip = tr(b.disabled ? ONE_SCREEN_PROGRAM : b.dataset.tipMany);
  }
  function tlKept() { try { var g = JSON.parse(localStorage.getItem(PROGRAM_KEY) || "null"); return g && g.w > 200 && g.h > 150 ? g : null; } catch (e) { return null; } }
  window.ruachProgramScreenPaint = tlScreenPaint;     // for the checks
  function tlScreen() {
    if (TL.win && !TL.win.closed) { try { TL.win.focus(); } catch (e) { /* over the others already */ } return; }
    if (window.HeresyScreens && window.HeresyScreens.many() === false) return say(tr(ONE_SCREEN_PROGRAM));
    var open = function (feat) {
      var w = window.open("", "ruach-program", feat);
      if (!w) return say(tr("The browser kept the window from opening: allow pop-ups for the Studio"), true);
      TL.win = w; TL.mirror = "";
      var d = w.document;
      d.title = "Ruach Studio · Program";
      d.body.style.cssText = "margin:0;background:#000;overflow:hidden;cursor:default";
      d.body.innerHTML = '<div id="pg" style="position:fixed;inset:0;background:#000 center/contain no-repeat"></div>' +
        '<div id="pw" style="position:fixed;left:6%;right:6%;bottom:6%;text-align:center;color:#fff;font:600 2.6vw system-ui,sans-serif;text-shadow:0 2px 8px #000"></div>' +
        '<div id="pt" style="position:fixed;right:12px;top:10px;color:#ddd;font:13px ui-monospace,monospace;text-shadow:0 1px 3px #000"></div>';
      d.addEventListener("dblclick", function () { if (d.fullscreenElement) d.exitFullscreen().catch(function () {}); else d.documentElement.requestFullscreen().catch(function () {}); });
      w.__ruachEpoch = PROGRAM_EPOCH;                    // HERESY 2644: its own watch, in its own realm, outliving the page that opened it
      if (!w.__ruachAdopt) {
        var sc = d.createElement("script");
        sc.textContent = "window.__ruachAdopt = setInterval(function () { try { var o = window.opener; if (o && !o.closed && o.ruachProgramAdopt && " +
          "o.ruachProgramEpoch && o.ruachProgramEpoch !== window.__ruachEpoch) o.ruachProgramAdopt(window); } catch (e) {} }, 1500);";
        d.body.appendChild(sc);
      }
      if (!w.__ruachKeep) {                              // HERESY 2900: the window keeps its own size and place (a move says nothing: looked at
        var kp = d.createElement("script");               // every 2 s), in its own realm, so a reload of the page loses none of it; full screen not kept
        kp.textContent = "window.__ruachKeep = 1; (function () { var t = 0; function keep() { try { if (document.fullscreenElement || innerWidth < 200 || innerHeight < 150) return; " +
          "localStorage.setItem(" + JSON.stringify(PROGRAM_KEY) + ", JSON.stringify({ x: screenX, y: screenY, w: innerWidth, h: innerHeight })); } catch (e) {} } " +
          "addEventListener('resize', function () { clearTimeout(t); t = setTimeout(keep, 300); }); addEventListener('pagehide', keep); setInterval(keep, 2000); })();";
        d.body.appendChild(kp);
      }
      tlHead();
      tlScreenPaint();
    };
    var plain = "popup,width=1280,height=760", kept = tlKept();
    var at = function (g) { return "popup,left=" + g.x + ",top=" + g.y + ",width=" + g.w + ",height=" + g.h; };
    if (window.getScreenDetails) {                       // asked only to place the window on a screen (the count of screens asked nobody)
      window.getScreenDetails().then(function (sd) {
        var on = kept && sd.screens.filter(function (s) { return kept.x >= s.availLeft - 16 && kept.x < s.availLeft + s.availWidth && kept.y >= s.availTop - 16 && kept.y < s.availTop + s.availHeight; })[0];
        if (on) return open(at(kept));                   // HERESY 2900: where it stood, its screen still there
        var other = sd.screens.filter(function (s) { return s !== sd.currentScreen; })[0];
        open(other ? "popup,left=" + other.availLeft + ",top=" + other.availTop + ",width=" + other.availWidth + ",height=" + other.availHeight : kept ? at(kept) : plain);
      }).catch(function () { open(kept ? at(kept) : plain); });
    } else open(kept ? at(kept) : plain);
  }
  function tlMirror(src, words, tc) {
    var w = TL.win;
    if (!w || w.closed) return;
    try {
      var d = w.document, pg = d.getElementById("pg");
      if (pg && TL.mirror !== src) { TL.mirror = src; pg.style.backgroundImage = src ? "url(" + location.origin + src + ")" : ""; }
      d.getElementById("pw").textContent = words; d.getElementById("pt").textContent = tc;
    } catch (e) { TL.win = null; }
  }
  function tlX(e) { var r = $("tlInner").getBoundingClientRect(); return (e.clientX - r.left) / tlPps(); }
  function tlKey(e) {
    if (e.target.closest && e.target.closest("input, textarea, select")) return;
    var k = e.key, t = tlNow(), sh = tlShots(), mod = e.ctrlKey || e.metaKey, done = true;
    if (mod && (k === "b" || k === "B")) tlSplit(t);
    else if (mod && (((k === "z" || k === "Z") && e.shiftKey) || k === "y" || k === "Y")) tlPost(null, null, "", true);   // HERESY 2268
    else if (mod && (k === "z" || k === "Z")) tlPost(null, null, tr("The last edit undone"));
    else if (mod || e.altKey) done = false;
    else if (k === " " || k === "k" || k === "K") tlPlay(k === " " ? null : false);
    else if (k === "l" || k === "L") tlPlay(true);
    else if (k === "j" || k === "J") tlSeek(t - 2);
    else if (k === "ArrowLeft") tlSeek(t - (e.shiftKey ? 1 : 1 / FPS));
    else if (k === "ArrowRight") tlSeek(t + (e.shiftKey ? 1 : 1 / FPS));
    else if (k === "ArrowUp") { var pv = sh.map(function (s) { return s.t0; }).filter(function (x) { return x < t - 0.01; }); tlSeek(pv.length ? pv[pv.length - 1] : 0); }
    else if (k === "ArrowDown") { var nx = sh.map(function (s) { return s.t0; }).filter(function (x) { return x > t + 0.01; }); tlSeek(nx.length ? nx[0] : tlEnd()); }
    else if (k === "Home") tlSeek(0);
    else if (k === "End") tlSeek(tlEnd());
    else if ((k === "z" || k === "Z") && e.shiftKey) { TL.fit = true; tlPaint(); }
    else if (k === "a" || k === "A") tlTool("select");
    else if (k === "b" || k === "B") tlTool("blade");
    else if (k === "Delete" || k === "Backspace") tlJoin(TL.cut);
    else if (k === "+" || k === "=") tlZoom(tlPps() * 1.25);
    else if (k === "-" || k === "_") tlZoom(tlPps() * 0.8);
    else done = false;
    if (done) { e.preventDefault(); e.stopPropagation(); }
  }
  function tlWire() {
    var sc = $("tlScroll");
    if (!sc) return;
    sc.addEventListener("pointerdown", function (e) {
      if (e.button !== 0) return;
      $("tl").focus({ preventScroll: true });
      var cut = e.target.closest("[data-tlcut]"), clip = e.target.closest("[data-tl]"), t = tlX(e);
      var item = e.target.closest("[data-tlitem]");        // HERESY 2393: an item of ST1, K1 or O1 into the inspector
      if (item && TL.tool !== "blade") { TRK.item = { k: item.dataset.tlitem, i: item.dataset.tli != null ? +item.dataset.tli : undefined }; TL.sel = -1; TL.cut = -1; if (TRK.item.k === "over") looksOpen(); }
      else if (clip || cut) TRK.item = null;
      if (cut) { TL.cut = +cut.dataset.tlcut; TL.sel = -1; TL.drag = { c: TL.cut, x0: e.clientX, moved: false }; try { sc.setPointerCapture(e.pointerId); } catch (x) { /* gone */ } tlPaint(); e.preventDefault(); return; }
      if (clip && TL.tool === "blade") { tlSplit(t); return; }
      if (clip) { TL.sel = +clip.dataset.tl; TL.cut = -1; }
      TL.scrub = true; try { sc.setPointerCapture(e.pointerId); } catch (x) { /* gone */ }
      tlSeek(t); tlPaint();
    });
    sc.addEventListener("pointermove", function (e) {
      if (TL.drag) {
        if (Math.abs(e.clientX - TL.drag.x0) > 3) { TL.drag.moved = true; var g = $("tlV1").querySelector('[data-tlcut="' + TL.drag.c + '"]'); if (g) g.style.left = (tlX(e) * tlPps()).toFixed(1) + "px"; }
        return;
      }
      if (TL.scrub) tlSeek(tlX(e));
    });
    sc.addEventListener("pointerup", function (e) {
      if (TL.drag) { var d = TL.drag; TL.drag = null; if (d.moved) tlMove(d.c, tlX(e)); return; }
      TL.scrub = false;
    });
    sc.addEventListener("wheel", function (e) {
      if (!(e.ctrlKey || e.metaKey)) return;
      e.preventDefault();
      var t = tlX(e), x = e.clientX - sc.getBoundingClientRect().left;
      tlZoom(tlPps() * (e.deltaY < 0 ? 1.25 : 0.8));
      sc.scrollLeft = Math.max(0, t * TL.pps - x);
    }, { passive: false });
    $("vdEdit").addEventListener("click", function (e) {
      var b = e.target.closest("[data-tlact]");
      if (b) {
        var k = b.dataset.tlact;
        if (k === "select" || k === "blade") tlTool(k);
        else if (k === "split") tlSplit(tlNow());
        else if (k === "join") tlJoin(TL.cut);
        else if (k === "undo") tlPost(null, null, tr("The last edit undone"));
        else if (k === "redo") tlPost(null, null, "", true);   // HERESY 2268
        else if (k === "fit") { TL.fit = true; tlPaint(); }
        else if (k === "screen") tlScreen();
        return;
      }
      var tk = e.target.closest("[data-tltrack]");         // HERESY 2393: a track's head switches it in or out of the clip
      if (tk) return trackSet(tk.dataset.tltrack, tk.getAttribute("aria-pressed") !== "true");
      var c = e.target.closest("[data-tlcard]");
      if (c) { paneShow("shots"); shotCur(+c.dataset.tlcard); var el = $("vdShot" + c.dataset.tlcard); if (el) el.scrollIntoView({ behavior: "smooth", block: "nearest" }); }   // HERESY 1940
    });
    $("tlZoom").addEventListener("input", function () { tlZoom(Math.pow(2, +this.value)); });
    $("tlInspect").addEventListener("input", function (e) {   // HERESY 2393: the inspector's fields are the room's own ones, written through
      var b = e.target.closest("[data-tlbind]"), to = b ? $(b.dataset.tlbind) : null;
      if (!to) return;
      to.value = b.value; to.dispatchEvent(new Event(to.tagName === "SELECT" ? "change" : "input", { bubbles: true }));
      tlTracks(function (t) { return (t * tlPps()).toFixed(1) + "px"; }, tlPps()); tlHead();
    });
    $("tlInspect").addEventListener("change", function (e) {
      var f = e.target.closest("[data-tlfont]");
      if (!f) return;
      var slot = f.dataset.tlfont, v = f.value;
      if (v === "__local") return fontLocal(slot);
      if (v === "__file") return fontFile(slot);
      fontChosen(slot, v);
    });
    $("tl").addEventListener("keydown", tlKey);
    var au = $("audio");
    if (au) ["timeupdate", "seeked", "play", "pause", "loadedmetadata"].forEach(function (n) { au.addEventListener(n, tlHead); });
    window.addEventListener("resize", function () { if (TL.fit) tlPaint(); });
  }
  // HERESY 1868 (Viktor 29.10.2026: «мне нужна реальная DDiT генерация живого видеоклипа, а не просто слайдшоу»): a shot shot by MiniMax H3 from here.
  // 🎬 on a shot: a draft (8 steps) or the final (28), both with the shot's picture as the first frame; «Shoot all» in the bar; each shot's way read every five seconds while any is
  // on its way, on its card and on the timeline; its video in its card, on V1 and in the program monitor
  function shotVid(f) { return "/lab/video/shot.mp4?name=" + encodeURIComponent(state.take.name) + "&f=" + encodeURIComponent(f); }
  function shotThumb(f) { return "/lab/video/shot.jpg?name=" + encodeURIComponent(state.take.name) + "&f=" + encodeURIComponent(f); }
  function vidSlot(s) {
    if (!s.video) return "";
    return '<video class="vd-shotvid" src="' + esc(shotVid(s.video)) + '" poster="' + esc(shotThumb(s.video)) + '" preload="none" playsinline data-tip="' +   // 2890: its player the Studio's (vpAttach mini)
      esc(tr("This shot's video by MiniMax H3")) + (s.video_from && s.video_from.mode ? " · " + esc(tr(s.video_from.mode)) : "") + '"></video>';
  }
  function h3Load() {
    var t = state.take;
    if (!t || t.session || !state.plan || !state.plan.exists) return;
    clearTimeout(state.h3timer);
    api("/video/shots?name=" + encodeURIComponent(t.name)).then(function (b) {
      if (state.take !== t) return;
      var active = (b.jobs || []).filter(function (j) { return j.state === "queued" || j.state === "running"; }).length;
      var fewer = state.h3 && state.h3.active > active;
      state.h3 = { jobs: b.jobs || [], active: active, ready: b.ready, missing: b.missing || [], voice: b.voice };   // HERESY 3517
      h3Paint();
      if (fewer) api("/video/plan?name=" + encodeURIComponent(t.name)).then(function (p) { if (state.take === t && !state.dirty) { state.plan = p; paint(); } });   // a shot came
      if (active) state.h3timer = setTimeout(h3Load, 5000);
    }).catch(function () { if (state.take === t && state.h3 && state.h3.active) state.h3timer = setTimeout(h3Load, 10000); });   // a lab without H3: no chips; HERESY 2265: away while shots go, asked again
  }
  function h3Paint() {
    var by = {};
    ((state.h3 && state.h3.jobs) || []).forEach(function (j) { if (!by[j.i] || j.state === "running") by[j.i] = j; });
    Array.prototype.forEach.call(document.querySelectorAll("#vdShots [data-vdh3]"), function (el) {
      var j = by[el.dataset.vdh3], m = j ? Math.floor(j.since / 60) + ":" + ("0" + (j.since % 60)).slice(-2) : "";
      el.className = "vd-h3" + (j ? " is-" + j.state : "");
      // HERESY 2591 (UIX audit №81: «H3 не вышло: stopped: the worker was sent away mid-shot» in the red chip): «H3 failed», with the reason when the
      // catalog knows the lab's words; the lab's raw words in the tip (the chip is translate=no: its text comes through tr() here)
      var why = j && j.error ? tr(j.error) : "";
      el.textContent = !j ? "" : j.state === "queued" ? tr("H3: queued") : j.state === "running" ? tr("H3: {0}").replace("{0}", m + (j.steps ? " · " + j.step + "/" + j.steps : "")) : why && why !== j.error ? tr("H3 failed: {0}").replace("{0}", why) : tr("H3 failed");
      el.removeAttribute("title");
      if (j && j.error) el.dataset.tip = j.error; else delete el.dataset.tip;
    });
    Array.prototype.forEach.call(document.querySelectorAll("#tlV1 [data-tl]"), function (el) {
      var j = by[el.dataset.tl];
      el.classList.toggle("is-shooting", !!j && (j.state === "queued" || j.state === "running"));
    });
  }
  function shoot(list, mode, hw) {
    var t = state.take;
    if (!t || !list.length) return;
    var prompts = {};
    list.forEach(function (i) { prompts[i] = promptOf(i); });
    settled().then(function () { return api("/video/shoot", { name: t.name, shots: list, prompts: prompts, mode: mode, hw: hw || "" }); })
      .then(function (b) {
        if (hw === "wait") { say(tr("MiniMax H3 waits for a card: the bar says why, with its Stop")); return; }   // HERESY 3020 (the review)
        say(tr("{0} shot(s) to MiniMax H3 ({1})").replace("{0}", (b.queued || []).length).replace("{1}", tr(mode))); h3Load();
      })
      .catch(function (e) {
        // HERESY 3020 (the review: «no card free for MiniMax H3 now» and nothing else): who holds the cards, and a wait for one or Cancel
        if (e.busy && window.HeresyDialog && window.HeresyDialog.cardsBusy) {
          say(e.message, true);
          return window.HeresyDialog.cardsBusy(e.busy).then(function (c) { if (c === "wait" && state.take === t) shoot(list, mode, "wait"); });
        }
        var gone = notHere(e.message);                   // HERESY 3157: once, in the page's words, the button the way to fetch it
        say(gone !== null ? tr("MiniMax H3 is not here: {0}").replace("{0}", gone) : e.message, true);
        if (gone !== null && window.HeresyWeights && window.HeresyWeights.packButton && $("vdStatus")) $("vdStatus").insertAdjacentHTML("beforeend", " " + window.HeresyWeights.packButton("h3"));   // HERESY 2955
      });
  }
  // HERESY 3157: the lab's «MiniMax H3 is not here: FILES (Engine → Models and LoRAs fetches them)» (SeedVR2's the same) came as «MiniMax H3 is not
  // here: MiniMax H3 is not here: …»: the files alone after the catalog's own words, the way to fetch them the button beside it; null: not that refusal
  function notHere(msg) {
    var m = String(msg || "").match(/ is not here: (.*?)(?: \(Engine \u2192 Models and LoRAs fetches them\))?$/);
    return m ? m[1] : null;
  }
  function shootMenu(i, anchor) {
    var s = state.plan && state.plan.shots[i], r = anchor.getBoundingClientRect();
    if (!s || !window.HeresyMenu) return shoot([i], "draft");
    var fmt = state.plan.format, turned = function (w) {   // HERESY 3514: the size said as it is filmed
      return fmt === "9:16" ? w.replace("1280 × 704", "704 × 1280").replace("832 × 480", "480 × 832") : fmt === "1:1" ? w.replace("1280 × 704", "896 × 896").replace("832 × 480", "640 × 640") : w; };
    window.HeresyMenu.open(r.left, r.bottom + 4, [
      { label: "Draft · 8 steps, 1280 × 704", icon: "🎬", action: function () { shoot([i], "draft"); } },   // HERESY 2356: 704p, the faces' own cells
      { label: "Fast · 8 steps, 832 × 480", icon: "🎬", action: function () { shoot([i], "fast"); } },
      { label: "Final · 28 steps, 1280 × 704", icon: "🎞", action: function () { shoot([i], "final"); } }   // HERESY 2361: the draft's size, 28 steps
    ].map(function (x) { x.label = turned(tr(x.label)); x.raw = true; return x; }).concat(window.HeresyVideo.lips ? window.HeresyVideo.lips.items(i) : []).concat(s.video ? [{ sep: true },
      { label: "Upscale · 7B sharp, 1080p", icon: "\u21ee", action: function () { upscale([i], "7b", 1080); } },   // HERESY 1876b
      { label: "Upscale · 7B sharp, 1440p", icon: "\u21ee", action: function () { upscale([i], "7b", 1440); } },
      { label: "Upscale · 7B sharp fp8, 1080p (faster)", icon: "\u21ee", action: function () { upscale([i], "7b-fp8", 1080); } },   // HERESY 2324
      { label: "Upscale · 7B sharp fp8, 720p (twice as fast)", icon: "\u21ee", action: function () { upscale([i], "7b-fp8", 720); } },
      { label: "Upscale · 3B, 1080p (quick)", icon: "\u21ee", action: function () { upscale([i], "3b", 1080); } },
      { sep: true }, { label: "Take its video off", icon: "✕", action: function () {
      api("/video/shot-off", { name: state.take.name, i: i }).then(function (p) { state.plan = p; paint(); }).catch(function (e) { say(e.message, true); });
    } }] : []));
  }
  // HERESY 1876b (Viktor 29.10.2026: «если апскейлер на финал прикрутишь, то с ним сможем вытянуть клип и в 2-4K»): a shot's video made larger by SeedVR2,
  // the shots dealt among the free cards; a chip on each while it goes, its resolution beside it once made; the clip takes the upscale
  function upscale(list, model, res, hw) {
    var t = state.take;
    if (!t || !list.length) return;
    settled().then(function () { return api("/video/upscale", { name: t.name, shots: list, model: model, res: res, hw: hw || "" }); })
      .then(function (b) {
        if (hw === "wait") { say(tr("SeedVR2 waits for a card: the bar says why, with its Stop")); return; }   // HERESY 3020 (the review)
        var n = (b.jobs || []).reduce(function (k, j) { return k + j.shots.length; }, 0), up = $("vdClipUp");
        if (up && up.value !== "seedvr2") { up.value = "seedvr2"; sideKeep("yue2.vdClipUp", "seedvr2"); }   // HERESY 2356: asked for, so the clip takes them
        say(tr("{0} shot(s) to SeedVR2 on {1} card(s)").replace("{0}", n).replace("{1}", (b.jobs || []).length) + " · " + tr("the clip takes SeedVR2's upscales")); srLoad();
      }).catch(function (e) {
        var gone = notHere(e.message);                   // HERESY 3157: as MiniMax H3's; Engine → Models fetches 3B and 7B sharp (not the fp8)
        say(gone !== null ? tr("SeedVR2 is not here: {0}").replace("{0}", gone) : e.message, true);
        if (gone !== null && (model === "3b" || model === "7b") && window.HeresyWeights && window.HeresyWeights.packButton && $("vdStatus"))
          $("vdStatus").insertAdjacentHTML("beforeend", " " + window.HeresyWeights.packButton("upscaler", model));
        // HERESY 3020 (the review: «no card free for SeedVR2 now» and nothing else): who holds the cards, and a wait for one or Cancel
        if (e.busy && window.HeresyDialog && window.HeresyDialog.cardsBusy) window.HeresyDialog.cardsBusy(e.busy).then(function (c) { if (c === "wait" && state.take === t) upscale(list, model, res, "wait"); });
      });
  }
  function upscaleAll() {
    var p = state.plan;
    if (!p || !p.exists) return;
    var list = p.shots.map(function (s, i) { return s.video && !s.video_up ? i : -1; }).filter(function (i) { return i >= 0; });
    if (!list.length) return say(tr("No shot with a video still to upscale"), true);
    // HERESY 2324 (Viktor 10.11.2026: «Вопрос, на скольких шагах ты его херачишь»): which SeedVR2, picked from a menu at the button; 7B sharp first
    var go = function (model, name, res) {
      window.HeresyDialog.confirm(tr(res === 720 ? ASK_UP720 : ASK_UP2).replace("{0}", list.length).replace("{1}", name), { ok: "Upscale all" }).then(function (ok) { if (ok) upscale(list, model, res || 1080); });
    };
    var b = $("vdUpAll"), r = b ? b.getBoundingClientRect() : null;
    if (!r || !window.HeresyMenu) return go("7b", "SeedVR2 7B sharp");
    window.HeresyMenu.open(r.left, r.bottom + 4, [
      { label: "Upscale · 7B sharp, 1080p", icon: "\u21ee", action: function () { go("7b", "SeedVR2 7B sharp"); } },
      { label: "Upscale · 7B sharp fp8, 1080p (faster)", icon: "\u21ee", action: function () { go("7b-fp8", "SeedVR2 7B sharp fp8"); } },
      { label: "Upscale · 7B sharp fp8, 720p (twice as fast)", icon: "\u21ee", action: function () { go("7b-fp8", "SeedVR2 7B sharp fp8", 720); } },
      { label: "Upscale · 3B, 1080p (quick)", icon: "\u21ee", action: function () { go("3b", "SeedVR2 3B"); } }
    ]);
  }
  var ASK_UP720 = "Upscale all {0} shots that have a video with {1} to 720p? The clip scales them to its size.\n\nOn every free card at once, each card loading it once for its share; the clip takes each one as it comes.";
  var ASK_UP2 = "Upscale all {0} shots that have a video with {1} to 1080p?\n\nOn every free card at once, each card loading it once for its share; the clip takes each one as it comes.";
  var ASK_UP = "Upscale all {0} shots that have a video with SeedVR2 7B sharp to 1080p?\n\nOn the free cards, about four minutes for a shot of four seconds; the clip takes each one as it comes. A shot's 🎬 menu has 1440p and the quick 3B.";
  function srLoad() {
    var t = state.take;
    if (!t || t.session || !state.plan || !state.plan.exists) return;
    clearTimeout(state.srtimer);
    api("/video/upscale?name=" + encodeURIComponent(t.name)).then(function (b) {
      if (state.take !== t) return;
      var active = (b.jobs || []).filter(function (j) { return j.state === "running"; }).length, fewer = state.sr && state.sr.active > active;
      state.sr = { jobs: b.jobs || [], active: active };
      srPaint();
      if (fewer) api("/video/plan?name=" + encodeURIComponent(t.name)).then(function (p) { if (state.take === t && !state.dirty) { state.plan = p; paint(); } });   // an upscale came
      if (active) state.srtimer = setTimeout(srLoad, 8000);
    }).catch(function () { if (state.take === t && state.sr && state.sr.active) state.srtimer = setTimeout(srLoad, 10000); });   // a lab without the upscaler: no chips; HERESY 2265: asked again
  }
  function srPaint() {
    var by = {};
    ((state.sr && state.sr.jobs) || []).forEach(function (j) { (j.shots || []).forEach(function (i) { by[i] = j; }); });
    Array.prototype.forEach.call(document.querySelectorAll("#vdShots [data-vdsr]"), function (el) {
      var j = by[el.dataset.vdsr], m = j ? Math.floor(j.since / 60) + ":" + ("0" + (j.since % 60)).slice(-2) : "";
      el.className = "vd-h3 vd-sr" + (j ? " is-" + j.state : "");
      el.textContent = !j ? "" : j.state === "running" ? tr("Upscale: {0}").replace("{0}", m + " \u00b7 " + j.made + "/" + j.shots.length) :
        j.state === "failed" ? (j.error && tr(j.error) !== j.error ? tr("Upscale failed: {0}").replace("{0}", tr(j.error)) : tr("Upscale failed")) : "";   // HERESY 2591
      if (j && j.state === "failed" && j.error) el.dataset.tip = j.error; else delete el.dataset.tip;
    });
  }
  // HERESY 1913 (Viktor 30.10.2026: «доведения Видеографа до работоспособного состояния»): the Artist draws the plan's shots itself (lab/frames_job.py),
  // two at a time: a shot with the hero from the hero's picture (Qwen-Image 2.1, then 2512 over it at 0.35), the others by 2512 from their scene
  var HERO_PICK = 9999;
  var HERO_TIP = "Is the hero in this shot? Pressed: drawn from the hero's picture; not pressed: from the scene's words alone";
  // HERESY 2356: a shot whose scene names the hero (the first words of his own, «Buratino») is his by default too, sung or not: drawn from words,
  // 2512 gave «Буратино» in the doorway a button nose (likeness 0.69 against 0.84 for the shots drawn from his picture)
  function namesHero(s) {
    var h = state.plan && state.plan.hero, w = h && h.words ? String(h.words).split(",")[0].trim().toLowerCase() : "";
    return !!w && w.split(/\s+/).length <= 4 && String((s.scene || {}).shot || "").toLowerCase().indexOf(w) >= 0;
  }
  // HERESY 3493: his by default only where the plan has a hero. With none, «every shot is drawn from its words» was said, yet every sung shot counted
  // as his and «Draw the shots» refused; a shot marked by hand as the hero's still asks for his picture first
  function heroIn(i) { var s = state.plan && state.plan.shots[i]; return !!s && (typeof s.hero === "boolean" ? s.hero : !!state.plan.hero && (!!s.sung || namesHero(s))); }
  function heroToggle(i) {
    return '<button type="button" class="btn ghost small icon-only vd-herotg" data-vdherotg="' + i + '" aria-pressed="' + (heroIn(i) ? "true" : "false") + '" data-tip="' + esc(tr(HERO_TIP)) + '" aria-label="' + esc(tr(HERO_TIP)) + '">' + vdIco("user", "\ud83d\udc64") + "</button>";
  }
  function heroFlip(i, btn) {
    var s = state.plan && state.plan.shots[i];
    if (!s) return;
    s.hero = !heroIn(i); state.dirty = true; $("vdSave").disabled = state.busy;
    btn.setAttribute("aria-pressed", s.hero ? "true" : "false");
  }
  // HERESY 2356: the hero's own words (his picture's prompt up to where the place begins, as the lab read it; his to change) and whether he has a
  // person's skin (2512's Skin Detailer only then): «Буратино»'s wood got pores and a man's lines from it
  var NOT_SKIN = /\b(?:wood(?:en)?|carved|puppet|marionette|doll|robot|android|cyborg|statue|sculpture|clay|plasticine|metal(?:lic)?|toy|plush|cartoon|animated|anime|creature|animal|dog|cat|fox|wolf|bear|bird|skeleton|mannequin|porcelain|figurine|stone|golem|alien|monster|lego|dragon)\b/i;
  function heroWordsPaint(h) {
    var box = $("vdHeroWordsBox"), ta = $("vdHeroWords"), sk = $("vdHeroSkin");
    if (!box || !ta) return;
    box.hidden = !h;
    if (!h) return;
    var key = h.photos ? "photos/" + h.agreed : h.run + "/" + h.file;   // HERESY 3516
    if (document.activeElement !== ta && !(state.dirty && box.dataset.hero === key)) ta.value = h.words || "";
    box.dataset.hero = key;
    if (sk) sk.hidden = !!h.photos;                       // HERESY 3516: a person's own photographs: a person's skin
    var human = state.heroHuman !== undefined ? state.heroHuman : (typeof h.human === "boolean" ? h.human : !NOT_SKIN.test(ta.value));
    if (sk) sk.setAttribute("aria-pressed", human ? "true" : "false");
  }
  function heroPaint() {
    var el = $("vdHero"), h = state.plan && state.plan.hero;
    heroWordsPaint(h);                                    // HERESY 2356
    if (!el) return;
    var ph = window.HeresyVideo && window.HeresyVideo.photos ? window.HeresyVideo.photos.row() : { pics: "", more: "", gone: "" };   // HERESY 3516: from his own photographs
    el.innerHTML = (h && h.photos ? ph.pics : h ? '<img class="vd-hero-pic" src="/lab/artist/file?id=' + encodeURIComponent(h.run) + "&file=" + encodeURIComponent("thumbs/" + String(h.file).replace(/\.png$/, ".jpg")) + '" alt="" />'
      : '<span class="vd-none">' + esc(tr("No hero yet: every shot is drawn from its words")) + "</span>") +
      '<button type="button" class="btn ghost small" data-vdheropick="1">' + esc(tr(h ? "Another hero" : "Pick the hero")) + "</button>" + ph.more +
      (h ? '<button type="button" class="btn ghost small" data-vdherooff="1">' + esc(tr("Take the hero off")) + "</button>" : "") + ph.gone;
  }
  function heroOff() {
    var t = state.take;
    if (!t) return;
    settled().then(function () { return api("/video/hero", { name: t.name, off: true }); })
      .then(function (q) { if (state.take !== t) return; state.plan = q; paint(); say(tr("the hero is taken off")); }).catch(function (e) { say(e.message, true); });
  }
  // HERESY 2356: a plan cut before 2356 (shots of up to 12 s) made ready for H3 at 1280 × 704: each shot longer than one pass (5.17 s, stretched by at
  // most 12 %) cut in pieces of one pass; the first keeps its picture and video, the others get their own pictures from «Draw the shots»
  var LONG_S = 124 / 24 * 1.12;
  function splitLong() {
    var t = state.take, p = state.plan;
    if (!t || !p || !p.exists) return;
    settled().then(function () { return api("/video/split-long", { name: t.name }); }).then(function (q) {
      if (state.take !== t) return;
      state.plan = q; state.dirty = false; paint();
      say(q.split ? tr("{0} long shot(s) cut into pieces of one H3 pass: draw their pictures with 🎨").replace("{0}", q.split) : tr("No shot is longer than one H3 pass"));
    }).catch(function (e) { say(e.message, true); });
  }
  function drawAll() {
    var p = state.plan, t = state.take;
    if (!p || !p.exists || !t) return;
    if (state.frames && state.frames.state === "running") {
      return api("/video/frames-cancel", { name: t.name }).then(function (b) { state.frames = b; framesPaint(); say(tr("the drawing stops after the shots on the cards")); })
        .catch(function (e) { say(e.message, true); });
    }
    var empty = p.shots.map(function (s, i) { return s.frame ? -1 : i; }).filter(function (i) { return i >= 0; });
    var list = empty.length ? empty : p.shots.map(function (s, i) { return i; });
    var heroes = list.filter(heroIn);
    if (heroes.length && !p.hero) return say(tr("Pick the hero's picture first: «The look of the clip» → The hero"), true);
    var ask = empty.length ? tr(DRAW_EVERY.on ? ASK_DRAW : ASK_DRAW_ONE).replace("{0}", list.length).replace("{1}", heroes.length) : tr(ASK_REDRAW).replace("{0}", list.length);
    var stale = function () { return state.take !== t || state.plan !== p; };
    // HERESY 3574 (A-54: the drawing was taken on with no painter here and then «drew 0 of 8»): asked first, said with the way there
    api("/video/frames?name=" + encodeURIComponent(t.name)).then(function (b) {
      if (stale()) return false;
      state.frames = b; framesPaint();
      if ((b.missing || {})[heroes.length ? "hero" : "words"]) {
        say(""); if (window.HeresyWeights && window.HeresyWeights.packSay) window.HeresyWeights.packSay($("vdStatus"), tr("The pictures need Qwen-Image, which is not all here."), "qwen");
        else say(b.missing[heroes.length ? "hero" : "words"], true);
        return false;
      }
      return window.HeresyDialog.confirm(ask, { ok: "Draw" });
    }).then(function (ok) {
      if (!ok || state.take !== t) return;
      var prompts = {};
      list.forEach(function (i) { prompts[i] = picturePromptOf(i); });
      var ask = { name: t.name, shots: list, prompts: prompts, heroes: heroes };
      if (DRAW_EVERY.on) ask.cards = "all";               // G10-3: the option on; off, the request as before
      settled().then(function () { return api("/video/frames", ask); })
        .then(function (b) { state.frames = b; framesPaint(); say(tr("the Artist: {0} of {1}").replace("{0}", b.done || 0).replace("{1}", b.total || list.length)); framesLoad(); })
        .catch(function (e) { say(e.message, true); });
    }).catch(function (e) { say(e.message, true); });
  }
  // HERESY 2322: on every free card at once, each card's painter loaded once for its share
  var ASK_DRAW = "The Artist draws the {0} shots that have no picture yet?\n\n{1} of them with the hero: Qwen-Image 2.1 from the hero's picture, then 2512 over it; the others by 2512 from their scene. On every free card at once, each card loading its painter once for all its shots; each picture goes into its shot as it comes.";
  var ASK_REDRAW = "Every shot has its picture. Draw all {0} again? The pictures they have are put aside, not deleted.";
  // G10-3 (Viktor 28.11.2026 on 2322: «оставить опцией (по умолчанию выключено)»): every free card only when the toggle beside 🎨 is pressed (kept in
  // this browser); off, one card, its painter loaded once for all the shots, the other cards left to the songs and the rest
  var ASK_DRAW_ONE = "The Artist draws the {0} shots that have no picture yet?\n\n{1} of them with the hero: Qwen-Image 2.1 from the hero's picture, then 2512 over it; the others by 2512 from their scene. On one free card, its painter loaded once for all the shots; each picture goes into its shot as it comes.";
  var EVERY_TIP = "Every free card: the shots drawn on every free card at once, each card loading its painter once for its share. Not pressed: one card, the other cards left to the songs and the rest";
  var DRAW_EVERY = { on: false };
  function drawEveryMount() {
    var at = $("vdDrawAll");
    if (!at || $("vdDrawEvery")) return;
    try { DRAW_EVERY.on = localStorage.getItem("yue2.vdDrawEvery") === "1"; } catch (e) { /* private window */ }
    var b = document.createElement("button");
    b.type = "button"; b.id = "vdDrawEvery"; b.className = "btn ghost small icon-only";
    b.setAttribute("aria-pressed", DRAW_EVERY.on ? "true" : "false");
    b.setAttribute("aria-label", "Every free card"); b.dataset.tip = EVERY_TIP;
    b.innerHTML = vdIco("layers", "\u29c9");
    b.addEventListener("click", function () {
      DRAW_EVERY.on = !DRAW_EVERY.on; b.setAttribute("aria-pressed", DRAW_EVERY.on ? "true" : "false");
      try { if (DRAW_EVERY.on) localStorage.setItem("yue2.vdDrawEvery", "1"); else localStorage.removeItem("yue2.vdDrawEvery"); } catch (e) { /* private window */ }
    });
    at.insertAdjacentElement("afterend", b);
  }
  function framesLoad() {
    var t = state.take;
    if (!t || t.session || !state.plan || !state.plan.exists) return;
    clearTimeout(state.frtimer);
    api("/video/frames?name=" + encodeURIComponent(t.name)).then(function (b) {
      if (state.take !== t) return;
      var more = !!state.frames && (b.done || 0) > (state.frames.done || 0), ended = !!state.frames && state.frames.state === "running" && b.state !== "running";
      state.frames = b; framesPaint();
      if (more || ended) api("/video/plan?name=" + encodeURIComponent(t.name)).then(function (p) { if (state.take === t && !state.dirty) { state.plan = p; paint(); } });   // a picture came
      if (b.state === "running") state.frtimer = setTimeout(framesLoad, 5000);
    }).catch(function () { if (state.take === t && state.frames && state.frames.state === "running") state.frtimer = setTimeout(framesLoad, 10000); });   // HERESY 2265: asked again
  }
  function framesPaint() {
    var b = state.frames || {}, btn = $("vdDrawAll"), el = $("vdFrames");
    if (btn) {                                            // HERESY 2588 (UIX audit №75): an icon, its name in its label and tip (the walker translates them)
      var drawing = b.state === "running";
      if (btn.dataset.ico !== (drawing ? "stop" : "draw")) { btn.dataset.ico = drawing ? "stop" : "draw"; btn.innerHTML = vdIco(drawing ? "stop-circle" : "palette", drawing ? "\u25a0" : "\ud83c\udfa8"); }
      btn.setAttribute("aria-label", drawing ? "Stop drawing" : "Draw the shots");
      btn.dataset.tip = drawing ? "Stop drawing" : DRAW_TIP;
    }
    if (!el) return;
    var errs = b.errors || [];
    el.textContent = b.state === "running" ? tr("the Artist: {0} of {1}").replace("{0}", b.done || 0).replace("{1}", b.total || 0) +
        (b.step && b.of ? " · " + (b.painter || (b.step === "hero" ? "Qwen-Image 2.1" : "Qwen-Image 2512")) + " " + (b.painted || 0) + "/" + b.of + ((b.cards || []).length ? " · GPU " + b.cards.join(", ") : "") : "")   // HERESY 2322
      : b.state ? tr("the Artist drew {0} of {1}").replace("{0}", b.done || 0).replace("{1}", b.total || 0) + (errs.length ? " · " + tr("{0} failed").replace("{0}", errs.length) + ": " + errs[0].error : "") : "";   // HERESY 3574: the reason in sight, all of them in the tip
    el.title = errs.map(function (x) { return (x.i + 1) + ": " + x.error; }).join("\n");
  }
  function shootAll() {
    var p = state.plan;
    if (!p || !p.exists) return;
    var list = p.shots.map(function (s, i) { return i; });
    var long = p.shots.filter(function (s) { return s.t1 - s.t0 > LONG_S; }).length;   // HERESY 2356: a seam every 5 s unless cut first
    window.HeresyDialog.confirm(tr(ASK_ALL).replace("{0}", list.length) + (long ? "\n\n" + tr(ASK_LONG).replace("{0}", long) : ""), { ok: "Shoot all" }).then(function (ok) { if (ok) shoot(list, "draft"); });
  }
  var ASK_ALL = "Shoot all {0} shots with MiniMax H3 as drafts?\n\nOn the free cards, a few minutes a shot; the clip takes each shot's video as it comes.";
  var DRAW_TIP = "The Artist draws every shot that has no picture yet: the hero's shots from the hero's picture (Qwen-Image 2.1, then 2512 over it), the others by 2512 from their scene; each picture goes into its shot as it comes";   // HERESY 2588: #vdDrawAll's own
  var ASK_LONG = "{0} of them are longer than one pass of H3 at 1280 × 704 (about 5 s): each would get a seam every 5 s. «✂ Cut the long shots» first cuts them cleanly.";
  if (window.HeresyScreens) window.HeresyScreens.on(tlScreenPaint);   // HERESY 2900: a screen added or gone
  function wire() {
    tlScreenPaint();                                     // HERESY 2900: the program monitor's button by the screens
    if (!$("view-video") || wire.done) return;
    wire.done = true;
    vpAttach($("vdAnimVideo")); vpAttach($("vdClipVideo"));   // HERESY 1860
    plus("wire");                                         // HERESY 3513
    if ($("vdFilmStop")) $("vdFilmStop").addEventListener("click", filmStop);
    // HERESY 2592 (UIX audit №80, №97: eight lists of the system's own in «Animatic and clip», the cuts' list in the bar): the Studio's overlay picker
    // (heresy-menu.js HeresyChoices), the select kept as what the code reads and writes, a button standing for it; the shots' own lists stay as they are
    if (window.HeresyChoices) ["vdCutsOn", "vdPlaces", "vdFormat", "vdClipWords", "vdClipTitleStyle", "vdClipBetween", "vdClipEvery", "vdClipShape", "vdClipReframe", "vdClipMatch", "vdClipUp"].forEach(function (id) {
      var s = $(id);
      if (s) { s.dataset.hcPick = "1"; window.HeresyChoices.enhance(s); }
    });
    if ($("vdEmptyGo")) $("vdEmptyGo").addEventListener("click", function () { if (this.dataset.how === "make") $("vdMake").click(); else if ($("vdFindOpen")) $("vdFindOpen").click(); });   // HERESY 2590
    tlWire();                                             // HERESY 1864
    document.addEventListener("keydown", histKey);        // HERESY 2268: the plan's history from anywhere in the room
    $("vdSideList").addEventListener("click", function (e) {   // HERESY 1861: the mini library
      var p = e.target.closest("[data-vdside-play]"), t = e.target.closest("[data-vdside-take]");
      if (!t) return;
      var name = t.dataset.vdsideTake;
      if (p) return sideOpen(name, function () { return sidePlay(p.dataset.vdsidePlay); });
      if (t.dataset.vdsideShot != null) { var si = +t.dataset.vdsideShot; return sideOpen(name, function () { return sideShot(si); }); }
      sideOpen(name);
    });
    $("vdSideList").addEventListener("keydown", function (e) { if ((e.key === "Enter" || e.key === " ") && e.target.matches(".vd-tile[role=button]")) { e.preventDefault(); e.target.click(); } });
    $("vdSideList").addEventListener("error", function (e) { if (e.target.tagName === "IMG") e.target.remove(); }, true);   // no picture, no cover: the tile's ground
    $("vdSideTabs").addEventListener("click", function (e) { var b = e.target.closest("[data-vdside]"); if (!b) return; SIDE.filter = b.dataset.vdside; sideKeep("yue2.vdSideFilter", SIDE.filter === "all" ? "" : SIDE.filter); sidePaint(); });
    $("vdSideSearch").addEventListener("input", function () { SIDE.q = this.value; sidePaint(); });
    $("vdWide").addEventListener("click", function () { SIDE.wide = !SIDE.wide; sideKeep("yue2.vdSideWide", SIDE.wide ? "1" : ""); sidePaint(); });
    $("vdFold").addEventListener("click", function () { sideShow(false); });
    var vdIco = $("vdUnfold").querySelector(".lib-unfold-icon");   // HERESY 2893: the rail's arrow, as the Takes rail has it
    if (vdIco && window.HeresyIcons) vdIco.innerHTML = window.HeresyIcons.svg("expand");
    // HERESY 2893: the rail spans the workspace from under the bar to its foot, as the takes' rail does, whatever the room below holds
    var railFit = function () {
      var ws = document.querySelector(".workspace"), s = $("vdSide");
      if (!ws || !s) return;
      var r = ws.getBoundingClientRect();
      s.style.setProperty("--vd-rail-t", Math.round(r.top) + "px");
      s.style.setProperty("--vd-rail-b", Math.max(0, Math.round(window.innerHeight - r.bottom)) + "px");
    };
    window.addEventListener("resize", railFit);
    if (window.ResizeObserver && document.querySelector(".workspace")) new ResizeObserver(railFit).observe(document.querySelector(".workspace"));
    railFit();
    $("vdUnfold").addEventListener("click", function () { sideShow(true); });
    $("vdSide").addEventListener("mouseenter", function () { clearTimeout(SIDE.hide); if (SIDE.folded) SIDE.show = setTimeout(function () { sideShow(true); }, 160); });   // HERESY 1940
    $("vdSide").addEventListener("mouseleave", function () {
      clearTimeout(SIDE.show);
      SIDE.hide = setTimeout(function () { var a = document.activeElement; if (!a || !$("vdSide").contains(a) || a === $("vdUnfold") || a.tagName === "BUTTON") sideShow(false); }, 450);
    });
    RuachEsc.on($("vdSide"), function () { sideShow(false); }, { when: function () { return !SIDE.folded && $("vdSide").contains(document.activeElement); } });
    document.addEventListener("pointerdown", function (e) { if (!SIDE.folded && !$("vdSide").contains(e.target)) sideShow(false); }, true);
    sideKeep("yue2.vdSideFolded", "");                // the old remembered fold, gone (1940)
    try { if (localStorage.getItem("yue2.vdTheatre") === "1") vpTheatre(true); } catch (e) { /* private window */ }
    $("vdFind").addEventListener("input", function () { find(this.value); });
    $("vdFind").addEventListener("keydown", function (e) {   // HERESY 1940: Esc closes the window, Enter takes the first take, ↓ into the list
      if (e.key === "Enter") { var h = document.querySelector("#vdFound .vd-hit"); if (h) { e.preventDefault(); h.click(); } }
      else if (e.key === "ArrowDown") { var f = document.querySelector("#vdFound .vd-hit"); if (f) { e.preventDefault(); f.focus(); } }
    });
    RuachEsc.on($("vdFindWin"), findClose);
    $("vdFindOpen").addEventListener("click", findOpen);
    $("vdFindOpen").addEventListener("focus", function () { if ($("vdFindWin").hidden) findOpen(); });   // HERESY 1945: the head's field opens the window
    $("vdFindWin").addEventListener("click", function (e) { if (e.target === this) findClose(); });
    $("vdFindWs").addEventListener("click", function (e) {
      var b = e.target.closest("[data-vdws]");
      if (!b) return;
      FIND.ws = b.dataset.vdws; sideKeep("yue2.vdFindWs", FIND.ws); findWs(); find($("vdFind").value); $("vdFind").focus();
    });
    $("vdFindWin").addEventListener("keydown", function (e) {
      var hit = e.target.closest ? e.target.closest(".vd-hit") : null;
      if (!hit || (e.key !== "ArrowDown" && e.key !== "ArrowUp")) return;
      e.preventDefault();
      var n = e.key === "ArrowDown" ? hit.nextElementSibling : hit.previousElementSibling;
      if (n && n.classList.contains("vd-hit")) n.focus(); else if (e.key === "ArrowUp") $("vdFind").focus();
    });
    fullPaint();
    $("vdFull").addEventListener("click", function () { vdSetFull(!vdIsFull()); });
    document.addEventListener("fullscreenchange", function () { if (!document.fullscreenElement && vdIsFull()) vdSetFull(false); });
    window.addEventListener("keydown", function (e) {      // on the window, before the DAW's F11 on the document: in this room F11 is this room's
      if (document.body.dataset.tab !== "video") return;
      if (e.key !== "F11" || e.ctrlKey || e.altKey || e.metaKey || e.shiftKey) return;
      e.preventDefault(); e.stopPropagation(); vdSetFull(!vdIsFull());
    }, true);
    window.addEventListener("keydown", function (e) {      // Ctrl+K finds a take; Alt+← → walk the shots: on the window, before the player's ← → (5 s) on the document
      if (document.body.dataset.tab !== "video") return;
      if ((e.ctrlKey || e.metaKey) && !e.altKey && !e.shiftKey && e.code === "KeyK") { e.preventDefault(); e.stopPropagation(); findOpen(); return; }
      if (e.altKey && !e.ctrlKey && !e.metaKey && (e.key === "ArrowLeft" || e.key === "ArrowRight") && state.plan && state.plan.exists &&
          !/^(INPUT|TEXTAREA|SELECT)$/.test((e.target && e.target.tagName) || "")) {
        e.preventDefault(); e.stopPropagation(); paneShow("shots"); shotCur((state.cur || 0) + (e.key === "ArrowLeft" ? -1 : 1));
      }
    }, true);
    new MutationObserver(function () { if (vdIsFull() && document.body.dataset.tab !== "video") vdSetFull(false); }).observe(document.body, { attributes: true, attributeFilter: ["data-tab"] });
    $("vdTabs").addEventListener("click", function (e) { var b = e.target.closest("[data-vdtab]"); if (b) paneShow(b.dataset.vdtab); });
    $("vdPrev").addEventListener("click", function () { shotCur((state.cur || 0) - 1); });
    $("vdNext").addEventListener("click", function () { shotCur((state.cur || 0) + 1); });
    try { paneShow(localStorage.getItem("yue2.vdPane") || "edit"); } catch (e) { paneShow("edit"); }   // HERESY 1961: the edit room first
    $("vdFound").addEventListener("click", function (e) {
      var b = e.target.closest("[data-vdtake]");
      if (!b) return;
      $("vdFind").value = ""; findClose();             // HERESY 1940
      if (window.ruachOpenTake) window.ruachOpenTake(b.dataset.vdtake);
      var t = window.ruachCurrentTake ? window.ruachCurrentTake() : null;
      if (t) window.HeresyVideo.take(t);
    });
    $("vdMake").addEventListener("click", make);
    $("vdWrite").addEventListener("click", function () { if (WRITING) writeStop(); else write(); });
    $("vdSave").addEventListener("click", save);
    $("vdExport").addEventListener("click", storyboard);
    if ($("vdCutsOn")) $("vdCutsOn").addEventListener("change", function () { cutsOn(this.value); });   // HERESY 1947; 2262: how strictly
    if ($("vdEditZip")) $("vdEditZip").addEventListener("click", editExport);   // HERESY 1946
    if ($("vdAnimatic")) $("vdAnimatic").addEventListener("click", animMake);   // HERESY 1837
    if ($("vdClip")) $("vdClip").addEventListener("click", clipMake);   // HERESY 1838
    if ($("vdShootAll")) $("vdShootAll").addEventListener("click", shootAll);   // HERESY 1868
    if ($("vdUpAll")) $("vdUpAll").addEventListener("click", upscaleAll);   // HERESY 1876b
    if ($("vdDrawAll")) $("vdDrawAll").addEventListener("click", drawAll);   // HERESY 1913
    drawEveryMount();                                       // G10-3: the key frames on every free card, off by default
    if ($("vdSplitLong")) $("vdSplitLong").addEventListener("click", splitLong);   // HERESY 2356
    try { state.clipLyrics = localStorage.getItem("yue2.vdClipLyrics") === "1"; if ($("vdClipBetween")) $("vdClipBetween").value = localStorage.getItem("yue2.vdClipBetween") || "cut"; } catch (e) { /* private window */ }   // HERESY 1916
    try { state.clipTitles = localStorage.getItem("yue2.vdClipTitles") === "1"; } catch (e) { /* private window */ }   // HERESY 1948
    if ($("vdClipTitles")) {
      $("vdClipTitles").setAttribute("aria-pressed", state.clipTitles ? "true" : "false");
      if ($("vdVoice")) {                                 // HERESY 2963: the clip's voice, chosen, moved, taken off
        $("vdVoice").addEventListener("click", function (e) { var b = e.target.closest("[data-vdvoice]"); if (!b) return; if (b.dataset.vdvoice === "off") voiceSend({ off: true }); else voicePick(); });
        $("vdVoice").addEventListener("change", function (e) { if (e.target.id === "vdVoiceAt" || e.target.id === "vdVoiceDuck") voiceKnob(); });
      }
      $("vdClipTitles").addEventListener("click", function () { state.clipTitles = !state.clipTitles; this.setAttribute("aria-pressed", state.clipTitles ? "true" : "false"); sideKeep("yue2.vdClipTitles", state.clipTitles ? "1" : ""); });
    }
    if ($("vdClipLyrics")) {
      $("vdClipLyrics").setAttribute("aria-pressed", state.clipLyrics ? "true" : "false");
      $("vdClipLyrics").addEventListener("click", function () { state.clipLyrics = !state.clipLyrics; this.setAttribute("aria-pressed", state.clipLyrics ? "true" : "false"); sideKeep("yue2.vdClipLyrics", state.clipLyrics ? "1" : ""); });
    }
    if ($("vdClipBetween")) $("vdClipBetween").addEventListener("change", function () { sideKeep("yue2.vdClipBetween", this.value === "cut" ? "" : this.value); });
    try { if ($("vdClipShape")) $("vdClipShape").value = localStorage.getItem("yue2.vdClipShape") || "16:9"; } catch (e) { /* private window */ }   // HERESY 1917
    if ($("vdClipShape")) $("vdClipShape").addEventListener("change", function () { if (!ownShape(state.plan)) sideKeep("yue2.vdClipShape", this.value === "16:9" ? "" : this.value); clipLoad(); });   // HERESY 3514: a shaped plan's list is its own
    [["vdClipEvery", "yue2.vdClipEvery", "sections"], ["vdClipReframe", "yue2.vdClipReframe", "hand"], ["vdClipTitleStyle", "yue2.vdClipTitleStyle", "centre"], ["vdClipWords", "yue2.vdClipWords", "lines"], ["vdClipMatch", "yue2.vdClipMatch", "none"], ["vdClipUp", "yue2.vdClipUp", "lanczos"]].forEach(function (x) {   // HERESY 2356: the upscale   // HERESY 2243, 2244, 2246; 2248, 2249
      var el = $(x[0]);
      if (!el) return;
      try { el.value = localStorage.getItem(x[1]) || x[2]; if (!el.value) el.value = x[2]; } catch (e) { /* private window */ }
      el.addEventListener("change", function () { sideKeep(x[1], this.value === x[2] ? "" : this.value); });
    });
    try { state.clipDraft = localStorage.getItem("yue2.vdClipDraft") === "1"; } catch (e) { /* private window */ }   // HERESY 2245
    if ($("vdClipDraft")) {
      $("vdClipDraft").setAttribute("aria-pressed", state.clipDraft ? "true" : "false");
      $("vdClipDraft").addEventListener("click", function () { state.clipDraft = !state.clipDraft; this.setAttribute("aria-pressed", state.clipDraft ? "true" : "false"); sideKeep("yue2.vdClipDraft", state.clipDraft ? "1" : ""); clipLoad(); });
    }
    if ($("vdClipLook")) $("vdClipLook").addEventListener("click", looksOpen);   // HERESY 2010
    if ($("vdTitleLook")) $("vdTitleLook").addEventListener("click", tlkOpen);   // HERESY 3475
    lookPaint();
    document.addEventListener("mousedown", function (e) { if (pickAt >= 0 && !e.target.closest("#vdPick, [data-vdpic], [data-vdheropick]")) pickClose(); });
    window.addEventListener("scroll", function (e) { if (pickAt >= 0 && !(e.target.closest && e.target.closest("#vdPick"))) pickClose(); }, true);
    $("view-video").addEventListener("input", function (e) { if (e.target.matches("textarea, select.vd-move, select.vd-into, #vdClipTitle, #vdAuthor, #vdVerse, #vdPlaces")) { state.dirty = true; $("vdSave").disabled = state.busy; } });   // HERESY 1844: a move chosen too; 2356: the places
    $("view-video").addEventListener("click", function (e) {
      var pc = e.target.closest("[data-vdpic]"), pr = e.target.closest("[data-vdrun]");   // HERESY 1838: a shot's picture
      if (pc) { if (pickAt === +pc.dataset.vdpic) pickClose(); else pickOpen(+pc.dataset.vdpic, pc); return; }
      if (pr) { pickRun(pr.dataset.vdrun, pr.dataset.vdfile); return; }
      var ar = e.target.closest("[data-vdart]");          // HERESY 1839
      if (ar) { toArtist(+ar.dataset.vdart); return; }
      if (e.target.closest("[data-vdpickdisk]")) { pickDisk(); return; }
      if (e.target.closest("[data-vdpickoff]")) { pickOff(); return; }
      if (e.target.closest("[data-vdpickx]")) { pickClose(); return; }
      if (e.target.closest("[data-vdpickgo]")) {             // HERESY 3514
        pickClose();
        if (window.HeresyVideo.film) window.HeresyVideo.film.close();
        var at = document.querySelector('.topbar [data-tab="artist"]');
        if (at) at.click();
        return;
      }
      var hp = e.target.closest("[data-vdheropick]"), ho = e.target.closest("[data-vdherooff]"), ht = e.target.closest("[data-vdherotg]");   // HERESY 1913
      if (hp) { if (pickAt === HERO_PICK) pickClose(); else pickOpen(HERO_PICK, hp); return; }
      if (ho) { heroOff(); return; }
      var hs = e.target.closest("[data-vdheroskin]");      // HERESY 2356: the hero's skin, his to say
      if (hs) { state.heroHuman = hs.getAttribute("aria-pressed") !== "true"; hs.setAttribute("aria-pressed", state.heroHuman ? "true" : "false"); state.dirty = true; $("vdSave").disabled = state.busy; return; }
      if (ht) { heroFlip(+ht.dataset.vdherotg, ht); return; }
      var shb = e.target.closest("[data-vdshoot]");          // HERESY 1868
      if (shb) { shootMenu(+shb.dataset.vdshoot, shb); return; }
      var pl = e.target.closest("[data-vdplay]"), cp = e.target.closest("[data-vdcopy]");   // HERESY 1830
      if (pl) { play(+pl.dataset.vdplay); return; }
      if (cp) { copyPrompt(+cp.dataset.vdcopy); return; }
      var b = e.target.closest("[data-vdgo]");
      if (b) { paneShow("shots"); shotCur(+b.dataset.vdgo); }   // HERESY 1940: its tab
    });
    $("view-video").addEventListener("dblclick", function (e) { var b = e.target.closest("[data-vdgo]"); if (b) play(+b.dataset.vdgo); });   // HERESY 1830
    var a = $("audio");
    if (a) ["timeupdate", "seeked", "play", "pause", "emptied", "loadedmetadata"].forEach(function (n) { a.addEventListener(n, function () { follow(); }); });
    document.addEventListener("play", owner, true);        // HERESY 1860; 2392: one sound in the room, every player of the page heard (play does not bubble)
    $("vdMonitors").addEventListener("click", function (e) {   // HERESY 2392: the left viewer's switch, the one-viewer switch, the light copy
      var s = e.target.closest("[data-vdsrc]"), o = e.target.closest("[data-vdone]");
      var x = e.target.closest("[data-vdother]");          // HERESY 3514: a clip of another shape
      if (x) return otherShow(x.dataset.vdother, !!x.dataset.vddraft);
      if (s) return srcShow(s.dataset.vdsrc);
      if (o) return monOne(o.dataset.vdone);
      if (e.target.closest("#vdLight")) lightSet(!MON.light);
    });
    stallWatch($("vdClipVideo"));                         // HERESY 2395
    $("view-video").addEventListener("input", function (e) { if (e.target.matches("#vdClipTitle, #vdCredits, #vdAuthor, #vdVerse")) tlPaint(); });   // HERESY 2393: ST1 as written
    $("view-video").addEventListener("change", function (e) { if (e.target.matches("#vdClipTitleStyle, #vdClipWords")) tlPaint(); });
    $("view-video").addEventListener("click", function (e) { if (e.target.closest("#vdClipTitles, #vdClipLyrics")) setTimeout(tlPaint, 0); });
    monOne("src"); srcPaint();
  }
  window.HeresyVideo = {
    kit: { state: state, api: api, say: say, tr: tr, esc: esc, settled: settled, paint: paint, write: write, collect: collect, attach: vpAttach, show: srcShow, srcPaint: srcPaint, one: monOne,
      clipVal: clipVal, clipSay: clipSay, lookSent: lookSent, now: tlNow, clock: vpClock, side: sideSoon, plus: function (m) { PLUS.push(m); },   // HERESY 3513
      make: make, clipBody: clipBody, clipLoad: clipLoad, heroIn: heroIn, picture: picturePromptOf, prompt: promptOf, written: written, pane: paneShow, shot: shotCur,   // HERESY 3514
      pick: function (a, then) { pickOpen(HERO_PICK, a, then); }, unpick: pickClose,
      films: function () { var el = document.activeElement; if (!(el && $("vdBody") && $("vdBody").contains(el) && el.matches("input, textarea"))) paneShow("films"); },   // where a film just made stands large enough to be seen
      jobs: function () { framesLoad(); h3Load(); } },
    reload: function () { wire(); sideLoad(); var t = window.ruachCurrentTake ? window.ruachCurrentTake() : null; if (t !== state.take) { state.take = t; load(); } else paint(); },
    take: function (t) { wire(); if (t === state.take) return; if (state.dirty) save(); state.take = t; load(); },
    prompt: function (i) { return promptOf(i); }, follow: function (t) { follow(t); },   // HERESY 1830: for the checks
    picture: function (i) { return picturePromptOf(i); },   // HERESY 1839: for the checks
    frames: function () { return state.frames || null; },   // HERESY 1913: for the checks
    clipOpts: function () { return { lyrics: !!state.clipLyrics, between: $("vdClipBetween") ? $("vdClipBetween").value : "", shape: clipShape(), titles: !!state.clipTitles, look: state.take ? lookSent(state.take.name) : null,
      every: clipVal("vdClipEvery", "sections") === "every", reframe: clipVal("vdClipReframe", "hand"), draft: !!state.clipDraft, title_style: clipVal("vdClipTitleStyle", "centre"),
      words: clipVal("vdClipWords", "lines") === "words", match: clipVal("vdClipMatch", "none") === "cur" ? (state.cur || 0) : null, upscale: clipVal("vdClipUp", "lanczos") }; },   // HERESY 2356   // HERESY 2248, 2249   // HERESY 2243–2246   // 2010: the look   // HERESY 1916, 1917, 1948: for the checks
    shot: function (i) { if (i !== undefined) shotCur(i); return state.cur || 0; }, pane: function (k) { if (k) paneShow(k); return state.pane || "edit"; },   // HERESY 1940: for the checks
    full: function (on) { if (on !== undefined) vdSetFull(on); return vdIsFull(); }, findOpen: function () { findOpen(); }, findClose: function () { findClose(); },
    side: function (on) { if (on !== undefined) sideShow(on); return !SIDE.folded; },
    timeline: function () { return { sel: TL.sel, cut: TL.cut, at: tlNow(), tool: TL.tool, pps: tlPps(), seek: tlSeek }; }   // HERESY 1864: for the checks
  };
})();
