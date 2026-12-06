"""HERESY 3184 (DAW Ф3 · 04, after Viktor's ear on the first duduk, «трешовая модуляция … как мокрый пергамент», and the skeptic's measure of it: its
free room held 461 times a unit impulse's energy, its dry synth sat 32 dB under the recording): the instrument's room bounded, its noise freed,
its measures and its export gate; the instruments' listing that never raises. On the processor, nothing fetched.
    .venv/bin/python lab/test_ddsp_bounds_3184.py"""
import json
import math
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

os.environ["CUDA_VISIBLE_DEVICES"] = ""
LAB = Path(__file__).resolve().parent
KIT = LAB.parent
sys.path.insert(0, str(LAB))
import ddsp_synth as ds  # noqa: E402
import ddsp_train as dt  # noqa: E402
import torch  # noqa: E402

torch.set_num_threads(min(8, os.cpu_count() or 1))
bad = []
R = ds.RATE


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:400] + ")"), flush=True)
    if not ok:
        bad.append(what)


def rms(a):
    return float(np.sqrt(np.mean(np.asarray(a, np.float64) ** 2)))


# ── the room: never louder than the dry sound, whatever it learns ───────────────────────────────────────────────────
model = ds.new(channels=64, rnn=64, ld_mean=-30.0, ld_std=8.0, midi_lo=55, midi_hi=69).eval()
check("a new instrument's room has no free taps: its gain and its decay are its only weights (the noise a fixed buffer)",
      not hasattr(model, "room") and [n for n, _ in model.named_parameters() if n.startswith("room")] == ["room_gain", "room_decay"]
      and "room_noise" in dict(model.named_buffers()), [n for n, _ in model.named_parameters() if n.startswith("room")])
worst, rows = 0.0, []
for g in (-8.0, -2.2, 0.0, 6.0, 50.0):
    for d in (-6.0, 0.0, 2.0, 4.0, 50.0):
        with torch.no_grad():
            model.room_gain.fill_(g), model.room_decay.fill_(d)
            ir = model.room_ir()
        e = float(ir.double().pow(2).sum())
        early = float(ir[:int(0.02 * R)].double().pow(2).sum()) / max(e, 1e-30)        # the energy's share in the first 20 ms
        worst = max(worst, e)
        rows.append((g, d, round(e, 4), round(early, 3)))
check(f"over gains −8…+50 and decays −6…+50 the room's energy never passes the dry sound's (worst {worst:.4f} ≤ 1), its first tap 0",
      worst <= 1.0 + 1e-5 and float(ir[0]) == 0.0, rows)
check(f"and its tail lasts however fast it is asked to decay: at most {max(r[3] for r in rows):.0%} of its energy in the first 20 ms (a 20-ms decay "
      f"holds 86 %; a room, not an equalizer)", max(r[3] for r in rows) <= 0.9, rows)
with torch.no_grad():
    model.room_gain.fill_(50.0), model.room_decay.fill_(2.0)
n = R * 3
T = ds.frames_for(n)
f0s = (220.0 * 2 ** (np.sin(np.linspace(0, 9, T)) / 12)).astype(np.float32)
lds = np.linspace(-40, -15, T).astype(np.float32)
wet = ds.play(model, f0s, lds, n) - ds.play(model, f0s, lds, n, room=False)
dry = ds.play(model, f0s, lds, n, room=False)
check(f"played with its gain at the top, the room's sound stands {20 * math.log10(rms(wet) / rms(dry)):+.1f} dB of the dry (never over +0.5)",
      20 * math.log10(rms(wet) / rms(dry)) <= 0.5, (rms(wet), rms(dry)))
with torch.no_grad():
    model.room_gain.fill_(ds.ROOM_GAIN0), model.room_decay.fill_(ds.ROOM_DECAY0)

# ── the noise starts where it can learn ─────────────────────────────────────────────────────────────────────────────
fresh = ds.new(channels=64, rnn=64, ld_mean=-30.0, ld_std=8.0, midi_lo=55, midi_hi=69).eval()
with torch.no_grad():
    amps, mags = fresh.controls(torch.full((1, T), 220.0), torch.full((1, T), -20.0))
