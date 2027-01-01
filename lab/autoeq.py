"""HERESY 3476 (Viktor 06.12.2026, step 3 of his four: «auto-EQ on denoise… избавит пользователя от беготни в комнату Огранщика»): a take and its
equalized versions. The take as it was decoded is version A and is never written to here; a version B is A through one preset of the Studio's one
equalizer library (eqlib.py) and one plain gain, kept in the take's own folder (derived/eqb-PRESET/ with its manifest, kind «eqb»), so it lives under
the same card, goes to the trash with it and comes back with it. One B a preset at most.

    pick(style)      the preset a style asks for, by RULES below: plain words, no model
    make(dir, p)     A through the preset p -> derived/eqb-…/eq.flac (24 bits, A's rate) and its manifest
    plan(audio, p)   the same pass measured and not kept: the gain B would have, for the preview

How the preset is picked, whole:
  1. the style is cut at its commas (; / | and new lines too) into tags, read from the first to the last; a tag that begins with «no» or «without» is passed over
  2. the first tag holding a word of GENRES decides; with several words in one tag the one it ends on wins («folk rock», «christian rock» and
     «industrial metal» are rock), and of two ending together the longer; a word of LOOSE («ballad», «acoustic») yields to any other («jazz ballad» is jazz)
  3. no genre known: the same over INSTRUMENTS
  4. nothing known: DEFAULT
Whole words only, upper and lower case alike.

Sound safety: B's highest sample and its highest true peak (four times oversampled) stay at A's or under: where the curve raises them the whole of B is
turned down by that much, rounded down to 0.01 dB; never turned up. No compressor, no limiter, nothing cut; the gain is in the manifest (measure.gain_db).
A B is never made of a B, nor taken by a step of the Refiner (refuse())."""
import hashlib
import json
import math
import posixpath
import re
import shutil
import threading
import time
import urllib.error
from pathlib import Path

import numpy as np

import eqlib
import jobtable

KIND, HEAD, FILE = "eqb", "eqb-", "eq.flac"
DEFAULT = "tame_sand"   # no word known: the lightest cut where our renders stand over real recordings (measured 06.12.2026: +2 to +5 dB at 4–16 kHz)
GENRES = (
    ("speech", ("spoken word", "audiobook", "narration", "podcast", "poetry reading")),
    ("hiphop", ("hip-hop", "hip hop", "hiphop", "rap", "trap", "drill", "boom bap", "phonk", "grime", "reggaeton", "dancehall")),
    ("rock", ("rock", "pop rock", "metal", "metalcore", "punk", "grunge", "hardcore", "shoegaze", "blues rock", "rock ballad", "power ballad", "rock opera", "rock anthem")),
    ("electronic", ("electronic", "electronica", "edm", "house", "techno", "trance", "dubstep", "drum and bass", "drum & bass", "dnb", "synthwave", "synth-pop", "synthpop",
                    "synth pop", "electropop", "eurodance", "electro", "breakbeat", "idm", "hardstyle", "industrial", "disco")),
    ("jazz", ("jazz", "swing", "bebop", "bossa nova", "big band", "ragtime", "dixieland", "smooth jazz")),
    ("classical", ("classical", "orchestral", "symphonic", "symphony", "baroque", "opera", "operatic", "chamber", "choral", "a cappella", "gregorian", "cinematic", "film score",
                   "soundtrack", "romantic era", "oratorio", "requiem", "neoclassical", "ambient", "new age")),
    ("acoustic", ("acoustic", "folk", "country", "bluegrass", "singer-songwriter", "americana", "bard song", "klezmer", "celtic", "flamenco", "fado", "unplugged", "campfire")),
    ("warm", ("soul", "r&b", "rnb", "funk", "lo-fi", "lofi", "blues", "gospel", "reggae", "dub", "neo-soul", "motown", "chanson", "lullaby")),
    ("pop", ("pop", "worship", "schlager", "j-pop", "k-pop", "dance", "indie", "musical", "christian", "ballad", "power pop", "estrada")),
)
INSTRUMENTS = (
    ("hiphop", ("808", "808s", "trap drums", "turntables", "scratches")),
    ("rock", ("distorted guitar", "distorted guitars", "electric guitar", "electric guitars", "overdriven guitar", "power chords", "double kick")),
    ("electronic", ("synth", "synths", "synthesizer", "synthesizers", "drum machine", "arpeggiator", "four-on-the-floor")),
    ("jazz", ("saxophone", "sax", "upright bass", "double bass", "brushed drums", "muted trumpet", "vibraphone")),
    ("classical", ("strings", "string quartet", "orchestra", "choir", "harpsichord", "pipe organ", "cello", "violin", "violins", "french horn", "timpani", "grand piano")),
    ("acoustic", ("acoustic guitar", "acoustic guitars", "nylon guitar", "banjo", "mandolin", "ukulele", "fiddle", "harmonica", "accordion", "bandura", "balalaika", "bouzouki", "harp")),
    ("warm", ("rhodes", "hammond", "hammond organ", "electric piano", "fretless bass")),
    ("pop", ("piano", "handclaps", "claps")),
)
LOOSE = {"ballad", "dance", "indie", "christian", "musical", "acoustic"}   # they say a manner more than a genre
_WORDS = {}


