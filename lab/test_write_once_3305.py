"""HERESY 3305 (the 2.1.2 Windows VM round 3, 07.12.2026: «POST /writer: sent again, answered as the first time (409)» right after the window took
the lease with «Create here», so the Writer's document was not saved): lab/write_once.py keeps only a write that was done, a 2xx, and answers a
second sending with it byte for byte as before; a refusal or a failure (409, 400, 500) is not kept, so the same write sent again is done again,
and a second sending that waited for a refused first one is done again too. The VM's case with the real lease: refused while another page holds
it, taken, sent again with the same id: done.
    python3 lab/test_write_once_3305.py"""
import json
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lease  # noqa: E402
import write_once as wo  # noqa: E402

bad, good = [], []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:400] + ")"))
    (good if ok else bad).append(what)


def answer(code, body):
    reason = {200: "OK", 201: "Created", 400: "Bad Request", 409: "Conflict", 500: "Internal Server Error"}[code]
    b = json.dumps(body).encode()
    return f"HTTP/1.0 {code} {reason}\r\nContent-Type: application/json\r\nContent-Length: {len(b)}\r\n\r\n".encode() + b


ok200 = answer(200, {"ok": True})
check("code_of reads the status line as the handler writes it", wo.code_of(ok200) == 200 and wo.code_of(answer(409, {})) == 409)

w = "wid-done-0001"
check("a first sending is done", wo.begin(w) is None)
wo.end(w, ok200)
check("a 2xx is kept: the same write sent again is answered with it byte for byte, not done twice", wo.begin(w) == ok200)
w = "wid-made-0001"
wo.begin(w)
wo.end(w, answer(201, {"id": 7}))
check("  a 201 too", wo.code_of(wo.begin(w)) == 201)

for code in (409, 400, 500):
    w = f"wid-refused-{code}"
    wo.begin(w)
    wo.end(w, answer(code, {"error": "no"}))
    again = wo.begin(w)
    check(f"a {code} is not kept: the same write sent again is done again", again is None, again)
    wo.end(w, ok200)
    check(f"  and once done, its 2xx is what a third sending gets", wo.begin(w) == ok200)

# a second sending that waits for the first one, which is refused: done again, not answered with the refusal
w = "wid-waiting-01"
wo.begin(w)
got = []
t = threading.Thread(target=lambda: got.append(wo.begin(w)))
t.start()
time.sleep(0.2)
wo.end(w, answer(409, {"error": "read-only"}))
t.join(5)
check("a second sending that waited for a refused first one is done again", got == [None], got)
wo.end(w, ok200)
w = "wid-waiting-02"
wo.begin(w)
got = []
t = threading.Thread(target=lambda: got.append(wo.begin(w)))
t.start()
time.sleep(0.2)
wo.end(w, ok200)
t.join(5)
check("  one that waited for a first one that was done gets its answer (as before)", got == [ok200], got)

# ── the VM's case with the real lease: refused, the lease taken here («Create here»), the same write sent again with the same id
A, B = "aaaaaaaaaaab", "bbbbbbbbbbbc"
lease.post({}, json.dumps({"op": "claim", "id": A, "kind": "app"}).encode())
lease.post({}, json.dumps({"op": "claim", "id": B, "kind": "app"}).encode())


def post_writer(wid, inst):
    """do_POST's way for one write: begin, the lease's refusal or the write done, end with what was answered"""
    kept = wo.begin(wid)
    if kept is not None:
        return kept, "answered as the first time"
    r = lease.refusal("/writer", {"inst": inst})
    raw = answer(409, r) if r else answer(200, {"saved": True})
    wo.end(wid, raw)
    return raw, "done"


raw, how = post_writer("wid-writer-vm3", B)
check("the Writer's save from the window without the lease: 409", wo.code_of(raw) == 409 and how == "done", (raw, how))
s = lease.post({}, json.dumps({"op": "take", "id": B}).encode())
check("  «Create here» takes the lease", s.get("held"), s)
raw, how = post_writer("wid-writer-vm3", B)
check("  the same write sent again is done, and saved (was: the kept 409, «this window is read-only»)", wo.code_of(raw) == 200 and how == "done", (raw, how))
raw, how = post_writer("wid-writer-vm3", B)
check("  and a third sending gets that 200, not done twice", wo.code_of(raw) == 200 and how == "answered as the first time", (raw, how))

print(f"\n{len(good)} passed, {len(bad)} failed")
sys.exit(1 if bad else 0)
