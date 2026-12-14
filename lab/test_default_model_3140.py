"""HERESY 3140 (Viktor 01.12.2026: «включать нашу 4.6B модель + x3 v1 декодер основными по дефолту, а также и для тех, кто обновляется на этот релиз,
попапя им инфо, что по умолчанию выбрана наша флагманская 4.6B модель»): YuE2-RS-FTW-4.6B the Studio's default. In made-up Studios only (temporary
folders; the Studio's own settings.json and user/ are never read or written):
  · lab/default_model.py: DEFAULTS, start.sh's STUDIO_DEFAULTS the same list; the update's switch once (fresh, had, switched, kept, a model gone,
    no 4.6B yet); the notice delivered once through a writer given to it;
  · start.sh in a dry run: a fresh Studio starts the 4.6B; the old default in settings.json switched and said; a model chosen otherwise kept;
  · launcher/fetch_models.py: the 4.6B first at Q8_0 (Q6_K for a Q6_K card, none at Q5_K_M) once its repo is pinned, RS-TW before;
  · lab/weights.py: the extra «ftw» with Q8_0 said the default, RS-TW no longer said so, the part «fw» at the 4.6B's size once pinned.
    python3 lab/test_default_model_3140.py"""
import io
import json
import os
import contextlib
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

LAB = Path(__file__).resolve().parent
KIT = LAB.parent
sys.path.insert(0, str(LAB))
os.environ.setdefault("CUDA_VISIBLE_DEVICES", "")
import default_model as D  # noqa: E402
import paths  # noqa: E402
import weights  # noqa: E402

bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:600] + ")"))
    if not ok:
        bad.append(what)


def put(kit, name, data=b"x"):
    f = paths.engine_gguf(D.gguf_of(name), kit)
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_bytes(data)
    return f


def rec(kit):
    return json.loads((Path(kit) / "user" / "defaults.json").read_text(encoding="utf-8")).get(D.RECORD, {})


# ── the list and the order
check("DEFAULTS: the 4.6B at Q8_0, Q6_K, BF16, then RS-TW 2.0x0.75 and RS-FW 2.4x0.75 at BF16, Q8_0, Q6_K",
      D.DEFAULTS == ("RS-FTW-4.6B-Q8_0", "RS-FTW-4.6B-Q6_K", "RS-FTW-4.6B-BF16", "RS-TW-2.0x0.75-BF16", "RS-TW-2.0x0.75-Q8_0", "RS-TW-2.0x0.75-Q6_K",
                     "RS-FW-2.4x0.75-BF16", "RS-FW-2.4x0.75-Q8_0", "RS-FW-2.4x0.75-Q6_K"), D.DEFAULTS)
for sh in (KIT / "heresy" / "root" / "start.sh", KIT / "start.sh"):
    if sh.is_file():
        line = next((ln for ln in sh.read_text(encoding="utf-8").splitlines() if ln.startswith("STUDIO_DEFAULTS=")), "")
        check(f"{sh.relative_to(KIT)}: STUDIO_DEFAULTS is DEFAULTS", line.split("=", 1)[-1].strip('"').split() == list(D.DEFAULTS), line)
check("the file names: YuE2-RS-FTW-4.6B-Q8_0.gguf, YuE2-3B-RS-TW-2.0x0.75-Q8_0.gguf, YuE2-3B-Q8_0.gguf",
      [D.gguf_of(n) for n in ("RS-FTW-4.6B-Q8_0", "RS-TW-2.0x0.75-Q8_0", "Q8_0")] == ["YuE2-RS-FTW-4.6B-Q8_0.gguf", "YuE2-3B-RS-TW-2.0x0.75-Q8_0.gguf", "YuE2-3B-Q8_0.gguf"])
check("the 4.6B's quant for the card's: Q8_0 for BF16 and Q8_0, Q6_K for Q6_K, none for Q5_K_M",
      [D.ftw_quant(q) for q in ("BF16", "Q8_0", "Q6_K", "Q5_K_M")] == ["Q8_0", "Q8_0", "Q6_K", ""])
