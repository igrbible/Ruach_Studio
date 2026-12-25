// HERESY 3486: the Musician's New arrangement card against the mock: what it asks, what it sends, what it says. node heresy/tools/check-arrangement.mjs [a folder for shots]
import { writeFileSync } from "node:fs";
import { finish, guard, launchChrome, onReport, sleep, startMock } from "../../tools/cdp-common.mjs";
guard(280); let ok = 0, bad = 0; const out = process.argv[2];
const check = (n, c, d) => { c ? ok++ : bad++; console.log(`  ${c ? "PASS" : "FAIL"}  ${n}${c ? "" : "  (" + d + ")"}`); };
onReport(() => console.log(`check-arrangement  ${ok} passed, ${bad} failed`));
const BASE = (await startMock(process.cwd() + "/tmp/mock-outputs/instru")).base;
const { send, ev, waitFor, errors } = await launchChrome("profile-instru");
const shot = async (n) => { if (!out) return; const r = await send("Page.captureScreenshot", { format: "png" }); writeFileSync(`${out}/${n}.png`, Buffer.from(r.result.data, "base64")); };
const size = (w, h) => send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: 1, mobile: false });
await send("Page.enable"); await send("Runtime.enable"); await size(1920, 1080);
const HOOK = `(() => { const F = window.fetch, S = window.__S = { synth: [], voice: [], asks: 0, vdone: false, report: null };
  window.fetch = function (u, o) { const url = String(u && u.url || u), J = (b, st) => Promise.resolve(new Response(JSON.stringify(b), { status: st || 200, headers: { "Content-Type": "application/json" } }));
    if (/\\/synth(\\?|$)/.test(url) && o && o.method === "POST") S.synth.push(JSON.parse(o.body));
    if (/\\/lab\\/arrangement\\/voice/.test(url)) { if (o && o.method === "POST") { S.voice.push(JSON.parse(o.body)); return J({ status: "running" }, 202); } S.asks++;
      return S.vdone ? J({ status: "done", name: S.take, title: "Laid", report: S.report }) : J({ status: "running", stage: "the song's voice split off", gpu: null }); }
    if (/\\/lab\\/backing\\/read/.test(url)) { (S.reads = S.reads || []).push(/split=1/.test(url)); S.asked = url; return J(/split=1/.test(url) ? (S.bandAns || { status: "failed", error: "no stems" }) : S.readAns || { status: "failed", error: "no" }); }
    if (/\\/lab\\/guide\\/fw-vocabulary\\/(tw|fw)-vocabulary\\.json/.test(url)) return J({ name: "x", meta: { tracks: 9 }, tags: [["piano", 6676], ["guitar", 3985], ["electric guitar", 2814], ["acoustic guitar", 1916], ["bass", 4827], ["drums", 4673], ["drum machine", 1217], ["synthesizer", 4393], ["violin", 1496], ["rock", 7859], ["jazz", 3699], ["Folk", 7307]].map((x) => ({ tag: x[0], tracks: x[1], category: "instrument", share: 1.2, sources: {}, with_lyrics: 1, with: [] })) });
    return F.apply(this, arguments); }; })()`;
