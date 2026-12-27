"""HERESY 3518: the analog gateway's hardware layer without hardware: aplay and arecord are stand-ins of the test's own (scripts that pass a file or a
pipe from one to the other), PortAudio is a stand-in module. A busy input said before a note has gone out, a refusing output, the players' words
of lost samples, a Stop, the channels of a bigger interface, the monitor, no tool left running; and the live stream both ways.
    cd lab && python3 test_analog_io.py"""
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import types
from pathlib import Path

TMP = tempfile.TemporaryDirectory(prefix="analog-io-")
os.environ["RUACH_USER_DIR"] = TMP.name
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402

import analog_io as io  # noqa: E402
import audio_io  # noqa: E402

bad, D, R = [], Path(TMP.name), 48000


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:400] + ")"))
    if not ok:
        bad.append(what)


FAKE = D / "fake.py"
FAKE.write_text('''
import json, os, sys, time, wave
from pathlib import Path
D = Path(os.environ["FAKE_DIR"]); F = json.loads((D / "how.json").read_text())
a = sys.argv[1:]; tool = a[0]; opt = {a[i]: a[i + 1] for i in range(1, len(a) - 1) if a[i].startswith("-") and a[i] != "-q"}
(D / "log").open("a").write(json.dumps([tool, opt.get("-D"), opt.get("-c"), round(time.time(), 2)]) + "\\n")
if tool == "arecord" and F.get("late"):
    time.sleep(F["late"]); sys.stderr.write("arecord: pcm_read:2221: read error: No such device\\n"); sys.exit(1)
if tool in F.get("refuse", []):
    sys.stderr.write(tool + ": main:850: audio open error: Device or resource busy\\n"); sys.exit(1)
if tool == "aplay" and a[-1] != "-":
    time.sleep(float(F.get("play_s", 0.2)))
    if F.get("xrun"): sys.stderr.write("underrun!!! (at least 21.333 ms long)\\n")
    (D / "played.part").write_bytes(int(opt["-c"]).to_bytes(4, "little") + Path(a[-1]).read_bytes()); os.replace(D / "played.part", D / "played.raw")
elif tool == "aplay":
    if opt["-D"] == F.get("monitor"):
        (D / "monitor.raw").write_bytes(sys.stdin.buffer.read())
    else:
        with open(D / "wire", "wb", buffering=0) as w:
            while True:
                b = os.read(0, 65536)
                if not b: break
                w.write(b)
elif a[-1] == "-" and "-d" not in opt:
    with open(D / "wire", "rb", buffering=0) as r:
        while True:
            b = r.read(65536)
            if not b: break
            os.write(1, b)
else:
    t0 = time.time()
    while not (D / "played.raw").exists():
        time.sleep(0.02)
        if time.time() - t0 > 20: sys.exit(1)
    import numpy as np
    b = (D / "played.raw").read_bytes()
    ch = int.from_bytes(b[:4], "little"); y = np.frombuffer(b[4:], dtype="<i4").reshape(-1, ch); n = len(y)
    if F.get("chatter"): sys.stderr.write("overrun!!! (at least 1.000 ms long)\\n" * 5000)
    nin = int(opt["-c"]); z = np.zeros((n + 30000, nin), dtype="<i4"); z[30000:, :min(ch, nin)] = y[:, :min(ch, nin)]
    if a[-1] == "-": sys.stdout.buffer.write(z.tobytes())
    else: Path(a[-1]).write_bytes(z.tobytes())
''')
os.environ["FAKE_DIR"] = str(D)
io.tool = lambda cmd: [sys.executable, str(FAKE)] + [str(c) for c in cmd]
io.SETTLE, io.ALIVE = 0.6, 0.8                             # a stand-in needs its half a second to refuse
W = 30000 + int(io.SETTLE * R)                             # where the send lies in the stand-ins' recording: their own delay, and the silence under which an input settles
FORMATS = {}
audio_io.card_formats = lambda dev, way, root="": FORMATS.get(way, {})
CFG = {"out": "hw:CARD=T,DEV=0", "in": "hw:CARD=T,DEV=0", "out_ch": [1, 2], "in_ch": [1, 2]}
rng = np.random.default_rng(1)
X = np.clip(rng.standard_normal((R, 2)) * 0.1, -1, 1)


