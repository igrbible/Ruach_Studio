"""HERESY 3089 (Viktor 28.11.2026: «В Drama 3 мы так и не решили проёбы с клонированием голоса. Займись этим дотошно»): a narration in a voice
cast with a clip reads EVERY piece from that clip and its words, no longer from its first piece's sound (the anchor, a clone of the clone);
the anchor stays where no clip is cast (a narration in the engine's own voice, a dialog's speaker with none), and a scene's piece holds
nothing. reader.piece_ref alone, then a run through the real worker on the processor with a made-up engine that writes down the reference
of each piece. HERESY 3090: reader.measure hears a man's voice whose recording lost its low end at his own pitch, not pYIN's octave.
    .venv/bin/python lab/test_reader_piece_ref_3089.py"""
import base64
import io
import json
import re
import sys
import tempfile
import threading
import time
from pathlib import Path

import numpy as np
import soundfile as sf

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import collection  # noqa: E402
import reader as r  # noqa: E402

ok = 0


def check(cond, what):
    global ok
    assert cond, what
    ok += 1


def voice(vid, vs):
    return {"key": "voice:" + vid, "wav": "/v.wav", "text": vs[vid]["text"]}


# ---- the rule alone
vs = {"own-a": {"text": "слова образца"}}
narr = {"mode": "narration"}
hold, ref, keep = r.piece_ref(narr, {}, "", "own-a", vs, {}, "anchor:x:", voice)
check(not hold and not keep and ref["key"] == "voice:own-a", f"a narration's first piece in a cast clip: the clip, nothing kept ({hold}, {ref}, {keep})")
hold, ref, keep = r.piece_ref(narr, {}, "", "own-a", vs, {"": 110.0}, "anchor:x:", voice)
check(not hold and not keep and ref["key"] == "voice:own-a", "every piece after it: the clip again, never the anchor")
hold, ref, keep = r.piece_ref(narr, {}, "", "", vs, {}, "anchor:x:", voice)
check(hold and keep and ref is None, "a narration with no voice: its first long piece kept as the anchor")
hold, ref, keep = r.piece_ref(narr, {}, "", "", vs, {"": True}, "anchor:x:", voice)
check(hold and not keep and ref == {"key": "anchor:x:"}, "and every piece after it read in that anchor, as before")
hold, ref, keep = r.piece_ref(narr, {}, "", "own-gone", vs, {}, "anchor:x:", voice)
check(hold and keep and ref is None, "a voice no longer here: held by its first piece, as a narration without one")
dia = {"mode": "dialog"}
hold, ref, keep = r.piece_ref(dia, {}, "Анна", "own-a", vs, {"Анна": True}, "anchor:x:Анна", voice)
check(not hold and ref["key"] == "voice:own-a", "a dialog's speaker in a cast clip: the clip, as before")
hold, ref, keep = r.piece_ref(dia, {}, "Борис", "", vs, {}, "anchor:x:Борис", voice)
check(hold and keep and ref is None, "a dialog's speaker with no voice: held by his first long piece, as before")
hold, ref, keep = r.piece_ref(dia, {"speakers": ["Анна", "Борис"]}, "\u0000scene", "", vs, {}, "anchor:x:\u0000scene", voice)
check(not hold and not keep and ref is None, "a scene's piece holds nothing and takes no single reference")
check(r.piece_ref(narr, {}, "", "own-a", vs, {}, "a", voice)[1]["text"] == "слова образца", "the clip's own words go with it")


# ---- a run through the real worker: a cast voice of one's own, three pieces, every one read from the clip
def wav_b64(f, seconds=3.0, sr=24000):
    t = np.arange(int(seconds * sr)) / sr
    y = (0.3 * np.sin(2 * np.pi * f * t) + 0.15 * np.sin(2 * np.pi * 2 * f * t)).astype(np.float32)
    b = io.BytesIO()
    sf.write(b, y, sr, format="WAV", subtype="PCM_16")
    return base64.b64encode(b.getvalue()).decode()