await send("Page.addScriptToEvaluateOnNewDocument", { source: HOOK });
const load = async () => { await send("Page.navigate", { url: BASE }); await sleep(300); await waitFor(`document.readyState === "complete" && document.querySelectorAll("#libList .take").length >= 1 && window.ruachArrBody && window.ruachCv`, 40000); await sleep(900); };
await load(); console.log("  start:", await ev(`document.readyState + " " + typeof window.ruachArrBody + " " + document.querySelectorAll("#libList .take").length + " " + location.href`), errors.slice(0, 3).join(" | "));
const SCORE = "X:1\nT:\nM:4/4\nL:1/16\nQ:1/4=120\nV: Vocal clef=treble name=\"Vocal Melody\" snm=\"Vocal\"\nV: Ins clef=treble name=\"Ins Melody\" snm=\"Inst.\"\nK:C\n% intro\nV: Vocal\n\"C\"z16|\"F\"z16|\nV: Ins\nC4E4G4c4|F4A4c4f4|\n% verse\nV: Vocal\n\"C\"c4e4g4z4|\"G\"d8B8|\nV: Ins\nZ2|\n";
const BAND = SCORE.replace("Z2|", "e4g4c'4z4|G8d8|");
await ev(`(async () => { window.ruachCv("setup", "plan"); window.__S.bandAns = { score: ${JSON.stringify(BAND)}, seconds: 8, grid: {} }; window.__S.readAns = { score: ${JSON.stringify(SCORE)}, seconds: 8, grid: {} }; })()`); await sleep(300);
let o = await ev(`(() => { const $ = (i) => document.getElementById(i), vis = (e) => e.checkVisibility(); const r = { part0: vis($("arrPart")) }; $("backMode").click(); r.back = vis($("backPart")); $("arrMode").click(); r.part = vis($("arrPart")); r.back2 = vis($("backPart")); r.pressed = [$("backMode").getAttribute("aria-pressed"), $("arrMode").getAttribute("aria-pressed")].join(); return r; })()`);
await sleep(300); o.word = await ev(`document.getElementById("cvsScore").textContent`); o.takes = await ev(`document.getElementById("arrTake").options.length`);
check("the card opens its part, closes the backing's, and Score says «by the song»", !o.part0 && o.back && o.part && !o.back2 && o.pressed === "false,true" && o.word === "by the song" && o.takes >= 2, JSON.stringify(o));
await ev(`document.getElementById("arrCard").scrollIntoView({ block: "start" })`); await sleep(400);
const lab3495 = await ev(`(() => { const e = document.querySelector("#arrMode .dw-exp"), c = document.getElementById("arrMode").getBoundingClientRect(), r = e && e.getBoundingClientRect(); return e ? { t: e.textContent, in: r.width > 20 && r.right <= c.right && r.bottom <= c.bottom } : null; })()`);
check("HERESY 3495: the card says it is experimental, inside its own box", lab3495 && lab3495.t === "experimental" && lab3495.in, JSON.stringify(lab3495)); await shot("card-en");
const menu = async (kind) => { await ev(`document.querySelector('[data-arr="${kind}"]').click()`); await sleep(500); return ev(`[...document.querySelectorAll('.hm-menu [role^="menuitem"], .hm [role^="menuitem"]')].map((b) => b.textContent.trim())`); };
const pick = (t) => ev(`(() => { const b = [...document.querySelectorAll('.hm-menu [role^="menuitem"], .hm [role^="menuitem"]')].find((b) => b.textContent.replace("✓", "").trim().startsWith(${JSON.stringify(t)} + " ")); b && b.click(); return !!b; })()`);
const g = await menu("guitar"); await shot("menu-en");
check("a family's list begins with the most frequent name, counts beside, names the vocabulary has not are left out", /^guitar · 3,985/.test(g[0]) && /^electric guitar · 2,814/.test(g[1]) && !g.some((x) => /banjo/.test(x)), JSON.stringify(g));
await pick("electric guitar"); await menu("bass"); await pick("bass"); await menu("drums"); await pick("drums"); await menu("genre"); await pick("rock"); await sleep(200);
const v = () => ev(`document.getElementById("arrStyle").value`);
check("one genre at the head, the instruments after it", (await v()) === "rock, electric guitar, bass, drums", await v());
await menu("genre"); await pick("jazz"); check("another genre takes the first one's place", (await v()) === "jazz, electric guitar, bass, drums", await v());
await menu("keys"); await pick("piano"); await menu("synth"); await pick("synthesizer"); await sleep(200);
check("a fifth instrument is refused with the reason", (await v()) === "jazz, electric guitar, bass, drums, piano" && /Four instruments at most/.test(await ev(`document.body.innerText`)), await v());
await menu("bass"); const chk = await ev(`[...document.querySelectorAll('.hm-menu [role^="menuitem"], .hm [role^="menuitem"]')].map((b) => b.getAttribute("aria-checked") + b.textContent.trim())`); await pick("bass"); check("a name already in is marked, and a second pick takes it out", /^true/.test(chk[0]) && (await v()) === "jazz, electric guitar, drums, piano", chk + (await v()));
await sleep(900); check("the chips under it say the counts", /2,814/.test(await ev(`(document.getElementById("arrHiChips") || {}).innerText || ""`)), await ev(`(document.getElementById("arrHiChips") || {}).innerText || "none"`));
check("every control of the card has its help (help.js)", await ev(`YueHelp.missing().filter((x) => /^arr/.test(x)).length`) === 0, await ev(`YueHelp.missing().join()`));
// refusals
await ev(`document.getElementById("arrTake").value = ""; document.getElementById("arrSing").click()`); await sleep(200);
check("no song chosen: said, nothing sent", /Choose the song/.test(await ev(`document.body.innerText`)) && (await ev(`__S.synth.length`)) === 0, "");
// sung: the form's own style and lyrics untouched
const form0 = await ev(`(() => { const s = document.getElementById("style"), l = document.getElementById("lyrics"); s.value = "my own style"; l.value = "[Verse]\\nmy words"; return [s.value, l.value, document.getElementById("abc").value].join("|"); })()`);
await ev(`(() => { const t = document.getElementById("arrTake"); t.selectedIndex = 1; t.dispatchEvent(new Event("change", { bubbles: true })); __S.take = t.value; document.getElementById("arrSing").click(); })()`);
await waitFor(`__S.voice.length === 1`, 30000);
const b = await ev(`(() => { const b = __S.synth[0]; return { n: __S.synth.length, style: b.style, lyrics: b.lyrics, abc: b.abc, cot: b.cot, ins: b.instrumental, parent: b.parent, title: b.title, fmt: b.output_format, tok: b.semantic_tokens === undefined, voice: __S.voice[0], take: __S.take, busy: document.getElementById("arrSing").disabled }; })()`);
const vocal = (b.abc || "").split("\n").filter((l, i, a) => /^V: Vocal$/.test(a[i - 1] || "")).join("");
check("one song sent: Instrumental first, the section tags alone, the voice's line all rests with its chords, the parent, 24-bit", b.n === 1 && b.style === "Instrumental, jazz, electric guitar, drums, piano." && /^(\[[^\]]+\]\s*)+$/.test(b.lyrics) && /"/.test(vocal) && !/[A-Ga-g]/.test(vocal.replace(/"[^"]*"/g, "")) && b.ins === true && b.cot === "full" && b.parent === b.take && b.fmt === "wav24" && b.tok, JSON.stringify(b));
check("then the lab asked for the voice over that very job, named", b.voice.of === b.take && !!b.voice.job && /own voice/.test(b.voice.title) && b.busy, JSON.stringify(b.voice));
await sleep(500); await shot("running-en");
await ev(`__S.report = { sure: true, check: { within: 0.97, median_ms: 0 }, changed: [{ at: 90, to: 93.9, new_s: 90.8, bars: -2, voiced: 0.9 }, { at: 99, to: 101, new_s: 98, bars: 1, voiced: 0 }] }; __S.vdone = true`);
await waitFor(`/Done:/.test(document.getElementById("arrStatus").textContent)`, 12000);
const said = await ev(`document.getElementById("arrStatus").textContent`); check("done, in words: the share that agrees, the bars left out and added", /97 %/.test(said) && /left out at 1:30 of the song: 2, with the words/.test(said) && /added at 1:38: 1/.test(said), said);
check("an arrangement that is not the song's is said so, with no number to trust", (await ev(`window.ruachFollowSaid({ sure: false, check: { within: 0.94 }, changed: [{ at: 79, to: 85, new_s: 80, bars: 0 }] })`)) === "The arrangement strays from the song: listen before you use it, or play it again", "");
check("the form's own style, lyrics and score as they were", (await ev(`[document.getElementById("style").value, document.getElementById("lyrics").value, document.getElementById("abc").value].join("|")`)) === form0, "");
check("the card free again", !(await ev(`document.getElementById("arrSing").disabled`)), "");
await ev(`window.ruachCv("setup", "plan"); document.getElementById("arrCard").scrollIntoView({ block: "start" })`); await sleep(500); await shot("done-en");
const bars = async () => ev(`JSON.stringify(YueInstrumental.parse(__S.synth[__S.synth.length - 1].abc).voices.Ins.notes.slice(8))`);
check("the song read whole, then without its voice, and the bars under the voice hold what the band plays there", (await ev(`JSON.stringify(__S.reads)`)) === "[false,true]" && (await bars()) === "[[8,76,1],[9,79,1],[10,84,1],[12,67,2],[14,74,2]]", (await ev(`JSON.stringify(__S.reads)`)) + (await bars()));
await ev(`__S.reads = []; document.getElementById("arrVoice").checked = false; document.getElementById("arrSing").click()`); await waitFor(`__S.synth.length === 2`, 20000); await sleep(600);
check("without the voice nothing is split: the chords' roots in the bars under it, and no voice asked for", (await bars()) === "[[8,48,4],[12,55,4]]" && (await ev(`JSON.stringify(__S.reads)`)) === "[false]" && (await ev(`__S.voice.length`)) === 1 && /in the queue/.test(await ev(`document.getElementById("arrStatus").textContent`)), (await bars()) + (await ev(`document.getElementById("arrStatus").textContent`)));
await ev(`__S.bandAns = null; __S.reads = []; document.getElementById("arrVoice").checked = true; document.getElementById("arrSing").click()`); await waitFor(`__S.synth.length === 3`, 20000); await sleep(600);
check("no stems to be had: the roots in their place, sung all the same", (await bars()) === "[[8,48,4],[12,55,4]]" && (await ev(`JSON.stringify(__S.reads)`)) === "[false,true]", (await bars()) + (await ev(`JSON.stringify(__S.reads)`)));
// HERESY 3497: a take's own score serves when it names a tempo and chords; else it is written from the sound, by the transcriber whose chords read here
const own = async (abc) => { const n = await ev(`__S.synth.length`); await ev(`(async () => { __S.reads = []; document.getElementById("arrVoice").checked = false; const r = await ruachTakeRequest(__S.take); r.abc = ${JSON.stringify(abc)}; ruachFindTakeFull(__S.take).has_score = true; document.getElementById("arrSing").click(); })()`);
  await waitFor(`__S.synth.length === ${n + 1}`, 20000); await sleep(600); return ev(`(() => { const a = __S.synth[__S.synth.length - 1].abc; return { q: (a.match(/^Q:.*$/m) || [])[0], cot: YueInstrumental.mode(a), sec: (a.match(/^% .*$/gm) || []).join(), reads: JSON.stringify(__S.reads), asked: __S.asked }; })()`); };
