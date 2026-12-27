"""HERESY 3186 (Viktor 02.12.2026: «Идея по обмену между Студиями. При сохранении или экспорте FLAC или WAV внедрять в метаданые всю инфу опционально,
и при импорте трека создавать полноценную карточку.»): a take's card inside its own WAV or FLAC, so that another Studio importing the file makes it a
take whole, its passport filled and its recipe ready to sing again. 2.2.0, In the Making: the page asks for it only behind Engine → Defaults → «Take
cards in WAV and FLAC (2.2.0, experimental)» (yue2.takeCards, Expert's, off); off, nothing here is called and every download, export and import is
2.1.0's byte for byte.

The card is one JSON document, SCHEMA (ruach.take-card/1):
  schema · studio (the version that wrote it) · take (its folder's name, the take's id) · title · made · meta {how it came out: the model, the stages,
  the plan's length, the render's time…} · recipe {what sings it again: style, lyrics, the score, the three seeds, the backbone, the decoder, the
  guidance, the samplers, the solver and its steps, the preset, the adapters by name…} · file {kind, label, name}, for a file of the take's tree (a
  DAW mix, a stem, a remaster) · source {take, title, meta, recipe}, the take a mix or a version was made from when it holds no recipe of its own ·
  masked (how many names were masked) · left_out (what did not fit)
  · FLAC: the Vorbis comment RUACH_TAKE=<the JSON>, beside TITLE (when the file has none), ARTIST (Content Credentials' author, when set) and a COMMENT
    naming the card;
  · WAV: a LIST/INFO chunk (INAM, IART, ICMT, ISFT, ICRD) and a chunk of its own, «rsjs», holding the JSON; a RIFF reader skips both. The file's
    other chunks stay as they are; a card or an INFO list it had before is replaced.
Nothing private goes in. What stays home: the take a version was made from by its name on this machine (parent, the kept and the source codes, an
edit's record, a mix's take), the Narrator's voices and engine, the provenance's «by», the listener's own marks, private_voice. A path of this
machine goes as its file's name alone; the login name never stands in a name; an adapter matching heresy/MISC/private-terms.txt (where that file
is: Viktor's own Studio, never a release) is renamed «adapter-not-published-N», a voice adapter not published by its type (voice-ru-m-baritenor-117) is
renamed «voice-adapter-not-published-N» whatever the file says (the owner's own voices among them, in a release too), and any other private term
in a word is masked «•••». The finished JSON is read once more: with a private term, the home folder or an unpublished voice left in it, or the
private terms' file unreadable, no card goes at all, said. At most MAX_BYTES: the music codes are left out first (said in left_out), then no card.
The JSON's «<», «#!», «%PDF» and the DOS stub's words are written as \\u escapes, so the import's own guard (upload_guard: a script or a program
hidden in the sound) never takes a card's lyrics for one.

On import, a card is taken only when it reads whole: its schema ruach.take-card/1 (a later form or none: a plain import, said), the recipe and the
meta each key of its known type (a key of another type or unknown is kept in the take's card.json and said in «ignored», never sent to the engine),
a JSON that does not parse: a plain import, said.

    put(d, data, fmt, version, kit, rel="", author="")   → (bytes, said)      the take folder d's card into its WAV or FLAC (rel: a file of its tree)
    card_of(d, version, kit, rel="")                      → (card | None, said) the card, masked and checked, or none and why
    embed(data, fmt, text, basics)                        → bytes             the JSON text into the file (ValueError: not a WAV or FLAC it can write)
    find(data)                                            → (text | None, said) a card's JSON in a FLAC's or WAV's bytes
    accept(text)                                          → (card | None, said) parsed and checked
    made_here(card, title, filename, nbytes, at)          → (request, meta)   the new take's request.json and its meta.json fields

    .venv/bin/python lab/take_card.py FILE…   prints each file's card (or why none), as an import would read it"""
import getpass
import io
import json
import re
import struct
import sys
import time
from pathlib import Path

