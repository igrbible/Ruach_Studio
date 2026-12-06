"""HERESY 3171 (DAW Ф2·02): a stretch of a take sung anew from the DAW (daw_resing), against the stand-in engine of test_section_chain.py and a
stand-in split. The refusals in the chain's own words (an import, a MIDI file's take, a DAW project, an edited take, a length-changing edit, a set
split from another file); one job of three versions on a line with its words changed, each a take of the take's length split as the DAW's set; the
bodies sent (the take's own adapters, its abc_seed and preset of 3156 carried, a take made before 3156 too); the stems beside the set as a branch,
listed by daw.set_info as versions of every lane (the voice's to weave, the band's waiting), a child of another length refused by the same rule;
the weave of the stretch alone (outside it nothing moves); keep, discard, more, Stop and resume, a split refused for busy cards and resumed on the
processor; /health's list. R/.venv/bin/python lab/test_daw_resing.py"""
import io
import json
import shutil
import sys
import tempfile
import threading
import time
import urllib.error
from pathlib import Path

import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parent))
import daw as daw_kit  # noqa: E402
import daw_mix as dm  # noqa: E402
import daw_resing as rs  # noqa: E402
import derived_trash  # noqa: E402
import section  # noqa: E402
import stem_engines  # noqa: E402
import takeedit  # noqa: E402

bad = []
FPS = section.FPS
SR = 1000                                              # a small rate: the sound is only measured, split and mixed here


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:1200] + ")"))
    if not ok:
        bad.append(what)


root = Path(tempfile.mkdtemp(prefix="resing-test-"))
out, trash = root / "outputs", root / "trash"
out.mkdir()
trash.mkdir()
LYR = "[Verse 1]\nthe first line\nthe second line\n(softly)\n\n[Chorus]\nla la la\nand so the light"


def write_take(name, codes, extra=None, wav=True, seconds=None):
    d = out / name
    d.mkdir(parents=True, exist_ok=True)
    req = {"title": "Song", "lyrics": LYR, "lm_seed": 5000, "seed": 777, "semantic_tokens": ",".join(map(str, codes)), "duration": len(codes) / FPS,
           "cot": "full", "abc": "X:1\nM:4/4\nQ:1/4=120\nK:C\n", "loras": [{"id": "voice/mine.gguf", "ar": 0.8, "nar": 0.6}],
           "semantic_sampling": {"max_tokens": len(codes), "temperature": 0.9}}
    req.update(extra or {})
    json.dump(req, open(d / "request.json", "w"))
    secs = seconds if seconds is not None else len(codes) / FPS
    json.dump({"title": req["title"], "seconds": secs, "format": "wav24"}, open(d / "meta.json", "w"))
    if wav:
        n = int(round(secs * SR))
        sf.write(str(d / "audio.wav"), np.vstack([np.sin(np.arange(n) * 0.05)] * 2).T * 0.3, SR, subtype="PCM_16")
    return d


ENG = stem_engines.parse("voice=leapxe,lead=aufr33,drums=kit", "eight")   # the set's folder: stems-eight-leapxe-aufr33-kit
SET = "derived/stems-eight" + stem_engines.suffix(ENG)
STEMS = ("lead_vocal", "backing_vocals", "drums", "bass", "guitar", "piano", "other")


def write_set(d, rel, secs, tone, source="the take", eng=ENG, mode="eight"):
    sd = d / rel
    sd.mkdir(parents=True, exist_ok=True)
    n = int(round(secs * SR))
    files = []
    for i, s in enumerate(STEMS):
        x = np.vstack([np.sin(np.arange(n) * (0.01 + 0.003 * i) * tone)] * 2).T * 0.05
        sf.write(str(sd / (s + ".flac")), x, SR, subtype="PCM_16")
        files.append({"name": s, "file": s + ".flac"})
    json.dump({"id": Path(rel).name, "kind": "stems", "parent": d.name, "mode": mode, "source": source, "models": [], **({"engines": eng} if eng else {}),
               "files": [dict(f, path=f"{rel}/{f['file']}") for f in files], "created": "2026-12-01 10:00"},
              open(sd / "manifest.json", "w"), ensure_ascii=False)


SRC = "20261202-090000-01-song"
src_codes = [100 + i % 400 for i in range(40 * FPS)]   # forty seconds
write_take(SRC, src_codes, {"abc_seed": 4242, "score_planned": True, "preset": "Music · to 8:00", "preset_changed": False})
write_set(out / SRC, SET, 40.0, 1.0)
OLD = "20261120-090000-01-before3156"                  # a take made before 3156: no abc_seed, no preset
write_take(OLD, src_codes)
write_set(out / OLD, "derived/stems-four", 40.0, 1.0, eng=None, mode="four")

