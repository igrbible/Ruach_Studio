"""HERESY 1166: the 💎 workspaces from Hugging Face (Viktor 03.10.2026: a 💎 first in a workspace's name = approved and
published; 04.10.2026: «Воркспейсы с 💎 — именно эти идут в соответствующие репозитории. И допиши код подтягивания этих
воркспейсов из репо, по запросу пользователя, и если такой существует, спрашивать о восстановлении оригинальной копией,
и краткий быстрый гайд в попап оверлее… хотите сохранить это — сначала переименуйте воркспейс, а затем мы воссоздадим
запрошенное пространство из HF репозитория… Вдруг чел туда своего напишет, а мы перезатрём всё»).

A published workspace is a folder of the Studio's Storage Bucket on Hugging Face (Viktor 04.10.2026: «Упаковывай
воркспейсы 💎 в goldhub/Ruach_Studio_Instruments_Probe_WS бакет»): each take as MP3 320k with its cover, and workspace.json
(heresy/tools/workspace_export.py writes it): the takes in order with their titles, notes and sections, the meta and the
request of each (seeds, settings, music codes). Fetched only on the user's word: the files into tmp/diamond/ first, then
each take into outputs/ (audio.mp3, the cover, request.json, meta.json last: the library sees a take only when it is
whole) and the workspace into the Collection, locked against deletion. A take already in outputs/ keeps its files.

A workspace of that name already here is never written over unasked: the answer is 409 and the page asks, saying how to
keep it (rename it first, then fetch: the original comes in beside it). Restoring puts the published copy back: the
takes it lacks come again, titles and notes return to the published ones, the workspace holds the published takes again
(what was added leaves it and stays in the library; sections of its own stay), and it is locked.

    GET  /collection/diamonds[?refresh=1][&quick=1]   the sets: where each is published, its takes and bytes, here or not, a job;
                                                quick: within 1.5 s, what is still asked said so («asking»), filled in on the next look
    POST /collection/diamonds {name, restore}   fetch one; 409 while a workspace of that name is here and restore is false
"""
import json, os, re, shutil, threading, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

import collection

