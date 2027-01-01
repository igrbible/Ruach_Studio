"""HERESY 2019 (the audit of 02.11.2026, C4): the lab's table of jobs, which remembers a failed job taken out of it.

A job that ends well leaves the table, and a failed one leaves it too once someone has read it (a page asking with cached=1 pops it: «report once,
then allow a new try»). A chain waiting on that job saw it gone and took its step for done. The table now keeps, for an hour, each failed job
that was popped, so the chain asks failed_since(key, t0) before it calls a vanished job a success.

    jobs = Jobs()                      # a dict; pop() of a failed job is remembered
    jobs.failed_since(key, t0)         # its error when a failed job of that key was popped at or after t0, else None
    jobs.ended_since(key, t0)          # HERESY 3019: (status, error) of a failed or stopped («cancelled») one, else None
    jobs.ended_after(t0)               # HERESY 3019 (the review): [(key, status, error, started)] of every one popped at or after t0
    jobs.ended(key)                    # HERESY 3573 (its reader's review): the whole record of the last failed or stopped one of that key, for a day, until
                                       # a new job of the key is put in: a page that looks late, or second, hears how it ended and starts nothing

HERESY 3573 (the same review: a Stop said «Stopped» over work done inside the lab's own thread, which went on to its end and kept its result): whom a thread
works for (MINE.jobs, set by lab._spawn), and the two questions every such work asks, in any module, with nothing to pass along:

    still()                            # between two pieces of the work: raises Stopped when a hand stopped the job; outside a job, nothing
    lands()                            # once, right before the result is put in its place: Stopped, or from here on it is made and no Stop counts"""
import threading
import time

KEEP = 3600
KEEP_ENDED, KEEP_ENDED_N = 86400, 2000                # a sleeping laptop's page looks again in the morning
STOPPED = "stopped by hand"                           # a running job's end by its Stop; never a failure
MINE = threading.local()                              # .jobs: the jobs this thread works for, those that asked for them before them
GATE = threading.Lock()                               # a Stop and a landing never both win


class Stopped(RuntimeError):
    """The job this thread works for was stopped by hand."""


def gone(job):
    """A job stopped or taken off the queue: nothing more is started for it."""
    return bool(job) and bool(job.get("cancel") or job.get("stop"))


def still():
    if any(gone(j) for j in getattr(MINE, "jobs", ())):
        raise Stopped(STOPPED)


def lands():
    mine = getattr(MINE, "jobs", ())
    with GATE:
        still()
        if mine:
            mine[-1]["landed"] = True


def stop(job, *marks):
    """The job marked stopped; False when its result was already on its way into its place: then it has ended, and is not stopped."""
    with GATE:
        if job.get("landed"):
            return False
        for m in marks or ("cancel",):
            job[m] = True
    return True


class Jobs(dict):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self._failed, self._ended, self._lock = {}, {}, threading.Lock()

    def __setitem__(self, key, job):
        super().__setitem__(key, job)
        with self._lock:                               # HERESY 3573: a new press: how the one before ended is no longer the answer
            self._ended.pop(key, None)

    def pop(self, key, *default):
        v = super().pop(key, *default)
        if isinstance(v, dict) and v.get("status") in ("failed", "cancelled"):   # HERESY 3019: a stopped one too, for the activity
            now = time.time()
            with self._lock:
                self._failed[key] = (now, str(v.get("error") or v.get("status")), v.get("status"), v.get("started"))
                self._ended.pop(key, None)
                self._ended[key] = (now, dict(v))
                for k in [k for k, (t, _r) in self._ended.items() if now - t > KEEP_ENDED] + list(self._ended)[:-KEEP_ENDED_N]:
                    self._ended.pop(k, None)
                for k in [k for k, (t, *_rest) in self._failed.items() if now - t > KEEP]:
                    del self._failed[k]
        return v

    def failed_since(self, key, t0):
        with self._lock:
            f = self._failed.get(key)
        return f[1] if f and f[0] >= t0 and f[2] == "failed" else None

    def ended_since(self, key, t0):
        """HERESY 3019: (status, error) of a failed or stopped job of that key popped at or after t0, else None."""
        with self._lock:
            f = self._failed.get(key)
        return (f[2], f[1]) if f and f[0] >= t0 else None

    def ended_after(self, t0):
        """HERESY 3019 (the review: a job refused in its first second was popped before any look saw it): [(key, status, error, started)] of every
        failed or stopped job popped at or after t0."""
        with self._lock:
            return [(k, f[2], f[1], f[3]) for k, f in self._failed.items() if f[0] >= t0]

    def ended(self, key):
        """HERESY 3573: the record of the last failed or stopped job of that key taken out of the table, as it was; None when a new one was put in since, or a day went by."""
        with self._lock:
            e = self._ended.get(key)
        return dict(e[1]) if e and time.time() - e[0] < KEEP_ENDED else None

    def stopped(self, name):
        """HERESY 3573: [(key, record)] of the jobs a hand stopped, by the second part of their key (the take's name)."""
        with self._lock:
            return [(k, dict(r)) for k, (t, r) in self._ended.items() if gone(r) and k.split(":")[1:2] == [name] and time.time() - t < KEEP_ENDED]
