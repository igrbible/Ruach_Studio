"""HERESY 3235 (G3-1; DAW vision 08: «Правишь ноту — Голем перерендеривает кусок»): the Forge keeps the pieces an edit did not touch.
    python3 test_daw_play_keep.py
A painted take of 40 s (keys, bass, drums and a rest only the source holds, at the Forge's stems' loudness, as test_daw_play_pieces paints it), a
version of the keys that differs from them only in 11.3–13.1 s (as a note lane writes one) and another take of the bass (a re-sing to comp from).
The session is opened through daw_play.open_session with its two workers, every piece made, then changed step by step: silence drawn on the keys,
a stretch of the other bass comped in, the keys' version swapped (their copy of 11.5–12.5 s laid at 36 s carries the change there too), and three
global changes (an EQ, a fader, the master). After each step: the pieces kept are the ones whose window (PRE before, XF and POST after) holds none
of the change, the very objects made before, each the same samples a fresh render of the new mix makes; the lab's log line says the count; and the
pieces joined as send_wav joins them are within 1e-4 (−80 dBFS) of daw_mix.render's whole of the new mix away from the seams, 2e-3 at them. A global
change keeps nothing."""
import contextlib, io, json, os, sys, tempfile, time
from pathlib import Path
import numpy as np
os.environ.setdefault("CUDA_VISIBLE_DEVICES", "")
LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))
import soundfile as sf  # noqa: E402
import daw, daw_mix, daw_play  # noqa: E402

SECS, RATE = 40.0, 48000
bad, passed = [], [0]


def check(ok, what):
    if ok:
        passed[0] += 1
    else:
        bad.append(what)
    print(("  ok    " if ok else "  FAIL  ") + what)


