"""DAW Ф5 · 07, the bridge's way back (the DAW vision of 28.11.2026: «возврат из хоста (стем, сведённый в REAPER или Bitwig, той же длины — версия
дорожки в Студии)»; Viktor 28.11.2026: «хотелось бы иметь полную плагиновую коннективити между Bitwig/REAPER DAW и нашим DAW»): a stem worked on
in another DAW comes back as a version of the lane it was made from, heard, compared and comped there as any other version.

The rule is the versions' own (daw.set_info, ±0.05 s): the file is the lane's length within 0.05 s and at its sample rate, or it is refused in
words that say what to render; nothing is stretched, resampled or guessed. Accepted, it is written as the source's length to the frame (padded with
silence or cut by what the rule allows) at that rate, two sides (one side laid on both, as a lane plays one), in a branch of its own
(derived/return-<stamp>/) whose file names the lane's own stem as its source: set_info lists it as that lane's version, unchanged. 24-bit FLAC
when it stays within full scale; over it (a hot track sent before its fader), 32-bit float WAV, nothing clipped, its peak said in the answer
and kept in the manifest (the lane's trim or fader takes it down as the Studio plays it).

What the project carried (the skeptic's round trip, 02.12.2026): the projects the Studio sends out print each lane with what lies on the lane
itself (daw_out.py: its trim and polarity, its width, its channel and shift, the silences drawn, the stretches moved, laid or comped), so a stem
rendered from such a project already carries them, and the same settings on its lane would play them twice (Guitar exported at −6 dB trim,
turned over and at half width came back 6.7 dB quieter and its polarity turned back). The projects name, lane by lane, what they printed (the
notes' «Ruach printed LANE: {…}» lines, daw_out.notes); the REAPER action sends its lane's line as «printed», the lane's menu what the lane holds
now. The version keeps it in its manifest, set_info shows it on the version, and whatever plays that version (daw_job's Mix and bounce,
daw_play's Forge, daw_out's projects, the page's Live) hears the lane's settings less what is printed in it: the trim and the shift by their
difference, the polarity when it changed, the width by its ratio, only the silences and stretches drawn since, the channel when it changed. The
settings stay the lane's: its other versions hear them whole. A stretch comped onto that version from another version hears only what changed
since too.

    lanes(info)                                 the set's lanes a stem may come back to: [{name, title}], its length and rate
    split_printed(body, n)                      «printed» sent at the body's start (printed_bytes=N), the stem after it: (text, stem)
    remember(d, mix, project)                   what a project exported with the DAW's mix printed into each lane, kept in the set's folder
    exported(d, info, lane, export)             that record's print of a lane (the newest when none is named): (its snapshot, the record), or (None, None)
    exports(d, info)                            the records kept, the newest first, for the lane menu's pick, and how many older ones are gone
    version(d, info, lane, filename, body, origin, printed, from_export, export)   the file as a version of `lane`: the branch's manifest
    snapshot(strip)                             what of a lane's ruach.mix/1 value a project prints: {} when nothing
    printed_of(text)                            the «printed» a host sends (JSON text or a dict), checked: its snapshot; ValueError in words
    unprinted(mix, info, versions)              the mix as each lane hears the version it plays: the same object when none carries a print
"""
import json
import math
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

import numpy as np
import soundfile as sf
import failwords

TOL_S = 0.05                                             # daw.set_info's own rule for a version
OFF = ("a stem back from another DAW as a version of its lane is 2.2.0's, experimental: the Studio takes it only with Engine → Defaults → "
       "«DAW: next features» on (beside Expert sampling); off, as in 2.1.0, no sound comes back from another DAW but as a lane of its own")
ORIGINS = {"reaper": "From REAPER", "bitwig": "From Bitwig", "file": "Returned"}
PRINTED = ("trim_db", "invert", "width", "chan", "offset_s", "muted", "edits", "autos")   # what daw_out prints of a lane (autos: its width line)
PRINTED_MAX = 65536                                      # characters of «printed»: 64 laid stretches and hundreds of silences fit many times over
EPS = 5e-4                                               # the page rounds times to the millisecond: equal within half of one
PRINTS = "daw-printed.json"                              # in a set's folder: what the projects exported from it printed, lane by lane, the newest first
PRINTS_KEEP = 8


def clock(s):
    s = max(0.0, float(s))
    return f"{int(s // 60)}:{s % 60:06.3f}"


