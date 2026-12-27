"""HERESY 3519 · the Radio with no browser at all, in real time (radio/DESIGN.md §14): a Studio of its own beside this one, three channels put on the air by its lab, and while they
play everything is broken once: an air killed, another starved of the processor, the lab killed and ended, an encoder killed and one that stops reading, the keeper killed, the
tower killed, five hundred listeners at once, one who takes nothing, a broken plan, a song taken away, Next. A listener a channel records it all; a second ear stands where the
feed stands and takes the airs' own numbered frames. At the end: no frame missing on a channel nobody touched, no silence over twenty milliseconds but the breath a cold
end is given and what the songs hold themselves, every item logged.

    .venv/bin/python lab/test_radio_soak.py [--minutes 35] [--outputs FOLDER] [--keep]      from 32 minutes on every event comes; --outputs: takes to play (copied), else songs made here
No card, no sound card, 127.0.0.1 alone."""
import argparse
import asyncio
import collections
import json
import math
import os
import selectors
import shutil
import signal
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

for k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(k, "2")
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from test_radio_kit import FAILED, check

p = argparse.ArgumentParser()
p.add_argument("--minutes", type=float, default=35)
p.add_argument("--outputs", default="")
p.add_argument("--keep", action="store_true")
A = p.parse_args()
T = Path(tempfile.mkdtemp(prefix="radio-soak-", dir=os.environ.get("RADIO_SOAK_DIR") or None))
RUN = T / "user" / "radio" / "run"
BASE = 18600 + os.getpid() % 300
PORT, ROOM, LAB = BASE, BASE + 400, BASE + 800
CH = ["water", "line", "hall"]
START = time.time()
STOP = threading.Event()


def say(*a):
    print(f"{(time.time() - START) / 60:6.2f}", *a, flush=True)


def j(path):
    for _ in range(5):
        try:
            with open(path, encoding="utf-8") as f:
                return json.load(f)
        except (OSError, ValueError):
            time.sleep(0.05)
    return {}


def pid(n):
    return j(RUN / f"{n}.json").get("pid")


# ---- a Studio of its own
def songs():
    import numpy as np
    import soundfile as sf
    rng = np.random.default_rng(1)
    out = T / "outputs"
    if A.outputs:
        for d in sorted(Path(A.outputs).iterdir()):
            if (d / "meta.json").is_file():
                (out / d.name).mkdir(parents=True)
                for f in ("audio.wav", "audio.flac", "meta.json", "request.json", "artwork.jpg"):
                    if (d / f).is_file():
                        shutil.copyfile(d / f, out / d.name / f)
        return [d.name for d in out.iterdir()]
    for i in range(30):
        sec = int(rng.integers(70, 150))
        t = np.arange(sec * 48000) / 48000
        x = sum(np.sin(2 * math.pi * f * (1 + i / 30) * t + f) / k for k, f in enumerate((110, 165, 220, 440, 880), 1)) * 0.12 * (0.7 + 0.3 * np.sin(2 * math.pi * (0.4 + i / 60) * t))
        x += rng.standard_normal(len(t)) * 0.004
        end = ("cold", "ring", "fade")[i % 3]
        if end == "ring":
            x[-5 * 48000:] *= np.exp(-np.arange(5 * 48000) / 48000 * 1.9)
        if end == "fade":
            x[-12 * 48000:] *= 10 ** (-np.linspace(0, 50, 12 * 48000) / 20)
        d = out / f"s{i:02}"
        d.mkdir(parents=True)
        sf.write(d / "audio.flac", np.stack([x, x * 0.93], 1), 48000, subtype="PCM_24")
        (d / "request.json").write_text(json.dumps({"style": ["pop, female vocal", "rock, male vocal"][i % 2], "lyrics": f"[verse]\nthe words of the song number {i}"}))
        (d / "meta.json").write_text(json.dumps({"title": f"Song {i}", "model": "RS-FTW-4.6B-Q8_0", "created": 1790000000}))
    return [d.name for d in out.iterdir()]


LABP = [None]


