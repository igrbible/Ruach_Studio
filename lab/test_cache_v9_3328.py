"""HERESY 3328 (Viktor 08.12.2026: «v4 токенизатор к хуям… вычищаем всё, что касается v4 токенизатора»): the Train room's latent cache speaks
the v9 head alone. A fresh cache says v9 in its latent_space_version; a cache of the v4 head (or one that says no head, or cannot be read) is found by
stale() and made again whole by build(remake=), the stems' codes by stems(remake=) with their sheets kept; a run never reads a file of another
dialect (load_set, read_stems refuse it by name); the Trainer's room and both fetchers name the v9 head alone. The verifier's follow-up of 09.12.2026:
a save says the codes its adapter learned, and a run never goes on from a save that does not say v9 (one made before 2.2.0 says none); a missing
v9 head or MERT is said before any model loads; the CLI names the stale files --only leaves; parity_cache compares codes within one head alone.
Models are stand-ins: CPU, no weights.
    .venv/bin/python lab/test_cache_v9_3328.py"""
import contextlib
import io
import os
import sys
import tempfile
import types
from pathlib import Path

import numpy as np
import soundfile as sf
import torch
from safetensors.torch import save_file

LAB = Path(__file__).resolve().parent
KIT = LAB.parent
sys.path.insert(0, str(LAB / "trainer"))
sys.path.insert(1, str(LAB))
import cache  # noqa: E402
import paths  # noqa: E402   HERESY 2330: where the weights live

ok = 0


def check(cond, what, detail=""):
    global ok
    if not cond:
        print("FAIL", what, detail)
        sys.exit(1)
    ok += 1
    print("PASS", what)


OLD = "yue2_tokenizer-head-joint-v4"                      # the retired head, as the caches made before 2.2.0 say it


def cache_file(path, version, T=50, tokens=None):
    meta = {"filename": os.path.basename(path).split("_ruach")[0] + ".wav", "is_audio_model": "true", "sample_rate": "48000"}
    if version:
        meta["latent_space_version"] = version
    save_file({"latent": torch.zeros(T, 64, dtype=torch.bfloat16),
               "dto.tokens": tokens if tokens is not None else torch.full((T,), 7, dtype=torch.int32)}, str(path), metadata=meta)


def track(folder, stem, seconds=2.0):
    n = int(48000 * seconds)
    sf.write(str(folder / f"{stem}.wav"), (np.random.default_rng(int(stem)).standard_normal((n, 2)) * 0.1).astype(np.float32), 48000, subtype="PCM_24")
    (folder / f"{stem}.txt").write_text("rock, guitar\n\n[Lyrics]\nla la\n", encoding="utf-8")


class FakeVAE:
    def encode(self, w):                                  # [1, 2, samples] -> [1, 64, T] at 25 frames a second
        T = w.shape[-1] * 25 // 48000
        return torch.ones(1, 64, T)


