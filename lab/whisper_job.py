"""One Whisper pass in its own process: load, transcribe, write JSON, exit.

The weights live in VRAM only while this process runs (Viktor 30.09.2026: load only
when needed and unload at once). Run by lab.py with the GPU already chosen.

    whisper_job.py AUDIO OUT.json LANGUAGE [MODEL] [words]
The answer says the device it was heard on, and why, when a card was given and could not be used (HERESY 3532).
"words" (HERESY 1056): each segment carries its words with their times, for karaoke timing.
"""
from pathlib import Path
import json, os, sys, time
import cuda_libs                                   # HERESY 3532: beside this file, the standard library alone

audio, out, lang = sys.argv[1], sys.argv[2], sys.argv[3]
MODEL = sys.argv[4] if len(sys.argv) > 4 else None
WORDS = len(sys.argv) > 5 and sys.argv[5] == "words"
t0 = time.time()
# HERESY 1141: the CPU when the lab found no card for it (int8 there)
DEVICE = os.environ.get("WHISPER_DEVICE", "cuda")
WHY = os.environ.get("WHISPER_WHY", "")            # HERESY 3532: why it hears on the processor though a card was given
NO_CPU = os.environ.get("WHISPER_NO_CPU") == "1"   # HERESY 2056: the automatic check never takes the processor
if DEVICE == "cuda":
    # HERESY 3532 (Windows with an NVIDIA card: CTranslate2 asks for cublas64_12.dll and cuDNN's parts by name, and nothing had loaded them): loaded first;
    # where they cannot be, the processor, said in the answer. There the work goes in a child: cuDNN ends the process where a part is missing
    said = cuda_libs.ready()
    if said and NO_CPU:
        raise SystemExit(said)
    if said:
        DEVICE, WHY = "cpu", said
code = cuda_libs.guard(__file__, sys.argv[1:], DEVICE)   # None where this process does the work itself
if code is not None:
    sys.exit(code)
# HERESY 2914 (the lead 20.11.2026: the timing at 1400 % CPU beside a training; the rule since 23.10: CPU work beside a training at nice 19,
# 8 threads at most): the lab says so through WHISPER_CPU_THREADS and WHISPER_NICE (lab.py whisper_env)
if os.environ.get("WHISPER_NICE"):
    try:
        import winx                                     # HERESY 2934: Windows has no os.nice: its priority class there
        winx.lower_priority(int(os.environ["WHISPER_NICE"]))
    except (OSError, ValueError):
        pass
from faster_whisper import WhisperModel


def load(device):
    return WhisperModel(MODEL, device=device, compute_type="float16" if device == "cuda" else "int8",
                        cpu_threads=int(os.environ.get("WHISPER_CPU_THREADS") or min(16 if not WHY else 8, os.cpu_count() or 4)))


def hear(model, wave):
    # condition_on_previous_text=False: with it Whisper loops on its own hallucination over
    # music ("Субтитры подогнал «Симон»" ×15) — four of six measurements on 30.09 were that.
    # HERESY 1417: a second pass for the lyrics' timing gets the lyrics as hotwords (WHISPER_HOTWORDS)
    segments, info = model.transcribe(wave, language=lang or None, condition_on_previous_text=False, vad_filter=False, beam_size=5,
                                      word_timestamps=WORDS, hotwords=os.environ.get("WHISPER_HOTWORDS") or None)
    segs = []
    for s in segments:
        seg = {"start": round(s.start, 2), "end": round(s.end, 2), "text": s.text.strip()}
        if WORDS:
            seg["words"] = [{"w": w.word.strip(), "s": round(w.start, 2), "e": round(w.end, 2), "p": round(w.probability, 3)}
                            for w in (s.words or [])]
        segs.append(seg)
    return segs, info


# HERESY 1021: the audio is read here (soundfile, torchaudio) and handed over as 16 kHz mono:
# faster-whisper's own reader calls PyAV with an argument PyAV 15+ no longer has.
def sound():
    import numpy as np, soundfile as sf, torch, torchaudio
    data, rate = sf.read(audio, dtype="float32", always_2d=True)
    wave = torch.from_numpy(data.mean(axis=1))
    if rate != 16000:
        wave = torchaudio.functional.resample(wave, rate, 16000)
    return wave.numpy().astype(np.float32)


wave = None
try:
    model = load(DEVICE)
    t1 = time.time()
    wave = sound()
    segs, info = hear(model, wave)
except Exception as e:  # noqa: BLE001 - HERESY 3532: the card's own refusal (its memory gone, a driver too old): the processor, said; a sound that cannot be read is not the card's
    if DEVICE != "cuda" or NO_CPU or (wave is None and "t1" in globals()):
        raise
    WHY, DEVICE, model = cuda_libs.note(e), "cpu", None
    print(WHY, file=sys.stderr, flush=True)
    model = load("cpu")
    t1 = time.time()
    segs, info = hear(model, wave if wave is not None else sound())
Path(out).write_text(json.dumps({"segments": segs, "language": info.language, "duration": round(info.duration, 2), "device": DEVICE, **({"why": WHY} if WHY else {}),
           "load_s": round(t1 - t0, 1), "listen_s": round(time.time() - t1, 1)}, ensure_ascii=False), encoding="utf-8")