def lanes(info):
    """The lanes of a set (daw.set_info's strips, the rest never: it is what the set's parts leave of the source) a stem may come back to."""
    return {"set": info["set"], "seconds": info["seconds"], "rate": info["rate"],
            "lanes": [{"name": s["name"], "title": s.get("title") or s["name"], "added": bool(s.get("added"))} for s in info["strips"]]}


def lane_of(info, lane):
    """The strip `lane` names: its name, else its title (a host's track keeps the title), case and spaces aside; ValueError naming the lanes."""
    want = str(lane or "").strip()
    for s in info["strips"]:
        if s["name"] == want:
            return s
    low = " ".join(want.lower().replace("_", " ").split())
    for s in info["strips"]:
        if " ".join(str(s.get("title") or "").lower().replace("_", " ").split()) == low:
            return s
    names = ", ".join(s["name"] for s in info["strips"]) or "none"
    raise ValueError(f"no lane «{want}» in this set (its lanes: {names})")


def _rate_said(got, rate):
    return f"the stem is at {got} Hz, the lane at {rate} Hz: render it at {rate} Hz (a version is never resampled)"


def _length_said(got_s, seconds):
    return (f"the stem is {clock(got_s)} long, the lane {clock(seconds)}: a version is the lane's length within {TOL_S:g} s "
            f"(render from 0:00.000 to {clock(seconds)}, the song's start to its end)")


def _read(body, tmp, rate=None, seconds=None):
    """The file as float frames at its own rate: [frames, channels], rate. upload_guard's gate first (the formats it lets in, by their bytes);
    its decode counts the file's rate and length without holding them, so a file of another rate or length is refused there, before its float
    frames are made (the skeptic, 03.12.2026: half an hour of silence cost 693 MB to be told it was too long)."""
    import upload_guard
    head = upload_guard.inspect(body)
    kept, got = upload_guard.keep(body, tmp, "source", head)
    got = got or {}
    if rate and got.get("rate") and int(got["rate"]) != int(rate):
        raise ValueError(_rate_said(int(got["rate"]), int(rate)))
    if seconds is not None and isinstance(got.get("seconds"), (int, float)) and abs(float(got["seconds"]) - float(seconds)) >= TOL_S + 0.002:
        raise ValueError(_length_said(float(got["seconds"]), float(seconds)))   # (its seconds rounded to the millisecond: the edge is read below)
    wav = Path(tmp) / "back.wav"
    down = ["-ac", "2"] if int(got.get("channels") or 2) > 2 else []   # more than two sides mixed down, as an audio lane's are
    p = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(kept)] + down + ["-c:a", "pcm_f32le", str(wav)],   # its own rate: never resampled
                       capture_output=True, text=True, timeout=600, encoding="utf-8", errors="replace")
    if p.returncode != 0:
        raise ValueError("ffmpeg could not read it: " + failwords.cause(p.stderr, "?", code=p.returncode))
    x, rate = sf.read(str(wav), dtype="float32", always_2d=True)
    return x, rate


# ---- what a project printed into a lane, and the mix that does not play it twice

def snapshot(st):
    """What of a lane's ruach.mix/1 value (as the page's value() writes it) a project prints into the lane's audio: {} when nothing."""
    st = st if isinstance(st, dict) else {}
    out = {}
    if st.get("trim_db") and float(st["trim_db"]) != 0.0:
        out["trim_db"] = st["trim_db"]
    if st.get("invert") is True:
        out["invert"] = True
    if st.get("width") is not None and float(st["width"]) != 1.0:
        out["width"] = st["width"]
    if st.get("chan") not in (None, "", "st"):
        out["chan"] = st["chan"]
    if st.get("offset_s") and float(st["offset_s"]) != 0.0:
        out["offset_s"] = st["offset_s"]
    for k in ("muted", "edits"):
        if st.get(k):
            out[k] = st[k]
    w = (st.get("autos") or {}).get("width") if isinstance(st.get("autos"), dict) else None
    if w:
        out["autos"] = {"width": w}
    return out


def _finite(v, what):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(float(v)):
        raise ValueError(f"«printed» {what}: a number, got {v!r}")
    return v


