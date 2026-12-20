#!/usr/bin/env python3
"""HERESY 3477: a raw folder with links whose files have left (raw recordings deleted once their prepared set held them all) counts what is there;
it failed GET /datasets whole, every other folder and set with it."""
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import training as T

with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    (d / "a.wav").write_bytes(b"x" * 10)
    (d / "a.txt").write_text("caption")
    os.symlink(d / "gone.wav", d / "b.wav")
    (d / "b.txt").write_text("caption")
    got = T._raw_count(d)
    assert (got["tracks"], got["bytes"], got["captions"]) == (1, 10, 1), got
print("ok: a dangling link is not a track")
