"""HERESY 3518 · the analog gateway's hardware: one send out and its return recorded at the same time, or a stream of both. Nothing here knows
what the sound is; lab/analog_gate.py makes the send, finds it in the return and judges it.

    play_record(sent, rate, cfg)    a whole send out and back: (the recording, what the run said)
    open_live(cfg, rate, block)     a stream both ways, for the live insert (lab/analog_live.py)

Three ways to the converters, by the device's own name:
    hw:CARD=X,DEV=0 and every ALSA name    Linux: aplay and arecord (alsa-utils), a process each way, through plughw
    pa:HOST/NAME                           Windows and macOS: PortAudio through the sounddevice package (its wheels carry the library), one
                                           stream both ways; WASAPI is asked for alone (no mixer, no resampling), shared when it refuses
    sim:NAME                               a loop in numbers (lab/analog_sim.py), only where RUACH_ANALOG_SIM says what it is

HERESY 1529, 1530, 1546, 1548, 1567 made this for one studio's loop; 3518 made it anyone's: channels of a bigger interface, an input that refuses
said before a note has gone out, what the players say of lost samples read, a Stop that ends the sound at once.

    python analog_io.py devices     the PortAudio devices of this machine, one line of JSON"""
import atexit
import json
import os
import queue
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

import numpy as np

import audio_io
import winx

SETTLE = 1.5                         # seconds an input may take to settle once its stream opens (HERESY 1546)
ALIVE = 0.15                         # … by when a refusing one has said so
AFTER = 1.5                          # recorded after the send's end
STALL = 8.0                          # seconds a stream may ask for nothing before it is taken for gone
RATES = (44100, 48000, 88200, 96000, 176400, 192000)

# every sentence the gateway says of itself, by its code: the page keeps the same codes in its catalogs, a plugin may say them in its own words
SAY = {
    "no_gateway": "no analog gateway is chosen: choose its output and input in Audio I/O and keep them",
    "bad_device": "{device} is no device name",
    "no_library": "this system needs the sounddevice package for the analog gateway: Engine, then Update, brings it, or pip install sounddevice into the Studio's environment",
    "no_device": "{device} is not here now: is the interface plugged in and switched on?",
    "channels": "{device} has {have} channels, and channel {want} is asked for",
    "rate": "{device} does not run at {rate} Hz: choose a rate it has in Audio I/O",
    "out_refused": "the output refused: {why}",
    "in_refused": "the input refused: {why}",
    "stopped": "stopped by hand: nothing was written, the source stays as it was",
    "timeout": "the interface did not finish in time",
    "gone": "the interface went silent {at} into the pass: was it unplugged or switched off?",
}


class GateError(RuntimeError):
    """What went wrong with the loop, by its code, with its numbers; as text, its sentence."""

    def __init__(self, code, **facts):
        self.code, self.facts = code, facts
        super().__init__(words(code, **facts))


def words(code, **facts):
    try:
        return SAY[code].format(**facts)
    except (KeyError, IndexError, ValueError):
        return code + (": " + json.dumps(facts, ensure_ascii=False) if facts else "")


def kind_of(dev):
    return "sim" if str(dev).startswith("sim:") else "pa" if str(dev).startswith("pa:") else "alsa"


def check_name(dev):
    ok = re.fullmatch(r"pa:[^\x00-\x1f]{1,200}", dev) if dev.startswith("pa:") else re.fullmatch(r"[\w.:=,@-]+", dev)
    if not ok:
        raise GateError("bad_device", device=dev[:80])
    return dev


# ── processes: each tool in a group of its own (sg and what it starts), all of them ended with us ───────────────────────────────────────────
LIVE = set()
FOLDERS = set()                      # where a pass keeps its two files: a Stop leaves none behind (os._exit runs no cleaning of its own)
LIVE_LOCK = threading.RLock()        # a Stop's signal may come while this very thread holds it


