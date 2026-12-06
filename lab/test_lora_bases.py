"""HERESY 1960 (2111: the Tsunami Wave): lora_bases — each adapter's base (the file, the run, assumed), the model's line from its GGUF, and the fit between them.
Run: .venv/bin/python lab/test_lora_bases.py"""
import json
import struct
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lora_bases as B  # noqa: E402

FAILS = []


def check(name, ok, got=""):
    print(("ok   " if ok else "FAIL ") + name + ("" if ok else f"  · {got}"))
    if not ok:
        FAILS.append(name)


def safetensors(p, meta):
    p.parent.mkdir(parents=True, exist_ok=True)
    head = json.dumps({"__metadata__": meta, "x": {"dtype": "F32", "shape": [1], "data_offsets": [0, 4]}}).encode()
    p.write_bytes(struct.pack("<Q", len(head)) + head + b"\0\0\0\0")


def gguf(p, recipe):
    """A GGUF with one string key (heresy.merged_loras) or none."""
    p.parent.mkdir(parents=True, exist_ok=True)
    kv = b""
    if recipe is not None:
        k, v = b"heresy.merged_loras", recipe.encode()
        kv = struct.pack("<Q", len(k)) + k + struct.pack("<I", 8) + struct.pack("<Q", len(v)) + v
    p.write_bytes(b"GGUF" + struct.pack("<I", 3) + struct.pack("<QQ", 0, 1 if recipe is not None else 0) + kv)


def run(kit, name, base):
    d = kit / "training" / name
    d.mkdir(parents=True, exist_ok=True)
    (d / "run.json").write_text(json.dumps({"name": name, "options": {"base": base} if base is not None else {}}))


