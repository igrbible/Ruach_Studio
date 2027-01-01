// HERESY 3574 (the audit of 28.12.2026): the Engine, the Artist, the Videographer and the Trainer, on a page of their own, the lab faked in it. Each check is one
// fault of the register by its number, or the class it stood for. SHOT=folder keeps a picture of each room.
import { readFileSync, writeFileSync } from "node:fs";
import { B, G, R, X, ROOT, finish, guard, launchChrome, onReport, sleep, startMock } from "../../tools/cdp-common.mjs";
guard(400); let passed = 0, failed = 0;
const check = (n, ok, d) => { ok ? passed++ : failed++; console.log(`  ${ok ? G + "PASS" : R + "FAIL"}${X}  ${n}${!ok && d ? "  (" + String(d).slice(0, 700) + ")" : ""}`); };
onReport(() => console.log(`\n${B}check-mend-rooms-3574${X}  ${passed} passed, ${failed} failed`));
const BASE = (await startMock(process.cwd() + "/tmp/mock-outputs/mend3574")).base; const { send, ev, waitFor, errors } = await launchChrome("profile-mend3574");
await send("Page.enable"); await send("Runtime.enable");
const size = (w, h) => send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: 1, mobile: false }); await size(1920, 1000);
const shot = async (n) => { if (!process.env.SHOT) return; const p = await send("Page.captureScreenshot", { format: "png" }); writeFileSync(process.env.SHOT + "/" + n + ".png", Buffer.from(p.result.data, "base64")); };
await send("Page.addScriptToEvaluateOnNewDocument", { source: `(() => {
  const L = window.__lab = { posts: [], painters: [{ key: "qwen2512-q4", label: "Qwen-Image 2512 · Q4", need_mb: 15500, ready: false }], missing: { words: "x", hero: "x" }, frames: { state: "", total: 0, done: 0, drawing: [], errors: [] },
    runs: [], access: { mode: "private", nets: [], kept: true, acknowledged: "2026-12-01T10:00:00", you: "127.0.0.1" }, cards: { error: "nvidia-smi did not answer: Failed to initialize NVML: Insufficient Permissions" }, job: null }, real = window.fetch;
  const json = (b, st) => Promise.resolve(new Response(JSON.stringify(b), { status: st || 200, headers: { "Content-Type": "application/json" } }));
  L.weights = () => ({ script: true, free: 500e9, spare: 2e9, now: 1000, last: { mode: "check", at: 900, counts: { here: 1, unknown: 0, differs: 0, fetched: 0, missing: 2, failed: 0 }, parts: [
      { part: "stemmers", label: "Stemmer engines: six and eight stems (4.6 GB)", size: "4.6 GB", rows: [{ state: "missing", text: "a" }] }, { part: "fw", label: "The Studio's default model", size: "", rows: [{ state: "missing", text: "b" }] }] },
    parts: {}, extras: [], optional: [], tiers: [{ id: "writer", label: "Writer", what: "w", why: "", need: 0, total: 5.5e9, items: [{ extra: "writer", variant: "compact", label: "Studio writer", vlabel: "Compact", size: "5.5 GB", bytes: 5.5e9, here: true }] }], job: L.job });
  window.fetch = (u, o) => { const s = String(u && u.url || u), post = o && o.method === "POST"; let body = {}; if (post) { try { body = JSON.parse(o.body); } catch (e) { body = {}; } L.posts.push([s, body]); }
    if (s.startsWith("/access")) return post ? (body.nets.some((n) => /\\/99$/.test(n)) ? json({ error: "10.0.0.0/99 is no network" }, 400) : json(Object.assign(L.access, { mode: body.mode, nets: body.nets }))) : json(L.access);
    if (s.startsWith("/lab/artist/painters")) return json({ painters: L.painters, comfy: {} });
    if (s.startsWith("/lab/artist/runs")) return json({ runs: L.runs });
    if (s.startsWith("/lab/artist/trashed")) return json({ runs: [{ id: "20261228-000000-0001", created: 1, painter: "qwen2512-q4", prompt: "a long prompt of a fox in the snow ".repeat(6), pictures: [] }] });
    if (s.startsWith("/lab/artist/asides")) return json({ pictures: [] });
    if (s.startsWith("/lab/artist/sizes")) return json({ floor: 256, step: 64, long: 3072, px: 5308416, base_px: 1763584, mb_per_mpx: 2600, need: { "qwen2512-q4": 15500 }, card_mb: 24000 });
    if (s.startsWith("/lab/artist/draw")) return json({ id: "20261228-000000-0002", status: "queued", of: 1, pictures: [], prompt: "x", shapes: ["1:1"], seed: 7, count: 1, painter: "qwen2512-q4" }, 202);
    if (s.startsWith("/lab/video/frames")) return post ? json(Object.assign(L.frames, { state: "running", total: 2, done: 0 }), 202) : json(Object.assign({}, L.frames, L.frames.state === "running" ? {} : { missing: L.missing }));
    if (s.startsWith("/lab/video/save")) return json(L.plan);
    if (s.startsWith("/lab/video/plan?")) return json(L.plan);
    if (s.startsWith("/lab/video/")) return json({ exists: false });
    if (s.startsWith("/lab/gpus")) return json({ cards: L.cards, roles: { studio: 0, train: [], jobs: [], limits: {} }, training: {}, guard: [], arc: [], others: [] });
    if (s.startsWith("/lab/weights/stop")) { L.job = Object.assign({}, L.job, { status: "failed", stopped: true, ended: 1000, lines: ["stopped by you; what came stays, and pressing again goes on from it"] }); return json(L.weights()); }
    if (s.startsWith("/lab/weights/sums")) return json({ files: [], counts: {}, progress: {} });
    if (s.startsWith("/lab/weights")) return json(L.weights());
    if (s === "/lab/update") { L.updates = (L.updates || 0) + 1; return json({ current: "2.2.3", checked: 1, newer: false, can_run: true }); }
    if (s.startsWith("/lab/pianoteq/status")) return json({ installed: false, prefs: false });
    if (s.startsWith("/lab/train/datasets") || s === "/lab/train/runs") return json({ raw: [{ name: "голоса", tracks: 2, bytes: 1, captions: 0, parquet_rows: 0 }], prepared: L.prepared || [], runs: [], gpus: [], own: {}, engines: [], bases: [], default_base: "" });
    if (s.startsWith("/lab/train/scan")) return json({ name: "голоса", tracks: [{ file: "a.wav", seconds: 60, style: "folk" }, { file: "b.wav", seconds: 60, style: "folk" }] });
    if (s.startsWith("/lab/train/prepare")) return json({ status: "running", done: 0, total: 2 }, post ? 202 : 200);
    if (s.startsWith("/lab/llm/cancel")) return json({ stopped: true });
    return real(u, o); }; })();` });
