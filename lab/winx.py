"""HERESY 2649 (Viktor 16.11.2026: «добей этот Викноуз порт»): what the lab asks of Linux, said once for Windows too.

On Linux every function here does exactly what the lab's own lines did before (the same calls, the same numbers): the native Windows
build gets its own answers through psutil and the Windows API, nothing else changes. One place instead of forty files. macOS is POSIX
(fcntl, process groups, nice as on Linux) but has no /proc: CPU and memory come from psutil there, as on Windows.

    NT                     True on Windows
    PROC                   True where /proc/stat exists (Linux); False on Windows and macOS
    group_kwargs()         Popen's own process group (start_new_session; CREATE_NEW_PROCESS_GROUP on Windows)
    kill_group(pid, sig)   the group ended (os.killpg; the process tree by taskkill on Windows)
    nice(n)                a command's niceness prefix (["nice", "-n", n]; nothing on Windows, the priority set after start)
    fcntl                  the fcntl module on Linux; on Windows its flock alone, over msvcrt's byte lock (LOCK_SH taken as LOCK_EX)
    cpu_times()            {"cpu": (busy, total, iowait), "cpu0": …} as /proc/stat gives them
    meminfo_mb()           (used, total, cache, swap used, swap total) in MB as /proc/meminfo gives them
HERESY 2934 (the rest, after 2.1.0-rc1's Windows soak):
    TMP                    the folder of the machine's shared locks (/tmp; the system's temp folder on Windows)
    NO_NVSMI               the words for a machine without nvidia-smi (no NVIDIA card, or no driver)
    NO_CARDS · no_card(e)  HERESY 3534: nvidia-smi here and no card; whether a refusal says there is no NVIDIA card at all
    native(p) · venv_python(root, venv)   a Python environment's programs: bin/NAME, Scripts\\NAME.exe on Windows
    kill0(pid) · alive(pid)               os.kill(pid, 0) as a question on every system (on Windows signal 0 is a Ctrl+C)
    running(pid) · boot_id()              HERESY 3519: alive and no zombie · a name of this run of the machine
    kill_group_of(pid, sig) · in_group(pid, leader)   os.killpg(os.getpgid(pid)) and os.getpgid(pid) == leader; the tree on Windows
    proc_cmdline · proc_exe · proc_environ · proc_ppid (pid)   /proc/PID/… on Linux, psutil elsewhere, OSError alike
    net_ipv4(name)         HERESY 3256: /proc/sys/net/ipv4/NAME's words on Linux (the congestion controls), None elsewhere or unread
    listener_pid(port)     the process listening on a TCP port (psutil), None when it cannot be known
    lower_priority(n)      os.nice(n); below-normal or idle priority on Windows
    said(e)                an exception in words for the page, no [WinError N] nor [Errno N]
    utf8_console()         HERESY 2935: the console (Windows) and this process's stdout and stderr in UTF-8
    utf8_env(env)          HERESY 2998: every Python started from here in UTF-8 mode on Windows (PYTHONUTF8=1, PYTHONIOENCODING=utf-8)
HERESY 2989 (the programs the Windows package brings, launcher/win_tools.py):
    runtime_dirs(root) · runtime_path(root)   runtime/<name> of each, put first on PATH once on Windows (nothing elsewhere)
    no_program(name) · need(*names)           the plain words for a program that is not here and where it comes from; ProgramMissing
HERESY 3469 (the audit of 17.12.2026):
    end_proc(p, readers)   a Popen ended on every path: killed when it still runs (a throw while its lines were read), waited, its pipes closed
"""
import os
import re
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path, PurePath

NT = os.name == "nt"
PROC = os.path.isfile("/proc/stat")

if NT:
    import msvcrt

    class _Flock:
        """fcntl.flock over msvcrt.locking on the file's first byte: blocking waits (as flock does), LOCK_NB raises BlockingIOError."""
        LOCK_SH, LOCK_EX, LOCK_NB, LOCK_UN = 1, 2, 4, 8

        @staticmethod
        def flock(f, op):
            fd = f if isinstance(f, int) else f.fileno()
            pos = os.lseek(fd, 0, os.SEEK_CUR)
            os.lseek(fd, 0, os.SEEK_SET)
            try:
                if op & 8:
                    try:
                        msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
                    except OSError:
                        pass                          # not held: flock lets go of nothing quietly too
                    return
                while True:
                    try:
                        msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
                        return
                    except OSError as e:
                        if op & 4:
                            raise BlockingIOError(e.errno, "the lock is held") from e
                        time.sleep(0.1)
            finally:
                os.lseek(fd, pos, os.SEEK_SET)

    fcntl = _Flock()
