// HERESY 3565: the listeners' page in a real browser, on a station of its own (lab/test_radio_kit.py: a real tower, songs that are rising tones): node tools/check-radio-page.mjs
// The test hears what the page plays by a copy of its stream, never by a speaker: the tone says how far the song is, and the page must say the same.
import { spawn } from "node:child_process";
import { existsSync } from "node:fs";
import { createInterface } from "node:readline";
import { join } from "node:path";
import { B, G, R, ROOT, X, finish, guard, launchChrome, onCleanup, onReport, sleep } from "./cdp-common.mjs";
guard(1800);
let passed = 0, failed = 0;
const check = (name, ok, detail) => { ok ? passed++ : failed++; console.log(`  ${ok ? G + "PASS" : R + "FAIL"}${X}  ${name}${!ok && detail !== undefined ? "  (" + JSON.stringify(detail) + ")" : ""}`); };
onReport(() => console.log(`\n${B}check-radio-page${X}  ${failed ? R : G}${passed} passed, ${failed} failed${X}`));
const PY = process.env.RUACH_PY || [join(ROOT, ".venv/bin/python"), join(ROOT, ".venv/Scripts/python.exe")].find(existsSync) || "python3";
const kit = spawn(PY, [join(ROOT, "lab/test_radio_kit.py"), join(ROOT, "build/tools/console/radio-public")], { stdio: ["pipe", "pipe", "inherit"], env: { ...process.env, CUDA_VISIBLE_DEVICES: "" } });
onCleanup(async () => { try { kit.stdin.write("end\n"); } catch { /* gone */ } await sleep(400); kit.kill(); });
const said = [], lines = createInterface({ input: kit.stdout });
lines.on("line", (l) => { try { said.push(JSON.parse(l)); } catch { /* no word of ours */ } });
const heard = async () => { for (let i = 0; i < 300 && !said.length; i++) await sleep(100); return said.shift(); };
const tell = async (w) => { kit.stdin.write(w + "\n"); return heard(); };
const st = await heard(), BASE = `http://127.0.0.1:${st.port}`, LONG = st.seconds;

const { send, ev, waitFor, errors, on } = await launchChrome("profile-radio-page", ["--disable-audio-output", "--autoplay-policy=no-user-gesture-required", "--blink-settings=primaryHoverType=2,availableHoverTypes=2,primaryPointerType=4,availablePointerTypes=4"]);      // a mouse, which a browser without a screen has not
const hosts = new Set(), refused = [];
on((d) => { if (d.method === "Network.requestWillBeSent" && /^(http|ws)/.test(d.params.request.url)) hosts.add(new URL(d.params.request.url).host); if (d.method === "Log.entryAdded" && /Content Security|Refused/.test(d.params.entry.text)) refused.push(d.params.entry.text); });
for (const x of ["Page", "Runtime", "Network", "Log"]) await send(x + ".enable");
// the page's own player and clock, within reach of the test: its sound is copied, not taken; the clock can be put forward
await send("Page.addScriptToEvaluateOnNewDocument", { source: `(() => { const A = window.Audio; window.Audio = function () { return (window.__a = new A()); }; window.__on = 0; const p = performance.now.bind(performance); performance.now = () => p() + window.__on;
  window.__far = () => { if (!window.__c) { window.__c = new AudioContext(); } if (window.__of !== __a.currentSrc || !window.__n) { const s = __a.captureStream(); if (!s.getAudioTracks().length) return null; window.__n = __c.createAnalyser(); __n.fftSize = 8192; __n.smoothingTimeConstant = 0; __c.createMediaStreamSource(s).connect(__n); window.__of = __a.currentSrc; }
    const f = new Float32Array(4096); __n.getFloatFrequencyData(f); let k = 0; for (let i = 1; i < 4096; i++) if (f[i] > f[k]) k = i; return f[k] < -60 ? null : (k * __c.sampleRate / 8192 - 400) / 40; }; })()` });
