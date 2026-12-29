#!/usr/bin/env python3
"""HERESY 3529: an hour of an AMD card (or any other Vulkan GPU) for the Studio, measured by whoever has one.

    Windows   double-click tools\\amd-hour.cmd in the Studio's folder
    Linux     python3 tools/amd-hour.py            in the Studio's folder, after ./build.sh --vulkan

It sings a few pieces of one song that comes with it on the Studio's Vulkan engine, changing one switch at a time (HERESY 3540: Engine → GPUs
→ «AMD: new paths» is all of them at once, and off unless turned on; here each is tried by itself, whatever the page's choice is), and writes ONE plain text
file, amd-hour/amd-hour-report.txt. Nothing is sent anywhere: read the file, then attach it to
https://github.com/igrbible/Ruach_Studio/issues/19 if you like. It holds the card, its driver, the system's version, the processor's name and
memory, times and distances in dB; not your name, the computer's name, your folders, your songs or your lyrics (they are never opened).

    --quick        the first half only (9 minutes in all on an RX 7900 XTX, an hour on a slow card: less than half of that)
    --device NAME  another GPU of several: Vulkan1 (by itself it takes an AMD card before another maker's)
    --model FILE, --bf16 FILE, --vae FILE     instead of the ones it finds in models/
    --engine DIR   instead of engine\\vulkan (Windows) or build/build-vulkan (Linux)
    --tiny         songs of 2 and 3 seconds and two steps: tries this script itself, measures nothing
Ctrl-C stops it at any moment: what was measured by then is in the file. It uses only Python's own library, changes no setting and no file of
the Studio, and keeps its sound files in amd-hour/ (delete the folder when done).
"""
import argparse
import array
import glob
import json
import math
import os
import platform
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
WIN = os.name == "nt"
EXE = ".exe" if WIN else ""
OUT = ROOT / "amd-hour"
REPORT = OUT / "amd-hour-report.txt"
FPS = 25                                        # semantic tokens a second
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
SWITCHES = ("YUE2_AMD_NEW", "YUE2_NAR_KV_PAD", "GGML_VK_AMD_WAVE32", "GGML_VK_AMD_LARGE_TILE", "YUE2CPP_FP16_MATMUL", "YUE2_FP16_SUM16", "GGML_VK_PREC_F32_ON_CPU",
            "GGML_VK_PERF_LOGGER", "GGML_VK_PERF_LOGGER_FREQUENCY", "YUE2_GGML_DEBUG", "GGML_BACKEND")


# ── the report: every line goes through scrub(), and the file is whole after every line

def private_words():
    words = [(str(ROOT), "<Studio>"), (str(ROOT).replace("\\", "/"), "<Studio>"), (os.path.realpath(ROOT), "<Studio>")]
    home = os.path.expanduser("~")
    words += [(home, "<home>"), (home.replace("\\", "/"), "<home>")]
    for name, stands in ((os.environ.get("USERNAME") or os.environ.get("USER") or os.path.basename(home), "<user>"),
                         (os.environ.get("COMPUTERNAME") or socket.gethostname(), "<computer>")):
        if name and len(name) > 2 and name.lower() not in ("root", "user", "amd", "radeon", "vulkan", "linux", "windows"):
            words.append((name, stands))
    return [(w, s) for w, s in words if len(w) > 2]


WORDS = private_words()


def scrub(text):
    for w, stands in WORDS:
        text = re.sub(re.escape(w), lambda m, s=stands: s, text, flags=re.I)
    text = re.sub(r"(?i)([a-z]:[\\/]users[\\/])[^\\/\n]+", r"\1<user>", text)      # a Windows name may have spaces
    return re.sub(r"(/home/|/Users/)[^/\s]+", r"\1<user>", text)


def say(text="", screen=True):
    line = scrub(str(text))
    with open(REPORT, "a", encoding="utf-8") as f:
        f.write(line + "\n")
    if screen:
        print(line, flush=True)


