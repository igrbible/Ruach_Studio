"""HERESY 3456 (the audit of 16.12.2026): the Writer's, its versions' and a section job's scope follow the settings' rule (lab.scoped): one outside
[A-Za-z0-9_-]{1,32} is refused, never cleaned into another folder (KIT/writer is Viktor's own), and two long scopes no longer share one.
    python3 lab/test_scope_refused_3456.py"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import creator_versions  # noqa: E402
import section  # noqa: E402
import writer  # noqa: E402

with tempfile.TemporaryDirectory() as k:
    kit = Path(k)
    assert writer._dir(kit, "").name == "writer" and writer._dir(kit, "claude").name == "writer-claude"
    assert writer._dir(kit, "claude-probe-number-1") != writer._dir(kit, "claude-probe-number-2")
    assert creator_versions._dir(kit, "claude").name == "writer-versions-claude"
    for bad in ("тест", "a/b", "../x", "x" * 33, "a b"):
        for f in (lambda s: writer._dir(kit, s), lambda s: creator_versions._dir(kit, s), section._scope):
            try:
                f(bad)
            except ValueError:
                continue
            raise AssertionError(f"not refused: {bad!r}")
    assert not (kit / "writer").exists() or not any((kit / "writer").iterdir())
print("test_scope_refused_3456: ok")