const size = (w, h) => send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: 1, mobile: w < 500 });
const media = (...f) => send("Emulation.setEmulatedMedia", { features: f.map((x) => { const [name, value] = x.split(":"); return { name, value }; }) });
const ua = await ev("navigator.userAgent"), speak = (l) => send("Emulation.setUserAgentOverride", { userAgent: ua, acceptLanguage: l });
const text = (id) => ev(`document.getElementById("${id}").textContent`);
const key = async (k, code) => { for (const type of ["keyDown", "keyUp"]) await send("Input.dispatchKeyEvent", { type, key: k, code, windowsVirtualKeyCode: { " ": 32, m: 77, Escape: 27 }[k], ...(type === "keyDown" && k === " " ? { text: " " } : {}) }); };
const go = async (path) => { await send("Page.navigate", { url: BASE + path }); await waitFor(`document.getElementById("play").getAttribute("aria-label")`, 8000); };
const said_ = async () => ev(`({ ear: __far(), page: parseFloat(document.getElementById("gone").style.strokeDasharray) / 100 * ${LONG}, title: document.getElementById("title").textContent, words: document.getElementById("far").textContent })`);

await size(1920, 1080);
await speak("en-US");
await go("/rock");
check("the page names the song and what it is, in a few words", await waitFor(`/ · /.test(document.getElementById("line").textContent) && document.getElementById("title").textContent.length > 0`, 8000), [await text("title"), await text("line")]);
check("  how far the song is stands there before one listens", await waitFor(`/^\\d+:\\d\\d \\/ 0:${LONG}$/.test(document.getElementById("far").textContent)`, 30000), await text("far"));
check("  who has just come is not offered hearts for songs he never heard: they are grey, and a touch says why", await waitFor(`document.querySelectorAll("#last button.hb").length > 0`, 60000) && await ev(`(() => { const b = document.querySelectorAll("#last button.hb"); if (![...b].every((x) => x.getAttribute("aria-disabled") === "true" && /for a song you have listened to here/.test(x.title))) return false; b[0].click(); return /for a song you have listened to here/.test(document.querySelector("#last .nt").textContent) && document.getElementById("say").textContent === ""; })()`), await text("last"));
check("  one listens to nothing yet: a picture for the song, the volume, a timer, sharing, another player", await ev(`!!document.querySelector("#nocover svg") && ["vol", "timer", "share", "other"].every((x) => document.getElementById(x).offsetWidth > 0) && document.getElementById("cast").hidden`));

// honest, by the ear
await key(" ", "Space");
check("Space plays", await waitFor(`__a.currentTime > 1.5 && document.body.classList.contains("on")`, 15000));
await waitFor(`__far() !== null`, 5000); await sleep(600);
const off = [], sway = new Set(); let turn = null, before = await text("title");
for (let i = 0; i < 260; i++) {
  const s = await said_();
  if (s.title !== before) { turn = { was: before, now: s.title, ear: s.ear }; before = s.title; await sleep(700); if (off.length > 40) break; continue; }
  if (s.ear !== null && s.ear > 0.7 && s.ear < LONG - 0.6 && s.words) off.push(+(s.page - s.ear).toFixed(2));
  sway.add(await ev(`document.getElementById("halo").style.transform`));
  await sleep(150);
}
const worst = Math.max(...off.map(Math.abs));
check(`the ring tells the truth: ${off.length} looks at it against the tone that sounded, at most ${worst.toFixed(2)} s apart`, off.length > 40 && worst < 0.7, off.slice(0, 12));
check("  the new song's name comes when the ear reaches it, not before", turn && (turn.ear === null || turn.ear < 1.3 || turn.ear > LONG - 0.3), turn);      // what the analyser hears is a sixth of a second long
check("  a quiet movement goes with the sound", sway.size > 20, sway.size);