def tool(cmd):
    """The command as this machine runs it (sg audio where the lab's service lacks the group); the tests put stand-ins here."""
    return audio_io._cmd([str(c) for c in cmd])


def _start(cmd, tied=False, **kw):
    """tied: the tool is told to end by the kernel when we are gone, however we went (killed for memory, say): a song would else play on in the gear
    with nobody to stop it. By util-linux's setpriv, where it is; sg cannot pass it on. Not for a thread that ends before its tool."""
    if not shutil.which(cmd[0]) and tool(cmd)[0] == cmd[0]:
        raise GateError("out_refused" if cmd[0] == "aplay" else "in_refused", why=cmd[0] + " is not here (install alsa-utils)")
    run = tool(cmd)
    if tied and run[0] != "sg" and shutil.which("setpriv"):
        run = ["setpriv", "--pdeathsig", "TERM", *run]
    p = subprocess.Popen(run, start_new_session=True, **kw)
    with LIVE_LOCK:
        LIVE.add(p)
    return p


def _end(p):
    """A tool ended with whatever it started, waited for, its pipes closed."""
    if p is None:
        return None
    for sig in (signal.SIGTERM, getattr(signal, "SIGKILL", signal.SIGTERM)):
        if p.poll() is not None:
            break
        try:
            winx.kill_group(p.pid, sig)
        except OSError:
            pass
        try:
            p.wait(timeout=1.5)
        except subprocess.TimeoutExpired:
            continue
    with LIVE_LOCK:
        LIVE.discard(p)
    for f in (p.stdin, p.stdout, p.stderr):
        if f is not None:
            try:
                f.close()
            except (OSError, ValueError):
                pass
    return p.poll()


def end_all():
    with LIVE_LOCK:
        ps = list(LIVE)
    for p in ps:
        _end(p)


atexit.register(end_all)


def stop_with_us():
    """A step's process told to end (Stop) ends what it plays at once, not at the song's end."""
    def off(_sig, _frame):
        end_all()
        for d in list(FOLDERS):
            shutil.rmtree(d, ignore_errors=True)
        sys.stderr.write(words("stopped") + "\n")
        sys.stderr.flush()
        os._exit(143)
    for name in ("SIGTERM", "SIGINT", "SIGBREAK"):
        if hasattr(signal, name):
            try:
                signal.signal(getattr(signal, name), off)
            except ValueError:                           # not the main thread: its caller stops it by the event
                pass


def _last(text):
    return ((text or "").strip().splitlines() or ["no answer"])[-1]


def xruns(text):
    """What aplay and arecord say of samples lost: [{way, ms}]."""
    out = []
    for line in (text or "").splitlines():
        m = re.search(r"(underrun|overrun)", line, re.I)
        if m:
            ms = re.search(r"at least\s+([\d.]+)\s*ms", line)
            out.append({"way": "out" if m.group(1).lower() == "underrun" else "in", "ms": float(ms.group(1)) if ms else None})
    return out


# ── ALSA ────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
def plug(dev):
    return re.sub(r"^hw:", "plughw:", check_name(dev))


def held_by(dev, way, root=audio_io.ASOUND):
    """Who has this card open that way: «chrome (process 2625180)», or empty. HERESY 3518, on the first evening with real gear: a machine with no sound
    server gives a card to one program alone, a browser with an open player took the gear's, and «Device or resource busy» said not whose it was."""
    card = audio_io.card_of(dev)
    num = next((c["card"] for c in audio_io.cards(root) if card and card in (c["id"], str(c["card"]))), None)
    if num is None:
        return ""
    m = re.search(r"DEV=(\d+)", dev) or re.match(r"(?:plug)?hw:\w+,(\d+)", dev)
    for f in sorted(Path(root).glob("card{0}/pcm{1}{2}/sub*/status".format(num, m.group(1) if m else 0, "p" if way == "out" else "c"))):
        pid = re.search(r"^owner_pid\s*:\s*(\d+)", _read(f), re.M)
        if pid and int(pid.group(1)) != os.getpid():
            return "{0} (process {1})".format(_read(Path("/proc", pid.group(1), "comm")).strip() or "a program", pid.group(1))
    return ""