med = float(mags.median())
check(f"a fresh instrument's noise magnitudes start near 0.01 (median {med:.4f}; DDSP's bias −5 started them at 2e-5, where the first duduk's never moved)",
      0.003 < med < 0.03 and fresh.cfg["noise_bias"] == ds.NOISE_BIAS, med)
d0 = ds.play(fresh, np.full(T, 220.0, np.float32), np.full(T, -20.0, np.float32), n, room=False)
h0 = ds.play(fresh, np.full(T, 220.0, np.float32), np.full(T, -20.0, np.float32), n, breath=0, room=False)
share = rms(d0 - h0) ** 2 / rms(d0) ** 2
check(f"so its noise is heard from the first step: {share:.1%} of the dry sound's energy (between 0.5 % and 30 %)", 0.005 < share < 0.3, share)

# ── the files: every refusal said, the listing never raises ─────────────────────────────────────────────────────────
with tempfile.TemporaryDirectory() as td:
    td = Path(td)
    kit = td / "kit"
    u = kit / "user" / "ddsp"
    u.mkdir(parents=True)
    ds.save(model, u / "good.ddsp.pt", {"title": "Good"})
    d = torch.load(str(u / "good.ddsp.pt"), weights_only=True)
    old = dict(d, format="ruach-ddsp/1")
    torch.save(old, str(u / "first.ddsp.pt"))
    mism = dict(d, config=dict(d["config"], channels=96))
    torch.save(mism, str(u / "mismatched.ddsp.pt"))
    huge = dict(d, config=dict(d["config"], channels=10 ** 9))
    torch.save(huge, str(u / "huge.ddsp.pt"))
    nan = dict(d, config=dict(d["config"], ld_mean=float("nan")))
    torch.save(nan, str(u / "nan.ddsp.pt"))
    free = dict(d, config={k: v for k, v in d["config"].items() if k != "room_kind"})
    torch.save(free, str(u / "free.ddsp.pt"))
    why = {}
    for name in ("first", "mismatched", "huge", "nan", "free"):
        try:
            ds.load(u / f"{name}.ddsp.pt")
            why[name] = "LOADED"
        except ValueError as e:
            why[name] = str(e)
        except Exception as e:                                        # what the listing used to die of
            why[name] = f"RAISED {type(e).__name__}: {e}"
    check("an instrument of the first format (its room unbounded) refused in words: train it again", "train it again" in why["first"], why["first"])
    check("a state of another size than its own description refused as ValueError in words (it raised RuntimeError: size mismatch)",
          why["mismatched"].startswith("its weights do not fit its own description (RuntimeError"), why["mismatched"])
    check("a description out of bounds refused before anything is allocated (channels 10^9), a number that is no number (NaN), a room not the bounded one",
          "channels" in why["huge"] and "between" in why["huge"] and "ld_mean" in why["nan"] and "bounded" in why["free"], why)
    try:
        have = ds.listing(kit)
        listed = {e["id"]: e for e in have["instruments"]}
        err = ""
    except Exception as e:
        have, listed, err = {}, {}, f"{type(e).__name__}: {e}"
    check("the listing with all of them beside a good one: it never raises, the good one plays, each other listed with its why",
          not err and have.get("count") == 1 and listed.get("user:good", {}).get("ok") is True
          and all(listed.get(f"user:{k}", {}).get("ok") is False and listed[f"user:{k}"].get("why") for k in ("first", "mismatched", "huge", "nan", "free")),
          err or {k: (v.get("ok"), v.get("why")) for k, v in listed.items()})
    lone = td / "lone"
    (lone / "user" / "ddsp").mkdir(parents=True)
    torch.save(mism, str(lone / "user" / "ddsp" / "mismatched.ddsp.pt"))
    try:
        ds.resolve(lone, "")
        said = ""
    except ds.Refused as e:
        said = str(e)
    one = ds.listing(lone)
    check("only a broken one here: the listing says it with its why and is not empty (the page says «none reads», not «none here»); the step refuses in words",
          one["count"] == 0 and one["empty"] == "" and one["instruments"][0]["ok"] is False and said == ds.NONE_HERE, (one, said))