SCHEMA = "ruach.take-card/1"
KEY = "RUACH_TAKE"                      # the FLAC's Vorbis comment
CHUNK = b"rsjs"                         # the WAV's chunk of its own
MAX_BYTES = 1 << 20                     # the card at most, as UTF-8 JSON: the music codes go first
READ_MAX = 4 << 20                      # a card bigger than this is not read
PUBLISHED_VOICE = re.compile(r"^voice-[a-z]{2}-[mf]-[a-z]+-\d+$")   # heresy/tools/workspace_export.py's: a voice published by its type
STAND_IN = re.compile(r"^(?:voice-)?adapter-not-published-\d+$")
MASK = "•••"
PROSE = ("title", "style", "lyrics", "abc")   # the user's own words: a private term masked inside them, never the login name

# the recipe: each key that sings the take again, with its type. Every other key of request.json stays home (see above)
S, I, N, B, D, L = "str", "int", "num", "bool", "dict", "list"
RECIPE = {"title": S, "style": S, "lyrics": S, "cot": S, "abc": S, "abc_continue": B, "abc_seed": I, "duration": N, "lm_seed": I, "seed": I,
          "solver": S, "steps": I, "lm_batch_size": I, "synth_batch_size": I, "abc_sampling": D, "semantic_sampling": D, "semantic_tokens": S,
          "cfg_scale": N, "cfg_lyrics": N, "output_format": S, "peak_clip": N, "mp3_bitrate": I, "vae": S, "sliders": L, "loras": L, "adapters": L,
          "lora_groups": L, "backbone": S, "plan_only": B, "score_fill": B, "score_guard": B, "score_planned": B, "plan_retries": I, "plan_retried": L,
          "plan_seed": I, "nar_pieces": B, "nar_ladder": B, "harmony": D, "instrumental": B, "vocal_octave": I, "free_tempo": B, "preset": S,
          "preset_changed": B, "fade_in": N, "fade_out": N, "end_at": N, "no_train": B}
# how it came out (the passport's rows); the listener's marks (favorite) and the provenance's «by» stay home
META = {"model": S, "stages": D, "plan_seconds": N, "render_seconds": N, "provided_score": B, "truncated": B, "song": I, "variation": I,
        "score_warning": S, "kv_fit": D, "floor_lowered": D, "floor_bound": D, "window_held": N, "seconds": N, "format": S, "no_train": B,
        "vocal_moved": I,                               # HERESY 3503: an instrumental's notes moved to the instrument (3499)
        "rtf": D}                                       # HERESY 3361: the run that made it (its audio, its seconds, the device, what ran)
TOP = ("schema", "studio", "take", "title", "made", "meta", "recipe", "file", "source", "masked", "left_out")
SIGNS = ("#!/bin/", "#!/usr/bin/", "%PDF-1.", "This program cannot be run in DOS mode")   # upload_guard._SIGNS that JSON text could spell («<» apart)
HOME_PATH = r"(?:~|/home/[^/\s\"']+|/Users/[^/\s\"']+|/root|[A-Za-z]:\\Users\\[^\\\s\"']+)"
ABS_PATH = re.compile(r"(?<![\w.~/\\-])(?:~[/\\]|/(?:home|Users|root|mnt|media|run|tmp|var|opt|srv|data|Volumes|private)/|[A-Za-z]:[\\/]|\\\\)[^\s\"'<>|*?]*")


def _typed(v, t):
    if t == S:
        return isinstance(v, str)
    if t == I:
        return isinstance(v, int) and not isinstance(v, bool)
    if t == N:
        return isinstance(v, (int, float)) and not isinstance(v, bool)
    if t == B:
        return isinstance(v, bool)
    if t == D:
        return isinstance(v, dict)
    return isinstance(v, list)


def private_terms(kit):
    """(pattern | None, broken): every line of heresy/MISC/private-terms.txt (make-release's own list), as one pattern without case; none where the
    file is not (a release, a friend's Studio); broken when the file is there and a line does not compile, so nothing is let out unguarded"""
    p = Path(kit) / "heresy" / "MISC" / "private-terms.txt"
    if not p.is_file():
        return None, False
    try:
        lines = [x.strip() for x in p.read_text(encoding="utf-8").splitlines() if x.strip() and not x.lstrip().startswith("#")]
        for x in lines:
            re.compile(x)
        return (re.compile("|".join(f"(?:{x})" for x in lines), re.I) if lines else None), False
    except (OSError, re.error, UnicodeDecodeError):
        return None, True


