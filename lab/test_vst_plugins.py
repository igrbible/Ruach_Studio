"""DAW Ф4 · 06, stage A (2.2.0, In the Making): plugins of others, offline, as the Refiner's step «Plugin (VST3, LV2)». On the processor, nothing
fetched. Dark: /plugins lists the step only to a page that asks (next=1). The audit (vst_audit.py) reads a bundle without running it and fails what
must never load (a file for another processor, unreadable symbols, a link out of the bundle, ptrace); the quarantine's committed report
(heresy/MISC/claude-vst/audit.json) is what the audit says today. The sandbox (vst_sandbox.py): inside it a socket to the internet, a connect to a
local socket, a datagram to one and a name lookup all fail, for a program it starts too; a pipe between its own threads works. A name not under the
places the Studio looks in is refused. With the quarantine's audited bundles here (heresy/MISC/claude-vst/quarantine/x, unpacked by audit.sh): ZL
Equalizer 2 (VST3, pedalboard in the sandbox) with Band 1 at 180 Hz −2.5 dB measures −2.5 ± 0.3 dB at 180 Hz on a 10 s stem, its length kept; its raw
state set and read back byte for byte; a plugin that crashes (SIGSEGV, the worker's own self-test) is said in words and the lab lives; LSP's
Parametric Equalizer x8 Stereo (LV2, ffmpeg's lv2 filter in the sandbox) measures the same; a JUCE LV2 says it has no ports to set; a bundle gone
is refused in words; CLAP is listed, not hosted. Then the step as a script and as a link of the DAW's chain on a lane (3122, POST /daw/insert): the
lane's one new version, measured the same. A crash is written down, in the test's own state (never the Studio's): listed as crashed,
refused in words, by the step too, until it is audited anew.
    .venv/bin/python lab/test_vst_plugins.py"""
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

os.environ["CUDA_VISIBLE_DEVICES"] = ""
HERE = Path(__file__).resolve().parent
KIT = HERE.parent
Q = KIT / "heresy" / "MISC" / "claude-vst" / "quarantine" / "x"
ZL = Q / "zl-eq" / "VST3"
LSP = Q / "lsp" / "lsp-plugins-1.2.35-Linux-x86_64" / "LV2"
ZLLV2 = Q / "zl-eq" / "LV2"
DF = Q / "dragonfly" / "dragonfly-reverb-3.2.10"
LSPC = Q / "lsp" / "lsp-plugins-1.2.35-Linux-x86_64" / "CLAP"           # HERESY 3266: LSP's CLAP bundle, for the Studio's own CLAP host
os.environ["RUACH_AUDIO_PLUGINS"] = os.pathsep.join(str(p) for p in (ZL, LSP, ZLLV2, DF, LSPC))
sys.path.insert(0, str(HERE))
import plugins as plugin_kit  # noqa: E402
import vst_audit  # noqa: E402
import vst_host  # noqa: E402
import vst_sandbox  # noqa: E402

bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:500] + ")"), flush=True)
    if not ok:
        bad.append(what)


def skip(what):
    print("  --    " + what, flush=True)


SR = 48000
TMP = Path(tempfile.mkdtemp(prefix="vst-test-"))
# its own state, never the Studio's: the crash records in TMP/state (the step's processes inherit it), a kit of its own with an empty user/audio-plugins
os.environ[vst_host.STATE_ENV] = str(TMP / "state")
TK = TMP / "kit"
(TK / "user" / "audio-plugins").mkdir(parents=True)
if (KIT / ".venv").exists():
    os.symlink(KIT / ".venv", TK / ".venv")
(TK / "build").mkdir()                                   # HERESY 3266: the Studio's CLAP host as built, the kit's own build/ holding nothing else
if (KIT / "build" / "build-clap-host").exists():
    os.symlink(KIT / "build" / "build-clap-host", TK / "build" / "build-clap-host")
REAL_REC = KIT / "user" / vst_host.CRASHED
REAL_WAS = REAL_REC.read_bytes() if REAL_REC.exists() else None


def gain_at(a, b, f):
    fa, pa = signal.welch(a[:, 0], SR, nperseg=1 << 15)
    _, pb = signal.welch(b[:, 0], SR, nperseg=1 << 15)
    m = (fa > f - 3) & (fa < f + 3)
    return 10 * np.log10(np.sum(pb[m]) / np.sum(pa[m]))


