"""HERESY 3550 · the Broadcaster on Windows: the python.exe of an environment there is a small program that runs the real Python as its child, so the keeper's
Popen gives one number and the beat another. Found in the Windows 11 machine on 28.12.2026: every air and tower ended and begun anew after 26 seconds, the
listeners thrown out each time. Here the same is made with a shell between the two.
    .venv/bin/python lab/test_radio_stub_3550.py"""
import os
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
if os.name == "nt":
    print("SKIP: Windows has the thing itself")
    sys.exit(0)
import radio_keeper as rk
from test_radio_kit import FAILED, ask, check

T = Path(tempfile.mkdtemp(prefix="radio-stub-"))
R, PORT = T / "user" / "radio", 18900 + os.getpid() % 500
RUN = R / "run"
(T / "outputs").mkdir()
rk.put(R / "channels" / "a" / "channel.json", {"id": "a", "name": "A", "colour": "gold"})
rk.put(R / "station.json", {"name": "K", "stream": {"port": PORT}})
stub = T / "python"
stub.write_text(f"#!/bin/sh\n'{sys.executable}' \"$@\" &\nc=$!\ntrap 'kill -9 $c' TERM\nwait $c\n")
stub.chmod(0o755)


def keeper():
    return subprocess.Popen([sys.executable, "-c", f"import sys; sys.path.insert(0, {str(HERE)!r}); import radio_keeper as rk; sys.executable = {str(stub)!r}; sys.exit(rk.main(['--kit', {str(T)!r}, '--dir', {str(R)!r}]))"],
                            stderr=open(T / "keeper.log", "ab"), start_new_session=True)


k = keeper()


def j(n):
    return rk.get(RUN / f"{n}.json")


def until(f, sec=30):
    t = time.monotonic()
    while time.monotonic() - t < sec:
        if f():
            return round(time.monotonic() - t, 1)
        time.sleep(0.1)
    return None


real = set()
try:
    rk.put(RUN / "orders.json", {"on": {"a": True}, "how": "now", "boot": rk.boot_id()})
    t = until(lambda: j("a").get("beat", 0) > 50 and j("tower").get("port") and ask(PORT, "/a/now.json", timeout=1)[0] == 200, 40)
    check(t is not None, f"on the air through a Python that is a child of the one started, in {t} s")
    pa, pt, kids = j("a")["pid"], j("tower")["pid"], j("keeper")["kids"]
    real |= {pa, pt}
    check(kids["air:a"]["pid"] not in (pa, 0) and kids["tower"]["pid"] not in (pt, 0) and j("a")["parent"] == kids["air:a"]["pid"], "the number started is not the number that beats")
    time.sleep(rk.GRACE_S + rk.HUNG_S + 6)
    s = j("keeper")
    check(j("a")["pid"] == pa and j("tower")["pid"] == pt and s["kids"]["air:a"]["starts"] == s["kids"]["tower"]["starts"] == 1, f"past the grace of its start both play on, begun once ({s['said'][-1]['say']})")
    check(s["kids"]["air:a"]["beat_age"] < 3 and s["kids"]["tower"]["beat_age"] < 3, "and their beats are heard")
    os.kill(pa, signal.SIGSTOP)
    t = until(lambda: j("a").get("pid") not in (pa, None) and j("a").get("beat", 0) > 50, 40)
    check(t is not None and any(x["say"].startswith("air:a gave no sign for") for x in j("keeper")["said"]), f"one that truly hangs is still ended, and the log says why ({t} s)")
    real.add(j("a")["pid"])
    k.kill()                                                              # the keeper killed, and the station switched off before the next one comes
    k.wait()
    rk.put(RUN / "orders.json", {"on": {}, "how": "now", "boot": rk.boot_id()})
    pa, pt = j("a")["pid"], j("tower")["pid"]
    real |= {pa, pt}
    check(rk.alive(pa) and rk.alive(pt), "the keeper killed: they play on")
    k = keeper()
    t = until(lambda: not rk.alive(pa) and not rk.alive(pt), 25)
    check(t is not None, f"the next keeper ends what nobody wants any more, so no old tower holds the port ({t} s)")
    rk.put(RUN / "orders.json", {"on": {"a": True}, "how": "now", "boot": rk.boot_id()})
    t = until(lambda: j("a").get("pid") not in (pa, None) and j("tower").get("port") and ask(PORT, "/a/now.json", timeout=1)[0] == 200, 40)
    check(t is not None, f"and on again, at its own port ({t} s)")
    real |= {j("a").get("pid"), j("tower").get("pid")} - {None}
    class K:
        pid, proc = 77, object()
    check(rk.of(K, {"pid": 5, "parent": 77}) and rk.of(K, {"pid": 77, "parent": 1}) and not rk.of(K, {"pid": 5, "parent": 6}) and not rk.of(K, {"pid": 5}) and not rk.of(K, {}), "a beat of another child, or an old one, is nobody's sign")
finally:
    k.terminate()
    try:
        k.wait(10)
    except subprocess.TimeoutExpired:
        k.kill()
    for p in real:
        try:
            os.kill(p, signal.SIGKILL)
        except OSError:
            pass
print("RESULT", "all green" if not FAILED else f"{len(FAILED)} failed")
sys.exit(1 if FAILED else 0)
