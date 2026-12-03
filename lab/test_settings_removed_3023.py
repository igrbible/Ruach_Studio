"""HERESY 3023 (the review of 26.11.2026: the claude scope's draft taken out of its file came back, a probe page's storage still holding it and sending it
as new): a settings key removed on purpose is remembered in the file with when (removed_at), so a page that last wrote before that drops its own copy at
load; a key set again forgets its removal; Reset forgets them all; what the page does not own (places' paths) stays. A temporary user folder, never
Viktor's own settings.json.   python3 lab/test_settings_removed_3023.py"""
import importlib.util
import json
import os
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
os.environ.setdefault("CUDA_VISIBLE_DEVICES", "")
spec = importlib.util.spec_from_file_location("lab_under_test", HERE / "lab.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)

bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:400] + ")"))
    if not ok:
        bad.append(what)


TMP = Path(tempfile.mkdtemp(prefix="settings-3023-"))
lab.config_dir = lambda: TMP
put = lambda body, scope="t3023": lab.settings_put(json.dumps(body).encode(), scope)
f = TMP / "settings-t3023.json"
put({"saved_at": 100.0, "keys": {"yue2.draft": "{\"title\":\"x\"}", "yue2.lang": "en"}, "removed": []})
d = json.loads(f.read_text(encoding="utf-8"))
d["paths"] = {"a": "/x"}
f.write_text(json.dumps(d), encoding="utf-8")
put({"saved_at": 200.0, "keys": {}, "removed": ["yue2.draft"]})
d = json.loads(f.read_text(encoding="utf-8"))
check("a key removed on purpose leaves the keys and is remembered with when", "yue2.draft" not in d["keys"] and d.get("removed_at") == {"yue2.draft": 200.0}, d)
check("  what the page does not own (places' paths) stays", d.get("paths") == {"a": "/x"} and d["keys"].get("yue2.lang") == "en", d)
check("  the file as the page reads it carries it (GET /settings)", lab.settings_get("t3023").get("removed_at") == {"yue2.draft": 200.0})
put({"saved_at": 300.0, "keys": {"yue2.draft": "{\"title\":\"y\"}"}, "removed": []})
d = json.loads(f.read_text(encoding="utf-8"))
check("a key set again forgets its removal", d["keys"].get("yue2.draft") == "{\"title\":\"y\"}" and "removed_at" not in d, d)
put({"saved_at": 400.0, "keys": {}, "removed": ["yue2.draft"]})
put({"saved_at": 500.0, "keys": {}, "removed": [], "reset": True})
d = json.loads(f.read_text(encoding="utf-8"))
check("Reset empties the keys and forgets the removals", d["keys"] == {} and "removed_at" not in d, d)
old = time.time() - 91 * 86400
d = json.loads(f.read_text(encoding="utf-8"))
d["removed_at"] = {"yue2.old": old}
f.write_text(json.dumps(d), encoding="utf-8")
put({"saved_at": 600.0, "keys": {"yue2.lang": "ru"}, "removed": []})
d = json.loads(f.read_text(encoding="utf-8"))
check("a removal older than 90 days is forgotten at the next write", "removed_at" not in d, d)
check("Viktor's own settings.json is not touched (a scope's file only)", not (TMP / "settings.json").exists(), sorted(p.name for p in TMP.iterdir()))
print("FAILED: " + ", ".join(bad) if bad else "all passed")
sys.exit(1 if bad else 0)