# ── HERESY 3239: a gate that can fail, on material of its own (nothing private needed) ────────────────────────────
# The «recording» is a small instrument's own sound, so the instrument passes on it, and each degenerate twin of it must fail for its own reason.
inst = ds.new(channels=48, rnn=48, n_harmonics=40, reverb_s=0.3, ld_mean=-25.0, ld_std=6.0, midi_lo=55, midi_hi=69).eval()
wn = int(round(2.0 * R / ds.HOP)) * ds.HOP
wT = ds.frames_for(wn)
own = []
for i in range(10):
    f = (196.0 * 2 ** ((i % 5) / 12) * 2 ** (0.04 * np.sin(np.linspace(0, 6, wT)) / 12)).astype(np.float32)     # 4 cents of vibrato: steady frames
    ld = (-25.0 + 4.0 * np.sin(np.linspace(0, 3 + i, wT))).astype(np.float32)
    own.append((ds.play(inst, f, ld, wn), f, ld, np.ones(wT, np.float32)))
mine = dt.measures(inst, own, wn)
check(f"the instrument on its own sound passes every gate, each a finite number: {dt.said(mine)}",
      mine["gates_ok"] and all(g["ok"] and g["value"] is not None for g in mine["gates"].values()) and set(mine["gates"]) == set(dt.GATES), mine)
check(f"the breath is measured (between the harmonics above 1 kHz: the original's {mine['breath_share_original']}, the model's {mine['breath_share_model']}) "
      f"and the noise's magnitudes (median {mine['noise_mag_median']})", mine["breath_gap_db"] is not None and abs(mine["breath_gap_db"]) < 0.5
      and mine["noise_mag_median"] and mine["noise_mag_median"] > 1e-4, mine)
with torch.no_grad():
    nb = inst.cfg["noise_bias"]
    inst.cfg["noise_bias"] = -30.0                                             # the noise at exp_sigmoid's floor: round 1's way
    dead = dt.measures(inst, own, wn)
    inst.cfg["noise_bias"] = nb
check(f"its twin whose noise sits at the floor fails the breath gate, in words: «{dead['refused']}»",
      not dead["gates_ok"] and not dead["gates"]["breath_gap_db"]["ok"] and "breath_gap_db" in dead["refused"] and dead["noise_mag_median"] < 1e-5, dead)
with torch.no_grad():
    inst.room_gain.fill_(50.0)                                                 # a bounded room at its top: as loud as the dry
    wetm = dt.measures(inst, own, wn)
    inst.room_gain.fill_(ds.ROOM_GAIN0)
check(f"its twin whose bounded room is turned to the top fails the room gate ({wetm['room_wet_db']:+.1f} dB; the old bound ≤ 0 dB could never fail a bounded room)",
      not wetm["gates"]["room_wet_db"]["ok"] and "room_wet_db" in wetm["refused"], wetm["gates"])
few = dt.measures(inst, own[:3], wn)
none = dt.measures(inst, [], wn)
check(f"three windows fail the gate («{few['refused']}»), no window fails it in words without a traceback («{dt.said(none)}»)",
      not few["gates_ok"] and "windows" in few["refused"] and not none["gates_ok"] and "windows" in none["refused"] and "fail" in dt.said(none), (few["refused"], none))
v = dt.gate_verdict(dict(mine, level_gap_db=float("nan"), centroid_ratio=None))
v2 = dt.gate_verdict({k: val for k, val in mine.items() if k != "breath_gap_db"})
check(f"a measure that is no number or was not taken fails its gate, never passes it: «{v['refused']}»; «{v2['refused']}»",
      not v["gates_ok"] and "level_gap_db not measured" in v["refused"] and "centroid_ratio not measured" in v["refused"]
      and not v2["gates_ok"] and "breath_gap_db not measured" in v2["refused"], (v["refused"], v2["refused"]))
three = dt.measures(inst, [w[:3] for w in own], wn)
check("windows without pyin's confidence: the breath is not measured and its gate fails saying so (never a pass on nothing)",
      three["breath_gap_db"] is None and not three["gates"]["breath_gap_db"]["ok"] and "breath_gap_db not measured" in three["refused"], three["refused"])

