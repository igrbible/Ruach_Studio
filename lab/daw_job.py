"""HERESY 1470 · the DAW's mixdown: a set of stems through Plenio's stem mixer (plenio_core.audio.stems, Apache-2.0), each strip
the version picked for it, the rest as Plenio keeps it (the source less the set's own parts); written beside the take's other
branches. A mix that peaks above −0.3 dBFS is lowered to it and says by how much (the master is the next step, not this one).
    daw_job.py TAKE_DIR SPEC.json OUTDIR      SPEC: {"set": …, "mix": plenio.stem_mix/1 | ruach.mix/1, "versions": {strip: path}, "print": bool}
HERESY 1531: a ruach.mix/1 value is the Refiner's mixer (daw_mix.py), rendered in the order the page plays it; "print" writes each
audible strip after its pan and each return as its own file beside the mix (stems/NAME.flac).
Prints one line of JSON: the file, the report, the loudness and the time."""
import json, sys, time
from pathlib import Path

import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parent))
import daw
import daw_mix   # HERESY 1531
from plenio_core.audio import stems as pst
from plenio_core.audio.effects import effects_for
from plenio_core.audio.loudness import measure

t0 = time.time()
d, spec, out = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text(encoding="utf-8")), Path(sys.argv[3])
derived = []
for m in sorted((d / "derived").glob("*/manifest.json")):
    try:
        derived.append(json.loads(Path(m).read_text(encoding="utf-8")))
    except ValueError:
        pass
info = daw.set_info(d, spec["set"], derived)
picked = spec.get("versions") or {}
if spec.get("mix") is not None:
    spec["mix"] = daw.kit_waits(info, spec["mix"])   # HERESY 3097: the kit's pieces beside the whole drums muted where the mix says nothing of them
    if (spec.get("mix") or {}).get("schema") == daw_mix.SCHEMA:   # DAW Ф5 · 07: a version come back printed hears only what changed on its lane since
        import daw_return
        spec["mix"] = daw_return.unprinted(spec["mix"], info, picked)


def read(rel):
    x, sr = sf.read(str(daw._inside(d, rel)), dtype="float32", always_2d=True)
    return x.T


source = read(info["source"]).astype(np.float64)
frames, ch = source.shape[1], source.shape[0]


def fit(x):
    if x.shape[0] != ch:
        x = np.repeat(x[:1], ch, axis=0) if x.shape[0] == 1 else x[:ch]
    return np.pad(x, ((0, 0), (0, max(0, frames - x.shape[1]))))[:, :frames]


names, signals, residual, used = [], [], source.copy(), {}
for s in info["strips"]:
    own = fit(read(s["path"]))
    if daw.in_rest(s):                                # HERESY 1929: an added strip (an ambient layer) is no part of the set; 3097: nor the kit
        residual -= own                               # the rest: what the source holds beyond the set's own parts
    path = picked.get(s["name"]) or s["path"]
    if path not in [v["path"] for v in s["versions"]]:
        raise SystemExit(f"{path} is not a version of {s['name']}")
    names.append(s["name"])
    signals.append((own if path == s["path"] else fit(read(path))).astype(np.float32))
    used[s["name"]] = path
# HERESY 2948 (comping): the versions the mix's comped stretches name, each a version of its own stem, read as the picked one is
alts, comped = {}, daw_mix.comp_paths(spec.get("mix")) if (spec.get("mix") or {}).get("schema") == daw_mix.SCHEMA else {}
for s in info["strips"]:
    for p in comped.get(s["name"], []):
        if p not in [v["path"] for v in s["versions"]]:
            raise SystemExit(f"{p} is not a version of {s['name']}")
        alts.setdefault(s["name"], {})[p] = fit(read(p)).astype(np.float64)
for n in comped:
    if n not in alts:
        raise SystemExit(f"a stretch comped on {n}, which is no stem of this set")
files = [{"name": "mix", "file": "mix.flac", "seconds": round(frames / info["rate"], 2)}]
out.mkdir(parents=True, exist_ok=True)
if spec.get("bounce"):                                 # HERESY 2316: what the members put into the master, a lane of its own
    b = spec["bounce"]
    y, report = daw_mix.bounce(info["rate"], [(n, x.astype(np.float64)) for n, x in zip(names, signals)] + [(daw.REST, residual)], spec["mix"], b["members"], alts=alts,
                               dry=bool(b.get("dry")))   # HERESY 2366
    pk = float(np.max(np.abs(y))) if y.size else 0.0
    gain_db, fname = 0.0, "bounce.flac"
    if pk > 0.999:                                    # above full scale: written lower, the lane raised by as much (its fader, a linear gain)
        gain_db = round(20 * np.log10(pk / 0.999), 3)
        if gain_db <= 12:
            y = y / (10 ** (gain_db / 20))
        else:                                         # more than the fader gives back: kept as it is, in floating point
            gain_db, fname = 0.0, "bounce.wav"
    if fname.endswith(".wav"):
        sf.write(str(out / fname), y.T.astype(np.float32), info["rate"], subtype="FLOAT")
    else:
        sf.write(str(out / fname), np.clip(y.T, -1.0, 1.0).astype(np.float32), info["rate"], subtype="PCM_24")
    files = [{"name": b["title"], "title": b["title"], "file": fname, "track": b["track"], "seconds": round(frames / info["rate"], 2)}]
    print(json.dumps({"files": files, "report": report, "versions": used, "gain_db": gain_db, "took": round(time.time() - t0, 1)}, ensure_ascii=False, default=str))
    sys.exit(0)
if (spec.get("mix") or {}).get("schema") == daw_mix.SCHEMA:     # HERESY 1531: the Refiner's mixer
    mixed, report, printed = daw_mix.render(info["rate"], [(n, x.astype(np.float64)) for n, x in zip(names, signals)] + [(daw.REST, residual)],
                                           spec["mix"], keep=bool(spec.get("print")), alts=alts,
                                           waiting=daw.waiting(info))   # HERESY 2948; 3097: a neutral mix is still one with the kit waiting
    lowered = report["lowered_db"]
    if printed:
        (out / "stems").mkdir(exist_ok=True)
        for n, y in printed.items():
            sf.write(str(out / "stems" / f"{n}.flac"), np.clip(y.T, -1.0, 1.0).astype(np.float32), info["rate"], subtype="PCM_24")
            files.append({"name": n, "file": f"stems/{n}.flac", "seconds": round(frames / info["rate"], 2)})
else:
    stems = pst.Stems(info["rate"], tuple(names), tuple(signals), residual.astype(np.float32), source=info["set"])
    settings = pst.parse_mix(json.dumps(daw.kit_waits(info, spec.get("mix") or {"schema": pst.MIX_SCHEMA, "strips": {}})))   # 3097
    mixed, report = pst.mix(stems, settings, effects=effects_for(settings.buses))
    peak = float(np.max(np.abs(mixed))) if mixed.size else 0.0
    lowered = 0.0
    if peak > 10 ** (-0.3 / 20):
        lowered = round(20 * np.log10(peak) + 0.3, 2)
        mixed = mixed * (10 ** (-0.3 / 20) / peak)
sf.write(str(out / "mix.flac"), np.clip(mixed.T, -1.0, 1.0).astype(np.float32), info["rate"], subtype="PCM_24")
loud = measure(mixed, info["rate"]).to_dict()
print(json.dumps({"files": files, "report": report,
                  "versions": used, "lowered_db": lowered, "loudness": loud, "took": round(time.time() - t0, 1)}, ensure_ascii=False, default=str))
