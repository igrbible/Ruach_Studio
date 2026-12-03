"""DAW Ф5 · 07, the mix out (the DAW vision of 28.11.2026: «микс наружу (уровни, панорама и автоматизация ruach.mix/1 огибающими REAPER)»): the
DAW's mix in the REAPER project and the DAWproject. A mix of levels, pans, a mute, a VCA, the fader's and the pan's automation, a silence drawn, a
stretch comped from another split and the song's fade, played back as a host plays the project (each lane's printed audio through its fader, REAPER's
dual pan at the −3 dB law, its envelopes; the master's fader and fade), is the Studio's own render of it to −60 dBFS and far below; a solo wins over a
mute as in the Studio; what has no host's counterpart (an EQ, a compressor, the room's send, a bus, the master's limiter) is named in the notes and
the answer, and the stems and the score's tracks go as before beside them; a DAW project (3123) goes out with its lanes, never silent; without the
DAW's mix the answer is what it was. In a temporary folder, on the processor, nothing of the Studio's library touched. REAPER itself renders the
same project on the laptop (heresy/MISC/claude-arc/day-2026-12-02/daw-f07/).
    python3 lab/test_daw_mixout_f5.py"""
import io
import json
import math
import re
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import numpy as np
import soundfile as sf

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import daw  # noqa: E402
import daw_mix  # noqa: E402
import daw_out  # noqa: E402
import daw_project  # noqa: E402
import dawproject  # noqa: E402
import rpp  # noqa: E402

bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:500] + ")"))
    if not ok:
        bad.append(what)


R, S = 48000, 4.0
N = int(R * S)
rng = np.random.default_rng(11)
tmp = Path(tempfile.mkdtemp(prefix="ruach-tmixout-"))
outputs = tmp / "outputs"
T = "20261202-130000-01-tmix"
d = outputs / T
d.mkdir(parents=True)
(d / "meta.json").write_text(json.dumps({"title": "tmix"}), encoding="utf-8")
(d / "request.json").write_text(json.dumps({"title": "tmix", "style": "rock 100 bpm"}), encoding="utf-8")
parts = {k: (rng.standard_normal((N, 2)) * 0.04).astype(np.float32) for k in ("drums", "bass", "guitar", "other")}
src = sum(parts.values()) + (rng.standard_normal((N, 2)) * 0.01).astype(np.float32)   # a rest beyond the parts
sf.write(str(d / "audio.wav"), src, R, subtype="FLOAT")


def make_set(rel, created, scale=1.0):
    sd = d / rel
    sd.mkdir(parents=True)
    for k, x in parts.items():
        sf.write(str(sd / f"{k}.wav"), x * scale, R, subtype="FLOAT")
    json.dump({"id": sd.name, "kind": "stems", "mode": "four", "source": "the take", "created": created,
               "files": [{"name": k, "file": f"{k}.wav", "path": f"{rel}/{k}.wav", "title": k.capitalize()} for k in parts]}, open(sd / "manifest.json", "w"))


make_set("derived/stems-four", "2026-12-02 10:00")
make_set("derived/stems-other", "2026-12-01 10:00", 0.5)        # another split: a version to comp from
SET = "derived/stems-four"
OTHER = "derived/stems-other/guitar.wav"
MIX = {"schema": "ruach.mix/1", "strips": {
    "drums": {"gain_db": -3.0, "pan": -0.4, "muted": [[1.0, 1.5]]},
    "bass": {"gain_db": 2.0, "pan": 0.7, "auto": [[0.5, 0.0], [2.5, -9.0, 0.4], [3.5, -2.0]]},
    "guitar": {"pan": 0.25, "autos": {"pan": [[0.2, -0.9], [3.0, 0.8, "s"]]}, "edits": [{"op": "copy", "a": 2.0, "b": 2.8, "to": 2.0, "path": OTHER}]},
    "other": {"mute": True, "gain_db": 6.0},
    "rest": {"gain_db": -6.0, "pan": 0.1}},
    "groups": [{"id": "g1", "name": "Rhythm", "members": ["drums", "bass"], "gain_db": -1.5}],
    "master": {"gain_db": -2.0, "fade_in_s": 0.5, "fade_out_s": 1.0, "end_s": 3.6}}


