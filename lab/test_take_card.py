"""HERESY 3186 (2.2.0, In the Making): a take's card inside its WAV or FLAC and a take made whole from one, through the lab's own code in a temporary
Studio (no lab server, no engine, no card): the round trip in FLAC and in WAV (the audio sample for sample, the recipe back whole, the file still one the
import's guard takes), the download's way (c2pa_file, the engine's answer stood in) and the Library's ZIP with and without the card, the privacy
(a private term's adapter, an unpublished voice, a path, the home folder, the login and private_voice never in it; a published voice and the public
adapters kept; no private terms' file: the voices still masked; a broken one: no card), the music codes left out past the size, a card whose lyrics
spell a script, and the malformed (not JSON, a later schema, wrong types, unknown keys): each a plain import, said, or its unknown parts kept aside.
    .venv/bin/python lab/test_take_card.py"""
import getpass
import importlib.util
import io
import json
import shutil
import sys
import tempfile
import time
import zipfile
from pathlib import Path

import numpy as np
import soundfile as sf

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import file_tags  # noqa: E402
import take_card  # noqa: E402
import upload_guard  # noqa: E402
from mutagen.flac import FLAC  # noqa: E402

bad, good = [], []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:600] + ")"))
    (good if ok else bad).append(what)


def audio(fmt, seconds=2.0):
    t = np.arange(int(48000 * seconds)) / 48000
    a = (np.stack([np.sin(2 * np.pi * 220 * t), np.sin(2 * np.pi * 330 * t)], 1) * 0.3).astype(np.float32)
    b = io.BytesIO()
    sf.write(b, a, 48000, format=fmt.upper(), subtype="PCM_24")
    return b.getvalue()


def samples(data):
    return sf.read(io.BytesIO(data), dtype="int32")[0]


def chunks(data):
    return [c[0] for c in take_card._chunks(data)]


LOGIN = getpass.getuser()
HOME = str(Path.home())
TERM = "privtestterm"                                   # a private term planted in the temporary Studio's list (never a real one)
tmp = Path(tempfile.mkdtemp(prefix="takecard3186-"))
KIT = tmp / "studio"
(KIT / "heresy" / "MISC").mkdir(parents=True)
TERMS = KIT / "heresy" / "MISC" / "private-terms.txt"
TERMS.write_text(f"# test list\n{TERM}\n# >>> voice adapters\nvoice-testsinger\n# <<< voice adapters\n", encoding="utf-8")
(KIT / "VERSION").write_text("9.9.9\n")
OUT = KIT / "outputs"
NAME = "20261202-120000-take-card-song"
d = OUT / NAME
d.mkdir(parents=True)
LORAS = [{"id": "duduk-yt-r16/duduk-yt-r16-e160.safetensors", "ar": 0.45, "nar": 0.305},
         {"id": f"{TERM}-adapter/ar.safetensors", "ar": 0.5, "nar": 0.0}, {"id": f"{TERM}-adapter/nar.safetensors", "ar": 0.0, "nar": 0.4},
         {"id": "voice-testsinger-full-r32/voice-e033.safetensors", "ar": 0.37, "nar": 0.715},
         {"id": "voice-annareader-r32/v-e010.safetensors", "ar": 0.3, "nar": 0.3},
         {"id": "voice-ru-m-baritenor-117/lora.safetensors", "ar": 0.4, "nar": 0.6},
         {"id": f"{HOME}/loras/own-style/own.safetensors", "ar": 0.2, "nar": 0.2},
         {"id": "/Users/someoneelse/loras/theirs.safetensors", "ar": 0.1, "nar": 0.1}]
