"""HERESY 3519 · who plays next on a channel of the Radio (heresy: radio/DESIGN.md §4).

The clock (a list of slots that repeats) says how often a class comes; the owner's marks and the listeners' love say which songs of it. The hard rules are
never broken (the pool holds only what the gate lets out; never the same take twice running), the soft ones are given up one by one, in SOFT's order,
and every item says why it was taken. Knows no files and no clock of its own: a pool, a history and a moment go in, so ten thousand hours run in a minute.

    pool = Pool(rows, channel, stats, now)              rows: {take, title, family, seconds (as aired), marks, tag, voice, energy, styles, created, …}
    rota = Rota(channel, state); rota.fill(items, pool, start, until, at_least) → the plan's new items, each {id, kind, class, take, why, at, …}
Between the songs stand jingles (the clock's own slots) and INTERLUDES, half a minute to a minute of music alone: one after every block of songs
(channel.interlude.every, four as shipped: a quarter of an hour), never two spoken or short things running, no piece twice within the hour, none beside
the song it was cut from, and rather between two sung songs than beside an instrumental one. A piece's key is its take's name with « #i»: the same take
may be a song of the channel too.
Standard library only."""
import datetime
import math
import random
import re
import secrets
import time

CLASSES = ("hit", "regular", "new", "gold")
CLOCK = ("hit", "regular", "new", "jingle", "regular", "hit", "link", "gold")
RULES = {"title_gap_min": 180, "hit_gap_min": 120, "family_gap_min": 120, "voice_run_max": 3, "energy_step": 2, "silence_s": 10}
NEW = {"airings": 6, "days": 3}
SOFT = ("energy", "voice", "style", "family", "title")            # given up in this order
SMALL = 20                                                       # under this many different songs: no classes, a shuffle with gaps
HIT_RETURN_H = 3.0                                               # a hit comes back in about this long
GOLD_DAYS = 60
EVERY, PIECE_REST_S = 4, 3600.0                                  # songs in a block; an interlude is not heard again sooner
SHORT = ("jingle", "interlude")                                  # what is no song: never two of them running
LATEST_DAYS = 14                                                 # a song of the owner's is «new» no longer than this after its making
MARK_WEIGHT = {"gem": 1.6, "fire": 1.4, "star": 1.25, "like": 1.0, "in": 1.0, "own": 0.8}


def key(x):
    """a take's place in the pool and in the memory: its name, and apart from it the piece cut from it"""
    return x["take"] + (" #i" if x.get("kind") == "interlude" else "")


def title_key(t):
    return re.sub(r"[\W_]+", "", str(t or "").lower())


def hours_between(a, b):
    return (b - a) / 3600.0


def day_part(channel, at):
    """(the clock, the idea) of that moment by the channel's parts of the day; its default clock, and no words, outside them"""
    c = channel.get("clock") if isinstance(channel.get("clock"), dict) else {}
    t = datetime.datetime.fromtimestamp(at)
    m = t.hour * 60 + t.minute
    for p in c.get("parts") or []:
        try:
            a, b = (int(x[:2]) * 60 + int(x[3:5]) for x in (p["from"], p["to"]))
        except (KeyError, ValueError, TypeError):
            continue
        over = a >= b                                               # over midnight: its days are those it began on
        inside = (m >= a or m < b) if over else a <= m < b
        day = (t - datetime.timedelta(days=1) if over and m < b else t).weekday()
        days = p.get("days", "all")
        if inside and (days == "all" or day in ([5, 6] if days == "weekend" else [0, 1, 2, 3, 4] if days == "weekdays" else days if isinstance(days, list) else [])):
            return clean_clock(p.get("clock")) or clean_clock(c.get("default")) or list(CLOCK), str(p.get("idea") or "")
    return clean_clock(c.get("default")) or list(CLOCK), ""


def clean_clock(slots):
    got = [s for s in slots or [] if s in CLASSES + ("jingle", "interlude", "link")][:64] if isinstance(slots, list) else []
    return got if any(s in CLASSES for s in got) else []


