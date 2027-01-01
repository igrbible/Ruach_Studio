// HERESY 3584: the card «Instrumental» in Setup → Plan: folded one row and the Plan's own things in sight at 1366×768; each button turns the switch its way has,
// a way chosen elsewhere lights it, the lit one pressed again puts back what was; grey with its reason; the guard's state in words with its switch; the way
// kept over an F5; the recording a score was written from named as the take's parent; what Send to VirtualDJ says; every language, nothing cut.
// Run it from an install's root (or a stand of it): YUE2_CHROME=… node heresy/tools/check-instru-card.mjs. SHOTS=folder keeps the pictures.
import { cpSync, readFileSync, readdirSync, writeFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
const { B, G, R, X, finish, guard, launchChrome, onReport, sleep, startMock } = await import(pathToFileURL(process.cwd() + "/tools/cdp-common.mjs"));
guard(1500); let passed = 0, failed = 0;
const check = (n, ok, d) => { ok ? passed++ : failed++; console.log(`  ${ok ? G + "PASS" : R + "FAIL"}${X}  ${n}${!ok && d ? "  (" + JSON.stringify(d).slice(0, 700) + ")" : ""}`); };
onReport(() => console.log(`\n${B}check-instru-card${X}  ${passed} passed, ${failed} failed`));
const OUT = process.cwd() + "/tmp/mock-outputs/instru-card", BASE = (await startMock(OUT)).base, { send, ev, waitFor, errors } = await launchChrome("profile-instru");
await send("Page.enable"); await send("Runtime.enable");
const size = (w, h) => send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: 1, mobile: false });
await send("Page.addScriptToEvaluateOnNewDocument", { source: `(() => {
  const L = window.__lab = { way: sessionStorage.getItem("__way") || "own" }, real = window.fetch;
  const json = (b) => Promise.resolve(new Response(JSON.stringify(b), { status: 200, headers: { "Content-Type": "application/json" } }));
  window.fetch = (u, o) => { const s = String(u && u.url || u);
    if (s.startsWith("/lab/voice/marks")) return json({ marks: {}, pending: [], way: L.way });
    if (s.startsWith("/lab/virtualdj/send")) return json(Object.assign({ sent: 2, host: "127.0.0.1", port: 19090, note: "" }, L.vdj || {}));
    return real(u, o); }; })();` });
const load = async () => { await send("Page.navigate", { url: BASE }); await sleep(400);
  await waitFor(`document.readyState === "complete" && document.querySelectorAll("#libList .take").length >= 1 && !!window.HeresyInstru`, 120000); await sleep(900);
  await ev(`(async () => { window.ruachCv("setup", "plan"); await HeresyVoice.refresh(); return true; })()`); await sleep(300); };
const pic = async (name) => { if (!process.env.SHOTS) return; const p = await send("Page.captureScreenshot", { format: "png" }); writeFileSync(process.env.SHOTS + "/" + name + ".png", Buffer.from(p.result.data, "base64")); };
const see = () => ev(`(() => { const $ = (i) => document.getElementById(i), ways = [...document.querySelectorAll("#insWays [data-ins]")];
  return { lit: ways.filter((b) => b.getAttribute("aria-pressed") === "true").map((b) => b.dataset.ins).join(), grey: ways.filter((b) => b.disabled).map((b) => b.dataset.ins).join(), now: $("insNow").textContent,
    ins: $("instrumental").checked, all: $("allModes").checked, cot: document.querySelector('#modes input[name="cot"]:checked').value, arr: $("arrMode").getAttribute("aria-pressed") === "true",
    back: $("backMode").getAttribute("aria-pressed") === "true", voice: $("arrVoice").checked, open: !$("insWays").hidden, guard: $("insGuard").checked, off: $("insGuard").disabled, says: $("insGuardSay").textContent,
    toasts: [...document.querySelectorAll("#toasts .toast")].map((t) => t.textContent).join("~") }; })()`);
