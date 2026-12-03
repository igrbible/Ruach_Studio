"""HERESY 3113: a run's trends (lab/train_trends.py), on a cut of the live run's own log (FTW-4.6B-P1.3-NAR-2026-11-27 to step 5040: every row that is
not a step, the last 520 steps and every 50th before them, verbatim, in test_trends_3113/p13nar-cut.jsonl.gz) and on made shapes: a plateau, a rise, a
fall that flattens, a measure frozen from the start and one frozen midway, a tower frozen whose measure still stirs, a log that went back to an earlier
save, and logs that lack fields (said missing, never a 0). Every number is checked against its own computation here (statistics' own regression, mean,
stdev and median), not against the module's. Then a run folder of the Studio's own trainer (val.json, loss_log.db, train.log), the cache, the run's
name refused, and lab.py's route.
    python3 lab/test_trends_3113.py"""
import gzip
import json
import sqlite3
import statistics as stats
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import train_trends as T  # noqa: E402

bad, n_ok = [], [0]


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:900] + ")"))
    if ok:
        n_ok[0] += 1
    else:
        bad.append(what)


def near(a, b, rel=1e-9):
    return a is not None and b is not None and abs(a - b) <= rel * max(1.0, abs(a), abs(b))


def per500(pts):
    """the least-squares slope per 500 steps, by statistics' own regression"""
    return stats.linear_regression([float(s) for s, _ in pts], [v for _, v in pts]).slope * 500


# ---- 1. the live run's own log, cut at step 5040
rows = [json.loads(ln) for ln in gzip.open(HERE / "test_trends_3113" / "p13nar-cut.jsonl.gz", "rt", encoding="utf-8")]
meta = {"name": "FTW-4.6B-P1.3-NAR-2026-11-27", "status": "running", "steps": 10132, "tracks": 2533, "options": {"epoch0": 5.7013, "steps_per_epoch": 2533}}
o = T.trends(rows, meta)
evals = [r for r in rows if r["kind"] == "eval"]
steps = [r for r in rows if r["kind"] == "step"]
flow = [(e["step"], e["flow"]) for e in evals]
print("1. the live run's own log (P1.3-NAR, cut at step 5040)")
check(f"81 held-out measures, every 63 steps, from step 0 to 5040 ({len(evals)} in the cut)",
      o["held"]["evals"] == len(evals) == 81 and o["held"]["every"] == 63 and o["held"]["first_step"] == 0 and o["held"]["last_step"] == 5040, o["held"])
m = {x["key"]: x for x in o["held"]["metrics"]}
f = m["flow"]
bi = min(range(len(flow)), key=lambda i: (flow[i][1], i))
check("flow: the first 0.91145 at step 0, the best the lowest and where it came, now the last; the change in % from the first",
      f["first"] == flow[0][1] and near(f["first"], 0.9114475858708222) and f["best"] == flow[bi][1] and f["best_step"] == flow[bi][0] == 4914 and
      f["now"] == flow[-1][1] and f["best_age"] == len(flow) - 1 - bi and near(f["change_pct"], (flow[-1][1] - flow[0][1]) / flow[0][1] * 100), f)
check("  its slope now: the last 8 measures (steps 4599–5040) by least squares, per 500 steps, as statistics' regression has it",
      f["recent"]["n"] == 8 and f["recent"]["from"] == 4599 and f["recent"]["to"] == 5040 and near(f["recent"]["per500"], per500(flow[-8:]), 1e-7), f["recent"])
check("  beside the first stretch's (the first 8, steps 0–441), and how much of that pace is left",
      f["start"]["from"] == 0 and f["start"]["to"] == 441 and near(f["start"]["per500"], per500(flow[:8]), 1e-7) and
      near(f["pace"], per500(flow[-8:]) / per500(flow[:8]), 1e-6), (f["start"], f["pace"]))
check("  its verdict: still improving (its best 2 measures back, at step 4914, within the last 3), its slope within noise and its pace beside it (under a third of the start's fall)",
      f["verdict"] == "improving" and f["best_age"] == 2 and abs(f["recent"]["per500"]) < 2 * f["recent"]["se500"] and f["pace"] < 1 / 3, f)