// HERESY 3586: the song's shape. What is lit is read from the picture itself, against the tone that sounded
const strip = () => ev(`(() => { const c = document.getElementById("wave"), n = c.width, h = c.height, d = c.getContext("2d").getImageData(0, 0, n, h).data, lit = [], tall = []; const ink = (x) => { let a = 0, k = 0, t = 0; for (let y = 0; y < h; y++) { const i = (y * n + x) * 4; if (d[i + 3] > 40) t++; if (d[i + 3] > a) { a = d[i + 3]; k = Math.max(d[i], d[i + 1], d[i + 2]) - Math.min(d[i], d[i + 1], d[i + 2]); } } return [a, k, t]; }; let far = 0; for (let x = 0; x < n; x++) { const [a, k, t] = ink(x); if (a > 200 && k > 40) far = x; tall.push(t); } return { far: far / n * ${LONG}, ear: __far(), tall: Math.max(...tall) / h, waved: document.body.classList.contains("waved"), title: document.getElementById("title").textContent }; })()`);
{ const apart = []; let bare_ = null;
  for (let i = 0; i < 500 && (apart.length < 12 || !bare_); i++) { const s = await strip(); if (s.waved && s.ear > 2 && s.ear < LONG - 1) apart.push(+(s.far - s.ear).toFixed(2)); if (!s.waved && /lamp|Quiet/.test(s.title) && s.ear > 3) bare_ = s; await sleep(180); }
  check(`the wave: lit as far as the ear is (${apart.length} looks, at most ${Math.max(...apart.map(Math.abs)).toFixed(2)} s apart)`, apart.length >= 12 && Math.max(...apart.map(Math.abs)) < 0.9, apart);
  check("  a song whose shape nobody knows: a line of its own, low, and the ring says how far", bare_ && bare_.tall < 0.95 && await ev(`!document.body.classList.contains("waved") ? getComputedStyle(document.getElementById("ring")).opacity !== "0" : true`), bare_);
  await waitFor(`document.getElementById("far").textContent`, 9000);      // not on the jingle, which has no length
  check("  it is no handle: nothing to press, nothing for a reader's ear, the time is said by the ring", await ev(`(() => { const c = document.getElementById("wave"), s = getComputedStyle(c); return c.getAttribute("aria-hidden") === "true" && s.pointerEvents === "none" && s.cursor !== "pointer" && !c.hasAttribute("role") && c.tabIndex < 0 && /\\d/.test(document.getElementById("ring").getAttribute("aria-label")); })()`)); }
check("the style it was sung from, under the words, as chips", await waitFor(`!document.getElementById("stylebox").hidden && /118 bpm/.test(document.getElementById("styleline").textContent) && document.querySelectorAll("#styleline span").length > 2 && document.getElementById("stylebox").getBoundingClientRect().top >= document.getElementById("wordsbox").getBoundingClientRect().bottom`, (LONG + 8) * 1000), await text("styleline"));
check("  it does not come with every word of the station", !/118 bpm/.test(await ev(`fetch("/rock/now.json").then((r) => r.text())`)));
await tell("page {\"style\": false}");
check("  the owner closes it: gone from the open page, the words stay", await waitFor(`document.getElementById("stylebox").hidden && !document.getElementById("styleline").textContent`, 5000) && (await ev(`fetch("/rock/now.json").then((r) => r.json()).then((j) => j.now.styled || j.last.some((x) => x.styled))`)) === false);
await tell("page {\"style\": true}");

// HERESY 3590: what comes next, by the ear
const nextup = () => ev(`[...document.querySelectorAll("#nextup li:not([data-gone])")].map((e) => [e.querySelector("b").textContent, e.classList.contains("sure"), e.querySelector("i").textContent])`);
check("what comes next stands beside what was heard: three songs, the first is the next one", await waitFor(`document.querySelectorAll("#nextup li").length === 3 && !document.getElementById("up").hidden`, 9000) && (await nextup()).map((x) => x[2]).join() === "next,then,then" && await ev(`(() => { const a = document.getElementById("up").getBoundingClientRect(), b = document.getElementById("past").getBoundingClientRect(), c = document.getElementById("sheets").getBoundingClientRect(); return Math.abs(a.top - b.top) < 2 && a.left > b.right && c.top >= a.bottom && Math.abs(c.left - a.left) < 2; })()`), await nextup());
check("  nothing there is to be pressed, no hour is named", await ev(`!document.querySelector("#up button, #up a, #up time, #up [tabindex]") && !/\\d:\\d\\d/.test(document.getElementById("up").textContent)`));
await ev(`document.querySelectorAll("#nextup li").forEach((e, i) => { e.__i = i; }); 0`);
{ const d = await tell("drop"), kept = await waitFor(`![...document.querySelectorAll("#nextup li")].some((e) => e.dataset.id === "${d.id}") && document.querySelectorAll("#nextup li").length === 3`, 5000), order = await ev(`[...document.querySelectorAll("#nextup li")].map((e) => e.__i).join()`);
  check("  a song taken off the line folds away, the others stay where they stand", kept && order === "0,2,", [d, order, await nextup()]); }
{ const first = (await nextup())[0][0], sure = await waitFor(`!!document.querySelector("#nextup li:first-child.sure")`, (LONG + 6) * 1000), was = await text("title");
  let late = null; for (let i = 0; i < 300; i++) { const s = await ev(`[document.getElementById("title").textContent, (document.querySelector("#nextup li:not([data-gone]) b") || {}).textContent]`); if (s[0] === first) { late = s; break; } if (s[1] !== first) { late = s; break; } await sleep(80); }
  check("  mixed already: certain; it leaves the line when the ear comes to it, not before", sure && first !== was && late && late[0] === first && late[1] !== first, [first, was, late]); }
