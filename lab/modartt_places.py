"""HERESY 3040 (Viktor 26.11.2026: «У нас под Линукс всё прикручено, а вот под Винду и Мак — нет… прикрути всё это и для Виндоуз с Маком, плиз»):
where Modartt's programs (Pianoteq, Organteq, Airteq) and their preferences live, on each platform, in one place. The step (builtin_steps/ruach/
pianoteq.py: find_modartt, own_prefs) and the live module (pianoteq_live.py: find, _prefs_copy, status, activate, the catalog's key) ask here, so
the rule is written once.

The order, on every platform: user/<slug>.json {"path": …} first, then models/refiner/instruments/<slug>*/, then the platform's own places, then the
PATH. A bought copy and the free trial are found alike (the trial installs under the same names). Of several versions the newest is taken.

  · Linux, proved since 1970: the tarball's <slug>*/**/{x86-64bit,arm-64bit}/<program>, ~/<slug>*, ~/<Name>*; preferences in ~/.config/Modartt/;
    its data (packs it downloads, user presets) in ~/.local/share/Modartt/<Name>/. Byte for byte the rule it had.
  · Windows, read 26.11.2026 from Modartt's Inno Setup installers and measured in the VM round of 27.11.2026 (Windows 11, the trials of Organteq
    2.1.2, Airteq 1.0.2 and Pianoteq 9.3.1 through Modartt's own installers): the program at %ProgramFiles%\\Modartt\\<Name N>\\<Name N>.exe
    (Organteq 2\\Organteq 2.exe, Pianoteq 9\\Pianoteq 9.exe, Airteq\\Airteq.exe without a number), a trial under the bought one's names. The
    installers install for all users only (Inno's administrative install mode and a UAC consent even with /CURRENTUSER: they also write VST3 and
    AAX into Common Files), so %ProgramFiles(x86)% and %LOCALAPPDATA%\\Programs\\Modartt\\ are looked in but were never seen filled. Its data in
    %APPDATA%\\Modartt\\<Name>\\ (seen: a saved preset's file in %APPDATA%\\Modartt\\<Name>\\Presets\\<bank>\\, by the program's own word).
    Preferences in %APPDATA%\\Modartt\\ (JUCE's place for the folder «Modartt»): not seen filled, as the round started the programs only on a
    --prefs copy, and they wrote no .prefs there. No execute bit is asked for: Windows has none.
  · macOS, read 26.11.2026 from the .dmg (its «Install <Name N>.app» unpacks a .pkg into /Applications/<Name N>/), never run on a Mac: the program at
    /Applications/<Name N>/<Name N>.app/Contents/MacOS/<Name N> (and ~/Applications, and an .app put straight into either); preferences in
    ~/Library/Preferences/ (the binary names «Preferences»), with ~/Library/Preferences/Modartt/ and ~/Library/Application Support/Modartt/ looked
    at too, as this is read from strings, not seen; its data in ~/Library/Application Support/Modartt/<Name>/. UNVERIFIED until a real Mac runs it
    (a tester's first run).

Of the preferences the newest <Name>*.prefs is taken (Pianoteq 9.3 names its file Pianoteq93.prefs and reads a 9.2 copy with its activation:
measured on Linux 26.11.2026). Nothing here reads what is inside them.

The review's fixes (26.11.2026): Modartt's own installers (pianoteq_trial_v931.exe, organteq_trial_v212.exe…) left in the Studio's instruments folder
are never taken for the program (Windows' glob ignores case, so «Pianoteq*.exe» matches them there); the packs' folder off Linux is the product's
own folder or its .app, never /Applications or a folder of the user's; default_output() gives the macOS system's default output by name, for the
server's copy of the preferences (pianoteq_live._pick_output), read from Apple's system_profiler and UNVERIFIED on a real Mac.

    system() · find(kit, slug) · prefs_dirs(name) · prefs_files(name) · data_dir(name) · pack_root(binary) · default_output() · install_hint(slug)"""
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import paths                       # HERESY 2330: where the weights live

