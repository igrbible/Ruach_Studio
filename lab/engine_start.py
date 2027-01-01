"""HERESY 3562 (Viktor 28.12.2026: «гони эту тройку идей»; the note UMS-6.1.0 of that day, the idea alone): the engine's start, step by step with seconds.

start.sh, or launcher/start.py on Windows and a Mac, begins a file at each start, tmp/engine-start-PORT.tsv, and writes a line as each step begins; the
engine goes on in the same file (RUACH_START_LOG names it to it). A line: the time in seconds, a tab, the step, a tab, its words. The steps, in their order,
those that a start has:

    begin         the pid of the start (the engine's own after start.sh's exec) and who began it
    environment   lab/venv_check.py looks at the Studio's Python and puts back a package that is missing
    files         the models' folders looked through, an old install's moved once (lab/migrate_models.py)
    card          which card sings (lab/gpu_guard.py, lab/engine_kind.py)
    on            «processor» where no card sings (HERESY 3601); no step, a word about this start
    model         which model starts: its name and its size
    page          the page built, only where it is missing or older than its sources
    engine        the engine's program begins: it reads its settings and the head of the model's file
    device        its first sums on the card (an Intel Arc compiles its programs here at each start)
    ready         it listens: the start is over
    fail          it ends here, and why

A step lasts until the next line. Nothing here is guessed: a step with no line is not told, and a start whose process is gone with no «ready» failed at its
last step. The start before it that ended well is kept beside it (.last), so the page can say how long one usually takes.

    state(kit) → {"state": "none"|"starting"|"up"|"failed"|"stopped", "now", "begun", "ready", "took", "port", "steps": [{"key", "s", "state", "detail"}],
                  "failed": its words, "system", "service": the lab is a systemd unit, "usual": {"took", "steps": {key: s}} or None, "lab": {"s", "at", "port"}}

The page asks GET /lab/engine/start, which the engine passes on. While the engine is not there yet, a page open on this very computer asks the lab's own port
(own_page): that one answer, read only, and only for a page at localhost or 127.0.0.1; every other request keeps lab/origin_gate.py's rule."""
import json
import os
import time
import urllib.request
from pathlib import Path

import listen
import winx
import origin_gate

ORDER = ("environment", "files", "card", "model", "page", "engine", "device")
LAB = {}                                               # how long this lab took to answer, and when it did


def port():
    p = os.environ.get("YUE2CPP_PORT", "")
    return int(p) if p.isdigit() else 7777


def file_of(kit, last=False):
    return Path(kit) / "tmp" / f"engine-start-{port()}.tsv{'.last' if last else ''}"


def lab_up(born):
    """said once, as the lab begins to answer: born, when its program began"""
    now = time.time()
    LAB.update(s=round(max(0.0, now - born), 1), at=round(now, 1))


def _lines(p):
    """[(time, step, words)] of a start's file; a line that does not read is left out, a time written with a comma (a locale's) reads"""
    try:
        text = Path(p).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    out = []
    for line in text.splitlines():
        t, _, rest = line.partition("\t")
        key, _, words = rest.partition("\t")
        try:
            out.append((float(t.replace(",", ".")), key.strip(), words.strip()))
        except ValueError:
            continue
    return out


def _steps(rows, end):
    """the steps of a start's lines, each until the next line; the last one until end"""
    out = []
    for i, (t, key, words) in enumerate(rows):
        if key in ORDER:
            until = rows[i + 1][0] if i + 1 < len(rows) else end
            out.append({"key": key, "s": round(max(0.0, until - t), 1), "state": "done", "detail": words[:200]})
    return out


def _answers(n):
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{n}/health", timeout=1) as r:
            return r.status == 200
    except (OSError, ValueError):
        return False


def state(kit, now=None):
    now = time.time() if now is None else now
    out = {"state": "none", "now": round(now, 1), "port": port(), "steps": [], "usual": None, "lab": dict(LAB, port=int(os.environ.get("LAB_PORT") or 41870)),
           "system": listen.system(), "service": "heresy-lab" in (winx.proc_unit(os.getpid()) or "")}   # the unit's own log, or a terminal's
    last = _lines(file_of(kit, last=True))
    if last and last[0][1] == "begin" and last[-1][1] == "ready":
        out["usual"] = {"took": round(last[-1][0] - last[0][0], 1), "steps": {s["key"]: s["s"] for s in _steps(last, last[-1][0])}}
    rows = _lines(file_of(kit))
    if not rows or rows[0][1] != "begin":
        return out
    if any(key == "on" and words == "processor" for _, key, words in rows):
        out["processor"] = True
    rows = [r for r in rows if r[1] != "on"]
    begun, pid = rows[0][0], rows[0][2].split(" ")[0]
    runs = pid.isdigit() and winx.running(int(pid))
    ready = next((t for t, key, _ in rows if key == "ready"), None)
    fail = next((w for _, key, w in rows if key == "fail"), None)
    out.update(begun=round(begun, 1), ready=round(ready, 1) if ready else None, took=round(ready - begun, 1) if ready else None)
    out["steps"] = _steps(rows, now if runs and fail is None else rows[-1][0])
    if fail is not None:
        out.update(state="failed", failed=fail[:300])
    elif ready:
        out["state"] = "up" if runs else "stopped"
    elif not runs:
        out.update(state="failed", failed="")          # it ended with no word: the page says where, and where its log is
    elif rows[-1][1] in ("engine", "device") and _answers(port()):
        out["state"] = "up"                            # an engine built before 3562 writes no line of its own: it answers, when is not known
        out["steps"][-1]["s"] = None
    else:
        out["state"] = "starting"
    if out["steps"] and out["state"] in ("starting", "failed"):
        out["steps"][-1]["state"] = "now" if out["state"] == "starting" else "failed"
    return out


def own_page(command, path, headers):
    """The Origin to answer, for the one question a page may put to the lab's own port, past the gate: how the start goes. The page has to be the Studio's
    on this computer: plain http at localhost, 127.0.0.1 or ::1, asked of such a name too. Anything else: None."""
    here = ("localhost", "127.0.0.1", "[::1]", "::1")
    origin = headers.get("Origin") or ""
    if command != "GET" or path != "/engine/start" or not origin.startswith("http://"):
        return None
    if origin_gate.host_name_of(origin[7:]) not in here or origin_gate.host_name_of(headers.get("Host") or "") not in here:
        return None
    return origin


def answer(handler, kit, origin):
    body = json.dumps(state(kit), ensure_ascii=False).encode("utf-8")
    handler.send_response(200)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Access-Control-Allow-Origin", origin)
    handler.send_header("Vary", "Origin")
    handler.send_header("Cache-Control", "no-store")
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)