# ── dark until 2.2.0 ─────────────────────────────────────────────────────────────────────────────────────────────────
plugs = plugin_kit.load_all(HERE / "no-such-user-plugins", HERE / "builtin_steps")[0]
dark = [s["id"] for p in plugin_kit.public(plugs) for s in p["steps"]]
lit = {s["id"]: s for p in plugin_kit.public(plugs, True) for s in p["steps"]}
run = {s["id"]: s for p in plugs for s in p["steps"]}
check("dark: /plugins lists no plugin step to a page that does not ask; asked (next=1), a step on a file with its plugin and its knobs",
      "vst" not in dark and lit.get("vst", {}).get("input") == "file" and [p["key"] for p in lit["vst"]["params"]] == ["plugin", "state"]
      and run["vst"]["next"] is True, (dark, list(lit)))

# ── the audit: read, never run ───────────────────────────────────────────────────────────────────────────────────────
fake = TMP / "fakes"
b1 = fake / "Garbage.vst3" / "Contents" / "x86_64-linux"
b1.mkdir(parents=True)
(b1 / "Garbage.so").write_bytes(b"\x7fELF\x02\x01\x01" + b"\0" * 57)
r = vst_audit.audit(fake / "Garbage.vst3")
check("a shared object whose symbols cannot be read fails, said", not r["ok"] and "cannot be read" in r["why"], r)
b2 = fake / "Thirty.vst3" / "Contents" / "x86_64-linux"
b2.mkdir(parents=True)
(b2 / "Thirty.so").write_bytes(b"\x7fELF\x01\x01\x01" + b"\0" * 57)
r = vst_audit.audit(fake / "Thirty.vst3")
check("a 32-bit shared object fails, said", not r["ok"] and "64-bit" in r["why"], r)
b3 = fake / "Leaky.lv2"
b3.mkdir(parents=True)
(b3 / "manifest.ttl").write_text("", encoding="utf-8")
os.symlink("/usr/lib/x86_64-linux-gnu/libc.so.6", b3 / "leaky.so")
r = vst_audit.audit(b3)
check("a link pointing out of the bundle fails, said", not r["ok"] and "points out of the bundle" in r["why"], r)
b4 = fake / "Empty.vst3"
b4.mkdir()
r = vst_audit.audit(b4)
check("a bundle with no shared object fails, said", not r["ok"] and "no shared object" in r["why"], r)
pt = fake / "Tracer.vst3" / "Contents" / "x86_64-linux"
pt.mkdir(parents=True)
made = False
if shutil.which("gcc"):
    (TMP / "t.c").write_text("#include <sys/ptrace.h>\nlong f(void){return ptrace(PTRACE_TRACEME,0,0,0);}\n", encoding="utf-8")
    made = subprocess.run(["gcc", "-shared", "-fPIC", "-o", str(pt / "Tracer.so"), str(TMP / "t.c")], capture_output=True).returncode == 0
if made:
    r = vst_audit.audit(fake / "Tracer.vst3")
    check("a shared object that asks for ptrace fails, said, and is never loaded", not r["ok"] and "ptrace" in r["why"], r)
else:
    skip("no gcc here: the ptrace bundle was not made")
r = vst_audit.audit(Path("/no/such/thing.vst3"))
check("a bundle that is not there fails, said", not r["ok"] and r["why"] == "not there", r)

rep = KIT / "heresy" / "MISC" / "claude-vst" / "audit.json"
if Q.is_dir() and rep.is_file():
    committed = {x["bundle"]: x["ok"] for x in json.load(open(rep, encoding="utf-8"))}
    today = {str(b.relative_to(Q)): vst_audit.audit(b)["ok"] for b in vst_audit.bundles(Q, depth=6)}
    check(f"the quarantine's committed report is what the audit says today ({len(today)} bundles, {sum(today.values())} pass)",
          committed == today and len(today) == 31, (len(committed), len(today), {k for k in today if committed.get(k) != today[k]}))
else:
    skip("the quarantine is not unpacked here (heresy/MISC/claude-vst/audit.sh): its report not compared")

# ── the sandbox ──────────────────────────────────────────────────────────────────────────────────────────────────────
if vst_sandbox.supported():
    skip("no sandbox on this machine: " + vst_sandbox.supported())
