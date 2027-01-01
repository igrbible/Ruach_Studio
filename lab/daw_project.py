"""HERESY 3123 · DAW Ф2 · 01 (Viktor 29.11.2026: «позволить пользователю использовать DAW как отдельно стоящий инструмент с чистым проектом, не
якорясь ни на импортированном дубле, ни на выхлопе из Музыканта или Огранщика… Вот только где хранить такие проекты? В мире музыканта в
Библиотекаре… име возможность пролинковать выхлопы DAW в Библиотекаря, откуда также можно будет по отдельному кругу загнать тот или иной выхлоп в
Cover, обратно в Огранщика и в Видеографа со Чтецом»; «DAW как отдельный инструмент с твоими советами одобряю. Только наш старый мир Творца давно
уже мир Музыканта»): the DAW as a tool of its own, a project from nothing.

A project is a take of the one Library in the Musician's world (its realm written on it): its sound silence at 48 kHz for the length asked (seconds,
or bars at a tempo in a meter), its request saying so ({"project": {seconds, bpm, num, den, bars}}). Its set of stems (derived/stems-project, mode
"project") holds no stem: every lane is one a file laid (daw.added_strips: a MIDI file's parts, a sound file of one's own, the console's MIDI
orchestra, a layer from the shelf), and it has no rest. Its bar grid is its own tempo and meter, never heard. A file longer than the project grows
it: its silence and every sound of its tree of the project's length padded with silence to the new end, whole bars when it was made in bars. Its
DAW mix lands in its tree as ever and beside it as a take of its own («from project N»): the project its parent, the Musician's, filed where the
project stands, so Cover, the Refiner, the Videographer and the Narrator take it as any take.

    new(outputs, title, spec, check_name)      the project's take folder, made: {name, title, seconds, project, set}
    of(d)                                      its project block ({seconds, bpm, num, den, bars}), or None for any other take
    grow(d, seconds)                           grown to hold `seconds` (whole bars): {grown, from, seconds, files}
    audio_lane(d, filename, body, grow)        a sound file of one's own as a lane: the branch's manifest
    grid(d, change)                            its bar grid in bargrid's shape, from its tempo and meter; `change` what the hand sets, kept
    mix_take(outputs, d, mix_file, did, fmt, realm)   a DAW mix of the project (HERESY 3161: or of any take, asked) as a take of its own:
                                               {name, title, seconds}, titled in the page's words (HERESY 3160)
"""
import json
import math
import os
import re
import shutil
import subprocess
import tempfile
import time
import unicodedata
from pathlib import Path

import numpy as np
import soundfile as sf
import failwords
import jobtable

import take_audio

RATE = 48000
SET = "derived/stems-project"
MAX_S = 3600.0                                          # an hour at most
METERS = (2, 3, 4, 5, 6, 7, 9, 12)                      # beats a bar, as bargrid.METERS
NOTES = (2, 4, 8, 16)                                   # the meter's note
GRID = "projectgrid.json"                               # what the hand set on the project's grid
SOUNDS = (".wav", ".flac")
BLOCK = 1 << 20
# a sound file's name → the stem kind the console's MIDI orchestra offers instruments for (orchestra.STEMS), as midi_lanes.ORCH does for a part
FAMILY = ((("drum", "kick", "snare", "hihat", "perc", "beat"), "drums"), (("bass",), "bass"), (("piano", "keys", "rhodes"), "piano"),
          (("guitar", "gtr"), "guitar"), (("sax", "flute", "trumpet", "horn", "clarinet", "brass", "wind"), "winds"))


