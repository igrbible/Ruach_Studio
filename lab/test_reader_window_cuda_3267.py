"""HERESY 3267 (the PLAN's Narrator item «CUDA: потоковая сессия, Q6_K и Q8_0 в окне, окно 32 768 для целых глав… ждёт окна на картах»): Drama 3's
window on a whole 3090, without a card. The engine: a tier with window_ctx starts its server with that context (kept in bounds) and, on CUDA with
stream, in audio.cpp's streaming session; a tier without them, the Intel card's and the processor's exactly as before. The lab: a window run placed
on a CUDA card in a tier that takes the whole card reads in the card's own window (32 768 rows, history 24 576, the codec streamed, at least the
banks in RAM measured for its quant, a worker of its own); a shared card's tier, the Intel card, the processor and an engine without the key keep
the window of 2698; tier_pick picks a whole-card tier only when a card has room for it; the manifest reaches the lab; the take's note says it.
    .venv/bin/python lab/test_reader_window_cuda_3267.py"""
import importlib.util
import json
import re
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))
spec = importlib.util.spec_from_file_location("drama_engine", LAB / "reader_engines" / "drama3" / "engine.py")
E = importlib.util.module_from_spec(spec)
spec.loader.exec_module(E)
import reader as r  # noqa: E402
import note_words as NW  # noqa: E402
fails = 0


def check(name, ok, detail=""):
    global fails
    fails += not ok
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else "  (" + str(detail)[:600] + ")"))


def cfg(device, t):
    h = {"device": device, "vk": 0, "threads": 8, "model": Path("m.gguf"), "cel": int(t.get("cel", 16)), "opts": {}}
    E.window_of_tier(h, t, device)
    m = E.config(h, 1)["models"][0]
    return m["mode"], m["session_options"]["fish_drama3.context_length"], h.get("fcap")


print("the engine")
check("CUDA without the window: offline, 4096 rows, no frame cap (as before)", cfg("cuda", {}) == ("offline", 4096, None), cfg("cuda", {}))
check("  CUDA with the window of 2698: offline, 16 384 rows, 2048 frames (as before)", cfg("cuda", {"window": True}) == ("offline", 16384, 2048), cfg("cuda", {"window": True}))
check("  a whole 3090's window: streaming, 32 768 rows, 2048 frames", cfg("cuda", {"window": True, "window_ctx": 32768, "stream": True}) == ("streaming", 32768, 2048),
      cfg("cuda", {"window": True, "window_ctx": 32768, "stream": True}))
check("  window_ctx kept between 16 384 and 65 536", cfg("cuda", {"window": True, "window_ctx": 999999})[1] == 65536 and cfg("cuda", {"window": True, "window_ctx": 1000})[1] == 16384)
check("  the Intel card: streaming as since 2516, 16 384 in the window, 4096 without (unchanged)",
      cfg("xpu", {"window": True}) == ("streaming", 16384, 2048) and cfg("xpu", {}) == ("streaming", 4096, None), (cfg("xpu", {"window": True}), cfg("xpu", {})))
check("  the processor never streams, a stream key or not", cfg("cpu", {"stream": True})[0] == "offline" and cfg("cpu", {"window": True, "stream": True})[0] == "offline")

print("the lab's tier for a window run")
r.H["kit"] = str(LAB.parent)                               # the manifest's Python and models looked for there, nothing written
eng = r._engine_of(LAB / "reader_engines" / "drama3", False)
for t in eng["tiers"]:
    t["ready"] = True                                        # the route's choice, whether or not this machine holds every quant
wc = eng.get("window_cuda") or {}
check("Drama 3's manifest reaches the lab: the card's window 32 768, history 24 576, streamed, its banks for Q6_K and Q8_0, the window of 2698 kept",
      wc.get("context") == 32768 and wc.get("history_rows") == 24576 and wc.get("stream") is True and wc["cel"].get("Q6_K", 0) >= 16 and wc["cel"].get("Q8_0", 0) >= 20
      and eng["window"] == {"context": 16384, "frames": 2048, "history_rows": 8192, "piece_chars": 1200}, (wc, eng["window"]))
