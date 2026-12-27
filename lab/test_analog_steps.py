"""HERESY 3518: the Analog Gateway's two steps as the lab runs them (a process each, on the loop in numbers of lab/analog_sim.py), and Audio I/O's desk.
Holds the tests of 1552, 1560 and 1574: middle and side, the send by itself, the stems' schemes, the link, the level by channels.
    cd lab && python3 test_analog_steps.py"""
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

LAB = Path(__file__).resolve().parent
TMP = tempfile.TemporaryDirectory(prefix="analog-steps-")
T = Path(TMP.name)
os.environ["RUACH_USER_DIR"], os.environ["RUACH_LAMP_DIR"] = str(T / "user"), TMP.name
(T / "user").mkdir()
sys.path.insert(0, str(LAB))
import numpy as np  # noqa: E402
import soundfile as sf  # noqa: E402

import analog_desk as desk  # noqa: E402
import analog_gate as ag  # noqa: E402
import audio_io  # noqa: E402
import lamp  # noqa: E402
import plugins as pk  # noqa: E402

bad, SR = [], 48000


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:500] + ")"))
    if not ok:
        bad.append(what)


# the gateway kept as Audio I/O keeps it, on the loop in numbers
(T / "user/audio.json").write_text(json.dumps({"gateway": {"out": "sim:gear", "in": "sim:gear", "rate": SR}}))
LOOP = T / "user/analog_loop.json"
n = SR * 10
t = np.arange(n) / SR
rng = np.random.default_rng(1574)
lv = lambda x: ag.lufs(x if x.ndim == 2 else np.stack([x, x], 1), SR)   # noqa: E731
null = lambda y, x: ag.db(ag.rms(y - x * np.sum(y * x) / np.sum(x * x))) - ag.db(ag.rms(y))   # noqa: E731
runs = [0]


def step(script, audio, params, **s):
    runs[0] += 1
    out = T / f"o{runs[0]}"
    out.mkdir()
    pf = T / f"p{runs[0]}.json"
    pf.write_text(json.dumps(params))
    p = subprocess.run([sys.executable, str(LAB / "builtin_steps/ruach" / script), str(audio), str(out), str(pf)], capture_output=True, text=True,
                       env=dict(os.environ, RUACH_ANALOG_SIM=json.dumps(s)))
    if p.returncode:
        return None, (p.stderr.strip().splitlines() or [""])[-1], out
    r = pk.result(p.stdout)
    return r, {f["file"]: sf.read(str(out / f["file"]), always_2d=True)[0] for f in r["files"]}, out


spec = {s["id"]: s for p in pk.load_all(T / "none", LAB / "builtin_steps")[0] for s in p["steps"]}
check("the two steps are listed, on the gear's own queue, beside the Digital Gateway", all(spec[k]["hardware"] and spec[k]["after"] == "gatePanel" for k in ("analog", "analog-stems")) and
      spec["analog-stems"]["input"] == "stems")
check("  safe by default: nothing over −6 dB, nothing kept of a failed pass", pk.clean(spec["analog"], {})["top"] == -6 and pk.clean(spec["analog"], {})["flaw"] == "refuse" and
      pk.clean(spec["analog"], {})["send"] == -12, pk.clean(spec["analog"], {}))

