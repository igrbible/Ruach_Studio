"""DAW Ф5 · 07, the bridge's way back (the DAW vision of 28.11.2026: «стем, сведённый в REAPER или Bitwig, той же длины — версия дорожки в
Студии»): a stem worked on in another DAW comes back as a version of the lane it was made from. A same-length file (within 0.05 s, at the lane's
rate) is listed by set_info as a version of Guitar, written to the set's length to the frame; 0.06 s longer, another rate or a lane that is not
there are refused in words that say what to render; a lane found by its title as a host's track keeps it; a mono stem on both sides; a lane a
file laid (3123) takes one too; the API's raw-body route (the REAPER action's) with the newest set that has the lane, and its list of lanes; a
set with no stem come back lists exactly what it listed before. The lab's own Handler on a port of its own, its library a temporary folder:
nothing reaches the Studio.
    python3 lab/test_daw_return_f5.py"""
import importlib.util
import io
import json
import sys
import tempfile
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

import numpy as np
import soundfile as sf

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
spec = importlib.util.spec_from_file_location("lab_under_test", HERE / "lab.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)
import daw  # noqa: E402
import daw_project  # noqa: E402

bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:400] + ")"))
    if not ok:
        bad.append(what)


RATE, SECS = 48000, 4.0
N = int(RATE * SECS)
rng = np.random.default_rng(7)
tmp = Path(tempfile.mkdtemp(prefix="ruach-tret-"))
lab.OUTPUTS = tmp / "outputs"
lab.CACHE = tmp / "cache"
# 2.1.0's safety (03.12.2026): the stem's way back answers only with Engine → Defaults → «DAW: next features» on (yue2.daw.next in the page's
# settings, read by the lab, never written); this library's own settings say which
lab.USER_DIR = tmp / "user"
lab.USER_DIR.mkdir(parents=True, exist_ok=True)


def daw_next(v, scope=""):
    p = lab.USER_DIR / (f"settings-{scope}.json" if scope else "settings.json")
    p.write_text(v if isinstance(v, str) else json.dumps({"saved_at": 1, "keys": {"yue2.daw.next": "1"} if v else {}}), encoding="utf-8")


daw_next(True)
T = "20261202-120000-01-tret"
d = lab.OUTPUTS / T
d.mkdir(parents=True)
(d / "meta.json").write_text(json.dumps({"title": "tret", "seconds": SECS}), encoding="utf-8")
(d / "request.json").write_text(json.dumps({"title": "tret"}), encoding="utf-8")
parts = {k: (rng.standard_normal((N, 2)) * 0.05).astype(np.float32) for k in ("drums", "bass", "guitar", "other")}
sf.write(str(d / "audio.wav"), sum(parts.values()), RATE, subtype="PCM_24")


def make_set(rel, created):
    sd = d / rel
    sd.mkdir(parents=True)
    for k, x in parts.items():
        sf.write(str(sd / f"{k}.flac"), x, RATE, subtype="PCM_24")
    json.dump({"id": sd.name, "kind": "stems", "mode": "four", "source": "the take", "created": created,
               "files": [{"name": k, "file": f"{k}.flac", "title": k.capitalize()} for k in parts]}, open(sd / "manifest.json", "w"))


make_set("derived/stems-old", "2026-12-01 10:00")
make_set("derived/stems-four", "2026-12-02 10:00")
SET = "derived/stems-four"
derived = lambda: lab.derived_list(T)["derived"]   # noqa: E731
before = daw.set_info(d, SET, derived())

srv = ThreadingHTTPServer(("127.0.0.1", 0), lab.Handler)
port = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()


def ask(path, method="GET", body=None, ctype="application/octet-stream"):
    req = urllib.request.Request(f"http://127.0.0.1:{port}" + path, data=body, method=method, headers={"Host": f"127.0.0.1:{port}", "Content-Type": ctype})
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


def wav(seconds, rate=RATE, ch=2, fmt="WAV"):
    x = (rng.standard_normal((int(round(seconds * rate)), ch)) * 0.1).astype(np.float32)
    buf = io.BytesIO()
    sf.write(buf, x, rate, format=fmt, subtype="PCM_24")
    return buf.getvalue(), x


def q(**kw):
    return "&".join(f"{k}={urllib.parse.quote(str(v))}" for k, v in kw.items())


import urllib.parse  # noqa: E402

