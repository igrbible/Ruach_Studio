"""HERESY 3175 (DAW Ф3 · 04): a DDSP instrument trained from a bank's cleaned recording (lab/ddsp_synth.py is the instrument). The material is the
Bank Builder's own (HERESY 2031): the seconds it kept as «wind alone» (the winds stem standing 12 dB over the rest, pitched, no voice, the Listener
hearing nothing else) in runs of min_s seconds or more, read from the winds stems of its pieces. A file the --held pattern names is held out:
never trained on, the test of the model. One training run in ten (by a hash of its file and second, so it stays put) is the validation split:
never trained on either, the save is chosen on it and the export is gated on it, so the test is never what chose the model (HERESY 3184).

The measures (HERESY 3184, after the first duduk, which beat the sine and still sounded like trash): the multi-scale spectral loss against the
sine baseline; the dry synth's level against the original's (the first duduk's sat 40 dB under it and let its room make the sound); the share of
the power above 4 kHz and the spectral centroid of the typical frame, the model's against the original's, and the median level of every band; the
noise's share of the dry sound; the room's energy against the dry sound's (the first duduk's +26.6 dB). An export is refused unless the level gap,
the share above 4 kHz, the centroid and the room stand within GATES on the validation split (--force exports anyway and the file says so). The pitch error is a pipeline sanity check only: the dry synth is
driven by the phrase's own pitch and its harmonics are k·f0 by construction, so a good model and a bad one read the same there.

    ddsp_train.py prepare BANK OUT [--only REGEX] [--held REGEX] [--min-s 3] [--workers 8]   the runs, their pitch and loudness, into OUT/
    ddsp_train.py train OUT [--steps 30000] [--batch 16] [--seconds 2] [--lr 1e-3]          on the card CUDA_VISIBLE_DEVICES names; OUT/STOP stops it
    ddsp_train.py eval MODEL OUT [--json FILE]                                               the test (the held-out files): the measures, the pitch sanity check
    ddsp_train.py export OUT NAME [--title T] [--to studio|user] [--force]                   the best save, if it passes GATES on the validation split, as the
                                                                                             Studio's instrument (models/refiner/ddsp/, private, never in git)
                                                                                             or the user's own (user/ddsp/)

OUT holds the material (audio.npy, f0.npy, conf.npy, ld.npy, runs.json, stats.json), the log (train.log, loss.json, eval.json) and the saves
(last.pt, best.ddsp.pt). Nothing of it is in git: it lives in training/ beside the other runs."""
import argparse
import json
import math
import os
import re
import sys
import time
import zlib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
KIT = HERE.parent
sys.path.insert(0, str(HERE))
import ddsp_synth as ds  # noqa: E402

PIECE_S = 600                                   # the Bank Builder's pieces (bankbuilder.PIECE_S)
VAL_EVERY = 10                                  # one training run in ten is the validation split
HF_HZ = 4000.0
BANDS = (0, 250, 500, 1000, 2000, 3000, 4000, 6000, 8000, 11000, 16000, 22050)
GATES = {"level_gap_db": (-6.0, 6.0),           # the dry synth's RMS against the original's (dB): the sound is the synth's, not its room's (the first duduk: −40)
         "hf_gap_db": (-10.0, 10.0),            # the typical frame's share of power above 4 kHz, the model's against the original's (dB)
         "centroid_ratio": (0.67, 1.5),         # the typical frame's spectral centroid, the model's over the original's
         "room_wet_db": (-120.0, 0.0)}          # the room's energy against the dry sound's: never over it (the first duduk: +26.6; bounded since HERESY 3184)


def split_of(r):
    """A run's split: "test" (a held-out file), "val" (one training run in ten, by a hash of its file and second) or "train"."""
    if r.get("held"):
        return "test"
    return "val" if zlib.crc32(f"{r['file']}:{r['s']}".encode("utf-8")) % VAL_EVERY == 0 else "train"


def _runs(rows, min_s):
    kept = [bool(r.get("kept")) for r in rows]
    out, i = [], 0
    while i < len(kept):
        if kept[i]:
            j = i
            while j < len(kept) and kept[j] and (j == i or j % PIECE_S):   # a run never crosses a piece's edge
                j += 1
            if j - i >= min_s:
                out.append((i, j))
            i = j
        else:
            i += 1
    return out


