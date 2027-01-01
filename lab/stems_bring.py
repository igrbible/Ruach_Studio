"""HERESY 3576 (SanFranRan, GitHub #58, 29.12.2026: «As I can split stems in my DAWs, how about a Refiner bridge … to make it usable with older cards
like GTX 10xx?»; Viktor the same night: «допиши „Принести свои стемы"»): stems split elsewhere become a real set of the Studio (derived/stems-own), so
every step made for stems sees them. No PyTorch, no card: ffmpeg, numpy, soundfile.

Two ways: a new take made of the stems (its sound their sum), or a set beside a take that is here already (the stems of its own length).

The page sends the files one at a time (`part`), says which part each one is, then asks for the set (`make`):

    part(cache, id, n, filename, body)     a file kept under cache/stems-bring/ID: {id, n, file, seconds, rate, channels, guess}
    drop(cache, id)                        the files kept are let go
    lay(cache, id, parts, rate, frames)    [{n, name}] → the lanes: those of one name summed, all of one length, padded with silence
    lanes_of(got)                          what the steps ask for by name: the whole voice of its lead and backing, the instrumental of the rest
    write(d, lanes, given, …)              the set in take folder d: its manifest

Nothing is guessed in silence: `guess` is only the page's first proposal, the user names each file; a stem that starts late cannot be known, and the
page says so («every file from the song's very start»)."""
import json
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

import numpy as np
import soundfile as sf

import failwords
import no_train

ROOT = "stems-bring"
SET = "stems-own"
NAMES = {"vocals": "Vocals", "lead_vocal": "Lead Vocal", "backing_vocals": "Backing Vocals", "drums": "Drums", "bass": "Bass", "guitar": "Guitar",
         "piano": "Piano", "winds": "Winds", "other": "Other", "instrumental": "Instrumental"}
VOICE = ("vocals", "lead_vocal", "backing_vocals")
MAX_FILES, MAX_S, KEEP_S = 48, 3600, 6 * 3600
TOL_S = 0.05                                             # daw.set_info's own rule for a version
RATES = (44100, 48000)
# first match wins: what says «no voice» before what says «voice», the lead and the backing before the voice
GUESS = [("instrumental", r"instrumental|no[ _-]?voc|karaoke|backing[ _-]?track|минус|інструментал|инструментал"),
         ("backing_vocals", r"back(ing|ground)?[ _-]*(vo(x|c)|voice)|\bbgv|\bbvs?\b|harmon(y|ies)|choir|бэк|бек|\bхор"),
         ("lead_vocal", r"(lead|main)[ _-]*(vo(x|c)|voice)"),
         ("vocals", r"\bvo(x|c)|voice|singer|acap|голос|вокал"),
         ("drums", r"drum|\bkick|snare|\bhi?hat|\bhats?\b|\btoms?\b|cymbal|\bperc|\bride\b|\bcrash|бараб|ударн|бочк"),
         ("bass", r"\bbass|\b808|\bsub\b|\bбас"),
         ("guitar", r"guitar|\bgtr|гитар|гітар"),
         ("piano", r"piano|\bkeys|rhodes|клавиш|рояль|фортеп|піан|пиан"),
         ("winds", r"\bwinds?\b|brass|\bsax|flute|trumpet|\bhorns?\b|duduk|флейт|саксофон|дудук|духов")]
_ID = re.compile(r"[0-9a-f]{16}")


def guess(filename):
    s = re.sub(r"[\W_]+", " ", Path(str(filename or "")).stem.lower())   # «03_Lead-Vox» as words
    return next((n for n, p in GUESS if re.search(p, s)), "other")


def _dir(cache, bid):
    if not _ID.fullmatch(str(bid or "")):
        raise ValueError("no such upload of stems")
    return Path(cache) / ROOT / bid


def sweep(cache, now=None):
    """The uploads left behind (a page closed half-way): gone after six hours."""
    root, now = Path(cache) / ROOT, now or time.time()
    for p in root.iterdir() if root.is_dir() else []:
        try:
            if now - p.stat().st_mtime > KEEP_S:
                shutil.rmtree(p, ignore_errors=True)
        except OSError:
            pass


