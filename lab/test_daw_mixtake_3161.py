"""HERESY 3161 · 3160 (the DAW follow-ups of 02.12.2026: «a "as a separate take" checkbox in Mix for an ordinary take»; «the mix take's title in the
page's language («· сведение N»)»): the DAW's Mix of an ordinary take makes a branch of its tree and never touches the take; asked (take), the mix is a
take of its own as well: its sound the mix, the take its parent («what»: mix), its request saying from which take and mix (take_mix) with the take's
style, lyrics and instrumental along, the take's realm written on it, filed where the take stands, its Library kind «dawmix», its number among the
take's mixes that became takes. Its title comes in the page's words (mix_title: the page's «{0} · mix {1}», Russian «{0} · сведение {1}»), English
when the page sends none or a form that is not one; a project's mix (3123) the same, and «take» changes nothing there (its mix always is one). In a
temporary Studio (lab.py loaded with its outputs and user folders elsewhere), on the processor, no card, never Viktor's Library.
    .venv/bin/python lab/test_daw_mixtake_3161.py"""
import importlib.util
import io
import json
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
import soundfile as sf

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
os.environ["CUDA_VISIBLE_DEVICES"] = ""
import collection  # noqa: E402
import daw_project as dp  # noqa: E402

bad, n_ok = [], 0


def check(what, ok, got=""):
    global n_ok
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:600] + ")"))
    if ok:
        n_ok += 1
    else:
        bad.append(what)


tmp = Path(tempfile.mkdtemp(prefix="dawmixtake-"))
spec = importlib.util.spec_from_file_location("lab_under_test", HERE / "lab.py")
lab = importlib.util.module_from_spec(spec)
_reader = sys.modules.get("reader")
sys.modules["reader"] = None                           # the lab imported without its Reader: its setup never points the Reader at the real kit
try:
    spec.loader.exec_module(lab)
finally:
    if _reader is not None:
        sys.modules["reader"] = _reader
    else:
        sys.modules.pop("reader", None)
lab.OUTPUTS = tmp / "outputs"
lab.OUTPUTS.mkdir(parents=True)
lab.USER_DIR = tmp / "user"
lab.USER_DIR.mkdir(parents=True)
(lab.USER_DIR / "settings.json").write_text("{}")
lab.ACT_FILE = tmp / "lab-activity.jsonl"
OUT = lab.OUTPUTS
SR, SECS = 48000, 4.0
N = int(SR * SECS)
t = np.arange(N) / SR


def take(name, title, realm="creator", req=None):
    """A take of the Library with a set of two stems (derived/stems-two) whose sum is its sound."""
    d = OUT / name
    sd = d / "derived" / "stems-two"
    sd.mkdir(parents=True)
    a = 0.3 * np.sin(2 * np.pi * 220 * t)
    b = 0.2 * np.sin(2 * np.pi * 55 * t)
    for n, x in (("vocals", a), ("bass", b)):
        sf.write(str(sd / f"{n}.flac"), np.stack([x, x], axis=1).astype(np.float32), SR, subtype="PCM_24")
    sf.write(str(d / "audio.wav"), np.stack([a + b, a + b], axis=1).astype(np.float32), SR, subtype="PCM_24")
    json.dump({"kind": "stems", "mode": "vocals", "source": "the take", "created": "2026-12-02 10:00", "files": [{"name": "vocals", "file": "vocals.flac"}, {"name": "bass", "file": "bass.flac"}]},
              open(sd / "manifest.json", "w", encoding="utf-8"))
    json.dump({"title": title, "created": int(time.time()), "seconds": SECS, "format": "wav24", "favorite": False, "truncated": False, "render_seconds": 10,
               "song": 0, "variation": 0, "provided_score": False, "model": "YuE2-RS-FTW-4.6B", "realm": realm}, open(d / "meta.json", "w", encoding="utf-8"))
    json.dump(req or {"title": title, "style": "dark synthwave, 100 BPM", "lyrics": "[Verse]\nneon rain on the glass", "instrumental": False, "lm_seed": 4100, "seed": 7,
                      "semantic_tokens": "1,2,3"}, open(d / "request.json", "w", encoding="utf-8"), ensure_ascii=False)
    return d