def lab_up():
    env = {k: v for k, v in os.environ.items() if k not in ("INVOCATION_ID", "RUACH_RADIO_DIR")}
    env.update(LAB_PORT=str(LAB), RUACH_TLS="0", RUACH_RADIO_PORT=str(ROOM), LAB_HOST_RADIO="127.0.0.1", CUDA_VISIBLE_DEVICES="", LAB_PY=sys.executable)
    with open(T / "lab.log", "ab") as f:
        LABP[0] = subprocess.Popen([sys.executable, str(T / "lab" / "lab.py")], cwd=T, env=env, stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT, start_new_session=True)


def keeper_up():
    with open(RUN / "log" / "keeper.log", "ab") as f:
        subprocess.Popen([sys.executable, str(T / "lab" / "radio_keeper.py"), "--kit", str(T)], cwd=T, stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT, start_new_session=True)


def post(route, body):
    r = urllib.request.Request(f"http://127.0.0.1:{ROOM}/api/radio/{route}", json.dumps(body).encode(), {"Content-Type": "application/json"})
    try:
        return json.load(urllib.request.urlopen(r, timeout=180))
    except urllib.error.HTTPError as e:
        return json.load(e)


def state():
    return json.load(urllib.request.urlopen(f"http://127.0.0.1:{ROOM}/api/radio/state", timeout=30))


# ---- a listener a channel
REC = {c: {"bytes": 0, "again": [], "wait": 0.0} for c in CH}


def tune(c, head=""):
    s = socket.create_connection(("127.0.0.1", PORT), timeout=20)
    s.sendall(f"GET /{c}/live.mp3 HTTP/1.1\r\nHost: x\r\n{head}\r\n".encode())
    b = b""
    while b"\r\n\r\n" not in b:
        d = s.recv(4096)
        if not d:
            raise OSError("closed")
        b += d
    h, _, r = b.partition(b"\r\n\r\n")
    if b" 200 " not in h.split(b"\r\n")[0]:
        raise OSError(h.split(b"\r\n")[0].decode())
    return s, r


def listener(c):
    r = REC[c]
    with open(T / f"rec-{c}.mp3", "wb") as f:
        while not STOP.is_set():
            try:
                s, b = tune(c)
                f.write(b)
                r["bytes"] += len(b)
                last = time.time()
                while not STOP.is_set():
                    d = s.recv(65536)
                    if not d:
                        raise OSError("the line ended")
                    r["wait"], last = max(r["wait"], time.time() - last), time.time()
                    f.write(d)
                    r["bytes"] += len(d)
            except OSError as e:
                r["again"].append((round((time.time() - START) / 60, 2), str(e)))
                time.sleep(0.5)


# ---- the ear that stands where the feed stands: the airs' own numbered frames
EAR = {}


async def ear(r, w):
    c = json.loads(await r.readline())["c"]
    e = EAR.setdefault(c, {"run": "", "last": -1, "frames": 0, "cuts": [], "names": [], "f": open(T / f"ear-{c}.mp3", "ab"), "at": time.time()})

    async def back():
        while True:
            w.write(b'{"listeners": 0, "have": [], "heard": []}\n')
            await asyncio.sleep(2)
    t = asyncio.ensure_future(back())
    try:
        while True:
            h = await r.readexactly(5)
            k, n = h[:1], struct.unpack(">I", h[1:])[0]
            b = await r.readexactly(n)
            if k == b"H":
                run = json.loads(b)["run"]
                if e["run"] and run != e["run"]:
                    e["cuts"].append((round((time.time() - START) / 60, 2), "another air", round(time.time() - e["at"], 1), e["frames"] * 0.024))
                    e["last"] = -1
                e["run"] = run
            elif k == b"N":
                m = json.loads(b)
                if not e["names"] or e["names"][-1][1]["id"] != m["id"]:
                    e["names"].append((e["frames"], m))
            elif k in b"Ss":
                kb, first = struct.unpack(">HQ", b[:10])
                n = (len(b) - 10) // (3 * kb)
                old = max(0, min(n, e["last"] + 1 - first)) if e["last"] >= 0 else 0
                if kb != 128 or old >= n:
                    continue
                if e["last"] >= 0 and first > e["last"] + 1:
                    e["cuts"].append((round((time.time() - START) / 60, 2), "missing", first - e["last"] - 1))
                e["f"].write(b[10 + old * 384:])
                e["last"], e["frames"], e["at"] = first + n - 1, e["frames"] + n - old, time.time()
    except (asyncio.IncompleteReadError, OSError):
        pass
    finally:
        t.cancel()


