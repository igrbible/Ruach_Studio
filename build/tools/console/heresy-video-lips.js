// HERESY 3517 (Viktor 26.12.2026, the five things for the Videographer, the fifth: lips to the voice): a sung shot filmed by MiniMax H3 to its own voice,
// three times, since no seed is certain; they come one by one, ‹ 2 / 3 › on the shot's card walks through them, and the one in sight is the clip's.
// Shown only where the lab says it is open (plan.can.lips): its trial on a card comes first (lab/lips_probe.py)
// HERESY 3543 (the first real reel of «Film it for me», 27.12.2026): any shot filmed again keeps the take that was in sight, ‹ 1 / 2 › on its card as for the
// lips; and a shot that shows less than its video says where in it it starts, found by itself where the movement is alive, ‹ 0.4 s › to move it
(function () {
  "use strict";
  var K = window.HeresyVideo && window.HeresyVideo.kit;
  if (!K) return;
  var F = { busy: false }, S = K.state, tr = K.tr, esc = K.esc, PASS = 124 / 24, TRIES = 3, STEP = 0.2, MELT = 0.5;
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
      out += '<span class="vd-tries" data-tip="' + esc(tr(L ? "The tries of this shot's lips: the one in sight is the one the clip takes" : "This shot was filmed twice: the one in sight is the one the clip takes. Filmed once more, the one in sight stays beside the new one")) + '"><span>' + esc(tr(L ? "lips" : "filmed")) + "</span>" + b(-1, "The try before", "‹") + '<span class="mono">' + at + " / " + n + "</span>" + b(1, "The try after", "›") + "</span>";
    }
    if (slack(s) >= 0.05) {                                // HERESY 3543: less is shown than was filmed
      var from = start(s, i), hand = typeof s.start === "number", move = function (d, name, g, off) { return '<button type="button" class="btn ghost small icon-only" data-vdfrom="' + i + '" data-vdd="' + d + '" aria-label="' + esc(tr(name)) + '" data-tip="' + esc(tr(name)) + '"' + (off ? " disabled" : "") + ">" + g + "</button>"; };
      var why = tr(hand ? "Where in its video the shot starts, moved by hand. A press: found by itself again, where the movement is alive" : "Where in its video the shot starts: found by itself, where the movement is alive. MiniMax H3 films longer than the shot, and in the first moments the movement only gathers");
      out += '<span class="vd-tries vd-from"><span>' + esc(tr("start")) + "</span>" + move(-1, "Start earlier in its video", "‹", from <= 0.001) +
        '<button type="button" class="btn ghost small mono' + (hand ? " is-on" : "") + '" data-vdfrom="' + i + '" data-vdd="0" data-tip="' + esc(why) + '" aria-label="' + esc(tr("{0} s").replace("{0}", from.toFixed(1)) + ". " + why) + '">' + esc(tr("{0} s").replace("{0}", from.toFixed(1))) + "</button>" +
        move(1, "Start later in its video", "›", from >= slack(s) - 0.02) + "</span>";
    }
    if (L) {
      var late = s.t0 - L.t0;
      if (late < -0.03 || late + (s.t1 - s.t0) > PASS + 0.1) out += '<span class="vd-h3 is-failed" data-tip="' + esc(tr("The clip shows this shot's picture: these lips would sing something else now")) + '">' + esc(tr("the cut moved: film the lips again")) + "</span>";
    }
    return out;
  }
  // HERESY 3543: as the lab reckons it (videographer.starts_at): never so far that the video ends before the shot; found by itself, it leaves a dissolve
  // into the next shot its half second too
  function slack(s) {                                        // how much longer the shot's video is than what the shot shows, s
    var v = s.video && s.video_from;
    return !v || v.lips || !v.seconds_made ? 0 : Math.max(0, v.seconds_made + 1 / 24 - (s.t1 - s.t0));
  }
  function start(s, i) {
    if (typeof s.start === "number") return Math.max(0, Math.min(s.start, slack(s)));
    var next = i === undefined ? null : S.plan.shots[i + 1], by = next && (next.into || (K.clipVal("vdClipEvery", "sections") === "every" || next.section !== s.section ? K.clipVal("vdClipBetween", "cut") : "cut"));
    return Math.max(0, Math.min((s.video_from && s.video_from.alive) || 0, slack(s) - (by && ["dissolve", "white", "push", "zoom"].indexOf(by) >= 0 ? MELT : 0)));
  }
  function late(s, t) {                                      // where in the shot's video the song's second t stands
    var L = s.video_from && s.video_from.lips;
    return L ? t - L.t0 : t - s.t0 + start(s, S.plan ? S.plan.shots.indexOf(s) : undefined);
  }
  function moveStart(i, d) {
    var t = S.take, s = S.plan.shots[i], to = d ? Math.max(0, Math.min(slack(s), Math.round((start(s, i) + d * STEP) * 10) / 10)) : null;
    if (F.busy) return;
    F.busy = true;
    K.settled().then(function () { return K.api("/video/shot-start", { name: t.name, i: i, start: to }); }).then(function (p) {
      F.busy = false;
      if (S.take !== t) return;
      S.plan = p; K.paint();
      var now = p.shots[i], card = document.getElementById("vdShot" + i), b = card && (card.querySelector('[data-vdfrom][data-vdd="' + d + '"]:not([disabled])') || card.querySelector('[data-vdfrom][data-vdd="0"]')), v = card && card.querySelector("video");
      if (b) b.focus({ preventScroll: true });               // the hand stays on it
      if (v) { try { v.currentTime = start(now, i); } catch (e) { /* not ready */ } }   // its own player begins there
      var T = window.HeresyVideo.timeline(), au = document.getElementById("audio");
      if (!au || au.paused) T.seek(now.t0 + 0.001);          // the edit's viewer shows the first frame the clip will take
      K.say(tr("shot {0} starts {1} s into its video").replace("{0}", i + 1).replace("{1}", start(now, i).toFixed(1)));
    }).catch(function (e) { F.busy = false; if (S.take === t) K.say(e.message, true); });
  }
  function walk(i, d) {
    var t = S.take, s = S.plan.shots[i], n = s.tries.length, f = s.tries[(Math.max(0, s.tries.indexOf(s.video)) + d + n) % n];
    K.settled().then(function () { return K.api("/video/shot-try", { name: t.name, i: i, file: f }); }).then(function (p) { if (S.take === t) { S.plan = p; K.paint(); } }).catch(function (e) { K.say(e.message, true); });
  }
  function wire() {
    document.getElementById("vdShots").addEventListener("click", function (e) { var b = e.target.closest("[data-vdtry]"); if (b) return walk(+b.dataset.vdtry, +b.dataset.vdd); b = e.target.closest("[data-vdfrom]"); if (b) moveStart(+b.dataset.vdfrom, +b.dataset.vdd); });
  }
  K.plus({ wire: wire });
  window.HeresyVideo.lips = { items: items, chip: chip, late: late, why: why, start: start, slack: slack };
})();