PRODUCTS = {"pianoteq": "Pianoteq", "organteq": "Organteq", "airteq": "Airteq"}
LINUX_EXE = {"pianoteq": "Pianoteq *", "organteq": "Organteq *", "airteq": "Airteq"}   # the tarball's program (Airteq 1.0 has no number in it)
MAC_APPLICATIONS = Path("/Applications")      # a name, so the tests can put a tree of their own there
# Inno's unins000.exe beside the program, and Modartt's installers themselves (pianoteq_trial_v931.exe, organteq_trial_v212.exe, pianoteq_setup_v931.exe,
# pianoteq_stage_v931.exe): the review's fixes, as Windows' glob ignores case and «Pianoteq*.exe» takes «pianoteq_trial_v931.exe» there
NOT_PROGRAM = re.compile(r"(?i)unins|setup|install|trial_v|_v\d")
_which = shutil.which                          # a name, so the tests on Linux never run Windows' PATHEXT search
_profiler = subprocess.run                     # a name, so the tests give macOS' system_profiler answer of their own


def system():
    """linux, windows or macos: the platform this lab runs on (sys.platform read each time, so a test may change it)."""
    p = sys.platform
    return "windows" if p.startswith("win") else "macos" if p == "darwin" else "linux"


def _home():
    return Path.home()


def _natural(p):
    """Pianoteq 10 after Pianoteq 9 (a plain sort puts «10» before «9»)."""
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", str(p))]


def _env(name, default=None):
    v = os.environ.get(name) or ""
    return Path(v) if v else default


def _appdata():
    return _env("APPDATA", _home() / "AppData" / "Roaming")


def prefs_dirs(name):
    """The folders where this platform's Modartt program keeps its <Name><version>.prefs (the activation lives in it)."""
    s = system()
    if s == "windows":
        return [_appdata() / "Modartt"]
    if s == "macos":
        lib = _home() / "Library"
        return [lib / "Preferences", lib / "Preferences" / "Modartt", lib / "Application Support" / "Modartt"]
    return [_home() / ".config" / "Modartt"]


def prefs_files(name):
    """This product's preferences files here, the newest first."""
    found = [q for d in prefs_dirs(name) for q in d.glob(f"{name}*.prefs")]
    return sorted(found, key=lambda q: q.stat().st_mtime, reverse=True)


def data_dir(name):
    """Where the program keeps its own data: the collections it downloads (Addons) and the user's presets (Presets/<bank>)."""
    s = system()
    if s == "windows":
        return _appdata() / "Modartt" / name
    if s == "macos":
        return _home() / "Library" / "Application Support" / "Modartt" / name
    return _home() / ".local" / "share" / "Modartt" / name


def _own(folder, stem):
    """A folder of the product's own: named as its program or its product (Pianoteq 9 holding Pianoteq 9.exe, pianoteq, Organteq Trial 2)."""
    first = re.split(r"[\s_.-]+", stem.strip())[0].lower()
    return bool(first) and folder.name.lower().startswith(first)


def pack_root(binary):
    """The folder whose .ptq packs belong to this program (the catalog's key reads them): on Linux the tarball's top (as since 1977); off Linux the
    product's own folder (Program Files\\Modartt\\Pianoteq 9, /Applications/Pianoteq 9), else on macOS the .app itself, else None: never Program Files,
    /Applications or a folder of the user's whole (the review's fixes: an .app put straight into /Applications would have had all of it read on
    every status)."""
    b = Path(binary)
    s = system()
    if s == "linux":
        return b.parents[2]
    if s == "macos":
        app = next((q for q in b.parents if q.suffix == ".app"), None)
        if app is not None:
            return app.parent if _own(app.parent, app.stem) else app
    return b.parent if _own(b.parent, b.stem) else None


def default_output():
    """macOS: the name of the system's default output, as Apple's system_profiler SPAudioDataType -json marks it
    (coreaudio_default_audio_output_device: spaudio_yes); None elsewhere, or when it cannot be read (pianoteq_live then names CoreAudio's first
    output, to which no note is sent either). UNVERIFIED on a real Mac: the keys are Apple's, not seen here."""
    if system() != "macos":
        return None
    try:
        r = _profiler(["system_profiler", "SPAudioDataType", "-json"], capture_output=True, text=True, timeout=20)
        j = json.loads(r.stdout or "{}")
    except (OSError, ValueError, subprocess.SubprocessError):
        return None
    for top in (j.get("SPAudioDataType") or []) if isinstance(j, dict) else []:
        for it in (top.get("_items") or []) if isinstance(top, dict) else []:
            if isinstance(it, dict) and it.get("coreaudio_default_audio_output_device") == "spaudio_yes" and it.get("_name"):
                return str(it["_name"])
    return None


