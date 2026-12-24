// HERESY 3490: the score by words on the page (the mock's): real answers of the bench come back as the model's, right, wrong, late, with a chatty wrapper;
// the form changes only on «Take this one», one step puts it back. node heresy/tools/check-score-words.mjs; SA=folder … shots keeps pictures
import { B, G, R, X, finish, guard, launchChrome, onReport, sleep, startMock } from "../../tools/cdp-common.mjs"; import fs from "node:fs";
guard(900); const SA = process.env.SA, shots = !!SA && process.argv.includes("shots"), F = JSON.parse(fs.readFileSync(new URL("./check-score-words.json", import.meta.url), "utf8")), song = F.song, A = (n) => F.answers[n];
let passed = 0, failed = 0; const check = (n, ok, d) => { ok ? passed++ : failed++; console.log(`  ${ok ? G + "PASS" : R + "FAIL"}${X}  ${n}${!ok && d ? "  (" + d + ")" : ""}`); };
onReport(() => console.log(`\n${B}check-score-words${X}  ${passed} passed, ${failed} failed`));
const BASE = (await startMock(process.cwd() + "/tmp/mock-outputs/sw")).base; const { send, ev, waitFor } = await launchChrome("profile-sw");
await send("Page.enable"); await send("Runtime.enable"); await send("Page.navigate", { url: BASE });
await waitFor(`document.readyState === "complete" && !!window.HeresyScoreWin && typeof window.ruachChat === "object" && document.querySelectorAll("#libList .take").length >= 1`, 240000); await sleep(3000);
if (shots) fs.mkdirSync(SA + "/shots", { recursive: true });
const size = async (w, h) => { await send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: 1, mobile: false }); await sleep(500); };
const shot = async (name) => { if (!shots) return; const r = await send("Page.captureScreenshot", { format: "png" }); fs.writeFileSync(SA + "/shots/" + name + ".png", Buffer.from((r.result || r).data, "base64")); };
const j = (x) => JSON.stringify(x), st = () => ev(`window.HeresyScoreWin.state()`), q = (s) => ev(s), click = (s) => ev(`(() => { const b = document.querySelector(${j(s)}); if (!b) return false; b.click(); return true; })()`);
await size(1440, 1000);
// the cloud's place is taken: OpenRouter ticked with a key by the lab's word, its answers ours; what was sent is kept
await q(`(() => { const real = window.fetch; window.__sent = []; window.__answers = []; window.__late = 0;
  const json = (b, s) => new Response(JSON.stringify(b), { status: s || 200, headers: { "Content-Type": "application/json" } });
  window.fetch = (u, o) => { const s = String(u && u.url || u);
    if (/\\/lab\\/llm\\/hosts/.test(s)) return Promise.resolve(json({ hosts: { own: { active: false }, vllm: { active: false }, lmstudio: { active: false }, ollama: { active: false }, openrouter: { active: true, model: "deepseek/deepseek-v4.1-flash" } }, exists: true, openrouter: { key_set: true, key_tail: "0000" }, own: {} }));
    if (/openrouter\\/chat\\/completions/.test(s)) { const b = JSON.parse(o.body); window.__sent.push(b); const a = window.__answers.length > 1 ? window.__answers.shift() : window.__answers[0];
      return new Promise((ok, bad) => { if (o.signal) o.signal.addEventListener("abort", () => bad(new DOMException("stop", "AbortError"))); setTimeout(() => ok(a.error ? json({ error: a.error }, 502) : json({ choices: [{ message: { content: a } }] })), window.__late); }); }
    return real(u, o); }; return 1; })()`);
