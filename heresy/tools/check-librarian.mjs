// HERESY 3572 (the audit of 28.12.2026): the Librarian's undos, blind listening, words and column in a real browser, on the lab's own lab/collection.py (the
// takes and the page are the mock's; nothing of the owner's is read). Muted, its own profile:  node heresy/tools/check-librarian.mjs
// A-15 a workspace deleted with its takes, two of them spared: undone whole. A-16 Hide undone shows only what it hid. A-76 a pin comes back with its take.
// A-17 blind: the datasheet, the family tree, the ID and the compare window's marks. A-41, A-84, A-89 the words in Russian. A-82 «Play from the top» with
// nothing to play. A-85 a workspace that is there. A-86 the column's width by the arrows.
import { spawn } from "node:child_process";
import { join } from "node:path";
import { mkdirSync, rmSync, writeFileSync } from "node:fs";
import { B, G, R, ROOT, StopError, TMP, X, env, finish, guard, launchChrome, onCleanup, onReport, sleep, startMock, stopProcess } from "../../tools/cdp-common.mjs";
guard(400);
let passed = 0, failed = 0;
const check = (name, ok, detail) => { ok ? passed++ : failed++; console.log(`  ${ok ? G + "PASS" : R + "FAIL"}${X}  ${name}${!ok && detail !== undefined ? "  (" + (typeof detail === "string" ? detail : JSON.stringify(detail)).slice(0, 700) + ")" : ""}`); };
onReport(() => console.log(`\n${B}check-librarian${X}  ${failed ? R : G}${passed} passed, ${failed} failed${X}`));
const OWN = join(TMP, "check-librarian-" + process.pid), OUT = join(OWN, "outputs");
mkdirSync(OWN, { recursive: true });
onCleanup(() => rmSync(OWN, { recursive: true, force: true }));
const { base: BASE } = await startMock(OUT, ["--demo", "6"]);

// the lab's side: the real collection.py over the mock's takes, on a port of its own
const LAB = `
import json, sys, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import collection
KIT, OUT, CFG = Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[2]) / "user"
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def out(self, code, body):
        b = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b)))
        self.send_header("Access-Control-Allow-Origin", "*"); self.send_header("Access-Control-Allow-Headers", "*"); self.end_headers(); self.wfile.write(b)
    def do_OPTIONS(self): self.out(200, {})
    def do_GET(self):
        p = urllib.parse.urlparse(self.path).path
        self.out(200, collection.trash_list(KIT, CFG) if p == "/trash" else collection.catalog(OUT, CFG))
    def do_POST(self):
        d = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
        try:
            if self.path.startswith("/collection"): return self.out(200, collection.collection_post(CFG, OUT, d))
            if d.get("op") == "move": return self.out(200, collection.trash_move(KIT, OUT, d["names"], CFG))
            return self.out(200, collection.trash_restore(KIT, OUT, d["items"], CFG))
        except (ValueError, FileNotFoundError) as e:
            self.out(400, {"error": str(e)})
s = ThreadingHTTPServer(("127.0.0.1", 0), H)
print("PORT", s.server_port, flush=True)
s.serve_forever()
`;
writeFileSync(join(OWN, "standin.py"), LAB);
const lab = spawn("nice", ["-n", "15", "python3", join(OWN, "standin.py"), process.env.RUACH_LAB || join(ROOT, "lab"), OWN, OUT], { env, stdio: ["ignore", "pipe", "inherit"] });
onCleanup(() => stopProcess(lab));
const PORT = await new Promise((ok, no) => { let t = ""; lab.stdout.on("data", (d) => { t += d; const m = t.match(/PORT (\d+)/); if (m) ok(m[1]); }); lab.once("exit", () => no(new StopError("the lab's stand-in ended"))); });
const LABURL = `http://127.0.0.1:${PORT}`;
const post = async (body) => { const r = await fetch(LABURL + "/collection", { method: "POST", body: JSON.stringify(body) }), j = await r.json(); if (!r.ok) throw new Error(j.error); return j; };
const cat = async () => (await fetch(LABURL + "/catalog")).json();

const { send, ev, waitFor, click, errors } = await launchChrome("profile-librarian", ["--autoplay-policy=no-user-gesture-required"]);
await send("Page.enable"); await send("Runtime.enable");
await send("Emulation.setDeviceMetricsOverride", { width: 1920, height: 1080, deviceScaleFactor: 1, mobile: false });
await send("Page.addScriptToEvaluateOnNewDocument", { source: `(() => { const real = window.fetch; window.__posts = [];
  window.fetch = (u, o) => { const s = String(u && u.url || u), m = s.match(/^(?:https?:\\/\\/[^/]+)?\\/lab(\\/(?:catalog|collection|trash)(?:\\?.*)?)$/);
    if (!m || /diamonds|lora-notes/.test(s)) return real(u, o);
    if (o && o.method === "POST") window.__posts.push(JSON.parse(o.body));
    return real("${LABURL}" + m[1], o && o.method === "POST" ? { method: "POST", body: o.body } : {}); }; })();` });
