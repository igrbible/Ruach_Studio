// HERESY 3575: the Broadcaster's faults of the audit of 28.12.2026, in a real browser, against a station of its own (lab/test_radio_faults_3575.py --stay): node tools/check-radio-faults.mjs
// The room (a port another program holds, an emptied number, what did not sound, «Show me», a count that goes with the words) and the Librarian's headphones (a word about the
// rights where the refusal asks for it), whose script runs here on a bare page with a stand-in for the Studio's dialogs. Muted, no card.
import { spawn } from "node:child_process";
import { existsSync, readFileSync } from "node:fs";
import http from "node:http";
import net from "node:net";
import { createInterface } from "node:readline";
import { join } from "node:path";
import { B, G, R, ROOT, X, finish, guard, launchChrome, onCleanup, onReport, sleep } from "./cdp-common.mjs";
guard(300);
let passed = 0, failed = 0;
const check = (name, ok, detail) => { ok ? passed++ : failed++; console.log(`  ${ok ? G + "PASS" : R + "FAIL"}${X}  ${name}${!ok && detail !== undefined ? "  (" + JSON.stringify(detail) + ")" : ""}`); };
onReport(() => console.log(`\n${B}check-radio-faults${X}  ${failed ? R : G}${passed} passed, ${failed} failed${X}`));
const PY = process.env.RUACH_PY || [join(ROOT, ".venv/bin/python"), join(ROOT, ".venv/Scripts/python.exe")].find(existsSync) || "python3";
const held = await new Promise((ok) => { const s = net.createServer(); s.listen(0, "127.0.0.1", () => ok(s)); }), BUSY = held.address().port;
const room = await new Promise((ok) => { const s = net.createServer(); s.listen(0, "127.0.0.1", () => { const p = s.address().port; s.close(() => ok(p)); }); });
const kit = spawn(PY, [join(ROOT, "lab/test_radio_faults_3575.py"), "--stay", String(room), "--kit", ROOT], { stdio: ["pipe", "pipe", "inherit"], env: { ...process.env, CUDA_VISIBLE_DEVICES: "" } });
onCleanup(async () => { held.close(); kit.stdin.end(); for (let i = 0; i < 80 && kit.exitCode === null; i++) await sleep(100); });
const st = await new Promise((ok) => createInterface({ input: kit.stdout }).on("line", (l) => { try { const j = JSON.parse(l); if (j.room) ok(j); } catch { /* the lab's own words */ } }));
const api = async (r, body) => { const a = await fetch(st.room + "api/radio/" + r, body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : {}); return a.json(); };
const until = async (f, n = 60) => { for (let i = 0; i < n; i++) { if (await f()) return true; await sleep(200); } return false; };
const { send, ev, waitFor, errors } = await launchChrome("profile-radio-faults", ["--disable-audio-output"]);
await send("Page.enable"); await send("Runtime.enable");
await send("Emulation.setDeviceMetricsOverride", { width: 1920, height: 1080, deviceScaleFactor: 1, mobile: false });
await send("Page.navigate", { url: st.room + "?lang=en&theme=night" });
const tab = async (n) => { await waitFor(`document.querySelectorAll("#desk .tabs button").length === 5`, 15000); await ev(`document.querySelectorAll("#desk .tabs button")[${n}].click()`); await sleep(300); };
const input = (label) => `[...document.querySelectorAll("#desk label")].find((x) => x.textContent.startsWith(${JSON.stringify(label)})).querySelector("input")`;
const type = (label, v) => ev(`(() => { const e = ${input(label)}; e.focus(); e.value = ${JSON.stringify(v)}; e.dispatchEvent(new Event("input", { bubbles: true })); e.dispatchEvent(new Event("change", { bubbles: true })); e.blur(); return e.value; })()`);
const dlg = `(document.querySelector("#over .dlg") || { textContent: "" }).textContent`;

// ---- a port another program holds
await tab(3);
const was = (await api("station")).station.stream.port;
await type("Port", String(BUSY));
check("a port another program holds: said at once, and a free one offered", await waitFor(`${dlg}.includes("Port ${BUSY} is held by") && /Port \\d+ is free/.test(${dlg})`, 5000), await ev(dlg));
await ev(`document.querySelector("#over .btns .b").click()`); await sleep(300);
check("  left as it is: nothing saved, the field says what is so", (await api("station")).station.stream.port === was && await waitFor(`${input("Port")}.value === "${was}"`, 5000), await ev(`${input("Port")}.value`));
await type("Port", String(BUSY));
await waitFor(`!!document.querySelector("#over .dlg .b.p")`, 5000);
const take = +(await ev(dlg)).match(/Port (\d+) is free/)[1];
await ev(`document.querySelector("#over .dlg .b.p").click()`);
check(`  or the free one taken with one touch (${take})`, await until(async () => (await api("station")).station.stream.port === take));

