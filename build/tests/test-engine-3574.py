#!/usr/bin/env python3
"""HERESY 3574 (the audit of 28.12.2026): the engine keeps a second save made while a song renders (A-12), and computes on the processors it was given (A-135).
The first part needs a C++ compiler and Linux; the second a built engine and its weights: it starts one of its own on a free port, on the processor alone,
begins a song, saves twice behind it, stops the song. Never the Studio that runs.

Usage: ./test-engine-3574.py [YUE-SERVER [MODELS/ENGINE]]     (default: ../build/yue-server, ../../models/engine)
"""
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
BIN = Path(sys.argv[1] if len(sys.argv) > 1 else HERE / "../build/yue-server").resolve()
MODELS = Path(sys.argv[2] if len(sys.argv) > 2 else HERE / "../../models/engine").resolve()
bad = 0


def check(name, ok, got=""):
    global bad
    bad += not ok
    print(("  ok    " if ok else "  FAIL  ") + name + ("" if ok else f"  ({str(got)[:600]})"), flush=True)


tmp = Path(tempfile.mkdtemp(prefix="engine-3574-"))
proc = None
try:
    print("the processors given to it")
    if sys.platform.startswith("linux") and shutil.which("g++") and shutil.which("taskset"):
        (tmp / "c.cpp").write_text('#include "cpu-count.h"\nint main() { int c = 0, g = cpus_given(&c); printf("%d %d\\n", g, c); }\n')
        subprocess.run(["g++", "-std=c++17", "-Wall", "-Wextra", "-Werror", "-I", str(HERE / "../src"), "-o", str(tmp / "c"), str(tmp / "c.cpp")], check=True)
        mine = sorted(os.sched_getaffinity(0))
        ask = lambda cpus: tuple(int(x) for x in subprocess.run(["taskset", "-c", ",".join(map(str, cpus)), str(tmp / "c")], capture_output=True, text=True, check=True).stdout.split())  # noqa: E731
        whole = ask(mine)
        check("all of them: as before, half of the logical ones", len(mine) < os.cpu_count() or whole == (len(mine), max(1, len(mine) // 2)), whole)
        if len(mine) > 1:
            one = ask(mine[:1])
            check("one: one", one == (1, 1), one)
            some = ask(mine[: max(1, len(mine) // 4)])
            check("a quarter of them: no more threads than were given", some[0] == max(1, len(mine) // 4) and 1 <= some[1] <= some[0], some)
        src = "".join(p.read_text(encoding="utf-8", errors="replace") for p in (HERE / "../src").glob("*.h") if p.name != "cpu-count.h")
        check("nothing else in the engine counts the machine's", "hardware_concurrency" not in src)
    else:
        print("  -     needs Linux, g++ and taskset")

    print("two saves behind a song")
    q8, q6 = MODELS / "yue2/YuE2-3B-Q8_0.gguf", MODELS / "yue2/YuE2-3B-Q5_K_M.gguf"
    vae = next(iter(sorted((MODELS / "vae").glob("*x3_v2-F32.gguf")) + sorted((MODELS / "vae").glob("*.gguf"))), None) if (MODELS / "vae").is_dir() else None
    tok = next(iter(sorted(MODELS.glob("tokenizers/*.gguf"))), None)
    if not (BIN.is_file() and q8.is_file() and q6.is_file() and vae):
        print(f"  -     needs {BIN}, two backbones and a decoder under {MODELS}")
    else:
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        kept = tmp / "settings.json"
        env = dict(os.environ, CUDA_VISIBLE_DEVICES="", GGML_BACKEND="CPU")
        log = open(tmp / "log", "w", encoding="utf-8")
        proc = subprocess.Popen(["nice", "-n", "15", str(BIN), "--model", f"A={q8}", "--model", f"B={q6}", "--vae", f"v={vae}", "--settings", str(kept), "--outputs", str(tmp / "out"),
                                 "--host", "127.0.0.1", "--port", str(port)] + (["--tokenizer", str(tok)] if tok else []), stdout=log, stderr=log, env=env)

        def call(path, body=None, method=None):
            r = urllib.request.Request(f"http://127.0.0.1:{port}{path}", data=None if body is None else json.dumps(body).encode(), headers={"Content-Type": "application/json"}, method=method)
            with urllib.request.urlopen(r, timeout=60) as a:
                return json.loads(a.read() or b"{}")

        for _ in range(240):
            try:
                call("/health")
                break
            except (OSError, urllib.error.URLError):
                if proc.poll() is not None:
                    break
                time.sleep(0.5)
        said = (tmp / "log").read_text(encoding="utf-8", errors="replace")
        n = re.search(r"CPU threads: (\d+)", said)
        if n and hasattr(os, "sched_getaffinity"):
            check("the engine's own threads are within what it was given", int(n.group(1)) <= len(os.sched_getaffinity(0)), n.group(0))
        s0 = call("/settings")
        check("at rest what is read is what runs", s0["model"] == "A" and s0["applied"] is True, s0)
        job = call("/synth", {"style": "folk", "lyrics": "[Verse]\nOne line of a song\n", "cot": "off", "seconds": 10, "solver_steps": 4})
        for _ in range(240):
            if call("/hardware")["busy"]:
                break
            time.sleep(0.25)
        a = call("/settings", {"model": "B"})
        b = call("/settings", {"queue_max": 11})
        now = call("/settings")
        check("a save behind a song says it waits", a["applied"] is False and b["applied"] is False, (a, b))
        check("the second is laid over the first, and both are read back at once", (b["model"], b["queue_max"]) == ("B", 11) and (now["model"], now["queue_max"], now["applied"]) == ("B", 11, False), now)
        refused = ""
        try:
            call("/settings", {"queue_max": 99})
        except urllib.error.HTTPError as e:
            refused = e.read().decode()
        check("a refused one changes nothing that waits", "1 to 20" in refused and call("/settings")["queue_max"] == 11, refused)
        jid = job.get("id") or (job.get("jobs") or [{}])[0].get("id")
        call(f"/job?id={jid}&cancel=1", {})
        for _ in range(1200):
            now = call("/settings")
            if now["applied"]:
                break
            time.sleep(0.5)
        check("after the song both hold", (now["model"], now["queue_max"], now["applied"]) == ("B", 11, True), now)
        disk = json.loads(kept.read_text(encoding="utf-8"))
        check("and in the file", (disk["model"], disk["queue_max"]) == ("B", 11) and "applied" not in disk, disk)
finally:
    if proc:
        proc.terminate()
        try:
            proc.wait(20)
        except subprocess.TimeoutExpired:
            proc.kill()
    if bad and (tmp / "log").is_file():
        print((tmp / "log").read_text(encoding="utf-8", errors="replace")[-2500:])
    shutil.rmtree(tmp, ignore_errors=True)
print(f"test-engine-3574: {'FAILED ' + str(bad) if bad else 'all passed'}")
sys.exit(1 if bad else 0)
