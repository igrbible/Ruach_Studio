"""HERESY 3518 · the Analog Gateway: a take or a file of its tree out of the sound card, through real gear, and back, in real time (HERESY 1530, 1560,
1574, 2002 and 2628 made it for one studio). The devices are Audio I/O's; the pass, its measures and its guard are lab/analog_gate.py's. Left and
right, or the middle and the side; the send's level by itself, never over the step's ceiling; the return as loud as it came, as it came back, or
each channel by its own; part of the gear against part of the source. A pass with a flaw is not written unless the step says so.
    analog.py AUDIO OUTDIR PARAMS.json"""
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))
import analog_gate as ag  # noqa: E402

ag.SAY.update({
    "name": "analog gateway, send {send:g} dB{how}",
    "name_back": ", as it came back",
    "name_channels": ", by channels",
    "name_bypassed": "the source, the gear bypassed",
    "line": "the gear: gain {a} {left:+.2f}, {b} {right:+.2f} dB, noise {noise} dBFS; send {send:g} dB ({how})",
    "line_ms": "mid and side, the side {lift:+.1f} dB for the trip",
    "line_mix": "{mix:.0f} % of the gear",
    "line_channels": "by channels: {a} {left:+.2f}, {b} {right:+.2f} dB",
    "line_link": "the two passes linked, up to {db:.1f} dB",
})


def number(p, key, default, lo, hi):
    try:
        return max(lo, min(hi, float(p.get(key, default))))
    except (TypeError, ValueError):
        return default