# ------------------------------------------------------------------ the stand-in engine (test_section_chain.py's)
E = {"n": 0, "sent": [], "jobs": {}, "hold": set(), "short": False, "holdall": False}


def engine(path, body=None):
    if path == "/synth":
        E["n"] += 1
        jid, name = f"job{E['n']}", time.strftime("%Y%m%d-%H%M%S") + f"-{E['n']:03d}-made"
        if body.get("semantic_tokens"):
            toks = [int(x) for x in body["semantic_tokens"].split(",")]
        else:
            keep = [int(x) for x in str(body.get("semantic_keep") or "").split(",") if x]
            n = round(body["duration"] * FPS)
            toks = keep + [10000 * E["n"] + i % 500 for i in range(max(0, n - len(keep)))]
        secs = len(toks) / FPS - (0.3 if E["short"] and body.get("semantic_tokens") else 0)
        write_take(name, toks, dict(body, semantic_tokens=",".join(map(str, toks))), seconds=secs)
        E["sent"].append(dict(body, _name=name, _job=jid))
        E["jobs"][jid] = {"name": name, "polls": 0, "status": "running"}
        return {"id": jid}
    if path.startswith("/job?id="):
        jid = path.split("=", 1)[1].split("&")[0]
        j = E["jobs"].get(jid)
        if "&cancel=1" in path:
            if j:
                j["status"] = "cancelled"
            return {"ok": True}
        if not j:
            raise urllib.error.HTTPError("http://engine", 404, "x", {}, io.BytesIO(b"{}"))
        j["polls"] += 1
        if j["status"] == "running" and not E["holdall"] and jid not in E["hold"] and j["polls"] >= 2:
            j["status"] = "done"
        return {"status": j["status"], "takes": [j["name"]] if j["status"] == "done" else []}
    raise AssertionError(path)


class Col:
    posted = []

    @staticmethod
    def load(cfg):
        return {"workspaces": {"Songs": [SRC, OLD]}, "locks": {}}

    @staticmethod
    def frozen_ws(d, w):
        return False

    @staticmethod
    def collection_post(cfg, outputs, body):
        Col.posted.append(body)


TRASHED = []


def do_trash(names):
    for n in names:
        if (out / n).is_dir():
            shutil.move(str(out / n), str(trash / n))
        TRASHED.append(n)


# ------------------------------------------------------------------ the stand-in split: as stems_async answers (queued, then the set's manifest)
S = {"calls": [], "busy": 0, "seen": {}}


def stems(name, mode, source="", hw="", engines=""):
    S["calls"].append((name, mode, source, hw, engines))
    eng = stem_engines.parse(engines, mode)
    did = f"stems-{mode}" + stem_engines.suffix(eng)
    d = out / name
    if (d / "derived" / did / "manifest.json").is_file():
        return json.load(open(d / "derived" / did / "manifest.json"))
    if S["busy"] and hw != "cpu":
        S["busy"] -= 1
        return {"status": "failed", "error": "no card can take this now (it needs 8000 MB)", "busy": {"cpu": True, "kind": "stems"}}
    S["seen"][name] = S["seen"].get(name, 0) + 1
    if S["seen"][name] < 2:
        return {"status": "queued", "kind": "stems", "id": did}
    secs = sf.info(str(d / "audio.wav")).frames / SR
    write_set(d, "derived/" + did, secs, 1.7, eng=eng, mode=mode)
    return json.load(open(d / "derived" / did / "manifest.json"))


FROZEN = set()
section.setup(outputs=out, engine=engine, say=lambda s: None, frozen=lambda: FROZEN, trash=do_trash, collection=Col, config_dir=lambda: root,
              cpu=threading.Lock(), take_dir=lambda n: out / n, takeedit=takeedit, cache=root / "cache", yield_arc=lambda why: None)
section.CHAIN.update(poll=0.01, full_every=0.05, away_for=0.5, lost=2)
SAID = []
rs.setup(outputs=out, section=section, stems=stems, say=SAID.append, trash=do_trash, derived_delete=derived_trash.delete, cache=root / "cache",
         frozen=lambda: FROZEN)
rs.RUN["poll"] = 0.01


def wait(jid, t=60):
    end = time.time() + t
    while time.time() < end:
        if not rs._running(jid=jid):
            break
        time.sleep(0.02)
    return rs.state(rs._load(jid)["name"], jid)["jobs"][0]


