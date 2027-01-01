// HERESY 3513 (Viktor 26.12.2026, after Google Flow Music's and Suno's clips, the five things for the Videographer: «Все те 5 пунктов по созданию клипа
// забирай к нам в разработку в Видеограф»): a reel of the chorus. One press of «Reel» in «Animatic and clip» and the lab chooses the song's strongest
// part, a chorus first, cuts it on a bar line or a breath and makes it upright, ready to post (lab/video_reel.py, videographer.clip's span). It opens
// in the left viewer, a tab of its own; under its picture: which part it is, another one, its words on or off
(function () {
  "use strict";
  function $(id) { return document.getElementById(id); }
  var K = window.HeresyVideo && window.HeresyVideo.kit;
  if (!K) return;
  var S = K.state, tr = K.tr, R = { info: null, parts: null, timer: 0, of: null };
  var SHAPES = [["9:16", "9:16 tall"], ["1:1", "1:1 square"], ["16:9", "16:9 wide"]];
  var WHY = { guessed: "The words' times are guesses: in «Editing» put the playhead where the reel should start, then press «Reel» again",
    none: "No part of 15 to 30 seconds fits this song's lines: in «Editing» put the playhead where the reel should start, then press «Reel» again" };

  function part(p) {                                      // «chorus 3 · 2:17–2:44 · 27 s»: the section as the lyrics write it, never translated
    var by = p.how === "hand" ? tr("by hand") : "";
    return [p.section ? p.section + (p.n ? " " + p.n : "") : "", K.clock(p.t0) + "–" + K.clock(p.t1), tr("{0} s").replace("{0}", Math.round(p.t1 - p.t0)), by].filter(Boolean).join(" · ");
  }
  function show(info) {
    var box = $("vdReelBox"), v = $("vdReelVideo"), get = $("vdReelGet"), t = S.take;
    if (!box) return;
    R.info = info && info.exists && t ? info : null;
    box.dataset.has = R.info ? "1" : ""; box.dataset.h3 = R.info && info.settings && info.settings.live ? "1" : "";
    if (!R.info) { if (!v.paused) v.pause(); $("vdReelSay").textContent = ""; return K.srcPaint(); }
    var src = "/lab/video/reel.mp4?name=" + encodeURIComponent(t.name) + "&shape=" + encodeURIComponent(info.shape) + "&t=" + Math.round((info.made || 0) * 10);
    var seen = src + (info.view && info.view.exists ? "&view=1" : "");   // a heavy one watched by its light copy; the download is the whole one
    if (v.getAttribute("src") !== seen) v.setAttribute("src", seen);
    v.className = "is-" + info.shape.replace(":", "x");
    get.href = src; get.download = (t.title || t.name) + " · reel" + (info.shape === "9:16" ? "" : " " + info.shape.replace(":", "x")) + ".mp4";
    $("vdReelSay").textContent = info.reel ? part(info.reel) : "";
    if (info.reel) $("vdReelLyrics").setAttribute("aria-pressed", info.reel.lyrics === false ? "false" : "true");
    K.srcPaint();
  }
  // where it stands: running 202, else the reel (or none); read again every two seconds while it is made
  function load(t) {
    clearTimeout(R.timer);
    if (R.of !== t) { R.of = t; R.parts = null; R.why = ""; S.reel = ""; show(null); }
    if (!t) return;
    K.api("/video/reel?name=" + encodeURIComponent(t.name)).then(function (b) {
      if (S.take !== t) return;
      if (b.__status === 202) {
        S.reel = "running"; K.paint();
        K.say(b.stage === "hear" ? tr("the reel: hearing the song, its chorus and its bars…") : K.clipSay(b, "the reel: {0} %"));
        R.timer = setTimeout(function () { load(t); }, 1500);
        return;
      }
      var was = S.reel;
      S.reel = ""; show(b); K.paint();
      if (b.stopped) return K.say(tr("stopped: nothing half made is left"));
      if (was !== "running" || !b.exists) return;
      if (S.plan && b.reel) S.plan.reel = b.reel;
      K.show("reel"); K.one("src"); K.side(); K.films();
      K.say(tr("the reel is ready: {0}").replace("{0}", (b.reel ? part(b.reel) + " · " : "") + ((b.settings || {}).size || []).join(" × ")));
    }).catch(function (e) {
      if (S.take !== t) return;
      S.reel = ""; K.paint();
      R.why = WHY[e.why] ? (S.plan || {}).made : "";          // refused for this very cut of the plan: the next press starts at the playhead
      if (e.status !== 404) K.say(WHY[e.why] ? tr(WHY[e.why]) : e.message, true);   // a lab before it (404) says nothing
    });
  }
  function make(more) {
    var t = S.take;
    if (!t || !S.plan || !S.plan.exists || S.reel === "running") return;
    S.reel = "running"; K.paint(); K.say(tr("the reel: hearing the song, its chorus and its bars…"));
    K.settled().then(function () {
      return K.api("/video/reel", Object.assign({ name: t.name, look: K.lookSent(t.name), between: K.clipVal("vdClipBetween", "cut"), every: K.clipVal("vdClipEvery", "sections") === "every",
        upscale: K.clipVal("vdClipUp", "lanczos") }, more || {}));
    }).then(function () { if (S.take === t) R.timer = setTimeout(function () { load(t); }, 800); })
      .catch(function (e) { if (S.take !== t) return; S.reel = ""; K.paint(); K.say(e.message, true); });
  }
  function parts(t, then) {
    var of = S.plan && S.plan.made;                         // a plan cut again: its lines may have other times
    if (R.parts && R.partsOf === of) return then(R.parts);
    K.say(tr("hearing the song, its chorus and its bars…"));
    (function ask(n) {
      K.api("/video/reel?parts=1&name=" + encodeURIComponent(t.name) + window.HeresyJobs.by(!n)).then(function (b) {
        if (S.take !== t) return;
        if (b.__status === 202) { if (n > 200) throw new Error(tr("the timing did not come")); setTimeout(function () { ask(n + 1); }, 1000); return; }
        R.parts = b; R.partsOf = of; K.say(""); then(b);
      }).catch(function (e) { if (S.take === t) K.say(e.message, true); });
    })(0);
  }
  function menu() {
    var t = S.take, a = $("vdReelPart");
    if (!t || !window.HeresyMenu || S.reel === "running") return;
    parts(t, function (d) {
      var now = (R.info && R.info.reel) || {}, r = a.getBoundingClientRect(), at = K.now() || 0, shape = (R.info && R.info.shape) || "9:16";
      var items = [{ head: tr("Another part") }];
      (d.parts || []).forEach(function (p) {
        items.push({ label: part(p) + (p.loudest ? " · " + tr("the loudest") : ""), raw: true, checked: Math.abs(p.t0 - now.t0) < 0.05 && Math.abs(p.t1 - now.t1) < 0.05,
          hint: p.words || undefined, action: function () { make({ pick: { t0: p.t0, t1: p.t1, how: p.how, section: p.section, n: p.n } }); } });
      });
      items.push({ label: tr("From the playhead: {0}").replace("{0}", K.clock(at)), raw: true, ui: "play", hint: "The reel starts with the line sung there and ends on a bar line or a breath, 15 to 30 seconds on",
        action: function () { make({ from: Math.round(at * 100) / 100 }); } });
      if (d.bars_error) items.push({ label: "The bars could not be heard: a breath decides where it is cut", muted: true, hint: d.bars_error });
      items.push({ sep: true }, { head: tr("Shape") });
      SHAPES.forEach(function (x) { items.push({ label: x[1], checked: shape === x[0], action: function () { if (shape !== x[0]) make({ shape: x[0] }); } }); });
      window.HeresyMenu.open(r.left, r.top > window.innerHeight / 2 ? Math.max(6, r.top - 29 * items.length - 10) : r.bottom + 4, items);
    });
  }
  function paint() {
    var b = $("vdReel"), p = S.plan, off = S.reel === "running" || S.busy;
    if (!b) return;
    b.disabled = !p || !p.exists || off;
    $("vdReelPart").disabled = $("vdReelLyrics").disabled = off;
  }
  function wire() {
    K.attach($("vdReelVideo"));
    // the player's chapters: the plan's shots in the reel's own time
    $("vdReelVideo").vpShots = function () {
      var p = S.plan, r = R.info && R.info.reel;
      if (!p || !p.exists || !r) return [];
      return p.shots.map(function (s, i) { return { t0: Math.max(0, s.t0 - r.t0), t1: Math.min(s.t1, r.t1) - r.t0, section: s.section, words: s.words, i: i }; })
        .filter(function (s) { return s.t1 > s.t0; });
    };
    $("vdReel").addEventListener("click", function () { make(R.why && R.why === (S.plan || {}).made ? { from: Math.round((K.now() || 0) * 100) / 100 } : null); });
    $("vdReelPart").addEventListener("click", menu);
    $("vdReelLyrics").addEventListener("click", function () {
      var on = this.getAttribute("aria-pressed") !== "true";
      this.setAttribute("aria-pressed", on ? "true" : "false");
      make({ lyrics: on });
    });
  }
  K.plus({ wire: wire, load: load, paint: paint });
  window.HeresyVideo.reel = { load: load, part: part, make: make, menu: menu, info: function () { return R.info; } };   // for the checks
})();
