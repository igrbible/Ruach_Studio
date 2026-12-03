"""HERESY 3166 · 3167: Engine → Disk space, the lab's half (storage.py) in made-up Studios: the folder's tree by category (models by family,
outputs by realm and workspace, the user's data, the caches in and out of the folder, the trash by the Librarian's days and the Artist's, the rest),
each file once (a hard link), links not followed but a folder of the user's work moved elsewhere measured there, the biggest workspaces, a measure cut
short said partial; the lab's side: a measure in a child at the lowest priority, cached and answered at once, not started again while one runs or
within the minute; the watchdog's answer from places.py's counts and the disk.   python3 lab/test_storage_3167.py"""
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import storage  # noqa: E402

fails = 0


def check(what, ok, said=""):
    global fails
    fails += not ok
    print(("PASS " if ok else "FAIL ") + what + ("" if ok else f"  ({said})"))


def put(p, n):
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "wb") as f:
        f.write(os.urandom(n))       # not sparse: the room it takes is its length, rounded up to blocks


def take(out, name, n, realm="", parent=""):
    put(out / name / "song.flac", n)
    (out / name / "meta.json").write_text(json.dumps({"title": name, **({"realm": realm} if realm else {})}))
    (out / name / "request.json").write_text(json.dumps({"parent": parent} if parent else {}))


def find(node, pred):
    if pred(node):
        return node
    for c in node.get("c") or []:
        r = find(c, pred)
        if r:
            return r
    return None


def near(a, b, slack=256 * 1024):
    return abs(a - b) <= slack


