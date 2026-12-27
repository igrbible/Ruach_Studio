// HERESY 3530: «A voice is heard in this instrumental»: the switch's rest from the lab, what is asked and when, the mark in words with its two buttons,
// sung again through the library's own Regenerate, «It is fine» sent and undone when refused, the words in Russian. The lab is faked in the page.
import { B, G, R, X, finish, guard, launchChrome, onReport, sleep, startMock } from "../../tools/cdp-common.mjs";
guard(400); let passed = 0, failed = 0;
const check = (n, ok, d) => { ok ? passed++ : failed++; console.log(`  ${ok ? G + "PASS" : R + "FAIL"}${X}  ${n}${!ok && d ? "  (" + d + ")" : ""}`); };
onReport(() => console.log(`\n${B}check-voice-guard${X}  ${passed} passed, ${failed} failed`));
const BASE = (await startMock(process.cwd() + "/tmp/mock-outputs/voice")).base; const { send, ev, waitFor } = await launchChrome("profile-voice");
await send("Page.enable"); await send("Runtime.enable"); await send("Emulation.setDeviceMetricsOverride", { width: 1920, height: 1000, deviceScaleFactor: 1, mobile: false });
await send("Page.addScriptToEvaluateOnNewDocument", { source: `(() => {
  const L = window.__lab = { marks: {}, pending: [], way: "card", refuse: false, asked: [] }, real = window.fetch;
  const json = (b, st) => Promise.resolve(new Response(JSON.stringify(b), { status: st || 200, headers: { "Content-Type": "application/json" } }));
  window.fetch = (u, o) => { const s = String(u && u.url || u);
    if (/^\\/lab\\/catalog(\\?|$)/.test(s)) return json({ takes: L.rows || [], workspaces: [] });
    if (s.startsWith("/lab/voice/marks")) { L.looked = (L.looked || 0) + 1; return json({ marks: L.marks, pending: L.pending, way: L.way }); }
    if (s.startsWith("/lab/voice")) { L.asked.push(s); return json({ done: false, waiting: true }, 202); }
    if (s.startsWith("/lab/regen")) { L.regen = JSON.parse(o.body); return json({ regen: [{ name: L.regen.names[0], job: "1" }], workspace: "Sourced for Regeneration" }); }
    if (s.startsWith("/lab/collection") && o && o.method === "POST" && /voice-fine/.test(o.body)) { L.fine = JSON.parse(o.body); return L.refuse ? json({ error: "refused here" }, 400) : json({ ok: true }); }
    return real(u, o); }; })();` });
const open = async () => { await send("Page.navigate", { url: BASE }); await waitFor(`document.readyState === "complete" && document.querySelectorAll("#libList .take").length >= 1 && !!window.HeresyVoice`, 200000); await sleep(1000);
  await ev(`(async () => { window.__lab.rows = window.ruachTakes().map((t) => ({ name: t.name, title: "Title of " + t.name, created: "", seconds: 30, rating: 0, derived: [], eqb: [], workspaces: [], kind: "generated", cot: "off", instrumental: true })); await window.HeresyCollection.reload(); return true; })()`); await sleep(500); };
