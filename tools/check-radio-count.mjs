// HERESY 3583: the counter of visits on the listeners' page, in a real browser: a station of its own (lab/test_radio_kit.py) and beside it, on another port and over https, a counter
// of the test: its script follows the page's address and has track(), as Umami's own does. node tools/check-radio-count.mjs [a true Umami script to serve in its place]
// What is asked: the script comes, the view and the play arrive, another channel is counted once; and with the counter dead, slow or refused the sound and the page know nothing of it.
import { execFileSync, spawn } from "node:child_process";
import { existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import https from "node:https";
import { tmpdir } from "node:os";
import { createInterface } from "node:readline";
import { join } from "node:path";
import { B, G, R, ROOT, X, finish, guard, launchChrome, onCleanup, onReport, sleep } from "./cdp-common.mjs";
guard(300);
let passed = 0, failed = 0;
const check = (name, ok, detail) => { ok ? passed++ : failed++; console.log(`  ${ok ? G + "PASS" : R + "FAIL"}${X}  ${name}${!ok && detail !== undefined ? "  (" + JSON.stringify(detail) + ")" : ""}`); };
onReport(() => console.log(`\n${B}check-radio-count${X}  ${failed ? R : G}${passed} passed, ${failed} failed${X}`));
const PY = process.env.RUACH_PY || [join(ROOT, ".venv/bin/python"), join(ROOT, ".venv/Scripts/python.exe")].find(existsSync) || "python3";
const kit = spawn(PY, [join(ROOT, "lab/test_radio_kit.py"), join(ROOT, "build/tools/console/radio-public")], { stdio: ["pipe", "pipe", "inherit"], env: { ...process.env, CUDA_VISIBLE_DEVICES: "" } });
onCleanup(async () => { try { kit.stdin.write("end\n"); } catch { /* gone */ } await sleep(400); kit.kill(); });
const said = [], lines = createInterface({ input: kit.stdout });
lines.on("line", (l) => { try { said.push(JSON.parse(l)); } catch { /* no word of ours */ } });
const heard = async () => { for (let i = 0; i < 300 && !said.length; i++) await sleep(100); return said.shift(); };
const tell = async (w) => { kit.stdin.write(w + "\n"); return heard(); };
const st = await heard(), BASE = `http://127.0.0.1:${st.port}`;

// the counter
const work = mkdtempSync(join(tmpdir(), "radio-count-"));
onCleanup(() => rmSync(work, { recursive: true, force: true }));
execFileSync("openssl", ["req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1", "-nodes", "-days", "2", "-keyout", join(work, "k.pem"), "-out", join(work, "c.pem"), "-subj", "/CN=localhost", "-addext", "subjectAltName=DNS:localhost"], { stdio: "ignore" });
const OWN = `(() => { const s = document.currentScript, site = s.getAttribute("data-website-id"), to = s.src.split("/").slice(0, -1).join("/") + "/api/send"; let url = location.href;
  const send = (extra) => fetch(to, { method: "POST", keepalive: true, headers: { "Content-Type": "application/json" }, body: JSON.stringify({ type: "event", payload: { website: site, hostname: location.hostname, url, title: document.title, ...extra } }) }).catch(() => {});
  for (const k of ["pushState", "replaceState"]) { const was = history[k]; history[k] = (...a) => { const r = was.apply(history, a); const n = new URL(a[2], location.href).href; if (n !== url) { url = n; setTimeout(send, 300); } return r; }; }
  window.umami = { track: (name, data) => send({ name, data }) }; send(); })();`;
const SCRIPT = process.argv[2] ? readFileSync(process.argv[2], "utf8") : OWN;
const got = []; let how = "well", asked = 0;
const fake = https.createServer({ key: readFileSync(join(work, "k.pem")), cert: readFileSync(join(work, "c.pem")) }, (q, a) => {
  if (how === "slow") return;                                       // takes the request and never answers
  const cors = { "Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "*" };
  if (q.method === "OPTIONS") return a.writeHead(204, cors).end();
  if (q.method === "GET") { asked++; return a.writeHead(200, { "Content-Type": how === "broken" ? "text/html" : "text/javascript" }).end(how === "broken" ? "<h1>502</h1>" : how === "throws" ? "window.umami = { track: () => { throw new Error('mine'); } };" : how === "rejects" ? "window.umami = { track: () => Promise.reject(new Error('mine')) };" : SCRIPT); }
  let b = ""; q.on("data", (d) => { b += d; }); q.on("end", () => { try { got.push(JSON.parse(b).payload); } catch { got.push(b); } a.writeHead(200, { ...cors, "Content-Type": "application/json" }).end("{}"); });
});
await new Promise((ok) => fake.listen(0, "127.0.0.1", ok));
onCleanup(() => { fake.closeAllConnections(); fake.close(); });
const PORT = fake.address().port, SITE = "aedd91dd-0000-42c2-b61e-df4e75790000", COUNTER = { src: `https://localhost:${PORT}/bread.js`, set: { "data-website-id": SITE } };

const { send, ev, waitFor, errors, on } = await launchChrome("profile-radio-count", ["--disable-audio-output", "--autoplay-policy=no-user-gesture-required", "--ignore-certificate-errors"]);
const hosts = new Set(), refused = []; let dialogs = 0;
on((d) => { if (d.method === "Network.requestWillBeSent" && /^(http|ws)/.test(d.params.request.url)) hosts.add(new URL(d.params.request.url).host); if (d.method === "Log.entryAdded" && /Content Security|Refused/.test(d.params.entry.text)) refused.push(d.params.entry.text); if (d.method === "Page.javascriptDialogOpening") dialogs++; });
for (const x of ["Page", "Runtime", "Network", "Log"]) await send(x + ".enable");
await send("Page.addScriptToEvaluateOnNewDocument", { source: `(() => { const A = window.Audio; window.Audio = function () { return (window.__a = new A()); }; })()` });
const size = (w, h) => send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: 1, mobile: w < 500 });
const ua = await ev("navigator.userAgent"), speak = (l) => send("Emulation.setUserAgentOverride", { userAgent: ua, acceptLanguage: l });
const go = async (path) => { await send("Page.navigate", { url: BASE + path }); await waitFor(`document.readyState !== "loading" && document.getElementById("line").textContent.length > 0`, 10000); };
const press = (id) => ev(`document.getElementById("${id}").click()`);
const until = async (f, ms = 6000) => { for (let t = Date.now(); Date.now() - t < ms; await sleep(60)) if (f()) return true; return !!f(); };
const names = () => got.map((x) => (x.name ? x.name + (x.data && x.data.c ? " " + x.data.c : "") : "view " + new URL(x.url, BASE).pathname));
const shot = async (name) => { if (process.env.SHOTS) writeFileSync(join(process.env.SHOTS, name + ".png"), Buffer.from((await send("Page.captureScreenshot", { format: "png" })).result?.data ?? (await send("Page.captureScreenshot", { format: "png" })).data, "base64")); };