gs = f["groups"]
names = [g["name"] for g in gs]
chg = {g: (evals[-1]["groups"][g]["flow"] - evals[0]["groups"][g]["flow"]) / evals[0]["groups"][g]["flow"] * 100 for g in ("RU", "EL", "narr", "fw")}
check("  each group, the most gained first: narr, fw, RU, EL, each change as its own measures say",
      names == sorted(chg, key=lambda g: chg[g]) == ["narr", "fw", "RU", "EL"] and all(near(g["change_pct"], chg[g["name"]], 1e-9) for g in gs), [(g["name"], g["change_pct"]) for g in gs])
g = gs[0]
gp = [(e["step"], e["groups"]["narr"]["flow"]) for e in evals]
check("  a group has its own best, slope and verdict (narr: best at 4914, its slope over its last 8 measures)",
      g["best_step"] == 4914 and near(g["recent"]["per500"], per500(gp[-8:]), 1e-7) and g["verdict"] in ("improving", "flattening", "plateau", "rising"), g)
for k in ("ce", "kl"):
    x = m[k]
    v = evals[0][k]
    check(f"held-out {k.upper()}: frozen, unchanged at {v:.6g} over all 81 measures, the AR frozen since step 0 (its freeze row), no trend, no groups",
          x["frozen"] and x["frozen"]["whole"] and x["frozen"]["value"] == v and x["frozen"]["evals"] == 81 and x["frozen"]["since"] == 0 and
          all(e[k] == v for e in evals) and x["groups"] == [] and "verdict" not in x and "recent" not in x, x)
win = [r for r in steps if r["step"] > 4599]
losses = [r["loss"] for r in win]
check(f"the train loss over the same stretch ({len(win)} steps, 4600–5040): its mean and spread as statistics has them",
      o["train"]["n"] == len(win) == 441 and near(o["train"]["mean"], stats.mean(losses), 1e-12) and near(o["train"]["sd"], stats.stdev(losses), 1e-9) and
      near(o["train"]["median"], stats.median(losses), 1e-12) and o["train"]["from"] == 4600 and o["train"]["to"] == 5040, o["train"])
check("  the gradient norm's median over it, its highest, and the trainer's own seconds a step (median)",
      near(o["grad"]["median"], stats.median([r["grad_norm"] for r in win])) and o["grad"]["max"] == max(r["grad_norm"] for r in win) and
      near(o["step_s"]["median"], stats.median([r["s"] for r in win])), (o["grad"], o["step_s"]))
check(f"  the skipped tracks: none, over all {len(steps)} step rows that say (a field logged empty is 0, said so)",
      o["skips"] == {"tracks": 0, "steps": 0, "of": len(steps)} and "skips" not in o["missing"], o["skips"])
te = [(e["step"], e["t"]) for e in evals if e["step"] >= 4599]
sps = (te[-1][1] - te[0][1]) / (te[-1][0] - te[0][0])
check("the clock's pace over the 8 measures (the measures and saves in it), the end at the last measure's time plus the steps left at that pace",
      near(o["pace"]["s"], sps, 1e-9) and o["pace"]["steps"] == 441 and near(o["pace"]["end_at"], te[-1][1] + (10132 - 5040) * sps, 1e-9) and
      near(o["pace"]["left_s"], (10132 - 5040) * sps, 1e-9), o["pace"])
lr = {x["tower"]: x for x in o["lr"]}
check("the learning rate by tower: AR 0, frozen throughout; NAR now as its last step says, falling, toward 1e-5 at epoch 9.7013 (its curve)",
      lr["ar"]["throughout"] and lr["ar"]["now"] == 0 and lr["nar"]["way"] == "falling" and lr["nar"]["now"] == steps[-1]["lr_nar"] and
      lr["nar"]["end"] == 1e-05 and lr["nar"]["end_epoch"] == 9.7013 and not lr["nar"]["frozen"], o["lr"])