old = r.H.get("kit")
with tempfile.TemporaryDirectory() as tmp:
    kit = Path(tmp)
    eng = kit / "user/reader/engines/fake"
    eng.mkdir(parents=True)
    (eng / "engine.py").write_text(
        "import numpy as np, json\n"
        "def load(device, kit):\n    return {'kit': kit}\n"
        "def reference(h, wav, sr, text):\n    return {'n': len(wav), 'sr': sr, 'text': text}\n"
        "def say(h, text, ref, opts):\n"
        "    open(h['kit'] + '/refs.txt', 'a', encoding='utf-8').write(json.dumps({'text': text, 'ref': ref}, ensure_ascii=False) + '\\n')\n"
        "    n = int(24000 * (0.6 + 0.04 * len(text)))\n"
        "    y = (0.25 * np.sin(2 * np.pi * 110.0 * np.arange(n) / 24000)).astype(np.float32)\n"
        "    return np.concatenate([np.zeros(2400, np.float32), y, np.zeros(2400, np.float32)]), 24000\n")
    j = json.load(open(HERE / "reader_engines/drama3/engine.json"))
    j.update(id="fake", label="Fake · test", python={"cpu": sys.executable}, need_mb=100, sample_rate=24000)
    j.pop("stress_lang", None)
    j.pop("tiers", None)
    json.dump(j, open(eng / "engine.json", "w"))
    said, jobs, lock = [], {}, threading.Lock()

    class Cancelled(Exception):
        pass

    class Turn:
        def __init__(self, job):
            self.job = job

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    outputs, cfg = kit / "outputs", kit / "user"
    outputs.mkdir()
    try:
        r.setup(kit=kit, jobs=jobs, lock=lock, wait_card=None, turn=Turn, free_gpu=None, say=said.append, outputs=outputs, config_dir=lambda: cfg,
                collection=collection, slug=lambda s: "-".join(s.lower().split())[:40] or "x",
                gpus_state=lambda: {"cards": [], "roles": {"jobs": []}, "arc": []}, studio_now=lambda: None, engine_url="http://127.0.0.1:9",
                unload_engine=lambda why: 0, cancelled=Cancelled)
        v = r.voice_add({"name": "Донор", "lang": "ru", "text": "слова образца донора", "consent": True, "audio_b64": wav_b64(110.0), "ext": "wav"})
        text = ("Первая фраза держит голос и звучит долго, очень долго.\n\nВторая фраза в другом абзаце, тоже не короткая.\n\n"
                "Третья фраза в третьем абзаце и последняя.")
        res = r.say({"mode": "narration", "text": text, "card": "cpu", "engine": "fake", "seed": 7, "hear": False, "stress": False,
                     "voice": "v:" + v["id"], "title": "Проба донора"})
        for _ in range(1200):
            if "reader:" + res["id"] not in jobs:
                break
            time.sleep(0.1)
        run = json.load(open(r.runs_home() / res["id"] / "run.json", encoding="utf-8"))
        check(run["status"] == "done" and run["of"] == 3, (run.get("error"), said[-4:]))
        refs = [json.loads(x) for x in (kit / "refs.txt").read_text(encoding="utf-8").splitlines()]
        clip = {"n": 72000, "sr": 24000, "text": "слова образца донора"}
        check(len(refs) >= 3 and all(x["ref"] == clip for x in refs), f"every piece read from the voice's clip and its words: {[x['ref'] for x in refs]}")
        check(not run.get("anchors"), f"no anchor kept for a cast voice ({run.get('anchors')})")
        # the same text in no voice: the first long piece still holds the voice for the rest
        (kit / "refs.txt").unlink()
        res = r.say({"mode": "narration", "text": text, "card": "cpu", "engine": "fake", "seed": 7, "hear": False, "stress": False, "title": "Без голоса"})
        for _ in range(1200):
            if "reader:" + res["id"] not in jobs:
                break
            time.sleep(0.1)
        run = json.load(open(r.runs_home() / res["id"] / "run.json", encoding="utf-8"))
        refs = [json.loads(x) for x in (kit / "refs.txt").read_text(encoding="utf-8").splitlines()]
        check(run["status"] == "done" and refs[0]["ref"] is None and all(x["ref"] == refs[1]["ref"] for x in refs[1:])
              and refs[1]["ref"]["text"].startswith("Первая фраза") and run["anchors"] == {"": 0}, f"no voice: the anchor as before ({refs}, {run.get('anchors')})")
    finally:
        r.H["kit"] = old

# ---- HERESY 3090: a man whose recording lost its fundamental is measured at his pitch, a woman stays a woman
with tempfile.TemporaryDirectory() as tmp:
    sr = 16000
    t = np.arange(int(4 * sr)) / sr
    rng = np.random.default_rng(3)

    def voiced(f0, harmonics, noise):
        y = sum(a * np.sin(2 * np.pi * k * f0 * t * (1 + 0.01 * np.sin(2 * np.pi * 3 * t))) for k, a in harmonics)
        y = y * (0.6 + 0.4 * np.sin(2 * np.pi * 2.5 * t) ** 2)
        return (y / np.max(np.abs(y)) * 0.5 + noise * rng.standard_normal(len(t))).astype(np.float32)

    man = voiced(80.0, [(2, 1.0), (3, 0.9), (4, 0.7), (5, 0.5), (6, 0.4)], 0.01)     # 80 Hz, its fundamental gone (a thin recording)
    woman = voiced(220.0, [(1, 1.0), (2, 0.6), (3, 0.4), (4, 0.2)], 0.01)
    full_man = voiced(110.0, [(1, 1.0), (2, 0.7), (3, 0.5), (4, 0.3)], 0.01)
    for name, y in (("man", man), ("woman", woman), ("full", full_man)):
        sf.write(str(Path(tmp) / f"{name}.wav"), y, sr)
    allv = np.ones(len(t) // 256 + 1, dtype=bool)
    low = r.octave_below(man, sr, allv, 161.0)         # pYIN's octave as it heard the donor's clip: the spectrum and pYIN under 180 Hz say 80
    check(low is not None and 70 <= low <= 95, f"a man whose fundamental is gone, pYIN an octave up: his own pitch ({low})")
    check(r.octave_below(woman, sr, allv, 220.0) is None, "a woman at 220 Hz: no octave below her")
    check(r.octave_below(man, sr, allv, 120.0) is None, "a pitch that is not 1.7 times the spectrum's: left as it is")
    m = r.measure(Path(tmp) / "man.wav")
    check(m["gender"] == "male" and 70 <= m["f0"] <= 95, f"measure: the thin man a man ({m})")
    w = r.measure(Path(tmp) / "woman.wav")
    check(w["gender"] == "female" and 200 <= w["f0"] <= 240 and "f0_octave" not in w, f"a woman stays a woman ({w})")
    fm = r.measure(Path(tmp) / "full.wav")
    check(fm["gender"] == "male" and 100 <= fm["f0"] <= 120 and "f0_octave" not in fm, f"a man with his fundamental: as before ({fm})")

print(f"test_reader_piece_ref_3089: {ok} passed")