print("one file")
x = np.stack([0.3 * np.sin(2 * np.pi * 220 * t) + 0.05 * rng.standard_normal(n), 0.15 * np.sin(2 * np.pi * 330 * t) + 0.05 * rng.standard_normal(n)], 1)
IN = T / "in.wav"
sf.write(str(IN), x.astype(np.float32), SR, subtype="FLOAT")
base = pk.clean(spec["analog"], {})
r, y, _o = step("analog.py", IN, base, gain_db=[4, 4])
check("as it came: the source's loudness, the take itself", r and abs(r["measure"]["lufs_out"] - r["measure"]["lufs_in"]) < 0.2 and null(y["analog.flac"], x) < -60, y if r is None else r["measure"])
check("  the first pass at the send set, its gain kept for the next", r and r["measure"]["send_db"] == -12 and json.loads(LOOP.read_text())["sim:gear|sim:gear|48000"]["gain_db"] == [4.0, 4.0], r)
r, y, _o = step("analog.py", IN, base, gain_db=[4, 4])
check("  the next sends by itself, not over −6", r and "by the loop" in r["summary"] and r["measure"]["send_db"] == -6, r and r["summary"])
r, y, _o = step("analog.py", IN, dict(base, top=0), gain_db=[4, 4])
check("  with the limit lifted the return's peak comes to −3 dBFS", r and abs(max(r["measure"]["peak_dbfs"]) + 3) < 0.6, r and r["measure"])
r, y, _o = step("analog.py", IN, dict(base, scheme="ms", auto_send=False, level="back"), gain_db=[4, 4])
check("middle and side: back as left and right, the side's lift taken off", r and np.abs(y["analog.flac"] - x * 10 ** (-8 / 20)).max() < 2e-3 and r["measure"]["scheme"] == "ms", y if r is None else np.abs(y["analog.flac"] - x * 10 ** (-8 / 20)).max())
bal = lv(x[:, 0]) - lv(x[:, 1])
r, y, _o = step("analog.py", IN, dict(base, auto_send=False, level="channels"), gain_db=[5, -2])
yy = y["analog.flac"]
check("by channels: the balance as sent, the knobs' +5 and −2 undone and said", r and abs(lv(yy[:, 0]) - lv(yy[:, 1]) - bal) < 0.1 and "by channels" in r["summary"], r and r["summary"])
r, y, _o = step("analog.py", IN, dict(base, auto_send=False), gain_db=[5, -2])
yy = y["analog.flac"]
check("  as it came: the gear's own balance stays", r and abs(lv(yy[:, 0]) - lv(yy[:, 1]) - bal - 7) < 0.1, r and r["measure"])
r, y, _o = step("analog.py", IN, dict(base, auto_send=False, mix=50), gain_db=[2, 2], h2=0.5)
r1, y1, _o = step("analog.py", IN, dict(base, auto_send=False, mix=100), gain_db=[2, 2], h2=0.5)
check("half the gear beside the source: half of its colour", r and r1 and 5 < null(y1["analog.flac"], x) - null(y["analog.flac"], x) < 7 and "50 % of the gear" in r["summary"],
      (null(y1["analog.flac"], x), null(y["analog.flac"], x)))
r, y, _o = step("analog.py", IN, dict(base, send_by="lufs", top=0), gain_db=[-3, -3])
check("the send by loudness: its tries kept in the measure", r and 1 <= len(r["measure"]["send_trials"]) <= 3 and "by loudness" in r["summary"], r and r["summary"])
sf.write(str(T / "hot.wav"), (x * 1.1 / np.abs(x).max()).astype(np.float32), SR, subtype="FLOAT")
r, _y, _o = step("analog.py", T / "hot.wav", dict(base, auto_send=False, send=0))
check("a file over full scale goes out so much lower, and its name has a number a person reads", r and -6.84 < r["measure"]["send_db"] < -6.82 and "send -6.8 dB" in r["files"][0]["name"] and
      "send -6.8 dB" in r["summary"], r and (r["files"], r["summary"]))
