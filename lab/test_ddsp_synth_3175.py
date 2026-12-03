"""HERESY 3175 (DAW Ф3 · 04): the DDSP instrument (lab/ddsp_synth.py) on the processor, nothing fetched. The loudness (a full-scale 1 kHz sine 0 dB,
20 dB under it −20 dB, silence the floor); the additive synth (every harmonic at k·f0 within 1 cent, nothing above Nyquist folded back, a render
in pieces the same as a whole one); the instrument played by a known pitch and loudness (its harmonics at k·f0 within 1 cent); its forward pass
deterministic on the processor (twice in this process and once in another, byte for byte); the filtered noise (a band kept, the rest 40 dB
under it); a save read back the same, a file of another kind refused in words, no instrument here said in words; and a duduk phrase held out of
the training resynthesized from its own pitch and loudness beating the sine baseline on the multi-scale spectral loss: the trained instrument
when it is here (training/ddsp-duduk/best.ddsp.pt), else a small one fitted here on the processor on the Bank Builder's duduk (the material is
private: without it that check says it was not run, it never passes silently).
    .venv/bin/python lab/test_ddsp_synth_3175.py"""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

os.environ["CUDA_VISIBLE_DEVICES"] = ""
LAB = Path(__file__).resolve().parent
KIT = LAB.parent
sys.path.insert(0, str(LAB))
import ddsp_synth as ds  # noqa: E402
import torch  # noqa: E402

torch.set_num_threads(min(8, os.cpu_count() or 1))
bad = []
R = ds.RATE


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:300] + ")"), flush=True)
    if not ok:
        bad.append(what)


def peaks_at(y, freqs, rate, spacing):
    """Each expected frequency's measured peak (Hz): a Hann-windowed spectrum zero-padded eight times, the largest bin within ±0.3 semitone of
    it (never nearer a neighbouring harmonic: a quarter of their spacing at most), refined by a parabola through the log magnitudes of it and its
    neighbours."""
    n = len(y)
    N = 1 << (8 * n - 1).bit_length()
    S = np.abs(np.fft.rfft(y * np.hanning(n), N))
    L = np.log(S + 1e-30)
    df = rate / N
    out = []
    for f in freqs:
        half = min(f * (2 ** (0.3 / 12) - 1), spacing / 4)
        a, b = int((f - half) / df), int((f + half) / df) + 1
        i = a + int(np.argmax(S[a:b]))
        p = 0.5 * (L[i - 1] - L[i + 1]) / (L[i - 1] - 2 * L[i] + L[i + 1])
        out.append((i + p) * df)
    return np.array(out), S, df


def cents(a, b):
    return 1200 * np.log2(np.asarray(a) / np.asarray(b))


# ── the loudness ─────────────────────────────────────────────────────────────────────────────────────────────────────
t = np.arange(R * 2) / R
s1k = np.sin(2 * np.pi * 1000 * t)
ld0, ld20 = ds.loudness(s1k), ds.loudness(s1k * 0.1)
check(f"a full-scale 1 kHz sine reads {ld0[20:-20].mean():+.3f} dB (0 ± 0.1), 20 dB under it {ld20[20:-20].mean():+.3f} dB (−20 ± 0.1)",
      abs(ld0[20:-20].mean()) < 0.1 and abs(ld20[20:-20].mean() + 20) < 0.1, (ld0[20:-20].mean(), ld20[20:-20].mean()))
z = ds.loudness(np.zeros(R))
check("silence reads the floor (−100 dB); frames: frame i at sample i·hop, the last one at or past the end",
      float(z.max()) == -ds.LD_RANGE and len(z) == ds.frames_for(R) and (len(z) - 1) * ds.HOP >= R - 1 > (len(z) - 2) * ds.HOP, (z.max(), len(z)))

# ── the additive synth ───────────────────────────────────────────────────────────────────────────────────────────────
f0 = 233.37
n = R * 4
T = ds.frames_for(n)
K = 100
amps = torch.full((1, T, K), 0.01)
y = ds.harmonic(torch.full((1, T), f0), amps, n, R, ds.HOP)[0].numpy()
ks = np.arange(1, K + 1)
inside = ks[ks * f0 < R / 2 - 100]
got, S, df = peaks_at(y, inside * f0, R, f0)
err = np.abs(cents(got, inside * f0))
check(f"the additive synth: {len(inside)} harmonics of {f0} Hz each at k·f0 within 1 cent (worst {err.max():.4f} cent, harmonic {inside[np.argmax(err)]})",
      err.max() < 1.0, err.max())
