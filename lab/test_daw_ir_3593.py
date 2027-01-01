"""HERESY 3593 (the rehearsal of the Windows package, 30.12.2026: the first GET /daw/ir after an install took 76 s, then 103 s in another folder, milliseconds
afterwards): the DAW's room is made without scipy, whose hundred compiled files were loaded, and looked at by Windows one by one, for a single one-pole filter;
and it is the same room, to the bit.
    .venv/bin/python lab/test_daw_ir_3593.py"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np  # noqa: E402
bad = 0


def check(what, ok, got=""):
    global bad
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else f"  ({got})"))
    bad += not ok


r = subprocess.run([sys.executable, "-c", "import sys, time; sys.path.insert(0, sys.argv[1]); import daw_mix; t = time.time(); n = len(daw_mix.ir_wav(48000, 'hall'))\n"
                    "print(n, round(time.time() - t, 2), sorted({m.split('.')[0] for m in sys.modules} & {'scipy', 'librosa', 'torch', 'numba'}))", str(HERE)], capture_output=True, text=True)
check("the hall's impulse in a fresh Python: no scipy, librosa or torch is loaded for it", r.returncode == 0 and r.stdout.strip().endswith("[]"), r.stdout + r.stderr[-300:])
from scipy.signal import lfilter  # noqa: E402
from plenio_core.audio.effects import REVERB_PRESETS, _one_pole, impulse_response  # noqa: E402
x = np.random.default_rng(3593).standard_normal(60000)
check("the filter is scipy's own to the bit", all(np.array_equal(_one_pole(x, a), lfilter([1.0 - a], [1.0, -a], x)) for a in (0.0, 0.2, 0.45, 0.6, 0.95)))
for n, p in REVERB_PRESETS.items():
    ir = impulse_response(48000, seed=0, rt60=p["rt60"], damping=p["damping"], pre_delay_ms=p["pre_delay_ms"])
    check(f"the {n}: two sides of unit energy", ir.shape[0] == 2 and np.allclose((ir ** 2).sum(axis=1), 1.0, atol=1e-3), (ir ** 2).sum(axis=1))
print("all passed" if not bad else f"{bad} FAILED")
sys.exit(1 if bad else 0)
