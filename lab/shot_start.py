"""HERESY 3543 (the first real reel of «Film it for me», 27.12.2026: MiniMax H3 films at least four seconds, a shot of two showed the first two of them, and in
the first moments the movement only gathers; seven shots of nine had their slow start cut off by hand): where in a shot's video the movement is alive.

A cheap measure on the processor: the video brought down to 64 x 64 in grey, how much each frame differs from the one before it, smoothed over five frames. The
movement is alive from the first moment where it has come to half of what the video itself reaches (its upper quarter) and holds it for half a second. A video
that moves evenly is alive from its first frame, and so is one that hardly moves at all: there is nothing to skip. A second of work a shot.

    alive(video)   seconds from the video's start, 0.0 for its first frame; None when it could not be read
    settled(diffs) the same from the differences themselves, in frames (the tests)"""
import subprocess

import failwords
import winx

SIDE, FPS = 64, 24
SMOOTH, HOLD = 5, 12                                     # frames: the smoothing, and how long the movement must hold
SHARE, STILL = 0.5, 0.5                                  # of the video's own upper quarter; grey levels a frame under which nothing moves


def _diffs(video):
    p = subprocess.run(winx.nice(10) + ["ffmpeg", "-v", "error", "-threads", "2", "-i", str(video), "-an", "-vf", f"fps={FPS},scale={SIDE}:{SIDE}:flags=area,format=gray",
                                        "-f", "rawvideo", "-"], capture_output=True, timeout=120)
    n, b = SIDE * SIDE, p.stdout
    if p.returncode != 0 or len(b) < 2 * n:
        raise OSError("ffmpeg could not read the video: " + failwords.cause(p.stderr, code=p.returncode))
    return [sum(abs(x - y) for x, y in zip(b[k:k + n], b[k + n:k + 2 * n])) / n for k in range(0, len(b) - 2 * n + 1, n)]


def settled(diffs):
    n = len(diffs)
    if n < HOLD:
        return 0
    s = []
    for k in range(n):
        w = diffs[max(0, k - SMOOTH // 2):k + SMOOTH // 2 + 1]
        s.append(sorted(w)[len(w) // 2])                 # the middle one, not the mean: one frame's jump (a cut, a flash) is no movement
    top = sorted(s)[int(0.75 * (n - 1))]
    if top < STILL:
        return 0
    for k in range(n - HOLD + 1):
        w = s[k:k + HOLD]
        if s[k] >= SHARE * top and sum(w) / HOLD >= SHARE * top:
            return k
    return 0


def alive(video):
    try:
        return round(settled(_diffs(video)) / FPS, 2)
    except (OSError, subprocess.SubprocessError):
        return None
