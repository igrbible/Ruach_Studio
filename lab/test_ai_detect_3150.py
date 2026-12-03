"""HERESY 3150: the AI detector (lab/ai_detect.py, lab/sonics_net.py, the Refiner's step builtin_steps/ruach/detector.py).
    python3 lab/test_ai_detect_3150.py

Without the weights here (models/refiner/detector/) the runs are skipped and said; the arithmetic and the step's spec are checked always."""
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import ai_detect as A  # noqa: E402
import plugins as pk  # noqa: E402

bad, skipped = [], []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:300] + ")"))
    if not ok:
        bad.append(what)


# ── the Fréchet distance ─────────────────────────────────────────────────────────────────────────────────────────────────────────────────
rng = np.random.default_rng(3150)
a = rng.normal(size=(400, 24))
b = rng.normal(size=(400, 24)) * 1.5 + 0.3
mu1, s1 = A.stats(a)
mu2, s2 = A.stats(b)
check("the distance of a set to itself is 0", abs(A.frechet(mu1, s1, mu1, s1)) < 1e-8, A.frechet(mu1, s1, mu1, s1))
try:
    from scipy.linalg import sqrtm
    ref = float((mu1 - mu2) @ (mu1 - mu2) + np.trace(s1) + np.trace(s2) - 2 * np.trace(sqrtm(s1 @ s2).real))
    check("the symmetric form gives the textbook one (scipy's sqrtm of Σ1Σ2)", abs(A.frechet(mu1, s1, mu2, s2) - ref) < 1e-6 * max(1, ref), (A.frechet(mu1, s1, mu2, s2), ref))
except ImportError:
    skipped.append("scipy")
check("it is symmetric", abs(A.frechet(mu1, s1, mu2, s2) - A.frechet(mu2, s2, mu1, s1)) < 1e-6)
few = a[:10]                                            # a take of fewer frames than dimensions: a covariance of rank 9 in 24, handled as it is
fm, fs = A.stats(few)
d = A.frechet(fm, fs, mu1, s1)
check("fewer frames than dimensions: a finite, non-negative distance", np.isfinite(d) and d >= 0, d)
shift = A.frechet(mu1 + 1.0, s1, mu1, s1)
check("a mean moved by 1 in each of 24 dimensions: exactly 24", abs(shift - 24) < 1e-6, shift)

# ── the weights: each pinned, summed, licensed ───────────────────────────────────────────────────────────────────────────────────────────
rows = [r for part in A.WEIGHTS.values() for r in part]
check("every weight file has its bytes, a SHA-256, an https address at a pinned revision and a licence",
      all(r[1] > 0 and re.fullmatch(r"[0-9a-f]{64}", r[2]) and r[3] and all(u.startswith("https://") and re.search(r"/[0-9a-f]{40}/", u) for u in r[3]) and r[4]
          for r in rows), [r[0] for r in rows if not re.fullmatch(r"[0-9a-f]{64}", r[2])])
check("the parts: SONICS gamma-5s, beta-5s, alpha-120s, the fakeprint, the version head, LAION-CLAP music",
      sorted(A.WEIGHTS) == sorted(["gamma-5s", "beta-5s", "alpha-120s", "fakeprint", "version", "clap"]), sorted(A.WEIGHTS))
check("about 1 GB in all", 0.9e9 < sum(r[1] for r in rows) < 1.1e9, sum(r[1] for r in rows))

# ── the step as the lab reads it ─────────────────────────────────────────────────────────────────────────────────────────────────────────
plugs, errs = pk.load_all(HERE / "no-such-user-plugins", HERE / "builtin_steps")
step = next((s for p in plugs for s in p["steps"] if p["id"] == "ruach" and s["id"] == "detector"), None)
check("the Studio's own step «AI detector» reads whole", step is not None and not errs, errs)
if step:
    check("  a look on a file, on the processor, after the Artifacts", step["group"] == "look" and step["input"] == "file" and not step["gpu"] and step["after"] == "inspectPanel",
          {k: step[k] for k in ("group", "input", "gpu", "after")})
    ref = step["params"][0] if step["params"] else {}
    check("  its one choice: FMA-Pop by default, the workspace «FAD reference», no FAD",
          ref.get("key") == "reference" and ref.get("default") == "fma-pop" and [o[0] for o in ref.get("options", [])] == ["fma-pop", "workspace", "none"], ref)
    order = [s["id"] for p in plugs if p["id"] == "ruach" for s in p["steps"]]
    check("  beside Before and after", order.index("detector") == order.index("report") + 1, order)

