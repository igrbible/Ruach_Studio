"""DAW Ф4 · 06, stage A (2.2.0, In the Making; a step of the next release, listed only to a page with Engine → Defaults → «DAW: next features» on):
the Refiner's «Plugin (VST3, LV2)», a plugin of others over one sound. The user's own plugin (the Studio ships none), found where lab/vst_host.py
looks, audited before it loads (lab/vst_audit.py: one that fails is never loaded), run in a process of its own with no network (lab/vst_sandbox.py).
As a step on a file it is a link of the DAW's chain on a lane, a bus or the master (3122); its sound, the same length and rate, the lane's version.
A plugin that crashes takes only its own process: said in words, nothing made, the lab goes on.

    python vst.py AUDIO OUTDIR PARAMS.json
PARAMS: plugin (its name as /lab/vst/plugins gives it), state (JSON: {"values": {knob: value}, "raw": "z:…"}, the raw state set first, the knobs
over it; empty: the plugin's own defaults). HERESY 3262: a raw state's text over vst_host.RAW_TEXT_MAX is refused in words; the plugin's state after
the render, packed, is written beside the sound as plugin-state.txt (not one of its files), where the DAW's insert reads it for the page's link."""
import json
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]
sys.path.insert(0, str(LAB))
import vst_host  # noqa: E402


def main():
    t0 = time.time()
    audio, outdir, pfile = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
    p = json.loads(Path(pfile).read_text(encoding="utf-8"))
    name = str(p.get("plugin") or "").strip()
    if not name:
        raise SystemExit("choose a plugin: none is chosen for this step")
    text = str(p.get("state") or "").strip()
    state = {}
    if text:
        try:
            state = json.loads(text)
        except ValueError:
            if len(text) >= 20000:                         # HERESY 3262: a step's text field holds 20 000 characters (plugins.clean): a state longer came cut
                raise SystemExit(f"the plugin's knobs and state came cut at 20 000 characters: its own state is over the {vst_host.RAW_TEXT_MAX // 1024} KB a link keeps; set its knobs instead") from None
            raise SystemExit("the plugin's knobs did not come whole (their state is not JSON): set them again") from None
        if not isinstance(state, dict):
            raise SystemExit("the plugin's knobs are not a JSON object")
    values = state.get("values") if isinstance(state.get("values"), dict) else {}
    raw = str(state.get("raw") or "")
    if len(raw) > vst_host.RAW_TEXT_MAX:              # HERESY 3262: said, never cut
        raise SystemExit(f"the plugin's own state is {len(raw) // 1024} KB as text, over the {vst_host.RAW_TEXT_MAX // 1024} KB a link keeps: set its knobs instead")
    out = outdir / ("plugin-" + (re.sub(r"[^a-z0-9]+", "-", Path(name.split("#")[-1]).stem.lower()).strip("-")[:40] or "out") + ".flac")
    try:
        r = vst_host.render(name, audio, out, values, raw)
    except (ValueError, RuntimeError) as e:
        raise SystemExit(str(e)) from None
    after = str(r.get("raw") or "")
    if after and len(after) <= vst_host.RAW_TEXT_MAX:   # HERESY 3262: its state after the render, for the link that asked (one too large is not kept: raw_chars says its size)
        (outdir / "plugin-state.txt").write_text(after, encoding="ascii")
    fmt = r.get("format", "vst3").upper()
    said = " · ".join(f"{k} {v}" for k, v in list((r.get("set") or {}).items())[:6])
    title = f"{r.get('name') or Path(name).stem} ({fmt})"
    print(json.dumps({"files": [{"name": title + (f": {said}" if said else ""), "file": out.name, "seconds": r.get("seconds")}],
                      "measure": {"plugin": name, "format": fmt.lower(), "set": r.get("set") or {}, "held_db": r.get("held_db", 0.0),
                                  "peak_in": r.get("peak_in"), "peak_out": r.get("peak_out"), "raw_chars": len(r.get("raw") or ""),
                                  "sandbox": r.get("sandbox") or {"seccomp": 2}, "took": r.get("took")},
                      "summary": f"{title}, in its own process with no network" + (f": {said}" if said else ": its own defaults") +
                                 (f"; {r['held_db']:.1f} dB down to stay under full scale" if r.get("held_db") else ""),
                      "took": round(time.time() - t0, 1)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
