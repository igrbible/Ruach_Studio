#!/usr/bin/env python3
"""DAW Ф4 · 06, stage A (2.2.0, In the Making; dark until Engine → Defaults → «DAW: next features»): plugins of others in the Studio, offline, as a
step on a sound. Viktor 28.11.2026: «хотелось бы иметь полную плагиновую коннективити между Bitwig/REAPER DAW и нашим DAW, а также нодами Огранщика»;
29.11 «Тебе карты в руки». The Refiner's step «Plugin (VST3, LV2)» (builtin_steps/ruach/vst.py) runs one plugin over one file: a link of the DAW's
chain on a lane, a bus or the master (3122), its result a version.

Where plugins are looked for (the user installs them; the Studio ships none):
    the Studio's user/audio-plugins/, then the system's own folders: ~/.vst3, /usr/lib/vst3, /usr/local/lib/vst3 (VST3); ~/.lv2, /usr/lib/lv2,
    /usr/local/lib/lv2, /usr/lib/<machine>-linux-gnu/lv2 (LV2); ~/.clap, /usr/lib/clap (CLAP, listed, not hosted yet); and the folders of
    RUACH_AUDIO_PLUGINS (os.pathsep between them).
A plugin is named by its place, never by the home folder: «user/audio-plugins/X.vst3», «~/.vst3/X.vst3», «/usr/lib/lv2/x.lv2», and inside a bundle
of several by «#» and its name («…/lsp-plugins.vst3#LSP Parametric Equalizer x8 Stereo», «…/lsp-plugins.lv2#http://lsp-plug.in/plugins/lv2/…»).
A name that is not under one of those places is refused: the page never makes the lab load a path of its choosing.

Before anything of a plugin runs: its bundle passes vst_audit.py (a bundle that fails is never loaded), and it runs only in a process of its own
inside vst_sandbox.py (no network for it or anything it starts). One process a call: a plugin that crashes takes its own process with it, never
the lab («упал плагин, жива Студия»): its signal is said, nothing is made, and the crash is written down (user/audio-plugins-crashed.json, by
the bundle as it is then): the listing says it, and it is not loaded again until it is audited anew (reaudit) or installed anew (its files change).

    VST3   pedalboard (Spotify, GPL-3.0; lab/requirements-plugins.txt, into lab/requirements.txt with 2.2.0) in the worker: its parameters as knobs
           (a float in its own units within its bounds, a choice among its values, a switch), its raw state (the plugin's own bytes) read and
           set back byte for byte
    LV2    ffmpeg's lv2 filter in the sandbox, LV2_PATH holding that one bundle: its control ports as knobs, read from its .ttl (nothing runs to
           list them); a gain in «G» shown in dB. A plugin whose knobs are LV2 parameters (JUCE's) has no ports ffmpeg can set: said, its VST3 named
    CLAP   HERESY 3266: the Studio's own host (build/clap-host/ruach-clap-host.c on the CLAP SDK, MIT; built apart by build/clap-host/build.sh
           into build/build-clap-host/, never shipped built), run in the sandbox as ffmpeg is for LV2: its plugins listed from its factory, its
           knobs from its params (a number within its bounds, a choice by its stepped values' own words, a switch), the knobs set at the first
           sample, its latency taken out; no raw state carried yet. Not built here: listed, said, not hosted

    python3 lab/vst_host.py list                        the plugins here, each with its audit, as JSON
    python3 lab/vst_host.py info NAME                   its knobs and state, as JSON (the plugin loaded in the sandbox)
    python3 lab/vst_host.py reaudit NAME                a plugin that crashed audited anew, its crash on record dropped
    python3 lab/vst_host.py worker                      the sandboxed worker: a request as JSON on stdin, its answer the last line on stdout
"""
import base64
import glob
import json
import os
import re
import signal
import subprocess
import sys
import tempfile
import threading
import time
import zlib
from pathlib import Path

import vst_audit
import vst_sandbox

HERE = Path(__file__).resolve().parent
KIT = HERE.parent
USER_DIR = "user/audio-plugins"
CRASH_ENV = "RUACH_VST_SELFTEST_SEGV"        # the test's own plugin crash: the worker kills itself with SIGSEGV once the plugin is loaded
RAW_MAX = 4 * 1024 * 1024                    # a plugin's raw state, at most (decompressed)
RAW_TEXT_MAX = 16 * 1024                     # HERESY 3262: its packed text («z:» and base64) a link of the page keeps, at most (a step's text field holds 20 000 characters)
_AUDIT = {}                                  # {(path, mtime): verdict}
CRASHED = "audio-plugins-crashed.json"       # in the Studio's user/: the plugins that crashed, never loaded again until audited anew
STATE_ENV = "RUACH_VST_STATE"                # a folder of its own for that record (a test's), the Studio's user/ when not set
CLAP_ENV = "RUACH_CLAP_HOST"                 # HERESY 3266: the CLAP host's binary, when not the one build/clap-host/build.sh makes
_CLAP = {}                                   # {(path, mtime): [the bundle's plugins]}
_CRASH_LOCK = threading.Lock()
_FF = {}


