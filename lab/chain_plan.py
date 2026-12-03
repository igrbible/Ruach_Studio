"""HERESY 1508: the chain's steps from what the page asks, in the chain's order (Debuzz › Upscale › Stems › Remaster › Upscale, then
the checks), and «up to this node» (Viktor 16.10.2026: «прогнать до этой ноды включительно… как в Комфи»): until names the step the run
ends with, the ones after it and the checks left out. A step bypassed in the chain cannot be run up to: the page turns it on first."""
import re

import stem_engines   # HERESY 3085: the stemmer node's engines

UNTIL = {"debuzz": ("debuzz", False), "upscale": ("upscale", False), "stems": ("stems", False), "remaster": ("remaster", False),
         "upscale_end": ("upscale", True)}


def steps(spec):
    out = []
    if spec.get("debuzz", True):
        out.append({"step": "debuzz", "strength": min(1.0, max(0.1, float(spec.get("strength", 0.8))))})
    if spec.get("upscale"):
        out.append({"step": "upscale", "mode": spec.get("upscale_mode") or "subtle"})
    if spec.get("stems"):
        mode = spec.get("stems_mode") or "four"         # HERESY 3085: the stemmer node's engines, said only when away from the first of each
        eng = stem_engines.word(stem_engines.parse(spec.get("stems_engines") or "", mode))
        out.append(dict({"step": "stems", "mode": mode}, **({"engines": eng} if eng else {})))
    out.append({"step": "remaster", "settings": dict(spec.get("remaster") or {})})
    if spec.get("upscale_end"):
        out.append({"step": "upscale", "mode": spec.get("upscale_end_mode") or "subtle", "end": True})
    for k in ("inspect", "spectrum", "gloss"):
        if spec.get(k):
            out.append({"step": k})
    until = spec.get("until") or ""
    if until:
        if until not in UNTIL:
            raise ValueError(f"the chain has no step {until}")
        name, end = UNTIL[until]
        at = next((i for i, st in enumerate(out) if st["step"] == name and bool(st.get("end")) == end), None)
        if at is None:
            raise ValueError(f"{until} is bypassed in this chain: nothing to run up to")
        out = out[:at + 1]
    return out


# HERESY 1553: the chain as a list the page makes (a pipeline profile): each step checked, in its order; «until» an index
MODES_UP = ("subtle", "normal", "high", "extreme")
LANE_RE = re.compile(r"^[a-z][a-z0-9_]{0,39}$")   # HERESY 3122: a lane's name as the DAW has it (a stem, a step's lane, a bounce)
MAX_LINKS = 12


def _take_file(p):
    return isinstance(p, str) and p.startswith("derived/") and ".." not in p.split("/") and "\\" not in p and len(p) <= 400
MODES_STEMS = ("four", "six", "eight", "vocals")


