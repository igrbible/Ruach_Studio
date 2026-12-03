"""HERESY 3040: where Modartt's programs and preferences are on Linux, Windows and macOS (lab/modartt_places.py), on fake trees with sys.platform
and the environment (APPDATA, LOCALAPPDATA, ProgramFiles, HOME) set for each; the server's copy of the preferences off Linux (no audio setup of
the user's, no MIDI input), the methods refused there (nothing that plays a note), and, on POSIX, a server of our own making answering as
Pianoteq would on Windows and on macOS: its engine on the system's output, its metronome turned off or the server refused, activate() with no
ALSA in its environment. Nothing of Modartt is run.   python3 lab/test_modartt_places.py

The review's fixes (26.11.2026): the stand-in now does what a Modartt program did on Linux (Organteq 2.1.2 headless with no audio setup opened no
device: device_type '' and «stopped»), so the server must name an output from the program's own list of devices, and a JUCE that would take ASIO
by itself is refused; Modartt's installers left in the instruments folder are never the program; the packs' folder is never /Applications or a
folder of the user's; activate() off Linux runs on a copy with no device and no MIDI input and writes the activation back with the user's own
audio and MIDI setups.

The Windows VM round (27.11.2026, Windows 11, the trials of Organteq 2.1.2, Airteq 1.0.2 and Pianoteq 9.3.1 installed by Modartt's own installers):
the stand-in now answers as the real programs did there. With no audio setup the program's device type is ASIO («stopped» in the VM, which has no
ASIO driver), so the first copy names «Windows Audio» with no device (pianoteq_live.FIRST), and a type named with no device opens nothing and keeps
that type; the list of devices is the VM's own, word for word; the engine says «started» a moment before «running». And an engine stub answers
getInfo as Organteq did after the first loadPreset of a fresh server: the new preset named at once with nothing computing, the computation
beginning 30 ms later (5.5 s there), which off Linux _until waits out (_until_off) and on Linux leaves as it was.

What this cannot prove (said in modartt_places.py too): the preferences' folder on a real Mac, and that a headless server there runs on the
default output and takes settings: a tester's first Mac run."""
import json
import os
import sys
import tempfile
import time
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))
import modartt_places as M  # noqa: E402

fails = 0
POSIX = os.name == "posix"


def check(what, ok, said=""):
    global fails
    fails += not ok
    print(("PASS " if ok else "FAIL ") + what + ("" if ok else f"  ({said})"))


def touch(p, mode=0o755, text="x", age=0):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)
    os.chmod(p, mode)
    if age:
        t = time.time() - age
        os.utime(p, (t, t))
    return p


ENV_KEYS = ("APPDATA", "LOCALAPPDATA", "ProgramFiles", "ProgramFiles(x86)", "ProgramW6432", "HOME")