def places(kit=KIT):
    """[(format, folder, shown)]: where plugins are looked for, in order; shown is how a name starts (never the home folder itself)."""
    home = Path.home()
    out = [("any", Path(kit) / USER_DIR, USER_DIR)]
    mach = os.uname().machine if hasattr(os, "uname") else ""
    for fmt, dirs in (("vst3", ["~/.vst3", "/usr/lib/vst3", "/usr/local/lib/vst3"]),
                      ("lv2", ["~/.lv2", "/usr/lib/lv2", "/usr/local/lib/lv2", f"/usr/lib/{mach}-linux-gnu/lv2"]),
                      ("clap", ["~/.clap", "/usr/lib/clap"])):
        for d in dirs:
            out.append((fmt, home / d[2:] if d.startswith("~/") else Path(d), d))
    for i, d in enumerate([x for x in os.environ.get("RUACH_AUDIO_PLUGINS", "").split(os.pathsep) if x.strip()]):
        out.append(("any", Path(d).expanduser(), str(Path(d).expanduser())))
    return out


def _shown(path, kit=KIT):
    """The plugin's name from its path: by the place it is under (the first that holds it)."""
    p = Path(path)
    for _fmt, folder, shown in places(kit):
        try:
            rel = p.relative_to(folder)
        except ValueError:
            continue
        return shown.rstrip("/") + ("" if rel.as_posix() == "." else "/" + rel.as_posix())
    return ""


def resolve(name, kit=KIT):
    """(bundle path, inner name) for a plugin's name, or ValueError with why: only a bundle under one of the places, three folders down at most."""
    name = str(name or "").strip()
    if not name:
        raise ValueError("no plugin chosen")
    head, _, inner = name.partition("#")
    for _fmt, folder, shown in places(kit):
        pre = shown.rstrip("/") + "/"
        if head.startswith(pre):
            rel = head[len(pre):]
            parts = [x for x in rel.split("/") if x]
            if not parts or len(parts) > 3 or any(x in ("..", ".") for x in parts):
                raise ValueError(f"not a plugin's name: {head}")
            p = folder.joinpath(*parts)
            if not vst_audit.kind(p):
                raise ValueError(f"not a .vst3, .lv2 or .clap bundle: {head}")
            if not p.exists():
                raise ValueError(f"the plugin is not there any more: {head}")
            return p, inner
    raise ValueError(f"not under a folder the Studio looks in for plugins: {head}")


def _stamp(path):
    """The bundle's files' newest time: a bundle installed again or changed is another bundle, audited anew."""
    p = Path(path)
    try:
        return max([p.stat().st_mtime] + [q.stat().st_mtime for q in p.rglob("*") if q.is_file()][:2000]) if p.is_dir() else p.stat().st_mtime
    except OSError:
        return 0


def audit(path):
    """The bundle's audit (vst_audit), kept while the bundle's files keep their time."""
    p = Path(path)
    key = (str(p), _stamp(p))
    if key not in _AUDIT:
        _AUDIT[key] = vst_audit.audit(p)
    return _AUDIT[key]


# ── a plugin that crashed: said in the listing, never loaded again until it is audited anew ─────────────────────────────────────────────
def _crash_file(kit=KIT):
    d = os.environ.get(STATE_ENV, "").strip()
    return Path(d) / CRASHED if d else Path(kit) / "user" / CRASHED


def _crashes(kit=KIT):
    try:
        d = json.loads(_crash_file(kit).read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def crashed(path, kit=KIT):
    """The crash on record for this bundle as it is now ({signal, when, by}), or None: a record of the bundle before it changed holds no more."""
    r = _crashes(kit).get(str(Path(path).resolve()))
    return r if isinstance(r, dict) and r.get("stamp") == _stamp(path) else None


def mark_crashed(path, sig, kit=KIT, by=""):
    """Writes the crash down for the bundle as it is now; said when it cannot be written (the crash itself is said either way)."""
    with _CRASH_LOCK:
        d = _crashes(kit)
        d[str(Path(path).resolve())] = {"signal": sig, "when": time.strftime("%Y-%m-%d %H:%M"), "stamp": _stamp(path), "by": str(by)[:120]}
        f = _crash_file(kit)
        try:
            f.parent.mkdir(parents=True, exist_ok=True)
            tmp = f.with_name(f.name + ".tmp")
            tmp.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
            os.replace(tmp, f)
        except OSError as e:
            print(f"vst_host: the crash of {Path(path).name} could not be written down: {e.strerror or e}", file=sys.stderr)


def reaudit(name, kit=KIT):
    """The plugin audited anew: its crash on record dropped, its files read again; its verdict, or ValueError when it is not here."""
    path, _inner = resolve(name, kit)
    with _CRASH_LOCK:
        d = _crashes(kit)
        if d.pop(str(path.resolve()), None) is not None:
            f = _crash_file(kit)
            tmp = f.with_name(f.name + ".tmp")
            tmp.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
            os.replace(tmp, f)
    for k in [k for k in _AUDIT if k[0] == str(path)]:
        _AUDIT.pop(k, None)
    return audit(path)


def _crash_words(path, c):
    return (f"«{path.stem}» crashed ({c['signal']}) on {c['when']} and is not loaded again until it is audited anew "
            f"(POST /lab/vst/reaudit {{\"plugin\": …}}, or python3 lab/vst_host.py reaudit NAME)")


def venv_python(kit=KIT):
    """The Studio's .venv Python, which holds pedalboard (winx.venv_python: bin/python, Scripts\\python.exe on Windows); this Python when none."""
    import winx                    # the 2.1.0 cut: test_windows_posix_2934's lock, no bin/python of its own
    p = Path(winx.venv_python(Path(kit)))
    return p if p.exists() else Path(sys.executable)


def has_pedalboard(kit=KIT):
    k = Path(kit)
    return bool(glob.glob(str(k / ".venv" / "lib" / "python3*" / "site-packages" / "pedalboard" / "__init__.py")) or
                (k / ".venv" / "Lib" / "site-packages" / "pedalboard" / "__init__.py").exists())


def ffmpeg_lv2():
    """'' when ffmpeg here has its lv2 filter, else why not."""
    if "why" not in _FF:
        try:
            out = subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20, stdin=subprocess.DEVNULL).stdout
            _FF["why"] = "" if re.search(r"^\s*\S+\s+lv2\s", out, re.M) else "this ffmpeg is built without its lv2 filter"
        except (OSError, subprocess.SubprocessError):
            _FF["why"] = "no ffmpeg here"
    return _FF["why"]


