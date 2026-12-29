// HERESY 3557: the listeners' page says so when the station is no longer there, to one who only looks at it too: node tools/check-radio-gone.mjs
// A stand-in for the tower on a port of its own serves the page's own files; it goes, and comes back. Muted, no Studio wanted.
import http from "node:http";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { B, G, R, X, finish, guard, launchChrome, onReport, sleep } from "./cdp-common.mjs";
guard(120);
let passed = 0, failed = 0;
const check = (name, ok, detail) => { ok ? passed++ : failed++; console.log(`  ${ok ? G + "PASS" : R + "FAIL"}${X}  ${name}${!ok && detail !== undefined ? "  (" + JSON.stringify(detail) + ")" : ""}`); };
onReport(() => console.log(`\n${B}check-radio-gone${X}  ${failed ? R : G}${passed} passed, ${failed} failed${X}`));
const DIR = join(dirname(fileURLToPath(import.meta.url)), "../build/tools/console/radio-public");
const all = { station: { name: "A station", theme: "night" }, channels: [{ id: "rock", name: "Rock", line: "", colour: "amber", on: true }] };
const now = { channel: "rock", listeners: 0, now: { id: 1, kind: "song", title: "The song" }, last: [] };
const TYPES = { js: "text/javascript", css: "text/css", json: "application/json", html: "text/html", png: "image/png", woff2: "font/woff2" };
let lines = new Set(), asked = 0;
const serve = (q, a) => {
  const p = q.url.split("?")[0], j = (o) => { a.setHeader("Content-Type", "application/json"); a.end(JSON.stringify(o)); };
  if (p === "/channels.json") { asked++; return j(all); }
  if (p === "/rock/now.json") return j(now);
  if (p === "/events") {
    a.writeHead(200, { "Content-Type": "text/event-stream" });
    a.write(`event: word\ndata: "w"\n\nevent: now\ndata: ${JSON.stringify(now)}\n\n`);
    lines.add(a); q.on("close", () => lines.delete(a));
    return;
  }
  const f = p === "/" || p === "/rock" ? "index.html" : p.slice(1);
  try { if (!/^[\w.-]+$/.test(f)) throw 0; const b = readFileSync(join(DIR, f)); a.setHeader("Content-Type", TYPES[f.split(".").pop()] || "text/plain"); a.end(b); } catch { a.statusCode = 404; a.end(); }
};
let srv, port = 0;
const up = () => new Promise((ok) => { srv = http.createServer(serve); srv.listen(port, "127.0.0.1", () => { port = srv.address().port; ok(); }); });
const down = () => new Promise((ok) => { srv.close(ok); srv.closeAllConnections(); });
await up();
const { send, ev, waitFor } = await launchChrome("profile-radio-gone", ["--disable-audio-output"]);
await send("Page.enable"); await send("Runtime.enable");
await send("Page.navigate", { url: `http://127.0.0.1:${port}/rock` });
const said = () => ev(`document.getElementById("say").textContent`), OFF = "Nothing is on the air here now";
check("the page names the song", await waitFor(`document.getElementById("title").textContent === "The song"`, 10000));
check("  and says nothing else", (await said()) === "", await said());
await sleep(500);
const was = asked;
for (const a of lines) a.destroy();
await sleep(8000);
check("a line that breaks and comes back: the station is asked, nothing is said", asked > was && (await said()) === "", [asked - was, await said()]);
await down();
check("the station gone: said within fifteen seconds, with nobody listening", await waitFor(`document.getElementById("say").textContent === ${JSON.stringify(OFF)}`, 15000), await said());
await sleep(7000);
check("  and the words stay", (await said()) === OFF, await said());
await up();
check("the station back: the words go by themselves", await waitFor(`document.getElementById("say").textContent === ""`, 20000), await said());
await down();
await finish(failed ? 1 : 0);