def refused(what, body, needle):
    try:
        r = rs.start(body)
        check("refused: " + what, False, r)
    except ValueError as e:
        check(f"refused: {what} («{str(e)[:90]}»)", needle in str(e), e)


line = {"name": SRC, "set": SET, "op": "line", "a": 10.0, "b": 16.0, "lines": [10.6, 15.4], "section": "Verse 1 · line 2", "versions": 3}

print("refused before anything is sung, in the chain's own words")
IMP = "20261202-091000-01-import-song"
d = out / IMP
d.mkdir()
json.dump({"title": "x", "style": "imported: x.mp3", "lyrics": "", "cot": "off", "imported": {"file": "x.mp3"}}, open(d / "request.json", "w"))
sf.write(str(d / "audio.wav"), np.zeros((40 * SR, 2)), SR)
write_set(d, SET, 40.0, 1.0)
refused("an import", dict(line, name=IMP), "no request kept: an imported take cannot be sung anew")
MID = "20261202-091100-01-import-song-mid"             # HERESY 3118: a MIDI file's take is an import (import_track) with its parts as its set
d = out / MID
d.mkdir()
json.dump({"title": "m", "style": "imported: song.wav", "lyrics": "", "cot": "off", "imported": {"file": "song.wav"}}, open(d / "request.json", "w"))
refused("a MIDI file's take", dict(line, name=MID), "no request kept: an imported take cannot be sung anew")
NOREQ = "20261202-091200-01-bare"
(out / NOREQ).mkdir()
refused("a take with no request kept", dict(line, name=NOREQ), "no request kept")
PROJ = "20261202-091300-01-project-mine"               # HERESY 3123: a DAW project
d = out / PROJ
d.mkdir()
json.dump({"title": "p", "style": "DAW project", "lyrics": "", "instrumental": False, "project": {"bpm": 120, "num": 4, "den": 4}}, open(d / "request.json", "w"))
refused("a DAW project", dict(line, name=PROJ, set="derived/stems-project"), "this take kept no music codes")
NOCODES = "20261202-091400-01-nocodes"
write_take(NOCODES, [])
refused("a take with no music codes", dict(line, name=NOCODES), "this take kept no music codes")
EDT = "20261202-091500-01-edited"
write_take(EDT, src_codes, {"edited": {"op": "crop"}})
refused("an edited take", dict(line, name=EDT), "keeps its source's whole stream of codes")
for op in ("once", "interlude", "extend", "insert", "remove", "copy", "from"):
    refused(f"op={op}, a length-changing edit", dict(line, op=op), "is made in the Musician's Section editor")
refused("an op not known", dict(line, op="shout"), "op: line, replace or window")
refused("a stretch under two seconds", dict(line, a=10.0, b=11.5, lines=None), "two seconds at least")
refused("a stretch past the take's end", dict(line, a=38.0, b=44.0, lines=None), "inside the take")
refused("its heard lines outside its cut", dict(line, lines=[9.0, 15.0]), "heard lines must lie inside its cut")
refused("four versions", dict(line, versions=4), "one version to three")
DBZ = SET + "-20261201-100000"
write_set(out / SRC, DBZ, 40.0, 1.0, source="derived/debuzz-1/audio.flac")
refused("a set split from another file of the tree", dict(line, set=DBZ), "not from the take")
shutil.rmtree(out / SRC / DBZ)
refused("a set that is not there", dict(line, set="derived/stems-six"), "no such set")
refused("a set path out of the tree", dict(line, set="../x"), "a set of stems of the take")
FROZEN.add(SRC)
refused("a frozen take", line, "frozen")
FROZEN.clear()
refused("a line the lyrics have not", dict(line, row=9, words="x"), "no sung line 10")
refused("an empty line", dict(line, row=1, words="  "), "The line is empty")
check("nothing was sent to the engine, no split asked", E["n"] == 0 and not S["calls"], (E["n"], S["calls"]))

print("one job, three versions of a line with its words changed")
code, r = rs.start(dict(line, row=1, words="the second light"))
check("202 with one job id and the letters A, B, C", code == 202 and r["versions"] == ["A", "B", "C"] and rs.JOB_RE.fullmatch(r["id"]), (code, r))
jid = r["id"]
check("/health's list has it while it runs", any(x["id"] == jid for x in rs.live()), rs.live())
code2, r2 = rs.start(line)
check("a second press while it runs: 409 with the running job's id", code2 == 409 and r2["id"] == jid, (code2, r2))
st = wait(jid)
check("the job done, every version done", st["status"] == "done" and [v["status"] for v in st["versions"]] == ["done"] * 3, st)
check("/health's list empty after it", not rs.live(), rs.live())
vs = st["versions"]
check("each version's length within 0.05 s of the take's, its rate the same", all(abs(v["seconds"] - 40.0) < 0.05 and v["rate"] == SR for v in vs), vs)
check("each child split as the DAW's set is named (" + SET.split("/")[1] + ")", all(v["split"] == SET for v in vs), [v.get("split") for v in vs])
check("  by the set's engines, the take itself the source, no card asked away from the user's choice",
      all(c[1] == "eight" and c[2] == "" and stem_engines.parse(c[4], "eight") == ENG for c in S["calls"]), S["calls"])
