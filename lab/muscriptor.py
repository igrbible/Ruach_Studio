"""HERESY 1834 (Viktor 28.10.2026: «вживляй MuScriptor в Студию — в паспорт треков и в самого Огранщика»; «забирай large модель muscriptor, и
пропишешь все три размера в Engine. Автоматом предлагаем large для нормальной видеокарты»): a take, a stem or any sound of a take's tree into
multi-instrument MIDI with MuScriptor (Mirelo and Kyutai; its weights CC BY-NC 4.0, non-commercial use only) through
build/build-muscriptor/ruach-muscriptor (muscriptor.cpp, MIT, on ggml; build.sh builds it). The weights are fetched by Engine → Models
(fetch-heresy.sh --muscriptor SIZE) into models/refiner/midi/muscriptor/v1/.

One transcription at a time: the program's threads wait on each other between operations, and two runs at once slow both several times. The
sound goes in as 16 kHz mono float32 (ffmpeg); the program's lines give the progress; the lab keeps the set under the take's derived/, as the
stems are (lab.py's midi_async).

Prelude forcing (the reference's default: notes still sounding carried into the next 5 s chunk) is off: with it the medium model filled a
gospel take of 100 s with woodwinds that were not there (2719 notes, 877 of them a bassoon, in 580 s), without it 651 notes, the piano, the
voice, the drums and the bass, in 70 s. Off, a note held across a chunk's edge may come back as two."""
import json
import os
import subprocess
import threading
import time
from pathlib import Path

import failwords
import paths                       # HERESY 2330: where the weights live
import winx                        # HERESY 2992: the Windows package's build found beside the engine

SIZES = ("small", "medium", "large")
BYTES = {"small": 209425152, "medium": 618442496, "large": 2739142176}
_DEV = {}
_ONE = threading.Lock()
SILENT_S = int(os.environ.get("RUACH_MUSCRIPTOR_SILENT_S", "1200"))   # HERESY 3466: no line for 20 min = hung (a line comes every chunk)


def binary(kit):
    if winx.NT:                                     # HERESY 2992: the Windows package's, in engine\cpu (the processor's, as build.sh makes it on Linux)
        return winx.native_exe(kit, "ruach-muscriptor", ("cpu",)) or Path(kit) / "engine" / "cpu" / "ruach-muscriptor.exe"
    return Path(kit) / "build" / "build-muscriptor" / "ruach-muscriptor"


def not_built():
    """HERESY 2992: the words for the transcriber not being here, by system."""
    return winx.no_native("ruach-muscriptor", "sound to MIDI") if winx.NT else "the MIDI transcriber is not built: ./build.sh builds it"


def weights(kit, size):
    return paths.at(paths.REFINER_MIDI, kit) / "muscriptor" / "v1" / f"muscriptor-{size}-f16.gguf"


def here(kit):
    """The sizes here, whole, smallest first."""
    out = []
    for s in SIZES:
        f = weights(kit, s)
        try:
            if f.is_file() and f.stat().st_size == BYTES[s]:
                out.append(s)
        except OSError:
            pass
    return out


def devices(kit):
    """The devices the program can run on, asked once a build: [(backend, MB, name)]. The cards are hidden from it for the asking."""
    b = binary(kit)
    try:
        key = (str(b), b.stat().st_mtime_ns)
    except OSError:
        return []
    if key not in _DEV:
        try:
            out = subprocess.run([str(b), "--devices"], capture_output=True, text=True, timeout=60,
                                 env=dict(os.environ, CUDA_VISIBLE_DEVICES=""), encoding="utf-8", errors="replace").stdout
        except (OSError, subprocess.SubprocessError):
            out = ""
        _DEV.clear()
        _DEV[key] = [(p[2], int(p[3]), " ".join(p[4:])) for p in (line.split() for line in out.splitlines())
                     if len(p) >= 5 and p[0] == "DEVICE" and p[3].isdigit()]
    return _DEV[key]


def suggest(kit):
    """large where the program runs on a card of 8 GB or more; else small (on the processor large is several times slower than the song)."""
    return "large" if any(b != "CPU" and mb >= 8000 for b, mb, _ in devices(kit)) else "small"