await tell("page {\"upcoming\": false}");
check("  the owner closes it: gone from the open page", await waitFor(`document.getElementById("up").hidden`, 5000), await nextup());
await tell("page {\"upcoming\": true}");
check("the stress stands over its letter: our own Cyrillic is there, a Latin letter and its mark are one", await waitFor(`/caf\u00e9/.test(document.getElementById("words").textContent) && /\u044f\u0301/.test(document.getElementById("words").textContent)`, 60000) && await ev(`document.fonts.check('17px "Ruach Text"', "\u044f\u0301") && [...document.fonts].some((f) => /Ruach Text/.test(f.family) && f.status === "loaded")`), await text("words"));

// the last songs
check("the last songs: a small picture, what it was, the hour", await ev(`(() => { const l = document.querySelector("#last li"); return !!l && !!l.querySelector(".th svg, .th img") && / · /.test(l.querySelector("small").textContent) && /\\d:\\d\\d\\s?(AM|PM)/.test(l.querySelector("time").textContent); })()`), await text("last"));
const scenes = async () => ev(`fetch("/rock/now.json").then((r) => r.json()).then((j) => [j.now, ...j.last].filter((x) => x && x.title).map((x) => x.scene))`);
check("  two songs running never share a scene", (await scenes()).every((x, i, a) => !i || x !== a[i - 1]), await scenes());
await ev(`document.querySelector('#last button[aria-label^="Words"]').click()`);
check("  its words open under it", await waitFor(`/and their second line/.test((document.querySelector("#last .lw") || {}).textContent || "")`, 4000));
const first = await ev(`(() => { const b = document.querySelector("#last button.hb"); return b && b.dataset.k; })()`);
check("  the song heard here to its end may still be given a heart, and takes it", await ev(`document.querySelector('[data-k="${first}"]').getAttribute("aria-disabled") === "false"`) && await (async () => { await ev(`document.querySelector('[data-k="${first}"]').click()`); return waitFor(`(() => { const b = document.querySelector('[data-k="${first}"]'); return b.classList.contains("given") && /1/.test(b.textContent) && /Thank you/.test(document.querySelector("#last .nt").textContent); })()`, 4000); })(), await text("last"));
await tell("page {\"words\": false}");
check("  the owner closes the words: they are gone from the open page too", await waitFor(`!document.querySelector("#last .lw") && !document.querySelector('#last button[aria-label^="Words"]') && document.getElementById("wordsbox").hidden`, 5000));
await tell("page {\"words\": true}");

// the keyboard and the volume
await key("m", "KeyM");
check("M turns the sound off", await ev(`__a.muted && document.body.classList.contains("quiet")`));
await key("m", "KeyM");
check("  and on", await ev(`!__a.muted`));
await ev(`(() => { const v = document.getElementById("volume"); v.value = 40; v.dispatchEvent(new Event("input", { bubbles: true })); })()`);
check("the volume is taken at once and kept for the next time", await ev(`Math.abs(__a.volume - 0.4) < 0.01 && localStorage.getItem("radio.volume") === "40" && Object.keys(localStorage).length === 1 && document.cookie === ""`));

