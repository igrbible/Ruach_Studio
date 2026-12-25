"""HERESY 3486: a song's own voice over its new arrangement (lab/arrangement.py), on sound made here (nothing of the Library read, nothing written
outside a temporary folder):
  clock_of()   a beat and a bar in seconds from the score's tempo and the meter most of it stands in; a score that does not read is refused in words
  follow()     another band, other timbres, late by 0.4 s and 2 % slower, two bars left out in the middle: each moment found within 60 ms, the jump a
               jump of two bars where it is; the same with a bar added; two songs that have nothing in common are not «sure»
  pieces()     the cut put where the voice is silent, the words of the bars left out named; bars added leave the voice waiting, nothing sung twice, nothing lost (3497)
  voice()      the whole: each sung note starts where the arrangement has its beat, the stems' sum is the take, the report says the bars; the ghost a
               split leaves of a song without a singer is refused as no voice (3497)
  for the DAW       the voice alone, as loud as it stands against the arrangement as it is; no score at all: the beat heard
  lab._wav_whole()  the WAV the transcriber is sent passes the upload gate, which refuses the one ffmpeg writes into a pipe
  backing._path()   a take longer than its backing no longer raises (librosa turns the longer side over)
    python3 lab/test_instru_3486.py      (the Studio's .venv: librosa, soundfile, scipy; ffmpeg)"""
import sys
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parent))
import arrangement as A  # noqa: E402
import backing  # noqa: E402

passed = failed = 0


def check(name, ok, detail=""):
    global passed, failed
    passed, failed = passed + bool(ok), failed + (not ok)
    print(("  PASS  " if ok else "  FAIL  ") + name + ("" if ok or detail == "" else "  (" + str(detail) + ")"))


R, BEAT, BAR = 48000, 0.5, 2.0
rng = np.random.default_rng(3486)
CHORDS = [(int(r), int(t)) for r, t in zip(rng.integers(0, 12, 60), rng.integers(3, 5, 60))]   # a chord a bar, none a pattern


def band(bars, where, seconds, kind, chords=None):
    """the chords of `bars` played with each bar's beats at where(bar + beat/4) seconds: kind 0 an organ with a kick, 1 a plucked string with a hat and a kick"""
    y = np.zeros(int(seconds * R))
    noise = np.random.default_rng(kind)
    for n, k in enumerate(bars):
        root, third = (chords or CHORDS)[k]
        for b in range(4):
            i, j = int(where(n + b / 4) * R), int(where(n + (b + 1) / 4) * R)
            if i < 0 or j > len(y):
                continue
            t = np.arange(j - i) / R
            env = np.exp(-6 * t) if kind else np.minimum(1, t * 60) * np.minimum(1, (t[-1] - t) * 60)
            for s, deg in enumerate((0, third, 7)):
                f = 220 * 2 ** ((root + deg) / 12)
                y[i:j] += 0.12 * env * sum(np.sin(2 * np.pi * f * h * t) / h for h in ((1, 2, 3) if kind else (1, 3)))
            y[i:j] += 0.5 * np.exp(-30 * t) * np.sin(2 * np.pi * 60 * t)
            m = min(len(t), 2000)
            y[i:i + m] += (0.25 if kind else 0.2) * noise.standard_normal(m) * np.exp(-np.arange(m) / 300)
    return y.astype("float32")


def voice_of(bars, where, seconds):
    """a sung note at the first beat of each bar of `bars`, 0.7 s; and their starts"""
    y, at = np.zeros(int(seconds * R)), []
    for n in bars:
        i = int(where(n) * R)
        t = np.arange(int(0.7 * R)) / R
        y[i:i + len(t)] += 0.4 * np.minimum(1, t * 100) * np.minimum(1, (0.7 - t) * 20) * sum(np.sin(2 * np.pi * 330 * h * t) / h for h in (1, 2, 3, 4))
        at.append(where(n))
    return y.astype("float32"), at


