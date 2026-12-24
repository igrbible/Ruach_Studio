"""HERESY 1960 · what each adapter was trained on, against the model the engine runs (Viktor 30.10.2026: «нужно продумать в Творце
флагирование и отключение адаптеров, которые не на своих моделях/файнтюнах тренились как несовместимые. Отключать как в списке LoRA
адаптеров, так и в подгруженных, если вдруг переключил модели»; his voice adapter, learnt on YuE2, tears on the fine-tune: 27.10).

An adapter's base, the first that says it:
  1. its file's metadata: base_model (the Studio's trainer writes it since 1960; others write a file name or a repo), or
     ss_base_model_version;
  2. the run of this Studio that made it (training/<its folder>/run.json, options.base: empty is YuE2 itself, else the
     checkpoint it trained on, named by its file);
  3. nothing said: YuE2 itself, as every YuE2 adapter outside this Studio was trained (said so: «assumed»).
The model's line, from its GGUF: the adapters merge-loras folded into it (heresy.merged_loras, lab/merges.py), an RS-FW epoch
among them making it RS-FW of that epoch, an RS-TW epoch folded over it making it RS-TW of that one (HERESY 2111: the Tsunami
Wave's merges list RS-FW 2.4 and then RS-TW 2.0, and read as RS-TW 2.0); else its file name (RS-TW-2.0…, RS-FW-2.4…); else, a
YuE2 file or a merge of YuE2 with adapters (IRA, IRAE), YuE2. A model told by none of these is unknown, and then nothing is flagged.
HERESY 2216: a folded adapter is known by its path under loras/ as the header names it; an RS-TW entry with no file at that path (the
Tsunami Wave's adapter lives under its run's own folder) is known by its training step instead: the merge's record (models/<merge>/*.json
lists the model's file, comfy-made.json beside it says tw_step) against the adapter's own metadata (step), its base the RS-FW epoch the
header folded under it.

The fit: «same» (the same line: YuE2 and its merges, RS-FW of the same epoch at any strength, RS-TW of the same epoch at any
strength), «near» (RS-FW of another epoch: the same run, a little further on or back; HERESY 2111: RS-TW against RS-FW, either
way: the Tsunami Wave grew over RS-FW 2.4, the other wave of the same fine-tune), «other» (YuE2 against RS-FW or RS-TW, either
way: muted by the page when the model changes, taken back in only when asked), «unknown». An adapter folded into the model
already says so too (inside).

G9-1 (03.12.2026; Viktor 27.10.2026: «адаптеры голосовые нужно тюнить/тренировать на тех весах, на которых собираешься их использовать»):
the Studio's default since 3140, YuE2-RS-FTW-4.6B, is a line of its own («ftw»): YuE2 grown from 28 to 38 layers, one new layer after
old layers 2, 5, 7, 10, 13, 16, 19, 21, 24 and 27 (x46_map.json beside the 4.6B's HF-format weights). Its file name read as YuE2 before (YUE2_RE
matched «YuE2-RS-FTW-…»), so YuE2's adapters said «same» on it. The engine puts an adapter's layer N on the model's layer N, by name, and
does not remap (build/src/lora.h lora_resolve; measured with build/build/test-lora merge, heresy/MISC/claude-arc/day-2026-12-03/g9/
fit46.py): of a 28-layer adapter's layers only 0-2 land on their own layer, 7 land on inserted layers, 18 on another old layer (old 4's
delta on old 3, ..., old 27's on old 20), and old 21-27's places get nothing; it loads without a word. So a 28-layer adapter (YuE2, RS-FW,
RS-TW) on the 4.6B is «other», and a 4.6B adapter on a 28-layer model «other» too. A model's and an adapter's layer counts are read
from their files (the GGUF's yue2.config_json, the adapter's highest model.layers.N) and reported, so the page can say it in words; a
38-layer YuE2 GGUF named by none of the lines is the 4.6B's line, and an adapter whose layers reach past 27 with no base said is the
4.6B's.
"""
import json
import re
import struct
from pathlib import Path

