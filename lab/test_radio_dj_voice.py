"""HERESY 3566 · the Radio's host and the Narrator (lab/radio_dj.py Narrator, lab/reader.py say(air=True)): several links in one reading, each back in its place; no take in the Library, no card
in the Narrator's room, no folder left behind; what Whisper heard otherwise is thrown away; the owner's work goes before, also in the middle of a reading; an engine that dies.
The real worker on the processor with a made-up engine that hums, a made-up ear. No card, no network.    .venv/bin/python lab/test_radio_dj_voice.py"""
import json
import os
import sys
import tempfile
import threading
import time
from pathlib import Path

os.environ["CUDA_VISIBLE_DEVICES"] = ""
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import collection
import radio_dj as dj
import radio_prep as rp
import reader as r
from test_radio_kit import FAILED, check


class Ear:
    """hears what it is told to hear"""
    bad, dead = "", False

    def __init__(self, lang, tag_re, threads=8):
        self.res, self.error, self.tag_re = {}, "no ear" if Ear.dead else "", tag_re

    def put(self, i, wav, said):
        if not self.error:
            off = bool(Ear.bad) and Ear.bad in said
            self.res[i] = {"heard": said, "cer": 0.4 if off else 0.0, "edits": 20 if off else 0, "letters": 50, "werr": 5 if off else 0, "why": [], "words": []}

    def wait(self, job, timeout=0):
        return True

    def close(self):
        pass


class Cancelled(Exception):
    pass


class Turn:
    def __init__(self, job):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