def hosted(fmt, kit=KIT):
    """'' when the Studio can run a plugin of this format here, else why not, in words."""
    sb = vst_sandbox.supported()
    if sb:
        return sb
    if fmt == "vst3":
        return "" if has_pedalboard(kit) else "pedalboard is not in the Studio's .venv: .venv/bin/pip install -r lab/requirements-plugins.txt"
    if fmt == "lv2":
        return ffmpeg_lv2()
    if fmt == "clap":                                   # HERESY 3266: the Studio's own host, when it is built here
        return "" if os.access(clap_host(kit), os.X_OK) else ("CLAP is listed, not hosted here: the Studio's CLAP host is not built "
                                                              "(bash build/clap-host/build.sh, with the CLAP SDK's headers)")
    return "not a plugin format the Studio knows"


def clap_host(kit=KIT):
    """HERESY 3266: the CLAP host's binary (RUACH_CLAP_HOST, else build/build-clap-host/ruach-clap-host)."""
    return Path(os.environ.get(CLAP_ENV) or Path(kit) / "build" / "build-clap-host" / "ruach-clap-host")


def _clap(args, kit=KIT, timeout=120):
    """HERESY 3266: the CLAP host asked once, in the sandbox (no network for it or anything it loads); its JSON, or RuntimeError in words: its
    crash (written down by the bundle, as the VST3 worker's), its silence, its time, its own refusal."""
    cmd = [sys.executable, "-s", "-E", str(HERE / "vst_sandbox.py"), "exec", "--", str(clap_host(kit))] + [str(a) for a in args]
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, env=env, stdin=subprocess.DEVNULL, encoding="utf-8", errors="replace")
    except subprocess.TimeoutExpired:
        raise RuntimeError(f"the plugin did not finish in {timeout} s and was stopped; nothing was made") from None
    except OSError as e:
        raise RuntimeError(f"the CLAP host could not start: {e.strerror or e}") from None
    who = Path(str(args[1])).stem if len(args) > 1 else "CLAP"
    if p.returncode < 0:
        mark_crashed(args[1], _signal_name(p.returncode), kit, str(args[0]))
        raise RuntimeError(f"the plugin «{who}» crashed ({_signal_name(p.returncode)}) in its own process; nothing was made, and the Studio goes on")
    lines = [l for l in (p.stdout or "").strip().splitlines() if l.startswith("{")]
    try:
        ans = json.loads(lines[-1]) if lines else None
    except ValueError:
        ans = None
    if not isinstance(ans, dict):
        tail = " ".join((p.stderr or "").strip().splitlines()[-3:])[:300]
        raise RuntimeError(f"the plugin «{who}» said nothing that could be read (exit {p.returncode})" + (f": {tail}" if tail else ""))
    if not ans.get("ok"):
        raise ValueError(f"«{who}»: " + str(ans.get("error") or "the CLAP host refused")[:400])
    return ans


def clap_plugins(path, kit=KIT):
    """HERESY 3266: the plugins of a .clap bundle, from its own factory (in the sandbox), kept while its files keep their time."""
    key = (str(path), _stamp(path))
    if key not in _CLAP:
        _CLAP[key] = _clap(["list", path], kit, timeout=60)["plugins"]
    return _CLAP[key]


def _clap_pick(path, inner, kit=KIT):
    plugs = clap_plugins(path, kit)
    if not plugs:
        raise ValueError(f"«{path.stem}» holds no CLAP plugin")
    if inner:
        hit = [q for q in plugs if q["id"] == inner]
        if not hit:
            raise ValueError(f"«{path.stem}» holds no plugin {inner}")
        return hit[0], plugs
    return next((q for q in plugs if q.get("effect")), plugs[0]), plugs


def _clap_info(path, inner, kit=KIT):
    pick, plugs = _clap_pick(path, inner, kit)
    ans = _clap(["info", path, pick["id"]], kit, timeout=90)
    params = []
    for q in ans.get("params") or []:
        k = {"key": q["key"], "name": q["name"] if not q.get("module") else f"{q['module']} · {q['name']}", "unit": "", "kind": q["kind"]}
        if q["kind"] == "float":
            k.update(min=q["min"], max=q["max"], value=q["value"])
            if q.get("text"):                                  # the verifier's follow-up of 04.12: the plugin's words for its value, the page saying them beside a knob
                k["text"] = q["text"]                          # not set (never stale once set); a knob it keeps as 0..1 whose words it reads back is set in its
                k["words"] = bool(q.get("parse")) and q["min"] == 0 and q["max"] == 1   # words on the page («t:180 Hz»), the plugin reading them at the render
        elif q["kind"] == "bool":
            k["value"] = q["value"] >= 0.5
        else:
            k.update(choices=q.get("choices") or [], value=format(q["value"], "g"))
        params.append(k)
    return {"format": "clap", "name": pick["name"], "id": pick["id"], "names": [x["id"] for x in plugs], "params": params, "raw": "",
            "note": "" if pick.get("effect") or not pick.get("instrument") else f"«{pick['name']}» is an instrument: it plays notes, it does not work on a sound",
            "sandbox": {"seccomp": 2}}