// the sleep timer
await ev(`document.getElementById("timer").click()`);
check("the sleep timer: 15, 30, 60 minutes, the song's end", await ev(`document.getElementById("box").open && [...document.querySelectorAll("#boxb button")].map((b) => b.textContent).join("|") === "15 min|30 min|60 min|To the end of this song"`), await text("boxb"));
await ev(`document.querySelector("#boxb button").click()`);
await sleep(300);
check("  a quarter of an hour stands on its button", (await text("timer")).trim() === "15 min" && (await ev(`document.getElementById("timer").getAttribute("aria-pressed")`)) === "true", await text("timer"));
const jump = 15 * 60000 - 14000;
await ev(`window.__on = ${jump}`); await sleep(1500);
const v1 = await ev(`__a.volume`); await sleep(4000); const v2 = await ev(`__a.volume`);
check(`  the music fades (${(v1 || 0).toFixed(2)}, then ${(v2 || 0).toFixed(2)})`, v1 < 0.4 && v2 < v1 && v2 > 0, [v1, v2]);
check("  and stops, says so, and the volume is as it was", await waitFor(`!document.body.classList.contains("on") && /sleep timer/.test(document.getElementById("say").textContent) && Math.abs(__a.volume - 0.4) < 0.01`, 14000), await text("say"));
await ev(`window.__on = 0`);
await go("/rock");
await waitFor(`/0:${LONG}$/.test(document.getElementById("far").textContent)`, 10000);
await ev(`document.getElementById("play").click()`);
await waitFor(`__a.currentTime > 1 && __far() !== null`, 15000);
check("the volume of the last time is there", await ev(`Math.abs(__a.volume - 0.4) < 0.01`));
await ev(`document.getElementById("timer").click(); [...document.querySelectorAll("#boxb button")].pop().click()`);
let last = null, end = null;
for (let i = 0; i < 700; i++) { const s = await ev(`({ on: document.body.classList.contains("on"), ear: __far(), title: document.getElementById("title").textContent, id: document.getElementById("far").textContent })`); if (!s.on) { end = last; break; } if (s.ear !== null && s.id) last = s; await sleep(60); }
check(`«to the end of this song»: it stopped at ${end && end.ear.toFixed(1)} s of ${LONG}`, end && end.ear > LONG - 1.2 && end.ear <= LONG + 0.3, end);

// the host at the microphone
await tell("page {\"schedule\": \"Day and night\", \"contact\": \"radio@example.org\"}");
check("a schedule and a contact: the station has a proper About", await waitFor(`!document.getElementById("who").hidden && document.getElementById("hours").textContent === "Day and night" && document.getElementById("reach").href === "mailto:radio@example.org"`, 5000));
await tell("over Anna 5");
check("who speaks over a song's beginning: said while he speaks, the song keeps its name", await waitFor(`document.getElementById("line").textContent === "Anna at the microphone" && !/Anna/.test(document.getElementById("title").textContent)`, (LONG + 9) * 1000), await text("line"));
check("  and gone after him", await waitFor(`!/microphone/.test(document.getElementById("line").textContent) && / · /.test(document.getElementById("line").textContent)`, 9000), await text("line"));
await tell("voice Anna 6");
check("a link between two songs: «Anna at the microphone»", await waitFor(`document.getElementById("title").textContent === "Anna at the microphone"`, (LONG + 8) * 1000), await text("title"));
check("  no heart and no hour for it in the list of songs", !/Anna/.test(await text("last")));
// HERESY 3575, the joint of the page and the host: while he speaks alone nothing of a song is claimed; over a song everything goes by the song, by the ear too
const face = () => ev(`({ on: document.body.classList.contains("on"), ear: __far(), title: document.getElementById("title").textContent, line: document.getElementById("line").textContent, far: document.getElementById("far").textContent, ring: !document.getElementById("ring").classList.contains("none"), heart: document.getElementById("heart").getAttribute("aria-disabled"), words: document.getElementById("wordsbox").hidden ? "" : document.getElementById("words").textContent, arc: parseFloat(document.getElementById("gone").style.strokeDasharray) / 100 * ${LONG} })`);
const alone = await face();
check("  alone: no ring, no length, no words, and the heart is grey", /^Anna at/.test(alone.title) && !alone.ring && alone.far === "" && alone.words === "" && alone.heart === "true" && !/microphone/.test(alone.line), alone);
await waitFor(`!/Anna/.test(document.getElementById("title").textContent)`, 12000);
await ev(`document.getElementById("play").click()`);
await waitFor(`__a.currentTime > 1 && __far() !== null`, 15000);
await tell("over Boris 7");
await waitFor(`document.getElementById("line").textContent === "Boris at the microphone"`, (LONG + 12) * 1000);
await waitFor(`document.getElementById("ring") && !document.getElementById("ring").classList.contains("none") && __far() > 1`, 5000);
const both_ = await face();
check(`over a song, heard: the ring says ${both_.arc?.toFixed(1)} s, the ear ${both_.ear?.toFixed(1)} s; the words and the heart are the song's`, both_.line === "Boris at the microphone" && !/Boris/.test(both_.title) && both_.ring && Math.abs(both_.arc - both_.ear) < 0.6 && both_.words.startsWith("The words of " + both_.title) && both_.heart === "false", both_);
await tell(`page {"words": false}`);
await waitFor(`document.getElementById("wordsbox").hidden`, 4000);
const shut_ = await face();
check("  the owner closes the words while he speaks: they are gone, he and the ring go on", shut_.words === "" && shut_.line === "Boris at the microphone" && shut_.title === both_.title && shut_.ring && Math.abs(shut_.arc - shut_.ear) < 0.6, shut_);
check("  and closed at their addresses too", (await ev(`fetch("/rock/now.json").then((r) => r.json()).then((j) => [j.now.words, j.now.host, j.last.some((x) => x.words)])`)).join() === ",Boris,false");
check("  he falls silent when his seconds are over, not before", await waitFor(`!/microphone/.test(document.getElementById("line").textContent)`, 9000) && (await ev(`__far()`)) > 6.4, await face());
await tell(`page {"words": true}`);
await tell("voice Boris 6");
await waitFor(`document.getElementById("title").textContent === "Boris at the microphone"`, (LONG + 8) * 1000);
await ev(`document.getElementById("timer").click(); [...document.querySelectorAll("#boxb button")].pop().click()`);
let lastly = null, stopped = null;
for (let i = 0; i < 900; i++) { const s = await face(); if (!s.on) { stopped = lastly; break; } if (s.ear !== null && s.ring) lastly = Object.assign(s, { ear: s.ear < 1 && s.arc > LONG - 1 ? LONG + s.ear : s.ear }); await sleep(60); }
check(`  «to the end of this song», chosen while he speaks alone: the song after him is heard whole, it stopped at ${stopped?.ear?.toFixed(1)} s of ${LONG}`, stopped && stopped.ear > LONG - 1.2 && stopped.ear <= LONG + 0.3, stopped);

