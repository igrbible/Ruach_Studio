"""HERESY 3171 (DAW Ф2·02; the vision of 28.11.2026: «Выделил строку или кусок волны, нажал «Перепеть». Движок поёт две-три версии, новый дубль
сразу раскладывается на стемы теми же движками, что текущий набор, и его стемы встают версиями дорожек»; Viktor 30.11.2026: «Ф2 · 02 продолжишь в
среду утром»; 02.12.2026: «Свою пятифазную ересь DAW закрой первостепенным приоритетом»): a stretch of a take sung anew from the DAW.

One job, two or three versions (A, B, C; «more» goes on with D, E…). Each version is a take of its own, sung by the Section editor's chain unchanged
(section.chain, its A step and its replay: the draft sings on from the take's own codes before the cut with the take's own adapters and a new music
seed, the stretch is laid in, the whole stream rendered once on the take's own sound seed), so its length is the take's. Each is then checked against
the take (its sound within 0.05 s of the take's, the same rate), split by the same engines as the set the DAW shows (stems_async: the same set's
name), and its stems laid beside that set as a branch of the take's own tree (derived/resing-ID-V/: hard links of the child's stems, each file
naming the stem it is a version of), so the DAW lists them as versions of the same lanes through daw.set_info as it is, nothing in it changed. The
page weaves only the stretch, and only on the voice's lanes (comping, 2948: 10 ms crossfades); the band's lanes get the new stems as versions no
mix plays until chosen. Only edits that keep the length: a line, a section replaced, a window. One that changes it (once more, an interlude, Repeat,
Remove, Insert, re-sing to the end, Extend) is the Section editor's. A take with no kept request or no music codes (an import, a MIDI file's take, a
DAW project) is refused in the chain's own words, before anything is sung.

    start(body)          POST /daw/resing {name, set, op, a, b, section, lines, lyrics | row+words, expect, versions, hw} · {more: id, versions} ·
                         {resume: id, hw} · {stop: id} · {keep: id, v} · {discard: id}
    state(name)          GET /daw/resing?name=: the take's jobs, newest first (their ledgers, cache/daw-resing/), each version's take, set and branch
    live()               the jobs not ended, for /health

G1-2 (TODO-2.0.0-PLUS: «Replace a section, дальше: Whisper проверяет, спела ли каждая версия свои слова»): each version made is heard by Whisper on
its own voice stem over the stretch (setup's hear: the lab's whisper_job.py; a stand-in in the test), and the lines the stretch should hold (the
line's new words, the page's «expect», else the take's own timing over the stretch) are looked for in what it heard. A line under half heard is
said «did not sing: «…»»: the version is made and kept as any other, only flagged for the ear. When Whisper hears no words at all (it is often
deaf to singing: its VAD and its music filter), or there are no lines to look for, no voice stem, no Whisper, the version is «not checked», never
«passed»: an empty hearing is no evidence that the words were sung.
"""
import contextlib
import difflib
import json
import os
import random
import re
import shutil
import threading
import time
from pathlib import Path

import soundfile as sf

import lineage                                     # HERESY 3480: bad_take
import stem_engines
import take_audio
import winx                                        # HERESY 3456: replace

P = {}                      # setup: outputs, section, stems, say, trash, derived_delete, cache, frozen
LIVE, RUNS = {}, {}         # job id -> its ledger while a thread runs it; job id -> {cancel, chain}
LOCK = threading.Lock()
RUN = {"poll": 2.0}         # the waits, seconds (the test makes them short)
OPS = ("line", "replace", "window")
LONGER = ("once", "interlude", "copy", "remove", "insert", "from", "extend")
VOICE = ("vocals", "lead_vocal", "backing_vocals")   # the lanes the page weaves: the whole voice, the lead, the backing
MAX_VERSIONS = 3
LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
JOB_RE = re.compile(r"\d{8}-\d{6}-\d{4}")
KEEP = 10                   # ledgers kept a take, as many as state() shows; older ones of jobs not running pruned when a new job starts
INDEX = {"dir": None, "names": {}}   # the ledgers' folder and job id -> take name: read once a lab, then kept by _save and _prune


def setup(**kw):
    P.update(kw)


def _mss(t):
    t = max(0.0, float(t))
    return f"{int(t) // 60}:{int(t) % 60:02d}"


