#!/usr/bin/env python3
"""HERESY 3536: the ffmpeg and ffprobe the Mac package brings, pinned here once for its builder (.github/workflows/windows.yml, package-macos), as
launcher/win_tools.py pins the Windows ones. A fresh Mac has neither, and without them the Refiner, the exports and the player's Opus stream do not run.
Martin Riedl's static release build of FFmpeg 9.1 for Apple Silicon (macOS 12 and later, GPL-3.0): signed, one file each, linked to macOS alone;
libx264, libx265, libmp3lame and libopus in, librubberband not (the lab then stretches by atempo and by its own vocoder, as it says).

    python3 launcher/mac_tools.py --into DIR      fetch, check and unpack into DIR/runtime/ffmpeg
Exit 0 when both came, 1 when one did not (why, in words): the package is then made without them, and the lab says where to get ffmpeg."""
import os
import shutil
import sys
import zipfile
from pathlib import Path

ROOT = Path(os.path.abspath(__file__)).parent.parent
sys.path.insert(0, str(Path(os.path.abspath(__file__)).parent))
import win_tools  # noqa: E402  (its download: held to the pinned size and SHA-256)

BASE = "https://ffmpeg.martin-riedl.de/download/macos/arm64/1795207104_9.1/"
PINS = {"ffmpeg": (28623086, "1f66e9a690a7f1c9e60b012379f8869c11818d1797f45b21dbb2f2564ba61ae1"),
        "ffprobe": (28541295, "6ef2df5f575042923a28537ab37adf936f28bf3e7b85de23a1447ed447ec1dbd")}
SOURCE = ("FFmpeg 9.1 for macOS on Apple Silicon (ffmpeg, ffprobe), Martin Riedl's static release build\n"
          + "".join(f"from      {BASE}{n}.zip\nSHA-256   {sha} ({size} bytes)\n" for n, (size, sha) in PINS.items())
          + "licence   GPL-3.0-or-later (GPL-3.0.txt beside it)\n"
          "source    https://ffmpeg.org/releases/ffmpeg-9.1.tar.xz (FFmpeg's own release tarball); the build's recipe, with every library built in:\n"
          "          https://git.martin-riedl.de/ffmpeg/build-script, their versions: " + BASE + "versions.txt\n"
          "Ruach Studio runs it as a program of its own beside it (launcher/mac_tools.py, HERESY 3536).\n")


def bring(into, fetch=None):
    """Both programs into INTO/runtime/ffmpeg, executable, with the licence and SOURCE.txt: None, or why not. A half-made folder never stands there."""
    d = Path(into) / "runtime" / "ffmpeg"
    tmp, zips = d.with_name("ffmpeg.part"), Path(into) / "tmp" / "runtime"
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    try:
        for n, (size, sha) in PINS.items():
            z = zips / f"{n}-macos.zip"
            why = (fetch or win_tools.get)(f"{BASE}{n}.zip", z, size, sha)
            if why:
                return f"{n}: {why}"
            with zipfile.ZipFile(z) as a, a.open(n) as src, open(tmp / n, "wb") as out:
                shutil.copyfileobj(src, out, 1 << 20)
            os.chmod(tmp / n, 0o755)
            z.unlink()
        shutil.copyfile(next(p for p in (ROOT / "LICENSES" / "GPL-3.0.txt", ROOT / "heresy" / "root" / "LICENSES" / "GPL-3.0.txt") if p.is_file()), tmp / "GPL-3.0.txt")
        (tmp / "SOURCE.txt").write_text(SOURCE, encoding="utf-8")
        shutil.rmtree(d, ignore_errors=True)
        os.replace(tmp, d)
    except (OSError, KeyError, StopIteration, zipfile.BadZipFile) as e:
        return f"it came, but could not be unpacked: {e!r}"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        for p in (zips, zips.parent):                  # the builder's folder goes into the zip: nothing of the download stays in it
            try:
                p.rmdir()
            except OSError:
                pass
    return None


def main(a):
    if len(a) != 2 or a[0] != "--into":
        print("python3 launcher/mac_tools.py --into DIR", file=sys.stderr)
        return 2
    why = bring(a[1])
    print(f"ffmpeg: {why}" if why else f"FFmpeg 9.1 (Martin Riedl's build, GPL-3.0) → {Path(a[1]) / 'runtime' / 'ffmpeg'}", file=sys.stderr if why else sys.stdout)
    return 1 if why else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
