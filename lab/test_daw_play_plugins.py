"""HERESY 3246 (DAW Ф4 · 06, stage B: «Почти вживую. Плагин в рендере пути Forge: куски по 5 с, 3 с прогрева, два процесса»): the user's VST3
plugins as links of a strip's chain, played inside the Forge's pieces.
    python3 test_daw_play_plugins.py
With the plugins this Studio has in user/audio-plugins (ZL Equalizer 2, ZL Compressor, DragonflyPlateReverb, DragonflyHallReverb; skipped, and said, where they are not)
and a painted take of 30 s (keys, bass, drums, a rest only the source holds): an EQ on the keys and a compressor on the bass, pieces joined as
send_wav joins them against daw_mix.render's whole (the bounce's own render, the plugins through the same host): within 1e-4 (−80 dBFS) away from
the seams, 2e-3 at them, PRE as it was; the plate on the drums (DragonflyPlateReverb, decay 4 s): its tail measured, PRE raised from it, the pieces within
1e-3 (−60 dBFS) of the whole; through open_session and its two workers: the log says each plugin's tail, PRE and how near its piece is, each
renderer has one plugin host of its own and it runs under the sandbox (Seccomp 2), and a stretch changed near a piece is reckoned with the raised
PRE (HERESY 3235); DragonflyHallReverb is said to modulate (measured 03.12.2026: time-variant inside even with its modulation,
spin and wander at 0, −46 dBFS between a sound and itself 1 s later; DragonflyRoomReverb is not even the same twice, −40; the plate and the early
reflections are exact); a knob's change is the whole song's; a link to a plugin that is not there is refused in words. Crash records go to a
folder of the test's own (RUACH_VST_STATE).
HERESY 3308 (the DAW vision's sweep of 07.12.2026, stage B whole): LV2 and CLAP links play in the pieces too, each window through the plugin
in a process of its own in the sandbox, as a render runs it. LSP Parametric Equalizer x8 Stereo, LV2 (ffmpeg's lv2 filter) on the keys and
CLAP (the Studio's CLAP host) on the bass, each a bell at 180 Hz −2.5 dB: their tail measured (an EQ: PRE stays), the pieces joined against
the whole within 1e-4 away from the seams, the bell heard (−2.5 dB at 180 Hz on the lane, ±0.3), a VST3 and a CLAP link in one chain, through
open_session's two workers and its log; a CLAP plugin that crashes in a piece is said, the piece not made, written down and refused after.
LSP's bundles from the quarantine (RUACH_AUDIO_PLUGINS); skipped, and said, where they or the CLAP host are not."""
import contextlib, io, json, os, sys, tempfile, time
from pathlib import Path
import numpy as np
os.environ.setdefault("CUDA_VISIBLE_DEVICES", "")
os.environ["RUACH_VST_STATE"] = tempfile.mkdtemp(prefix="daw-plugins-state-")
LAB = Path(__file__).resolve().parent
LSPQ = LAB.parent / "heresy" / "MISC" / "claude-vst" / "quarantine" / "x" / "lsp" / "lsp-plugins-1.2.35-Linux-x86_64"   # HERESY 3308
os.environ["RUACH_AUDIO_PLUGINS"] = os.pathsep.join(str(LSPQ / d) for d in ("LV2", "CLAP"))
sys.path.insert(0, str(LAB))
import soundfile as sf  # noqa: E402
import daw, daw_mix, daw_play, vst_host  # noqa: E402

SECS, RATE = 30.0, 48000
UP = LAB.parent / "user" / "audio-plugins"
EQ, COMP, PLATE, HALL = (f"user/audio-plugins/{n}.vst3" for n in ("ZL Equalizer 2", "ZL Compressor", "DragonflyPlateReverb", "DragonflyHallReverb"))
missing = [n for n in (EQ, COMP, PLATE, HALL) if not (LAB.parent / n).is_dir()]
if missing or not vst_host.has_pedalboard():
    print("test_daw_play_plugins: skipped (", ", ".join(missing) or "pedalboard is not installed", "not here: the plugins are the user's own)")
    sys.exit(0)
bad, passed = [], [0]


def check(ok, what):
    if ok:
        passed[0] += 1
    else:
        bad.append(what)
    print(("  ok    " if ok else "  FAIL  ") + what)