else:
    import fcntl  # noqa: F401  (the lab's own: «from winx import fcntl»)


def group_kwargs():
    """Popen's keywords for a process group of its own, so a Stop ends the tool and what it started."""
    if NT:
        return {"creationflags": getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x200)}
    return {"start_new_session": True}


def kill_group(pid, sig=signal.SIGTERM):
    """The process group (the tree on Windows) ended; OSError as os.killpg raises it, for the callers' own except."""
    if not NT:
        os.killpg(pid, sig)
        return
    r = subprocess.run(["taskkill", "/PID", str(int(pid)), "/T"] + (["/F"] if sig != signal.SIGINT else []),
                       capture_output=True, text=True, timeout=30, encoding="oem", errors="replace")
    # HERESY 2935: taskkill speaks the console's code page (866 on a Russian Windows); read as UTF-8 under PYTHONUTF8 its «УСПЕШНО» was a
    # UnicodeDecodeError, which no caller's except takes
    if r.returncode not in (0, 128):          # 128: there was no such process
        raise ProcessLookupError(r.stderr.strip() or r.stdout.strip() or f"taskkill {pid}: {r.returncode}")


def tree_of(pid):
    """HERESY 3573: the processes under pid (its children, theirs, …), the nearest first, on Linux and macOS; [] on Windows (taskkill /T walks them itself)."""
    if NT:
        return []
    kids = {}
    try:
        if PROC:
            rows = [(d, _stat(d)[1:2]) for d in os.listdir("/proc") if d.isdigit()]
            rows = [(a, b[0]) for a, b in rows if b]
        else:
            rows = [ln.split()[:2] for ln in subprocess.run(["ps", "-A", "-o", "pid=,ppid="], capture_output=True, text=True, timeout=10,
                                                            encoding="utf-8", errors="replace").stdout.splitlines()]
        for a, b in rows:
            kids.setdefault(int(b), []).append(int(a))
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError):
        return []
    out, line = [], [int(pid)]
    while line:
        line = [k for p in line for k in kids.get(p, []) if k not in out]
        out += line
    return out


def end_tree(pid, sig=signal.SIGTERM):
    """HERESY 3573: a process ended with all it started, whether it leads a group of its own or runs in ours (kill_group would end the lab then). The
    pids under it, for kill_left. OSError when it has gone already."""
    pid = int(pid)
    if NT:
        kill_group(pid, sig)
        return []
    under = tree_of(pid)
    if os.getpgid(pid) == pid:
        os.killpg(pid, sig)
    else:
        os.kill(pid, sig)
    for k in under:
        try:
            os.kill(k, sig)
        except OSError:
            pass
    return [(k, _born(k)) for k in under]


def _stat(pid):
    """/proc/PID/stat after the name: [state, parent, …, its start]; [] when it is gone, and on macOS."""
    try:
        return Path(f"/proc/{pid}/stat").read_text(encoding="utf-8", errors="replace").rsplit(")", 1)[-1].split()
    except OSError:
        return []


def _born(pid):
    return (_stat(pid) + [""] * 20)[19]


def kill_left(tree):
    """What end_tree told to end and is still there after a while, killed: the same process, not another that took its number."""
    for k, born in tree or []:
        if born and _born(k) == born:
            try:
                os.kill(k, getattr(signal, "SIGKILL", signal.SIGTERM))
            except OSError:
                pass


def nice(n):
    """The prefix that runs a command at niceness n: nice on Linux, nothing on Windows (below-normal set by the caller if it wants)."""
    return [] if NT else ["nice", "-n", str(int(n))]


