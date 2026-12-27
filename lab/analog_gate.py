"""HERESY 3518 · the Analog Gateway (Viktor 26.12.2026: «За аналоговый шлюз по рукам»): a take out of the
sound card, through real gear, and back, aligned to the sample, measured, judged and levelled. Made for one studio's valve compressor from
17.10.2026 on (HERESY 1529 to 2628, 17.11's guard of a dead loop), here for whoever owns outboard gear.

What goes out is: a second of nothing (the loop's own noise is heard there), a short quiet chirp on each channel (climbing on 1, falling on 2), the take at its send level, and
the two chirps again. The chirps say, whatever the music and whatever the gear does to it: where the return begins, on which input each output
comes back, which way up, and, by the second pair, whether the recording's end is there and how far the two clocks ran apart. Between them the
return is followed against the send every two seconds, so samples lost on the way are found and said.

    through(x, sr, p, send_db)      one pass of a whole signal (two on a mono box, one channel after the other): (the return, its measure)
    find(p, top)                    «Find the loop»: starts at −48 dBFS and goes no louder than top
    passport(p, top, folder)        the gear's own passport: response, harmonics by level, noise, balance, with a picture
    settle(m, p)                    what is done with a pass that has a flaw: refused, kept under a name that says so, or the source goes on

p is the step's settings; the gateway's devices are Audio I/O's (user/audio.json) unless p names them (out, in, rate).
What the gear can be: «stereo» (an insert of two channels), «mono» (one box: left, then right), «send» (an effect that gives back only itself).

    python analog_gate.py find|passport PARAMS.json     one line of JSON (the Studio's Audio I/O runs these)"""
import json
import os
import re
import sys
import time
from pathlib import Path

import numpy as np
from scipy.signal import correlate, fftconvolve, resample_poly

import analog_io as io
import audio_io
import winx
from analog_io import SAY, GateError, words   # noqa: F401   words and SAY: a caller's own language

STUDIO_DIR = Path(__file__).resolve().parent.parent
CLIP = 10 ** (-0.1 / 20)
TARGET_PEAK = -3.0                      # where the return's peaks are aimed, dBFS
QUIET, GAP, BEFORE, POST = 1.0, 0.15, 0.4, 0.3   # seconds: the silence first, between the chirps, before the take, after the last chirp
CHIRP_S, CHIRP_DB = 0.25, -36.0         # the chirp's length; its level under the send's own ceiling
FOUND = 0.35                            # how like its chirp a return must be; an effect's tail smears it: FOUND_WET
FOUND_WET = 0.12
APART_DB = 30.0                         # one side this far under the other is a loose cable's crosstalk, not a knob
FELL_DB = 25.0                          # a channel that drops so far in the loud of the song, and stays, has gone
LONGEST_S = 3.6 * 3600                  # the lab ends a step after four hours: a longer play is refused before its first note
DEAD_LIKENESS, DEAD_GAIN_DB = 0.3, -40.0   # 17.11.2026, against the runs on record: 0.90–0.97 and −0.8…+8.6 dB
STEP = 24                               # samples: a jump of the lag this large is samples lost, not an equalizer's phase
HUM_UNDER = 40.0                        # dB: a hum less than this under the return's music is a flaw

SAY.update({
    "silent": "nothing came back (likeness {likeness:.2f}, gain {gains} dB): is the gear on, not muted, and are both cables in? Audio I/O, Find the loop, says which side is missing",
    "lost_channel": "channel {channel} did not come back ({gain:.0f} dB): check its cable and the gear's switch for that side",
    "zeros": "the input gave nothing but zeros: on Windows and macOS that is a program without the permission to use the microphone; elsewhere a muted input",
    "unlike": "something came back, but it is not the take (likeness {likeness:.2f}): another input, or an effect that gives back only itself (then choose «an effect send» in Audio I/O)",
    "cut": "the end of the return is missing, {seconds:.1f} s of it",
    "dropout": "samples were lost on the way, about {ms:.0f} ms near {at}",
    "lost_some": "samples were lost on the way",
    "fell": "channel {channel} fell silent at {at}",
    "clipped": "the input clipped ({left} samples on the left, {right} on the right): turn the gear's output or the interface's input down, or send less",
    "hum": "the loop hums: {hz:.0f} Hz and its harmonics at {db:.0f} dBFS, {under:.0f} dB under the music (a ground loop, a cable by a transformer)",
    "wander": "the two interfaces' clocks wander apart unevenly: take one interface for both ways",
    "refused": "{why}. Nothing was written, the source stays as it was",
    "flawed": "FLAWED: {why}",
    "bypassed": "the gear was bypassed, the source goes on as it came: {why}",
    "crossed": "the two cables are crossed: put right in the numbers, better by the plugs",
    "inverted": "channel {channels} came back upside down: turned right here, check its cable",
    "send_set": "as set",
    "send_loop": "by the loop: {left:+.1f} / {right:+.1f} dB",
    "send_loud": "by loudness: the return at {got:.1f} against {want:.1f} LUFS in the loudest part, tries: {tries}",
    "send_loud_clip": "by loudness: louder than {send:g} dB the input clips (at {at:g} dB, {clipped} samples); the return at {got:.1f} against {want:.1f} LUFS, the last {short:.1f} dB in numbers",
    "send_loud_short": "by loudness: at {send:g} dB the return is at {got:.1f} against {want:.1f} LUFS: turn the gear's output up by about {up:.0f} dB",
    "send_loud_full": "by loudness: at {send:g} dB the return is at {got:.1f} against {want:.1f} LUFS and peaks at {peak:.1f} dBFS: no room for more, the last {short:.1f} dB in numbers",
    "balance": "the channels balanced: {side} {db:+.2f} dB",
    "drift": "the clocks' drift of {ppm:+.1f} ppm taken out",
    "mixed": "each side came back on the other at {db:.0f} dB: a mono cable, or gear that sums its sides; the picture is narrower",
    "under": "{db:.1f} dB under the source's loudness: its peaks reach the ceiling",
    "too_long": "the gear would play for {hours:.1f} hours, and a step may last {most:.1f}: cut the source into parts",
    "no_memory": "a pass of {minutes:.0f} minutes needs about {need:.0f} GB of memory, and {free:.0f} GB are free: cut the source into parts, or close what holds it",
    "not_sound": "the source is empty, or has samples that are no numbers",
})


# ── small things ────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
def db(v):
    return float(20 * np.log10(max(1e-12, v)))


def rms(v):
    return float(np.sqrt(np.mean(np.square(v)))) if len(v) else 0.0


