"""HERESY 3519 · who plays next, over thousands of simulated hours: the hard rules never broken, the gaps kept, the classes as often as the clock says, new
songs as many as the airings carry, never silence, pools of six and of twenty.   .venv/bin/python lab/test_radio_rota.py [HOURS]"""
import collections
import os
import random
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import radio_rota as rr

BAD = 0


def check(ok, what):
    global BAD
    BAD += not ok
    print(("  ok   " if ok else "  FAIL ") + what, flush=True)


START = 1798300000.0
CH = {"id": "a", "clock": {"default": list(rr.CLOCK)}, "rules": {}, "new": {}}


def rows(n, seed=1, families=None, old=100):
    r = random.Random(seed)
    out = []
    for i in range(n):
        fam = i % (families or n)
        out.append({"take": f"t{i}", "title": f"Song {fam}", "family": f"f{fam}", "seconds": r.uniform(120, 260), "marks": r.choice([["gem"], ["fire"], ["like"], ["like"], ["star"], ["like"]]),
                    "tag": None, "voice": r.choice(["male", "female", "none"]), "energy": r.randint(1, 5), "styles": [r.choice(["rock", "folk", "blues", "pop", "jazz", "house"])],
                    "created": START - r.uniform(20, old) * 86400, "from": ["marks"], "kind": "song"})
    return out


def run(all_rows, hours, ch=CH, born=0.0, seed=7, stats=None):
    """the station's own way: the plan ninety minutes ahead, made whole every twenty minutes, what sounded counted back into the pool"""
    state, stats, now, plan, aired = {}, stats if stats is not None else {}, START, [], []
    rnd, n_new = random.Random(seed), 0
    rota = rr.Rota(ch, state, rnd)
    songs = list(all_rows)
    next_born = START
    while now < START + hours * 3600:
        if born:
            while next_born <= now:
                n_new += 1
                songs.append({"take": f"n{n_new}", "title": f"New {n_new}", "family": f"nf{n_new}", "seconds": rnd.uniform(150, 240), "marks": [], "tag": None, "voice": rnd.choice(["male", "female"]),
                              "energy": rnd.randint(1, 5), "styles": ["new" + str(n_new % 5)], "created": next_born, "from": ["own"], "kind": "song"})
                next_born += 86400 / born
        pool = rr.Pool(songs, ch, stats, now, "a")
        end = plan[-1]["at"] + plan[-1]["seconds"] if plan else now
        got = rota.fill(pool, end, now + 105 * 60, 12, len(plan))
        if not got and not plan:
            return aired, songs, pool
        plan += got
        until = now + 1200
        while plan and plan[0]["at"] < until:
            it = plan.pop(0)
            aired.append(it)
            s = stats.setdefault(it["take"], {"n": 0, "first": it["at"], "last": 0, "love": 1.0})
            s["n"] += 1
            s["last"] = it["at"]
        now = until
    return aired, songs, pool


hours = int(sys.argv[1]) if len(sys.argv) > 1 else 1000
t = time.time()
big = rows(200)
aired, _, pool = run(big, hours)
by = {r["take"]: r for r in big}
check(len(aired) > hours * 12, f"never empty: {len(aired)} songs in {hours} hours ({time.time() - t:.0f} s)")
check(all(a["take"] != b["take"] for a, b in zip(aired, aired[1:])), "never the same take twice running")
last_t, last_f, short = {}, {}, collections.Counter()
for a in aired:
    r = by[a["take"]]
    for d, k, gap in ((last_t, r["title"], 180), (last_f, r["family"], 120)):
        if k in d and a["at"] - d[k] < gap * 60 * 0.99:
            if not (r["title"] in last_t and "hit" in (a["class"],) and gap == 180 and a["at"] - d[k] >= 119 * 60):
                short[gap] += 1
        d[k] = a["at"]
check(sum(short.values()) == 0, f"the gaps of titles and families are kept with the shipped rules (short: {dict(short)})")
cls = collections.Counter(a["why"]["slot"] for a in aired)
share = {k: cls[k] / len(aired) for k in ("hit", "regular", "gold", "new")}
check(abs(share["hit"] - 2 / 6) < 0.02 and abs(share["regular"] - 2 / 6) < 0.02 and abs(share["gold"] - 1 / 6) < 0.02, f"the classes come as the clock says: {({k: round(v, 2) for k, v in share.items()})}")
hits = collections.defaultdict(list)
for a in aired:
    if a["class"] == "hit":
        hits[a["take"]].append(a["at"])
gaps = sorted(b - a for v in hits.values() for a, b in zip(v, v[1:]))
check(gaps[0] >= 119 * 60, f"no hit sooner than two hours; the middle return {gaps[len(gaps) // 2] / 3600:.1f} h, a quarter within {gaps[len(gaps) // 4] / 3600:.1f} h")
runs, k, prev = 0, 0, None
for a in aired:
    v = by[a["take"]]["voice"]
    k = k + 1 if v == prev and v in ("male", "female") else 1
    prev = v
    runs += k > 3 and not {"voice", "longest"} & set(a["why"].get("given_up", []))
check(runs == 0, "never four of one voice running, but where it is said")
n = collections.Counter(a["take"] for a in aired)
check(len(n) == 200, f"every song of the pool is heard ({min(n.values())} to {max(n.values())} times)")
check(all(a["why"].get("slot") and "love" in a["why"] and a["title"] for a in aired[:500]), "every item says why")

