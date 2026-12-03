"""HERESY 3117: a run whose held-out is measured on a cadence of its own names no measure as a deleted save (lab/training.py gone(), saves_logged).
The live FTW-4.6B-P1.3-NAR-2026-11-27 measured every 63 steps and saved every 507, and its Epochs row said «79 deleted from disk» though it had
deleted nothing: 1816 took every step of val.json's history for a save. Here a run folder built from that run's own log (the cut kept for 3113,
test_trends_3113/p13nar-cut.jsonl.gz: every row that is not a step, verbatim, to step 5040), its val.json made of the log's measures; then a pause's
save off the grid, a line still being written, a resume with another save_every, a plugin's run that logs no saves, the Studio's own trainer (1816
as it was) and a carried start (1973). A kit of its own in a temporary folder: nothing of the Studio's is touched.
    python3 lab/test_gone_cadence_3117.py"""
import gzip
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import training  # noqa: E402

bad, n_ok = [], [0]


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:900] + ")"))
    if ok:
        n_ok[0] += 1
    else:
        bad.append(what)


def run_dir(kit, name, meta, val_steps=(), log_rows=None, saves=()):
    """a run folder as a trainer leaves it: run.json, output/RUN/val.json, log.jsonl when given, a numbered file for each save given"""
    d = training.paths(kit)["runs"] / name
    out = d / "output" / name
    out.mkdir(parents=True)
    json.dump(dict(meta, name=name), open(d / "run.json", "w", encoding="utf-8"))
    if val_steps:
        hist = [{"step": s, "flow": 0.9} for s in val_steps]
        json.dump({"history": hist, "start": {"step": 0, "flow": 0.91}, "best": hist[-1]}, open(out / "val.json", "w", encoding="utf-8"))
    if log_rows is not None:
        with open(d / "log.jsonl", "w", encoding="utf-8") as f:
            for r in log_rows:
                f.write(json.dumps(r) + "\n")
    for s in saves:
        save_file(d, name, s).write_bytes(b"x")
    return d


def save_file(d, name, s):
    return d / "output" / name / f"{name}_{s:09d}.safetensors"


def gone(kit, name):
    return [g["step"] for g in training.gone(kit, name)]


