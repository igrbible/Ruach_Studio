"""HERESY 1460 · steps of one's own in the Refiner (Viktor 15.10.2026: «написать всё как единый плагин, который мы не выложим в
паблик, но он будет висеть у меня в пайплайне, — моя личная постобработка»).

HERESY 1465: a step that says "gpu": true runs on a card of the lab's jobs, in their turn (one heavy job at a time), the card
given to it as CUDA_VISIBLE_DEVICES; its "need_mb" (8000 when not said) is the room it asks for. A step on a file may say which
files it is made for, by name without the extension ("prefer": ["lead_vocal", "vocals"]): the page then picks the last of them as
its source, until the source is picked by hand.

A plugin is a folder in the Studio's user/plugins/ (or a link to one) with a plugin.json:

    {"id": "my-post", "name": "My post", "python": ".venv/bin/python",          python: its own interpreter, relative to
     "steps": [{"id": "master", "label": "Master", "say": "a few words",         the folder; the lab's own when absent
                "tip": "what it does", "script": "master.py",
                "params": [{"key": "lufs", "label": "Loudness", "type": "select",
                            "options": [["-14", "−14 LUFS"], ["-9", "−9 LUFS"]], "default": "-14"},
                           {"key": "drive", "label": "Drive, dB", "type": "number", "min": 0, "max": 6, "step": 0.5, "default": 2},
                           {"key": "glue", "label": "Glue", "type": "check", "default": true}]}]}

A step runs as `PYTHON SCRIPT AUDIO OUTDIR PARAMS.json` in the plugin's folder and prints, as its last line, one line of
JSON: {"files": [{"name", "file", "seconds"?}], "measure"?: {…}, "took"?}. Its files land in the take's derived/ as a
branch of kind "plugin", beside the Studio's own. Nothing of any plugin is in the Studio: without the folder there is
nothing to list, and the Refiner shows its own steps only.

HERESY 1484: a file of the step's named .txt, .json, .md or .csv is a report, read and not played (its entry says "kind": "text"),
and the step's JSON may carry "summary": one line (300 characters at most) that the page shows with its branch.

HERESY 1589: a plugin may bring MIDI scripts for its controllers, and may be made of them alone:

    "midi": [{"id": "oxygen", "name": "Oxygen's DAW port", "script": "midi/oxygen.js", "ports": "Oxygen.*(MIDIIN2|MIDI 2)"}]

The page runs each in a worker of its own for the ports whose names the pattern finds (ruach.midi/1: PLUGINS.md, «MIDI scripts»);
the lab gives its text at /plugins/midi?plugin=ID&id=ID, never its path. A script is JavaScript of 256 KB at most.

HERESY 1464: a step may say "input": "stems" (a set of stems of the take, not one file: AUDIO is then the set's folder with its
manifest.json) and a "python" of its own (relative to the folder), which wins over the plugin's.

HERESY 2261: a plugin may bring a panel of its own for the page, and a script that answers it, and may be made of them alone:

    "page": "page.js",        JavaScript the page runs while own plugins are on (☰ → Own plugins), 512 KB at most; the lab gives its
                              text at /plugins/page?plugin=ID, never its path
    "calls": "calls.py"       what the panel asks: GET or POST /plugins/call?plugin=ID&path=/x&… runs `PYTHON calls.py` in the plugin's folder
                              with the request as JSON on its stdin ({method, path, query, type, body64}); the last line it prints is the answer:
                              {"status": 200, "json": …} or {"status": 200, "type": "image/png", "body64": "…"}; a minute at most

Off (☰ → Own plugins unchecked), the page loads no panel of any plugin, as a public studio would; whatever a plugin's script talks to keeps
running as it was.
"""
import base64
import json
import re
import subprocess
from pathlib import Path

import winx   # HERESY 2934: a plugin's ENV/bin/python as Windows keeps it

ID = re.compile(r"^[a-z0-9][a-z0-9_-]{0,47}$")
TEXT = (".txt", ".json", ".md", ".csv")          # HERESY 1484: a step's report
IMAGE = (".png", ".jpg", ".jpeg", ".svg", ".webp")  # HERESY 1553: a step's picture
MIDI = (".mid", ".midi")                          # HERESY 1978: a step's notes (Basic Pitch, a plugin of manchuwook's): downloaded, not played
GROUPS = ("look", "mend", "finish")
REALMS = ("reader", "creator")                     # HERESY 2312: a step may be bound to one realm of the Library (collection.take_realms)
PAGE_MAX = 512 * 1024                             # HERESY 2261: a plugin's page module
CALL_OUT_MAX = 48 * 1024 * 1024                   # HERESY 2261: what a call's script may print
TYPES = ("select", "number", "check", "file", "text")    # HERESY 1557: file: a file of the take's tree or another take, the lab gives its path
# HERESY 1977: text: a step's own state as the page's panel of it keeps it (the Pianoteq's settings), a string of up to 20 000 characters