def paint():
    rng = np.random.default_rng(3018)
    n = round(SECS * RATE)
    t = np.arange(n) / RATE
    beat = (t % 0.5) / 0.5
    kick = np.sin(2 * np.pi * 55 * t * (1 + 2 * np.exp(-beat * 30))) * np.exp(-beat * 12)
    hat = rng.standard_normal(n) * np.exp(-((t + 0.25) % 0.5) * 60) * 0.25
    drums = np.stack([kick * 0.5 + hat, kick * 0.5 + hat * 0.7])
    f0 = np.array([41.2, 55.0, 49.0, 61.7])[(t // 2).astype(int) % 4]
    line = np.sin(2 * np.pi * np.cumsum(f0) / RATE) * (0.6 + 0.4 * np.exp(-(t % 0.5) * 6))
    bass = np.stack([line, line]) * 0.35
    swell = 0.5 - 0.5 * np.cos(2 * np.pi * t / 8)
    chord = sum(np.sin(2 * np.pi * f * t + k) for k, f in enumerate((220.0, 277.2, 329.6))) / 3
    gate = np.clip(np.minimum((t % 4) / 0.05, (3 - t % 4) / 0.05), 0, 1)
    keys = np.stack([chord * swell, chord * (1 - 0.6 * swell)]) * 0.3 * gate + rng.standard_normal((2, n)) * 0.01 * gate
    rest = np.stack([np.sin(2 * np.pi * (300 + 40 * t) * t)] * 2) * 0.05
    keys, bass, drums = (x * 10 ** (db / 20) / np.sqrt((x ** 2).mean()) for x, db in ((keys, -26.2), (bass, -26.1), (drums, -28.2)))
    keys, bass, drums = (x.astype(np.float32) for x in (keys, bass, drums))
    take = Path(tempfile.mkdtemp(prefix="daw-keep-g31-"))
    sd = take / "derived" / "stems-painted"
    sd.mkdir(parents=True)
    files = []
    for name, x in (("keys", keys), ("bass", bass), ("drums", drums)):
        sf.write(str(sd / f"{name}.wav"), x.T, RATE, subtype="FLOAT")
        files.append({"name": name, "title": name.capitalize(), "file": f"{name}.wav", "seconds": SECS, "rate": RATE})
    sf.write(str(take / "audio.wav"), (drums + bass + keys + rest).T.astype(np.float32), RATE, subtype="FLOAT")
    (sd / "manifest.json").write_text(json.dumps({"id": "stems-painted", "kind": "stems", "mode": "four", "source": "the take", "files": files}))
    k2 = keys.copy()                                  # a note lane's version: another chord only in 11.3–13.1 s, the rest bit for bit
    a, b = round(11.3 * RATE), round(13.1 * RATE)
    k2[:, a:b] = (np.sin(2 * np.pi * 196.0 * t[a:b]) * 0.02).astype(np.float32)
    b2 = (np.stack([np.sin(2 * np.pi * np.cumsum(f0 * 1.5) / RATE)] * 2) * 0.05 * 10 ** (-26.1 / 20) / 0.035).astype(np.float32)   # another take
    for folder, name, x, kind in (("notes-keys", "keys", k2, "notes"), ("resing-bass", "bass", b2, "resing")):
        fd = take / "derived" / folder
        fd.mkdir(parents=True)
        sf.write(str(fd / f"{name}.wav"), x.T, RATE, subtype="FLOAT")
        (fd / "manifest.json").write_text(json.dumps({"id": folder, "kind": kind, "created": folder, "source": f"derived/stems-painted/{name}.wav",
                                                     "files": [{"name": name, "file": f"{name}.wav", "source": f"derived/stems-painted/{name}.wav"}]}))
    return take


take = paint()
rel = "derived/stems-painted"
derived = [json.load(open(m)) for m in sorted((take / "derived").glob("*/manifest.json"))]
info = daw.set_info(take, rel, derived)
names = [s["name"] for s in info["strips"]] + [daw.REST]
vers = {s["name"]: [v["path"] for v in s["versions"]] for s in info["strips"]}
assert "derived/notes-keys/keys.wav" in vers["keys"] and "derived/resing-bass/bass.wav" in vers["bass"], vers
mix = {"schema": daw_mix.SCHEMA,
       "strips": {"keys": {"eq": {"on": True, "bands": [{"type": "highpass", "frequency_hz": 60}, {"type": "peak", "frequency_hz": 2500, "gain_db": 3, "q": 1.4}]},
                           "comp": {"on": True, "threshold_db": -24, "ratio": 4}, "reverb": 0.3, "delay": 0.15, "pan": -0.2, "width": 1.3,
                           "edits": [{"op": "copy", "a": 11.5, "b": 12.5, "to": 36.0}], "gate": {"on": True, "threshold_db": -45}},
                  "bass": {"gain_db": -2, "comp": {"on": True, "key": "keys", "threshold_db": -30, "ratio": 3}},
                  "drums": {"delay": 0.4, "trim_db": 2},
                  daw.REST: {"gain_db": -4, "reverb": 0.2}},
       "reverb": {"preset": "hall", "return_db": -3}, "delay": {"time_ms": 375, "feedback": 0.45},
       "master": {"eq": {"on": True, "bands": [{"type": "low_shelf", "frequency_hz": 120, "gain_db": 1.5}]}, "comp": {"on": True, "threshold_db": -16, "ratio": 2},
                  "limit": {"on": True, "ceiling_db": -1}}}
NP = int(np.ceil(SECS / daw_play.PIECE))
pf = round(daw_play.PIECE * RATE)


def window(k):
    return max(0.0, k * daw_play.PIECE - daw_play.PRE), min(SECS, (k + 1) * daw_play.PIECE + daw_play.XF + daw_play.POST)


def expect_again(spans):
    """the pieces the test itself reckons the change reaches (its own arithmetic, not daw_play.touched)"""
    return {k for k in range(NP) for t0, t1 in spans if t0 - 0.01 < window(k)[1] and t1 + 0.01 > window(k)[0]}


def play(m, versions=None):
    body = {"id": state.get("id"), "mix": json.loads(json.dumps(m)), "versions": versions or {}, "at": 0}
    log = io.StringIO()
    with contextlib.redirect_stderr(log):
        said = daw_play.open_session(take, info, body, lambda spec: None, sys.executable)
    state["id"] = said["id"]
    sess = daw_play.SESSIONS[said["id"]]
    jobs = []
    for k in range(NP):
        jobs.append(daw_play._pcm(sess, k, True))
    return said, sess, jobs, log.getvalue()


def whole_of(sess):
    spec = sess["spec"]
    sig, rest = [], None
    src = sf.read(spec["source"], dtype="float32", always_2d=True)[0].T.astype(np.float64)
    rest = src.copy()
    for s in spec["strips"]:
        if s["rest"]:
            rest -= sf.read(s["own"], dtype="float32", always_2d=True)[0].T.astype(np.float64)
    for n in spec["names"][:-1]:
        sig.append((n, daw_play._lane(spec, n, {}, 0, spec["frames"], RATE)))   # its version's file, unshifted
    sig.append((daw.REST, rest))
    alts = {n: {p: sf.read(q, dtype="float32", always_2d=True)[0].T.astype(np.float64) for p, q in ps.items()} for n, ps in spec["alts"].items()}
    keep = daw_mix.CEILING_DBFS
    daw_mix.CEILING_DBFS = 600.0
    out = daw_mix.render(RATE, sig, spec["mix"], alts=alts)[0]
    daw_mix.CEILING_DBFS = keep
    return out


def joined_of(jobs):
    out = []
    for k, j in enumerate(jobs):
        x = j.pcm[:, :j.said["frames"]].astype(np.float64).copy()
        if k and jobs[k - 1].said["tail"]:
            p = jobs[k - 1]
            tt = min(p.said["tail"], x.shape[1])
            w = 0.5 - 0.5 * np.cos(np.pi * (np.arange(tt) + 0.5) / tt)
            x[:, :tt] = p.pcm[:, p.said["frames"]:p.said["frames"] + tt] * (1 - w) + x[:, :tt] * w
        out.append(x)
    return np.concatenate(out, axis=1)


def against_whole(sess, jobs, what):
    whole, joined = whole_of(sess), joined_of(jobs)
    n = min(whole.shape[1], joined.shape[1])
    diff = np.abs(joined[:, :n] - whole[:, :n])
    seams = np.zeros(n, bool)
    for k in range(1, NP):
        seams[max(0, k * pf - 2 * RATE // 1000):k * pf + round(daw_play.XF * RATE) + 2 * RATE // 1000] = True
    inner, at = diff[:, ~seams[:n]].max(), diff[:, seams[:n]].max()
    db = lambda v: 20 * np.log10(max(v, 1e-12))
    check(inner <= 1e-4 and at <= 2e-3, f"{what}: joined against the whole {db(inner):.0f} dBFS away from the seams, {db(at):.0f} dBFS at them")


state = {}
t = time.time()
said0, sess, jobs0, _ = play(mix)
print(f"rev {said0['rev']}: {NP} pieces made in {time.time() - t:.1f} s")
against_whole(sess, jobs0, "the mix as opened")


def step(what, m, versions, spans_said):
    global jobs0
    before = jobs0
    t = time.time()
    said, sess, jobs, log = play(m, versions)
    took = time.time() - t
    want_again = expect_again(spans_said) if spans_said is not None else set(range(NP))
    kept = {k for k in range(NP) if jobs[k] is before[k]}
    print(f"{what}: rev {said['rev']}, {len(kept)} kept, {NP - len(kept)} made again in {took:.1f} s · log: {log.strip()}")
    check(kept == set(range(NP)) - want_again, f"{what}: kept {sorted(kept)}, the change reaches {sorted(want_again)}")
    check(said.get("kept") == len(kept), f"{what}: the session says {said.get('kept')} kept")
    check(f"{len(kept)} piece" in log and f"{len(want_again)} made again" in log, f"{what}: the lab's log says the count")
    if kept:
        same = max(float(np.abs(daw_play.render_piece(sess["spec"], k)[0] - jobs[k].pcm).max()) for k in sorted(kept))
        check(same == 0.0, f"{what}: each kept piece is the very samples the new mix renders (max |diff| {same:.1e})")
    against_whole(sess, jobs, what)
    jobs0 = jobs


m1 = json.loads(json.dumps(mix))
m1["strips"]["keys"]["muted"] = [[21.0, 22.0]]
step("silence drawn on the keys, 21–22 s", m1, {}, [(21.0, 22.0)])
m2 = json.loads(json.dumps(m1))
m2["strips"]["bass"]["edits"] = [{"op": "copy", "a": 31.0, "b": 33.0, "to": 31.0, "path": "derived/resing-bass/bass.wav"}]
step("a re-sung bass comped in, 31–33 s", m2, {}, [(31.0, 33.0)])
step("the keys' version from a note lane (differs 11.3–13.1 s; copied to 36 s)", m2, {"keys": "derived/notes-keys/keys.wav"},
     [(11.3, 13.1), (36.0, 37.0)])
m3 = json.loads(json.dumps(m2))
m3["strips"]["drums"]["eq"] = {"on": True, "bands": [{"type": "peak", "frequency_hz": 200, "gain_db": -3, "q": 1}]}
step("an EQ on the drums (global)", m3, {"keys": "derived/notes-keys/keys.wav"}, None)
m4 = json.loads(json.dumps(m3))
m4["strips"]["bass"]["gain_db"] = -3
step("the bass's fader (global)", m4, {"keys": "derived/notes-keys/keys.wav"}, None)
m5 = json.loads(json.dumps(m4))
m5["master"]["limit"]["ceiling_db"] = -1.5
step("the master's limiter (global)", m5, {"keys": "derived/notes-keys/keys.wav"}, None)
check(daw_play.changed_spans(daw_play.SESSIONS[state["id"]]["spec"], daw_play.SESSIONS[state["id"]]["spec"]) == [], "the same mix changes nowhere")
daw_play.close_session(state["id"])
print(f"test_daw_play_keep: {passed[0]} passed" + (", FAILED: " + "; ".join(bad) if bad else ", all passed"))
sys.exit(1 if bad else 0)