# new songs: as many as the free airings carry
h2 = min(hours, 24 * 20)
aired, songs, pool = run(rows(120), h2, born=10)
new = [a for a in aired if a["take"].startswith("n")]
per = collections.Counter(a["take"] for a in new)
settled = [v for k, v in per.items() if int(k[1:]) < (h2 / 24 - 4) * 10]
check(max(per.values()) <= 6, f"a new song has six free airings and rests ({max(per.values())} at most)")
check(settled and sum(settled) / len(settled) > 5, f"ten new songs a day are each heard {sum(settled) / max(1, len(settled)):.1f} times in their days")
day = [a for a in aired if a["at"] > START + 5 * 86400]
check(40 <= len([a for a in day if a["why"]["slot"] == "new"]) / (h2 / 24 - 5) <= 80, f"some {len([a for a in day if a['why']['slot'] == 'new']) / (h2 / 24 - 5):.0f} slots of new a day")
loved = {"n1": {"n": 6, "first": START - 9 * 86400, "last": START, "love": 1.5}, "n2": {"n": 6, "first": START - 9 * 86400, "last": START, "love": 1.0}}
p = rr.Pool([dict(rows(1)[0], take=k, marks=[], **{"from": ["own"]}, created=START - 9 * 86400, family=k) for k in loved], CH, loved, START)
check(p.rows["n1"]["cls"] == "hit" and p.rows["n2"]["cls"] == "rest", "after its airings a loved one stays, the rest rests")

for size in (1, 2, 6, 20):
    small = rows(size, seed=size)
    aired, _, pool = run(small, min(hours, 200))
    same = sum(a["take"] == b["take"] for a, b in zip(aired, aired[1:]))
    half, last, early = pool.seconds / 2, {}, 0
    for a in aired:
        early += a["take"] in last and a["at"] - last[a["take"]] < half * 0.95 and "longest" not in a["why"].get("given_up", [])
        last[a["take"]] = a["at"]
    check(len(aired) > 1000 and (same == 0 or size == 1) and not early, f"a pool of {size}: never silent, no song twice running, none before half the pool has passed; back in {pool.returns_min()} min")
check(rr.Rota(CH, {}).fill(rr.Pool([], CH, {}, START), START, START + 3600) == [], "an empty pool gives an empty plan and no loop")

# families: versions of one song never crowd
aired, _, pool = run(rows(90, families=30), min(hours, 300))
last, crowd = {}, 0
for a in aired:
    f = int(a["take"][1:]) % 30
    crowd += f in last and a["at"] - last[f] < min(7200, pool.seconds / 2) * 0.95 and "longest" not in a["why"].get("given_up", []) and "family" not in a["why"].get("given_up", [])
    last[f] = a["at"]
check(crowd == 0 and pool.families == 30, "three versions of a song are one song to the gaps")

# the day's parts
part = {"default": ["regular"], "parts": [{"from": "22:00", "to": "06:00", "days": "all", "idea": "quieter", "clock": ["gold", "regular"]}]}
import datetime
night = datetime.datetime(2026, 12, 26, 23, 30).timestamp()
check(rr.day_part({"clock": part}, night) == (["gold", "regular"], "quieter") and rr.day_part({"clock": part}, night + 5 * 3600)[1] == "quieter" and rr.day_part({"clock": part}, night - 8 * 3600)[0] == ["regular"],
      "a part of the day over midnight has its own clock and words")
j = rows(30) + [dict(rows(1)[0], take="j1", kind="jingle", seconds=6, family="j1")]
pl = rr.Rota(CH, {}, random.Random(1)).fill(rr.Pool(j, CH, {}, START), START, START + 6 * 3600)
check(5 <= sum(i["kind"] == "jingle" for i in pl) <= 20 and all(i["take"] != "j1" or i["kind"] == "jingle" for i in pl), "a jingle comes in its own slots and never as a song")

# love (DESIGN §10)
def air(take, k, start=40, of=20, kept=16, nets=12, hearts=4):
    return {"take": take, "at": START + k * 240, "sums": [{"start": start, "end": start, "of": of, "kept": kept, "nets": nets, "hearts": hearts, "love_nets": hearts}]}
base = [air(f"x{k % 40}", k) for k in range(400)]
lv = rr.love(base + [air("good", 400 + k, kept=20, hearts=12) for k in range(8)] + [air("bad", 420 + k, kept=5, hearts=0) for k in range(8)])
check(all(abs(lv[f"x{k}"]["love"] - 1) < 0.12 for k in range(40)), "an average song weighs ×1")
check(1.2 < lv["good"]["love"] <= 2 and 0.5 <= lv["bad"]["love"] < 0.75, f"a loved one ×{lv['good']['love']}, one people leave ×{lv['bad']['love']}")
lv = rr.love([air(f"x{k % 40}", k) for k in range(400)] + [air("few", 401, nets=3, hearts=30, kept=20)])
check(lv["few"]["love"] == 1.0 and lv["few"]["few"] == 1 and lv["few"]["hearts"] == 30, "fewer than six networks: shown, and weighs nothing")
lv = rr.love(base + [air("jump", 401, start=400, hearts=390)])
check(lv["jump"]["love"] == 1.0 and lv["jump"]["aside"] == 1, "an airing five times over the usual is set aside")
sink = [air("mark", 401 + k, kept=16) for k in range(4)] + [air("mark", 405, kept=0)]
lv = rr.love(base + sink)
check(lv["mark"]["love"] > 0.9, f"a crowd that leaves once does not sink a song (×{lv['mark']['love']})")
print("radio_rota:", "FAILED" if BAD else "all good")
sys.exit(1 if BAD else 0)
