"""HERESY 3096 (Viktor 28.11.2026: «Нужна проверка и оверлей попап с "больше не показывать это уведомление", и чексамами по установленным весам — в
Движке, с метками цветами, что наше, а что якобы наше»; «именно в нашу Студию если попадёт переквант, его вылавливать»): the weights installed in
this Studio (models/ and loras/) against heresy/weights-registry.tsv.

Each file is one of:
  ours      its SHA-256 is one of ours (goldhub), or the checked copy of another author's file we fetch («fetched» in the registry)
  pretend   «якобы наше»: its name is one of the registry's, its contents are not (a requant or a copy under our name)
  unknown   its name is not in the registry: not ours to judge
  unread    its name is in the registry and its size is right, but its sum has not been read yet

Two passes. The quick one reads names and sizes only (no file is opened): a file named as ours whose size is none of ours is «pretend» at once,
since a requant or another format never has our bytes' count; it is what the page asks on its start. The full one reads every sum, in a worker
process of its own at the lowest CPU and disk priority, and keeps each sum by (path, size, mtime) in user/weights-sums.json, so a file is read once
until it changes; it runs only when asked (Engine → Models and LoRAs → Installed weights → Check sums), never at start.

    GET  /weights/sums            the quick pass with every sum kept so far, and the full pass's progress
    POST /weights/sums {"run": true}   start the full pass (409 while it runs)
    python3 lab/weights_sums.py --scan KIT CONFIG_DIR   the worker"""
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

WEIGHT = (".gguf", ".safetensors", ".pt", ".pth", ".ckpt", ".th", ".bin", ".onnx", ".nam")
ROOTS = ("models", "loras")
CHUNK = 8 << 20
# a name many models share (model.safetensors, a shard «model-00001-of-00004»…) says nothing alone, nor with one folder (vae/, transformer/): it is
# known by its two folders and its name, the model's own folder among them
GENERIC = re.compile(r"^(?:model|pytorch_model|diffusion_pytorch_model|adapter_model|consolidated|flax_model|tf_model)(?:[.-][^/]*)?\.[a-z]+$|^model-\d+-of-\d+", re.I)


def key(path):
    """the name a file is known by: its own, or its two folders' and its own where the name is one many models share"""
    parts = str(path).replace("\\", "/").rstrip("/").split("/")
    return parts[-1] if not GENERIC.match(parts[-1]) else "/".join(parts[-3:])


def registry(kit):
    """{sha: row} and {name: [row, …]} from heresy/weights-registry.tsv (row: name, bytes, sha, origin, source, path); empty when it is not there"""
    by_sha, by_name = {}, {}
    p = Path(kit) / "heresy" / "weights-registry.tsv"
    try:
        lines = p.read_text(encoding="utf-8").splitlines()
    except OSError:
        return by_sha, by_name
    for line in lines:
        if not line or line.startswith("#"):
            continue
        f = line.split("\t")
        if len(f) < 5:
            continue
        row = {"name": f[0], "bytes": int(f[1]), "sha": f[2], "origin": f[3], "source": f[4], "path": f[5] if len(f) > 5 else ""}
        by_sha.setdefault(row["sha"], row)
        by_name.setdefault(key(row["path"] or row["name"]), []).append(row)
    return by_sha, by_name


def files(kit):
    """every weight file under models/ and loras/, symlinked folders followed once: [(relative path, Path, size, mtime_ns)]"""
    kit, out, seen = Path(kit), [], set()
    for top in ROOTS:
        base = kit / top
        if not base.is_dir():
            continue
        for d, subs, names in os.walk(base, followlinks=True):
            try:
                real = os.path.realpath(d)
            except OSError:
                continue
            if real in seen:
                subs[:] = []
                continue
            seen.add(real)
            subs[:] = [s for s in subs if not s.startswith(".")]
            for n in names:
                if not n.lower().endswith(WEIGHT) or n.endswith(".part"):
                    continue
                p = Path(d) / n
                try:
                    st = p.stat()
                except OSError:
                    continue
                if st.st_size <= 0:
                    continue
                out.append((str(p.relative_to(kit)), p, st.st_size, st.st_mtime_ns))
    return out


def _cache_path(config_dir):
    return Path(config_dir) / "weights-sums.json"


