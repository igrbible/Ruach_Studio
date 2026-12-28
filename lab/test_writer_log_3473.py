"""HERESY 3473: the Writer's llama-server log turned over at a start once past its size; two files at most; none and a held one are no error."""
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import writer_llm as w  # noqa: E402

bad = 0


def ok(name, cond, why=""):
    global bad
    bad += not cond
    print(("ok    " if cond else "FAIL  ") + name + (f"  ({why})" if why and not cond else ""))


with tempfile.TemporaryDirectory() as d:
    log, one = Path(d) / "writer-llm.log", Path(d) / "writer-llm.1.log"
    w._log_turn(log)
    ok("no log yet: nothing made, nothing raised", not log.exists() and not one.exists())
    log.write_bytes(b"small")
    w._log_turn(log)
    ok("a small one goes on", log.read_bytes() == b"small" and not one.exists())
    w.LOG_MAX = 100
    log.write_bytes(b"a" * 101)
    w._log_turn(log)
    ok("past its size it becomes .1.log", not log.exists() and one.read_bytes() == b"a" * 101)
    log.write_bytes(b"b" * 101)
    w._log_turn(log)
    ok("the one before it goes: two files at most", one.read_bytes() == b"b" * 101 and len(list(Path(d).iterdir())) == 1)
src = (Path(__file__).parent / "writer_llm.py").read_text(encoding="utf-8")
at = src.index('with open(log, "ab") as out')
ok("the server's start turns it before it opens it", "_log_turn(log)" in src[at - 900:at])
print("all passed" if not bad else f"{bad} failed")
sys.stdout.flush()
os._exit(1 if bad else 0)                                  # the Writer's idle thread still looks round: a common exit under it fell with a segfault now and then