const open = async () => { await send("Page.navigate", { url: BASE }); await waitFor(`document.readyState === "complete" && document.querySelectorAll("#libList .take").length >= 1 && !!window.HeresyVideo && !!window.HeresyArtist && !!window.HeresyTrain`, 200000); await sleep(900); };
const tip = (sel) => ev(`(() => { const e = document.querySelector(${JSON.stringify(sel)}); return e ? { off: !!e.disabled, tip: e.dataset.tip || "", text: e.textContent.trim(), shown: e.getClientRects().length > 0 } : null; })()`);
const posts = (re) => ev(`window.__lab.posts.filter((p) => ${re}.test(p[0])).map((p) => p[1])`);
const dialog = () => ev(`(() => { const b = [...document.querySelectorAll(".hd-back")].filter((x) => x.getClientRects().length && !x.classList.contains("is-leaving")).pop(); return b ? b.textContent : ""; })()`);
const press = (word) => ev(`(() => { const b = [...document.querySelectorAll(".hd-back button")].filter((x) => x.getClientRects().length && x.textContent.trim() === ${JSON.stringify(word)}).pop(); if (b) b.click(); return !!b; })()`);
const no = () => ev(`(() => { const b = [...document.querySelectorAll(".hd-back")].filter((x) => x.getClientRects().length && !x.classList.contains("is-leaving")).pop(), c = b && b.querySelector(".hd-no, .hd-x"); if (c) c.click(); return !!c; })()`);
await ev(`(() => { try { localStorage.setItem("yue2.updates", JSON.stringify({ every: "never", mode: "auto", rc: true, asked: true, first: 1, gems: "never", models: "2.2.3", seen: "2.2.3" })); } catch (e) {} return true; })()`);
await open();

