// HERESY 3566: the host's page of the Broadcaster's desk in a real browser, against a station with a false voice (never the owner's):
//     .venv/bin/python lab/test_radio_dj_stage.py --stay 7993 &   node tools/check-radio-host.mjs http://127.0.0.1:7993/
// With --no-card there: node tools/check-radio-host.mjs http://127.0.0.1:7993/ no-card. Muted; nothing plays to a sound card.
import { B, G, R, X, StopError, finish, guard, launchChrome, onReport, sleep } from "./cdp-common.mjs";
guard(240);
let passed = 0, failed = 0;
const check = (name, ok, detail) => { ok ? passed++ : failed++; console.log(`  ${ok ? G + "PASS" : R + "FAIL"}${X}  ${name}${!ok && detail !== undefined ? "  (" + (typeof detail === "string" ? detail : JSON.stringify(detail)) + ")" : ""}`); };
onReport(() => console.log(`\n${B}check-radio-host${X}  ${failed ? R : G}${passed} passed, ${failed} failed${X}`));
const BASE = process.argv[2], NOCARD = process.argv[3] === "no-card";
if (!BASE) throw new StopError("the address of a test room is wanted");
const api = async (r) => (await fetch(BASE + "api/radio/" + r)).json();
const A = (await api("state")).channels[0].id, dj = async () => (await api("channel?c=" + A)).channel.dj;
const until = async (f, n = 60) => { for (let i = 0; i < n; i++) { if (await f()) return true; await sleep(200); } return false; };
const { send, ev, waitFor, errors, on } = await launchChrome("profile-radio-host", ["--disable-audio-output", "--autoplay-policy=no-user-gesture-required"]);
const hosts = new Set();
on((d) => { if (d.method === "Network.requestWillBeSent" && /^http/.test(d.params.request.url)) hosts.add(new URL(d.params.request.url).host); });
await send("Page.enable"); await send("Runtime.enable"); await send("Network.enable");
const size = (w, h) => send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: 1, mobile: w < 500 });
const open = async (lang, theme) => { await send("Page.navigate", { url: BASE + "?lang=" + lang + "&theme=" + theme }); await waitFor(`document.querySelectorAll("#desk .tabs button").length === 5`, 15000); await ev(`document.querySelectorAll("#desk .tabs button")[1].click()`); return waitFor(`document.querySelectorAll("#desk .chip").length > 5`, 10000); };
const click = (words, where = "#desk") => ev(`(() => { const b = [...document.querySelectorAll(${JSON.stringify(where + " button")})].find((x) => (x.getAttribute("aria-label") || x.textContent).startsWith(${JSON.stringify(words)})); if (b) b.click(); return !!b; })()`);
await size(1920, 1080);
check("the desk has a page for the host", await open("en", "night"));
if (NOCARD) {
  check("no card and no memory: the switch is grey and the reason stands under it, before anything was pressed", await ev(`document.querySelector("#desk .sw").disabled && /neither a graphics card/.test(document.querySelector("#desk .trouble").textContent)`));
  check("  Hear him is grey too, with the same words", await ev(`(() => { const b = [...document.querySelectorAll("#desk .b")].find((x) => x.textContent === "Hear him"); return b.disabled && /graphics card/.test(b.title); })()`));
  await finish(failed ? 1 : 0);
}
check("  the switch is on, his name in its place", await ev(`document.querySelector("#desk .sw").getAttribute("aria-checked") === "true" && document.querySelector("#desk input[type=text]").value.length > 1`));
check("his words stand in the queue, between the songs, with who speaks", await waitFor(`[...document.querySelectorAll("#line .q.sp")].some((q) => / at the microphone$/.test(q.querySelector(".nm").textContent) && q.querySelector(".wy").textContent.length > 4)`, 60000));
check("  they cannot be dragged nor put elsewhere", await ev(`[...document.querySelectorAll("#line .q.sp")].filter((q) => /microphone/.test(q.textContent)).every((q) => !q.querySelector(".grip") && !q.querySelector('[aria-label="Play it next"]'))`));
check("under his character stands who follows it: here no writer is at hand", await ev(`/^Only a writer follows it, and none is at hand now/.test([...document.querySelectorAll("#desk p.sm")].map((p) => p.textContent).find((x) => /follows it/.test(x)) || "")`));
await click("Often");
check("how often: one touch, kept by the lab", await until(async () => (await dj()).often === "often"));
await waitFor(`[...document.querySelectorAll("#desk .chip")].find((x) => x.textContent === "Often").getAttribute("aria-pressed") === "true"`, 5000);
await click("Two or three");
await click("the hour");
check("what he may talk about: a tick taken off", await until(async () => !(await dj()).about.includes("hour")));
await waitFor(`[...document.querySelectorAll("#desk .chip")].find((x) => x.textContent === "the hour").getAttribute("aria-pressed") === "false"`, 5000); await click("the hour");
check("  and put on again", await until(async () => (await dj()).about.includes("hour")));
await sleep(700); await click("His voice");
check("his voice is chosen from a list over the page: the Studio's own voices alone", await waitFor(`document.querySelectorAll(".pop button").length === 12 && ![...document.querySelectorAll(".pop button")].some((b) => /Mine/.test(b.textContent))`, 4000));
await send("Input.dispatchKeyEvent", { type: "keyDown", key: "Escape", code: "Escape", windowsVirtualKeyCode: 27 }); await sleep(200);
await ev(`[...document.querySelectorAll("#desk .sw")][1].click()`);
await until(async () => (await dj()).own_voice === true); await waitFor(`document.querySelectorAll("#desk .sw")[1].getAttribute("aria-checked") === "true"`, 5000); await click("His voice");
check("  one's own after his word", await waitFor(`document.querySelectorAll(".pop button").length === 13`, 4000));
await send("Input.dispatchKeyEvent", { type: "keyDown", key: "Escape", code: "Escape", windowsVirtualKeyCode: 27 }); await sleep(200);
await ev(`[...document.querySelectorAll("#desk .sw")][1].click()`); await until(async () => (await dj()).own_voice === false); await sleep(900);
await click("Hear him");
check("Hear him: made, and it can be played, for this ear alone", await waitFor(`[...document.querySelectorAll("#desk .b")].some((b) => b.textContent === "Play")`, 40000));
await click("Play");
check("  it plays", await waitFor(`[...document.querySelectorAll("#desk .b")].some((b) => b.textContent === "Stop")`, 20000));
await click("Stop");
await ev(`document.querySelectorAll("#desk summary")[0].click()`);
check("What he said: a list with a way to strike each", await waitFor(`document.querySelectorAll('#desk [aria-label="Never say this again"]').length > 0`, 5000));
const first = await ev(`(() => { const b = document.querySelectorAll('#desk [aria-label="Never say this again"]'), r = b[0].closest("tr"), t = r.querySelector("[dir=auto]").textContent; b[0].click(); return t; })()`);
check("  struck: out of the queue, and it says so", await until(async () => (await api("dj?c=" + A)).said.some((r) => r.text === first && r.state === "struck") && !(await api("plan?c=" + A)).items.some((i) => i.text === first)), first);
const ids = async () => (await api("plan?c=" + A)).items.filter((i) => i.kind === "voice").map((i) => i.id), was = await ids();
await ev(`(() => { const i = document.querySelector("#desk input[type=text]"); i.focus(); i.value = "Ada"; i.dispatchEvent(new Event("change", { bubbles: true })); i.blur(); })()`);
check("another name: no word of the old host stays in the queue", was.length > 0 && await until(async () => (await dj()).name === "Ada" && !(await ids()).some((i) => was.includes(i))), was);
check("  and he is there again under the new one", await until(async () => (await api("plan?c=" + A)).items.some((i) => i.kind === "voice" && i.title === "Ada"), 150));
// HERESY 3581: two languages, by turns
await sleep(700); await click("A second language, by turns");
check("a second language is chosen from a list without the first", await waitFor(`document.querySelectorAll(".pop button").length === 13`, 4000));      // twelve, and None
await ev(`[...document.querySelectorAll(".pop button")].find((b) => /Français/.test(b.textContent)).click()`);
check("  the lab keeps it; his name and his voice in it stand under it", await until(async () => (await dj()).also === "fr") && await waitFor(`!![...document.querySelectorAll("#desk .b")].find((b) => /^His voice in it/.test(b.getAttribute("aria-label") || "") && /French/.test(b.getAttribute("aria-label")))`, 6000));
await sleep(700); await click("A second language, by turns"); await waitFor(`document.querySelectorAll(".pop button").length === 13`, 4000); await ev(`document.querySelector(".pop button").click()`);
check("  None: one language again, and the two fields are gone", await until(async () => (await dj()).also === "") && await waitFor(`![...document.querySelectorAll("#desk .b")].some((b) => /^His voice in it/.test(b.getAttribute("aria-label") || ""))`, 6000));
await ev(`document.querySelectorAll("#desk summary")[1].click()`);
check("who writes, where he reads: three writers, a list of cards", await waitFor(`[...document.querySelectorAll("#desk .chip")].filter((b) => /writer|Phrases/.test(b.textContent)).length === 3`, 5000));
for (const [lang, theme, w, h] of [["ru", "day", 1280, 800], ["he", "night", 1280, 800], ["de", "day", 1366, 768], ["ja", "night", 390, 844], ["el", "day", 390, 844]]) {
  await size(w, h); await open(lang, theme); await sleep(300);
  const o = await ev(`(() => { const d = document.querySelector("#desk"); return [document.scrollingElement.scrollWidth - innerWidth, [...d.querySelectorAll("button, .row, .f, p")].filter((e) => e.scrollWidth > e.clientWidth + 2 && getComputedStyle(e).display !== "inline").length, (d.textContent.match(/The host|He speaks|How often|What he/g) || []).length]; })()`);
  check(`${lang}, ${w}: nothing cut, nothing past the window, no English left`, o[0] <= 0 && o[1] === 0 && o[2] === 0, o);
}
check("no other site was asked, no error in the page", hosts.size === 1 && !errors.length, [[...hosts], errors.slice(0, 2)]);
await finish(failed ? 1 : 0);
