#!/bin/bash
# HERESY 3502: a score planned up to its ceiling says so, in the job's status and in the take's meta.json; one that ended by itself, or was
# supplied, says nothing of it. CPU only: a real plan of 160 tokens and a second of music (a minute or two). The server stands on 127.0.0.1, a free port.
#
# usage: tests/test-score-cut.sh <yue-server> <model.gguf> <vae.gguf>
set -u
BIN=${1:?yue-server} MODEL=${2:?model GGUF} VAE=${3:?VAE GGUF}
T=$(mktemp -d); SRV=; fail=0
trap '[ -n "$SRV" ] && kill $SRV 2>/dev/null; wait 2>/dev/null; rm -rf "$T"' EXIT
PORT=$(python3 -c 'import socket;s=socket.socket();s.bind(("127.0.0.1",0));print(s.getsockname()[1])')
CUDA_VISIBLE_DEVICES= "$BIN" --model "$MODEL" --vae "$VAE" --host 127.0.0.1 --port "$PORT" --device CPU --outputs "$T/lib" > "$T/log" 2>&1 &
SRV=$!
for _ in $(seq 300); do curl -fs "http://127.0.0.1:$PORT/health" > /dev/null 2>&1 && break; kill -0 $SRV 2>/dev/null || break; sleep 0.1; done
python3 - "$T" "http://127.0.0.1:$PORT" <<'PY' || fail=1
import json, sys, time, urllib.request
T, base = sys.argv[1:]
bad = 0
def check(ok, what, more=""):
    global bad
    bad += not ok
    print("[%s] %s%s" % ("PASS" if ok else "FAIL", what, "" if ok else ": " + str(more)[:400]))
def job(**req):
    req = {"title": "cut", "style": "folk, guitar", "lyrics": "[verse]\nla la la\n[chorus]\nla la", "lm_seed": 7, "seed": 7, "steps": 2, "score_guard": False,
           "semantic_sampling": {"min_tokens": 1, "max_tokens": 25}, **req}
    r = urllib.request.Request(base + "/synth", data=json.dumps(req).encode(), headers={"Content-Type": "application/json"})
    at = base + "/job?id=" + json.load(urllib.request.urlopen(r))["id"]
    while True:
        j = json.load(urllib.request.urlopen(at))
        if j["status"] not in ("running", "queued"):
            return j
        time.sleep(0.5)
CUT = "the score was cut short at its ceiling of 160 tokens"
short = {"min_tokens": 10, "max_tokens": 160}
j = job(cot="full", abc_sampling=short)
said = j.get("score_warning", "")
check(j["status"] == "done" and CUT in said.split("; "), "a plan cut at its ceiling: the job says it, beside the rest", (j["status"], j.get("error"), said))
meta = json.load(open(T + "/lib/" + j["takes"][0] + "/meta.json")) if j.get("takes") else {}
check(meta.get("score_warning") == said and said, "and the take's meta.json, in the same words", meta)
p = job(cot="full", abc_sampling=short, plan_only=True)
check(CUT in p.get("score_warning", ""), "a plan asked alone too", p)
abc = "X:1\nT:\nM:4/4\nL:1/16\nQ:1/4=120\nK:C\nV: Vocal\nC16|\nV: Ins\nC16|\n"
s = job(cot="full", abc=abc)
check(s["status"] == "done" and "score_warning" not in s, "a score supplied: nothing said", s)
sys.exit(1 if bad else 0)
PY
[ $fail = 0 ] && echo "test-score-cut: all checks passed" || { echo "test-score-cut: FAILED"; tail -20 "$T/log"; }
exit $fail
