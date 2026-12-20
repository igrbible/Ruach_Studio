"""DAW Ф5 · 07, the mix out (the DAW vision of 28.11.2026: «микс наружу (уровни, панорама и автоматизация ruach.mix/1 огибающими REAPER)»;
«огибающие REAPER не передадут наш компрессор и шины один в один — честно сказать, что уходит, а что нет»): the DAW's mix as the REAPER project
(rpp.py) and the DAWproject (dawproject.py) carry it, read once here for both.

Each lane of the set the DAW holds goes out as the version it plays, printed as audio with what lies on the lane itself: its channel and its shift,
the silences drawn and their fades, the stretches moved or copied and those comped from another version (2948), its trim and polarity and its width
(a mid/side matrix, before the pan in the Studio as it is printed here). What a host's track holds goes as the host's own: the fader (with the VCAs'
dB, 1543) and its automation, the pan and its automation, the mute and the solo (a group's too, the solo winning over a mute as in the Studio). The
rest (the source less the set's parts) is a lane of its own, the take as it came waits muted as the reference, and the master's fader and its fade
go on the master. What has no host's counterpart is said, lane by lane, in the project's notes and in the answer: the EQ, the compressor and the
gate (the Studio's own, not printed: the host's devices take their place), the sends and the two returns, the buses (their members go straight to
the master), the master's EQ, compressor and limiter, and the Studio's lowering of a mix that peaks over −0.3 dBFS.

REAPER's panner was measured against the Studio's (the Web Audio panner's law, daw_mix.pan_law) with REAPER 7.81: in dual pan mode at the −3 dB law
(0.70710678118655) each channel's gains are cos and sin of (q + 1)·π/4, so the Studio's pan p is the left channel at max(−1, 2p − 1) and the right at
min(1, 2p + 1), sample for sample (−156 dB); an automated pan rides REAPER's two dual-pan envelopes, their values the pans' negatives (REAPER draws
left up) over a knob at the centre (REAPER adds the knob to the envelope), a point where the pan crosses the centre; the fader's automation, linear in
dB in the Studio, is laid as REAPER's amplitude points every 10 ms (−118 dB).

What a lane's audio carries out is named in the notes, lane by lane («Ruach printed LANE: {…}», its ruach.mix/1 settings as they lie on it): a stem
rendered from the project and sent back keeps it, and the Studio sets those settings aside on that version (daw_return.py, the skeptic's round
trip of 02.12.2026). A lane that plays such a version is printed with only what changed on it since.

    plan(d, spec, derived)   {rate, frames, seconds, lanes: [lane], master, untranslated: [words], said: [words]}
        lane: {name, title, version, audio [2, frames] float64, gain, pan, pans, vol, mute, solo, rest, source, printed}
"""
from pathlib import Path
import json
import math

import numpy as np
import soundfile as sf

import daw
import daw_mix
import daw_return

PAN_LAW = 0.70710678118655                              # REAPER's −3 dB law in dual pan mode: the Studio's panner, measured
MARK = "Ruach printed "                                 # the notes' line a lane's print is named by (the REAPER action reads it back)
VOL_STEP = 0.01                                         # seconds between the amplitude points of a fader line drawn in dB, at most
VOL_DB_STEP = 0.1                                       # dB between them, at most (a fade of 60 dB: 600 points; linear in amplitude between, −95 dB off)


def dual(p):
    """The Studio's pan as REAPER's two channel pans (dual pan mode)."""
    p = float(p)
    return max(-1.0, 2.0 * p - 1.0), min(1.0, 2.0 * p + 1.0)


def pan_points(pts):
    """[(t, p)] straight lines → [(t, left, right)], a point where a line crosses the centre (the two channels' pans bend there)."""
    out = []
    for i, (t0, p0) in enumerate(pts):
        out.append((t0, p0))
        if i + 1 < len(pts):
            t1, p1 = pts[i + 1]
            if (p0 < 0 < p1) or (p1 < 0 < p0):
                out.append((t0 + (t1 - t0) * (0 - p0) / (p1 - p0), 0.0))
    return [(round(t, 6), *dual(p)) for t, p in out]


