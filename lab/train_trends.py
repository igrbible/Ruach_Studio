"""HERESY 3113 (Viktor 29.11.2026: «В Тренера можешь описать код, который будет просчитывать и измерять тренды? Можно отдельной кнопкой в оверлей с +2pt
размером шрифта выводить. Весьма полезно. Там есть у тебя таблица внизу страницы рана, но она сложна для чтения.»): a run's trends, read off its own logs
as numbers the Trainer's page says in words (heresy-train.js, «Trends»). Imported by lab.py: GET /train/trends?name=RUN.

  trends(rows, meta)  the pure part: a run's log rows (log.jsonl's own shape: kind start, step, eval, save, freeze, resume) and its run.json, to
                      - the held-out measures (flow; CE and KL where the run measures them), overall and each group: the first, the best and its step,
                        now; the change; the slope now (least squares, per 500 steps, over the last `window` measures) beside the first stretch's,
                        its standard error, and a verdict: improving (a new best within the last 3 measures), flattening (the best within the window),
                        plateau (no new best in the window) or rising (climbing clearly with the best behind: a warning). KL to the base is a distance,
                        not a loss: it moves away from the base, back toward it, or stays. A measure that stays the same to the last digit is said
                        frozen (its tower frozen, by the log's freeze or its rates at 0) or unchanged, never drawn as a flat trend
                      - the train loss over the same stretch, its mean and spread: the noise between batches
                      - the gradient norm (median), the skipped tracks, the learning rate of each tower now, its way and its end
                      - the step of the total, the trainer's seconds a step (median), the clock's pace over the measures (saves and measures in it),
                        the end as a time; the saves
  rows_of(d, meta)    a run folder's rows: its log.jsonl (the plugins' trainers); else val.json's measures and loss_log.db's steps (the Studio's own
                      trainer, AI-Toolkit), the rate from train.log's progress lines, the saves from their files
  of_run(d, job)      both, kept while the logs stand still

Nothing invented: what a run did not log is None, and the page says «not logged»; a 0 there would read as a measure (HERESY 3113's rule, after 2.8б).
A log that went back to an earlier save (a resume from step S after the run had gone past it) keeps the line it went on from: rows past S written before
the resume are left out."""
import json
import math
import re
import sqlite3
import threading
import time
from pathlib import Path

WINDOW = 8                 # the measures a slope stands on
RECENT = 3                 # «a new best within the last few measures»
RISE_MIN = 0.1             # rising is a warning only when now stands more than this many % above the best (and beyond twice the measures' scatter)
STILL = 0.5                # a measure whose tower is frozen and that moved less than this many % over the run stands still
STEPS_NO_EVAL = 500        # the train loss's stretch when the run has no held-out measures
PAUSE = 10.0               # a stretch of the clock this many times the middle one's pace is a pause between sittings, not steps
TOWER_OF = {"flow": "nar", "ce": "ar", "kl": "ar"}
KIND_OF = {"flow": "loss", "ce": "loss", "kl": "distance"}
TQDM_LR = re.compile(r"(\d+)/\d+ \[[^\]]*?lr: ([0-9.]+(?:e[+-]?\d+)?)")
SAVE_RE = re.compile(r"_(\d{6,})\.safetensors$")
NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$")


def _num(v):
    """a finite number, else None (a bool is not one)"""
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) else None


def _median(xs):
    xs = sorted(xs)
    n = len(xs)
    return None if not n else xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2


def _pct(a, b):
    """a against b, in % of b"""
    return None if a is None or b in (None, 0) else (a - b) / abs(b) * 100


def lineage(rows):
    """the rows of the line the run went on from: a start or resume at step S drops the step, eval and save rows past S written before it"""
    out = []
    for r in rows:
        k = r.get("kind")
        at = r.get("from_step") if k == "start" else r.get("step") if k == "resume" else None
        if isinstance(at, int) and not isinstance(at, bool) and at >= 0 and k in ("start", "resume"):
            out = [x for x in out if x.get("kind") not in ("step", "eval", "save") or not isinstance(x.get("step"), int) or x["step"] <= at]
        out.append(r)
    return out


