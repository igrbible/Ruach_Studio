"""G9-5: LoRA training on the 4.6B in the public Trainer: the base by its name (training.base_checkpoint), its trainer files, the listing the
page reads, the run's config and run.json, the saves' base_model (train.py), the 38-layer depth taken from the checkpoint (trainer/load.py) while
the 28-layer default stays, and lora_bases reading the trainer file's name. Run: .venv/bin/python lab/test_train_ftw_g95.py"""
import ast
import json
import struct
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import training  # noqa: E402
import lora_bases  # noqa: E402

bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:300] + ")"))
    if not ok:
        bad.append(what)


kit = Path(tempfile.mkdtemp())
P = training.paths(kit)
ck = P["models"] / "checkpoints"
ck.mkdir(parents=True)
(ck / "yue2_3b_bf16.safetensors").write_bytes(b"x")
try:
    training.base_checkpoint(P, {"base": "YuE2-RS-FTW-4.6B"})
    check("the 4.6B's trainer file not here: refused", False, "taken")
except FileNotFoundError as e:
    check("the 4.6B's trainer file not here: refused in words, naming the file, the folder and where it is published", "yue2_rs_ftw_4.6b_bf16.safetensors" in str(e)
          and training.studio_paths.COMFY + "/checkpoints/" in str(e) and "goldhub/YuE2-RS-FTW-4.6B" in str(e), e)
L = training.datasets(kit, with_runs=False)
check("the listing says the 4.6B's base, not here yet", (L.get("bases") or [{}])[0] == {"id": "YuE2-RS-FTW-4.6B", "label": "YuE2-RS-FTW-4.6B", "here": False, "file": "yue2_rs_ftw_4.6b_bf16.safetensors", "layers": 38,
      "song": training.trainer_bases.BASES["YuE2-RS-FTW-4.6B"]["song"], "default": True}, L.get("bases"))   # 3281: the default, and the 3B after it
(ck / "yue2_rs_ftw_4.6b_bf16.safetensors").write_bytes(b"x")
(ck / "yue2_rs_ftw_4.6b_int8_convrot.safetensors").write_bytes(b"x")
c, q, b = training.base_checkpoint(P, {"base": "YuE2-RS-FTW-4.6B"})
check("the 4.6B by its name: its bf16 trainer file, the base said by the model's name", c == ck / "yue2_rs_ftw_4.6b_bf16.safetensors" and q == "bf16" and b == "YuE2-RS-FTW-4.6B", (c, q, b))
c, q, b = training.base_checkpoint(P, {"base": "YuE2-RS-FTW-4.6B", "quant": "int8"})
check("  int8 asked: its int8 file; a quant it has not: bf16", c.name == "yue2_rs_ftw_4.6b_int8_convrot.safetensors" and q == "int8"
      and training.base_checkpoint(P, {"base": "YuE2-RS-FTW-4.6B", "quant": "q4"})[1] == "bf16", (c, q))
c, q, b = training.base_checkpoint(P, {})
check("no base: the Studio's own YuE2 3B, as before", c.name == "yue2_3b_bf16.safetensors" and b == "", (c, q, b))
check("the listing: here now", training.datasets(kit, with_runs=False)["bases"][0]["here"] is True)

# a run on it: config.json names the 4.6B's file and its base name, run.json the base (the stand-in systemd-run starts nothing)
(P["prepared"] / "set1").mkdir(parents=True)
(P["prepared"] / "set1" / "dataset.json").write_text(json.dumps({"tracks": [{"stem": f"{i:03d}"} for i in range(5)]}), encoding="utf-8")


class Done:
    def __init__(self, rc, out=""):
        self.returncode, self.stdout, self.stderr = rc, out, "stand-in: no unit started"


training.subprocess.run = lambda cmd, **kw: Done(1) if cmd and cmd[0] == "systemd-run" else Done(0, "inactive")
try:
    training.train(kit, {"dataset": "set1", "name": "v46", "steps": 100, "base": "YuE2-RS-FTW-4.6B", "quant": "bf16", "kind": "voice"}, lambda need, role: (0, 24000))
except RuntimeError:
    pass
