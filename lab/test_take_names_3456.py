"""HERESY 3456 (the audit of 16.12.2026): a take's name from a request is one only when lineage.SAFE says so: «\\» (Windows), «..», a leading dot
and the empty name refused everywhere a take is opened by name; a second copy in the trash (n~2) is a name there alone.
    python3 lab/test_take_names_3456.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lineage  # noqa: E402

for name in ("20261216-083036-ru-01-4-6b-v2-heun-64-1", "a.b_c-d", "x" * 201):
    assert not lineage.bad_take(name), name
for name in ("", ".hidden", "..", "a/b", "x\\..\\..\\trash\\2026-12-01\\t", "a b", "тест", "x" * 202, "n~2"):
    assert lineage.bad_take(name), name
assert not lineage.bad_take("n~2", trash=True) and lineage.bad_take("n~x", trash=True) and lineage.bad_take("..~2", trash=True)
print("test_take_names_3456: ok")
