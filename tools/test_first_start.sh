#!/bin/bash
# HERESY 3539: the first start's two sets, «Sing now» and «Everything», on every road that asks: fetch-models.sh (a terminal, zenity, kdialog),
# launcher/fetch_models.py (Windows' and the Mac's console), and the answer kept. Nothing is downloaded: the pinned lists are fixtures with the
# real sizes, a «download» makes an empty file of the pinned size. In a kit of links under tmp/, which goes at the end.
#     tools/test_first_start.sh
set -uo pipefail
HERE="$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)"          # the Studio's root (a release), or heresy/root (the dev studio)
if [ -d "$HERE/heresy" ]; then H="$HERE/heresy"; LAB="$HERE/lab"; else H="$(dirname "$HERE")"; LAB="$H/../lab"; fi
[ -d "$LAB" ] || LAB="${RUACH_LAB:?name the lab folder: RUACH_LAB=…/lab}"
PY="${PYTHON:-python3}"
T="$(mktemp -d "${TMPDIR:-/tmp}/first-start.XXXXXX")"; trap 'rm -rf "$T"' EXIT
K="$T/kit"; ok=0; bad=0
check() { if [ "$2" = 1 ]; then ok=$((ok + 1)); echo "PASS $1"; else bad=$((bad + 1)); echo "FAIL $1  ${3:-}"; fi; }
fresh() {
    rm -rf "$K"; mkdir -p "$K/tools" "$K/heresy" "$K/user" "$K/tmp" "$K/models" "$T/bin"
    ln -s "$HERE/fetch-models.sh" "$K/"; ln -s "$HERE/launcher" "$K/launcher"; ln -s "$LAB" "$K/lab"
    for f in "$H"/hf-*.t*; do ln -s "$f" "$K/heresy/"; done
    printf '#!/bin/bash\nexit 0\n' > "$K/heresy/fetch-heresy.sh"; chmod +x "$K/heresy/fetch-heresy.sh"
    for f in "$HERE"/tools/*; do ln -s "$f" "$K/tools/" 2>/dev/null; done
    rm -f "$K"/tools/{hf-env.sh,hf_guard.py,models_plan.py}
    cat > "$K/tools/hf-env.sh" <<EOF
source "$HERE/tools/hf-env.sh"
HPY="$PY"
hf_ready() { return 0; }
hf_guarded() { "$PY" "$K/tools/hf_guard.py" "\$@"; }
EOF
    cat > "$K/tools/hf_guard.py" <<'EOF'
import json, os, sys
a = sys.argv[1:]; repo, path = [x for x in a[1:] if not x.startswith("-")][:2]; into = a[a.index("--local-dir") + 1]
d = json.load(open(os.path.join(os.environ["YUE2_HF_EXPECTED"], repo.replace("/", "__") + ".json")))
f = os.path.join(into, path); os.makedirs(os.path.dirname(f), exist_ok=True); open(f, "wb").close()
os.truncate(f, next(s["size"] for s in d["siblings"] if s["rfilename"] == path))
EOF
    cat > "$K/tools/models_plan.py" <<EOF
import io, os, sys, contextlib, runpy
sys.argv[0] = "$HERE/tools/models_plan.py"; b = io.StringIO()
with contextlib.redirect_stdout(b):
    try: runpy.run_path(sys.argv[0], run_name="__main__"); rc = 0
    except SystemExit as e: rc = e.code or 0
for l in b.getvalue().splitlines():
    if l.startswith("#total") and os.environ.get("FAKE_FREE"): l = "\t".join(l.split("\t")[:3] + [os.environ["FAKE_FREE"]])
    print(l)
sys.exit(rc)
EOF
}
mkdir -p "$T/lists"
"$PY" - "$T/lists" <<'EOF'
import json, sys
L = {"goldhub/YuE2-RS-FTW-4.6B_v2": {"YuE2-RS-FTW-4.6B-Q8_0.gguf": 4880144736, "YuE2-RS-FTW-4.6B-Q6_K.gguf": 3769449824},
     "goldhub/YuE2-RS-Finetunes": {"VAE-RS/YuE2-VAE-RS-x3_v2-F32.gguf": 803056768},
     "goldhub/Ruach_Studio_Models_v2": {"models/YuE2-Vae-F32.gguf": 530497344, "models/YuE2-3B-Q8_0.gguf": 3810232064, "models/YuE2-3B-Q5_K_M.gguf": 2622936832,   # paths: repo
         "models/SheetSage2-F32.gguf": 229000000, "models/MERT-v2-FullSong-F32.gguf": 2529518624, "models/SheetSage2-Refined-F16.gguf": 155960000,   # paths: repo
         "models/SheetSage2-Refined/LICENSE": 20000, "models/SheetSage2-Refined/NOTICE.md": 2000}}   # paths: repo
for r, fs in L.items():
    json.dump({"siblings": [{"rfilename": k, "size": v} for k, v in fs.items()]}, open(f"{sys.argv[1]}/{r.replace('/', '__')}.json", "w"))
EOF
export YUE2_HF_EXPECTED="$T/lists" PYTHONUTF8=1 FAKE_FREE=900000000000
unset DISPLAY WAYLAND_DISPLAY XDG_CURRENT_DESKTOP KDE_FULL_SESSION
n() { find "$K/models" -type f -name '*.gguf' | wc -l; }
kept() { cat "$K/user/model-set" 2>/dev/null; }
typed() { "$PY" - "$@" <<'EOF'
import os, pty, sys
ans, cmd = sys.argv[1], sys.argv[2:]; sent = False; out = b""
pid, fd = pty.fork()
if pid == 0: os.execvp(cmd[0], cmd)
while True:
    try: b = os.read(fd, 65536)
    except OSError: break
    if not b: break
    out += b
    if not sent and (b"[1] " in out or b"[Y/n] " in out): os.write(fd, ans.encode() + b"\n"); sent = True
sys.stdout.write(out.decode("utf-8", "replace")); sys.exit(os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1]))
EOF
}
F=(bash "$K/fetch-models.sh" --quant Q8_0)

fresh; o=$("${F[@]}" --plan)
check "the plan says both sets: 12.9 GB in 9 files, 6.2 GB in 3 to sing now" "$([[ "$o" == *"12.9 GB to download (9 files)"* && "$o" == *"to sing now: 6.2 GB (3 files)"* ]] && echo 1)" "$o"
o=$(typed 1 "${F[@]}"); r=$?
check "a terminal, 1: the 4.6B and the two decoders alone, the answer kept" "$([ $r = 0 ] && [ "$(n)" = 3 ] && [ "$(kept)" = song ] && [[ "$o" == *"Sing now"*"about 8 min"*"Everything"*"about 17 min"* ]] && echo 1)" "rc $r, $(n) files, kept $(kept)"
o=$("${F[@]}" </dev/null); r=$?
check "the next start asks nothing, fetches nothing, and says what was left out" "$([ $r = 0 ] && [[ "$o" == *"left out, as you chose: the rest of YuE2, 6.7 GB"*"nothing to download"* ]] && echo 1)" "rc $r $o"
o=$("${F[@]}" --update --plan)
check "an update does not bring what was left out (with no choice kept it brings the transcriber once, as since 2952)" "$([[ "$o" == *"0 KB to download (0 files)"* ]] && rm "$K/user/model-set" && [[ "$("${F[@]}" --update --plan)" == *"/SheetSage2-F32.gguf  · new in the Studio"* ]] && echo song > "$K/user/model-set" && echo 1)" "$o"
o=$("${F[@]}" --set all --yes); r=$?
check "Everything afterwards brings the rest: all nine files' models" "$([ $r = 0 ] && [ "$(n)" = 7 ] && [ "$(kept)" = all ] && echo 1)" "rc $r, $(n)"
fresh; typed 2 "${F[@]}" >/dev/null; r=$?
check "a terminal, 2: everything" "$([ $r = 0 ] && [ "$(n)" = 7 ] && [ "$(kept)" = all ] && echo 1)" "rc $r, $(n)"
fresh; typed n "${F[@]}" >/dev/null; r=$?
check "a terminal, n: exit 5, nothing fetched, nothing kept" "$([ $r = 5 ] && [ "$(n)" = 0 ] && [ -z "$(kept)" ] && echo 1)" "rc $r"
fresh; "${F[@]}" --yes >/dev/null; r=$?
check "--yes with no set is the whole, as before" "$([ $r = 0 ] && [ "$(n)" = 7 ] && echo 1)" "rc $r, $(n)"
fresh; o=$(FAKE_FREE=9000000000 typed 2 timeout 5 "${F[@]}")
check "no room for everything: said beside it, and 2 is not taken" "$([[ "$o" == *"no room for it on this disk"* ]] && [ "$(n)" = 0 ] && echo 1)" "$o"
fresh; o=$(FAKE_FREE=3000000000 "${F[@]}" </dev/null); r=$?
check "no room for the song's own files: exit 4" "$([ $r = 4 ] && echo 1)" "rc $r"
export DISPLAY=:none PATH="$T/bin:$PATH"
for d in "zenity 0 '' song 3" "zenity 1 'Everything · 12.9 GB' all 7" "zenity 1 '' '' 0" "kdialog 0 '' song 3" "kdialog 1 '' all 7" "kdialog 2 '' '' 0"; do
    eval "set -- $d"; fresh; rm -f "$T"/bin/*
    # the progress and the error dialogs swallow what they are given
    printf '#!/bin/bash\ncase "$*" in *--progress*) cat >/dev/null ;; *--question*|*--yesno*) printf "%%s\\n" "$*" > "%s"; echo "%s"; exit %s ;; esac\n' "$T/said" "$3" "$2" > "$T/bin/$1"; chmod +x "$T/bin/$1"
    [ "$1" = kdialog ] && export XDG_CURRENT_DESKTOP=KDE || unset XDG_CURRENT_DESKTOP
    "${F[@]}" </dev/null >/dev/null 2>&1; r=$?
    check "$1, its button $2 «$3»: ${4:-nothing}" "$([ "$(kept)" = "$4" ] && [ "$(n)" = "$5" ] && grep -q "Sing now · 6.2 GB" "$T/said" && { [ -n "$4" ] && [ $r = 0 ] || [ $r = 5 ]; } && echo 1)" "rc $r, $(n) files, kept $(kept)"
done
unset DISPLAY XDG_CURRENT_DESKTOP
M=("$PY" "$K/launcher/fetch_models.py" --quant Q8_0)
fresh; o=$(printf '1\n' | "${M[@]}" --in-install); r=$?
check "Windows' and the Mac's console, 1: the same three files, kept" "$([ $r = 0 ] && [ "$(n)" = 3 ] && [ "$(kept)" = song ] && [[ "$o" == *"6.2 GB, about 8 min"*"12.9 GB, about 17 min"* ]] && echo 1)" "rc $r, $(n) $o"
o=$("${M[@]}" --in-install </dev/null); r=$?
check "  an update after it asks nothing and ends well" "$([ $r = 0 ] && [[ "$o" == *"left out, as you chose"* ]] && echo 1)" "rc $r $o"
o=$("${M[@]}" --transcriber-only --yes); r=$?
check "  the transcriber and its Refined mode come alone when a room asks" "$([ $r = 0 ] && [ "$(n)" = 6 ] && [ "$(kept)" = song ] && echo 1)" "rc $r, $(n)"
fresh; "${M[@]}" --set all --yes >/dev/null; r=$?
check "  --set all --yes, the launcher's second button" "$([ $r = 0 ] && [ "$(n)" = 7 ] && [ "$(kept)" = all ] && echo 1)" "rc $r, $(n)"
fresh; printf 'n\n' | "${M[@]}" >/dev/null; r=$?
check "  n: exit 5" "$([ $r = 5 ] && [ -z "$(kept)" ] && echo 1)" "rc $r"
fresh; o=$(printf '1\n' | "$PY" "$K/launcher/fetch_models.py" --quant Q5_K_M); r=$?
check "a card under 4.5 GB: m-a-p's own at Q5_K_M and the decoders" "$([ $r = 0 ] && [ "$(n)" = 3 ] && echo 1)" "rc $r, $(n)"
check "  and it says whose model that is, on both roads, with none «beside ours» (3595)" "$([[ "$o" == *"m-a-p's YuE2-3B, small enough"* && "$o" != *"beside ours"* ]] && fresh && o=$(typed n bash "$K/fetch-models.sh" --quant Q5_K_M) ; [[ "$o" == *"m-a-p's YuE2-3B, small enough"* && "$o" != *"beside ours"* ]] && echo 1)" "$o"
echo "first start: $ok passed, $bad failed"
[ $bad = 0 ]