# where the 💎 workspaces are published: one Storage Bucket, a folder each. heresy/tools/publish-workspaces.sh reads this
# list too, so the Studio fetches from where the tool puts. A bucket is read over plain HTTPS: its files from
# /buckets/…/resolve/… (a redirect to the bytes); the Studio's huggingface_hub (pinned 0.36) knows no buckets.
HUB = "https://huggingface.co"
BUCKET = "goldhub/Ruach_Studio_Instruments_Probe_WS"
# HERESY 3141 (Viktor 01.12.2026, night: «Те все 💎 YuE2 пространства с демками, пожалуйста, в срез 2.1.0 в дефолт и при апдейте реорганизуй, чтобы они
# таким же макаром раскладывались по подпространствам… Так будет организованнее и будет свёртываться одно большое пространство»): each model's sets under one
# root of its own, as the 4.6B's were sung into «💎 FTW-4.6B / …»: «💎 YuE2-3B / Musical Styles / Pop». A set published before the roots names its old top
# (was) in its workspace.json and is read so; a Studio that had it under the old name has it moved under the root once (collection.nest_diamonds_once)
ROOT_3B, ROOT_FTW = "💎 YuE2-3B", "💎 FTW-4.6B"
SOURCES = [
    # HERESY 3142 (Viktor 01.12.2026: the 4.6B's demos «so users can experiment with the tracks and look at them as references»): the sets sung again on
    # RS-FTW-4.6B (1,058 takes with their whole passports, some 7 GB as MP3 320k), each fetched on its own word; soon: left out of the listing until its
    # folder is in the bucket (the hub and the update's offer never show a set nobody can get), shown by itself once it is published
    {"name": ROOT_FTW + " / Keys Probe", "folder": "ftw-4.6b-keys-probe", "soon": True},
    {"name": ROOT_FTW + " / Voice Types", "folder": "ftw-4.6b-voice-types", "soon": True},
    {"name": ROOT_FTW + " / Instrumental Probe", "folder": "ftw-4.6b-instrumental-probe", "soon": True},
    {"name": ROOT_FTW + " / Musical Styles", "folder": "ftw-4.6b-musical-styles", "soon": True},
    {"name": ROOT_3B + " / Instrumental Probe LoRA", "was": "💎 Instrumental Probe LoRA", "folder": "instrumental-probe-lora"},
    {"name": ROOT_3B + " / Instrumental Probe", "was": "💎 Instrumental Probe", "folder": "instrumental-probe"},
    {"name": ROOT_3B + " / Musical Styles", "was": "💎 Musical Styles", "folder": "musical-styles"},
    {"name": ROOT_3B + " / Voice Types", "was": "💎 Voice Types", "folder": "voice-types"},
    {"name": ROOT_3B + " / Voice Types LoRA", "was": "💎 Voice Types LoRA", "folder": "voice-types-lora"},   # HERESY 1167: the six voice adapters sung (Viktor 06.10)
    {"name": ROOT_3B + " / Dual CFG", "was": "💎 Dual CFG", "folder": "dual-cfg"},   # HERESY 1403 (Viktor 12.10.2026: «воркспейс… переименовать в `💎 Dual CFG`, залочить и оформить его в HF бакет»): the two guidances' grid
    {"name": ROOT_3B + " / Keys Probe", "was": "💎 Keys Probe", "folder": "keys-probe"},   # HERESY 1723 (Viktor 22.10.2026: «Да, выкладывай `💎 Keys Probe`»): one ballad in every key (1475)
]
# HERESY 3141: the 3B's own sets never published, kept where they were made («💎 YuE2 vs Others», 25 songs against the other engines), nested all the same.
# HERESY 3148 (Viktor 02.12.2026: «"YuE2 vs Others" смести ниже остальных 💎 пространств»): no longer: the Ring stays a root of its own, «💎 YuE2 vs Others /
# NN · …» as the battle's library_placement.py writes its takes there (MiniMax-Music3, ACE-Step 1.5 XL), listed by the page below every other 💎 root
LOCAL_3B = []


def nest_moves():
    """HERESY 3141: [(old top name, its name under its model's root)] for every set that had a top of its own before the roots (3148: the Ring not among them)"""
    moves = [(s["was"], s["name"]) for s in SOURCES if s.get("was")]
    return moves + [(w, ROOT_3B + " / " + w.replace("💎", "", 1).strip()) for w in LOCAL_3B]
MANIFEST = "workspace.json"
FORMAT = "ruach-workspace 1"
JOBS = {}
LOCK = threading.Lock()
CACHE = {}                                       # name -> (when, manifest or None, the hub's words when it failed)
TTL = 300
WAIT = 30                                        # HERESY 3204: the listing's one deadline for all its sources together, not each in turn
QUICK = 1.5                                      # HERESY 3244: the 💎 dialog's look answers within this, what is late filled in behind
ASKING, ANSWERS, ASK_LOCK = {}, {}, threading.Lock()   # HERESY 3244: the thread asking each source now, what each asking got
SAFE_NAME = re.compile(r"[0-9A-Za-z][0-9A-Za-z._-]{0,200}")
SAFE_FILE = re.compile(r"[0-9A-Za-z][0-9A-Za-z._ -]{0,200}\.(mp3|jpg|jpeg|png|webp)")


def _slug(name):
    return re.sub(r"[^0-9A-Za-z]+", "-", name).strip("-").lower() or "set"


def _url(src):
    return f"{HUB}/buckets/{BUCKET}/tree/{urllib.parse.quote(src['folder'])}"