def drop(cache, bid):
    shutil.rmtree(_dir(cache, bid), ignore_errors=True)
    return {"id": bid, "dropped": True}


def part(cache, bid, n, filename, body, held=None):
    """held(path, body) → (by, why) when the file says never for training (lab._import_no_train), kept with it and said on what is made of it."""
    import upload_guard
    sweep(cache)
    d, n = _dir(cache, bid), int(n)
    if not 0 <= n < MAX_FILES:
        raise ValueError(f"{MAX_FILES} stems at most")
    head = upload_guard.inspect(body)                    # by its bytes, never by its name
    d.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="part-", dir=d) as tmp:
        kept, got = upload_guard.keep(body, tmp, "source", head)
        rate = int((got or {}).get("rate") or (got or {}).get("sample_rate") or 0) or _rate(kept)
        never = held(kept, body) if held else None
        wav = Path(tmp) / "x.wav"
        _ffmpeg(kept, wav, rate if rate in RATES else 48000)
        x = sf.info(str(wav))
        if not x.frames:
            raise ValueError("the file holds no sound")
        if x.frames / x.samplerate > MAX_S:
            raise ValueError("a stem of an hour at most")
        wav.replace(d / f"{n:02d}.wav")
    row = {"n": n, "file": Path(str(filename or "stem")).name[:200], "seconds": round(x.frames / x.samplerate, 3), "rate": x.samplerate,
           "channels": x.channels, "guess": guess(filename)}
    if never:
        row["no_train"] = list(never)
    (d / f"{n:02d}.json").write_text(json.dumps(row, ensure_ascii=False), encoding="utf-8")
    return dict(row, id=bid)


def _rate(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=sample_rate", "-of", "csv=p=0", str(p)],
                       capture_output=True, text=True, timeout=60, encoding="utf-8", errors="replace")
    m = re.search(r"\d+", r.stdout or "")
    return int(m.group()) if m else 48000


def _ffmpeg(src, dst, rate):
    p = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(src), "-vn", "-t", str(MAX_S + 1), "-ar", str(rate), "-c:a", "pcm_f32le", str(dst)],
                       capture_output=True, text=True, timeout=600, encoding="utf-8", errors="replace")
    if p.returncode != 0:
        raise ValueError("ffmpeg could not read it: " + failwords.cause(p.stderr, code=p.returncode))   # HERESY 3573


def _two(x):
    return np.repeat(x[:, :1], 2, axis=1) if x.shape[1] == 1 else x[:, :2]


def lay(cache, bid, parts, rate=None, frames=None):
    """→ ({name: samples}, rate, [what each file was]). rate and frames: the take's, when the set goes beside one; a length that is not the take's is refused."""
    d = _dir(cache, bid)
    if not isinstance(parts, list) or not 1 <= len(parts) <= MAX_FILES:
        raise ValueError(f"say what each stem is: 1 to {MAX_FILES} of them")
    rows, seen = [], set()
    for p in parts:
        n, name = int(p.get("n", -1)), str(p.get("name") or "")
        if name not in NAMES:
            raise ValueError(f"a stem is one of {', '.join(NAMES)}")
        if n in seen or not (d / f"{n:02d}.json").is_file():
            raise ValueError("a stem of this upload is not here any more: bring the files again")
        seen.add(n)
        rows.append(dict(json.loads((d / f"{n:02d}.json").read_text(encoding="utf-8")), name=name))
    have = {r["name"] for r in rows}
    if "vocals" in have and have & {"lead_vocal", "backing_vocals"}:
        raise ValueError("the whole voice and its lead or backing are the same sound twice: bring one or the other")
    if "instrumental" in have and have - set(VOICE) - {"instrumental"}:
        raise ValueError("the whole instrumental and its parts are the same sound twice: bring one or the other")
    if rate is None:
        rates = {r["rate"] for r in rows}
        rate = rates.pop() if len(rates) == 1 else 48000
    if frames is None:
        frames = max(int(round(r["seconds"] * rate)) for r in rows)
    else:
        off = [r for r in rows if abs(r["seconds"] - frames / rate) > TOL_S]
        if off:
            raise ValueError(f"«{off[0]['file']}» is {off[0]['seconds']:.2f} s long and the take {frames / rate:.2f} s: export every stem from the song's very start to its end")
    out = {}
    with tempfile.TemporaryDirectory(prefix="lay-", dir=d) as tmp:
        for r in rows:
            f = d / f"{r['n']:02d}.wav"
            if r["rate"] != rate:
                _ffmpeg(f, Path(tmp) / "r.wav", rate)
                f = Path(tmp) / "r.wav"
            x = _two(sf.read(str(f), dtype="float32", always_2d=True)[0])[:frames]
            lane = out.setdefault(r["name"], np.zeros((frames, 2), np.float32))
            lane[:len(x)] += x                           # two files of one part (a kick and a snare) are one lane, their sum
            r["padded_s"] = round(max(0, frames - len(x)) / rate, 3)
    return out, rate, rows