def _words(table):
    if id(table) not in _WORDS:
        _WORDS[id(table)] = [(w, p, re.compile(r"(?<![\w&])" + re.escape(w) + r"(?![\w&])")) for p, ws in table for w in ws]
    return _WORDS[id(table)]


def pick(style):
    """{preset, word, tag, by}: by is «genre», «instrument» or «default»"""
    tags = [t.strip().lower() for t in re.split(r"[,;/|\n]+", str(style or ""))]
    tags = [t for t in tags if t and not re.match(r"(no|without)\b", t)]
    for by, table in (("genre", GENRES), ("instrument", INSTRUMENTS)):
        for t in tags:
            hits = [(w not in LOOSE, [m.end() for m in rx.finditer(t)][-1], len(w), w, p) for w, p, rx in _words(table) if rx.search(t)]
            if hits:
                *_, w, p = max(hits)
                return {"preset": p, "word": w, "tag": t, "by": by}
    return {"preset": DEFAULT, "word": "", "tag": "", "by": "default"}


def preset_of(pid, mine=()):
    """a preset by its id: the library's own, or «u:NAME» of the user's kept curves (mine: the lab's list of them); ValueError when there is none.
    A curve that changes nothing makes no version."""
    pid = str(pid or "")
    if pid.startswith("u:"):
        m = next((x for x in mine or () if isinstance(x, dict) and x.get("name") == pid[2:]), None)
        c = m.get("curve") if m else None
        if not isinstance(c, dict) or len(c.get("gains") or ()) != len(eqlib.EQ_F):
            raise ValueError(f"no equalizer preset of yours is named {pid[2:]}")
        pre, gains = float(c.get("pre") or 0), tuple(float(x) for x in c["gains"])
        p = {"id": pid, "name": pid[2:], "group": "My presets", "pre": pre, "gains": gains}
    else:
        p = next((x for x in eqlib.PRESETS if x["id"] == pid), None)
        if not p:
            raise ValueError(f"no equalizer preset {pid or '(none)'}")
        p = {"id": pid, "name": p["name"], "group": p["group"], "pre": 0.0, "gains": tuple(float(x) for x in p["gains"])}
    if not any(p["gains"]):
        raise ValueError(f"{p['name']}: a flat curve makes no version, it is the take itself")
    return p


def vid_of(pid):
    """the folder of a preset's version: the same preset, the same folder, so there is one at most"""
    return HEAD + ("own-" + hashlib.sha256(pid[2:].encode("utf-8")).hexdigest()[:12] if pid.startswith("u:") else pid)


def is_b(rel):
    """a path (or a branch's id) inside a version B"""
    s = posixpath.normpath(str(rel or "").replace("\\", "/"))
    return s.startswith((HEAD, "derived/" + HEAD))