class Platform:
    """sys.platform, the environment and the module's home for one block; all put back after it."""

    def __init__(self, plat, home, **env):
        self.plat, self.home, self.env = plat, Path(home), env

    def __enter__(self):
        self.was = (sys.platform, {k: os.environ.get(k) for k in ENV_KEYS}, M._home, M._which)
        sys.platform = self.plat
        for k in ENV_KEYS:
            os.environ.pop(k, None)
        os.environ.update({k: str(v) for k, v in self.env.items()})
        M._home = lambda: self.home
        M._which = lambda name: None                 # the PATH is the machine's own, never part of a fake tree
        return self

    def __exit__(self, *a):
        sys.platform, env, M._home, M._which = self.was
        for k, v in env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    inst = lambda kit, *rest: M.paths.at(M.paths.REFINER_INSTRUMENTS, kit).joinpath(*rest)   # noqa: E731

    # ---- Linux: 1970's rule, unchanged
    home, kit = d / "lx" / "home", d / "lx" / "kit"
    with Platform("linux", home, HOME=home):
        check("linux: an empty kit finds nothing", M.find(kit, "pianoteq") is None)
        prog = touch(inst(kit, "pianoteq", "Pianoteq 9", "x86-64bit", "Pianoteq 9"))
        (prog.parent / "Pianoteq 9.lv2").mkdir()
        check(f"linux: the tarball under {M.paths.REFINER_INSTRUMENTS}/pianoteq: its program", M.find(kit, "pianoteq") == prog, M.find(kit, "pianoteq"))
        org = touch(home / "Organteq 2" / "x86-64bit" / "Organteq 2")
        check("linux: an Organteq unpacked in the home", M.find(kit, "organteq") == org, M.find(kit, "organteq"))
        air = touch(inst(kit, "airteq", "Airteq", "x86-64bit", "Airteq"))
        check("linux: Airteq (no number in its program's name)", M.find(kit, "airteq") == air, M.find(kit, "airteq"))
        own = touch(d / "lx" / "elsewhere" / "Pianoteq 9")
        touch(kit / "user" / "pianoteq.json", 0o644, json.dumps({"path": str(own)}))
        check("linux: user/pianoteq.json first", M.find(kit, "pianoteq") == own, M.find(kit, "pianoteq"))
        old = touch(home / ".config/Modartt/Pianoteq92.prefs", 0o600, "<PROPERTIES/>", age=3600)
        new = touch(home / ".config/Modartt/Pianoteq93.prefs", 0o600, "<PROPERTIES/>")
        check("linux: preferences in ~/.config/Modartt, the newest first", M.prefs_files("Pianoteq") == [new, old], M.prefs_files("Pianoteq"))
        check("linux: Airteq's preferences not Pianoteq's", M.prefs_files("Airteq") == [])
        check("linux: its data in ~/.local/share/Modartt/<Name>", M.data_dir("Pianoteq") == home / ".local/share/Modartt/Pianoteq")
        check("linux: the packs' folder is the tarball's top", M.pack_root(prog) == inst(kit, "pianoteq"), M.pack_root(prog))
        check("linux: the words for «not found» name the folder to unpack into", f"{M.paths.REFINER_INSTRUMENTS}/organteq/" in M.install_hint("organteq"))

    # ---- Windows: Program Files\Modartt\<Name N>\<Name N>.exe, preferences in %APPDATA%\Modartt
    w = d / "win"
    env = dict(HOME=w / "nohome", APPDATA=w / "Users/T/AppData/Roaming", LOCALAPPDATA=w / "Users/T/AppData/Local",
               ProgramFiles=w / "Program Files", **{"ProgramFiles(x86)": w / "Program Files (x86)"})
    kit = w / "kit"
    with Platform("win32", w / "Users/T", **env):
        check("windows: system() says windows", M.system() == "windows")
        check("windows: nothing installed, nothing found", M.find(kit, "pianoteq") is None)
        pf = w / "Program Files" / "Modartt"
        p9 = touch(pf / "Pianoteq 9" / "Pianoteq 9.exe", 0o644)   # no execute bit: Windows has none
        touch(pf / "Pianoteq 9" / "unins000.exe", 0o644)
        touch(pf / "Pianoteq 9" / "extra" / "lame.exe", 0o644)
        touch(pf / "Pianoteq 9" / "Pianoteq 9.dll", 0o644)
        check("windows: Program Files\\Modartt\\Pianoteq 9\\Pianoteq 9.exe, no execute bit asked", M.find(kit, "pianoteq") == p9, M.find(kit, "pianoteq"))
        p10 = touch(pf / "Pianoteq 10" / "Pianoteq 10.exe", 0o644)
        touch(pf / "Pianoteq 8" / "Pianoteq 8.exe", 0o644)
        check("windows: of 8, 9 and 10 the newest (10 after 9, not before it)", M.find(kit, "pianoteq") == p10, M.find(kit, "pianoteq"))
        org = touch(w / "Users/T/AppData/Local/Programs/Modartt/Organteq 2/Organteq 2.exe", 0o644)
        check("windows: an install for one user (AppData\\Local\\Programs\\Modartt)", M.find(kit, "organteq") == org, M.find(kit, "organteq"))
        air = touch(w / "Program Files (x86)" / "Modartt" / "Airteq" / "Airteq.exe", 0o644)
        check("windows: Program Files (x86) too; Airteq's program without a number", M.find(kit, "airteq") == air, M.find(kit, "airteq"))
        trial = touch(pf / "Organteq Trial 2" / "Organteq Trial 2.exe", 0o644)
        org.unlink()
        check("windows: a trial under a name of its own is still Organteq's", M.find(kit, "organteq") == trial, M.find(kit, "organteq"))
        mine = touch(inst(kit, "pianoteq", "Pianoteq 9", "Pianoteq 9.exe"), 0o644)
        touch(inst(kit, "pianoteq", "Pianoteq 9", "x86-64bit", "Pianoteq 9"))   # a Linux tarball beside it plays no part here
        check(f"windows: a copy under {M.paths.REFINER_INSTRUMENTS}/pianoteq before Program Files", M.find(kit, "pianoteq") == mine, M.find(kit, "pianoteq"))
        # the review's fixes: Modartt's installer dropped beside it (Windows' glob ignores case: here the name is given as such a glob would see it)
        for inst_name in ("Pianoteq_trial_v931.exe", "Pianoteq_setup_v931.exe", "Pianoteq_stage_v931.exe"):
            touch(inst(kit, "pianoteq", inst_name), 0o644)
        check("windows: Modartt's installers in the instruments folder are never the program (they sort above «Pianoteq 9»)", M.find(kit, "pianoteq") == mine,
              M.find(kit, "pianoteq"))
        names = ("pianoteq_trial_v931.exe", "organteq_trial_v212.exe", "airteq_trial_v102.exe", "pianoteq_setup_v931.exe", "unins000.exe")
        check("windows: every installer's name refused, as Windows' case-blind glob would hand them over", all(M.NOT_PROGRAM.search(n) for n in names)
              and not any(M.NOT_PROGRAM.search(n) for n in ("Pianoteq 9.exe", "Pianoteq 10.exe", "Organteq 2.exe", "Organteq Trial 2.exe", "Airteq.exe")))
        org_only = touch(inst(kit, "organteq", "organteq_trial_v212.exe"), 0o644)
        touch(inst(kit, "organteq", "Organteq_trial_v212.exe"), 0o644)
        check("windows: an installer alone is not an Organteq installed", M.find(kit, "organteq") == trial, M.find(kit, "organteq"))
        org_only.unlink()
        own = touch(w / "D" / "Music" / "Pianoteq 9.exe", 0o644)
        touch(kit / "user" / "pianoteq.json", 0o644, json.dumps({"path": str(own)}))
        check("windows: user/pianoteq.json first, no execute bit asked", M.find(kit, "pianoteq") == own, M.find(kit, "pianoteq"))
        ap = w / "Users/T/AppData/Roaming/Modartt"
        o21 = touch(ap / "Organteq21.prefs", 0o600, "<PROPERTIES/>")
        touch(w / "Users/T/.config/Modartt/Organteq21.prefs", 0o600, "<PROPERTIES/>")   # Linux's place means nothing here
        check("windows: preferences in %APPDATA%\\Modartt", M.prefs_files("Organteq") == [o21], M.prefs_files("Organteq"))
        check("windows: its data in %APPDATA%\\Modartt\\<Name>", M.data_dir("Organteq") == ap / "Organteq", M.data_dir("Organteq"))
        check("windows: the packs' folder is the program's own, never Program Files whole", M.pack_root(p10) == pf / "Pianoteq 10", M.pack_root(p10))
        check("windows: a program in a folder of the user's (user/pianoteq.json): no packs' folder, never D:\\Music whole", M.pack_root(own) is None, M.pack_root(own))
        check(f"windows: a copy in {M.paths.REFINER_INSTRUMENTS}/pianoteq/Pianoteq 9: that folder", M.pack_root(mine) == mine.parent, M.pack_root(mine))
        os.environ.pop("APPDATA")
        check("windows: without %APPDATA%, the home's AppData\\Roaming", M.prefs_dirs("Organteq") == [w / "Users/T/AppData/Roaming/Modartt"], M.prefs_dirs("Organteq"))
        h = M.install_hint("airteq")
        check("windows: the words for «not found» name Modartt's installer, Program Files and user/airteq.json",
              "installer" in h and "Program Files\\Modartt\\Airteq*" in h and "user/airteq.json" in h and "unpack" not in h, h)
        check("windows: where it looked, for the VM round", any("Program Files" in x and x.endswith("Pianoteq*.exe") for x in M.looked(kit, "pianoteq")), M.looked(kit, "pianoteq"))

    # ---- macOS: /Applications/<Name N>/<Name N>.app/Contents/MacOS/<Name N>, preferences in ~/Library/Preferences
    m = d / "mac"
    home, kit = m / "Users/t", m / "kit"
    apps0 = M.MAC_APPLICATIONS
    M.MAC_APPLICATIONS = m / "Applications"
    try:
        with Platform("darwin", home, HOME=home):
            check("macos: system() says macos", M.system() == "macos")
            check("macos: nothing installed, nothing found", M.find(kit, "pianoteq") is None)
            body = lambda root, n: root / n / f"{n}.app" / "Contents" / "MacOS" / n   # noqa: E731
            p9 = touch(body(m / "Applications", "Pianoteq 9"))
            touch(m / "Applications" / "Pianoteq 9" / "Pianoteq 9.app" / "Contents" / "MacOS" / "Pianoteq 9.dylib")
            check("macos: /Applications/Pianoteq 9/Pianoteq 9.app/Contents/MacOS/Pianoteq 9", M.find(kit, "pianoteq") == p9, M.find(kit, "pianoteq"))
            if POSIX:
                ns = touch(body(m / "Applications", "Organteq 2"), 0o644)
                check("macos: a program this user may not run is not taken", M.find(kit, "organteq") is None, M.find(kit, "organteq"))
                ns.unlink()
            org = touch(body(home / "Applications", "Organteq 2"))
            check("macos: ~/Applications too", M.find(kit, "organteq") == org, M.find(kit, "organteq"))
            air = touch(m / "Applications" / "Airteq.app" / "Contents" / "MacOS" / "Airteq")
            check("macos: an .app put straight into Applications", M.find(kit, "airteq") == air, M.find(kit, "airteq"))
            mine = touch(inst(kit, "pianoteq", "Pianoteq 9.app", "Contents", "MacOS", "Pianoteq 9"))
            check(f"macos: a copy under {M.paths.REFINER_INSTRUMENTS}/pianoteq before Applications", M.find(kit, "pianoteq") == mine, M.find(kit, "pianoteq"))
            lib = home / "Library"
            a = touch(lib / "Application Support/Modartt/Pianoteq92.prefs", 0o600, "<PROPERTIES/>", age=7200)
            check("macos: preferences found in Application Support/Modartt when nowhere else (read from strings, not seen)",
                  M.prefs_files("Pianoteq") == [a], M.prefs_files("Pianoteq"))
            b = touch(lib / "Preferences/Pianoteq93.prefs", 0o600, "<PROPERTIES/>")
            touch(lib / "Preferences/com.apple.finder.plist", 0o600, "")
            check("macos: ~/Library/Preferences, the newest first", M.prefs_files("Pianoteq") == [b, a], M.prefs_files("Pianoteq"))
            check("macos: its data in ~/Library/Application Support/Modartt/<Name>", M.data_dir("Airteq") == lib / "Application Support/Modartt/Airteq")
            check("macos: the packs' folder is the product's own folder holding the .app", M.pack_root(p9) == m / "Applications" / "Pianoteq 9", M.pack_root(p9))
            check("macos: an .app straight in Applications: the .app itself, never /Applications whole", M.pack_root(air) == m / "Applications" / "Airteq.app",
                  M.pack_root(air))
            bare = touch(m / "Users/t/bin/Pianoteq 9")
            check("macos: a bare program in a folder of the user's: no packs' folder", M.pack_root(bare) is None, M.pack_root(bare))
            # default_output: Apple's system_profiler answer (the keys as Apple documents them; unverified on a real Mac)
            class R:
                def __init__(self, out): self.stdout = out
            prof0 = M._profiler
            try:
                M._profiler = lambda *a, **k: R(json.dumps({"SPAudioDataType": [{"_name": "coreaudio_device", "_items": [
                    {"_name": "BlackHole 2ch", "coreaudio_device_output": 2},
                    {"_name": "MacBook Pro Speakers", "coreaudio_default_audio_output_device": "spaudio_yes", "coreaudio_device_output": 2},
                    {"_name": "MacBook Pro Microphone", "coreaudio_default_audio_input_device": "spaudio_yes"}]}]}))
                check("macos: default_output reads the system's default output", M.default_output() == "MacBook Pro Speakers", M.default_output())
                M._profiler = lambda *a, **k: R("not json")
                check("macos: an answer it cannot read: None (the first CoreAudio output is named then)", M.default_output() is None)
                def boom(*a, **k): raise OSError("no system_profiler")
                M._profiler = boom
                check("macos: no system_profiler: None", M.default_output() is None)
            finally:
                M._profiler = prof0
            check("macos: the words for «not found» name /Applications", "/Applications/Pianoteq*/" in M.install_hint("pianoteq"))
    finally:
        M.MAC_APPLICATIONS = apps0

    # ---- the server's copy of the preferences and the methods asked, off Linux
    import pianoteq_live as L  # noqa: E402
    PREFS = ('<?xml version="1.0" encoding="UTF-8"?>\n\n<PROPERTIES>\n  <VALUE name="audio-setup" val="&lt;DEVICESETUP deviceType=&quot;ASIO&quot;/&gt;"/>\n'
             '  <VALUE name="voices" val="256"/>\n  <VALUE name="midi-setup">\n    <midi-setup listen-all="1"/>\n  </VALUE>\n</PROPERTIES>\n')
    VM_LIST = [{"devices": ["Speakers (High Definition Audio Device)"], "type": "Windows Audio"},
               {"devices": ["Speakers (High Definition Audio Device)"], "type": "Windows Audio (Exclusive Mode)"},
               {"devices": ["Speakers (High Definition Audio Device)"], "type": "Windows Audio (Low Latency Mode)"},
               {"devices": ["Primary Sound Driver", "Speakers (High Definition Audio Device)"], "type": "DirectSound"}, {"type": "ASIO"}]
    for plat in ("win32", "darwin"):
        with Platform(plat, d / "h"):
            f = touch(d / plat / "prefs", 0o600, PREFS)
            env = L._silent(d / plat, f)
            t = f.read_text()
            check(f"{plat}: the copy loses the user's audio setup (the system's default output, never the ASIO card)", "audio-setup" not in t and "ASIO" not in t, t)
            check(f"{plat}: the copy listens to no MIDI input", t.count("midi-setup listen-all") == 1 and 'listen-all="0"' in t, t)
            check(f"{plat}: the rest of the copy kept", '<VALUE name="voices" val="256"/>' in t and t.rstrip().endswith("</PROPERTIES>"), t)
            check(f"{plat}: no ALSA in its environment, no alsa.conf", "ALSA_CONFIG_PATH" not in env or env["ALSA_CONFIG_PATH"] == os.environ.get("ALSA_CONFIG_PATH"),
                  env.get("ALSA_CONFIG_PATH"))
            check(f"{plat}: no alsa.conf written", not (d / plat / "alsa.conf").exists())
            g = d / plat / "none" / "prefs"
            g.parent.mkdir()
            L._silent(g.parent, g)
            check(f"{plat}: no preferences yet: a copy with only «no MIDI input»", 'listen-all="0"' in g.read_text() and "audio-setup" not in g.read_text())
            # the review's fixes: the copy names an output, escaped twice (inside DEVICESETUP, then inside the VALUE's val)
            h = touch(d / plat / "named" / "prefs", 0o600, PREFS)
            L._silent(h.parent, h, ("Windows Audio", 'Speakers "R&D" <USB>'))
            ht = h.read_text()
            check(f"{plat}: with an output chosen, the copy names it (and only it), never the user's ASIO",
                  ht.count('name="audio-setup"') == 1 and "deviceType=&amp;quot;Windows Audio&amp;quot;" not in ht
                  and "deviceType=&quot;Windows Audio&quot;" in ht and "Speakers &amp;quot;R&amp;amp;D&amp;quot; &amp;lt;USB&amp;gt;" in ht and "ASIO" not in ht, ht)
            import html as _h
            inner = _h.unescape(ht.split('name="audio-setup" val="')[1].split('"/>')[0])
            check(f"{plat}:   read back as JUCE reads it: the type and the name as given", 'deviceType="Windows Audio"' in inner
                  and _h.unescape(inner.split('audioOutputDeviceName="')[1].split('"')[0]) == 'Speakers "R&D" <USB>', inner)
            # the VM round: Windows' first copy names a type with no device (the program's own type with no audio setup was ASIO there)
            first = L.FIRST.get(M.system())
            k = touch(d / plat / "first" / "prefs", 0o600, PREFS)
            L._silent(k.parent, k, first)
            kt = _h.unescape(k.read_text().split('name="audio-setup" val="')[1].split('"/>')[0]) if first else ""
            if plat == "win32":
                check("win32: the first copy names «Windows Audio» with no device, never the user's ASIO and never the program's own choice",
                      first == ("Windows Audio", "") and 'deviceType="Windows Audio"' in kt and 'audioOutputDeviceName=""' in kt and "ASIO" not in k.read_text(), kt)
            else:
                check("darwin: no first output named (the program's own, unmeasured on a Mac): no audio setup in the copy", first is None
                      and "audio-setup" not in k.read_text(), k.read_text())
        with Platform(plat, d / "h"):
            win_list = [{"type": "Windows Audio", "devices": ["Speakers (Realtek)", "Headphones"]},
                        {"type": "Windows Audio (Exclusive Mode)", "devices": ["Speakers (Realtek)"]},
                        {"type": "DirectSound", "devices": ["Primary Sound Driver", "Speakers (Realtek)"]}, {"type": "ASIO", "devices": ["Focusrite USB ASIO"]}]
            mac_list = [{"type": "CoreAudio", "devices": ["BlackHole 2ch", "MacBook Pro Speakers"]}]
            if plat == "win32":
                check("win32: the VM round's own list (Organteq, Airteq and Pianoteq said it word for word, 27.11.2026): Windows Audio's speakers",
                      L._pick_output(VM_LIST) == ("Windows Audio", "Speakers (High Definition Audio Device)"), L._pick_output(VM_LIST))
                check("win32:   without Windows Audio: DirectSound's «Primary Sound Driver» (its exclusive and low-latency modes passed by, ASIO with no devices too)",
                      L._pick_output(VM_LIST[1:]) == ("DirectSound", "Primary Sound Driver"), L._pick_output(VM_LIST[1:]))
                check("win32: the output named: Windows Audio's first (JUCE lists the default first)", L._pick_output(win_list) == ("Windows Audio", "Speakers (Realtek)"),
                      L._pick_output(win_list))
                check("win32: without Windows Audio, DirectSound's «Primary Sound Driver»", L._pick_output(win_list[2:]) == ("DirectSound", "Primary Sound Driver"),
                      L._pick_output(win_list[2:]))
                check("win32: ASIO alone, or an exclusive mode alone: nothing named", L._pick_output(win_list[3:]) is None and L._pick_output([win_list[1]]) is None)
                check("win32: an answer that is not a list: nothing named", L._pick_output(None) is None and L._pick_output({"x": 1}) is None)
            else:
                check("darwin: CoreAudio's default output by the system's word", L._pick_output(mac_list, "MacBook Pro Speakers") == ("CoreAudio", "MacBook Pro Speakers"),
                      L._pick_output(mac_list, "MacBook Pro Speakers"))
                check("darwin: the default not known: CoreAudio's first", L._pick_output(mac_list, None) == ("CoreAudio", "BlackHole 2ch"))
                check("darwin: JACK is never named", L._pick_output([{"type": "JACK", "devices": ["system"]}]) is None)
            for meth, params in (("midiSend", {"bytes": [144, 60, 100]}), ("midiPlay", None), ("loadMidiFile", {"path": "x.mid"}), ("midiRecord", None),
                                 ("setMetronome", {"enabled": True}), ("setMetronome", {}), ("randomizeParameters", None)):
                try:
                    L._call(1, meth, params, timeout=1)      # refused before any request: port 1 would refuse a connection otherwise
                    said = ""
                except RuntimeError as e:
                    said = str(e)
                except Exception as e:  # noqa: BLE001
                    said = "asked: " + type(e).__name__
                check(f"{plat}: {meth}{'' if params is None else ' ' + json.dumps(params)} refused, never sent", "not asked off Linux" in said, said)
    class Engine:
        """getInfo as Organteq 2.1.2 answered on Windows after the first loadPreset of a fresh server (the VM round, 27.11.2026): the new preset named at
        once and nothing computing, the computation beginning 30 ms later and lasting `busy` seconds (5.5 there); a setting taken at once («modified»)."""
        def __init__(self, busy):
            self.busy, self.t0, self.name, self.modified, self.sets = busy, None, "Baroque Cathedral I", False, []

        def call(self, method, params=None, timeout=30):
            now = time.time()
            if method == "loadPreset":
                self.t0, self.name, self.modified = now, params["name"], False
            elif method == "setParameters":
                self.sets.append(now - self.t0)
                self.modified = True
            elif method == "getParameters":
                return [{"id": "Volume", "normalized_value": 0.7273, "text": "0"}]
            elif method == "getInfo":
                dt = now - self.t0 if self.t0 else 99.0
                return [{"current_preset": {"name": self.name}, "modified": self.modified, "computing_parameter_update": 0.03 <= dt < 0.03 + self.busy}]
            return None

    named = lambda e: lambda i: (i.get("current_preset") or {}).get("name") == "Romantic Cathedral"   # noqa: E731
    with Platform("win32", d / "h"):
        e = Engine(1.0)
        t0 = time.time()
        e.call("loadPreset", {"name": "Romantic Cathedral"})
        ok = L._until(e, named(e), limit=0.5)
        took = time.time() - t0
        check("win32: _until waits out the engine's computation after a loadPreset (not counted against its 0.5 s), though getInfo said at once it had the preset",
              ok and took >= 1.03, (ok, round(took, 2)))
        e = Engine(1.0)
        L._load(e, {"preset": "Romantic Cathedral", "values": {"Volume": 0.95}})
        check("win32: _load sends the setting after the computation, and it is taken (the first preview of the VM round, «did not take the settings» before)",
              len(e.sets) == 1 and e.sets[0] >= 1.03, e.sets)
        e = Engine(1e9)
        busy0 = L.BUSY
        L.BUSY = 0.6
        try:
            t0 = time.time()
            ok = L._until(e, named(e), limit=0.3)
            took = time.time() - t0
        finally:
            L.BUSY = busy0
        check("win32: an engine that never stops computing: refused after limit + BUSY, never waited on for ever", not ok and 0.85 <= took < 3, (ok, round(took, 2)))
    with Platform("linux", d / "h"):
        e = Engine(1.0)
        t0 = time.time()
        e.call("loadPreset", {"name": "Romantic Cathedral"})
        ok = L._until(e, named(e), limit=0.5)
        check("linux: _until as it was: getInfo's first word taken at once", ok and time.time() - t0 < 0.3, round(time.time() - t0, 2))
        time.sleep(0.1)                              # the setting sent while the engine computes the preset
        e.call("setParameters", {"list": []})
        check("linux:   and a setting behind a computation longer than its limit still refused, as it was", not L._until(e, lambda i: bool(i.get("modified")), limit=0.5))
    with Platform("linux", d / "h"):
        f = touch(d / "lx2" / "prefs", 0o600, PREFS)
        env = L._silent(d / "lx2", f)
        t = f.read_text()
        check("linux: the copy as since 1977: ALSA's default output named, the null sink in its own ALSA configuration",
              "Default ALSA Output" in t and env.get("ALSA_CONFIG_PATH") == str(d / "lx2" / "alsa.conf") and "type null" in (d / "lx2" / "alsa.conf").read_text()
              and 'listen-all="1"' in t, t)