console.log("the Engine");
await ev(`localStorage.setItem("yue2.updates", JSON.stringify({ every: "never", mode: "auto", rc: true, asked: true, first: 1, gems: "never", models: "2.2.3", seen: "2.2.3" }))`); await open();
let u = await ev(`({ every: document.getElementById("updEvery").value, mode: document.getElementById("updMode").value, rc: document.getElementById("updRc").checked, asked: window.__lab.updates || 0 })`);
check("A-119 Updates show what was chosen as soon as the page stands, before the lab is asked", u.every === "never" && u.mode === "auto" && u.rc === true && u.asked === 0, JSON.stringify(u));
await ev(`window.ruachOpenEngineAt("about")`); await sleep(700);
check("  and the card opened asks the lab at once, as its line says", await ev(`(window.__lab.updates || 0) >= 1 && /2\\.2\\.3/.test(document.getElementById("updLine").textContent)`), await ev(`document.getElementById("updLine").textContent`));
await ev(`window.ruachOpenEngineAt("places")`); await sleep(500); await ev(`window.ruachAccess.refresh()`); await sleep(300);
await ev(`(() => { const f = document.getElementById("accForm"); f.querySelector('input[value="list"]').click(); const i = f.querySelector(".acc-nets-in"); i.value = "10.0.0.0/99"; i.dispatchEvent(new Event("input", { bubbles: true })); document.getElementById("accSave").click(); return true; })()`); await sleep(400);
const acc = () => ev(`(() => { const f = document.getElementById("accForm"); return { mode: (f.querySelector("input[type=radio]:checked") || {}).value, nets: f.querySelector(".acc-nets-in").value, save: !document.getElementById("accSave").disabled }; })()`);
let a = await acc(); check("A-11 a network refused: the choice and the text stand, Keep it can be pressed again", a.mode === "list" && a.nets === "10.0.0.0/99" && a.save, JSON.stringify(a));
await ev(`(() => { const i = document.querySelector("#accForm .acc-nets-in"); i.value = "10.0.0.0/24"; i.dispatchEvent(new Event("input", { bubbles: true })); document.getElementById("accSave").click(); return true; })()`); await sleep(400);
check("  the right one after it keeps the list, never «private networks»", JSON.stringify((await posts("/^\\/access/")).map((p) => p.mode)) === '["list","list"]' && (await ev(`window.__lab.access.mode`)) === "list", JSON.stringify(await posts("/^\\/access/")));
await ev(`window.ruachOpenEngineAt("machine")`); await sleep(700);
let g = await tip("#gpuSave"); check("A-121 no card in the table: Save is grey and says why", g && g.off && /No NVIDIA card is listed here/.test(g.tip), JSON.stringify(g));
await shot("engine-hardware");
await ev(`(() => { window.__lab.cards = [{ index: 0, name: "NVIDIA GeForce RTX 3090", total_mb: 24576, free_mb: 24000 }]; window.ruachOpenEngineAt("models"); window.ruachOpenEngineAt("machine"); return true; })()`); await sleep(300);
await ev(`window.HeresyGpus.paint()`); await sleep(600);
g = await tip("#gpuSave"); check("  a card there: it can be pressed", g && !g.off && !g.tip, JSON.stringify(g));
await ev(`(() => { document.querySelectorAll("#defaultsCard [data-def-check]").forEach((c) => localStorage.setItem(c.dataset.defCheck, c.dataset.defOn || c.dataset.defOff)); document.querySelectorAll("#defaultsCard [data-def]").forEach((s) => localStorage.setItem(s.dataset.def, s.tagName === "SELECT" ? s.options[s.options.length - 1].value : "30")); localStorage.setItem("yue2.vaesActive", "x"); window.ruachOpenEngineAt("defaults"); return true; })()`); await sleep(300);
await ev(`document.getElementById("defaultsReset").click()`); await sleep(300); await press("Reset"); await sleep(200);
let d = await ev(`[...document.querySelectorAll("#defaultsCard [data-def], #defaultsCard [data-def-check]")].map((e) => e.dataset.def || e.dataset.defCheck).concat("yue2.vaesActive").filter((k) => localStorage.getItem(k) !== null)`);
check("A-53 «The Studio's defaults» puts back every switch of its card, whichever it holds", d.length === 0, JSON.stringify(d));
check("  and the switches show it", await ev(`document.querySelector('[data-def-check="yue2.pwaPulse"]').checked && !document.querySelector('[data-def-check="yue2.reactMark"]').checked && document.querySelector('[data-def="yue2.listenCodec"]').value === "flac"`));
await ev(`window.ruachOpenEngineAt("pianoteq")`); await sleep(300); await ev(`document.querySelector('[data-ptq-product="organteq"]').click()`); await sleep(400);
let p = await ev(`[document.getElementById("ptqAgain").textContent, document.getElementById("ptqNote").textContent, document.getElementById("ptqSerial").dataset.tip, document.getElementById("ptqLine").textContent]`);
check("A-130 with Organteq chosen the card speaks of Organteq", p.every((x) => /Organteq/.test(x) && !/Pianoteq/.test(x)), JSON.stringify(p));
await ev(`document.querySelector('[data-ptq-product="pianoteq"]').click()`); await sleep(300); check("  and of Pianoteq again after it", await ev(`document.getElementById("ptqAgain").textContent === "Ask Pianoteq again"`));

