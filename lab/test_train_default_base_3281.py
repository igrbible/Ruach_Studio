"""HERESY 3281 (Viktor 04.12.2026: «База у Тренера по умолчанию - 4.6B. Но лучше прикрутить диалоговое окно.»): a new run of the Studio's own trainer
that names no base trains on YuE2-RS-FTW-4.6B; its trainer file not here, refused in words with where to fetch it, never the 3B in its place; «YuE2-3B»
names the 3B; a run that goes on keeps its own base (the 3B where its options name none); the listing the page reads names both; the LoRA Trainer
tier takes the 4.6B's trainer file on a 24 GB card. Run: .venv/bin/python lab/test_train_default_base_3281.py"""
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import training  # noqa: E402
import weights  # noqa: E402

bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:300] + ")"))
    if not ok:
        bad.append(what)


class Done:
    def __init__(self, rc, out=""):
        self.returncode, self.stdout, self.stderr = rc, out, "stand-in: no unit started"


training.subprocess.run = lambda cmd, **kw: Done(1) if cmd and cmd[0] == "systemd-run" else Done(0, "inactive")
training.shutil.which = lambda name: "/usr/bin/" + name          # systemd-run «here»: the stand-in above starts nothing
kit = Path(tempfile.mkdtemp())
P = training.paths(kit)
ck = P["models"] / "checkpoints"
ck.mkdir(parents=True)
(ck / "yue2_3b_bf16.safetensors").write_bytes(b"x")
(ck / "yue2_3b_int8_convrot.safetensors").write_bytes(b"x")
(P["prepared"] / "set1").mkdir(parents=True)
(P["prepared"] / "set1" / "dataset.json").write_text(json.dumps({"tracks": [{"stem": f"{i:03d}"} for i in range(5)]}), encoding="utf-8")
pick = lambda need, role: (0, 24000)   # noqa: E731


def run(spec):
    try:
        training.train(kit, dict({"dataset": "set1", "steps": 10}, **spec), pick)
    except RuntimeError:                  # the stand-in systemd-run: the run is written, no unit started
        pass
    d = P["runs"] / spec["name"]
    return json.loads((d / "config.json").read_text(encoding="utf-8")), json.loads((d / "run.json").read_text(encoding="utf-8"))


L = training.datasets(kit, with_runs=False)
check("the listing: the 4.6B first and the default, not here; the 3B after it, here; default_base the 4.6B",
      [(b["id"], b["here"], b.get("default", False)) for b in L.get("bases") or []] == [("YuE2-RS-FTW-4.6B", False, True), ("YuE2-3B", True, False)]
      and L.get("default_base") == "YuE2-RS-FTW-4.6B", (L.get("bases"), L.get("default_base")))
try:
    training.train(kit, {"dataset": "set1", "name": "none-named", "steps": 10}, pick)
    check("no base named, the 4.6B's file not here: refused", False, "started")
except FileNotFoundError as e:
    check("no base named, the 4.6B's file not here: refused in words naming the file, Engine → Models and the fetch, never the 3B in its place",
          "yue2_rs_ftw_4.6b_bf16.safetensors" in str(e) and "Engine → Models → LoRA trainer's base" in str(e) and "--trainer ftw-bf16" in str(e)
          and "YuE2-3B" in str(e) and not (P["runs"] / "none-named" / "run.json").is_file(), e)
c3, m3 = run({"name": "on3b", "base": "YuE2-3B", "quant": "int8"})
check("«YuE2-3B» named: the 3B's own file by the quant asked, no base_name, no base in its options (as every 3B run before)",
      Path(c3["checkpoint"]).name == "yue2_3b_int8_convrot.safetensors" and "base_name" not in c3 and not m3["options"].get("base") and m3["options"]["quant"] == "int8", (c3, m3["options"]))
c, q, b = training.base_checkpoint(P, {"base": "YuE2-3B"})
check("base_checkpoint: «YuE2-3B» is the 3B's bf16, said as none (as before)", c.name == "yue2_3b_bf16.safetensors" and q == "bf16" and b == "", (c, q, b))
(ck / "yue2_rs_ftw_4.6b_bf16.safetensors").write_bytes(b"x")
check("the listing: the 4.6B here now", training.datasets(kit, with_runs=False)["bases"][0]["here"] is True)
c46, m46 = run({"name": "default46", "quant": "int8"})
check("no base named, the 4.6B here: its trainer file, base_name and options.base the 4.6B, bf16", Path(c46["checkpoint"]).name == "yue2_rs_ftw_4.6b_bf16.safetensors"
      and c46.get("base_name") == "YuE2-RS-FTW-4.6B" and m46["options"].get("base") == "YuE2-RS-FTW-4.6B" and m46["options"]["quant"] == "bf16", (c46, m46["options"]))
c46e, m46e = run({"name": "empty46", "base": ""})
check("an empty base is none named: the 4.6B", m46e["options"].get("base") == "YuE2-RS-FTW-4.6B", m46e["options"])
# a run that goes on: Go on and Resume send its options again, which name no base for a run on the 3B
cg, mg = run(dict(m3["options"], name="on3b", steps=20))
check("the 3B run going on with its options (no base in them): the 3B's file still, not the default", Path(cg["checkpoint"]).name == "yue2_3b_int8_convrot.safetensors"
      and not mg["options"].get("base"), (cg["checkpoint"], mg["options"].get("base")))
old = P["runs"] / "old-run"
old.mkdir()
(old / "run.json").write_text(json.dumps({"name": "old-run", "dataset": "set1", "status": "paused", "options": {"quant": "bf16", "steps": 10}}), encoding="utf-8")
check("run_base: a run of before 3281 (its options name no base) is the 3B's; a new name the 4.6B; a named base itself",
      training.run_base(P, {}, "old-run") == "YuE2-3B" and training.run_base(P, {}, "brand-new") == "YuE2-RS-FTW-4.6B"
      and training.run_base(P, {"base": "RS-TW-2.0x0.75"}, "old-run") == "RS-TW-2.0x0.75", training.run_base(P, {}, "old-run"))
c46g, m46g = run({"name": "default46", "steps": 20})
check("the 4.6B run going on without a base named: the 4.6B still", m46g["options"].get("base") == "YuE2-RS-FTW-4.6B" and c46g.get("base_name") == "YuE2-RS-FTW-4.6B", m46g["options"])
# the tier: the 4.6B's trainer file on a 24 GB card, the 3B's int8 below, as before
was = weights._biggest_card_mb
try:
    weights._biggest_card_mb = lambda: 24576
    big = weights._picks(kit, "trainer")[0]
    weights._biggest_card_mb = lambda: 16384
    small = weights._picks(kit, "trainer")[0]
finally:
    weights._biggest_card_mb = was
check("the LoRA Trainer tier: YuE2-RS-FTW-4.6B bf16 (ftw-bf16) on a 24 GB card, the 3B's int8 on 16 GB", big[0] == ("trainer", "ftw-bf16") and small[0] == ("trainer", "int8"), (big, small))
print("test_train_default_base_3281: " + ("all passed" if not bad else f"{len(bad)} FAILED"))
sys.exit(1 if bad else 0)
