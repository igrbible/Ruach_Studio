"""HERESY 3519 · the Radio's gate and a take made ready for the air (heresy: radio/DESIGN.md §4, §11).

THE GATE. One question, asked by everybody who puts sound on a channel (the rota, the stand-ins, the jingles, the Librarian's headphones, the air itself):
    Gate(kit, outputs, …).may(take, channel) → {"ok", "why": a code, "say": words, "warn": [codes], "title": the title for the air}
It decides by the RECIPE, never by a flag: of the marked takes sung with an adapter nobody published not one carried private_voice. The names in
request.json (loras, adapters, lora_groups, backbone), in meta.json (model) and in the manifests are read, up the chain of parents and through mixes and
stems, by take_card.py's rules: a name on the private list, a voice adapter not published by its type (voice-ru-m-baritenor-117), a recipe that does not
read or a private list that is broken: never on the air. The private list opens for nobody; an owner who has none may allow his own voice's
adapter by name (own_voices). Imports, and what is made from them, want a word that the owner has the right to broadcast them (rights). A take whose
source is gone wants his word that no unpublished voice sings in it (vouched: it opens this one door and no other, and falls with a recipe that changes).
A channel that is sent to another station takes no song made with an adapter (LoRA) nor with a merge of the IRA kind (sent=True).

THE TAKE MADE READY. prep(folder) measures a take once, on the processor, into outputs/TAKE/air.json: its loudness and true peak, where its sound begins
and ends, where the next song comes in, how it ends (cold, ring, fade), its holes of silence, the first word, tempo, key, energy, and the stamp of the
file it was made from. Never written: anything but air.json (and, asked for, a small cover).

SILENCE INSIDE A SONG. A pause of up to three seconds is the musician's and stays. A longer one is cut to two: what rings on and the breath before the
music returns are kept, the emptiness between them goes (air.json «cuts»; the file itself is never touched). One of more than eight seconds, or more
than twelve in all, is no pause but a song that broke off and began again: kept off the air with these words, unless the owner puts it on by hand. What
stands before the first pause or after the last one and is never louder than a rustle (20 dB under the song) is no part of the song.

    .venv/bin/python lab/radio_prep.py many < lines of JSON {"dir", "path", "timing", "cover"}   → a line of JSON for each"""
import hashlib
import json
import math
import os
import re
import subprocess
import sys
import time
import unicodedata
from pathlib import Path

import lineage
import take_card

FORMAT = "ruach.radio/1"
RATE = 48000
TARGET_LUFS, CEILING_DBTP = -16.0, -1.0
SILENCE_LU = 42.0                       # under the song's own loudness: silence
MEASURE = 2                             # the edition of the measure: a record of an older one airs until the take is measured anew
QUIET_LU, RUSTLE_LU = 30.0, 20.0        # under the song's own loudness: nobody in a car hears it; never louder than this: no music, a rustle
PAUSE_S, PAUSE_CUT_S = 3.0, 2.0         # a silence as long as this stays; a longer one is cut to that
SILENT_S, SILENT_ALL_S = 8.0, 12.0      # one silence longer than this, or all the long ones together: kept off the air
EDGE_S = 1.5                            # a silence of this length parts a rustle from the song
RING_S, SEAM_S = 1.3, 0.1               # of a cut silence: what is kept of the ringing on; the two short fades at the cut
COVER = re.compile(r"(?<!\w)(?:cover|кавер|кавэр)(?!\w)", re.I)
AUDIO = ("audio.wav", "audio.flac", "audio.mp3")
DEPTH = 64                              # parents walked at most
CHANNEL_ID = re.compile(r"[a-z0-9-]{1,24}")


