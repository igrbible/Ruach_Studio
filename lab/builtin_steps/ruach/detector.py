"""HERESY 3150 · AI detector: the take, or any file of its tree, read by three instruments (lab/ai_detect.py): the ensemble's verdict (the
detector the Studio ran until 2.1.0), SONICS alone over the whole take, and the Fréchet Audio Distance to real music. On the processor, as
the Studio's other looks; the weights come on its first run (about 1 GB, models/refiner/detector/), each file held to its SHA-256.

    detector.py AUDIO OUTDIR PARAMS.json      PARAMS: reference = fma-pop (the default) | workspace | none

Prints its one line of JSON: the report (text and JSON), the picture of SONICS over the take, a summary, the measure."""
import json
import os
import sys
import time
from pathlib import Path

os.environ["CUDA_VISIBLE_DEVICES"] = ""                 # a look on the processor: never a card of the Studio's or the lab's jobs
THREADS = str(max(1, min(8, (os.cpu_count() or 2) // 2)))   # half the processor at most, eight threads: the engine and the page keep theirs
for k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMBA_NUM_THREADS"):
    os.environ.setdefault(k, THREADS)
LAB = Path(__file__).resolve().parent.parent.parent      # lab/builtin_steps/ruach → lab
sys.path.insert(0, str(LAB))
import ai_detect as A  # noqa: E402


def main():
    t0 = time.time()
    audio, out = Path(sys.argv[1]), Path(sys.argv[2])
    p = json.loads(Path(sys.argv[3]).read_text(encoding="utf-8") or "{}")
    want = p.get("reference") if p.get("reference") in ("fma-pop", "workspace", "none") else "fma-pop"
    import torch
    torch.set_num_threads(int(THREADS))
    det = A.Detector("cpu")
    ref, name = None, None
    if want == "fma-pop":
        ref, name = A.default_reference(), "FMA-Pop"
    elif want == "workspace":
        ref, name = A.workspace_reference(det, LAB.parent), f"the workspace «{A.REF_WORKSPACE}»"
    r = A.detect(det, audio, ref, want_fad=want != "none", ref_name=name)
    if want != "none" and not ref:
        r["fad"]["why"] = ("FMA-Pop's statistics are not on this machine yet" if want == "fma-pop" else
                           f"the workspace «{A.REF_WORKSPACE}» holds no take: import real recordings into it")
    out.mkdir(parents=True, exist_ok=True)
    (out / "report.json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
    (out / "report.txt").write_text(A.text(r) + "\n", encoding="utf-8")
    (out / "sonics.svg").write_text(A.svg(r), encoding="utf-8")
    v = r["verdict"]["audio_only"]
    L = r["sonics"]["alpha-120s"]
    f = (r.get("fad") or {}).get("fad")
    said = (f"{A.VERDICTS[v['verdict']]} · P(AI) {v['p']:.2f} · SONICS 120 s {L['p']:.2f}, 5 s {r['sonics']['gamma-5s']['top3']:.2f}/"
            f"{r['sonics']['beta-5s']['top3']:.2f}" + (f" · FAD {f:.2f} to {r['fad']['reference']}" if f is not None else
                                                       (f" · no FAD: {r['fad']['why']}" if "fad" in r else "")))
    print(json.dumps({"files": [{"name": "AI detector report", "file": "report.txt"}, {"name": "AI detector report · JSON", "file": "report.json"},
                                {"name": "SONICS over the take (picture)", "file": "sonics.svg"}],
                      "summary": said[:300],
                      "measure": {"verdict": v["verdict"], "p_ai": v["p"], "sonics_120s": L["p"], "fad": f,
                                  "fad_reference": (r.get("fad") or {}).get("reference")},
                      "took": round(time.time() - t0, 1)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
