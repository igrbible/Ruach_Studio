"""HERESY 1794: Ruach Studio's own fine-tune in weights.py: the extra «fw» (seven merges x three quants), the part «fw» at the quant of
m-a-p's backbone here (none on a Q5_K_M install), the fetch's arguments and sizes.   python3 lab/test_fw_weights.py"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import weights  # noqa: E402
import paths  # noqa: E402   HERESY 2330: where the weights live

fails = 0


def check(what, ok, said=""):
    global fails
    fails += not ok
    print(("PASS " if ok else "FAIL ") + what + ("" if ok else f"  ({said})"))


fw = next((e for e in weights.EXTRAS if e and e["name"] == "fw"), None)
ids = [v["id"] for v in fw["variants"]] if fw else []
check("the extra «fw»: seven merges at BF16, Q8_0 and Q6_K, each its own file", len(ids) == 21 and "2.4x0.75-Q8_0" in ids and
      all(v["files"] == [str(paths.engine_gguf(f"YuE2-3B-RS-FW-{v['id']}.gguf", ".")).removeprefix("./")] for v in fw["variants"]), ids)
check("  none of them said the Studio's default any more (HERESY 2074: RS-TW 2.0x0.75 is)", not [v["id"] for v in fw["variants"] if v.get("note")], fw)
check("  a variant fetched as an extra", weights._args({"fw": "3.4x0.7-Q6_K"}) == (["--only", "none", "--fw", "3.4x0.7-Q6_K", "--yes"], "the RS-FW merge 3.4x0.7-Q6_K"),
      weights._args({"fw": "3.4x0.7-Q6_K"}))
try:
    weights._args({"fw": "2.9x0.75-BF16"}); bad = False
except ValueError:
    bad = True
check("  a merge that is not one refused (2.9 failed, never merged)", bad)
check("  the part, by its name (HERESY 3140: the Studio's default model, the 4.6B once its repo is pinned)", weights._args({"part": "fw"}) == (["--only", "fw"], "the Studio's default model"), weights._args({"part": "fw"}))
with tempfile.TemporaryDirectory() as d:
    k = Path(d)
    def put(name, data=b""):                      # HERESY 2330: an engine's GGUF where the Studio keeps it
        f = paths.engine_gguf(name, k)
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(data)
        return f
    check("no backbone here: no fine-tune part", "fw" not in weights.parts_of(k) and weights.fw_quant(k) == "", weights.parts_of(k))
    put("YuE2-3B-Q5_K_M.gguf")
    check("  a Q5_K_M install: none (there is no Q5_K_M of it)", "fw" not in weights.parts_of(k), weights.parts_of(k))
    put("YuE2-3B-Q8_0.gguf")
    check("  a Q8_0 backbone: the default at Q8_0, 3.8 GB, said and expected", weights.parts_of(k).get("fw") == "3.8 GB" and weights.fw_quant(k) == "Q8_0" and
          weights._which({"part": "fw"}, k) == ({"part": "fw"}, 3800000000), weights.parts_of(k))
    put("YuE2-3B-BF16.gguf")
    check("  BF16 beside it: the fullest, 7.2 GB", weights.parts_of(k).get("fw") == "7.2 GB" and weights.listing(k)["parts"].get("fw") == "7.2 GB", weights.parts_of(k))
    put("YuE2-3B-RS-FW-2.4x0.75-BF16.gguf", b"x")
    (k / "tmp").mkdir(); (k / "tmp" / "fetch-heresy.list").write_text("##\tfw\tRuach Studio's own fine-tune\nhere\t" + paths.ENGINE_FINETUNES + "/x\t(y)\n", encoding="utf-8")
    last = weights.listing(k)["last"]   # 25.10: _last_run keeps a list named «parts»: a function of that name was a list there (/weights said «not callable»)
    check("  the last run's part «fw» said with its size", last and last["parts"][0]["part"] == "fw" and last["parts"][0]["size"] == "7.2 GB", last)
    ex = next(e for e in weights._extras(k) if e["name"] == "fw")
    here = [v["id"] for v in ex["variants"] if v.get("here")]
    check("  a merge's file here: its variant said here, the others not", here == ["2.4x0.75-BF16"], here)
# HERESY 2074: RS-TW beside it, two merges at three quants each, 2.0x0.75's three said the Studio's default (until 3140: the 4.6B); fetched as an extra with --tw
tw = next((e for e in weights.EXTRAS if e and e["name"] == "tw"), None)
tids = [v["id"] for v in tw["variants"]] if tw else []
check("the extra «tw» (2074): 2.0x0.75 and 2.0x0.9 at BF16, Q8_0 and Q6_K, each its own file, a restart asked", len(tids) == 6 and tw["label"] == "RS-TW merge" and
      tw["restart"] is True and all(v["files"] == [str(paths.engine_gguf(f"YuE2-3B-RS-TW-{v['id']}.gguf", ".")).removeprefix("./")] for v in tw["variants"]), tids)
check("  none said the Studio's default any more (HERESY 3140: YuE2-RS-FTW-4.6B is, the extra «ftw»)", not [v["id"] for v in tw["variants"] if v.get("note")]
      and any(v.get("note") == "the Studio's default" for e in weights.EXTRAS if e and e["name"] == "ftw" for v in e["variants"]), tw)
got = weights._args({"tw": "2.0x0.75-Q8_0"}), weights._which({"tw": "2.0x0.9-Q6_K"})
check("  a variant fetched as an extra: fetch-heresy.sh --tw, its size expected", got[0] == (["--only", "none", "--tw", "2.0x0.75-Q8_0", "--yes"], "the RS-TW merge 2.0x0.75-Q8_0") and
      got[1][0] == {"extra": "tw", "variant": "2.0x0.9-Q6_K"} and round(got[1][1]) == 2900000000, got)
try:
    weights._args({"tw": "2.4x0.75-BF16"}); bad = False
except ValueError:
    bad = True
check("  RS-FW's merge refused as RS-TW's", bad)
check("the other parts as they were", all(weights.PARTS[p] for p in ("extras", "whisper", "stems", "upscale", "loras")) and "fw" not in weights.PARTS, weights.PARTS)
print(("FAILED " if fails else "all passed ") + str(fails))
sys.exit(1 if fails else 0)