// how many listen
check("how many listen, as the owner lets it be told", await waitFor(`!document.getElementById("count").hidden`, 30000));
await tell("page {\"count\": \"three\"}");
check("  fewer than three: nothing", await waitFor(`document.getElementById("count").hidden`, 30000) && (await ev(`fetch("/rock/now.json").then((r) => r.json()).then((j) => j.listeners)`)) === null);

// a long name, on every phone; and a name in a script of the other direction
await size(390, 844); await send("Emulation.setTouchEmulationEnabled", { enabled: true }); await go("/rock"); await sleep(600);
const tall = [];
for (const [w, h] of [[390, 844], [375, 667], [360, 640], [844, 390], [667, 375]]) {
  await size(w, h);
  for (const s of ["Iron morning", "Ой, то не вечер, то не вечер, мне малым-мало спалось ночью", "Rain on the windows of the northern line tonight again, love", "Donaudampfschifffahrtsgesellschaft und die Lieder der Nacht"]) {
    await tell(`page {"name": "A station"}`);
    const o = await ev(`(() => { const e = document.getElementById("title"); e.textContent = ${JSON.stringify(s)}; e.parentNode.classList.toggle("long", e.textContent.length > 26); dispatchEvent(new Event("resize")); return [Math.round(document.getElementById("tools").getBoundingClientRect().bottom + scrollY), innerHeight, document.querySelector(".cover").offsetWidth, document.documentElement.scrollWidth - innerWidth]; })()`);
    if (o[0] > o[1] || o[2] < 104 || o[3] > 0) tall.push([w, h, s.slice(0, 20), o]);
  }
}
check("a phone, standing or lying, and a name of sixty letters: the cover gives way, every button stays above the fold", !tall.length, tall);
await send("Emulation.setTouchEmulationEnabled", { enabled: false });
const mark = async (words, last) => ev(`(() => { const e = document.getElementById("title"); e.textContent = ${JSON.stringify(words)}; const at = (i) => { const r = document.createRange(); r.setStart(e.firstChild, i); r.setEnd(e.firstChild, i + 1); return r.getBoundingClientRect(); }; return [at(${last}).left < at(0).left, Math.abs(Math.min(at(${last}).left, at(0).left) - e.getBoundingClientRect().left)]; })()`);
const he = await mark("שלום, עולם!", 10);
// HERESY 3578: a song's words read the way most of its letters do (Viktor's Valkyrie opens on one Hebrew letter and is Russian to the end)
{ const src = await (await fetch(BASE + "/page.js")).text(), way = new Function(src.match(/function way\(s\) \{.*\}/)[0] + "; return way;")();
  const cases = [["\u05d4ooooo\nДуши́ моей в шатёр, сама невинность притекла́.", "ltr"], ["\u05e9\u05dc\u05d5\u05dd \u05e2\u05dc\u05d9\u05db\u05dd\nOh, my love", "rtl"], ["Shalom \u05e9\u05dc\u05d5\u05dd, my friend", "ltr"], ["", "ltr"], ["♪ 123", "ltr"]];
  check("words with a foreign letter in front read as the song does", cases.every(([s, w]) => way(s) === w), cases.map(([s]) => way(s))); }