with tempfile.TemporaryDirectory(prefix="claude-3140-") as t:
    k = Path(t)
    put(k, "RS-TW-2.0x0.75-BF16")
    check("a Studio of 2.1.0-rc3 (RS-TW here): RS-TW is its default", D.studio_default(k) == "RS-TW-2.0x0.75-BF16", D.studio_default(k))
    put(k, "RS-FTW-4.6B-BF16")
    put(k, "RS-FTW-4.6B-Q6_K")
    check("  the 4.6B at Q6_K and BF16 beside it: Q6_K before BF16", D.studio_default(k) == "RS-FTW-4.6B-Q6_K", D.studio_default(k))
    put(k, "RS-FTW-4.6B-Q8_0")
    check("  and at Q8_0: Q8_0, the default", D.studio_default(k) == "RS-FTW-4.6B-Q8_0", D.studio_default(k))

# ── the update's switch, once
def studio(settings=None, page=True, ftw=("Q8_0",), others=("RS-TW-2.0x0.75-Q8_0", "IRA-Q8_0", "Q8_0")):
    k = Path(tempfile.mkdtemp(prefix="claude-3140-"))
    for q in ftw:
        put(k, f"RS-FTW-4.6B-{q}")
    for n in others:
        put(k, n)
    if settings is not None:
        (k / "settings.json").write_text(json.dumps(settings, indent=4), encoding="utf-8")
    if page:
        (k / "user").mkdir(exist_ok=True)
        (k / "user" / "settings.json").write_text(json.dumps({"saved_at": 1700000000.5, "keys": {"yue2.theme": "night"}}), encoding="utf-8")
    return k


made = []
k = studio(page=False); made.append(k)
check("a fresh Studio (neither settings.json nor user/settings.json): «fresh», nothing to say, no notice", D.migrate(k) == "fresh" and rec(k)["did"] == "fresh"
      and D.pending(k / "user") is None and not (k / "settings.json").exists(), rec(k))
check("  once: a second start does nothing", D.migrate(k) == "", rec(k))
k = studio({"model": "RS-TW-2.0x0.75-Q8_0", "keep_loaded": False, "max_seq": 12288}); made.append(k)
did = D.migrate(k)
st = json.loads((k / "settings.json").read_text(encoding="utf-8"))
check("an update on the old default (RS-TW-2.0x0.75-Q8_0): «switched», settings.json's model the 4.6B at Q8_0, its other keys kept",
      did == "switched" and st == {"model": "RS-FTW-4.6B-Q8_0", "keep_loaded": False, "max_seq": 12288}, (did, st))
check("  the notice «switched:RS-TW-2.0x0.75-Q8_0» waits for the page", D.pending(k / "user") == ("yue2.defaultModelNotice", "switched:RS-TW-2.0x0.75-Q8_0"), D.pending(k / "user"))
check("  the start's words name both", "RS-FTW-4.6B-Q8_0 starts where RS-TW-2.0x0.75-Q8_0 did" in D.words(k, did), D.words(k, did))
check("  once: a second start changes nothing", D.migrate(k) == "" and json.loads((k / "settings.json").read_text(encoding="utf-8"))["model"] == "RS-FTW-4.6B-Q8_0")
got = []
check("  delivered once through the writer given", D.deliver(k / "user", lambda key, value: got.append((key, value))) == "switched:RS-TW-2.0x0.75-Q8_0"
      and got == [("yue2.defaultModelNotice", "switched:RS-TW-2.0x0.75-Q8_0")] and rec(k).get("delivered"), (got, rec(k)))
check("  and never again (the page sets it to «seen» or removes it)", D.deliver(k / "user", lambda key, value: got.append((key, value))) == "" and len(got) == 1
      and D.pending(k / "user") is None, got)
k = studio({"model": "RS-FW-2.4x0.75-BF16"}, ftw=("Q6_K",), others=("RS-FW-2.4x0.75-BF16",)); made.append(k)
check("the default before 2.0.6 (RS-FW 2.4x0.75), the 4.6B here at Q6_K alone: switched to RS-FTW-4.6B-Q6_K",
      D.migrate(k) == "switched" and json.loads((k / "settings.json").read_text(encoding="utf-8"))["model"] == "RS-FTW-4.6B-Q6_K", rec(k))
k = studio({"keep_loaded": True}); made.append(k)
check("no model named (the default ran): «switched:none», settings.json left as it was (the 4.6B starts by DEFAULTS)",
      D.migrate(k) == "switched" and D.pending(k / "user") == ("yue2.defaultModelNotice", "switched:none")
      and json.loads((k / "settings.json").read_text(encoding="utf-8")) == {"keep_loaded": True} and D.studio_default(k) == "RS-FTW-4.6B-Q8_0", rec(k))