def cpu_times():
    """{"cpu": (busy, total, iowait), "cpu0": …}: from /proc/stat on Linux; psutil's times on Windows and macOS (no iowait there: 0)."""
    if PROC:
        out = {}
        with open("/proc/stat", encoding="utf-8") as f:
            for line in f:
                if not line.startswith("cpu"):
                    break
                parts = line.split()
                v = [int(x) for x in parts[1:9]] + [0] * max(0, 8 - len(parts[1:9]))
                total = sum(v)
                idle, iowait = v[3], v[4]
                out[parts[0]] = (total - idle - iowait, total, iowait)
        return out
    import psutil
    out = {}

    def one(t):
        total = sum(t)
        return (total - t.idle, total, 0)
    out["cpu"] = one(psutil.cpu_times())
    for i, t in enumerate(psutil.cpu_times(percpu=True)):
        out[f"cpu{i}"] = one(t)
    return out


def meminfo_mb():
    """(used, total, cache, swap used, swap total) in MB: /proc/meminfo on Linux, psutil on Windows and macOS (no page cache there: 0)."""
    if PROC:
        m = {}
        with open("/proc/meminfo", encoding="utf-8") as f:
            for line in f:
                k, _, rest = line.partition(":")
                try:
                    m[k] = int(rest.split()[0]) // 1024
                except (ValueError, IndexError):
                    pass
        total = m.get("MemTotal", 0)
        avail = m.get("MemAvailable", m.get("MemFree", 0))
        cache = m.get("Cached", 0) + m.get("Buffers", 0) + m.get("SReclaimable", 0)
        return total - avail, total, cache, m.get("SwapTotal", 0) - m.get("SwapFree", 0), m.get("SwapTotal", 0)
    import psutil
    vm, sw = psutil.virtual_memory(), psutil.swap_memory()
    mb = 1024 * 1024
    return (vm.total - vm.available) // mb, vm.total // mb, 0, sw.used // mb, sw.total // mb


# ── HERESY 2934 (the agent's Windows item after 2.1.0-rc1, Viktor's law of 21.11.2026: «если мы начали фиксить баг или недоработку, которая
#    глобальна в Студии, мы должны дофиксить её полностью»): the rest of what the lab asked of Linux alone, said once here for Windows and macOS.
#    On Linux each answers exactly as the lab's own lines did (the same calls); Windows and macOS get theirs through psutil and the Windows API.

TMP = tempfile.gettempdir() if NT else "/tmp"          # the machine's one folder for locks every instance shares (/tmp on Linux and macOS, as before)
NO_NVSMI = "no nvidia-smi here: no NVIDIA card, or its driver is not installed"
NO_CARDS = "nvidia-smi lists no NVIDIA card here"      # HERESY 3534: the driver's tool is here and the card is not (taken out, switched off)


