"""HERESY 3253 (the PLAN's Narrator item «Живость: 2–3 образца разного настроения на голос», the mockup of 18.11.2026 approved on 20.11: «строим как
нарисовано»): moods inside a voice. Calm is the voice's own clip; moved and firm are a sample each beside it, kept on the word of consent, replaced
or removed into voices-removed/, never for a stock voice. A paragraph's [mood:moved] picks that sample as the reference of its pieces and of the
paragraphs after it until another mood tag ([mood:calm] back to the voice's own clip); a dialog's turns by speaker; the tag never reaches the
engine. Read through the real worker on the processor with a stand-in engine that writes down the reference it was given; off (moods: false) or
with no tag the reading is as before; a voice without the mood's sample reads in its own clip and the run says so."""
import base64, io, json, re, sys, tempfile, threading, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import soundfile as sf
import collection
import reader as r

HERE = Path(__file__).resolve().parent
ENG = {"tag_re": re.compile(r"\[[^\[\]\n]{1,80}\]"), "max_chars": 300}
bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:700] + ")"))
    if not ok:
        bad.append(what)


def pcs(text, mode="narration", split="sentence", moods=True, tags=False, **kw):
    return r.pieces(text, mode, split, ENG, tags, 0.35, 0.45, 0.9, moods=moods, **kw)


def mp(ps):
    return [(p.get("mood"), p["plain"]) for p in ps]


print("the tags in the text")
TXT_MOODS = "Утро было тихим.\n\n[mood:moved] Никто ему не поверил.\n\nОн ушёл один.\n\n[mood:calm] К полудню туман рассеялся.\n\n[MOOD: Firm]  Встань и иди."
ps = pcs(TXT_MOODS)
check("a paragraph's tag picks its mood, held by the paragraphs after it; [mood:calm] back; the tag's case and spaces free",
      [p.get("mood") for p in ps] == [None, "moved", "moved", "calm", "firm"], [p.get("mood") for p in ps])
check("  the tag never in the words read", not any("mood" in p["text"].lower() or "mood" in p["plain"].lower() for p in ps) and ps[1]["plain"] == "Никто ему не поверил.",
      [p["text"] for p in ps])
ps = pcs("[mood:firm]\n\nСтрока первая.\n\nСтрока вторая.")
check("  a tag alone in its paragraph: the paragraphs after it", [p.get("mood") for p in ps] == ["firm", "firm"] and len(ps) == 2, [(p.get("mood"), p["plain"]) for p in ps])
ps = pcs("[mood:angry] Неизвестное настроение.\n\nДальше.")
check("  a mood the Studio does not know: taken out, nothing picked", [p.get("mood") for p in ps] == [None, None] and "angry" not in ps[0]["text"], [(p.get("mood"), p["text"]) for p in ps])
ps = pcs("Анна: [mood:moved] Я так ждала тебя.\nБорис: Здравствуй.\nАнна: И вот ты здесь.\nБорис: [mood:firm] Я ненадолго.", mode="dialog")
check("a dialog: each speaker's mood held by that speaker's turns", [(p["speaker"], p.get("mood")) for p in ps] ==
      [("Анна", "moved"), ("Борис", None), ("Анна", "moved"), ("Борис", "firm")], [(p["speaker"], p.get("mood")) for p in ps])
ps = pcs("1 [mood:moved] Первый стих.\n2 Второй стих.", split="verse")
check("  by verses: a verse's tag held by the verses after it", [p.get("mood") for p in ps] == ["moved", "moved"] and ps[0]["plain"] == "Первый стих.",
      [(p.get("mood"), p["plain"]) for p in ps])
ps = pcs(TXT_MOODS, moods=False)
check("moods off: the tags taken out all the same, no piece has a mood", not any(p.get("mood") for p in ps) and not any("mood" in p["text"].lower() for p in ps),
      [(p.get("mood"), p["text"]) for p in ps])
TXT_PLAIN = "Утро было тихим. Туман лежал над рекой.\n\nНикто ему не поверил.\n\n[sighs] Он ушёл один."
check("  no tag: the pieces exactly as before, with moods on or off and the engine's tags read", pcs(TXT_PLAIN) == pcs(TXT_PLAIN, moods=False) and
      pcs(TXT_PLAIN, tags=True) == pcs(TXT_PLAIN, tags=True, moods=False) and not any("mood" in p for p in pcs(TXT_PLAIN)), pcs(TXT_PLAIN))