# the command line: a material folder of its own (one run in ten its validation split), a first-format save, a garbled one
with tempfile.TemporaryDirectory() as td:
    out = Path(td) / "out"
    out.mkdir()
    audio, f0a, confa, lda, runs = [], [], [], [], []
    at = fat = 0
    count = {"val": 0, "train": 0}
    for s in range(0, 7 * 10000, 7):
        if min(count.values()) >= 6:
            break
        r = {"file": "synthetic", "s": s, "seconds": 5, "held": False}
        sp = dt.split_of(r)
        if count[sp] >= 6:
            continue
        count[sp] += 1
        rn = 5 * R // ds.HOP * ds.HOP
        rT = ds.frames_for(rn)
        f = np.full(rT, 196.0 * 2 ** ((s % 7) / 12), np.float32)
        ld = (-25.0 + 3.0 * np.sin(np.linspace(0, 5, rT))).astype(np.float32)
        x = ds.play(inst, f, ld, rn)
        runs.append(dict(r, at=at, n=rn, fat=fat, frames=rT))
        audio.append(x), f0a.append(f), confa.append(np.ones(rT, np.float32)), lda.append(ld)
        at, fat = at + rn, fat + rT
    for nm, arr in (("audio", audio), ("f0", f0a), ("conf", confa), ("ld", lda)):
        np.save(out / f"{nm}.npy", np.concatenate(arr))
    (out / "runs.json").write_text(json.dumps(runs), encoding="utf-8")
    (out / "stats.json").write_text(json.dumps({"stats": {"ld_mean": -25.0, "ld_std": 6.0, "midi_lo": 55, "midi_hi": 69}}), encoding="utf-8")
    ds.save(inst, out / "good.ddsp.pt")
    st = {k: v for k, v in inst.state_dict().items() if not k.startswith("room_")}
    st["room"] = torch.randn(int(R * 0.3)) * 0.3                                 # the first format's free taps, loud (round 1: 461× a unit impulse)
    st["head.bias"] = st["head.bias"] - torch.cat([torch.full((1,), 12.0), torch.zeros(inst.k + inst.m)])   # and its dry synth turned far down
    torch.save({"format": "ruach-ddsp/1", "config": {k: v for k, v in inst.cfg.items() if k not in ("noise_bias", "room_kind")}, "meta": "{}",
                "state": st}, str(out / "first.ddsp.pt"))
    (out / "garbled.ddsp.pt").write_bytes(b"not an instrument at all")

    def cli(*args):
        r = subprocess.run([sys.executable, str(LAB / "ddsp_train.py"), *args], capture_output=True, text=True, cwd=str(KIT),
                           env=dict(os.environ, CUDA_VISIBLE_DEVICES=""))
        return r.returncode, r.stdout + r.stderr

    c, o = cli("gate", str(out / "good.ddsp.pt"), str(out), "--json", str(out / "g.json"))
    check(f"«ddsp_train.py gate» on the instrument and its own material: exit {c}, gates pass", c == 0 and "gates pass" in o
          and json.loads((out / "g.json").read_text())["gates_ok"] is True, o[-800:])
    c, o = cli("gate", str(out / "first.ddsp.pt"), str(out))
    check(f"a first-format save (a free loud room, the dry far down) is measured, not refused unread: exit {c}, its measures in words",
          c == 2 and "refused:" in o and "level_gap_db" in o and "room_wet_db" in o and "ruach-ddsp/1" in o and "Traceback" not in o, o[-900:])
    c, o = cli("gate", str(out / "garbled.ddsp.pt"), str(out))
    check(f"a garbled save: exit {c}, «the save does not read», no traceback", c == 2 and "does not read" in o and "Traceback" not in o, o[-600:])
    (out / "best.ddsp.pt").symlink_to(out / "first.ddsp.pt")
    made = KIT / ds.USER / "gate-probe-v1.ddsp.pt"
    c, o = cli("export", str(out), "gate-probe-v1", "--to", "user", "--force")
    check(f"export with --force still refuses the first format: exit {c}, nothing written, said why", c == 2 and not made.exists()
          and "--force cannot export" in o and "Traceback" not in o, o[-700:])
    if made.exists():
        made.unlink()
    # the verifier's follow-up (3239, 04.12): a material folder missing or incomplete is refused in words, exit 2, never a traceback
    empty = Path(td) / "empty"
    empty.mkdir()
    c, o = cli("gate", str(out / "good.ddsp.pt"), str(empty))
    check(f"the gate on a good save and an empty material folder: exit {c}, «lacks audio.npy …: prepare it first», no traceback",
          c == 2 and "lacks" in o and "audio.npy" in o and "prepare" in o and "Traceback" not in o, o[-700:])
    half = Path(td) / "half"
    half.mkdir()
    for nm in ("f0", "conf", "ld"):
        (half / f"{nm}.npy").write_bytes((out / f"{nm}.npy").read_bytes())
    (half / "runs.json").write_text((out / "runs.json").read_text(), encoding="utf-8")
    (half / "stats.json").write_text((out / "stats.json").read_text(), encoding="utf-8")
    (half / "audio.npy").write_bytes(b"not an array at all")
    c, o = cli("gate", str(out / "good.ddsp.pt"), str(half))
    check(f"a material folder whose audio does not read: exit {c}, «the material folder … does not read», no traceback",
          c == 2 and "material folder" in o and "does not read" in o and "Traceback" not in o, o[-700:])
    (empty / "best.ddsp.pt").symlink_to(out / "good.ddsp.pt")
    made = KIT / ds.USER / "gate-probe-nodata.ddsp.pt"
    c, o = cli("export", str(empty), "gate-probe-nodata", "--to", "user")
    check(f"export of a good save beside no material: exit {c}, nothing written, «not exported: … lacks», no traceback", c == 2 and not made.exists()
          and "not exported" in o and "lacks" in o and "Traceback" not in o, o[-700:])
    if made.exists():
        made.unlink()
