"""HERESY 3448 · the frame hum on a short take (the 2.2.0 Windows CI: «inspect failed: ValueError: zero-size array to reduction operation maximum» on
a 4 s take): the Artifacts node reads a take under lowhum.MIN_S seconds without the bass hum and says why, every other reading kept; from MIN_S on it
reads the hum; a line with no bin under it is nan, never a level.
    python3 lab/test_lowhum_short_3448.py"""
import json, subprocess, sys, tempfile
from pathlib import Path
import numpy as np
import soundfile as sf
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import lowhum as LH
fails = 0
def check(name, ok, detail=""):
    global fails
    print(("PASS  " if ok else "FAIL  ") + name + ("" if ok else f"  ({detail})"))
    fails += 0 if ok else 1
SR = 48000
tmp = Path(tempfile.mkdtemp(prefix="lowhum3448-"))
def node(secs):
    t = np.arange(int(secs * SR)) / SR
    sf.write(str(tmp / f"s{secs}.wav"), np.stack([0.3 * np.sin(2 * np.pi * 440 * t)] * 2, 1), SR, subtype="PCM_24")
    p = subprocess.run([sys.executable, str(HERE / "inspect_job.py"), str(tmp / f"s{secs}.wav"), str(tmp / f"s{secs}.json")], capture_output=True, text=True, timeout=300)
    return p.returncode, (json.loads((tmp / f"s{secs}.json").read_text()) if p.returncode == 0 else {}), p.stderr.strip().splitlines()[-1:] 
rc, R, err = node(4)
check("a 4 s take is inspected whole (it failed the whole inspection)", rc == 0 and "lufs" in json.dumps(R), (rc, err))
check("  its bass hum unread and said why, not read as no hum", (R.get("lowhum") or {}).get("mean_db") is None and "shorter than" in (R.get("lowhum") or {}).get("why", ""), R.get("lowhum"))
check("  the frame buzz still read", (R.get("framebuzz") or {}).get("mean_db") is not None, R.get("framebuzz"))
rc, R, err = node(LH.MIN_S + 1)
check(f"a {LH.MIN_S + 1} s take reads its bass hum", rc == 0 and (R.get("lowhum") or {}).get("mean_db") is not None and "why" not in R["lowhum"], (rc, err, R.get("lowhum")))
f = np.fft.rfftfreq(4 * SR, 1 / SR); X = np.ones_like(f)
check("a line where no bin stands is nan", np.isnan(LH._line(X[f < 320], f[f < 320], 330.0)))
print("all passed" if not fails else f"{fails} failed")
sys.exit(1 if fails else 0)
