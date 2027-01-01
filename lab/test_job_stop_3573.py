"""HERESY 3573 (the audit of 28.12.2026: A-04, A-43, A-44, A-92): every job of the lab can be stopped, waiting or running, by its key (POST /jobs/stop), and a
stopped one never starts; a chain stopped while its step stands in the queue takes that step with it; one press is one job; a remaster's impossible numbers
are refused before the start. The jobs' programs are stand-ins that sleep; no card, no model, nothing of the Studio's.
    python3 lab/test_job_stop_3573.py"""
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
import wave
from pathlib import Path

if not os.path.isdir("/proc/self"):
    print("skipped: its stand-ins are a shell's, told apart by /proc (Linux)")
    sys.exit(0)
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
os.environ["CUDA_VISIBLE_DEVICES"] = ""
spec = importlib.util.spec_from_file_location("lab_under_test", HERE / "lab.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)
import cards_busy  # noqa: E402
import winx  # noqa: E402

bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:400] + ")"))
    if not ok:
        bad.append(what)


def until(fn, secs=12):
    t0 = time.time()
    while time.time() - t0 < secs:
        if fn():
            return True
        time.sleep(0.05)
    return False


TMP = Path(tempfile.mkdtemp(prefix="job-stop-3573-"))
lab.OUTPUTS = TMP
lab.ACT_FILE = TMP / "lab-activity.jsonl"
lab.PACE_FILE = TMP / "pace.json"
lab.ACT["lines"].clear()
cards_busy.H["outputs"] = TMP