def printed_of(text):
    """The «printed» a host sends with a stem (the project's notes' line after «Ruach printed LANE: », or a dict), checked: its snapshot ({} for
    nothing printed), None when none was sent; ValueError in words."""
    if text is None or text == "":
        return None
    if isinstance(text, dict):
        p = text
    else:
        text = str(text)
        if len(text) > PRINTED_MAX:
            raise ValueError(f"«printed» is {len(text)} characters, more than {PRINTED_MAX}: send the project's own line")
        try:
            p = json.loads(text)
        except ValueError:
            raise ValueError("«printed» is not JSON: it is what follows «Ruach printed LANE: » in the project's notes, from its «{» to its «}»")
    if not isinstance(p, dict):
        raise ValueError("«printed» is {…}: the lane's settings the project printed")
    extra = sorted(set(p) - set(PRINTED))
    if extra:
        raise ValueError(f"«printed» names what a project does not print into a lane: {', '.join(extra)}")
    if "trim_db" in p:
        _finite(p["trim_db"], "trim_db")
    if "invert" in p and not isinstance(p["invert"], bool):
        raise ValueError("«printed» invert: true or false")
    if "width" in p:
        _finite(p["width"], "width")
    if "offset_s" in p:
        _finite(p["offset_s"], "offset_s")
    if "chan" in p and p["chan"] not in ("st", "l", "r", "m"):
        raise ValueError("«printed» chan: st, l, r or m")
    for k in ("muted", "edits"):
        if k in p and not isinstance(p[k], list):
            raise ValueError(f"«printed» {k}: a list")
    for r in p.get("muted") or []:
        if not isinstance(r, list) or not 2 <= len(r) <= 4:
            raise ValueError("«printed» muted: [start, end] or [start, end, fall, rise] each")
        [_finite(v, "muted") for v in r]
    for e in p.get("edits") or []:
        if not isinstance(e, dict) or e.get("op") not in ("move", "copy") or set(e) - {"op", "a", "b", "to", "path"}:
            raise ValueError("«printed» edits: {op: move or copy, a, b, to, path} each")
        [_finite(e.get(k), "edits " + k) for k in ("a", "b", "to")]
        if "path" in e and not isinstance(e["path"], str):
            raise ValueError("«printed» edits path: a path")
    if "autos" in p:
        if not isinstance(p["autos"], dict) or set(p["autos"]) - {"width"} or not isinstance(p["autos"].get("width", []), list):
            raise ValueError("«printed» autos: {width: [[t, width], …]} only (what a project prints of a lane's lines)")
        for q in p["autos"].get("width") or []:
            if not isinstance(q, list) or len(q) < 2:
                raise ValueError("«printed» autos width: [t, width] points")
            _finite(q[0], "autos width"), _finite(q[1], "autos width")
    return snapshot(p)


def split_printed(body, n):
    """«printed» sent in the body, not the address (the skeptic, 03.12.2026: the engine's HTTP server takes an address of 8 KB at most and answers
    a longer one 414 with no words, and a lane with its silences and stretches prints more): printed_bytes=N names its first N bytes, UTF-8 JSON,
    the stem after them. (its text, the stem's bytes); ValueError in words."""
    try:
        n = int(str(n).strip())
    except (TypeError, ValueError):
        raise ValueError("printed_bytes: the number of bytes of «printed» at the body's start")
    if not 0 < n <= 4 * PRINTED_MAX or n >= len(body or b""):
        raise ValueError(f"printed_bytes {n}: «printed» takes 1 to {4 * PRINTED_MAX} bytes at the body's start, the stem after them")
    try:
        text = bytes(body[:n]).decode("utf-8")
    except UnicodeDecodeError:
        raise ValueError("«printed» at the body's start is not UTF-8 text: send the project's line as it stands")
    return text, body[n:]


