"""HERESY 3518 · a loop that is not there: outboard gear in numbers, for the analog gateway's tests and for a try with nothing plugged in. No sound
card is opened here, nothing is heard. What it is made of is one dict (RUACH_ANALOG_SIM, JSON), every part of it off unless said:

  lag_ms       how late the return starts in the recording (the two programs start apart, the converters take their time)
  gain_db      [ch 1, ch 2] the gear's gain            invert       [2] the channels that come back upside down
  swap         true: 1 comes back on 2, 2 on 1         leak_db      each channel heard on the other, at this level
  loose        [2, −25] channel 2's cable is out: its input hears the other side alone, at that level
  dead         [2] the channels that never come back   dead_from_s  … from this second of the send on
  noise_db     the floor, dBFS RMS                     hum_db, hum_hz   the mains and its harmonics, dBFS
  part         the lag's part of a sample, 0…1: converters and their filters give no whole number
  ppm          the input's clock against the output's  drop_at_s, drop_ms   samples lost there; cut_s: the recording's end missing
  comp         {thr_db, ratio, release_s}: a slow compressor, a channel at a time
  h2, h3       a curve's second and third order        wet          true: an effect alone comes back (a decaying tail, nothing dry)
  busy         "in" or "out": that side refuses        zeros        true: an input that gives nothing but zeros (no permission)
"""
import json
import os

import numpy as np


def spec():
    """The loop asked for by the environment, or None: without it no «sim:» device exists."""
    raw = os.environ.get("RUACH_ANALOG_SIM")
    if not raw:
        return None
    try:
        d = json.loads(raw)
        return d if isinstance(d, dict) else {}
    except ValueError:
        return {}


def lin(v):
    return 10 ** (float(v) / 20)


class Gear:
    """The gear itself, block by block: x (n, 2) in, (n, 2) out, its state kept between blocks (the live insert's model too)."""

    def __init__(self, s, rate):
        self.s, self.rate, self.env, self.red = s, rate, np.zeros(2), np.zeros(2)
        self.at = 0
        self.ir = None
        if s.get("wet"):
            rng = np.random.default_rng(3518)
            n = int(1.2 * rate)
            self.ir = rng.standard_normal(n) * np.exp(-np.arange(n) / (0.25 * rate))
            self.ir[: int(0.012 * rate)] = 0
            self.ir /= np.sqrt(np.sum(self.ir ** 2))
            self.tail = np.zeros((0, 2))

    def _comp(self, x):
        c = self.s.get("comp")
        if not c:
            return x
        out, h = np.empty_like(x), max(1, int(0.005 * self.rate))
        rel = np.exp(-0.005 / float(c.get("release_s", 0.3)))
        for i in range(0, len(x), h):
            b = x[i:i + h]
            for k in range(x.shape[1]):
                lv = 20 * np.log10(np.sqrt(np.mean(b[:, k] ** 2)) + 1e-12)
                want = max(0.0, lv - float(c.get("thr_db", -30))) * (1 - 1 / float(c.get("ratio", 3)))
                now = want + (self.red[k] - want) * (0.5 if want > self.red[k] else rel)
                out[i:i + h, k] = b[:, k] * 10 ** (-np.linspace(self.red[k], now, len(b)) / 20)
                self.red[k] = now
        return out

    def run(self, x):
        s, y = self.s, np.array(x, dtype=np.float64)
        if y.shape[1] == 1:
            y = np.hstack([y, np.zeros_like(y)])
        y = self._comp(y)
        if s.get("h2") or s.get("h3"):
            y = y + float(s.get("h2") or 0) * y ** 2 + float(s.get("h3") or 0) * y ** 3
        if self.ir is not None:
            from scipy.signal import fftconvolve
            full = np.stack([fftconvolve(y[:, k], self.ir) for k in range(2)], axis=1)
            n = max(len(full), len(self.tail))
            acc = np.zeros((n, 2))
            acc[: len(full)] += full
            acc[: len(self.tail)] += self.tail
            y, self.tail = acc[: len(x)], acc[len(x):]
        g = s.get("gain_db", [0.0, 0.0])
        y = y * np.array([lin(g[0]), lin(g[1])])
        for k in s.get("invert") or []:
            y[:, k - 1] *= -1
        if s.get("leak_db") is not None:
            y = y + y[:, ::-1] * lin(s["leak_db"])
        if s.get("loose"):
            k, v = s["loose"]
            y[:, k - 1] = y[:, 2 - k] * lin(v)
        t = (self.at + np.arange(len(y))) / self.rate
        for k in s.get("dead") or []:
            y[t >= float(s.get("dead_from_s") or 0), k - 1] = 0.0
        self.at += len(y)
        return y[:, ::-1].copy() if s.get("swap") else y


def floor(s, n, rate, rng, at=0):
    """What the input hears with nothing sent: its noise, and the mains."""
    y = lin(s.get("noise_db", -97)) * rng.standard_normal((n, 2))
    if s.get("hum_db") is not None:
        t, hz = (at + np.arange(n)) / rate, float(s.get("hum_hz", 50))
        h = sum(np.sin(2 * np.pi * hz * k * t + k) / k for k in (1, 2, 3, 5))
        y += (lin(s["hum_db"]) * h / 0.86)[:, None]
    return y


def record(sent, rate, s, seed=3518):
    """The whole recording of a send, as the input would have it: (m, 2), clipped at full scale."""
    rng = np.random.default_rng(seed)
    lag = int(round(float(s.get("lag_ms", 812.0)) * rate / 1000))
    wet = Gear(s, rate).run(np.vstack([sent, np.zeros((int(1.5 * rate), sent.shape[1]))]))
    if s.get("ppm"):
        n = int(len(wet) / (1 + float(s["ppm"]) * 1e-6))
        pos = np.arange(n) * (1 + float(s["ppm"]) * 1e-6)
        from analog_io import sinc_read
        wet = sinc_read(wet, pos)
    if s.get("part"):
        from analog_io import sinc_read
        wet = sinc_read(wet, np.arange(len(wet)) - float(s["part"]))
    back = np.vstack([np.zeros((lag, 2)), wet, np.zeros((int(0.5 * rate), 2))])
    if s.get("drop_ms"):
        a = lag + int(float(s.get("drop_at_s", 1)) * rate)
        back = np.vstack([back[:a], back[a + int(float(s["drop_ms"]) * rate / 1000):]])
    back += floor(s, len(back), rate, rng)
    if s.get("cut_s"):
        back = back[: max(1, lag + len(sent) - int(float(s["cut_s"]) * rate))]
    if s.get("zeros"):
        back[:] = 0.0
    return np.clip(back, -1.0, 1.0 - 2 ** -23)