check("where it stands: step 5040 of 10132 (49.7 %), epoch 1.99 of 4 from P1's 5.7013; nine saves, the last 4563, the next 5070",
      o["progress"]["step"] == 5040 and o["progress"]["total"] == 10132 and near(o["progress"]["pct"], 5040 / 10132 * 100) and o["progress"]["epoch0"] == 5.7013 and
      near(o["progress"]["epoch"], 5040 / 2533) and o["progress"]["epochs"] == 4.0 and o["saves"]["n"] == 9 and o["saves"]["last"] == 4563 and o["saves"]["next"] == 5070 and
      not o["missing"], (o["progress"], o["saves"], o["missing"]))
o2 = T.trends(rows, dict(meta, status="paused"))
check("  the same run paused: no end time, no next save (nothing foreseen of a run not training)",
      not o2["live"] and "end_at" not in o2["pace"] and "left_s" not in o2["pace"] and o2["saves"]["next"] is None and o2["pace"]["s"] == o["pace"]["s"], o2["pace"])


# ---- 2. made shapes
def ev(step, flow=None, ce=None, kl=None, groups=None, t=None):
    r = {"kind": "eval", "step": step}
    for k, v in (("flow", flow), ("ce", ce), ("kl", kl), ("groups", groups), ("t", t)):
        if v is not None:
            r[k] = v
    return r


def run(vals, every=100, extra=None, **kw):
    out = [{"kind": "start", "from_step": 0, "total_steps": every * (len(vals) + 10), "steps_per_epoch": every * 10, "save_every": every * 5}]
    out += [ev(i * every, flow=v, t=1000.0 + i * every * 2.0) for i, v in enumerate(vals)]
    out += extra or []
    return T.trends(out, dict({"status": "running"}, **kw))


def fm(o, k="flow"):
    return {x["key"]: x for x in o["held"]["metrics"]}[k]


print("2. shapes")
noise = [0.0004, -0.0003, 0.0002, -0.0004, 0.0003, -0.0002, 0.0001, -0.0001]
fall = [1.0 - 0.01 * i for i in range(12)]
x = fm(run(fall))
check("a steady fall: improving (a new best at the last measure, the slope clearly down)", x["verdict"] == "improving" and x["best_age"] == 0, x)
plateau = [1.0 - 0.01 * i for i in range(6)] + [0.95 + noise[i % 8] for i in range(16)]
x = fm(run(plateau))
check("a plateau: no new best in the last 8 measures, the slope within noise", x["verdict"] == "plateau" and x["best_age"] >= 8 and abs(x["recent"]["per500"]) < 2 * x["recent"]["se500"], x)
rise = [1.0 - 0.01 * i for i in range(10)] + [0.91 + 0.004 * i + noise[i % 8] / 4 for i in range(1, 11)]
x = fm(run(rise))
check("a rise: climbing clearly, the best 10 measures back and now 4.4 % above it: rising, the warning",
      x["verdict"] == "rising" and x["best_age"] == 10 and x["above_best_pct"] > 4, x)
tiny = [1.0 - 0.01 * i for i in range(10)] + [0.91 + 0.00001 * i for i in range(1, 11)]
x = fm(run(tiny))
check("  a rise of 0.01 % above the best is no warning: plateau (more than 0.1 % above the best, beyond the measures' scatter, is asked)",
      x["verdict"] == "plateau" and x["above_best_pct"] < 0.1, x)
flat = [1.0 - 0.03 * i for i in range(8)] + [0.79, 0.7895, 0.7898, 0.7892, 0.7897, 0.7894, 0.7896, 0.7895, 0.7897]
x = fm(run(flat))
check("a fast fall that flattened: its best 5 measures back, within the window of 8, the slope now within noise: flattening",
      x["verdict"] == "flattening" and x["best_age"] == 5 and abs(x["recent"]["per500"]) < 2 * x["recent"]["se500"] and x["start"]["per500"] < -0.1, x)
x = fm(run(flat + [0.7891]))
check("  the same with a new best at its last measure, the slope still within noise: still improving (a new best within the last 3), its pace said beside",
      x["verdict"] == "improving" and x["best_age"] == 0 and abs(x["recent"]["per500"]) < 2 * x["recent"]["se500"], x)