# ------------------------------------------------------------------ files
def put_json(path, obj, mode=None):
    """Written whole beside its place, then one rename: whoever reads it reads the old one or the new one."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.{time.monotonic_ns()}.part")
    try:
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, mode if mode is not None else 0o644)
        with open(fd, "w", encoding="utf-8", errors="replace") as f:       # half a letter in a take's words (a lone surrogate) stops nothing
            json.dump(obj, f, ensure_ascii=False, indent=1)
        for k in range(20):                             # Windows: a reader may hold it for a moment
            try:
                os.replace(tmp, path)
                break
            except PermissionError:
                if os.name != "nt" or k == 19:
                    raise
                time.sleep(0.05)
    finally:
        tmp.unlink(missing_ok=True)


def get_json(path):
    """the object in a file; an empty one when there is none, when it does not read, or when it holds something else"""
    try:
        with open(path, encoding="utf-8") as f:
            j = json.load(f)
        return j if isinstance(j, dict) else {}
    except (OSError, ValueError, RecursionError):
        return {}


def record(rec):
    """a take's measure as the air may believe it, or None: numbers where numbers stand, a beginning before the end. A file broken by a disk or by a hand never
    stops a channel and never comes out as noise"""
    if not isinstance(rec, dict):
        return None

    def num(v):
        return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
    if not all(num(rec.get(k)) for k in ("cue_in", "cue_out", "next_at", "gain_db")):
        return None
    a, b, n = rec["cue_in"], rec["cue_out"], rec["next_at"]
    if not (0 <= a < b <= 86400 and a < n <= b + 5 and abs(rec["gain_db"]) <= 90 and not (num(rec.get("tp")) and rec["gain_db"] > CEILING_DBTP - rec["tp"] + 0.1)):
        return None
    holes = [h for h in rec.get("holes") or [] if isinstance(h, list) and len(h) == 2 and all(num(x) for x in h)] if isinstance(rec.get("holes"), list) else []
    cuts, at = [], a
    for c in rec.get("cuts") if isinstance(rec.get("cuts"), list) else []:
        if not (isinstance(c, list) and len(c) == 2 and all(num(x) for x in c) and at < c[0] < c[1] < b):
            cuts = []
            break
        cuts.append(c)
        at = c[1]
    return dict(rec, holes=holes, cuts=cuts, voice_in=rec["voice_in"] if num(rec.get("voice_in")) else None, fade=rec["fade"] if num(rec.get("fade")) and 0 <= rec["fade"] <= 60 else 0.0,
                energy=rec["energy"] if num(rec.get("energy")) else None)


def parts(air):
    """what airs of the file, piece by piece: [(from, to)] in seconds of the file, the cut silences left out"""
    out, at = [], float(air["cue_in"])
    for a, b in air.get("cuts") or []:
        out.append((at, float(a)))
        at = float(b)
    return out + [(at, float(air["cue_out"]))]


def on_air(air, t):
    """a second of the file → the second of the song as it airs"""
    return t - air["cue_in"] - sum(min(t, b) - a for a, b in air.get("cuts") or [] if t > a)


def in_file(air, t):
    """a second of the song as it airs → the second of the file"""
    t += air["cue_in"]
    for a, b in air.get("cuts") or []:
        if t > a:
            t += b - a
    return t


def seam(x, at, end, rate, first, last):
    """a piece of a song between two cuts: x holds its frames from `at` on, it is `end` long; a tenth of a second drawn at each cut, so that none is heard"""
    import numpy as np
    n = max(1, int(SEAM_S * rate))
    if not first and at < n:
        k = min(len(x), n - at)
        x[:k] *= (np.arange(at, at + k, dtype=np.float32) / n)[:, None]
    if not last and at + len(x) > end - n:
        k = np.clip((end - np.arange(at, at + len(x), dtype=np.float32)) / n, 0, 1)
        x *= k.astype(np.float32)[:, None]
    return x


def uncut(air):
    """the record of a file from which the cut silences are taken out for good (a stand-in)"""
    f = lambda t: round(air["cue_in"] + on_air(air, t), 3)                  # noqa: E731
    return dict(air, cuts=[], cue_out=f(air["cue_out"]), next_at=f(air["next_at"]), voice_in=None if air.get("voice_in") is None else f(air["voice_in"]),
                holes=[h for h in ([f(a), f(b)] for a, b in air.get("holes") or []) if h[1] - h[0] >= 0.5])


def code_mark():
    """a mark of the files an air is made of"""
    h = hashlib.sha256()
    for f in ("onair.py", "radio_tower.py", "radio_prep.py", "gate_stream.py", "digital_gate.py"):
        try:
            h.update((Path(__file__).resolve().parent / f).read_bytes())
        except OSError:
            h.update(b"-")
    return h.hexdigest()[:12]


# ------------------------------------------------------------------ the gate
SAY = {
    "name": "This is no take's name",
    "gone": "The take is not in the Library",
    "no_audio": "The take has no sound file",
    "recipe": "Its recipe does not read, so nobody can say whose voice sings",
    "list": "The list of private names does not read: nothing goes out unguarded",
    "voice": "It is sung with a voice adapter that was never published",
    "private": "A private name stands in its recipe",
    "parent": "What it was made from is gone, so nobody can say whose voice sings",
    "import": "It is an imported recording, or made from one: say that you have the right to broadcast it",
    "cover": "Its title says it is a cover: say that you have the right to broadcast this tune",
    "reading": "A reading of the Narrator goes on the air only as a chosen programme",
    "cloned": "It is read with the voice of a person: only with that person's consent",
    "down": "You marked it 👎",
    "out": "You took it off this channel",
    "blind": "It is in a workspace for blind listening",
    "archived": "It is archived",
    "hidden": "It is hidden",
    "title": "A private name stands in its title: give it a title for the air",
    "damaged": "Its sound file is damaged",
    "short": "It is shorter than twenty seconds",
    "ear": "It waits for your ear",
    "rejected": "You listened and put it away",
    "lora": "It was made with an adapter (LoRA): such songs are not sent to another station",
    "merge": "It was sung by an IRA or IRAE merge: such songs are not sent to another station",
    "sung": "Somebody sings in it, and an interlude is music alone: choose the piece yourself, from which second to which",
    "silence": "It breaks off, stays silent for long and begins again; put on a channel with the headphones it plays all the same, its silence cut short",
}
REFS = ("take", "parent", "from", "project", "voice_of", "host")            # keys that name another take
NAMES = ("loras", "adapters", "lora_groups", "sliders", "backbone", "model", "private_voice", "lora", "adapter", "voices")   # keys that name what sang
SKIP = ("semantic_tokens", "semantic_keep", "source_tokens", "abc", "lyrics", "style", "notes")    # long texts: words, codes
NOT_NAMES = re.compile(r"[\s\-+.\d]*")                                       # numbers written as text
TAIL = re.compile(r"(?:\.(?:safetensors|gguf|pt|bin))?$", re.I)
MERGE = re.compile(r"(?<![A-Za-z])IRAE?(?=$|[^A-Za-z]|v\d)")       # «YuE2-3B-IRA-Q8_0», «IRAEv2-BF16»: merges with others' adapters folded in
EPOCH = re.compile(r"-e\d+(?:\.\d+)?$", re.I)


def unpublished_voice(name):
    """an adapter of a voice (voice-…) that is not published by its type, in any part of its path"""
    for part in re.split(r"[/\\]", str(name).strip()):
        part = EPOCH.sub("", TAIL.sub("", part))
        if part.lower().startswith("voice-") and not take_card.PUBLISHED_VOICE.match(part) and not take_card.STAND_IN.match(part):
            return True
    return False


def _strings(v, out):
    if isinstance(v, str):
        if not NOT_NAMES.fullmatch(v):
            out.append(v)
    elif isinstance(v, dict):
        for k, x in v.items():
            _strings(str(k), out)
            _strings(x, out)
    elif isinstance(v, list):
        for x in v:
            _strings(x, out)
    return out


def read_names(obj):
    """(every name of what sang, every other take named) in a recipe, a take's meta or a manifest"""
    names, refs, todo = [], [], [obj]
    while todo:
        v = todo.pop()
        if isinstance(v, list):
            todo += v
        elif isinstance(v, dict):
            for k, x in v.items():
                if k in SKIP:
                    continue
                if k in NAMES:
                    _strings(x, names)
                elif k in REFS and isinstance(x, str) and x:
                    refs.append(x)
                if isinstance(x, (dict, list)):
                    todo.append(x)
    return names, refs


def adapters_in(req):
    """whether an adapter (a LoRA, a slider) had a part in the making: one named with any weight but nought"""
    todo = [req.get(k) for k in ("loras", "adapters", "lora_groups", "sliders")]
    while todo:
        v = todo.pop()
        if isinstance(v, dict) and any(isinstance(v.get(k), str) and v[k] for k in ("id", "name")):
            w = [v[k] for k in ("scale", "ar", "nar", "strength", "weight") if isinstance(v.get(k), (int, float))]
            if not w or any(w):
                return True
        elif isinstance(v, dict):                             # a group's own caps and modes are words, not names
            todo += [x for x in v.values() if isinstance(x, (dict, list))]
        elif isinstance(v, list):
            todo += v
        elif isinstance(v, str) and v.strip():
            return True
    return False


def _obj(path):
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    if not isinstance(d, dict):
        raise ValueError("not an object")
    return d