def paint():
    rng = np.random.default_rng(3236)
    n = round(SECS * RATE)
    t = np.arange(n) / RATE
    beat = (t % 0.5) / 0.5
    kick = np.sin(2 * np.pi * 55 * t * (1 + 2 * np.exp(-beat * 30))) * np.exp(-beat * 12)
    hat = rng.standard_normal(n) * np.exp(-((t + 0.25) % 0.5) * 60) * 0.25
    drums = np.stack([kick * 0.5 + hat, kick * 0.5 + hat * 0.7])
    f0 = np.array([41.2, 55.0, 49.0, 61.7])[(t // 2).astype(int) % 4]
    line = np.sin(2 * np.pi * np.cumsum(f0) / RATE) * (0.6 + 0.4 * np.exp(-(t % 0.5) * 6))
    bass = np.stack([line, line]) * 0.35
    chord = sum(np.sin(2 * np.pi * f * t + k) for k, f in enumerate((220.0, 277.2, 329.6))) / 3
    gate = np.clip(np.minimum((t % 4) / 0.05, (3 - t % 4) / 0.05), 0, 1)
    keys = np.stack([chord, chord * 0.7]) * 0.3 * gate + rng.standard_normal((2, n)) * 0.01 * gate
    rest = np.stack([np.sin(2 * np.pi * (300 + 40 * t) * t)] * 2) * 0.05
    keys, bass, drums = (x * 10 ** (db / 20) / np.sqrt((x ** 2).mean()) for x, db in ((keys, -26.2), (bass, -26.1), (drums, -28.2)))
    take = Path(tempfile.mkdtemp(prefix="daw-plugins-3246-"))
    sd = take / "derived" / "stems-painted"
    sd.mkdir(parents=True)
    files = []
    for name, x in (("keys", keys), ("bass", bass), ("drums", drums)):
        sf.write(str(sd / f"{name}.wav"), x.T.astype(np.float32), RATE, subtype="FLOAT")
        files.append({"name": name, "title": name.capitalize(), "file": f"{name}.wav", "seconds": SECS, "rate": RATE})
    sf.write(str(take / "audio.wav"), (drums + bass + keys + rest).T.astype(np.float32), RATE, subtype="FLOAT")
    (sd / "manifest.json").write_text(json.dumps({"id": "stems-painted", "kind": "stems", "mode": "four", "source": "the take", "files": files}))
    return take


take = paint()
rel = "derived/stems-painted"
info = daw.set_info(take, rel, [json.load(open(take / rel / "manifest.json"))])
names = [s["name"] for s in info["strips"]] + [daw.REST]
NP = int(np.ceil(SECS / daw_play.PIECE))
pf = round(daw_play.PIECE * RATE)
EQ_LINK = {"plugin": EQ, "values": {"filter_status0_filter_status": "On", "freq0_freq": 2500, "gain0_gain": 6, "q0_q": 1.4,
                                    "filter_status1_filter_status": "On", "filter_type1_filter_type": "Low Shelf", "freq1_freq": 150, "gain1_gain": -4}}
COMP_LINK = {"plugin": COMP, "values": {"threshold_db_threshold_db": -40, "ratio_ratio": 4, "attack_attack": 10, "release_release": 200}}
PLATE_LONG = {"plugin": PLATE, "values": {"decay_s": 4.0, "wet_level": 40}}
HALL_AS_IS = {"plugin": HALL, "values": {"decay_s": 4.0}}


def mix_of(strips):
    return {"schema": daw_mix.SCHEMA, "strips": strips,
            "master": {"limit": {"on": True, "ceiling_db": -1}}}


def spec_of(mix):
    return {"rate": RATE, "ch": 2, "frames": round(SECS * RATE), "names": names,
            "paths": {s["name"]: str(daw._inside(take, s["path"])) for s in info["strips"]}, "alts": {},
            "strips": [{"name": s["name"], "own": str(daw._inside(take, s["path"])), "rest": daw.in_rest(s)} for s in info["strips"]],
            "source": str(daw._inside(take, info["source"])), "mix": mix, "ref": {}, "mono": False}


def whole_of(spec):
    rd = lambda p: sf.read(p, dtype="float32", always_2d=True)[0].T.astype(np.float64)
    rest = rd(spec["source"])
    sig = []
    for s in spec["strips"]:
        x = rd(s["own"])
        if s["rest"]:
            rest = rest - x
        sig.append((s["name"], x))
    sig.append((daw.REST, rest))
    keep = daw_mix.CEILING_DBFS
    daw_mix.CEILING_DBFS = 600.0
    t = time.time()
    out = daw_mix.render(RATE, sig, spec["mix"])[0]
    daw_mix.CEILING_DBFS = keep
    return out, time.time() - t


def joined(parts):
    out = []
    for k, (p, s) in enumerate(parts):
        x = p[:, :s["frames"]].astype(np.float64).copy()
        if k and parts[k - 1][1]["tail"]:
            q, qs = parts[k - 1]
            tt = min(qs["tail"], x.shape[1])
            w = 0.5 - 0.5 * np.cos(np.pi * (np.arange(tt) + 0.5) / tt)
            x[:, :tt] = q[:, qs["frames"]:qs["frames"] + tt] * (1 - w) + x[:, :tt] * w
        out.append(x)
    return np.concatenate(out, axis=1)


def against(spec, what, limit):
    t = time.time()
    parts = [daw_play.render_piece(spec, k) for k in range(NP)]
    tp = time.time() - t
    whole, tw = whole_of(spec)
    j = joined(parts)
    n = min(whole.shape[1], j.shape[1])
    diff = np.abs(j[:, :n] - whole[:, :n])
    seams = np.zeros(n, bool)
    for k in range(1, NP):
        seams[max(0, k * pf - 2 * RATE // 1000):k * pf + round(daw_play.XF * RATE) + 2 * RATE // 1000] = True
    inner, at = diff[:, ~seams].max(), diff[:, seams].max()
    db = lambda v: 20 * np.log10(max(v, 1e-12))
    check(inner <= limit and at <= max(limit, 2e-3),
          f"{what}: pieces joined against the whole {db(inner):.0f} dBFS away from the seams, {db(at):.0f} at them (pieces {tp:.1f} s, whole {tw:.1f} s)")
    return parts


print("an EQ on the keys and a compressor on the bass:")
spec1 = spec_of(mix_of({"keys": {"plugins": [EQ_LINK]}, "bass": {"plugins": [COMP_LINK], "gain_db": -2}}))
parts = against(spec1, "EQ and compressor", 1e-4)
s0 = parts[1][1]
check(s0.get("pre") == daw_play.PRE, f"PRE stays {daw_play.PRE:g} s for them (said {s0.get('pre')}: {[(m['plugin'], m['tail']) for m in s0.get('plugs', [])]})")
plain = spec_of(mix_of({"keys": {"gain_db": 0}}))
w_plain = whole_of(plain)[0]
w_eq = whole_of(spec1)[0]
check(float(np.abs(w_eq - w_plain).max()) > 1e-2, "the plugins are heard: the mix with them is not the mix without")
check(not daw_play.render_piece(plain, 1)[1].get("plugs") and daw_play.render_piece(plain, 1)[1]["pre"] == daw_play.PRE, "a mix with no plugin: no plugin said, PRE as it was")
off = spec_of(mix_of({"keys": {"plugins": [dict(EQ_LINK, on=False)]}}))
check(float(np.abs(daw_play.render_piece(off, 2)[0] - daw_play.render_piece(plain, 2)[0]).max()) == 0.0, "a link that is off is not in the chain")

print("the plate on the drums, its decay 4 s:")
spec2 = spec_of(mix_of({"drums": {"plugins": [PLATE_LONG]}}))
pre2, plugs2 = daw_play.piece_pre(spec2)
m = plugs2[0]
print(f"  measured: tail {m['tail']} s, PRE {m['pre']} s, its piece {m['drift_db']} dBFS from its whole")
check(m["tail"] > 2.0 and pre2 >= m["tail"] and pre2 > daw_play.PRE, f"PRE raised from the plate's tail ({m['tail']} s → {pre2} s)")
check(m["drift_db"] <= -60, f"the plate alone, a piece against its whole: {m['drift_db']} dBFS")
against(spec2, "the plate", 1e-3)

print("through open_session and its two workers:")
state = {}


def play(mix):
    body = {"id": state.get("id"), "mix": json.loads(json.dumps(mix)), "versions": {}, "at": 0}
    log = io.StringIO()
    with contextlib.redirect_stderr(log):
        said = daw_play.open_session(take, info, body, lambda spec: None, sys.executable)
        state["id"] = said["id"]
        sess = daw_play.SESSIONS[said["id"]]
        jobs = [daw_play._pcm(sess, k, True) for k in range(NP)]
        time.sleep(0.2)
    return said, sess, jobs, log.getvalue()


said, sess, jobs, log = play(spec2["mix"])
print("  " + log.strip().replace("\n", "\n  "))
check("on drums: tail" in log and f"PRE {pre2:.2f} s" in log, "the lab's log says the plate's tail and PRE")
check(all(j.said["pre"] == pre2 for j in jobs), f"every piece made with PRE {pre2} s")


def kids(pid):
    out = []
    for d in Path("/proc").iterdir():
        if d.name.isdigit():
            try:
                st = (d / "stat").read_text()
                if int(st[st.rindex(")") + 2:].split()[1]) == pid:
                    out.append((int(d.name), (d / "cmdline").read_bytes().replace(b"\0", b" ").decode(errors="replace")))
            except (OSError, ValueError):
                pass
    return out


workers = [p for p, c in kids(os.getpid()) if "daw_play.py --worker" in c]
hosts = {w: [p for p, c in kids(w) if "daw_play.py --plugins" in c] for w in workers}
seccomp = {p: next((l.split()[1] for l in Path(f"/proc/{p}/status").read_text().splitlines() if l.startswith("Seccomp:")), "?") for hs in hosts.values() for p in hs}
check(len(workers) == daw_play.WORKERS and all(len(h) == 1 for h in hosts.values()), f"one plugin host for each of the {len(workers)} renderers: {hosts}")
check(seccomp and all(v == "2" for v in seccomp.values()), f"each host runs under the sandbox (Seccomp {sorted(set(seccomp.values()))})")
m2 = json.loads(json.dumps(spec2["mix"]))
m2["strips"]["keys"] = {"muted": [[21.7, 21.9]]}
said, sess, jobs2, log = play(m2)
kept = {k for k in range(NP) if jobs2[k] is jobs[k]}
again = {k for k in range(NP) if k * daw_play.PIECE - pre2 - 0.01 < 21.9 and (k + 1) * daw_play.PIECE + daw_play.XF + daw_play.POST + 0.01 > 21.7}
check(5 in again and kept == set(range(NP)) - again, f"silence drawn at 21.7–21.9 s: pieces {sorted(again)} made again (5 only through the raised PRE), kept {sorted(kept)}")
m3 = json.loads(json.dumps(m2))
m3["strips"]["drums"]["plugins"][0]["values"]["wet_level"] = 30
check(daw_play.changed_spans(sess["spec"], dict(sess["spec"], mix=m3)) is None, "a plugin's knob changes the whole song")
said, sess, jobs3, log = play(mix_of({"drums": {"plugins": [HALL_AS_IS]}}))
print("  " + log.strip().replace("\n", "\n  "))
check("it modulates" in log, "the hall (time-variant inside, its modulation knobs or not) is said to modulate, played near and not exact")
for name, word in (("user/audio-plugins/Nothing Here.vst3", ""),):
    try:
        play(mix_of({"keys": {"plugins": [{"plugin": name}]}}))
        check(False, f"{name} refused")
    except (ValueError, FileNotFoundError) as e:
        check(word in str(e) and len(str(e)) > 10, f"{Path(name).name} refused in words: {str(e)[:120]}")
daw_play.close_session(state["id"])


# ── HERESY 3308: LV2 and CLAP links in the pieces ────────────────────────────────────────────────────────────────────────────────────────
def gain_at(a, b, f):
    """b's level against a's at f Hz (dB), over the whole of both, both sides summed"""
    a, b = np.asarray(a).sum(axis=0), np.asarray(b).sum(axis=0)
    w = np.hanning(len(a))
    fa, fb = np.abs(np.fft.rfft(a * w)), np.abs(np.fft.rfft(b * w))
    k = int(round(f * len(a) / RATE))
    return 10 * np.log10((fb[k - 3:k + 4] ** 2).sum() / (fa[k - 3:k + 4] ** 2).sum())


LV2EQ = vst_host._shown(LSPQ / "LV2" / "lsp-plugins.lv2") + "#http://lsp-plug.in/plugins/lv2/para_equalizer_x8_stereo"
CLAPEQ = vst_host._shown(LSPQ / "CLAP" / "lsp-plugins.clap") + "#in.lsp-plug.para_equalizer_x8_stereo"
if not (LSPQ / "LV2" / "lsp-plugins.lv2").is_dir() or not (LSPQ / "CLAP" / "lsp-plugins.clap").is_file():
    print("  --    LSP's LV2 and CLAP bundles are not in the quarantine here: the LV2 and CLAP pieces not measured")
elif vst_host.hosted("lv2") or vst_host.hosted("clap"):
    print("  --    LV2 or CLAP not hosted here: " + (vst_host.hosted("lv2") or vst_host.hosted("clap")))
else:
    print("LV2 and CLAP in the pieces (HERESY 3308): LSP's EQ as LV2 on the keys, as CLAP on the bass, each a bell at 180 Hz −2.5 dB:")
    ck = {p["name"]: p["key"] for p in vst_host.info(CLAPEQ)["params"]}
    LV2_LINK = {"plugin": LV2EQ, "values": {"ft_0": 1, "f_0": 180, "g_0": -2.5}}
    CLAP_LINK = {"plugin": CLAPEQ, "values": {ck["Filter type 0"]: "1", ck["Frequency 0"]: "t:180 Hz", ck["Gain 0"]: -2.5}}
    spec4 = spec_of(mix_of({"keys": {"plugins": [LV2_LINK]}, "bass": {"plugins": [CLAP_LINK]}}))
    t = time.time()
    pre4, plugs4 = daw_play.piece_pre(spec4)
    print(f"  measured in {time.time() - t:.1f} s: " + "; ".join(f"{m['strip']} {m['plugin']}: tail {m['tail']} s, PRE {m['pre']} s, {m['drift_db']} dBFS" for m in plugs4))
    check(pre4 == daw_play.PRE and len(plugs4) == 2 and all(m["drift_db"] <= -60 for m in plugs4),
          f"both EQs measured as the VST3 host measures: PRE stays {daw_play.PRE:g} s, each piece of it alone within −60 dBFS of its whole")
    t = time.time()
    p1 = daw_play.render_piece(spec4, 1)
    print(f"  one piece with both: {time.time() - t:.2f} s")
    against(spec4, "the LV2 and the CLAP EQ", 1e-4)
    noise = np.random.default_rng(7).standard_normal((2, 4 * RATE)).astype(np.float32) * 0.1
    links_of = lambda ln: daw_mix.plugins_of([ln], "strip 'x'", "x")
    gk = gain_at(noise, daw_play.plugin_chain(noise, RATE, links_of(LV2_LINK)), 180)
    gb = gain_at(noise, daw_play.plugin_chain(noise, RATE, links_of(CLAP_LINK)), 180)
    heard = float(np.abs(whole_of(spec4)[0] - whole_of(plain)[0]).max())
    check(abs(gk + 2.5) <= 0.3 and abs(gb + 2.5) <= 0.3 and heard > 1e-3,
          f"the bells as set: {gk:+.2f} dB at 180 Hz through the LV2 link, {gb:+.2f} dB through the CLAP one (−2.5 ±0.3); the mix with them is not the mix without ({20 * np.log10(heard):.0f} dBFS)")
    both = spec_of(mix_of({"keys": {"plugins": [EQ_LINK, CLAP_LINK]}}))
    against(both, "a VST3 and a CLAP link in one chain", 1e-4)
    said, sess, jobs4, log = play(spec4["mix"])
    print("  " + log.strip().replace("\n", "\n  "))
    check("on keys: tail" in log and "on bass: tail" in log and all(j.said["pre"] == daw_play.PRE for j in jobs4) and all(j.said.get("error") is None for j in jobs4),
          "through open_session's two workers: the log says both plugins' tails, every piece made with PRE as it was")
    os.environ[vst_host.CRASH_ENV] = "1"
    try:
        crashed_said = ""
        try:
            daw_play.plugin_chain(np.zeros((2, RATE), np.float32), RATE, daw_mix.plugins_of([CLAP_LINK], "strip 'bass'", "bass"))
        except RuntimeError as e:
            crashed_said = str(e)
    finally:
        os.environ.pop(vst_host.CRASH_ENV, None)
    try:
        daw_play._link({"plugin": CLAPEQ, "slot": "bass#0"})
        refused_after = ""
    except ValueError as e:
        refused_after = str(e)
    check("SIGSEGV" in crashed_said and "nothing was made" in crashed_said and "crashed" in refused_after.lower(),
          f"a CLAP plugin that crashes in a piece is said ({crashed_said[:90]}…), written down and refused after ({refused_after[:80]}…)")
    vst_host.reaudit(CLAPEQ)
    daw_play.close_session(state["id"])
print(f"test_daw_play_plugins: {passed[0]} passed" + (", FAILED: " + "; ".join(bad) if bad else ", all passed"))
sys.exit(1 if bad else 0)
