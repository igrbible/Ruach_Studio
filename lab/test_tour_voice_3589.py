"""HERESY 3589: the Guided Tour's voices fetched on the user's word (tour_voice.py), against a made-up Hugging Face on this machine: a whole fetch, one cut short and gone on with from its bytes,
damaged once and always, a refusal, no network, no room on the disk, stopped by hand, a room recorded anew; and the real docs/tour/voices.json against the words it belongs to.
Standard library only. python3 lab/test_tour_voice_3589.py"""
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else f"  ({str(got)[:300]})"))
    if not ok:
        bad.append(what)


DATA = {"welcome.opus": os.urandom(300_000), "writer.opus": os.urandom(200_000)}
MODE, ASKED = {"how": "whole"}, []


class HF(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        name, rng = self.path.rsplit("/", 1)[1], self.headers.get("Range")
        ASKED.append((self.path, rng, self.headers.get("Authorization")))
        b, how = DATA[name], MODE["how"]
        if how == "refused":
            return self.send_error(503)
        if how == "damaged" or (how == "damaged once" and not MODE.get("spoiled")):
            MODE["spoiled"] = True
            b = b[:1000] + b"x" + b[1001:]
        at = int(re.match(r"bytes=(\d+)-", rng)[1]) if rng and how != "no ranges" else 0
        self.send_response(206 if at else 200)
        self.send_header("Content-Length", str(len(b) - at))
        self.end_headers()
        out = b[at:]
        if how == "cut" and name == "writer.opus":
            self.wfile.write(out[:120_000])
            self.wfile.flush()
            return self.connection.close()
        if how == "slow":
            for i in range(0, len(out), 4096):
                try:
                    self.wfile.write(out[i:i + 4096])
                except OSError:
                    return
                time.sleep(0.01)
            return
        self.wfile.write(out)


srv = ThreadingHTTPServer(("127.0.0.1", 0), HF)
threading.Thread(target=srv.serve_forever, daemon=True).start()
os.environ["RUACH_HF_ENDPOINT"] = f"http://127.0.0.1:{srv.server_port}"
for k in ("HTTP_PROXY", "http_proxy", "ALL_PROXY", "all_proxy"):
    os.environ.pop(k, None)
import hf_access  # noqa: E402
import tour_voice as tv  # noqa: E402

KIT = Path(tempfile.mkdtemp(prefix="tour-voice-"))
rows = lambda: [{"name": n, "size": len(b), "sha256": hashlib.sha256(b).hexdigest()} for n, b in DATA.items()]


def lay():
    (KIT / "docs/tour").mkdir(parents=True, exist_ok=True)
    (KIT / "docs/tour/voices.json").write_text(json.dumps({"repo": "goldhub/Ruach_Studio_Models_v2", "folder": "tour-voice", "packs": {"es": {"minutes": 1, "files": rows()}}}))


def fresh(how):
    shutil.rmtree(tv.home(KIT, "es").parent, ignore_errors=True)
    lay()
    MODE.clear()
    MODE["how"] = how
    ASKED.clear()


def go(lang="es"):
    tv.fetch(KIT, {"lang": lang})
    for _ in range(600):
        if not tv.running():
            return tv.state(KIT, lang)
        time.sleep(0.02)
    raise SystemExit("it never ends")


try:
    fresh("whole")
    s = tv.state(KIT, "es")
    check("before: a pack, no room here, all of it to come", s["pack"] and s["rooms"] == [] and s["missing"] == s["bytes"] == 500_000 and s["job"] is None, s)
    check("a language that has no pack says so", tv.state(KIT, "ja")["pack"] is False)
    s = go()
    check("fetched whole: both rooms here, nothing to come", s["rooms"] == ["welcome", "writer"] and s["missing"] == 0 and s["job"]["state"] == "done" and s["job"]["got"] == 500_000, s)
    check("  the bytes are the ones sent, no piece left beside them", (tv.home(KIT, "es") / "writer.opus").read_bytes() == DATA["writer.opus"] and not list(tv.home(KIT, "es").glob("*.part")))
    check("  from the repository's folder at its pin, «main» without one; no token sent", ASKED[0][0] == "/goldhub/Ruach_Studio_Models_v2/resolve/main/tour-voice/es/welcome.opus" and all(a[2] is None for a in ASKED), ASKED)
    check("  the lab gives the file by its name", tv.file(KIT, "es", "welcome.opus").is_file())
    for name in ("../../../docs/tour/voices.json", "x.opus"):
        try:
            tv.file(KIT, "es", name)
            check("  and no other", False, name)
        except FileNotFoundError:
            check(f"  and no other ({name})", True)
    ASKED.clear()
    go()
    check("  asked again: nothing is fetched twice", ASKED == [], ASKED)
    (KIT / "heresy").mkdir()
    (KIT / "heresy/hf-revisions.txt").write_text("goldhub/Ruach_Studio_Models_v2 aaaa\ngoldhub/Ruach_Studio_Models_v2#tour-voice " + "b" * 40 + "\n")
    fresh("whole")
    go()
    check("  with a pin: from that commit", "/resolve/" + "b" * 40 + "/" in ASKED[0][0], ASKED[0])
    shutil.rmtree(KIT / "heresy")

    fresh("whole")
    tv.fetch(KIT, {"lang": "es", "first": "writer"})
    while tv.running():
        time.sleep(0.02)
    check("the room in hand comes first", [a[0].rsplit("/", 1)[1] for a in ASKED] == ["writer.opus", "welcome.opus"], ASKED)

    fresh("cut")
    s = go()
    check("cut short: said as no network, one room here, the piece counted", s["job"]["state"] == "failed" and s["job"]["why"] == "offline" and s["rooms"] == ["welcome"] and 0 < s["missing"] < 200_000, s)
    check("  its room is not served while it is a piece", not (tv.home(KIT, "es") / "writer.opus").exists())
    MODE["how"], n = "whole", 200_000 - s["missing"]
    ASKED.clear()
    s = go()
    check("  gone on with: only the rest is asked for, and it is whole", s["rooms"] == ["welcome", "writer"] and [a[1] for a in ASKED] == [f"bytes={n}-"], ASKED)
    fresh("cut")
    go()
    MODE["how"] = "no ranges"
    s = go()
    check("  a server that knows no ranges: begun anew, whole all the same", s["rooms"] == ["welcome", "writer"], s)

    fresh("damaged once")
    s = go()
    check("damaged once: thrown away, asked again, whole", s["rooms"] == ["welcome", "writer"] and len(ASKED) == 3, ASKED)
    fresh("damaged")
    s = go()
    check("damaged every time: said, and nothing of it kept", s["job"]["why"] == "damaged" and s["rooms"] == [] and not list(tv.home(KIT, "es").iterdir()), s)
    fresh("refused")
    s = go()
    check("refused: said with its number", s["job"]["why"] == "refused" and s["job"]["n"] == 503, s)
    fresh("whole")
    was, hf_access.HF = hf_access.HF, "http://127.0.0.1:9"
    s = go()
    hf_access.HF = was
    check("no network: said plainly", s["job"]["why"] == "offline" and "No network" in s["job"]["say"], s)
    fresh("whole")
    free, tv.shutil.disk_usage = tv.shutil.disk_usage, lambda p: type("D", (), {"free": 1000})
    s = go()
    tv.shutil.disk_usage = free
    check("no room on the disk: said before a byte comes", s["job"]["why"] == "disk" and not ASKED, s)

    fresh("slow")
    tv.fetch(KIT, {"lang": "es"})
    time.sleep(0.15)
    mid = tv.state(KIT, "es")["job"]
    tv.stop()
    for _ in range(200):
        if not tv.running():
            break
        time.sleep(0.02)
    s = tv.state(KIT, "es")
    check("stopped by hand: it was under way, it ends, what has come is kept", mid["state"] == "running" and 0 < mid["got"] < 500_000 and s["job"]["state"] == "stopped" and s["missing"] < 500_000, [mid, s])

    fresh("whole")
    go()
    DATA["writer.opus"] = os.urandom(210_000)
    lay()
    s = tv.state(KIT, "es")
    check("a room recorded anew in a later version: the old recording is not served over the new times, that room alone is to come", s["rooms"] == ["welcome"] and s["missing"] == 210_000, s)
    ASKED.clear()
    s = go()
    check("  and it alone is fetched", len(ASKED) == 1 and s["rooms"] == ["welcome", "writer"], ASKED)
    for body, scope, what in (({"lang": "es"}, "claude", "a test page"), ({"lang": "ja"}, "", "a language with no pack"), ({"lang": "../es"}, "", "no language at all")):
        try:
            tv.fetch(KIT, body, scope)
            check("refused: " + what, False)
        except ValueError:
            check("refused: " + what, True)
finally:
    shutil.rmtree(KIT, ignore_errors=True)
    srv.shutdown()

print("the packs as they ship")
ROOT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE.parent
f = ROOT / "docs/tour/voices.json"
if not f.is_file():
    check("docs/tour/voices.json is there", False)
else:
    d = json.loads(f.read_text(encoding="utf-8"))
    whole = json.loads((ROOT / "docs/tour/rooms.json").read_text(encoding="utf-8"))
    told = [r["id"] for r in whole["rooms"] if r.get("steps")]
    for l, p in d["packs"].items():
        names = sorted(x["name"] for x in p["files"])
        check(f"{l}: every told room has its recording in the pack, {sum(x['size'] for x in p['files']) / 1e6:.1f} MB, sums and sizes as they should be", names == sorted(r + ".opus" for r in told)
              and all(re.fullmatch(r"[0-9a-f]{64}", x["sha256"]) and x["size"] > 1000 for x in p["files"]) and l in whole["whole"], names)
        for r in told:
            head = (ROOT / f"docs/tour/{l}/{r}.vtt").read_text(encoding="utf-8").split("\n\n")[0]
            if f"Voice: {r}.opus" not in head:
                check(f"  {l}/{r}: its words name the recording", False, head)
print(f"\n{'FAIL' if bad else 'ok'}: {len(bad)} wrong")
sys.exit(1 if bad else 0)