class Gate:
    """The one gate. marks: the Librarian's own (collection.load), None when only the recipe is asked (the air). Answers are kept while the files
    they were read from stay the same."""

    def __init__(self, kit, outputs, marks=None, rights=(), own_voices=(), titles=None, archived_ok=False, vouched=None):
        self.kit, self.outputs = Path(kit), Path(outputs)
        self.private, self.broken = take_card.private_terms(kit)
        self.own = {str(x).lower() for x in own_voices} if self.private is None and not self.broken else set()
        self.rights, self.titles = set(rights or ()), titles or {}
        self.archived_ok = bool(archived_ok)
        self.vouched = vouched if isinstance(vouched, dict) else {}
        self.kept = {}
        self.set_marks(marks)

    def set_marks(self, marks, rights=None, titles=None):
        if rights is not None:
            self.rights = set(rights)
        if titles is not None:
            self.titles = titles
        self.marks = marks
        if marks is None:
            self.sets = None
            return
        import collection
        self.sets = {"blind": collection.blind_takes(marks), "archived": collection.archived_takes(marks), "hidden": set(marks.get("hidden") or []),
                     "down": {n for n, v in (marks.get("ratings") or {}).items() if v == -1}}

    # -- the recipe
    def _folder(self, name):
        """a take's folder: in the Library, else in the trash (its recipe still tells whose voice sang)"""
        if lineage.bad_take(name, trash=True):
            return None
        d = self.outputs / name
        if d.is_dir():
            return d
        bin_ = self.kit / "trash"
        for day in sorted(bin_.iterdir(), reverse=True) if bin_.is_dir() else []:
            if (day / name / "request.json").is_file():
                return day / name
        return None

    def bad_name(self, name):
        """why this name of an adapter, a voice or a model may not be heard on the air, or None"""
        if self.private is not None and self.private.search(name):
            return "private"
        if unpublished_voice(name) and not any(str(p).lower() in self.own for p in {name, re.split(r"[/\\]", name)[0]}):
            return "voice"
        return None

    def recipe(self, take):
        """{"why": a code or None, "import", "reading", "warn"} of the take and of everything it was made from"""
        if self.broken:
            return {"why": "list"}
        hit = self.kept.get(take)
        if hit and all(_mtime(p) == m for p, m in hit[0].items()):
            return hit[1]
        seen, stamp, out = set(), {}, {"why": None, "import": False, "reading": False, "cloned": False, "warn": [], "parents": []}
        todo = [(take, None)]
        while todo and out["why"] is None:
            name, child = todo.pop()
            if name in seen:
                continue
            seen.add(name)
            if len(seen) > DEPTH:
                out["why"] = "recipe"
                break
            d = self._folder(name)
            if d is None:
                # what it was made from is gone. A song the engine sang whole has its own recipe written whole; one that kept another's codes or sound
                # has not, and its first voice is not known
                if child is None:
                    out["why"] = "gone"
                elif child.get("codes"):
                    out["parents"].append(child["take"])              # said at the end: a private name further on weighs more, and no word of the owner's opens that
                continue
            files = [d / "meta.json", d / "request.json"]
            for p in files:
                stamp[p] = _mtime(p)
            try:
                meta, req = _obj(files[0]), _obj(files[1])
            except (OSError, ValueError):
                out["why"] = "recipe"
                break
            names, refs = read_names(req)
            n2, r2 = read_names({k: v for k, v in meta.items() if k in ("model", "private_voice", "provenance", "decoded_by")})
            names += n2
            refs += r2
            if meta.get("private_voice") or req.get("private_voice"):
                out["why"] = "private"
                break
            mix = req.get("take_mix") or req.get("project_mix")
            for man in self._manifests(d, req) + (self._mix(mix) if isinstance(mix, dict) else []):
                stamp[man] = _mtime(man)
                try:
                    n3, r3 = read_names(_obj(man))
                except (OSError, ValueError):
                    out["why"] = "recipe"
                    break
                names += n3
                refs += r3
            model = str(meta.get("model") or "")
            made = req.get("provenance") if isinstance(req.get("provenance"), dict) else meta.get("provenance") if isinstance(meta.get("provenance"), dict) else {}
            # a recording brought in; a window of a dataset sung again; or a song with no words, no score and no parent named: its codes came from a
            # recording nobody names
            nameless = not str(req.get("lyrics") or "").strip() and not str(req.get("abc") or "").strip() and not refs and not req.get("reader") and "lyrics" in req
            imported = model == "import" or "-import-" in name or made.get("no_train") is True or nameless
            out["import"] = out["import"] or imported
            reader = req.get("reader") if isinstance(req.get("reader"), dict) else None
            if reader or model == "reader" or meta.get("realm") == "reader":
                out["reading"] = True
                voices = (reader or {}).get("voices")
                voices = list(voices.values()) if isinstance(voices, dict) else [""]
                if any(not str(v).startswith(("stock", "made")) for v in voices):       # a voice designed or in stock; any other, or one not named, may be a person's
                    out["cloned"] = True
            for n in names:
                why = self.bad_name(n)
                if why:
                    out["why"] = why
                    break
            for w, there in (("adapters", adapters_in(req)), ("merge", any(MERGE.search(n) for n in names))):
                if there and w not in out["warn"]:
                    out["warn"].append(w)
            me = {"take": name, "codes": bool(imported or req.get("semantic_keep") or req.get("semantic_tokens") or req.get("source_tokens") or req.get("edited") or mix
                                or req.get("backing") or req.get("what"))}
            for r in refs:
                if r != name and not lineage.bad_take(r, trash=True):
                    todo.append((r, me))
        self.kept[take] = (stamp, out)
        return out

    @staticmethod
    def _manifests(d, req):
        """the manifests of the take's own version that sounds is its own matter (path_ok); here none but a DAW project's"""
        return sorted((d / "derived").glob("*/manifest.json")) if isinstance(req.get("project"), dict) else []

    def _mix(self, mix):
        host = str(mix.get("take") or mix.get("project") or "")
        d = self._folder(host) if host else None
        if d is None:
            return []
        out, todo, seen = [], [str(mix.get("branch") or "")], set()
        while todo:                                    # the mix's branch, and the branches its lanes came from
            b = todo.pop()
            if not b or b in seen or lineage.bad_take(b):
                continue
            seen.add(b)
            m = d / "derived" / b / "manifest.json"
            if m.is_file():
                out.append(m)
                text = json.dumps(get_json(m), ensure_ascii=False)
                todo += re.findall(r"derived/([A-Za-z0-9._-]+)", text)
        return out

    # -- the whole question
    def word(self, take):
        """when the owner said that no unpublished voice sings in this take; None when he did not, or when its recipe is another since"""
        w = self.vouched.get(take)
        return w.get("at") if isinstance(w, dict) and w.get("recipe") == recipe_mark(self.outputs / take) else None

    def may(self, take, channel="", kind="song", tag=None, sent=False):
        def no(code):
            return {"ok": False, "why": code, "say": SAY[code], "warn": [], "title": ""}
        if lineage.bad_take(take):
            return no("name")
        d = self.outputs / take
        if not (d / "meta.json").is_file():
            return no("gone")
        r = self.recipe(take)
        if r["why"]:
            return no(r["why"])
        if r["parents"] and not self.word(take) and any(not self.word(t) for t in r["parents"]):
            return no("parent")
        if self.sets is not None:
            tag = tag if tag is not None else ((self.marks.get("radio") or {}).get(take) or {}).get(channel)
            for k in ("down", "blind", "archived", "hidden"):
                # an archived or a hidden take the owner put on this channel himself plays; so do all archived ones when the station says so
                if take in self.sets[k] and not (k in ("archived", "hidden") and tag == "in") and not (k == "archived" and self.archived_ok):
                    return no(k)
            if tag == "out":
                return no("out")
        if r["reading"]:
            if kind not in ("jingle", "voice", "programme"):
                return no("reading")
            if r["cloned"] and take not in self.rights:
                return no("cloned")
        if r["import"] and take not in self.rights:
            return no("import")
        if take not in self.rights and COVER.search(str(get_json(d / "meta.json").get("title") or "")):
            return no("cover")
        if sent and ("adapters" in r["warn"] or "merge" in r["warn"]):
            return no("lora" if "adapters" in r["warn"] else "merge")
        if not any((d / f).is_file() for f in AUDIO):
            return no("no_audio")
        title, flagged = self.title(take)
        if title is None:
            return no("title")
        return {"ok": True, "why": "", "say": "", "warn": r["warn"] + (["title"] if flagged else []), "title": title}

    def title(self, take):
        """(the title the public sees, whether it was made from a workshop's); None when a private name is left in it"""
        given = str((self.titles.get(take) or {}).get("air_title") or "").strip()
        raw = str(get_json(self.outputs / take / "meta.json").get("title") or take)
        t = plain_text(given) if given else air_title(raw)
        if self.private is not None and self.private.search(t):
            return None, True
        return t, not given and t != raw.strip()


def recipe_mark(folder):
    """the recipe a word of the owner's was said of: a take made anew under the same name wants another"""
    try:
        return hashlib.sha256((Path(folder) / "request.json").read_bytes()).hexdigest()[:16]
    except OSError:
        return ""


def _mtime(p):
    try:
        s = os.stat(p)
        return s.st_mtime_ns, s.st_size
    except OSError:
        return None


def plain_text(s, most=140):
    """one line for strangers: no control, direction or private-use character, no path"""
    s = "".join(" " if unicodedata.category(c) in ("Cc", "Zl", "Zp") else c for c in str(s or "") if unicodedata.category(c) not in ("Cf", "Cs", "Co", "Cn"))
    s = take_card.ABS_PATH.sub("", s)
    return re.sub(r"\s+", " ", s).strip()[:most]


