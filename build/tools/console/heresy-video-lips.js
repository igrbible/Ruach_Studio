// HERESY 3517 (Viktor 26.12.2026, the five things for the Videographer, the fifth: lips to the voice): a sung shot filmed by MiniMax H3 to its own voice,
// three times, since no seed is certain; they come one by one, ‹ 2 / 3 › on the shot's card walks through them, and the one in sight is the clip's.
// Shown only where the lab says it is open (plan.can.lips): its trial on a card comes first (lab/lips_probe.py)
(function () {
  "use strict";
  var K = window.HeresyVideo && window.HeresyVideo.kit;
  if (!K) return;
  var S = K.state, tr = K.tr, esc = K.esc, PASS = 124 / 24, TRIES = 3;
  function open() { return !!(S.can && S.can.lips); }
  // why a shot's lips cannot go to the voice, as the lab says it (h3_shots.lips_no); "stems": the voice is not split yet, which a press can mend
  function why(s) {
    if (!s.frame) return "This shot has no picture yet: its face comes from it";
    if (!s.sung || !String(s.words || "").trim()) return "Nothing is sung in this shot";
    if (s.t1 - s.t0 > PASS + 0.02) return "Longer than one pass of MiniMax H3 (5.17 s): cut it first";
    return S.h3 && S.h3.voice === false ? "stems" : "";
  }
  function items(i) {
    var s = S.plan && S.plan.shots[i], no = s ? why(s) : "";
    if (!s || !open()) return [];
    return [{ sep: true }, no === "stems" ? { label: "Lips to the voice: its stems first…", icon: "👄", hint: "MiniMax H3 is given the voice alone, not the song: the Refiner's stems split it, once a take", action: stems }
      : { label: "Lips to the voice (experimental)", icon: "👄", muted: !!no, hint: no || "The mouth must be seen: a close-up, one singer. MiniMax H3 is given the voice and makes the picture to it; no try is certain, so three are filmed on one card, and you choose",
        action: function () { shoot(i); } }];
  }
  function shoot(i, hw) {
    var t = S.take, prompts = {};
    prompts[i] = K.prompt(i);
    K.settled().then(function () { return K.api("/video/shoot", { name: t.name, shots: [i], prompts: prompts, mode: "draft", lips: true, tries: TRIES, hw: hw || "" }); }).then(function (b) {
      if (S.take !== t) return;
      K.say(hw === "wait" ? tr("MiniMax H3 waits for a card: the bar says why, with its Stop") : tr("shot {0}: {1} tries of the lips to MiniMax H3").replace("{0}", i + 1).replace("{1}", (b.queued || []).length));
      K.jobs();
    }).catch(function (e) {
      if (S.take !== t) return;
      K.say(e.message, true);
      if (e.busy && window.HeresyDialog && window.HeresyDialog.cardsBusy) window.HeresyDialog.cardsBusy(e.busy).then(function (c) { if (c === "wait" && S.take === t) shoot(i, "wait"); });
    });
  }
  function stems() {
    var t = S.take;
    window.HeresyDialog.confirm(tr("Split the voice from the song?") + "\n\n" + tr("The Refiner's stems, voice and music, on a free card; the take itself stays as it is. After that the lips can be filmed to the voice."), { ok: "Split" }).then(function (ok) {
      if (!ok) return;
      K.say(tr("splitting the voice from the song…"));
      (function ask(n) {
        K.api("/stems?mode=vocals&name=" + encodeURIComponent(t.name)).then(function (b) {
          if (S.take !== t) return;
          if (b.__status === 202) { if (n < 400) setTimeout(function () { ask(n + 1); }, 5000); return; }
          if (S.h3) S.h3.voice = true;
          K.say(tr("the voice is split: the lips can be filmed to it"));
        }).catch(function (e) { if (S.take === t) K.say(e.message, true); });
      })(0);
    });
  }
  // the shot's card: which of its tries is in sight; and whether the cut has moved off what was filmed
  function chip(s, i) {
    var n = (s.tries || []).length, at = n ? s.tries.indexOf(s.video) + 1 : 0, L = s.video && s.video_from && s.video_from.lips, out = "";
    if (n > 1) {
      var b = function (d, name, g) { return '<button type="button" class="btn ghost small icon-only" data-vdtry="' + i + '" data-vdd="' + d + '" aria-label="' + esc(tr(name)) + '" data-tip="' + esc(tr(name)) + '">' + g + "</button>"; };
      out += '<span class="vd-tries" data-tip="' + esc(tr("The tries of this shot's lips: the one in sight is the one the clip takes")) + '"><span>' + esc(tr("lips")) + "</span>" + b(-1, "The try before", "‹") + '<span class="mono">' + at + " / " + n + "</span>" + b(1, "The try after", "›") + "</span>";
    }
    if (L) {
      var late = s.t0 - L.t0;
      if (late < -0.03 || late + (s.t1 - s.t0) > PASS + 0.1) out += '<span class="vd-h3 is-failed" data-tip="' + esc(tr("The clip shows this shot's picture: these lips would sing something else now")) + '">' + esc(tr("the cut moved: film the lips again")) + "</span>";
    }
    return out;
  }
  function late(s, t) {                                      // where in the shot's video the song's second t stands
    var L = s.video_from && s.video_from.lips;
    return t - (L ? L.t0 : s.t0);
  }
  function walk(i, d) {
    var t = S.take, s = S.plan.shots[i], n = s.tries.length, f = s.tries[(Math.max(0, s.tries.indexOf(s.video)) + d + n) % n];
    K.settled().then(function () { return K.api("/video/shot-try", { name: t.name, i: i, file: f }); }).then(function (p) { if (S.take === t) { S.plan = p; K.paint(); } }).catch(function (e) { K.say(e.message, true); });
  }
  function wire() {
    document.getElementById("vdShots").addEventListener("click", function (e) { var b = e.target.closest("[data-vdtry]"); if (b) walk(+b.dataset.vdtry, +b.dataset.vdd); });
  }
  K.plus({ wire: wire });
  window.HeresyVideo.lips = { items: items, chip: chip, late: late, why: why };
})();
