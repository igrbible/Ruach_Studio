"""HERESY 3101: a reading on the Intel card that gave the card to a song goes on from the first piece it had not finished, instead of reading again from
its first piece (3073's review). A made-up engine reads on "the Intel card" through the real worker (no card is touched: its Python is this one), the
Studio's engine a stand-in that sings when told, the song's ask reader.yield_arc itself. Proven against an unbroken reading of the same text and seed:
the yield after piece 2 keeps pieces 1–2 byte for byte (never asked of the engine again), the piece the song cut (a half-written file left in its
place) and those after it read again by the new worker with the very requests an unbroken reading sends (the anchor given to the new worker from the
anchor piece's own sound and words, the bridge's piece before), the run's pieces and the take's sound the same as the unbroken reading's, the run
saying kept_pieces, read_again_pieces and resumed_from; a kept piece changed on disk while it waited read again from it; a voice changed while it
waited: read again from its start, saying why (resume_refused); the ear's pass cut mid-way: the piece it had swapped put back as read, its leftovers
taken away; the place, the voices and the settings compared.
    python3 lab/test_reader_resume_3101.py"""
import fcntl
import hashlib
import http.server
import json
import os
import sys
import tempfile
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
os.environ.setdefault("CUDA_VISIBLE_DEVICES", "")
import numpy as np  # noqa: E402
import soundfile as sf  # noqa: E402
import collection  # noqa: E402
import reader as r  # noqa: E402

bad = []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:900] + ")"))
    if not ok:
        bad.append(what)


def until(fn, s=20.0):
    t0 = time.time()
    while time.time() - t0 < s:
        v = fn()
        if v:
            return v
        time.sleep(0.02)
    return None


class Cancelled(Exception):
    pass


class Turn:
    lock = threading.Lock()

    def __init__(self, job):
        self.job = job

    def __enter__(self):
        Turn.lock.acquire()
        self.job["status"] = "running"
        return self

    def __exit__(self, *a):
        Turn.lock.release()
        return False


def sha(p):
    return hashlib.sha1(Path(p).read_bytes()).hexdigest() if Path(p).is_file() else None