else:
    p = subprocess.run([sys.executable, "-s", str(HERE / "vst_sandbox.py"), "probe"], capture_output=True, text=True, timeout=60)
    inside = json.loads(p.stdout.strip().splitlines()[-1])
    check("inside the sandbox: a socket to the internet, an IPv6 socket, a connect to a local socket and a datagram to one all fail (EACCES)",
          inside["inet_connect"] == "EACCES" and inside["inet6_socket"] == "EACCES" and inside["unix_connect"] == "EACCES" and inside["unix_sendto"] == "EACCES", inside)
    check("  a name lookup fails, a pipe between its own threads works, the filter is in place for good (seccomp 2, no_new_privs)",
          inside["dns"] != "ok" and inside["socketpair"] == "ok" and inside["state"].get("seccomp") == 2 and inside["state"].get("no_new_privs") == 1, inside)
    p = subprocess.run([sys.executable, "-s", str(HERE / "vst_sandbox.py"), "probe", "--outside"], capture_output=True, text=True, timeout=60)
    outside = json.loads(p.stdout.strip().splitlines()[-1])
    check("  outside it the same process is free (no filter; the connect not refused by one)", outside["state"].get("seccomp") == 0 and outside["inet_connect"] != "EACCES", outside)
    p = subprocess.run([sys.executable, "-s", str(HERE / "vst_sandbox.py"), "exec", "--", sys.executable, "-c",
                        "import socket\ntry:\n socket.create_connection(('1.1.1.1', 443), timeout=3); print('CONNECTED')\nexcept OSError as e: print('refused', e.errno)"],
                       capture_output=True, text=True, timeout=60)
    check("  a program the plugin starts inherits it: its connect fails too", p.stdout.strip().startswith("refused 13"), p.stdout + p.stderr)

# ── names: only under the places ─────────────────────────────────────────────────────────────────────────────────────
for nm, word in (("", "no plugin chosen"), ("/etc/passwd.vst3", "not under a folder"), (str(ZL) + "/../../zl-comp/VST3/ZL Compressor.vst3", "not a plugin's name"),
                 ("user/audio-plugins/x.txt", "not a .vst3")):
    try:
        vst_host.resolve(nm)
        check(f"the name {nm!r} refused", False, "resolved")
    except ValueError as e:
        check(f"the name {nm!r} refused in words: {e}", word in str(e), e)

# ── VST3 through pedalboard, in the sandbox ─────────────────────────────────────────────────────────────────────────
rng = np.random.default_rng(7)
x = (rng.standard_normal((SR * 10, 2)) * 0.1).astype(np.float32)
src = TMP / "stem.flac"
sf.write(str(src), x, SR, subtype="PCM_24")
BAND = {"filter_status0_filter_status": "On", "filter_type0_filter_type": "Peak", "freq0_freq": 180, "gain0_gain": -2.5, "q0_q": 0.9}
zl = vst_host._shown(ZL / "ZL Equalizer 2.vst3")
if not (ZL / "ZL Equalizer 2.vst3").is_dir():
    skip("ZL Equalizer 2 is not in the quarantine here: the VST3 measure not taken")
elif vst_host.hosted("vst3"):
    skip("VST3 not hosted here: " + vst_host.hosted("vst3"))
