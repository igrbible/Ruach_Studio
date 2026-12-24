"""HERESY 3277 (the night's leftover of 04.12.2026: «Строка скачки файла тренера 4.6B. В скачке Студии её нет. У тебя файл лежит жёсткой ссылкой,
публичный пользователь кладёт его руками»): the 4.6B's own trainer file is a variant of the Trainer's base in Engine → Models, «ftw-bf16», fetched by
fetch-heresy.sh and its Windows twin from goldhub/YuE2-RS-FTW-4.6B_v2 at its pin into models/comfy/checkpoints/, where lab/training.py reads it for a
run on YuE2-RS-FTW-4.6B, held to our manifest's size and SHA-256 at that pin. The 3B's two variants as they were. Offline, nothing downloaded.
    .venv/bin/python lab/test_trainer_ftw_fetch_3277.py"""
import importlib.util
import re
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent
KIT = LAB.parent
sys.path.insert(0, str(LAB))
import paths  # noqa: E402
import training  # noqa: E402
import weights  # noqa: E402

ok = 0


def check(cond, what, detail=""):
    global ok
    if not cond:
        print("FAIL", what, detail)
        sys.exit(1)
    ok += 1
    print("PASS", what)


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


import trainer_bases  # noqa: E402   HERESY 3491
CKPT = trainer_bases.BASES["YuE2-RS-FTW-4.6B"]["ckpt"]
FILE = CKPT["bf16"]
INC = "comfyui/" + FILE                                   # paths: repo
REPO = "goldhub/YuE2-RS-FTW-4.6B_v2"
V2 = "goldhub/Ruach_Studio_Models_v2"

# ── the Models card: a third variant of the Trainer's base, the 3B's two untouched ─────────────────────────────────────
e = next(x for x in weights.EXTRAS if x and x["name"] == "trainer")
ids = [v["id"] for v in e["variants"]]
check(ids == ["bf16", "int8", "ftw-bf16"], "the Trainer's base offers bf16, int8 and ftw-bf16, in that order", ids)
v = e["variants"][2]
check(v["files"] == [paths.COMFY + "/checkpoints/" + FILE, paths.MISC + "/MERT-v2-FullSong/model.safetensors", weights.TRAINER_HEAD],
      "ftw-bf16 is here when the trainer file lab/training.py reads for the 4.6B (trainer_bases.py), MERT-v2-FullSong and the v9 head are (HERESY 3328)", v["files"])
check(v.get("label") == "YuE2-RS-FTW-4.6B bf16" and v["size"] == "12.5 GB" and "goldhub/YuE2-RS-FTW-4.6B_v2" in v["note"] and "CC BY-NC-SA 4.0" in v["note"],
      "its row names the model, 12.5 GB with MERT and the tokenizer head, its repo and licence", v)
check([x["files"][0] for x in e["variants"][:2]] == [paths.COMFY + "/checkpoints/yue2_3b_bf16.safetensors", paths.COMFY + "/checkpoints/yue2_3b_int8_convrot.safetensors"],
      "the 3B's bf16 and int8 as before")
args, what = weights._args({"trainer": "ftw-bf16"})
check(args == ["--only", "none", "--trainer", "ftw-bf16", "--yes"] and what == "the LoRA trainer's base YuE2-RS-FTW-4.6B bf16",
      "a fetch of it is fetch-heresy.sh --trainer ftw-bf16, said «the LoRA trainer's base …» (no longer «loRA»)", (args, what))
check(weights._args({"trainer": "int8"})[1] == "the LoRA trainer's base int8" and weights._args({"backbone": "BF16"})[1] == "the backbone BF16",
      "the other names as they were, «LoRA» kept whole")
try:
    weights._args({"trainer": "ftw-int8"})
    check(False, "a variant not offered is refused")
except ValueError as x:
    check("bf16, int8, ftw-bf16" in str(x), "a variant not offered is refused, the three named", str(x))
tiers = {t["id"]: t for t in weights.TIERS}
check("trainer" in tiers, "(the LoRA Trainer tier is there)")
weights._biggest_card_mb = lambda: 24576
check(weights._picks(KIT, "trainer")[0][0] == ("trainer", "ftw-bf16" if weights._biggest_card_mb() >= 23000 else "int8"), "the Trainer tier takes the 4.6B's on a 24 GB card, the 3B's int8 below (3281: Viktor's word of 04.12.2026, «База у Тренера по умолчанию - 4.6B»)")

# ── where it lands: the map knows the 4.6B repo's comfyui/ for the trainer files only ──────────────────────────────────
check(paths.hf_place(INC) == ("comfyui/", paths.COMFY + "/checkpoints"), f"comfyui/<trainer file> lands in {paths.COMFY}/checkpoints/", paths.hf_place(INC))
check(paths.new_of("comfyui/" + CKPT["int8"]) == paths.COMFY + "/checkpoints/" + CKPT["int8"], "its int8 twin would too")
check(paths.new_of("comfyui/comfyui-yue2-depth-from-checkpoint.patch") is None and "comfyui" not in paths.OLD_TOPS,
      "nothing else of comfyui/ has a place, and no 2.0.6 folder is moved by it")
sh = (KIT / "launcher" / "paths.sh").read_text(encoding="utf-8")
check("'^comfyui/(yue2_rs_ftw_[^/]*\\.safetensors)$'" in sh, "launcher/paths.sh carries the same rule (lab/paths.py --sh)")

