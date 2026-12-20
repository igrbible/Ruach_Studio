// HERESY 3476: the auto-EQ in the page, against the mock engine and a real lab of the tree's own (its library the mock's, its config a temporary one; a
// small door in front sends /lab/autoeq, /lab/derived, /lab/presets, /lab/catalog, /lab/collection and the lifted stream to it, the rest to the mock).
// Muted, its own profile. SHOTS=DIR writes the pictures.   node heresy/tools/check-autoeq.mjs
import { spawn } from "node:child_process";
import http from "node:http";
import { mkdirSync, writeFileSync, rmSync, readFileSync, existsSync } from "node:fs";
import { createHash } from "node:crypto";
import { B, G, R, X, finish, guard, launchChrome, onCleanup, onReport, sleep, startMock } from "../../tools/cdp-common.mjs";
guard(390);
let passed = 0, failed = 0;
const check = (name, ok, detail) => { ok ? passed++ : failed++; console.log(`  ${ok ? G + "PASS" : R + "FAIL"}${X}  ${name}${!ok && detail ? "  (" + String(detail).slice(0, 700) + ")" : ""}`); };
onReport(() => console.log(`\n${B}check-autoeq${X}  ${failed ? R : G}${passed} passed, ${failed} failed${X}`));
const ROOT = process.cwd(), OUT = ROOT + "/tmp/mock-outputs/check-autoeq", USER = ROOT + "/tmp/autoeq-user", SHOTS = process.env.SHOTS || "";
rmSync(USER, { recursive: true, force: true }); if (SHOTS) mkdirSync(SHOTS, { recursive: true });
const mock = (await startMock(OUT)).base;
const lab = spawn(ROOT + "/.venv/bin/python", [ROOT + "/heresy/tools/autoeq_lab.py", OUT, USER, mock], { env: { ...process.env, CUDA_VISIBLE_DEVICES: "", OMP_NUM_THREADS: "4" } });
onCleanup(() => { try { lab.kill("SIGKILL"); } catch { } });
let labSaid = ""; lab.stderr.on("data", (d) => { labSaid = (labSaid + d).slice(-4000); });
const labPort = await new Promise((ok, no) => { lab.stdout.on("data", (d) => { const m = String(d).match(/PORT (\d+)/); if (m) ok(m[1]); }); setTimeout(() => no(new Error("the lab did not start: " + labSaid)), 60000); });
const log = [];
const door = http.createServer((q, s) => {
  const toLab = /^\/lab\/(autoeq|derived|presets|catalog|collection)(\/|\?|$)/.test(q.url) || /^\/lab\/listen\?lift=/.test(q.url), file = q.url.startsWith("/library/file?");
  const u = file ? `http://127.0.0.1:${labPort}/file?` + q.url.split("?")[1] : toLab ? `http://127.0.0.1:${labPort}` + q.url.slice(4) : mock.replace(/\/$/, "") + q.url;
  const body = []; q.on("data", (d) => body.push(d)); q.on("end", () => {
    const b = Buffer.concat(body);
    log.push({ m: q.method, u: q.url, b: b.length < 20000 ? b.toString() : "" });
    const p = http.request(u, { method: q.method, headers: { ...q.headers, host: new URL(u).host } }, (r) => { s.writeHead(r.statusCode, r.headers); r.pipe(s); });
    p.on("error", () => { s.writeHead(502); s.end("{}"); }); s.on("close", () => p.destroy()); p.end(b);
  });
});
await new Promise((ok) => door.listen(0, "127.0.0.1", ok));
onCleanup(() => door.close());
const BASE = `http://127.0.0.1:${door.address().port}/`;
const labPost = (p, o) => fetch(`http://127.0.0.1:${labPort}${p}`, { method: "POST", body: JSON.stringify(o) }).then((r) => r.json());
const labGet = (p) => fetch(`http://127.0.0.1:${labPort}${p}`).then((r) => r.json());
const { send, ev, waitFor } = await launchChrome("profile-autoeq", ["--autoplay-policy=no-user-gesture-required"]);
await send("Page.enable"); await send("Runtime.enable");
await send("Emulation.setDeviceMetricsOverride", { width: 1920, height: 1080, deviceScaleFactor: 1, mobile: false });
const shot = async (n) => { if (!SHOTS) return; await sleep(350); const r = await send("Page.captureScreenshot", { format: "png" }); writeFileSync(`${SHOTS}/${n}.png`, Buffer.from(r.result ? r.result.data : r.data, "base64")); };
const go = async () => { await send("Page.navigate", { url: BASE }); await waitFor(`document.readyState === "complete" && document.querySelectorAll("#libList .take").length >= 1 && window.HeresyAutoEq && HeresyCollection.loaded()`, 30000); await sleep(400); };
const takes0 = (await labGet("/catalog")).takes.map((x) => x.name).filter((n) => existsSync(`${OUT}/${n}/audio.wav`));
await labPost("/collection", { op: "ws-add", workspace: "Mine", names: takes0.slice(0, 2) });
await send("Page.addScriptToEvaluateOnNewDocument", { source: `try { ["playNew","askScore","askBusy","clickPlay","playOn"].forEach((k) => localStorage.setItem("yue2." + k, "off")); localStorage.setItem("yue2.workspace", "Mine"); localStorage.setItem("yue2.theme", "igr-night"); if (!localStorage.getItem("yue2.lang")) localStorage.setItem("yue2.lang", "en"); localStorage.setItem("yue2.guideSeen", "1"); window.__ac = 0; for (const k of ["AudioContext", "webkitAudioContext"]) { const A = window[k]; if (A) window[k] = class extends A { constructor(...a) { super(...a); window.__ac++; } }; } } catch (e) {}` });
await go();
const takeA = takes0[0], takeB = takes0[1];
const sha = (n) => createHash("sha256").update(readFileSync(`${OUT}/${n}/audio.wav`)).digest("hex");
const a0 = sha(takeA), a1 = sha(takeB);
// ---- the Composer's switch
const sw = () => ev(`(() => { const b = document.getElementById("autoEq"), c = document.getElementById("autoEqPreset"); const r = b.getBoundingClientRect(), s = document.getElementById("style").getBoundingClientRect(); return JSON.stringify({ on: b.getAttribute("aria-pressed"), hid: c.hidden, how: c.querySelector(".aeq-how").textContent, what: c.querySelector(".aeq-what").textContent, under: Math.round(r.top - s.bottom), seen: r.width > 40, wide: document.documentElement.scrollWidth <= innerWidth }); })()`).then(JSON.parse);
let w = await sw();
check("the switch stands under the style, off by default, the preset's button hidden", w.on === "false" && w.hid && w.seen && w.under >= 0 && w.under < 120 && w.wide, JSON.stringify(w));
await shot("1-composer-off");
const setStyle = (s) => ev(`(() => { const f = document.getElementById("style"); f.value = ${JSON.stringify(s)}; f.dispatchEvent(new Event("input", { bubbles: true })); return true; })()`);
await setStyle("Russian, rock ballad, male voice, 78 BPM");
await ev(`document.getElementById("autoEq").click(), true`);
await waitFor(`document.querySelector("#autoEqPreset .aeq-what").textContent === "Rock"`, 8000);
w = await sw();
check("switched on: the preset by the style's words, said beside it (rock ballad → Rock)", w.on === "true" && !w.hid && w.how === "By style" && w.what === "Rock", JSON.stringify(w));
await setStyle("Ukrainian, folk, bandura");
check("  another style, another preset (folk → Acoustic)", await waitFor(`document.querySelector("#autoEqPreset .aeq-what").textContent === "Acoustic"`, 8000));
await setStyle("Russian, rock ballad, male voice, 78 BPM");
await waitFor(`document.querySelector("#autoEqPreset .aeq-what").textContent === "Rock"`, 8000);
await shot("2-composer-on");
await ev(`document.getElementById("autoEqPreset").click(), true`);
await waitFor(`document.querySelector(".aeq-box .eq-item[data-id='warm']")`, 5000); await sleep(300);
let p = JSON.parse(await ev(`(() => { const b = document.querySelector(".aeq-box"), r = b.getBoundingClientRect(), f = [...b.querySelectorAll(".eq-f")]; return JSON.stringify({ n: f.length, ro: f.every((x) => x.disabled), dim: getComputedStyle(b.querySelector(".aeq-ghost")).opacity, sel: b.querySelector('.eq-item[aria-selected="true"]').textContent, st: b.querySelector(".eq-state").textContent, name: b.querySelector(".eq-name").textContent, vals: f.slice(4, 7).map((x) => +x.value).join(), inside: r.top >= 0 && r.left >= 0 && r.right <= innerWidth && r.bottom <= document.getElementById("playbar").getBoundingClientRect().top + 1, flat: !!b.querySelector('[data-id="flat"]') }); })()`));
check("the picker: the curve and 30 faders to look at, dimmed and not to be moved; «By the style» chosen, the word that chose it said", p.n === 30 && p.ro && +p.dim < 0.6 && p.sel === "By the style" && /rock ballad/.test(p.st) && p.name === "Rock" && p.vals === "2,2.5,2" && p.inside && !p.flat, JSON.stringify(p));
await shot("3-picker");
await ev(`document.querySelector(".aeq-box .eq-item[data-id='warm']").click(), true`); await sleep(100);
await ev(`document.querySelector('.aeq-box [data-aeq="ok"]').click(), true`);
w = await sw();
check("  a preset of one's own choosing: kept, said without «By style»; the window closed", w.what === "Warmer" && w.how === "" && await ev(`!document.querySelector(".aeq-box") && localStorage.getItem("yue2.autoEqPreset") === "warm"`), JSON.stringify(w));
// ---- a song with it
const before = log.length;
await ev(`(() => { const l = document.getElementById("lyrics"); l.value = "[Verse]\\nla la la la\\n[Chorus]\\nla la"; l.dispatchEvent(new Event("input", { bubbles: true })); document.getElementById("generateBtn").click(); return true; })()`);
await waitFor(`!!document.querySelector(".hd-back.is-on .hd-ok, .hd-back.is-on [data-hd='ok']") || true`, 1000);
for (let i = 0; i < 12 && !log.slice(before).some((x) => x.u === "/synth"); i++) { await ev(`(() => { const b = document.querySelector(".hd-back.is-on .btn.primary, .hd-back.is-on .hd-ok"); if (b) b.click(); return !!b; })()`); await sleep(500); }
const syn = log.slice(before).find((x) => x.u.startsWith("/synth"));
for (let i = 0; i < 30 && !log.slice(before).some((x) => x.u.startsWith("/lab/autoeq/watch")); i++) await sleep(200);
const wish = log.slice(before).find((x) => x.u.startsWith("/lab/autoeq/watch"));
check("Generate: the request to the engine says nothing of it; the wish goes to the lab with the job", syn && !/eq/i.test(Object.keys(JSON.parse(syn.b)).join(" ").replace(/request|seq/g, "")) && wish && JSON.parse(wish.b).preset === "warm", syn && syn.b.slice(0, 300) + " | " + (wish && wish.b));
const made = await waitFor(`!!document.querySelector("#libList [data-eqb-of]")`, 60000);
const cat = (await labGet("/catalog")).takes, fresh = cat.find((x) => x.eqb.length);
check("  the song landed: one card, its EQ button with one version under it, in the Takes column", made && cat.length === takes0.length + 1 && fresh && fresh.eqb[0].name === "Warmer", JSON.stringify({ made, n: cat.length, was: takes0.length, labSaid }));
await sleep(600); await shot("4-card-in-takes");
await ev(`document.getElementById("autoEq").click(), true`);
check("  switched off again", (await sw()).on === "false");
// ---- the preview on a take that was there
await ev(`HeresyAutoEq.open([${JSON.stringify(takeA)}]), true`);
await waitFor(`HeresyAutoEq.state().plan`, 15000);
await ev(`document.querySelector(".aeq-box .eq-item[data-id='electronic']").click(), true`);
await waitFor(`HeresyAutoEq.state().plan && HeresyAutoEq.state().plan.preset === "electronic"`, 15000);
await ev(`document.querySelector('.aeq-box [data-aeq="play"]').click(), true`);
const heard = await waitFor(`(() => { const l = window.ruachLift(), s = HeresyAutoEq.state().plan; return ruachEqb.playing().on && l.eq && l.eq === l.eqWanted && l.eq.startsWith(String(Math.round(s.gain_db * 100) / 100)); })()`, 20000);
check("the preview: ▶ plays the take in the footer's player with the preset and the version's own gain made into its copy; no Web Audio graph", heard && (await ev(`window.__ac`)) === 0, await ev(`JSON.stringify([ruachLift(), HeresyAutoEq.state().plan, window.__ac])`));
await sleep(300); await shot("5-preview");
p = JSON.parse(await ev(`(() => { const b = document.querySelector(".aeq-box"), r = b.getBoundingClientRect(); return JSON.stringify({ gain: b.querySelector(".aeq-gain").textContent, ok: b.querySelector('[data-aeq="ok"]').textContent, dis: b.querySelector('[data-aeq="ok"]').disabled, inside: r.top >= 0 && r.bottom <= document.getElementById("playbar").getBoundingClientRect().top + 1, title: b.querySelector(".aeq-title").textContent }); })()`));
check("  its gain said, the player left in reach below, «Apply as B»", /^Gain (−|0)/.test(p.gain) && p.ok === "Apply as B" && !p.dis && p.inside && p.title, JSON.stringify(p));
await ev(`document.querySelector('.aeq-box [data-aeq="A"]').click(), true`);
check("  A: the take's own file back, without the curve", await waitFor(`ruachLift().eqWanted === "" && ruachLift().eq === ""`, 10000), await ev(`JSON.stringify(ruachLift())`));
check("  nothing written by listening", !existsSync(`${OUT}/${takeA}/derived`) || !(await labGet(`/autoeq?name=${takeA}`)).versions.length);
await ev(`document.querySelector('.aeq-box [data-aeq="ok"]').click(), true`);
let d; for (let i = 0; i < 60; i++) { d = await labGet(`/autoeq?name=${takeA}`); if (d.versions.length) break; await sleep(250); }
check("  applied: the version made, A the same by its hash, the window closed, the player's own equalizer as it was", d.versions[0] && d.versions[0].preset.id === "electronic" && sha(takeA) === a0 && await ev(`!document.querySelector(".aeq-box") && HeresyEq.params() === null`));
// ---- the menu of the card
await ev(`HeresyCollection.reload(), true`); await ev(`document.querySelector('.topbar [data-tab="collection"]').click(), true`);
await waitFor(`!!document.querySelector('.coll-card[data-name="${takeA}"] [data-eqb-of]')`, 10000);
await ev(`document.querySelector('.coll-card[data-name="${takeA}"] [data-eqb-of]').click(), true`);
await waitFor(`!!document.querySelector(".hm-menu")`, 5000);
const menu = await ev(`[...document.querySelectorAll(".hm-menu .hm-item")].map((b) => b.textContent.trim()).join("|")`);
check("the card's EQ button opens A, B and the preview; no card more", /A · as it was decoded/.test(menu) && /B · Electronic/.test(menu) && /EQ Transformation Preview/.test(menu) && (await labGet("/catalog")).takes.length === takes0.length + 1, menu);
await ev(`(() => { const b = [...document.querySelectorAll(".hm-menu .hm-item")].find((x) => /B · Electronic/.test(x.textContent)); b.dispatchEvent(new MouseEvent("mouseenter", { bubbles: true })); b.dispatchEvent(new MouseEvent("mouseover", { bubbles: true })); b.click(); return true; })()`);
await waitFor(`document.querySelectorAll(".hm-menu").length > 1`, 4000);
await shot("6-card-menu");
await ev(`document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true })), document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true })), true`);
await ev(`fetch("/lab/autoeq?name=${takeA}").then((r) => r.json()).then((d) => { ruachEqb.play("${takeA}", d.versions[0]); return true; })`);
const playsB = await waitFor(`ruachEqb.playing().eqb === "eqb-electronic" && ruachEqb.playing().on && /B Electronic$/.test(document.getElementById("playbarTitle").textContent)`, 10000);
check("B plays in the footer's player, its name after the title; its own file", playsB && log.some((x) => x.u.startsWith("/library/file?") && x.u.includes("eqb-electronic")), await ev(`JSON.stringify([ruachEqb.playing(), document.getElementById("playbarTitle").textContent])`));
// ---- the preview opened while a B plays: A takes its place, the curve never over a B; another song in the player keeps its own sound
await ev(`HeresyAutoEq.open(["${takeA}"]), true`); await waitFor(`HeresyAutoEq.state().plan`, 15000); await sleep(300);
const over = await ev(`JSON.stringify([ruachEqb.playing().eqb, !!HeresyEq.params()])`);
await ev(`HeresyAutoEq.close(), ruachEqb.play("${takeB}", null), HeresyAutoEq.open(["${takeA}"]), true`); await waitFor(`HeresyAutoEq.state().plan`, 15000); await sleep(200);
const other = await ev(`JSON.stringify([ruachEqb.playing().name === "${takeB}", HeresyEq.params()])`);
await ev(`HeresyAutoEq.close(), true`);
check("the preview never puts its curve over a B, nor over another song playing", over === '["",true]' && other === "[true,null]", over + other);
// ---- several: the root refused, a workspace taken
await ev(`HeresyCollection.repaint(), true`);
const root = await ev(`(() => { const p = HeresyCollection.place; HeresyCollection.place = () => ""; HeresyAutoEq.open(["${takeA}", "${takeB}"]); const no = !document.querySelector(".aeq-box"); HeresyCollection.place = () => "Mine"; HeresyAutoEq.open(["${takeA}", "${takeB}"]); HeresyCollection.place = p; return no && !!document.querySelector(".aeq-box"); })()`);
await waitFor(`HeresyAutoEq.state().plan`, 15000);
await ev(`document.querySelector(".aeq-box .eq-item[data-id='jazz']").click(), true`); await sleep(700);
p = JSON.parse(await ev(`(() => { const b = document.querySelector(".aeq-box"); return JSON.stringify({ c: b.querySelector(".aeq-count").textContent, ok: b.querySelector('[data-aeq="ok"]').textContent }); })()`));
check("two takes: refused from All Workspaces, opened from a workspace, each to be heard in turn", root && p.c === "1 / 2" && p.ok === "Apply as B to 2 takes", JSON.stringify({ root, p }));
await shot("7-preview-two");
await ev(`document.querySelector('.aeq-box [data-aeq="ok"]').click(), true`);
for (let i = 0; i < 60; i++) { d = await labGet(`/autoeq?name=${takeB}`); if (d.versions.length) break; await sleep(250); }
const d1 = await labGet(`/autoeq?name=${takeA}`);
check("  applied to both, both A's the same by their hashes", d.versions.length === 1 && d1.versions.length === 2 && sha(takeA) === a0 && sha(takeB) === a1);
// ---- the Refiner's word
await ev(`HeresyCollection.reload().then(() => { HeresyAutoEq.remind("${takeA}"); return true; })`); await sleep(300);
check("to the Refiner: A goes, and its Equalizer is named with the presets", await ev(`[...document.querySelectorAll("body *")].some((e) => !e.children.length && /The Refiner takes version A, the original\\. Its Equalizer applies the same preset: .*Electronic/.test(e.textContent))`));
// ---- every language
const langs = {};
for (const l of ["ru", "uk", "be", "he", "el", "es", "it", "fr", "pt", "de", "ja", "zh"]) {
  await ev(`localStorage.setItem("yue2.lang", "${l}"), localStorage.setItem("yue2.autoEq", "1"), localStorage.removeItem("yue2.autoEqPreset"), localStorage.setItem("yue2.tab", "create"), true`);
  await go(); await ev(`document.querySelector('.topbar [data-tab="create"]').click(), true`); await sleep(500);
  await ev(`HeresyAutoEq.open(["${takeA}"]), true`); await waitFor(`HeresyAutoEq.state().plan`, 15000); await sleep(250);
  langs[l] = JSON.parse(await ev(`(() => { const b = document.querySelector(".aeq-box"), r = document.querySelector(".aeq-row"), box = b.getBoundingClientRect(), card = r.closest(".k-card, section").getBoundingClientRect(); const texts = [b.querySelector(".eq-title"), b.querySelector(".eq-state"), b.querySelector('[data-aeq="ok"]'), b.querySelector(".eq-item"), r.querySelector("#autoEq"), r.querySelector(".aeq-how"), b.querySelector(".aeq-gain")].map((e) => e.textContent.trim());
    const l = document.documentElement.lang; return JSON.stringify({ texts, en: texts.filter((x) => /EQ Transformation Preview|You hear|Already a|Apply as|By the style|Auto-EQ on denoise|By style/.test(x) || (l !== "fr" && /Gain/.test(x))), fits: box.left >= 0 && box.right <= innerWidth && b.scrollWidth <= b.clientWidth + 1 && [...r.children].every((c) => c.getBoundingClientRect().right <= card.right + 1 && c.getBoundingClientRect().left >= card.left - 1) }); })()`));
  if (l === "ru" || l === "he") { await shot("8-preview-" + l); await ev(`HeresyAutoEq.close(), true`); await shot("9-composer-" + l); }
}
check("in the twelve other languages: no English left in the switch and the window, everything fits", Object.values(langs).every((x) => !x.en.length && x.fits), JSON.stringify(Object.fromEntries(Object.entries(langs).filter(([, x]) => x.en.length || !x.fits))));
finish(failed ? 1 : 0);