k = studio(None); made.append(k)
check("no settings.json at all, the page used (user/settings.json): an update, «switched:none»", D.migrate(k) == "switched" and rec(k)["notice"] == "switched:none", rec(k))
k = studio({"model": "IRA-Q8_0"}); made.append(k)
check("a model chosen otherwise (IRA-Q8_0): «kept», settings.json untouched, the notice «offer:IRA-Q8_0»",
      D.migrate(k) == "kept" and json.loads((k / "settings.json").read_text(encoding="utf-8")) == {"model": "IRA-Q8_0"}
      and D.pending(k / "user") == ("yue2.defaultModelNotice", "offer:IRA-Q8_0"), rec(k))
k = studio({"model": "Q8_0"}); made.append(k)
check("m-a-p's own chosen (Q8_0): kept, offered", D.migrate(k) == "kept" and rec(k)["notice"] == "offer:Q8_0", rec(k))
k = studio({"model": "RS-FW-3.4x0.75-Q8_0"}); made.append(k)
check("a model named but gone (RS-FW-3.4x0.75-Q8_0 deleted): switched, as the start would start the default anyway",
      D.migrate(k) == "switched" and rec(k)["notice"] == "switched:RS-FW-3.4x0.75-Q8_0"
      and json.loads((k / "settings.json").read_text(encoding="utf-8"))["model"] == "RS-FTW-4.6B-Q8_0", rec(k))
k = studio({"model": "RS-FTW-4.6B-BF16"}, ftw=("BF16", "Q8_0")); made.append(k)
check("the 4.6B named already (BF16): «had», no notice, nothing changed",
      D.migrate(k) == "had" and D.pending(k / "user") is None and json.loads((k / "settings.json").read_text(encoding="utf-8")) == {"model": "RS-FTW-4.6B-BF16"}, rec(k))
k = studio({"model": "RS-TW-2.0x0.75-Q8_0"}, ftw=()); made.append(k)
check("no 4.6B here yet (an update's download declined): nothing recorded, the old default kept, a later start decides",
      D.migrate(k) == "" and not (k / "user" / "defaults.json").exists()
      and json.loads((k / "settings.json").read_text(encoding="utf-8"))["model"] == "RS-TW-2.0x0.75-Q8_0")
put(k, "RS-FTW-4.6B-Q8_0")
check("  the 4.6B came since: the next start switches", D.migrate(k) == "switched", rec(k))
k = studio({"model": "RS-TW-2.0x0.75-Q8_0"}); made.append(k)
(k / "settings.json").write_text("{ broken", encoding="utf-8")
check("a settings.json that does not read: nothing changed, nothing recorded (the engine says what is wrong)",
      D.migrate(k) == "" and (k / "settings.json").read_text(encoding="utf-8") == "{ broken" and not (k / "user" / "defaults.json").exists())

# ── start.sh in a dry run over a made-up Studio (as lab/test_engine_kind_3109.py does it)
START_SH = next((p for p in (KIT / "heresy" / "root" / "start.sh", KIT / "start.sh") if p.is_file()), None)
PATHS_SH = next((p for p in (KIT / "heresy" / "root" / "launcher" / "paths.sh", KIT / "launcher" / "paths.sh") if p.is_file()), None)


def script(p, body):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("#!/bin/bash\n" + body, encoding="utf-8")
    p.chmod(0o755)


