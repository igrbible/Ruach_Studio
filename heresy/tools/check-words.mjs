// HERESY 3572 (the audit of 28.12.2026, A-41, A-83, A-84, A-89): what the page says in its toasts and windows, read out of its sources, no browser and no server.
//   node heresy/tools/check-words.mjs [the page's folder]
// 1. Every sentence given to a toast, an undo, a question or tr(), glued together with «+» as it may be, has its line in the catalogs («Pinned here»,
//    «Liked: 2», «Rename the workspace “X”» stood in English in twelve languages and nothing noticed).
// 2. A number and the word after it agree (heresy-count.js), in every language: 1, 2, 5, 21, 0; and a word that follows a number in a catalog and is in
//    no list there is named, so a new sentence cannot bring «2 семплов» back.
// 3. The user's own names are not put through the catalogs. 4. Every catalog holds the same keys.
import { readFileSync, readdirSync, existsSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { spawnSync } from "node:child_process";
import { createRequire } from "node:module";
import vm from "node:vm";

const here = dirname(fileURLToPath(import.meta.url));
if (!process.execArgv.includes("--expose-internals")) {          // node's own parser of JavaScript: nothing to install
  const r = spawnSync(process.execPath, ["--expose-internals", fileURLToPath(import.meta.url), ...process.argv.slice(2)], { stdio: "inherit" });
  process.exit(r.status ?? 2);
}
const acorn = createRequire(import.meta.url)("internal/deps/acorn/acorn/dist/acorn");
const DIR = process.argv[2] ? resolve(process.argv[2]) : resolve(here, "..", "..", "build", "tools", "console");
if (!existsSync(join(DIR, "heresy-i18n.js"))) { console.log("no page sources in " + DIR); process.exit(2); }
let passed = 0, failed = 0;
const check = (name, ok, detail) => { ok ? passed++ : failed++; console.log(`  ${ok ? "PASS" : "FAIL"}  ${name}${!ok && detail ? "\n        " + detail : ""}`); };
const read = (f) => readFileSync(join(DIR, f), "utf8");

// ---- the page's own i18n with every catalog
const win = { addEventListener() {}, dispatchEvent() {} };
const ctx = vm.createContext({ window: win, document: { addEventListener() {} }, navigator: { language: "en" }, localStorage: { getItem: () => null }, Intl, WeakMap, Map, console });
win.window = win;
for (const f of ["heresy-count.js", "heresy-i18n.js"]) vm.runInContext(read(f), ctx);
ctx.RuachI18n = win.RuachI18n;
const cats = {}, add = win.RuachI18n.add;
win.RuachI18n.add = (l, o) => { cats[l] = Object.assign(cats[l] || {}, o); add(l, o); };
const catFiles = readdirSync(DIR).filter((f) => /^heresy-i18n-[a-z]+\.js$/.test(f));
for (const f of catFiles) vm.runInContext(read(f), ctx);
const shared = Object.fromEntries(Object.entries(cats).map(([l, c]) => [l, Object.keys(c)]));
if (existsSync(join(DIR, "heresy-reader-i18n.js"))) vm.runInContext(read("heresy-reader-i18n.js"), ctx);
const { look } = win.RuachI18n, { agree, many, knows } = win.RuachCount, langs = Object.keys(shared);

// ---- 1. what is said
const SLOT = "\u0001";
// each sentence an expression may make; what is not written there is a slot
function made(n) {
  if (!n) return [SLOT];
  if (n.type === "Literal") return [typeof n.value === "string" ? n.value : SLOT];
  if (n.type === "TemplateLiteral") return [n.quasis.map((q) => q.value.cooked).join(SLOT)];
  if (n.type === "BinaryExpression" && n.operator === "+") { const out = []; for (const a of made(n.left)) for (const b of made(n.right)) if (out.length < 400) out.push(a + b); return out; }
  if (n.type === "ConditionalExpression") return [...made(n.consequent), ...made(n.alternate)];
  if (n.type === "LogicalExpression") return [...new Set([...made(n.left), ...made(n.right)])];
  return [SLOT];                                       // tr(…) inside is read on its own; a name, a number, a call is a slot
}
const SAYS = { __proto__: null, toast: [0], undoable: [0], act: [1], ask: [0], guarded: [0, 1], askWs: [0], askName: [0], toastOnce: [1], toastWhy: [0], plOp: [1], say: [0], tr: [0], tl: [0], confirm: [0], prompt: [0], choose: [0], pick: [0] };
// not sentences, or not to be translated
const NOT = [/^ask \| \/?[a-z/]*\u0001?$/, /^(?:act|say|prompt) \| (?:ins|Line)$/, /\.zip$/, /^prompt \| \u0001[^]*ssh /, /HTTP \u0001/, /^(?:\w+) \| (?:DAWproject|REAPER): /, / LUFS, | dBTP|, LRA /, /^confirm \| training\//, /\(flow \u0001/, /\u0001 · GPU\u0001$/,
  // the slot is one of the Studio's own words, and the whole of each has its line
  /^tr \| \{0\} and \{1\} share their layers/, /^tr \| \u0001 (?:halves|half)$/, /^tr \| This file has no \u0001 half$/, /^tr \| The Artist's run failed: $/, /^tr \| 1 picture · /];
const NUMS = ["3", "14", "5", "27", "6", "8", "9"], NAMES = ["Ωa", "Ωb", "Ωc", "Ωd", "Ωe", "Ωf", "Ωg"];
const NOUNS = ["3 pictures", "1 picture", "music", "sound"];
function known(text, lang) {
  const tries = [];
  if (/^\u0001\n/.test(text)) text = text.replace(/^\u0001\n+/, "");
  for (const f of [(i) => NUMS[i % 7], (i) => NAMES[i % 7], (i) => (i % 2 ? NUMS : NAMES)[i % 7], (i) => (i % 2 ? NAMES : NUMS)[i % 7], (i) => (i < 2 ? NAMES : NUMS)[i % 7], (i) => NOUNS[0], (i) => (i ? NUMS[i] : NOUNS[0]), (i) => (i ? NOUNS[0] : NUMS[0]), (i) => (i ? NUMS[i] : "Ωa, line 3 (Ωb–Ωc)")]) {
    let k = 0; tries.push(text.replace(/\u0001|\{(#?)\d\}/g, (_, num) => (num === "#" ? NUMS[k++ % 7] : f(k++))));
  }
  tries.push(text.replace(/\u0001/g, ""), text.replace(/\u0001$/, "").replace(/\u0001/, "Ωa").replace(/\u0001/g, "3"), text.replace(/\u0001$/, " 3"), text.replace(/\u0001$/, " · copied"));
  const has = (s) => { s = s.trim(); return !/\p{L}{3}/u.test(s.replace(/Ω\w/g, "")) || [s, "\u26a0 " + s].some((q) => look(q, lang) !== null || look(q, lang, 0, true) !== null || (many(q) !== q && look(many(q), lang) !== null)); };
  const lines = (s) => s.includes("\n") && s.split("\n").every((l) => !l.trim() || has(l)), cut = (s) => s.indexOf("\n\n");   // a dialog's first paragraph is its title, the rest one text
  return tries.some((s) => has(s) || lines(s) || (cut(s) > 0 && has(s.slice(0, cut(s))) && (has(s.slice(cut(s) + 2)) || lines(s.slice(cut(s) + 2)))));
}
const unsaid = [], sources = readdirSync(DIR).filter((f) => /\.js$/.test(f) && !/i18n|^help\.js|^heresy-(radio|case|count|logo)/.test(f));
let sentences = 0;
for (const f of sources) {
  const src = read(f), ast = acorn.parse(src, { ecmaVersion: "latest", locations: true });
  (function walk(n) {
    if (n.type === "CallExpression") {
      const c = n.callee, name = c.type === "Identifier" ? c.name : c.type === "MemberExpression" && !c.computed ? c.property.name : "";
      if (name === "pick" && !(c.type === "MemberExpression" && src.slice(c.object.start, c.object.end).endsWith("HeresyDialog"))) return kids(n);   // the roll and the cards have a pick() of their own
      for (const i of SAYS[name] || []) for (const s of new Set(made(n.arguments[i]))) {
        if (!/[A-Za-z]{3}/.test(s.replace(/\u0001/g, "")) || NOT.some((r) => r.test(name + " | " + s))) continue;
        sentences++;
        if (!known(s, "ru")) unsaid.push(`${f}:${n.loc.start.line} ${name}: ${s.replace(/\u0001/g, "□").slice(0, 160)}`);
      }
    }
    kids(n);
    function kids(n) { for (const k in n) { const v = n[k]; if (Array.isArray(v)) v.forEach((x) => x && x.type && walk(x)); else if (v && typeof v.type === "string") walk(v); } }
  })(ast);
}
check(`every sentence the page says has its line in the catalogs (${sentences} read in ${sources.length} files)`, sentences > 2000 && !unsaid.length, unsaid.length + ":\n        " + unsaid.slice(0, 40).join("\n        "));

// ---- 4. the same keys everywhere
const flat = (k) => k.replace(/\s+/g, " ").trim(), all = new Set(shared.ru.map(flat)), odd = langs.flatMap((l) => shared[l].filter((k) => !all.has(flat(k))).map((k) => l + " more: " + k));
const less = langs.filter((l) => new Set(shared[l].map(flat)).size !== all.size).map((l) => l + " " + new Set(shared[l].map(flat)).size + " of " + all.size);
check(`the twelve catalogs hold the same ${all.size} keys`, langs.length === 12 && !odd.length && !less.length, less.concat(odd.slice(0, 5)).join(" · "));

// ---- 2. counts
const EN = [["1 takes go into it.", "1 take goes into it."], ["2 takes go into it.", "2 takes go into it."], ["21 takes", "21 takes"], ["Delete 1 files (1 lines, 1 steps)?", "Delete 1 file (1 line, 1 step)?"], ["1 of them are not shown here", "1 of them is not shown here"],
  ["1 new takes", "1 new take"], ["Once more: 1 takes, from 1 workspaces. Sure?", "Once more: 1 take, from 1 workspace. Sure?"], ["GPU 1 runs hot; line 1 takes long; 0.1 steps; 1:1 takes; 11 files", "GPU 1 runs hot; line 1 takes long; 0.1 steps; 1:1 takes; 11 files"],
  ["1 take holds takes", "1 take holds takes"], ["1 copies of 1 entries, 1 halves, 1 batches", "1 copy of 1 entry, 1 half, 1 batches"], ["1 were no longer in the library", "1 was no longer in the library"]];
check("English: one is one («1 takes go into it» → «1 take goes into it»), and a name with a number is left alone", EN.every(([a, b]) => agree(a, "en") === b), EN.filter(([a, b]) => agree(a, "en") !== b).map(([a, b]) => agree(a, "en") + " ≠ " + b).join(" · "));
const SAID = { ru: ["1 семпл", "2 семпла", "5 семплов", "21 семпл", "из 2 файлов", "из 1 файла", "за 1 минуту"], uk: ["1 семпл", "2 семпли", "5 семплів", "21 семпл", "з 2 файлів", "з 1 файлу", "за 1 хвилину"], be: ["1 сэмпл", "2 сэмплы", "5 сэмплаў", "21 сэмпл", "з 2 файлаў", "з 1 файла", "за 1 хвіліну"] };
const FROM = { ru: ["1 семплов", "2 семплов", "5 семплов", "21 семплов", "из 2 файлов", "из 1 файлов", "за 1 минут"], uk: ["1 семплів", "2 семплів", "5 семплів", "21 семплів", "з 2 файлів", "з 1 файлів", "за 1 хвилин"], be: ["1 сэмплаў", "2 сэмплаў", "5 сэмплаў", "21 сэмплаў", "з 2 файлаў", "з 1 файлаў", "за 1 хвілін"] };
const wrong = Object.keys(SAID).flatMap((l) => FROM[l].map((s, i) => [agree(s, l), SAID[l][i], l]).filter(([a, b]) => a !== b));
check("Russian, Ukrainian, Belarusian: one, few, many, and the genitive after «из»", !wrong.length, wrong.map((x) => x.join(" ≠ ")).join(" · "));
const NOUN = read("heresy-count.js").match(/var EN = \(([^;]+)\)\.split/)[1].match(/[a-z]+/g).join("|");
const COUNTED = new RegExp("\\{#?(\\d)\\}[ \\u00a0](?:[a-z-]+ )?(?:" + NOUN + ")(?![\\w-])", "g");
// what may follow a number and does not change with it: a verb, a preposition, an abbreviation, a word of one form
const FREE = { ru: "отвечает планирует со в уйдут не записанных ч прошлым по мин идёт", uk: "відповідає планує зі у підуть не записаних год минулими по хв йде раза за", be: "адказвае плануе са у пойдуць не запісаных гадз мінулых па хв ідзе раза",
  de: "Zeichen Adapter Adaptern antwortet plant mit in gehen nimmt Titeln Titel auf von läuft", el: "bytes απαντά σχεδιάζει με καρέ μπλοκ σε πηγαίνουν δεν βήματά μουσικούς λεπτών τρέχει", es: "responde planifica con en van no solo",
  fr: "temps pas entendues répond planifie avec gardées fois dans vont ne dernières premières derniers s'entendent sur en de ont n'ont", he: "עונה מתכנן עם צעדי לא המדידות חילופי רצפי לרצועות רץ", it: "file byte token take risponde pianifica con frame in vanno non preset di sentite set gira",
  pt: "responde planeja com em vão não só" };
const lost = [], forms = [];
for (const l of langs.filter((x) => FREE[x])) {
  const list = new Set([...knows(l), ...FREE[l].split(" ")]), pr = new Intl.PluralRules(l);
  for (const [k, v] of Object.entries(cats[l])) for (const m of k.matchAll(COUNTED)) {
    if (typeof v === "string") {
      const w = v.match(new RegExp("\\{#?" + m[1] + "\\}[ \\u00a0]([\\p{L}\\p{M}'’-]+)(?:[ \\u00a0]([\\p{L}\\p{M}'’-]+))?", "u"));
      if (w && !list.has(w[1]) && !list.has(w[1] + " " + w[2])) lost.push(`${l}: «${w[1]}» in «${v.slice(0, 80)}»`);
    } else if (m[1] === (k.match(/\{#(\d)\}/) || [])[1]) for (const n of [1, 2, 5, 21]) {   // the number its forms go by is the key's first; its own forms are right as they are: the rule leaves them
      const s = (v[pr.select(n)] ?? v.other ?? v.many ?? v.one).replace(/\{#?(\d)\}/g, (_, d) => (d === m[1] ? n : "Ω")), a = agree(s, l);
      if (a !== s) forms.push(`${l}: «${s.slice(0, 80)}» → «${a.slice(0, 80)}»`);
    }
  }
}
check("the word after a number in every translation is one heresy-count.js can bend, or one that does not change", !lost.length, lost.length + ": " + lost.slice(0, 12).join(" · "));
// the verb after the counted word (a hostile reader, 29.12: «Очередь полна: 1 трек ждут или идут»). Read out of the catalogs by their English keys, 1 in the count
const VERBS = [["The queue is full: {0} tracks wait or run", { en: "1 track waits or runs", ru: "1 трек ждёт или идёт", uk: "1 трек чекає або йде", be: "1 трэк чакае або ідзе", de: "1 Track wartet oder läuft", fr: "1 piste attend ou tourne", es: "1 pista espera o se genera",
    it: "1 traccia attende o è in corso", pt: "1 faixa espera ou corre", el: "1 κομμάτι περιμένει ή τρέχει", he: "1 רצועה ממתינה או רצה" }],
  ["The line to the Studio is stuck: {0} requests have", { en: "1 request has waited", ru: "1 запрос ждёт дольше", uk: "1 запит чекає довше", be: "1 запыт чакае даўжэй", de: "1 Anfrage wartet seit", fr: "1 requête attend depuis", es: "1 petición lleva más",
    it: "1 richiesta aspetta da", pt: "1 pedido espera há", el: "1 αίτημα περιμένει πάνω", he: "1 בקשה ממתינה יותר" }],
  ["{0} gaps of the intro now play", { ru: "1 пропуск интро теперь играет", uk: "1 прогалина інтро тепер грає", be: "1 пропуск інтра цяпер грае", de: "1 Lücke des Intros spielt", fr: "1 trou de l'intro joue", it: "1 vuoto dell'intro ora suona" }],
  ["{0} workspaces now show", { ru: "1 пространство теперь показывает", uk: "1 простір тепер показує", be: "1 прастора цяпер паказвае", de: "1 Arbeitsbereich zeigt sein", it: "1 spazio ora mostra il suo" }],
  ["A run started elsewhere, “{0}”: {1} of", { ru: "1 из 5 семплов не лёг", uk: "1 з 5 семплів не ліг", be: "1 з 5 сэмплаў не лёг", de: "1 von 5 Takes ist nicht", fr: "1 prise sur 5 n'est pas arrivée", es: "1 de 5 tomas no llegó", it: "1 take su 5 non è finito", el: "1 από 5 λήψεις δεν μπήκε", he: "1 מתוך 5 טייקים לא נחת" }]];
const bent = [];
for (const [start, by] of VERBS) for (const [l, want] of Object.entries(by)) {
  const key = Object.keys(cats.ru).find((k) => k.startsWith(start)), text = key && (l === "en" ? key : cats[l][key]);
  const got = text ? agree(text.replace(/\{#?(\d)\}/g, (_, d) => (start.includes("“{0}”") ? { 0: "Ω", 1: "1", 2: "5" }[d] ?? "Ω" : d === "0" ? "1" : "20")), l) : "no such line";
  if (!got.includes(want)) bent.push(`${l}: «${got.slice(0, 130)}»`);
}
check("the verb after a count of one agrees too, in every language that bends it", !bent.length, bent.join("\n        "));
const STAYS = [["ru", "21 трек ждёт или идёт", "21 трек ждёт или идёт"], ["ru", "22 трека ждут или идут", "22 трека ждут или идут"], ["ru", "из 1 файла идут", "из 1 файла идут"], ["de", "die Kette auf 1 Take laufen lassen", "die Kette auf 1 Take laufen lassen"], ["fr", "5 prises sur 5 n'ont", "5 prises sur 5 n'ont"]];
check("  and nothing else is bent: 22, «из 1 файла», an infinitive", STAYS.every(([l, a, b]) => agree(a, l) === b), STAYS.map(([l, a]) => agree(a, l)).join(" · "));
check("a translation with plural forms of its own is left as it is", !forms.length, forms.slice(0, 6).join(" · "));
check("«1 take goes into it» finds the forms of «{0} takes go into it»", look(many("1 take goes into it."), "ru") !== null && many("2 takes go") === "2 takes go");

// ---- 3. names, and the filter's «liked»
check("a section named «Instrumental» stands as written in a sentence that names it", langs.every((l) => /Instrumental/.test(look("Section “Instrumental” made in “Pop”", l) || "")), langs.map((l) => look("Section “Instrumental” made in “Pop”", l)).join(" · "));
const noun = { ru: /оценка/, uk: /оцінка/, be: /адзнака/, el: /αξιολόγηση/, es: /valoración/, it: /valutazione/, he: /דירוג/ };
check("«liked» in the filter is what «disliked» is not, never «a rating»", Object.keys(noun).every((l) => !noun[l].test(cats[l]["liked"])), Object.keys(noun).map((l) => l + " " + cats[l]["liked"]).join(" · "));
console.log(`\ncheck-words  ${passed} passed, ${failed} failed`);
process.exit(failed ? 1 : 0);
