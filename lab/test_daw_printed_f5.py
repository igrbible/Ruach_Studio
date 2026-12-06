"""DAW Ф5 · 07, the skeptic's round trip (02.12.2026): the projects the Studio sends out print each lane with what lies on it (trim, polarity, width,
shift, silences, moved stretches), so a stem rendered from such a project and sent back already carries them; played as the lane's version under
the same settings it would hear them twice. Here a Guitar lane at −6 dB trim, turned over, at half width, 10 ms later, with a silence and a moved
stretch goes out (daw_out.plan, the notes naming what it carries), comes back exactly as REAPER renders it before its fader (32-bit float, the
notes' line as «printed»), and plays again: as the lane's version it nulls against the exported lane far below −60 dBFS in the projects
(daw_out), the Studio's own Mix (daw_job.py, against the lane's own stem under the same settings) and the Forge's pieces (daw_play), while the
lane's other versions hear the settings whole; a trim moved and a silence drawn since are heard on it and nothing else; sent bare (no «printed»)
it plays as before, the settings on it again. A stem over full scale comes back in floating point, nothing clipped, its peak said; the version
is the source's length to the frame though set_info rounds the seconds; a «printed» that is not one is refused in words; the API asks the
token before it keeps a stem in memory (a stranger's body read through and dropped, the connection usable after) and takes two at a time; the
projects' notes carry the lane's line and say nothing new when no lane carries anything. The lab's own Handler on a port of its own, its library
a temporary folder: nothing reaches the Studio.
    python3 lab/test_daw_printed_f5.py"""
import importlib.util
import io
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import threading
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from http.server import ThreadingHTTPServer
from pathlib import Path

import numpy as np
import soundfile as sf

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
spec_ = importlib.util.spec_from_file_location("lab_under_test", HERE / "lab.py")
lab = importlib.util.module_from_spec(spec_)
spec_.loader.exec_module(lab)
import daw  # noqa: E402
import daw_out  # noqa: E402
import daw_play  # noqa: E402
import daw_return  # noqa: E402
import dawproject  # noqa: E402
import rpp  # noqa: E402

bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:500] + ")"))
    if not ok:
        bad.append(what)


def dbfs(x):
    return 20 * math.log10(max(float(np.abs(x).max()), 1e-30))


RATE = 48000
N = 4 * RATE + 7                                       # not a whole millisecond: set_info says 4.0 s
rng = np.random.default_rng(23)
tmp = Path(tempfile.mkdtemp(prefix="ruach-tprint-"))
lab.OUTPUTS = tmp / "outputs"
lab.USER_DIR = tmp / "user"                              # 2.1.0's safety (03.12.2026): the way back answers only with «DAW: next features» on
lab.USER_DIR.mkdir(parents=True, exist_ok=True)
(lab.USER_DIR / "settings.json").write_text(json.dumps({"saved_at": 1, "keys": {"yue2.daw.next": "1"}}), encoding="utf-8")
lab.CACHE = tmp / "cache"
T = "20261202-200000-01-tprint"
d = lab.OUTPUTS / T
d.mkdir(parents=True)
(d / "meta.json").write_text(json.dumps({"title": "tprint", "seconds": N / RATE}), encoding="utf-8")
(d / "request.json").write_text(json.dumps({"title": "tprint", "style": "rock 100 bpm"}), encoding="utf-8")
parts = {k: (rng.standard_normal((N, 2)) * 0.03).astype(np.float32) for k in ("drums", "bass", "guitar", "other")}
parts["guitar"][:, 1] = parts["guitar"][:, 1] * 0.3 + parts["guitar"][:, 0] * 0.7   # a stereo the width can be heard on
sf.write(str(d / "audio.wav"), sum(parts.values()) + (rng.standard_normal((N, 2)) * 0.005).astype(np.float32), RATE, subtype="FLOAT")
SET = "derived/stems-four"
sd = d / SET
sd.mkdir(parents=True)
for k, x in parts.items():
    sf.write(str(sd / f"{k}.wav"), x, RATE, subtype="FLOAT")
json.dump({"id": "stems-four", "kind": "stems", "mode": "four", "source": "the take", "created": "2026-12-02 10:00",
           "files": [{"name": k, "file": f"{k}.wav", "path": f"{SET}/{k}.wav", "title": k.capitalize()} for k in parts]}, open(sd / "manifest.json", "w"))
