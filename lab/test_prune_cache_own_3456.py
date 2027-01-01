"""HERESY 3456 (the audit of 16.12.2026): the hourly prune_cache keeps the lab's own files in lab/cache (artist-loras.json, a recording's rec-<id>.*)
and still deletes the caches of takes no longer in the library. The function is taken from lab.py as written, run on a temp folder.
    python3 lab/test_prune_cache_own_3456.py"""
import ast
import os
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
src = (HERE / "lab.py").read_text(encoding="utf-8")
tree = ast.parse(src)
keep = [n for n in tree.body if (isinstance(n, ast.Assign) and any(getattr(t, "elts", [None])[0] is not None and getattr(t.elts[0], "id", "") == "CACHE_OWN"
        for t in n.targets if isinstance(t, ast.Tuple))) or (isinstance(n, ast.FunctionDef) and n.name == "prune_cache")]
assert len(keep) == 2, "CACHE_OWN or prune_cache not found in lab.py"
with tempfile.TemporaryDirectory() as t:
    t = Path(t)
    cache, outputs = t / "cache", t / "outputs"
    cache.mkdir(); outputs.mkdir(); (outputs / "20261216-120000-take").mkdir()
    for name in ("20261216-120000-take.gloss.json", "20261101-000000-gone.spec", "artist-loras.json", "rec-ab12.wav", "rec-ab12.words.json.part", "voiceguard-off", "wav-now.wav", "wav-old.wav"):   # 3548: voiceguard-off; 3571: wav-*
        (cache / name).write_text("x")
    os.utime(cache / "wav-old.wav", (time.time() - 86400,) * 2)   # an MP3 take decoded a day ago goes, one in use stays
    ns = {"CACHE": cache, "OUTPUTS": outputs, "time": time}
    exec(compile(ast.Module(body=keep, type_ignores=[]), "lab.py", "exec"), ns)
    gone = ns["prune_cache"]()
    left = sorted(p.name for p in cache.iterdir())
    assert gone == 2, gone
    assert left == ["20261216-120000-take.gloss.json", "artist-loras.json", "rec-ab12.wav", "rec-ab12.words.json.part", "voiceguard-off", "wav-now.wav"], left
print("test_prune_cache_own_3456: ok")
