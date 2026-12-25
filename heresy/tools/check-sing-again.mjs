// HERESY 3487: a new song whose words are lost is sung once more: the switch off by default, what is sent, never a third time
import { B, G, R, X, finish, guard, launchChrome, onReport, sleep, startMock } from "../../tools/cdp-common.mjs";
guard(400); let passed = 0, failed = 0;
const check = (n, ok, d) => { ok ? passed++ : failed++; console.log(`  ${ok ? G + "PASS" : R + "FAIL"}${X}  ${n}${!ok && d ? "  (" + d + ")" : ""}`); };
onReport(() => console.log(`\n${B}check-sing-again${X}  ${passed} passed, ${failed} failed`));
const BASE = (await startMock(process.cwd() + "/tmp/mock-outputs/sing")).base; const { send, ev, waitFor } = await launchChrome("profile-sing");
await send("Page.enable"); await send("Runtime.enable"); await send("Page.navigate", { url: BASE });
await waitFor(`document.readyState === "complete" && document.querySelectorAll("#libList .take").length >= 1 && typeof window.ruachHearWords === "function"`, 200000); await sleep(1500);
const run = (o) => ev(`(async () => {
  const o = ${JSON.stringify(o)}, wait = (ms) => new Promise((r) => setTimeout(r, ms)), asked = [], sent = [], real = window.fetch;
  const T = window.ruachTakes().map((t) => t.name).find((n) => { const t = window.ruachFindTakeFull(n); return t && !t.session && String(t.lyrics || "").trim() && t.has_score; }); if (!T) return { none: true };
  const json = (b, st) => Promise.resolve(new Response(JSON.stringify(b), { status: st || 200, headers: { "Content-Type": "application/json" } }));
  window.fetch = (u, opt) => { u = String(u && u.url || u);
    if (u.startsWith("/lab/sung?")) { asked.push(u); return /auto=1/.test(u) && o.skip ? json({ timed: false, skipped: "no room" }) : json(o.word); }
    if (/^\\/synth/.test(u)) { sent.push(JSON.parse(opt.body)); return json({ id: "again-" + Date.now() }); } return real(u, opt); };
  if (o.on) localStorage.setItem("yue2.singAgain", "on"); else localStorage.removeItem("yue2.singAgain");
  const kept = await window.ruachTakeRequest(T); if (o.part) kept.semantic_keep = "1,2,3"; else delete kept.semantic_keep;
  const req = await real("/library/request?name=" + encodeURIComponent(T)).then((r) => r.json()); document.querySelectorAll(".toast").forEach((x) => x.remove());
  window.ruachHearWords({ kind: "song", again: o.again ? T : "" }, [T]); await wait(4000); window.fetch = real; localStorage.removeItem("yue2.singAgain");
  return { asked, sent, T, req: { abc: req.abc, lm: String(req.lm_seed), seed: String(req.seed), style: req.style, lyrics: req.lyrics }, toast: [...document.querySelectorAll(".toast")].map((t) => t.textContent) }; })()`, 60000);
const lost = { timed: true, lines: 20, heard: .6, lost: 8, lost_lines: ["The river runs"], again: true, done: false }, fine = { timed: true, lines: 20, heard: .95, lost: 1, lost_lines: ["x"], again: false, done: true };
check("the switch stands in Defaults, off", await ev(`(() => { const c = document.querySelector('[data-def-check="yue2.singAgain"]'); return !!c && !c.checked; })()`));
const a = await run({ on: true, word: lost }), s = (a.sent || [])[0] || {};
check("words lost: one song sent, the same score, style and lyrics, both seeds new, no music codes, its parent the first take", a.sent && a.sent.length === 1 && s.abc === a.req.abc && s.style === a.req.style && s.lyrics === a.req.lyrics && String(s.lm_seed) !== a.req.lm && String(s.seed) !== a.req.seed && !s.semantic_tokens && s.parent === a.T, JSON.stringify(a).slice(0, 700));
check("  said, with the first line lost", (a.toast || []).some((t) => /8 of 20/.test(t) && /The river runs/.test(t)), JSON.stringify(a.toast));
const b = await run({ on: true, word: fine }); check("words heard: nothing is sent, nothing said", b.sent.length === 0 && b.toast.length === 0, JSON.stringify(b.toast));
const c = await run({ on: false, word: lost }); check("switched off: nothing is sent", c.sent.length === 0);
const d = await run({ on: true, word: Object.assign({}, lost, { done: null, again: false }) }); check("too little heard to say: nothing is sent", d.sent.length === 0);
const e = await run({ on: true, again: true, word: lost }); check("the second singing is never sung a third time; the two are compared", e.sent.length === 0 && e.toast.some((t) => /Sung again: 12 of 20/.test(t)), JSON.stringify(e.toast));
const f = await run({ on: true, skip: true, word: lost }); check("no card with room beside the engine: heard as its button does", f.asked.length === 2 && !/auto=1/.test(f.asked[1]) && f.sent.length === 1, JSON.stringify(f.asked));
const g = await run({ on: true, part: true, word: lost }); check("HERESY 3497: a take that goes on from another's music (Extend, Regenerate from…) is not sung whole anew", g.asked.length === 1 && g.sent.length === 0 && g.toast.length === 0, JSON.stringify(g.toast));
await finish(failed);