with tempfile.TemporaryDirectory() as t:
    kit = Path(t)
    L = kit / "loras"
    safetensors(L / "voice-a/voice-a-e010.safetensors", {"studio": "ruach"}); run(kit, "voice-a", None)
    safetensors(L / "fw34-style/fw34-style-e000.5.safetensors", {"studio": "ruach"}); run(kit, "fw34-style", "yue2_3b_RS-FW-e003.4-m0.75-s0.75_bf16.safetensors")
    safetensors(L / "new/new-e001.safetensors", {"base_model": "yue2_3b_RS-FW-e002.4-m0.75_bf16.safetensors"})
    safetensors(L / "hf/style.safetensors", {"base_model": "m-a-p/YuE2-3B"})
    safetensors(L / "kohya/sv.safetensors", {"ss_base_model_version": "yue2"})
    safetensors(L / "bare.safetensors", {})
    safetensors(L / "YuE2-RS-FW/YuE2-RS-FW-e002.4.safetensors", {}); run(kit, "YuE2-RS-FW", "")
    gguf(B.paths.engine_gguf("YuE2-3B-BF16.gguf", kit), None)
    gguf(B.paths.engine_gguf("YuE2-3B-IRA-BF16.gguf", kit), "loras/hf/style.safetensors@0.75,0; heresy/MISC/x/nar.safetensors@0,0.5")
    gguf(B.paths.engine_gguf("YuE2-3B-RS-FW-2.4x0.75-BF16.gguf", kit), "loras/YuE2-RS-FW/YuE2-RS-FW-e002.4.safetensors@0.75,0.75")
    gguf(B.paths.engine_gguf("YuE2-3B-RS-FW-2.4-voice-BF16.gguf", kit), "loras/voice-a/voice-a-e010.safetensors@0.5,0.5")
    gguf(B.paths.engine_gguf("Other-7B.gguf", kit), None)
    # HERESY 2111: the Tsunami Wave, RS-TW 2.0 folded over RS-FW 2.4 (its merges' header lists both), a run on its trainer base, a model told by name only
    safetensors(L / "tw-voice/tw-voice-e004.safetensors", {"studio": "ruach"}); run(kit, "tw-voice", "yue2_3b_RS-TW-2.0x0.75_bf16.safetensors")
    safetensors(L / "YuE2-RS-TW/YuE2-RS-TW-e002.0.safetensors", {}); run(kit, "YuE2-RS-TW", "yue2_3b_RS-FW-e002.4-m0.75-s0.75_bf16.safetensors")
    TW_SAID = "loras/YuE2-RS-FW/YuE2-RS-FW-e002.4.safetensors@0.75,0.75; loras/YuE2-RS-TW/YuE2-RS-TW-e002.0.safetensors@{0},{0}"
    gguf(B.paths.engine_gguf("YuE2-3B-RS-TW-2.0x0.75-BF16.gguf", kit), TW_SAID.format("0.75"))
    gguf(B.paths.engine_gguf("YuE2-3B-RS-TW-2.0x0.9-Q8_0.gguf", kit), TW_SAID.format("0.9"))
    gguf(B.paths.engine_gguf("YuE2-3B-RS-TW-2.0x0.75-Q6_K.gguf", kit), None)

    check("names: an RS-FW epoch from a checkpoint, a model, a LoRA file", B.line_of("yue2_3b_RS-FW-e003.4-m0.75-s0.75_bf16.safetensors") == ("fw", "3.4")
          and B.line_of("YuE2-3B-RS-FW-2.4x0.75-BF16.gguf") == ("fw", "2.4") and B.line_of("YuE2-RS-FW-e004.safetensors") == ("fw", "4.0"))
    check("names: YuE2 by a file, a repo, kohya's word; nothing for a stranger", B.line_of("yue2_3b_bf16.safetensors") == ("yue2", "") and B.line_of("m-a-p/YuE2-3B") == ("yue2", "")
          and B.line_of("yue2") == ("yue2", "") and B.line_of("Other-7B.gguf") is None and B.line_of("") is None)

    r = B.report(kit, "YuE2-3B-RS-FW-2.4x0.75-BF16.gguf", [])["loras"]
    check("the run's base: YuE2 for an empty one, RS-FW 3.4 for a run on that checkpoint", r["voice-a/voice-a-e010.safetensors"]["base"] == "YuE2"
          and r["voice-a/voice-a-e010.safetensors"]["how"] == "run" and r["fw34-style/fw34-style-e000.5.safetensors"]["base"] == "RS-FW 3.4", r)
    check("the file's word first: base_model and kohya's version", r["new/new-e001.safetensors"]["base"] == "RS-FW 2.4" and r["new/new-e001.safetensors"]["how"] == "file"
          and r["kohya/sv.safetensors"]["base"] == "YuE2" and r["hf/style.safetensors"]["how"] == "file", r)
    check("nothing said: YuE2, said to be assumed", r["bare.safetensors"]["base"] == "YuE2" and r["bare.safetensors"]["how"] == "assumed", r)
    check("on RS-FW 2.4: YuE2's adapters other, 2.4's same, 3.4's near; the folded epoch inside", r["voice-a/voice-a-e010.safetensors"]["fit"] == "other"
          and r["new/new-e001.safetensors"]["fit"] == "same" and r["fw34-style/fw34-style-e000.5.safetensors"]["fit"] == "near"
          and r["YuE2-RS-FW/YuE2-RS-FW-e002.4.safetensors"]["inside"] and r["YuE2-RS-FW/YuE2-RS-FW-e002.4.safetensors"]["fit"] == "other", r)

    b = B.report(kit, "YuE2-3B-BF16.gguf", ["voice-a/voice-a-e010.safetensors", "fw34-style/fw34-style-e000.5.safetensors", "../x.safetensors"])
    check("on YuE2: its adapters same, a fine-tune's other; only the ids asked, none outside loras/", b["model"]["label"] == "YuE2" and
          b["loras"]["voice-a/voice-a-e010.safetensors"]["fit"] == "same" and b["loras"]["fw34-style/fw34-style-e000.5.safetensors"]["fit"] == "other" and len(b["loras"]) == 2, b)
    i = B.report(kit, "YuE2-3B-IRA-BF16.gguf", ["hf/style.safetensors", "voice-a/voice-a-e010.safetensors"])
    check("IRA is YuE2 with adapters folded in: YuE2's adapters same, the folded one inside", i["model"]["label"] == "YuE2" and i["loras"]["voice-a/voice-a-e010.safetensors"]["fit"] == "same"
          and i["loras"]["hf/style.safetensors"]["inside"], i)
    v = B.report(kit, "YuE2-3B-RS-FW-2.4-voice-BF16.gguf", ["voice-a/voice-a-e010.safetensors"])
    check("a voice folded into RS-FW 2.4 by name: the model RS-FW 2.4, the voice other and inside", v["model"]["label"] == "RS-FW 2.4"
          and v["loras"]["voice-a/voice-a-e010.safetensors"]["fit"] == "other" and v["loras"]["voice-a/voice-a-e010.safetensors"]["inside"], v)
    u = B.report(kit, "Other-7B.gguf", ["voice-a/voice-a-e010.safetensors"])
    n = B.report(kit, "../models/YuE2-3B-BF16.gguf", ["voice-a/voice-a-e010.safetensors"])
    check("a model told by nothing, or a path, is unknown: nothing flagged", not u["model"]["known"] and u["loras"]["voice-a/voice-a-e010.safetensors"]["fit"] == "unknown"
          and not n["model"]["known"], (u, n))

    # HERESY 2111: the Tsunami Wave's own family, before RS-FW and YuE2
    check("names (2111): an RS-TW epoch from its LoRA file, a model, the trainer's base (no longer YuE2's)", B.line_of("YuE2-RS-TW-e002.0.safetensors") == ("tw", "2.0")
          and B.line_of("YuE2-3B-RS-TW-2.0x0.75-Q8_0.gguf") == ("tw", "2.0") and B.line_of("yue2_3b_RS-TW-2.0x0.75_bf16.safetensors") == ("tw", "2.0")
          and B.label(("tw", "2.0")) == "RS-TW 2.0" and B.line_of("yue2_3b_RS-FW-e002.4-m0.75-s0.75_bf16.safetensors") == ("fw", "2.4"))
    t = B.report(kit, "YuE2-3B-RS-TW-2.0x0.75-BF16.gguf", [])
    tl = t["loras"]
    check("the Tsunami Wave's merge (RS-FW 2.4, then RS-TW 2.0 in its header) reads as RS-TW 2.0, both folded adapters inside", t["model"]["label"] == "RS-TW 2.0" and t["model"]["known"]
          and tl["YuE2-RS-TW/YuE2-RS-TW-e002.0.safetensors"]["inside"] and tl["YuE2-RS-FW/YuE2-RS-FW-e002.4.safetensors"]["inside"], t)
    check("on RS-TW 2.0: a run on its base same (RS-TW 2.0), RS-FW 2.4's and 3.4's near, YuE2's other", tl["tw-voice/tw-voice-e004.safetensors"]["base"] == "RS-TW 2.0"
          and tl["tw-voice/tw-voice-e004.safetensors"]["how"] == "run" and tl["tw-voice/tw-voice-e004.safetensors"]["fit"] == "same"
          and tl["new/new-e001.safetensors"]["fit"] == "near" and tl["fw34-style/fw34-style-e000.5.safetensors"]["fit"] == "near"
          and tl["voice-a/voice-a-e010.safetensors"]["fit"] == "other" and tl["hf/style.safetensors"]["fit"] == "other", tl)
    b9 = B.report(kit, "YuE2-3B-RS-TW-2.0x0.9-Q8_0.gguf", ["tw-voice/tw-voice-e004.safetensors"])
    q6 = B.report(kit, "YuE2-3B-RS-TW-2.0x0.75-Q6_K.gguf", ["tw-voice/tw-voice-e004.safetensors", "new/new-e001.safetensors"])
    check("RS-TW at another strength (2.0x0.9) is the same line; a TW model told by its name alone reads as RS-TW too", b9["model"]["label"] == "RS-TW 2.0"
          and b9["loras"]["tw-voice/tw-voice-e004.safetensors"]["fit"] == "same" and q6["model"]["label"] == "RS-TW 2.0"
          and q6["loras"]["tw-voice/tw-voice-e004.safetensors"]["fit"] == "same" and q6["loras"]["new/new-e001.safetensors"]["fit"] == "near", (b9, q6))
    f24 = B.report(kit, "YuE2-3B-RS-FW-2.4x0.75-BF16.gguf", ["tw-voice/tw-voice-e004.safetensors", "new/new-e001.safetensors"])
    y = B.report(kit, "YuE2-3B-BF16.gguf", ["tw-voice/tw-voice-e004.safetensors"])
    check("an RS-TW adapter: near on RS-FW 2.4 (the wave it grew over), other on YuE2; RS-FW 2.4's own still same there", f24["model"]["label"] == "RS-FW 2.4"
          and f24["loras"]["tw-voice/tw-voice-e004.safetensors"]["fit"] == "near" and f24["loras"]["new/new-e001.safetensors"]["fit"] == "same"
          and y["loras"]["tw-voice/tw-voice-e004.safetensors"]["fit"] == "other", (f24, y))
    check("fit by families: tw/tw same at its epoch, tw/fw near either way, tw/yue2 other either way", B.fit(("tw", "2.0"), ("tw", "2.0")) == "same"
          and B.fit(("tw", "2.0"), ("fw", "2.4")) == "near" and B.fit(("fw", "2.4"), ("tw", "2.0")) == "near" and B.fit(("tw", "2.0"), ("yue2", "")) == "other"
          and B.fit(("yue2", ""), ("tw", "2.0")) == "other" and B.fit(("fw", "2.4"), ("yue2", "")) == "other" and B.fit(("fw", "2.4"), ("fw", "3.4")) == "near")