def main():
    abc = 'X:1\nT:\nM:3/4\nL:1/16\nQ:1/4=90\nV: Vocal clef=treble name="Vocal Melody" snm="Vocal"\nV: Ins clef=treble name="Ins Melody" snm="Inst."\nK:C\n% verse\nV: Vocal\n"C"z12|"G"z12|\nV: Ins\nZ2|\n'
    b, bar = A.clock_of(abc)
    check("clock_of: 90 in 3/4 is a beat of 0.667 s and a bar of 2 s", abs(b - 2 / 3) < 1e-6 and abs(bar - 2) < 1e-6, (b, bar))
    two = abc.replace("M:3/4", "M:2/4").replace('"C"z12|"G"z12|\nV: Ins\nZ2|', '"C"z8|\nV: Ins\nZ|\nV: Vocal\nM:4/4\n"G"z16|"C"z16|\nV: Ins\nM:4/4\nZ2|')
    b, bar = A.clock_of(two)
    check("  one bar of 2/4 before a song in 4/4: the bar is the song's four beats (3497)", abs(b - 2 / 3) < 1e-6 and abs(bar - 8 / 3) < 1e-6, (b, bar))
    try:
        A.clock_of("not a score")
        check("  a score that does not read is refused", False)
    except ValueError as e:
        check("  a score that does not read is refused, in words", "could not be read" in str(e), e)

    with tempfile.TemporaryDirectory(prefix="instru-3486-") as tmp:
        tmp = Path(tmp)
        n = 48
        song_at = lambda x: x * BAR                                        # noqa: E731
        song = band(range(n), song_at, n * BAR + 1, 0)
        sung = [k for k in range(4, 44) if k % 4 != 3]                     # every fourth bar the voice rests
        voc, starts = voice_of(sung, song_at, n * BAR + 1)
        sf.write(tmp / "band.wav", song, R)
        sf.write(tmp / "voc.wav", voc, R)
        sf.write(tmp / "song.wav", song + voc, R)
        kept = [k for k in range(n) if k not in (19, 20)]                  # two bars left out, 0.4 s late, 2 % slower
        new_at = lambda x: 0.4 + x * BAR * 1.02                            # noqa: E731
        sf.write(tmp / "new.wav", band(kept, new_at, len(kept) * BAR * 1.02 + 1.5, 1), R)
        place = {k: new_at(i) for i, k in enumerate(kept)}

        fo = A.follow(tmp / "song.wav", tmp / "new.wav", BEAT, BAR)
        want = np.interp(fo["t"], [place[k] for k in kept], [place[k] - song_at(k) for k in kept])
        far = np.array([min(abs(t - place[18]), abs(t - place[21]), abs(t - place[21] - 2)) for t in fo["t"]]) > 2.5
        err = np.abs(fo["offset"] - want)[far & (fo["t"] > 3) & (fo["t"] < place[46])]
        check("follow: another band, late and slower, found: median within 30 ms, 95 % within 60", np.median(err) < 0.03 and np.percentile(err, 95) < 0.06, (np.median(err), np.percentile(err, 95)))
        js = [(float(fo["t"][j]), float((fo["offset"][j] - fo["offset"][j - 1]) / BAR)) for j in fo["jumps"]]
        check("  one jump, two bars back, where the bars are missing", len(js) == 1 and abs(js[0][1] + 2) < 0.15 and abs(js[0][0] - place[21]) < 2.5, js)
        check("  its judge, the onsets it never heard: sure", fo["check"]["within"] >= A.SURE, fo["check"])

        plus = list(range(24)) + [23] + list(range(24, n))                 # a bar played twice
        p_at = lambda x: x * BAR * 0.99                                    # noqa: E731
        sf.write(tmp / "plus.wav", band(plus, p_at, len(plus) * BAR + 1, 1), R)
        f2 = A.follow(tmp / "song.wav", tmp / "plus.wav", BEAT, BAR)
        js = [(float(f2["t"][j]), float((f2["offset"][j] - f2["offset"][j - 1]) / BAR)) for j in f2["jumps"]]
        check("  a bar added: one jump forward, one bar", len(js) == 1 and abs(js[0][1] - 1) < 0.15 and abs(js[0][0] - p_at(24.5)) < 3, js)

        other = [(int(r), int(t)) for r, t in zip(np.random.default_rng(7).integers(0, 12, 60), np.random.default_rng(8).integers(3, 5, 60))]
        o_at = lambda x: 0.13 + x * BAR * 1.09 + 0.12 * np.sin(x * 1.7)    # noqa: E731
        sf.write(tmp / "other.wav", band(range(n), o_at, n * BAR * 1.09 + 2, 1, other), R)
        f3 = A.follow(tmp / "song.wav", tmp / "other.wav", BEAT, BAR)
        check("  another song altogether, its beat near the same: its likeness says no", f3["likeness"] < A.LIKE <= fo["likeness"], (f3["likeness"], fo["likeness"]))

        far = lambda hops: A.sure({"check": {"within": 1.0}, "likeness": 0.7, "offset": np.concatenate([[0.0], np.cumsum(np.array(hops) * BAR)]), "jumps": list(range(1, len(hops) + 1))}, BAR)   # noqa: E731
        check("  bars left out or added, up to six in all, are still the song; more, or a jump of no whole bar, are not", far([]) and far([-4]) and far([-1, 1]) and not far([-3, 1, 4]) and not far([0.6]))

        level = np.sqrt(np.convolve((np.abs(voc[: len(voc) // 960 * 960]).reshape(-1, 960) ** 2).mean(1), np.ones(5) / 5, "same"))
        parts, said = A.pieces(fo, level, 50, BAR)
        near = min((abs(said[0]["at"] - s) for s in starts), default=9)
        check("pieces: two, the bars left out named (−2), the cut not on a sung note's start", len(parts) == 2 and said[0]["bars"] == -2 and near > 0.1, (len(parts), said))
        p2, s2 = A.pieces(f2, level, 50, BAR)
        check("  a bar added: the voice waits (the second piece begins where the first left the song)", len(p2) == 2 and s2[0]["bars"] == 1 and p2[1]["knots"][0][0] >= p2[0]["knots"][-1][0] - 0.05, (p2[0]["knots"][-1], p2[1]["knots"][0]))
        check("  and nothing of it is lost: the second piece begins at the very second the first stopped at (3497)", abs(p2[1]["knots"][0][0] - p2[0]["knots"][-1][0]) < 0.01, (p2[0]["knots"][-1], p2[1]["knots"][:2]))
        begun = {"t": (np.arange(40) + 0.5) * BEAT, "offset": np.full(40, 0.9), "jumps": [], "seconds": [20.0, 20.9]}
        p4, _none = A.pieces(begun, level, 50, BAR)
        check("  an arrangement that begins 0.9 s later: the voice is laid from the song's own start (3497)", p4[0]["knots"][0] == [0.0, 0.9] and p4[0]["new"][0] == 0.9, p4[0]["knots"][:2])
        twice = {"t": (np.arange(60) + 0.5) * BEAT, "offset": np.repeat([0.0, 2 * BAR, 3 * BAR], [30, 5, 25]), "jumps": [30, 35], "seconds": [60 * BEAT, 60 * BEAT]}
        p5, _two = A.pieces(twice, level, 50, BAR)
        check("  two bars added and one more before they are over: the voice waits through both and goes on where it stopped (3497)",
              len(p5) == 2 and abs(p5[1]["knots"][0][0] - p5[0]["knots"][-1][0]) < 0.01, [(p["knots"][0], p["knots"][-1]) for p in p5])

        rep = A.voice({"arrangement": tmp / "new.wav", "song": tmp / "song.wav", "song_vocals": tmp / "voc.wav", "song_band": tmp / "band.wav", "beat_s": BEAT, "bar_s": BAR}, tmp / "out")
        v, _ = sf.read(tmp / "out" / "vocals.flac")
        i, _ = sf.read(tmp / "out" / "instrumental.flac")
        m, _ = sf.read(tmp / "out" / "audio.wav")
        env = np.abs(v).max(1)
        top = env.max()
        late = []
        for k in sung:
            if k in (19, 20) or k in (18, 21):
                continue
            a = int((place[k] - 0.25) * R)
            late.append((a + int(np.argmax(env[a: a + R // 2] > 0.3 * top))) / R - place[k])
        check("voice: every sung note starts on its bar in the arrangement (median within 25 ms, all within 80)", np.median(np.abs(late)) < 0.025 and np.max(np.abs(late)) < 0.08, (np.median(np.abs(late)), np.max(np.abs(late))))
        check("  the two stems sum to the take (24-bit apart at most), each as long as the arrangement", len(v) == len(i) == len(m) == sf.info(tmp / "new.wav").frames and np.abs(v + i - m).max() < 3e-7 * 2, np.abs(v + i - m).max())
        check("  the report: followed, two pieces, the bars, sure, nothing held by the stretch's limit", rep["way"] == "followed" and rep["pieces"] == 2 and rep["changed"][0]["bars"] == -2 and rep["sure"] and rep["held"] == 0 and rep["loudness"]["backing"] is not None,
              {k: rep[k] for k in ("pieces", "changed", "sure", "held", "tempo")})
        lone = A.voice({"arrangement": tmp / "new.wav", "song": tmp / "song.wav", "song_vocals": tmp / "voc.wav", "song_band": tmp / "band.wav", "lane": True}, tmp / "lane")
        x, _ = sf.read(tmp / "lane" / "voice.flac")
        gain = 10 ** ((rep["loudness"]["lowered_db"] - lone["lane_lowered_db"]) / 20)   # v by its own run's lowering: the two runs' peaks differ (3497)
        check("for the DAW: the voice alone, as loud as against the arrangement as it is; with no score, by the beat heard (a bar of 2.04 s)",
              abs(20 * np.log10(np.sqrt((x ** 2).mean()) / np.sqrt(((v * gain) ** 2).mean()))) < 0.3 and abs(lone["bar_s"] - 2.04) < 0.05 and lone["changed"][0]["bars"] == -2, (np.sqrt((x ** 2).mean()), np.sqrt(((v * gain) ** 2).mean()), lone["bar_s"], lone["changed"]))

        import lab
        import subprocess
        import upload_guard
        lab.KIT = tmp
        whole, why = lab._wav_whole(tmp / "band.wav")
        said = upload_guard.inspect(whole)
        pipe = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-i", str(tmp / "band.wav"), "-ac", "1", "-ar", "24000", "-c:a", "pcm_s16le", "-f", "wav", "-"], capture_output=True).stdout
        try:
            upload_guard.inspect(pipe)
            refused = ""
        except ValueError as e:
            refused = str(e)
        check("_wav_whole: what the transcriber is sent passes the gate (24 kHz, one side); the same sound out of a pipe is refused as cut off", not why and "ends before" in refused and said is not None, (why, refused))
        check("  a file that is no sound is said, not sent", lab._wav_whole(tmp / "none.xyz")[1] != "")
        sf.write(tmp / "mute.wav", voc * 0, R)
        try:
            A.voice({"arrangement": tmp / "new.wav", "song": tmp / "song.wav", "song_vocals": tmp / "mute.wav", "song_band": tmp / "band.wav", "beat_s": BEAT, "bar_s": BAR}, tmp / "none")
            check("  a song without a voice is refused in words", False)
        except ValueError as e:
            check("  a song without a voice is refused in words", "no voice" in str(e), e)
        sf.write(tmp / "ghost.wav", voc * 0.01, R)                         # what a split leaves of a song nobody sings: 40 dB under
        try:
            A.voice({"arrangement": tmp / "new.wav", "song": tmp / "song.wav", "song_vocals": tmp / "ghost.wav", "song_band": tmp / "band.wav", "beat_s": BEAT, "bar_s": BAR}, tmp / "ghost")
            check("  and the ghost of one, 40 dB under the band, is never raised to be its voice (3497)", False)
        except ValueError as e:
            check("  and the ghost of one, 40 dB under the band, is never raised to be its voice (3497)", "no voice" in str(e), e)

        import librosa
        long = librosa.resample(song, orig_sr=R, target_sr=22050)
        al = backing.align(long[: 40 * 22050], long[: 60 * 22050], 22050, [2.0 * k for k in range(20)], (1.0, 58.0))
        check("backing._path: a take longer than its backing is aligned, not an error", all(abs(a - b) < 0.1 for a, b in al["knots"][1:-1]), al["knots"][:4])
    print(f"\ntest_instru_3486: {passed} passed, {failed} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
