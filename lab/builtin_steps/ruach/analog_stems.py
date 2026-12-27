"""HERESY 3518 · the Analog Gateway by stems (HERESY 1530, 1552, 1574 made it for one studio's two-channel compressor): a set of stems through the
gear's channels, one pass after another under one turn of the queue.

  each           every stem a pass of its own, both its sides at once: the gear works for one part at a time. Each comes back as a version of its
                 stem for the DAW, at the loudness it had, and the mix of them all
  lead-backing   two passes with the knobs set once a channel: the lead on channel 1 with the band's left on 2, then the backing on 1 with the
                 band's right on 2. The voices go as their middle; their sides go round the gear and follow the gain it gave the middle as it moved
  sides          the voice's left and the band's left, then the two rights: any set with a voice

The band's two sides pass one after the other, so the gear pressed them apart: «link» gives both the deeper of their two gains (a linked detector's
way). «By channels»: each part back to the level it went out at, by one gain, the knobs' difference undone, then the whole as it came.
    analog_stems.py STEMS_DIR OUTDIR PARAMS.json"""
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))
import analog_gate as ag  # noqa: E402

VOICES = ("lead_vocal", "backing_vocals", "vocals")
ag.SAY.update({
    "stems_mix": "through the gear by stems, the mix",
    "stems_voice": "through the gear by stems, the voice",
    "stems_band": "through the gear by stems, the music",
    "stems_lead": "through the gear by stems, the lead",
    "stems_backing": "through the gear by stems, the backing",
    "stems_one": "{title} (through the gear)",
    "stems_flawed": "FLAWED, {name}",
    "part_lead": "lead", "part_backing": "backing", "part_voice": "voice", "part_band_l": "music L", "part_band_r": "music R",
    "what_lead": "the lead on channel 1 and the music's left on 2, then the backing on 1 and its right on 2",
    "what_sides": "the voice on channel 1 and the music on 2, first the lefts, then the rights",
    "what_each": "{n} stems, a pass each",
    "stems_gain": "gain of channel 1 {a:+.2f} / {b:+.2f}, of channel 2 {c:+.2f} / {d:+.2f} dB (the two passes)",
    "stems_link": "linked: the left was pressed by {left} dB, the right by {right} dB, up to {most} dB added",
    "stems_channels": "by channels: {parts} dB",
    "no_band": "this set has no music beside the voice",
    "no_voice": "this set has no voice",
    "no_parts": "this set has no lead and backing apart: the voice went by its sides",
    "rates": "the set's stems are of different rates",
    "no_send": "an effect that gives back only itself works on one file: take the Analog Gateway step",
    "all_silent": "every stem of this set is silent",
})


def passes(pairs, sr, p, send):
    """Each pair of signals through the gear, one after another; a flaw in any of them is settled as the step says."""
    out = []
    ag.time_for(sum(len(x) for x in pairs) / sr, 2 if ag.gateway(p)["kind"] == "mono" else 1)
    for x in pairs:
        out.append(ag.passed(x, sr, p, send))
        if out[-1][2] == "dry":
            break
    return out


def peak(x):
    return float(np.max(np.abs(x))) if len(x) else 0.0


def main(argv=None, base=None):
    t0, argv = time.time(), argv or sys.argv
    ag.io.stop_with_us()
    sdir, outdir = Path(argv[1]), Path(argv[2])
    p = dict(base or {}, **json.loads(Path(argv[3]).read_text(encoding="utf-8")))
    man = json.loads((sdir / "manifest.json").read_text(encoding="utf-8"))
    listed = {f["name"]: f for f in man.get("files", []) if (sdir / f["file"]).is_file()}
    files = {k: sdir / f["file"] for k, f in listed.items()}
    files.update({k: Path(v) for k, v in (p.get("_versions") or {}).items() if k in files and Path(v).is_file()})   # HERESY 1556: as the chain left them
    say = lambda code, **f: (_ for _ in ()).throw(SystemExit(ag.words(code, **f)))   # noqa: E731
    try:
        if ag.gateway(p)["kind"] == "send":
            say("no_send")
        scheme = str(p.get("scheme", "lead-backing"))
        r = (each if scheme == "each" else two)(files, listed, sdir, outdir, p, scheme, say)
    except ag.GateError as e:
        raise SystemExit(str(e))
    r["took"] = round(time.time() - t0, 1)
    print(json.dumps(r, ensure_ascii=False, default=float))


def mixed(files, names, say):
    out, sr = None, None
    for nm in names:
        x, r = ag.read(files[nm])
        if sr and r != sr:
            say("rates")
        sr = sr or r
        out = x if out is None else out[: min(len(out), len(x))] + x[: min(len(out), len(x))]
    return out, sr


def send_of(p, peaks):
    """The send by itself from the loop kept, over what all the passes will carry on each channel; or as set. (send, how, the loop's key or None)."""
    top = ag.ceiling(p, [ag.db(v) for v in peaks])
    try:
        send = max(-60.0, min(top, float(p.get("send", -12))))
    except (TypeError, ValueError):
        send = min(top, -12.0)
    if not ag.on(p.get("auto_send", True)):
        return send, ag.words("send_set"), None
    key = ag.loop_key(p)
    send, how = ag.auto_send([ag.db(v) for v in peaks], ag.gain_known(key), send, top)
    return send, how, key