def derived():
    return rpp.derived_of(d)


def studio(mix, versions=None):
    """The Studio's own render (daw_job.py's reading, daw_mix.render)."""
    info = daw.set_info(d, SET, derived())
    mix = daw.kit_waits(info, mix)
    sig, res = [], sf.read(str(d / "audio.wav"), dtype="float64", always_2d=True)[0].T
    for s in info["strips"]:
        own = sf.read(str(d / s["path"]), dtype="float64", always_2d=True)[0].T
        if daw.in_rest(s):
            res = res - own
        p = (versions or {}).get(s["name"]) or s["path"]
        sig.append((s["name"], own if p == s["path"] else sf.read(str(d / p), dtype="float64", always_2d=True)[0].T))
    alts = {n: {p: sf.read(str(d / p), dtype="float64", always_2d=True)[0].T for p in ps} for n, ps in daw_mix.comp_paths(mix).items()}
    y, rep, _ = daw_mix.render(R, sig + [(daw.REST, res)], mix, alts=alts, waiting=daw.waiting(info))
    return y, rep


def host(p):
    """The project as a host plays it: each audible lane's printed audio through its fader and envelope, REAPER's dual pan at the −3 dB law (cos and
    sin of (q + 1)·π/4 a channel), then the master's fader and fade; the envelopes straight lines between their points."""
    t = np.arange(p["frames"]) / p["rate"]
    soloing = any(ln["solo"] for ln in p["lanes"])
    out = np.zeros((2, p["frames"]))
    for ln in p["lanes"]:
        if (soloing and not ln["solo"]) or ln["mute"]:
            continue
        x = ln["audio"] * ln["gain"]
        if ln["vol"]:
            x = x * np.interp(t, *zip(*ln["vol"]))
        if ln["pans"]:
            ql, qr = np.interp(t, [a for a, _l, _r in ln["pans"]], [v for _a, v, _r in ln["pans"]]), np.interp(t, [a for a, _l, _r in ln["pans"]], [v for _a, _l, v in ln["pans"]])
        else:
            ql, qr = daw_out.dual(ln["pan"])
        al, ar = (np.asarray(ql) + 1) * math.pi / 4, (np.asarray(qr) + 1) * math.pi / 4
        out += np.stack([x[0] * np.cos(al) + x[1] * np.cos(ar), x[0] * np.sin(al) + x[1] * np.sin(ar)])
    out *= p["master"]["gain"]
    if p["master"]["vol"]:
        out *= np.interp(t, *zip(*p["master"]["vol"]))
    return out


def dbfs(x):
    return 20 * math.log10(max(float(np.abs(x).max()), 1e-30))


p = daw_out.plan(d, {"set": SET, "mix": MIX, "versions": {}}, derived())
want, rep = studio(MIX)
check("the Studio's render was not lowered (the null needs it so)", rep["lowered_db"] == 0, rep["lowered_db"])
got = host(p)
check(f"levels, pans, a mute, a VCA, the fader's and the pan's lines, a silence, a comped stretch, the song's fade: the host's playback is the Studio's "
      f"render to {dbfs(got - want):.1f} dBFS (≤ −60)", dbfs(got - want) <= -60, dbfs(got - want))
check("the lanes go as they play: drums, bass, guitar, other, rest", [ln["name"] for ln in p["lanes"]] == ["drums", "bass", "guitar", "other", "rest"], [ln["name"] for ln in p["lanes"]])
check("the VCA's dB is on its members' faders", abs(20 * math.log10(p["lanes"][0]["gain"]) - (-4.5)) < 1e-9 and abs(20 * math.log10(p["lanes"][1]["gain"]) - 0.5) < 1e-9)
check("nothing untranslated in this mix", p["untranslated"] == [], p["untranslated"])

solo = json.loads(json.dumps(MIX))
solo["strips"]["other"]["solo"] = True                  # muted and soloed: the Studio plays it
solo["strips"]["guitar"]["solo"] = True
ps = daw_out.plan(d, {"set": SET, "mix": solo, "versions": {}}, derived())
w2, _r = studio(solo)
check(f"a solo wins over a mute as in the Studio: {dbfs(host(ps) - w2):.1f} dBFS", dbfs(host(ps) - w2) <= -60 and not ps["lanes"][3]["mute"] and ps["lanes"][3]["solo"], dbfs(host(ps) - w2))

