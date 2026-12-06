"""HERESY 3096: the installed weights against heresy/weights-registry.tsv. A temporary Studio folder with a small registry of its own and five files:
one with our bytes (ours), one of our size and name but other bytes (pretend once read), one of our name and another size (pretend at once, nothing
read), one shared name in its model's folders (ours by its folders), one not in the registry (unknown). The quick pass opens no file; the worker
reads each sum once and keeps it by (path, size, mtime); a changed file is read again. The real registry: well formed, every line a weight, our
repos at a revision, the stemmers' and ep317's sums from their lists.
    python3 lab/test_weights_sums_3096.py"""
import hashlib
import os
import re
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
os.environ.setdefault("CUDA_VISIBLE_DEVICES", "")
import stem_engines  # noqa: E402
import weights_sums as W  # noqa: E402
import paths  # noqa: E402

E, PV, M = paths.ENGINE, paths.ARTIST + "/Painter/vae", paths.MODELS   # the places from lab/paths.py (test_paths' guard, HERESY 2330)

bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:500] + ")"))
    if not ok:
        bad.append(what)


kit = Path(tempfile.mkdtemp(prefix="sums-3096-"))
cfg = kit / "user"
cfg.mkdir()
(kit / "heresy").mkdir()
(kit / E).mkdir(parents=True)
(kit / PV).mkdir(parents=True)
(kit / "loras" / "mine").mkdir(parents=True)
ours = b"our bytes " * 1000
same_size_other = b"not ours! " * 1000
files = {f"{E}/YuE2-3B-RS-TW-2.0x0.75-Q8_0.gguf": ours, f"{E}/YuE2-3B-RS-TW-2.0x0.75-Q6_K.gguf": same_size_other,
         f"{E}/YuE2-3B-RS-TW-2.0x0.75-BF16.gguf": b"a requant", f"{PV}/diffusion_pytorch_model.safetensors": ours[:500],
         "loras/mine/my-own.safetensors": b"mine"}
for rel, data in files.items():
    (kit / rel).write_bytes(data)
sha = lambda b: hashlib.sha256(b).hexdigest()
reg = ["# test registry", "YuE2-3B-RS-TW-2.0x0.75-Q8_0.gguf\t%d\t%s\tours\tgoldhub/YuE2-RS-Finetunes@abc\tYuE2-3B-RS-TW-2.0x0.75-Q8_0.gguf" % (len(ours), sha(ours)),
       "YuE2-3B-RS-TW-2.0x0.75-Q6_K.gguf\t%d\t%s\tours\tgoldhub/YuE2-RS-Finetunes@abc\tYuE2-3B-RS-TW-2.0x0.75-Q6_K.gguf" % (len(ours), sha(b"the real Q6_K!" * 714 + b"!!!!")),
       "YuE2-3B-RS-TW-2.0x0.75-BF16.gguf\t7166073792\t%s\tours\tgoldhub/YuE2-RS-Finetunes@abc\tYuE2-3B-RS-TW-2.0x0.75-BF16.gguf" % ("0" * 64),
       "diffusion_pytorch_model.safetensors\t500\t%s\tours\tgoldhub/Ruach_Studio_Models_v2@abc\tartist/Painter/vae/diffusion_pytorch_model.safetensors" % sha(ours[:500]),
       "diffusion_pytorch_model.safetensors\t999\t%s\tours\tgoldhub/Ruach_Studio_Models_v2@abc\tvideo/Other/vae/diffusion_pytorch_model.safetensors" % ("1" * 64)]
(kit / "heresy" / "weights-registry.tsv").write_text("\n".join(reg) + "\n", encoding="utf-8")

opened = []
real_open = open


def spy(p, *a, **k):
    if str(p).startswith(str(kit / M)) or str(p).startswith(str(kit / "loras")):
        opened.append(str(p))
    return real_open(p, *a, **k)


W.__builtins__["open"] = spy if isinstance(W.__builtins__, dict) else None
r = W.report(kit, cfg)
W.__builtins__["open"] = real_open
by = {f["path"]: f["mark"] for f in r["files"]}
check("the quick pass opens no weight file", opened == [], opened)
check("  our name at another size: pretend at once", by[f"{E}/YuE2-3B-RS-TW-2.0x0.75-BF16.gguf"] == "pretend", by)
check("  our name at our size: unread until its sum is read", by[f"{E}/YuE2-3B-RS-TW-2.0x0.75-Q8_0.gguf"] == "unread" and
      by[f"{E}/YuE2-3B-RS-TW-2.0x0.75-Q6_K.gguf"] == "unread", by)