def _slug(text, n=40):
    t = unicodedata.normalize("NFKD", str(text or "")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")[:n].strip("-")


def bar_seconds(bpm, num, den):
    """A bar's length: num beats of the meter's note at bpm quarter notes a minute."""
    return num * 60.0 / float(bpm) * 4.0 / den


def plan(spec):
    """The project asked for, checked: {seconds, bpm, num, den, bars} (bars None when its length was given in seconds); ValueError in words."""
    spec = dict(spec or {})
    m = re.fullmatch(r"\s*(\d{1,2})\s*/\s*(\d{1,2})\s*", str(spec.get("meter") or "4/4"))
    if not m or int(m.group(1)) not in METERS or int(m.group(2)) not in NOTES:
        raise ValueError("a meter of 2, 3, 4, 5, 6, 7, 9 or 12 beats of a half, a quarter, an eighth or a sixteenth: 4/4, 3/4, 6/8…")
    num, den = int(m.group(1)), int(m.group(2))
    try:
        bpm = float(spec.get("bpm") or 120)
    except (TypeError, ValueError):
        raise ValueError("the tempo is a number of beats a minute")
    if not math.isfinite(bpm) or not 20 <= bpm <= 400:
        raise ValueError("a tempo of 20 to 400 beats a minute")
    bars = None
    if spec.get("bars") not in (None, ""):
        try:
            bars = int(spec["bars"])
        except (TypeError, ValueError):
            raise ValueError("bars: a whole number")
        if bars < 1:
            raise ValueError("a project of one bar at least")
        seconds = bars * bar_seconds(bpm, num, den)
    else:
        try:
            seconds = float(spec.get("seconds"))
        except (TypeError, ValueError):
            raise ValueError("the project's length: its bars, or its seconds")
        if not math.isfinite(seconds) or seconds < 1:
            raise ValueError("a project of one second at least")
    if seconds > MAX_S:
        raise ValueError(f"a project of an hour at most ({seconds / 60:.0f} minutes asked)")
    return {"seconds": round(seconds, 4), "bpm": round(bpm, 3), "num": num, "den": den, "bars": bars}


def _silence(path, frames, rate=RATE):
    with sf.SoundFile(str(path), "w", samplerate=rate, channels=2, subtype="PCM_24", format="WAV") as f:
        z = np.zeros((min(max(frames, 1), BLOCK), 2), dtype=np.float32)
        left = frames
        while left > 0:
            k = min(left, len(z))
            f.write(z[:k])
            left -= k


def _meta(d, title, seconds, realm="creator"):
    """A take's meta.json as the Library reads it (lab.py import_track's fields), made by the DAW, the Musician's written on it (HERESY 3161: a mix of
    a take of another realm, that realm's)."""
    Path(Path(d) / "meta.json").write_text(json.dumps({"title": title, "created": int(time.time()), "seconds": round(seconds, 4), "format": "wav24", "favorite": False, "truncated": False,
               "render_seconds": 0, "song": 0, "variation": 0, "provided_score": False, "model": "daw", "realm": realm}, ensure_ascii=False, indent=4), encoding="utf-8")


def _folder(outputs, kind, title):
    """A new take's folder, <stamp>-<k>-<kind>-<slug>: two in the same second -01-, -02-… (as import_track names its)."""
    stamp, k = time.strftime("%Y%m%d-%H%M%S"), 1
    while True:
        d = Path(outputs) / f"{stamp}-{k:02d}-{kind}-{_slug(title) or kind}"
        try:
            d.mkdir(parents=True)
            return d
        except FileExistsError:
            if k >= 99:
                raise
            k += 1


def new(outputs, title, spec, check_name=None):
    """The project's take in `outputs`: its silence (48 kHz, 24-bit, two sides), its meta (the Musician's), its request (the project's block) and
    its set of stems, empty. check_name: the names' rule (lab.py passes name_rule.check), a title it refuses said before anything is made."""
    p = plan(spec)
    title = str(title or "").strip() or "DAW project"
    if check_name:
        title = check_name(title, 200)
    d = _folder(outputs, "project", title)
    try:
        frames = int(round(p["seconds"] * RATE))
        _silence(d / "audio.wav", frames)
        _meta(d, title, frames / RATE)
        Path(d / "request.json").write_text(json.dumps({"title": title, "style": "DAW project", "lyrics": "", "instrumental": False, "project": p}, ensure_ascii=False), encoding="utf-8")
        sd = d / SET
        sd.mkdir(parents=True)
        Path(sd / "manifest.json").write_text(json.dumps({"id": "stems-project", "kind": "stems", "parent": d.name, "mode": "project", "source": "the take", "label": "DAW project",
                   "models": [], "files": [], "created": time.strftime("%Y-%m-%d %H:%M")}, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        shutil.rmtree(d, ignore_errors=True)
        raise
    return {"name": d.name, "title": title, "seconds": round(frames / RATE, 3), "project": p, "set": SET}


def of(d):
    """The project's block of take folder d ({seconds, bpm, num, den, bars}), or None: a take that is no project."""
    try:
        r = json.loads(Path(Path(d) / "request.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    p = r.get("project") if isinstance(r, dict) else None
    return dict(p) if isinstance(p, dict) and p.get("bpm") and p.get("num") and p.get("den") else None


def _pad(f, fi, frames):
    """A sound file padded with silence (or cut) to `frames`, in its own format, block by block, written whole before it takes the file's place."""
    tmp = f.with_name("." + f.stem + ".grow" + f.suffix)
    with sf.SoundFile(str(f)) as a, sf.SoundFile(str(tmp), "w", samplerate=fi.samplerate, channels=fi.channels, subtype=fi.subtype, format=fi.format) as b:
        left = frames
        while left > 0:
            x = a.read(min(left, BLOCK), dtype="float64", always_2d=True)
            if not len(x):
                break
            b.write(x)
            left -= len(x)
        z = np.zeros((min(max(left, 1), BLOCK), fi.channels))
        while left > 0:
            k = min(left, len(z))
            b.write(z[:k])
            left -= k
    os.replace(tmp, f)


def grows_to(d, seconds):
    """What grow() would make of the project, nothing changed: (its block, its sound, the rate, the frames it has, the frames it would have, its bars)."""
    p = of(d)
    if not p:
        raise ValueError("only a DAW project grows: a take keeps its length")
    src = Path(d) / "audio.wav"
    info = sf.info(str(src))
    rate, old = info.samplerate, info.frames
    want, bars = float(seconds), None
    if p.get("bars"):
        bar = bar_seconds(p["bpm"], p["num"], p["den"])
        bars = max(int(p["bars"]), int(math.ceil(want / bar - 1e-6)))
        want = bars * bar
    if want <= old / rate + 1e-3:
        return p, src, rate, old, old, bars
    if want > MAX_S:
        raise ValueError(f"the project would grow past an hour ({want / 60:.0f} minutes)")
    return p, src, rate, old, int(round(want * rate)), bars


def grow(d, seconds):
    """The project grown to hold `seconds` (to the end of that bar when it was made in bars): its silence and every sound of its tree of its
    length and rate (the lanes, their versions, its mixes) padded with silence to the new end, so each stays of the project's length; its meta, its
    block and its peaks follow. Nothing when it is long enough already. lab.py calls it only while nothing runs on the take."""
    d = Path(d)
    p, src, rate, old, frames, bars = grows_to(d, seconds)
    if frames <= old:
        return {"grown": False, "seconds": round(old / rate, 3)}
    tree = sorted(x for x in (d / "derived").rglob("*") if x.suffix.lower() in SOUNDS and x.is_file()
                  and not any(q.name.endswith(".part") for q in x.relative_to(d).parents))
    n = 0
    for f in [src] + tree:
        try:
            fi = sf.info(str(f))
        except (OSError, RuntimeError, ValueError):
            continue
        if fi.samplerate == rate and abs(fi.frames - old) <= 0.05 * rate:
            _pad(f, fi, frames)
            n += 1
    try:
        m = json.loads(Path(d / "meta.json").read_text(encoding="utf-8"))
        m["seconds"] = round(frames / rate, 4)
        Path(d / "meta.json").write_text(json.dumps(m, ensure_ascii=False, indent=4), encoding="utf-8")
    except (OSError, ValueError):
        pass
    r = json.loads(Path(d / "request.json").read_text(encoding="utf-8"))
    r["project"] = dict(p, seconds=round(frames / rate, 4), bars=bars if p.get("bars") else None)
    Path(d / "request.json").write_text(json.dumps(r, ensure_ascii=False), encoding="utf-8")
    (d / "peaks.json").unlink(missing_ok=True)          # drawn again from the new sound
    return {"grown": True, "from": round(old / rate, 3), "seconds": round(frames / rate, 3), "files": n}


def family_of(name):
    """The orchestra's stem kind a sound file's name says (drums, bass, piano, guitar, winds), or ""."""
    low = str(name or "").lower()
    return next((fam for words, fam in FAMILY if any(w in low for w in words)), "")


def _track(d, base):
    """A lane's name the take has not yet: base, base_2, base_3…"""
    taken = set()
    for mp in Path(d).glob("derived/*/manifest.json"):
        try:
            man = json.loads(Path(mp).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        for f in man.get("files") or []:
            for k in ("track", "name"):
                if f.get(k):
                    taken.add(str(f[k]))
    name, k = base, 2
    while name in taken:
        name, k = f"{base}_{k}", k + 1
    return name


def audio_lane(d, filename, body, grow=None, voice=None):
    """A sound file of one's own as a lane of take folder d: a branch derived/audiolane-<stamp>/ whose one file says its "track" (daw.added_strips),
    at the take's rate and on two sides, from its start, padded with silence to its length. Longer than a project, the project grows first
    (`grow(seconds)`, lab.py's, which checks that nothing runs on it); longer than any other take, it is cut at the take's end and the manifest says
    by how much. Refused aloud for what upload_guard or ffmpeg cannot read. voice (HERESY 3486): the lane is the voice of another song, {of: its take,
    …how it followed this one}: named so, and the manifest keeps it."""
    import upload_guard
    d = Path(d)
    src = take_audio.need(d)                             # HERESY 3571
    head = upload_guard.inspect(body)                   # WAV, FLAC, OGG, MP3 or a phone's M4A, AAC, 3GP, AMR by its bytes, never by its name
    rate = sf.info(str(src)).samplerate
    with tempfile.TemporaryDirectory(prefix="audiolane-") as tmp:
        kept, got = upload_guard.keep(body, tmp, "source", head)
        wav = Path(tmp) / "lane.wav"
        down = ["-ac", "2"] if int((got or {}).get("channels") or 2) > 2 else []   # more than two sides mixed down; one side kept as it is, laid on both below
        p = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(kept), "-t", str(int(MAX_S) + 1)] + down + ["-ar", str(rate), "-c:a", "pcm_f32le", str(wav)],
                           capture_output=True, text=True, timeout=600, encoding="utf-8", errors="replace")
        if p.returncode != 0:
            raise ValueError("ffmpeg could not read it: " + failwords.cause(p.stderr, "?", code=p.returncode))
        x, _ = sf.read(str(wav), dtype="float32", always_2d=True)
    x = np.repeat(x[:, :1], 2, axis=1) if x.shape[1] == 1 else x[:, :2]   # a mono file at its own level on both sides, as the DAW plays one
    if not len(x):
        raise ValueError("the file holds no sound")
    secs = len(x) / rate
    grown = None
    jobtable.lands()                                    # HERESY 3573: the last work of a job that lays a voice (3486): a Stop up to here changes nothing
    if of(d) and secs > sf.info(str(src)).frames / rate + 1e-3:
        if secs > MAX_S:
            raise ValueError(f"a file of an hour at most in a project ({secs / 60:.0f} minutes)")
        if grow is None:
            raise ValueError("the project would have to grow to hold this file")
        grown = grow(secs)
    frames = sf.info(str(src)).frames                   # the take's length now (a project grown already)
    cut = max(0.0, (len(x) - frames) / rate)
    x = np.pad(x, ((0, max(0, frames - len(x))), (0, 0)))[:frames]
    stem = Path(str(filename or "audio")).stem.strip()[:80] or "audio"
    word = "Voice" if voice else "Audio"
    track = _track(d, word.lower() + "_" + (_slug(stem, 24).replace("-", "_") or "lane"))
    oid, k = "audiolane-" + time.strftime("%Y%m%d-%H%M%S"), 2
    while (d / "derived" / oid).exists() or (d / "derived" / (oid + ".part")).exists():
        oid, k = oid.split("~")[0] + f"~{k}", k + 1
    tmpd = d / "derived" / (oid + ".part")
    tmpd.mkdir(parents=True)
    try:
        fname = track + ".flac"
        sf.write(str(tmpd / fname), np.clip(x, -1.0, 1.0), rate, subtype="PCM_24")
        f = {"file": fname, "path": f"derived/{oid}/{fname}", "kind": "audio", "track": track, "title": f"{word} · {stem}", "name": f"{word} · {stem}",
             "seconds": round(frames / rate, 2)}
        if family_of(stem) and not voice:
            f["family"] = family_of(stem)
        man = {"id": oid, "kind": "audio-lane", "parent": d.name, "source": f"voice of {voice.get('of')}" if voice else "import:" + Path(str(filename or "audio")).name[:200],
               "label": f"{word} · " + (stem if voice else Path(str(filename or "audio")).name[:200]), "file_seconds": round(secs, 3), "cut_seconds": round(cut, 3),
               "files": [f], "created": time.strftime("%Y-%m-%d %H:%M")}
        if grown and grown.get("grown"):
            man["grown"] = grown
        if voice:
            man["voice"] = voice
        Path(tmpd / "manifest.json").write_text(json.dumps(man, ensure_ascii=False, indent=2), encoding="utf-8")
        tmpd.rename(d / "derived" / oid)
    except Exception:
        shutil.rmtree(tmpd, ignore_errors=True)
        raise
    return man


def _settle(s, change):
    """What the hand sets on the project's grid, as bargrid.settle takes it: {factor: ×2 or ÷2, multiplied in; downbeat: a second a bar begins
    on (null: 0 s); num: beats a bar (null: the project's); reset: true}."""
    s, change = dict(s or {}), dict(change or {})
    if change.get("reset"):
        s = {}
    if "factor" in change:
        f = float(change["factor"]) * float(s.get("factor") or 1.0)
        if not 0.24 <= f <= 4.01:
            raise ValueError("the grid's tempo can be set from a quarter to four times the project's")
        s["factor"] = round(f, 4) if abs(f - 1) > 1e-6 else None
    if "downbeat" in change:
        v = change["downbeat"]
        if v is not None and not (isinstance(v, (int, float)) and 0 <= float(v) <= 86400):
            raise ValueError("downbeat: a second of the project, or null")
        s["downbeat"] = None if v is None else round(float(v), 3)
    if "num" in change:
        v = change["num"]
        if v is not None and int(v) not in METERS:
            raise ValueError(f"num: beats a bar, one of {list(METERS)}, or null")
        s["num"] = None if v is None else int(v)
    return {k: v for k, v in s.items() if v is not None}


def grid(d, change=None):
    """The project's bar grid in bargrid's shape: bargrid.derive on the beats of its own tempo and meter from 0 s (nothing heard), with what the
    hand set (projectgrid.json); `change` sets that and keeps it."""
    import bargrid
    d = Path(d)
    p = of(d)
    if not p:
        raise ValueError("not a DAW project")
    f = d / GRID
    try:
        s = json.loads(f.read_text(encoding="utf-8")).get("settings") or {}
    except (OSError, ValueError, AttributeError):
        s = {}
    if change is not None:
        s = _settle(s, change)
        tmp = f.with_name(f.name + ".part")
        tmp.write_text(json.dumps({"settings": s}), encoding="utf-8")
        os.replace(tmp, f)
    seconds = sf.info(str(d / "audio.wav")).duration
    ibi = 60.0 / p["bpm"] * 4.0 / p["den"]
    n = int(max(seconds, 8 * ibi) / ibi) + 2
    heard = {"beats": [round(i * ibi, 4) for i in range(n)], "strength": [1.0] * n, "seconds": seconds}
    out = bargrid.derive(heard, (float(p["bpm"]), int(p["num"]), int(p["den"]), "score"), dict(s, downbeat=s.get("downbeat", 0.0)), "", None, seconds)
    out.update(how="project", prior={"bpm": p["bpm"], "from": "project"}, settings=s, score_from="", changes=None, phase_sure=True,
               phase_how="set by hand" if s.get("downbeat") is not None else "the project's")
    lv = out.get("level") or 1.0
    out["said"] = (f"the project's {p['bpm']:g} bpm" + (f", its beats ×{lv:g}" if lv != 1.0 else "") + f"; {out['num']}/{out['den']}" +
                   (f", bar 1 at {out['bars'][0]:.2f} s" if out.get("bars") else ""))
    return out


MIX_TITLE = "{0} \u00b7 mix {1}"


def mix_title(fmt, title, k):
    """HERESY 3160 (the DAW follow-ups of 02.12.2026: «the mix take's title in the page's language»): a mix take's title in the words the page sends,
    its own «{0} · mix {1}» (Russian «{0} · сведение {1}»): {0} the take's title, {1} the mix's number, each once. A form without both, with
    a line break or longer than 60 is the English one. A title made before stays as it was written."""
    fmt = str(fmt or "")
    if fmt.count("{0}") != 1 or fmt.count("{1}") != 1 or len(fmt) > 60 or "\n" in fmt or "\r" in fmt:
        fmt = MIX_TITLE
    return re.sub(r"\{([01])\}", lambda m: (title, str(k))[int(m.group(1))], fmt)[:200]


def _made_take(p):
    """Whether the DAW mix whose manifest.json is `p` became a take of its own."""
    try:
        return bool(json.loads(Path(p).read_text(encoding="utf-8")).get("take"))
    except (OSError, ValueError, AttributeError):
        return False


def mix_take(outputs, d, mix_file, did, fmt=None, realm=None):
    """A DAW mix of project d (its file in the mix's branch being written) as a take of its own beside it: its sound the mix (48 kHz 24-bit WAV),
    titled «<project> · mix N», the project its parent («what»: mix), the Musician's written on it, its request saying from which project and mix.
    HERESY 3160: the title in the page's words (`fmt`, mix_title). HERESY 3161 (the DAW follow-ups of 02.12.2026: «as a separate take» for an ordinary
    take): d may be any take whose mix was asked as a take: its request says from which take and mix (take_mix), the take's style, lyrics and
    instrumental along (the same song), the take's realm written on it (`realm`), N its number among the take's mixes that became takes.
    → {name, title, seconds}"""
    d = Path(d)
    proj = of(d)
    try:
        ptitle = json.loads(Path(d / "meta.json").read_text(encoding="utf-8")).get("title") or d.name
    except (OSError, ValueError):
        ptitle = d.name
    if proj:
        k = 1 + sum(1 for _ in d.glob("derived/daw-*/manifest.json"))   # this mix's number among the project's
    else:
        k = 1 + sum(1 for p in d.glob("derived/daw-*/manifest.json") if _made_take(p))   # among the take's mixes that became takes
    title = mix_title(fmt, ptitle, k)
    try:
        preq = {} if proj else json.loads(Path(d / "request.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        preq = {}
    preq = preq if isinstance(preq, dict) else {}
    nd = _folder(outputs, "mix", ptitle)
    try:
        fi = sf.info(str(mix_file))
        with sf.SoundFile(str(mix_file)) as a, sf.SoundFile(str(nd / "audio.wav"), "w", samplerate=fi.samplerate, channels=2, subtype="PCM_24", format="WAV") as b:
            while True:
                x = a.read(BLOCK, dtype="float64", always_2d=True)
                if not len(x):
                    break
                b.write(np.repeat(x[:, :1], 2, axis=1) if x.shape[1] == 1 else x[:, :2])
        secs = fi.frames / fi.samplerate
        _meta(nd, title, secs, "creator" if proj else (realm or "creator"))
        if proj:
            req = {"title": title, "style": f"from the DAW project «{ptitle}»", "lyrics": "", "instrumental": False, "parent": d.name, "what": "mix",
                   "project_mix": {"project": d.name, "title": ptitle, "branch": did}}
        else:
            req = {"title": title, "style": str(preq.get("style") or ""), "lyrics": str(preq.get("lyrics") or ""), "instrumental": bool(preq.get("instrumental")),
                   "parent": d.name, "what": "mix", "take_mix": {"take": d.name, "title": ptitle, "branch": did}}
        Path(nd / "request.json").write_text(json.dumps(req, ensure_ascii=False), encoding="utf-8")
    except Exception:
        shutil.rmtree(nd, ignore_errors=True)
        raise
    return {"name": nd.name, "title": title, "seconds": round(secs, 3)}