slow = [1.0 - 0.03 * i for i in range(8)] + [0.79 - 0.0001 * i for i in range(1, 10)]
x = fm(run(slow))
check("  a fall still clear but at 0.3 % of its start's pace: improving, and the pace said", x["verdict"] == "improving" and near(x["pace"], 0.01 / 3 * 1, 0.5), x)
x = fm(run([1.0, 0.99, 0.98]))
check("three measures: too few for a verdict (four are asked), the first, best and now still given", x["verdict"] == "too_few" and x["best"] == 0.98, x)
o = run([1.0])
x = fm(o)
check("one measure: its value, no slope, too few", x["verdict"] == "too_few" and x["recent"] is None and x["start"] is None and x["now"] == 1.0, x)
# frozen midway: the AR's CE moves, then a freeze row (since 1050) and the same value to the last digit
mid = [{"kind": "start", "from_step": 0, "total_steps": 5000, "steps_per_epoch": 1000}]
mid += [ev(i * 100, flow=1 - 0.001 * i, ce=5.0 - 0.01 * i, kl=0.2 + 0.01 * i) for i in range(11)]
mid += [{"kind": "freeze", "tower": "ar", "step": 1050, "since": 1050}]
mid += [ev(i * 100, flow=1 - 0.001 * i, ce=4.88, kl=0.31) for i in range(11, 20)]
o = T.trends(mid, {"status": "running"})
c = fm(o, "ce")
check("a measure frozen midway: frozen since step 1050 (its freeze row), unchanged at 4.88 over its last 9 measures, and its way up to the freeze kept",
      c["frozen"] and not c["frozen"]["whole"] and c["frozen"]["since"] == 1050 and c["frozen"]["evals"] == 9 and c["frozen"]["value"] == 4.88 and
      c["frozen"]["from"] == 1100 and c["before"]["first"] == 5.0 and c["before"]["now"] == 4.88 and c["before"]["n"] == 12, c)
check("  the KL frozen with it; the flow, its own tower learning, a trend as before", fm(o, "kl")["frozen"] and not fm(o, "flow")["frozen"] and fm(o, "flow")["verdict"] == "improving",
      [fm(o, k)["frozen"] for k in ("kl", "flow")])
# unchanged with no word of a freeze in the log: said unchanged, never frozen
un = [{"kind": "start", "from_step": 0}] + [ev(i * 100, flow=1 - 0.001 * i, ce=5.0 if i < 5 else 4.95) for i in range(12)]
c = fm(T.trends(un, {}), "ce")
check("unchanged to the last digit with no freeze in the log: said unchanged (7 measures), not frozen", c["frozen"] is None and c["unchanged"]["evals"] == 7, c)
# a tower frozen whose measure still stirs (P1.3-AR's flow: its NAR at a rate of 0, the held-out flow moving 0.06 %)
stir = [{"kind": "start", "from_step": 0, "towers": {"ar": {"curve": "0:1e-5"}, "nar": {"curve": "0.0:0.0"}}}]
stir += [{"kind": "step", "step": i, "loss": 2.0, "lr_ar": 1e-5, "lr_nar": 0.0} for i in range(1, 1200, 7)]
stir += [ev(i * 100, flow=0.9116 - 0.00005 * (i % 4), ce=5 - 0.02 * i) for i in range(12)]
o = T.trends(sorted(stir, key=lambda r: r.get("step", -1)), {"status": "stopped"})
s = fm(o)
check("a tower frozen (its rate 0 throughout) whose measure moves under 0.5 %: still, not a trend and not a warning",
      s["verdict"] == "still" and s["tower_frozen"] is not None and s["range_pct"] < 0.5 and fm(o, "ce")["verdict"] == "improving", (s["verdict"], s["range_pct"]))
