"""HERESY 3533: measure_small.sh's own work; see there."""
import argparse
import glob
import json
import os
import shutil
import struct
import subprocess
import sys
import threading
import time
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--studio", required=True)
ap.add_argument("--lab")
ap.add_argument("--gpu", type=int, required=True)
ap.add_argument("--only", default="stems,upscale,chain,song")
ap.add_argument("--minutes", type=float, default=55)
ap.add_argument("--seconds", type=int, default=300, help="the length of the song split and decoded")
ap.add_argument("--apply", action="store_true")
ap.add_argument("--plan", action="store_true")
a = ap.parse_args()
STUDIO, LAB, G = Path(a.studio).resolve(), Path(a.lab or Path(a.studio) / "lab").resolve(), str(a.gpu)
ONLY, began = set(a.only.split(",")), time.time()
CAPS = {"8 GB": 7000, "6 GB": 5000}                     # MB: what such a card gives with a Windows desktop on it
CONTEXT = 500                                          # MB of CUDA's own share, outside torch's count
FREE = 600                                             # MB on the card that still count as empty
OUT = STUDIO / "tmp" / time.strftime("measure-small-%Y%m%d-%H%M")
KIT, PY = OUT / "kit", str(STUDIO / ".venv" / "bin" / "python")
ENV = dict(os.environ, CUDA_DEVICE_ORDER="PCI_BUS_ID", CUDA_VISIBLE_DEVICES=G, OMP_NUM_THREADS="6", MKL_NUM_THREADS="6", HF_HUB_OFFLINE="1")
ENV.pop("LD_LIBRARY_PATH", None)
RESULTS = []


def smi(*q):
    return subprocess.run(["nvidia-smi", "-i", G, *q, "--format=csv,noheader,nounits"], capture_output=True, text=True, check=True, timeout=30).stdout


def apps():
    return [(int(p), int(m)) for p, m in (x.split(",") for x in smi("--query-compute-apps=pid,used_memory").splitlines() if x.strip()) if m.strip().isdigit()]


class Peak:
    """the largest memory one pid (or a child of it) held, by nvidia-smi, five looks a second"""
    def __init__(self, pid):
        self.pid, self.mb, self.on = pid, 0, True
        self.t = threading.Thread(target=self.look, daemon=True)
        self.t.start()

    def tree(self):
        out, todo = {self.pid}, [self.pid]
        while todo:
            p = todo.pop()
            for f in glob.glob(f"/proc/{p}/task/*/children"):
                try:
                    kids = [int(x) for x in Path(f).read_text().split()]
                except OSError:
                    continue
                todo += [k for k in kids if k not in out]
                out.update(kids)
        return out

    def look(self):
        while self.on:
            try:
                mine = self.tree()
                self.mb = max(self.mb, sum(m for p, m in apps() if p in mine))
            except (OSError, subprocess.SubprocessError, ValueError):
                pass
            time.sleep(0.2)

    def end(self):
        self.on = False
        self.t.join(5)
        return self.mb


def left():
    return a.minutes * 60 - (time.time() - began)


