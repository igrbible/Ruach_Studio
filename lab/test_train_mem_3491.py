"""HERESY 3491: the Trainer's memory on a whole song. The music half's lesson lets its keys and values go, its losses and gradients the same to the bit; a
step that does not fit has the music half hear less of its longest song, said, before a track is left out; how long a song a card takes in whole on a
base, said before the first step; the table of the grown models; a save of another depth never taken in part; YuE2-4.6B-… read as the 4.6B; the network
loaded without weights of its own. No card, no weights. Run: .venv/bin/python lab/test_train_mem_3491.py"""
import contextlib
import io
import json
import os
import struct
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(1, str(HERE / "trainer"))
os.environ.setdefault("CUDA_VISIBLE_DEVICES", "")
import torch  # noqa: E402
from safetensors.torch import save_file  # noqa: E402
import lora_bases as B  # noqa: E402
import trainer_bases as T  # noqa: E402
import training  # noqa: E402
import load  # noqa: E402
import lora  # noqa: E402
import train as trainer  # noqa: E402
import model as net_  # noqa: E402

bad = []
F46 = "YuE2-RS-FTW-4.6B"


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:400] + ")"))
    if not ok:
        bad.append(what)


class Done:
    def __init__(self, rc, out=""):
        self.returncode, self.stdout, self.stderr = rc, out, "stand-in: no unit started"


class Small(net_.YuE2Config):
    hidden_size, intermediate_size, num_attention_heads, num_key_value_heads, head_dim, vocab_size, max_position_embeddings = 16, 16, 2, 1, 8, 32, 16


def net(n):
    cfg = Small()
    cfg.num_hidden_layers = n
    return net_.YuE2Model(cfg)


# ---- the lesson's keys and values
torch.manual_seed(3)
n3 = net(3)
l3 = lora.inject(n3, 2)
for m in l3["ar"] + l3["nar"]:
    torch.nn.init.normal_(m.lora_B, std=0.05)
ids = torch.randint(0, 32, (12,))
real, asked = n3.ar.prefill, []


def lesson(keep):
    """its losses and gradients, the keys and values kept (as before 3491) or let go"""
    def prefill(e, return_hidden=False, keep_kv=True):
        asked.append(keep_kv)
        return real(e, return_hidden, keep or keep_kv)
    n3.ar.prefill = prefill
    for q in n3.parameters():
        q.grad = None
    ce, kl = trainer.ar_losses(n3, n3.ar.embed(torch.cat([ids[:4], ids]))[None], ids, 5, True, l3)
    (ce + kl).backward()
    return [ce.detach(), kl.detach()] + [m.lora_B.grad.clone() for m in l3["ar"]] + [m.lora_A.grad.clone() for m in l3["ar"]]


for ck in (True, False):
    n3.enable_gradient_checkpointing() if ck else n3.disable_gradient_checkpointing()
    asked.clear()
    a, b = lesson(True), lesson(False)
    check(f"the lesson lets its keys and values go in both passes; its losses and gradients the same to the bit (checkpointing {'on' if ck else 'off'})", asked == [False] * 4
          and all(torch.equal(x, y) for x, y in zip(a, b)) and float(a[1]) > 0 and all(float(x.abs().max()) > 0 for x in b[2:]), (asked, a[:2], b[:2]))
n3.ar.prefill = real
check("  a prefill that is read keeps them, a layer each", len(real(n3.ar.embed(ids)[None])[0]) == 3 and real(n3.ar.embed(ids)[None], keep_kv=False)[0] == [])

# ---- a step that does not fit
cut, seen = {}, []
while (x := trainer.shorter({"long": 10499, "short": 1200}, cut)):
    cut[x[0]] = x[1]
    seen.append(x[1])
check("a step that does not fit: the longest song's lesson a quarter shorter each time, down to a minute, then the track is left out as before", seen == [7874, 5905, 4428, 3321, 2490, 1867, 1500]
      and list(cut) == ["long"] and trainer.shorter({}, {}) is None and trainer.clock(10499) == "7:00", seen)