REQ = {"title": f"Песня · {TERM} demo", "style": "Russian, male vocal, heavy rock", "lyrics": "[Verse 1]\nЯ вижу, как утро\n[Chorus]\nсметает следы",
       "abc": "X:1\nM:4/4\nL:1/16\nQ:1/4=96\nK:D#m\nV: Vocal\nz16|", "cot": "full", "duration": 360.0, "lm_seed": 758172462, "seed": 665721913,
       "abc_seed": 9007199254740993, "solver": "multistep", "steps": 48, "lm_batch_size": 1, "synth_batch_size": 1,
       "abc_sampling": {"temperature": 0.95, "top_p": 0.95, "top_k": 50}, "semantic_sampling": {"temperature": 0.9, "top_p": 0.95, "top_k": 100},
       "semantic_tokens": ",".join(str(i % 32000) for i in range(3000)), "backbone": "RS-FTW-4.6B-Q8_0", "cfg_scale": 1.6, "cfg_lyrics": -1.0,
       "vae": f"{LOGIN}-custom-vae" if len(LOGIN) >= 3 else "rs-x3-v1", "sliders": [], "loras": LORAS,
       "adapters": [{"name": "voice-testsinger-mini", "scale": 1.0}], "preset": "Music · up to 8:00", "preset_changed": True,
       "harmony": {"identity": "root", "strength": 0.0, "follow": []}, "nar_pieces": True,
       "parent": "20261201-010101-another-take", "source_tokens": "1,2,3", "private_voice": "voice-testsinger-full-r32",
       "decode_from": f"{HOME}/Documents/secret.wav"}
META = {"title": REQ["title"], "created": 1796259632, "seconds": 2.0, "format": "wav24", "favorite": True, "truncated": False, "render_seconds": 753.47,
        "song": 0, "variation": 0, "provided_score": False, "model": "RS-FTW-4.6B-Q8_0", "plan_seconds": 347.5, "vocal_moved": 42,
        "stages": {"score": {"tokens": 2739, "seconds": 57.5}, "music": {"tokens": 8572, "guidance": 1.6}},
        "provenance": {"no_train": False, "by": "Someone Private"}, "private_voice": "voice-testsinger-full-r32"}
json.dump(META, open(d / "meta.json", "w", encoding="utf-8"), ensure_ascii=False)
json.dump(REQ, open(d / "request.json", "w", encoding="utf-8"), ensure_ascii=False)