def _token():
    """The owner's token while the repos are private: HF_TOKEN, HF_HOME's token, then the default place; none once they
    are public (never shown, never written anywhere)."""
    if os.environ.get("HF_TOKEN"):
        return os.environ["HF_TOKEN"]
    places = ([Path(os.environ["HF_HOME"]) / "token"] if os.environ.get("HF_HOME") else []) + [Path.home() / ".cache" / "huggingface" / "token"]
    for p in places:
        if p.is_file():
            t = p.read_text(encoding="utf-8").strip()
            if t:
                return t
    return None


class _TokenToTheHubOnly(urllib.request.HTTPRedirectHandler):
    """A file's bytes come from a signed address on another host: the token goes to the Hub only."""
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        new = super().redirect_request(req, fp, code, msg, headers, newurl)
        if new is not None and urllib.parse.urlparse(newurl).hostname != urllib.parse.urlparse(HUB).hostname:
            new.remove_header("Authorization")
        return new


def _get(path, dest=None):
    """One file of the bucket: its bytes, or written into dest (by parts, whole or not at all)."""
    req = urllib.request.Request(f"{HUB}/buckets/{BUCKET}/resolve/{urllib.parse.quote(path, safe='')}",
                                 headers={"User-Agent": "RuachStudio (the diamond sets; a header carries latin-1 only)"})
    token = _token()
    if token:
        req.add_header("Authorization", "Bearer " + token)
    with urllib.request.build_opener(_TokenToTheHubOnly).open(req, timeout=120) as r:
        if dest is None:
            return r.read()
        part = Path(str(dest) + ".part")
        with open(part, "wb") as f:
            shutil.copyfileobj(r, f, 1 << 20)
        os.replace(part, dest)
        return dest


def _say(e):
    """The hub's failure in words (never an empty list: «not published» and «no answer» are not the same)."""
    first = (str(getattr(e, "reason", "") or e).strip().splitlines() or [""])[0][:220]
    if isinstance(e, urllib.error.HTTPError):
        if e.code == 404:
            return "not in the bucket yet: no " + MANIFEST
        if e.code in (401, 403):
            return "the bucket is not open to this Studio (private: the owner's token is needed)"
        return f"Hugging Face answered {e.code}: {first}"
    if isinstance(e, (urllib.error.URLError, TimeoutError)):
        return "Hugging Face does not answer: " + first
    return type(e).__name__ + ": " + first


def _manifest(kit, src, refresh=False):
    hit = CACHE.get(src["name"])
    if hit and not refresh and time.time() - hit[0] < TTL:
        return hit[1], hit[2]
    try:
        m = json.loads(_get(src["folder"] + "/" + MANIFEST).decode("utf-8"))
        if m.get("format") != FORMAT:
            raise ValueError(f"{MANIFEST} is {m.get('format')!r}, this Studio reads {FORMAT!r}")
        if m.get("workspace") not in (src["name"], src.get("was")):   # HERESY 3141: one published under its old top name is the same set
            raise ValueError(f"{MANIFEST} holds {m.get('workspace')!r}, not {src['name']!r}")
        out = (m, "")
    except Exception as e:                       # noqa: BLE001: whatever the hub says, it is said, not swallowed
        out = (None, _say(e))
    CACHE[src["name"]] = (time.time(),) + out
    return out


def _here(d, outputs, name):
    return {n for w in collection.family(d, name) for n in d["workspaces"].get(w, []) if (outputs / n / "meta.json").is_file()}


def _ask(kit, src, refresh):
    """HERESY 3244: the thread asking for src's manifest, started unless one asks already: a look after a look on a slow line waits for the
    asking that is under way instead of starting it again beside it. What it got is in ANSWERS (and in CACHE)."""
    name = src["name"]
    with ASK_LOCK:
        t = ASKING.get(name)
        if t is not None and t.is_alive():
            return t

        def run():
            try:
                ANSWERS[name] = _manifest(kit, src, refresh)
            finally:
                with ASK_LOCK:
                    if ASKING.get(name) is threading.current_thread():
                        ASKING.pop(name, None)
        t = threading.Thread(target=run, daemon=True)
        ASKING[name] = t
        ANSWERS.pop(name, None)
        t.start()
        return t