def _program_dirs():
    """Windows: the Modartt folders an installer writes into, each once."""
    out = []
    for base in (_env("ProgramFiles", Path("C:/Program Files")), _env("ProgramW6432"), _env("ProgramFiles(x86)"),
                 (_env("LOCALAPPDATA") / "Programs") if _env("LOCALAPPDATA") else None):
        if base is not None and base / "Modartt" not in out:
            out.append(base / "Modartt")
    return out


def _runs(p):
    """A file that is the program: on Windows any file (no execute bit there), elsewhere one this user may run."""
    return p.is_file() and (system() == "windows" or os.access(p, os.X_OK))


def _first(cands):
    for b in sorted(set(cands), key=_natural, reverse=True):     # the newest version first
        if _runs(b) and b.suffix.lower() not in (".so", ".lv2", ".vst3", ".dll", ".dylib", ".component", ".aaxplugin", ".plist") and not NOT_PROGRAM.search(b.name):
            return b
    return None


def looked(kit, slug):
    """The places this platform looks in, as a person reads them (for «not found» messages and the VM round)."""
    name, s = PRODUCTS[slug], system()
    out = [f"user/{slug}.json", f"{paths.REFINER_INSTRUMENTS}/{slug}*/"]
    if s == "windows":
        out += [str(d / f"{name}*" / f"{name}*.exe") for d in _program_dirs()]
    elif s == "macos":
        out += [str(a / f"{name}*" / f"{name}*.app") for a in (MAC_APPLICATIONS, _home() / "Applications")]
    else:
        out += [f"~/{slug}*", f"~/{name}*"]
    return out + ["PATH"]


def find(kit, slug):
    """The program of this Modartt product installed here, or None (the order in the module's words above)."""
    name, s = PRODUCTS[slug], system()
    cfg = Path(kit) / "user" / f"{slug}.json"
    if cfg.is_file():
        try:
            p = Path(os.path.expanduser(str(json.loads(Path(cfg).read_text(encoding="utf-8")).get("path") or "")))
            if p.is_file() and (s == "windows" or os.access(p, os.X_OK)):
                return p
        except (OSError, ValueError):
            pass
    ours = sorted(paths.at(paths.REFINER_INSTRUMENTS, kit).glob(f"{slug}*"))
    if s == "linux":                                 # 1970's rule, as it was
        roots = ours + sorted(_home().glob(f"{slug}*")) + sorted(_home().glob(f"{name}*"))
        for root in roots:
            for arch in ("x86-64bit", "arm-64bit"):
                for b in sorted(root.glob(f"**/{arch}/{LINUX_EXE[slug]}"), reverse=True):   # the newest version first; its .lv2 and .vst3 are folders, its .so a plugin
                    if b.is_file() and b.suffix not in (".so", ".lv2", ".vst3") and os.access(b, os.X_OK):
                        return b
    elif s == "windows":
        for root in ours:                            # a copy of the installed folder under the Studio's own
            b = _first(root.glob(f"**/{name}*.exe"))
            if b:
                return b
        for d in _program_dirs():
            b = _first(d.glob(f"{name}*/{name}*.exe")) if d.is_dir() else None
            if b:
                return b
    else:
        inner = f"{name}*.app/Contents/MacOS/{name}*"
        for root in ours:
            b = _first(root.glob(f"**/{inner}"))
            if b:
                return b
        for apps in (MAC_APPLICATIONS, _home() / "Applications"):
            b = _first(list(apps.glob(f"{name}*/{inner}")) + list(apps.glob(inner))) if apps.is_dir() else None
            if b:
                return b
    for n in (slug, name):
        try:
            w = _which(n)
        except Exception:  # noqa: BLE001 — a PATH search that cannot run here finds nothing
            w = None
        if w:
            return Path(w)
    return None


def install_hint(slug):
    """Off Linux, what to do when the program is not found (Linux keeps each caller's own words of 1970/1977)."""
    name, s = PRODUCTS[slug], system()
    tail = f", or name its program in user/{slug}.json {{\"path\": …}} (the guide: {name})"
    if s == "windows":
        return (f"install the one you bought (or its free trial from modartt.com) with Modartt's installer and activate it: the Studio looks in "
                f"Program Files\\Modartt\\{name}*\\ and AppData\\Local\\Programs\\Modartt\\{name}*\\" + tail)
    if s == "macos":
        return (f"install the one you bought (or its free trial from modartt.com) with Modartt's installer and activate it: the Studio looks in "
                f"/Applications/{name}*/ and ~/Applications/" + tail)
    return f"unpack the one you bought (or its trial) from modartt.com into {paths.REFINER_INSTRUMENTS}/{slug}/" + tail