ver = {"guitar": OTHER.replace("derived/stems-other/guitar.wav", "derived/stems-other/guitar.wav")}
pv = daw_out.plan(d, {"set": SET, "mix": MIX, "versions": ver}, derived())
w3, _r = studio(MIX, ver)
check(f"a lane playing another version prints that version: {dbfs(host(pv) - w3):.1f} dBFS, its name says it",
      dbfs(host(pv) - w3) <= -60 and pv["lanes"][2]["version"].startswith("↔"), (dbfs(host(pv) - w3), pv["lanes"][2]["version"]))

rich = json.loads(json.dumps(MIX))
rich["strips"]["bass"]["eq"] = {"on": True, "bands": [{"id": "1", "type": "peak", "enabled": True, "frequency_hz": 200, "gain_db": 3, "q": 1}]}
rich["strips"]["drums"]["comp"] = {"on": True, "threshold_db": -20, "ratio": 3}
rich["strips"]["guitar"]["reverb"] = 0.3
rich["buses"] = [{"id": "b1", "name": "Keys", "members": ["other"]}]
rich["master"]["limit"] = {"on": True, "ceiling_db": -1.0}
pr = daw_out.plan(d, {"set": SET, "mix": rich, "versions": {}}, derived())
u = " | ".join(pr["untranslated"])
check("what has no counterpart is named: the EQ, the compressor, the room's send and its return, the bus, the master's limiter",
      all(w in u for w in ("Bass: EQ (1 bands)", "Drums: compressor", "Guitar: room send 0.3", "the room (room) and its return", "bus «Keys»", "the master's limiter")), u)

# the REAPER project
z, info = rpp.build(None, outputs, T, cache=tmp / "cache", daw={"set": SET, "mix": rich, "versions": {}})
with zipfile.ZipFile(z) as zf:
    name = next(n for n in zf.namelist() if n.endswith(".RPP"))
    text = zf.read(name).decode("utf-8")
    wavs = [n for n in zf.namelist() if n.endswith(".wav")]
check("REAPER: the take as it came muted, then each lane: Mix, Drums, Bass, Guitar, Other, Rest", info["tracks"] == ["Mix", "Drums", "Bass", "Guitar", "Other", "Rest"], info["tracks"])
check("REAPER: dual pan at the −3 dB law on every lane", text.count("PANMODE 6") == 5 and text.count(f"0 {daw_out.PAN_LAW} ") == 5)
check("REAPER: the fader's line, the pan's two lines (a knob at the centre under them), the master's fader and fade",
      "<VOLENV2" in text and "<DUALPANENVL2" in text and "<DUALPANENV2" in text and re.search(r"VOLPAN \S+ 0 0\.70710678118655 0\.000000 0\.000000", text)
      and "MASTER_VOLUME 0.7943282347" in text and "<MASTERVOLENV2" in text, text[:300])
check("REAPER: the notes say what did not go and the answer counts it", "Not carried over" in text and "Keys" in text and info["mix"]["untranslated"] == pr["untranslated"]
      and f"not carried over: {len(pr['untranslated'])}" in info["said"][0], info["said"])
check("REAPER: six sound files, the lanes in 24-bit (none goes over full scale here)", len(wavs) == 6 and all(sf.info(io.BytesIO(zipfile.ZipFile(z).read(w))).subtype == "PCM_24" for w in wavs[1:]), wavs)

# the DAWproject, read as XML
z2, info2 = dawproject.build(None, outputs, T, cache=tmp / "cache", daw={"set": SET, "mix": MIX, "versions": {}})
with zipfile.ZipFile(z2) as zf:
    root = ET.fromstring(zf.read("project.xml"))
    meta = zf.read("metadata.xml").decode("utf-8")