console.log("Models and LoRAs");
await ev(`window.ruachOpenEngineAt("models")`); await sleep(800);
let w = await ev(`document.getElementById("wtParts").textContent`);
check("A-127 a size is said once, and none where none is known", (w.match(/4\.6 GB/g) || []).length === 1 && !/\(\)/.test(w), w);
await ev(`document.getElementById("wtFetch").click()`); await sleep(400); w = await dialog();
check("  in the question too", /six and eight stems \(4\.6 GB\)/.test(w) && !/\(\)/.test(w) && !/GB\) \(/.test(w), w); await no(); await sleep(200);
check("A-120 the Writer that is here is not said to need a card", /all here/.test(await ev(`document.querySelector('[data-tier="writer"]').textContent`)) && !/needs/.test(await ev(`document.querySelector('[data-tier="writer"]').textContent`)));
await ev(`(() => { window.__lab.job = { kind: "fetch", what: "what is missing", status: "running", started: 900, which: { part: "missing" }, lines: ["fetching a.bin"], written: 0 }; return window.HeresyWeights.load(); })()`); await sleep(300);
let s = await tip("#wtProg [data-wt-stop]"); check("A-56 a download under way has a Stop beside its progress", s && s.shown && !s.off && s.text === "Stop" && /What came stays/.test(s.tip), JSON.stringify(s)); await shot("engine-models");
await ev(`document.querySelector("#wtProg [data-wt-stop]").click()`); await sleep(500);
check("  pressed, the lab ends it and the line says stopped, not failed", (await posts("/weights\\/stop/")).length === 1 && /stopped/.test(await ev(`document.getElementById("wtLine").textContent`)) && !(await ev(`document.getElementById("wtLine").classList.contains("is-bad")`)), await ev(`document.getElementById("wtLine").textContent`));
await ev(`window.__lab.job = null`);
const JS = ROOT + "/build/tools/console/", app = readFileSync(JS + "app.js", "utf8"), sh = readFileSync(ROOT + "/heresy/hf-manifest.tsv", "utf8");
const vaes = [...new Set([...sh.matchAll(/YuE2-VAE-RS-x3_(v[\d.]+)-F32/g)].map((m) => "rs-x3-" + m[1]))].concat("standard");
const table = (n) => app.slice(app.indexOf("var " + n + " = {"), app.indexOf("};", app.indexOf("var " + n + " = {")));
check(`  every decoder a fetch brings has its words in all three tables (${vaes.join(", ")})`, vaes.length >= 5 && ["VAE_NOTES", "VAE_TIPS", "VAE_NOTES_LONG"].every((t) => vaes.every((v) => new RegExp('(?:"' + v.replace(/\./g, "\\.") + '"|\\b' + v + "\\b): \"").test(table(t)))), vaes.map((v) => v + ":" + ["VAE_NOTES", "VAE_TIPS", "VAE_NOTES_LONG"].filter((t) => table(t).indexOf(v) < 0)).join(" "));
const units = ["heresy-places.js", "heresy-storage.js", "heresy-backups.js", "heresy-weights.js"].filter((f) => /Math\.pow\(2, [234]0\)|1073741824/.test(readFileSync(JS + f, "utf8")));
check("A-129 the Engine's sizes on a disk are in one unit, decimal, in every card", units.length === 0, units.join(", "));
const link = await ev(`window.HeresyGuide.render("[its vocabulary](fw-vocabulary/index.html?lang=en&set=fw) ![x](a.png?b=1&c=2) [out](https://example.org/?a=1&b=2)")`);
check("A-114 the Guide's links keep their «&» once: the First Wave's vocabulary opens its own", await ev(`(() => { const d = document.createElement("div"); d.innerHTML = ${JSON.stringify(link)}; return /\\?lang=en&set=fw$/.test(d.querySelector("a").getAttribute("href")) && /\\?b=1&c=2$/.test(d.querySelector("img").getAttribute("src")) && d.querySelectorAll("a")[1].getAttribute("href") === "https://example.org/?a=1&b=2"; })()`), link);

