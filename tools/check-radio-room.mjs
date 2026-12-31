// HERESY 3519: the Broadcaster's room in a real browser, against a station of its own (never the owner's): node tools/check-radio-room.mjs http://127.0.0.1:PORT/
// The station must have at least two channels on the air (lab/test_radio_soak.py --keep leaves one, or a test Studio's). Muted; nothing plays to a sound card.
import { B, G, R, X, StopError, finish, guard, launchChrome, onReport, sleep } from "./cdp-common.mjs";
guard(480);
let passed = 0, failed = 0;
const check = (name, ok, detail) => { ok ? passed++ : failed++; console.log(`  ${ok ? G + "PASS" : R + "FAIL"}${X}  ${name}${!ok && detail !== undefined ? "  (" + (typeof detail === "string" ? detail : JSON.stringify(detail)) + ")" : ""}`); };
onReport(() => console.log(`\n${B}check-radio-room${X}  ${failed ? R : G}${passed} passed, ${failed} failed${X}`));
const BASE = process.argv[2];
if (!BASE) throw new StopError("the address of a test room is wanted");
const api = async (r, body) => { const a = await fetch(BASE + "api/radio/" + r, body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : {}); return { code: a.status, j: await a.json().catch(() => null) }; };
const st0 = (await api("state")).j, A = st0.channels[0].id, Z = st0.channels[1].id;
const { send, ev, waitFor, errors, on } = await launchChrome("profile-radio-room", ["--disable-audio-output", "--autoplay-policy=no-user-gesture-required"]);
const hosts = new Set(), refused = [];
on((d) => { if (d.method === "Network.requestWillBeSent" && /^http/.test(d.params.request.url)) hosts.add(new URL(d.params.request.url).host); if (d.method === "Log.entryAdded" && /Content Security|Refused/.test(d.params.entry.text)) refused.push(d.params.entry.text); });
await send("Page.enable"); await send("Runtime.enable"); await send("Network.enable"); await send("Log.enable");
const size = (w, h) => send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: 1, mobile: w < 500 });
await size(1920, 1080);
await send("Page.navigate", { url: BASE + "?lang=en&theme=night" });
check("the room opens and paints its channels", await waitFor(`document.querySelectorAll(".tile[role=tab]").length >= 2`, 15000));
await waitFor(`document.querySelectorAll("#line .q.up").length > 3`, 15000);
check("  the address drops the language and the light it came with, and keeps them", (await ev(`location.search + "|" + localStorage.getItem("radio.lang") + "|" + localStorage.getItem("radio.theme")`)) === "|en|night");
check("  no other host is asked, nothing is refused by its own policy", hosts.size === 1 && !refused.length, [[...hosts], refused.slice(0, 2)]);
const sw = await ev(`(() => { const e = document.scrollingElement; return [e.scrollWidth - innerWidth, e.scrollHeight - innerHeight]; })()`);
check("  1920: nothing past the window, the page itself does not scroll", sw[0] <= 0 && sw[1] <= 0, sw);
// what sounds
const now = (await api("state")).j.channels[0].now;
check("what is on the air is named, with the time it has left and its reason", (await ev(`document.querySelector(".now-t").textContent`)) === now.title && /^\d+:\d\d left\.$/.test(await ev(`document.getElementById("left").textContent`)), now.title);
check("  the needles move with the sound", await (async () => { const a = new Set(); for (let i = 0; i < 12; i++) { a.add(await ev(`[...document.querySelectorAll(".needle")].map((n) => n.style.transform).join()`)); await sleep(150); } return a.size > 6; })());
check("  the song's shape and the hand on it", await waitFor(`document.querySelector("#foot polygon") && parseFloat(document.getElementById("cur").style.left) >= 0`, 8000));
// the queue
const items = async () => (await api("plan?c=" + A)).j.items.filter((i) => i.kind !== "voice");      // the host's words (3566) come and go between the songs and have no grip
let was = (await items()).filter((i) => !i.soon);
const third = was[2];
await ev(`(() => { const r = document.querySelector('.q[data-id="${third.id}"]'); r.querySelector('.act[aria-label="Play it next"]').click(); return true; })()`);
check("Play it next brings a song to the head of what can still be moved", await (async () => { for (let i = 0; i < 30; i++) { const n = (await items()).filter((x) => !x.soon); if (n[0].id === third.id) return true; await sleep(200); } return false; })());
await waitFor(`(() => { const r = [...document.querySelectorAll("#line .q.up")].filter((x) => x.querySelector(".grip")); return r[0] && r[0].dataset.id === "${third.id}"; })()`, 6000);
// a drag by the grip, two rows down
const g = await ev(`(() => { const r = [...document.querySelectorAll("#line .q.up")].filter((x) => x.querySelector(".grip")), a = r[0].querySelector(".grip").getBoundingClientRect(), b = r[2].getBoundingClientRect(); return { x: a.left + a.width / 2, y: a.top + a.height / 2, to: b.bottom - 6, id: r[0].dataset.id }; })()`);
const mouse = (type, y, b) => send("Input.dispatchMouseEvent", { type, x: g.x, y, button: "left", buttons: b, clickCount: 1 });
await mouse("mousePressed", g.y, 1); for (let i = 1; i <= 8; i++) await mouse("mouseMoved", g.y + (g.to - g.y) * i / 8, 1); await mouse("mouseReleased", g.to, 0);
check("a song dragged by its grip lands two places lower", await (async () => { for (let i = 0; i < 30; i++) { const n = (await items()).filter((x) => !x.soon); if (n.findIndex((x) => x.id === g.id) === 2) return true; await sleep(200); } return JSON.stringify((await items()).slice(0, 5).map((x) => x.id)) === g.id; })());
const out = (await items()).filter((i) => !i.soon)[3];
await waitFor(`!!document.querySelector('.q[data-id="${out.id}"] .act[aria-label="Out of the line"]')`, 5000);
await ev(`document.querySelector('.q[data-id="${out.id}"] .act[aria-label="Out of the line"]').click()`);
check("  and one taken out is gone", await (async () => { for (let i = 0; i < 30; i++) { if (!(await items()).some((x) => x.id === out.id)) return true; await sleep(200); } return false; })());
// the desk
const tab = (n) => ev(`document.querySelectorAll("#desk .tabs button")[${n ? n + 1 : 0}].click()`);      // the Host stands second since 3566: its own check is check-radio-host.mjs
await tab(0);
await ev(`(() => { const i = document.querySelectorAll("#desk input[type=text]")[1]; i.focus(); i.value = "a line of the check"; i.dispatchEvent(new Event("change", { bubbles: true })); i.blur(); })()`);
check("Station: a field changed is kept by the lab", await (async () => { for (let i = 0; i < 20; i++) { if ((await api("channel?c=" + A)).j.channel.line === "a line of the check") return true; await sleep(200); } return false; })());
await tab(2);
await waitFor(`!!document.querySelector("#desk .looks")`, 4000);
await ev(`(() => { const u = document.querySelector('#desk input[type=url]'); u.value = "https://example.org/gift"; u.dispatchEvent(new Event("change", { bubbles: true })); })()`);
check("Page: where gifts go is asked twice", await waitFor(`/gift/.test((document.querySelector(".dlg") || {}).textContent || "")`, 5000));
check("  the window over the page holds the keyboard", await ev(`document.querySelector(".dlg").contains(document.activeElement)`));
await send("Input.dispatchKeyEvent", { type: "keyDown", key: "Escape", code: "Escape", windowsVirtualKeyCode: 27 }); await sleep(500);
check("  Escape closed it and the address is as it was", !(await ev(`!!document.querySelector(".dlg")`)) && (await api("station")).j.station.page.donate.url !== "https://example.org/gift");
// HERESY 3583: the counter of visits: the snippet pasted, refused in words, taken, on the listeners' page, and gone again
const paste = (w) => ev(`(() => { const e = document.getElementById("counter"); e.focus(); e.value = ${JSON.stringify(w)}; e.dispatchEvent(new Event("input", { bubbles: true })); [...document.querySelectorAll("#desk .b")].filter((b) => b.textContent === "Save").pop().click(); })()`);
const listeners = async () => { const s = (await api("state")).j; return (await fetch(s.tower.url + A)).text(); };
await paste("<script async src='https://www.googletagmanager.com/gtag/js?id=G-1'></script><script>gtag('config', 'G-1')</script>");
check("Page: a counter whose snippet carries code is refused, the words stand under the field and the snippet stays in it", await waitFor(`/code written into the page/.test((document.querySelector('#desk p[role="alert"]:not(:empty)') || {}).textContent || "") && /gtag/.test(document.getElementById("counter").value) && !document.getElementById("counter-is")`, 6000));
await paste('<script defer src="https://count.example.org/script.js" data-website-id="aedd91dd-0000-42c2-b61e-df4e75790000"></script>');
check("  a good one is on: whose it is, its address and number under the field, the field empty", await waitFor(`(() => { const e = document.getElementById("counter-is"); return !!e && /It is on: Umami/.test(e.textContent) && /count\.example\.org/.test(e.textContent) && /aedd91dd-0000/.test(e.textContent) && document.getElementById("counter").value === ""; })()`, 12000), await ev(`(document.getElementById("counter-is") || {}).textContent`));
check("  and it stands on the listeners' page", /<script id="counter" async src="https:\/\/count\.example\.org\/script\.js"/.test(await listeners()));
await ev(`[...document.querySelectorAll("#desk .b")].find((b) => b.textContent === "Clear").click()`);
check("  cleared: neither here nor there", await waitFor(`!document.getElementById("counter-is")`, 6000) && await (async () => { for (let i = 0; i < 30; i++) { if (!/id="counter"/.test(await listeners())) return true; await sleep(200); } return false; })());
await tab(3);
check("More: six folds, each opens", await ev(`(async () => { const n = document.querySelectorAll("#desk summary").length; for (let i = 0; i < n; i++) { document.querySelectorAll("#desk summary")[i].click(); await new Promise((r) => setTimeout(r, 500)); } return n === 6 && [...document.querySelectorAll("#desk details")].every((d) => d.open && d.querySelector(".in").textContent.length > 20); })()`));
await tab(0);
// the songs
// HERESY 3577: a song sought in the queue itself; what is not in it stands below and goes next by one touch
const seek = (w) => ev(`(() => { const i = document.getElementById("seek"); i.focus(); i.value = ${JSON.stringify(w)}; i.dispatchEvent(new Event("input", { bubbles: true })); return document.querySelectorAll("#line .q").length; })()`);
const inLine = await ev(`[...document.querySelectorAll("#line .q.up:not(.sp) .nm")].map((e) => e.textContent)`), rowsAll = await ev(`document.querySelectorAll("#line .q").length`);
await seek(inLine[inLine.length - 1]);
check("the queue's own search leaves the song that is sought, and no grip to drag it by", await ev(`[...document.querySelectorAll("#line .q.up .nm")].every((e) => e.textContent.toLowerCase().includes(${JSON.stringify(inLine[inLine.length - 1])}.toLowerCase())) && document.querySelectorAll("#line .q.up").length > 0 && !document.querySelector("#line .q.up .grip") && document.activeElement.id === "seek"`));
await seek("zzzz");
check("  no such song: it says so", await waitFor(`!!document.querySelector("#line .list .empty") && document.querySelector("#line .list .empty").textContent !== "…"`, 8000));
const free = (await api(`songs?c=${A}`)).j.rows.find((r) => !["no", "wait"].includes(r.class) && !r.kind.match(/jingle|interlude/) && !inLine.includes(r.title));
if (free) {
  await seek(free.title);
  check("  a song that is not in the queue answers below, and one touch puts it next", await waitFor(`[...document.querySelectorAll("#line .q:not(.up) .nm")].some((e) => e.textContent === ${JSON.stringify(free.title)})`, 8000)
    && await ev(`(() => { const r = [...document.querySelectorAll("#line .q:not(.up)")].find((e) => e.querySelector(".nm").textContent === ${JSON.stringify(free.title)}); r.querySelectorAll("button")[1].click(); return true; })()`)
    && await (async () => { for (let i = 0; i < 40; i++) { if ((await api(`plan?c=${A}`)).j.items.slice(0, 4).some((x) => x.take === free.take)) return true; await sleep(200); } return false; })(), free.title);
}
await ev(`document.getElementById("seek").dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true }))`); await sleep(200);
check("  Escape gives the whole queue back", await ev(`document.getElementById("seek").value === "" && document.querySelectorAll("#line .q").length >= ${rowsAll} - 2`));
await ev(`[...document.querySelectorAll("#line .lh .b")].find((b) => b.textContent === "Add a song").click()`);
check("the songs of the channel, each with its class", await waitFor(`document.querySelectorAll(".songs .song .wy").length > 3`, 8000));
await ev(`(() => { const i = document.querySelector(".dlg input[type=search]"); i.value = "zzzz"; i.dispatchEvent(new Event("input", { bubbles: true })); })()`);
check("  a search with no answer says so", await waitFor(`document.querySelectorAll(".songs .song").length === 0 && !!document.querySelector(".songs .empty")`, 3000));
await send("Input.dispatchKeyEvent", { type: "keyDown", key: "Escape", code: "Escape", windowsVirtualKeyCode: 27 }); await sleep(300);
// ears, a channel changed, the page closed
const already = (await api("state")).j.channels.map((c) => c.listeners);      // a test stand may have listeners of its own
await ev(`document.querySelector("#foot .pb").click()`);
check("Listen here plays the air itself", await waitFor(`(() => { const a = document.getElementById("ear"); return !a.paused && a.currentTime > 1.5; })()`, 15000));
await ev(`document.querySelectorAll(".tile[role=tab]")[1].click()`);
check("  another channel takes over the ear, the queue and the colour", await waitFor(`(() => { const a = document.getElementById("ear"); return a.src.includes("c=${Z}") && a.currentTime > 0.5 && document.querySelector(".tile.sel b").textContent === ${JSON.stringify(st0.channels[1].name)}; })()`, 15000));
check("  and nobody is counted as a listener for it", (await api("state")).j.channels.every((c, i) => c.listeners <= already[i]));
await ev(`document.querySelector("#foot .pb").click()`);
// the owner's ear before the air: heard here alone, the air silent here meanwhile when both share one output
const key = async (k, code) => { await send("Input.dispatchKeyEvent", { type: "keyDown", key: k, code: code || k, windowsVirtualKeyCode: { Enter: 13, Escape: 27, Backspace: 8, ArrowDown: 40, " ": 32 }[k] || 0, ...(k === "Enter" ? { text: "\r" } : {}) }); await send("Input.dispatchKeyEvent", { type: "keyUp", key: k, code: code || k }); };
const click = (words, where = "") => ev(`(() => { const b = [...document.querySelectorAll(${JSON.stringify(where + " button")})].find((x) => (x.getAttribute("aria-label") || x.textContent).startsWith(${JSON.stringify(words)})); if (b) b.click(); return !!b; })()`);
const taste = `document.getElementById("taste")`, ears = `document.getElementById("ear")`;
await ev(`document.querySelectorAll(".tile[role=tab]")[0].click()`);
await waitFor(`document.querySelectorAll("#line .q.up").length > 3 && document.querySelector(".tile.sel b").textContent === ${JSON.stringify(st0.channels[0].name)}`, 8000);
await ev(`document.querySelector("#foot .pb").click()`);
await waitFor(`${ears}.currentTime > 0.5`, 12000);
await click("Listen before the air", "#line");
check("a song of the queue is heard before the air, over the foot", await waitFor(`!${taste}.paused && ${taste}.currentTime > 0.5 && !!document.querySelector("#low .prehost.on .prewhat")`, 12000));
check("  one output for both: the air is silent here meanwhile", await waitFor(`${ears}.muted && !${ears}.paused`, 3000));
await waitFor(`document.querySelectorAll("#low .chip").length >= 4`, 15000);
await ev(`document.querySelector('#low [data-k="end"]').click()`);
check("  the end is one touch away", await waitFor(`${taste}.currentTime > 20`, 5000), await ev(`${taste}.currentTime`));
await ev(`${taste}.currentTime = RadioRoom.state().pre.look.cue_out + 1`);
await waitFor(`${taste}.paused`, 4000); await ev(`document.querySelector('#low [data-k="play"]').click()`);
check("  at its end it stops; Play begins it anew", await waitFor(`!${taste}.paused && ${taste}.currentTime > 0.3 && ${taste}.currentTime < 20`, 6000));
await click("Where it sounds", "#low");
check("  another output can be chosen, or it is said in words why not", await waitFor(`!!document.querySelector(".pop .say b")`, 4000));
await key("Escape"); await sleep(200);
await click("Enough", "#low");
check("  closed: the air is heard here again", await waitFor(`!${ears}.muted && !document.querySelector("#low .prehost.on")`, 3000));
await ev(`(() => { RadioRoom.state().st.me.key = false; [...document.querySelectorAll("#line button")].find((b) => (b.getAttribute("aria-label") || "").startsWith("Listen before the air")).click(); })()`);
check("  a guest of the house is asked for the key first", await waitFor(`!!document.querySelector(".dlg input.code")`, 3000));
await ev(`RadioRoom.state().st.me.key = true`); await key("Escape"); await sleep(200);
await ev(`document.querySelector("#foot .pb").click()`);
// the new songs that wait
let tray = (await api("tray?c=" + A)).j;
if (tray.rows.length >= 3) {
  const [r1, r2, r3] = tray.rows;
  await click("New songs", "#line");
  check("New songs: the first one plays by itself, its row is lit", await waitFor(`!${taste}.paused && ${taste}.src.includes("${r1.take}") && !!document.querySelector(".songs .song.on")`, 12000));
  await key("ArrowDown");
  check("  the arrow goes to the next", await waitFor(`${taste}.src.includes("${r2.take}")`, 5000));
  await ev(`document.querySelector('.dlg [data-k="no"]').focus()`);
  await key("Enter");
  check("  Enter on «Put it away» puts it away and approves nothing", await (async () => { for (let i = 0; i < 25; i++) { const t = (await api("tray?rejected=1&c=" + A)).j; if (t.rejected.some((x) => x.take === r2.take)) return t.rows.some((x) => x.take === r1.take) && t.rows.length === tray.rows.length - 1; await sleep(200); } return false; })());
  check("  and the one after it plays", await waitFor(`${taste}.src.includes("${r3.take}")`, 6000));
  await ev(`document.querySelector(".dlg .songs").focus()`); await key("Enter");
  check("  Enter over the list approves what is heard", await (async () => { for (let i = 0; i < 25; i++) { const t = (await api("tray?rejected=1&c=" + A)).j; if (t.rows.length === tray.rows.length - 2) return !t.rejected.some((x) => x.take === r3.take); await sleep(200); } return false; })());
  await key("Escape");
  check("  closed: nothing of it sounds on", await waitFor(`${taste}.paused && !document.querySelector(".dlg")`, 3000));
  await api("ear", { c: A, takes: [r2.take, r3.take], op: "back" });
} else console.log("  (fewer than three new songs wait here: the tray is not tried)");
// a word of the owner, the rest of the Library
const all = (await api("songs?c=" + A)).j.rows, lost = all.find((r) => r.why === "parent");
if (lost) {
  await click("Add a song", "#line"); await waitFor(`document.querySelectorAll(".songs .song").length > 3`, 8000);
  await click("not for the air", ".dlg"); await sleep(200);
  await click("I know who sings here", ".dlg .songs");
  check("a take whose source is gone: his word is asked twice, in plain words", await waitFor(`document.querySelectorAll(".dlg").length === 2 && /which may not be published/.test([...document.querySelectorAll(".dlg")].pop().textContent)`, 4000));
  await key("Escape"); await sleep(300);
  check("  Escape: nothing was said", !(await api("songs?c=" + A)).j.rows.find((r) => r.take === lost.take).vouched);
  await key("Escape"); await sleep(300);
}
// an interlude: cut by the Studio, or the owner is asked from where to where
const song = all.find((r) => r.class !== "no" && r.kind === "song" && r.seconds > 60);
await click("Add a song", "#line"); await waitFor(`document.querySelectorAll(".songs .song").length > 3`, 8000);
await ev(`(() => { const i = document.querySelector(".dlg input[type=search]"); i.value = ${JSON.stringify(song.title)}; i.dispatchEvent(new Event("input", { bubbles: true })); })()`); await sleep(900);
await click("More", ".dlg .songs"); await sleep(200); await click("Make an interlude of it", ".pop");
check("an interlude of a song: its piece plays, or the window asks for one", await waitFor(`!${taste}.paused && (/The piece/.test((document.querySelector(".prehost.on") || {}).textContent || "") || /for an interlude/.test([...document.querySelectorAll(".dlg h3")].pop().textContent))`, 25000));
await key("Escape"); await sleep(200); await key("Escape"); await sleep(200);
for (const r of (await api("songs?c=" + A)).j.rows.filter((r) => r.class === "interlude" && !all.some((x) => x.take === r.take && x.class === "interlude"))) await api("take", { name: r.take, op: "interlude", on: false, c: A });
// be found: what is ready, what to copy, where to write; nothing leaves by itself
await tab(2); await waitFor(`!!document.querySelector("#desk .looks")`, 4000);
await click("Be found", "#desk");
check("Be found: twelve things looked at, twelve lists, each with its own https form", await waitFor(`document.querySelectorAll(".found .ck").length === 12 && document.querySelectorAll(".found .reg a").length === 12 && [...document.querySelectorAll(".found .reg a")].every((a) => /^https:/.test(a.href) && a.target === "_blank" && /noopener/.test(a.rel))`, 12000));
await ev(`document.querySelectorAll(".found .reg")[1].querySelector("button").click()`);
check("  «I wrote to it» keeps the day", await (async () => { for (let i = 0; i < 20; i++) { if (/^\d{4}-\d\d-\d\d$/.test((await api("channel?c=" + A)).j.channel.registers.streema || "")) return true; await sleep(200); } return false; })());
await ev(`document.querySelectorAll(".found .reg")[1].querySelector("button").click()`);
check("  pressed again it is forgotten; no list was asked for anything", await (async () => { for (let i = 0; i < 20; i++) { if (!(await api("channel?c=" + A)).j.channel.registers.streema) return hosts.size === 1; await sleep(200); } return false; })(), [...hosts]);
await key("Escape"); await sleep(300);
// HERESY 3565: the page on one's phone, how many listen, the names of the songs
check("On my phone: grey with its reason while only this computer hears the radio, a QR code of the page's address otherwise", await ev(`(() => { const b = [...document.querySelectorAll("#desk .btns button")].find((x) => x.textContent === RadioRoom.t("On my phone")); if (!b) return false; if (b.disabled) return b.title.length > 20; b.click(); const q = document.querySelector(".dlg .qr svg"), u = document.querySelector(".dlg .adr code").textContent; return !!q && q.outerHTML.length > 800 && /\\/${A}$/.test(u); })()`));
await key("Escape"); await sleep(200);
check("  the code itself: three corners, its size by the length of the address", await ev(`(() => { const m = RadioQR.matrix("https://radio.example.org/rock"), eye = (r, c) => [0, 1, 2, 3, 4, 5, 6].map((i) => m[r + i].slice(c, c + 7).join("")).join(); return m.length === 29 && new Set([eye(0, 0), eye(0, 22), eye(22, 0)]).size === 1 && RadioQR.matrix("x".repeat(213)).length === 57 && RadioQR.svg("x".repeat(214)) === ""; })()`));
await click("Always", "#desk");
check("How many listen: always, as the owner likes", await (async () => { for (let i = 0; i < 20; i++) { if ((await api("station")).j.station.page.count === "always") return true; await sleep(200); } return false; })());
await click("From three up", "#desk"); await sleep(400);
const nameless = (await api("names?c=" + A)).j.rows;
if (nameless.length && nameless[0].names.length) {
  const r = nameless[0]; await waitFor(`[...document.querySelectorAll("#desk button")].some((b) => b.textContent === "Look at them")`, 6000);
  await click("Look at them", "#desk"); await waitFor(`!!document.querySelector(".dlg .song.call .chip")`, 6000);
  const uneven = [];
  for (const w of [1920, 1280, 390]) {
    await size(w, w === 390 ? 844 : 1080); await sleep(250);
    const at = await ev(`[...document.querySelectorAll(".dlg .song.call")].map((r) => { const b = [...r.lastElementChild.querySelectorAll(".ib")].map((x) => x.getBoundingClientRect()); return b.length === 2 && Math.abs(b[0].top - b[1].top) < 1 ? Math.round(b[0].left) : "broken"; })`);
    if (new Set(at).size !== 1 || at[0] === "broken") uneven.push([w, at]);
  }
  check("  the two buttons of a row stand side by side, in one column down the list, at 1920, 1280 and 390", !uneven.length, uneven);
  await size(1920, 1080);
  await ev(`document.querySelector(".dlg .song.call .chip").click()`);
  const named = async (w) => { for (let i = 0; i < 25; i++) { if (((await api("songs?c=" + A)).j.rows.find((x) => x.take === r.take) || {}).title === w) return true; await sleep(200); } return false; };
  check("The songs' names: one touch gives a song the name its own words have", await named(r.names[0].name), r);
  await click("Take it back", ".dlg");
  check("  and one takes it back", await named(r.title));
  await key("Escape"); await sleep(200);
} else console.log("  (no song goes out under a working name here: the names are not tried)");
// another station: off, and not on without its address
await ev(`[...document.querySelectorAll("#desk summary")].find((x) => /another station/.test(x.textContent)).click()`); await sleep(300);
await click("Send «", "#desk");
check("To another station: without an address it stays off and says what is missing", await waitFor(`/password come first/.test(document.getElementById("toasts").textContent)`, 5000) && !(await api("state")).j.channels[0].send.on);
await ev(`[...document.querySelectorAll("#desk summary")].find((x) => /another station/.test(x.textContent)).click()`);
// every language: nothing cut, nothing left in English that the catalog has
const langs = await ev(`Object.keys(RadioWords.langs)`);
const holes = await ev(`(() => { const out = []; for (const l of ${JSON.stringify(langs)}) { const t = RadioWords.table(l); for (const k in t) if (!t[k]) out.push(l + ":" + k); } return out; })()`);
check(`the words: ${langs.length} languages, no hole`, langs.length === 13 && !holes.length, holes.slice(0, 5));
for (const [w, h] of [[1920, 1080], [1366, 768], [390, 844]]) {
  await size(w, h); await sleep(300);
  const bad = [];
  for (const l of langs) {
    await ev(`RadioRoom.speak("${l}")`); await sleep(120);
    for (let i = 0; i < 4; i++) {
      await tab(i); await sleep(60);
      const v = await ev(`(() => { const e = document.scrollingElement, o = []; if (e.scrollWidth > innerWidth) o.push("wide " + (e.scrollWidth - innerWidth)); document.querySelectorAll(".b, .tabs button, .lamps button, .ib, .chip").forEach((b) => { const r = b.getBoundingClientRect(); if (r.width && (r.right > innerWidth + 1 || r.left < -1 || b.scrollWidth > b.clientWidth + 2)) o.push(b.textContent.slice(0, 30)); }); return o; })()`);
      if (v.length) bad.push(l + i + " " + v.slice(0, 2).join(","));
    }
  }
  check(`${w} × ${h}: in every language no button runs out or is cut, on any tab`, !bad.length, bad.slice(0, 6).join(" | "));
  const worse = [];
  for (const l of langs) {                                 // the two windows of this round: the new songs and Be found
    await ev(`RadioRoom.speak("${l}")`); await sleep(100); await tab(2); await sleep(80);
    for (const open of [`document.querySelector("#line .lh .b.p")`, `[...document.querySelectorAll("#desk .b.p")].find((b) => b.textContent === RadioRoom.t("Be found"))`]) {
      if (!(await ev(`(() => { const b = ${open}; if (b) b.click(); return !!b; })()`))) continue;
      await waitFor(`document.querySelectorAll(".dlg .ck, .dlg .song").length > 0`, 6000); await sleep(150);
      const v = await ev(`(() => { const d = document.querySelector(".dlg"), o = [], R = d.getBoundingClientRect(); d.querySelectorAll(".b, .ib, .chip").forEach((b) => { const r = b.getBoundingClientRect(); if (r.width && (r.right > R.right + 1 || r.left < R.left - 1 || b.scrollWidth > b.clientWidth + 1)) o.push((b.textContent || b.title).slice(0, 24)); }); d.querySelectorAll(".songs, .found").forEach((x) => { if (x.scrollWidth > x.clientWidth + 1) o.push("the list " + (x.scrollWidth - x.clientWidth)); }); return o; })()`);
      if (v.length) worse.push(l + " " + v.slice(0, 2).join(","));
      await key("Escape"); await sleep(120);
    }
  }
  check(`  the new songs and Be found too`, !worse.length, worse.slice(0, 6).join(" | "));
}
await ev(`RadioRoom.speak("en")`);
check("no script error", !errors.length, errors.slice(0, 3));
await send("Page.navigate", { url: "about:blank" }); await sleep(2500);
const end = (await api("state")).j.channels;
check("with the page closed the channels stay on the air", end.slice(0, 2).every((c) => c.up && c.now));
await finish(failed ? 1 : 0);
