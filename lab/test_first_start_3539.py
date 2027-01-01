"""HERESY 3539: an install that took «Sing now» has no transcriber; Engine → Models and the rooms then fetch what was left out, the F32 pair with its
Refined mode, through launcher/fetch_models.py --transcriber-only on every system, with its true size; a Studio that has a pair keeps the old road.
Nothing is downloaded: the fetchers are stand-ins.    .venv/bin/python lab/test_first_start_3539.py"""
import os, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import paths
import weights

ok = 0
def check(cond, what, more=""):
    global ok
    if not cond:
        print("FAIL", what, more); sys.exit(1)
    ok += 1; print("PASS", what)

with tempfile.TemporaryDirectory() as d:
    k = Path(d)
    misc = k / paths.MISC
    misc.mkdir(parents=True); (k / "launcher").mkdir(); (k / "heresy").mkdir()
    (k / "launcher" / "fetch_models.py").write_text("import sys\nprint('fetch_models', *sys.argv[1:])\n"
        f"print('done      {paths.MISC}/SheetSage2-F32.gguf')\nprint('models: every file here')\n", encoding="utf-8")
    (k / "heresy" / "fetch-heresy.sh").write_text("echo fetch-heresy \"$@\"\n", encoding="utf-8")
    real, weights._bash = weights._bash, lambda: "/bin/bash"
    plat, name = weights.sys.platform, os.name
    def run(args):
        weights.JOB.update(kind="fetch", lines=[], restart=False, counts=None)
        weights._run(k, args, True)
        return list(weights.JOB["lines"])
    try:
        check(weights.parts_of(k, nt=False)["transcriber"] == "2.9 GB", "no transcriber here: its size is the whole of what was left out")
        got = run(["--only", "transcriber"])
        check(got[0] == "fetch_models --transcriber-only --yes" and not any("fetch-heresy" in x for x in got) and weights.JOB["restart"] is True,
              "the room's button brings the F32 pair and Refined, with no check of the lighter pair after it, and asks for the engine's restart", got)
        check(run(["--only", "none", "--refined", "F16", "--yes"])[0].startswith("fetch_models"), "  Refined asked first brings the same")
        check(run(["--only", "whisper"])[0] == "fetch-heresy --only whisper", "  Whisper goes its old road")
        for q in ("F32", "Q8_0"):
            for f in misc.iterdir():
                f.unlink()
            for n in ("SheetSage2", "MERT-v2-FullSong"):
                (misc / f"{n}-{q}.gguf").write_bytes(b"x")
            check(weights.parts_of(k, nt=False)["transcriber"] == weights.PARTS["transcriber"] and run(["--only", "transcriber"])[0] == "fetch-heresy --only transcriber",
                  f"  the {q} pair here: the part as before")
    finally:
        weights._bash = real
print(f"{ok} passed")