tr = {t.get("name"): t for t in root.iter("Track")}
bass = tr["Bass"].find("Channel")
check("DAWproject: each lane's Volume and Pan their values, Other muted, solos false",
      abs(float(bass.find("Volume").get("value")) - 10 ** (0.5 / 20)) < 1e-6 and abs(float(bass.find("Pan").get("value")) - 0.85) < 1e-6
      and tr["Other"].find("Channel/Mute").get("value") == "true" and all(t.find("Channel").get("solo") == "false" for t in tr.values()), {k: ET.tostring(v)[:200] for k, v in tr.items() if k == "Bass"})
targets = [p_.find("Target").get("parameter") for p_ in root.iter("Points")]
ids = {e.get("id"): e.tag for e in root.iter() if e.get("id")}
check("DAWproject: the fader's and the pan's automation and the master's fade as Points on their parameters", sorted(ids.get(x) for x in targets) == ["Pan", "Volume", "Volume"], targets)
check("DAWproject: the master's Volume its fader", any(abs(float(t.find("Channel/Volume").get("value")) - 10 ** (-2 / 20)) < 1e-6 for n, t in tr.items() if n == "Master"))
check("DAWproject: its comment says what goes as the host's own", "The DAW's mix (Ruach Studio)" in meta, meta[-300:])
check("DAWproject: metadata.xml in MetaData.xsd's order (Title, Year, Website, Comment: the skeptic's xmllint)",
      [e.tag for e in ET.fromstring(meta.encode("utf-8"))] == ["Title", "Year", "Website", "Comment"], [e.tag for e in ET.fromstring(meta.encode("utf-8"))])

# a DAW project (3123): never silent
pj = daw_project.new(outputs, "proj", {"seconds": 5})
pd = outputs / pj["name"]
daw_project.audio_lane(pd, "Pad.wav", (lambda b: b)(open(d / "derived/stems-four/bass.wav", "rb").read()))
pp = daw_out.plan(pd, {"set": daw_project.SET, "mix": {"schema": "ruach.mix/1", "strips": {}}, "versions": {}}, rpp.derived_of(pd))
z3, info3 = rpp.build(None, outputs, pj["name"], daw={"set": daw_project.SET, "mix": {"schema": "ruach.mix/1", "strips": {}}, "versions": {}})
check("a DAW project (3123) goes out with its lane, no Rest, no silent reference", [ln["name"] for ln in pp["lanes"]] == ["audio_pad"] and dbfs(pp["lanes"][0]["audio"]) > -40
      and info3["tracks"] == ["Audio · Pad"], (info3["tracks"], [ln["name"] for ln in pp["lanes"]]))
z4, info4 = rpp.build(None, outputs, pj["name"])
check("…and without the DAW's mix it goes as before (its silence, its empty set)", info4["tracks"] == ["Mix"], info4["tracks"])

# the skeptic (02.12.2026): a Volume's points are its fader times its line, so its max is taken over them (+4 dB and +4 dB drawn: 2.51 against 2.0)
hotmix = {"schema": "ruach.mix/1", "strips": {"bass": {"gain_db": 4.0, "auto": [[0.0, 4.0], [3.0, 4.0]]}}}
z5, _i5 = dawproject.build(None, outputs, T, cache=tmp / "cache", daw={"set": SET, "mix": hotmix, "versions": {}})
with zipfile.ZipFile(z5) as zf:
    r5 = ET.fromstring(zf.read("project.xml"))
vols = {e.get("id"): float(e.get("max")) for e in r5.iter("Volume")}
over = [(float(rp.get("value")), vols[pt.find("Target").get("parameter")]) for pt in r5.iter("Points") if pt.find("Target").get("parameter") in vols
        for rp in pt.iter("RealPoint") if float(rp.get("value")) > vols[pt.find("Target").get("parameter")] + 1e-9]
check("DAWproject: no Volume point over its own max (+4 dB fader and +4 dB drawn: the max is 2.51)", not over and any(abs(m - 10 ** (8 / 20)) < 1e-5 for m in vols.values()), over or vols)

try:
    daw_out.plan(d, {"set": SET, "mix": {"schema": "plenio.stem_mix/1"}}, derived())
    check("a mix of another schema is refused in words", False)
except ValueError as e:
    check("a mix of another schema is refused in words", "ruach.mix/1" in str(e), e)

print("all passed" if not bad else f"{len(bad)} FAILED")
sys.exit(1 if bad else 0)
