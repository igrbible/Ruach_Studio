"""HERESY 3576: stems split elsewhere become a set of the Studio. Real files through ffmpeg, no card, no PyTorch, no take of the Library.
python3 lab/test_stems_bring_3576.py"""
import io
import json
import shutil
import sys
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import daw  # noqa: E402
import stems_bring as sb  # noqa: E402

bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:400] + ")"))
    if not ok:
        bad.append(what)


def refused(fn, word):
    try:
        fn()
    except ValueError as e:
        return word in str(e) or f"said: {e}"
    return "not refused"


def tone(hz, secs, rate=44100, amp=0.2, ch=2, fmt="WAV"):
    t = np.arange(int(secs * rate)) / rate
    x = np.repeat((amp * np.sin(2 * np.pi * hz * t))[:, None], ch, axis=1)
    b = io.BytesIO()
    sf.write(b, x, rate, format=fmt, subtype="PCM_24")
    return b.getvalue()


tmp = Path(tempfile.mkdtemp(prefix="bring-"))
try:
    G = {"03_Lead-Vox.wav": "lead_vocal", "Song - BGV.wav": "backing_vocals", "vocals.flac": "vocals", "(No Vocals) song.wav": "instrumental", "Kick.wav": "drums", "HiHat 2.wav": "drums",
         "Bass DI.wav": "bass", "E.Gtr L.wav": "guitar", "keys.wav": "piano", "Вокал.wav": "vocals", "Барабаны.wav": "drums", "Bride tomorrow.wav": "other", "what.wav": "other", "Chat.wav": "other", "Strings.wav": "other"}
    got = {k: sb.guess(k) for k in G}
    check("the first proposal by the file's name", got == G, {k: v for k, v in got.items() if G[k] != v})
    cache, bid = tmp / "cache", "0123456789abcdef"
    P = [("lead vox.wav", tone(440, 4)), ("kick.wav", tone(60, 4, amp=0.3)), ("snare.flac", tone(200, 3, fmt="FLAC")), ("bass.wav", tone(90, 4, ch=1)), ("guitar.wav", tone(330, 4, rate=48000))]
    R = [sb.part(cache, bid, i, n, b) for i, (n, b) in enumerate(P)]
    check("each file read: its length, rate and part", [(r["guess"], r["rate"]) for r in R] == [("lead_vocal", 44100), ("drums", 44100), ("drums", 44100), ("bass", 44100), ("guitar", 48000)], R)
    parts = [{"n": r["n"], "name": r["guess"]} for r in R]
    lanes0, rate, rows = sb.lay(cache, bid, parts)
    check("rates that differ meet at 48 kHz, one length for all", rate == 48000 and {len(x) for x in lanes0.values()} == {4 * 48000}, (rate, {k: len(v) for k, v in lanes0.items()}))
    check("a kick and a snare are one lane of drums; the shorter padded, and said", set(lanes0) == {"lead_vocal", "drums", "bass", "guitar"} and rows[2]["padded_s"] == 1.0, rows[2])
    check("a mono stem sounds alike on both sides", np.allclose(lanes0["bass"][:, 0], lanes0["bass"][:, 1]) and abs(np.abs(lanes0["bass"]).max() - 0.2) < 0.01, np.abs(lanes0["bass"]).max())
    mix, low = sb.mix_of(lanes0)
    d = tmp / "take"
    d.mkdir()
    sf.write(str(d / "audio.wav"), mix * 10 ** (-low / 20), rate, subtype="PCM_24")
    lanes, made = sb.lanes_of(lanes0)
    man = sb.write(d, lanes, made, rate, rows, low)
    check("the whole voice and the instrumental stand beside their parts", set(made) == {"vocals", "instrumental"} and (d / "derived/stems-own/vocals.flac").is_file(), made)
    info = daw.set_info(d, "derived/stems-own", [])
    names = [s["name"] for s in info["strips"]]
    check("the DAW opens on the parts, never on a part twice", sorted(names) == ["bass", "drums", "guitar", "lead_vocal"], names)
    S = sum(sf.read(str(d / s["path"]), always_2d=True)[0] for s in info["strips"])
    a = sf.read(str(d / "audio.wav"), always_2d=True)[0]
    check("a neutral mix of the lanes is the take again (the rest is silence)", np.abs(S - a).max() < 1e-5, np.abs(S - a).max())
    loud = {"drums": np.full((1000, 2), 0.9, np.float32), "bass": np.full((1000, 2), 0.9, np.float32)}
    m, low = sb.mix_of(loud)
    check("a sum over full scale goes down whole, by so many dB said", 5.0 < low < 5.4 and np.abs(m * 10 ** (-low / 20)).max() <= 0.986, low)
    n = sf.info(str(d / "audio.wav")).frames
    check("beside a take: a stem of another length refused in words", refused(lambda: sb.lay(cache, bid, parts, 48000, n), "from the song's very start") is True, refused(lambda: sb.lay(cache, bid, parts, 48000, n), "from the song's very start"))
    same = [p for p in parts if p["n"] != 2]
    l2, _, r2 = sb.lay(cache, bid, same, 48000, n)
    check("beside a take: stems of its length at its rate, a second set beside the first", sb.write(d, *sb.lanes_of(l2), 48000, r2)["id"] == "stems-own-2" and {len(x) for x in l2.values()} == {n}, "")
    check("the voice whole and its lead together refused", refused(lambda: sb.lay(cache, bid, [{"n": 0, "name": "lead_vocal"}, {"n": 1, "name": "vocals"}]), "same sound twice") is True)
    check("the instrumental and its drums together refused", refused(lambda: sb.lay(cache, bid, [{"n": 0, "name": "instrumental"}, {"n": 1, "name": "drums"}]), "same sound twice") is True)
    check("a part unknown refused", refused(lambda: sb.lay(cache, bid, [{"n": 0, "name": "../x"}]), "a stem is one of") is True)
    check("an address outside the uploads refused", refused(lambda: sb.part(cache, "../../etc", 0, "a.wav", P[0][1]), "no such upload") is True)
    try:
        sb.part(cache, bid, 9, "x.wav", b"not a sound at all, only words" * 50)
        got = "taken"
    except ValueError:
        got = ""
    check("a file that is no sound refused by its bytes, nothing left of it", not got and not (cache / "stems-bring" / bid / "09.wav").exists(), got)
    sb.part(cache, "fedcba9876543210", 0, "p.wav", P[0][1], held=lambda p, b: ("Pianoteq (Modartt)", "its licence"))
    l3, r3, w3 = sb.lay(cache, "fedcba9876543210", [{"n": 0, "name": "piano"}])
    check("a stem never for training marks the set made of it", bool(sb.write(d, *sb.lanes_of(l3), r3, w3).get("no_train")), "")
    import dawproject, rpp  # noqa: E401
    src, modes = [("Mix", "mix", 0)] + [(n, n, 0) for n in ("vocals", "instrumental", "lead_vocal", "drums", "vocals", "instrumental")], ["mix", "vocals", "vocals", "own", "own", "own", "own"]
    want = [True, True, True, False, False, True, True]
    check("a project for another DAW: the parts brought sound, a set split here and the sums beside them wait, muted", rpp.waiting(src, modes) == want == dawproject.waiting(src, modes), (rpp.waiting(src, modes), dawproject.waiting(src, modes)))
    # HERESY 3571: a take sung to MP3 keeps audio.mp3 alone; the lab's own function is taken out of lab.py, for lab.py itself would open the Studio's folders
    import ast
    import take_audio
    m3 = tmp / "sung-to-mp3"
    m3.mkdir()
    sf.write(str(m3 / "audio.mp3"), a, 48000, format="MP3")
    code = next(n for n in ast.parse((HERE / "lab.py").read_text(encoding="utf-8")).body if isinstance(n, ast.FunctionDef) and n.name == "stems_bring_make")
    ns = {"take_dir": lambda n: tmp / n, "CACHE": cache, "take_audio": take_audio, "Path": Path}
    exec(compile(ast.Module(body=[code], type_ignores=[]), "lab.py", "exec"), ns)
    sb.part(cache, "00112233aabbccdd", 0, "bass.wav", tone(90, sf.info(str(m3 / "audio.mp3")).frames / 48000, rate=48000))
    try:
        got = ns["stems_bring_make"]({"id": "00112233aabbccdd", "parts": [{"n": 0, "name": "bass"}], "take": m3.name})
    except (FileNotFoundError, ValueError) as e:
        got = {"set": str(e)}
    check("beside a take sung to MP3 too", got["set"] == "derived/stems-own" and (m3 / "derived/stems-own/bass.flac").is_file(), got["set"])
    sb.drop(cache, bid)
    check("the files kept are let go", not (cache / "stems-bring" / bid).exists())
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("ALL OK" if not bad else f"{len(bad)} FAILED")
sys.exit(bool(bad))