import merges
import paths                       # HERESY 2330: where the weights live
import trainer_bases               # HERESY 3491: the grown models and their depths

FTW_RE = re.compile(r"RS[-_]FTW[-_](\d+(?:\.\d+)?)B", re.I)         # G9-1: YuE2-RS-FTW-4.6B-Q8_0.gguf, goldhub/YuE2-RS-FTW-4.6B; G9-5: yue2_rs_ftw_4.6b_bf16.safetensors
GROWN_RE = re.compile(r"(?:^|[/_\-])yue2[-_](\d+\.\d+)B(?:[_\-.]|$)", re.I)   # HERESY 3491: a grown model by its size alone, YuE2-4.6B-…, yue2-4.6b-…
LAYER_RE = re.compile(r"(?:^|\.)layers\.(\d+)\.")                 # model.layers.N. in an adapter's tensor names (peft's, kohya's, ours)
TW_RE = re.compile(r"RS-TW-e?0*(\d+(?:\.\d+)?)", re.I)          # HERESY 2111: YuE2-RS-TW-e002.0.safetensors, RS-TW-2.0x0.75, yue2_3b_RS-TW-2.0x0.75_bf16
FW_RE = re.compile(r"RS-FW-e?0*(\d+(?:\.\d+)?)", re.I)          # YuE2-RS-FW-e002.4.safetensors, RS-FW-2.4x0.75, RS-FW-e003.4-m0.75
YUE2_RE = re.compile(r"(^|[/_\-])yue2([_\-]3b)?([_\-.]|$)", re.I)   # yue2_3b_bf16.safetensors, m-a-p/YuE2-3B, YuE2-3B-Q8_0.gguf, «yue2»
ROOT_RE = re.compile(r"^[A-Za-z0-9_.+\-]{1,200}\.gguf$")
_HEAD = {}                                            # path -> ((size, mtime_ns), metadata)
_LAYERS = {}                                          # G9-1: path -> ((size, mtime_ns), layer count) of adapters and models


def _version(v):
    """«002.4» → «2.4», «4» → «4.0»: the epoch as the models' names write it."""
    f = float(v)
    return f"{f:.1f}" if abs(f * 10 - round(f * 10)) < 1e-9 else f"{f:g}"


def line_of(text):
    """(family, version) of a checkpoint's, a repo's or a model's name: ("tw", "2.0"), ("fw", "2.4"), ("yue2", ""), or None.
    HERESY 2111: the Tsunami Wave first, before RS-FW and YuE2 (a TW base file, yue2_3b_RS-TW-2.0x0.75_bf16, read YuE2's before)."""
    s = str(text or "").strip()
    m = FTW_RE.search(s)                              # G9-1: the 4.6B first: «YuE2-RS-FTW-4.6B» read as YuE2 before
    if m:
        return "ftw", _version(m.group(1))
    m = GROWN_RE.search(s)                            # HERESY 3491: read as YuE2 before
    if m and trainer_bases.name_of(_version(m.group(1)) + "B"):
        return "ftw", _version(m.group(1))
    m = TW_RE.search(s)
    if m:
        return "tw", _version(m.group(1))
    m = FW_RE.search(s)
    if m:
        return "fw", _version(m.group(1))
    if YUE2_RE.search(s):
        return "yue2", ""
    return None


def label(line):
    if not line:
        return "unknown"
    if line[0] == "ftw":
        return f"YuE2-RS-FTW-{line[1]}B"
    return "YuE2" if line[0] == "yue2" else f"RS-TW {line[1]}" if line[0] == "tw" else f"RS-FW {line[1]}"