def _progress_path(config_dir):
    return Path(config_dir) / "weights-sums.progress.json"


def _load(p):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _save(p, data, tries=40):
    """HERESY 3304 (the 2.1.2 Windows VM round 3, 07.12.2026: Check sums stopped after 2 of 6 files and the panel said «its sum not read yet» for
    the rest forever): on Windows a file another process holds open cannot be replaced, and the lab's GET /weights/sums reads these two files while
    the worker writes them (19 ms there); the replace raised PermissionError, the except branch's save raised it again, and the worker, its stderr
    in nothing, ended with neither its sums nor «finished». So the replace is tried again while a reader holds the file, up to ~5 s; past that
    the error is raised as before."""
    p = Path(p)
    tmp = p.with_name(p.name + ".part")
    text = json.dumps(data, ensure_ascii=False)
    for i in range(tries):
        try:
            tmp.write_text(text, encoding="utf-8")
            tmp.replace(p)
            return
        except PermissionError:
            if i == tries - 1:
                raise
            time.sleep(0.05 * (1 + i // 10))


def mark(name, size, sha, by_sha, by_name):   # name: key(path)
    """(mark, the registry row it answers to or None)"""
    if sha and sha in by_sha:
        return "ours", by_sha[sha]
    rows = by_name.get(name) or []
    if not rows:
        return "unknown", None
    if sha:
        return "pretend", rows[0]
    if all(r["bytes"] != size for r in rows):               # the quick pass: our name, none of our sizes
        return "pretend", rows[0]
    return "unread", rows[0]


def report(kit, config_dir):
    """the quick pass with every sum kept so far, and the worker's progress; opens no file"""
    by_sha, by_name = registry(kit)
    # HERESY 3279: the progress before the sums. The worker writes its last sum, then «finished»; read the other way round, a report could
    # take the sums from just before the last one and the progress from just after it, «finished» over a file still «unread»
    prog = _load(_progress_path(config_dir))
    cache = _load(_cache_path(config_dir))
    rows, counts = [], {"ours": 0, "pretend": 0, "unknown": 0, "unread": 0}
    for rel, _p, size, mtime in files(kit):
        c = cache.get(rel)
        sha = c[2] if c and c[0] == size and c[1] == mtime else ""
        m, row = mark(key(rel), size, sha, by_sha, by_name)
        counts[m] += 1
        rows.append({"path": rel, "bytes": size, "mark": m, "sha": sha, "origin": row["origin"] if row and m == "ours" else "",
                     "source": row["source"] if row else "", "want": row["sha"] if row and m == "pretend" else ""})
    running = bool(prog.get("pid")) and _alive(prog["pid"]) and not prog.get("finished")
    progress = {k: prog.get(k) for k in ("done", "total", "bytes", "bytes_total", "started", "finished", "error", "current")}
    if prog.get("pid") and not running and not prog.get("finished"):
        # HERESY 3304: the worker gone before its end (killed, or a death its own except could not write down): said, never «not read yet»
        # forever. Read once more first: a worker that wrote «finished» and ended between the two reads above did end whole
        again = _load(_progress_path(config_dir))
        if again.get("finished"):
            progress = {k: again.get(k) for k in progress}
        elif not prog.get("error"):
            last = _worker_said(kit, prog.get("started") or 0)
            progress["error"] = ("the reader stopped before its end, its worker gone" + (f" ({last})" if last else "") +
                                 "; Check sums goes on from the file it stopped at")
            progress["stopped"] = True
    return {"registry": len(by_sha), "counts": counts, "files": rows, "running": running, "progress": progress}


def _worker_log(kit):
    return Path(kit) / "tmp" / "weights-sums-worker.log"


def _worker_said(kit, since):
    """the worker's last line of its own (its stderr), when it wrote one for this run"""
    p = _worker_log(kit)
    try:
        if p.stat().st_mtime + 1 < since:
            return ""
        lines = [ln.strip() for ln in p.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip()]
    except OSError:
        return ""
    return lines[-1][:200] if lines else ""


def _alive(pid):
    import winx                    # the lab's own (the worker runs -I and never asks); os.kill(pid, 0) is a Ctrl+C on Windows
    return winx.alive(pid)


def start(kit, config_dir, py=None):
    """(status, answer): the full pass in a worker process of its own, at the lowest priority"""
    prog = _load(_progress_path(config_dir))
    if prog.get("pid") and _alive(prog["pid"]) and not prog.get("finished"):
        return 409, {"error": "the sums are being read already"}
    cmd = [str(py or sys.executable), "-I", str(Path(__file__).resolve()), "--scan", str(kit), str(config_dir)]
    import winx                    # HERESY 2934's lock: the niceness by winx, none on Windows
    cmd = winx.nice(19) + (["ionice", "-c", "3"] if os.name != "nt" and _which("ionice") else []) + cmd
    _save(_progress_path(config_dir), {"pid": 0, "started": int(time.time()), "done": 0, "total": 0, "finished": 0, "error": ""})
    # HERESY 3304: its stderr into tmp/weights-sums-worker.log (was nowhere), so a death the progress could not hold leaves its reason
    try:
        _worker_log(kit).parent.mkdir(parents=True, exist_ok=True)
        err = open(_worker_log(kit), "w", encoding="utf-8")
    except OSError:
        err = None
    try:
        p = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=err or subprocess.DEVNULL, start_new_session=True,
                             env=dict(os.environ, CUDA_VISIBLE_DEVICES=""))
    finally:
        if err:
            err.close()
    prog = _load(_progress_path(config_dir))
    prog["pid"] = p.pid
    _save(_progress_path(config_dir), prog)
    return 202, {"started": True, "pid": p.pid}


def _which(name):
    from shutil import which
    return which(name)


def scan(kit, config_dir):
    """the worker: every file whose (size, mtime) has no sum kept is read; the cache written after each file, the progress every second"""
    cache_p, prog_p = _cache_path(config_dir), _progress_path(config_dir)
    cache, todo = _load(cache_p), []
    listed = files(kit)
    for rel, p, size, mtime in listed:
        c = cache.get(rel)
        if not (c and c[0] == size and c[1] == mtime):
            todo.append((rel, p, size, mtime))
    live = {rel for rel, *_ in listed}
    cache = {k: v for k, v in cache.items() if k in live}       # a file gone leaves no sum behind
    prog = {"pid": os.getpid(), "started": int(time.time()), "done": 0, "total": len(todo), "bytes": 0,
            "bytes_total": sum(t[2] for t in todo), "finished": 0, "error": "", "current": ""}
    _keep(prog_p, prog)
    last = 0.0
    try:
        for rel, p, size, mtime in todo:
            prog["current"] = rel
            h = hashlib.sha256()
            with open(p, "rb") as f:
                while True:
                    b = f.read(CHUNK)
                    if not b:
                        break
                    h.update(b)
                    prog["bytes"] += len(b)
                    if time.time() - last > 1:
                        _keep(prog_p, prog)                      # HERESY 3304: a progress line lost is no sum lost
                        last = time.time()
            cache[rel] = [size, mtime, h.hexdigest()]
            _keep(cache_p, cache)                                # kept again at the end, with every sum
            prog["done"] += 1
    except Exception as e:                                       # said, never a quiet «all ours»
        prog["error"] = f"{type(e).__name__}: {e}"[:300]
    prog["current"] = ""
    prog["finished"] = int(time.time())
    # HERESY 3304: the last two saves guarded: the sums that cannot be written are said in the progress, and a progress that cannot be written
    # either is tried once more after a pause, then said on stderr (tmp/weights-sums-worker.log) for the report's «the reader stopped»
    try:
        _save(cache_p, cache)
    except OSError as e:
        prog["error"] = prog["error"] or f"the sums read could not be kept ({type(e).__name__}: {e})"[:300]
    for wait in (0, 2):
        time.sleep(wait)
        try:
            _save(prog_p, prog)
            break
        except OSError as e:
            print(f"weights_sums: the progress could not be written: {type(e).__name__}: {e}", file=sys.stderr, flush=True)


def _keep(p, data):
    """a save on the way: retried by _save, and when it still fails, left for the next one"""
    try:
        _save(p, data)
    except OSError as e:
        print(f"weights_sums: {Path(p).name} not written this time: {type(e).__name__}: {e}", file=sys.stderr, flush=True)


if __name__ == "__main__" and len(sys.argv) == 4 and sys.argv[1] == "--scan":
    scan(sys.argv[2], sys.argv[3])
