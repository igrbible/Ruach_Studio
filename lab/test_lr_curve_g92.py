"""G9-2: the LR curve by points «epoch → LR», a tower each (lab/trainer/lr_curve.py), the trainer's rate at each step (train.py's lines, run here as
the loop runs them), the guard 1e-6…1e-4 refused in words, the lab's run.json and config.json keeping the curve, an old run as before.
Run: .venv/bin/python lab/test_lr_curve_g92.py"""
import ast
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "trainer"))
import lr_curve as C  # noqa: E402
import training  # noqa: E402

bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:300] + ")"))
    if not ok:
        bad.append(what)


def refused(raw, tower="ar"):
    try:
        C.points(raw, tower)
    except ValueError as e:
        return str(e)
    return ""


# the points and the guard
check("text and pairs read alike, sorted by epoch", C.points("2:5e-5, 0:1e-4; 4:1e-5") == [[0.0, 1e-4], [2.0, 5e-5], [4.0, 1e-5]]
      and C.points([[4, 1e-5], [0, 1e-4]]) == [[0.0, 1e-4], [4.0, 1e-5]] and C.points([{"epoch": 1, "lr": 2e-5}]) == [[1.0, 2e-5]])
check("none: an empty curve (the tower learns as before)", C.points("") == [] and C.points(None) == [] and C.points([]) == [] and C.curves(None) == {"ar": [], "nar": []})
check("the guard's edges taken: 1e-6 and 1e-4 themselves", C.points("0:1e-6, 1:1e-4") == [[0.0, 1e-6], [1.0, 1e-4]])
w = refused("0:2e-4")
check("a rate over 1e-4 refused in words, naming the half, the epoch and the range", "music half" in w and "epoch 0" in w and "1e-6…1e-4" in w and "0.0002" in w, w)
w = refused("0:1e-4, 3:5e-7", "nar")
check("a rate under 1e-6 refused, the sound half named", "sound half" in w and "epoch 3" in w and "1e-6…1e-4" in w, w)
check("not epoch:rate, an epoch outside 0…1000, an epoch twice, 33 points, a word for a number: each refused in words",
      "is not «epoch:rate»" in refused("1e-4") and "outside 0…1000" in refused("-1:1e-4") and "outside 0…1000" in refused("1001:1e-4")
      and "twice" in refused("1:1e-4, 1:5e-5") and "at most 32" in refused([[i, 1e-5] for i in range(33)]) and refused("one:1e-4") and refused("1:fast")
      and refused([[1, float("nan")]]), [refused("1e-4"), refused("1:fast")])
try:
    C.curves({"ar": "0:1e-4", "embed": "0:1e-5"})
    check("a tower that is neither half refused", False, "taken")
except ValueError as e:
    check("a tower that is neither half refused", "only ar and nar" in str(e), e)

# smooth between points: a half cosine in log space
p = C.points("0:1e-4, 2:1e-6")
check("at the points their rates; before the first the first's, after the last the last's", C.at(p, 0) == 1e-4 and C.at(p, 2) == 1e-6 and C.at(p, -1) == 1e-4 and C.at(p, 9) == 1e-6)
check("half-way: the geometric middle (1e-5), each decade as long", math.isclose(C.at(p, 1.0), 1e-5, rel_tol=1e-9))
check("smooth at a point: next to it the rate has barely moved (no corner), in the middle it moves fastest",
      abs(math.log10(C.at(p, 0.01)) + 4) < 1e-3 and abs(math.log10(C.at(p, 1.99)) + 6) < 1e-3
      and abs(math.log10(C.at(p, 1.01)) - math.log10(C.at(p, 0.99))) > 10 * abs(math.log10(C.at(p, 0.02)) - math.log10(C.at(p, 0.0))))
check("every value between points stays inside the guard", all(1e-6 * (1 - 1e-12) <= C.at(C.points("0:1e-4, 1:1e-6, 2:1e-4, 3:3e-5"), e / 100) <= 1e-4 * (1 + 1e-12) for e in range(0, 400)))
check("the card's words: «0→1e-4 · 2→1e-6»", C.say(p) == "0→1e-4 · 2→1e-6", C.say(p))

# the trainer's rate at each step: train.py's own lines for the two groups, run as the loop runs them
src = (HERE / "trainer/train.py").read_text(encoding="utf-8")
tree = ast.parse(src)
fns = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in ("tail_lr", "tail_start")}
ns = {}
exec(compile(ast.Module(body=list(fns.values()), type_ignores=[]), "train.py", "exec"), ns)
lines = src.splitlines()
a = next(i for i, ln in enumerate(lines) if "ep_now = step / float(epoch_tracks)" in ln)
b = next(i for i in range(a, a + 20) if "opt.step()" in lines[i])
body = "\n".join(ln[12:] for ln in lines[a:b])                          # the loop's lines as they are, out of their indentation
check("train.py sets each tower's group from its curve, the AR still at multiplier 0", "opt.param_groups[0][\"lr\"] = nar_now" in body and "opt.param_groups[1][\"lr\"] = ar_now" in body, body)