def slope(pts):
    """least squares over (step, value) pairs: {per500, se500 (its standard error; None from fewer than 3), mean, n, from, to}, or None"""
    n = len(pts)
    if n < 2:
        return None
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    if sxx <= 0:
        return None
    b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx
    se = rsd = None
    if n > 2:
        ssr = sum((y - (my + b * (x - mx))) ** 2 for x, y in zip(xs, ys))
        rsd = math.sqrt(ssr / (n - 2))
        se = rsd / math.sqrt(sxx)
    return {"per500": b * 500, "se500": None if se is None else se * 500, "pct500": _pct(my + b * 500, my), "rsd": rsd, "mean": my, "n": n,
            "from": xs[0], "to": xs[-1]}


def _clear(s):
    """the slope is clearly away from 0: beyond twice its standard error (a perfect line counts as clear)"""
    return bool(s) and s["se500"] is not None and (s["se500"] == 0 and s["per500"] != 0 or s["se500"] > 0 and abs(s["per500"]) > 2 * s["se500"])


def _series(pts, kind, window, still=False):
    """one measure's way: the first, the best (a loss: its lowest, the first time reached), now, the changes, the slopes and the verdict.
    still: its tower is frozen, so a small move is not its own learning (the verdict «still» when it moved less than STILL % over the run)"""
    n = len(pts)
    first, now = pts[0], pts[-1]
    out = {"n": n, "first": first[1], "first_step": first[0], "now": now[1], "now_step": now[0], "change": now[1] - first[1],
           "change_pct": _pct(now[1], first[1])}
    lo, hi = min(v for _, v in pts), max(v for _, v in pts)
    out["range_pct"] = _pct(hi, lo) if lo > 0 else None
    rec = slope(pts[-window:]) if n >= 3 else None
    start = slope(pts[:window]) if n >= 2 * window else None
    out.update(recent=rec, start=start)
    out["pace"] = rec["per500"] / start["per500"] if rec and start and start["per500"] < 0 and rec["per500"] <= 0 and kind == "loss" else None
    if kind == "loss":
        bi = min(range(n), key=lambda i: (pts[i][1], i))
        out.update(best=pts[bi][1], best_step=pts[bi][0], best_age=n - 1 - bi, best_pct=_pct(pts[bi][1], first[1]), above_best_pct=_pct(now[1], pts[bi][1]))
        risen = out["above_best_pct"] is not None and out["above_best_pct"] > RISE_MIN and (not rec or rec["rsd"] is None or now[1] - pts[bi][1] > 2 * rec["rsd"])
        if n < 4 or not rec:
            out["verdict"] = "too_few"
        elif still and out["range_pct"] is not None and out["range_pct"] < STILL:
            out["verdict"] = "still"
        elif rec["per500"] > 0 and _clear(rec) and out["best_age"] >= RECENT and risen:
            out["verdict"] = "rising"
        elif rec["per500"] < 0 and _clear(rec) or out["best_age"] < RECENT and not (rec["per500"] > 0 and _clear(rec)):
            out["verdict"] = "improving"           # a new best within the last few measures (Viktor's «still improving»), or clearly falling now; its pace said beside
        elif out["best_age"] < min(window, n):
            out["verdict"] = "flattening"
        else:
            out["verdict"] = "plateau"
    else:
        out["verdict"] = ("too_few" if n < 4 or not rec else "still" if still and out["range_pct"] is not None and out["range_pct"] < STILL
                          else ("away" if rec["per500"] > 0 else "back") if _clear(rec) else "steady")
    return out


def _frozen_evidence(rows, tower):
    """(frozen now by the log, since which step or None): in the run's last sitting (the rows after its last start), a freeze row of the tower (its
    «since»), else every step row with the tower's rate at 0 (or ar_frozen for the AR). A tower frozen in an earlier sitting and learning again
    since is not frozen now"""
    last = max((i for i, r in enumerate(rows) if r.get("kind") == "start"), default=-1)
    sitting = rows[last + 1:]
    since = [r["since"] for r in sitting if r.get("kind") == "freeze" and str(r.get("tower") or "") == tower and isinstance(r.get("since"), int)]
    if since:
        return True, since[-1]
    steps = [r for r in sitting if r.get("kind") == "step"]
    key = "lr_" + tower
    if steps and all(r.get(key) is not None for r in steps) and all(_num(r.get(key)) == 0 for r in steps):
        return True, None
    if tower == "ar" and steps and all(r.get("ar_frozen") is True for r in steps):
        return True, None
    return False, None


