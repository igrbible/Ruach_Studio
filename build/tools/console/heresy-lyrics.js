// HERESY 1168 (Viktor 06.10.2026: «В поле редактора Лирики можешь прикрутить ересь?… когда пишешь лирику, нужна не только
// рифма, но и длина строк, чтобы ложились на общий такт. Некий визуализатор длин строк, вертикальную линейку, которая по
// куплету+мосту будет едино мерить. По при-корусу и корусу — отдельно. Там же разные такты и темпы… браузер встроенный
// спелл чекер… внизу текстового поля Лирики подсчёт символов/знаков самой лирики, и отдельно служебные теги разделов и то,
// что в скобках круглых»; «разреши ручную растяжку поля лирики по высоте»): the lyrics' meter.
//
// Beside each line, its syllables as a bar against the ruler of its group: verse and bridge one group, the pre-chorus its
// own, the chorus its own, any other section its own. The ruler stands at the group's usual length (the median of its
// lines); a line within a syllable of it is in step, two or three off amber, more red. What is in round brackets is drawn
// on after the bar, hatched: it may be sung (Viktor heard it in the first Buratino takes). Syllables are vowels: ע counts
// (his soft о/а), stress marks do not, a Latin letter in a Russian word counts as the vowel it is (his hard o); English
// counts vowel groups, Greek its vowels, Hebrew its points (and the shuruk).
//
// Under the box: the lyrics' own characters, syllables and lines; the section tags; what is in brackets; his phonetic hand
// (stress marks, ayins, Latin letters inside Russian words); the browser's own spelling check in the lyrics' language,
// switched off there when it is in the way; and «auto height» once the box was drawn by hand.
//
// HERESY 1168 (Viktor 07.10.2026: «вшей ещё проверку проёбов с x301. Что не на гласных, в пустоте, на пробеле...»): every
// stress mark (U+0301) belongs right after the vowel it stresses (Cyrillic, Latin — his hard o —, Greek, or ע — his soft
// о/а). Off a vowel it is a slip: at a line's start, after a space or a sign, on a consonant, a second mark on the same
// letter, or a spacing ´ in its place; a word with two marks is asked about (amber), not called wrong. A button under the
// box counts them and goes to the next; the line's number beside it carries a mark.
// His second question («С x301 неправильно считаются слоги, мне так кажется. ע учитывается в слогах как гласная?»),
// measured on his v9.0.9 (89 sung lines): no line's count moves with its stress marks, and ע counts. The measure found three
// faults of the count instead, mended here: a decomposed «й» (и + U+0306, as pasted text may bring it) counted as a vowel;
// a Latin vowel with its acute composed (ó — what «o + U+0301» becomes in a normalizing editor) not counted; Belarusian «ў»,
// which is no syllable, counted. A word is composed (NFC) before it is counted.
//
// HERESY 1168 (Viktor 07.10.2026: «предусмотри в твоём "градуснике" строк текстов игнорирование подсчётов, если, к примеру,
// в строке два [] тега типа [Break] [Silence]. И т.п.»; «Счёт по базису реальных вокальных секций. Даже если внутри паузные,
// интерлюдия/прелюдия, общее продолжаем по главному тегу секции»): every [tag] of a line is a tag, never sung: a line of tags
// alone counts as none, a tag inside a sung line is left out of its count. A pause, a break, a silence, an interlude, a
// prelude or an instrumental cue inside a sung section opens no group of its own: its name stands beside it, and the lines
// after it go on in the section's group, measured by its ruler (before the first sung section, an intro's spoken lines keep
// a group of their own, as before). A line still being written as a tag («[Ver», the tags offered under it) is not counted.
//
//   HeresyLyrics.attach(textarea, { meter: element, fit: function (area) {…} })
//
// HERESY 2883 (Viktor 15.11.2026: «Редактор текста Чтеца: спеллчекер и всё, что есть в редакторе лирики Музыканта»): { reading: true } gives a
// text that is read aloud the editor's hands (the line numbers and marks, mcedit's keys, the spelling in the text's language, the stress marks
// astray, the brackets linted, the [tags] drawn, the counts under the box) without what only a song has: no syllable ruler beside the lines,
// no arc of sections, no density against a genre, no worn words of songs; its count line says «Text», not «Lyrics»
(function () {
  "use strict";
  function tr(s) { return window.RuachI18n ? window.RuachI18n.t(s) : s; }
  function recall(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function store(k, v) { try { if (v === null) localStorage.removeItem(k); else localStorage.setItem(k, v); } catch (e) { /* private window */ } }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  function num(n) { return Number(n).toLocaleString(window.RuachI18n ? window.RuachI18n.locales() : undefined); }

  // HERESY 1168 (Viktor 07.10.2026: «Считает гласные, а нужно считать слоги. Каждый слог забирает часть доли музыкальной…
  // Сможешь унифицировать счётчики и для всех языков, что у нас запланированы в финальный релиз?»): a syllable is one vowel
  // sound, one note; each language counts it by its own rules (the Studio's seven, Hebrew by its points, Chinese, Japanese and
  // Korean by their signs). In Russian, Ukrainian and Belarusian that is one vowel letter each, as before: his «Я|же|ви|жу|
  // глу|п|цо́в|с|при|ду́р|чес|ким|пла|ном» is fourteen parts, and two have no vowel (п, с): consonants that take time when sung,
  // not syllables (глуп-цо́в спри-ду́р-чес-ким): twelve. What the count got wrong was elsewhere: Spanish and Italian went by
  // English (their final e taken for silent: «noche» one), Greek lost its diaeresis, Hebrew counted ע and the shin's dot as
  // vowels, Chinese counted nothing.
  var CYR = /[а-яёіїєў]/i, HEB = /[֐-׿]/, GRK = /[α-ωάέήίόύώϊϋΐΰ]/i;
  var CJK = /[぀-ヿ㐀-䶿一-鿿가-힯豈-﫿]/g;   // kana, Han, Hangul: one sign, one syllable
  var LATV = /[aeiouyàáâãäåèéêëìíîïòóôõöùúûüýÿ]/gi;   // a Latin vowel, its accent composed or not
  function cyrillic(w) { return (w.match(/[аеёиоуыэюяіїєѐѝע]/gi) || []).length + (w.match(LATV) || []).length; }   // ע and his Latin o count
  // the vowel points, sheva and the dots that are no vowel left out (dagesh, the shin's and sin's dots, meteg), and the shuruk
  function hebrew(w) { return Math.max(1, (w.match(/[ֱ-ֻ]|וּ(?![ְ-ֻ])/g) || []).length); }
  // αι ει οι υι ου αυ ευ ηυ one vowel, unless a diaeresis on the second or the accent on the first parts them (τσάι, Μαΐου);
  // an unstressed ι after a consonant glides into the vowel after it (καρδιά); an elided σ' has none
  function greek(w) {
    var s = w.toLowerCase().normalize("NFD"), L = [], n = 0;
    for (var i = 0; i < s.length; i++) {
      var c = s[i];
      if (/[̀-ͯ]/.test(c)) { if (L.length) { if (c === "̈") L[L.length - 1].dia = true; else if (/[̀́͂]/.test(c)) L[L.length - 1].acc = true; } continue; }
      L.push({ c: c, v: /[αεηιουω]/.test(c), acc: false, dia: false });
    }
    for (var j = 0; j < L.length; j++) {
      var a = L[j], b = L[j + 1];
      if (!a.v) continue;
      if (b && b.v && !b.dia && !a.acc && /^(αι|ει|οι|υι|ου|αυ|ευ|ηυ)$/.test(a.c + b.c)) { n++; j++; continue; }
      if (a.c === "ι" && !a.acc && !a.dia && b && b.v && j > 0 && !L[j - 1].v) continue;
      n++;
    }
    return n;
  }
  // Spanish and Italian: in a run of vowels each strong one (a, e, o, or any with a written accent) is a syllable, the weak i
  // and u join their neighbour (cie-lo, cuo-re), two weak are one (ciu-dad), none strong is still one; the u of que, gui and
  // qua is no vowel, nor the i of ciao, giorno, figlio; a Spanish y ends a syllable as a vowel (hoy, muy, the word y)
  function romance(w, lang) {
    var s = w.toLowerCase().normalize("NFC"), n = 0;
    if (lang === "es") s = s.replace(/([qg])u(?=[eéií])/g, "$1").replace(/y(?![aeiouáéíóú])/g, "i");
    else s = s.replace(/(sc|c|g)i(?=[aeouàèéòóù])/g, "$1").replace(/gli(?=[aeouàèéòóù])/g, "gl").replace(/([qg])u(?=[aeioàèéìòóù])/g, "$1");
    (s.match(/[aeiouáéíóúàèìòùü]+/g) || []).forEach(function (run) { n += Math.max(1, (run.match(/[aeoáéíóúàèìòù]/g) || []).length); });
    return n || (/\d/.test(s) ? s.replace(/\D/g, "").length : 0);
  }
  // English by its vowel groups: a final silent e is none (make; not -le: ta-ble; not an accented é: café), nor the e of -es
  // and -ed (makes, loved; not boxes, wanted); -ing after a vowel and -io, -ia, -eo, -ea at the end are two (go-ing, ra-di-o)
  function english(w) {
    var raw = w.toLowerCase().replace(/['’]/g, ""), low = raw.normalize("NFD").replace(/([aeiouy])̈/g, "|$1").replace(/[̀-ͯ]/g, "");
    var n = (low.match(/[aeiouy]+/g) || []).length;
    if (!n) return /\d/.test(low) ? low.replace(/\D/g, "").length : 0;   // 2026: its digits, one each (rough)
    if (n > 1) {
      if (/[^aeiouy]e$/.test(raw) && !/[^aeiouy]le$/.test(raw)) n--;
      else if (/[^aeiouysxzcgh]es$/.test(raw) || /[^aeiouytd]ed$/.test(raw)) n--;
      if (/(i[aoe]|e[ao])$/.test(low)) n++;
    }
    if (/[aeiouy]ing$/.test(low)) n++;
    return Math.max(1, n);
  }
  function wordSyllables(w, lang) {
    w = w.normalize("NFC");                        // и + U+0306 is «й», no vowel; o + U+0301 is «ó», a vowel
    var signs = w.match(CJK);
    if (signs) return signs.length + syllables(w.replace(CJK, " "), lang);
    if (CYR.test(w)) return cyrillic(w);
    if (HEB.test(w)) return hebrew(w);
    if (GRK.test(w)) return greek(w);
    if (lang === "es" || lang === "it") return romance(w, lang);
    return english(w);
  }
  // the language of the lyrics' Latin words: the style's own word for it, else their commonest small words and letters
  var LATIN = {
    es: /^(el|los|las|que|de|del|y|en|un|una|por|con|para|como|pero|yo|es|est[aá]|muy|m[aá]s|sin|cuando|donde|coraz[oó]n|amor|noche|vida|soy|eres|todo|nada)$/,
    it: /^(il|lo|gli|che|non|di|della|nel|un|una|per|con|come|ma|mio|mia|io|sono|sei|è|più|perché|cuore|amore|notte|vita|anche|questo|quando|tutto|niente)$/,
    en: /^(the|and|you|i|is|of|to|in|it|my|me|your|we|on|for|with|that|this|be|are|was|love|all|not|dont|im|so|but|what|when|night|heart)$/
  };
  function latinOf(text, style) {
    var st = (style || "").toLowerCase();
    if (/\b(spanish|español|espanol|castellano)\b/.test(st)) return "es";
    if (/\b(italian|italiano)\b/.test(st)) return "it";
    if (/\benglish\b/.test(st)) return "en";
    var score = { es: (text.match(/[ñ¿¡]/gi) || []).length * 3, it: (text.match(/[àèìòù]/gi) || []).length, en: 0 };
    (text.toLowerCase().replace(/['’]/g, "").match(/[a-zàáèéìíòóùúñü]+/g) || []).forEach(function (t) {
      Object.keys(LATIN).forEach(function (k) { if (LATIN[k].test(t)) score[k]++; });
    });
    return score.es > score.en && score.es >= score.it ? "es" : score.it > score.en && score.it > score.es ? "it" : "en";
  }
  // HERESY 1169 · 1240 (Viktor 08.10.2026: «При скейле 125% именно в полной странице в редакторе съезжают хайлайтинги секций. При 100-110% - НОРМ»): a mirror wraps the lines as the box does only at the box's own width; clientWidth is a whole number, and at 125 % the box is, say, 512.6 px wide, so a line that fits in one wrapped in the other and every row after it stood one off. The width now is the box's used width (fractional) less its borders and its scrollbar
  // HERESY 2350 (Timon's cherry ⑥): the worn words of the lyrics' language (heresy-worn.js): each in a span of the mirror of its own, then a thin amber
  // line under it, never inside a [tag]; the style beside the box tells Ukrainian or Belarusian Cyrillic, and the language of Latin lyrics
  function wornOf(area, style) {
    var W = window.HeresyWorn;
    if (area.dataset.reading) return [];             // HERESY 2883: a text read aloud is no song
    return W ? W.find(area.value, W.lang(area.value, style)) : [];
  }
  function wornStyle(area) {
    var s = document.getElementById(area.id === "wrLyrics" ? "wrStyle" : "style");
    return s ? s.value : "";
  }
  function mirrorRow(r, worn) {                       // a line of the mirror: its [tags] and its worn words in spans, the rest as written
    if (!r) return "\u200b";
    var cuts = [], m, re = /\[[^\]\n]*\]/g;
    while ((m = re.exec(r))) cuts.push({ a: m.index, b: m.index + m[0].length, cls: "lyr-tm" });
    (worn || []).forEach(function (w) {
      if (!cuts.some(function (c) { return w.col < c.b && w.col + w.len > c.a; })) cuts.push({ a: w.col, b: w.col + w.len, cls: "lyr-wm" });
    });
    cuts.sort(function (x, y) { return x.a - y.a; });
    var out = "", at = 0;
    cuts.forEach(function (c) {
      if (c.a < at) return;
      out += esc(r.slice(at, c.a)) + '<span class="' + c.cls + '">' + esc(r.slice(c.a, c.b)) + "</span>";
      at = c.b;
    });
    return out + esc(r.slice(at));
  }
  function innerWidth(area, cs) {
    if (cs.boxSizing !== "border-box") return area.clientWidth;
    var bl = parseFloat(cs.borderLeftWidth) || 0, br = parseFloat(cs.borderRightWidth) || 0;
    var sw = Math.max(0, area.offsetWidth - area.clientWidth - Math.round(bl) - Math.round(br));
    var w = parseFloat(cs.width) - bl - br - sw;
    return isFinite(w) && w > 0 ? w : area.clientWidth;
  }
  function syllables(text, lang) {
    lang = lang || latinOf(text, "");
    return (text.match(/[^\s.,!?;:…—–"«»„“”()\[\]]+/g) || []).reduce(function (n, w) { return n + wordSyllables(w, lang); }, 0);
  }
  // HERESY 1168 (Viktor 07.10.2026: «Допиши одиночные согласные доли, потому что мы не меряем по реальным слогам между 2 и 4
  // символами, а по реальной затрате времени на произношение»): the meter measures the time a line takes, and in Russian,
  // Ukrainian and Belarusian two things take a beat no vowel carries: a word with no vowel (с, в, к, з, й, ў: his «глупцо́в
  // с приду́рческим») and, inside a word, a stop closed against an affricate (п|ц, т|ч, д|ц…: his «глу|п|цо́в»). They count with
  // the line's syllables (the ruler measures the whole), drawn lighter on its bar; the syllables under the box stay syllables
  var CV = "аеёиоуыэюяіїєѐѝעaeiouyàáâãäåèéêëìíîïòóôõöùúûüýÿ";
  var CLUSTER = new RegExp("[" + CV + "]([бвгджзйклмнпрстфхцчшщьъґ]+)(?=[" + CV + "])", "g");
  function consonantBeats(text) {
    return (text.match(/[^\s.,!?;:…—–"«»„“”()\[\]]+/g) || []).reduce(function (n, w) {
      w = w.normalize("NFC");
      if (!CYR.test(w) || w.match(CJK)) return n;
      if (!cyrillic(w)) return n + 1;
      var low = w.toLowerCase().replace(/[\u0300-\u036f]/g, ""), m, k = 0;
      CLUSTER.lastIndex = 0;
      while ((m = CLUSTER.exec(low)) !== null) if (/^[пбтдкг][ьъ]?[цч]/.test(m[1])) k++;   // the stop right after the vowel (not сердце's silent д)
      return n + k;
    }, 0);
  }

  // the stress marks that are off a vowel (kind, where), and the words with two (asked about, not called wrong)
  var VOWEL = /[аеёиоуыэюяіїєѐѝaeiouyαεηιουωע]/i, ACCENTED = /[àáâãäåèéêëìíîïòóôõöùúûüýÿάέήίόύώΐΰ]/i, MARK = /[\u0300-\u036f]/;
  var SPACING = /[\u00b4\u02ca]/, SPACING_GRK = /[\u0384\u1ffd]/;   // ´ ˊ anywhere; ΄ and the Greek oxia outside Greek
  function stressFaults(text) {
    var out = [], twos = [], start = 0;
    text.split("\n").forEach(function (line, n) {
      var grk = GRK.test(line);
      for (var i = 0; i < line.length; i++) {
        var c = line[i];
        if (SPACING.test(c) || (!grk && SPACING_GRK.test(c))) { out.push({ line: n, at: start + i, from: start + i, to: start + i + 1, kind: "spacing", c: c }); continue; }
        if (c !== "\u0301") continue;
        var j = i - 1, doubled = false;
        while (j >= 0 && MARK.test(line[j])) { if (line[j] === "\u0301") doubled = true; j--; }
        var base = j >= 0 ? line[j] : "", kind = null;
        if (doubled) kind = "doubled";
        else if (j < 0) kind = "start";
        else if (/\s/.test(base)) kind = "space";
        else if (ACCENTED.test(base)) kind = "doubled";
        else if (VOWEL.test(base)) kind = null;
        else if (/[a-zа-яёіїєўα-ω֐-׿]/i.test(base) || base.toLowerCase() !== base.toUpperCase()) kind = "consonant";
        else kind = "sign";
        if (kind) {
          // what is selected to show it: the letter (or sign) with its mark; a mark at a line's start or after a space has no
          // letter of its own, so the space before and the letter after it come with it (a lone mark selected is invisible)
          var lone = kind === "start" || kind === "space", from = lone ? (kind === "space" ? i - 1 : i) : j, to = lone && i + 1 < line.length ? i + 2 : i + 1;
          out.push({ line: n, at: start + i, from: start + from, to: start + to, kind: kind, c: base, next: line[i + 1] || "" });
        }
      }
      var words = line.match(/[^\s.,!?;:…—–"«»„“”()\[\]]+/g) || [], pos = 0;
      words.forEach(function (w) {
        var k = line.indexOf(w, pos);
        pos = k + w.length;
        var marks = 0;                                 // the marks of the word that are no fault already (a doubled one is)
        for (var q = w.indexOf("\u0301"); q >= 0; q = w.indexOf("\u0301", q + 1)) {
          if (!out.some(function (f) { return f.at === start + k + q; })) marks++;
        }
        if (marks >= 2) twos.push({ line: n, at: start + k, from: start + k, to: start + k + w.length, kind: "two", word: w });
      });
      start += line.length + 1;
    });
    return { faults: out, twos: twos };
  }
  function faultSays(f) {
    var q = function (c) { return "«" + c + "»"; };
    if (f.kind === "spacing") return tr("{0} is a spacing accent, not the stress mark (U+0301 after the vowel)").replace("{0}", q(f.c));
    if (f.kind === "start") return tr("at the line's start") + (f.next.trim() ? " " + tr("(before {0})").replace("{0}", q(f.next)) : "");
    if (f.kind === "space") return tr("after a space") + (f.next.trim() ? " " + tr("(before {0})").replace("{0}", q(f.next)) : "");
    if (f.kind === "doubled") return tr("a second mark on {0}").replace("{0}", q(f.c));
    if (f.kind === "consonant") return tr("on {0}, not a vowel").replace("{0}", q(f.c));
    if (f.kind === "sign") return tr("after {0}").replace("{0}", q(f.c));
    return tr("two marks in {0}").replace("{0}", q(f.word));
  }

  // the group a section measures with: «verse+bridge» one, the rest each its own. HERESY 1168 (Viktor: «По примерам из YuE2
  // репо вычлени все возможные теги и предусмотри их»): the 110 official examples' tags, as written there: «Verse 1 – Him»,
  // «Chorus: All», «Final Chorus / Outro», «Instrumental Break - Horns», «Guitar Solo», «副歌1»… The head of a tag (before –,
  // —, -, :, |, /, a bracket) names the section; a tag that names none (who sings: «Male Vocals», «NARRATOR — NOT SUNG»; what
  // the song is: «MOOD: …», «TEMPO: …») is no new section: its lines stay in the one before (null)
  var SECTIONS = [
    [/\bpre[\s-]?chorus\b|^пред/, "pre-chorus"], [/\bpost[\s-]?chorus\b/, "post-chorus"],
    [/\b(chorus|hook|refrain)\b|^(副歌|припев|приспів|прыпеў)/, "chorus"],
    [/\b(verse|bridge)\b|^(主歌|桥段|куплет|бридж|мост|міст)/, "verse + bridge"],
    [/\b(intro(duction)?|prelude)\b|^(вступ|прелюд)/, "intro"],
    [/\b(outro|ends?|fade[\s-]?out|fadeout|fades out)\b|^(fade|аутро|кода)/, "outro"],
    [/\binterlude\b|^(проигрыш|интерлюд)/, "interlude"], [/\b(break|breakdown)\b|^перерыв/, "break"],
    [/\b(silence|pause|rest|tacet)\b|^(тишина|пауза)/, "pause"], [/\bdrops?\b/, "drop"], [/\bsolo\b/, "solo"],
    [/\b(inst|instrumental|riffs?|vamp|flourish)\b/, "instrumental"]
  ];
  // what is no sung section: inside one it opens no group (the section's count goes on under it); before the first, it does
  var PAUSES = { intro: 1, interlude: 1, "break": 1, pause: 1, drop: 1, solo: 1, instrumental: 1 };
  var TAG = /\[[^\]\n]*\]/g;
  // HERESY 3504: a section tag may hold its time ([Verse 0:42-1:10], [Chorus 2 (1:10 – 1:35)]): the time is no part of its name, its minute no number
  var TIMES = /\(?\b\d{1,3}(?::\d{2}){1,2}(?:[.,]\d+)?(?:\s*(?:[-–—~→]|to)\s*(?:\d{1,3}(?::\d{2}){1,2}(?:[.,]\d+)?|end))?(?![\d:])\)?/gi;
  function untimed(name) { return String(name).replace(TIMES, " "); }
  function groupOf(name) {
    var n = untimed(name).toLowerCase().replace(/\s+/g, " ").trim();
    var head = n.split(/\s[–—-]\s|:|\||\/|\(/)[0].replace(/[\d#.]+/g, " ").trim();
    // HERESY 1426: «Solo Female Voice» names who sings, not an instrument's solo (Viktor 14.10.2026: «Solo не воспринимается в командах-
    // переключателях полов»); a section's own head (Chorus: Deep Female Vocal) still names its section
    if (/\bsolo\b/.test(head) && /\b(vocals?|voices?|male|female|singer)\b/.test(head)) return null;
    for (var i = 0; i < SECTIONS.length; i++) if (SECTIONS[i][0].test(head)) return SECTIONS[i][1];
    if (/^(genres?|style|mood|tempo|instrumentation|arrangement|production|structure|dynamics|emotions|meta)\b/.test(head)) return null;
    if (/\b(vocals?|vox|voices?|narrator|spoken|lead|male|female|him|her|both|all|duet|choir|ad-?libs?|baritone|tenor|soprano|alto|rapper)\b/.test(n)) return null;
    return head.split(" ")[0] || "—";
  }

  function measure(text, lang) {
    lang = lang || latinOf(text, "");
    var lines = text.split("\n"), group = "—", sung = false, out = [], tags = { chars: 0, n: 0 }, br = { chars: 0, n: 0 }, head = null;
    var lyr = { chars: 0, syl: 0, cb: 0, lines: 0 }, hand = { stress: 0, ayin: 0, latin: 0 };
    // the tags a line begins with: who sings and what the song is go by; a sung section is a new group, and so is a pause
    // before the first; a pause inside one is marked on its row and nothing more. True when the group changed
    function heads(names, row) {
      var moved = false;
      names.forEach(function (name) {
        var g = groupOf(name);
        if (g === null) return;
        if (PAUSES[g] && sung) { if (row && !row.section && !row.pause) row.pause = g; return; }
        group = g;
        moved = true;
        if (!PAUSES[g]) sung = true;
        if (row) { row.group = g; row.section = true; row.pause = null; }
      });
      return moved;
    }
    lines.forEach(function (line) {
      var found = line.match(TAG) || [], rest = line.replace(TAG, " ");
      found.forEach(function (t) { tags.chars += t.length; tags.n++; });
      var lead = line.match(/^\s*(?:\[[^\]\n]*\]\s*)+/), names = lead ? (lead[0].match(TAG) || []).map(function (t) { return t.slice(1, -1); }) : [];
      if (found.length && !rest.trim()) {             // tags alone: a section's head, a pause, who sings; no sung line
        var row = { tag: true, group: group, name: names.join(" "), lines: 0, section: false, pause: null };
        heads(names, row);
        if (row.section) head = row;
        out.push(row);
        return;
      }
      if (/^\s*\[[^\]]*$/.test(rest)) { out.push({ group: group, syl: 0, bsyl: 0, empty: true }); return; }   // a tag being written
      if (names.length && heads(names, null)) head = null;   // a section named at a sung line's start: no row of its own to count on
      var brackets = rest.match(/\([^)]*\)/g) || [], inner = brackets.join(" ");
      var main = rest.replace(/\([^)]*\)/g, " ");
      br.chars += brackets.reduce(function (n, b) { return n + b.length; }, 0); br.n += brackets.length;
      var syl = syllables(main, lang), cb = consonantBeats(main), bsyl = syllables(inner.replace(/[()]/g, " "), lang);
      var words = main.replace(/\s+/g, "");
      lyr.chars += words.length;
      hand.stress += (line.match(/́/g) || []).length;
      hand.ayin += (line.match(/[а-яё]ע|ע[а-яё]/gi) || []).length;
      hand.latin += (rest.match(/[а-яё][a-z]|[a-z][а-яё]/gi) || []).length;
      if (syl || bsyl || cb) { lyr.syl += syl; lyr.cb += cb; lyr.lines++; if (head) head.lines++; }
      out.push({ group: group, syl: syl + cb, cb: cb, bsyl: bsyl, empty: !rest.trim() });   // syl: the beats the line takes
    });
    // each group's ruler: the median length of its sung lines, once it has two
    var byGroup = {};
    out.forEach(function (o) { if (!o.tag && o.syl) (byGroup[o.group] = byGroup[o.group] || []).push(o.syl); });
    var rulers = {};
    Object.keys(byGroup).forEach(function (g) {
      var v = byGroup[g].slice().sort(function (a, b) { return a - b; });
      if (v.length >= 2) rulers[g] = v.length % 2 ? v[(v.length - 1) / 2] : (v[v.length / 2 - 1] + v[v.length / 2]) / 2;
    });
    var st = stressFaults(text);
    st.faults.forEach(function (f) { if (out[f.line]) out[f.line].fault = true; });
    st.twos.forEach(function (f) { if (out[f.line]) out[f.line].two = true; });
    return { rows: out, rulers: rulers, tags: tags, brackets: br, lyrics: lyr, hand: hand, stress: st };
  }

  // the language the browser's spelling check reads the lyrics in: their script, and for Cyrillic the style's own word
  function langOf(text, style) {
    var cyr = (text.match(/[а-яё]/gi) || []).length, lat = (text.match(/[a-z]/gi) || []).length, grk = (text.match(/[α-ω]/gi) || []).length;
    if (grk > cyr && grk > lat) return "el";
    if (cyr >= lat && cyr) {
      if (/\bukrainian\b/i.test(style || "")) return "uk";
      if (/\bbelarusian\b/i.test(style || "")) return "be";
      if (/ў/i.test(text)) return "be";                              // HERESY 1168: the letters only one of them has
      if (/[їєґ]/i.test(text) && !/[ыэъё]/i.test(text)) return "uk";
      return "ru";
    }
    return lat ? latinOf(text, style) : "";                         // HERESY 1168: English, Spanish or Italian
  }

  // HERESY 2637 (Viktor 15.11.2026: «Словари акутов ru/uk/be прикручивай к редакторам лирики Музыканта»; decision №8: off by default, the
  // user's to switch on): the Narrator's stress dictionaries in the lyrics. /reader/stress reads the lyrics; only its acutes are carried onto the
  // same words of the lyrics as they are (a word with an acute of its own is left; a [tag] is never touched; its numbers said as words are
  // skipped, the digits stay); homographs stay unmarked and are named
  var STRESS_AUTO = "yue2.lyrStressAuto", STRESS_LANGS = { ru: 1, uk: 1, be: 1 }, ACUTE_RE = /́/g;
  function stressAuto() { return recall(STRESS_AUTO) === "on"; }
  function toastL(msg, bad) { if (window.HeresyToast) window.HeresyToast(msg, bad ? "bad" : ""); }
  function lab(path, body) {
    return fetch("/lab" + path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }).then(function (r) {
      return r.json().catch(function () { return {}; }).then(function (b) { if (!r.ok) throw new Error(b.error || ("HTTP " + r.status)); return b; });
    });
  }
  function bare(w) { return w.replace(ACUTE_RE, "").toLowerCase(); }
  function tokens(text) {
    var out = [], re = /[\p{L}́]+/gu, m;
    while ((m = re.exec(text))) out.push({ w: m[0], at: m.index });
    return out;
  }
  function graft(word, stressed) {                    // the acutes of «stressed» onto «word», letter by letter (its own case kept)
    var marks = {}, k = 0;
    for (var i = 0; i < stressed.length; i++) { if (stressed[i] === "́") marks[k - 1] = true; else k++; }
    var out = "", n = 0;
    for (var j = 0; j < word.length; j++) { out += word[j]; if (word[j] !== "́") { if (marks[n]) out += "́"; n++; } }
    return out;
  }
  function carry(orig, stressed, skipWords) {
    var A = tokens(orig), B = tokens(stressed), tags = [], m, re = /\[[^\]\n]*\]/g;
    while ((m = re.exec(orig))) tags.push([m.index, m.index + m[0].length]);
    var inTag = function (at) { return tags.some(function (t) { return at >= t[0] && at < t[1]; }); };
    var put = [], i = 0, j = 0, n = 0;
    var find = function (L, from, w) { for (var k = from; k < Math.min(L.length, from + 12); k++) if (bare(L[k].w) === w) return k; return -1; };
    while (i < A.length && j < B.length) {
      var a = A[i], b = B[j];
      if (bare(a.w) === bare(b.w)) {
        if (a.w.indexOf("́") < 0 && b.w.indexOf("́") >= 0 && !inTag(a.at) && !(skipWords && skipWords[bare(a.w)])) { put.push([a.at, a.w.length, graft(a.w, b.w)]); n++; }
        i++; j++;
        continue;
      }
      var jb = find(B, j + 1, bare(a.w)), ia = find(A, i + 1, bare(b.w));
      if (jb >= 0 && (ia < 0 || jb - j <= ia - i)) j = jb; else if (ia >= 0) i = ia; else { i++; j++; }
    }
    var text = orig;
    for (var p = put.length - 1; p >= 0; p--) text = text.slice(0, put[p][0]) + put[p][2] + text.slice(put[p][0] + put[p][1]);
    return { text: text, n: n };
  }
  function stressApply(area, style, quiet) {
    var lang = langOf(area.value, style || "");
    if (!STRESS_LANGS[lang]) {
      if (!quiet) toastL(tr("The stress dictionaries are Russian, Ukrainian and Belarusian; these lyrics read as {0}").replace("{0}", lang || "?"), true);
      return Promise.resolve(0);
    }
    var was = area.value, own = {};
    // HERESY 2637b: the base dictionaries alone ("user": false); a lab not restarted since still mixes the Narrator's own list in, so its
    // words are known first and their acutes dropped here
    return fetch("/lab/reader/dict?lang=" + encodeURIComponent(lang)).then(function (r) { return r.ok ? r.json() : {}; }).catch(function () { return {}; }).then(function (d) {
      ((d && d.words) || []).forEach(function (w) { own[bare(w.word)] = true; });
      return lab("/reader/stress", { text: was, lang: lang, user: false });
    }).then(function (r) {
      if (area.value !== was) return 0;               // typed over meanwhile: left as it is
      var c = carry(was, String(r.text || ""), own), homo = (r.homographs || []).map(function (h) { return h.word; });
      if (c.n) {
        var at = area.selectionStart;
        area.focus();
        area.setSelectionRange(0, area.value.length);
        var ok = false;
        try { ok = document.execCommand("insertText", false, c.text); } catch (e) { ok = false; }   // the box's own undo keeps it (Ctrl+Z)
        if (!ok || area.value !== c.text) { area.value = c.text; area.dispatchEvent(new Event("input", { bubbles: true })); }
        try { area.setSelectionRange(at, at); } catch (e) { /* not shown */ }
      }
      // HERESY 3571: no dictionary of the language open here (reader_stress.py's «zaliznyak absent», «lang-uk failed …», «none») is not «every word has
      // its stress»: said by the switch «Before every song» too, once a page
      var out = !c.n && /^(none|(zaliznyak|lang-uk) .+)$/.test(String(r.dict || ""));
      if (out) {
        if (!quiet || !stressApply.said) toastL(tr("No stress dictionary of this language is open in this Studio: nothing was set. docs/NARRATOR-DICTIONARIES.md says how to plug one in"), true);
        stressApply.said = true;
        return 0;
      }
      toastL((c.n ? tr("Stresses from the dictionaries ({0}): {1} set").replace("{0}", lang + " · " + (r.dict || "")).replace("{1}", c.n)
        : tr("Nothing to set: every word the dictionaries know already has its stress")) +
        (homo.length ? " · " + tr("Homographs left to you: {0}").replace("{0}", homo.slice(0, 8).join(", ") + (homo.length > 8 ? "…" : "")) : ""));
      return c.n;
    }).catch(function () {
      toastL(tr("The dictionaries did not answer (the lab is away): the lyrics go as they are"), true);
      return 0;
    });
  }
  function stressMenu(area, style, b) {
    if (!window.HeresyMenu) return stressApply(area, style);
    var r = b.getBoundingClientRect();
    window.HeresyMenu.open(r.left, r.bottom + 4, [
      { label: "Set the dictionaries' stresses now", ui: "book-open", action: function () { stressApply(area, style); } },
      { label: "Before every song in the Musician", checked: stressAuto(), hint: tr("off by default"),
        action: function () { store(STRESS_AUTO, stressAuto() ? null : "on"); } }
    ]);
  }

  // HERESY 1169 (Viktor 08.10.2026: «В редактор лирики можно как в кодовом редакторе отображение номера строки? И вообще…
  // по Alt+K маркировать строки, а по Alt+J прыгать на них. И подсвечивать тонким альфа слоем все музыкальные теги»): a code
  // editor's aids in a lyrics box (the Creator's, beside its meter, and the Writer's). Each line's number in the box's left
  // padding (a wrapped line numbered once, on its first row); Alt+K marks the cursor's line and unmarks it, Alt+J goes to the
  // next mark and Alt+Shift+J to the one before (round), Alt+Shift+K clears them; a marked line's number is amber and a faint
  // band runs along it. Marks follow the lines as text is added or taken above them, and are kept with the text they were
  // made on (a reload brings them back, other lyrics do not). Every [tag] lies under a thin amber layer. A copy of the box's
  // layout (as the meter's) tells where each line and each tag stands.
  // HERESY 1169 (Viktor 08.10.2026: «в редактор нужно линтер добавить, чтобы выявлял незакрытые `[` и другие теги. Только что
  // словил себя. Открыл `[` и не закрыл. Целый блок проебал в синтезе... И из-за этого срань пошла в конце трека»): the lyrics'
  // brackets, line by line. Bad (red): a «[» not closed on its line (what follows it may be lost in the song), a «]» with none
  // open, a «[» inside a tag, an empty tag. Near (amber): a round bracket left open or closed with none open on its line (an echo
  // may run on, so it is asked about, not called wrong). A «[» still being typed on the cursor's line is left alone
  function lint(text) {
    var out = [], at = 0;
    String(text || "").split("\n").forEach(function (line, n) {
      var open = -1, round = [];
      for (var i = 0; i < line.length; i++) {
        var c = line.charAt(i);
        if (c === "[") {
          if (open >= 0) out.push({ line: n, from: at + i, to: at + i + 1, bad: true, say: "a «[» inside a tag" });
          open = i;
        } else if (c === "]") {
          if (open < 0) out.push({ line: n, from: at + i, to: at + i + 1, bad: true, say: "a «]» with no «[» before it" });
          else {
            if (!line.slice(open + 1, i).trim()) out.push({ line: n, from: at + open, to: at + i + 1, bad: true, say: "an empty tag" });
            open = -1;
          }
        } else if (open < 0 && c === "(") round.push(i);
        else if (open < 0 && c === ")") {
          if (round.length) round.pop();
          else out.push({ line: n, from: at + i, to: at + i + 1, bad: false, say: "a «)» with no «(» before it" });
        }
      }
      if (open >= 0) out.push({ line: n, from: at + open, to: at + line.length, bad: true, open: true, say: "a «[» not closed: what follows it may be lost in the song" });
      round.forEach(function (i) { out.push({ line: n, from: at + i, to: at + i + 1, bad: false, say: "a «(» not closed on its line" }); });
      at += line.length + 1;
    });
    return out;
  }
  // HERESY 1436 (Viktor 14.10.2026: «проверка на правильную нумерацию verses, правильное следование арке Verse > Post-Chorus. Пропуски
  // секций разрешены, но в арочной последовательности»): the arc's slips, each {line, from, to, say, args}: the verses numbered 1, 2, 3…;
  // inside a verse's cycle no turning back (Verse › Pre-Chorus › Chorus › Post-Chorus, a section left out allowed); a Bridge or an
  // instrumental part opens the cycle again; an Intro only before the song; nothing sung after an Outro
  var ARC_RANK = { verse: 1, pre: 2, chorus: 3, post: 4 }, ARC_NAME = { verse: "Verse", pre: "Pre-Chorus", chorus: "Chorus", post: "Post-Chorus" };
  function arcKind(name) {
    var n = untimed(name).toLowerCase().replace(/\s+/g, " ").trim(), head = n.split(/\s[–—-]\s|:|\||\/|\(/)[0].trim();
    if (groupOf(name) === null) return null;                  // who sings, what the song is: no section
    if (/\bpre[\s-]?chorus\b|^пред/.test(head)) return "pre";
    if (/\bpost[\s-]?chorus\b/.test(head)) return "post";
    if (/\b(chorus|hook|refrain)\b|^(副歌|припев|приспів|прыпеў)/.test(head)) return "chorus";
    if (/\bverse\b|^(主歌|куплет)/.test(head)) return "verse";
    if (/\bbridge\b|^(桥段|бридж|мост|міст)/.test(head)) return "bridge";
    if (/\b(intro(duction)?|prelude)\b|^(вступ|прелюд)/.test(head)) return "intro";
    if (/\b(outro|ends?|fade[\s-]?out|fadeout|fades out)\b|^(fade|аутро|кода)/.test(head)) return "outro";
    return "inter";                                           // an interlude, a break, a solo, a drop, an instrumental part
  }
  function arc(text) {
    var out = [], at = 0, cur = 0, sung = false, after = null, verses = [], plain = false, numbered = false;
    String(text || "").split("\n").forEach(function (line, n) {
      var m = /^\s*\[([^\[\]\n]+)\]/.exec(line);
      if (m) {
        var name = m[1].trim(), k = arcKind(name), from = at + line.indexOf("["), to = from + m[0].trim().length;
        var slip = function (say, args) { out.push({ line: n, from: from, to: to, bad: false, say: say, args: args || [] }); };
        if (k === "intro") { if (sung) slip("an Intro after the song has begun"); }
        else if (k === "outro") after = name;
        else if (k) {
          if (after && k !== "inter") slip("{0} after the Outro ({1})", [name, after]);
          if (k === "verse") {
            var num = /(\d+)/.exec(untimed(name)), v = num ? +num[1] : null, last = verses.length ? verses[verses.length - 1] : null;
            if (v === null) { if (numbered) slip("an unnumbered Verse among numbered ones"); plain = true; }
            else {
              if (plain && !numbered) slip("Verse {0} after an unnumbered Verse", [v]);
              if (last !== null && v === last) slip("Verse {0} again", [v]);
              else if (last !== null && v < last) slip("Verse {0} after Verse {1}", [v, last]);
              else if (last !== null && v > last + 1) slip("Verse {0} after Verse {1}: Verse {2} is missing", [v, last, last + 1]);
              else if (last === null && v > 1) slip("the first Verse is Verse {0}", [v]);
              numbered = true; verses.push(v);
            }
            cur = 1;
          } else if (k === "bridge" || k === "inter") cur = 1;     // the cycle opens again
          else {
            if (ARC_RANK[k] < cur) slip("{0} after {1}: the arc goes Verse › Pre-Chorus › Chorus › Post-Chorus (a section may be left out, not turned back)",
                                       [name, ARC_NAME[Object.keys(ARC_RANK).filter(function (x) { return ARC_RANK[x] === cur; })[0]]]);
            cur = Math.max(cur, ARC_RANK[k]);
          }
          if (k !== "inter") sung = true;
        }
      } else if (line.trim()) sung = sung || cur > 0;
      at += line.length + 1;
    });
    return out;
  }
  function arcSays(f) { var s = tr(f.say); (f.args || []).forEach(function (a, i) { s = s.replace("{" + i + "}", a); }); return s; }

  // the faults to show: a «[» on the cursor's line is still being typed while the box has the cursor
  function lintShown(area) {
    var here = document.activeElement === area ? area.value.slice(0, area.selectionStart).split("\n").length - 1 : -1;
    return lint(area.value).filter(function (f) { return !(f.open && f.line === here); });
  }

  // the editor's keys said in one place: the meter's «Keys», the Writer's lyrics label
  var KEYS = "The lyrics editor's keys, as in mcedit:\nAlt+K  mark the cursor's line (again: unmark it)\nAlt+J  the next mark · Alt+Shift+J the one before\n" +
    "Alt+O  clear the marks (Alt+Shift+K too)\nAlt+L  go to a line by its number\nCtrl+Y  delete the line\nAlt+↑ Alt+↓  move the line, or the lines selected\n" +
    "[ at a line's start, or Ctrl+Space  the section tags\nCtrl+F  find in the box\nAlt+I  the instruments' and styles' cheat-sheet\nCtrl+Z  take a change back";
  function aids(area, onChange, tipAt) {
    if (!area || area.dataset.aids) return null;
    area.dataset.aids = "1";
    if (tipAt) { tipAt.dataset.tip = tr(KEYS); tipAt.classList.add("lyr-keys-at"); }
    var wrap = area.parentNode;
    if (!wrap.classList.contains("lyr-wrap")) {
      wrap = document.createElement("div");
      wrap.className = "lyr-wrap";
      area.parentNode.insertBefore(wrap, area);
      wrap.appendChild(area);
    }
    function layer(cls) { var d = document.createElement("div"); d.className = cls; d.setAttribute("aria-hidden", "true"); wrap.appendChild(d); return d; }
    var nums = layer("lyr-nums"), tagsl = layer("lyr-tagsl"), mirror = layer("lyr-mirror");
    var KEY = "yue2.lyrMarks." + (area.id || "lyrics"), marks = [], was = area.value, queued = false;
    function sig(v) { var h = 0; for (var i = 0; i < v.length; i++) h = (h * 31 + v.charCodeAt(i)) | 0; return v.length + ":" + h; }
    function keepMarks() { store(KEY, marks.length ? JSON.stringify({ sig: sig(area.value), marks: marks }) : null); }
    function recallMarks() { try { var o = JSON.parse(recall(KEY) || "null"); return o && o.sig === sig(area.value) && Array.isArray(o.marks) ? o.marks : null; } catch (e) { return null; } }
    marks = recallMarks() || [];
    // HERESY 1269 (Viktor 09.10.2026: «Пометка строк через Alt+K в редакторе не персистентна»): the text the page itself puts into the box
    // (the form brought back after a reload, a take or a document loaded) sends no input event, so its marks were never looked for; the
    // box's own value setter looks for them now: the same text, its marks back; another text, none
    (function () {
      var d = Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, "value");
      if (!d || !d.set) return;
      Object.defineProperty(area, "value", { configurable: true, enumerable: true,
        get: function () { return d.get.call(this); },
        set: function (v) { d.set.call(this, v); was = d.get.call(this); marks = recallMarks() || []; later(); } });
    })();
    function shown() { return recall("yue2.lyrNums") !== "off"; }
    function draw() {
      queued = false;
      area.classList.toggle("lyr-numbered", shown());
      if (!area.offsetParent) { nums.innerHTML = tagsl.innerHTML = ""; return; }
      var cs = getComputedStyle(area);
      ["fontFamily", "fontSize", "fontWeight", "lineHeight", "letterSpacing", "paddingTop", "paddingRight", "paddingBottom", "paddingLeft",
       "tabSize", "wordSpacing", "fontVariantLigatures"].forEach(function (k) { mirror.style[k] = cs[k]; });
      mirror.style.width = innerWidth(area, cs) + "px";
      var wornAt = {};                                // HERESY 2350: the worn words by line, beside the tags
      wornOf(area, wornStyle(area)).forEach(function (w) { (wornAt[w.line] = wornAt[w.line] || []).push(w); });
      mirror.innerHTML = area.value.split("\n").map(function (r, i) { return "<div>" + mirrorRow(r, wornAt[i]) + "</div>"; }).join("");
      var bt = parseFloat(cs.borderTopWidth) || 0, bl = parseFloat(cs.borderLeftWidth) || 0, lh = parseFloat(cs.lineHeight) || 20;
      var H = area.clientHeight, st = area.scrollTop, kids = mirror.children, rows = [], bands = [], lints = {};
      lintShown(area).forEach(function (f) { lints[f.line] = lints[f.line] === "bad" || f.bad ? "bad" : "near"; });   // HERESY 1169
      for (var i = 0; i < kids.length; i++) {
        var y = kids[i].offsetTop - st;
        if (y < -lh) continue;
        if (y > H) break;
        var mk = marks.indexOf(i) >= 0;
        if (mk) bands.push('<span class="lyr-band" style="top:' + y + "px;height:" + kids[i].offsetHeight + 'px"></span>');
        rows.push('<div class="lyr-num' + (mk ? " is-mark" : "") + (lints[i] ? " is-lint-" + lints[i] : "") + '" style="top:' + y + "px;height:" + lh + 'px">' + (i + 1) + "</div>");
      }
      [nums, tagsl].forEach(function (l) { l.style.top = (area.offsetTop + bt) + "px"; l.style.left = (area.offsetLeft + bl) + "px"; l.style.height = H + "px"; });
      nums.style.width = Math.max(0, (parseFloat(cs.paddingLeft) || 0) - 6) + "px";
      nums.innerHTML = shown() ? rows.join("") : "";
      tagsl.style.width = innerWidth(area, cs) + "px";
      var mr = mirror.getBoundingClientRect(), k = mirror.offsetWidth ? mr.width / mirror.offsetWidth : 1;
      Array.prototype.forEach.call(mirror.querySelectorAll(".lyr-tm, .lyr-wm"), function (t) {
        var cls = t.classList.contains("lyr-wm") ? "lyr-worn" : "lyr-tag";   // HERESY 2350: a worn word's line under it
        Array.prototype.forEach.call(t.getClientRects(), function (r) {
          var y = (r.top - mr.top) / k - st;
          if (y < -lh || y > H) return;
          bands.push('<span class="' + cls + '" style="left:' + ((r.left - mr.left) / k) + "px;top:" + y + "px;width:" + (r.width / k) + "px;height:" + (r.height / k) + 'px"></span>');
        });
      });
      tagsl.innerHTML = bands.join("");
      if (area.dataset.reading) {                     // HERESY 2947: the Narrator's voices beside its paragraphs stand by the same rows
        var tops = [];
        for (var j = 0; j < kids.length; j++) tops.push(kids[j].offsetTop);
        area.dispatchEvent(new CustomEvent("lyr-drawn", { detail: { tops: tops, scroll: st, lh: lh, H: H, W: area.clientWidth, top: area.offsetTop + bt, left: area.offsetLeft + bl } }));
      }
    }
    function later() { if (!queued) { queued = true; requestAnimationFrame(draw); } }
    function lineAt(pos) { return area.value.slice(0, pos).split("\n").length - 1; }
    function changed() { keepMarks(); later(); if (onChange) onChange(); }
    // marks follow their lines: where the text changed, how many lines it gained or lost there
    area.addEventListener("input", function () {
      var now = area.value;
      if (!marks.length) { var r = recallMarks(); if (r) marks = r; }
      else if (now !== was) {
        var p = 0, n = Math.min(was.length, now.length);
        while (p < n && was.charCodeAt(p) === now.charCodeAt(p)) p++;
        var at = was.slice(0, p).split("\n").length - 1, d = now.split("\n").length - was.split("\n").length, last = now.split("\n").length - 1;
        if (d) marks = marks.filter(function (m) { return d > 0 || m <= at || m > at - d; }).map(function (m) { return m > at ? m + d : m; });
        marks = marks.filter(function (m) { return m <= last; });
        keepMarks();
      }
      was = now;
      later();
      if (onChange) onChange();
    });
    // to a line: the cursor at its start, the line in view (in the box when it scrolls, else in the frame or the page)
    function bring(line) {
      var start = line ? area.value.split("\n").slice(0, line).join("\n").length + 1 : 0;
      area.focus({ preventScroll: true });
      area.setSelectionRange(start, start);
      draw();
      var kid = mirror.children[line];
      if (!kid) return;
      var y = kid.offsetTop, cs = getComputedStyle(area), bt = parseFloat(cs.borderTopWidth) || 0, lh = parseFloat(cs.lineHeight) || 20;
      if (area.scrollHeight > area.clientHeight + 1 && (y < area.scrollTop || y + lh > area.scrollTop + area.clientHeight)) area.scrollTop = Math.max(0, y - area.clientHeight / 3);
      var probe = document.createElement("span");
      probe.style.cssText = "position:absolute;width:1px;visibility:hidden;pointer-events:none;left:" + area.offsetLeft + "px;top:" + (area.offsetTop + bt + y - area.scrollTop) + "px;height:" + lh + "px";
      wrap.appendChild(probe);
      probe.scrollIntoView({ block: "nearest", inline: "nearest" });
      probe.remove();
      later();
    }
    function toggle() {
      var l = lineAt(area.selectionStart), i = marks.indexOf(l);
      if (i >= 0) marks.splice(i, 1); else marks.push(l);
      marks.sort(function (a, b) { return a - b; });
      changed();
    }
    function jump(dir) {
      if (!marks.length) return;
      var l = lineAt(area.selectionStart);
      var to = dir > 0 ? marks.filter(function (m) { return m > l; })[0] : marks.filter(function (m) { return m < l; }).pop();
      if (to === undefined) to = dir > 0 ? marks[0] : marks[marks.length - 1];
      bring(to);
    }
    // HERESY 1169 (Viktor 08.10.2026: «Я в ахуе от мимики бейсиковых трейсов команд mcedit. Хочешь, добавь ещё что-то
    // дельное»): mcedit's keys a lyric writer reaches for: Alt+L to a line by its number, Ctrl+Y the line away, Alt+O the marks
    // away; and Alt+↑ / Alt+↓ move the line (or the lines selected) up or down, their marks with them. Each change goes in as
    // typed (execCommand), so Ctrl+Z takes it back.
    function typeIn(s) {
      var ok = false;
      try { ok = s ? document.execCommand("insertText", false, s) : document.execCommand("delete"); } catch (e) { ok = false; }
      if (!ok) {
        var a = area.selectionStart, b = area.selectionEnd;
        area.value = area.value.slice(0, a) + s + area.value.slice(b);
        area.setSelectionRange(a + s.length, a + s.length);
        area.dispatchEvent(new Event("input", { bubbles: true }));
      }
    }
    function startOf(line) { return line ? area.value.split("\n").slice(0, line).join("\n").length + 1 : 0; }
    function deleteLine() {
      var v = area.value, l = lineAt(area.selectionStart), from = startOf(l), to = v.indexOf("\n", from);
      if (to < 0) { to = v.length; if (from > 0) from -= 1; } else to += 1;     // the line and its newline (the last one: the newline before it)
      if (from === to) return;
      area.setSelectionRange(from, to);
      typeIn("");
    }
    function moveLines(dir) {
      var v = area.value, lines = v.split("\n"), s0 = area.selectionStart, s1 = area.selectionEnd;
      var a = lineAt(s0), b = lineAt(s1 > s0 && v.charAt(s1 - 1) === "\n" ? s1 - 1 : s1);
      if ((dir < 0 && a === 0) || (dir > 0 && b >= lines.length - 1)) return;
      var other = dir < 0 ? lines[a - 1] : lines[b + 1], block = lines.slice(a, b + 1);
      var from = startOf(dir < 0 ? a - 1 : a), to = from + (dir < 0 ? [other].concat(block) : block.concat([other])).join("\n").length;
      var shift = dir < 0 ? -(other.length + 1) : other.length + 1;
      area.setSelectionRange(from, to);
      typeIn((dir < 0 ? block.concat([other]) : [other].concat(block)).join("\n"));
      area.setSelectionRange(s0 + shift, s1 + shift);
      var swap = dir < 0 ? a - 1 : b + 1;
      marks = marks.map(function (m) { return m >= a && m <= b ? m + dir : m === swap ? (dir < 0 ? b : a) : m; }).sort(function (x, y) { return x - y; });
      changed();
    }
    function gotoLine() {
      var n = area.value.split("\n").length, here = lineAt(area.selectionStart) + 1;
      var ask = window.HeresyDialog ? window.HeresyDialog.prompt(tr("Go to line (1–{0})").replace("{0}", n), String(here), { ok: tr("Go") }) : Promise.resolve(window.prompt("Line", String(here)));
      ask.then(function (v) { var k = parseInt(v, 10); if (k >= 1) bring(Math.min(k, n) - 1); else area.focus(); });
    }
    area.addEventListener("keydown", function (e) {
      if (e.isComposing || e.metaKey) return;
      var editable = !area.readOnly && !area.disabled;
      if (e.altKey && !e.ctrlKey) {
        if (e.code === "KeyK") { e.preventDefault(); if (e.shiftKey) { marks = []; changed(); } else toggle(); }
        else if (e.code === "KeyJ") { e.preventDefault(); jump(e.shiftKey ? -1 : 1); }
        else if (e.code === "KeyO" && !e.shiftKey) { e.preventDefault(); marks = []; changed(); }
        else if (e.code === "KeyL" && !e.shiftKey) { e.preventDefault(); gotoLine(); }
        else if ((e.key === "ArrowUp" || e.key === "ArrowDown") && !e.shiftKey && editable) { e.preventDefault(); moveLines(e.key === "ArrowUp" ? -1 : 1); }
      } else if (e.ctrlKey && !e.altKey && !e.shiftKey && e.code === "KeyY" && editable) { e.preventDefault(); deleteLine(); }
    });
    area.addEventListener("scroll", later);
    area.addEventListener("blur", later);                          // HERESY 1169: a «[» left open shows once the cursor leaves
    area.addEventListener("keyup", function (e) { if (/^Arrow|^Enter$|^Home$|^End$|^Page/.test(e.key)) later(); });
    if (window.ResizeObserver) new ResizeObserver(later).observe(area);
    window.addEventListener("resize", later);
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(later);
    later();
    return { draw: later, marks: function () { return marks.slice(); }, next: function () { jump(1); },
      numbers: function (on) { store("yue2.lyrNums", on ? null : "off"); later(); } };
  }

  function attach(area, opts) {
    opts = opts || {};
    var meter = opts.meter, styleBox = opts.style, reading = !!opts.reading;   // HERESY 2883
    if (reading) area.dataset.reading = "1";
    var wrap = document.createElement("div");
    wrap.className = "lyr-wrap";
    area.parentNode.insertBefore(wrap, area);
    wrap.appendChild(area);
    var gutter = document.createElement("div");
    gutter.className = "lyr-gutter";
    gutter.setAttribute("aria-hidden", "true");
    wrap.appendChild(gutter);
    var mirror = document.createElement("div");
    mirror.className = "lyr-mirror";
    mirror.setAttribute("aria-hidden", "true");
    wrap.appendChild(mirror);
    var last = null, queued = false, lastDz = null;   // HERESY 2693: the density gauges of the same text (heresy-density.js)
    function lengthNow() { var s = opts.length ? parseFloat(opts.length()) : 0; return s > 0 ? s : 0; }
    var ax = aids(area, function () { if (meter) paintMeter(last || measure(area.value, latinOf(area.value, styleBox ? styleBox.value : ""))); }, opts.tipAt);   // HERESY 1169; 2478: a label that says the keys
    // HERESY 1453 (Viktor 15.10.2026: «По F5… Нули, пока не развернул свёрнутый блок»): the text the page itself puts into the
    // box (the form back after a reload, a take, a document) sends no input event, and a folded box sends no resize either, so the
    // counts kept the empty box's zeros until it unfolded: the value setter (1269's, which brings the marks back) counts again too
    (function () {
      var d = Object.getOwnPropertyDescriptor(area, "value") || Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, "value");
      if (!d || !d.set) return;
      Object.defineProperty(area, "value", { configurable: true, enumerable: true,
        get: function () { return d.get.call(this); },
        set: function (v) { d.set.call(this, v); last = null; later(); } });
    })();

    // HERESY 1427 (Viktor 14.10.2026: «в подвале редактора отображение статистики разведи на читаемые блоки»): the counts in blocks, their
    // numbers bold (the words read as before); the line numbers and the spelling by the Lyrics' title (opts.head) as icons
    function bold(html) {                             // the text between tags only: an attribute (a tip's «U+0301») stays as it is
      return html.replace(/>([^<]*)</g, function (m, t) { return ">" + t.replace(/(\d[\d\u00a0\u202f ,.]*\d|\d)/g, "<b>$1</b>") + "<"; });
    }
    function block(kind, items) { return items.length ? '<span class="lyr-blk lyr-blk-' + kind + '">' + items.join("") + "</span>" : ""; }
    function paintHead() {
      if (!head) return;
      var n = head.querySelector('[data-lyr="nums"]'), sp = head.querySelector('[data-lyr="spell"]');
      if (n) n.setAttribute("aria-pressed", String(recall("yue2.lyrNums") !== "off"));
      if (sp) sp.setAttribute("aria-pressed", String(recall("yue2.lyrSpell") !== "off"));
    }
    function paintMeter(m) {
      paintHead();
      if (!meter) return;
      var spell = recall("yue2.lyrSpell") !== "off", manual = !!area.dataset.manual;
      var parts = [
        '<span class="lyr-c">' + esc(tr(reading ? "Text: {0} characters · {1} syllables · {2} lines" : "Lyrics: {0} characters · {1} syllables · {2} lines")
          .replace("{0}", num(m.lyrics.chars)).replace("{1}", num(m.lyrics.syl)).replace("{2}", num(m.lyrics.lines))) + "</span>",
        '<span class="lyr-c">' + esc(tr("Tags: {0} characters in {1}").replace("{0}", num(m.tags.chars)).replace("{1}", num(m.tags.n))) + "</span>",
        '<span class="lyr-c">' + esc(tr("In brackets: {0} characters in {1}").replace("{0}", num(m.brackets.chars)).replace("{1}", num(m.brackets.n))) + "</span>"
      ];
      if (m.lyrics.cb && !reading) parts.splice(1, 0, '<span class="lyr-c" data-tip="' + esc(tr("Beats no vowel carries, counted with the syllables in each line's bar (drawn lighter): a word with no vowel (с, в, к, з, й, ў) and a stop closed against an affricate inside a word (глу-п-цо́в)")) + '">' +
        esc(tr("Consonant beats: {0}").replace("{0}", num(m.lyrics.cb))) + "</span>");
      if (m.hand.stress || m.hand.ayin || m.hand.latin) {
        parts.push('<span class="lyr-c lyr-hand" data-tip="' + esc(tr("The phonetic hand: stress marks (U+0301), ayins inside Russian words (a soft о/а), Latin letters inside Russian words (a hard o)")) + '">' +
          esc(tr("Stress {0} · ע {1} · Latin {2}").replace("{0}", num(m.hand.stress)).replace("{1}", num(m.hand.ayin)).replace("{2}", num(m.hand.latin))) + "</span>");
      }
      // HERESY 1168: the stress marks off a vowel (red) and the words with two (amber): each button goes to the next one
      [["faults", "stress", "bad", "Stress marks off a vowel: {0}"], ["twos", "stress2", "near", "Words with two stress marks: {0}"]].forEach(function (k) {
        var list = m.stress[k[0]];
        if (!list.length) return;
        var says = list.slice(0, 12).map(function (f) { return tr("line {0}: {1}").replace("{0}", num(f.line + 1)).replace("{1}", faultSays(f)); });
        if (list.length > 12) says.push(tr("and {0} more").replace("{0}", num(list.length - 12)));
        var head = k[0] === "faults" ? tr("A stress mark (U+0301) stands right after the vowel it stresses. Press to go to the next one.")
                                     : tr("One word, two stress marks: meant, or a slip? Press to go to the next one.");
        parts.push('<button type="button" class="lyr-tog lyr-warn ' + k[2] + '" data-lyr="' + k[1] + '" data-tip="' + esc(head + "\n" + says.join("\n")) + '">' +
          esc(tr(k[3]).replace("{0}", num(list.length))) + "</button>");
      });
      // HERESY 1169: the brackets linted, each kind a press to the next
      var lf = lintShown(area), lbad = lf.filter(function (f) { return f.bad; }), lnear = lf.filter(function (f) { return !f.bad; });
      [[lbad, "lint", "bad", "Tags not closed or astray: {0}"], [lnear, "lint2", "near", "Round brackets to look at: {0}"]].forEach(function (k) {
        if (!k[0].length) return;
        var says = k[0].slice(0, 12).map(function (f) { return tr("line {0}: {1}").replace("{0}", num(f.line + 1)).replace("{1}", tr(f.say)); });
        if (k[0].length > 12) says.push(tr("and {0} more").replace("{0}", num(k[0].length - 12)));
        parts.push('<button type="button" class="lyr-tog lyr-warn ' + k[2] + '" data-lyr="' + k[1] + '" data-tip="' + esc(tr("Press to go to the next one.") + "\n" + says.join("\n")) + '">' +
          esc(tr(k[3]).replace("{0}", num(k[0].length))) + "</button>");
      });
      // HERESY 1436: the arc's slips and the verses' numbers, a press to the next
      var ar = reading ? [] : arc(area.value);
      if (ar.length) {
        var asays = ar.slice(0, 12).map(function (f) { return tr("line {0}: {1}").replace("{0}", num(f.line + 1)).replace("{1}", arcSays(f)); });
        if (ar.length > 12) asays.push(tr("and {0} more").replace("{0}", num(ar.length - 12)));
        parts.push('<button type="button" class="lyr-tog lyr-warn near" data-lyr="arc" data-tip="' + esc(tr("The song's arc and its verses' numbers. Press to go to the next one.") + "\n" + asays.join("\n")) + '">' +
          esc(tr("Arc to look at: {0}").replace("{0}", num(ar.length))) + "</button>");
      }
      // HERESY 2350: the worn words of the lyrics' language, a press to the next one; their list's own button among the tools
      var wf = wornOf(area, styleBox ? styleBox.value : "");
      if (wf.length) {
        var wseen = {}, wsays = [];
        wf.forEach(function (f) { var w = f.word.replace(/\u0301/g, "").toLowerCase(); if (!wseen[w]) { wseen[w] = 1; wsays.push(f.word); } });
        parts.push('<button type="button" class="lyr-tog lyr-warn near" data-lyr="worn" data-tip="' + esc(tr("Words worn out in songs, from the list of the lyrics' language: the Writer's model is told to leave them out. Press to go to the next one.") +
          "\n" + wsays.slice(0, 24).join(", ") + (wsays.length > 24 ? " …" : "")) + '">' + esc(tr("Worn words: {0}").replace("{0}", num(wf.length))) + "</button>");
      }
      // HERESY 2693: the density against the genre's usual (heresy-density.js): the song's figure, its tip the norm, the length, each section;
      // the lines past their genre's p90 a press to the next
      var dzBlk = [];
      if (lastDz) {
        var D = lastDz, S = D.song, f1 = function (x) { return num(Math.round(x * 10) / 10); };
        var band = function (b) { return f1(b[0]) + "–" + f1(b[1]); }, mmss = function (s) { s = Math.round(s); return Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0"); };
        var gname = D.pick.genre || tr("written lyrics");
        var dtip = [tr("The lyrics' density against the usual of their genre in the training set's written lyrics: the song over its length, each section over its estimated time, each line by its beats. It shows and never changes the text."),
          D.pick.by === "word" ? tr("Norm: {0}, by the style's word «{1}»").replace("{0}", gname).replace("{1}", D.pick.word)
            : D.pick.by === "instrument" ? tr("Norm: {0}, by the style's instrument «{1}»").replace("{0}", gname).replace("{1}", D.pick.word)
            : tr("Norm: written lyrics as a whole (no genre word in the style)"),
          tr("Song: {0} beats/s, {1} words/s over {2} (usual {3}, high above {4})").replace("{0}", f1(S.bps)).replace("{1}", f1(S.wps)).replace("{2}", mmss(S.sec))
            .replace("{3}", band(S.band)).replace("{4}", f1(S.band[2])),
          tr(S.squeezed ? "Its length: the sections' usual times squeezed into the Max length, {0}" : "Its length: the sections' usual times, {0}").replace("{0}", mmss(S.sec))];
        D.sections.forEach(function (it) {
          dtip.push(tr("{0}: {1} beats/s over about {2} s (usual {3}, high above {4})").replace("{0}", (it.name || "#" + num(it.line + 1)) + (it.genre !== D.pick.genre ? " (" + (it.genre || tr("written lyrics")) + ")" : ""))
            .replace("{1}", f1(it.bps)).replace("{2}", num(Math.round(it.sec))).replace("{3}", band(it.band)).replace("{4}", f1(it.band[2])));
        });
        dzBlk.push('<span class="lyr-c lyr-dz-song lyr-dz-' + S.lvl + '" data-tip="' + esc(dtip.join("\n")) + '">' +
          esc(tr(S.lvl === "air" ? "Density ({0}): {1} beats/s · much air" : "Density ({0}): {1} beats/s").replace("{0}", gname).replace("{1}", f1(S.bps))) + "</span>");
        var dlong = Object.keys(D.lines).map(Number).filter(function (r) { return D.lines[r].lvl === "red"; }).sort(function (a, b) { return a - b; });
        if (dlong.length) {
          var dsays = dlong.slice(0, 12).map(function (r) { return tr("line {0}: {1} beats (high above {2})").replace("{0}", num(r + 1)).replace("{1}", num(D.lines[r].beats)).replace("{2}", num(D.lines[r].p90)); });
          if (dlong.length > 12) dsays.push(tr("and {0} more").replace("{0}", num(dlong.length - 12)));
          parts.push('<button type="button" class="lyr-tog lyr-warn near" data-lyr="dense" data-tip="' + esc(tr("Lines past the usual of their genre (its p90 for a line of that section). Press to go to the next one. The dashed mark beside each line stands there; the bar's colour still weighs a line against its section's own ruler.") + "\n" + dsays.join("\n")) + '">' +
            esc(tr("Long lines: {0}").replace("{0}", num(dlong.length))) + "</button>");
        }
      }
      // HERESY 1169: the marks (Alt+K) and the line numbers
      var mk = ax ? ax.marks().length : 0;
      if (mk) parts.push('<button type="button" class="lyr-tog lyr-marks" data-lyr="mark" data-tip="' + esc(tr("Marked lines: Alt+K marks the cursor's line or unmarks it, Alt+J goes to the next, Alt+Shift+J to the one before, Alt+Shift+K clears them. Press to go to the next one.")) + '">' +
        esc(tr("Marks: {0}").replace("{0}", num(mk))) + "</button>");
      if (window.HeresyWorn && !reading) parts.push('<button type="button" class="lyr-tog" data-lyr="wornList" data-tip="' + esc(tr("The list of worn words for the lyrics' language: see it, edit it, take the Studio's own back, or mark none")) + '" aria-label="' + esc(tr("Worn words")) + '">' + (window.HeresyIcons ? window.HeresyIcons.ui("list-x") : esc(tr("Worn words"))) + "</button>");   // HERESY 2350; 2620 an icon
      parts.push('<button type="button" class="lyr-tog lyr-keys" data-lyr="keys" data-tip="' + esc(tr(KEYS)) + '" aria-label="' + esc(tr("Keys")) + '">' + (window.HeresyIcons ? window.HeresyIcons.ui("keyboard") : esc(tr("Keys"))) + "</button>");   // HERESY 1169; 2620 an icon
      if (!head) {
      parts.push('<button type="button" class="lyr-tog" data-lyr="nums" aria-pressed="' + (recall("yue2.lyrNums") !== "off") + '" data-tip="' + esc(tr("The lines' numbers in the box, as a code editor shows them (Alt+K marks a line, Alt+J goes to the next mark)")) + '">' + esc(tr("Line numbers")) + "</button>");
      parts.push('<button type="button" class="lyr-tog" data-lyr="spell" aria-pressed="' + spell + '" data-tip="' + esc(tr("The browser's spelling check in the lyrics' language; press to switch it off or on")) + '">' + esc(tr("Spelling")) + "</button>");
      }
      if (manual) parts.push('<button type="button" class="lyr-tog" data-lyr="auto" data-tip="' + esc(tr("The box grows with the words again, as it did before you drew it")) + '">' + esc(tr("Auto height")) + "</button>");
      var counts = parts.filter(function (x) { return x.indexOf('class="lyr-c') >= 0; }).map(bold);
      var words = counts.filter(function (x) { return x.indexOf("lyr-hand") < 0; });
      var look = parts.filter(function (x) { return x.indexOf("lyr-warn") >= 0; });
      var tools = parts.filter(function (x) { return x.indexOf("<button") === 0 && x.indexOf("lyr-warn") < 0; });
      meter.innerHTML = block("words", words.slice(0, words.length - 2)) + block("tags", words.slice(-2)) +
        block("hand", counts.filter(function (x) { return x.indexOf("lyr-hand") >= 0; })) + block("dz", dzBlk.map(bold)) + block("look", look) + block("tools", tools);
    }

    function draw() {
      queued = false;
      var text = area.value, m = measure(text, latinOf(text, styleBox ? styleBox.value : ""));
      last = m;
      try { lastDz = window.HeresyDensity && !reading ? window.HeresyDensity.gauge(text, styleBox ? styleBox.value : "", lengthNow(), m) : null; } catch (e) { lastDz = null; }
      paintMeter(m);
      var spell = recall("yue2.lyrSpell") !== "off";
      area.spellcheck = spell;
      var lang = langOf(text, styleBox ? styleBox.value : "");
      if (lang) area.setAttribute("lang", lang); else area.removeAttribute("lang");
      if (!area.offsetParent || reading) { gutter.innerHTML = ""; return; }   // HERESY 2883: no syllable ruler beside a text read aloud
      // the mirror wraps the lines as the box does, so each row of the meter stands beside its line
      var cs = getComputedStyle(area);
      ["fontFamily", "fontSize", "fontWeight", "lineHeight", "letterSpacing", "paddingTop", "paddingRight", "paddingBottom", "paddingLeft",
       "tabSize", "wordSpacing", "fontVariantLigatures"].forEach(function (k) { mirror.style[k] = cs[k]; });
      mirror.style.width = innerWidth(area, cs) + "px";
      var rows = text.split("\n");
      mirror.innerHTML = rows.map(function (r) { return "<div>" + (esc(r) || "​") + "</div>"; }).join("");
      var top0 = area.offsetTop + parseFloat(cs.borderTopWidth), left = area.offsetLeft + area.clientWidth - 6;
      var lh = parseFloat(cs.lineHeight) || 20, scale = 12;
      m.rows.forEach(function (o) { if (!o.tag) scale = Math.max(scale, o.syl + o.bsyl); });
      Object.keys(m.rulers).forEach(function (g) { scale = Math.max(scale, Math.ceil(m.rulers[g]) + 2); });
      if (lastDz) Object.keys(lastDz.lines).forEach(function (r) { scale = Math.max(scale, Math.ceil(lastDz.lines[r].p90) + 1); });   // HERESY 2693: the genre's mark inside the track
      var W = 64, kids = mirror.children, html = [];
      m.rows.forEach(function (o, i) {
        var y = (kids[i] ? kids[i].offsetTop : i * lh) - area.scrollTop;
        if (y < -lh || y > area.clientHeight) return;
        var ruler = m.rulers[o.group];
        if (o.tag) {
          // HERESY 1168 (Viktor: «Блок Interlude не имеет текста под собою. Там счётчик не нужен»): a section with no words of
          // its own shows its name, no ruler; a tag that is no section (who sings, what the song is) shows nothing; a pause inside
          // a section its name alone, dimmed (the section's count goes on under it)
          if (o.pause) { html.push('<div class="lyr-row lyr-head lyr-pause" style="top:' + y + 'px;height:' + lh + 'px">' + esc(o.pause) + "</div>"); return; }
          if (!o.section) return;
          html.push('<div class="lyr-row lyr-head" style="top:' + y + 'px;height:' + lh + 'px"><span><span>' + esc(o.group) + "</span>" +   // HERESY 1339: the name a text of its own
            (ruler !== undefined && o.lines ? " ≈ " + esc(String(Math.round(ruler * 10) / 10)) : "") + dzHead(i) + "</span></div>");
          return;
        }
        if (!o.syl && !o.bsyl && (o.fault || o.two)) {   // a line of no syllables with a mark gone astray: the mark alone
          html.push('<div class="lyr-row" style="top:' + y + 'px;height:' + lh + 'px"><span class="lyr-n"><span class="lyr-x ' + (o.fault ? "bad" : "near") + '">\u00b4</span></span></div>');
          return;
        }
        if (o.empty || (!o.syl && !o.bsyl)) return;
        var off = ruler === undefined ? null : Math.abs(o.syl - ruler), cls = off === null ? "" : off <= 1 ? " ok" : off <= 3 ? " near" : " far";
        var dl = lastDz ? lastDz.lines[i] : null;   // HERESY 2693: the line against its genre: a dashed mark at its p90, the number amber or red past p75 or p90
        html.push('<div class="lyr-row' + cls + '" style="top:' + y + 'px;height:' + lh + 'px">' +
          '<span class="lyr-track" style="width:' + W + 'px">' +
          '<span class="lyr-bar" style="width:' + Math.round(o.syl / scale * W) + 'px"></span>' +
          (o.cb ? '<span class="lyr-cbar" style="left:' + Math.round((o.syl - o.cb) / scale * W) + "px;width:" + Math.round(o.cb / scale * W) + 'px"></span>' : "") +
          (o.bsyl ? '<span class="lyr-bbar" style="left:' + Math.round(o.syl / scale * W) + "px;width:" + Math.round(o.bsyl / scale * W) + 'px"></span>' : "") +
          (ruler !== undefined ? '<span class="lyr-ruler" style="left:' + Math.round(ruler / scale * W) + 'px;top:' + (-(lh - 6) / 2) + "px;bottom:" + (-(lh - 6) / 2) + 'px"></span>' : "") +
          (dl ? '<span class="lyr-gen" style="left:' + Math.round(dl.p90 / scale * W) + 'px"></span>' : "") +
          '</span><span class="lyr-n' + (dl && dl.lvl !== "ok" ? " lyr-dz-" + dl.lvl : "") + '">' + (o.fault || o.two ? '<span class="lyr-x ' + (o.fault ? "bad" : "near") + '">\u00b4</span>' : "") +
          o.syl + (o.bsyl ? "+" + o.bsyl : "") + "</span></div>");
      });
      gutter.style.top = top0 + "px";
      gutter.style.left = (left - 190) + "px";   // 190: a section's name and its ruler may reach left over its own short tag line
      gutter.style.height = area.clientHeight + "px";
      gutter.innerHTML = html.join("");
    }
    // HERESY 2693: a section's density by its name: filled to its beats per second against its genre's p90, grey to p75, amber, red past p90
    function dzHead(i) {
      var it = lastDz && lastDz.heads[i];
      if (!it) return "";
      return '<span class="lyr-dz lyr-dz-' + it.lvl + '"><span style="width:' + Math.round(Math.min(1, it.bps / it.band[2]) * 100) + '%"></span></span>';
    }
    function later() { if (!queued) { queued = true; requestAnimationFrame(draw); } }

    area.addEventListener("input", later);
    if (opts.lengthBox) opts.lengthBox.addEventListener("input", later);   // HERESY 2693: the Max length squeezes the sections' times
    area.addEventListener("scroll", later);
    if (styleBox) styleBox.addEventListener("input", later);
    if (window.ResizeObserver) new ResizeObserver(later).observe(area);
    window.addEventListener("ruach-lang", later);
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(later);

    // drawn by hand: the height stays (and is kept); «Auto height» gives the growth back
    var drag = null;
    area.addEventListener("pointerdown", function (e) {
      var r = area.getBoundingClientRect();
      if (e.clientX > r.right - 18 && e.clientY > r.bottom - 18) drag = area.offsetHeight;
    });
    window.addEventListener("pointerup", function () {
      if (drag === null) return;
      var was = drag;
      drag = null;
      if (Math.abs(area.offsetHeight - was) < 3) return;
      area.dataset.manual = "1";
      area.style.overflowY = "auto";
      store("yue2.lyricsHeight", String(area.offsetHeight));
      later();
    });
    var kept = parseInt(recall("yue2.lyricsHeight") || "", 10);
    if (kept > 60) { area.dataset.manual = "1"; area.style.height = kept + "px"; area.style.overflowY = "auto"; }
    // HERESY 1168: to a stress mark astray: the letter and its mark selected, the line brought into view (in the box when it
    // scrolls, and in the frame or page around it when it is not seen there: under a lifted frame's sticky Generate bar too,
    // which the frame's own box reaches under; the browser itself scrolls a probe set where the line stands)
    var visit = { stress: -1, stress2: -1, lint: -1, lint2: -1, arc: -1, worn: -1 };   // HERESY 2350: the worn words too
    function lintNext(bad) {                                  // HERESY 1169: to the next bracket fault of its kind
      var list = lintShown(area).filter(function (f) { return !!f.bad === bad; }), k = bad ? "lint" : "lint2";
      if (!list.length) return draw();
      visit[k] = (visit[k] + 1) % list.length;
      draw();
      goTo(list[visit[k]]);
    }
    function goTo(f) {
      area.focus({ preventScroll: true });
      area.setSelectionRange(f.from, f.to);
      var kid = mirror.children[f.line];
      if (!kid) return;
      var y = kid.offsetTop, cs = getComputedStyle(area), bt = parseFloat(cs.borderTopWidth) || 0, lh = parseFloat(cs.lineHeight) || 20;
      if (area.scrollHeight > area.clientHeight + 1) area.scrollTop = Math.max(0, y - area.clientHeight / 3);
      var r = area.getBoundingClientRect(), k = area.offsetWidth ? r.width / area.offsetWidth : 1;
      var px = r.left + k * ((parseFloat(cs.borderLeftWidth) || 0) + (parseFloat(cs.paddingLeft) || 0) + 4), py = r.top + k * (bt + y - area.scrollTop + lh / 2);
      if (px >= 0 && py >= 0 && px < window.innerWidth && py < window.innerHeight && document.elementFromPoint(px, py) === area) return;
      var probe = document.createElement("span");
      probe.setAttribute("aria-hidden", "true");
      probe.style.cssText = "position:absolute;width:1px;visibility:hidden;pointer-events:none;left:" + area.offsetLeft + "px;top:" +
        (area.offsetTop + bt + y - area.scrollTop) + "px;height:" + lh + "px";
      wrap.appendChild(probe);
      probe.scrollIntoView({ block: "center", inline: "nearest" });
      probe.remove();
    }
    var head = null;
    if (opts.head) {                                  // HERESY 1427: the line numbers and the spelling by the Lyrics' title, as icons
      head = document.createElement("span");
      head.className = "label-end lyr-head-togs";
      [["nums", "list-ordered", "Line numbers", "The lines' numbers in the box, as a code editor shows them (Alt+K marks a line, Alt+J goes to the next mark)"],
       ["spell", "spell-check", "Spelling", "The browser's spelling check in the lyrics' language; press to switch it off or on"],
       ["stressdict", "book-open", "Stress dictionaries", "The stress dictionaries (ru, uk, be) in the lyrics: their acutes set where a word has none, now or before every song (off by default); the base dictionaries alone, the Narrator's own word list stays the Narrator's"]].forEach(function (d) {   // HERESY 2637
        var b = document.createElement("button");
        b.type = "button";
        b.className = "btn ghost small icon-btn lyr-head-tog";
        b.dataset.lyr = d[0];
        b.setAttribute("aria-label", d[2]);
        b.dataset.tipHead = d[2]; b.dataset.tip = d[3];   // HERESY 2552 (№37): two keys the page translates as they show (a glued tip stayed English after a change of language)
        b.innerHTML = window.HeresyIcons && window.HeresyIcons.ui ? window.HeresyIcons.ui(d[1]) : d[2];
        head.appendChild(b);
      });
      opts.head.appendChild(head);
      head.addEventListener("click", function (e) { onLyr(e); });
    }
    function onLyr(e) {
      var b = e.target.closest("[data-lyr]");
      if (b && head && head.contains(b)) { e.preventDefault(); e.stopPropagation(); }   // a button inside the label: the box keeps its own focus
      if (!b) return;
      if (b.dataset.lyr === "stress" || b.dataset.lyr === "stress2") {
        var st = stressFaults(area.value), list = b.dataset.lyr === "stress" ? st.faults : st.twos;
        if (!list.length) return draw();
        visit[b.dataset.lyr] = (visit[b.dataset.lyr] + 1) % list.length;
        draw();                                       // the mirror as the text is now, before it is read for the place
        goTo(list[visit[b.dataset.lyr]]);
        return;
      }
      if (b.dataset.lyr === "mark" && ax) return ax.next();                 // HERESY 1169
      if (b.dataset.lyr === "dense") {                    // HERESY 2693: to the next line past its genre's p90, selected
        var dz = lastDz ? Object.keys(lastDz.lines).map(Number).filter(function (r) { return lastDz.lines[r].lvl === "red"; }).sort(function (a, b) { return a - b; }) : [];
        if (!dz.length) return draw();
        visit.dense = ((visit.dense == null ? -1 : visit.dense) + 1) % dz.length;
        var dls = area.value.split("\n"), dn = dz[visit.dense], dfrom = dls.slice(0, dn).join("\n").length + (dn ? 1 : 0);
        draw();
        return goTo({ line: dn, from: dfrom, to: dfrom + (dls[dn] || "").length });
      }
      if (b.dataset.lyr === "worn") {                      // HERESY 2350: to the next worn word, selected
        var wl = wornOf(area, styleBox ? styleBox.value : "");
        if (!wl.length) return draw();
        visit.worn = (visit.worn + 1) % wl.length;
        draw();
        return goTo(wl[visit.worn]);
      }
      if (b.dataset.lyr === "wornList") {                  // HERESY 2350: the list of the lyrics' language (the song's when the box is empty)
        var WW = window.HeresyWorn;
        if (WW) WW.edit(WW.lang(area.value, styleBox ? styleBox.value : "") || WW.songLang()).then(function (changed) { if (changed) { if (ax) ax.draw(); draw(); } });
        return;
      }
      if (b.dataset.lyr === "lint" || b.dataset.lyr === "lint2") return lintNext(b.dataset.lyr === "lint");
      if (b.dataset.lyr === "arc") {                       // HERESY 1436
        var al = arc(area.value);
        if (!al.length) return draw();
        visit.arc = (visit.arc + 1) % al.length;
        draw();
        return goTo(al[visit.arc]);
      }
      if (b.dataset.lyr === "stressdict") return stressMenu(area, styleBox ? styleBox.value : "", b);   // HERESY 2637
      if (b.dataset.lyr === "keys") { if (window.HeresyGuide) window.HeresyGuide.open("creator", "The lyrics' meter and the phonetic hand"); return; }
      if (b.dataset.lyr === "nums" && ax) ax.numbers(recall("yue2.lyrNums") === "off");
      if (b.dataset.lyr === "spell") store("yue2.lyrSpell", recall("yue2.lyrSpell") === "off" ? null : "off");
      if (b.dataset.lyr === "auto") {
        delete area.dataset.manual;
        store("yue2.lyricsHeight", null);
        if (opts.fit) opts.fit(area);
      }
      draw();
    }
    if (meter) meter.addEventListener("click", onLyr);
    later();
    return { draw: draw, aids: ax, lintNext: lintNext, measure: function () { return last || measure(area.value, latinOf(area.value, styleBox ? styleBox.value : "")); } };
  }

  window.HeresyLyrics = { stressApply: stressApply, stressAuto: stressAuto, stressCarry: carry,   // HERESY 2637
    attach: attach, aids: aids, lint: lint, arc: arc, arcSays: arcSays, measure: measure, syllables: syllables, consonantBeats: consonantBeats, groupOf: groupOf, untimed: untimed, stressFaults: stressFaults, latinOf: latinOf };
})();