const load = async (lang) => {
  await send("Page.navigate", { url: BASE + "props" });    // a small answer of the same origin: the settings first, then the page once
  await waitFor(`location.pathname === "/props" && document.readyState === "complete"`, 20000);
  await ev(`localStorage.setItem("yue2.lang", ${JSON.stringify(lang)}); ["playOn", "clickPlay", "playNew", "askScore", "askBusy"].forEach((k) => localStorage.setItem("yue2." + k, "off")); true`);
  await send("Page.navigate", { url: BASE });
  await waitFor(`location.pathname === "/" && document.readyState === "complete" && document.querySelectorAll("#libList .take").length >= 6 && window.HeresyCollection && HeresyCollection.loaded()`, 60000);
  await ev(`document.querySelector('.topbar [data-tab="collection"]').click()`);
  await waitFor(`!document.getElementById("view-collection").classList.contains("is-hidden") && document.querySelectorAll("#collGrid .coll-card").length >= 1`, 8000);
  await sleep(400);
};
const undo = async () => { const text = await ev(`(document.querySelector("#collUndo:not([hidden]) .coll-undo-text") || {}).textContent || ""`); await click("#collUndo button"); await sleep(900); return text; };
const said = () => ev(`[...document.querySelectorAll("#toasts .toast")].map((t) => t.textContent).join(" | ")`);
const hush = () => ev(`document.querySelectorAll("#toasts .toast").forEach((t) => t.remove()); true`);
const place = async (w) => { await ev(`(() => { const b = [...document.querySelectorAll("#collSide [data-place]")].find((x) => x.dataset.place === ${JSON.stringify(w)}); b.click(); return true; })()`); await sleep(350); };
const yes = async () => { for (let i = 0; i < 3; i++) { if (!(await waitFor(`!!document.querySelector(".hd-back.is-on:not(.is-leaving) .hd-yes")`, i ? 700 : 3000, 50))) return; await click(".hd-back.is-on:not(.is-leaving) .hd-yes"); await sleep(350); } };
const tick = (names) => ev(`${JSON.stringify(names)}.forEach((n) => document.querySelector('#collGrid input[data-sel="' + n + '"]').click()); true`);
const menuOf = async (name) => { await ev(`(() => { const c = document.querySelector('#collGrid .coll-card[data-name="${name}"]'), r = c.getBoundingClientRect(); c.dispatchEvent(new MouseEvent("contextmenu", { bubbles: true, cancelable: true, clientX: r.left + 20, clientY: r.top + 10 })); return true; })()`); await sleep(300); };
const byKey = (o) => Object.entries(o || {}).sort((x, y) => (x[0] < y[0] ? -1 : 1));
const marks = (d) => JSON.stringify([[...d.workspaces].sort(), byKey(d.ws_emoji), byKey(d.ws_notes), byKey(d.pins), d.albums, d.takes.map((t) => [t.name, [...t.workspaces].sort(), t.hidden, t.rating, t.fire, t.gem]).sort()]);

const T = (await cat()).takes.map((t) => t.name).sort(), [a, b, c, d, e] = T;
if (!e) throw new StopError("fewer than five takes in the mock's library");
await post({ op: "ws-create", workspace: "Mine", emoji: "\u{1F33F}" });
await post({ op: "ws-create", workspace: "Mine / Instrumental", emoji: "\u{1F525}" });
await post({ op: "ws-add", workspace: "Mine", names: [a, b, c] });
await post({ op: "ws-add", workspace: "Mine / Instrumental", names: [c] });
await post({ op: "ws-add", workspace: "Other", names: [a, b, d] });
await post({ op: "ws-note", workspace: "Mine", text: "Instrumental" });
await post({ op: "pin", place: "Mine", on: true, names: [b, a] });
await load("en");

// ---- A-16
await post({ op: "hide", names: [a] });
await ev(`HeresyCollection.reload()`); await sleep(500);
await place("Other");
await ev(`HeresyCollection.act({ op: "hide", names: ${JSON.stringify([a, b, d])} }, "Hidden from the lists (not deleted): 3")`); await sleep(500);
await undo();
let k = await cat();
check("A-16: Hide undone: the one hidden before stays hidden, the two come back", JSON.stringify(k.takes.filter((t) => t.hidden).map((t) => t.name)) === JSON.stringify([a]), k.takes.filter((t) => t.hidden).map((t) => t.name));
await post({ op: "show", names: [a] });
await ev(`HeresyCollection.reload()`); await sleep(400);

