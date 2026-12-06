"""G9-2 (PLAN, Заказы 16.11.2026, «2.1.0 готова к нулевому дню 4.6B»: «в сетапе рана — кривая LR по точкам «эпоха → LR» отдельно для AR и NAR,
между точками плавно, сторож держит каждое значение в 1e-6…1e-4 (публично, и для LoRA)»): a learning-rate curve by points, one a tower.

A curve is a list of points [epoch, lr]: epoch 0…1000, lr 1e-6…1e-4 (the guard: a point outside is refused in words, never clamped), at most
32 points, no epoch twice. Between two points the rate goes on a half cosine in log space (smooth at each point: it leaves one and comes to
the next with no slope, and a fall from 1e-4 to 1e-6 spends as long on each decade); before the first point the first's rate, after the last
the last's. A tower with a curve takes the curve's rate at each step as it is (no √batch, no AR multiplier, no fade: the curve is the whole
schedule, and every value it gives stays inside the guard); a tower without one learns as before. Used by the lab (training.py: the run's
options, run.json) and the trainer (train.py: the rate of each step)."""
import math

LO, HI = 1e-6, 1e-4
MAX_POINTS = 32
MAX_EPOCH = 1000.0
TOWERS = ("ar", "nar")


def _num(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def points(raw, tower="ar"):
    """[[epoch, lr], ...] sorted by epoch, or [] for none; ValueError in words for a curve the guard refuses. raw: a list of [epoch, lr] pairs
    (or {"epoch", "lr"} objects), or the text «0:1e-4, 2:5e-5» (pairs split by commas or semicolons, epoch and rate by a colon)."""
    name = "the music half's (AR)" if tower == "ar" else "the sound half's (NAR)"
    if raw is None or raw == "" or raw == []:
        return []
    if isinstance(raw, str):
        pairs = []
        for part in [p.strip() for p in raw.replace(";", ",").split(",") if p.strip()]:
            if ":" not in part:
                raise ValueError(f"{name} LR curve: «{part}» is not «epoch:rate» (for example 0:1e-4, 2:5e-5)")
            a, b = part.split(":", 1)
            pairs.append([a.strip(), b.strip()])
        raw = pairs
    if not isinstance(raw, (list, tuple)):
        raise ValueError(f"{name} LR curve: a list of «epoch:rate» points")
    out = []
    for p in raw:
        e, lr = (p.get("epoch"), p.get("lr")) if isinstance(p, dict) else (p[0], p[1]) if isinstance(p, (list, tuple)) and len(p) == 2 else (None, None)
        e, lr = _num(e), _num(lr)
        if e is None or lr is None:
            raise ValueError(f"{name} LR curve: a point is not «epoch:rate» ({p!r})")
        if e < 0 or e > MAX_EPOCH:
            raise ValueError(f"{name} LR curve: epoch {e:g} is outside 0…{MAX_EPOCH:g}")
        if lr < LO * (1 - 1e-9) or lr > HI * (1 + 1e-9):
            raise ValueError(f"{name} LR curve: the rate at epoch {e:g}, {lr:.3g}, is outside 1e-6…1e-4 (the guard keeps every value of the curve there)")
        out.append([e, lr])
    if len(out) > MAX_POINTS:
        raise ValueError(f"{name} LR curve: {len(out)} points, at most {MAX_POINTS}")
    out.sort(key=lambda x: x[0])
    for a, b in zip(out, out[1:]):
        if a[0] == b[0]:
            raise ValueError(f"{name} LR curve: epoch {a[0]:g} twice")
    return out


def curves(raw):
    """{"ar": points, "nar": points} of a run's lr_curve option (each tower's own; an empty one: that tower learns as before); ValueError in words."""
    if not raw:
        return {"ar": [], "nar": []}
    if not isinstance(raw, dict):
        raise ValueError("the LR curve: one for each half, {ar: [...], nar: [...]}")
    left = set(raw) - set(TOWERS)
    if left:
        raise ValueError(f"the LR curve: only ar and nar, not {', '.join(sorted(map(str, left)))}")
    return {t: points(raw.get(t), t) for t in TOWERS}


def at(pts, epoch):
    """The rate at an epoch (a float, steps / steps_per_epoch) on a curve's points: a half cosine in log space between two points, flat outside."""
    if not pts:
        return None
    if epoch <= pts[0][0]:
        return pts[0][1]
    if epoch >= pts[-1][0]:
        return pts[-1][1]
    for (e0, r0), (e1, r1) in zip(pts, pts[1:]):
        if e0 <= epoch <= e1:
            w = (1.0 - math.cos(math.pi * (epoch - e0) / (e1 - e0))) / 2.0
            return math.exp(math.log(r0) + w * (math.log(r1) - math.log(r0)))
    return pts[-1][1]


def say(pts):
    """«0→1e-4 · 2→5e-5» for a run's card and its log."""
    return " · ".join(f"{e:g}→{lr:.0e}".replace("e-0", "e-") for e, lr in pts)