console.log("the Artist");
await ev(`document.querySelector('.topbar [data-tab="artist"]').click()`); await sleep(900); await ev(`window.HeresyArtist.painters()`); await sleep(500);
await ev(`(() => { const e = document.getElementById("arPrompt"); e.value = "A fox"; e.dispatchEvent(new Event("input", { bubbles: true })); document.querySelector('#arShapes input[value="1:1"]').checked = true; document.querySelector('#arShapes input[value="16:9"]').checked = true; document.querySelector('#arShapes input[value="9:16"]').checked = true; document.getElementById("arShapes").dispatchEvent(new Event("change", { bubbles: true })); return true; })()`); await sleep(200);
let n = await tip("#arNoPainter"), dr = await tip("#arDraw");
check("A-131 no painter here: the room says so by the brush, with the way there, and Draw is grey for that reason", n && n.shown && /No painter is on this computer yet/.test(n.text) && (await ev(`!!document.querySelector('#arNoPainter [data-pack="qwen"]')`)) && dr.off && /No painter/.test(dr.tip), JSON.stringify([n, dr])); await shot("artist-none");
await ev(`(() => { window.__lab.painters[0].ready = true; window.dispatchEvent(new CustomEvent("ruach-weights", { detail: { job: { status: "done" } } })); return true; })()`); await sleep(600);
n = await tip("#arNoPainter"); dr = await tip("#arDraw"); check("  fetched, the line goes by itself and Draw can be pressed", n && !n.shown && !dr.off, JSON.stringify([n, dr]));
const cost = () => ev(`document.getElementById("arCost").textContent`);
let c3 = await cost(); await ev(`(() => { const o = document.getElementById("arAdvOn"); o.checked = true; o.dispatchEvent(new Event("change", { bubbles: true })); return true; })()`); await sleep(200); let c1 = await cost();
check("A-123 a size of one's own is one picture, whatever shapes stay ticked", /^3 pictures/.test(c3) && /^1 picture /.test(c1), c3 + " | " + c1);
await ev(`(() => { const o = document.getElementById("arAdvOn"); o.checked = false; o.dispatchEvent(new Event("change", { bubbles: true })); return true; })()`);
const mode = () => ev(`document.querySelector(".ar-seed-row .seed-mode").value`);
await ev(`(() => { const m = document.querySelector(".ar-seed-row .seed-mode"); m.value = "random"; m.dispatchEvent(new Event("change", { bubbles: true })); return true; })()`); const m0 = [await mode(), await ev(`document.getElementById("arSeed").value`)];
await ev(`document.getElementById("arSeed").value = "12345"`); const m1 = await mode(); await ev(`document.getElementById("arSeed").value = ""`); const m2 = await mode();
check("A-124 a seed the page puts in is Fixed at once, taken out it is Random again", m0.join() === "random," && m1 === "fixed" && m2 === "random", JSON.stringify([m0, m1, m2]));
check("  the Musician's three seeds too", await ev(`["abcSeed", "lmSeed", "soundSeed"].every((id) => { const i = document.getElementById(id), m = i.closest(".seedfield").querySelector(".seed-mode"), v = i.value, was = m.value; m.value = "random"; i.value = "777"; const ok = m.value === "fixed"; i.value = v; m.value = was; return ok; })`));
await ev(`(() => { window.__lab.posts = []; const s = document.getElementById("arSeed"); s.value = "абв"; s.dispatchEvent(new Event("input", { bubbles: true })); document.getElementById("arDraw").click(); return true; })()`); await sleep(400);
check("  letters are no seed: said, nothing drawn", (await posts("/artist\\/draw/")).length === 0 && /«?“абв” is not a seed/.test(await ev(`[...document.querySelectorAll(".toast")].map((t) => t.textContent).join("~")`)));
await ev(`(() => { document.getElementById("arSeed").value = ""; document.querySelectorAll(".toast").forEach((t) => t.remove()); window.__lab.runs = [{ id: "20261228-000000-0003", status: "queued", of: 3, pictures: [], prompt: "x", shapes: ["1:1"], count: 3, painter: "qwen2512-q4", created: 1 }]; return window.HeresyArtist.reload(); })()`); await sleep(300);
await ev(`(() => { Object.assign(window.__lab.runs[0], { status: "stopped", off: true }); return window.HeresyArtist.reload(); })()`); await sleep(400);
let off = await ev(`({ toast: [...document.querySelectorAll(".toast")].map((t) => [t.textContent, t.className]), row: document.getElementById("arRuns").textContent, bad: document.querySelectorAll("#arRuns .is-bad").length })`);
check("A-122 a run taken off the queue: said so, not as a failure in red", off.toast.some((t) => /Taken off the queue/.test(t[0]) && !/bad/.test(t[1])) && !off.toast.some((t) => /failed/.test(t[0])) && /Taken off the queue/.test(off.row) && off.bad === 0, JSON.stringify(off));
await ev(`document.querySelector('#arBar [data-look="trash"]').click()`); await sleep(600);
for (const [wd, h] of [[1920, 1000], [1366, 800]]) { await size(wd, h); await sleep(300);
  const t = await ev(`(() => { const r = document.querySelector(".ar-trun"), q = (s) => { const b = r.querySelector(s).getBoundingClientRect(); return { w: b.width, y: Math.round(b.top), x: b.left, r: b.right }; }; return { box: r.getBoundingClientRect().right, back: q("[data-restore]"), gone: q("[data-purge]") }; })()`);
  check(`A-125 the Artist's trash at ${wd}: Restore and Delete for good stand side by side, each its own width`, t.gone.w < 260 && Math.abs(t.gone.y - t.back.y) < 4 && t.gone.x >= t.back.r && t.gone.r <= t.box + 1, JSON.stringify(t)); }
