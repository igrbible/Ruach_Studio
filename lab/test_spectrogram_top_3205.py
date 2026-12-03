"""HERESY 3205: a take's spectrogram slice draws every band. The 2.1.0 Windows soak, round 7: librosa warned «Empty filters detected in mel frequency
basis» on every /spectrogram, the 64 bands going up to 16 kHz over a sound read at 22 050 Hz (its top 11 025 Hz), so the five highest were empty and
drew as dark rows. Here a take of noise at 44.1 kHz: the slice is made with warnings as errors (none comes), every row of the picture has light in it,
and the cache keys the new drawing apart from the old.   python3 lab/test_spectrogram_top_3205.py"""
import io
import sys
import tempfile
import warnings
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import takechanges  # noqa: E402

bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:400] + ")"))
    if not ok:
        bad.append(what)


import soundfile as sf  # noqa: E402
from PIL import Image  # noqa: E402

with tempfile.TemporaryDirectory() as tmp:
    take = Path(tmp) / "20261203-000000-spec"
    take.mkdir()
    sf.write(str(take / "audio.wav"), (np.random.default_rng(7).standard_normal((44100 * 4, 2)) * 0.2).astype(np.float32), 44100)
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        try:
            png, err = takechanges.spectrogram(take, 0, 4, 320, 128, Path(tmp) / "cache"), ""
        except Exception as e:  # noqa: BLE001
            png, err = b"", f"{type(e).__name__}: {e}"
    check("a slice of a 44.1 kHz take, warnings as errors: made, no «Empty filters» warning", png[:4] == b"\x89PNG" and not err, err)
    if png:
        img = np.asarray(Image.open(io.BytesIO(png)).convert("L"), dtype=np.float32)
        rows = img.mean(axis=1)
        check(f"  every row of the picture lit (white noise, the darkest row {rows.min():.0f} of 255 against the median {np.median(rows):.0f})",
              rows.min() > 0.5 * np.median(rows), rows[:12])
src = (HERE / "takechanges.py").read_text(encoding="utf-8")
check("the bands end at the sound's own top, and the cache keys this drawing apart from the old", "fmax=SR / 2" in src and "fmax=16000" not in src and
      "|top{SR // 2}" in src)
print("FAILED: " + ", ".join(bad) if bad else "all passed")
sys.exit(1 if bad else 0)
