"""HERESY 3421 · the 256 chain in the lab: /vae256 says whether its two files are here; /decode256 decodes a take's own latents through U1 → D256-W
into a version of the take (its folder «<take>-rs256»: the sound 48 kHz stereo 24-bit, frames × 1920 samples; its request the take's with vae
«rs-256» and the take its parent, the same sound seed; the latents the take's; its meta says the chain); asked again it answers done at once;
an unknown take 404, a take without latents 422, the weights missing 404 with their names, broken latents a failed job and no .part left behind.
    python3 lab/test_decode256_3421.py   (a lab of its own on a free port, its library in a temporary folder; the decode on the processor)"""
import importlib.util
import json
import struct
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

import numpy as np
import soundfile as sf

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
fails = 0


def check(what, ok, said=""):
    global fails
    fails += not ok
    print(("PASS " if ok else "FAIL ") + what + ("" if ok else f"  ({said})"))


tmp = Path(tempfile.mkdtemp(prefix="d256-3421-"))
spec = importlib.util.spec_from_file_location("lab_under_test", HERE / "lab.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)
REAL = lab.VAE256_DIR
lab.OUTPUTS = tmp / "outputs"
lab.CACHE = tmp / "cache"
lab.VAE256_DIR = tmp / lab.paths.ENGINE_VAE256
FR = 75                                                        # three seconds of latents


def take(name, latents=True, broken=False):
    d = lab.OUTPUTS / name
    d.mkdir(parents=True)
    (d / "request.json").write_text(json.dumps({"title": "Test song", "vae": "rs-x3-v1", "seed": 4242, "parent": ""}), encoding="utf-8")
    (d / "meta.json").write_text(json.dumps({"title": "Test song", "created": 1, "seconds": 3.0, "format": "wav24", "favorite": True}), encoding="utf-8")
    sf.write(str(d / "audio.wav"), np.zeros((FR * 1920, 2)), 48000, subtype="PCM_24")
    if latents:
        z = (np.random.default_rng(3).standard_normal((FR, 64)) * 0.6).astype("<f4")
        head = struct.pack("<iii", 2, FR, 32 if broken else 64)
        (d / "latents.f32").write_bytes(head + z.tobytes())
    return name


T, NOLAT, BROKEN = take("20261211-120000-01-d256"), take("20261211-120100-01-old", latents=False), take("20261211-120200-01-bad", broken=True)
srv = ThreadingHTTPServer(("127.0.0.1", 0), lab.Handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
P = srv.server_address[1]


def get(path):
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{P}{path}", timeout=60) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


st, j = get("/vae256")
check("no weights: /vae256 says not here, both files named as missing", st == 200 and j.get("ok") is False and j.get("have") == {"u1": False, "d256": False} and j.get("name") == "rs-256", j)
st, j = get(f"/decode256?name={T}")
check("no weights: the decode refused 404, the missing files named", st == 404 and lab.VAE256_FILES["u1"] in j.get("error", ""), (st, j))
st, j = get("/decode256?name=20991231-000000-none")
check("an unknown take: 404", st == 404, (st, j))
st, j = get("/decode256?name=../etc")
check("a name out of the rule: 404", st == 404, (st, j))
if not ((REAL / lab.VAE256_FILES["u1"]).is_file() and (REAL / lab.VAE256_FILES["d256"]).is_file()):
    print("SKIP the decode itself: no weights in", REAL)
else:
    lab.VAE256_DIR = REAL
    st, j = get("/vae256")
    check("the weights here: /vae256 ok, their sizes", st == 200 and j.get("ok") is True and all(v > 1e6 for v in j["bytes"].values()), j)
    st, j = get(f"/decode256?name={NOLAT}")
    check("a take that kept no latents: 422, said why", st == 422 and "latents" in j.get("error", ""), (st, j))
    st, j = get(f"/decode256?name={T}&hw=cpu")
    check("asked: 202 and a job", st == 202 and j.get("status") in ("queued", "running"), (st, j))
    t0 = time.time()
    while st == 202 and time.time() - t0 < 900:
        time.sleep(1)
        st, j = get(f"/decode256?name={T}&hw=cpu")
    v = lab.OUTPUTS / (T + "-rs256")
    check("done: 200, the version's name", st == 200 and j.get("status") == "done" and j.get("take") == v.name, (st, j))
    info = sf.info(str(v / "audio.wav")) if (v / "audio.wav").is_file() else None
    check("its sound: 48 kHz stereo 24-bit, frames × 1920 samples", info is not None and info.samplerate == 48000 and info.channels == 2 and info.subtype == "PCM_24"
          and info.frames == FR * 1920, info)
    y, _ = sf.read(str(v / "audio.wav")) if info else (np.zeros(1), 0)
    check("its sound is not silence", float(np.abs(y).max()) > 1e-3, float(np.abs(y).max()))
    req = json.loads((v / "request.json").read_text(encoding="utf-8")) if (v / "request.json").is_file() else {}
    check("its request: vae rs-256, the take its parent, the same sound seed, the rest the take's", req.get("vae") == "rs-256" and req.get("parent") == T
          and req.get("seed") == 4242 and req.get("title") == "Test song", req)
    meta = json.loads((v / "meta.json").read_text(encoding="utf-8")) if (v / "meta.json").is_file() else {}
    check("its meta: the chain and its files said, the take's favourite not carried over", ((meta.get("decoded_by") or {}).get("chain") or "").startswith("RS 256 · U1")   # 3428: «RS 256 · U1 165K · D256 60K»
          and "favorite" not in meta and meta.get("seconds") == 3.0, meta)
    check("its latents are the take's, byte for byte", (v / "latents.f32").read_bytes() == (lab.OUTPUTS / T / "latents.f32").read_bytes())
    t1 = time.time()
    st, j = get(f"/decode256?name={T}")
    check("asked again: done at once, no new job", st == 200 and j.get("status") == "done" and time.time() - t1 < 2, (st, j))
    st, j = get(f"/decode256?name={BROKEN}&hw=cpu")
    t0 = time.time()
    while st == 202 and time.time() - t0 < 300:
        time.sleep(1)
        st, j = get(f"/decode256?name={BROKEN}&hw=cpu")
    check("broken latents: the job failed, said why", st == 500 and j.get("status") == "failed" and "256 decode failed" in j.get("error", ""), (st, j))
    check("  and nothing left behind (no .part, no version)", not (lab.OUTPUTS / (BROKEN + "-rs256.part")).exists() and not (lab.OUTPUTS / (BROKEN + "-rs256")).exists())
srv.shutdown()
print("all passed" if not fails else f"{fails} failed")
sys.exit(1 if fails else 0)