const press = async (sel) => { await ev(`(() => { document.querySelectorAll("#toasts .toast").forEach((t) => t.remove()); document.querySelector(${JSON.stringify(sel)}).click(); return true; })()`); await sleep(180); return see(); };
const way = (w) => press(`#insWays [data-ins="${w}"]`);
const cot = (v) => press(`#modes input[value="${v}"]`);

await size(1366, 768); await load(); await pic("card-1366-folded");
let s = await see();
const row = await ev(`(() => { const r = (q) => document.querySelector(q).getBoundingClientRect(), bar = r("#cvSetup .cv-sub.is-on");
  return { card: Math.round(r("#insCard").height), foot: Math.round(bar.bottom), back: Math.round(r("#backMode").bottom), arr: Math.round(r("#arrMode strong").bottom), chords: Math.round(r("#harmonyRow").bottom), under: r("#insCard").top > r("#modes").bottom }; })()`);
check("as it comes: one row under the planning modes, nothing lit, a song with a voice", !s.open && s.lit === "" && s.now === "three ways" && row.card <= 40 && row.under && !s.ins && !s.all, { s, row });
check("  at 1366×768 the chords, Over my backing and New arrangement stay in sight", row.chords < row.foot && row.back < row.foot && row.arr < row.foot, row);
s = await press("#insHead"); await pic("card-1366-open"); check("a click unfolds it", s.open, s);
await cot("melody");
s = await way("melody"); check("the melody to an instrument: Instrumental ticked, its button and the row say so", s.lit === "melody" && s.ins && !s.all && s.now === "Melody to an instrument" && s.cot === "melody", s);
s = await way("minus"); check("room for a voice: All modes ticked in Full plan, the other off, no toast of a box taken away", s.lit === "minus" && s.all && !s.ins && s.cot === "full" && !/turned off/.test(s.toasts), s);
s = await way("arr"); check("a new arrangement: its card open with the song's voice unticked, the mode back as it was", s.lit === "arr" && s.arr && !s.voice && !s.all && !s.ins && s.cot === "melody", s);
s = await way("arr"); check("the lit one again: the card closed, its voice ticked, a song with a voice", s.lit === "" && !s.arr && s.voice && s.cot === "melody", s);
s = await way("minus"); s = await way("minus"); check("All modes again: the mode that stood before comes back", s.lit === "" && !s.all && s.cot === "melody", s);
await way("minus"); s = await cot("off"); const idle = await ev(`document.querySelector('[data-ins="minus"] small').textContent`);
check("  a mode chosen by hand since: the lit button says that All modes wants Full plan", s.lit === "minus" && /^All modes plans in Full plan/.test(idle), { s, idle });
s = await way("minus"); check("  and that choice is not undone", s.lit === "" && s.cot === "off", s);
await cot("full"); await press("#backMode"); s = await way("arr"); check("Over my backing gives way to it", s.arr && !s.back, s);
s = await way("arr"); check("  and opens again after it", s.back && !s.arr, s); await press("#backMode");

s = await press("#instrumental"); check("Instrumental ticked by hand lights its button", s.lit === "melody", s);
s = await press("#allModes"); check("All modes ticked by hand lights its own, the other goes out", s.lit === "minus", s);
s = await press("#allModes"); await press("#arrMode"); s = await see(); check("New arrangement opened by hand sings the song's voice: not lit", s.lit === "" && s.arr && s.voice, s);
s = await press("#arrVoice"); check("  its voice unticked by hand: lit", s.lit === "arr", s);
s = await way("arr"); check("  and pressed it closes the card, the voice ticked", s.lit === "" && !s.arr && s.voice, s);
await way("arr"); s = await press("#arrMode"); check("its card closed by hand: the button goes out, the voice ticked for the next time", s.lit === "" && s.voice, s);

await way("minus"); await sleep(700); await load(); s = await see();
check("over an F5: the card stays unfolded, the way lit", s.open && s.lit === "minus" && s.all, s);
await cot("full"); s = await way("minus"); check("  pressed again it goes back", s.lit === "" && !s.all, s);