# ── a run, where the weights are here ────────────────────────────────────────────────────────────────────────────────────────────────────
have = all((A.HOME / r[0]).is_file() and (A.HOME / r[0]).stat().st_size == r[1] for r in rows)
if not have:
    skipped.append("the runs: the weights are not in " + str(A.HOME))
else:
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        sr = 48000
        t = np.arange(sr * 40) / sr
        x = 0.2 * np.sin(2 * np.pi * 220 * t) * (1 + 0.5 * np.sin(2 * np.pi * 0.5 * t)) + 0.02 * rng.normal(size=t.size)
        src = td / "made.wav"
        sf.write(str(src), np.stack([x, np.roll(x, 37)], 1).astype(np.float32), sr, subtype="PCM_24")
        home = td / "home"                                  # the Studio's weights, and a reference of its own made here
        for top in ("sonics", "soulless", "clap"):
            (home / top).parent.mkdir(parents=True, exist_ok=True)
            os.symlink(A.HOME / top, home / top)
        frames = rng.normal(scale=0.05, size=(600, 512))
        A.save_stats(home / A.REFERENCE["file"], frames, ["made"], name="made-up")
        env = dict(os.environ, RUACH_DETECTOR_HOME=str(home))
        for want, fad in (("fma-pop", True), ("none", False)):
            out = td / ("out-" + want)
            pf = td / (want + ".json")
            pf.write_text(json.dumps({"reference": want}))
            p = subprocess.run([sys.executable, str(HERE / "builtin_steps/ruach/detector.py"), str(src), str(out), str(pf)], capture_output=True, text=True, env=env)
            r = pk.result(p.stdout) if p.returncode == 0 else None
            check(f"a run ({want}): its report, its JSON and its picture land, the step's last line read", r is not None and
                  [f["file"] for f in r["files"]] == ["report.txt", "report.json", "sonics.svg"] and all((out / f["file"]).is_file() for f in r["files"]), p.stderr[-400:])
            if not r:
                continue
            rep = json.loads((out / "report.json").read_text(encoding="utf-8"))
            v = rep["verdict"]["audio_only"]
            check(f"  ({want}) the verdict: P(AI) in [0, 1] and its word; one stretch for a 40-s file",
                  0 <= v["p"] <= 1 and v["verdict"] in A.VERDICTS and len(rep["verdict"]["stretches"]) == 1, v)
            s = rep["sonics"]
            check(f"  ({want}) SONICS over the whole file: 15 windows of 5 s a 2.5 s apart, alpha-120s at its crop",
                  len(s["windows_at"]) == 15 and len(s["gamma-5s"]["windows"]) == 15 and 0 <= s["alpha-120s"]["p"] <= 1, (len(s["windows_at"]), s["alpha-120s"]))
            if fad:
                check("  (fma-pop) the FAD against the reference here: a number, its frames 31 (10-s windows a second apart over 40 s)",
                      rep["fad"]["fad"] is not None and rep["fad"]["fad"] >= 0 and rep["fad"]["frames"] == 31 and r["measure"]["fad"] == rep["fad"]["fad"], rep["fad"])
            else:
                check("  (none) no FAD asked, none made", "fad" not in rep and r["measure"]["fad"] is None, rep.get("fad"))
            check(f"  ({want}) its summary says the verdict in a line", r["summary"].startswith(A.VERDICTS[v["verdict"]]) and len(r["summary"]) <= 300, r["summary"])
            svg = (out / "sonics.svg").read_text(encoding="utf-8")
            check(f"  ({want}) the picture is an SVG with both 5-s lines", svg.startswith("<svg") and svg.count("<polyline") == 2 and svg.rstrip().endswith("</svg>"))
        # the workspace reference with no such workspace: said, never a made-up number
        out = td / "out-ws"
        pf = td / "ws.json"
        pf.write_text(json.dumps({"reference": "workspace"}))
        p = subprocess.run([sys.executable, str(HERE / "builtin_steps/ruach/detector.py"), str(src), str(out), str(pf)], capture_output=True, text=True,
                           env=dict(env, RUACH_DETECTOR_HOME=str(home)))
        r = pk.result(p.stdout) if p.returncode == 0 else None
        check("the workspace «FAD reference» empty or not there: no FAD, and the summary says why", r is not None and r["measure"]["fad"] is None and "no FAD" in r["summary"],
              (r or {}).get("summary") or p.stderr[-300:])

print(("\n" + str(len(bad)) + " FAILED: " + "; ".join(bad)) if bad else "\nall ok" + (" (skipped: " + "; ".join(skipped) + ")" if skipped else ""))
sys.exit(1 if bad else 0)