await q(`window.HeresyLLM.set({ openrouter: { active: true } }).then(() => 1)`);
await q(`(() => { const p = (id, v) => { document.getElementById(id).value = v; document.getElementById(id).dispatchEvent(new Event("input", { bubbles: true })); }; p("abc", ${j(song.abc)}); p("style", ${j(song.style)}); p("lyrics", ${j(song.lyrics)}); return 1; })()`);
const form = () => ev(`({ abc: document.getElementById("abc").value, lyrics: document.getElementById("lyrics").value })`);
check("the door stands at the score's box, in the Writing Room and on a take's score", await q(`["scoreWords", "curWords", "takeWords"].every((i) => document.getElementById(i))`));
check("nothing to put back yet: no such button is seen", await q(`getComputedStyle(document.getElementById("scoreWordsUndo")).display === "none"`));
await click("#scoreWords"); await waitFor(`window.HeresyScoreWin.state() && window.HeresyScoreWin.state().host`, 20000); await sleep(900);
let s = await st(); check("it opens on the first verse, four bars", s.first === 5 && s.last === 8, j(s));
check("it says that the bars go to OpenRouter, and that the lyrics do not", /OpenRouter/.test(await q(`document.getElementById("swHost").textContent`)) && /lyrics/.test(await q(`document.getElementById("swHost").textContent`)));
await q(`(() => { const t = document.getElementById("swT"); t.value = "1:12"; t.dispatchEvent(new Event("change", { bubbles: true })); return 1; })()`); s = await st(); check("1:12 finds its bar by the tempo", s.first >= 20 && s.first <= 24, j(s));
// the mouse: from the middle of one bar to another on the engraved score
const drag = await q(`(() => { const h = document.getElementById("swWhole"), svg = h.querySelector("svg"), r = [...svg.querySelectorAll("rect.sw-sel")][0].getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2, w: r.width }; })()`);
for (const [t, x] of [["mousePressed", 0], ["mouseMoved", drag.w], ["mouseReleased", drag.w]]) await send("Input.dispatchMouseEvent", { type: t, x: drag.x + x, y: drag.y, button: "left", buttons: t === "mouseReleased" ? 0 : 1, clickCount: 1 });
const s2 = await st(); check("a drag over the bars chooses them", s2.last > s2.first && s2.first >= s.first - 4, j(s2));
await shot("en-1-where");
// a break after the first chorus, from its chip
await click('[data-sw-sec="2"]'); await click('[data-sw-chip="break"]'); s = await st(); check("the chip sets the task: 8 bars inserted after the chorus, the voice resting", s.act === "insert" && s.n === 8 && s.place === "after" && s.who === "ins", j(s));
const good = A("ballad__break__0__t0"), was = await form();
await q(`(() => { window.__answers = ["{\\"bars\\":[{\\"chords\\":[[\\"Dm\\",1]],\\"ins\\":\\"D8 E8\\"}]}", ${j(good)}, "Sure! Here are your bars:\\n\\u0060\\u0060\\u0060json\\n" + ${j(good)} + "\\n\\u0060\\u0060\\u0060\\nEnjoy."]; return 1; })()`);
await q(`(() => { document.querySelector('input[name="cot"][value="off"]').checked = true; return 1; })()`);
await click("#swGo"); await waitFor(`!window.HeresyScoreWin.state().busy`, 60000); await sleep(1200); s = await st();
check("two versions come, one after a refusal with its reason", s.cards.length === 2 && s.cards.every((c) => c.state === "ok") && s.cards.some((c) => c.tries === 1), j(s.cards.map((c) => [c.state, c.tries, c.why, c.error])));
check("OpenRouter is asked to think briefly", (await q(`window.__sent[0].reasoning.effort`)) === "low");
const sent = await q(`window.__sent.map((b) => b.messages.map((m) => m.content).join("\\n"))`);
check("the refusal went back in the parser's words; no line of the lyrics was sent", /refused: 1 bars came, 8 were asked for/.test(sent.join("\n")) && !song.lyrics.split("\n").filter((l) => l.trim().length > 12).some((l) => sent.join("\n").includes(l.trim())));
check("nothing is in the form yet", (await form()).abc === was.abc);
check("the new notes are in red ink", (await q(`document.querySelectorAll("#swCard0 .sw-ink").length`)) > 20);
await q(`document.getElementById("swOut").scrollIntoView()`); await sleep(500); await shot("en-2-versions");
await click('[data-sw-play="0"]'); await waitFor(`!!document.querySelector("#swCard0 rect.sw-now")`, 20000).catch(() => 0); check("a version is heard, its bar lit", (await st()).playing === "0" && (await q(`window.HeresyRoll.hearing()`)) && (await q(`!!document.querySelector("#swCard0 rect.sw-now")`))); await click('[data-sw-play="0"]'); check("and stops", !(await q(`window.HeresyRoll.hearing()`)));
await click('[data-sw-use="0"]'); await sleep(1500); let f = await form();
check("taken: the score has the 8 bars after the chorus, named interlude", f.abc !== was.abc && (f.abc.match(/% interlude/g) || []).length === 1 && (await q(`window.HeresyAbc.parse(document.getElementById("abc").value).voices.Vocal.bars.length`)) === 68);
check("  and the lyrics have [Interlude] between the chorus and the second verse", /\[Chorus\][\s\S]*?\[Interlude\]\s+\[Verse\]/.test(f.lyrics));
check("  Direct, which would sing past the score, gave way to Full plan, and it was said", (await q(`document.querySelector('input[name="cot"]:checked').value`)) === "full" && /Direct sings without a score/.test(await q(`[...document.querySelectorAll(".toast")].map((t) => t.textContent).join("|")`)));
check("  Generate's edit guard has nothing to ask", (await q(`window.ruachEditGuardAsk()`)) === null);
await shot("en-3-taken"); check("  the way back stands at the score too", await q(`getComputedStyle(document.getElementById("scoreWordsUndo")).display !== "none"`));
await click('[data-sw-do="undo"]'); await sleep(700); f = await form(); check("one step puts the old score and the old lyrics back", f.abc === was.abc && f.lyrics === was.lyrics && (await q(`document.querySelector('input[name="cot"]:checked').value`)) === "off");
// a model that only fails; a host that does not answer; a stop
await click("#scoreWords"); await waitFor(`window.HeresyScoreWin.state() && window.HeresyScoreWin.state().host`, 20000); await sleep(500); await click('[data-sw-chip="attack"]');
await q(`(() => { window.__answers = ["I am sorry, I cannot write music."]; window.__sent = []; const v = document.getElementById("swV"); v.value = "1"; return 1; })()`); await click("#swGo"); await waitFor(`!window.HeresyScoreWin.state().busy`, 60000); s = await st();
check("three wrong answers: refused, asked three times in all, the score as it was", s.cards[0].state === "bad" && (await q(`window.__sent.length`)) === 3 && (await form()).abc === was.abc); check("  the reason in words", /none could be used/.test(await q(`document.getElementById("swSay0").textContent`))); await q(`document.getElementById("swOut").scrollIntoView()`); await shot("en-4-refused");
await q(`(() => { window.__answers = [{ error: { message: "no credits left" } }]; return 1; })()`); await click("#swGo"); await waitFor(`!window.HeresyScoreWin.state().busy`, 60000); check("the host's own error is said, not asked again", /no credits left/.test(await q(`document.getElementById("swSay0").textContent`)), await q(`document.getElementById("swSay0").textContent`));
await q(`(() => { window.__late = 30000; window.__answers = ["{}"]; return 1; })()`); await click("#swGo"); await sleep(1500); await click("#swStop"); await waitFor(`!window.HeresyScoreWin.state().busy`, 8000); check("Stop ends a late answer", (await st()).cards[0].state === "stopped"); await q(`window.__late = 0`);
// chords, and a take's score
await q(`window.HeresyScoreWin.pick(14, 19)`); await click('[data-sw-chip="chords"]'); await q(`(() => { window.__answers = [${j(A("ballad__chords__0__t0"))}]; return 1; })()`); await click("#swGo"); await waitFor(`!window.HeresyScoreWin.state().busy`, 60000); s = await st();
check("new chords: only chord symbols are marked", s.cards[0].state === "ok" && (await q(`document.querySelectorAll("#swCard0 .abcjs-chord.sw-ink").length`)) > 0 && (await q(`document.querySelectorAll("#swCard0 .abcjs-note.sw-ink").length`)) === 0, j(s.cards[0])); await q(`document.getElementById("swOut").scrollIntoView()`); await sleep(400); await shot("en-5-chords");
await click("#swClose"); await sleep(400);
const T = await q(`(() => { const t = window.ruachTakes().map((t) => window.ruachFindTakeFull(t.name)).find((t) => t && t.has_score && !t.session); return t ? t.name : ""; })()`);
if (T) { await q(`window.ruachOpenTake(${j(T)})`); await sleep(2500); await q(`(() => { const real = window.HeresyScoreWin; return 1; })()`); await click("#takeWords"); await sleep(2500); s = await st(); const why = await q(`[...document.querySelectorAll(".toast")].map((t) => t.textContent).join(" | ")`); check("a take's score opens in the window, or says why not", !!s || /cannot be read|no score/.test(why), why); if (s) { check("  and says the take keeps its sound", !(await q(`document.getElementById("swFrom").hidden`))); await shot("en-6-take"); await click("#swClose"); } }
// a take's score changed: the take's whole song into the form, the old form back by one step; Regenerate from… goes on from the changed score
if (T) {
  const before = await q(`["abc", "style", "lyrics"].map((i) => document.getElementById(i).value).join("\\u0001")`);
  await click("#takeWords"); await waitFor(`window.HeresyScoreWin.state() && window.HeresyScoreWin.state().host`, 20000); await sleep(500);
  const mid = 1; await q(`window.HeresyScoreWin.pick(${mid}, ${mid})`); await click('[data-sw-chip="attack"]');
  await q(`window.ruachFindTakeFull(${j(T)}) && fetch("/library/request?name=" + encodeURIComponent(${j(T)})).then((r) => r.json()).then((r) => { window.__req = r; const G = window.HeresyAbc.grid(r.abc), U = G.bars[${mid}][1], q4 = G.unit / 4; const n = U / q4; window.__answers = [JSON.stringify({ bars: [{ ins: Array.from({ length: n }, (_, k) => (k % 2 ? "z" : "D") + q4).join(" ") }] })]; return n; })`);
  await click("#swGo"); await waitFor(`!window.HeresyScoreWin.state().busy`, 60000); s = await st(); check("a take's bar written anew", s.cards[0].state === "ok", j(s.cards[0]));
  await click('[data-sw-use="0"]'); await sleep(2500); const now = await q(`({ abc: document.getElementById("abc").value, style: document.getElementById("style").value })`); check("  the take's song is in the form with the changed score, its style too", now.abc === s.cards[0].abc && now.style === (await q(`window.ruachFindTakeFull(${j(T)}).style`)), now.style.slice(0, 60));
  await shot("en-7-take-done"); const has = await q(`!!document.querySelector('[data-sw-do="regen"]')`); check("  Regenerate from… is offered with its moment", has);
  if (has) { await q(`(() => { const real = window.fetch; window.__synth = []; window.fetch = (u, o) => { if (/^\\/synth/.test(String(u))) { window.__synth.push(JSON.parse(o.body)); return Promise.resolve(new Response('{"id":"x1"}', { status: 200 })); } return real(u, o); }; return 1; })()`);
    await click('[data-sw-do="regen"]'); await sleep(3500); await shot("en-8-regen"); await q(`(() => { const b = [...document.querySelectorAll(".hd-back:not(.sw-back) .hd-acts .btn.primary, .hd-back:not(.sw-back) .btn.primary")].pop(); if (b) b.click(); return !!b; })()`); await sleep(2500);
    const b = await q(`(window.__synth[0] ? { abc: window.__synth[0].abc, keep: String(window.__synth[0].semantic_keep || "").split(",").length, parent: window.__synth[0].parent } : null)`), said = await q(`[...document.querySelectorAll(".toast")].map((t) => t.textContent).join(" | ")`); check("  it sings on from the changed score, the codes before the moment kept", !!b && b.abc === s.cards[0].abc && b.keep > 1 && b.parent === T, j(b && { keep: b.keep, parent: b.parent }) + " " + said); }
  await q(`window.HeresyScoreWin.undo(), 1`); await sleep(1500); check("  one step puts the form back as it was", (await q(`["abc", "style", "lyrics"].map((i) => document.getElementById(i).value).join("\\u0001")`)) === before);
}
if (shots) for (const [lang, w, h] of [["ru", 1440, 1000], ["he", 1440, 1000], ["en", 420, 900], ["ru", 420, 900], ["he", 420, 900]]) {
  await size(w, h); await q(`window.RuachI18n.set ? window.RuachI18n.set(${j(lang)}) : window.RuachI18n.use(${j(lang)})`); await sleep(2500);
  await q(`(() => { document.querySelectorAll(".hd-back").forEach((b) => b.remove()); window.__answers = ["{\\"bars\\":[]}", ${j(good)}]; return 1; })()`);
  await q(`window.HeresyScoreWin.close(), window.HeresyScoreWin.open({ from: "form" }).then(() => 1)`); await sleep(1500); await click('[data-sw-sec="2"]'); await click('[data-sw-chip="break"]'); await sleep(500); await shot(`${lang}-${w}-1`);
  await click("#swGo"); await waitFor(`!window.HeresyScoreWin.state().busy`, 60000); await sleep(800); await q(`document.getElementById("swOut").scrollIntoView()`); await sleep(500); await shot(`${lang}-${w}-2`); await click('[data-sw-use="0"]'); await sleep(1200); await shot(`${lang}-${w}-3`); await click('[data-sw-do="undo"]'); await sleep(600);
}
await finish(failed);
