"""HERESY 3572 (the audit of 28.12.2026, L10): «Never on this channel» takes a song out of a line that is dealt already, and what stood on its two sides
came to stand side by side: with a small pool the same song, twice and three times running. The rota never deals it so; the line is held to that rule too.
    .venv/bin/python lab/test_radio_beside_3572.py"""
import json
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

for k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(k, "2")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import soundfile as sf
import collection
import radio
import radio_prep as rp
from test_radio_kit import FAILED, check

T = Path(tempfile.mkdtemp(prefix="radio-beside-"))
OUT, USER = T / "outputs", T / "user"
USER.mkdir()
SND = (np.random.default_rng(1).standard_normal((48000 * 26, 2)) * 0.05).astype(np.float32)
for i in range(5):
    d = OUT / f"s{i}"
    d.mkdir(parents=True)
    sf.write(d / "audio.flac", SND, 48000)
    (d / "request.json").write_text(json.dumps({"style": "rock, male vocal", "lyrics": f"[verse]\nthe words of the song number {i} are here"}))
    (d / "meta.json").write_text(json.dumps({"title": f"Song {i}", "model": "RS-FTW-4.6B-Q8_0", "created": 1790000000 + i}))
collection.save(USER, dict(collection.load(USER), gems=[f"s{i}" for i in range(5)]))
radio.setup(T, OUT, lambda: USER)
S = radio.at("")


def call(route, body):
    code, data, _c, _m = radio.answer("POST", route, {}, json.dumps(body).encode(), {}, "127.0.0.1")
    return code, json.loads(data)


C = call("channel", {"op": "make", "fields": {"name": "Small"}})[1]["channel"]["id"]
until = time.time() + 90
while time.time() < until and not ((S.pools.get(C) or {}).get("songs") == 5 and not S.pools[C]["measuring"]):
    time.sleep(0.3)
    S.turn(C)
check((S.pools.get(C) or {}).get("songs") == 5, "five songs stand on the channel")


def lay(takes, mine=(), kinds=None):
    """the line as if it had been dealt so"""
    p, by = S.plan(C), {}
    for i in S.turn(C, force=True)["items"]:
        by.setdefault(i["take"], i)
    some = next(iter(by.values()))
    p["items"] = [dict(by.get(t) or dict(some, take=t, title="Song " + t[1:]), id=f"{k:012x}", **({"mine": True} if k in mine else {})) for k, t in enumerate(takes)]
    rp.put_json(S.cdir(C) / "plan.json", p)


def takes():
    return [i["take"] for i in S.plan(C)["items"]]


def twice(ts):
    return [k for k in range(1, len(ts)) if ts[k] == ts[k - 1]]


# ---- the row's own case: a line of a small pool, and the song between goes
lay(["s0", "s1", "s0", "s1", "s0", "s2", "s3", "s1", "s3", "s4", "s2", "s1", "s2", "s0"])
code, j = call("tag", {"takes": ["s1"], "channel": C, "to": "out"})
S.turn(C)
t = takes()
check(code == 200 and "s1" not in t and not twice(t), f"«Never on this channel»: it is out of the line, and no song stands twice running {t[:16]}")
check(t[:4] == ["s0", "s2", "s3", "s4"] and len(t) >= 12, f"  the others keep their order, and the line is filled again {t[:16]}")
call("tag", {"takes": ["s1"], "channel": C, "to": None})

# ---- the owner takes one out of the line by hand
lay(["s2", "s3", "s4", "s3", "s0", "s1"] * 3)
n = S.plan(C)["items"][2]["id"]
code, j = call("plan", {"c": C, "op": "drop", "id": n})
t = takes()
check(code == 200 and not twice(t), f"one taken out by hand between two of the same: the same {t[:16]}")

# ---- his own word stays: a song he put beside itself
lay(["s2", "s3", "s1", "s3", "s0", "s4"] * 3, mine=(3,))
call("tag", {"takes": ["s1"], "channel": C, "to": "out"})
S.turn(C)
p = S.plan(C)["items"]
check(any(i["id"] == f"{3:012x}" for i in p) and not twice([i["take"] for i in p]), f"where one of the two was put there by his hand, that one stays {[i['take'] for i in p][:16]}")
call("tag", {"takes": ["s1"], "channel": C, "to": None})

# ---- what sounds now counts too
lay(["s1", "s0", "s2", "s3"] * 4)
now_of = S.now_of
S.now_of = lambda c: dict(now_of(c), now={"id": "f" * 12, "take": "s0", "kind": "song", "title": "Song 0", "seconds": 26.0, "pos": 1.0, "at": time.time() - 1})
call("tag", {"takes": ["s1"], "channel": C, "to": "out"})
S.turn(C)
t = takes()
check(t[0] != "s0" and not twice(t), f"nor does the song on the air come again at once {t[:16]}")
S.now_of = now_of

# ---- one song alone: there is nothing else to play
call("tag", {"takes": ["s0", "s1", "s2", "s3"], "channel": C, "to": "out"})
S.turn(C)
t = takes()
check(t and set(t) == {"s4"} and len(t) >= 12, f"one song alone on a channel plays on {t[:16]}")
ids = [i["id"] for i in S.plan(C)["items"]]
S.turn(C)
check([i["id"] for i in S.plan(C)["items"]][:len(ids)] == ids, "  and its line stands still")

# ---- a line the rota dealt stands still too, turn after turn (nothing it dealt is put out by the rule)
call("tag", {"takes": ["s0", "s1", "s2"], "channel": C, "to": None})
S.turn(C, force=True)
call("plan", {"c": C, "op": "again"})
ids = [i["id"] for i in S.plan(C)["items"]]
for _ in range(5):
    S.turn(C)
check([i["id"] for i in S.plan(C)["items"]][:len(ids)] == ids, "a line the rota dealt itself is not touched by the rule")

shutil.rmtree(T, ignore_errors=True)
print(f"\n{len(FAILED)} failed" if FAILED else "\nall passed")
os._exit(1 if FAILED else 0)