check("  a shared name is known by its two folders and its name", by[f"{PV}/diffusion_pytorch_model.safetensors"] == "unread", by)
check("  a name not in the registry: unknown", by["loras/mine/my-own.safetensors"] == "unknown", by)
check("  the counts", r["counts"] == {"ours": 0, "pretend": 1, "unknown": 1, "unread": 3}, r["counts"])
check("  a pretend says where the original is", [f["source"] for f in r["files"] if f["mark"] == "pretend"] == ["goldhub/YuE2-RS-Finetunes@abc"], r["files"])

code, ans = W.start(kit, cfg)
check("POST: the worker starts (202)", code == 202 and ans.get("pid"), (code, ans))
code2, ans2 = W.start(kit, cfg)
check("  a second start while it runs: 409", code2 == 409 or W.report(kit, cfg)["progress"].get("finished"), (code2, ans2))
for _ in range(200):
    r = W.report(kit, cfg)
    if r["progress"].get("finished"):
        break
    time.sleep(0.05)
by = {f["path"]: f["mark"] for f in r["files"]}
check("after the worker: our bytes ours, other bytes under our name pretend, the shared name ours by its folders",
      by[f"{E}/YuE2-3B-RS-TW-2.0x0.75-Q8_0.gguf"] == "ours" and by[f"{E}/YuE2-3B-RS-TW-2.0x0.75-Q6_K.gguf"] == "pretend"
      and by[f"{PV}/diffusion_pytorch_model.safetensors"] == "ours" and by["loras/mine/my-own.safetensors"] == "unknown", by)
check("  the progress says it all read, without an error", r["progress"]["done"] == r["progress"]["total"] == 5 and not r["progress"]["error"], r["progress"])
cache = W._load(W._cache_path(cfg))
check("  each sum kept by (path, size, mtime)", len(cache) == 5 and all(len(v) == 3 and len(v[2]) == 64 for v in cache.values()), cache)
time.sleep(0.02)
(kit / f"{E}/YuE2-3B-RS-TW-2.0x0.75-Q6_K.gguf").write_bytes(b"the real Q6_K!" * 714 + b"!!!!")
r = W.report(kit, cfg)
by = {f["path"]: f["mark"] for f in r["files"]}
check("a file changed after its sum was read: unread again (its old sum not trusted)", by[f"{E}/YuE2-3B-RS-TW-2.0x0.75-Q6_K.gguf"] == "unread", by)
W.start(kit, cfg)
for _ in range(200):
    r = W.report(kit, cfg)
    if r["progress"].get("finished") and not r["running"]:
        break
    time.sleep(0.05)
by = {f["path"]: f["mark"] for f in r["files"]}
check("  read again, only it: now ours", by[f"{E}/YuE2-3B-RS-TW-2.0x0.75-Q6_K.gguf"] == "ours" and r["progress"]["total"] == 1, (by, r["progress"]))
loads, real_load = [], W._load
W._load = lambda q: (loads.append(Path(q).name), real_load(q))[1]
W.report(kit, cfg)
W._load = real_load
check("  the report reads the progress before the sums (HERESY 3279: the worker writes its last sum, then «finished»; read the other way round, "
      "«finished» could come over a sum list from before the last one, 1 run in 3 at «read again»)",
      loads.index("weights-sums.progress.json") < loads.index("weights-sums.json"), loads)

# ── the real registry ──────────────────────────────────────────────────────────────────────────────
reg = (HERE.parent / "heresy" / "weights-registry.tsv").read_text(encoding="utf-8").splitlines()
rows = [l.split("\t") for l in reg if l and not l.startswith("#")]
check("heresy/weights-registry.tsv: six fields a line, a weight's name, its bytes, a SHA-256, ours or fetched", len(rows) > 300 and all(
      len(f) == 6 and f[0].lower().endswith(W.WEIGHT) and f[1].isdigit() and re.fullmatch(r"[0-9a-f]{64}", f[2]) and f[3] in ("ours", "fetched") for f in rows), len(rows))
check("  ours come from our repos at a revision", all(re.match(r"goldhub/[\w.-]+@[0-9a-f]{12}$", f[4]) for f in rows if f[3] == "ours"))
sums = {f[2] for f in rows}
want = [s for files in list(stem_engines.WEIGHTS.values()) + list(stem_engines.BASE.values()) for _r, _n, s, *_x in files if _r.endswith((".ckpt", ".pth", ".th"))]
check("  the stemmers' weights and ep317 by their sums", all(s in sums for s in want) and "5b84f37e8d444c8cb30c79d77f613a41c05868ff9c9ac6c7049c00aefae115aa" in sums)
check("  the default backbone of ours and our decoder are there", any(f[0] == "YuE2-3B-RS-TW-2.0x0.75-Q8_0.gguf" for f in rows) and any(f[0].startswith("YuE2-VAE-RS-x3") for f in rows))
print(f"\n{len(bad)} failed" if bad else "\nall passed")
sys.exit(1 if bad else 0)