def _ldir():
    d = Path(P["cache"]) / "daw-resing"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _save(led):
    p = _ldir() / (led["id"] + ".json")
    tmp = p.with_name(p.name + ".part")
    tmp.write_text(json.dumps(led, ensure_ascii=False), encoding="utf-8")
    winx.replace(tmp, p)                                 # HERESY 3456: tried again on Windows while a read holds it
    _index()[led["id"]] = led.get("name") or ""


def _index():
    """job id -> take name of every ledger (the skeptic, 03.12.2026: each GET read every ledger of every take, the page asking every 2.5 s while
    a job runs): read once a lab, or again when the folder is another (a test's), then kept by _save and _prune."""
    d = _ldir()
    with LOCK:
        if INDEX["dir"] != str(d):
            names = {}
            for p in d.glob("*.json"):
                try:
                    names[p.stem] = json.loads(p.read_text(encoding="utf-8")).get("name") or ""
                except (OSError, ValueError, AttributeError):
                    continue
            INDEX.update(dir=str(d), names=names)
        return INDEX["names"]


def _prune(name):
    """the take's ledgers past the newest KEEP (state() shows no more), of jobs not running, removed; their takes and branches stay where they are"""
    names, live = _index(), set(_running(name))
    for k in sorted((k for k, n in list(names.items()) if n == name), reverse=True)[KEEP:]:
        if k not in live:
            (_ldir() / (k + ".json")).unlink(missing_ok=True)
            names.pop(k, None)


