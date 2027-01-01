#!/usr/bin/env python3
"""HERESY 3563: one recommendation for the card, and one source for it. The page's own code (app.js: autoKnobs, machinePlan, modelAdvice, adviceWords; run by
node, nothing of a browser) asked for cards from 4 to 32 GB, for one with a limit, one without BF16 cores, an Intel card beside NVIDIA ones, a Mac and no
card at all: its model is the one the install takes for that card (launcher/fetch_models.py, lab/default_model.py), it is in Engine → Models with a size, and
the times it says are README's «Measured» and INSTALL's. No card, no network.
  python3 lab/test_model_advice_3563.py [BUILD_DIR] [ROOT]      ROOT: a tree with launcher/ and README.md (heresy/root, or this Studio's own folder)"""
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(os.path.abspath(__file__)).parent
sys.path.insert(0, str(HERE))
import default_model  # noqa: E402
import weights  # noqa: E402

BUILD = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / "build"
ROOT = Path(sys.argv[2]) if len(sys.argv) > 2 else next((r for r in (HERE.parent / "heresy" / "root", HERE.parent) if (r / "launcher" / "fetch_models.py").is_file()), HERE.parent)
bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:600] + ")"))
    if not ok:
        bad.append(what)


node = shutil.which("node") or next((str(p) for p in sorted(Path.home().glob(".nvm/versions/node/*/bin/node"), reverse=True)), "")
if not node:
    print("  --    no node here (neither on PATH nor in ~/.nvm): the page's own code cannot be asked, skipped")
    sys.exit(0)
app = (BUILD / "tools" / "console" / "app.js").read_text(encoding="utf-8")


def func(name):
    i = app.index(f"  function {name}(")
    j = app.index("\n  }\n", i) + 4 if not app[i:app.index("\n", i)].rstrip().split("//")[0].rstrip().endswith("}") else app.index("\n", i)
    return app[i:j]


def line(start):
    i = app.index("  var " + start)
    return app[i:app.index(";\n" if "\n" not in app[i:app.index(";", i)] else ";", i) + 1]


code = "var STATE = {}, FRAME_RATE = 25, tr = (s) => s, clock = (s) => Math.floor(s / 60) + ':' + ('0' + Math.floor(s % 60)).slice(-2), solver = 'heun', $ = (id) => ({ value: solver }), modelLabel = (m) => m;\n" + "\n".join(
    [line("MACHINE_KEY"), line("DEFAULT_MERGES"), line("FTW_SCAN"), line("ADVICE_ALL"), line("ADVICE_SPEED"), line("SOLVER_NAMES")] +
    [func(n) for n in ("autoKnobs", "fullContext", "rowsLast", "machinePlan", "cardSame", "ownSpeed", "modelAdvice", "adviceWords", "solverOf")])
