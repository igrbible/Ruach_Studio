"""HERESY 3095 (Viktor 28.11.2026: «в попапе апдейтов подумай уведомление по дополнительным моделям…»): weights.py's OPTIONAL, each opt-in part by the
release that first brought it and what it unlocks, and GET /weights → optional with its size and whether it is here. No model runs, nothing fetched:
a temporary Studio folder, empty, then with every stemmers file at its size (sparse).
    python3 lab/test_optional_parts_3095.py"""
import os
import re
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
os.environ.setdefault("CUDA_VISIBLE_DEVICES", "")
import paths  # noqa: E402
import stem_engines  # noqa: E402
import weights  # noqa: E402

bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:400] + ")"))
    if not ok:
        bad.append(what)


VER = re.compile(r"^\d+\.\d+\.\d+(?:-rc\d+)?$")
check("every opt-in part is a part the lab fetches, with the release it came in, a label and what it unlocks",
      all(k in weights.PARTS and VER.match(o["since"]) and o["label"] and len(o["unlocks"]) > 20 for k, o in weights.OPTIONAL.items()), weights.OPTIONAL)
check("  the stemmers part since 2.1.0-rc4, the first release after 2.1.0-rc3", weights.OPTIONAL.get("stemmers", {}).get("since") == "2.1.0-rc4")
check("  no part that comes with every install is called optional", not ({"stems", "extras", "whisper", "upscale", "loras", "nam"} & set(weights.OPTIONAL)))

kit = Path(tempfile.mkdtemp(prefix="optional-3095-"))
o = {x["part"]: x for x in weights.optional_parts(kit)}
check("an empty Studio: the stemmers part said, not here, at its size", o.get("stemmers", {}).get("here") is False and o["stemmers"]["size"] == weights.PARTS["stemmers"]
      and o["stemmers"]["label"] == "Stemmer engines", o)
root = paths.at(paths.REFINER_SEPARATION, kit)
allf = [f for files in list(stem_engines.WEIGHTS.values()) + list(stem_engines.BASE.values()) for f in files]
for i, (rel, size, *_r) in enumerate(allf):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "wb") as h:
        h.truncate(size - 1 if i == 0 else size)            # the first one byte short
check("  one file a byte short: still not here", weights.optional_parts(kit)[0]["here"] is False)
with open(root / allf[0][0], "wb") as h:
    h.truncate(allf[0][1])
check("  every file at its size: here", weights.optional_parts(kit)[0]["here"] is True)
check("GET /weights says them (listing → optional)", "optional" in weights.listing(kit) and weights.listing(kit)["optional"][0]["part"] == "stemmers")

page = (HERE.parent / "build" / "tools" / "console" / "heresy-updates.js").read_text(encoding="utf-8")
check("the page reads optional, compares the release it came in with the one before the update, and offers Engine → Models",
      "w.optional" in page and "newer(o.since, from)" in page and "Open Engine → Models" in page and "Don't show again" in page)
print(f"\n{len(bad)} failed" if bad else "\nall passed")
sys.exit(1 if bad else 0)
