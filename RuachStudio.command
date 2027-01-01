#!/bin/bash
# HERESY 2649, the Mac kit (16.11.2026, a tester on an Apple M1): Ruach Studio on macOS with Apple Silicon, double-clicked in Finder.
# launcher/RuachStudio-console.cmd's twin: the first start installs (uv, Python 3.12 and the Studio's .venv inside this folder, then launcher/setup_win.py: the
# lab's packages and the models a song needs, the backbone sized by the Mac's memory), every start runs the lab in the background (its log in
# tmp/logs/lab.log) and the engine in this window (Metal), and opens the Studio in the browser. Closing this window stops the engine.
# macOS ships bash 3.2: nothing newer is used here.
cd "$(dirname "$0")" || exit 1
ROOT="$PWD"
export PYTHONUTF8=1 PYTHONUNBUFFERED=1
UV_VERSION=0.6.14
UV="$ROOT/tmp/uv/uv"

stop() { echo; echo "Ruach Studio: $1"; read -r -p "Press Enter to close this window. " _; exit 1; }
up() { curl -fs -m 2 -o /dev/null "$1"; }

[ "$(uname -m)" = arm64 ] || stop "this kit is for Apple Silicon (M1 and later); an Intel Mac is not supported yet."
# HERESY 2687: the engine is built for macOS 13.3 and later; an older macOS hears it here, not from dyld
MACOS="$(sw_vers -productVersion 2>/dev/null)"; MAJ="${MACOS%%.*}"
case "$MACOS" in *.*) MIN="${MACOS#*.}"; MIN="${MIN%%.*}" ;; *) MIN=0 ;; esac
[ -z "$MACOS" ] || [ "$MAJ" -gt 13 ] 2>/dev/null || { [ "$MAJ" -eq 13 ] 2>/dev/null && [ "$MIN" -ge 3 ] 2>/dev/null; } \
    || stop "this kit needs macOS 13.3 or newer; this Mac has $MACOS: update macOS in System Settings, General, Software Update."
# A browser's download carries Apple's quarantine mark: the engine is not signed (by decision), so the mark comes off this folder alone
xattr -dr com.apple.quarantine "$ROOT" 2>/dev/null

# HERESY 3302 (the 2.1.2 Windows VM round 3: a start after an install that stopped went on with a half .venv): the install's own mark, as
# RuachStudio.exe keeps it (.venv/ruach-install-done: the version it was for, then the time), so a start after an install that stopped (its packages
# on a slow line, the models declined) goes on with it, and a folder that holds a new version brings its packages first; .venv already made is kept
MARK=.venv/ruach-install-done
if [ ! -x .venv/bin/python ] || [ "$(head -n 1 "$MARK" 2>/dev/null)" != "$(head -n 1 VERSION 2>/dev/null)" ]; then
    echo "Ruach Studio $(cat VERSION 2>/dev/null) · $ROOT"
    # HERESY 3352: uv comes through curl straight into tar, so a download cut on its way (the window closed, the line gone) can leave a part of
    # tmp/uv/uv that every start after would run and fail on: the one here is taken only when it runs, else fetched again
    if [ ! -x "$UV" ] || ! "$UV" --version >/dev/null 2>&1; then
        [ -e "$UV" ] && echo "-- the uv in tmp/uv does not run (cut before its end?): it is fetched again"
        # HERESY 3300 (the VM round 3: minutes with no word on a slow line): its size said, curl's progress shown, tried again on a broken line
        echo "-- uv $UV_VERSION (the Python manager, 15 MB from github.com), into tmp/uv: on a slow line this takes minutes"
        mkdir -p tmp/uv
        curl -fL --progress-bar --retry 5 --retry-delay 5 --connect-timeout 30 \
            "https://github.com/astral-sh/uv/releases/download/$UV_VERSION/uv-aarch64-apple-darwin.tar.gz" \
            | tar -xz -C tmp/uv --strip-components 1 || stop "uv did not download: check the internet and start again."
    fi
    # HERESY 3300: a slow line's patience for uv (300 s for a read, five retries), as install.ps1 gives it; what you set stays. HERESY 3350 (GitHub
    # issue #31): four downloads at a time, not uv's own 50
    export UV_PYTHON_INSTALL_DIR="$ROOT/tmp/python" UV_CACHE_DIR="$ROOT/tmp/uv-cache" \
        UV_HTTP_TIMEOUT="${UV_HTTP_TIMEOUT:-300}" UV_HTTP_RETRIES="${UV_HTTP_RETRIES:-5}" UV_CONCURRENT_DOWNLOADS="${UV_CONCURRENT_DOWNLOADS:-4}"
    # HERESY 3352: a .venv cut while uv made it has no pyvenv.cfg yet, and its Python is not the Studio's: put away and made again
    if [ -d .venv ] && [ ! -f .venv/pyvenv.cfg ]; then
        echo "-- the Studio's .venv was cut before its end (it has no pyvenv.cfg): it is made again"
        rm -rf .venv
    fi
    if [ ! -x .venv/bin/python ]; then
        echo "-- Python 3.12 (about 20 MB from github.com, uv shows how far) and the Studio's .venv"
        "$UV" venv --python 3.12 --seed .venv || stop "uv could not make .venv."
    fi
    .venv/bin/python launcher/setup_win.py "$@"; r=$?
    # HERESY 3592: exit 6, a package with no version that fits: another start does not help
    [ $r = 6 ] && stop "the Studio's Python packages did not install: one of them has no version that fits this Studio. This is ours to mend, not your internet line. Please send us the lines above, and look at the release page for a fix."
    [ $r = 0 ] || stop "the install stopped. The lines above say why; start RuachStudio.command again to go on where it stopped."
    { head -n 1 VERSION 2>/dev/null; date -u +%Y-%m-%dT%H:%M:%SZ; } > "$MARK"
fi

mkdir -p tmp/logs
if ! up http://127.0.0.1:41870/health; then
    echo "-- the lab, in the background (tmp/logs/lab.log)"
    PYTHONFAULTHANDLER=1 nohup .venv/bin/python lab/lab.py >> tmp/logs/lab.log 2>&1 &
fi
# HERESY 3519: the Radio's keeper, a process of its own: idle until a channel is switched on, and a second one goes away by itself
nohup .venv/bin/python lab/radio_keeper.py >> tmp/logs/radio.log 2>&1 &
if up http://127.0.0.1:7777/hardware; then
    echo "The engine already runs: opening the Studio."
    open http://127.0.0.1:7777
    exit 0
fi
# the browser opens once the engine answers (up to five minutes); the engine itself runs in this window
( t=0; while [ $t -lt 300 ]; do up http://127.0.0.1:7777/hardware && { open http://127.0.0.1:7777; exit 0; }; sleep 2; t=$((t + 2)); done
  echo "The Studio did not answer in 5 minutes: the lines above say why." ) &
# HERESY 2980 (a tester's debug journal, Windows native 2.1.0-rc1, 23.11.2026: its studio.log and lab.log said «no journal … [WinError 2]» and nothing else): the engine's lines to tmp/logs/engine.log too, as the lab's
[ "$(wc -c < tmp/logs/engine.log 2>/dev/null || echo 0)" -gt 4000000 ] && mv -f tmp/logs/engine.log tmp/logs/engine.1.log
.venv/bin/python launcher/start.py 2>&1 | tee -a tmp/logs/engine.log
