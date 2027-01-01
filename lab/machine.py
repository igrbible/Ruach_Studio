"""HERESY 1169 · 1304 (Viktor 10.10.2026: «Давай допишем при самом старте новой Студии сканирование устройств и выбор оптимальных
настроек для YuE2 BF16/кванта и для модели генерации обложек»): what the machine has, for the page's scan at a new studio's first
start (and Engine → Compute's «Scan the machine» after it): each card's name, memory and compute capability (Turing, 7.5, has no
BF16 tensor cores: BF16 runs there, slower than Q8_0), its VRAM limit (Engine → GPUs), the Studio's card. Imported by lab.py,
which adds the painter that fits (GET /machine)."""
import winx   # HERESY 2934


def _smi(fields):
    return winx.smi_rows(fields)                          # HERESY 3574


def cards():
    """[{index, name, total_mb, compute}]: compute «8.6», or None where the driver does not say it (an old nvidia-smi has no
    compute_cap: asked apart, so its absence costs only that). RuntimeError when nvidia-smi cannot be run at all."""
    rows = _smi("index,name,memory.total")
    out = [{"index": int(i), "name": n, "total_mb": int(t), "compute": None} for i, n, t in rows]
    try:
        cap = {int(i): c for i, c in _smi("index,compute_cap")}
        for c in out:
            c["compute"] = cap.get(c["index"]) or None
    except (RuntimeError, ValueError):
        pass
    return out


def has_bf16_cores(compute):
    """Ampere (8.0) and later do BF16 in their tensor cores; Turing (7.5) and older run it slower than Q8_0. None: unknown, so yes."""
    try:
        return float(compute) >= 8.0
    except (TypeError, ValueError):
        return True
