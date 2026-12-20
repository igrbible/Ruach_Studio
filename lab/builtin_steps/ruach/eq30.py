"""HERESY 3476 · Equalizer: the Studio's one equalizer library (lab/eqlib.py: 30 third-octave bands, the players' presets) as a step, the very pass that
makes a take's version B (lab/autoeq.py), so a preset chosen here sounds as it does there. Peaks stay at the source's or under by one plain gain down;
no compressor, no limiter, nothing cut.
    eq30.py AUDIO OUTDIR PARAMS.json   (PARAMS: preset)"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import autoeq  # noqa: E402


def main():
    import soundfile as sf
    t0 = time.time()
    audio, outdir = Path(sys.argv[1]), Path(sys.argv[2])
    p = autoeq.preset_of(json.loads(Path(sys.argv[3]).read_text(encoding="utf-8")).get("preset") or "rock")
    m = autoeq.plan(audio, p)
    with sf.SoundFile(str(outdir / "equalizer.flac"), "w", m["rate"], m["channels"], "PCM_24", format="FLAC") as f:
        autoeq._pass(audio, p, f, m["gain"])
    print(json.dumps({"files": [{"name": "EQ · " + p["name"], "file": "equalizer.flac", "seconds": round(m["seconds"], 2)}],
                      "measure": {"preset": p["id"], "gain_db": m["gain_db"], "peak_before_db": m["peak_a_db"]},
                      "summary": f"{p['name']}, {m['gain_db']:g} dB of plain gain to keep the peaks where they were",
                      "took": round(time.time() - t0, 1)}))


if __name__ == "__main__":
    main()
