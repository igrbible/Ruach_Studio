"""HERESY 1470 · the Refiner's DAW, its lab half (Viktor 15.10.2026: «нужно начать интеграцию Plenio's DAW. Даже то же самое
сведение… в DAW можно регулировать кучу всего по стемам, резать их, понижать/повышать»; «нужна опция для двух версий стемов, и при
сведении нужна прослушка в общей компоновке в вкл/выкл версий стемов, чтобы собрать идеал из того, что получили»).

A set of stems as the DAW's strips: its parts (a set's instrumental gives way to the drums, bass… made of it; its whole voice to
the lead and the backing), and **rest**, what the source holds beyond their sum (Plenio's residual: a neutral mix is the source
again, so a separation's misses are heard only where the mix is changed). Each strip may play a **version** of its stem: the
first file of a branch made from that stem, of the same length (a cleaned voice…). The mix itself is Plenio's stem mixer
(plenio_core, Apache-2.0: gain, mute, solo, compression, muted ranges, reverb and delay sends), rendered in daw_job.py.
"""
import io
import json
import os
import re
import time
from pathlib import Path

import numpy as np
import soundfile as sf

import failwords
import stem_engines
import take_audio
import lineage                                     # HERESY 3456: bad_take

PARTS = {"instrumental": ("drums", "bass", "other", "guitar", "piano", "winds"), "vocals": ("lead_vocal", "backing_vocals")}
KIT = ("kick", "snare", "toms", "hihat", "ride", "crash")   # HERESY 3085: the drum kit's pieces beside the whole drums: these wait while the drums play
# HERESY 3097 (Viktor 28.11.2026, «и да, и нет»): beside the whole drums the kit's pieces are lanes of their own, muted wherever a mix says nothing
# of them (the whole drums play, nothing doubles); unmuting one is the user's choice. They are no part of the rest: the whole drums are taken from
# the source already, so a neutral mix is the source again with them or without them.
REST = "rest"
SOURCE = "source"                                    # HERESY 1755: what the set was split from, the DAW's reference
MAX_CHUNK = 30.0


def _inside(d, rel):
    p = (Path(d) / rel).resolve()
    if Path(d).resolve() not in p.parents:
        raise ValueError(f"{rel} is not inside the take")
    return p


def split_label(man):
    """HERESY 3116: a set of stems in words, its mode and engines, and its source when that is not the take itself."""
    src = man.get("source") or "the take"
    if man.get("mode") == "own":                       # HERESY 3576: stems split elsewhere and brought by the user
        return "your own stems"
    return stem_engines.label(man.get("mode"), man.get("engines")) + ("" if src == "the take" else " \u00b7 " + Path(src).name)


