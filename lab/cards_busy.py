"""HERESY 3020 (Viktor 26.11.2026: «И вот ситуация с занятыми картами — здесь нужен сторож в таких случаях, а не вечное ожидание и не тихий фейл.
Дополнительный диалог с возможным решением и выбором железа для данной задачи, или отмене»): the card guard's refusal said in words and offered as a
choice. When a job of the lab needs a card and the cards are there but busy, free_gpu raises CardsBusy (a RuntimeError, so every caller that caught the
refusal before still catches it, its words as before with who holds the cards after them); the job that can do something else adds its offer, and the
page asks once (HeresyDialog.cardsBusy): the processor where that model runs there (this machine's own past runs say how much slower), wait for a card
(said in the bar's activity with its Stop, ending by itself when a card frees), or cancel.

    setup(outputs=, jobs=, lock=, act_names=, take_secs=, expect=, training=, training_now=, runs_dir=)
    holders()                  [{kind: training|engine|job|process, who, gpus: [index], mb}] the largest first; [] when nvidia-smi cannot say
    said(holders)              the same in one English line, for the logs and the refusal's words
    offer(kind, name, need, holders, cpu=False, mode="", wait=True)   {kind, need, holders, choices: [{way: cpu|wait, …}]}
    busy_of(exc)               {"busy": offer} for a job's record when exc is a CardsBusy that was offered, else {}
HERESY 3533, 3534: a card too small and a computer with no NVIDIA card are told apart from a busy one, since no wait ends either:
    CardTooSmall               a CardsBusy whose offer has no wait: its busy carries small {card, limited} (MB of the largest card here), its choices the
                               processor alone, or none where the model runs only on a card
    no_card(what)              the plain refusal of a room that runs on an NVIDIA card alone, with what does work on such a computer"""
import json
import subprocess
import time
from pathlib import Path

H = {}
PACE_S = 600                                           # this machine's past runs read again after ten minutes
_PACES = {"at": 0.0, "v": {}}


class CardsBusy(RuntimeError):
    """free_gpu's refusal while cards are there but busy: str() is its words; need (MB), holders (holders()); offer() adds the job's choices."""

    def __init__(self, text, need, holders_now):
        super().__init__(text)
        self.need, self.holders, self.busy = need, holders_now, None

    def offer(self, kind, name, cpu=False, mode=""):
        self.busy = offer(kind, name, self.need, self.holders, cpu, mode)
        return self


class CardTooSmall(CardsBusy):
    """HERESY 3533: no card of the lab's jobs holds the need even when it stands empty. card: MB the largest one could give (its VRAM limit counted)."""

    def __init__(self, need, card, limited=False, what="this", words=""):
        super().__init__(words or f"the card is too small for {what}: it needs {need} MB, and the largest card here can give {card} MB"
                         + (" under its limit (Engine \u2192 GPUs)" if limited else ""), need, [])
        self.card, self.limited = card, limited

    def offer(self, kind, name, cpu=False, mode=""):
        self.busy = dict(offer(kind, name, self.need, [], cpu, mode, wait=False), small={"card": self.card, "limited": self.limited})
        return self


class OutOfRoom(CardTooSmall):
    """HERESY 3533: a job a card was given to, that ran out of its memory there (the song longer, or the desktop holding more, than its need reckons): said
    in words with the processor offered, not as the last line of a traceback."""

    def __init__(self, need, what="this"):
        RuntimeError.__init__(self, f"the card ran out of memory for {what} (it asked {need} MB)")
        self.need, self.holders, self.busy, self.card, self.limited = need, holders(), None, 0, False

    def offer(self, kind, name, cpu=False, mode=""):
        self.busy = dict(offer(kind, name, self.need, self.holders, cpu, mode, wait=False), ranout=True)
        return self


OOM_WORDS = ("out of memory", "cuda_error_out_of_memory", "cudnn_status_alloc_failed")


def ran_out(text):
    """whether a job's stderr says its card's memory ran out"""
    t = str(text or "").lower()
    return any(w in t for w in OOM_WORDS)