await open();
const sw = () => ev(`(() => { const c = document.getElementById("voiceGuard"); return { on: c.checked, off: c.disabled, says: window.HeresyVoice.on(), tip: c.closest("label").dataset.tip, kept: localStorage.getItem("yue2.voiceGuard") }; })()`);
const way = async (w) => { await ev(`(async () => { window.__lab.way = ${JSON.stringify(w)}; await window.HeresyVoice.refresh(); return true; })()`); await sleep(150); return sw(); };
let s = await way("card"); check("a card with room: the switch is on by itself, nothing kept", s.on && s.says && s.kept === null, JSON.stringify(s));
s = await way("processor"); check("no card with room: off by itself", !s.on && !s.says && !s.off, JSON.stringify(s));
s = await way("own"); check("one card, the Studio's own: off by itself, so such a computer works as it did", !s.on && !s.says && !s.off, JSON.stringify(s));
await ev(`document.getElementById("voiceGuard").click()`); s = await sw(); check("  turned on there, it is on and kept", s.on && s.says && s.kept === "on", JSON.stringify(s));
s = await way("card"); await ev(`document.getElementById("voiceGuard").click()`); await sleep(200); s = await sw();
check("turned off on a machine with a card: kept, and the lab lets the waiting ones go", !s.on && !s.says && s.kept === "off" && (await ev(`window.__lab.asked.some((u) => u === "/lab/voice/off")`)), JSON.stringify(s));
await ev(`document.getElementById("voiceGuard").click()`); s = await way(""); check("the stems' models not here: off, greyed, its tip says where they come from", !s.on && s.off && /Engine → Models and LoRAs/.test(s.tip), JSON.stringify(s));
await way("card"); await ev(`localStorage.removeItem("yue2.voiceGuard")`);
const land = (req) => ev(`(async () => { window.__lab.asked = []; window.HeresyVoice.landed({ kind: "song", request: ${JSON.stringify(req)} }, ["a", "b"]); await new Promise((r) => setTimeout(r, 200)); return window.__lab.asked; })()`);
check("an instrumental's two takes are asked for", (await land({ instrumental: true, lyrics: "[Verse]\nold words", style: "folk" })).join() === "/lab/voice?run=1&name=a,/lab/voice?run=1&name=b");
check("a sung song is not", (await land({ lyrics: "[Verse]\nSnow is falling", style: "folk" })).length === 0 && (await land({ instrumental: false, lyrics: "", style: "Instrumental, folk" })).length === 0);
check("tags alone, or a style that begins with Instrumental, is one", (await land({ lyrics: "[Intro]\n\n[Outro]", style: "techno" })).length === 2 && (await land({ lyrics: "la la", style: "Instrumental, techno" })).length === 2);
const T = await ev(`window.ruachTakes().map((t) => t.name).filter((n) => !/^session/.test(n)).find((n) => document.querySelector('#libList .take[data-name="' + CSS.escape(n) + '"]'))`);
await ev(`(async () => { const L = window.__lab; L.pending = [${JSON.stringify(T)}]; await window.HeresyVoice.refresh(); L.pending = []; L.marks = { [${JSON.stringify(T)}]: { db: -9.4, at: 71.3 } }; document.querySelectorAll(".toast").forEach((x) => x.remove()); await window.HeresyVoice.refresh(); return true; })()`); await sleep(500);
const mark = () => ev(`(() => { const c = document.querySelector('#libList .take[data-name="' + CSS.escape(${JSON.stringify(T)}) + '"]'), v = c && c.querySelector(".voice-ask"); if (!v) return null; const w = v.querySelector(".coll-badge"), r = c.getBoundingClientRect(), q = v.getBoundingClientRect(); return { words: w.textContent, tip: w.dataset.tip, btns: [...v.querySelectorAll("button")].map((b) => b.textContent), inside: q.left >= r.left - 1 && q.right <= r.right + 1, cut: [...v.querySelectorAll("*")].some((x) => x.scrollWidth > x.clientWidth + 1 && getComputedStyle(x).display !== "inline") }; })()`);
let m = await mark();
check("heard: the card says so in words, with two buttons", m && m.words === "A voice is heard in this instrumental" && m.btns.join("|") === "Sing again with another seed|It is fine", JSON.stringify(m));
check("  its tip says where, how loud and how often it is wrong", m && /at 1:11/.test(m.tip) && /−9\.4 dB/.test(m.tip) && /120 clean instrumentals it named 10/.test(m.tip), m && m.tip);
check("  nothing of it cut or past the card", m && m.inside && !m.cut, JSON.stringify(m));
check("  a toast says it once, with the way", (await ev(`[...document.querySelectorAll(".toast")].map((t) => t.textContent).join("~")`)).match(/A voice is heard in the instrumental “/g)?.length === 1);
await ev(`document.querySelectorAll(".toast").forEach((x) => x.remove()); document.querySelector(".voice-ask").scrollIntoView({ block: "center" })`); await sleep(300);
if (process.env.SHOT) { const p = await send("Page.captureScreenshot", { format: "png" }); (await import("node:fs")).writeFileSync(process.env.SHOT, Buffer.from(p.result.data, "base64")); }
await ev(`document.querySelector('.topbar .tabs button[data-tab="collection"], .topbar [data-tab="collection"]').click()`); await sleep(1500);
const lib = await ev(`(() => { const v = document.querySelector(".coll-card .voice-ask"); if (!v) return null; const c = v.closest(".coll-card").getBoundingClientRect(), q = v.getBoundingClientRect(); return { btns: v.querySelectorAll("button").length, inside: q.width > 0 && q.left >= c.left - 1 && q.right <= c.right + 1 && q.bottom <= c.bottom + 1 }; })()`);
check("the Library's card says it too, inside the card", lib && lib.btns === 2 && lib.inside, JSON.stringify(lib));
if (process.env.SHOT) { const p = await send("Page.captureScreenshot", { format: "png" }); (await import("node:fs")).writeFileSync(process.env.SHOT.replace(".png", "-lib.png"), Buffer.from(p.result.data, "base64")); }
await ev(`document.querySelector('.topbar .tabs button').click()`); await sleep(600);
await ev(`window.__played = 0; document.addEventListener("click", () => { window.__played++; }); document.querySelector("[data-voice-again]").click()`); await sleep(400);
check("Sing again: the library's own Regenerate with this take, the card's click not reached", (await ev(`JSON.stringify(window.__lab.regen)`)) === JSON.stringify({ names: [T] }) && (await ev(`window.__played`)) === 0, await ev(`JSON.stringify([window.__lab.regen, window.__played])`));
await ev(`window.__lab.refuse = true; document.querySelector("[data-voice-fine]").click()`); await sleep(500);
check("It is fine, refused by the lab: the mark comes back and the reason is said", !!(await mark()) && /refused here/.test(await ev(`[...document.querySelectorAll(".toast")].map((t) => t.textContent).join("~")`)));
await ev(`window.__lab.refuse = false; document.querySelector("[data-voice-fine]").click()`); await sleep(500);
check("It is fine: sent, the mark gone", !(await mark()) && (await ev(`JSON.stringify(window.__lab.fine)`)) === JSON.stringify({ op: "voice-fine", names: [T] }));
for (const [l, w, b] of [["ru", "В инструментале слышен голос", "Так хорошо"], ["de", "In diesem Instrumental ist eine Stimme zu hören", "Es ist gut so"], ["he", "נשמע קול באינסטרומנטלי הזה", "זה בסדר כך"]]) {
  await ev(`localStorage.setItem("yue2.lang", "${l}")`); await open(); await ev(`(async () => { window.__lab.marks = { [${JSON.stringify(T)}]: { db: -9.4, at: 71.3 } }; await window.HeresyVoice.refresh(); return true; })()`); await sleep(600); m = await mark();
  check(`in ${l}: the words, the buttons, nothing cut`, m && m.words === w && m.btns[1] === b && m.inside && !m.cut && !/The guard split/.test(m.tip), JSON.stringify(m));
}
await finish(failed ? 1 : 0);