def other_splits(d, rel_set, seconds, rate):
    """HERESY 3116 (DAW Ф1 · 03, Viktor 28.11.2026: «Сепаратор наш не всегда хорошо стемит»): the take's other sets of stems, each stem of the take's
    length and rate a version of the lane of the same name in this one ({name: [version]}), so a voice of another engine is heard, compared and comped
    on the same lane; and the sets themselves ([{set, label}]). A stem of a name this set has not (the kit beside a set without it) is no lane here."""
    root = Path(d).resolve()
    by_name, sets = {}, []
    for mp in sorted(root.glob("derived/stems-*/manifest.json")):
        od = mp.parent
        orel = od.relative_to(root).as_posix()
        if orel == rel_set or od.name.endswith(".part"):
            continue
        try:
            man = json.loads(Path(mp).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if man.get("kind") != "stems":
            continue
        lab = split_label(man)
        sets.append({"set": orel, "label": lab, "created": man.get("created", "")})
        for f in man.get("files", []):
            p = od / str(f.get("file", ""))
            try:
                fi = sf.info(str(p))
            except (OSError, RuntimeError, ValueError):
                continue
            if abs(fi.frames / fi.samplerate - seconds) < 0.05 and fi.samplerate == rate:
                by_name.setdefault(f.get("name"), []).append({"id": "split:" + orel, "label": "\u2194 " + lab, "path": f"{orel}/{f['file']}",
                                                               "created": man.get("created", ""), "split": orel})
    return by_name, sets


def set_info(d, rel, derived):
    """The DAW's strips of the set at `rel` (derived/stems-…) of take folder `d`; `derived`: the take's branch manifests."""
    sd = _inside(d, rel)
    man = json.loads(Path(sd / "manifest.json").read_text(encoding="utf-8"))
    if man.get("kind") != "stems":
        raise ValueError(f"{rel} is not a set of stems")
    files = [f for f in man.get("files", []) if (sd / f["file"]).is_file()]
    names = [f["name"] for f in files]
    parts = [f for f in files if not any(n in names for n in PARTS.get(f["name"], ()))]
    src = man.get("source") or "the take"
    if src == "the take":
        source = take_audio.need(d).name                 # HERESY 3571
    else:
        source = src
        _inside(d, source)
    info = sf.info(str(Path(d) / source))
    seconds = info.frames / info.samplerate
    rel_set = sd.relative_to(Path(d).resolve()).as_posix()
    others, splits = other_splits(d, rel_set, seconds, info.samplerate)   # HERESY 3116: another split's stems, versions of these lanes
    strips = []
    for f in parts:
        own = f"{rel_set}/{f['file']}"
        versions = [{"id": "", "label": "as split", "path": own}] + others.get(f["name"], [])
        known, taken, grew = {v["path"] for v in versions}, set(), True   # 3116: a branch made from another split's stem is its version too
        while grew:                                  # HERESY 1553: a version of a version is a version of the stem
            grew = False
            for m in derived:
                if not m.get("files") or m.get("id") in taken:
                    continue
                if inner(m):                                   # HERESY 3122: a link inside an insert's chain, not a version of its own
                    taken.add(m.get("id"))
                    continue
                mine = [x for x in m["files"] if x.get("source") in known]   # a branch's file that names this stem (or a version of it)
                if not mine and str(m.get("source", "")) not in known:
                    continue
                first = mine[0] if mine else m["files"][0]
                path = first.get("path") or f"derived/{m['id']}/{first['file']}"
                taken.add(m.get("id"))
                try:
                    fi = sf.info(str(_inside(d, path)))
                except (OSError, RuntimeError, ValueError):
                    continue
                if abs(fi.frames / fi.samplerate - seconds) < 0.05 and fi.samplerate == info.samplerate:
                    versions.append(printed_of(m, insert_of(m, {"id": m["id"], "label": version_word(m, first, bool(mine)), "path": path,
                                                             "created": m.get("created", "")})))
                    known.add(path)
                    grew = True
        versions[1:] = sorted(versions[1:], key=lambda v: v.get("created", ""))
        strips.append({"name": f["name"], "title": f.get("title") or f["name"].replace("_", " ").capitalize(), "path": own, "versions": versions})
        if f.get("family"):                            # HERESY 3118: a MIDI part's family, the orchestra's offer for it
            strips[-1]["family"] = f["family"]
        if f["name"] in KIT and "drums" in names:      # HERESY 3097: a piece of the kit beside the whole drums waits, muted
            strips[-1]["kit"] = True
    strips += added_strips(d, derived, seconds, info.samplerate, {s["name"] for s in strips})
    # HERESY 3116: the rest is this set's: the source less ITS parts as split, whichever version a lane plays; «rest_of» says whose, «splits» the others
    out = {"set": rel_set, "mode": man.get("mode"), "source": source, "seconds": round(seconds, 3), "rate": info.samplerate,
           "channels": info.channels, "strips": strips, "rest": REST, "rest_of": split_label(man), "splits": splits}
    if man.get("mode") == "project":                   # HERESY 3123: a DAW project's set holds no stem and has no rest; its tempo, meter and length
        import daw_project
        out.update(rest=None, rest_of="", project=daw_project.of(d) or {})
    return out


KIND_WORDS = {"gate": "Digital Gateway", "debuzz": "Debuzz", "upscale": "Upscale", "remaster": "Remaster"}


def version_word(m, f, mine):
    """HERESY 3573 (A-100: a version made by the gateway was named «gate», the lab's own word for its kind): a version as a person reads it: the file's own
    name where it names this stem, a step's label, else the step's name with what the file says of it («Digital Gateway \u00b7 tape 4 dB»)."""
    said, what = str(f.get("name") or ""), KIND_WORDS.get(m.get("kind"))
    if what:
        more = said if m.get("kind") == "gate" else str(m.get("mode") or "") if m.get("kind") == "upscale" else f"{round(float(m['strength']) * 100)} %" if m.get("strength") else ""
        return what + (" \u00b7 " + more if more else "")
    return (said if mine else "") or str(m.get("label") or m.get("kind") or m.get("id") or "")


def inner(m):
    """HERESY 3122 (DAW Ф1 · 05): a branch made by a link of an insert's chain that is not its last: in the tree, never a version of a lane."""
    ins = m.get("insert")
    return isinstance(ins, dict) and not ins.get("final")


def insert_of(m, v):
    """HERESY 3122: a version rendered by an insert's chain named by its chain («INS · Dirty guitar», or its links), and what it was made from, so a
    render of the lane's chain is made again from the same version, never from itself."""
    ins = m.get("insert")
    if not isinstance(ins, dict) or not ins.get("final"):
        return v
    links = [str(x) for x in ins.get("links") or []][:12]
    return dict(v, label="INS \u00b7 " + (str(ins.get("label") or "") or " \u2192 ".join(links) or v["label"]),
                insert={"from": str(ins.get("from") or ""), "label": str(ins.get("label") or ""), "links": links, "id": str(ins.get("id") or "")})


def printed_of(m, v):
    """DAW Ф5 · 07 (the skeptic's round trip, 02.12.2026): a stem come back from a host carries what the project the Studio sent out printed into its
    lane (daw_return.version's «printed»): said on the version, so whatever plays it sets those settings aside (daw_return.unprinted)."""
    pr = m.get("printed")
    return dict(v, printed=pr) if isinstance(pr, dict) and pr else v


def in_rest(s):
    """HERESY 3097: whether a strip is taken from the source to make the rest: a part of the set, not a lane a step added (1929) nor a piece of
    the kit beside the whole drums (the drums hold it already)."""
    return not s.get("added") and not s.get("kit")


def waiting(info):
    """HERESY 3097: the strips muted wherever a mix says nothing of them: the kit's pieces beside the whole drums."""
    return [s["name"] for s in info["strips"] if s.get("kit")]


def kit_waits(info, mix):
    """HERESY 3097: ``mix`` (ruach.mix/1 or plenio.stem_mix/1) with each waiting strip muted where it does not say its mute; a copy, the
    value given untouched. A piece the user unmuted says mute: false and plays."""
    names = waiting(info)
    if not names or not isinstance(mix, dict) or not isinstance(mix.get("strips", {}), dict):
        return mix
    out = dict(mix)
    strips = dict(mix.get("strips") or {})
    for n in names:
        s = strips.get(n)
        if s is None:
            strips[n] = {"mute": True}
        elif isinstance(s, dict) and "mute" not in s:
            strips[n] = dict(s, mute=True)
    out["strips"] = strips
    return out


def added_strips(d, derived, seconds, rate, taken):
    """HERESY 1929: the strips a step adds (a file that says "track", of the take's length): one a track, its first file its own, a later
    one its version; a name the set already has is left out."""
    out = {}
    for m in sorted(derived, key=lambda m: m.get("created", "")):
        for f in m.get("files") or []:
            tr = str(f.get("track") or "")
            if not tr or tr in taken:
                continue
            path = f.get("path") or f"derived/{m.get('id')}/{f.get('file')}"
            try:
                fi = sf.info(str(_inside(d, path)))
            except (OSError, RuntimeError, ValueError):
                continue
            if abs(fi.frames / fi.samplerate - seconds) >= 0.05 or fi.samplerate != rate:
                continue
            v = {"id": m.get("id", ""), "label": f.get("name") or m.get("label") or tr, "path": path, "created": m.get("created", "")}
            if f.get("note_lane"):                     # DAW Ф3 · 08: a note lane's version, its notes beside it (note_lanes.py)
                v["note"] = True
            if tr in out:
                out[tr]["versions"].append(v)
            else:
                out[tr] = {"name": tr, "title": f.get("title") or tr.replace("_", " ").capitalize(), "path": path, "added": True,
                           "versions": [dict(v, id="")]}
                if f.get("family"):                    # HERESY 3118: a MIDI part's family, the orchestra's offer for it
                    out[tr]["family"] = f["family"]
                if f.get("note_lane"):                 # DAW Ф3 · 08: the page offers its note editor on it
                    out[tr]["note_lane"] = True
    for lane in out.values():                          # HERESY 3118: a branch made from a lane's file (the orchestra's) is its version too
        known, grew = {v["path"] for v in lane["versions"]}, True
        while grew:
            grew = False
            for m in sorted(derived, key=lambda m: m.get("created", "")):
                if inner(m):                           # HERESY 3122: a link inside an insert's chain
                    continue
                sound = [f for f in m.get("files") or [] if not f.get("track") and f.get("kind") not in ("text", "image", "midi")]
                for f in m.get("files") or []:
                    path = f.get("path") or f"derived/{m.get('id')}/{f.get('file')}"
                    # HERESY 3122: a step or the gateway run on the lane's file (the console's one-step insert) names it as the branch's source, as a stem's do
                    src = f.get("source") or (str(m.get("source") or "") if m.get("kind") in ("plugin", "gate") and sound and f is sound[0] else "")
                    if f.get("track") or src not in known or path in known:
                        continue
                    try:
                        fi = sf.info(str(_inside(d, path)))
                    except (OSError, RuntimeError, ValueError):
                        continue
                    if abs(fi.frames / fi.samplerate - seconds) < 0.05 and fi.samplerate == rate:
                        lane["versions"].append(insert_of(m, {"id": m.get("id", ""), "label": version_word(m, f, True),
                                                              "path": path, "created": m.get("created", "")}))
                        known.add(path)
                        grew = True
    return list(out.values())


def _slice(path, a, n, channels):
    with sf.SoundFile(str(path)) as f:
        f.seek(min(a, f.frames))
        x = f.read(n, dtype="float32", always_2d=True)
    if x.shape[1] != channels:
        x = np.repeat(x[:, :1], channels, axis=1) if x.shape[1] == 1 else x[:, :channels]
    return np.pad(x, ((0, n - len(x)), (0, 0)))


def chunk(d, info, strip, path, start, seconds):
    """A strip's stretch [start, start+seconds) as 16-bit FLAC bytes; `strip` rest: the source less the set's own parts; source
    (HERESY 1755): the source as it came, the reference."""
    rate, ch = info["rate"], info["channels"]
    seconds = max(0.05, min(MAX_CHUNK, float(seconds)))
    a, n = max(0, int(round(float(start) * rate))), int(round(seconds * rate))
    if strip == SOURCE:
        x = _slice(_inside(d, info["source"]), a, n, ch)
    elif strip == REST:
        x = _slice(_inside(d, info["source"]), a, n, ch).astype(np.float64)
        for s in info["strips"]:
            if in_rest(s):                            # HERESY 1929: an added strip is no part of the set; 3097: nor the kit beside the drums
                x -= _slice(_inside(d, s["path"]), a, n, ch)
    else:
        s = next((s for s in info["strips"] if s["name"] == strip), None)
        if not s or path not in [v["path"] for v in s["versions"]]:
            raise ValueError(f"{path} is not a version of {strip}")
        x = _slice(_inside(d, path), a, n, ch)
    buf = io.BytesIO()
    sf.write(buf, np.clip(x, -1.0, 1.0), rate, format="FLAC", subtype="PCM_16")
    return buf.getvalue()


def source_loudness(d, info):
    """HERESY 1755: the set's source as the page's loudness meter reads it (heresy-mixdsp.js): the K-weighted power of each 100 ms
    block, BS.1770 with Plenio's filters, the two sides summed (a mono source as the page plays it, on both); and its integrated
    loudness. The page gates the blocks of the stretch that has played as it gates the mix's, and plays the reference as loud."""
    from plenio_core.audio import loudness as pl
    x, rate = sf.read(str(_inside(d, info["source"])), dtype="float64", always_2d=True)
    x = x.T if x.shape[1] > 1 else np.repeat(x.T, 2, axis=0)
    p = pl._weighted_power(x[:2], rate, pl.no_cancel)
    k = round(0.1 * rate)
    z = p[: len(p) // k * k].reshape(-1, k).mean(axis=1)
    whole = pl.integrated_from_blocks(pl._block_powers(p, rate, pl.BLOCK_S, pl.STEP_S))
    # HERESY 2835: its loudest sample too, so the page raises it to the mix's loudness no further than its peak allows
    return {"block": 0.1, "rate": rate, "z": [float(f"{v:.5g}") for v in z], "integrated": round(whole, 2) if whole is not None else None,
            "peak": round(float(np.abs(x).max()), 5) if x.size else 0.0}


def file_peaks(d, rel, n=400):
    """HERESY 1487: any sound of the take's tree (rel inside the take's folder) as the loudest sample of each of n stretches, 0…1,
    three decimals, and its length in seconds."""
    n = max(50, min(4000, int(n)))
    with sf.SoundFile(str(_inside(d, rel))) as f:
        frames, rate = f.frames, f.samplerate
        step = max(1, frames // n)
        out = []
        block = step * 64
        for a in range(0, step * n, block):
            y = f.read(min(block, step * n - a), dtype="float32", always_2d=True)
            if not len(y):
                break
            m = np.abs(y).max(axis=1)
            k = len(m) // step
            out.extend(round(float(v), 3) for v in m[: k * step].reshape(k, step).max(axis=1))
    return out[:n] + [0.0] * (n - len(out[:n])), frames / rate


def peaks(d, info, strip, path, n=1200):
    """A strip's wave for the page: the loudest sample of each of n stretches (both channels), 0…1, three decimals; rest likewise."""
    n = max(100, min(4000, int(n)))
    rate, ch = info["rate"], info["channels"]
    frames = int(round(info["seconds"] * rate))
    step = max(1, frames // n)
    if strip != REST:
        s = next((s for s in info["strips"] if s["name"] == strip), None)
        if not s or path not in [v["path"] for v in s["versions"]]:
            raise ValueError(f"{path} is not a version of {strip}")
        files = [(_inside(d, path), 1.0)]
    else:
        files = [(_inside(d, info["source"]), 1.0)] + [(_inside(d, s["path"]), -1.0) for s in info["strips"] if in_rest(s)]   # 1929, 3097
    out = np.zeros(n)
    block = step * 64
    handles = [(sf.SoundFile(str(p)), k) for p, k in files]
    try:
        for a in range(0, step * n, block):
            m = min(block, step * n - a)
            x = np.zeros((m, ch))
            for f, k in handles:
                f.seek(min(a, f.frames))
                y = f.read(m, dtype="float32", always_2d=True)
                if y.shape[1] != ch:
                    y = np.repeat(y[:, :1], ch, axis=1) if y.shape[1] == 1 else y[:, :ch]
                x[: len(y)] += k * y
            v = np.abs(x).max(axis=1)
            i0 = a // step
            out[i0: i0 + m // step] = v[: (m // step) * step].reshape(-1, step).max(axis=1)
    finally:
        for f, _k in handles:
            f.close()
    return [round(float(v), 3) for v in np.clip(out, 0, 1)]


# HERESY 2315 (Viktor's plan of 08.11.2026, §2.4: «Эталон из любого дубля или чужой песни на равной громкости»): the reference from anywhere: a
# sound of this take's tree, another take, a song of your own (kept in user/references/ as FLAC, 48 kHz, two sides, by the first twelve hex
# of its bytes' SHA-256, its name and length beside it). Measured block by block as the source is (source_loudness), streamed in stretches
# at its own rate (the page's audio resamples), from the same second as the mix.
REF_ID = re.compile(r"[0-9a-f]{12}")
REF_EXT = (".wav", ".flac", ".mp3", ".m4a", ".ogg", ".aiff", ".aif", ".opus")
REF_MAX_S = 1200


def file_loudness(path):
    """source_loudness() for any sound file: the K-weighted power of each 100 ms block, both sides summed (a mono file on both), and its
    integrated loudness; its length."""
    from plenio_core.audio import loudness as pl
    x, rate = sf.read(str(path), dtype="float64", always_2d=True)
    x = x.T if x.shape[1] > 1 else np.repeat(x.T, 2, axis=0)
    p = pl._weighted_power(x[:2], rate, pl.no_cancel)
    k = round(0.1 * rate)
    z = p[: len(p) // k * k].reshape(-1, k).mean(axis=1)
    whole = pl.integrated_from_blocks(pl._block_powers(p, rate, pl.BLOCK_S, pl.STEP_S))
    return {"block": 0.1, "rate": rate, "seconds": round(x.shape[1] / rate, 3), "z": [float(f"{v:.5g}") for v in z],
            "integrated": round(whole, 2) if whole is not None else None, "peak": round(float(np.abs(x).max()), 5) if x.size else 0.0}   # HERESY 2835


def file_chunk(path, start, seconds):
    """A stretch [start, start+seconds) of any sound file as 16-bit FLAC at its own rate, two sides (a mono file on both); silence past its end."""
    seconds = max(0.05, min(MAX_CHUNK, float(seconds)))
    with sf.SoundFile(str(path)) as f:
        rate = f.samplerate
        a, n = max(0, int(round(float(start) * rate))), int(round(seconds * rate))
        if a < f.frames:
            f.seek(a)
            x = f.read(n, dtype="float32", always_2d=True)
        else:
            x = np.zeros((0, max(1, f.channels)), dtype="float32")
    x = np.repeat(x[:, :1], 2, axis=1) if x.shape[1] == 1 else x[:, :2]
    x = np.pad(x, ((0, n - len(x)), (0, 0)))
    buf = io.BytesIO()
    sf.write(buf, np.clip(x, -1.0, 1.0), rate, format="FLAC", subtype="PCM_16")
    return buf.getvalue()


def ref_path(outputs, refs_dir, spec):
    """The file a reference names: "take:NAME" (that take's own sound), "take:NAME:derived/…" (a file of its tree) or "own:ID" (a song of
    your own); never a file outside a take's folder or the references."""
    spec = str(spec or "")
    if spec.startswith("own:"):
        rid = spec[4:]
        if not REF_ID.fullmatch(rid):
            raise ValueError("own:ID, twelve hex digits")
        p = Path(refs_dir) / f"{rid}.flac"
        if not p.is_file():
            raise FileNotFoundError("no such reference of yours")
        return p
    if not spec.startswith("take:"):
        raise ValueError("a reference is take:NAME, take:NAME:PATH or own:ID")
    name, _, rel = spec[5:].partition(":")
    if lineage.bad_take(name):
        raise ValueError("bad take name")
    d = Path(outputs) / name
    if not (d / "meta.json").is_file():
        raise FileNotFoundError(f"no take {name}")
    if not rel:
        p = take_audio.of(d)
        if p is None:
            raise FileNotFoundError(f"{name} has no sound of its own")
        return p
    p = _inside(d, rel)
    if not p.is_file() or p.suffix.lower() not in REF_EXT:
        raise ValueError(f"{rel} is not a sound of {name}")
    return p


def refs_list(refs_dir):
    """Your references, the newest first: [{id, title, seconds, added, spec}]."""
    out = []
    for m in sorted(Path(refs_dir).glob("*.json")):
        try:
            j = json.loads(m.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if REF_ID.fullmatch(str(j.get("id", ""))) and (Path(refs_dir) / f"{j['id']}.flac").is_file():
            out.append({"id": j["id"], "title": str(j.get("title") or j["id"])[:200], "seconds": j.get("seconds"), "added": j.get("added", ""),
                        "spec": "own:" + j["id"]})
    return sorted(out, key=lambda r: r["added"], reverse=True)


def refs_add(refs_dir, filename, body, title=""):
    """A song of your own kept as a reference: FLAC, 48 kHz, two sides; the same bytes twice are one reference. Its entry."""
    import hashlib
    import subprocess
    import upload_guard
    head = upload_guard.inspect(body)                  # HERESY 2659: WAV, FLAC, OGG, MP3 or a phone's M4A, AAC, 3GP, AMR by its bytes, never by its name
    rid = hashlib.sha256(body).hexdigest()[:12]
    rd = Path(refs_dir)
    rd.mkdir(parents=True, exist_ok=True)
    out, meta = rd / f"{rid}.flac", rd / f"{rid}.json"
    if out.is_file() and meta.is_file():
        return next((r for r in refs_list(rd) if r["id"] == rid), {"id": rid, "spec": "own:" + rid})
    src, _ = upload_guard.keep(body, rd, f".{rid}.source", head)   # HERESY 2659: its body checked whole, under the Studio's own name
    part = rd / f".{rid}.part.flac"
    try:
        p = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-t", str(REF_MAX_S), "-ac", "2", "-ar", "48000", "-c:a", "flac",
                            "-sample_fmt", "s32", "-bits_per_raw_sample", "24", str(part)], capture_output=True, text=True, timeout=600, encoding="utf-8", errors="replace")
        if p.returncode != 0:
            raise ValueError("ffmpeg could not read it: " + failwords.cause(p.stderr, "?", code=p.returncode))
        secs = sf.info(str(part)).duration
        os.replace(part, out)
    finally:
        src.unlink(missing_ok=True)
        part.unlink(missing_ok=True)
    entry = {"id": rid, "title": (str(title or "").strip() or Path(str(filename)).stem)[:200], "file": Path(str(filename)).name[:200],
             "seconds": round(secs, 3), "added": time.strftime("%Y-%m-%d %H:%M:%S")}
    meta.write_text(json.dumps(entry, ensure_ascii=False), encoding="utf-8")
    return dict(entry, spec="own:" + rid)


def refs_delete(refs_dir, rid):
    """A reference of yours gone (its sound and its entry); the list after it."""
    if not REF_ID.fullmatch(str(rid or "")):
        raise ValueError("an id of twelve hex digits")
    for f in (Path(refs_dir) / f"{rid}.flac", Path(refs_dir) / f"{rid}.json"):
        f.unlink(missing_ok=True)
    return refs_list(refs_dir)


def take_sounds(name, d, derived):
    """The sounds of a take a reference may be: the take as it came, then each file of its branches (not a set of stems), the newest first."""
    out = []
    own = take_audio.of(d)
    if own:
        out.append({"spec": f"take:{name}", "label": "the take as it came", "kind": "take", "created": ""})
    for m in sorted(derived, key=lambda m: m.get("created", ""), reverse=True):
        if m.get("kind") == "stems":
            continue
        for f in m.get("files") or []:
            path = f.get("path") or f"derived/{m.get('id')}/{f.get('file')}"
            if Path(str(path)).suffix.lower() not in REF_EXT or f.get("track"):
                continue
            out.append({"spec": f"take:{name}:{path}", "label": str(m.get("label") or m.get("kind") or m.get("id"))[:80] + " · " + str(f.get("name") or f.get("file"))[:80],
                        "kind": m.get("kind", ""), "created": m.get("created", ""), "seconds": f.get("seconds")})
            if len(out) >= 60:
                return out
    return out