NO_CARD = ("{0} runs on an NVIDIA card only, and this computer has none (nvidia-smi names no card). What works here: songs, their stems and upscale, Whisper, "
           "the Refiner's other steps and the Library")


class NoCard(RuntimeError, ValueError):
    """HERESY 3534: a room that runs on an NVIDIA card alone, asked on a computer with none: refused at once, never queued. A ValueError too: what was
    asked cannot be done here, so every route answers it as a refusal (400) and not as a fault of the lab (500)."""


def no_card(what):
    return NoCard(NO_CARD.format(what))


def setup(**kw):
    H.update(kw)


def gpu_apps():
    """[(pid, card index, MiB)] of every process on an NVIDIA card; [] when nvidia-smi cannot say (no card, no driver)."""
    try:
        q = subprocess.run(["nvidia-smi", "--query-gpu=index,uuid", "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=20,
                           encoding="utf-8", errors="replace")
        a = subprocess.run(["nvidia-smi", "--query-compute-apps=pid,gpu_uuid,used_memory", "--format=csv,noheader,nounits"], capture_output=True,
                           text=True, timeout=20, encoding="utf-8", errors="replace")
    except (OSError, subprocess.SubprocessError):
        return []
    index = {}
    for line in (q.stdout or "").splitlines():
        p = [x.strip() for x in line.split(",")]
        if len(p) == 2 and p[0].isdigit():
            index[p[1]] = int(p[0])
    out = []
    for line in (a.stdout or "").splitlines():
        p = [x.strip() for x in line.split(",")]
        if len(p) == 3 and p[0].isdigit() and p[1] in index:
            out.append((int(p[0]), index[p[1]], int(p[2]) if p[2].isdigit() else 0))
    return out


def unit_of(pid):
    """The systemd unit a process runs in ("ruach-train-…", "ruach-studio", "heresy-lab"), "" when there is none to read (Windows, macOS)."""
    import winx                                          # /proc read through winx (HERESY 2934's lock)
    return winx.proc_unit(pid)


def proc_name(pid):
    try:
        import gpu_guard                                  # the guard's own name for a process (vLLM, python…)
        return gpu_guard._name(pid)
    except Exception:
        return "?"


def _lab_job_on(card):
    """The lab's own job running on that card, in words («stems (BS-Roformer, htdemucs) · take»), or ""."""
    jobs, lock = H.get("jobs"), H.get("lock")
    if jobs is None or lock is None:
        return ""
    names = H.get("act_names") or {}
    with lock:
        for k, v in jobs.items():
            if v.get("status") == "running" and v.get("gpu") == card:
                if H.get("says"):                         # HERESY 3573: as the strip and the queue say it
                    return " · ".join(x for x in H["says"](k, v)[1:] if x)
                kind, _, name = k.partition(":")
                return f"{names.get(kind, kind)} · {name.split(':')[0]}"
    return ""


def _trainer_run_on(card):
    """The Trainer's own run holding that card (its name), or ""."""
    tr = H.get("training")
    if tr is None:
        return ""
    try:
        for rname, run in list(tr.RUNS.items()):
            if run.get("status") in ("running", "stopping") and card in tr.run_cards(tr._meta(tr.paths(H["kit"])["runs"] / rname)):
                return rname
    except Exception:
        return ""
    return ""


def holders():
    by = {}
    for pid, card, mb in gpu_apps():
        unit = unit_of(pid)
        if unit.startswith("ruach-train-"):
            kind, who = "training", unit[len("ruach-train-"):]
            if H.get("training"):                        # HERESY 3574: a run named in another alphabet, by its own name
                who = H["training"].run_of_unit(H["kit"], who)
        elif unit == "ruach-studio":
            kind, who = "engine", "yue-server"
        elif unit == "heresy-lab":
            job, run = _lab_job_on(card), _trainer_run_on(card)
            kind, who = ("job", job) if job else ("training", run) if run else ("job", "")
        else:
            run = _trainer_run_on(card)
            kind, who = ("training", run) if run else ("process", proc_name(pid))
        h = by.setdefault((kind, who), {"kind": kind, "who": who, "gpus": [], "mb": 0})
        if card not in h["gpus"]:
            h["gpus"].append(card)
        h["mb"] += mb
    out = sorted(by.values(), key=lambda h: -h["mb"])
    for h in out:
        h["gpus"].sort()
    return out


def said(hs):
    words = {"training": "the training \u201c{0}\u201d", "engine": "the Studio's engine", "job": "the lab's job \u201c{0}\u201d", "process": "the process {0}"}
    parts = []
    for h in hs:
        w = words.get(h["kind"], "{0}")
        w = w.format(h["who"]) if h["who"] else w.replace(" \u201c{0}\u201d", "").replace(" {0}", "")
        parts.append(f"{w} on " + ", ".join(f"GPU{g}" for g in h["gpus"]) + f" ({round(h['mb'] / 1024, 1)} GB)")
    return "; ".join(parts)


def _median(xs):
    xs = sorted(xs)
    if not xs:
        return None
    k = len(xs) // 2
    return xs[k] if len(xs) % 2 else (xs[k - 1] + xs[k]) / 2


def paces():
    """This machine's own runs, from the manifests of what the lab made: {kind: {mode: {"card": [s a second], "processor": [...]}}}."""
    now = time.time()
    if now - _PACES["at"] < PACE_S and _PACES["v"]:
        return _PACES["v"]
    v = {}
    outputs, secs_of = H.get("outputs"), H.get("take_secs")
    if outputs is not None and secs_of is not None:
        for kind in ("stems", "upscale"):
            for man in Path(outputs).glob(f"*/derived/{kind}-*/manifest.json"):
                try:
                    m = json.loads(man.read_text(encoding="utf-8"))
                except (OSError, ValueError):
                    continue
                took, gpu = float(m.get("took") or 0), m.get("gpu")
                if took <= 0 or gpu is None or m.get("kind") != kind:
                    continue
                secs = secs_of(man.parent.parent.parent.name)
                if not secs:
                    continue
                dev = "processor" if gpu == "processor" else "card"
                v.setdefault(kind, {}).setdefault(str(m.get("mode") or ""), {"card": [], "processor": []})[dev].append(took / secs)
    _PACES.update(at=now, v=v)
    return v


def cpu_choice(kind, name, mode=""):
    """The processor's estimate: this machine's past runs on the processor against those on a card (the same mode, else the kind's), times what a card
    would take; unknown said as unknown, never a guess. behind: a training runs, the job goes behind it (nice 19, 8 threads), slower still."""
    runs = paces().get(kind) or {}
    same = runs.get(mode) or {}
    card, cpu, n = _median(same.get("card") or []), _median(same.get("processor") or []), len(same.get("processor") or [])
    if not (card and cpu):                             # the kind's: only modes run both ways, each mode against itself (an eight-stem split on a card
        both = [(x["card"], x["processor"]) for x in runs.values() if x["card"] and x["processor"]]   # is no measure of a vocals split on the processor)
        ratios = [_median(p) / _median(c) for c, p in both]
        card, cpu, n = (1.0, _median(ratios), sum(len(p) for _c, p in both)) if ratios else (None, None, 0)
    out = {"way": "cpu"}
    expect = H.get("expect")
    card_s = expect(kind, name, {"mode": mode}) if expect else None
    if card and cpu and card_s:
        ratio = cpu / card
        out.update(seconds=round(card_s * ratio), slower=round(ratio, 1), runs=n)
    tn = H.get("training_now")
    if tn and tn():
        out["behind"] = True
    return out


def offer(kind, name, need, hs, cpu=False, mode="", wait=True):
    # HERESY 3020 (the review): wait False where nothing can wait in a queue (the Trainer's start): who holds the cards, and Cancel
    choices = ([cpu_choice(kind, name, mode)] if cpu else []) + ([{"way": "wait"}] if wait else [])
    return {"kind": kind, "need": need, "holders": hs, "choices": choices}


def busy_of(exc):
    return {"busy": exc.busy} if isinstance(exc, CardsBusy) and exc.busy else {}
