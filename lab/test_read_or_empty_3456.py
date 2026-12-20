"""HERESY 3456 (the audit of 16.12.2026): backups.read_or_empty, the read before a small user file is written again: absent reads empty; broken
is put aside (NAME.broken-STAMP) and reads empty, never written over; held (any other OSError) raises, so the write after it does not put an
empty file over the user's. play_history, the API's owed filings, the instrument map and the C2PA settings read through it.
    python3 lab/test_read_or_empty_3456.py"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import backups  # noqa: E402

with tempfile.TemporaryDirectory() as t:
    t = Path(t)
    assert backups.read_or_empty(t / "none.json", []) == []
    (t / "ok.json").write_text('[{"job": 1}]', encoding="utf-8")
    assert backups.read_or_empty(t / "ok.json", []) == [{"job": 1}]
    (t / "bad.json").write_text('[{"job": 1}, {"jo', encoding="utf-8")
    assert backups.read_or_empty(t / "bad.json", []) == []
    aside = list(t.glob("bad.json.broken-*"))
    assert len(aside) == 1 and aside[0].read_text(encoding="utf-8").startswith('[{"job": 1}') and not (t / "bad.json").exists()
    (t / "dir.json").mkdir()                             # a read that fails with an OSError other than «not there»
    try:
        backups.read_or_empty(t / "dir.json", [])
    except OSError:
        pass
    else:
        raise AssertionError("a held file read as empty")
print("test_read_or_empty_3456: ok")
