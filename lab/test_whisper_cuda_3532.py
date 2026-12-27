"""HERESY 3532: Whisper on Windows with an NVIDIA card. The wheels as they are (ctranslate2 4.8.2 for Windows names cublas64_12.dll and carries cuDNN's
dispatcher alone; torch\\lib of the CUDA wheel has the rest; engine\\cuda has cuBLAS and no cuDNN) stood in by folders of empty files and a loader that
answers as Windows does. No card, no model, no Windows needed; what only Windows can say (do the DLLs load) is the packages' check (windows.yml).
    python3 lab/test_whisper_cuda_3532.py"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import cuda_libs as C  # noqa: E402

bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:500] + ")"))
    if not ok:
        bad.append(what)


TMP = Path(tempfile.mkdtemp(prefix="whisper-3532-"))
PATH0 = os.environ.get("PATH", "")
torch_lib, engine, cpu_torch = TMP / "torch" / "lib", TMP / "engine" / "cuda", TMP / "torchcpu" / "lib"
for d, names in ((torch_lib, C.NAMES), (engine, C.NAMES[:2]), (cpu_torch, ("c10.dll",))):
    d.mkdir(parents=True)
    for n in names:
        (d / n).write_bytes(b"")
LOADED, ADDED = [], []


def load(path):
    LOADED.append(Path(path).name)
    return path


def by_name(name):                                     # Windows' own search: loaded already, else the PATH, which has none
    if name in LOADED:
        return name
    raise OSError(f"Could not find module '{name}'")


def ready(*dirs, load=load):
    LOADED.clear(); ADDED.clear(); os.environ["PATH"] = PATH0
    return C.ready(nt=True, load=load, by_name=by_name, add_dir=lambda d: ADDED.append(d), where=dirs)


try:
    by_name("cublas64_12.dll")
    was = "found"
except OSError:
    was = "not found"
check("before: cublas64_12.dll by its bare name, as CTranslate2 asks for it, is not found", was == "not found")
said = ready(torch_lib, engine)
check("PyTorch for CUDA here: ready, nothing said", said == "", said)
check("  cuBLAS's own half first, then cuBLAS, cuDNN's dispatcher and its parts", LOADED == list(C.NAMES), LOADED)
check("  and by its bare name it is found now", by_name("cublas64_12.dll") and by_name("cudnn_ops64_9.dll"))
check("  the folders named to the loader and first on the PATH, for the parts cuDNN asks for itself", ADDED == [str(torch_lib), str(engine)] and
      os.environ["PATH"].startswith(str(torch_lib) + os.pathsep + str(engine)), (ADDED, os.environ["PATH"][:200]))
said = ready(cpu_torch, engine)
check("a card older than PyTorch's CUDA (its torch the processor's, cuBLAS in engine\\cuda alone): said in words, cuDNN named", "cannot be used for Whisper" in said and
      "cudnn_ops64_9.dll" in said and "cublas64_12.dll" not in said and "processor's" in said, said)


def broken(path):
    if Path(path).name == "cublas64_12.dll":
        raise OSError("[WinError 193] %1 is not a valid Win32 application")
    return load(path)


said = ready(torch_lib, load=broken)
check("a library that does not load: its name and Windows' own words", "cublas64_12.dll: [WinError 193]" in said, said)
os.environ["PATH"] = PATH0
check("off Windows: nothing asked, nothing loaded", C.ready() == "" if os.name != "nt" else True)

# ---- the child: ended by its libraries (cuDNN prints and aborts), the processor in its place, saying why
RUNS = []


def runner(codes):
    def run(cmd, env=None, **kw):
        RUNS.append((cmd, env))
        code, err = codes.pop(0)
        return subprocess.CompletedProcess(cmd, code, b"", err.encode())
    return run


crash = "Could not locate cudnn_ops64_9.dll. Please make sure it is in your library path!"
code = C.guard("job.py", ["a", "b"], nt=True, run=runner([(0xC0000409, crash), (0, "")]))
check("the card's child ended by its libraries: the same job again on the processor, its code the end", code == 0 and len(RUNS) == 2 and RUNS[1][1]["WHISPER_DEVICE"] == "cpu"
      and RUNS[1][1]["CUDA_VISIBLE_DEVICES"] == "" and crash[:40] in RUNS[1][1]["WHISPER_WHY"], RUNS[-1][1].get("WHISPER_WHY"))
RUNS.clear()
os.environ["WHISPER_NO_CPU"] = "1"
code = C.guard("job.py", ["a", "b"], nt=True, run=runner([(1, crash)]))
os.environ.pop("WHISPER_NO_CPU")
check("  but never for the automatic check (2056)", code == 1 and len(RUNS) == 1, (code, len(RUNS)))
WATCHED, was_end = [], C._end_with_parent
C._end_with_parent, C.NT = WATCHED.append, True
os.environ[C.CHILD] = "4242"
check("  both children, the processor's too, end with the job that started them (a Stop, a timeout)", C.guard("job.py", [], "cuda") is None and C.guard("job.py", [], "cpu") is None and
      WATCHED == [4242, 4242], WATCHED)
os.environ.pop(C.CHILD)
C._end_with_parent, C.NT = was_end, os.name == "nt"
for f in ("whisper_job.py", "textend_job.py"):         # asked on the processor too, not under «if cuda» alone
    src = (HERE / f).read_text(encoding="utf-8")
    line = next(x for x in src.splitlines() if "cuda_libs.guard(" in x)
    check(f"  {f} asks it whatever the device", len(line) - len(line.lstrip()) == (0 if f == "whisper_job.py" else 4), line)
check("on the processor, and off Windows: no child", C.guard("job.py", [], "cpu", nt=True) is None and C.guard("job.py", [], nt=False) is None)

# ---- the job itself, a stand-in for faster_whisper whose card fails as CTranslate2's does; the sound a real file read by the job
import wave  # noqa: E402
fake = TMP / "fake"
fake.mkdir()
(fake / "faster_whisper.py").write_text('''import os, types
class WhisperModel:
    def __init__(self, model, device="cuda", compute_type="", cpu_threads=0):
        if device == "cuda" and os.environ.get("FAIL") == "load":
            raise RuntimeError("CUDA failed with error no CUDA-capable device is detected")
        self.device, self.kind = device, compute_type
    def transcribe(self, wave, **kw):
        def segs():
            if self.device == "cuda" and os.environ.get("FAIL") == "hear":
                raise RuntimeError("Library cublas64_12.dll is not found or cannot be loaded")
            yield types.SimpleNamespace(start=0.0, end=1.0, text=" heard on " + self.device + " " + self.kind, words=None)
        return segs(), types.SimpleNamespace(language="en", duration=1.0)
''', encoding="utf-8")
with wave.open(str(TMP / "a.wav"), "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(16000); w.writeframes(b"\0\0" * 16000)


def job(audio="a.wav", **env):
    out = TMP / "out.json"
    out.unlink(missing_ok=True)
    p = subprocess.run([sys.executable, str(HERE / "whisper_job.py"), str(TMP / audio), str(out), "en", "MODEL"], capture_output=True, text=True,
                       env=dict(os.environ, PYTHONPATH=str(fake), CUDA_VISIBLE_DEVICES="", OMP_NUM_THREADS="2", **env), timeout=120)
    return p, json.loads(out.read_text(encoding="utf-8")) if out.is_file() else {}


p, r = job(WHISPER_DEVICE="cuda")
check("a card that works: heard there, no reason given", r.get("device") == "cuda" and "why" not in r and "float16" in r["segments"][0]["text"], (r, p.stderr[-300:]))
for how in ("load", "hear"):
    p, r = job(WHISPER_DEVICE="cuda", FAIL=how)
    check(f"a card that refuses ({how}): heard on the processor in int8, and why", p.returncode == 0 and r.get("device") == "cpu" and "int8" in r["segments"][0]["text"] and
          r.get("why", "").startswith("the card could not be used for Whisper: "), (r, p.stderr[-300:]))
p, r = job(WHISPER_DEVICE="cuda", FAIL="hear", WHISPER_NO_CPU="1")
check("  the automatic check: it fails with the card's words, no processor", p.returncode != 0 and not r and "cublas64_12.dll" in p.stderr, p.stderr[-300:])
p, r = job(audio="none.wav", WHISPER_DEVICE="cuda")
check("a sound that cannot be read: its own error, not the card's", p.returncode != 0 and not r and "the card could not be used" not in p.stderr, p.stderr[-300:])
p, r = job(WHISPER_DEVICE="cpu")
check("the processor asked for: as before", r.get("device") == "cpu" and "why" not in r, r)

# ---- the lab says it: the answer's device and reason over what it was given
import importlib.util  # noqa: E402
spec = importlib.util.spec_from_file_location("lab_under_test", HERE / "lab.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)
SAID = []
lab.act_say = lambda t: SAID.append(t)
check("the lab: heard where it was given: as it was", lab.heard_on({"device": "cuda"}, "t1", 0, "") == (0, "") and not SAID, SAID)
got = lab.heard_on({"device": "cpu", "why": "the card could not be used for Whisper: x"}, "t1", 0, "")
check("  heard on the processor though a card was given: the processor, the reason, one line of the activity", got == ("cpu", "on the CPU: the card could not be used for Whisper: x") and
      len(SAID) == 1 and "t1" in SAID[0] and "Whisper: x" in SAID[0], (got, SAID))
src = (HERE / "lab.py").read_text(encoding="utf-8")
check("every Whisper job of the lab is read so", src.count('HERE / "whisper_job.py"') - 1 <= src.count("heard_on(") - 1, (src.count('HERE / "whisper_job.py"'), src.count("heard_on(")))
print("all passed" if not bad else f"{len(bad)} FAILED")
sys.exit(1 if bad else 0)
