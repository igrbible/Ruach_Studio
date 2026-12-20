"""HERESY 3456 (the audit of 16.12.2026): a take's name from a request is one only when lineage.bad_take lets it: «\\» (Windows), «..», a leading dot
and the empty name refused everywhere a take is opened by name; a second copy in the trash (n~2) is a name there alone.
    python3 lab/test_take_names_3456.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lineage  # noqa: E402

for name in ("20261216-083036-ru-01-4-6b-v2-heun-64-1", "a.b_c-d", "x" * 201, "a b", "тест", "Мой трек 1", "שיר 1", "É é", "歌", "a..b", "_x"):
    assert not lineage.bad_take(name), name
for name in ("", ".hidden", "..", "a/b", "x\\..\\..\\trash\\2026-12-01\\t", "x" * 202, "n~2", "тест~2", "C:x", "a\x00b", "a\n", "a\u202eb",
             " a", "a ", "a.", "-x", "~x", "...", "a|b", "a?", None):
    assert lineage.bad_take(name), name
assert not lineage.bad_take("n~2", trash=True) and lineage.bad_take("..~2", trash=True) and not lineage.bad_take("Мой трек 1~2", trash=True)
assert lineage.bad_take("a/b~2", trash=True) and lineage.bad_take("a\\b~2", trash=True) and not lineage.bad_take("Мой трек 1", trash=True)
print("test_take_names_3456: ok")
