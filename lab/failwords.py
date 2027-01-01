"""HERESY 3573 (the audit of 28.12.2026, A-90): the cause of a failure, in words. A tool that failed was said by the last line of what it wrote to stderr,
in 42 places of the lab, and the last line is often no cause at all: a stopped split was said as «stems failed: 8%|▊ | 1/13», another job as a Python
warning, ffmpeg as «Conversion failed!». Every place asks here now (lab/test_failwords_3573.py keeps it so).

    cause(err, none="no output", code=None)   what the tool died of: the error Python raised at the end of its traceback, without the class where the
                                              words stand by themselves; else its last line that says something: never a progress bar, a warning, a frame of a
                                              traceback or ffmpeg's closing words. Nothing said: what its exit code tells (ended by the system, crashed), else `none`"""
import re

SAID_MAX = 300
_ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
# a bar of tqdm («8%|▊ | 1/13 [00:03<…]», «Loading: 3it [00:01, 2.1it/s]»), ffmpeg's running line, a bare percent
_BAR = re.compile(r"\d+%\s*\|.*\||\d+(?:\.\d+)?\s*(?:it|B|s)/(?:s|it)\b.*\]|\[\d+:\d\d<|\bit \[\d+:\d\d|^(?:frame|size)=.*\btime=|^\s*\d+(?:\.\d+)?\s?%\s*$|[\u2588\u258f\u258e\u258d\u258c\u258b\u258a\u2589]")
_DRAWN = re.compile(r"[^\r\n|]*\d+%\s*\|[^|\r\n]*\|\s*[\d.?]+[kMGT]?/[\d.?]+[kMGT]?(?:\s*\[[^\]\r\n]*\])?")   # a bar left standing at a line's start, the error written after it
_WARN = re.compile(r"^\S.*:\d+: \w*Warning\b|^\w*Warning: |^\[?(?:W|WARN|WARNING)\b[\]:]|^warnings\.warn\(", re.I)
_LOG = re.compile(r"^(?:\S+ \S+ )?\[?(?:INFO|DEBUG)\b[\]:]|^(?:To suppress this|Please note that|Consider using|You are using the default)\b", re.I)
_TRACE = re.compile(r"^Traceback \(most recent call last\):|^(?:During handling of the above|The above exception was the direct)|^\s*File \".*\", line \d+")
_RAISED = re.compile(r"^((?:[A-Za-z_]\w*\.)*[A-Za-z_]\w*(?:Error|Exception|Exit|Interrupt|Refused|Missing|Stop|Expired|Failure))(?:: ?(.*))?$")
# HERESY 3602: a process that fell by itself: faulthandler's first line says what it was, all after it is addresses and frames
_FELL = re.compile(r"^(?:Windows fatal exception|Fatal Python error): (.+)$")
_CLOSING = re.compile(r"^(?:Conversion failed!|Exiting normally.*|Error while (?:filtering|processing).*finishing.*|Aborted\.?|Terminated)$", re.I)
# the classes whose words are written for people, here and in the libraries: the class itself adds nothing
_PLAIN = {"RuntimeError", "ValueError", "SystemExit", "Exception", "AssertionError", "FileNotFoundError", "OSError", "ModuleNotFoundError", "ImportError", "TypeError",
          "ProgramMissing", "TimeoutError", "ConnectionError", "PermissionError", "Refused", "LibsndfileError", "MidiError", "AbcError"}


def _meaning(rc):
    """What an exit code alone tells, "" for a common one."""
    try:
        rc = int(rc)
    except (TypeError, ValueError):
        return ""
    if rc in (-9, 137):
        return "the system ended it (most often the memory ran out)"
    if rc in (-15, -2, 143, 130):
        return "it was stopped"
    if rc in (-11, -6, -4, -7, -8, 139, 134, 3221225477, -1073741819, 3221226505, -1073740791):
        return f"it crashed (code {rc})"
    return f"it ended with code {rc} and said nothing" if rc else ""


def _cut(s):
    s = " ".join(str(s).split())
    return s if len(s) <= SAID_MAX else s[:SAID_MAX - 1].rstrip() + "\u2026"


def lines_of(err):
    """The lines of a stderr that say something; a bar drawn over itself (\\r) is its frames."""
    if isinstance(err, bytes):
        err = err.decode("utf-8", "replace")
    out, frame = [], False
    for ln in _DRAWN.sub("\n", _ANSI.sub("", str(err or ""))).replace("\r", "\n").split("\n"):
        if not ln.strip():
            continue
        if _TRACE.search(ln):
            frame = True
            continue
        if ln[:1].isspace():                            # the source line under a frame, a warning's own line: a reason stands at the left edge, but for ffmpeg's
            if frame or out and out[-1] is None or re.match(r"^\s+[~^]+\s*$|^\s+(?:return|raise|warnings\.|self\.|import |from )", ln):
                continue
        s = ln.strip()
        if _BAR.search(s) or _LOG.search(s):
            continue
        if _WARN.search(s):
            out.append(None)                             # what follows it indented is its source line
            continue
        if _RAISED.match(s):
            frame = False
        out.append(s)
    return [x for x in out if x]


def cause(err, none="no output", code=None):
    lines = lines_of(err)
    for i in range(len(lines) - 1, -1, -1):              # the last fall, unless an error was raised after it (a fault Windows' own code caught and went on from)
        if _RAISED.match(lines[i]):
            break
        m = _FELL.match(lines[i])
        if m:
            return _cut(f"it crashed: {m.group(1)}")
    for i in range(len(lines) - 1, -1, -1):              # the error raised last, with the lines its own words go on for
        m = _RAISED.match(lines[i])
        if not m:
            continue
        kind, words = m.group(1).rsplit(".", 1)[-1], " ".join([m.group(2) or ""] + [x for x in lines[i + 1:i + 4] if not _CLOSING.match(x)]).strip()
        if kind == "KeyboardInterrupt":
            return "it was stopped"
        if kind == "MemoryError" and not words:
            return "the memory ran out"
        if not words:
            return _cut(kind)
        words = re.sub(r"^\[(?:WinError|Errno) -?\d+\] ?", "", words)
        return _cut(words if kind in _PLAIN or " " in words and kind.endswith("OutOfMemoryError") else f"{kind}: {words}")
    said = [x for x in lines if not _CLOSING.match(x)] or lines
    if said:
        return _cut(said[-1])
    return _meaning(code) or none