def measure(evals, key, rows, window=WINDOW):
    """a held-out measure's trends, overall and each group: None when no measure of it holds a number"""
    pts = {}
    for e in evals:
        v = _num(e.get(key))
        if v is not None:
            pts[e["step"]] = v                         # a step measured twice: the later one
    pts = sorted(pts.items())
    if not pts:
        return None
    kind, tower = KIND_OF.get(key, "loss"), TOWER_OF.get(key, "")
    out = {"key": key, "kind": kind, "tower": tower, "frozen": None, "unchanged": None, "groups": []}
    last = pts[-1][1]
    tol = 1e-9 * max(1.0, abs(last))
    tail = 0
    for _, v in reversed(pts):
        if abs(v - last) > tol:
            break
        tail += 1
    by_log, since = _frozen_evidence(rows, tower)
    whole = tail == len(pts) and len(pts) >= 2
    # frozen: unchanged to the last digit since the freeze the log says (a measure taken after the freeze that still moved is not its tower's)
    if by_log and (whole or tail >= 3 and (since is None or pts[-tail - 1][0] <= since <= pts[-tail][0])):
        out["frozen"] = {"value": last, "evals": tail, "since": since, "whole": whole, "from": pts[-tail][0]}
        if not whole:
            out["before"] = _series(pts[:len(pts) - tail + 1], kind, window)   # up to the first measure at the frozen value
        out.update(n=len(pts), now=last, now_step=pts[-1][0], first=pts[0][1], first_step=pts[0][0])
        return out
    if tail >= 3:
        out["unchanged"] = {"value": last, "evals": tail, "from": pts[-tail][0]}
    still = by_log and (since is None or since <= pts[0][0])        # its tower frozen over all its measures, and yet they move a little
    out["tower_frozen"] = {"since": since} if still else None
    out.update(_series(pts, kind, window, still))
    names = []
    for e in evals:
        for g in (e.get("groups") or {}):
            if g not in names:
                names.append(g)
    for g in names:
        gp = {}
        for e in evals:
            v = _num(((e.get("groups") or {}).get(g) or {}).get(key))
            if v is not None:
                gp[e["step"]] = v
        gp = sorted(gp.items())
        if gp:
            out["groups"].append(dict(_series(gp, kind, window, still), name=str(g)))
    if kind == "loss":
        out["groups"].sort(key=lambda x: (x["change_pct"] if x["change_pct"] is not None else 1e9))     # the most gained first
    else:
        out["groups"].sort(key=lambda x: -abs(x["change_pct"] or 0))                                   # the most moved first
    return out


def _curve_end(curve):
    """a tower's rate curve as the run was given it ("5.7013:3e-05,9.7013:1e-05") → (its last rate, the epoch it reaches it), or (None, None)"""
    try:
        pts = [(float(a), float(b)) for a, b in (p.split(":") for p in str(curve or "").split(",") if ":" in p)]
    except ValueError:
        return None, None
    return (pts[-1][1], pts[-1][0]) if pts else (None, None)


def _way(steps, key, at):
    """the rate's way now: its value at the last step against 100 steps before (warming up while the warmup lasts)"""
    now = None
    for r in reversed(steps):
        now = _num(r.get(key))
        if now is not None:
            last = r["step"]
            break
    if now is None:
        return None
    was = None
    for r in reversed(steps):
        if r["step"] <= last - 100:
            was = _num(r.get(key))
            if was is not None:
                break
    if was is None or abs(now - was) <= 0.005 * max(abs(now), abs(was), 1e-30):
        way = "steady"
    else:
        way = "rising" if now > was else "falling"
    if at and last < at and way == "rising":
        way = "warmup"
    return {"now": now, "at": last, "way": way}


def _pace(timed, total, window_from):
    """the clock's seconds a step over (step, t) pairs from window_from on, pauses between sittings left out; the end from the last of them"""
    pts = sorted((s, t) for s, t in timed if s >= window_from)
    gaps = [(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:]) if b[0] > a[0] and b[1] > a[1]]
    if not gaps:
        return None
    mid = _median([dt / ds for ds, dt in gaps])
    kept = [(ds, dt) for ds, dt in gaps if dt / ds <= PAUSE * mid]
    steps = sum(ds for ds, _ in kept)
    if not steps:
        return None
    sps = sum(dt for _, dt in kept) / steps
    out = {"s": sps, "steps": steps, "from": pts[0][0], "to": pts[-1][0], "paused": len(gaps) - len(kept)}
    if total:
        out["end_at"] = pts[-1][1] + max(0, total - pts[-1][0]) * sps
        out["left_s"] = max(0, total - pts[-1][0]) * sps
    return out