def smi_rows(fields, extra=(), what="--query-gpu", timeout=20):
    """HERESY 3574 (the audit of 28.12.2026, A-52): nvidia-smi asked for these comma-separated fields: its rows, a list of stripped strings each. A driver that
    does not answer («Failed to initialize NVML…», said on stdout with an exit code nobody read) was taken for a row of a card: «not enough values to
    unpack (expected 4, got 1)» on the page, a biggest card of 0 MB kept for good. Now it is a RuntimeError with nvidia-smi's own words; NO_NVSMI and
    NO_CARDS where that is the answer. Rows beside a warning, or beside a card that fell off the bus, are still the rows."""
    try:
        q = subprocess.run(["nvidia-smi", *extra, f"{what}={fields}", "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=timeout, encoding="utf-8", errors="replace")
    except FileNotFoundError:
        raise RuntimeError(NO_NVSMI)
    except (OSError, subprocess.SubprocessError) as e:
        raise RuntimeError(f"nvidia-smi did not answer: {said(e)}")
    code, out, err = getattr(q, "returncode", 0), q.stdout or "", getattr(q, "stderr", "") or ""
    if "no devices were found" in (out + err).lower():
        raise RuntimeError(NO_CARDS)
    n = fields.count(",") + 1
    rows = [[c.strip() for c in line.split(",")] for line in out.splitlines() if line.strip()]
    rows = [r for r in rows if len(r) == n and (n > 1 or re.fullmatch(r"[\d.]+|\[?N/A\]?", r[0]))]
    if not rows and (code or out.strip() or what == "--query-gpu"):
        words = next((x.strip() for x in (err + "\n" + out).splitlines() if x.strip()), "")
        raise RuntimeError("nvidia-smi did not answer: " + (words[:200] or "no cards listed"))
    return rows


def no_card(e):
    """HERESY 3534: whether E (a refusal of the cards' guard, or its words) says this computer has no NVIDIA card at all: then no waiting brings one
    and nothing is busy; cards that are there and could not be read are not this."""
    return str(e) in (NO_NVSMI, NO_CARDS)
_VENV_DIR = re.compile(r"^\.?v?env([-_.].*)?$", re.I)   # .venv, .venv-art, .venv-read, venv, .env


def replace(src, dst, tries=20):
    """HERESY 3456 (the audit of 16.12.2026): os.replace, and on Windows tried again for about two seconds while another thread or an antivirus
    holds the file open for a read (WinError 5 or 32): a catalog poll that overlapped a rating or a note failed the user's change with a 500 and
    left the .part behind. Elsewhere one try, as before."""
    for k in range(tries if os.name == "nt" else 1):
        try:
            return os.replace(src, dst)
        except PermissionError:
            if os.name != "nt" or k == tries - 1:
                raise
            time.sleep(0.05 + 0.05 * k / 4)


def replace_dir(src, dst, tries=20):
    """HERESY 3462 (the audit of 17.12.2026): a folder made whole (src) put in the place of dst. The old one is moved aside first and deleted
    last: «rmtree(dst, ignore_errors=True); src.rename(dst)» left a file Windows held open (a stem the page plays, an antivirus scan) and
    the rename then failed with WinError 5, 32 or 183, the old folder half gone. On Windows each move is tried again for about two seconds;
    when the new one cannot go in, the old one comes back."""
    src, dst = Path(src), Path(dst)

    def move(a, b):
        for k in range(tries if NT else 1):
            try:
                return os.replace(a, b)
            except PermissionError:
                if not NT or k == tries - 1:
                    raise
                time.sleep(0.05 + 0.05 * k / 4)

    old = None
    if dst.exists():
        old = dst.with_name(f".{dst.name}.old-{os.getpid()}-{int(time.time() * 1000)}")
        move(dst, old)
    try:
        move(src, dst)
    except BaseException:
        if old is not None and not dst.exists():
            try:
                os.replace(old, dst)
            except OSError:
                pass
        raise
    if old is not None:
        shutil.rmtree(old, ignore_errors=True)


def native(p):
    """A program in a Python environment written the Linux way (ENV/bin/NAME, as the code and the manifests say it) as this machine keeps it:
    ENV\\Scripts\\NAME.exe on Windows (python, pip, hf, audio-separator), unchanged elsewhere and for any other path. A str comes back a str,
    a Path a Path."""
    if not NT:
        return p
    s = str(p)
    m = re.match(r"^(.*?)([^\\/]+)([\\/])bin[\\/]([^\\/]+)$", s)
    if not m or not _VENV_DIR.match(m.group(2)):
        return p
    name = m.group(4)
    name = "python.exe" if re.fullmatch(r"python(3(\.\d+)?)?", name) else name if "." in name else name + ".exe"
    out = m.group(1) + m.group(2) + m.group(3) + "Scripts" + m.group(3) + name
    return type(p)(out) if isinstance(p, PurePath) else out


def venv_python(root, venv=".venv"):
    """The Python of the Studio's environment venv (.venv, .venv-art, .venv-read): bin/python on Linux and macOS, Scripts\\python.exe on Windows."""
    return native(Path(root) / venv / "bin" / "python")


def kill0(pid):
    """os.kill(pid, 0), the question «does pid run?», on every system: it returns when pid runs, raises ProcessLookupError when it does not
    and PermissionError when it runs as another user, as os.kill does on Linux and macOS (where it is os.kill itself). On Windows os.kill(pid, 0)
    is no question at all: signal 0 is CTRL_C_EVENT there, a Ctrl+C sent to a console's process group, so psutil is asked."""
    if not NT:
        os.kill(int(pid), 0)
        return
    pid = int(pid)
    import psutil
    if pid <= 0 or not psutil.pid_exists(pid):
        raise ProcessLookupError(3, f"no process {pid}")


def end_proc(p, readers=False):
    """HERESY 3469: the end of a Popen whose lines were read, put in a finally: when it still runs (the reading threw, or stopped early) it is
    killed; it is waited for (no zombie) and its pipes are closed (no file descriptor left to the collector, nor a handle on Windows). After the
    normal path's own p.wait() nothing is killed. readers: its stdout and stderr are closed by the threads that read them, at their end; only its
    stdin here. Returns its exit status; None for None."""
    if p is None:
        return None
    try:
        poll = getattr(p, "poll", None)                # a stand-in of a test may have wait() alone
        if poll is not None and poll() is None:
            p.kill()
        rc = p.wait()
    finally:
        for name in ("stdin",) if readers else ("stdin", "stdout", "stderr"):
            f = getattr(p, name, None)
            if f is not None and hasattr(f, "close"):
                try:
                    f.close()
                except (OSError, ValueError):
                    pass
    return rc


def alive(pid):
    """True while pid runs (another user's too); False when it has ended, or pid names no process."""
    try:
        kill0(pid)
        return True
    except PermissionError:
        return True
    except (OSError, ValueError, TypeError, OverflowError, ImportError):
        return False


def running(pid):
    """HERESY 3519: alive(pid), and no zombie: a process that ended and that nobody has waited for yet runs no more (told apart on Linux alone)"""
    if not alive(pid):
        return False
    try:
        return Path(f"/proc/{int(pid)}/stat").read_text(encoding="utf-8").rpartition(")")[2].split()[0] != "Z"
    except (OSError, ValueError, IndexError):
        return not PROC


def boot_id(kept=[]):  # noqa: B006   asked of macOS once a process
    """HERESY 3519: a name of this run of the machine: Linux's own; elsewhere the minute it began, which a corrected clock moves by a little. macOS is asked
    itself: Python's monotonic clock stands there while the machine sleeps, and each night's sleep would read as a new start"""
    try:
        return Path("/proc/sys/kernel/random/boot_id").read_text(encoding="ascii").strip()
    except OSError:
        pass
    if sys.platform == "darwin":
        if kept:
            return kept[0]
        try:
            said = subprocess.run(["/usr/sbin/sysctl", "-n", "kern.boottime"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=5).stdout
            kept.append(str(round(int(re.search(r"sec = (\d+)", said).group(1)) / 60)))
            return kept[0]
        except (OSError, subprocess.SubprocessError, AttributeError):
            pass
    return str(round((time.time() - time.monotonic()) / 60))


def kill_group_of(pid, sig=signal.SIGTERM):
    """The process group pid belongs to ended: os.killpg(os.getpgid(pid), sig) on Linux and macOS, as the lab did; on Windows the process tree
    under pid (taskkill /T, as kill_group). OSError as either raises it."""
    if not NT:
        os.killpg(os.getpgid(int(pid)), sig)
        return
    kill_group(pid, sig)


def in_group(pid, leader):
    """pid is leader or of its group: os.getpgid on Linux and macOS (OSError when pid has ended, for the caller's except); on Windows, leader
    or a process under it (the tree kill_group ends), False when either has ended."""
    pid, leader = int(pid), int(leader)
    if pid == leader:
        return True
    if not NT:
        return os.getpgid(pid) == leader
    try:
        import psutil
        return any(p.pid == leader for p in psutil.Process(pid).parents())
    except Exception:  # noqa: BLE001   psutil's NoSuchProcess and AccessDenied, or no psutil: not of the group
        return False


def _ps(pid, what):
    """what(psutil.Process(pid)), psutil's refusals as the OSErrors /proc raises: gone ProcessLookupError, another user's PermissionError."""
    import psutil
    try:
        return what(psutil.Process(int(pid)))
    except psutil.NoSuchProcess as e:
        raise ProcessLookupError(3, f"no process {pid}") from e
    except psutil.AccessDenied as e:
        raise PermissionError(13, f"process {pid} is not this user's to read") from e
    except psutil.Error as e:
        raise OSError(str(e)) from e


def proc_cmdline(pid):
    """pid's command line, its words (none empty): /proc/PID/cmdline on Linux, psutil elsewhere; OSError when it has ended or is not ours to read."""
    if PROC:
        with open(f"/proc/{int(pid)}/cmdline", "rb") as f:
            return [w.decode("utf-8", "replace") for w in f.read().split(b"\0") if w]
    return [w for w in _ps(pid, lambda p: p.cmdline()) if w]


def proc_exe(pid):
    """The program pid runs, its real path: /proc/PID/exe's on Linux (os.path.realpath, as the lab read it), psutil's elsewhere (OSError there
    when it has ended or is not ours to read)."""
    if PROC:
        return os.path.realpath(f"/proc/{int(pid)}/exe")
    return os.path.realpath(_ps(pid, lambda p: p.exe()) or "")


def proc_environ(pid):
    """pid's environment {name: value}: /proc/PID/environ on Linux, psutil elsewhere; OSError when it has ended or is not ours to read."""
    if PROC:
        with open(f"/proc/{int(pid)}/environ", "rb") as f:
            return {k.decode("utf-8", "replace"): v.decode("utf-8", "replace") for k, v in
                    (e.split(b"=", 1) for e in f.read().split(b"\0") if b"=" in e)}
    return dict(_ps(pid, lambda p: p.environ()))


def proc_ppid(pid):
    """pid's parent: /proc/PID/stat on Linux, psutil elsewhere; OSError when it has ended, ValueError when the stat does not read."""
    if PROC:
        with open(f"/proc/{int(pid)}/stat", encoding="utf-8", errors="replace") as f:
            return int(f.read().rsplit(")", 1)[1].split()[1])
    return int(_ps(pid, lambda p: p.ppid()))


def proc_unit(pid):
    """HERESY 3020: the systemd unit pid runs in (its last «….service» in /proc/PID/cgroup: "ruach-train-…", "ruach-studio", "heresy-lab"), "" when there
    is none to read (Windows and macOS have no cgroups: the caller names the process instead)."""
    if not PROC:
        return ""
    try:
        with open(f"/proc/{int(pid)}/cgroup", encoding="utf-8", errors="replace") as f:
            text = f.read()
    except (OSError, ValueError):
        return ""
    units = re.findall(r"([^/\s]+)\.service", text)
    return units[-1] if units else ""


def net_ipv4(name):
    """HERESY 3256: the words of /proc/sys/net/ipv4/NAME (tcp_available_congestion_control: "reno cubic htcp"), None where there is no /proc
    (Windows, macOS) or it cannot be read."""
    if not PROC:
        return None
    try:
        return Path("/proc/sys/net/ipv4/" + name).read_text(encoding="ascii").split()
    except (OSError, ValueError):
        return None


def listener_pid(port):
    """The process listening on TCP port, by psutil's sockets; None when none does, or the system will not say (no psutil, or macOS keeping
    another process's sockets from this user)."""
    try:
        import psutil
        for c in psutil.net_connections(kind="tcp"):
            if c.status == psutil.CONN_LISTEN and c.laddr and c.laddr.port == int(port) and c.pid:
                return int(c.pid)
    except Exception:  # noqa: BLE001   ImportError, psutil.AccessDenied, OSError: not known, never «nobody»
        return None
    return None


def lower_priority(n):
    """This process behind the others: os.nice(n) on Linux and macOS (an OSError for its caller, as before); on Windows, which has no os.nice,
    its priority class below normal (n under 15) or idle (15 and more) through psutil; nothing where neither can be had."""
    if hasattr(os, "nice"):
        os.nice(int(n))
        return
    try:
        import psutil
        psutil.Process().nice(psutil.IDLE_PRIORITY_CLASS if int(n) >= 15 else psutil.BELOW_NORMAL_PRIORITY_CLASS)
    except Exception:  # noqa: BLE001   no psutil, or a refusal: the job runs at the normal priority, as it would have
        pass


def said(e):
    """An exception in words for the page (the Windows soak's sweep found «[WinError 2] The system cannot find the file specified» and «[Errno 2]
    No such file or directory: 'C:\\…\\train.log'» in the lab's answers): an error the system raised (an OSError with its code) loses the code,
    a file or program not there is «no NAME here», any other its own words and the file's name; a refused connection is said by its reason;
    the lab's own exceptions as they were, any bracketed system code taken out."""
    import urllib.error
    if isinstance(e, urllib.error.URLError) and isinstance(getattr(e, "reason", None), OSError):
        return said(e.reason)
    if isinstance(e, socket.gaierror):                   # HERESY 3574: «<urlopen error [Errno -3] Temporary failure in name resolution>» without a network
        return "the address could not be found: is this computer on the internet?"
    if isinstance(e, urllib.error.URLError) and not isinstance(e, urllib.error.HTTPError):
        return str(e.reason)
    if isinstance(e, OSError) and (e.errno is not None or getattr(e, "winerror", None)):
        name = re.split(r"[\\/]", str(e.filename).rstrip("\\/"))[-1] if e.filename else ""   # either slash, whatever system wrote it
        if isinstance(e, FileNotFoundError):
            return f"no {name} here" if name else "a file or program it needs is not here"
        words = (e.strerror or "").strip() or type(e).__name__
        return f"{words}: {name}" if name else words
    return re.sub(r"\[(?:WinError|Errno) -?\d+\] ?", "", str(e))


def utf8_env(env=None, nt=NT):
    """HERESY 2998 (Viktor 25.11.2026: «Эра KOI-866 и cp1251 канула в лета. Веди всё в Виндоуз сборке легитимным UTF-8»): on Windows every
    Python this process starts (a job, a worker, an install step) runs in UTF-8 mode, its files, pipes and output in UTF-8 and never in the
    system's code page, whoever started this one (the launcher sets both for the lab and the engine; a lab started by hand gets them here).
    env is os.environ unless given; on Linux and macOS it is left as it is."""
    env = os.environ if env is None else env
    if nt:
        env["PYTHONUTF8"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
    return env


def utf8_console():
    """HERESY 2935 (a tester's Windows console showed Cyrillic as gibberish, code page 866): this process's text in UTF-8 wherever it goes.
    On Windows its console, when it has one, is switched to UTF-8 (SetConsoleOutputCP and SetConsoleCP 65001), so what a program started in it
    prints in UTF-8 (yue-server, ffmpeg) reads right there; its own stdout and stderr, when they go to a pipe or a file in the system's code
    page (cp1251, with no PYTHONUTF8), are made UTF-8 with what cannot be said replaced: never a UnicodeEncodeError on «» or ──. On Linux and
    macOS the streams are UTF-8 already and nothing changes."""
    utf8_env()                                           # HERESY 2998: and every child Python in UTF-8 mode
    if NT:
        try:
            import ctypes
            k32 = ctypes.windll.kernel32
            k32.SetConsoleOutputCP(65001)                # no console (the launcher's hidden services): refused, and nothing is lost
            k32.SetConsoleCP(65001)
        except (OSError, AttributeError):
            pass
    for s in (sys.stdout, sys.stderr):
        try:
            if s is not None and (getattr(s, "encoding", "") or "").lower().replace("-", "").replace("_", "") != "utf8":
                s.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError, OSError):
            pass


# ── HERESY 2989 (Viktor 25.11.2026: «В Windows сборку включи самый стабильный ffmpeg.exe, чтобы не иметь лишней зависимости. И другие тулзы
#    так же»): the programs the Windows package brings beside the Studio (launcher/win_tools.py: runtime/ffmpeg, runtime/fluidsynth), found the
#    way Linux finds its own, by name on PATH; and a program that is not here said in words with where it comes from, never as «[WinError 2]»
#    (on Windows a program that does not start leaves no name in the error, and the room said «a file or program it needs is not here»).

def runtime_dirs(root, nt=NT, mac=sys.platform == "darwin"):
    """runtime/<name> of every program the package brings, by name: on Windows each holds its .exe, on macOS (HERESY 3536, launcher/mac_tools.py)
    a program of the folder's own name; none on Linux."""
    if not (nt or mac):
        return []
    try:
        return [str(d) for d in sorted(Path(root, "runtime").iterdir())
                if d.is_dir() and not d.name.endswith(".part") and (any(f.suffix.lower() == ".exe" for f in d.iterdir()) if nt else os.access(d / d.name, os.X_OK))]
    except OSError:
        return []


def runtime_path(root, env=None, nt=NT, mac=sys.platform == "darwin"):
    """runtime_dirs(root) first on ENV's PATH (os.environ: this process and everything it starts), each once; an older mention of one
    further down taken out, so the package's ffmpeg comes before any other on the machine. The folders put first; [] when nothing changed."""
    env = os.environ if env is None else env
    dirs = runtime_dirs(root, nt, mac)
    if not dirs:
        return []
    import ntpath
    sep, norm = (";", lambda p: ntpath.normcase(p.rstrip("\\/"))) if nt else (os.pathsep, lambda p: p.rstrip("/"))
    key = next((k for k in env if k.upper() == "PATH"), "PATH")   # a plain dict may say «Path», as Windows writes it
    old = [p for p in str(env.get(key, "")).split(sep) if p]
    mine = {norm(d) for d in dirs}
    new = dirs + [p for p in old if norm(p) not in mine]
    if new == old:
        return []
    env[key] = sep.join(new)
    return dirs


class ProgramMissing(FileNotFoundError):
    """A program the Studio runs is not on this machine; its words say which and where it comes from (said() gives them as they are)."""


_PROGRAM_PACKAGE = {"ffprobe": "ffmpeg", "fluidsynth": "fluidsynth"}


def no_program(name, nt=NT, mac=sys.platform == "darwin"):
    """The words for NAME (ffmpeg, ffprobe, fluidsynth) not being here: on Windows the package brings it and Engine → Models fetches it
    into an install made without it; on macOS the package brings ffmpeg (HERESY 3536), else Homebrew; on Linux it is the system's."""
    if nt:
        return (f"{name} is not in this Studio: the Windows package brings it in runtime\\, and Engine → Models and LoRAs → "
                f"«Windows programs» fetches it into an install that has none (about 0.2 GB)")
    if mac:
        return (f"{name} is not on this Mac: the Mac package brings ffmpeg in runtime/, and this folder has none; "
                f"Homebrew has it too (brew install {_PROGRAM_PACKAGE.get(name, name)})")
    return f"{name} is not on this machine: the Studio runs the system's (on Ubuntu: sudo apt install {_PROGRAM_PACKAGE.get(name, name)})"


def need(*names, nt=NT):
    """ProgramMissing with no_program's words for the first of NAMES not found on PATH; nothing when all are here."""
    import shutil
    for n in names:
        if not shutil.which(n):
            raise ProgramMissing(no_program(n, nt))


# HERESY 2992 (Viktor 25.11.2026: «По всем моделям и по не ASCII путям с пробелами всё зафикси в Windows порте»): the native programs the
#    Windows package builds beside the engine (windows.yml's natives job): llama-server and llama-mtmd-cli (llama.cpp), audiocpp_server
#    (audio.cpp, the Narrator's Drama 3) and ruach-muscriptor (sound to MIDI), in engine\cuda (CUDA 12.8) and engine\cpu (AVX2) as the engine
#    is, ruach-muscriptor in engine\cpu alone (the processor's, as on Linux). A CUDA build loads the NVIDIA driver's nvcuda.dll, so where no
#    card answers only engine\cpu runs.

_CARD = []


def nvidia_card():
    """Whether nvidia-smi (on PATH, or in System32 on Windows) lists a card, asked once. False when it cannot be asked: the processor's build
    is then taken, which runs on any machine (a choice of build, not a word about the machine)."""
    if not _CARD:
        import shutil
        s = shutil.which("nvidia-smi")
        if not s and NT:
            c = Path(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "nvidia-smi.exe")
            s = str(c) if c.is_file() else None
        ok = False
        if s:
            try:
                r = subprocess.run([s, "-L"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20)
                ok = r.returncode == 0 and "GPU " in r.stdout
            except (OSError, subprocess.SubprocessError):
                ok = False
        _CARD.append(ok)
    return _CARD[0]


def native_exe(root, name, kinds=None, nt=None, env=None):
    """NAME.exe as the Windows package brings it: the first of engine\\<kind> for KINDS; by default engine\\cuda then engine\\cpu where a card
    answers and engine\\cpu alone where none does, or the one YUE2_ENGINE names (cpu, cuda), as launcher/start.py picks the engine. None on
    Linux and macOS, and when it is in none of them."""
    if not (NT if nt is None else nt):
        return None
    if kinds is None:
        want = str((os.environ if env is None else env).get("YUE2_ENGINE", "")).strip().lower()
        kinds = (want,) if want in ("cpu", "cuda") else ("cuda", "cpu") if nvidia_card() else ("cpu",)
    for k in kinds:
        p = Path(root, "engine", k, name + ".exe")
        if p.is_file():
            return p
    return None


def no_native(name, what):
    """The words for the Windows package's NAME.exe (WHAT: whose it is) not being in this Studio."""
    return (f"{name}.exe ({what}) is not in this Studio's engine\\cuda or engine\\cpu: the Windows package brings it beside the engine, "
            "and a package made without it (an earlier one, or one whose build of it failed) does not carry it")
