"""HERESY 3540: tools/amd-hour.py whole against a made-up yue-synth that writes down what each song was told: the switch off as the measure, each path by
itself, all together, whatever the user's own YUE2_AMD_NEW is; in a folder with spaces and Cyrillic; and which card it takes on a machine with several. No engine, no card, a few seconds.   python3 heresy/tools/test_amd_hour_3540.py [the root with tools/]"""
import importlib.util, json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
SRC = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "root")
NAMES = ("YUE2_AMD_NEW", "YUE2_NAR_KV_PAD", "GGML_VK_AMD_WAVE32", "GGML_VK_AMD_LARGE_TILE", "YUE2CPP_FP16_MATMUL", "YUE2_FP16_SUM16", "GGML_VK_PREC_F32_ON_CPU", "GGML_VK_PERF_LOGGER")
FAKE = '''#!%s
import array, json, os, sys, wave
a = sys.argv
if "RuachProbe" in a:
    print("yue2.cpp fake (2026)\\nggml_vulkan: 0 = AMD Radeon RX 0000 (made up) | uma: 0\\n--device RuachProbe not found. Available: Vulkan0 CPU"); sys.exit(1)
g = lambda n: a[a.index(n) + 1]
said = {k: os.environ[k] for k in %r if k in os.environ}
open(os.environ["TOLD"], "a").write(json.dumps([os.path.basename(g("--model")), said]) + "\\n")
f = array.array("f", [0.1, 0.2, 0.3 + len(said) / 1000, 0.4] * 64)
open(g("--latent"), "wb").write(f.tobytes())
d = f.tobytes(); open(g("--out"), "wb").write(b"RIFF" + (36 + len(d)).to_bytes(4, "little") + b"WAVEfmt " + (16).to_bytes(4, "little") + bytes(16) + b"data" + len(d).to_bytes(4, "little") + d)
print("[Load] Vulkan0: AMD Radeon RX 0000 (made up) | matrix units: yes | AMD's new paths (experimental): " + ("on" if said.get("YUE2_AMD_NEW") == "1" else "off"))
print("[NAR] Graph x\\nMUL_MAT q8_0: 3 x 5 us = 15 us\\n[NAR] Step 1/2, 100 ms\\n[NAR] Step 2/2, 90 ms\\n[NAR] Solved: x (2 network calls), 190 ms\\n[Synth] Done: 2.0 s of audio")
''' % (sys.executable, NAMES)
with tempfile.TemporaryDirectory(prefix="amd hour Тест ") as t:
    r = Path(t); shutil.copytree(SRC / "tools", r / "tools", ignore=lambda d, n: [x for x in n if not x.startswith("amd-hour")])
    (r / "lab").mkdir(); shutil.copy(Path(__file__).resolve().parents[2] / "lab" / "paths.py", r / "lab")      # the package carries the lab beside the tools
    (r / "e").mkdir(); (r / "e" / "yue-synth").write_text(FAKE); (r / "e" / "yue-synth").chmod(0o755)
    for n in ("YuE2-3B-Q5_K_M.gguf", "YuE2-3B-BF16.gguf", "YuE2-VAE-RS-x3_v3.2-F32.gguf"): (r / n).write_text("x")
    env = dict(os.environ, TOLD=str(r / "told"), YUE2_AMD_NEW="1", GGML_VK_AMD_WAVE32="1")
    p = subprocess.run([sys.executable, str(r / "tools" / "amd-hour.py"), "--tiny", "--yes", "--engine", str(r / "e"), "--model", str(r / "YuE2-3B-Q5_K_M.gguf"), "--bf16", str(r / "YuE2-3B-BF16.gguf"),
                        "--vae", str(r / "YuE2-VAE-RS-x3_v3.2-F32.gguf")], capture_output=True, text=True, env=env, timeout=120)
    told = [json.loads(x) for x in (r / "told").read_text().splitlines()]
    rep = (r / "amd-hour" / "amd-hour-report.txt").read_text(encoding="utf-8")
Q, B, ON = "YuE2-3B-Q5_K_M.gguf", "YuE2-3B-BF16.gguf", {"YUE2_AMD_NEW": "1"}
want = [[Q, {}], [Q, {}], [Q, {}], [Q, {"YUE2_NAR_KV_PAD": "64"}], [Q, {"YUE2_NAR_KV_PAD": "256"}], [Q, {"GGML_VK_AMD_WAVE32": "1"}], [Q, {"GGML_VK_AMD_LARGE_TILE": "0"}], [Q, ON], [Q, {}],
        [Q, {"GGML_VK_PREC_F32_ON_CPU": "1"}], [B, {}], [B, {"YUE2CPP_FP16_MATMUL": "1", "YUE2_FP16_SUM16": "0"}], [B, {"YUE2CPP_FP16_MATMUL": "1", "YUE2_FP16_SUM16": "1"}], [B, ON],
        [Q, {"GGML_VK_PERF_LOGGER": "1"}], [Q, dict(ON, GGML_VK_PERF_LOGGER="1")], [Q, ON], [Q, {}]]
bad = [(i, w, g) for i, (w, g) in enumerate(zip(want, told)) if w != g] or ([] if len(want) == len(told) else [(len(want), len(told))])
print("told:", "as wanted" if not bad else bad); print("exit", p.returncode, p.stderr[-800:])
ok = not bad and p.returncode == 0 and "against the switch off" in rep and "Vulkan0: AMD Radeon" in rep and rep.count("MUL_MAT q8_0") == 2 and "✗" not in rep
spec = importlib.util.spec_from_file_location("amd_hour", SRC / "tools" / "amd-hour.py"); H = importlib.util.module_from_spec(spec); spec.loader.exec_module(H)
class O: pass
NV, AMD, APU, ARC = "NVIDIA GeForce RTX 3060 (NVIDIA) | uma: 0", "AMD Radeon RX 7900 XTX (RADV NAVI31) (radv) | uma: 0", "AMD Radeon(TM) Graphics (AMD proprietary driver) | uma: 1", "Intel(R) Arc(TM) A770 (Intel) | uma: 0"
for cards, best in (([NV, AMD], "Vulkan1"), ([AMD, NV], "Vulkan0"), ([APU, AMD], "Vulkan1"), ([NV, APU], "Vulkan1"), ([NV, ARC], "Vulkan0"), ([ARC], "Vulkan0"), ([], None), ([AMD, AMD], "Vulkan0")):
    o = O(); o.cards = {f"Vulkan{i}": c for i, c in enumerate(cards)}; got = H.which(o, list(o.cards))
    if got != best: ok = False; print("FAIL which card of", cards, "took", got, "wanted", best)
o = O(); o.cards = {}
if H.which(o, ["Vulkan0", "Vulkan1"]) != "Vulkan0": ok = False; print("FAIL an engine that describes no card: its first")
print("PASS" if ok else "FAIL\n" + rep); sys.exit(not ok)