def _clap_kv(path, values):
    """HERESY 3266: the knobs as the CLAP host takes them, «key=value»: a number, or «t:» and its words for a knob the plugin keeps normalised."""
    kv = []
    for k, v in (values or {}).items():
        if not re.fullmatch(r"\d{1,10}", str(k)):
            raise ValueError(f"«{path.stem}» has no knob {k}")
        v = 1 if v is True else 0 if v is False else v
        t = str(v).strip()
        if not t.startswith("t:"):
            try:
                t = repr(float(t))
            except ValueError:
                raise ValueError(f"{k}: not a number ({v!r})") from None
        kv.append(f"{k}={t}")
    return kv


def _clap_array(path, inner, x, sr, values, timeout, kit=KIT):
    """HERESY 3266, HERESY 3308: the CLAP plugin over x (float32 [frames, channels]) at sr in the sandbox: (y of x's shape, the host's answer,
    the plugin picked). Its latency taken out by the host, so y keeps x's length; another length is refused in words."""
    import numpy as np
    pick, _plugs = _clap_pick(path, inner, kit)
    kv = _clap_kv(path, values)
    with tempfile.TemporaryDirectory(prefix="ruach-clap-") as td:
        fi, fo = Path(td) / "in.f32", Path(td) / "out.f32"
        np.ascontiguousarray(x, dtype=np.float32).tofile(fi)
        ans = _clap(["render", path, pick["id"], int(sr), x.shape[1], fi, fo] + kv, kit, timeout=timeout)
        y = np.fromfile(fo, dtype=np.float32).reshape(-1, x.shape[1])
    if len(y) != len(x):
        raise RuntimeError(f"«{pick['name']}» gave back {len(y)} frames for {len(x)}; nothing was made")
    return y, ans, pick


def _render_clap(path, inner, src, dst, values, timeout, kit=KIT):
    """HERESY 3266: the CLAP plugin over the file src into dst (FLAC, 24 bits, its length and rate): the host in the sandbox reads and writes
    float32, the knobs set at the first sample (a number, or «t:» and its words for a knob the plugin keeps normalised)."""
    import numpy as np
    import soundfile as sf
    t0 = time.time()
    x, sr = sf.read(str(src), dtype="float32", always_2d=True)
    y, ans, pick = _clap_array(path, inner, x, sr, values, timeout, kit)
    pin, pout = float(np.max(np.abs(x))) if len(x) else 0.0, float(np.max(np.abs(y))) if len(y) else 0.0
    held = 0.0
    if pout > 0.999:
        held = 20 * np.log10(0.999 / pout)
        y = y * (0.999 / pout)
    sf.write(str(dst), y, sr, subtype="PCM_24", format="FLAC")
    return {"name": pick["name"], "set": ans.get("set") or {}, "raw": "", "seconds": round(len(x) / sr, 3), "sr": sr, "channels": int(x.shape[1]),
            "peak_in": round(pin, 6), "peak_out": round(pout, 6), "held_db": round(float(held), 2), "latency": ans.get("latency", 0),
            "took": round(time.time() - t0, 2), "format": "clap", "sandbox": {"seccomp": 2}}


def listing(kit=KIT):
    """{plugins: [{id, name, format, ok, why, hosted, net, run}], places: [{dir, here}], sandbox}: every bundle here with its audit, read anew."""
    seen, out, where = set(), [], []
    for fmt, folder, shown in places(kit):
        where.append({"dir": shown, "here": folder.is_dir()})
        for b in vst_audit.bundles(folder):
            f = vst_audit.kind(b)
            if (fmt != "any" and f != fmt) or str(b.resolve()) in seen:
                continue
            seen.add(str(b.resolve()))
            a = audit(b)
            h = hosted(f, kit)
            c = crashed(b, kit) if a["ok"] else None    # a crash on record: refused as the audit refuses, with its words
            out.append({"id": _shown(b, kit), "name": b.stem, "format": f, "ok": a["ok"] and not c, "why": _crash_words(b, c) if c else a["why"],
                        "crashed": c["signal"] if c else "", "hosted": not h, "not_hosted": h, "net": a["net"], "run": a["run"]})
    return {"plugins": out, "places": where, "sandbox": vst_sandbox.supported()}


# ── LV2: its plugins and control ports, read from its Turtle (nothing of it runs) ─────────────────────────────────────────────────────────
def _prefixes(text):
    return {m.group(1): m.group(2) for m in re.finditer(r"@prefix\s+([A-Za-z0-9_-]*):\s*<([^>]*)>\s*\.", text)}


def _uri(tok, pre):
    tok = tok.strip()
    if tok.startswith("<") and tok.endswith(">"):
        return tok[1:-1]
    p, _, local = tok.partition(":")
    return pre.get(p, "") + local if p in pre else tok


def lv2_plugins(bundle):
    """[(uri, ttl file)] of an .lv2 bundle's manifest: each subject that is «a lv2:Plugin», with the .ttl its rdfs:seeAlso names."""
    b = Path(bundle)
    try:
        text = (b / "manifest.ttl").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    pre = _prefixes(text)
    out = []
    for m in re.finditer(r"(<[^>]+>|[\w-]*:[^\s;,]+)\s+a\s+lv2:Plugin\b(.*?)\.\s*$", text, re.S | re.M):
        see = re.search(r"rdfs:seeAlso\s+<([^>]+)>", m.group(2))
        out.append((_uri(m.group(1), pre), b / see.group(1) if see else b / "manifest.ttl"))
    return out