check(f"a breath not measured is said without a unit after it: «{dt.said(three)[:160]}…»",
      "not measured dB" not in dt.said(three) and "above 1 kHz not measured of the original's" in dt.said(three), dt.said(three))

# ── HERESY 3263: prepare keeps only the runs pyin hears a pitch in for most of their frames ───────────────────────────
import soundfile as sf  # noqa: E402

with tempfile.TemporaryDirectory() as td:
    bank = Path(td) / "bank"
    (bank / "files" / "a" / "p000").mkdir(parents=True)
    (bank / "plan.json").write_text(json.dumps({"range": [55, 67], "files": [{"id": "a", "title": "a"}]}), encoding="utf-8")
    t = np.arange(5 * R) / R
    tone = 0.3 * sum(np.sin(2 * np.pi * 220.0 * k * t) / k for k in range(1, 6))             # five seconds a pitch is heard in throughout
    rn = np.random.default_rng(3)
    mostly = np.concatenate([tone[:R], 0.2 * rn.uniform(-1, 1, 4 * R)])                      # one second of it, then four of hiss
    sound = np.concatenate([tone, np.zeros(R), mostly, np.zeros(R)]).astype(np.float32)
    sf.write(str(bank / "files" / "a" / "p000" / "winds.flac"), sound, R)
    rows = [{"kept": i < 5 or 6 <= i < 11} for i in range(12)]                               # two runs: 0–5 s and 6–11 s
    (bank / "files" / "a" / "rows.json").write_text(json.dumps(rows), encoding="utf-8")
    got = {}
    for v, name in ((0.0, "all"), (0.7, "heard")):
        o = Path(td) / name
        r = subprocess.run([sys.executable, str(LAB / "ddsp_train.py"), "prepare", str(bank), str(o), "--min-s", "3", "--workers", "2", "--voiced", str(v)],
                           capture_output=True, text=True, cwd=str(KIT), env=dict(os.environ, CUDA_VISIBLE_DEVICES=""))
        try:
            got[name] = (json.loads((o / "runs.json").read_text()), json.loads((o / "stats.json").read_text()))
        except (OSError, ValueError):
            got[name] = (None, r.stdout[-400:] + r.stderr[-400:])
    allr, heard = got["all"], got["heard"]
    check(f"prepare without --voiced keeps both runs, the mostly hissing one too ({len(allr[0] or [])} runs)", allr[0] is not None and len(allr[0]) == 2, allr[1])
    check(f"with --voiced 0.7 only the run heard in most of its frames stays, the other dropped and counted "
          f"({len(heard[0] or [])} run kept, {heard[1].get('dropped_runs') if isinstance(heard[1], dict) else heard[1]} dropped)",
          heard[0] is not None and len(heard[0]) == 1 and heard[0][0]["s"] == 0 and heard[1]["dropped_runs"] == 1 and heard[1]["voiced_min"] == 0.7
          and (Path(td) / "heard" / "dropped.json").is_file(), heard[1])

    # the verifier's follow-up (3263, 04.12): a share out of 0…1, nothing kept, nothing left to train on: each refused in words, exit 2
    def prep(name, *extra):
        o = Path(td) / name
        r = subprocess.run([sys.executable, str(LAB / "ddsp_train.py"), "prepare", str(bank), str(o), "--min-s", "3", "--workers", "2", *extra],
                           capture_output=True, text=True, cwd=str(KIT), env=dict(os.environ, CUDA_VISIBLE_DEVICES=""))
        return r.returncode, r.stdout + r.stderr, o

    c, o, od = prep("percent", "--voiced", "70")
    check(f"--voiced 70 (a percent, not a share) refused before anything is measured: exit {c}, «0…1», no folder made, no traceback",
          c == 2 and "not prepared" in o and "0…1" in o and not od.exists() and "Traceback" not in o, o[-600:])
    c, o, od = prep("nan", "--voiced", "nan")
    check(f"--voiced nan refused too: exit {c}", c == 2 and "not prepared" in o and "Traceback" not in o, o[-600:])
    c, o, od = prep("none", "--only", "zzzz")
    check(f"no run kept (--only matches nothing): exit {c}, «no run kept», nothing written, no traceback",
          c == 2 and "no run kept" in o and not (od / "audio.npy").exists() and "Traceback" not in o, o[-600:])
    c, o, od = prep("allheld", "--held", "a")
    check(f"every kept run held out: exit {c}, «nothing left to learn from», nothing written, no traceback",
          c == 2 and "nothing left to learn from" in o and not (od / "audio.npy").exists() and "Traceback" not in o, o[-600:])

