"""HERESY 3140 (Viktor 01.12.2026: «С самой моделью нужно срезать 2.1.0 релиз, включать нашу 4.6B модель + x3 v1 декодер основными по дефолту,
а также и для тех, кто обновляется на этот релиз, попапя им инфо, что по умолчанию выбрана наша флагманская 4.6B модель»): the Studio's default
backbone, one decision for start.sh, launcher/start.py, the downloaders and the lab.

DEFAULTS is the order in which a Studio that names no model starts one: YuE2-RS-FTW-4.6B (Q8_0, then Q6_K for a smaller card, then BF16), then the
defaults before 2.1.0, as they were: RS-TW 2.0x0.75, then RS-FW 2.4x0.75, each at the fullest quant here. start.sh keeps the same list in bash (its
STUDIO_DEFAULTS; lab/test_default_model_3140.py holds the two equal).

The update's switch, once per Studio, before the engine starts (start.sh and launcher/start.py call migrate()); user/defaults.json records it:
  a Studio that never ran (neither settings.json nor user/settings.json yet)   recorded «fresh»: it starts on the 4.6B by DEFAULTS, nothing to say
  settings.json names a 4.6B already                                          recorded «had»: nothing to say
  settings.json names the old default (RS-TW-2.0x0.75-*, RS-FW-2.4x0.75-*),    its «model» becomes the 4.6B here (Q8_0 first), recorded «switched»;
    a model whose file is gone, or no model at all                             the notice «switched:<the old name, or none>»
  settings.json names another model                                            kept as it is, recorded «kept»; the notice «offer:<that name>»
Where no file of the 4.6B is here yet (an update whose download was declined, a Q5_K_M machine), nothing is recorded and a later start decides.

The notice reaches the page through its own settings: the lab, when it next serves them (GET /settings, the Studio's own file, never a test page's
scope), puts the key yue2.defaultModelNotice with that value into user/settings.json through its own writer and lock (deliver()), once; the page shows
its words and then sets the key to «seen» (or removes it): the lab never puts it back.

    python3 lab/default_model.py --root ROOT              migrate(): one line when it switched or kept, else nothing
    python3 lab/default_model.py --root ROOT --default    the name the Studio starts by DEFAULTS here ("" when none is)
(Claude, 02.12.2026)"""
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths  # noqa: E402

FTW = "RS-FTW-4.6B"
FTW_REPO = "goldhub/YuE2-RS-FTW-4.6B_v2"   # HERESY 3436: v2                  # its own repo (Viktor: «модель 4.6B тянем из её собственного репо»), the GGUFs at its root
FTW_QUANTS = ("Q8_0", "Q6_K", "BF16")
OLD = ("RS-TW-2.0x0.75", "RS-FW-2.4x0.75")             # the defaults before 2.1.0 (HERESY 2065, 1794)
DEFAULTS = tuple(f"{FTW}-{q}" for q in FTW_QUANTS) + tuple(f"{m}-{q}" for m in OLD for q in ("BF16", "Q8_0", "Q6_K"))
NOTICE_KEY = "yue2.defaultModelNotice"   # HERESY 3151: the names before matched a line of heresy/MISC/private-terms.txt; no Studio had the key yet
RECORD = "defaultModel"                 # user/defaults.json; a record under the old name is decided once more, to the same answer


def gguf_of(name):
    """a backbone's file name by the engine's name for it (Q8_0, RS-TW-2.0x0.75-Q8_0, RS-FTW-4.6B-Q8_0), as start.sh's bb() says it"""
    return f"YuE2-{name}.gguf" if name.startswith("RS-FTW-") or (name[:1].isdigit() and name.split("-", 1)[0].endswith("B")) else f"YuE2-3B-{name}.gguf"


def here(root, name):
    f = paths.engine_gguf(gguf_of(name), root)
    try:
        return f.is_file() and f.stat().st_size > 0
    except OSError:
        return False


def studio_default(root):
    """the first of DEFAULTS whose file is here, "" when none is"""
    return next((n for n in DEFAULTS if here(root, n)), "")


