"""HERESY 3484 (FartyPants, issue #54): on Windows every file made from a take came back 404. The engine compared a path written with backslashes against «…/»; and the lab
named some files «derived\\…», which the engine refuses before it looks. Read here: the engine compares the generic spelling and opens the native one; no name the page asks by is a bare str(Path);
the marks kept with backslashes read as the page asks.    .venv/bin/python lab/test_win_derived_3484.py"""
import json
import re
import sys
import tempfile
from pathlib import Path, PureWindowsPath
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import derived_marks  # noqa: E402
fails = []


def check(name, ok, *more):
    print(("OK   " if ok else "FAIL ") + name + ("" if ok or not more else f"  {more}"))
    if not ok:
        fails.append(name)


src = (HERE.parent / "build" / "tools" / "yue-server.cpp").read_text(encoding="utf-8")
body = src[src.index('svr.Get("/library/file"'):src.index('svr.Get("/library/listen"')]
check("the engine compares the generic spelling", "dir.generic_string(), f = file.generic_string()" in body and "dir.string()" not in body)
check("and opens the native one", "set_file_content(file.string(), type)" in body)
d, f = PureWindowsPath(r"D:\Studio\outputs\t\derived"), PureWindowsPath(r"D:\Studio\outputs\t\derived\x\a.flac")
check("the old rule refused such a file, the new one finds it", not str(f).startswith(str(d) + "/") and f.as_posix().startswith(d.as_posix() + "/"))
check("a neighbour «derived-x» is still refused", not PureWindowsPath(r"D:\Studio\outputs\t\derived-x\a").as_posix().startswith(d.as_posix() + "/"))
for name in ("api.py", "lab.py", "derived_marks.py", "orchestra.py", "lora_bases.py"):
    s = (HERE / name).read_text(encoding="utf-8")
    bad = [x for x in re.findall(r"str\([^\n]*?relative_to\([^\n]*", s) if re.search(r"outputs / name|OUTPUTS / name|d\.resolve\(\)|folder\.relative_to|rglob\(\"\*\.safetensors", x)]
    check(f"{name}: no name for the page is a bare str(Path)", not bad, bad)
with tempfile.TemporaryDirectory() as t:
    t = Path(t)
    (t / "derived" / "x").mkdir(parents=True)
    (t / "derived" / "x" / "a.flac").write_bytes(b"1")
    m = derived_marks.mark(t, "derived/x/a.flac", rating=1)
    check("a mark is kept under derived/…", list(derived_marks.read(t)) == ["derived/x/a.flac"], m)
    # HERESY 3497: on every system: a song made on Windows may have been brought to another one
    (t / "derived" / "x" / "b.flac").write_bytes(b"2")
    (t / "derived" / "marks.json").write_text(json.dumps({"derived\\x\\a.flac": {"rating": 1}, "derived\\x\\gone.flac": {"rating": 1}}), encoding="utf-8")
    check("an old mark with backslashes is read as the page asks, that of a file gone is not", derived_marks.read(t) == {"derived/x/a.flac": {"rating": 1}}, derived_marks.read(t))
    derived_marks.mark(t, "derived/x/b.flac", fav=True)
    check("  and the next mark keeps it", derived_marks.read(t) == {"derived/x/a.flac": {"rating": 1}, "derived/x/b.flac": {"fav": True}}, derived_marks.read(t))
    if sys.platform != "win32":
        (t / "derived" / "x\\c.flac").write_bytes(b"3")
        derived_marks.mark(t, "derived/x\\c.flac", rating=-1)
        check("  a file whose own name holds a backslash keeps its mark here", derived_marks.read(t).get("derived/x\\c.flac") == {"rating": -1}, derived_marks.read(t))
print("all good" if not fails else f"{len(fails)} failed: {fails}")
sys.exit(bool(fails))