with tempfile.TemporaryDirectory() as tmp:
    kit = Path(tmp)
    eng = kit / "user/reader/engines/fake"
    eng.mkdir(parents=True)
    (eng / "engine.py").write_text(
        "import numpy as np, time\n"
        "def load(device, kit):\n    return {'kit': kit}\n"
        "def reference(h, wav, sr, text):\n    return {'n': len(wav)}\n"
        "def say(h, text, ref, opts):\n"
        "    if 'BREAK' in text:\n        import os; os._exit(3)\n"
        "    if 'SLOW' in text:\n        time.sleep(6)\n"
        "    open(h['kit'] + '/said.txt', 'a', encoding='utf-8').write(text + '\\n')\n"
        "    n = int(24000 * (0.5 + 0.02 * len(text)))\n"
        "    y = (0.25 * np.sin(2 * np.pi * 110.0 * np.arange(n) / 24000)).astype(np.float32)\n"
        "    return np.concatenate([np.zeros(12000, np.float32), y, np.zeros(12000, np.float32)]), 24000\n")
    j = json.load(open(HERE / "reader_engines/drama3/engine.json"))
    j.update(id="fake", label="Fake", python={"cpu": sys.executable}, need_mb=100, sample_rate=24000, needs=[])
    for k in ("tiers", "auto", "stress_lang"):
        j.pop(k, None)
    json.dump(j, open(eng / "engine.json", "w"))
    said, jobs, lock, outputs = [], {}, threading.Lock(), kit / "outputs"
    outputs.mkdir()
    r.setup(kit=kit, jobs=jobs, lock=lock, wait_card=None, turn=Turn, free_gpu=None, say=said.append, outputs=outputs, config_dir=lambda: kit / "user", collection=collection,
            slug=lambda s: "x", gpus_state=lambda: {"cards": [], "roles": {"jobs": []}, "arc": []}, studio_now=lambda: None, engine_url="http://127.0.0.1:9", unload_engine=lambda why: 0, cancelled=Cancelled)
    r.Hearer = Ear
    N = dj.Narrator()
    check(N.place()["say"] == dj.SAY["no_ear"] and not N.place()["ever"], "Whisper is not here: said, and he does not speak unheard")
    N.ear = lambda: True
    p = N.place()
    check(p["ok"] and p["card"] == "cpu" and p["say"] == dj.SAY["slow"], "no graphics card at all: he reads on the processor, and it is said")
    vid = "stock-en"
    check(any(v["id"] == vid for v in N.voices()), "the Studio's own voices are there")
    links = [{"id": "a" * 12, "text": "That was “The River”. Good evening.", "tone": "calm, warm"}, {"id": "b" * 12, "text": "One. " + "A long sentence that goes on and on without an end in sight for anybody who listens to it now. " * 4, "tone": "warm"},
             {"id": "c" * 12, "text": "[pause] And now, “Bo”.", "tone": "warm"}]
    got = N.read(links, vid, "en")
    lens = [len(got[x["id"]][0]) / got[x["id"]][1] if got.get(x["id"]) else 0 for x in links]
    text = (kit / "said.txt").read_text()
    check(all(got.get(x["id"]) for x in links) and lens[1] > 3 * lens[0] > 0 and lens[2] > 0.5, f"three links in one reading, the long one of several pieces, each back in its place ({[round(x, 1) for x in lens]} s)")
    check(lens[0] < 0.5 + 0.02 * 80 + 0.2, "  the silence before and after his words is taken off")
    check("[calm, warm]" in text and "[pause]" in text, "  the tone and the marks reach the engine")
    check(not list(r.runs_home().iterdir()) and not list(outputs.iterdir()) and r.runs()["runs"] == [] and not jobs, "no take in the Library, no card in the Narrator's room, no folder left")
    Ear.bad = "River"
    got = N.read(links[:1] + links[2:], vid, "en")
    check(got["a" * 12] is None and got["c" * 12] is not None, "what Whisper heard otherwise is thrown away; the other link stays")
    Ear.bad, put = "", Ear.put
    Ear.put = lambda self, i, wav, said: (put(self, i, wav, said), self.res[i].update(cer=0.02, edits=1, werr=1) if "River" in said else None)
    got = N.read(links[:1] + links[2:], vid, "en")
    check(got["a" * 12] is None and got["c" * 12] is not None, "  one word heard wrong is enough: it may be the title or the hour")
    Ear.put = put

    def refused(f, kind):
        try:
            f()
        except kind as e:
            return str(e)
        except Exception as e:  # noqa: BLE001
            return f"?? {type(e).__name__}: {e}"
        return ""
    jobs["song:1"] = {"status": "running"}
    check(refused(lambda: N.read(links[:1], vid, "en"), dj.Busy) == dj.SAY["work"] and not N.idle(), "the Studio sings for the owner: he is not even asked")
    jobs.clear()
    slow = [{"id": f"{k:012x}", "text": f"SLOW number words {w} here.", "tone": "warm"} for k, w in enumerate(("one", "two", "three", "four", "five"))]
    threading.Timer(4, lambda: jobs.update({"song:2": {"status": "queued"}})).start()
    t = time.time()
    w = refused(lambda: N.read(slow, vid, "en"), dj.Busy)
    check(w == dj.SAY["work"] and time.time() - t < 25 and not list(r.runs_home().iterdir()), f"the owner's work comes in the middle: he leaves at once and leaves nothing ({time.time() - t:.0f} s) {w}")
    jobs.clear()
    sings, real, r._studio_busy = [], r._studio_busy, lambda: bool(sings)      # a song is the engine's own work: the lab's line stays empty
    sings.append(1)
    check(refused(lambda: N.read(links[:1], vid, "en"), dj.Busy) == dj.SAY["work"], "the Musician sings on the engine and nothing stands in the lab's line: he is not asked")
    sings.clear()
    threading.Timer(4, lambda: sings.append(1)).start()
    t = time.time()
    w = refused(lambda: N.read(slow, vid, "en"), dj.Busy)
    check(w == dj.SAY["work"] and time.time() - t < 25 and not list(r.runs_home().iterdir()), f"  a song begun in the middle of a reading: he leaves too ({time.time() - t:.0f} s) {w}")
    r._studio_busy = real
    w = refused(lambda: N.read([dict(links[0], text="BREAK now, please, my friends.")], vid, "en"), dj.Dead)
    check(bool(w) and not w.startswith("??") and not jobs, f"an engine that dies: said, nothing hangs ({w[:80]})")
    Ear.dead = True
    check(refused(lambda: N.read(links[:1], vid, "en"), dj.Dead) == dj.SAY["no_ear"], "an ear that fails: his words do not go out unheard")
    check(refused(lambda: N.read(links[:1], "stock-nobody", "en"), dj.Dead) != "", "a voice that is gone: said")
    Ear.dead = False
    by = [{"id": "e" * 12, "text": "Гэта была «Ціхая вада». Пабудзьце з намі яшчэ крыху.", "tone": "warm"}]
    w = refused(lambda: check(N.read(by, "stock-ru", "be")["e" * 12] is not None, "Belarusian: read by the Russian voice of the Studio"), Exception)
    check(not w, f"  and nothing refuses it {w}")
    x, sr = got["c" * 12]
    air = dj.master(x, sr, kit / "voice" / "x.flac")
    check(rp.record(air) is not None and abs(air["lufs"] + air["gain_db"] + 16) < 0.3, f"made ready for the air ({air['lufs']} LUFS)")
    r.unload()
print("radio_dj_voice: " + ("all good" if not FAILED else f"{len(FAILED)} FAILED: " + "; ".join(FAILED)), flush=True)
os._exit(bool(FAILED))
