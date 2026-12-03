"""HERESY 3141, 3142: the 💎 sets under their models' roots. A collection of before («💎 Musical Styles / Pop», «💎 Keys Probe») moved once under
«💎 YuE2-3B» (3148: «💎 YuE2 vs Others / 01 · x», the Ring, stays a root of its own) with everything a rename carries (the takes, the locks, the pins, the notes, the playlist, ws_moved), a copy beside it first, a
flag, never twice; a set whose new place is taken or would go past two levels of sections kept as it is; a user's own workspace and the 4.6B's root left
alone. diamond.py: a workspace.json published under the old top name read as the nested set; a 4.6B set not in the bucket yet left out of the listing.
Made-up takes only, in a temporary folder. python3 lab/test_diamond_roots_3141.py"""
import json
import sys
import tempfile
import urllib.error
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import collection as C  # noqa: E402
import diamond as D  # noqa: E402

bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got) + ")"))
    if not ok:
        bad.append(what)


G = "\U0001f48e"
MS, KP, VS, ROOT = G + " Musical Styles", G + " Keys Probe", G + " YuE2 vs Others", G + " YuE2-3B"
before = {"workspaces": {MS: ["t-ms-1"], MS + " / Pop": ["t-pop-1", "t-pop-2"], KP: ["t-kp-1"], VS: [], VS + " / 01 · x": ["t-vs-1"],
                         "Mine": ["t-mine"], G + " FTW-4.6B": [], G + " FTW-4.6B / Keys Probe": ["t-f-1"]},
          "locks": {MS: {"workspace": True}, KP: {"workspace": True}}, "pins": {MS + " / Pop": ["t-pop-1"]}, "ws_notes": {MS: "the styles, heard"},
          "playlist": ["t-mine", "@ws:" + KP], "frozen": [], "archived": [], "blind": [], "fresh_since": 1}
with tempfile.TemporaryDirectory() as tmp:
    cfg = Path(tmp)
    (cfg / "collection.json").write_text(json.dumps(before, ensure_ascii=False), encoding="utf-8")
    said = []
    did = C.nest_diamonds_once(cfg, said.append)
    d = C.load(cfg)
    W = d["workspaces"]
    check("the 3B sets under one root: the set and its sections", all(w in W for w in (ROOT, ROOT + " / Musical Styles", ROOT + " / Musical Styles / Pop",
          ROOT + " / Keys Probe")) and not any(w in W for w in (MS, MS + " / Pop", KP)), sorted(W))
    check("  «💎 YuE2 vs Others» (the Ring) stays a root of its own, its sections and takes where they were (3148)", W.get(VS) == [] and W.get(VS + " / 01 · x") == ["t-vs-1"] and
          not any(w.startswith(ROOT + " / YuE2 vs Others") for w in W) and VS + " / 01 · x" not in d["ws_moved"], sorted(W))
    check("  their takes with them", W[ROOT + " / Musical Styles / Pop"] == ["t-pop-1", "t-pop-2"] and W[ROOT + " / Keys Probe"] == ["t-kp-1"])
    check("  the locks, the pins, the note and the playlist's whole-workspace entry follow the names",
          d["locks"].get(ROOT + " / Musical Styles") == {"workspace": True} and d["locks"].get(ROOT + " / Keys Probe") == {"workspace": True} and MS not in d["locks"] and
          d["pins"].get(ROOT + " / Musical Styles / Pop") == ["t-pop-1"] and d["ws_notes"].get(ROOT + " / Musical Styles") == "the styles, heard" and
          d["playlist"] == ["t-mine", "@ws:" + ROOT + " / Keys Probe"], json.dumps({k: d[k] for k in ("locks", "pins", "ws_notes", "playlist")}, ensure_ascii=False))
    check("  ws_moved keeps the old names, so a script that writes «💎 Musical Styles / Pop» lands under the root",
          d["ws_moved"].get(MS + " / Pop") == ROOT + " / Musical Styles / Pop" and C.ws_emoji.moved(d, MS + " / Pop") == ROOT + " / Musical Styles / Pop", d.get("ws_moved"))
    check("  a user's own workspace and the 4.6B's root left as they were", W["Mine"] == ["t-mine"] and W[G + " FTW-4.6B / Keys Probe"] == ["t-f-1"])
    snaps = list(cfg.glob("collection.before-diamonds-*.json"))
    check("  a copy of collection.json as it was, beside it; the flag with what moved", len(snaps) == 1 and json.loads(snaps[0].read_text(encoding="utf-8"))["workspaces"].get(MS) == ["t-ms-1"] and
          d[C.NEST_FLAG]["moved"] == 3 and d[C.NEST_FLAG]["snapshot"] == snaps[0].name and did["moved"] == 3, (snaps, d.get(C.NEST_FLAG)))
    check("  said in the lab's journal once", len(said) == 1 and "3 workspaces moved" in said[0], said)
    C._NESTED.clear()
    check("  never twice (the flag)", C.nest_diamonds_once(cfg) is None and len(list(cfg.glob("collection.before-diamonds-*.json"))) == 1)
