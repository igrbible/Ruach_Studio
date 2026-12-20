"""HERESY 3476 · the auto-EQ: a take (A) and its equalized versions (B). The preset a style asks for, by autoeq's table; A unchanged by its hash; B's
measured frequency response against the preset's own curve; the peaks at A's or under by one plain gain (samples and true peak), the rest of B exactly the
curve; one B a preset; a B refused as any step's source; the trash and back, of a B alone and of the whole card; the lab's routes; the API's auto_eq, its
wish outliving the lab; the Refiner's Equalizer the same sound as a B.
    .venv/bin/python lab/test_autoeq_3476.py   (a lab of its own on a free port, its library in a temporary folder, a made-up engine; no card)"""
import hashlib
import importlib.util
import json
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import numpy as np
import soundfile as sf

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import autoeq  # noqa: E402
import collection  # noqa: E402
import eqlib  # noqa: E402
fails = 0


def check(what, ok, said=""):
    global fails
    fails += not ok
    print(("PASS " if ok else "FAIL ") + what + ("" if ok else f"  ({str(said)[:500]})"))


# ---- the table
for style, want, by in (("Russian, rock ballad, male voice, 78 BPM", "rock", "genre"), ("Hip-Hop, 808, dark", "hiphop", "genre"), ("Synth-pop, female voice", "electronic", "genre"),
                        ("folk rock, acoustic guitar", "rock", "genre"), ("Ukrainian, folk, bandura", "acoustic", "genre"), ("smooth jazz, sax", "jazz", "genre"),
                        ("cinematic orchestral, choir", "classical", "genre"), ("R&B, soul", "warm", "genre"), ("worship, piano, 70 BPM", "pop", "genre"),
                        ("no rock, jazz", "jazz", "genre"), ("male voice, distorted guitar, slow", "rock", "instrument"), ("tender, string quartet", "classical", "instrument"),
                        ("Hebrew, male voice, 90 BPM", autoeq.DEFAULT, "default"), ("", autoeq.DEFAULT, "default"), ("trappist, rocket, popular", autoeq.DEFAULT, "default"),
                        ("spoken word, pads", "speech", "genre"),
                        ("christian rock", "rock", "genre"), ("industrial metal", "rock", "genre"), ("smoky jazz ballad", "jazz", "genre"), ("acoustic blues", "warm", "genre"),
                        ("Country storytelling", "acoustic", "genre"), ("lo-fi hip hop", "hiphop", "genre"), ("piano ballad", "pop", "genre")):
    got = autoeq.pick(style)
    check(f"the style «{style}» → {want} ({by})", got["preset"] == want and got["by"] == by, got)
ids = {p["id"] for p in eqlib.PRESETS}
words = [w for t in (autoeq.GENRES, autoeq.INSTRUMENTS) for _, ws in t for w in ws]
check("every preset the table names is in the one library, none is flat, no word stands twice", all(p in ids for t in (autoeq.GENRES, autoeq.INSTRUMENTS) for p, _ in t) and
      autoeq.DEFAULT in ids and all(any(autoeq.preset_of(p)["gains"]) for t in (autoeq.GENRES, autoeq.INSTRUMENTS) for p, _ in t) and len(words) == len(set(words)),
      [w for w in words if words.count(w) > 1])
check("a B's path known however it is written, the take and the Refiner's files not", all(autoeq.is_b(x) for x in ("derived/eqb-rock/eq.flac", "eqb-rock", "derived/./eqb-rock/eq.flac",
      "derived/stems-x/../eqb-rock/eq.flac", "derived//eqb-rock")) and not any(autoeq.is_b(x) for x in ("", "derived/debuzz-80-1/debuzz.flac", "derived/plugin-ruach-eq30-1/equalizer.flac")))

