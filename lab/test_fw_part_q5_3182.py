"""HERESY 3182 (the 2.1.0 Windows soak, round 1, 02.12.2026: on a CPU VM Engine → Models titled the part «fw» «Ruach Studio's own fine-tune: RS-TW
2.0x0.75, the Studio's default» and said it all here with no row, though no RS-TW was there and the Studio's default is YuE2-RS-FTW-4.6B since
3140): the part as heresy/fetch-heresy.sh and its Python twin, launcher/fetch_heresy.py's fwpart(), say it in made-up Studios, offline (the shell's
pinned lists from fixtures, the twin's checker stubbed), --check --only fw, both twins line for line, and the title naming what
lab/default_model.py starts there:
  a Q5_K_M machine (no BF16, Q8_0 or Q6_K backbone)   m-a-p's YuE2-3B Q5_K_M, its row here; no RS-TW, no 4.6B
  no backbone at all                                   m-a-p's YuE2-3B, not here yet, its row missing
  a Q5_K_M machine with a 4.6B asked for (--ftw Q6_K)  the 4.6B Q6_K, its row at its pin (DEFAULTS starts it)
  a Q8_0 backbone with the 4.6B Q8_0, a Q6_K one without it   as before 3140 made them: the 4.6B, here and missing
    .venv/bin/python lab/test_fw_part_q5_3182.py"""
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

LAB = Path(__file__).resolve().parent
KIT = LAB.parent
sys.path.insert(0, str(LAB))
import default_model  # noqa: E402
import paths  # noqa: E402

bad, good = [], []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:900] + ")"))
    (good if ok else bad).append(what)


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


twin = load("fetch_heresy_fw_part", KIT / "launcher" / "fetch_heresy.py")
FTW = default_model.FTW_REPO
VERDICT = re.compile(r"^(here|differs|missing|fetched|unknown|failed) {3,6}\S")   # a verdict row, not the sum line («here 1 · …»)
TITLE_Q5 = "The Studio's default model: m-a-p's YuE2-3B Q5_K_M (no YuE2-RS-FTW-4.6B or fine-tune below Q6_K)"
TITLE_NONE = "The Studio's default model: m-a-p's YuE2-3B (not here yet: the install brings it)"


class Stub(twin.Fetch):
    """the twin with its checker on the files here (no network) and no download at all"""

    def __init__(self, *a, **k):
        super().__init__(*a, wait=0, **k)
        self.guarded = []

    def expect(self, repo, rev, d, args):
        inc = args[args.index("--include") + 1:] if "--include" in args else args[args.index("--files") + 1:]
        want = [Path(d) / i for i in inc if "*" not in i]
        if want and all(w.is_file() for w in want):
            return 0, "complete"
        listed = [n for n in FIXTURE.get(repo, {})]
        if not any(n in listed for n in inc):
            return 1, f"incomplete {repo} @ {rev[:12]}: no files matched {' '.join(inc)}\n"
        return 1, f"incomplete {repo} @ {rev[:12]}: {len(inc)} problem(s) in {len(inc)} expected file(s)\n" + "".join(f"  {m}: missing\n" for m in inc)

    def guard(self, args):
        self.guarded.append(args)
        return 1

    def hf_program(self):
        return "hf"

    def landing(self, *a, **k):
        return []


FIXTURE = {}


def studio(files, listed):
    """a made-up Studio: these GGUFs (name: bytes) in their rooms, the pins as the Studio's, the 4.6B's pinned list as given (name: bytes)"""
    global FIXTURE
    k = Path(tempfile.mkdtemp(prefix="fw-part-q5-"))
    (k / "heresy").mkdir()
    (k / "tmp").mkdir()
    (k / "fx").mkdir()
    os.symlink(KIT / "heresy" / "fetch-heresy.sh", k / "heresy" / "fetch-heresy.sh")
    shutil.copyfile(KIT / "heresy" / "hf-revisions.txt", k / "heresy" / "hf-revisions.txt")
    os.symlink(KIT / "tools", k / "tools")
    os.symlink(KIT / "launcher", k / "launcher")
    for name, n in files.items():
        p = paths.engine_gguf(name, k)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(b"x" * n)
    FIXTURE = {FTW: dict(listed)}
    for repo, names in (FIXTURE | {"goldhub/YuE2-RS-Finetunes": {}}).items():
        (k / "fx" / (repo.replace("/", "__") + ".json")).write_text(
            json.dumps({"siblings": [{"rfilename": n, "size": s} for n, s in names.items()]}), encoding="utf-8")
    return k


def part(lines):
    """the part «fw»: its title and its verdict rows"""
    try:
        i = next(n for n, ln in enumerate(lines) if ln.endswith("(--only fw)"))
    except StopIteration:
        return None, []
    rows = []
    for ln in lines[i + 1:]:
        if ln.endswith(")") and "(--only " in ln:
            break
        if VERDICT.match(ln):
            rows.append(re.sub(r"\s+$", "", ln))
    return lines[i][:-len(" (--only fw)")], rows


def shell(k):
    env = dict(os.environ, YUE2_HF_EXPECTED=str(k / "fx"), YUE2_HF_CACHE_READONLY="1", NO_COLOR="1")
    p = subprocess.run(["bash", str(k / "heresy" / "fetch-heresy.sh"), "--check", "--only", "fw"], capture_output=True, text=True, env=env, timeout=300,
                       stdin=subprocess.DEVNULL)
    return part(p.stdout.splitlines()), p