with tempfile.TemporaryDirectory() as tmp:
    kit = Path(tmp)
    outputs, cfg = kit / "outputs", kit / "user"
    outputs.mkdir()
    jobs, lock, said = {}, threading.Lock(), []
    STATE = {"cards": [{"index": 0, "name": "RTX 3090"}], "roles": {"jobs": [0]}, "arc": [{"index": 100, "name": "Intel Arc Pro B50"}], "studio_now": 100}
    ENG = {"busy": False, "loaded": 0}

    class Hw(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            b = json.dumps({"busy": ENG["busy"], "loaded_bytes": ENG["loaded"]}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

        def log_message(self, *a):
            pass

    hs = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Hw)
    threading.Thread(target=hs.serve_forever, daemon=True).start()
    arc_lock = kit / "arc.lock"
    r.setup(kit=kit, jobs=jobs, lock=lock, wait_card=None, turn=Turn, free_gpu=lambda *a, **k: (0, 24000), say=said.append, outputs=outputs,
            config_dir=lambda: cfg, collection=collection, slug=lambda s: "-".join(s.lower().split())[:40] or "x", gpus_state=lambda: STATE,
            studio_now=lambda: 100, engine_url=f"http://127.0.0.1:{hs.server_address[1]}", unload_engine=lambda why: 0, cancelled=Cancelled,
            arc_lock=str(arc_lock), yield_writer=lambda why: None, arc_resetting=lambda: False)
    r.PLACE_LOOK_S, r.ARC_WATCH_S, r.ARC_HANDBACK_S = 0.05, 30.0, 0.0   # the watch slowed: the song's own ask (yield_arc) gives the card back

    def door_free():
        with open(arc_lock, "a") as f:
            try:
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                fcntl.flock(f, fcntl.LOCK_UN)
                return True
            except OSError:
                return False

    # a made-up engine: logs every request it gets (its process, its words, its reference, the bridge's piece before, its seed); its sound and its
    # codec codes made from its words and its seed only, so two readings of the same requests are the same sound
    ed = kit / "user/reader/engines/twinr"
    ed.mkdir(parents=True)
    (ed / "engine.py").write_text(
        "import json, os, time\nimport numpy as np\n"
        "def load(device, kit):\n    return {'device': device}\n"
        "def reference(h, wav, sr, text):\n    return {'n': int(len(wav)), 'sr': int(sr), 'sum': round(float(np.abs(wav).astype(np.float64).sum()), 4), 'text': text}\n"
        "def say(h, text, ref, opts):\n"
        "    open(os.environ['TWINR_LOG'], 'a', encoding='utf-8').write(json.dumps({'pid': os.getpid(), 'text': text, 'ref': ref,\n"
        "        'prev': [p.get('text') for p in opts.get('previous') or []], 'seed': opts.get('seed')}, ensure_ascii=False) + '\\n')\n"
        "    time.sleep(float(os.environ.get('TWINR_SLOW', '0')))\n"
        "    n = int(24000 * (0.3 + 0.03 * len(text)))\n"
        "    f = 180.0 + 40.0 * np.random.default_rng(int(opts.get('seed') or 0)).random()\n"
        "    y = (0.2 * np.sin(2 * np.pi * f * np.arange(n) / 24000)).astype(np.float32)\n"
        "    h['last_codes'] = {'codes': (np.arange(8 * (n // 1920)).reshape(8, n // 1920) % 1024).tolist(), 'codec': 'twin', 'sample_rate': 24000}\n"
        "    return y, 24000\n")
    json.dump({"id": "twinr", "label": "Twin R · test", "python": {"cpu": sys.executable, "xpu": sys.executable}, "tag_re": "<\\|[a-z]+:[a-z_]+\\|>",
               "need_mb": 100}, open(ed / "engine.json", "w"))
    TEXT = ("Первая фраза этой проверки нарочно длинная, чтобы её чтение держало голос всех следующих кусков до самого конца.\n\n"
            "Вторая фраза тоже есть.\n\nТретья фраза короче.\n\nЧетвёртая фраза здесь.\n\nПятая фраза последняя.")
    WORDS = ["Перв", "Втор", "Трет", "Четв", "Пят"]

    def lines(log):
        out = []
        for x in (log.read_text(encoding="utf-8").splitlines() if log.is_file() else []):
            v = json.loads(x)
            v["w"] = next((k for k, w in enumerate(WORDS) if v["text"].replace("\u0301", "").startswith(w)), -1)
            out.append(v)
        return out

    def read(name, body, slow="0", at=None, meanwhile=None):
        """A reading on the Intel card; at: the song asks for the card once this many pieces were asked of the engine (meanwhile(d) runs while it
        sings, the reading waiting), then the song ends. Returns (run.json, the engine's log, the files' prints taken while it waited)."""
        log = kit / f"{name}.log"
        os.environ["TWINR_LOG"], os.environ["TWINR_SLOW"] = str(log), slow
        res = r.say(dict({"mode": "narration", "text": TEXT, "card": 100, "engine": "twinr", "seed": 7, "hear": False, "split": "sentence",
                          "bridge": True}, **body))
        key, d, prints = "reader:" + res["id"], r.runs_home() / res["id"], {}
        if at is not None:
            until(lambda: len(lines(log)) >= at, 60)
            ENG["busy"] = True                           # the song that asked sings now
            gave = r.yield_arc("the Studio's song")
            until(lambda: "waits for the Intel card" in (jobs.get(key) or {}).get("waiting", ""), 10)
            prints = {i: sha(r._piece_path(d, i)) for i in range(5)}
            prints["gave"] = gave
            prints["waiting"] = (jobs.get(key) or {}).get("waiting", "")
            if meanwhile:
                meanwhile(d)
            ENG["busy"] = False
        until(lambda: key not in jobs, 120)
        return json.load(open(d / "run.json", encoding="utf-8")), lines(log), prints, d

    def take_sound(rj):
        x, sr = sf.read(str(outputs / str(rj.get("take") or "-") / "audio.wav"), dtype="float32", always_2d=True)
        return x, sr

    def pieces_of(rj):
        return [{k: v for k, v in p.items() if k != "gen_s"} for p in rj["pieces"]]

    def final(log):
        """The last request the engine got for each piece, without its process."""
        out = {}
        for v in log:
            out[v["w"]] = {k: v[k] for k in ("text", "ref", "prev", "seed")}
        return out

    # the unbroken reading: the measure the resumed one is held to
    ra, la, _pa, da = read("a", {})
    check("an unbroken reading on the Intel card: done, five pieces, the first the anchor (2.5 s and more), the bridge sent, nothing kept or resumed said",
          ra.get("status") == "done" and ra.get("of") == 5 and (ra.get("anchors") or {}).get("") == 0 and len(la) == 5 and
          all(v["prev"] for v in la[2:]) and not any(k in ra for k in ("kept_pieces", "resumed_from", "arc_gave")),
          ({k: ra.get(k) for k in ("status", "of", "anchors", "error")}, la))
    check("  its pieces after the anchor read in the anchor's reference (the first piece's own sound and words)",
          la[0]["ref"] is None and all((v["ref"] or {}).get("n") == int(24000 * (0.3 + 0.03 * len(la[0]["text"]))) and
                                       v["ref"].get("text") == ra["pieces"][0]["plain"] for v in la[1:]), la)
    xa, sra = take_sound(ra)

    # the song comes while piece 3 reads: pieces 1–2 kept as they were read, a half-written file left where piece 3 was going
    def half(d):
        b = r._piece_path(d, 1).read_bytes()
        r._piece_path(d, 2).write_bytes(b[: len(b) // 2])   # as a write the yield cut would leave it
    rb, lb, pb, db = read("b", {}, slow="0.4", at=3, meanwhile=half)
    first_pid = lb[0]["pid"]
    check("the song asks while piece 3 reads (yield_arc True): the reading waits for the card, saying it keeps the 2 read whole and reads on from there",
          pb.get("gave") is True and "waits for the Intel card" in pb.get("waiting", "") and
          any("after 2 of 5 pieces: it keeps the 2 read whole and reads on from there" in x for x in said), (pb, said[-6:]))
    check("  the song done: it reads on and lands; its run says it gave the card once, kept 2 pieces, read 3 again, from piece 3; the door let go",
          rb.get("status") == "done" and rb.get("arc_gave") == 1 and rb.get("kept_pieces") == 2 and rb.get("read_again_pieces") == 3 and
          rb.get("resumed_from") == 3 and rb.get("done") == 5 and "resume_refused" not in rb and door_free(),
          {k: rb.get(k) for k in ("status", "arc_gave", "kept_pieces", "read_again_pieces", "resumed_from", "done", "error")})
    check("  said in the log: keeps the 2 of 5 pieces read whole and reads on from piece 3",
          any("keeps the 2 of 5 pieces read whole and reads on from piece 3" in x for x in said), said[-6:])
    per = {k: [v["pid"] for v in lb if v["w"] == k] for k in range(5)}
    check("  pieces 1 and 2 asked of the engine once (by the worker that gave the card), never again; piece 3 asked by both (cut, then read again); 4 and 5 only by the new worker",
          per[0] == [first_pid] and per[1] == [first_pid] and len(per[2]) == 2 and per[2][0] == first_pid and per[2][1] != first_pid and
          per[3] == [per[2][1]] and per[4] == [per[2][1]], per)
    check("  pieces 1 and 2 byte for byte as they were when the card went; piece 3 (half-written then) read whole again",
          sha(r._piece_path(db, 0)) == pb[0] and sha(r._piece_path(db, 1)) == pb[1] and pb[0] and pb[1] and sha(r._piece_path(db, 2)) != pb[2] and
          abs(sf.info(str(r._piece_path(db, 2))).frames / 24000.0 - rb["pieces"][2]["seconds"]) < 0.001, (pb, rb["pieces"][2].get("seconds")))
    check("  the pieces read again sent as an unbroken reading sends them: the anchor's reference made by the new worker from piece 1's own sound and words, the bridge's piece before, the seed",
          final(lb) == final(la), (final(lb), final(la)))
    check("  its run's pieces as the unbroken reading's (their seconds, pitch, tries, place in the take), its anchors and its bridge's count the same",
          pieces_of(rb) == pieces_of(ra) and rb.get("anchors") == ra.get("anchors") and rb.get("bridge_missing") == ra.get("bridge_missing") and
          rb.get("drifts") == ra.get("drifts"), (pieces_of(rb), pieces_of(ra)))
    xb, srb = take_sound(rb)
    check("  the take's sound the same as the unbroken reading's, sample for sample (the same joins, seams and gain)",
          srb == sra and xb.shape == xa.shape and np.array_equal(xb, xa), (xb.shape, xa.shape))

    # a kept piece changed on disk while it waited: not kept, read again from it
    def spoil(d):
        b = r._piece_path(d, 1).read_bytes()
        r._piece_path(d, 1).write_bytes(b[: len(b) - 4096])
    rc, lc, pc, dc = read("c", {}, slow="0.4", at=4, meanwhile=spoil)
    perc = {k: len([v for v in lc if v["w"] == k]) for k in range(5)}
    check("a kept piece found changed when the card came back (piece 2 cut short on disk): kept only piece 1, read again from piece 2, said why",
          rc.get("status") == "done" and rc.get("kept_pieces") == 1 and rc.get("resumed_from") == 2 and rc.get("read_again_pieces") == 4 and
          perc == {0: 1, 1: 2, 2: 2, 3: 2, 4: 1} and any("keeps the 1 of 5 pieces read whole and reads on from piece 2 (piece 2 is not as it was read)" in x for x in said),
          ({k: rc.get(k) for k in ("status", "kept_pieces", "resumed_from", "error")}, perc, said[-4:]))
    check("  and still the unbroken reading's requests and take", final(lc) == final(la) and np.array_equal(take_sound(rc)[0], xa), final(lc))

    # a voice changed while it waited: read again from its start, said
    vh = r.voices_home()
    vh.mkdir(parents=True, exist_ok=True)
    sf.write(str(vh / "v1.wav"), (0.2 * np.sin(2 * np.pi * 150.0 * np.arange(72000) / 24000)).astype(np.float32), 24000)
    json.dump({"name": "V1", "text": "Голос для проверки.", "kind": "own"}, open(vh / "v1.json", "w", encoding="utf-8"))

    def new_clip(d):
        sf.write(str(vh / "v1.wav"), (0.2 * np.sin(2 * np.pi * 170.0 * np.arange(72000) / 24000)).astype(np.float32), 24000)
    rd, ld, pd, dd = read("d", {"voice": "v:v1"}, slow="0.4", at=3, meanwhile=new_clip)
    perd = {k: len([v for v in ld if v["w"] == k]) for k in range(5)}
    check("a voice's clip changed while it waited: read again from its start (pieces 1 and 2 asked again), its run saying why (resume_refused), nothing kept",
          rd.get("status") == "done" and rd.get("kept_pieces") == 0 and rd.get("read_again_pieces") == 5 and "resumed_from" not in rd and
          "a voice changed" in str(rd.get("resume_refused")) and "v1" in str(rd.get("resume_refused")) and perd == {0: 2, 1: 2, 2: 2, 3: 1, 4: 1} and
          any("reads again from its start: a voice changed" in x for x in said),
          ({k: rd.get(k) for k in ("status", "kept_pieces", "resume_refused", "error")}, perd))
    check("  read in the new clip after it (the reference's sound is the new clip's)",
          ld[-1]["ref"]["sum"] != ld[0]["ref"]["sum"] and ld[-1]["ref"]["n"] == 72000, (ld[0]["ref"], ld[-1]["ref"]))

    # what the run's pieces were read with, compared: the place, a voice, the settings
    vs = {x["id"]: x for x in r._voice_rows()}
    base = {"voices": {"": "v1"}, "pieces": rd["pieces"], "engine": "twinr", "temperature": 0.8, "seed": 7}
    s0 = r._resume_sig(base, "xpu", 100, None, vs)
    check("the comparison: the same run, place and voices are the same; another place, another tier, another seed or temperature are not, each said",
          r._resume_differs(s0, r._resume_sig(base, "xpu", 100, None, vs)) is None and
          "the processor" in str(r._resume_differs(s0, r._resume_sig(base, "cpu", None, None, vs))) and
          "in arc-q4" in str(r._resume_differs(s0, r._resume_sig(base, "xpu", 100, {"id": "arc-q4"}, vs))) and
          "settings changed" in str(r._resume_differs(s0, r._resume_sig(dict(base, seed=8), "xpu", 100, None, vs))) and
          "settings changed" in str(r._resume_differs(s0, r._resume_sig(dict(base, temperature=0.9), "xpu", 100, None, vs))) and
          "not known" in str(r._resume_differs(None, s0)))

    # the ear's pass cut mid-way (it reads again on the card): a piece it had swapped put back as read, its leftovers taken away
    de = kit / "ear"
    de.mkdir()
    for i in range(3):
        sf.write(str(r._piece_path(de, i)), (0.1 * (i + 1) * np.ones(2400)).astype(np.float32), 24000, subtype="FLOAT")
    mk = {i: {"print": r._piece_print(de, i)} for i in range(3)}
    as_read = sha(r._piece_path(de, 1))
    os.replace(r._piece_path(de, 1), de / "piece-001.first.wav")       # what _hear_pass does when a re-read wins
    sf.write(str(r._piece_path(de, 1)), np.zeros(2400, dtype=np.float32), 24000, subtype="FLOAT")
    sf.write(str(de / "piece-002.retry1.wav"), np.zeros(10, dtype=np.float32), 24000, subtype="FLOAT")   # a re-read the card cut
    k, why = r._kept_prefix(de, mk, 3)
    check("the ear's pass cut mid-way: all three pieces kept, the one it had swapped put back as it was read, the re-read's leftovers and the first reading's copy taken away (the pass runs again on the pieces as read)",
          (k, why) == (3, None) and sha(r._piece_path(de, 1)) == as_read and not list(de.glob("*.retry*")) and not list(de.glob("*.first.wav")),
          (k, why, sorted(x.name for x in de.iterdir())))
    k2, why2 = r._kept_prefix(de, {0: mk[0], 2: mk[2]}, 3)
    check("  a piece never marked finished (piece 2): kept is piece 1 alone, what follows it read again", (k2, why2) == (1, "piece 2 was not finished when the card went"),
          (k2, why2))
    hs.shutdown()
    r.unload()
print("test_reader_resume_3101:", "FAILED " + ", ".join(bad) if bad else "all passed")
sys.exit(1 if bad else 0)
