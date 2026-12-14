"""HERESY 3307 (Viktor 07.12.2026: «добавим возможность сохранять пользовательские пресеты?»): his own curves of the players' equalizer kept by the lab
in the library of presets (user/presets.json, presets-SCOPE.json for a test page), kind «eq»: saved by name with the 30 bands and the preamp, kept in the
library's ranges, listed in order, the same name saved again replaces the curve, renamed (a name another has refused, one not there a 404), deleted;
the styles beside them untouched; a scope's file never the Studio's own. In a temporary Studio (lab.py loaded with its user folder elsewhere).
    .venv/bin/python lab/test_eq_presets_3307.py"""
import importlib.util
import json
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
os.environ["CUDA_VISIBLE_DEVICES"] = ""
bad, n_ok = [], 0


def check(what, ok, got=""):
    global n_ok
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:600] + ")"))
    if ok:
        n_ok += 1
    else:
        bad.append(what)


tmp = Path(tempfile.mkdtemp(prefix="eqpresets-"))
spec = importlib.util.spec_from_file_location("lab_under_test", HERE / "lab.py")
lab = importlib.util.module_from_spec(spec)
_reader = sys.modules.get("reader")
sys.modules["reader"] = None                           # the lab imported without its Reader: its setup never points the Reader at the real kit
try:
    spec.loader.exec_module(lab)
finally:
    if _reader is not None:
        sys.modules["reader"] = _reader
    else:
        sys.modules.pop("reader", None)
lab.USER_DIR = tmp / "user"
lab.USER_DIR.mkdir(parents=True)
(lab.USER_DIR / "settings.json").write_text("{}")
N = len(lab.eqlib.EQ_F)


def put(o, scope="t"):
    return lab.presets_put(json.dumps(o).encode("utf-8"), scope)


def refused(o, kind=ValueError, scope="t"):
    try:
        put(o, scope)
    except kind as e:
        return str(e) or True
    return False


g1 = [0.0] * N
g1[4], g1[5], g1[6] = 3.0, 4.5, 2.0
check("an empty library lists no curves", lab.presets_get("t")["eqs"] == [], lab.presets_get("t"))
put({"op": "put", "kind": "style", "name": "Pagan trance", "data": "tribal drums, trance pads"})
r = put({"op": "put", "kind": "eq", "name": "H200 warm", "data": {"pre": -4.5, "gains": g1}})
e = r["eqs"]
check("a curve saved by name: its 30 gains and its preamp, the day it was saved", len(e) == 1 and e[0]["name"] == "H200 warm" and e[0]["curve"] == {"pre": -4.5, "gains": g1}
      and len(e[0]["saved"]) == 16, e)
f = json.loads((lab.USER_DIR / "presets-t.json").read_text(encoding="utf-8"))
check("kept in the scope's own file beside the styles, never the Studio's own", f["eqs"] == e and f["styles"][0]["name"] == "Pagan trance" and not (lab.USER_DIR / "presets.json").exists(),
      sorted(p.name for p in lab.USER_DIR.iterdir()))
wild = [20.0] + [-30.0] + [0.123456] * (N - 2)
r = put({"op": "put", "kind": "eq", "name": "Air lift", "data": {"pre": 9, "gains": wild}})
a = [x for x in r["eqs"] if x["name"] == "Air lift"][0]["curve"]
check("kept in the library's ranges, to a tenth of a dB: gains to ±12, the preamp −24 to +6", a["gains"][:3] == [12.0, -12.0, 0.1] and a["pre"] == 6.0, a)
check("listed by name, whatever the case", [x["name"] for x in r["eqs"]] == ["Air lift", "H200 warm"], [x["name"] for x in r["eqs"]])
g2 = [1.0] * N
r = put({"op": "put", "kind": "eq", "name": "H200 warm", "data": {"pre": 0, "gains": g2}})
check("the same name saved again replaces its curve, one preset still", [x["curve"]["gains"][0] for x in r["eqs"] if x["name"] == "H200 warm"] == [1.0] and len(r["eqs"]) == 2, r["eqs"])
check("a curve of 29 gains, a gain not a number or not finite, refused", all(refused({"op": "put", "kind": "eq", "name": "Bad", "data": d}) for d in
      ({"pre": 0, "gains": [0] * (N - 1)}, {"pre": 0, "gains": ["x"] * N}, {"pre": float("nan"), "gains": [0] * N}, {"pre": 0}, None)))
check("a name past the names' rule refused (2462)", bool(refused({"op": "put", "kind": "eq", "name": "a/b", "data": {"pre": 0, "gains": g2}})))
r = put({"op": "rename", "kind": "eq", "name": "H200 warm", "to": "ADAM H200"})
check("renamed: its curve and its day as they were, under the new name, in order", [x["name"] for x in r["eqs"]] == ["ADAM H200", "Air lift"]
      and [x for x in r["eqs"] if x["name"] == "ADAM H200"][0]["curve"]["gains"] == g2, r["eqs"])
check("a rename to a name another preset has refused; one not there, a 404's FileNotFoundError; a new name past the rule refused",
      "another eq preset is named Air lift" == refused({"op": "rename", "kind": "eq", "name": "ADAM H200", "to": "Air lift"})
      and bool(refused({"op": "rename", "kind": "eq", "name": "Gone", "to": "X"}, FileNotFoundError)) and bool(refused({"op": "rename", "kind": "eq", "name": "Air lift", "to": "a|b"})))
r = put({"op": "delete", "kind": "eq", "name": "Air lift"})
check("deleted: the other curve and the style stay", [x["name"] for x in r["eqs"]] == ["ADAM H200"] and r["styles"][0]["name"] == "Pagan trance", r)
check("another scope sees none of them", lab.presets_get("other")["eqs"] == [])
check("an unknown op refused", bool(refused({"op": "move", "kind": "eq", "name": "ADAM H200"})))
print(f"\n{n_ok} passed, {len(bad)} failed")
sys.exit(1 if bad else 0)
