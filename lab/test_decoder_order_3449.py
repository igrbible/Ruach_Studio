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
# HERESY 3597 (Viktor 31.12.2026: «Делай/возвращай x3 v2 как декодер по умолчанию»): what an install brings to sing with is x3 v2, by both downloaders;
# the page's chain decodes new takes only where it was chosen
fs, _ = first("fetch-models.sh", r"^  \[ -z \"\$ONLY\" \] && \{ backbone;(.*)$")
fp, _ = first("launcher/fetch_models.py", r"^(.*VAE-RS/YuE2-VAE-RS-x3_v\d-F32\.gguf.*\"song\"\)\].*)$")
up, _ = first("fetch-models.sh", r"x3_(v\d)-F32\.gguf\" \"\" newdefault")
check("both downloaders bring x3 v2 for a song, never v1", "x3_v2-F32.gguf\" \"\" song" in (fs or "") and "x3_v1" not in (fs or "x3_v1") and "x3_v2" in (fp or "") and "x3_v1" not in (fp or "x3_v1"), (fs, fp))
check("an update brings x3 v2 once", up == "v2", up)
js = next((q for q in (ROOT / "build" / "tools" / "console" / "app.js", ROOT / "tools" / "console" / "app.js") if q.is_file()), None)
if js:
    check("the page: the 256 chain on new takes only where chosen", 'recall("yue2.chainAuto") === "on"' in js.read_text(encoding="utf-8"), js)
print("all passed" if not fails else f"{fails} failed")
sys.exit(1 if fails else 0)