ps = pcs("[sad] [mood:moved] Печально.", tags=True)
check("  the engine's own tag stays in the words read beside it", ps[0]["text"].startswith("[sad]") and "mood" not in ps[0]["text"] and ps[0]["mood"] == "moved", ps)

print("3253b (the G6 verifier, 04.12.2026): a tag inside a unit, two tags, another voice, a long tag, a book's parts")
ps = pcs("Он сказал. [mood:moved] Сын мой!")
check("a tag inside a paragraph reads from its place on: the sentence before it in the mood held, a piece ends at the tag",
      mp(ps) == [(None, "Он сказал."), ("moved", "Сын мой!")], mp(ps))
ps = pcs("[mood:moved] А вот и он. [mood:firm] Встань и иди.\n\nДальше.")
check("  two tags in one paragraph: each counts, the last held by the paragraph after", mp(ps) == [("moved", "А вот и он."), ("firm", "Встань и иди."), ("firm", "Дальше.")], mp(ps))
ps = pcs("[mood:moved] Раз. [mood:moved] Два.")
check("  the same mood twice: one piece, as without the second tag", mp(ps) == [("moved", "Раз. Два.")], mp(ps))
ps = pcs("Раз. [mood:angry] Два.")
check("  a mood the Studio does not know inside a paragraph: taken out, the piece as without it", mp(ps) == mp(pcs("Раз. Два.")) == [(None, "Раз. Два.")], mp(ps))
ps = pcs("Он сказал. [mood:moved] Сын мой!", moods=False)
check("  off: a tag inside a paragraph taken out, the pieces as without it", mp(ps) == mp(pcs("Он сказал. Сын мой!")) == [(None, "Он сказал. Сын мой!")], mp(ps))
ps = pcs("Анна: Привет. [mood:moved] Я так ждала.\nБорис: Здравствуй.\nАнна: Вот и ты.", mode="dialog")
check("  a dialog's turn: from the tag on, that speaker's mood held", [(p["speaker"], p.get("mood"), p["plain"]) for p in ps] ==
      [("Анна", None, "Привет."), ("Анна", "moved", "Я так ждала."), ("Борис", None, "Здравствуй."), ("Анна", "moved", "Вот и ты.")], [(p["speaker"], p.get("mood")) for p in ps])
ps = pcs("[mood:moved] 1 Первый стих.\n2 Второй [mood:firm] стих продолжен.\nЛк 15:3 Третий стих.", split="verse")
check("  by verses: a tag before the verse's number leads its words (the number not read), a tag inside a verse from its place on",
      mp(ps) == [("moved", "Первый стих."), ("moved", "Второй"), ("firm", "стих продолжен."), ("firm", "Третий стих.")], mp(ps))
check("  by verses without a tag: as before", mp(pcs("1 Первый стих.\nЛк 15:3 Третий [123] стих.", split="verse")) == [(None, "Первый стих."), (None, "Третий стих.")],
      mp(pcs("1 Первый стих.\nЛк 15:3 Третий [123] стих.", split="verse")))
PV = "[mood:moved] Рассказчик тронут.\n\nДругой голос говорит.\n\nОн же дальше.\n\nСнова рассказчик."
ps = pcs(PV, par_voices=["", "v:other", "", "*"])
check("  a paragraph cast to another voice (2947) does not take the narrator's mood; the narrator's held again when its paragraphs come back",
      [(p["speaker"], p.get("mood")) for p in ps] == [("", "moved"), ("\u00b6v:other", None), ("\u00b6v:other", None), ("", "moved")], [(p["speaker"], p.get("mood")) for p in ps])
ps = pcs("[mood: moved, softly please and very slowly] Текст.", tags=True)
check("  a tag longer than 24 characters is a mood tag: taken out of the words read even with the engine's tags on, its unknown mood picks nothing",
      mp(ps) == [(None, "Текст.")] and "mood" not in ps[0]["text"] and "softly" not in ps[0]["text"], [(p.get("mood"), p["text"]) for p in ps])
held = {}
a = pcs("[mood:moved] Глава один.", mood_state=held)
b = pcs("Глава два.", mood_state=held)
check("  mood_state: what a book's part said held by the next part", mp(a) == [("moved", "Глава один.")] and mp(b) == [("moved", "Глава два.")], (mp(a), mp(b)))


def wav_b64(f, secs=2.5):
    b = io.BytesIO()
    sf.write(b, (0.2 * np.sin(2 * np.pi * f * np.arange(int(24000 * secs)) / 24000)).astype(np.float32), 24000, format="WAV")
    return base64.b64encode(b.getvalue()).decode()


