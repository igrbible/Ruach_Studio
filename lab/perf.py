"""HERESY 1821 (Viktor 28.10.2026: «В Engine аккумулятивная метрика по перформансу Студии… Время взаимодействия юзера со Студией, скорости генераций,
используемые дисковые и процессорные ресурсы»): the Studio over time, kept in user/perf.sqlite.

- The time with the Studio: a minute counts once, whoever sends it (a page that plays, or one looked at and handled in the last two minutes, says so every
  minute; two pages, or two machines, in the same minute are one minute). Kind: «play» when it played, else «work».
- The takes made: read from each take's meta.json (its length, how long it took, the stages' times, the model), cached by the file's time.
- The machine: once a minute CPU and RAM from /proc, the NVIDIA cards' load and memory from one nvidia-smi query; kept per hour (averages, the memory's
  highest). Nothing of a take or a run is read here, and no file is written but the database. HERESY 3114: without nvidia-smi, the cards gpu_live
  reads besides (an AMD card, any card on Windows, the engine's Vulkan GPU); a minute whose load or memory nobody could read counts in neither
  average (gn, vn: the minutes that had each), so an hour never shows a 0 % that only means «not read».
- The disks: the Studio's folders' sizes (links not followed: what lives on another disk is said by that disk) and the free space of each disk they are on,
  every six hours.
"""
import winx   # HERESY 2649: what the lab asks of Linux, said for Windows too
import json
import os
import shutil
import sqlite3
import statistics
import subprocess
import threading
import time
from pathlib import Path

LOCK = threading.Lock()
STATE = {"db": None, "kit": None, "outputs": None, "takes": {}, "sizes": None, "sizes_at": 0.0, "cpu": None, "started": False}
FOLDERS = ("outputs", "models", "checkpoints", "training", "datasets", "loras", "user")


def _db():
    if STATE["db"] is None:
        p = STATE["kit"] / "user" / "perf.sqlite"
        p.parent.mkdir(parents=True, exist_ok=True)
        c = sqlite3.connect(str(p), check_same_thread=False, timeout=10)
        c.execute("CREATE TABLE IF NOT EXISTS beats (minute INTEGER PRIMARY KEY, kind TEXT)")
        c.execute("CREATE TABLE IF NOT EXISTS hours (hour INTEGER PRIMARY KEY, n INTEGER, cpu REAL, ram REAL, gpu REAL, vram REAL, gpus INTEGER)")
        for col in ("gn", "vn"):                       # HERESY 3114: the minutes with a load, with a memory read (NULL in an hour kept before)
            try:
                c.execute(f"ALTER TABLE hours ADD COLUMN {col} INTEGER")
            except sqlite3.OperationalError:
                pass                                   # there already
        c.commit()
        STATE["db"] = c
    return STATE["db"]


def beat(kind):
    """A minute with the Studio (kind «play» or «work»); the same minute twice counts once, «play» kept over «work»."""
    kind = "play" if kind == "play" else "work"
    m = int(time.time() // 60)
    with LOCK:
        c = _db()
        c.execute("INSERT INTO beats (minute, kind) VALUES (?, ?) ON CONFLICT(minute) DO UPDATE SET kind = CASE WHEN excluded.kind = 'play' THEN 'play' ELSE kind END",
                  (m, kind))
        c.commit()
    return {"minute": m, "kind": kind}


def _cpu():
    if not winx.PROC:                                 # HERESY 2649: Windows and macOS have no /proc: psutil's times through winx
        busy, total, _io = winx.cpu_times()["cpu"]
        idle = total - busy
    else:
        with open("/proc/stat", encoding="utf-8") as f:
            v = [int(x) for x in f.readline().split()[1:]]
        idle, total = v[3] + (v[4] if len(v) > 4 else 0), sum(v)
    was, STATE["cpu"] = STATE["cpu"], (idle, total)
    if not was or total == was[1]:
        return None
    return 100.0 * (1 - (idle - was[0]) / (total - was[1]))


def _ram():
    if not winx.PROC:                                 # HERESY 2649: the same share, from psutil through winx
        used, total, _c, _su, _st = winx.meminfo_mb()
        return 100.0 * used / max(1, total)
    info = {}
    with open("/proc/meminfo", encoding="utf-8") as f:
        for line in f:
            k, v = line.split(":", 1)
            info[k] = int(v.split()[0])
    return 100.0 * (1 - info.get("MemAvailable", 0) / max(1, info.get("MemTotal", 1)))


def _gpus():
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=utilization.gpu,memory.used,memory.total", "--format=csv,noheader,nounits"],
                             capture_output=True, text=True, timeout=15, encoding="utf-8", errors="replace").stdout
    except (OSError, subprocess.SubprocessError):
        return None
    rows = []
    for line in out.strip().splitlines():
        try:
            u, used, tot = (float(x) for x in line.split(","))
            rows.append((u, 100.0 * used / max(1.0, tot)))
        except ValueError:
            continue
    return rows or None