def how(**k):
    for f in ("played.raw", "log", "monitor.raw"):
        (D / f).unlink(missing_ok=True)
    (D / "how.json").write_text(json.dumps(k))


def tools():
    return [json.loads(x) for x in (D / "log").read_text().splitlines()] if (D / "log").exists() else []


def ends(fn):
    try:
        return fn(), None
    except io.GateError as e:
        return None, e


print("a pass by aplay and arecord")
how()
back, info = io.play_record(X, R, CFG)
check("what went out came back, to a bit of 24", back.shape[1] == 2 and np.allclose(back[W:W + R], X, atol=2 ** -22) and info["xruns"] == [], (back.shape, info))
check("  the recorder first, then the player with the settling time in silence: its card stands free for nobody", [t[0] for t in tools()] == ["arecord", "aplay"] and
      not any((D / "played.raw").read_bytes()[4:4 + int(io.SETTLE * R) * 8]) and any((D / "played.raw").read_bytes()[4 + int(io.SETTLE * R) * 8:][:8000]) and
      tools()[0][1] == "plughw:CARD=T,DEV=0", tools())
how()
back, _i = io.play_record(X, R, dict(CFG, out_ch=[3, 4], in_ch=[4, 3]))
check("outputs 3 and 4 of a bigger interface, its inputs taken in the order asked", tools()[0][2] == "4" and np.allclose(back[W:W + R, 0], X[:, 1], atol=2 ** -22), tools())
how(monitor="plughw:CARD=M,DEV=0")
back, _i = io.play_record(X, R, CFG, "hw:CARD=M,DEV=0")
time.sleep(0.2)
check("the monitor hears the return", np.allclose(back[W:W + R], X, atol=2 ** -22) and (D / "monitor.raw").stat().st_size == len(back) * 8, tools())
how(xrun=True)
_b, info = io.play_record(X, R, CFG)
check("lost samples in the player's words are read, though it ended well", info["xruns"] == [{"way": "out", "ms": 21.333}], info)
how(chatter=True)
_b, info = io.play_record(X, R, CFG)
check("5000 lines of a tool's complaints do not stop it, and are all read", len(info["xruns"]) == 5000, len(info["xruns"]))
check("  no folder of a pass left behind", not io.FOLDERS, io.FOLDERS)

print("refusals")
how(refuse=["arecord"])
t0 = time.time()
_b, e = ends(lambda: io.play_record(X, R, CFG))
check("a busy input: said by its side, and nothing went out", e and e.code == "in_refused" and "busy" in str(e) and [t[0] for t in tools()] == ["arecord"] and time.time() - t0 < 3, (str(e), tools()))
how(late=1.2, play_s=5)
_b, e = ends(lambda: io.play_record(X, R, CFG))
check("  one that goes while it settles: the player ended before its first note", e and e.code == "in_refused" and "No such device" in str(e) and len(tools()) == 2 and
      not (D / "played.raw").exists() and not io.LIVE, (str(e), tools()))
how(refuse=["aplay"])
t0 = time.time()
_b, e = ends(lambda: io.play_record(X, R, CFG))
PROC = D / "proc"
for part, pid in (("pcm0p", os.getppid()), ("pcm0c", None)):
    (PROC / "card3" / part / "sub0").mkdir(parents=True)
    (PROC / "card3" / part / "sub0" / "status").write_text(f"state: RUNNING\nowner_pid   : {pid}\n" if pid else "closed\n")