_QUANT = r"(?:BF16|F16|F32|Q\d(?:_\w+)?)"
_SHOP = re.compile(r"""(?ix) ^(?:
    \#?\d{1,4}[a-z]? | [a-h]\d? | v\d+(?:\.\d+)* | s(?:eed)?\s?\d+ | (?:сид|seed|шаг|step|версия|version|заход|take|дубль)\s*\d+ |
    (?:\#?\d{1,3}\s)?(?:YuE\S*|RS-\S+|RS\s?x3\b.*|\d\.\dB\b.*|.*\b""" + _QUANT + r""") | (?:\d{1,2}\s)?P\d(?:\.\d+)?\b.* | [FT]W\s?\d.* | LoRA\s.* | e\d.* |
    (?:Multistep|Heun|Euler|Midpoint)\b.* | RS\s?256.* | x\d\s?v\d.* | \d+\s*v\d+\s.* | .*(?:→|настоящих\sкодах|×\s?\d\.\d).* | Layer\s\d.* | full |
    sung | spoken | official | официальн\w+.* | финалист.* | тизер\b.* | teaser\b.* | контроль:.* | control:.* |
    .*(?:случайные|новые|тот\sже)\b.*сид\w*.* | (?:random|new|same)\sseeds? | (?:свой|свободный)\sсинтез | (?:стиль|низы)\s[a-z] |
    №\s?\d+ | (?:шаг|step)\s\d{4,}\b.* | (?:ринг|ring)-\d.* | t\s0\.\d+ | D256\S* | (?:своя|та\sже|свободная)\sпартитура | строка\s\d+\s.* | [a-h]\s\((?:сид|seed)\b.* |
    оригинал\sна\sуровне.* | золотая | золотая\s(?:цеп|середина).* | посыл\s.* | (?:Dual|Output)\b.* | Tube | без\sоптрона | .*,\sсырой |
    перепев.* | чистый.* | (?:ринг|ring|заказ|order|промо|promo|огонь|probe|проба)(?:\s[A-Z]{2})?(?:\s*\d+)? )$""")
_LANG = re.compile(r"\s*\((?:ar|be|bg|cs|da|de|el|en|es|fa|fi|fr|he|hi|hu|hy|id|it|ja|ka|ko|la|nl|no|pl|pt|ro|ru|sr|sv|tr|uk|vi|zh)(?:-[A-Za-z]{2,4})?\)$")      # «Госпел (en-US)»: the workshop's own mark of the language
_VER = re.compile(r"\s+v\d+(?:\.\d+)+[a-z]?$", re.I)


def air_title(raw):
    """a title of the workshop kind («38a · Berlin Techno · 4.6B v1») as the public reads it («Berlin Techno»); any other as it is"""
    s = plain_text(raw)
    s = re.sub(r"^[^\w«\"'(¡¿]+", "", s)
    parts = [re.sub(r"^\d{1,3}[a-z]?[.)]\s+", "", p.strip()) for p in s.split(" · ") if p.strip()]
    keep = [_LANG.sub("", _VER.sub("", p)) or p for p in parts if not _SHOP.match(p)]
    return " · ".join(dict.fromkeys(keep)) if keep else s


# HERESY 3565: the names of models the world may read are those that are really published: our own rows of the Studio's registry of weights (heresy/weights-registry.tsv, the
# one lab/weights_sums.py reads) out of repositories the Studio fetches from (heresy/hf-revisions.txt), and not marked private there: the registry holds all of our account,
# what is not out yet as well. Any other is «YuE2», so no working name of a merge is ever said, whatever its shape
MODEL_FILE = re.compile(r"^YuE2-(?!Vae|.*EAGLE|.*draft)(.+?)-" + _QUANT + r"\.(?:gguf|safetensors)$", re.I)
_MODELS = {}


def public_models(kit):
    """{the name's core: the name for the world}: «» → YuE2-3B, «RS-FTW-4.6B» → YuE2-RS-FTW-4.6B, «RS-FTW-4.6B-v2» of a repository named so"""
    p, pins = Path(kit) / "heresy" / "weights-registry.tsv", Path(kit) / "heresy" / "hf-revisions.txt"
    stamp = (_mtime(p), _mtime(pins))
    hit = _MODELS.get(p)
    if hit and hit[0] == stamp:
        return hit[1]
    out = {}
    try:
        rows = p.read_text(encoding="utf-8").splitlines()
        fetched = {x.split()[0].split("#")[0] for x in pins.read_text(encoding="utf-8").splitlines() if x.strip() and not x.startswith("#")}
    except OSError:
        rows, fetched = [], set()
    for r in rows:
        f = r.split("\t")
        m = MODEL_FILE.match(f[0]) if len(f) > 4 and f[3] == "ours" and f[4].split("@")[0] in fetched and "private" not in f[6:] else None
        if m:
            core = re.sub(r"^3B-?", "", m.group(1))
            out[core.lower()] = "YuE2-" + (core or "3B")
            v = re.search(r"_(v\d+)@", f[4])
            if v:
                out[f"{core}-{v.group(1)}".lower()] = f"YuE2-{core}-{v.group(1)}"
    _MODELS[p] = (stamp, out)
    return out


def public_model(name, kit=None):
    """what the world reads of the model that sang; "" for what no model sang (a recording brought in, a reading)"""
    s = str(name or "").strip()
    if s in ("import", "reader", "daw"):
        return ""
    core = re.sub(r"(?:^|-)" + _QUANT + "$", "", re.sub(r"^(?:YuE2(?:-|$))?(?:3B(?:-|$))?", "", s)).replace("_", "-").lower()
    return public_models(kit or Path(__file__).resolve().parent.parent).get(core, "YuE2") if s and s != "YuE2" else "YuE2"


# HERESY 3577: how a song was made, told beside its model: the decoder, the sampler, its steps. Only words of closed lists go out: a decoder of the owner's own naming is «his own decoder»
# to nobody, it is left out; a take that says nothing of itself (an empty decoder of the old days, a recording) is not guessed at
SOLVERS = {"multistep": "Multistep", "heun": "Heun", "midpoint": "Midpoint", "euler": "Euler"}


def craft(meta, req):
    """{"decoder", "solver", "steps"}: what the request and the take say of its making, "" and 0 where they do not"""
    if not isinstance(req, dict) or not isinstance(meta, dict) or not public_model(meta.get("model")):
        return {"decoder": "", "solver": "", "steps": 0}
    v, by = str(req.get("vae") or ""), meta.get("decoded_by")
    m = re.fullmatch(r"rs-x(\d+)-v(\d+(?:\.\d+)?)(s?)(?:_(\d+)K)?", v)
    chain = str(by.get("chain") or "") if isinstance(by, dict) else ""
    d = f"RS x{m[1]} v{m[2]}{m[3]}" + (f" · {m[4]}K" if m[4] else "") if m else "Standard" if v == "standard" else ""
    if v == "rs-256":
        d = chain if re.fullmatch(r"RS 256(?: · [UD]\d{1,3}(?: \d{1,4}K)?){1,2}", chain) else "RS 256"
    n = req.get("steps")
    return {"decoder": d, "solver": SOLVERS.get(req.get("solver"), ""), "steps": n if isinstance(n, int) and not isinstance(n, bool) and 0 < n <= 1000 else 0}