class FakeTok:
    heads = []

    def __init__(self, head_path, mert_path):
        FakeTok.heads.append(head_path)

    def to(self, device):
        return self

    def tokenize(self, w, sr):
        return torch.arange(w.shape[-1] * 25 // sr, dtype=torch.long) % 32768


# ── the head ──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
check(cache.HEAD == "tokenizer_head_joint_v9.safetensors" and cache.VERSION == "yue2_tokenizer-head-joint-v9",
      "the cache reads with the joint v9 head and says yue2_tokenizer-head-joint-v9", (cache.HEAD, cache.VERSION))
hp = cache.head_path(str(KIT))
check(hp == os.path.join(str(KIT), paths.ENGINE_TOKENIZERS, "yue2-mothersuperior-realaudio-tokenizer-v4", "tokenizer_head_joint_v9.safetensors"),
      "  in the Studio's tokenizers folder (the folder keeps its repository's name)", hp)
if os.path.isfile(hp):
    from safetensors import safe_open
    with safe_open(hp, "pt") as f:
        keys = set(f.keys())
    check({"inp.weight", "pos", "head.weight", "norm.weight"} <= keys, "  the file here is a TokenizerHead's state (semantic.py loads it as it is)", sorted(keys)[:6])
gguf_path = KIT / paths.ENGINE_TOKENIZERS / "yue2-mothersuperior-realaudio-tokenizer-v4-Q8_0.gguf"
try:
    import gguf
    name = gguf.GGUFReader(str(gguf_path)).fields["general.name"].contents() if gguf_path.is_file() else ""
except (ImportError, KeyError, OSError):
    name = ""
if name:
    check("v9 head" in name, "  the engine's tokenizer GGUF holds the same v9 head: the Trainer and the engine speak one dialect", name)

# ── what a file says ──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
with tempfile.TemporaryDirectory() as td:
    T_ = Path(td)
    cache_file(T_ / "a.safetensors", cache.VERSION)
    cache_file(T_ / "b.safetensors", OLD)
    cache_file(T_ / "c.safetensors", None)
    (T_ / "d.safetensors").write_bytes(b"x")
    (T_ / "e.safetensors").write_bytes((10 ** 12).to_bytes(8, "little") + b"{}")
    (T_ / "g.safetensors").write_bytes((2).to_bytes(8, "little") + b"[]")                       # JSON, not an object (the verifier's case)
    (T_ / "h.safetensors").write_bytes((24).to_bytes(8, "little") + b'{"__metadata__": "v9"}  ')   # its metadata not an object
    said = [cache.dialect(str(T_ / f"{k}.safetensors")) for k in "abcdefgh"]
    check(said == [cache.VERSION, OLD, "none", "unreadable", "unreadable", "unreadable", "unreadable", "unreadable"],
          "dialect(): v9, v4, «none» for a file that names no head, «unreadable» for a broken, an absurd, a missing header, one not an object", said)

# ── a set with one cache of each kind: stale() finds the old ones, build(remake=) makes them again, the v9 one untouched ───────────────────────
real_vae, real_tok = cache.load_vae, cache.SemanticTokenizer
with tempfile.TemporaryDirectory() as td:
    S = Path(td) / "set"
    C = S / "_ruach_cache"
    C.mkdir(parents=True)
    for s in ("001", "002", "003", "004"):
        track(S, s)
    cache_file(C / "001_ruach.safetensors", cache.VERSION, T=50)
    cache_file(C / "002_ruach.safetensors", OLD, T=50)
    cache_file(C / "003_ruach.safetensors", None, T=50)
    kept = (C / "001_ruach.safetensors").read_bytes()
    old = cache.stale(str(S))
    check(old == {"002": OLD, "003": "none"}, "stale(): the v4 cache and the one that names no head, not the v9 one nor the missing one", old)
    check(cache.missing(str(S)) == ["004"], "  missing() as before: only the track without a file", cache.missing(str(S)))
    words = cache.stale_words(old)
    check(words.startswith("2 caches of this set hold no v9 codes (") and "1 of the head v4" in words and "1 with no head recorded" in words
          and "made again with the v9 head" in words and cache.stale_words({"002": OLD}).startswith("1 cache of this set holds no v9 codes (1 of the head v4)"),
          "  the run says how many and of which head, and that they are made again", words)
    real_lack = cache.lacking
    cache.lacking = lambda kit: []                        # the models are stand-ins: what this machine holds is not asked here
    cache.load_vae, cache.SemanticTokenizer = (lambda ck, dev: FakeVAE()), FakeTok
    FakeTok.heads.clear()
    out = io.StringIO()
    try:
        with contextlib.redirect_stdout(out):
            n = cache.build(str(S), "ckpt", str(KIT), "cpu", sorted(set(cache.missing(str(S))) | set(old)), remake=old)
    finally:
        cache.load_vae, cache.SemanticTokenizer = real_vae, real_tok
    check(n == 3 and FakeTok.heads == [cache.head_path(str(KIT))], "build(remake=): three made (two again, one fresh), with the v9 head's file", (n, FakeTok.heads))
    check("made again with the v9 head" in out.getvalue(), "  said in the run's log", out.getvalue()[:300])
    check([cache.dialect(str(C / f"{s}_ruach.safetensors")) for s in ("001", "002", "003", "004")] == [cache.VERSION] * 4,
          "  every file of the set says v9 now: the fresh one too", [cache.dialect(str(C / f"{s}_ruach.safetensors")) for s in ("001", "002", "003", "004")])
    check((C / "001_ruach.safetensors").read_bytes() == kept, "  the v9 cache that was there is not touched")
    check(cache.stale(str(S)) == {} and cache.missing(str(S)) == [], "  nothing stale nor missing after")
    cache.load_vae, cache.SemanticTokenizer = (lambda ck, dev: FakeVAE()), FakeTok
    FakeTok.heads.clear()
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            n = cache.build(str(S), "ckpt", str(KIT), "cpu")
    finally:
        cache.load_vae, cache.SemanticTokenizer, cache.lacking = real_vae, real_tok, real_lack
    check(n == 0 and FakeTok.heads == [], "  a build with nothing to do makes nothing (no model loaded)", (n, FakeTok.heads))

    # ── a run reads one dialect only ──
    import train
    items = train.load_set(str(S), lazy="off")
    check(len(items) == 4, "load_set reads a set whose every file says v9", len(items))
    cache_file(C / "003_ruach.safetensors", OLD, T=50)
    for lazy in ("off", "on"):
        try:
            train.load_set(str(S), lazy=lazy)
            check(False, f"load_set ({lazy}) refuses a v4 cache")
        except ValueError as e:
            check("003_ruach.safetensors" in str(e) and OLD in str(e) and cache.VERSION in str(e), f"load_set (lazy {lazy}) refuses a v4 cache by its name and head", str(e))
    src = (LAB / "trainer" / "train.py").read_text(encoding="utf-8")
    check("old = latent_cache.stale(cfg[\"dataset\"])" in src and "remake=old)" in src and "latent_cache.stale_stems(cfg[\"dataset\"])" in src and "remake=old_st)" in src,
          "the run itself makes the stale ones again before it loads (train.py: stale → build, stale_stems → stems)")

# ── the stems: their codes made again with v9, their sheets kept ──────────────────────────────────────────────────────────────────────────────
with tempfile.TemporaryDirectory() as td:
    S = Path(td) / "set"
    C = S / "_ruach_cache"
    C.mkdir(parents=True)
    for s in ("001", "002"):
        track(S, s)
        cache_file(C / f"{s}_ruach.safetensors", cache.VERSION, T=50)
    save_file({"tokens_vocals": torch.zeros(50, dtype=torch.int32), "tokens_music": torch.zeros(50, dtype=torch.int32)}, str(C / "001_ruach.stems.safetensors"),
              metadata={"filename": "001.wav", "latent_space_version": cache.VERSION})
    save_file({"tokens_vocals": torch.zeros(50, dtype=torch.int32), "tokens_music": torch.zeros(50, dtype=torch.int32)}, str(C / "002_ruach.stems.safetensors"),
              metadata={"filename": "002.wav", "latent_space_version": OLD})
    for s in ("001", "002"):
        for v in cache.STEMS:
            Path(cache.stem_sheet_path(str(S), s, v, "full")).write_text(f"X:1\n% {s} {v}\n", encoding="utf-8")
    sheets_before = {p.name: p.read_bytes() for p in C.glob("*.abc")}
    old_st = cache.stale_stems(str(S))
    check(old_st == {"002": OLD}, "stale_stems(): the stems' codes of the v4 head", old_st)
    try:
        cache.read_stems(str(S), "002")
        check(False, "read_stems refuses v4 stems")
    except ValueError as e:
        check(OLD in str(e) and "002_ruach.stems.safetensors" in str(e), "read_stems refuses the v4 stems' codes by name and head", str(e))

    class FakeSep:
        made = 0

        def __init__(self, model_file_dir, output_dir, **kw):
            self.out = output_dir
            FakeSep.made += 1

        def load_model(self, model_filename):
            pass

        def separate(self, wav):
            outs = []
            for word in ("(Vocals)", "(Instrumental)"):
                p = os.path.join(self.out, f"{Path(wav).stem}_{word}.wav")
                d, sr = sf.read(wav, dtype="float32")
                sf.write(p, d, sr)
                outs.append(p)
            return outs

    pkg = types.ModuleType("audio_separator")
    mod = types.ModuleType("audio_separator.separator")
    mod.Separator = FakeSep
    pkg.separator = mod
    saved = {k: sys.modules.get(k) for k in ("audio_separator", "audio_separator.separator")}
    sys.modules["audio_separator"], sys.modules["audio_separator.separator"] = pkg, mod
    transcribed = []
    real_tr, real_trs = cache._transcriber, cache._transcribe
    cache._transcriber = lambda kit, transcriber="sheetsage2": ("exe", "gguf")
    cache._transcribe = lambda *a, **k: (transcribed.append(a[3]), (True, 9))[1]
    cache.SemanticTokenizer = FakeTok
    real_lack = cache.lacking
    cache.lacking = lambda kit: []
    FakeTok.heads.clear()
    try:
        with contextlib.redirect_stdout(io.StringIO()) as out:
            n = cache.stems(str(S), str(KIT), "full", "cpu", only=sorted(old_st), remake=old_st)
        # HERESY 3328 (the verifier of 09.12.2026): a missing MERT or v9 head is said before the separator loads, with the tracks that wait
        (C / "001_ruach.stems.safetensors").unlink()
        FakeSep.made = 0
        cache.lacking = lambda kit: [f"MERT-v2-FullSong ({paths.MISC}/MERT-v2-FullSong)"]
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                cache.stems(str(S), str(KIT), "off", "cpu")
            refused = ""
        except FileNotFoundError as e:
            refused = str(e)
    finally:
        cache.SemanticTokenizer, cache._transcriber, cache._transcribe, cache.lacking = real_tok, real_tr, real_trs, real_lack
        for k, v in saved.items():
            if v is None:
                sys.modules.pop(k, None)
            else:
                sys.modules[k] = v
    check("missing MERT-v2-FullSong" in refused and "1 track of this set needs its music codes" in refused and "Engine → Models" in refused
          and FakeSep.made == 0, "stems(): MERT or the v9 head missing is said by name before the separator loads (HERESY 3328)", (refused, FakeSep.made))
    save_file({"tokens_vocals": torch.zeros(50, dtype=torch.int32), "tokens_music": torch.zeros(50, dtype=torch.int32)}, str(C / "001_ruach.stems.safetensors"),
              metadata={"filename": "001.wav", "latent_space_version": cache.VERSION})
    check(n == 1 and FakeTok.heads == [cache.head_path(str(KIT))], "stems(remake=): the one track's stems split and tokenized again, with the v9 head", (n, FakeTok.heads))
    check(cache.dialect(str(C / "002_ruach.stems.safetensors")) == cache.VERSION and set(cache.read_stems(str(S), "002")) == set(cache.STEMS),
          "  its stems' codes say v9 and read")
    check(transcribed == [] and {p.name: p.read_bytes() for p in C.glob("*.abc")} == sheets_before, "  its sheets kept as they were: no transcription", transcribed)
    check("the stems of 1 track of this set hold no v9 codes (1 of the head v4)" in out.getvalue() and "sheet kept" in out.getvalue(), "  said in the run's log", out.getvalue()[:300])
    check(cache.stale_stems(str(S)) == {}, "  nothing stale after")

# ── the room and the fetchers name the v9 head alone; nothing shipped fetches or reads the v4 one ────────────────────────────────────────────────
tr = (LAB / "training.py").read_text(encoding="utf-8")
check('head=(P["head"] / head_v9.HEAD).is_file()' in tr and "from trainer import head_v9" in tr and cache.HEAD == "tokenizer_head_joint_v9.safetensors",
      "the Trainer's room says the head is here by the v9 head's file (head_v9.HEAD, the one the cache reads with)")
shipped = [p for p in list(LAB.glob("*.py")) + list((LAB / "trainer").glob("*.py")) if not p.name.startswith("test_")]
shipped += [KIT / "heresy" / "fetch-heresy.sh", KIT / "launcher" / "fetch_heresy.py"]
named = [str(p.relative_to(KIT)) for p in shipped if p.is_file() and "tokenizer_head_joint_v4" in p.read_text(encoding="utf-8", errors="replace")]
check(named == [], "no shipped file of the lab, the trainer or the fetchers names the v4 head", named)
sh = (KIT / "heresy" / "fetch-heresy.sh").read_text(encoding="utf-8")
check('"checkpoints/yue2-mothersuperior-realaudio-tokenizer-v4/tokenizer_head_joint_v9.safetensors" "checkpoints/yue2-mothersuperior-realaudio-tokenizer-v4/README.md"' in sh   # paths: repo
      and 'PIN_AS="$TREV" hf_into' in sh and "goldhub/Ruach_Studio_Models_v2#tokenizer-v9" in sh,
      "fetch-heresy.sh --trainer: the v9 head alone with its authors' card (README.md, its licence), at its own pin")
pins = (KIT / "heresy" / "hf-revisions.txt").read_text(encoding="utf-8")
rev = [ln.split()[1] for ln in pins.splitlines() if ln.startswith("goldhub/Ruach_Studio_Models_v2#tokenizer-v9 ")]
rows = [ln.split("\t") for ln in (KIT / "heresy" / "hf-manifest.tsv").read_text(encoding="utf-8").splitlines() if not ln.startswith("#")]
row = [r for r in rows if rev and r[:3] == ["goldhub/Ruach_Studio_Models_v2", rev[0], "checkpoints/yue2-mothersuperior-realaudio-tokenizer-v4/tokenizer_head_joint_v9.safetensors"]]   # paths: repo
check(len(row) == 1 and row[0][3] == "171278808", "  our manifest holds the v9 head at that pin, its size and SHA-256 (the guard fetches nothing it does not hold)", row)
if os.path.isfile(hp):
    import hashlib
    h = hashlib.sha256()
    with open(hp, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    check(h.hexdigest() == row[0][4], "  the copy here is that file byte for byte", h.hexdigest())

# ── the verifier's follow-up of 09.12.2026 ──────────────────────────────────────────────────────────────────────────────
# a missing v9 head or MERT: said by name with the tracks that wait, before the VAE loads (an install from before 2.2.0 holds the v4 head alone)
with tempfile.TemporaryDirectory() as td:
    lack = cache.lacking(td)
    check(len(lack) == 2 and lack[0].startswith("the tokenizer's v9 head (") and cache.HEAD in lack[0] and lack[1].startswith("MERT-v2-FullSong ("),
          "lacking(): a kit without them names the v9 head and MERT-v2-FullSong, each with its place", lack)
    S = Path(td) / "set"
    (S / "_ruach_cache").mkdir(parents=True)
    for s_ in ("001", "002"):
        track(S, s_)
    cache_file(S / "_ruach_cache" / "002_ruach.safetensors", OLD)
    loads = []
    real_vae, real_lack = cache.load_vae, cache.lacking
    cache.load_vae = lambda ck, dev: loads.append(ck) or FakeVAE()
    cache.lacking = lambda kit: [f"the tokenizer's v9 head ({paths.ENGINE_TOKENIZERS}/…)"]
    try:
        cache.build(str(S), "ckpt", td, "cpu", ["001", "002"], remake=cache.stale(str(S)))
        refused = ""
    except FileNotFoundError as e:
        refused = str(e)
    finally:
        cache.load_vae, cache.lacking = real_vae, real_lack
    check(refused.startswith("the Studio's trainer is missing the tokenizer's v9 head") and "2 tracks of this set need their music codes made" in refused
          and "Engine → Models → LoRA trainer's base" in refused and loads == [],
          "build(): the v9 head missing is said in words, the tracks counted, before the VAE loads (no bare traceback after it)", (refused, loads))
check(cache.lacking(str(KIT)) == [] or not os.path.isfile(hp), "  this Studio holds both", cache.lacking(str(KIT)))

# a save says the codes its adapter learned; a run never goes on from one that does not say v9
with tempfile.TemporaryDirectory() as td:
    T_ = Path(td)
    for name, codes in (("v9", cache.VERSION), ("old", None), ("v4", OLD)):
        save_file({"w": torch.zeros(2)}, str(T_ / f"r_{name}.safetensors"), metadata=dict({"trainer": "ruach"}, **({cache.SAVE_KEY: codes} if codes else {})))
    (T_ / "r_bad.safetensors").write_bytes(b"x")
    w = {k: cache.going_on(str(T_ / f"r_{k}.safetensors"), "R") for k in ("v9", "old", "v4", "bad")}
    check(cache.SAVE_KEY == "codes" and w["v9"] == "", "going_on(): a save that says the v9 head's codes: the run goes on", w["v9"])
    check(w["old"].startswith("R does not go on: its save r_old.safetensors names no codes: it was trained before 2.2.0, on the codes of the tokenizer's old v4 head")
          and "Start it under another name" in w["old"], "  a save from before 2.2.0 (no codes said): refused, why and what to do said", w["old"])
    check(f"learned the codes of {OLD}" in w["v4"] and "cannot be read" in w["bad"], "  a save of another head, or unreadable: refused by name", (w["v4"], w["bad"]))
src = (LAB / "trainer" / "train.py").read_text(encoding="utf-8")
check(src.count("latent_cache.SAVE_KEY: latent_cache.VERSION") == 2, "train.py: every numbered save (and resume.safetensors.raw) and the final file say codes = v9")


class Stop(Exception):
    pass


def main_with(cfg_extra, save_meta, td):
    """train.main() on a run whose last save says save_meta; stopped by a stand-in at the first cache call, else refused before it"""
    import train
    out = Path(td) / "run"
    o = out / "output" / "R"
    o.mkdir(parents=True, exist_ok=True)
    for st in (10, 20):
        save_file({"w": torch.zeros(2)}, str(o / f"R_{st:09d}.safetensors"), metadata=save_meta)
    cfgp = Path(td) / "config.json"
    cfgp.write_text(__import__("json").dumps(dict({"name": "R", "out": str(out), "dataset": str(Path(td) / "set"), "checkpoint": "ckpt"}, **cfg_extra)), encoding="utf-8")
    real_missing, argv = cache.missing, sys.argv
    reached = []
    cache.missing = lambda *a: (reached.append(1), (_ for _ in ()).throw(Stop()))[1]
    sys.argv = ["train.py", str(cfgp)]
    try:
        train.main()
        return "ran", reached
    except Stop:
        return "past the check", reached
    except ValueError as e:
        return str(e), reached
    finally:
        cache.missing, sys.argv = real_missing, argv


with tempfile.TemporaryDirectory() as td:
    said, reached = main_with({}, {"trainer": "ruach"}, td)
    check(said.startswith("R does not go on: its save R_000000020.safetensors names no codes") and reached == [],
          "train.py: a run whose last save is from before 2.2.0 is refused before any cache is made", (said, reached))
with tempfile.TemporaryDirectory() as td:
    said, reached = main_with({"resume_from": 10}, {"trainer": "ruach", "codes": OLD}, td)
    check(said.startswith("R does not go on: its save R_000000010.safetensors learned the codes of " + OLD) and reached == [],
          "  resume_from a save of the v4 head: refused alike", (said, reached))
with tempfile.TemporaryDirectory() as td:
    said, reached = main_with({}, {"trainer": "ruach", "codes": cache.VERSION}, td)
    check(said == "past the check" and reached == [1], "  a save that says v9 goes on (the run reaches its cache)", (said, reached))
check(train.going_on_from(str(Path(tempfile.gettempdir()) / "nowhere-3328"), "R", dict(train.DEFAULTS)) is None, "  a fresh run: nothing to go on from")

# the cache's command line names what --only leaves stale, never passes it over in silence (the verifier's `--only 003`)
with tempfile.TemporaryDirectory() as td:
    S = Path(td) / "set"
    (S / "_ruach_cache").mkdir(parents=True)
    for s_ in ("001", "002", "003"):
        track(S, s_)
    cache_file(S / "_ruach_cache" / "001_ruach.safetensors", OLD)
    cache_file(S / "_ruach_cache" / "002_ruach.safetensors", None)
    cache_file(S / "_ruach_cache" / "003_ruach.safetensors", cache.VERSION)
    argv, real_vae = sys.argv, cache.load_vae
    sys.argv = ["cache.py", str(S), "--only", "003", "--device", "cpu"]
    cache.load_vae = lambda ck, dev: (_ for _ in ()).throw(AssertionError("no model for --only 003: it is v9 already"))
    try:
        with contextlib.redirect_stdout(io.StringIO()) as out:
            cache.main()
    finally:
        sys.argv, cache.load_vae = argv, real_vae
    check("cache: 2 other caches of this set hold no v9 codes (001, 002), outside --only: left as they are; a run of the Trainer makes them again" in out.getvalue(),
          "cache.py --only 003: the stale 001 and 002 named, left as they are", out.getvalue())

# parity_cache compares codes within one head alone
import parity_cache  # noqa: E402
with tempfile.TemporaryDirectory() as td:
    for name, v in (("ours", cache.VERSION), ("ref4", OLD), ("ref9", cache.VERSION)):
        save_file({"latent": torch.ones(20, 64, dtype=torch.bfloat16), "dto.tokens": torch.arange(20, dtype=torch.int32)}, str(Path(td) / f"{name}.safetensors"),
                  metadata={"latent_space_version": v})
    outs = []
    for ref in ("ref4", "ref9"):
        argv = sys.argv
        sys.argv = ["parity_cache.py", str(Path(td) / "ours.safetensors"), str(Path(td) / f"{ref}.safetensors")]
        try:
            with contextlib.redirect_stdout(io.StringIO()) as out:
                parity_cache.main()
        finally:
            sys.argv = argv
        outs.append(out.getvalue())
    check(f"tokens not compared: ours say {cache.VERSION}, the reference {OLD}" in outs[0] and "tokens equal" not in outs[0] and "tokens equal 100.00 %" in outs[1],
          "parity_cache: the share of equal codes only within one head (a v4 reference: not compared, said)", outs)
print(f"{ok} passed")