(PROC / "cards").write_text(" 3 [T              ]: USB-Audio - A test card\n                      A test card at usb\n")
held = io.held_by
io.held_by = lambda dev, way, root="": held(dev, way, PROC)
_g, e2 = ends(lambda: io.play_record(X, R, CFG))
io.held_by = held
check("  and whose it is, when another program has the card (a browser's player on a machine without a sound server)", f"(process {os.getppid()}) holds it" in str(e2) and
      held("hw:3,0", "out", PROC) == held("plughw:CARD=T,DEV=0", "out", PROC) != "" and held("hw:CARD=T,DEV=0", "in", PROC) == held("hw:CARD=U,DEV=0", "out", PROC) == "", (str(e2)))
check("a refusing output: said at once, the recorder not waited for", e and e.code == "out_refused" and "busy" in str(e) and time.time() - t0 < 4, (str(e), time.time() - t0))
check("  no tool left running", not io.LIVE and not subprocess.run(["pgrep", "-f", str(FAKE)], capture_output=True).stdout.strip(), io.LIVE)
FORMATS.update(out={"channels": 2, "rates": [44100, 48000]}, **{"in": {"channels": 2, "rates": [44100]}})
_b, e = ends(lambda: io.play_record(X, R, dict(CFG, out_ch=[3, 4])))
check("a channel the card has not: said, not folded", e and e.code == "channels", str(e))
_b, e = ends(lambda: io.play_record(X, R, CFG))
check("a rate the card has not: said, not resampled in silence", e and e.code == "rate", str(e))
FORMATS.clear()
_b, e = ends(lambda: io.play_record(X, R, dict(CFG, out="hw:0; rm")))
check("a name that is none", e and e.code == "bad_device", str(e))

print("Stop")
how(play_s=15)
ev = threading.Event()
threading.Timer(1.5, ev.set).start()
t0 = time.time()
_b, e = ends(lambda: io.play_record(X, R, CFG, stop=ev))
check("a running pass ends within a moment", e and e.code == "stopped" and time.time() - t0 < 5, (str(e), time.time() - t0))
time.sleep(0.2)
check("  and its tools with it", not subprocess.run(["pgrep", "-f", str(FAKE)], capture_output=True).stdout.strip())
how(play_s=15)
code = ("import sys, json; sys.path.insert(0, %r); import analog_io as io, numpy as np, audio_io\n"
        "audio_io.card_formats = lambda *a, **k: {}\nio.tool = lambda c: [sys.executable, %r] + [str(x) for x in c]\nio.stop_with_us()\nprint('up', flush=True)\n"
        "io.play_record(np.zeros((480000, 2)), 48000, %r)\n") % (str(Path(__file__).resolve().parent), str(FAKE), CFG)
p = subprocess.Popen([sys.executable, "-c", code], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, start_new_session=True)
p.stdout.readline()
time.sleep(3)
on = subprocess.run(["pgrep", "-f", str(FAKE)], capture_output=True, text=True).stdout.split()
left = subprocess.run(["pgrep", "-af", "sent.raw"], capture_output=True, text=True).stdout
mine = lambda text: [Path(w).parent for line in text.splitlines() if str(FAKE) in line for w in line.split() if w.endswith("sent.raw")]   # noqa: E731   never a real pass's that plays beside this test
folder = mine(left)[0]
p.terminate()
_o, err = p.communicate(timeout=10)
time.sleep(0.3)
check("a step told to end silences its tools and says so", len(on) == 3 and p.returncode == 143 and "stopped by hand" in err and
      not subprocess.run(["pgrep", "-f", str(FAKE)], capture_output=True).stdout.strip(), (on, p.returncode, err[-300:]))
check("  its folder with the whole song in it goes too", not folder.exists(), folder)
if io.shutil.which("setpriv"):
    how(play_s=15)
    p = subprocess.Popen([sys.executable, "-c", code], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, start_new_session=True)
    p.stdout.readline()
    time.sleep(3)
    on = subprocess.run(["pgrep", "-f", str(FAKE)], capture_output=True, text=True).stdout.split()
    folder = mine(subprocess.run(["pgrep", "-af", "sent.raw"], capture_output=True, text=True).stdout)
    p.kill()                                               # as the kernel does when memory runs out: no handler of ours runs
    p.wait()
    p.stdout.close()
    time.sleep(0.6)
    check("a step killed outright does not leave the song playing on", len(on) == 3 and not subprocess.run(["pgrep", "-f", str(FAKE)], capture_output=True).stdout.strip(), on)
    for f in folder:
        if f.name.startswith("ruach-gate-"):
            io.shutil.rmtree(f, ignore_errors=True)
