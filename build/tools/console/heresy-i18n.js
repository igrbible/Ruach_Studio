// HERESY 1148: the page in the user's language (Viktor, 01.10 and 03.10.2026). English is the page's own text and the
// default; Russian, Ukrainian, Belarusian, Greek, Spanish, Italian, French, Portuguese, German, Japanese, Chinese and Hebrew come from catalogs keyed by that English
// (heresy-i18n-LANG.js), so no module has to change to be translated: the text people read (text nodes, and the title,
// placeholder, aria-label, data-tip and alt attributes) is looked up as it appears, and again when the language changes.
// Hebrew, left out in October (Viktor: «не будем мучить интерфейс с перекладкой в RTL. Получится уродство»), came for 2.0.7 (HERESY 2331; Viktor
// 06.11.2026: «По Студии ивритом сам занимешься после среза 2.0.6»): right to left, its LANGS entry says dir: rtl and apply() sets <html dir>
// beside <html lang>; heresy-rtl.js mirrors the stylesheets' sides while it reads so, and keeps left to right what runs in time. Chinese was
// made and called off (Viktor, 03.10.2026: «Отмена по китайской») and came back on 11.10 with French, Portuguese, German and
// Japanese for 2.0.0 (HERESY 1379). Japanese and Chinese have no font of the page's own: html lang (ja, zh-CN) lets the browser
// take the system's CJK font for the glyphs the page's fonts lack, each language's own forms.
//
// The choice is the yue2.lang key: heresy-settings.js mirrors it into user/settings.json and reads it back before this
// runs, so F5 and a cleared browser keep the language. The head script hides the page for the moment the first pass
// takes (html.i18n-wait), so a reload does not flash English first.
//
// Never translated: what is under [translate="no"] (what the user wrote: titles, lyrics, notes, the log), the insides of
// script, style, textarea, code and pre, SVG (the logo has its own words, below), and any text the catalog lacks: it stays
// English, whole, rather than half translated. A catalog key may hold {0}…{9} for the parts that change (names, numbers);
// {#0}…{#9} take a number only, so "{#0} MB" never swallows a longer text that happens to end in MB. What a part holds is
// looked up too (a known word, or another pattern), and a translation may be the plural forms of its language
// ({ one, few, many, other }, chosen by Intl.PluralRules on the key's first number): 1 трек, 2 трека, 5 треков.
// A text whose line breaks show (its element under white-space: pre-line or pre-wrap: a dialog's message) keeps its lines:
// a key that holds it whole, else a line at a time, each line a sentence of its own (HERESY 1359).
(function () {
  "use strict";

  var LANGS = [
    { code: "en", name: "English", html: "en" },
    { code: "ru", name: "Русский", html: "ru" },
    { code: "uk", name: "Українська", html: "uk" },
    { code: "be", name: "Беларуская", html: "be" },
    { code: "el", name: "Ελληνικά", html: "el" },
    { code: "es", name: "Español", html: "es" },
    { code: "it", name: "Italiano", html: "it" },
    { code: "fr", name: "Français", html: "fr" },        // HERESY 1379
    { code: "pt", name: "Português", html: "pt-BR" },
    { code: "de", name: "Deutsch", html: "de" },
    { code: "ja", name: "日本語", html: "ja" },
    { code: "zh", name: "中文", html: "zh-CN" },
    { code: "he", name: "עברית", html: "he", dir: "rtl" }   // HERESY 2331: right to left (heresy-rtl.js)
  ];
  var KEY = "yue2.lang", ATTRS = ["title", "placeholder", "aria-label", "data-tip", "alt", "data-tip-head"];   // 1168: a tip's first line
  var SKIP = { SCRIPT: 1, STYLE: 1, TEXTAREA: 1, CODE: 1, PRE: 1, NOSCRIPT: 1, TEMPLATE: 1 };
  // what the user wrote or the machine said, kept as it is whatever its words: take titles and styles, notes, workspace
  // names, the logs, the Writer's documents, the cheat-sheet's style words and probe prompts (they go into a style)
  var KEEP = ".take-title, .take-style, .coll-title-text, .peek-title, .peek-style, .peek-note, .pb-sub, .coll-badge.w, " +
             "#logBody, #logDockBody, #logDockLast, .wr-item-title, .wr-take-title, .hi-tag, .hi-prompt, " +
             ".lyr-mirror, .lyr-tagsl, .tc-mirror";   // HERESY 1339: the lyrics' mirrors are the user's text, laid under the box to the letter
  var XHTML = "http://www.w3.org/1999/xhtml";
  var CAT = {}, PAT = {}, lang = "en", observer = null;
  // a number as the page writes it: 24576, 24,576, 24.576, 24 576. HERESY 1166: numbers follow the page's language, and the
  // no-break space of 24 576 is a plain one once norm() has run, so a plain space may part groups of three
  var NUM = "[-+]?\\d[\\d.,  ]*(?: \\d{3}(?!\\d)[\\d.,  ]*)*", NUM_RE = new RegExp("^" + NUM + "$");
  // HERESY 2372 (Viktor 22.10.2026: «Ни на один язык не переводим служебные теги, что у нас в промпте лирики идут в `[...]`»; 11.11.2026:
  // «`[Verse...` вырежь из словарей»): a section tag is a word of the model's prompt, never of the interface. Whole, bracketed or bare
  // ([Verse 2], [Chorus – Both voices], Pre-Chorus 2, Outro), it is never looked up, so no catalog key can turn it into another language
  // wherever the page shows it, a pattern's part included. Bare, only the words that are nothing but a tag: Instrumental, Solo and Fade
  // are the interface's own words too, and the places that show them as a section say translate="no"
  var TAG = /^(?:\[[^\[\]]+\]|(?:intro|verse|pre-?chorus|chorus|post-?chorus|final chorus|bridge|outro|interlude|hook|refrain|breakdown)(?: ?\d+)?(?: ?[\u2013\u2014:-] .*)?)$/i;
  var MISS = null, CUR = "";  // HERESY 1165: what the catalog lacks while RuachI18n.collect(true) is on, and where (a translator's tool)
  function where(el, attr) {   // the element as a short path: tag.class#id < its parent < its grandparent
    var out = [];
    for (var e = el, i = 0; e && e.nodeType === 1 && i < 3; e = e.parentNode, i++) {
      out.push(e.tagName.toLowerCase() + (e.id ? "#" + e.id : "") + (typeof e.className === "string" && e.className ? "." + e.className.trim().split(/\s+/).slice(0, 2).join(".") : ""));
    }
    return out.join(" < ") + (attr ? " @" + attr : "");
  }
  var SRC = new WeakMap();    // text node -> its English
  var MINE = new WeakMap();   // text node -> what this module last wrote into it
  var SRCA = new WeakMap();   // element -> { attribute: its English }
  var MINEA = new WeakMap();  // element -> { attribute: what this module last wrote }

  function known(code) { return LANGS.some(function (l) { return l.code === code; }); }
  function norm(s) { return String(s).replace(/\s+/g, " ").trim(); }   // the page source's line breaks and indents do not count
  function recall() { try { return localStorage.getItem(KEY) || ""; } catch (e) { return ""; } }
  // HERESY 1167 (Viktor: «авто обнаружение языка браузера при первом посещении или сброшенных куках»): no language kept
  // (a first visit, a cleared browser): the browser's own languages in their order, the first the page has; else English
  function detect() {
    var want = navigator.languages && navigator.languages.length ? navigator.languages : [navigator.language || "en"];
    for (var i = 0; i < want.length; i++) {
      var code = String(want[i] || "").toLowerCase().split("-")[0];
      if (LANGS.some(function (l) { return l.code === code; })) return code;
    }
    return "en";
  }

  // ---- the catalogs
  // a key's pattern: each place a named group (p0…p9), {#N} a number only (HERESY 1165). HERESY 2291: a place the key names
  // again («{1} − {0}: red where {1} is louder») is the same text there, a backreference to its first group; {#N} and {N}
  // of one index share that group too (the first one written decides what it takes). Two groups of one name threw
  // «Duplicate capture group name» and took the rest of the catalog with it.
  function keyPattern(en) {
    var seen = {};
    return new RegExp("^" + en.replace(/[.*+?^${}()|[\]\\]/g, "\\$&").replace(/\\\{(#?)(\d)\\\}/g, function (_, num, n) {
      if (seen[n]) return "\\k<p" + n + ">";
      seen[n] = 1;
      return "(?<p" + n + ">" + (num ? NUM : "[\\s\\S]+?") + ")";
    }) + "$");
  }
  function add(code, table) {
    var cat = CAT[code] || (CAT[code] = Object.create(null)), pat = PAT[code] || (PAT[code] = []);
    Object.keys(table).forEach(function (raw) {
      var en = norm(raw);
      if (/\{#?\d\}/.test(en)) {
        var re;
        try { re = keyPattern(en); } catch (e) {   // HERESY 2291: one key that will not compile costs only itself, and says so
          if (window.console) console.error("RuachI18n: " + code + " key left out, its pattern does not compile: " + JSON.stringify(raw) + " (" + e.message + ")");
          return;
        }
        // the longest fixed piece of the key: a text without it cannot match, so most texts skip the expression
        var lit = en.split(/\{#?\d\}/).sort(function (a, b) { return b.length - a.length; })[0];
        // HERESY 3572 (A-84): what a key holds in “…” is a name the user gave (a take, a workspace, a section, a document): it stands as written, «Instrumental»
        // too; the Studio's own names go into such quotes only in the lines of presets, styles, profiles and the queue
        var own = {};
        if (!/preset|style|profile|built.in|queue|cards|stopped at|the lab's job/i.test(en)) en.replace(/\u201c\{#?(\d)\}\u201d/g, function (_, n) { own[n] = 1; });
        // HERESY 3572 (the reader of 2.2.4): a place that is a member of the key's own sentence («{0} of {1}», «{0} failed: {1}», «from {0}») takes no piece of a
        // sentence of ours (prose, below); a long key («{0} ends at which moment (m:ss)? …») is sure of its line, and its place is a title. Free are a name in quotes, a count, a part between « · », and what a colon brings at the end (a program's own words)
        var fixed = en.replace(/\{#?\d\}/g, "").length, tight = {};
        if (fixed <= 30 && /^(\{\d|[a-z])/.test(en)) en.replace(/\{(\d)\}/g, function (w, n, at) { if (!own[n] && (/[A-Za-z,] $/.test(en.slice(0, at)) || /^(:| ?[A-Za-z,])/.test(en.slice(at + w.length)))) tight[n] = 1; });
        pat.push({ re: re, own: own, tight: tight, lit: lit, fixed: fixed, out: table[raw], lines: /\n/.test(raw) });   // 1359
      } else {
        cat[en] = typeof table[raw] === "string" ? table[raw] : (table[raw] || {}).other || "";   // forms need a number
      }
    });
    // HERESY 1166: the pattern with more fixed words first, so "Song complete — {0}" does not take a text that has its
    // own longer pattern ("Song complete — {0} ({#1} takes)")
    pat.sort(function (a, b) { return b.fixed - a.fixed; });
  }
  // HERESY 1165: a translation given as its language's plural forms; the count is the first number among the parts
  var RULES = {};
  function plural(out, m, code) {
    if (typeof out === "string") return out;
    var n = NaN;
    for (var i = 0; i < 10 && isNaN(n); i++) {
      var v = m.groups["p" + i];
      if (v !== undefined && NUM_RE.test(v)) n = Number(v.replace(/[\s,]/g, ""));
    }
    var html = (LANGS.filter(function (l) { return l.code === code; })[0] || {}).html || code, form = "other";
    try { form = isNaN(n) ? "other" : (RULES[html] || (RULES[html] = new Intl.PluralRules(html))).select(n); } catch (e) { /* no rules: other */ }
    return out[form] !== undefined ? out[form] : out.other !== undefined ? out.other : out.many || out.one || "";
  }
  // HERESY 3572: whether a part a small pattern would take is a piece of an English sentence the catalog does not know («say what each stem is: 1 to 7» of
  // «{0} of {1}»): the line is then said whole in English and not half in each language. A title («Love in the Rain») is none: it begins with a capital
  // and has no verb of these
  var SAYS = /(?:^|[\s(])(?:is|are|was|were|has|have|had|does|do|did|can|cannot|could|will|must|goes|needs|not|no|nothing|none|it|its|it's|they|them|that|which|what)(?=[\s,:;.)]|$)/,
      JOINS = /(?:^|[\s(])(?:the|a|an|of|in|on|at|for|from|with|without|and|or|to|as|than|by|this|these|those|one|any|every|each|here|there|first|only)(?=[\s,:;.)]|$)/;
  function prose(v, least) {       // least: the smallest keys, a unit or «{0} of {1}», where two plain words are a sentence already
    var s = v.replace(/\u201c[^\u201d]*\u201d|\u00ab[^\u00bb]*\u00bb|`[^`]*`/g, " ").trim();
    return SAYS.test(s) || (least && (JOINS.test(s) || /[a-z]{2,}[ ,]+[a-z]{2,}/.test(s))) || (/^[^A-Za-z\u0370-\uffff]*[a-z]/.test(s) && (JOINS.test(s) || /(?:[a-z]+[ ,]+){3}[a-z]+/.test(s)));
  }
  // the English for this language, or null when the catalog has none; the parts of a pattern are looked up in turn
  // (a word, or a pattern of their own, three deep), and kept as they are when the catalog does not know them.
  // HERESY 1169 · 1359: lines, a text of its own lines: only by a pattern whose key had its line breaks too
  function look(en, code, depth, lines) {
    var c = code || lang, cat = CAT[c];
    if (!cat || !en) return null;
    en = norm(en);
    if (TAG.test(en)) return null;   // HERESY 2372: a section tag stays as the lyrics wrote it
    if (cat[en] !== undefined) return cat[en];
    var pats = PAT[c] || [];
    for (var i = 0; i < pats.length; i++) {
      if ((lines && !pats[i].lines) || (pats[i].lit && en.indexOf(pats[i].lit) < 0)) continue;
      var m = pats[i].re.exec(en);
      if (!m) continue;
      var part = {}, half = false;
      for (var n in m.groups) {
        var v = m.groups[n], k = n.slice(1), inner = v !== undefined && (depth || 0) < 3 && !pats[i].own[k] ? look(v, c, (depth || 0) + 1) : null;
        if (inner === null && v !== undefined && pats[i].tight[k] && prose(v, pats[i].fixed <= 4)) { half = true; break; }
        part[k] = v === undefined ? "" : inner === null ? v : inner;
      }
      if (!half) return plural(pats[i].out, m, c).replace(/\{#?(\d)\}/g, function (_, n) { return part[n] === undefined ? "" : part[n]; });
    }
    return null;
  }
  // HERESY 3572: a number and the word after it agree in every language (heresy-count.js); an English line of one that has no key of its own is looked up
  // as the pattern of many knows it, whose plural forms have the one
  var COUNT = window.RuachCount || { agree: function (s) { return s; }, many: function (s) { return s; } };
  function agree(s, code) { return COUNT.agree(s, code || lang); }
  function lookOne(en) {
    var tr = look(en), some;
    return tr === null && (some = COUNT.many(en)) !== en ? look(some) : tr;
  }
  // a whole string with its own spaces kept: "  Save " -> "  Сохранить "
  // HERESY 1169 · 1359: lines, a text with line breaks of its own (a dialog's message under white-space: pre-line; true, or a function
  // asked only when needed): the whole of it by a key that had them too; else a line at a time, so a one-line pattern ("{0}: {1}") does
  // not run across the lines and join them into one paragraph (the machine's scan read as one in the six other languages); only when
  // no line of it is known does the whole go to the patterns as before, and is taken where it says something new
  function render(en, lines) {
    if (lang === "en") return agree(en);
    var m = /^(\s*)([\s\S]*?)(\s*)$/.exec(en), tr;
    if (lines && m[2].indexOf("\n") >= 0) {
      tr = look(m[2], null, 0, true);
      if (tr !== null) return m[1] + tr + m[3];
      if (typeof lines !== "function" || lines()) {
        var each = m[2].split("\n").map(function (l) { return /\S/.test(l) ? render(l) : l; }).join("\n");
        if (each !== m[2]) return m[1] + each + m[3];
        tr = lookOne(m[2]);
        return m[1] + (tr !== null && norm(tr) !== norm(m[2]) ? tr : each) + m[3];
      }
    }
    tr = m[2] ? lookOne(m[2]) : null;
    // HERESY 1169 · 1247: the page draws a warning's ⚠ apart (app.js .warn-ico) and writes its words alone; the catalog keeps them
    // under «⚠ …», so they are looked up there and given back without the sign
    if (tr === null && m[2] && m[2].charAt(0) !== "\u26a0") {
      var signed = look("\u26a0 " + m[2]);
      if (signed !== null) tr = signed.replace(/^\u26a0\ufe0f?[ \u00a0]?/, "");
    }
    if (tr === null && JOINED.has(norm(m[2]))) tr = norm(m[2]).split(" · ").map(function (p) { var x = look(p); return x === null ? p : x; }).join(" · ");
    if (tr === null && MISS && /[A-Za-z]{2}/.test(m[2]) && !TAG.test(norm(m[2]))) { var k = norm(m[2]); if (!MISS.has(k)) MISS.set(k, CUR); }
    return tr === null ? agree(agree(en, "en")) : m[1] + agree(tr) + m[3];
  }
  // HERESY 3570 (A-115: after another language was chosen, pieces of the one before stood on: «עכשיו F16», a button's tip): what a module drew with t() is
  // no English to look up again. The words given out are remembered with their English while a language is on, and the walk to the next one reads them
  // back: a text whole, one with its places filled, or a line of such pieces parted by « · »
  var GAVE = new Map(), GAVE_PAT = null, GAVE_MAX = 20000, JOINED = new Set();   // JOINED: lines read back piece by piece, so given piece by piece
  function t(en) {
    if (lang === "en") return typeof en === "string" ? render(en) : en;   // HERESY 3572: a count of one agrees with its word in English too
    en = String(en);
    var out = render(en), key = norm(out);
    if (out !== en && key.length > 1 && !GAVE.has(key) && GAVE.size < GAVE_MAX) { GAVE.set(key, norm(en)); if (/\{#?\d\}/.test(key)) GAVE_PAT = null; }
    return out;
  }
  function readBack(text, depth) {                     // its English, or null
    var s = norm(text).replace(/\u00ad/g, ""), en = GAVE.get(s), i, m;
    if (en !== undefined) return en;
    if (!GAVE_PAT) {
      GAVE_PAT = [];
      GAVE.forEach(function (e, o) { if (/\{#?\d\}/.test(o) && o.replace(/\{#?\d\}/g, "").trim().length > 1) { try { GAVE_PAT.push({ re: keyPattern(o), en: e, fixed: o.replace(/\{#?\d\}/g, "").length }); } catch (x) { /* one that will not compile */ } } });
      GAVE_PAT.sort(function (a, b) { return b.fixed - a.fixed; });
    }
    for (i = 0; i < GAVE_PAT.length; i++) if ((m = GAVE_PAT[i].re.exec(s))) return GAVE_PAT[i].en.replace(/\{#?(\d)\}/g, function (whole, n) {
      var v = m.groups["p" + n], back = v === undefined || depth > 1 ? null : readBack(v, (depth || 0) + 1);
      return v === undefined ? whole : back === null ? v : back;
    });
    if (s.indexOf(" · ") > 0) {
      var some = false, parts = s.split(" · ").map(function (p) { var b = GAVE.get(p); if (b === undefined && !depth) b = readBack(p, 1); if (b === undefined || b === null) return p; some = true; return b; });
      if (some) { JOINED.add(parts.join(" · ")); return parts.join(" · "); }
    }
    return null;
  }
  var LEAVING = false;                                 // while the page is walked out of a language that gave words of its own
  function english(v) { if (!LEAVING || !v) return v; var m = /^(\s*)([\s\S]*?)(\s*)$/.exec(v), b = m[2] ? readBack(m[2]) : null; return b === null ? v : m[1] + b + m[3]; }

  // ---- the page
  function skipped(node) {
    for (var el = node.nodeType === 1 ? node : node.parentNode; el && el.nodeType === 1; el = el.parentNode) {
      if (SKIP[el.tagName] || el.namespaceURI !== XHTML || el.getAttribute("translate") === "no" || el.isContentEditable || el.matches(KEEP)) return true;
    }
    return false;
  }
  function source(node) {             // its English: what was seen, unless the page wrote something new since
    var mine = MINE.get(node);
    return mine !== undefined && mine === node.nodeValue && SRC.has(node) ? english(SRC.get(node)) : english(node.nodeValue);
  }
  // HERESY 1169 · 1359: a text's line breaks are its own where its element keeps them (pre-line, pre-wrap, pre, break-spaces); the
  // style is read only for a text of several lines the catalog does not know whole (own: read already by the walk, all in one go)
  var LINES = /\S\s*\n\s*\S/;
  function ownLines(el) {
    try { return !!el && el.nodeType === 1 && /^pre|break-spaces/.test(getComputedStyle(el).whiteSpace || ""); } catch (e) { return false; }
  }
  function doText(node, own) {
    if (MISS) CUR = where(node.parentNode);
    if (lang === "en" && !LEAVING && MINE.get(node) === undefined && !/1[ \u00a0]/.test(node.nodeValue)) return;   // HERESY 3572: English is the page's own: only its «1 takes» is mended
    var en = source(node);
    SRC.set(node, en);
    var out = render(en, LINES.test(en) && (own !== undefined ? own : function () { return ownLines(node.parentNode); }));
    if (node.nodeValue !== out) node.nodeValue = out;
    MINE.set(node, out);
  }
  function doAttr(el, a) {
    if (a === "data-tip" && el.getAttribute("data-tip-own")) return;   // HERESY 3572 (A-84): the user's own words as a tip: «Instrumental», a section, was read «Инструментал»
    var v = el.getAttribute(a);
    if (v === null) return;
    var mine = MINEA.get(el), src = SRCA.get(el);
    if (lang === "en" && !LEAVING && !mine && !/1[ \u00a0]/.test(v)) return;
    var en = english(mine && mine[a] === v && src && src[a] !== undefined ? src[a] : v);
    if (!src) SRCA.set(el, src = {});
    if (!mine) MINEA.set(el, mine = {});
    src[a] = en;
    if (MISS) CUR = where(el, a);
    var out = render(en);
    if (out !== v) el.setAttribute(a, out);
    mine[a] = out;
  }
  function doElement(el) {
    for (var i = 0; i < ATTRS.length; i++) if (el.hasAttribute(ATTRS[i])) doAttr(el, ATTRS[i]);
  }
  function walk(root) {
    if (root && root.tagName === "TEXTAREA") { if (root.parentNode && !skipped(root.parentNode) && !root.matches(KEEP)) doElement(root); return; }
    if (!root || skipped(root)) return;
    if (root.nodeType === 3) { if (/\S/.test(root.nodeValue)) doText(root); return; }
    if (root.nodeType !== 1) return;
    doElement(root);
    var w = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT, {
      acceptNode: function (n) {
        if (n.nodeType === 1 && n.tagName === "TEXTAREA" && !n.matches(KEEP)) { doElement(n); return NodeFilter.FILTER_REJECT; }   // its words, not its text
        if (n.nodeType === 1) return SKIP[n.tagName] || n.namespaceURI !== XHTML || n.getAttribute("translate") === "no" || n.isContentEditable || n.matches(KEEP)
          ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT;
        return /\S/.test(n.nodeValue) ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_SKIP;
      }
    });
    // HERESY 1359: a text of several lines the catalog does not know whole waits for the rest; then their elements' styles are read in
    // one go (one recalculation of the page's styles, not one a text), and they are written
    var later = [], s;
    for (var n = w.nextNode(); n; n = w.nextNode()) {
      if (n.nodeType !== 3) doElement(n);
      else if (lang !== "en" && LINES.test(s = source(n)) && look(s, null, 0, true) === null) later.push(n);
      else doText(n);
    }
    if (later.length) {
      var own = later.map(function (x) { return ownLines(x.parentNode); });
      later.forEach(function (x, i) { doText(x, own[i]); });
    }
  }
  function onMutations(records) {
    records.forEach(function (r) {
      if (r.type === "childList") {
        for (var i = 0; i < r.addedNodes.length; i++) {
          var n = r.addedNodes[i];
          if (n.isConnected && !skipped(n.nodeType === 1 ? n.parentNode || n : n)) walk(n);
        }
      } else if (r.type === "characterData") {
        if (r.target.isConnected && /\S/.test(r.target.nodeValue) && !skipped(r.target)) doText(r.target);
      } else if (r.type === "attributes") {
        var host = r.target.tagName === "TEXTAREA" ? r.target.parentNode : r.target;   // a textarea's own words translate
        if (r.target.isConnected && !skipped(host)) doAttr(r.target, r.attributeName);
      }
    });
    if (observer) observer.takeRecords();      // what this pass wrote is not new English
  }
  function watch(on) {
    if (on && !observer) {
      observer = new MutationObserver(onMutations);
      observer.observe(document.body, { childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ATTRS });
    } else if (!on && observer) {
      observer.disconnect();
      observer = null;
    }
  }

  // ---- the logo's words (HERESY 1148, Viktor: «В русском РУАХ СТУДИЯ, укр. РУАХ СТУДІЯ, греч. ΠΝΕΥΜΑ ΣΤΟΥΝΤΙΟ, и т.п.
  // но никаких spirit»): the woman and the cloud stay where they are; the words, their block and the frame change
  // (heresy-logo-words.js, made by src/brand/make_words.py). English is the page's own drawing, kept to come back to.
  var logoEn = null;
  function paintLogo() {
    var svg = document.querySelector(".brand .brand-full");
    if (!svg) return;
    var word = svg.querySelector(".rl-word path"), box = svg.querySelector(".rl-box"), studio = svg.querySelector(".rl-studio path");
    if (!word || !box || !studio) return;
    if (!logoEn) logoEn = { vb: svg.getAttribute("viewBox"), wd: word.getAttribute("d"), wt: word.getAttribute("transform"),
                            bx: box.getAttribute("x"), bw: box.getAttribute("width"), sd: studio.getAttribute("d"), st: studio.getAttribute("transform"),
                            name: (document.querySelector(".brand-logo") || {}).getAttribute ? document.querySelector(".brand-logo").getAttribute("aria-label") : "" };
    var L = (window.RUACH_LOGO_WORDS || {})[lang];
    var g = L ? { vb: L.viewBox, wd: L.word.d, wt: L.word.transform, bx: L.box.x, bw: L.box.width, sd: L.studio.d, st: L.studio.transform, name: L.name } : logoEn;
    svg.setAttribute("viewBox", g.vb);
    word.setAttribute("d", g.wd); word.setAttribute("transform", g.wt);
    box.setAttribute("x", g.bx); box.setAttribute("width", g.bw);
    studio.setAttribute("d", g.sd); studio.setAttribute("transform", g.st);
    var holder = document.querySelector(".brand-logo");
    if (holder && g.name) holder.setAttribute("aria-label", g.name);
    copyLogo(svg, g.name);
    // HERESY 1266 (Viktor 09.10.2026: «фавиконку — бекграунд базовый из лого, и монтеррат букву R для английского, Р для русского, Π
    // для греческого»): the tab's icon wears the first letter of the name in the page's language
    var fav = document.getElementById("favicon"), favs = window.RUACH_FAVICONS || {}, letter = (L && L.letter) || "R";
    if (fav && favs[letter] && fav.getAttribute("href") !== favs[letter]) fav.setAttribute("href", favs[letter]);
  }
  // HERESY 1166 (Viktor: «В Engine логотип заменить»): the About card shows the bar's own logo, its words in the page's
  // language, a copy made again whenever they change; its ids renamed, so the bar's logo hidden (the compact one showing)
  // takes none of the copy's gradients with it. HERESY 1167: the veil's too, while the page boots under it (index.html)
  function copyLogo(svg, name) {
    [["aboutLogo", "about-mark", "-about"], ["bootLogo", "boot-mark", "-boot"]].forEach(function (s) {
      var spot = document.getElementById(s[0]);
      if (!spot) return;
      var c = svg.cloneNode(true);
      c.classList.remove("brand-full");
      c.classList.add(s[1]);
      Array.prototype.forEach.call(c.querySelectorAll("[id]"), function (el) { el.id = el.id + s[2]; });
      Array.prototype.forEach.call(c.querySelectorAll("*"), function (el) {
        Array.prototype.forEach.call(el.attributes, function (a) {
          if (a.value.indexOf("#rl") >= 0) el.setAttribute(a.name, a.value.replace(/#(rl[A-Za-z]+)/g, "#$1" + s[2]));
        });
      });
      spot.replaceChildren(c);
      if (name) spot.setAttribute("aria-label", name);
    });
  }

  // HERESY 1166: numbers and dates in the page's language, not the browser's (24 576 in Russian, 24,576 in English); a
  // language the browser cannot format (Chrome has no Belarusian dates) borrows its neighbour's: the same 24 576 and
  // 02.10.2026. borrowed() tells a date with a month name to go numeric, so no neighbour's month names show.
  var BORROW = { be: "ru" };
  function locales() {
    var html = (LANGS.filter(function (l) { return l.code === lang; })[0] || {}).html || "en";
    return BORROW[lang] ? [html, BORROW[lang]] : [html];
  }
  function borrowed() {
    try { return !!BORROW[lang] && Intl.DateTimeFormat.supportedLocalesOf([locales()[0]]).length === 0; } catch (e) { return false; }
  }

  // ---- the language
  function apply(code) {
    var was = lang;
    lang = known(code) && (code === "en" || CAT[code]) ? code : "en";
    LEAVING = was !== lang && GAVE.size > 0;
    var html = document.documentElement, info = LANGS.filter(function (l) { return l.code === lang; })[0];
    html.lang = info.html;
    html.dir = info.dir || "ltr";           // HERESY 2331: Hebrew right to left, every other language left to right again
    watch(false);
    walk(document.body);                     // every node back to its English, then into the language
    if (LEAVING) { LEAVING = false; GAVE = new Map(); GAVE_PAT = null; }
    watch(true);                             // HERESY 3572: English too: what the page writes is already it, but for a count of one
    paintLogo();
    html.classList.remove("i18n-wait");
    var btn = document.getElementById("langButton");
    if (btn) btn.textContent = lang.toUpperCase();
    window.dispatchEvent(new CustomEvent("ruach-lang", { detail: { lang: lang } }));
  }
  function set(code) {
    if (!known(code)) return;
    try { localStorage.setItem(KEY, code); } catch (e) { /* storage off: this page only */ }
    apply(code);
  }
  // the English an element shows, whatever language it is shown in (for code that reads its own buttons back)
  function en(el) {
    if (!el) return "";
    var out = "", w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    for (var n = w.nextNode(); n; n = w.nextNode()) out += source(n);
    return out;
  }
  // HERESY 1166: the same for one of its attributes (code that moves a tip elsewhere moves its English)
  function enAttr(el, a) {
    var v = el ? el.getAttribute(a) : null;
    if (v === null) return "";
    var mine = MINEA.get(el), src = SRCA.get(el);
    return mine && mine[a] === v && src && src[a] !== undefined ? src[a] : v;
  }

  // ---- the bar's button: the language's own two letters; its menu, each language in its own words
  function menu() {
    var btn = document.getElementById("langButton");
    if (!btn) return;
    btn.textContent = lang.toUpperCase();
    btn.addEventListener("click", function (e) {
      e.stopPropagation();
      var r = btn.getBoundingClientRect();
      if (!window.HeresyMenu) return;
      window.HeresyMenu.open(r.left, r.bottom + 4, LANGS.filter(function (l) { return l.code === "en" || CAT[l.code]; }).map(function (l) {
        return { label: l.name, checked: l.code === lang, hint: l.code.toUpperCase(), action: function () { set(l.code); } };
      }));
      var menus = document.querySelectorAll(".hm-menu");           // each language keeps its own name in any language
      if (menus.length) menus[menus.length - 1].setAttribute("translate", "no");
    });
  }

  // HERESY 1164: a translator's tool: collect(true) counts every English text shown that the language's catalog lacks
  // (the page walked again at once, then whatever appears), misses() lists them; collect(false) stops
  function collect(on) { MISS = on ? new Map() : null; if (on && lang !== "en") apply(lang); }
  function misses() { return MISS ? Array.from(MISS.entries()) : []; }   // [English, where it was seen first]

  window.RuachI18n = { add: add, t: t, set: set, en: en, enAttr: enAttr, lang: function () { return lang; }, langs: LANGS, look: look, paintLogo: paintLogo,
                       collect: collect, misses: misses, locales: locales, borrowed: borrowed, start: function () { menu(); apply(recall() || detect()); } };
})();