def _measure(job):
    """One run: its sound at the model's rate, its pitch (in the bank's range), its loudness."""
    import soundfile as sf
    import librosa
    path, a, b, lo, hi = job
    info = sf.info(path)
    x, sr = sf.read(path, start=int(a * info.samplerate), stop=int(b * info.samplerate), dtype="float32", always_2d=True)
    x = x.mean(axis=1)
    if sr != ds.RATE:
        x = librosa.resample(x, orig_sr=sr, target_sr=ds.RATE, res_type="soxr_hq")
    T = ds.frames_for(len(x))
    f0, conf = ds.pitch(x, ds.RATE, ds.HOP, T, lo=lo, hi=hi)
    if f0 is None:
        return None
    return x.astype(np.float32), f0, conf, ds.loudness(x, ds.RATE, ds.HOP, T)


def prepare(bank, out, only="", held="", min_s=3, workers=8):
    w = KIT / "datasets" / "banks" / bank
    plan = json.loads((w / "plan.json").read_text(encoding="utf-8"))
    rng = plan.get("range") or [52, 76]
    lo, hi = float(ds.midi_to_hz(rng[0] - 5)), float(ds.midi_to_hz(rng[1] + 7))
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    jobs, meta = [], []
    for f in plan["files"]:
        fd = w / "files" / f["id"]
        if only and not re.search(only, f["id"] + " " + f.get("title", ""), re.I):
            continue
        if not (fd / "rows.json").is_file():
            continue
        rows = json.loads((fd / "rows.json").read_text(encoding="utf-8"))
        for a, b in _runs(rows, int(min_s)):
            k = a // PIECE_S
            stem = fd / f"p{k:03d}" / "winds.flac"
            if not stem.is_file():
                continue
            jobs.append((str(stem), a - k * PIECE_S, b - k * PIECE_S, lo, hi))
            meta.append({"file": f["id"], "s": a, "seconds": b - a, "held": bool(held and re.search(held, f["id"] + " " + f.get("title", ""), re.I))})
    print(f"{len(jobs)} runs, {sum(m['seconds'] for m in meta) / 60:.1f} min ({sum(m['seconds'] for m in meta if m['held']) / 60:.1f} held out); "
          f"pitch looked for in {lo:.0f}–{hi:.0f} Hz", flush=True)
    audio, f0s, confs, lds, runs = [], [], [], [], []
    at = fat = 0
    with ProcessPoolExecutor(max_workers=int(workers)) as ex:
        for i, (m, got) in enumerate(zip(meta, ex.map(_measure, jobs, chunksize=1))):
            if got is None:
                continue
            x, f0, conf, ld = got
            runs.append(dict(m, at=at, n=len(x), fat=fat, frames=len(f0)))
            audio.append(x), f0s.append(f0), confs.append(conf), lds.append(ld)
            at += len(x)
            fat += len(f0)
            if i % 20 == 0:
                print(f"  {i + 1}/{len(jobs)}", flush=True)
    np.save(out / "audio.npy", np.concatenate(audio))
    np.save(out / "f0.npy", np.concatenate(f0s))
    np.save(out / "conf.npy", np.concatenate(confs))
    np.save(out / "ld.npy", np.concatenate(lds))
    (out / "runs.json").write_text(json.dumps(runs, ensure_ascii=False), encoding="utf-8")
    tr = [r for r in runs if not r["held"]]
    f0 = np.concatenate([f0s[i] for i, r in enumerate(runs) if not r["held"]])
    conf = np.concatenate([confs[i] for i, r in enumerate(runs) if not r["held"]])
    ld = np.concatenate([lds[i] for i, r in enumerate(runs) if not r["held"]])
    v = conf >= 0.5
    midi = ds.hz_to_midi(f0[v])
    stats = {"ld_mean": float(ld[v].mean()), "ld_std": float(ld[v].std()), "midi_lo": float(np.percentile(midi, 2)),
             "midi_hi": float(np.percentile(midi, 98)), "midi_mean": float(midi.mean())}
    info = {"bank": bank, "only": only, "held": held, "min_s": min_s, "rate": ds.RATE, "hop": ds.HOP, "pitch_range_hz": [lo, hi],
            "train_min": round(sum(r["n"] for r in tr) / ds.RATE / 60, 2), "held_min": round(sum(r["n"] for r in runs if r["held"]) / ds.RATE / 60, 2),
            "runs": len(runs), "voiced_share": round(float(v.mean()), 3), "stats": stats, "made": time.strftime("%Y-%m-%d %H:%M")}
    (out / "stats.json").write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(info, ensure_ascii=False), flush=True)