# ── what the machine is

def run_text(cmd, timeout=60):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, encoding="utf-8", errors="replace", creationflags=NO_WINDOW)
        return (r.stdout or "") + (r.stderr or "")
    except (OSError, subprocess.SubprocessError):
        return ""


def machine():
    say("── the machine")
    say(f"system      {platform.system()} {platform.release()} {platform.version() if WIN else ''} · Python {platform.python_version()}")
    if WIN:
        ps = ("[Console]::OutputEncoding=[Text.Encoding]::UTF8; "      # HERESY 3559: else the «·» came in the console's own page
              "$o=Get-CimInstance Win32_OperatingSystem; 'windows     '+$o.Caption+' '+$o.Version; "
              "$c=Get-CimInstance Win32_Processor | Select-Object -First 1; 'processor   '+$c.Name.Trim(); "
              "'memory      '+[math]::Round($o.TotalVisibleMemorySize/1MB)+' GB'; "
              "Get-CimInstance Win32_VideoController | ForEach-Object { 'video       '+$_.Name+' · driver '+$_.DriverVersion }")
        for line in run_text(["powershell", "-NoProfile", "-Command", ps]).splitlines():
            if re.match(r"(windows|processor|memory|video) ", line):
                say(line.rstrip())
    else:
        try:
            say("linux       " + re.search(r'PRETTY_NAME="?([^"\n]+)', Path("/etc/os-release").read_text(encoding="utf-8")).group(1))
            say("processor   " + re.search(r"model name\s*:\s*(.+)", Path("/proc/cpuinfo").read_text(encoding="utf-8")).group(1))
            say("memory      %.0f GB" % (int(re.search(r"MemTotal:\s*(\d+)", Path("/proc/meminfo").read_text(encoding="utf-8")).group(1)) / 1048576))
        except (OSError, AttributeError):
            pass
        for card in sorted(glob.glob("/sys/class/drm/card[0-9]*/device/vendor")):
            d = Path(card).parent
            if read(d / "vendor") == "0x1002":
                say(f"amdgpu      device {read(d / 'device')} · VRAM {gb(read(d / 'mem_info_vram_total'))} · in the processor's sight "
                    f"{gb(read(d / 'mem_info_vis_vram_total'))} · link {read(d / 'current_link_speed')} x{read(d / 'current_link_width')}")
    keep = re.compile(r"^\s*(GPU\d+:|apiVersion|driverVersion|vendorID|deviceID|deviceType|deviceName|driverID|driverName|driverInfo)\b")
    info = [ln.strip() for ln in run_text(["vulkaninfo", "--summary"]).splitlines() if keep.match(ln)]   # no UUID is kept: it names one card of all
    say("vulkaninfo  " + ("not on this machine" if not info else ""))
    for ln in info:
        say("            " + re.sub(r"\s+", " ", ln))


def read(path):
    try:
        return Path(path).read_text(encoding="utf-8").strip()
    except OSError:
        return "?"


def gb(text):
    return f"{int(text) / 2**30:.1f} GB" if str(text).isdigit() else "?"


class Watch(threading.Thread):
    """Linux, amdgpu: the card's highest memory and power while a song is sung, from the driver's own files. Elsewhere it says nothing."""

    def __init__(self):
        super().__init__(daemon=True)
        self.cards = [Path(v).parent for v in glob.glob("/sys/class/drm/card[0-9]*/device/vendor") if read(v) == "0x1002"]
        self.vram, self.watts, self.busy, self.stop = 0, 0.0, 0, threading.Event()

    def run(self):
        while self.cards and not self.stop.wait(0.5):
            for d in self.cards:
                v = read(d / "mem_info_vram_used")
                self.vram = max(self.vram, int(v) if v.isdigit() else 0)
                b = read(d / "gpu_busy_percent")
                self.busy = max(self.busy, int(b) if b.isdigit() else 0)
                for p in glob.glob(str(d / "hwmon/hwmon*/power1_average")) + glob.glob(str(d / "hwmon/hwmon*/power1_input")):
                    w = read(p)
                    self.watts = max(self.watts, int(w) / 1e6 if w.isdigit() else 0)

    def words(self):
        return f"card's memory at most {self.vram / 2**30:.1f} GB, {self.watts:.0f} W, busy {self.busy} %" if self.vram else ""


