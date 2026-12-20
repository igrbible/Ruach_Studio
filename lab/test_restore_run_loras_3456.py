"""HERESY 3456 (the audit of 16.12.2026): restoring a trashed training run whose name has adapters in loras/ again (a new run of that name trained
since) brings the old adapters back beside them as loras/RUN@STAMP and says so; nothing in the trash entry is deleted with them.
    python3 lab/test_restore_run_loras_3456.py"""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import training as T  # noqa: E402

with tempfile.TemporaryDirectory() as k:
    kit = Path(k)
    P = T.paths(kit)
    tid = "R@20261201-120000"
    t = T.run_trash(kit) / tid
    (t / "run").mkdir(parents=True)
    (t / "loras").mkdir()
    (t / "loras" / "R.safetensors").write_bytes(b"old final adapter")
    (t / "trashed.json").write_text(json.dumps({"run": "R", "when": 0, "loras": ["R.safetensors"]}), encoding="utf-8")
    (P["loras"] / "R").mkdir(parents=True)
    (P["loras"] / "R" / "R.safetensors").write_bytes(b"new adapter")
    out = T.restore_run(kit, tid)
    assert out["loras"] == ["R.safetensors"] and out.get("loras_aside") == tid, out
    assert (P["loras"] / tid / "R.safetensors").read_bytes() == b"old final adapter"
    assert (P["loras"] / "R" / "R.safetensors").read_bytes() == b"new adapter"
    assert (P["runs"] / "R").is_dir() and not t.exists()
print("test_restore_run_loras_3456: ok")
