"""HERESY 3116 (DAW Ф1 · 03): another split of the same take is heard on the same lanes. daw.set_info gives each lane the stem of the same name
from the take's other sets of stems as a version (its length and rate the take's), a branch made from that stem a version too; a stem of a name the
set has not makes no lane; the rest stays this set's (the source less its own parts as split) and says whose it is; the mixers' checks take the
other split's path as a version of its lane. On the processor, no take. python3 lab/test_daw_splits_3116.py"""
import json
import shutil
import sys
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parent))
import daw  # noqa: E402
import stem_engines as se  # noqa: E402

bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:400] + ")"))
    if not ok:
        bad.append(what)


sr, n = 8000, 8000 * 3
t = np.arange(n) / sr
tone = lambda f, a: np.vstack([a * np.sin(2 * np.pi * f * t)] * 2).T
d = Path(tempfile.mkdtemp(prefix="daw3116-"))
try:
    parts = {"vocals": tone(220, 0.2), "drums": tone(110, 0.1), "bass": tone(55, 0.1), "other": tone(440, 0.05)}
    sf.write(str(d / "audio.wav"), sum(parts.values()) + tone(880, 0.01), sr, subtype="FLOAT")

    def stems(did, mode, files, eng=None, source="the take", created="2026-11-29 10:00", seconds=None):
        sd = d / "derived" / did
        sd.mkdir(parents=True)
        for name, x in files.items():
            sf.write(str(sd / f"{name}.flac"), x if seconds is None else x[:int(seconds * sr)], sr)
        man = {"id": did, "kind": "stems", "mode": mode, "source": source, "created": created,
               "files": [{"name": k, "file": f"{k}.flac", "path": f"derived/{did}/{k}.flac"} for k in files]}
        if eng:
            man["engines"] = eng
        json.dump(man, open(sd / "manifest.json", "w", encoding="utf-8"))
        return man

    a = stems("stems-four", "four", parts)
    b = stems("stems-four-leapxe", "four", {"vocals": tone(230, 0.2), "drums": tone(115, 0.1), "bass": tone(55, 0.1)[: n - 800]}, {"voice": "leapxe"},
              created="2026-11-29 11:00")
    c = stems("stems-eight", "eight", {"lead_vocal": tone(220, 0.15), "backing_vocals": tone(220, 0.05)}, created="2026-11-29 12:00")
    stems("stems-four-x.part", "four", {"vocals": tone(240, 0.2)})            # a split still being made: no version
    cl = d / "derived" / "clean-1"
    cl.mkdir()
    sf.write(str(cl / "vocals.flac"), tone(235, 0.2), sr)
    clean = {"id": "clean-1", "kind": "clean", "created": "2026-11-29 11:30", "label": "Cleaned",
             "files": [{"name": "vocals", "file": "vocals.flac", "source": "derived/stems-four-leapxe/vocals.flac"}]}
    derived = [a, b, c, clean]

    print("the words for a split")
    check("four, no engines said: its first engines", se.label("four", None) == "four · ep317", se.label("four", None))
    check("eight with Leap Xe and the kit", se.label("eight", {"voice": "leapxe", "drums": "kit"}) == "eight · Leap Xe · SW · becruily · DrumSep",
          se.label("eight", {"voice": "leapxe", "drums": "kit"}))
    check("a set split from a file of the tree says the file", daw.split_label({"mode": "vocals", "source": "derived/upscale-1/audio.flac"}) == "vocals · ep317 · audio.flac",
          daw.split_label({"mode": "vocals", "source": "derived/upscale-1/audio.flac"}))

    print("the set's lanes with the other splits")
    info = daw.set_info(d, "derived/stems-four", derived)
    vs = {s["name"]: s["versions"] for s in info["strips"]}
    voc = [v["path"] for v in vs["vocals"]]
    check("the voice: as split, the Leap Xe split's voice, and the voice cleaned from it",
          voc == ["derived/stems-four/vocals.flac", "derived/stems-four-leapxe/vocals.flac", "derived/clean-1/vocals.flac"], voc)
    lx = vs["vocals"][1]
    check("  the other split's voice says it is one, in words", lx["id"] == "split:derived/stems-four-leapxe" and lx["label"] == "↔ four · Leap Xe"
          and lx["split"] == "derived/stems-four-leapxe", lx)
    check("the drums: the other split's drums a version", [v["path"] for v in vs["drums"]][1:] == ["derived/stems-four-leapxe/drums.flac"], vs["drums"])
    check("the bass of another length: no version (the rule of the same length stays)", len(vs["bass"]) == 1, vs["bass"])
    check("the eight split's lead and backing make no lane here, nor a version", set(vs) == {"vocals", "drums", "bass", "other"}, sorted(vs))
    check("a split still being made (.part) is not one", all(".part" not in v["path"] for x in vs.values() for v in x))
    check("the rest says whose it is", info["rest_of"] == "four · ep317", info.get("rest_of"))
    check("the other splits named for the page", [x["set"] for x in info["splits"]] == ["derived/stems-eight", "derived/stems-four-leapxe"], info["splits"])

    print("heard")
    got, _ = sf.read(daw.io.BytesIO(daw.chunk(d, info, "vocals", "derived/stems-four-leapxe/vocals.flac", 1.0, 0.5)))
    want = tone(230, 0.2)[sr:sr + sr // 2]
    check("a chunk of the other split's voice is that voice", np.abs(got - want).max() < 2e-4, np.abs(got - want).max())
    rest, _ = sf.read(daw.io.BytesIO(daw.chunk(d, info, daw.REST, "", 1.0, 0.5)))
    check("the rest is still the source less THIS set's parts (the 880 Hz the split missed)", np.abs(rest - tone(880, 0.01)[sr:sr + sr // 2]).max() < 3e-4,
          np.abs(rest - tone(880, 0.01)[sr:sr + sr // 2]).max())
    try:
        daw.chunk(d, info, "vocals", "derived/stems-eight/lead_vocal.flac", 0, 1)
        check("a stem of another name is refused as the voice's version", False, "accepted")
    except ValueError:
        check("a stem of another name is refused as the voice's version", True)

    print("from the other split's side")
    info_b = daw.set_info(d, "derived/stems-four-leapxe", derived)
    vb = {s["name"]: [v["path"] for v in s["versions"]] for s in info_b["strips"]}
    check("opened on the Leap Xe split: the first split's voice its version, and the cleaned voice (made from its own)",
          vb["vocals"] == ["derived/stems-four-leapxe/vocals.flac", "derived/stems-four/vocals.flac", "derived/clean-1/vocals.flac"], vb["vocals"])
    check("  its own bass (2.9 s) is no part of a 3 s take's set: a stem of its own set as it was (the length rule is the other splits')",
          "bass" not in vb or vb["bass"][0] == "derived/stems-four-leapxe/bass.flac", vb)
finally:
    shutil.rmtree(d, ignore_errors=True)
print(("FAIL " + str(len(bad))) if bad else "all ok")
sys.exit(1 if bad else 0)