d = P["runs"] / "v46"
conf = json.loads((d / "config.json").read_text(encoding="utf-8"))
meta = json.loads((d / "run.json").read_text(encoding="utf-8"))
check("a run on the 4.6B: config.json names its trainer file and base_name «YuE2-RS-FTW-4.6B»; run.json's options.base the same", Path(conf["checkpoint"]).name == "yue2_rs_ftw_4.6b_bf16.safetensors"
      and conf.get("base_name") == "YuE2-RS-FTW-4.6B" and meta["options"].get("base") == "YuE2-RS-FTW-4.6B" and meta["steps"] == 100, (conf.get("checkpoint"), conf.get("base_name"), meta["options"].get("base")))
try:
    training.train(kit, {"dataset": "set1", "name": "v3b", "steps": 100, "base": "YuE2-3B"}, lambda need, role: (0, 24000))   # 3281: the 3B by its name (none named: the 4.6B)
except RuntimeError:
    pass
c3 = json.loads((P["runs"] / "v3b" / "config.json").read_text(encoding="utf-8"))
check("a run on YuE2 3B: no base_name, its own file (as before)", "base_name" not in c3 and Path(c3["checkpoint"]).name == "yue2_3b_bf16.safetensors", c3.get("base_name"))
check("lora_bases: a run whose base is the 4.6B is the 4.6B's line", lora_bases.line_of(meta["options"]["base"]) == ("ftw", "4.6")
      and lora_bases.line_of("yue2_rs_ftw_4.6b_bf16.safetensors") == ("ftw", "4.6") and lora_bases.line_of("yue2_3b_bf16.safetensors") == ("yue2", ""))

# the trainer: base_model from the lab's base name at every save and at the end; the depth from the checkpoint, the default 28 kept
src = (HERE / "trainer" / "train.py").read_text(encoding="utf-8")
check("train.py: every save and the final file say base_model by the lab's base name, else the checkpoint's file as before",
      src.count('"base_model": cfg.get("base_name") or os.path.basename(cfg["checkpoint"])') == 2 and src.count('"base_model": os.path.basename(cfg["checkpoint"])') == 0)
ld = (HERE / "trainer" / "load.py").read_text(encoding="utf-8")
ns = {}
fn = [n for n in ast.parse(ld).body if isinstance(n, ast.FunctionDef) and n.name == "depth_of"]
exec(compile(ast.Module(body=fn, type_ignores=[]), "load.py", "exec"), ns)
sd38 = {f"text_encoders.model.layers.{i}.self_attn.q_proj.weight": 0 for i in range(38)}
sd38.update({f"model.diffusion_model.model.layers.{i}.self_attn.q_proj.weight": 0 for i in range(38)})
check("load.py takes the 4.6B's depth from its checkpoint (38), YuE2's (28) from its own", ns["depth_of"](sd38) == 38
      and ns["depth_of"]({f"text_encoders.model.layers.{i}.mlp.down_proj.weight": 0 for i in range(28)}) == 28 and "cfg.num_hidden_layers = depth_of(sd)" in ld)
md = (HERE / "trainer" / "model.py").read_text(encoding="utf-8")
check("model.py's YuE2Config keeps 28 as its default (the 28-layer parity unchanged)", "    num_hidden_layers = 28\n" in md)


def adapter(p, layers, base):
    p.parent.mkdir(parents=True, exist_ok=True)
    head, off = {"__metadata__": {"studio": "Ruach Studio", "base_model": base}}, 0
    for i in range(layers):
        for ab in ("lora_A", "lora_B"):
            head[f"text_encoders.model.layers.{i}.self_attn.qkv_proj.{ab}.weight"] = {"dtype": "BF16", "shape": [1], "data_offsets": [off, off + 2]}
            off += 2
    bb = json.dumps(head).encode()
    p.write_bytes(struct.pack("<Q", len(bb)) + bb + b"\0" * off)


adapter(P["loras"] / "v46" / "v46-e001.safetensors", 38, "YuE2-RS-FTW-4.6B")
k = P["runs"].parent
check("an adapter the trainer saved on the 4.6B (its key names, 38 layers, base_model the model's name): the 4.6B's line by its file, 38 layers",
      lora_bases.adapter_line(k, "v46/v46-e001.safetensors") == (("ftw", "4.6"), "file") and lora_bases.adapter_layers(P["loras"] / "v46" / "v46-e001.safetensors") == 38)
print("test_train_ftw_g95: " + ("all passed" if not bad else f"{len(bad)} FAILED"))
sys.exit(1 if bad else 0)