# ---- a server of our own making, answering as a Modartt program would off Linux (POSIX only: it is a script with a #! line). The review's fixes: as
# Organteq 2.1.2 did on Linux, with no audio setup in its preferences it opens no device (device_type '', «stopped»), unless FAKE_NODEV_OPENS
# names what a JUCE would open by itself; with one named it runs on it only if its own list of devices holds it. It saves its preferences into
# the --prefs file when it quits, as all three programs did on Linux (26.11.2026), with the activation in them once activated.
# The Windows VM round (27.11.2026): FAKE_NODEV_TYPE=ASIO answers as all three did there with no audio setup (ASIO, «stopped»); a type named with
# no device opens nothing and keeps that type (FAKE_EMPTY_OPENS for a JUCE that would open its default then); FAKE_STARTED answers «started»
# that many times before «running»; the device's answer carries the keys Windows gave.
FAKE = r"""#!PYTHON
import html, json, os, re, sys
from http.server import BaseHTTPRequestHandler, HTTPServer
LOG = os.environ["FAKE_LOG"]
args = sys.argv[1:]
prefs = args[args.index("--prefs") + 1] if "--prefs" in args else None
t = open(prefs).read() if prefs and os.path.isfile(prefs) else ""
listing = json.loads(os.environ.get("FAKE_LIST") or "[]")
m = re.search(r'<VALUE name="audio-setup" val="([^"]*)"', t)
named = None
if m:
    inner = html.unescape(m.group(1))
    ty, nm = re.search(r'deviceType="([^"]*)"', inner), re.search(r'audioOutputDeviceName="([^"]*)"', inner)
    named = (html.unescape(ty.group(1)) if ty else "", html.unescape(nm.group(1)) if nm else "")
if named and any(x["type"] == named[0] and named[1] in (x.get("devices") or []) for x in listing):
    dev = {"device_type": named[0], "audio_output_device_name": named[1], "status": "running"}
elif named and named[1] == "" and os.environ.get("FAKE_EMPTY_OPENS"):
    ty, nm = os.environ["FAKE_EMPTY_OPENS"].split("|")
    dev = {"device_type": ty, "audio_output_device_name": nm, "status": "running"}
elif named and named[1] == "":
    dev = {"device_type": named[0], "audio_output_device_name": "", "status": "stopped"}     # the VM round: a type named with no device opens nothing
elif not m and os.environ.get("FAKE_NODEV_TYPE"):
    dev = {"device_type": os.environ["FAKE_NODEV_TYPE"], "audio_output_device_name": "", "status": "stopped"}   # Windows: ASIO, nothing opened
elif not m and os.environ.get("FAKE_NODEV_OPENS"):
    ty, nm = os.environ["FAKE_NODEV_OPENS"].split("|")
    dev = {"device_type": ty, "audio_output_device_name": nm, "status": "running"}
else:
    dev = {"device_type": "", "audio_output_device_name": "", "status": "stopped"}
if os.environ.get("FAKE_DEV") == "stopped":
    dev["status"] = "stopped"
dev = dict({"buffer_size": "", "channels": "", "force_stereo": "0", "sample_rate": "44100.0" if dev["status"] == "running" else ""}, **dev)
starting = [int(os.environ.get("FAKE_STARTED") or 0)]     # the VM round: «started» a moment before «running»
open(LOG, "a").write(json.dumps({"argv": args, "alsa": "ALSA_CONFIG_PATH" in os.environ, "audio_setup": "audio-setup" in t, "named": named,
                                 "listen_off": 'listen-all="0"' in t, "dev": dev}) + "\n")
port = int(args[args.index("--serve") + 1].split(":")[-1])
st = {"metronome": True, "stuck": os.environ.get("FAKE_STUCK") == "1", "active": False}
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        q = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        m, p = q["method"], q.get("params") or {}
        open(LOG, "a").write(json.dumps({"method": m}) + "\n")
        err, r = None, None
        if m == "list": r = []
        elif m == "getInfo": r = [{"product_name": "Organteq", "version": "2.1.2"}]
        elif m == "getAudioDeviceInfo":
            r = [dict(dev, status="started")] if dev["status"] == "running" and starting[0] > 0 else [dev]
            starting[0] -= 1
        elif m == "getListOfAudioDevices": r = listing
        elif m == "setMetronome":
            if not st["stuck"]: st["metronome"] = bool(p.get("enabled"))
            r = True
        elif m == "getMetronome": r = [{"enabled": st["metronome"], "bpm": 120}]
        elif m == "getActivationInfo": r = [{"status": 1 if st["active"] else 0, "addons": [], "error_msg": ""}]
        elif m == "getListOfPresets": r = [{"name": "Romantic Cathedral", "instr": "Organ", "class": "Organ", "license_status": "ok"}]
        elif m == "activate":
            if p.get("serial") == "GOOD-1234-5678": st["active"] = True; r = True
            else: err = {"code": 1, "message": "invalid serial " + str(p.get("serial"))}
        elif m == "quit": r = True
        else: err = {"code": -32601, "message": "Method not found"}
        b = json.dumps({"jsonrpc": "2.0", "id": q.get("id"), **({"error": err} if err else {"result": r})}).encode()
        self.send_response(200); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
        if m == "quit":
            if prefs:
                out = open(prefs).read() if os.path.isfile(prefs) else '<?xml version="1.0"?>\n<PROPERTIES>\n</PROPERTIES>\n'
                if st["active"]:
                    out = out.replace("</PROPERTIES>", '  <VALUE name="LKey" val="ACTIVATED"/>\n</PROPERTIES>', 1)
                out = re.sub(r'[ \t]*<VALUE name="audio-setup"[^>]*/>\n?', "", out)
                out = out.replace("</PROPERTIES>", '  <VALUE name="audio-setup" val="ITS-OWN"/>\n</PROPERTIES>', 1)
                open(prefs, "w").write(out)
            import threading; threading.Thread(target=srv.shutdown).start()
srv = HTTPServer(("127.0.0.1", port), H)
srv.serve_forever()
"""

