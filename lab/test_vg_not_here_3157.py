#!/usr/bin/env python3
"""HERESY 3157: MiniMax H3 or SeedVR2 not here is said before a card is asked for. On a studio of its own in a temporary folder (never this
Studio's): the words name what is missing and Engine → Models and LoRAs; shoot() and start() raise them as a FileNotFoundError (the lab's 404);
with the files in place the words are gone; the lab's 🎬 and upscale routes ask before their cards (their code read in order). The processor only.
  .venv/bin/python lab/test_vg_not_here_3157.py"""
import os
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import h3_shots  # noqa: E402
import paths  # noqa: E402
import upscale_shots  # noqa: E402
from h3rt.files import needed  # noqa: E402

G, R, X = ("\033[32m", "\033[31m", "\033[0m") if sys.stdout.isatty() else ("", "", "")
passed = failed = 0


def check(name, ok, detail=""):
    global passed, failed
    passed += bool(ok)
    failed += not ok
    print(f"  {G + 'PASS' if ok else R + 'FAIL'}{X}  {name}" + (f"  ({detail})" if detail and not ok else ""))


def raised(fn):
    try:
        fn()
    except FileNotFoundError as e:
        return str(e)
    except Exception as e:  # noqa: BLE001
        return f"{type(e).__name__}: {e}"
    return ""


kit = Path(tempfile.mkdtemp(prefix="claude-vg3157-"))
os.environ.pop("LAB_ART_PY", None)
try:
    print("nothing here")
    w = h3_shots.not_here(kit)
    check("MiniMax H3: its words name the missing files and Engine → Models and LoRAs, no command line",
          w.startswith("MiniMax H3 is not here: ") and "minimax_h3_fl2va_pruned_int8_convrot.safetensors" in w and w.endswith("(Engine → Models and LoRAs fetches them)")
          and "fetch-heresy" not in w, w)
    check("shoot() raises the same words as a FileNotFoundError, before it reads the plan", raised(lambda: h3_shots.shoot(kit, "none", 0, "a shot")) == w)
    u = upscale_shots.not_here(kit, "7b")
    check("SeedVR2: its words the same way", u.startswith("SeedVR2 is not here: ") and "seedvr2_ema_7b_sharp_fp16.safetensors" in u and u.endswith("fetches them)"), u)
    check("a model that is none of ours: no words here (start() says what is wrong)", upscale_shots.not_here(kit, "9b") == ""
          and "ValueError" in raised(lambda: upscale_shots.start(kit, "none", [0], "9b")))
    check("start() raises SeedVR2's words as a FileNotFoundError", raised(lambda: upscale_shots.start(kit, "none", [0], "3b")) == upscale_shots.not_here(kit, "3b"))

    print("the files in place")
    py = kit / "art-python"
    py.write_text("")
    os.environ["LAB_ART_PY"] = str(py)
    for f in needed(paths.at(paths.VIDEO_H3, kit)):
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text("")
    check("MiniMax H3 here: no words", h3_shots.not_here(kit) == "", h3_shots.not_here(kit))
    sr = paths.at(paths.SEEDVR2, kit)
    sr.mkdir(parents=True, exist_ok=True)
    for f in (upscale_shots.MODELS["3b"]["dit"], "ema_vae_fp16.safetensors"):
        (sr / f).write_text("")
    rt_ok = (upscale_shots.RT / "inference_cli.py").is_file()
    check("SeedVR2 3B here: no words; 7B sharp still missing: its own words", (upscale_shots.not_here(kit, "3b") == "" or not rt_ok)
          and "seedvr2_ema_7b_sharp_fp16" in upscale_shots.not_here(kit, "7b"), (upscale_shots.not_here(kit, "3b"), upscale_shots.not_here(kit, "7b")))

    print("the lab's routes ask before their cards")
    src = (HERE / "lab.py").read_text(encoding="utf-8")
    a = src.index('if url.path in ("/video/shoot", "/video/shoot-cancel"')
    b = src.index('if url.path == "/video/cuts"', a)
    shoot = src[a:b]
    check("🎬: h3_shots.not_here before the cards and the offer to wait", 0 < shoot.find("h3_shots.not_here(KIT)") < shoot.find('data.get("hw") == "wait"')
          < shoot.find("more_gpus(need, most=3"), shoot[:200])
    a = src.index('if url.path in ("/video/upscale", "/video/upscale-cancel")')
    b = src.index('if url.path in ("/video/frames", "/video/frames-cancel"', a)
    up = src[a:b]
    check("Upscale: upscale_shots.not_here before the cards and the offer to wait", 0 < up.find("upscale_shots.not_here(KIT") < up.find('data.get("hw") == "wait"')
          < up.find("cards = up_cards()"), up[:200])
    check("the lab answers a FileNotFoundError with 404 and its words", "except FileNotFoundError as e:\n            self.send(404" in src)
finally:
    shutil.rmtree(kit, ignore_errors=True)
print(f"\ntest_vg_not_here_3157  {passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