// ---- A-76
let was = marks(await cat());
await place("Mine");
await tick([b]); await click("#collWsOut"); await sleep(500); await yes(); await sleep(500);
const out = (await cat()).pins;
await undo();
check("A-76: a pinned take taken out and undone stands again pinned, in its order", !(out.Mine || []).includes(b) && marks(await cat()) === was, (await cat()).pins);

// ---- like and dislike of several: each take's own back
await post({ op: "marks", names: [a], rating: 1, fire: true });
await ev(`HeresyCollection.reload()`); await sleep(400);
was = marks(await cat());
await ev(`HeresyCollection.rateMany(${JSON.stringify([a, b])}, -1)`); await sleep(500);
const mid = marks(await cat());
await undo();
check("a dislike of two undone: the like and the 🔥 of the one, nothing on the other", mid !== was && marks(await cat()) === was && (await ev(`HeresyCollection.rating("${a}") + "|" + HeresyCollection.markOf("${a}", "fire") + "|" + HeresyCollection.rating("${b}")`)) === "1|true|0", await cat());

// ---- A-15: deleted with its takes, those of another workspace spared
await post({ op: "protect", names: [], on: true });
was = marks(await cat());
await place("Mine");
await ev(`(() => { const m = [...document.querySelectorAll("#collSide [data-ws-menu]")].find((x) => x.dataset.wsMenu === "Mine"); m.click(); return true; })()`); await sleep(300);
await ev(`[...document.querySelectorAll(".hm-menu .hm-item")].find((x) => /Delete/.test(x.textContent)).click()`); await sleep(400);
await ev(`(() => { document.querySelector('input[name="wsDel"][value="trash"]').click(); return document.getElementById("wsDelSpare").checked; })()`);
await click("#wsDelGo"); await sleep(1200);
const goneK = await cat();
const words = await undo();
let backK = await cat();
for (let i = 0; i < 40 && marks(backK) !== was; i++) { await sleep(200); backK = await cat(); }
check("A-15: the workspace deleted with its takes, two spared, then undone: every take, the section, the emoji, the note and the pins as they were", !goneK.workspaces.includes("Mine") && goneK.takes.length === T.length - 1 && marks(backK) === was,
  { gone: goneK.workspaces, words, n: goneK.takes.length, now: marks(backK), was });
await sleep(1200);
check("  its line counts one as one", /^1 take to the trash; “Mine” deleted/.test(words), words);
check("  and the place open before is open again", (await ev(`HeresyCollection.place()`)) === "Mine", await ev(`HeresyCollection.place()`));

// ---- A-85
await hush();
await ev(`HeresyCollection.act({ op: "ws-create", workspace: "Mine" }, "Workspace “Mine” made")`); await sleep(400);
check("A-85: making a workspace that is there says that it is", /There is a workspace “Mine” already/.test(await said()) && !/made/.test(await said()), await said());

// ---- A-86
const width = () => ev(`Math.round(parseFloat(getComputedStyle(document.querySelector(".coll-layout")).gridTemplateColumns))`);
await ev(`document.getElementById("collResizer").focus()`);
const ws = [await width()];
for (const key of ["ArrowRight", "ArrowRight", "ArrowLeft", "ArrowLeft"]) { await ev(`document.getElementById("collResizer").dispatchEvent(new KeyboardEvent("keydown", { key: "${key}", bubbles: true, cancelable: true }))`); await sleep(120); ws.push(await width()); }
check("A-86: the column's width goes by 16 px a key, and back where it was", ws[1] === ws[0] + 16 && ws[2] === ws[0] + 32 && ws[4] === ws[0], ws);
const rz = await ev(`(() => { const r = document.getElementById("collResizer").getBoundingClientRect(); return { x: r.x + r.width / 2, y: r.y + r.height * .7 }; })()`);
const mouse = (type, x, y, buttons) => send("Input.dispatchMouseEvent", { type, x, y, button: "left", buttons, clickCount: 1 });
await mouse("mousePressed", rz.x, rz.y, 1); await mouse("mouseMoved", rz.x + 1, rz.y, 1); await mouse("mouseReleased", rz.x + 1, rz.y, 0); await sleep(200);
check("  a drag of one pixel is one pixel", Math.abs((await width()) - ws[0]) <= 1, [ws[0], await width()]);

