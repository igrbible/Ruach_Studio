// HERESY 2241 (Viktor 07.11.2026: «До ума доводи нашу TTS комнату. Дизайн в соответствие с идеологией всей Студии»): the Reader, the room of the
// spoken word. A long text read in one steady voice (narration, by sentence or verse) or a dialog written «Name: words» with a voice for each speaker;
// inline tags read by default in a dialog and taken out of a narration (his marks on the ten-voice probe); a tag palette from the engine's own list;
// voices by timbre group (each read by its centre voice), made-up voices and one's own (the upload under a red warning: cloning a voice without its
// owner's consent is a crime and the user's own responsibility). The run waits for a card through the lab's roles (Engine → GPUs), its progress in
// the strip above the player, its take in the Library with the text and the settings in its note, never for training. The room brings its own tab,
// view, log view and style (window.RuachRooms tells app.js), so a page without this file is whole; public with the room since 2.0.7 (HERESY 2374).
// HERESY 2263 (Viktor 09.11.2026: «переводи Драму Чтеца на audio.cpp»): an engine with tiers gets the Quant select (Auto speed first by default,
// Auto quality first, or a named quant) and a line under it saying which quant reads where now and how long this text would take (GET
// /reader/tier, asked again as the text, the card or the quant changes); each run's card names its quant, its measured speed and the engine's
// credit («Built with Fish Audio»; HERESY 2275: only where a result is, the run's result line and the take's editor, and the take's note, never the form).
// HERESY 2270: the LCV glyph map: «Read LCV letters by the glyph map» beside the stresses (sent with the run and with Check), and its editor
// under the dictionary: the author's table read only (lcvr2tts.map.tsv, his by hand), a copy of one's own saved in user/reader/glyphs.map.tsv
// and said so, Back to the author's table to let the copy go; a broken rule refused by its line.
// HERESY 2376 (Viktor 11.11.2026: «Я ещё должен мой кастомный LCV словарь замен поправить. Дай мне его для редактирования прямо в Студии»): the
// glyph map's editor is a table (kind, what, with, note; a comment row as it is), searched, a rule added or taken out, checked by the lab line by
// line as it is typed, a line tried by the map as it stands; Save writes the table it read (his where his is applied, a user's copy elsewhere),
// the old one kept by the lab with its time, Undo puts the newest kept back; «As text» keeps the plain editor. The transcript's cleanup asks
// how: every word (texts, Scripture) or as in proofreading (streams: filler words and repeats out). 2374: an engine not set up here (its model,
// audio.cpp's server, its licence files) says what is missing and fetches it through the Engine's tier; the Pro tag only beside a private engine.
// HERESY 2269: From a recording: a lecture or a stream uploaded as it is, heard by Whisper in the lab, cleaned up by the Writer's model
// (HeresyWriterAsk, the hosts of Engine → Writer) into a script with speakers and the engine's own tags, kept beside the transcript, and put
// into the text (a dialog when two names or more speak) for the user to read over before the Reader reads it.
// HERESY 2266: Hear each piece (Whisper on the processor, a piece far off read again) in the settings, on by default; each run's card says what
// the ear found and the take's loudness; the take's editor marks a piece Whisper heard off its words, its words as heard in the tip.
// HERESY 2255–2257 (Viktor 08.11.2026: «гони Драму в комнату»; «правка ударения прямо из дубля, чтобы не регенерить снова полный»): the open engine's
// licence and first-run word under the engine; the language and the stress pass (Check shows what an engine would read, the homographs left to
// pick in place); the user's stress dictionary of a language, edited here and over Zaliznyak; an engine's style where it has one; a finished take
// fixed piece by piece (a word's stressed vowel picked, the piece read again, its versions and the history with Undo), the take joined anew.
(function () {
  "use strict";
  var E = (window.RuachReaderWords || { en: function (id) { return id; } }).en;
  var LANG_CODES = ["ru", "uk", "be", "el", "he", "en", "es", "it", "fr", "pt", "de", "ja", "zh"];
  var st = { engines: [], voices: [], groups: [], sets: {}, design: null, cards: null, runs: [], timer: 0, absent: false, loaded: false, sending: false, watch: {}, audio: null,
    dict: null, fix: null, fixSel: -1, fixTimer: 0, fixPlay: null,
    mode: recall("yue2.readerMode") === "dialog" ? "dialog" : "narration", cast: json(recall("yue2.readerCast"), {}) };

  function $(id) { return document.getElementById(id); }
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function recall(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function keep(k, v) { try { if (v == null || v === "") localStorage.removeItem(k); else localStorage.setItem(k, v); } catch (e) { /* a private window */ } }
  function json(s, d) { try { var v = JSON.parse(s); return v && typeof v === "object" ? v : d; } catch (e) { return d; } }
  function tr(s) { return window.RuachI18n ? window.RuachI18n.t(s) : s; }
  function toast(t, kind) { if (window.HeresyToast) window.HeresyToast(tr(t), kind || ""); }
  function fill(id, parts) { var s = E(id); Object.keys(parts).forEach(function (k) { s = s.split("{" + k + "}").join(String(parts[k])); }); return s; }
  // HERESY 2566: a key's words in the page's language with its parts put in after, as they are (a word heard, a tag: never looked up in a catalog)
  // HERESY 2862 (Viktor 19.11.2026: «И в Чтеце такой же версионный контроль и номер версии отдельным полем»): the version beside the title, as the
  // Musician's Composer (1614): what goes out is «Name vN.N»; a reading sent with a title is kept in the Writer under it (lab writer.py reader_keep)
  var VER_TAIL = /^(.*\S)\s+v(\d+(?:\.\d+)*)$/i;
  function cleanVer(v) { return String(v || "").replace(/[^0-9.]/g, "").replace(/\.{2,}/g, ".").replace(/^\.+/, ""); }
  function fullTitle() { var t = $("rdTitle").value.trim(), v = $("rdTitleVer") ? cleanVer($("rdTitleVer").value).replace(/\.+$/, "") : ""; return t && v ? t + " v" + v : t; }
  function setTitle(full) { var t = String(full || ""), m = VER_TAIL.exec(t.trim()); $("rdTitle").value = m ? m[1] : t; if ($("rdTitleVer")) $("rdTitleVer").value = m ? m[2] : ""; keepTitle(); }
  function keepTitle() { keep("yue2.readerTitle", fullTitle()); }   // HERESY 3571: the title and its version stay over an F5, as the text does
  function tw(id, parts) { var s = tr(E(id)); Object.keys(parts).forEach(function (k) { s = s.split("{" + k + "}").join(String(parts[k])); }); return s; }
  function api(path, body) {
    var opt = body === undefined ? {} : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) };
    return fetch("/lab" + path, opt).then(function (r) {
      return r.json().catch(function () { return {}; }).then(function (b) {
        if (!r.ok && r.status !== 202) { var e = new Error(b.error || ("HTTP " + r.status)); e.status = r.status; throw e; }
        return b;
      });
    });
  }
  function live(r) { return r && (r.status === "queued" || r.status === "running"); }
  // HERESY 2434 (Viktor 12.11.2026: «Виспер нужно опцией в Чтеце… или постпроцессингом того же трека»): a finished take heard by Whisper on the
  // processor, its audio untouched; the letters off and the words flagged go into the take's note and beside it (lab/reader.py check)
  var checking = {};
  function checkSaid(c) {
    if (!c || c.cer == null) return fill("reader.wcheck.failed", { 0: (c && c.error) || "" });
    var pct = (100 * c.cer).toFixed(1);
    return c.flagged_n ? fill("reader.wcheck.flagged", { 0: pct, "#1": c.flagged_n }) : fill("reader.wcheck.clean", { 0: pct });
  }
  function checkHtml(c) {
    return '<span class="' + (c.cer == null || c.flagged_n ? "rd-cer" : "") + '"' + (c.error ? ' data-tip="' + esc(c.error) + '"' : "") + ">" + esc(checkSaid(c)) + "</span>";
  }
  function checkTake(take) {
    if (checking[take]) return Promise.resolve(null);
    checking[take] = true;
    if ($("rdRuns")) poll(true);
    toast(E("reader.wcheck.running"));
    var look = function () {
      return api("/reader/check?take=" + encodeURIComponent(take)).then(function (d) {
        // a check just done may answer from its job a moment before its file (no result in it yet): asked again
        if (d.status === "running" || d.status === "queued" || (d.status === "done" && d.checked == null)) return new Promise(function (ok) { setTimeout(ok, 2500); }).then(look);
        return d;
      });
    };
    return api("/reader/check", { take: take, ui: (window.RuachI18n && window.RuachI18n.lang ? window.RuachI18n.lang() : "en") }).then(look).then(function (d) {
      delete checking[take];
      toast(checkSaid(d), d.cer == null ? "bad" : d.flagged_n ? "warn" : "");
      if ($("rdRuns")) poll(true);
      if (window.HeresyCollection && window.HeresyCollection.reload) window.HeresyCollection.reload();
      return d;
    }, function (e) {
      delete checking[take];
      toast(fill("reader.wcheck.failed", { 0: e.message }), "bad");
      if ($("rdRuns")) poll(true);
      return null;
    });
  }
  window.RuachReaderCheck = checkTake;
  function engine() { var id = $("rdEngine") ? $("rdEngine").value : ""; return st.engines.filter(function (e) { return e.id === id; })[0] || st.engines[0] || null; }

  // ---------------------------------------------------------------- the room's style, its own (nothing of it in a page without this file)
  var STYLE = [
    ".reader-col { display: flex; flex-direction: column; gap: 12px; padding: 18px 22px 24px; overflow: auto; min-width: 0; grid-column: 1 / span 2; }",
    "#view-read [hidden] { display: none !important; }",
    "#tabRead .rd-tab-ico { display: none; width: 17px; height: 17px; }",
    // under 1500 px the tab is its microphone alone, and the bold word app.js reserves beside it (::after, data-text) goes too: the bar stays one row
    "@media (max-width: 1500px) { #tabRead { padding-left: 8px; padding-right: 8px; } #tabRead::after { content: none; } #tabRead .rd-tab-word { display: none; } #tabRead .rd-tab-ico { display: block; } }",
    // under 760 px (a phone's three rooms) the room is a row of ☰ More; HERESY 3210: from 761 px up the microphone stays in the bar's row of rooms (app.css slides
    // the row where a language's names are wider than the bar), so the Narrator's room is always lit in the bar when it is open
    "#rdMoreRoom { display: none !important; }",
    "#rdMoreRoom svg { width: 15px; height: 15px; flex: none; }",
    "@media (max-width: 760px) { #tabRead { display: none !important; } #rdMoreRoom { display: flex !important; } }",
    // HERESY 2881 (Viktor 15.11.2026: «левая — редактор текста на всю высоту; средняя, узкая (или продолжение редактора) — подсказки, что сейчас под
    // ним; правая — настройки синтеза. Лепестки ширины между колонками»): once the form is 1040 px wide (its own width: a container query), three
    // columns: the text on the whole height; a narrow one of what stood under it (the mode and the cut, From a recording, the text's tools, the
    // tags and their palette); the voice and the engine. Two grips between them, dragged (the third column takes what is left), moved by the
    // arrow keys, put back by a double-click, kept per browser. Narrower, the cards one under another as before. The runs («Read so far», 2882)
    // are the Studio's right column now, so the form has the room's whole width
    ".rd-cols { display: block; }",
    ".rd-form { container: rdform / inline-size; }",
    ".rd-form-body { display: flex; flex-direction: column; gap: 12px; min-width: 0; }", ".rd-form-side, .rd-form-aid { display: contents; }",
    ".rd-grip { display: none; align-self: stretch; justify-content: center; cursor: col-resize; touch-action: none; outline: none; min-height: 120px; }",
    ".rd-grip::before { content: \"\"; width: 2px; height: 100%; border-radius: 1px; background: transparent; transition: background .12s; }",
    ".rd-grip:hover::before, .rd-grip.is-drag::before, .rd-grip:focus-visible::before { background: var(--line-strong-a); }",
    "body.rd-resizing, body.rd-resizing * { cursor: col-resize !important; user-select: none !important; }",
    "@container rdform (min-width: 1040px) { .rd-form-body { display: grid; grid-template-columns: minmax(300px, var(--rd-c1, 1.5fr)) 14px minmax(220px, var(--rd-c2, .6fr)) 14px minmax(320px, 1fr); gap: 12px 0; align-items: start; }" +
      " .rd-form-side, .rd-form-aid { display: flex; flex-direction: column; gap: 12px; min-width: 0; } .rd-grip { display: flex; } .rd-own, .rd-design { grid-column: 1 / -1; } }",
    // HERESY 2560 (the UIX audit of 13.11.2026, items 49 and 52): the room in the window, as the Musician's: the go bar under the form, never over a
    // card; the room itself never scrolls. 2881: in three columns each scrolls on its own and the text's page takes the whole height, never under six
    // lines; one under another, the form's cards scroll together. A window under 1181 px wide or 700 px high scrolls as before
    "@media (min-width: 1181px) and (min-height: 700px) { .reader-col { overflow: hidden; } .rd-cols { flex: 1 1 auto; min-height: 0; display: flex; flex-direction: column; } .rd-cols > .rd-form { flex: 1 1 auto; min-height: 0; }" +
      " .rd-form-body { flex: 1 1 auto; min-height: 0; overflow: auto; padding-inline-end: 4px; } .rd-go { position: static; flex: none; }" +
      " @container rdform (min-width: 1040px) { .rd-form-body { grid-template-rows: 100%; overflow: hidden; padding-inline-end: 0; } .rd-form-body > .rd-lect, .rd-form-aid, .rd-form-side { align-self: stretch; min-height: 0; overflow: auto; }" +
      " .rd-form-aid, .rd-form-side { padding-inline-end: 4px; } .rd-lect > .rd-page, .rd-lect > .rd-page > .lyr-wrap { flex: 1 1 auto; display: flex; flex-direction: column; min-height: 0; }" +
      " .rd-lect .rd-page .rd-text { flex: 1 1 auto; min-height: calc(var(--rd-lh) * 6 + 24px); resize: none; } } }",
    ".rd-card { gap: 12px; }",
    ".rd-card-head { display: flex; align-items: baseline; gap: 10px; padding: 0 2px 9px; border-bottom: 1px solid var(--line-a); }",
    ".rd-card-head > .label { margin: 0; flex: 1 1 auto; }",
    ".rd-count, .rd-dur { font-size: 11px; color: var(--dim); white-space: nowrap; }",
    ".rd-dur:empty { display: none; }",
    ".rd-sr { position: absolute !important; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }",
    // the lectern: a reader's page, ruled, its margin in the accent; the words in the room's face at a reading size (his letters with their
    // acutes and his Ѓ Ђ Љ need the face the rooms use, so the heresy is the page, not the font)
    ".rd-page { position: relative; margin: 0; }",
    // HERESY 2883: the lyrics editor's hands: the box in their wrap, its numbers in its margin (as the Musician's, 40 px past the page's own), the counts under it
    ".rd-page > .lyr-wrap { display: block; } #rdText.lyr-numbered { padding-left: 46px; } .rd-meter { margin: 4px 2px 0; }",
    // HERESY 2947: a paragraph's voice: a chip in the page's margin by its first line, a thin band in its voice's colour along it; the margin wider for them
    "#rdText.rd-pv-on { padding-inline-start: 54px; } #rdText.rd-pv-on.lyr-numbered { padding-left: 74px; } [dir=rtl] #rdText.rd-pv-on.lyr-numbered { padding-left: 46px; padding-right: 54px; }",
    ".rd-pv { position: absolute; width: 30px; overflow: hidden; pointer-events: none; z-index: 2; }",
    ".rd-pv-band { position: absolute; left: 25px; width: 3px; border-radius: 2px; opacity: .8; } .rd-pv.is-rtl .rd-pv-band { left: 2px; }",
    ".rd-pv-chip { position: absolute; left: 3px; width: 20px; height: 20px; margin-top: 3.5px; padding: 0; display: grid; place-items: center; pointer-events: auto; cursor: pointer;" +
      " border-radius: 50%; border: 1px dashed var(--line-strong-a); background: color-mix(in srgb, var(--ground) 82%, var(--panel)); color: var(--dim); font: 11px/1 var(--mono, monospace); opacity: .55; }",
    ".rd-pv.is-rtl .rd-pv-chip { left: 7px; } .rd-pv-chip:hover, .rd-pv-chip:focus-visible { opacity: 1; border-color: var(--amber); color: var(--amber); }",
    ".rd-pv-chip.is-own { border: 2px solid var(--pvc, var(--amber)); background: color-mix(in srgb, var(--pvc, var(--amber)) 35%, transparent); opacity: 1; }",
    ".rd-page .rd-text { --rd-lh: 27px; min-height: calc(var(--rd-lh) * 14 + 24px); font-size: 15.5px; line-height: var(--rd-lh); padding: 12px 18px 12px 26px; resize: vertical;" +
      " background-color: color-mix(in srgb, var(--ground) 82%, var(--panel)); background-image: repeating-linear-gradient(to bottom, transparent 0, transparent calc(var(--rd-lh) - 1px)," +
      " color-mix(in srgb, var(--line-a) 70%, transparent) calc(var(--rd-lh) - 1px), color-mix(in srgb, var(--line-a) 70%, transparent) var(--rd-lh));" +
      " background-position: 0 12px; background-attachment: local; border-inline-start: 3px solid color-mix(in srgb, var(--amber) 70%, transparent); }",
    ".rd-page .rd-text:focus { border-inline-start-color: var(--amber); }",
    "[dir=rtl] .rd-page .rd-text { padding: 12px 26px 12px 18px; }",
    "@media (min-width: 1600px) { .rd-page .rd-text { min-height: calc(var(--rd-lh) * 18 + 24px); } }",
    "@media (min-width: 2300px) { .rd-page .rd-text { min-height: calc(var(--rd-lh) * 26 + 24px); } }",
    ".rd-tools { padding-top: 2px; }",
    // a card's head names it, so its first field's own caption goes (the engine's keeps its room, so «Reads on» stays level beside it)
    ".rd-vox > #rdVoiceBox > .label { display: none; }",
    ".rd-mach > .rd-row:nth-child(2) > .field:first-child > .label { visibility: hidden; }",
    // the engine's licence and first-run words: three lines, the rest a click away (it was a wall of grey under the engine)
    ".rd-eng-note { display: -webkit-box; -webkit-box-orient: vertical; -webkit-line-clamp: 3; line-clamp: 3; overflow: hidden; cursor: pointer; }",
    ".rd-eng-note.is-open { display: block; }",
    // the quants in two columns, not six rows
    // HERESY 2562 (the UIX audit, item 47): the quant a picker, as the voice and the card (its six long names were cut in two columns); its grade's colour on its face
    "#rdTierBox > .field { flex: 1 1 100%; }",
    // the go bar: the title and Read, as the Musician's Generate
    // HERESY 2613 (Viktor 13.11.2026: «стики блок с НАЗВАНИЕ СЕМПЛА и с кнопкой генерации раздут по высоте. Выстрой всё в одну строку»)
    ".rd-go { position: sticky; bottom: 0; z-index: 3; display: flex; align-items: center; gap: 12px; flex-wrap: wrap; padding: 6px 12px; border-radius: var(--r-lg);" +
      " background: color-mix(in srgb, var(--panel) 70%, var(--ground)); border: 1px solid var(--line-soft); box-shadow: 0 -10px 24px -18px var(--shadow-lg); }",
    "#view-read .rd-go > .field { flex: 0 1 560px; margin: 0; display: flex; flex-direction: row; align-items: center; gap: 10px; min-width: 0; }",
    "#view-read .rd-go > .field > .label { margin: 0; white-space: nowrap; text-align: left; } #view-read .rd-go > .field > input { flex: 1 1 auto; min-width: 120px; height: var(--ctl-h, 36px); }",
    // HERESY 2862: the version beside the title, as narrow as its number
    "#view-read .rd-go > .field.rd-ver { flex: 0 0 auto; } #view-read .rd-go > .field.rd-ver > input { flex: none; width: 6.5em; min-width: 5em; font-family: var(--mono, monospace); }",
    "#view-read .rd-ver-btn { height: var(--ctl-h, 36px); min-width: 34px; display: inline-grid; place-items: center; } #view-read .rd-ver-btn svg { width: 17px; height: 17px; }",
    ".rd-go-btn { display: inline-flex; align-items: center; gap: 8px; min-width: 10em; justify-content: center; margin-left: auto; height: var(--ctl-h, 36px); }",
    ".rd-go-btn svg { width: 17px; height: 17px; }",
    // the breath under the room's name: still while nothing reads, breathing while a run reads
    ".rd-head { position: relative; }",
    ".rd-breath { flex: 1 1 0; min-width: 120px; max-width: 900px; height: 30px; align-self: center; margin-inline-start: 14px; opacity: .7; }",
    // HERESY 2560 (the UIX audit, item 44): the room's words in the (i) by its name, the head one row as the Librarian's
    ".rd-head { align-items: center; }", ".rd-head > h2 .info { vertical-align: 1px; }",
    ".rd-breath svg { width: 100%; height: 100%; display: block; overflow: visible; }",
    ".rd-breath-env { fill: color-mix(in srgb, var(--amber) 26%, transparent); stroke: color-mix(in srgb, var(--amber) 85%, transparent); stroke-width: .6; vector-effect: non-scaling-stroke; transform-origin: 50% 50%; transform: scaleY(.38); transition: transform .8s ease; }",
    ".rd-breath-axis { stroke: color-mix(in srgb, var(--amber) 40%, transparent); stroke-width: 1; vector-effect: non-scaling-stroke; }",
    ".rd-breath.is-live { opacity: .95; }",
    ".rd-breath.is-live .rd-breath-env { animation: rdBreathe 3.6s ease-in-out infinite; }",
    "@keyframes rdBreathe { 0%, 100% { transform: scaleY(.45); } 45% { transform: scaleY(1); } 60% { transform: scaleY(.92); } }",
    "@media (max-width: 1300px) { .rd-breath { display: none; } }",
    // the runs' head: how many read and failed, and whether the failed ones are shown
    // HERESY 2882 (Viktor 15.11.2026: «"Прочитано" — в сворачиваемую правую колонку вместо "Семплов" Музыканта, с реакциями, как на мини-карточках
    // Музыканта»): in the Narrator the Studio's right column is the runs, where the Musician has its takes: folded and unfolded as that column is (the
    // room's own fold, open at first), its grip and its peek the same, the folded strip saying «Read so far» and how many; each finished card
    // with the take's marks as the Musician's mini cards have them (like, on fire, a gem, the reaction, dislike, the star, the shield, the note)
    "#library > .rd-side { display: none; } .rd-side [hidden] { display: none !important; }",
    "body[data-tab=read] #library > :not(.lib-unfold):not(.rd-side) { display: none !important; }",
    "body[data-tab=read] #library > .rd-side { display: flex; flex: 1 1 auto; min-height: 0; overflow: auto; padding: 8px 12px 14px; }",
    ".rd-unfold-name, .rd-unfold-count { display: none; }",
    "body[data-tab=read] .lib-unfold > .lib-unfold-name:not(.rd-unfold-name), body[data-tab=read] .lib-unfold > #libUnfoldCount { display: none; }",
    "body[data-tab=read] .lib-unfold > .rd-unfold-name, body[data-tab=read] .lib-unfold > .rd-unfold-count { display: block; }",
    ".rd-side-head { display: flex; align-items: center; gap: 8px; flex-wrap: nowrap; position: sticky; top: -8px; z-index: 2; background: var(--panel); padding: 2px 0 8px; }",
    ".rd-side-head > #rdRunsN { flex: 0 1 auto; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }",
    ".rd-run .take-extra { margin-top: 0; } .rd-run .take-extra .coll-badges { display: none; } .rd-run .take-rate { margin-inline-start: auto; }",
    ".rd-side-head .rd-h3 { flex: 1 0 auto; }",
    ".rd-failed { font-size: 12px; margin: 0; }",
    ".rd-run { border-inline-start: 3px solid color-mix(in srgb, var(--patina) 55%, transparent); }",
    ".rd-run[data-status=failed], .rd-run[data-status=stopped] { border-inline-start-color: var(--bad-line); }",
    ".rd-run.is-shut[data-status=failed], .rd-run.is-shut[data-status=stopped] { opacity: .72; }",
    ".rd-run[data-status=running], .rd-run[data-status=queued] { border-inline-start-color: var(--patina); }",
    ".rd-form, .rd-side { display: flex; flex-direction: column; gap: 12px; min-width: 0; }",
    ".rd-row { display: flex; gap: 12px; flex-wrap: wrap; align-items: flex-start; }",
    ".rd-row > .field { flex: 1 1 220px; min-width: 0; }",
    ".rd-text { min-height: 220px; font-size: 14px; }",
    ".rd-voice { display: flex; gap: 8px; align-items: flex-start; }",
    ".rd-voice > .hc-box, .rd-voice > select { flex: 1 1 auto; min-width: 0; }",
    ".rd-cast { display: flex; flex-direction: column; gap: 8px; }",
    // HERESY 3253: the voice's moods, a chip each: its name marks the paragraph at the cursor, beside it the sample's listen, add or replace, put aside
    ".rd-mood-row { display: flex; flex-wrap: wrap; gap: 6px 10px; align-items: center; }",
    ".rd-mood { display: inline-flex; align-items: center; gap: 2px; padding: 2px 4px 2px 2px; border: 1px dashed var(--line-soft); border-radius: 999px; }",
    ".rd-mood.has { border-style: solid; border-color: color-mix(in srgb, var(--amber) 55%, var(--line-soft)); }",
    ".rd-mood .rd-mood-tag { border-radius: 999px; padding: 0 10px; } .rd-mood:not(.has) .rd-mood-tag { color: var(--muted); }",
    ".rd-mood .rd-ib { min-width: 28px; height: 28px; }",
    ".rd-own.is-mood .rd-own-id { display: none; }",
    ".rd-own-run { flex: 0 1 220px; min-width: 0; }",
    ".rd-own-runbox:not([hidden]) { display: contents; }",   // 3253b: the box only shows or hides; the bar lays out its select as before
    ".rd-spk { display: grid; grid-template-columns: minmax(80px, 170px) minmax(0, 1fr) auto; gap: 8px; align-items: center; }",
    ".rd-spk-name { font-weight: 600; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }",
    ".rd-spk-v { min-width: 0; }",
    ".rd-none { color: var(--dim); font-size: 12.5px; }",
    ".rd-box { border: 1px solid var(--line-a); border-radius: var(--r-md); padding: 8px 12px; }",
    ".rd-box > summary { cursor: pointer; font-size: 11px; letter-spacing: .1em; text-transform: uppercase; color: var(--muted); }",
    ".rd-pal-g { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; margin-top: 10px; }",
    ".rd-pal-g > b { flex: 0 0 100%; font-weight: 500; font-size: 10.5px; letter-spacing: .1em; text-transform: uppercase; color: var(--dim); }",
    ".rd-tag { font-family: var(--mono); font-size: 11.5px; white-space: nowrap; }",
    ".rd-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px 12px; margin-top: 10px; align-items: end; }",
    // HERESY 2613 (Viktor 13.11.2026: «Хаотично размещены поля и названия. Организуй красиво»): three numbers a row, the inputs on one line
    // whatever their labels wrap to, the switches together under them
    ".rd-grid > .field { margin: 0; } .rd-grid > .field > .label { min-height: 2.6em; display: flex; align-items: flex-end; }",
    ".rd-checks { grid-column: 1 / -1; display: flex; flex-wrap: wrap; gap: 6px 22px; align-items: center; padding-top: 2px; }",
    "@media (max-width: 420px) { .rd-grid { grid-template-columns: minmax(0, 1fr); } }",
    ".rd-actions { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }",
    ".rd-actions #rdGo { min-width: 9em; }",
    "#rdGo.is-muted, #rdGo.is-muted:hover { opacity: .5; cursor: not-allowed; }",   // HERESY 3571: grey, and it still says why under the pointer
    ".rd-say { color: var(--dim); font-size: 12px; }",
    ".rd-h3 { margin: 0; font-size: 11px; letter-spacing: .1em; text-transform: uppercase; color: var(--muted); font-weight: 500; }",
    ".rd-runs { display: flex; flex-direction: column; gap: 10px; }",
    ".rd-run { border: 1px solid var(--line-a); border-radius: var(--r-md); padding: 10px 12px; display: flex; flex-direction: column; gap: 6px; }",
    ".rd-run-head { display: flex; gap: 8px; align-items: center; min-width: 0; }",
    // HERESY 2381 (Viktor 11.11.2026: «карточки ужми до единой разумной высоты и дай им расхлопываться в тот полный рост, что сейчас, и схлопывание
    // других как в аккордеоне»): every card one height, its title, state and first lines in sight, the rest under a fade; a click (or Enter or Space
    // on its head) opens one to its whole height and shuts the one open before; the open one's head shuts it again. Logical sides only: Hebrew mirrors it
    ".rd-run { min-height: 104px; }",   // an open card never shorter than a shut one
    // HERESY 2561 (the UIX audit, item 45): a shut card shows its head and its first two lines whole, each on one line ending in an ellipsis; the rest waits for the
    // click that opens it (a fixed 104 px with a fade cut its third line in half on five cards of six)
    ".rd-run.is-shut { overflow: hidden; position: relative; cursor: pointer; }",
    ".rd-run.is-shut .rd-run-meta, .rd-run.is-shut .rd-run-err { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; overflow-wrap: normal; }",
    ".rd-run.is-shut .rd-run-meta ~ .rd-run-meta ~ .rd-run-meta, .rd-run.is-shut .rd-run-meta ~ .rd-run-meta ~ .rd-run-err, .rd-run.is-shut .rd-run-acts { display: none; }",
    ".rd-run.is-shut:hover { border-color: var(--muted); }",
    ".rd-run-head { cursor: pointer; border-radius: 4px; }",
    ".rd-run-chev { flex: none; color: var(--dim); transition: transform .15s ease; display: inline-flex; }",   // HERESY 2514: the ▾ drawn
    ".rd-run-chev .ui-ico { width: 14px; height: 14px; }",
    ".rd-run.is-open .rd-run-chev { transform: rotate(180deg); }",
    ".rd-run-head:focus-visible { outline: 2px solid var(--amber); outline-offset: 2px; }",
    ".rd-run-title { flex: 1 1 auto; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-weight: 600; }",
    ".rd-chip { font-size: 10.5px; letter-spacing: .08em; text-transform: uppercase; padding: 1px 8px; border-radius: 999px; border: 1px solid var(--line-a); color: var(--muted); white-space: nowrap; }",
    ".rd-chip.st-running, .rd-chip.st-queued { color: var(--patina); border-color: var(--patina-dim); }",
    ".rd-chip.st-failed { color: var(--bad-ink); border-color: var(--bad-line); }",
    ".rd-run-meta { font-size: 11.5px; color: var(--dim); overflow-wrap: anywhere; }",
    ".rd-bar { height: 4px; border-radius: 2px; background: var(--line-a); overflow: hidden; }",
    ".rd-bar > i { display: block; height: 100%; width: 0; background: var(--patina); transition: width .4s ease; }",
    ".rd-run-err { color: var(--bad-ink); font-size: 12px; overflow-wrap: anywhere; }",
    ".rd-run-acts { display: flex; gap: 4px; flex-wrap: wrap; align-items: center; }",
    // HERESY 2511, 2514 (Viktor 12.11.2026: «все текстовые кнопки по максимуму переведи в SVG… Это закон UIX нашей студии»): the room's acts as icons,
    // each with its words as its aria-label and its tip; words only on Read and the main act of a window
    ".rd-ib { padding: 0 6px; min-width: 28px; height: 26px; display: inline-flex; align-items: center; justify-content: center; gap: 4px; flex: none; }",
    ".rd-ib .ui-ico { width: 15px; height: 15px; }",
    ".rd-ib[aria-pressed=true] { color: var(--amber); border-color: var(--amber); }",
    ".rd-ib.is-spin .ui-ico { animation: rd-spin 1.2s linear infinite; }",
    "@keyframes rd-spin { to { transform: rotate(360deg); } }",
    ".rd-run-play { height: 22px; min-width: 24px; padding: 0 4px; }",
    ".rd-card-head .rd-head-ico { display: inline-flex; gap: 4px; align-self: center; }",
    ".rd-reread .ui-ico { width: 15px; height: 15px; }",
    ".rd-own { display: flex; flex-direction: column; gap: 10px; border: 1px solid var(--bad-line); border-radius: var(--r-md); padding: 12px 14px; }",
    ".rd-own h3 { margin: 0; font: 500 15px/1.4 var(--heading); }",
    // HERESY 2624: the voice of one's own and the voice builder as windows over the room; the clip's wave to choose the piece
    ".rd-ovl[hidden] { display: none !important; }",
    ".hd-box.rd-own, .hd-box.rd-design { width: min(860px, 100%); max-height: calc(100vh - 32px); overflow: auto; padding: 16px 18px 14px; }",
    ".hd-box.rd-own { border-color: var(--bad-line); }",
    ".rd-ovl-head { display: flex; align-items: center; gap: 8px; } .rd-ovl-head h3 { flex: 1 1 auto; }",
    ".rd-wave-box { position: relative; }",
    ".rd-wave { display: block; width: 100%; height: 120px; border: 1px solid var(--line-soft); border-radius: 6px; background: var(--sunk); cursor: crosshair; touch-action: none; }",
    ".rd-wave-box.is-over .rd-wave { outline: 2px dashed var(--amber); outline-offset: 2px; }",
    ".rd-wave-empty { position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; padding: 0 16px; text-align: center; color: var(--muted); font-size: 13px; pointer-events: none; }",
    ".rd-wave-bar { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }",
    ".rd-wave-t { display: inline-flex; align-items: center; gap: 6px; font-size: 12px; color: var(--muted); }",
    ".rd-wave-t input { width: 86px; height: var(--ctl-h, 36px); box-sizing: border-box; }",
    ".rd-wave-len { font-size: 12px; color: var(--muted); } .rd-wave-len.is-bad { color: var(--bad-ink); }",
    ".rd-wave-name { flex: 1 1 160px; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; text-align: end; }",
    ".rd-wave-short { margin: 0; color: var(--bad-ink); }",
    // HERESY 2455: the voice builder
    ".rd-design { display: flex; flex-direction: column; gap: 10px; border: 1px solid var(--line-a); border-radius: var(--r-md); padding: 12px 14px; }",
    ".rd-design h3 { margin: 0; font: 500 15px/1.4 var(--heading); }",
    ".rd-design-note { margin: 0; color: var(--muted); font-size: 12.5px; line-height: 1.5; }",
    ".rd-design textarea { width: 100%; resize: vertical; }",
    ".rd-design-row { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 10px; }",
    ".rd-cands { display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: 10px; }",
    ".rd-cand { display: flex; flex-direction: column; gap: 6px; border: 1px solid var(--line-a); border-radius: var(--r-md); padding: 10px 12px; min-width: 0; }",
    ".rd-cand.is-kept { border-color: var(--patina-dim); }",
    ".rd-cand-head { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; font-weight: 600; }",
    ".rd-cand-head .rd-cand-t { flex: 1 1 auto; min-width: 0; }",
    ".rd-cand-m { display: flex; flex-direction: column; gap: 2px; font-size: 12px; color: var(--muted); overflow-wrap: anywhere; }",
    ".rd-cand-m .is-bad { color: var(--warn, #c9a227); }",
    ".rd-cand-keep { display: flex; gap: 6px; align-items: center; }",
    ".rd-cand-keep input { flex: 1 1 auto; min-width: 0; }",
    ".rd-cand-kept { color: var(--patina); font-size: 12.5px; overflow-wrap: anywhere; }",
    ".rd-design-credit { margin: 0; color: var(--dim); font-size: 11.5px; }",
    ".rd-warn { margin: 0; font-size: 15px; line-height: 1.5; font-weight: 600; color: var(--bad-ink); background: color-mix(in srgb, var(--bad) 14%, transparent); border: 1px solid var(--bad-line); border-left: 5px solid var(--bad); border-radius: var(--r-md); padding: 12px 14px; }",
    ".rd-off { color: var(--dim); font-size: 13px; }",
    ".rd-eng-note { margin: -4px 0 0; color: var(--dim); font-size: 12px; overflow-wrap: anywhere; }",
    ".rd-eng-note a { color: var(--muted); }",
    ".rd-tier-say { margin: -4px 0 0; color: var(--muted); font-size: 12px; overflow-wrap: anywhere; }",
    ".rd-tier-say.is-slow { color: var(--warn, #c9a227); }",
    // HERESY 2300: a quant's grade from the raw test (no re-read): green stable, yellow medium, red undesirable (Auto never picks it)
    ".rd-g-green { color: var(--good, #3fae5a); }", ".rd-g-yellow { color: var(--warn, #c9a227); }", ".rd-g-red { color: var(--bad, #d9534f); }",
    "select.rd-g-green, select.rd-g-yellow, select.rd-g-red { font-weight: 600; }",
    ".rd-credit { font-weight: 600; }",
    ".rd-cer { color: var(--warn, #c9a227); font-size: 11px; white-space: nowrap; }",
    ":root[data-tone=light] .rd-cer { color: #7a5a00; }",   // HERESY 2617 (UIX 103): the day themes' warning ink at 4.5:1 and more
    ".rd-tr { display: flex; flex-direction: column; gap: 8px; padding-top: 8px; }",
    ".rd-gmap-text { min-height: 220px; font-size: 12px; font-family: var(--mono, monospace); tab-size: 14; white-space: pre; overflow-wrap: normal; }",
    ".rd-tr-go { display: flex; gap: 8px; flex-wrap: wrap; align-items: center; }",
    ".rd-tr-go input[type=file] { flex: 1 1 220px; min-width: 0; }",
    ".rd-tr-list { display: flex; flex-direction: column; gap: 4px; }",
    ".rd-tr-row { display: flex; gap: 8px; flex-wrap: wrap; align-items: baseline; font-size: 12px; }",
    ".rd-tr-name { flex: 1 1 160px; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }",
    ".rd-tr-text { min-height: 160px; font-size: 13px; }",
    // HERESY 2376: the glyph map as a table
    ".rd-gm-bar { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }",
    // HERESY 2884: the two windows and the rows that open them; a run of comments one field
    ".rd-opens { display: flex; flex-direction: column; gap: 8px; }",
    ".rd-open-row { display: flex; align-items: center; gap: 8px; width: 100%; text-align: start; border: 1px solid var(--line-a); border-radius: var(--r-md); padding: 8px 12px; background: none;" +
      " color: var(--muted); font: inherit; font-size: 11px; letter-spacing: .1em; text-transform: uppercase; cursor: pointer; }",
    ".rd-open-row:hover, .rd-open-row:focus-visible { border-color: var(--muted); color: var(--ink); } .rd-open-row .ui-ico { width: 15px; height: 15px; flex: none; } .rd-open-row .mono { text-transform: none; letter-spacing: 0; }",
    ".rd-win { display: flex; flex-direction: column; gap: 10px; } .rd-win h3 { margin: 0; font: 500 15px/1.4 var(--heading); } .rd-win-lang { font-size: 12px; color: var(--dim); margin-inline-start: 6px; }",
    ".rd-win-note { margin: 0; color: var(--muted); font-size: 12.5px; line-height: 1.5; }",
    ".hd-box.rd-dictw { width: min(720px, 100%); max-height: calc(100vh - 32px); overflow: auto; padding: 16px 18px 14px; }",
    ".hd-box.rd-gmapw { width: min(1180px, 100%); max-height: calc(100vh - 32px); overflow: auto; padding: 16px 18px 14px; }",
    ".rd-gmapw .rd-gm-wrap { max-height: calc(100vh - 360px); } .rd-dictw .rd-dict-list { max-height: calc(100vh - 300px); }",
    ".rd-gm-table tr.is-block textarea { width: 100%; min-width: 0; resize: vertical; font-family: var(--mono, monospace); font-size: 12px; color: var(--dim); line-height: 1.45; white-space: pre; overflow-x: auto; }",
    ".rd-gm-table tr.is-block td.n { vertical-align: top; padding-top: 6px; }",
    ".rd-gm-bar input[type=search] { flex: 1 1 180px; min-width: 0; }",
    ".rd-gm-wrap { max-height: 420px; overflow: auto; border: 1px solid var(--line-a); border-radius: var(--r-sm, 6px); }",
    ".rd-gm-table { width: 100%; border-collapse: collapse; font-size: 12px; }",
    ".rd-gm-table th { position: sticky; top: 0; background: var(--panel, var(--bg)); text-align: start; font-weight: 500; color: var(--muted); padding: 4px 6px; }",
    ".rd-gm-table td { padding: 2px 4px; border-top: 1px solid var(--line-a); vertical-align: middle; }",
    ".rd-gm-table td.n { color: var(--dim); text-align: end; width: 1%; white-space: nowrap; }",
    ".rd-gm-table input, .rd-gm-table select { width: 100%; min-width: 0; font-family: var(--mono, monospace); font-size: 12px; }",
    ".rd-gm-table tr.is-comment input { color: var(--dim); }",
    ".rd-gm-table tr.is-bad td { background: color-mix(in srgb, var(--bad, #c33) 14%, transparent); }",
    ".rd-gm-table tr.is-hit td.n { color: var(--amber); }",
    ".rd-gm-table td.x { width: 1%; }",
    ".rd-gm-try { display: flex; flex-direction: column; gap: 4px; }",
    ".rd-gm-out { font-family: var(--mono, monospace); font-size: 12px; white-space: pre-wrap; overflow-wrap: anywhere; color: var(--text); }",
    ".rd-setup { display: flex; flex-direction: column; gap: 6px; font-size: 13px; }",
    ".rd-setup ul { margin: 0; padding-inline-start: 18px; color: var(--dim); }",
    ".rd-check { display: flex; flex-direction: column; gap: 8px; font-size: 12.5px; }",
    ".rd-homo { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }",
    ".rd-homo > b { font-weight: 600; margin-right: 4px; }",
    ".rd-dict { display: flex; flex-direction: column; gap: 8px; margin-top: 10px; }",
    ".rd-dict-row { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr) auto; gap: 8px; align-items: center; }",
    ".rd-dict-list { display: flex; flex-direction: column; gap: 4px; max-height: 260px; overflow: auto; }",
    ".rd-dict-item { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr) auto; gap: 8px; align-items: center; font-size: 13px; }",
    ".rd-fix { border: 1px solid var(--patina-dim); border-radius: var(--r-md); padding: 10px 12px; display: flex; flex-direction: column; gap: 8px; }",
    ".rd-fix-head { display: flex; gap: 8px; align-items: baseline; }",
    ".rd-fix-head > b { flex: 1 1 auto; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }",
    ".rd-pieces { display: flex; flex-direction: column; gap: 4px; max-height: 320px; overflow: auto; }",
    ".rd-piece { display: grid; grid-template-columns: auto minmax(0, 1fr) auto; gap: 8px; align-items: center; padding: 4px 6px; border-radius: var(--r-sm, 6px); cursor: pointer; font-size: 13px; }",
    ".rd-piece:hover { background: color-mix(in srgb, var(--patina) 8%, transparent); }",
    ".rd-piece.is-sel { background: color-mix(in srgb, var(--patina) 16%, transparent); }",
    ".rd-piece .rd-vs { color: var(--dim); font-size: 11px; white-space: nowrap; }",
    ".rd-mark { margin-right: 4px; cursor: help; }",                                                  // HERESY 2334, 2335: the tail guard's marks, the pauses
    ".rd-gaprow { display: flex; gap: 6px; align-items: center; justify-content: flex-end; padding: 0 6px; font-size: 12px; color: var(--dim); }",
    ".rd-gap { width: 76px; font-size: 12px; padding: 1px 4px; }",
    ".rd-gap.is-bad { outline: 1px solid var(--bad, #c0392b); }",
    ".rd-words { display: flex; flex-wrap: wrap; gap: 4px; }",
    ".rd-word { font-size: 13px; }",
    ".rd-vowels { display: flex; flex-wrap: wrap; gap: 2px; align-items: center; }",
    ".rd-vowels button { min-width: 26px; font-size: 15px; }",
    ".rd-vers { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }",
    ".rd-vers .btn[aria-pressed=\"true\"] { border-color: var(--amber); color: var(--amber); }",   // HERESY 3077 (the review): the version in hand, as the Studio's other segments mark theirs
    // HERESY 2575 (the UIX audit, item 51): the room's fields on the Studio's one height (--ctl-h, 36 px), as its pickers already are; an icon standing in a row of
    // fields at their height (the glyph map's table cells and a piece's pause keep their own)
    "#view-read input:is([type=text], [type=number], [type=search]):not(.rd-gm-table input):not(.rd-gap) { height: var(--ctl-h, 36px); box-sizing: border-box; }",
    "#view-read :is(.rd-dict-row, .rd-gm-bar, .rd-voice, .rd-tr-go, .rd-cand-keep, .rd-spk) > .rd-ib { height: var(--ctl-h, 36px); min-width: var(--ctl-h, 36px); }",
    "#view-read .field .hc-pick { height: var(--ctl-h, 36px); box-sizing: border-box; }",   // HERESY 2619 (UIX 103): the voice and card pickers 36 px as every field, not 38
    "#logDockBody[data-only=\"reader\"] > .log-line:not([data-src=\"reader\"]), .log-pop [data-body=\"server\"][data-only=\"reader\"] > .log-line:not([data-src=\"reader\"]) { display: none; }"
  ].join("\n");

  var MIC = '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M12 2.5a3 3 0 0 0-3 3v6.5a3 3 0 0 0 6 0V5.5a3 3 0 0 0-3-3Z M18.5 10.5v1.5a6.5 6.5 0 0 1-13 0v-1.5 M12 18.5v3" ' +
    'fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>';
  function lim(a, b) { return ' <em class="mono rd-lim">' + a + "–" + b + "</em>"; }
  // HERESY 2401 (Viktor 11.11.2026: «смотрю на интерфейс комнаты и не очень мне весело. Пересмотри эту комнату и подумай, как привести её в
  // порядок, чтобы была и в общем стиле, и чтобы несла свою дизайнерскую ересь»): the room in the Studio's frame, the Musician's cards (k-card, the
  // lampshade) in three: the lectern (the text and how it is cut), the voice (who reads and how a word is said) and the engine (what reads and
  // where); the go bar at the foot of the form as the Musician's Generate; the runs beside them. Its heresy is breath (רוח): a line of breath
  // under the room's name, still while nothing reads and breathing while a run reads, and the lectern ruled like a reader's page, its margin
  // in the accent. Every id the room binds is where it was: only the frame changed.
  function roomHtml() {
    var RDTITLE = '<label class="field"><span class="label">' + esc(E("reader.title")) + '</span><input type="text" id="rdTitle" maxlength="120" placeholder="' + esc(E("reader.title.ph")) + '" data-tip="' + esc(E("reader.title.tip")) + '" /></label>' +
      // HERESY 2862: the version beside the title, and this title's versions in the Writer
      '<label class="field rd-ver"><span class="label">' + esc(E("reader.ver.field")) + '</span><input type="text" id="rdTitleVer" maxlength="24" placeholder="1.0" autocomplete="off" inputmode="decimal" spellcheck="false" translate="no" data-tip="' + esc(E("reader.ver.tip")) + '" /></label>' +
      '<button type="button" class="btn ghost small icon-btn rd-ver-btn" id="rdVersions" aria-label="' + esc(E("reader.ver.list")) + '" data-tip="' + esc(E("reader.ver.list.tip")) + '">' + UI("history") + "</button>";
    // HERESY 2560: the go bar under the form's cards, never over them
    // HERESY 2903 (Viktor's «да» to the mockup of 18.11, «Начальный отрезок и версии»): the first minutes of the text, and up to four versions at once
    var CUT = '<label class="field rd-cut"><span class="label">' + esc(E("reader.cut")) + '</span><select id="rdCut" data-hc-pick="1" data-tip="' + esc(E("reader.cut.tip")) + '">' +
      '<option value="0">' + esc(E("reader.cut.all")) + "</option>" + [2, 3, 5].map(function (m) { return '<option value="' + m + '">' + esc(fill("reader.cut.min", { "#0": m })) + "</option>"; }).join("") + "</select></label>" +
      '<label class="field rd-vers"><span class="label">' + esc(E("reader.vers")) + '</span><select id="rdVers" data-hc-pick="1" data-tip="' + esc(E("reader.vers.tip")) + '">' +
      [1, 2, 3, 4].map(function (n) { return "<option>" + n + "</option>"; }).join("") + "</select></label>";
    var GO = '<div class="rd-actions rd-go">' + RDTITLE + CUT + '<button type="button" class="btn primary rd-go-btn" id="rdGo" data-tip="' + esc(E("reader.go.tip")) + '">' + MIC + "<span>" + esc(E("reader.go")) + "</span></button>" +
      '<span class="rd-say mono" id="rdSay"></span></div>';
    return '<div class="col-head post-head rd-head"><h2>' + esc(E("reader.room")) + ' <span class="tag" id="rdPro" hidden data-tip="' + esc(E("reader.pro.tip")) + '">Pro</span>' +
      '<span class="info" tabindex="-1" role="img" aria-label="' + esc(E("reader.about")) + '" data-tip="' + esc(E("reader.note.tip")) + '"></span></h2>' +   // HERESY 2560
      '<div class="rd-breath" id="rdBreath" aria-hidden="true">' + BREATH + "</div></div>" +
      '<p class="rd-off" id="rdOff" hidden></p>' +
      '<div class="rd-cols" id="rdCols"><div class="rd-form"><div class="rd-form-body" id="rdFormBody">' +
      // the lectern
      '<section class="k-card rd-card rd-lect"><div class="rd-card-head"><span class="label">' + esc(E("reader.text")) + '</span><em class="mono rd-count" id="rdCount"></em>' +
      '<em class="mono rd-dur" id="rdDur"></em>' + ib("undo-2", "rdFormBack", E("reader.formBack"), E("reader.formBack.tip"), " hidden") + "</div>" +   // HERESY 2511
      '<label class="field rd-page"><span class="label rd-sr">' + esc(E("reader.text")) + "</span>" +
      '<textarea id="rdText" class="rd-text" rows="14" spellcheck="false" data-tip="' + esc(E("reader.text.tip")) + '"></textarea></label>' +
      '<div class="lyr-meter rd-meter" id="rdTextMeter"></div>' +   // HERESY 2883: the counts, the slips and the editor's switches under the text
      "</section>" +
      // HERESY 2881: what stood under the text, in a narrow column of its own between two grips
      '<div class="rd-grip" id="rdGrip1" role="separator" aria-orientation="vertical" tabindex="0" aria-valuemin="0" aria-valuemax="100" aria-label="' + esc(E("reader.grip")) + '" data-tip="' + esc(E("reader.grip.tip")) + '"></div>' +
      '<div class="rd-form-aid"><section class="k-card rd-card rd-aid"><div class="rd-card-head"><span class="label">' + esc(E("reader.aid")) + '</span></div>' +
      '<div class="rd-row"><label class="field"><span class="label">' + esc(E("reader.mode")) + '</span><select id="rdMode" data-tip="' + esc(E("reader.mode.tip")) + '">' +
      '<option value="narration">' + esc(E("reader.narration")) + '</option><option value="dialog">' + esc(E("reader.dialog")) + "</option></select></label>" +
      '<label class="field" id="rdSplitBox"><span class="label">' + esc(E("reader.split")) + '</span><select id="rdSplit" data-tip="' + esc(E("reader.split.tip")) + '">' +
      '<option value="sentence">' + esc(E("reader.sentences")) + '</option><option value="verse">' + esc(E("reader.verses")) + "</option></select></label></div>" +
      '<details class="rd-box" id="rdTr"><summary data-tip="' + esc(E("reader.tr.tip")) + '">' + esc(E("reader.tr")) + '</summary><div class="rd-tr">' +
      '<div class="rd-tr-go"><input type="file" id="rdTrFile" accept=".wav,.flac,.ogg,.opus,.mp3,.m4a,.aac,.3gp,.amr" data-tip="' + esc(E("reader.tr.file.tip")) + '" />' +
      '<select id="rdTrLang" data-tip="' + esc(E("reader.lang.tip")) + '"><option value="auto">' + esc(E("reader.lang.auto")) + "</option>" +
      LANG_CODES.map(function (l) { return '<option value="' + l + '" translate="no">' + l + "</option>"; }).join("") + "</select>" +
      ib("ear", "rdTrGo", E("reader.tr.go"), E("reader.tr.go.tip")) + "</div>" +   // HERESY 2514
      '<p class="rd-tr-miss row-hint" id="rdTrMiss"></p>' +   // HERESY 2955: what it needs, when Whisper is not here
      '<div class="rd-tr-list" id="rdTrList"></div>' +
      '<div id="rdTrOut" hidden><textarea id="rdTrText" class="rd-tr-text" rows="8" spellcheck="false" data-tip="' + esc(E("reader.tr.text.tip")) + '"></textarea>' +   // HERESY 2391
      '<div class="rd-actions"><select id="rdTrMode" aria-label="' + esc(E("reader.tr.mode")) + '" data-tip="' + esc(E("reader.tr.mode.tip")) + '">' +   // HERESY 2376
      '<option value="every">' + esc(E("reader.tr.mode.every")) + '</option><option value="proof">' + esc(E("reader.tr.mode.proof")) + "</option></select>" +
      ib("sparkles", "rdTrClean", E("reader.tr.clean"), E("reader.tr.clean.tip")) + ib("import", "rdTrUse", E("reader.tr.use"), E("reader.tr.use.tip")) +
      '<span class="rd-say" id="rdTrSay"></span></div></div></div></details>' +
      '<div class="rd-actions rd-tools">' + (window.HeresyCase ? window.HeresyCase.buttons("rdText", "rdMode") : "") +   // HERESY 2453
      ib("timer", "rdPause", E("reader.pause"), E("reader.pause.tip")) +   // HERESY 2334; 2514: icons
      ib("scissors", "rdSplitAdd", E("reader.split.add"), E("reader.split.tip")) +
      ib("sparkles", "rdTagSuggest", E("reader.tagSuggest"), E("reader.tagSuggest.tip")) + "</div>" +   // HERESY 2694   // HERESY 2344 +
      '<label class="check" data-tip="' + esc(E("reader.tags.tip")) + '"><input type="checkbox" id="rdTags" /> <span>' + esc(E("reader.tags")) + "</span></label>" +
      '<details class="rd-box" id="rdPal"><summary data-tip="' + esc(E("reader.palette.tip")) + '">' + esc(E("reader.palette")) + '</summary><div id="rdPalBody"></div></details>' +
      "</section></div>" +
      '<div class="rd-grip" id="rdGrip2" role="separator" aria-orientation="vertical" tabindex="0" aria-valuemin="0" aria-valuemax="100" aria-label="' + esc(E("reader.grip")) + '" data-tip="' + esc(E("reader.grip.tip")) + '"></div>' +
      // the voice
      '<div class="rd-form-side">' +   // HERESY 2560: the voice and the engine, one column from 1600 px
      '<section class="k-card rd-card rd-vox"><div class="rd-card-head"><span class="label">' + esc(E("reader.voice")) + '</span><span class="rd-head-ico">' +
      ib("user-round-plus", "rdOwnOpen", E("reader.ownOpen"), E("reader.own.open.tip")) +   // HERESY 2514: from the go bar into the voice's head
      ib("wand-sparkles", "rdDesignOpen", E("reader.design.open"), E("reader.design.open.tip")) + "</span></div>" +
      '<div class="field" id="rdVoiceBox"><span class="label">' + esc(E("reader.voice")) + '</span><div class="rd-voice">' +
      '<select id="rdVoice" data-hc-pick="1" data-tip="' + esc(E("reader.voice.tip")) + '"></select>' +
      ib("vol-hi", "rdListen", E("reader.listen"), E("reader.listen.tip")) + ib("square-pen", "rdVoiceEdit", E("reader.voice.edit"), E("reader.voice.edit.tip")) +   // HERESY 2885
      ib("trash-2", "rdVoiceDel", E("reader.voice.del"), E("reader.voice.del.tip")) + "</div></div>" +   // HERESY 2645
      // HERESY 3253 (the mockup of 18.11.2026, «A · настроения внутри голоса», approved 20.11; 2.2.0, behind Engine → Defaults → «DAW: next features»)
      '<div class="field rd-moods" id="rdMoods" hidden><span class="label" data-tip="' + esc(E("reader.moods.tip")) + '">' + esc(E("reader.moods")) + '</span>' +
      '<div class="rd-mood-row" id="rdMoodRow"></div></div>' +
      '<div class="field" id="rdCastBox" hidden><span class="label">' + esc(E("reader.speakers")) + '</span><div class="rd-cast" id="rdCast"></div></div>' +
      '<div class="rd-row"><label class="field"><span class="label">' + esc(E("reader.lang")) + '</span><select id="rdLang" data-tip="' + esc(E("reader.lang.tip")) + '">' +
      '<option value="auto">' + esc(E("reader.lang.auto")) + "</option>" + LANG_CODES.map(function (l) { return '<option value="' + l + '" translate="no">' + l + "</option>"; }).join("") + "</select></label>" +
      '<label class="field" id="rdGreekBox" hidden><span class="label">' + esc(E("reader.greek")) + '</span><select id="rdGreek" data-tip="' + esc(E("reader.greek.tip")) + '">' +   // HERESY 2696
      '<option value="polytonic">' + esc(E("reader.greek.poly")) + '</option><option value="monotonic">' + esc(E("reader.greek.mono")) + "</option></select></label>" +
      '<label class="field" id="rdStyleBox"><span class="label">' + esc(E("reader.style")) + ib("sparkles", "rdStyleWrite", E("reader.dir"), E("reader.dir.tip"), " hidden") +   // HERESY 2922: the director's line
      '</span><input type="text" id="rdStyle" maxlength="400" spellcheck="false" data-tip="' + esc(E("reader.style.tip")) + '" /></label></div>' +
      '<div class="rd-actions"><label class="check" data-tip="' + esc(E("reader.stress.tip")) + '"><input type="checkbox" id="rdStress" checked /> <span>' + esc(E("reader.stress")) + "</span></label>" +
      '<label class="check" data-tip="' + esc(E("reader.glyphs.tip")) + '"><input type="checkbox" id="rdGlyphs" /> <span>' + esc(E("reader.glyphs")) + "</span></label>" +
      '<label class="check" id="rdWindowBox" hidden data-tip="' + esc(E("reader.window.tip")) + '"><input type="checkbox" id="rdWindow" /> <span>' + esc(E("reader.window")) + "</span></label>" +   // HERESY 2698
      '<label class="check" id="rdSceneBox" hidden data-tip="' + esc(E("reader.scene.tip")) + '"><input type="checkbox" id="rdScene" /> <span>' + esc(E("reader.scene")) + "</span></label>" +   // HERESY 2699
      ib("stress", "rdCheck", E("reader.check"), E("reader.check.tip")) +
      "</div>" +
      '<div class="rd-box rd-check" id="rdCheckOut" hidden></div>' +
      // HERESY 2884 (Viktor 15.11.2026: «Словарь ударений и карта глифов — красивыми модалками»): each opens a window of its own over the room
      '<div class="rd-opens"><button type="button" class="rd-open-row" id="rdDictOpen" aria-haspopup="dialog" data-tip="' + esc(E("reader.dict.tip")) + '">' + UI("book-open") + '<span>' + esc(E("reader.dict")) + '</span></button>' +
      '<button type="button" class="rd-open-row" id="rdGmapOpen" aria-haspopup="dialog" data-tip="' + esc(E("reader.gmap.tip")) + '">' + UI("grid-3x3") + '<span>' + esc(E("reader.gmap")) + '</span> <span class="mono" id="rdGmapN"></span></button></div>' +
      "</section>" +
      // the engine
      '<section class="k-card rd-card rd-mach"><div class="rd-card-head"><span class="label">' + esc(E("reader.engine")) +
      '<span class="info" id="rdEngInfo" tabindex="-1" role="img" aria-label="' + esc(E("reader.engine.about")) + '" hidden></span></span></div>' +   // HERESY 2564
      '<div class="rd-row"><label class="field"><span class="label">' + esc(E("reader.engine")) + '</span><select id="rdEngine" data-tip="' + esc(E("reader.engine.tip")) + '"></select></label>' +
      '<label class="field"><span class="label">' + esc(E("reader.card")) + '</span><select id="rdCard" data-hc-pick="1" data-tip="' + esc(E("reader.card.tip")) + '"></select></label></div>' +
      '<p class="rd-eng-note" id="rdEngNote" translate="no" hidden></p>' +
      '<div class="rd-box rd-setup" id="rdSetup" hidden></div>' +   // HERESY 2374
      '<div class="rd-row" id="rdTierBox" hidden><label class="field"><span class="label">' + esc(E("reader.tier")) + '<span class="info" id="rdTierInfo" tabindex="-1" role="img" aria-label="' + esc(E("reader.engine.about")) + '" hidden></span>' +
      '</span><select id="rdTier" data-hc-pick="1" data-tip="' + esc(E("reader.tier.tip")) + '"></select></label></div>' +   // HERESY 2562, 2564
      '<p class="rd-tier-say" id="rdTierSay" hidden></p>' +
      '<details class="rd-box" id="rdMore"><summary>' + esc(E("reader.settings")) + '</summary><div class="rd-grid">' +
      '<label class="field"><span class="label">' + esc(E("reader.temp")) + lim("0.1", "1.5") + '</span><input type="number" id="rdTemp" min="0.1" max="1.5" step="0.05" value="0.8" data-tip="' + esc(E("reader.temp.tip")) + '" /></label>' +
      '<label class="field"><span class="label">' + esc(E("reader.seed")) + '</span><input type="number" id="rdSeed" min="0" max="2147483000" step="1" placeholder="' + esc(E("reader.seed.ph")) + '" data-tip="' + esc(E("reader.seed.tip")) + '" /></label>' +
      '<label class="field"><span class="label">' + esc(E("reader.gap")) + lim("0.05", "3") + '</span><input type="number" id="rdGap" min="0.05" max="3" step="0.05" value="0.35" data-tip="' + esc(E("reader.gap.tip")) + '" /></label>' +
      '<label class="field"><span class="label">' + esc(E("reader.turngap")) + lim("0.05", "3") + '</span><input type="number" id="rdTurnGap" min="0.05" max="3" step="0.05" value="0.45" data-tip="' + esc(E("reader.turngap.tip")) + '" /></label>' +
      '<label class="field"><span class="label">' + esc(E("reader.topk")) + lim("1", "200") + '</span><input type="number" id="rdTopk" min="1" max="200" step="1" value="50" data-tip="' + esc(E("reader.topk.tip")) + '" /></label>' +
      // HERESY 2921 (the Narrator's mockup of 18.11.2026, «Ручки выборки… top_p 0,1–1 · умолч. 0,9», Viktor's «обеими руками и ногами»; the lab's side in
      // dc1b345): the nucleus for an engine that takes one (Drama 3 through audio.cpp, its own 0.9), hidden for the others
      '<label class="field" hidden><span class="label">' + esc(E("reader.topp")) + lim("0.1", "1") + '</span><input type="number" id="rdTopp" min="0.1" max="1" step="0.05" value="0.9" data-tip="' + esc(E("reader.topp.tip")) + '" /></label>' +
      '<div class="rd-checks">' +   // HERESY 2613: the two switches in a row of their own, under the numbers
      '<label class="check" data-tip="' + esc(E("reader.hear.tip")) + '"><input type="checkbox" id="rdHear" checked /> <span>' + esc(E("reader.hear")) + "</span></label>" +
      '<label class="check" data-tip="' + esc(E("reader.acutesOff.tip")) + '"><input type="checkbox" id="rdAcutesOff" /> <span>' + esc(E("reader.acutesOff")) + "</span></label>" +   // HERESY 2343: a test, never kept
      '</div>' +
      "</div></details>" +
      "</section></div>" +
      '<div class="rd-ovl" id="rdDesignBack" hidden><div class="rd-design" id="rdDesign" role="dialog" aria-modal="true" aria-label="' + esc(E("reader.design.title")) + '">' +   // HERESY 2624
      '<div class="rd-ovl-head"><h3>' + esc(E("reader.design.title")) + '</h3></div><p class="rd-design-note">' + esc(E("reader.design.note")) + "</p>" +
      '<label class="field"><span class="label">' + esc(E("reader.design.describe")) + '</span><textarea id="rdDsDescribe" rows="2" maxlength="160" spellcheck="false" placeholder="' +
      esc(E("reader.design.describe.ph")) + '" data-tip="' + esc(E("reader.design.describe.tip")) + '"></textarea></label>' +
      '<div class="rd-design-row"><label class="field"><span class="label">' + esc(E("reader.own.lang")) + '</span><select id="rdDsLang" data-hc-pick="1" data-tip="' + esc(E("reader.design.lang.tip")) + '"></select></label>' +
      '<label class="field"><span class="label">' + esc(E("reader.design.gender")) + '</span><select id="rdDsGender" data-hc-pick="1" data-tip="' + esc(E("reader.design.gender.tip")) + '"><option value="">' + esc(E("reader.design.any")) + "</option>" +
      '<option value="male">' + esc(E("reader.male")) + '</option><option value="female">' + esc(E("reader.female")) + "</option></select></label>" +
      '<label class="field"><span class="label">' + esc(E("reader.design.n")) + '</span><select id="rdDsN" data-hc-pick="1" data-tip="' + esc(E("reader.design.n.tip")) + '"><option>2</option><option selected>3</option><option>4</option></select></label>' +
      '<label class="field"><span class="label">' + esc(E("reader.design.seeds")) + '</span><input type="text" id="rdDsSeeds" spellcheck="false" placeholder="' + esc(E("reader.design.seeds.ph")) +
      '" data-tip="' + esc(E("reader.design.seeds.tip")) + '" /></label></div>' +
      '<label class="field"><span class="label">' + esc(E("reader.design.words")) + '</span><textarea id="rdDsText" rows="2" maxlength="300" spellcheck="false" data-tip="' + esc(E("reader.design.words.tip")) + '"></textarea></label>' +
      '<div class="rd-actions"><button type="button" class="btn small" id="rdDsGo" data-tip="' + esc(E("reader.design.make.tip")) + '">' + esc(E("reader.design.make")) + "</button>" +
      ib("stop-circle", "rdDsStop", E("reader.design.stop"), E("reader.design.stop"), " hidden") +
      '<button type="button" class="btn ghost small" id="rdDsClose">' + esc(E("reader.own.cancel")) + '</button><span class="rd-say mono" id="rdDsSay"></span></div>' +
      '<div class="rd-cands" id="rdDsCands"></div><p class="rd-design-credit" id="rdDsCredit" hidden></p></div></div>' +
      '<div class="rd-ovl" id="rdOwnBack" hidden><div class="rd-own" id="rdOwn" role="dialog" aria-modal="true" aria-label="' + esc(E("reader.own.title")) + '">' +   // HERESY 2624
      '<div class="rd-ovl-head"><h3 id="rdOwnTitle">' + esc(E("reader.own.title")) + '</h3></div>' +
      '<p class="rd-warn" role="alert">' + esc(E("reader.own.warn")) + "</p>" +
      '<label class="check" data-tip="' + esc(E("reader.own.consent.tip")) + '"><input type="checkbox" id="rdOwnOk" /> <span>' + esc(E("reader.own.consent")) + "</span></label>" +
      '<div class="rd-row"><label class="field rd-own-id"><span class="label">' + esc(E("reader.own.name")) + '</span><input type="text" id="rdOwnName" maxlength="60" data-tip="' + esc(E("reader.own.name.tip")) + '" /></label>' +
      '<label class="field rd-own-id"><span class="label">' + esc(E("reader.own.lang")) + '</span><select id="rdOwnLang" data-hc-pick="1" data-tip="' + esc(E("reader.own.lang.tip")) + '"></select></label>' +
      // HERESY 2891 (Viktor 15.11.2026: a high man's voice was taken for a woman's): the voice's profile by its pitch, or set by hand
      '<label class="field rd-own-id"><span class="label">' + esc(E("reader.own.sex")) + '</span><select id="rdOwnSex" data-hc-pick="1" data-tip="' + esc(E("reader.own.sex.tip")) + '">' +
      '<option value="auto">' + esc(E("reader.own.sex.auto")) + '</option><option value="male">' + esc(E("reader.own.sex.male")) + '</option><option value="female">' +
      esc(E("reader.own.sex.female")) + "</option></select></label>" +
      // HERESY 2894 (Viktor 15.11.2026: «Шумодав и апскейлер для донорских семплов в блоке своих голосов (опция)»): the clip cleaned before it is kept
      '<label class="field"><span class="label">' + esc(E("reader.own.clean")) + '</span><select id="rdOwnClean" data-hc-pick="1" data-tip="' + esc(E("reader.own.clean.tip")) + '">' +
      '<option value="off">' + esc(E("reader.own.clean.off")) + '</option><option value="clean">' + esc(E("reader.own.clean.clean")) + '</option><option value="restore">' +
      esc(E("reader.own.clean.restore")) + "</option></select></label></div>" +
      '<div class="rd-wave-box" id="rdOwnWaveBox"><canvas class="rd-wave" id="rdOwnWave" tabindex="0" aria-label="' + esc(E("reader.own.wave")) + '" data-tip="' + esc(E("reader.own.wave")) + '"></canvas>' +
      '<div class="rd-wave-empty" id="rdOwnEmpty">' + esc(E("reader.own.drop")) + "</div></div>" +
      '<div class="rd-wave-bar"><label class="btn ghost small icon-only rd-ib" aria-label="' + esc(E("reader.own.file")) + '" data-tip="' + esc(E("reader.own.file.tip")) + '">' + (UI("upload") || esc(E("reader.own.file"))) +
      '<input type="file" id="rdOwnFile" accept=".wav,.flac,.ogg,.opus,.mp3,.m4a,.aac,.3gp,.amr" hidden /></label>' +
      // HERESY 3253; 3253b (the G6 verifier): in a box the switch shows, so with «DAW: next features» off the window is as it was (the hc-box drawn beside the select goes with it)
      '<span class="rd-own-runbox" id="rdOwnRunBox" hidden><select id="rdOwnRun" class="rd-own-run" data-hc-pick="1" aria-label="' + esc(E("reader.own.fromRun")) + '" data-tip="' + esc(E("reader.own.fromRun.tip")) + '"></select></span>' +
      ib("waveform", "rdOwnAll", E("reader.own.playAll"), E("reader.own.playAll")) + ib("play", "rdOwnSel", E("reader.own.playSel"), E("reader.own.playSel")) +
      ib("stop-circle", "rdOwnStop", E("reader.own.stop"), E("reader.own.stop")) +
      '<button type="button" class="btn small rd-own-trim" id="rdOwnTrim" data-tip="' + esc(E("reader.own.trim.tip")) + '">' + esc(E("reader.own.trim")) + "</button>" +   // HERESY 2643b
      '<label class="rd-wave-t"><span>' + esc(E("reader.own.from")) + '</span><input type="text" id="rdOwnA" class="mono" inputmode="decimal" spellcheck="false" data-tip="' + esc(E("reader.own.ab.tip")) + '" /></label>' +
      '<label class="rd-wave-t"><span>' + esc(E("reader.own.to")) + '</span><input type="text" id="rdOwnB" class="mono" inputmode="decimal" spellcheck="false" data-tip="' + esc(E("reader.own.ab.tip")) + '" /></label>' +
      '<span class="rd-wave-len mono" id="rdOwnLen" translate="no"></span><span class="rd-say mono rd-wave-name" id="rdOwnFileName" translate="no"></span></div>' +
      '<p class="rd-wave-short" id="rdOwnShort" hidden>' + esc(E("reader.own.short")) + "</p>" +
      '<div class="field"><span class="label">' + esc(E("reader.own.text")) + ' <button type="button" class="btn ghost small rd-own-hear" id="rdOwnHear" data-tip="' +
        esc(E("reader.own.hear.tip")) + '">' + esc(E("reader.own.hear")) + '</button></span><textarea id="rdOwnText" rows="2" spellcheck="false" aria-label="' +
        esc(E("reader.own.text")) + '" data-tip="' + esc(E("reader.own.text.tip")) + '"></textarea></div>' +   // HERESY 2643: a div, so the label does not take the button
      '<div class="hd-acts"><span class="hd-spacer"></span><button type="button" class="btn ghost small" id="rdOwnCancel">' + esc(E("reader.own.cancel")) + "</button>" +
      '<button type="button" class="btn small" id="rdOwnKeep">' + esc(E("reader.own.keep")) + "</button></div></div></div>" +
      // HERESY 2884: the stress dictionary and the glyph map as the Studio's windows (Esc, the backdrop or ✕ close them; what was typed stays)
      '<div class="rd-ovl" id="rdDictBack" hidden><div class="rd-win rd-dictw" id="rdDictWin" role="dialog" aria-modal="true" aria-label="' + esc(E("reader.dict")) + '">' +
      '<div class="rd-ovl-head"><h3>' + esc(E("reader.dict")) + ' <span class="mono rd-win-lang" id="rdDictLang" translate="no"></span></h3>' + ib("x", "rdDictClose", E("reader.win.close"), E("reader.win.close")) + '</div>' +
      '<p class="rd-win-note">' + esc(E("reader.dict.tip")) + '</p><div class="rd-dict">' +
      '<div class="rd-dict-row"><input type="text" id="rdDictWord" data-tip="' + esc(E("reader.dict.word.tip")) + '" maxlength="60" spellcheck="false" placeholder="' + esc(E("reader.dict.word")) + '" />' +
      '<input type="text" id="rdDictForm" data-tip="' + esc(E("reader.dict.form.tip")) + '" maxlength="80" spellcheck="false" placeholder="' + esc(E("reader.dict.form")) + '" />' +
      ib("plus", "rdDictAdd", E("reader.dict.add"), E("reader.dict.add.tip")) + '</div><div class="rd-dict-list" id="rdDictList"></div></div></div></div>' +
      '<div class="rd-ovl" id="rdGmapBack" hidden><div class="rd-win rd-gmapw" id="rdGmapWin" role="dialog" aria-modal="true" aria-label="' + esc(E("reader.gmap")) + '">' +
      '<div class="rd-ovl-head"><h3>' + esc(E("reader.gmap")) + '</h3>' + ib("x", "rdGmapClose", E("reader.win.close"), E("reader.win.close")) + '</div><div class="rd-tr">' +
      '<div class="rd-say" id="rdGmapSrc" translate="no"></div>' +
      '<div class="rd-gm-bar"><input type="search" id="rdGmFind" spellcheck="false" placeholder="' + esc(E("reader.gmap.find")) + '" data-tip="' + esc(E("reader.gmap.find.tip")) + '" />' +   // HERESY 2376; 2391: its tip
      ib("plus", "rdGmAdd", E("reader.gmap.add"), E("reader.gmap.add.tip")) + ib("type", "rdGmView", E("reader.gmap.asText"), E("reader.gmap.asText"), ' aria-pressed="false"') + "</div>" +
      '<div class="rd-gm-wrap" id="rdGmWrap"><table class="rd-gm-table"><thead><tr><th>#</th><th>' + esc(E("reader.gmap.kind")) + "</th><th>" + esc(E("reader.gmap.what")) +
      "</th><th>" + esc(E("reader.gmap.with")) + "</th><th>" + esc(E("reader.gmap.note")) + '</th><th></th></tr></thead><tbody id="rdGmRows"></tbody></table></div>' +
      '<textarea id="rdGmapText" class="rd-gmap-text" rows="14" spellcheck="false" hidden data-tip="' + esc(E("reader.gmap.text.tip")) + '"></textarea>' +   // HERESY 2391
      '<div class="rd-gm-try"><input type="text" id="rdGmTry" spellcheck="false" placeholder="' + esc(E("reader.gmap.tryPh")) + '" data-tip="' + esc(E("reader.gmap.try")) + '" />' +
      '<div class="rd-gm-out" id="rdGmTryOut" translate="no"></div></div>' +
      '<div class="rd-actions"><button type="button" class="btn small" id="rdGmapSave">' + esc(E("reader.gmap.save2")) + "</button>" +
      ib("undo-2", "rdGmapUndo", E("reader.gmap.undo"), E("reader.gmap.undo.tip")) + ib("text-reset", "rdGmapReset", E("reader.gmap.reset"), E("reader.gmap.reset.tip")) +
      '<span class="rd-say" id="rdGmapSay"></span></div>' +
      '<div class="rd-say" id="rdGmapKept" translate="no"></div></div></div></div>' +
      "</div>" + GO + '</div><div class="rd-side"><div class="rd-fix" id="rdFix" hidden></div><div class="rd-side-head"><h3 class="rd-h3">' + esc(E("reader.runs")) + '</h3><span class="rd-say mono" id="rdRunsN"></span>' +
      ib("alert", "rdRunsFailed", E("reader.runs.failed"), E("reader.runs.failed.tip"), ' aria-pressed="true"') +   // HERESY 2514: a toggle, not a box
      ib("chevrons-right", "rdFold", E("reader.fold"), E("reader.fold")) + "</div>" +   // HERESY 2882: the column folds as the Musician's takes do
      '<div class="rd-runs" id="rdRuns"></div></div></div>';
  }
  // the breath line: a speaking voice's envelope drawn once, phrases and the pauses between them (its own seed, the same line every time)
  var BREATH = (function () {
    var w = 1200, h = 36, n = 300, seed = 7, pts = [], up = [], dn = [];
    function rnd() { seed = (seed * 16807) % 2147483647; return seed / 2147483647; }
    var amp = 0, want = 0, left = 0;
    for (var i = 0; i <= n; i++) {
      if (left-- <= 0) { want = rnd() < 0.22 ? 0.04 : 0.35 + 0.65 * rnd(); left = 6 + Math.floor(rnd() * 18); }
      amp += (want - amp) * 0.25;
      var a = amp * (0.75 + 0.25 * Math.sin(i * 1.7)) * (h / 2 - 2);
      up.push((i * w / n).toFixed(1) + "," + (h / 2 - a).toFixed(1));
      dn.unshift((i * w / n).toFixed(1) + "," + (h / 2 + a).toFixed(1));
    }
    pts = up.concat(dn);
    return '<svg viewBox="0 0 ' + w + " " + h + '" preserveAspectRatio="none" focusable="false"><polygon class="rd-breath-env" points="' + pts.join(" ") + '"/>' +
      '<line class="rd-breath-axis" x1="0" y1="' + h / 2 + '" x2="' + w + '" y2="' + h / 2 + '"/></svg>';
  })();

  // ---------------------------------------------------------------- mounted at once, before app.js binds the bar's rooms and the log's views
  function mount() {
    var tabs = $("tabs"), video = $("view-video");
    if (!tabs || !video || $("view-read")) return false;
    var b = document.createElement("button");
    b.type = "button"; b.id = "tabRead"; b.dataset.tab = "read"; b.dataset.moduleRoom = "1"; b.dataset.tip = E("reader.tab.tip"); b.setAttribute("aria-label", E("reader.room"));
    b.innerHTML = '<span class="rd-tab-word">' + esc(E("reader.room")) + "</span>" + MIC.replace("<svg ", '<svg class="rd-tab-ico" ');
    tabs.insertBefore(b, tabs.querySelector('[data-tab="write"]'));   // HERESY 2365 (Viktor 08.11.2026): the second room, after the Musician
    var v = document.createElement("section");
    v.className = "col reader-col is-hidden"; v.id = "view-read"; v.innerHTML = roomHtml();
    video.parentNode.insertBefore(v, video.nextSibling);
    // HERESY 2882: the runs are the Studio's right column in the Narrator (where the Musician has its takes); the folded strip says «Read so far» and how many
    var lib = $("library"), side = v.querySelector(".rd-side"), unf = $("libUnfold");
    if (lib && side) lib.appendChild(side);
    if (unf) unf.insertAdjacentHTML("beforeend", '<span class="lib-unfold-name rd-unfold-name">' + esc(E("reader.runs")) + '</span><span class="lib-unfold-count mono rd-unfold-count" id="rdUnfoldCount"></span>');
    var items = document.querySelector("#headMorePop .head-more-items");
    if (items) {
      var mr = document.createElement("button");
      mr.type = "button"; mr.id = "rdMoreRoom"; mr.className = "btn ghost small"; mr.dataset.moduleRoom = "1"; mr.dataset.tip = E("reader.tab.tip");
      mr.innerHTML = MIC + "<span>" + esc(E("reader.room")) + "</span>";
      mr.addEventListener("click", function () {
        var pop = $("headMorePop"), hb = $("headMore");
        if (pop) pop.classList.add("is-hidden");
        if (hb) hb.setAttribute("aria-expanded", "false");
        b.click();                                       // the room opened as its tab opens it (app.js's own handler)
      });
      items.insertBefore(mr, items.firstChild);
    }
    var views = $("logDockViews");
    if (views) {
      var lb = document.createElement("button");
      lb.type = "button"; lb.setAttribute("role", "tab"); lb.className = "log-view"; lb.dataset.view = "reader"; lb.dataset.moduleRoom = "1";
      lb.setAttribute("aria-selected", "false"); lb.dataset.tip = E("reader.log.tip"); lb.textContent = E("reader.room");
      views.insertBefore(lb, views.querySelector('[data-view="writer"]'));   // HERESY 2365: in the rooms' order
    }
    var s = document.createElement("style");
    s.id = "readerStyle"; s.textContent = STYLE;
    document.head.appendChild(s);
    window.RuachRooms = window.RuachRooms || {};
    window.RuachRooms.read = { view: "view-read", log: "reader", reload: reload,
      guide: "GUIDE-READER", guideAfter: "videographer", guideTab: "reader",   // HERESY 2292: its own part of the guide (F1), kept home with the room
      logSrc: function (w, card) { return /^the (Reader|Narrator)\b/.test(w) || /\bthe (Reader|Narrator)\b/.test(card || "") ? "reader" : ""; } };
    if (window.HeresyChoices) window.HeresyChoices.scope(v);
    if (window.HeresyChoices && side && side.parentNode === lib) window.HeresyChoices.scope(side);   // HERESY 2882: the runs' column in the room's style, outside its view now
    bind();
    writerButton();                                      // HERESY 2344
    return true;
  }

  // ---------------------------------------------------------------- the form
  function vlabel(v) {
    var base = v.f0 ? fill("reader.vlabel", { 0: v.name, 1: E(v.gender === "female" ? "reader.female" : "reader.male"), "#2": Math.round(v.f0) }) : v.name;
    return v.kind === "own" ? fill("reader.own.mark", { 0: base }) : base;
  }
  // HERESY 2456: the groups of the engine chosen: its own set of voices where it has one (Drama 3: the Studio's twelve stock voices), else the kit's
  function vgroups() { var e = engine(); return (e && e.voice_set && st.sets[e.voice_set]) || st.groups; }
  function voiceOpts(cur) {
    var h = '<option value="">' + esc(E("reader.voice.engine")) + "</option>", groups = vgroups();
    groups.forEach(function (g) { h += '<option value="g:' + esc(g.id) + '">' + esc(E("reader.g." + g.id)) + "</option>"; });
    st.voices.forEach(function (v) { h += '<option value="v:' + esc(v.id) + '">' + esc(vlabel(v)) + "</option>"; });
    return { html: h, ok: !cur || cur === "" || /^g:/.test(cur) && groups.some(function (g) { return "g:" + g.id === cur; }) || /^v:/.test(cur) && st.voices.some(function (v) { return "v:" + v.id === cur; }) };
  }
  function setOpts(sel, html, cur) {
    if (sel.dataset.opts !== html) { sel.innerHTML = html; sel.dataset.opts = html; }
    sel.value = cur;
    if (sel.selectedIndex < 0) sel.selectedIndex = 0;
  }
  function voiceDelFace() { var own = !/^v:own-/.test($("rdVoice").value || ""); ["rdVoiceDel", "rdVoiceEdit"].forEach(function (id) { var b = $(id); if (b) b.hidden = own; }); }   // HERESY 2645, 2885: own voices alone
  function paintVoice() {
    var cur = recall("yue2.readerVoice") || "", o = voiceOpts(cur);
    setOpts($("rdVoice"), o.html, o.ok ? cur : "");
    paintMoods();
  }
  // HERESY 3253 (the PLAN's «Живость: 2–3 образца разного настроения на голос»; the mockup of 18.11.2026 approved 20.11: «строим как нарисовано»): a voice's
  // moods. Calm is its own clip, moved and firm a sample each (lab/reader.py voice_mood); a paragraph that opens with [mood:moved] reads from that
  // sample, and the paragraphs after it, until another tag. 2.2.0, behind Engine → Defaults → «DAW: next features»: off, no row and the run says
  // moods: false (the tags taken out, every piece in its voice's own clip)
  var MOODS = ["calm", "moved", "firm"];
  function moodsOn() { return !!(window.ruachDawNext && window.ruachDawNext()); }
  function moodVoice() {
    var v = $("rdVoice") ? $("rdVoice").value || "" : "", id = /^v:/.test(v) ? v.slice(2) : "";
    var it = (st.voices || []).filter(function (x) { return x.id === id; })[0];
    return it && it.kind !== "stock" ? it : null;   // the Studio's stock voices keep no samples of their own
  }
  function paintMoods() {
    var box = $("rdMoods"), row = $("rdMoodRow");
    if (!box) return;
    var v = moodsOn() ? moodVoice() : null, ms = (v && v.moods) || {};
    box.hidden = !v;
    if (!v) { row.innerHTML = ""; return; }
    row.innerHTML = MOODS.map(function (m) {
      var has = m === "calm" || !!ms[m], tag = "[mood:" + m + "]";
      return '<span class="rd-mood' + (has ? " has" : "") + '" data-mood="' + m + '">' +
        '<button type="button" class="btn ghost small rd-mood-tag" data-mood-tag="' + m + '" data-tip="' + esc(fill("reader.mood.tag", { 0: tag })) + '">' + esc(E("reader.mood." + m)) + "</button>" +
        (has ? ib("vol-hi", "", E("reader.mood.play"), E(m === "calm" ? "reader.mood.calm.tip" : "reader.mood.play"), ' data-mood-play="' + m + '"') : "") +
        (m === "calm" ? "" : ib(ms[m] ? "square-pen" : "plus", "", E(ms[m] ? "reader.mood.redo" : "reader.mood.add"), E(ms[m] ? "reader.mood.redo" : "reader.mood.add"), ' data-mood-add="' + m + '"') +
          (ms[m] ? ib("trash-2", "", E("reader.mood.del"), E("reader.mood.del"), ' data-mood-del="' + m + '"') : "")) + "</span>";
    }).join("");
  }
  // the tag at the start of the paragraph the cursor is in (a dialog's line after its speaker's name); a mood tag there already is replaced
  function moodTag(m) {
    var ta = $("rdText"), v = ta.value, c = ta.selectionStart || 0, tag = "[mood:" + m + "] ", at;
    if (st.mode === "dialog" || $("rdSplit").value === "verse") {
      at = c > 0 ? v.lastIndexOf("\n", c - 1) + 1 : 0;
      var nm = st.mode === "dialog" ? /^\s*[^\s:<>|\d[][^:<>|\n]{0,39}?\s*[:：]\s*/.exec(v.slice(at)) : null;
      if (nm) at += nm[0].length;
    } else {
      var re = /\n\s*\n/g, x; at = 0;
      while ((x = re.exec(v)) && x.index + x[0].length <= c) at = x.index + x[0].length;
    }
    var old = /^\s*\[\s*mood\s*:[^\[\]\n]{0,160}\]\s*/i.exec(v.slice(at)), cut = old ? old[0].length : 0;   // 3253b: as long as the lab's MOOD_TAG
    ta.value = v.slice(0, at) + tag + v.slice(at + cut);
    var caret = Math.max(at + tag.length, c - cut + tag.length);
    ta.focus(); ta.setSelectionRange(caret, caret);
    ta.dispatchEvent(new Event("input", { bubbles: true }));
  }
  function moodListen(m, btn) {
    var v = moodVoice();
    if (!v) return;
    if (m === "calm") { listen("v:" + v.id, { id: "mood:calm", dataset: {} }); return; }
    var from = "mood:" + m;
    if (st.audio) { var was = st.audio.from; st.audio.el.pause(); st.audio = null; if (was === from) return; }
    var a = new Audio("/lab/reader/voice-file?id=" + encodeURIComponent(v.id) + "&mood=" + encodeURIComponent(m));
    st.audio = { el: a, from: from };
    a.addEventListener("ended", function () { if (st.audio && st.audio.el === a) st.audio = null; });
    a.play().catch(function () { /* the browser said no: nothing to say */ });
  }
  function moodDel(m) {
    var v = moodVoice();
    if (!v) return;
    var ask = fill("reader.mood.del.ask", { 0: E("reader.mood." + m), 1: v.name });
    (window.HeresyDialog ? window.HeresyDialog.confirm(ask, { ok: E("reader.mood.del"), cancel: E("reader.own.cancel") }) : Promise.resolve(window.confirm(ask))).then(function (yes) {
      if (!yes) return;
      api("/reader/voice-mood", { id: v.id, mood: m, remove: true }).then(function () { toast(fill("reader.mood.del.done", { 0: E("reader.mood." + m), 1: v.name })); return voicesAgain(); })
        .catch(function (x) { toast(x.message, "bad"); });
    });
  }
  // the voice's window in a mood's hand: the clip and its words only (the voice's name, language and profile stay as they are), kept on the word of consent
  function moodOpen(m) {
    var v = moodVoice();
    if (!v || m === "calm") return;
    if (!$("rdOwnBack").hidden) ovlClose("rdOwnBack");
    ownEditEnd();
    OW.mood = { id: v.id, mood: m, name: v.name };
    $("rdOwn").classList.add("is-mood");
    $("rdOwnTitle").textContent = fill("reader.mood.title", { 0: E("reader.mood." + m), 1: v.name });
    $("rdOwnKeep").textContent = E("reader.own.save");
    $("rdOwnText").value = ((v.moods || {})[m] || {}).text || ""; $("rdOwnOk").checked = false; $("rdOwnFile").value = "";
    ownLoad(null); ownCleanSet("off"); ownRuns();
    ovlOpen("rdOwnBack", "rdOwnText");
    ownTimes(); requestAnimationFrame(ownDraw);
    if (!(v.moods || {})[m]) return;
    fetch("/lab/reader/voice-file?id=" + encodeURIComponent(v.id) + "&mood=" + encodeURIComponent(m)).then(function (r) { if (!r.ok) throw new Error("HTTP " + r.status); return r.blob(); }).then(function (b) {
      if (!OW.mood || OW.mood.id !== v.id || OW.mood.mood !== m) return;
      ownLoad(new File([b], v.name + " · " + m + ".wav", { type: "audio/wav" }));
    }).catch(function (e) { toast(e.message, "bad"); });
  }
  function moodEnd() {
    if (!OW.mood) return;
    OW.mood = null;
    $("rdOwn").classList.remove("is-mood");
    $("rdOwnTitle").textContent = E("reader.own.title"); $("rdOwnKeep").textContent = E("reader.own.keep");
    $("rdOwnText").value = ""; $("rdOwnOk").checked = false; $("rdOwnFile").value = ""; ownLoad(null); ownCleanSet("off");
  }
  function moodSave() {
    var md = OW.mood, text = $("rdOwnText").value.trim(), btn = $("rdOwnKeep");
    if (!OW.buf || !$("rdOwnOk").checked) { toast(E("reader.own.clipConsent"), "bad"); return; }
    if (!ownCut()) { toast(E("reader.own.needTrim"), "bad"); return; }
    if (!text) { toast(E("reader.own.needText"), "bad"); $("rdOwnText").focus(); return; }
    var clean = $("rdOwnClean").value;
    btn.disabled = true;
    if (clean !== "off") ownBusy(btn, true, E("reader.own.cleaning"));
    ownWav(OW.buf, OW.a, OW.b).then(function (b64) {
      return api("/reader/voice-mood", { id: md.id, mood: md.mood, text: text, consent: true, audio_b64: b64, ext: "wav", clean: clean });
    }).then(function () {
      toast(fill("reader.mood.kept", { 0: E("reader.mood." + md.mood), 1: md.name }));
      ovlClose("rdOwnBack");
      return voicesAgain();
    }).catch(function (e) { toast(e.message || String(e), "bad"); }).then(function () { ownBusy(btn, false); btn.disabled = false; });
  }
  // a reading of this room as the clip to trim (a phrase this voice read with a tag of the mood, say): its joined take, a book's parts not
  function ownRuns() {
    var sel = $("rdOwnRun"), box = $("rdOwnRunBox");
    if (!sel) return;
    if (box) box.hidden = !moodsOn();                    // 3253b: behind «DAW: next features», as the moods it serves
    if (!moodsOn()) { sel.innerHTML = ""; return; }
    var rs = (st.runs || []).filter(function (r) { return r.status === "done" && !r.book; }).slice(0, 40);
    sel.innerHTML = '<option value="">' + esc(E(rs.length ? "reader.own.fromRun" : "reader.own.fromRun.none")) + "</option>" +
      rs.map(function (r) { return '<option value="' + esc(r.id) + '">' + esc(r.title || r.id) + "</option>"; }).join("");
    sel.value = ""; sel.disabled = !rs.length;
    if (sel._hcPaint) sel._hcPaint();
  }
  function ownFromRun(rid) {
    var r = (st.runs || []).filter(function (x) { return x.id === rid; })[0];
    if (!r || !moodsOn()) return;
    fetch("/lab/reader/file?id=" + encodeURIComponent(rid) + "&f=take.wav").then(function (x) { if (!x.ok) throw new Error("HTTP " + x.status); return x.blob(); }).then(function (b) {
      ownLoad(new File([b], (r.title || rid) + ".wav", { type: "audio/wav" }));
    }).catch(function (e) { toast(e.message, "bad"); });
  }
  function paintEngines() {
    var sel = $("rdEngine"), cur = recall("yue2.readerEngine") || "";
    var h = st.engines.map(function (e) { return '<option value="' + esc(e.id) + '" translate="no">' + esc(e.label) + "</option>"; }).join("");
    setOpts(sel, h, st.engines.some(function (e) { return e.id === cur; }) ? cur : (st.engines[0] || {}).id || "");
    $("rdPro").hidden = !st.engines.some(function (e) { return e.own; });   // HERESY 2374: the Pro tag only beside a private engine
    retiredSay(cur);
  }
  // HERESY 3094 (Viktor 28.11.2026: «Higgs снимай из Студии полностью, и с дисков на Големе»): an engine the Studio took out, still this browser's
  // choice, gives way to the one there is, said once in a toast; the style and the tier kept for it go with it
  var RETIRED = { higgs: "Higgs TTS 3" };
  function retiredSay(cur) {
    if (!RETIRED[cur] || !st.engines.length || st.engines.some(function (e) { return e.id === cur; })) return;
    keep("yue2.readerEngine", $("rdEngine").value);
    keep("yue2.readerStyle." + cur, ""); keep("yue2.readerTier." + cur, "");
    toast(fill("reader.engineRetired", { 0: RETIRED[cur] }), "warn");
  }
  function paintCards() {
    var e = engine(), c = st.cards || { cuda: [], arc: [] }, devs = e ? e.devices : [], h = "";
    if (devs.indexOf("cuda") >= 0) {
      h += '<option value="auto">' + esc(E("reader.card.auto")) + "</option>";
      c.cuda.forEach(function (g) { h += '<option value="' + g.index + '">' + esc(fill("reader.card.gpu", { "#0": g.index, 1: g.name || "" })) + "</option>"; });
    }
    if (devs.indexOf("xpu") >= 0) c.arc.forEach(function (a) { h += '<option value="' + a.index + '">' + esc(fill(a.studio ? "reader.card.arcStudio" : "reader.card.arc", { 0: a.name || "" })) + "</option>"; });
    if (devs.indexOf("cpu") >= 0) h += '<option value="cpu">' + esc(E("reader.card.cpu")) + "</option>";
    var cur = recall("yue2.readerCard") || "auto";
    setOpts($("rdCard"), h, cur);
    paintTiers();
  }
  // HERESY 2263: the quant an engine with tiers reads in, and where; the line says what it would be now and how long this text would take
  function credit(eid) {
    var e = st.engines.filter(function (x) { return x.id === eid; })[0], c = e && e.license && e.license.credit;
    return c ? '<b class="rd-credit" translate="no">' + esc(c) + "</b>" : "";
  }
  function mmss(s) { s = Math.max(0, Math.round(+s || 0)); return Math.floor(s / 60) + ":" + ("0" + (s % 60)).slice(-2); }
  function paintTiers() {
    var e = engine(), ts = (e && e.tiers) || [], box = $("rdTierBox");
    box.hidden = !ts.length;
    if (!ts.length) { $("rdTierSay").hidden = true; return; }
    // HERESY 2435 (Viktor 12.11.2026: «Q8_0 — дефолт»): quality first, Q8_0 wherever it fits, heads the list and is the default
    var h = '<option value="auto-quality">' + esc(E("reader.tier.autoQuality")) + '</option><option value="auto-speed">' + esc(E("reader.tier.autoSpeed")) + "</option>";
    ts.forEach(function (t) {
      if (t.device !== "cuda") return;
      var k = { speed: "reader.tier.speed", quality: "reader.tier.quality", q8: "reader.tier.q8", ram: "reader.tier.ram" }[t.id];   // HERESY 2290: Q8_0 by name
      h += '<option value="' + esc(t.id) + '"' + (t.ready ? "" : " disabled") + gradeAttr(t) + (k ? "" : ' translate="no"') + ">" + esc(k ? fill(k, { 0: t.quant }) : t.quant) + "</option>";   // HERESY 2562: a named tier in the page's language
    });
    var was = recall("yue2.readerTier." + e.id);
    if (was === "auto-speed" && !recall("yue2.readerTierQ8")) { was = ""; keep("yue2.readerTier." + e.id, ""); }   // HERESY 2435: the old default, once
    keep("yue2.readerTierQ8", "1");
    setOpts($("rdTier"), h, was || "auto-quality");
    $("rdTier").disabled = $("rdCard").value === "cpu";
    gradeTier();
    tierLook();
  }
  // HERESY 2300: a graded tier's colour and its word in the tooltip; the select wears the grade of the quant chosen in it
  function gradeAttr(t) { return t && t.grade ? ' class="rd-g-' + esc(t.grade) + '" title="' + esc(E("reader.tier.g." + t.grade)) + '"' : ""; }
  function gradeTier() {
    var sel = $("rdTier"), o = sel.options[sel.selectedIndex], g = o && /rd-g-(\w+)/.exec(o.className || "");
    ["green", "yellow", "red"].forEach(function (x) { sel.classList.toggle("rd-g-" + x, !!g && g[1] === x); });
    sel.setAttribute("data-tip", E("reader.tier.tip") + (g ? "\n\n" + E("reader.tier.g." + g[1]) : ""));
    var box = sel.nextElementSibling;                    // the radio rows standing for the select (heresy-menu.js) carry its tip
    if (box && box.classList.contains("hc-box")) box.setAttribute("data-tip", sel.getAttribute("data-tip"));
    var face = box && box.querySelector(".hc-pick-now");   // HERESY 2562: the picker's face wears the grade
    if (face) ["green", "yellow", "red"].forEach(function (x) { face.classList.toggle("rd-g-" + x, !!g && g[1] === x); });
  }
  var tierT = 0, tierN = 0;
  function tierLook() {
    clearTimeout(tierT);
    tierT = setTimeout(function () {
      var e = engine(), say = $("rdTierSay");
      if (!e || !(e.tiers || []).length || st.absent) { say.hidden = true; return; }
      var n = ++tierN, chars = $("rdText").value.replace(/\[[^\[\]\n]{1,80}\]/g, "").replace(/\s+/g, " ").trim().length;
      api("/reader/tier?engine=" + encodeURIComponent(e.id) + "&ask=" + encodeURIComponent($("rdTier").value || "auto-quality") + "&card=" + encodeURIComponent($("rdCard").value || "auto") +
        "&chars=" + chars).then(function (r) {
        if (n !== tierN) return;
        say.hidden = false;
        say.classList.toggle("is-slow", !!(r.tier && r.tier.device === "cpu") || !!r.wait);
        if (r.error) { say.textContent = tr(r.error); return; }
        if (!r.tier) { say.hidden = true; return; }
        var t = r.tier, where = r.card === "cpu" ? E("reader.tier.cpu") : fill("reader.tier.gpu", { "#0": r.card });
        if (r.wait) { say.textContent = fill("reader.tier.wait", { 0: t.quant, 1: Math.round(t.need_mb / 1024) }); return; }
        var why = r.reason === "shared" ? E("reader.tier.shared") + " " : r.reason === "no-card" ? E("reader.tier.nocard") + " " : r.reason === "no-ram" ? E("reader.tier.noram") + " " : r.card === "cpu" && $("rdCard").value === "cpu" ? E("reader.tier.cpuNote") + " " : "";
        // HERESY 2563 (the UIX audit, item 48): each sentence its own text, looked up whole (the two in one read «Нет job card has 7 GB free now»)
        say.innerHTML = (why ? "<span>" + esc(why.trim()) + "</span> " : "") + "<span>" + esc(fill("reader.tier.line", { 0: t.quant, 1: where, 2: t.rtf, 3: mmss(r.speech_s), 4: mmss(r.expect_s) })) + "</span>" +
          (r.kept ? " · <span>" + esc(E("reader.tier.loaded")) + "</span>" : "");
      }).catch(function () { if (n === tierN) say.hidden = true; });
    }, 350);
  }
  function paintPalette() {
    var e = engine(), t = e && e.tags, box = $("rdPalBody");
    if (!box) return;
    var groups = t && Array.isArray(t.groups) ? t.groups : [];
    $("rdPal").hidden = !groups.length;
    box.innerHTML = groups.map(function (g, gi) {
      var name = E("reader.g." + g.id);
      return '<div class="rd-pal-g"><b>' + esc(name === "reader.g." + g.id ? g.id : name) + "</b>" + (g.items || []).map(function (it) {
        var word = String(it).replace(/_/g, " ");   // HERESY 2566 (the UIX audit, item 50): each tag says what it puts where, in the page's language; the tag stays the model's
        return '<button type="button" class="btn ghost small rd-tag" translate="no" data-g="' + gi + '" data-t="' + esc(it) + '" data-tip="' + esc(tw(g.place === "sentence" ? "reader.tag.tip.sentence" : "reader.tag.tip.inline", { 0: word })) + '">' + esc(word) + "</button>";
      }).join("") + "</div>";
    }).join("");
  }
  function speakers(text) {
    var seen = [];
    String(text || "").split("\n").forEach(function (line) {
      var m = /^\s*([^\s:<>|\d[][^:<>|\n]{0,39}?)\s*[:：]\s*(.*)$/.exec(line);
      var c = m ? m[1].charAt(0) : "";                // a name never starts in lower case (a sentence with a colon is not a speaker)
      if (m && m[1].trim().split(/\s+/).length <= 4 && !(c.toLowerCase() === c && c.toUpperCase() !== c) && seen.indexOf(m[1].trim()) < 0 && seen.length < 16) seen.push(m[1].trim());
    });
    return seen;
  }
  // a new speaker's voice: the timbre groups in turn, a man's and a woman's by turns (the middle register first)
  var MEN = ["male-middle", "male-low", "male-high"], WOMEN = ["female-middle", "female-high", "female-low"];
  function castDefault(k) {
    var has = function (id) { return vgroups().some(function (g) { return g.id === id; }); }, m = MEN.filter(has), w = WOMEN.filter(has);
    var a = k % 2 ? (w.length ? w : m) : (m.length ? m : w);
    return a.length ? "g:" + a[Math.floor(k / 2) % a.length] : "";
  }
  function paintCast() {
    var box = $("rdCast"), text = $("rdText").value, names = speakers(text), first = text.split("\n").filter(function (l) { return l.trim(); })[0] || "";
    var narr = !!first && !speakers(first).length;      // a narrator: lines before the first «Name:» line, read in the voice above
    $("rdCastBox").hidden = st.mode !== "dialog";
    $("rdVoiceBox").hidden = st.mode === "dialog" && !narr;
    if (st.mode !== "dialog") return;
    var key = names.join("\u0001") + "|" + st.voices.length + "|" + vgroups().map(function (g) { return g.centre; }).join(",");
    if (box.dataset.key === key) return;
    box.dataset.key = key;
    if (!names.length) { box.innerHTML = '<span class="rd-none">' + esc(E("reader.speakers.none")) + "</span>"; return; }
    box.innerHTML = names.map(function (n, k) {
      var cur = st.cast[n] != null ? st.cast[n] : castDefault(k), o = voiceOpts(cur);
      return '<div class="rd-spk"><span class="rd-spk-name" translate="no">' + esc(n) + '</span><div class="rd-spk-v"><select data-spk="' + esc(n) + '" data-hc-pick="1" data-cur="' + esc(o.ok ? cur : "") + '">' + o.html + "</select></div>" +
        ib("vol-hi", "", E("reader.listen"), E("reader.listen.tip"), ' data-listen="' + esc(n) + '"') + "</div>";
    }).join("");
    Array.prototype.forEach.call(box.querySelectorAll("select[data-spk]"), function (sel) { sel.value = sel.dataset.cur; if (sel.selectedIndex < 0) sel.selectedIndex = 0; });
  }
  // HERESY 2947 (Viktor's «голос по абзацам прямо в редакторе», the mockup of 18.11 approved «обеими руками и ногами», its variant A: a voice chosen
  // left of the paragraph, the text clean): in a narration read by paragraphs, a small chip left of each paragraph's first line, «as above» by
  // default, and a thin band along the paragraph in its voice's colour; a click picks the voice (the same list as the voice above the text), «as
  // above», or the run's own voice again. Kept with the text by each paragraph's first words (a paragraph added or taken out above keeps the
  // others'); sent as par_voices, one a paragraph, as the lab splits them (lab/reader.py pieces: a blank line, a [split] line)
  var PV_KEY = "yue2.readerParVoices", PV_COLS = ["#d0573c", "#3fa35a", "#4f86d0", "#b06ad0", "#c9971f", "#3fa3a3", "#d04f8a", "#8a8f3f"];
  var pv = { list: null, layer: null, last: null };
  function paras(text) {                                 // [{from, to, head}]: the paragraphs as the lab counts them (a blank line, a [split] anywhere), their lines
    var out = [], cur = null;
    String(text || "").split("\n").forEach(function (l, i) {
      var segs = l.split(/\[\s*split\s*\]/i);
      segs.forEach(function (seg, s) {
        if (s > 0 && cur) { out.push(cur); cur = null; }
        if (!seg.trim()) { if (segs.length === 1 && cur) { out.push(cur); cur = null; } return; }
        if (!cur) cur = { from: i, to: i, head: seg.trim().replace(/\s+/g, " ").slice(0, 48) };
        cur.to = i;
      });
    });
    if (cur) out.push(cur);
    return out;
  }
  function pvOn() { return st.mode === "narration" && $("rdSplit") && $("rdSplit").value !== "verse"; }
  function pvList() {                                    // the voices kept, aligned to the paragraphs now: by place when their number holds, else by first words
    if (pv.list === null) { try { pv.list = JSON.parse(recall(PV_KEY) || "[]"); } catch (e) { pv.list = []; } }
    if (!Array.isArray(pv.list)) pv.list = [];
    var ps = paras($("rdText").value), old = pv.list.map(function (x) { return x && typeof x === "object" ? { head: String(x.head || ""), ref: typeof x.ref === "string" ? x.ref : "" } : { head: "", ref: "" }; }), out;
    if (old.length === ps.length) out = ps.map(function (p, i) { return { head: p.head, ref: old[i].ref }; });
    else {
      var j = 0;
      out = ps.map(function (p) {
        for (var t = j; t < old.length; t++) if (old[t].head === p.head) { j = t + 1; return { head: p.head, ref: old[t].ref }; }
        return { head: p.head, ref: "" };
      });
    }
    pv.list = out;
    return { ps: ps, refs: out.map(function (x) { return x.ref; }) };
  }
  function pvSave() { keep(PV_KEY, pv.list && pv.list.some(function (x) { return x.ref; }) ? JSON.stringify(pv.list) : null); }
  function pvName(ref) {
    if (!ref || ref === "*") return $("rdVoice").selectedOptions[0] ? tr($("rdVoice").selectedOptions[0].textContent) : tr(E("reader.pv.own"));
    if (/^g:/.test(ref)) return tr(E("reader.g." + ref.slice(2)));
    var v = st.voices.filter(function (x) { return "v:" + x.id === ref; })[0];
    return v ? vlabel(v) : ref;
  }
  function pvColour(ref) { if (!ref || ref === "*") return ""; var h = 0; for (var i = 0; i < ref.length; i++) h = (h * 31 + ref.charCodeAt(i)) | 0; return PV_COLS[Math.abs(h) % PV_COLS.length]; }
  function pvSend(text) {                                // the refs for the text as sent (cut to its first minutes: its first paragraphs), none when all are «as above»
    if (!pvOn()) return undefined;
    var refs = pvList().refs, n = paras(text).length;
    refs = refs.slice(0, n);
    return refs.some(Boolean) ? refs : undefined;
  }
  function pvPaint(d) {
    var ta = $("rdText"), wrap = ta && ta.parentNode;
    if (d) pv.last = d;
    d = pv.last;
    var on = !!(wrap && pvOn() && ta.offsetParent);
    ta.classList.toggle("rd-pv-on", on);
    if (!on || !d) { if (pv.layer) pv.layer.innerHTML = ""; return; }
    if (!pv.layer || pv.layer.parentNode !== wrap) {
      pv.layer = document.createElement("div"); pv.layer.className = "rd-pv"; wrap.appendChild(pv.layer);
      pv.layer.addEventListener("click", function (e) { var b = e.target.closest(".rd-pv-chip"); if (b) { e.preventDefault(); pvPick(+b.dataset.pv, b); } });
    }
    var L = pv.layer, x = pvList(), cur = "", html = "", rtl = getComputedStyle(ta).direction === "rtl";
    L.style.top = d.top + "px"; L.style.left = (rtl ? d.left + d.W - 30 : d.left) + "px"; L.style.height = d.H + "px";
    L.classList.toggle("is-rtl", rtl);
    x.ps.forEach(function (p, k) {
      var ref = x.refs[k];
      if (ref) cur = ref === "*" ? "" : ref;
      var y = (d.tops[p.from] || 0) - d.scroll, y2 = (p.to + 1 < d.tops.length ? d.tops[p.to + 1] : (d.tops[p.to] || 0) + d.lh) - d.scroll;   // to its last row, wrapped or not
      if (y2 < 0 || y > d.H) return;
      var col = pvColour(cur), said = fill(ref ? "reader.pv.tip" : "reader.pv.tip.above", { 0: pvName(cur) });
      if (col) html += '<i class="rd-pv-band" style="top:' + y + "px;height:" + (y2 - y) + "px;background:" + col + '"></i>';
      html += '<button type="button" class="rd-pv-chip' + (ref ? " is-own" : "") + '" data-pv="' + k + '" style="top:' + y + "px;" + (col ? "--pvc:" + col : "") + '" aria-label="' + esc(said) + '" data-tip="' + esc(said) + '">' +
        (ref ? "" : "\u21b3") + "</button>";
    });
    L.innerHTML = html;
  }
  function pvPick(k, el) {
    var x = pvList(), now = x.refs[k] || "", r = el.getBoundingClientRect(), set = function (ref) { pv.list[k].ref = ref; pvSave(); pvPaint(); };
    var items = [{ head: tr(E("reader.pv.head")) }, { label: E("reader.pv.above"), checked: now === "", action: function () { set(""); } },
      { label: E("reader.pv.own"), checked: now === "*", action: function () { set("*"); } }, { sep: true }];
    vgroups().forEach(function (g) { var ref = "g:" + g.id; items.push({ label: E("reader.g." + g.id), checked: now === ref, action: function () { set(ref); } }); });
    if (vgroups().length && st.voices.length) items.push({ sep: true });
    st.voices.forEach(function (v) { var ref = "v:" + v.id; items.push({ label: vlabel(v), raw: true, checked: now === ref, action: function () { set(ref); } }); });
    if (window.HeresyMenu) window.HeresyMenu.open(r.right + 4, r.top, items);
  }
  function spkName(s, r) { return /^\u00b6/.test(s) ? "\u00b6 " + ((r && r.voice_labels && r.voice_labels[s]) || s.slice(1)) : s; }   // HERESY 2947: a paragraph's voice by its name
  function castValues() {
    var out = {};
    Array.prototype.forEach.call(document.querySelectorAll("#rdCast select[data-spk]"), function (sel) { out[sel.dataset.spk] = sel.value; });
    return out;
  }
  function paintMode() {
    var m = $("rdMode");
    if (m.value !== st.mode) { m.value = st.mode; m.dispatchEvent(new Event("change", { bubbles: true })); }
    $("rdSplitBox").hidden = st.mode === "dialog";
    $("rdText").placeholder = E(st.mode === "dialog" ? "reader.ph.dialog" : "reader.ph.narration");
    var t = recall("yue2.readerTags." + st.mode);
    $("rdTags").checked = t == null ? st.mode === "dialog" : t === "1";   // his word: tags on for a dialog, plain for a narration
    paintCast();
    count();
    pvPaint();                                           // HERESY 2947: a narration's paragraphs carry their voices, a dialog none
  }
  function count() {
    $("rdCount").textContent = fill("reader.chars", { "#0": $("rdText").value.length });
    // HERESY 2401: about how long it reads (the engine's own pace, Drama 3's frames(): some 14 characters a second, tags and pauses not read)
    var t = $("rdText").value.replace(/\[[^\[\]\n]{1,80}\]/g, "").replace(/\s+/g, " ").trim().length, d = $("rdDur");
    if (d) d.textContent = t > 40 ? fill("reader.dur", { 0: mmss(t / 14) }) : "";
  }
  // HERESY 3571: why it cannot read here now, "" when it can: an engine whose files are not on this machine took the text, queued it and fell on it
  // with words about the card's memory
  function cannotRead() {
    var e = engine(), rd = e && e.ready;
    if (st.absent) return E("reader.absent");
    if (!e) return st.loaded ? E("reader.engine.none") : "";
    if (!(e.missing || []).length && !(rd && typeof rd === "object" && !Object.keys(rd).some(function (k) { return rd[k]; }))) return "";
    return E("reader.setup") + ((e.missing || []).length ? ": " + e.missing.map(function (m) { var id = "reader.miss." + m.id, w = E(id); return w !== id ? w : m.say; }).join("; ") : "");
  }
  function paintGo() {
    var e = engine(), ok = !st.absent && !!e, why = cannotRead(), go = $("rdGo");
    go.disabled = !ok || st.sending;
    go.classList.toggle("is-muted", !!why); go.setAttribute("aria-disabled", why ? "true" : "false");
    go.dataset.tip = why || E("reader.go.tip");
    $("rdSay").textContent = st.absent ? "" : !e && st.loaded ? E("reader.engine.none") : "";
  }
  function paintForm() {
    $("rdOff").hidden = !st.absent;
    if (st.absent) $("rdOff").textContent = E("reader.absent");
    paintEngines(); paintCards(); paintVoice(); paintPalette(); paintEngineExtras(); paintMode(); paintGo(); designForm(); paintWindow();   // HERESY 2698
    var langs = (engine() || {}).langs || [], lsel = $("rdOwnLang");
    setOpts(lsel, langs.map(function (l) { return '<option value="' + esc(l) + '" translate="no">' + esc(l) + "</option>"; }).join(""), recall("yue2.readerOwnLang") || langs[0] || "");
  }

  // ---------------------------------------------------------------- the palette: a tag at the cursor (a sentence's tag at its sentence's start)
  function insertTag(g, item) {
    var e = engine(), t = (e && e.tags) || {}, ta = $("rdText");
    var tag = (t.open || "<|") + (t.form === "bare" ? "" : (g.cat || g.id) + ":") + item + (t.close || "|>") + (g.say && g.say[item] ? g.say[item] : "");
    var v = ta.value, a = tagSpot(ta), b = a, at = a, ins = tag, caret;
    if (g.place === "sentence") {
      var line0 = v.lastIndexOf("\n", a - 1) + 1, head = v.slice(line0, a);
      var nm = st.mode === "dialog" ? /^\s*[^\s:<>|\d[][^:<>|\n]{0,39}?\s*[:：]\s*/.exec(head) : null;
      var base = line0 + (nm ? nm[0].length : 0), seg = v.slice(base, a), re = /[.!?…]+["»”’)\]]*\s+/g, k = -1, x;
      while ((x = re.exec(seg))) k = x.index + x[0].length;
      at = base + (k >= 0 ? k : 0);
      ta.value = v.slice(0, at) + ins + v.slice(at);
      caret = a + ins.length;
    } else {
      if (a > 0 && !/\s/.test(v[a - 1])) ins = " " + ins;                      // a word before it keeps its space
      if (g.say && g.say[item] && v.slice(b) && !/^\s/.test(v.slice(b))) ins += " ";
      ta.value = v.slice(0, a) + ins + v.slice(b);
      caret = a + ins.length;
    }
    ta.focus();
    ta.setSelectionRange(caret, caret);
    if (!$("rdTags").checked) { $("rdTags").checked = true; keep("yue2.readerTags." + st.mode, "1"); }
    ta.dispatchEvent(new Event("input", { bubbles: true }));
  }

  // ---------------------------------------------------------------- HERESY 2889: «[» offers the engine's tags and the voices, as the Musician's lyrics offer theirs
  // (Viktor 15.11.2026: «автодополнение по эмотегам и голосам чтецов прикрути на примере автодополнения музыкальных разметок через набор `[`. И сюда
  // же по автодополнениям с голосами вправо раскрывающийся список самых используемых, разделённый на реальные донорские и синтетику»). A «[»
  // anywhere in the text opens heresy-complete.js's list with this room's provider: Voices first (its side list in the right column: the most used
  // first, by the runs listed, live donors apart from the synthetic; picking one gives it to the speaker of the caret's line in a dialog, else to
  // the reading, and nothing goes into the text), then the engine's tags as the palette writes them ([sad], <|emotion:awe|>), narrowed by what is
  // typed after the «[» (a Russian or Ukrainian layout too). A tag goes in where the «[» was typed; in a dialog, never before a speaker's name
  var AC_SPK = /^\s*([^\s:<>|\d[][^:<>|\n]{0,39}?)\s*[:：]\s*/;
  function acContext(ta) {
    var v = ta.value, c = ta.selectionStart, ls = c > 0 ? v.lastIndexOf("\n", c - 1) + 1 : 0, le = v.indexOf("\n", c);
    var m = /\[([^\[\]\n<>|]{0,40})$/.exec(v.slice(ls, c));
    if (!m) return null;
    var rest = v.slice(c, le < 0 ? v.length : le), nb = rest.search(/[\[\]]/), to = c;
    if (nb >= 0 && rest.charAt(nb) === "]") { if (/\S/.test(rest.slice(0, nb))) return null; to = c + nb + 1; }   // inside a tag closed already: none
    return { from: ls + m.index, q: m[1], to: to, ls: ls };
  }
  function acUse() {                                   // how often each voice read in the runs listed, by the labels they keep
    var n = {};
    st.runs.forEach(function (r) {
      var vl = r.voice_labels || {};
      Object.keys(vl).forEach(function (s) {
        var l = String(vl[s] || "");
        st.voices.forEach(function (v) { if (l === v.name || l.indexOf(v.name + " · ") === 0) n[v.id] = (n[v.id] || 0) + 1; });
      });
    });
    return n;
  }
  function acVoices(q) {
    var use = acUse(), low = String(q || "").trim().toLowerCase(), HC = window.HeresyComplete, fq = HC && HC.fold ? HC.fold(low) : low;
    var hit = st.voices.map(function (v, k) { return { v: v, k: k, n: use[v.id] || 0 }; }).filter(function (x) {
      var nm = String(x.v.name || "").toLowerCase();
      return !low || nm.indexOf(low) >= 0 || nm.indexOf(fq) >= 0;
    });
    var order = function (a, b) { return (b.n - a.n) || (a.k - b.k); };
    return { own: hit.filter(function (x) { return x.v.kind === "own"; }).sort(order).slice(0, 8),
      syn: hit.filter(function (x) { return x.v.kind !== "own"; }).sort(order).slice(0, 8) };
  }
  function acOffer(text, q) {
    var e = engine(), t = (e && e.tags) || {}, HC = window.HeresyComplete, head = HC ? HC.fold(q) : q, out = [], vs = acVoices(q);
    if (vs.own.length + vs.syn.length) out.push({ tag: E("reader.ac.voices"), say: "›", side: true, vs: vs, rank: 0, k: -1 });
    (t.groups || []).forEach(function (g) {
      var gname = E("reader.g." + g.id);
      if (gname === "reader.g." + g.id) gname = g.id;
      (g.items || []).forEach(function (x) {
        var word = String(x).replace(/_/g, " "), r = HC ? HC.rank(word, head) : 1;
        if (!r) return;
        var tag = (t.open || "<|") + (t.form === "bare" ? "" : (g.cat || g.id) + ":") + x + (t.close || "|>");
        out.push({ tag: tag, put: tag + (g.say && g.say[x] ? g.say[x] : ""), say: gname, rank: r, k: out.length,
          about: tw(g.place === "inline" ? "reader.ac.tag.inline" : "reader.ac.tag.sentence", { 0: word }) });
      });
    });
    return out.sort(function (a, b) { return (a.rank - b.rank) || (a.k - b.k); });
  }
  function acFlat(it) { return it.vs.own.concat(it.vs.syn); }
  function acSide(it, j) {
    var row = function (x, i) {
      return '<div class="tc-item tc-side-item' + (i === j ? " is-on" : "") + '" role="option" data-j="' + i + '"><span class="tc-tag" translate="no">' + esc(x.v.name) +
        '</span><span class="tc-say">' + (x.n ? "×" + x.n : "") + "</span></div>";
    };
    var own = it.vs.own, syn = it.vs.syn;
    return '<p class="tc-about-n">' + esc(E("reader.ac.voices.about")) + "</p>" +
      '<div class="tc-side"><div class="tc-side-h">' + esc(E("reader.ac.donors")) + "</div>" +
      (own.length ? own.map(function (x, i) { return row(x, i); }).join("") : '<div class="tc-side-none">' + esc(E("reader.ac.noDonors")) + "</div>") +
      '<div class="tc-side-h">' + esc(E("reader.ac.synth")) + "</div>" + syn.map(function (x, i) { return row(x, own.length + i); }).join("") + "</div>";
  }
  function acPick(it, j, cx, put) {
    var x = acFlat(it)[j];
    if (!x) return;
    var v = x.v, ref = "v:" + v.id, val = $("rdText").value, le = val.indexOf("\n", cx.ls), line = val.slice(cx.ls, le < 0 ? val.length : le);
    var m = st.mode === "dialog" ? AC_SPK.exec(line.slice(0, cx.from - cx.ls) + line.slice(cx.to - cx.ls)) : null, who = m ? m[1].trim() : "";
    put("");
    if (who) { $("rdCast").dataset.key = ""; paintCast(); }   // the cast as the text stands now: its own paint waits 300 ms after the typing
    if (who && castValues()[who] !== undefined) {
      st.cast[who] = ref; keep("yue2.readerCast", JSON.stringify(st.cast));
      $("rdCast").dataset.key = ""; paintCast();
      toast(fill("reader.ac.voice.cast", { 0: who, 1: v.name }));
    } else {
      keep("yue2.readerVoice", ref); paintVoice(); voiceDelFace();
      $("rdVoice").dispatchEvent(new Event("change", { bubbles: true }));
      toast(fill("reader.ac.voice.main", { 0: v.name }));
    }
  }
  function acAccept(it, cx, put) {
    var ta = $("rdText"), v = ta.value, before = cx.from > cx.ls ? v.charAt(cx.from - 1) : "", after = v.charAt(cx.to), s = it.put;
    var lineEnd = v.indexOf("\n", cx.ls), line = v.slice(cx.ls, lineEnd < 0 ? v.length : lineEnd);
    var m = st.mode === "dialog" ? AC_SPK.exec(line.slice(0, cx.from - cx.ls) + line.slice(cx.to - cx.ls)) : null;
    if (m && cx.from - cx.ls < m[0].length) {        // a dialog's line: the tag goes after the speaker's name, never before it
      put("");
      var at = cx.ls + m[0].length, nx = ta.value.charAt(at);
      ta.setSelectionRange(at, at);
      document.execCommand("insertText", false, s + (nx && !/\s/.test(nx) ? " " : ""));
    } else put((before && !/\s/.test(before) ? " " : "") + s + (after && !/\s/.test(after) ? " " : ""));
    if (!$("rdTags").checked) { $("rdTags").checked = true; keep("yue2.readerTags." + st.mode, "1"); }   // as the palette: tags read once put in
  }
  var acProvider = { label: "", tip: "", context: acContext, offer: acOffer, accept: acAccept, side: acSide, pick: acPick,
    sideCount: function (it) { return it && it.vs ? acFlat(it).length : 0; },
    foot: function (it, inSide) { return E(inSide ? "reader.ac.keys.side" : it && it.side ? "reader.ac.keys.voices" : "reader.ac.keys"); } };

  // ---------------------------------------------------------------- listening to a voice's own clip
  function voiceOf(ref) {
    if (/^g:/.test(ref)) { var g = vgroups().filter(function (x) { return "g:" + x.id === ref; })[0]; return g ? g.centre : ""; }
    return /^v:/.test(ref) ? ref.slice(2) : "";
  }
  function listen(ref, btn) {
    var from = btn ? btn.id || btn.dataset.listen || "" : "";
    if (st.audio) { var was = st.audio.from; st.audio.el.pause(); st.audio = null; if (was === from) return; }   // the same button again: stopped
    var id = voiceOf(ref);
    if (!id) return;
    var a = new Audio("/lab/reader/voice-file?id=" + encodeURIComponent(id));
    st.audio = { el: a, from: from };
    a.addEventListener("ended", function () { if (st.audio && st.audio.el === a) st.audio = null; });
    a.play().catch(function () { /* the browser said no: nothing to say */ });
  }

  // ---------------------------------------------------------------- HERESY 2255–2257: the engine's word, the language, the stresses, the style
  var ACUTE = "\u0301", VOW = "аеёиоуыэюяєіїaeiouyαεηιουω";
  function detectLang(t) {
    t = String(t || "");
    if (/[іїєґІЇЄҐ]/.test(t) && !/[ыэъЫЭЪ]/.test(t)) return "uk";
    if (/[ўЎ]/.test(t)) return "be";
    if (/[А-Яа-яЁё]/.test(t)) return "ru";
    if (/[\u0370-\u03ff\u1f00-\u1fff]/.test(t)) return "el";
    if (/[\u0590-\u05ff]/.test(t)) return "he";
    return "en";
  }
  function lang() { var v = $("rdLang").value; return v === "auto" ? detectLang($("rdText").value) : v; }
  function paintWindow() {                               // HERESY 2698: only an engine with a window; 2699: the scene for its dialog
    var b = $("rdWindowBox"), s = $("rdSceneBox");
    if (b) b.hidden = !(engine() && engine().window);
    if (s) s.hidden = !(engine() && engine().scene && st.mode === "dialog");
  }
  function paintGreek() { var b = $("rdGreekBox"); if (b) b.hidden = lang() !== "el"; }   // HERESY 2696: the Greek's choice only for a Greek reading
  function paintEngineExtras() {
    var e = engine(), note = $("rdEngNote"), parts = [];
    if (e && e.license) parts.push((e.license.url ? '<a href="' + esc(e.license.url) + '" target="_blank" rel="noopener" data-tip="' + esc(e.license.terms) + '">' + esc(e.license.name) + "</a>" : esc(e.license.name)) +
      "");   // HERESY 2275 (Viktor 09.11.2026): the engine's credit not on the form, only where a result is (the run's result, the take's editor, its note)
    // HERESY 2564 (the UIX audit, item 47): the engine's first-run words in the (i) of its Quant (of the engine, when it has no quants), in the page's language:
    // the page's own words for an engine it knows (the lab's are English and cut at 400 characters), else the lab's; under the engine only its licence
    var frk = e ? "reader.firstRun." + e.id : "", fr = e ? E(frk) : "", tiered = !!(e && (e.tiers || []).length);
    if (e && fr === frk) fr = e.first_run || "";
    [["rdTierInfo", tiered], ["rdEngInfo", !tiered]].forEach(function (x) { var el = $(x[0]); if (!el) return; el.hidden = !(x[1] && fr); if (x[1] && fr) el.setAttribute("data-tip", fr); });
    note.innerHTML = parts.join("<br>");
    note.hidden = !parts.length;
    var miss = (e && e.missing) || [], su = $("rdSetup"), how = (e && e.setup) || {};   // HERESY 2374: what this machine still lacks, and the way to it
    su.hidden = !miss.length;
    su.innerHTML = miss.length ? "<b>" + esc(E("reader.setup")) + "</b><ul>" + miss.map(function (m) {
      var id = "reader.miss." + m.id, w = E(id);
      return "<li>" + esc(w !== id ? w : m.say) + "</li>"; }).join("") + "</ul><div class=\"rd-actions\">" +
      (how.tier ? '<button type="button" class="btn small rd-ib" id="rdSetupGo" data-tier="' + esc(how.tier) + '" aria-label="' + esc(fill("reader.setup.go", { 0: how.size || "" })) + '" data-tip="' +
        esc(fill("reader.setup.go", { 0: how.size || "" })) + '">' + UI("download") + '<span class="mono" translate="no">' + esc(how.size || "") + "</span></button>" : "") +   // HERESY 2514
      (how.command ? '<span class="rd-say">' + esc(E("reader.setup.or")) + ' <code translate="no">' + esc(how.command) + "</code></span>" : "") + "</div>" : "";
    $("rdTopk").closest(".field").hidden = !!(e && e.top_k === false);   // HERESY 2263: Drama 3 through audio.cpp takes no top-k
    $("rdTopp").closest(".field").hidden = !(e && e.top_p === true);      // HERESY 2921: top-p for the engines that take it
    var sty = e && e.style;
    $("rdStyleBox").hidden = !sty;
    $("rdStyleWrite").hidden = !(sty && sty.kind === "bracket");          // HERESY 2922: a free-form line only (an engine of tags takes its own tags)
    if (sty) {
      $("rdStyle").placeholder = sty.ph || "";
      $("rdStyle").maxLength = sty.max || 160;
      $("rdStyle").value = recall("yue2.readerStyle." + e.id) || "";
    }
  }
  function checkStress() {
    var text = $("rdText").value;
    if (!text.trim()) { toast(E("reader.empty"), "bad"); return; }
    api("/reader/stress", { text: text, lang: $("rdLang").value, engine: $("rdEngine").value, glyphs: $("rdGlyphs").checked }).then(function (r) {
      var box = $("rdCheckOut"), h = '<div class="mono">' + esc(fill("reader.check.sum", { "#0": r.marked || 0, "#1": r.user || 0, "#2": r.own || 0, "#3": (r.homographs || []).length })) + "</div>";
      var nd = /^(zaliznyak|lang-uk) (.+)$/.exec(r.dict || "");   // HERESY 2343: Zaliznyak's or lang-uk's index not open, and why
      if (nd) h += '<div class="rd-run-err">' + esc(fill("reader.check.nodict", { 0: nd[2] })) + "</div>";
      if (r.glyphs) h += '<div class="mono">' + esc(fill("reader.glyphs.sum", { "#0": r.glyphs.hits || 0, 1: E(r.glyphs.source === "user" ? "reader.glyphs.user" : "reader.glyphs.his") })) + "</div>" +
        '<div class="rd-say" translate="no">' + esc(String(r.text || "").slice(0, 600)) + (String(r.text || "").length > 600 ? " …" : "") + "</div>";   // HERESY 2270
      if ((r.homographs || []).length && /drama/i.test($("rdEngine").value || "")) h += '<div class="rd-tier-say">' + esc(E("reader.check.homo.drama")) + "</div>";   // HERESY 2630
      if ((r.homographs || []).length) h += "<div>" + esc(E("reader.check.homo")) + "</div>" + r.homographs.map(function (x) {
        return '<div class="rd-homo"><b translate="no">' + esc(x.word) + "</b>" + x.forms.map(function (f) {
          return '<button type="button" class="btn ghost small" translate="no" data-homo="' + esc(x.word) + '" data-form="' + esc(f) + '">' + esc(f) + "</button>";
        }).join("") + "</div>";
      }).join("");
      box.innerHTML = h; box.hidden = false;
    }).catch(function (e) { toast(e.message, "bad"); });
  }
  // a homograph's form put into the next unmarked place of that word after the cursor (its context decides, so one place at a time)
  function placeHomograph(word, form) {
    var ta = $("rdText"), v = ta.value, from = ta.selectionEnd || 0, re = new RegExp("(^|[^\\p{L}\\u0301])(" + word.replace(/[.*+?^${}()|[\]\\]/g, "\\$&").replace(/е/g, "[её]") + ")(?![\\p{L}\\u0301])", "giu"), m, hit = null, first = null;
    while ((m = re.exec(v))) { var at = m.index + m[1].length; if (!first) first = { at: at, w: m[2] }; if (at >= from) { hit = { at: at, w: m[2] }; break; } }
    hit = hit || first;
    if (!hit) return;
    var put = withCase(hit.w, form);
    ta.value = v.slice(0, hit.at) + put + v.slice(hit.at + hit.w.length);
    ta.focus(); ta.setSelectionRange(hit.at + put.length, hit.at + put.length);
    ta.dispatchEvent(new Event("input", { bubbles: true }));
  }
  function withCase(orig, form) {
    var o = orig.replace(/\u0301/g, ""), out = "", k = 0;
    for (var i = 0; i < form.length; i++) {
      var c = form[i];
      if (c === ACUTE) { out += c; continue; }
      out += o[k] && o[k] !== o[k].toLowerCase() ? c.toUpperCase() : c; k++;
    }
    return out;
  }
  // ---- the user's dictionary of the language in use
  function dictLang() { return lang(); }
  function loadDict() {
    var l = dictLang();
    $("rdDictLang").textContent = l;
    return api("/reader/dict?lang=" + encodeURIComponent(l)).then(function (d) { st.dict = d; paintDict(); }).catch(function () { /* the lab away: the next open says */ });
  }
  function paintDict() {
    var d = st.dict, box = $("rdDictList");
    if (!d) return;
    box.innerHTML = d.words.length ? d.words.map(function (w) {
      return '<div class="rd-dict-item"><span translate="no">' + esc(w.word) + '</span><span translate="no">' + esc(w.form) + '</span><button type="button" class="btn ghost small" data-unword="' + esc(w.word) + '" aria-label="' + esc(E("reader.dict.remove")) + '" data-tip="' + esc(E("reader.dict.remove")) + '">' + (UI("x") || "✕") + "</button></div>";
    }).join("") : '<span class="rd-none">' + esc(E("reader.dict.empty")) + "</span>";
  }
  function dictPut(word, form) {
    return api("/reader/dict", { lang: dictLang(), word: word, form: form }).then(function (d) { st.dict = d; paintDict(); return d; });
  }

  // ---------------------------------------------------------------- a finished take fixed piece by piece
  function fixOpen(id) {
    st.fixSel = -1;
    st.gapEdits = {};                                    // HERESY 2334: the pauses changed by hand, piece -> seconds
    return api("/reader/run?id=" + encodeURIComponent(id)).then(function (r) { st.fix = r; paintFix(); $("rdFix").scrollIntoView({ block: "nearest", behavior: "smooth" }); fixWatch(); })
      .catch(function (e) { toast(e.message, "bad"); });
  }
  function fixWatch() {
    clearTimeout(st.fixTimer);
    if (!st.fix || !st.fix.fixing) return;
    st.fixTimer = setTimeout(function () {
      if (!st.fix) return;
      api("/reader/run?id=" + encodeURIComponent(st.fix.id)).then(function (r) {
        var was = st.fix && st.fix.fixing;
        st.fix = r; paintFix(true);
        if (was && !r.fixing) { window.dispatchEvent(new Event("ruach-catalog")); toast(r.fix_error ? r.fix_error : E("reader.fix.done"), r.fix_error ? "bad" : ""); }
        fixWatch();
      }).catch(function () { fixWatch(); });
    }, 2000);
  }
  function shown(p) { return String(p.text || ""); }
  // HERESY 2335: the tail guard's word on a piece (a tail cut, one said, a tone under the words, a silence inside, a level far off)
  function guardMarks(p) {
    var h = "", t = p.tail;
    if (t && t.cut_done) h += '<span class="rd-mark" data-tip="' + esc(t.kind === "tone" ? fill("reader.tail.tone.tip", { 0: ((t.hz || 0) / 1000).toFixed(1) }) : fill("reader.tail.voice.tip", { 0: (t.s || 0).toFixed(1) })) + '">✂</span>';
    else if (t && t.joined) h += '<span class="rd-mark rd-cer" data-tip="' + esc(fill("reader.tail.joined.tip", { 0: (t.s || 0).toFixed(1) })) + '">≋</span>';
    if (p.tone) h += '<span class="rd-mark rd-cer" data-tip="' + esc(fill("reader.tone.tip", { 0: (p.tone.hz / 1000).toFixed(1), 1: Number(p.tone.from).toFixed(1) })) + '">〰</span>';
    if (p.hole) h += '<span class="rd-mark rd-cer" data-tip="' + esc(fill("reader.hole.tip", { 0: Number(p.hole.s).toFixed(1), 1: Number(p.hole.from).toFixed(1) })) + '">⋯</span>';
    if (p.level_off != null) h += '<span class="rd-mark rd-cer" data-tip="' + esc(fill("reader.level.tip", { 0: (p.level_off > 0 ? "+" : "") + Number(p.level_off).toFixed(1) })) + '">' + (p.level_off > 0 ? "▲" : "▼") + "</span>";
    return h;
  }
  // HERESY 2334: the pause heard after a piece, shaped by hand to the hundredth of a second (a take joined since the pauses came says it)
  function gapRow(p, r) {
    var last = p.i === (r.pieces || []).length - 1, ed = st.gapEdits && st.gapEdits[p.i] != null;
    var v = ed ? st.gapEdits[p.i] : p.after != null ? p.after : p.pause;
    if (v == null || (last && p.pause == null && !ed)) return "";
    return '<div class="rd-gaprow"><span aria-hidden="true">⏸</span><input type="number" class="rd-gap mono" data-gi="' + p.i + '" min="0" max="60" step="0.01" value="' +
      esc(Number(v).toFixed(2)) + '" data-tip="' + esc(E("reader.fix.gap.tip")) + '"' + (r.fixing ? " disabled" : "") + ' /><span translate="no">s</span></div>';
  }
  function gapsAny(r) { return !!(st.gapEdits && Object.keys(st.gapEdits).length && !r.fixing); }
  function paintFix(keepEdit) {
    var box = $("rdFix"), r = st.fix;
    box.hidden = !r;
    if (!r) { box.innerHTML = ""; return; }
    var busy = r.fixing ? '<span class="rd-chip st-running">' + esc(fill("reader.fix.busy", { "#0": (r.fixing.piece || 0) + 1 })) + "</span>" : "";
    var h = '<div class="rd-fix-head"><b translate="no">' + esc(r.title || r.id) + "</b>" + credit(r.engine) + busy +
      '<button type="button" class="btn ghost small icon-only rd-ib" data-fx="undo"' + ((r.fixes || []).length && !r.fixing ? "" : " disabled") + ' aria-label="' + esc(fill("reader.fix.undo", { "#0": (r.fixes || []).length })) +
        '" data-tip="' + esc(E("reader.fix.undo.tip")) + '">' + UI("undo-2") + ((r.fixes || []).length ? '<span class="mono">' + (r.fixes || []).length + "</span>" : "") + "</button>" +   // HERESY 2514
      ib("check", "rdGapsHere", E("reader.fix.gaps"), E("reader.fix.gaps.tip"), ' data-fx="gaps"' + (gapsAny(r) ? "" : " disabled")) +   // HERESY 2334
      ib("copy", "rdGapsCopy", E("reader.fix.gapsCopy"), E("reader.fix.gapsCopy.tip"), ' data-fx="gapsCopy"' + (gapsAny(r) ? "" : " disabled")) +
      ib("x", "", E("reader.fix.close"), E("reader.fix.close"), ' data-fx="close"') + "</div>" +
      '<div class="rd-say">' + esc(E("reader.fix.pick")) + "</div>" +
      '<div class="rd-pieces">' + (r.pieces || []).map(function (p) {
        var nv = (p.versions || []).length;
        return '<div class="rd-piece' + (p.i === st.fixSel ? " is-sel" : "") + '" data-piece="' + p.i + '"><button type="button" class="btn ghost small" data-fx="play" data-i="' + p.i + '" aria-label="' + esc(E("reader.fix.play")) + '" data-tip="' + esc(E("reader.fix.play")) + '">' + (UI("play") || "▶") + "</button>" +
          '<span translate="no">' + (p.speaker ? "<b>" + esc(spkName(p.speaker, r)) + ":</b> " : "") + esc(shown(p)) + "</span>" +
          (p.cer != null && p.cer >= 0.05 ? '<span class="rd-cer mono" data-tip="' + esc(fill("reader.cer.tip", { 0: p.heard || "" })) + '">' + esc((100 * p.cer).toFixed(0)) + " %</span>" : "") +
          '<span class="rd-vs mono">' + guardMarks(p) + (nv > 1 ? "v" + (p.v || 0) + "/" + (nv - 1) : "") + "</span></div>" + gapRow(p, r);   // HERESY 2335
      }).join("") + "</div>";
    var p = (r.pieces || [])[st.fixSel];
    if (p) {
      var cur = keepEdit && $("rdFixText") ? $("rdFixText").value : shown(p), words = cur.match(/[\p{L}\u0301\u0300]+(?:[-'’][\p{L}\u0301\u0300]+)*/gu) || [];
      h += '<label class="field"><span class="label">' + esc(fill("reader.fix.piece", { "#0": p.i + 1 })) + '</span><textarea id="rdFixText" rows="3" spellcheck="false" translate="no">' + esc(cur) + "</textarea></label>" +
        '<div class="rd-words">' + words.map(function (w, k) { return '<button type="button" class="btn ghost small rd-word" translate="no" data-word="' + k + '">' + esc(w) + "</button>"; }).join("") + "</div>" +
        '<div class="rd-vowels" id="rdVowels"></div>' +
        '<label class="check" data-tip="' + esc(E("reader.fix.remember.tip")) + '"><input type="checkbox" id="rdFixRemember" checked /> <span>' + esc(E("reader.fix.remember")) + "</span></label>" +
        '<div class="rd-actions"><button type="button" class="btn small rd-ib rd-reread" data-fx="reread"' + (r.fixing ? " disabled" : "") + ' data-tip="' + esc(E("reader.fix.reread.tip")) + '">' + UI("refresh") + "<span>" + esc(E("reader.fix.reread")) + "</span></button>" +
        // HERESY 3077 (the review): the versions a segment, the one in hand pressed (it was told by a plain .btn among ghosts, and 3077 gave both one look)
        ((p.versions || []).length > 1 ? '<span class="rd-vers" role="group" aria-label="' + esc(E("reader.vers")) + '">' + p.versions.map(function (v) {
          return '<button type="button" class="btn ghost small mono" data-fx="pick" data-v="' + v.v + '" aria-pressed="' + (v.v === (p.v || 0)) + '"' + (r.fixing ? " disabled" : "") + ">v" + v.v + "</button>";
        }).join("") + "</span>" : "") + "</div>";
    }
    box.innerHTML = h;
  }
  // a word's vowels as buttons: the one pressed takes the acute, the word's other acutes go; remembered in the dictionary when asked
  function wordVowels(k) {
    var ta = $("rdFixText"), words = [], re = /[\p{L}\u0301\u0300]+(?:[-'’][\p{L}\u0301\u0300]+)*/gu, m;
    while ((m = re.exec(ta.value))) words.push({ at: m.index, w: m[0] });
    var it = words[k];
    if (!it) return;
    var bare = it.w.replace(/[\u0301\u0300]/g, ""), h = "";
    for (var i = 0; i < bare.length; i++) h += VOW.indexOf(bare[i].toLowerCase()) >= 0 ? '<button type="button" class="btn ghost small" translate="no" data-vk="' + k + '" data-vi="' + i + '">' + esc(bare[i]) + "</button>" : '<span translate="no">' + esc(bare[i]) + "</span>";
    $("rdVowels").innerHTML = h;
  }
  function setStress(k, vi) {
    var ta = $("rdFixText"), words = [], re = /[\p{L}\u0301\u0300]+(?:[-'’][\p{L}\u0301\u0300]+)*/gu, m;
    while ((m = re.exec(ta.value))) words.push({ at: m.index, w: m[0] });
    var it = words[k];
    if (!it) return;
    var bare = it.w.replace(/[\u0301\u0300]/g, ""), form = bare.slice(0, vi + 1) + ACUTE + bare.slice(vi + 1);
    ta.value = ta.value.slice(0, it.at) + form + ta.value.slice(it.at + it.w.length);
    if ($("rdFixRemember").checked) dictPut(bare, form.toLowerCase()).catch(function (e) { toast(e.message, "bad"); });
    paintFix(true);
    wordVowels(k);
  }
  function fixPlay(i) {
    var r = st.fix, p = r && r.pieces[i];
    if (!p || !p.at) return;
    if (st.fixPlay) { st.fixPlay.pause(); var same = st.fixPlay.dataset.i === String(i); st.fixPlay = null; if (same) return; }
    var a = new Audio("/lab/reader/file?id=" + encodeURIComponent(r.id) + "&f=take.wav&n=" + (r.fixes || []).length);
    a.dataset.i = String(i);
    st.fixPlay = a;
    a.addEventListener("loadedmetadata", function () { a.currentTime = p.at[0]; a.play().catch(function () { /* the browser said no */ }); });
    a.addEventListener("timeupdate", function () { if (a.currentTime >= p.at[1]) { a.pause(); if (st.fixPlay === a) st.fixPlay = null; } });
  }
  function fixAct(act, b) {
    var r = st.fix;
    if (!r) return;
    if (act === "close") { st.fix = null; clearTimeout(st.fixTimer); paintFix(); return; }
    if (act === "gaps" || act === "gapsCopy") {          // HERESY 2334: the pauses shaped, in place (Undo takes it back) or into a copy, a child take
      var gaps = st.gapEdits || {};
      if (!Object.keys(gaps).length) return;
      api("/reader/fix-gaps", { id: r.id, gaps: gaps, copy: act === "gapsCopy", ui: (window.RuachI18n && window.RuachI18n.lang ? window.RuachI18n.lang() : "en") }).then(function (d) {
        st.gapEdits = {};
        if (act === "gapsCopy") toast(fill("reader.fix.copied", { 0: d.title || d.take || "" }));
        else st.fix = d;
        paintFix();
        window.dispatchEvent(new Event("ruach-catalog"));
        reload();
      }).catch(function (e) { toast(e.message, "bad"); });
      return;
    }
    if (act === "play") { fixPlay(+b.dataset.i); return; }
    if (act === "undo") { api("/reader/fix-undo", { id: r.id }).then(function (d) { st.fix = d; paintFix(); window.dispatchEvent(new Event("ruach-catalog")); }).catch(function (e) { toast(e.message, "bad"); }); return; }
    if (act === "pick") { api("/reader/fix-pick", { id: r.id, piece: st.fixSel, v: +b.dataset.v }).then(function (d) { st.fix = d; paintFix(); window.dispatchEvent(new Event("ruach-catalog")); }).catch(function (e) { toast(e.message, "bad"); }); return; }
    if (act === "reread") {
      api("/reader/fix", { id: r.id, piece: st.fixSel, text: $("rdFixText").value }).then(function () {
        r.fixing = { status: "queued", piece: st.fixSel }; paintFix(true); fixWatch(); toast(fill("reader.fix.busy", { "#0": st.fixSel + 1 }));
      }).catch(function (e) { toast(e.message, "bad"); });
    }
  }

  // ---------------------------------------------------------------- sending a run
  function num(id) { var v = $(id).value.trim(); return v === "" ? "" : Number(v); }
  // HERESY 2903: the text's first paragraphs up to the length nearest the budget (characters at the engine's pace, tags and pauses not read, as count());
  // a dialog's turns stand a line each, so a text of one block is cut by its lines
  function cutText(text, budget) {
    var paras = text.split(/\n\s*\n/), byLine = paras.length < 2;
    if (byLine) paras = text.split("\n");
    var sum = 0, best = 1, bestD = Infinity;
    for (var k = 0; k < paras.length; k++) {
      sum += paras[k].replace(/\[[^\[\]\n]{1,80}\]/g, "").replace(/\s+/g, " ").trim().length;
      if (Math.abs(sum - budget) < bestD) { bestD = Math.abs(sum - budget); best = k + 1; }
      if (sum > budget) break;
    }
    return { text: paras.slice(0, best).join(byLine ? "\n" : "\n\n").trim(), n: best, of: paras.length };
  }
  window.ruachReaderCut = cutText;                     // for the checks
  window.ruachReaderParas = function (t) { return paras(t); };   // HERESY 2947: the paragraphs as the lab counts them, for the checks
  function send() {
    if (st.sending || st.absent) return;
    if (cannotRead()) { toast(cannotRead(), "bad"); return; }   // HERESY 3571
    // HERESY 2869 (Viktor 19.11.2026: «Каждое прочтение. И автоматом присваиваем версию 1.0, если не выставлена»): a titled reading with no
    // version goes out as version 1.0, the field showing it
    if ($("rdTitle").value.trim() && $("rdTitleVer") && !cleanVer($("rdTitleVer").value).replace(/\.+$/, "")) { $("rdTitleVer").value = "1.0"; $("rdTitleVer").dispatchEvent(new Event("input", { bubbles: true })); }
    // HERESY 2462: the reading's title is its take's name: the names' rule before anything is sent, the cleaned one offered
    var rt = fullTitle();
    if (rt && window.HeresyNames && window.HeresyNames.refusal(rt, { max: 120 })) {
      window.HeresyNames.ask(rt, { max: 120 }).then(function (v) { if (v) { setTitle(v); send(); } });
      return;
    }
    var text = $("rdText").value.trim();
    if (!text) { toast(E("reader.empty"), "bad"); return; }
    var cutMin = +($("rdCut") ? $("rdCut").value : 0) || 0, nVer = Math.max(1, Math.min(4, +($("rdVers") ? $("rdVers").value : 1) || 1));   // HERESY 2903
    if (cutMin) { var cut = cutText(text, cutMin * 60 * 14); text = cut.text; if (cut.n < cut.of) toast(fill("reader.cut.said", { "#0": cutMin, "#1": cut.n, "#2": cut.of })); }
    var C = window.HeresyCollection;
    var body = { mode: st.mode, text: text, engine: $("rdEngine").value, voice: $("rdVoice").value, voices: castValues(), tags: $("rdTags").checked,
      split: $("rdSplit").value, temperature: num("rdTemp"), top_k: num("rdTopk"), hear: $("rdHear").checked, seed: $("rdSeed").value.trim(), gap: num("rdGap"), turn_gap: num("rdTurnGap"),
      top_p: engine() && engine().top_p === true ? num("rdTopp") : undefined,   // HERESY 2921: none for an engine without it (the lab keeps its own)
      card: $("rdCard").value || "auto", title: fullTitle(), workspace: C && C.currentIn ? C.currentIn("reader") : C && C.current ? C.current() : "",
      lang: $("rdLang").value, stress: $("rdStress").checked, style: engine() && engine().style ? $("rdStyle").value.trim() : "" };
    body.moods = moodsOn();                              // HERESY 3253: a paragraph's [mood:…] heeded only with the switch on
    var pvs = pvSend(text);                              // HERESY 2947: a voice for each paragraph, when any is chosen
    if (pvs) body.par_voices = pvs;
    if (lang() === "el") body.greek = $("rdGreek").value === "monotonic" ? "monotonic" : "polytonic";   // HERESY 2696
    body.ui = window.RuachI18n && window.RuachI18n.lang ? window.RuachI18n.lang() : "en";   // HERESY 2860: the take's note in the page's language
    if (engine() && engine().window && $("rdWindow").checked) body.window = true;   // HERESY 2698
    if (engine() && engine().scene && st.mode === "dialog" && $("rdScene").checked) body.scene = true;   // HERESY 2699
    if (engine() && (engine().tiers || []).length) body.tier = $("rdTier").value || "auto-quality";
    body.glyphs = $("rdGlyphs").checked;
    if ($("rdAcutesOff") && $("rdAcutesOff").checked) body.acutes_off = true;   // HERESY 2343: a test only
    st.sending = true; paintGo();
    // HERESY 2319: a reading that would wait long behind the Videographer, the Artist, a training… is asked about first (heresy-waitguard.js); waited
    // for, its hold is bound to the run, so the later music and speech wait behind it until it begins
    var WG = window.HeresyWaitGuard, label = body.title || text.split(/\s+/).slice(0, 8).join(" ");
    fromDoc(body.text).then(function (id) {
      if (id) { body.doc = id; body.doc_scope = SCOPE; }   // HERESY 3571: its takes linked to the document (2487)
      return WG ? WG.ask("reader", { label: label, engine: body.engine, tier: body.tier || "", card: body.card }) : { hold: null };
    }).then(function (g) {
      // HERESY 2903: versions, each a run of its own with its seed in a row (the Seed field's, else a random start), one after another into the queue
      var seeds = [body.seed];
      if (nVer > 1) { var base = /^\d+$/.test(body.seed) ? +body.seed : Math.floor(Math.random() * 2e9); seeds = []; for (var i = 0; i < nVer; i++) seeds.push(String(base + i)); }
      return seeds.reduce(function (p, sd, i) {
        return p.then(function (acc) { return api("/reader/say", Object.assign({}, body, { seed: sd })).then(function (x) { if (i === 0 && g && g.hold) WG.bind(g.hold, x.id); st.watch[x.id] = true; acc.push(x); return acc; }); });
      }, Promise.resolve([])).then(function (rs) {
        var r = rs[0];
        keep(PREV_KEY, ""); paintBack();                 // HERESY 2511
        toast(rs.length > 1 ? fill("reader.sent.vers", { "#0": rs.length, 1: seeds.join(", ") }) : fill("reader.sent", { "#0": r.of }));
        // HERESY 2862; 2869: every reading kept in the Writer: an untitled one under the title the Studio gave it from its text, version 1.0
        keepVersion(body.title || (r.title ? (VER_TAIL.test(r.title) ? r.title : r.title + " v1.0") : ""), body.text, body.style);
        poll(true);
      }, function (e) { if (g && g.hold) WG.drop(g.hold); throw e; });
    }).catch(function (e) { toast(e.message, "bad"); }).then(function () { st.sending = false; paintGo(); });
  }

  // ---------------------------------------------------------------- the runs
  var ST = { queued: "waits", running: E("reader.st.running"), done: "done", failed: "failed", stopped: "stopped" };
  function voiceName(id) {
    if (!id) return E("reader.voice.engine");
    var v = st.voices.filter(function (x) { return x.id === id; })[0];
    return v ? vlabel(v) : id;
  }
  function runHtml(r) {
    var pct = r.of ? Math.min(100, Math.round(100 * (r.done || 0) / r.of)) : 0, vs = r.voices || {};
    var who = Object.keys(vs).filter(function (s) { return s || r.mode === "narration"; }).map(function (s) {
      return (s ? '<span translate="no">' + esc(s) + "</span>: " : "") + "<span>" + esc(voiceName(vs[s])) + "</span>";
    }).join(", ");
    var meta = ["<span>" + esc(E(r.mode === "dialog" ? "reader.dialog" : "reader.narration")) + "</span>", who, '<span translate="no">' + esc(r.engine_label || r.engine || "") + "</span>",
      r.tier ? "<span" + gradeAttr(r.tier) + ' translate="no">' + esc(r.tier.quant) + "</span>" : "",   // HERESY 2300: its grade
      r.where ? "<span>" + esc(r.where) + "</span>" : "", r.seed != null ? "<span>" + esc("seed " + r.seed) + "</span>" : "",   // HERESY 2565: «карта Intel», «сид 7»
      r.fixes ? '<span class="mono">' + esc(fill("reader.fixed", { "#0": r.fixes })) + "</span>" : "",
      r.book && r.book.parts ? "<span>" + esc(fill("reader.book.parts", { "#0": r.book.parts })) + "</span>" : "",   // HERESY 2344: a book, a part of one
      r.book && r.book.k ? "<span>" + esc(fill("reader.book.part", { "#0": r.book.k, "#1": r.book.of })) + "</span>" : ""].filter(Boolean).join(" · ");
    // HERESY 2511 (Viktor 12.11.2026: «По примеру с паспортами YuE2 семплов в карточки семплов Чтеца тоже добавь использование снова, регенерацию,
    // взять за базу»): one row of icons, in the order of the Musician's hand: Play, Regenerate, Reuse, Voice and settings, Fix, Whisper, the Library, ⋯
    var own = Object.keys(r.voice_labels || {}).some(function (k) { return r.voice_labels[k] === "the engine's own voice"; });
    var acts = live(r) ? ib("stop-circle", "", E("reader.stop"), E("reader.stop"), ' data-act="stop"') :
      r.take ? ib("play", "", E("reader.play"), E("reader.play.tip"), ' data-act="play"') +
        ib("refresh", "", E("reader.again"), E("reader.again.tip") + (own ? " " + E("reader.again.own") : ""), ' data-act="again"') +
        ib("to-left", "", E("reader.reuse"), E("reader.reuse.tip"), ' data-act="reuse"') +
        ib("sliders-horizontal", "", E("reader.base"), E("reader.base.tip"), ' data-act="base"') +
        ib("wrench", "", E("reader.fix"), E("reader.fix.tip"), ' data-act="fix"') +
        ib("spell-check", "", E(checking[r.take] ? "reader.wcheck.running" : "reader.wcheck"), E("reader.wcheck.tip"), ' data-act="check"' + (checking[r.take] ? " disabled" : "")).replace("rd-ib", checking[r.take] ? "rd-ib is-spin" : "rd-ib") +   // HERESY 2434
        ib("library", "", E("reader.reveal"), E("reader.reveal"), ' data-act="reveal"') +
        ib("ellipsis", "", E("reader.menu"), E("reader.menu"), ' data-act="more" aria-haspopup="menu"') : "";
    var open = st.openRun === r.id;   // HERESY 2381: the one card open, the others shut to one height
    return '<article class="rd-run ' + (open ? "is-open" : "is-shut") + '" data-id="' + esc(r.id) + '" data-status="' + esc(r.status) + '"' + (r.take ? ' data-take="' + esc(r.take) + '"' : "") + ">" +
      '<div class="rd-run-head" role="button" tabindex="0" aria-expanded="' + (open ? "true" : "false") + '"><span class="rd-run-title" translate="no">' + esc(r.title || r.id) + "</span>" +
      (r.status === "done" && r.take ? ib("play", "", E("reader.play"), E("reader.play.tip"), ' data-act="play" tabindex="-1"').replace("rd-ib", "rd-ib rd-run-play") : "") +   // HERESY 2511: heard from a shut card
      '<span class="rd-chip st-' + esc(r.status) + '">' + esc(ST[r.status] || r.status) + '</span><span class="rd-run-chev" aria-hidden="true">' + (UI("chevron-down") || "\u25be") + "</span></div>" +
      '<div class="rd-run-meta">' + meta + "</div>" +
      (live(r) ? '<div class="rd-bar"><i style="width:' + pct + '%"></i></div><div class="rd-run-meta mono"><span>' + esc(fill("reader.of", { "#0": r.done || 0, "#1": r.of || 0 })) + "</span>" +
        (r.waiting ? ' · <span translate="no">' + esc(r.waiting) + "</span>" : "") +
        (r.status === "running" && r.expect && r.elapsed != null ? " · <span>" + esc(fill("reader.tier.left", { 0: mmss(r.expect - r.elapsed) })) + "</span>" : "") + "</div>" : "") +
      (r.status === "done" && r.seconds ? '<div class="rd-run-meta mono"><span translate="no">' + esc(Math.floor(r.seconds / 60) + ":" + ("0" + Math.round(r.seconds % 60)).slice(-2)) + "</span> · <span>" + esc(E("reader.never")) + "</span>" +
        (r.tier && r.gen_s && r.seconds ? " · <span>" + esc(fill("reader.tier.measured", { 0: (r.gen_s / r.seconds).toFixed(2) })) + "</span>" : "") +
        (r.cer != null ? " · <span>" + esc(fill("reader.heard", { 0: (100 * r.cer).toFixed(1) })) + "</span>" + (r.rereads ? " · <span>" + esc(fill("reader.reread", { "#0": r.rereads })) + "</span>" : "") :
          r.hear_error ? ' · <span class="rd-cer" data-tip="' + esc(r.hear_error) + '">' + esc(E("reader.notheard")) + "</span>" :
          r.hear === false ? ' · <span class="rd-cer">' + esc(E("reader.earOff")) + "</span>" : "") +   // HERESY 2434: the ear off said, never a clean take by silence
        (r.check ? " · " + checkHtml(r.check) : "") +
        (r.lufs != null ? ' · <span translate="no">' + esc(r.lufs.toFixed(1)) + " LUFS</span>" : "") + (credit(r.engine) ? " · " + credit(r.engine) : "") + "</div>" : "") +   // HERESY 2275: the credit on the result
      (r.status === "done" && r.reread_why && r.reread_why.length ? r.reread_why.map(whyHtml).join("") : "") +   // HERESY 2295: which pieces were read again and why
      (r.status === "done" && (r.tails || r.tones || r.holes || r.level_off || r.tail_error) ? '<div class="rd-run-meta mono">' +   // HERESY 2335: the tail guard
        [r.tails ? "<span>" + esc(fill("reader.guard.tails", { "#0": r.tails })) + "</span>" : "", (r.tones || 0) + (r.holes || 0) + (r.level_off || 0) ? "<span>" + esc(fill("reader.guard.listen", { "#0": (r.tones || 0) + (r.holes || 0) + (r.level_off || 0) })) + "</span>" : "",
          r.tail_error ? '<span class="rd-cer" data-tip="' + esc(r.tail_error) + '">' + esc(E("reader.guard.failed")) + "</span>" : ""].filter(Boolean).join(" · ") + "</div>" : "") +
      (r.error ? '<div class="rd-run-err" translate="no">' + esc(r.error) + "</div>" : "") +
      (acts ? '<div class="rd-run-acts">' + acts + "</div>" : "") + marks(r) + "</article>";
  }
  function whyHtml(x) {   // HERESY 2295: «piece 1: inserted “пуво” at 0:11.2 · kept reading 2 of 3», the time in the take
    var parts = (x.why || []).map(function (w) {
      var key = w.kind === "swapped" ? "reader.why.swapped" : w.kind === "dropped" ? "reader.why.dropped" : "reader.why.inserted";
      var at = w.at != null ? " " + tr(fill("reader.why.at", { 0: Math.floor(w.at / 60) + ":" + ("0" + (w.at % 60).toFixed(1)).slice(-4) })) : "";
      return esc(tw(key, { 0: w.word || "", 1: w.heard || "" }) + at);
    });
    // HERESY 2566 (the UIX audit, item 46): the line in the page's language; the words as Whisper heard them never looked up (the line stays translate=no)
    if (!parts.length && x.cer != null) parts = [esc(tr(fill("reader.why.letters", { 0: (100 * x.cer).toFixed(0) })))];
    return '<div class="rd-run-meta mono" translate="no">' + esc(tr(fill("reader.why.piece", { "#0": x.piece }))) + ": " + parts.join(", ") + " · " +
      esc(tr(fill("reader.why.kept", { "#0": x.kept, "#1": x.reads }))) + "</div>";
  }
  // HERESY 2882: a finished card carries its take's marks as the Musician's mini cards do (like, on fire, a gem, the reaction, dislike, the star,
  // the shield, the note), drawn by the Librarian (HeresyCollection.cardExtras) once it knows the take; shut or open, always in sight
  function marks(r) {
    var HC = window.HeresyCollection;
    return r.status === "done" && r.take && HC && HC.cardExtras ? HC.cardExtras(r.take) : "";
  }
  function paintRuns() {
    var box = $("rdRuns");
    if (!box) return;
    // HERESY 2401: how many read and how many failed, said in the head; the failed and stopped ones shown on the user's word (on by default)
    var bad = st.runs.filter(function (r) { return r.status === "failed" || r.status === "stopped"; }).length, all = recall("yue2.readerRunsFailed") !== "0";
    var shownRuns = all ? st.runs : st.runs.filter(function (r) { return r.status !== "failed" && r.status !== "stopped"; });
    if ($("rdRunsN")) $("rdRunsN").textContent = st.runs.length ? fill("reader.runs.count", { "#0": st.runs.length - bad, "#1": bad }) : "";
    if ($("rdUnfoldCount")) $("rdUnfoldCount").textContent = st.runs.length ? String(st.runs.length - bad) : "";   // HERESY 2882: the folded strip's count
    if ($("rdRunsFailed")) $("rdRunsFailed").setAttribute("aria-pressed", all ? "true" : "false");   // HERESY 2514
    var b = $("rdBreath");
    if (b) b.classList.toggle("is-live", st.runs.some(live));   // the breath line breathes while a run reads
    var h = shownRuns.length ? shownRuns.map(runHtml).join("") : '<span class="rd-none">' + esc(E("reader.runs.none")) + "</span>";
    if (box.dataset.html !== h) { box.innerHTML = h; box.dataset.html = h; }
  }
  function landed(before, now) {
    var was = {};
    before.forEach(function (r) { was[r.id] = r.status; });
    now.forEach(function (r) {
      if (live(r)) st.watch[r.id] = true;
      if (r.status === "done" && r.take && st.watch[r.id] && was[r.id] !== "done") {
        delete st.watch[r.id];
        window.dispatchEvent(new Event("ruach-catalog"));   // the Library reads its takes again
        toast(fill("reader.landed", { 0: r.title || r.take }));
      } else if (!live(r)) delete st.watch[r.id];
    });
    var here = {};                                    // HERESY 3463 (the audit of 17.12.2026): a run gone from the list is no more watched (polled for ever)
    now.forEach(function (r) { here[r.id] = true; });
    Object.keys(st.watch).forEach(function (id) { if (!here[id]) delete st.watch[id]; });
  }
  function poll(now) {
    clearTimeout(st.timer);
    var open = document.body.dataset.tab === "read";
    if (!open && !Object.keys(st.watch).length && !now) return;
    api("/reader/runs").then(function (d) {
      var before = st.runs;
      st.runs = d.runs || [];
      landed(before, st.runs);
      paintRuns();
    }).catch(function () { /* the lab away a moment: the next look says */ }).then(function () {
      var anyLive = st.runs.some(live) || Object.keys(st.watch).length;
      if (anyLive || document.body.dataset.tab === "read") st.timer = setTimeout(poll, anyLive ? 2000 : 12000);
    });
  }
  function reload() {
    return Promise.all([api("/reader/engines"), api("/reader/voices"), api("/reader/cards")]).then(function (r) {
      st.absent = false; st.loaded = true;
      st.engines = r[0].engines || []; st.voices = r[1].voices || []; st.groups = r[1].groups || []; st.sets = r[1].sets || {}; st.cards = r[2] || null;
      paintForm();
      poll();
    }).catch(function (e) {
      st.absent = e.status === 404; st.loaded = true;
      paintForm();
      if (!st.absent) toast(e.message, "bad");
    });
  }

  // ---------------------------------------------------------------- HERESY 2269: a recording into a script (Whisper, then the Writer's model)
  var trOpen = null, trTimer = 0, TR_CHUNK = 6000;
  var TR_ST = { queued: "reader.tr.queuedSt", running: "reader.tr.hearing", done: "reader.tr.heard", failed: "reader.tr.failed", stopped: "reader.tr.failed" };
  function trList() {
    clearTimeout(trTimer);
    return api("/reader/transcripts").then(function (d) {
      var rows = d.transcripts || [];
      $("rdTrList").innerHTML = rows.length ? rows.map(function (t) {
        var stw = t.status === "stopped" ? "Stopped" : t.status === "done" && t.script ? E("reader.tr.scripted") : E(TR_ST[t.status] || "reader.tr.failed");
        var left = t.status === "running" && t.expect && t.elapsed != null ? " · " + fill("reader.tier.left", { 0: mmss(t.expect - t.elapsed) }) : "";
        return '<div class="rd-tr-row" data-tr="' + esc(t.id) + '"><span class="rd-tr-name" translate="no">' + esc(t.name) + "</span>" +
          '<span class="mono">' + (t.seconds ? mmss(t.seconds) : "") + "</span><span>" + esc(stw + left) + "</span>" +
          (t.status === "done" ? ib("eye", "", E("reader.tr.open"), E("reader.tr.open"), ' data-tr-act="open"') : "") +   // HERESY 2514
          (t.status !== "running" && t.status !== "queued" ? ib("trash", "", E("reader.tr.remove"), E("reader.tr.remove"), ' data-tr-act="remove"') : "") +
          (t.error ? '<span class="rd-run-err" translate="no">' + esc(t.error) + "</span>" : "") + "</div>";
      }).join("") : '<span class="rd-none">' + esc(E("reader.tr.none")) + "</span>";
      if ($("rdTr").open && rows.some(function (t) { return t.status === "running" || t.status === "queued"; })) trTimer = setTimeout(trList, 3000);
    }).catch(function () { /* the lab away a moment */ });
  }
  // HERESY 2955 (a tester's Windows report of 23.11.2026, the class of controls turned off for a model that is not here): the transcription is
  // Whisper's, the lab's own; where the lab says it is not here, the file picker and the button are off and look off, and the line under them says
  // so with its way to Engine → Models (heresy-weights.js)
  function trWhisper() { return !window.HeresyWeights || !window.HeresyWeights.has || window.HeresyWeights.has("whisper"); }
  function trPacks() {
    if (!$("rdTrFile")) return;
    var no = !trWhisper();
    $("rdTrFile").disabled = no;
    if (!$("rdTrGo").dataset.busy) $("rdTrGo").disabled = no;
    if (window.HeresyWeights && window.HeresyWeights.packSay) window.HeresyWeights.packSay($("rdTrMiss"), no ? E("reader.tr.noWhisper") : "", "whisper");
  }
  window.addEventListener("ruach-packs", trPacks);
  function trSend() {
    var f = $("rdTrFile").files && $("rdTrFile").files[0];
    if (!f) { toast(E("reader.tr.need"), "bad"); return; }
    $("rdTrGo").disabled = true;
    $("rdTrGo").dataset.busy = "1";
    fetch("/lab/reader/transcribe?file=" + encodeURIComponent(f.name) + "&lang=" + encodeURIComponent($("rdTrLang").value), { method: "POST", body: f })
      .then(function (r) { return r.json().catch(function () { return {}; }).then(function (b) { if (!r.ok && r.status !== 202) throw new Error(b.error || ("HTTP " + r.status)); return b; }); })
      .then(function () { $("rdTrFile").value = ""; toast(fill("reader.tr.queued", { 0: f.name })); return trList(); })
      .catch(function (e) { toast(e.message, "bad"); })
      .then(function () { delete $("rdTrGo").dataset.busy; $("rdTrGo").disabled = !trWhisper(); });   // HERESY 2955
  }
  function trShow(id) {
    api("/reader/transcript?id=" + encodeURIComponent(id)).then(function (t) {
      trOpen = t;
      $("rdTrOut").hidden = false;
      $("rdTrText").value = t.script || t.text || "";
      $("rdTrSay").textContent = t.script ? E("reader.tr.isScript") : fill("reader.tr.isRaw", { "#0": t.words || 0 });
    }).catch(function (e) { toast(e.message, "bad"); });
  }
  function trChunks(text) {                              // the transcript in parts at its paragraphs, each small enough for any host's window
    var out = [], cur = "";
    text.split(/\n\s*\n/).forEach(function (p) {
      if (cur && cur.length + p.length + 2 > TR_CHUNK) { out.push(cur); cur = ""; }
      cur += (cur ? "\n\n" : "") + p;
    });
    if (cur) out.push(cur);
    return out;
  }
  function trPrompt(e, mode) {
    var t = (e && e.tags) || {}, tags = [];
    (t.groups || []).forEach(function (g) { (g.items || []).forEach(function (x) { tags.push((t.open || "[") + (t.form === "bare" ? "" : (g.cat || g.id) + ":") + x + (t.close || "]")); }); });
    return "You turn a raw speech transcript (Whisper's words, a new paragraph at each pause) into a script that a text-to-speech reader will read aloud. " +
      "Keep every word the speaker said and its order, in the transcript's own language: never summarize, shorten, add, explain or translate. Fix only what speech recognition clearly misheard, the punctuation and the capital letters; " +
      // HERESY 2376 (the advice took on his word of 11.11): every word for texts and Scripture; as in proofreading for streams
      (mode === "proof"
        ? "Edit it as a proofreader edits a talk for print: drop filler sounds and filler words (um, uh, э-э, ну, вот, как бы, значит, так сказать, типа, you know, like, I mean, і, ну от), stutters, words said twice by accident and false starts, and keep every other word in its order, never changing what is said; "
        : "Keep every word, filler words and repeats too: drop only the sounds that are no words (um, uh, э-э, м-м); ") +
      "keep every accent mark as it is. " +
      "When more than one voice clearly speaks (a question and its answer, an interview, a talk with the audience), write one turn a line as «Name: words», the name as the transcript gives it, else Speaker 1, Speaker 2; when one voice speaks, plain paragraphs, never a name. " +
      (tags.length ? "Where the tone is plain from the words, you may begin a sentence with one of these tags, and only these: " + tags.join(" ") + ". " : "") +
      "Return the script only: no title, no comments, no notes about what you changed.";
  }
  // HERESY 2694 (the plan after 2.0.8, the Writer's «Подсказчик тегов эмоций на модели Писателя для Чтеца», the room's rest of 07.11.2026): the
  // Writer's model puts this engine's own tags into the text (the selection, else the whole), a tone where the words make it plain or where it
  // changes, a sound where the words say it ([sighs] where someone sighs: Viktor's ear on «глубоко вздохнул» 12.11, «Он реально вздохнул здесь!»).
  // Its answer is taken only when it added tags of the engine and changed nothing else, word for word and tag for tag; the tags then go into the
  // text as it is written (its spaces, its lines); a part whose words the model changed is kept as it was, and said. Ctrl+Z takes it back
  function tagKey(s) { var m = /^(\[|<\|)\s*([\s\S]*?)\s*(\]|\|>)$/.exec(String(s)); return m ? m[1] + m[2].toLowerCase().replace(/\s+/g, " ") + m[3] : String(s).toLowerCase(); }
  function tagVocab(e) {
    var t = (e && e.tags) || {}, v = {};
    (t.groups || []).forEach(function (g) {
      (g.items || []).forEach(function (x) { var tag = (t.open || "[") + (t.form === "bare" ? "" : (g.cat || g.id) + ":") + x + (t.close || "]"); v[tagKey(tag)] = { tag: tag, place: g.place || "sentence" }; });
    });
    return v;
  }
  function tagToks(s) {                                  // a text's tags and words with where each starts; the space between them is not kept
    var out = [], re = /\[[^\[\]\n]{1,80}\]|<\|[^|\n]{1,80}\|>/g, last = 0, m;
    function words(a, b) { var w = /\S+/g, x, seg = s.slice(a, b); while ((x = w.exec(seg))) out.push({ t: x[0], at: a + x.index, tag: false }); }
    while ((m = re.exec(s))) { words(last, m.index); out.push({ t: m[0], at: m.index, tag: true }); last = m.index + m[0].length; }
    words(last, s.length);
    return out;
  }
  // the answer's added tags put into the original as it is written, or null when the answer changed, dropped or moved anything else
  function tagGraft(orig, ans, vocab, dialog) {
    var O = tagToks(orig), A = tagToks(ans), i = 0, adds = [];
    for (var j = 0; j < A.length; j++) {
      if (i < O.length && A[j].t === O[i].t) { i++; continue; }
      var v = A[j].tag ? vocab[tagKey(A[j].t)] : null;
      if (!v) return null;
      adds.push({ at: i, tag: v.tag });
    }
    if (i < O.length) return null;
    if (dialog) adds.forEach(function (a) {             // a tag before a speaker's name goes after it: «Name: [sad] words»
      if (a.at >= O.length || !/(^|\n)[ \t]*$/.test(orig.slice(0, O[a.at].at))) return;
      for (var n = a.at; n < Math.min(O.length, a.at + 3); n++) if (/[:：]$/.test(O[n].t)) { a.at = n + 1; return; }
    });
    adds.sort(function (x, y) { return x.at - y.at; });
    var out = "", pos = 0;
    adds.forEach(function (a) {
      var at = a.at < O.length ? O[a.at].at : orig.length;
      out += orig.slice(pos, at) + (a.at < O.length ? a.tag + " " : (/\s$/.test(orig.slice(0, at)) ? "" : " ") + a.tag);
      pos = at;
    });
    return { text: out + orig.slice(pos), n: adds.length };
  }
  function tagPrompt(e, dialog) {
    var t = (e && e.tags) || {}, sent = [], inl = [];
    (t.groups || []).forEach(function (g) {
      (g.items || []).forEach(function (x) { (g.place === "inline" ? inl : sent).push((t.open || "[") + (t.form === "bare" ? "" : (g.cat || g.id) + ":") + x + (t.close || "]")); });
    });
    return "You mark a text for a text-to-speech reader with the reader's own tags, and you change nothing else. " +
      "Copy the text exactly: every word, every punctuation mark, every accent mark, every line break and every tag already in it, in the same order; never add, drop, fix, translate or reorder a word. " +
      "Your only change: insert tags from these lists, written exactly as listed. " +
      (sent.length ? "Tags of tone and manner, each at the start of a sentence: " + sent.join(" ") + ". " : "") +
      (inl.length ? "Tags of a sound or a pause, right where it happens: " + inl.join(" ") + ". " : "") +
      "Put a tone tag only where the words make the feeling plain or where it changes, and leave the sentences after it untagged while the tone holds: most sentences carry none. " +
      "Where the words say that someone sighs, laughs, cries or hums, put the matching sound tag right there. " +
      (dialog ? "Each line begins with the speaker's name and a colon: keep it first, and put a tag after the colon, never before the name. " : "") +
      "Return the text only, with the tags in it: no title, no comments, no notes.";
  }
  function tagSuggest() {
    var ta = $("rdText"), e = engine(), vocab = tagVocab(e), dialog = st.mode === "dialog";
    if (typeof window.HeresyWriterAsk !== "function") { toast(E("reader.tr.noWriter"), "bad"); return; }
    if (!Object.keys(vocab).length) { toast(E("reader.tagSuggest.none"), "bad"); return; }
    var a = ta.selectionStart || 0, b = ta.selectionEnd || 0;
    if (b <= a) { a = 0; b = ta.value.length; }
    var whole = ta.value, part = whole.slice(a, b);
    if (!part.trim()) return;
    var bits = part.split(/(\n[ \t]*\n\s*)/), chunks = [], cur = null;   // paragraphs in parts, each part's own separator kept as written
    for (var k = 0; k < bits.length; k += 2) {
      if (cur && cur.text.length + bits[k].length > TR_CHUNK) { chunks.push(cur); cur = null; }
      if (!cur) cur = { text: "", tail: "" };
      cur.text += cur.tail + bits[k]; cur.tail = bits[k + 1] || "";
    }
    if (cur) chunks.push(cur);
    var btn = $("rdTagSuggest"), out = [], n = 0, added = 0, kept = 0, sys = tagPrompt(e, dialog);
    btn.disabled = true;
    toast(fill("reader.tagSuggest.asking", { "#0": chunks.length }));
    (function next() {
      if (n >= chunks.length) {
        btn.disabled = false;
        if (ta.value !== whole) { toast(E("reader.tagSuggest.moved"), "bad"); return; }   // edited while the model wrote: nothing put in
        if (added) {
          var text = out.map(function (c, x) { return c + chunks[x].tail; }).join(""), done = false;
          ta.focus();
          ta.setSelectionRange(a, b);
          try { done = document.execCommand("insertText", false, text) && ta.value === whole.slice(0, a) + text + whole.slice(b); } catch (x) { done = false; }
          if (!done) ta.value = whole.slice(0, a) + text + whole.slice(b);   // no undo step where the browser gives none
          ta.dispatchEvent(new Event("input", { bubbles: true }));
          if (!$("rdTags").checked) { $("rdTags").checked = true; keep("yue2.readerTags." + st.mode, "1"); }
        }
        toast(fill("reader.tagSuggest.done", { "#0": added, "#1": chunks.length }) + (kept ? " · " + fill("reader.tagSuggest.kept", { "#0": kept }) : ""), kept && !added ? "bad" : "");
        return;
      }
      var c = chunks[n];
      if (!c.text.trim()) { out.push(c.text); n++; next(); return; }
      window.HeresyWriterAsk([{ role: "system", content: sys }, { role: "user", content: c.text }], Math.min(16384, Math.round(c.text.length * 1.5) + 512), 0.3,
        "the Narrator's tags, part " + (n + 1) + " of " + chunks.length).then(function (r) {
        var ans = (r && typeof r.text === "string" ? r.text : ((((r && r.choices) || [])[0] || {}).message || {}).content) || "";
        ans = String(ans).replace(/<think>[\s\S]*?<\/think>/g, "").trim();
        var g = ans ? tagGraft(c.text, ans, vocab, dialog) : null;
        if (g) { out.push(g.text); added += g.n; } else { out.push(c.text); kept++; }
        n++; next();
      }).catch(function (x) { btn.disabled = false; toast(x.message || String(x), "bad"); });
    })();
  }
  window.HeresyReaderTags = { graft: tagGraft, vocab: tagVocab, prompt: tagPrompt, toks: tagToks };
  function trClean() {
    var raw = $("rdTrText").value.trim();
    if (!raw) return;
    if (typeof window.HeresyWriterAsk !== "function") { toast(E("reader.tr.noWriter"), "bad"); return; }
    var mode = $("rdTrMode").value === "proof" ? "proof" : "every";   // HERESY 2376
    var parts = trChunks(raw), out = [], k = 0, sys = trPrompt(engine(), mode);
    $("rdTrClean").disabled = true;
    var fail = function (x) { $("rdTrClean").disabled = false; $("rdTrSay").textContent = ""; toast(x.message || String(x), "bad"); };
    (function next() {
      if (k >= parts.length) {
        var script = out.join("\n\n");
        $("rdTrText").value = script; $("rdTrClean").disabled = false; $("rdTrSay").textContent = E("reader.tr.isScript");
        if (trOpen) api("/reader/transcript-script", { id: trOpen.id, script: script, mode: mode }).then(trList).catch(function (x) { toast(x.message, "bad"); });
        return;
      }
      $("rdTrSay").textContent = fill("reader.tr.cleaning", { "#0": k + 1, "#1": parts.length });
      window.HeresyWriterAsk([{ role: "system", content: sys }, { role: "user", content: parts[k] }], Math.min(16384, Math.round(parts[k].length * 1.2) + 512), 0.2,
        "the Narrator's transcript, part " + (k + 1) + " of " + parts.length).then(function (r) {
        // HERESY 2468 (the audit of 12.11.2026, 3.6): HeresyWriterAsk answers {text, model, cut}; reading choices[0] here made every cleanup «empty»
        var c = (r && typeof r.text === "string" ? r.text : ((((r && r.choices) || [])[0] || {}).message || {}).content) || "";
        c = String(c).replace(/<think>[\s\S]*?<\/think>/g, "").trim();
        if (!c) throw new Error(E("reader.tr.empty"));
        out.push(c); k++; next();
      }).catch(fail);
    })();
  }
  // HERESY 2344 (the plan of 08.11.2026: «кнопка «Писатель → Чтец»»): a text into the Reader from another room, a dialog when most lines are
  // «Name: words» (trUse's own reading), its title with it, the room opened
  // HERESY 3571: the document a text came from stays known (over an F5 too): what goes back into the Writer goes into it as a version, and a reading's takes
  // are linked to it (2487's own half in the lab, which nobody told of the document). Another text in the form is another document
  var DOC_KEY = "yue2.readerDoc";
  function fromDoc(text) {
    var id = recall(DOC_KEY), W = window.HeresyWriter;
    if (!id || !W || !W.sameSong) return Promise.resolve("");
    return api(scoped("/writer") + (SCOPE ? "&" : "?") + "id=" + encodeURIComponent(id)).then(function (doc) {
      return W.sameSong(doc, { title: fullTitle(), lyrics: text, style: "" }) || W.sameSong({ title: "", lyrics: doc.notes }, { title: "", lyrics: text }) ? id : "";
    }, function () { return ""; });
  }
  // HERESY 3571: where a mark goes in: after what is selected, never over it (the seconds a new [pause:1s] stands with selected went under the next mark,
  // «[pause:[split]s]», and selected words were gone), and after the tag the place is inside of
  function tagSpot(ta) {
    var v = ta.value, at = Math.max(ta.selectionStart || 0, ta.selectionEnd || 0), ls = v.lastIndexOf("\n", at - 1) + 1, open = v.lastIndexOf("[", at - 1), shut = v.indexOf("]", at), le = v.indexOf("\n", at);
    return open >= ls && v.slice(open, at).indexOf("]") < 0 && shut >= 0 && (le < 0 || shut < le) ? shut + 1 : at;
  }
  function intoReader(t, title, doc) {
    t = String(t || "").trim();
    if (!t) return false;
    keep(DOC_KEY, doc || "");
    $("rdText").value = t;
    $("rdText").dispatchEvent(new Event("input"));
    var names = {}, lines = t.split("\n").filter(function (l) { return l.trim(); }), turns = 0;
    lines.forEach(function (l) {
      var m = /^\s*([^\s:<>|\d[][^:<>|\n.!?]{0,29}?)\s*[:：]\s+\S/.exec(l);
      if (m && m[1].trim().split(/\s+/).length <= 3) { names[m[1].trim()] = 1; turns++; }
    });
    var want = Object.keys(names).length >= 2 && turns >= 0.6 * lines.length ? "dialog" : "narration";
    if (st.mode !== want) { $("rdMode").value = want; $("rdMode").dispatchEvent(new Event("change")); }
    if (title) setTitle(String(title).slice(0, 120));
    var tb = document.querySelector('.topbar [data-tab="read"]');
    if (tb) tb.click();
    toast(fill("reader.toReader.done", { 0: title || "" }));
    return true;
  }
  // the Writer's notebook gets «Read in the Reader» beside «Load into the Creator» (a page without the Reader has none)
  function writerButton() {
    var hand = $("wrHandBtn");
    if (!hand || $("wrToReader")) return;
    var b = document.createElement("button");
    b.type = "button"; b.id = "wrToReader"; b.className = "btn ghost small"; b.dataset.tip = E("reader.toReader.tip");
    // HERESY 2470: the icon apart from the words, so the page's languages find «Read in the Narrator» whole (with it they never did)
    var ico = document.createElement("span");
    ico.setAttribute("aria-hidden", "true");
    ico.textContent = "🗣";
    b.appendChild(ico);
    b.appendChild(document.createTextNode(" "));
    var words = document.createElement("span");
    words.textContent = E("reader.toReader");
    b.appendChild(words);
    b.addEventListener("click", function () {
      var W = window.HeresyWriter;
      if (!W || !W.openDoc || !W.openDoc()) return;
      (W.flush ? W.flush() : Promise.resolve()).then(function () {
        var doc = W.openDoc() || {}, t = String(doc.lyrics || "").trim() ||
          String(doc.notes || "").replace(/^#{1,6}\s*/gm, "").replace(/[*_`]/g, "").trim();
        if (!intoReader(t, doc.title || "", doc.id)) toast(E("reader.toReader.empty"), "bad");
      }).catch(function (e) { toast(e.message || String(e), "bad"); });
    });
    hand.parentNode.insertBefore(b, hand.nextSibling);
  }
  function trUse() {
    var t = $("rdTrText").value.trim();
    if (!t) return;
    $("rdText").value = t;
    $("rdText").dispatchEvent(new Event("input"));
    // a dialog when most lines are «Name: words» (a short name, three words at most) and two names or more speak; a colon inside a lecture's
    // sentence is no speaker (09.11: a raw transcript of one voice read as a dialog)
    var names = {}, lines = t.split("\n").filter(function (l) { return l.trim(); }), turns = 0;
    lines.forEach(function (l) {
      var m = /^\s*([^\s:<>|\d[][^:<>|\n.!?]{0,29}?)\s*[:：]\s+\S/.exec(l);
      if (m && m[1].trim().split(/\s+/).length <= 3) { names[m[1].trim()] = 1; turns++; }
    });
    var want = Object.keys(names).length >= 2 && turns >= 0.6 * lines.length ? "dialog" : "narration";
    if (st.mode !== want) { $("rdMode").value = want; $("rdMode").dispatchEvent(new Event("change")); }
    if (trOpen && !$("rdTitle").value.trim()) $("rdTitle").value = String(trOpen.name || "").replace(/\.[^.]+$/, "");
    toast(E("reader.tr.used"));
  }
  // HERESY 2270: the glyph map's editor; a test page (?scope=) has its copy checked by the lab and never written
  var SCOPE = (function () { try { return new URLSearchParams(location.search).get("scope") || ""; } catch (e) { return ""; } })();
  function scoped(path) { return path + (SCOPE ? "?scope=" + encodeURIComponent(SCOPE) : ""); }
  // HERESY 2376: the table: a row a line of the file (a rule, or a comment or blank line kept as it is); a row untouched is written back byte for
  // byte, so a save changes only the lines edited; the lab checks the whole map as it is typed and names a broken rule by its line
  var gm = { rows: [], text: false, dirty: false, errs: {}, hits: {}, t: 0, n: 0, last: null };
  var GM_KINDS = ["lit", "word", "re"];
  function gmRows(text) {
    var lines = String(text || "").replace(/\r/g, "").split("\n");
    if (lines.length && lines[lines.length - 1] === "") lines.pop();
    return lines.map(function (l) {
      var f = l.split("\t"), rule = l.trim() !== "" && l.replace(/^\s+/, "").charAt(0) !== "#";
      return rule ? { raw: l, rule: true, kind: f[0].trim(), what: f[1] || "", "with": f[2] || "", note: f.slice(3).join("\t") } : { raw: l, rule: false };
    });
  }
  function gmLine(r) {
    if (!r.edited) return r.raw;
    if (!r.rule) return r.raw;
    var f = [r.kind, r.what, r["with"]];
    if (r.note) f.push(r.note);
    return f.join("\t");
  }
  function gmText() { return gm.text ? $("rdGmapText").value : gm.rows.map(gmLine).join("\n") + (gm.rows.length ? "\n" : ""); }
  function gmClean(v) { return String(v || "").replace(/[\t\r\n]/g, " "); }   // a field never carries the separator
  // HERESY 2884 (Viktor 15.11.2026: «строки-комментарии "#" карты одним многострочным полем»): a run of comment and blank lines is one field of
  // as many lines, numbered by its first and last; what is typed there stays those lines byte for byte, a rule written into it is read as one
  // when the field is left; ✕ takes the whole run away
  function gmRange(a, n) { return (a + 1) + (n > 1 ? "–" + (a + n) : ""); }
  function gmBlockErr(a, n) { var out = []; for (var k = a + 1; k <= a + n; k++) if (gm.errs[k]) out.push(fill("reader.gmap.lineErr", { "#0": k, 1: gm.errs[k] })); return out.join("\n"); }
  function gmDraw() {
    var q = $("rdGmFind").value.trim().toLowerCase(), out = [];
    var del = '<td class="x"><button type="button" class="btn ghost small" data-gm-del="1" aria-label="' + esc(E("reader.gmap.del")) + '" data-tip="' + esc(E("reader.gmap.del")) + '">' + (UI("x") || "✕") + '</button></td></tr>';
    for (var i = 0; i < gm.rows.length; i++) {
      var r = gm.rows[i];
      if (!r.rule) {
        var j = i; while (j < gm.rows.length && !gm.rows[j].rule) j++;
        var text = gm.rows.slice(i, j).map(function (x) { return x.raw; }).join("\n"), n = j - i, berr = gmBlockErr(i, n);
        if (!q || text.toLowerCase().indexOf(q) >= 0) out.push('<tr data-i="' + i + '" data-n="' + n + '" class="is-comment is-block' + (berr ? " is-bad" : "") + '"' + (berr ? ' data-tip="' + esc(berr) + '"' : "") +
          '><td class="n">' + gmRange(i, n) + '</td><td colspan="4"><textarea data-gm="block" rows="' + Math.min(12, n) + '" spellcheck="false" aria-label="' + esc(E("reader.gmap.comments")) + '">' + esc(text) + "</textarea></td>" + del);
        i = j - 1;
        continue;
      }
      out.push(gmRow(r, i, q, del));
    }
    $("rdGmRows").innerHTML = out.join("");
  }
  function gmRow(r, i, q, del) {
    var hay = [r.kind, r.what, r["with"], r.note].join(" ").toLowerCase();
    if (q && hay.indexOf(q) < 0) return "";
    var err = gm.errs[i + 1], cls = (err ? "is-bad" : "") + (gm.hits[i + 1] ? " is-hit" : "");
    var head = '<tr data-i="' + i + '" class="' + cls + '"' + (err ? ' data-tip="' + esc(err) + '"' : "") + '><td class="n">' + (i + 1) + (gm.hits[i + 1] ? " ·" + gm.hits[i + 1] : "") + "</td>";
    return head + '<td><select data-gm="kind">' + GM_KINDS.concat(GM_KINDS.indexOf(r.kind) < 0 ? [r.kind] : []).map(function (k) {
      return '<option value="' + esc(k) + '"' + (k === r.kind ? " selected" : "") + ">" + esc(k) + "</option>"; }).join("") + "</select></td>" +
      '<td><input type="text" data-gm="what" value="' + esc(r.what) + '" spellcheck="false" /></td>' +
      '<td><input type="text" data-gm="with" value="' + esc(r["with"]) + '" spellcheck="false" /></td>' +
      '<td><input type="text" data-gm="note" value="' + esc(r.note) + '" spellcheck="false" /></td>' + del;
  }
  function gmMark() {                                    // the rows' marks redrawn without losing the field being typed in
    Array.prototype.forEach.call($("rdGmRows").querySelectorAll("tr[data-i]"), function (tr) {
      var n = +tr.dataset.i + 1, err = tr.dataset.n ? gmBlockErr(n - 1, +tr.dataset.n) : gm.errs[n];   // HERESY 2884: a run of comments, its lines' errors together
      tr.classList.toggle("is-bad", !!err);
      tr.classList.toggle("is-hit", !tr.dataset.n && !!gm.hits[n]);
      if (err) tr.dataset.tip = err; else tr.removeAttribute("data-tip");
      var c = tr.querySelector("td.n");
      if (c) c.textContent = tr.dataset.n ? gmRange(n - 1, +tr.dataset.n) : n + (gm.hits[n] ? " ·" + gm.hits[n] : "");
    });
  }
  function gmSay() {
    var bad = Object.keys(gm.errs).length;
    $("rdGmapSay").textContent = bad ? fill("reader.gmap.bad", { "#0": bad }) : gm.dirty ? E("reader.gmap.unsaved") : "";
    $("rdGmapSave").classList.toggle("is-on", gm.dirty);
  }
  function gmCheck() {                                   // the whole map as it stands checked by the lab, the line tried by it
    clearTimeout(gm.t);
    gm.t = setTimeout(function () {
      var n = ++gm.n, line = $("rdGmTry").value;
      api("/reader/glyphs-try", { map: gmText(), text: line }).then(function (r) {
        if (n !== gm.n) return;
        gm.errs = {};
        (r.errors || []).forEach(function (e) { var m = /^line (\d+): (.*)$/.exec(e); if (m) gm.errs[+m[1]] = m[2]; });
        gm.hits = line ? r.hits || {} : {};
        if (!gm.text) gmMark();
        $("rdGmTryOut").textContent = line ? r.text + (Object.keys(gm.hits).length ? "   ← " + fill("reader.gmap.hits", { "#0": Object.keys(gm.hits).length }) : "") : "";
        gmSay();
      }).catch(function () { /* the lab away a moment: the next keystroke asks again */ });
    }, 350);
  }
  function gmEdited() { gm.dirty = true; gmSay(); gmCheck(); }
  function gmapPaint(g) {
    gm.last = g;
    gm.rows = gmRows(g.text || "");
    gm.dirty = false; gm.errs = {}; gm.hits = {};
    (g.errors || []).forEach(function (e) { var m = /^line (\d+): (.*)$/.exec(e); if (m) gm.errs[+m[1]] = m[2]; });
    $("rdGmapText").value = g.text || "";
    gmDraw();
    $("rdGmapN").textContent = g.rules ? fill("reader.gmap.rules", { "#0": g.rules }) : "";
    $("rdGmapSrc").textContent = g.source === "user" ? fill("reader.gmap.user", { 0: g.path }) : g.source === "his" ? fill("reader.gmap.hisEdit", { 0: g.path }) :
      fill("reader.gmap.new", { 0: g.target || g.user || "" });
    $("rdGmapReset").disabled = g.source !== "user" || !g.his;
    $("rdGmapReset").hidden = !g.his || g.source === "none";
    var kept = g.backups || [];
    $("rdGmapUndo").disabled = !kept.length;
    $("rdGmapKept").textContent = kept.length ? fill("reader.gmap.kept", { "#0": kept.length, 1: kept[0].at, 2: g.kept_in || "" }) : "";
    gmSay();
    if ($("rdGmTry").value) gmCheck();
  }
  function gmapLoad() { return api("/reader/glyphs").then(gmapPaint).catch(function (e) { toast(e.message, "bad"); }); }
  function gmapSave() {
    api(scoped("/reader/glyphs"), { text: gmText() }).then(function (g) {
      var wasText = gm.text;
      gmapPaint(g);
      if (wasText) $("rdGmapText").value = g.text || "";
      toast(g.test ? E("reader.gmap.test") : g.kept ? fill("reader.gmap.savedTo", { 0: g.saved, 1: g.kept }) : E("reader.gmap.same"));
    }).catch(function (e) { $("rdGmapSay").textContent = e.message; toast(e.message, "bad"); });
  }
  function gmapUndo() {
    var kept = (gm.last && gm.last.backups) || [];
    if (!kept.length) return;
    window.HeresyDialog.confirm(fill("reader.gmap.undoAsk", { 0: kept[0].at }), { ok: E("reader.gmap.undo") }).then(function (yes) {
      if (yes) api(scoped("/reader/glyphs-undo"), {}).then(function (g) { gmapPaint(g); if (!g.test) toast(fill("reader.gmap.undone", { 0: g.restored || "" })); })
        .catch(function (e) { toast(e.message, "bad"); });
    });
  }
  function gmView() {                                   // the table or the plain text, each made from the other
    if (gm.text) { gm.rows = gmRows($("rdGmapText").value); gmDraw(); } else { $("rdGmapText").value = gmText(); }
    gm.text = !gm.text;
    $("rdGmapText").hidden = !gm.text;
    $("rdGmWrap").hidden = gm.text;
    $("rdGmFind").disabled = $("rdGmAdd").disabled = gm.text;
    var gv = $("rdGmView"), gw = E(gm.text ? "reader.gmap.asTable" : "reader.gmap.asText");   // HERESY 2514: an icon that says what it switches to
    gv.innerHTML = UI(gm.text ? "layout-grid" : "type") || esc(gw);
    gv.setAttribute("aria-label", gw); gv.dataset.tip = gw; gv.setAttribute("aria-pressed", gm.text ? "true" : "false");
  }
  function gmapReset() {
    window.HeresyDialog.confirm(E("reader.gmap.resetAsk"), { ok: E("reader.gmap.reset") }).then(function (yes) {
      if (yes) api(scoped("/reader/glyphs-reset"), {}).then(gmapPaint).catch(function (e) { toast(e.message, "bad"); });
    });
  }
  window.ruachReaderTr = { prompt: function (mode) { return trPrompt(engine(), mode); }, chunks: trChunks };   // HERESY 2269: for the checks

  // ---------------------------------------------------------------- one's own voice, under the red warning
  // HERESY 2624 (Viktor 13.11.2026: «редактора волны с выборкой начала и конца, прослушкой всего семпла и триммингом… максимум 30 секунд фрагмент»):
  // the clip decoded in the page and drawn; the piece chosen on its wave (30 s at most, its quiet edges left out to begin with), heard whole or as
  // chosen; only the chosen piece goes to the lab, at the 24 kHz mono the lab keeps, with 10 ms fades at its cuts. A file the browser cannot decode
  // goes as it is, and the lab keeps its first 30 s as before.
  // HERESY 3290 (Viktor 06.12.2026: «мы договорились месяц назад не использовать Web Audio в плеерах, кроме как в DAW миксере… Я абсолютно против Web
  // Audio»): no AudioContext here any more. The clip is decoded by an OfflineAudioContext (decoding only, at 48 kHz), and what is heard is an <audio>
  // playing a WAV of the piece made as the lab gets it (24 kHz mono, 10 ms fades at its cuts, ownPcm): what you hear is what is sent
  var OWN_MAX = 30, OWN_MIN = 1, OWN_SHORT = 6, OWN_RATE = 48000;
  var OW = { file: null, buf: null, peaks: null, a: 0, b: 0, src: null, url: "", from: 0, to: 0, raf: 0, drag: null, edit: null };   // HERESY 2885: edit, one's own voice in hand; 3290: src the <audio> playing (or {} while its WAV is made)
  function ownClock(t) { t = Math.round(Math.max(0, t || 0) * 10) / 10; var m = Math.floor(t / 60), x = t - 60 * m; return m + ":" + (x < 10 ? "0" : "") + x.toFixed(1); }
  function ownParse(v) {
    v = String(v || "").trim().replace(",", ".");
    var m = v.match(/^(\d+):(\d+(?:\.\d+)?)$/), t = m ? 60 * +m[1] + +m[2] : parseFloat(v);
    return isFinite(t) ? t : null;
  }
  function ownLen() { return OW.buf ? OW.buf.duration : 0; }
  function ownTimes() {
    var d = OW.b - OW.a, len = $("rdOwnLen");
    $("rdOwnA").value = OW.buf ? ownClock(OW.a) : ""; $("rdOwnB").value = OW.buf ? ownClock(OW.b) : "";
    len.textContent = OW.buf ? tw("reader.own.len", { 0: d.toFixed(1), 1: OWN_MAX, 2: ownClock(ownLen()) }) : "";
    len.classList.toggle("is-bad", !!OW.buf && d < OWN_SHORT);
    $("rdOwnShort").hidden = !OW.buf || d >= OWN_SHORT;
    ["rdOwnA", "rdOwnB", "rdOwnAll", "rdOwnSel"].forEach(function (id) { $(id).disabled = !OW.buf; });
    $("rdOwnStop").disabled = !OW.src;
    if (OW.buf) $("rdOwnEmpty").hidden = true;
    ownPlayFace();   // HERESY 2643c: one play button, a stop while it plays
    // HERESY 2643b: step 1 (the piece trimmed) before step 2 (its words); a choice moved after the trim asks for it again
    if ($("rdOwnTrim")) $("rdOwnTrim").disabled = !OW.buf || d < OWN_MIN || d > OWN_MAX + 0.01;
    if ($("rdOwnHear")) $("rdOwnHear").disabled = !ownCut() || !!OW.hearing;
  }
  function ownPlayFace() {
    var b = $("rdOwnSel");
    if (!b) return;
    var on = !!OW.src, k = on ? "reader.own.stop" : "reader.own.playSel";
    b.innerHTML = UI(on ? "square" : "play") || UI(on ? "stop-circle" : "play") || esc(E(k));
    b.setAttribute("aria-label", E(k)); b.dataset.tip = E(k); b.classList.toggle("is-on", on);
  }
  function ownCut() { return !!(OW.buf && OW.trimmed && OW.a <= 0.001 && Math.abs(OW.b - ownLen()) < 0.02); }
  function ownTrim() {
    var d = OW.b - OW.a;
    if (!OW.buf || typeof window.AudioBuffer !== "function" || d < OWN_MIN || d > OWN_MAX + 0.01) { toast(E("reader.own.needTrim"), "bad"); return; }
    ownStop();
    var sr = OW.buf.sampleRate, a = Math.round(OW.a * sr), n = Math.max(1, Math.round(d * sr)), out = new AudioBuffer({ numberOfChannels: OW.buf.numberOfChannels, length: n, sampleRate: sr });
    for (var c = 0; c < OW.buf.numberOfChannels; c++) out.copyToChannel(OW.buf.getChannelData(c).subarray(a, a + n), c);
    OW.buf = out; OW.peaks = ownPeaks(out); OW.a = 0; OW.b = out.duration; OW.trimmed = true;
    ownTimes(); ownDraw();
    toast(E("reader.own.trimmed"));   // HERESY 2643c: Whisper only when asked
  }
  function ownPeaks(buf) {
    var n = 4000, out = new Float32Array(n), chs = [], len = buf.length, step = len / n, top = 0, c, i, j;
    for (c = 0; c < buf.numberOfChannels; c++) chs.push(buf.getChannelData(c));
    for (i = 0; i < n; i++) {
      var s0 = Math.floor(i * step), s1 = Math.min(len, Math.floor((i + 1) * step)), m = 0;
      for (c = 0; c < chs.length; c++) { var d = chs[c]; for (j = s0; j < s1; j++) { var v = d[j] < 0 ? -d[j] : d[j]; if (v > m) m = v; } }
      out[i] = m; if (m > top) top = m;
    }
    if (top > 0) for (i = 0; i < n; i++) out[i] /= top;
    return out;
  }
  // the piece to begin with: from the first 20 ms louder than 40 dB under the loudest to the last, 0.15 s of air either side, 30 s at most
  function ownVoiced(buf) {
    var sr = buf.sampleRate, win = Math.max(1, Math.round(0.02 * sr)), n = Math.floor(buf.length / win), chs = [], rms = new Float32Array(n), top = 0, c, i;
    for (c = 0; c < buf.numberOfChannels; c++) chs.push(buf.getChannelData(c));
    for (i = 0; i < n; i++) {
      var sum = 0;
      for (c = 0; c < chs.length; c++) { var d = chs[c]; for (var j = i * win, e = j + win; j < e; j++) sum += d[j] * d[j]; }
      rms[i] = Math.sqrt(sum / (win * chs.length)); if (rms[i] > top) top = rms[i];
    }
    var th = Math.max(top * 0.01, 1e-4), a = 0, b = n - 1;
    while (a < n && rms[a] < th) a++;
    while (b > a && rms[b] < th) b--;
    var A = Math.max(0, a * win / sr - 0.15), B = Math.min(buf.duration, (b + 1) * win / sr + 0.15);
    if (!(B - A >= OWN_MIN)) { A = 0; B = buf.duration; }
    return [A, Math.min(B, A + OWN_MAX)];
  }
  function ownDraw() {
    var cv = $("rdOwnWave");
    if (!cv || $("rdOwnBack").hidden) return;
    var r = cv.getBoundingClientRect(), w = Math.max(100, Math.round(r.width)), h = Math.max(60, Math.round(r.height)), dpr = window.devicePixelRatio || 1;
    cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr);
    var g = cv.getContext("2d"), css = getComputedStyle(cv), L = ownLen();
    g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, w, h);
    if (!OW.buf || !L) return;
    var ink = css.getPropertyValue("--ink").trim() || "#ddd", dim = css.getPropertyValue("--dim").trim() || "#888", acc = css.getPropertyValue("--amber").trim() || "#d99d10",
      X = function (t) { return t / L * w; }, pk = OW.peaks, x, i;
    g.fillStyle = dim;
    for (x = 0; x < w; x++) {
      var i0 = Math.floor(x / w * pk.length), i1 = Math.max(i0 + 1, Math.floor((x + 1) / w * pk.length)), m = 0;
      for (i = i0; i < i1 && i < pk.length; i++) if (pk[i] > m) m = pk[i];
      var y = Math.max(1, m * (h / 2 - 4)); g.fillRect(x, h / 2 - y, 1, 2 * y);
    }
    var xa = Math.round(X(OW.a)), xb = Math.round(X(OW.b));
    g.fillStyle = "rgba(217,157,16,.32)"; g.fillRect(xa, 0, xb - xa, h);
    g.fillStyle = acc; g.fillRect(xa - 1, 0, 2, h); g.fillRect(xb - 1, 0, 2, h);
    g.fillRect(xa - 4, h / 2 - 10, 8, 20); g.fillRect(xb - 4, h / 2 - 10, 8, 20);   // the grips
    if (OW.src && OW.src.currentTime != null) { g.fillStyle = ink; g.fillRect(Math.round(X(Math.min(OW.to, OW.from + OW.src.currentTime))), 0, 1, h); }
    g.fillStyle = ink; g.font = "10px " + (css.getPropertyValue("--mono").trim() || "monospace"); g.textBaseline = "top";
    var la = ownClock(OW.a), lb = ownClock(OW.b);
    g.fillText(la, Math.min(w - g.measureText(la).width - 2, xa + 6), 3); g.fillText(lb, Math.max(2, xb - g.measureText(lb).width - 6), h - 13);
  }
  function ownStop() {
    var s0 = OW.src, u = OW.url;
    OW.src = null; OW.url = "";
    if (s0 && s0.pause) { try { s0.onended = null; s0.pause(); s0.removeAttribute("src"); s0.load(); } catch (e) { /* gone already */ } }
    if (u) { try { URL.revokeObjectURL(u); } catch (e) { /* gone */ } }
    if (OW.raf) cancelAnimationFrame(OW.raf);
    OW.raf = 0;
    if ($("rdOwnStop")) $("rdOwnStop").disabled = true;
    ownPlayFace();   // HERESY 2643c
    ownDraw();
  }
  function ownPlay(a, b) {
    if (!OW.buf) return;
    ownStop();
    b = Math.max(a + 0.05, b);
    var want = {}, buf = OW.buf;                       // asked: the stop button at once, the sound once its WAV is made
    OW.src = want; OW.from = a; OW.to = b;
    $("rdOwnStop").disabled = false;
    ownPlayFace();   // HERESY 2643c
    ownPcm(buf, a, b).then(function (wav) {
      if (OW.src !== want || OW.buf !== buf) return;   // stopped, or another clip, meanwhile
      var url = URL.createObjectURL(new Blob([wav], { type: "audio/wav" })), el = new Audio(url);
      OW.src = el; OW.url = url;
      el.onended = function () { if (OW.src === el) ownStop(); };
      var p = el.play();
      if (p && p.catch) p.catch(function () { if (OW.src === el) ownStop(); });
      var tick = function () { if (OW.src !== el) return; ownDraw(); OW.raf = requestAnimationFrame(tick); };
      OW.raf = requestAnimationFrame(tick);
    }, function () { if (OW.src === want) ownStop(); });
  }
  function ownLoad(f) {
    ownStop();
    OW.file = f || null; OW.buf = null; OW.peaks = null; OW.trimmed = false;   // HERESY 2643b
    $("rdOwnFileName").textContent = f ? f.name : "";
    $("rdOwnEmpty").textContent = tr(f ? E("reader.own.reading") : E("reader.own.drop"));
    $("rdOwnEmpty").hidden = false;
    ownTimes(); ownDraw();
    var OAC = window.OfflineAudioContext || window.webkitOfflineAudioContext, dec = null;
    try { dec = OAC ? new OAC(1, 1, OWN_RATE) : null; } catch (e) { dec = null; }   // HERESY 3290: decoding only, no sound from it
    if (!f || !dec) { if (f) $("rdOwnEmpty").textContent = tr(E("reader.own.raw")); return; }
    f.arrayBuffer().then(function (bytes) {
      return new Promise(function (ok, no) { var q = dec.decodeAudioData(bytes, ok, no); if (q && q.then) q.then(ok, no); });
    }).then(function (buf) {
      if (OW.file !== f) return;
      OW.buf = buf; OW.peaks = ownPeaks(buf);
      var ab = ownVoiced(buf);
      OW.a = ab[0]; OW.b = ab[1];
      ownTimes(); ownDraw();   // HERESY 2643b: nothing heard on load: the piece is chosen and trimmed first
    }).catch(function () {
      if (OW.file !== f) return;
      $("rdOwnEmpty").textContent = tr(E("reader.own.raw")); $("rdOwnEmpty").hidden = false;   // the lab's ffmpeg may read what the browser cannot
      ownTimes();
    });
  }
  function ownB64(bytes) { var t = "", k = 0x8000; for (var i = 0; i < bytes.length; i += k) t += String.fromCharCode.apply(null, bytes.subarray(i, i + k)); return btoa(t); }
  function ownWav(buf, a, b) { return ownPcm(buf, a, b).then(function (wav) { return ownB64(new Uint8Array(wav)); }); }
  function ownPcm(buf, a, b) {                         // the piece as the lab gets it, a WAV's bytes: 24 kHz mono 16-bit, 10 ms fades at its cuts (HERESY 3290: heard so too)
    var sr = 24000, n = Math.max(1, Math.round((b - a) * sr)), C = window.OfflineAudioContext || window.webkitOfflineAudioContext;
    var oc = new C(1, n, sr), src = oc.createBufferSource();
    src.buffer = buf; src.connect(oc.destination); src.start(0, a, b - a);
    return oc.startRendering().then(function (r) {
      var x = r.getChannelData(0), fade = Math.min(Math.round(0.01 * sr), Math.floor(n / 4)), i;
      for (i = 0; i < fade; i++) { var gn = i / fade; x[i] *= gn; x[n - 1 - i] *= gn; }
      var dv = new DataView(new ArrayBuffer(44 + 2 * n)), w = function (o, t) { for (var k = 0; k < t.length; k++) dv.setUint8(o + k, t.charCodeAt(k)); };
      w(0, "RIFF"); dv.setUint32(4, 36 + 2 * n, true); w(8, "WAVE"); w(12, "fmt "); dv.setUint32(16, 16, true); dv.setUint16(20, 1, true); dv.setUint16(22, 1, true);
      dv.setUint32(24, sr, true); dv.setUint32(28, 2 * sr, true); dv.setUint16(32, 2, true); dv.setUint16(34, 16, true); w(36, "data"); dv.setUint32(40, 2 * n, true);
      for (i = 0; i < n; i++) { var v = Math.max(-1, Math.min(1, x[i])); dv.setInt16(44 + 2 * i, v < 0 ? v * 32768 : v * 32767, true); }
      return dv.buffer;
    });
  }
  window.ruachReaderOwn = { load: function (f) { ownLoad(f); }, play: function (a, b) { ownPlay(a, b); }, stop: function () { ownStop(); },   // HERESY 3290: for the checks
    state: function () { return { buf: !!OW.buf, rate: OW.buf ? OW.buf.sampleRate : 0, len: ownLen(), a: OW.a, b: OW.b, el: OW.src && OW.src.pause ? OW.src : null, asked: !!OW.src, url: OW.url, from: OW.from, to: OW.to }; } };
  function ownBind() {
    var cv = $("rdOwnWave"), box = $("rdOwnWaveBox");
    var tAt = function (ev) { var r = cv.getBoundingClientRect(); return Math.max(0, Math.min(ownLen(), (ev.clientX - r.left) / r.width * ownLen())); };
    var px = function (t) { return t / ownLen() * cv.getBoundingClientRect().width; };
    cv.addEventListener("pointerdown", function (ev) {
      if (ev.button !== 0) return;
      if (!OW.buf) { if (!OW.file) $("rdOwnFile").click(); return; }
      ev.preventDefault();
      var x = ev.clientX - cv.getBoundingClientRect().left, t = tAt(ev);
      OW.drag = Math.abs(x - px(OW.a)) <= 7 ? { k: "a" } : Math.abs(x - px(OW.b)) <= 7 ? { k: "b" } : { k: "new", t0: t, x0: ev.clientX, a: OW.a, b: OW.b };
      try { cv.setPointerCapture(ev.pointerId); } catch (e) { /* gone */ }
    });
    cv.addEventListener("pointermove", function (ev) {
      if (!OW.buf) return;
      var x = ev.clientX - cv.getBoundingClientRect().left;
      if (!OW.drag) { cv.style.cursor = Math.abs(x - px(OW.a)) <= 7 || Math.abs(x - px(OW.b)) <= 7 ? "ew-resize" : "crosshair"; return; }
      var t = tAt(ev), L = ownLen(), dr = OW.drag;
      if (dr.k === "a") OW.a = Math.max(0, OW.b - OWN_MAX, Math.min(t, OW.b - OWN_MIN));
      else if (dr.k === "b") OW.b = Math.min(L, OW.a + OWN_MAX, Math.max(t, OW.a + OWN_MIN));
      else {
        if (Math.abs(ev.clientX - dr.x0) < 3) return;   // not yet a drag: a click listens from there
        var lo = Math.min(dr.t0, t), hi = Math.max(dr.t0, t);
        if (hi - lo > OWN_MAX) { if (t >= dr.t0) hi = lo + OWN_MAX; else lo = hi - OWN_MAX; }
        OW.a = lo; OW.b = hi; dr.moved = true;
      }
      ownTimes(); ownDraw();
    });
    var up = function (ev) {
      var dr = OW.drag;
      OW.drag = null;
      if (!dr || !OW.buf) return;
      if (dr.k === "new" && !dr.moved) { ownPlay(tAt(ev), ownLen()); return; }   // a click: the clip from there
      if (OW.b - OW.a < OWN_MIN) { OW.b = Math.min(ownLen(), OW.a + OWN_MIN); OW.a = Math.max(0, OW.b - OWN_MIN); }
      ownTimes(); ownDraw();
    };
    cv.addEventListener("pointerup", up);
    cv.addEventListener("pointercancel", function () { OW.drag = null; });
    cv.addEventListener("keydown", function (e) {
      if (e.key === " " || e.key === "Enter") { e.preventDefault(); if (OW.src) ownStop(); else ownPlay(OW.a, OW.b); }
    });
    ["rdOwnA", "rdOwnB"].forEach(function (id) {
      $(id).addEventListener("change", function () {
        var t = ownParse(this.value), L = ownLen();
        if (t == null || !OW.buf) { ownTimes(); return; }
        if (id === "rdOwnA") { OW.a = Math.max(0, Math.min(t, L - OWN_MIN)); if (OW.b - OW.a > OWN_MAX) OW.b = OW.a + OWN_MAX; if (OW.b - OW.a < OWN_MIN) OW.b = Math.min(L, OW.a + OWN_MIN); }
        else { OW.b = Math.min(L, Math.max(t, OWN_MIN)); if (OW.b - OW.a > OWN_MAX) OW.a = OW.b - OWN_MAX; if (OW.b - OW.a < OWN_MIN) OW.a = Math.max(0, OW.b - OWN_MIN); }
        ownTimes(); ownDraw();
      });
    });
    $("rdOwnAll").addEventListener("click", function () { if (OW.src) ownStop(); else ownPlay(0, ownLen()); });   // HERESY 2643: pressed again, it stops
    $("rdOwnSel").addEventListener("click", function () { if (OW.src) ownStop(); else ownPlay(OW.a, OW.b); });
    $("rdOwnHear").addEventListener("click", function (e) { e.preventDefault(); ownHear(false); });
    $("rdOwnTrim").addEventListener("click", ownTrim);   // HERESY 2643b
    $("rdOwnBack").addEventListener("keydown", function (e) {   // HERESY 2643: Space plays and stops the piece here, never the main player
      if (e.key !== " " || /^(INPUT|TEXTAREA|SELECT|BUTTON)$/.test(e.target.tagName)) return;
      e.preventDefault(); e.stopPropagation();
      if (OW.src) ownStop(); else if (OW.buf) ownPlay(OW.a, OW.b);
    });
    $("rdOwnStop").addEventListener("click", ownStop);
    var files = function (e) { return e.dataTransfer && Array.prototype.indexOf.call(e.dataTransfer.types || [], "Files") >= 0; };
    ["dragenter", "dragover"].forEach(function (k) { box.addEventListener(k, function (e) { if (files(e)) { e.preventDefault(); box.classList.add("is-over"); } }); });
    box.addEventListener("dragleave", function () { box.classList.remove("is-over"); });
    box.addEventListener("drop", function (e) {
      box.classList.remove("is-over");
      var f = e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files[0];
      if (!f) return;
      e.preventDefault(); ownLoad(f);
    });
    window.addEventListener("resize", function () { if (!$("rdOwnBack").hidden) ownDraw(); });
  }
  // HERESY 2624: a window over the room (the voice of one's own, the voice builder): Esc or a click beside it closes it
  function ovlOpen(id, first) {
    var back = $(id);
    if (!back) return;
    back.classList.add("hd-back");                   // the Studio's dialog while open (its shortcuts wait), never while hidden
    if (back.firstElementChild) back.firstElementChild.classList.add("hd-box");   // HERESY 2624c: its box too, only while open
    back.hidden = false;
    requestAnimationFrame(function () { back.classList.add("is-on"); });
    var f = first && $(first);
    if (f) setTimeout(function () { try { f.focus(); } catch (e) { /* not shown */ } }, 40);
  }
  function ovlClose(id) {
    var back = $(id);
    if (!back || back.hidden) return;
    back.classList.remove("is-on", "hd-back"); back.hidden = true;
    if (back.firstElementChild) back.firstElementChild.classList.remove("hd-box");   // HERESY 2624c
    if (id === "rdOwnBack") { ownStop(); ownEditEnd(); moodEnd(); }   // HERESY 3253: a mood's too
  }
  function ovlBind(id) {
    var back = $(id);
    back.addEventListener("pointerdown", function (e) { if (e.target === back) ovlClose(id); });
    RuachEsc.on(back, function () { ovlClose(id); });
  }
  // HERESY 2643: the chosen piece heard by the Narrator's Whisper (on the processor), its words into the text field when it is empty
  function ownHear(auto) {
    if (!OW.buf || OW.hearing) return;
    if (!ownCut()) { if (!auto) toast(E("reader.own.needTrim"), "bad"); return; }   // HERESY 2643b: the trimmed piece alone, never the whole recording
    var f = OW.file, btn = $("rdOwnHear"), lang = $("rdOwnLang").value || "auto";
    OW.hearing = true; btn.disabled = true; btn.textContent = E("reader.own.hearing");
    var done = function () { OW.hearing = false; btn.disabled = false; btn.textContent = E("reader.own.hear"); };
    ownWav(OW.buf, OW.a, OW.b).then(function (b64) {
      var bin = atob(b64), u = new Uint8Array(bin.length);
      for (var i = 0; i < bin.length; i++) u[i] = bin.charCodeAt(i);
      return fetch("/lab/reader/transcribe?file=voice-piece.wav&lang=" + encodeURIComponent(lang), { method: "POST", body: u }).then(function (r) {
        return r.json().then(function (j) { if (!r.ok) throw new Error(j.error || ("HTTP " + r.status)); return j; });
      });
    }).then(function (j) {
      var t0 = Date.now();
      return new Promise(function (ok, no) {
        (function poll() {
          api("/reader/transcript?id=" + encodeURIComponent(j.id)).then(function (t) {
            if (t.status === "done" || t.text) { ok({ id: j.id, text: String(t.text || "").trim() }); return; }
            if (t.status === "failed" || t.status === "error" || Date.now() - t0 > 180000) { no(new Error(t.error || t.status || "Whisper")); return; }
            setTimeout(poll, 1500);
          }).catch(no);
        })();
      });
    }).then(function (r) {
      api("/reader/transcript-remove", { id: r.id }).catch(function () { /* left in the list, said nowhere */ });
      if (OW.file !== f) return;
      if (r.text && !$("rdOwnText").value.trim()) { $("rdOwnText").value = r.text; toast(E("reader.own.heard")); }
      else if (!auto && !r.text) toast(E("reader.own.heard.none"), "bad");
    }).catch(function (x) { if (!auto) toast(x.message, "bad"); }).then(done);
  }
  // HERESY 2885 (Viktor 15.11.2026: «Свои голоса: правка… переименовать, перезаписать отрезок и слова»): one's own voice in the same window,
  // filled: its name, its language, its words and its clip on the wave. Saved with the clip as it was, only what was changed goes (no word of
  // consent asked); a new file or a piece trimmed anew is a new clip, kept only on the word of consent and after the trim, as a new voice is
  function ownEdit(id) {
    var it = (st.voices || []).filter(function (x) { return x.id === id; })[0];
    if (!/^own-/.test(id) || !it) return;
    moodEnd(); ownEditEnd(); ownRuns();   // HERESY 3253
    OW.edit = { id: id, name: it.name, lang: it.lang || "", text: it.text || "", file: null };
    ownSexSet(it.gender_set || "auto", it.gender_heard);   // HERESY 2891
    ownCleanSet("off");                                  // HERESY 2894: a cleaning is asked anew each time
    $("rdOwnTitle").textContent = fill("reader.own.editTitle", { 0: it.name });
    $("rdOwnKeep").textContent = E("reader.own.save");
    $("rdOwnName").value = it.name; $("rdOwnText").value = it.text || ""; $("rdOwnOk").checked = false;
    ownLangSet(it.lang);                                 // shown, not kept as the language of the next new voice
    ovlOpen("rdOwnBack", "rdOwnName");
    ownTimes(); requestAnimationFrame(ownDraw);
    fetch("/lab/reader/voice-file?id=" + encodeURIComponent(id)).then(function (r) { if (!r.ok) throw new Error("HTTP " + r.status); return r.blob(); }).then(function (b) {
      if (!OW.edit || OW.edit.id !== id) return;
      var f = new File([b], it.name + ".wav", { type: "audio/wav" });
      OW.edit.file = f;
      ownLoad(f);
    }).catch(function (e) { toast(e.message, "bad"); });
  }
  function ownLangSet(l) {
    var ls = $("rdOwnLang");
    if (!l || ![].some.call(ls.options, function (o) { return o.value === l; })) return;
    ls.value = l;
    if (ls._hcPaint) ls._hcPaint();
  }
  // HERESY 2891: the profile picker, its «by the pitch» saying what the pitch gave where it is known
  function ownCleanSet(v) { var s = $("rdOwnClean"); if (!s) return; s.value = v || "off"; if (s._hcPaint) s._hcPaint(); }   // HERESY 2894
  function ownBusy(btn, on, word) {                      // HERESY 2894: a clip being cleaned says so on its button, with the Studio's wave (2892)
    if (on) { btn.dataset.word = btn.textContent; btn.textContent = word; if (window.HeresyWait) window.HeresyWait.lead(btn); }
    else if (btn.dataset.word) { btn.textContent = btn.dataset.word; delete btn.dataset.word; }
  }
  function ownSexSet(v, heard) {
    var s = $("rdOwnSex");
    if (!s) return;
    s.options[0].textContent = heard ? fill("reader.own.sex.heard", { 0: E(heard === "female" ? "reader.own.sex.female" : "reader.own.sex.male") }) : E("reader.own.sex.auto");
    s.value = /^(male|female)$/.test(v) ? v : "auto";
    if (s._hcPaint) s._hcPaint();
  }
  function ownEditEnd() {
    if (!OW.edit) return;
    OW.edit = null;
    ownSexSet("auto"); ownCleanSet("off");
    ownLangSet(recall("yue2.readerOwnLang"));
    $("rdOwnTitle").textContent = E("reader.own.title");
    $("rdOwnKeep").textContent = E("reader.own.keep");
    $("rdOwnName").value = ""; $("rdOwnText").value = ""; $("rdOwnOk").checked = false; $("rdOwnFile").value = ""; ownLoad(null);
  }
  function ownSave() {
    var ed = OW.edit, name = $("rdOwnName").value.trim(), text = $("rdOwnText").value.trim(), clip = !!OW.file && (OW.file !== ed.file || !!OW.trimmed);
    if (!name) { toast(E("reader.own.need"), "bad"); $("rdOwnName").focus(); return; }
    if (!text) { toast(E("reader.own.needText"), "bad"); $("rdOwnText").focus(); return; }
    if (clip && !$("rdOwnOk").checked) { toast(E("reader.own.clipConsent"), "bad"); return; }
    if (clip && !ownCut()) { toast(E("reader.own.needTrim"), "bad"); return; }
    if (window.HeresyNames && window.HeresyNames.refusal(name, { max: 60 })) {   // HERESY 2462
      window.HeresyNames.ask(name, { max: 60 }).then(function (v) { if (v) { $("rdOwnName").value = v; ownSave(); } });
      return;
    }
    var body = { id: ed.id, name: name, lang: $("rdOwnLang").value, text: text, gender: $("rdOwnSex").value, clean: $("rdOwnClean").value }, btn = $("rdOwnKeep");   // 2891, 2894
    btn.disabled = true;
    if (body.clean !== "off") ownBusy(btn, true, E("reader.own.cleaning"));
    (clip ? ownWav(OW.buf, OW.a, OW.b) : Promise.resolve("")).then(function (b64) {
      if (b64) { body.audio_b64 = b64; body.ext = "wav"; body.consent = true; }
      return api("/reader/voice-edit", body);
    }).then(function (v) {
      toast(v.changed && v.changed.length ? fill("reader.own.saved", { 0: v.name || name }) : E("reader.own.sameAll"));
      ovlClose("rdOwnBack");
      keep("yue2.readerVoice", "v:" + ed.id);
      return voicesAgain();
    }).catch(function (e) { toast(e.message || String(e), "bad"); }).then(function () { ownBusy(btn, false); btn.disabled = false; });
  }
  function ownSend() {
    if (OW.mood) return moodSave();                      // HERESY 3253
    if (OW.edit) return ownSave();
    var f = OW.file, name = $("rdOwnName").value.trim();
    if (!$("rdOwnOk").checked || !f || !name) { toast(E("reader.own.need"), "bad"); return; }
    if (!ownCut()) { toast(E("reader.own.needTrim"), "bad"); return; }   // HERESY 2643b: step 1 first
    if (!$("rdOwnText").value.trim()) { toast(E("reader.own.needText"), "bad"); $("rdOwnText").focus(); return; }   // HERESY 2643: its words, or the overlay stays
    if (window.HeresyNames && window.HeresyNames.refusal(name, { max: 60 })) {   // HERESY 2462: a voice's name keeps the names' rule
      window.HeresyNames.ask(name, { max: 60 }).then(function (v) { if (v) { $("rdOwnName").value = v; ownSend(); } });
      return;
    }
    var btn = $("rdOwnKeep");
    var go = function (b64, ext) {
      var clean = $("rdOwnClean").value;                 // HERESY 2894
      if (clean !== "off") ownBusy(btn, true, E("reader.own.cleaning"));
      return api("/reader/voice", { name: name, lang: $("rdOwnLang").value, text: $("rdOwnText").value.trim(), consent: true, audio_b64: b64, ext: ext, gender: $("rdOwnSex").value, clean: clean }).then(function (v) {   // 2891
        toast(fill("reader.own.kept", { 0: v.name || name }));
        ovlClose("rdOwnBack"); $("rdOwnOk").checked = false; $("rdOwnFile").value = ""; ownLoad(null);
        $("rdOwnName").value = ""; $("rdOwnText").value = ""; ownSexSet("auto"); ownCleanSet("off");   // HERESY 2643c: the next opening is a new voice's (2891, 2894)
        keep("yue2.readerVoice", "v:" + v.id);
        return voicesAgain();
      });
    };
    btn.disabled = true;
    var done = function () { ownBusy(btn, false); btn.disabled = false; };   // 2894
    if (OW.buf) {   // the chosen piece only
      ownWav(OW.buf, OW.a, OW.b).then(function (b64) { return go(b64, "wav"); }).catch(function (e) { toast(e.message || String(e), "bad"); }).then(done);
      return;
    }
    var rd = new FileReader();
    rd.onload = function () {
      go(String(rd.result || "").replace(/^data:[^,]*,/, ""), (f.name.split(".").pop() || "wav").toLowerCase()).catch(function (e) { toast(e.message, "bad"); }).then(done);
    };
    rd.onerror = function () { toast(E("reader.own.raw"), "bad"); done(); };
    rd.readAsDataURL(f);
  }

  function voicesAgain() {
    return api("/reader/voices").then(function (d) { st.voices = d.voices || []; st.groups = d.groups || []; st.sets = d.sets || {}; paintVoice(); $("rdCast").dataset.key = ""; paintCast(); });
  }

  // ---------------------------------------------------------------- HERESY 2455: the voice builder (lab/reader_design.py)
  function designForm() {
    var e = engine(), langs = (e || {}).langs || [], sel = $("rdDsLang"), can = !!(e && e.style && e.style.kind === "bracket");
    if (!sel) return;
    var want = recall("yue2.readerDesignLang") || (langs.indexOf(lang()) >= 0 ? lang() : "") || langs[0] || "";
    setOpts(sel, langs.map(function (l) { return '<option value="' + esc(l) + '" translate="no">' + esc(l) + "</option>"; }).join(""), want);
    $("rdDsGo").disabled = !can || !!(st.design && live(st.design));
    $("rdDsGo").dataset.tip = can ? E("reader.design.make.tip") : E("reader.design.noengine");
    designWords();
  }
  function designWords() {
    var l = $("rdDsLang").value;
    if (!l || $("rdDsText").dataset.lang === l) return;
    $("rdDsText").dataset.lang = l;
    api("/reader/design-text?lang=" + encodeURIComponent(l)).then(function (d) { if ($("rdDsLang").value === l) $("rdDsText").placeholder = d.text || ""; }).catch(function () { /* the words of the Studio come with the run anyway */ });
  }
  function dsMeasures(c) {
    var m = [];
    if (c.f0) m.push('<span data-tip="' + esc(E("reader.design.pitch.tip")) + '">' + esc(fill("reader.design.pitch", { "#0": Math.round(c.f0), "#1": Math.round(c.f0_p10), "#2": Math.round(c.f0_p90), 3: c.span_st }) + " · " + E(c.gender === "female" ? "reader.female" : "reader.male")) + "</span>");
    else m.push("<span>" + esc(E("reader.design.nopitch")) + "</span>");
    m.push('<span data-tip="' + esc(E("reader.design.bright.tip")) + '">' + esc(fill("reader.design.bright", { "#0": c.bright })) + "</span>");
    var bg = c.quiet_db == null ? E("reader.design.bg.never") : fill(c.noisy ? "reader.design.bg.noisy" : "reader.design.bg", { 0: c.quiet_db });
    m.push('<span class="' + (c.noisy ? "is-bad" : "") + '" data-tip="' + esc(E("reader.design.bg.tip")) + '">' + esc(bg) + "</span>");
    if (c.creak != null) m.push('<span class="' + (c.creak >= 0.15 ? "is-bad" : "") + '" data-tip="' + esc(E("reader.design.creak.tip")) + '">' + esc(fill("reader.design.creak", { 0: Math.round(100 * c.creak) })) + "</span>");
    return m.join("");
  }
  function designPaint() {
    var d = st.design, say = $("rdDsSay"), box = $("rdDsCands");
    var going = !!d && live(d);
    $("rdDsStop").hidden = !going;
    designForm();
    if (!d) { say.textContent = ""; box.innerHTML = ""; $("rdDsCredit").hidden = true; return; }
    say.textContent = d.status === "queued" ? E("reader.design.waits") : d.status === "running" ? fill("reader.design.reading", { "#0": Math.min((d.done || 0) + 1, d.of || 1), "#1": d.of || 1 })
      : d.status === "failed" ? fill("reader.design.failed", { 0: d.error || "" }) : d.status === "stopped" ? E("reader.design.stopped") : "";
    var cs = d.status === "done" ? d.candidates || [] : [], kept = d.kept || {};
    var h = cs.map(function (c) {
      var k = kept[c.cand];
      return '<div class="rd-cand' + (k ? " is-kept" : "") + '" data-cand="' + esc(c.cand) + '"><div class="rd-cand-head"><span class="rd-cand-t">' +
        esc(fill("reader.design.cand", { 0: c.cand.toUpperCase(), "#1": c.seed })) + '</span>' + ib("vol-hi", "", E("reader.listen"), E("reader.listen.tip"), ' data-ds-play="' + esc(c.cand) + '"') + "</div>" +
        '<div class="rd-cand-m">' + dsMeasures(c) + "</div>" +
        (k ? '<div class="rd-cand-kept">' + esc(fill("reader.design.kept", { 0: k.name })) + "</div>"
          : '<div class="rd-cand-keep"><input type="text" maxlength="60" spellcheck="false" data-ds-name="' + esc(c.cand) + '" placeholder="' + esc(E("reader.design.name.ph")) + '" data-tip="' +
            esc(E("reader.design.name.tip")) + '" />' + ib("floppy", "", E("reader.design.keep"), E("reader.design.keep"), ' data-ds-keep="' + esc(c.cand) + '"') + "</div>") + "</div>";
    }).join("");
    var sig = d.id + "|" + d.status + "|" + JSON.stringify(kept);
    if (box.dataset.sig !== sig) {
      var names = {};
      Array.prototype.forEach.call(box.querySelectorAll("input[data-ds-name]"), function (x) { names[x.dataset.dsName] = x.value; });   // what was typed stays
      box.innerHTML = h; box.dataset.sig = sig;
      Array.prototype.forEach.call(box.querySelectorAll("input[data-ds-name]"), function (x) { if (names[x.dataset.dsName]) x.value = names[x.dataset.dsName]; });
    }
    $("rdDsCredit").hidden = !cs.length || !d.credit;   // HERESY 2275: the engine's credit beside its result, never on the form
    $("rdDsCredit").textContent = d.credit || "";
  }
  function designWatch() {
    clearTimeout(st.designTimer);
    if (!st.design || !live(st.design)) return;
    st.designTimer = setTimeout(function () {
      api("/reader/design?id=" + encodeURIComponent(st.design.id)).then(function (d) { st.design = d; designPaint(); designWatch(); })
        .catch(function (e) { if (e.status === 404) { st.design = null; designForm(); return; } designWatch(); });   // HERESY 3463: a run deleted ends the wait
    }, 2500);
  }
  function designSend() {
    var e = engine(), text = $("rdDsDescribe").value.trim();
    if (!text) { toast(E("reader.design.need"), "bad"); return; }
    keep("yue2.readerDesignDescribe", text);
    var body = { describe: text, lang: $("rdDsLang").value, gender: $("rdDsGender").value, n: +$("rdDsN").value, seeds: $("rdDsSeeds").value.trim(),
      text: $("rdDsText").value.trim(), engine: e ? e.id : "", card: $("rdCard").value || "auto", temperature: num("rdTemp") };
    if (e && (e.tiers || []).length) body.tier = $("rdTier").value || "auto-quality";
    $("rdDsGo").disabled = true;
    api("/reader/design", body).then(function (r) {
      st.design = { id: r.id, status: "queued", of: r.of, done: 0 };
      keep("yue2.readerDesignRun", r.id);
      toast(fill("reader.design.sent", { "#0": body.n }));
      designPaint(); designWatch();
    }).catch(function (x) { toast(x.message, "bad"); designForm(); });
  }
  function designPlay(k, btn) {
    if (!st.design) return;
    var from = "ds-" + st.design.id + "-" + k;
    if (st.audio) { var was = st.audio.from; st.audio.el.pause(); st.audio = null; if (was === from) return; }
    var a = new Audio("/lab/reader/file?id=" + encodeURIComponent(st.design.id) + "&f=cand-" + encodeURIComponent(k) + ".wav");
    st.audio = { el: a, from: from };
    a.addEventListener("ended", function () { if (st.audio && st.audio.el === a) st.audio = null; });
    a.play().catch(function () { /* the browser said no: nothing to say */ });
  }
  function designKeep(k) {
    var inp = $("rdDsCands").querySelector('input[data-ds-name="' + k + '"]'), name = inp ? inp.value.trim() : "";
    if (!name) { toast(E("reader.design.name.ph"), "bad"); if (inp) inp.focus(); return; }
    var N = window.HeresyNames;                          // the Studio's one rule for every name, where the page has it: asked, never changed quietly
    if (N && N.refusal(name, { max: 60 })) { N.ask(name, { max: 60 }).then(function (v) { if (v) { inp.value = v; designKeep(k); } }); return; }
    if (/[\/\\*~?:"<>|]/.test(name)) { toast(E("reader.design.name.tip"), "bad"); if (inp) inp.focus(); return; }
    api("/reader/design-keep", { id: st.design.id, cand: k, name: name }).then(function (v) {
      toast(fill("reader.own.kept", { 0: v.name || name }));
      (st.design.kept = st.design.kept || {})[k] = { id: v.id, name: v.name || name };
      designPaint();
      return voicesAgain();
    }).catch(function (x) { toast(x.message, "bad"); });
  }
  function designBind() {
    $("rdDsDescribe").value = recall("yue2.readerDesignDescribe") || "";
    $("rdDesignOpen").addEventListener("click", function () {   // HERESY 2624: a window over the room
      if (!$("rdDesignBack").hidden) { ovlClose("rdDesignBack"); return; }
      ovlOpen("rdDesignBack", "rdDsDescribe");
      designForm();
      var rid = recall("yue2.readerDesignRun");
      if (rid && !st.design) api("/reader/design?id=" + encodeURIComponent(rid)).then(function (d) { st.design = d; designPaint(); designWatch(); }).catch(function () { keep("yue2.readerDesignRun", ""); });
    });
    $("rdDsClose").addEventListener("click", function () { ovlClose("rdDesignBack"); });
    ovlBind("rdDesignBack");
    $("rdDsLang").addEventListener("change", function () { keep("yue2.readerDesignLang", this.value); designWords(); });
    $("rdDsGo").addEventListener("click", designSend);
    $("rdDsStop").addEventListener("click", function () { if (st.design) api("/reader/stop", { id: st.design.id }).catch(function (x) { toast(x.message, "bad"); }); });
    $("rdDsCands").addEventListener("click", function (e) {
      var b = e.target.closest("[data-ds-play]");
      if (b) { designPlay(b.dataset.dsPlay, b); return; }
      b = e.target.closest("[data-ds-keep]");
      if (b) designKeep(b.dataset.dsKeep);
    });
    $("rdDsCands").addEventListener("keydown", function (e) { var x = e.target.closest("input[data-ds-name]"); if (x && e.key === "Enter") designKeep(x.dataset.dsName); });
  }

  // ---------------------------------------------------------------- HERESY 2511–2513 (Viktor 12.11.2026: «Сделай Чтеца ну… практически зеркалом
  // Музыканта… Но самое главное — не переборщить»): a reading's take as the Musician's: Play, Regenerate (read again with a new seed, straight into
  // the queue, the new take beside the old and its child in the family tree), Reuse, Voice and settings, Retake exactly, Only its text; the form as it
  // was kept once before it is poured over (↶ in the lectern's head); its passport and its menu speak of a reading, not of a song. What the run
  // had and this machine has not (a voice removed, an engine or a tier not here) is said aloud, never quietly replaced (the lab's form.missing)
  function UI(n) { return window.HeresyIcons && window.HeresyIcons.ui ? window.HeresyIcons.ui(n) : ""; }
  // HERESY 2922 (the Narrator's mockup of 18.11.2026, Viktor's «обеими руками и ногами»: «Режиссёрская строка от Писателя. Одна строка на окно: о чём весь
  // текст и как его читать. Пишет модель Писателя по всему тексту кнопкой ✨, правишь ты. Drama получает её как стиль в начале каждого прохода»): ✨ by the
  // style of an engine with a free-form line (Drama 3): the Writer's pick (window.ruachChat, Engine → Writer) reads the whole text and writes one line on
  // how to read it, in English (the engine's own placeholder is English), at most the style's length; it goes into the style, kept for the engine as a
  // line typed is, and the engine hears it before every piece as before (lab/reader.py said). A style there already is replaced only when asked
  function writeDirection() {
    var e = engine(), chat = window.ruachChat, text = $("rdText").value.trim(), sty = e && e.style, max = (sty && sty.max) || 160, b = $("rdStyleWrite");
    if (!sty || sty.kind !== "bracket" || b.disabled) return;
    if (!text) { toast(E("reader.empty"), "bad"); return; }
    if (!chat || !chat.complete) { toast(E("reader.dir.none"), "bad"); return; }
    var had = $("rdStyle").value.trim();
    b.disabled = true; b.classList.add("is-wait");
    var sys = "You direct an audiobook reading. Read the whole text and write ONE line in English, at most " + max + " characters, telling the narrator how to read it: " +
      "the mood, the pace, the colour of the voice and what the text is about. Plain words separated by commas; no quotes, no brackets, no explanation, nothing else.";
    Promise.resolve(chat.refresh ? chat.refresh() : null).then(function (s) {
      if (!s || !s.configured || !s.available || !s.use) throw new Error(E("reader.dir.none"));
      return chat.complete([{ role: "system", content: sys }, { role: "user", content: text.slice(0, 24000) }], s.use, 400, null, 0.6);
    }).then(function (r) {
      var c = r && r.choices && r.choices[0] && r.choices[0].message ? String(r.choices[0].message.content || "") : "";
      var got = (c.replace(/<think>[\s\S]*?<\/think>/g, "").split("\n").map(function (l) { return l.trim(); }).filter(Boolean)[0] || "")
        .replace(/^["'«“\[(]+|["'»”\])]+$/g, "").trim().slice(0, max).trim();
      if (!got) throw new Error(E("reader.dir.empty"));
      var put = function () { $("rdStyle").value = got; keep("yue2.readerStyle." + e.id, got); $("rdStyle").focus(); toast(E("reader.dir.done")); };
      if (had && had !== got && window.HeresyDialog) return window.HeresyDialog.confirm(fill("reader.dir.replace", { 0: had, 1: got }), { ok: E("reader.dir.use") }).then(function (yes) { if (yes) put(); });
      put();
    }).catch(function (err) { toast(fill("reader.dir.fail", { 0: (err && err.message) || err }), "bad"); })
      .then(function () { b.disabled = false; b.classList.remove("is-wait"); });
  }
  window.ruachReaderDirection = writeDirection;   // for the checks
  function ib(icon, id, label, tip, extra) {
    var g = UI(icon);
    return '<button type="button" class="btn ghost small icon-only rd-ib"' + (id ? ' id="' + id + '"' : "") + ' aria-label="' + esc(label) + '" data-tip="' + esc(tip || label) + '"' + (extra || "") + ">" +
      (g || esc(label)) + "</button>";
  }
  function byTake(name) { return api("/reader/run?take=" + encodeURIComponent(name)); }
  function titleOf(name) {
    var HC = window.HeresyCollection, row = HC && HC.row ? HC.row(name) : null, t = window.ruachFindTakeFull ? window.ruachFindTakeFull(name) : null;
    return (row && row.title) || (t && t.title) || name;
  }
  function toRoom() { if (document.body.dataset.tab !== "read" && $("tabRead")) $("tabRead").click(); }
  function voiceRef(id) {                                // a run's voice as the pickers hold it; null: no longer here
    if (!id) return "";
    if (st.voices.some(function (v) { return v.id === id; })) return "v:" + id;
    var g = vgroups().filter(function (x) { return x.centre === id; })[0];
    return g ? "g:" + g.id : null;
  }
  var PREV_KEY = "yue2.readerFormPrev";
  function formNow() {
    var e = engine();
    return { text: $("rdText").value, title: fullTitle(), mode: st.mode, split: $("rdSplit").value, tags: $("rdTags").checked, engine: e ? e.id : "",
      voice: $("rdVoice").value, cast: JSON.parse(JSON.stringify(st.cast || {})), lang: $("rdLang").value, style: $("rdStyle").value, stress: $("rdStress").checked,
      glyphs: $("rdGlyphs").checked, card: $("rdCard").value, tier: $("rdTier").value, temperature: $("rdTemp").value, top_k: $("rdTopk").value, top_p: $("rdTopp").value, seed: $("rdSeed").value,
      gap: $("rdGap").value, turn_gap: $("rdTurnGap").value, hear: $("rdHear").checked, par_voices: pvList().refs };   // HERESY 2947
  }
  // the form from what is kept: every picker the room paints from the browser's memory (engine, card, tier, voice, style, mode and its tags,
  // the cast), the rest set in place; a field left undefined is left as it is
  function formSet(f) {
    var has = function (id) { return st.engines.some(function (e) { return e.id === id; }); };
    if (f.engine != null && has(f.engine)) keep("yue2.readerEngine", f.engine);
    var eid = f.engine != null && has(f.engine) ? f.engine : (engine() || {}).id;
    if (f.mode) { st.mode = f.mode === "dialog" ? "dialog" : "narration"; keep("yue2.readerMode", st.mode); }
    if (f.tags != null) keep("yue2.readerTags." + st.mode, f.tags ? "1" : "0");
    if (f.voice != null) keep("yue2.readerVoice", f.voice);
    if (f.cast) { st.cast = JSON.parse(JSON.stringify(f.cast)); keep("yue2.readerCast", JSON.stringify(st.cast)); if ($("rdCast")) $("rdCast").dataset.key = ""; }
    if (f.card != null && f.card !== "") keep("yue2.readerCard", String(f.card));
    if (f.tier && eid) keep("yue2.readerTier." + eid, f.tier);
    if (f.style != null && eid) keep("yue2.readerStyle." + eid, f.style);
    if (f.text != null) { $("rdText").value = f.text; keep("yue2.readerText", String(f.text).slice(0, 200000)); }
    if (f.text != null && Array.isArray(f.par_voices)) {   // HERESY 2947: the paragraphs' voices with the text they were chosen for
      pv.list = paras(f.text).map(function (p, i) { return { head: p.head, ref: String(f.par_voices[i] || "") }; });
      pvSave();
    }
    if (f.title != null) setTitle(f.title);
    [["split", "rdSplit"], ["temperature", "rdTemp"], ["top_k", "rdTopk"], ["top_p", "rdTopp"], ["gap", "rdGap"], ["turn_gap", "rdTurnGap"]].forEach(function (p) {   // 2921: top_p
      if (f[p[0]] == null || f[p[0]] === "") return;
      $(p[1]).value = String(f[p[0]]);
      keep("yue2.reader." + p[1], $(p[1]).value);
    });
    if (f.lang != null) { $("rdLang").value = f.lang; if ($("rdLang").selectedIndex < 0) $("rdLang").value = "auto"; keep("yue2.readerLang", $("rdLang").value); }
    if (f.stress != null) { $("rdStress").checked = !!f.stress; keep("yue2.readerStress", f.stress ? "" : "0"); }
    if (f.hear != null) { $("rdHear").checked = !!f.hear; keep("yue2.readerHear", f.hear ? "" : "0"); }
    if (f.glyphs != null) { $("rdGlyphs").checked = !!f.glyphs; keep("yue2.readerGlyphs", f.glyphs ? "1" : ""); }
    if (f.seed !== undefined) $("rdSeed").value = f.seed == null ? "" : String(f.seed);
    paintForm();
    count();
  }
  function paintBack() { if ($("rdFormBack")) $("rdFormBack").hidden = !recall(PREV_KEY); }
  function formBack() {
    var f = json(recall(PREV_KEY), null);
    if (!f) return;
    formSet(f);
    keep(PREV_KEY, ""); paintBack();
    toast(E("reader.formBackDone"), "good");
  }
  // how: reuse (all of it, the seed empty), base (voices and settings, the form's text and title stay), retake (all of it, the seed too), text
  function pour(name, how) {
    return byTake(name).then(function (r) {
      var f = r.form || {}, miss = f.missing || {}, said = [], v = {}, labels = f.voice_labels || {};
      var all = how === "reuse" || how === "retake";
      if (all || how === "text") { v.text = f.text || ""; v.title = f.title || ""; }
      if (all || how === "base") {
        if (miss.engine) said.push(RETIRED[miss.engine] ? fill("reader.engineRetired", { 0: RETIRED[miss.engine] }) : fill("reader.engineGone", { 0: miss.engine }));   // 3094
        else {
          v.engine = f.engine; v.style = f.style; v.card = f.card;
          if (miss.tier) said.push(fill("reader.tierGone", { 0: miss.tier })); else v.tier = f.tier;
        }
        ["mode", "split", "tags", "lang", "stress", "glyphs", "hear", "temperature", "top_k", "top_p", "gap", "turn_gap"].forEach(function (k) { v[k] = f[k]; });   // 2921: top_p
        var ref = function (id, who) { var x = voiceRef(id); if (x === null) { said.push(fill("reader.voiceGone", { 0: labels[who] || id })); x = ""; } return x; };
        v.voice = ref(f.voice, "");
        v.cast = {};
        Object.keys(f.voices || {}).forEach(function (s) { v.cast[s] = ref(f.voices[s], s); });
        if (all) v.par_voices = (f.par_voices || []).map(function (x) {   // HERESY 2947: a paragraph's voice gone from here: said, the paragraph as above
          if (/^v:/.test(x) && !st.voices.some(function (w) { return "v:" + w.id === x; })) { said.push(fill("reader.voiceGone", { 0: labels["\u00b6" + x] || x.slice(2) })); return ""; }
          return x;
        });
        // the engine's own voice is born of the seed: Voice and settings keeps it then, else the voice would not be the one taken
        var own = f.mode === "dialog" ? Object.keys(f.voices || {}).some(function (s) { return !f.voices[s]; }) : !f.voice;
        v.seed = how === "retake" || (how === "base" && own) ? f.seed : "";
      }
      keep(PREV_KEY, JSON.stringify(formNow()));
      formSet(v);
      paintBack();
      toRoom();
      toast(fill("reader.formIn", { 0: f.title || titleOf(name) }), "good");
      said.forEach(function (w) { toast(w, "bad"); });
      return how;
    }).catch(function (e) { toast(e.message, "bad"); });
  }
  function intoForm(name) {
    var last = recall("yue2.openInReader") || "reuse";
    var items = [["reuse", "reader.reuse", "reader.reuse.tip"], ["base", "reader.base", "reader.base.tip"], ["retake", "reader.retake", "reader.retake.tip"],
      ["text", "reader.textOnly", "reader.textOnly.tip"]].map(function (x) { return { value: x[0], label: E(x[1]), note: E(x[2]), words: true, current: x[0] === last }; });
    return window.HeresyDialog.choose(E("reader.intoForm") + "\n\n" + fill("reader.intoForm.note", { 0: titleOf(name) }), items, { cancel: E("reader.own.cancel") }).then(function (v) {
      if (!v) return null;
      keep("yue2.openInReader", v);
      return pour(name, v);
    });
  }
  function regen(name) {
    return api("/regen", { names: [name] }).then(function (d) {
      var x = (d.regen || [])[0] || {};
      if (x.error) throw new Error(x.error);
      if (x.reader) st.watch[x.reader] = true;
      toast(fill("reader.regen.landed", { 0: titleOf(name) }), "good");
      poll(true);
    }).catch(function (e) { toast(e.message, "bad"); });
  }
  function playTake(name) {
    if (window.ruachPlayNamed) return window.ruachPlayNamed(name);
    if (window.ruachOpenTake) window.ruachOpenTake(name);
  }
  function fixFrom(name) {
    return byTake(name).then(function (r) { toRoom(); return fixOpen(r.id); }).catch(function (e) { toast(e.message, "bad"); });
  }
  // the reading's text into the Writer: the document it was read from gets it as a new version, else a new reading (lab writer.py from_reader)
  function toWriter(name) {
    return byTake(name).then(function (r) {
      var f = r.form || {};
      return api(scoped("/writer"), { op: "from_reader", text: f.text || "", title: f.title || "", doc: (r.facts || {}).doc || "" });
    }).then(landInWriter).catch(function (e) { toast(e.message, "bad"); });
  }
  // HERESY 2862: a reading sent with a title kept in the Writer under it, the text before it a version (never written over); a refusal said
  function keepVersion(title, text, style) {
    if (!String(title || "").trim() || !String(text || "").trim()) return;
    api(scoped("/writer"), { op: "reader_keep", title: title, text: text, style: style || "" }).then(function (d) {
      if (d && d.kept) toast(tw("reader.ver.kept", { "#0": title }), "good");
      var W = window.HeresyWriter;
      if (W && W.reload) W.reload();
    }).catch(function (e) { toast(tw("reader.ver.err", { "#0": e.message }), "bad"); });
  }
  function openVersions() {
    var t = fullTitle();
    if (!t) { toast(E("reader.ver.untitled"), "bad"); $("rdTitle").focus(); return; }   // HERESY 3571
    api(scoped("/writer"), { op: "reader_find", title: t }).then(function (d) {
      if (!d || !d.doc) { toast(tw("reader.ver.none", { "#0": t }), "bad"); return; }
      var W = window.HeresyWriter, tab = document.querySelector('#tabs [data-tab="write"]');
      if (tab) tab.click();
      if (W && W.open) Promise.resolve(W.open(d.doc.id)).then(function () { if (W.showVersions) W.showVersions(); });
    }).catch(function (e) { toast(e.message, "bad"); });
  }
  function landInWriter(d) {
      var doc = (d && d.doc) || {}, W = window.HeresyWriter;
      toast(fill("reader.toWriter.done", { 0: doc.title || "" }), "good");
      if (W && W.reload) W.reload();
      if (W && typeof W.open === "function" && doc.id) { var tab = document.querySelector('#tabs [data-tab="write"]'); if (tab) tab.click(); W.open(doc.id); }
  }
  // HERESY 2608 (Viktor 13.11.2026: the Writer's «Из Чтеца» and «Версии Чтеца»): the form's text now, or any reading's, into the notebook
  function formToWriter() {
    var t = $("rdText"), ti = $("rdTitle"), text = t ? t.value : "";
    if (!text.trim()) { toast(E("reader.toWriter.empty"), "bad"); return Promise.resolve(null); }
    return fromDoc(text).then(function (id) { return api(scoped("/writer"), { op: "from_reader", text: text, title: ti ? fullTitle() : "", doc: id }); }).then(function (d) {
      if (d && d.doc && d.doc.id) keep(DOC_KEY, d.doc.id);
      return landInWriter(d);
    }).catch(function (e) { toast(e.message, "bad"); });
  }
  function runsToWriter() {
    return api("/reader/runs").then(function (d) {
      var runs = (d.runs || []).filter(function (r) { return r.form && (r.form.text || "").trim(); });
      if (!runs.length) { toast(E("reader.versions.none"), "bad"); return null; }
      var label = function (r) { var f = r.form, s = (f.title || "").trim() || f.text.replace(/\[[^\]]*\]/g, " ").replace(/\s+/g, " ").trim().slice(0, 60); return s; };
      var when = function (r) { var m = /^(\d{4})(\d\d)(\d\d)-(\d\d)(\d\d)/.exec(r.id || ""); return m ? m[3] + "." + m[2] + "." + m[1] + " " + m[4] + ":" + m[5] : ""; };
      return window.HeresyDialog.choose(E("reader.versions.title"), runs.map(function (r) {
        return { value: r.id, label: label(r), note: when(r) + " · " + r.form.text.length + " " + E("reader.versions.chars") };
      }), { filter: runs.length > 8 }).then(function (id) {
        var r = runs.filter(function (x) { return x.id === id; })[0];
        if (!r) return null;
        return api(scoped("/writer"), { op: "from_reader", text: r.form.text, title: r.form.title || "", doc: (r.facts || {}).doc || "" }).then(landInWriter);
      });
    }).catch(function (e) { toast(e.message, "bad"); });
  }
  // the take's menu in the Library (app.js takeMenu asks for these on a reading's take)
  function menuItems(name) {
    var go = function (how) { return function () { pour(name, how); }; };
    return {
      regen: { icon: "⟳", label: E("reader.regen.menu"), items: [
        { icon: "⟳", label: E("reader.again.menu"), hint: E("reader.again.hint"), action: function () { regen(name); } },
        { sep: true },
        { label: E("reader.reuse"), hint: E("reader.reuse.hint"), action: go("reuse") },
        { label: E("reader.base"), hint: E("reader.base.hint"), action: go("base") },
        { label: E("reader.retake"), hint: E("reader.retake.hint"), action: go("retake") },
        { label: E("reader.textOnly"), action: go("text") },
        { sep: true },
        { label: E("reader.fixPieces"), action: function () { fixFrom(name); } }
      ] },
      open: { icon: "🗣", label: E("reader.openIn"), room: E("reader.room"), action: function () { intoForm(name); } },
      writer: { icon: "✒", label: E("reader.toWriter"), hint: E("reader.toWriter.hint"), action: function () { toWriter(name); } }
    };
  }
  // the take's passport: the reading, its voice, its engine, its seed and sampling, what the ear heard; the settings from its run (all of them),
  // what its request keeps where the run is gone
  function passport(name, back, close, q, t) {
    var box = back.querySelector(".ds-box"), rq = (q && q.reader) || {};
    return byTake(name).then(function (r) { return r; }, function () { return null; }).then(function (r) {
      var f = (r && r.form) || {}, x = (r && r.facts) || {};
      var val = function (k) { return f[k] != null ? f[k] : rq[k]; };
      var kv = function (k, v, words) { return v === undefined || v === null || v === "" ? "" : '<div class="ds-kv"><span>' + esc(E(k)) + "</span><b" + (words ? "" : ' translate="no"') + ">" + esc(v) + "</b></div>"; };
      var yes = function (b) { return b == null ? "" : E(b ? "reader.ps.yes" : "reader.ps.no"); };
      var grp = function (k, rows) { rows = rows.join(""); return rows ? '<div class="ds-group"><div class="peek-cap">' + esc(E(k)) + "</div>" + rows + "</div>" : ""; };
      var vl = (r && r.form && r.form.voice_labels) || rq.voice_labels || {}, mode = val("mode");
      var who = Object.keys(vl).filter(function (s) { return s || mode !== "dialog"; }).map(function (s) { return (/^\u00b6/.test(s) ? "\u00b6 " : s ? s + ": " : "") + vl[s]; }).join(" · ");
      var text = f.text != null ? f.text : (q.lyrics || ""), book = x.book, tier = r && r.tier ? r.tier.quant : (rq.tier && rq.tier.quant) || "";
      var parts = book && book.parts && book.parts.length ? '<div class="peek-cap">' + esc(E("reader.ps.parts")) + "</div>" + book.parts.map(function (p) {
        return '<div class="ds-kv"><span translate="no">' + esc(p.k + ". " + (p.title || "")) + '</span><b class="mono">' + (p.seconds ? esc(mmss(p.seconds)) : "") + "</b></div>"; }).join("") : "";
      box.innerHTML = '<div class="ds-head"><div><div class="sheet-title" translate="no">' + esc(titleOf(name)) + '</div><div class="coll-meta mono" translate="no">' + esc(name) + "</div>" +
        '<div class="coll-meta">' + (t && t.seconds ? "<span>" + esc(mmss(t.seconds)) + "</span>" : "") + (q.parent ? ' · <span translate="no">← ' + esc(q.parent) + "</span>" : "") + "</div></div>" +
        '<span class="spacer"></span>' +
        ib("refresh", "", E("reader.again"), E("reader.again.tip"), ' data-ps="again"') + ib("to-left", "", E("reader.reuse"), E("reader.reuse.tip"), ' data-ps="reuse"') +
        ib("sliders-horizontal", "", E("reader.base"), E("reader.base.tip"), ' data-ps="base"') + ib("wrench", "", E("reader.fix"), E("reader.fix.tip"), ' data-ps="fix"') +
        ib("corner-up-left", "", E("reader.intoForm"), E("reader.intoForm"), ' data-ps="form"') +   // HERESY 2565 (the UIX audit, item 53): an icon, as its neighbours
        ib("copy", "", E("reader.ps.copy"), E("reader.ps.copy"), ' data-ps="json"') + ib("x", "", E("reader.fix.close"), E("reader.fix.close"), ' data-ps="close"') + "</div>" +
        (r ? "" : '<p class="row-hint">' + esc(E("reader.ps.noRun")) + "</p>") +
        '<div class="ds-cols"><div class="ds-texts"><div class="peek-cap">' + esc(E("reader.text")) + " <em>" + esc(fill("reader.chars", { "#0": text.length })) + "</em></div>" +
        '<pre class="sheet-text ds-lyrics" dir="' + ((text.match(/[\u0590-\u08FF]/g) || []).length * 2 > (text.match(/\p{L}/gu) || []).length ? "rtl" : "ltr") + '" translate="no">' + esc(text) + "</pre>" + parts + "</div>" +
        '<div class="ds-knobs">' +
        grp("reader.ps.reading", [kv("reader.mode", E(mode === "dialog" ? "reader.dialog" : "reader.narration"), true),
          mode === "dialog" ? "" : kv("reader.split", val("split") ? E(val("split") === "verse" ? "reader.verses" : "reader.sentences") : "", true),
          kv("reader.tags", yes(val("tags")), true), kv("reader.ps.pieces", r ? r.of : rq.of), kv("reader.ps.length", t && t.seconds ? mmss(t.seconds) : ""),
          kv("reader.ps.madeIn", x.read_s ? mmss(x.read_s) : rq.read_s ? mmss(rq.read_s) : ""),
          // HERESY 3361: the reading's real time (its audio over its «read in») and the device it read on, as a song's passport says them (app.js takeSpeed)
          window.ruachTakeSpeed && window.ruachTakeSpeed(t) ? '<div class="ds-kv" data-ps-rtf="1"><span>' + esc(E("reader.ps.rtf")) + "</span><b>" + window.ruachTakeSpeed(t).html(esc) + "</b></div>" : "",
          kv("reader.ps.lufs", x.lufs != null ? Number(x.lufs).toFixed(1) + " LUFS" : ""),
          book && book.k ? kv("reader.ps.part", book.k + " / " + book.of) : ""]) +
        grp("reader.voice", [kv("reader.voice", who), kv("reader.lang", val("lang")), kv("reader.style", val("style")), kv("reader.stress", yes(val("stress")), true),
          kv("reader.glyphs", yes(val("glyphs") == null ? null : !!val("glyphs")), true)]) +
        grp("reader.engine", [kv("reader.engine", (r && r.engine_label) || rq.engine_label || val("engine")), kv("reader.tier", tier), kv("reader.ps.where", x.where || rq.where, true),
          kv("reader.ps.credit", rq.credit)]) +
        grp("reader.ps.seed", [kv("reader.seed", val("seed")), kv("reader.temp", val("temperature")), kv("reader.topk", val("top_k")), kv("reader.topp", val("top_p")), kv("reader.gap", val("gap")),   // 2921
          mode === "dialog" ? kv("reader.turngap", val("turn_gap")) : "", f.bridge ? kv("reader.ps.bridge", yes(true), true) : "", kv("reader.ps.pieceChars", f.piece_chars)]) +
        grp("reader.ps.ear", [kv("reader.hear", yes(val("hear")), true), kv("reader.ps.cer", x.cer != null ? (100 * x.cer).toFixed(1) + " %" : ""), kv("reader.ps.rereads", x.rereads),
          kv("reader.ps.fixes", r && (r.fixes || []).length ? r.fixes.length : ""), kv("reader.ps.tails", x.tails)]) +
        grp("reader.ps.rest", [kv("reader.ps.never", q.no_train ? E("reader.ps.yes") : "", true), kv("reader.ps.from", x.parent_take ? x.parent_take + (x.parent_what ? " · " + x.parent_what : "") : ""),
          kv("reader.ps.workspace", x.workspace)]) +
        "</div></div>";
      box.addEventListener("click", function (e) {
        var b = e.target.closest("[data-ps]");
        if (!b) return;
        var a = b.dataset.ps;
        if (a === "close") return close();
        if (a === "again") { b.disabled = true; return regen(name); }
        if (a === "reuse" || a === "base") { close(); return pour(name, a); }
        if (a === "fix") { close(); return fixFrom(name); }
        if (a === "form") { close(); return intoForm(name); }
        if (a === "json") navigator.clipboard.writeText(JSON.stringify(q, null, 2)).then(function () { toast(E("reader.ps.copied")); }, function (err) { toast(err.message, "bad"); });
      });
    });
  }

  // ---------------------------------------------------------------- the room's hands
  function bind() {
    designBind();
    // HERESY 2883 (Viktor 15.11.2026: «Редактор текста Чтеца: спеллчекер и всё, что есть в редакторе лирики Музыканта»): the lyrics editor's hands
    // on the text, as a text read aloud (heresy-lyrics.js { reading: true }): the line numbers and marks, mcedit's keys, the spelling in the
    // text's language, the stress marks astray, the brackets linted, the [tags] drawn, the counts under the box; nothing a song alone has
    if (window.HeresyLyrics && !$("rdText").dataset.reading) window.HeresyLyrics.attach($("rdText"), { meter: $("rdTextMeter"), reading: true });
    $("rdText").addEventListener("lyr-drawn", function (e) { pvPaint(e.detail); });   // HERESY 2947: the voices beside the paragraphs, drawn with the box's rows
    acProvider.label = E("reader.ac.list");
    if (window.HeresyComplete) window.HeresyComplete.attach($("rdText"), acProvider);   // HERESY 2889
    $("rdText").value = recall("yue2.readerText") || "";
    setTitle(recall("yue2.readerTitle") || "");          // HERESY 3571; 2862 emptied both here, under a text that came back
    ["rdTitle", "rdTitleVer"].forEach(function (id) { ["input", "change"].forEach(function (k) { $(id).addEventListener(k, function () { setTimeout(keepTitle, 0); }); }); });
    ["rdTemp", "rdTopk", "rdTopp", "rdGap", "rdTurnGap", "rdSplit"].forEach(function (id) {   // HERESY 2921: top_p kept as the others
      var v = recall("yue2.reader." + id);
      if (v != null && v !== "") $(id).value = v;
      $(id).addEventListener("change", function () { keep("yue2.reader." + id, $(id).value); if (id === "rdSplit") pvPaint(); });
    });
    $("rdMode").addEventListener("change", function () {
      if (this.value === st.mode) return;
      st.mode = this.value === "dialog" ? "dialog" : "narration";
      keep("yue2.readerMode", st.mode);
      paintMode();
    });
    $("rdTags").addEventListener("change", function () { keep("yue2.readerTags." + st.mode, this.checked ? "1" : "0"); });
    $("rdRunsFailed").addEventListener("click", function () { keep("yue2.readerRunsFailed", recall("yue2.readerRunsFailed") !== "0" ? "0" : ""); paintRuns(); });   // HERESY 2401; 2514: a toggle
    $("rdFormBack").addEventListener("click", formBack);   // HERESY 2511
    $("rdEngNote").addEventListener("click", function (e) { if (!e.target.closest("a")) this.classList.toggle("is-open"); });
    window.addEventListener("ruach-lang", function () { paintPalette(); paintRuns(); });   // HERESY 2566: what the room put in the page's language itself, drawn again
    var tt = 0;
    $("rdText").addEventListener("input", function () {
      count();
      clearTimeout(tt);
      tt = setTimeout(function () { keep("yue2.readerText", $("rdText").value.slice(0, 200000)); paintCast(); tierLook(); }, 300);
      if (recall(PREV_KEY)) { keep(PREV_KEY, ""); paintBack(); }   // HERESY 2511: the text changed by hand, the form's way back let go
    });
    $("rdText").addEventListener("keydown", function (e) { if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) { e.preventDefault(); send(); } });
    $("rdVoice").addEventListener("change", function () { keep("yue2.readerVoice", this.value); voiceDelFace(); paintMoods(); });   // HERESY 3253: its moods
    $("rdVoiceEdit").addEventListener("click", function () { ownEdit(($("rdVoice").value || "").replace(/^v:/, "")); });   // HERESY 2885
    $("rdVoiceDel").addEventListener("click", function () {   // HERESY 2645: one's own voice put aside, asked first, recoverable
      var v = $("rdVoice").value, id = v.replace(/^v:/, ""), it = (st.voices || []).filter(function (x) { return x.id === id; })[0];
      if (!/^own-/.test(id) || !it) return;
      var ask = fill("reader.voice.del.ask", { 0: it.name });
      (window.HeresyDialog ? window.HeresyDialog.confirm(ask, { ok: E("reader.voice.del"), cancel: E("reader.own.cancel") }) : Promise.resolve(window.confirm(ask))).then(function (yes) {
        if (!yes) return;
        api("/reader/voice-remove", { id: id }).then(function () { toast(fill("reader.voice.del.done", { 0: it.name })); return voicesAgain(); }).then(voiceDelFace)
          .catch(function (x) { toast(x.message, "bad"); });
      });
    });
    voiceDelFace();
    $("rdEngine").addEventListener("change", function () { keep("yue2.readerEngine", this.value); paintCards(); paintPalette(); paintEngineExtras(); paintGo(); paintVoice(); paintCast(); designForm(); });
    $("rdLang").value = recall("yue2.readerLang") || "auto";
    $("rdGreek").value = recall("yue2.readerGreek") === "monotonic" ? "monotonic" : "polytonic";   // HERESY 2696
    $("rdGreek").addEventListener("change", function () { keep("yue2.readerGreek", this.value === "monotonic" ? "monotonic" : null); });
    $("rdLang").addEventListener("change", paintGreek);
    $("rdWindow").checked = recall("yue2.readerWindow") === "1";   // HERESY 2698
    $("rdWindow").addEventListener("change", function () { keep("yue2.readerWindow", this.checked ? "1" : null); });
    $("rdEngine").addEventListener("change", paintWindow);
    $("rdMode").addEventListener("change", paintWindow);   // HERESY 2699
    $("rdScene").checked = recall("yue2.readerScene") === "1";
    $("rdScene").addEventListener("change", function () { keep("yue2.readerScene", this.checked ? "1" : null); });
    $("rdText").addEventListener("input", function () { if ($("rdLang").value === "auto") paintGreek(); });
    setTimeout(paintGreek, 0);
    if ($("rdLang").selectedIndex < 0) $("rdLang").value = "auto";
    $("rdLang").addEventListener("change", function () { keep("yue2.readerLang", this.value); if (!$("rdDictBack").hidden) loadDict(); });
    $("rdStress").checked = recall("yue2.readerStress") !== "0";
    $("rdHear").checked = recall("yue2.readerHear") !== "0";
    $("rdHear").addEventListener("change", function () { keep("yue2.readerHear", this.checked ? "" : "0"); });
    $("rdStress").addEventListener("change", function () { keep("yue2.readerStress", this.checked ? "" : "0"); });
    $("rdStyle").addEventListener("change", function () { var e = engine(); if (e) keep("yue2.readerStyle." + e.id, this.value.trim()); });
    $("rdStyleWrite").addEventListener("click", function (ev) { ev.preventDefault(); ev.stopPropagation(); writeDirection(); });   // HERESY 2922
    $("rdCheck").addEventListener("click", checkStress);
    $("rdTr").addEventListener("toggle", function () { if (this.open) trList(); });
    trPacks();                                       // HERESY 2955
    $("rdGlyphs").checked = recall("yue2.readerGlyphs") === "1";
    $("rdGlyphs").addEventListener("change", function () { keep("yue2.readerGlyphs", this.checked ? "1" : ""); });
    $("rdGmapOpen").addEventListener("click", function () { ovlOpen("rdGmapBack", "rdGmFind"); if (!gm.dirty) gmapLoad(); });
    $("rdGmapClose").addEventListener("click", function () { ovlClose("rdGmapBack"); });
    ovlBind("rdGmapBack");
    $("rdGmapSave").addEventListener("click", gmapSave);
    $("rdGmapUndo").addEventListener("click", gmapUndo);   // HERESY 2376
    $("rdGmapReset").addEventListener("click", gmapReset);
    $("rdGmView").addEventListener("click", gmView);
    $("rdGmFind").addEventListener("input", gmDraw);
    $("rdGmTry").addEventListener("input", gmCheck);
    $("rdGmAdd").addEventListener("click", function () {
      gm.rows.push({ raw: "", rule: true, edited: true, kind: "lit", what: "", "with": "", note: "" });
      $("rdGmFind").value = "";
      gmDraw(); gmEdited();
      var w = $("rdGmWrap"), last = $("rdGmRows").lastElementChild;
      w.scrollTop = w.scrollHeight;
      if (last) last.querySelector('[data-gm="what"]').focus();
    });
    $("rdGmRows").addEventListener("input", function (e) {
      var tr = e.target.closest("tr[data-i]"), k = e.target.dataset.gm;
      if (!tr || !k) return;
      if (k === "block") {                                 // HERESY 2884: the run's lines replaced by the field's, the rows after it renumbered
        var a = +tr.dataset.i, n = +tr.dataset.n, lines = e.target.value.replace(/\r/g, "").split("\n"), d = lines.length - n;
        gm.rows.splice.apply(gm.rows, [a, n].concat(lines.map(function (l) { return { raw: l, rule: false }; })));
        tr.dataset.n = lines.length;
        e.target.rows = Math.min(12, lines.length);
        if (d) for (var nx = tr.nextElementSibling; nx; nx = nx.nextElementSibling) nx.dataset.i = +nx.dataset.i + d;
        gmMark(); gmEdited();
        return;
      }
      var r = gm.rows[+tr.dataset.i];
      if (k === "raw") r.raw = gmClean(e.target.value).replace(/^ +$/, "");
      else r[k] = gmClean(e.target.value);
      r.edited = true;
      gmEdited();
    });
    $("rdGmRows").addEventListener("change", function (e) {   // HERESY 2884: a rule written into a run of comments becomes a row when the field is left
      if (e.target.dataset.gm === "block") { var bt = e.target.closest("tr"), ba = +bt.dataset.i, bn = +bt.dataset.n, parsed = gmRows(e.target.value + "\n");
        if (parsed.some(function (x) { return x.rule; })) { gm.rows.splice.apply(gm.rows, [ba, bn].concat(parsed)); gmDraw(); gmEdited(); } return; }
      if (e.target.dataset.gm === "kind") { var r = gm.rows[+e.target.closest("tr").dataset.i]; r.kind = e.target.value; r.edited = true; gmEdited(); } });
    $("rdGmRows").addEventListener("click", function (e) {
      var b = e.target.closest("[data-gm-del]"), btr = b && b.closest("tr[data-i]");
      if (!b || !btr) return;
      gm.rows.splice(+btr.dataset.i, +(btr.dataset.n || 1));   // HERESY 2884: a run of comments goes whole
      gm.errs = {}; gm.hits = {};
      gmDraw(); gmEdited();
    });
    $("rdGmapText").addEventListener("input", gmEdited);
    $("rdGmapText").addEventListener("keydown", function (e) {   // Tab writes the field's separator here, as in his table
      if (e.key !== "Tab" || e.shiftKey || e.ctrlKey || e.altKey || e.metaKey) return;
      e.preventDefault();
      var a = this.selectionStart, b = this.selectionEnd;
      this.value = this.value.slice(0, a) + "\t" + this.value.slice(b);
      this.selectionStart = this.selectionEnd = a + 1;
    });
    $("rdTrGo").addEventListener("click", trSend);
    $("rdSetup").addEventListener("click", function (e) {   // HERESY 2374: the Engine's tier fetches the model and builds the server; Engine → Models shows it
      var b = e.target.closest("#rdSetupGo");
      if (!b) return;
      b.disabled = true;
      api(scoped("/weights/fetch"), { tier: b.dataset.tier }).then(function () { toast(E("reader.setup.started")); })
        .catch(function (x) { b.disabled = false; toast(x.message, "bad"); });
    });
    $("rdTrClean").addEventListener("click", trClean);
    $("rdTrUse").addEventListener("click", trUse);
    $("rdTrLang").value = recall("yue2.readerTrLang") || "auto";
    if ($("rdTrLang").selectedIndex < 0) $("rdTrLang").value = "auto";
    $("rdTrLang").addEventListener("change", function () { keep("yue2.readerTrLang", this.value); });
    $("rdTrMode").value = recall("yue2.readerTrMode") === "proof" ? "proof" : "every";   // HERESY 2376
    $("rdTrMode").addEventListener("change", function () { keep("yue2.readerTrMode", this.value === "proof" ? "proof" : ""); });
    $("rdTrList").addEventListener("click", function (e) {
      var b = e.target.closest("[data-tr-act]"), row = e.target.closest("[data-tr]");
      if (!b || !row) return;
      var id = row.dataset.tr;
      if (b.dataset.trAct === "open") { trShow(id); return; }
      var name = (row.querySelector(".rd-tr-name") || {}).textContent || id;
      window.HeresyDialog.confirm(fill("reader.tr.removeAsk", { 0: name }), { ok: E("reader.tr.remove") }).then(function (yes) {
        if (!yes) return;
        api("/reader/transcript-remove", { id: id }).then(function () { if (trOpen && trOpen.id === id) { trOpen = null; $("rdTrOut").hidden = true; } trList(); })
          .catch(function (x) { toast(x.message, "bad"); });
      });
    });
    $("rdCheckOut").addEventListener("click", function (e) { var b = e.target.closest("[data-homo]"); if (b) placeHomograph(b.dataset.homo, b.dataset.form); });
    // HERESY 2884: the two windows; the glyph map read again when opened unless it holds edits not saved
    $("rdDictOpen").addEventListener("click", function () { ovlOpen("rdDictBack", "rdDictWord"); loadDict(); });
    $("rdDictClose").addEventListener("click", function () { ovlClose("rdDictBack"); });
    ovlBind("rdDictBack");
    $("rdDictAdd").addEventListener("click", function () {
      var w = $("rdDictWord").value.trim(), f = $("rdDictForm").value.trim();
      if (!w || !f) { $(w ? "rdDictForm" : "rdDictWord").focus(); return; }   // HERESY 3571: the field that waits
      dictPut(w, f).then(function () { $("rdDictWord").value = ""; $("rdDictForm").value = ""; }).catch(function (e) { toast(e.message, "bad"); });
    });
    ["rdDictWord", "rdDictForm"].forEach(function (id) { $(id).addEventListener("keydown", function (e) { if (e.key === "Enter" && !e.isComposing) { e.preventDefault(); $("rdDictAdd").click(); } }); });   // HERESY 3571
    $("rdDictList").addEventListener("click", function (e) { var b = e.target.closest("[data-unword]"); if (b) dictPut(b.dataset.unword, "").catch(function (x) { toast(x.message, "bad"); }); });
    $("rdSplitAdd").addEventListener("click", function () {   // HERESY 2344: [split] at the cursor, a part of a book after it
      var ta = $("rdText"), a = tagSpot(ta), tag = "\n\n[split]\n\n";
      ta.value = ta.value.slice(0, a).replace(/\s+$/, "") + tag + ta.value.slice(a).replace(/^\s+/, "");
      ta.dispatchEvent(new Event("input"));
      ta.focus();
      var at = ta.value.indexOf(tag, Math.max(0, a - 4)) + tag.length;
      ta.setSelectionRange(at, at);
    });
    $("rdTagSuggest").addEventListener("click", tagSuggest);   // HERESY 2694
    $("rdPause").addEventListener("click", function () {   // HERESY 2334: a pause tag at the cursor, its seconds selected to type over
      var ta = $("rdText"), a = tagSpot(ta), pre = a > 0 && !/\s$/.test(ta.value.slice(0, a)) ? " " : "";
      ta.value = ta.value.slice(0, a) + pre + "[pause:1s]" + ta.value.slice(a);
      ta.dispatchEvent(new Event("input"));
      ta.focus();
      ta.setSelectionRange(a + pre.length + 7, a + pre.length + 8);
    });
    $("rdFix").addEventListener("input", function (e) {     // HERESY 2334: a pause after a piece changed by hand
      var g = e.target.closest("input[data-gi]");
      if (!g || !st.fix) return;
      st.gapEdits = st.gapEdits || {};
      var v = g.value.trim() === "" ? NaN : Math.round(Number(g.value) * 100) / 100;
      if (!isFinite(v) || v < 0 || v > 60) { g.classList.add("is-bad"); delete st.gapEdits[g.dataset.gi]; }
      else { g.classList.remove("is-bad"); st.gapEdits[g.dataset.gi] = v; }
      ["rdGapsHere", "rdGapsCopy"].forEach(function (id) { if ($(id)) $(id).disabled = !gapsAny(st.fix); });
    });
    $("rdFix").addEventListener("click", function (e) {
      var b = e.target.closest("[data-fx]");
      if (b) { fixAct(b.dataset.fx, b); return; }
      var w = e.target.closest("[data-word]");
      if (w) { wordVowels(+w.dataset.word); return; }
      var v = e.target.closest("[data-vk]");
      if (v) { setStress(+v.dataset.vk, +v.dataset.vi); return; }
      var row = e.target.closest(".rd-piece");
      if (row) { st.fixSel = +row.dataset.piece; paintFix(); }
    });
    $("rdCard").addEventListener("change", function () { keep("yue2.readerCard", this.value); $("rdTier").disabled = this.value === "cpu"; tierLook(); });
    $("rdTier").addEventListener("change", function () { var e = engine(); if (e) keep("yue2.readerTier." + e.id, this.value); gradeTier(); tierLook(); });
    $("rdOwnLang").addEventListener("change", function () { keep("yue2.readerOwnLang", this.value); });
    $("rdCast").addEventListener("change", function (e) {
      var sel = e.target.closest("select[data-spk]");
      if (!sel) return;
      st.cast[sel.dataset.spk] = sel.value;
      keep("yue2.readerCast", JSON.stringify(st.cast));
    });
    $("rdCast").addEventListener("click", function (e) {
      var b = e.target.closest("[data-listen]");
      if (!b) return;
      var sel = Array.prototype.filter.call($("rdCast").querySelectorAll("select[data-spk]"), function (x) { return x.dataset.spk === b.dataset.listen; })[0];
      if (sel) listen(sel.value, b);
    });
    $("rdListen").addEventListener("click", function () { listen($("rdVoice").value, this); });
    $("rdPalBody").addEventListener("click", function (e) {
      var b = e.target.closest(".rd-tag"), en = engine();
      if (!b || !en || !en.tags || !en.tags.groups) return;
      insertTag(en.tags.groups[+b.dataset.g], b.dataset.t);
    });
    $("rdGo").addEventListener("click", send);
    ["rdCut", "rdVers"].forEach(function (id) {          // HERESY 2903: kept in this browser
      var s = $(id), k = "yue2.reader." + id, v = recall(k);
      if (!s) return;
      if (v && Array.prototype.some.call(s.options, function (o) { return o.value === v; })) { s.value = v; if (s._hcPaint) s._hcPaint(); }
      s.addEventListener("change", function () { keep(k, s.value === s.options[0].value ? "" : s.value); });
    });
    // HERESY 2862: the version guarded as typed (digits and dots); a title typed with its version splits into the two; the title's versions in the Writer
    $("rdTitleVer").addEventListener("input", function () {
      var c = cleanVer(this.value);
      if (c !== this.value) { var at = Math.max(0, (this.selectionStart || 0) - (this.value.length - c.length)); this.value = c; this.setSelectionRange(at, at); }
    });
    $("rdTitleVer").addEventListener("change", function () { this.value = cleanVer(this.value).replace(/\.+$/, ""); });
    $("rdTitle").addEventListener("change", function () { var m = VER_TAIL.exec(this.value.trim()); if (m && !$("rdTitleVer").value) { this.value = m[1]; $("rdTitleVer").value = m[2]; } });
    $("rdVersions").addEventListener("click", openVersions);
    $("rdOwnOpen").addEventListener("click", function () {   // HERESY 2624: a window over the room, the warning first in it
      if (!$("rdOwnBack").hidden) { ovlClose("rdOwnBack"); return; }
      ownEditEnd();                                       // HERESY 2885: a new voice's window, never an edit's left over
      ownRuns();                                          // HERESY 3253: a reading of the room as the clip
      ovlOpen("rdOwnBack", "rdOwnName");
      ownTimes();
      requestAnimationFrame(ownDraw);
    });
    $("rdOwnCancel").addEventListener("click", function () { ovlClose("rdOwnBack"); });
    $("rdOwnFile").addEventListener("change", function () { ownLoad(this.files && this.files[0]); });
    $("rdOwnRun").addEventListener("change", function () { if (this.value) ownFromRun(this.value); });   // HERESY 3253
    $("rdMoodRow").addEventListener("click", function (e) {
      var b = e.target.closest("button");
      if (!b) return;
      if (b.dataset.moodTag) moodTag(b.dataset.moodTag);
      else if (b.dataset.moodPlay) moodListen(b.dataset.moodPlay, b);
      else if (b.dataset.moodAdd) moodOpen(b.dataset.moodAdd);
      else if (b.dataset.moodDel) moodDel(b.dataset.moodDel);
    });
    $("rdOwnKeep").addEventListener("click", ownSend);
    ownBind();
    ovlBind("rdOwnBack");
    $("rdRuns").addEventListener("click", function (e) {
      var b = e.target.closest("[data-act]"), card = e.target.closest(".rd-run");
      // HERESY 2882: like and dislike, the star, the shield and the note of the card's take, as the Musician's column does them (🔥 💎 and the
      // reaction are the Librarian's own, answered wherever they stand)
      var HCx = window.HeresyCollection, mk = e.target.closest("[data-lrate], [data-lfav], [data-lprot], [data-lnote]");
      if (mk && HCx) {
        e.stopPropagation();
        var nm = mk.dataset.name || mk.dataset.lnote, again = function () { paintRuns(); };
        if (mk.dataset.lrate) { var v = Number(mk.dataset.lrate); HCx.rate(nm, HCx.rating(nm) === v ? 0 : v).then(again, function (x) { again(); toast(x.message, "bad"); }); }
        else if (mk.dataset.lfav && HCx.favMany) HCx.favMany([nm]).then(again);
        else if (mk.dataset.lprot && HCx.protect) HCx.protect([nm], !HCx.isProtected(nm)).then(again);
        else if (mk.dataset.lnote && HCx.editNote) HCx.editNote(nm, ((card && card.querySelector(".rd-run-title")) || {}).textContent || "").then(again);
        return;
      }
      if (card && !b && !e.target.closest("a, button, input, select, textarea, audio, summary")) {   // HERESY 2381: the card itself
        if (card.classList.contains("is-shut")) openRun(card.dataset.id);
        else if (e.target.closest(".rd-run-head")) openRun("");
        return;
      }
      if (!b || !card) return;
      var take = card.dataset.take, act = b.dataset.act;
      if (act === "stop") api("/reader/stop", { id: card.dataset.id }).then(function () { poll(true); }).catch(function (x) { toast(x.message, "bad"); });
      else if (act === "play" && take) playTake(take);   // HERESY 2511
      else if (act === "again" && take) regen(take);
      else if ((act === "reuse" || act === "base") && take) pour(take, act);
      else if (act === "more" && take) { var br = b.getBoundingClientRect(); if (window.ruachTakeMenu) window.ruachTakeMenu(take, br.left, br.bottom + 4); }
      else if (act === "open" && take && window.ruachOpenTake) window.ruachOpenTake(take);
      else if (act === "reveal" && take && window.HeresyCollection && window.HeresyCollection.reveal) {   // the Librarian first, as the Musician's "Show in the Library" does: else the card was found in a room out of sight
        var lt = document.querySelector('.topbar button[data-tab="collection"]') || document.querySelector('button[data-tab="collection"]'); if (lt) lt.click();
        window.HeresyCollection.reveal(take);
      }
      else if (act === "fix") fixOpen(card.dataset.id);
      else if (act === "check" && take) checkTake(take);   // HERESY 2434
    });
    $("rdRuns").addEventListener("contextmenu", function (e) {   // HERESY 2511: a finished card's take, its whole menu, as a card in the Library
      var card = e.target.closest(".rd-run[data-take]");
      if (!card || !window.ruachTakeMenu || e.target.closest("input, textarea")) return;
      e.preventDefault();
      window.ruachTakeMenu(card.dataset.take, e.clientX, e.clientY);
    });
    // HERESY 2381: the head by the keyboard (Enter, Space); a control reached by Tab inside a shut card opens it, so what has the focus is in sight
    $("rdRuns").addEventListener("keydown", function (e) {
      var h = e.target.closest && e.target.closest(".rd-run-head");
      if (!h || (e.key !== "Enter" && e.key !== " ")) return;
      e.preventDefault();
      var card = h.closest(".rd-run");
      openRun(card.classList.contains("is-open") ? "" : card.dataset.id);
    });
    $("rdRuns").addEventListener("focusin", function (e) {
      var card = e.target.closest(".rd-run");
      if (card && card.classList.contains("is-shut") && !e.target.closest(".rd-run-head") && !e.target.closest(".take-extra")) openRun(card.dataset.id);   // 2882: a mark keeps it shut
    });
    $("rdFold").addEventListener("click", function () { var f = $("libFold"); if (f) f.click(); });   // HERESY 2882: the Studio's own fold
    gripsBind();
    paintMode();
    paintBack();
  }
  // HERESY 2881: the two grips between the form's three columns. The widths are kept as shares of the third column (fr), so a window of another
  // width keeps the proportions and never pushes a column under its least (the text 300 px, the narrow one 220, the voice and the engine 320)
  var COLS_KEY = "yue2.readerCols";
  function colsSet(f1, f2) {
    var body = $("rdFormBody");
    if (!body) return;
    if (!(f1 > 0 && f2 > 0)) { body.style.removeProperty("--rd-c1"); body.style.removeProperty("--rd-c2"); }
    else { body.style.setProperty("--rd-c1", f1.toFixed(3) + "fr"); body.style.setProperty("--rd-c2", f2.toFixed(3) + "fr"); }
    colsSay();
  }
  function colsNow() {   // the three columns as they are drawn
    var body = $("rdFormBody"), a = body && body.querySelector(".rd-lect"), b = body && body.querySelector(".rd-form-aid"), c = body && body.querySelector(".rd-form-side");
    if (!a || !b || !c) return null;
    var w = [a, b, c].map(function (x) { return x.getBoundingClientRect().width; });
    return w[0] > 0 && w[2] > 0 ? { c1: w[0], c2: w[1], c3: w[2], all: w[0] + w[1] + w[2] } : null;
  }
  function colsFit(c1, c2, all) {   // each its least; what the first two give up or take, the third gives or takes
    c1 = Math.max(300, c1); c2 = Math.max(220, c2);
    var over = c1 + c2 + 320 - all;
    if (over > 0) { var k = Math.min(over, c2 - 220); c2 -= k; over -= k; c1 = Math.max(300, c1 - over); }
    var c3 = Math.max(320, all - c1 - c2);
    return [c1 / c3, c2 / c3];
  }
  function colsSay() {
    var n = colsNow();
    [["rdGrip1", n ? n.c1 : 0], ["rdGrip2", n ? n.c1 + n.c2 : 0]].forEach(function (g) { var el = $(g[0]); if (el && n) el.setAttribute("aria-valuenow", String(Math.round(100 * g[1] / n.all))); });
  }
  function gripsBind() {
    var saved = String(recall(COLS_KEY) || "").split(",").map(Number);
    if (saved.length === 2) colsSet(saved[0], saved[1]);
    ["rdGrip1", "rdGrip2"].forEach(function (id, k) {
      var g = $(id), drag = null;
      if (!g) return;
      function move(from, dx) {   // the first grip moves the line after the text, the second the line after the narrow column; Hebrew mirrors it
        if (!from) return null;
        var d = getComputedStyle(g).direction === "rtl" ? -dx : dx;
        var f = k === 0 ? colsFit(from.c1 + d, from.c2 - d, from.all) : colsFit(from.c1, from.c2 + d, from.all);
        colsSet(f[0], f[1]);
        return f;
      }
      function end() {
        if (!drag) return;
        if (drag.f) keep(COLS_KEY, drag.f[0].toFixed(3) + "," + drag.f[1].toFixed(3));
        drag = null;
        g.classList.remove("is-drag"); document.body.classList.remove("rd-resizing");
      }
      g.addEventListener("pointerdown", function (e) {
        if (e.button !== 0) return;
        var n = colsNow();
        if (!n) return;
        e.preventDefault();
        drag = n; drag.x = e.clientX;
        try { g.setPointerCapture(e.pointerId); } catch (x) { /* a pointer the browser no longer has */ }
        g.classList.add("is-drag"); document.body.classList.add("rd-resizing");
      });
      g.addEventListener("pointermove", function (e) { if (drag) drag.f = move(drag, e.clientX - drag.x); });
      g.addEventListener("pointerup", end); g.addEventListener("pointercancel", end); g.addEventListener("lostpointercapture", end);
      g.addEventListener("dblclick", function () { keep(COLS_KEY, ""); colsSet(0, 0); });
      g.addEventListener("keydown", function (e) {
        var dx = e.key === "ArrowRight" ? 1 : e.key === "ArrowLeft" ? -1 : 0;
        if (!dx) return;
        e.preventDefault();
        var f = move(colsNow(), dx * (e.shiftKey ? 64 : 16));
        if (f) keep(COLS_KEY, f[0].toFixed(3) + "," + f[1].toFixed(3));
      });
    });
    window.addEventListener("resize", colsSay);
  }
  function openRun(id) {   // HERESY 2381: the accordion; the next paint of the runs draws the same (runHtml reads st.openRun)
    st.openRun = id || "";
    Array.prototype.forEach.call($("rdRuns").querySelectorAll(".rd-run"), function (c) {
      var on = !!id && c.dataset.id === id, h = c.querySelector(".rd-run-head");
      c.classList.toggle("is-open", on); c.classList.toggle("is-shut", !on);
      if (h) h.setAttribute("aria-expanded", on ? "true" : "false");
    });
  }

  // HERESY 2312 (Viktor 09.11.2026: credits in the Engine's About for Resemble Enhance and for Drama 3 with «Built with Fish Audio»): where the
  // Reader is, its models stand among the Studio's (About → Models in the Studio); a Studio without the Reader (a release, until it is turnkey)
  // names neither, as it runs neither
  // HERESY 2415 (Viktor 11.11.2026: Resemble Enhance credited only where it is installed): its line only when the lab offers the TTS Voice Upscaler
  // (its step there, its script and its Python with it; a release without the upscaler names it nowhere), asked once the About card is there
  function creditRe(ul) {
    if (!window.fetch) return;
    fetch("/lab/plugins", { priority: "low" }).then(function (r) { return r.ok ? r.json() : null; }).then(function (d) {
      var has = !!d && (d.plugins || []).some(function (p) { return (p.steps || []).some(function (s) { return s.id === "tts_upscale"; }); });
      if (!has || $("rdCreditRe")) return;
      var li = document.createElement("li"), after = $("rdCreditDrama");
      li.id = "rdCreditRe";
      li.innerHTML = '<a href="https://github.com/resemble-ai/resemble-enhance" target="_blank" rel="noopener noreferrer">' + esc(E("reader.credit.re")) + '</a><span class="about-where" translate="no">' + esc("github \u00b7 resemble-ai/resemble-enhance \u00b7 MIT") + "</span>";
      if (after && after.parentNode === ul) ul.insertBefore(li, after.nextSibling); else ul.appendChild(li);
    }).catch(function () { /* no lab: no upscaler to credit */ });
  }
  function credits() {
    var ul = document.querySelector("#aboutCard .about-col .about-cap + ul.about-links");
    if (!ul || $("rdCreditDrama")) return;
    creditRe(ul);                                    // HERESY 2415
    [["rdCreditDrama", "https://huggingface.co/fishaudio/drama-3", "reader.credit.drama", "hugging face \u00b7 fishaudio/drama-3 \u00b7 Fish Audio Community License \u00b7 Built with Fish Audio"],
     // HERESY 2374: the engine the Narrator reads through, and the Ukrainian stresses with every link of their source
     ["rdCreditAcpp", "https://github.com/0xShug0/audio.cpp", "reader.credit.acpp", "github \u00b7 0xShug0/audio.cpp \u00b7 Apache-2.0"],
     ["rdCreditUk", "https://github.com/lang-uk/ukrainian-word-stress", "reader.credit.uk", "github \u00b7 lang-uk/ukrainian-word-stress \u00b7 MIT \u00b7 ULIF, lcorp.ulif.org.ua/dictua"],
     // HERESY 2399: the Russian stresses, every form of Zaliznyak's dictionary unfolded from gramdict's data, and its non-commercial licence
     ["rdCreditRu", "https://github.com/gramdict/zalizniak-2010", "reader.credit.ru", "github \u00b7 gramdict/zalizniak-2010 \u00b7 CC BY-NC 4.0 \u00b7 \u00a9 Anna A. Zaliznyak"]].forEach(function (c) {
      var li = document.createElement("li");
      li.id = c[0];
      li.innerHTML = '<a href="' + c[1] + '" target="_blank" rel="noopener noreferrer">' + esc(E(c[2])) + '</a><span class="about-where" translate="no">' + esc(c[3]) + "</span>";
      ul.appendChild(li);
    });
  }

  credits();
  mount();
  window.HeresyReader = { reload: reload, poll: poll, state: function () { return st; }, speakers: speakers, insertTag: insertTag, mounted: function () { return !!$("view-read"); },
    fixOpen: fixOpen, detectLang: detectLang, withCase: withCase, take: intoReader };   // HERESY 2344: take(text, title)
  // HERESY 2511–2513: the Library's menu and passport ask the Narrator for a reading's own acts
  window.RuachReaderMirror = { pour: pour, regen: regen, intoForm: intoForm, toWriter: toWriter, formToWriter: formToWriter, runsToWriter: runsToWriter, fixFrom: fixFrom, passport: passport, menu: menuItems, play: playTake };
})();
