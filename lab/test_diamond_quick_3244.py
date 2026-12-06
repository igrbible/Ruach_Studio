"""HERESY 3244 (the 2.1.0 soak's leftover: «/collection/diamonds 30 s on slow links»; 3204 made one deadline of 30 s, and the first look waited it out):
the 💎 dialog's look (quick) answers within 1.5 s with what is known now and says how many sources are still asked; the next look has them, and a look
while they are asked waits for that asking instead of starting it again beside it. A set known before is shown as it was while it is asked anew. Without
quick, the deadline of 3204 as before. Then the same through a bucket of our own on 127.0.0.1 whose every byte goes at 200 kB/s, shared, as a slow line
carries: the first look in under 2 s, not 30.   .venv/bin/python lab/test_diamond_quick_3244.py"""
import json
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import diamond as D  # noqa: E402

bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:400] + ")"))
    if not ok:
        bad.append(what)


real_manifest = D._manifest
names = [s["name"] for s in D.SOURCES if not s.get("soon")]
slow = set(names[:3])
release = threading.Event()
asked = {}
manifest = {"format": D.FORMAT, "takes": [{"name": "t1", "bytes": 1000}], "published": "2026-12-03"}


def fake(kit, src, refresh=False):
    asked[src["name"]] = asked.get(src["name"], 0) + 1
    if src["name"] in slow:
        release.wait(20)
    out = (dict(manifest, workspace=src["name"]), "")
    D.CACHE[src["name"]] = (time.time(),) + out
    return out