def each(files, listed, sdir, outdir, p, _scheme, say):
    """One stem at a time through both channels. The stems that hold others («vocals» beside a lead, «instrumental» beside its parts) are left out."""
    names = [n for n in files if not (n == "vocals" and "lead_vocal" in files) and not (n == "instrumental" and any(
        k not in VOICES + ("instrumental",) for k in files))]
    got, sr = {}, None
    for n in names:
        x, r = ag.read(files[n])
        if sr and r != sr:
            say("rates")
        sr = sr or r
        if peak(x) > 1e-3:
            got[n] = x
    if not got:
        say("all_silent")
    N = min(len(x) for x in got.values())
    whole = sum(x[:N] for x in got.values())
    send, how, key = send_of(p, [max(peak(x[:, k]) for x in got.values()) for k in range(2)])
    g = 10 ** (send / 20)
    ag.time_for(N / sr, len(got) * (2 if ag.gateway(p)["kind"] == "mono" else 1))
    rel = f"derived/{sdir.name}"
    outs, back, ms, flawed, dry, aside = [], {}, {}, [], [], set()
    for n, x in got.items():
        (y, m, done), = passes([x[:N]], sr, p, send)
        ms[n] = m
        title = str(listed[n].get("title") or n)
        if done == "dry":                                 # this stem goes on as it was, the others still pass
            dry.append(title + ": " + ag.why(m))
            back[n] = x[:N]
            aside.add(n)
            continue
        flawed += [title + ": " + ag.why(m)] if done == "mark" else []
        y = ag.balanced(y, ag.balance(p))[:N]
        a, b = ag.level_db(x[:N] * g, sr), ag.level_db(y, sr)
        back[n] = y * 10 ** (((a - b) if a is not None and b is not None else 0.0) / 20) / g if p.get("level", "came") != "back" else y / g
        if key and not m.get("flaws"):
            ag.loop_keep(key, m)
    mo = sum(back.values())
    want = ag.lufs(whole, sr)
    mo, k = ag.held(mo, sr, want)
    secs = round(N / sr, 2)
    ag.write(outdir / "mix.flac", mo, sr)
    outs.append({"name": ag.words("stems_mix"), "file": "mix.flac", "seconds": secs})
    for n in got:
        if n in aside:
            continue
        ag.write(outdir / f"{n}.flac", back[n] * min(1.0, 0.97 / max(peak(back[n]), 1e-9)), sr)
        outs.append({"name": ag.words("stems_one", title=str(listed[n].get("title") or n)), "file": f"{n}.flac", "seconds": secs, "source": f"{rel}/{listed[n]['file']}"})
    if flawed:
        outs[0]["name"] = ag.words("stems_flawed", name=outs[0]["name"])
    line = [ag.words("what_each", n=len(got))] + ([ag.words("flawed", why="; ".join(flawed))] if flawed else []) + (
        [ag.words("bypassed", why="; ".join(dry))] if dry else []) + ag.under(want, ag.lufs(mo, sr))
    return {"files": outs, "measure": {"scheme": "each", "send_db": send, "send_how": how, "passes": ms, "mix_gain_db": round(ag.db(k), 2)}, "summary": " · ".join(line)}