def mix_of(name, rel, as_take=False, fmt="", mix=None):
    job = lab.daw_async(name, rel, mix or {"schema": "ruach.mix/1", "strips": {"bass": {"gain_db": -3}}}, {}, False, as_take, fmt)
    man, t0, d = None, time.time(), OUT / name
    while time.time() - t0 < 300:
        p = d / "derived" / job["id"] / "manifest.json"
        if p.is_file():
            man = json.load(open(p, encoding="utf-8"))
            break
        with lab.jobs_lock:
            jj = lab.jobs.get(f"daw:{name}:{job['id']}")
        if jj and jj.get("status") == "failed":
            break
        time.sleep(0.3)
    time.sleep(1.1)                                    # the next mix's stamp a second later (its branch is named by the second)
    return job, man


try:
    print("the title in the page's words (daw_project.mix_title)")
    check("the page's Russian form: «Song · сведение 3»", dp.mix_title("{0} · сведение {1}", "Song", 3) == "Song · сведение 3", dp.mix_title("{0} · сведение {1}", "Song", 3))
    check("no form (a page from before) and a form without both, with a line break or too long: the English «Song · mix 2»",
          all(dp.mix_title(f, "Song", 2) == "Song · mix 2" for f in ("", None, "{0} mix", "{1} {1} {0}", "{0}\n{1}", "{0} " + "x" * 70 + " {1}")),
          [dp.mix_title(f, "Song", 2) for f in ("", "{0} mix", "{0}\n{1}")])
    check("the number before the title where a language puts it so; a title holding «{1}» itself kept as written",
          dp.mix_title("{1}. {0}", "Song", 4) == "4. Song" and dp.mix_title("{0} · mix {1}", "A {1} B", 5) == "A {1} B · mix 5", dp.mix_title("{0} · mix {1}", "A {1} B", 5))

    print("an ordinary take: Mix a branch, the take untouched")
    T = "20261202-100000-song-a"
    td = take(T, "Song A")
    before = (td / "audio.wav").read_bytes()
    collection.collection_post(lab.config_dir(), OUT, {"op": "ws-create", "workspace": "Songs"})
    collection.collection_post(lab.config_dir(), OUT, {"op": "ws-add", "workspace": "Songs", "names": [T]})
    j0, m0 = mix_of(T, "derived/stems-two")
    check("unasked: the mix lands as a branch of its tree and nothing more (no take, no word of one); the job says no as_take",
          bool(m0) and m0.get("kind") == "daw" and "take" not in m0 and "take_error" not in m0 and "as_take" not in j0 and len([p for p in OUT.iterdir() if "-mix-" in p.name]) == 0,
          (j0, {k: (m0 or {}).get(k) for k in ("kind", "take", "take_error")}))

    print("asked as a take of its own, in Russian")
    j1, m1 = mix_of(T, "derived/stems-two", True, "{0} · сведение {1}")
    tk = (m1 or {}).get("take") or {}
    check("asked: the job says as_take; the mix lands in the tree and beside it a take «Song A · сведение 1», filed into Songs where the take stands",
          j1.get("as_take") is True and bool(m1) and tk.get("title") == "Song A · сведение 1" and tk.get("workspaces") == ["Songs"] and "take_error" not in m1,
          (j1, {k: (m1 or {}).get(k) for k in ("take", "take_error")}))
    if tk.get("name"):
        md = OUT / tk["name"]
        mreq = json.load(open(md / "request.json", encoding="utf-8"))
        mmeta = json.load(open(md / "meta.json", encoding="utf-8"))
        mx, _ = sf.read(str(td / m1["files"][0]["path"]), always_2d=True)
        ta, sr2 = sf.read(str(md / "audio.wav"), always_2d=True)
        check("  its sound the mix itself, 48 kHz 24-bit, within 24-bit rounding; the take's own sound untouched, byte for byte",
              sr2 == 48000 and len(ta) == len(mx) and np.abs(ta - mx).max() < 2e-4 and sf.info(str(md / "audio.wav")).subtype == "PCM_24" and (td / "audio.wav").read_bytes() == before,
              (len(ta), len(mx)))
        check("  the take its parent, «what» mix, take_mix {take, title, branch}; the take's style, lyrics and instrumental along, none of its seeds or codes",
              mreq["parent"] == T and mreq["what"] == "mix" and mreq["take_mix"] == {"take": T, "title": "Song A", "branch": j1["id"]} and mreq["style"] == "dark synthwave, 100 BPM"
              and mreq["lyrics"] == "[Verse]\nneon rain on the glass" and mreq["instrumental"] is False and "lm_seed" not in mreq and "semantic_tokens" not in mreq
              and "project_mix" not in mreq, mreq)
        check("  its meta: the title, the Musician's (as the take), made by the DAW", mmeta["title"] == "Song A · сведение 1" and mmeta["realm"] == "creator" and mmeta["model"] == "daw", mmeta)
        row = collection._own_part(md)
        cat = collection.catalog(OUT, lab.config_dir())
        crow = next((x for x in cat["takes"] if x["name"] == tk["name"]), {})
        check("  the Library's row: kind «dawmix», its parent the take, in Songs", row["kind"] == "dawmix" and row["parent"] == T and "Songs" in crow.get("workspaces", []),
              (row.get("kind"), row.get("parent"), crow.get("workspaces")))
    j2, m2 = mix_of(T, "derived/stems-two", True, "{0} · mix {1}")
    check("  the next one asked «Song A · mix 2»: its number among the take's mixes that became takes (the plain mix before not counted)",
          ((m2 or {}).get("take") or {}).get("title") == "Song A · mix 2", (m2 or {}).get("take"))
    j3, m3 = mix_of(T, "derived/stems-two", True, "")
    check("  a page from before sends no words: the English «Song A · mix 3»", ((m3 or {}).get("take") or {}).get("title") == "Song A · mix 3", (m3 or {}).get("take"))

    print("a take of the Narrator's realm")
    R = "20261202-100100-reading"
    take(R, "Reading", realm="reader", req={"title": "Reading", "style": "", "lyrics": "", "reader": {"voice": "x"}})
    j4, m4 = mix_of(R, "derived/stems-two", True, "{0} · mix {1}")
    tk4 = (m4 or {}).get("take") or {}
    check("its mix as a take keeps the realm of the take it came from (the Narrator's), filed nowhere when the take stands in no workspace",
          bool(tk4.get("name")) and json.load(open(OUT / tk4["name"] / "meta.json"))["realm"] == "reader" and tk4.get("workspaces") == [], tk4)

    print("a project: its mix a take as ever, titled in the page's words")
    P = lab.daw_project.new(OUT, "Groove", {"bars": 2, "bpm": 120, "meter": "4/4"}, lab.name_rule.check)["name"]
    buf = io.BytesIO()
    sf.write(buf, np.stack([0.2 * np.sin(2 * np.pi * 330 * t)] * 2, axis=1).astype(np.float32), SR, format="WAV", subtype="PCM_16")
    lab.daw_audio_lane(P, "pad.wav", buf.getvalue())
    j5, m5 = mix_of(P, "derived/stems-project", True, "{0} · сведение {1}", {"schema": "ruach.mix/1", "strips": {}})
    tk5 = (m5 or {}).get("take") or {}
    check("a project's mix: «Groove · сведение 1», its request the project's (project_mix, not take_mix), «take» changing nothing (the job says no as_take)",
          tk5.get("title") == "Groove · сведение 1" and "as_take" not in j5 and bool(tk5.get("name"))
          and "project_mix" in json.load(open(OUT / tk5["name"] / "request.json")) and "take_mix" not in json.load(open(OUT / tk5["name"] / "request.json")), (j5, tk5))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print(f"{n_ok} passed, {len(bad)} failed" + ("" if not bad else ": " + "; ".join(bad)))
sys.exit(1 if bad else 0)
