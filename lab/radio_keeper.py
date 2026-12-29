#!/usr/bin/env python3
"""HERESY 3519 · the Radio's keeper (heresy: radio/DESIGN.md §2): what the third system service runs, ruach-radio.service, beside the Studio's and the
lab's. It starts and watches the air of each channel (onair.py), the tower (radio_tower.py) and the feed (radio_feed.py), and needs neither the lab nor
the engine: a lab that restarts, stops or dies touches nothing here. It opens no port and reads nothing foreign: its orders are files the lab (or
its owner's hand) writes into user/radio/.

    run/orders.json   {"on": {"CHANNEL": true}, "how": "song" | "now", "again": {"CHANNEL" | "tower" | "feed": a number that grew}, "boot"}
    station.json      the stream's port and door, the feed, «start with the Studio»
    run/NAME.json     each child's beat: a counter of what it really did. Older than 5 s: it hangs, and is ended and begun anew, as when it dies
    run/keeper.json   what the keeper sees, twice a second (every five seconds with nothing on) · run/log/NAME.log each child's own words

    radio_keeper.py [--dir user/radio] [--kit KIT] [--outputs OUTPUTS] [--wait]     stays, until it is asked to end
    radio_keeper.py --stop [--now]    off the air, no lab wanted (after the song; at once)    · --status
After a restart of the machine a station comes back by itself only with «start with the Studio» on. Children outlive a keeper that was killed: the next
one finds them by their beats and goes on with them. Python's own library alone."""
import argparse
import hashlib
import json
import os
import re
import secrets
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import winx  # noqa: E402   Python's own library alone, as this file
from winx import boot_id, running as alive  # noqa: E402
HUNG_S, GRACE_S = 5.0, 25.0
WAITS = (0.0, 1, 2, 5, 10, 30)                          # after a death within twenty seconds of its start: longer and longer
CHANNEL_ID = re.compile(r"[a-z0-9-]{1,24}")
LOG_MAX = 2_000_000
PUBLIC = tuple(HERE.parent / "build" / "tools" / d / "radio-public" for d in ("console", "public"))      # the page for listeners: its source, or a package's


def log_line(words):
    """a line into the log. On a full disk it is lost and nothing stops for it: a print that raised there ended for good the thread it was said in"""
    try:
        print(words, file=sys.stderr, flush=True)
    except (OSError, ValueError):
        pass


def get(p):
    try:
        with open(p, encoding="utf-8") as f:
            j = json.load(f)
        return j if isinstance(j, dict) else {}
    except (OSError, ValueError):
        return {}