hits = x.copy()
hits[::SR // 4] = 0.98                                    # short hits over a quiet body: gear that lifts them leaves no room for the loudness that went out
sf.write(str(T / "hits.wav"), hits.astype(np.float32), SR, subtype="FLOAT")
r, y, _o = step("analog.py", T / "hits.wav", dict(base, auto_send=False), h2=2.5)
check("the return's own peaks keep it under the source's loudness: said, by how much", r and r["measure"]["lufs_in"] - r["measure"]["lufs_out"] > 1 and
      "{0:.1f} dB under the source's loudness".format(r["measure"]["lufs_in"] - r["measure"]["lufs_out"]) in r["summary"], r and (r["summary"], r["measure"]["lufs_in"], r["measure"]["lufs_out"]))

print("a failed pass")
LOOP.write_text(json.dumps({"sim:gear|sim:gear|48000": {"gain_db": [2.0, 2.0]}}))
for name, s in (("a dead loop", {"dead": [1, 2]}), ("a lost channel", {"dead": [2]}), ("clipping", {"gain_db": [20, 20]}), ("samples lost", {"drop_at_s": 5, "drop_ms": 20}), ("a busy input", {"busy": "in"})):
    r, said, out = step("analog.py", IN, base, **s)
    check(f"{name}: {said[:120]}", r is None and not list(out.glob("*.flac")) and json.loads(LOOP.read_text())["sim:gear|sim:gear|48000"]["gain_db"] == [2.0, 2.0] and len(said) < 280, (r, said))
r, y, out = step("analog.py", IN, dict(base, flaw="mark"), drop_at_s=5, drop_ms=20)
check("kept when asked, and its name says FLAWED", r and r["files"][0]["name"].startswith("FLAWED") and r["summary"].startswith("FLAWED") and
      json.loads(LOOP.read_text())["sim:gear|sim:gear|48000"]["gain_db"] == [2.0, 2.0], r and r["files"])
r, y, out = step("analog.py", IN, dict(base, flaw="dry"), dead=[1, 2])
check("the gear bypassed when asked: the source goes on, and says so", r and np.allclose(y["analog.flac"], x, atol=2 ** -22) and "bypassed" in r["files"][0]["name"] and "bypassed" in r["summary"], r)
r, y, out = step("analog.py", IN, dict(base, flaw="dry"), busy="out")
check("  an interface that is busy or off, the same", r and np.allclose(y["analog.flac"], x, atol=2 ** -22) and "busy" in r["summary"], r or y)

print("a set of stems")
sdir = T / "stems-eight-1"
sdir.mkdir()
env = 0.4 + 0.6 * (np.sin(2 * np.pi * 0.5 * t) > 0)
stems = {"lead_vocal": np.stack([np.sin(2 * np.pi * 220 * t)] * 2, 1) * 0.2 * env[:, None],
         "backing_vocals": np.stack([np.sin(2 * np.pi * 330 * t) * 0.08, np.sin(2 * np.pi * 330 * t + 1.0) * 0.08], 1),
         "drums": np.stack([rng.standard_normal(n) * 0.12 * env, rng.standard_normal(n) * 0.02], 1),
         "bass": np.stack([np.sin(2 * np.pi * 55 * t) * 0.1] * 2, 1), "guitar": np.zeros((n, 2))}
for k, v in stems.items():
    sf.write(str(sdir / f"{k}.flac"), v.astype(np.float32), SR, subtype="PCM_24")


def manifest(names):
    (sdir / "manifest.json").write_text(json.dumps({"kind": "stems", "files": [{"name": k, "title": k.title(), "file": f"{k}.flac"} for k in names]}))


manifest(stems)
band = stems["drums"] + stems["bass"]
sb = pk.clean(spec["analog-stems"], {})
sb = dict(sb, auto_send=False)
r, y, _o = step("analog_stems.py", sdir, sb, gain_db=[3, 3])
check("one by one: each stem back as a version of its own, a silent one left out", r and sorted(y) == ["backing_vocals.flac", "bass.flac", "drums.flac", "lead_vocal.flac", "mix.flac"] and
      [f.get("source") for f in r["files"] if f["file"] == "bass.flac"] == ["derived/stems-eight-1/bass.flac"], r and r["files"])
check("  at the loudness it had, and the mix is the set", r and all(abs(lv(y[k + ".flac"]) - lv(stems[k])) < 0.1 for k in ("lead_vocal", "bass", "drums")) and null(y["mix.flac"], sum(stems.values())) < -55,
      null(y["mix.flac"], sum(stems.values())) if r else y)
r, said, _o = step("analog_stems.py", sdir, sb, gain_db=[3, 3], dead=[2])
check("  a channel lost: the set is not written", r is None and "channel 2" in said, said)
CO = {"thr_db": -45, "ratio": 4, "release_s": 0.15}
r, y, _o = step("analog_stems.py", sdir, dict(sb, scheme="lead-backing", level="back"), comp=CO)
check("two passes: the mix, the voice, the music, lead and backing apart", r and sorted(y) == ["backing.flac", "band.flac", "lead.flac", "mix.flac", "voice.flac"], y)
s_ = (y["backing.flac"][:, 0] - y["backing.flac"][:, 1]) / 2
check("  the backing's width is there, not mono", ag.rms(s_) > 0.1 * ag.rms(y["backing.flac"]), ag.rms(s_))
w = SR // 50


def moved(a, s):
    k = len(a) // w
    g = 20 * np.log10((np.sqrt((a[: k * w] ** 2).reshape(k, w).mean(1)) + 1e-12) / (np.sqrt((s[: k * w] ** 2).reshape(k, w).mean(1)) + 1e-12))
    return float(np.percentile(g, 95) - np.percentile(g, 5))


yb = y["band.flac"]
check("  linked: the music's sides move alike", abs(moved(yb[:, 0], band[:, 0]) - moved(yb[:, 1], band[:, 1])) < 1.0 and r["measure"]["relink"]["added_most_db"] < -1,
      (moved(yb[:, 0], band[:, 0]), moved(yb[:, 1], band[:, 1]), r["measure"]["relink"]))
r, y, _o = step("analog_stems.py", sdir, dict(sb, scheme="lead-backing", level="back", relink=False), comp=CO)
yb = y["band.flac"]
check("  without the link they move apart, as the gear left them", abs(moved(yb[:, 0], band[:, 0]) - moved(yb[:, 1], band[:, 1])) > 1.5, (moved(yb[:, 0], band[:, 0]), moved(yb[:, 1], band[:, 1])))
r, y, _o = step("analog_stems.py", sdir, dict(sb, scheme="lead-backing", level="channels"), gain_db=[4, -3])
check("  by channels: the lead over the music as sent", r and abs(lv(y["lead.flac"]) - lv(y["band.flac"]) - (lv(stems["lead_vocal"]) - lv(band))) < 0.3 and "by channels" in r["summary"], r and r["summary"])
manifest([k for k in stems if k != "backing_vocals"])
r, y, _o = step("analog_stems.py", sdir, dict(sb, scheme="lead-backing"), gain_db=[0, 0])
check("no backing in the set: by sides, said", r and r["measure"]["scheme"] == "sides" and "no lead and backing" in r["summary"] and "voice.flac" in y, r and r["summary"])
audio_io_cfg = json.loads((T / "user/audio.json").read_text())
(T / "user/audio.json").write_text(json.dumps({"gateway": dict(audio_io_cfg["gateway"], kind="mono", in_ch=[1], out_ch=[1])}))
r, y, _o = step("analog_stems.py", sdir, dict(sb, scheme="sides"), gain_db=[3, 0], dead=[2])
check("a mono box: each pass of two goes as two of one", r and r["measure"]["pass_one"]["kind"] == "mono" and null(y["mix.flac"], stems["lead_vocal"] + band) < -50, r or y)
(T / "user/audio.json").write_text(json.dumps(audio_io_cfg))

print("the desk of Audio I/O")
os.environ["RUACH_ANALOG_SIM"] = json.dumps({"gain_db": [-1, -1], "swap": True})


def wait(seconds=60):
    t0 = time.time()
    while time.time() - t0 < seconds and desk.job()["status"] in ("queued", "running"):
        time.sleep(0.1)
    return desk.job()


desk.start("find", {"top": -24}, str(T / "user"), sys.executable)
try:
    desk.start("find", {}, str(T / "user"), sys.executable)
    check("a second test while one runs is refused", False)
except ValueError:
    check("a second test while one runs is refused", True)
j = wait()
s = desk.state(str(T / "user"))
check("find the loop: done, its words, kept for the page", j["status"] == "done" and j["result"]["codes"][0][0] == "crossed" and s["found"]["codes"][0][0] == "crossed" and s["queue"] == [], (j, s["found"]))
os.environ["RUACH_ANALOG_SIM"] = json.dumps({"gain_db": [-1, -1]})
desk.start("passport", {"top": -24, "gear": "A box"}, str(T / "user"), sys.executable)
j = wait(90)
s = desk.state(str(T / "user"))
check("the passport: made, listed with its picture", j["status"] == "done" and s["passports"][0]["gear"] == "A box" and s["passports"][0]["picture"] and
      desk.passport_file(T / "user", s["passports"][0]["id"], "png") and desk.passport_file(T / "user", "../audio", "json") is None, (j.get("error"), s["passports"]))
os.environ["RUACH_ANALOG_SIM"] = json.dumps({"busy": "in"})
desk.start("find", {}, str(T / "user"), sys.executable)
j = wait()
check("a busy input: its words and its code", j["status"] == "failed" and j["code"] == "in_refused" and "busy" in j["error"], j)
with lamp.turn({}, eta=200, label="Analog Gateway"):
    desk.start("find", {}, str(T / "user"), sys.executable)
    time.sleep(1.5)
    j = desk.job()
    check("while somebody prints, the test waits in the gear's line and says so", j["status"] == "queued" and j["lamp"]["position"] == 2, j)
    check("  Stop takes it off", desk.stop() and wait(10)["status"] == "failed" and "stopped" in desk.job()["error"], desk.job())
    try:
        lamp.brief(5, "Loop test")
        check("  a quick tone is refused with whose print it is", False)
    except lamp.Busy as e:
        check("  a quick tone is refused with whose print it is", "Analog Gateway" in str(e) and isinstance(e, ValueError), str(e))
with lamp.brief(5, "Loop test"):
    check("  and takes the lamp when it is free", lamp.snapshot()[0]["label"] == "Loop test")

print(f"\ntest_analog_steps: {'FAILED ' + ', '.join(bad) if bad else 'all passed'}")
sys.exit(1 if bad else 0)
