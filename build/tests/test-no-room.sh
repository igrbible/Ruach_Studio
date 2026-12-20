#!/bin/bash
# HERESY 3477: a module whose weights find no room on the device. The models idle on it leave and the load is tried once more; still no room,
# the job fails with «Out of GPU memory for …» and the server goes on with the next job. CPU only; YUE2_TEST_NO_ROOM plays the full card.
#
# usage: tests/test-no-room.sh <yue-server> <model.gguf> <vae.gguf>
set -u
BIN=${1:?yue-server} MODEL=${2:?model GGUF} VAE=${3:?VAE GGUF}
T=$(mktemp -d); SRV=; fail=0
trap '[ -n "$SRV" ] && kill $SRV 2>/dev/null; wait 2>/dev/null; rm -rf "$T"' EXIT
field() { python3 -c 'import json,sys; print(json.load(sys.stdin).get(sys.argv[1],""))' "$1" 2>/dev/null; }
serve() {   # serve <LABEL:N>
    [ -n "$SRV" ] && { kill $SRV 2>/dev/null; wait $SRV 2>/dev/null; }
    PORT=$(python3 -c 'import socket;s=socket.socket();s.bind(("127.0.0.1",0));print(s.getsockname()[1])')
    YUE2_TEST_NO_ROOM=$1 CUDA_VISIBLE_DEVICES= "$BIN" --model "$MODEL" --vae "$VAE" --keep-loaded --host 127.0.0.1 --port "$PORT" --device CPU > "$T/log" 2>&1 &
    SRV=$!
    for _ in $(seq 300); do curl -fs "http://127.0.0.1:$PORT/health" > /dev/null 2>&1 && break; kill -0 $SRV 2>/dev/null || break; sleep 0.1; done
}
TOK=$(python3 -c 'print(",".join(str(100+i) for i in range(25)))')   # one second of sound
job() {   # the job's status and its error, on one line
    local id j
    id=$(curl -s -H 'Content-Type: application/json' -d "{\"style\":\"folk\",\"lyrics\":\"la\",\"cot\":\"off\",\"steps\":2,\"semantic_tokens\":\"$TOK\"}" "http://127.0.0.1:$PORT/synth" | field id)
    for _ in $(seq 1200); do j=$(curl -s "http://127.0.0.1:$PORT/job?id=$id"); [ "$(printf '%s' "$j" | field status)" = running ] || break; sleep 0.1; done
    echo "$(printf '%s' "$j" | field status) $(printf '%s' "$j" | field error)"
}
check() { case "$2" in $3) echo "ok: $1: $2";; *) echo "FAIL: $1: $2"; fail=1;; esac; }
for m in "LM:1:the music" "NAR:2:the sound" "VAE:2:the decoder"; do   # the first module of a song has no idle one beside it: one try
    L=${m%%:*} W=${m##*:}
    serve "${m%:*}"
    check "$L, never any room" "$(job)" "failed Out of GPU memory for $W: *"
    kill -0 $SRV 2>/dev/null || { echo "FAIL: the server ended"; fail=1; }
    check "$L, the next job" "$(job)" "done *"
done
serve VAE:1
check "VAE, room once the idle models have left" "$(job)" "done *"
grep -q "No room for VAE: the idle models left the device" "$T/log" || { echo "FAIL: the second try is not in the log"; fail=1; }
[ $fail = 0 ] && echo "test-no-room: all checks passed" || { echo "test-no-room: FAILED"; grep -v '^\[NAR\] Step' "$T/log" | tail -12; }
exit $fail