def _load(jid):
    if not JOB_RE.fullmatch(str(jid)):
        raise ValueError("no such re-sing")
    try:
        return json.loads((_ldir() / (str(jid) + ".json")).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise ValueError("no such re-sing: its ledger is gone") from None


def _running(name=None, jid=None):
    with LOCK:
        return [k for k, v in LIVE.items() if v.get("status") in ("queued", "running") and (name is None or v.get("name") == name)
                and (jid is None or k == jid)]


def live():
    with LOCK:
        return [{"id": k, "status": v["status"], "name": v["name"]} for k, v in LIVE.items() if v.get("status") in ("queued", "running")]


def _sung(lines):
    """the indexes of the lyrics' sung lines, as lab/timing.py rows_of counts them (the DAW's words lane rows, in order)"""
    from gloss_core import norm
    out = []
    for i, raw in enumerate(lines):
        s = raw.strip()
        if not s or s.startswith(("[", "(")):
            continue
        if norm(re.sub(r"\([^)]*\)", "", s)).split():
            out.append(i)
    return out


def words_in(lyrics, row, words):
    """the lyrics with their row-th sung line (the words lane's row) changed to words, its lead kept; ValueError when there is no such line"""
    lines = str(lyrics or "").split("\n")
    rows = _sung(lines)
    try:
        row = int(row)
    except (TypeError, ValueError):
        raise ValueError("row: the words lane's line, a number") from None
    if not 0 <= row < len(rows):
        raise ValueError(f"the take's lyrics have no sung line {row + 1}")
    words = re.sub(r"\s+", " ", str(words or "")).strip()
    if not words:
        raise ValueError("The line is empty")
    if len(words) > 400:
        raise ValueError("a line of 400 characters at most")
    i = rows[row]
    lines[i] = re.match(r"^\s*", lines[i]).group(0) + words
    return "\n".join(lines)


def _audio(d):
    """a take's sound: (seconds, rate), or None"""
    for f in take_audio.FILES:                           # HERESY 3571
        try:
            i = sf.info(str(Path(d) / f))
            return i.frames / i.samplerate, i.samplerate
        except (OSError, RuntimeError, ValueError):
            continue
    return None


def _set_of(d, rel):
    """the set the DAW shows, checked: its manifest; a set split from another file of the tree, a project's, refused in words"""
    rel = str(rel or "")
    if not re.fullmatch(r"derived/stems-[A-Za-z0-9._-]+", rel):
        raise ValueError("set: a set of stems of the take (derived/stems-…)")
    try:
        man = json.loads(Path(Path(d) / rel / "manifest.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise ValueError(f"{rel}: no such set of stems in this take") from None
    if man.get("kind") != "stems":
        raise ValueError(f"{rel} is not a set of stems")
    if man.get("mode") == "project":
        raise ValueError("this take kept no music codes")
    src = man.get("source") or "the take"
    if src != "the take":
        raise ValueError(f"this set was split from {Path(str(src)).name}, not from the take: a version sung anew is split from its own sound, so only a set "
                         "split from the take itself takes its stems as versions")
    return man


def _check(name, body):
    """the body checked as the chain will check it, nothing started: (led's fields). ValueError with the reason"""
    sec = P["section"]
    name = str(name or "")
    if lineage.bad_take(name) or not (Path(P["outputs"]) / name).is_dir():
        raise ValueError("bad take name")
    op = str(body.get("op") or "")
    if op in LONGER:
        raise ValueError("an edit that changes the take's length is made in the Musician's Section editor: the DAW sings anew only what keeps "
                         "the take's length (a line, a section, a window)")
    if op not in OPS:
        raise ValueError("op: line, replace or window")
    if name in (P["frozen"]() or set()):
        raise ValueError("frozen with its workspace: unfreeze it first")
    req = sec._request(name)
    if req is None or req.get("imported"):
        raise ValueError("no request kept: an imported take cannot be sung anew")
    if req.get("project"):
        raise ValueError("this take kept no music codes")
    if req.get("edited"):
        raise ValueError("an edited take (Crop, Remove, Repeat or Insert) keeps its source's whole stream of codes: its own come by its token map, "
                         "and none were sent")
    codes = [x for x in str(req.get("semantic_tokens") or "").split(",") if x.strip()]
    if not codes:
        raise ValueError("this take kept no music codes")
    end = len(codes) / sec.FPS
    label = str(body.get("section") or "").strip()[:60]
    try:
        a, b = round(float(body.get("a")), 2), round(float(body.get("b")), 2)
    except (TypeError, ValueError):
        raise ValueError("a and b: the stretch's seconds") from None
    if not label:
        label = ("window " if op == "window" else "line " if op == "line" else "") + _mss(a) + "–" + _mss(b)
    one = {"op": "replace" if op == "window" else op, "a": a, "b": b, "section": label}
    if isinstance(body.get("lines"), list):
        one["lines"] = body["lines"]
    sec._ops([one], end)                              # the chain's own words: inside the take, two seconds at least, its lines inside its cut
    d = Path(P["outputs"]) / name
    man = _set_of(d, body.get("set"))
    own = _audio(d)
    if not own:
        raise ValueError("the take has no sound of its own to measure its versions against")
    lyrics = body.get("lyrics")
    lyrics = str(lyrics) if isinstance(lyrics, str) and lyrics.strip() else str(req.get("lyrics") or "")
    if body.get("row") is not None and body.get("words") is not None:
        lyrics = words_in(lyrics, body.get("row"), body.get("words"))
    if not lyrics.strip():
        raise ValueError("the lyrics are empty")
    if len(lyrics) > 2 ** 18:
        raise ValueError("lyrics: text, 256 KB at most")
    try:
        n = int(body.get("versions") or 2)
    except (TypeError, ValueError):
        n = 0
    if not 1 <= n <= MAX_VERSIONS:
        raise ValueError("one version to three")
    hw = str(body.get("hw") or "")
    if hw not in ("", "cpu", "wait"):
        raise ValueError("hw: a card, the processor (cpu) or a wait for a card (wait)")
    expect = body.get("expect")                        # G1-2: the lines the stretch should hold, for Whisper's check (the page's words lane)
    if expect is not None and (not isinstance(expect, list) or len(expect) > 40 or not all(isinstance(x, str) and len(x) <= 400 for x in expect)):
        raise ValueError("expect: the stretch's lines, forty at most, 400 characters each")
    expect = [re.sub(r"\s+", " ", x).strip() for x in expect or [] if x.strip()]
    if body.get("row") is not None and body.get("words") is not None:
        expect = [re.sub(r"\s+", " ", str(body["words"])).strip()]   # a line sung anew: its new words
    return {"name": name, "op": op, "a": a, "b": b, "section": label, "lines": one.get("lines"), "lyrics": lyrics, "n": n, "hw": hw, "expect": expect,
            "set": str(body.get("set")), "mode": man.get("mode"), "engines": man.get("engines") or {}, "seconds": round(own[0], 3), "rate": own[1]}


def start(body):
    """POST /daw/resing: (code, answer). 202 {id, name, versions}; 409 {id} when a re-sing of this take runs; ValueError (400) with the reason"""
    body = body if isinstance(body, dict) else {}
    for k, f in (("resume", resume), ("stop", stop), ("discard", discard)):
        if body.get(k):
            return f(str(body[k]), body) if k == "resume" else f(str(body[k]))
    if body.get("keep"):
        return keep(str(body["keep"]), str(body.get("v") or ""))
    if body.get("more"):                              # «Ещё 2 версии»: the same stretch, the letters going on
        return more(str(body["more"]), body)
    f = _check(body.get("name"), body)
    busy = _running(f["name"])
    if busy:
        return 409, {"id": busy[0], "error": "a stretch of this take is being sung anew"}
    jid = time.strftime("%Y%m%d-%H%M%S") + "-" + str(random.randrange(1000, 9999))
    led = dict(f, id=jid, status="queued", why="", at=time.time(), since=time.time(), more="",
               versions=[{"v": LETTERS[i], "status": "queued", "phase": ""} for i in range(f["n"])])
    del led["n"]
    _save(led)
    _prune(f["name"])
    _go(led)
    P["say"](f"re-sing in the DAW · {f['name']} · {f['section']} · {f['n']} version{'s' if f['n'] > 1 else ''} queued")
    return 202, {"id": jid, "name": f["name"], "versions": [v["v"] for v in led["versions"]]}


def more(jid, body):
    """{more: id, versions, hw}: two (or one, or three) more versions of the same stretch in the same job, D, E… after its letters, so the page
    that follows the job sees them and Keep and Cancel all reach them (the skeptic, 03.12.2026: a new job's id the page never followed). The take
    checked again as a new job's; the versions made, kept or trashed stay as they are; only the new ones are sung."""
    led = _load(jid)
    if _running(jid=jid):
        return 409, {"id": jid, "error": "it runs"}
    busy = _running(led["name"])
    if busy:
        return 409, {"id": busy[0], "error": "a stretch of this take is being sung anew"}
    f = _check(led["name"], dict({k: led.get(k) for k in ("name", "op", "a", "b", "section", "lines", "lyrics", "set", "hw")},
                                 versions=body.get("versions") or 2, **({"hw": body["hw"]} if body.get("hw") is not None else {})))
    first = max(LETTERS.index(v["v"]) for v in led["versions"]) + 1 if led["versions"] else 0
    if first + f["n"] > len(LETTERS):
        raise ValueError("twenty-six versions of one stretch at most")
    new = [{"v": LETTERS[first + i], "status": "queued", "phase": ""} for i in range(f["n"])]
    led["versions"] += new
    led.update(status="queued", why="", since=time.time(), hw=f.get("hw", led.get("hw")))
    _save(led)
    _go(led)
    P["say"](f"re-sing in the DAW · {led['name']} · {led['section']} · {len(new)} more version{'s' if len(new) > 1 else ''} queued")
    return 202, {"id": jid, "name": led["name"], "versions": [v["v"] for v in new]}


def _go(led):
    RUNS[led["id"]] = {"cancel": False, "chain": None}
    with LOCK:
        LIVE[led["id"]] = led
    threading.Thread(target=_run, args=(led,), daemon=True).start()


class Stopped(Exception):
    pass


def _nap(run):
    end = time.time() + RUN["poll"]
    while time.time() < end:
        time.sleep(min(0.05, RUN["poll"]))


def _chain_now(name, cid):
    """the chain's (status, take, why): its live state while the lab keeps it, else its ledger"""
    st = P["section"].job(cid)
    if st:
        return st.get("status"), (st.get("takes") or [None])[0], st.get("why") or ""
    for c in P["section"].chains(name).get("chains", []):
        if c.get("id") == cid:
            return c.get("status"), c.get("take"), c.get("why") or ""
    return "gone", None, "its ledger is gone"


def _sing(led, ver, run, resuming):
    """the version's take: the chain started (or the one it began followed, resumed when it was cut or failed) and followed to its end"""
    sec, name = P["section"], led["name"]
    cid = ver.get("chain")
    if cid:
        st, take, why = _chain_now(name, cid)
        if st == "done" and take:
            return take
        if st in ("cut", "failed", "cancelled") and resuming:
            code, ans = sec.chain({"resume": cid})
            if code == 409 and ans.get("id") != cid:
                raise RuntimeError("a Section editor chain of this take is running: resume this when it ends")
        elif st not in ("queued", "running"):
            raise RuntimeError(why or st)
    else:
        one = {"op": "replace" if led["op"] == "window" else led["op"], "a": led["a"], "b": led["b"], "section": led["section"]}
        if led.get("lines"):
            one["lines"] = led["lines"]
        code, ans = sec.chain({"name": name, "v": ver["v"], "ops": [one], "lyrics": led["lyrics"], "lyrics_a": led["lyrics"]})
        if code == 409:
            raise RuntimeError("a Section editor chain of this take is running: sing this anew when it ends")
        cid = ver["chain"] = ans["id"]
        _save(led)
    run["chain"] = cid
    try:
        while True:
            st, take, why = _chain_now(name, cid)
            if st == "done" and take:
                return take
            if st == "cancelled" or (run["cancel"] and st not in ("queued", "running")):
                raise Stopped()
            if st not in ("queued", "running"):
                raise RuntimeError(why or st or "the chain ended with nothing")
            _nap(run)
    finally:
        run["chain"] = None


def _split(led, ver, run, take):
    """the take split by the set's engines: its set's manifest, named as the DAW's set"""
    mode, eng = led["mode"], led["engines"]
    want = led["set"].split("/", 1)[1]
    first, asked_by = True, P.get("asked_by") or (lambda who: contextlib.nullcontext())
    while True:
        with asked_by("press" if first else "look"):   # HERESY 3573: a split a hand stopped is not begun again by the next look
            r = P["stems"](take, mode, "", led.get("hw") or "", stem_engines.word(eng))
        first = False
        if r.get("kind") == "stems" and isinstance(r.get("files"), list) and not r.get("status"):   # the set's manifest (a job says its status)
            break
        if r.get("status") == "failed":
            if r.get("busy"):
                ver["busy"] = r["busy"]
            raise RuntimeError("the split failed: " + str(r.get("error") or "no reason given"))
        if run["cancel"]:                             # HERESY 3573: the split of its own child take ends with it (it went on to its end, on a card)
            try:
                P.get("stop", lambda key: None)(f"stems:{take}:{mode}{stem_engines.suffix(eng)}")
            except FileNotFoundError:
                pass                                  # it ended meanwhile
            raise Stopped()
        ver["phase"] = "split" + (" (waits for a card)" if r.get("waiting") else "")
        _nap(run)
    if r.get("id") != want:
        raise RuntimeError(f"it was split as {r.get('id')}, not as {want}")
    return r


def _link(src, dst):
    try:
        os.link(src, dst)
    except OSError:                                   # another disk, a system with no links: a copy
        shutil.copy2(src, dst)


def _branch(led, ver, take, man):
    """the child's stems as a branch beside the set: each file a version of the stem of its name"""
    d = Path(P["outputs"]) / led["name"]
    own = json.loads(Path(d / led["set"] / "manifest.json").read_text(encoding="utf-8"))
    mine = {f["name"]: f for f in own.get("files", []) if f.get("name")}
    bid = f"resing-{led['id']}-{ver['v']}"
    label = f"re-sung {ver['v']} · {_mss(led['a'])}–{_mss(led['b'])}"
    tmp, target = d / "derived" / (bid + ".part"), d / "derived" / bid
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    files, cd = [], Path(P["outputs"]) / take / ("derived/" + man["id"])
    for f in man.get("files", []):
        pf = mine.get(f.get("name"))
        if not pf or not (cd / f["file"]).is_file():
            continue
        _link(cd / f["file"], tmp / f["file"])
        files.append({"name": label, "stem": f["name"], "file": f["file"], "path": f"derived/{bid}/{f['file']}", "source": f"{led['set']}/{pf['file']}"})
    if not files:
        shutil.rmtree(tmp, ignore_errors=True)
        raise RuntimeError("its split holds none of the set's stems")
    m = {"id": bid, "kind": "resing", "label": label, "parent": led["name"], "source": led["set"], "child": take, "v": ver["v"], "op": led["op"],
         "a": led["a"], "b": led["b"], "section": led["section"], "voice": [f["stem"] for f in files if f["stem"] in VOICE], "job": led["id"],
         "seed": ver.get("seed"), "files": files, "created": time.strftime("%Y-%m-%d %H:%M")}
    Path(tmp / "manifest.json").write_text(json.dumps(m, ensure_ascii=False, indent=2), encoding="utf-8")
    winx.replace_dir(tmp, target)   # HERESY 3462: the old aside first, deleted last (Windows held files)
    return bid, {f["stem"]: f["path"] for f in files}


HEARD_SHARE = 0.5                                     # a line with less than half its words heard was not sung (timing.align's own measure)
NOT_CHECKED = {"deaf": "Whisper heard no words in its voice over the stretch (it is often deaf to singing): listen to it",
               "no_lines": "no lines are known for this stretch (its words not timed yet)", "no_voice": "its split has no voice stem",
               "no_whisper": "Whisper is not here", "failed": "Whisper did not run",
               "no_words": "the stretch's lines hold no words to listen for (only parentheses, tags or nothing)"}
CJK = re.compile(r"([\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\uff66-\uff9f])")   # written without spaces: each sign a word of its own


def _toks(text):
    """the words of a text, parentheses and tags left out; Chinese and Japanese, written without spaces, sign by sign (G1-2, the verifier's
    follow-up: a whole line was one word, and Whisper's run of two lines in one segment flagged a line sung right)"""
    from gloss_core import norm
    out = []
    for w in norm(re.sub(r"\([^)]*\)|\[[^\]]*\]", " ", str(text or ""))).split():
        out += [x for x in CJK.split(w) if x] if CJK.search(w) else [w]
    return out


def _share(line, heard):
    """the part of a line's words found among the words heard (each heard word used once; a near spelling counts, as timing.align's)"""
    want, pool = _toks(line), list(heard)
    if not want:
        return 0.0                                    # nothing to find is never «found»: _heard leaves such lines out before it asks
    got = 0
    for w in want:
        k = next((i for i, h in enumerate(pool) if h == w or difflib.SequenceMatcher(None, w, h).ratio() >= 0.75), None)
        if k is not None:
            got += 1
            pool.pop(k)
    return got / len(want)


def _expected(led):
    """the lines the stretch should hold: those sent (a line's new words, the page's words lane), else the take's own timing's lines whose middle
    falls inside the stretch (the lab's cache of /timing), else []"""
    if led.get("expect"):
        return list(led["expect"])
    try:
        rows = json.loads((Path(P["cache"]) / f"{led['name']}.timing.json").read_text(encoding="utf-8")).get("rows") or []
    except (OSError, ValueError, AttributeError, KeyError, TypeError):
        return []
    out = []
    for r in rows:
        try:
            m = (float(r["start"]) + float(r["end"])) / 2
        except (KeyError, TypeError, ValueError):
            continue
        if led["a"] <= m <= led["b"] and _toks(r.get("text")):
            out.append(str(r["text"]).strip())
    return out


def _heard(led, ver):
    """G1-2: what Whisper heard of the version's voice over the stretch against the lines it should hold. {status: passed | flagged | not
    checked, missing, said, heard, why}: «not checked» when nothing can be told (never «passed» from an empty hearing)."""
    def no(code, extra=""):
        return {"status": "not checked", "why": code, "said": "not checked: " + NOT_CHECKED[code] + (f" ({extra})" if extra else "")}
    known = _expected(led)
    if not known:
        return no("no_lines")
    want = [x for x in known if _toks(x)]             # G1-2, the verifier's follow-up: «(ooh, ooh)», «[instrumental]» or nothing passed whatever was heard
    if not want:
        return no("no_words", ", ".join(f"«{x}»" for x in known)[:200])
    voice = next((ver["paths"][n] for n in VOICE if n in (ver.get("paths") or {})), None)
    if not voice:
        return no("no_voice")
    if not P.get("hear"):
        return no("no_whisper")
    try:
        text = P["hear"](Path(P["outputs"]) / led["name"] / voice, led["a"], led["b"], led.get("lyrics") or "")
    except Exception as e:                            # Whisper missing, failed or cut: said, the version stays made
        return no("failed", str(e)[:200])
    heard = _toks(text)
    if not heard:
        return no("deaf")
    missing = [x for x in want if _share(x, heard) < HEARD_SHARE]
    if missing:
        return {"status": "flagged", "missing": missing, "heard": str(text)[:400], "said": "did not sing: " + ", ".join(f"«{x}»" for x in missing)}
    return {"status": "passed", "heard": str(text)[:400], "said": "sang its words"}


def _seed(take):
    try:
        ops = json.loads(Path(Path(P["outputs"]) / take / "meta.json").read_text(encoding="utf-8")).get("section_editor", {}).get("ops") or []
        return ops[0].get("seed") if ops else None
    except (OSError, ValueError, AttributeError):
        return None


def _run(led, resuming=False):
    jid, name = led["id"], led["name"]
    run = RUNS.get(jid) or {"cancel": False, "chain": None}
    led["status"] = "running"
    _save(led)
    why = ""
    try:
        for ver in led["versions"]:
            if ver["status"] not in ("queued", "running"):   # made, kept, trashed, or failed and not asked again (more sings only its own)
                continue
            if run["cancel"]:
                raise Stopped()
            ver.update(status="running", error="")
            ver.pop("busy", None)
            try:
                if not ver.get("take"):
                    ver["phase"] = "sung"
                    _save(led)
                    ver["take"] = _sing(led, ver, run, resuming)
                    ver["seed"] = _seed(ver["take"])
                    _save(led)
                got = _audio(Path(P["outputs"]) / ver["take"])
                if not got:
                    raise RuntimeError(f"{ver['take']} has no sound")
                ver["seconds"], ver["rate"] = round(got[0], 3), got[1]
                if abs(got[0] - led["seconds"]) >= 0.05 or got[1] != led["rate"]:
                    raise RuntimeError(f"its length {got[0]:.2f} s at {got[1]} Hz against the take's {led['seconds']:.2f} s at {led['rate']} Hz: "
                                       "not a version of its lanes")
                ver["phase"] = "split"
                _save(led)
                man = _split(led, ver, run, ver["take"])
                ver["split"] = "derived/" + man["id"]
                ver["engines"] = stem_engines.label(man.get("mode"), man.get("engines"))
                ver["phase"] = "laid beside the set"
                ver["branch"], ver["paths"] = _branch(led, ver, ver["take"], man)
                ver["phase"] = "heard by Whisper"            # G1-2: did it sing its words
                _save(led)
                ver["words"] = _heard(led, ver)
                ver.update(status="done", phase="done")
                P["say"](f"re-sing in the DAW · {name} · version {ver['v']}: {ver['take']}, split as {man['id']}, its stems versions of the lanes; "
                         + ver["words"]["said"])
            except Stopped:
                raise
            except Exception as e:                    # a version that fails says why; the next one still tries
                ver.update(status="failed", phase="failed", error=str(e))
                P["say"](f"re-sing in the DAW · {name} · version {ver['v']}: {e}")
            _save(led)
        made = [v for v in led["versions"] if v["status"] == "done"]
        led["status"] = "done" if made else "failed"
        why = "" if made else "nothing made"
    except Stopped:
        led["status"], why = "cancelled", "cancelled"
        for ver in led["versions"]:
            if ver["status"] in ("queued", "running"):
                ver.update(status="cancelled", phase="cancelled")
        P["say"](f"re-sing in the DAW · {name}: stopped")
    except Exception as e:                            # an error out of the frame itself: said as a failure
        led["status"], why = "failed", str(e)
    finally:
        led["why"], led["at"] = why, time.time()
        _save(led)
        RUNS.pop(jid, None)
        with LOCK:
            LIVE.pop(jid, None)


def resume(jid, body=None):
    """{resume: id, hw}: from the version that failed, was stopped or was cut by a restart; a version made is never sung again"""
    led = _load(jid)
    if _running(jid=jid):
        return 409, {"id": jid, "error": "it runs"}
    busy = _running(led["name"])
    if busy:
        return 409, {"id": busy[0], "error": "a stretch of this take is being sung anew"}
    if not any(v["status"] not in ("done", "kept", "trashed") for v in led["versions"]):
        raise ValueError("every version of this re-sing is made")
    hw = (body or {}).get("hw")
    if hw is not None:
        if hw not in ("", "cpu", "wait"):
            raise ValueError("hw: a card, the processor (cpu) or a wait for a card (wait)")
        led["hw"] = hw
    for v in led["versions"]:
        if v["status"] not in ("done", "kept", "trashed"):
            v.update(status="queued", phase="", error="")
    led.update(status="queued", why="")
    _save(led)
    RUNS[jid] = {"cancel": False, "chain": None}
    with LOCK:
        LIVE[jid] = led
    threading.Thread(target=_run, args=(led, True), daemon=True).start()
    P["say"](f"re-sing in the DAW · {led['name']}: resumed")
    return 202, {"id": jid, "name": led["name"], "versions": [v["v"] for v in led["versions"]]}


def stop(jid):
    """{stop: id}: the chain under way stopped at its step (resume goes on from there); a split under way ends on its own"""
    run = RUNS.get(jid)
    if not run:
        raise ValueError("no re-sing of that id runs")
    run["cancel"] = True
    if run.get("chain"):
        try:
            P["section"].cancel(run["chain"])
        except ValueError:
            pass
    return 200, {"stopping": jid}


def _drop(led, ver):
    """a version taken away: its take to the trash, its branch to the take's own trash of branches (one a branch was made from stays, said)"""
    said = []
    if ver.get("take") and (Path(P["outputs"]) / ver["take"]).is_dir():
        try:
            P["trash"]([ver["take"]])
        except Exception as e:
            said.append(f"{ver['take']} not put in the trash: {e}")
    if ver.get("branch") and (Path(P["outputs"]) / led["name"] / "derived" / ver["branch"]).is_dir():
        try:
            P["derived_delete"](Path(P["outputs"]) / led["name"], ver["branch"])
        except Exception as e:                        # derived_trash.HasChildren: a branch made from it keeps it
            said.append(f"{ver['branch']} stays: {e}")
    ver["status"] = "trashed"
    return said


def keep(jid, v):
    """{keep: id, v}: the version kept, the others of the job to the trash (their takes and their branches); the kept take stays in the Library"""
    led = _load(jid)
    if _running(jid=jid):
        raise ValueError("it runs: stop it first")
    ver = next((x for x in led["versions"] if x["v"] == v), None)
    if not ver or ver["status"] not in ("done", "kept"):
        raise ValueError(f"no version {v} made in this re-sing")
    said = []
    for x in led["versions"]:
        if x is not ver and x["status"] not in ("trashed", "kept"):   # one kept before stays kept (and in the Library)
            said += _drop(led, x)
    ver["status"] = "kept"
    _save(led)
    for s in said:
        P["say"](f"re-sing in the DAW · {led['name']}: {s}")
    return 200, dict(state(led["name"], jid), said=said)


def discard(jid):
    """{discard: id}: every version on trial to the trash, as «Отменить всё» asks (one kept before stays kept)"""
    led = _load(jid)
    if _running(jid=jid):
        raise ValueError("it runs: stop it first")
    said = []
    for x in led["versions"]:
        if x["status"] not in ("trashed", "kept"):
            said += _drop(led, x)
    led["status"] = "discarded"
    _save(led)
    for s in said:
        P["say"](f"re-sing in the DAW · {led['name']}: {s}")
    return 200, dict(state(led["name"], jid), said=said)


def _public(led):
    keys = ("id", "name", "op", "a", "b", "section", "set", "status", "why", "at", "since", "seconds", "rate", "hw", "more")
    vs = [{k: v.get(k) for k in ("v", "status", "phase", "error", "take", "seed", "seconds", "rate", "split", "engines", "branch", "paths", "busy", "words")
           if v.get(k) is not None} for v in led["versions"]]
    return dict({k: led.get(k) for k in keys}, versions=vs, voice=list(VOICE))


def state(name, jid=None):
    """GET /daw/resing?name=[&id=]: the take's re-sings, newest first (a running one as it stands), ten at most"""
    out = []
    with LOCK:
        live = {k: json.loads(json.dumps(v)) for k, v in LIVE.items()}
    for k in sorted((k for k, n in list(_index().items()) if n == name and (not jid or k == jid)), reverse=True):
        p = _ldir() / (k + ".json")
        led = live.get(k)
        if led is None:
            try:
                led = json.loads(p.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if led.get("status") in ("queued", "running"):
                led["status"] = "cut"                # cut by a restart of the lab: resume goes on from where it stood
        if led.get("name") != name:
            continue
        out.append(_public(led))
        if len(out) >= 10:
            break
    return {"name": name, "jobs": out}