await size(1920, 1000); await shot("artist-trash");
const words = await ev(`[...document.querySelectorAll("#view-artist, #view-artist [data-tip], #view-artist option, #view-artist button")].map((e) => (e.dataset.tip || "") + " " + (e.id === "view-artist" ? "" : e.textContent)).filter((t) => /\\b[Hh]is\\b/.test(t))`);
check("A-131 nobody is «his» in the room's words", words.length === 0, JSON.stringify(words.slice(0, 3)));

console.log("the Videographer");
await ev(`(() => { const name = [...document.querySelectorAll("#libList .take[data-name]")].map((e) => e.dataset.name).find((n) => window.ruachFindTakeFull(n) && !window.ruachFindTakeFull(n).session), sc = { shot: "", camera: "", motion: "", light: "" };
  window.__lab.plan = { name, title: "t", style: "s", seconds: 8, exists: true, look: { characters: "", setting: "", palette: "", notes: "" }, shots: [{ t0: 0, t1: 4, words: "la", section: "verse", sung: true, scene: Object.assign({}, sc) }, { t0: 4, t1: 8, words: "lo", section: "verse", sung: true, scene: Object.assign({}, sc) }] };
  document.querySelector('.topbar [data-tab="video"]').click(); return true; })()`); await sleep(500);
await ev(`window.HeresyVideo.take(window.ruachFindTakeFull(window.__lab.plan.name))`); await sleep(900); await ev(`window.HeresyVideo.pane("shots")`); await sleep(200);
await ev(`(() => { window.__lab.posts = []; document.getElementById("vdDrawAll").click(); return true; })()`); await sleep(600);
let vs = await ev(`document.getElementById("vdStatus").textContent`);
check("A-54 no painter here: 🎨 says so with the way there; nothing is asked and nothing is sent", /need Qwen-Image/.test(vs) && (await ev(`!!document.querySelector('#vdStatus [data-pack="qwen"]')`)) && !(await dialog()) && (await posts("/video\\/frames/")).length === 0, vs); await shot("video-none");
await ev(`(() => { window.__lab.missing = { words: "", hero: "" }; window.__lab.frames = { state: "failed", total: 8, done: 0, drawing: [], errors: [{ i: 0, error: "no card can take this" }] }; document.getElementById("vdDrawAll").click(); return true; })()`); await sleep(600);
check("  a painter there: the question comes; what failed says why in the line itself", /The Artist draws the 2 shots/.test(await dialog()) && /failed: no card can take this/.test(await ev(`document.getElementById("vdFrames").textContent`)), await ev(`document.getElementById("vdFrames").textContent`)); await no(); await sleep(200);
await ev(`(() => { const C = window.ruachChat; window.__chat = [C.refresh, C.complete]; C.refresh = () => Promise.resolve({ configured: true, available: true, use: "m" });
  C.complete = (m, model, max, schema, t, stop) => new Promise((ok, no) => { window.__stop = stop; if (stop) stop.addEventListener("abort", () => no(new Error("Stopped"))); }); document.getElementById("vdWrite").click(); return true; })()`); await sleep(2600);