D._manifest = fake
D.CACHE.clear()
check("the module's deadlines: 30 s for a whole look (3204), 1.5 s for the dialog's quick one", D.WAIT == 30 and D.QUICK == 1.5, (D.WAIT, D.QUICK))
with tempfile.TemporaryDirectory() as tmp:
    t0 = time.time()
    out = D.listing(None, Path(tmp), Path(tmp), quick=True)
    took = time.time() - t0
    rows = {x["name"]: x for x in out["sets"]}
    check(f"three sources hanging: the quick look answers in {took:.2f} s (under 2 s), not the 30 s deadline", took < 2.0, took)
    check("  what came is listed as published, with its takes", all(rows[n]["published"] and rows[n]["takes"] == 1 for n in names if n not in slow), rows)
    check("  the three late ones: still asked, not refused («asking» on the row, not published)", all(rows[n].get("asking") and not rows[n]["published"]
          for n in slow), [rows[n] for n in slow])
    check("  the answer says how many are still asked: «still asking 3 sources»", out.get("asking") == 3 and
          out.get("note", "").startswith("still asking 3 sources"), {k: v for k, v in out.items() if k != "sets"})
    t0 = time.time()
    out2 = D.listing(None, Path(tmp), Path(tmp), quick=True)
    took2 = time.time() - t0
    check(f"a second look while they are asked: in {took2:.2f} s, the asking under way waited for, not started again beside it",
          took2 < 2.0 and all(asked[n] == 1 for n in slow) and out2.get("asking") == 3, (took2, {n: asked[n] for n in slow}))
    release.set()
    time.sleep(0.3)
    out3 = D.listing(None, Path(tmp), Path(tmp), quick=True)
    check("the next look after they answered has them all, nothing still asked", all(x["published"] for x in out3["sets"]) and "asking" not in out3,
          {k: v for k, v in out3.items() if k != "sets"})
    # a set known before: shown as it was while it is asked anew (older than TTL)
    release.clear()
    for n in list(D.CACHE):
        D.CACHE[n] = (time.time() - D.TTL - 5,) + D.CACHE[n][1:]
    t0 = time.time()
    out4 = D.listing(None, Path(tmp), Path(tmp), quick=True)
    took4 = time.time() - t0
    rows4 = {x["name"]: x for x in out4["sets"]}
    check(f"sets known before and older than {D.TTL} s: in {took4:.2f} s, the late ones listed as they were, said as asked anew",
          took4 < 2.0 and all(rows4[n]["published"] and rows4[n].get("asking") for n in slow), [rows4[n] for n in slow])
    release.set()
    time.sleep(0.3)
    # without quick: the whole deadline of 3204, as the update's offer of the sets asks
    release.clear()
    D.CACHE.clear()
    D.WAIT = 1
    t0 = time.time()
    out5 = D.listing(None, Path(tmp), Path(tmp))
    took5 = time.time() - t0
    check(f"a look without quick waits its whole deadline as before (shortened to 1 s: {took5:.2f} s)", 0.9 <= took5 < 1.6 and out5.get("asking") == 3,
          (took5, out5.get("asking")))
    release.set()
    time.sleep(0.3)
    D.WAIT = 30
    # the verifier's follow-up (04.12.2026): an ask whose thread ended without an answer (an error _manifest did not catch) is not said as late
    D.CACHE.clear()
    D.ANSWERS.clear()
    died = names[0]

    def dies(kit, src, refresh=False):
        if src["name"] == died:
            raise SystemExit                         # ends the asking thread quietly, as an uncaught error would, ANSWERS left empty
        return fake(kit, src, refresh)
    D._manifest = dies
    t0 = time.time()
    out6 = D.listing(None, Path(tmp), Path(tmp), quick=True)
    took6 = time.time() - t0
    row6 = next(x for x in out6["sets"] if x["name"] == died)
    check(f"an ask that ended without an answer: said so, not «did not answer in 1.5 s», and not counted as asked ({took6:.2f} s)",
          row6["error"] == "the ask for this set ended without an answer (asked again on the next look)" and not row6.get("asking")
          and not row6["published"] and took6 < 1.0, (row6, took6))
    D._manifest = fake
    lab = (HERE / "lab.py").read_text(encoding="utf-8")
    check("lab.py hands ?quick=1 to the listing", 'quick=q.get("quick") == "1"' in lab)

    # ── through a slow line: our own bucket on 127.0.0.1, every byte at 200 kB/s shared ────────────────────────────────────────
    D._manifest = real_manifest
    D._token = lambda: None                          # no token to anyone, the test's own server either
    RATE, body_takes = 200_000, [{"name": f"t{i:04d}", "bytes": 5_000_000, "request": {"lyrics": "la " * 700}} for i in range(400)]
    line = {"free": 0.0}
    lk = threading.Lock()

    class Bucket(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            folder = self.path.split("/resolve/", 1)[-1].split("%2F", 1)[0]
            src = next((s for s in D.SOURCES if s["folder"] == folder and not s.get("soon")), None)
            if not src:
                self.send_response(404)
                self.end_headers()
                return
            data = json.dumps({"format": D.FORMAT, "workspace": src["name"], "published": "2026-12-03", "takes": body_takes}).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            for i in range(0, len(data), 16384):        # the line's one bottleneck: each piece waits its turn at RATE
                piece = data[i:i + 16384]
                with lk:
                    start = max(time.monotonic(), line["free"])
                    line["free"] = start + len(piece) / RATE
                    at = line["free"]
                time.sleep(max(0.0, at - time.monotonic()))
                try:
                    self.wfile.write(piece)
                except OSError:
                    return

    srv = ThreadingHTTPServer(("127.0.0.1", 0), Bucket)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    D.HUB = f"http://127.0.0.1:{srv.server_address[1]}"
    D.CACHE.clear()
    D.ANSWERS.clear()
    size = len(json.dumps({"takes": body_takes}))
    n = len(names)
    t0 = time.time()
    out = D.listing(None, Path(tmp), Path(tmp), quick=True)
    took = time.time() - t0
    whole = n * size / RATE
    check(f"through 200 kB/s: {n} manifests of {size // 1000} kB ({whole:.0f} s of line), the first look in {took:.2f} s (under 2 s, not 30), "
          f"«still asking {out.get('asking')}»", took < 2.0 and out.get("asking", 0) >= n - 1, (took, out.get("asking")))
    end, looks = time.time() + whole + 15, 1
    while time.time() < end:
        time.sleep(2.5)                                # the dialog's own pace
        t1 = time.time()
        out = D.listing(None, Path(tmp), Path(tmp), quick=True)
        looks += 1
        if time.time() - t1 > 2.0:
            check("  no look of the dialog's waits 2 s or more", False, time.time() - t1)
            break
        if not out.get("asking"):
            break
    check(f"  filled in behind: after {time.time() - t0:.0f} s and {looks} looks every set is listed with its {len(body_takes)} takes",
          not out.get("asking") and all(x["published"] and x["takes"] == len(body_takes) for x in out["sets"] if x["name"] in names),
          [(x["name"], x.get("error")) for x in out["sets"] if not x["published"]])
    srv.shutdown()
print("FAILED: " + ", ".join(bad) if bad else "all passed")
sys.exit(1 if bad else 0)