# HERESY 3565: what a song is, in a few words. The Style field is the owner's own writing and never goes out; only words of a closed list do (the listeners' page has it
# in thirteen languages: radio-public/styles.json)
STYLES = tuple(Path(__file__).resolve().parent.parent / "build" / "tools" / d / "radio-public" / "styles.json" for d in ("console", "public"))
_STYLES = {}
_NO = re.compile(r"(?:no|not|without|nothing|never)\b")
# a longer tag says what the song is only up to «with», «from», «over a»…, and says it of a part of the song alone when it speaks of drums, pads, an accent: «ambient pads» are no ambient
_HEAD = re.compile(r":| (?:with|from|over|in|by|across|behind|between|on|sung|played) ")
_PART = re.compile(r"\b(?:pads?|drums?|drumming|guitars?|strings?|pianos?|samples?|brushes|synths?|bass|basslines?|chords?|licks|pauses?|silence|build|drop|texture|vibe|influences?|accent|aesthetic|production|drones?|pulse)\b")
_LANGUAGES = ("latin", "arabic")                           # the first word of a Style is as a rule the language it is sung in


def styles():
    """(the words of the list, {a name of one, its own or another: the word}, a pattern that finds them inside a longer tag)"""
    p = next((p for p in STYLES if p.is_file()), None)
    stamp = p and _mtime(p)
    if _STYLES.get("stamp") != stamp or "got" not in _STYLES:
        words = {k: v for k, v in (get_json(p).get("words") if p else None or {}).items() if isinstance(v, dict)} if p else {}
        names = {x: k for k, v in words.items() for x in [k, *(v.get("also") or [])]}
        whole = set(get_json(p).get("whole") or []) if p else set()
        inside = sorted((x for x, k in names.items() if x not in whole and (words[k]["kind"] != "mood" and len(x) > 3 or x in ("pop", "rap"))), key=len, reverse=True)
        _STYLES.update(stamp=stamp, got=(words, names, re.compile(r"(?<![\w-])(?:" + "|".join(map(re.escape, inside)) + r")(?![\w-])") if inside else None))
    return _STYLES["got"]


def style_words(style, inst=None):
    """(at most three words of the list, the mood of the song's scene) out of a Style field"""
    words, names, inside = styles()
    if str(style or "").lower().startswith("imported:"):                        # a file's name, no style
        return [], ""
    got = {"genre": [], "voice": [], "instrument": [], "mood": []}
    tags = [x for x in (re.sub(r"\s+", " ", x).strip() for x in re.split(r"[,;|\n/.()]", str(style or "").lower())) if x]
    for tag in tags:
        if _NO.match(tag) or tag in _LANGUAGES and tag == tags[0]:
            continue
        one, head = names.get(tag) or names.get(tag.replace("-", " ")), _HEAD.split(tag)[0]
        hits = [one] if one else [names[m[0]] for m in inside.finditer(tag) if (len(tag) < 80 if words[names[m[0]]]["kind"] != "genre" else m.end() <= len(head) < 60 and not _PART.search(head[m.end():]))][:2] if inside else []
        for k in hits[:1] + [k for k in hits[1:] if words[k]["kind"] != words[hits[0]]["kind"]]:      # «greek strings» of a sambuca are no second instrument
            rows = got[words[k]["kind"]]
            if k not in rows and not any(k in x.split() for x in rows):
                rows[:] = [x for x in rows if x not in k.split()] + [k]
    g, v, i, m = got["genre"], got["voice"], got["instrument"], got["mood"]
    if "latin" in g and {"chant", "requiem", "sacred folk", "hymn", "psalm", "classical", "opera"} & set(g):      # the language of a Mass, not the dances of Latin America
        g.remove("latin")
    if inst or "instrumental" in v:
        out = (g[:1] + ["instrumental"] + i)[:3]
    else:
        both = "female vocal" in v and "male vocal" in v
        v = ["duet"] if both else sorted((x for x in v if x != "instrumental"), key=lambda x: (x in ("male vocal", "female vocal"), v.index(x)))
        out = (g[:2] + v[:1] + m + i)[:3]
    mood = next((words[k].get("mood") for k in (g + i if not inst else i + g) + m if words[k].get("mood")), "")
    return out, mood


# HERESY 3586: a song's shape for the listeners' page, and its style line as the owner wrote it, without what names his workshop
SHAPE_N, STYLE_MAX = 200, 1200
_DIGITS = "0123456789abcdefghijklmnopqrstuvwxyz"
_SPLIT = re.compile(r"(\s*[,;\n]\s*|(?<=[.!?])\s+)")
_TOOLS = re.compile(r"""(?ix) <[^>]*> | (?<!\w)(?:lora|adapter|лора|адаптер)\w*(?!\w) | \w_\w | https?: | www\. | \\ | (?<!\w)[a-z]: / | (?<![\w/])[~.]*/[^\s/]+/ |
    \.(?:wav|flac|mp3|ogg|m4a|gguf|safetensors|pt|ckpt|bin|json|mid|abc|txt)(?!\w) | (?<!\w)(?:YuE2|RS-|F?TW[ -]?\d|FW[ -]?\d|D256|U1\s\d) | (?<!\w)""" + _QUANT + r"""(?!\w)""")


def shape(peaks, length, want, n=SHAPE_N):
    """the heights (0 to 100) drawn over `length` seconds → n letters, 0 to z, over the first `want` of them; "" when there is nothing to draw"""
    try:
        p, k = [min(100.0, max(0.0, float(x))) for x in peaks], len(peaks) / (float(length) or 1.0)
        if len(p) < n or not 0 < length < 7200 or not 0 < want < 7200:
            return ""
        out = []
        for i in range(n):
            a = int(i * want / n * k + 1e-6)
            cell = p[a:max(a + 1, int((i + 1) * want / n * k + 1e-6))]
            out.append(sum(cell) / len(cell) if cell else 0.0)
    except (TypeError, ValueError):
        return ""
    return "".join(_DIGITS[round(v * 35 / 100)] for v in out) if max(out) >= 3 else ""


_PLAINLY = set("world fusion wind winds epic ethnic sacred music song songs sound new old big live studio cinematic orchestra bells keys strings".split())


def named(names):
    """a pattern of the names of the owner's own things (adapters, workspaces) as they may stand in a style, or None: one of music's common words alone («Jazz») is no secret"""
    out = set()
    for x in names:
        x = re.sub(r"\.\w{2,12}$", "", str(x or "").replace("\\", "/").rsplit("/", 1)[-1])
        w = _plain(x).split()
        if len("".join(w)) >= 4 and (re.search(r"\d", x) or not all(len(p) < 3 or p[:5] in _known() or p in _PLAINLY for p in w)):
            out.add(r"[\W_]+".join(map(re.escape, w)))
    return re.compile(r"(?<!\w)(?:" + "|".join(sorted(out, key=len, reverse=True)) + r")(?!\w)") if out else None


