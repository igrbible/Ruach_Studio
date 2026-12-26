"""HERESY 3499: POST /api/v1/songs with "instrumental": true tells the engine so wherever a score is sung (it moves the vocal line's notes to the
instrument there); direct has no score and stays as it was. No engine, no card.
python3 lab/test_api_instrumental_3499.py"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import api  # noqa: E402

bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:300] + ")"))
    if not ok:
        bad.append(what)


asked = []
api._engine = lambda path, body=None, timeout=60: asked.append((path, body)) or {"id": 7}
ctx = {"collection": None, "config_dir": lambda: HERE, "outputs": HERE}


def sent(**more):
    asked.clear()
    api.handle("POST", "/api/v1/songs", {}, json.dumps(dict({"style": "flamenco", "lyrics": "[Verse]\nla"}, **more)).encode(), {}, ctx)
    return asked[0][1] if asked else {}


for mode in ("full", "melody"):
    r = sent(mode=mode, instrumental=True)
    check(f"{mode}, instrumental: the engine is told", r.get("instrumental") is True and r.get("lyrics") == api.INSTRUMENTAL, r)
check("direct, instrumental: as before, tags and no flag", sent(mode="direct", instrumental=True).get("lyrics") == api.INSTRUMENTAL and "instrumental" not in sent(mode="direct", instrumental=True))
check("a sung song: no flag, its own lyrics", "instrumental" not in sent(mode="full") and sent(mode="full").get("lyrics") == "[Verse]\nla")
print("all good" if not bad else f"{len(bad)} failed")
sys.exit(1 if bad else 0)
