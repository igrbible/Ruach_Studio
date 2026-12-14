"""HERESY 3390 (Viktor 08.12.2026: «Если ты уверен, что всё правильно синтезировал, тогда нахрен вырезай этого говнище.»; 10.12.2026: «DDSP
вырезать следовало ещё вчера, мы с ним закончили муку.»): the DDSP instrument left the Studio as one technology, its engine, its step, its trainer
and its words. The guard: no shipped code path names it again (the lab, the builtin steps, the page's modules, the fetchers and the registries
they read, the notices), while the plugin step that shared «next» with it stays as it was. The trained instruments are archived, not shipped.
python lab/test_no_ddsp_3390.py   (each hit said with its file and line)"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
KIT = HERE.parent
WORD = re.compile(r"(?<![A-Za-z0-9+/])ddsp", re.I)   # a word, not a run of base64 (the logo's words, a vendored library)
BINARY = {".flac", ".wav", ".mp3", ".ogg", ".opus", ".png", ".jpg", ".jpeg", ".webp", ".gif", ".ico", ".gz", ".zip", ".pt", ".pth", ".npy",
          ".npz", ".bin", ".safetensors", ".onnx", ".woff", ".woff2", ".ttf", ".otf", ".sf2", ".pyc", ".so", ".dll", ".exe"}
bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got) + ")"))
    if not ok:
        bad.append(what)


def files(root):
    if root.is_file():
        yield root
        return
    for p in sorted(root.rglob("*")):
        if p.is_file() and not ({"__pycache__", ".git", "node_modules"} & set(p.parts)) and p.suffix.lower() not in BINARY:
            yield p


def hits(roots):
    seen, out, n = set(), [], 0
    for r in roots:
        if not r.exists():
            continue
        for p in files(r):
            rp = p.resolve()
            if rp in seen or rp == Path(__file__).resolve() or p.stat().st_size > 40_000_000:
                continue
            seen.add(rp)
            if WORD.search(p.name):                          # a file named after it (a licence, a step, a test) is a hit by its name alone
                out.append(f"{p.relative_to(KIT)}: its name")
            raw = p.read_bytes()
            if b"\0" in raw[:8192]:
                continue
            n += 1
            for i, line in enumerate(raw.decode("utf-8", errors="replace").splitlines(), 1):
                if WORD.search(line):
                    out.append(f"{p.relative_to(KIT)}:{i}: {line.strip()[:120]}")
    return n, out


# the lab and its builtin steps (the engine, the step, the trainer, the tests, the routes)
n, h = hits([HERE])
check(f"the lab names no DDSP ({n} files read)", n >= 300 and not h, h[:12] if h else f"only {n} files read")
# the page's modules, the catalogs and the vendored code among them
con = KIT / "build/tools/console"
n, h = hits([con])
check(f"the page's modules name no DDSP ({n} files read)", n >= 40 and not h, h[:12] if h else f"only {n} files read in {con}")
# the fetchers and the registries they read (no instrument of DDSP is fetched for anyone), the installers' own fetchers
R = KIT / "heresy"
fetch = [R / "fetch-heresy.sh", R / "fetch-ruach-loras.py", R / "weights-registry.tsv", R / "hf-revisions.txt", R / "hf-manifest.tsv",
         R / "hf-channels.tsv", R / "models-inventory.tsv", R / "tools", R / "root/launcher", KIT / "launcher", R / "root/fetch-models.sh",
         KIT / "fetch-models.sh", R / "root/download-models.sh", KIT / "download-models.sh"]
n, h = hits(fetch)
check(f"the fetchers and their registries name no DDSP ({n} files read)", n >= 20 and not h, h[:12] if h else f"only {n} files read")
# the notices: no licence carried for code that is no longer here
n, h = hits([R / "root/NOTICE", KIT / "NOTICE", R / "root/LICENSES", KIT / "LICENSES"])
check(f"NOTICE and LICENSES carry no DDSP ({n} files read)", n >= 2 and not h, h[:12] if h else f"only {n} files read")
# what the Studio tells of itself: the F1 guide in every language and the README offer no instrument that is not here
docs = [d for d in (R / "root/docs", KIT / "docs") if d.is_dir()]
guides = [g for d in docs for g in sorted(d.glob("GUIDE*.md"))]
n, h = hits(guides + [R / "root/README.md", KIT / "README.md"])
check(f"the F1 guide and the README offer no DDSP ({n} files read)", n >= 14 and not h, h[:12] if h else f"only {n} files read")
# the step list: no ddsp step; the plugin step that shared «next» with it stays as it was (dark behind «DAW: next features», its script here)
pj = HERE / "builtin_steps/ruach/plugin.json"
steps = {s.get("id"): s for s in json.loads(pj.read_text(encoding="utf-8")).get("steps", [])}
check(f"the builtin steps ({len(steps)}) hold no ddsp step and no script of it", len(steps) >= 20 and "ddsp" not in steps
      and not any(str(s.get("script", "")).lower().startswith("ddsp") for s in steps.values()), sorted(steps))
v = steps.get("vst") or {}
check("  the plugin step stays: «Plugin (VST3, LV2)», next (dark until 2.2.0), on a file, its script here",
      v.get("next") is True and v.get("label") == "Plugin (VST3, LV2)" and v.get("input") == "file" and (HERE / "builtin_steps/ruach" / str(v.get("script"))).is_file(), v)
lab = (HERE / "lab.py").read_text(encoding="utf-8")
check("  the lab still serves the plugin step's list and its knobs (GET /vst/plugins, /vst/info)", '"/vst/plugins"' in lab and '"/vst/info"' in lab)
print("test_no_ddsp_3390: " + ("all passed" if not bad else f"{len(bad)} failed"))
sys.exit(1 if bad else 0)
