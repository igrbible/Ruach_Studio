#!/bin/bash
# HERESY 3501: a take in a folder a person named, in any letters, is listed, heard, downloaded, renamed, decoded from and deleted; no name reaches
# anything outside the library, whichever way it is asked. CPU only, no song is made. The server stands on 127.0.0.1, a free port; all in a temporary folder.
#
# usage: tests/test-library-names.sh <yue-server> <model.gguf> <vae.gguf> [<transcriber.gguf>]   (the last: POST /transcribe?take= asked too)
set -u
BIN=${1:?yue-server} MODEL=${2:?model GGUF} VAE=${3:?VAE GGUF} TR=${4:-}
[ -n "$TR" ] && TR=$(realpath "$TR")
BIN=$(realpath "$BIN") MODEL=$(realpath "$MODEL") VAE=$(realpath "$VAE") T=$(mktemp -d); SRV=; fail=0
trap '[ -n "$SRV" ] && kill $SRV 2>/dev/null; wait 2>/dev/null; rm -rf "$T"' EXIT
python3 - "$T" <<'PY'
import json, os, struct, sys, wave
root = os.fsencode(sys.argv[1])
def take(path, title):
    os.makedirs(path + b"/derived/stems")
    for f in (b"/audio.wav", b"/derived/stems/vocals.wav"):
        with wave.open(os.fsdecode(path + f), "wb") as w:
            w.setnchannels(2); w.setsampwidth(2); w.setframerate(48000); w.writeframes(struct.pack("<h", 900) * 9600)
    open(path + b"/meta.json", "w").write(json.dumps({"title": title, "seconds": 0.1, "format": "wav16", "favorite": False}))
    open(path + b"/request.json", "w").write(json.dumps({"style": "folk", "lyrics": "la", "secret": title}))
for n in ("20261216-083036-plain", "Мой трек 1", "שיר 1", "歌 🎵", "it's 100% (live) & more", "x" * 201):
    take(root + b"/lib/" + n.encode(), "T " + n[:20])
take(root + b"/lib/caf\xe9", "no UTF-8")
take(root + b"/lib/.hidden", "hidden")
take(root + b"/outside", "OUTSIDE")
take(root + b"/lib-not", "OUTSIDE")      # a neighbour whose path begins as the library's own
open(root + b"/lib/loose.txt", "w").write("OUTSIDE")
PY
PORT=$(python3 -c 'import socket;s=socket.socket();s.bind(("127.0.0.1",0));print(s.getsockname()[1])')
(cd "$T" && exec env CUDA_VISIBLE_DEVICES= "$BIN" --model "$MODEL" --vae "$VAE" --host 127.0.0.1 --port "$PORT" --device CPU --outputs "$T/lib" ${TR:+--transcriber "$TR"}) > "$T/log" 2>&1 &
SRV=$!
for _ in $(seq 300); do curl -fs "http://127.0.0.1:$PORT/health" > /dev/null 2>&1 && break; kill -0 $SRV 2>/dev/null || break; sleep 0.1; done
python3 - "$T" "http://127.0.0.1:$PORT" "$TR" <<'PY' || fail=1
import json, os, sys, urllib.error, urllib.parse, urllib.request
T, base, transcriber = sys.argv[1:]
bad = 0
def check(ok, what, more=""):
    global bad
    bad += not ok
    print("[%s] %s%s" % ("PASS" if ok else "FAIL", what, "" if ok else ": " + str(more)[:300]))
def ask(route, name=None, body=None, **q):
    if name is not None:
        q = {"name": name, **q}
    url = base + route + ("?" + urllib.parse.urlencode(q) if q else "")
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"} if body is not None else {}), timeout=60) as r:
            return r.status, r.read(), r.headers
    except urllib.error.HTTPError as e:
        return e.code, e.read(), e.headers
def tree(p):
    return sorted((os.path.join(d, f), os.path.getsize(os.path.join(d, f))) for d, _, fs in os.walk(os.fsencode(p)) for f in fs)
long = "x" * 201
good = ["20261216-083036-plain", "Мой трек 1", "שיר 1", "歌 🎵", "it's 100% (live) & more", long]
listed = [t["name"] for t in json.loads(ask("/library")[1])["takes"]]
check(set(good) <= set(listed), "the list has every one of them, a folder whose name is no UTF-8 beside them", listed)
for n in good:
    got = {p: ask(p, n)[0] for p in ("/library/audio", "/library/listen", "/library/peaks", "/library/mp3", "/library/flac", "/library/request")}
    got["file"] = ask("/library/file", n, path="derived/stems/vocals.wav")[0]
    got["update"] = ask("/library/update", n, body=json.dumps({"title": "N " + n[:9]}).encode())[0]
    check(set(got.values()) == {200}, "opened every way: «%s»" % n[:40], got)
st, _, h = ask("/library/audio", "Мой трек 1", names="library")
check(urllib.parse.quote("Мой трек 1.wav") in h["Content-Disposition"], "its file goes out under its own name", h["Content-Disposition"])
st, data, _ = ask("/library/audio", "Мой трек 1")
check(data[:4] == b"RIFF", "and it is the sound")
before = tree(T + "/outside") + tree(T + "/lib-not") + tree(T + "/lib/.hidden") + tree(T + "/lib/loose.txt")
evil = ["", ".", "..", "../outside", "../lib-not", "-not", "x/../../outside", "Мой трек 1/../../outside", "Мой трек 1/derived", "..\\outside", "Мой трек 1\\..\\..\\outside",
        T + "/outside", "/" + T + "/outside", ".hidden", "loose.txt", "Мой трек 1/", "Мой трек 1 ", " Мой трек 1", "Мой трек 1.", "Мой трек 1\0", "Мой трек 1\0/../../outside",
        "%2e%2e/outside", "..%2foutside", "%252e%252e%252foutside", "\u2024\u2024/outside", "\uff0e\uff0e\uff0foutside", "\u202eМой трек 1", "歌" * 201, "歌" * 202, "x" * 100000,
        b"\xc0\xae\xc0\xae\xc0\xafoutside", b"..\xc0\xafoutside", b"caf\xe9", b"\xff", "Мой трек 1\n", "Мой трек 1\r\nX-Evil: 1", "no such take", "мой трек 1"]
