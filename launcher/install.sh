#!/bin/bash
# INSTALL.md's install in six steps, in the Studio's folder (HERESY 1259): bash launcher/install.sh [--yes | --sing-now | --everything]
# --yes (HERESY 3001): the models come without their question, the plan still said; Pinokio's minimal Linux menu runs it so.
# Each step says what it does; one that fails ends the install with its reason on the last line, «ruach install stopped: …»,
# the words a script that runs it can stop on. Safe to run again: what is here stays, a download goes on where it stopped.
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
G=$'\e[1;32m' Y=$'\e[1;33m' R=$'\e[1;31m' D=$'\e[2m' X=$'\e[0m'
if [ -n "${NO_COLOR:-}" ]; then G="" Y="" R="" D="" X=""; fi
step() { echo; echo "${G}── $1${X}"; }
stop() { echo; echo "${R}ruach install stopped: $1${X}"; exit 1; }
# HERESY 3539: --sing-now takes only what a song needs, --everything the whole of YuE2; with neither the last step asks
YES=""; SET=()
for a in "$@"; do case "$a" in --yes|-y) YES=--yes ;; --sing-now) SET=(--set song); YES=--yes ;; --everything) SET=(--set all); YES=--yes ;;
    *) stop "no option $a here (bash launcher/install.sh [--yes | --sing-now | --everything])" ;; esac; done
echo "${D}Ruach Studio $(cat VERSION 2>/dev/null) · $ROOT${X}"

step "① the machine"
[ "$(uname -s)/$(uname -m)" = Linux/x86_64 ] || stop "the Studio runs on Linux x86_64 with an NVIDIA card (on Windows 11: the native zip with RuachStudio.exe, INSTALL_WINDOWS.md)"
nvidia-smi -L >/dev/null 2>&1 || stop "no NVIDIA card answers nvidia-smi: the Studio needs one, with its driver"
nvidia-smi --query-gpu=index,name,memory.total,compute_cap --format=csv,noheader | sed 's/^/  GPU/'
for t in git curl ffmpeg; do command -v "$t" >/dev/null || stop "$t is missing (on Ubuntu: sudo apt install $t)"; done

step "② the CUDA toolkit 12.8"
. "$ROOT/launcher/env.sh"
[ -n "$RUACH_CUDA_HOME" ] || stop "no CUDA toolkit 12.8 (nvcc): NVIDIA's cuda-toolkit-12-8 brings one (INSTALL.md)"
echo "  nvcc $(ruach_nvcc_release "$RUACH_CUDA_HOME/bin/nvcc") in $RUACH_CUDA_HOME · C++: ${CXX:-$(command -v c++ || command -v g++ || echo none)} $("${CXX:-g++}" -dumpversion 2>/dev/null)"

step "③ Python 3.12: .venv (the Studio) and .venv-art (the Artist), about 16 GB"
# HERESY 3300 (the 2.1.2 Windows VM round 3: on a line of 50-80 KB/s uv gave up on PyTorch's index after its own 30 s for a read): a slow line's
# patience for uv's Python and pip's packages here (lab/install-venv.sh sets pip's too): 300 s for a read, five retries; what you set stays.
# HERESY 3350 (GitHub issue #31, a 5 Mb/s line): uv four downloads at a time, not its own 50, as every installer of the Studio
export UV_HTTP_TIMEOUT="${UV_HTTP_TIMEOUT:-300}" UV_HTTP_RETRIES="${UV_HTTP_RETRIES:-5}" PIP_DEFAULT_TIMEOUT="${PIP_DEFAULT_TIMEOUT:-300}" UV_CONCURRENT_DOWNLOADS="${UV_CONCURRENT_DOWNLOADS:-4}"
for v in .venv .venv-art; do
    [ -x "$v/bin/python" ] && continue
    [ -e "$v" ] && stop "$v is here but has no Python in it: move it away (or Reset) and install again"
    if command -v python3.12 >/dev/null && python3.12 -m venv "$v" 2>/dev/null; then
        echo "  $v from $(command -v python3.12)"
    elif command -v uv >/dev/null; then
        rm -rf "$v"                                     # only what the failed python3.12 -m venv above left: $v was not here
        uv venv --seed --python 3.12 "$v" || stop "uv could not make $v"
    else
        stop "no Python 3.12 that makes a venv (on Ubuntu 24.04: sudo apt install python3.12-venv)"
    fi
