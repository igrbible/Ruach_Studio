"""HERESY 3426: POST /api/v1/songs raises the music stage's ceiling (semantic_sampling.max_tokens, 12,000 frames by default) when the duration
asked is longer, up to 24,000; a shorter duration sends no ceiling (the engine's own holds), and min_seconds still goes beside it. No engine.
python3 lab/test_api_ceiling_3426.py"""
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
    code, out = api.handle("POST", "/api/v1/songs", {}, json.dumps(dict({"style": "fado", "lyrics": "[Verse]\nla"}, **more)).encode(), {}, ctx)
    return code, out, (asked[0][1] if asked else None)


code, out, sent = song(duration=600)
check("10 minutes asked: the ceiling goes up to 15,000 frames", code == 202 and (sent.get("semantic_sampling") or {}).get("max_tokens") == 15000, sent)
code, out, sent = song(duration=480)
check("  8 minutes or less: no ceiling sent (the engine's own 12,000 holds)", sent is not None and "semantic_sampling" not in sent, sent)
code, out, sent = song(duration=1500)
check("  past 16 minutes: held at 24,000 (the page's own limit)", (sent.get("semantic_sampling") or {}).get("max_tokens") == 24000, sent)
code, out, sent = song(duration=600, min_seconds=300)
ss = sent.get("semantic_sampling") or {}
check("  with min_seconds: both go, the floor 7,500 and the ceiling 15,000", ss.get("min_tokens") == 7500 and ss.get("max_tokens") == 15000, sent)
code, out, sent = song(duration=200.2)
check("  a short song is as before", sent is not None and "semantic_sampling" not in sent and sent.get("duration") == 200.2, sent)
print("all good" if not bad else f"{len(bad)} failed")
sys.exit(1 if bad else 0)
