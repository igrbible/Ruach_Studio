"""HERESY 3574 (the audit of 28.12.2026, A-52): a driver of NVIDIA's that does not answer is said in its own words wherever the lab asks it, never «not
enough values to unpack», never a biggest card of 0 MB kept for good. No card is touched: nvidia-smi is a stand-in.
    .venv/bin/python lab/test_smi_words_3574.py"""
import ast
import re
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gpu_guard  # noqa: E402
import gpu_live  # noqa: E402
import machine  # noqa: E402
import perf  # noqa: E402
import training  # noqa: E402
import weights  # noqa: E402
import winx  # noqa: E402

OK = [0, 0]


def check(name, ok, got=""):
    OK[0 if ok else 1] += 1
    print(("  ok    " if ok else "  FAIL  ") + name + ("" if ok else "  (" + str(got)[:500] + ")"))


def words(fn):
    try:
        fn()
    except RuntimeError as e:
        return str(e)
    return ""


NVML = "Failed to initialize NVML: Insufficient Permissions"
CARDS = {"index": ["0", "1"], "name": ["NVIDIA GeForce RTX 3090", "NVIDIA GeForce RTX 3060"], "uuid": ["GPU-a", "GPU-b"], "memory.total": ["24576", "12288"], "memory.free": ["24000", "12000"],
         "memory.used": ["576", "288"], "utilization.gpu": ["3", "4"], "compute_cap": ["8.6", "8.6"]}
MODE = {"m": "ok"}


def smi(cmd, **k):
    if cmd[0] != "nvidia-smi":
        return REAL(cmd, **k)
    m = MODE["m"]
    if m == "gone":
        raise FileNotFoundError(2, "No such file or directory", "nvidia-smi")
    if m == "slow":
        raise subprocess.TimeoutExpired(cmd, 20)
    if m != "ok" and m != "one lost":
        return subprocess.CompletedProcess(cmd, *{"nvml": (4, NVML + "\n", ""), "mismatch": (18, "", "Failed to initialize NVML: Driver/library version mismatch\n"), "none": (6, "No devices were found\n", ""),
                                                  "nvml, no code": (0, NVML + "\n", ""), "empty": (0, "", "")}[m])
    q = next((x for x in cmd if x.startswith("--query-gpu=")), "")
    if not q:
        return subprocess.CompletedProcess(cmd, 0, "", "")
    f = q.split("=", 1)[1].split(",")
    rows = [", ".join(CARDS[x][i] for x in f) for i in range(2)]
    if m == "one lost":
        return subprocess.CompletedProcess(cmd, 15, rows[0] + "\nUnable to determine the device handle for GPU1: 0000:05:00.0: GPU is lost. Reboot the system to recover this GPU\n", "")
    return subprocess.CompletedProcess(cmd, 0, "\n".join(rows) + "\n", "")


REAL, subprocess.run = subprocess.run, smi
try:
    print("the cards read")
    check("as before when it answers", [c["total_mb"] for c in training.gpus()] == [24576, 12288] and [c["name"] for c in machine.cards()][0].endswith("3090") and machine.cards()[1]["compute"] == "8.6" and
          len(gpu_guard.snapshot()) == 2 and perf._gpus() == [(3.0, 100 * 576 / 24576), (4.0, 100 * 288 / 12288)])
    MODE["m"] = "one lost"
    check("one card off the bus: the other is still read", len(training.gpus()) == 1 and len(gpu_guard.snapshot()) == 1, training.gpus())
    print("it does not answer")
    for m, want in (("nvml", NVML), ("nvml, no code", NVML), ("mismatch", "version mismatch"), ("slow", "timed out"), ("empty", "no cards listed"), ("none", winx.NO_CARDS), ("gone", winx.NO_NVSMI)):
        MODE["m"] = m
        said = [training.gpus().get("error", ""), words(gpu_guard.snapshot), words(machine.cards)]
        check(f"{m}: its words in the Trainer and GPU table, the guard and the machine's scan", all(want in s for s in said) and not any("unpack" in s or "literal" in s for s in said), said)
        check("  and no load written down of it", perf._gpus() is None)
    print("the biggest card")
    weights._BIG.clear()
    MODE["m"] = "nvml"
    a = weights._biggest_card_mb()
    MODE["m"] = "ok"
    check("a driver that was silent once is asked again: 0 MB is not kept", (a, weights._biggest_card_mb()) == (0, 24576))
    weights._BIG.clear()
    MODE["m"] = "none"
    weights._biggest_card_mb()
    check("a computer without a card is asked once, as before", weights._BIG == [0])
finally:
    subprocess.run = REAL

print("the graphs")


class Pop:
    def __init__(self, cmd, **k):
        self.stdout = iter([NVML + "\n"])

    def terminate(self):
        pass

    def wait(self, timeout=None):
        return 4


real, end = gpu_live.subprocess.Popen, winx.end_proc
gpu_live.subprocess.Popen, winx.end_proc = Pop, lambda p: None
try:
    gpu_live.STATE.update(asked=time.time(), error="", running=True)
    gpu_live._run()
    check("no graph, and why", NVML in gpu_live.STATE["error"] and not gpu_live.STATE["running"], gpu_live.STATE)
finally:
    gpu_live.subprocess.Popen, winx.end_proc = real, end

print("every place")
asks = []
for f in sorted(HERE.glob("*.py")):
    if f.name.startswith("test_") or f.name == "winx.py":
        continue
    for n in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
        if isinstance(n, ast.Call) and getattr(n.func, "attr", "") == "run" and "'nvidia-smi'" in ast.dump(n) and re.search(r"--query-gpu=(?!index,uuid')", ast.dump(n)):
            asks.append(f"{f.name}:{n.lineno}")
check("nobody reads the cards past winx.smi_rows (cards_busy only names them for a pid's sake)", not asks, asks)

print(f"\ntest_smi_words_3574  {OK[0]} ok, {OK[1]} failed")
sys.exit(1 if OK[1] else 0)