check("a Hebrew name on an English page: its mark stands at its own end, the name where the page's lines begin", he[0] && he[1] < 3, he);

// our words do not come, or no script runs at all
await send("Network.setBlockedURLs", { urls: ["*/words.json"] });
await send("Page.navigate", { url: BASE + "/rock" }); await waitFor(`document.readyState === "complete" && !!document.querySelector("#nocover svg")`, 8000);
check("our words do not come: the station's name, the song's place and every button are named all the same, a picture stands there", await ev(`document.getElementById("station").textContent === "A station" && document.getElementById("title").textContent === "Rock" && document.getElementById("play").getAttribute("aria-label") === "Listen" && [...document.querySelectorAll("#tools button span")].every((x) => x.textContent.trim())`), [await text("station"), await text("title")]);
const nowhere = []; on((d) => { if (d.method === "Network.requestWillBeSent" && /\/(null|undefined)\//.test(d.params.request.url)) nowhere.push(d.params.request.url); });
await ev(`document.getElementById("play").click()`);
check("  and the round button plays", await waitFor(`!!window.__a && __a.currentTime > 1`, 12000) && !nowhere.length, nowhere);
await send("Network.setBlockedURLs", { urls: [] });
check("  they come after all: the page is whole, the sound goes on", await waitFor(`/ · /.test(document.getElementById("line").textContent) && document.body.classList.contains("on") && __a.currentTime > 2`, 15000), await text("line"));
await send("Emulation.setScriptExecutionDisabled", { value: true }); await speak("ru-RU");
await send("Page.navigate", { url: BASE + "/rock" }); await sleep(1500);
const bare = await send("Runtime.evaluate", { expression: `[document.querySelector("noscript audio") && document.querySelector("noscript audio").getAttribute("src"), document.querySelector("noscript").textContent, document.documentElement.lang, getComputedStyle(document.getElementById("tools")).display]`, returnByValue: true });
const bv = (bare.result && bare.result.result || bare.result || {}).value || [];
check("no script at all: a plain player, its true address, in the reader's language", bv[0] === "/rock/live.mp3" && /Без него слушайте здесь/.test(bv[1]) && bv[1].includes("/rock/listen.m3u") && bv[2] === "ru" && bv[3] === "none", bv);
await send("Emulation.setScriptExecutionDisabled", { value: false });

// the net goes and comes back: a phone in a train
await size(390, 844); await send("Emulation.setTouchEmulationEnabled", { enabled: true }); await speak("ru-RU");
await go("/rock");
const fold = async () => ev(`[Math.round(document.getElementById("tools").getBoundingClientRect().bottom), innerHeight, document.documentElement.scrollWidth - innerWidth, document.getElementById("vol").offsetWidth]`);
await sleep(800);
let f = await fold(); check("a phone: everything needed is above the fold, nothing past its side, no volume of ours", f[0] <= f[1] && f[2] <= 0 && f[3] === 0, f);
await size(375, 667); await sleep(300); f = await fold(); check("  a small one too", f[0] <= f[1] && f[2] <= 0, f);
await size(390, 844);
await ev(`document.getElementById("play").click()`);
await waitFor(`__a.currentTime > 2`, 15000);
await send("Network.emulateNetworkConditions", { offline: true, latency: 0, downloadThroughput: -1, uploadThroughput: -1 });
await tell("cut");
check("the net is gone: after what lies in the buffer the page says so and goes on trying", await waitFor(`/Связь прервалась/.test(document.getElementById("say").textContent)`, 25000), await text("say"));
await sleep(3000);
await send("Network.emulateNetworkConditions", { offline: false, latency: 60, downloadThroughput: 400000, uploadThroughput: 100000 });
const t0 = Date.now();
check("  it is back: the music returns by itself", await waitFor(`!__a.paused && __a.currentTime > 1 && __a.currentTime < 60 && !document.body.classList.contains("wait")`, 20000));
console.log(`        ${((Date.now() - t0) / 1000).toFixed(1)} s after the net`);
await sleep(2500);
let ok = false; for (let i = 0; i < 60 && !ok; i++) { const s = await said_(); ok = s.ear !== null && s.ear > 1 && s.words && Math.abs(s.page - s.ear) < 0.7; await sleep(300); }
check("  and the ring is true again", ok, await said_());
await tell("dark 4");
check("the station begun anew: the page finds it by itself, the ring true", await waitFor(`!document.body.classList.contains("wait") && __a.currentTime > 2 && __a.currentTime < 30`, 40000) && await (async () => { for (let i = 0; i < 80; i++) { const s = await said_(); if (s.ear !== null && s.ear > 1 && s.words && Math.abs(s.page - s.ear) < 0.7) return true; await sleep(300); } return false; })(), await said_());
await ev(`document.getElementById("share").click()`); await sleep(400);
await ev(`document.getElementById("other").click()`);
check("another player: the address stands there whole, .m3u and .pls beside it", await ev(`document.querySelector("#boxb code").textContent === location.origin + "/rock/live.mp3" && [...document.querySelectorAll("#boxb a")].map((a) => a.getAttribute("href")).join() === "/rock/listen.m3u,/rock/listen.pls"`));
await key("Escape", "Escape"); await sleep(200);
check("  Escape shuts the sheet", !(await ev(`document.getElementById("box").open`)));
await ev(`document.getElementById("play").click()`);

// every language, and the one that is written from the right
await send("Emulation.setTouchEmulationEnabled", { enabled: false });
await size(1280, 800);
const wide = [];
for (const l of ["en", "ru", "uk", "be", "el", "es", "it", "fr", "pt", "de", "ja", "zh", "he"]) {
  await speak(l); await go("/hall"); await waitFor(`document.getElementById("line").textContent.length > 0`, 8000);
  for (const w of [1280, 360]) { await size(w, 800); await sleep(120); const o = await ev(`[document.documentElement.scrollWidth - innerWidth, [...document.querySelectorAll("#tools button span, #timer span")].filter((e) => !e.textContent.trim() && !e.parentElement.hidden).length, document.documentElement.dir]`); if (o[0] > 0 || o[1] || o[2] !== (l === "he" ? "rtl" : "ltr")) wide.push([l, w, o]); }
}
check("thirteen languages at 1280 and at 360: nothing past the side, no empty word, Hebrew from the right", !wide.length, wide);
await media("prefers-reduced-motion:reduce");
check("who asked his machine for less movement gets none", await ev(`getComputedStyle(document.getElementById("halo")).display === "none"`));
await speak("en-US"); await go("/hall");
check("an instrumental: no words, and its style all the same", await waitFor(`/lamp|Quiet/.test(document.getElementById("title").textContent) && document.getElementById("wordsbox").hidden && !document.getElementById("stylebox").hidden && !document.getElementById("sheets").hidden`, (LONG * 7) * 1000));
await ev(`document.getElementById("play").click()`); await waitFor(`__a.currentTime > 1`, 15000);
await waitFor(`document.body.classList.contains("waved") && parseFloat(document.getElementById("gone").style.strokeDasharray) > 5`, LONG * 5000);
{ const n = await ev(`(async () => { const c = document.getElementById("wave").getContext("2d"), was = c.clearRect; let k = 0; c.clearRect = function () { k++; return was.apply(this, arguments); }; await new Promise((r) => setTimeout(r, 3000)); delete c.clearRect; return k; })()`);
  check(`  with less movement the wave goes on by steps, it does not breathe (${n} drawings in three seconds)`, n > 0 && n <= 14, n); }
await ev(`document.getElementById("play").click()`);
check("no other address was asked, nothing was refused by the page's own policy, no error", hosts.size === 1 && !refused.length && !errors.length, [[...hosts], refused.slice(0, 2), errors.slice(0, 3)]);
await finish(failed ? 1 : 0);