def style_line(style, private=None, *names):
    """the Style a song was sung from, for strangers: as it is written, without the parts that name an adapter, a file, a model or a workspace (names: patterns of named());
    "" for a file brought in from outside, and for a style with a private name anywhere in it"""
    s = str(style or "")
    bare = "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) not in ("Mn", "Cf"))
    if s.strip().lower().startswith("imported") or private is not None and any(private.search(x) for x in (s, bare, bare.replace("_", " "), re.sub(r"\s+", " ", bare))):
        return ""
    s = re.sub(r"<[^>\n]{0,200}>", "", s)                                          # <lora:name:0.8>
    parts, out = _SPLIT.split("\n".join(plain_text(x, 4000) for x in s.splitlines())), []
    for i in range(0, len(parts), 2):
        if parts[i].strip() and not _TOOLS.search(parts[i]) and not any(n is not None and n.search(_plain(parts[i])) for n in names):
            out += ([parts[i - 1]] if out else []) + [parts[i]]
    s = "".join(out).strip(" ,;\n")
    if len(s) > STYLE_MAX:
        s = s[:STYLE_MAX - 1]
        at = max(s.rfind(x) for x in ",;.\n")
        s = (s[:at] if at > STYLE_MAX // 2 else s.rpartition(" ")[0] or s).rstrip(" ,;\n") + "…"
    return s


# HERESY 3565: a song that goes out under a working name («Gospel», «Ring 13 · Pop opera, tenor») and the name its own words would give it
_TITLE_TAG = re.compile(r"^\s*\[([^\]\n]*)\]\s*$")
_CUT = re.compile(r"[,;:.!?…—–]| - |\s\|\s")


def _plain(s):
    """letters alone, no stress marks and no case: what two spellings of one name share"""
    return re.sub(r"[\W_]+", " ", "".join(c for c in unicodedata.normalize("NFD", str(s or "").lower()) if not unicodedata.combining(c))).strip()


def _known():
    """every word that only names a kind of music, in the thirteen languages of the list, by its first five letters"""
    words, names, _ = styles()
    if _STYLES.get("known_of") is not words:
        out = {_plain(x) for x in names} | {_plain(x) for v in words.values() for k, x in v.items() if k not in ("kind", "mood", "also")}
        _STYLES.update(known_of=words, known={w[:5] for x in out for w in x.split() if len(w) > 2} | {"a", "и", "с", "the", "and", "with", "for", "v2", "v1"})
    return _STYLES["known"]


def working_name(raw, aired, lyrics):
    """whether a title says only what kind of song it is, or what test it was made for, and not its name: nothing of it is sung"""
    sung, a = _plain(lyrics), _plain(aired)
    if not sung or not a or len(sung) < 40:
        return False
    if a in sung or any(len(x) > 3 and _plain(x) in sung for x in re.split(r" · |[(),:]", str(aired)) if len(_plain(x).split()) > 1):
        return False
    words = a.split()
    long_, there = [w for w in words if len(w) > 3], set(sung.split())
    if long_ and sum(w in there for w in long_) * 2 >= len(long_):              # half of it is sung somewhere in the song
        return False
    known = sum(1 for w in words if w[:5] in _known() or w.isdigit())
    return known * 2 >= len(words) or _plain(raw) != a and known > 0 or bool(re.fullmatch(r"(?:untitled|new song|без названия|новая песня)?[\s\d]*", a))


def song_name(line):
    """a line of a song as its title: its first thought, eight words at most, no stress marks, no mark at its end"""
    s = re.sub(r"\([^)]*\)|\[[^\]]*\]|[\"«»„“”*_#]", " ", str(line or ""))
    s = unicodedata.normalize("NFC", re.sub("(?<=[Ѐ-ӿ])\u0301", "", unicodedata.normalize("NFD", s)))
    parts = [re.sub(r"\s+", " ", x).strip(" -'’") for x in _CUT.split(s)]
    parts = [x for x in parts if x]
    if not parts:
        return ""
    out = parts[0] if len(parts[0]) > 9 or len(parts) < 2 else f"{parts[0]}, {parts[1]}"
    spaced = " " in out
    if len(out.split()) > 8 or len(out) > 60:
        out = " ".join(out[:61].rsplit(" ", 1)[0].split()[:8]) if spaced else out[:24]
    return out[:1].upper() + out[1:] if len(set(_plain(out)) - {" "}) > 3 else ""      # «Oh, oh» is no name


def names_of(lyrics):
    """what a song could be called by its own words: [(the name, "chorus" | "often" | "first")], the chorus's first line first"""
    rows, tag = [], ""
    for ln in str(lyrics or "").splitlines():
        m = _TITLE_TAG.match(ln)
        if m:
            tag = m.group(1).lower()
        elif ln.strip():
            rows.append((tag, ln.strip()))
    count = {}
    for _, ln in rows:
        count[_plain(ln)] = count.get(_plain(ln), 0) + 1
    often = max(rows, key=lambda r: count[_plain(r[1])], default=None)
    out, seen = [], set()
    for how, ln in (("chorus", next((ln for t, ln in rows if t.startswith(("chorus", "refrain", "hook"))), "")),
                    ("often", often[1] if often and count[_plain(often[1])] > 1 else ""), ("first", rows[0][1] if rows else "")):
        n = song_name(ln)
        if n and _plain(n) not in seen:
            seen.add(_plain(n))
            out.append((n, how))
    return out


def path_ok(folder, rel):
    """the file of a take that may sound: its own audio, or a version made from it alone (an EQ copy, a remaster, the gateway's print)"""
    if not rel:
        return next((folder / f for f in AUDIO if (folder / f).is_file()), None)
    m = re.fullmatch(r"derived/([A-Za-z0-9._-]+)/([^/\\]+\.(?:flac|wav|mp3))", str(rel))
    if not m or m.group(1).startswith(".") or m.group(2).startswith("."):
        return None
    man = get_json(folder / "derived" / m.group(1) / "manifest.json")
    if man.get("kind") not in ("eqb", "remaster", "gate", "debuzz", "upscale", "analog") or man.get("inputs"):
        return None
    p = folder / rel
    return p if p.is_file() and folder.resolve() in p.resolve().parents else None


def chosen(folder, asked=None):
    """what airs of a take: the version asked for; else an EQ copy he marked (⭐ or 👍 on it); else the take itself. → its path from the folder, or """""
    if asked is not None and path_ok(folder, asked):
        return asked
    import derived_marks
    if (Path(folder) / "derived").is_dir():
        for rel, m in sorted(derived_marks.read(folder).items(), key=lambda x: (not x[1].get("fav"), x[0])):
            if (m.get("fav") or m.get("rating") == 1) and "/eqb-" in "/" + rel.replace("derived/", "", 1) and path_ok(Path(folder), rel):
                return rel
    return ""


# ------------------------------------------------------------------ the measure
def stamp_of(audio, timing=None):
    s = os.stat(audio)
    return [Path(audio).name, s.st_size, s.st_mtime_ns, (_mtime(timing) or [0])[0] if timing else 0]


def ready(folder, rel="", timing=None, old=False):
    """air.json when it is there and still says what lies there, else None. old: one of an earlier edition of the measure will do"""
    a = path_ok(Path(folder), rel)
    j = get_json(Path(folder) / "air.json")
    if a is None or j.get("format") != FORMAT or j.get("path") != rel or record(j) is None or (j.get("v") != MEASURE and not old):
        return None
    return record(j) if j.get("stamp") == stamp_of(a, timing) else None


def _db(p):
    import numpy as np
    return 10 * np.log10(np.maximum(p, 1e-12))


def cues(env, hop, voice=None):
    """What the envelope (mean power of frames of `hop` seconds) says of a song: where it sounds, how it ends, where the next one comes in."""
    import numpy as np
    n = len(env)
    w4 = max(1, int(round(0.4 / hop)))
    cs = np.concatenate([[0.0], np.cumsum(env)])

    def last(sec):                                        # the mean power of the `sec` seconds that end with each frame
        w = max(1, int(round(sec / hop)))
        i = np.arange(1, n + 1)
        a = np.maximum(0, i - w)
        return (cs[i] - cs[a]) / (i - a)
    lv = _db(last(0.4))
    blocks = _db(np.array([(cs[min(n, a + w4)] - cs[a]) / (min(n, a + w4) - a) for a in range(0, n, max(1, w4 // 4))]))
    loud = blocks[blocks > -70]
    if not len(loud):
        return None
    body = float(_db(np.mean(10 ** (loud[loud > _db(np.mean(10 ** (loud / 10))) - 10] / 10))))
    thr = max(body - SILENCE_LU, -72.0)
    on = np.flatnonzero(_db(env) > thr)
    if not len(on):
        return None
    # the silences: stretches that nobody hears and that hold a third of true silence at least (a distant thunder or a soft string is no silence)
    q, w1 = _db(env) <= thr, max(1, int(round(0.05 / hop)))
    i = np.arange(n)
    lo, hi = np.maximum(0, i - w1), np.minimum(n, i + w1 + 1)
    quiet = _db((cs[hi] - cs[lo]) / (hi - lo)) < body - QUIET_LU                    # a tenth of a second round each frame

    def runs(m, grow):                                    # its stretches between the first sound and the last; a click among them is silence too
        out = []
        for a, b in (np.flatnonzero(np.diff(np.concatenate([[0], m[on[0]:on[-1]].astype(np.int8), [0]]))).reshape(-1, 2) + on[0]).tolist():
            if out and (a - out[-1][1]) * hop < 0.25 and min(b - a, out[-1][1] - out[-1][0]) * hop > 0.5:
                out[-1] = (out[-1][0], b)
            else:
                out.append((a, b))
        return [(max(on[0], a - grow), min(on[-1], b + grow)) for a, b in out]
    holes = [(a, b) for a, b in runs(quiet, w1) if (b - a) * hop >= 1.0 and q[a:b].mean() >= 1 / 3]
    still = sorted({x for x in holes + runs(q, 0) if (x[1] - x[0]) * hop > EDGE_S})
    first, last_ = on[0], on[-1]
    for a, b in reversed(still):                          # what stands before a silence and never was music: the song begins after it
        if lv[on[0]:a].max(initial=-120.0) < body - RUSTLE_LU:
            first = max(a + 1, b - int(0.3 / hop))
            break
    for a, b in still:                                    # what stands after one and never is music: the song ended where it began
        if a > first and lv[min(n - 1, b + w4 - 1):on[-1] + 1].max(initial=-120.0) < body - RUSTLE_LU:
            last_ = a
            break
    if last_ < on[-1] or first > on[0]:
        on = on[(on >= first) & (on <= last_)]
        if not len(on):
            return None
        holes = [(a, b) for a, b in holes if a > on[0] and b <= last_]
    cue_in, cue_out = max(0.0, on[0] * hop - 0.01), min(n * hop, (on[-1] + 1) * hop + 0.02)

    def under(ref, down):                                 # the moment the last 400 ms fall `down` dB under and never rise again
        k = np.flatnonzero(lv[:on[-1] + 1] >= ref - down)
        return min(cue_out, (k[-1] + 1) * hop) if len(k) else cue_out
    ref, tail_at = body, under(body, 24)
    if cue_out - tail_at > 6.0:                           # a quiet ending, not a tail: judged against the ending's own level
        a = max(0, on[-1] + 1 - int(14 / hop))
        q = _db(last(0.4)[a:on[-1] + 1])
        q = q[q > -70]
        if len(q):
            ref = min(body, float(_db(np.mean(10 ** (q[q > np.max(q) - 15] / 10)))))
            tail_at = under(ref, 24)
    t6, t12 = under(ref, 6), under(ref, 12)
    end, next_at, fade = "ring", tail_at, 0.0
    fall = tail_at - t6
    if fall >= 4.0:
        a, b = int(t6 / hop), min(n, int(tail_at / hop))
        y = _db(last(1.0))[a:b]
        x = np.arange(len(y))
        if len(y) > 10:
            k, c = np.polyfit(x, y, 1)
            r2 = 1 - np.sum((y - k * x - c) ** 2) / max(1e-9, np.sum((y - y.mean()) ** 2))
            if k < 0 and r2 > 0.75:
                end, next_at = "fade", t12
                fade = round(min(8.0, max(0.5, cue_out - t12)), 3)
    if end == "ring" and cue_out - tail_at < 0.3:
        end, next_at = "cold", cue_out + 0.4
    holes = [[round(a * hop, 2), round(b * hop, 2)] for a, b in holes]
    long_ = [(a, b) for a, b in holes if b - a > PAUSE_S and b < next_at]
    cuts = [[round(a + RING_S, 3), round(b - (PAUSE_CUT_S - RING_S), 3)] for a, b in long_]
    cue_in, cue_out, tail_at, next_at = (round(float(v), 3) for v in (cue_in, cue_out, tail_at, next_at))
    return {"body": round(body, 2), "cue_in": cue_in, "cue_out": cue_out, "tail_at": tail_at, "next_at": next_at,
            "end": end, "fade": fade, "holes": holes, "cuts": cuts, "silent": round(max([b - a for a, b in holes] or [0.0]), 1), "silent_all": round(sum(b - a for a, b in long_), 1)}


def too_silent(air):
    """a song that broke off: more silence inside than any pause explains"""
    return (air.get("silent") or 0) > SILENT_S or (air.get("silent_all") or 0) > SILENT_ALL_S


def _energy(x, rate):
    """1 to 5: how much strikes in it, by the rises of its level in the lows and above 2 kHz (nothing learned: a rank for neighbours, not a truth)"""
    import numpy as np
    from scipy import signal
    m = x.mean(1)
    m = m[len(m) // 6: len(m) * 5 // 6]
    if len(m) < rate:
        return 3
    out = 0.0
    for band in (("lowpass", 180), ("highpass", 2000)):
        y = signal.sosfilt(signal.butter(2, band[1], btype=band[0], fs=rate, output="sos"), m)
        h = rate // 100
        e = _db((y[:len(y) // h * h].reshape(-1, h) ** 2).mean(1))
        e = np.maximum(e, e.max() - 50)
        out += float(np.maximum(0, np.diff(e)).mean())
    return int(np.clip(1 + np.searchsorted([0.75, 1.15, 1.6, 2.2], out), 1, 5))


KEY = re.compile(r"^K:\s*([A-G][#b]?m?(?:in|aj|ix|or)?)", re.M)


def words_of(req):
    """tempo, key, the singer and the tags, as the recipe says them"""
    style, abc = str(req.get("style") or ""), str(req.get("abc") or "")
    m = re.search(r"(\d{2,3})\s*bpm", style, re.I) or re.search(r"^Q:\s*(?:\d+/\d+=)?(\d{2,3})", abc, re.M)
    k = KEY.search(abc)
    low = style.lower()
    inst = req.get("instrumental") is True or bool(re.match(r"\s*instrumental\b", low)) or (
        "lyrics" in req and not re.sub(r"\[[^\]]*\]", "", str(req.get("lyrics") or "")).strip())
    f, ma = bool(re.search(r"\b(female|soprano|contralto|mezzo|alto|girl|woman)\b", low)), bool(re.search(r"\b(male|baritone|baritenor|tenor|bass vocal|bass voice|man)\b", low))
    voice = "none" if inst else "both" if (f and ma) or re.search(r"\b(duet|choir|choral)\b", low) else "female" if f else "male" if ma else "?"
    return {"bpm": int(m.group(1)) if m else None, "key": k.group(1) if k else "", "voice": voice, "inst": inst,
            "tags": [t.strip().lower() for t in re.split(r"[,;/|\n]", style) if t.strip()][:24]}


def voice_in(req, timing, cue_in, cue_out):
    """the second the first word is sung, from the take's own timing; an instrumental: its whole length; None when nobody measured it"""
    if words_of(req)["inst"]:
        return cue_out
    rows = get_json(timing).get("rows") if timing else None
    at = [r.get("start") for r in rows or [] if isinstance(r, dict) and isinstance(r.get("start"), (int, float)) and not r.get("guessed")]
    return max(cue_in, float(min(at))) if at else None


def true_peak(x, sr):
    """the linear true peak, plenio_core's own filter; only what could hold it is looked at four times finer: a piece whose samples stay 4 dB under the
    highest cannot reach it. x: (frames, channels) float32"""
    import numpy as np
    from scipy import signal
    from plenio_core.audio import loudness as pl
    n, pad = 8192, 64
    if sr >= 96000 or len(x) < 4 * n:
        return pl.true_peak(x.T.astype(np.float64), sr)
    k = len(x) // n * n
    p = np.append(np.abs(x[:k]).reshape(-1, n, x.shape[1]).max((1, 2)), np.abs(x[k:]).max() if k < len(x) else 0)
    h, best = pl._interpolation_filter(sr, 4), float(p.max())
    h = (h * 4).astype(np.float32) if abs(h.sum() - 1) < 0.1 else h.astype(np.float32)
    half = (len(h) - 1) // 2
    for i in np.argsort(-p):
        if p[i] < best * 0.63:
            break
        y = signal.upfirdn(h, x[max(0, i * n - pad):(i + 1) * n + pad], 4, 1, axis=0)
        best = max(best, float(np.abs(y[half:-half or None]).max()))
    return best


def measure(folder, rel="", timing=None):
    import numpy as np
    import soundfile as sf
    from plenio_core.audio.loudness import measure as loud
    folder = Path(folder)
    a = path_ok(folder, rel)
    if a is None:
        raise FileNotFoundError("the take has no such sound file")
    st = stamp_of(a, timing)
    x, sr = sf.read(str(a), dtype="float32", always_2d=True)
    if x.shape[1] > 2:
        x = x[:, :2]
    if not np.isfinite(x).all() or len(x) < sr:
        raise ValueError("the sound file is damaged or empty")
    m = loud(x.T.astype(np.float64), sr, with_true_peak=False)
    if m.integrated_lufs is None:
        raise ValueError("the sound file is silent")
    h = sr // 50
    env = (x[:len(x) // h * h].reshape(-1, h, x.shape[1]) ** 2).mean((1, 2)).astype(np.float64)
    c = cues(env, h / sr)
    if c is None:
        raise ValueError("the sound file is silent")
    try:
        req = _obj(folder / "request.json")
    except (OSError, ValueError):
        req = {}
    w, vi = words_of(req), voice_in(req, timing, c["cue_in"], c["cue_out"])
    tp = 20 * math.log10(true_peak(x, sr) + 1e-12)
    return dict({"format": FORMAT, "v": MEASURE, "path": rel, "stamp": st, "seconds": round(len(x) / sr, 3), "rate": sr, "channels": x.shape[1],
                 "lufs": round(m.integrated_lufs, 2), "tp": round(tp, 2), "gain_db": gain_for(m.integrated_lufs, tp)}, **c,
                voice_in=None if vi is None else round(vi, 2), bpm=w["bpm"], key=w["key"], energy=_energy(x, sr), made=int(time.time()))


def gain_for(lufs, tp, target=TARGET_LUFS):
    """one gain for the song: towards the target, lowered where its true peak would pass the ceiling. Nothing is compressed, nothing is cut."""
    return round(min(float(target) - lufs, CEILING_DBTP - tp), 2)


def prep(folder, rel="", timing=None):
    """air.json of a take, made when it is missing or the sound changed since. → the record"""
    j = ready(folder, rel, timing)
    if j is None:
        j = measure(folder, rel, timing)
        put_json(Path(folder) / "air.json", j)
    return j


def cover(folder, dst, size=600):
    """a small JPEG of the take's cover, drawn anew so that nothing written inside the file goes with it; False when there is no cover"""
    src = next((Path(folder) / f for f in ("artwork.jpg", "artwork.png", "artwork.webp") if (Path(folder) / f).is_file()), None)
    if src is None:
        return False
    dst = Path(dst)
    if dst.is_file() and dst.stat().st_mtime >= src.stat().st_mtime:
        return True
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_name(f".{dst.stem}.{os.getpid()}.jpg")
    try:
        r = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-y", "-i", str(src), "-frames:v", "1", "-map_metadata", "-1", "-vf",
                            f"scale='min({size},iw)':-2", "-q:v", "4", str(tmp)], stdin=subprocess.DEVNULL, capture_output=True, timeout=60)
        if r.returncode == 0 and tmp.is_file():
            os.replace(tmp, dst)
            return True
    except (OSError, subprocess.SubprocessError):
        pass
    finally:
        tmp.unlink(missing_ok=True)
    return False


# ------------------------------------------------------------------ the pieces every station has without a song
def ambience(seconds=60.0, rate=RATE):
    """The last thing before silence: a minute of quiet sound made here from numbers (soft partials of an open fifth that breathe, no recording)."""
    import numpy as np
    t = np.arange(int(seconds * rate)) / rate
    out = np.zeros((len(t), 2))
    for k, (f, a) in enumerate(((110.0, 1.0), (165.0, 0.7), (220.0, 0.6), (330.0, 0.35), (440.0, 0.22), (495.0, 0.12))):
        turn = round(seconds * (0.05 + 0.013 * k)) / seconds            # whole turns in the piece, so its end meets its beginning
        f = round(f * seconds) / seconds
        breath = 0.6 + 0.4 * np.sin(2 * math.pi * turn * t + k)
        pan = 0.5 + 0.35 * np.sin(2 * math.pi * turn * t + 2.1 * k)
        s = a * breath * np.sin(2 * math.pi * f * t + 1.7 * k)
        out += np.stack([s * np.sqrt(1 - pan), s * np.sqrt(pan)], 1)
    return (out * (10 ** (-30 / 20) / np.sqrt(np.mean(out ** 2)))).astype(np.float32)


def family_key(req, name):
    """the same words are the same song: a key of the lyrics without tags and marks; an instrumental's, its tune's"""
    ly = re.sub(r"[\W_]+", "", re.sub(r"\[[^\]]*\]", "", str(req.get("lyrics") or "")).lower())
    if len(ly) > 20:
        return "w" + hashlib.sha1(ly.encode("utf-8")).hexdigest()[:12]
    abc = re.sub(r"\s+", "", str(req.get("abc") or ""))
    return "s" + hashlib.sha1(abc.encode("utf-8")).hexdigest()[:12] if len(abc) > 200 else "t" + name


def main(argv):
    if argv[:1] != ["many"]:
        print(__doc__, file=sys.stderr)
        return 2
    try:
        import winx
        winx.lower_priority(12)
    except (OSError, ImportError):
        pass
    for line in sys.stdin:
        if not line.strip():
            continue
        j = json.loads(line)
        out = {"dir": j["dir"]}
        try:
            out["air"] = prep(j["dir"], j.get("path") or "", j.get("timing"))
            if j.get("cover"):
                out["cover"] = cover(j["dir"], j["cover"])
        except Exception as e:  # noqa: BLE001   one broken file never stops the others; it is said and set aside
            out["error"] = f"{type(e).__name__}: {e}"[:300]
        print(json.dumps(out, ensure_ascii=False), flush=True)
    return 0


if __name__ == "__main__":
    for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ.setdefault(_k, "2")
    sys.exit(main(sys.argv[1:]))