def remember(d, mix, project):
    """What a project exported with the DAW's mix printed into each lane (rpp's and dawproject's info["mix"]["printed"]), kept in its set's folder
    (PRINTS, the newest first, PRINTS_KEEP of them) for the lane menu's «Bring a stem back…»: the page has the stem, never the project it was
    rendered from, and a lane's settings now may not be what that project printed (the skeptic, 03.12.2026). None, or the words of what failed."""
    if not isinstance(mix, dict) or not isinstance(mix.get("printed"), dict) or not mix.get("set"):
        return None
    p = Path(d) / str(mix["set"]) / PRINTS
    try:
        old = json.loads(Path(p).read_text(encoding="utf-8")).get("exports") if p.is_file() else []
    except (OSError, ValueError, AttributeError):
        old = []                                          # a record that does not read is replaced by this one
    try:
        gone = int(json.loads(Path(p).read_text(encoding="utf-8")).get("dropped") or 0) if p.is_file() else 0
    except (OSError, ValueError, AttributeError, TypeError):
        gone = 0
    old = [r for r in old or [] if isinstance(r, dict)]
    # G1-1 (2.1.0's soak leftover: «daw-printed matching the newest export only»): each record named, so a stem rendered from an older export
    # takes that export's print (the lane menu's pick, ?export=ID), and the older ones past PRINTS_KEEP counted, so the menu says they are gone
    rid, k, ids = time.strftime("%Y%m%d-%H%M%S"), 2, {str(r.get("id") or r.get("made") or "") for r in old}
    base = rid
    while rid in ids:
        rid, k = f"{base}-{k}", k + 1
    rec = {"id": rid, "made": time.strftime("%Y-%m-%d %H:%M:%S"), "project": str(project or ""), "lanes": mix["printed"]}
    try:
        part = p.with_name(p.name + ".part")
        kept = [rec] + old[:PRINTS_KEEP - 1]
        Path(part).write_text(json.dumps({"exports": kept, "dropped": gone + max(0, len(old) - (PRINTS_KEEP - 1))}, ensure_ascii=False, indent=1), encoding="utf-8")
        part.replace(p)
    except OSError as e:
        return f"what each lane printed was not kept for «Bring a stem back…» ({e.strerror or e}): a stem sent back from the Studio's DAW will not know it"
    return None


def _records(d, info):
    """the records kept for set `info` (remember), the newest first, and how many older ones are gone"""
    p = Path(d) / str(info["set"]) / PRINTS
    try:
        j = json.loads(Path(p).read_text(encoding="utf-8")) if p.is_file() else {}
        recs, gone = j.get("exports") or [], int(j.get("dropped") or 0)
    except (OSError, ValueError, AttributeError, TypeError):
        recs, gone = [], 0
    return [r for r in recs if isinstance(r, dict) and isinstance(r.get("lanes"), dict)], gone


def rec_id(rec):
    """a record's name: its id, or its time for a record kept before records were named"""
    return str(rec.get("id") or rec.get("made") or "")


def exported(d, info, lane, export=None):
    """A record of a project exported from set `info` with the DAW's mix (remember), the newest unless `export` names one (rec_id): (what it
    printed into `lane`, checked, {} for nothing; the record), or (None, None) when none is kept; ValueError in words when the one named is gone."""
    recs, gone = _records(d, info)
    if export:
        rec = next((r for r in recs if rec_id(r) == str(export)), None)
        if rec is None:
            raise ValueError(f"the export «{export}» is no longer on record here: the set keeps what its newest {PRINTS_KEEP} exports printed"
                             + (f" ({gone} older gone)" if gone else "") + "; pick one of those, or bring back a stem of the bare lane")
    else:
        rec = recs[0] if recs else None
    if rec is None:
        return None, None
    return printed_of(rec["lanes"].get(lane) or {}), rec


def exports(d, info):
    """GET /daw/exports: the records kept for set `info`, the newest first ({id, made, project, lanes: the lanes it printed something into}),
    PRINTS_KEEP, and how many older exports are gone, in words too (the lane menu shows them and says the limit)."""
    recs, gone = _records(d, info)
    out = [{"id": rec_id(r), "made": str(r.get("made") or ""), "project": str(r.get("project") or ""),
            "lanes": sorted(k for k, v in r["lanes"].items() if isinstance(v, dict) and v)} for r in recs[:PRINTS_KEEP]]
    said = (f"{gone} older export{'s are' if gone != 1 else ' is'} no longer on record: the set keeps what its newest {PRINTS_KEEP} exports printed"
            if gone else "")
    return {"set": info["set"], "exports": out, "keep": PRINTS_KEEP, "dropped": gone, "said": said}


def said_of(p):
    """The words for what a version carries ([] for nothing)."""
    if not p:
        return []
    out = []
    if p.get("trim_db"):
        out.append(f"trim {float(p['trim_db']):+g} dB")
    if p.get("invert"):
        out.append("polarity")
    if "width" in p or (p.get("autos") or {}).get("width"):
        out.append("width" + (f" {float(p['width']):g}" if "width" in p else "") + (" (drawn)" if (p.get("autos") or {}).get("width") else ""))
    if p.get("chan"):
        out.append({"l": "left side", "r": "right side", "m": "both sides summed"}.get(p["chan"], p["chan"]))
    if p.get("offset_s"):
        out.append(f"shift {float(p['offset_s']):+g} s")
    if p.get("muted"):
        out.append(f"{len(p['muted'])} silence{'s' if len(p['muted']) != 1 else ''}")
    if p.get("edits"):
        out.append(f"{len(p['edits'])} laid stretch{'es' if len(p['edits']) != 1 else ''}")
    return out