def pick(kit, size=""):
    """The size asked (it must be here); else the suggested one if here; else, with a card the biggest here, without one the smallest."""
    h = here(kit)
    if size:
        if size not in SIZES:
            raise ValueError("the size is small, medium or large")
        if size not in h:
            raise FileNotFoundError(f"the {size} MuScriptor model is not here: Engine → Models → Sound to MIDI fetches it")
        return size
    s = suggest(kit)
    if s in h:
        return s
    return (h[-1] if s == "large" else h[0]) if h else None


def threads():
    """Half the processor at most (the lab's own rule for its CPU work), 16 at most: past 16 it went no faster (28.10.2026, 64 threads); beside a
    training 8 (HERESY 2914, BESIDE)."""
    return max(2, min(8 if _beside() else 16, (os.cpu_count() or 4) // 2))


BESIDE = None                      # HERESY 2914: lab.py sets it: is a training under way? Then nice 19 and 8 threads at most


def _beside():
    try:
        return bool(BESIDE and BESIDE())
    except Exception:
        return False


def status(kit):
    """For the page: is the program built, the sizes here, the suggested one, the devices."""
    return {"built": binary(kit).is_file(), "here": here(kit), "suggest": suggest(kit), "sizes": list(SIZES),
            "devices": [{"backend": b, "mb": mb, "name": n} for b, mb, n in devices(kit)], "threads": threads(),
            "licence": "MuScriptor (Mirelo and Kyutai): CC BY-NC 4.0, non-commercial use only"}


def run(kit, audio, out, size, only="", job=None):
    """A sound (anything ffmpeg reads) into out/: song.mid (a track an instrument, the drums on channel 10, every note at velocity 100: the
    model gives none) and notes.json ([onset, offset, pitch, program, drum] and the instruments with their counts). Returns notes.json read."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    raw = out / "sound.f32"
    p = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(audio), "-ac", "1", "-ar", "16000", "-f", "f32le", str(raw)],
                       capture_output=True, text=True, timeout=900, encoding="utf-8", errors="replace")
    if p.returncode != 0 or not raw.is_file():
        raise RuntimeError("ffmpeg did not read the sound: " + failwords.cause(p.stderr, "no output", code=p.returncode))
    args = [str(binary(kit)), "--model", str(weights(kit, size)), "--in", str(raw), "--json", str(out / "notes.json"),
            "--mid", str(out / "song.mid"), "--threads", str(threads()), "--device", "cpu", "--no-prelude"]
    if only:
        args += ["--only", only]
    err = ""
    with _ONE:
        if job is not None and job.get("cancel"):           # HERESY 3573: stopped while it waited for the transcriber
            raw.unlink(missing_ok=True)
            raise RuntimeError("stopped")
        if job is not None:
            job["status"] = "running"
        behind = _beside()
        proc = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace",
                                env=dict(os.environ, CUDA_VISIBLE_DEVICES=""),
                                preexec_fn=(lambda: os.nice(19)) if behind and os.name == "posix" else None, encoding="utf-8")   # HERESY 2914
        last, silent, done = [time.monotonic()], [False], threading.Event()

        def watch():                 # HERESY 3466: a stop, or a program silent too long, is killed without waiting for its next line
            while not done.wait(2):
                if job is not None and job.get("cancel") or time.monotonic() - last[0] > SILENT_S:
                    silent[0] = not (job is not None and job.get("cancel"))
                    proc.kill()
                    return
        threading.Thread(target=watch, daemon=True).start()
        try:
            for line in proc.stdout:
                last[0] = time.monotonic()
                parts = line.split()
                if job is not None:
                    if parts[:1] == ["PROGRESS"] and len(parts) >= 4:
                        job["progress"], job["notes"] = float(parts[1]), int(parts[3])
                    elif parts[:1] == ["LOAD"] and len(parts) >= 2:
                        job["loading"] = float(parts[1])
                    elif parts[:1] == ["DEVICE"]:
                        job["device"] = " ".join(parts[1:])
                    if job.get("cancel"):
                        proc.kill()
                if parts[:1] == ["ERROR"]:
                    err = line[6:].strip()
        finally:
            done.set()
            if proc.poll() is None:
                proc.kill()
            rc = proc.wait()
            proc.stdout.close()
    raw.unlink(missing_ok=True)
    if job is not None and job.get("cancel"):
        raise RuntimeError("stopped")
    if silent[0]:
        raise RuntimeError(f"the transcriber said nothing for {SILENT_S // 60} min and was stopped")
    if rc != 0:
        raise RuntimeError(err or f"the transcriber stopped ({rc})")
    return json.loads(Path(out / "notes.json").read_text(encoding="utf-8"))
