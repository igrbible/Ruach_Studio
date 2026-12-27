"""HERESY 3519 · eight channels at once (Viktor 26.12.2026: «not three as a limit; up to eight»): eight airs, a tower and a keeper on their own, a listener on each channel,
for ten minutes; what they take of the memory and the processor, and that not one of them misses a frame. Half of the time clean, half with the Digital Gateway
and the second stream on all eight, the most a station can ask.
    .venv/bin/python lab/test_radio_eight.py [--minutes 10] [--channels 8]
No card, no sound card, 127.0.0.1 alone."""
import argparse
import json
import math
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

for k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(k, "2")
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np
import soundfile as sf
import radio_keeper as rk
import radio_prep as rp
import radio_tower as tw
from test_radio_kit import FAILED, check, tune

p = argparse.ArgumentParser()
p.add_argument("--minutes", type=float, default=10)
p.add_argument("--channels", type=int, default=8)
A = p.parse_args()
T = Path(tempfile.mkdtemp(prefix="radio-eight-", dir=os.environ.get("RADIO_SOAK_DIR") or None))
R, OUT, SR = T / "user" / "radio", T / "outputs", 48000
RUN, PORT = R / "run", 19400 + os.getpid() % 300
CH = [f"c{i + 1}" for i in range(A.channels)]
rng = np.random.default_rng(1)
for i in range(12):
    sec = int(rng.integers(80, 160))
    t = np.arange(sec * SR) / SR
    x = sum(np.sin(2 * math.pi * f * (1 + i / 30) * t + f) / k for k, f in enumerate((110, 165, 220, 440, 880), 1)) * 0.12 * (0.7 + 0.3 * np.sin(2 * math.pi * 0.4 * t)) + rng.standard_normal(len(t)) * 0.004
    d = OUT / f"s{i:02}"
    d.mkdir(parents=True)
    sf.write(d / "audio.flac", np.stack([x, x * 0.93], 1), SR, subtype="PCM_24")
    (d / "request.json").write_text(json.dumps({"style": "pop, female vocal", "lyrics": f"[verse]\nthe words of the song number {i} of these"}))
    (d / "meta.json").write_text(json.dumps({"title": f"Song {i}", "model": "RS-FTW-4.6B-Q8_0", "created": 1790000000}))
    rp.prep(d)
HALF = False


def settings(heavy):
    for n, c in enumerate(CH):
        rk.put(R / "channels" / c / "channel.json", {"id": c, "name": c.upper(), "colour": "gold", "sound": {"chain": "gateway" if heavy else "off", "gateway": {"character": ("tape", "tube", "vinyl", "console", "transformer")[n % 5], "match_db": -1.0}}})
    rk.put(R / "station.json", {"name": "Eight", "stream": {"port": PORT, "mp3_192": heavy, "seats": 200}})


for n, c in enumerate(CH):
    rk.put(R / "channels" / c / "plan.json", {"items": [{"id": f"{c}-{k}", "kind": "song", "class": "hit", "take": f"s{(k * 5 + n) % 12:02}", "title": f"Song {(k * 5 + n) % 12}", "seconds": 120} for k in range(int(A.minutes) + 6)]})
settings(False)
rk.put(RUN / "orders.json", {"on": {c: True for c in CH}, "how": "now", "boot": rk.boot_id()})


def nicer():
    os.nice(12)


k = subprocess.Popen([sys.executable, str(HERE / "radio_keeper.py"), "--kit", str(T), "--dir", str(R), "--outputs", str(OUT)], stderr=open(T / "keeper.log", "ab"), start_new_session=True, preexec_fn=nicer if os.name != "nt" else None)
STOP, HEARD = threading.Event(), {c: [0, 0.0, 0] for c in CH}


def j(n):
    return rk.get(RUN / f"{n}.json")


def listener(c):
    r, last = HEARD[c], None
    while not STOP.is_set():
        try:
            s, h, b = tune(PORT, c)
            if " 200 " not in h.split("\r\n")[0]:
                raise OSError
            last = time.monotonic()
            r[0] += len(b)
            while not STOP.is_set():
                d = s.recv(65536)
                if not d:
                    raise OSError
                r[1], last = max(r[1], time.monotonic() - last), time.monotonic()
                r[0] += len(d)
        except OSError:
            r[2] += last is not None
            time.sleep(0.5)


