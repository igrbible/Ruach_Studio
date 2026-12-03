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

print(("\n" + str(len(bad)) + " FAILED: " + "; ".join(bad)) if bad else "\nall passed")
sys.exit(1 if bad else 0)