check("  its engines in words", vs[0]["engines"] == stem_engines.label("eight", ENG), vs[0].get("engines"))
drafts = [b for b in E["sent"] if b.get("semantic_keep")]
reps = [b for b in E["sent"] if b.get("semantic_tokens")]
check("three drafts and three replays, one take each", len(drafts) == 3 and len(reps) == 3, (len(drafts), len(reps)))
check("each draft keeps the codes before the cut (10.0 s) and sings on the new words", all(len(b["semantic_keep"].split(",")) == 10 * FPS and
      "the second light" in b["lyrics"] and "the second line" not in b["lyrics"] for b in drafts), [b["lyrics"] for b in drafts])
check("  the rest of the lyrics as they were, the direction kept", all(b["lyrics"] == LYR.replace("the second line", "the second light") for b in drafts))
check("  each its own music seed", len({b["lm_seed"] for b in drafts}) == 3 and all(b["lm_seed"] != 5000 for b in drafts), [b["lm_seed"] for b in drafts])
check("  the take's own adapters, as they are", all(b["loras"] == [{"id": "voice/mine.gguf", "ar": 0.8, "nar": 0.6}] for b in drafts))
check("  HERESY 3156: its abc_seed, its preset carried as the take has them", all(b.get("abc_seed") == 4242 and b.get("preset") == "Music · to 8:00" for b in drafts))
check("each replay the take's own sound seed and its parent", all(b["seed"] == 777 and b["parent"] == SRC for b in reps), [(b.get("seed"), b.get("parent")) for b in reps])
check("  the length unchanged: the replay's stream the take's (40 s)", all(len(b["semantic_tokens"].split(",")) == len(src_codes) for b in reps))
check("  outside the cut, the take's own codes", all(b["semantic_tokens"].split(",")[:10 * FPS] == list(map(str, src_codes[:10 * FPS])) and
                                                         b["semantic_tokens"].split(",")[16 * FPS:] == list(map(str, src_codes[16 * FPS:])) for b in reps))
check("each version's seed read from its take", all(isinstance(v.get("seed"), int) for v in vs), [v.get("seed") for v in vs])

print("its stems beside the set, versions of the same lanes")
d = out / SRC
for v in vs:
    m = json.load(open(d / "derived" / v["branch"] / "manifest.json"))
    ok = m["kind"] == "resing" and m["source"] == SET and m["child"] == v["take"] and m["a"] == 10.0 and m["b"] == 16.0 and m["voice"] == ["lead_vocal", "backing_vocals"]
    linked = all((d / f["path"]).stat().st_ino == (out / v["take"] / SET / f["file"]).stat().st_ino for f in m["files"])
    check(f"{v['branch']}: a branch of the set, its files the child's own (hard links), each naming its stem", ok and linked and len(m["files"]) == len(STEMS), m)
check("its parent in the tree is the set (derived_trash's parent)", derived_trash._parent(m) == Path(SET).name)
derived = [json.load(open(p)) for p in sorted((d / "derived").glob("*/manifest.json"))]
info = daw_kit.set_info(d, SET, derived)
lanes = {s["name"]: s for s in info["strips"]}
lab = lambda n: [x["label"] for x in lanes[n]["versions"]]   # noqa: E731
want = ["re-sung A · 0:10–0:16", "re-sung B · 0:10–0:16", "re-sung C · 0:10–0:16"]
check("daw.set_info: Lead Vocal and Backing list «re-sung A/B/C · 0:10–0:16»", lab("lead_vocal")[1:] == want and lab("backing_vocals")[1:] == want, lab("lead_vocal"))
check("  the band's lanes list them too, versions no mix plays until chosen (the critic's correction of 02.12)", lab("drums")[1:] == want and lab("bass")[1:] == want, lab("drums"))
check("  the lane's own («as split») first, so nothing plays them by default", all(lanes[n]["versions"][0]["path"] == f"{SET}/{n}.flac" for n in STEMS))
check("  each version's path the branch's file", lanes["lead_vocal"]["versions"][1]["path"] == vs[0]["paths"]["lead_vocal"], (lanes["lead_vocal"]["versions"][1], vs[0]["paths"]))