def listing(kit, outputs, config_dir, refresh=False, quick=False):
    d = collection.load(config_dir)
    # HERESY 3244 (the 2.1.0 soak's leftover: «/collection/diamonds 30 s on slow links»): quick (the 💎 dialog's look) answers within QUICK with what is
    # known now: a set in CACHE as it is (older than TTL too, while it is asked anew behind), the others said as still asked («asking»: how many);
    # the dialog looks again while any is, and the threads already asking are waited for, not started again. Without quick, WAIT as before
    threads = {}
    for s in SOURCES:
        hit = CACHE.get(s["name"])
        if hit and not refresh and time.time() - hit[0] < TTL:
            ANSWERS[s["name"]] = hit[1:]
            continue
        threads[s["name"]] = _ask(kit, s, refresh)
    # HERESY 3204 (the 2.1.0 Windows soak, round 7: the first ask after a lab start took 90-96 s, each of the 11 threads joined for 30 s in turn, a
    # ceiling of 330 s under a message saying 30): one deadline shared by all; what has not come by then is said as not come, and its thread goes on
    # filling CACHE for the next ask
    wait = min(QUICK, WAIT) if quick else WAIT
    end = time.monotonic() + wait
    for t in threads.values():
        t.join(max(0.0, end - time.monotonic()))
    sets, asking = [], 0
    for s in SOURCES:
        t = threads.get(s["name"])
        late = t is not None and t.is_alive()        # still asked: a thread that answers later is not half-read here
        if late:
            asking += 1
            old = CACHE.get(s["name"])
            m, err = (old[1], old[2]) if old and old[1] else (None, f"Hugging Face did not answer in {wait:g} s (asked again on the next look)")
        else:                                        # ended without an answer (an error the ask did not catch): not a late answer, said so
            m, err = ANSWERS.get(s["name"]) or (None, "the ask for this set ended without an answer (asked again on the next look)")
        if s.get("soon") and not m and err.startswith("not in the bucket yet"):
            continue                                 # HERESY 3142: not published yet: no row nobody can use
        here = s["name"] in d["workspaces"]
        item = {"name": s["name"], "repo": BUCKET + "/" + s["folder"], "type": "bucket", "url": _url(s), "here": here,
                "here_takes": len(_here(d, outputs, s["name"])) if here else 0, "published": bool(m), "error": err}
        if late:
            item["asking"] = True
        if m:
            takes = m.get("takes") or []
            item.update(takes=len(takes), bytes=sum(int(t.get("bytes") or 0) for t in takes), date=m.get("published", ""),
                        missing=sum(1 for t in takes if not (outputs / str(t.get("name")) / "meta.json").is_file()))
        job = JOBS.get(s["name"])
        if job:
            item["job"] = {k: job.get(k) for k in ("status", "restore", "done", "total", "got", "bytes", "made", "titles", "error")}
        sets.append(item)
    out = {"sets": sets}
    if asking:
        out.update(asking=asking, note=f"still asking {asking} source{'s' if asking != 1 else ''}: filled in on the next look")
    return out


def fetch(kit, outputs, config_dir, name, restore):
    """(code, body): 202 and the listing when it starts; 409 when a workspace of that name is here and restore is not asked."""
    src = next((s for s in SOURCES if s["name"] == name), None)
    if not src:
        return 400, {"error": f"no published workspace named {name}"}
    if JOBS.get(name, {}).get("status") == "running":
        return 202, listing(kit, outputs, config_dir, quick=True)
    d = collection.load(config_dir)
    if name in d["workspaces"] and not restore:
        return 409, {"error": "exists", "name": name, "here_takes": len(_here(d, outputs, name))}
    m, err = _manifest(kit, src, refresh=True)
    if not m:
        return 502, {"error": err}
    with LOCK:
        if JOBS.get(name, {}).get("status") == "running":
            return 202, listing(kit, outputs, config_dir, quick=True)
        JOBS[name] = {"status": "running", "restore": bool(restore), "started": time.time(), "done": 0, "total": 0, "got": 0, "bytes": 0}
    threading.Thread(target=_run, args=(kit, outputs, config_dir, src, m, bool(restore)), daemon=True).start()
    return 202, listing(kit, outputs, config_dir, quick=True)