tmp = Path(tempfile.mkdtemp(prefix="autoeq-3476-"))
spec = importlib.util.spec_from_file_location("lab_under_test", HERE / "lab.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)
lab.OUTPUTS, lab.CACHE, lab.KIT = tmp / "outputs", tmp / "cache", tmp
(tmp / "user").mkdir()
lab.config_dir = lambda: tmp / "user"
RATE = 48000


def take(name, x, style="rock, male voice", rate=RATE, sub="PCM_24", file="audio.wav"):
    d = lab.OUTPUTS / name
    d.mkdir(parents=True)
    (d / "request.json").write_text(json.dumps({"title": name, "style": style, "seed": 1}), encoding="utf-8")
    (d / "meta.json").write_text(json.dumps({"title": name, "created": 1, "seconds": len(x) / rate, "format": "wav24"}), encoding="utf-8")
    sf.write(str(d / file), x, rate, subtype=sub)
    return name


def sha(name, files=("audio.wav", "meta.json", "request.json")):
    return [hashlib.sha256((lab.OUTPUTS / name / f).read_bytes()).hexdigest() for f in files]


rng = np.random.default_rng(3476)
noise = rng.standard_normal((RATE * 20, 2)) * 0.05
t = np.arange(RATE * 8) / RATE
hot = np.stack([np.clip(0.9 * np.sin(2 * np.pi * 80 * t) + 0.5 * np.sin(2 * np.pi * 3600 * t), -0.985, 0.985), 0.6 * np.sin(2 * np.pi * 63 * t)], 1)
T, HOT, JAZZ, OTHER = take("20261219-120000-01-a", noise), take("20261219-120100-01-hot", hot), take("20261219-120200-01-jazz", noise[:RATE * 3], "jazz, sax"), take("20261219-120300-01-o", noise[:RATE])

# ---- the sound
before = sha(T)
p = autoeq.preset_of("rock")
man, made = autoeq.make(lab.OUTPUTS / T, lab.OUTPUTS / T / "audio.wav", p)
b = lab.OUTPUTS / T / man["files"][0]["path"]
check("A is the same by its SHA-256 after its B is made: the sound, the meta, the request", made and sha(T) == before, man)
info = sf.info(str(b))
check("B: FLAC 24 bits, A's rate, channels and length", info.format == "FLAC" and info.subtype == "PCM_24" and info.samplerate == RATE and info.channels == 2 and info.frames == len(noise), info)


def response(a, y, rate, n=1 << 16):
    """Y/A by Welch's cross spectrum over noise: what the file does, not what the code says"""
    from scipy import signal
    f, pxy = signal.csd(a, y, rate, nperseg=n)
    _, pxx = signal.welch(a, rate, nperseg=n)
    return f, pxy / pxx


for pid in ("rock", "tame_sand", "electronic", "telephone"):
    q = autoeq.preset_of(pid)
    m, _ = autoeq.make(lab.OUTPUTS / T, lab.OUTPUTS / T / "audio.wav", q)
    x, _ = sf.read(str(lab.OUTPUTS / T / "audio.wav"), always_2d=True)
    y, _ = sf.read(str(lab.OUTPUTS / T / m["files"][0]["path"]), always_2d=True)
    f, h = response(x[:, 0], y[:, 0], RATE)
    sel = (f >= 40) & (f <= 18000)
    want = eqlib.resp_db(q["gains"], f[sel], RATE) + m["measure"]["gain_db"]
    err = float(np.abs(20 * np.log10(np.abs(h[sel])) - want).max())
    # the exact word of it: the same filters over the whole at once, times the gain, to half a step of 24 bits
    z = eqlib.Shaper(0, q["gains"], RATE, 2).run(x).reshape(-1, 2) * 10 ** (m["measure"]["gain_db"] / 20)
    step = float(np.abs(y - z).max()) * 8388608
    check(f"{pid}: B's measured response is the preset's curve (40 Hz–18 kHz, at most {err:.2f} dB off) and its gain {m['measure']['gain_db']} dB; every sample within {step:.2f} of a 24-bit step", err < 0.35 and step <= 0.51, (err, step))


def tp(x):
    from scipy.signal import resample_poly
    return float(np.abs(resample_poly(x, 4, 1, axis=0)).max())


for pid in ("electronic", "bass_boost", "v_shape"):
    m, _ = autoeq.make(lab.OUTPUTS / HOT, lab.OUTPUTS / HOT / "audio.wav", autoeq.preset_of(pid))
    x, _ = sf.read(str(lab.OUTPUTS / HOT / "audio.wav"), always_2d=True)
    y, _ = sf.read(str(lab.OUTPUTS / HOT / m["files"][0]["path"]), always_2d=True)
    raw = eqlib.Shaper(0, autoeq.preset_of(pid)["gains"], RATE, 2).run(x).reshape(-1, 2)
    g = 10 ** (m["measure"]["gain_db"] / 20)
    flat = int(np.sum(np.abs(y) >= 8388606 / 8388608))
    check(f"a hot take, {pid}: the curve alone would reach {np.abs(raw).max():.2f} of full scale; B {np.abs(y).max():.4f}, A {np.abs(x).max():.4f}; true peak {tp(y):.4f} ≤ {tp(x):.4f}; {m['measure']['gain_db']} dB in its manifest; nothing cut",
          np.abs(raw).max() > 1 and np.abs(y).max() <= np.abs(x).max() + 1e-6 and tp(y) <= tp(x) + 1e-5 and m["measure"]["gain_db"] < 0 and flat == 0 and float(np.abs(y - raw * g).max()) * 8388608 <= 0.51)
m, _ = autoeq.make(lab.OUTPUTS / HOT, lab.OUTPUTS / HOT / "audio.wav", autoeq.preset_of("bass_cut"))
check("a curve that lowers the peaks: not turned up, the gain 0", m["measure"]["gain_db"] == 0 and m["measure"]["peak_b_db"] < m["measure"]["peak_a_db"], m["measure"])
over = take("20261219-120400-01-float", hot[:RATE] * 1.6, sub="FLOAT")
m, _ = autoeq.make(lab.OUTPUTS / over, lab.OUTPUTS / over / "audio.wav", autoeq.preset_of("rock"))
y, _ = sf.read(str(lab.OUTPUTS / over / m["files"][0]["path"]))
check("a floating take past full scale: B under full scale, nothing cut", 0.9 < np.abs(y).max() < 1 and np.sum(np.abs(y) > 0.99999) < 4, (np.abs(y).max(), m["measure"]))
silent = take("20261219-120500-01-silent", np.zeros((RATE, 2)))
m, _ = autoeq.make(lab.OUTPUTS / silent, lab.OUTPUTS / silent / "audio.wav", autoeq.preset_of("rock"))
check("silence: a B, the gain 0", m["measure"]["gain_db"] == 0 and m["measure"]["peak_b_db"] is None, m["measure"])
n0 = len(autoeq.versions(lab.OUTPUTS / T))
again, made = autoeq.make(lab.OUTPUTS / T, lab.OUTPUTS / T / "audio.wav", p)
check("the same preset again: the version already there, none added", not made and again["made_at"] == man["made_at"] and len(autoeq.versions(lab.OUTPUTS / T)) == n0)
for what, fn in (("a flat curve", lambda: autoeq.preset_of("flat")), ("a preset of no name", lambda: autoeq.preset_of("nope")), ("a B of a B", lambda: autoeq.make(lab.OUTPUTS / T, b, p))):
    try:
        fn()
        check(what + " refused", False)
    except ValueError as e:
        check(f"{what} refused: {e}", True)

# ---- the lab's routes and the API, with a made-up engine
ENG = {"synth": [], "done": {}}


class Engine(BaseHTTPRequestHandler):
    def answer(self, o):
        raw = json.dumps(o).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        self.answer(ENG["done"].get(self.path.split("id=")[-1], {"status": "running"}))

    def do_POST(self):
        ENG["synth"].append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
        self.answer({"id": "j%d" % len(ENG["synth"])})

    def log_message(self, *a):
        pass


eng = ThreadingHTTPServer(("127.0.0.1", 0), Engine)
threading.Thread(target=eng.serve_forever, daemon=True).start()
lab.ENGINE_URL = lab.api.ENGINE = f"http://127.0.0.1:{eng.server_address[1]}"
lab.EQB_WATCH.every = 0.05
srv = ThreadingHTTPServer(("127.0.0.1", 0), lab.Handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
P = srv.server_address[1]


def call(path, body=None):
    try:
        with urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{P}{path}", json.dumps(body).encode() if body is not None else None), timeout=60) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


def wait(fn, s=30):
    t0 = time.time()
    while time.time() - t0 < s:
        if fn():
            return True
        time.sleep(0.05)
    return False


has = lambda n, pid: (lab.OUTPUTS / n / "derived" / f"eqb-{pid}" / "manifest.json").is_file()  # noqa: E731
st, j = call(f"/autoeq/plan?name={HOT}&preset=pop")
check("GET /autoeq/plan: the gain the version would have, nothing written", st == 200 and j["gain_db"] < 0 and len(j["gains"]) == 30 and not has(HOT, "pop"), (st, j))
st, j = call("/autoeq/make", {"names": [JAZZ]})
check("POST /autoeq/make with no preset: the one its style asks for", st == 202 and wait(lambda: has(JAZZ, "jazz")), (st, j))
st, g = call(f"/autoeq?name={JAZZ}")
check("GET /autoeq: the version, the word that chose it, its passport", st == 200 and [v["id"] for v in g["versions"]] == ["eqb-jazz"] and g["versions"][0]["auto"]["word"] == "jazz" and g["pick"]["preset"] == "jazz" and
      "gain_db" in g["versions"][0]["measure"], g)
before_o = sha(OTHER)
st, j = call("/autoeq/make", {"names": [T, OTHER], "preset": "warm"})
check("two takes from the root: refused 400, nothing made", st == 400 and "All Workspaces" in j["error"] and not has(OTHER, "warm"), (st, j))
collection.collection_post(lab.config_dir(), lab.OUTPUTS, {"op": "ws-add", "workspace": "Mine", "names": [T, OTHER]})
st, j = call("/autoeq/make", {"names": [T, JAZZ], "preset": "warm", "workspace": "Mine"})
check("a take that is not in the workspace named: refused", st == 400 and JAZZ in j["error"], (st, j))
st, j = call("/autoeq/make", {"names": [T, OTHER], "preset": "warm", "workspace": "Mine"})
check("the selected takes of a workspace: each its B", st == 202 and len(j["jobs"]) == 2 and wait(lambda: has(T, "warm") and has(OTHER, "warm")), (st, j))
st, j = call("/presets", {"kind": "eq", "name": "My desk", "data": {"pre": -2, "gains": [1.0] * 30}})
st, j = call("/autoeq/make", {"names": [OTHER], "preset": "u:My desk"})
own = autoeq.vid_of("u:My desk")
check("a curve of the user's own: its version, its preamp in it", st == 202 and wait(lambda: (lab.OUTPUTS / OTHER / "derived" / own / "manifest.json").is_file()), (st, j))
call("/presets", {"kind": "eq", "name": "My desk", "data": {"pre": 0, "gains": [2.0] * 30}})
call("/autoeq/make", {"names": [OTHER], "preset": "u:My desk"})
check("that curve changed and applied again: made anew, one version still, the old one in the branch's trash",
      wait(lambda: any(v["id"] == own and v["preset"]["gains"][0] == 2 for v in autoeq.versions(lab.OUTPUTS / OTHER))) and len([v for v in autoeq.versions(lab.OUTPUTS / OTHER) if v["id"] == own]) == 1 and
      len(call(f"/autoeq?name={OTHER}")[1]["trash"]) == 1)
check("after all of it A is still the same by its hash", sha(OTHER) == before_o and sha(T) == before)
wait(lambda: not any(k.startswith("eqb:") for k in lab.jobs))
src = "derived/eqb-warm/eq.flac"
said = []
for what, fn in (("stems", lambda: lab.stems_async(T, "vocals", src)), ("upscale", lambda: lab.upscale_async(T, "normal", src)), ("debuzz", lambda: lab.debuzz_async(T, src)), ("gate", lambda: lab.gate_async(T, src)),
                 ("remaster", lambda: lab.remaster_async(T, json.dumps({"source": src, "hz432": True}))), ("midi", lambda: lab.midi_async(T, source=src)),
                 ("the Refiner's step", lambda: lab.plugin_async(T, "ruach", "eq30", src, {"preset": "rock"}))):
    try:
        fn()
        said.append(what + ": taken")
    except ValueError as e:
        if "version B" not in str(e):
            said.append(f"{what}: {e}")
check("a B refused as the source of the stems, the upscale, Debuzz, the gateway, the remaster (432 Hz with it), the transcription and a step", not said, said)
d = call(f"/derived?name={T}")[1]
check("the Refiner's tree holds no B; they stand beside it", not [m for m in d["derived"] if m["kind"] == "eqb"] and len(d["eqb"]) == len(autoeq.versions(lab.OUTPUTS / T)), d["eqb"])
row = next(r for r in collection.catalog(lab.OUTPUTS, lab.config_dir())["takes"] if r["name"] == T)
check("the card's row names its versions; no card of their own", "eqb" not in row["derived"] and {v["preset"] for v in row["eqb"]} == {"rock", "tame_sand", "electronic", "telephone", "warm"} and
      not any("eqb" in r["name"] for r in collection.catalog(lab.OUTPUTS, lab.config_dir())["takes"]), row)
# the Refiner's Equalizer: a B's own sound
out = tmp / "step"
out.mkdir()
(out / "p.json").write_text('{"preset": "warm"}')
r = subprocess.run([sys.executable, str(HERE / "builtin_steps/ruach/eq30.py"), str(lab.OUTPUTS / T / "audio.wav"), str(out), str(out / "p.json")], capture_output=True, text=True)
same = r.returncode == 0 and np.array_equal(sf.read(str(out / "equalizer.flac"), dtype="int32")[0], sf.read(str(lab.OUTPUTS / T / src), dtype="int32")[0])
step = next((s for s in json.loads((HERE / "builtin_steps/ruach/plugin.json").read_text(encoding="utf-8"))["steps"] if s["id"] == "eq30"), None)
check("the Refiner's Equalizer with the same preset: B's samples one by one; its list is the library's", same and step and step["params"][0]["options"] == [[x["id"], x["name"]] for x in eqlib.PRESETS if any(x["gains"])], r.stderr[-300:])

# ---- the trash
h = sha(T, ("audio.wav", src))
st, j = call("/derived/delete", {"name": T, "id": "eqb-warm"})
check("a B deleted: to the take's own trash, A there", st == 200 and not has(T, "warm") and sha(T) == before and [x["trash_id"] for x in call(f"/autoeq?name={T}")[1]["trash"]] == ["eqb-warm"], (st, j))
st, j = call("/derived/restore", {"name": T, "id": "eqb-warm"})
check("and back, the same bytes", st == 200 and sha(T, ("audio.wav", src)) == h, (st, j))
collection.trash_move(tmp, lab.OUTPUTS, [T], lab.config_dir())
gone = not (lab.OUTPUTS / T).exists()
item = [x for x in collection.trash_list(tmp, lab.config_dir())["items"] if x.get("name") == T]
collection.trash_restore(tmp, lab.OUTPUTS, item[:1], lab.config_dir())
check("the card to the trash takes both, and restores both, the same bytes", gone and sha(T, ("audio.wav", src)) == h and {v["preset"]["id"] for v in autoeq.versions(lab.OUTPUTS / T)} >= {"warm", "rock"}, item)

# ---- the API
N1, N2, N3 = take("20261219-130000-01-n", noise[:RATE], "techno, 128 BPM"), take("20261219-130100-01-n", noise[:RATE], "techno"), take("20261219-130200-01-n", noise[:RATE], "techno")
st, j = call("/api/v1/songs", {"style": "techno", "lyrics": "la", "auto_eq": True})
check("POST /songs {auto_eq: true}: taken; the engine is sent nothing of it", st == 202 and j["auto_eq"] is True and "auto_eq" not in json.dumps(ENG["synth"][-1]), (st, j))
h1 = sha(N1)
ENG["done"][j["job"]] = {"status": "done", "takes": [N1]}
check("  the job over: its take has its B by its style, A the same by its hash", wait(lambda: has(N1, "electronic")) and sha(N1) == h1)
st, off = call("/api/v1/songs", {"style": "techno", "lyrics": "la"})
check("  without it: the very same request to the engine, and no wish kept", st == 202 and "auto_eq" not in off and ENG["synth"][-1] == ENG["synth"][-2] and wait(lambda: lab.EQB_WATCH.rows() == []), lab.EQB_WATCH.rows())
st, j = call("/api/v1/songs", {"style": "techno", "lyrics": "la", "auto_eq": "nope"})
check("  a preset that is not there: 400 before any job", st == 400 and "nope" in j["error"] and len(ENG["synth"]) == 2, (st, j))
st, j = call("/api/v1/songs", {"style": "techno", "lyrics": "la", "auto_eq": "warm"})
ENG["done"][j["job"]] = {"status": "done", "takes": [N2]}
check("  a preset named: that one", wait(lambda: has(N2, "warm")) and not has(N2, "electronic"))
# a lab that stops while the song is sung: the wish is on the disk, taken up at its next start
st, j = call("/autoeq/watch", {"job": "j77", "preset": ""})
kept = lab.EQB_WATCH.rows()
w2 = autoeq.Watch(lab.EQB_WATCH.path, lambda path: {"status": "done", "takes": [N3]}, lab.eqb_land, 0.05)
w2.resume()
check("POST /autoeq/watch: kept on the disk; a lab started again makes the B it owed", st == 202 and [r["job"] for r in kept] == ["j77"] and wait(lambda: has(N3, "electronic")) and wait(lambda: w2.rows() == []), kept)
ENG["done"]["j77"] = {"status": "failed"}
st, g = call(f"/api/v1/takes/{N3}/eq")
check("GET /takes/NAME/eq: the versions with their addresses", st == 200 and g["versions"][0]["files"][0]["url"].startswith(f"/api/v1/takes/{N3}/file?path="), (st, g))
wait(lambda: not any(k.startswith("eqb:") for k in lab.jobs))
st, j = call(f"/api/v1/takes/{N3}/eq", {"delete": "eqb-electronic"})
st2, j2 = call(f"/api/v1/takes/{N3}/eq", {"restore": "eqb-electronic"})
check("POST /takes/NAME/eq: delete and restore", st == 200 and st2 == 200 and has(N3, "electronic"), (j, j2))
st, j = call(f"/api/v1/takes/{N3}/eq", {"preset": "air"})
check("POST /takes/NAME/eq {preset}", st == 202 and wait(lambda: has(N3, "air")), (st, j))
# the 256 chain's version of a take gets the wish's version too
tw = take(N1 + "-rs256", noise[:RATE], "techno")
lab.eqb_twin(N1)
check("the 256 version landing beside it: the same B on it", wait(lambda: has(tw, "electronic")))
with urllib.request.urlopen(f"http://127.0.0.1:{P}/listen?name={N3}&lift=1.5&path=derived/eqb-air/eq.flac") as r:
    lifted = r.read()
with urllib.request.urlopen(f"http://127.0.0.1:{P}/listen?name={N3}&lift=1.5") as r:
    plain = r.read()
check("a B streamed lifted is the B, not A", len(lifted) == len(plain) > 1000 and lifted != plain)
wait(lambda: not any(k.startswith("eqb:") for k in lab.jobs))
srv.shutdown()
eng.shutdown()
import shutil  # noqa: E402
shutil.rmtree(tmp, ignore_errors=True)
print(f"{'FAILED ' + str(fails) if fails else 'all passed'}")
sys.exit(1 if fails else 0)