def refuse(rel, what="this step"):
    if is_b(rel):
        raise ValueError(f"{what} takes the take itself (version A): its equalized version B is never processed again")
    return rel


def _peaks(x, tail, ratio=4, pad=64):
    """the block's highest sample and highest true peak (4× oversampled), the frames before it with it so nothing between two blocks is missed"""
    from scipy.signal import resample_poly
    y = np.concatenate([tail, x]) if len(tail) else x
    tp = float(np.abs(resample_poly(y, ratio, 1, axis=0)).max()) if len(y) else 0.0
    return (float(np.abs(x).max()) if len(x) else 0.0), tp, y[-pad:]


def _pass(audio, p, sink=None, gain=1.0):
    """A through the curve once. Without a sink: both peaks of A and of the curve's result. With one: the result times the gain, as 24-bit steps"""
    import soundfile as sf
    with sf.SoundFile(str(audio)) as f:
        rate, ch, frames = f.samplerate, f.channels, 0
        sh = eqlib.Shaper(p["pre"], p["gains"], rate, ch)
        a = b = at = bt = 0.0
        ta = tb = np.zeros((0, ch))
        for x in f.blocks(blocksize=1 << 18, dtype="float64", always_2d=True):
            jobtable.still()                             # HERESY 3573: made in the lab's own thread: a Stop is asked after at every block
            y = sh.run(x).reshape(-1, ch)
            frames += len(x)
            if sink is None:
                s, t, ta = _peaks(x, ta)
                a, at = max(a, s), max(at, t)
                s, t, tb = _peaks(y, tb)
                b, bt = max(b, s), max(bt, t)
            else:
                k = np.round(y * gain * 8388608.0)
                top = float(np.abs(k).max()) if len(k) else 0.0
                if top > 8388607:                        # never cut: the gain is worked out so this cannot be
                    raise RuntimeError("the equalized version would pass full scale: not written")
                b = max(b, top / 8388608.0)
                sink.write((k.astype(np.int32) << 8))
    if not frames:
        raise ValueError("the take's audio is empty")
    return {"rate": rate, "channels": ch, "seconds": round(frames / rate, 3), "a": a, "b": b, "at": at, "bt": bt}


def _db(x):
    return round(20 * math.log10(x), 2) if x > 0 else None


def plan(audio, p):
    """B's gain and peaks, nothing written. The ceiling is A's own sample peak and true peak; a float take past full scale: full scale"""
    m = _pass(audio, p)
    top, g = 8388606.0 / 8388608.0, 1.0
    for was, now in ((min(m["a"], top), m["b"]), (m["at"], m["bt"])):
        if now > 0 and was > 0:
            g = min(g, was / now)
    cut = -math.ceil(-20 * math.log10(g) * 100 - 1e-9) / 100 + 0.0 if g < 1 else 0.0
    return {"gain_db": cut, "gain": 10 ** (cut / 20), "peak_a_db": _db(m["a"]), "true_peak_a_db": _db(m["at"]), "curve_peak_db": _db(m["b"]),
            "rate": m["rate"], "channels": m["channels"], "seconds": m["seconds"]}