class _Masker:
    def __init__(self, private):
        self.private, self.n, self.names = private, 0, {}
        self.home = [h for h in {str(Path.home()), str(Path.home()).replace("/", "\\")} if len(h) > 3]
        try:
            login = getpass.getuser()
        except Exception:                           # no login to be read (a service with no user): nothing to mask
            login = ""
        self.login = re.compile(r"(?<![\w])" + re.escape(login) + r"(?![\w])", re.I) if len(login) >= 3 else None

    def text(self, s, prose=False):
        out = s
        for h in self.home:
            out = out.replace(h, "~")
        out = ABS_PATH.sub(lambda m: re.split(r"[/\\]", m.group(0).rstrip("/\\"))[-1] or MASK, out)   # a path: its file's name alone
        if self.private:
            out = self.private.sub(MASK, out)
        if self.login and not prose:
            out = self.login.sub(MASK, out)
        if out != s:
            self.n += 1
        return out

    def adapter(self, name):
        name = str(name)
        head = re.split(r"[/\\]", name.strip())[0]
        voice = head.lower().startswith("voice-") and not PUBLISHED_VOICE.match(head) and not STAND_IN.match(head)
        if not voice and not (self.private and self.private.search(name)):
            return self.text(name)
        if head not in self.names:
            kind = "voice-adapter-not-published" if voice else "adapter-not-published"
            self.names[head] = f"{kind}-{1 + sum(1 for v in self.names.values() if v.startswith(kind))}"
        self.n += 1
        return self.names[head]

    def deep(self, v, prose=False):
        if isinstance(v, str):
            return self.text(v, prose)
        if isinstance(v, list):
            return [self.deep(x) for x in v]
        if isinstance(v, dict):
            return {self.text(str(k)): self.deep(x) for k, x in v.items()}
        return v


def _part(src, kinds, mask):
    out = {}
    for k, t in kinds.items():
        if k in src and _typed(src[k], t):
            v = src[k]
            if k == "loras":
                v = [dict(x, id=mask.adapter(x.get("id", ""))) if isinstance(x, dict) else mask.deep(x) for x in v]
                v = [mask.deep(x) for x in v]
            elif k == "adapters":
                v = [dict(x, name=mask.adapter(x.get("name", ""))) if isinstance(x, dict) else mask.deep(x) for x in v]
                v = [mask.deep(x) for x in v]
            else:
                v = mask.deep(v, prose=k in PROSE)
            out[k] = v
    return out


def _read(d):
    meta, req = {}, {}
    for name, into in (("meta.json", meta), ("request.json", req)):
        try:
            got = json.loads(Path(Path(d) / name).read_text(encoding="utf-8"))
            if isinstance(got, dict):
                into.update(got)
        except (OSError, ValueError):
            pass
    return meta, req


def _sings(recipe):
    """the recipe sings a song of its own (a score or a seed of the music), not only a mix's or a version's words"""
    return bool(recipe.get("abc") or recipe.get("semantic_tokens")) or "lm_seed" in recipe