// ---- A-82
await post({ op: "playlist-add", names: [d, e], where: "last" });
await ev(`localStorage.setItem("yue2.plOnly", "gem"); true`);
await load("en"); await place("__playlist"); await hush();
await click("[data-pl-go]"); await sleep(400);
check("A-82: «Play from the top» with nothing to play says why, and what to choose", /Nothing here to play: no take has the mark “Play only” asks for \(A gem\)/.test(await said()), await said());
await ev(`localStorage.removeItem("yue2.plOnly"); true`);

// ---- A-17
await post({ op: "blind", workspace: "Other", on: true });
await load("en"); await place("Other"); await hush();
await ev(`HeresyCollection.datasheet("${a}")`); await sleep(400);
check("A-17: blind listening: the datasheet stays shut and says why", !(await ev(`!!document.querySelector(".ds-back")`)) && /Blind listening: what made this take stays hidden/.test(await said()), await said());
await hush(); await ev(`HeresyLineage.open("${a}")`); await sleep(400);
check("  so does the family tree", !(await ev(`!!document.querySelector(".ln-back")`)) && /Blind listening/.test(await said()), await said());
await hush(); await menuOf(a);
const greys = await ev(`(() => { const want = ["Datasheet", "Family tree…", "Take id", "Request"], seen = {}; const look = (m) => m.querySelectorAll(".hm-item").forEach((x) => { const l = x.querySelector(".hm-label"); if (l && want.includes(l.textContent)) seen[l.textContent] = x.getAttribute("aria-disabled") === "true"; });
  document.querySelectorAll(".hm-menu").forEach(look); for (const g of ["Copy", "Download", "Open", "Library"]) { const it = [...document.querySelectorAll(".hm-menu .hm-item")].find((x) => (x.querySelector(".hm-label") || {}).textContent === g); if (it) { it.click(); document.querySelectorAll(".hm-menu").forEach(look); } } return seen; })()`);
const why = await ev(`(async () => { const it = [...document.querySelectorAll(".hm-menu .hm-item")].find((x) => (x.querySelector(".hm-label") || {}).textContent === "Datasheet"); it.click(); await new Promise((r) => setTimeout(r, 300)); return document.querySelectorAll(".hm-menu").length + "|" + /Blind listening: what made this take stays hidden/.test(document.body.innerText); })()`);
check("  the menu's Datasheet, Family tree, Take id and Request are grey, and a press says why", ["Datasheet", "Family tree…", "Take id", "Request"].every((x) => greys[x] === true) && /^[1-9]\|true$/.test(why), [greys, why]);
check("  and nowhere in the menu does the ID stand", !(await ev(`[...document.querySelectorAll(".hm-menu")].map((m) => m.textContent).join(" ")`)).includes(a.slice(0, 15)));
await ev(`HeresyMenu.close()`);
await post({ op: "marks", names: [a], rating: 1, gem: true }); await post({ op: "note", names: [a], text: "the one with the choir" });
await ev(`localStorage.removeItem("yue2.cmpBlind"); HeresyCollection.reload()`); await sleep(400);
await ev(`HeresyCompare.takes(${JSON.stringify([a, b, d])})`);
await waitFor(`!!document.querySelector(".cmp-box [data-cmp=blind]")`, 8000); await sleep(400);
const lit = () => ev(`(() => { const o = {}; document.querySelectorAll(".cmp-li").forEach((li) => { const at = +li.dataset.cmpLi; o[at] = [...li.querySelectorAll("[data-cmp-rate='1'], [data-hmark=gem], .cmp-note")].map((x) => x.getAttribute("aria-pressed")).join(); }); return o; })()`);
const open = await lit();
await ev(`document.querySelector(".cmp-box [data-cmp=blind]").click()`); await sleep(300);
const veiled = await lit();
await ev(`document.querySelector('[data-cmp-li="0"] [data-cmp-rate="1"]').click()`); await sleep(700);
const after = (await cat()).takes.find((t) => t.name === a).rating, shown = await lit();
await ev(`document.querySelector(".cmp-box [data-cmp=blind]").click()`); await sleep(300);
check("  the compare window: a like, a 💎 and a note set before show in the open and not in Blind", open[0] === "true,true,true" && veiled[0] === "false,false,false" && (await lit())[0] === "true,true,true", { open, veiled });
check("  a Like pressed in Blind sets it (the like that stood there unseen is not taken back), and shows", after === 1 && shown[0].startsWith("true"), { after, shown });
await ev(`document.querySelector(".cmp-box [data-cmp=close]").click()`); await sleep(300);
await post({ op: "blind", workspace: "Other", on: false });