// ---- a number taken out of its field
await type("Upload speed", "500");
check("500 Mbit/s: 2604 at once", await waitFor(`/Up to 2,604 listeners/.test(document.getElementById("desk").textContent)`, 5000));
await type("Upload speed", "");
check("  the number taken away: a hundred again", await waitFor(`/Up to 100 listeners/.test(document.getElementById("desk").textContent)`, 5000));
await tab(4);
await ev(`[...document.querySelectorAll("#desk details summary")].find((x) => x.textContent === "How often a song returns").click()`); await sleep(400);
const rule = (await api("channel?c=" + st.c)).channel, back = await type("The same title, minutes", "");
await type("Stand-ins", ""); await type("Airings of a new song", ""); await sleep(600);
const now = (await api("channel?c=" + st.c)).channel;
check("an emptied field is no number: what stood there comes back, nothing is saved", back === String(rule.rules.title_gap_min) && JSON.stringify([now.rules, now.new, now.reserve]) === JSON.stringify([rule.rules, rule.new, rule.reserve]), [back, now.rules]);
await type("The same title, minutes", "99999");
check("  one past the end stands at the end, in the field and in the lab", (await ev(`${input("The same title, minutes")}.value`)) === "1440" && await until(async () => (await api("channel?c=" + st.c)).channel.rules.title_gap_min === 1440));

// ---- what did not sound
await ev(`[...document.querySelectorAll("#desk details summary")].find((x) => x.textContent === "What sounded").click()`);
await waitFor(`document.querySelectorAll("#desk table.tab tr").length >= 7`, 5000);
const said = await ev(`[...document.querySelectorAll("#desk table.tab tr")].map((r) => r.querySelector(".dimx").textContent + "|" + r.lastElementChild.textContent)`);
check("a song that did not sound is not said to have been played to its end", JSON.stringify(said) === JSON.stringify(["it ended early|0:12", "it did not sound|0:00", "it may not go out any more|0:00", "its sound could not be read|0:00", "its file ended too early|0:00", "its file was not read in time|0:00", "played to its end|0:41"]), said);

// ---- «Show me» brings the place before the eye
await tab(3);
await ev(`[...document.querySelectorAll("#desk .b")].find((x) => x.textContent === "Be found").click()`);
await waitFor(`[...document.querySelectorAll("#over .b")].some((x) => x.textContent === "Show me")`, 15000);
await ev(`[...document.querySelectorAll("#over .b")].find((x) => x.textContent === "Show me").click()`); await sleep(500);
const at = await ev(`(() => { const e = document.getElementById("fold-server"), b = e.getBoundingClientRect(), d = document.querySelector("#desk .list").getBoundingClientRect(); return [e.parentNode.open, b.top >= d.top - 2 && b.bottom <= d.bottom + 2, document.activeElement === e || document.activeElement.outerHTML.slice(0, 80), document.querySelector("#over").childElementCount]; })()`);
check("«Show me»: the page of the server is open, in sight and under the hand", JSON.stringify(at) === "[true,true,true,0]", at);

// ---- a count that goes with the words
await tab(0);
await ev(`(() => { const e = ${input("Only songs whose Style")}; e.focus(); e.value = "psalm"; e.dispatchEvent(new Event("input", { bubbles: true })); })()`);
check("the words typed, not yet left: how many songs they leave", await waitFor(`/^With these words: 3 different songs$/.test(document.getElementById("leaves").textContent)`, 5000), await ev(`document.getElementById("leaves").textContent`));
check("  and nothing is saved by looking", !(await api("channel?c=" + st.c)).channel.sources.some((s) => (s.styles || []).length));
await ev(`(() => { const e = ${input("Only songs whose Style")}; e.value = ""; e.blur(); })()`);
await ev(`document.querySelector(".tile.add").click()`);
await waitFor(`!!document.querySelector("#start .step input[placeholder]") && document.querySelectorAll("#start .chip").length === 4 && !!document.querySelector("#start .count b")`, 8000);
const all_ = await ev(`document.querySelector("#start .count b").textContent`);
await ev(`(() => { const e = [...document.querySelectorAll("#start label.f input")][0]; e.focus(); e.value = "psalm"; e.dispatchEvent(new Event("input", { bubbles: true })); })()`);
check("a new channel: the same, and the field keeps the hand", await waitFor(`document.querySelector("#start .count b").textContent !== ${JSON.stringify(all_)} && document.activeElement === document.querySelector("#start label.f input")`, 5000), [all_, await ev(`document.querySelector("#start .count b").textContent`)]);
await ev(`[...document.querySelectorAll("#start .b")].find((x) => x.textContent === "Leave it").click()`);