def _file_of(d, rel):
    """a file of the take's tree: its branch's kind and label and the file's own name, as its manifest says them"""
    for m in sorted((Path(d) / "derived").glob("*/manifest.json")):
        try:
            man = json.loads(Path(m).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        for f in man.get("files") or []:
            if isinstance(f, dict) and f.get("path") == rel:
                return {"kind": str(man.get("kind") or ""), "label": str(man.get("label") or man.get("kind") or ""),
                        "name": str(f.get("title") or f.get("name") or Path(rel).stem)}
    return {"kind": "", "label": "", "name": Path(rel).stem}


def _made(meta, d):
    t = meta.get("created")
    try:
        return time.strftime("%Y-%m-%d %H:%M", time.localtime(float(t))) if t else ""
    except (TypeError, ValueError, OverflowError):
        return ""


def _dump(card):
    text = json.dumps(card, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    for s in SIGNS:
        text = text.replace(s, "\\u%04x" % ord(s[0]) + s[1:])
    return text


def card_of(d, version, kit, rel=""):
    """The take folder d's card (a file of its tree with rel) as JSON text, masked and read once more: (text, said) or (None, why)."""
    d = Path(d)
    private, broken = private_terms(kit)
    if broken:
        return None, "no card: the private terms did not read, nothing goes out unguarded"
    meta, req = _read(d)
    if not meta:
        return None, "no card: the take's meta.json does not read"
    mask = _Masker(private)
    card = {"schema": SCHEMA, "studio": str(version), "take": mask.text(d.name, True), "title": mask.text(str(meta.get("title") or req.get("title") or d.name), True),
            "made": _made(meta, d), "meta": _part(meta, META, mask), "recipe": _part(req, RECIPE, mask)}
    if rel:
        card["file"] = mask.deep(_file_of(d, rel), prose=True)
    parent = str(req.get("parent") or "")
    if parent and not _sings(card["recipe"]) and re.fullmatch(r"[\w.\-]+", parent) and (d.parent / parent / "meta.json").is_file():
        pm, pr = _read(d.parent / parent)
        card["source"] = {"take": mask.text(parent, True), "title": mask.text(str(pm.get("title") or parent), True),
                          "meta": _part(pm, META, mask), "recipe": _part(pr, RECIPE, mask)}
    card["masked"] = mask.n
    text = _dump(card)
    if len(text.encode("utf-8")) > MAX_BYTES:                # the music codes first: the card is the recipe, the codes only replay it
        for part in (card["recipe"], (card.get("source") or {}).get("recipe") or {}):
            part.pop("semantic_tokens", None)
        card["left_out"] = ["music codes"]
        text = _dump(card)
        if len(text.encode("utf-8")) > MAX_BYTES:
            return None, f"no card: {len(text.encode('utf-8')) // 1024} KB, past the {MAX_BYTES // 1024} KB a card may hold"
    why = leaks(text, card, private, mask.home)
    if why:
        return None, "no card: " + why
    return text, "card" + (f", {mask.n} name{'s' if mask.n != 1 else ''} masked" if mask.n else "")


def leaks(text, card, private, home=()):
    """What private is still in a card's text: a private term, the home folder, an adapter of an unpublished voice; "" when nothing"""
    plain = text.replace("\\u003c", "<")
    if private and private.search(plain):
        return "a private term is left in it"
    if any(h and h in plain for h in home):
        return "this machine's home folder is left in it"
    for part in (card.get("recipe") or {}, (card.get("source") or {}).get("recipe") or {}):
        names = [str(x.get("id", "")) for x in part.get("loras") or [] if isinstance(x, dict)] + \
                [str(x.get("name", "")) for x in part.get("adapters") or [] if isinstance(x, dict)]
        for n in names:
            head = re.split(r"[/\\]", n.strip())[0]
            if head.lower().startswith("voice-") and not PUBLISHED_VOICE.match(head) and not STAND_IN.match(head):
                return "an unpublished voice adapter is left in it"
    return ""


# ---- the file ----
def _chunks(data):
    """[(id, start, size)] of a RIFF/WAVE file, every chunk inside the file; ValueError otherwise"""
    if len(data) < 12 or data[:4] != b"RIFF" or data[8:12] != b"WAVE":
        raise ValueError("not a RIFF WAVE file (an RF64 or a broken one is left as it is)")
    out, pos = [], 12
    while pos + 8 <= len(data):
        cid, size = data[pos:pos + 4], struct.unpack_from("<I", data, pos + 4)[0]
        if pos + 8 + size > len(data):
            raise ValueError(f"its chunk {cid!r} runs past the file's end")
        out.append((cid, pos, size))
        pos += 8 + size + (size & 1)
    if not any(c[0] == b"data" for c in out):
        raise ValueError("no data chunk")
    return out


def _chunk(cid, body):
    return cid + struct.pack("<I", len(body)) + body + (b"\0" if len(body) & 1 else b"")


def _info(data, chunks, basics):
    """the LIST/INFO body: what the file's own INFO held, the card's basics over it"""
    have = {}
    for cid, pos, size in chunks:
        if cid == b"LIST" and data[pos + 8:pos + 12] == b"INFO":
            p, end = pos + 12, pos + 8 + size
            while p + 8 <= end:
                k, n = data[p:p + 4], struct.unpack_from("<I", data, p + 4)[0]
                have[k] = data[p + 8:p + 8 + n]
                p += 8 + n + (n & 1)
    for k, field in ((b"INAM", "title"), (b"IART", "artist"), (b"ICMT", "comment"), (b"ISFT", "software"), (b"ICRD", "date")):
        v = str(basics.get(field) or "").replace("\0", " ")
        if v and (k != b"INAM" or k not in have):
            have[k] = v.encode("utf-8") + b"\0"
    return b"INFO" + b"".join(_chunk(k, v) for k, v in have.items())


def embed(data, fmt, text, basics):
    """The file with the card's JSON text in it, and its basics (title, artist, comment, software, date); ValueError when it cannot be written"""
    if fmt == "flac":
        from mutagen.flac import FLAC
        buf = io.BytesIO(data)
        f = FLAC(buf)
        if basics.get("title") and not f.get("TITLE"):
            f["TITLE"] = basics["title"]
        if basics.get("artist") and not f.get("ARTIST"):
            f["ARTIST"] = basics["artist"]
        if basics.get("comment"):
            f["COMMENT"] = basics["comment"]
        f[KEY] = text
        buf.seek(0)
        f.save(buf)
        return buf.getvalue()
    if fmt == "wav":
        chunks = _chunks(data)
        keep = [data[pos:pos + 8 + size + (size & 1)] for cid, pos, size in chunks
                if cid != CHUNK and not (cid == b"LIST" and data[pos + 8:pos + 12] == b"INFO")]
        body = b"WAVE" + b"".join(k if len(k) % 2 == 0 else k + b"\0" for k in keep) + _chunk(b"LIST", _info(data, chunks, basics)) + _chunk(CHUNK, text.encode("utf-8"))
        if len(body) > 0xFFFFFFFF:
            raise ValueError("past 4 GB with its card: a RIFF file holds no more")
        return b"RIFF" + struct.pack("<I", len(body)) + body
    raise ValueError("a card goes into a WAV or a FLAC only")


def put(d, data, fmt, version, kit, rel="", author=""):
    """(bytes, said): the take's WAV or FLAC with its card, or as it came and why not (a download is never refused for its card)"""
    try:
        text, said = card_of(d, version, kit, rel)
        if text is None:
            return data, said
        card = json.loads(text)
        model = str((card.get("meta") or {}).get("model") or (card.get("recipe") or {}).get("backbone") or "")
        basics = {"title": card.get("title", ""), "artist": author, "software": f"Ruach Studio {version}", "date": (card.get("made") or "")[:10],
                  "comment": f"Ruach Studio take card ({SCHEMA}): {card.get('title', '')}" + (f", sung with {model}" if model else "")}
        return embed(data, fmt, text, basics), said
    except Exception as e:                           # never the download for its card
        return data, f"no card: {type(e).__name__}: {e}"


def find(data):
    """(text, said): the card's JSON text in a FLAC's or a WAV's bytes; (None, why) when there is none or it cannot be read"""
    try:
        if data[:4] == b"fLaC" or (data[:3] == b"ID3" and b"fLaC" in data[:1 << 20]):
            from mutagen.flac import FLAC
            got = FLAC(io.BytesIO(data)).get(KEY)
            if not got:
                return None, "no card in this FLAC"
            text = got[0]
        elif data[:4] == b"RIFF" and data[8:12] == b"WAVE":
            hit = [c for c in _chunks(data) if c[0] == CHUNK]
            if not hit:
                return None, "no card in this WAV"
            _, pos, size = hit[-1]
            if size > READ_MAX:
                return None, f"its card is {size // 1024} KB, past the {READ_MAX // 1024} KB read"
            text = data[pos + 8:pos + 8 + size].decode("utf-8")
        else:
            return None, "no card: neither a FLAC nor a WAV"
    except Exception as e:
        return None, f"its card could not be read: {type(e).__name__}: {e}"
    if len(text.encode("utf-8")) > READ_MAX:
        return None, f"its card is past the {READ_MAX // 1024} KB read"
    return text, "found"


def _taken(src, kinds, ignored, where):
    out = {}
    if not isinstance(src, dict):
        if src is not None:
            ignored.append(where)
        return out
    for k, v in src.items():
        if k in kinds and _typed(v, kinds[k]):
            out[k] = v
        else:
            ignored.append(f"{where}.{k}")
    return out


def accept(text):
    """(card, said): the card read and checked (its known parts typed, the unknown named in «ignored»), or (None, why) for a plain import"""
    try:
        c = json.loads(text)
    except ValueError as e:
        return None, f"its card is not JSON ({e})"
    if not isinstance(c, dict):
        return None, "its card is not a JSON object"
    m = re.fullmatch(r"ruach\.take-card/(\d+)", str(c.get("schema") or ""))
    if not m:
        return None, "not a Ruach Studio take card (no schema ruach.take-card/1)"
    if m.group(1) != "1":
        return None, f"a card of a later form ({c.get('schema')}): this Studio reads {SCHEMA}"
    ignored = [k for k in c if k not in TOP]
    out = {"studio": str(c.get("studio") or "")[:40], "take": str(c.get("take") or "")[:240], "title": str(c.get("title") or "")[:200],
           "made": str(c.get("made") or "")[:40], "masked": c["masked"] if _typed(c.get("masked"), I) else 0,
           "meta": _taken(c.get("meta"), META, ignored, "meta"), "recipe": _taken(c.get("recipe"), RECIPE, ignored, "recipe"), "card": c}
    f = c.get("file")
    if isinstance(f, dict):
        out["file"] = {k: str(f.get(k) or "")[:120] for k in ("kind", "label", "name")}
    s = c.get("source")
    if isinstance(s, dict):
        out["source"] = {"take": str(s.get("take") or "")[:240], "title": str(s.get("title") or "")[:200],
                         "meta": _taken(s.get("meta"), META, ignored, "source.meta"), "recipe": _taken(s.get("recipe"), RECIPE, ignored, "source.recipe")}
    if isinstance(c.get("left_out"), list):
        out["left_out"] = [str(x)[:40] for x in c["left_out"][:8]]
    out["ignored"] = ignored
    return out, "read"


KEEP_META = ("model", "stages", "plan_seconds", "render_seconds", "provided_score", "truncated", "song", "variation", "score_warning", "kv_fit",
             "floor_lowered", "floor_bound", "window_held", "vocal_moved", "rtf")


def made_here(card, title, filename, nbytes, at):
    """(request, meta): the new take's request.json (the recipe, the import said with the card's Studio) and the meta.json fields of how it came out.
    A mix or a version without a recipe of its own sings its source's, its own title, style and lyrics over it."""
    src = card.get("source") or {}
    rec = {}
    if src and not _sings(card["recipe"]):
        rec.update(src.get("recipe") or {})
    rec.update(card["recipe"])
    rec["title"] = title
    rec.setdefault("style", "")
    rec.setdefault("lyrics", "")
    note = {"schema": SCHEMA, "studio": card["studio"], "take": card["take"], "made": card["made"], "masked": card["masked"]}
    for k in ("file", "left_out"):
        if card.get(k):
            note[k] = card[k]
    if src and not _sings(card["recipe"]):
        note["of"] = src.get("title") or src.get("take") or ""
    if card["ignored"]:
        note["ignored"] = card["ignored"][:40]
    rec["imported"] = {"file": filename, "bytes": nbytes, "at": at, "card": note}
    meta_src = dict(src.get("meta") or {}) if src and not _sings(card["recipe"]) else {}
    meta_src.update(card["meta"])
    meta = {k: meta_src[k] for k in KEEP_META if k in meta_src}
    if isinstance(meta.get("rtf"), dict):                  # HERESY 3361: its passport keeps its run, made in another Studio: Engine → Studio performance
        meta["rtf"] = dict(meta["rtf"], imported=True)    # counts only what this one made
    if meta_src.get("no_train") or rec.get("no_train"):    # HERESY 2241's mark kept: its source said never for training
        import no_train
        no_train.mark(meta, "another Studio's take card", f"its card from Ruach Studio {card['studio']} says never for training")
        rec["no_train"] = True
    return rec, meta


if __name__ == "__main__":
    for a in sys.argv[1:]:
        t, said = find(Path(a).read_bytes())
        if t is None:
            print(f"{a}: {said}")
            continue
        c, said = accept(t)
        print(f"{a}: {said}" if c is None else f"{a}: from Ruach Studio {c['studio']}, the take {c['take']} «{c['title']}», "
              f"{len(c['recipe'])} recipe keys, {len(c['meta'])} meta keys, {c['masked']} masked" + (f", ignored {', '.join(c['ignored'])}" if c["ignored"] else ""))