# ── a song sung, and its numbers

class Song:
    def __init__(self, name):
        self.name, self.ok, self.why, self.log = name, False, "", ""
        self.call = self.sound = self.decode = self.total = self.ar = self.audio = None
        self.latent = self.wav = None


def floats(path, wav=False):
    data = Path(path).read_bytes()
    if wav:                                     # a WAV of 32-bit floats: the samples of its data chunk
        at = 12
        while at + 8 <= len(data):
            size = int.from_bytes(data[at + 4:at + 8], "little")
            if data[at:at + 4] == b"data":
                data = data[at + 8:at + 8 + size]
                break
            at += 8 + size + (size & 1)
        else:
            return array.array("f")
    a = array.array("f")
    a.frombytes(data[:len(data) // 4 * 4])
    return a


def snr(ref, other):
    """How far another rendering is from the first, in dB: the more the nearer. None when they cannot be compared."""
    if not ref or not other or len(ref) != len(other):
        return None
    err = sum((x - y) * (x - y) for x, y in zip(ref, other))
    return math.inf if err == 0 else 10 * math.log10(sum(x * x for x in ref) / err) if err == err else None


def db(v):
    return "–" if v is None else "the same to the bit" if v == math.inf else f"{v:.1f} dB"


class Stop(Exception):
    pass


def sing(o, name, model, seconds, steps, switches=None, budget=900, solver="multistep", tokens=True, keep_wav=False, sound_only=False):
    """One run of yue-synth. Everything it prints is read here; only its times and its warnings go into the report."""
    s = Song(name)
    n = max(1, int(seconds * FPS))
    req = {k: v for k, v in o.song.items() if k != "semantic_tokens"}
    req.update(steps=steps, solver=solver, seed=19, lm_seed=19, output_format="wav32")
    if tokens:
        t = o.song["semantic_tokens"].split(",")
        req["semantic_tokens"] = ",".join((t * (n // len(t) + 1))[:n])      # the song's own tokens, begun again when they end
    else:                                       # nothing given but words: the model writes the score and the music, as the page has it do
        req.pop("abc", None)
        req.update(duration=seconds, lyrics="\n\n".join([req["lyrics"]] * (1 if o.tiny else 3)), cot="off" if o.tiny else "full")
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    rq, wav, lat = OUT / "request.json", OUT / f"{slug}.wav", OUT / f"{slug}.latent"
    rq.write_text(json.dumps(req), encoding="utf-8")
    env = {k: v for k, v in os.environ.items() if k not in SWITCHES}
    env.update(switches or {})
    cmd = [str(o.synth), "--device", o.device, "--model", str(model), "--vae", str(o.vae), "--request", str(rq), "--out", str(wav), "--latent", str(lat)]
    print(f"   … {name}", end="", flush=True)
    watch, began = Watch(), time.time()
    watch.start()
    lines = []
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env, cwd=str(OUT), creationflags=NO_WINDOW)
    killer = threading.Timer(budget, p.kill)
    killer.start()
    try:
        for raw in p.stdout:
            lines.append(raw.decode("utf-8", "replace").rstrip())
            if re.match(r"\[NAR\] Step \d+/", lines[-1]):
                print(".", end="", flush=True)
        rc = p.wait()
    except BaseException:
        p.kill()
        raise
    finally:
        timed_out = not killer.is_alive()
        killer.cancel()
        watch.stop.set()
        print(flush=True)
    s.total, s.log = time.time() - began, "\n".join(lines)

    def num(pattern, cast=float):
        m = re.findall(pattern, s.log)
        return cast(m[-1]) if m else None

    calls, ms = num(r"\[NAR\] Solved: .*?(\d+) network calls"), num(r"\[NAR\] Solved: .*?network calls\), (\d+) ms")
    steps_ms = [float(x) for x in re.findall(r"\[NAR\] Step \d+/\d+, (\d+) ms", s.log)]
    if calls and ms:
        s.sound = ms / 1000
        rest = steps_ms[1:] or steps_ms                 # the first step also compiles shaders and settles the memory
        s.call = sorted(rest)[len(rest) // 2] / 1000 * len(steps_ms) / calls
    s.decode = num(r"\[VAE\] (?:Tiled decode done|Decoded): .*?, (\d+) ms")
    s.decode = s.decode / 1000 if s.decode else None
    s.ar = [(m[0], int(m[1]), float(m[2])) for m in re.findall(r"\[AR\] ([^\n:]+): (\d+) tokens over \d+ songs, \d+ steps, [\d.]+ s \(([\d.]+) ms/step\)", s.log)]
    s.audio = num(r"\[Synth\] Done: ([\d.]+) s of audio")
    bad = [ln for ln in lines if re.search(r"FATAL|WARNING: the self-test|DeviceLost|device lost|OutOfDeviceMemory|Out of GPU memory|terminate called|^\s*what\(\):|failed\.", ln)]
    if rc == 0 and wav.is_file() and lat.is_file():
        s.latent, pcm = floats(lat), floats(wav, wav=True)
        if any(not math.isfinite(x) for x in s.latent) or any(not math.isfinite(x) for x in pcm):
            s.why = "the sound has numbers that are not numbers (NaN)"
        elif not pcm or max(map(abs, pcm)) < 1e-4:
            s.why = "the song is silent"
        else:
            s.ok, s.wav = True, wav
    else:
        s.why = f"stopped after {budget} s, still singing" if timed_out else f"the engine ended with {rc}"
    bits = [f"{s.total:.0f} s in all"]
    if s.call:
        bits += [f"sound {s.sound:.1f} s, {s.call:.3f} s a step of the network"]
    if s.decode:
        bits += [f"decoder {s.decode:.1f} s"]
    bits += [f"{w.strip()}: {n} tokens, {t:.1f} ms each" for w, n, t in s.ar]
    pad = num(r"key pad (\d+)", int)
    bits += [f"key pad {pad}" if pad is not None else "", "FP16 in place of BF16" if "FP16 matmul enabled" in s.log else "", watch.words()]
    say(f"{name:40} " + " · ".join(b for b in bits if b), screen=False)
    print("     " + " · ".join(b for b in bits if b))
    if sound_only and s.call:                   # ggml's clock may stop the engine at the decoder, after what is asked here
        s.why, bad = "", []
    if s.why:
        say(f"{'':40} ✗ {s.why}")
    for ln in bad[:6]:
        say(f"{'':40}   {ln[:300]}")
    for f in (lat, OUT / f"{slug}.json", rq):
        f.unlink(missing_ok=True)
    if not keep_wav:
        wav.unlink(missing_ok=True)
    if re.search(r"DeviceLost|device lost|WARNING: the self-test", s.log):
        raise Stop("the card stopped answering or failed its self-test; the report is worth just as much")
    return s


def against(ref, other, what):
    if ref.ok and other.ok:
        line = f"{'':40} {what}: "
        if ref.call and other.call:
            line += f"{(ref.call / other.call - 1) * 100:+.0f} % speed, "
        say(line + f"sound {db(snr(ref.latent, other.latent))} from it")


# ── what it finds

def find(o):
    base = Path(o.engine).resolve() if o.engine else ROOT / ("engine/vulkan" if WIN else "build/build-vulkan")
    o.synth = base / f"yue-synth{EXE}"
    if not o.synth.is_file():
        hint = "this package has no engine\\vulkan" if WIN else ("run ./build.sh --vulkan first (an engine built before 2.2.3 has no yue-synth: "
               "cmake --build build/build-vulkan --target yue-synth)")
        sys.exit(f"No Vulkan engine at {o.synth}: {hint}.")
    sys.path.insert(0, str(ROOT / "lab"))
    import paths                                            # the Studio's one list of places
    weights = ROOT / paths.MODELS
    every = sorted({Path(os.path.realpath(p)) for p in glob.glob(str(weights / "**" / "YuE2*.gguf"), recursive=True)})
    gguf = [p for p in every if not re.search(r"(?i)vae|private|tokenizer", str(p.relative_to(ROOT) if p.is_relative_to(ROOT) else p.name))]
    public = [p for p in gguf if re.match(r"YuE2-3B|YuE2-RS-FTW-4\.6B", p.name)]       # only models everybody can have: a model of your own is not touched

    def best(pattern):
        c = [p for p in public if re.search(pattern, p.name)]
        return max(c, key=lambda p: ("4.6B" in p.name, "v2" in p.name, p.stat().st_size)) if c else None
    o.main = Path(o.model).resolve() if o.model else best(r"Q8_0") or best(r"Q6_K") or best(r"Q5_K_M") or best(r"BF16")
    o.b16 = Path(o.bf16).resolve() if o.bf16 else best(r"BF16")
    names = [f"YuE2-VAE-RS-x3_{v}-F32.gguf" for v in ("v3.2", "v3.1", "v3", "v2", "v1")] + ["YuE2-Vae-F32.gguf"]      # the Studio's released decoders
    vaes = [p for n in names for p in glob.glob(str(weights / "**" / n), recursive=True)]
    o.vae = Path(o.vae).resolve() if o.vae else Path(vaes[0]) if vaes else None
    if not o.main or not o.vae:
        sys.exit("No model of the Studio's in models/: finish the first install (the start fetches the models a song needs), then run this again.")


def studio_runs():
    for port in {int(os.environ.get("YUE2CPP_PORT", "7777") or 7777), 7777}:
        with socket.socket() as c:
            c.settimeout(0.5)
            if c.connect_ex(("127.0.0.1", port)) == 0:
                return True
    return False


def device_lines(o):
    env = {k: v for k, v in os.environ.items() if k not in SWITCHES}
    env["YUE2_GGML_DEBUG"] = "1"
    try:
        r = subprocess.run([str(o.synth), "--model", "probe", "--vae", "probe", "--device", "RuachProbe"], capture_output=True, text=True, timeout=180,
                           env=env, encoding="utf-8", errors="replace", creationflags=NO_WINDOW)
    except (OSError, subprocess.SubprocessError) as e:
        sys.exit(f"The Vulkan engine does not start: {e}")
    text = (r.stdout or "") + (r.stderr or "")
    say("engine      " + (re.search(r"yue2\.cpp (\S+)", text) or [None, "?"])[1] + f" · Studio {read(ROOT / 'VERSION')}")
    for ln in text.splitlines():
        if re.match(r"ggml_vulkan: \d+ = ", ln):
            say("            " + ln)
    names = re.findall(r"Available:([^\n]*)", text)
    o.cards = {f"Vulkan{n}": card for n, card in re.findall(r"^ggml_vulkan: (\d+) = ([^\n]+)", text, re.M)}
    return names[-1].split() if names else []


def which(o, vulkan):
    """The GPU to measure when there are several: an AMD card before another maker's, a card with its own memory before one inside the processor;
    then the engine's own order."""
    amd = lambda n: bool(re.search("AMD|Radeon", o.cards.get(n, "").split(" | ")[0]))  # noqa: E731  as the engine's backend_is_amd_vulkan
    return min(vulkan, key=lambda n: (not amd(n), "uma: 1" in o.cards.get(n, ""), vulkan.index(n)), default=None)


def hour(o):
    t0 = time.time()
    left = lambda minutes: time.time() - t0 < minutes * 60  # noqa: E731
    short, long_, small = (2, 3, 2) if o.tiny else (40, 160, 8)
    B = 3600 if o.tiny else 900

    say(f"\n── 1. the same {short} seconds twice (the first run also compiles the driver's shaders)")
    first = sing(o, "short, first", o.main, short, small, budget=max(B, 1800))
    again = sing(o, "short, again", o.main, short, small, budget=B, keep_wav=True)
    if not again.ok:
        raise Stop("the plain song did not come out, so there is nothing to compare with")
    against(first, again, "again, against the first")
    load = [ln for ln in again.log.splitlines() if ln.startswith("[Load] Vulkan")]
    say("            " + (load[0] if load else "the engine said no line about the card (an engine older than 2.2.3)"))

    # the long song sized to the card: a step on 160 s takes some 8 to 12 times one on 40 s
    steps, call = 2 if o.tiny else 16, (again.call or 1) * (1 if o.tiny else 10)
    while steps > 4 and call * steps > 150:
        steps //= 2
    if call * steps > 420 and not o.tiny:
        long_, steps = 80, 4
    say(f"\n── 2. {long_} seconds of the same music, {steps} steps, one switch at a time ({o.main.name})")
    base = sing(o, "the switch off, as before 2.2.3", o.main, long_, steps, budget=B)
    tile = ("the large tile", {"GGML_VK_AMD_LARGE_TILE": "1"}) if WIN else ("the medium tile (RADV has the large)", {"GGML_VK_AMD_LARGE_TILE": "0"})
    rows = [("keys padded to 64", {"YUE2_NAR_KV_PAD": "64"}), ("keys padded to 256", {"YUE2_NAR_KV_PAD": "256"}), ("wave32", {"GGML_VK_AMD_WAVE32": "1"}), tile,
            ("the switch on, all its paths", {"YUE2_AMD_NEW": "1"})]
    for name, sw in rows:
        against(base, sing(o, name, o.main, long_, steps, sw, budget=B), "against the switch off")
    against(base, sing(o, "the switch off, once more", o.main, long_, steps, budget=B), "against the first (warmth and noise)")

    say("\n── 3. the decoder: on the card, and its products on the processor as before 2.2.2")
    old = sing(o, "decoder's products on the processor", o.main, short, small, {"GGML_VK_PREC_F32_ON_CPU": "1"}, budget=B, keep_wav=True)
    if old.ok:
        say(f"{'':40} the card's sound {db(snr(floats(old.wav, True), floats(again.wav, True)))} from the processor's (100 dB is as near as it gets)")
        old.wav.unlink(missing_ok=True)

    if o.quick:
        return
    say("\n── 4. a BF16 model, its products as FP16 and as BF16")
    if o.b16 and left(45):
        c = sing(o, "BF16 products, the switch off", o.b16, long_, steps, budget=B)
        for name, sw in (("FP16 products, FP32 sums", {"YUE2CPP_FP16_MATMUL": "1", "YUE2_FP16_SUM16": "0"}),
                         ("FP16 products, FP16 sums", {"YUE2CPP_FP16_MATMUL": "1", "YUE2_FP16_SUM16": "1"}), ("BF16, the switch on", {"YUE2_AMD_NEW": "1"})):
            against(c, sing(o, name, o.b16, long_, steps, sw, budget=B), "against BF16 products")
    else:
        say("skipped: " + ("the hour is nearly over" if o.b16 else "no BF16 model in models/ (Engine → Models has one)"))

    say("\n── 5. where a step's time goes (ggml's own clock; milliseconds of two steps, the ten largest)")
    for name, sw in (("the switch off, two steps timed", {}), ("the switch on, two steps timed", {"YUE2_AMD_NEW": "1"})):
        p = sing(o, name, o.main, long_, 2, dict(sw, GGML_VK_PERF_LOGGER="1"), budget=B, sound_only=True)
        sums = {}
        for m in re.finditer(r"^(\S.*?): (\d+) x ([\d.e+]+) us(?: = ([\d.e+]+) us)?", p.log[p.log.find("[NAR] Graph"):p.log.find("[NAR] Solved")], re.M):
            sums[m[1]] = sums.get(m[1], 0) + (float(m[4]) if m[4] else int(m[2]) * float(m[3]))
        for op, us in sorted(sums.items(), key=lambda x: -x[1])[:10]:
            say(f"            {us / 1000:9.1f}  {op[:150]}")

    if left(55) or o.tiny:
        long_song = 1 if o.tiny else 300
        say(f"\n── 6. a whole song, at most {long_song} seconds: the score and the music written by the model, 48 steps, the decoder")
        for name, sw in (("whole song, the switch on", {"YUE2_AMD_NEW": "1"}), ("whole song, the switch off", {})):
            if not sw and not left(48) and not o.tiny:
                break
            w = sing(o, name, o.main, long_song, 2 if o.tiny else 48, sw, budget=3600 if o.tiny else 1500, tokens=False, keep_wav=True)
            if w.ok and w.audio:
                say(f"{'':40} {w.audio:.0f} s of music in {w.total:.0f} s: {w.audio / w.total:.2f} times real time")


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for f in ("--quick", "--tiny", "--yes"):
        a.add_argument(f, action="store_true")
    for f in ("--device", "--model", "--bf16", "--vae", "--engine"):
        a.add_argument(f)
    o = a.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    find(o)
    o.song = json.loads((HERE / "amd-hour-song.json").read_text(encoding="utf-8"))
    print("Ruach Studio: an hour of a graphics card.\n\nIt sings a few short pieces on the Studio's Vulkan engine and writes one text file with the times.\n"
          "Nothing is sent anywhere. Please close games, browsers with video, and quit the Studio itself (its icon beside the clock, Quit;\n"
          "on Linux stop start.sh). The card will be busy and warm: a fast one for about " + ("5 minutes" if o.quick else "10 minutes") + ", a slow one for up to " + ("25" if o.quick else "60") + ". Ctrl-C stops it at any moment.\n")
    if studio_runs():
        print("The Studio is still running, and its model lies in the card's memory: quit it first for true numbers.\n")
    if not o.yes:
        try:
            input("Press Enter to begin … ")
        except EOFError:
            pass
    if shutil.disk_usage(ROOT).free < 2 * 2**30:
        sys.exit("Less than 2 GB free on this disk: the sound files need a little room.")
    OUT.mkdir(exist_ok=True)
    REPORT.write_text("", encoding="utf-8")
    say("Ruach Studio, an hour of a graphics card · " + time.strftime("%Y-%m-%d"))
    say("Read this before you send it: it should hold nothing private. To send it, attach it to github.com/igrbible/Ruach_Studio/issues/19\n")
    machine()
    names = device_lines(o)
    vulkan = [n for n in names if n.startswith("Vulkan")]
    if not o.device:
        o.device = which(o, vulkan)
    if o.device not in names:
        say("✗ the engine sees no Vulkan GPU" + (f" called {o.device}" if o.device else "") + ": a newer driver, or --device with one of: " + " ".join(names))
        return 1
    say(f"sings on    {o.device} · {o.main.name} · {o.vae.name}")
    began, code = time.time(), 0
    try:
        hour(o)
    except Stop as e:
        say(f"\n✗ stopped here: {e}")
        code = 1
    except KeyboardInterrupt:
        say("\nstopped by hand")
    say(f"\nended after {(time.time() - began) / 60:.0f} minutes")
    print(f"\nThe report: {REPORT}\nRead it, and if you like, attach it to https://github.com/igrbible/Ruach_Studio/issues/19 . Thank you!\n"
          f"The sound files beside it are yours to listen to or to delete.")
    return code


if __name__ == "__main__":
    sys.exit(main())