def lanes_of(got):
    """The lanes with what the steps look for by name beside them: vocals (the lead and the backing summed) and instrumental (all that is no voice).
    → (lanes, [names made here]). A lane made here stands for its parts: the DAW and the Remaster play the parts, never both (daw.PARTS)."""
    out, made = dict(got), []
    if "vocals" not in out and ("lead_vocal" in out or "backing_vocals" in out):
        out["vocals"] = sum(out[n] for n in ("lead_vocal", "backing_vocals") if n in out)
        made.append("vocals")
    band = [n for n in got if n not in VOICE and n != "instrumental"]
    if "instrumental" not in out and band:
        out["instrumental"] = sum(out[n] for n in band)
        made.append("instrumental")
    return out, made


def mix_of(got):
    """The sum of what was brought (nothing twice) and by how many dB all of it must go down to stay under full scale, 0 when it fits."""
    x = sum(got.values())
    peak = float(np.abs(x).max()) if len(x) else 0.0
    if peak <= 1e-6:
        raise ValueError("these stems are silent")
    return x, round(max(0.0, 20 * np.log10(peak / 0.985)), 2) if peak > 0.985 else 0.0


def held_of(rows):
    return next((tuple(r["no_train"]) for r in rows if r.get("no_train")), None)


def write(d, lanes, made, rate, rows, lowered_db=0.0):
    d = Path(d)
    did, k = SET, 2
    while (d / "derived" / did).exists():
        did, k = f"{SET}-{k}", k + 1
    tmp = d / "derived" / (did + ".part")
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    try:
        files, gain, order = [], 10 ** (-lowered_db / 20), list(NAMES)
        for name in sorted(lanes, key=order.index):
            x = lanes[name] * gain
            over = float(np.abs(x).max()) if len(x) else 0.0
            sf.write(str(tmp / f"{name}.flac"), np.clip(x, -1.0, 1.0), rate, subtype="PCM_24")
            f = {"name": name, "title": NAMES[name], "file": f"{name}.flac", "path": f"derived/{did}/{name}.flac", "seconds": round(len(x) / rate, 3), "rate": rate}
            if name in made:
                f["summed"] = True
            if over > 1.0:
                f["clipped_db"] = round(20 * np.log10(over), 2)
            files.append(f)
        man = {"id": did, "kind": "stems", "parent": d.name, "mode": "own", "source": "the take", "models": ["brought by you"], "files": files,
               "brought": [{"file": r["file"], "name": r["name"], "seconds": r["seconds"], "rate": r["rate"], "padded_s": r["padded_s"]} for r in rows],
               "lowered_db": lowered_db, "created": time.strftime("%Y-%m-%d %H:%M")}
        never = held_of(rows)
        if never:
            no_train.mark(man, *never)
        (tmp / "manifest.json").write_text(json.dumps(man, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.rename(d / "derived" / did)
    except Exception:
        shutil.rmtree(tmp, ignore_errors=True)
        raise
    return man
