#!/usr/bin/env python3
"""HERESY 3536 (GitHub issue #41: white noise measured on a Mac, and nobody of ours had heard a Mac sing): CI sings one very short song through the
packaged Studio, its own launcher/start.py, its lab and its /api/v1, and measures the WAV against a floor that tells music from white noise.

    ci-sing.py fetch STUDIO [--quant Q5_K_M,Q8_0]        m-a-p's backbone at these quants (Q5_K_M alone by default, the smallest) and the Standard decoder
                                                         from Hugging Face, each by its revision, its size and its SHA-256, into the Studio's own places
    ci-sing.py sing STUDIO --device auto|CPU --out DIR   the lab and the engine up, one song, its WAV, song.json and every log into DIR, measured
                           [--quant Q8_0]                the backbone it is sung on (Q5_K_M). Q8_0 is what a Mac gets, and its matrices go through ggml's
                                                         llamafile kernels, which issue #41 suspects; Q5_K_M's never do
    ci-sing.py measure FILE|FOLDER...                    the measure alone (a folder: its audio.wav, .flac or .mp3)
    ci-sing.py selftest                                  the floor itself: chords, a beat and speech-like tones pass; white, pink and hissing noise, silence,
                                                         a clipped mix, a 24-bit file read as 16-bit and sound that is another one every 40 ms do not

--device auto leaves the choice to the engine (Metal on a Mac, the processor where there is no card); anything else is GGML_BACKEND's name.
--expect MTL holds the engine to it: when its log names another device, the song is measured all the same and the exit is 3.
A Metal device without matrix kernels (Apple's paravirtual GPU, a Mac virtual machine's) is another device too: the engine says it and sings on the processor.
Exit 0 music, 1 not music or no song, 2 the arguments, 3 sung on another device than expected. numpy and soundfile, else the standard library.

The measures, of the file as its header says it (channels, rate, bits):
  rms_db       its loudness over the whole, dBFS;  peak_db: its highest sample
  flatness     the spectrum's flatness over the song (the geometric mean of its power over the arithmetic, 50 Hz to 20 kHz): white noise 1, a song 0.0…
  grain        the same inside each third of an octave, in each 85 ms, its lowest tenth: any noise, whatever its colour, 0.5 and more; notes and voices lower
  hold         how much of the sound's shape, a sixth of an octave by a sixth, is still there 0.2 s later: a note held 0.3 to 0.9, any noise 0. It alone
               tells the acoustic half's failure: its latents left noise, the decoder makes of them a sound no other measure here refuses (0.02 to 0.04).
               Held to its floor for this tool's own song only: speech and fast drums may read under it too
  above8k      the share of the energy above 8 kHz, %;  silent: the share of 0.1 s pieces under -60 dBFS, %;  clipped: samples at full scale, %
"""
import hashlib
import json
import os
import shutil
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

REPO, REV = "goldhub/Ruach_Studio_Models_v2", "5323010d588a09d917b689e681f5aad424a79673"          # heresy/hf-revisions.txt's pin
FILES = [("models/YuE2-3B-Q5_K_M.gguf", "models/engine/yue2/YuE2-3B-Q5_K_M.gguf", 2622936832, "cd3efd250b734a229172800f08f33a893ad1f66b521666e176cdae4a0729b281"),   # paths: repo
         ("models/YuE2-3B-Q8_0.gguf", "models/engine/yue2/YuE2-3B-Q8_0.gguf", 3810232064, "41121ce97786d7795a325bcf123ca196956c03bb252c9e75384cfc1f2fc19e6b"),         # paths: repo
         ("models/YuE2-Vae-F32.gguf", "models/engine/vae/YuE2-Vae-F32.gguf", 530497344, "93e49dfb1970e89ad64cacb17cf13b5d05f6bb30ef7ed3adae3050bcb728638a")]         # paths: repo
# the floor: name, the least, the most, what it says when broken
FLOOR = [("rms_db", -45.0, -3.0, "its loudness is no song's"), ("flatness", None, 0.20, "its spectrum is as flat as white noise"),
         ("grain", None, 0.47, "no notes in it: noise inside every third of an octave"), ("above8k", None, 25.0, "too much of its energy lies above 8 kHz"),
         ("silent", None, 60.0, "most of it is silent"), ("clipped", None, 1.0, "it is clipped")]