let wr = await ev(`({ say: document.getElementById("vdStatus").textContent, label: document.getElementById("vdWrite").getAttribute("aria-label"), off: document.getElementById("vdWrite").disabled })`);
check("A-55 while the Writer writes the line counts the seconds by itself, and its button is a Stop", /0 of 2/.test(wr.say) && /[2-4] s$/.test(wr.say) && wr.label === "Stop writing" && !wr.off, JSON.stringify(wr)); await shot("video-writing");
await ev(`document.getElementById("vdWrite").click()`); await sleep(500);
wr = await ev(`({ say: document.getElementById("vdStatus").textContent, bad: document.getElementById("vdStatus").classList.contains("bad"), label: document.getElementById("vdWrite").getAttribute("aria-label"), off: document.getElementById("vdWrite").disabled, cut: window.__stop.aborted })`);
check("  pressed: the question in flight is given up, here and in the lab, said without red, the button is the Writer's again", wr.cut && /the Writer stopped: what he wrote stays/.test(wr.say) && !wr.bad && wr.label === "Write the scenes" && !wr.off && (await posts("/llm\\/cancel/")).length === 1, JSON.stringify(wr));
await sleep(1500); check("  and the clock is still", /what he wrote stays/.test(await ev(`document.getElementById("vdStatus").textContent`)));
await ev(`(() => { const C = window.ruachChat; C.refresh = window.__chat[0]; C.complete = window.__chat[1]; return true; })()`);

await ev(`(() => { const real = window.fetch; window.__clip = 0; window.__real = real; window.fetch = (u, o) => { const s = String(u && u.url || u), post = o && o.method === "POST", json = (b, st) => Promise.resolve(new Response(JSON.stringify(b), { status: st || 200, headers: { "Content-Type": "application/json" } }));
  if (s.startsWith("/lab/video/edit")) return json({ shots: 2, size: 5242880, lines_left: window.__left });
  if (s.startsWith("/lab/video/clip")) return post || !window.__clip++ ? json({ status: "running", progress: 0.5 }, 202) : json({ exists: true, made: 1793270000 + window.__clip, bytes: 1000, settings: { lines: 9, lines_left: window.__left } });
  return real(u, o); }; return true; })()`);
