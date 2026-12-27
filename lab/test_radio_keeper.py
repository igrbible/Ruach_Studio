"""HERESY 3519 · the Radio's keeper, the third system service (radio/DESIGN.md §2): what dies or hangs is begun anew, the others not touched; a keeper that was
killed leaves the air on, and the next goes on with it; off without a lab; a machine started anew; one keeper a station; and the unit's file.
    .venv/bin/python lab/test_radio_keeper.py"""
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import types
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import radio_keeper as rk
from test_radio_kit import FAILED, ask, check

T = Path(tempfile.mkdtemp(prefix="radio-keeper-"))
R = T / "user" / "radio"
RUN = R / "run"
PORT = 18300 + os.getpid() % 500
(T / "outputs").mkdir()
for c in ("a", "b"):
    rk.put(R / "channels" / c / "channel.json", {"id": c, "name": c.upper(), "colour": "gold"})
rk.put(R / "station.json", {"name": "K", "stream": {"port": PORT}})


FULL = Path("/dev/full")
if FULL.exists():                                                         # the logs of the air and of the tower lie on a disk that takes not a letter: a line said there raises
    (RUN / "log").mkdir(parents=True)
    for n in ("air-a.log", "tower.log"):
        (RUN / "log" / n).symlink_to(FULL)


def keeper():
    return subprocess.Popen([sys.executable, str(HERE / "radio_keeper.py"), "--kit", str(T), "--dir", str(R)], stderr=open(T / "keeper.log", "ab"), start_new_session=True)


def on(**k):
    rk.put(RUN / "orders.json", {"on": k, "how": "now", "boot": rk.boot_id()})


def j(n):
    return rk.get(RUN / f"{n}.json")


def until(f, sec=20):
    t = time.monotonic()
    while time.monotonic() - t < sec:
        if f():
            return round(time.monotonic() - t, 1)
        time.sleep(0.1)
    return None


k = keeper()
check(until(lambda: j("keeper").get("pid") == k.pid) is not None and not j("keeper")["kids"], "a keeper with nothing to keep is quiet: no air, no tower")
seen, t = set(), time.monotonic()
while time.monotonic() - t < 7:
    seen.add((RUN / "keeper.json").stat().st_mtime_ns)
    time.sleep(0.1)
check(len(seen) in (2, 3), f"and lets the disk rest: its file written {len(seen)} times in seven seconds, enough for those who ask whether it is there")   # HERESY 3547: it was fifteen
two = keeper()
check(two.wait(10) == 3 and k.poll() is None, "one keeper a station: a second goes away")
on(a=True, b=True)
t = until(lambda: j("a").get("beat", 0) > 50 and j("b").get("beat", 0) > 50 and b'"b"' in ask(PORT, "/channels.json", timeout=1)[2] if j("tower").get("port") else False, 40)
check(t is not None, f"two channels ordered by a file: on the air in {t} s")
pa, pb, pt = j("a")["pid"], j("b")["pid"], j("tower")["pid"]
check((RUN / "token").stat().st_mode & 0o77 == 0 and RUN.stat().st_mode & 0o77 == 0, "the token is the owner's alone")
env = Path(f"/proc/{pt}/environ").read_bytes() if Path("/proc").is_dir() else b""
check(b"HOME" not in env and b"PATH" not in env, "the tower begins with an empty environment")

os.kill(pa, signal.SIGKILL)
t = until(lambda: j("a").get("pid") not in (pa, None) and j("a")["beat"] > 50)
check(t is not None and t < 9, f"an air killed: on again in {t} s")
check(j("b")["pid"] == pb and j("tower")["pid"] == pt and j("b")["under"] == 0, "the other channel and the tower not touched")
pa = j("a")["pid"]
time.sleep(20)                                                        # past the grace of its start
os.kill(pa, signal.SIGSTOP)
t = until(lambda: j("a").get("pid") not in (pa, None) and j("a")["beat"] > 50, 30)
check(t is not None and t < 16, f"an air that hangs, alive and dumb: ended and on again in {t} s")
b0, t0 = j("b"), time.monotonic()
time.sleep(5)
b1 = j("b")
rate = (b1["beat"] - b0["beat"]) / (time.monotonic() - t0) * 0.024
check(b1["pid"] == pb and b1["under"] == 0 and 0.8 < rate < 1.2, f"the other keeps its time (×{rate:.2f})")

pa = j("a")["pid"]
time.sleep(max(0, rk.GRACE_S - j("keeper")["kids"]["air:a"]["up_s"] + 1))
(R / "channels" / "a" / "air").mkdir(exist_ok=True)
for d in (RUN, R / "channels" / "a", R / "channels" / "a" / "air"):    # as a full disk does: no file can be made any more
    os.chmod(d, 0o500)