def _block(text, pos):
    """The [ … ] block around pos, brackets inside strings left alone."""
    depth, i = 0, pos
    while i > 0:
        i -= 1
        c = text[i]
        if c == "]":
            depth += 1
        elif c == "[":
            if depth == 0:
                break
            depth -= 1
    start, depth, j = i, 0, i
    while j < len(text):
        c = text[j]
        if c == '"':
            j = text.find('"', j + 1)
            if j < 0:
                break
        elif c == "[":
            depth += 1
        elif c == "]":
            depth -= 1
            if depth == 0:
                return text[start:j + 1]
        j += 1
    return text[start:]


def _num(rx, blk):
    m = re.search(rx + r"\s+(-?[0-9.]+(?:[eE][-+]?[0-9]+)?)", blk)
    return float(m.group(1)) if m else None


def lv2_ports(ttl):
    """The control input ports of one LV2 plugin's .ttl: [{key, name, kind, min, max, default, choices?, unit}]."""
    try:
        text = Path(ttl).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    out = []
    for m in re.finditer(r"lv2:index\s+\d+", text):
        blk = _block(text, m.start())
        if "lv2:ControlPort" not in blk or "lv2:InputPort" not in blk or "lv2:designation" in blk or "notOnGUI" in blk:
            continue                                  # the host's own ports (enabled, free-wheeling) and the hidden ones are no knobs
        sym = re.search(r'lv2:symbol\s+"([^"]+)"', blk)
        if not sym:
            continue
        name = re.search(r'lv2:name\s+"([^"]*)"', blk)
        lo, hi, df = _num(r"lv2:minimum", blk), _num(r"lv2:maximum", blk), _num(r"lv2:default", blk)
        q = {"key": sym.group(1), "name": name.group(1) if name else sym.group(1), "min": lo if lo is not None else 0.0,
             "max": hi if hi is not None else 1.0, "default": df if df is not None else (lo or 0.0), "unit": ""}
        if "lv2:toggled" in blk:
            q["kind"] = "bool"
        elif "lv2:enumeration" in blk:
            pts = re.findall(r'rdfs:label\s+"([^"]*)"\s*;\s*rdf:value\s+(-?[0-9.]+)', blk)
            q["kind"], q["choices"] = "choice", [[str(float(v)).rstrip("0").rstrip("."), lab] for lab, v in pts]
        else:
            q["kind"] = "float"
            if re.search(r'units:symbol\s+"G"', blk) and q["min"] > 0:
                q["unit"] = "G"                       # a linear gain: the knob in dB, the port given G
            else:
                u = re.search(r"units:unit\s+units:([a-z0-9]+)", blk)
                q["unit"] = u.group(1) if u else ""
            if "lv2:integer" in blk:
                q["step"] = 1.0
        out.append(q)
    return out


# ── the lab's side: one sandboxed process a call ─────────────────────────────────────────────────────────────────────────────────────────
def _signal_name(rc):
    try:
        return signal.Signals(-rc).name
    except (ValueError, AttributeError):
        return f"signal {-rc}"


def _worker(req, kit=KIT, timeout=120):
    """The worker's answer to one request, or RuntimeError in words (its crash, its silence, its time)."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
    env["OMP_NUM_THREADS"] = env.get("OMP_NUM_THREADS", "4")
    try:
        p = subprocess.run([str(venv_python(kit)), "-s", "-E", str(HERE / "vst_host.py"), "worker"], input=json.dumps(req), capture_output=True,
                           text=True, timeout=timeout, env=env, cwd=str(HERE), encoding="utf-8", errors="replace")
    except subprocess.TimeoutExpired:
        raise RuntimeError(f"the plugin did not finish in {timeout} s and was stopped; nothing was made") from None
    except OSError as e:
        raise RuntimeError(f"the plugin's process could not start: {e.strerror or e}") from None
    who = req.get("label") or Path(req.get("bundle", "")).stem
    if p.returncode < 0:
        mark_crashed(req.get("bundle", ""), _signal_name(p.returncode), kit, req.get("op", ""))
        raise RuntimeError(f"the plugin «{who}» crashed ({_signal_name(p.returncode)}) in its own process; nothing was made, and the Studio goes on")
    lines = [l for l in (p.stdout or "").strip().splitlines() if l.startswith("{")]
    try:
        ans = json.loads(lines[-1]) if lines else None
    except ValueError:
        ans = None
    if not isinstance(ans, dict):
        tail = " ".join((p.stderr or "").strip().splitlines()[-3:])[:300]
        raise RuntimeError(f"the plugin «{who}» said nothing that could be read (exit {p.returncode})" + (f": {tail}" if tail else ""))
    if not ans.get("ok"):
        raise RuntimeError(str(ans.get("error") or "the plugin's process failed")[:400])
    return ans


def _ready(name, kit=KIT):
    """(path, inner, format) of a plugin that may run here, or ValueError in words: resolved, audited, hosted."""
    path, inner = resolve(name, kit)
    a = audit(path)
    if not a["ok"]:
        raise ValueError(f"«{path.stem}» failed the audit and is never loaded: {a['why']}")
    c = crashed(path, kit)
    if c:
        raise ValueError(_crash_words(path, c))
    fmt = vst_audit.kind(path)
    why = hosted(fmt, kit)
    if why:
        raise ValueError(why)
    return path, inner, fmt


def info(name, kit=KIT):
    """{name, names, params, raw, format}: the plugin's knobs and state (VST3: loaded in the sandbox; LV2: read from its Turtle)."""
    path, inner, fmt = _ready(name, kit)
    if fmt == "clap":                                   # HERESY 3266
        return _clap_info(path, inner, kit)
    if fmt == "lv2":
        plugs = lv2_plugins(path)
        if not plugs:
            raise ValueError(f"«{path.stem}» names no LV2 plugin in its manifest")
        uri, ttl = next(((u, t) for u, t in plugs if u == inner), plugs[0]) if inner else plugs[0]
        if inner and uri != inner:
            raise ValueError(f"«{path.stem}» holds no plugin {inner}")
        ports = lv2_ports(ttl)
        params = []
        for q in ports:
            k = dict(q)
            if k.get("unit") == "G":
                k.update(min=_db(q["min"]), max=_db(q["max"]), default=_db(q["default"]), unit="dB")
            k["value"] = k["default"]
            params.append(k)
        note = "" if ports else f"«{path.stem}» has no control ports ffmpeg can set (its knobs are LV2 parameters): its VST3, if it has one, takes them"
        return {"format": "lv2", "name": uri.rsplit("/", 1)[-1], "uri": uri, "names": [u for u, _t in plugs], "params": params, "raw": "", "note": note}
    ans = _worker({"op": "info", "bundle": str(path), "name": inner}, kit, timeout=90)
    ans["format"] = "vst3"
    return ans