for (const [left, want] of [[35, "35 lines of the lyrics found no time in this song: left off the subtitles"], [0, ""]]) {
  await ev(`(() => { window.__left = ${left}; window.__clip = 0; const b = document.getElementById("vdClip"); b.disabled = false; b.click(); return true; })()`); await sleep(5200);
  let t = await ev(`document.getElementById("vdStatus").textContent`);
  check(`A-08 a clip with ${left} lines no time was found for: ${left ? "the line says how many" : "nothing is said of them"}`, /shots with their own picture/.test(t) && (want ? t.includes(want) : !/found no time/.test(t)), t);
  await ev(`(() => { const b = document.getElementById("vdEditZip"); HTMLAnchorElement.prototype.click = function () {}; b.disabled = false; b.click(); return true; })()`); await sleep(700);
  t = await ev(`document.getElementById("vdStatus").textContent`); check("  and so does the editor's project", /the editor's project: 2 shots/.test(t) && (want ? t.includes(want) : !/found no time/.test(t)), t); }
await ev(`(() => { delete HTMLAnchorElement.prototype.click; window.fetch = window.__real; return true; })()`);
const said = await ev(`(() => { const I = window.RuachI18n || window.HeresyI18n, out = {}; for (const l of ["ru", "uk", "be", "el", "es", "it", "fr", "pt", "de", "ja", "zh", "he"]) out[l] = [1, 3, 35].map((n) => I && I.look ? I.look(n + " lines of the lyrics found no time in this song: left off the subtitles", l) : null); return out; })()`);
check("  in all twelve languages, with the count in it", Object.keys(said).length === 12 && Object.values(said).every((x) => x.every((t) => t && !/lines of/.test(t)) && /35/.test(x[2])), JSON.stringify(said));

console.log("the Trainer");
await ev(`(() => { window.__lab.prepared = [{ name: "другой-набор", tracks: 5, from: "голоса", made: "2026-12-28", seconds: 60, longest: 30 }]; document.querySelector('.topbar [data-tab="train"]').click(); return window.HeresyTrain.reload(); })()`); await sleep(900);
await ev(`(() => { const b = [...document.querySelectorAll("#trRaw [data-raw]")][0]; if (b) b.click(); return !!b; })()`); await sleep(600);
check("A-36 a raw folder in another alphabet gives the set its own name", (await ev(`document.getElementById("trSetName").value`)) === "голоса", await ev(`document.getElementById("trSetName").value`));
const make = async (name) => { await ev(`(() => { window.__lab.posts = []; document.getElementById("trMake").disabled = false; document.getElementById("trStyle").value = "folk"; document.getElementById("trSetName").value = ${JSON.stringify(name)}; document.getElementById("trMake").click(); return true; })()`); await sleep(400); };
await make("первый набор 🎧"); let po = await posts("/train\\/prepare/");
check("  «первый набор 🎧» goes out as «первый-набор», the field shows it, nothing is asked", po.length === 1 && po[0].name === "первый-набор" && po[0].replace === false && (await ev(`document.getElementById("trSetName").value`)) === "первый-набор", JSON.stringify(po));
await make("другой набор"); let q = await dialog(); po = await posts("/train\\/prepare/");
check("  a name taken is asked about first, with what stands there", po.length === 0 && /другой-набор is there already: 5 tracks from голоса/.test(q), q); await shot("trainer-again");
await no(); await sleep(200); check("  «no» sends nothing", !(await dialog()) && (await posts("/train\\/prepare/")).length === 0);
await make("другой набор"); await press("Make it again"); await sleep(400); po = await posts("/train\\/prepare/"); check("  «yes» says so to the lab", po.length === 1 && po[0].replace === true, JSON.stringify(po));
await make("🎧 / *"); check("  a name with no letter in it is asked for again, never made up", (await posts("/train\\/prepare/")).length === 0 && /Give it a name first/.test(await ev(`[...document.querySelectorAll(".toast")].map((t) => t.textContent).join("~")`)));

console.log("in Russian and in Hebrew");
for (const [l, stop, none, art] of [["ru", "Остановить", /На этом компьютере ещё нет художника/, "Готовая сетка"], ["he", "עצירה", /עדיין אין צייר/, "רשת מוכנה"]]) {
  await ev(`localStorage.setItem("yue2.lang", "${l}")`); await open(); await ev(`(() => { window.__lab.painters[0].ready = false; document.querySelector('.topbar [data-tab="artist"]').click(); return window.HeresyArtist.painters(); })()`); await sleep(900);
  n = await tip("#arNoPainter"); check(`${l}: the Artist's line, the ready grid's button`, none.test(n.text) && (await ev(`document.getElementById("arGridHis").textContent`)) === art, JSON.stringify([n.text, await ev(`document.getElementById("arGridHis").textContent`)]));
  await ev(`(() => { window.__lab.job = { kind: "fetch", what: "what is missing", status: "running", started: 900, which: { part: "missing" }, lines: ["x"], written: 0 }; window.ruachOpenEngineAt("models"); return window.HeresyWeights.load(); })()`); await sleep(600);
  s = await tip("#wtProg [data-wt-stop]"); check(`  the Stop of a download`, s && s.text === stop && !/[A-Za-z]{6}/.test(s.tip), JSON.stringify(s)); await shot("models-" + l);
  await ev(`window.__lab.job = null`);
}
await ev(`localStorage.removeItem("yue2.lang")`);
await size(390, 800); await open(); await ev(`(() => { window.__lab.job = { kind: "fetch", what: "what is missing", status: "running", started: 900, which: { part: "missing" }, lines: ["x"], written: 0 }; window.ruachOpenEngineAt("models"); return window.HeresyWeights.load(); })()`); await sleep(700);
check("on a phone's width the Stop stands inside the page", await ev(`(() => { const b = document.querySelector("#wtProg [data-wt-stop]").getBoundingClientRect(); return b.width > 0 && b.left >= 0 && b.right <= innerWidth; })()`)); await shot("models-phone");
check("no script errors", errors.length === 0, errors.slice(0, 3).join(" | "));
await finish(failed ? 1 : 0);
