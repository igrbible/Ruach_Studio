"""HERESY 3175 (DAW Ф3 · 04 «ИИ-инструмент из твоей записи»; Viktor 28.11.2026: «Тренер - DDSP у нас вообще прикручен? Ты мне его советовал как
отличный вариант AI синтезатора инструментов. Я хочу свой полноценный DAW в Студии, не откошеливая $299+ за Bitwig.»): an instrument of one's own,
learnt from a recording of it, played by the pitch and the loudness of any lane (a voice sings a phrase, the duduk plays it with the phrase's
glides, vibrato and breath) or by notes. The code is public; a trained instrument is private (plan item «DDSP публичным кодом», decided 02.12.2026):
the Studio's own in models/refiner/ddsp/ (never in git, never in a release), the user's own in user/ddsp/.

The engine is DDSP's «solo instrument» (Engel, Hantrakul, Gu, Roberts, ICLR 2020), ported to torch from magenta/ddsp (Apache License 2.0; its
notice below): a decoder (an MLP stack for the pitch, one for the loudness, a GRU over both, an MLP stack, a dense head) reads the pitch and the
A-weighted loudness of every frame and gives an additive synth its overall amplitude and the share of every harmonic, and a filtered noise its
magnitudes in N bands; the recording's room is DDSP's exponentially decaying noise (ExpDecayReverb: its gain and its decay trained). As in DDSP:
the scale function exp_sigmoid (exponent 10, ceiling 2, floor 1e-7), harmonics at or above Nyquist taken out and the rest renormalized, the noise
filtered frame by frame by a zero-phase windowed impulse response made from its magnitudes (frequency_impulse_response + fft_convolve), the room's
first tap masked so the dry sound passes once, the loss the multi-scale spectral one (magnitude and log magnitude, L1, six FFT sizes). Changed in
the port: the room is bounded (HERESY 3184, after the first duduk: DDSP's free trainable impulse response learnt a loud long filter, 461 times a
unit impulse's energy, and played the dry synth 32 dB under the recording through it): its noise is fixed and seeded, scaled to unit energy and
times a wet gain sigmoid(g) under 1, so the room is never louder than the dry sound, and its tail lasts at least 20 ms (a room, not an equalizer);
the noise's bias is −2.2 instead of −5 (its magnitudes start at 0.01, where they can learn: at −5 they start at 2e-5 and the first duduk's never
moved); the harmonic phase is the fundamental's own phase accumulated in float64 and multiplied by k (so every harmonic is exactly k·f0
however long the lane: DDSP's angular_cumsum keeps float32 in chunks), the controls are upsampled linearly (DDSP's amplitudes take overlapping Hann windows), the noise's
blocks take the mean of the two frames around them, the loudness is the A-weighted power averaged over the bins of one 2048-point STFT at the
model's own rate (DDSP v3's compute_loudness, at its 16 kHz), and the pitch comes from librosa's pyin (DDSP used CREPE): no new dependency, torch,
numpy, scipy, soundfile and librosa, which the lab has on every system. A forward pass on the processor is deterministic (the noise from a seeded
generator), a render of any length goes in pieces with the phase carried across them.

magenta/ddsp's notice, as its licence asks it to travel with a work derived from it (section 4; the licence's text is LICENSES/ddsp-Apache-2.0.txt):

    Copyright The DDSP Authors.

    Licensed under the Apache License, Version 2.0 (the "License");
    you may not use this file except in compliance with the License.
    You may obtain a copy of the License at

        http://www.apache.org/licenses/LICENSE-2.0

    Unless required by applicable law or agreed to in writing, software
    distributed under the License is distributed on an "AS IS" BASIS,
    WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
    See the License for the specific language governing permissions and
    limitations under the License.

    Modified by Ruach Studio (2026): ported from TensorFlow to PyTorch, with the changes listed above.
"""
import json
import math
import time
from pathlib import Path

import numpy as np

import paths