def versions(take):
    """the take's B's, as their manifests say them, oldest first"""
    out = []
    d = Path(take) / "derived"
    for m in sorted(d.glob(HEAD + "*/manifest.json")) if d.is_dir() else []:
        try:
            j = json.loads(m.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(j, dict) and j.get("kind") == KIND and not m.parent.name.endswith(".part"):
            out.append(j)
    return sorted(out, key=lambda j: j.get("made_at") or 0)


def make(take, audio, p, auto=None):
    """the version B of a take for one preset; the one already there when there is one (made anew only when a curve of the user's own has changed since).
    -> (manifest, whether it was made now)"""
    take, vid, t0 = Path(take), vid_of(p["id"]), time.time()
    if take.resolve() != Path(audio).resolve().parent:
        raise ValueError("a version B is made of the take itself, never of a file of its tree")
    out = take / "derived" / vid
    if (out / "manifest.json").is_file():
        was = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
        if (was.get("preset") or {}).get("gains") == list(p["gains"]) and (was.get("preset") or {}).get("pre") == p["pre"]:
            return was, False
    import soundfile as sf
    m = plan(audio, p)
    tmp = take / "derived" / (vid + ".part")
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    try:
        with sf.SoundFile(str(tmp / FILE), "w", m["rate"], m["channels"], "PCM_24", format="FLAC") as f:
            w = _pass(audio, p, f, m["gain"])
        man = {"id": vid, "kind": KIND, "version": "B", "parent": take.name, "source": "the take",
               "preset": {"id": p["id"], "name": p["name"], "group": p["group"], "pre": p["pre"], "gains": list(p["gains"])},
               "auto": auto or None,                    # the word of the style that chose it, for one the Studio picked
               "measure": {"gain_db": m["gain_db"], "peak_a_db": m["peak_a_db"], "peak_b_db": _db(w["b"]), "true_peak_a_db": m["true_peak_a_db"]},
               "files": [{"name": "EQ · " + p["name"], "file": FILE, "path": f"derived/{vid}/{FILE}", "seconds": m["seconds"]}],
               "took": round(time.time() - t0, 2), "made_at": time.time(), "created": time.strftime("%Y-%m-%d %H:%M")}
        (tmp / "manifest.json").write_text(json.dumps(man, ensure_ascii=False, indent=2), encoding="utf-8")
        jobtable.lands()
        if out.exists():                                 # the user's own curve, changed since: the version of the old one to the branch's own trash
            import derived_trash
            derived_trash.delete(take, vid)
        tmp.rename(out)
    except BaseException:
        shutil.rmtree(tmp, ignore_errors=True)
        raise
    return man, True


class Watch:
    """The wish «this job's takes get their B», kept on disk until the job is over, so it outlives a closed page and a restarted lab.
    engine(path) asks the engine; land(names, preset) makes the versions."""
    def __init__(self, path, engine, land, every=2.0):
        self.path, self.engine, self.land, self.every, self.lock = path, engine, land, every, threading.Lock()

    def rows(self, add=None, done=None):
        with self.lock:
            p = Path(self.path())
            try:
                rows = [r for r in json.loads(p.read_text(encoding="utf-8")) if isinstance(r, dict)]
            except (OSError, ValueError):
                rows = []
            if add is None and done is None:
                return rows
            rows = [r for r in rows if str(r.get("job")) != str(done if add is None else add["job"])] + ([add] if add else [])
            p.parent.mkdir(parents=True, exist_ok=True)
            tmp = p.with_name(p.name + ".part")
            tmp.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
            tmp.replace(p)
            return rows

    def ask(self, job, preset, scope="", remember=True):
        job = str(job)
        if not re.fullmatch(r"[A-Za-z0-9_.-]{1,64}", job):
            raise ValueError("the engine's job id is asked")
        if remember:
            self.rows(add={"job": job, "preset": preset, "scope": scope, "t": int(time.time())})
        t = threading.Thread(target=self._follow, args=(job, preset, scope), daemon=True)
        t.start()
        return t

    def resume(self):
        return [self.ask(r["job"], r.get("preset") or "", r.get("scope") or "", False) for r in self.rows() if r.get("job")]

    def _follow(self, job, preset, scope):
        unknown = 0
        while True:
            try:
                st = self.engine("/job?id=" + job)
                unknown = 0
            except urllib.error.HTTPError as e:
                unknown += e.code == 404                 # an engine started again does not know it: nothing will come
                if unknown > 20:
                    return self.rows(done=job)
                st = {}
            except (OSError, ValueError):
                st = {}
            if st.get("status") == "done":
                try:
                    self.land(st.get("takes") or [], preset, scope)
                except Exception as e:  # noqa: BLE001 - said in the lab's log; the take itself is in the library
                    print(f"[lab] auto-EQ · job {job}: {e}", flush=True)
                return self.rows(done=job)
            if st.get("status") in ("failed", "cancelled"):
                return self.rows(done=job)
            time.sleep(self.every)