ask = """
const card = (name, gb, o) => Object.assign({ index: 0, name, total_mb: gb * 1024, compute: "8.6", limit_mb: null, bf16_cores: true }, o);
const A = (cards, state, studio, o) => { o = o || {}; solver = o.solver || "heun"; STATE = Object.assign({ settings: { models: [], model: "" } }, state); const a = modelAdvice({ cards, studio: studio || 0, painter: {}, amd_new: o.amd }, o.planned);
  return { card: a.card, model: a.model, extra: a.extra, quant: a.quant, small: a.small, using: a.using, listed: a.listed, heavy: a.heavy, byHand: a.byHand, seconds: Math.round(a.seconds), whole: a.whole, speed: a.speed, words: adviceWords(a) }; };
const song = (model, seconds, device, run) => ({ model, rtf: { audio: 200, seconds, device, run: run || "song" } });
console.log(JSON.stringify({
  by: Object.fromEntries([4, 5, 6, 8, 12, 16, 24, 32].map((g) => [g, A([card("X", g)])])),
  limit: A([card("X", 24, { limit_mb: 8192 })]), old: A([card("Quadro RTX 5000", 16, { bf16_cores: false, compute: "7.5" })]),
  amd: [undefined, null, false, true].map((amd) => A([card("AMD Radeon RX 7900 XTX", 24)], {}, 0, { amd })),
  solvers: ["heun", "multistep"].map((solver) => [A([card("NVIDIA GeForce RTX 3090", 24)], {}, 0, { solver }), A([card("Intel(R) Arc(TM) Pro B50 Graphics", 16)], {}, 0, { solver }), A([card("X", 24)], {}, 0, { solver })]),
  eight: A([card("X", 8)], { settings: { models: ["RS-FTW-4.6B-BF16", "RS-FTW-4.6B-Q8_0"], model: "RS-FTW-4.6B-BF16", max_seq: 0 } }), eightStock: A([card("X", 8)], { settings: { models: ["BF16"], model: "BF16", max_seq: 0 } }),
  four: A([card("X", 4)], { settings: { models: ["BF16", "Q5_K_M"], model: "BF16", max_seq: 0 } }),
  hand: [false, true].map((planned) => A([card("X", 24)], { settings: { models: ["RS-FTW-4.6B-Q8_0"], model: "RS-FTW-4.6B-Q8_0", max_seq: 4096 } }, 0, { planned })),
  known: ["NVIDIA GeForce RTX 3090", "Intel(R) Arc(TM) Pro B50 Graphics", "AMD Radeon RX 7900 XTX", "NVIDIA GeForce RTX 3090 Ti"].map((n) => A([card(n, 24)]).speed),
  own: A([card("NVIDIA GeForce RTX 3060", 12)], { takes: [song("RS-FTW-4.6B-Q8_0", 300, "NVIDIA GeForce RTX 3060"), song("RS-FTW-4.6B-Q8_0", 320, "RTX 3060"), song("RS-FTW-4.6B-v2-BF16", 500, "NVIDIA GeForce RTX 3060"),
    song("RS-FTW-4.6B-Q8_0", 10, "NVIDIA GeForce RTX 3090"), song("BF16", 10, "NVIDIA GeForce RTX 3060"), song("RS-FTW-4.6B-Q8_0", 4, "NVIDIA GeForce RTX 3060", "decode")] }).speed,
  arc: A([card("NVIDIA GeForce RTX 3090", 24)], { hardware: { gpus: [{ name: "SYCL0", description: "Intel(R) Arc(TM) Pro B50 Graphics", total_bytes: 17e9 }] } }, 100),
  mac: A([], { hardware: { gpus: [{ name: "Metal", description: "Apple M2", total_bytes: 17179869184 }] } }), none: A([], {}),
  fuller: A([card("X", 24)], { settings: { models: ["RS-FTW-4.6B-v2-BF16"], model: "RS-FTW-4.6B-v2-BF16" } }), less: A([card("X", 24)], { settings: { models: ["RS-FTW-4.6B-Q6_K"], model: "RS-FTW-4.6B-Q6_K" } }),
}));"""
r = subprocess.run([node, "-e", code + ask], capture_output=True, text=True, encoding="utf-8")
if r.returncode:
    print("  FAIL  the page's code did not run:", r.stderr[-900:])
    sys.exit(1)
o = json.loads(r.stdout)
spec = importlib.util.spec_from_file_location("fetch_models_under_test", ROOT / "launcher" / "fetch_models.py")
sys.modules.setdefault("winx", __import__("winx"))
fm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fm)

for gb, a in o["by"].items():
    mb = int(gb) * 1024
    q = "BF16" if mb >= 23000 else fm.quant_for(mb)
    want = f"RS-FTW-4.6B-{default_model.ftw_quant(q)}" if default_model.ftw_quant(q) else q
    check(f"{gb} GB: {a['model']}, as the install takes it for that card", a["model"] == want, (a["model"], want))