with tempfile.TemporaryDirectory() as tmp:
    kit = Path(tmp)
    eng = kit / "user/reader/engines/fake"
    eng.mkdir(parents=True)
    (eng / "engine.py").write_text(
        "import numpy as np, hashlib, json\n"
        "def load(device, kit):\n    return {'kit': kit}\n"
        "def reference(h, wav, sr, text):\n    return {'n': len(wav), 'text': text}\n"
        "def say(h, text, ref, opts):\n"
        "    open(h['kit'] + '/refs.txt', 'a', encoding='utf-8').write(json.dumps({'text': text, 'ref': ref}, ensure_ascii=False) + '\\n')\n"
        "    n = int(24000 * (0.6 + 0.04 * len(text)))\n"
        "    f = 150.0 + int(hashlib.md5(text.encode()).hexdigest()[:2], 16)\n"
        "    y = (0.25 * np.sin(2 * np.pi * f * np.arange(n) / 24000)).astype(np.float32)\n"
        "    return np.concatenate([np.zeros(2400, np.float32), y, np.zeros(2400, np.float32)]), 24000\n")
    j = json.load(open(HERE / "reader_engines/drama3/engine.json"))
    j.update(id="fake", label="Fake · test", python={"cpu": sys.executable}, need_mb=100, sample_rate=24000)
    for k in ("stress_lang", "tiers", "voice_set"):
        j.pop(k, None)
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
    r.setup(kit=kit, jobs=jobs, lock=lock, wait_card=None, turn=Turn, free_gpu=None, say=said.append, outputs=outputs, config_dir=lambda: cfg,
            collection=collection, slug=lambda s: "-".join(s.lower().split())[:40] or "x", gpus_state=lambda: {"cards": [], "roles": {"jobs": []}, "arc": []},
            studio_now=lambda: None, engine_url="http://127.0.0.1:9", unload_engine=lambda why: 0, cancelled=Cancelled)
    vh = r.voices_home()
    vh.mkdir(parents=True, exist_ok=True)
    VA = "Голос А читает ровно и спокойно."
    sf.write(str(vh / "va.wav"), (0.2 * np.sin(2 * np.pi * 120 * np.arange(24000 * 3) / 24000)).astype(np.float32), 24000)
    json.dump({"name": "Voice A", "text": VA, "seconds": 3.0}, open(vh / "va.json", "w", encoding="utf-8"), ensure_ascii=False)
    sf.write(str(vh / "stock-ru.wav"), np.zeros(24000, np.float32), 24000)
    json.dump({"name": "Stock", "text": "x", "kind": "stock"}, open(vh / "stock-ru.json", "w", encoding="utf-8"))

    print("a mood's sample kept, replaced, removed")
    MV = "Я так долго ждал этого дня, и вот он пришёл."
    for body, word in (({"id": "va", "mood": "moved", "text": MV, "audio_b64": wav_b64(200)}, "consent"),
                       ({"id": "va", "mood": "calm", "text": MV, "audio_b64": wav_b64(200), "consent": True}, "moved or firm"),
                       ({"id": "stock-ru", "mood": "moved", "text": MV, "audio_b64": wav_b64(200), "consent": True}, "stock"),
                       ({"id": "va", "mood": "moved", "text": "", "audio_b64": wav_b64(200), "consent": True}, "words"),
                       ({"id": "zz", "mood": "moved", "text": MV, "audio_b64": wav_b64(200), "consent": True}, "no voice")):
        try:
            r.voice_mood(body)
            check(f"  refused: {word}", False)
        except (ValueError, FileNotFoundError) as e:
            check(f"  refused: «{e}»", word in str(e), e)
    check("  nothing kept by the refusals", not list(vh.glob("*.mood-*")), list(vh.glob("*")))
    row = r.voice_mood({"id": "va", "mood": "moved", "text": MV, "audio_b64": wav_b64(200), "consent": True})
    rec = json.load(open(vh / "va.json", encoding="utf-8"))
    check("kept: its clip beside the voice, 24 kHz mono, its words and length in the voice's row, the consent written down",
          (vh / "va.mood-moved.wav").is_file() and sf.info(str(vh / "va.mood-moved.wav")).samplerate == 24000 and row["moods"]["moved"]["text"] == MV
          and abs(row["moods"]["moved"]["seconds"] - 2.5) < 0.05 and rec["moods"]["moved"]["consent"]["given"] is True and "firm" not in row["moods"], (row, rec))
    check("  the voices list carries it; the clip by voice_file(id, mood); the voice's own clip as before",
          next(v for v in r.voices()["voices"] if v["id"] == "va")["moods"] == row["moods"] and r.voice_file("va", "moved") == vh / "va.mood-moved.wav"
          and r.voice_file("va") == vh / "va.wav", r.voices())
    first = (vh / "va.mood-moved.wav").read_bytes()
    r.voice_mood({"id": "va", "mood": "moved", "text": MV, "audio_b64": wav_b64(260), "consent": True})
    gone = list((vh.parent / "voices-removed").glob("va.mood-moved.*.wav"))
    check("  replaced: the old sample put aside, never deleted", len(gone) == 1 and gone[0].read_bytes() == first and (vh / "va.mood-moved.wav").read_bytes() != first, gone)
    r.voice_mood({"id": "va", "mood": "firm", "text": "Встань.", "audio_b64": wav_b64(300), "consent": True})
    row = r.voice_mood({"id": "va", "mood": "firm", "remove": True})
    check("  removed: put aside, gone from the row and the voice's JSON", "firm" not in row["moods"] and not (vh / "va.mood-firm.wav").exists()
          and "firm" not in json.load(open(vh / "va.json", encoding="utf-8"))["moods"] and len(list((vh.parent / "voices-removed").glob("va.mood-firm.*.wav"))) == 1, row)
    try:
        r.voice_file("va", "firm")
        check("  a sample not there: not found", False)
    except FileNotFoundError:
        check("  a sample not there: not found", True)

    def wait(rid):
        for _ in range(1200):
            if "reader:" + rid not in jobs:
                break
            time.sleep(0.1)
        return json.load(open(r.runs_home() / rid / "run.json", encoding="utf-8"))

    def refs():
        p = kit / "refs.txt"
        return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()] if p.is_file() else []

    print("a narration read through the worker")
    text = ("Первый абзац читает голос своим обычным спокойным тоном.\n\n[mood:moved] Второй абзац тронутый, голос дрожит от радости.\n\n"
            "Третий абзац держит тронутое настроение абзаца выше.\n\n[mood:calm] Четвёртый абзац снова спокойный, своим клипом.\n\n"
            "[mood:firm] Пятый абзац твёрдый, но у голоса нет твёрдого образца.")
    n0 = len(refs())
    res = r.say({"mode": "narration", "text": text, "card": "cpu", "engine": "fake", "seed": 5, "hear": False, "stress": False, "voice": "v:va", "title": "Настроения"})
    run = wait(res["id"])
    got = refs()[n0:]
    check("the run done, its pieces' moods by paragraph", run["status"] == "done" and [p.get("mood") for p in run["pieces"]] == [None, "moved", "moved", "calm", "firm"],
          (run.get("error"), [p.get("mood") for p in run["pieces"]]))
    check("  the first and the fourth read on the voice's own clip, the second and the third on its moved sample, the fifth on its own clip (no firm sample)",
          len(got) == 5 and [g["ref"]["text"] for g in got] == [VA, MV, MV, VA, VA], [g["ref"] for g in got])
    check("  no tag reached the engine", not any("mood" in g["text"].lower() for g in got), [g["text"] for g in got])
    check("  the run says what it asked and what it read: moved 2 read, firm 1 without a sample",
          run.get("moods") == {"on": True, "asked": {"moved": 2, "calm": 1, "firm": 1}, "used": {"moved": 2}, "missing": {"firm": 1}}, run.get("moods"))
    note = r._moods_note(run, "en")
    check("  the take's note says it", "moved 2" in note and "firm 1" in note and "own clip" in note, note)
    p1 = run["pieces"][1]
    rf = r._ref_for(r.runs_home() / run["id"], run, p1, {v["id"]: v for v in r._voice_rows()})
    check("  a piece of a mood read again in that sample", isinstance(rf, dict) and rf["text"] == MV and rf["wav"].endswith("va.mood-moved.wav"), rf)
    vs = {v["id"]: v for v in r._voice_rows()}
    s1 = r._resume_sig(run, "cpu", "cpu", None, vs)
    (vh / "va.mood-moved.wav").write_bytes((vh / "va.mood-moved.wav").read_bytes()[:-2] + b"\x01\x02")
    s2 = r._resume_sig(run, "cpu", "cpu", None, {v["id"]: v for v in r._voice_rows()})
    check("  a sample changed since its pieces were read: a resume says the voice changed", r._resume_differs(s1, s2) and "voice changed" in r._resume_differs(s1, s2),
          r._resume_differs(s1, s2))

    print("3253b through the worker: a book's parts, a tag inside a paragraph, a mood the Studio does not know")
    n0 = len(refs())
    res = r.say({"mode": "narration", "text": "[mood:moved] Глава первая читается тронуто от начала.\n\n[split]\n\nГлава вторая держит то же настроение дальше.",
                 "card": "cpu", "engine": "fake", "seed": 5, "hear": False, "stress": False, "voice": "v:va", "title": "Книга"})
    run = wait(res["id"])
    got = refs()[n0:]
    check("a book: the mood said in its first part held in the second, as without [split]; both read on the moved sample",
          run["status"] == "done" and (run.get("book") or {}).get("parts") and len(run["book"]["parts"]) == 2 and [p.get("mood") for p in run["pieces"]] == ["moved", "moved"]
          and [g["ref"]["text"] for g in got] == [MV, MV], (run.get("error"), run.get("book"), [p.get("mood") for p in run["pieces"]], [g["ref"] for g in got]))
    n0 = len(refs())
    res = r.say({"mode": "narration", "text": "Он сказал спокойно и тихо. [mood:moved] Сын мой вернулся домой! [mood:angry] Это слово неизвестно.",
                 "card": "cpu", "engine": "fake", "seed": 5, "hear": False, "stress": False, "voice": "v:va", "title": "Внутри"})
    run = wait(res["id"])
    got = refs()[n0:]
    check("  a tag inside a paragraph: the words before it on the voice's own clip, from it on the moved sample; no tag reached the engine",
          run["status"] == "done" and [g["ref"]["text"] for g in got] == [VA, MV] and not any("mood" in g["text"].lower() or "angry" in g["text"] for g in got),
          (run.get("error"), [g["ref"] for g in got], [g["text"] for g in got]))
    note = r._moods_note(run, "en")
    check("  a mood the Studio does not know: said in the run and the take's note, not read past in silence",
          run.get("moods", {}).get("unknown") == {"angry": 1} and "angry 1" in note and "does not know" in note, (run.get("moods"), note))

    print("off, or with no tag: as before")
    n0 = len(refs())
    res = r.say({"mode": "narration", "text": text, "card": "cpu", "engine": "fake", "seed": 5, "hear": False, "stress": False, "voice": "v:va", "moods": False})
    run = wait(res["id"])
    got = refs()[n0:]
    check("moods off: every piece on the voice's own clip, no tag read, the run and its note say the tags were not heeded",
          run["status"] == "done" and [g["ref"]["text"] for g in got] == [VA] * 5 and not any("mood" in g["text"].lower() for g in got)
          and run.get("moods", {}).get("on") is False and not any(p.get("mood") for p in run["pieces"]) and "not heeded" in r._moods_note(run, "en"), (run.get("moods"), [g["ref"] for g in got]))
    n0 = len(refs())
    plain = re.sub(r"\[mood:[a-z]+\] ", "", text)
    res = r.say({"mode": "narration", "text": plain, "card": "cpu", "engine": "fake", "seed": 5, "hear": False, "stress": False, "voice": "v:va"})
    run = wait(res["id"])
    got = refs()[n0:]
    check("  no tag: the voice's own clip for every piece, nothing about moods in the run or its note",
          run["status"] == "done" and [g["ref"]["text"] for g in got] == [VA] * 5 and "moods" not in run and r._moods_note(run, "en") == "", run.get("moods"))
    n0 = len(refs())
    res = r.say({"mode": "narration", "text": text, "card": "cpu", "engine": "fake", "seed": 5, "hear": False, "stress": False})
    run = wait(res["id"])
    got = refs()[n0:]
    check("  the engine's own voice (no voice cast): the moods have nothing to pick from, the reading as before (its first long piece holds it)",
          run["status"] == "done" and got[0]["ref"] is None and not any((g["ref"] or {}).get("text") == MV for g in got)
          and not run["moods"]["used"] and not run["moods"]["missing"], (run.get("moods"), [g["ref"] for g in got]))

    print("the voice put aside takes its samples along")
    r.voice_remove({"id": "va"})
    check("  va.mood-moved.wav aside with va.wav and va.json", not list(vh.glob("va*")) and (vh.parent / "voices-removed" / "va.mood-moved.wav").is_file(),
          sorted(x.name for x in (vh.parent / "voices-removed").iterdir()))

print(f"\n{'FAIL' if bad else 'ok'}: {len(bad)} failed" + (": " + "; ".join(bad) if bad else ""))
sys.exit(1 if bad else 0)