def make(x, sr, p):
    """The pass and all that is done to it: (y, its measure, the line that says it, the name). The step's whole work without its files."""
    kind, n = ag.gateway(p)["kind"], len(x)
    if not n or not np.isfinite(np.sum(x)):
        raise ag.GateError("not_sound")
    ag.time_for(n / sr, 2 if kind == "mono" else 1)
    ms = p.get("scheme") == "ms" and kind != "send"
    lift, xs = 0.0, x
    if ms:                                              # HERESY 1560: the middle on channel 1, the side on 2, the side toward the middle's level for the trip
        mid, side = (x[:, 0] + x[:, 1]) / 2, (x[:, 0] - x[:, 1]) / 2
        if str(p.get("side", "auto")) == "auto":
            lift = max(0.0, min(18.0, ag.db(ag.rms(mid)) - ag.db(ag.rms(side)) - 3.0)) if ag.rms(side) > 1e-6 else 0.0
        else:
            lift = number(p, "side", 0.0, 0.0, 18.0)
        xs = np.stack([mid, side * 10 ** (lift / 20)], axis=1)
    peaks = [ag.db(float(np.max(np.abs(xs[:, k])))) for k in range(2)]
    top = ag.ceiling(p, peaks)
    send = min(top, number(p, "send", -12.0, -60.0, 0.0))
    how, tried, by_itself = ag.words("send_set"), None, ag.on(p.get("auto_send", True))
    key = ag.loop_key(p)
    if by_itself:                                       # HERESY 1560, 2628
        send, how = ag.auto_send(peaks, ag.gain_known(key), send, top)
        if str(p.get("send_by", "peaks")) == "lufs":
            try:
                send, how, tried = ag.send_by_loudness(xs, sr, p, send)
            except ag.GateError as e:
                if str(p.get("flaw")) != "dry" or e.code == "stopped":
                    raise                               # else the pass itself says what is wrong, and the source goes on
    y, m, done = ag.passed(xs, sr, p, send)
    if done == "dry":
        m["bypassed"] = ag.why(m)
        return x, m, ag.words("bypassed", why=ag.why(m)), ag.words("name_bypassed")
    if by_itself:
        m["kept"] = ag.loop_keep(key, m)
    level = p.get("level", "came")
    level = level if level in ("came", "back", "channels") else "came"
    bal = ag.balance(p) if level != "channels" else None
    y = ag.balanced(y, bal)
    a, b = ("M", "S") if ms else ("L", "R")
    line, chg = [], None
    if kind == "mono" and not ms and ag.on(p.get("relink", True)):   # one box pressed the two sides one after the other: linked after
        k = 10 ** (send / 20)
        left, right, moved = ag.relink(xs[:, 0] * k, xs[:, 1] * k, y[:, 0], y[:, 1], sr)
        y, m["relink"] = np.stack([left, right], axis=1), moved
        line.append(ag.words("line_link", db=-moved["added_most_db"]))
    if level == "channels":                             # HERESY 1574: each channel back to the level it went out at, by one gain
        s = xs * 10 ** (send / 20)
        chg = ag.channel_gains([("1", s[:, 0], y[:n, 0]), ("2", s[:, 1], y[:n, 1])], sr)
        y = y * np.array([10 ** (chg["1"] / 20), 10 ** (chg["2"] / 20)])
        line.append(ag.words("line_channels", a=a, left=chg["1"], b=b, right=chg["2"]))
    if ms:
        mid, side = y[:, 0], y[:, 1] * 10 ** (-lift / 20)
        y = np.stack([mid + side, mid - side], axis=1)
        line.insert(0, ag.words("line_ms", lift=lift))
    lufs_in, lufs_back, mix = ag.lufs(x, sr), ag.lufs(y, sr), number(p, "mix", 100.0, 0.0, 100.0) / 100
    if mix < 1:                                         # the source beside the gear, both at one loudness
        y = y if kind == "send" else ag.in_phase(y, x, sr)
        dry = np.vstack([x, np.zeros((len(y) - n, 2))]) if len(y) > n else x[:len(y)]
        y = dry * (1 - mix) + y * 10 ** ((lufs_in - lufs_back) / 20) * mix
        line.append(ag.words("line_mix", mix=mix * 100))
        if level == "back":
            y, _g = ag.held(y, sr, lufs_back)
    if level != "back":
        y, _g = ag.held(y, sr, lufs_in)
    m.update(scheme="ms" if ms else "lr", side_lift_db=round(lift, 2), send_how=how, mix=mix, level=level, channel_gain_db=chg, balance_db=bal,
             lufs_in=round(lufs_in, 2), lufs_out=round(ag.lufs(y, sr), 2), tp_out=round(ag.true_peak(y, sr), 2))
    if tried is not None:
        m["send_trials"] = tried
    g, noise = m["gain_db"], [v for v in m["noise_dbfs"] if v is not None]
    line.insert(1 if ms else 0, ag.words("line", a=a, left=g[0] or 0, b=b, right=g[1] or 0, noise="{0:.0f}".format(max(noise)) if noise else "?", send=round(send, 1), how=how))
    line += (ag.under(m["lufs_in"], m["lufs_out"]) if level != "back" else []) + ag.notes(m) + ([ag.balance_said(bal)] if bal else [])
    if done == "mark":
        line.insert(0, ag.words("flawed", why=ag.why(m)))
    name = ag.words("name", send=round(send, 1), how={"back": ag.words("name_back"), "channels": ag.words("name_channels")}.get(level, "")) + (", M/S" if ms else "")
    return y, m, " · ".join(line), (ag.words("flawed", why=name) if done == "mark" and str(p.get("flaw")) != "say" else name)


def main(argv, base=None):
    """base: what a plugin that calls this step sets under its own settings (its own ceiling, its own word on a flaw)."""
    t0 = time.time()
    ag.io.stop_with_us()
    audio, outdir = Path(argv[1]), Path(argv[2])
    p = dict(base or {}, **json.loads(Path(argv[3]).read_text(encoding="utf-8")))
    x, sr = ag.read(audio)
    try:
        y, m, line, name = make(x, sr, p)
    except ag.GateError as e:
        raise SystemExit(str(e))
    ag.write(outdir / "analog.flac", y, sr)
    print(json.dumps({"files": [{"name": name, "file": "analog.flac", "seconds": round(len(y) / sr, 2)}], "measure": m, "summary": line,
                      "took": round(time.time() - t0, 1)}, ensure_ascii=False, default=float))


if __name__ == "__main__":
    main(sys.argv)
