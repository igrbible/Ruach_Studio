// HERESY 1057 (Viktor): the Studio's own dialogs instead of the browser's confirm() and prompt().
// HeresyDialog.confirm(text, {ok, cancel, alt, danger, must}) -> Promise<boolean|"alt">; alt: a third button between the two
// (HERESY 1169), its answer "alt"; must: one of the buttons and nothing else
// answers (Esc and a click beside the box do not), for a choice the page cannot make for you (HERESY 1166)
// HeresyDialog.prompt(text, value, {ok, placeholder, max, name}) -> Promise<string|null>; name (HERESY 2462): true (its length left to max, the field's own, as before) or {max, file}: the field is a name,
// held to HeresyNames' rule: a name it refuses is said under the field, with the cleaned one to take, and the dialog stays open
// HeresyNames.refusal(name, {max, file}) -> "" or what is wrong · cleaned(name, {max, file}) · ask(name, {max, file}) -> Promise<name|null> (HERESY 2462)
// prompt's emoji (HERESY 2919): {value, section, used}: a button with the workspace's emoji inside the field, before the name; a click opens the grid
// (heresy-wsemoji.js); the choice is left in opts.emoji.value ("" none). A name that begins with one of the Studio's own marks (💎, 🙈) keeps it there:
// the button stands aside while it does
// HeresyDialog.choose(text, items, {cancel, more, filter}) -> Promise<value|null> (HERESY 1167): a list to pick from, one
// click picks; items [{value, label, depth, current, note}]; more [{label, value}]: buttons under the list; a filter
// field above the list when it is long; an item's cls and opts.boxCls (HERESY 3131): classes of its own on its row and on the box
// opts.hold(yes) (HERESY 3576): asked before confirm closes, by its button (true) or by Esc, Cancel and a click beside it (false); true keeps it open
// The first paragraph of the text is the title, the rest the explanation. Enter answers yes (or
// gives the field), Esc answers no; a click beside the box is no as well. One dialog at a time.
(function () {
  "use strict";

  var chain = Promise.resolve();
  // HERESY 1729 (Viktor 22.10.2026: «вставлять его же волну и тегировать по волне донора и грядущей»): opts.wave {peaks (or their promise), seconds,
  // marks [{a, b, kind, label}], forItem(value), forValues(values)}: the take's own wave over the dialog, its stretches marked by kind
  var WAVE_KINDS = { donor: ["--amber", "#e8a33d"], place: ["--patina", "#6fb3a8"], cut: ["--bad", "#ee7a68"], keep: ["--good", "#86c07d"] };
  function waveHtml(opts) { return opts && opts.wave ? '<canvas class="hd-wave" aria-hidden="true"></canvas>' : ""; }
  function waveDraw(back, opts, marks) {
    var w = opts && opts.wave, cv = back.querySelector(".hd-wave");
    if (!w || !cv) return;
    cv._marks = marks || w.marks || [];
    Promise.resolve(w.peaks).then(function (peaks) {
      var dpr = window.devicePixelRatio || 1, W = Math.max(1, Math.round(cv.clientWidth * dpr)), H = Math.max(1, Math.round(cv.clientHeight * dpr));
      cv.width = W; cv.height = H;
      var g = cv.getContext("2d"), cs = getComputedStyle(document.documentElement), sec = +w.seconds || 1;
      var col = function (k) { var v = WAVE_KINDS[k] || WAVE_KINDS.donor; return (cs.getPropertyValue(v[0]) || "").trim() || v[1]; };
      g.clearRect(0, 0, W, H);
      (cv._marks || []).forEach(function (m) {
        var x0 = Math.max(0, Math.min(W, m.a / sec * W)), x1 = Math.max(x0 + 2 * dpr, Math.min(W, m.b / sec * W));
        g.globalAlpha = 0.2; g.fillStyle = col(m.kind); g.fillRect(x0, 0, x1 - x0, H);
        g.globalAlpha = 1; g.fillRect(x0, 0, x1 - x0, 2 * dpr);
      });
      var n = peaks && peaks.length ? peaks.length : 0, ink = (cs.getPropertyValue("--muted") || "").trim() || "#8a8a8a";
      if (n) {
        g.globalAlpha = 0.75; g.fillStyle = ink;
        var bw = W / n, mid = H / 2 + 4 * dpr, amp = (H - 16 * dpr) / 2;
        for (var i = 0; i < n; i++) { var v = Math.min(1, +peaks[i] || 0) * amp; g.fillRect(i * bw, mid - v, Math.max(1, bw * 0.7), Math.max(1, v * 2)); }
      }
      g.globalAlpha = 1; g.font = Math.round(10.5 * dpr) + "px " + ((cs.getPropertyValue("--sans") || "").trim() || "sans-serif"); g.textBaseline = "top";
      (cv._marks || []).forEach(function (m) {
        if (!m.label) return;
        var x0 = Math.max(0, Math.min(W - 4 * dpr, m.a / sec * W));
        g.fillStyle = col(m.kind); g.fillText(m.label, x0 + 3 * dpr, 4 * dpr);
      });
    }, function () { /* no wave: the dialog as it was */ });
  }
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }

  // HERESY 2462 (Viktor 12.11.2026: «нужно прикрутить сторожа, чтобы не пропускал спец символы в названия пространств и треков как в Библиотеке,
  // так и везде, где присваивается имя или есть возможность переименования. /\*~ и другие»; « / » in a workspace's name had made it a section and
  // hidden 15 takes, 2437): one rule for every name the page gives, the lab's lab/name_rule.py letter for letter (test_names_2462.py runs both).
  // A name never holds / \ * ~ ? : " < > | nor an invisible control character, never begins with a dot, keeps to its length; a name that becomes a
  // file (file: true) never ends with a dot. Spaces at its edges are trimmed, as every field always did. Refused aloud with the cleaned name offered,
  // never changed quietly. A name already there is not judged: only what is made or renamed.
  var NAME_FORBIDDEN = '/\\*~?:"<>|';
  var NAME_CONTROL = /[\u0000-\u001f\u007f-\u009f\u2028\u2029\u202a-\u202e\u2066-\u2069\ufeff]/;
  var NAME_CONTROL_ALL = new RegExp(NAME_CONTROL.source, "g");
  function nameMax(opts) { return opts && opts.max !== undefined ? +opts.max || 0 : 80; }
  function nameTrim(s) { return String(s == null ? "" : s).replace(/^ +| +$/g, ""); }
  function nameRefusal(name, opts) {
    var s = nameTrim(name), max = nameMax(opts), n = Array.from(s).length;
    var bad = NAME_FORBIDDEN.split("").filter(function (c) { return s.indexOf(c) >= 0; });
    if (bad.length) return "“" + s + "”: a name cannot hold " + bad.join(" ");
    if (NAME_CONTROL.test(s)) return "“" + s.replace(NAME_CONTROL_ALL, "") + "”: a name cannot hold invisible control characters";
    if (s.charAt(0) === ".") return "“" + s + "”: a name cannot begin with a dot";
    if (opts && opts.file && s.slice(-1) === ".") return "“" + s + "”: the name of a file cannot end with a dot";
    if (max && n > max) return "“" + s + "”: a name is " + max + " characters at most (it has " + n + ")";
    return "";
  }
  function nameCleaned(name, opts) {
    var max = nameMax(opts), s = String(name == null ? "" : name).replace(NAME_CONTROL_ALL, "");
    s = s.replace(/\s*[\/\\|]\s*/g, "-").replace(/\s*:\s*/g, " · ").replace(/[*~?"<>]/g, "").replace(/\s+/g, " ");
    s = nameTrim(s).replace(/^[. ]+/, "");
    if (max) s = nameTrim(Array.from(s).slice(0, max).join(""));
    if (opts && opts.file) s = s.replace(/[. ]+$/, "");
    return s;
  }
  var NAME_SAID = 'Names never hold / \\ * ~ ? : " < > | nor invisible characters.';
  // a field of the page's own (not this dialog's): its name as it is when the rule takes it, else the question with the cleaned one, null when not taken
  function nameAsk(name, opts) {
    var why = nameRefusal(name, opts);
    if (!why) return Promise.resolve(nameTrim(name));
    var clean = nameCleaned(name, opts);
    if (!clean || nameRefusal(clean, opts)) return queued("alert", why + "\n\n" + NAME_SAID, null, {}).then(function () { return null; });
    return queued("confirm", why + "\n\n" + NAME_SAID, null, { ok: "Use “" + clean + "”" }).then(function (yes) { return yes ? clean : null; });
  }

  function show(kind, text, value, opts) {
    opts = opts || {};
    var parts = String(text || "").split(/\n\s*\n/), title = parts.shift(), body = parts.join("\n\n");
    return new Promise(function (resolve) {
      var back = document.createElement("div"), before = document.activeElement;
      back.className = "hd-back";
      back.innerHTML = '<div class="hd-box' + (opts.cls ? " " + esc(opts.cls) : "") + '" role="dialog" aria-modal="true" aria-label="' + esc(title) + '">' +   // HERESY 1825: a class of its own
        '<div class="hd-title">' + esc(title) + "</div>" + (opts.html ? '<div class="hd-body hd-html">' + opts.html + "</div>" : body ? '<div class="hd-body">' + esc(body) + "</div>" : "") + waveHtml(opts) +   // HERESY 2847: opts.html, a body its caller built and escaped
        (kind === "prompt" && opts.area ? '<textarea class="hd-input hd-area" rows="' + (opts.rows || 8) + '" maxlength="' + (opts.max || 4000) + '" placeholder="' + esc(opts.placeholder || "") + '"></textarea>' + (opts.max && opts.max <= 1000 ? '<div class="hd-count" aria-live="polite"></div>' : "")   // HERESY 1428: lines, Ctrl+Enter keeps; 1802: a short one counts
          : kind === "prompt" ? (opts.emoji ? '<div class="hd-emfield"><button type="button" class="hd-em" aria-label="The workspace\'s emoji" data-tip="The emoji before its name: one, any but the Studio\'s own marks; none shows the faint icon"></button>' : "") +
            '<input type="text" class="hd-input" maxlength="' + (opts.max || 200) + '" placeholder="' + esc(opts.placeholder || "") + '" />' + (opts.emoji ? "</div>" : "") +
            (opts.name ? '<div class="hd-name-bad" role="alert" hidden><span class="hd-name-say"></span><span class="hd-name-rule">' + esc(NAME_SAID) + '</span>' +
              '<button type="button" class="btn ghost small hd-name-use"></button></div>' : "") : "") +   // HERESY 2462
        '<div class="hd-acts">' + (kind === "alert" || opts.cancel === false ? "" : '<button type="button" class="btn ghost small hd-no">' + esc(opts.cancel || "Cancel") + "</button>") +
        (opts.alt && kind === "confirm" ? '<button type="button" class="btn ghost small hd-alt">' + esc(opts.alt) + "</button>" : "") +
        '<button type="button" class="btn small ' + (opts.danger ? "danger-fill" : "primary") + ' hd-yes">' + esc(opts.ok || (kind === "prompt" ? "OK" : opts.danger ? "Delete" : "OK")) + "</button></div></div>";
      document.body.appendChild(back);
      var input = back.querySelector(".hd-input");
      if (input) { input.value = value == null ? "" : String(value); }
      // HERESY 2462: a name's field says at once what the rule refuses, and offers the cleaned name; OK keeps the dialog open until it is fixed
      var nameOpts = kind === "prompt" && opts.name ? (opts.name === true ? { max: 0 } : opts.name) : null, nameBox = back.querySelector(".hd-name-bad");
      function nameCheck() {
        if (!nameOpts || !nameBox) return "";
        var why = nameRefusal(input.value, nameOpts), use = nameBox.querySelector(".hd-name-use"), clean = why ? nameCleaned(input.value, nameOpts) : "";
        nameBox.hidden = !why;
        nameBox.querySelector(".hd-name-say").textContent = why;
        use.hidden = !clean || !!nameRefusal(clean, nameOpts);
        use.textContent = clean ? "Use \u201c" + clean + "\u201d" : "";
        use.dataset.clean = clean;
        input.setAttribute("aria-invalid", why ? "true" : "false");
        return why;
      }
      if (nameBox) {
        input.addEventListener("input", nameCheck);
        nameBox.querySelector(".hd-name-use").addEventListener("click", function () { input.value = this.dataset.clean || ""; nameCheck(); input.focus(); });
        nameCheck();
      }
      var emBtn = back.querySelector(".hd-em"), HE = window.HeresyWsEmoji;   // HERESY 2919: the workspace's emoji beside its name
      function emPaint() {
        if (!emBtn || !HE) return;
        var v = opts.emoji.value || "", sys = HE.lead(input.value).emoji;
        sys = sys && HE.reserved(sys) ? sys : "";
        emBtn.innerHTML = v && !sys ? '<span class="hd-em-e">' + esc(v) + "</span>" : sys ? '<span class="hd-em-e">' + esc(sys) + "</span>" : HE.faint(!!opts.emoji.section);
        emBtn.classList.toggle("is-faint", !v && !sys);
        emBtn.disabled = !!sys;
        var tl = function (s) { return window.RuachI18n ? window.RuachI18n.t(s) : s; };
        emBtn.dataset.tip = sys ? tl("{0} holds the emoji's place: one of the Studio's own marks (a 💎 set, a 🙈 blind set), kept in the name").replace("{0}", sys)
                                : tl("The emoji before its name: one, any but the Studio's own marks; none shows the faint icon");
      }
      if (emBtn && HE) {
        emBtn.addEventListener("click", function () {
          HE.pick(emBtn, { current: opts.emoji.value || "", section: !!opts.emoji.section, used: opts.emoji.used || [] }).then(function (v) {
            if (v !== null) opts.emoji.value = v;
            emPaint();
            input.focus();
          });
        });
        input.addEventListener("input", emPaint);
        emPaint();
      } else if (emBtn) emBtn.hidden = true;
      var count = back.querySelector(".hd-count");       // HERESY 1802: how much of the note's room is taken
      if (count && input) {
        var said = function () { count.textContent = input.value.length + " / " + opts.max; count.classList.toggle("is-full", input.value.length >= opts.max); };
        input.addEventListener("input", said); said();
      }
      // HERESY 2001 (Viktor: «предохранитель, если нечаянно кликнул мимо… при изменённом тексте заметки»): a window of many lines asks before
      // changed words go (a click beside it, Esc, Cancel); unchanged, it closes at once
      var initial = input ? input.value : null, guarded = kind === "prompt" && (!!opts.area ? opts.guard !== false : opts.guard === true);   // HERESY 2039: one line when told
      function dismiss() {
        if (opts.hold && opts.hold(false)) return;       // HERESY 3576: a dialog that is still at work (files on their way) decides itself whether it may close
        if (!guarded || !input || input.value === initial) return done(false);
        var g = back.querySelector(".hd-guard");
        if (g) { g.querySelector(".hd-guard-back").focus(); return; }
        var acts = back.querySelector(".hd-acts");
        acts.hidden = true;
        g = document.createElement("div");
        g.className = "hd-guard";
        g.setAttribute("role", "alert");
        g.innerHTML = '<div class="hd-guard-say">The text has changed: keep it, or let the changes go?</div><div class="hd-acts">' +
          '<button type="button" class="btn ghost small hd-guard-drop">Let the changes go</button>' +
          '<button type="button" class="btn ghost small hd-guard-back">Back to the text</button>' +
          '<button type="button" class="btn primary small hd-guard-keep">' + esc(opts.ok || "OK") + "</button></div>";
        acts.parentNode.insertBefore(g, acts.nextSibling);
        g.querySelector(".hd-guard-drop").addEventListener("click", function () { done(false); });
        g.querySelector(".hd-guard-back").addEventListener("click", unguard);
        g.querySelector(".hd-guard-keep").addEventListener("click", function () { done(true); });
        g.querySelector(".hd-guard-back").focus();
      }
      function unguard() {
        var g = back.querySelector(".hd-guard");
        if (g) g.remove();
        back.querySelector(".hd-acts").hidden = false;
        if (input) input.focus();
      }
      function done(yes) {
        if (yes === true && opts.hold && opts.hold(true)) return;   // HERESY 3576: its button starts work the dialog shows, and closes when that is done
        if (yes === true && nameOpts && input && nameCheck()) { input.focus(); return; }   // HERESY 2462: never a refused name, never a quiet change
        back.classList.add("is-leaving");
        setTimeout(function () { back.remove(); }, 120);
        if (before && before.focus) { try { before.focus({ preventScroll: true }); } catch (e) { /* gone */ } }
        resolve(kind === "prompt" ? (yes ? input.value : null) : yes === "alt" ? "alt" : !!yes);
      }
      // HERESY 1169 (Viktor: «По кнопкам в F5 диалоге - добавь LEFT/RIGHT клавиатурными передвижение по кнопкам»): ← and → go along
      // the buttons; Enter presses the one in focus (with arrows it may be another than Yes), else Yes as before
      function key(e) {
        var buttons = Array.prototype.slice.call(back.querySelectorAll(".hd-acts:not([hidden]) button")), at = buttons.indexOf(document.activeElement);   // HERESY 2001: the guard's when it asks
        if ((e.key === "ArrowLeft" || e.key === "ArrowRight") && document.activeElement !== input && buttons.length > 1 && !(opts.hold && document.activeElement && /^(INPUT|SELECT)$/.test(document.activeElement.tagName))) {   // HERESY 3576: a dialog with fields of its own keeps their arrows
          e.preventDefault(); e.stopPropagation();
          var to = at < 0 ? buttons.length - 1 : (at + (e.key === "ArrowRight" ? 1 : -1) + buttons.length) % buttons.length;
          buttons[to].focus();
        }
        else if (e.key === "Enter" && opts.area && document.activeElement === input && !(e.ctrlKey || e.metaKey)) { /* a new line */ }
        else if (e.key === "Enter" && document.activeElement && document.activeElement.classList.contains("hd-name-use")) { e.preventDefault(); e.stopPropagation(); document.activeElement.click(); }   // HERESY 2462
        else if (e.key === "Enter" && document.activeElement && document.activeElement.classList.contains("hd-em")) { e.preventDefault(); e.stopPropagation(); document.activeElement.click(); }   // HERESY 2919: the emoji's grid
        else if (e.key === "Enter" && !e.shiftKey) {
          e.preventDefault(); e.stopPropagation();
          if (at >= 0 && !buttons[at].classList.contains("hd-yes")) buttons[at].click(); else done(true);
        }
      }
      RuachEsc.on(back, function () { if (back.querySelector(".hd-guard")) unguard(); else if (!opts.must) dismiss(); },
        { keys: key, beside: function () { if (!opts.must) dismiss(); } });   // HERESY 2001: through the guard; 3570: its keys and presses are no window's under it
      back.querySelector(".hd-yes").addEventListener("click", function () { done(true); });
      var no = back.querySelector(".hd-no"), alt = back.querySelector(".hd-alt");
      if (no) no.addEventListener("click", function () { dismiss(); });
      if (alt) alt.addEventListener("click", function () { done("alt"); });
      if (opts.onBox) opts.onBox(back, done);             // HERESY 2847: the caller's own links in its body (opts.cancel false: two buttons, no Cancel)
      requestAnimationFrame(function () { back.classList.add("is-on"); waveDraw(back, opts); (input || back.querySelector(".hd-yes")).focus(); if (input && !opts.area) input.select(); });
    });
  }
  // HERESY 1167 (Viktor: «кликаешь на него... и вуаля»): a list in the Studio's dialog; a click on a row is the answer
  // HERESY 1709: an item's own tip (opts.tipSide, opts.tipWidth: where the page's tip stands and how wide)
  function tipAttrs(it, opts) {
    if (!it.tip) return "";
    return ' data-tip="' + esc(it.tip) + '"' + (opts.tipSide ? ' data-tip-side="' + esc(opts.tipSide) + '"' : "") + (opts.tipWidth ? ' data-tip-width="' + esc(opts.tipWidth) + '"' : "");
  }
  // HERESY 2956: a row's petal button (its sections to the right)
  function petalBtn(i) { return '<button type="button" class="hd-petal-btn" data-p="' + i + '" aria-haspopup="listbox" aria-expanded="false" aria-label="Its sections" data-tip="Its sections">\u203a</button>'; }
  function showChoose(text, items, opts) {
    opts = opts || {};
    var parts = String(text || "").split(/\n\s*\n/), title = parts.shift(), body = parts.join("\n\n");
    return new Promise(function (resolve) {
      var back = document.createElement("div"), before = document.activeElement, long = items.length > 8;
      // HERESY 2956: a list of workspaces brings each row's emoji (em) in a column of its own, as the Librarian's column and the menus hold it (em "":
      // the column's faint icon, a leaf for a section: emSec); muted: shown, saying why (its tip), never chosen; marks: the Studio's signs after the name;
      // head: a caption row (Archived), never chosen
      var HE = window.HeresyWsEmoji, emCol = items.some(function (x) { return x && x.em !== undefined; });
      // HERESY 2956 (Viktor 23.11.2026: «подкатегории открывающимися лепестком справа, все в едином оверлее»): opts.petals: a row deeper than the one
      // before it at its top is in a petal (shown in the list only while a filter's words find it, with its path); kidsOf(i): the rows one level under i
      var petals = !!opts.petals, more = opts.petalMore || function () { return []; };
      var kidsOf = function (i) {
        var d = items[i].depth || 0, out = [];
        for (var j = i + 1; j < items.length && !items[j].head && (items[j].depth || 0) > d; j++) if ((items[j].depth || 0) === d + 1) out.push(j);
        return out;
      };
      var hasPetal = function (i) { return petals && !items[i].head && (kidsOf(i).length > 0 || more(items[i]).length > 0); };
      var emCell = function (it) {
        if (!emCol) return "";
        if (it.em === undefined) return '<span class="hd-item-em" aria-hidden="true"></span>';
        return '<span class="hd-item-em' + (it.em ? "" : " is-faint") + (it.emSec ? " is-sec" : "") + '" aria-hidden="true">' + (it.em ? esc(it.em) : HE && HE.faint ? HE.faint(!!it.emSec) : "") + "</span>";
      };
      back.className = "hd-back";
      back.innerHTML = '<div class="hd-box hd-choose' + (opts.boxCls ? " " + esc(opts.boxCls) : "") + '" role="dialog" aria-modal="true" aria-label="' + esc(title) + '">' +   // HERESY 3131: boxCls
        // HERESY 2872 (opts.closeTop: Viktor 19.11.2026, about 23:20): the close ✕ in the title row, right, and no footer when nothing else is in it
        (opts.closeTop ? '<div class="hd-title hd-title-x"><span>' + esc(title) + '</span><button type="button" class="hd-x hd-no" aria-label="' + esc(opts.cancel || "Cancel") + '" data-tip="' + esc(opts.cancel || "Cancel") + '">\u2715</button></div>'
          : '<div class="hd-title">' + esc(title) + "</div>") + (body ? '<div class="hd-body">' + esc(body) + "</div>" : "") +
        waveHtml(opts) + (long ? '<input type="search" class="hd-input hd-filter" placeholder="' + esc(opts.filter || "Filter") + '" />' : "") +
        '<div class="hd-list" role="listbox">' + items.map(function (it, i) {
          if (it.head) return '<div class="hd-head" role="presentation">' + esc(it.head) + "</div>";   // HERESY 2956
          return '<button type="button" role="option" class="hd-item' + (it.current ? " is-current" : "") + (petals && (it.depth || 0) > 0 ? " is-kid" : "") + (it.muted ? " is-muted" : "") + (emCol ? " has-em" : "") + (it.cls ? " " + esc(it.cls) : "") + '" data-i="' + i +   // HERESY 3131: cls
            '" data-q="' + esc((String(it.label || "") + " " + (it.note == null ? "" : String(it.note)) + " " + (it.em || "")).toLowerCase()) +   // HERESY 2956: its emoji found too (2919b)
            '" style="--depth:' + (it.depth || 0) + '"' + tipAttrs(it, opts) + (it.current ? ' aria-selected="true"' : "") + (it.muted ? ' aria-disabled="true"' : "") + '>' + emCell(it) + (it.path ? '<span class="hd-item-path" translate="no">' + esc(it.path) + " \u203a </span>" : "") + '<span class="hd-item-label"' + (it.words ? "" : ' translate="no"') + '>' +   // HERESY 1853: the parents before the name   // HERESY 1379b: words: true, a word to translate, not a name
            esc(it.label) + "</span>" + (it.marks ? '<span class="hd-item-marks" aria-hidden="true">' + esc(it.marks) + "</span>" : "") + (it.note != null && it.note !== "" ? '<span class="hd-item-note">' + esc(it.note) + "</span>" : "") +
            (it.current ? '<span class="hd-item-tick" aria-hidden="true">\u2713</span>' : "") + "</button>" +
            // HERESY 2872: an item's own second action, a small button at its row's end ({value, label, tip}): the answer is its value
            (it.act ? '<button type="button" class="btn ghost small hd-item-act" data-a="' + i + '" aria-label="' + esc(it.act.tip || it.act.label) + '"' +
              (it.act.tip ? ' data-tip="' + esc(it.act.tip) + '"' : "") + ">" + esc(it.act.label) + "</button></div>" : "");
        }).map(function (h, i) {
          if (hasPetal(i)) return '<div class="hd-row has-petal' + ((items[i].depth || 0) > 0 ? " is-kid" : "") + '" data-pi="' + i + '">' + h + petalBtn(i) + "</div>";   // HERESY 2956
          return items[i].act ? '<div class="hd-row">' + h : h;
        }).join("") + "</div>" +
        (opts.closeTop && !(opts.more || []).length ? "" : '<div class="hd-acts">' + (opts.more || []).map(function (m, i) {
          return '<button type="button" class="btn ghost small hd-more" data-m="' + i + '">' + esc(m.label) + "</button>";
        }).join("") + '<span class="hd-spacer"></span>' + (opts.closeTop ? "" : '<button type="button" class="btn ghost small hd-no">' + esc(opts.cancel || "Cancel") + "</button>") + "</div>") + "</div>";
      document.body.appendChild(back);
      var filter = back.querySelector(".hd-filter"), rows = Array.prototype.slice.call(back.querySelectorAll(".hd-list .hd-item"));
      function shown() { return rows.filter(function (r) { return !r.hidden && r.offsetParent !== null; }); }   // HERESY 2956: a petal's row is not in the list's walk
      // HERESY 2956: the petals, each a list of its own beside its row, in the same overlay; open[L] the petal at level L (0: beside the list's row)
      var open = [];
      function petalRow(j) {
        var it = items[j], h = '<button type="button" role="option" class="hd-item' + (it.current ? " is-current" : "") + (it.muted ? " is-muted" : "") + (emCol ? " has-em" : "") + '" data-i="' + j + '"' +
          tipAttrs(it, opts) + (it.muted ? ' aria-disabled="true"' : "") + ">" + emCell(it) + '<span class="hd-item-label"' + (it.words ? "" : ' translate="no"') + ">" + esc(it.label) + "</span>" +
          (it.marks ? '<span class="hd-item-marks" aria-hidden="true">' + esc(it.marks) + "</span>" : "") + (it.note != null && it.note !== "" ? '<span class="hd-item-note">' + esc(it.note) + "</span>" : "") +
          (it.current ? '<span class="hd-item-tick" aria-hidden="true">\u2713</span>' : "") + "</button>";
        return hasPetal(j) ? '<div class="hd-row has-petal" data-pi="' + j + '">' + h + petalBtn(j) + "</div>" : h;
      }
      function closePetals(from) {
        while (open.length > from) {
          var p = open.pop();
          p.el.remove();
          if (p.row) { p.row.classList.remove("is-open"); var b = p.row.querySelector(".hd-petal-btn"); if (b) b.setAttribute("aria-expanded", "false"); }
        }
      }
      function openPetal(i, row, level, focus) {
        if (open[level] && open[level].i === i) { if (focus) { var f0 = open[level].el.querySelector(".hd-item"); if (f0) f0.focus(); } return; }
        closePetals(level);
        var el = document.createElement("div");
        el.className = "hd-petal";
        el.setAttribute("role", "listbox");
        el.dataset.level = String(level);
        el.innerHTML = kidsOf(i).map(petalRow).join("") + more(items[i]).map(function (m, k) {
          return '<button type="button" class="hd-item hd-petal-more" data-m="' + k + '">' + esc(m.label) + "</button>";
        }).join("");
        back.appendChild(el);
        var r = row.getBoundingClientRect(), host = level ? open[level - 1].el.getBoundingClientRect() : back.querySelector(".hd-box").getBoundingClientRect();
        var w = el.offsetWidth, h = el.offsetHeight, left = host.right + 4;   // beside its host, its top at its row
        if (left + w > window.innerWidth - 8) left = Math.max(8, host.left - w - 4);   // no room on the right: the petal opens to the left
        el.style.left = Math.round(left) + "px";
        el.style.top = Math.round(Math.max(8, Math.min(r.top - 5, window.innerHeight - 8 - h))) + "px";
        row.classList.add("is-open");
        var pb = row.querySelector(".hd-petal-btn"); if (pb) pb.setAttribute("aria-expanded", "true");
        open[level] = { i: i, el: el, row: row };
        Array.prototype.forEach.call(el.querySelectorAll(".hd-item[data-i]"), function (b) {
          b.addEventListener("click", function () { if (!items[+b.dataset.i].muted) done(items[+b.dataset.i].value); });
        });
        Array.prototype.forEach.call(el.querySelectorAll(".hd-petal-more"), function (b) { b.addEventListener("click", function () { done(more(items[i])[+b.dataset.m].value); }); });
        wirePetals(el, level + 1);
        if (focus) { var f = el.querySelector(".hd-item"); if (f) f.focus(); }
      }
      // a row with a petal opens it on the pointer's rest and on its ›; a row without one closes the petals beyond its own
      function wirePetals(box, level) {
        var t = 0;
        Array.prototype.forEach.call(box.querySelectorAll(":scope > .hd-row.has-petal, :scope > .hd-item, :scope > .hd-list > .hd-row.has-petal, :scope > .hd-list > .hd-item"), function (r) {
          r.addEventListener("mouseenter", function () {
            clearTimeout(t);
            if (r.classList.contains("has-petal")) t = setTimeout(function () { if (r.isConnected) openPetal(+r.dataset.pi, r, level, false); }, 140);
            else t = setTimeout(function () { closePetals(level); }, 140);
          });
        });
        Array.prototype.forEach.call(box.querySelectorAll(".hd-petal-btn"), function (b) {
          if (b.closest(".hd-petal, .hd-list") !== box && !(box.classList.contains("hd-box") && b.closest(".hd-list"))) return;
          b.addEventListener("click", function (e) { e.stopPropagation(); var r = b.closest(".hd-row"); if (open[level] && open[level].i === +b.dataset.p) closePetals(level); else openPetal(+b.dataset.p, r, level, true); });
        });
      }
      if (petals) wirePetals(back.querySelector(".hd-box"), 0);
      function levelOf(el) { var p = el && el.closest ? el.closest(".hd-petal") : null; return p ? +p.dataset.level + 1 : 0; }
      function done(v) {
        back.classList.add("is-leaving");
        setTimeout(function () { back.remove(); }, 120);
        if (before && before.focus) { try { before.focus({ preventScroll: true }); } catch (e) { /* gone */ } }
        resolve(v);
      }
      function key(e) {
        var a = document.activeElement, inPetal = !!(a && a.closest && a.closest(".hd-petal"));
        // HERESY 2956: in a petal ← closes it (Esc too), back to its row; → on a row with a petal opens it
        if (open.length && e.key === "ArrowLeft" && inPetal) {
          e.preventDefault(); e.stopPropagation();
          var L = inPetal ? levelOf(a) - 1 : open.length - 1, row = open[L] ? open[L].row : null;
          closePetals(L);
          if (row) { var rb = row.querySelector(".hd-item"); if (rb) rb.focus(); }
          return;
        }
        if (e.key === "ArrowRight" && a && a.closest && a.closest(".hd-row.has-petal") && a.classList.contains("hd-item")) {
          e.preventDefault(); var pr = a.closest(".hd-row"); openPetal(+pr.dataset.pi, pr, levelOf(a), true); return;
        }
        if (inPetal && (e.key === "ArrowDown" || e.key === "ArrowUp")) {
          e.preventDefault();
          var pl = Array.prototype.slice.call(a.closest(".hd-petal").querySelectorAll(".hd-item")), pi = pl.indexOf(a);
          var pn = pl[Math.max(0, Math.min(pl.length - 1, pi + (e.key === "ArrowDown" ? 1 : -1)))];
          if (pn) pn.focus();
          return;
        }
        if (e.key === "ArrowDown" || e.key === "ArrowUp") {
          e.preventDefault();
          var list = shown(), at = list.indexOf(document.activeElement);
          var next = list[Math.max(0, Math.min(list.length - 1, at + (e.key === "ArrowDown" ? 1 : -1)))] || list[0];
          if (next) next.focus();
        } else if (e.key === "Enter" && document.activeElement === filter) {
          e.preventDefault();
          var first = shown().filter(function (r) { return !items[+r.dataset.i].muted; })[0];   // HERESY 2956: a muted row is never taken
          if (first) done(items[+first.dataset.i].value);
        }
      }
      RuachEsc.on(back, function () {                 // HERESY 2956: a petal first, back to its row
        if (!open.length) return done(null);
        var a = document.activeElement, L = a && a.closest && a.closest(".hd-petal") ? levelOf(a) - 1 : open.length - 1, row = open[L] ? open[L].row : null;
        closePetals(L);
        if (row) { var rb = row.querySelector(".hd-item"); if (rb) rb.focus(); }
      }, { keys: key, beside: function () { done(null); } });
      rows.forEach(function (r) { r.addEventListener("click", function () { if (!items[+r.dataset.i].muted) done(items[+r.dataset.i].value); }); });   // HERESY 2956: a muted row says why in its tip
      Array.prototype.forEach.call(back.querySelectorAll(".hd-item-act"), function (b) { b.addEventListener("click", function () { done(items[+b.dataset.a].act.value); }); });   // HERESY 2872
      if (opts.wave && opts.wave.forItem) rows.forEach(function (r) {   // HERESY 1729: the row under the pointer (or in focus) marks its own
        var mark = function () { waveDraw(back, opts, opts.wave.forItem(items[+r.dataset.i].value)); };
        r.addEventListener("mouseenter", mark); r.addEventListener("focus", mark);
      });
      Array.prototype.forEach.call(back.querySelectorAll(".hd-more"), function (b) { b.addEventListener("click", function () { done(opts.more[+b.dataset.m].value); }); });
      back.querySelector(".hd-no").addEventListener("click", function () { done(null); });
      if (filter) filter.addEventListener("input", function () {
        var q = filter.value.trim().toLowerCase();
        rows.forEach(function (r) { r.hidden = !!q && r.dataset.q.indexOf(q) < 0; if (r.parentNode.classList.contains("hd-row")) r.parentNode.hidden = r.hidden; });   // HERESY 1853: its own name and note, not its parents'
        Array.prototype.forEach.call(back.querySelectorAll(".hd-head"), function (h) { h.hidden = !!q; });   // HERESY 2956: a caption steps aside while words find rows
        back.querySelector(".hd-list").classList.toggle("is-filtering", !!q);          // HERESY 1853: a section found says where it stands
        if (q) closePetals(0);                         // HERESY 2956: the words find the sections in the list itself
      });
      requestAnimationFrame(function () {
        back.classList.add("is-on");
        waveDraw(back, opts);
        var cur = back.querySelector(".hd-item.is-current");
        (filter || cur || rows[0] || back.querySelector(".hd-no")).focus();
        if (cur && cur.scrollIntoView) cur.scrollIntoView({ block: "nearest" });
      });
    });
  }
  // HERESY 1169 · 1241 (Viktor 08.10.2026: «Вижу визуал так же как в попап селектре воркспейса… Идея фильтра SUNO, с чекбоксами, логикой AND, OR, NOR»): several to tick, in groups, with how the ticked ones join; count(values, logic) says on the OK button how many it would show
  function showPick(text, groups, opts) {
    opts = opts || {};
    var parts = String(text || "").split(/\n\s*\n/), title = parts.shift(), body = parts.join("\n\n"), logic = opts.logic || "";
    return new Promise(function (resolve) {
      var back = document.createElement("div"), before = document.activeElement;
      back.className = "hd-back";
      back.innerHTML = '<div class="hd-box hd-choose hd-pick' + (opts.wide ? " is-wide" : "") + '" role="dialog" aria-modal="true" aria-label="' + esc(title) + '">' +   // HERESY 1619: wide
        '<div class="hd-title">' + esc(title) + "</div>" + (body ? '<div class="hd-body">' + esc(body) + "</div>" : "") +
        ((opts.logics || []).length ? '<div class="hd-logic" role="radiogroup" aria-label="' + esc(opts.logicLabel || "How the ticked ones join") + '">' + opts.logics.map(function (l) {
          return '<button type="button" role="radio" class="hd-logic-b" data-logic="' + esc(l.value) + '" aria-checked="false"' + (l.tip ? ' data-tip="' + esc(l.tip) + '"' : "") + ">" + esc(l.label) + "</button>";
        }).join("") + "</div>" : "") +
        waveHtml(opts) + '<div class="hd-list hd-pick-list">' + groups.map(function (g) {
          return '<div class="hd-group">' + esc(g.label) + "</div>" + g.items.map(function (it) {
            return '<label class="hd-item hd-check"><input type="checkbox" data-v="' + esc(it.value) + '"' + (it.checked ? " checked" : "") + ' /><span class="hd-item-ico" aria-hidden="true">' + (it.icon || "") +
              '</span><span class="hd-item-label"' + (it.raw ? ' translate="no"' : "") + ">" + esc(it.label) + "</span>" + (it.note != null && it.note !== "" ? '<span class="hd-item-note">' + esc(it.note) + "</span>" : "") + "</label>";   // HERESY 1732: raw, a name kept as it is
          }).join("");
        }).join("") + "</div>" +
        '<div class="hd-acts"><button type="button" class="btn ghost small hd-clear">' + esc(opts.clear || "Clear") + '</button><span class="hd-spacer"></span>' +
        '<button type="button" class="btn ghost small hd-no">' + esc(opts.cancel || "Cancel") + '</button><button type="button" class="btn small primary hd-yes"></button></div></div>';
      document.body.appendChild(back);
      var boxes = Array.prototype.slice.call(back.querySelectorAll(".hd-check input")), yes = back.querySelector(".hd-yes");
      function values() { return boxes.filter(function (b) { return b.checked; }).map(function (b) { return b.dataset.v; }); }
      function paint() {
        Array.prototype.forEach.call(back.querySelectorAll(".hd-logic-b"), function (b) { var on = b.dataset.logic === logic; b.classList.toggle("is-on", on); b.setAttribute("aria-checked", on ? "true" : "false"); });
        boxes.forEach(function (b) { b.closest(".hd-check").classList.toggle("is-on", b.checked); });
        var n = opts.count ? opts.count(values(), logic) : null;
        yes.textContent = (opts.ok || "Show") + (n === null || n === undefined ? "" : " " + n);
        if (opts.wave) waveDraw(back, opts, opts.wave.forValues ? opts.wave.forValues(values()) : null);   // HERESY 1729: the ticks marked
      }
      function done(v) {
        back.classList.add("is-leaving");
        setTimeout(function () { back.remove(); }, 120);
        if (before && before.focus) { try { before.focus({ preventScroll: true }); } catch (e) { /* gone */ } }
        resolve(v);
      }
      function key(e) {
        if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); e.stopPropagation(); done({ values: values(), logic: logic }); }
      }
      RuachEsc.on(back, function () { done(null); }, { keys: key, beside: function () { done(null); } });
      back.addEventListener("click", function (e) { var b = e.target.closest(".hd-logic-b"); if (b) { logic = b.dataset.logic; paint(); } });
      boxes.forEach(function (b) { b.addEventListener("change", paint); });
      back.querySelector(".hd-clear").addEventListener("click", function () { boxes.forEach(function (b) { b.checked = false; }); paint(); });
      back.querySelector(".hd-no").addEventListener("click", function () { done(null); });
      yes.addEventListener("click", function () { done({ values: values(), logic: logic }); });
      requestAnimationFrame(function () { back.classList.add("is-on"); paint(); (boxes[0] || yes).focus(); });
    });
  }
  function queued(kind, text, value, opts) {
    var p = chain.then(function () { return kind === "choose" ? showChoose(text, value, opts) : kind === "pick" ? showPick(text, value, opts) : show(kind, text, value, opts); });
    chain = p.then(function () {}, function () {});
    return p;
  }

  // HERESY 3020 (Viktor 26.11.2026: «И вот ситуация с занятыми картами — здесь нужен сторож в таких случаях, а не вечное ожидание и не тихий фейл.
  // Дополнительный диалог с возможным решением и выбором железа для данной задачи, или отмене»): the lab's offer when the cards are busy (a refused
  // job's busy, or GET /lab/cards/ask): who holds them, and what this job can do instead, one click, as choose() draws a list.
  // HeresyDialog.cardsBusy(busy, {what}) -> Promise<"cpu"|"arc"|"wait"|null>; null: Cancel
  function tr(s) { return window.RuachI18n ? window.RuachI18n.t(s) : s; }
  var BUSY_WHAT = { stems: "The stems (BS-Roformer, htdemucs)", midiexport: "The stems for the MIDI export", upscale: "The upscale (UniverSR)",
    decode256: "The 256 chain (U1 + D256)", "video-upscale": "SeedVR2", "video-shoot": "MiniMax H3", train: "The training", plugin: "This step", reader: "Narrator", chain: "The way's card step" };   // HERESY 3020 (the review)
  // HERESY 3020 (the review: «здесь около 52 min»): the time in the language's own units, as the catalogs write them ({#0} h {#1} min, {#0} min, {#0} s)
  function spanOf(s) {
    s = Math.max(1, Math.round(+s || 0));
    if (s >= 3600) return tr(Math.floor(s / 3600) + " h " + Math.round(s % 3600 / 60) + " min");
    return tr(s >= 60 ? Math.round(s / 60) + " min" : s + " s");
  }
  function heldBy(h) {
    var who = h.kind === "training" ? (h.who ? tr("the training \u201c{0}\u201d").replace("{0}", h.who) : tr("a training"))
      : h.kind === "engine" ? tr("the Studio's engine")
      : h.kind === "job" ? (h.who ? tr("the lab's job \u201c{0}\u201d").replace("{0}", h.who) : tr("a job of the lab"))
      : tr("the process {0}").replace("{0}", h.who || "?");
    return "\u00b7 " + who + " \u2014 " + (h.gpus || []).map(function (g) { return "GPU" + g; }).join(", ") + " (" + tr(((+h.mb || 0) / 1024).toFixed(1) + " GB") + ")";   // HERESY 3020 (the review): ГБ, ГБ, GB…
  }
  function cardsBusy(busy, opts) {
    busy = busy || {}; opts = opts || {};
    var held = (busy.holders || []).map(heldBy);
    // HERESY 3533: a card too small (busy.small: what the largest here can give, MB, and whether a limit holds it) and one whose memory ran out in the job
    // (busy.ranout) are not busy cards: no wait ends either, so none is offered, and the words say which it is
    var small = busy.small, gb = function (mb) { return (Math.round((+mb || 0) / 102.4) / 10).toString(); };
    var text = tr(small ? "The card is too small" : busy.ranout ? "The card ran out of memory" : "The cards are busy") + "\n\n" +
      tr(small ? "{0} needs {1} GB of a card, and the largest here can give {2} GB." : busy.ranout ? "{0} was given {1} GB of the card, and this time it was not enough."
        : "{0} needs {1} GB of a card, and none has it now.").replace("{0}", tr(opts.what || BUSY_WHAT[busy.kind] || "This job"))
      .replace("{1}", gb(busy.need)).replace("{2}", small ? gb(small.card) : "") + (small && small.limited ? "\n" + tr("A limit set in Engine \u2192 GPUs holds it there.") : "") + (held.length ? "\n" + tr("They are held by:") + "\n" + held.join("\n") : "");
    if (opts.more) text += "\n\n" + opts.more;           // HERESY 3074: what the choice goes for (a batch: the take refused and those after it)
    var items = (busy.choices || []).map(function (c) {
      var q = c.quant ? c.quant + " \u00b7 " : "";        // HERESY 3073: the Reader's tier there, by its quant
      if (c.way === "cpu") {
        var note = c.seconds && c.slower ? tr("about {0} here, {1}\u00d7 slower than a card (this machine's {2} past runs)").replace("{0}", spanOf(c.seconds)).replace("{1}", c.slower).replace("{2}", c.runs)
          : c.seconds ? tr("about {0} here (this machine's {1} past readings on the processor)").replace("{0}", spanOf(c.seconds)).replace("{1}", c.runs)   // HERESY 3073: no card measured
          : tr("slower than a card; how much is not measured here yet");
        return { value: "cpu", label: tr("On the processor"), note: q + note + (c.behind ? " \u00b7 " + tr("behind the training, slower still") : ""), words: true };
      }
      // HERESY 3073: the Reader's Arc tier, as it goes there (the Studio's song on it ends first, the Studio's models leave the card, one process there);
      // the review: a song started meanwhile gets the card back at once (lab/reader.py yield_arc), and the reading goes on after it from the piece it had not finished (HERESY 3101), said here
      if (c.way === "arc") {
        var an = c.seconds ? tr("about {0} here (this machine's {1} past readings on the Arc)").replace("{0}", spanOf(c.seconds)).replace("{1}", c.runs)
          : c.note || tr("how long it takes on the Arc is not measured here yet");
        return { value: "arc", label: tr("On the Arc"), note: q + an + (c.studio ? " \u00b7 " + tr("the Studio's own card: the song it is making ends first, then its models leave the card for this; a song started meanwhile takes the card back, and the reading goes on after it from the piece it had not finished") : ""), words: true };
      }
      if (c.way === "wait") return { value: "wait", label: tr("Wait for a card"), note: tr("said in the bar with a Stop; it starts by itself when a card frees"), words: true };
      return null;
    }).filter(Boolean);
    if (!items.length) text += "\n\n" + tr(small ? "It runs on a card alone, so it cannot run on this computer." : "It can run only on a card: try again when the cards are free.");   // HERESY 3020 (the review): the Trainer's start
    return queued("choose", text, items, { cancel: tr(opts.cancel || (small && !items.length ? "Close" : "Cancel")) });
  }
  // HERESY 3020 (the review, 26.11.2026: the Artist, the Reader and a step that waits for a card said «waits for a card» and offered no choice): a lab
  // job that waits in the queue for a card the user did not choose to wait for (the bar's activity carries its offer: who holds the cards, a wait) is
  // asked once in this browser: Wait for a card leaves it waiting, Cancel takes it off the queue. A job waiting only behind the lab's own jobs is not
  // asked: it waits its turn, as it always did.
  var ASKED = {};
  try { ASKED = JSON.parse(localStorage.getItem("yue2.cardsAsked") || "{}") || {}; } catch (e) { ASKED = {}; }
  function cardsWatch(running) {
    (running || []).forEach(function (r) {
      var mark = r.key + "@" + (r.since || 0), held = (r.busy && r.busy.holders) || [];
      if (r.status !== "queued" || !r.busy || ASKED[mark] || !held.some(function (h) { return h.kind !== "job"; })) return;
      ASKED[mark] = Date.now();
      var keys = Object.keys(ASKED).sort(function (a, b) { return ASKED[b] - ASKED[a]; });
      keys.slice(40).forEach(function (k) { delete ASKED[k]; });
      try { localStorage.setItem("yue2.cardsAsked", JSON.stringify(ASKED)); } catch (e) { /* asked again after a reload, no more */ }
      var what = tr(BUSY_WHAT[r.busy.kind] || r.what || "This job");
      cardsBusy(r.busy, { what: what.charAt(0).toUpperCase() + what.slice(1) }).then(function (choice) {
        if ((choice === "cpu" || choice === "arc") && r.busy.move) return moveTo(r, choice);   // HERESY 3073: the Reader's other tier: the run moved there
        if (choice) return;                              // it waits already, said in the bar with its Stop
        fetch("/lab/jobs/cancel", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ key: r.key }) })
          .then(function (x) { return x.json().then(function (b) { if (!x.ok) throw new Error(b.error || x.status); }); })
          .catch(function (e) { if (window.HeresyToast) window.HeresyToast(String(e.message || e), true); });
      });
    });
  }
  // HERESY 3073: a waiting job the lab can move (the Reader's run: busy.move, POST /lab/reader/place {key, way}) moved to the tier chosen
  function moveTo(r, way) {
    return fetch("/lab" + r.busy.move, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ key: r.key, way: way }) })
      .then(function (x) { return x.json().then(function (b) { if (!x.ok) throw new Error(b.error || x.status); return b; }); })
      .then(function () { if (window.HeresyToast) window.HeresyToast(tr(way === "cpu" ? "The reading goes to the processor" : "The reading goes to the Arc")); })
      .catch(function (e) { if (window.HeresyToast) window.HeresyToast(String(e.message || e), true); });
  }
  if (window.addEventListener) window.addEventListener("heresy-activity", function (e) { cardsWatch(e.detail && e.detail.running); });   // (lab/test_names_2462 reads this file in node, with no window of its own)

  window.HeresyDialog = {
    cardsBusy: cardsBusy,                                 // HERESY 3020
    cardsWatch: cardsWatch,                               // HERESY 3020 (the review): for the checks
    confirm: function (text, opts) { return queued("confirm", text, null, opts); },
    prompt: function (text, value, opts) { return queued("prompt", text, value, opts); },
    alert: function (text, opts) { return queued("alert", text, null, opts); },
    choose: function (text, items, opts) { return queued("choose", text, items || [], opts); },
    pick: function (text, groups, opts) { return queued("pick", text, groups || [], opts); },   // HERESY 1169 · 1241   // HERESY 1167
    waveDraw: waveDraw                                    // HERESY 1729: for the checks
  };
  window.HeresyNames = { FORBIDDEN: NAME_FORBIDDEN, refusal: nameRefusal, cleaned: nameCleaned, ask: nameAsk, said: NAME_SAID };   // HERESY 2462
})();
