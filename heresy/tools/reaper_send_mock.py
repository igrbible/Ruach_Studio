"""DAW Ф5 · 07: a stand-in for the Studio's API, for the REAPER action «Send stem to the Studio» run with a stubbed REAPER (heresy/tools/reaper-send-check.lua): the
take's lanes, and the stem's POST recorded (its token, its query, its body) and answered as the lab answers; a token asked as RUACH_API_TOKEN would.
    python3 heresy/tools/reaper_send_mock.py PORT LOG TOKEN"""
import json, sys, urllib.parse
from http.server import BaseHTTPRequestHandler, HTTPServer
PORT, LOG, TOKEN = int(sys.argv[1]), sys.argv[2], sys.argv[3]
T = "20261202-150000-01-song"
seen = []


class H(BaseHTTPRequestHandler):
    def send(self, code, obj):
        b = json.dumps(obj).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)

    def log_message(self, *a):
        pass

    def authorized(self):
        return self.headers.get("Authorization") == "Bearer " + TOKEN

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        seen.append({"m": "GET", "path": u.path, "auth": self.authorized()})
        if not self.authorized():
            return self.send(401, {"error": "a token is asked of callers not on this machine: Authorization: Bearer …"})
        if u.path == f"/api/v1/takes/{T}/lanes":
            return self.send(200, {"name": T, "sets": [{"set": "derived/stems-four", "label": "four", "seconds": 3.5, "rate": 48000,
                                                      "lanes": [{"name": "drums", "title": "Drums"}, {"name": "guitar", "title": "Guitar"}]}]})
        self.send(404, {"error": "no such route"})

    def do_POST(self):
        u = urllib.parse.urlparse(self.path)
        q = {k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()}
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        if q.get("printed_bytes"):                       # the skeptic, 03.12.2026: «printed» at the body's start, the stem after it, as the lab splits it
            n = int(q["printed_bytes"])
            q["printed"], body = body[:n].decode("utf-8"), body[n:]
        elif q.get("printed"):                           # never in the address (the Studio's server stops an address at 8 KB)
            return self.send(400, {"error": "«printed» came in the address, not the body"})
        rec = {"m": "POST", "path": u.path, "q": q, "auth": self.authorized(), "type": self.headers.get("Content-Type"), "bytes": len(body),
               "riff": body[:4] == b"RIFF" and body[8:12] == b"WAVE"}
        seen.append(rec)
        json.dump(seen, open(LOG, "w"), indent=1)
        if not self.authorized():
            return self.send(401, {"error": "a token is asked"})
        if q.get("lane") == "drums":
            return self.send(400, {"error": "the stem is 0:03.560 long, the lane 0:03.500: a version is the lane's length within 0.05 s"})
        self.send(200, dict({"id": "return-1", "kind": "return", "lane": q.get("lane"), "label": "From REAPER · " + q.get("file", "").rsplit(".", 1)[0],
                             "files": [{"path": "derived/return-1/" + q.get("lane", "") + ".flac"}]},
                            **({"printed": json.loads(q["printed"]), "said": ["it carries what the project printed into the lane (" + q["printed"] + ")"]} if q.get("printed") else {})))


HTTPServer(("127.0.0.1", PORT), H).serve_forever()
