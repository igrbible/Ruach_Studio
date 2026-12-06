"""G9-4: previews at checkpoints (lab/save_preview.py, training.py's watcher and chips) against a stand-in Studio: the lab's API and the
engine's /props on a free port, nothing sung. Run: .venv/bin/python lab/test_save_preview_g94.py"""
import json
import struct
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import save_preview as SP  # noqa: E402
import training  # noqa: E402

bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:400] + ")"))
    if not ok:
        bad.append(what)


STUDIO = {"model": "YuE2-RS-FTW-4.6B-Q8_0.gguf", "songs": [], "polls": {}, "refuse": None, "jobs": 0}


class Stand(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def answer(self, code, obj):
        b = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        if self.path == "/health":
            return self.answer(200, {"status": "ok"})
        if self.path == "/props":
            return self.answer(200, {"model": "/models/engine/yue2/" + STUDIO["model"]})
        if self.path.startswith("/api/v1/jobs/"):
            j = self.path.rsplit("/", 1)[1]
            if j == "gone":
                return self.answer(404, {"error": "no such job"})
            if STUDIO.get("hold"):
                return self.answer(200, {"status": "queued", "takes": []})
            n = STUDIO["polls"][j] = STUDIO["polls"].get(j, 0) + 1
            st = "queued" if n == 1 else "running" if n == 2 else "done"
            return self.answer(200, {"status": st, "takes": [f"20261204-preview-{j}"] if st == "done" else []})
        self.answer(404, {"error": "?"})

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
        if self.path == "/api/v1/songs":
            if STUDIO["refuse"]:
                return self.answer(400, {"error": STUDIO["refuse"]})
            STUDIO["songs"].append(body)
            STUDIO["jobs"] += 1
            return self.answer(202, {"job": f"j{STUDIO['jobs']}", "poll": f"/api/v1/jobs/j{STUDIO['jobs']}"})
        self.answer(404, {"error": "?"})


srv = ThreadingHTTPServer(("127.0.0.1", 0), Stand)
threading.Thread(target=srv.serve_forever, daemon=True).start()
SP.LAB = SP.ENGINE = f"http://127.0.0.1:{srv.server_address[1]}"
SP.POLL_S = 0.02


def adapter(p, layers, meta):
    p.parent.mkdir(parents=True, exist_ok=True)
    head, off = {"__metadata__": meta}, 0
    for i in range(layers):
        for ab in ("lora_A", "lora_B"):
            head[f"base_model.model.model.layers.{i}.self_attn.q_proj.{ab}.weight"] = {"dtype": "F32", "shape": [1], "data_offsets": [off, off + 4]}
            off += 4
    b = json.dumps(head).encode()
    p.write_bytes(struct.pack("<Q", len(b)) + b + b"\0" * off)


def gguf_cfg(p, layers):
    p.parent.mkdir(parents=True, exist_ok=True)
    k, v = b"yue2.config_json", json.dumps({"num_hidden_layers": layers}).encode()
    p.write_bytes(b"GGUF" + struct.pack("<I", 3) + struct.pack("<QQ", 0, 1) + struct.pack("<Q", len(k)) + k + struct.pack("<I", 8) + struct.pack("<Q", len(v)) + v)


kit = Path(tempfile.mkdtemp())
P = training.paths(kit)
(P["prepared"] / "set1").mkdir(parents=True)
(P["prepared"] / "set1" / "dataset.json").write_text(json.dumps({"style": "the set's style", "tracks": [{"stem": "001"}, {"stem": "002"}]}), encoding="utf-8")
(P["prepared"] / "set1" / "001.txt").write_text("voice-x, warm baritone, acoustic guitar\n", encoding="utf-8")
gguf_cfg(training.studio_paths.engine_gguf("YuE2-RS-FTW-4.6B-Q8_0.gguf", kit) if hasattr(training.studio_paths, "engine_gguf") else kit / "x.gguf", 38)
gguf_cfg(training.studio_paths.engine_gguf("YuE2-3B-Q8_0.gguf", kit), 28)
d = P["runs"] / "run1"
(d / "output" / "run1").mkdir(parents=True)
(d / "run.json").write_text(json.dumps({"name": "run1", "dataset": "set1", "tracks": 4, "status": "running", "options": {"preview_saves": True, "steps_per_epoch": 4}}), encoding="utf-8")
FTW = {"studio": "Ruach Studio", "base_model": "YuE2-RS-FTW-4.6B"}
adapter(d / "output" / "run1" / "run1_000000004.safetensors", 38, FTW)

check("off by default: the lab's option is False, and a run's saves carry no preview without previews.json", training.DEFAULTS.get("preview_saves") is False
      and "preview" not in training.checkpoints(kit, "run1", d)[0])
src = (HERE / "training.py").read_text(encoding="utf-8")
w = src[src.index("def _watch(kit, run):"):src.index("_ADOPT = ")]
check("the watcher ticks only when the run's option is on (while it runs and once at its end)", w.count('if (meta.get("options") or {}).get("preview_saves"):') == 2
      and w.count("save_preview.tick(") == 2, w.count("save_preview.tick("))

n = SP.tick(kit, "run1", d, training.checkpoints(kit, "run1", d), training.publish, wait=True)
pv = SP.read(d)
body = STUDIO["songs"][0] if STUDIO["songs"] else {}
check("one save, one preview: sung through the lab's API, its take on the save", n == 1 and len(STUDIO["songs"]) == 1
      and pv.get("output/run1/run1_000000004.safetensors", {}).get("status") == "done" and pv["output/run1/run1_000000004.safetensors"].get("take") == "20261204-preview-j1", pv)
check("  the request: 20 s, at least 20 s, Direct, the save at 1/1 from loras/ (published there), fixed seeds, the set's caption, instrumental, a workspace of its own, its title",
      body.get("duration") == 20 and body.get("min_seconds") == 20 and body.get("mode") == "direct" and body.get("loras") == [{"id": "run1/run1-e001.safetensors", "ar": 1.0, "nar": 1.0}]
      and (P["loras"] / "run1" / "run1-e001.safetensors").is_file() and body.get("music_seed") == SP.SEED and body.get("sound_seed") == SP.SEED
      and body.get("style") == "voice-x, warm baritone, acoustic guitar" and body.get("instrumental") is True and "lyrics" not in body
      and body.get("workspace") == "Trainer previews / run1" and body.get("title") == "Preview · run1 · e1", body)
ck = training.checkpoints(kit, "run1", d)[0]
check("the save's chip gets its preview (status, take, model) from checkpoints()", ck.get("preview", {}).get("status") == "done" and ck["preview"].get("take") == "20261204-preview-j1"
      and ck["preview"].get("model") == "YuE2-RS-FTW-4.6B", ck)

adapter(d / "output" / "run1" / "run1_000000008.safetensors", 38, FTW)
(P["prepared"] / "set1" / "001.txt").write_text("voice-x, warm baritone\n[Verse]\nla la la\n", encoding="utf-8")
SP.tick(kit, "run1", d, training.checkpoints(kit, "run1", d), training.publish, wait=True)
check("a second save: only it is sung (the first is not asked again), the same seeds, the caption's lyrics now sent as lyrics", len(STUDIO["songs"]) == 2
      and STUDIO["songs"][1]["loras"][0]["id"] == "run1/run1-e002.safetensors" and STUDIO["songs"][1]["music_seed"] == SP.SEED and STUDIO["songs"][1].get("lyrics") == "[Verse]\nla la la"
      and "instrumental" not in STUDIO["songs"][1], STUDIO["songs"][1:])
check("  nothing new: a tick asks nothing", SP.tick(kit, "run1", d, training.checkpoints(kit, "run1", d), training.publish, wait=True) == 0 and len(STUDIO["songs"]) == 2)

# another model in the Studio than the run's line: not sung, said why
STUDIO["model"] = "YuE2-3B-Q8_0.gguf"
adapter(d / "output" / "run1" / "run1_000000012.safetensors", 38, FTW)
SP.tick(kit, "run1", d, training.checkpoints(kit, "run1", d), training.publish, wait=True)
r3 = SP.read(d).get("output/run1/run1_000000012.safetensors", {})
check("the Studio on YuE2 (28 layers) and the run on the 4.6B: the save is not sung, its chip says why in words", len(STUDIO["songs"]) == 2 and r3.get("status") == "skipped"
      and "the Studio sings on YuE2" in r3.get("why", "") and "trained on another model" in r3.get("why", ""), r3)
check("  (the verifier of 04.12) its why also as [the sentence, its value] for the page to translate, and the save not put into loras/ (the Musician's list grows only by saves sung)",
      r3.get("said") == ["the Studio sings on {0}, and this run was trained on another model: a preview there would not be this save's sound", "YuE2"]
      and not (P["loras"] / "run1" / "run1-e003.safetensors").exists(), (r3, sorted(x.name for x in (P["loras"] / "run1").iterdir())))

# the Studio refuses: said in its words
STUDIO["model"], STUDIO["refuse"] = "YuE2-RS-FTW-4.6B-Q8_0.gguf", "the engine refused: unknown decoder (see /props vaes)"
adapter(d / "output" / "run1" / "run1_000000016.safetensors", 38, FTW)
SP.tick(kit, "run1", d, training.checkpoints(kit, "run1", d), training.publish, wait=True)
r4 = SP.read(d).get("output/run1/run1_000000016.safetensors", {})
check("the Studio refuses the preview: failed, in the Studio's words", r4.get("status") == "failed" and "unknown decoder" in r4.get("why", "")
      and r4.get("said") == ["the Studio refused the preview: {0}", "the engine refused: unknown decoder (see /props vaes)"], r4)
STUDIO["refuse"] = None

# a lab that restarted mid-way: a job left queued is watched on, one left waiting is sung, a job the Studio forgot is said
pvs = SP.read(d)
pvs["output/run1/run1_000000004.safetensors"] = {"status": "queued", "job": "j77"}
pvs["output/run1/run1_000000008.safetensors"] = {"status": "singing", "job": "gone"}
adapter(d / "output" / "run1" / "run1_000000020.safetensors", 38, FTW)
pvs["output/run1/run1_000000020.safetensors"] = {"status": "waiting"}
SP._file(d).write_text(json.dumps(pvs), encoding="utf-8")
SP.tick(kit, "run1", d, training.checkpoints(kit, "run1", d), training.publish, wait=True)
pvs = SP.read(d)
check("after a restart: a queued job watched to its take, a waiting save sung, a job the Studio forgot said so", pvs["output/run1/run1_000000004.safetensors"].get("take") == "20261204-preview-j77"
      and pvs["output/run1/run1_000000020.safetensors"].get("status") == "done" and len(STUDIO["songs"]) == 3
      and pvs["output/run1/run1_000000008.safetensors"].get("status") == "failed" and "no longer knows this job" in pvs["output/run1/run1_000000008.safetensors"].get("why", ""), pvs)

# the verifier of 04.12: a save that comes while an earlier save's preview waits in the Studio's queue, and the run ends before that preview is
# sung: the run's last tick (refused as busy before) leaves the save «waiting» for that preview's thread, which sings it when it is through
import time  # noqa: E402
d2 = P["runs"] / "run2"
(d2 / "output" / "run2").mkdir(parents=True)
(d2 / "run.json").write_text(json.dumps({"name": "run2", "dataset": "set1", "tracks": 4, "status": "running", "options": {"preview_saves": True, "steps_per_epoch": 4}}), encoding="utf-8")
adapter(d2 / "output" / "run2" / "run2_000000004.safetensors", 38, FTW)
STUDIO["hold"] = True
n_songs = len(STUDIO["songs"])
SP.tick(kit, "run2", d2, training.checkpoints(kit, "run2", d2), training.publish)
for _ in range(200):
    if SP.read(d2).get("output/run2/run2_000000004.safetensors", {}).get("status") == "queued":
        break
    time.sleep(0.02)
adapter(d2 / "output" / "run2" / "run2_000000008.safetensors", 38, FTW)
last = SP.tick(kit, "run2", d2, training.checkpoints(kit, "run2", d2), training.publish)    # the watcher's tick after the run's end
mid = SP.read(d2).get("output/run2/run2_000000008.safetensors", {})
STUDIO["hold"] = False
for _ in range(300):
    pv2 = SP.read(d2)
    if all((pv2.get(f) or {}).get("status") == "done" for f in ("output/run2/run2_000000004.safetensors", "output/run2/run2_000000008.safetensors")):
        break
    time.sleep(0.02)
pv2 = SP.read(d2)
sung2 = [b["loras"][0]["id"] for b in STUDIO["songs"][n_songs:]]
check("the run's last save, ticked while the save before it waits in the Studio's queue: marked waiting at once, then sung after it (both done, in order)",
      last == 1 and mid.get("status") == "waiting" and sung2 == ["run2/run2-e001.safetensors", "run2/run2-e002.safetensors"]
      and pv2["output/run2/run2_000000008.safetensors"].get("status") == "done" and str(d2) not in SP._BUSY and str(d2) not in SP._PENDING, (last, mid, sung2, pv2))

# an ended run's preview left half-way (the lab restarted after the run's end: no watcher ticks it): taken up at the lab's start; a run with
# the option off is not touched
d3 = P["runs"] / "run3"
(d3 / "output" / "run3").mkdir(parents=True)
(d3 / "run.json").write_text(json.dumps({"name": "run3", "dataset": "set1", "tracks": 4, "status": "done", "options": {"preview_saves": True, "steps_per_epoch": 4}}), encoding="utf-8")
adapter(d3 / "output" / "run3" / "run3_000000004.safetensors", 38, FTW)
SP._file(d3).write_text(json.dumps({"output/run3/run3_000000004.safetensors": {"status": "waiting"}}), encoding="utf-8")
d4 = P["runs"] / "run4"
(d4 / "output" / "run4").mkdir(parents=True)
(d4 / "run.json").write_text(json.dumps({"name": "run4", "dataset": "set1", "tracks": 4, "status": "done", "options": {"steps_per_epoch": 4}}), encoding="utf-8")
adapter(d4 / "output" / "run4" / "run4_000000004.safetensors", 38, FTW)
SP._file(d4).write_text(json.dumps({"output/run4/run4_000000004.safetensors": {"status": "waiting"}}), encoding="utf-8")
n_songs = len(STUDIO["songs"])
got = SP.resume(kit, P["runs"], training.checkpoints, training.publish, wait_s=5, wait=True)
check("at the lab's start an ended run's save left waiting is sung; one of a run with the option off is not; running runs are left to their watcher",
      got == 1 and SP.read(d3)["output/run3/run3_000000004.safetensors"].get("status") == "done" and SP.read(d4)["output/run4/run4_000000004.safetensors"].get("status") == "waiting"
      and [b["loras"][0]["id"] for b in STUDIO["songs"][n_songs:]] == ["run3/run3-e001.safetensors"], (got, SP.read(d3), SP.read(d4)))
src2 = (HERE / "training.py").read_text(encoding="utf-8")
r = src2[src2.index("def resume(kit):"):src2.index("def run_cards(")]
check("  training.resume hands the ended runs to save_preview.resume", "save_preview.resume(kit, P[\"runs\"], checkpoints, publish)" in r, r[-300:])

# the run's end and a save's preview publishing the same save at once: the one made meanwhile is kept, no second full copy
d5 = P["runs"] / "run5"
(d5 / "output" / "run5").mkdir(parents=True)
(d5 / "run.json").write_text(json.dumps({"name": "run5", "dataset": "set1", "tracks": 4, "status": "done", "options": {"steps_per_epoch": 4}}), encoding="utf-8")
adapter(d5 / "output" / "run5" / "run5_000000004.safetensors", 38, FTW)
real_link = training.os.link


def racing_link(a, b):                                   # the other publisher wins between exists() and link()
    real_link(a, b)
    raise FileExistsError(b)


training.os.link = racing_link
try:
    got5 = training.publish(kit, "run5", "output/run5/run5_000000004.safetensors")
finally:
    training.os.link = real_link
t5 = P["loras"] / "run5" / "run5-e001.safetensors"
check("two publishes of one save at once: the loser keeps the winner's hard link (no copy beside it)", got5.get("lora") == "run5/run5-e001.safetensors" and t5.is_file()
      and t5.stat().st_ino == (d5 / "output" / "run5" / "run5_000000004.safetensors").stat().st_ino, (got5, t5.stat().st_nlink if t5.exists() else None))
srv.shutdown()
print("test_save_preview_g94: " + ("all passed" if not bad else f"{len(bad)} FAILED"))
sys.exit(1 if bad else 0)
