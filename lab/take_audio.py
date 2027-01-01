"""HERESY 3571 (the audit of 28.12.2026): a take's own sound, whatever Format it was sung in. A song made with Format MP3 has audio.mp3 and no audio.wav,
and every reader that spelled the WAV's name itself lived half a life with it: no equalizer and no volume past 100 %, Edit refused, Remaster fell
with «see its log», the loop, the sections by the music's changes and the DAW's lanes refused it.

    of(folder)             the take's sound, or None
    need(folder)           the same, or a plain FileNotFoundError
    wav(folder)            its sound as a WAV: the file itself, or a 24-bit WAV decoded from its MP3 or FLAC, kept in the lab's cache while it is fresh
    wav_of(file)           the same for one sound file (a version B's FLAC)

A WAV by name is asked for only where the Studio itself has just written one (lab/test_take_audio_3571.py names those places)."""
import hashlib
import os
import threading
from pathlib import Path

FILES = ("audio.wav", "audio.flac", "audio.mp3")
CACHE = Path(__file__).resolve().parent / "cache"
KEEP = 24                                                # decoded copies kept, the last used ones


def of(folder):
    return next((Path(folder) / f for f in FILES if (Path(folder) / f).is_file()), None)


def need(folder):
    p = of(folder)
    if p is None:
        raise FileNotFoundError("this take has no sound of its own (audio.wav, audio.flac or audio.mp3)")
    return p


def wav(folder, cache=None):
    return wav_of(need(folder), cache)


def wav_of(sound, cache=None):
    sound = Path(sound)
    if sound.suffix.lower() == ".wav":
        return sound
    import soundfile as sf
    import winx
    st, box = sound.stat(), Path(cache or CACHE)
    out = box / ("wav-" + hashlib.sha256(f"{sound}|{st.st_mtime_ns}|{st.st_size}".encode("utf-8")).hexdigest()[:24] + ".wav")
    if not out.is_file():
        box.mkdir(parents=True, exist_ok=True)
        tmp = out.with_name(f"{out.name}.{os.getpid()}-{threading.get_ident()}.part")
        try:
            with sf.SoundFile(str(sound)) as f, sf.SoundFile(str(tmp), "w", f.samplerate, f.channels, "PCM_24", format="WAV") as w:
                for x in f.blocks(blocksize=1 << 18, dtype="float32", always_2d=True):
                    w.write(x.clip(-1.0, 1.0))
            winx.replace(tmp, out)
        finally:
            tmp.unlink(missing_ok=True)
        for old in sorted(box.glob("wav-*.wav"), key=lambda p: p.stat().st_mtime)[:-KEEP]:
            try:
                old.unlink(missing_ok=True)
            except OSError:                              # one still read (Windows): the next time
                pass
    else:
        try:
            os.utime(out, None)
        except OSError:
            pass
    return out