done
bash lab/install-venv.sh || stop "the Python packages did not install (lab/install-venv.sh says why above)"

step "④ cmake 3.24+ and ninja"
ruach_tools || stop "cmake and ninja could not be put into .venv"
echo "  $(cmake --version | head -1) · ninja $(ninja --version)"

step "⑤ the engine (its first build takes a few minutes)"
# build.sh configures cmake only when build/build has no CMakeCache.txt; a configure that failed late (no CUDA found) leaves one,
# and Install again would build on it. Until the engine has been built once, the cache is made anew (the compiled parts stay).
[ -x build/build/yue-server ] || rm -f build/build/CMakeCache.txt
bash build.sh --server --no-restart || stop "the engine did not build (build.sh says why above)"

step "⑥ the models: pinned, checked, each with its size"
Q=$(ruach_quant)
echo "  the backbone for a card of $(ruach_vram) MiB: ${Q:-BF16}"
# HERESY 1292: what this step brings, measured on fresh installs (10.10.2026); 1984: by the pinned lists anew (01.11.2026); 12.11.2026: since 2.0.7
# (fetch-models.sh, 08.11.2026) the least a song needs: Ruach Studio's own fine-tune at the card's quant (m-a-p's own at Q5_K_M) and two decoders, 1.3 GB;
# HERESY 3140: from 2.1.0 the Studio's default model, YuE2-RS-FTW-4.6B, at Q8_0 (Q6_K for a card under 7 GB) with the two decoders: 6.2 and 5.1 GB;
# HERESY 2952 (Viktor 23.11.2026, «Весь YuE2»): and the rest of YuE2, m-a-p's own backbone beside ours, the transcriber (F32) and its Refined mode
case "${Q:-BF16}" in BF16|Q8_0) GBS=6.2 ;; Q6_K) GBS=5.1 ;; *) GBS=4.0 ;; esac
echo "  about $GBS GB for a song: the Studio's default model and two decoders, m-a-p's Standard and our YuE2-VAE-RS x3 v2 (fetch-models.sh says every file with its size)"
case "$Q" in Q6_K|Q5_K_M) echo "${Y}  under 7 GB: short songs only (a context of 8 192 rows); the Studio is made for 12 GB and more${X}" ;; esac   # HERESY 1304
# HERESY 1285: what did not come is named above with its reason; the Studio starts without it, and Install again goes on from there
# 08.11.2026: the least a song needs, said file by file with the free disk, then asked; the rest from Engine -> Models when wanted
# HERESY 2879, 3000: the model cards (licences and credits, a few KB) into models/misc/cards/, said card by card; only Pinokio's install.js fetched them until rc3
.venv/bin/python launcher/fetch_cards.py || echo "${Y}  a model card did not come (said above): the Studio runs without it, and Install again fetches it${X}"
bash fetch-models.sh ${Q:+--quant "$Q"} "${SET[@]}" $YES; r=$?   # HERESY 3539: two sets, «Sing now» and «Everything», asked there
[ $r = 5 ] && stop "the models were not downloaded: the Studio needs them for a song; Install again asks again"
[ $r = 0 ] || stop "a download did not complete (the lines marked failed above say which and why): Install again goes on from there"

echo
echo "${G}Ruach Studio is installed.${X} Start it: ./lab/start-lab.sh, then ./start.sh (or as two services: INSTALL.md › Install)."
echo "${D}$(du -sb --exclude=outputs "$ROOT" 2>/dev/null | awk '{printf "%.1f", $1/1e9}') GB on this disk now (your songs not counted).${X}"   # HERESY 1292
echo "${D}More models when you want them, each asked first with its size: bash launcher/extras.sh, or Engine → Models and LoRAs → By room (the Musician's other parts 10.3 GB, the Writer's 5.5 or 6.7 GB, the Narrator's 26 to 42 GB, the Artist's 39 to 43 GB, the Videographer's 86 GB, the trainer's base 6.7 or 10.5 GB and the style listener 6 to 22 GB, the BF16 backbone 7.2 GB beside a Q8_0 one).${X}"