up = {"long": 1500, "capped": 1500}
seen = []
while "long" in up and len(seen) < 9:
    trainer.longer({"long": 10499}, up, {"capped": 4000})
    seen.append(up.get("long"))
for _ in range(9):
    trainer.longer({"capped": 9000}, up, {"capped": 4000})
check("  3497: and a third longer after each step that went through, to the whole song; ar_cap_tokens' own cut never past itself", seen == [2000, 2667, 3556, 4742, 6323, 8431, None] and up == {"capped": 4000}, (seen, up))

# ---- the longest song that fits
check("the table: the 4.6B, 38 layers, the default; its room is over its short pieces' peak, and holds the 16 min its words promise", training.DEFAULT_BASE == T.DEFAULT == F46
      and T.BASES[F46]["layers"] == 38 and T.BASES[F46]["vram"][0] == 20000 > T.BASES[F46]["measured"][0][0] and T.song_minutes(F46, 20000) >= 16)
say = lambda base, mb, s, r=32: training.song_said(base, r // 2, r, [{"seconds": 60}, {"seconds": s}], mb)   # noqa: E731
check("before the first step: on 24 GB every song of 7 min whole, on both bases", all(f"about 16 min on {b or 'YuE2-3B'}; the longest of the set is 7.0 min. Every song is heard whole." in say(b, 24000, 420)
                                                                                     for b in (F46, "YuE2-3B", "")), say(F46, 24000, 420))
check("  on 16 GB with 14 892 free the 3B takes about 14 min whole, of a longer one the first part; a high rank leaves less", "about 14 min" in say("YuE2-3B", 14892, 900)
      and "hears the first part, as much as fits" in say("YuE2-3B", 14892, 900) and "about 6 min" in say("YuE2-3B", 14892, 900, 128), (say("YuE2-3B", 14892, 900), say("YuE2-3B", 14892, 900, 128)))
check("  a merge of the 3B as the 3B; a plugin's base, a card not known: nothing said", "about 14 min" in say("RS-TW-2.0x0.75", 14892, 900) and say("plugin:x:y", 24000, 900) == "" and say(F46, None, 900) == "")
sung = lambda mb, s, cot: training.song_said("YuE2-3B", 16, 32, [{"seconds": s}], mb, cot)   # noqa: E731
check("  3497: with a score the sheet's room counted: 14 min becomes 9; a song between them is heard in part there, whole in Direct; its length said as it is", "Every song is heard whole." in sung(14892, 660, "off")
      and all("about 9 min" in sung(14892, 660, c) and "the longest of the set is 11.0 min" in sung(14892, 660, c) and "hears the first part" in sung(14892, 660, c) for c in ("full", "melody"))
      and "Every song is heard whole." in sung(14892, 500, "full"), (sung(14892, 660, "off"), sung(14892, 660, "full")))

# ---- a save of another depth
training.subprocess.run = lambda cmd, **kw: Done(1) if cmd and cmd[0] == "systemd-run" else Done(0, "inactive")
training.shutil.which = lambda name: "/usr/bin/" + name
training.damaged_guard = lambda kit, d: None
kit = Path(tempfile.mkdtemp(prefix="trainmem-"))
P = training.paths(kit)
ck = P["models"] / "checkpoints"
ck.mkdir(parents=True)
(P["prepared"] / "set1").mkdir(parents=True)
(P["prepared"] / "set1" / "dataset.json").write_text(json.dumps({"tracks": [{"stem": "000", "seconds": 61.4}, {"stem": "001", "seconds": 420}]}), encoding="utf-8")
for f in ("yue2_3b_bf16.safetensors", T.BASES[F46]["ckpt"]["bf16"]):
    (ck / f).write_bytes(b"x")


def adapter(p, layers, meta):
    p.parent.mkdir(parents=True, exist_ok=True)
    head = {"__metadata__": meta}
    for i in range(layers):
        head[f"text_encoders.model.layers.{i}.self_attn.qkv_proj.lora_A.weight"] = {"dtype": "BF16", "shape": [1], "data_offsets": [2 * i, 2 * i + 2]}
    b = json.dumps(head).encode()
    p.write_bytes(struct.pack("<Q", len(b)) + b + b"\0" * (2 * layers))


def run(base):
    try:
        training.train(kit, {"dataset": "set1", "steps": 2, "name": "deep", "rank": 32, "base": base}, lambda need, role: (0, 24000))
    except RuntimeError as e:
        return None if "systemd-run" in str(e) else e
    except (ValueError, OSError) as e:
        return e
    return None


adapter(P["runs"] / "deep/output/deep/deep_000000002.safetensors", 38, {"base_model": F46, "codes": training.head_v9.VERSION})
e = run("YuE2-3B")
check("a run whose save holds 38 layers does not go on on the 3B: both depths said", isinstance(e, ValueError) and "holds 38 layers" in str(e) and "has 28" in str(e), e)
e = run(F46)
check("  on the 4.6B it goes on, its log opening with the longest song that fits", e is None and (P["runs"] / "deep/train.log").read_text(encoding="utf-8").startswith("[lab] This card takes in whole a song of about 16 min on " + F46), e)
row = training.datasets(kit, with_runs=False)
check("  the listing for the page: the set's longest song, what a song's length costs on each base", row["prepared"][0]["longest"] == 420 and [b["song"] for b in row["bases"]] == [T.BASES[F46]["song"], T.SONG_3B], row["prepared"])
a38, a28 = lora.inject(net(38), 2), lora.inject(net(28), 2)
sd = lora.state_dict(a38)
lora.load_into(a38, sd)
for what, into, file in (("a 38-layer save into 28 layers (it was taken in part, without a word)", a28, sd), ("a 28-layer save into 38", a38, lora.state_dict(a28))):
    try:
        lora.load_into(into, file)
        check("refused: " + what, False, "taken")
    except ValueError as e:
        check("refused: " + what, "another network's" in str(e), e)

# ---- names
check("YuE2-4.6B-…, yue2-4.6b-… are the 4.6B's (they read as YuE2); the 3B's names and a size nobody knows as before", all(B.line_of(x) == ("ftw", "4.6") for x in ("YuE2-4.6B-BF16.gguf", "yue2-4.6b-comfy.safetensors", "x/YuE2-4.6B"))
      and all(B.line_of(x) == ("yue2", "") for x in ("YuE2-3B-Q8_0.gguf", "yue2_3b_bf16.safetensors", "m-a-p/YuE2-3B", "YuE2-9.9B-x.gguf")))

# ---- the network takes the checkpoint's weights, none of its own
was, load.YuE2Config = load.YuE2Config, Small
want = net(3)
full = {("model.diffusion_model." if k.startswith("nar.") else "text_encoders.") + k.split(".", 1)[1]: v.detach().clone().to(torch.bfloat16).contiguous() for k, v in want.state_dict().items()}
f = kit / "small.safetensors"
save_file(full, str(f))
torch.manual_seed(5)
first = torch.rand(1)
torch.manual_seed(5)
got = load.load_model(str(f), "cpu")
check("load_model: every weight the file's, none left without one, in bf16, and no random number drawn for it", all(torch.equal(v, full[("model.diffusion_model." if k.startswith("nar.") else "text_encoders.") + k.split(".", 1)[1]])
      and v.device.type == "cpu" and v.dtype == torch.bfloat16 for k, v in got.state_dict().items()) and len(got.state_dict()) == len(full) and torch.equal(torch.rand(1), first))
for what, change in (("a weight missing", lambda d: d.pop("text_encoders.model.layers.2.mlp.down_proj.weight")), ("a weight of another shape", lambda d: d.update({"model.diffusion_model.vae2llm.weight": torch.zeros(3, 3)})),
                     ("a weight the network lacks", lambda d: d.update({"text_encoders.model.more.weight": torch.zeros(1)}))):
    d = dict(full)
    change(d)
    save_file(d, str(f))
    try:
        load.load_model(str(f), "cpu")
        check("  refused: " + what, False, "taken")
    except (ValueError, RuntimeError) as e:
        check("  refused: " + what, True)

# ---- HERESY 3497: a whole run on the processor, two songs, the card short for a few seconds in its middle: cut, then whole again
Small.vocab_size, Small.max_position_embeddings = 512, net_.YuE2Config.max_position_embeddings
torch.manual_seed(1)
save_file({("model.diffusion_model." if k.startswith("nar.") else "text_encoders.") + k.split(".", 1)[1]: v.detach().to(torch.bfloat16).contiguous().clone() for k, v in net(2).state_dict().items()}, str(f))
Small.num_hidden_layers = 2
tale = kit / "tale"
(tale / "_ruach_cache").mkdir(parents=True)
for name, t in (("a", 1111), ("b", 3001)):
    (tale / f"{name}.txt").write_text("rock, voice\n[verse]\nla la " + name, encoding="utf-8")
    save_file({"latent": torch.randn(t, 64).to(torch.bfloat16), "dto.tokens": torch.randint(0, 400, (t,), dtype=torch.int32)}, str(tale / "_ruach_cache" / f"{name}_ruach.safetensors"),
              metadata={"filename": name + ".wav", "latent_space_version": trainer.latent_cache.VERSION})
(tale / "dataset.json").write_text(json.dumps({"tracks": [{"stem": "a", "seconds": 44.4}, {"stem": "b", "seconds": 120}]}), encoding="utf-8")


class Tok:
    def prefix_head_ids(self, style="", lyrics="", cot="off"):
        return [1 + ord(c) % 40 for c in style + lyrics]


trainer.tokenizer_from_checkpoint = lambda p: Tok()
trainer.ABC_END, trainer.MUSIC_START, trainer.MUSIC_END, trainer.CODEC_OFFSET = 60, 61, 62, 64
trainer.latent_cache.missing, trainer.latent_cache.stale = lambda *a: [], lambda *a: {}
os.environ["DEV"] = "cpu"
torch.set_num_threads(1)                                  # a network this small is slower on many
true_losses = trainer.ar_losses


def told(name, short_at=(), most=0, **more):
    """(the long song's lessons in frames, the log): the calls short_at find no memory, and any lesson over most frames"""
    calls, whole_ = [], []

    def losses(model, embeds, ids_, *a):
        calls.append(1)
        n = int((ids_ >= 64).sum())
        if len(calls) in short_at or 0 < most < n:
            raise torch.cuda.OutOfMemoryError("stand-in: no room")
        if n != 1111:
            whole_.append(n)
        return true_losses(model, embeds, ids_, *a)
    trainer.ar_losses = losses
    out = kit / name
    out.mkdir()
    (out / "config.json").write_text(json.dumps(dict({"name": "t", "out": str(out), "dataset": str(tale), "checkpoint": str(f), "steps": 12, "save_every": 12, "train_window_frames": 200, "rank": 2, "steps_per_epoch": 2, "lr": 1e-3,
                                                      "ar_loss_weight": 0.5, "ar_kl_weight": 0.2, "checkpointing": True}, **more)), encoding="utf-8")
    argv, sys.argv = sys.argv, ["train.py", str(out / "config.json")]
    said = io.StringIO()
    try:
        with contextlib.redirect_stdout(said):
            trainer.main()
    finally:
        sys.argv = argv
        trainer.ar_losses = true_losses
    return whole_, said.getvalue()


calm, _log = told("calm")
squeezed, slog = told("squeezed", short_at=range(2, 5))
check("a run never short of memory hears every song whole", calm == [3001] * 6 and "does not fit" not in _log, calm)
check("  a squeeze that passes: the song is cut in that step, climbs back a third at a time, and is whole to the run's end", min(squeezed) < 2000 and (back := squeezed[squeezed.index(min(squeezed)):]) == sorted(back) and back.count(3001) >= 2
      and "this time the music half hears the first" in slog and "from now on" not in slog, (squeezed, slog[-600:]))
tight, tlog = told("tight", most=2300)
check("  a song too long for the card: its first part every turn, one failed try each, never left out", tight == [2250] * 6 and tlog.count("this time the music half") == 6 and "left out of the step" not in tlog, (tight, tlog[-600:]))
load.YuE2Config = was

print("test_train_mem_3491: " + ("all passed" if not bad else f"{len(bad)} FAILED"))
sys.exit(1 if bad else 0)
