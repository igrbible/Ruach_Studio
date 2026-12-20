#!/bin/bash
# HERESY 3468: yue-server's signal handler does nothing but store the signal; an ordinary thread cancels the job and stops the server.
#
# 1. the source: on_signal's body touches g_stop_signal only (no lock, no active_job_cancel, no stop(), no fprintf);
# 2. (with a server binary and a backbone/VAE GGUF) a server on CPU on a free local port answers /health, then SIGTERM ends it within
#    10 s with «[Server] Done»; a second one gets SIGINT at once after its start (maybe before its listen) and still ends.
#
# usage: tests/test-server-signal.sh [yue-server model.gguf vae.gguf]     (no binary: the source check alone)
set -u
HERE=$(cd "$(dirname "$0")" && pwd)
SRC="$HERE/../tools/yue-server.cpp"
fail=0

body=$(awk '/^static void on_signal\(int/{f=1} f{print} f&&/^}/{exit}' "$SRC")
if [ -z "$body" ]; then
    echo "FAIL: on_signal not found in $SRC"; fail=1
else
    for bad in active_job_cancel 'stop()' lock fprintf mutex printf malloc 'new '; do
        if printf '%s\n' "$body" | grep -v '^static void on_signal' | grep -qF "$bad"; then
            echo "FAIL: on_signal calls «$bad»: not async-signal-safe"; fail=1
        fi
    done
    printf '%s\n' "$body" | grep -q 'g_stop_signal' || { echo "FAIL: on_signal does not store g_stop_signal"; fail=1; }
fi
[ $fail = 0 ] && echo "ok: on_signal stores the signal only"

if [ $# -ge 3 ]; then
    BIN=$1 MODEL=$2 VAE=$3
    TMPD=$(mktemp -d)
    trap 'rm -rf "$TMPD"' EXIT
    run_one() {   # $1 signal, $2 «late» (after /health) or «early»
        local port log pid i
        port=$(python3 -c 'import socket;s=socket.socket();s.bind(("127.0.0.1",0));print(s.getsockname()[1])')
        log="$TMPD/server-$1-$2.log"
        CUDA_VISIBLE_DEVICES= "$BIN" --model "$MODEL" --vae "$VAE" --host 127.0.0.1 --port "$port" --device CPU > "$log" 2>&1 &
        pid=$!
        if [ "$2" = late ]; then
            for i in $(seq 1 300); do
                curl -fs "http://127.0.0.1:$port/health" > /dev/null 2>&1 && break
                kill -0 $pid 2>/dev/null || break
                sleep 0.1
            done
            curl -fs "http://127.0.0.1:$port/health" > /dev/null 2>&1 || { echo "FAIL: the server never answered /health"; tail -5 "$log"; kill -9 $pid 2>/dev/null; fail=1; return; }
        else
            # «The page:» is said after the handler is installed and just before the listen: signal then (a background job of a script
            # ignores SIGINT until the handler is in)
            for i in $(seq 1 500); do grep -q '\[Server\] The page:' "$log" 2>/dev/null && break; sleep 0.01; done
        fi
        kill -s "$1" $pid
        for i in $(seq 1 100); do kill -0 $pid 2>/dev/null || break; sleep 0.1; done
        if kill -0 $pid 2>/dev/null; then
            echo "FAIL: SIGNAL $1 ($2): the server still runs after 10 s"; tail -5 "$log"; kill -9 $pid 2>/dev/null; fail=1; return
        fi
        wait $pid 2>/dev/null
        grep -q '\[Server\] Done' "$log" || { echo "FAIL: SIGNAL $1 ($2): no «[Server] Done»"; tail -5 "$log"; fail=1; return; }
        echo "ok: SIG$1 ($2) ended the server cleanly"
    }
    run_one TERM late
    run_one INT late
    run_one INT early
fi

[ $fail = 0 ] && echo "test-server-signal: all checks passed" || echo "test-server-signal: FAILED"
exit $fail
