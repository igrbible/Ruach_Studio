"""HERESY 3518: the lab's own doors to the analog gateway, over HTTP, on the loop in numbers: the gateway kept with its kind and sockets, the loop
found, the quick tests refused while somebody prints, a take's step run through plugin_async, and Stop ending a pass that plays.
    cd lab && python3 test_analog_routes.py"""
import json
import os
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

TMP = tempfile.TemporaryDirectory(prefix="analog-routes-")
T = Path(TMP.name)
os.environ.update(RUACH_LAMP_DIR=TMP.name, RUACH_ANALOG_SIM=json.dumps({"gain_db": [-1, -1]}), LAB_PLUGINS=str(T / "plugins"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import soundfile as sf  # noqa: E402

import lab  # noqa: E402
import lamp  # noqa: E402

lab.USER_DIR, lab.OUTPUTS, lab.LAB_PY = T / "user", T / "outputs", Path(sys.executable)
lab.USER_DIR.mkdir()
(lab.USER_DIR / "settings.json").write_text("{}")
(T / "plugins").mkdir()
bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:500] + ")"))
    if not ok:
        bad.append(what)


srv = lab.ThreadingHTTPServer(("127.0.0.1", 0), lab.Handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = f"http://127.0.0.1:{srv.server_address[1]}"


def ask(path, body=None):
    r = urllib.request.Request(BASE + path, data=None if body is None else json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(r, timeout=30) as a:
            return a.status, json.loads(a.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


c, d = ask("/audio/find", {})
check("no gateway kept: find says so", c == 400 and "keep the gateway" in d["error"], (c, d))
c, d = ask("/audio/gateway", {"out": "sim:gear", "in": "sim:gear", "rate": 48000, "kind": "mono", "out_ch": [2], "in_ch": [2]})
check("the gateway kept with its kind and sockets", c == 200 and d["gateway"] == {"out": "sim:gear", "in": "sim:gear", "rate": 48000, "kind": "mono", "out_ch": [2], "in_ch": [2]}, d)
c, d = ask("/audio/gateway", {"out": "sim:gear", "in": "sim:gear", "rate": 48000})
check("  and the usual one without them", c == 200 and "kind" not in d["gateway"], d)
c, d = ask("/audio/find", {"top": 0})
t0 = time.time()
while time.time() - t0 < 60 and ask("/audio/gateway")[1]["job"]["status"] in ("queued", "running"):
    time.sleep(0.2)
_c, d = ask("/audio/gateway")
check("find the loop: found, never over −12 dBFS whatever is asked", d["job"]["status"] == "done" and d["found"]["ok"] and d["found"]["top_db"] <= -12, d)
check("no passport by a made-up name", ask("/audio/passport?id=../../settings")[0] == 404)
with lamp.turn({}, eta=90, label="Analog Gateway"):
    for path, body in (("/audio/loop", {"out": "hw:9,0", "in": "hw:9,0"}), ("/audio/probe", {"device": "hw:9,0"})):
        c, d = ask(path, body)
        check(f"{path} while somebody prints: refused, nothing opened", c == 400 and "the gear is busy: Analog Gateway" in d["error"], (c, d))
fd = lamp._open(lamp.where() / "ruach-lamp.lock")
lamp.fcntl.flock(fd, lamp.fcntl.LOCK_EX)                  # held by one who stands in no line
t0 = time.time()
c, d = ask("/audio/probe", {"device": "hw:9,0"})
os.close(fd)
check("a quick test does not wait for ever behind a lock nobody stands for", c == 400 and "busy" in d["error"] and time.time() - t0 < 15 and lamp.snapshot() == [], (c, d))

take = lab.OUTPUTS / "a-take"
take.mkdir(parents=True)
rng = np.random.default_rng(1)
sf.write(str(take / "audio.wav"), rng.standard_normal((48000 * 6, 2)) * 0.05, 48000)
(take / "request.json").write_text(json.dumps({"title": "A take"}))


def job():
    return next((j for k, j in list(lab.jobs.items()) if k.startswith("plugin:a-take")), None)


def wait(seconds=90):
    t0 = time.time()
    while time.time() - t0 < seconds and job() and job()["status"] != "failed":
        time.sleep(0.1)


c, d = ask("/plugin/run", {"name": "a-take", "source": "", "plugin": "ruach", "step": "analog", "params": {}})
wait()
made = [json.loads(p.read_text()) for p in take.glob("derived/*/manifest.json")]
check("a take through the gear: a branch of its tree with its measure", c == 202 and len(made) == 1 and made[0]["measure"]["likeness"] > 0.99 and made[0]["label"] == "Analog Gateway", (c, d, job()))
os.environ["RUACH_ANALOG_SIM"] = json.dumps({"dead": [2]})
ask("/plugin/run", {"name": "a-take", "source": "", "plugin": "ruach", "step": "analog", "params": {}})
wait()
check("a lost channel: said, no branch", job() and "channel 2 did not come back" in job()["error"] and len(list(take.glob("derived/*/manifest.json"))) == 1, job())
lab.jobs.clear()
real = lab.plugin_kit.command
lab.plugin_kit.command = lambda *a, **k: [sys.executable, "-c", "import time; time.sleep(60)"]   # a pass that plays
ask("/plugin/run", {"name": "a-take", "source": "", "plugin": "ruach", "step": "analog", "params": {}})
t0 = time.time()
while time.time() - t0 < 10 and not lab.HARDWARE:
    time.sleep(0.05)
c, d = ask("/audio/stop", {})
t0 = time.time()
wait(10)
lab.plugin_kit.command = real
check("Stop ends a pass that plays, and the take's job says so", d.get("stopped") is True and time.time() - t0 < 5 and job() and "stopped by hand" in job()["error"], (d, job()))
check("  nothing left in the gear's line", lamp.snapshot() == [] and not lab.HARDWARE, lamp.snapshot())
check("Stop with nothing on is no error", ask("/audio/stop", {}) == (200, {"stopped": False}))
srv.shutdown()
print(f"\ntest_analog_routes: {'FAILED ' + ', '.join(bad) if bad else 'all passed'}")
sys.stdout.flush()
os._exit(1 if bad else 0)