print("a child of another length: refused by the same rule")
E["short"] = True
code, r = rs.start(dict(line, versions=1, name=SRC))
st2 = wait(r["id"])
E["short"] = False
v2 = st2["versions"][0]
check("its version failed in words, nothing laid beside the set", v2["status"] == "failed" and "not a version of its lanes" in v2["error"] and not v2.get("branch"), v2)
derived = [json.load(open(p)) for p in sorted((d / "derived").glob("*/manifest.json"))]
check("  daw.set_info lists the three as before", [x["label"] for x in daw_kit.set_info(d, SET, derived)["strips"][0]["versions"]][1:] == want)
child = v2["take"]
cd = out / child
write_set(cd, SET, 39.7, 1.9)                         # its stems laid beside the set by hand: set_info's own ±0.05 s rule keeps them out
os_b = d / "derived" / "resing-hand"
os_b.mkdir()
json.dump({"id": "resing-hand", "kind": "resing", "source": SET, "label": "by hand", "files": [{"name": "by hand", "file": "lead_vocal.flac",
           "path": "derived/resing-hand/lead_vocal.flac", "source": f"{SET}/lead_vocal.flac"}]}, open(os_b / "manifest.json", "w"))
shutil.copy(cd / SET / "lead_vocal.flac", os_b / "lead_vocal.flac")
derived = [json.load(open(p)) for p in sorted((d / "derived").glob("*/manifest.json"))]
check("  a 39.7 s stem laid beside it by hand: set_info refuses it as a version (±0.05 s, as for every version)",
      "by hand" not in [x["label"] for x in daw_kit.set_info(d, SET, derived)["strips"][0]["versions"]])
shutil.rmtree(os_b)

print("the weave: the stretch alone, on the voice's lane")
x = sf.read(str(d / SET / "lead_vocal.flac"), always_2d=True)[0].T
y = sf.read(str(d / vs[1]["paths"]["lead_vocal"]), always_2d=True)[0].T
others = [(n, sf.read(str(d / SET / (n + ".flac")), always_2d=True)[0].T) for n in STEMS if n != "lead_vocal"]
mix0 = {"schema": dm.SCHEMA, "strips": {"lead_vocal": {"gain_db": -1.5}, "drums": {"gain_db": 2.0, "pan": -0.2}}}
mix1 = json.loads(json.dumps(mix0))
mix1["strips"]["lead_vocal"]["edits"] = [{"op": "copy", "a": 10.0, "b": 16.0, "to": 10.0, "path": vs[1]["paths"]["lead_vocal"]}]
c0, _r, _p = dm.render(SR, [("lead_vocal", x)] + others, mix0)
c1, rep, _p = dm.render(SR, [("lead_vocal", x)] + others, mix1, alts={"lead_vocal": {vs[1]["paths"]["lead_vocal"]: y}})
diff = np.abs(c1 - c0)
out_i = np.r_[0:int((10.0 - 0.01) * SR), int((16.0 + 0.01) * SR):c0.shape[1]]
peak = diff[:, out_i].max()
check("outside [a − 10 ms, b + 10 ms] the mix is the same (≤ −120 dBFS)", peak <= 1e-6, 20 * np.log10(max(peak, 1e-12)))
check("  inside it the version sounds", diff[:, int(11 * SR):int(15 * SR)].max() > 0.01)
check("  the mix's keys but the lane's edits unchanged", {k: v for k, v in mix1["strips"]["lead_vocal"].items() if k != "edits"} == mix0["strips"]["lead_vocal"]
      and mix1["strips"]["drums"] == mix0["strips"]["drums"])
check("  comp_paths names the version for whoever loads it", dm.comp_paths(mix1) == {"lead_vocal": [vs[1]["paths"]["lead_vocal"]]})

print("keep, discard, more")
code, k = rs.keep(jid, "B")
kv = {v["v"]: v for v in k["jobs"][0]["versions"]}
check("Keep B: B kept, A and C to the trash", code == 200 and kv["B"]["status"] == "kept" and kv["A"]["status"] == "trashed" and kv["C"]["status"] == "trashed", kv)
check("  their takes in the takes' trash, B's take still here", vs[0]["take"] in TRASHED and vs[2]["take"] in TRASHED and (out / vs[1]["take"]).is_dir(), TRASHED)
check("  their branches in the take's trash of branches, B's still beside the set",
      not (d / "derived" / vs[0]["branch"]).exists() and (d / "derived" / ".trash" / vs[0]["branch"]).is_dir() and (d / "derived" / vs[1]["branch"]).is_dir())