# off (2.1.0 as it was): the page's route and the API's two refuse in words, nothing is written, the API never holds the body
body, sent = wav(SECS + 0.02)
for v, what in ((False, "the switch off"), ("{not json", "a settings file that does not read"), (None, "no settings file at all")):
    if v is None:
        (lab.USER_DIR / "settings.json").unlink()
    else:
        daw_next(v)
    st, b = ask("/daw/version?" + q(name=T, set=SET, lane="guitar", file="Guitar.wav"), "POST", body)
    e = js(b).get("error", "")
    st2, b2 = ask("/api/v1/takes/" + T + "/version?" + q(lane="guitar", file="Guitar.wav"), "POST", body, "audio/wav")
    st3, b3 = ask("/api/v1/takes/" + T + "/lanes")
    check(f"{what}: /daw/version, the API's version and lanes all 403 in words naming the switch",
          st == st2 == st3 == 403 and "DAW: next features" in e and "2.2.0" in e and js(b2).get("error") == e == js(b3).get("error"), (st, st2, st3, e))
    check(f"{what}: nothing written, the set lists what it listed before", not list((d / "derived").glob("return-*")) and daw.set_info(d, SET, derived()) == before)
daw_next(True, "claude")
st, b = ask("/daw/version?" + q(name=T, set=SET, lane="guitar", file="Guitar.wav", scope="claude"), "POST", body)
check("a page of another scope reads its own settings: ?scope=claude with the switch on there, the main one off, comes back", st == 200 and js(b).get("kind") == "return", (st, b[:300]))
import shutil  # noqa: E402
shutil.rmtree(d / "derived" / js(b)["id"], ignore_errors=True) if st == 200 else None
st, b = ask("/daw/version?" + q(name=T, set=SET, lane="guitar", file="Guitar.wav", scope="bad scope!"), "POST", body)
check("a scope that is not one is off: 403", st == 403, st)
daw_next(True)

body, sent = wav(SECS + 0.02)
st, b = ask("/daw/version?" + q(name=T, set=SET, lane="guitar", file="Guitar.wav", **{"from": "reaper"}), "POST", body)
man = js(b)
check("a stem 0.02 s longer comes back: 200, a branch of kind return named for the lane", st == 200 and man.get("kind") == "return" and man.get("lane") == "guitar", (st, b))
info = daw.set_info(d, SET, derived())
g = next(s for s in info["strips"] if s["name"] == "guitar")
mine = [v for v in g["versions"] if v["path"] == (man.get("files") or [{}])[0].get("path")]
check("set_info lists it as a version of Guitar, «From REAPER · Guitar»", len(mine) == 1 and mine[0]["label"] == "From REAPER · Guitar", [v["label"] for v in g["versions"]])
if mine:
    y, r2 = sf.read(str(d / mine[0]["path"]), dtype="float32", always_2d=True)
    check("written at the lane's rate and to the set's length to the frame, two sides", r2 == RATE and y.shape == (N, 2), (r2, y.shape))
    check("its sound is the stem's, cut by the 0.02 s the rule allows (24-bit)", float(np.abs(y - sent[:N]).max()) < 1e-5, float(np.abs(y - sent[:N]).max()))
    check("its manifest says where it came from and by how much it was off", man.get("returned", {}).get("from") == "reaper" and abs(man["returned"]["off_s"] - 0.02) < 1e-3, man.get("returned"))
other = [s for s in info["strips"] if s["name"] != "guitar"]
check("the other lanes list what they listed before", [s["versions"] for s in other] == [s["versions"] for s in before["strips"] if s["name"] != "guitar"])

body, _ = wav(SECS + 0.06)
st, b = ask("/daw/version?" + q(name=T, set=SET, lane="guitar", file="Guitar.wav"), "POST", body)
e = js(b).get("error", "")
check("0.06 s longer is refused in words: 400, both lengths and what to render", st == 400 and "0:04.060" in e and "0:04.000" in e and "within 0.05 s" in e and "render from 0:00.000 to 0:04.000" in e, (st, e))
body, _ = wav(SECS, rate=44100)
st, b = ask("/daw/version?" + q(name=T, set=SET, lane="guitar", file="g44.wav"), "POST", body)
e = js(b).get("error", "")
check("another rate is refused in words: 400, render it at 48000 Hz, never resampled", st == 400 and "44100 Hz" in e and "render it at 48000 Hz" in e, (st, e))
body, _ = wav(SECS)
st, b = ask("/daw/version?" + q(name=T, set=SET, lane="banjo", file="b.wav"), "POST", body)
e = js(b).get("error", "")
check("a lane that is not there: 400, the set's lanes named", st == 400 and "no lane «banjo»" in e and "guitar" in e, (st, e))
st, b = ask("/daw/version?" + q(name=T, set=SET, lane="guitar", file="x.txt"), "POST", b"#!/bin/sh\necho no\n")
check("what is no sound is refused by the upload gate, nothing written", st == 400 and "Refused" in js(b).get("error", ""), (st, b))
check("refusals leave no branch behind", len(list((d / "derived").glob("return-*"))) == 1, sorted(p.name for p in (d / "derived").glob("return-*")))