def ear_up():
    async def go():
        s = await asyncio.start_server(ear, "127.0.0.1", 0)
        RUN.mkdir(parents=True, exist_ok=True)
        (RUN / "feed.json").write_text(json.dumps({"intake": s.sockets[0].getsockname()[1], "pid": os.getpid()}))
        await asyncio.Event().wait()
    threading.Thread(target=lambda: asyncio.run(go()), daemon=True).start()


# ---- the numbers
def cpu():
    out = {}
    for n in CH + ["tower", "keeper"]:
        try:
            q = pid(n)
            st = Path(f"/proc/{q}/stat").read_text().rpartition(")")[2].split()
            t, rss = int(st[11]) + int(st[12]), int(st[21]) * os.sysconf("SC_PAGE_SIZE") / 1e6
            if n in CH:
                for k in subprocess.run(["pgrep", "-P", str(q)], capture_output=True, text=True).stdout.split():
                    s2 = Path(f"/proc/{k}/stat").read_text().rpartition(")")[2].split()
                    t += int(s2[11]) + int(s2[12])
            out[n] = (q, t / os.sysconf("SC_CLK_TCK"), round(rss))
        except (OSError, TypeError, ValueError):
            pass
    return out


LAST = [{}, time.time()]


def load(what):
    c, t = cpu(), time.time()
    say(f"load, {what}:", " · ".join(f"{n} {100 * (x - LAST[0][n][1]) / (t - LAST[1]):.0f} % of a core, {m} MB" if LAST[0].get(n, (0,))[0] == q else f"{n} {m} MB" for n, (q, x, m) in c.items()))
    LAST[:] = [c, t]


def flood(n=500, secs=90):
    ss, no = [], collections.Counter()
    for i in range(n):
        try:
            s, b = tune(CH[i % 3], f"X-Forwarded-For: 10.{i % 250}.{i // 250}.7\r\n")
            s.setblocking(False)
            ss.append([s, len(b)])
        except OSError as e:
            no[str(e)] += 1
    cpu_, t = LAST[:], time.time()
    LAST[:] = [cpu(), time.time()]
    sel, lost = selectors.DefaultSelector(), 0
    for x in ss:
        sel.register(x[0], selectors.EVENT_READ, x)
    while time.time() - t < secs:
        for k, _ in sel.select(1):
            try:
                d = k.fileobj.recv(1 << 18)
            except OSError:
                d = b""
            if not d:
                lost += 1
                sel.unregister(k.fileobj)
            k.data[1] += len(d)
    span = time.time() - t
    rate = sorted(x[1] for x in ss)
    load(f"with {len(ss)} listeners")
    check(len(ss) == n and not lost and rate[0] >= span * 16000 * 0.98, f"{n} listeners at once for {span:.0f} s: {len(ss)} let in, {lost} lost, the least got {rate[0] / 16000:.0f} s of sound ({dict(no)})")
    for x in ss:
        x[0].close()
    one = []
    for _ in range(80):
        try:
            one.append(tune("hall")[0])
        except OSError:
            pass
    check(len(one) <= 50, f"eighty from one address: {len(one)} let in")
    for s in one:
        s.close()


def slow():
    s = socket.socket()
    s.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 4096)
    s.connect(("127.0.0.1", PORT))
    s.sendall(b"GET /hall/live.mp3 HTTP/1.1\r\nHost: x\r\n\r\n")
    t, was = time.time(), (j(RUN / "tower.json").get("said") or {}).get("slow", 0)
    while time.time() - t < 150 and (j(RUN / "tower.json").get("said") or {}).get("slow", 0) == was:
        time.sleep(1)
    check(time.time() - t < 150, f"a listener who takes nothing is let go after {time.time() - t:.0f} s")
    s.close()