with tempfile.TemporaryDirectory() as t:
    kit = Path(t)

    # ---- 1. the live run's own log, cut at step 5040
    print("1. the live run's own log (FTW-4.6B-P1.3-NAR-2026-11-27, cut at step 5040): held-out every 63 steps, saves every 507")
    rows = [json.loads(ln) for ln in gzip.open(HERE / "test_trends_3113" / "p13nar-cut.jsonl.gz", "rt", encoding="utf-8")]
    measures = [r["step"] for r in rows if r["kind"] == "eval" and r["step"] > 0]
    logged = [r["step"] for r in rows if r["kind"] == "save"]
    check("the cut: 80 measures every 63 steps (63…5040), 9 saves every 507 (507…4563), none on the same step",
          measures == list(range(63, 5041, 63)) and logged == list(range(507, 4564, 507)) and not set(measures) & set(logged), (measures, logged))
    name = "probe-p13nar"
    meta = {"plugin": "grown", "no_adapter": True, "status": "running", "tracks": 2533, "steps": 10132, "step": 5040,
            "options": {"engine": "grown", "save_every": 507, "save_epochs": 0.2, "eval_epochs": 0.025, "steps_per_epoch": 2533}}
    d = run_dir(kit, name, meta, measures, rows, logged)
    cks = training.checkpoints(kit, name, d)
    check("its 9 saves listed as checkpoints", [c["step"] for c in cks] == logged, cks)
    check("1816 alone would have named its 80 measures as deleted saves (what the Epochs row showed)",
          len(set(measures) - {c["step"] for c in cks}) == 80)
    check("the log names its 9 saves (saves_logged)", training.saves_logged(d) == set(logged), training.saves_logged(d))
    check("none gone: no measure is taken for a save", gone(kit, name) == [], gone(kit, name))
    check("  nor with the checkpoints given, as runs() gives them", training.gone(kit, name, d, cks) == [])
    save_file(d, name, 1521).unlink()
    g = training.gone(kit, name)
    check("a save deleted (1521) is gone, with its epoch 0.6, and nothing else", g == [{"step": 1521, "epoch": 0.6}], g)

    # a pause's save off the grid, then more measures, and a line still being written
    with open(d / "log.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps({"kind": "step", "step": 5070, "loss": 0.88}) + "\n")
        f.write(json.dumps({"kind": "save", "step": 5070, "dir": f"training/{name}/step_000005070", "s": 4.6}) + "\n")
        f.write(json.dumps({"kind": "eval", "step": 5103, "flow": 0.9}) + "\n")
        f.write('{"kind": "save", "step": 5577')
    save_file(d, name, 5070).write_bytes(b"x")
    meta["step"] = 5103
    json.dump(dict(meta, name=name), open(d / "run.json", "w", encoding="utf-8"))
    json.dump({"history": [{"step": s, "flow": 0.9} for s in measures + [5103]]}, open(d / "output" / name / "val.json", "w", encoding="utf-8"))
    check("the log read on: a pause's save at 5070 (off the grid) counted, the measure at 5103 not, the line still written not yet",
          training.saves_logged(d) == set(logged) | {5070}, sorted(training.saves_logged(d)))
    check("  with its file there: still only 1521 gone", gone(kit, name) == [1521], gone(kit, name))
    save_file(d, name, 5070).unlink()
    check("  its file deleted: 1521 and 5070 gone", gone(kit, name) == [1521, 5070], gone(kit, name))
    with open(d / "log.jsonl", "a", encoding="utf-8") as f:
        f.write(', "dir": "x", "s": 4.6}\n')
    check("the line finished: its save at 5577 counted, its file not there, so gone", gone(kit, name) == [1521, 5070, 5577], gone(kit, name))

    # ---- 2. a resume with another save_every (FTW-4.6B-P1-2026-11-11's shape)
    print("2. a plugin's run resumed with another save_every: its log, not its run.json's grid")
    rows2 = [{"kind": "start", "step": 0}] + [{"kind": "save", "step": s} for s in (1930, 3860)] + \
            [{"kind": "resume", "step": 3860}] + [{"kind": "save", "step": s} for s in (5771, 7682)] + \
            [{"kind": "eval", "step": s, "flow": 0.9} for s in range(250, 8001, 250)]
    meta2 = {"plugin": "grown", "no_adapter": True, "tracks": 1930, "step": 8000, "options": {"save_every": 1930, "eval_epochs": 0.13}}
    run_dir(kit, "probe-resumed", meta2, range(250, 8001, 250), rows2, (1930, 3860, 5771, 7682))
    check("none gone: neither the grid's 5790 and 7720, where it saved no more, nor its measures", gone(kit, "probe-resumed") == [],
          gone(kit, "probe-resumed"))

    # ---- 3. a plugin's run that logs no saves
    print("3. a plugin's run with no log of its saves: its save_every alone")
    meta3 = {"plugin": "grown", "no_adapter": True, "tracks": 2533, "step": 2100, "options": {"save_every": 507, "eval_epochs": 0.025}}
    d3 = run_dir(kit, "probe-nolog", meta3, range(63, 2101, 63), None, (507, 1014, 1521, 2028))
    check("none gone: its 33 measures every 63 steps are no saves", gone(kit, "probe-nolog") == [], gone(kit, "probe-nolog"))
    save_file(d3, "probe-nolog", 1014).unlink()
    check("a save deleted (1014) is gone, alone", gone(kit, "probe-nolog") == [1014], gone(kit, "probe-nolog"))
    (d3 / "log.jsonl").write_text(json.dumps({"kind": "start", "step": 0}) + "\n" + json.dumps({"kind": "eval", "step": 63}) + "\n")
    check("a log that names no save yet: still its save_every alone", gone(kit, "probe-nolog") == [1014], gone(kit, "probe-nolog"))

    # ---- 4. the Studio's own trainer: 1816 as it was
    print("4. the Studio's own trainer, its held-out measured at each save: 1816 as it was")
    meta4 = {"tracks": 100, "step": 405, "options": {"save_every": 100, "save_epochs": 1}}
    d4 = run_dir(kit, "probe-own", meta4, (100, 200, 300, 400, 405), None, (100, 200, 300, 400, 405))
    check("none gone with every save there", gone(kit, "probe-own") == [], gone(kit, "probe-own"))
    save_file(d4, "probe-own", 200).unlink()
    save_file(d4, "probe-own", 405).unlink()
    check("a save on its save_every (200) and the last, off it but measured (405), both gone", gone(kit, "probe-own") == [200, 405],
          gone(kit, "probe-own"))

    # ---- 5. a carried start (1973) with a log
    print("5. a carried start (1973) holds for a logged run too")
    rows5 = [{"kind": "save", "step": s} for s in (507, 1014, 1521, 2028)]
    meta5 = {"plugin": "grown", "no_adapter": True, "tracks": 2533, "step": 2100, "options": {"save_every": 507}}
    d5 = run_dir(kit, "probe-carried", meta5, range(63, 2101, 63), rows5, (1521, 2028))
    check("without carried.json: the two saves its log names and the disk has not are gone", gone(kit, "probe-carried") == [507, 1014],
          gone(kit, "probe-carried"))
    json.dump({"from": "other/other_000001014.safetensors", "step": 1521}, open(d5 / "output" / "probe-carried" / "carried.json", "w"))
    check("carried in at 1521: none before it gone", gone(kit, "probe-carried") == [], gone(kit, "probe-carried"))

    # ---- 6. where the room reads it
    src = (HERE / "training.py").read_text(encoding="utf-8")
    check("runs() still gives each run gone() over its checkpoints", 'r["gone"] = gone(kit, d.name, d, r["checkpoints"])' in src)

print(f"\n{n_ok[0]} passed, {len(bad)} failed" + ("" if not bad else ": " + "; ".join(bad)))
sys.exit(1 if bad else 0)