def _meta(path):
    """A .safetensors file's own metadata (its header alone), kept while its size and time stay."""
    st = path.stat()
    key = (st.st_size, st.st_mtime_ns)
    had = _HEAD.get(str(path))
    if had and had[0] == key:
        return had[1]
    meta = {}
    try:
        with open(path, "rb") as f:
            n, = struct.unpack("<Q", f.read(8))
            if 0 < n < 100_000_000:
                meta = json.loads(f.read(n)).get("__metadata__") or {}
    except (OSError, ValueError, struct.error):
        meta = {}
    _HEAD[str(path)] = (key, meta)
    return meta


def adapter_layers(path):
    """G9-1: how many layers an adapter's file reaches (its highest model.layers.N + 1, its header alone), 0 when it names none."""
    st = path.stat()
    key = (st.st_size, st.st_mtime_ns)
    had = _LAYERS.get(str(path))
    if had and had[0] == key:
        return had[1]
    top = -1
    try:
        with open(path, "rb") as f:
            n, = struct.unpack("<Q", f.read(8))
            if 0 < n < 100_000_000:
                for k in json.loads(f.read(n)):
                    m = LAYER_RE.search(k)
                    if m:
                        top = max(top, int(m.group(1)))
    except (OSError, ValueError, struct.error):
        top = -1
    _LAYERS[str(path)] = (key, top + 1)
    return top + 1


def model_layers(path):
    """G9-1: the GGUF's layer count, as the engine reads it (yue2.config_json num_hidden_layers), 0 when it does not say."""
    st = path.stat()
    key = (st.st_size, st.st_mtime_ns)
    had = _LAYERS.get(str(path))
    if had and had[0] == key:
        return had[1]
    try:
        n = int(json.loads(merges.header_value(path, "yue2.config_json") or "{}").get("num_hidden_layers") or 0)
    except (OSError, ValueError, TypeError, AttributeError):
        n = 0
    _LAYERS[str(path)] = (key, n)
    return n


