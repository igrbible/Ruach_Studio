"""HERESY 3094 (Viktor 28.11.2026: «Higgs снимай из Студии полностью, и с дисков на Големе. Украинский и русский отстойные там, и это многократно было
услышано»): the Narrator has one engine, Drama 3. Higgs is no engine of the lab and no part of Engine → Models; anything that still names it (a form
kept in a browser, a script's or a chain's run, a take of it read again, a saved fetch) is read by Drama 3 or refused in plain words, never a crash
and never a quiet change: a run asked of Higgs is queued for Drama 3 with Higgs's own tags taken out of its text and style, and says so in the strip
and in its answer; a take of Higgs read again goes to Drama 3 the same way; the fetch of its part says it was taken out. No card, no model.
    .venv/bin/python lab/test_reader_retired_3094.py"""
import json
import os
import sys
import tempfile
import threading
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
os.environ.setdefault("CUDA_VISIBLE_DEVICES", "")
import collection  # noqa: E402
import reader as r  # noqa: E402
import weights  # noqa: E402

bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:600] + ")"))
    if not ok:
        bad.append(what)


def raises(fn):
    try:
        fn()
    except ValueError as e:
        return str(e)
    return ""


check("no Higgs folder among the lab's engines", not (HERE / "reader_engines" / "higgs").exists())
check("no Higgs part in Engine → Models", "higgs" not in [e["name"] for e in weights._extras(HERE.parent)])
said = raises(lambda: weights._args({"higgs": "bf16"}))
check("a saved fetch of Higgs: said it was taken out, Drama 3 named", "taken out" in said and "Drama 3" in said, said)
check("an unknown fetch still asks what to fetch, without Higgs in its list", "say what to fetch" in raises(lambda: weights._args({"nope": "x"}))
      and "higgs" not in raises(lambda: weights._args({"nope": "x"})))

with tempfile.TemporaryDirectory() as tmp:
    kit = Path(tmp)
    outputs, cfg = kit / "outputs", kit / "user"
    outputs.mkdir()
    (kit / ".venv" / "bin").mkdir(parents=True)          # Drama 3's Python as its manifest names it (nothing runs it here)
    (kit / ".venv" / "bin" / "python").write_bytes(b"")
    jobs, lock, strip = {}, threading.Lock(), []
    r.setup(kit=kit, jobs=jobs, lock=lock, wait_card=None, turn=None, free_gpu=None, say=strip.append, outputs=outputs, config_dir=lambda: cfg,
            collection=collection, slug=lambda s: "-".join(s.lower().split())[:40] or "x", gpus_state=lambda: {"cards": [], "roles": {}, "arc": []},
            studio_now=lambda: None, engine_url="http://127.0.0.1:9", unload_engine=lambda why: 0, cancelled=RuntimeError)
    ids = [e["id"] for e in r.engines()]
    check("the Narrator's engines here: Drama 3 alone", ids == ["drama3"], ids)
    check("the engines the page is given: no Higgs", [e["id"] for e in r.engines_public()["engines"]] == ["drama3"])
    check("Higgs asked by name: Drama 3", r._engine("higgs")["id"] == "drama3")
    check("no engine named: Drama 3, as before", r._engine("")["id"] == "drama3")
    check("an engine never known: refused in words, as before", raises(lambda: r._engine("nope")) == "no engine nope here")

    queued = []
    real_work = r._work
    r._work = lambda d, run, job: queued.append(run)     # the run as it would be read, no worker
    try:
        res = r.say({"mode": "narration", "engine": "higgs", "card": "cpu", "seed": 7, "hear": False,
                     "text": "<|emotion:sadness|> Утро начиналось с тумана. <|pause|> Он лежал над рекой.\n<|prosody:speed_slow|>Тихо.",
                     "style": "<|emotion:contemplation|><|prosody:speed_slow|>"})
    finally:
        r._work = real_work
    check("a run asked of Higgs is queued, its answer says Drama 3 reads it", res.get("status") == "queued" and "Higgs TTS 3 was taken out" in res.get("note", "")
          and "Drama 3" in res.get("note", ""), res)
    run = queued[0] if queued else {}
    check("  read by Drama 3", run.get("engine") == "drama3", run.get("engine"))
    check("  Higgs's tags out of the text, the words kept, no stray spaces", run.get("text") == "Утро начиналось с тумана. Он лежал над рекой.\nТихо.", run.get("text"))
    check("  its tags-only style dropped", run.get("style", "") == "", run.get("style"))
    check("  said in the strip above the player", any("Higgs TTS 3 was taken out" in s for s in strip), strip[-3:])

    # a take of Higgs read again: Drama 3, the style dropped, never «cannot read it again»
    real = (r._reader_take, r._run_of, r.say)
    sent = []
    r._reader_take = lambda name: (name, "run1")
    r._run_of = lambda rid: (kit, {"engine": "higgs", "engine_label": "Boson AI Higgs TTS 3", "mode": "narration", "text": "Тихо.", "title": "t",
                                   "style": "<|emotion:sadness|>", "voices": {}, "seed": 1})
    r.say = lambda body: sent.append(body) or {"id": "x", "status": "queued"}
    try:
        f = r.form_of(r._run_of("run1")[1])
        check("Reuse of a Higgs take: the engine named gone (the page says it and keeps its own)", f["missing"]["engine"] == "higgs", f["missing"])
        out = r.again("20261118-115350-01-read-1-1-a")
    finally:
        r._reader_take, r._run_of, r.say = real
    check("Regenerate of a Higgs take: sent to be read, its style dropped (say() turns Higgs into Drama 3)",
          out.get("status") == "queued" and sent and sent[0].get("engine") == "higgs" and sent[0].get("style") in ("", None), sent)

print("all ok" if not bad else f"{len(bad)} failed")
sys.exit(1 if bad else 0)