check("  B's stems still sound: hard links outlive the trash of A's take", sf.info(str(d / vs[1]["paths"]["lead_vocal"])).frames == 40 * SR)
code, r = rs.start({"more": jid, "versions": 2})
check("«2 more versions»: the same stretch, D and E, in the same job (the page follows it)", code == 202 and r["versions"] == ["D", "E"] and r["id"] == jid, r)
st3 = wait(r["id"])
check("  both made, their words the job's", st3["status"] == "done" and E["sent"][-2]["lyrics"] == LYR.replace("the second line", "the second light"), st3["status"])
check("  the job lists A to E: B kept, A and C in the trash as they were, D and E made", {v["v"]: v["status"] for v in st3["versions"]}
      == {"A": "trashed", "B": "kept", "C": "trashed", "D": "done", "E": "done"}, [(v["v"], v["status"]) for v in st3["versions"]])
n0 = len(TRASHED)
code, dd = rs.discard(r["id"])
check("Cancel all reaches D and E: both to the trash, B kept before stays kept", code == 200 and dd["jobs"][0]["status"] == "discarded" and len(TRASHED) == n0 + 2
      and {v["v"]: v["status"] for v in dd["jobs"][0]["versions"]} == {"A": "trashed", "B": "kept", "C": "trashed", "D": "trashed", "E": "trashed"}, dd)

print("Stop and resume; a busy split resumed on the processor")
before = E["n"]
E["holdall"] = True
code, r = rs.start(dict(line, versions=2, op="replace", lines=None, section="Chorus"))
sj = r["id"]
for _ in range(500):
    if E["n"] > before:
        break
    time.sleep(0.01)
time.sleep(0.1)
code, s = rs.start({"stop": sj})
st4 = wait(sj)
check("Stop: the job cancelled, its chain stopped at its step", code == 200 and st4["status"] == "cancelled" and st4["versions"][0]["status"] == "cancelled", st4)
E["holdall"] = False
S["busy"] = 1
code, r = rs.start({"resume": sj})
st5 = wait(sj)
check("resume: the chain resumed; its split refused for busy cards, said with the offer", code == 202 and st5["versions"][0]["status"] == "failed"
      and "no card" in st5["versions"][0]["error"] and st5["versions"][0].get("busy", {}).get("cpu") is True, st5["versions"])
sent = len(E["sent"])
code, r = rs.start({"resume": sj, "hw": "cpu"})
st6 = wait(sj)
check("resume on the processor: both versions made, the first not sung again", st6["status"] == "done" and all(v["status"] == "done" for v in st6["versions"])
      and len(E["sent"]) == sent and S["calls"][-1][3] == "cpu", (st6, len(E["sent"]) - sent))
print("a window: the chain's replace over the dragged stretch")
code, r = rs.start(dict(line, versions=1, op="window", lines=None, section=""))
st7 = wait(r["id"])
check("  made, its section «window 0:10–0:16»", st7["status"] == "done" and st7["section"] == "window 0:10–0:16" and "window 0:10" in E["sent"][-1]["title"], (st7["section"], E["sent"][-1]["title"]))

print("a take from before 3156: no abc_seed, no preset, sung as it was")
code, r = rs.start({"name": OLD, "set": "derived/stems-four", "op": "replace", "a": 20.0, "b": 26.0, "versions": 1})
st8 = wait(r["id"])
dr = [b for b in E["sent"] if b.get("semantic_keep")][-1]
check("made, its split «stems-four», no abc_seed nor preset in its draft", st8["status"] == "done" and st8["versions"][0]["split"] == "derived/stems-four"
      and "abc_seed" not in dr and "preset" not in dr, (st8, sorted(dr)))

print("the ledger, as the page reads it after a restart of the lab")
rs.LIVE.clear()
led = rs._load(sj)
led["status"] = "running"
rs._save(led)
got = rs.state(SRC, sj)["jobs"][0]
check("a job left running is said «cut»", got["status"] == "cut", got["status"])
check("state(name): the take's jobs newest first (the more in its job), the other take's not", [j["name"] for j in rs.state(SRC)["jobs"]] == [SRC] * 4 and rs.state(OLD)["jobs"][0]["name"] == OLD,
      [j["id"] for j in rs.state(SRC)["jobs"]])

print("the ledgers: a GET reads only its take's, and a take keeps its newest ten")
reads, orig_rt = [], Path.read_text


def counted(self, *a, **k):
    if self.parent == rs._ldir():
        reads.append(self.stem)
    return orig_rt(self, *a, **k)