STUDIO = paths.REFINER + "/ddsp"          # the Studio's instruments (private, never in git): <name>.ddsp.pt
USER = "user/ddsp"                        # the user's own, any depth
SUFFIX = ".ddsp.pt"
FORMAT = "ruach-ddsp/2"                   # /2 (HERESY 3184): the room bounded; a /1 file is refused in words and its instrument trained again
OLD_FORMATS = {"ruach-ddsp/1": "it is an instrument of the first DDSP format, whose room was unbounded (HERESY 3184): train it again (lab/ddsp_train.py)"}
RATE = 44100                              # the Studio's own rate; an instrument keeps the rate it was trained at
HOP = 147                                 # 300 frames a second (3.3 ms): a duduk's ornaments are fast
N_HARMONICS = 100
N_NOISE = 65                              # DDSP's bands, 0 to Nyquist
REVERB_S = 1.2
LD_FFT = 2048
LD_RANGE = 100.0                          # the loudness's floor under a full-scale sine
LD_REF_DB = 10 * math.log10(1.5 / (LD_FFT // 2 + 1))   # a full-scale sine's A-weighted power averaged over the bins (Hann, normalized): it reads 0 dB
PITCH_RATE = 16000                        # pyin listens at 16 kHz, every 5 ms
PITCH_HOP = 80
VOICE_LO, VOICE_HI = 55.0, 1400.0         # where a driver's pitch is looked for (a voice, a bass, a whistle)
SEED = 20261202
NOISE_BIAS = -2.2                         # the noise's magnitudes start at exp_sigmoid(−2.2) ≈ 0.01 (DDSP's −5: 2e-5, too low to learn from)
ROOM_GAIN0 = -2.2                         # the room's wet gain starts at sigmoid(−2.2) ≈ 0.1, 20 dB under the dry sound
ROOM_DECAY0 = 2.0                         # DDSP's decay: the tail falls as exp(−(2 + e^decay)·t) over the room's length, at the start 1/e after 0.13 s of 1.2
ROOM_TAIL_MIN_S = 0.02                    # the tail's 1/e never sooner than 20 ms: a room, not an equalizer
LIMITS = {"rate": (8000, 192000), "hop": (16, 4096), "n_harmonics": (1, 512), "n_noise": (3, 1025), "reverb_s": (0.05, 10.0),
          "channels": (4, 2048), "rnn": (4, 2048), "noise_bias": (-20.0, 5.0)}   # what an instrument's file may say before anything is allocated
NONE_HERE = "No DDSP instrument here yet: one is trained from a recording of an instrument (lab/ddsp_train.py) and put in user/ddsp/"


class Refused(Exception):
    """What the step says to the user, in its own words, instead of a sound."""


# ── conversions ─────────────────────────────────────────────────────────────────────────────────────────────────────────

def hz_to_midi(f):
    return 12.0 * np.log2(np.maximum(np.asarray(f, np.float64), 1e-6) / 440.0) + 69.0


def midi_to_hz(m):
    return 440.0 * 2.0 ** ((np.asarray(m, np.float64) - 69.0) / 12.0)


def frames_for(n, hop=HOP):
    """The frames a sound of n samples has: frame i at sample i·hop, the last one at or past the end (so every sample lies between two)."""
    return (int(n) - 1) // hop + 2


def exp_sigmoid(x, exponent=10.0, max_value=2.0, threshold=1e-7):
    import torch
    return max_value * torch.sigmoid(x) ** math.log(exponent) + threshold


# ── analysis: loudness and pitch ────────────────────────────────────────────────────────────────────────────────────────

def loudness(x, rate=RATE, hop=HOP, n_frames=None):
    """The A-weighted loudness of every frame in dB (DDSP v3's compute_loudness at the model's rate): the power of a centred 2048-point Hann STFT,
    normalized so a full-scale sine's peak reads 1, weighted by the A curve, averaged over the bins; a full-scale 1 kHz sine reads 0 dB, the floor
    LD_RANGE under it. n_frames frames (frames_for(len(x)) when not said), frame i centred on sample i·hop."""
    import librosa
    x = np.asarray(x, np.float64).reshape(-1)
    n_frames = int(n_frames or frames_for(len(x), hop))
    w = np.hanning(LD_FFT + 1)[:-1]                     # periodic Hann
    norm = (w.sum() / 2.0) ** 2
    weight = 10.0 ** (librosa.A_weighting(np.fft.rfftfreq(LD_FFT, 1.0 / rate), min_db=-300.0) / 10.0)
    pad = LD_FFT // 2
    xp = np.pad(x, (pad, pad + n_frames * hop))
    out = np.empty(n_frames)
    for s in range(0, n_frames, 2048):                  # a block of frames at a time: a long lane never holds all its frames
        idx = (np.arange(s, min(n_frames, s + 2048)) * hop)[:, None] + np.arange(LD_FFT)[None, :]
        spec = np.fft.rfft(xp[idx] * w, axis=1)
        p = (spec.real ** 2 + spec.imag ** 2) / norm
        out[s:s + len(idx)] = 10.0 * np.log10(np.maximum((p * weight).mean(axis=1), 1e-30)) - LD_REF_DB
    return np.maximum(out, -LD_RANGE).astype(np.float32)


def pitch(x, rate=RATE, hop=HOP, n_frames=None, lo=VOICE_LO, hi=VOICE_HI):
    """The pitch of every frame in Hz and how sure pyin is of it (its voiced probability, 0 where it hears none), by librosa's pyin on the sound
    at 16 kHz every 5 ms, read at the frames' times. Where no pitch is heard it is held from the nearest heard ones (the synth needs a pitch
    everywhere; the loudness says when it is quiet). None when no frame has a pitch."""
    import librosa
    x = np.asarray(x, np.float32).reshape(-1)
    n_frames = int(n_frames or frames_for(len(x), hop))
    y = librosa.resample(x, orig_sr=rate, target_sr=PITCH_RATE, res_type="soxr_hq") if rate != PITCH_RATE else x
    f0, flag, prob = librosa.pyin(y, fmin=lo, fmax=hi, sr=PITCH_RATE, frame_length=1024, hop_length=PITCH_HOP, center=True)
    t_an = np.arange(len(f0)) * PITCH_HOP / PITCH_RATE
    voiced = np.isfinite(f0) & np.asarray(flag, bool)
    if not voiced.any():
        return None, np.zeros(n_frames, np.float32)
    lf = np.interp(t_an, t_an[voiced], np.log2(f0[voiced]))
    t = np.arange(n_frames) * hop / rate
    f = 2.0 ** np.interp(t, t_an, lf)
    conf = np.interp(t, t_an, np.where(voiced, np.nan_to_num(prob), 0.0))
    return f.astype(np.float32), conf.astype(np.float32)


# ── the synth (torch) ───────────────────────────────────────────────────────────────────────────────────────────────────

def _lin(frames, s0, s1, hop):
    """frames [B, T, C] read at samples s0…s1−1 by linear interpolation (frame i at sample i·hop)."""
    import torch
    T = frames.shape[1]
    pos = torch.arange(s0, s1, device=frames.device, dtype=torch.float64) / hop
    i = pos.floor().long().clamp(0, T - 2)
    w = (pos - i.to(torch.float64)).to(frames.dtype)[None, :, None]
    return frames[:, i] * (1 - w) + frames[:, i + 1] * w


def harmonic(f0, amps, n, rate, hop, chunk=None, phase0=0.0):
    """The additive synth: f0 [B, T] in Hz, amps [B, T, K] each harmonic's amplitude per frame → [B, n]. The fundamental's phase is accumulated in
    float64 and every harmonic's is k times it, so harmonic k sounds at exactly k·f0; a harmonic at or above Nyquist is silent at that sample.
    chunk: samples a piece (a long render on the processor), the phase carried across."""
    import torch
    K = amps.shape[-1]
    with torch.no_grad():
        f = _lin(f0.to(torch.float64)[..., None], 0, n, hop)[..., 0]
        phase = torch.cumsum(2.0 * math.pi * f / rate, dim=1) + phase0
        k = torch.arange(1, K + 1, device=amps.device, dtype=torch.float64)
    out = []
    step = int(chunk or n)
    for s0 in range(0, n, step):
        s1 = min(n, s0 + step)
        with torch.no_grad():
            ph = phase[:, s0:s1, None] * k
            sines = torch.sin(torch.remainder(ph, 2.0 * math.pi)).to(amps.dtype)
            sines = sines * (f[:, s0:s1, None] * k < rate / 2.0).to(amps.dtype)
            del ph
        out.append((_lin(amps, s0, s1, hop) * sines).sum(-1))
    return torch.cat(out, dim=1)


def filtered_noise(mags, n, hop, generator=None):
    """DDSP's FilteredNoise: uniform noise in [−1, 1] filtered block by block (hop samples each) by a zero-phase impulse response made from the
    magnitudes of M bands from 0 to Nyquist (irfft, centred, Hann-windowed), the blocks' convolutions overlapped and added, the filter's delay
    taken out. mags [B, T, M] → [B, n]; a block takes the mean of the two frames around its middle."""
    import torch
    import torch.nn.functional as F
    B, T, M = mags.shape
    L = 2 * (M - 1)
    ir = torch.fft.irfft(mags.to(torch.complex64) if mags.dtype == torch.float32 else mags.to(torch.complex128), n=L)
    ir = torch.roll(ir, L // 2, dims=-1) * torch.hann_window(L, periodic=False, dtype=mags.dtype, device=mags.device)
    J = (n + hop - 1) // hop
    ir = 0.5 * (ir[:, :J] + ir[:, 1:J + 1])
    noise = torch.rand(B, J * hop, generator=generator, dtype=mags.dtype, device="cpu" if generator is None else generator.device) * 2 - 1
    noise = noise.to(mags.device).view(B, J, hop)
    W = hop + L - 1
    nfft = 1 << (W - 1).bit_length()
    y = torch.fft.irfft(torch.fft.rfft(noise, nfft) * torch.fft.rfft(ir, nfft), nfft)[..., :W]          # [B, J, W]
    y = F.fold(y.transpose(1, 2), output_size=(1, (J - 1) * hop + W), kernel_size=(1, W), stride=(1, hop)).view(B, -1)
    return y[:, L // 2:L // 2 + n]


def fft_convolve(x, ir):
    """x [B, n] convolved with ir [L] (or [B, L]), cut to n samples."""
    import torch
    n = x.shape[-1]
    m = n + ir.shape[-1] - 1
    N = 1 << (m - 1).bit_length()
    return torch.fft.irfft(torch.fft.rfft(x, N) * torch.fft.rfft(ir, N), N)[..., :n]


def spectral_loss(a, b, sizes=(2048, 1024, 512, 256, 128, 64), eps=1e-7):
    """DDSP's multi-scale spectral loss: for every FFT size (a quarter of it the hop, Hann), the mean absolute difference of the magnitudes and of
    their logs, summed over the sizes. a, b [B, n] (or [n])."""
    import torch
    a, b = (t if t.dim() == 2 else t[None] for t in (a, b))
    total = a.new_zeros(())
    for s in sizes:
        w = torch.hann_window(s, dtype=a.dtype, device=a.device)
        A = torch.stft(a, s, s // 4, window=w, return_complex=True).abs()
        Bm = torch.stft(b, s, s // 4, window=w, return_complex=True).abs()
        total = total + (A - Bm).abs().mean() + (torch.log(A + eps) - torch.log(Bm + eps)).abs().mean()
    return total


# ── the instrument ──────────────────────────────────────────────────────────────────────────────────────────────────────

def _stack(i, ch, layers=3):
    import torch.nn as nn
    mods = []
    for k in range(layers):
        mods += [nn.Linear(i if k == 0 else ch, ch), nn.LayerNorm(ch), nn.LeakyReLU(0.2)]
    return nn.Sequential(*mods)


def _make(cfg):
    import torch
    import torch.nn as nn

    class Instrument(nn.Module):
        """DDSP's RnnFcDecoder with the harmonic synth, the filtered noise and the room."""

        def __init__(self, cfg):
            super().__init__()
            self.cfg = dict(cfg)
            ch, rnn = int(cfg["channels"]), int(cfg["rnn"])
            self.k, self.m = int(cfg["n_harmonics"]), int(cfg["n_noise"])
            self.f0_in, self.ld_in = _stack(1, ch), _stack(1, ch)
            self.gru = nn.GRU(2 * ch, rnn, batch_first=True)
            self.out = _stack(rnn + 2 * ch, ch)
            self.head = nn.Linear(ch, 1 + self.k + self.m)
            g = torch.Generator().manual_seed(SEED)                         # the room's noise: fixed and seeded, the global seed untouched
            self.register_buffer("room_noise", torch.rand(int(cfg["rate"] * cfg["reverb_s"]), generator=g) * 2 - 1)
            self.room_gain = nn.Parameter(torch.tensor([ROOM_GAIN0]))
            self.room_decay = nn.Parameter(torch.tensor([ROOM_DECAY0]))

        def room_ir(self):
            """The room (DDSP's ExpDecayReverb, bounded): its noise under the decay exp(−(2 + e^decay)·t), t from 0 to 1 over the room's length (the
            tail's 1/e never sooner than ROOM_TAIL_MIN_S), the first tap 0 (the dry sound passes once, forward adds it), scaled to unit energy and
            times the wet gain sigmoid(room_gain) < 1: whatever it learns, the room is never louder than the dry sound it follows."""
            L = self.room_noise.shape[0]
            t = torch.linspace(0.0, 1.0, L, device=self.room_noise.device, dtype=self.room_noise.dtype)
            rate = (2.0 + torch.exp(self.room_decay)).clamp(max=float(self.cfg["reverb_s"]) / ROOM_TAIL_MIN_S)
            ir = self.room_noise * torch.exp(-rate * t)
            ir = torch.cat([ir.new_zeros(1), ir[1:]])
            return torch.sigmoid(self.room_gain) * ir / ir.pow(2).sum().sqrt().clamp_min(1e-12)

        def controls(self, f0_hz, ld_db):
            """f0 [B, T] in Hz, loudness [B, T] in dB → the amplitude of every harmonic [B, T, K] and the noise's magnitudes [B, T, M]."""
            rate = float(self.cfg["rate"])
            f0s = ((12.0 * torch.log2(f0_hz.clamp_min(1e-3) / 440.0) + 69.0) / 127.0)[..., None]
            lds = (ld_db / LD_RANGE + 1.0)[..., None]
            a, b = self.f0_in(f0s), self.ld_in(lds)
            h, _ = self.gru(torch.cat([a, b], -1))
            raw = self.head(self.out(torch.cat([h, a, b], -1)))
            amp = exp_sigmoid(raw[..., :1])
            dist = exp_sigmoid(raw[..., 1:1 + self.k])
            k = torch.arange(1, self.k + 1, device=raw.device, dtype=raw.dtype)
            dist = dist * (f0_hz[..., None] * k < rate / 2).to(raw.dtype)
            dist = dist / dist.sum(-1, keepdim=True).clamp_min(1e-7)
            mags = exp_sigmoid(raw[..., 1 + self.k:] + float(self.cfg["noise_bias"]))
            return amp * dist, mags

        def forward(self, f0_hz, ld_db, n, generator=None, breath=1.0, room=True, chunk=None):
            hop = int(self.cfg["hop"])
            amps, mags = self.controls(f0_hz, ld_db)
            y = harmonic(f0_hz, amps, n, int(self.cfg["rate"]), hop, chunk=chunk)
            if breath:
                y = y + filtered_noise(mags * float(breath), n, hop, generator)
            if room:
                y = y + fft_convolve(y, self.room_ir())
            return y

    return Instrument(cfg)


def new(rate=RATE, hop=HOP, n_harmonics=N_HARMONICS, n_noise=N_NOISE, reverb_s=REVERB_S, channels=512, rnn=512, seed=SEED, **stats):
    """A fresh instrument (its weights from seed). stats: what its recording measured, kept for the drivers (ld_mean, ld_std of its sounding
    frames, midi_lo, midi_hi, midi_mean of its pitch)."""
    import torch
    torch.manual_seed(int(seed))
    cfg = {"rate": int(rate), "hop": int(hop), "n_harmonics": int(n_harmonics), "n_noise": int(n_noise), "reverb_s": float(reverb_s),
           "channels": int(channels), "rnn": int(rnn), "noise_bias": float(stats.pop("noise_bias", NOISE_BIAS)), "room_kind": "decay"}
    cfg.update({k: float(v) for k, v in stats.items()})
    return _make(cfg)


def save(model, path, meta=None):
    import torch
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".part")
    torch.save({"format": FORMAT, "config": dict(model.cfg), "meta": json.dumps(meta or {}, ensure_ascii=False),
                "state": {k: v.detach().cpu() for k, v in model.state_dict().items()}}, str(tmp))
    tmp.replace(path)


def _checked(cfg):
    """An instrument file's description, checked before anything is allocated (HERESY 3184): every size within LIMITS, every number finite, the
    room the bounded one. ValueError with why."""
    if not isinstance(cfg, dict):
        raise ValueError("its description is missing")
    out = {}
    for k, (lo, hi) in LIMITS.items():
        v = cfg.get(k)
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(float(v)) or not lo <= float(v) <= hi:
            raise ValueError(f"its description says {k} = {v!r} (a DDSP instrument has it between {lo} and {hi})")
        out[k] = int(v) if isinstance(lo, int) else float(v)
    if cfg.get("room_kind") != "decay":
        raise ValueError(f"its room is {cfg.get('room_kind')!r}, not the bounded DDSP room (decay)")
    for k, v in cfg.items():
        if k in out or k == "room_kind":
            continue
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(float(v)):
            raise ValueError(f"its description says {k} = {v!r} (a number was expected)")
        out[k] = float(v)
    out["room_kind"] = "decay"
    return out


def load(path):
    """An instrument from its file (weights only: nothing in it runs); (model, meta). A file of another kind, of the first format, with a
    description out of bounds or weights that do not fit it: ValueError with why (never another exception: the listing says it, HERESY 3184)."""
    import torch
    try:
        d = torch.load(str(path), map_location="cpu", weights_only=True)
    except Exception as e:                                   # a file torch cannot read as weights alone
        raise ValueError(f"it does not read as a DDSP instrument ({type(e).__name__})") from None
    if isinstance(d, dict) and d.get("format") in OLD_FORMATS:
        raise ValueError(OLD_FORMATS[d["format"]])
    if not isinstance(d, dict) or d.get("format") != FORMAT:
        raise ValueError("it is not a DDSP instrument of the Studio's (" + FORMAT + ")")
    cfg = _checked(d.get("config"))
    try:
        model = _make(cfg)
        model.load_state_dict(d["state"])
    except Exception as e:                                   # a state of another size or kind than its own description
        why = (str(e).strip().splitlines() or [""])[0][:160]
        raise ValueError(f"its weights do not fit its own description ({type(e).__name__}: {why})") from None
    model.eval()
    try:
        meta = json.loads(d.get("meta") or "{}")
    except ValueError:
        meta = {}
    return model, meta


# ── playing it ──────────────────────────────────────────────────────────────────────────────────────────────────────────

def play(model, f0_hz, ld_db, n, breath=1.0, room=True, seed=SEED, chunk_s=3.0, threads=None):
    """The instrument played on the processor by a pitch and a loudness per frame (numpy, frames_for(n) of them): n samples at its rate, float32.
    Deterministic: the noise from a generator seeded by seed."""
    import torch
    if threads:
        torch.set_num_threads(int(threads))
    gen = torch.Generator().manual_seed(int(seed))
    T = frames_for(n, int(model.cfg["hop"]))
    f = np.asarray(f0_hz, np.float32)[:T]
    ld = np.asarray(ld_db, np.float32)[:T]
    if len(f) < T:                                           # a driver a frame short holds its last
        f = np.concatenate([f, np.full(T - len(f), f[-1] if len(f) else 220.0, np.float32)])
        ld = np.concatenate([ld, np.full(T - len(ld), -LD_RANGE, np.float32)])
    with torch.inference_mode():
        y = model(torch.from_numpy(f)[None], torch.from_numpy(ld)[None], int(n), generator=gen, breath=breath, room=room,
                  chunk=int(chunk_s * model.cfg["rate"]))
    return y[0].numpy().astype(np.float32)


def sine_like(f0_hz, x, rate=RATE, hop=HOP):
    """The baseline an instrument has to beat: one sine at the phrase's own pitch, its level the phrase's own RMS frame by frame."""
    import torch
    n = len(x)
    T = frames_for(n, hop)
    xp = np.pad(np.asarray(x, np.float64), (hop, hop + T * hop))
    rms = np.array([np.sqrt(np.mean(xp[i * hop:i * hop + 2 * hop] ** 2)) for i in range(T)])
    amps = torch.from_numpy((rms * math.sqrt(2.0)).astype(np.float32))[None, :, None]
    with torch.no_grad():
        return harmonic(torch.from_numpy(np.asarray(f0_hz, np.float32)[:T])[None], amps, n, rate, hop)[0].numpy()


# ── the drivers: what plays it ──────────────────────────────────────────────────────────────────────────────────────────

def _smooth_cents(f0, conf, frames):
    """The pitch's slow line: a running median of its cents over `frames` frames where it is heard (the vibrato taken out, the glides and
    the notes' steps kept)."""
    from scipy.ndimage import median_filter
    c = hz_to_midi(f0) * 100.0
    return median_filter(c, size=max(3, int(frames) | 1), mode="nearest")


def from_sound(model, x, rate, transpose=0.0, vibrato=1.0, quiet_db=30.0, voiced_floor=0.1):
    """A lane's sound as the instrument's driver: (f0, loudness, n, said, gate) per frame at the instrument's rate and hop. The pitch by pyin,
    moved by transpose semitones, its vibrato kept at `vibrato` of its depth (1 as sung, 0 none); the loudness the lane's own, moved so its
    sounding frames sit where the instrument's recording did (DDSP's loudness shift), and frames where no pitch is heard lowered by quiet_db
    (a breath, a consonant, a rest: the instrument stays quiet there instead of playing them); the gate (per sample) the same quiet_db there,
    its edges 15 ms ramps, so the instrument keeps quiet in them whatever its model learnt."""
    import librosa
    mr, hop = int(model.cfg["rate"]), int(model.cfg["hop"])
    x = np.asarray(x, np.float32)
    if x.ndim > 1:
        x = x.mean(axis=1)
    if rate != mr:
        x = librosa.resample(x, orig_sr=rate, target_sr=mr, res_type="soxr_hq")
    n = len(x)
    T = frames_for(n, hop)
    f0, conf = pitch(x, mr, hop, T)
    if f0 is None:
        raise Refused("no pitch is heard in the lane: the instrument has nothing to follow")
    ld = loudness(x, mr, hop, T)
    if vibrato != 1.0:
        slow = _smooth_cents(f0, conf, round(0.18 * mr / hop))
        c = hz_to_midi(f0) * 100.0
        f0 = midi_to_hz((slow + float(vibrato) * (c - slow)) / 100.0).astype(np.float32)
    if transpose:
        f0 = (f0 * 2.0 ** (float(transpose) / 12.0)).astype(np.float32)
    voiced = conf >= voiced_floor
    said = {"heard": round(float(voiced.mean()) * 100, 1)}
    if voiced.any() and "ld_mean" in model.cfg:
        shift = float(model.cfg["ld_mean"]) - float(np.mean(ld[voiced]))
        ld = ld + shift
        said["loudness_shift_db"] = round(shift, 1)
        said["driver_midi"] = round(float(np.median(hz_to_midi(f0[voiced]))), 1)
    ld = np.where(voiced, ld, ld - quiet_db)
    ld = np.clip(ld, -LD_RANGE, 0.0).astype(np.float32)
    g = np.interp(np.arange(n) / hop, np.arange(T), np.where(voiced, 1.0, 10 ** (-quiet_db / 20)))
    w = max(1, int(0.015 * mr))
    g = np.convolve(np.pad(g, (w // 2, w - w // 2 - 1), mode="edge"), np.ones(w) / w, mode="valid")
    return f0.astype(np.float32), ld, n, said, g.astype(np.float32)


def from_notes(model, notes, n, transpose=0.0, attack_s=0.012, release_s=0.08, glide_s=0.03):
    """Notes as the instrument's driver: notes [(start_s, end_s, midi, velocity 1…127)] → (f0, loudness, gate) per frame. The pitch holds each
    note from its start (a glide of glide_s into it from the one before when they touch) and holds the last one through a rest; the loudness
    rises over attack_s from the instrument's floor to its level by velocity around the recording's own (ld_mean ± ld_std), falls over release_s
    after the note's end; the gate (per sample) is 0 outside the notes and their release, so the instrument is silent between notes."""
    mr, hop = int(model.cfg["rate"]), int(model.cfg["hop"])
    T = frames_for(n, hop)
    t = np.arange(T) * hop / mr
    notes = sorted((float(a), float(b), float(m) + float(transpose), float(v)) for a, b, m, v in notes if float(b) > float(a))
    if not notes:
        raise Refused("the lane has no notes to play")
    mean, std = float(model.cfg.get("ld_mean", -30.0)), float(model.cfg.get("ld_std", 6.0))
    midi = np.full(T, notes[0][2])
    ld = np.full(T, -LD_RANGE)
    gate = np.zeros(n, np.float32)
    ts = np.arange(n) / mr
    prev = None
    for a, b, m, v in notes:
        level = mean + std * (v / 127.0 - 0.75) * 2.0
        on = t >= a
        if prev is not None and a - prev[1] < glide_s:     # legato: glide from the note before
            g = (t >= a) & (t < a + glide_s)
            midi[g] = prev[2] + (m - prev[2]) * (t[g] - a) / glide_s
            midi[t >= a + glide_s] = m
        else:
            midi[on] = m
        env = np.clip((t - a) / attack_s, 0.0, 1.0) * np.clip(1.0 - (t - b) / release_s, 0.0, 1.0)
        env = np.where(t < a, 0.0, env)
        db = np.where(env > 0, level + 20.0 * np.log10(np.maximum(env, 1e-5)), -LD_RANGE)
        ld = np.maximum(ld, db)
        ge = np.clip((ts - a) / attack_s, 0.0, 1.0) * np.clip(1.0 - (ts - b) / release_s, 0.0, 1.0)
        gate = np.maximum(gate, np.where(ts < a, 0.0, ge).astype(np.float32))
        prev = (a, b, m)
    return midi_to_hz(midi).astype(np.float32), np.clip(ld, -LD_RANGE, 0.0).astype(np.float32), gate


# ── the instruments here ────────────────────────────────────────────────────────────────────────────────────────────────

_READ = {}                                    # a file's reading, kept while its size and time stay the same


def listing(kit):
    """The instruments here: the Studio's (models/refiner/ddsp/) and the user's own (user/ddsp/, any depth), each {id, name, file, ok, why?,
    trained?, rate}; an id is studio:<name> or user:<path inside user/ddsp>. Read anew at every listing (a file's reading kept while its size
    and time stay the same). The page is never given a path: public() takes them out."""
    kit = Path(kit)
    out = []
    for where, root in (("studio", paths.at(STUDIO, kit)), ("user", kit / USER)):
        if not root.is_dir():
            continue
        for p in sorted(root.rglob("*" + SUFFIX)):
            rel = p.relative_to(root).as_posix()
            name = rel[:-len(SUFFIX)]
            e = {"id": f"{where}:{name}", "name": name.replace("/", " · "), "file": str(p), "ok": True}
            st = p.stat()
            key = (str(p), st.st_size, st.st_mtime_ns)
            if key not in _READ:
                try:
                    m, meta = load(p)
                    got = dict(rate=int(m.cfg["rate"]), trained=meta.get("trained", ""), steps=meta.get("steps"),
                               midi_lo=m.cfg.get("midi_lo"), midi_hi=m.cfg.get("midi_hi"))
                    if meta.get("title"):
                        got["name"] = str(meta["title"])[:80]
                except Exception as x:                       # load() says every refusal as ValueError; anything else is still said, never raised
                    got = dict(ok=False, why=str(x) if isinstance(x, ValueError) else f"it does not read ({type(x).__name__})")
                _READ[key] = got
            e.update(_READ[key])
            out.append(e)
    return {"instruments": out, "count": sum(1 for e in out if e["ok"]), "empty": "" if out else NONE_HERE}


def public(have):
    """The listing as the page sees it: no paths."""
    return dict(have, instruments=[{k: v for k, v in e.items() if k != "file"} for e in have["instruments"]])


def resolve(kit, iid):
    """An instrument's file by its id; "" the first one here that reads. Refused when there is none or it is not here."""
    have = listing(kit)
    good = [e for e in have["instruments"] if e["ok"]]
    if not good:
        raise Refused(NONE_HERE)
    if not iid:
        return good[0]
    for e in have["instruments"]:
        if e["id"] == iid:
            if not e["ok"]:
                raise Refused(f"the instrument {e['name']} does not read: {e.get('why', '')}")
            return e
    raise Refused(f"the instrument {iid} is not here (there are: {', '.join(e['id'] for e in good)})")


def render(kit, iid, lead, x=None, rate=None, notes=None, n=None, transpose=0.0, breath=100.0, vibrato="voice", room=True, threads=None):
    """The step's whole render: the instrument iid played by a lane's sound (lead "sound": x at rate) or by notes (lead "notes": notes over n
    samples at rate) → (y at the lane's rate, the lane's length; what it measured)."""
    import librosa
    e = resolve(kit, iid)
    model, meta = load(e["file"])
    mr = int(model.cfg["rate"])
    depth = {"voice": 1.0, "half": 0.5, "none": 0.0}.get(str(vibrato), 1.0)
    t0 = time.time()
    gate = None
    if lead == "notes":
        if not n or not rate:
            raise Refused("the notes need the lane's length")
        n_m = int(round(int(n) * mr / int(rate)))
        f0, ld, gate = from_notes(model, notes or [], n_m, transpose=transpose)
        said = {"notes": len(notes or [])}
    else:
        f0, ld, n_m, said, gate = from_sound(model, x, int(rate), transpose=transpose, vibrato=depth)
        n = len(x)
    y = play(model, f0, ld, n_m, breath=float(breath) / 100.0, room=bool(room), threads=threads)
    if gate is not None:
        y = y * gate
    if mr != int(rate):
        y = librosa.resample(y, orig_sr=mr, target_sr=int(rate), res_type="soxr_hq")
    y = y[:int(n)]
    if len(y) < int(n):
        y = np.pad(y, (0, int(n) - len(y)))
    lo, hi = model.cfg.get("midi_lo"), model.cfg.get("midi_hi")
    if lo is not None and said.get("driver_midi") is not None:
        mid = (float(lo) + float(hi)) / 2.0
        said["suggest_transpose"] = int(round((mid - said["driver_midi"]) / 12.0)) * 12 if abs(mid - said["driver_midi"]) > 9 else 0
    said.update(instrument=e["name"], id=e["id"], took=round(time.time() - t0, 1), trained=meta.get("trained", ""))
    return y.astype(np.float32), said