def _run_base(kit, run):
    f = Path(kit) / "training" / run / "run.json"
    if not f.is_file():
        return None
    try:
        m = json.loads(Path(f).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    o = m.get("options") if isinstance(m.get("options"), dict) else {}
    return str(o.get("base") or "").strip()


def adapter_line(kit, rel):
    """(line, how) of loras/<rel>: how is "file" (its metadata), "run" (this Studio's run) or "assumed"."""
    return file_line(kit, Path(kit) / "loras" / rel, rel.split("/", 1)[0] if "/" in rel else "")


def file_line(kit, p, run=""):
    """(line, how) of an adapter's file wherever it lies (G9-4: a run's save before it goes into loras/), its run named for the run's base."""
    meta = _meta(p) if p.is_file() else {}
    for k in ("base_model", "ss_base_model_version", "base_checkpoint"):
        got = line_of(meta.get(k))
        if got:
            return got, "file"
    deep = trainer_bases.by_layers(adapter_layers(p)) if p.is_file() else ""   # G9-1: layers past 27 and no base said: the 4.6B's, by its layers
    if deep:
        return ("ftw", deep), "layers"
    base = _run_base(kit, run) if run else None
    if base is not None:
        return (line_of(base) if base else ("yue2", "")) or ("yue2", ""), "run"
    return ("yue2", ""), "assumed"


def model_line(kit, name):
    """{line, label, inside}: the model in use, and the adapters folded into it (their ids under loras/)."""
    p = paths.engine_gguf(name, kit)
    if not ROOT_RE.match(name) or ".." in name or not p.is_file():
        return {"line": None, "label": "unknown", "inside": [], "under": None, "gone": [], "layers": 0}
    try:
        said = merges.header_value(p, merges.KEY) or ""
    except (OSError, ValueError):
        said = ""
    inside, fw, tw, gone = [], None, None, []
    for part in [x.strip() for x in said.split(";") if x.strip()]:
        file = part.split("@", 1)[0].strip()
        got = line_of(Path(file).name)
        if file.startswith("loras/"):
            inside.append(file[len("loras/"):])
            if not (Path(kit) / file).is_file():         # HERESY 2216: named, but not there: known by its step (report)
                gone.append(got)
        if got and got[0] == "fw":                    # an RS-FW epoch folded in makes the model RS-FW of that epoch
            fw = got
        elif got and got[0] == "tw":                  # HERESY 2111: and an RS-TW epoch folded over it, RS-TW of that one
            tw = got
    line = tw or fw
    if not line:
        got = line_of(name)
        line = got if got and got[0] in ("fw", "tw") else ("yue2", "") if (said or (got and got[0] == "yue2")) else None
    layers = model_layers(p)
    named = line_of(name)
    if named and named[0] == "ftw":                   # G9-1: the 4.6B by its name, whatever is folded into it
        line = named
    elif trainer_bases.by_layers(layers) and (not line or line[0] == "yue2"):   # a 38-layer YuE2 its name does not tell
        line = ("ftw", trainer_bases.by_layers(layers))
    return {"line": line, "label": label(line), "inside": inside, "under": fw, "gone": gone, "layers": layers}


def merge_step(kit, name):
    """HERESY 2216: the training step of the Tsunami Wave adapter the model <name> was folded from, as its merge's own record says it: a
    models/<merge>/*.json whose files list the model, comfy-made.json beside it, tw_step. "" when no record names the model or says it."""
    root = paths.at(paths.ENGINE_FINETUNES, kit)
    for rec in sorted(root.glob("*/*.json")) if root.is_dir() else []:
        if rec.name == "comfy-made.json":
            continue
        try:
            files = json.loads(rec.read_text(encoding="utf-8")).get("files")
        except (OSError, ValueError, AttributeError):
            continue
        if isinstance(files, dict) and name in files:
            try:
                return str(json.loads((rec.parent / "comfy-made.json").read_text(encoding="utf-8")).get("tw_step") or "")
            except (OSError, ValueError, AttributeError):
                return ""
    return ""


def fit(model, adapter):
    if not model or not adapter:
        return "unknown"
    if (model[0] == "ftw") != (adapter[0] == "ftw"):  # G9-1: 28 layers against 38: the engine lands most of them on other layers (measured)
        return "other"
    if {model[0], adapter[0]} == {"fw", "tw"}:       # HERESY 2111: the Tsunami Wave grew over RS-FW 2.4: either wave's adapter on the other
        return "near"
    if model[0] != adapter[0]:
        return "other"
    return "same" if model[0] == "yue2" or model[1] == adapter[1] else "near"


def report(kit, model, ids):
    """GET /lab/lora/bases?model=<the engine's GGUF, its name>&ids=<the catalog's ids, comma-separated, or none for all of loras/>."""
    kit = Path(kit)
    m = model_line(kit, str(model or ""))
    root = kit / "loras"
    if not ids:
        ids = sorted(f.relative_to(root).as_posix() for f in root.rglob("*.safetensors")) if root.is_dir() else []
    step = merge_step(kit, str(model)) if any(g and g[0] == "tw" for g in m["gone"]) else ""   # HERESY 2216
    out = {}
    for rel in ids:
        rel = str(rel).strip()
        if not rel or rel.startswith("/") or ".." in rel.split("/"):
            continue
        line, how = adapter_line(kit, rel)
        inside = rel in m["inside"]
        if not inside and step and (root / rel).is_file():   # the Tsunami Wave's adapter under its run's folder: its step, over the epoch folded under it
            inside = str(_meta(root / rel).get("step") or "") == step and (not m["under"] or line == m["under"])
        n = adapter_layers(root / rel) if (root / rel).is_file() else 0
        out[rel] = {"base": label(line), "how": how, "fit": fit(m["line"], line), "inside": inside, "layers": n}
    return {"model": {"name": model, "label": m["label"], "known": m["line"] is not None, "layers": m["layers"]}, "loras": out}