leaks = []
for n in evil:
    if isinstance(n, str) and len(n) > 5000:
        continue      # longer than the server takes in an address: asked in a body below
    for p in ("/library/audio", "/library/listen", "/library/peaks", "/library/mp3", "/library/flac", "/library/request", "/library/file"):
        st, data, h = ask(p, n, **({"path": "derived/stems/vocals.wav"} if p.endswith("file") else {}))
        if st != 404 or b"OUTSIDE" in data or b"RIFF" in data or h.get("X-Evil"):
            leaks.append((p, n, st, data[:60]))
    for p, body in (("/library/update", b'{"title":"EVIL"}'), ("/library/delete", b"")):
        st, data, _ = ask(p, n, body=body)
        if st not in (400, 404):
            leaks.append((p, n, st, data[:60]))
check(not leaks, "%d names that are no take's: refused every way, 4xx and nothing sent" % (len(evil) - 1), leaks[:6])
for rel in ("derived/../../../outside/audio.wav", "derived/../audio.wav", "../outside/audio.wav", "derived/..\\..\\audio.wav", T + "/outside/audio.wav", "derived//" + T + "/outside/audio.wav",
            "derived/", "derived", "audio.wav", "derived/stems/vocals.wav\0/../../..", ""):
    st, data, _ = ask("/library/file", "Мой трек 1", path=rel)
    check(st == 404 or (b"\0" in rel.encode() and st == 200 and len(data) == 38444), "a file asked past its tree: %r" % rel[:50].replace(T, "…"), (st, data[:80]))
decode = [n.decode("latin-1") if isinstance(n, bytes) else n for n in evil if n]
said = [(n[:40], *ask("/synth", body=json.dumps({"style": "a", "lyrics": "b", "decode_from": n}).encode())[:2]) for n in decode]
check(all(st == 400 and b"no such take" in d for _, st, d in said), "decode_from takes none of them", [s for s in said if s[1] != 400 or b"no such take" not in s[2]])
st, d, _ = ask("/synth", body=json.dumps({"style": "a", "lyrics": "b", "decode_from": "Мой трек 1"}).encode())
check(st == 400 and b"keeps no latents" in d, "and finds the take named by a person (which kept no latents here)", (st, d))
if transcriber:
    # HERESY 3571: a song sung to MP3 has audio.mp3 and no audio.wav; it was refused, 404
    mp3 = T + "/lib/20261229-120000-sung-to-mp3"
    os.makedirs(mp3)
    open(mp3 + "/audio.mp3", "wb").write(ask("/library/mp3", "Мой трек 1")[1])
    for f in ("meta.json", "request.json"):
        open(mp3 + "/" + f, "wb").write(open(T + "/lib/Мой трек 1/" + f, "rb").read())
    for n in ("20261229-120000-sung-to-mp3", "Мой трек 1"):
        st, d, _ = ask("/transcribe", take=n, body=b"")
        jid = json.loads(d).get("id", "") if st == 200 else ""
        check(st == 200 and jid, "/transcribe hears a take sung to %s" % ("MP3" if "mp3" in n else "WAV"), (st, d))
        if jid:
            ask("/job", body=b"", id=jid, cancel=1)
    st, d, _ = ask("/transcribe", take="no such take", body=b"")
    check(st == 404 and b"no sound of its own" in d, "and says so of a take without a sound", (st, d))
    ask("/library/delete", "20261229-120000-sung-to-mp3", body=b"")
    said = [(n[:40], *ask("/transcribe", take=n, body=b"")[:2]) for n in evil if len(n) < 5000]
    check(all(st in (400, 404) for _, st, _ in said), "/transcribe takes none of them", [x for x in said if x[1] not in (400, 404)])
after = tree(T + "/outside") + tree(T + "/lib-not") + tree(T + "/lib/.hidden") + tree(T + "/lib/loose.txt")
check(before == after, "not one file outside the library touched, nor a hidden one")
os.makedirs(T + "/user", exist_ok=True)
for n in good:
    st, d, _ = ask("/library/delete", n, body=b"")
    if st != 200 or os.path.exists(T + "/lib/" + n):
        check(False, "deleted: " + n[:40], (st, d))
left = sorted(os.listdir(os.fsencode(T + "/lib")))
check(left == [b".hidden", b"caf\xe9", b"loose.txt"], "each deleted by its name, the rest left", left)
check(before == tree(T + "/outside") + tree(T + "/lib-not") + tree(T + "/lib/.hidden") + tree(T + "/lib/loose.txt"), "and still nothing outside")
sys.exit(1 if bad else 0)
PY
kill -0 $SRV 2>/dev/null || { echo "FAIL: the server is gone"; fail=1; }
[ $fail = 0 ] && echo "test-library-names: all checks passed" || { echo "test-library-names: FAILED"; tail -4 "$T/log"; }
exit $fail
