"""HERESY 3574 (the audit of 28.12.2026, A-56): a fetch has a Stop, says at once when there is no network, and gives up when the network goes on the way.
The downloader is a stand-in in a folder of its own; no network is asked. Some seconds.
    .venv/bin/python lab/test_fetch_stop_3574.py"""
import os
import socket
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import weights as W  # noqa: E402

OK = [0, 0]


def check(name, ok, got=""):
    OK[0 if ok else 1] += 1
    print(("  ok    " if ok else "  FAIL  ") + name + ("" if ok else "  (" + str(got)[:600] + ")"))


def refused(fn):
    try:
        fn()
    except (ValueError, RuntimeError) as e:
        return str(e)
    return ""


def until(fn, s=10):
    end = time.time() + s
    while time.time() < end:
        if fn():
            return True
        time.sleep(0.05)
    return False


kit = Path(tempfile.mkdtemp(prefix="fetch-stop-"))
(kit / "heresy").mkdir()
(kit / "heresy" / "hf-channels.tsv").write_text("# name\tkind\turl\tweight\nm\tendpoint\thttps://mirror.example/path\t0\n", encoding="utf-8")


def script(body):
    (kit / "heresy" / "fetch-heresy.sh").write_text("#!/bin/bash\n" + body + "\n", encoding="utf-8")


def alive(pid):
    try:
        os.kill(pid, 0)
        return "Z" not in Path(f"/proc/{pid}/stat").read_text().split(")")[-1].split()[0] if Path("/proc").is_dir() else True
    except OSError:
        return False


NET, asked = {"up": True}, []


def connect(addr, timeout=None, **k):
    asked.append(addr[0])
    if not NET["up"] or addr[0] in NET.get("shut", ()):
        raise OSError(101, "Network is unreachable")
    return type("S", (), {"close": lambda self: None})()


for k in ("HTTPS_PROXY", "https_proxy", "ALL_PROXY", "all_proxy", "HF_ENDPOINT"):
    os.environ.pop(k, None)
real, socket.create_connection = socket.create_connection, connect
try:
    print("no network")
    script("echo never; sleep 60")
    NET["up"] = False
    t = time.time()
    no = refused(lambda: W.fetch(kit, {"part": "whisper"}))
    check("refused at once, in words; nothing is started", no == W.NO_NET and time.time() - t < 3 and not W.running() and not W.JOB, no)
    check("everyone who gives models was asked: Hugging Face, the second channels, GitHub", set(asked) == {"huggingface.co", "mirror.example", "github.com"}, asked)
    NET.update(up=True, shut=("huggingface.co", "github.com"))
    check("one of them is enough: Hugging Face is shut in some countries, the mirror is not", W._net(kit))
    NET.update(up=False, shut=())
    os.environ["HTTPS_PROXY"] = "http://127.0.0.1:1"
    check("behind a proxy it is not judged", W._net(kit))
    os.environ.pop("HTTPS_PROXY")

    print("Stop")
    NET["up"] = True
    check("with nothing under way it says so", "nothing is being fetched" in refused(lambda: W.stop(kit)))
    script("echo 'fetching a.bin'; sleep 300 & echo $! > pid; echo half > a.part; wait")
    W.fetch(kit, {"part": "extras"})
    until(lambda: (kit / "pid").is_file() and (kit / "a.part").is_file())
    child = int((kit / "pid").read_text())
    check("a test page stops nothing", "test page" in refused(lambda: W.stop(kit, "claude")) and W.running())
    W.stop(kit)
    check("the run ends within seconds, with what it had started", until(lambda: not W.running()) and until(lambda: not alive(child)), W.JOB)
    check("said as his own stop, no failure's words, and no check after it", W.JOB.get("stopped") is True and W.JOB["lines"][-1].startswith("stopped by you") and not any("check" in x for x in W.JOB["lines"]), W.JOB["lines"])
    check("what came stays", (kit / "a.part").is_file())
    script("trap '' TERM; echo deaf; sleep 300 & echo $! > pid2; while :; do sleep 0.2; done")
    W.fetch(kit, {"part": "extras"})
    until(lambda: (kit / "pid2").is_file())
    W.stop(kit)
    check("one that does not listen is ended all the same", until(lambda: not W.running(), 14))
    script("echo \"run $*\" >> ran; sleep 0.6")
    W.tiers = lambda k: [{"id": "artist", "label": "Artist", "why": "", "need": 1, "items": [{"extra": "qwen", "variant": "2512-q4", "here": False}, {"extra": "artwork", "variant": "all", "here": False}]}]
    W.fetch(kit, {"tier": "artist"})
    until(lambda: (kit / "ran").is_file())
    W.stop(kit)
    until(lambda: not W.running())
    time.sleep(0.8)
    check("a tier stopped at its first item does not begin the second", (kit / "ran").read_text().count("run") == 1, (kit / "ran").read_text())
    script("sleep 0.2; echo '#sum'; exit 0")
    W.check(kit)
    until(lambda: not W.running())
    check("the next run knows nothing of the stop", W.JOB["status"] == "done" and not W.JOB.get("stopped"), W.JOB)

    print("the network goes on the way")
    script("echo 'fetched a.bin'; echo '          failed once (offline); once more in 30 s'; sleep 0.3; echo '          failed once (offline); once more in 30 s'; sleep 300")
    go = W._reach
    W._reach = lambda k: NET.update(up=False)
    W.fetch(kit, {"part": "extras"})
    W._reach = go
    check("two files in a row failed with no network: the run ends and says why", until(lambda: not W.running()) and W.JOB.get("stopped") and "does not answer any more" in W.JOB["lines"][-1], W.JOB)
    script("echo '          failed once (HTTP 500)'; sleep 0.2; echo '          failed once (HTTP 500)'; echo went on")
    NET["up"] = True
    W.fetch(kit, {"part": "extras"})
    until(lambda: not W.running())
    check("a server's own failures with the network there end nothing", "went on" in W.JOB["lines"] and not W.JOB.get("stopped"), W.JOB["lines"])
finally:
    socket.create_connection = real
    import shutil
    shutil.rmtree(kit, ignore_errors=True)
print(f"\ntest_fetch_stop_3574  {OK[0]} ok, {OK[1]} failed")
sys.exit(1 if OK[1] else 0)
