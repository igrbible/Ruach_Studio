"""Remaster one take with the Debunker v6 pipeline (lab/debunker.py), HERESY 1022.

The Debunker's own gnat() runs as it is, on the settings the page sends: the take itself, or
a set of its stems mixed by the Debunker with a preset and per-stem levels; then metadata
strip, cleanup and fade, de-ess, 432 Hz (or 440: off), loudnorm to LUFS / true peak, export.
The input and the output are measured for loudness (the Debunker's measure_lufs), so the page
can compare them honestly, at the same loudness.

    remaster_job.py TAKE_DIR OUTDIR SETTINGS.json
SETTINGS: {"source": "" | "derived/stems-four" | "derived/stems-vocals" | "derived/ID/file.flac", "preset": "balanced",
           "levels": {"vocals": 0.5, ...}, "cleanup": true, "fade": 0, "trim_start": 0, "trim_end": 0,
           "deess": false, "deess_mode": "subtle", "hz432": true, "loudnorm": true, "lufs": -14, "tp": -1,
           "colour": "" | "vinyl" | "tape" | "room", "colour_db": -36,   (HERESY 1425: a layer under the music, before the loudness)
           "formats": ["wav", "flac"]}
Prints one line of JSON: the files, the loudness in and out, the log.
"""
import contextlib, io, json, os, re, shutil, sys, time
from pathlib import Path