// ---- a word about the rights beside every row that asks for it
await waitFor(`document.querySelectorAll("#desk .tabs button").length === 5 && document.getElementById("desk").offsetWidth > 0`, 8000);
await ev(`[...document.querySelectorAll("#desk .b")].find((x) => x.textContent === "Look through them").click()`);
await waitFor(`!!document.querySelector("#over input[type=search]")`, 8000);
await ev(`(() => { const e = document.querySelector("#over input[type=search]"); e.value = "song import"; e.dispatchEvent(new Event("input", { bubbles: true })); })()`);
check("a recording from the rest of the Library: «I have the right» stands in its row", await waitFor(`[...document.querySelectorAll("#over .song.no .b")].some((x) => x.textContent === "I have the right")`, 8000));
await ev(`[...document.querySelectorAll("#over .song .b")].find((x) => x.textContent === "I have the right").click()`);
await waitFor(`!!document.querySelector("#over .dlg:not(.wide) .b.p")`, 5000);
await ev(`document.querySelector("#over .dlg:not(.wide) .b.p").click()`);
check("  said: it may go next, in the same row", await waitFor(`[...document.querySelectorAll("#over .song:not(.no) .b")].some((x) => x.textContent === "Play it next")`, 5000));
await api("take", { name: "import", op: "rights", on: false });
await send("Input.dispatchKeyEvent", { type: "keyDown", key: "Escape", code: "Escape", windowsVirtualKeyCode: 27 });
check("  no error in the room", !errors.length, errors.slice(0, 3));

// ---- the Librarian's headphones: its own script against the same lab, by the road the Studio's page takes
const page = `<!doctype html><meta charset="utf-8"><div id="tabsSide"></div><div id="cards"></div><script>
window.asked = []; window.toasts = []; window.menus = [];
window.HeresyDialog = { confirm: (w) => { asked.push(w); return Promise.resolve(window.yes !== false); }, prompt: () => Promise.resolve(null) };
window.HeresyToast = (w, k) => toasts.push((k ? k + ": " : "") + w); window.HeresyMenu = { open: (x, y, rows) => menus.push(rows.map((r) => r.label)) };
window.HeresyIcons = { ui: () => "" };</script><script src="/b.js"></script>`;
const srv = http.createServer(async (q, a) => {
  if (q.url === "/") { a.setHeader("Content-Type", "text/html"); return a.end(page); }
  if (q.url === "/b.js") { a.setHeader("Content-Type", "text/javascript"); return a.end(readFileSync(join(ROOT, "build/tools/console/heresy-broadcaster.js"))); }
  if (!q.url.startsWith("/lab/radio/")) { a.statusCode = 404; return a.end(); }
  let b = ""; for await (const d of q) b += d;
  const r = await fetch(st.room + "api/radio/" + q.url.slice(11), { method: q.method, headers: { "Content-Type": "application/json" }, ...(b ? { body: b } : {}) });
  a.writeHead(r.status, { "Content-Type": "application/json" }); a.end(await r.text());
});
await new Promise((ok) => srv.listen(0, "127.0.0.1", ok)); onCleanup(() => { srv.closeAllConnections(); srv.close(); });
await send("Page.navigate", { url: `http://127.0.0.1:${srv.address().port}/` });
await waitFor(`!!window.HeresyBroadcaster && HeresyBroadcaster.state().channels.length === 1`, 10000);
const H = "HeresyBroadcaster", tip = (n) => ev(`(() => { const d = document.createElement("div"); d.innerHTML = ${H}.cardBtn({ name: "${n}" }); return d.firstChild.dataset.tip; })()`);
check("a take of ten seconds under a gem: not said to be on the air, and why", !(await ev(`${H}.has("tiny")`)) && /shorter than twenty/.test(await tip("tiny")), await tip("tiny"));
await ev(`window.yes = false; ${H}.click("import", document.body)`);
check("a recording brought in: the headphones ask for his word where the refusal wants it", await waitFor(`asked.length === 1 && /right to broadcast/.test(asked[0])`, 5000), await ev(`[asked, toasts]`));
await ev(`${H}.load()`); await sleep(800);
check("  no: it stays off, its card says why, and asks again at the next touch", !(await ev(`${H}.has("import")`)) && /say that you have the right/.test(await tip("import")), await tip("import"));
await ev(`window.yes = true; ${H}.click("import", document.body)`);
check("  yes: it is on the channel at once, no second search for the way", await waitFor(`asked.length === 2 && ${H}.has("import")`, 8000), await ev(`[asked.length, toasts]`));
check("  the lab has his word, and the song goes into the line", (await api("station")).station.rights.includes("import") && await until(async () => !(await api("takes")).no.import));
await ev(`${H}.click("import", document.body)`);
check("  another touch takes it off, with no question", await waitFor(`!${H}.has("import")`, 5000) && (await ev(`asked.length`)) === 2);
await api("take", { name: "import", op: "rights", on: false }); await ev(`${H}.load()`); await sleep(500);
await ev(`window.rows_ = ${H}.item(["import"]).items; rows_.find((r) => r.label === "Next on the air").action()`);
check("«Next on the air» asks the same, and it goes next", await waitFor(`asked.length === 3 && toasts.some((x) => /It plays next/.test(x))`, 8000) && (await api("plan?c=" + st.c)).items.some((i) => i.take === "import"), await ev(`[asked.length, toasts.slice(-3)]`));
check("no error there either", !errors.length, errors.slice(0, 3));
await finish(failed ? 1 : 0);