else:
    lst = {p["id"]: p for p in vst_host.listing(TK)["plugins"]}
    check("the listing names it by its place, audited and hosted", lst.get(zl, {}).get("ok") is True and lst[zl]["hosted"] and lst[zl]["format"] == "vst3", lst.get(zl))
    t0 = time.time()
    inf = vst_host.info(zl)
    keys = {p["key"]: p for p in inf["params"]}
    check(f"its knobs read in the sandbox ({len(inf['params'])}, {time.time() - t0:.1f} s): Band 1's frequency in Hz within its bounds, its type a choice, a switch",
          keys.get("freq0_freq", {}).get("kind") == "float" and keys["freq0_freq"]["min"] <= 180 <= keys["freq0_freq"]["max"]
          and keys.get("filter_type0_filter_type", {}).get("kind") == "choice" and keys.get("phase_flip_phase_flip", {}).get("kind") == "bool"
          and inf["sandbox"].get("seccomp") == 2, {k: keys.get(k) for k in ("freq0_freq", "filter_type0_filter_type")})
    out = TMP / "zl.flac"
    r = vst_host.render(zl, src, out, BAND)
    y, sr2 = sf.read(str(out), dtype="float64", always_2d=True)
    g = gain_at(x, y, 180)
    check(f"Band 1 at 180 Hz −2.5 dB measures {g:+.3f} dB at 180 Hz (±0.3), {gain_at(x, y, 1000):+.3f} dB at 1 kHz; the length and rate kept",
          abs(g + 2.5) <= 0.3 and abs(gain_at(x, y, 1000)) < 0.3 and len(y) == len(x) and sr2 == SR, (g, len(y), sr2, r.get("set")))
    path, _inner, _f = vst_host._ready(zl)
    a = vst_host._worker({"op": "state", "bundle": str(path), "values": BAND})["raw"]
    b = vst_host._worker({"op": "state", "bundle": str(path), "raw": a})["raw"]
    c = vst_host._worker({"op": "state", "bundle": str(path), "raw": b})["raw"]
    A, B, C = vst_host.unpack(a), vst_host.unpack(b), vst_host.unpack(c)
    check(f"its raw state set in a new process and read back is byte for byte the same ({len(A)} bytes, twice)", A == B == C and len(A) > 1000, (len(A), len(B), len(C)))
    out2 = TMP / "zl-raw.flac"
    vst_host.render(zl, src, out2, {}, a)
    y2, _ = sf.read(str(out2), dtype="float64", always_2d=True)
    check(f"  that state alone, no knobs, plays the same band ({gain_at(x, y2, 180):+.3f} dB at 180 Hz)", abs(gain_at(x, y2, 180) + 2.5) <= 0.3, gain_at(x, y2, 180))
    os.environ[vst_host.CRASH_ENV] = "1"
    try:
        vst_host.render(zl, src, TMP / "never.flac", BAND)
        check("a plugin that crashes is said", False, "no error")
    except RuntimeError as e:
        check(f"a plugin that crashes (SIGSEGV) is said in words, nothing made, and this process lives: {e}",
              "SIGSEGV" in str(e) and "nothing was made" in str(e) and not (TMP / "never.flac").exists(), e)
    finally:
        os.environ.pop(vst_host.CRASH_ENV, None)
    lst = {p["id"]: p for p in vst_host.listing(TK)["plugins"]}
    check("  the crash written down: the listing says it crashed (SIGSEGV) and refuses it until it is audited anew",
          lst.get(zl, {}).get("ok") is False and lst[zl].get("crashed") == "SIGSEGV" and "not loaded again until it is audited anew" in lst[zl].get("why", ""), lst.get(zl))
    t0 = time.time()
    try:
        vst_host.render(zl, src, TMP / "never-again.flac", BAND)
        check("  a plugin that crashed is refused", False, "rendered")
    except ValueError as e:
        check(f"  asked again, refused in words before any process starts ({time.time() - t0:.2f} s): {e}", "crashed (SIGSEGV)" in str(e) and time.time() - t0 < 2, e)
    check("  the record is the test's own (TMP/state), the Studio's user/ untouched",
          (TMP / "state" / vst_host.CRASHED).is_file() and (REAL_REC.read_bytes() if REAL_REC.exists() else None) == REAL_WAS)
    a2 = vst_host.reaudit(zl)
    lst = {p["id"]: p for p in vst_host.listing(TK)["plugins"]}
    check("  audited anew (reaudit): the record dropped, listed and loadable again", a2["ok"] and lst.get(zl, {}).get("ok") is True and not lst[zl].get("crashed")
          and vst_host._ready(zl)[2] == "vst3", (a2, lst.get(zl)))
    try:
        vst_host.render(zl, src, TMP / "never2.flac", {"no_such_knob": 1})
        check("a knob it does not have is refused", False, "no error")
    except RuntimeError as e:
        check(f"a knob it does not have is refused in words: {e}", "no knob no_such_knob" in str(e), e)

# ── LV2 through ffmpeg's lv2 filter, in the sandbox ─────────────────────────────────────────────────────────────────
peq = vst_host._shown(LSP / "lsp-plugins.lv2") + "#http://lsp-plug.in/plugins/lv2/para_equalizer_x8_stereo"
if not (LSP / "lsp-plugins.lv2").is_dir():
    skip("LSP is not in the quarantine here: the LV2 measure not taken")
elif vst_host.hosted("lv2"):
    skip("LV2 not hosted here: " + vst_host.hosted("lv2"))
else:
    inf = vst_host.info(peq)
    keys = {p["key"]: p for p in inf["params"]}
    check("its control ports read from its Turtle (nothing runs): Band 0's type a choice, its gain in dB",
          keys.get("ft_0", {}).get("kind") == "choice" and keys.get("g_0", {}).get("unit") == "dB" and keys["g_0"]["default"] == 0.0, {k: keys.get(k) for k in ("ft_0", "g_0")})
    out = TMP / "lsp.flac"
    vst_host.render(peq, src, out, {"ft_0": 1, "f_0": 180, "g_0": -2.5})
    y, sr2 = sf.read(str(out), dtype="float64", always_2d=True)
    g = gain_at(x, y, 180)
    check(f"LSP Parametric Equalizer x8 Stereo, a bell at 180 Hz −2.5 dB: {g:+.3f} dB at 180 Hz (±0.3); the length and rate kept",
          abs(g + 2.5) <= 0.3 and len(y) == len(x) and sr2 == SR, (g, len(y), sr2))
    zll = vst_host._shown(ZLLV2 / "ZL Equalizer 2.lv2")
    check("a JUCE LV2 (its knobs LV2 parameters) says ffmpeg has no port of it to set, and names its VST3", "no control ports" in vst_host.info(zll)["note"])
    try:
        vst_host.render(peq, src, TMP / "never3.flac", {"nope": 1})
        check("a port it does not have is refused", False, "no error")
    except ValueError as e:
        check(f"a port it does not have is refused in words: {e}", "no control port nope" in str(e), e)