GUITAR = {"gain_db": -3.0, "pan": 0.3, "trim_db": -6.0, "invert": True, "width": 0.5, "offset_s": 0.01, "muted": [[1.0, 2.0]],
          "edits": [{"op": "move", "a": 2.5, "b": 3.0, "to": 0.2}]}
MIX = {"schema": "ruach.mix/1", "strips": {"guitar": GUITAR, "drums": {"gain_db": -2.0, "trim_db": 1.5}}}
derived = lambda: rpp.derived_of(d)   # noqa: E731
info0 = daw.set_info(d, SET, derived())
check("set_info rounds this source's seconds (4.000146 s → 4.0): the frames must come from the source", info0["seconds"] == 4.0 and sf.info(str(d / "audio.wav")).frames == N)

srv = ThreadingHTTPServer(("127.0.0.1", 0), lab.Handler)
port = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()


def ask(path, method="GET", body=None, ctype="application/octet-stream", headers=None):
    h = {"Host": f"127.0.0.1:{port}", "Content-Type": ctype}
    h.update(headers or {})
    req = urllib.request.Request(f"http://127.0.0.1:{port}" + path, data=body, method=method, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def js(b):
    try:
        return json.loads(b or b"{}")
    except ValueError:
        return {}


def q(**kw):
    return "&".join(f"{k}={urllib.parse.quote(str(v))}" for k, v in kw.items())


def wav_float(x):
    buf = io.BytesIO()
    sf.write(buf, np.asarray(x, dtype=np.float32), RATE, format="WAV", subtype="FLOAT")
    return buf.getvalue()


def lane(p, n):
    return next(ln for ln in p["lanes"] if ln["name"] == n)


# 1. out: the lane printed, the notes name what it carries
p1 = daw_out.plan(d, {"set": SET, "mix": MIX, "versions": {}}, derived())
g1 = lane(p1, "guitar")["audio"]
notes = daw_out.notes(p1)
line = next((ln for ln in notes if ln.startswith("Ruach printed guitar: ")), "")
mark = line[len("Ruach printed guitar: "):]
check("the notes name what Guitar's audio carries: its trim, polarity, width, shift, the silence, the moved stretch (and Drums' trim)",
      json.loads(mark or "{}") == {k: v for k, v in GUITAR.items() if k not in ("gain_db", "pan")} and any(ln.startswith("Ruach printed drums: ") for ln in notes)
      and not any(ln.startswith("Ruach printed bass") for ln in notes), notes[-4:])

# 2. back: what REAPER renders of that track before its fader, nothing done there (32-bit float), the notes' line as «printed»
st, b = ask("/daw/version?" + q(name=T, set=SET, lane="guitar", file="Guitar.wav", printed=mark, **{"from": "reaper"}), "POST", wav_float(g1.T))
man = js(b)
check("it comes back with «printed»: 200, the manifest keeps it and says it in words", st == 200 and man.get("printed") == json.loads(mark)
      and any("set aside while this version plays" in s and "trim -6 dB" in s and "polarity" in s for s in man.get("said") or []), (st, b[:600]))
path = (man.get("files") or [{}])[0].get("path", "")
info = daw.set_info(d, SET, derived())
gv = next((v for v in next(s for s in info["strips"] if s["name"] == "guitar")["versions"] if v["path"] == path), {})
check("set_info shows the print on the version, nowhere else", gv.get("printed") == json.loads(mark)
      and sum(1 for s in info["strips"] for v in s["versions"] if v.get("printed")) == 1, gv)
check("the version is the source's length to the frame (192007, not set_info's 4.0 s × 48000)", path and sf.info(str(d / path)).frames == N,
      path and sf.info(str(d / path)).frames)

# 3. played again as the lane's version: the projects, the Studio's Mix, the Forge
p2 = daw_out.plan(d, {"set": SET, "mix": MIX, "versions": {"guitar": path}}, derived())
g2 = lane(p2, "guitar")["audio"]
null_out = dbfs(g2 - g1)
check(f"the projects: the returned version printed again nulls against the exported lane: {null_out:.1f} dBFS (≤ −60)", null_out <= -60, null_out)
check("…and goes out naming the lane's settings as they lie on it (what it carries out, relative to the lane's own stem)",
      lane(p2, "guitar")["printed"] == json.loads(mark), lane(p2, "guitar")["printed"])
check("the lane's other version (as split) still hears every setting: exported as before", dbfs(lane(daw_out.plan(d, {"set": SET, "mix": MIX, "versions": {}}, derived()), "guitar")["audio"] - g1) < -200)


def job(versions, mix=MIX):
    out = tmp / ("job-" + str(len(list(tmp.glob("job-*")))))
    sp = tmp / (out.name + ".json")
    sp.write_text(json.dumps({"set": SET, "mix": mix, "versions": versions}), encoding="utf-8")
    r = subprocess.run([sys.executable, str(HERE / "daw_job.py"), str(d), str(sp), str(out)], capture_output=True, text=True, timeout=600)
    if r.returncode != 0:
        raise SystemExit("daw_job.py: " + r.stderr[-800:])
    rep = json.loads(r.stdout.strip().splitlines()[-1])
    return sf.read(str(out / "mix.flac"), dtype="float64", always_2d=True)[0].T, rep


m_own, r_own = job({})
m_back, r_back = job({"guitar": path})
null_job = dbfs(m_back - m_own)
check(f"the Studio's Mix (daw_job.py) with the returned version is its Mix with the lane's own stem: {null_job:.1f} dBFS (≤ −60; 24-bit FLAC both)",
      null_job <= -60 and r_own["lowered_db"] == 0 and r_back["lowered_db"] == 0, (null_job, r_own["lowered_db"], r_back["lowered_db"]))

daw_play._start = lambda python: None
daw_play._want = lambda sess, k, prio: None
daw_play._ahead = lambda sess, k, n=4: None


def piece(versions, mix=MIX):
    o = daw_play.open_session(d, daw.set_info(d, SET, derived()), {"mix": mix, "versions": versions, "at": 0}, None, sys.executable)
    return daw_play.render_piece(daw_play.SESSIONS[o["id"]]["spec"], 0)[0].astype(np.float64)


null_play = dbfs(piece({"guitar": path}) - piece({}))
check(f"the Forge's piece (daw_play) with the returned version is its piece with the lane's own stem: {null_play:.1f} dBFS (≤ −60)", null_play <= -60, null_play)

# 4. what changed on the lane since is heard on that version, and only that
G2 = dict(GUITAR, trim_db=-8.0, muted=GUITAR["muted"] + [[3.2, 3.4]])
MIX2 = dict(MIX, strips=dict(MIX["strips"], guitar=G2))
want = lane(daw_out.plan(d, {"set": SET, "mix": MIX2, "versions": {}}, derived()), "guitar")["audio"]
got = lane(daw_out.plan(d, {"set": SET, "mix": MIX2, "versions": {"guitar": path}}, derived()), "guitar")["audio"]
check(f"a trim moved by −2 dB and a silence drawn since: the returned version hears just them, as the lane's own stem hears all: {dbfs(got - want):.1f} dBFS",
      dbfs(got - want) <= -60, dbfs(got - want))
lp = daw_return.less_printed(dict(G2, chan="l", offset_s=0.02, width=1.0), json.loads(mark))
check("the settings less the print: trim −2, the new silence, the new channel, shift +10 ms, width ×2; fader and pan untouched",
      lp == {"gain_db": -3.0, "pan": 0.3, "trim_db": -2.0, "muted": [[3.2, 3.4]], "chan": "l", "offset_s": 0.01, "width": 2.0}, lp)
wpr = {"width": 0.5, "autos": {"width": [[0.0, 0.5], [2.0, 1.5]]}}
check("a width line printed is set aside whatever the knob under it says (the pan's line kept); one drawn since plays as it stands",
      daw_return.less_printed({"width": 0.7, "autos": {"width": [[0.0, 0.5], [2.0, 1.5]], "pan": [[0.0, 0.1]]}}, wpr) == {"autos": {"pan": [[0.0, 0.1]]}}
      and daw_return.less_printed({"autos": {"width": [[0.0, 0.4]]}}, wpr) == {"autos": {"width": [[0.0, 0.4]]}}
      and daw_return.less_printed({"width": 0.3}, {"width": 0.0}) == {})
check("a mix with no version that carries a print is the same object (every mix of before read as it was)",
      daw_return.unprinted(MIX, info, {}) is MIX and daw_return.unprinted(MIX, info0, {"guitar": path}) is MIX)

# 5. sent bare (no «printed»): as before, the lane's settings play on it again (what the skeptic heard)
st, b = ask("/daw/version?" + q(name=T, set=SET, lane="guitar", file="Guitar bare.wav", **{"from": "reaper"}), "POST", wav_float(g1.T))
bare = js(b)
gb = lane(daw_out.plan(d, {"set": SET, "mix": MIX, "versions": {"guitar": bare["files"][0]["path"]}}, derived()), "guitar")["audio"]
drop = 20 * math.log10(np.sqrt(np.mean(gb ** 2)) / np.sqrt(np.mean(g1 ** 2)))
check(f"sent bare it plays as before: no print kept, the settings on it again ({drop:+.1f} dB rms, its null against the exported lane only {dbfs(gb - g1):.1f} dBFS)",
      st == 200 and "printed" not in bare and drop < -5 and dbfs(gb - g1) > -30, (st, drop, dbfs(gb - g1)))

# 6. a stem over full scale: floating point, nothing clipped, its peak said
hot = g1.T * (2.0 / float(np.abs(g1).max()))               # +6 dBFS at its peak: a hot track sent before its fader
st, b = ask("/daw/version?" + q(name=T, set=SET, lane="guitar", file="Guitar hot.wav", printed=mark, **{"from": "reaper"}), "POST", wav_float(hot))
mh = js(b)
hp = (mh.get("files") or [{}])[0].get("path", "")
y = sf.read(str(d / hp), dtype="float64", always_2d=True)[0] if hp else np.zeros((1, 2))
check(f"a stem peaking at {dbfs(hot):+.1f} dBFS comes back as 32-bit float WAV, nothing clipped, its peak in the manifest and the answer's words",
      st == 200 and hp.endswith(".wav") and sf.info(str(d / hp)).subtype == "FLOAT" and abs(dbfs(y) - dbfs(hot)) < 1e-3
      and abs(mh["returned"]["peak_dbfs"] - dbfs(hot)) < 0.01 and any("kept in floating point" in s for s in mh.get("said") or []), (st, b[:400]))
info = daw.set_info(d, SET, derived())
check("…and set_info lists it as a version of Guitar", any(v["path"] == hp for v in next(s for s in info["strips"] if s["name"] == "guitar")["versions"]))

# 7. a «printed» that is not one
for bad_p, word in (("not json", "is not JSON"), ('{"gain_db": 3}', "does not print into a lane: gain_db"), ('{"trim_db": "loud"}', "trim_db: a number"),
                    ('{"edits": [{"op": "cut", "a": 1, "b": 2, "to": 0}]}', "edits: {op: move or copy"), ("[1, 2]", "is {…}")):
    st, b = ask("/daw/version?" + q(name=T, set=SET, lane="guitar", file="x.wav", printed=bad_p), "POST", wav_float(g1.T))
    check(f"«printed» {bad_p!r} refused in words: 400, «{word}»", st == 400 and word in js(b).get("error", ""), (st, b[:300]))

# 8. the API: the token before the body is kept, two at a time
os.environ["RUACH_API_TOKEN"] = "tok-printed-test"
far = {"X-Remote-Addr": "192.0.2.9"}
before = sorted(p.name for p in (d / "derived").glob("return-*"))
st, b = ask("/api/v1/takes/" + T + "/version?" + q(lane="guitar"), "POST", b"\0" * (3 << 20), "audio/wav", far)
check("a caller of the network without the token: 401 in words, its 3 MB read through and dropped, nothing written", st == 401 and "token" in js(b).get("error", "")
      and sorted(p.name for p in (d / "derived").glob("return-*")) == before, (st, b[:200]))
st, b = ask("/api/v1/takes/" + T + "/lanes", headers=dict(far, Authorization="Bearer tok-printed-test"))
check("…and the lab answers the next request at once", st == 200, st)
lab.STEM_SLOTS.acquire()
lab.STEM_SLOTS.acquire()
st, b = ask("/api/v1/takes/" + T + "/version?" + q(lane="guitar", file="G.wav", printed=mark, **{"from": "reaper"}), "POST", wav_float(g1.T), "audio/wav",
            dict(far, Authorization="Bearer tok-printed-test"))
lab.STEM_SLOTS.release()
lab.STEM_SLOTS.release()
check("two stems already coming back: a third is 503 in words, nothing written", st == 503 and "two stems" in js(b).get("error", "")
      and sorted(p.name for p in (d / "derived").glob("return-*")) == before, (st, b[:200]))
st, b = ask("/api/v1/takes/" + T + "/version?" + q(lane="guitar", file="G.wav", printed=mark, **{"from": "reaper"}), "POST", wav_float(g1.T), "audio/wav",
            dict(far, Authorization="Bearer tok-printed-test"))
check("with the token: 200, «printed» kept as the lab's own route keeps it", st == 200 and js(b).get("printed") == json.loads(mark), (st, b[:300]))
del os.environ["RUACH_API_TOKEN"]

# 9. the projects' notes: the lane's line, and nothing new when no lane carries anything
z, _i = rpp.build(None, lab.OUTPUTS, T, cache=tmp / "cache", daw={"set": SET, "mix": MIX, "versions": {}})
with zipfile.ZipFile(z) as zf:
    text = zf.read(next(n for n in zf.namelist() if n.endswith(".RPP"))).decode("utf-8")
check("REAPER: the notes carry «Ruach printed guitar: …» as its own line", ("|" + line) in text.splitlines() or any(ln.strip() == "|" + line for ln in text.splitlines()))
z2, _i2 = dawproject.build(None, lab.OUTPUTS, T, cache=tmp / "cache", daw={"set": SET, "mix": MIX, "versions": {}})
with zipfile.ZipFile(z2) as zf:
    meta = zf.read("metadata.xml").decode("utf-8")
check("DAWproject: its comment carries the same line", line.replace('"', "&quot;") in meta or line in meta, meta[-400:])
plain = daw_out.notes(daw_out.plan(d, {"set": SET, "mix": {"schema": "ruach.mix/1", "strips": {"guitar": {"gain_db": -3.0, "pan": 0.3}}}, "versions": {}}, derived()))
check("a mix of faders and pans only: the notes end as they ended before, no line added", plain[-1].startswith("The Studio lowers a mix") and not any("Ruach printed" in s for s in plain), plain[-3:])

# 10. the skeptic of 03.12.2026: «printed» in the body, a wrong length or rate refused before the float frames, the lane menu's print the export's
import daw_return  # noqa: E402
many = {"muted": [[round(i * 0.006, 3), round(i * 0.006 + 0.003, 3)] for i in range(600)]}
pj = json.dumps(many, separators=(",", ":")).encode("utf-8")
check("a print of 600 silences is longer than the engine's 8 KB address", len(pj) > 8192, len(pj))
st, b = ask("/daw/version?" + q(name=T, set=SET, lane="guitar", file="many.wav", printed_bytes=len(pj)), "POST", pj + wav_float(g1.T))
check("…sent in the body (printed_bytes=N, the stem after it): 200, the version carries all 600", st == 200 and len((js(b).get("printed") or {}).get("muted") or []) == 600, (st, b[:300]))
st, b = ask("/api/v1/takes/" + T + "/version?" + q(lane="guitar", file="many.wav", printed_bytes=len(pj), **{"from": "reaper"}), "POST", pj + wav_float(g1.T), "audio/wav")
check("…and through the API, as REAPER sends it: 200, all 600", st == 200 and len((js(b).get("printed") or {}).get("muted") or []) == 600, (st, b[:300]))
for qs, body, word in (({"printed_bytes": "x"}, pj + wav_float(g1.T), "printed_bytes"), ({"printed_bytes": 10 ** 9}, pj, "printed_bytes"),
                       ({"printed_bytes": 4}, b"\xff\xfe\xfd\xfc" + wav_float(g1.T), "UTF-8")):
    st, b = ask("/daw/version?" + q(name=T, set=SET, lane="guitar", file="x.wav", **qs), "POST", body)
    check(f"printed_bytes {qs['printed_bytes']!r}: 400 in words («{word}»)", st == 400 and word in js(b).get("error", ""), (st, b[:200]))
calls, real_run = [], daw_return.subprocess.run


class _Sp:
    SubprocessError = subprocess.SubprocessError

    @staticmethod
    def run(cmd, *a, **k):
        calls.append(cmd)
        return real_run(cmd, *a, **k)


daw_return.subprocess = _Sp
silence = io.BytesIO()
sf.write(silence, np.zeros((RATE * 60, 2), dtype=np.int16), RATE, format="WAV", subtype="PCM_16")
before = sorted(p.name for p in (d / "derived").glob("return-*"))
st, b = ask("/daw/version?" + q(name=T, set=SET, lane="guitar", file="long.wav"), "POST", silence.getvalue())
check("a minute of silence for a 4-second lane: 400, its length and the lane's said, never decoded to float frames",
      st == 400 and "1:00.000" in js(b).get("error", "") and "0:04.000" in js(b).get("error", "") and not calls, (st, b[:200], calls))
low = io.BytesIO()
sf.write(low, np.zeros((44100 * 4, 2), dtype=np.int16), 44100, format="WAV", subtype="PCM_16")
st, b = ask("/daw/version?" + q(name=T, set=SET, lane="guitar", file="44k.wav"), "POST", low.getvalue())
check("44.1 kHz for a 48 kHz lane: 400, both rates said, never decoded to float frames", st == 400 and "44100 Hz" in js(b).get("error", "") and not calls, (st, b[:200], calls))
check("…nothing written for either", sorted(p.name for p in (d / "derived").glob("return-*")) == before)
st, b = ask("/daw/version?" + q(name=T, set=SET, lane="guitar", file="ok.wav"), "POST", wav_float(g1.T))
check("a stem of the lane's length still decodes and comes back (the gate is upload_guard's own count)", st == 200 and len(calls) == 1, (st, len(calls)))
daw_return.subprocess = subprocess
rec_p = sd / daw_return.PRINTS
rec_p.unlink(missing_ok=True)
st, b = ask("/daw/reaper", "POST", json.dumps({"name": T}).encode(), "application/json")
check("an export without the DAW's mix (2.1.0's) keeps no record", st == 200 and not rec_p.exists(), (st, b[:200]))
st, b = ask("/daw/version?" + q(name=T, set=SET, lane="guitar", file="G.wav", printed_from="export"), "POST", wav_float(g1.T))
m0 = js(b)
check("the lane's menu with no export on record: 200, nothing set aside, and it says so", st == 200 and "printed" not in m0 and any("no project exported" in s for s in m0.get("said") or []), (st, b[:300]))
st, b = ask("/daw/reaper", "POST", json.dumps({"name": T, "daw": {"set": SET, "mix": MIX, "versions": {}}}).encode(), "application/json")
rec = json.load(open(rec_p, encoding="utf-8"))["exports"][0] if rec_p.exists() else {}
check("an export with the DAW's mix keeps what it printed, lane by lane, in the set's folder", st == 200 and rec.get("lanes", {}).get("guitar") == daw_return.snapshot(GUITAR)
      and rec.get("project", "").endswith(".zip") and js(b).get("mix", {}).get("printed", {}).get("guitar") == rec["lanes"]["guitar"], (st, rec))
moved = json.loads(json.dumps(MIX))
moved["strips"]["guitar"]["trim_db"] = 3.0                # the lane changed since the export: the stem still carries what the project printed
st, b = ask("/daw/version?" + q(name=T, set=SET, lane="guitar", file="G.wav", printed_from="export"), "POST", wav_float(g1.T))
m1 = js(b)
check("the lane's menu sends no settings: the version carries the export's print, named by its time", st == 200 and m1.get("printed") == daw_return.snapshot(GUITAR)
      and (m1.get("printed_from") or {}).get("export") == rec.get("made") and any("exported on" in s for s in m1.get("said") or []), (st, b[:400]))
st, b = ask("/daw/version?" + q(name=T, set=SET, lane="bass", file="B.wav", printed_from="export"), "POST", wav_float(parts["bass"]))
check("a lane the export printed nothing into: {} (sent, nothing to set aside)", st == 200 and js(b).get("printed") == {}, (st, b[:300]))
for k in range(9):
    daw_return.remember(d, {"set": SET, "printed": {"guitar": {"trim_db": k}}}, f"p{k}.zip")
recs = json.load(open(rec_p, encoding="utf-8"))["exports"]
check("the record keeps the newest eight, the newest first", len(recs) == 8 and recs[0]["project"] == "p8.zip" and recs[-1]["project"] == "p1.zip", [r["project"] for r in recs])

# 11. G1-1 (2.1.0's soak leftover: «daw-printed matching the newest export only»): two exports that printed the lane differently, a stem rendered
# from the older one takes the older print (picked in the lane menu from the records shown with their time, ?export=ID), not the newest; past
# eight records the listing says the older ones are gone, in words; the switch off, the listing answers nothing
rec_p.unlink(missing_ok=True)
st, b = ask("/daw/reaper", "POST", json.dumps({"name": T, "daw": {"set": SET, "mix": MIX, "versions": {}}}).encode(), "application/json")
GUITAR_B = {"gain_db": -3.0, "pan": 0.3, "trim_db": -2.0, "width": 0.8}
MIX_B = dict(MIX, strips=dict(MIX["strips"], guitar=GUITAR_B))
st2, b2 = ask("/daw/reaper", "POST", json.dumps({"name": T, "daw": {"set": SET, "mix": MIX_B, "versions": {}}}).encode(), "application/json")
st, b = ask("/daw/exports?" + q(name=T, set=SET))
ex = js(b)
ids = [r.get("id") for r in ex.get("exports") or []]
check("two exports listed, the newest first, each with its own name and time, the lanes it printed into, nothing gone",
      st == 200 and st2 == 200 and len(ids) == 2 and len(set(ids)) == 2 and all(ids) and all(r.get("made") for r in ex["exports"])
      and "guitar" in ex["exports"][0]["lanes"] and ex.get("keep") == 8 and ex.get("dropped") == 0 and ex.get("said") == "", (st, b[:500]))
old_id, new_id = (ids + ["", ""])[1], (ids + ["", ""])[0]
st, b = ask("/daw/version?" + q(name=T, set=SET, lane="guitar", file="G old.wav", printed_from="export"), "POST", wav_float(g1.T))
mn = js(b)
check("asked with no export named it takes the newest export's print (as before): not what the older project printed",
      st == 200 and mn.get("printed") == daw_return.snapshot(GUITAR_B) and (mn.get("printed_from") or {}).get("id") == new_id, (st, b[:400]))
st, b = ask("/daw/version?" + q(name=T, set=SET, lane="guitar", file="G old.wav", printed_from="export", export=old_id), "POST", wav_float(g1.T))
mo = js(b)
po = (mo.get("files") or [{}])[0].get("path", "")
check("a stem rendered from the older export, that export picked: the older record's print, named by its id and time",
      st == 200 and mo.get("printed") == daw_return.snapshot(GUITAR) and (mo.get("printed_from") or {}).get("id") == old_id
      and any("exported on" in s for s in mo.get("said") or []), (st, b[:400]))
go = lane(daw_out.plan(d, {"set": SET, "mix": MIX, "versions": {"guitar": po}}, derived()), "guitar")["audio"] if po else g1 * 0 + 1
check(f"…and as the lane's version it nulls against the lane that export printed: {dbfs(go - g1):.1f} dBFS (≤ −60)", dbfs(go - g1) <= -60, dbfs(go - g1))
before = sorted(p.name for p in (d / "derived").glob("return-*"))
st, b = ask("/daw/version?" + q(name=T, set=SET, lane="guitar", file="G.wav", printed_from="export", export="20200101-000000"), "POST", wav_float(g1.T))
check("an export no longer on record: 400 in words (the newest eight kept, pick one of those), nothing written",
      st == 400 and "no longer on record" in js(b).get("error", "") and "newest 8" in js(b).get("error", "")
      and sorted(p.name for p in (d / "derived").glob("return-*")) == before, (st, b[:300]))
for k in range(9):
    daw_return.remember(d, {"set": SET, "printed": {"guitar": {"trim_db": k}}}, f"q{k}.zip")
st, b = ask("/daw/exports?" + q(name=T, set=SET))
ex = js(b)
check("past eight records: eight listed and the older ones said gone, in words (3 of 11)", st == 200 and len(ex.get("exports") or []) == 8
      and ex.get("dropped") == 3 and "3 older exports are no longer on record" in ex.get("said", ""), (st, b[:400]))
check("…and the record of before (no id) is still named by its time", daw_return.rec_id({"made": "2026-12-03 10:00:00"}) == "2026-12-03 10:00:00")
(lab.USER_DIR / "settings.json").write_text(json.dumps({"saved_at": 1, "keys": {}}), encoding="utf-8")
st, b = ask("/daw/exports?" + q(name=T, set=SET))
check("the switch off: the listing is refused as the way back is (403, in words), as in 2.1.0 nothing of it answers", st == 403 and "DAW: next features" in js(b).get("error", ""), (st, b[:200]))
(lab.USER_DIR / "settings.json").write_text(json.dumps({"saved_at": 1, "keys": {"yue2.daw.next": "1"}}), encoding="utf-8")

srv.shutdown()
print("all passed" if not bad else f"{len(bad)} FAILED")
sys.exit(1 if bad else 0)
