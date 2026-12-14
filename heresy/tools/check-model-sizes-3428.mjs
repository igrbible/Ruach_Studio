// HERESY 3428: the live page names the v2 model as «YuE2 RS-FTW-4.6B v2 BF16», sizes each backbone by its own file (4.6B BF16 9.2 GB, not the 3B 7.2 GB),
// and names x3 v4 by its step («RS x3 v4 · 70K»). Against the live Studio (read only: nothing is sung or set), its own profile.
import { B, G, R, X, guard, launchChrome, onReport, sleep } from "../../tools/cdp-common.mjs";
guard(90);
let passed = 0, failed = 0;
const check = (name, ok, detail) => { ok ? passed++ : failed++; console.log(`  ${ok ? G + "PASS" : R + "FAIL"}${X}  ${name}${!ok && detail ? "  (" + detail + ")" : ""}`); };
onReport(() => console.log(`\n${B}check-model-sizes-3428${X}  ${failed ? R : G}${passed} passed, ${failed} failed${X}`));
const { send, ev, waitFor } = await launchChrome("profile-model-sizes-3428");
await send("Page.enable"); await send("Runtime.enable");
await send("Page.navigate", { url: "http://127.0.0.1:7777/?scope=claude" });
await waitFor(`document.readyState === "complete" && !!window.ruachModelLabel`, 30000);
await sleep(4000);
check("v2 by its name", (await ev(`window.ruachModelLabel("RS-FTW-4.6B-v2-BF16")`)) === "YuE2 RS-FTW-4.6B v2 BF16", await ev(`window.ruachModelLabel("RS-FTW-4.6B-v2-BF16")`));
check("v1 and the 3B as before", (await ev(`window.ruachModelLabel("RS-FTW-4.6B-Q8_0") + "|" + window.ruachModelLabel("BF16")`)) === "YuE2 RS-FTW-4.6B Q8_0|YuE2 BF16");
check("x3 v4 by its step", (await ev(`window.ruachVaeFamily({ name: "rs-x3-v4_70K" }) + "|" + window.ruachVaeFamily({ name: "rs-x3-v3s" })`)) === "RS x3 v4 · 70K|RS x3 v3s");
const sel = await ev(`(() => { const s = document.getElementById("modelPick"); return s ? Array.from(s.options).map(o => o.textContent).join(" | ") : ""; })()`);
check("the model list sizes each file by itself", /4\.6B v2 BF16 · 9\.2 GB/.test(sel) && /RS-FTW-4\.6B Q8_0 · 4\.9 GB/.test(sel) && /YuE2 BF16 · 7\.2 GB/.test(sel), sel);
console.log("  " + sel);
const dec = await ev(`(() => { const r = Array.from(document.querySelectorAll("#decoders input")).map(i => i.value); const c = document.querySelector("#decoders input:checked"); return r.join(",") + "|" + (c ? c.value : ""); })()`);
check("the decoders offered: x3 v4 alone, and it is the one chosen (Viktor 13.12: the old x3 out of the Studio)", dec === "rs-x3-v4_70K|rs-x3-v4_70K", dec);
process.exit(failed ? 1 : 0);
