#!/bin/bash
# HERESY 3474: a job the engine refuses says why, and says its own reason, not the one of the job before it.
# CPU only, no song is made. What the server refuses at its door (HTTP 400, its own words) is not asked here. The server stands on 127.0.0.1, a free port.
#
# usage: tests/test-refusals.sh <yue-server> <model.gguf> <vae.gguf>
set -u
BIN=${1:?yue-server} MODEL=${2:?model GGUF} VAE=${3:?VAE GGUF}
T=$(mktemp -d); SRV=; fail=0
trap '[ -n "$SRV" ] && kill $SRV 2>/dev/null; wait 2>/dev/null; rm -rf "$T"' EXIT
PORT=$(python3 -c 'import socket;s=socket.socket();s.bind(("127.0.0.1",0));print(s.getsockname()[1])')
CUDA_VISIBLE_DEVICES= "$BIN" --model "$MODEL" --vae "$VAE" --host 127.0.0.1 --port "$PORT" --device CPU > "$T/log" 2>&1 &
SRV=$!
for _ in $(seq 300); do curl -fs "http://127.0.0.1:$PORT/health" > /dev/null 2>&1 && break; kill -0 $SRV 2>/dev/null || break; sleep 0.1; done
field() { python3 -c 'import json,sys; print(json.load(sys.stdin).get(sys.argv[1],""))' "$1" 2>/dev/null; }
refused() {   # refused <request json> <words the reason holds>
    local id job why
    id=$(curl -s -H 'Content-Type: application/json' -d "$1" "http://127.0.0.1:$PORT/synth" | tee "$T/body" | field id)
    [ -n "$id" ] || { echo "FAIL: no job for $1: $(head -c 200 "$T/body")"; fail=1; return; }
    for _ in $(seq 100); do job=$(curl -s "http://127.0.0.1:$PORT/job?id=$id"); [ "$(printf '%s' "$job" | field status)" = running ] || break; sleep 0.1; done
    why=$(printf '%s' "$job" | field error)
    case "$why" in *"$2"*) echo "ok: $why";; *) echo "FAIL: wanted «$2», the job says «$why»"; fail=1;; esac
}
base='"style":"folk","lyrics":"la","cot":"off"'
refused "{$base,\"semantic_tokens\":\"99999999\"}" "a music token is outside"
refused "{$base,\"source_tokens\":\"1,2,3\",\"source_start\":5}" "the source section is empty: it starts at 5.0 s"
[ $fail = 0 ] && echo "test-refusals: all checks passed" || { echo "test-refusals: FAILED"; tail -4 "$T/log"; }
exit $fail