class Opt:
    def __init__(self):
        self.param_groups = [{"lr": None}, {"lr": None}]


def rates(cfg, step, epoch_tracks):
    o = Opt()
    lr = cfg["lr"]
    env = {"step": step, "epoch_tracks": epoch_tracks, "cfg": cfg, "curve": C.curves(cfg.get("lr_curve")), "lr_curve": C, "opt": o,
           "lr_now": ns["tail_lr"](lr, step, cfg["steps"], ns["tail_start"](cfg), cfg.get("lr_tail_floor", 0.0))}
    exec(body, env)
    return o.param_groups[1]["lr"], o.param_groups[0]["lr"], env["lr_now"]     # AR, NAR, the progress line's


cfg = {"lr": 1e-4, "steps": 4000, "steps_per_epoch": 1000, "ar_lr_multiplier": 0.5, "lr_tail_epochs": 0.0, "lr_tail_floor": 0.0,
       "lr_curve": {"ar": [[0, 5e-5], [2, 1e-5]], "nar": [[0, 1e-4], [1, 1e-4], [4, 1e-6]]}}
got = [rates(cfg, s, 1000) for s in (0, 1000, 2000, 2500, 4000)]
check("given points, the expected rate each step for each tower: AR 5e-5 → 1e-5 by epoch 2, NAR 1e-4 held to 1 then down to 1e-6 at 4",
      math.isclose(got[0][0], 5e-5) and math.isclose(got[0][1], 1e-4) and math.isclose(got[1][0], math.sqrt(5e-5 * 1e-5)) and math.isclose(got[1][1], 1e-4)
      and math.isclose(got[2][0], 1e-5) and math.isclose(got[2][1], C.at(cfg["lr_curve"]["nar"], 2.0)) and math.isclose(got[3][0], 1e-5)
      and math.isclose(got[4][1], 1e-6) and math.isclose(got[4][2], 1e-6), got)
check("  the curve's rate as it is: not × √batch, not × the AR multiplier, not faded", math.isclose(rates(dict(cfg, lr_tail_epochs=1.0), 4000, 1000)[0], 1e-5)
      and math.isclose(rates(dict(cfg, lr=4e-4), 0, 1000)[0], 5e-5))
one = dict(cfg, lr_curve={"nar": [[0, 2e-5]]})
check("a tower without a curve learns as before: the AR at lr × multiplier beside the NAR's curve", math.isclose(rates(one, 2000, 1000)[0], 5e-5)
      and math.isclose(rates(one, 2000, 1000)[1], 2e-5))
old = dict(cfg, lr_curve={}, lr_tail_epochs=1.0)
check("no curve at all: as before (the rate, the AR at half, the fade over the last epoch)", rates(old, 0, 1000)[:2] == (5e-5, 1e-4)
      and math.isclose(rates(old, 3500, 1000)[1], 5e-5) and math.isclose(rates(old, 3500, 1000)[0], 2.5e-5))
check("the AR frozen (multiplier 0, the sound half's phase) stays still under its curve", rates(dict(cfg, ar_lr_multiplier=0.0), 1000, 1000)[0] == 0.0)
check("each step's two rates go to log.jsonl as a step line (lr_ar, lr_nar) the Telemetry's chart reads", '"kind": "step", "step": step, "lr_ar": ar_now, "lr_nar": nar_now' in src
      and training._jsonl_step(json.dumps({"kind": "step", "step": 7, "lr_ar": 1e-5, "lr_nar": 2e-5}).encode()) == [("lr_ar", 7, 1e-5), ("lr_nar", 7, 2e-5)])

# the lab: refused in words before anything is written; run.json and config.json keep the curve; an old run.json reads as before
kit = Path(tempfile.mkdtemp())
P = training.paths(kit)
(P["prepared"] / "set1").mkdir(parents=True)
(P["prepared"] / "set1" / "dataset.json").write_text(json.dumps({"tracks": [{"name": f"t{i}"} for i in range(10)]}), encoding="utf-8")
(P["models"] / "checkpoints").mkdir(parents=True, exist_ok=True)
(P["models"] / "checkpoints" / "yue2_3b_bf16.safetensors").write_bytes(b"x")
calls = []


