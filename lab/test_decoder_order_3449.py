"""HERESY 3449 · the engine\x27s default decoder is the first --vae its starter gives: start.sh (Linux, the AppImage) and launcher/start.py
(Windows, macOS) give our x3 decoders in one order, x3 v2 first (Viktor 13.12.2026: «1. U1+D256… 2. x3-v2… 3. x3-v3.1»). In 2.2.0\x27s
Windows soak start.py still put v1 first, as before 3431, and a CPU song on the 4.6B was decoded by x3 v1 with x3 v2 beside it.
    python3 lab/test_decoder_order_3449.py"""
import re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
fails = 0
def check(name, ok, detail=""):
    global fails
    print(("PASS  " if ok else "FAIL  ") + name + ("" if ok else f"  ({detail})"))
    fails += 0 if ok else 1
def first(p, pattern):
    for q in (ROOT / "heresy" / "root" / p, ROOT / p):
        if q.is_file():
            m = re.search(pattern, q.read_text(encoding="utf-8"), re.M)
            return m.group(1) if m else None, q
    return None, None
sh, f1 = first("start.sh", r"^for rs in ([^;]+); do \[ -f \"\$RS_ENGINE_VAE/YuE2-VAE-RS-x3_")
py, f2 = first("launcher/start.py", r"^\s*for rs in \(([^)]*)\):\s*$")
sh = sh.split() if sh else []
py = re.findall(r"\"([^\"]+)\"", py or "")
check("start.sh gives x3 v2 first", sh[:1] == ["v2"], (f1, sh))
check("launcher/start.py gives x3 v2 first", py[:1] == ["v2"], (f2, py))
check("both give the published decoders in one order (v2, v3.1, v3.2, v1)", [r for r in sh if r in py] == py == ["v2", "v3.1", "v3.2", "v1"], (sh, py))
print("all passed" if not fails else f"{fails} failed")
sys.exit(1 if fails else 0)