with io.LIVE_LOCK:
    io.end_all()
check("a Stop that comes while the list of tools is held does not wait for itself", True)

print("the live stream by the same tools")
os.mkfifo(D / "wire")
how()
live = io.open_live(CFG, R, 1024)
got = []
for a in range(0, 40960, 1024):
    live.write(X[a:a + 1024])
    time.sleep(0.004)
    got.append(live.read())
time.sleep(0.3)
got = np.vstack(got + [live.read()])
check("blocks go out and come back whole", len(got) >= 40000 and np.allclose(got[:40000], X[:40000], atol=1e-6) and live.alive() and live.lost() == 0, (len(got), live.lost(), live.why()))
live.close()
time.sleep(0.2)
check("  closed: nothing runs", not live.alive() and not io.LIVE)

print("PortAudio (a stand-in module: no Windows and no Mac was at hand)")
sd = types.ModuleType("sounddevice")
APIS = [{"name": "MME"}, {"name": "Windows WASAPI"}]
DEVS = [{"name": "Speakers (Box)", "hostapi": 0, "max_input_channels": 0, "max_output_channels": 2, "default_samplerate": 44100.0},
        {"name": "Speakers (Box)", "hostapi": 1, "max_input_channels": 0, "max_output_channels": 2, "default_samplerate": 48000.0},
        {"name": "Line (Box)", "hostapi": 1, "max_input_channels": 2, "max_output_channels": 0, "default_samplerate": 48000.0}]
made = []


class Stop(Exception):
    pass


class Flags:
    def __init__(self, **k):
        self.k = k

    def __bool__(self):
        return bool(self.k)

    def __getattr__(self, name):
        return self.k.get(name, False)


class Stream:
    refuse_alone, flag_at = False, None

    def __init__(self, **k):
        if Stream.refuse_alone and k.get("extra_settings"):
            raise RuntimeError("Invalid device [PaErrorCode -9996]")
        made.append(k)
        self.k = k

    def __enter__(self):
        self.t = threading.Thread(target=self.run, daemon=True)
        self.t.start()
        return self

    def __exit__(self, *a):
        self.t.join(5)
        return False

    def run(self):
        nin, nout = self.k["channels"]
        wire, i = np.zeros((960, nout), dtype=np.float32), 0
        try:
            while True:
                out = np.empty((480, nout), dtype=np.float32)
                self.k["callback"](wire[:480, :nin].copy(), out, 480, None, Flags(output_underflow=True) if Stream.flag_at == i else Flags())
                wire = np.vstack([wire[480:], out])
                i += 1
        except Stop:
            self.k["finished_callback"]()


sd.query_hostapis, sd.query_devices, sd.Stream, sd.CallbackStop = lambda: APIS, lambda: DEVS, Stream, Stop
sd.WasapiSettings = lambda exclusive=False: ("wasapi", exclusive)
sys.modules["sounddevice"] = sd
rows = io.pa_devices()
check("the devices as WASAPI has them, not twice through the mixer", [r["id"] for r in rows] == ["pa:Windows WASAPI/Speakers (Box)", "pa:Windows WASAPI/Line (Box)"], rows)
PA = {"out": rows[0]["id"], "in": rows[1]["id"], "out_ch": [1, 2], "in_ch": [1, 2]}
back, info = io.play_record(X, R, PA)
at = int(0.5 * R) + 960
check("a pass in one stream, the interface alone, its latency the loop's own", np.allclose(back[at:at + R], X, atol=1e-6) and info["one_stream"] and info["wasapi"] == "alone" and
      made[-1]["device"] == (2, 1), (info, made[-1]["device"]))