if POSIX:
    import urllib.request
    import pianoteq_live as L  # noqa: E402
    urllib.request.install_opener(urllib.request.build_opener())   # built on the real platform: a patched «win32» would reach for Windows' certificate store
    WIN_LIST = [{"devices": ["Speakers (High Definition Audio Device)"], "type": "Windows Audio"},      # the VM round's own, word for word (27.11.2026)
                {"devices": ["Speakers (High Definition Audio Device)"], "type": "Windows Audio (Exclusive Mode)"},
                {"devices": ["Speakers (High Definition Audio Device)"], "type": "Windows Audio (Low Latency Mode)"},
                {"devices": ["Primary Sound Driver", "Speakers (High Definition Audio Device)"], "type": "DirectSound"}, {"type": "ASIO"}]
    ASIO_ONLY = [{"type": "ASIO", "devices": ["Focusrite USB ASIO"]}]
    MAC_LIST = [{"type": "CoreAudio", "devices": ["BlackHole 2ch", "MacBook Pro Speakers"]}]

    def rows_of(log):
        return [json.loads(x) for x in log.read_text().splitlines()]

    def attempt(fn):
        try:
            fn()
            return ""
        except RuntimeError as e:
            return str(e)

    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        kit, log = d / "kit", d / "fake.log"
        (kit / "user").mkdir(parents=True)
        (kit / "tmp").mkdir()
        fake = touch(kit / "fake-modartt", 0o755, FAKE.replace("PYTHON", sys.executable))
        (kit / "user" / "pianoteq.json").write_text(json.dumps({"path": str(fake)}))
        os.environ["FAKE_LOG"] = str(log)
        USER = ('<?xml version="1.0"?>\n<PROPERTIES>\n  <VALUE name="audio-setup" val="MINE"/>\n  <VALUE name="voices" val="256"/>\n'
                '  <VALUE name="midi-setup">\n    <midi-setup listen-all="1"/>\n  </VALUE>\n</PROPERTIES>\n')
        prof0 = M._profiler
        for plat, appdata in (("win32", d / "AppData/Roaming"), ("darwin", None)):
            home = d / ("home-" + plat)
            prefs_dir = appdata / "Modartt" if appdata else home / "Library/Preferences"
            upref = touch(prefs_dir / "Pianoteq93.prefs", 0o600, USER)
            want = ("Windows Audio", "Speakers (High Definition Audio Device)") if plat == "win32" else ("CoreAudio", "MacBook Pro Speakers")
            first = ["Windows Audio", ""] if plat == "win32" else None             # the VM round: Windows' first copy names a type with no device
            for k_, v_ in ((("FAKE_NODEV_TYPE", "ASIO"), ("FAKE_STARTED", "4")) if plat == "win32" else ()):
                os.environ[k_] = v_
            os.environ["FAKE_LIST"] = json.dumps(WIN_LIST if plat == "win32" else MAC_LIST)
            M._profiler = lambda *a, **k: type("R", (), {"stdout": json.dumps({"SPAudioDataType": [{"_items": [
                {"_name": "MacBook Pro Speakers", "coreaudio_default_audio_output_device": "spaudio_yes"}]}]})})()
            L._OUT.clear()
            envs = {"HOME": home, **({"APPDATA": appdata} if appdata else {})}
            with Platform(plat, home, **envs):
                log.write_text("")
                s = L.status(kit)
                rows = rows_of(log)
                starts = [r for r in rows if "argv" in r]
                said = [r["method"] for r in rows if "method" in r]
                check(f"{plat}: status answers from a server on the system's output (installed, its version, presets counted)",
                      s.get("installed") and s.get("version") == "2.1.2" and s.get("presets") == {"total": 1, "full": 1} and s.get("prefs") is True, s)
                check(f"{plat}:   the first start opened no device (" + ("«Windows Audio» named with no device, never the program's own ASIO: the VM round"
                      if first else "no audio setup, as Organteq did on Linux") + "), so an output was named and it started again",
                      len(starts) == 2 and starts[0]["dev"]["status"] == "stopped" and starts[0]["named"] == first
                      and (starts[0]["dev"]["device_type"] == "Windows Audio" if first else not starts[0]["audio_setup"])
                      and tuple(starts[1]["named"] or ()) == want and starts[1]["dev"]["status"] == "running", starts)
                check(f"{plat}:   asked its own list of devices once, between the two", said.count("getListOfAudioDevices") == 1
                      and said.index("getListOfAudioDevices") < [i for i, x in enumerate(said) if x == "list"][1], said)
                check(f"{plat}:   both copies: no audio setup of the user's, no MIDI input, no ALSA", all(x.get("listen_off") and not x.get("alsa")
                      and "--prefs" in x["argv"] and x.get("named") in (first, list(want)) for x in starts), starts)
                second = said[[i for i, x in enumerate(said) if x == "list"][1]:]
                once = [x for i, x in enumerate(second) if not (x == "getAudioDeviceInfo" and i and second[i - 1] == x)]
                check(f"{plat}:   its metronome turned off and asked back before anything else", once[:4] == ["list", "getAudioDeviceInfo", "setMetronome", "getMetronome"], second)
                if first:
                    check("win32:   the device asked again while it said «started», until «running» (the VM round: Organteq said «started» four times)",
                          second[:6] == ["list"] + ["getAudioDeviceInfo"] * 5, second)
                check(f"{plat}:   nothing that plays was asked", not set(said) - L.QUIET, set(said) - L.QUIET)
                check(f"{plat}:   the user's preferences not written by the server", upref.read_text() == USER)
                L.Server(kit).stop()
                log.write_text("")
                L.status(kit)
                starts = [r for r in rows_of(log) if "argv" in r]
                check(f"{plat}: the next start names the output chosen before: one start", len(starts) == 1 and tuple(starts[0]["named"] or ()) == want, starts)
                L.Server(kit).stop()
                if plat == "win32":
                    L._OUT.clear()
                    os.environ["FAKE_NODEV_OPENS"] = "ASIO|Focusrite USB ASIO"
                    log.write_text("")
                    L.status(kit)
                    starts = [r for r in rows_of(log) if "argv" in r]
                    check("win32: a program that would open ASIO by itself with no audio setup is never left that choice: «Windows Audio» named, then its speakers",
                          len(starts) == 2 and all(x["audio_setup"] for x in starts) and starts[0]["named"] == first
                          and starts[0]["dev"]["device_type"] == "Windows Audio" and tuple(starts[1]["named"] or ()) == want, starts)
                    L.Server(kit).stop()
                    os.environ.pop("FAKE_NODEV_OPENS")
                    L._OUT.clear()
                    os.environ["FAKE_EMPTY_OPENS"] = "Windows Audio|Speakers (High Definition Audio Device)"
                    log.write_text("")
                    L.status(kit)
                    starts = [r for r in rows_of(log) if "argv" in r]
                    check("win32: a JUCE that opened Windows Audio's default by itself on the type named: used as it is, one start", len(starts) == 1
                          and starts[0]["named"] == first and starts[0]["dev"]["status"] == "running", starts)
                    L.Server(kit).stop()
                    os.environ.pop("FAKE_EMPTY_OPENS")
                    L._OUT.clear()
                    os.environ["FAKE_LIST"] = json.dumps(ASIO_ONLY)
                    said = attempt(lambda: L.status(kit))
                    check("win32: only ASIO listed: the server stopped, nothing named", "lists no other output" in said and L._SRV["proc"] is None, said)
                    os.environ["FAKE_LIST"] = json.dumps(WIN_LIST)
                L._OUT.clear()
                os.environ["FAKE_STUCK"] = "1"
                said = attempt(lambda: L.status(kit))
                check(f"{plat}: a metronome that stays on: the server stopped, not used", "metronome did not turn off" in said and L._SRV["proc"] is None, said)
                os.environ.pop("FAKE_STUCK")
                L._OUT.clear()
                os.environ["FAKE_DEV"] = "stopped"
                said = attempt(lambda: L.status(kit))
                check(f"{plat}: an engine that runs on no output, even named: the server stopped (no setting would reach a render)",
                      "did not start on the system's output" in said and L._SRV["proc"] is None, said)
                os.environ.pop("FAKE_DEV")
                # activate(), off Linux: a copy with no device and no MIDI input; the user's file untouched on a refusal
                log.write_text("")
                r = L.activate(kit, "WRONG-0000-0000")
                rows = rows_of(log)
                start = next((x for x in rows if "argv" in x), {})
                check(f"{plat}: activate(): the same RPC, the refusal said without the serial, no ALSA, run on a copy (--prefs) with no device and no MIDI input"
                      + (" («Windows Audio» named with no device, never ASIO: the VM round)" if first else ""),
                      r.get("said") and "WRONG" not in r["said"] and "activate" in [x.get("method") for x in rows] and start and not start.get("alsa")
                      and "--prefs" in start.get("argv", []) and str(prefs_dir) not in " ".join(start.get("argv", []))
                      and (start.get("named") == first and start["dev"]["device_type"] == "Windows Audio" if first else not start.get("audio_setup"))
                      and start.get("listen_off") and start["dev"]["status"] == "stopped", (r.get("said"), start))
                check(f"{plat}:   its metronome turned off, nothing that plays asked", "setMetronome" in [x.get("method") for x in rows]
                      and not {x.get("method") for x in rows if "method" in x} - L.QUIET)
                check(f"{plat}:   refused: the user's preferences byte for byte as they were", upref.read_text() == USER)
                log.write_text("")
                r = L.activate(kit, "GOOD-1234-5678")
                ut = upref.read_text()
                check(f"{plat}: activated: the activation written back into the user's own preferences file", 'name="LKey"' in ut and not r.get("said"), r.get("said"))
                check(f"{plat}:   with the user's own audio setup and MIDI input as they were, the rest kept", 'val="MINE"' in ut and "ITS-OWN" not in ut
                      and 'listen-all="1"' in ut and 'listen-all="0"' not in ut and '<VALUE name="voices" val="256"/>' in ut and ut.count('name="audio-setup"') == 1
                      and ut.rstrip().endswith("</PROPERTIES>"), ut)
                check(f"{plat}:   the serial in no answer and no command line", "GOOD-1234-5678" not in json.dumps(r) and "GOOD-1234-5678" not in log.read_text())
                check(f"{plat}:   its folder of the moment gone", not list((kit / "tmp" / "pianoteq-live").glob("act-*")))
                upref.unlink()
                r = L.activate(kit, "GOOD-1234-5678")
                fresh = prefs_dir / "Pianoteq21.prefs"
                check(f"{plat}: no preferences yet: written as the program names its own (<Name><major><minor>.prefs from its version), 0600, with no audio setup of ours",
                      fresh.is_file() and 'name="LKey"' in fresh.read_text() and "ITS-OWN" not in fresh.read_text() and "midi-setup" not in fresh.read_text()
                      and (fresh.stat().st_mode & 0o777) == 0o600, fresh.read_text() if fresh.is_file() else "none")
                fresh.unlink()
                L.Server(kit).stop()
            for k_ in ("FAKE_NODEV_TYPE", "FAKE_STARTED"):
                os.environ.pop(k_, None)
        M._profiler = prof0
else:
    print("skip: the fake server is a #! script (POSIX only); the finder's and the copy's checks above ran")

print(("FAILED " if fails else "all passed ") + str(fails))
sys.exit(1 if fails else 0)