const codes = await ev(`(async () => { const real = window.ruachInsFacts, tip = (w) => { const b = document.querySelector('[data-ins="' + w + '"]'); return [b.disabled, b.querySelector("small").textContent, RuachWhy.of(b), RuachWhy.knows(b)]; };
  window.ruachInsFacts = () => ({ codes: true, transcriber: false, scored: false }); HeresyInstru.paint(); const a = ["melody", "minus", "arr"].map(tip);
  window.ruachInsFacts = () => ({ codes: false, transcriber: false, scored: true }); HeresyInstru.paint(); const b = ["melody", "minus", "arr"].map((w) => tip(w)[0]);
  window.ruachInsFacts = real; HeresyInstru.paint(); return { a, b }; })()`);
check("grey with its reason, in the button and in its tip: codes loaded; no score and no transcriber", codes.a.every((x) => x[0] && x[1] === x[2] && x[3]) && /^Loaded codes already/.test(codes.a[0][1]) && /^Loaded codes fix one/.test(codes.a[1][1]) && /needs SheetSage2/.test(codes.a[2][1]), codes);
check("  a take with a score is enough for a new arrangement", codes.b.join() === "false,false,false", codes.b);

s = await see(); check("the guard on a single card: off as shipped, why and what it costs", !s.guard && !s.off && /^Off as shipped, for the Studio has one card/.test(s.says) && /17 GB/.test(s.says), s);
s = await press("#insGuard"); const kept = await ev(`[document.getElementById("voiceGuard").checked, localStorage.getItem("yue2.voiceGuard"), HeresyVoice.on()].join()`);
check("  its switch is the one of Engine → Defaults", s.guard && /^On: it works between/.test(s.says) && kept === "true,on,true", { s, kept });
await ev(`document.getElementById("voiceGuard").click(); true`); await sleep(200); s = await see(); check("  turned off there, it is off here", !s.guard && /^Off/.test(s.says), s);
await ev(`localStorage.removeItem("yue2.voiceGuard"); true`);
const lab = async (w) => { await ev(`(async () => { __lab.way = ${JSON.stringify(w)}; await HeresyVoice.refresh(); return true; })()`); await sleep(150); return see(); };
s = await lab("card"); check("a card beside the Studio's own: on by itself, said", s.guard && /^On: a card beside/.test(s.says), s);
s = await lab("processor"); check("no card with room: off, the processor's price said", !s.guard && /^Off as shipped, for no card/.test(s.says), s);
s = await lab(""); check("its models not here: grey, where they come from", s.off && /Engine → Models and LoRAs/.test(s.says) && await ev(`!!RuachWhy.of(document.getElementById("insGuard"))`), s);
await lab("own");