class Done:
    def __init__(self, rc, out=""):
        self.returncode, self.stdout, self.stderr = rc, out, "stand-in: no unit started"


def fake_run(cmd, **kw):
    calls.append(cmd)
    return Done(1) if cmd and cmd[0] == "systemd-run" else Done(0, "inactive")


training.subprocess.run = fake_run
pick = lambda need, role: (1, 24000)  # noqa: E731
try:
    training.train(kit, {"dataset": "set1", "name": "bad-curve", "base": "YuE2-3B", "steps": 10, "lr_curve": {"nar": "0:1e-4, 2:2e-4"}}, pick)
    check("the lab refuses a point over the guard", False, "taken")
except ValueError as e:
    check("the lab refuses a point over the guard, in words, before the run's folder is written", "sound half" in str(e) and "1e-6…1e-4" in str(e)
          and not (P["runs"] / "bad-curve").exists() and not any(c[0] == "systemd-run" for c in calls), e)
try:
    training.train(kit, {"dataset": "set1", "name": "good-curve", "base": "YuE2-3B", "steps": 20, "lr_curve": {"ar": "0:5e-5, 2:1e-5", "nar": [[0, 1e-4], [2, 1e-6]]}}, pick)
except RuntimeError:
    pass                                               # the stand-in's systemd-run failed after the run was written: what is checked
d = P["runs"] / "good-curve"
meta = json.loads((d / "run.json").read_text(encoding="utf-8")) if (d / "run.json").is_file() else {}
conf = json.loads((d / "config.json").read_text(encoding="utf-8")) if (d / "config.json").is_file() else {}
want = {"ar": [[0.0, 5e-5], [2.0, 1e-5]], "nar": [[0.0, 1e-4], [2.0, 1e-6]]}
check("run.json keeps the curve in its options, config.json hands it to the trainer", (meta.get("options") or {}).get("lr_curve") == want and conf.get("lr_curve") == want, (meta.get("options", {}).get("lr_curve"), conf.get("lr_curve")))
try:
    training.train(kit, {"dataset": "set1", "name": "no-curve", "base": "YuE2-3B", "steps": 20}, pick)
except RuntimeError:
    pass
m0 = json.loads((P["runs"] / "no-curve" / "run.json").read_text(encoding="utf-8"))
c0 = json.loads((P["runs"] / "no-curve" / "config.json").read_text(encoding="utf-8"))
check("a run without a curve: none in its options, none handed to the trainer (as before)", m0["options"].get("lr_curve") == {} and "lr_curve" not in c0, (m0["options"].get("lr_curve"), c0.keys()))
oldrun = P["runs"] / "old-run"
oldrun.mkdir(parents=True)
(oldrun / "run.json").write_text(json.dumps({"name": "old-run", "dataset": "set1", "status": "done", "steps": 20, "tracks": 10,
                                             "options": {"lr": 1e-4, "ar_lr_multiplier": 0.5, "rank": 32}}), encoding="utf-8")
try:
    r = training._meta(oldrun)
    check("an old run.json (no curve) reads as before", r.get("options", {}).get("lr") == 1e-4 and "lr_curve" not in r.get("options", {}), r)
except Exception as e:  # noqa: BLE001
    check("an old run.json (no curve) reads as before", False, e)
# the verifier of 04.12: the curve's epoch is the lab's (the saves' chips e1, e2 and the LR's tail: step / the set's weighted tracks, the
# held-out share inside it), not the loop's own list without the held-out; the loop's list only where the lab gave no count
ln = next(x.strip() for x in lines if x.strip().startswith("epoch_tracks = "))
e1 = {"cfg": {"steps_per_epoch": 1000}, "order": list(range(980))}
e0 = {"cfg": {"steps_per_epoch": 0}, "order": list(range(980))}
exec(ln, e1)
exec(ln, e0)
check("the curve counts an epoch as the lab does: 1000 weighted tracks (980 trained, 20 held out) make an epoch of 1000 steps; no count from the lab, the loop's 980",
      e1["epoch_tracks"] == 1000 and e0["epoch_tracks"] == 980, (ln, e1.get("epoch_tracks"), e0.get("epoch_tracks")))
check("  the lab hands the trainer that count: config.json's steps_per_epoch is run.json's tracks (what the chips divide by)",
      conf.get("steps_per_epoch") == meta.get("tracks") and int(meta.get("tracks") or 0) > 0, (conf.get("steps_per_epoch"), meta.get("tracks")))
print("test_lr_curve_g92: " + ("all passed" if not bad else f"{len(bad)} FAILED"))
sys.exit(1 if bad else 0)