time.sleep(rk.HUNG_S * 2 + 3)
check(os.geteuid() == 0 or (rk.alive(pa) and rk.alive(j("tower")["pid"]) and k.poll() is None), "a full disk: the beats stand still, and nothing that plays is ended for it")
import radio                                                            # and the room: neither «the service does not run» nor a song of ten minutes ago
os.environ["RUACH_RADIO_DIR"] = str(R)
S = radio.Station(T, T / "outputs", lambda: T / "user")
x = S.now_of("a")
check(os.geteuid() == 0 or (S.keeper()["up"] and S.old("a") and x.get("beat", 0) > j("a")["beat"] + 200), f"the room asks the air itself, its file being old (frame {x.get('beat')} against {j('a')['beat']})")
radio.FULL_BYTES, was = 1 << 62, radio.FULL_BYTES
check(S.full() and S.state()["full"] is True, "and says that the disk is full")
radio.FULL_BYTES = was
def nothing_fits(*a, **k):
    raise OSError(28, "No space left on device")
S.post_station, radio.STATIONS[""] = nothing_fits, S
code, b, _, _ = radio.answer("POST", "station", {}, b"{}", {}, "127.0.0.1")
check(code == 500 and json.loads(b)["error"] == "The Studio's disk is full: this was not saved", "what could not be saved is said in the room's words")
for d in (RUN, R / "channels" / "a", R / "channels" / "a" / "air"):
    os.chmod(d, 0o700)
t, b0 = time.monotonic(), j("a")["beat"]
check(until(lambda: j("a")["beat"] > b0, 6) is not None and j("a")["pid"] == pa, "room again on the disk: the same air writes on, though its own log had raised at every word")
rk.put(R / "station.json", {"name": "K", "stream": {"port": PORT, "origins": 5}})
time.sleep(2)
check(rk.alive(pa) and k.poll() is None and any("do not read" in x["say"] for x in j("keeper")["said"]), "settings broken by a hand: said, and what is on goes on")
rk.put(R / "station.json", {"name": "K", "stream": {"port": PORT}})
os.kill(k.pid, signal.SIGKILL)
k.wait()
time.sleep(3)
b2 = j("b")["beat"]
time.sleep(1.5)
check(j("b")["beat"] > b2 and ask(PORT, "/healthz")[0] == 200, "the keeper killed: the air goes on without it")
k = keeper()
until(lambda: j("keeper").get("pid") == k.pid and len(j("keeper").get("kids", {})) == 3)
time.sleep(4)
check(j("a")["pid"] == pa and j("b")["pid"] == pb and j("tower")["pid"] == pt, "the next keeper takes them up as they are")
os.kill(pt, signal.SIGKILL)
t = until(lambda: j("tower").get("pid") not in (pt, None) and ask(PORT, "/a/now.json", timeout=1)[0] == 200)
check(t is not None and t < 6, f"and keeps them: a tower killed answers again in {t} s")

on(a=True)
t = until(lambda: not rk.alive(pb))
check(t is not None and b'"b"' not in ask(PORT, "/channels.json")[2] and rk.alive(pa), f"one channel off at once ({t} s), its place on the page gone, the other plays")
subprocess.run([sys.executable, str(HERE / "radio_keeper.py"), "--kit", str(T), "--dir", str(R), "--stop", "--now"], check=True, capture_output=True)
t = until(lambda: not rk.alive(pa) and not rk.alive(j("tower").get("pid") or 0), 25)
check(t is not None and k.poll() is None, f"--stop --now: all off with no lab at all, the keeper waits ({t} s)")

rk.put(RUN / "orders.json", {"on": {"a": True}, "boot": "another-boot"})
time.sleep(2.5)
check("air:a" not in j("keeper")["kids"] and any("started anew" in x["say"] for x in j("keeper")["said"]), "after a restart of the machine: silent, when «start with the Studio» is off")
rk.put(R / "station.json", {"name": "K", "stream": {"port": PORT}, "autostart": True})
rk.put(RUN / "orders.json", {"on": {"a": True}, "boot": "another-boot"})
t = until(lambda: j("a").get("beat", 0) > 50 and rk.alive(j("a").get("pid", 0)), 30)
check(t is not None, f"and back by itself when it is on ({t} s)")
pa, pt = j("a")["pid"], j("tower")["pid"]
k.send_signal(signal.SIGTERM)
check(k.wait(10) == 0 and not rk.alive(pa) and not rk.alive(pt), "asked to end (systemd's stop): everything of it ends")
# ---- a Mac that slept is no Mac that was started anew
def none(*a, **k):
    raise OSError


asked = types.SimpleNamespace(stdout="{ sec = 1798300000, usec = 5 } Sat Dec 26 10:26:40 2026\n")
with mock.patch.object(Path, "read_text", none), mock.patch.object(sys, "platform", "darwin"), mock.patch.object(rk.winx.subprocess, "run", lambda *a, **k: asked):
    one = rk.boot_id([])
    with mock.patch.object(time, "monotonic", lambda: 1.0):
        check(rk.same_boot(one, rk.boot_id([])), "a night's sleep of a Mac is not taken for a new start: the station stays on")

log = (T / "keeper.log").read_text()
check((RUN / "token").read_text() not in log, "no token in the log")
shutil.rmtree(T, ignore_errors=True)
print("radio_keeper:", "FAILED" if FAILED else "all good")
sys.exit(1 if FAILED else 0)
