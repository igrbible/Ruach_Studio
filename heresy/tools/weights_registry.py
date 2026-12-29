"""HERESY 3096 (Viktor 28.11.2026: «в новый срез Студии регистратуру с SHA-256 суммами на каждый чекпоинт, который использует наш код»; «оригинал —
goldhub/…, SHA-256 такой-то, чужие перекванты не наши»): heresy/weights-registry.tsv, every weight file our code fetches or that we made, with its
bytes, SHA-256 and where it comes from. Built from what we hold already, nothing downloaded:
  · our goldhub repos of the Studio (Ruach_Studio_*, YuE2-*) at the head of each (Hugging Face's own LFS metadata: the sums the root SHA256SUMS of each repo lists), «ours»;
  · heresy/hf-manifest.tsv (every goldhub file at each pin the Studio fetches), «ours»;
  · lab/stem_engines.py (the stemmers' weights from their authors, held to their sums), «fetched»;
  · lab/ai_detect.py (the AI detector's weights from their authors at pinned revisions, held to their sums), «fetched»;
  · launcher/fetch_heresy.py's ROFORMER (BS-Roformer ep317, from its authors' release), «fetched».
A file of ours in a repository that is not open to everybody bears a seventh column, «private» (HERESY 3565): the Radio says the names of published
models only. A file of ours seen at several pins is one line per (name, sum). The lab's check of installed weights (lab/weights_sums.py) reads this file.
    python3 heresy/tools/weights_registry.py            write heresy/weights-registry.tsv
    python3 heresy/tools/weights_registry.py --offline  without Hugging Face (the manifest and the lists only)"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "heresy" / "weights-registry.tsv"
WEIGHT = (".gguf", ".safetensors", ".pt", ".pth", ".ckpt", ".th", ".bin", ".onnx", ".nam")
rows = {}                                              # (name, sha) → [bytes, origin, source]
# HERESY 3370: the pins the Studio fetches (heresy/hf-revisions.txt), as «repo@rev[:12]». A file of ours seen at several pins takes the pin named
# here, not the first the manifest lists: 3326's rebuild put the 4.6B's six lines back on 418b271, though 3195 had moved its pin to 63f5fcc.
PINNED = set()
for _l in (ROOT / "heresy" / "hf-revisions.txt").read_text(encoding="utf-8").splitlines():
    _f = _l.split()
    if len(_f) >= 2 and not _f[0].startswith("#") and len(_f[1]) >= 12:
        PINNED.add(f"{_f[0].split('#')[0]}@{_f[1][:12]}")
STUDIO = __import__("re").compile(r"Ruach_Studio|YuE2")


def put(path, size, sha, origin, source):
    name = path.rsplit("/", 1)[-1]
    if not name.lower().endswith(WEIGHT) or len(sha) != 64:
        return
    k = (name, sha.lower())
    if (k not in rows or (rows[k][1] != "ours" and origin == "ours")
            or (origin == "ours" and source in PINNED and rows[k][2] not in PINNED)):   # HERESY 3370
        rows[k] = [int(size), origin, source, path]


# 1 · the manifest
for line in (ROOT / "heresy" / "hf-manifest.tsv").read_text(encoding="utf-8").splitlines():
    if not line or line.startswith("#"):
        continue
    repo, rev, path, size, sha = line.split("\t")[:5]
    put(path, size, sha, "ours", f"{repo}@{rev[:12]}")

# 2 · the stemmers' weights and ep317, from their authors
sys.path.insert(0, str(ROOT / "lab"))
import stem_engines  # noqa: E402
for table in (stem_engines.WEIGHTS, stem_engines.BASE):
    for (stage, engine), files in table.items():
        for rel, size, sha, urls, _lic in files:
            put(rel, size, sha, "fetched", urls[0] if urls else f"stem_engines {stage}={engine}")
import ai_detect  # noqa: E402   HERESY 3150: the AI detector's weights (SONICS, the ensemble's fakeprint and version head, LAION-CLAP music), from their authors
for files in ai_detect.WEIGHTS.values():
    for rel, size, sha, urls, _lic in files:
        put("refiner/detector/" + rel, size, sha, "fetched", urls[0])
sys.path.insert(0, str(ROOT / "heresy" / "root" / "launcher"))
try:
    import fetch_heresy  # noqa: E402
    for f in getattr(fetch_heresy, "ROFORMER", []):
        if f.get("sha"):
            put(f["name"], f["size"], f["sha"], "fetched", (f.get("urls") or ["BS-Roformer ep317"])[0])
except Exception as e:                                 # said, never a quiet gap
    print("  fetch_heresy.ROFORMER not read:", e)

# 3 · every goldhub repo at its head, from Hugging Face's own LFS metadata
# HERESY 3565: the repositories not open to everybody. Without Hugging Face what the registry said last still stands
SHUT = {f[4].split("@")[0] for f in (ln.split("\t") for ln in (OUT.read_text(encoding="utf-8").splitlines() if OUT.is_file() else [])) if "private" in f[6:]}
if "--offline" not in sys.argv:
    SHUT = set()
    os.environ.setdefault("HF_HOME", str(Path.home() / "Documents/AI/HF_HOME"))
    from huggingface_hub import HfApi
    api = HfApi()
    for r in api.list_models(author="goldhub"):
        if not STUDIO.search(r.id):                    # the Studio's repos; Viktor's language-model quants are not the Studio's to check
            print(f"  {r.id}: not the Studio's, left out")
            continue
        info = api.model_info(r.id, files_metadata=True)
        if info.private:
            SHUT.add(r.id)
        n = 0
        for s in info.siblings:
            if s.lfs and s.rfilename.endswith(WEIGHT):
                put(s.rfilename, s.lfs.size, s.lfs.sha256, "ours", f"{r.id}@{info.sha[:12]}")
                n += 1
        print(f"  {r.id} @ {info.sha[:12]}: {n} weights" + (" · private" if r.id in SHUT else ""))

head = ("# HERESY 3096 · the weights registry: every checkpoint Ruach Studio's code fetches or that we made, by file name, bytes and SHA-256, and where it\n"
        "# comes from (repo@revision, or its authors' address). «ours»: from our goldhub repos (the original; a requant or copy by anyone else is not ours,\n"
        "# whatever its name); «fetched»: another author's file, the copy the Studio was checked with. Written by heresy/tools/weights_registry.py; read by\n"
        "# lab/weights_sums.py (Engine → Models and LoRAs → Installed weights). Never edited by hand.\n"
        "# «private» at a line's end: its repository is not open to everybody, and the Radio does not say its name (HERESY 3565).\n"
        "# name\tbytes\tsha256\torigin\tsource\tpath\n")
body = "".join(f"{name}\t{v[0]}\t{sha}\t{v[1]}\t{v[2]}\t{v[3]}" + ("\tprivate" if v[1] == "ours" and v[2].split("@")[0] in SHUT else "") + "\n" for (name, sha), v in sorted(rows.items(), key=lambda kv: (kv[0][0].lower(), kv[0][1])))
OUT.write_text(head + body, encoding="utf-8")
print(f"{OUT.relative_to(ROOT)}: {len(rows)} lines, {sum(1 for v in rows.values() if v[1] == 'ours')} ours, {sum(1 for v in rows.values() if v[1] == 'fetched')} fetched")