def _why(text, dev, way):
    """A tool's last word; when the card is busy, with whose it is."""
    last = _last(text)
    who = held_by(dev, way) if "busy" in last.lower() else ""
    return f"{last}; {who} holds it" if who else last


def _alsa_check(cfg, rate):
    """HERESY 3518: plughw resamples without a word when the card lacks the rate, and folds channels it does not have: refused here instead."""
    for dev, way, chans in ((cfg["out"], "out", cfg["out_ch"]), (cfg["in"], "in", cfg["in_ch"])):
        f = audio_io.card_formats(dev, way)
        if f.get("channels") and max(chans) > f["channels"]:
            raise GateError("channels", device=dev, have=f["channels"], want=max(chans))
        if f.get("rates") and rate not in f["rates"]:
            raise GateError("rate", device=dev, rate=rate)


def _alsa(sent, rate, cfg, monitor, stop):
    """The send and the recording are raw frames in two files: a WAV of arecord's ends at 2 GB (an hour and a half of two channels) and goes on under
    another name, and the pass was lost after its last note."""
    _alsa_check(cfg, rate)
    nout, nin = max(2, *cfg["out_ch"]), max(2, *cfg["in_ch"])
    raw = lambda ch: ["-f", "S32_LE", "-r", str(rate), "-c", str(ch), "-t", "raw"]   # noqa: E731
    secs = int(np.ceil(SETTLE + len(sent) / rate * 1.0005 + AFTER)) + 1   # two clocks may run apart by 500 ppm: the recorder never ends first
    rec = pl = mp = th = None
    t = tempfile.mkdtemp(prefix="ruach-gate-")
    FOLDERS.add(t)
    s_path, b_path, files = Path(t) / "sent.raw", Path(t) / "back.raw", []

    def out(name):                                          # what a tool writes goes to a file: a pipe nobody reads fills up and stops the sound
        f = open(Path(t) / name, "wb")
        files.append(f)
        return f
    try:
        with open(s_path, "wb") as f:
            f.write(bytes(int(SETTLE * rate) * nout * 4))   # the input settles under silence, the output already ours
            for a in range(0, len(sent), 1 << 20):
                part = np.clip(sent[a:a + (1 << 20)], -1, 1)
                wide = np.zeros((len(part), nout), dtype="<i4")
                for k, c in enumerate(cfg["out_ch"]):
                    wide[:, c - 1] = np.round(part[:, k] * (2 ** 23 - 1)) * 256   # 24 bits rounded here: ALSA would cut them
                f.write(wide.tobytes())
        base = ["arecord", "-q", "-D", plug(cfg["in"]), "-d", str(secs), *raw(nin)]
        if monitor:                                         # HERESY 1548: the return on the monitor as it is recorded
            rec = _start(base + ["-"], tied=True, stdout=subprocess.PIPE, stderr=out("in.txt"))
            mp = _start(["aplay", "-q", "-D", plug(monitor), *raw(2), "-"], tied=True, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

            def pump():
                heard = True
                with open(b_path, "wb") as f:
                    while True:
                        b = rec.stdout.read(rate // 20 * 4 * nin)
                        if not b:
                            break
                        f.write(b)
                        if not heard:
                            continue
                        try:
                            a = np.frombuffer(b[: len(b) // (4 * nin) * 4 * nin], dtype="<i4").reshape(-1, nin)
                            mp.stdin.write(a[:, [cfg["in_ch"][0] - 1, cfg["in_ch"][-1] - 1]].tobytes())
                        except (BrokenPipeError, OSError, ValueError):
                            heard = False
                try:
                    mp.stdin.close()
                except (OSError, ValueError):
                    pass
            th = threading.Thread(target=pump, daemon=True)
            th.start()
        else:
            rec = _start(base + [str(b_path)], tied=True, stdout=subprocess.DEVNULL, stderr=out("in.txt"))
        said_in, said_out = Path(t) / "in.txt", Path(t) / "out.txt"

        def look(until=None, end=None):
            """Waits for a process or a moment; the recorder's end while a send is still to go out is said at once."""
            t0 = time.time()
            while True:
                if stop is not None and stop.is_set():
                    raise GateError("stopped")
                if until is not None and until.poll() is not None:
                    return
                if until is not rec and rec.poll() is not None and end is not None:
                    raise GateError("in_refused", why=_why(_read(said_in), cfg["in"], "in"))
                if time.time() - t0 > (end if until is None else secs + 60):
                    if until is None:
                        return
                    raise GateError("timeout")
                time.sleep(0.05)
        look(end=ALIVE)                                     # an input that is busy says so before a note has gone out
        # the player at once: while it waited for the input to settle its card stood free, and a browser's player took it (HERESY 3518, 26.12.2026)
        pl = _start(["aplay", "-q", "-D", plug(cfg["out"]), *raw(nout), str(s_path)], tied=True, stdout=subprocess.DEVNULL, stderr=out("out.txt"))
        look(until=pl, end=secs)
        if pl.returncode != 0:
            raise GateError("out_refused", why=_why(_read(said_out), cfg["out"], "out"))
        look(until=rec)
        if th is not None:
            th.join(timeout=30)
        if rec.returncode != 0 or not b_path.is_file():
            raise GateError("in_refused", why=_why(_read(said_in), cfg["in"], "in"))
        said = xruns(_read(said_out)) + xruns(_read(said_in))
        n = b_path.stat().st_size // (4 * nin)
        if not n:
            raise GateError("in_refused", why=_why(_read(said_in), cfg["in"], "in"))
        got, back = np.memmap(b_path, dtype="<i4", mode="r", shape=(n, nin)), np.empty((n, len(cfg["in_ch"])))
        for k, c in enumerate(cfg["in_ch"]):
            back[:, k] = got[:, c - 1]
        del got
        back /= 2 ** 31
    finally:
        for p in (pl, rec, mp):
            _end(p)
        for f in files:
            f.close()
        shutil.rmtree(t, ignore_errors=True)
        FOLDERS.discard(t)
    return back, {"xruns": said, "way": "alsa", "one_stream": False}


def _read(path):
    try:
        return Path(path).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def _text(p):
    """A finished tool's errors, whole; a running one's are never read here."""
    if p.stderr is None:
        return ""
    b = getattr(p, "_said", None)
    if b is None:
        try:
            b = p.stderr.read() if p.poll() is not None else b""
        except (OSError, ValueError):
            b = b""
        b = b.decode("utf-8", "replace") if isinstance(b, bytes) else b
        if p.poll() is not None:
            p._said = b
    return b


# ── PortAudio (Windows, macOS) ──────────────────────────────────────────────────────────────────────────────────────────────────────────────
HOSTS = ("Windows WASAPI", "ASIO", "Core Audio")          # the ones that reach a converter without a second mixer in the way


def _pa():
    try:
        import sounddevice as sd
        return sd
    except (ImportError, OSError):                          # the package, or the PortAudio library it loads
        raise GateError("no_library") from None


def pa_devices(hosts=HOSTS):
    """[{id, name, host, in, out, rate}]: this machine's devices as PortAudio names them, on the hosts above; every host's when none of them is here."""
    sd = _pa()
    apis = [h["name"] for h in sd.query_hostapis()]
    rows = [dict(name=d["name"], host=apis[d["hostapi"]], id=f"pa:{apis[d['hostapi']]}/{d['name']}", **{"in": int(d["max_input_channels"]),
                 "out": int(d["max_output_channels"]), "rate": int(d["default_samplerate"] or 0)}) for d in sd.query_devices()]
    return [r for r in rows if r["host"] in hosts] or rows


def _pa_index(sd, dev, way):
    host, _, name = dev[3:].partition("/")
    apis = [h["name"] for h in sd.query_hostapis()]
    key = "max_output_channels" if way == "out" else "max_input_channels"
    for i, d in enumerate(sd.query_devices()):
        if apis[d["hostapi"]] == host and d["name"] == name and d[key] > 0:
            return i, int(d[key]), host
    raise GateError("no_device", device=name or dev)


def _pa_stream(sd, cfg, rate, block, callback, finished=None, latency="high"):
    (iout, have_out, host), (iin, have_in, _h) = _pa_index(sd, cfg["out"], "out"), _pa_index(sd, cfg["in"], "in")
    nout, nin = max(cfg["out_ch"]), max(cfg["in_ch"])
    for dev, have, want in ((cfg["out"], have_out, nout), (cfg["in"], have_in, nin)):
        if want > have:
            raise GateError("channels", device=dev[3:], have=have, want=want)
    nout, nin = max(nout, min(2, have_out)), max(nin, min(2, have_in))
    kw = dict(samplerate=rate, blocksize=block, device=(iin, iout), channels=(nin, nout), dtype="float32", latency=latency, callback=callback,
              finished_callback=finished)
    tries = [{}]
    if "WASAPI" in host and hasattr(sd, "WasapiSettings"):
        tries = [{"extra_settings": (sd.WasapiSettings(exclusive=True),) * 2}, {}]
    err = None
    for extra in tries:
        try:
            return sd.Stream(**kw, **extra), ("alone" if extra else "shared" if len(tries) > 1 else "")
        except Exception as e:  # noqa: BLE001   sounddevice.PortAudioError, or a setting this build lacks: the next way, then said
            err = e
    raise GateError("out_refused", why=_last(str(err)))


def _portaudio(sent, rate, cfg, stop):
    sd = _pa()
    pre, post = int(0.5 * rate), int(AFTER * rate)
    total = pre + len(sent) + post
    back = np.zeros((total, len(cfg["in_ch"])), dtype=np.float32)
    at, lost, done = [0], [], threading.Event()

    def call(indata, outdata, frames, _time, status):
        a = at[0]
        if status:
            if status.input_overflow or status.input_underflow:
                lost.append({"way": "in", "ms": None, "at_s": round((a - pre) / rate, 2)})
            if status.output_underflow or status.output_overflow:
                lost.append({"way": "out", "ms": None, "at_s": round((a - pre) / rate, 2)})
        n = min(frames, total - a)
        if n > 0:
            back[a:a + n] = indata[:n][:, [c - 1 for c in cfg["in_ch"]]]
        outdata[:] = 0
        b, e = max(0, a - pre), min(len(sent), a + frames - pre)
        if e > b:
            o = b + pre - a
            for k, c in enumerate(cfg["out_ch"]):
                outdata[o:o + e - b, c - 1] = np.clip(sent[b:e, k], -1, 1)
        at[0] = a + frames
        if at[0] >= total:
            raise sd.CallbackStop
    away = lambda: "{0}:{1:02d}".format(*divmod(max(0, at[0] - pre) // rate, 60))   # noqa: E731
    stream, mode = _pa_stream(sd, cfg, rate, 0, call, done.set)
    try:
        with stream:
            limit, seen, since = time.time() + total / rate + 60, 0, time.time()
            while not done.wait(0.05):
                if at[0] != seen:
                    seen, since = at[0], time.time()
                off = "stopped" if stop is not None and stop.is_set() else "gone" if time.time() - since > STALL else "timeout" if time.time() > limit else ""
                if off:                                      # gone: nobody asks for sound any more
                    try:
                        stream.abort()                       # at once: a plain stop waits for a card that may be there no more
                    except Exception:  # noqa: BLE001
                        pass
                    raise GateError(off, **({"at": away()} if off == "gone" else {}))
    except GateError:
        raise
    except Exception as e:  # noqa: BLE001   PortAudioError at the start of the stream
        raise GateError("out_refused", why=_last(str(e))) from None
    if at[0] < total:                                       # the stream ended by itself, the card pulled out: what is missing is not silence
        raise GateError("gone", at=away())
    info = {"xruns": lost, "way": "portaudio", "one_stream": True, "pre_s": pre / rate}
    if mode:
        info["wasapi"] = mode
    return back.astype(np.float64), info


# ── the loop in numbers ─────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
def _simulated(sent, rate, cfg):
    import analog_sim
    s = analog_sim.spec()
    if s is None:
        raise GateError("no_device", device=cfg["out"])
    if s.get("busy"):
        raise GateError("in_refused" if s["busy"] == "in" else "out_refused", why="Device or resource busy")
    if len(cfg["out_ch"]) == 1:                             # one box on one channel: what goes out there comes back there
        two = np.zeros((len(sent), 2))
        two[:, (cfg["out_ch"][0] - 1) % 2] = sent[:, 0]
        sent = two
    back = analog_sim.record(sent, rate, s)
    if len(cfg["in_ch"]) == 1:
        back = back[:, [(cfg["in_ch"][0] - 1) % 2]]
    return back, {"xruns": s.get("xruns") or [], "way": "sim", "one_stream": bool(s.get("one_stream"))}


def play_record(sent, rate, cfg, monitor="", stop=None):
    """sent (n, channels of cfg["out_ch"]) out at rate while the input is recorded: (the recording (m, channels of cfg["in_ch"]), {xruns: what the
    players said of lost samples, way, one_stream: both ways ran in one stream, so the time between them is the loop's own})."""
    k = kind_of(cfg["out"])
    if k != kind_of(cfg["in"]):
        raise GateError("bad_device", device=cfg["in"])
    if k == "sim":
        return _simulated(sent, rate, cfg)
    if k == "pa":
        return _portaudio(sent, rate, cfg, stop)
    return _alsa(sent, rate, cfg, monitor, stop)


# ── a stream both ways, for the live insert ─────────────────────────────────────────────────────────────────────────────────────────────────
class Live:
    """write(block): out it goes (never waits: False when the output is behind by half a second); read(): every frame that has come back since; lost(): how many
    times samples were lost; alive(): both ways run; close()."""

    def __init__(self, cfg, rate, block):
        self.cfg, self.rate, self.block, self._lost, self._why = cfg, rate, block, 0, ""
        self._in, self._lock = [], threading.Lock()

    def _got(self, a):
        with self._lock:
            self._in.append(a)

    def read(self):
        with self._lock:
            got, self._in = self._in, []
        return np.vstack(got) if got else np.zeros((0, len(self.cfg["in_ch"])))

    def lost(self):
        return self._lost

    def why(self):
        return self._why


class _LiveAlsa(Live):
    def __init__(self, cfg, rate, block):
        super().__init__(cfg, rate, block)
        _alsa_check(cfg, rate)
        self.nout, self.nin = max(2, *cfg["out_ch"]), max(2, *cfg["in_ch"])
        buf = ["-B", "200000", "-F", "25000"]              # 200 ms each way: a radio waits for that, a break it does not forgive
        self.q = queue.Queue(maxsize=max(8, int(0.5 * rate / block)))
        self.rec = self.pl = None
        try:
            self.rec = _start(["arecord", "-q", "-D", plug(cfg["in"]), "-f", "S32_LE", "-r", str(rate), "-c", str(self.nin), *buf, "-t", "raw", "-"],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            time.sleep(0.2)
            if self.rec.poll() is not None:
                raise GateError("in_refused", why=_why(_text(self.rec), cfg["in"], "in"))
            self.pl = _start(["aplay", "-q", "-D", plug(cfg["out"]), "-f", "S32_LE", "-r", str(rate), "-c", str(self.nout), *buf, "-t", "raw", "-"],
                             stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        except BaseException:
            self.close()
            raise
        for f in (self._reader, self._writer):
            threading.Thread(target=f, daemon=True).start()
        for p in (self.rec, self.pl):
            threading.Thread(target=self._ears, args=(p, "in" if p is self.rec else "out"), daemon=True).start()

    def _ears(self, p, way):
        try:
            for line in iter(p.stderr.readline, b""):
                s = line.decode("utf-8", "replace").strip()
                if xruns(s):
                    self._lost += 1
                elif s:
                    self._why = _why(s, self.cfg[way], way)
        except (OSError, ValueError):
            pass

    def _reader(self):
        size = self.block * 4 * self.nin
        try:
            while True:
                b = self.rec.stdout.read(size)
                if not b:
                    return
                a = np.frombuffer(b[: len(b) // (4 * self.nin) * 4 * self.nin], dtype="<i4").reshape(-1, self.nin)
                self._got(a[:, [c - 1 for c in self.cfg["in_ch"]]].astype(np.float64) / 2 ** 31)
        except (OSError, ValueError):
            pass

    def _writer(self):
        try:
            while True:
                x = self.q.get()
                if x is None:
                    return
                self.pl.stdin.write(x)
                self.pl.stdin.flush()
        except (OSError, ValueError, BrokenPipeError):
            pass

    def write(self, block):
        wide = np.zeros((len(block), self.nout))
        for k, c in enumerate(self.cfg["out_ch"]):
            wide[:, c - 1] = block[:, k]
        try:
            self.q.put_nowait((np.clip(wide, -1, 1) * (2 ** 31 - 1)).astype("<i4").tobytes())
            return True
        except queue.Full:
            self._lost += 1
            return False

    def alive(self):
        return self.rec.poll() is None and self.pl.poll() is None

    def close(self):
        try:
            self.q.put_nowait(None)
        except queue.Full:
            pass
        for p in (self.pl, self.rec):
            _end(p)


class _LivePortaudio(Live):
    def __init__(self, cfg, rate, block):
        super().__init__(cfg, rate, block)
        sd = _pa()
        self.q, self.left, self.on = queue.Queue(maxsize=max(8, int(0.5 * rate / block))), np.zeros((0, len(cfg["out_ch"]))), True

        def call(indata, outdata, frames, _time, status):
            if status:
                self._lost += 1
            self._got(indata[:, [c - 1 for c in cfg["in_ch"]]].astype(np.float64))
            while len(self.left) < frames:
                try:
                    self.left = np.vstack([self.left, self.q.get_nowait()])
                except queue.Empty:
                    break
            outdata[:] = 0
            n = min(frames, len(self.left))
            for k, c in enumerate(cfg["out_ch"]):
                outdata[:n, c - 1] = np.clip(self.left[:n, k], -1, 1)
            self.left = self.left[n:]

        def over():
            self.on = False
        self.stream, _mode = _pa_stream(sd, cfg, rate, 0, call, over)
        try:
            self.stream.start()
        except BaseException:                               # a stream made and not begun still holds the interface
            self.close()
            raise

    def write(self, block):
        try:
            self.q.put_nowait(np.array(block))
            return True
        except queue.Full:
            self._lost += 1
            return False

    def alive(self):
        return self.on

    def close(self):
        self.on = False
        try:
            self.stream.abort()
            self.stream.close()
        except Exception:  # noqa: BLE001   a stream already gone
            pass


class _LiveSim(Live):
    """The loop in numbers, block in, block out, late by its lag; the test may change its parts while it runs (gear.s)."""

    def __init__(self, cfg, rate, block):
        super().__init__(cfg, rate, block)
        import analog_sim
        s = analog_sim.spec()
        if s is None:
            raise GateError("no_device", device=cfg["out"])
        if s.get("busy"):
            raise GateError("in_refused" if s["busy"] == "in" else "out_refused", why="Device or resource busy")
        self.sim, self.gear, self.rng, self.on, self.at = analog_sim, analog_sim.Gear(s, rate), np.random.default_rng(3518), True, 0
        self.lag = int(float(s.get("lag_ms", 60)) * rate / 1000)
        self.waits = np.zeros((self.lag, 2))                # as many frames come back as go out, the sound in them later by the lag, as on a card

    def write(self, block):
        if not self.on or self.gear.s.get("full"):
            self._lost += 1
            return False
        y = self.gear.run(block if block.shape[1] == 2 else np.hstack([block, np.zeros_like(block)]))
        part = float(self.gear.s.get("part") or 0)
        if part:                                            # 64 samples and a part of one later, its state kept between the blocks
            from scipy.signal import lfilter
            k = np.arange(129) - 64 - part
            h = np.sinc(k) * np.i0(9 * np.sqrt(np.clip(1 - (k / 65) ** 2, 0, 1))) / np.i0(9.0)
            y, self.held = lfilter(h / h.sum(), [1.0], y, axis=0, zi=self.held if hasattr(self, "held") else np.zeros((128, y.shape[1])))
        y = y + self.sim.floor(self.gear.s, len(y), self.rate, self.rng, self.at)
        more = int(self.gear.s.pop("more_now", 0))          # the player ran dry: so many frames recorded with nothing sent
        if more:
            self._lost += 1
            y = np.vstack([np.zeros((more, 2)), y])
        late = self.lag + int(self.gear.s.get("late", 0))   # … and more and more where the card's clock is the slower one
        y = np.vstack([self.waits, np.clip(y, -1, 1)])
        y, self.waits = y[:max(0, len(y) - late)], y[max(0, len(y) - late):]
        drop = int(self.gear.s.pop("drop_now", 0))
        if drop:
            self._lost += 1
            y = y[drop:]
        self._got(np.clip(y, -1, 1)[:, : len(self.cfg["in_ch"])])
        return True

    def alive(self):
        return self.on and not self.gear.s.get("gone")

    def close(self):
        self.on = False


def open_live(cfg, rate, block=1024):
    return {"alsa": _LiveAlsa, "pa": _LivePortaudio, "sim": _LiveSim}[kind_of(cfg["out"])](cfg, int(rate), int(block))


def sinc_read(x, pos, half=16, steps=512):
    """x (frames, ch) read at fractional places by a windowed sinc (32 samples, Kaiser), in blocks: the clocks' drift made and undone."""
    k = np.arange(-half + 1, half + 1)
    fr = np.arange(steps + 1) / steps
    u = k[None, :] - fr[:, None]
    w = np.i0(9.0 * np.sqrt(np.clip(1 - (u / half) ** 2, 0, 1))) / np.i0(9.0)
    tab = np.sinc(u) * w
    tab /= tab.sum(axis=1, keepdims=True)
    pad = np.vstack([np.zeros((half, x.shape[1])), x, np.zeros((half + 2, x.shape[1]))])
    out = np.empty((len(pos), x.shape[1]))
    for a in range(0, len(pos), 1 << 17):
        p = np.clip(pos[a:a + (1 << 17)], 0, len(x) - 1)
        i = np.floor(p).astype(np.int64)
        f = (p - i) * steps
        j = np.floor(f).astype(np.int64)
        r = (f - j)[:, None]
        h = tab[j] * (1 - r) + tab[np.minimum(j + 1, steps)] * r
        idx = i[:, None] + k[None, :] + half
        for c in range(x.shape[1]):
            out[a:a + len(p), c] = np.einsum("ij,ij->i", pad[idx, c], h)
    return out


if __name__ == "__main__":
    if sys.argv[1:] == ["devices"]:
        try:
            print(json.dumps({"devices": pa_devices()}, ensure_ascii=False))
        except GateError as e:
            print(json.dumps({"error": str(e), "code": e.code}, ensure_ascii=False))
        except Exception as e:  # noqa: BLE001   PortAudio could not start: said, not an empty list
            print(json.dumps({"error": str(e)[:300], "code": "failed"}, ensure_ascii=False))
    else:
        sys.exit(__doc__)