// ---- what Send to VirtualDJ says
const vdj = async (d) => ev(`(async () => { document.querySelectorAll("#toasts .toast").forEach((t) => t.remove()); __lab.vdj = ${JSON.stringify(d)}; await HeresyVirtualDJ.send(["x"]); return [...document.querySelectorAll("#toasts .toast")].map((t) => t.textContent).join("~"); })()`);
const plain = await vdj({}), both = await vdj({ a_remaster: true, b_recording: true });
check("VirtualDJ: a plain sending as before; a Remaster and a recording said", !/Remaster|recording/.test(plain) && /Deck A has this take's own Remaster\. Deck B has the recording it was made from/.test(both), { plain, both });

// ---- every language: known words, nothing cut, the whole row and the open card inside their column
const KEYS = await ev(`(() => { const c = document.getElementById("insCard"); return [...new Set([...c.querySelectorAll("strong, small")].map((e) => e.dataset.own || e.textContent).concat([...c.querySelectorAll("[data-tip]")].map((e) => e.dataset.tip),
  ["three ways", "Deck A has this take's own Remaster", "Deck B has the recording it was made from", "Deck B has that take's own Remaster"]))].filter(Boolean); })()`);
const src = await (await fetch(BASE)).text(), more = [...src.matchAll(/^ +(?:(?:card|own|processor): \[)?"((?:On: |Off).{40,}?)"(?:, "(Off.+?)")?[\],]/gm)].flatMap((m) => [m[1], m[2]]).filter((x) => x && !/^Off the narrow/.test(x)).concat(["No take here has a score yet, and writing one from a recording needs SheetSage2: Engine → Models and LoRAs fetches it"]);
const lost = await ev(`RuachI18n.langs.filter((l) => l.code !== "en").flatMap((l) => ${JSON.stringify(KEYS.concat(more))}.filter((k) => RuachI18n.look(k, l.code) === null).map((k) => l.code + ": " + k.slice(0, 50)))`);
check(`all ${KEYS.length + more.length} lines of it in the twelve catalogs`, more.length === 7 && lost.length === 0, { n: more.length, lost });
for (const lang of ["en", "ru", "uk", "be", "de", "es", "fr", "it", "pt", "el", "he", "ja", "zh"]) for (const [w, h] of [[1366, 768], [1920, 1080]]) {
  await size(w, h); await ev(`localStorage.setItem("yue2.lang", "${lang}"); localStorage.setItem("yue2.scheme", "${w === 1920 && lang !== "ru" ? "light" : "dark"}"); localStorage.removeItem("yue2.insOpen"); true`); await load();
  const f = await ev(`(() => { const r = (q) => document.querySelector(q).getBoundingClientRect(); return { h: Math.round(r("#insCard").height), foot: Math.round(r("#cvSetup .cv-sub.is-on").bottom), chords: Math.round(r("#harmonyRow").bottom), back: Math.round(r("#backMode").bottom), arr: Math.round(r("#arrMode strong").bottom) }; })()`);
  await pic(`fold-${w}-${lang}`); await press("#insHead"); await way("minus"); await pic(`open-${w}-${lang}`);
  const o = await ev(`(() => { const c = document.getElementById("insCard"), q = c.getBoundingClientRect(); return { out: [...c.querySelectorAll("strong, small, button, label")].filter((e) => { const b = e.getBoundingClientRect(); return b.width && (b.left < q.left - 1 || b.right > q.right + 1 || e.scrollWidth > e.clientWidth + 1 && getComputedStyle(e).display !== "inline"); }).map((e) => e.textContent.slice(0, 40)),
    now: document.getElementById("insNow").textContent, head: Math.round(document.getElementById("insHead").getBoundingClientRect().height), lines: [...c.querySelectorAll(".ins-way small")].map((e) => Math.round(e.getBoundingClientRect().height / 15.5)).join("") }; })()`);
  await way("minus");
  check(`${lang} at ${w}: one row folded, the chords, Over my backing and New arrangement in sight; open, nothing cut or out of its card`, f.h <= 40 && f.chords < f.foot && f.back <= f.foot && f.arr <= f.foot && o.out.length === 0 && o.head <= 40 && (lang === "en" || !/Room for/.test(o.now)), { f, o });
  if (process.env.SHOTS) console.log("       ", lang, w, JSON.stringify(f), JSON.stringify(o));
}
// ---- the recording a score was written from: last, for it sings (the mock) and the page is another after it
await size(1366, 768); await ev(`localStorage.setItem("yue2.lang", "en"); true`); await load();
const abc = 'X:1\nT:\nM:4/4\nL:1/16\nQ:1/4=120\nV: Vocal clef=treble name="Vocal Melody" snm="Vocal"\nV: Ins clef=treble name="Ins Melody" snm="Inst."\nK:C\n% verse\nV: Vocal\n"C"c4d4e4f4|"G"g4f4e4d4|\nV: Ins\nA8E8|G8D8|\n';
const REC = "20261230-120000-01-import-tape";
const gone = await ev(`(() => { document.getElementById("abc").value = ${JSON.stringify(abc)}; ruachScoreRec.set("20261230-1-sung"); const sung = localStorage.getItem("yue2.scoreRec"); ruachScoreRec.set("${REC}"); return [sung, ruachScoreRec.get()]; })()`);
check("only a recording is remembered as the score's source, and one that is not in the Library is not named", gone[0] === null && gone[1] === "", gone);
const like = readdirSync(OUT).find((n) => { try { return readFileSync(OUT + "/" + n + "/request.json") && readFileSync(OUT + "/" + n + "/audio.wav"); } catch (e) { return false; } });
cpSync(OUT + "/" + like, OUT + "/" + REC, { recursive: true });
writeFileSync(OUT + "/" + REC + "/request.json", JSON.stringify({ title: "Tape", style: "imported: tape.wav", lyrics: "", cot: "off", imported: { file: "tape.wav" } }));
writeFileSync(OUT + "/" + REC + "/meta.json", JSON.stringify(Object.assign(JSON.parse(readFileSync(OUT + "/" + like + "/meta.json")), { title: "Tape", model: "import" })));
await ev(`(async () => { ["yue2.askScore", "yue2.askBusy", "yue2.askWs", "yue2.playNew"].forEach((k) => localStorage.setItem(k, "off")); await ruachRefreshLibrary(); return true; })()`);
const sing = async (w, title, count, keep) => {      // the form with the recording's score, sung by one way; what was sent, and what then stands in the form
  await fetch(BASE + "mock/clear", { method: "POST" });
  if (w && !(await see()).lit.includes(w)) await way(w); else if (!w && (await see()).lit) await way((await see()).lit);
  await ev(`(() => { const set = (id, v) => { document.getElementById(id).value = v; }; set("title", ${JSON.stringify(title)}); set("style", "folk, guitar"); set("lyrics", "[Verse]\\nold words\\n"); set("versions", "1");
    if (${!keep}) { set("abc", ${JSON.stringify(abc)}); ruachScoreRec.set("${REC}"); } document.getElementById("generateBtn").click(); return true; })()`);
  let got = []; for (let i = 0; i < 150 && got.length < count; i++) { await sleep(200); got = (await (await fetch(BASE + "mock/requests")).json()).filter((r) => r.path === "/synth").map((r) => JSON.parse(r.body)); if (i % 10 === 4) await ev(`(() => { const y = document.querySelector(".hd-back.is-on:not(.is-leaving) .hd-yes"); if (y) y.click(); return true; })()`); }
  return got; };
let g = await sing("melody", "Way one", 1); check("sung from a recording's score with its melody on an instrument: the recording is its parent, nobody sings", g.length === 1 && g[0].parent === REC && g[0].instrumental === true, g.map((x) => [x.title, x.parent, x.instrumental]));
g = await sing("melody", "Way one again", 1, true); check("  once more from the score the first time left in the form: the same", g.length === 1 && g[0].parent === REC, g.map((x) => [x.title, x.parent]));
g = await sing("minus", "Way two", 3); check("  as room for a voice: the sung song names the recording, its Melody and Minus the sung song", g.length === 3 && g[0].parent === REC && !g[0].instrumental && g.slice(1).every((x) => x.instrumental && x.parent && x.parent !== REC), g.map((x) => [x.title, x.parent, x.instrumental]));
await sleep(500); g = await sing("", "Way none", 1); check("  as a song with a voice: the recording too", g.length === 1 && g[0].parent === REC && !g[0].instrumental, g.map((x) => [x.title, x.parent]));
const foreign = await ev(`(() => { document.getElementById("abc").value = ${JSON.stringify(abc)}.replace("c4d4", "e4d4"); return ruachScoreRec.get(); })()`);
check("  another score in the form is not the recording's", foreign === "", foreign);
await ev(`(() => { document.getElementById("abc").value = ""; window.ruachCv("setup", "plan"); return true; })()`);

check("no script errors", errors.length === 0, errors.slice(0, 3));
await finish(failed ? 1 : 0);