def _step(raw, folder):
    if not isinstance(raw, dict) or not ID.match(str(raw.get("id", ""))):
        return None
    script = (folder / str(raw.get("script", ""))).resolve()
    if folder.resolve() not in script.parents or not script.is_file():
        return None
    params = []
    for p in raw.get("params") or []:
        if not isinstance(p, dict) or not ID.match(str(p.get("key", ""))) or p.get("type") not in TYPES:
            continue
        q = {"key": p["key"], "label": str(p.get("label") or p["key"]), "type": p["type"], "tip": str(p.get("tip") or "")}
        if p["type"] == "select":
            opts = [[str(o[0]), str(o[1] if len(o) > 1 else o[0])] for o in p.get("options") or [] if isinstance(o, (list, tuple)) and o]
            if not opts:
                continue
            q["options"] = opts
            q["default"] = str(p.get("default")) if str(p.get("default")) in [o[0] for o in opts] else opts[0][0]
        elif p["type"] == "number":
            lo, hi = float(p.get("min", 0)), float(p.get("max", 1))
            if hi < lo:
                lo, hi = hi, lo
            q.update(min=lo, max=hi, step=float(p.get("step") or (hi - lo) / 100 or 1))
            q["default"] = min(hi, max(lo, float(p.get("default", lo))))
        elif p["type"] == "file":
            q["default"] = ""
            if p.get("blank"):                          # HERESY 1991: what the empty choice means; then it may stay empty
                q["blank"] = str(p["blank"])[:80]
        elif p["type"] == "text":                       # HERESY 1977
            q["default"] = str(p.get("default") or "")[:20000]
        else:
            q["default"] = bool(p.get("default", False))
        params.append(q)
    py = str(raw.get("python") or "")                 # HERESY 1464: a step's own interpreter wins over its plugin's
    if py:
        py = str(winx.native(folder / py)) if not Path(py).is_absolute() else py   # HERESY 2934: ENV/bin/python is ENV\Scripts\python.exe on Windows
        if not Path(py).exists():
            return None
    return {"id": raw["id"], "label": str(raw.get("label") or raw["id"]), "say": str(raw.get("say") or ""),
            "tip": str(raw.get("tip") or ""), "script": str(script), "gpu": bool(raw.get("gpu", False)), "params": params,
            "need_mb": _need(raw.get("need_mb")), "prefer": [str(w) for w in raw.get("prefer") or [] if ID.match(str(w))][:8],
            "input": "stems" if raw.get("input") == "stems" else "file", "python": py,
            "rate": _rate(raw.get("rate")),             # HERESY 1549/1553: its pace, kept (it was dropped here)
            "group": raw.get("group") if raw.get("group") in GROUPS else "finish", "after": str(raw.get("after") or "")[:48],
            "hardware": bool(raw.get("hardware", False)),   # HERESY 1572: it waits on gear outside the machine, not on the CPU
            "final": bool(raw.get("final", False)),     # HERESY 1997: it ends a way (MIDI, a render kept): the canvas's last column
            "canvas": raw.get("canvas", True) is not False,   # HERESY 2006: a step another room runs (the DAW's Layer), not a node
            "stem": str(raw.get("stem")) if ID.match(str(raw.get("stem") or "")) else "",   # HERESY 1572: the one stem it mends
            "lane": _lane(raw.get("lane")),             # HERESY 3122: a step on stems that works on one lane alone (the DAW's insert)
            "realm": raw.get("realm") if raw.get("realm") in REALMS else "",   # HERESY 2312: a step for one realm's takes (the Reader's), "" for all
            "next": raw.get("next") is True}            # HERESY 3176: a step of the next release, listed only to a page that asks (public(…, nxt))


def _lane(v):
    """HERESY 3122 (DAW Ф1 · 05): a step on a set of stems that can work on one lane alone, as a link of the DAW's insert: true for any lane, or the
    stems it can take by name ("lane": ["bass"]); it then reads the file the lab gives as «_lane» {name, title, file, source} among its params and
    gives back one file whose source is _lane's. False for every other step."""
    if v is True:
        return True
    if isinstance(v, list):
        names = [str(w) for w in v if ID.match(str(w))][:16]
        return names or False
    return False