Path.read_text = counted
try:
    rs.state(OLD)
finally:
    Path.read_text = orig_rt
check("state(name) reads no ledger of another take", reads and all(rs._index().get(k) == OLD for k in reads), (reads, [rs._index().get(k) for k in reads]))
for i in range(12):
    rs._save({"id": f"20200101-0000{i:02d}-1000", "name": "prune-me", "status": "done", "versions": []})
rs._prune("prune-me")
left = sorted(k for k, n in rs._index().items() if n == "prune-me")
check("a take's ledgers past its newest ten are pruned, files and index", left == [f"20200101-0000{i:02d}-1000" for i in range(2, 12)]
      and sorted(p.stem for p in rs._ldir().glob("2020*.json")) == left, left)
rs.INDEX["dir"] = None
check("the index read again from the folder agrees", sorted(k for k, n in rs._index().items() if n == "prune-me") == left)

print("G1-2: each version heard by Whisper on its own voice stem (a stand-in Whisper)")
check("before Whisper is given (a section with no lines known): every version made is «not checked», never «passed»",
      all((v.get("words") or {}).get("status") == "not checked" and (v.get("words") or {}).get("why") in ("no_lines", "no_whisper") for v in st6["versions"]),
      [v.get("words") for v in st6["versions"]])
HEARD = {}


def hear(path, a, b, lyrics):
    """the stand-in: what «Whisper» hears of a version, by its letter (its branch's folder resing-ID-V)"""
    HEARD.setdefault("asked", []).append((Path(path).parent.name, Path(path).name, a, b))
    v = Path(path).parent.name.rsplit("-", 1)[-1]
    got = HEARD.get(v, "")
    if isinstance(got, Exception):
        raise got
    return got


rs.P["hear"] = hear
HEARD.update(A="The second light!", B="la la la", C="")
code, r = rs.start(dict(line, row=1, words="the second light"))
g1 = wait(r["id"])
gw = {v["v"]: v.get("words") or {} for v in g1["versions"]}
check("all three made (a flag never fails a version)", g1["status"] == "done" and [v["status"] for v in g1["versions"]] == ["done"] * 3, g1)
check("each heard on its lead vocal over the stretch (10–16 s), the voice stem of its own branch",
      sorted(x[0][-1] for x in HEARD["asked"][-3:]) == ["A", "B", "C"] and all(x[1] == "lead_vocal.flac" and x[2] == 10.0 and x[3] == 16.0 for x in HEARD["asked"][-3:]), HEARD["asked"][-3:])
check("A sang the new words (case and punctuation aside): passed", gw["A"].get("status") == "passed" and gw["A"].get("said") == "sang its words", gw["A"])
check("B sang other words: flagged «did not sing: «the second light»» in GET /daw/resing", gw["B"].get("status") == "flagged"
      and gw["B"].get("missing") == ["the second light"] and gw["B"].get("said") == "did not sing: «the second light»", gw["B"])
check("C, Whisper deaf on its singing (no words heard): «not checked», never «passed»", gw["C"].get("status") == "not checked" and gw["C"].get("why") == "deaf"
      and "passed" not in json.dumps(gw["C"]), gw["C"])
HEARD.update(A="la la la", B=RuntimeError("Whisper large-v3 is not in this Studio yet"))
code, r = rs.start(dict(line, op="replace", lines=None, section="Chorus", versions=2, a=20.0, b=28.0, expect=["la la la", "and so the light"]))
g2 = wait(r["id"])
gw = {v["v"]: v.get("words") or {} for v in g2["versions"]}
check("a section, its lines sent by the page: A sang one of two, flagged for the other", gw["A"].get("status") == "flagged" and gw["A"].get("missing") == ["and so the light"], gw["A"])
check("  B, Whisper failing: «not checked», its reason said, the version still made", gw["B"].get("status") == "not checked" and gw["B"].get("why") == "failed"
      and "not in this Studio" in gw["B"].get("said", "") and g2["versions"][1]["status"] == "done", gw["B"])
HEARD.update(A="and so the light la la la")
(root / "cache").mkdir(exist_ok=True)
json.dump({"rows": [{"text": "the first line", "start": 2.0, "end": 5.0}, {"text": "la la la", "start": 30.5, "end": 32.0},
                    {"text": "and so the light", "start": 32.2, "end": 34.5}, {"text": "(softly)", "start": 34.6, "end": 35.0}]},
          open(root / "cache" / f"{SRC}.timing.json", "w"))