# HERESY 2216: the Tsunami Wave's adapter under its run's own folder, not at the path the merge's header names: inside by its step
with tempfile.TemporaryDirectory() as t:
    kit = Path(t)
    L = kit / "loras"
    FW24 = "yue2_3b_RS-FW-e002.4-m0.75-s0.75_bf16.safetensors"
    safetensors(L / "YuE2-RS-FW/YuE2-RS-FW-e002.4.safetensors", {}); run(kit, "YuE2-RS-FW", "")
    safetensors(L / "a-run/a-run-e002.safetensors", {"studio": "Ruach Studio", "step": "231948", "base_model": FW24})
    safetensors(L / "a-run/a-run-e001.safetensors", {"studio": "Ruach Studio", "step": "115974", "base_model": FW24})
    safetensors(L / "other/other-e002.safetensors", {"step": "231948", "base_model": "yue2_3b_bf16.safetensors"})
    SAID = "loras/YuE2-RS-FW/YuE2-RS-FW-e002.4.safetensors@0.75,0.75; loras/YuE2-RS-TW/YuE2-RS-TW-e002.0.safetensors@0.75,0.75"
    gguf(B.paths.engine_gguf("YuE2-3B-RS-TW-2.0x0.75-BF16.gguf", kit), SAID)
    gguf(B.paths.engine_gguf("YuE2-3B-RS-TW-2.0x0.9-BF16.gguf", kit), SAID)
    rec = B.paths.at(B.paths.ENGINE_FINETUNES, kit) / "RS-TW-2.0x0.75"   # HERESY 2330: the merge's record beside its GGUFs, in its own folder
    rec.mkdir(parents=True, exist_ok=True)
    (rec / "YuE2-3B-RS-TW-2.0x0.75.json").write_text(json.dumps({"merge": "YuE2-3B-RS-TW-2.0x0.75", "files": {"YuE2-3B-RS-TW-2.0x0.75-BF16.gguf": {"bytes": 1}}}))
    (rec / "comfy-made.json").write_text(json.dumps({"merge": "RS-TW-2.0x0.75", "tw_step": "231948"}))
    (B.paths.at(B.paths.ENGINE_FINETUNES, kit) / "notes").mkdir(parents=True)
    (B.paths.at(B.paths.ENGINE_FINETUNES, kit) / "notes" / "broken.json").write_text("{not json")
    r = B.report(kit, "YuE2-3B-RS-TW-2.0x0.75-BF16.gguf", [])["loras"]
    check("2216: the TW adapter under its run's folder is inside by its step; its other epoch and a YuE2 adapter of the same step are not",
          r["a-run/a-run-e002.safetensors"]["inside"] and not r["a-run/a-run-e001.safetensors"]["inside"] and not r["other/other-e002.safetensors"]["inside"]
          and r["YuE2-RS-FW/YuE2-RS-FW-e002.4.safetensors"]["inside"], r)
    n = B.report(kit, "YuE2-3B-RS-TW-2.0x0.9-BF16.gguf", ["a-run/a-run-e002.safetensors"])["loras"]
    check("2216: a model no merge record names says nothing by step (inside stays as its header says)", not n["a-run/a-run-e002.safetensors"]["inside"]
          and B.merge_step(kit, "YuE2-3B-RS-TW-2.0x0.9-BF16.gguf") == "" and B.merge_step(kit, "YuE2-3B-RS-TW-2.0x0.75-BF16.gguf") == "231948", n)
    safetensors(L / "YuE2-RS-TW/YuE2-RS-TW-e002.0.safetensors", {})
    p = B.report(kit, "YuE2-3B-RS-TW-2.0x0.75-BF16.gguf", ["a-run/a-run-e002.safetensors", "YuE2-RS-TW/YuE2-RS-TW-e002.0.safetensors"])["loras"]
    check("2216: with the named file in place, the header alone says inside", p["YuE2-RS-TW/YuE2-RS-TW-e002.0.safetensors"]["inside"]
          and not p["a-run/a-run-e002.safetensors"]["inside"], p)


