"""HERESY 3573 (the audit of 28.12.2026, A-90): the cause of a failure said in words, never a progress bar, a Python warning or a frame of a traceback, and
every place of the lab asks the one helper (failwords.cause): the last line of a stderr taken by hand is refused here.
    python3 lab/test_failwords_3573.py"""
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import failwords  # noqa: E402

bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:400] + ")"))
    if not ok:
        bad.append(what)


BAR = "\r  0%|          | 0/13 [00:00<?, ?it/s]\r  8%|\u258a         | 1/13 [00:10<02:00, 10.05s/it]"
WARN = "/x/torch/nn/f.py:12: FutureWarning: this will change\n  warnings.warn(\n"
for what, err, code, want in (
        ("the audit's own: a split stopped in its bar", WARN + BAR, -15, "it was stopped"),
        ("a bar after the error", "Traceback (most recent call last):\n  File \"a.py\", line 3, in f\n    g()\n    ~~~^^\nValueError: no sound in the file\n" + BAR, 1, "no sound in the file"),
        ("a warning last", "RuntimeError: the model file is broken\n" + WARN, 1, "the model file is broken"),
        ("a process that fell: faulthandler's first line, not its frames (3602)", "Loading: 40%|\u2588 | 2/5 [00:10<00:15, 5.0s/it]\nWindows fatal exception: access violation\n\nThread 0x00001a2c "
         "(most recent call first):\n  File \"threading.py\", line 331 in wait\n\nCurrent thread 0x0000 (most recent call first):\n  File \"artist_job.py\", line 441 in <module>\n\n"
         "Extension modules: numpy._core (total: 1)\n", 3221225477, "it crashed: access violation"),
        ("a fault that was caught, and an error after it", "Windows fatal exception: code 0x80010108\n\nCurrent thread 0x01 (most recent call first):\n  File \"x.py\", line 1 in f\nRuntimeError: no such painter\n", 1, "no such painter"),
        ("a module not here", "Traceback (most recent call last):\n  File \"a.py\", line 1, in <module>\n    import librosa\nModuleNotFoundError: No module named 'librosa'\n", 1, "No module named 'librosa'"),
        ("a class whose words say nothing alone", "KeyError: 'vocals'\n", 1, "KeyError: 'vocals'"),
        ("a class with no words", "Traceback (most recent call last):\nMemoryError\n", 1, "the memory ran out"),
        ("the card", "torch.OutOfMemoryError: CUDA out of memory. Tried to allocate 2.00 GiB\n", 1, "CUDA out of memory. Tried to allocate 2.00 GiB"),
        ("ffmpeg's cause, not its closing words", "[in#0] Invalid data found when processing input\nConversion failed!\n", 1, "[in#0] Invalid data found when processing input"),
        ("two errors in a row: the last raised", "ValueError: a\n\nDuring handling of the above exception, another exception occurred:\n\nTraceback (most recent call last):\n  File \"b\", line 2, in g\nRuntimeError: b\n", 1, "b"),
        ("a plain word of ours", "the Remaster stopped: ffmpeg is not here\n", 1, "the Remaster stopped: ffmpeg is not here"),
        ("bytes, and colours", b"\x1b[31mno room left on the disk\x1b[0m\n", 1, "no room left on the disk"),
        ("nothing said, ended by the system", "", -9, "the system ended it (most often the memory ran out)"),
        ("nothing said, a code", "\n", 3, "it ended with code 3 and said nothing"),
        ("nothing at all", None, None, "no output")):
    got = failwords.cause(err, code=code)
    check(f"{what}: «{want}»", got == want, got)
long = failwords.cause("x" * 900)
check("a long one is cut with a sign", len(long) == failwords.SAID_MAX and long.endswith("\u2026"), len(long))
p = subprocess.run([sys.executable, "-c", "import warnings, sys; warnings.warn('soon'); sys.stderr.write('\\r 40%|####      | 4/10'); raise SystemExit('the stem is empty')"], capture_output=True, text=True)
check("a real process: its last word, not its bar", failwords.cause(p.stderr, code=p.returncode) == "the stem is empty", (p.stderr, failwords.cause(p.stderr)))

# ── the class: a stderr's last line, or its last letters, taken for the cause anywhere in the lab
HAND = re.compile(r"(?:stderr|\berr\b|\bwords\b|\bsaid\b|\btail\b)[^\n]*(?:splitlines\(\)[^\n]*\[-[1-9]:?\]|strip\(\)\)?\[-\d+:\])")
here = []
for f in sorted(HERE.glob("*.py")) + sorted((HERE / "builtin_steps").rglob("*.py")):
    if f.name.startswith("test_") or f.name == "failwords.py":
        continue
    for i, ln in enumerate(f.read_text(encoding="utf-8").split("\n"), 1):
        if HAND.search(ln) and "json.loads" not in ln and "stdout" not in ln:
            here.append(f"{f.name}:{i}: {ln.strip()[:110]}")
oom = failwords.cause("torch.OutOfMemoryError: CUDA out of memory. Tried to allocate 34.00 MiB. " + "Of the allocated memory 13.2 GiB is allocated by PyTorch. " * 8 + "try setting PYTORCH_CUDA_ALLOC_CONF")
check("a card out of memory, one long line: from its beginning (3602)", oom.startswith("CUDA out of memory. Tried to allocate 34.00 MiB") and len(oom) <= failwords.SAID_MAX, oom)
check("no place takes the last line of a stderr for the cause", not here, here)
asks = sum(f.read_text(encoding="utf-8").count("failwords.cause(") for f in list(HERE.glob("*.py")) + list((HERE / "builtin_steps").rglob("*.py")) if not f.name.startswith("test_"))
check("they ask failwords (60 places and more)", asks >= 60, asks)
print("all good" if not bad else f"{len(bad)} failed: {bad}")
sys.exit(bool(bad))