def pipeline(spec, plugins=()):
    raw = spec.get("pipeline")
    if not isinstance(raw, list) or not raw or len(raw) > 24:
        raise ValueError("a pipeline is a list of 1 to 24 steps")
    have = {(p["id"], s["id"]): s for p in plugins for s in p["steps"]}
    out, seen_stems, lane = [], False, None
    for i, r in enumerate(raw):
        if not isinstance(r, dict):
            raise ValueError(f"step {i + 1} is not a step")
        k = r.get("step")
        if k == "lane":                                 # HERESY 3122 (DAW Ф1 · 05): the DAW's insert: one lane, its version in hand, then its links
            if i != 0:
                raise ValueError(f"step {i + 1}: a lane starts the chain")
            name, given, f, origin = str(r.get("lane") or ""), str(r.get("set") or ""), r.get("file"), r.get("origin")
            if not LANE_RE.match(name) or name == "rest":
                raise ValueError(f"step {i + 1}: a lane is one of the set's strips by its name")
            if not given.startswith("derived/") or ".." in given.split("/") or given.count("/") != 1:
                raise ValueError(f"step {i + 1}: a set is one of the take's derived/stems-…")
            if not _take_file(f) or not _take_file(origin):
                raise ValueError(f"step {i + 1}: the lane's file and its own are files of the take, derived/…")
            vers = r.get("versions") or {}             # the DAW's versions of the other lanes, for a link that listens to them (the kick under the bass)
            if not isinstance(vers, dict) or any(not isinstance(a, str) or not _take_file(b) for a, b in vers.items()):
                raise ValueError(f"step {i + 1}: the DAW's versions are stem → derived/… files")
            links = len(raw) - 1
            if not 1 <= links <= MAX_LINKS:
                raise ValueError(f"a lane's chain has 1 to {MAX_LINKS} links")
            lane = {"step": k, "set": given, "lane": name, "file": f, "origin": origin, "title": str(r.get("title") or name)[:60],
                    "label": re.sub(r"[\x00-\x1f]", "", str(r.get("label") or ""))[:60], "versions": dict(vers),
                    "seconds": float(r.get("seconds") or 0), "rate": int(r.get("rate") or 0)}
            out.append(lane)
            continue
        if lane is not None and k not in ("plugin", "gate"):
            raise ValueError(f"step {i + 1}: a lane's chain takes the steps on a file, the steps that work on one lane and the Digital Gateway; {k} works on the whole take")
        if lane is not None and k == "plugin":
            key = (str(r.get("plugin", "")), str(r.get("sid", "")))
            if key not in have:
                raise ValueError(f"step {i + 1}: no step {key[1]} of {key[0]} here")
            s = have[key]
            ok = s["input"] == "file" or s.get("lane") is True or (isinstance(s.get("lane"), list) and lane["lane"] in s["lane"])
            if not ok and isinstance(s.get("lane"), list):
                raise ValueError(f"step {i + 1}: {s['label']} works on the lane {', '.join(s['lane'])} alone, not on {lane['lane']}")
            if not ok:
                raise ValueError(f"step {i + 1}: {s['label']} works on the whole set of stems, not on the lane {lane['lane']} alone")
            out.append({"step": k, "plugin": key[0], "sid": key[1], "label": s["label"], "params": dict(r.get("params") or {}), "stem": ""})
            continue
        if k == "debuzz":
            out.append({"step": k, "strength": min(1.0, max(0.1, float(r.get("strength", 0.8))))})
        elif k == "upscale":
            mode = r.get("mode") or "subtle"
            if mode not in MODES_UP:
                raise ValueError(f"step {i + 1}: upscale is one of {list(MODES_UP)}")
            out.append({"step": k, "mode": mode, "end": bool(r.get("end"))})
        elif k == "stems":
            mode = r.get("mode") or "eight"
            if mode not in MODES_STEMS:
                raise ValueError(f"step {i + 1}: stems are one of {list(MODES_STEMS)}")
            given = str(r.get("set") or "")
            if given and (not given.startswith("derived/") or ".." in given.split("/") or given.count("/") != 1):
                raise ValueError(f"step {i + 1}: a set is one of the take's derived/stems-…")
            try:                                        # HERESY 3085: the node's engines; a set given is split already, its own
                eng = "" if given else stem_engines.word(stem_engines.parse(r.get("engines") or "", mode))
            except ValueError as e:
                raise ValueError(f"step {i + 1}: {e}") from None
            out.append(dict({"step": k, "mode": mode}, **({"set": given} if given else {}), **({"engines": eng} if eng else {})))
            seen_stems = True
        elif k == "daw":
            if not seen_stems:
                raise ValueError(f"step {i + 1}: the DAW mixes stems: put Stems before it")
            mix = None if r.get("mix") == "current" else r.get("mix")
            if mix is not None and not isinstance(mix, dict):
                raise ValueError(f"step {i + 1}: the DAW's mix is its value or nothing")
            vers = r.get("versions") or {}             # HERESY 1561: the versions the DAW holds, stem → file of the take
            if not isinstance(vers, dict) or any(not isinstance(a, str) or not isinstance(b, str) or not b.startswith("derived/") or ".." in b.split("/")
                                                 for a, b in vers.items()):
                raise ValueError(f"step {i + 1}: the DAW's versions are stem → derived/… files")
            out.append(dict({"step": k, "mix": mix}, **({"versions": dict(vers)} if vers else {})))
        elif k == "gate":
            out.append({"step": k, "params": dict(r.get("params") or {})})
        elif k == "remaster":
            out.append({"step": k, "settings": dict(r.get("settings") or {})})
        elif k == "plugin":
            key = (str(r.get("plugin", "")), str(r.get("sid", "")))
            if key not in have:
                raise ValueError(f"step {i + 1}: no step {key[1]} of {key[0]} here")
            if have[key]["input"] == "stems" and not seen_stems:
                raise ValueError(f"step {i + 1}: {have[key]['label']} works on stems: put Stems before it")
            stem = str(r.get("stem") or "")
            if stem and (have[key]["input"] == "stems" or not seen_stems):
                raise ValueError(f"step {i + 1}: {have[key]['label']} on one stem needs a set before it and works on a file")
            out.append({"step": k, "plugin": key[0], "sid": key[1], "label": have[key]["label"], "params": dict(r.get("params") or {}), "stem": stem})
        elif k in ("inspect", "spectrum", "gloss"):
            out.append({"step": k})
        else:
            raise ValueError(f"step {i + 1}: no step {k!r}")
    if any(st["step"] == "upscale" and st["end"] for st in out) and not any(st["step"] == "remaster" for st in out):
        for st in out:
            st.pop("end", None) if st["step"] == "upscale" else None
    until = spec.get("until")
    if until is not None and until != "":
        try:
            u = int(until)
        except (TypeError, ValueError):
            raise ValueError("until is a step's index in the pipeline") from None
        if not 0 <= u < len(out):
            raise ValueError("until is past the pipeline's end")
        out = out[:u + 1]
    return out