take, outdir, cfg = Path(sys.argv[1]), Path(sys.argv[2]), json.loads(Path(sys.argv[3]).read_text(encoding="utf-8"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import debunker as db  # noqa: E402
import failwords  # noqa: E402
import winx  # noqa: E402
import take_audio  # noqa: E402   HERESY 3571

try:
    winx.need("ffmpeg", "ffprobe")               # HERESY 2989: the Remaster is ffmpeg's filters and ffprobe's measures: their absence said first
except winx.ProgramMissing as e:
    raise SystemExit(f"the Remaster stopped: {e}")

t0 = time.time()
outdir.mkdir(parents=True, exist_ok=True)
n = db.nastrojki_po_umolchaniyu()
src = cfg.get("source") or ""
single = src and (take / src).resolve().is_file()        # HERESY 1030: one file of the tree (a debuzzed take)
if single:
    sf_ = (take / src).resolve()
    if take.resolve() not in sf_.parents:
        raise SystemExit("bad source")
    n.update(input=str(sf_))
    reference = n["input"]
elif src:
    sd = (take / src).resolve()
    if take.resolve() not in sd.parents or not sd.is_dir():
        raise SystemExit("bad stems source")
    # the stems the Debunker mixes: with drums, bass and other present, the instrumental is
    # their sum already and would count twice — it stays out
    names = [p.stem for p in sd.glob("*.flac")]
    try:                                           # HERESY 3576: in a set the user brought, a lane summed here of its parts (an instrumental without «other») is never played beside them
        summed = {f["name"] for f in json.loads((sd / "manifest.json").read_text(encoding="utf-8"))["files"] if f.get("summed")}
    except (OSError, ValueError, KeyError, TypeError):
        summed = set()
    names = [x for x in names if x not in summed]
    use = [x for x in names if not (x == "instrumental" and {"drums", "bass", "other"} <= set(names))
           and not (x == "vocals" and "lead_vocal" in names)   # HERESY 1477: the whole voice beside its lead and backing, once
           and not (x in ("kick", "snare", "toms", "hihat", "ride", "crash") and "drums" in names
                    and x not in (cfg.get("levels") or {}))]   # HERESY 3085: the whole drums, not the kit too; 3097: a piece given a level comes in, the user's choice
    mixdir = outdir / ".stems"
    shutil.rmtree(mixdir, ignore_errors=True)
    mixdir.mkdir()
    given = cfg.get("versions") or {}              # HERESY 1553: a stem's version made before (the chain's), inside the take
    for x in use:
        v = (take / str(given[x])).resolve() if x in given else None
        if v is not None and (take.resolve() not in v.parents or not v.is_file()):
            raise SystemExit(f"bad version of {x}")
        if v is not None and v.suffix.lower() != ".flac":
            import soundfile as sf_v
            a_, r_ = sf_v.read(str(v), dtype="float32", always_2d=True)
            sf_v.write(str(mixdir / f"{x}.flac"), a_, r_, subtype="PCM_24")
        else:
            try:
                os.link(v or sd / f"{x}.flac", mixdir / f"{x}.flac")
            except OSError:                          # HERESY 2934: no hard link (exFAT, FAT32, another drive): a copy
                shutil.copy2(v or sd / f"{x}.flac", mixdir / f"{x}.flac")
    stems = db.find_stems(str(mixdir))
    db.apply_preset(stems, cfg.get("preset", "balanced"))
    for s in stems:                                  # the page's own levels win over the preset
        key = Path(s["path"]).stem
        if key in (cfg.get("levels") or {}):
            s["db_adjust"] = float(cfg["levels"][key])
    n.update(input=str(mixdir), stems=stems, stems_tuned=True)
    reference = str(take_audio.wav(take))
else:
    n.update(input=str(take_audio.wav(take)))
    reference = n["input"]
n.update(output=str(outdir), name="remaster", preset=cfg.get("preset", "balanced"),
         cleanup=bool(cfg.get("cleanup", True)), fade=float(cfg.get("fade", 0)),
         trim_start=float(cfg.get("trim_start", 0)), trim_end=float(cfg.get("trim_end", 0)),
         deess=bool(cfg.get("deess", False)), deess_mode=cfg.get("deess_mode", "subtle"), deess_engine="ffmpeg",
         hz432=bool(cfg.get("hz432", True)), skip_loudnorm=not cfg.get("loudnorm", True),
         lufs=float(cfg.get("lufs", -14)), tp=float(cfg.get("tp", -1)), sr=48000,
         colour=cfg.get("colour") if cfg.get("colour") in db.COLOUR else "", colour_db=max(-60.0, min(-20.0, float(cfg.get("colour_db", -36)))),
         formats=list(cfg.get("formats") or ["wav", "flac"]))
log = io.StringIO()
os.environ["NO_COLOR"] = "1"
with contextlib.redirect_stdout(log):
    ok = db.gnat(n)
shutil.rmtree(outdir / ".stems", ignore_errors=True)
if not ok:
    # HERESY 3573: which step stopped and why, not «see its log» (nobody can: the log went with the folder); the first refusal, the ones after it follow from it
    step, why = "", ""
    for ln in log.getvalue().splitlines():
        m = re.match(r"\s*\u2717\s*(?:FFMPEG \((.*?)\)|(\S+)): (.*)", ln)
        if m:
            step, why = m.group(1) or m.group(2), m.group(3) if m.group(1) else "the loudness under it could not be measured"
            break
    sys.stderr.write(log.getvalue()[-2000:] + "\n")
    step = {"\u041e\u043a\u0440\u0430\u0441\u043a\u0430": "colour", "metadata": "first copy"}.get(step, step)   # the Debunker speaks Russian
    raise SystemExit("the remaster stopped" + (f" at its {step} step: " + failwords.cause(why, "no word") if step else ": its source has no sound to work on"))
files = []
for fmt in n["formats"]:
    p = outdir / f"remaster_FINAL.{fmt}"
    if p.is_file():
        files.append({"name": "remaster" + ("" if fmt == "wav" else " · " + fmt.upper()), "file": p.name, "format": fmt})
(outdir / "debunker.log").write_text(log.getvalue(), encoding="utf-8")
lufs_in = db.measure_lufs(reference)
lufs_out = db.measure_lufs(str(outdir / "remaster_FINAL.wav")) if (outdir / "remaster_FINAL.wav").is_file() else None
print(json.dumps({"files": files, "lufs_in": lufs_in, "lufs_out": lufs_out, "settings": cfg,
                  "took": round(time.time() - t0, 1)}, ensure_ascii=False))