def run(key, label, cmd, env, cap=0, limit=900):
    if left() < 60:
        print(f"   --  {label}: not run, the {a.minutes:.0f} minutes are over", flush=True)
        return None
    t = time.time()
    log = OUT / "logs" / (f"{len(RESULTS):02d}-" + "".join(c if c.isalnum() else "-" for c in label)[:70] + ".txt")
    with open(log, "wb") as f:
        p = subprocess.Popen(cmd, env=env, stdout=f, stderr=subprocess.STDOUT, start_new_session=True)
        pk = Peak(p.pid)
        try:
            rc = p.wait(timeout=min(limit, max(60, left())))
        except subprocess.TimeoutExpired:
            os.killpg(p.pid, 15)
            rc = p.wait()
    mb = pk.end()
    text = log.read_text(encoding="utf-8", errors="replace")
    oom = rc != 0 and any(w in text.lower() for w in ("out of memory", "alloc_failed", "failed to allocate", "vk::", "ggml_backend_cuda_buffer_type_alloc"))
    r = {"key": key, "label": label, "cap_mb": cap, "peak_mb": mb, "ok": rc == 0, "out_of_memory": oom, "seconds": round(time.time() - t, 1), "log": log.name,
         "said": "" if rc == 0 else (text.strip().splitlines() or ["?"])[-1][-200:], "fit": [x.strip()[-200:] for x in text.splitlines() if "LM-KV" in x or "music cache" in x.lower()][:3]}
    RESULTS.append(r)
    (OUT / "results.json").write_text(json.dumps(RESULTS, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"{'ok ' if r['ok'] else 'OOM' if oom else 'ERR'}  {label:58} {('under ' + str(cap) + ' MB') if cap else 'uncapped':14} peak {mb:6d} MB  {r['seconds']:6.1f} s  {r['said'] if not r['ok'] else '; '.join(r['fit'])}", flush=True)
    return r


CAPPED = ("import os, sys, runpy, torch\n"
          "f = float(os.environ['MEASURE_CAP_MB']) * 2**20 / torch.cuda.get_device_properties(0).total_memory\n"
          "torch.cuda.set_per_process_memory_fraction(min(1.0, f), 0)\n"
          "sys.argv = sys.argv[1:]\nsys.path.insert(0, os.path.dirname(sys.argv[0]))\nrunpy.run_path(sys.argv[0], run_name='__main__')")


def job(key, label, script, args, more=None):
    """uncapped first (its true peak), then under each cap that peak does not already fit"""
    def once(cap):
        env = dict(ENV, **{k: str(v) for k, v in (more or {}).items()})
        cmd = [PY, str(KIT / "lab" / script)] if not cap else [PY, "-c", CAPPED, str(KIT / "lab" / script)]
        if cap:
            env["MEASURE_CAP_MB"] = str(cap - CONTEXT)
        shutil.rmtree(OUT / "work", ignore_errors=True)
        return run(key, label, cmd + [str(x) for x in args], env, cap)
    r = once(0)
    for cap in CAPS.values():
        if r and r["ok"] and r["peak_mb"] > cap:
            c = once(cap)
            if not c or not c["ok"]:
                break                                  # a smaller cap would refuse it too


def ballast(free_mb):
    """a process that holds the card down to free_mb"""
    code = ("import sys, torch\nn = int(sys.argv[1])\nfree = torch.cuda.mem_get_info()[0]\n"
            "keep = [torch.empty(free - n * 2**20, dtype=torch.uint8, device='cuda')] if free > n * 2**20 else []\n"
            "print(torch.cuda.mem_get_info()[0] // 2**20, flush=True)\nsys.stdin.read()")
    p = subprocess.Popen([PY, "-c", code, str(free_mb)], env=ENV, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    print(f"     the card held down to {p.stdout.readline().strip()} MB free", flush=True)
    return p


# what there is to run
STEMS = [("stems.voice.ep317", "stems, the voice, ep317", "vocals", ""), ("stems.voice.leapxe", "stems, the voice, Leap Xe", "vocals", "voice=leapxe"),
         ("stems.htdemucs_ft", "four stems, htdemucs_ft", "four", ""), ("stems.drums.kit", "four stems and the drum kit", "four", "drums=kit"),
         ("stems.band.sw", "six stems, BS-Roformer-SW", "six", ""), ("stems.band.6s", "six stems, HTDemucs 6s", "six", "band=6s"),
         ("stems.lead.becruily+stems.winds", "eight stems, becruily, the winds", "eight", ""), ("stems.lead.aufr33", "eight stems, aufr33's karaoke", "eight", "lead=aufr33")]
SONGS = [("8 GB", "Q8_0", 12288, False), ("8 GB", "Q8_0", 12288, True), ("6 GB", "Q6_K", 8192, False), ("6 GB", "Q6_K", 8192, True), ("6 GB", "Q8_0", 8192, True)]
if a.plan:
    for k, label, mode, eng in STEMS if "stems" in ONLY else []:
        print(f"{k:34} stems_job.py {mode} {eng}")
    for s in (20, 10, 5) if "upscale" in ONLY else ():
        print(f"{'upscale.' + str(s):34} upscale_job.py subtle, pieces of {s} s, 45 s of sound")
    for c in (750, 375, 188) if "chain" in ONLY else ():
        print(f"{'decode256.' + str(c):34} decode256_job.py, tiles of {c} frames, {a.seconds} s of latents")
    for card, q, rows, kv in SONGS if "song" in ONLY else ():
        print(f"{'song':34} yue-synth, the 4.6B {q}, {rows} rows, the cache {'Q8_0' if kv else 'F16'}, beside {CAPS[card]} MB free")
    sys.exit(0)

busy = [(p, m) for p, m in apps() if m > FREE]
used = int(smi("--query-gpu=memory.used").strip())
if busy or used > FREE + 400:
    sys.exit(f"GPU{G} is not free ({used} MB used; {busy}): a card with nothing on it is needed")
(OUT / "logs").mkdir(parents=True)
KIT.mkdir()
shutil.copytree(LAB, KIT / "lab", ignore=shutil.ignore_patterns(".git", "__pycache__", "test_*"))
for n in ("models", "vendor", "heresy", ".venv", "hf_cache"):
    if (STUDIO / n).exists():
        (KIT / n).symlink_to(STUDIO / n)

# the sound and the latents: a take of ours, looped to the length asked (a peak follows the length, not the music)
import numpy as np  # noqa: E402
import soundfile as sf  # noqa: E402
take = next(d for d in sorted((STUDIO / "outputs").iterdir(), key=lambda d: d.name, reverse=True)
            if (d / "audio.wav").is_file() and (d / "latents.f32").is_file() and sf.info(str(d / "audio.wav")).duration > 60)
x, sr = sf.read(str(take / "audio.wav"), dtype="float32", always_2d=True)
long = np.resize(x, (a.seconds * sr, x.shape[1])) if len(x) < a.seconds * sr else x[: a.seconds * sr]
sf.write(str(OUT / "long.wav"), long, sr, subtype="PCM_24")
sf.write(str(OUT / "short.wav"), long[: 45 * sr], sr, subtype="PCM_24")
raw = (take / "latents.f32").read_bytes()
_nd, fr, dim = struct.unpack("<iii", raw[:12])
z = np.resize(np.frombuffer(raw[12:], dtype="<f4").reshape(fr, dim), (a.seconds * 25, dim))
(OUT / "long.f32").write_bytes(struct.pack("<iii", 2, len(z), dim) + z.astype("<f4").tobytes())
print(f"GPU{G}, {smi('--query-gpu=name').strip()}, from {take.name} looped to {a.seconds} s; the answers in {OUT}\n", flush=True)

if "upscale" in ONLY:
    for s in (20, 10, 5):
        job(f"upscale.{s}", f"upscale, pieces of {s} s", "upscale_job.py", [OUT / "short.wav", OUT / "work", "subtle", "1000", "keep"], {"UPSCALE_CHUNK_S": s})
if "chain" in ONLY:
    W = KIT / "models" / "engine" / "vae256"
    for c in (750, 375, 188):
        job(f"decode256.{c}", f"the 256 chain, tiles of {c} frames", "decode256_job.py",
            [OUT / "long.f32", OUT / "chain.wav", W / "YuE2-VAE-RS-U1_v1_165K.safetensors", W / "YuE2-VAE-RS-D256_v1_60K.safetensors"], {"DECODE256_CORE": c})
if "song" in ONLY:
    # three streams (the guidance and the lyrics' own), as the page's default asks; 16 steps, since the steps move no memory
    lyr = "\n\n".join(f"[{t}]\nThe morning opens slowly on the river\nAnd every window holds a little gold\nWe carry what the winter could not wither\nA quiet song, a hand to hold"
                      for t in ("Verse 1", "Chorus", "Verse 2", "Chorus", "Bridge", "Chorus"))
    (OUT / "song.json").write_text(json.dumps({"style": "warm acoustic pop, female vocal, piano, soft drums, 92 bpm", "lyrics": lyr, "cot": "full", "duration": 210.0, "lm_seed": 7, "seed": 7,
                                               "abc_seed": 7, "solver": "heun", "steps": 16, "cfg_scale": 2.4, "cfg_lyrics": 1.6, "output_format": "wav24"}), encoding="utf-8")
    eng, vae = STUDIO / "build" / "build" / "yue-synth", STUDIO / "models" / "engine" / "vae" / "YuE2-VAE-RS-x3_v2-F32.gguf"
    for card, q, rows, kv in SONGS:
        gguf = next(iter(sorted((STUDIO / "models" / "engine" / "yue2").glob(f"YuE2-RS-FTW-4.6B*-{q}.gguf"), reverse=True)), None)
        if not gguf:
            print(f"   --  the 4.6B {q} is not here")
            continue
        b = ballast(CAPS[card])
        try:
            run(f"song.{q}.{rows}.{'q8' if kv else 'f16'}", f"a song of 3:30, {gguf.stem} {rows} rows, cache {'Q8_0' if kv else 'F16'}",
                [str(eng), "--model", str(gguf), "--vae", str(vae), "--request", str(OUT / "song.json"), "--device", "CUDA0", "--max-seq", str(rows), "--vae-core", "256",
                 "--out", str(OUT / "song.wav")] + (["--kv-q8"] if kv else []), dict(ENV, LD_LIBRARY_PATH=str(eng.parent)), CAPS[card], 420)
        finally:
            b.stdin.close()
            b.wait(30)
if "stems" in ONLY:
    for k, label, mode, eng_ in STEMS:                 # one overlapping window instead of four: the same memory, a quarter of the time
        job(k, label, "stems_job.py", [OUT / "long.wav", OUT / "work", mode] + ([eng_] if eng_ else []), {"LAB_SPLIT_OVERLAP": 1})

# what the thresholds become: the least memory a stage was seen to pass with
sys.path.insert(0, str(KIT / "lab"))
import card_needs  # noqa: E402
print("\nWhat each stage would ask (a tenth over its peak and 256 MB; where it passed held down, that cap and 200 MB):")
peaks = {}                                              # key: (peak, what it asks): held down and passed, the cap itself is enough, with 200 MB over it
for r in RESULTS:
    if r["ok"] and not r["key"].startswith("song") and r["peak_mb"]:
        for k in r["key"].split("+"):
            ask = r["cap_mb"] + 200 if r["cap_mb"] else card_needs.margin(r["peak_mb"])
            peaks[k] = min(peaks.get(k, (10 ** 9, 10 ** 9)), (r["peak_mb"], ask), key=lambda v: v[1])
for k, (mb, ask) in peaks.items():
    print(f"  {k:24} {card_needs.need(k) or '--':>6} MB now -> {ask:6d} MB   (peak {mb})")
print("Songs of the 4.6B: Auto's rows in tools/console/app.js (autoKnobs) and their comment follow these by hand:")
for r in RESULTS:
    if r["key"].startswith("song"):
        print(f"  {r['label']:64} {'ok ' if r['ok'] else 'no '} peak {r['peak_mb']} MB of {r['cap_mb']}  {'; '.join(r['fit']) or r['said']}")
if a.apply and peaks:
    f = LAB / "card_needs.json"
    d = json.loads(f.read_text(encoding="utf-8"))
    for k, (mb, ask) in peaks.items():
        d["rows"][k] = {"peak_mb": mb, **({"need_mb": ask} if ask != card_needs.margin(mb) else {}), "measured": True, "how": f"{smi('--query-gpu=name').strip()} held down to {CAPS['8 GB']} and {CAPS['6 GB']} MB, a song of {a.seconds} s, {time.strftime('%d.%m.%Y')} (HERESY 3533)"}
    f.write_text('{\n "what": ' + json.dumps(d["what"], ensure_ascii=False) + ',\n "rows": {\n' + ",\n".join(f"  {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}" for k, v in d["rows"].items()) + "\n }\n}\n", encoding="utf-8")
    print(f"written into {f}: run lab/test_small_cards_3533.py, then commit it")
print(f"{(time.time() - began) / 60:.0f} minutes; {OUT / 'results.json'}")
