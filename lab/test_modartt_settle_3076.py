"""HERESY 3076: the Modartt catalog's bulk sampling (Organteq, Airteq) waits for the engine's own word held, without a program. A stub engine as the
experiment of 27.11.2026 measured Organteq on Linux: each command (a preset loaded, values set) is taken in turn and computed a moment after it
came (getInfo, asked at once, says nothing is computing yet), its values read back only once computed. The catalog as it is now reads every sample
back as set; the settle as it was (out at the first «not computing») reads a sample back as the preset's own values, so the check can fail. Pianoteq's
own path (a parameter at a time) keeps the quick settle; the bulk products' catalogs of before are built again (their key's format), Pianoteq's kept.
    python3 lab/test_modartt_settle_3076.py"""
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import modartt  # noqa: E402

bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:500] + ")"))
    if not ok:
        bad.append(what)


GAP, DUR = 0.007, 0.03                                  # the computation begins 7 ms after the command (measured: 1 to 8 ms), lasts a moment
IDS = ["Crescendo Pedal", "Swell Pedal", "Stop[1]", "Stop[2]", "Coupler Switch[1]"]
OWN = {"Crescendo Pedal": 0.0, "Swell Pedal": 1.0, "Stop[1]": 1.0, "Stop[2]": 0.0, "Coupler Switch[1]": 0.0}


class Engine:
    """commands taken in turn: each starts GAP after it came (or after the one before ended), computes DUR, then its values are read back"""
    def __init__(self, at_once=False):
        self.cmds, self.at_once = [], at_once

    def put(self, values):
        now = time.time()
        start = max([now] + [c[1] for c in self.cmds]) + GAP
        self.cmds.append((start, start + DUR, values))

    def busy(self):
        now = time.time()
        return any(s <= now < e for s, e, _v in self.cmds)

    def values(self):
        now, v = time.time(), dict(OWN)
        for s, e, vals in self.cmds:
            if self.at_once or e <= now:
                v.update(vals)
        return v


class Server:
    engine = None

    def __init__(self, kit):
        pass

    def call(self, method, params=None, timeout=30):
        E = Server.engine
        if method == "getInfo":
            return [{"version": "2.1.2", "product_name": "Organteq Trial", "computing_parameter_update": E.busy(), "current_preset": {"name": "Organ A"}}]
        if method == "getListOfPresets":
            return [] if (params or {}).get("preset_type") else [{"name": "Organ A", "bank": "", "class": "Pipe Organ", "instr": "Organ"}]
        if method == "getActivationInfo":
            return [{"status": "demo", "addons": []}]
        if method == "loadPreset":
            E.put(dict(OWN))
            return None
        if method == "setParameters":
            E.put({q["id"]: q["normalized_value"] for q in params["list"]})
            return None
        if method == "getParameters":
            return [{"id": k, "name": k, "normalized_value": v, "text": str(round(v * 100))} for k, v in E.values().items()]
        raise AssertionError(method)


def build(slug, settle=None, at_once=False):
    m = modartt.live(slug)
    kept, holds = {}, []
    was = (m.Server, m._key, m._save_catalog)
    m.Server, m._key, m._save_catalog = Server, (lambda kit: "k"), (lambda kit, c: kept.setdefault("c", c))
    real_off = m._until_off
    m._until_off = lambda srv, ok, limit: holds.append(1) or real_off(srv, ok, limit)
    real_settle = m._settle
    if settle is not None:
        m._settle = settle
    m.SETTLE = 0.05
    Server.engine = Engine(at_once)
    try:
        c = m.catalog(Path(tempfile.gettempdir()), refresh=True)
    finally:
        m._settle, m._until_off = real_settle, real_off
        m.Server, m._key, m._save_catalog = was
    return c, len(holds)


def stale(c):
    return [(pid, s) for pid, meta in c["params"].items() for s in meta["scale"] if abs(s[0] - s[1]) > 0.002]


c, holds = build("organteq")
check("Organteq's catalog as it is now: every sample of every parameter read back as set (the crescendo «30» at 0.30), its settles held (42)",
      not stale(c) and c["params"]["Crescendo Pedal"]["scale"][6] == [0.3, 0.3, "30"] and holds == 42, (stale(c)[:4], holds))
m = modartt.live("organteq")


def old_settle(srv, limit=5.0, hold=False):
    """the settle before 3076: out at the first «not computing»"""
    t0 = time.time()
    while time.time() - t0 < limit:
        i = srv.call("getInfo")
        i = (i[0] if isinstance(i, list) else i) or {}
        if not i.get("computing_parameter_update"):
            return
        time.sleep(0.05)


c0, _h = build("organteq", settle=old_settle)
st = stale(c0)
check("  and it can fail: the settle as it was reads samples back as the preset's own values (the crescendo «0» at 0.30, as our machine's catalog of 04.11 did)",
      len(st) > 0 and c0["params"]["Crescendo Pedal"]["scale"][6][2] == "0", st[:4])
ca, holds_a = build("airteq")
check("Airteq, sampled all at once too: read back as set, its settles held", not stale(ca) and holds_a == 42, (stale(ca)[:3], holds_a))
cp, holds_p = build("pianoteq", at_once=True)
check("Pianoteq's own path (a parameter at a time, its values read back at once as the experiment found): the quick settle, never held",
      not stale(cp) and holds_p == 0 and len(cp["params"]["Crescendo Pedal"]["scale"]) == 21, (stale(cp)[:3], holds_p))
# the catalogs built before 3076: the bulk products' key changes (built again), Pianoteq's stays
tmp = Path(tempfile.mkdtemp(prefix="settle-3076-"))
b = tmp / "a" / "b" / "c" / "Organteq 2"
b.parent.mkdir(parents=True)
b.write_text("x")
keys = {}
for slug in ("organteq", "pianoteq"):
    modartt.live(slug).find = lambda kit, _b=b: _b
for slug in ("organteq", "pianoteq"):
    mm = modartt.live(slug)
    keys[slug] = mm._key(tmp)
    was = mm.FORMAT_BULK
    mm.FORMAT_BULK = mm.FORMAT
    keys[slug + "-as-before"] = mm._key(tmp)
    mm.FORMAT_BULK = was
check("the bulk products' catalogs of before are built again (their key's format 4), Pianoteq's kept (its key as before)",
      keys["organteq"] != keys["organteq-as-before"] and keys["pianoteq"] == keys["pianoteq-as-before"] and modartt.live("organteq").FORMAT_BULK == 4, keys)
print("test_modartt_settle_3076:", "FAILED " + ", ".join(bad) if bad else "all passed")
sys.exit(1 if bad else 0)