with tempfile.TemporaryDirectory() as tmp:
    cfg = Path(tmp)
    taken = {"workspaces": {MS: ["a"], ROOT: [], ROOT + " / Musical Styles": ["b"], KP + " / A / B": ["c"], KP + " / A": [], KP: []}, "fresh_since": 1}
    (cfg / "collection.json").write_text(json.dumps(taken, ensure_ascii=False), encoding="utf-8")
    did = C.nest_diamonds_once(cfg)
    W = C.load(cfg)["workspaces"]
    check("a set whose new name is taken, and one that would go three levels deep, are kept as they were, said why",
          W.get(MS) == ["a"] and W.get(ROOT + " / Musical Styles") == ["b"] and W.get(KP + " / A / B") == ["c"] and did["moved"] == 0 and
          sorted(k[0] for k in did["kept"]) == sorted([MS, KP]), did)
with tempfile.TemporaryDirectory() as tmp:
    cfg = Path(tmp)
    C._NESTED.clear()
    did = C.nest_diamonds_once(cfg)
    check("a new install: nothing to move, the flag set, no copy", did["moved"] == 0 and not list(cfg.glob("collection.before-diamonds-*.json")), did)

# diamond.py: the sets' names and the manifests of before
names = [s["name"] for s in D.SOURCES]
check("the sets: the 4.6B's under «💎 FTW-4.6B», the 3B's under «💎 YuE2-3B», each 3B one naming its old top",
      all(n.startswith(D.ROOT_FTW + " / ") or n.startswith(D.ROOT_3B + " / ") for n in names) and all(s.get("was") for s in D.SOURCES if s["name"].startswith(D.ROOT_3B)) and
      sum(1 for n in names if n.startswith(D.ROOT_FTW)) == 4, names)
real_get = D._get
try:
    D._get = lambda path, dest=None: json.dumps({"format": D.FORMAT, "workspace": MS, "takes": []}).encode("utf-8")
    D.CACHE.clear()
    src = next(s for s in D.SOURCES if s.get("was") == MS)
    m, err = D._manifest(None, src)
    check("a workspace.json published under the old top name is the nested set's", m is not None and err == "", err)

    def nope(path, dest=None):
        raise urllib.error.HTTPError("u", 404, "Not Found", {}, None)
    D._get = nope
    D.CACHE.clear()
    with tempfile.TemporaryDirectory() as tmp:
        out = D.listing(None, Path(tmp), Path(tmp))
    shown = [s["name"] for s in out["sets"]]
    check("a 4.6B set not in the bucket yet is left out of the listing; a 3B one not there says so", not any(n.startswith(D.ROOT_FTW) for n in shown) and
          all(not s["published"] and s["error"].startswith("not in the bucket yet") for s in out["sets"]) and len(shown) == 7, shown)
finally:
    D._get = real_get
    D.CACHE.clear()

print("\n" + ("FAILED: " + str(len(bad)) if bad else "all passed"))
sys.exit(1 if bad else 0)