def trends(rows, meta=None, window=WINDOW, live=None):
    """the pure part (see the module's words): rows as log.jsonl holds them, meta as run.json; → the numbers the page says"""
    meta = meta or {}
    rows = lineage([r for r in rows if isinstance(r, dict)])
    starts = [r for r in rows if r.get("kind") == "start"]
    st = starts[-1] if starts else {}
    args = st.get("args") if isinstance(st.get("args"), dict) else {}
    steps = [r for r in rows if r.get("kind") == "step" and isinstance(r.get("step"), int)]
    evals = [r for r in rows if r.get("kind") == "eval" and isinstance(r.get("step"), int)]
    status = str(meta.get("status") or "")
    live = status in ("running", "stopping", "pausing") if live is None else bool(live)
    out = {"name": meta.get("name"), "status": status, "live": live, "window": window, "missing": []}
    # where it stands
    total = st.get("total_steps") if isinstance(st.get("total_steps"), int) else meta.get("steps") if isinstance(meta.get("steps"), int) else None
    spe = st.get("steps_per_epoch") if isinstance(st.get("steps_per_epoch"), int) else (meta.get("options") or {}).get("steps_per_epoch") or meta.get("tracks")
    spe = spe if isinstance(spe, int) and spe > 0 else None
    e0 = _num(st.get("epoch0"))
    if e0 is None:
        e0 = _num((meta.get("options") or {}).get("epoch0"))
    step = steps[-1]["step"] if steps else meta.get("step") if isinstance(meta.get("step"), int) else None
    past = bool(step is not None and total and step > total * 1.01)       # a run gone on past its plan (one step over is its last save's count)
    out["progress"] = {"step": step, "total": total, "pct": min(100.0, step / total * 100) if step is not None and total and not past else None,
                       "per_epoch": spe, "past_total": past,
                       "epoch": step / spe if step is not None and spe else None, "epochs": total / spe if total and spe else None, "epoch0": e0 or None}
    # the held-out measures
    keys = [k for k in ("flow", "ce", "kl") if any(_num(e.get(k)) is not None for e in evals)]
    ms = [m for m in (measure(evals, k, rows, window) for k in keys) if m]
    every = _median([b["step"] - a["step"] for a, b in zip(evals, evals[1:]) if b["step"] > a["step"]]) if len(evals) > 1 else None
    out["held"] = {"evals": len({e["step"] for e in evals}), "every": every, "first_step": evals[0]["step"] if evals else None,
                   "last_step": evals[-1]["step"] if evals else None, "metrics": ms} if evals else None
    if not evals:
        out["missing"].append("held_out")
    # the stretch the step numbers stand on: the recent window's measures, else the last STEPS_NO_EVAL steps
    lead = next((m for m in ms if not m.get("frozen") and m.get("recent")), None)
    if lead:
        span_from = lead["recent"]["from"]
    elif step is not None:
        span_from = step - STEPS_NO_EVAL
    else:
        span_from = None
    tail = [r for r in steps if span_from is None or r["step"] > span_from]
    out["span"] = {"from": tail[0]["step"] if tail else None, "to": tail[-1]["step"] if tail else None, "steps": len(tail)}
    vals = [v for v in (_num(r.get("loss")) for r in tail) if v is not None]
    if len(vals) >= 2:
        mean = sum(vals) / len(vals)
        out["train"] = {"mean": mean, "sd": math.sqrt(sum((v - mean) ** 2 for v in vals) / (len(vals) - 1)), "median": _median(vals), "max": max(vals),
                        "n": len(vals), "from": tail[0]["step"], "to": tail[-1]["step"]}
    else:
        out["train"] = None
        out["missing"].append("loss")
    gn = [v for v in (_num(r.get("grad_norm")) for r in tail) if v is not None]
    out["grad"] = {"median": _median(gn), "max": max(gn), "n": len(gn)} if gn else None
    if not gn:
        out["missing"].append("grad_norm")
    sk = [r for r in steps if "skips" in r]
    if sk:
        n_tr = sum(len(r["skips"]) if isinstance(r["skips"], list) else int(_num(r["skips"]) or 0) for r in sk)
        out["skips"] = {"tracks": n_tr, "steps": sum(1 for r in sk if r["skips"]), "of": len(sk)}
    else:
        out["skips"] = None
        out["missing"].append("skips")
    ss = [v for v in (_num(r.get("s")) for r in tail) if v is not None]
    out["step_s"] = {"median": _median(ss), "n": len(ss)} if ss else None
    if not ss:
        out["missing"].append("step_s")
    # the clock: the measures' times (log.jsonl), else the steps' own (loss_log.db)
    timed = [(r["step"], r["t"]) for r in steps if _num(r.get("t")) is not None] or [(e["step"], e["t"]) for e in evals if _num(e.get("t")) is not None]
    pace = _pace(timed, total, span_from if span_from is not None else -1) if timed else None
    if pace and not live:
        pace.pop("end_at", None)
        pace.pop("left_s", None)
    out["pace"] = pace
    # the learning rate, each tower's when the run has towers
    warm = args.get("warmup") if isinstance(args.get("warmup"), int) else None
    towers = st.get("towers") if isinstance(st.get("towers"), dict) else {}
    lrs = []
    for name in sorted(towers) if towers else []:
        end, at = _curve_end((towers[name] or {}).get("curve"))
        w = _way(steps, "lr_" + name, warm)
        seen = [_num(r.get("lr_" + name)) for r in steps if r.get("lr_" + name) is not None]
        lrs.append(dict(w or {"now": None, "at": None, "way": None}, tower=name, end=end, end_epoch=at,
                        frozen=bool(w and w["now"] == 0), throughout=bool(seen) and all(v == 0 for v in seen)))
    if not lrs:
        w = _way(steps, "lr", warm)
        if w:
            lrs.append(dict(w, tower="", end=None, end_epoch=None, frozen=False, throughout=False))
    out["lr"] = lrs or None
    if not lrs:
        out["missing"].append("lr")
    # the saves
    sv = sorted({r["step"] for r in rows if r.get("kind") == "save" and isinstance(r.get("step"), int)})
    every_save = st.get("save_every") if isinstance(st.get("save_every"), int) and st.get("save_every") > 0 else None
    out["saves"] = {"n": len(sv), "steps": sv, "last": sv[-1] if sv else None, "every": every_save,
                    "next": (((step or 0) // every_save) + 1) * every_save if every_save and live and step is not None and (not total or step < total) else None}
    return out


# ---- reading a run's rows -------------------------------------------------------------------------------------------------------------------

STEP_KEEP = ("kind", "step", "loss", "lr", "lr_ar", "lr_nar", "grad_norm", "s", "skips", "ar_frozen", "t")


def _from_jsonl(path):
    """log.jsonl's rows; a step row keeps only what trends reads (a 62 000-step log is 20 MB of text)"""
    rows = []
    with open(path, "rb") as f:
        for ln in f:
            if not ln.strip():
                continue
            try:
                r = json.loads(ln)
            except ValueError:
                continue                                   # a line cut by a write in progress
            if not isinstance(r, dict):
                continue
            if r.get("kind") == "step":
                r = {k: r[k] for k in STEP_KEEP if k in r}
            elif r.get("kind") == "start":
                r = {k: v for k, v in r.items() if k not in ("ranks", "init_keys")}
            rows.append(r)
    return rows


def _db_rows(db):
    """loss_log.db's steps (the Studio's own trainer, AI-Toolkit): the loss, the gradient norm where logged, the wall time; copied first in short
    steps (HERESY 1507: a long read lock once stopped a run's commit), read from the copy"""
    src = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=5)
    con = sqlite3.connect(":memory:")
    t0 = time.monotonic()

    class Again(Exception):
        pass

    def slow(status, remaining, total):
        if time.monotonic() - t0 > 3.0:
            raise Again()
    try:
        src.backup(con, pages=256, sleep=0.002, progress=slow)
    except Again:
        con.close()
        con = sqlite3.connect(":memory:")
        src.backup(con)
    src.close()
    by = {}
    for step, key, v in con.execute("SELECT step, key, value_real FROM metrics WHERE value_real IS NOT NULL AND key IN ('loss/loss', 'grad/norm')"):
        by.setdefault(step, {})["loss" if key == "loss/loss" else "grad_norm"] = v
    for step, t in con.execute("SELECT step, wall_time FROM steps WHERE wall_time IS NOT NULL"):
        by.setdefault(step, {})["t"] = t
    con.close()
    return [dict(v, kind="step", step=int(s)) for s, v in sorted(by.items())]


def _train_log_lr(path):
    """the rate each step used, from the trainer's progress lines in train.log («lr: 1.0e-04»), its last 512 KiB"""
    try:
        with open(path, "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - 524288))
            text = f.read().decode("utf-8", "replace")
    except OSError:
        return {}
    return {int(m.group(1)): float(m.group(2)) for m in TQDM_LR.finditer(text)}


def rows_of(d, meta=None):
    """(rows, where they were read from) for a run folder"""
    d = Path(d)
    name = (meta or {}).get("name") or d.name
    if (d / "log.jsonl").is_file():
        return _from_jsonl(d / "log.jsonl"), ["log.jsonl"]
    rows, said = [], []
    out = d / "output" / name
    vj = out / "val.json"
    if vj.is_file():
        try:
            v = json.loads(Path(vj).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            v = {}
        for h in ([v["start"]] if isinstance(v.get("start"), dict) else []) + [h for h in v.get("history") or [] if isinstance(h, dict)]:
            if not isinstance(h.get("step"), int):
                continue
            e = {"kind": "eval", "step": h["step"], "flow": h.get("flow"), "ce": h.get("ar_ce", h.get("ce")), "kl": h.get("kl")}
            if isinstance(h.get("groups"), dict):
                e["groups"] = {g: {"flow": (x or {}).get("flow"), "ce": (x or {}).get("ar_ce", (x or {}).get("ce")), "kl": (x or {}).get("kl")}
                               for g, x in h["groups"].items() if isinstance(x, dict)}
            rows.append(e)
        said.append("val.json")
    db = out / "loss_log.db"
    if db.is_file():
        try:
            steps = _db_rows(db)
        except sqlite3.Error:
            steps = []
        lr = _train_log_lr(d / "train.log")
        for r in steps:
            if r["step"] in lr:
                r["lr"] = lr[r["step"]]
        rows += steps
        said.append("loss_log.db")
        if lr:
            said.append("train.log")
    if out.is_dir():
        for f in out.glob(name + "_*.safetensors"):
            m = SAVE_RE.search(f.name)
            if m:
                rows.append({"kind": "save", "step": int(m.group(1))})
    rows.sort(key=lambda r: (r.get("step") if isinstance(r.get("step"), int) else -1, 0 if r.get("kind") == "step" else 1))
    return rows, said


CACHE = {}
CACHE_LOCK = threading.Lock()


def _stamp(d, name):
    out = []
    for f in (d / "run.json", d / "log.jsonl", d / "output" / name / "val.json", d / "output" / name / "loss_log.db",
              d / "output" / name / "loss_log.db-wal", d / "train.log"):
        try:
            s = f.stat()
            out.append((s.st_ino, s.st_size, s.st_mtime_ns))
        except OSError:
            out.append(None)
    return tuple(out)


def run_dir(runs, name):
    """a run's folder by its name, or FileNotFoundError said in words"""
    name = str(name or "")
    if not NAME_RE.match(name) or not (Path(runs) / name / "run.json").is_file():
        raise FileNotFoundError(f"no run named {name or '(none)'}")
    return Path(runs) / name


def of_run(d, job=None, now=None):
    """a run's trends as the page asks for them: run.json with what its watcher knows now (job: training.RUNS[name]), its rows, the numbers;
    the same answer again while its logs stand still"""
    d = Path(d)
    meta = json.loads(Path(d / "run.json").read_text(encoding="utf-8"))
    if job:
        meta.update({k: job[k] for k in ("status", "step") if job.get(k) is not None})
    name = meta.get("name") or d.name
    key = (str(d), _stamp(d, name), meta.get("status"))
    with CACHE_LOCK:
        hit = CACHE.get(str(d))
    if hit and hit[0] == key:
        return dict(hit[1], t=now or time.time())
    rows, said = rows_of(d, meta)
    out = trends(rows, meta)
    out["read"] = said
    with CACHE_LOCK:
        CACHE[str(d)] = (key, out)
        if len(CACHE) > 16:
            CACHE.pop(next(iter(CACHE)))
    return dict(out, t=now or time.time())