def clock(s):
    return "{0}:{1:02d}".format(int(s) // 60, int(s) % 60)


def on(v):
    return v not in (False, "off", "0", 0, "false", "no", None)


def lufs(x, sr):
    from plenio_core.audio.loudness import measure as loud
    v = loud(np.asarray(x, dtype=np.float64).T, sr, with_true_peak=False).integrated_lufs
    return float(v) if v is not None else -70.0


def true_peak(x, sr=48000):
    from plenio_core.audio.loudness import true_peak as tp
    return db(tp(np.asarray(x, dtype=np.float64).T, sr))


def read(path):
    import soundfile as sf
    x, sr = sf.read(str(path), dtype="float64", always_2d=True)
    return (np.repeat(x, 2, axis=1) if x.shape[1] == 1 else x[:, :2]), sr


def write(path, x, sr):
    import soundfile as sf
    sf.write(str(path), np.clip(x, -1.0, 1.0).astype(np.float32), sr, subtype="PCM_24")


def user_dir():
    return Path(os.environ.get("RUACH_USER_DIR") or STUDIO_DIR / "user")


# ── the gateway: its devices, its kind, its memory ──────────────────────────────────────────────────────────────────────────────────────────
def gateway(p):
    """{out, in, rate, kind, out_ch, in_ch, tail_s, balance_db}: what Audio I/O keeps, or what the step itself names."""
    g = audio_io.gateway(user_dir())
    if p.get("out") and p.get("in"):
        same = (str(p["out"]), str(p["in"])) == (g["out"], g["in"])
        g = dict(g if same else {}, out=str(p["out"]), **{"in": str(p["in"]), "rate": int(p.get("rate") or 48000)})
    if not g.get("out") or not g.get("in"):
        raise GateError("no_gateway")
    kind = str(p.get("kind") or g.get("kind") or "stereo")
    kind = kind if kind in audio_io.KINDS else "stereo"
    outs, ins = list(p.get("out_ch") or g.get("out_ch") or [1, 2]), list(p.get("in_ch") or g.get("in_ch") or [1, 2])
    if kind == "mono":
        outs, ins = outs[:1], ins[:1]
    return {"out": g["out"], "in": g["in"], "rate": int(g.get("rate") or 48000), "kind": kind, "out_ch": outs, "in_ch": ins,
            "tail_s": float(p.get("tail_s") or g.get("tail_s") or 3.0) if kind == "send" else 0.0, "balance_db": g.get("balance_db")}


def monitor_of(p, out):
    """HERESY 1548: Audio I/O's monitor, unless it stands on the gateway's own card (which opens once), or the step says off. A monitor that plays on
    the gear's own output feeds the return back into the gear, louder each time round: a card is known by its number and its name alike, and two names
    of the system's own mixer (default, pulse, pipewire) may be one output, so with those there is no monitor."""
    if str(p.get("monitor", "")) == "off":
        return ""
    m = str(p.get("monitor") or audio_io.monitor(user_dir())["out"] or "")
    if not m or io.kind_of(out) != "alsa":
        return ""
    ids = {str(c["card"]): c["id"] for c in audio_io.cards()}
    card = lambda d: ids.get(audio_io.card_of(d), audio_io.card_of(d))   # noqa: E731
    alone = re.match(r"(plug)?hw:", out)                    # this name takes the card for itself: no mixer plays there meanwhile
    return m if (card(m) != card(out) if card(m) and card(out) else bool(alone)) else ""


def loop_file():
    return user_dir() / "analog_loop.json"


def route_file():
    return user_dir() / "analog_route.json"


def _load(path):
    try:
        d = json.loads(path.read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _put(path, key, rec):
    d = _load(path)
    d[key] = rec
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, path)


def loop_key(p):
    """The memory's name for this loop: its devices and rate, and what is not the usual (channels 1 and 2, an insert of two)."""
    g = gateway(p)
    key = f"{g['out']}|{g['in']}|{g['rate']}"
    if g["kind"] != "stereo" or g["out_ch"] != [1, 2] or g["in_ch"] != [1, 2]:
        key += "|{0}|{1}>{2}".format(g["kind"], "+".join(map(str, g["out_ch"])), "+".join(map(str, g["in_ch"])))
    return key


def loop_kept(key):
    v = (_load(loop_file()).get(key) or {}).get("gain_db")
    return v if isinstance(v, list) and len(v) == 2 else None


def loop_keep(key, m):
    """The loop's gain kept for the next send (HERESY 1560), by a pass with no flaw alone: one that clipped reads its gain low, one half dead reads
    nothing, and the next send would follow it up (HERESY 3518)."""
    g = m.get("gain_db")
    if not g or any(v is None for v in g) or m.get("flaws") or any(m.get("clipped_samples") or []) or any(v < DEAD_GAIN_DB for v in g):
        return False
    _put(loop_file(), key, {"gain_db": g, "send_db": m.get("send_db"), "when": time.strftime("%Y-%m-%d %H:%M")})
    return True


def route_kept(key):
    return _load(route_file()).get(key)


def route_keep(key, rec):
    _put(route_file(), key, rec)


def gain_known(key):
    """The loop's gain for the next send, a number a channel, or None: the last clean pass's, or what «Find the loop» measured when no pass was kept or
    the loop was found whole after it. A knob turned up made every pass clip, a clipped pass is not kept, and the old gain stood for ever."""
    a, b = _load(loop_file()).get(key) or {}, route_kept(key) or {}
    kept, found = loop_kept(key), b.get("gain_db")          # found quietly, under a compressor's knee: the safe side
    found = found * 2 if isinstance(found, list) and len(found) == 1 else found
    if kept is None or (b.get("ok") and isinstance(found, list) and str(b.get("at") or "") > str(a.get("when") or "")):
        return found
    return kept


def balance(p):
    """HERESY 2002: the channel balance Audio I/O keeps ([left, right] dB, each 0 to −1.5), unless the step says balance: off; or None."""
    if str(p.get("balance", "on")).lower() in ("off", "false", "0", "no"):
        return None
    b = audio_io.gateway(user_dir()).get("balance_db")
    if not isinstance(b, list) or len(b) != 2 or not any(b):
        return None
    return [max(-1.5, min(0.0, float(v or 0))) for v in b]


def balanced(y, b):
    return y * np.array([10 ** (b[0] / 20), 10 ** (b[1] / 20)]) if b else y


def balance_said(b):
    return words("balance", side="L" if b[0] < 0 else "R", db=b[0] if b[0] < 0 else b[1]) if b else ""


# ── what goes out round the take ────────────────────────────────────────────────────────────────────────────────────────────────────────────
def chirp(rate, f0=250.0, f1=6000.0, s=CHIRP_S):
    n = int(s * rate)
    t = np.arange(n) / rate
    k = np.log(f1 / f0)
    x = np.sin(2 * np.pi * f0 * s / k * (np.exp(t / s * k) - 1))
    e = int(0.02 * rate)
    x[:e] *= 0.5 - 0.5 * np.cos(np.pi * np.arange(e) / e)
    x[-e:] *= 0.5 + 0.5 * np.cos(np.pi * np.arange(e) / e)
    return x


def centre(rate, f0=250.0, f1=6000.0, s=CHIRP_S):
    """The place in the chirp its lag is read at, samples: its top end weighs most (by the square of the frequency), so on two clocks that run apart
    the lag found is the one at four fifths of it, not at its start."""
    t = np.arange(int(s * rate)) / rate
    w = (np.exp(t / s * np.log(f1 / f0)) * np.clip(np.minimum(t, s - t) / 0.02, 0, 1)) ** 2
    return float(np.sum(w * t) / np.sum(w)) * rate


class Plan:
    """The send whole: silence, a chirp a channel, the take, the chirps again. Every place in samples."""

    def __init__(self, music, rate, level_db=CHIRP_DB, tail_s=0.0):
        n, ch = music.shape
        self.rate, self.level, up = rate, 10 ** (level_db / 20), chirp(rate)
        self.pilots = [up, up[::-1].copy()][:ch]
        self.centres = [centre(rate), len(up) - 1 - centre(rate)][:ch]
        p, g = len(up), int(GAP * rate)
        q = int(QUIET * rate)
        self.head = [q + k * (p + g) for k in range(ch)]
        self.start = q + ch * (p + g) - g + int((BEFORE + tail_s) * rate)
        self.n, self.stop = n, self.start + n + int(tail_s * rate)
        t0 = self.stop + int(BEFORE * rate)
        self.tail = [t0 + k * (p + g) for k in range(ch)]
        self.sent = np.zeros((self.tail[-1] + p + int((POST + tail_s) * rate), ch))
        self.sent[self.start:self.start + n] = music
        for places in (self.head, self.tail):
            for k, a in enumerate(places):
                self.sent[a:a + p, k] = self.pilots[k] * self.level


# ── where the return is ─────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
def like_at(y, pilot):
    """How like the pilot y is at every place, signed, −1…1 (a stretch of digital silence is like nothing)."""
    c = correlate(y, pilot, mode="valid", method="fft")
    e = np.concatenate([[0.0], np.cumsum(y * y)])
    w = np.maximum(e[len(pilot):] - e[:-len(pilot)], 0)
    ep = float(np.dot(pilot, pilot))
    r = c / np.sqrt(ep * (w + 1e-14 * len(pilot)))
    return r, c / ep


def locate(back, plan, places, lo, hi):
    """The pair of chirps sent at `places`, looked for with the recording late by lo…hi samples: {lag (to a part of a sample), like, likes and
    gain[out][in] (signed; the gain against the send), near: likes within a millisecond of it (a side may have a delay of its own)}; like: the surest chirp's. The first place that fits, not the best: the same pair ends the
    send, and a short one has both in reach. Channel 1's chirp climbs and channel 2's falls, so with one of them lost the other says whose it is."""
    p, nin = len(plan.pilots[0]), back.shape[1]
    a0, b1 = max(0, places[0] + lo), min(len(back), places[-1] + hi + p)
    span = places[-1] - places[0]
    if b1 - a0 < span + p:
        return None
    r, g = zip(*[zip(*[like_at(back[a0:b1, k], plan.pilots[j]) for k in range(nin)]) for j in range(len(places))])
    lags = len(r[0][0]) - span
    if lags <= 0:
        return None
    score = np.zeros(lags)
    for j, a in enumerate(places):
        o = a - places[0]
        score += np.max([np.abs(r[j][k][o:o + lags]) for k in range(nin)], axis=0) ** 2
    first = int(np.argmax(score >= 0.8 * np.max(score)))
    i = first + int(np.argmax(score[first:first + 48]))
    like = [[float(r[j][k][i + a - places[0]]) for k in range(nin)] for j, a in enumerate(places)]
    gain = [[float(g[j][k][i + a - places[0]]) / plan.level for k in range(nin)] for j, a in enumerate(places)]
    near = [[float(np.max(np.abs(r[j][k][max(0, i + a - places[0] - 48):i + a - places[0] + 49]))) for k in range(nin)] for j, a in enumerate(places)]
    best, j, k = max((abs(like[j][k]), j, k) for j in range(len(places)) for k in range(nin))
    row, at, frac = np.abs(g[j][k]), i + places[j] - places[0], 0.0
    lo_, hi_ = max(0, at - 2), min(len(row), at + 3)
    at = lo_ + int(np.argmax(row[lo_:hi_]))                # the surest chirp's own peak: with two clocks each chirp has a lag of its own
    if 0 < at < len(row) - 1:
        u, v, w = row[at - 1:at + 2]
        den = u - 2 * v + w
        frac = float(np.clip(0.5 * (u - w) / den, -0.5, 0.5)) if abs(den) > 1e-15 else 0.0
    return {"lag": a0 + at - places[j] + frac, "place": places[j] + plan.centres[j], "like": best, "likes": like, "gain": gain, "near": near}


def locate_wet(back, plan, places, lo, hi):
    """locate() for an effect that gives back itself alone. A reverb of a second smears its chirp until it is like it by a tenth, as noise is by chance: the
    return was lined up on the silence before it, half a second early, or on the song behind it. Here: the first place where what answers a chirp
    leaps 12 dB over the third of a second before it. likes are 1 and 0: an input that hears a chirp, one that does not; gain: by its power."""
    p, nin, rate = len(plan.pilots[0]), back.shape[1], plan.rate
    a0, b1 = max(0, places[0] + lo - rate // 2), min(len(back), places[-1] + hi + p)
    if b1 - a0 < p + rate:
        return None
    e = [sum(correlate(back[a0:b1, k], plan.pilots[j], mode="valid", method="fft") ** 2 for k in range(nin)) for j in range(len(places))]
    h, best = rate // 100, None
    for j, a in enumerate(places):
        c = np.concatenate([[0.0], np.cumsum(e[j])])
        m = (c[h:] - c[:-h]) / h                            # 10 ms from here on
        at = np.arange(int(0.45 * rate), len(m), h // 4)
        c2 = c[at - rate // 10] - c[at - int(0.45 * rate)]
        ok = at[m[at] > 16 * c2 / (0.35 * rate) + 1e-12]
        if not len(ok):
            continue
        i = int(ok[0])
        w = e[j][i:i + 10 * h]
        i += int(np.argmax(w >= 0.1 * np.max(w)))
        tops = [float(np.max(q[i:i + p])) for q in e]       # whose chirp it is: a falling one answers a rising one too, only weaker
        if int(np.argmax(tops)) == j and (best is None or i - a < best[0] - places[best[1]]):
            best = (i, j)
    if best is None:
        return None
    lag = a0 + best[0] - places[best[1]]
    if not lo - h <= lag <= hi + h:
        return None
    ep, noise = float(np.dot(plan.pilots[0], plan.pilots[0])) * plan.level ** 2, []
    for k in range(nin):
        q = back[max(0, lag + places[0] - rate // 3):max(0, lag + places[0] - h), k]
        noise.append(float(np.mean(q * q)) if len(q) else 0.0)
    gain, like = [], []
    for a in places:
        s, t = max(0, lag + a), max(0, lag + a) + p + int(0.4 * GAP * rate)
        v = [float(np.mean(back[s:t, k] ** 2)) if t > s else 0.0 for k in range(nin)]
        gain.append([float(np.sqrt(max(0.0, v[k] - noise[k]) * (t - s) / ep)) for k in range(nin)])
        like.append([float(v[k] > 4 * noise[k] + 1e-14 and v[k] > 1e-3 * max(v)) for k in range(nin)])
    return {"lag": float(lag), "place": places[best[1]], "like": 1.0, "likes": like, "gain": gain, "near": like}


def by_music(back, xs, rate, start):
    """The return found by the take itself when no chirp came back (a gate that shuts on quiet sound): each output against each input, over 30 s from
    the first sound (HERESY 3518: the two channels summed cancel when one comes back upside down, and a song may begin with silence)."""
    loud = np.nonzero(np.max(np.abs(xs), axis=1) > 1e-4)[0]
    if not len(loud):
        return None
    a = int(loud[0])
    n = min(len(xs) - a, 30 * rate)
    best = None
    for j in range(xs.shape[1]):
        s = xs[a:a + n, j]
        if rms(s) < 1e-6:
            continue
        for k in range(back.shape[1]):
            y = back[a: a + n + start + 6 * rate, k]
            if len(y) < n:
                y = np.concatenate([y, np.zeros(n - len(y) + 1)])
            c = correlate(y, s, mode="valid", method="fft")
            i = int(np.argmax(np.abs(c)))
            r = abs(float(c[i])) / (np.sqrt(float(np.dot(s, s)) * float(np.dot(y[i:i + n], y[i:i + n]))) + 1e-12)
            if best is None or r > best[1]:
                best = (i, r)
    return {"lag": float(best[0] - start), "like": best[1]} if best else None


def coherent(y, xs, rate):
    """How much of the return's power any filter could make of the send, 0…1, over its loudest minute: gear that turns the phase (an equalizer, a
    crossover, a phase rotator) is unlike the send sample by sample and still the take. An effect alone, longer than the window, is not."""
    from scipy.signal import coherence
    n, got, all_ = min(len(y), len(xs)), 0.0, 1e-30
    a = max(0, int(np.argmax(np.convolve([float(np.sum(xs[i:i + rate] ** 2)) for i in range(0, n, rate)], np.ones(60), "valid"))) * rate) if n > 61 * rate else 0
    for k in range(xs.shape[1]):
        u, v = xs[a:min(n, a + 60 * rate), k], y[a:min(n, a + 60 * rate), k]
        if len(u) < 8192 or rms(u) < 1e-6:
            continue
        _f, c = coherence(u, v, rate, nperseg=4096)
        w = np.mean(np.abs(np.fft.rfft(v[: len(v) // 4096 * 4096].reshape(-1, 4096) * np.hanning(4096), axis=1)) ** 2, axis=0)
        got, all_ = got + float(np.sum(w * c)), all_ + float(np.sum(w))
    return got / all_


def same(u, v):
    u, v = u - np.mean(u), v - np.mean(v)
    d = np.sqrt(float(np.dot(u, u)) * float(np.dot(v, v)))
    return float(np.dot(u, v)) / d if d > 1e-12 else 0.0


def unswap(y, sent, rate, margin=0.3):
    """HERESY 1567: an interface may begin a capture with its two channels swapped (one did, three captures of four, on 19.10.2026). Each channel's
    likeness to what went out on it and on the other, over the first minute, says which way it came; put back only when crossed is clearly
    likelier (a stereo song's two sides are alike and stay). (y, swapped, [straight, crossed])."""
    m = min(len(y), len(sent), 60 * rate)
    s = [[abs(same(y[:m, k], sent[:m, j])) for k in range(2)] for j in range(2)]
    straight, crossed = s[0][0] + s[1][1], s[0][1] + s[1][0]
    swapped = crossed > straight + margin
    return (y[:, ::-1].copy() if swapped else y), swapped, [round(straight / 2, 3), round(crossed / 2, 3)]


def unflip(y, sent, rate, at=-0.5):
    """HERESY 1575: a channel that comes back upside down cancels against the other in mono: turned right. (y, [the channels turned, 1-based])."""
    m = min(len(y), len(sent), 60 * rate)
    out, turned = y, []
    for k in range(y.shape[1]):
        if rms(sent[:m, k]) > 1e-6 and same(y[:m, k], sent[:m, k]) < at:
            out = out.copy() if out is y else out
            out[:, k] *= -1
            turned.append(k + 1)
    return out, turned


def follow(back, xs, rate, base, every=2.0, win=1.0, reach=0.12):
    """The return's lag against the send along the song: [(second, samples off `base`)], where the two are alike enough to say. A tone is alike at
    many places: the one nearest to where the return last was is taken unless another is clearly better."""
    n, hop, m = int(win * rate), int(every * rate), int(reach * rate)
    top = max(rms(xs[a:a + n, k]) for k in range(xs.shape[1]) for a in range(0, max(1, len(xs) - n), hop)) if len(xs) > n else 0.0
    out, last = [], 0.0
    for a in range(0, len(xs) - n, hop):
        k = int(np.argmax([rms(xs[a:a + n, c]) for c in range(xs.shape[1])]))
        s = np.diff(xs[a:a + n, k])                        # the highs weigh more: a sharper peak
        if rms(xs[a:a + n, k]) < top * 10 ** (-35 / 20):
            continue
        b0 = int(round(base)) + a - m
        if b0 < 0 or b0 + n + 2 * m > len(back):
            continue
        y = np.diff(back[b0:b0 + n + 2 * m, k])
        c = np.abs(correlate(y, s, mode="valid", method="fft"))
        e = np.concatenate([[0.0], np.cumsum(y * y)])
        r = c / (np.sqrt(float(np.dot(s, s)) * np.maximum(e[len(s):] - e[:-len(s)], 1e-18)) + 1e-12)
        i = int(np.argmax(r))
        near = int(round(last)) + m
        lo, hi = max(0, near - 3), min(len(r), near + 4)
        if hi > lo and r[lo:hi].max() > 0.9 * r[i]:
            i = lo + int(np.argmax(r[lo:hi]))
        if r[i] < 0.5:
            continue
        last = float(i - m)
        out.append((a / rate, float(i - m), float(r[i])))
    return out


def jumps(track, slope=0.0):
    """Where the lag leaps and stays: [(second, samples)], negative: samples lost on the way."""
    d = [v - slope * t for t, v, _r in track]
    out, i = [], 1
    while i < len(d):
        before, after = d[max(0, i - 3):i], d[i:i + 2]
        step = float(np.median(after)) - float(np.median(before))
        if abs(step) > STEP and all(abs(v - np.median(before)) > STEP / 2 for v in after):
            out.append((track[i][0], step))
            i += 2
        i += 1
    return out


def slip(track, least=4.0):
    """A leap too small for jumps(): (second, samples) or None. A few samples lost in the middle bend the line of the lag as a step does and two
    clocks as a slope does; taken for a slope they were «put right» by a stretch, and the take stood up to that many samples off all along."""
    n = len(track)
    if n < 8:
        return None
    t, d = np.array([q[0] for q in track]), np.array([q[1] for q in track])
    d = np.array([np.median(d[max(0, i - 1):i + 2]) for i in range(n)])
    t = (t - t[0]) / max(1e-9, t[-1] - t[0])
    left = lambda *cols: np.linalg.lstsq(np.stack(cols, 1), d, rcond=None)   # noqa: E731
    one = np.ones(n)
    err = lambda *cols: float(np.sum((d - np.stack(cols, 1) @ left(*cols)[0]) ** 2))   # noqa: E731
    bend = min(err(one, t), 2.0 * err(one, t, t * t))       # a curve is clocks that wander, not a leap
    best = None
    for i in range(2, n - 2, max(1, n // 400)):
        up = (np.arange(n) >= i).astype(float)
        c = left(one, t, up)[0]
        e = float(np.sum((d - np.stack([one, t, up], 1) @ c) ** 2))
        if best is None or e < best[0]:
            best = (e, i, float(c[2]))
    e, i, step = best
    return (track[i][0], step) if abs(step) >= least and e < 0.25 * bend and np.sqrt(e / n) < abs(step) / 5 else None


def hum_of(quiet, rate):
    """(the mains' frequency, the level of it and its harmonics in dBFS RMS) in a silence, or (None, −200): only lines that stand 12 dB over the noise
    beside them are counted."""
    n = len(quiet)
    if n < 0.4 * rate:
        return None, -200.0
    w = np.hanning(n)
    best = (None, -200.0)
    for k in range(quiet.shape[1]):
        p = np.abs(np.fft.rfft((quiet[:, k] - np.mean(quiet[:, k])) * w)) ** 2 * 4 / (np.sum(w) ** 2) / 2
        hz = rate / n
        for mains in (50.0, 60.0):
            total = 0.0
            for h in range(1, 13):
                c = mains * h / hz
                a, b = int(round(c - 3)), int(round(c + 4))
                side = np.concatenate([p[max(1, a - 9):max(1, a - 1)], p[b + 1:b + 9]])
                line = float(np.max(p[a:b])) if b <= len(p) else 0.0
                if len(side) and line > 16 * float(np.median(side)) and line > 1e-13:
                    total += line
            v = 10 * np.log10(total) if total > 0 else -200.0
            if v > best[1] + 1:
                best = (mains, float(v))
    return best


def shifted(x, at, n, part, half=128):
    """x[at:at + n] read `part` of a sample later (−0.5…0.5), silence past its ends. HERESY 3518, on real gear: the loop's lag is no whole number, and the return
    rounded to the sample stood up to half of one off its source; beside the source («part of the gear») that takes 1.2 dB off at 16 kHz and 2 at 20."""
    if abs(part) < 0.02:
        y = x[max(0, at):max(0, at + n)]
        y = np.vstack([np.zeros((min(n, max(0, -at)), x.shape[1])), y]) if at < 0 else y
    else:
        from scipy.signal import oaconvolve
        k = np.arange(-half, half + 1)
        h = np.sinc(k + part) * np.kaiser(2 * half + 1, 9.0)
        h, ch, y = (h / np.sum(h))[:, None], x.shape[1], np.empty((n, x.shape[1]))
        for i in range(0, n, 1 << 20):                      # in parts: a two-hour set would else stand in the memory five times over
            m = min(1 << 20, n - i)
            a, b = at + i - half, at + i + m + half
            q = x[max(0, a):max(0, b)]
            y[i:i + m] = oaconvolve(np.vstack([np.zeros((min(b - a, max(0, -a)), ch)), q, np.zeros((min(b - a, max(0, b - max(len(x), a, 0))), ch))]), h, mode="valid", axes=0)
    return np.vstack([y, np.zeros((n - len(y), x.shape[1]))]) if len(y) < n else y


# ── one pass ────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
def measure(back, plan, xs, info=None, wet=False, raw=False):
    """The recording against its plan: (the return aligned to xs, the channels and polarity put right unless raw, its measure). xs: the take as it
    went out (at its send level). m["flaws"]: [[code, facts]], the gravest first; it judges, it never raises."""
    info, rate, ch = info or {}, plan.rate, xs.shape[1]
    need = plan.stop - plan.start
    m = {"found_by": "chirp", "swapped": False, "polarity_turned": [], "drift_ppm": 0.0, "flaws": [], "gain_db": [None] * ch, "likeness": 0.0,
         "channel_likeness": None, "noise_dbfs": [None] * ch, "peak_dbfs": [-200.0] * ch, "clipped_samples": [0] * ch, "hum_dbfs": None, "hum_hz": None}
    flaw = lambda code, **f: m["flaws"].append([code, f])   # noqa: E731
    if not np.any(back):
        flaw("zeros")
        return np.zeros((need, ch)), m
    seek = locate_wet if wet else locate
    head = seek(back, plan, plan.head, 0, min(len(back), 6 * rate))
    hit = head if head and head["like"] >= (FOUND_WET if wet else FOUND) else None
    if hit is None and not wet:
        m["found_by"] = "take"
        hit = by_music(back, xs, rate, plan.start)
        if hit and hit["like"] < 0.1:
            hit = None
    if hit is None:
        n = back[:int(0.5 * rate)]
        m["noise_dbfs"] = [round(db(rms(n[:, k])), 1) for k in range(ch)]
        flaw("silent", likeness=head["like"] if head else 0.0, gains="\u2014")
        return np.zeros((need, ch)), m
    lag = hit["lag"]
    m["found_at_s"], m["lag"] = round(lag / rate, 4), round(lag, 2)
    # the end: the second pair of chirps, up to 500 ppm away
    reach = int(0.0005 * plan.tail[-1]) + 200
    end = locate(back, plan, plan.tail, int(lag) - reach, int(lag) + reach) if m["found_by"] == "chirp" and not wet else None
    ends = bool(end and end["like"] >= (FOUND_WET if wet else FOUND))
    here = hit.get("place", plan.head[0])
    slope = (end["lag"] - lag) / (end["place"] - here) if ends else 0.0
    cut = len(back) < lag + plan.stop
    if cut:
        flaw("cut", seconds=(lag + plan.stop - len(back)) / rate)
    track = [] if wet else follow(back, plan.sent[plan.start:plan.start + len(xs)], rate, lag + plan.start)
    leaps = []
    if len(track) > 2:
        t, d = np.array([q[0] for q in track]), np.array([q[1] for q in track])
        leaps = jumps(track, float(np.median(np.diff(d) / np.diff(t))))   # a slope is the clocks', a leap that stays is samples lost
        if not ends and not leaps and len(track) > 5:      # no second pair: the slope the song itself shows
            fit = float(np.polyfit(t, d, 1)[0]) / rate
            slope = fit if abs(fit) * len(xs) > 10 else 0.0
        if leaps and ends and not info.get("xruns") and abs(end["lag"] - lag) < STEP:
            # the end is where it should be: only leaps from one steady place to another are samples lost and found again; gear that turns the phase
            # has a lag that follows the notes
            flat = lambda v: float(np.ptp(v)) <= 3.0   # noqa: E731
            leaps = [q for q in leaps if all(flat((d - slope * t * rate)[w]) for i in [int(np.argmax(t >= q[0]))] for w in (slice(max(0, i - 4), i), slice(i, i + 4)))]
            if len(leaps) < 2 or abs(sum(q[1] for q in leaps)) > STEP:
                leaps = []                                 # what was lost once shows at the end
        small = None if leaps or info.get("xruns") or ends and abs(end["lag"] - lag) < 3 or np.median(np.abs(np.diff(d - slope * t * rate))) >= 1.5 else slip(track)
        leaps = [small] if small else leaps
    for at, step in leaps[:3]:
        flaw("dropout", at=clock(at), ms=max(1.0, abs(step) * 1000 / rate))
    if not leaps and info.get("xruns"):
        x = info["xruns"][0]
        if x.get("at_s") is not None and x.get("ms"):
            flaw("dropout", at=clock(max(0, x["at_s"] - plan.start / rate)), ms=x["ms"])
        else:
            flaw("lost_some")
    elif not leaps and not cut and m["found_by"] == "chirp":
        far = end["lag"] if ends else None                 # the end stands off by more than any two clocks run apart: samples lost near it
        if not ends:
            wide = seek(back, plan, plan.tail, int(lag) - rate, int(lag) + rate)
            far = wide["lag"] if wide and wide["like"] >= (FOUND_WET if wet else FOUND) else None
        way = float(np.polyfit(t, d, 1)[0]) * (plan.tail[0] - here) / rate if len(track) > 5 else None   # where the song itself says the end is
        if far is not None and (abs(far - lag - way) > STEP + 1e-4 * plan.tail[0] if way is not None else abs(far - lag) > STEP + 1.5e-4 * plan.tail[0] + (0.02 * rate if wet else 0)):
            flaw("lost_some")
            leaps = [None]
        m["end_heard"] = far is not None
    if leaps or wet:                                       # an effect's smeared chirps say no part of a sample
        slope = 0.0
    if abs(slope) * need > 0.7:
        m["drift_ppm"] = round(slope * 1e6, 2)
        y = io.sinc_read(back, np.arange(need) * (1 + slope) + lag + plan.start + slope * (plan.start - here))
        if not wet and track and max(abs(d - slope * (t * rate + plan.start - here)) for t, d, _r in track) > STEP:
            flaw("wander")
    else:
        a = int(round(lag)) + plan.start
        y = shifted(back, a, need, 0.0 if wet or leaps else lag - round(lag))
    flat = back[max(0, int(round(lag)) + plan.start):int(round(lag)) + plan.start + need]   # as the converter gave it: a read between samples rounds a cut peak off
    quiet = back[max(0, int(lag) + int(0.05 * rate)): max(0, int(lag) + plan.head[0] - int(0.02 * rate))]
    if ch == 2 and not raw:
        if m["found_by"] == "chirp":
            g = np.abs(np.array(hit["gain"]))
            m["swapped"] = bool(max(g[0, 1], g[1, 0]) > 2 * max(g[0, 0], g[1, 1])) if not wet else crossed_wet(back, plan, lag, hit)
            if m["swapped"]:
                y, quiet, flat = y[:, ::-1].copy(), quiet[:, ::-1], flat[:, ::-1]
                hit = dict(hit, gain=[r[::-1] for r in hit["gain"]], likes=[r[::-1] for r in hit["likes"]], near=[r[::-1] for r in hit["near"]])
                end = dict(end, near=[r[::-1] for r in end["near"]]) if end else end
            if not wet:
                _y, _s, m["channel_likeness"] = unswap(y, xs, rate)
        else:
            y, m["swapped"], m["channel_likeness"] = unswap(y, xs, rate)
            quiet, flat = (quiet[:, ::-1], flat[:, ::-1]) if m["swapped"] else (quiet, flat)
    if not raw:
        if m["found_by"] == "chirp" and not wet:
            m["polarity_turned"] = [k + 1 for k in range(ch) if hit["likes"][k][k] < -FOUND]
            if m["polarity_turned"]:
                y = y.copy()
                for k in m["polarity_turned"]:
                    y[:, k - 1] *= -1
        elif not wet:
            y, m["polarity_turned"] = unflip(y, xs, rate)
    n = len(xs)
    sent_r, back_r = [rms(xs[:, k]) for k in range(ch)], [rms(y[:n, k]) for k in range(ch)]
    m["gain_db"] = [round(db(back_r[k]) - db(sent_r[k]), 2) if sent_r[k] > 1e-6 else None for k in range(ch)]
    if len(quiet) > 0.05 * rate:
        m["noise_dbfs"] = [round(db(rms(quiet[:, k])), 1) for k in range(ch)]
        hz, hum = hum_of(quiet, rate)
        after = back[int(lag) + plan.tail[-1] + len(plan.pilots[0]) + int(0.15 * rate):]   # and after the take: a ground may come loose in the song
        hz2, hum2 = hum_of(after, rate) if not wet and not cut else (None, -200.0)
        if hz2 and hum2 > (hum if hz else -200.0) + 1:
            hz, hum = hz2, hum2
        if hz:
            m["hum_hz"], m["hum_dbfs"] = hz, round(hum, 1)
    flat = flat if len(flat) else np.zeros((1, ch))
    m["peak_dbfs"] = [round(db(float(np.max(np.abs(flat[:, k])))), 2) for k in range(ch)]
    m["clipped_samples"] = [int(np.sum(np.abs(flat[:, k]) >= CLIP)) for k in range(ch)]
    w = np.array([sent_r[k] ** 2 for k in range(ch)])
    likes = [abs(same(y[:n, k], xs[:, k])) for k in range(ch)]
    m["likeness"] = round(float(np.sum(w * likes) / np.sum(w)), 3) if np.sum(w) > 0 else 1.0
    if m["found_by"] == "chirp":
        g = [[db(abs(v)) for v in row] for row in hit["gain"]]
        m["chirp_gain_db"] = [round(g[k][k], 2) for k in range(ch)]
        if ch == 2:
            m["leak_db"] = [round(g[k][1 - k] - g[k][k], 1) for k in range(2)]
    m["one_stream"] = bool(info.get("one_stream"))
    if m["one_stream"]:
        m["latency_ms"] = round((lag - float(info.get("pre_s") or 0) * rate) * 1000 / rate, 2)
    heard = [hit["near"][k][k] for k in range(ch)] if m["found_by"] == "chirp" else None
    last = [end["near"][k][k] for k in range(ch)] if ends else None
    if wet:
        heard, last = answers_wet(back[:, ::-1] if m["swapped"] else back, plan, lag, m["noise_dbfs"]), None
    judge(m, y, xs, rate, wet, heard, last)
    return y, m


def chirp_db(back, plan, lag):
    """What each input hears while each output's first chirp sounds, dBFS RMS: [out][in]."""
    p = len(plan.pilots[0]) + int(0.5 * GAP * plan.rate)
    return [[db(rms(back[max(0, int(lag) + a):max(0, int(lag) + a + p), k])) for k in range(back.shape[1])] for a in plan.head]


def crossed_wet(back, plan, lag, hit):
    """An effect smears its chirps too far for their gains to say on which side they came: the side that is the louder by far while the first sounds
    does, when the other side answers the second (the first one's echo may still stand over it)."""
    g = chirp_db(back, plan, lag)
    return bool(g[0][1] > g[0][0] + 6 and hit["likes"][1][0])


def answers_wet(back, plan, lag, noise):
    """1 for an input that hears more than its noise while the chirps sound, 0 for one that does not, 0.5 where the noise hides them on every side."""
    g = np.array(chirp_db(back, plan, lag))
    over = [float(np.max(g[:, k])) - (noise[k] if noise[k] is not None else -200.0) for k in range(back.shape[1])]
    return [0.5 if max(over) < 10 else float(v >= 3) for v in over]


def own(y, xs, k):
    """Channel k of the return carries what went out on it, and not only what the other side lets over: its part that the other side has not is there.
    Where the two sides are alike the level says it."""
    n = min(len(y), len(xs))
    a, b, v = xs[:n, k], xs[:n, 1 - k], y[:n, k]
    bb = float(np.dot(b, b)) + 1e-18
    r = a - float(np.dot(a, b)) / bb * b
    if rms(r) < 0.1 * rms(a):
        return abs(same(v, a)) > 0.5 and db(rms(v)) - db(rms(a)) > db(rms(y[:n, 1 - k])) - db(rms(b)) - 12
    return abs(same(v - float(np.dot(v, b)) / bb * b, r)) > 0.2


def expected(X, Y, rate):
    """The level each second of the return should have, dB, by what the gear does to each octave: a highpass is not to be taken for a dead channel where
    the song is a bass alone. X and Y: the send and the return, a second a row. From the loud seconds in which an octave carries something, its gain is
    the one four fifths of them stay under (a channel gone for half of the song does not lower it), 15 dB over the whole's own at most."""
    edges = np.array([0, 60, 120, 250, 500, 1000, 2000, 4000, 8000, rate])
    at = np.searchsorted(np.fft.rfftfreq(X.shape[1], 1 / rate), edges)
    P, Q = (np.concatenate([_bands(A[i:i + 32], at) for i in range(0, len(A), 32)]) for A in (X, Y))
    all_ = np.sum(P, 1)
    song = all_ > 0.01 * np.max(all_)                       # in its quiet a compressor lets go and the noise is louder than the song
    whole = np.percentile(np.sum(Q[song], 1) / (all_[song] + 1e-30), 80)
    want = np.zeros(len(X))
    for k in range(P.shape[1]):
        has = song & (P[:, k] > 1e-3 * all_)
        if has.sum() >= 3:
            want += P[:, k] * min(np.percentile(Q[has, k] / (P[has, k] + 1e-30), 80), 30 * whole)
    n = X.shape[1]
    return 10 * np.log10(2 * want / n ** 2 + 1e-24)


def _bands(A, at):
    F = np.abs(np.fft.rfft(A, axis=1)) ** 2
    return np.stack([np.sum(F[:, u:v], axis=1) for u, v in zip(at[:-1], at[1:])], 1)


def fell_at(y, xs, rate, noise, wet, alive=False):
    """The second at which one channel goes and stays away for two loud seconds or more, or None: far under the level it should have, or down in the
    loop's noise while the song is well over it, or with something else in the song's place (a hum, a hiss). alive: its last chirp came back."""
    n = rate
    q = min(len(xs), len(y)) // n
    if q < 3:
        return None
    X, Y = xs[:q * n].reshape(q, n), y[:q * n].reshape(q, n)
    want, level = expected(X, Y, rate), 20 * np.log10(np.sqrt(np.mean(Y ** 2, axis=1)) + 1e-12)
    loud = np.nonzero(want > np.max(want) - 30)[0]
    if len(loud) < 3:
        return None
    if not wet and np.any(level[loud] < want[loud] - 45):
        return int(loud[np.nonzero(level[loud] < want[loud] - 45)[0][0]])
    loud = np.nonzero(want > np.max(want) - 20)[0]
    level, want = level[loud], want[loud]
    gone = (level < noise + 6) & (want > noise + 20) if noise is not None else np.zeros(len(loud), bool)
    if not wet:
        gone |= level < want - FELL_DB
        like = np.array([abs(same(Y[i], X[i])) for i in loud])
        if not alive and np.percentile(like, 90) > 0.6:
            gone |= like < 0.15
    run = 3 if wet else 2
    for i in range(len(loud) - run + 1):
        if gone[i:i + run].all():
            return int(loud[i])
    return None


def judge(m, y, xs, rate, wet, heard=None, last=None):
    """The flaws of a pass that was found, the gravest first (17.11.2026, Viktor: «Строй обязательно», a loop that does not bring the send
    back makes no take)."""
    out, ch = [], xs.shape[1]
    gains = [g for g in m["gain_db"] if g is not None]
    dead = [k for k in range(ch) if m["gain_db"][k] is not None and m["gain_db"][k] < DEAD_GAIN_DB]
    if ch == 2 and not wet and m.get("chirp_gain_db"):      # by the chirps, which go out alike on both sides
        dead = [k for k in range(ch) if k in dead or m["gain_db"][k] is not None and m["chirp_gain_db"][k] < max(m["chirp_gain_db"]) - APART_DB]
    if heard and ch == 2:                                   # HERESY 3518: a loud floor, or the other side's crosstalk, is no return: its chirp is not there
        for k in range(ch):
            if k not in dead and m["gain_db"][k] is not None and heard[k] < (0.5 if wet else FOUND) <= max(heard) and (wet or not own(y, xs, k)):
                dead.append(k)
    if gains and len(dead) == len(gains):
        out.append(["silent", {"likeness": m["likeness"], "gains": " / ".join("{0:+.1f}".format(g).replace("-", "\u2212") for g in gains) or "\u2014"}])
    else:
        out += [["lost_channel", {"channel": k + 1, "gain": m["gain_db"][k]}] for k in dead]
        if not wet and not dead and not m["flaws"] and m["likeness"] < (0.8 if m["found_by"] == "take" else DEAD_LIKENESS) and (
                m["found_by"] == "take" or coherent(y, xs, rate) < 0.5):   # no chirp came back: the take must be sure
            out.append(["unlike", {"likeness": m["likeness"]}])
    if not out and not any(c in ("cut", "dropout", "lost_some", "wander") for c, _f in m["flaws"]):   # a channel that goes on the way
        for k in range(ch):
            at = fell_at(y[:, k], xs[:, k], rate, m["noise_dbfs"][k], wet, bool(last and last[k] >= FOUND)) if m["gain_db"][k] is not None else None
            if at is None and last and heard and max(last) >= FOUND and heard[k] >= FOUND and last[k] < 0.2:   # in a quiet end: its last chirp is not there
                at = len(xs) // rate
            if at is not None:
                out.append(["fell", {"channel": k + 1, "at": clock(at)}])
    if any(m["clipped_samples"]):
        c = m["clipped_samples"]
        out.append(["clipped", {"left": c[0], "right": c[-1] if ch > 1 else 0}])
    if m.get("hum_hz") and gains and not out:
        loud = max(db(rms(y[:len(xs), k])) for k in range(ch))
        if loud - m["hum_dbfs"] < HUM_UNDER:
            out.append(["hum", {"hz": m["hum_hz"], "db": m["hum_dbfs"], "under": loud - m["hum_dbfs"]}])
    grave = {"silent": 0, "lost_channel": 1, "unlike": 2, "zeros": 0, "cut": 3, "dropout": 4, "lost_some": 4, "wander": 5, "fell": 3, "clipped": 6, "hum": 7}
    m["flaws"] = sorted(m["flaws"] + out, key=lambda f: grave.get(f[0], 9))


GONE = ("silent", "lost_channel", "unlike", "zeros")       # nothing of the take in it: never written, whatever the step says


def why(m):
    return "; ".join(words(c, **f) for c, f in m.get("flaws") or [])


def settle(m, p):
    """What becomes of a pass with a flaw, by the step's «flaw»: «refuse» (nothing is written, the source stays), «mark» (the return kept, its name
    says FLAWED), «dry» (the source goes on as it came, said). Returns "" for a clean pass, «mark» or «dry»; raises when refused."""
    if not m.get("flaws"):
        return ""
    how, gone = str(p.get("flaw") or "refuse"), any(c in GONE for c, _f in m["flaws"])
    if how == "dry":
        return "dry"
    if gone or how not in ("mark", "say"):
        raise GateError("refused", why=why(m)[:240])
    return "mark"


def room_for(seconds, rate, ch):
    """Raises before a note when the pass would not fit the memory: a two-hour set of two channels takes some 35 GB while it is lined up, and the
    kernel ended the step after the last note, with nothing written."""
    need = 6.5 * seconds * rate * ch * 8 / 2 ** 30
    if need < 2:
        return
    try:
        used, total = winx.meminfo_mb()[:2]
    except Exception:  # noqa: BLE001   a machine that does not say: not refused for that
        return
    if need > 0.9 * (total - used) / 1024:
        raise GateError("no_memory", minutes=seconds / 60, need=need, free=(total - used) / 1024)


def time_for(seconds, passes=1):
    """Raises before a note when the step would play longer than the lab lets one last."""
    hours = passes * (seconds + 8) / 3600
    if hours > LONGEST_S / 3600:
        raise GateError("too_long", hours=hours, most=LONGEST_S / 3600)


def through(x, sr, p, send_db, stop=None):
    """x (n, 2) at sr out at send_db and back: (the return at sr, its measure). On a mono box two passes, the left then the right. The return is as
    long as x, and the effect's tail longer when the gear is a send. It judges the pass (m["flaws"]) and raises only when the hardware refused;
    settle() says what becomes of a flaw."""
    g = gateway(p)
    if not len(x) or not np.isfinite(np.sum(x)):            # one NaN is a full-scale crack in the gear
        raise GateError("not_sound")
    rate = g["rate"]
    room_for(len(x) / sr + 2 * g["tail_s"], rate, 1 if g["kind"] == "mono" else 2)
    xs = x if sr == rate else resample_poly(x, rate, sr, axis=0)
    send_db = min(float(send_db), 0.0 - db(float(np.max(np.abs(xs)))))   # the converter's own end: past it the send itself would be cut square
    k = 10 ** (send_db / 20)
    mon = monitor_of(p, g["out"])
    top = min(CHIRP_DB, send_db - 12.0) if p.get("chirp_db") is None else min(-12.0, float(p["chirp_db"]))
    ys, ms = [], []
    for part in ([xs] if g["kind"] != "mono" else [xs[:, :1], xs[:, 1:2]]):
        plan = Plan(part * k, rate, top, g["tail_s"])
        back, info = io.play_record(plan.sent, rate, g, mon, stop)
        y, m = measure(back, plan, part * k, info, g["kind"] == "send", on(p.get("raw", False)))
        ys.append(y)
        ms.append(m)
        if any(c in GONE for c, _f in m["flaws"]):
            break
    m = ms[0]
    if g["kind"] == "mono":                                # one box, two passes: their numbers side by side
        m = dict(ms[0], passes=ms, likeness=min(q["likeness"] for q in ms))
        for key in ("gain_db", "noise_dbfs", "peak_dbfs", "clipped_samples"):
            m[key] = [q[key][0] for q in ms] + [None if key == "gain_db" else 0] * (2 - len(ms))
        m["polarity_turned"] = [i + 1 for i, q in enumerate(ms) if q["polarity_turned"]]
        m["flaws"] = [[c, dict(f, channel=i + 1) if "channel" in f else f] for i, q in enumerate(ms) for c, f in q["flaws"]]
        y = np.hstack(ys) if len(ys) == 2 else np.hstack([ys[0], np.zeros_like(ys[0])])
    else:
        y = ys[0]
    if sr != rate:
        want = len(x) + int(round(g["tail_s"] * sr))
        y = resample_poly(y, sr, rate, axis=0)[:want]
        if len(y) < want:
            y = np.vstack([y, np.zeros((want - len(y), 2))])
    m.update(out=g["out"], rate=rate, monitor=mon, send_db=send_db, kind=g["kind"],
             channels="swapped, put back" if m["swapped"] else "as sent", **{"in": g["in"]})
    m.pop("swapped", None)
    return y, m


def passed(x, sr, p, send_db, stop=None):
    """through() and settle() as a step wants them: (y, m, "" | "mark" | "dry"). An interface that refuses (busy, unplugged) is a flaw like any other for
    a step that said «go on with the source»: a long way of a hundred takes does not stop at a switched off box."""
    try:
        y, m = through(x, sr, p, send_db, stop)
    except GateError as e:
        if str(p.get("flaw")) != "dry" or e.code == "stopped":
            raise
        return x, {"flaws": [[e.code, e.facts]], "gain_db": [None, None], "noise_dbfs": [None, None], "send_db": send_db}, "dry"
    return y, m, settle(m, p)


# ── the send's level ────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
def ceiling(p, peaks_db=()):
    """The loudest send the step allows, dB (0 when it does not say); lower by what the sound itself stands over full scale (a hot float file, a side
    lifted for its trip, voices summed), so that what goes out never peaks over the step's limit."""
    try:
        top = max(-60.0, min(0.0, float(p.get("top", 0))))
    except (TypeError, ValueError):
        top = 0.0
    return top - max([0.0, *peaks_db])


def auto_send(peaks_db, gains_db, fallback, top=0.0):
    """The send that brings the return's peaks near TARGET_PEAK on each channel, never over top; the one set when no gain is kept."""
    if not gains_db or any(v is None for v in gains_db):
        return min(fallback, top), words("send_set")
    s = min(TARGET_PEAK - pk - gn for pk, gn in zip(peaks_db, gains_db))
    return max(-60.0, min(top, round(s * 2) / 2)), words("send_loop", left=gains_db[0], right=gains_db[1])


def loudest(x, sr, seconds=20.0):
    """HERESY 2628: the take's loudest stretch of `seconds` (by 1 s blocks of power), the whole take when it is shorter."""
    n, L = len(x), int(seconds * sr)
    if n <= L:
        return x
    pw = np.array([float(np.mean(x[i:i + sr] ** 2)) for i in range(0, n - sr + 1, sr)])
    k = max(1, L // sr)
    if len(pw) <= k:
        return x
    at = int(np.argmax(np.convolve(pw, np.ones(k), "valid"))) * sr
    return x[at:at + L]


def send_by_loudness(x, sr, p, send, tol=0.5, tries=3, stop=None):
    """HERESY 2628: the send whose return has the loudness that went out (±tol LU), found on the take's loudest 20 s in up to `tries` short passes;
    the step from one to the next by the slope they showed (a compressor makes it less than 1), never past the step's ceiling or a card output peak
    of −0.5 dBFS, 3 dB down after a pass whose input clipped. (send, how, trials)."""
    seg = loudest(x, sr)
    want = lufs(seg, sr)
    top = min(ceiling(p, [db(float(np.max(np.abs(x))))]), -0.5 - db(float(np.max(np.abs(seg)))))
    s = max(-60.0, min(float(send), top))
    trials = []
    for _ in range(tries):
        y, m = through(seg, sr, p, s, stop)
        if any(c in GONE for c, _f in m.get("flaws") or []):
            raise GateError("refused", why=why(m)[:240])
        got = lufs(y[:len(seg)], sr)
        clip = int(sum(m.get("clipped_samples") or [0]))
        trials.append({"send_db": s, "lufs": round(got, 2), "clipped": clip, "return_peak_db": round(db(float(np.max(np.abs(y)))), 2)})
        d = want - got
        if abs(d) <= tol and not clip:
            break
        slope = 1.0
        if len(trials) >= 2 and trials[-1]["send_db"] != trials[-2]["send_db"]:
            slope = max(0.2, min(1.5, (trials[-1]["lufs"] - trials[-2]["lufs"]) / (trials[-1]["send_db"] - trials[-2]["send_db"])))
        ns = s - 3.0 if clip else s + d / slope
        ns = max(-60.0, min(top, round(ns * 2) / 2))
        if ns == s:
            break
        s = ns
    clean = [t for t in trials if not t["clipped"]]
    last = min(clean, key=lambda t: abs(want - t["lufs"])) if clean else min(trials, key=lambda t: (t["clipped"], -t["send_db"]))
    s, short = last["send_db"], want - last["lufs"]
    if not clean:                                       # every try clipped: well under them, and the pass itself is judged
        s = max(-60.0, min(t["send_db"] for t in trials) - 6.0)
    louder = [t for t in trials if t["clipped"] and t["send_db"] > s]
    if short > tol and louder:
        at = min(louder, key=lambda t: t["send_db"])
        how = words("send_loud_clip", send=round(s, 1), at=round(at["send_db"], 1), clipped=at["clipped"], got=last["lufs"], want=want, short=short)
    elif short > tol and last["return_peak_db"] + short > -0.3:   # a compressor's return stands high over its loudness: more from the gear would clip the input
        how = words("send_loud_full", send=round(s, 1), got=last["lufs"], want=want, peak=last["return_peak_db"], short=short)
    elif short > tol and s >= top - 0.01:
        how = words("send_loud_short", send=round(s, 1), got=last["lufs"], want=want, up=max(1, round(short)))
    else:
        how = words("send_loud", got=last["lufs"], want=want, tries=len(trials))
    return s, how, trials


# ── the level of what came back ─────────────────────────────────────────────────────────────────────────────────────────────────────────────
def level_db(x, sr):
    v = lufs(x if x.ndim == 2 else np.stack([x, x], axis=1), sr)
    return None if v <= -69.0 else v


def channel_gains(pairs, sr, cap=12.0):
    """HERESY 1574: each (name, sent, back) part's gain back to the level it was sent at, dB; a silent part keeps 0; within ±cap, so a dead channel is
    not lifted into its noise."""
    out = {}
    for name, sent, back in pairs:
        a, b = level_db(sent, sr), level_db(back, sr)
        out[name] = 0.0 if a is None or b is None else round(max(-cap, min(cap, a - b)), 2)
    return out


def held(y, sr, want_lufs, peak=-0.3):
    """y as loud as asked, turned down whole when its true peak would pass `peak`: (y, the gain given)."""
    g = 10 ** ((want_lufs - lufs(y, sr)) / 20)
    tp = true_peak(y * g, sr)
    if tp > peak:
        g *= 10 ** ((peak - tp) / 20)
    return y * g, g


def in_phase(y, x, sr, n=4096):
    """The return turned in phase, frequency by frequency, to where its source stands, its levels as they are: for the two mixed. HERESY 3518, on real gear at
    48 kHz: the converters' own filters turn the top (by 80 degrees at 16 kHz, 155 at 19) and a valve stage the bass, and half of the gear beside half of the
    source lost 3 dB at 16 kHz and 7 at 19. Where the two are not one sound (a moving effect, no such highs in the song) nothing is turned."""
    from scipy.signal import csd, oaconvolve, welch
    m, out = min(len(x), len(y)), np.array(y)
    if m < 4 * n:
        return out
    for k in range(y.shape[1]):
        P = csd(x[:m, k], y[:m, k], sr, nperseg=n)[1]
        q = np.abs(P) ** 2 / (welch(x[:m, k], sr, nperseg=n)[1] * welch(y[:m, k], sr, nperseg=n)[1] + 1e-30)
        sure = np.clip((q - 0.5) / 0.3, 0, 1)
        turn = np.conj(P) / (np.abs(P) + 1e-30) * sure + (1 - sure)
        turn = np.where(np.abs(turn) > 1e-3, turn / (np.abs(turn) + 1e-30), 1.0)
        turn[0], turn[-1] = 1.0, 1.0
        h = np.fft.fftshift(np.fft.irfft(turn, n)) * np.hanning(n + 1)[:n]
        out[:, k] = oaconvolve(y[:, k], h, mode="full")[n // 2:n // 2 + len(y)]
    return out


def under(want, got):
    """The line's word when held() could not give the loudness asked: gear that turns the phase or lets the hits through hands back higher peaks."""
    return [words("under", db=want - got)] if want - got > 0.3 else []


def gain_track(sent, back, sr, hop_s=0.02):
    """The gear's gain on one channel as it moved, dB a sample: back over sent in 20 ms windows, quiet windows from their neighbours, smoothed."""
    from scipy.ndimage import median_filter
    h = max(1, int(hop_s * sr))
    n = min(len(sent), len(back)) // h
    if n < 3:
        return np.zeros(len(sent))
    s = np.sqrt(np.mean(sent[: n * h].reshape(n, h) ** 2, axis=1)) + 1e-12
    b = np.sqrt(np.mean(back[: n * h].reshape(n, h) ** 2, axis=1)) + 1e-12
    g = 20 * np.log10(b / s)
    loud = 20 * np.log10(s) > 20 * np.log10(np.max(s)) - 45
    if loud.sum() < 3:
        return np.zeros(len(sent))
    idx = np.arange(n)
    g = median_filter(np.interp(idx, idx[loud], g[loud]), size=5, mode="nearest")
    return np.interp(np.arange(len(sent)), (idx + 0.5) * h, g)


def relink(sent_l, sent_r, left, right, sr):
    """Two sides the gear pressed apart (two passes, or two unlinked channels) given the deeper of their two gains as they moved, as a linked
    detector does: the picture stays still, the colour stays. (left, right, what moved)."""
    gl, gr = gain_track(sent_l, left, sr), gain_track(sent_r, right, sr)
    dl, dr = gl - np.median(gl), gr - np.median(gr)
    d = np.minimum(dl, dr)
    n = min(len(left), len(d))
    return left[:n] * 10 ** ((d - dl)[:n] / 20), right[:n] * 10 ** ((d - dr)[:n] / 20), {
        "left_moved_db": round(float(np.percentile(dl, 99) - np.percentile(dl, 1)), 2),
        "right_moved_db": round(float(np.percentile(dr, 99) - np.percentile(dr, 1)), 2),
        "added_most_db": round(float(min(np.min(d - dl), np.min(d - dr))), 2)}


def notes(m):
    """What a pass says beside its numbers, in a line's parts: crossed cables, a channel upside down, the drift taken out."""
    out = []
    if m.get("channels", "").startswith("swapped"):
        out.append(words("crossed"))
    if m.get("polarity_turned"):
        out.append(words("inverted", channels=", ".join(map(str, m["polarity_turned"]))))
    if m.get("leak_db") and min(m["leak_db"]) > -6 and m.get("kind") == "stereo":
        out.append(words("mixed", db=min(m["leak_db"])))
    if m.get("drift_ppm"):
        out.append(words("drift", ppm=m["drift_ppm"]))
    return out


# ── find the loop ───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
def find(p, top=-24.0, stop=None):
    """«Find the loop»: a second of silence and two chirps on each output, first at −48 dBFS, louder only when nothing answers and never over top.
    {ok, codes: what is wrong by the page's own words, the gravest first, said: the same in English, levels_db: each output on each input, …}."""
    g = gateway(p)
    ch, rate, top = len(g["out_ch"]), g["rate"], max(-48.0, min(-6.0, float(top)))
    wet, levels, codes = g["kind"] == "send", [], []
    for lv in sorted({-48.0, -36.0, top}):
        if lv <= top:
            levels.append(lv)
    hit = back = None
    for lv in levels:
        plan = Plan(np.zeros((int(0.1 * rate), ch)), rate, lv, g["tail_s"])
        back, info = io.play_record(plan.sent, rate, g, "", stop)
        hit = (locate_wet if wet else locate)(back, plan, plan.head, 0, min(len(back), 6 * rate)) if np.any(back) else None
        floor_ = FOUND_WET if wet else FOUND
        sure = hit and all(max(abs(v) for v in row) >= (floor_ if wet else 0.8) for row in hit["likes"])
        if hit and hit["like"] < floor_:
            hit = None
        if sure:
            break
    r = {"out": g["out"], "in": g["in"], "rate": rate, "kind": g["kind"], "level_db": lv, "top_db": top, "ok": False, "at": time.strftime("%Y-%m-%d %H:%M")}
    if hit is None:
        n = back[: int(0.8 * rate)]
        r.update(codes=[["zeros", {}] if not np.any(back) else ["nothing", {"noise": round(max(db(rms(n[:, k])) for k in range(ch)), 1), "level": lv}]])
        r["said"] = [find_said(c, f) for c, f in r["codes"]]
        return r
    lag = hit["lag"]
    quiet = back[max(0, int(lag) + int(0.05 * rate)): max(0, int(lag) + plan.head[0] - int(0.02 * rate))]
    noise = [round(db(rms(quiet[:, k])), 1) if len(quiet) else None for k in range(ch)]
    hz, hum = hum_of(quiet, rate)
    lev = [[round(db(abs(v)), 1) for v in row] for row in hit["gain"]]
    sign = [[round(v, 3) for v in row] for row in hit["likes"]]
    seen = [[abs(v) >= (FOUND_WET if wet else FOUND) for v in row] for row in hit["likes"]]
    route = {}
    for j in range(ch):
        k = int(np.argmax(np.abs(hit["gain"][j]))) if any(seen[j]) else None
        route[str(j + 1)] = None if k is None else {"in": k + 1, "level_db": lev[j][k], "leak_db": round(lev[j][1 - k] - lev[j][k], 1) if ch == 2 else None,
                                                    "inverted": bool(hit["likes"][j][k] < 0 and not wet)}
    if wet and ch == 2:                                     # an effect rings on over the other side's chirp: the input that hears neither is the missing one
        deaf = [k for k in range(2) if not any(row[k] for row in hit["likes"])]
        route.update({str(k + 1): None for k in deaf if len(deaf) == 1})
    ins = [route[o]["in"] for o in route if route[o]]
    dead = [int(o) for o in route if not route[o]]
    codes += [["one_missing", {"channel": o}] for o in dead]
    if ch == 2 and not dead:
        if ins == [2, 1]:
            codes.append(["crossed", {}])
        elif ins[0] == ins[1]:
            codes.append(["both_on_one", {"input": ins[0]}])
    turned = [int(o) for o in route if route[o] and route[o]["inverted"]]
    if turned:
        codes.append(["inverted", {"channels": ", ".join(map(str, turned))}])
    leaks = [route[o]["leak_db"] for o in route if route[o] and route[o]["leak_db"] is not None]
    if leaks and max(leaks) > -20 and not (ch == 2 and not dead and ins[0] == ins[1]) and not wet:
        codes.append(["leak", {"db": round(max(leaks), 1)}])
    gains = [route[o]["level_db"] for o in route if route[o]]
    if hz and hum > -65:
        codes.append(["hum", {"hz": hz, "db": round(hum, 1)}])
    if any(v is not None and v > -60 for v in noise) and not (hz and hum > -65):
        codes.append(["noisy", {"db": max(v for v in noise if v is not None)}])
    if gains and max(gains) > 12:
        codes.append(["hot", {"db": max(gains)}])
    if gains and min(gains) < -30:
        codes.append(["faint", {"db": min(gains)}])
    if ch == 2 and len(gains) == 2 and abs(gains[0] - gains[1]) > 1.5:
        codes.append(["apart", {"db": round(abs(gains[0] - gains[1]), 1), "side": "L" if gains[0] > gains[1] else "R"}])
    if info.get("xruns"):
        codes.append(["lost_samples", {}])
    bad = {"one_missing", "both_on_one", "crossed", "inverted", "leak", "hum", "lost_samples"}
    r.update(ok=not any(c in bad for c, _f in codes), codes=codes, route=route, levels_db=lev, likeness=sign, send_db=lv, noise_dbfs=noise,
             gain_db=[(route[o] or {}).get("level_db") for o in route], hum_hz=hz, hum_dbfs=round(hum, 1) if hz else None,
             found_at_ms=round(lag * 1000 / rate, 2), one_stream=bool(info.get("one_stream")),
             latency_ms=round((lag - float(info.get("pre_s") or 0) * rate) * 1000 / rate, 2) if info.get("one_stream") else None)
    r["said"] = [find_said(c, f) for c, f in codes] or [find_said("fine", {})]
    return r


FIND = {
    "fine": "The loop is whole: each output comes back on its own input, the right way up.",
    "nothing": "Nothing came back up to {level:g} dBFS; the input hears {noise:g} dBFS of its own. Is the gear on and not muted, are the cables in, is this the right input?",
    "zeros": "The input gives nothing but zeros: a muted input, or a program without the permission to use the microphone (Windows, macOS).",
    "one_missing": "Channel {channel} does not come back: its cable, or the gear's switch for that side.",
    "crossed": "The cables are crossed: output 1 comes back on input 2. A pass puts it right by itself; better swap the two plugs.",
    "both_on_one": "Both outputs come back on input {input}: a mono cable, or the gear sums its two sides.",
    "inverted": "Channel {channels} comes back upside down: a cable's pins, or the gear's phase switch. A pass turns it right by itself.",
    "leak": "Each side is heard on the other at {db:g} dB: the two channels mix somewhere on the way.",
    "hum": "The loop hums at {hz:g} Hz, {db:g} dBFS: a ground loop, or a cable beside a transformer.",
    "noisy": "The loop's noise is {db:g} dBFS: high for a take; is an input's gain far up?",
    "hot": "The gear gives {db:g} dB more than it gets: turn its output or the input's gain down, or the input will clip.",
    "faint": "The return is {db:g} dB under the send: turn the gear's output up, or see whether its line level is −10 dBV against +4 dBu.",
    "apart": "The two sides come back {db:g} dB apart, {side} louder: set them by the gear's knobs, the last decibel by Balance.",
    "lost_samples": "The interface lost samples during the test: a larger buffer, another USB port, less load on the computer.",
}


def find_said(code, facts):
    return FIND.get(code, code).format(**facts)


# ── the gear's passport ─────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
SWEEP_S, SWEEP_DB, TONE_S, TONE_GAP = 5.0, -36.0, 0.7, 0.35


def sweep(rate, s=SWEEP_S, f0=15.0, f1=22000.0):
    f1 = min(f1, 0.47 * rate)
    n = int(s * rate)
    t, k = np.arange(n) / rate, np.log(f1 / f0)
    x = np.sin(2 * np.pi * f0 * s / k * (np.exp(t / s * k) - 1))
    a, b = int(0.05 * rate), int(0.01 * rate)
    x[:a] *= 0.5 - 0.5 * np.cos(np.pi * np.arange(a) / a)
    x[-b:] *= 0.5 + 0.5 * np.cos(np.pi * np.arange(b) / b)
    return x


def response(y, s, rate, points):
    """The gain of y over the sweep s at each frequency, dB, a sixth of an octave wide."""
    n = 1 << int(np.ceil(np.log2(len(y) + len(s))))
    S, Y = np.fft.rfft(s, n), np.fft.rfft(y, n)
    f = np.fft.rfftfreq(n, 1 / rate)
    ps, py = np.concatenate([[0], np.cumsum(np.abs(S) ** 2)]), np.concatenate([[0], np.cumsum(np.abs(Y) ** 2)])
    out = []
    for c in points:
        a, b = np.searchsorted(f, [c * 2 ** (-1 / 12), c * 2 ** (1 / 12)])
        b = max(b, a + 1)
        out.append(round(10 * float(np.log10((py[b] - py[a] + 1e-30) / (ps[b] - ps[a] + 1e-30))), 2))
    return out


def passing(y, s, rate, hz=1000.0, f0=15.0, f1=22000.0):
    """How much of the sweep s is in y while it passes hz (a third of an octave), whatever its phase: what one side leaks to the other lies far under the
    loop's noise, and response() took five seconds of that noise for it (−66 dB for a real −80; HERESY 3518, on real gear)."""
    from scipy.signal import hilbert
    k = np.log(min(f1, 0.47 * rate) / f0) / len(s)
    a, b = (int(np.log(hz * 2 ** (e / 6) / f0) / k) for e in (-1, 1))
    h = hilbert(s[a:b] * np.hanning(b - a))
    return float(np.abs(np.dot(y[a:b], np.conj(h))) / np.dot(np.abs(h), np.abs(h)) * 2)


def tone_of(y, rate, hz=1000.0):
    """A held tone's level and harmonics (2nd to 7th), dB against it, and its distortion and noise in %."""
    n = int(len(y) // (rate / hz) * (rate / hz))
    y = y[:n] - np.mean(y[:n])
    w = np.blackman(n)
    p = np.abs(np.fft.rfft(y * w)) ** 2 / np.sum(w ** 2) / n * 2
    hzs, at = rate / n, []
    for h in range(1, 8):
        c = int(round(hz * h / hzs))
        at.append(float(np.sum(p[c - 4:c + 5])) if c + 5 < len(p) else 0.0)
    a, b = int(20 / hzs), min(len(p), int(20000 / hzs))
    total = float(np.sum(p[max(5, a):b]))
    f = at[0] + 1e-30
    return {"level": 10 * float(np.log10(f)), "h": [round(10 * float(np.log10((v + 1e-30) / f)), 1) for v in at[1:]],
            "thd": 100 * float(np.sqrt(sum(at[1:]) / f)), "thdn": 100 * float(np.sqrt(max(0.0, total - at[0]) / f))}


def passport(p, top=-18.0, folder=None, stop=None, name=""):
    """The gear measured the quiet way, about half a minute: its noise in a silence, its response by a slow sweep at −36 dBFS (or top, when that is
    lower) on each channel alone, then a 1 kHz tone climbing from −48 dBFS to top in steps of 6 dB, never louder. The sweeps go first: a tone
    leaves an optical compressor pressed for seconds, and a sweep right after it would read the bass low."""
    g = gateway(p)
    ch, rate, top = len(g["out_ch"]), g["rate"], max(-48.0, min(-3.0, float(top)))
    if g["kind"] == "send":
        raise GateError("refused", why="an effect that gives back only itself has no passport of this kind")
    sw, lv = sweep(rate), min(SWEEP_DB, top)
    steps = [float(v) for v in np.arange(-48.0, top + 0.01, 6.0)]
    if steps[-1] < top:
        steps.append(top)
    q, gap, tn, tg = int(2.0 * rate), int(0.6 * rate), int(TONE_S * rate), int(TONE_GAP * rate)
    total = q + ch * (len(sw) + gap) + gap + len(steps) * (tn + tg)
    x = np.zeros((total, ch))
    at, sweeps, tones = q, [], []
    for k in range(ch):
        x[at:at + len(sw), k] = sw * 10 ** (lv / 20)
        sweeps.append(at)
        at += len(sw) + gap
    at += gap
    tone = np.sin(2 * np.pi * 1000 * np.arange(tn) / rate)
    e = int(0.01 * rate)
    tone[:e] *= np.linspace(0, 1, e)
    tone[-e:] *= np.linspace(1, 0, e)
    for s in steps:
        x[at:at + tn] = (tone * 10 ** (s / 20))[:, None]
        tones.append(at)
        at += tn + tg
    plan = Plan(x, rate, lv)
    back, info = io.play_record(plan.sent, rate, g, "", stop)
    y, m = measure(back, plan, x, info)
    grave = [f for f in m["flaws"] if f[0] != "hum"]
    if grave:
        raise GateError("refused", why="; ".join(words(c, **f) for c, f in grave)[:240])
    pts = [round(float(v), 1) for v in np.geomspace(20, min(20000, 0.45 * rate), 73)]
    res = {"gear": str(name or "")[:80], "at": time.strftime("%Y-%m-%d %H:%M"), "out": g["out"], "in": g["in"], "rate": rate, "kind": g["kind"],
           "top_db": top, "sweep_db": lv, "hz": pts, "channels": []}
    noise = y[int(0.3 * rate): q - int(0.05 * rate)]
    nf = np.fft.rfftfreq(len(noise), 1 / rate)
    band = (nf >= 20) & (nf <= 20000)
    for k in range(ch):
        fr = response(y[sweeps[k]:sweeps[k] + len(sw) + gap // 2, k], sw * 10 ** (lv / 20), rate, pts)
        ref = float(np.interp(1000, pts, fr))
        c = {"gain_db": round(ref, 2), "response_db": [round(v - ref, 2) for v in fr]}
        if ch == 2:
            c["crosstalk_1k_db"] = round(db(passing(y[sweeps[k]:, 1 - k], sw, rate) / max(1e-9, passing(y[sweeps[k]:, k], sw, rate))), 1)
        P = np.abs(np.fft.rfft(noise[:, k] - np.mean(noise[:, k]))) ** 2
        c["noise_dbfs"] = round(10 * float(np.log10(2 * np.sum(P[band]) / len(noise) ** 2 + 1e-30)), 1)
        c["ladder"] = []
        for s, a in zip(steps, tones):
            seg = y[a + int(0.25 * rate): a + tn - int(0.03 * rate), k]
            t = tone_of(seg, rate)
            c["ladder"].append({"sent_db": s, "gain_db": round(t["level"] + 3.01 - s, 2), "h2_db": t["h"][0], "h3_db": t["h"][1],
                                "thd_pct": round(t["thd"], 4), "thdn_pct": round(t["thdn"], 4)})
        res["channels"].append(c)
    if ch == 2:
        a, b = res["channels"]
        res["balance_db"] = round(a["gain_db"] - b["gain_db"], 2)
        res["balance_by_level_db"] = [round(u["gain_db"] - v["gain_db"], 2) for u, v in zip(a["ladder"], b["ladder"])]
    hz, hum = hum_of(noise, rate)
    res.update(hum_hz=hz, hum_dbfs=round(hum, 1) if hz else None, drift_ppm=m["drift_ppm"], latency_ms=m.get("latency_ms"),
               polarity_turned=m["polarity_turned"], crossed=m["swapped"],
               limits=["dBFS is what the computer sends, not volts: the knobs of the interface are in it",
                       "one tone at 1 kHz, held 0.7 s: a slow compressor has not settled, its true ratio and times are not read from it",
                       "at the lowest levels the noise itself is read as harmonics",
                       "the interface's own noise and distortion are in every number"])
    if folder:
        folder = Path(folder)
        folder.mkdir(parents=True, exist_ok=True)
        res["id"] = time.strftime("passport-%Y%m%d-%H%M%S")
        picture(res, folder / (res["id"] + ".png"))
        (folder / (res["id"] + ".json")).write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    return res


def picture(r, path):
    """The passport drawn: the response, the harmonics by level, the gain by level, the balance; one axis a panel."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ink, dim, line, paper = "#efefef", "#9c9c9c", "#383838", "#191919"
    side = [("L", "#338ced"), ("R", "#e76624")] if len(r["channels"]) == 2 else [("", "#338ced")]
    plt.rcParams.update({"font.size": 11, "font.family": "DejaVu Sans", "text.color": ink, "axes.labelcolor": dim, "xtick.color": dim, "ytick.color": dim})
    fig, axs = plt.subplots(2, 2, figsize=(14, 8.6), dpi=120, facecolor=paper)
    for ax in axs.flat:
        ax.set_facecolor(paper)
        ax.grid(True, color=line, linewidth=0.7)
        ax.tick_params(length=0)
        for s in ax.spines.values():
            s.set_visible(False)
    title = lambda ax, t: ax.set_title(t, loc="left", fontsize=12.5, color=ink, pad=10)   # noqa: E731
    a = axs[0, 0]
    title(a, "Response against 1 kHz, dB")
    for c, (nm, col) in zip(r["channels"], side):
        a.semilogx(r["hz"], c["response_db"], color=col, linewidth=2, label=nm or "the channel")
    lo = min(min(c["response_db"]) for c in r["channels"])
    hi = max(max(c["response_db"]) for c in r["channels"])
    a.set_ylim(min(-3, np.floor(lo) - 0.5), max(3, np.ceil(hi) + 0.5))
    a.set_xticks([20, 50, 100, 200, 500, 1000, 2000, 5000, 10000, 20000], ["20", "50", "100", "200", "500", "1k", "2k", "5k", "10k", "20k"])
    a.minorticks_off()
    a.set_xlim(20, 20000)
    a.set_xlabel("Hz")
    b = axs[0, 1]
    title(b, "Harmonics of 1 kHz by the level sent, dB against the tone")
    sent = [q["sent_db"] for q in r["channels"][0]["ladder"]]
    for c, (nm, col) in zip(r["channels"], side):
        for key, dash, h in (("h2_db", "-", "2nd"), ("h3_db", (0, (4, 2)), "3rd")):
            b.plot(sent, [q[key] for q in c["ladder"]], color=col, linewidth=2, linestyle=dash, marker="o", markersize=6, markeredgecolor=paper,
                   label=(nm + " " + h).strip())
    c_ = axs[1, 0]
    title(c_, "Gain by the level sent, dB")
    for c, (nm, col) in zip(r["channels"], side):
        c_.plot(sent, [q["gain_db"] for q in c["ladder"]], color=col, linewidth=2, marker="o", markersize=6, markeredgecolor=paper, label=nm or "the channel")
    lo = min(q["gain_db"] for c in r["channels"] for q in c["ladder"])
    hi = max(q["gain_db"] for c in r["channels"] for q in c["ladder"])
    if hi - lo < 4:
        c_.set_ylim((hi + lo) / 2 - 2, (hi + lo) / 2 + 2)
    d = axs[1, 1]
    if "balance_by_level_db" in r:
        title(d, "Left over right by the level sent, dB")
        d.axhline(0, color=dim, linewidth=1)
        d.plot(sent, r["balance_by_level_db"], color="#00a888", linewidth=2, marker="o", markersize=6, markeredgecolor=paper)
        w = max(1.0, 1.25 * max(abs(v) for v in r["balance_by_level_db"]))
        d.set_ylim(-w, w)
    else:
        title(d, "Distortion and noise of 1 kHz, %")
        d.plot(sent, [q["thdn_pct"] for q in r["channels"][0]["ladder"]], color="#00a888", linewidth=2, marker="o", markersize=6, markeredgecolor=paper)
    for ax in (b, c_, d):
        ax.set_xlabel("sent, dBFS")
        ax.set_xticks(sent)
    for ax in (a, b, c_):
        if len(ax.get_lines()) > 1:
            ax.legend(frameon=False, loc="best", ncols=2, labelcolor=ink, fontsize=10)
    noise = " / ".join("{0:.0f}".format(c["noise_dbfs"]) for c in r["channels"])
    head = (r["gear"] + " · " if r["gear"] else "") + "gain " + " / ".join("{0:+.1f}".format(c["gain_db"]) for c in r["channels"]) + f" dB · noise {noise} dBFS"
    if r.get("hum_hz"):
        head += " · hum {0:.0f} Hz at {1:.0f} dBFS".format(r["hum_hz"], r["hum_dbfs"])
    fig.text(0.045, 0.965, head.replace("-", "\u2212") if not r["gear"] else r["gear"] + head[len(r["gear"]):].replace("-", "\u2212"), fontsize=15, color=ink, va="center")
    fig.text(0.045, 0.932, f"{r['at']} · {r['rate']} Hz · sweep {r['sweep_db']:g} dBFS, tones to {r['top_db']:g} dBFS · the interface is in every number".replace(" -", " \u2212"),
             fontsize=10.5, color=dim, va="center")
    fig.subplots_adjust(left=0.045, right=0.985, top=0.865, bottom=0.07, hspace=0.36, wspace=0.1)
    fig.savefig(str(path), facecolor=paper)
    plt.close(fig)


def main(argv):
    io.stop_with_us()
    op, p = argv[1], json.loads(Path(argv[2]).read_text(encoding="utf-8"))
    try:
        if op == "find":
            r = find(p, float(p.get("top", -24)))
            route_keep(loop_key(p), r)
        elif op == "passport":
            r = passport(p, float(p.get("top", -18)), user_dir() / "analog", name=p.get("gear", ""))
        else:
            raise SystemExit("find or passport")
    except GateError as e:
        print(json.dumps({"error": str(e), "code": e.code, "facts": e.facts}, ensure_ascii=False))
        return 1
    print(json.dumps(r, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