gone = vst_host._shown(LSP) + "/gone.lv2"
try:
    vst_host.render(gone, src, TMP / "never4.flac", {})
    check("a bundle gone is refused", False, "no error")
except ValueError as e:
    check(f"a bundle gone is refused in words: {e}", "not there any more" in str(e), e)
# ── CLAP through the Studio's own host (build/clap-host), in the sandbox (HERESY 3266) ─────────────────────────────────────────────────
lspc = vst_host._shown(LSPC / "lsp-plugins.clap")
if not (LSPC / "lsp-plugins.clap").is_file():
    skip("LSP's CLAP bundle is not in the quarantine here: the CLAP measure not taken")
else:
    was_host = os.environ.get(vst_host.CLAP_ENV)
    os.environ[vst_host.CLAP_ENV] = str(TMP / "no-clap-host")
    lst = {p["id"]: p for p in vst_host.listing(TK)["plugins"]}
    check("no CLAP host built: the bundle listed, not hosted, said with how to build it", lst.get(lspc, {}).get("hosted") is False and "build/clap-host/build.sh" in lst[lspc]["not_hosted"], lst.get(lspc))
    if was_host is None:
        os.environ.pop(vst_host.CLAP_ENV)
    else:
        os.environ[vst_host.CLAP_ENV] = was_host
    if vst_host.hosted("clap"):
        skip("CLAP not hosted here: " + vst_host.hosted("clap"))
    else:
        lst = {p["id"]: p for p in vst_host.listing(TK)["plugins"]}
        check("the CLAP host built: LSP's CLAP bundle listed, audited and hosted", lst.get(lspc, {}).get("ok") is True and lst[lspc]["hosted"] and lst[lspc]["format"] == "clap", lst.get(lspc))
        cpeq = lspc + "#in.lsp-plug.para_equalizer_x8_stereo"
        t0 = time.time()
        inf = vst_host.info(cpeq)
        kn = {p["name"]: p for p in inf["params"]}
        check(f"its knobs read in the sandbox from the plugin's own params ({len(inf['params'])}, {time.time() - t0:.1f} s; its 198 plugins inside): a choice by its own words, a number within its bounds, a switch",
              len(inf["names"]) == 198 and kn.get("Filter type 0", {}).get("kind") == "choice" and ["1", "Bell"] in kn["Filter type 0"]["choices"]
              and kn.get("Gain 0", {}).get("kind") == "float" and kn["Gain 0"]["min"] < -2.5 < kn["Gain 0"]["max"] and kn.get("Bypass", {}).get("kind") == "bool",
              {k: kn.get(k) for k in ("Filter type 0", "Gain 0", "Bypass")})
        check("a knob it keeps as 0..1 (Frequency 0) comes with its words, to be set in them on the page («t:»); one in its own units (Gain 0, dB) as a number, its words beside it; no «now» baked in",
              kn["Frequency 0"].get("words") is True and kn["Frequency 0"]["min"] == 0 and kn["Frequency 0"]["max"] == 1 and "Hz" in kn["Frequency 0"].get("text", "") and kn["Frequency 0"]["unit"] == ""
              and kn["Gain 0"].get("words") is False and "dB" in kn["Gain 0"].get("text", "") and not kn["Gain 0"]["unit"].startswith("now"), {k: kn.get(k) for k in ("Frequency 0", "Gain 0")})
        band = {kn["Filter type 0"]["key"]: "1", kn["Frequency 0"]["key"]: "t:180 Hz", kn["Gain 0"]["key"]: -2.5}   # as the page sends a knob in its words
        out = TMP / "lsp-clap.flac"
        r = vst_host.render(cpeq, src, out, band)
        y, sr2 = sf.read(str(out), dtype="float64", always_2d=True)
        g = gain_at(x, y, 180)
        check(f"LSP Parametric Equalizer x8 Stereo as CLAP, a bell at 180 Hz −2.5 dB: {g:+.3f} dB at 180 Hz (±0.3); the length and rate kept; its knobs said in its words",
              abs(g + 2.5) <= 0.3 and len(y) == len(x) and sr2 == SR and r["set"].get(kn["Frequency 0"]["key"]) == "180 Hz" and r["set"].get(kn["Filter type 0"]["key"]) == "Bell", (g, len(y), sr2, r.get("set")))
        p = subprocess.run([sys.executable, "-s", "-E", str(HERE / "vst_sandbox.py"), "exec", "--", str(vst_host.clap_host()), "netprobe"], capture_output=True, text=True, timeout=60)
        p2 = subprocess.run([str(vst_host.clap_host()), "netprobe"], capture_output=True, text=True, timeout=60)
        check("the CLAP host in the sandbox gets no socket to the internet (EACCES); outside it, the same call opens one",
              '"inet": "EACCES"' in p.stdout and '"inet": "open"' in p2.stdout, (p.stdout, p2.stdout))
        try:
            vst_host.render(cpeq, src, TMP / "never6.flac", {"123": 1})
            check("a knob it does not have is refused", False, "no error")
        except ValueError as e:
            check(f"a knob the CLAP plugin does not have is refused in words: {e}", "has no knob" in str(e), e)
        os.environ[vst_host.CRASH_ENV] = "1"
        try:
            vst_host.render(cpeq, src, TMP / "never7.flac", band)
            check("a CLAP plugin that crashes is said", False, "no error")
        except RuntimeError as e:
            check(f"a CLAP plugin that crashes (SIGSEGV) is said in words, nothing made, and this process lives: {e}",
                  "SIGSEGV" in str(e) and "nothing was made" in str(e) and not (TMP / "never7.flac").exists(), e)
        finally:
            os.environ.pop(vst_host.CRASH_ENV, None)
        lst = {p["id"]: p for p in vst_host.listing(TK)["plugins"]}
        a3 = vst_host.reaudit(lspc)
        lst2 = {p["id"]: p for p in vst_host.listing(TK)["plugins"]}
        check("  its crash written down (listed as crashed, refused) and audited anew (reaudit): listed and hosted again",
              lst.get(lspc, {}).get("crashed") == "SIGSEGV" and lst[lspc]["ok"] is False and a3["ok"] and lst2.get(lspc, {}).get("ok") is True, (lst.get(lspc), lst2.get(lspc)))
        rel = subprocess.run(["git", "-C", str(KIT / "build"), "check-ignore", "-q", "build-clap-host/ruach-clap-host"]).returncode
        check("the host's binary is built apart and ignored by git: no binary in the release tree", rel == 0, rel)