def put(p, obj):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(f".{p.name}.{os.getpid()}.part")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with open(fd, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    for k in range(20):
        try:
            return os.replace(tmp, p)
        except PermissionError:                         # Windows: a reader holds it for a moment
            if os.name != "nt" or k == 19:
                raise
            time.sleep(0.05)


def same_boot(a, b):
    """the same run of the machine; where the system gives no name for it, the minute it began, a drifting clock allowed for"""
    return a == b or (str(a).isdigit() and str(b).isdigit() and abs(int(a) - int(b)) <= 10)


def of(k, j):
    """a beat of this very child. HERESY 3550: the python.exe of a Windows environment is a small program that runs the real Python as a child of its own, so
    the number Popen gives is the parent of the one that beats; by the pid alone every air and tower there was called hung and ended after GRACE_S"""
    return bool(k.pid) and (j.get("pid") == k.pid or (k.proc is not None and j.get("parent") == k.pid))


class Child:
    def __init__(self, name):
        self.name, self.proc, self.pid = name, None, 0
        self.began = self.beat_at = 0.0
        self.beat, self.deaths, self.wait, self.last, self.sig, self.stopping = None, 0, 0.0, "", None, 0.0
        self.starts, self.hung, self.deaf = 0, "", 0

    def running(self):
        if self.proc is not None:
            if self.proc.poll() is None:
                return True
            self.last, self.hung = self.hung or f"ended with {self.proc.returncode}", ""      # 3550: ended for its silence says so, not «ended with 1»
            self.proc = None
            return False
        return bool(self.pid) and alive(self.pid)


class Keeper:
    def __init__(self, a):
        self.root, self.kit, self.outputs = Path(a.dir).resolve(), Path(a.kit).resolve(), Path(a.outputs)
        self.run_dir = self.root / "run"
        (self.run_dir / "log").mkdir(parents=True, exist_ok=True)
        os.chmod(self.run_dir, 0o700)
        self.lock = self.single(a.wait)
        self.token = self.run_dir / "token"
        if not self.token.is_file() or self.token.stat().st_size < 24:
            fd = os.open(self.token, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            os.write(fd, secrets.token_urlsafe(32).encode())
            os.close(fd)
        self.kids, self.said, self.over, self.t0, self.boot = {}, [], False, time.time(), boot_id()
        self.how, self.idle, self.wrote = "song", None, 0.0

    def single(self, wait):
        """one keeper a station: a second goes away, or (--wait: a service, which would only be started again) stands by until the first ends"""
        f, told = open(self.run_dir / "keeper.lock", "a+b"), False
        while True:
            try:
                winx.fcntl.flock(f, winx.fcntl.LOCK_EX | winx.fcntl.LOCK_NB)
                return f
            except OSError:
                if not told:
                    log_line("[keeper] another keeper holds this station already" + (": this one stands by" if wait else ""))
                if not wait:
                    sys.exit(3)
                told = True
                time.sleep(1)

    def say(self, words):
        self.said = (self.said + [{"at": round(time.time(), 1), "say": words}])[-40:]
        log_line(f"[keeper] {time.strftime('%H:%M:%S')} {words}")

    # -- what is wanted
    def wanted(self):
        """{name: (command, environment, signature)} by the files as they stand"""
        o, st = get(self.run_dir / "orders.json"), get(self.root / "station.json")
        if o and not same_boot(o.get("boot"), self.boot):          # the machine began anew: a station returns only when it was told to
            if st.get("autostart") is not True:
                if o.get("on"):
                    self.say("the machine was started anew and «start with the Studio» is off: the station waits to be switched on")
                o["on"] = {}
            o["boot"] = self.boot
            try:
                put(self.run_dir / "orders.json", o)
            except OSError:                              # a full disk: written at another turn, obeyed now
                pass
        on = [c for c, v in (o.get("on") or {}).items() if v is True and CHANNEL_ID.fullmatch(c) and (self.root / "channels" / c / "channel.json").is_file()]
        self.how = o.get("how") if o.get("how") in ("song", "now") else "song"
        again = o.get("again") if isinstance(o.get("again"), dict) else {}
        out, py = {}, sys.executable
        base = {k: v for k, v in os.environ.items() if k in ("PATH", "HOME", "LANG", "LC_ALL", "TMPDIR", "TEMP", "TMP", "SystemRoot", "SYSTEMROOT", "USERPROFILE",
                                                             "LD_LIBRARY_PATH", "APPDATA", "LOCALAPPDATA")}
        base.update(PYTHONUNBUFFERED="1", PYTHONUTF8="1", CUDA_VISIBLE_DEVICES="", OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1")
        for c in on:                                          # the second stream is the air's own matter: it takes it up while it plays
            out["air:" + c] = ([py, str(HERE / "onair.py"), "--dir", str(self.root), "--channel", c, "--kit", str(self.kit), "--outputs", str(self.outputs)],
                               base, [again.get(c)])
        busy = any(k.name.startswith("air:") and k.running() for k in self.kids.values())
        if not on and not busy:
            return out
        s = st.get("stream") if isinstance(st.get("stream"), dict) else {}
        try:
            port, seats = int(s.get("port") or 8000), int(s.get("seats") or 100)
        except (TypeError, ValueError):
            port, seats = 8000, 100
        bind = s.get("bind") if s.get("bind") in ("local", "network", "everybody") else "local"
        own = self.root / "public"
        folder = self.public(own)
        cmd = [py, "-I", str(HERE / "radio_tower.py"), "--port", str(port), "--bind", "127.0.0.1" if bind == "local" else "0.0.0.0",
               "--public", str(folder), "--token-file", str(self.token), "--beat", str(self.run_dir / "tower.json")]
        if bind == "network":
            cmd += ["--private", "--wall"]
        if bind == "everybody":
            cmd += ["--wall", "must"]
        sites = [x for x in s.get("origins") or [] if isinstance(x, str) and re.fullmatch(r"https?://[A-Za-z0-9.:-]+", x)]
        # HERESY 3575: what the tower takes up while everybody listens on. As words of its start, a number of the upload's speed cut every listener off for two seconds
        soft = {"seats": seats, "origins": sites[:10], "proxy": str(s.get("proxy") or "")}
        self.soft = dict(soft, mark=hashlib.sha256(json.dumps(soft, sort_keys=True).encode()).hexdigest()[:12])
        now = ["--seats", str(seats), "--soft", self.soft["mark"]] + (["--proxy", soft["proxy"]] if soft["proxy"] else []) + (["--origins", ",".join(soft["origins"])] if sites else [])
        out["tower"] = (cmd + now, {"PYTHONUNBUFFERED": "1", "PYTHONUTF8": "1", **{k: base[k] for k in ("SystemRoot", "SYSTEMROOT", "TEMP", "TMP") if k in base}},
                        [cmd[2:], again.get("tower")])       # its page's files it reads again by itself: no player is cut off for a new colour
        for c in on:
            d = get(self.root / "channels" / c / "channel.json").get("send")
            word = self.root / "send" / c
            if isinstance(d, dict) and d.get("on") is True and word.is_file() and self.outside():
                cmd = [py, str(HERE / "radio_send.py"), "--channel", c, "--dir", str(self.root), "--port", str(port), "--token-file", str(self.token), "--beat", str(self.run_dir / f"send.{c}.json")]
                out["send:" + c] = (cmd, base, [cmd[2:], again.get("send"), {k: d.get(k) for k in ("url", "mount", "user", "kbps", "artist")}, word.stat().st_mtime_ns, st.get("name")])
        f = s.get("feed") if isinstance(s.get("feed"), dict) else {}
        edge = self.root / "edge-token"
        if f.get("on") is True and f.get("url") and edge.is_file():
            cmd = [py, str(HERE / "radio_feed.py"), "--url", str(f["url"]), "--edge-token-file", str(edge), "--token-file", str(self.token),
                   "--beat", str(self.run_dir / "feed.json")] + (["--plain"] if f.get("plain") is True else []) + (["--ca", str(f["ca"])] if f.get("ca") else [])
            out["feed"] = (cmd, base, [cmd[2:], again.get("feed"), edge.stat().st_mtime_ns])
        return out

    def public(self, own):
        """the page's files: the shipped ones with the owner's own over them, gathered in run/public"""
        dst = self.run_dir / "public"
        dst.mkdir(exist_ok=True)
        seen = {}
        for d in (*PUBLIC, own):
            for p in d.iterdir() if d.is_dir() else ():
                if p.is_file() and not p.name.startswith("."):
                    seen[p.name] = p
        for name, p in seen.items():
            q = dst / name
            try:
                if not q.is_file() or (q.stat().st_mtime_ns, q.stat().st_size) != (p.stat().st_mtime_ns, p.stat().st_size):
                    q.write_bytes(p.read_bytes())
                    os.utime(q, ns=(p.stat().st_mtime_ns, p.stat().st_mtime_ns))
            except OSError:
                pass
        for q in dst.iterdir():
            if q.name not in seen:
                q.unlink(missing_ok=True)
        return dst

    def outside(self):
        """a test page's station (user/radio-NAME) is never sent anywhere"""
        return not self.root.name.startswith("radio-")

    # -- children
    def beat_file(self, name):
        return self.run_dir / ((name[4:] if name.startswith("air:") else name.replace(":", ".")) + ".json")

    def start(self, k, cmd, env, sig):
        log = self.run_dir / "log" / (k.name.replace(":", "-") + ".log")
        try:
            if log.is_file() and log.stat().st_size > LOG_MAX:
                os.replace(log, log.with_suffix(".old.log"))
        except OSError:
            pass
        if not k.name.startswith("air:"):
            self.no_door(k.name)
        flags = {"creationflags": 0x08000200} if os.name == "nt" else {"start_new_session": True}     # no window, a group of its own
        with open(log, "ab") as f:
            k.proc = subprocess.Popen(cmd, env=env, cwd=str(self.root), stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT, **flags)
        k.pid, k.began, k.beat, k.beat_at, k.sig, k.stopping, k.starts = k.proc.pid, time.monotonic(), None, time.monotonic(), sig, 0.0, k.starts + 1

    def no_door(self, name):
        """the beat of a tower or a feed that ended says nothing more: an old port is no door. Written over in its place, so that on a full disk the next one has
        room for its own"""
        try:
            with open(self.beat_file(name), "r+b") as f:
                f.write(b"{}".ljust(max(2, os.fstat(f.fileno()).st_size)))
        except OSError:
            pass

    def short_logs(self):
        """a child that is on the air for months never begins its log anew: past its size what was written is laid aside, and it begins empty"""
        for k in self.kids.values():
            p = self.run_dir / "log" / (k.name.replace(":", "-") + ".log")
            try:
                if p.stat().st_size > LOG_MAX:
                    p.with_suffix(".old.log").write_bytes(p.read_bytes())
                    os.truncate(p, 0)                    # each child writes at the end, wherever that is
            except OSError:
                pass

    def kill(self, k, hard=False):
        try:
            if k.proc is not None:
                k.proc.kill() if hard else k.proc.terminate()
            elif k.pid:
                os.kill(k.pid, signal.SIGKILL if hard and hasattr(signal, "SIGKILL") else signal.SIGTERM)
        except OSError:
            pass

    def order(self, k, how, again=False):
        """asks an air to end, by its own port; False when it does not answer. again: another of its kind takes over, the listeners stay"""
        j = get(self.beat_file(k.name))
        try:
            with socket.create_connection(("127.0.0.1", int(j["port"])), timeout=2) as s:
                s.sendall((json.dumps({"token": self.token.read_text(encoding="ascii"), "op": "stop", "how": how, "again": again}) + "\n").encode())
                return b'"ok"' in s.makefile("rb").readline()
        except (OSError, ValueError, KeyError, TypeError):
            return False

    def asked(self, k):
        """an air's own count of frames, by its port; None when it does not answer"""
        try:
            with socket.create_connection(("127.0.0.1", int(get(self.beat_file(k.name))["port"])), timeout=2) as s:
                s.settimeout(2)
                s.sendall((json.dumps({"token": self.token.read_text(encoding="ascii"), "op": "status"}) + "\n").encode())
                j = json.loads(s.makefile("rb").readline())
                return j["beat"] if of(k, j) else None
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            return None

    def left(self):
        """the names of all that ever wrote a beat here"""
        for p in self.run_dir.glob("*.json"):
            j = get(p)
            n = {"air": f"air:{j.get('channel')}", "send": f"send:{j.get('channel')}", "tower": "tower", "feed": "feed"}.get(j.get("kind"))
            if n and self.beat_file(n) == p:
                yield n

    def adopt(self, want):
        """the children a keeper before this one left on the air: known by a beat that goes on"""
        was = {n: get(self.beat_file(n)) for n in {*want, *self.left()}}
        if not any(j.get("pid") and alive(j["pid"]) for j in was.values()):
            return
        time.sleep(2.5)
        for n in was:
            sig = want[n][2] if n in want else None                 # 3550: one that is not wanted any more is taken up too, and look() ends it as any other: left alone it held the port
            j = get(self.beat_file(n))
            if j.get("pid") and j["pid"] == was[n].get("pid") and alive(j["pid"]) and j.get("beat", 0) > was[n].get("beat", 0):
                k = self.kids.setdefault(n, Child(n))
                old = get(self.run_dir / "keeper.json").get("kids", {}).get(n, {})
                k.pid, k.began, k.beat, k.beat_at = j["pid"], time.monotonic() - GRACE_S, j["beat"], time.monotonic()
                k.sig = sig if old.get("sig") is None or old["sig"] == json.dumps(sig, sort_keys=True) else ["another"]
                self.say(f"{n} was still running: goes on")

    def look(self, want):
        now = time.monotonic()
        for n in [n for n in self.kids if n not in want]:            # no longer wanted
            k = self.kids[n]
            if not k.running():
                self.no_door(n) if not n.startswith("air:") else None
                self.say(f"{n} is off")
                del self.kids[n]
            elif not n.startswith("air:"):
                self.kill(k, k.stopping and now - k.stopping > 3)
                k.stopping = k.stopping or now
            elif not k.stopping or k.how != self.how:
                k.how, k.stopping = self.how, now
                if not self.order(k, self.how):
                    self.kill(k)
            elif self.how == "now" and now - k.stopping > 12:
                self.kill(k, True)
            else:
                self.pulse(k, now)
        for n, (cmd, env, sig) in want.items():
            k = self.kids.setdefault(n, Child(n))
            if k.running():
                if k.stopping:                                       # switched on again before its last song ended: it goes, and comes back
                    self.kill(k)
                elif k.sig != sig:
                    k.wait, k.sig = 0, sig
                    if n.startswith("air:") and self.order(k, "song", True):       # a song on the air is never broken off for a setting
                        self.say(f"{n} begins anew at the song's end: its settings changed")
                    else:
                        self.say(f"{n} is started anew: its settings changed")
                        self.kill(k)
                else:
                    self.pulse(k, now)
                    if n == "tower":
                        self.soften(k)
                continue
            if k.pid:
                quick = now - k.began < 20
                k.deaths = k.deaths + 1 if quick else 0
                k.wait = now + WAITS[min(k.deaths, len(WAITS) - 1)]
                if not k.stopping:
                    self.say(f"{n} {k.last or 'was gone'}: started anew" + (f" in {WAITS[min(k.deaths, len(WAITS) - 1)]} s" if k.deaths else ""))
                k.pid = 0
            if now >= k.wait:
                try:
                    self.start(k, cmd, env, sig)
                except OSError as e:
                    k.last, k.pid, k.began = f"did not start: {e.strerror}", -1, now
                    self.say(f"{n} {k.last}")

    def soften(self, k):
        """a tower whose soft settings are not today's is told them; one that does not hear five times is begun anew with them"""
        b = get(self.beat_file(k.name))
        if not of(k, b) or not b.get("port") or b.get("soft") == self.soft["mark"]:
            k.deaf = 0
            return
        try:
            with socket.create_connection(("127.0.0.1", int(b["intake"])), timeout=2) as s:
                s.sendall((json.dumps({"token": self.token.read_text(encoding="ascii"), "soft": self.soft}) + "\n").encode())
                if b'"ok"' in s.makefile("rb").readline():
                    k.deaf = 0
                    return self.say("the tower took its settings up, nobody was cut off")
        except (OSError, ValueError, KeyError, TypeError):
            pass
        k.deaf += 1
        if k.deaf > 5:
            k.deaf, k.wait = 0, 0
            self.say(f"{k.name} is started anew: its settings changed")
            self.kill(k)

    def pulse(self, k, now):
        b = get(self.beat_file(k.name))
        if of(k, b) and b.get("beat") != k.beat:
            k.beat, k.beat_at = b.get("beat"), now
        if now - k.beat_at > HUNG_S and now - k.began > GRACE_S:
            if k.name.startswith("air:"):                    # a full disk takes its beat, not its sound: it is asked before it is called dead
                n = self.asked(k)
                if n is not None and n != k.beat:
                    k.beat, k.beat_at = n, now
                    return
            k.last = k.hung = f"gave no sign for {now - k.beat_at:.0f} s"
            self.kill(k, True)
            k.beat_at = now

    def state(self, want):
        now = time.monotonic()
        idle = None if want or self.kids else self.said[-1:]
        if idle is not None and idle == self.idle and now - self.wrote < 5:       # HERESY 3547: with nothing on, a disk may rest; whoever reads this file waits ten seconds
            return
        put(self.run_dir / "keeper.json", {
            "kind": "keeper", "pid": os.getpid(), "at": round(time.time(), 1), "since": round(self.t0, 1), "boot": self.boot, "unit": bool(os.environ.get("INVOCATION_ID")),
            "wanted": sorted(want), "said": self.said[-20:],
            "kids": {n: {"pid": k.pid, "up_s": round(now - k.began, 1), "starts": k.starts, "last": k.last, "stopping": bool(k.stopping),
                         "beat_age": round(now - k.beat_at, 1), "sig": json.dumps(k.sig, sort_keys=True)} for n, k in self.kids.items()}})
        self.idle, self.wrote = idle, now

    def run(self):
        for s in (signal.SIGTERM, signal.SIGINT):
            signal.signal(s, lambda *_: setattr(self, "over", True))
        self.say(f"on · {self.root.name} · " + ("a service of its own" if os.environ.get("INVOCATION_ID") else "a process of its own"))
        want, told, first, was = {}, "", True, time.monotonic()
        logs = was + 600
        while not self.over:
            t = time.monotonic()
            if t - was > 3:                                         # it stood still itself (a machine asleep, a processor taken away): nobody is called hung for that
                for k in self.kids.values():
                    k.beat_at += t - was
            was = t
            if t > logs:
                logs = t + 600
                self.short_logs()
            try:
                try:
                    want = self.wanted()
                    if first:                                       # and not before the settings read: two airs of one channel would be begun
                        self.adopt(want)
                    first = False
                except (ValueError, TypeError, AttributeError, KeyError) as e:       # settings broken by a hand: what plays goes on as it was wanted before
                    if str(e) != told:
                        self.say(f"the settings do not read ({type(e).__name__}: {e}): what is on goes on as before")
                    told = str(e)
                self.look(want)
                self.state(want)
            except Exception as e:  # noqa: BLE001   a full disk, whatever else: the children go on, the keeper tries again and says it once
                if str(e) != told:
                    log_line(f"[keeper] {type(e).__name__}: {e}")
                told = str(e)
            time.sleep(max(0.1, 0.5 - (time.monotonic() - t)))
        self.say("asked to end: off the air")
        for k in self.kids.values():
            self.kill(k)
        t = time.monotonic()
        while any(k.running() for k in self.kids.values()) and time.monotonic() - t < 4:
            time.sleep(0.05)
        for k in self.kids.values():
            if k.running():
                self.kill(k, True)
        (self.run_dir / "keeper.json").unlink(missing_ok=True)
        return 0


def main(argv):
    p = argparse.ArgumentParser(description="The Radio's keeper: the air of each channel, the tower and the feed, kept alive")
    kit = HERE.parent
    p.add_argument("--kit", default=str(kit))
    p.add_argument("--dir", default="")
    p.add_argument("--outputs", default="")
    p.add_argument("--wait", action="store_true", help="another keeper of this station is waited out")
    p.add_argument("--stop", action="store_true")
    p.add_argument("--now", action="store_true")
    p.add_argument("--status", action="store_true")
    a = p.parse_args(argv)
    a.dir = a.dir or os.environ.get("RUACH_RADIO_DIR") or str(Path(a.kit) / "user" / "radio")
    a.outputs = a.outputs or str(Path(a.kit) / "outputs")
    run = Path(a.dir) / "run"
    if a.stop:
        o = get(run / "orders.json")
        put(run / "orders.json", dict(o, on={}, how="now" if a.now else "song", boot=boot_id()))
        print("off the air " + ("now" if a.now else "when the songs on the air end"))
        return 0
    if a.status:
        k = get(run / "keeper.json")
        if not k or time.time() - k.get("at", 0) > 10:
            print("no keeper runs")
            return 1
        for n, c in sorted(k["kids"].items()):
            print(f"{n:28} up {c['up_s']:8.0f} s · started {c['starts']} time(s) · {c['last']}")
        return 0
    winx.runtime_path(kit)                                            # the Studio's own ffmpeg on Windows and in the packages
    return Keeper(a).run()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