await size(1920, 1080); await speak("en-US");
await go("/rock"); await press("play"); await waitFor(`__a.currentTime > 1`, 12000); await press("play"); await sleep(500);
check("without a counter: no other address is asked, no line about one", hosts.size === 1 && !(await ev(`!!document.getElementById("counter") || !!document.getElementById("counted")`)), [...hosts]);

await tell("page " + JSON.stringify({ counter: COUNTER }));
await go("/rock");
check("the script comes, and the view of the page is counted once", await until(() => got.length > 0) && (await sleep(700), names().join() === "view /rock") && got[0].website === SITE && got[0].hostname === "127.0.0.1", got);
check("  the listener reads who counts", (await ev(`document.getElementById("counted").textContent.replace(/[\\u2068\\u2069]/g, "")`)) === "Visits are counted by localhost");
await press("play");
check("Play is counted, and it plays", await until(() => names().includes("radio-play rock")) && await waitFor(`__a.currentTime > 1`, 12000), names());
got.length = 0;
await ev(`document.querySelectorAll("#tabs button")[1].click()`);
await sleep(1500);
check("another channel: one view of its own address and one word of ours, whatever the order", names().sort().join() === "radio-channel hall,view /hall", names());
check("  the sound went over to it", await waitFor(`__a.currentSrc.includes("/hall/") && __a.currentTime > 1`, 12000));
got.length = 0;
await press("other"); await ev(`document.getElementById("box").close()`); await press("play");
await ev(`(() => { const a = document.getElementById("credit"); a.addEventListener("click", (e) => e.preventDefault()); a.click(); })()`);
check("Stop, another player, the way out to the Studio: a word for each", await until(() => got.length >= 3) && names().sort().join() === "radio-open-studio,radio-player hall,radio-stop hall", names());
got.length = 0;
await ev(`document.querySelectorAll("#tabs button")[0].click()`); await press("play");
await waitFor(`document.getElementById("heart").getAttribute("aria-disabled") === "false" && __a.currentTime > 10`, 40000);
await ev(`document.getElementById("heart").click()`);
check("a heart that was taken", await until(() => names().includes("radio-heart rock"), 3000) || (await sleep(9000), await press("heart"), await until(() => names().includes("radio-heart rock"), 3000)), [names(), await ev(`document.getElementById("say").textContent`)]);
const all = JSON.stringify(got), keys = new Set(got.flatMap((x) => Object.keys(x.data || {})));
check("  nothing of the listener goes with a word: the channel's name alone", keys.size <= 1 && (!keys.size || keys.has("c")) && !/word|token|w=/.test(all.replace(/"title":"[^"]*"/g, "")), all.slice(0, 300));
check("the page's policy refused nothing, two addresses were asked, no error", !refused.length && hosts.size === 2 && !errors.length, [refused.slice(0, 2), [...hosts], errors.slice(0, 3)]);
// RADIO.md says so: a page that is open keeps the counter it was opened with, and one opened after Clear has none
got.length = 0; await tell('page {"counter": null}');
const fresh = await (await fetch(BASE + "/rock")).text();
await ev(`document.querySelectorAll("#tabs button")[1].click()`);
check("taken away while a page is open: a new page has none, the open one counts until it is loaded anew", !fresh.includes('id="counter"') && await until(() => got.length >= 2) && names().sort().join() === "radio-channel hall,view /hall", names());
await tell("page " + JSON.stringify({ counter: COUNTER }));

// a counter in trouble
const calm = async (what) => {
  await go("/rock"); const t = Date.now(); await press("play");
  const ok = await waitFor(`document.body.classList.contains("on") && !!window.__a && __a.currentTime > 1.5`, 12000);
  await ev(`document.querySelectorAll("#tabs button")[1].click()`);
  const ok2 = await waitFor(`__a.currentSrc.includes("/hall/") && __a.currentTime > 1 && !document.body.classList.contains("wait")`, 12000);
  check(`${what}: it plays, the channels change, not a word about it (${((Date.now() - t) / 1000).toFixed(1)} s)`, ok && ok2 && !dialogs && !errors.length && !/\S/.test(await ev(`document.getElementById("say").textContent`)), [ok, ok2, dialogs, errors.slice(0, 2)]);
  errors.length = 0;
};
await send("Network.setCacheDisabled", { cacheDisabled: true });
for (const [x, w] of [["broken", "the counter's address gives a page of an error"], ["throws", "its script fails at every word"], ["rejects", "its answers fail"], ["slow", "it takes the request and never answers"]]) { how = x; await calm(w); }
fake.closeAllConnections(); how = "well";
await send("Network.setBlockedURLs", { urls: [`https://localhost:${PORT}/*`] }); await calm("a blocker stands in its way");
await send("Network.setBlockedURLs", { urls: [] });
await go("/rock"); await waitFor(`!!window.umami`, 6000); await press("play"); await waitFor(`__a.currentTime > 1`, 12000);
await new Promise((ok) => { fake.closeAllConnections(); fake.close(ok); }); const was = await ev(`__a.currentTime`); await sleep(2500);
check("it dies while one listens: the sound goes on", (await ev(`__a.currentTime`)) - was > 2 && !dialogs, (await ev(`__a.currentTime`)) - was);
await calm("and it is not there at all");

// what it looks like, and off again
const wide = [];
for (const l of ["en", "ru", "uk", "be", "el", "es", "it", "fr", "pt", "de", "ja", "zh", "he"]) {
  await speak(l); await go("/rock");
  for (const w of [1280, 360]) { await size(w, 800); await sleep(80); const o = await ev(`(() => { const e = document.getElementById("counted"); return [document.documentElement.scrollWidth - innerWidth, e.textContent.includes("localhost") && e.textContent !== "", e.getClientRects().length ? e.offsetHeight : 0]; })()`); if (o[0] > 0 || !o[1] || !o[2] || (l !== "en" && /Visits/.test(await ev(`document.getElementById("counted").textContent`)))) wide.push([l, w, o]); }
}
check("thirteen languages at 1280 and at 360: the line stands at the foot, nothing past the side", !wide.length, wide);
for (const [th, l] of [["night", "ru"], ["day", "he"]]) for (const [w, h] of [[1920, 1080], [390, 844]]) {
  await tell(`page ${JSON.stringify({ theme: th })}`); await speak(l); await size(w, h); await go("/rock"); await sleep(500);
  await ev(`document.getElementById("counted").scrollIntoView({ block: "end" })`); await sleep(200); await shot(`page-${th}-${w}`);
}
await tell("page {\"counter\": null}"); hosts.clear(); await speak("en-US"); await go("/rock"); await sleep(500);
check("taken away: no tag, no line, no other address", !(await ev(`!!document.getElementById("counter") || !!document.getElementById("counted")`)) && hosts.size === 1, [...hosts]);
await finish(failed ? 1 : 0);