body, _ = wav(SECS, ch=1, fmt="FLAC")
st, b = ask("/daw/version?" + q(name=T, set=SET, lane="Bass", file="bass mono.flac"), "POST", body)
man2 = js(b)
check("a lane by its title as the host's track keeps it (Bass), a FLAC: 200, origin «Returned»", st == 200 and man2.get("lane") == "bass" and man2.get("label") == "Returned · bass mono", (st, b))
if st == 200:
    y, _r = sf.read(str(d / man2["files"][0]["path"]), dtype="float32", always_2d=True)
    check("a mono stem laid on both sides", y.shape == (N, 2) and np.array_equal(y[:, 0], y[:, 1]), y.shape)

# the API's own door, the REAPER action's: the file raw, no set named → the newest set with the lane
body, _ = wav(SECS)
st, b = ask("/api/v1/takes/" + T + "/version?" + q(lane="drums", file="Drums.wav", **{"from": "reaper"}), "POST", body, "audio/wav")
man3 = js(b)
check("POST /api/v1/takes/NAME/version, the body raw: 200, into the newest set", st == 200 and man3.get("set") == SET and man3.get("lane") == "drums", (st, b))
st, b = ask("/api/v1/takes/" + T + "/lanes")
ls = js(b).get("sets") or []
check("GET /api/v1/takes/NAME/lanes: each set the newest first, its lanes, length and rate",
      st == 200 and [s["set"] for s in ls] == [SET, "derived/stems-old"] and [x["name"] for x in ls[0]["lanes"]] == ["drums", "bass", "guitar", "other"]
      and ls[0]["rate"] == RATE and abs(ls[0]["seconds"] - SECS) < 1e-6, (st, b))
st, b = ask("/api/v1/takes/no-such/version?lane=drums", "POST", body, "audio/wav")
check("the API on a take that is not here: 404", st == 404, (st, b))
st, b = ask("/api/v1/takes/" + T + "/version?" + q(lane="drums"), "POST", b"")
check("the API without a body: 400 in words", st == 400 and "body" in js(b).get("error", ""), (st, b))

# a lane a file laid (3123's audio lane) takes a version too
lane = daw_project.audio_lane(d, "Pad.wav", wav(SECS)[0])
tr = lane["files"][0]["track"]
body, _ = wav(SECS)
st, b = ask("/daw/version?" + q(name=T, set=SET, lane=tr, file="Pad.wav", **{"from": "bitwig"}), "POST", body)
info = daw.set_info(d, SET, derived())
pad = next(s for s in info["strips"] if s["name"] == tr)
check("an added lane (3123) takes a version: «From Bitwig · Pad»", st == 200 and any(v["label"] == "From Bitwig · Pad" for v in pad["versions"]), (st, [v["label"] for v in pad["versions"]]))

# set_info itself is untouched: the other split hears the returned Guitar as it hears any branch made from that stem (3116), nothing else moves
old = daw.set_info(d, "derived/stems-old", derived())
old_without = daw.set_info(d, "derived/stems-old", [m for m in derived() if m.get("kind") != "return"])
og = next(s for s in old["strips"] if s["name"] == "guitar")
check("the other split lists the returned Guitar too, as any branch of that stem (3116)", any(v["label"] == "From REAPER · Guitar" for v in og["versions"]), [v["label"] for v in og["versions"]])
check("…and nothing but the returns differs there", [[v for v in s["versions"] if not v.get("id", "").startswith("return-")] for s in old["strips"]] ==
      [s["versions"] for s in old_without["strips"]])

srv.shutdown()
print("all passed" if not bad else f"{len(bad)} FAILED")
sys.exit(1 if bad else 0)