check("  its rate said frozen throughout, the other tower's rate its own", {x["tower"]: x["throughout"] for x in o["lr"]} == {"ar": False, "nar": True}, o["lr"])
# a log that went back to an earlier save: the rows past it written before the resume are left out
back = [{"kind": "start", "from_step": 0, "total_steps": 3000}]
back += [{"kind": "step", "step": i, "loss": 1.0, "grad_norm": 0.1} for i in range(1, 801)]
back += [ev(i * 100, flow=1 - 0.01 * i) for i in range(9)] + [{"kind": "save", "step": 500}, {"kind": "save", "step": 750}]
back += [{"kind": "resume", "step": 500}, {"kind": "start", "from_step": 500, "total_steps": 4000}]
back += [{"kind": "step", "step": i, "loss": 0.5, "grad_norm": 0.2} for i in range(501, 701)]
back += [ev(600, flow=0.95), ev(700, flow=0.94)]
o = T.trends(back, {"status": "running"})
f = fm(o)
check("a resume from the save at 500 after the run had reached 800: its steps, measures and save past 500 from before are left out; the total its last start's",
      o["progress"]["step"] == 700 and o["progress"]["total"] == 4000 and f["n"] == 8 and f["now"] == 0.94 and o["saves"]["steps"] == [500] and
      o["train"]["n"] == 700 and near(o["train"]["mean"], (500 * 1.0 + 200 * 0.5) / 700), (o["progress"], f["n"], o["saves"], o["train"]))
# the KL to the base from 0 (a run's first measure is the base itself): its change in % has no ground, its change itself is given
kl0 = [{"kind": "start", "from_step": 0}] + [ev(i * 100, flow=1 - 0.01 * i, kl=0.03 * i) for i in range(10)]
k = fm(T.trends(kl0, {}), "kl")
check("KL to the base from 0: no change in % (none can be said), the change itself 0.27; moving away from the base",
      k["change_pct"] is None and near(k["change"], 0.27) and k["verdict"] == "away" and "best" not in k, k)
# what a log lacks is said missing, never a 0
bare = [{"kind": "step", "step": i, "loss": 1.0 + (i % 3) * 0.01} for i in range(1, 900)]
o = T.trends(bare, {"status": "running", "steps": 2000})
check("a log of steps with a loss alone: no held-out set, no gradient norm, no skips, no seconds, no rate: each None and named missing (never 0)",
      o["held"] is None and o["grad"] is None and o["skips"] is None and o["step_s"] is None and o["lr"] is None and o["pace"] is None and
      set(o["missing"]) == {"held_out", "grad_norm", "skips", "step_s", "lr"}, (o["missing"], o["grad"], o["skips"]))
check("  its train loss over its last 500 steps (no measures to stand on)", o["train"]["n"] == 500 and o["train"]["from"] == 400 and o["train"]["to"] == 899, o["train"])
o = T.trends([], {"status": "stopped", "steps": 100, "step": 40})
check("an empty log: the step run.json says, nothing else, all of it named missing", o["progress"]["step"] == 40 and o["train"] is None and "loss" in o["missing"], o)
o = T.trends([{"kind": "step", "step": 2050, "loss": 1.0}, {"kind": "step", "step": 2051, "loss": 1.1}], {"steps": 1000})
check("a run gone on past its planned total: no percent, said past its plan", o["progress"]["pct"] is None and o["progress"]["past_total"], o["progress"])
o = T.trends([{"kind": "step", "step": 1000, "loss": 1.0}, {"kind": "step", "step": 1001, "loss": 1.1}], {"steps": 1000})
check("  one step over (its last save's count) is its end: 100 %", o["progress"]["pct"] == 100.0 and not o["progress"]["past_total"], o["progress"])