# ── the pin: our manifest holds the file at the 4.6B repo's pin, and the registry says the same bytes ──────────────────
twin = load("fetch_heresy_3277", KIT / "launcher" / "fetch_heresy.py")
pin = twin.pin(REPO, KIT)
check(re.fullmatch(r"[0-9a-f]{40}", pin) is not None, f"{REPO} is pinned in heresy/hf-revisions.txt", pin)
rows = [ln.rstrip("\n").split("\t") for ln in (KIT / "heresy" / "hf-manifest.tsv").read_text(encoding="utf-8").splitlines() if not ln.startswith("#")]
row = [r for r in rows if r[:3] == [REPO, pin, INC]]
check(len(row) == 1 and row[0][3] == "9813444956" and re.fullmatch(r"[0-9a-f]{64}", row[0][4]),
      f"heresy/hf-manifest.tsv holds {INC} at the pin, 9 813 444 956 bytes and its SHA-256 (the guard fetches nothing it does not hold)", row)

# ── both fetchers: the 4.6B's file from its own repo, the MERT and the head from v2 as for the 3B ───────────────────────
twin.ON_WIN = True
a, steps = twin.plan(["--only", "none", "--trainer", "ftw-bf16", "--yes"], KIT)
into = [s for s in twin.flat(steps) if s["op"] == "into"]
HEAD9 = "checkpoints/yue2-mothersuperior-realaudio-tokenizer-v4/tokenizer_head_joint_v9.safetensors"   # paths: repo · HERESY 3328: the v9 head alone
CARD9 = "checkpoints/yue2-mothersuperior-realaudio-tokenizer-v4/README.md"   # paths: repo · and its authors' card (CC BY-NC 4.0)
check([(s["repo"], s["inc"]) for s in into] == [(REPO, [INC]), (V2, ["checkpoints/MERT-v2-FullSong/*"]), (V2, [HEAD9, CARD9])],   # paths: repo
      "the Windows twin: the trainer file from the 4.6B's repo, MERT-v2-FullSong and the tokenizer's v9 head with its card from v2", [(s["repo"], s["inc"]) for s in into])
check(into[2]["pin_as"] == twin._pin_line(KIT / "heresy" / "hf-revisions.txt", V2 + "#tokenizer-v9") and re.fullmatch(r"[0-9a-f]{40}", into[2]["pin_as"] or ""),
      "  the head at its own pin (v2#tokenizer-v9)", into[2])
check(twin.place(into[0]["inc"]) == ("comfyui/", paths.COMFY + "/checkpoints") and into[0]["what"] == f"{paths.COMFY}/checkpoints/{FILE} (YuE2-RS-FTW-4.6B)",
      f"  into {paths.COMFY}/checkpoints/, said by its place and its model", into[0])
heads = [s for s in twin.flat(steps) if s["op"] == "asked"]
check(heads and heads[0]["title"] == "The LoRA trainer's base: YuE2-RS-FTW-4.6B's own trainer file (bf16)", "  asked as the 4.6B's own", heads[:1])
a3, s3 = twin.plan(["--only", "none", "--trainer", "bf16", "--yes"], KIT)
i3 = [s for s in twin.flat(s3) if s["op"] == "into"]
check(i3[0]["repo"] == V2 and i3[0]["inc"] == ["checkpoints/comfy/checkpoints/yue2_3b_bf16.safetensors"] and i3[0]["what"].endswith("(Comfy-Org/YuE2)"),   # paths: repo
      "  the 3B's bf16 as before: Comfy-Org's YuE2 from v2", i3[0])
try:
    twin.plan(["--only", "none", "--trainer", "4.6b", "--yes"], KIT)
    check(False, "the twin refuses another value")
except twin.Usage as x:
    check("bf16, int8 or ftw-bf16" in str(x), "  the twin refuses another value, the three named", str(x))
bash = (KIT / "heresy" / "fetch-heresy.sh").read_text(encoding="utf-8")
blk = bash[bash.index('if [ -n "$TRAINER" ]; then'):]
blk = blk[:blk.index("\nfi\n")]
SH_CASE = "ftw-bf16) T_FILE=checkpoints/yue2_rs_ftw_4.6b_bf16.safetensors; T_INC=" + INC   # paths: repo
check(SH_CASE in blk and "T_REPO=goldhub/YuE2-RS-FTW-4.6B_v2; T_FROM=YuE2-RS-FTW-4.6B" in blk
      and 'hf_into "${RS_COMFY#"$ROOT"/}/$T_FILE ($T_FROM)" $T_REPO "$T_INC"' in blk and "--trainer takes bf16, int8 or ftw-bf16" in blk,
      "fetch-heresy.sh: the same file, repo, place and words")
# the registry last (HERESY 3328's verifier: a red here, as since 3326's rebuild, hid the fetchers' checks above it)
sha = row[0][4]
reg = [ln.split("\t") for ln in (KIT / "heresy" / "weights-registry.tsv").read_text(encoding="utf-8").splitlines() if ln.startswith(FILE + "\t")]
reg = [r for r in reg if len(r) > 4 and r[4] == f"{REPO}@{pin[:12]}"]   # HERESY 3436: v1's row of the same name stays beside it (one line per name and sum)
check(len(reg) == 1 and reg[0][1] == "9813444956" and reg[0][2] == sha and reg[0][3] == "ours" and reg[0][4] == f"{REPO}@{pin[:12]}" and reg[0][5] == INC,
      "the weights registry names it ours, the same bytes and SHA-256 from the same pin (Installed weights holds the copy here to it)", reg)
print(f"{ok} passed")