code, r = rs.start(dict(line, op="window", lines=None, section="", versions=1, a=30.0, b=36.0))
g3 = wait(r["id"])
w3 = g3["versions"][0].get("words") or {}
check("a window with no lines sent: the take's own timing gives the lines inside it, both heard: passed", w3.get("status") == "passed", w3)
(root / "cache" / f"{SRC}.timing.json").unlink()
code, r = rs.start(dict(line, op="window", lines=None, section="", versions=1, a=30.0, b=36.0))
g4 = wait(r["id"])
w4 = g4["versions"][0].get("words") or {}
check("  no timing and no lines sent: «not checked» (no lines known), Whisper not even asked", w4.get("status") == "not checked" and w4.get("why") == "no_lines", w4)
refused("expect not a list of lines", dict(line, expect="la la"), "expect: the stretch's lines")
HEARD.update(C="", D="la la la and so the light")
code, r = rs.start({"more": g2["id"], "versions": 2})
g5 = wait(r["id"])
gw = {v["v"]: v.get("words") or {} for v in g5["versions"]}
check("«2 more versions» (C, D) heard against the job's own lines: C deaf, not checked; D sang both, passed", gw.get("C", {}).get("status") == "not checked"
      and gw.get("D", {}).get("status") == "passed" and gw["A"].get("status") == "flagged", gw)
print("G1-2, the verifier's follow-up: lines with no words to listen for are never «passed»; Chinese and Japanese heard sign by sign")
HEARD.update(A="Thank you.", B="la la la something else")
asked = len(HEARD["asked"])
code, r = rs.start(dict(line, op="replace", lines=None, section="Bridge", versions=2, a=20.0, b=28.0, expect=["(ooh, ooh)", "[instrumental]"]))
g6 = wait(r["id"])
gw = {v["v"]: v.get("words") or {} for v in g6["versions"]}
check("only «(ooh, ooh)» and «[instrumental]» sent, Whisper hearing «Thank you.»: «not checked» (no words to listen for), never «passed», Whisper not asked",
      all(w.get("status") == "not checked" and w.get("why") == "no_words" and "(ooh, ooh)" in w.get("said", "") for w in gw.values()) and len(HEARD["asked"]) == asked, (gw, HEARD["asked"][asked:]))
code, r = rs.start(dict(line, row=1, words="(ooh, ooh)", versions=1))
g7 = wait(r["id"])
w7 = g7["versions"][0].get("words") or {}
check("a line re-sung as «(ooh, ooh)» (an empty one is refused by the chain): «not checked», not «sang its words»", w7.get("status") == "not checked" and w7.get("why") == "no_words", w7)
code, r = rs.start(dict(line, op="replace", lines=None, section="Bridge", versions=1, a=20.0, b=28.0, expect=["(ooh, ooh)", "and so the light"]))
g8 = wait(r["id"])
w8 = g8["versions"][0].get("words") or {}
check("  a line of words beside «(ooh, ooh)»: the words are looked for, «Thank you.» flagged for «and so the light» alone", w8.get("status") == "flagged" and w8.get("missing") == ["and so the light"], w8)
HEARD.update(A="我爱你中国亲爱的母亲", B="今天天气很好")
code, r = rs.start(dict(line, op="replace", lines=None, section="Chorus", versions=2, a=20.0, b=28.0, expect=["我爱你中国", "亲爱的母亲"]))
g9 = wait(r["id"])
gw = {v["v"]: v.get("words") or {} for v in g9["versions"]}
check("Chinese: two lines heard run together in one segment, no comma: passed; other words: flagged for both", gw["A"].get("status") == "passed"
      and gw["B"].get("status") == "flagged" and gw["B"].get("missing") == ["我爱你中国", "亲爱的母亲"], gw)
HEARD.update(A="さくらさくらやよいの空は")
code, r = rs.start(dict(line, op="replace", lines=None, section="Chorus", versions=1, a=20.0, b=28.0, expect=["さくら さくら", "やよいの空は"]))
g10 = wait(r["id"])
w10 = g10["versions"][0].get("words") or {}
check("Japanese: «さくら さくら» and «やよいの空は» heard as one run: passed", w10.get("status") == "passed", w10)
check("the words of a line: Chinese and Japanese sign by sign, the rest by spaces, parentheses and tags left out", rs._toks("我爱你 (ooh) [x] Love さくら") == ["我", "爱", "你", "love", "さ", "く", "ら"],
      rs._toks("我爱你 (ooh) [x] Love さくら"))
rs.P.pop("hear", None)

shutil.rmtree(root, ignore_errors=True)
print("test_daw_resing:", "FAILED " + ", ".join(bad) if bad else "all passed")
sys.exit(1 if bad else 0)
