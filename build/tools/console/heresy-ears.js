// HERESY 3313 (Viktor 07.12.2026 on the mockup «Сравнение на два уха»: «Я в ахуе от твоего мокапа… Ты точно решил казино обнести. ЛОЛ. Внедряй.»): the compare
// window's «two ears», over that window: the two versions picked on their rows, made from the same latents (one music, two decoders), heard at once, the
// first in the left ear and the second in the right, or swapped, or one of them alone in its own stereo; for each ear its version's left channel, its right
// or its mono sum. No Web Audio (HERESY 3290): an <audio> cannot be panned without it, so each layout is a stereo stream the lab makes (lab/ears_stream.py,
// /lab/listen?ears=1: the second read at its lag to the sample, the louder lowered to the quieter, nothing else done to the sound), and the four layouts of
// the mode play together from one second, one heard and three at the floor. A switch is the heard one's volume down and the next one's up in three steps of
// 5 ms, never a pause, a seek or a new request. The auto-switcher changes among two or three layouts every 2–5 s; Blind hides which version is which (A and
// B) and keeps the score of the guesses; the headphones' check plays a noise left, then right. Esc leaves the mode alone; the compare window stays, at the
// second the mode was at.
// HERESY 3320 (Viktor 08.12.2026 ~11:00, from the road over the VPN, Opus 192: «"Проверка наушников" лагает… автопереключение… либо не успевает
// синхронизировать музыку при переключении в цикле, либо вообще играет только одну версию… "Только 1" и "Только 2"… на 5 секундах не успевает подгружать
// следующий сегмент… пошли рывки, как будто буферизация полностью отключена на удалённом канале. Верхняя кнопка PLAY/PAUSE не синхронизируется с нижней
// ПУСК/СТОП»): the four layouts streamed at once from the network kept together only on localhost. His journal: the lab made them one after another
// (the fourth's first byte 13.6 s after the click), the start waited 4 s and then played whatever had come, the layout switched to was behind and the
// next re-start sought all four again, each a new request on the mobile link; a source or Equal loudness turned made two to four new streams and every
// stream re-started the others. Measured in headless Chrome over the https door with DevTools' throttling (kitchen day-2026-12-08/two-ears-net): at
// 4 Mbit/s and 150 ms after a few turns of L R M and Equal loudness, 21 s silent of 46 played, switches landing 0.3–0.6 s back. Now every layout plays
// from memory, never from the network, as the compare window's versions do (HERESY 2627): each fetched whole (two at a time, the one heard first, a bar
// and the megabytes said), and nothing starts until the four are in; «only 1» and «only 2» are the two versions' own copies the compare window already
// holds (their own stereo; the second placed at its lag, the louder lowered by its volume), so the lab makes and the line carries only 1·2 and 2·1.
// A source or Equal loudness turned fetches its two layouts while the ones in memory play on, and all of them start again together once they are in;
// the layouts of the last few sources stay in memory, so turning back is at once. The auto-switcher turns only while the sound plays, and its Start and
// Stop are the transport's play and pause (one state: the two buttons always agree). The headphones' check plays from memory too (fetched as the mode
// opens) and its light follows its own clock every frame, not a timer of 250 ms.
(function () {
  "use strict";

  var K_SRC = "yue2.earsSrc", K_AUTO = "yue2.earsAuto", K_PER = "yue2.earsPeriod", K_MATCH = "yue2.earsMatch", K_LINK = "yue2.earsLink";
  var MODES = ["dich", "swap", "solo1", "solo2"];
  var STEPS = 3, STEP_MS = 5;           // a switch: three steps of 5 ms, by volume alone
  var DRIFT = 0.02;                     // s: the most a layout may stand from the heard one; past twice that (a stall) all of them start again together
  // HERESY 3313's kitchen (drift-probe.mjs, headless Chrome on Forge under load 40–130): <audio> elements started in one task stand within 0.1 ms of each other
  // and stay so, as long as none is at volume 0 or muted: those Chrome renders on a silent sink of its own and they stand 45–65 ms off the others (a seek back
  // lands 90 ms late, a nudged rate wobbles ±20 ms). So a silent layout is never at 0 but at FLOOR, −94 dB, far under hearing and under the layout heard, and the
  // layouts are kept together by starting them together: paused, put at one second, started in one task once every one stands ready there
  var FLOOR = 0.00002;
  var CHECK = [[0.3, 0.9, "L"], [1.3, 1.9, "R"]];   // the headphones' check (lab/ears_stream.py check()): where its noise stands
  var CHECK_S = 2.2;                                // its length, s
  var AT_ONCE = 2;                      // HERESY 3320: layouts fetched at a time (the compare window's two, 3289)
  var KEEP = 8;                         // HERESY 3320: layouts kept in memory: the set's and those of the last sources turned
  var S = null;

  function tt(x) { return window.RuachI18n && window.RuachI18n.t ? window.RuachI18n.t(x) : x; }
  function get(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function put(k, v) { try { if (v == null) localStorage.removeItem(k); else localStorage.setItem(k, v); } catch (e) { /* a private window */ } }
  function ico(n) { return window.HeresyIcons && window.HeresyIcons.ui ? window.HeresyIcons.ui(n) : ""; }
  function esc(s) { return String(s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function clock(t) { t = Math.max(0, t || 0); var m = Math.floor(t / 60), s = Math.floor(t % 60); return m + ":" + (s < 10 ? "0" : "") + s; }
  function clockMs(t) { var q = Math.max(0, Math.round((+t || 0) * 1000)), m = Math.floor(q / 60000), s = Math.floor(q % 60000 / 1000), r = q % 1000; return m + ":" + (s < 10 ? "0" : "") + s + "." + ("00" + r).slice(-3); }
  function toast(x) { if (window.HeresyToast) window.HeresyToast(x); }
  function src0() { var s = get(K_SRC); return /^[LRM]$/.test(s || "") ? s : "M"; }
  function mb(x) { return (x / 1048576).toFixed(1); }

  // ---- what each ear hears
  function letter(v) { return S.blind ? (v === S.a ? "A" : "B") : String(v); }
  function layoutOf(mode, src) {          // [left, right], each a version (1 or 2) and its channel
    var A = S.blind ? S.a : 1, B = 3 - A;
    if (mode === "swap") return [B + src.L, A + src.R];
    if (mode === "solo1") return [A + "L", A + "R"];
    if (mode === "solo2") return [B + "L", B + "R"];
    return [A + src.L, B + src.R];
  }
  function layout(mode) { return layoutOf(mode, S.src); }
  function urlOf(lr, match) {
    var v = S.ctx.versions, q = function (k, x) { return "&" + k + "=" + encodeURIComponent(x || ""); };
    var u = "/lab/listen?ears=1" + q("v1", v[0].take) + q("p1", v[0].path) + q("v2", v[1].take) + q("p2", v[1].path) + "&left=" + lr[0] + "&right=" + lr[1] +
      "&match=" + (match ? "1" : "0") + "&align=1" + (S.ctx.codec ? "&codec=" + S.ctx.codec : "");
    S.info[u] = { lr: lr, match: match };
    return u;
  }
  function url(lr) { return urlOf(lr, S.match); }
  function setOf(src, match) { var w = {}; MODES.forEach(function (m) { w[urlOf(layoutOf(m, src), match)] = m; }); return w; }
  function wanted() { return setOf(S.src, S.match); }
  function V() { var v = S.ctx.volume ? S.ctx.volume() : 1; return Math.max(0, Math.min(1, isFinite(v) ? v : 1)); }
  function quiet() { return V() > 0 ? FLOOR : 0; }

  // ---- HERESY 3320: the layouts in memory. A layout plays from its own whole copy, fetched here, or (its version's own stereo, «only 1» and «only 2»)
  // from that version's whole copy in the compare window's memory, the second placed at its lag and each lowered by its volume when Equal loudness is on
  function own(lr) { return lr[0][0] === lr[1][0] && lr[0][1] === "L" && lr[1][1] === "R" ? +lr[0][0] : 0; }
  function gainOf(v) { var g = S.pair && S.pair.gain_db ? +S.pair.gain_db[v - 1] || 0 : 0; return Math.pow(10, Math.min(0, g) / 20); }
  function source(u) {                    // {url, off (s on its own timeline), gain} of a layout that can play now, else null
    var m = S.mem[u];
    if (m) { m.used = performance.now(); return { url: m.url, off: 0, gain: 1 }; }
    var i = S.info[u], v = i ? own(i.lr) : 0;
    if (!v || !S.pair || S.pair.lag == null || !S.ctx.whole) return null;
    var w = S.ctx.whole(v - 1);
    return w ? { url: w, off: v === 2 ? S.pair.lag / (S.pair.rate || 48000) : 0, gain: i.match ? gainOf(v) : 1, version: v } : null;
  }
  // HERESY 3324 (the verifier of 3320, 08.12.2026: at 3 Mbit/s the mode asked the lab for «only 1» and «only 2» while the window's own copies of the two
  // versions were still coming, and went on with them after the window's had landed, 8.9 MB twice over the line; first sound at 177 s instead of 132): a
  // version's own stereo is the window's copy, which the window now fetches first while the mode is open (heresy-derived.js); the lab is asked for it only
  // when the window cannot fetch it whole, or the pair never came (then the lab's own answer says why)
  function wholeOf(v) { return S.ctx.wholeLoad ? S.ctx.wholeLoad(v - 1) : null; }
  function viaLab(u) {
    var v = own(S.info[u].lr);
    if (!v) return true;
    if (!S.pairDone) return false;
    if (!S.pair || !S.ctx.whole) return true;
    var w = wholeOf(v);
    return w ? w.state === "none" : false;
  }
  function needed() {                     // what is to be fetched, the most wanted first: the set waited for (the heard layout, the auto-switcher's, the rest)
    var out = [], add = function (u) { if (out.indexOf(u) < 0) out.push(u); };
    var w = S.pend ? setOf(S.pend.src, S.pend.match) : wanted(), mode = S.pend && S.pend.mode || S.mode, src = S.pend ? S.pend.src : S.src, match = S.pend ? S.pend.match : S.match;
    add(urlOf(layoutOf(mode, src), match));
    autoModes().forEach(function (m) { add(urlOf(layoutOf(m, src), match)); });
    Object.keys(w).forEach(add);
    return out.filter(function (u) { return !source(u) && viaLab(u); });
  }
  function pump() {                       // two fetches at a time; one no longer needed (another source turned meanwhile, or the window's copy landed) let go
    if (!S) return;
    var need = needed();
    Object.keys(S.load).forEach(function (u) { if (need.indexOf(u) < 0) { S.load[u].stop(); delete S.load[u]; } });
    need.forEach(function (u) { if (!S.load[u] && !S.failed[u] && Object.keys(S.load).length < AT_ONCE) fetchWhole(u); });
    paintLoad();
  }
  function fetchWhole(u) {                // the whole stream into memory, read as it comes (its bytes for the bar); a capped answer (the lab's 8 MB) asked on
    var mine = S, ctl = window.AbortController ? new AbortController() : null, parts = [], type = "";
    var L = S.load[u] = { got: 0, size: 0, stop: function () { L.gone = true; if (ctl) ctl.abort(); } };
    var piece = function (from) {
      var o = { cache: "no-store" };
      if (ctl) o.signal = ctl.signal;
      if (from) o.headers = { Range: "bytes=" + from + "-" };
      return fetch(u, o).then(function (r) {
        if (!r.ok) { var e = new Error(String(r.status)); e.status = r.status; throw e; }
        if (from && r.status !== 206) { parts.length = 0; L.got = 0; }   // the whole again: what came before dropped
        type = type || r.headers.get("Content-Type") || "";
        var cr = /\/(\d+)\s*$/.exec(r.headers.get("Content-Range") || "");
        L.size = cr ? +cr[1] : (+r.headers.get("Content-Length") || 0) + (r.status === 206 ? from : 0);
        var reader = r.body && r.body.getReader ? r.body.getReader() : null;
        if (!reader) return r.arrayBuffer().then(function (b) { parts.push(new Uint8Array(b)); L.got += b.byteLength; });
        var read = function () {
          return reader.read().then(function (x) {
            if (x.done) return null;
            if (S !== mine || L.gone) { try { reader.cancel(); } catch (e) { /* gone */ } throw new Error("closed"); }
            parts.push(x.value); L.got += x.value.length; paintLoad();
            return read();
          });
        };
        return read();
      }).then(function () { return L.size && L.got < L.size ? piece(L.got) : null; });
    };
    var tries = 0, done = function () {
      if (S !== mine || S.load[u] !== L) return;
      delete S.load[u];
      S.mem[u] = { url: URL.createObjectURL(new Blob(parts, type ? { type: type } : undefined)), bytes: L.got, used: performance.now() };
      trim();
      arrived(u);
    }, fail = function (e) {
      if (S !== mine || S.load[u] !== L || L.gone) return;
      // a line dropped for a moment or the Studio away (no answer, 502–504; HERESY 3314): asked again on from what came, every 2 s for a minute
      if ((!e || !e.status || e.status >= 502 && e.status <= 504) && ++tries <= 30) return void setTimeout(function () { if (S === mine && S.load[u] === L && !L.gone) piece(L.got).then(done, fail); }, 2000);
      delete S.load[u];
      S.failed[u] = e && e.status ? e.status : "net";
      say(tt("The lab did not make this layout: the two may no longer share their latents"));
      pump(); paint();
    };
    piece(0).then(done, fail);
  }
  function trim() {                       // the oldest copies past KEEP given back (never one playing, nor one a set waited for needs)
    var keep = {}; Object.keys(S.els).forEach(function (u) { keep[u] = 1; });
    if (S.pend) Object.keys(setOf(S.pend.src, S.pend.match)).forEach(function (u) { keep[u] = 1; });
    Object.keys(wanted()).forEach(function (u) { keep[u] = 1; });
    var mine = Object.keys(S.mem).sort(function (a, b) { return S.mem[a].used - S.mem[b].used; });
    for (var i = 0; mine.length - i > KEEP; i++) if (!keep[mine[i]]) { URL.revokeObjectURL(S.mem[mine[i]].url); delete S.mem[mine[i]]; }
  }
  function ready(w) { return Object.keys(w).every(function (u) { return !!source(u); }); }
  function arrived() {                    // a copy in (the mode's own, or the window's: wholeChanged below): a set whose layouts are all in takes over and starts
    if (S.pend && S.preparing !== S.pend && ready(setOf(S.pend.src, S.pend.match))) regroup(S.pend);
    else if (!S.started && ready(wanted())) { S.started = true; regroup(null); }
    pump(); paint();
  }

  // ---- the elements: one a layout of the set playing, made from its copy in memory
  function make(u, s) {
    var a = new Audio();
    a.preload = "auto";
    a.dataset.oneSound = "ears";          // they play together (app.js's one sound: one group hands over among itself) and stop the compare window's own
    a.volume = FLOOR;
    a._off = s.off || 0; a._gain = s.gain == null ? 1 : s.gain;
    a.addEventListener("error", function () { if (S && S.els[u] === a) say(tt("The lab did not make this layout: the two may no longer share their latents")); });
    a.src = s.url;
    return a;
  }
  // the set as it is now made into elements, those it no longer has let go (their copies kept), all started together. The new elements load first while
  // the ones playing play on (kitchen 08.12, blobstart.mjs: four elements started together right after their src was set stood 43 ms apart for good;
  // loaded first, then put at the second and started, 0.1 ms), so the gap is only the start together itself
  function regroup(next) {                // next: the set waited for ({src, match, mode}), or null for the set as it is
    var mine = S, tok = ++S.regroups, fresh = {}, since = performance.now(), primed = 0;
    var src = next ? next.src : S.src, match = next ? next.match : S.match, w = setOf(src, match);
    Object.keys(w).forEach(function (u) { if (!S.els[u]) fresh[u] = make(u, source(u)); });
    var drop = function () { Object.keys(fresh).forEach(function (u) { var a = fresh[u]; a.pause(); a.removeAttribute("src"); a.load(); }); };
    S.preparing = next || true; paint();
    (function wait() {
      if (S !== mine || S.regroups !== tok || (next && S.pend !== next)) return drop();   // another source turned meanwhile: its own turn comes
      var els = Object.keys(fresh).map(function (u) { return fresh[u]; });
      if (els.some(function (a) { return a.error; })) { S.preparing = false; drop(); say(tt("The lab did not make this layout: the two may no longer share their latents")); return paint(); }
      if (!els.every(function (a) { return a.readyState >= 4; }) && performance.now() - since < 10000) return setTimeout(wait, 10);
      if (!primed) {                      // each new one played a moment at the floor, so its output is open before they start together (a first start
        primed = performance.now();       // of elements just made now and then landed one audio buffer, 42.7 ms, behind the rest)
        els.forEach(function (a) { a._t0 = a.currentTime || 0; a.volume = FLOOR; a.play().catch(function () {}); });
      }
      if (!els.every(function (a) { return (a.currentTime || 0) > a._t0 + 0.02; }) && performance.now() - primed < 1000) return setTimeout(wait, 10);
      els.forEach(function (a) { a.pause(); });
      S.preparing = false;
      var t = now();                      // the second the ones playing stand at, on the first version's timeline
      if (next) { S.src = next.src; S.match = next.match; if (next.mode) S.mode = next.mode; S.pend = null; }
      Object.keys(S.els).forEach(function (u) { if (!w[u]) { var a = S.els[u]; delete S.els[u]; a.pause(); a.removeAttribute("src"); a.load(); } });
      Object.keys(fresh).forEach(function (u) { S.els[u] = fresh[u]; });
      S.cur = url(layout(S.mode));
      volumes();
      together(t, S.want);
    })();
  }
  function full(a) { return V() * (a._gain == null ? 1 : a._gain); }
  function volumes() { var q = quiet(); Object.keys(S.els).forEach(function (u) { S.els[u].volume = u === S.cur && !S.pre ? full(S.els[u]) : q; }); }   // HERESY 3324: all at the floor while a start is checked
  function heard() { return S.els[S.cur] || null; }
  function at(a) { return (a.currentTime || 0) - (a._off || 0); }   // a layout's second on the first version's timeline
  function now() { var h = heard(); return h && h.readyState >= 1 && !S.syncing ? Math.max(0, at(h)) : S.t; }
  function dur() { var h = heard(); return h && isFinite(h.duration) && h.duration > 0 ? h.duration - (h._off || 0) : S.ctx.seconds || 0; }
  function place(a, t) { var x = t + (a._off || 0); try { a.currentTime = Math.max(0, Math.min(x, isFinite(a.duration) ? Math.max(0, a.duration - 0.05) : x)); } catch (e) { /* not seekable yet */ } }
  function all() { return Object.keys(S.els).map(function (u) { return S.els[u]; }).filter(function (a) { return !a.error; }); }
  // HERESY 3324 (the verifier of 3320: the very first start of a set, and some starts after the headphones' check, put one layout one audio buffer, 40–43
  // ms, apart; 400 ms later the page started them all again, which cost about 0.2 s of silence just after the music had begun; kitchen 08.12: one start in
  // three after a check, one cold start of an eight-version list): elements started in one task stand within 0.1 ms or one output buffer apart, as the
  // mixer's next pull falls between their starts, and no seek can bring one element alone back. So a start is heard only once they stand together: all of
  // them start PRE before the second asked, at the floor, and when the heard one reaches that second their clocks are read; within 3 ms the heard one comes
  // up there, else they start again, unheard (three times at most). One clean start, never a start and a second start
  var PRE = 0.15;
  function together(t, play, tries) {     // every layout paused, put at one second and started in one task once all stand ready there (from memory: a few ms)
    var mine = S, tok = ++S.syncs, since = performance.now(), t0 = play ? Math.max(0, t - PRE) : t;
    S.syncing = true; S.t = t; S.pre = !!play; autoHold();
    all().forEach(function (a) { a.pause(); place(a, t0); });
    volumes();
    paint();
    (function wait() {
      if (S !== mine || S.syncs !== tok) return;
      var els = all(), ok = els.length > 0 && els.every(function (a) { return a.readyState >= 3 && !a.seeking; });
      if (!ok) {
        if (performance.now() - since < 15000) return setTimeout(wait, 10);
        S.syncing = false; S.playing = false; S.want = false;   // never half of them: a layout that will not stand ready stops the mode, said
        say(tt("The lab did not make this layout: the two may no longer share their latents")); return paint();
      }
      S.lastSync = performance.now();
      if (!play) { S.syncing = false; S.pre = false; volumes(); return paint(); }
      els.forEach(function (a) { a.play().catch(function () {}); });
      var go = performance.now(), aim = Math.max(t - 0.005, t0 + 0.08);   // at least two output buffers run before their clocks are compared
      (function hear() {
        if (S !== mine || S.syncs !== tok) return;
        var h = heard(), th = h ? at(h) : 0;
        if (th < aim && !els.some(function (a) { return a.paused || a.ended; }) && performance.now() - go < 3000) return setTimeout(hear, 5);
        var spread = 0;
        els.forEach(function (a) { spread = Math.max(spread, a.paused ? 1 : Math.abs(at(a) - th)); });
        // HERESY 3454 (the nightly of 16.12 under load: «resyncs 1» with the layouts 0.09 ms apart the whole time): a start whose layouts came up
        // more than 3 ms apart is started again before anything is heard; counted as such (startTries), not as a resync of what plays
        if (spread > 0.003 && (tries || 0) < 3) { S.startTries = (S.startTries || 0) + 1; return together(t, true, (tries || 0) + 1); }   // apart: all of them again, unheard
        S.pre = false;                    // heard now: playing once the heard one is up (the 3313 check reads its full volume the moment it plays)
        rise(function () { if (S !== mine || S.syncs !== tok) return; S.syncing = false; S.playing = true; autoArm(); paint(); });
      })();
      paint();
    })();
  }
  function rise(done) {                   // the heard one up from the floor in three steps of 5 ms, as a switch does (no click)
    var a = heard(), mine = S, tok = S.syncs, k = 0, q = quiet();
    Object.keys(S.els).forEach(function (u) { if (S.els[u] !== a) S.els[u].volume = q; });
    if (!a) return done();
    (function step() {
      if (S !== mine || S.syncs !== tok) return;             // another start or a pause meanwhile: theirs to finish
      if (heard() !== a) { volumes(); return done(); }       // another layout chosen meanwhile: at its volume at once
      k++;
      a.volume = q + (full(a) - q) * k / STEPS;
      if (k < STEPS) setTimeout(step, STEP_MS); else { volumes(); done(); }
    })();
  }
  function ramp(u) {                      // the heard one down to the floor and the next one up, three steps of 5 ms
    var fu = S.cur, from = S.els[fu] || null, to = S.els[u], mine = S;
    if (!to || from === to) { S.cur = u; return; }
    S.cur = u;
    S.switches++;
    if (from && !from.paused && !to.paused) { S.swOff.push(Math.round((at(to) - at(from)) * 10000) / 10); if (S.swOff.length > 64) S.swOff.shift(); }   // HERESY 3324: for the checks, ms
    var vt = full(to), vf = from ? full(from) : 0, q = quiet(), k = 0;
    (function step() {
      if (S !== mine) return;
      k++;
      if (S.cur === u) to.volume = q + (vt - q) * k / STEPS;
      if (from && S.cur !== fu) from.volume = vf - (vf - q) * k / STEPS;
      if (k < STEPS) setTimeout(step, STEP_MS); else volumes();
    })();
  }
  function go(mode, keepAuto) {
    if (!S) return;
    if (!keepAuto && S.auto.on) autoStop();
    S.mode = mode;
    if (S.pend && S.pend.mode) S.pend.mode = mode;
    var u = url(layout(mode));
    if (S.els[u] && !S.syncing) ramp(u); else { S.cur = u; if (S.syncing) volumes(); }
    pump(); paint();
  }
  function change(src, match, mode) {     // HERESY 3320: another source or Equal loudness: its layouts fetched while those in memory play on; once all are in,
    var same = src.L === S.src.L && src.R === S.src.R && match === S.match;   // all of them start again together there
    if (!S.started) { S.src = src; S.match = match; if (mode) S.mode = mode; S.pend = null; S.cur = url(layout(S.mode)); pump(); return paint(); }
    S.pend = same ? null : { src: src, match: match, mode: mode || "" };
    if (same && mode && mode !== S.mode) go(mode, true);
    if (S.pend && ready(setOf(src, match))) regroup(S.pend);
    pump(); paint();
  }
  function playAll() {                    // the transport: what the mode does is one state, the auto-switcher's Start and Stop its play and pause
    S.want = true;
    if (S.started && !S.syncing) together(now(), true);
    paint();
  }
  function pauseAll() {
    S.t = now();
    S.want = false; S.playing = false; S.syncs++; S.syncing = false; S.pre = false;
    autoHold();
    all().forEach(function (a) { a.pause(); });
    paint();
  }
  function seek(t) { t = Math.max(0, Math.min(dur() ? dur() - 0.05 : t, t)); if (S.started) together(t, S.want); else { S.t = t; paint(); } }
  function drift() {                      // the furthest a playing layout stands from the heard one, s
    var h = heard(), th = h ? at(h) : 0, d = 0;
    all().forEach(function (a) { if (a !== h && !a.paused && !a.seeking && a.readyState >= 2) d = Math.max(d, Math.abs(at(a) - th)); });
    return d;
  }
  function keep() {                       // every 250 ms: the layouts still together (one that stalled: all start again, once in 2 s at most), the end, the time
    if (!S) return;
    var h = heard();
    if (S.playing && !S.syncing && h) {
      var d = drift();
      if (d > S.most) S.most = d;
      if (h.ended) { pauseAll(); together(0, false); }
      else if ((d > 2 * DRIFT || all().some(function (a) { return a.paused; })) && performance.now() - (S.lastSync || 0) > 2000) { S.resyncs++; together(now(), true); }
    }
    if (!S.started || S.pend) paintLoad();   // HERESY 3324: the window's copies come by themselves, their bytes in the bar
    paintTime();
  }

  // ---- the auto-switcher: it turns only while the layouts play; paused, its turn waits where it was
  function autoModes() { var m = (get(K_AUTO) || "dich,swap").split(",").filter(function (x) { return MODES.indexOf(x) >= 0; }); return m.length >= 2 ? m.slice(0, 3) : ["dich", "swap"]; }
  function autoPer() { var p = parseFloat(get(K_PER)); return isFinite(p) && p >= 2 && p <= 5 ? p : 3; }
  function autoArm() {
    if (!S || !S.auto.on || !S.playing || S.syncing || S.auto.timer) return;
    var per = autoPer() * 1000;
    S.auto.at = performance.now() - Math.min(per, S.auto.done);
    S.auto.timer = setTimeout(autoTurn, Math.max(0, per - S.auto.done));
  }
  function autoHold() {
    if (!S || !S.auto.timer) return;
    clearTimeout(S.auto.timer); S.auto.timer = 0;
    S.auto.done = Math.min(autoPer() * 1000, performance.now() - S.auto.at);
  }
  function autoTurn() {
    if (!S) return;
    S.auto.timer = 0; S.auto.done = 0;
    var l = autoModes();
    S.auto.k = (S.auto.k + 1) % l.length;
    go(l[S.auto.k], true);
    autoArm();
  }
  function autoFrom() {                   // the turns begun again (the layouts or the period changed): the play state as it is
    clearTimeout(S.auto.timer); S.auto.timer = 0; S.auto.done = 0;
    var list = autoModes();
    if (list.indexOf(S.mode) < 0) { S.auto.k = 0; go(list[0], true); } else S.auto.k = list.indexOf(S.mode);
    autoArm();
  }
  function autoStart() {                  // Start: the turns and the sound
    S.auto.on = true;
    autoFrom();
    if (!S.want) playAll();
    paint(); bar();
  }
  function autoStop() { S.auto.on = false; clearTimeout(S.auto.timer); S.auto.timer = 0; S.auto.done = 0; paint(); }
  function autoRuns() { return !!(S && S.auto.on && S.want); }
  function autoKey() { if (autoRuns()) { autoStop(); pauseAll(); } else autoStart(); }   // Stop: the turns and the sound
  function bar() {
    var b = S && S.box.querySelector(".ear-autobar i");
    if (!b) return;
    if (!S.auto.on) { b.style.width = "0%"; return; }
    var per = autoPer() * 1000, done = S.auto.timer ? performance.now() - S.auto.at : S.auto.done;
    b.style.width = Math.min(100, done / per * 100).toFixed(1) + "%";
    requestAnimationFrame(bar);
  }

  // ---- blind
  function chance(ok, n) {                // the chance of guessing ok of n or more by luck alone
    var c = 1, s = 0;
    for (var k = 0; k <= n; k++) { if (k >= ok) s += c; c = c * (n - k) / (k + 1); }
    return s / Math.pow(2, n);
  }
  function blind(on) {
    S.blind = on;
    S.a = on ? (Math.random() < 0.5 ? 1 : 2) : 1;
    S.said = "";
    go(S.mode, true);
    paint();
  }
  function guess(v) {
    if (!S.blind) return;
    var right = v === S.a;
    S.score.n++; if (right) S.score.ok++;
    S.said = (right ? tt("Right: A was {0}") : tt("Wrong: A was {0}")).replace("{0}", String(S.a));
    S.a = Math.random() < 0.5 ? 1 : 2;     // a new round: A drawn again
    go(S.mode, true);
    paint();
  }

  // ---- the headphones' check
  // HERESY 3324 (the verifier of 3320, 08.12.2026, on the live page through the https door at 2–3 Mbit/s: a check clicked as the mode opened sounded 18–24 s
  // later, its 619 kB WAV sharing the line with five transfers while the panel already said «Listen: left, then right»; a warm one 0.34–0.83 s after the
  // click, the element made then and its readiness polled by 10 ms timers on a main thread the page kept busy; the light a frame or more behind the noise,
  // plus the side's own 0.12 s transition): the check is made here, a WAV of the lab's check() in form (lab/ears_stream.py: 0.3 s of silence, 0.6 s of
  // uniform noise in the left ear at about −20 dBFS RMS with sin² edges of 10 ms, 0.4 s, the same in the right, 0.3 s; the same noise every time, a seeded
  // generator), so nothing of it ever waits on the line. A file made in the page is no Web Audio and no processing: an <audio> plays it as it played the
  // lab's. Its element is made as the mode opens and stands ready in memory; a click pauses the layouts and plays it in the same task. Each ear's light is an
  // animation of its own opacity that the compositor draws, put on the noise's own clock as it starts and again whenever the two stand 8 ms apart, so a
  // busy page delays neither its edges nor its frames; the words under the headphones still follow the clock frame by frame
  function checkWav() {
    var rate = 48000, n = Math.round(0.6 * rate), e = Math.round(0.01 * rate), g3 = Math.round(0.3 * rate), g4 = Math.round(0.4 * rate);
    var frames = g3 + n + g4 + n + g3, buf = new ArrayBuffer(44 + frames * 4), dv = new DataView(buf);
    var str = function (o, s) { for (var i = 0; i < s.length; i++) dv.setUint8(o + i, s.charCodeAt(i)); };
    str(0, "RIFF"); dv.setUint32(4, 36 + frames * 4, true); str(8, "WAVE"); str(12, "fmt "); dv.setUint32(16, 16, true); dv.setUint16(20, 1, true); dv.setUint16(22, 2, true);
    dv.setUint32(24, rate, true); dv.setUint32(28, rate * 4, true); dv.setUint16(32, 4, true); dv.setUint16(34, 16, true); str(36, "data"); dv.setUint32(40, frames * 4, true);
    var seed = 3313, rnd = function () {   // mulberry32
      seed = (seed + 0x6D2B79F5) | 0;
      var t = Math.imul(seed ^ (seed >>> 15), 1 | seed); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
    for (var i = 0; i < n; i++) {
      var r = i < e ? Math.pow(Math.sin(i / (e - 1) * Math.PI / 2), 2) : i >= n - e ? Math.pow(Math.sin((n - 1 - i) / (e - 1) * Math.PI / 2), 2) : 1;
      var v = Math.max(-32767, Math.min(32767, Math.round((rnd() * 2 - 1) * 0.173 * r * 32767)));
      dv.setInt16(44 + (g3 + i) * 4, v, true);                 // the left channel of its frame in the first burst
      dv.setInt16(44 + (g3 + n + g4 + i) * 4 + 2, v, true);    // the right channel of its frame in the second
    }
    return new Blob([buf], { type: "audio/wav" });
  }
  function checkMake() {                  // as the mode opens: ready in memory before any click
    var a = new Audio();
    a.dataset.oneSound = "ears";
    a.preload = "auto";
    a.addEventListener("ended", checkEnd);
    a.addEventListener("error", function () { if (S && S.checkEl === a && S.check) { say(tt("The lab did not play the check")); checkEnd(); } });
    a.addEventListener("playing", function () {
      if (!S || S.check !== a) return;
      S.checkOn = true; litSync();
      if (!S.checkLoop) { S.checkLoop = true; requestAnimationFrame(checkFrame); }
      if (!S.litTimer) S.litTimer = setInterval(litSync, 40);   // and every 40 ms besides, in a task of its own: a page slow to draw its frames still keeps them on the noise
    });
    a.addEventListener("pause", litHold);
    a.addEventListener("waiting", litHold);
    a.src = S.checkUrl;
    a.load();
    return a;
  }
  function check() {
    if (S.check) return;
    var a = S.checkEl || (S.checkEl = checkMake());
    S.checkWas = S.want;
    if (S.want) pauseAll();
    S.check = a; S.checkOn = false;
    a.volume = V();
    try { if (a.currentTime) a.currentTime = 0; } catch (e) { /* not ready yet: it starts at 0 */ }
    a.play().catch(checkEnd);
    paint();
  }
  function checkEnd() {                   // the noise over: all of them together again, if they played
    if (!S || !S.check) return;
    var a = S.check, was = S.checkWas;
    S.check = null; S.checkOn = false; S.checkWas = false;
    a.pause(); litStop();
    try { a.currentTime = 0; } catch (e) { /* gone */ }
    paint();
    if (was) playAll();
  }
  function litAnim(side) {                // one ear's light: off, on through its noise's window, off; drawn by the compositor
    var el = S.box.querySelector('[data-ear-lit="' + side + '"]'), c = CHECK.filter(function (x) { return x[2] === side; })[0];
    if (!el || !el.animate || !c) return null;
    var o0 = c[0] / CHECK_S, o1 = c[1] / CHECK_S;
    return el.animate([{ opacity: 0, offset: 0 }, { opacity: 0, offset: o0 }, { opacity: 1, offset: o0 }, { opacity: 1, offset: o1 }, { opacity: 0, offset: o1 }, { opacity: 0, offset: 1 }],
      { duration: CHECK_S * 1000, easing: "linear", fill: "none" });
  }
  // the lights' start time put where the noise's own started: its clock read first, then now, both of one moment (a media element's clock holds still until
  // the next microtask checkpoint, kitchen cttest.mjs: 0 ms over 60 ms of one script). The start time itself, on the clock performance.now() keeps, never the
  // current time: that is counted from the frame's time, which a busy page leaves behind, and set every frame on an animation still pending it kept it
  // pending for the whole noise (kitchen 08.12, the second check of a run)
  function litSync() {
    var a = S && S.check;
    if (!a) return;
    if (!S.lit) S.lit = [litAnim("L"), litAnim("R")].filter(Boolean);
    var ct = (a.currentTime || 0) * 1000, now = performance.now();
    S.lit.forEach(function (x) {
      // held until the noise's clock moves (at «playing» it still stands at 0 while the output opens: anchored then, the lights ran 40–90 ms early)
      if (a.paused || ct < 20) { if (x.playState !== "paused") x.pause(); x.currentTime = ct; return; }
      if (x.startTime == null || Math.abs(x.startTime - (now - ct)) > 8) x.startTime = now - ct;
    });
  }
  function litHold() { if (S && S.lit && S.check) litSync(); }
  function litStop() { if (!S) return; clearInterval(S.litTimer); S.litTimer = 0; if (S.lit) { S.lit.forEach(function (x) { x.cancel(); }); S.lit = null; } }
  function checkSide() {
    if (!S.check || !S.checkOn) return "";
    var t = S.check.currentTime || 0, hit = CHECK.filter(function (c) { return t >= c[0] && t < c[1]; })[0];
    return hit ? hit[2] : "-";
  }
  function checkFrame() { if (!S) return; if (!S.check) { S.checkLoop = false; return paintCheck(); } litSync(); paintCheck(); requestAnimationFrame(checkFrame); }

  // ---- the mark
  function mark() {
    var lr = layout(S.mode), t = now(), word = tt("Two ears") + ": L " + letter(+lr[0][0]) + lr[0][1] + " · R " + letter(+lr[1][0]) + lr[1][1] + (S.blind ? " (" + tt("Blind") + ")" : "");
    var which = {}; which[+lr[0][0]] = 1; which[+lr[1][0]] = 1;
    if (S.ctx.mark) S.ctx.mark(Object.keys(which).map(Number), t, word);
    toast(tt("Marked at {0}").replace("{0}", clockMs(t)));
  }

  // ---- the window
  var PHONES = '<svg viewBox="0 0 46 28" aria-hidden="true"><path d="M7 19v-5a16 16 0 0 1 32 0v5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>' +
    '<rect x="3" y="15" width="9" height="12" rx="3" fill="var(--ear1)"/><rect x="34" y="15" width="9" height="12" rx="3" fill="var(--ear2)"/>' +
    '<text x="7.5" y="24.6" text-anchor="middle" font-size="8" font-weight="800" fill="#111">1</text><text x="38.5" y="24.6" text-anchor="middle" font-size="8" font-weight="800" fill="#111">2</text></svg>';
  function phonesNow(lr) {              // the centre's headphones: each cup the version its ear hears now (A or B in one colour, Blind)
    var cup = function (x, v) {
      var c = S.blind ? "var(--earx)" : v === 1 ? "var(--ear1)" : "var(--ear2)";
      return '<rect x="' + x + '" y="15" width="9" height="12" rx="3" fill="' + c + '"/><text x="' + (x + 4.5) + '" y="24.6" text-anchor="middle" font-size="8" font-weight="800" fill="#111">' + letter(v) + "</text>";
    };
    return '<svg viewBox="0 0 46 28" aria-hidden="true"><path d="M7 19v-5a16 16 0 0 1 32 0v5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>' + cup(3, +lr[0][0]) + cup(34, +lr[1][0]) + "</svg>";
  }
  function modeIcon(m) {                  // two cups, each the colour of the version it hears
    var lr = { dich: [1, 2], swap: [2, 1], solo1: [1, 1], solo2: [2, 2] }[m];
    var c = function (v) { return v === 1 ? "var(--ear1)" : "var(--ear2)"; };
    return '<svg viewBox="0 0 64 40" aria-hidden="true"><path d="M12 28v-8a20 20 0 0 1 40 0v8" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/>' +
      '<rect x="5" y="22" width="13" height="16" rx="4" fill="' + c(lr[0]) + '"/><rect x="46" y="22" width="13" height="16" rx="4" fill="' + c(lr[1]) + '"/></svg>';
  }
  function html() {
    var mb = function (m, head, tip) { return '<button type="button" class="ear-btn ear-mode" data-ear-mode="' + m + '" aria-pressed="false" data-tip-head="' + head + '" data-tip="' + tip + '">' + modeIcon(m) + '<span class="ear-bl" data-ear-label="' + m + '"></span></button>'; };
    var sb = function (ear, s, tip) { return '<button type="button" class="ear-btn ear-src" data-ear-ear="' + ear + '" data-ear-src="' + s + '" aria-pressed="false" data-tip="' + tip + '"><span class="ear-sl">' + s + "</span></button>"; };
    return '<div class="ear-box" role="dialog" aria-modal="true" aria-label="Two ears" tabindex="-1">' +
      '<div class="ear-head"><span class="ear-title">Two ears</span><span class="ear-basis" data-ear="basis"></span><span class="ear-sync" data-ear="sync"></span><span class="ear-fill"></span>' +
        '<span class="ear-esc"><kbd>Esc</kbd> <span>leaves the mode (the compare window stays)</span></span>' +
        '<button type="button" class="icon-x ear-x" data-ear="close" aria-label="Leave the mode" data-tip="Leave the mode · Esc">' + ico("x") + "</button></div>" +
      '<div class="ear-load" data-ear="load" hidden><span class="ear-load-bar"><i></i></span><span class="ear-load-t mono" data-ear="loadt"></span></div>' +
      '<div class="ear-ind">' +
        '<div class="ear-side" data-ear-side="L"><i class="ear-lit" data-ear-lit="L" aria-hidden="true"></i><span class="ear-lab">Left ear</span><div class="ear-big"><span class="ear-num"></span><span class="ear-ch"></span></div><span class="ear-name" translate="no"></span><span class="ear-lvl"></span></div>' +
        '<div class="ear-mid"><span class="ear-phones" aria-hidden="true">' + PHONES + '</span><span class="ear-checking" data-ear="checking"></span></div>' +
        '<div class="ear-side" data-ear-side="R"><i class="ear-lit" data-ear-lit="R" aria-hidden="true"></i><span class="ear-lab">Right ear</span><div class="ear-big"><span class="ear-num"></span><span class="ear-ch"></span></div><span class="ear-name" translate="no"></span><span class="ear-lvl"></span></div>' +
      "</div>" +
      '<div class="ear-row">' +
        '<div class="ear-grp"><span class="ear-gh">What you hear</span><div class="ear-btns">' +
          mb("dich", "Two ears · D", "The first version in the left ear, the second in the right") +
          mb("swap", "Swap the ears · S", "Swapped: the second in the left ear, the first in the right; this tells whether one ear hears better than the other") +
          mb("solo1", "Only the first · 1", "The first version alone, in its own stereo, in both ears") +
          mb("solo2", "Only the second · 2", "The second version alone, in its own stereo, in both ears") + "</div></div>" +
        '<div class="ear-grp"><span class="ear-gh">What each ear takes from its version</span><div class="ear-btns ear-srcs">' +
          '<span class="ear-sg"><span class="ear-sh">left ear</span>' + sb("L", "L", "The left channel of the version in the left ear") + sb("L", "R", "The right channel of the version in the left ear") + sb("L", "M", "The mono sum (L+R)/2 of the version in the left ear") + "</span>" +
          '<span class="ear-sg"><span class="ear-sh">right ear</span>' + sb("R", "L", "The left channel of the version in the right ear") + sb("R", "R", "The right channel of the version in the right ear") + sb("R", "M", "The mono sum (L+R)/2 of the version in the right ear") + "</span>" +
          '<label class="check ear-link"><input type="checkbox" data-ear="link"> <span>both ears alike</span></label></div></div>' +
      "</div>" +
      '<div class="ear-trans">' +
        '<button type="button" class="ear-btn ear-step" data-ear="back" aria-label="Back 5 seconds" data-tip="Back 5 seconds · ←">' + ico("rewind") + "</button>" +
        '<button type="button" class="ear-btn ear-play" data-ear="play" aria-label="Play" data-tip="Play and pause · Space"></button>' +
        '<button type="button" class="ear-btn ear-step" data-ear="fwd" aria-label="On 5 seconds" data-tip="On 5 seconds · →">' + ico("forward") + "</button>" +
        '<span class="ear-time mono" data-ear="time">0:00 / 0:00</span>' +
        '<div class="ear-seek" data-ear="seek" role="slider" aria-label="Position" tabindex="0"><i></i></div>' +
      "</div>" +
      '<div class="ear-cards">' +
        '<div class="ear-card ear-auto"><div class="ear-ch2"><span>Automatic switching</span> <kbd>A</kbd><span class="ear-fill"></span><button type="button" class="ear-btn ear-go" data-ear="auto" aria-pressed="false"><span class="ear-go-t"></span></button></div>' +
          '<p class="ear-p">Two or three layouts take turns by themselves: you hear what changes while the eye rests.</p>' +
          '<div class="ear-btns ear-am">' + MODES.map(function (m) { return '<button type="button" class="ear-btn ear-amb" data-ear-am="' + m + '" aria-pressed="false">' + modeIcon(m) + '<span class="ear-bl" data-ear-label="' + m + '"></span></button>'; }).join("") + "</div>" +
          '<div class="ear-per"><span>every</span><input type="range" min="2" max="5" step="0.5" data-ear="per" aria-label="Every so many seconds"><span class="mono" data-ear="perv"></span></div>' +
          '<div class="ear-autobar"><i></i></div><span class="ear-now" data-ear="autonow"></span></div>' +
        '<div class="ear-card ear-care"><div class="ear-ch2"><span>For an attentive ear</span></div>' +
          '<label class="check"><input type="checkbox" data-ear="match"> <span>Equal loudness: the louder version brought down to the quieter one, never the quieter one up</span></label>' +
          '<div class="ear-blindrow"><button type="button" class="ear-btn ear-blind" data-ear="blind" aria-pressed="false" data-tip-head="Blind · B" data-tip="Which version is which is a secret: they are called A and B, their names hidden; guess which one A is, the score is kept and A is drawn again for each round">' + ico("blind") + "<span>Blind</span></button>" +
            '<div class="ear-guess"><span class="ear-q" data-ear="q"></span><span class="ear-btns"><button type="button" class="ear-btn ear-gb" data-ear-guess="1"></button><button type="button" class="ear-btn ear-gb" data-ear-guess="2"></button>' +
            '<span class="ear-score mono" data-ear="score"></span></span><span class="ear-p" data-ear="chance"></span></div></div>' +
          '<div class="ear-btns"><button type="button" class="ear-btn ear-wide" data-ear="check" data-tip="A short noise in the left ear, then in the right: the headphones the right way round">' + PHONES + "<span>Check the headphones</span></button>" +
            '<button type="button" class="ear-btn ear-wide" data-ear="mark" data-tip="A line in the notes of the versions heard: this second and what was in each ear · N">' + ico("flag") + "<span>Mark this moment</span> <kbd>N</kbd></button></div>" +
          '<span class="ear-said" data-ear="said"></span></div>' +
      "</div>" +
      '<div class="ear-foot"><span><kbd>Space</kbd> play and pause</span><span><kbd>←</kbd><kbd>→</kbd> 5 seconds</span><span><kbd>D</kbd> two ears</span><span><kbd>S</kbd> swap the ears</span>' +
        '<span><kbd>1</kbd><kbd>2</kbd> only one</span><span><kbd>L</kbd><kbd>R</kbd><kbd>M</kbd> what both ears take</span><span><kbd>A</kbd> automatic switching</span><span><kbd>B</kbd> blind</span><span><kbd>N</kbd> mark</span></div>' +
      "</div>";
  }
  // HERESY 3324 (kitchen 08.12, the renderer's trace with the mode playing): a text written again, even the same, is a new text node, and the page's
  // body:has(…) rules then make the style of the whole page be worked out anew (2 900 elements in the mock, more in his library): the clock four times a
  // second and the check's words every frame did it. A text is written only when it changes
  function txt(el, x) { x = x == null ? "" : String(x); if (el && el.textContent !== x) el.textContent = x; }
  function say(x) { var e = S && S.box.querySelector('[data-ear="said"]'); if (e) txt(e, x || ""); }
  function label(m) {
    if (m === "dich") return letter(S.blind ? S.a : 1) + " · " + letter(S.blind ? 3 - S.a : 2);
    if (m === "swap") return letter(S.blind ? 3 - S.a : 2) + " · " + letter(S.blind ? S.a : 1);
    return tt("Only {0}").replace("{0}", m === "solo1" ? letter(S.blind ? S.a : 1) : letter(S.blind ? 3 - S.a : 2));
  }
  function paintCheck() {
    var cs = S.box.querySelector('[data-ear="checking"]'), side = checkSide();
    if (cs) txt(cs, !S.check ? "" : side === "L" ? tt("The noise is in the left ear now") : side === "R" ? tt("The noise is in the right ear now") : tt("Listen: left, then right"));
    S.box.classList.toggle("is-check-L", side === "L");
    S.box.classList.toggle("is-check-R", side === "R");
  }
  function paintTime() {
    if (!S) return;
    var t = now(), d = dur(), te = S.box.querySelector('[data-ear="time"]'), sk = S.box.querySelector('[data-ear="seek"] i');
    if (te) txt(te, clock(t) + " / " + clock(d));
    if (sk) sk.style.width = (d ? Math.min(100, t / d * 100) : 0).toFixed(2) + "%";
    paintCheck();
  }
  function loadState() {                  // HERESY 3320: what the set waited for still lacks: its megabytes in and to come (a version's own copy counts as in)
    var w = S.pend ? setOf(S.pend.src, S.pend.match) : S.started ? {} : wanted(), got = 0, size = 0, left = 0, each = {};
    Object.keys(w).forEach(function (u) {
      var m = S.mem[u], l = S.load[u], v = l ? 0 : own(S.info[u].lr), wl = v ? wholeOf(v) : null;
      if (source(u)) { each[u] = 1; if (m) { got += m.bytes; size += m.bytes; } return; }
      left++;
      if (wl && wl.state !== "none") {    // HERESY 3324: a version's own stereo on its way into the window's memory: its bytes in the bar
        each[u] = wl.size ? Math.min(1, wl.got / wl.size) : 0; got += wl.got; size += wl.size || wl.got; return;
      }
      each[u] = l && l.size ? Math.min(1, l.got / l.size) : 0;
      if (l) { got += l.got; size += l.size || l.got; }
    });
    return { left: left, got: got, size: size, each: each };
  }
  function paintLoad() {
    if (!S) return;
    var L = loadState(), box = S.box, row = box.querySelector('[data-ear="load"]'), busy = L.left > 0;
    row.hidden = !busy;
    if (busy) {
      row.querySelector("i").style.width = (L.size ? Math.min(100, L.got / L.size * 100) : 0).toFixed(1) + "%";
      txt(box.querySelector('[data-ear="loadt"]'), tt("Into memory before they play: {0} of {1} MB").replace("{0}", mb(L.got)).replace("{1}", L.size ? mb(L.size) : "…"));
    }
    var w = S.pend ? setOf(S.pend.src, S.pend.match) : wanted(), src = S.pend ? S.pend.src : S.src, match = S.pend ? S.pend.match : S.match;
    box.querySelectorAll("[data-ear-mode]").forEach(function (b) {
      var u = urlOf(layoutOf(b.dataset.earMode, src), match), f = L.each[u];
      var loading = w[u] && f != null && f < 1;
      b.classList.toggle("is-loading", !!loading);
      b.style.setProperty("--ld", loading ? String(f) : "1");
    });
    box.classList.toggle("is-loading", busy);
  }
  function paint() {
    if (!S) return;
    var box = S.box, lr = layout(S.mode), P = S.pair || {};
    box.querySelectorAll("[data-ear-mode]").forEach(function (b) { b.setAttribute("aria-pressed", String(b.dataset.earMode === S.mode)); });
    box.querySelectorAll("[data-ear-label]").forEach(function (e) { txt(e, label(e.dataset.earLabel)); });
    var ps = S.pend ? S.pend.src : null;
    box.querySelectorAll("[data-ear-src]").forEach(function (b) {
      var ear = b.dataset.earEar, s = b.dataset.earSrc;
      b.setAttribute("aria-pressed", String(S.src[ear] === s));
      b.classList.toggle("is-pending", !!ps && ps[ear] === s && S.src[ear] !== s);   // HERESY 3320: the source asked for, its layouts on their way
    });
    box.querySelector('[data-ear="link"]').checked = S.link;
    var ph = box.querySelector(".ear-phones"), pk = lr.join() + (S.blind ? "b" + S.a : "");
    if (ph.dataset.now !== pk) { ph.innerHTML = phonesNow(lr); ph.dataset.now = pk; }
    ["L", "R"].forEach(function (ear, k) {
      var side = box.querySelector('[data-ear-side="' + ear + '"]'), v = +lr[k][0], ch = lr[k][1];
      side.classList.toggle("v1", !S.blind && v === 1); side.classList.toggle("v2", !S.blind && v === 2); side.classList.toggle("vx", S.blind);
      txt(side.querySelector(".ear-num"), letter(v));
      txt(side.querySelector(".ear-ch"), ch);
      txt(side.querySelector(".ear-name"), S.blind ? "?" : S.ctx.labels[v - 1]);
      var g = S.match && P.gain_db ? P.gain_db[v - 1] : 0;
      txt(side.querySelector(".ear-lvl"), S.blind ? "" : g < -0.05 ? tt("lowered {0} dB to the other's loudness").replace("{0}", (-g).toFixed(1)) : tt("as it is"));
    });
    var sy = box.querySelector('[data-ear="sync"]');
    txt(sy, !S.pair ? tt("aligning to the sample…") : P.lag === 0 ? tt("aligned to the sample, no lag · switched by volume, no gap")
      : tt("aligned to the sample: 2 is {0} samples ({1} ms) {2} · switched by volume, no gap").replace("{0}", String(Math.abs(P.lag))).replace("{1}", (Math.abs(P.lag) / (P.rate || 48000) * 1000).toFixed(2))
        .replace("{2}", P.lag > 0 ? tt("later") : tt("earlier")));
    if (sy.title !== sy.textContent) sy.title = sy.textContent;   // the whole line under the pointer: a narrow head cuts it with an ellipsis
    var pb = box.querySelector('[data-ear="play"]');
    if (pb.dataset.ico !== String(S.want)) { pb.innerHTML = ico(S.want ? "pause" : "play"); pb.dataset.ico = String(S.want); } pb.setAttribute("aria-label", S.want ? "Pause" : "Play");
    pb.classList.toggle("is-wait", S.want && !S.playing);   // HERESY 3320: asked to play, the layouts still on their way (or starting together)
    var list = autoModes();
    box.querySelectorAll("[data-ear-am]").forEach(function (b) { b.setAttribute("aria-pressed", String(list.indexOf(b.dataset.earAm) >= 0)); });
    var gb = box.querySelector('[data-ear="auto"]'), runs = autoRuns();
    gb.setAttribute("aria-pressed", String(runs)); txt(gb.querySelector(".ear-go-t"), runs ? tt("Stop") : tt("Start"));   // HERESY 3320: the transport's own state
    var per = box.querySelector('[data-ear="per"]'); if (document.activeElement !== per) per.value = String(autoPer());
    txt(box.querySelector('[data-ear="perv"]'), tt("{0} s").replace("{0}", autoPer().toFixed(1)));
    txt(box.querySelector('[data-ear="autonow"]'), runs ? tt("Now: {0}").replace("{0}", label(S.mode)) : tt("Stopped"));
    box.querySelector('[data-ear="match"]').checked = S.pend ? S.pend.match : S.match;
    box.querySelector('[data-ear="blind"]').setAttribute("aria-pressed", String(S.blind));
    txt(box.querySelector('[data-ear="q"]'), S.blind ? tt("Which one is A?") : tt("Turn Blind on, listen, then guess"));
    box.querySelectorAll("[data-ear-guess]").forEach(function (b) { txt(b, tt("A is {0}").replace("{0}", b.dataset.earGuess)); b.disabled = !S.blind; });
    txt(box.querySelector('[data-ear="score"]'), tt("{0} of {1}").replace("{0}", S.score.ok).replace("{1}", S.score.n));
    txt(box.querySelector('[data-ear="chance"]'), (S.said ? S.said + " · " : "") + (S.score.n >= 3 ? tt("as many by luck alone: {0} %").replace("{0}", (chance(S.score.ok, S.score.n) * 100).toFixed(1)) : S.score.n ? "" : ""));
    box.querySelector('[data-ear="check"]').disabled = !!S.check;
    box.classList.toggle("is-blind", S.blind);
    paintLoad();
    paintTime();
  }
  function setSrc(ear, s) {
    var base = S.pend ? S.pend.src : S.src, n = { L: base.L, R: base.R };
    if (S.link || ear === "both") { n.L = n.R = s; put(K_SRC, s === "M" ? null : s); }
    else n[ear] = s;
    // HERESY 3324 (the verifier of 3320: in «only 1» and «only 2» the source buttons were disabled, so two of the four clicks of Viktor's sequence, made
    // while the auto-switcher stood on one of them, were dropped without a word, while the keys L R M acted and stopped the turns): never disabled, and a
    // click and a key act alike. With the auto-switcher on, a source changes the two versions' layouts and the turns go on (the version's own stereo has no
    // source of its own); in «only 1» or «only 2» chosen by hand, a source goes to 1·2 with it, so what was asked is heard
    var solo = S.mode === "solo1" || S.mode === "solo2";
    change(n, S.pend ? S.pend.match : S.match, solo && !S.auto.on ? "dich" : "");
    if (S.ctx.onSrc) S.ctx.onSrc(S.link || ear === "both" ? s : "");
  }
  function onKey(e) {
    if (!S) return;
    if (document.querySelector(".hd-back:not([hidden]):not(.is-leaving)")) return;   // a dialog over the mode has the keys
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    var k = e.key, low = k.length === 1 ? k.toLowerCase() : k, t = e.target;
    if (t && /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName) && t.type !== "checkbox" && t.type !== "range" && k !== "Escape") return;
    var hit = true;
    if (k === "Escape") close();
    else if (k === " ") { if (S.want) pauseAll(); else playAll(); }
    else if (k === "ArrowLeft" || k === "ArrowRight") { if (t && t.type === "range") return; seek(now() + (k === "ArrowRight" ? 5 : -5)); }
    else if (low === "d") go("dich");
    else if (low === "s") go(S.mode === "dich" ? "swap" : "dich");
    else if (k === "1") go("solo1");
    else if (k === "2") go("solo2");
    else if (low === "l" || low === "r" || low === "m") { S.link = true; put(K_LINK, null); setSrc("both", low.toUpperCase()); }
    else if (low === "a") autoKey();
    else if (low === "b") blind(!S.blind);
    else if (low === "n") mark();
    else hit = false;
    if (hit) e.preventDefault();
    if (hit || k !== "Tab") e.stopPropagation();       // the mode is modal: the window's and the Studio's own keys wait under it
  }
  function onClick(e) {
    var b = e.target.closest("[data-ear], [data-ear-mode], [data-ear-src], [data-ear-am], [data-ear-guess]");
    if (!b || !S) return;
    if (b.dataset.earMode) return go(b.dataset.earMode);
    if (b.dataset.earSrc) return setSrc(b.dataset.earEar, b.dataset.earSrc);
    if (b.dataset.earGuess) return guess(+b.dataset.earGuess);
    if (b.dataset.earAm) {
      var list = autoModes(), m = b.dataset.earAm, at0 = list.indexOf(m);
      if (at0 >= 0) { if (list.length <= 2) return say(tt("Two or three layouts take turns: keep two at least")); list.splice(at0, 1); }
      else { if (list.length >= 3) return say(tt("Two or three layouts take turns: three at most")); list.push(m); }
      put(K_AUTO, list.join(",") === "dich,swap" ? null : MODES.filter(function (x) { return list.indexOf(x) >= 0; }).join(","));
      say("");
      if (S.auto.on) autoFrom();
      pump(); paint();
      return;
    }
    var w = b.dataset.ear;
    if (w === "close") return close();
    if (w === "play") return S.want ? pauseAll() : playAll();
    if (w === "back" || w === "fwd") return seek(now() + (w === "fwd" ? 5 : -5));
    if (w === "auto") return autoKey();
    if (w === "blind") return blind(!S.blind);
    if (w === "check") return check();
    if (w === "mark") return mark();
    if (w === "seek") { var r = b.getBoundingClientRect(); return seek((e.clientX - r.left) / Math.max(1, r.width) * dur()); }
  }
  function onChange(e) {
    var w = e.target.dataset ? e.target.dataset.ear : "";
    if (w === "link") { S.link = e.target.checked; put(K_LINK, S.link ? null : "0"); var s = S.pend ? S.pend.src : S.src; if (S.link && s.L !== s.R) setSrc("both", s.L); else paint(); }
    if (w === "match") { var m = e.target.checked; put(K_MATCH, m ? null : "0"); change(S.pend ? S.pend.src : S.src, m, ""); }
    if (w === "per") { put(K_PER, e.target.value === "3" ? null : e.target.value); if (S.auto.on) autoFrom(); paint(); }
  }

  function open(ctx) {
    if (S) close();
    var back = document.createElement("div");
    back.className = "ear-back";
    back.innerHTML = html();
    var s0 = src0();
    S = { ctx: ctx, back: back, box: back.querySelector(".ear-box"), els: {}, mem: {}, load: {}, failed: {}, info: {}, pend: null, started: false, pairDone: false,
          cur: "", mode: "dich", playing: false, want: ctx.play !== false, t: Math.max(0, ctx.at || 0),
          src: { L: s0, R: s0 }, link: get(K_LINK) !== "0", match: get(K_MATCH) !== "0", blind: false, a: 1, score: { ok: 0, n: 0 }, said: "",
          auto: { on: false, timer: 0, k: 0, at: 0, done: 0 }, pair: null, check: null, checkEl: null, checkUrl: "", checkOn: false, checkWas: false, checkLoop: false, lit: null, litTimer: 0, switches: 0, resyncs: 0, syncs: 0, syncing: false,
          lastSync: 0, most: 0, swOff: [], pre: false, regroups: 0, preparing: false, opened: performance.now() };
    if (!S.link && ctx.src) S.src.L = S.src.R = ctx.src;
    var bs = S.box.querySelector('[data-ear="basis"]'), tk = ctx.basis === "tokens";   // HERESY 3313: the same latents, or the same music tokens (other latents, aligned)
    bs.textContent = tt(tk ? "same music tokens" : "same latents"); bs.dataset.basis = tk ? "tokens" : "latents";
    bs.dataset.tip = tt(tk ? "The two share one AR's music tokens: two NAR saves, or decoders, of one music; their latents differ, so the lab aligns them to the sample"
      : "The two were decoded from one set of latents: two decoders of one music");
    S.box.querySelector('[data-ear="load"]').dataset.tip = tt("Each layout fetched whole into memory before they play: from memory nothing waits on the line, and a switch lands on the same second");
    document.body.appendChild(back);
    S.box.addEventListener("click", onClick);
    S.box.addEventListener("change", onChange);
    S.box.addEventListener("input", function (e) { if (e.target.dataset && e.target.dataset.ear === "per") { put(K_PER, e.target.value === "3" ? null : e.target.value); paint(); } });
    back.addEventListener("mousedown", function (e) { if (e.target === back) close(); });
    document.addEventListener("keydown", onKey, true);
    S.lang = function () { paint(); };
    window.addEventListener("ruach-lang", S.lang);
    S.timer = setInterval(keep, 250);
    S.cur = url(layout("dich"));
    S.checkUrl = URL.createObjectURL(checkWav());   // HERESY 3324: the check made here and ready before any click
    S.checkEl = checkMake();
    var v = ctx.versions, q = function (k, x) { return "&" + k + "=" + encodeURIComponent(x || ""); }, mine = S;
    // the pair first (the second's lag places its own copy, the gains lower the louder), then the layouts into memory
    var paired = function (j) { if (S !== mine) return; if (j) S.pair = j; S.pairDone = true; pump(); arrivedNone(); paint(); };
    fetch("/lab/ears?full=1" + q("v1", v[0].take) + q("p1", v[0].path) + q("v2", v[1].take) + q("p2", v[1].path)).then(function (r) { return r.ok ? r.json() : null; })
      .then(paired, function () { paired(null); });   // the lab away: the layouts say it
    pump();                               // 1·2 and 2·1 on their way meanwhile
    paint();
    S.box.focus();
    return S;
  }
  function arrivedNone() {                // the set already in memory (both versions' own copies, and 1·2, 2·1 made before): it starts at once
    if (S && !S.started && ready(wanted())) { S.started = true; regroup(null); }
  }
  function close() {
    if (!S) return;
    var s = S, t = now();
    S = null;
    clearInterval(s.timer); clearTimeout(s.auto.timer);
    document.removeEventListener("keydown", onKey, true);
    window.removeEventListener("ruach-lang", s.lang);
    Object.keys(s.load).forEach(function (u) { s.load[u].stop(); });
    Object.keys(s.els).forEach(function (u) { var a = s.els[u]; a.pause(); a.removeAttribute("src"); a.load(); });
    clearInterval(s.litTimer);
    if (s.lit) s.lit.forEach(function (x) { x.cancel(); });
    if (s.checkEl) { s.checkEl.pause(); s.checkEl.removeAttribute("src"); s.checkEl.load(); }
    if (s.checkUrl) URL.revokeObjectURL(s.checkUrl);
    Object.keys(s.mem).forEach(function (u) { URL.revokeObjectURL(s.mem[u].url); });   // HERESY 3320: the memory given back (the versions' own copies are the window's)
    s.back.remove();
    if (s.ctx.onClose) s.ctx.onClose(t);
  }
  function state() {                      // for the checks
    if (!S) return null;
    var h = heard(), L = loadState();
    return { mode: S.mode, layout: layout(S.mode), src: S.src, link: S.link, match: S.match, blind: S.blind, a: S.a, score: S.score, playing: S.playing, want: S.want, t: now(),
             heard: S.cur, els: Object.keys(S.els).map(function (u) { var a = S.els[u]; return { u: u, v: a.volume, paused: a.paused, t: at(a), ready: a.readyState, own: /^blob:/.test(a.src) && !S.mem[u], gain: a._gain, off: a._off }; }),
             volume: h ? h.volume : null, floor: FLOOR, drift: drift(), most: S.most, swOff: S.swOff.slice(), pre: !!S.pre, resyncs: S.resyncs, startTries: S.startTries || 0, syncing: S.syncing, switches: S.switches, pair: S.pair,
             auto: { on: S.auto.on, runs: autoRuns(), modes: autoModes(), per: autoPer() }, check: !!S.check, checkOn: !!S.checkOn, checkIn: !!(S.checkEl && S.checkEl.readyState >= 4),
             lit: S.lit ? S.lit.map(function (x) { return [x.playState, !!x.pending, x.startTime == null ? null : Math.round(x.startTime), x.currentTime == null ? null : Math.round(x.currentTime)]; }) : null,
             started: S.started, preparing: !!S.preparing, pend: S.pend, load: { left: L.left, got: L.got, size: L.size, inMemory: Object.keys(S.mem).length, loading: Object.keys(S.load) }, failed: S.failed };
  }
  window.HeresyEars = { open: open, close: close, state: state, elements: function () { return S ? Object.keys(S.els).map(function (u) { return S.els[u]; }) : []; }, layout: function (m) { return S ? layout(m) : null; }, checkElement: function () { return S ? S.check : null; }, wholeChanged: function () { if (S) arrived(); }, chance: chance, src: src0, PHONES: PHONES };
})();
