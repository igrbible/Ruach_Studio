#!/usr/bin/env python3
"""HERESY 3470: lab/migrate_models.py's log is a journal a run cut short can be undone and resumed by, on a fake Studio of 2.0.6 in a temporary
folder (never this Studio's own).
1. A move killed hard after its third rename (os._exit in a child: no finally, no close): every line it wrote is on the disk (before 3470 the
   log was buffered and lost whole: the undo found nothing to put back), the rename it was in said «moving»; cut_short names the run; the undo
   puts back every file, the tree as it was byte for byte.
2. Killed again, then --apply again: it says the run cut short and goes on; everything ends in its room; the undo brings the old tree back.
3. An old folder's link killed between its new link and the old one's removal: the next run takes it as a bridge (nothing refused), the undo
   takes the new link away and leaves the old one.
4. A throw that is no OSError in the middle of a run: the journal says it («error»), is closed, and the throw comes through.
  .venv/bin/python lab/test_migrate_journal_3470.py"""
import hashlib
import io
import os
import subprocess
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import migrate_models as mm  # noqa: E402

fails = []


def check(name, ok, *more):
    print(("OK   " if ok else "FAIL ") + name + ("" if ok or not more else f"  {more}"))
    if not ok:
        fails.append(name)


OLD = """models/YuE2-3B-Q8_0.gguf
models/YuE2-Vae-F32.gguf
models/SheetSage2-Q8_0.gguf
models/MERT-v2-FullSong-Q8_0.gguf
models/reader/drama-3-gguf/drama-3-Q8_0.gguf
checkpoints/YuE2-3B/model.safetensors
checkpoints/SheetSage2/config.json
universr/pytorch_model.bin
whisper/whisper-large-v3-ct2-float16/model.bin""".split()


def build(root, top_link=False):
    for rel in OLD:
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(("weight " + rel).encode())
    (root / "user").mkdir(exist_ok=True)
    if top_link:                                  # artwork/ a link to the user's own disk
        own = root.parent / (root.name + "-own-artwork")
        (own / "upscalers").mkdir(parents=True)
        (own / "upscalers" / "4x.safetensors").write_bytes(b"x")
        os.symlink(str(own), root / "artwork")


def snapshot(root):
    out = {}
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        for name in filenames + [d for d in dirnames if os.path.islink(os.path.join(dirpath, d))]:
            p = os.path.join(dirpath, name)
            rel = Path(os.path.relpath(p, root)).as_posix()
            if rel.startswith("user/"):
                continue
            out[rel] = ("->" + os.readlink(p)) if os.path.islink(p) else hashlib.sha256(Path(p).read_bytes()).hexdigest()
    return out


def killed_after(root, n, at="rename"):
    """a move in a child that dies hard (os._exit, as a kill) at its n-th rename (at="rename") or at the old link's removal (at="top")"""
    code = (f"import os, sys; sys.path.insert(0, {str(HERE)!r}); import migrate_models as mm\n"
            "real_rename, real_unlink, k = os.rename, os.unlink, [0]\n"
            "def rename(a, b):\n"
            "    k[0] += 1\n"
            f"    if {at == 'rename'!r} and k[0] > {n}: os._exit(9)\n"
            "    real_rename(a, b)\n"
            "def unlink(p):\n"
            f"    if {at == 'top'!r} and str(p).endswith('artwork'): os._exit(9)\n"
            "    real_unlink(p)\n"
            "os.rename, os.unlink = rename, unlink\n"
            f"mm.apply({str(root)!r})\n")
    return subprocess.run([sys.executable, "-c", code], capture_output=True, text=True).returncode


def quiet(fn, *a, **k):
    with redirect_stdout(io.StringIO()):
        return fn(*a, **k)


base = Path(tempfile.mkdtemp(prefix="ruach-journal-"))

# 1. killed after three renames, then undone
root = base / "one"
root.mkdir()
build(root)
before = snapshot(root)
rc = killed_after(root, 3)
check("1: the child died hard mid-move", rc == 9, rc)
rows = mm._rows(root)
moved_now = [r for r in OLD if not (root / r).exists()]
check("1: three files moved before the kill", len(moved_now) == 3, moved_now)
check("1: the journal kept its lines (the run, the moving)", any(r["verb"] == "moving" for r in rows), [r["verb"] for r in rows])
check("1: cut_short names the run", mm.cut_short(root) is not None)
s = quiet(mm.undo, root)
check("1: the undo puts back the three", s.get("undone") == 3 and not s.get("cannot"), s)
check("1: the tree as it was, byte for byte", snapshot(root) == before, set(snapshot(root)) ^ set(before))

# 2. killed, resumed, undone
root = base / "two"
root.mkdir()
build(root)
before = snapshot(root)
killed_after(root, 2)
said = []
s = mm.apply(root, say=said.append)
check("2: the next run says the cut and goes on", any("cut short" in x for x in said), said)
check("2: every file in its room after the resume", all(not (root / r).exists() for r in OLD) and s["refused"] == 0, s)
check("2: nothing cut short any more", mm.cut_short(root) is None)
s = quiet(mm.undo, root)
check("2: the undo puts back all of both runs", s.get("undone", 0) >= len(OLD) and not s.get("cannot"), s)
check("2: the tree as it was, byte for byte", snapshot(root) == before, set(snapshot(root)) ^ set(before))

# 3. an old folder's link cut between its new link and the old one's removal
root = base / "three"
root.mkdir()
build(root, top_link=True)
rc = killed_after(root, 0, at="top")
new = root / mm.WHOLE["artwork"]
check("3: killed with both links there", rc == 9 and os.path.islink(root / "artwork") and os.path.islink(new), rc)
s = mm.apply(root, say=lambda x: None)
check("3: the next run refuses nothing (the old link reads as a bridge)", s["refused"] == 0, s)
s = quiet(mm.undo, root)
check("3: the undo takes the new link away and keeps the old one", not os.path.lexists(new) and os.path.islink(root / "artwork")
      and not s.get("cannot"), s, os.path.lexists(new))

# 4. a throw that is no OSError
root = base / "four"
root.mkdir()
build(root)
real = mm._same_file
k = [0]
real_rename = os.rename


def bad_rename(a, b):
    k[0] += 1
    if k[0] == 2:
        raise RuntimeError("a bug")
    real_rename(a, b)


os.rename = bad_rename
try:
    mm.apply(root, say=lambda x: None)
    threw = False
except RuntimeError:
    threw = True
finally:
    os.rename = real_rename
rows = mm._rows(root)
check("4: the throw comes through", threw)
check("4: the journal says it", any(r["verb"] == "error" and "a bug" in r["words"] for r in rows), [r["verb"] for r in rows])
s = quiet(mm.undo, root)
check("4: the undo puts back the one moved", s.get("undone") == 1 and not s.get("cannot"), s)

print(f"\n{'FAILED ' + str(len(fails)) if fails else 'all passed'}")
sys.exit(1 if fails else 0)