await ev(`__S.readAns = { score: ${JSON.stringify(SCORE.replace("=120", "=85"))}, seconds: 8, grid: {} }`);
let w = await own(SCORE.replace("=120", "=90").replace("% intro", "% silence")); check("its own score with a tempo and chords is taken as it is, «silence» sung as an intro", w.q === "Q:1/4=90" && w.reads === "[]" && w.sec === "% intro,% verse", JSON.stringify(w));
w = await own(SCORE.replace("Q:1/4=120\n", "")); check("one in free tempo: the score is written from the sound, never sung at a made-up 120", w.q === "Q:1/4=85" && w.reads === "[false]" && /transcriber=sheetsage2-bf16/.test(w.asked), JSON.stringify(w));
w = await own(SCORE.replace(/"[^"\n]*"(?=[a-gz])/g, "")); check("one without chords (Melody only): written from the sound, with them", w.q === "Q:1/4=85" && w.cot === "full" && w.reads === "[false]", JSON.stringify(w));
check("no page errors", errors.length === 0, errors.slice(0, 3).join(" | "));
for (const lang of ["ru", "he", "de"]) { await ev(`localStorage.setItem("yue2.lang", "${lang}")`); await load(); await ev(`window.ruachCv("setup", "plan"); document.getElementById("arrMode").getAttribute("aria-pressed") === "true" || document.getElementById("arrMode").click(); (() => { const s = document.getElementById("arrStyle"); s.value = "rock, electric guitar, bass, drums"; s.dispatchEvent(new Event("input", { bubbles: true })); })()`); await sleep(1200); await ev(`document.getElementById("arrCard").scrollIntoView({ block: "start" })`); await sleep(400); await shot("card-" + lang);
  if (lang !== "de") { await size(420, 900); await sleep(900); await ev(`document.getElementById("arrCard").scrollIntoView({ block: "start" })`); await sleep(400); await shot("narrow-" + lang); if (lang === "ru") { await ev(`document.getElementById("arrSing").scrollIntoView({ block: "center" })`); await sleep(300); await shot("narrow-ru-foot"); } const over = await ev(`(() => { const c = document.getElementById("arrCard").getBoundingClientRect(); return [...document.querySelectorAll("#arrCard *")].filter((e) => e.checkVisibility() && (e.getBoundingClientRect().right > c.right + 1 || e.getBoundingClientRect().left < c.left - 1)).map((e) => (e.id || String(e.className.baseVal || e.className)) + JSON.stringify(e.getBoundingClientRect()) + "in" + Math.round(c.left) + "-" + Math.round(c.right)).slice(0, 2); })()`); check(`nothing leaves the card at 420 px (${lang})`, over.length === 0, JSON.stringify(over)); await size(1920, 1080); }
  const left = await ev(`[...document.querySelectorAll("#arrCard strong, #arrCard small, #arrCard h4, #arrCard .label, #arrCard .row-hint, #arrCard button, #arrCard .check span")].map((e) => e.textContent.trim()).filter((t) => /\\b(the|your|song|bars|Guitars|Keyboards|Play)\\b/.test(t)).slice(0, 4)`); check(`no English left in the card (${lang})`, left.length === 0, JSON.stringify(left)); }
await finish(bad);