# ---- 3. a run folder of the Studio's own trainer: val.json, loss_log.db, train.log, the saves as files; then the cache and the name
print("3. a run folder, the cache, the name, the route")
tmp = Path(tempfile.mkdtemp(prefix="trends-3113-"))
d = tmp / "zz-own"
out = d / "output" / "zz-own"
out.mkdir(parents=True)
(d / "run.json").write_text(json.dumps({"name": "zz-own", "status": "done", "steps": 1000, "tracks": 100}))
hist = [{"step": 100 * i, "flow": 0.9 - 0.002 * i, "ar_ce": 4.5 - 0.01 * i, "groups": {"RU": {"flow": 0.95 - 0.001 * i, "ar_ce": 5 - 0.02 * i}}} for i in range(1, 11)]
(out / "val.json").write_text(json.dumps({"held_out": ["a"], "history": hist, "best": {"step": 1000}}))
con = sqlite3.connect(out / "loss_log.db")
con.executescript("CREATE TABLE steps (step INTEGER, wall_time REAL); CREATE TABLE metrics (step INTEGER, key TEXT, value_real REAL, value_text TEXT);")
con.executemany("INSERT INTO steps VALUES (?, ?)", [(i, 5000.0 + 1.5 * i) for i in range(1, 1001)])
con.executemany("INSERT INTO metrics VALUES (?, 'loss/loss', ?, NULL)", [(i, 2.0 + (i % 5) * 0.1) for i in range(1, 1001)])
con.commit()
con.close()
(d / "train.log").write_text("".join(f"\r{i}/1000 [00:{i % 60:02d}<00:10, lr: {1e-4 * (1 - i / 2000):.3e}]" for i in range(1, 1001)))
for st in (500, 1000):
    (out / f"zz-own_{st:09d}.safetensors").write_bytes(b"")
rows2, said = T.rows_of(d, {"name": "zz-own"})
o = T.of_run(d)
x = fm(o, "ce")
check("val.json's measures (ar_ce read as CE, its groups too), loss_log.db's steps with their wall time, train.log's rate, the saves from their files",
      said == ["val.json", "loss_log.db", "train.log"] and x["n"] == 10 and near(x["now"], 4.4) and x["groups"][0]["name"] == "RU" and near(x["groups"][0]["now"], 4.8) and
      o["saves"]["steps"] == [500, 1000] and o["progress"]["step"] == 1000 and near(o["pace"]["s"], 1.5, 1e-9) and o["lr"][0]["way"] == "falling", (said, o["saves"], o["pace"], o["lr"]))
check("  what its trainer does not log is said so: no gradient norm, no skips, no seconds of its own (the clock's pace is there)",
      {"grad_norm", "skips", "step_s"} <= set(o["missing"]) and o["grad"] is None and o["skips"] is None, o["missing"])
a = T.of_run(d, now=1.0)
b = T.of_run(d, now=2.0)
check("the same logs, the same answer (kept), its time its own", {k: v for k, v in a.items() if k != "t"} == {k: v for k, v in b.items() if k != "t"} and a["t"] == 1.0 and b["t"] == 2.0)
p = tmp / "zz-live"
p.mkdir()
(p / "run.json").write_text(json.dumps({"name": "zz-live", "status": "running", "steps": 3000}))
(p / "log.jsonl").write_text("".join(json.dumps(r) + "\n" for r in [{"kind": "start", "from_step": 0, "total_steps": 3000}] +
                                     [ev(i * 100, flow=1 - 0.01 * i, t=100.0 + i) for i in range(5)]))
a = T.of_run(p)
with open(p / "log.jsonl", "a") as fh:
    fh.write(json.dumps(ev(500, flow=0.9, t=106.0)) + "\n")
    fh.write('{"kind": "step", "step": 50')            # a line still being written
b = T.of_run(p)
check("a log that grew is read again (6 measures after 5); a line cut by a write in progress is passed over", a["held"]["evals"] == 5 and b["held"]["evals"] == 6, (a["held"], b["held"]))
c = T.of_run(p, job={"status": "stopping", "step": 520})
check("  the watcher's status and step over run.json's", c["status"] == "stopping" and c["live"], (c["status"], c["live"]))
refused = []
for name in ("../zz-own", "", "zz own", "no-such-run"):
    try:
        T.run_dir(tmp, name)
        refused.append(False)
    except FileNotFoundError:
        refused.append(True)
check("a run's name that climbs out, is empty, has a space or names no run: refused in words (FileNotFoundError)", all(refused) and T.run_dir(tmp, "zz-own") == tmp / "zz-own", refused)
lab = (HERE / "lab.py").read_text(encoding="utf-8")
check("lab.py imports train_trends and answers GET /train/trends with it", "import train_trends" in lab and 'url.path == "/train/trends"' in lab and "train_trends.of_run(" in lab)

print(f"\n{n_ok[0]} passed, {len(bad)} failed" + ("" if not bad else ": " + "; ".join(bad)))
sys.exit(1 if bad else 0)
