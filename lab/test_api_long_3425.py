"""HERESY 3425: POST /api/v1/songs passes the engine's long-song switch (nar_pieces, 2509) and free tempo (1416) as asked, booleans only, and the
OpenAPI names them. No engine, no card.
python3 lab/test_api_long_3425.py"""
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


def song(**more):
    asked.clear()
    code, out = api.handle("POST", "/api/v1/songs", {}, json.dumps(dict({"style": "flamenco", "lyrics": "[Verse]\nla"}, **more)).encode(), {}, ctx)
    return code, out, (asked[0][1] if asked else None)


code, out, sent = song(nar_pieces=True, free_tempo=True)
check("the song is taken (202, its job)", code == 202 and out.get("job") == 7, (code, out))
check("nar_pieces and free_tempo go to the engine as asked", sent and sent.get("nar_pieces") is True and sent.get("free_tempo") is True, sent)
code, out, sent = song(nar_pieces=False)
check("  false goes as false (the engine's «whole», said)", sent and sent.get("nar_pieces") is False and "free_tempo" not in sent, sent)
code, out, sent = song()
check("  left out, neither is sent (the engine's own defaults)", sent is not None and "nar_pieces" not in sent and "free_tempo" not in sent, sent)
code, out, sent = song(nar_pieces="yes", free_tempo=1)
check("  not a boolean: not sent", sent is not None and "nar_pieces" not in sent and "free_tempo" not in sent, sent)
props = api.openapi()["paths"]["/songs"]["post"]["requestBody"]["content"]["application/json"]["schema"]["properties"]
check("the OpenAPI names both", props.get("nar_pieces") == {"type": "boolean"} and props.get("free_tempo") == {"type": "boolean"}, sorted(props))
print("all good" if not bad else f"{len(bad)} failed")
sys.exit(1 if bad else 0)