sizes = {(e["name"], v["id"]): v["size"] for e in weights.EXTRAS if e for v in e["variants"]}
check("each is a row of Engine → Models with its size, so its button fetches the very file", all((a["extra"], a["quant"]) in sizes for a in [*o["by"].values(), o["none"], o["mac"], o["arc"]]))
check("the longest song by Auto's context: 3:47 on 6 GB, 6:31 on 8, the whole 8:00 from 12", [o["by"][g]["seconds"] for g in ("6", "8", "12", "24")] == [228, 392, 480, 480], o["by"]["8"])
check("a card held to 8 GB is advised as one of 8", o["limit"]["model"] == o["by"]["8"]["model"] and o["limit"]["seconds"] == 392, o["limit"])
check("  no BF16 cores, a Mac: still the Studio's own at Q8_0", o["old"]["model"] == o["mac"]["model"] == "RS-FTW-4.6B-Q8_0" and o["mac"]["card"] == "Apple M2", (o["old"], o["mac"]))
check("an Intel card beside NVIDIA ones, given to the Studio: that one is advised", "B50" in o["arc"]["card"], o["arc"])
check("no card: the lightest model, the processor said, no time promised", o["none"]["model"] == "Q5_K_M" and not o["none"]["speed"] and "the processor sings" in o["none"]["words"][0] and len(o["none"]["words"]) == 1, o["none"])
check("4 GB: said small, and no length or time promised", o["by"]["4"]["small"] and len(o["by"]["4"]["words"]) == 1, o["by"]["4"])
readme, install = (ROOT / "README.md").read_text(encoding="utf-8"), (ROOT / "INSTALL.md").read_text(encoding="utf-8")
row = re.search(r"a song of about 4:08, .*?\| 545 s \| (\d+) s", install)
check("the measured times are README's and INSTALL's: the 3090's 0.86, the Arc's 2.2, the 7900 XTX's 545 s for 4:08", "0.86 s for a second of song" in readme and "2.2 s for a second of song" in readme and
      [s["per"] for s in o["known"][:3]] == [0.86, 2.2, round(545 / 248, 1)] and all(s.get("card") for s in o["known"][:3]), (o["known"], row and row.group(1)))
check("  a 3090 Ti is not a 3090, and is not said measured", not o["known"][3].get("card"), o["known"][3])
check("this Studio's own last songs come first: on this card, of this family, no decode among them", o["own"] == {"per": 1.6, "songs": 3}, o["own"])
check("a fuller copy in use is left alone; a smaller one is offered the better", o["fuller"]["using"] and not o["less"]["using"], (o["fuller"], o["less"]))
check("AMD's new paths: the time as shipped (off, or not told) is the 545 s one, with the switch's own beside it; on, the 296 s one alone", [a["speed"]["per"] for a in o["amd"]] == [2.2, 2.2, 2.2, round(int(row.group(1)) / 248, 2)] and
      all("With «AMD: new paths» on, about 4 min 45 s" in a["words"][1] for a in o["amd"][:3]) and "new paths" not in o["amd"][3]["words"][1], [a["words"] for a in o["amd"]])
h, m2 = o["solvers"]
check("the solver in force: a 3090's own time for each; the Arc's was measured with Multistep alone, and is said so under Heun", h[0]["speed"]["per"] == 0.86 and m2[0]["speed"]["per"] == 0.64 and
      "With Multistep a song of 4:00 took about 8 min 50 s" in h[1]["words"][1] and "as measured" in m2[1]["words"][1] and h[2]["speed"]["per"] == 0.86 and m2[2]["speed"]["per"] == 0.64, [x["words"] for x in h + m2])
check("  README has both of the 3090's", "0.64 s for a second of song" in readme)
check("a model fuller than the card carries: said, not «in use», and the one that fits offered with its own length", o["eight"]["heavy"] and not o["eight"]["using"] and o["eight"]["model"] == "RS-FTW-4.6B-Q8_0" and o["eight"]["seconds"] == 392 and
      "is fuller than this card carries" in o["eight"]["words"][0] and o["eightStock"]["heavy"], o["eight"])
check("  on a card too small for any, nothing is said to fit", o["four"]["heavy"] and "may still not fit" in " ".join(o["four"]["words"]) and "This one fits" not in " ".join(o["four"]["words"]), o["four"]["words"])
check("the context set by hand: the length it holds is the one said, and Auto's beside it; planned, Auto's alone", o["hand"][0]["byHand"] and o["hand"][0]["seconds"] == 64 and "Songs up to about 1:03" in o["hand"][0]["words"][0] and
      "with Auto the songs go up to 8:00" in o["hand"][0]["words"][1] and not o["hand"][1]["byHand"] and o["hand"][1]["seconds"] == 480, o["hand"])
print("all good" if not bad else f"{len(bad)} failed")
sys.exit(1 if bad else 0)