def _db(g):
    import math
    return round(20 * math.log10(max(g, 1e-9)), 3)


def render(name, src, dst, values=None, raw="", kit=KIT, timeout=None):
    """The plugin over the file src into dst (FLAC, 24 bits, the same length and rate): {name, set, raw, peak_in, peak_out, held_db, took}.
    RuntimeError or ValueError in words, nothing written."""
    path, inner, fmt = _ready(name, kit)
    secs = _seconds(src)
    tmo = timeout or int(60 + 3 * secs)
    if fmt == "lv2":
        return _render_lv2(path, inner, src, dst, values or {}, tmo, kit)
    if fmt == "clap":                                   # HERESY 3266
        return _render_clap(path, inner, src, dst, values or {}, tmo, kit)
    return _worker({"op": "render", "bundle": str(path), "name": inner, "values": values or {}, "raw": raw or "", "in": str(src), "out": str(dst),
                    "label": path.stem}, kit, timeout=tmo)


def _seconds(src):
    try:
        import soundfile as sf
        return sf.info(str(src)).duration
    except Exception:
        return 600.0


def _ffesc(s):
    """A value inside ffmpeg's filter graph: escaped for the filter's options and once more for the graph (a URI's «:» survives both)."""
    for _ in range(2):
        s = re.sub(r"([\\':,;\[\]=])", r"\\\1", s)
    return s


def _lv2_setup(path, inner, values):
    """(uri, the ports set as ffmpeg's «c=» takes them, what was set in words) of an LV2 plugin, or ValueError in words."""
    plugs = lv2_plugins(path)
    if not plugs:
        raise ValueError(f"«{path.stem}» names no LV2 plugin in its manifest")
    uri, ttl = next(((u, t) for u, t in plugs if u == inner), (None, None)) if inner else plugs[0]
    if not uri:
        raise ValueError(f"«{path.stem}» holds no plugin {inner}")
    ports = {q["key"]: q for q in lv2_ports(ttl)}
    ctl, said = [], {}
    for k, v in (values or {}).items():
        q = ports.get(k)
        if not q:
            raise ValueError(f"«{path.stem}» has no control port {k}")
        try:
            x = float(v)
        except (TypeError, ValueError):
            raise ValueError(f"{q['name']}: not a number ({v!r})") from None
        if q.get("unit") == "G":
            said[k] = f"{x:g} dB"
            x = 10 ** (x / 20)
        else:
            said[k] = f"{x:g}"
        x = min(q["max"], max(q["min"], x))
        ctl.append(f"{k}={x:.9g}")
    return uri, ctl, said


def _lv2_ffmpeg(path, uri, ctl, src, out_args, dst, timeout, kit=KIT, by="render"):
    """ffmpeg's lv2 filter over the file src into dst (out_args: its codec and format) in the sandbox, LV2_PATH holding this bundle alone;
    RuntimeError in words (a crash written down by the bundle, as a VST3's)."""
    with tempfile.TemporaryDirectory(prefix="ruach-lv2-") as td:
        os.symlink(path.resolve(), Path(td) / path.name)    # LV2_PATH holds this bundle alone
        flt = f"lv2=p={_ffesc(uri)}" + (":c=" + "|".join(ctl) if ctl else "")
        cmd = [sys.executable, "-s", "-E", str(HERE / "vst_sandbox.py"), "exec", "--", "ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error",
               "-y", "-i", str(src), "-af", flt] + out_args + [str(dst)]
        env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
        env["LV2_PATH"] = td
        try:
            p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, env=env, stdin=subprocess.DEVNULL, encoding="utf-8", errors="replace")
        except subprocess.TimeoutExpired:
            raise RuntimeError(f"the plugin did not finish in {timeout} s and was stopped; nothing was made") from None
    if p.returncode < 0:
        Path(dst).unlink(missing_ok=True)
        mark_crashed(path, _signal_name(p.returncode), kit, by)
        raise RuntimeError(f"the plugin «{path.stem}» crashed ({_signal_name(p.returncode)}) in its own process; nothing was made, and the Studio goes on")
    if p.returncode != 0 or not Path(dst).is_file():
        Path(dst).unlink(missing_ok=True)
        tail = " ".join((p.stderr or "").strip().splitlines()[-3:])[:300]
        raise RuntimeError(f"ffmpeg's lv2 filter refused «{path.stem}» (exit {p.returncode})" + (f": {tail}" if tail else ""))