def _midi(raw, folder):
    """HERESY 1589: one MIDI script of a plugin, or None: a plain id, a .js inside the folder, a pattern that compiles."""
    if not isinstance(raw, dict) or not ID.match(str(raw.get("id", ""))):
        return None
    script = (folder / str(raw.get("script", ""))).resolve()
    if folder.resolve() not in script.parents or not script.is_file() or script.suffix != ".js" or script.stat().st_size > 256 * 1024:
        return None
    ports = str(raw.get("ports") or "")[:200]
    try:
        re.compile(ports)
    except re.error:
        return None
    if not ports:
        return None
    return {"id": raw["id"], "name": str(raw.get("name") or raw["id"])[:80], "ports": ports, "tip": str(raw.get("tip") or "")[:300], "script": str(script)}


def _own(raw, folder, suffix, cap=None):
    """HERESY 2261: a file the plugin names inside its own folder, of this suffix and at most cap bytes, as a path; None otherwise."""
    if not raw or not isinstance(raw, str):
        return None
    f = (folder / raw).resolve()
    if folder.resolve() not in f.parents or not f.is_file() or f.suffix != suffix or (cap and f.stat().st_size > cap):
        return None
    return str(f)


def _rate(v):
    try:
        return max(0.001, min(50.0, float(v))) if v is not None else None
    except (TypeError, ValueError):
        return None


def _need(v):
    """HERESY 1465: the room a GPU step asks for, in MB (8000 when not said or not a number; kept within one card)."""
    try:
        return max(500, min(24000, int(v)))
    except (TypeError, ValueError):
        return 8000


def load_all(user_root, builtin_root):
    """HERESY 1553: the Studio's built-in steps first (shipped in the lab, their names the page translates), then the user's plugins;
    a user's plugin of a built-in's id is left out, said."""
    built, e1 = load(builtin_root, builtin=True)
    users, e2 = load(user_root)
    ids = {p["id"] for p in built}
    for p in users:
        if p["id"] in ids:
            e2.append({"plugin": p["id"], "error": "the Studio has a step of this id"})
    return built + [p for p in users if p["id"] not in ids], e1 + e2


def load(root, builtin=False):
    """Every plugin under root that reads whole: [{id, name, folder, python, steps}] (a broken one is left out, said in errors)."""
    root = Path(root)
    out, errors = [], []
    if not root.is_dir():
        return out, errors
    for spec in sorted(root.glob("*/plugin.json")):
        folder = spec.parent
        try:
            raw = json.loads(Path(spec).read_text(encoding="utf-8"))
            if not ID.match(str(raw.get("id", ""))):
                raise ValueError("its id is missing or not a plain word")
            py = str(raw.get("python") or "")
            if py:
                py = winx.native(folder / py) if not Path(py).is_absolute() else Path(py)   # HERESY 2934
                if not Path(py).exists():
                    raise ValueError(f"its python is not there: {py}")
            steps = [s for s in (_step(r, folder) for r in raw.get("steps") or []) if s]
            midi = [m for m in (_midi(r, folder) for r in raw.get("midi") or []) if m][:16]   # HERESY 1589
            page, calls = _own(raw.get("page"), folder, ".js", PAGE_MAX), _own(raw.get("calls"), folder, ".py")   # HERESY 2261
            if not steps and not midi and not page and not raw.get("trainers"):   # HERESY 2321: or trainers alone (training.plugin_trainers)
                raise ValueError("no step, no MIDI script, no page module and no trainer inside its folder")
            out.append({"id": raw["id"], "name": str(raw.get("name") or raw["id"]), "folder": str(folder.resolve()),
                        "python": str(py), "steps": steps, "builtin": bool(builtin), "midi": midi, "page": page, "calls": calls,
                        "pipelines": [x for x in raw.get("pipelines") or [] if isinstance(x, dict)][:24]})   # HERESY 1553: its own profiles
        except (OSError, ValueError, TypeError, AttributeError) as e:
            errors.append({"plugin": folder.name, "error": str(e)})
    return out, errors


def public(plugins, nxt=False):
    """What the page sees: names, words and fields, not the paths. HERESY 3176: a step that says "next": true (a feature of the next release,
    dark until then) is listed only when nxt (the page's «DAW: next features» on asks /plugins?next=1); it runs when asked either way."""
    return [{"id": p["id"], "name": p["name"], "builtin": p.get("builtin", False),
             "steps": [{k: s[k] for k in ("id", "label", "say", "tip", "gpu", "params", "input", "prefer", "group", "after", "hardware", "stem", "realm", "lane")} for s in p["steps"]
                       if nxt or not s.get("next")],   # 2312: realm; 3122: lane
             "midi": [{k: m[k] for k in ("id", "name", "ports", "tip")} for m in p.get("midi") or []],   # HERESY 1589
             "page": bool(p.get("page"))}                                                        # HERESY 2261
            for p in plugins]