def _write_json(path, value):
    tmp = Path(str(path) + ".part")
    Path(tmp).write_text(json.dumps(value, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, path)


def _run(kit, outputs, config_dir, src, m, restore):
    name, job = src["name"], JOBS[src["name"]]
    stage = kit / "tmp" / "diamond" / _slug(name)
    try:
        takes = []
        for t in m.get("takes") or []:
            n, audio, cover = str(t.get("name") or ""), str(t.get("audio") or ""), t.get("cover")
            if not SAFE_NAME.fullmatch(n) or ".." in n or not SAFE_FILE.fullmatch(audio) or (cover and not SAFE_FILE.fullmatch(str(cover))):
                raise ValueError(f"{MANIFEST} names a take or a file this Studio will not write: {n!r}")
            takes.append(t)
        need = [t for t in takes if not (outputs / t["name"] / "meta.json").is_file()]
        fresh = {t["name"] for t in need}
        files = [t[k] for t in need for k in ("audio", "cover") if t.get(k)]
        job.update(total=len(files), bytes=sum(int(t.get("bytes") or 0) for t in need))
        if files:
            (stage / src["folder"]).mkdir(parents=True, exist_ok=True)
            for f in files:
                p = _get(src["folder"] + "/" + f, stage / src["folder"] / f)
                job["done"] += 1
                job["got"] += os.path.getsize(p)
        made = 0
        for t in need:
            dst, got = outputs / t["name"], stage / src["folder"]
            dst.mkdir(parents=True, exist_ok=True)
            shutil.move(str(got / t["audio"]), str(dst / "audio.mp3"))
            if t.get("cover"):
                shutil.move(str(got / t["cover"]), str(dst / "artwork.jpg"))
            if t.get("artwork"):
                _write_json(dst / "artwork.json", t["artwork"])
            _write_json(dst / "request.json", t.get("request") or {})
            meta = dict(t.get("meta") or {})
            meta.update(title=t.get("title") or meta.get("title") or t["name"], format="mp3")
            meta.setdefault("created", int(time.time()))
            _write_json(dst / "meta.json", meta)            # last: the library lists a take only once it is whole
            made += 1
        titles = 0
        if restore:                                         # the takes that were here: their published titles again
            import api                                      # the engine keeps meta.json; its own call writes it
            for t in takes:
                if t["name"] in fresh or not t.get("title"):
                    continue
                cur = json.loads(Path(outputs / t["name"] / "meta.json").read_text(encoding="utf-8")).get("title")
                if cur != t["title"]:
                    api._engine("/library/update?name=" + urllib.parse.quote(t["name"]), {"title": t["title"]})
                    titles += 1
        with collection.LOCK:
            d = collection.load(config_dir)
            places = {name: []}
            for t in takes:
                sec = str(t.get("section") or "")
                w = collection.ws_name(name + collection.SEP + sec) if sec else name
                places.setdefault(w, []).append(t["name"])
            for w, names in places.items():
                d["workspaces"][w] = sorted(set(names))     # the published takes; what was added leaves (it stays in the library)
            for t in takes:
                if t.get("note"):
                    d["notes"][t["name"]] = str(t["note"])[:4000]
                elif restore:
                    d["notes"].pop(t["name"], None)
            d["locks"].setdefault(name, {})["workspace"] = True
            collection.prune_pins(d)
            collection.save(config_dir, d)
        job.update(status="done", made=made, titles=titles, finished=time.time())
    except Exception as e:                                  # noqa: BLE001: said on the page, in the hub's own words
        job.update(status="failed", error=_say(e) if isinstance(e, (urllib.error.URLError, TimeoutError)) else str(e)[:300])