def nap(c, s):
    q = pid(c)
    os.kill(q, signal.SIGSTOP)
    time.sleep(s)
    try:
        os.kill(q, signal.SIGCONT)
    except OSError:
        pass


def encoder(c):
    return int(subprocess.run(["pgrep", "-P", str(pid(c)), "ffmpeg"], capture_output=True, text=True).stdout.split()[0])


AWAY = []


def song_away():
    b, items = j(RUN / "hall.json"), j(T / "user" / "radio" / "channels" / "hall" / "plan.json")["items"]
    no = set(b.get("done") or []) | set(b.get("soon") or []) | set(b.get("coming") or []) | {(b.get("now") or {}).get("id")}       # what lies open plays on without its file
    d = T / "outputs" / next(i for i in items if i["id"] not in no)["take"]
    AWAY[:] = [d.name, time.time()]
    for f in d.glob("audio.*"):
        os.rename(f, d / ("away-" + f.name))


def main():
    say("a Studio of its own in", T)
    shutil.copytree(HERE, T / "lab", ignore=shutil.ignore_patterns("cache", "__pycache__", ".git", "*.log"))
    page = HERE.parent / "build" / "tools" / "console" / "radio-public"
    if page.is_dir():
        shutil.copytree(page, T / "build" / "tools" / "console" / "radio-public")
    names = songs()
    (T / "user" / "radio").mkdir(parents=True)
    (T / "user" / "radio" / "switch.json").write_text('{"on": true}')              # Engine → Defaults → Broadcaster: off as shipped, and then no room opens
    (T / "user" / "collection.json").write_text(json.dumps({"gems": names[:len(names) // 4], "fire": names[len(names) // 4:len(names) // 2], "ratings": {n: 1 for n in names[len(names) // 2:]}}))
    lab_up()
    for _ in range(240):
        try:
            state()
            break
        except OSError:
            time.sleep(0.5)
    post("station", {"name": "Soak", "stream": {"port": PORT, "seats": 700, "proxy": "127.0.0.1"}, "sure": True})
    for c in CH:
        post("channel", {"op": "make", "c": c, "fields": {"name": c.title()}})
    t = time.time()
    while time.time() - t < 400:
        s = state()
        if all(c["pool"].get("songs") and not c["pool"]["measuring"] and c["standins"] >= min(12, c["pool"]["different"]) for c in s["channels"]) and not s["busy"]:
            break
        time.sleep(2)
    say(f"{len(names)} takes measured and the stand-ins laid apart in {time.time() - t:.0f} s:", ", ".join(f"{c['id']} {c['pool']['different']} different songs, {c['standins']} stand-ins" for c in state()["channels"]))
    ear_up()
    post("chain", {"c": "water", "chain": "gateway", "gateway": {"character": "tape"}})
    post("air", {"c": "all", "on": True})
    t = time.time()
    while time.time() - t < 40 and not all((j(RUN / f"{c}.json").get("beat") or 0) > 100 for c in CH):
        time.sleep(0.2)
    check(time.time() - t < 40, f"three channels on the air {time.time() - t:.1f} s after the word")
    global START
    START = time.time()
    for c in CH:
        threading.Thread(target=listener, args=(c,), daemon=True).start()
    LAST[:] = [cpu(), time.time()]
    ev = [(2, lambda: load("steady"), ""), (3, lambda: os.kill(pid("hall"), 9), "hall: its air killed"), (5, lambda: nap("line", 2), "line: no processor for 2 s"), (6, lambda: nap("line", 14), "line: starved for 14 s"),
          (8, lambda: LABP[0].kill(), "the lab killed"), (9.5, lab_up, "the lab again"), (11, lambda: os.kill(encoder("water"), 9), "water: its encoder killed"),
          (12, lambda: os.kill(encoder("hall"), signal.SIGSTOP), "hall: its encoder stops reading"), (13, lambda: LABP[0].terminate(), "the lab ended"), (13.5, lab_up, "the lab again"),
          (14.5, lambda: os.kill(pid("keeper"), 9), "the keeper killed"), (14.8, keeper_up, "a keeper again"), (16, lambda: os.kill(pid("tower"), 9), "the tower killed"),
          (17, lambda: threading.Thread(target=slow, daemon=True).start(), "a listener who takes nothing"), (20, flood, "five hundred listeners"),
          (24, lambda: (T / "user" / "radio" / "channels" / "line" / "plan.json").write_text('{"items": [{"id"'), "line: a broken plan"), (25, song_away, "hall: the next song's file taken away"),
          (27, lambda: post("plan", {"c": "water", "op": "skip"}), "water: Next"), (A.minutes - 0.7, lambda: load("at the end"), "")]
    for m, f, what in ev:
        if m >= A.minutes:
            break
        while time.time() - START < m * 60:
            time.sleep(0.1)
        if what:
            say(">>", what)
        try:
            f()
        except Exception as e:  # noqa: BLE001
            check(False, f"{what or 'load'}: {type(e).__name__} {e}")
    while time.time() - START < A.minutes * 60:
        time.sleep(0.2)
    airs = {c: j(RUN / f"{c}.json") for c in CH}
    STOP.set()
    lab_says = {c["id"]: c for c in state()["channels"]}
    post("air", {"c": "all", "on": False, "now": True})
    time.sleep(9)
    report(airs, lab_says)


def written(take, rec, t, long_):
    """whether the song itself is silent there (a stop of a dubstep, a waltz's held breath): asked of its own file"""
    import numpy as np
    import soundfile as sf
    f = next((T / "outputs" / take).glob(rec["path"] or "*audio.*"))
    with sf.SoundFile(str(f)) as s:
        s.seek(max(0, int((t - 0.06) * s.samplerate)))
        x = s.read(int((long_ + 0.12) * s.samplerate), always_2d=True)
    h = s.samplerate // 200
    q = 10 * np.log10((x[:len(x) // h * h] ** 2).mean(1).reshape(-1, h).mean(1) + 1e-12) + rec["gain_db"] < -52
    return q.sum() * 0.005 > long_ - 0.03


def report(airs, lab_says):
    import glob
    import numpy as np
    hurt = {"hall": 1, "line": 1, "water": 0} if A.minutes > 7 else {"hall": int(A.minutes > 3), "line": 0, "water": 0}
    for c in CH:
        e, r = EAR[c], REC[c]
        e["f"].flush()
        gone = [x for x in e["cuts"] if x[1] == "missing"]
        other = [x for x in e["cuts"] if x[1] == "another air"]
        check(not gone, f"{c}: {e['frames']} frames, each number once and in order, none missing ({gone})")
        check(len(other) == hurt[c] and all(x[2] < 12 for x in other), f"   its air begun anew {len(other)} time(s), without it for {[x[2] for x in other]} s")
        check(airs[c].get("under") == 0, f"   the ring never empty; encoders taken over {airs[c].get('encoder')}")
        span = A.minutes * 60
        check(abs(r["bytes"] / 16000 - span) < 25 and r["wait"] < 6, f"   the listener got {r['bytes'] / 16000:.0f} s of sound in {span:.0f} s, waited {r['wait']:.1f} s at most, called again {[x[0] for x in r['again']]}")
        pcm = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-threads", "2", "-f", "mp3", "-i", str(T / f"ear-{c}.mp3"), "-f", "f32le", "-ac", "2", "pipe:1"], capture_output=True).stdout, np.float32).reshape(-1, 2)
        q = 10 * np.log10((pcm[:len(pcm) // 48 * 48] ** 2).mean(1).reshape(-1, 48).mean(1) + 1e-12) < -60
        d = np.diff(np.concatenate([[0], q.astype(int), [0]]))
        runs = [(a / 1000, int(b - a)) for a, b in zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1)) if b - a > 20]
        log = [json.loads(x) for f in glob.glob(str(T / "user/radio/channels" / c / "air/*.jsonl")) for x in open(f, encoding="utf-8")]
        by = {x.get("air"): x for x in log if x.get("air")}
        at = [(f * 0.024, n) for f, n in e["names"]]
        breaths, odd = [], []
        for s, long_ in runs:
            k = min(range(len(at)), key=lambda k: abs(at[k][0] - s - long_ / 1000))
            was = by.get(at[k - 1][1]["id"]) if k else None
            rec = j(T / "outputs" / was["take"] / "air.json") if was and was.get("take") else {}
            if abs(at[k][0] - s - long_ / 1000) < 0.15 and rec.get("end") == "cold" and long_ < 470:
                breaths.append(long_)
                continue
            i = max([k for k in range(len(at)) if at[k][0] <= s + 0.05] or [0])
            inside = by.get(at[i][1]["id"]) or {}
            rec = j(T / "outputs" / inside["take"] / "air.json") if inside.get("take") else {}
            t = s - at[i][0] + (rec.get("cue_in") or 0)
            own = any(a - 0.6 <= t <= b + 0.6 for a, b in rec.get("holes") or []) or (inside.get("take") and written(inside["take"], rec, t, long_ / 1000))
            if s > 0.2 and not any(0 <= s - x[3] < 0.2 for x in other) and s + long_ / 1000 < len(pcm) / 48000 - 0.2 and not own:            # neither its first breath nor what follows «off»
                odd.append((round(s, 2), long_, at[i][1]["title"], round(t, 1)))
        level = []
        from plenio_core.audio.loudness import measure
        for k in range(len(at)):
            a, b = int(at[k][0] * 48000), int(at[k + 1][0] * 48000) if k + 1 < len(at) else len(pcm)
            if b - a > 40 * 48000 and at[k][1]["kind"] == "song":
                v = measure(pcm[a:b].T.astype(np.float64), 48000, with_true_peak=False).integrated_lufs
                if v is not None:
                    level.append(round(v, 1))
        short = [o for o in odd if o[1] > 20]
        check(len(short) == 0, f"   {len(at) - 1} joints: silences only the breath after a cold end ({len(breaths)}, {min(breaths or [0])} to {max(breaths or [0])} ms) and the songs' own; others over 20 ms: {short[:6]}")
        how = collections.Counter(x["how"] for x in log if x.get("how"))
        check(len([x for x in log if x.get("how")]) >= len(at) - hurt[c] - 2, f"   the log: {dict(how)}; loudness of the songs {sorted(level)[:1]} to {sorted(level)[-1:]} LUFS, peak {20 * math.log10(float(np.abs(pcm).max())):.1f} dBFS")
        say(f"   {c}: faults it said:", [(f["what"], f["say"][:60]) for f in airs[c].get("faults") or []])
    if A.minutes > 27:
        rows = [x for f in glob.glob(str(T / "user/radio/channels/hall/air/*.jsonl")) for x in map(json.loads, open(f, encoding="utf-8")) if x.get("take") == AWAY[0] and x["at"] > AWAY[1]]
        left = {i["take"] for i in j(T / "user/radio/channels/hall/plan.json")["items"]}
        check(all(x["how"] == "missing" for x in rows) and AWAY[0] not in left, f"the song taken away was passed over ({[x['how'] for x in rows]}), and has left the line")
    log = "".join((T / "user" / "radio" / "run" / "log" / f).read_text(errors="replace") for f in os.listdir(T / "user" / "radio" / "run" / "log"))
    check((RUN / "token").read_text() not in log + (T / "lab.log").read_text(errors="replace") and "Traceback" not in log, "no token and no traceback in the logs")


try:
    main()
finally:
    STOP.set()
    k = pid("keeper")
    if k:
        os.kill(k, signal.SIGTERM)
        time.sleep(3)
    for n in CH + ["tower"]:
        q = pid(n)
        if q and str(T) in (Path(f"/proc/{q}/cmdline").read_text(errors="replace") if Path(f"/proc/{q}").exists() else ""):
            os.kill(q, 9)
    if LABP[0]:
        LABP[0].kill()
    if not A.keep:
        shutil.rmtree(T, ignore_errors=True)
print("radio_soak:", "FAILED" if FAILED else "all good", flush=True)
os._exit(1 if FAILED else 0)
