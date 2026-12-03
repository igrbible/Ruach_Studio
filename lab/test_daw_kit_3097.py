"""HERESY 3097 (Viktor 28.11.2026, «и да, и нет»): beside the whole drums the drum kit's pieces (3085's MDX23C DrumSep) are the DAW's lanes of
their own, muted wherever a mix says nothing of them, and no part of the rest; a neutral mix is the source again with them; a piece the mix
unmutes plays on top of the whole drums (the user's choice). The lanes (daw.set_info), the rest (daw.chunk, daw.peaks, daw_play's window),
kit_waits on both schemas, daw_job end to end (ruach.mix/1, plenio.stem_mix/1, a bounce), the neutral report, the Remaster's rule, and the
page's two halves (the mixer mutes a kit lane it has no word of and always says its mute; the Remaster's levels say Off for a piece).
    python3 lab/test_daw_kit_3097.py"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import daw  # noqa: E402
import daw_mix  # noqa: E402
import daw_play  # noqa: E402

bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got) + ")"))
    if not ok:
        bad.append(what)


rate, n = 48000, 48000 * 2
rng = np.random.default_rng(3085)
parts = {k: rng.standard_normal((n, 2)) * 0.03 for k in ("vocals", "drums", "bass", "other")}
kit = {k: rng.standard_normal((n, 2)) * 0.01 for k in daw.KIT}   # the pieces: not the drums' exact share, as a separator's are not
rest_true = rng.standard_normal((n, 2)) * 0.005
source = sum(parts.values()) + rest_true

tmp = Path(tempfile.mkdtemp(prefix="daw-kit-"))
d = tmp / "t1"
sd = d / "derived" / "stems-four-kit"
sd.mkdir(parents=True)
(d / "meta.json").write_text("{}")
sf.write(str(d / "audio.wav"), source, rate, subtype="FLOAT")
files = []
for k, x in list(parts.items()) + list(kit.items()) + [("instrumental", parts["drums"] + parts["bass"] + parts["other"])]:
    sf.write(str(sd / f"{k}.flac"), x, rate, subtype="PCM_24")
    files.append({"name": k, "file": f"{k}.flac"})
json.dump({"id": "stems-four-kit", "kind": "stems", "mode": "four", "source": "the take", "files": files}, open(sd / "manifest.json", "w"))
rd = lambda p: sf.read(str(p), dtype="float64", always_2d=True)[0]   # noqa: E731
q = {k: rd(sd / f"{k}.flac") for k in list(parts) + list(daw.KIT)}  # as written (24-bit)
src = rd(d / "audio.wav")

# ---- 1. the lanes
info = daw.set_info(d, "derived/stems-four-kit", [])
names = [s["name"] for s in info["strips"]]
flag = {s["name"]: bool(s.get("kit")) for s in info["strips"]}
check("lanes: the whole drums, bass, other, vocals and each piece of the kit; the instrumental left out",
      names == ["vocals", "drums", "bass", "other", *daw.KIT], names)
check("  each piece says kit, the whole drums and the others do not", all(flag[k] for k in daw.KIT) and not any(flag[k] for k in parts), flag)
check("  waiting: the six pieces", daw.waiting(info) == list(daw.KIT), daw.waiting(info))
check("  in_rest: the parts yes, the kit no, an added lane no", all(daw.in_rest(s) for s in info["strips"] if s["name"] in parts)
      and not any(daw.in_rest(s) for s in info["strips"] if s.get("kit")) and not daw.in_rest({"name": "pad", "added": True}))

# a set of pieces without the whole drums: the pieces are its parts, nothing waits
sd2 = d / "derived" / "stems-kitonly"
sd2.mkdir()
for k in ("vocals", *daw.KIT):
    sf.write(str(sd2 / f"{k}.flac"), q.get(k, parts.get(k)), rate, subtype="PCM_24")
json.dump({"id": "stems-kitonly", "kind": "stems", "mode": "four", "source": "the take", "files": [{"name": k, "file": f"{k}.flac"} for k in ("vocals", *daw.KIT)]},
          open(sd2 / "manifest.json", "w"))
info2 = daw.set_info(d, "derived/stems-kitonly", [])
check("  no whole drums: the pieces are plain parts, none waits", not daw.waiting(info2) and all(daw.in_rest(s) for s in info2["strips"]), info2["strips"])

# ---- 2. the rest: the source less the parts, never less the kit
want_rest = src - sum(q[k] for k in parts)
got = sf.read(__import__("io").BytesIO(daw.chunk(d, info, daw.REST, "", 0, 1.0)), dtype="float64", always_2d=True)[0]
check("rest (chunk): the source less vocals, drums, bass, other; the kit not taken off", np.max(np.abs(got - want_rest[:rate])) < 1e-4, np.max(np.abs(got - want_rest[:rate])))
pk = np.array(daw.peaks(d, info, daw.REST, "", 200))
step = n // 200
wp = np.abs(want_rest[: step * 200]).max(axis=1).reshape(200, step).max(axis=1)
check("rest (peaks): the same sum", np.max(np.abs(pk - np.clip(wp, 0, 1))) < 2e-3, np.max(np.abs(pk - wp)))
spec = {"ch": 2, "frames": n, "source": str(d / "audio.wav"), "paths": {},
        "strips": [{"name": s["name"], "own": str(d / s["path"]), "rest": daw.in_rest(s)} for s in info["strips"]]}
w = daw_play._raw(spec, daw.REST, 0, rate).T
check("rest (Forge's way, daw_play): the same sum", np.max(np.abs(w - want_rest[:rate])) < 1e-9, np.max(np.abs(w - want_rest[:rate])))

# ---- 3. kit_waits
V = {"schema": daw_mix.SCHEMA, "strips": {"kick": {"gain_db": 2}, "snare": {"mute": False}, "drums": {"gain_db": -1}}}
before = json.dumps(V, sort_keys=True)
k = daw.kit_waits(info, V)
check("kit_waits: a piece not named is muted, one named without its mute muted with its gain kept, one unmuted stays unmuted",
      k["strips"]["toms"] == {"mute": True} and k["strips"]["kick"] == {"gain_db": 2, "mute": True} and k["strips"]["snare"] == {"mute": False}
      and k["strips"]["drums"] == {"gain_db": -1}, k["strips"])
check("  the value given untouched", json.dumps(V, sort_keys=True) == before)
P = daw.kit_waits(info, {"schema": "plenio.stem_mix/1"})
check("  plenio.stem_mix/1 too", all(P["strips"][x] == {"mute": True} for x in daw.KIT), P)
check("  a set with no kit: the very value", daw.kit_waits(info2, V) is V)

# ---- 4. daw_job end to end
def job(spec_, tag):
    sp = tmp / f"{tag}.json"
    sp.write_text(json.dumps(dict(spec_, set="derived/stems-four-kit")))
    out = tmp / tag
    r = subprocess.run([sys.executable, str(HERE / "daw_job.py"), str(d), str(sp), str(out)], capture_output=True, text=True, timeout=300)
    if r.returncode:
        return None, r.stderr[-800:]
    j = json.loads(r.stdout.strip().splitlines()[-1])
    f = out / j["files"][0]["file"]
    return rd(f), j


y, j = job({"mix": {"schema": daw_mix.SCHEMA, "strips": {}}}, "neutral")
check("daw_job, ruach.mix/1 with nothing said: the source again (the kit waits), said neutral",
      y is not None and np.max(np.abs(y - src)) < 1e-4 and j["report"]["neutral"], j if y is None else (np.max(np.abs(y - src)), j["report"].get("neutral")))
y, j = job({"mix": {"schema": daw_mix.SCHEMA, "strips": {"kick": {"mute": False}}}}, "kick")
check("  the kick unmuted: the source and the kick on top of the whole drums, not said neutral",
      y is not None and np.max(np.abs(y - (src + q["kick"]))) < 1e-4 and not j["report"]["neutral"], j if y is None else np.max(np.abs(y - (src + q["kick"]))))
y, j = job({"mix": {"schema": "plenio.stem_mix/1", "strips": {}}}, "plenio")
check("  plenio.stem_mix/1 with nothing said: the source again", y is not None and np.max(np.abs(y - src)) < 1e-4, j if y is None else np.max(np.abs(y - src)))
y, j = job({"mix": {"schema": daw_mix.SCHEMA, "strips": {}}, "bounce": {"members": ["drums", "kick"], "title": "Drums", "track": "drums_bounce"}}, "bounce")
check("  a bounce of the drums with the kick waiting: the whole drums alone", y is not None and np.max(np.abs(y - q["drums"])) < 1e-4, j if y is None else np.max(np.abs(y - q["drums"])))

# ---- 5. the Remaster and the page
rm = (HERE / "remaster_job.py").read_text()
check("the Remaster: a piece beside the whole drums stays out unless the page gives it a level", 'x not in (cfg.get("levels") or {})' in rm)
con = HERE.parent / "build" / "tools" / "console"
if con.is_dir():
    mx = (con / "heresy-mixer.js").read_text()
    check("the mixer: a kit lane with no word of its mute is muted, at every paint", "function kitWaits()" in mx and "if (s.mute == null) s.mute = true;" in mx
          and mx.index("kitWaits();") > mx.index("function paint()"))
    check("  its mute always said in the value, so an unmuted piece plays on Forge", "else if (isKit(n)) o.mute = false;" in mx)
    dv = (con / "heresy-derived.js").read_text()
    check("  the Remaster's levels: Off for a piece beside the whole drums", '(kit ? "Off" : "preset")' in dv)

print(f"\n{len(bad)} failed" if bad else "\nall passed")
sys.exit(1 if bad else 0)