try:
    # ── the card itself: what goes in, what stays home
    text, said = take_card.card_of(d, "9.9.9", KIT)
    check("a take's card is made, said with how many names were masked", text is not None and said.startswith("card,") and "masked" in said, said)
    card = json.loads(text)
    rec = card["recipe"]
    flat = text.replace("\\u003c", "<")
    check("schema, the Studio's version, the take's id, its made date", card["schema"] == "ruach.take-card/1" and card["studio"] == "9.9.9" and card["take"] == NAME
          and card["made"].startswith("2026-12-0"), {k: card[k] for k in ("schema", "studio", "take", "made")})
    check("the recipe whole: style, lyrics, the score, the three seeds (a 64-bit one exact), the model, the decoder's key, the guidance, the samplers, the solver, the preset, the music codes",
          all(rec.get(k) == REQ[k] for k in ("style", "lyrics", "abc", "lm_seed", "seed", "abc_seed", "backbone", "cfg_scale", "cfg_lyrics", "abc_sampling",
                                             "semantic_sampling", "solver", "steps", "preset", "preset_changed", "semantic_tokens", "harmony", "nar_pieces")),
          {k: rec.get(k) for k in ("lm_seed", "abc_seed", "preset")})
    check("how it came out: the model, the stages, the plan's length, the render's time",
          card["meta"].get("model") == META["model"] and card["meta"].get("stages") == META["stages"] and card["meta"].get("plan_seconds") == 347.5)
    check("HERESY 3503: an instrumental's notes moved to the instrument go with the card, and into the take made of it",
          card["meta"].get("vocal_moved") == 42 and take_card.made_here(take_card.accept(text)[0], "", "x.wav", 1, "")[1].get("vocal_moved") == 42)
    check("what stays home: the parent, the source codes, private_voice, decode_from, the favourite, the provenance's «by»",
          not any(k in rec for k in ("parent", "source_tokens", "private_voice", "decode_from")) and not any(k in card["meta"] for k in ("favorite", "provenance", "private_voice"))
          and "Someone Private" not in flat and "secret.wav" not in flat, sorted(rec))
    ids = [x["id"] for x in rec["loras"]]
    check("a private term's adapter renamed (its two halves one name), the unpublished voices renamed, a published voice and a public adapter kept",
          ids[0] == LORAS[0]["id"] and ids[1] == ids[2] == "adapter-not-published-1" and ids[3] == "voice-adapter-not-published-1"
          and ids[4] == "voice-adapter-not-published-2" and ids[5] == LORAS[5]["id"] and rec["adapters"][0]["name"] == "voice-adapter-not-published-3", ids + [rec["adapters"][0]["name"]])
    check("an adapter's path of this machine and of another goes as its file's name alone", ids[6] == "own.safetensors" and ids[7] == "theirs.safetensors", ids[6:])
    check("no private term, no unpublished voice, no home folder, no login anywhere in the card; the title's private word masked",
          TERM not in flat.lower() and "testsinger" not in flat and "annareader" not in flat and HOME not in flat and "someoneelse" not in flat
          and (len(LOGIN) < 3 or LOGIN not in flat) and card["title"] == "Песня · ••• demo" and card["masked"] >= 5, card["title"])
    check("the amounts of every adapter kept", [(x["ar"], x["nar"]) for x in rec["loras"]] == [(x["ar"], x["nar"]) for x in LORAS])
    # no private terms' file (a release): the voices are masked all the same; a broken one: no card at all
    TERMS.rename(TERMS.with_suffix(".away"))
    t2, s2 = take_card.card_of(d, "9.9.9", KIT)
    ids2 = [x["id"] for x in json.loads(t2)["recipe"]["loras"]]
    check("with no private terms' file (a release) the unpublished voices are still renamed", "testsinger" not in t2 and "annareader" not in t2
          and ids2[3] == "voice-adapter-not-published-1", ids2)
    TERMS.with_suffix(".away").rename(TERMS)
    keep = TERMS.read_text(encoding="utf-8")
    TERMS.write_text(keep + "bad(regex\n", encoding="utf-8")
    t3, s3 = take_card.card_of(d, "9.9.9", KIT)
    check("a private terms' file that does not read: no card at all, said", t3 is None and "private terms" in s3, s3)
    TERMS.write_text(keep, encoding="utf-8")

    # ── FLAC, the round trip (after file_tags, as the download does)
    flac0 = audio("flac")
    tagged, _ = file_tags.tag(flac0, "flac", file_tags.song_of(d), software="Ruach Studio 9.9.9")
    flac1, said = take_card.put(d, tagged, "flac", "9.9.9", KIT, author="An Author")
    f = FLAC(io.BytesIO(flac1))
    check("FLAC: RUACH_TAKE holds the card, COMMENT names it, TITLE as the tags had it, ARTIST the author", said.startswith("card") and f.get("RUACH_TAKE")
          and f["COMMENT"][0].startswith("Ruach Studio take card") and f["TITLE"] == [META["title"]] and f["ARTIST"] == ["An Author"], said)
    check("FLAC: the audio sample for sample", np.array_equal(samples(flac1), samples(flac0)))
    found, why = take_card.find(flac1)
    got, why2 = take_card.accept(found) if found else (None, why)
    check("FLAC: the card found and read back whole", got is not None and got["recipe"] == rec and got["studio"] == "9.9.9" and not got["ignored"], why2)
    head = upload_guard.inspect(flac1)
    check("FLAC: the import's guard takes the file with its card", head.kind == "flac", head)
    # ── WAV, the round trip (after file_tags' ID3 chunk)
    wav0 = audio("wav")
    tagged, _ = file_tags.tag(wav0, "wav", file_tags.song_of(d))
    wav1, said = take_card.put(d, tagged, "wav", "9.9.9", KIT)
    cs = chunks(wav1)
    check("WAV: fmt, data and the tags' chunk kept, a LIST/INFO and the card's own «rsjs» added", said.startswith("card") and cs[:2] == [b"fmt ", b"data"]
          and b"LIST" in cs and cs[-1] == b"rsjs" and any(c.lower() == b"id3 " for c in cs), cs)
    check("WAV: the audio sample for sample", np.array_equal(samples(wav1), samples(wav0)))
    found, why = take_card.find(wav1)
    got, why2 = take_card.accept(found) if found else (None, why)
    check("WAV: the card found and read back whole", got is not None and got["recipe"] == rec, why2)
    check("WAV: the import's guard takes the file (every chunk inside the size it declares, nothing after it)", upload_guard.inspect(wav1).kind == "wav")
    info = wav1[wav1.find(b"INFO"):]
    check("WAV: INFO names the title, the Studio and the card", info.find(b"INAM") >= 0 and info.find("Песня".encode()) >= 0 and info.find(b"ISFT") >= 0
          and info.find(b"Ruach Studio take card") >= 0)
    wav2, _ = take_card.put(d, wav1, "wav", "9.9.9", KIT)
    check("WAV: a card put in again replaces the old one (one rsjs, one INFO list)", chunks(wav2).count(b"rsjs") == 1 and chunks(wav2).count(b"LIST") == 1
          and np.array_equal(samples(wav2), samples(wav0)))
    odd = take_card.embed(wav0, "wav", '{"schema":"ruach.take-card/1"}', {"title": "x"})
    check("WAV: a card of an odd length padded, the RIFF size right", len(odd) % 2 == 0 and int.from_bytes(odd[4:8], "little") == len(odd) - 8 and upload_guard.inspect(odd).kind == "wav")
    same, said = take_card.put(d, b"not audio at all", "wav", "9.9.9", KIT)
    check("a file that is not a WAV goes as it came, said", same == b"not audio at all" and said.startswith("no card"), said)
    same, said = take_card.put(d, b"ID3 nothing", "mp3", "9.9.9", KIT)
    check("an MP3 takes no card, said", same == b"ID3 nothing" and said.startswith("no card"), said)

    # ── lyrics that spell a script: the guard of the import never takes the card for one
    REQ2 = dict(REQ, lyrics="[Verse]\n<script>alert(1)</script>\n#!/bin/sh\n%PDF-1.4 This program cannot be run in DOS mode")
    json.dump(REQ2, open(d / "request.json", "w", encoding="utf-8"), ensure_ascii=False)
    w3, _ = take_card.put(d, wav0, "wav", "9.9.9", KIT)
    try:
        upload_guard.inspect(w3)
        ok = True
    except upload_guard.Refused as e:
        ok = e
    got, _ = take_card.accept(take_card.find(w3)[0])
    check("lyrics spelling a script: the guard takes the file, the lyrics come back exact", ok is True and got["recipe"]["lyrics"] == REQ2["lyrics"], ok)
    # ── past the size: the music codes left out first
    json.dump(dict(REQ, semantic_tokens=",".join(["31999"] * 240000)), open(d / "request.json", "w", encoding="utf-8"), ensure_ascii=False)
    t4, s4 = take_card.card_of(d, "9.9.9", KIT)
    c4 = json.loads(t4)
    check("a card past 1 MB leaves the music codes out, said in left_out, the rest whole", "semantic_tokens" not in c4["recipe"] and c4["left_out"] == ["music codes"]
          and c4["recipe"]["abc"] == REQ["abc"] and len(t4.encode()) < take_card.MAX_BYTES, s4)
    json.dump(REQ, open(d / "request.json", "w", encoding="utf-8"), ensure_ascii=False)

    # ── the malformed
    def flac_with(value):
        b = io.BytesIO(flac0)
        ff = FLAC(b)
        ff["RUACH_TAKE"] = value
        b.seek(0)
        ff.save(b)
        return b.getvalue()
    c, why = take_card.accept(take_card.find(flac_with("{not json"))[0])
    check("a card that is not JSON: none taken, said", c is None and "not JSON" in why, why)
    c, why = take_card.accept(json.dumps({"schema": "ruach.take-card/2", "recipe": {}}))
    check("a card of a later schema: none taken, said", c is None and "later form" in why, why)
    c, why = take_card.accept(json.dumps({"recipe": {"style": "x"}}))
    check("a JSON without the schema: none taken, said", c is None and "schema" in why, why)
    c, why = take_card.accept(json.dumps({"schema": "ruach.take-card/1", "studio": "3.0.0", "future": {"x": 1},
                                          "recipe": {"style": "kept", "seed": "12", "steps": True, "new_knob": 3}, "meta": {"model": 5, "stages": {}}}))
    check("wrong types and unknown keys: the known kept, the rest named in ignored", c is not None and c["recipe"] == {"style": "kept"} and c["meta"] == {"stages": {}}
          and sorted(c["ignored"]) == ["future", "meta.model", "recipe.new_knob", "recipe.seed", "recipe.steps"] and c["card"]["future"] == {"x": 1}, c and c["ignored"])

    # ── the lab: an import with the card and without, a download, the ZIP
    spec = importlib.util.spec_from_file_location("lab_under_test", HERE / "lab.py")
    lab = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lab)
    lab.KIT, lab.OUTPUTS, lab.USER_DIR = KIT, OUT, tmp / "user"
    lab.USER_DIR.mkdir(parents=True)
    (lab.USER_DIR / "settings.json").write_text("{}")
    flac_c, _ = take_card.put(d, flac0, "flac", "2.1.0", KIT)
    plain = lab.import_track("Песня.flac", "Песня", flac_c)
    pd = OUT / plain["name"]
    preq, pmeta = json.load(open(pd / "request.json", encoding="utf-8")), json.load(open(pd / "meta.json", encoding="utf-8"))
    check("the switch off: the same file imported as 2.1.0 imports it (no card read, model «import», nothing beside)", "card" not in plain
          and preq["style"] == "imported: Песня.flac" and pmeta["model"] == "import" and not (pd / "card.json").exists() and "card" not in preq["imported"], preq)
    full = lab.import_track("Песня.flac", "Песня", flac_c, card=True)
    fd = OUT / full["name"]
    freq, fmeta = json.load(open(fd / "request.json", encoding="utf-8")), json.load(open(fd / "meta.json", encoding="utf-8"))
    check("the switch on: a full card, its Studio said to the page", full.get("card", {}).get("studio") == "2.1.0" and full["card"]["take"] == NAME, full.get("card"))
    check("  the recipe in request.json: style, lyrics, score, seeds, the model, the decoder's key, the preset, the masked adapters",
          all(freq.get(k) == rec[k] for k in ("style", "lyrics", "abc", "lm_seed", "seed", "abc_seed", "backbone", "vae", "preset", "loras", "semantic_tokens")), sorted(freq))
    check("  marked imported from another Studio, with its version and the source take's id", freq["imported"]["card"]["studio"] == "2.1.0"
          and freq["imported"]["card"]["take"] == NAME and freq["imported"]["file"] == "Песня.flac", freq["imported"])
    check("  the title the card's (the file's own name was given), the passport's model and stages in meta.json, its length measured here",
          full["title"] == card["title"] and fmeta["model"] == META["model"] and fmeta["stages"] == META["stages"] and abs(fmeta["seconds"] - 2.0) < 0.01, full["title"])
    check("  the card whole beside it (card.json), the take an import still (its kind)", json.load(open(fd / "card.json", encoding="utf-8"))["recipe"] == rec
          and "-import-" in full["name"])
    typed = lab.import_track("Песня.flac", "My own name", flac_c, card=True)
    check("  a title typed stays", typed["title"] == "My own name" and json.load(open(OUT / typed["name"] / "request.json", encoding="utf-8"))["title"] == "My own name")
    wav_c, _ = take_card.put(d, wav0, "wav", "2.1.0", KIT)
    wv = lab.import_track("song.wav", "song", wav_c, card=True)
    check("a WAV with its card imported whole too", wv.get("card", {}).get("studio") == "2.1.0"
          and json.load(open(OUT / wv["name"] / "request.json", encoding="utf-8")).get("lm_seed") == REQ["lm_seed"], wv.get("card"))
    broken = lab.import_track("broken.flac", "broken", flac_with("{not json"), card=True)
    bq = json.load(open(OUT / broken["name"] / "request.json", encoding="utf-8"))
    check("a card that does not read: a plain import, said to the page", "not JSON" in broken.get("card", {}).get("error", "") and bq["style"] == "imported: broken.flac", broken)
    none = lab.import_track("plain.flac", "plain", flac0, card=True)
    check("a file without a card, the switch on: the import as ever, nothing said", "card" not in none)
    marked_req = dict(REQ, no_train=True)
    json.dump(marked_req, open(d / "request.json", "w", encoding="utf-8"), ensure_ascii=False)
    nt = lab.import_track("nt.flac", "nt", take_card.put(d, flac0, "flac", "2.1.0", KIT)[0], card=True)
    ntm = json.load(open(OUT / nt["name"] / "meta.json", encoding="utf-8"))
    check("a take its card marks never for training keeps the mark (HERESY 2241)", ntm.get("no_train") is True and ntm.get("provenance", {}).get("no_train") is True)
    json.dump(REQ, open(d / "request.json", "w", encoding="utf-8"), ensure_ascii=False)

    class Answer(io.BytesIO):
        headers = {"Content-Type": "audio/flac"}

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    lab.urllib.request.urlopen = lambda url, timeout=0: Answer(flac0 if "flac" in url else wav0)
    q = {"name": NAME, "format": "flac", "from": "/library/flac?name=" + NAME, "sign": "0"}
    off, h_off, _ = lab.c2pa_file(dict(q))
    on, h_on, _ = lab.c2pa_file(dict(q, card="1"))
    check("a download without card=1 carries no card (2.1.0's tags only); with it, the card and X-Card", "RUACH_TAKE" not in FLAC(io.BytesIO(off))
          and "X-Card" not in h_off and FLAC(io.BytesIO(on)).get("RUACH_TAKE") and h_on["X-Card"].startswith("card"), h_on.get("X-Card"))
    w_on, h_w, _ = lab.c2pa_file({"name": NAME, "format": "wav", "from": "/library/audio?name=" + NAME, "sign": "0", "card": "1"})
    check("a WAV download with card=1 carries it", b"rsjs" in chunks(w_on) and np.array_equal(samples(w_on), samples(wav0)), h_w.get("X-Card"))
    # the ZIP: its own song with the card, a branch of its tree with its own («file»), none of it without the switch
    (d / "audio.wav").write_bytes(wav0)
    (d / "derived" / "daw-1").mkdir(parents=True)
    (d / "derived" / "daw-1" / "mix.flac").write_bytes(flac0)
    json.dump({"id": "daw-1", "kind": "daw", "label": "DAW mix", "files": [{"name": "mix", "file": "mix.flac", "path": "derived/daw-1/mix.flac"}]},
              open(d / "derived" / "daw-1" / "manifest.json", "w", encoding="utf-8"))
    import collection

    def zipped(card_fn, fmt):
        j = collection.export_start(KIT, OUT, [NAME], fmt, True, sign=lambda dd, b, k, r: (b, "unsigned: off"), card=card_fn)
        for _ in range(300):
            s = collection.export_status(j["id"])
            if s["status"] != "running":
                break
            time.sleep(0.1)
        z = zipfile.ZipFile(collection.export_path(KIT, j["id"]))
        return s, {n: z.read(n) for n in z.namelist()}
    put_fn = lambda dd, b, kind, rel: take_card.put(dd, b, kind, "9.9.9", KIT, rel)
    s_on, files = zipped(put_fn, "wav")
    song = next(v for k, v in files.items() if k.endswith(".wav"))
    mix = next(v for k, v in files.items() if k.endswith(".flac"))
    mc, _ = take_card.accept(take_card.find(mix)[0])
    check("the ZIP with the switch: its song's WAV and its DAW mix carry the card, the mix's says its branch", s_on.get("cards") == 2 and b"rsjs" in chunks(song)
          and mc["file"] == {"kind": "daw", "label": "DAW mix", "name": "mix"} and mc["recipe"]["lm_seed"] == REQ["lm_seed"], s_on)
    s_off, files = zipped(None, "wav")
    check("the ZIP without it: as 2.1.0 packs it, no card in any file", "cards" not in s_off and all(b"rsjs" not in f and b"RUACH_TAKE" not in f for f in files.values()), s_off)
    # a mix take of its own: its card carries the take it was made from, and an import sings that one again
    MIX = "20261202-130000-01-mix-take-card-song"
    (OUT / MIX).mkdir()
    json.dump({"title": "Песня · mix 1", "created": 1796260000, "seconds": 2.0, "model": "daw"}, open(OUT / MIX / "meta.json", "w", encoding="utf-8"))
    json.dump({"title": "Песня · mix 1", "style": REQ["style"], "lyrics": REQ["lyrics"], "instrumental": False, "parent": NAME, "what": "mix",
               "take_mix": {"take": NAME, "title": "Песня", "branch": "daw-1"}}, open(OUT / MIX / "request.json", "w", encoding="utf-8"))
    tm, _ = take_card.card_of(OUT / MIX, "9.9.9", KIT)
    cm = json.loads(tm)
    mixed = lab.import_track("mix.flac", "mix", take_card.put(OUT / MIX, flac0, "flac", "9.9.9", KIT)[0], card=True)
    mq = json.load(open(OUT / mixed["name"] / "request.json", encoding="utf-8"))
    check("a mix take's card names its source take with its recipe; imported, it sings the source again under the mix's own title",
          cm["source"]["take"] == NAME and cm["source"]["recipe"]["lm_seed"] == REQ["lm_seed"] and "take_mix" not in cm["recipe"] and "parent" not in cm["recipe"]
          and mq["lm_seed"] == REQ["lm_seed"] and mq["title"] == "Песня · mix 1" and mq["imported"]["card"]["of"] == card["title"], mq.get("imported"))
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print(f"{len(good)} passed, {len(bad)} failed")
sys.exit(1 if bad else 0)