class Data:
    def __init__(self, out):
        out = Path(out)
        self.audio = np.load(out / "audio.npy", mmap_mode="r")
        self.f0 = np.load(out / "f0.npy")
        self.ld = np.load(out / "ld.npy")
        self.conf = np.load(out / "conf.npy")
        self.runs = json.loads((out / "runs.json").read_text(encoding="utf-8"))
        self.info = json.loads((out / "stats.json").read_text(encoding="utf-8"))
        for r in self.runs:
            r["split"] = split_of(r)

    def windows(self, which, seconds):
        """The runs of a split long enough for windows of `seconds`: which "train", "val" or "test" (True the test, False the training)."""
        which = {True: "test", False: "train"}.get(which, which) if isinstance(which, bool) else which
        n = int(round(seconds * ds.RATE / ds.HOP)) * ds.HOP
        T = ds.frames_for(n)
        rs = [r for r in self.runs if r["split"] == which and r["n"] >= n + ds.HOP and r["frames"] >= T]
        return rs, n, T

    def cut(self, r, s, n, T):
        return (np.asarray(self.audio[r["at"] + s * ds.HOP:r["at"] + s * ds.HOP + n]), self.f0[r["fat"] + s:r["fat"] + s + T],
                self.ld[r["fat"] + s:r["fat"] + s + T])

    def batch(self, rng, rs, n, T, size):
        w = np.array([r["n"] - n for r in rs], np.float64)
        pick = rng.choice(len(rs), size=size, p=w / w.sum())
        xs, fs, ls = [], [], []
        for i in pick:
            r = rs[i]
            s = int(rng.integers(0, min(r["frames"] - T, (r["n"] - n) // ds.HOP) + 1))
            x, f, ld = self.cut(r, s, n, T)
            xs.append(x), fs.append(f), ls.append(ld)
        return np.stack(xs), np.stack(fs), np.stack(ls)

    def held_set(self, seconds, most=48, which="test"):
        rs, n, T = self.windows(which, seconds)
        out = []
        for r in rs:
            for s in range(0, min(r["frames"] - T, (r["n"] - n) // ds.HOP) + 1, T):
                out.append(self.cut(r, s, n, T))
        step = max(1, len(out) // most)
        return out[::step][:most], n


def _frames(a):
    """The power spectra of a sound's frames (2048 samples, hop 512, Hann)."""
    a = np.asarray(a, np.float64).reshape(-1)
    idx = np.arange(0, max(1, len(a) - 2048 + 1), 512)
    a = np.pad(a, (0, max(0, 2048 - len(a))))
    return np.abs(np.fft.rfft(np.stack([a[i:i + 2048] for i in idx]) * np.hanning(2048), axis=1)) ** 2


def _rms(a):
    return float(np.sqrt(np.mean(np.asarray(a, np.float64) ** 2)))


def measures(model, wins, n, dev="cpu", seed=ds.SEED):
    """The model on windows of a split, each resynthesized from its own pitch and loudness (the noise from one seeded generator, so the dry
    sound with its room, without it and without its noise differ only by them): its spectral loss and the sine's; the dry synth's level against
    the original's (the median over the windows); the room's energy against the dry sound's; the noise's share of the dry sound; and the typical
    frame's timbre, the model's (its room in) against the original's over the frames where the original sounds (within 60 dB of its loudest):
    the median of the frames' shares of power above HF_HZ and of their spectral centroids, the median level of every band in BANDS. Typical, not
    mean: a recording's power above 4 kHz comes in bursts (the first duduk's material: 4–6 kHz −0.4 dB in the mean, −26.3 dB in the median
    frame), which a model led by pitch and loudness does not play and DDSP's log-magnitude loss does not ask of it; the mean share is kept beside
    it (hf_mean_*) for the record. Each GATE with its bounds and whether it stands within them."""
    import torch
    was = model.training
    model.eval()
    L, B, gap, ns, PX, PY = [], [], [], [], [], []
    with torch.no_grad():
        for x, f, ld in wins:
            x = np.ascontiguousarray(x, np.float32)
            ft = torch.from_numpy(np.ascontiguousarray(f))[None].to(dev)
            lt = torch.from_numpy(np.ascontiguousarray(ld))[None].to(dev)
            xt = torch.from_numpy(x.copy())[None].to(dev)
            y = model(ft, lt, n, generator=torch.Generator().manual_seed(seed))
            dry = model(ft, lt, n, generator=torch.Generator().manual_seed(seed), room=False)
            harm = model(ft, lt, n, breath=0, room=False)
            L.append(float(ds.spectral_loss(y, xt)))
            B.append(float(ds.spectral_loss(torch.from_numpy(ds.sine_like(f, x)).to(dev)[None], xt)))
            y, dry, harm = (t[0].float().cpu().numpy() for t in (y, dry, harm))
            gap.append(20 * math.log10(max(_rms(dry), 1e-12) / max(_rms(x), 1e-12)))
            ns.append(_rms(dry - harm) ** 2 / max(_rms(dry) ** 2, 1e-24))
            px, py = _frames(x), _frames(y)
            on = px.sum(1) > px.sum(1).max() * 1e-6
            PX.append(px[on]), PY.append(py[on])
        ir = model.room_ir() if hasattr(model, "room_ir") else model.room[1:]       # an instrument of the first format: its free room
        wet = float(ir.double().pow(2).sum().item())
    if was:
        model.train()
    PX, PY = np.concatenate(PX), np.concatenate(PY)
    fq = np.fft.rfftfreq(2048, 1.0 / ds.RATE)
    hi = fq >= HF_HZ

    def typical(P):
        tot = np.maximum(P.sum(1), 1e-30)
        return float(np.median(P[:, hi].sum(1) / tot)), float(np.median((P * fq).sum(1) / tot)), float(P[:, hi].sum() / max(P.sum(), 1e-30))

    (hm, cm, mm), (ho, co, mo) = typical(PY), typical(PX)
    band = lambda P: [round(10 * math.log10(float(np.median(P[:, (fq >= a) & (fq < b)].sum(1))) + 1e-30), 1) for a, b in zip(BANDS[:-1], BANDS[1:])]
    res = {"windows": len(wins), "seconds": round(n / ds.RATE, 2), "frames": int(len(PX)),
           "loss_model": round(float(np.mean(L)), 4), "loss_sine": round(float(np.mean(B)), 4),
           "beats_sine_in": f"{sum(1 for a, b in zip(L, B) if a < b)}/{len(L)}",
           "level_gap_db": round(float(np.median(gap)), 2), "room_wet_db": round(10 * math.log10(max(wet, 1e-12)), 2),
           "noise_share": round(float(np.median(ns)), 5),
           "hf_share_model": float(f"{hm:.3g}"), "hf_share_original": float(f"{ho:.3g}"),
           "hf_gap_db": round(10 * math.log10(max(hm, 1e-12) / max(ho, 1e-12)), 2),
           "hf_mean_share_model": float(f"{mm:.3g}"), "hf_mean_share_original": float(f"{mo:.3g}"),
           "centroid_model_hz": round(cm, 1), "centroid_original_hz": round(co, 1), "centroid_ratio": round(cm / max(co, 1e-9), 3),
           "bands_hz": list(BANDS), "bands_model_db": band(PY), "bands_original_db": band(PX)}
    res["gates"] = {k: {"value": res[k], "within": [lo, hi_], "ok": bool(lo <= res[k] <= hi_)} for k, (lo, hi_) in GATES.items()}
    res["gates_ok"] = all(g["ok"] for g in res["gates"].values())
    return res


def said(m):
    """One line of the measures."""
    return (f"model {m['loss_model']:.4f}, sine {m['loss_sine']:.4f}; dry {m['level_gap_db']:+.1f} dB of the original, room {m['room_wet_db']:+.1f} dB, "
            f"noise {m['noise_share']:.2%} of the dry; the typical frame above 4 kHz {m['hf_gap_db']:+.1f} dB of the original's, centroid "
            f"{m['centroid_model_hz']:.0f} against {m['centroid_original_hz']:.0f} Hz; gates " + ("pass" if m["gates_ok"] else
            "fail (" + ", ".join(k for k, g in m["gates"].items() if not g["ok"]) + ")"))


def _log(out, line):
    with open(Path(out) / "train.log", "a", encoding="utf-8") as fh:
        fh.write(time.strftime("%H:%M:%S ") + line + "\n")
    print(line, flush=True)


def train(out, steps=30000, batch=16, seconds=2.0, lr=1e-3, every=1000, seed=ds.SEED):
    import torch
    out = Path(out)
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    torch.backends.cuda.matmul.allow_tf32 = True
    torch.backends.cudnn.allow_tf32 = True
    data = Data(out)
    rs, n, T = data.windows("train", seconds)
    val, vn = data.held_set(seconds, which="val")
    model = ds.new(**data.info["stats"]).to(dev)
    opt = torch.optim.Adam(model.parameters(), lr=lr)
    sched = torch.optim.lr_scheduler.ExponentialLR(opt, gamma=0.98 ** (1 / 10000))     # DDSP's decay: ×0.98 every 10k steps
    step, best, curve = 0, float("inf"), []
    if (out / "last.pt").is_file():                     # go on from where it stopped
        ck = torch.load(str(out / "last.pt"), map_location=dev, weights_only=False)
        model.load_state_dict(ck["model"]), opt.load_state_dict(ck["opt"]), sched.load_state_dict(ck["sched"])
        step, best, curve = ck["step"], ck["best"], ck["curve"]
        _log(out, f"resumed at step {step}, best validation loss {best:.4f}")
    rng = np.random.default_rng(seed + step)
    _log(out, f"train on {dev} ({os.environ.get('CUDA_VISIBLE_DEVICES', '')}): {len(rs)} runs, windows {n / ds.RATE:.2f} s × {batch}; "
              f"{len(val)} validation windows (the save chosen on them; the test files never seen); "
              f"{sum(p.numel() for p in model.parameters()) / 1e6:.2f} M weights")

    t0, run = time.time(), []
    while step < steps and not (out / "STOP").exists():
        x, f, ld = data.batch(rng, rs, n, T, batch)
        x, f, ld = (torch.from_numpy(np.ascontiguousarray(a)).to(dev) for a in (x, f, ld))
        y = model(f, ld, n)
        loss = ds.spectral_loss(y, x)
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 3.0)
        opt.step(), sched.step()
        step += 1
        run.append(float(loss))
        if step % 50 == 0:
            curve.append({"step": step, "loss": round(float(np.mean(run)), 5), "lr": sched.get_last_lr()[0]})
            _log(out, f"step {step}  loss {np.mean(run):.4f}  {50 / (time.time() - t0):.2f} steps/s")
            run, t0 = [], time.time()
        if step % every == 0 or step == steps:
            m = measures(model, val, vn, dev)
            hl = m["loss_model"]
            curve.append(dict({k: v for k, v in m.items() if k != "gates"}, step=step, val=hl))
            mark = ""
            if hl < best:
                best = hl
                ds.save(model, out / "best.ddsp.pt", {"trained": time.strftime("%Y-%m-%d"), "steps": step, "val_loss": hl,
                                                     "sine_loss": m["loss_sine"], "val": {k: v for k, v in m.items() if k != "gates"}, "data": data.info})
                mark = "  ← best, saved"
            _log(out, f"validation at {step}: {said(m)}{mark}")
            torch.save({"model": model.state_dict(), "opt": opt.state_dict(), "sched": sched.state_dict(), "step": step, "best": best,
                        "curve": curve}, str(out / "last.pt.part"))
            os.replace(out / "last.pt.part", out / "last.pt")
            (out / "loss.json").write_text(json.dumps(curve), encoding="utf-8")
            t0 = time.time()
    _log(out, f"stopped at step {step}, best validation loss {best:.4f}")


def evaluate(model_path, out, seconds=2.0, most=60):
    """The test: the held-out files' windows resynthesized from their own pitch and loudness, measured as measures() says (the model was chosen
    on the validation split, never on these). And a pipeline sanity check that is no measure of the sound: the dry synth's pitch against the
    phrase's (pyin on both, the frames where both hear one), which is right by construction when the pitch reaches the synth intact."""
    import torch
    torch.set_num_threads(min(8, os.cpu_count() or 1))
    model, meta = ds.load(model_path)
    data = Data(out)
    held, n = data.held_set(seconds, most, which="test")
    res = {"model": str(model_path), "steps": meta.get("steps"), "split": "test (the held-out files)"}
    res.update(measures(model, held, n))
    cents = []
    for x, f, ld in held:
        yd = ds.play(model, f, ld, n, room=False)
        T = len(f)
        fy, cy = ds.pitch(yd, ds.RATE, ds.HOP, T, lo=60, hi=1400)
        fx, cx = ds.pitch(x, ds.RATE, ds.HOP, T, lo=60, hi=1400)
        if fy is None or fx is None:
            continue
        both = (cy >= 0.5) & (cx >= 0.5)
        cents += list(np.abs(1200 * np.log2(fy[both] / fx[both])))
    res.update({"pitch_sanity_median_cents": round(float(np.median(cents)), 2) if cents else None, "pitch_sanity_frames": len(cents),
                "pitch_sanity_p90_cents": round(float(np.percentile(cents, 90)), 2) if cents else None,
                "pitch_sanity_is": "a pipeline check only: the synth is driven by the phrase's own pitch, its harmonics k·f0 by construction"})
    return res


def gate(model_path, out, seconds=2.0, most=48):
    """The validation split's measures of a save, the export's gate."""
    import torch
    torch.set_num_threads(min(8, os.cpu_count() or 1))
    model, meta = ds.load(model_path)
    data = Data(out)
    val, n = data.held_set(seconds, most, which="val")
    return dict(measures(model, val, n), split="validation", steps=meta.get("steps"))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("bank"), p.add_argument("out")
    p.add_argument("--only", default=""), p.add_argument("--held", default="")
    p.add_argument("--min-s", type=int, default=3), p.add_argument("--workers", type=int, default=8)
    t = sub.add_parser("train")
    t.add_argument("out")
    t.add_argument("--steps", type=int, default=30000), t.add_argument("--batch", type=int, default=16)
    t.add_argument("--seconds", type=float, default=2.0), t.add_argument("--lr", type=float, default=1e-3)
    t.add_argument("--every", type=int, default=1000)
    e = sub.add_parser("eval")
    e.add_argument("model"), e.add_argument("out"), e.add_argument("--json", default="")
    x = sub.add_parser("export")
    x.add_argument("out"), x.add_argument("name"), x.add_argument("--title", default=""), x.add_argument("--to", choices=("studio", "user"), default="studio")
    x.add_argument("--force", action="store_true", help="export although a gate fails (the instrument's file says so)")
    a = ap.parse_args()
    if a.cmd == "prepare":
        prepare(a.bank, a.out, a.only, a.held, a.min_s, a.workers)
    elif a.cmd == "train":
        train(a.out, a.steps, a.batch, a.seconds, a.lr, a.every)
    elif a.cmd == "eval":
        r = evaluate(a.model, a.out)
        print(json.dumps(r, ensure_ascii=False))
        if a.json:
            Path(a.json).write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
    elif a.cmd == "export":
        import shutil
        dst = (KIT / ds.USER if a.to == "user" else ds.paths.at(ds.STUDIO, KIT)) / (a.name + ds.SUFFIX)
        g = gate(Path(a.out) / "best.ddsp.pt", a.out)
        print("validation: " + said(g), flush=True)
        if not g["gates_ok"] and not a.force:
            bad = [f"{k} {v['value']} (within {v['within'][0]}…{v['within'][1]})" for k, v in g["gates"].items() if not v["ok"]]
            print("not exported: " + "; ".join(bad) + " (--force exports it anyway)", flush=True)
            sys.exit(2)
        m, meta = ds.load(Path(a.out) / "best.ddsp.pt")
        if a.title:
            meta["title"] = a.title
        meta["gates"] = {k: v for k, v in g.items()}
        if not g["gates_ok"]:
            meta["forced"] = True
        dst.parent.mkdir(parents=True, exist_ok=True)
        ds.save(m, dst, meta)
        print(str(dst))


if __name__ == "__main__":
    main()