class Pool:
    """The songs a channel may play now, each in its class. stats: {take: {"n": airings, "first", "last", "love"}} of this channel."""

    def __init__(self, rows, channel, stats=None, now=0.0, seed=""):
        self.channel, self.stats = channel, stats or {}
        new = dict(NEW, **{k: v for k, v in (channel.get("new") or {}).items() if k in NEW})
        self.rows = {}
        for r in rows:
            s = self.stats.get(r["take"]) or {}
            n, first, love = s.get("n", 0), s.get("first"), s.get("love", 1.0)
            marks = set(r.get("marks") or ()) | ({"in"} if r.get("tag") == "in" else set())
            made = r.get("created") or 0
            young = now - made < LATEST_DAYS * 86400
            airing = n < new["airings"] and (first is None or now - first < new["days"] * 86400)
            loved = bool(marks & set(MARK_WEIGHT)) or love > 1.05
            if r.get("kind") in SHORT:
                cls = r["kind"]
            elif (young or r.get("fresh")) and airing:
                cls = "new"
            elif "own" in (r.get("from") or ()) and not loved:
                cls = "rest"                                      # heard its airings, and nobody asked for more
            elif ("star" in marks or "gem" in marks) and now - made > GOLD_DAYS * 86400 and love <= 1.25:
                cls = "gold"
            elif marks & {"gem", "fire"} or love > 1.25:
                cls = "hit"
            else:
                cls = "regular"
            w = max([MARK_WEIGHT.get(m, 1.0) for m in marks] or [0.8])
            self.rows[key(r)] = dict(r, cls=cls, weight=w * min(2.0, max(0.5, love)), love=love, airings=n, marks=sorted(marks), tkey=title_key(r.get("title")))
        songs = [r for r in self.rows.values() if r["cls"] not in SHORT]
        self.families = len({r["family"] for r in songs})
        self.seconds = _unique_seconds(songs)
        self.small = self.families < SMALL
        self.classes = {c: [] for c in CLASSES + ("rest",) + SHORT}
        for r in self.rows.values():
            self.classes[r["cls"]].append(r)
        self._hits(now, seed)
        self.love_mean = 1.0

    def _hits(self, now, seed):
        """As many hits as the clock's slots carry at one return in three hours; the rest of the gems and fires are regular today and take turns by the day."""
        slots, _ = day_part(self.channel, now)
        songs = [s for s in slots if s in CLASSES]
        hits = self.classes["hit"]
        if not hits or not songs:
            return
        long_ = [r["seconds"] for r in self.rows.values() if r["cls"] not in SHORT]
        mean = sum(long_) / max(1, len(long_))
        per_hour = 3600 / max(60.0, mean) * songs.count("hit") / len(songs)
        room = max(4, int(math.ceil(per_hour * HIT_RETURN_H)))
        if len(hits) <= room:
            return
        rnd = random.Random(f"{seed}:{datetime.date.fromtimestamp(now).toordinal()}")
        fams, keep, rest = set(), [], []
        for r in sorted(hits, key=lambda r: rnd.random() ** (1.0 / max(0.05, r["weight"] ** 2 * (2.0 if r["love"] > 1.25 else 1.0))), reverse=True):
            if len(keep) < room and r["family"] not in fams:
                fams.add(r["family"])
                keep.append(r)
            else:
                r["cls"] = "regular"
                rest.append(r)
        self.classes["hit"] = keep
        self.classes["regular"] += rest

    def returns_min(self):
        """in how many minutes the pool comes round once: said in the room"""
        return round(self.seconds / 60)


def _unique_seconds(rows):
    best = {}
    for r in rows:
        best[r["family"]] = max(best.get(r["family"], 0), r["seconds"])
    return sum(best.values())