// ---- the words in Russian
await load("ru"); await place("Mine");
const tip = await ev(`(() => { const x = [...document.querySelectorAll("#collSide [data-place]")].find((y) => y.dataset.place === "Mine / Instrumental"); x.scrollIntoView({ block: "center" }); const r = x.getBoundingClientRect(); return { x: r.x + 60, y: r.y + r.height / 2, attr: x.dataset.tip }; })()`);
await send("Input.dispatchMouseEvent", { type: "mouseMoved", x: tip.x, y: tip.y }); await sleep(900);
check("A-84: a section named «Instrumental» has «Instrumental» as its tip on the Russian page", tip.attr === "Instrumental" && (await ev(`document.querySelector(".tip.is-on") ? document.querySelector(".tip").textContent : ""`)).startsWith("Instrumental"), [tip.attr, await ev(`document.querySelector(".tip").textContent`)]);
await send("Input.dispatchMouseEvent", { type: "mouseMoved", x: 900, y: 20 });
await hush();
await ev(`HeresyCollection.pin("${a}", false)`); await sleep(500);
const w1 = await ev(`document.querySelector(".coll-undo-text").textContent`);
await ev(`HeresyCollection.rateMany(${JSON.stringify([a, b])}, 1)`); await sleep(500);
const w2 = await ev(`document.querySelector(".coll-undo-text").textContent`);
await ev(`(() => { const m = [...document.querySelectorAll("#collSide [data-ws-menu]")].find((x) => x.dataset.wsMenu === "Mine"); m.click(); return true; })()`); await sleep(300);
await ev(`[...document.querySelectorAll(".hm-menu .hm-item")].find((x) => /Переименовать/.test(x.textContent)).click()`); await sleep(500);
const w3 = await ev(`document.querySelector(".hd-back.is-on .hd-title").textContent`);
await ev(`document.querySelector(".hd-back.is-on .hd-no").click()`); await sleep(300);
check("A-41: the toasts and the rename's title are Russian", w1 === "Откреплено" && w2 === "Понравилось: 2" && w3 === "Переименовать пространство «Mine»", [w1, w2, w3]);
await ev(`(() => { const p = document.createElement("p"); p.id = "cnt"; p.innerHTML = "<span>1 takes go into it.</span><span>3 takes</span><span>Run this way on 2 takes?</span>"; document.body.append(p); return true; })()`); await sleep(100);
const ru = await ev(`[...document.querySelectorAll("#cnt span")].map((x) => x.textContent).join(" | ")`);
await ev(`RuachI18n.set("en"); true`); await sleep(300);
const en = await ev(`[...document.querySelectorAll("#cnt span")].map((x) => x.textContent).join(" | ")`);
await ev(`(() => { const s = document.createElement("span"); s.id = "late"; s.textContent = "1 lines, 1 files"; document.body.append(s); return true; })()`); await sleep(100);
check("A-89: one, three and two of them, in Russian and in English, and in what the page writes later", /^В него войдут семплы: 1\. \| 3 семпла \| /.test(ru) && en === "1 take goes into it. | 3 takes | Run this way on 2 takes?" && (await ev(`document.getElementById("late").textContent`)) === "1 line, 1 file", [ru, en]);
// ---- on a phone the undo takes the window's width, not half of it; the blind sign stands on its line
await post({ op: "blind", workspace: "Other", on: true }); await post({ op: "playlist-add", names: [a] });
await send("Emulation.setDeviceMetricsOverride", { width: 360, height: 800, deviceScaleFactor: 1, mobile: true });
await load("he"); await ev(`HeresyCollection.act({ op: "hide", names: ${JSON.stringify([b])} }, "Hidden from the lists (not deleted): 1")`); await sleep(500);
const pill = await ev(`(() => { const r = document.getElementById("collUndo").getBoundingClientRect(); return [Math.round(r.left), Math.round(r.right), Math.round(r.height)]; })()`);
check("at 360 px, right to left, the undo stands within the window, two lines at most", pill[0] >= 8 && pill[1] <= 352 && pill[2] <= 60, pill);
const signs = await ev(`(() => { const p = document.createElement("div"); p.className = "pl-meta"; p.innerHTML = '<span class="when-blind">' + HeresyIcons.ui("blind") + "</span> \u00b7 <span>0:04</span>"; document.body.append(p); const h = p.getBoundingClientRect().height; p.remove(); return h; })()`);
check("a blind take's row of the playlist keeps its sign and its length on one line", signs > 8 && signs < 26, signs);
check("the page said no error", errors.length === 0, errors.slice(0, 3).join(" | "));
await finish(failed ? 1 : 0);