def vol_points(pts, step=VOL_STEP, db_step=VOL_DB_STEP):
    """[(t, dB)] straight in dB → [(t, gain)] straight in amplitude, a point every `step` seconds or `db_step` dB where the line moves."""
    out = []
    for i, (t0, d0) in enumerate(pts):
        out.append((t0, 10 ** (d0 / 20)))
        if i + 1 < len(pts):
            t1, d1 = pts[i + 1]
            if d1 != d0 and t1 > t0:
                k = max(1, int(math.ceil((t1 - t0) / step)), int(math.ceil(abs(d1 - d0) / db_step)))
                out += [(t0 + (t1 - t0) * j / k, 10 ** ((d0 + (d1 - d0) * j / k) / 20)) for j in range(1, k)]
    return [(round(t, 6), g) for t, g in out]


def fade_points(seconds, fade_in, fade_out, end, rate=48000):
    """HERESY 1756's song fade (daw_mix.fade_envelope: up from −60 dB, down to it before the end, linear in dB, the lower where they meet, nothing
    after the end) as amplitude points."""
    e = seconds if end is None else min(float(end), seconds)
    fi, fo, floor = float(fade_in), float(fade_out), daw_mix.FADE_FLOOR_DB

    def at(t):
        a = floor * (1 - t / fi) if fi > 0 and t < fi else 0.0
        b = floor * (t - (e - fo)) / fo if fo > 0 and t > e - fo else 0.0
        return min(a, b)
    ts = {0.0, e}
    if 0 < fi < e:
        ts.add(fi)
    if fo > 0 and 0 < e - fo < e:
        ts.add(e - fo)
    if fi > 0 and fo > 0:
        x = e * fi / (fi + fo)                         # where the rise meets the fall
        if max(0.0, e - fo) < x < min(fi, e):
            ts.add(x)
    pts = vol_points([(t, at(t)) for t in sorted(ts)])
    if e < seconds:                                     # silence from the end on
        pts[-1:] = [(round(e - 1.0 / rate, 6), 10 ** (at(e - 1.0 / rate) / 20)), (round(e, 6), 0.0)]
    return pts


def _read(d, rel):
    x, _sr = sf.read(str(daw._inside(d, rel)), dtype="float64", always_2d=True)
    return x.T


