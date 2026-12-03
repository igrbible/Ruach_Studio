"""HERESY 3216: an import that says never for training keeps saying it. A Pianoteq render brought in through /import (a FLAC whose comment tag the
Studio wrote: «ruach:no-train · Pianoteq (Modartt) · its licence: not for training a neural network», Modartt's licence §1.2 f) lost its mark, so it
could enter a training set. Here, in a temporary Studio, no lab server: the tagged FLAC imported plainly carries the mark on its meta (with its
provenance, by and why from the tag), its request and its audio.wav's own tag, as no_train.of_file and training.py read them; a FLAC with no tag is
not marked; a WAV whose take card says no_train is marked on a plain import too (the card's own import stays behind its switch).
    python3 lab/test_import_no_train_3216.py"""
import importlib.util
import io
import json
import shutil
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
fails = 0


def check(what, ok, said=""):
    global fails
    fails += not ok
    print(("PASS " if ok else "FAIL ") + what + ("" if ok else f"  ({said})"))


def wav_bytes():
    b = io.BytesIO()
    w = wave.open(b, "wb")
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(48000)
    w.writeframes(b"\x00\x01" * 2 * 48000)
    w.close()
    return b.getvalue()


tmp = Path(tempfile.mkdtemp(prefix="imp3216-"))
spec = importlib.util.spec_from_file_location("lab_under_test", HERE / "lab.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)
lab.OUTPUTS = tmp / "outputs"
lab.USER_DIR = tmp / "user"
lab.USER_DIR.mkdir(parents=True)
(lab.USER_DIR / "settings.json").write_text("{}")
import no_train  # noqa: E402
import take_card  # noqa: E402

try:
    (tmp / "plain.wav").write_bytes(wav_bytes())
    said = no_train.comment("Pianoteq (Modartt)", "its licence: not for training a neural network")   # as note_lanes._write_version tags a render
    for name, extra in (("render.flac", ["-metadata", "comment=" + said]), ("clean.flac", [])):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(tmp / "plain.wav"), "-c:a", "flac"] + extra + [str(tmp / name)], check=True)

    out = lab.import_track("render.flac", "Steinway render", (tmp / "render.flac").read_bytes())
    d = lab.OUTPUTS / out["name"]
    meta = json.loads((d / "meta.json").read_text(encoding="utf-8"))
    req = json.loads((d / "request.json").read_text(encoding="utf-8"))
    prov = meta.get("provenance") or {}
    check("a Pianoteq render's FLAC imported plainly: its meta marked never for training, by and why from its tag",
          meta.get("no_train") is True and prov.get("by") == "Pianoteq (Modartt)" and prov.get("why") == "its licence: not for training a neural network", meta)
    check("  its request marked too, and the import's answer says so", req.get("no_train") is True and out.get("no_train") is True, (req, out))
    check("  its audio.wav carries the mark in its own comment tag (a copy carried anywhere still says it)", no_train.MARK in no_train._tag(d / "audio.wav"),
          no_train._tag(d / "audio.wav"))
    check("  the take and its audio refused by the checks training.py asks", bool(no_train.of_take(d)) and bool(no_train.of_file(d / "audio.wav")))

    out = lab.import_track("clean.flac", "Clean render", (tmp / "clean.flac").read_bytes())
    d = lab.OUTPUTS / out["name"]
    meta = json.loads((d / "meta.json").read_text(encoding="utf-8"))
    req = json.loads((d / "request.json").read_text(encoding="utf-8"))
    check("a FLAC with no such tag: nothing marked anywhere", not meta.get("no_train") and not req.get("no_train") and "no_train" not in out and
          no_train.of_file(d / "audio.wav") is None, (meta, req, out))

    card = json.dumps({"schema": take_card.SCHEMA, "studio": "2.2.0", "take": "20261203-pianoteq", "title": "Carded",
                       "meta": {"no_train": True}, "recipe": {"no_train": True}})
    body = take_card.embed(wav_bytes(), "wav", card, {})
    out = lab.import_track("carded.wav", "Carded", body)
    d = lab.OUTPUTS / out["name"]
    meta = json.loads((d / "meta.json").read_text(encoding="utf-8"))
    req = json.loads((d / "request.json").read_text(encoding="utf-8"))
    check("a WAV whose take card says no_train, imported plainly (cards off): marked on meta, request and audio, said as the card's",
          meta.get("no_train") is True and req.get("no_train") is True and (meta.get("provenance") or {}).get("by") == "another Studio's take card" and
          no_train.MARK in no_train._tag(d / "audio.wav") and "card" not in out, (meta, req, out))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("FAILED" if fails else "all passed")
sys.exit(1 if fails else 0)