def _others():
    """HERESY 3114: the cards gpu_live reads besides nvidia-smi, [(load % or None, memory % or None)], None when there are none."""
    try:
        import gpu_live
        return gpu_live.perf_rows()
    except Exception:  # noqa: BLE001   not read this minute
        return None


def sample():
    """One minute's look at the machine, into its hour."""
    cpu, ram, g = _cpu(), _ram(), _gpus()
    if cpu is None:
        return None
    if g is None:
        g = _others()                                  # HERESY 3114
    us = [u for u, _ in g if u is not None] if g else []
    ms = [m for _, m in g if m is not None] if g else []
    gpu = sum(us) / len(us) if us else None
    vram = max(ms) if ms else None
    h = int(time.time() // 3600)
    with LOCK:
        c = _db()
        row = c.execute("SELECT n, cpu, ram, gpu, vram, gn, vn FROM hours WHERE hour = ?", (h,)).fetchone()
        if row:
            n = row[0]
            c.execute("UPDATE hours SET n = ?, cpu = ?, ram = ?, gpu = ?, vram = ?, gpus = ?, gn = ?, vn = ? WHERE hour = ?",
                      (n + 1, row[1] + cpu, row[2] + ram, (row[3] or 0) + (gpu or 0), max(row[4] or 0, vram or 0), len(g) if g else 0,
                       None if row[5] is None and n else (row[5] or 0) + (gpu is not None), None if row[6] is None and n else (row[6] or 0) + (vram is not None), h))
        else:
            c.execute("INSERT INTO hours (hour, n, cpu, ram, gpu, vram, gpus, gn, vn) VALUES (?, 1, ?, ?, ?, ?, ?, ?, ?)",
                      (h, cpu, ram, gpu or 0, vram or 0, len(g) if g else 0, int(gpu is not None), int(vram is not None)))
        c.commit()
    return {"cpu": cpu, "ram": ram, "gpu": gpu, "vram": vram}


def _size(p):
    total = 0
    stack = [str(p)]
    while stack:
        d = stack.pop()
        try:
            with os.scandir(d) as it:
                for e in it:
                    try:
                        if e.is_symlink():
                            continue
                        if e.is_dir(follow_symlinks=False):
                            stack.append(e.path)
                        elif e.is_file(follow_symlinks=False):
                            st = e.stat(follow_symlinks=False)   # 2649: Windows has no st_blocks: the size itself
                            total += st.st_blocks * 512 if hasattr(st, "st_blocks") else st.st_size
                    except OSError:
                        continue
        except OSError:
            continue
    return total


def sizes(force=False):
    """The Studio's folders here (links not followed) and the disks they and their links are on."""
    if not force and STATE["sizes"] and time.time() - STATE["sizes_at"] < 6 * 3600:
        return STATE["sizes"]
    kit = STATE["kit"]
    folders = []
    for name in FOLDERS:
        p = STATE["outputs"] if name == "outputs" else kit / name
        if p.exists():
            folders.append({"name": name, "bytes": _size(p.resolve())})
    mounts, seen = [], set()
    roots = [kit, STATE["outputs"]] + [kit / "datasets" / "raw" / d for d in (os.listdir(kit / "datasets" / "raw") if (kit / "datasets" / "raw").is_dir() else [])]
    for r in roots:
        try:
            real = Path(r).resolve()
            dev = os.stat(real).st_dev
        except OSError:
            continue
        if dev in seen:
            continue
        seen.add(dev)
        u = shutil.disk_usage(real)
        mounts.append({"path": _mount_of(real), "total": u.total, "used": u.used, "free": u.free})
    STATE["sizes"], STATE["sizes_at"] = {"folders": folders, "disks": mounts, "at": time.time()}, time.time()
    return STATE["sizes"]


def _mount_of(p):
    p = Path(p)
    while not os.path.ismount(p) and p != p.parent:
        p = p.parent
    home = str(Path.home())
    s = str(p)
    return "~" + s[len(home):] if s.startswith(home) else s


def takes():
    """Every take's length, the time it took and its stages, from its meta.json (cached by the file's time)."""
    out, cache = [], STATE["takes"]
    root = STATE["outputs"]
    try:
        names = os.listdir(root)
    except OSError:
        return out
    for n in names:
        f = root / n / "meta.json"
        try:
            mt = f.stat().st_mtime
        except OSError:
            continue
        hit = cache.get(n)
        if not hit or hit[0] != mt:
            try:
                m = json.loads(Path(f).read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            st = m.get("stages") or {}
            hit = (mt, {"created": m.get("created") or mt, "seconds": float(m.get("seconds") or 0), "render": float(m.get("render_seconds") or 0),
                        "model": m.get("model") or "", "score": float((st.get("score") or {}).get("seconds") or 0),
                        "music": float((st.get("music") or {}).get("seconds") or 0), "sound": float((st.get("sound") or {}).get("seconds") or 0),
                        "tokens": int((st.get("music") or {}).get("tokens") or 0), "rtf": _rtf_of(m)})
            cache[n] = hit
        out.append(hit[1])
    return out


def _rtf_of(m):
    """HERESY 3361: a take's run as its meta.json keeps it (the engine's run_speed_json, the Narrator's run_rtf): {audio, seconds, takes, backend,
    device, run, imported}, its numbers checked; None for a take made before, or a run that says no time"""
    r = m.get("rtf")
    if not isinstance(r, dict):
        return None
    try:
        audio, secs, n = float(r.get("audio") or 0), float(r.get("seconds") or 0), int(r.get("takes") or 1)
    except (TypeError, ValueError):
        return None
    if audio <= 0 or secs <= 0 or n < 1:
        return None
    return {"audio": audio, "seconds": secs, "takes": n, "backend": str(r.get("backend") or ""), "device": str(r.get("device") or ""),
            "run": str(r.get("run") or ""), "imported": bool(r.get("imported")), "room": "narrator" if m.get("model") == "reader" else "musician"}


FAMILIES = (("CUDA", ("CUDA",)), ("Arc", ("SYCL", "XPU")), ("Vulkan", ("Vulkan",)), ("Metal", ("MTL", "Metal")), ("CPU", ("CPU",)))


def family(backend):
    """HERESY 3361: a device's kind by its backend's name: CUDA (CUDA0…), Arc (the engine's SYCL0, the Narrator's XPU0), Vulkan, Metal, CPU"""
    b = str(backend or "")
    for name, starts in FAMILIES:
        if b.startswith(starts):
            return name
    return b or "?"


def speed(tk):
    """HERESY 3361 (Viktor 05.12.2026: «в общую статистику в Движке можно добавить аккумулятивные просчёты. Многих интересует, какая скорость
    генераций аудио»): every take that keeps its run, summed: the seconds of audio made, the seconds it took and their ratio (×1.3: 1.3 s of audio
    a second), per kind of device (each card under its kind) and per room. A run of several takes counts once: each take brings its share, the
    run's audio and seconds over its takes. Left out and said: decodes of kept latents (the decoder alone, tens of times faster than a song, would
    say nothing of a song's speed), takes brought in with their card from another Studio, and every take made before (no run kept: no guess)"""
    fam, rooms, cards, decodes, elsewhere, counted, since = {}, {}, {}, 0, 0, 0, None
    def add(box, key, r):
        b = box.setdefault(key, [0, 0.0, 0.0])
        b[0] += 1
        b[1] += r["audio"] / r["takes"]
        b[2] += r["seconds"] / r["takes"]
    for t in tk:
        r = t.get("rtf")
        if not r:
            continue
        if r["imported"]:
            elsewhere += 1
            continue
        if r["run"] == "decode":
            decodes += 1
            continue
        counted += 1
        since = t["created"] if since is None else min(since, t["created"])
        add(fam, family(r["backend"]), r)
        add(rooms, r["room"], r)
        add(cards, (family(r["backend"]), r["backend"], r["device"]), r)
    row = lambda b: {"takes": b[0], "audio": round(b[1], 1), "compute": round(b[2], 1), "rtf": round(b[1] / b[2], 3) if b[2] > 0 else None}
    order = [n for n, _ in FAMILIES]
    return {"backends": [dict(row(fam[f]), family=f, cards=[dict(row(cards[c]), backend=c[1], device=c[2]) for c in sorted(cards) if c[0] == f])
                         for f in sorted(fam, key=lambda f: (order.index(f) if f in order else len(order), f))],
            "rooms": [dict(row(rooms[k]), room=k) for k in ("musician", "narrator") if k in rooms],
            "counted": counted, "decodes": decodes, "elsewhere": elsewhere, "since": since}


def _day(t):
    return time.strftime("%Y-%m-%d", time.localtime(t))


def report(days=30):
    """What Engine → Performance shows."""
    now = time.time()
    today = _day(now)
    with LOCK:
        c = _db()
        beats = c.execute("SELECT minute, kind FROM beats WHERE minute >= ?", (int((now - days * 86400) // 60),)).fetchall()
        allb = c.execute("SELECT COUNT(*), SUM(kind = 'play'), MIN(minute) FROM beats").fetchone()
        hours = c.execute("SELECT hour, n, cpu, ram, gpu, vram, gpus, gn, vn FROM hours WHERE hour >= ? ORDER BY hour", (int((now - 48 * 3600) // 3600),)).fetchall()
    per = {}
    for m, k in beats:
        d = per.setdefault(_day(m * 60), [0, 0])
        d[0 if k == "work" else 1] += 1
    def mins(since):
        return sum(1 for m, _ in beats if m * 60 >= since), sum(1 for m, k in beats if m * 60 >= since and k == "play")
    t0 = time.mktime(time.strptime(today, "%Y-%m-%d"))
    tk = takes()
    recent = [t for t in tk if t["created"] >= now - days * 86400]
    def rtf(rows):
        r = [t["seconds"] / t["render"] for t in rows if t["render"] > 0 and t["seconds"] > 0]
        return round(statistics.median(r), 3) if r else None
    models = {}
    for t in recent:
        models.setdefault(t["model"] or "?", []).append(t)
    stages = {k: sum(t[k] for t in recent) for k in ("score", "music", "sound")}
    tday = {}
    for t in recent:
        d = tday.setdefault(_day(t["created"]), [0, 0.0])
        d[0] += 1
        d[1] += t["seconds"]
    return {
        "time": {"today": mins(t0), "week": mins(now - 7 * 86400), "month": mins(now - 30 * 86400),
                 "all": [allb[0] or 0, allb[1] or 0], "since": allb[2] * 60 if allb[2] else None,
                 "days": [[d, per.get(d, [0, 0])[0], per.get(d, [0, 0])[1]] for d in (_day(now - i * 86400) for i in range(days - 1, -1, -1))]},
        "takes": {"all": len(tk), "today": sum(1 for t in tk if t["created"] >= t0), "week": sum(1 for t in tk if t["created"] >= now - 7 * 86400), "month": len(recent),
                  "audio_all": round(sum(t["seconds"] for t in tk)), "audio_month": round(sum(t["seconds"] for t in recent)),
                  "rtf_month": rtf(recent), "render_median": round(statistics.median([t["render"] for t in recent if t["render"] > 0]), 1) if any(t["render"] > 0 for t in recent) else None,
                  "models": sorted(([m, len(v), rtf(v)] for m, v in models.items()), key=lambda x: -x[1])[:6],
                  "stages": {k: round(v) for k, v in stages.items()},
                  "days": [[d, tday.get(d, [0, 0])[0], round(tday.get(d, [0, 0])[1])] for d in (_day(now - i * 86400) for i in range(days - 1, -1, -1))]},
        # HERESY 3114: an hour kept since then averages its load over the minutes that had one (gn) and shows its memory only where one was read (vn);
        # an hour kept before (gn NULL) as it always was
        "machine": [{"hour": h * 3600, "cpu": round(cp / n, 1), "ram": round(ra / n, 1),
                     "gpu": (round(gp / gn, 1) if gn else None) if gn is not None else (round(gp / n, 1) if g else None),
                     "vram": (round(vr, 1) if vn else None) if vn is not None else (round(vr, 1) if g else None)}
                    for h, n, cp, ra, gp, vr, g, gn, vn in hours],
        "speed": speed(tk),                            # HERESY 3361: every take that keeps its run, per device and per room, from the first
        "disks": STATE["sizes"],                       # measured in the background; None until the first measure
        "measuring": STATE.get("measuring", False),
    }


def _loop():
    while True:
        try:
            sample()
        except Exception as e:                         # the next minute tries again
            print(f"[lab] perf: {e}", flush=True)
        time.sleep(60)


def measure():
    """The folders and disks measured again, in the background (a button on the page)."""
    if STATE.get("measuring"):
        return {"measuring": True}
    def run():
        STATE["measuring"] = True
        try:
            sizes(force=True)
        except Exception as e:
            print(f"[lab] perf sizes: {e}", flush=True)
        finally:
            STATE["measuring"] = False
    threading.Thread(target=run, daemon=True).start()
    return {"measuring": True}


def _sizes_loop():
    time.sleep(30)                                     # not in the lab's first seconds
    while True:
        measure()
        time.sleep(6 * 3600)


def start(kit, outputs):
    STATE["kit"], STATE["outputs"] = Path(kit), Path(outputs)
    if STATE["started"]:
        return
    STATE["started"] = True
    _cpu()
    threading.Thread(target=_loop, daemon=True).start()
    threading.Thread(target=_sizes_loop, daemon=True).start()