def dry_studio(settings, page=True):
    root = Path(tempfile.mkdtemp(prefix="claude-3140 startsh "))
    made.append(root)
    (root / "start.sh").write_text(START_SH.read_text(encoding="utf-8"), encoding="utf-8")
    (root / "launcher").mkdir()
    (root / "launcher" / "paths.sh").write_text(PATHS_SH.read_text(encoding="utf-8"), encoding="utf-8")
    (root / "lab").mkdir()
    for n in ("engine_kind.py", "default_model.py", "paths.py"):
        shutil.copy2(LAB / n, root / "lab" / n)
    for n in ("venv_check.py", "migrate_models.py"):
        (root / "lab" / n).write_text("import sys\nsys.exit(0)\n", encoding="utf-8")
    (root / "lab" / "gpu_guard.py").write_text("print(0)\n", encoding="utf-8")
    for n in ("RS-FTW-4.6B-Q8_0", "RS-TW-2.0x0.75-Q8_0", "IRA-Q8_0", "Q8_0"):
        put(root, n)
    for f in (Path(paths.at(paths.ENGINE_VAE, root)) / "YuE2-Vae-F32.gguf", root / "build" / "tools" / "public" / "index.html", root / "VERSION"):
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text("x", encoding="utf-8")
    (root / "tmp").mkdir()
    (root / "outputs").mkdir()
    script(root / "build" / "build" / "yue-server", "exit 0\n")
    script(root / "fakebin" / "nvidia-smi", 'case "$*" in *-L*) echo "GPU 0: NVIDIA GeForce RTX 3090 (UUID: GPU-x)";; '
                                            '*query-gpu*) echo "NVIDIA GeForce RTX 3090, 1000, 24576, 8.6";; esac\nexit 0\n')
    if settings is not None:
        (root / "settings.json").write_text(json.dumps(settings), encoding="utf-8")
    if page:
        (root / "user").mkdir(exist_ok=True)
        (root / "user" / "settings.json").write_text('{"saved_at": 1, "keys": {}}', encoding="utf-8")
    e = {k: v for k, v in os.environ.items() if k not in ("YUE2_ENGINE", "GGML_BACKEND", "YUE2CPP_GPU", "YUE2CPP_BATCH", "YUE2CPP_QUANT", "CUDA_VISIBLE_DEVICES")}
    e.update(PATH=f"{root / 'fakebin'}:{e.get('PATH', '')}", YUE2CPP_DRY_RUN="1", NO_COLOR="1", RUACH_CUDA_HOME=str(root / "no-cuda"), HOME=str(root))
    r = subprocess.run(["bash", str(root / "start.sh")], capture_output=True, text=True, env=e, timeout=120, cwd=str(root))
    return root, r.returncode, r.stdout + r.stderr


if START_SH and PATHS_SH and sys.platform != "win32":
    root, code, out = dry_studio(None, page=False)
    check("start.sh, a fresh Studio: the 4.6B at Q8_0 starts, nothing said of a switch",
          code == 0 and "--model RS-FTW-4.6B-Q8_0=" in out and "default is now" not in out and rec(root)["did"] == "fresh", out[-600:])
    root, code, out = dry_studio({"model": "RS-TW-2.0x0.75-Q8_0", "keep_loaded": True})
    check("start.sh, an update on the old default: switched, said, the 4.6B starts, settings.json says it",
          code == 0 and "--model RS-FTW-4.6B-Q8_0=" in out and "the Studio's default is now YuE2-RS-FTW-4.6B" in out
          and json.loads((root / "settings.json").read_text(encoding="utf-8")) == {"model": "RS-FTW-4.6B-Q8_0", "keep_loaded": True}, out[-600:])
    root, code, out = dry_studio({"model": "IRA-Q8_0"})
    check("start.sh, a model chosen otherwise: kept and started, said, the 4.6B offered",
          code == 0 and "--model IRA-Q8_0=" in out and "your choice, IRA-Q8_0, is kept" in out and rec(root)["notice"] == "offer:IRA-Q8_0", out[-600:])
else:
    print("  skip  start.sh (not here, or Windows)")

# ── launcher/fetch_models.py: what an install asks for
sys.path.insert(0, str(KIT / "launcher"))
import fetch_models as fm  # noqa: E402
calls = []


def fake_plan(entries):
    calls.append(list(entries))
    return [("get", 1, e[0], e[1], e[2], e[3], e[4]) for e in entries], (len(entries), len(entries), -1)


fm.plan = fake_plan


def asked(argv):
    calls.clear()
    with contextlib.redirect_stdout(io.StringIO()):
        fm.main(argv + ["--plan"])
    return [(e[0], e[2]) for e in calls[-1]]