# ── the step: a script, and a link of the DAW's chain ───────────────────────────────────────────────────────────────
if (ZL / "ZL Equalizer 2.vst3").is_dir() and not vst_host.hosted("vst3"):
    pl = [p for p in plugs if p["id"] == "ruach"][0]
    od = TMP / "step"
    od.mkdir()
    pf = TMP / "params.json"
    pf.write_text(json.dumps(plugin_kit.clean(run["vst"], {"plugin": zl, "state": json.dumps({"values": BAND})})), encoding="utf-8")
    p = subprocess.run(plugin_kit.command(pl, run["vst"], src, od, pf, sys.executable), capture_output=True, text=True, timeout=300,
                       cwd=str(HERE / "builtin_steps" / "ruach"))
    res = plugin_kit.result(p.stdout)
    y, _ = sf.read(str(od / res["files"][0]["file"]), dtype="float64", always_2d=True)
    check(f"the step as the Refiner runs it: one file, its summary naming the plugin and the sandbox, {gain_at(x, y, 180):+.3f} dB at 180 Hz",
          len(res["files"]) == 1 and "ZL Equalizer 2" in res["summary"] and "no network" in res["summary"] and abs(gain_at(x, y, 180) + 2.5) <= 0.3, res)
    pf.write_text(json.dumps(plugin_kit.clean(run["vst"], {})), encoding="utf-8")
    p = subprocess.run(plugin_kit.command(pl, run["vst"], src, od, pf, sys.executable), capture_output=True, text=True, timeout=120, cwd=str(HERE / "builtin_steps" / "ruach"))
    check("no plugin chosen: the step stops, saying so", p.returncode != 0 and "choose a plugin" in p.stderr, p.stderr[-300:])
    # HERESY 3262: the raw state the page carries: the step writes the plugin's state after its render beside the sound; that state given back as a link's
    # {"values": {}, "raw": …} plays the same band and comes back byte for byte; a state's text over the link's limit refused in words; a mix keeps it as it is
    sa = od / "plugin-state.txt"
    raw1 = sa.read_text(encoding="ascii") if sa.is_file() else ""
    check(f"the step writes the plugin's state after its render beside the sound (plugin-state.txt, {len(raw1)} characters, not one of its files), within the link's limit",
          raw1.startswith("z:") and len(vst_host.unpack(raw1)) > 1000 and len(raw1) <= vst_host.RAW_TEXT_MAX and all(f["file"] != sa.name for f in res["files"]), (len(raw1), res["files"]))
    od2 = TMP / "step-raw"
    od2.mkdir()
    link_state = json.dumps({"values": {}, "raw": raw1})
    pf.write_text(json.dumps(plugin_kit.clean(run["vst"], {"plugin": zl, "state": link_state})), encoding="utf-8")
    p = subprocess.run(plugin_kit.command(pl, run["vst"], src, od2, pf, sys.executable), capture_output=True, text=True, timeout=300, cwd=str(HERE / "builtin_steps" / "ruach"))
    res2 = plugin_kit.result(p.stdout) if p.returncode == 0 else {"files": []}
    y3 = sf.read(str(od2 / res2["files"][0]["file"]), dtype="float64", always_2d=True)[0] if res2["files"] else x
    raw2 = (od2 / "plugin-state.txt").read_text(encoding="ascii") if (od2 / "plugin-state.txt").is_file() else ""
    check(f"  that state carried by a link with no knobs plays the same band ({gain_at(x, y3, 180):+.3f} dB at 180 Hz) and comes back byte for byte ({len(vst_host.unpack(raw2)) if raw2 else 0} bytes)",
          abs(gain_at(x, y3, 180) + 2.5) <= 0.3 and raw2 and vst_host.unpack(raw2) == vst_host.unpack(raw1), (p.stderr[-300:], len(raw2)))
    pf.write_text(json.dumps(plugin_kit.clean(run["vst"], {"plugin": zl, "state": json.dumps({"values": {}, "raw": "z:" + "A" * vst_host.RAW_TEXT_MAX})})), encoding="utf-8")
    p = subprocess.run(plugin_kit.command(pl, run["vst"], src, TMP / "step-big", pf, sys.executable), capture_output=True, text=True, timeout=120, cwd=str(HERE / "builtin_steps" / "ruach"))
    big1 = p.returncode != 0 and "over the 16 KB a link keeps" in p.stderr and "cut" not in p.stderr
    pf.write_text(json.dumps(plugin_kit.clean(run["vst"], {"plugin": zl, "state": json.dumps({"values": {}, "raw": "z:" + "A" * 30000})})), encoding="utf-8")
    p = subprocess.run(plugin_kit.command(pl, run["vst"], src, TMP / "step-big", pf, sys.executable), capture_output=True, text=True, timeout=120, cwd=str(HERE / "builtin_steps" / "ruach"))
    check("  a state's text over the link's limit (16 KB) refused in words; one past the step's 20 000 characters said as cut, not as broken JSON; nothing loaded",
          big1 and p.returncode != 0 and "came cut at 20 000 characters" in p.stderr and "over the 16 KB a link keeps" in p.stderr, p.stderr[-300:])
    import daw_mixes
    md = TMP / "mixes-set"
    md.mkdir()
    mix = {"strips": {"other": {"insert": {"name": "EQ", "links": [{"plugin": "ruach", "sid": "vst", "params": {"plugin": zl, "state": link_state}}]}}}, "versions": {}}
    daw_mixes.save_as(md, "with its state", mix)
    back = [m for m in daw_mixes.load(md)["named"] if m["name"] == "with its state"]
    check("  a named mix keeps the link's state as it is, byte for byte, through its file",
          bool(back) and back[0]["state"]["strips"]["other"]["insert"]["links"][0]["params"]["state"] == link_state, len(link_state))

    spec = importlib.util.spec_from_file_location("lab_under_test", HERE / "lab.py")
    lab = importlib.util.module_from_spec(spec)
    _reader = sys.modules.get("reader")
    sys.modules["reader"] = None
    try:
        spec.loader.exec_module(lab)
    finally:
        if _reader is not None:
            sys.modules["reader"] = _reader
        else:
            sys.modules.pop("reader", None)
    lab.OUTPUTS = TMP / "outputs"
    lab.ACT_FILE = TMP / "lab-activity.jsonl"
    lab.PACE_FILE = TMP / "user" / "refiner-pace.json"
    lab.PLUGINS = TMP / "plugins"
    take = TMP / "outputs" / "t-vst"
    sd = take / "derived" / "stems-four"
    sd.mkdir(parents=True)
    (take / "request.json").write_text("{}", encoding="utf-8")
    sf.write(str(take / "audio.wav"), x, SR, subtype="PCM_24")
    for n in ("vocals", "other", "bass"):
        sf.write(str(sd / f"{n}.flac"), x, SR, subtype="PCM_24")
    json.dump({"kind": "stems", "mode": "four", "source": "the take", "created": "2026-12-03 02:00",
               "files": [{"name": n, "file": f"{n}.flac"} for n in ("vocals", "other", "bass")]}, open(sd / "manifest.json", "w"))
    T, SET = "t-vst", "derived/stems-four"
    lab.daw_insert_async(T, {"set": SET, "lane": "other", "version": "", "label": "EQ",
                             "links": [{"plugin": "ruach", "sid": "vst", "params": {"plugin": zl, "state": json.dumps({"values": BAND})}}], "versions": {}})
    t0 = time.time()
    while time.time() - t0 < 600 and lab.daw_insert_state(T).get("status") == "running":
        time.sleep(0.3)
    j = lab.daw_insert_state(T)
    fin = j.get("final", "")
    ok = j.get("status") == "done" and fin
    g = None
    if ok:
        y, _ = sf.read(str(take / fin), dtype="float64", always_2d=True)
        g = gain_at(x, y, 180)
        man = json.load(open(take / Path(fin).parent / "manifest.json", encoding="utf-8"))
    check(f"a link of the DAW's chain on a lane (POST /daw/insert): done, the lane's one new version ({g if g is None else round(g, 3)} dB at 180 Hz), its source the lane's file",
          ok and abs(g + 2.5) <= 0.3 and len(y) == len(x) and all(f.get("source") == SET + "/other.flac" for f in man["files"] if f.get("file", "").endswith(".flac")), j)
    lk = [x2 for x2 in j.get("steps", []) if x2.get("step") == "plugin"]
    sv = take / Path(fin).parent / "plugin-state.txt" if ok else None
    check("  its link in the insert's answer carries the plugin's state after the render (HERESY 3262), the same text as beside the version",
          ok and lk and str(lk[0].get("raw", "")).startswith("z:") and sv.is_file() and lk[0]["raw"] == sv.read_text(encoding="ascii"), [{k: (v if k != "raw" else len(v)) for k, v in x2.items()} for x2 in lk])
    os.environ[vst_host.CRASH_ENV] = "1"
    TAKE_VST = "t-vst"
    lab.daw_insert_async(TAKE_VST, {"set": SET, "lane": "bass", "version": "", "label": "EQ",
                              "links": [{"plugin": "ruach", "sid": "vst", "params": {"plugin": zl, "state": json.dumps({"values": BAND})}}], "versions": {}})
    t0 = time.time()
    while time.time() - t0 < 600 and lab.daw_insert_state(TAKE_VST).get("status") == "running":
        time.sleep(0.3)
    os.environ.pop(vst_host.CRASH_ENV, None)
    j = lab.daw_insert_state(TAKE_VST)
    said = json.dumps(j, ensure_ascii=False)
    check("a plugin that crashes inside the chain stops the insert with its words (SIGSEGV), and the lab goes on",
          j.get("status") in ("failed", "error") and "SIGSEGV" in said, said[:500])
    lst = {p["id"]: p for p in vst_host.listing(TK)["plugins"]}
    pf.write_text(json.dumps(plugin_kit.clean(run["vst"], {"plugin": zl, "state": json.dumps({"values": BAND})})), encoding="utf-8")
    p = subprocess.run(plugin_kit.command(pl, run["vst"], src, od, pf, sys.executable), capture_output=True, text=True, timeout=120, cwd=str(HERE / "builtin_steps" / "ruach"))
    check("  that crash written down by the step's own process: listed as crashed, and the step asked again refuses in words",
          lst.get(zl, {}).get("crashed") == "SIGSEGV" and p.returncode != 0 and "not loaded again until it is audited anew" in p.stderr, (lst.get(zl), p.stderr[-300:]))
    check("  the Studio's own record untouched by all of it", (REAL_REC.read_bytes() if REAL_REC.exists() else None) == REAL_WAS)
else:
    skip("ZL Equalizer 2 not here or VST3 not hosted: the step's run and the chain link not measured")

shutil.rmtree(TMP, ignore_errors=True)
print(("\n" + str(len(bad)) + " FAILED: " + "; ".join(bad)) if bad else "\nall passed")
sys.exit(1 if bad else 0)