def _render_lv2(path, inner, src, dst, values, timeout, kit=KIT):
    t0 = time.time()
    uri, ctl, said = _lv2_setup(path, inner, values)
    import soundfile as sf
    sr = sf.info(str(src)).samplerate
    _lv2_ffmpeg(path, uri, ctl, src, ["-ar", str(sr), "-c:a", "flac", "-sample_fmt", "s32"], dst, timeout, kit)
    return {"name": uri.rsplit("/", 1)[-1], "set": said, "raw": "", "took": round(time.time() - t0, 2), "format": "lv2"}


def _lv2_array(path, inner, x, sr, values, timeout, kit=KIT, by="forge"):
    """HERESY 3308: the LV2 plugin over x (float32 [frames, channels]) at sr, through the same filter as a render: y of x's shape (ffmpeg's
    answer held to x's length and channels)."""
    import numpy as np
    import soundfile as sf
    uri, ctl, _said = _lv2_setup(path, inner, values)
    ch = x.shape[1]
    with tempfile.TemporaryDirectory(prefix="ruach-lv2a-") as td:
        fi, fo = Path(td) / "in.wav", Path(td) / "out.f32"
        sf.write(str(fi), np.ascontiguousarray(x, dtype=np.float32), int(sr), subtype="FLOAT")
        _lv2_ffmpeg(path, uri, ctl, fi, ["-ar", str(int(sr)), "-ac", str(ch), "-f", "f32le", "-c:a", "pcm_f32le"], fo, timeout, kit, by)
        y = np.fromfile(fo, dtype=np.float32)
    y = y[:len(y) - len(y) % ch].reshape(-1, ch)
    if abs(len(y) - len(x)) > max(64, len(x) // 1000):
        raise RuntimeError(f"«{path.stem}» gave back {len(y)} frames for {len(x)}; nothing was made")
    if len(y) < len(x):
        y = np.concatenate([y, np.zeros((len(x) - len(y), ch), np.float32)])
    return y[:len(x)]


def process(name, x, sr, values=None, kit=KIT, timeout=None):
    """HERESY 3308 (DAW Ф4 · 06, stage B for LV2 and CLAP): a plugin of the user's in LV2 or CLAP over x (float32 [frames, channels]) at sr, in a
    process of its own in the sandbox, as a render runs it: y of x's shape. Resolved, audited and hosted first (_ready), a crash written down and
    refused until audited anew. A VST3 plays in a host that stays (daw_play's), never here: ValueError."""
    path, inner, fmt = _ready(name, kit)
    tmo = timeout or int(60 + 3 * len(x) / float(sr))
    if fmt == "clap":
        return _clap_array(path, inner, x, sr, values or {}, tmo, kit)[0]
    if fmt == "lv2":
        return _lv2_array(path, inner, x, sr, values or {}, tmo, kit)
    raise ValueError(f"«{path.stem}» is {fmt.upper()}: it plays in a host of its own that stays, not one process a call")


# ── the worker: in the sandbox, one plugin, one request ──────────────────────────────────────────────────────────────────────────────────
def pack(raw):
    """A plugin's raw state as text: «z:» and base64 of its zlib (the knobs' JSON holds it)."""
    return "z:" + base64.b64encode(zlib.compress(bytes(raw), 9)).decode("ascii") if raw else ""


def unpack(text):
    """The raw state's bytes from pack()'s text, or ValueError."""
    text = str(text or "")
    if not text:
        return b""
    if not text.startswith("z:"):
        raise ValueError("a raw state is «z:» and base64")
    d = zlib.decompressobj()
    out = d.decompress(base64.b64decode(text[2:], validate=True), RAW_MAX + 1)
    if len(out) > RAW_MAX or d.unconsumed_tail:
        raise ValueError("a raw state larger than 4 MB")
    return out


def _param_info(plugin):
    out = []
    for key, p in plugin.parameters.items():
        try:
            vv = list(p.valid_values or [])
        except Exception:
            vv = []
        q = {"key": key, "name": str(p.name), "unit": str(getattr(p, "label", "") or "")}
        try:
            cur = getattr(plugin, key)
        except Exception:
            cur = None
        if p.type is bool or (vv and all(isinstance(x, bool) for x in vv)):
            q.update(kind="bool", value=bool(cur))
        elif p.min_value is None or p.type is str:
            if not vv or len(vv) > 128:
                continue
            q.update(kind="choice", choices=[[str(x), str(x)] for x in vv], value=str(cur))
        else:
            q.update(kind="float", min=float(p.min_value), max=float(p.max_value), value=float(cur) if cur is not None else float(p.min_value))
            st = getattr(p, "approximate_step_size", None)
            if st:
                q["step"] = float(st)
        out.append(q)
    return out


def _apply(plugin, values):
    """The knobs set by name, each in its kind; {key: what it reads now} or ValueError naming the knob."""
    said = {}
    params = plugin.parameters
    for k, v in (values or {}).items():
        if k not in params:
            raise ValueError(f"the plugin has no knob {k}")
        p = params[k]
        try:
            vv = list(p.valid_values or [])
        except Exception:
            vv = []
        try:
            if p.type is bool or (vv and all(isinstance(x, bool) for x in vv)):
                setattr(plugin, k, v is True or str(v).lower() in ("1", "true", "on", "yes"))
            elif p.min_value is None or p.type is str:
                setattr(plugin, k, str(v))
            else:
                setattr(plugin, k, min(float(p.max_value), max(float(p.min_value), float(v))))
        except (ValueError, TypeError) as e:
            raise ValueError(f"{p.name}: {e}") from None
        said[k] = str(params[k].string_value)
    return said


def worker():
    req = json.loads(sys.stdin.read() or "{}")
    try:
        vst_sandbox.apply()                              # before the plugin and before numpy's threads: all that follows is inside
    except RuntimeError as e:
        print(json.dumps({"ok": False, "error": f"no sandbox, no plugin: {e}"}))
        return 0
    t0 = time.time()
    try:
        import numpy as np
        import pedalboard
        import soundfile as sf
        bundle, inner = req["bundle"], req.get("name") or None
        names = []
        try:
            names = list(pedalboard.VST3Plugin.get_plugin_names_for_file(bundle))
        except Exception:
            pass
        plugin = pedalboard.load_plugin(bundle, plugin_name=inner) if inner or len(names) <= 1 else pedalboard.load_plugin(bundle, plugin_name=names[0])
        if os.environ.get(CRASH_ENV) == "1":
            os.kill(os.getpid(), signal.SIGSEGV)
        if req.get("op") == "info":
            print(json.dumps({"ok": True, "name": plugin.name, "names": names, "effect": bool(plugin.is_effect), "instrument": bool(plugin.is_instrument),
                              "latency": int(getattr(plugin, "reported_latency_samples", 0) or 0), "params": _param_info(plugin),
                              "raw": pack(plugin.raw_state), "raw_bytes": len(plugin.raw_state), "sandbox": vst_sandbox.state()}))
            return 0
        if req.get("op") == "state":                     # the raw state set, the knobs over it, the state read back (the round trip's test)
            if req.get("raw"):
                plugin.raw_state = unpack(req["raw"])
            _apply(plugin, req.get("values"))
            print(json.dumps({"ok": True, "raw": pack(plugin.raw_state)}))
            return 0
        if plugin.is_instrument and not plugin.is_effect:
            raise ValueError(f"«{plugin.name}» is an instrument: it plays notes, it does not work on a sound")
        if req.get("raw"):
            plugin.raw_state = unpack(req["raw"])
        said = _apply(plugin, req.get("values"))
        x, sr = sf.read(req["in"], dtype="float32", always_2d=True)
        y = None
        try:
            y = plugin.process(np.ascontiguousarray(x.T), float(sr), reset=True)
        except (ValueError, RuntimeError):
            if x.shape[1] == 1:                          # a stereo-only plugin and a mono lane: played as two equal channels, folded back
                y = plugin.process(np.ascontiguousarray(np.repeat(x.T, 2, axis=0)), float(sr), reset=True).mean(axis=0, keepdims=True)
            else:
                raise
        y = np.asarray(y, dtype=np.float32).T
        if y.shape[1] != x.shape[1]:
            y = y[:, :x.shape[1]] if y.shape[1] > x.shape[1] else np.repeat(y[:, :1], x.shape[1], axis=1)
        if len(y) != len(x):
            y = y[:len(x)] if len(y) > len(x) else np.concatenate([y, np.zeros((len(x) - len(y), y.shape[1]), np.float32)])
        if not np.all(np.isfinite(y)):
            raise ValueError(f"«{plugin.name}» gave back a sound with NaN or infinite samples")
        pin, pout = float(np.max(np.abs(x))) if len(x) else 0.0, float(np.max(np.abs(y))) if len(y) else 0.0
        held = 0.0
        if pout > 0.999:
            held = 20 * np.log10(0.999 / pout)
            y *= 0.999 / pout
        sf.write(req["out"], y, sr, subtype="PCM_24", format="FLAC")
        print(json.dumps({"ok": True, "name": plugin.name, "set": said, "raw": pack(plugin.raw_state), "seconds": round(len(x) / sr, 3), "sr": sr,
                          "channels": int(x.shape[1]), "peak_in": round(pin, 6), "peak_out": round(pout, 6), "held_db": round(held, 2),
                          "took": round(time.time() - t0, 2), "sandbox": vst_sandbox.state()}))
    except Exception as e:                               # in the worker's own process: said, and the lab reads it
        print(json.dumps({"ok": False, "error": f"{type(e).__name__}: {e}"[:400]}))
    return 0


def main(argv):
    if argv[:1] == ["worker"]:
        return worker()
    if argv[:1] == ["list"]:
        print(json.dumps(listing(), ensure_ascii=False, indent=1))
        return 0
    if argv[:1] == ["reaudit"] and len(argv) > 1:
        try:
            a = reaudit(argv[1])
        except ValueError as e:
            print(json.dumps({"error": str(e)}, ensure_ascii=False))
            return 1
        print(json.dumps({"ok": a["ok"], "why": a["why"]}, ensure_ascii=False))
        return 0 if a["ok"] else 1
    if argv[:1] == ["info"] and len(argv) > 1:
        try:
            r = info(argv[1])
        except (ValueError, RuntimeError) as e:
            print(json.dumps({"error": str(e)}, ensure_ascii=False))
            return 1
        r["raw"] = f"({len(r.get('raw') or '')} characters)"
        print(json.dumps(r, ensure_ascii=False, indent=1))
        return 0
    print(__doc__.strip().split("\n\n")[-1], file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