real_revs = os.environ.get("HF_REVS")
with tempfile.TemporaryDirectory(prefix="claude-3140-") as t:
    pins = Path(t) / "hf-revisions.txt"
    pins.write_text("goldhub/YuE2-RS-FTW-4.6B_v2 0123456789abcdef0123456789abcdef01234567\n", encoding="utf-8")
    os.environ["HF_REVS"] = str(pins)
    try:
        check("its repo pinned, a Q8_0 card: the 4.6B at Q8_0 from goldhub/YuE2-RS-FTW-4.6B_v2 first, then m-a-p's backbone and the decoders",
              asked(["--quant", "Q8_0"])[0] == ("goldhub/YuE2-RS-FTW-4.6B_v2", "YuE2-RS-FTW-4.6B-Q8_0.gguf")
              and not any("RS-TW" in p for _, p in asked(["--quant", "Q8_0"])), asked(["--quant", "Q8_0"]))
        check("  a BF16 card: the 4.6B at Q8_0 (BF16 is offered beside it)", asked(["--quant", "BF16"])[0][1] == "YuE2-RS-FTW-4.6B-Q8_0.gguf", asked(["--quant", "BF16"]))
        check("  a Q6_K card: at Q6_K", asked(["--quant", "Q6_K"])[0][1] == "YuE2-RS-FTW-4.6B-Q6_K.gguf", asked(["--quant", "Q6_K"]))
        check("  Q5_K_M: no 4.6B (none below Q6_K), m-a-p's backbone", not any("FTW" in p for _, p in asked(["--quant", "Q5_K_M"])), asked(["--quant", "Q5_K_M"]))
        pins.write_text("", encoding="utf-8")
        if fm.rev(fm.FTW) == "main":                 # the Studio's own heresy/hf-revisions.txt does not pin it yet either
            check("its repo not pinned: RS-TW 2.0x0.75, as before", asked(["--quant", "Q8_0"])[0][1] == "YuE2-3B-RS-TW-2.0x0.75-Q8_0.gguf", asked(["--quant", "Q8_0"]))
        else:
            print("  skip  its repo not pinned (heresy/hf-revisions.txt pins it now)")
    finally:
        if real_revs is None:
            os.environ.pop("HF_REVS", None)
        else:
            os.environ["HF_REVS"] = real_revs

# ── lab/weights.py: Engine → Models and LoRAs
ftw = next((e for e in weights.EXTRAS if e and e["name"] == "ftw"), None)
check("the extra «ftw»: Q8_0 (the Studio's default), Q6_K and BF16, each its file in the backbones' folder (paths.ENGINE_YUE2), a restart asked",
      ftw and [v["id"] for v in ftw["variants"]] == ["Q8_0", "Q6_K", "BF16"] and ftw["restart"]
      and [v["id"] for v in ftw["variants"] if v.get("note") == "the Studio's default"] == ["Q8_0"]
      and all(v["files"] == [paths.ENGINE_YUE2 + f"/YuE2-RS-FTW-4.6B-{v['id']}.gguf"] for v in ftw["variants"]), ftw)
check("  fetched as fetch-heresy.sh --ftw", weights._args({"ftw": "BF16"}) == (["--only", "none", "--ftw", "BF16", "--yes"], "the YuE2-RS-FTW-4.6B BF16"),
      weights._args({"ftw": "BF16"}))
tw = next(e for e in weights.EXTRAS if e and e["name"] == "tw")
check("  RS-TW no longer said the Studio's default", not [v for v in tw["variants"] if v.get("note")], tw["variants"][:2])
with tempfile.TemporaryDirectory(prefix="claude-3140-") as t:
    k = Path(t)
    put(k, "Q8_0")
    check("the part «fw» before the 4.6B's repo is pinned here: RS-TW's size (3.8 GB at Q8_0)", weights.parts_of(k).get("fw") == "3.8 GB", weights.parts_of(k))
    (k / "heresy").mkdir()
    (k / "heresy" / "hf-revisions.txt").write_text("goldhub/YuE2-RS-FTW-4.6B_v2 0123456789abcdef0123456789abcdef01234567   # a test pin\n", encoding="utf-8")
    check("  once pinned: the 4.6B's, 4.9 GB at Q8_0", weights.ftw_pinned(k) and weights.parts_of(k).get("fw") == "4.9 GB", weights.parts_of(k))
    put(k, "BF16")
    check("  a BF16 backbone: still the 4.6B at Q8_0, 4.9 GB", weights.parts_of(k).get("fw") == "4.9 GB", weights.parts_of(k))
    k2 = Path(t) / "q6"
    put(k2, "Q6_K")
    (k2 / "heresy").mkdir()
    (k2 / "heresy" / "hf-revisions.txt").write_text((k / "heresy" / "hf-revisions.txt").read_text(encoding="utf-8"), encoding="utf-8")
    check("  a Q6_K backbone: the 4.6B at Q6_K, 3.8 GB", weights.parts_of(k2).get("fw") == "3.8 GB", weights.parts_of(k2))

for d in made:
    shutil.rmtree(d, ignore_errors=True)
print(f"\n{'FAIL' if bad else 'ok'}: {len(bad)} failed")
sys.exit(1 if bad else 0)