def two(files, listed, sdir, outdir, p, scheme, say):
    band_names = ("instrumental",) if "instrumental" in files else tuple(n for n in files if n not in VOICES + ("instrumental",))
    if not band_names:
        say("no_band")
    said = []
    if scheme != "sides" and not ("lead_vocal" in files and "backing_vocals" in files):
        said.append(ag.words("no_parts"))
        scheme = "sides"
    if scheme == "sides" and not any(v in files for v in VOICES):
        say("no_voice")
    b, sr = mixed(files, band_names, say)
    if scheme != "sides":
        scheme = "lead-backing"
        lead, _r1 = mixed(files, ("lead_vocal",), say)
        back, _r2 = mixed(files, ("backing_vocals",), say)
        if {_r1, _r2} != {sr}:
            say("rates")
        n = min(len(lead), len(back), len(b))
        lead, back, b = lead[:n], back[:n], b[:n]
        lm, ls = (lead[:, 0] + lead[:, 1]) / 2, (lead[:, 0] - lead[:, 1]) / 2
        bm, bs = (back[:, 0] + back[:, 1]) / 2, (back[:, 0] - back[:, 1]) / 2
        pairs, whole = [np.stack([lm, b[:, 0]], axis=1), np.stack([bm, b[:, 1]], axis=1)], lead + back + b
        what = ag.words("what_lead")
    else:
        v, r1 = mixed(files, tuple(x for x in VOICES if x in files and not (x == "vocals" and "lead_vocal" in files)), say)
        if r1 != sr:
            say("rates")
        n = min(len(v), len(b))
        v, b = v[:n], b[:n]
        pairs, whole = [np.stack([v[:, k], b[:, k]], axis=1) for k in range(2)], v + b
        what = ag.words("what_sides")
    send, how, key = send_of(p, [max(peak(x[:, k]) for x in pairs) for k in range(2)])   # HERESY 3518: by what goes out, the voices' sum with it
    g = 10 ** (send / 20)
    lufs_in = ag.lufs(whole, sr)
    done = passes(pairs, sr, p, send)
    if done[-1][2] == "dry":
        m = done[-1][1]
        ag.write(outdir / "mix.flac", whole * min(1.0, 0.97 / max(peak(whole), 1e-9)), sr)
        return {"files": [{"name": ag.words("name_bypassed") if "name_bypassed" in ag.SAY else "the source, the gear bypassed", "file": "mix.flac", "seconds": round(n / sr, 2)}],
                "measure": {"scheme": scheme, "send_db": send, "bypassed": ag.why(m), "pass": m}, "summary": ag.words("bypassed", why=ag.why(m))}
    (y1, m1, d1), (y2, m2, d2) = done
    band_l, band_r = y1[:n, 1], y2[:n, 1]
    sent_l, sent_r = b[:, 0] * g, b[:, 1] * g
    if scheme == "lead-backing":
        parts, sent_v = {}, {"lead": lead * g, "backing": back * g}
        for name, y, mid, side in (("lead", y1[:n, 0], lm, ls), ("backing", y2[:n, 0], bm, bs)):   # the side by the gain the gear gave the middle, as it moved
            s = side * g * 10 ** (ag.gain_track(mid * g, y, sr) / 20)
            parts[name] = np.stack([y + s, y - s], axis=1)
    else:
        parts, sent_v = {"voice": np.stack([y1[:n, 0], y2[:n, 0]], axis=1)}, {"voice": v * g}
    linked = None
    if ag.on(p.get("relink", True)):
        band_l, band_r, linked = ag.relink(sent_l, sent_r, band_l, band_r, sr)
    level, chg = p.get("level", "came"), None
    bal = ag.balance(p) if level != "channels" else None
    if bal:                                              # HERESY 2002: the gear's channels levelled as Audio I/O measured them
        g1, g2 = 10 ** (bal[0] / 20), 10 ** (bal[1] / 20)
        parts, band_l, band_r = {k: z * g1 for k, z in parts.items()}, band_l * g2, band_r * g2
    if level == "channels":                              # HERESY 1574
        chg = ag.channel_gains([(k, sent_v[k], parts[k]) for k in parts] + [("band_l", sent_l, band_l), ("band_r", sent_r, band_r)], sr)
        parts = {k: z * 10 ** (chg[k] / 20) for k, z in parts.items()}
        band_l, band_r = band_l * 10 ** (chg["band_l"] / 20), band_r * 10 ** (chg["band_r"] / 20)
    vo, bo = sum(parts.values()), np.stack([band_l, band_r], axis=1)
    mo, gain = vo + bo, 1.0
    if level in ("came", "channels"):
        _y, gain = ag.held(mo, sr, lufs_in)
    outs = [("mix.flac", "stems_mix", mo), ("voice.flac", "stems_voice", vo), ("band.flac", "stems_band", bo)]
    outs += [(k + ".flac", "stems_" + k, z) for k, z in parts.items() if k != "voice"]
    marked = "mark" in (d1, d2) and str(p.get("flaw")) != "say"
    for f, _nm, z in outs:
        ag.write(outdir / f, z * gain, sr)
    if key:
        ag.loop_keep(key, m2)
    m = {"scheme": scheme, "band": list(band_names), "send_db": send, "send_how": how, "pass_one": m1, "pass_two": m2, "relink": linked,
         "lufs_in": round(lufs_in, 2), "lufs_out": round(ag.lufs(mo * gain, sr), 2), "level": level, "channel_gain_db": chg, "balance_db": bal}
    line = [ag.words("flawed", why="; ".join(ag.why(q) for q, d in ((m1, d1), (m2, d2)) if d))] if "mark" in (d1, d2) else []
    line += [what, ag.words("stems_gain", a=m1["gain_db"][0] or 0, b=m2["gain_db"][0] or 0, c=m1["gain_db"][1] or 0, d=m2["gain_db"][1] or 0)]
    if linked:
        line.append(ag.words("stems_link", left=linked["left_moved_db"], right=linked["right_moved_db"], most=linked["added_most_db"]))
    if chg:
        line.append(ag.words("stems_channels", parts=", ".join("{0} {1:+.2f}".format(ag.words("part_" + k), v_) for k, v_ in chg.items())))
    line += (ag.under(lufs_in, m["lufs_out"]) if level != "back" else []) + ([ag.balance_said(bal)] if bal else []) + said + ag.notes(m1) + ag.notes(m2)
    secs = round(n / sr, 2)
    name = lambda nm: ag.words("stems_flawed", name=ag.words(nm)) if marked else ag.words(nm)   # noqa: E731
    return {"files": [{"name": name(nm), "file": f, "seconds": secs} for f, nm, _z in outs], "measure": m, "summary": " · ".join(line)}


if __name__ == "__main__":
    main()