# ── the measures and the gate: the first duduk's failure is caught ──────────────────────────────────────────────────
DATA = KIT / "training" / "ddsp-duduk"
if not (DATA / "runs.json").is_file():
    print("  --    the duduk's material is not here (training/ddsp-duduk/, private): the splits and the gate on it were not run", flush=True)
else:
    data = dt.Data(DATA)
    sp = {k: [r for r in data.runs if r["split"] == k] for k in ("train", "val", "test")}
    files = {k: {r["file"] for r in v} for k, v in sp.items()}
    keys = {k: {(r["file"], r["s"]) for r in v} for k, v in sp.items()}
    check(f"three splits, none in another: {len(sp['train'])} training runs, {len(sp['val'])} validation runs (one in ten), {len(sp['test'])} test runs "
          f"(the held-out files only); the test files never in the training or the validation",
          sp["val"] and sp["test"] and not (keys["train"] & keys["val"]) and not (files["test"] & (files["train"] | files["val"]))
          and 0.05 < len(sp["val"]) / (len(sp["train"]) + len(sp["val"])) < 0.15 and all(r["held"] for r in sp["test"]),
          {k: len(v) for k, v in sp.items()})
    again = dt.Data(DATA)
    check("the split stays put: read again, every run in the same split", [r["split"] for r in again.runs] == [r["split"] for r in data.runs])
    trained = DATA / "best.ddsp.pt"
    m = ds.load(trained)[0] if trained.is_file() else ds.new(channels=48, rnn=48, n_harmonics=60, reverb_s=0.3, **data.info["stats"]).eval()
    val, vn = data.held_set(2.0, 6, which="val")

    class Degenerate(torch.nn.Module):
        """The first duduk's way, on purpose: the dry synth 40 dB under, a room 30 times the dry's amplitude."""

        def __init__(self, inner):
            super().__init__()
            self.inner = inner

        def room_ir(self):
            return self.inner.room_ir() / self.inner.room_ir().pow(2).sum().sqrt() * 30.0

        def forward(self, f, ld, n, generator=None, breath=1.0, room=True):
            y = self.inner(f, ld, n, generator=generator, breath=breath, room=False) * 0.01
            return y + ds.fft_convolve(y, self.room_ir()) if room else y

    bad_m = dt.measures(Degenerate(m).eval(), val, vn)
    fails = sorted(k for k, g in bad_m["gates"].items() if not g["ok"])
    check(f"a degenerate fit (the dry 40 dB under, a room +29.5 dB) fails the gate: {', '.join(fails)} ({bad_m['level_gap_db']:+.1f} dB, room {bad_m['room_wet_db']:+.1f} dB)",
          not bad_m["gates_ok"] and {"level_gap_db", "room_wet_db"} <= set(fails), bad_m)
    good = dt.measures(m, val, vn)
    print(f"  ..    {'the trained instrument' if trained.is_file() else 'a fresh one'} on {len(val)} validation windows: {dt.said(good)}", flush=True)
    check("the measures say every gate with its bounds, the bands of the typical frame, the mean share beside the typical one",
          set(good["gates"]) == set(dt.GATES) and len(good["bands_model_db"]) == len(dt.BANDS) - 1 and "hf_mean_share_original" in good)
    if trained.is_file():
        with tempfile.TemporaryDirectory() as td2:
            td2 = Path(td2)
            for f in ("audio.npy", "f0.npy", "conf.npy", "ld.npy", "runs.json", "stats.json"):
                (td2 / f).symlink_to(DATA / f)
            torch.save({"format": ds.FORMAT, "config": dict(m.cfg), "meta": "{}",
                        "state": dict({k: v for k, v in m.state_dict().items()}, **{"head.bias": m.state_dict()["head.bias"] - torch.cat(
                            [torch.full((1,), 12.0), torch.zeros(m.k + m.m)])})}, str(td2 / "best.ddsp.pt"))
            r = subprocess.run([sys.executable, str(LAB / "ddsp_train.py"), "export", str(td2), "gate-probe", "--to", "user"], capture_output=True, text=True,
                               cwd=str(KIT), env=dict(os.environ, CUDA_VISIBLE_DEVICES=""))
            made = KIT / ds.USER / "gate-probe.ddsp.pt"
            check(f"the export refuses a save whose dry synth is turned far down (its amplitude's bias −12): exit {r.returncode}, nothing written, said why",
                  r.returncode == 2 and not made.exists() and "not exported" in r.stdout and "level_gap_db" in r.stdout, (r.returncode, r.stdout[-600:], r.stderr[-600:]))
            if made.exists():
                made.unlink()
    first = DATA / "r1-unbounded" / "best.ddsp.pt"
    if first.is_file():                                                        # HERESY 3239: the real round 1, measured as it would have sounded
        g1 = dt.gate(first, DATA)
        check(f"round 1's duduk (its free room 461× a unit impulse, its noise at the floor) is refused by the gate, its measures in words: «{g1['refused']}»",
              not g1["gates_ok"] and g1["format"] == "ruach-ddsp/1" and "level_gap_db" in g1["refused"] and "room_wet_db" in g1["refused"]
              and "train it again" in g1["refused"], dt.said(g1))
    if trained.is_file():
        g2 = dt.gate(trained, DATA)
        failing = [k for k, gg in g2["gates"].items() if not gg["ok"]]
        print(f"  ..    round 2's duduk (training/ddsp-duduk/best.ddsp.pt) at the gate: {dt.said(g2)}", flush=True)
        check("its verdict is honest: it passes only when every gate stands, and a refusal names exactly the gates that fail",
              g2["gates_ok"] == (not failing) and all(k in g2["refused"] for k in failing) and (g2["refused"] == "") == (not failing), (failing, g2["refused"]))

print(("\n" + str(len(bad)) + " FAILED: " + "; ".join(bad)) if bad else "\nall passed")
sys.exit(1 if bad else 0)