def call(plugin, request, lab_py, timeout=60):
    """HERESY 2261: one call of a plugin's panel to the plugin's own script: (status, content type, bytes). A script that says nothing, says
    something that is not JSON or prints too much: RuntimeError with why; longer than timeout: subprocess.TimeoutExpired."""
    if not plugin.get("calls"):
        raise ValueError(f"the plugin {plugin['id']} answers no calls")
    p = subprocess.run([plugin.get("python") or str(lab_py), plugin["calls"]], cwd=plugin["folder"], input=json.dumps(request).encode("utf-8"),
                       capture_output=True, timeout=timeout)
    if len(p.stdout) > CALL_OUT_MAX:
        raise RuntimeError(f"its answer is over {CALL_OUT_MAX // (1024 * 1024)} MB")
    lines = [l for l in p.stdout.decode("utf-8", "replace").splitlines() if l.strip()]
    if not lines:
        tail = p.stderr.decode("utf-8", "replace").strip().splitlines()[-1:]
        raise RuntimeError(f"it said nothing (exit {p.returncode})" + (f": {tail[0][:300]}" if tail else ""))
    try:
        r = json.loads(lines[-1])
        status = int(r.get("status") or 200)
    except (ValueError, TypeError, AttributeError):
        raise RuntimeError("its last line is not the answer's JSON")
    status = status if 100 <= status <= 599 else 502
    if r.get("body64") is not None:
        ctype = str(r.get("type") or "")
        ctype = ctype if re.fullmatch(r"[a-z]+/[a-z0-9.+-]{1,60}", ctype) else "application/octet-stream"
        return status, ctype, base64.b64decode(str(r["body64"]))
    return status, "application/json; charset=utf-8", json.dumps(r.get("json"), ensure_ascii=False).encode("utf-8")


def find(plugins, pid, sid):
    for p in plugins:
        if p["id"] == pid:
            for s in p["steps"]:
                if s["id"] == sid:
                    return p, s
    raise ValueError(f"no step {sid} in a plugin {pid}")


def clean(step, given):
    """The step's fields from what the page sent: each in its kind and bounds, the default where it is missing."""
    given = given if isinstance(given, dict) else {}
    out = {}
    for p in step["params"]:
        v = given.get(p["key"], p["default"])
        if p["type"] == "select":
            out[p["key"]] = str(v) if str(v) in [o[0] for o in p["options"]] else p["default"]
        elif p["type"] == "number":
            try:
                v = float(v)
            except (TypeError, ValueError):
                v = p["default"]
            out[p["key"]] = min(p["max"], max(p["min"], v))
        elif p["type"] == "file":                       # HERESY 1557: checked and made a path by the lab (lab.file_param)
            out[p["key"]] = str(v or "")[:400]
        elif p["type"] == "text":                       # HERESY 1977: kept as it came, its length bounded; the step reads it
            out[p["key"]] = str(v if v is not None else "")[:20000]
        else:
            out[p["key"]] = v is True or str(v).lower() in ("1", "true", "on", "yes")
    return out


def command(plugin, step, audio, outdir, params_file, lab_py):
    return [step.get("python") or plugin["python"] or str(lab_py), step["script"], str(audio), str(outdir), str(params_file)]


def result(stdout):
    """The step's last line of JSON, its files checked to be plain names."""
    lines = [l for l in (stdout or "").strip().splitlines() if l.strip()]
    if not lines:
        raise RuntimeError("the step said nothing")
    r = json.loads(lines[-1])
    files = []
    for f in r.get("files") or []:
        name = str(f.get("file", ""))
        if not name or "/" in name or "\\" in name or name.startswith(".") or ".." in name:   # HERESY 3456
            raise RuntimeError(f"a file name it gave is not plain: {name!r}")
        files.append({"name": str(f.get("name") or name), "file": name, "seconds": f.get("seconds")})
        if Path(name).suffix.lower() in TEXT:     # HERESY 1484: read, not played
            files[-1]["kind"] = "text"
        elif Path(name).suffix.lower() in IMAGE:  # HERESY 1553: looked at
            files[-1]["kind"] = "image"
        elif Path(name).suffix.lower() in MIDI:   # HERESY 1978: opened in a DAW or a piano roll, never played as a sound
            files[-1]["kind"] = "midi"
        src = str(f.get("source") or "")          # HERESY 1553: the stem it is a version of, inside the take
        if src and src.startswith("derived/") and ".." not in src.split("/") and not src.startswith("/"):
            files[-1]["source"] = src
        track = str(f.get("track") or "")         # HERESY 1929: a strip the DAW adds (an ambient layer), by a plain name
        if re.fullmatch(r"[a-z][a-z0-9_]{0,39}", track):
            files[-1]["track"] = track
    if not files:
        raise RuntimeError("the step made no file")
    return {"files": files, "measure": r.get("measure") or {}, "took": r.get("took"), "summary": str(r.get("summary") or "")[:300]}
