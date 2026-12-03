"""HERESY 3007 (the Windows tools' critic of 25.11.2026: «Windows users are told to run bash»): what the Studio tells a Windows person to do for
an engine of the Narrator in its own Python and a missing Qwen painter is the Windows way, Engine → Models and LoRAs, not a bash script;
Linux keeps its words. And an engine's own Python, ENV/bin/python in its manifest, is read as ENV\\Scripts\\python.exe on Windows (winx.native,
2934): Higgs's was «not set up» there however it was made (Higgs itself left in HERESY 3094). Offline; Windows played by the modules' NT and winx.NT.
    .venv/bin/python lab/test_windows_hints_qwen.py"""
import contextlib
import json
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))
import reader  # noqa: E402
import winx  # noqa: E402

ok = 0


def check(cond, what):
    global ok
    if not cond:
        print("FAIL", what)
        sys.exit(1)
    ok += 1
    print("ok  ", what)


@contextlib.contextmanager
def patched(*items):
    was = [(o, n, getattr(o, n)) for o, n, _ in items]
    for o, n, v in items:
        setattr(o, n, v)
    try:
        yield
    finally:
        for o, n, v in was:
            setattr(o, n, v)


# HERESY 3094: Higgs, whose manifest this checked, is gone; the same path rule held on a manifest of its kind (an engine in its own venv)
py = {"id": "python", "all": [".venv-x/bin/python"], "say": "its Python is not set up yet (bash tools/x-setup.sh)",
      "say_nt": "its Python is not set up yet (Engine → Models and LoRAs makes it)"}
setup = {"tier": "", "command": "bash tools/x-setup.sh", "command_nt": "Engine → Models and LoRAs (its Python and its model)", "size": "1 GB"}
weights_src = (LAB / "weights.py").read_text(encoding="utf-8")
check('"label": "Qwen painters"' in weights_src and "Higgs" not in weights_src.split("raise ValueError(\"Higgs TTS 3 was taken out")[0],
      "the part the words name is Engine → Models' own («Qwen painters»); no Higgs part there (HERESY 3094)")
with tempfile.TemporaryDirectory() as t:
    k = Path(t) / "Ruach Studio Тест" / "Тестер Иванов"
    (k / ".venv-x" / "Scripts").mkdir(parents=True)
    (k / ".venv-x" / "Scripts" / "python.exe").write_bytes(b"MZ")
    with patched((reader, "kit", lambda: k), (reader, "NT", True), (winx, "NT", True)):
        miss = reader._missing([py], [])
        check(miss == [], "Windows: an engine's .venv-x\\Scripts\\python.exe made is its Python here (it was «not set up»)")
        (k / ".venv-x" / "Scripts" / "python.exe").unlink()
        check(reader._missing([py], []) == [{"id": "python", "say": py["say_nt"]}], "Windows, none made: its Windows words")
        check(reader._setup_of(setup)["command"] == setup["command_nt"], "Windows: its setup is Engine → Models")
    with patched((reader, "kit", lambda: k), (reader, "NT", False), (winx, "NT", False)):
        check(reader._missing([py], []) == [{"id": "python", "say": py["say"]}], "Linux, none made: its words unchanged")
        (k / ".venv-x" / "bin").mkdir()
        (k / ".venv-x" / "bin" / "python").write_bytes(b"")
        check(reader._missing([py], []) == [] and reader._setup_of(setup)["command"] == "bash tools/x-setup.sh",
              "Linux: bin/python is its Python, the setup bash's")

src = (LAB / "artist.py").read_text(encoding="utf-8")
check(src.count('is not on this machine (" + FETCH_QWEN + ")")') == 2 and 'else "") + " (" + FETCH_QWEN + ")")' in src
      and "(heresy/fetch-heresy.sh)\")" not in src, "artist.py: the three refusals of a missing Qwen painter say FETCH_QWEN")
import artist  # noqa: E402
check(artist.FETCH_QWEN == "heresy/fetch-heresy.sh", "Linux: heresy/fetch-heresy.sh, as before")
check('FETCH_QWEN = "Engine → Models and LoRAs → Qwen painters" if os.name == "nt" else "heresy/fetch-heresy.sh"' in src,
      "Windows: Engine → Models and LoRAs → Qwen painters")
print(f"{ok} passed")
