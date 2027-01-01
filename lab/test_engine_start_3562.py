#!/usr/bin/env python3
"""HERESY 3562: the engine's start, step by step. lab/engine_start.py over files of its own in a temporary folder (a start that goes on, one that is up, one
that failed with its word and one that died without, an old engine that writes no line, the last good start as «usual»); who may ask the lab's own port;
then the real start.sh and launcher/start.py with a stand-in for the engine: their steps in their order, a missing file named, the file of the start before
kept. No card, no network, no port of the Studio's.
  python3 lab/test_engine_start_3562.py [ROOT]      ROOT: a tree with start.sh and launcher/ (this Studio's heresy/root or its own folder without it)"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(os.path.abspath(__file__)).parent
sys.path.insert(0, str(HERE))
PORT = "17999"
os.environ["YUE2CPP_PORT"] = PORT
import engine_start as e  # noqa: E402
import paths  # noqa: E402

VAE, MODEL = paths.ENGINE_VAE + "/YuE2-Vae-F32.gguf", paths.ENGINE_YUE2 + "/YuE2-3B-Q5_K_M.gguf"   # the test tree's, as start.sh asks for them

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else next((r for r in (HERE.parent / "heresy" / "root", HERE.parent) if (r / "start.sh").is_file()), HERE.parent)
bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:500] + ")"))
    if not ok:
        bad.append(what)


base = Path(tempfile.mkdtemp(prefix="ruach-3562-"))
try:
    kit = base / "kit"
    (kit / "tmp").mkdir(parents=True)
    f, me, now = e.file_of(kit), os.getpid(), 1000.0
    gone = subprocess.Popen([sys.executable, "-c", ""])
    gone.wait()

    def write(rows, last=False):
        e.file_of(kit, last).write_text("".join(f"{t}\t{k}\t{w}\n" for t, k, w in rows), encoding="utf-8")

    check("no start written: none, and nothing invented", e.state(kit)["state"] == "none" and not e.state(kit)["steps"])
    write([(980, "begin", f"{me} start.sh"), (980, "environment", ""), (981.5, "card", ""), ("983,25", "engine", "Q8_0 4.6G"), (984, "device", "")])
    real, e._answers = e._answers, lambda n: False
    s = e.state(kit, now)
    check("a start that goes on: each step until the next, the last until now, a comma in the time read",
          s["state"] == "starting" and [(x["key"], x["s"], x["state"]) for x in s["steps"]] == [("environment", 1.5, "done"), ("card", 1.8, "done"), ("engine", 0.8, "done"), ("device", 16.0, "now")], s)
    e._answers = lambda n: True
    s = e.state(kit, now)
    check("an engine from before 3562 writes no line, yet answers: up, its last step's time not told", s["state"] == "up" and s["took"] is None and s["steps"][-1]["s"] is None, s)
    e._answers = lambda n: False
    write([(980, "begin", f"{gone.pid} start.sh"), (980, "environment", ""), (984, "device", "")])
    s = e.state(kit, now)
    check("the process gone with no «ready»: failed at its last step, and no time runs on", s["state"] == "failed" and s["failed"] == "" and s["steps"][-1]["state"] == "failed" and s["steps"][-1]["s"] == 0, s)
    write([(980, "begin", f"{me} start.sh"), (980, "model", ""), (980.4, "fail", "missing " + VAE)])
    s = e.state(kit, now)
    check("a start that says why it ends: its words", s["state"] == "failed" and s["failed"].endswith("YuE2-Vae-F32.gguf") and s["steps"][-1]["key"] == "model", s)
    write([(900, "begin", "1 start.sh"), (900, "environment", ""), (902, "device", ""), (905, "ready", PORT)], last=True)
    write([(980, "begin", f"{me} start.sh"), (980, "environment", ""), (983, "device", ""), (990, "ready", PORT), "x"][:4])
    f.write_text(f.read_text(encoding="utf-8") + "a line that is no line\n", encoding="utf-8")
    s = e.state(kit, now)
    check("up: how long it took, and how long the start before it did", s["state"] == "up" and s["took"] == 10 and s["usual"] == {"took": 5.0, "steps": {"environment": 2.0, "device": 3.0}}, s)
    write([(980, "begin", f"{gone.pid} start.sh"), (980, "device", ""), (990, "ready", PORT)])
    check("up once and gone since: stopped", e.state(kit, now)["state"] == "stopped")
    e._answers = real

    own = lambda c="GET", p="/engine/start", o="http://127.0.0.1:7777", h="127.0.0.1:41870": e.own_page(c, p, {"Origin": o, "Host": h})  # noqa: E731
    check("the lab's own port: the Studio's page on this computer is answered", own() == "http://127.0.0.1:7777" and own(o="http://localhost:7777", h="localhost:41870"))
    check("  nobody else, nothing else", not any((own("POST"), own(p="/settings"), own(o="https://evil.example"), own(o="http://evil.example"), own(o="http://127.0.0.1.evil.example"),
                                                       own(h="evil.example:41870"), own(o=""), own(o="http://10.0.0.5:7777"))))

    # ---- the starts themselves
    tree = base / "studio"
    shutil.copytree(HERE, tree / "lab", ignore=shutil.ignore_patterns("cache", "__pycache__", ".git", "sounds", "fonts", "test_*"))
    shutil.copytree(ROOT / "launcher", tree / "launcher")
    shutil.copy(ROOT / "start.sh", tree / "start.sh")
    for d in ("build/build", "build/tools/public", "build/tools/console", paths.ENGINE_YUE2, paths.ENGINE_VAE, "outputs", "tmp", "engine", "heresy/examples"):
        (tree / d).mkdir(parents=True)
    (tree / "build/tools/public/index.html").write_text("page")
    (tree / MODEL).write_bytes(b"x" * 5000)
    engine = '#!/bin/sh\nprintf "9999999999\\tdevice\\t\\n9999999999.5\\tready\\t%s\\n" "$YUE2CPP_PORT" >> "$RUACH_START_LOG"\nexec sleep 1\n'
    for p in ("build/build/yue-server", "engine/yue-server"):
        (tree / p).write_text(engine)
        (tree / p).chmod(0o755)
    env = {k: v for k, v in os.environ.items() if not k.startswith(("YUE2", "RUACH", "GGML", "LAB_"))}
    env.update(YUE2CPP_PORT=PORT, YUE2_ENGINE="cpu", CUDA_VISIBLE_DEVICES="", YUE2CPP_GPU="0", NO_COLOR="1")
    log = tree / "tmp" / f"engine-start-{PORT}.tsv"
    keys = lambda p: [ln.split("\t")[1] for ln in p.read_text(encoding="utf-8").splitlines()]  # noqa: E731
    want = ["begin", "environment", "files", "card", "on", "model", "engine", "device", "ready"]   # HERESY 3601: «on processor», for this start is the processor's
    for name, cmd in (("start.sh", ["bash", str(tree / "start.sh")]), ("launcher/start.py", [sys.executable, "-B", str(tree / "launcher" / "start.py")])):
        for x in tree.glob("tmp/engine-start*"):
            x.unlink()
        vae = tree / VAE
        vae.unlink(missing_ok=True)
        r = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=120)
        last = log.read_text(encoding="utf-8").splitlines()[-1].split("\t") if log.is_file() else []
        check(f"{name}: a file that is not here ends the start, named", r.returncode != 0 and last[1:] == ["fail", "missing " + VAE], (r.returncode, last, r.stderr[-300:]))
        vae.write_bytes(b"x")
        r = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=120)
        check(f"{name}: its steps in their order, the engine's own after them", r.returncode == 0 and keys(log) == want, (r.returncode, keys(log), r.stdout[-300:], r.stderr[-300:]))
        rows = log.read_text(encoding="utf-8").splitlines()
        check("  a start with no card says what it computes on, and that is no step (3601)", any(ln.split("\t")[1:] == ["on", "processor"] for ln in rows), rows)
        check("  the model that starts is named with its size", any(ln.split("\t")[1:] and ln.split("\t")[1] == "engine" and ln.split("\t")[2].startswith("Q5_K_M ") for ln in rows), rows)
        r = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=120)
        check("  the start before, which ended well, is kept beside", keys(Path(str(log) + ".last")) == want and keys(log) == want)
        before = log.read_bytes()
        subprocess.run(cmd, env=dict(env, YUE2CPP_DRY_RUN="1"), capture_output=True, text=True, timeout=120)
        check("  a dry run writes nothing", log.read_bytes() == before)
        shutil.rmtree(tree / "outputs")
        r = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=120)
        check("  no outputs/ folder: the start goes on to its end" + (", the folder made and said" if name == "start.sh" else ""), r.returncode == 0 and keys(log) == want and
              (name != "start.sh" or ((tree / "outputs").is_dir() and "outputs/ was not here" in r.stdout)), (r.returncode, keys(log), r.stdout[-300:], r.stderr[-300:]))
        (tree / "outputs").mkdir(exist_ok=True)
finally:
    shutil.rmtree(base, ignore_errors=True)
print("all good" if not bad else f"{len(bad)} failed")
sys.exit(1 if bad else 0)