def _same(a, b):
    """Equal as the page writes them: numbers within half a millisecond, the rest exactly."""
    if isinstance(a, bool) or isinstance(b, bool):
        return a is b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(float(a) - float(b)) <= EPS
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_same(x, y) for x, y in zip(a, b))
    if isinstance(a, dict) and isinstance(b, dict):
        return set(a) == set(b) and all(_same(a[k], b[k]) for k in a)
    return a == b


def _num(st, k, rest):
    v = st.get(k)
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else rest


def less_printed(cur, pr):
    """A lane's ruach.mix/1 value as the version that carries `pr` hears it: the printed settings set aside, what changed since kept (the trim
    and the shift by their difference, the polarity when it changed, the width by its ratio, the silences and stretches drawn since, the channel
    when it changed), within the ranges daw_mix takes; everything else (fader, pan, mute, solo, devices, sends, the fader's line) untouched."""
    cur = cur if isinstance(cur, dict) else {}
    o = {k: v for k, v in cur.items() if k not in PRINTED}
    t = _num(cur, "trim_db", 0.0) - _num(pr, "trim_db", 0.0)
    if abs(t) > 1e-9:
        o["trim_db"] = round(max(-24.0, min(24.0, t)), 4)
    if bool(cur.get("invert")) != bool(pr.get("invert")):
        o["invert"] = True
    c = cur.get("chan") or "st"
    if c != (pr.get("chan") or "st") and c != "st":
        o["chan"] = c                                     # a channel chosen since: on what was printed (what it left is gone)
    sh = _num(cur, "offset_s", 0.0) - _num(pr, "offset_s", 0.0)
    if abs(sh) > 1e-9:
        o["offset_s"] = round(max(-30.0, min(30.0, sh)), 6)
    for k in ("muted", "edits"):
        new = [x for x in cur.get(k) or [] if not any(_same(x, y) for y in pr.get(k) or [])]
        if new:
            o[k] = new
    autos = {k: v for k, v in (cur.get("autos") or {}).items()} if isinstance(cur.get("autos"), dict) else {}
    wl, wp = autos.pop("width", None) or [], (pr.get("autos") or {}).get("width") or []
    w, w0 = _num(cur, "width", 1.0), _num(pr, "width", 1.0)
    if wl or wp:                                          # a line rules the width (the knob waits under it)
        if not _same(wl, wp):                             # drawn or changed since: played as it stands
            if wl:
                autos["width"] = wl
            if abs(w - 1.0) > 1e-9:
                o["width"] = w
    else:
        r = w / w0 if w0 > 0 else 1.0                     # the knob by its ratio; a mono print keeps no side to widen
        if abs(r - 1.0) > 1e-9:
            o["width"] = round(max(0.0, min(2.0, r)), 6)
    if autos:
        o["autos"] = autos
    return o


def unprinted(mix, info, versions):
    """The ruach.mix/1 value `mix` as each lane of set `info` (daw.set_info) hears the version it plays ({lane: path}, the lane's own stem when
    none): a version that carries a print (its «printed») hears its lane's settings less it. The same object when no version played carries one,
    so every mix of before is read byte for byte as it was."""
    if not isinstance(mix, dict) or not isinstance(mix.get("strips"), dict) and mix.get("strips") is not None:
        return mix
    picked, prints = versions if isinstance(versions, dict) else {}, {}
    for s in info.get("strips") or []:
        path = str(picked.get(s["name"]) or s["path"])
        v = next((v for v in s.get("versions") or [] if v.get("path") == path), None)
        if v is not None and isinstance(v.get("printed"), dict) and v["printed"]:
            prints[s["name"]] = v["printed"]
    if not prints:
        return mix
    strips = dict(mix.get("strips") or {})
    for n, pr in prints.items():
        lp = less_printed(strips.get(n), pr)
        if lp:
            strips[n] = lp
        else:
            strips.pop(n, None)
    return dict(mix, strips=strips)