HOLD = 0.08       # the song's own floor (sing): 336 stretches of 168 folk songs with a guitar read 0.046 and up, all but two over 0.12; noise latents 0.04 and less
SONG = {"title": "CI sings", "style": "English, warm indie folk rock, low male voice, acoustic guitar and brushed drums, 84 BPM", "mode": "direct",
        "lyrics": "[verse]\nHarbour lights are burning low\nRope and salt and morning glow\n[chorus]\nHold the line and bring her home\nEvery wave a stepping stone",   # issue #41's words
        "duration": 8, "min_seconds": 8, "music_seed": 41, "sound_seed": 41, "steps": 16, "solver": "multistep"}


def say(*a):
    print(*a, flush=True)


# ── the measure ───────────────────────────────────────────────────────────────
def measure(y, rate):
    """y: samples x channels (or samples), full scale 1.0"""
    import numpy as np
    y = np.asarray(y, np.float64)
    y = y[:, None] if y.ndim == 1 else y
    if not len(y) or not np.isfinite(y).all():
        return {"seconds": round(len(y) / rate, 2), "broken": "no samples, or samples that are not numbers"}
    db = lambda p: round(float(10 * np.log10(p + 1e-20)), 1)   # noqa: E731
    out = {"seconds": round(len(y) / rate, 2), "rms_db": db((y ** 2).mean()), "peak_db": db((y ** 2).max()), "clipped": round(100 * float((np.abs(y) >= 0.9999).mean()), 3)}
    m, piece = y.mean(1), rate // 10
    if len(m) < 4096 * 4:
        return dict(out, broken="shorter than half a second")
    p = (m[:len(m) // piece * piece].reshape(-1, piece) ** 2).mean(1)
    out["silent"] = round(100 * float((p < 1e-6).mean()), 1)
    n = 4096
    fr = np.lib.stride_tricks.sliding_window_view(m, n)[::n // 2]
    P = np.abs(np.fft.rfft(fr * np.hanning(n), axis=1)) ** 2 + 1e-20
    f = np.fft.rfftfreq(n, 1 / rate)
    top = min(20000.0, rate / 2 * 0.95)
    whole, band = P.mean(0), (f >= 50) & (f <= top)
    out["flatness"] = round(float(np.exp(np.log(whole[band]).mean()) / whole[band].mean()), 4)
    out["above8k"] = round(100 * float(whole[f > 8000].sum() / whole.sum()), 2)
    loud = P[P.sum(1) > P.sum(1).max() * 1e-5]                        # 50 dB under the loudest piece: a pause has no grain to read
    g, lo = [], 400.0
    while lo * 2 ** (1 / 3) <= min(8000.0, top):                      # a third of an octave from 400 Hz: 9 bins and more
        b = (f >= lo) & (f < lo * 2 ** (1 / 3))
        e = loud[:, b]
        g.append(np.stack([np.exp(np.log(e).mean(1)) / e.mean(1), e.sum(1)]))
        lo *= 2 ** (1 / 3)
    G = np.stack(g)                                                    # bands x (flatness, energy) x pieces; the three loudest bands of a piece are read
    k = np.argsort(-G[:, 1], axis=0)[:3]
    out["hold"] = hold(m, rate)
    out["grain"] = round(float(np.percentile(np.take_along_axis(G[:, 0], k, axis=0).mean(0), 10)), 3)
    return out


def hold(m, rate, later=0.2, step=0.02):
    """The sound's shape against itself 0.2 s later: the correlation of its levels in sixths of an octave, 100 Hz to 8 kHz, each less the song's own mean."""
    import numpy as np
    n = 4096
    P = np.abs(np.fft.rfft(np.lib.stride_tricks.sliding_window_view(m, n)[::int(rate * step)] * np.hanning(n), axis=1)) ** 2
    f, B, lo = np.fft.rfftfreq(n, 1 / rate), [], 100.0
    while lo < min(8000.0, rate / 2 * 0.9):
        b = (f >= lo) & (f < lo * 2 ** (1 / 6))
        if b.any():
            B.append(P[:, b].mean(1))
        lo *= 2 ** (1 / 6)
    B = np.stack(B, 1)
    loud, k = B.sum(1) > B.sum(1).max() * 1e-4, int(round(later / step))
    if not B.max() > 0 or len(B) <= k or not (loud[:-k] & loud[k:]).any():
        return 0.0
    L = 10 * np.log10(B + B.max() * 1e-6)
    L = L - L[loud].mean(0)
    L -= L.mean(1, keepdims=True)
    w = loud[:-k] & loud[k:]
    a, b = L[:-k][w], L[k:][w]
    return round(float((a * b).sum() / np.sqrt((a * a).sum() * (b * b).sum() + 1e-20)), 3)


def holds(r):
    return [] if r.get("broken") or r["hold"] >= HOLD else [f"nothing in it lasts: another sound every moment, as noise in the latents decodes to (hold {r['hold']}, at least {HOLD})"]


def verdict(r):
    if r.get("broken"):
        return [r["broken"]]
    return [f"{words} ({k} {r[k]}, {'at most ' + str(hi) if hi is not None and r[k] > hi else 'at least ' + str(lo)})"
            for k, lo, hi, words in FLOOR if (lo is not None and r[k] < lo) or (hi is not None and r[k] > hi)]


def the_audio(p):
    p = Path(p)
    if p.is_dir():
        p = next((p / n for n in ("audio.wav", "audio.flac", "audio.mp3") if (p / n).is_file()), p / "audio.wav")
    return p


def measure_file(p):
    import soundfile as sf
    p = the_audio(p)
    i = sf.info(str(p))
    y, rate = sf.read(str(p), always_2d=True)
    return dict({"file": p.name, "bits": i.subtype, "rate": rate, "channels": i.channels}, **measure(y, rate))


def line(r):
    return " · ".join(f"{k} {v}" for k, v in r.items())


def selftest():
    import io
    import numpy as np
    import soundfile as sf
    rate, rng = 48000, np.random.default_rng(41)
    t = np.arange(rate * 6) / rate
    white = rng.standard_normal(len(t))
    F = np.fft.rfft(white)
    fr = np.maximum(np.fft.rfftfreq(len(t), 1 / rate), 20)
    pink, hiss = np.fft.irfft(F / np.sqrt(fr)), np.fft.irfft(F * np.minimum(1, fr / 6000))
    three = [sum(np.sin(2 * np.pi * h * f0 * t) / h for f0 in c for h in range(1, 9)) for c in ((110, 164.8, 220, 277.2), (146.8, 220, 293.7, 370), (164.8, 246.9, 329.6, 415.3))]
    chord = np.choose((t / 0.75).astype(int) % 3, three)               # three chords, another every 0.75 s
    voice = sum(np.sin(2 * np.pi * h * (180 * t + 0.15 * np.sin(2 * np.pi * 5 * t))) / h for h in range(1, 20))
    beat = np.exp(-((t * 2) % 1) * 18) * white
    fast, at = np.zeros(len(t)), 0                                     # another handful of tones every 40 ms, as latents left noise decode to
    while at < len(t):
        k = slice(at, at + rate // 25)
        fast[k] = sum(a * np.sin(2 * np.pi * f * t[k]) for f, a in zip(80 * 2 ** rng.uniform(0, 6, 12), rng.uniform(0.1, 1, 12)))
        at += rate // 25
    set_ = lambda x, db: x / np.sqrt((x ** 2).mean()) * 10 ** (db / 20)   # noqa: E731
    song = set_(chord, -20) + set_(voice, -18) + set_(beat, -26)
    b = io.BytesIO()
    sf.write(b, np.stack([song, song], 1), rate, "PCM_24", format="WAV")
    misread = np.frombuffer(b.getvalue()[44:44 + (len(b.getvalue()) - 44) // 2 * 2], "<i2").reshape(-1, 2) / 32768.0     # issue #41's own numbers
    bad = 0
    for name, y, good in (("a song of tones and a beat", song, True), ("chords alone", set_(chord, -20), True), ("a voice alone", set_(voice, -22), True),
                          ("white noise", set_(white, -9), False), ("quiet white noise", set_(white, -30), False), ("pink noise", set_(pink, -18), False), ("hiss", set_(hiss, -18), False),
                          ("silence", white * 1e-7, False), ("a clipped mix", np.clip(song * 40, -1, 1), False), ("a 24-bit file read as 16-bit", misread, False),
                          ("another sound every 40 ms", set_(fast, -18), False)):
        r = measure(y, rate)
        v = verdict(r) + holds(r)
        ok = (not v) == good
        bad += not ok
        say(("ok   " if ok else "FAIL ") + f"{name}: {line(r)}" + (" → " + "; ".join(v) if v else " → music"))
    return 1 if bad else 0


# ── the models ────────────────────────────────────────────────────────────────
def fetch(root, quants=("Q5_K_M",)):
    for src, dst, size, sha in FILES:
        if "3B" in src and not any(src.endswith(f"-{q}.gguf") for q in quants):
            continue
        d = Path(root) / dst
        if d.is_file() and d.stat().st_size == size:
            say(f"here      {dst}")
            continue
        d.parent.mkdir(parents=True, exist_ok=True)
        why = ""
        for n in range(4):
            t0, h, got = time.time(), hashlib.sha256(), 0
            try:
                req = urllib.request.Request(f"https://huggingface.co/{REPO}/resolve/{REV}/{src}", headers={"User-Agent": "RuachStudio-ci"})
                with urllib.request.urlopen(req, timeout=120) as r, open(str(d) + ".part", "wb") as f:
                    for b in iter(lambda: r.read(1 << 22), b""):
                        f.write(b)
                        h.update(b)
                        got += len(b)
                if got == size and h.hexdigest() == sha:
                    os.replace(str(d) + ".part", d)
                    say(f"fetched   {dst}  {size / 1e9:.2f} GB in {time.time() - t0:.0f} s, SHA-256 as pinned")
                    break
                why = f"{got} bytes, SHA-256 {h.hexdigest()[:16]}…, not the pinned {size} and {sha[:16]}…"
            except (OSError, urllib.error.URLError) as e:
                why = f"{type(e).__name__}: {e}"
            say(f"  try {n + 1}: {why}")
            time.sleep(10 * (n + 1))
        else:
            say(f"{src} did not come: {why}")
            return 1
    return 0


# ── the song ──────────────────────────────────────────────────────────────────
def ask(url, body=None, timeout=30):
    data = None if body is None else json.dumps(body).encode()
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data, {"Content-Type": "application/json"}), timeout=timeout) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        t = e.read().decode("utf-8", "replace")
        try:
            return e.code, json.loads(t)
        except ValueError:
            return e.code, {"error": t[:400]}
    except (OSError, ValueError) as e:
        return 0, {"error": f"{type(e).__name__}: {e}"}


def stop(p):
    if p.poll() is not None:
        return
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/PID", str(p.pid), "/T", "/F"], capture_output=True, timeout=60)
        else:
            os.killpg(p.pid, signal.SIGTERM)
        p.wait(30)
    except (OSError, subprocess.SubprocessError):
        p.kill()


def sing(root, device, out, port, lab_port, minutes, expect, quant="Q5_K_M"):
    import re
    root, out = Path(root).resolve(), Path(out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, PYTHONUTF8="1", PYTHONUNBUFFERED="1", YUE2CPP_PORT=str(port), LAB_PORT=str(lab_port), YUE2CPP_QUANT=quant)
    if device != "auto":
        env["GGML_BACKEND"] = device
    own = {} if os.name == "nt" else {"start_new_session": True}
    logs = {k: open(out / f"{k}.log", "wb") for k in ("lab", "engine")}
    lab, eng = f"http://127.0.0.1:{lab_port}", f"http://127.0.0.1:{port}"
    for u in (lab, eng):
        if ask(u + "/health", timeout=3)[0]:
            say(f"{u} is another's: not touched")
            return 2
    procs, rep, t0 = [], {"device_asked": device, "backbone": quant, "song": SONG}, time.time()
    code = 1
    try:
        procs.append(subprocess.Popen([sys.executable, str(root / "lab" / "lab.py")], cwd=str(root), env=env, stdout=logs["lab"], stderr=subprocess.STDOUT, **own))
        procs.append(subprocess.Popen([sys.executable, str(root / "launcher" / "start.py")], cwd=str(root), env=env, stdout=logs["engine"], stderr=subprocess.STDOUT, **own))
        while not (ask(lab + "/health")[0] == 200 and ask(eng + "/health")[0] == 200):
            if any(p.poll() is not None for p in procs) or time.time() - t0 > 300:
                raise RuntimeError("the lab and the engine did not both come up")
            time.sleep(2)
        rep["up_s"] = round(time.time() - t0, 1)
        say(f"the lab and the engine answer after {rep['up_s']} s")
        c, r = ask(eng + "/api/v1/songs", SONG, 120)
        if c not in (200, 202) or not r.get("job"):
            raise RuntimeError(f"POST /api/v1/songs: {c} {r}")
        t1, last, st = time.time(), "", {}
        while st.get("status") not in ("done", "failed", "error", "cancelled"):
            if any(p.poll() is not None for p in procs):
                raise RuntimeError("the engine or the lab ended while the song was being sung")
            if time.time() - t1 > minutes * 60:
                raise RuntimeError(f"not done within {minutes} min: {st}")
            time.sleep(3)
            c, a = ask(eng + f"/api/v1/jobs/{r['job']}")
            st = a if c == 200 else st
            now = f"{st.get('status')} {st.get('stage') or ''}"
            if now != last:
                say(f"{time.time() - t1:6.0f} s  {now}")
                last = now
        rep.update(sung_s=round(time.time() - t1, 1), status=st.get("status"), error=st.get("error"))
        if st.get("status") != "done" or not st.get("takes"):
            raise RuntimeError(f"no song: {st}")
        src = the_audio(root / "outputs" / st["takes"][0])
        shutil.copyfile(src, out / ("ci-sings" + src.suffix))
        rep["measured"] = measure_file(src)
        rep["broken"] = verdict(rep["measured"]) + holds(rep["measured"])
        code = 1 if rep["broken"] else 0
    except (RuntimeError, OSError) as e:
        rep["broken"] = [str(e)]
    finally:
        for p in reversed(procs):
            stop(p)
        for f in logs.values():
            f.close()
    log = (out / "engine.log").read_text(encoding="utf-8", errors="replace")
    rep["devices"] = {k: v for k, v in re.findall(r"\[Load\] (\S+) backend: (\S+)", log)}
    if re.search(r"simdgroup reduction\s*=\s*false", log):
        rep["metal"] = "this Metal device has no matrix kernels (no simdgroup reduction): whatever its name in the log, the matrices were the processor's"
        say(rep["metal"])
    if code == 0 and expect and (not all(d.startswith(expect) for d in rep["devices"].values() or [""]) or (expect == "MTL" and rep.get("metal"))):
        rep["expected"], code = expect, 3
    (out / "song.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    say(f"sung on   {rep['devices'] or 'nothing the log names'} in {rep.get('sung_s', '?')} s")
    if rep.get("measured"):
        say("measured  " + line(rep["measured"]))
    say("MUSIC" if not rep["broken"] else "NOT MUSIC: " + "; ".join(rep["broken"]))
    if code == 3:
        say(f"but not on {expect}: the log says {rep['devices']}" + (", and no matrix kernels" if rep.get("metal") else ""))
    if rep["broken"]:
        say("---- the engine's log, its last 60 lines")
        say("\n".join(log.splitlines()[-60:]))
    return code


def main(a):
    opt = lambda k, d=None: a[a.index(k) + 1] if k in a and a.index(k) + 1 < len(a) else d   # noqa: E731
    if a[:1] == ["selftest"]:
        return selftest()
    if a[:1] == ["fetch"] and len(a) > 1:
        return fetch(a[1], opt("--quant", "Q5_K_M").split(","))
    if a[:1] == ["measure"] and len(a) > 1:
        code = 0
        for p in a[1:]:
            r = measure_file(p)
            v = verdict(r)
            code = code or (1 if v else 0)
            say(line(r) + (" → NOT MUSIC: " + "; ".join(v) if v else " → music"))
        return code
    if a[:1] == ["sing"] and len(a) > 1 and opt("--out"):
        return sing(a[1], opt("--device", "auto"), opt("--out"), int(opt("--port", 7777)), int(opt("--lab-port", 41870)), float(opt("--minutes", 30)), opt("--expect", ""), opt("--quant", "Q5_K_M"))
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main(sys.argv[1:]))