def plan(d, spec, derived):
    """The DAW's mix of take folder `d` as the host projects carry it. spec: {"set": derived/stems-…, "mix": ruach.mix/1, "versions": {lane: path}}
    as the page plays it (daw_job's own reading: set_info, the kit waiting, each lane's version, the comped stretches' versions)."""
    if not isinstance(spec, dict) or not spec.get("set"):
        raise ValueError('the DAW\'s mix out is {"set": …, "mix": ruach.mix/1, "versions": {…}}')
    info = daw.set_info(d, spec["set"], derived)
    mix = spec.get("mix") or {"schema": daw_mix.SCHEMA, "strips": {}}
    if not isinstance(mix, dict) or mix.get("schema") != daw_mix.SCHEMA:
        raise ValueError(f'the DAW\'s mix goes out as the console holds it: "schema": "{daw_mix.SCHEMA}"')
    mix = daw.kit_waits(info, mix)                     # HERESY 3097
    prints = {n: daw_return.snapshot(st) for n, st in (mix.get("strips") or {}).items()}   # what each lane's audio carries out: what lies on it now
    mix = daw_return.unprinted(mix, info, spec.get("versions"))   # a version come back printed hears only what changed since
    rate = int(info["rate"])
    source = _read(d, info["source"])
    frames, ch = source.shape[1], source.shape[0]

    def fit(x):
        if x.shape[0] != ch:
            x = np.repeat(x[:1], ch, axis=0) if x.shape[0] == 1 else x[:ch]
        return np.pad(x, ((0, 0), (0, max(0, frames - x.shape[1]))))[:, :frames]

    picked = {str(k): str(v) for k, v in (spec.get("versions") or {}).items()}
    signals, residual, used = [], source.copy(), {}
    for s in info["strips"]:
        own = fit(_read(d, s["path"]))
        if daw.in_rest(s):
            residual -= own
        path = picked.get(s["name"]) or s["path"]
        ver = next((v for v in s["versions"] if v["path"] == path), None)
        if ver is None:
            raise ValueError(f"{path} is not a version of {s['name']}")
        signals.append((s["name"], own if path == s["path"] else fit(_read(d, path))))
        used[s["name"]] = ver
    alts = {}
    for n, ps in daw_mix.comp_paths(mix).items():
        s = next((x for x in info["strips"] if x["name"] == n), None)
        if s is None:
            raise ValueError(f"a stretch comped on {n}, which is no lane of this set")
        for p in ps:
            if p not in [v["path"] for v in s["versions"]]:
                raise ValueError(f"{p} is not a version of {n}")
            alts.setdefault(n, {})[p] = fit(_read(d, p))
    names = [n for n, _x in signals] + [daw.REST]
    try:
        v = daw_mix.with_alts(daw_mix.parse(mix, names, rate), alts)
    except Exception as e:                             # PlenioUserError: a value out of range said as the render would
        raise ValueError(str(e))
    gr = v["groups"]
    vca = {n: sum(g["gain_db"] for g in gr if n in g["members"]) for n in names}
    gmute = {n: any(g["mute"] for g in gr if n in g["members"]) for n in names}
    gsolo = {n: any(g["solo"] for g in gr if n in g["members"]) for n in names}
    soloing = any(v["strips"].get(n, daw_mix.NEUTRAL)["solo"] or gsolo[n] for n in names)
    bus_of = {n: b["name"] for b in v["buses"] for n in b["members"]}
    untranslated, lanes = [], []
    titles = {s["name"]: s.get("title") or s["name"] for s in info["strips"]}
    titles[daw.REST] = "Rest"
    rows = signals + ([(daw.REST, residual)] if info.get("rest") else [])
    for n, x in rows:
        s = v["strips"].get(n, daw_mix.NEUTRAL)
        item = {}
        y = daw_mix.pre(x, rate, dict(s, eq=None), item)   # channel, shift, silences, moves and comps, trim and polarity: printed
        au = s.get("autos") or {}
        y = daw_mix.width_of(y, daw_mix.curve(au["width"], y.shape[1], rate) if au.get("width") else s["width"])   # printed: a matrix before the pan
        title = titles[n]
        missing = []
        if s["eq"] and s["eq"]["on"] and any(b["enabled"] for b in s["eq"]["bands"]):
            missing.append(f"EQ ({sum(1 for b in s['eq']['bands'] if b['enabled'])} bands)")
        if s["comp"] and s["comp"]["on"]:
            missing.append("compressor")
        if s.get("gate") and s["gate"]["on"]:
            missing.append("gate")
        for bus, word in (("reverb", "room send"), ("delay", "delay send")):
            if s[bus] or au.get(bus):
                missing.append(word + (" (drawn)" if au.get(bus) else f" {s[bus]:g}"))
        if n in bus_of:
            missing.append(f"bus «{bus_of[n]}» (it goes straight to the master here)")
        if missing:
            untranslated.append(f"{title}: " + ", ".join(missing))
        solo = bool(s["solo"] or gsolo[n])
        lanes.append({"name": n, "title": title, "version": "" if n == daw.REST or not used[n].get("id") else used[n]["label"],
                      "source": "" if n == daw.REST else used[n]["path"], "rest": n == daw.REST, "audio": y,
                      "gain": daw_mix.db(s["gain_db"] + vca[n]), "pan": float(s["pan"]),
                      "pans": pan_points(au["pan"]) if au.get("pan") else None, "pan_line": [(round(a, 6), float(b)) for a, b in au["pan"]] if au.get("pan") else None,
                      "vol": vol_points(s["auto"]) if s.get("auto") else None,
                      "mute": bool(s["mute"] or gmute[n]) and not (soloing and solo), "solo": solo,
                      "printed": {} if n == daw.REST else prints.get(n) or {}})
    ms, on = v["master"], daw_mix.chain_on(v["master"])
    for k, word in (("eq", "EQ"), ("comp", "compressor"), ("limit", "limiter")):
        if on[k]:
            untranslated.append(f"the master's {word}")
    if any(np.any(s.get("reverb")) or (s.get("autos") or {}).get("reverb") for s in v["strips"].values()) and not v["reverb"]["mute"]:
        untranslated.append(f"the room ({v['reverb']['preset']}) and its return")
    if any(np.any(s.get("delay")) or (s.get("autos") or {}).get("delay") for s in v["strips"].values()) and not v["delay"]["mute"]:
        untranslated.append("the delay and its return")
    for b in v["buses"]:
        untranslated.append(f"bus «{b['name']}»: its chain, fader, pan and mute")
    seconds = frames / rate
    master = {"gain": daw_mix.db(ms["gain_db"]),
              "vol": fade_points(seconds, ms["fade_in_s"], ms["fade_out_s"], ms["end_s"], rate) if on["fade"] else None}
    said = [f"the DAW's mix: {len(lanes)} lane{'s' if len(lanes) != 1 else ''} as they play (levels, pans, mutes, solos, automation)"]
    return {"rate": rate, "frames": frames, "seconds": seconds, "lanes": lanes, "master": master, "untranslated": untranslated, "said": said,
            "set": info["set"], "project": bool(info.get("project")), "notes": note_lanes(d, info, spec.get("versions"))}