def version(d, info, lane, filename, body, origin="file", printed=None, from_export=False, export=None):
    """`body` (a sound file) as a version of lane `lane` of the set `info` (daw.set_info) of take folder `d`, refused in words unless it is the
    lane's length within TOL_S and at its rate. `printed`: what the project it was rendered from printed into the lane (printed_of), kept on the
    version; from_export: what the newest project exported from the set with the DAW's mix printed into it (exported), the lane menu's, or
    the one `export` names (G1-1: a stem rendered from an older export). The branch's manifest."""
    d = Path(d)
    s = lane_of(info, lane)
    if not body:
        raise ValueError("send the stem as the body")
    rec = None
    if from_export:
        pr, rec = exported(d, info, s["name"], export)
    else:
        pr = printed_of(printed)
    rate, seconds = int(info["rate"]), float(info["seconds"])
    try:                                                 # the source's own frames (set_info's seconds are rounded to the millisecond)
        frames = int(sf.info(str(d / info["source"])).frames)
    except (OSError, RuntimeError, KeyError, TypeError):
        frames = int(round(seconds * rate))
    with tempfile.TemporaryDirectory(prefix="return-") as tmp:
        x, got_rate = _read(body, tmp, rate, seconds)
    if got_rate != rate:
        raise ValueError(_rate_said(got_rate, rate))
    got_s = len(x) / rate
    if abs(got_s - seconds) >= TOL_S:
        raise ValueError(_length_said(got_s, seconds))
    if not len(x):
        raise ValueError("the file holds no sound")
    x = np.repeat(x[:, :1], 2, axis=1) if x.shape[1] == 1 else x[:, :2]
    off = (len(x) - frames) / rate
    x = np.pad(x, ((0, max(0, frames - len(x))), (0, 0)))[:frames]
    if not np.all(np.isfinite(x)):
        raise ValueError("the stem holds samples that are not numbers (NaN or infinite): render it again")
    peak = float(np.max(np.abs(x))) if x.size else 0.0
    hot = peak > 1.0                                     # over full scale: kept in floating point, nothing clipped
    origin = origin if origin in ORIGINS else "file"
    stem = Path(str(filename or "stem")).stem.strip()[:80] or "stem"
    label = f"{ORIGINS[origin]} · {stem}"
    oid, k = "return-" + time.strftime("%Y%m%d-%H%M%S"), 2
    while (d / "derived" / oid).exists() or (d / "derived" / (oid + ".part")).exists():
        oid, k = oid.split("~")[0] + f"~{k}", k + 1
    tmpd = d / "derived" / (oid + ".part")
    tmpd.mkdir(parents=True)
    said = []
    if hot:
        said.append(f"it peaks at {20 * math.log10(peak):+.1f} dBFS, over full scale: kept in floating point (32-bit WAV), nothing clipped; "
                    "the lane's trim or fader takes it down")
    if pr:
        said.append("it carries what the project" + (f" exported on {rec['made'][:16]}" if rec else "") + " printed into the lane (" +
                    ", ".join(said_of(pr)) + "): set aside while this version plays, so nothing is heard twice; the lane's other versions hear them")
    elif from_export and rec is None:
        said.append("no project exported from this set with the DAW's mix is on record here, so nothing is set aside: it plays with the lane's "
                    "settings as they stand")
    try:
        fname = s["name"] + (".wav" if hot else ".flac")
        if hot:
            sf.write(str(tmpd / fname), x, rate, subtype="FLOAT")
        else:
            sf.write(str(tmpd / fname), x, rate, subtype="PCM_24")
        man = {"id": oid, "kind": "return", "parent": d.name, "source": s["path"], "label": label, "lane": s["name"], "set": info["set"],
               "returned": {"from": origin, "file": Path(str(filename or "stem")).name[:200], "seconds": round(got_s, 4), "off_s": round(off, 4)},
               "files": [{"file": fname, "path": f"derived/{oid}/{fname}", "kind": "audio", "name": label, "source": s["path"],
                          "seconds": round(frames / rate, 2)}],
               "created": time.strftime("%Y-%m-%d %H:%M")}
        if hot:
            man["returned"]["peak_dbfs"] = round(20 * math.log10(peak), 2)
        if pr is not None:
            man["printed"] = pr                          # {}: sent, and nothing was printed into it
        if rec:
            man["printed_from"] = {"export": rec.get("made"), "project": rec.get("project"), "id": rec_id(rec)}
        elif from_export:
            man["printed_from"] = {"export": None}       # asked for the export's print, none on record: the page says so
        if said:
            man["said"] = said
        Path(tmpd / "manifest.json").write_text(json.dumps(man, ensure_ascii=False, indent=2), encoding="utf-8")
        tmpd.rename(d / "derived" / oid)
    except Exception:
        shutil.rmtree(tmpd, ignore_errors=True)
        raise
    return man