def take(name, secs=2.0):
    d = TMP / name
    (d / "derived").mkdir(parents=True, exist_ok=True)
    (d / "request.json").write_text("{}", encoding="utf-8")
    with wave.open(str(d / "audio.wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(8000)
        w.writeframes(b"\0\0" * int(8000 * secs))
    return d


take("t1"), take("t2")
# a stand-in for the lab's Python: any script of the lab sleeps, in a child of its own as ffmpeg under a job does, and says which one began
FAKE = TMP / "fakepy.sh"
FAKE.write_text(f"#!/bin/bash\necho \"$(basename \"$1\")\" >> {TMP}/began\necho $$ >> {TMP}/pids\nsleep 60 & echo $! >> {TMP}/pids\nwait\n", encoding="utf-8")
FAKE.chmod(0o755)
lab.LAB_PY = FAKE
lab.need_stems = lab.need_torch = lambda *a, **k: None
lab.torch_sees_cards = lambda: False
lab.job_ceiling = lambda: (0, False)


def began():
    try:
        return (TMP / "began").read_text(encoding="utf-8").split()
    except OSError:
        return []


def alive():
    out = []
    for p in (TMP / "pids").read_text(encoding="utf-8").split() if (TMP / "pids").is_file() else []:
        try:
            if Path(f"/proc/{p}/stat").read_text(encoding="utf-8").rsplit(")", 1)[-1].split()[0] != "Z":
                out.append(int(p))
        except OSError:
            pass
    return out


def fresh():
    for f in ("began", "pids"):
        (TMP / f).unlink(missing_ok=True)
    lab.jobs.clear()


def parts(name="t1"):
    return [p.name for p in (TMP / name / "derived").glob("*.part")]


# ── a running one, from the queue or the strip: its tool ended with what it started, nothing half made, told as a stop and not as a failure
RUN = {"stems": lambda: ("stems:t1:vocals", lab.stems_async("t1", "vocals")), "upscale": lambda: ("upscale:t1:", lab.upscale_async("t1", "normal")),
       "remaster": lambda: ("remaster:t1:", lab.remaster_async("t1", "{}")), "debuzz": lambda: ("debuzz:t1:", lab.debuzz_async("t1")),
       "gate": lambda: ("gate:t1:", lab.gate_async("t1")), "inspect": lambda: ("inspect:t1", lab.inspect_async("t1")),
       "textend": lambda: ("textend:t1", lab.textend_async("t1"))}
for kind, start in RUN.items():
    fresh()
    key, r = start()
    key = key + r["id"] if key.endswith(":") else key
    ok = until(lambda: len(alive()) == 2)
    row = next((x for x in lab.act_now() if x["key"] == key), {})
    out = lab.job_stop(key) if ok else {}
    dead = until(lambda: not alive() and lab.jobs.get(key, {}).get("status") == "failed")
    job = lab.jobs.get(key, {})
    check(f"{kind}: shown running by its key, stopped by it, its program and its child ended", ok and row.get("status") == "running" and out.get("was") == "running" and dead,
          (ok, row, out, alive(), job))
    check(f"  «{lab.STOPPED}», nothing half made left", job.get("error") == lab.STOPPED and until(lambda: not parts(), 3) and "busy" not in job, (job, parts()))
lab.act_look()
said = [l[1] for l in lab.ACT["lines"]]
check("the activity says each stopped once, and none FAILED or done", sum(lab.STOPPED in x for x in said) == len(RUN) and not any("FAILED" in x or "· done" in x for x in said), said)
fresh()
r = lab.remaster_async("t1", "{}")
until(lambda: alive())
lab.job_stop("remaster:t1:" + r["id"])
until(lambda: lab.jobs.get("remaster:t1:" + r["id"], {}).get("status") == "failed")
k2 = "stems:t1:vocals"
lab.jobs.clear()
lab.heavy.acquire()
lab.stems_async("t1", "vocals")
lab.job_stop(k2)
told = lab.stems_async("t1", "vocals")                  # the page that watches it looks with the very request that starts it
check("a stopped one is told as stopped to the page that watches it, not begun anew by that look", told.get("status") == "failed" and told.get("error") == lab.OFF_QUEUE, told)
check("  the press after it is a press again", lab.stems_async("t1", "vocals").get("status") == "queued", lab.jobs.get(k2))
lab.job_stop(k2)
lab.heavy.release()
lab.jobs.clear()
r = {"id": r["id"]}
lab.jobs["remaster:t1:" + r["id"]] = {"status": "failed", "error": lab.STOPPED, "cancel": True, "ended": time.time() - lab.STOPPED_KEPT_S - 1}
lab.act_look()
check("a stopped one nobody asked about leaves the table: the next press starts anew", "remaster:t1:" + r["id"] not in lab.jobs, dict(lab.jobs))

# ── those with a Stop of their own are reached by the same key: a DAW mix, the guard of instrumentals, the listener, a training
fresh()
mix = {"status": "running", "started": time.time(), "kind": "daw", "id": "daw-x"}
lab.jobs["daw:t1:daw-x"] = mix
lab._spawn(lambda: subprocess.run([str(FAKE), "daw_job.py"]), mix)
until(lambda: len(alive()) == 2)
out = lab.job_stop("daw:t1:daw-x")
check("a DAW mix by its key: its program and what it started ended", out["was"] == "running" and mix.get("stop") and until(lambda: not alive()), (out, alive()))
import voiceguard  # noqa: E402
voiceguard.QUEUE["t1"] = time.time()
lab.jobs["voice:t1"] = {"status": "running", "started": time.time(), "kind": "voice"}
check("the guard of instrumentals: the take let go, not begun again by itself", lab.job_stop("voice:t1")["stopped"] == "voice:t1" and "t1" not in voiceguard.QUEUE, voiceguard.QUEUE)
for key in ("listen:none", "train:no-such-run"):
    try:
        lab.job_stop(key)
        said = "taken"
    except (FileNotFoundError, ValueError) as e:
        said = str(e)
    check(f"{key}: nothing runs, said so", said != "taken" and said, said)

# ── one that waits, for the processor's turn or the heavy one: off the queue at once, and it never starts
for lock, what, start in ((lab.cpu, "the processor's turn", lambda: ("debuzz:t1:", lab.debuzz_async("t1"))), (lab.heavy, "the heavy turn", lambda: ("stems:t1:vocals", lab.stems_async("t1", "vocals")))):
    fresh()
    n0 = threading.active_count()
    lock.acquire()
    key, r = start()
    key = key + r["id"] if key.endswith(":") else key
    time.sleep(0.3)
    was = lab.jobs[key]["status"]
    out = lab.job_stop(key)
    left = until(lambda: threading.active_count() <= n0, 4)   # it leaves the line now, not when the turn comes
    lock.release()
    time.sleep(1.2)
    check(f"waiting for {what}: off the queue, out of the line at once, and never begun", was == "queued" and out["was"] == "queued" and left and not began() and lab.jobs[key]["error"] == lab.OFF_QUEUE,
          (was, out, left, began(), lab.jobs.get(key)))
try:
    lab.job_stop("stems:t1:vocals")
    refused = "no refusal"
except FileNotFoundError as e:
    refused = str(e)
check("one that has ended is refused with a word", "ended already" in refused, refused)

# ── A-04: the chain stopped while its step stands in the queue: the step goes off the queue with it
fresh()
lab.heavy.acquire()
lab.chain_async("t1", {"pipeline": [{"step": "stems", "mode": "vocals"}]})
until(lambda: lab.jobs.get("stems:t1:vocals", {}).get("status") == "queued")
out = lab.chain_stop("t1")
gone = lab.jobs.failed_since("stems:t1:vocals", 0)
again = lab.stems_async("t1", "vocals")                  # the hand that stopped the way presses Stems at once: a new job, not the old one's word
lab.job_stop("stems:t1:vocals")
stopped = until(lambda: lab.CHAINS["t1"]["status"] == "stopped", 6)
lab.heavy.release()
time.sleep(1.5)
check("a chain stopped while its step waits: the step is off the queue with it and never starts", out["ok"] and gone == lab.OFF_QUEUE and stopped and not began() and not alive(),
      (out, gone, lab.CHAINS["t1"].get("status"), began()))
check("  the same step asked at once is a new job", again.get("status") == "queued", again)
check("  the chain and its step say stopped, not failed", lab.CHAINS["t1"]["steps"][-1]["status"] == "stopped" and not lab.CHAINS["t1"].get("error"), lab.CHAINS["t1"])
check("  nothing of the chain is kept", not lab.OWN_JOBS and not lab.STOPS, (lab.OWN_JOBS, lab.STOPS))
fresh()
lab.chain_async("t2", {"pipeline": [{"step": "stems", "mode": "vocals"}]})
until(lambda: len(alive()) == 2)
lab.job_stop("stems:t2:vocals")
check("a chain's running step stopped from the strip: the chain is stopped, not failed", until(lambda: lab.CHAINS["t2"]["status"] == "stopped" and not alive()), lab.CHAINS["t2"])
# a step asked for in the very moment the chain stops
fresh()
lab.STOPS.add("chain:t2")
lab._TL.owner = "chain:t2"
r = lab.debuzz_async("t2")
lab._TL.owner = None
time.sleep(1)
lab.STOPS.discard("chain:t2")
lab.OWN_JOBS.clear()
check("a step begun as the chain stops is off the queue too", lab.jobs["debuzz:t2:" + r["id"]].get("cancel") and not began(), (lab.jobs, began()))

# ── a job that asks for others: they go with it
fresh()
lab.midi_async = lambda *a, **k: (_ for _ in ()).throw(AssertionError("not reached"))
par, seen = {"status": "running", "kind": "midi"}, []


def outer():
    lab._spawn(lambda: seen.append(getattr(lab._TL, "jobs", ())), {"status": "queued"})


lab._spawn(outer, par)
until(lambda: seen)
check("a job's own jobs know the one that asked", seen and seen[0][0] is par and len(seen[0]) == 2, seen)

# ── A-44: one press, one job, for every step that makes a new version each time
fresh()
lab.heavy.acquire(), lab.cpu.acquire()
TWICE = {"remaster": lambda x="{}": lab.remaster_async("t1", x), "debuzz": lambda x=0.8: lab.debuzz_async("t1", "", x), "upscale": lambda x="normal": lab.upscale_async("t1", x),
         "gate": lambda x=4: lab.gate_async("t1", "", {"drive_db": x})}
OTHER = {"remaster": '{"lufs": -12}', "debuzz": 0.5, "upscale": "high", "gate": 7}
for kind, go in TWICE.items():
    a, b, c = go(), go(), go(OTHER[kind])
    check(f"{kind}: pressed twice, one job, and the second press is told so; another setting is another job", a["id"] == b["id"] and b.get("again") and not a.get("again") and c["id"] != a["id"],
          (a, b, c))
got = []
ts = [threading.Thread(target=lambda: got.append(lab.debuzz_async("t2")["id"])) for _ in range(8)]
[t.start() for t in ts], [t.join() for t in ts]
check("eight at the same moment: one job", len(set(got)) == 1, got)
for k in list(lab.jobs):
    lab.job_stop(k)
d = lab.debuzz_async("t1")
check("after a stop the same press is a new job", not d.get("again") and lab.jobs["debuzz:t1:" + d["id"]]["status"] == "queued", d)
lab.job_stop("debuzz:t1:" + d["id"])
lab.heavy.release(), lab.cpu.release()
src = (HERE / "lab.py").read_text(encoding="utf-8")
for m in re.finditer(r"\ndef (\w+)\([^\n]*\n(.*?)(?=\ndef |\nclass )", src, re.S):
    if "_new_did(name, " in m.group(2):
        check(f"{m.group(1)}: a new version each time, so asked through one_job", "one_job(name" in m.group(2))

# ── every job's thread knows its job: a new kind that forgets it cannot be stopped
for m in re.finditer(r"\ndef (\w+)\([^\n]*\n(.*?)(?=\ndef |\nclass )", src, re.S):
    if m.group(1) != "one_job" and (re.search(r"^ +(?:job = )?jobs\[\w+\] = ", m.group(2), re.M) or "one_job(name" in m.group(2)):
        check(f"{m.group(1)}: its thread is told its job", re.search(r"_spawn\(work, job\b", m.group(2)), m.group(1))
check("no job writes its own failure past job_failed (a stop would read as one)", not re.search(r'job\.update\(status="failed", error=str\(e\)', re.sub(r"def job_failed.*?\n\n\n", "", src, flags=re.S)))

# ── A-92: the remaster's numbers, before the start
fresh()
for cfg, word in (({"trim_start": 20}, "Trim start"), ({"trim_start": 1.5, "trim_end": 1}, "Trim end"), ({"lufs": -200}, "loudness"), ({"tp": 3}, "true peak"), ({"fade": -1}, "fade"),
                  ({"lufs": "loud"}, "a number"), ({"levels": {"drums": 90}}, "drums"), ({"trim_start": float("nan")}, "Trim start")):
    try:
        lab.remaster_async("t1", json.dumps(cfg))
        said = "taken"
    except ValueError as e:
        said = str(e)
    check(f"remaster {cfg}: refused with a word, nothing queued", word in said and not lab.jobs, (said, dict(lab.jobs)))
try:
    lab.chain_async("t1", {"pipeline": [{"step": "debuzz", "strength": 0.8}, {"step": "remaster", "settings": {"trim_start": 20}}]})
    said = "taken"
except ValueError as e:
    said = str(e)
check("a way whose remaster cannot be is refused before its first step", "Trim start" in said and not lab.jobs, said)

# ── the tree ended, on a process of our own group, and never our own group
p = subprocess.Popen(["bash", "-c", "sleep 60 & sleep 60"])
time.sleep(0.3)
kids = winx.tree_of(p.pid)
left = winx.end_tree(p.pid)
p.wait(5)
check("winx.end_tree: a process without a group of its own ended with what it started", len(kids) >= 1 and until(lambda: not any(winx._stat(k)[:1] not in ([], ["Z"]) for k in kids)), (kids, left))

for k in list(lab.jobs):
    lab.jobs.pop(k)
time.sleep(0.5)
for p in alive():
    os.kill(p, 9)
import shutil  # noqa: E402
shutil.rmtree(TMP, ignore_errors=True)
print("all good" if not bad else f"{len(bad)} failed: {bad}")
sys.exit(bool(bad))