def note_lanes(d, info, versions=None):
    """DAW Ф3 · 08's hook: the set's note lanes as [(title, MIDI file bytes)], each a MIDI track of the host's own in both projects (rpp.py and
    dawproject.py read it as they read the score's MIDI): the notes of the version each lane plays (its vNNN.json), at the project's one tempo
    (dawproject.tempo_meter, as both projects take it), so a note falls on the host's own beats; the lane's sound goes out beside them as it plays.
    A set without a note lane: none, as before."""
    lanes = [s for s in info["strips"] if s.get("note_lane")]
    if not lanes:
        return []
    import note_lanes as nl
    from dawproject import tempo_meter
    try:
        req = json.loads(Path(daw._inside(d, "request.json")).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        req = {}
    bpm = tempo_meter(req)[0]
    picked = {str(k): str(v) for k, v in (versions or {}).items()}
    out = []
    for s in lanes:
        v = nl.version(d, picked.get(s["name"]) or s["path"])
        if not v["notes"]:
            continue
        inst = v.get("instrument") or {}
        out.append((s.get("title") or s["name"], nl.midi_of(v["notes"], bpm, (inst.get("label") or "Notes"), inst.get("program") or 0)))
    return out


def notes(p):
    """The project notes' lines on the mix: what went out as the host's own, what was printed, what has no counterpart."""
    out = ["", "The DAW's mix (Ruach Studio):",
           "Each lane is the version it plays, printed with what lies on the lane itself (its channel and shift, the silences drawn, the moves, "
           "the comped stretches, trim, polarity and width); its fader, pan, mute, solo and their automation are this project's own."]
    if p["untranslated"]:
        out.append("Not carried over (no counterpart here; set them with your own devices):")
        out += ["  · " + u for u in p["untranslated"]]
    out.append("The Studio lowers a mix that peaks over -0.3 dBFS; this project does not.")
    marks = [(ln["name"], ln["printed"]) for ln in p["lanes"] if ln.get("printed")]
    if marks:                                           # the skeptic's round trip: a stem sent back carries these, the Studio sets them aside on it
        out += ["", "What each lane's audio already carries, for a stem that goes back to the Studio (REAPER: «Ruach - Send stem to the Studio» sends "
                "its lane's line; the lane's menu in the Studio: «Bring a stem back…»): the Studio sets these aside on that version, so nothing is heard twice."]
        out += [f"{MARK}{n}: " + json.dumps(pr, separators=(",", ":"), sort_keys=True) for n, pr in marks]
    return out