def python(k):
    out = io.StringIO()
    _a, steps = twin.plan(["--check", "--only", "fw"], k)
    f = Stub(k, "check", False, listing=False, out=out)
    f.steps(steps)
    f.finish()
    return part(out.getvalue().splitlines()), f


Y = paths.ENGINE_YUE2
PIN = twin.pin(FTW, KIT)
check("the 4.6B's repo is pinned in heresy/hf-revisions.txt (the cases below read it so)", PIN != "main", PIN)
TAG = f"({FTW} @ {PIN[:7]})"

cases = [
    ("a Q5_K_M machine: m-a-p's YuE2-3B Q5_K_M, its row here",
     {"YuE2-3B-Q5_K_M.gguf": 5}, {}, "",
     (TITLE_Q5, [f"here      {Y}/YuE2-3B-Q5_K_M.gguf (m-a-p's YuE2-3B, the Studio's default here) (the install's, at this machine's quant)"])),
    ("no backbone at all: m-a-p's YuE2-3B not here yet, its row missing",
     {}, {}, "",
     (TITLE_NONE, [f"missing   {Y} (m-a-p's YuE2-3B) (no backbone here: the install brings the one this machine takes)"])),
    ("a Q5_K_M machine with the 4.6B Q6_K asked for: the 4.6B, its row at its pin",
     {"YuE2-3B-Q5_K_M.gguf": 5, "YuE2-RS-FTW-4.6B-Q6_K.gguf": 7}, {"YuE2-RS-FTW-4.6B-Q6_K.gguf": 7, "YuE2-RS-FTW-4.6B-Q8_0.gguf": 9}, "RS-FTW-4.6B-Q6_K",
     ("The Studio's default model: YuE2-RS-FTW-4.6B Q6_K", [f"here      {Y}/YuE2-RS-FTW-4.6B-Q6_K.gguf (YuE2-RS-FTW-4.6B, the Studio's default) {TAG}"])),
    ("a Q8_0 backbone with the 4.6B Q8_0 here: as 3140 made it",
     {"YuE2-3B-Q8_0.gguf": 5, "YuE2-RS-FTW-4.6B-Q8_0.gguf": 9}, {"YuE2-RS-FTW-4.6B-Q8_0.gguf": 9}, "RS-FTW-4.6B-Q8_0",
     ("The Studio's default model: YuE2-RS-FTW-4.6B Q8_0", [f"here      {Y}/YuE2-RS-FTW-4.6B-Q8_0.gguf (YuE2-RS-FTW-4.6B, the Studio's default) {TAG}"])),
]
for what, files, listed, default, (title, rows) in cases:
    k = studio(files, listed)
    try:
        (st, sr), p = shell(k)
        (pt, pr), f = python(k)
        check("fetch-heresy.sh · " + what, (st, sr) == (title, rows), {"title": st, "rows": sr, "rc": p.returncode, "err": p.stderr[-600:]})
        check("fetch_heresy.py · " + what, (pt, pr) == (title, rows) and not f.guarded, {"title": pt, "rows": pr, "guarded": f.guarded})
        check("  the title names what lab/default_model.py starts there (" + (default or "none of DEFAULTS: the card's m-a-p quant") + ")",
              default_model.studio_default(k) == default and (default.replace("RS-FTW-4.6B-", "YuE2-RS-FTW-4.6B ") in title if default else "m-a-p's YuE2-3B" in title),
              default_model.studio_default(k))
        check("  no RS-TW or RS-FW named where none can come", not any("RS-TW" in x or "RS-FW" in x for x in [st, pt] + sr + pr))
    finally:
        shutil.rmtree(k, ignore_errors=True)

# a Q6_K backbone without the 4.6B, its repo listing it: the 4.6B Q6_K missing, as 3140 made it (a part a Fetch brings)
k = studio({"YuE2-3B-Q6_K.gguf": 5}, {"YuE2-RS-FTW-4.6B-Q6_K.gguf": 7})
try:
    (st, sr), p = shell(k)
    (pt, pr), f = python(k)
    check("a Q6_K backbone without the 4.6B: both twins title the 4.6B Q6_K and say it missing, alike",
          st == pt == "The Studio's default model: YuE2-RS-FTW-4.6B Q6_K" and len(sr) == len(pr) == 1 and sr[0].startswith(f"missing   {Y}/YuE2-RS-FTW-4.6B-Q6_K.gguf")
          and pr[0].startswith(f"missing   {Y}/YuE2-RS-FTW-4.6B-Q6_K.gguf"), {"sh": (st, sr), "py": (pt, pr)})
finally:
    shutil.rmtree(k, ignore_errors=True)

# the words the page shows for the two new titles, in each of its languages (Engine → Models translates a part's title by its catalog)
CONSOLE = KIT / "build" / "tools" / "console"
langs = sorted(p.name[len("heresy-i18n-"):-3] for p in CONSOLE.glob("heresy-i18n-*.js"))
missing = [f"{lang}: {t[:40]}" for lang in langs for t in (TITLE_Q5, TITLE_NONE) if json.dumps(t, ensure_ascii=False) + ":" not in (CONSOLE / f"heresy-i18n-{lang}.js").read_text(encoding="utf-8")]
check(f"both new titles in each of the page's {len(langs)} catalogs", len(langs) >= 12 and not missing, missing)

print(f"{len(good)} passed, {len(bad)} failed")
sys.exit(1 if bad else 0)