top = S[int(f0 / df) - 3:int(f0 / df) + 4].max()
fold = [R - k * f0 for k in ks if k * f0 >= R / 2]
leak = max(S[int(f / df) - 4:int(f / df) + 5].max() for f in fold) / top
check(f"the {len(fold)} harmonics at or above Nyquist are silent: nothing folds back (where they would fold {20 * np.log10(leak + 1e-30):.0f} dB under a "
      f"harmonic, the window's leak; folded they would stand level with them)", leak < 1e-4, 20 * np.log10(leak + 1e-30))
glide = torch.from_numpy(np.linspace(200, 400, T).astype(np.float32))[None]
whole = ds.harmonic(glide, amps, n, R, ds.HOP)[0].numpy()
parts = ds.harmonic(glide, amps, n, R, ds.HOP, chunk=4099)[0].numpy()
check("a render in pieces (4099 samples each, the phase carried) is the whole render's own sound", np.max(np.abs(whole - parts)) < 1e-6,
      np.max(np.abs(whole - parts)))

# ── the instrument ───────────────────────────────────────────────────────────────────────────────────────────────────
model = ds.new(channels=64, rnn=64, ld_mean=-30.0, ld_std=8.0, midi_lo=55, midi_hi=69).eval()
f0 = 196.0
n = R * 3
T = ds.frames_for(n)
yd = ds.play(model, np.full(T, f0, np.float32), np.full(T, -20.0, np.float32), n, breath=0, room=False)
seg = yd[R // 2:-R // 2]
inside = ks[ks * f0 < R / 2 - 100]
got, S, df = peaks_at(seg, inside * f0, R, f0)
lv = np.array([S[int(round(g / df))] for g in got])
loud = lv >= lv.max() * 0.01                                     # the harmonics within 40 dB of the strongest
err = np.abs(cents(got[loud], inside[loud] * f0))
check(f"the instrument played at {f0} Hz and −20 dB: its {int(loud.sum())} audible harmonics at k·f0 within 1 cent (worst {err.max():.4f})",
      loud.sum() >= 5 and err.max() < 1.0, (loud.sum(), err.max()))

f0s = (196.0 * 2 ** (np.sin(np.linspace(0, 12, T)) / 12)).astype(np.float32)
lds = np.linspace(-45, -15, T).astype(np.float32)
a = ds.play(model, f0s, lds, n)
b = ds.play(model, f0s, lds, n)
sha = hashlib.sha256(a.tobytes()).hexdigest()
with tempfile.TemporaryDirectory() as td:
    td = Path(td)
    ds.save(model, td / "m.ddsp.pt", {"trained": "test"})
    np.save(td / "f0.npy", f0s), np.save(td / "ld.npy", lds)
    code = ("import sys, hashlib, numpy as np; sys.path.insert(0, sys.argv[1]); import torch; torch.set_num_threads(%d); import ddsp_synth as ds; "
            "m, _ = ds.load(sys.argv[2]); y = ds.play(m, np.load(sys.argv[3]), np.load(sys.argv[4]), %d); print(hashlib.sha256(y.tobytes()).hexdigest())"
            % (torch.get_num_threads(), n))
    other = subprocess.run([sys.executable, "-c", code, str(LAB), str(td / "m.ddsp.pt"), str(td / "f0.npy"), str(td / "ld.npy")],
                           capture_output=True, text=True, env=dict(os.environ, CUDA_VISIBLE_DEVICES="")).stdout.strip()
    check(f"the forward pass on the processor is deterministic: twice here and once in another process from its saved file, byte for byte ({sha[:12]})",
          np.array_equal(a, b) and other == sha, (np.array_equal(a, b), other[:12], sha[:12]))
    m2, meta = ds.load(td / "m.ddsp.pt")
    check("a save read back plays the same sound and keeps what it said", np.array_equal(ds.play(m2, f0s, lds, n), a) and meta.get("trained") == "test")
    (td / "x.ddsp.pt").write_bytes(b"not an instrument")
    try:
        ds.load(td / "x.ddsp.pt")
        check("a file of another kind refused", False)
    except ValueError as e:
        check(f"a file of another kind refused in words: «{e}»", "DDSP" in str(e))
    kit = td / "kit"
    (kit / "user").mkdir(parents=True)
    e = ds.listing(kit)
    try:
        ds.resolve(kit, "")
        refused = ""
    except ds.Refused as x:
        refused = str(x)
    check("no instrument here: the listing and the step say so in words", e["count"] == 0 and e["empty"] == ds.NONE_HERE and refused == ds.NONE_HERE,
          (e, refused))
    (kit / "user" / "ddsp" / "mine").mkdir(parents=True)
    ds.save(model, kit / "user" / "ddsp" / "mine" / "flute.ddsp.pt", {"title": "My flute"})
    (kit / "user" / "ddsp" / "broken.ddsp.pt").write_bytes(b"x")
    e = ds.listing(kit)
    ids = {x["id"]: x for x in e["instruments"]}
    check("the user's own read from user/ddsp/ at any depth by their title; a broken one listed with why, never chosen",
          e["count"] == 1 and ids.get("user:mine/flute", {}).get("name") == "My flute" and ids.get("user:broken", {}).get("ok") is False
          and ds.resolve(kit, "")["id"] == "user:mine/flute", e)

# ── the filtered noise ───────────────────────────────────────────────────────────────────────────────────────────────
M = ds.N_NOISE
band = torch.zeros(1, ds.frames_for(R * 2), M)
band[..., :13] = 1.0                                             # 0 … ~4.1 kHz of 22 kHz in 64 steps
g = torch.Generator().manual_seed(1)
nz = ds.filtered_noise(band, R * 2, ds.HOP, g)[0].numpy()
P = np.abs(np.fft.rfft(nz * np.hanning(len(nz)))) ** 2
fr = np.fft.rfftfreq(len(nz), 1 / R)
lo_p, hi_p = P[(fr > 200) & (fr < 3000)].mean(), P[fr > 7000].mean()
check(f"the filtered noise keeps its band (0–4 kHz) and leaves the rest {10 * np.log10(lo_p / hi_p):.0f} dB under it (over 40)",
      10 * np.log10(lo_p / hi_p) > 40 and len(nz) == R * 2, 10 * np.log10(lo_p / hi_p))

# ── a duduk phrase held out of the training: the instrument against the sine ─────────────────────────────────────────
DATA = KIT / "training" / "ddsp-duduk"
if not (DATA / "runs.json").is_file():
    print("  --    the duduk's material is not here (training/ddsp-duduk/, private): the resynthesis against the sine was not run", flush=True)
else:
    sys.path.insert(0, str(LAB))
    import ddsp_train as dt  # noqa: E402
    data = dt.Data(DATA)
    held, hn = data.held_set(2.0, most=6)
    trained = DATA / "best.ddsp.pt"
    if trained.is_file():
        m, meta = ds.load(trained)
        how = f"the trained instrument ({meta.get('steps')} steps)"
    else:                                                        # no card has trained one yet: a small one fitted here, on the processor
        t0 = time.time()
        rs, wn, wT = data.windows(False, 1.0)
        m = ds.new(channels=48, rnn=48, n_harmonics=60, reverb_s=0.3, **data.info["stats"])
        opt = torch.optim.Adam(m.parameters(), lr=3e-3)
        rng = np.random.default_rng(7)
        for step in range(250):
            x, f, ld = data.batch(rng, rs, wn, wT, 4)
            loss = ds.spectral_loss(m(torch.from_numpy(f), torch.from_numpy(ld), wn), torch.from_numpy(np.ascontiguousarray(x)))
            opt.zero_grad(), loss.backward(), opt.step()
        m.eval()
        how = f"a small one fitted here on the processor (250 steps, {time.time() - t0:.0f} s)"
    L, B = [], []
    for x, f, ld in held:
        xt = torch.from_numpy(np.array(x, np.float32))[None]
        L.append(float(ds.spectral_loss(torch.from_numpy(ds.play(m, f, ld, hn))[None], xt)))
        B.append(float(ds.spectral_loss(torch.from_numpy(ds.sine_like(f, x))[None], xt)))
    check(f"{len(held)} held-out duduk phrases resynthesized from their own pitch and loudness by {how}: multi-scale spectral loss "
          f"{np.mean(L):.3f} against the sine baseline's {np.mean(B):.3f} (better in {sum(1 for p, q in zip(L, B) if p < q)} of {len(L)})",
          np.mean(L) < np.mean(B) and sum(1 for p, q in zip(L, B) if p < q) > len(L) // 2, (L, B))

print(("\n" + str(len(bad)) + " FAILED: " + "; ".join(bad)) if bad else "\nall passed")
sys.exit(1 if bad else 0)
