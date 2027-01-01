"""HERESY 3518 · the analog gateway's desk in Audio I/O: «Find the loop» and the gear's passport, each a process of its own (lab/analog_gate.py) under a
turn of the one queue every pass through the gear stands in (lab/lamp.py), so a test never slips between two passes of somebody's print; one at
a time, seen while it runs, ended by Stop.

    start(op, params, user_dir, python)   → the desk's state; ValueError when something already runs here
    stop()                                 ends it at once (or takes it off the queue)
    state(user_dir)                        GET /audio/gateway: the devices kept, the loop as last found, the gain a print kept, the passports, the queue"""
import json
import os
import re
import subprocess
import tempfile
import threading
import time
from pathlib import Path

import failwords
import audio_io
import lamp
import winx

HERE = Path(__file__).resolve().parent
OPS = {"find": ("Find the loop", 12.0), "passport": ("The gear's passport", 40.0)}
LOCK = threading.Lock()
NOW = {"job": None, "proc": None}


def key_of(g):
    """The loop's name in the memory, as analog_gate.loop_key makes it."""
    key = f"{g.get('out')}|{g.get('in')}|{int(g.get('rate') or 48000)}"
    kind, outs, ins = g.get("kind") or "stereo", g.get("out_ch") or [1, 2], g.get("in_ch") or [1, 2]
    if kind == "mono":
        outs, ins = outs[:1], ins[:1]
    if kind != "stereo" or outs != [1, 2] or ins != [1, 2]:
        key += "|{0}|{1}>{2}".format(kind, "+".join(map(str, outs)), "+".join(map(str, ins)))
    return key


def _kept(path, key):
    try:
        return json.loads(path.read_text(encoding="utf-8")).get(key)
    except (OSError, ValueError, AttributeError):
        return None


def passports(user_dir, most=12):
    """The passports kept, the newest first: [{id, at, gear, picture}]."""
    out = []
    for f in sorted(Path(user_dir, "analog").glob("passport-*.json"), reverse=True)[:most]:
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        out.append({"id": f.stem, "at": d.get("at", ""), "gear": d.get("gear", ""), "picture": f.with_suffix(".png").is_file()})
    return out


def passport_file(user_dir, pid, kind):
    """A passport's file by its id, .json or .png; None for a name that is none."""
    if not re.fullmatch(r"passport-\d{8}-\d{6}", str(pid or "")):
        return None
    p = Path(user_dir, "analog", pid + (".png" if kind == "png" else ".json"))
    return p if p.is_file() else None


def outs_of(g):
    """How many outputs the gateway's interface has, where its card says so (USB on Linux), else None."""
    return audio_io.card_formats(g.get("out") or "", "out").get("channels")


def job():
    with LOCK:
        j = NOW["job"]
        return dict(j) if j else None


def state(user_dir):
    g = audio_io.gateway(user_dir)
    key = key_of(g)
    line = lamp.snapshot(lamp.owner_first(user_dir))
    found = _kept(Path(user_dir, "analog_route.json"), key) or None
    if found and "codes" not in found:                    # a loop checked before 3518: its table has no words of ours
        found = None
    n = outs_of(g)
    return {"gateway": g, "found": found, "loop": _kept(Path(user_dir, "analog_loop.json"), key), "passports": passports(user_dir), "queue": line, "job": job(),
            "outs": n, "one_pair": n is not None and n <= 2}   # one pair of outputs: the monitors and the headphones play what the gear is given


def start(op, params, user_dir, python):
    if op not in OPS:
        raise ValueError("find or passport")
    g = audio_io.gateway(user_dir)
    if not g.get("out") or not g.get("in"):
        raise ValueError("keep the gateway's output and input first")
    p = {k: params[k] for k in ("top", "gear") if params.get(k) not in (None, "")}
    if "top" in p:
        p["top"] = max(-48.0, min(-6.0 if op == "passport" else -12.0, float(p["top"])))
    label, eta = OPS[op]
    j = {"op": op, "status": "queued", "started": time.time(), "eta": eta}
    with LOCK:
        if NOW["job"] and NOW["job"].get("status") in ("queued", "running"):
            raise ValueError("a test of the loop already runs")
        NOW["job"] = j
    threading.Thread(target=_run, args=(j, op, p, user_dir, python, label, eta), daemon=True).start()
    return job()


def _run(j, op, p, user_dir, python, label, eta):
    try:
        with lamp.turn(j, eta=eta, label=label, owner_first=lambda: lamp.owner_first(user_dir), off="stopped by hand"):
            with tempfile.TemporaryDirectory() as t:
                f = Path(t) / "params.json"
                f.write_text(json.dumps(p), encoding="utf-8")
                with LOCK:
                    if j.get("cancel"):
                        raise RuntimeError("stopped by hand")
                    pr = NOW["proc"] = subprocess.Popen([str(python), str(HERE / "analog_gate.py"), op, str(f)], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                                        text=True, encoding="utf-8", errors="replace", env=dict(os.environ, RUACH_USER_DIR=str(user_dir)),
                                                        **winx.group_kwargs())
                    j.update(status="running", started=time.time())
                try:
                    out, err = pr.communicate(timeout=eta * 6 + 60)
                finally:
                    winx.end_proc(pr)
                    with LOCK:
                        NOW["proc"] = None
                if j.get("cancel"):
                    raise RuntimeError("stopped by hand")
                try:
                    r = json.loads(out.strip().splitlines()[-1])
                except (ValueError, IndexError):
                    raise RuntimeError(failwords.cause(err, "no answer", code=pr.returncode))
                if r.get("error"):
                    j["code"], j["facts"] = r.get("code"), r.get("facts")
                    raise RuntimeError(r["error"])
                j.update(status="done", result=r)
    except subprocess.TimeoutExpired:
        j.update(status="failed", error="the interface did not finish in time")
    except Exception as e:  # noqa: BLE001   said in the desk's state, the page shows it
        j.update(status="failed", error=str(e))
    finally:
        j["ended"] = time.time()


def stop():
    with LOCK:
        j, pr = NOW["job"], NOW["proc"]
        if not j or j.get("status") not in ("queued", "running"):
            return False
        j["cancel"] = True
    if pr is not None and pr.poll() is None:
        try:
            winx.kill_group(pr.pid)
        except (OSError, subprocess.SubprocessError):
            pass
    return True