Stream.refuse_alone, Stream.flag_at = True, 60
_b, info = io.play_record(X, R, PA)
check("refused alone, it is shared, and says so; an underflow is said with its moment", info["wasapi"] == "shared" and info["xruns"] and info["xruns"][0]["way"] == "out" and info["xruns"][0]["at_s"] >= 0, info)
Stream.refuse_alone, Stream.flag_at = False, None
_b, e = ends(lambda: io.play_record(X, R, dict(PA, out="pa:Windows WASAPI/Gone (Box)")))
check("an interface unplugged since", e and e.code == "no_device" and "Gone" in str(e), str(e))
_b, e = ends(lambda: io.play_record(X, R, dict(PA, out_ch=[3, 4])))
check("a second pair it has not", e and e.code == "channels", str(e))
io.STALL = 1.0
real_run = Stream.run


def dies(self):                                             # the card pulled out: the stream ends by itself, or nobody asks for sound any more
    try:
        for _i in range(40):
            self.k["callback"](np.zeros((480, 2), np.float32), np.empty((480, 2), np.float32), 480, None, Flags())
    except Stop:
        pass
    if Stream.says:
        self.k["finished_callback"]()


Stream.run = dies
for Stream.says in (True, False):
    t0 = time.time()
    _b, e = ends(lambda: io.play_record(X, R, PA))
    check(f"an interface pulled out in the pass ({'it says so' if Stream.says else 'in silence'}): said, not a return with silence in it", e and e.code == "gone" and time.time() - t0 < 8, str(e))
Stream.run = real_run
sys.modules["sounddevice"] = None
_b, e = ends(lambda: io.play_record(X, R, PA))
check("without the package: what is needed is said", e and e.code == "no_library", str(e))

real = sys.platform, audio_io.pa_devices
try:
    sys.platform = "darwin"
    audio_io.pa_devices = lambda: (rows, "")
    d = audio_io.devices(user_dir=TMP.name)
    check("Audio I/O lists the gateway's choices there", [x["id"] for x in d["gate_devices"]] == [r["id"] for r in rows] and d["said"] == [audio_io.PA_HERE], d)
    g = audio_io.set_gateway(TMP.name, rows[0]["id"], rows[1]["id"], 48000)
    check("  and keeps them", audio_io.gateway(TMP.name)["out"] == rows[0]["id"], g)
    audio_io.pa_devices = lambda: ([], "no_library")
    d = audio_io.devices(user_dir=TMP.name)
    check("  without the package: nothing listed, the old words", d["said"] == [audio_io.NOT_HERE] and "gate_devices" not in d and d["portaudio"] == "no_library", d)
finally:
    sys.platform, audio_io.pa_devices = real
for more, ok in (({"kind": "mono", "out_ch": [2], "in_ch": [2]}, True), ({"kind": "send", "tail_s": 4}, True), ({"out_ch": [3, 4]}, True), ({"kind": "cab"}, False),
                 ({"out_ch": [1, 1]}, False), ({"in_ch": ["x", 2]}, False), ({"out_ch": [0, 1]}, False)):
    try:
        audio_io.set_gateway(TMP.name, "hw:CARD=T,DEV=0", "hw:CARD=T,DEV=0", 48000, more)
        kept = {k: v for k, v in audio_io.gateway(TMP.name).items() if k not in ("out", "in", "rate")}
        check(f"the gateway keeps {more}", ok and kept == more, kept)
    except ValueError as e:
        check(f"the gateway refuses {more}: {e}", not ok)
audio_io.set_gateway(TMP.name, "hw:CARD=T,DEV=0", "hw:CARD=T,DEV=0", 48000, {"kind": "stereo", "out_ch": [1, 2], "in_ch": [1, 2]})
check("the usual gateway is kept as before 3518", audio_io.gateway(TMP.name) == {"out": "hw:CARD=T,DEV=0", "in": "hw:CARD=T,DEV=0", "rate": 48000}, audio_io.gateway(TMP.name))

print(f"\ntest_analog_io: {'FAILED ' + ', '.join(bad) if bad else 'all passed'}")
sys.exit(1 if bad else 0)