ts = {t["id"]: t for t in eng["tiers"]}
t, w = r.window_tier(eng, ts["q8"], "cuda")
check("  Q8_0 taking the whole card: a worker of its own, 32 768 asked and streamed, banks at least the measured, its history 24 576",
      t["id"] == "q8+window32768" and t["window"] is True and t["window_ctx"] == 32768 and t["stream"] is True and t["cel"] == max(ts["q8"]["cel"], wc["cel"]["Q8_0"])
      and t["need_mb"] == ts["q8"]["need_mb"] and w["history_rows"] == 24576 and w["context"] == 32768 and w["stream"] is True, (t, w))
t, w = r.window_tier(eng, ts["quality"], "cuda")
check("  Q6_K taking the whole card: the same, its own banks", t["id"] == "quality+window32768" and t["cel"] == max(ts["quality"]["cel"], wc["cel"]["Q6_K"]) and w["context"] == 32768, (t, w))
for tid, dev, why in (("ram", "cuda", "a shared card's tier (all banks in RAM, 7.4 GB)"), ("mid-q6", "cuda", "a tier beside another job (15 GB)"),
                      ("arc-q4", "xpu", "the Intel card"), ("cpu", "cpu", "the processor")):
    t, w = r.window_tier(eng, ts[tid], dev)
    check(f"  {why}: the window of 2698 as before", t["id"] == tid + "+window" and "window_ctx" not in t and "stream" not in t and t["cel"] == ts[tid]["cel"] and w == eng["window"], (t, w))
t, w = r.window_tier(dict(eng, window_cuda=None), ts["q8"], "cuda")
check("  an engine without the key: as before", t["id"] == "q8+window" and w == eng["window"], (t, w))
check("  no tier (an engine without tiers): nothing to change", r.window_tier(eng, None, "cuda") == (None, eng["window"]))

print("the route: a whole card only when a card has room for it")
room = {"free": {}}


def free_gpu(need, why="", only=None, claim=True, unload=True, held=None):
    for c, mb in sorted(room["free"].items()):
        if (only is None or only == c) and mb >= need:
            return c, mb
    raise RuntimeError("no room")


r.H.update(free_gpu=free_gpu)
r._ram_gb = lambda: 180.0
room["free"] = {0: 24000}
pk = r.tier_pick(eng, "auto-quality", "auto")
t, w = r.window_tier(eng, pk["tier"], pk["tier"]["device"])
check("an empty 3090: Auto picks a whole-card tier there and the window run reads in its 32 768", pk["card"] == 0 and pk["tier"]["need_mb"] >= wc["card_mb"] and w["context"] == 32768, (pk, w))
room["free"] = {0: 9000, 1: 8000}
pk = r.tier_pick(eng, "auto-quality", "auto")
t, w = r.window_tier(eng, pk["tier"], pk["tier"]["device"])
check("  the cards shared (9 and 8 GB free): Auto picks a shared tier and the window of 2698", pk["tier"]["need_mb"] < wc["card_mb"] and w == eng["window"], (pk["tier"]["id"], w))
room["free"] = {}
pk = r.tier_pick(eng, "auto-quality", "auto")
t, w = r.window_tier(eng, pk["tier"], pk["tier"]["device"])
check("  no card with room: the processor and the window of 2698", pk["card"] == "cpu" and w == eng["window"], (pk["card"], w))

print("the take's note")
ui_en = NW.w("en", "windowCard", 32768)
ui_ru = NW.w("ru", "windowCard", 32768)
check("windowCard in English and in the page's language, the rows in it", ui_en == "a whole card's window: 32768 rows, the codec streamed" and "32768" in ui_ru and ui_ru != ui_en, (ui_en, ui_ru))
src = (LAB / "reader.py").read_text(encoding="utf-8")
check("  the note says it only for a run read in the card's window (its window streamed)", 'NW.w(ui, "windowCard", run["window"]["context"]) if (run.get("window") or {}).get("stream")' in src)

print(f"\n{'FAIL' if fails else 'ok'}: {fails} failed")
sys.exit(1 if fails else 0)