class Rota:
    """state: {"slot": where the clock stands, "last": {"take": {key: when}, "family": …, "title": …, "hit": …}, "run": [voice, how many], "energy", "style",
    "prev"}: a plain dict, kept on disk by whoever calls. Rebuilt from the log by remember()."""

    def __init__(self, channel, state=None, rnd=None):
        self.channel = channel
        self.rules = dict(RULES, **{k: v for k, v in (channel.get("rules") or {}).items() if k in RULES and isinstance(v, (int, float))})
        self.s = state if state is not None else {}
        self.s.setdefault("slot", 0)
        self.s.setdefault("last", {"take": {}, "family": {}, "title": {}})
        self.rnd = rnd or random.Random()
        e = (channel.get("interlude") or {}).get("every", EVERY)
        self.every = int(e) if isinstance(e, (int, float)) and not isinstance(e, bool) else EVERY

    # -- memory
    def remember(self, row, at):
        last = self.s["last"]
        self.s["short"] = row["cls"] in SHORT
        if row["cls"] == "interlude":
            self.s["since"], self.s["near"] = 0, row["family"]
        if row["cls"] in SHORT:                          # the voice, the style and the song before are the songs' own matter
            last["take"][key(row)] = max(at, last["take"].get(key(row), 0))
            return
        self.s["since"], self.s["near"] = self.s.get("since", 0) + 1, None
        last["take"][row["take"]] = max(at, last["take"].get(row["take"], 0))
        last["family"][row["family"]] = max(at, last["family"].get(row["family"], 0))
        last["title"][row["tkey"]] = max(at, last["title"].get(row["tkey"], 0))
        run = self.s.get("run") or ["", 0]
        v = row.get("voice") or "?"
        self.s["run"] = [v, run[1] + 1 if run[0] == v else 1]
        self.s["energy"], self.s["style"], self.s["prev"] = row.get("energy"), (row.get("styles") or [""])[0], row["take"]
        self.s["fam"] = row["family"]

    def forget_before(self, t):
        for d in self.s["last"].values():
            for k in [k for k, v in d.items() if v < t]:
                del d[k]

    # -- the choice
    def gaps(self, pool):
        """in seconds: (title, family, hit), shrunk to half the pool's length for a small one"""
        half = pool.seconds / 2
        r = self.rules
        return tuple(min(r[k] * 60, half) for k in ("title_gap_min", "family_gap_min", "hit_gap_min"))

    def pick(self, pool, cls, at):
        """(row, class given, what was given up) for a slot of the class at that moment"""
        gaps = self.gaps(pool)
        order = [cls, "regular", "hit", "gold", "new", "rest"] if not pool.small else [None]
        seen = set()
        tries = [c for c in order if not (c in seen or seen.add(c))]
        for c in tries[:2] if not pool.small else tries:       # its class, else regular, with every rule kept or given up one by one
            rows = self._rows(pool, c)
            for k in range(len(SOFT) + 1):
                got = self._choose(rows, at, gaps, SOFT[:k])
                if got:
                    return got, c or got["cls"], list(SOFT[:k])
                if k == 3 and not pool.small and self._any(pool, at, gaps, SOFT[:k]):
                    break                                       # another class can play without repeating a song: that is better than a repeat here
        for c in tries[2:]:
            for k in range(4):
                got = self._choose(self._rows(pool, c), at, gaps, SOFT[:k])
                if got:
                    return got, c, list(SOFT[:k])
        rows = self._rows(pool, None)
        if not rows:
            return None, cls, []
        last = self.s["last"]                                 # everything would be a repeat: the one unheard the longest
        prev = self.s.get("prev")
        rest = [r for r in rows if r["take"] != prev] or rows
        got = min(rest, key=lambda r: (max(last["take"].get(r["take"], 0), last["family"].get(r["family"], 0)), last["take"].get(r["take"], 0), r["take"]))
        return got, got["cls"], ["title", "family", "longest"]

    @staticmethod
    def _rows(pool, c):
        return [r for r in pool.rows.values() if r["cls"] not in SHORT] if c is None else pool.classes.get(c) or []

    def _any(self, pool, at, gaps, off):
        return any(self._choose(pool.classes[c], at, gaps, off) for c in ("regular", "hit", "gold", "new"))

    def _choose(self, rows, at, gaps, off):
        last, r = self.s["last"], self.rules
        t_gap, f_gap, h_gap = gaps
        off = set(off)
        run, energy, style, prev = self.s.get("run") or ["", 0], self.s.get("energy"), self.s.get("style"), self.s.get("prev")
        ok, weights = [], []
        for x in rows:
            if x["take"] == prev:
                continue
            lt = last["take"].get(x["take"])
            if x["cls"] == "hit" and lt is not None and at - lt < h_gap:
                continue
            if "title" not in off:
                k = last["title"].get(x["tkey"])
                if k is not None and at - k < t_gap * (0.999 if x["cls"] != "hit" else min(1.0, h_gap / max(1, t_gap))):
                    continue
            if "family" not in off and x["family"] == self.s.get("near"):       # the song a piece was just cut from
                continue
            if "family" not in off:
                k = last["family"].get(x["family"])
                if k is not None and at - k < f_gap:
                    continue
            if "style" not in off and style and (x.get("styles") or [""])[0] == style:
                continue
            if "voice" not in off and x.get("voice") in ("male", "female") and x["voice"] == run[0] and run[1] >= r["voice_run_max"]:
                continue
            if "energy" not in off and energy and x.get("energy") and abs(x["energy"] - energy) > r["energy_step"]:
                continue
            rest = 48.0 if lt is None else min(48.0, hours_between(lt, at))
            w = x["weight"] * (0.15 + rest / 12.0) ** 1.5
            if x["cls"] == "new":
                w *= 1.5 if not x["airings"] else 1.0
            ok.append(x)
            weights.append(w)
        return self.rnd.choices(ok, weights)[0] if ok else None

    def jingle(self, pool, at):
        """a jingle that is ready, the one unheard the longest; None: the slot is passed over"""
        rows = pool.classes["jingle"]
        return min(rows, key=lambda r: (self.s["last"]["take"].get(r["take"], 0), r["take"])) if rows else None

    def piece(self, pool, at):
        """for a slot of the clock's own: the interlude unheard the longest, when it had its hour"""
        ok = [r for r in pool.classes["interlude"] if at - self.s["last"]["take"].get(key(r), 0) >= PIECE_REST_S and r["family"] != self.s.get("fam")]
        return min(ok, key=lambda r: (self.s["last"]["take"].get(key(r), 0), r["take"])) if ok else None

    def interlude(self, pool, at):
        """the piece that comes now, or None: the block is not full, or every piece was heard within the hour"""
        rows, every = pool.classes["interlude"], self.every
        since = self.s.get("since", 0)
        if not rows or every < 1 or since < every or self.s.get("short"):
            return None
        sung = [r for r in self._rows(pool, None) if r.get("voice") != "none"]
        if since < every + 2 and (self.s.get("run") or ["", 0])[0] == "none" and len(sung) * 2 >= len(self._rows(pool, None)):
            return None                                                             # beside an instrumental song nobody would notice it
        last, fam = self.s["last"]["take"], self.s.get("fam")
        ok = [r for r in rows if at - last.get(key(r), 0) >= PIECE_REST_S and r["family"] != fam]
        return min(ok, key=lambda r: (last.get(key(r), 0) // 3600, abs((r.get("energy") or 3) - (self.s.get("energy") or 3)), last.get(key(r), 0), r["take"])) if ok else None

    # -- the plan
    def weave(self, pool, items, at, soon=()):
        """the line as it stands with the interludes set into it anew: the first one marked on an evening comes after four songs, not at the end of a line
        dealt for an hour and a half. The songs keep their order; what is mixed already and what his hand put there stays. The memory holds what sounded"""
        items, out = [i for i in items if i["kind"] != "interlude" or i.get("mine") or i["id"] in soon], []
        for i in items:
            row = self.interlude(pool, at) if i["kind"] not in SHORT and i["id"] not in soon else None
            if row is not None and pool.rows.get(key(i), {}).get("family") != row["family"]:
                out.append(self._item(row, "interlude", at, "interlude", []))
                self.remember(row, at)
                at += row["seconds"]
            out.append(i)
            if key(i) in pool.rows:
                self.remember(pool.rows[key(i)], at)
            at += i["seconds"]
        return out

    def fill(self, pool, start, until, at_least=12, have=0, most=400):
        """items from `start` until the plan reaches `until` and holds at_least items (have: how many it holds)"""
        out, at, idle = [], start, 0
        while (at < until or have + len(out) < at_least) and len(out) < most:
            row = self.interlude(pool, at)
            if row is not None:
                out.append(self._item(row, "interlude", at, "interlude", []))
                self.remember(row, at)
                at += row["seconds"]
                continue
            clock, _ = day_part(self.channel, at)
            slot = clock[self.s["slot"] % len(clock)]
            self.s["slot"] = (self.s["slot"] + 1) % (len(clock) * 1000)
            if slot in ("link",) + SHORT:
                row = None if self.s.get("short") else self.jingle(pool, at) if slot == "jingle" else self.piece(pool, at) if slot == "interlude" else None      # links are the DJ's, stage 2: passed over
                if row is None:
                    idle += 1
                    if idle > 200:
                        break
                    continue
                out.append(self._item(row, slot, at, slot, []))
                self.remember(row, at)
                at += row["seconds"]
                continue
            row, cls, off = self.pick(pool, slot, at)
            if row is None:
                break
            out.append(self._item(row, cls, at, slot, off))
            self.remember(row, at)
            row["airings"] += 1
            if row["cls"] == "new" and row["airings"] >= dict(NEW, **(self.channel.get("new") or {}))["airings"]:
                pool.classes["new"] = [r for r in pool.classes["new"] if r is not row]         # planned its last free airing: no more of it in this plan
                row["cls"] = "regular" if set(row["marks"]) & set(MARK_WEIGHT) or row["love"] > 1.05 else "rest"
                pool.classes[row["cls"]].append(row)
            at += max(5.0, row["seconds"])
        return out

    def _item(self, row, cls, at, slot, off):
        last = self.s["last"]["take"].get(key(row))
        rest = max(0, at - last) if last and cls != "jingle" else 0                      # how long it has not been heard: said in the room
        why = {"slot": slot, "class": row["cls"] if cls == slot else cls, "marks": row["marks"], "love": round(row["love"], 2), "airings": row["airings"]}
        if rest:
            why["rest_h"] = round(rest / 3600, 1)
        if off:
            why["given_up"] = off
        return {"id": secrets.token_hex(6), "kind": cls if cls in SHORT else "song", "class": cls if cls != "rest" else "regular", "take": row["take"],
                "title": row.get("title") or "", "seconds": round(row["seconds"], 1), "at": round(at, 1), "why": why, **({"air": row["air"]} if cls == "interlude" and row.get("air") else {})}


def replay(rota, plan_rows, history, now):
    """The memory made anew from what sounded (history: [(at, take)], oldest first) and what the plan still holds: a lab that starts knows what aired."""
    rota.s["last"] = {"take": {}, "family": {}, "title": {}}
    rota.s["run"], rota.s["prev"], rota.s["since"], rota.s["short"], rota.s["near"], rota.s["fam"] = ["", 0], None, 0, False, None, None
    for at, row in history:
        if at > now - 14 * 86400:
            rota.remember(row, at)
    for it, row in plan_rows:
        rota.remember(row, it["at"])


def stamp(t=None):
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(t))


# ------------------------------------------------------------------ love
LOVE_NETS, LOVE_AS_IF, LOVE_JUMP = 6, 30, 5


def love(rows):
    """{take: {"love": ×0.5 to ×2, "kept", "hearts", "few", "aside"}} from what the towers counted (DESIGN §10). rows: airings of a channel, oldest first, each
    {take, at, sums: [{start, end, of, kept, nets, hearts, love_nets}]}, a sum a tower. With fewer than six networks listening the numbers are shown and weigh
    nothing; an airing five times over the usual is set aside; leaving counts by the median of the last five airings, so a crowd that leaves once sinks nothing."""
    by, usual = {}, {"start": [], "hearts": []}
    parts = {}
    for r in rows:
        s = {k: sum(x.get(k) or 0 for x in r.get("sums") or []) for k in ("start", "of", "kept", "nets", "hearts", "love_nets")}
        if not r.get("sums"):
            continue
        few = s["nets"] < LOVE_NETS
        aside = any(len(usual[k]) >= 10 and s[k] > max(5, LOVE_JUMP * (sorted(usual[k][-50:])[len(usual[k][-50:]) // 2])) for k in ("start", "hearts"))
        if not aside:
            for k in usual:
                usual[k].append(s[k])
        part = datetime.datetime.fromtimestamp(r["at"]).hour // 6
        x = dict(s, few=few, aside=aside, part=part)
        by.setdefault(r["take"], []).append(x)
        if not few and not aside:
            for p in (part, "all"):
                a = parts.setdefault(p, [0, 0, 0, 0, 0])
                for k, v in enumerate((s["of"], s["kept"], s["start"], s["hearts"], 1)):
                    a[k] += v
    out = {}
    for t, xs in by.items():
        good = [x for x in xs if not x["few"] and not x["aside"]]
        res = {"love": 1.0, "hearts": sum(x["hearts"] for x in xs), "few": sum(x["few"] for x in xs), "aside": sum(x["aside"] for x in xs)}
        res["kept"] = round(sum(x["kept"] for x in xs) / max(1, sum(x["of"] for x in xs)), 2) if any(x["of"] for x in xs) else None
        if good and "all" in parts:
            def mean(x, a, b):                                       # the same part of the day, once it is known well enough; else the channel's whole
                p = parts[x["part"]] if parts.get(x["part"], [0] * 5)[4] >= 20 else parts["all"]
                return max(1e-3, p[b] / p[a]) if p[a] else None
            last = [(x["kept"] / x["of"]) / mean(x, 0, 1) for x in good[-5:] if x["of"] and mean(x, 0, 1)]
            n = sum(x["of"] for x in good)
            k = ((sorted(last)[len(last) // 2] if len(last) % 2 else sum(sorted(last)[len(last) // 2 - 1:len(last) // 2 + 1]) / 2) * n + LOVE_AS_IF) / (n + LOVE_AS_IF) if last else 1.0
            heard = sum(x["start"] for x in good)
            due = sum(x["start"] * (mean(x, 2, 3) or 0) for x in good)
            per = due / heard if heard else 0
            h = (sum(x["hearts"] for x in good) + LOVE_AS_IF * per) / ((heard + LOVE_AS_IF) * per) if per > 1e-3 and heard else 1.0
            res["love"] = round(min(2.0, max(0.5, 0.6 * k + 0.4 * h)), 3)
        out[t] = res
    return out