def ftw_quant(card_quant):
    """the quant of the 4.6B an install takes for the quant the card takes (launcher/env.sh's ruach_quant): Q8_0 from a card that takes Q8_0
    or BF16 (BF16 and Q6_K are offered beside it in Engine → Models and LoRAs), Q6_K where the card takes Q6_K, none below (there is no 4.6B
    under Q6_K: m-a-p's YuE2-3B at Q5_K_M stays that machine's backbone)"""
    return {"BF16": "Q8_0", "Q8_0": "Q8_0", "Q6_K": "Q6_K"}.get(card_quant, "")


def _read(p, default):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def _write(p, data):
    """written whole and on the disk before it takes the file's place, as the lab writes its own"""
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".part")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, p)


def record_file(root):
    return Path(root) / "user" / "defaults.json"


def migrate(root):
    """the update's switch, once (the module's words); returns what it did: fresh, had, switched, kept, or "" (nothing yet)"""
    root = Path(root)
    rec_p = record_file(root)
    rec = _read(rec_p, {})
    if not isinstance(rec, dict):
        rec = {}
    if isinstance(rec.get(RECORD), dict):
        return ""                                      # decided already
    settings_p, page_p = root / "settings.json", root / "user" / "settings.json"
    now = int(time.time())
    if not settings_p.is_file() and not page_p.is_file():
        rec[RECORD] = {"did": "fresh", "at": now}
        _write(rec_p, rec)
        return "fresh"
    ftw = next((f"{FTW}-{q}" for q in FTW_QUANTS if here(root, f"{FTW}-{q}")), "")
    if not ftw:
        return ""                                      # no 4.6B here yet: a later start decides
    st = _read(settings_p, None) if settings_p.is_file() else {}
    if not isinstance(st, dict):
        return ""                                      # a settings.json that does not read: the engine says so; nothing is changed here
    model = str(st.get("model") or "")
    if model.startswith("RS-FTW-") and here(root, model):
        rec[RECORD] = {"did": "had", "model": model, "at": now}
    elif not model or any(model.startswith(m + "-") for m in OLD) or not here(root, model):   # a model named but gone starts the default anyway
        if model:
            st["model"] = ftw
            _write(settings_p, st)
        rec[RECORD] = {"did": "switched", "from": model or "none", "to": ftw, "at": now, "notice": f"switched:{model or 'none'}"}
    else:
        rec[RECORD] = {"did": "kept", "model": model, "at": now, "notice": f"offer:{model}"}
    _write(rec_p, rec)
    return rec[RECORD]["did"]


def pending(config_dir):
    """the notice the start left for the page and the lab has not delivered yet: (key, value), or None"""
    rec = _read(Path(config_dir) / "defaults.json", {})
    r = rec.get(RECORD) if isinstance(rec, dict) else None
    if isinstance(r, dict) and r.get("notice") and not r.get("delivered"):
        return NOTICE_KEY, str(r["notice"])
    return None


def deliver(config_dir, put):
    """put(key, value) writes one key into the page's settings (the lab's own writer, under its lock); then the record says it was delivered,
    so a key the page sets to «seen» or removes never comes back. Returns the value delivered, or "" """
    p = pending(config_dir)
    if not p:
        return ""
    put(*p)
    rec_p = Path(config_dir) / "defaults.json"
    rec = _read(rec_p, {})
    if isinstance(rec, dict) and isinstance(rec.get(RECORD), dict):
        rec[RECORD]["delivered"] = int(time.time())
        _write(rec_p, rec)
    return p[1]


def words(root, did):
    """the start's line for what migrate() did: "" when there is nothing to say"""
    r = (_read(record_file(root), {}) or {}).get(RECORD) or {}
    if did == "switched":
        was = r.get("from")
        return (f"the Studio's default is now YuE2-RS-FTW-4.6B: {r.get('to')} starts"
                + (f" where {was} did" if was and was != "none" else "") + " (HERESY 3140; the page says so once)")
    if did == "kept":
        return f"the Studio's default is now YuE2-RS-FTW-4.6B; your choice, {r.get('model')}, is kept (HERESY 3140; the page offers the 4.6B once)"
    return ""


def main(argv):
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=str(Path(__file__).resolve().parent.parent))
    ap.add_argument("--default", action="store_true")
    a = ap.parse_args(argv)
    if a.default:
        print(studio_default(a.root))
        return 0
    line = words(a.root, migrate(a.root))
    if line:
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