MB = 1 << 20
with tempfile.TemporaryDirectory() as d, tempfile.TemporaryDirectory() as away, tempfile.TemporaryDirectory() as home_cache:
    os.environ["XDG_CACHE_HOME"] = home_cache           # the caches outside the folder: made up too (the machine's own uv cache is never walked here)
    os.environ.pop("HF_HOME", None)
    put(Path(home_cache) / "uv" / "wheel.whl", 1 * MB)
    kit, cfg = Path(d) / "studio", Path(d) / "studio" / "user"
    put(kit / "models" / "engine" / "yue2" / "a.gguf", 8 * MB)   # paths: repo (a made-up Studio's own layout)
    put(kit / "models" / "artist" / "painter.gguf", 4 * MB)   # paths: repo (a made-up Studio's own layout)
    os.link(kit / "models" / "engine" / "yue2" / "a.gguf", kit / "models" / "engine" / "yue2" / "a-again.gguf")   # paths: repo (a made-up Studio's own layout); one file, two names
    os.symlink("engine/yue2/a.gguf", kit / "models" / "a-link.gguf")   # paths: repo (a made-up Studio's own layout); a link: not followed
    put(kit / "loras" / "mine.safetensors", 1 * MB)
    out = kit / "outputs"
    take(out, "t-song", 3 * MB)
    take(out, "t-child", 1 * MB, parent="t-song")
    take(out, "t-read", 2 * MB, realm="reader")
    take(out, "t-alone", 1 * MB)
    put(out / "export.zip", 1 * MB)                     # not a take
    cfg.mkdir(parents=True, exist_ok=True)
    (cfg / "collection.json").write_text(json.dumps({
        "workspaces": {"Songs": ["t-song"], "Songs / Mixes": ["t-child", "t-read"], "Book": ["t-read"], "Other": ["t-song"]},
        "ws_realm": {"Book": "reader"}}))
    put(cfg / "settings.json", 64 * 1024)
    put(kit / "writer" / "doc.json", 64 * 1024)
    put(kit / "trash" / "2026-12-01" / "t-old" / "song.flac", 2 * MB)
    (kit / "trash" / "2026-12-01" / "t-old" / "meta.json").write_text("{}")
    put(kit / "trash" / "artist" / "run1" / "p.png", 1 * MB)
    put(kit / "tmp" / "scratch.bin", 2 * MB)
    put(kit / "build" / "yue-server", 3 * MB)
    put(kit / "start.sh", 4096)
    os.symlink("models/artist", kit / "artwork")   # paths: repo (a made-up Studio's own layout); a link into the folder at its top: not counted twice
    put(Path(away) / "art" / "run" / "pic.png", 2 * MB)  # the Artist's pictures moved to another disk (places.py's link)
    os.symlink(Path(away) / "art", kit / "artist")
    t = storage.scan_tree(kit, cfg)
    root = t["tree"]
    cats = {c["cat"]: c for c in root["c"]}
    check("six categories in their order, each with what it holds", [c["cat"] for c in root["c"]] == ["models", "outputs", "user", "caches", "trash", "rest"]
          or [c["cat"] for c in root["c"]] == ["models", "outputs", "user", "trash", "rest"], [c["cat"] for c in root["c"]])
    fam = {c.get("n"): c["b"] for c in cats["models"]["c"]}
    check("  the models by family (models/'s folders laid open), loras/ beside them; the hard link once, the link not at all",
          near(fam.get("engine", 0), 8 * MB, 64 * 1024) and near(fam.get("artist", 0), 4 * MB, 64 * 1024) and "loras" in fam, fam)
    realms = {c.get("realm"): c for c in cats["outputs"]["c"] if c.get("realm")}
    mus = {(c.get("ws") or ("none" if c.get("none") else "?")): c for c in realms["creator"]["c"]}
    nar = {(c.get("ws") or ("none" if c.get("none") else "?")): c for c in realms["reader"]["c"]}
    check("  the outputs by realm: the Musician's three songs (the child of a song its song's), the Narrator's reading",
          sum(c["takes"] for c in mus.values()) == 3 and sum(c["takes"] for c in nar.values()) == 1, {k: v["takes"] for k, v in mus.items()})
    check("  each take once, in the first workspace of its realm it stands in (a section counts in its workspace), «not in a workspace» when none",
          mus.get("Songs", {}).get("takes") == 2 and mus.get("none", {}).get("takes") == 1 and nar.get("Book", {}).get("takes") == 1, sorted(mus))
    art = [c for c in cats["outputs"]["c"] if c.get("n") == "artist"]
    check("  the Artist's pictures moved to another disk measured where they live, said so",
          len(art) == 1 and near(art[0]["b"], 2 * MB, 64 * 1024) and art[0].get("elsewhere") == str(Path(away) / "art"), art)
    loose = [c for c in cats["outputs"]["c"] if c.get("loose")]
    check("  what in outputs/ is not a take: «other files»", len(loose) == 1 and near(loose[0]["b"], 1 * MB, 64 * 1024), loose)
    big = {w[0]: w for w in t["workspaces"]}
    check("the biggest workspaces: each its takes' whole size, a take in two counted in each (Songs holds its section's)",
          big.get("Songs", [0, 0, 0])[2] == 3 and big.get("Other", [0, 0, 0])[2] == 1 and big.get("Book", [0, 0, 0, ""])[3] == "reader", t["workspaces"])
    check("  biggest first", [w[1] for w in t["workspaces"]] == sorted((w[1] for w in t["workspaces"]), reverse=True), t["workspaces"])
    user = {c.get("n"): c for c in cats["user"]["c"]}
    check("your data: user/ and the Writer's documents", "user" in user and "writer" in user, sorted(user))
    tr = cats["trash"]["c"]
    lib = [c for c in tr if c.get("library_trash")]
    artt = [c for c in tr if c.get("artist_trash")]
    check("the trash: the Librarian's by day in one part, the Artist's beside it",
          len(lib) == 1 and lib[0]["c"][0]["n"] == "2026-12-01" and len(artt) == 1, tr)
    rest = {c.get("n") or ("files" if c.get("loose") else "?"): c for c in cats["rest"]["c"]}
    check("the rest: build/ and the loose files at the top; a link at the top into the folder (artwork) not counted", "build" in rest and "files" in rest and "artwork" not in rest, sorted(rest))
    tmpc = [c for c in cats["caches"]["c"] if c.get("n") == "tmp"]
    uv = [c for c in cats["caches"]["c"] if c.get("n") == "uv"]
    check("the caches: tmp/ in the folder, uv's in the home folder marked outside it", len(tmpc) == 1 and not tmpc[0].get("outside") and len(uv) == 1
          and uv[0].get("outside") and near(uv[0]["b"], 1 * MB, 64 * 1024), [(c.get("n"), c.get("outside")) for c in cats["caches"]["c"]])
    total = sum(c["b"] for c in root["c"])
    check("the root is the sum of its categories, every node the sum of its parts", root["b"] == total and all(
        (not n.get("c")) or n["b"] >= sum(k["b"] for k in n["c"]) for n in [root] + root["c"]), (root["b"], total))
    storage.KEEP, keep = 3, storage.KEEP
    m = storage.merge({"n": "x", "p": "/x", "b": 0, "f": 0, "k": "rest", "c": [{"n": str(i), "b": 10 - i, "f": 1} for i in range(6)]})
    storage.KEEP = keep
    check("a node keeps its biggest parts and one «+N» for the rest, the sum the same", [k.get("n") or "+" + str(k.get("more")) for k in m["c"]] == ["0", "1", "+4"] and m["b"] == 45, m)
    cut = storage.scan_tree(kit, cfg, limit=-1)
    check("a measure past its limit says partial", cut["partial"] is True, cut["partial"])

    # ---------------------------------------------------------------------------------------------------- the lab's side
    class Places:
        def listing(self, refresh=False):
            return {"places": [{"name": "outputs", "path": str(kit / "outputs"), "real": str(kit / "outputs"), "linked": False, "bytes": 123, "files": 9,
                                "counted": 1.0, "counting": False},
                               {"name": "trash", "path": str(kit / "trash"), "real": str(kit / "trash"), "bytes": 45, "files": 3, "counted": 1.0}]}
    storage.setup(kit, cfg, places=Places(), say=lambda s: None)
    a = storage.tree()
    check("GET /storage with nothing measured: answered at once, a measure started in a child", a["tree"] is None and a["scanning"] is True and a["disk"]["total"] > 0, a)
    pid = storage.S["proc"].pid if storage.S["proc"] else 0
    nice = None
    try:
        for _ in range(50):
            stat = open(f"/proc/{pid}/stat").read().rsplit(")", 1)[1].split()
            nice = int(stat[16])
            if nice == 19:
                break
            time.sleep(0.02)
    except (OSError, ValueError, IndexError):
        pass
    check("  the child at niceness 19 (Linux)", nice == 19 or not sys.platform.startswith("linux") or nice is None, nice)
    b = storage.tree()
    check("  asked again while it runs: none started beside it", b["scanning"] is True and storage.S["proc"] is not None and storage.S["proc"].pid == pid, b)
    for _ in range(300):
        if not storage._running():
            break
        time.sleep(0.1)
    c = storage.tree()
    check("  its tree cached and answered (tmp/storage-tree.json), nothing started again", c["tree"] and c["scanning"] is False and c["at"] and not c["error"]
          and storage.cache_file(kit).is_file(), c.get("error"))
    e = storage.scan()
    check("GET /storage?scan=1 within the minute of the last: not started, said", e.get("said") == "counted a moment ago" and e["scanning"] is False, e)
    storage.S["ended"] = time.time() - 120
    old = json.load(open(storage.cache_file(kit)))
    old["at"] = time.time() - 120
    json.dump(old, open(storage.cache_file(kit), "w"))
    f = storage.scan()
    check("  a minute later: started", f["scanning"] is True and not f.get("said"), f)
    for _ in range(300):
        if not storage._running():
            break
        time.sleep(0.1)
    old = json.load(open(storage.cache_file(kit)))
    old["at"] = time.time() - storage.EVERY - 5
    json.dump(old, open(storage.cache_file(kit), "w"))
    storage.S["ended"] = time.time() - 120
    g = storage.tree()
    check("GET /storage over a tree older than an hour: the old tree at once, a new measure started", g["tree"] and g["scanning"] is True, g.get("scanning"))
    for _ in range(300):
        if not storage._running():
            break
        time.sleep(0.1)
    w = storage.watch()
    check("GET /storage/watch: the outputs' and the trash's counts (places.py's), the disk, the biggest workspaces of the last measure, the takes in the trash",
          w["outputs"]["bytes"] == 123 and w["trash"]["bytes"] == 45 and w["disk"]["free"] > 0 and w["workspaces"] and w["trash_takes"] == 1, w)

    class Broken:
        def listing(self, refresh=False):
            raise OSError("no disk")
    storage.setup(kit, cfg, places=Broken(), say=lambda s: None)
    x = storage.watch()
    check("  folders that cannot be read: said, never a size of nothing", "error" in x and "outputs" not in x, x)
    # the child left by a lab before this one is not doubled
    storage.setup(kit, cfg, places=Places(), say=lambda s: None)
    sleeper = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(5)", "storage.py"])
    storage.S["proc"] = None
    storage._pid_file().write_text(str(sleeper.pid))
    old = json.load(open(storage.cache_file(kit)))
    old["at"] = 0
    json.dump(old, open(storage.cache_file(kit), "w"))
    storage.S["ended"] = 0
    y = storage.tree()
    check("a measure a lab before this one left running counts as running: none started beside it", y["scanning"] is True and storage.S["proc"] is None, y.get("scanning"))
    sleeper.kill()
    sleeper.wait()
print(f"\n{'FAILED' if fails else 'OK'}: {fails} failed")
sys.exit(1 if fails else 0)