# G9-1: the 4.6B (YuE2 grown to 38 layers) is a line of its own; the engine lands a 28-layer adapter's layers by number (measured:
# heresy/MISC/claude-arc/day-2026-12-03/g9/fit46.json), so YuE2's, RS-FW's and RS-TW's adapters are «other» on it, and its own «other» on 28 layers
def gguf_cfg(p, layers, recipe=None):
    """A GGUF with yue2.config_json (num_hidden_layers) and, when asked, heresy.merged_loras."""
    p.parent.mkdir(parents=True, exist_ok=True)
    kvs = [(b"yue2.config_json", json.dumps({"model_type": "yue2", "num_hidden_layers": layers}).encode())]
    if recipe is not None:
        kvs.append((b"heresy.merged_loras", recipe.encode()))
    kv = b"".join(struct.pack("<Q", len(k)) + k + struct.pack("<I", 8) + struct.pack("<Q", len(v)) + v for k, v in kvs)
    p.write_bytes(b"GGUF" + struct.pack("<I", 3) + struct.pack("<QQ", 0, len(kvs)) + kv)


def layered(p, meta, layers):
    """An adapter whose tensors name model.layers.0 … layers-1 (peft's names), its metadata as given."""
    p.parent.mkdir(parents=True, exist_ok=True)
    head = {"__metadata__": meta}
    off = 0
    for i in range(layers):
        for ab in ("lora_A", "lora_B"):
            head[f"base_model.model.model.layers.{i}.self_attn.q_proj.{ab}.weight"] = {"dtype": "F32", "shape": [1], "data_offsets": [off, off + 4]}
            off += 4
    b = json.dumps(head).encode()
    p.write_bytes(struct.pack("<Q", len(b)) + b + b"\0" * off)