def tree():
    """{pid: name} of the keeper and all it started, the encoders among them"""
    kids, names = {}, {}
    for d in Path("/proc").iterdir():
        if d.name.isdigit():
            try:
                a = (d / "stat").read_text()
                kids.setdefault(int(a.rpartition(")")[2].split()[1]), []).append(int(d.name))
                names[int(d.name)] = (d / "cmdline").read_bytes().replace(b"\0", b" ").decode("utf-8", "replace")
            except OSError:
                pass
    out, todo = {}, [k.pid]
    while todo:
        x = todo.pop()
        w = names.get(x, "")
        out[x] = "ffmpeg" if "ffmpeg" in w[:40] else next((n for n in ("onair", "tower", "keeper") if n in w), "?")
        todo += kids.get(x, [])
    return out


def usage(t):
    """(processor seconds by kind, memory by kind in MB: what each adds, shared pages divided)"""
    cpu, mem = {}, {}
    for x, n in t.items():
        try:
            f = Path(f"/proc/{x}/stat").read_text().rpartition(")")[2].split()
            cpu[n] = cpu.get(n, 0) + (int(f[11]) + int(f[12])) / os.sysconf("SC_CLK_TCK")
            pss = next(int(ln.split()[1]) for ln in Path(f"/proc/{x}/smaps_rollup").read_text().splitlines() if ln.startswith("Pss:"))
            mem[n] = mem.get(n, 0) + pss / 1024
        except (OSError, StopIteration):
            pass
    return cpu, mem


t = time.time()
while time.time() - t < 60 and not all(j(c).get("beat", 0) > 200 for c in CH):
    time.sleep(0.3)
check(all(j(c).get("beat", 0) > 200 for c in CH), f"{len(CH)} airs up in {time.time() - t:.0f} s")
pids = {c: j(c)["pid"] for c in CH}
for c in CH:
    threading.Thread(target=listener, args=(c,), daemon=True).start()
time.sleep(12)
linux = Path("/proc/self/smaps_rollup").exists()
for heavy in (False, True):
    if heavy:
        settings(True)
        time.sleep(15)
    a, t0, b0 = usage(tree())[0] if linux else {}, time.monotonic(), {c: j(c)["beat"] for c in CH}
    n0 = {c: HEARD[c][0] for c in CH}
    time.sleep(max(10, A.minutes * 30 - 15))
    dt = time.monotonic() - t0
    if linux:
        b, mem = usage(tree())
        cpu = {n: 100 * (b[n] - a.get(n, 0)) / dt for n in b}
        print(f"       {'gateway and 192 on all' if heavy else 'clean'}: processor " + ", ".join(f"{n} {v:.0f} %" for n, v in sorted(cpu.items())) + f" → {sum(cpu.values()):.0f} % of one core; memory " +
              ", ".join(f"{n} {v:.0f} MB" for n, v in sorted(mem.items())) + f" → {sum(mem.values()):.0f} MB", flush=True)
        check(sum(cpu.values()) < (450 if heavy else 150) and sum(mem.values()) < 4000, f"{'the most they can ask' if heavy else 'as shipped'}: {sum(cpu.values()) / 100:.1f} cores and {sum(mem.values()) / 1024:.1f} GB for {len(CH)} channels")
    rates = [(j(c)["beat"] - b0[c]) * 0.024 / dt for c in CH]
    check(all(abs(r - 1) * dt < 2.5 for r in rates), f"each keeps time (×{min(rates):.3f} to ×{max(rates):.3f})")
    got = [(HEARD[c][0] - n0[c]) / 16000 / dt for c in CH]
    check(all(0.95 < g < 1.05 for g in got), f"and each listener gets a second a second (×{min(got):.3f} to ×{max(got):.3f})")
    if heavy:
        check(all((j(c).get("chain") or {}).get("in") for c in CH), "all eight through the gateway " + str({c: j(c)["chain"].get("why") for c in CH if not j(c)["chain"].get("in")} or ""))
check(all(j(c)["pid"] == pids[c] for c in CH), "the same eight airs from the first minute to the last")
check(all(j(c)["under"] == 0 for c in CH) and all(set(j(c)["encoder"].values()) == {0} for c in CH), f"not a frame missing, no encoder begun anew ({[f['what'] for c in CH for f in j(c)['faults']]})")
check(all(h[2] == 0 for h in HEARD.values()), f"no listener's line broken; the longest wait for sound {max(h[1] for h in HEARD.values()):.1f} s")
STOP.set()
k.send_signal(signal.SIGTERM)
k.wait(15)
shutil.rmtree(T, ignore_errors=True)
print("radio_eight:", "FAILED" if FAILED else "all good", flush=True)
os._exit(1 if FAILED else 0)