with tempfile.TemporaryDirectory() as t:
    kit = Path(t)
    L = kit / "loras"
    layered(L / "voice-3b/voice-3b-e010.safetensors", {"studio": "Ruach Studio"}, 28); run(kit, "voice-3b", "")
    layered(L / "fw24/fw24-e001.safetensors", {"base_model": "yue2_3b_RS-FW-e002.4-m0.75_bf16.safetensors"}, 28)
    layered(L / "tw20/tw20-e001.safetensors", {"base_model": "yue2_3b_RS-TW-2.0x0.75_bf16.safetensors"}, 28)
    layered(L / "v46/v46-e001.safetensors", {"studio": "Ruach Studio", "base_model": "YuE2-RS-FTW-4.6B"}, 38)
    layered(L / "bare46/bare46.safetensors", {}, 38)
    layered(L / "bare28/bare28.safetensors", {}, 28)
    for q in ("Q8_0", "Q6_K", "BF16"):
        gguf_cfg(B.paths.engine_gguf(f"YuE2-RS-FTW-4.6B-{q}.gguf", kit), 38)
    gguf_cfg(B.paths.engine_gguf("YuE2-3B-Q8_0.gguf", kit), 28)
    gguf_cfg(B.paths.engine_gguf("my-grown-model.gguf", kit), 38)
    gguf_cfg(B.paths.engine_gguf("YuE2-RS-FTW-4.6B-voice-Q8_0.gguf", kit), 38, "loras/fw24/fw24-e001.safetensors@0.5,0.5")
    check("G9-1 names: the 4.6B is its own line by its file, its repo, its trainer's word; not YuE2 any more", B.line_of("YuE2-RS-FTW-4.6B-Q8_0.gguf") == ("ftw", "4.6")
          and B.line_of("goldhub/YuE2-RS-FTW-4.6B") == ("ftw", "4.6") and B.line_of("YuE2-RS-FTW-4.6B") == ("ftw", "4.6") and B.label(("ftw", "4.6")) == "YuE2-RS-FTW-4.6B"
          and B.line_of("YuE2-3B-Q8_0.gguf") == ("yue2", "") and B.line_of("YuE2-RS-TW-e002.0.safetensors") == ("tw", "2.0"))
    ids = ["voice-3b/voice-3b-e010.safetensors", "fw24/fw24-e001.safetensors", "tw20/tw20-e001.safetensors", "v46/v46-e001.safetensors", "bare46/bare46.safetensors", "bare28/bare28.safetensors"]
    r = B.report(kit, "YuE2-RS-FTW-4.6B-Q8_0.gguf", ids)
    rl = r["loras"]
    check("G9-1 on the 4.6B: known, 38 layers; YuE2's, RS-FW's and RS-TW's 28-layer adapters other, each with its 28 layers said", r["model"]["label"] == "YuE2-RS-FTW-4.6B" and r["model"]["known"]
          and r["model"]["layers"] == 38 and all(rl[i]["fit"] == "other" and rl[i]["layers"] == 28 for i in ids[:3]) and rl["bare28/bare28.safetensors"]["fit"] == "other", r)
    check("G9-1 on the 4.6B: an adapter trained on it same (by its file's word), one of 38 layers with no word same too, by its layers", rl["v46/v46-e001.safetensors"]["fit"] == "same"
          and rl["v46/v46-e001.safetensors"]["how"] == "file" and rl["v46/v46-e001.safetensors"]["layers"] == 38 and rl["bare46/bare46.safetensors"]["fit"] == "same"
          and rl["bare46/bare46.safetensors"]["how"] == "layers" and rl["bare46/bare46.safetensors"]["base"] == "YuE2-RS-FTW-4.6B", rl)
    q6 = B.report(kit, "YuE2-RS-FTW-4.6B-Q6_K.gguf", ids[:1])["loras"]["voice-3b/voice-3b-e010.safetensors"]["fit"]
    y = B.report(kit, "YuE2-3B-Q8_0.gguf", ids)
    check("G9-1: every quant of the 4.6B the same; on YuE2-3B (28 layers) the 4.6B's adapters other, YuE2's same", q6 == "other" and y["model"]["layers"] == 28
          and y["loras"]["v46/v46-e001.safetensors"]["fit"] == "other" and y["loras"]["bare46/bare46.safetensors"]["fit"] == "other"
          and y["loras"]["voice-3b/voice-3b-e010.safetensors"]["fit"] == "same" and y["loras"]["fw24/fw24-e001.safetensors"]["fit"] == "other", y)
    g = B.report(kit, "my-grown-model.gguf", ids[:1] + ["v46/v46-e001.safetensors"])
    v = B.report(kit, "YuE2-RS-FTW-4.6B-voice-Q8_0.gguf", ids[1:2])
    check("G9-1: a 38-layer GGUF its name does not tell reads as the 4.6B; an RS-FW adapter folded into the 4.6B leaves it the 4.6B (the folded one inside and other)",
          g["model"]["label"] == "YuE2-RS-FTW-4.6B" and g["loras"]["voice-3b/voice-3b-e010.safetensors"]["fit"] == "other" and g["loras"]["v46/v46-e001.safetensors"]["fit"] == "same"
          and v["model"]["label"] == "YuE2-RS-FTW-4.6B" and v["loras"]["fw24/fw24-e001.safetensors"]["inside"] and v["loras"]["fw24/fw24-e001.safetensors"]["fit"] == "other", (g, v))
    check("G9-1 fit by families: ftw against yue2, fw, tw other either way; ftw on ftw same", B.fit(("ftw", "4.6"), ("yue2", "")) == "other" and B.fit(("ftw", "4.6"), ("fw", "2.4")) == "other"
          and B.fit(("ftw", "4.6"), ("tw", "2.0")) == "other" and B.fit(("yue2", ""), ("ftw", "4.6")) == "other" and B.fit(("tw", "2.0"), ("ftw", "4.6")) == "other"
          and B.fit(("ftw", "4.6"), ("ftw", "4.6")) == "same")
    old = B.report(kit, "YuE2-3B-Q8_0.gguf", [])
    check("G9-1: the old keys stay as they were (base, how, fit, inside) beside the new layers", all({"base", "how", "fit", "inside", "layers"} <= set(x) for x in old["loras"].values())
          and {"name", "label", "known", "layers"} <= set(old["model"]), old)

sys.exit(1 if FAILS else 0)
