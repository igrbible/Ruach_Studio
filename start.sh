#!/usr/bin/env bash
# yue2.cpp: the C++ YuE2 server and its own browser page.
# Everything it needs lives in this folder: build/ (the engine: upstream plus the patches, compiled in build/build), models/, tmp/.
#
#   ./start.sh                      the backbone settings.json picks (else Ruach Studio's default, YuE2-RS-FTW-4.6B, then RS-TW 2.0x0.75 and RS-FW 2.4x0.75; else the first one present)
#   YUE2CPP_QUANT=Q8_0 ./start.sh   a given backbone copy, if present
#   YUE2CPP_PORT=7778 ./start.sh   another port
#   YUE2CPP_GPU=1 ./start.sh        another card than user/gpus.json gives the Studio
#   YUE2CPP_BATCH=1 ./start.sh      one song per pass instead of 2 (a GPU with 12 GB or less)
#   YUE2CPP_DRY_RUN=1 ./start.sh    only print the server command it would run
#   YUE2CPP_FP16_MATMUL=0 ./start.sh   keep BF16 maths on an RTX 20 / Volta card (the matmul block below)
#   YUE2_ENGINE=sycl ./start.sh     the engine for Intel Arc (beta; ./build.sh --sycl builds it)
#   YUE2_ENGINE=vulkan ./start.sh   the Vulkan engine, for AMD and other Vulkan GPUs (beta; ./build.sh --vulkan builds it; Engine → GPUs → Compute engine)
#   YUE2_AMD_NEW=1 ./start.sh       an AMD card's new, experimental paths in the Vulkan engine (Engine → GPUs → «AMD: new paths»; 0 keeps them off)
#   YUE2_ENGINE=cuda|cpu ./start.sh the CUDA engine, or the processor only
#
# Extra arguments go to yue-server (for example --keep-loaded).
set -euo pipefail

export CUDA_HOME="${RUACH_CUDA_HOME:-/usr/local/cuda-12.8}"   # HERESY 1259: the toolkit launcher/env.sh found (a conda prefix's where the machine has none)
export PATH="$CUDA_HOME/bin:$HOME/.local/bin:$PATH"
export LD_LIBRARY_PATH="$CUDA_HOME/lib64${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export CUDA_DEVICE_ORDER=PCI_BUS_ID
export PYTORCH_CUDA_ALLOC_CONF="expandable_segments:True"
export TORCH_CUDA_ARCH_LIST="8.6"
export PYTHONUNBUFFERED=1

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
HPY="$ROOT/.venv/bin/python"; [ -x "$HPY" ] || HPY=python3   # HERESY 1080: the Studio's one environment
# HERESY 3562: the start's steps, a line each as it begins (the time, a tab, the step, a tab, its words): the engine goes on in the same file, the lab reads
# it (lab/engine_start.py) and the page shows what is being done now and how long each step took. The last start that ended well is kept beside it.
# Nothing here can stop a start
export RUACH_START_LOG="$ROOT/tmp/engine-start-${YUE2CPP_PORT:-7777}.tsv"
[ -n "${YUE2CPP_DRY_RUN:-}" ] && RUACH_START_LOG=/dev/null
mark() { printf '%s\t%s\t%s\n' "${EPOCHREALTIME:-$(date +%s)}" "$1" "${2:-}" >> "$RUACH_START_LOG"; } 2>/dev/null
if [ "$RUACH_START_LOG" != /dev/null ]; then
    mkdir -p "$ROOT/tmp" || true
    if tail -n 1 "$RUACH_START_LOG" 2>/dev/null | grep -q $'\tready\t'; then mv -f "$RUACH_START_LOG" "$RUACH_START_LOG.last" 2>/dev/null || true; fi
    : > "$RUACH_START_LOG" 2>/dev/null || RUACH_START_LOG=/dev/null
fi
mark begin "$$ start.sh" || true
mark environment || true
# HERESY 3021 (Viktor 26.11.2026: «при старте Студии, Лабы и остального, делать быстрые тесты venv окружений и доустанавливать запиненные версии»):
# .venv against lab/requirements-lock.txt, a fraction of a second and silent when all is in place; a pin missing or at another version is put back
# (exactly that pin, nothing else), said in one line; a failed install stops nothing (it says how to run lab/install-venv.sh by hand)
"$HPY" "$ROOT/lab/venv_check.py" --only .venv || true
# HERESY 2330 (Viktor 10.11.2026: «упаковать под основную папку Models со своими поддиректориями»): every weight's place from launcher/paths.sh
# (written from lab/paths.py); an install of 2.0.6 moved into models/<room>/ once, before anything is read (the lab's start waits on the same lock;
# user/migration-2.0.7.hold keeps it for its owner's word)
source "$ROOT/launcher/paths.sh"
mark files || true
"$HPY" "$ROOT/lab/migrate_models.py" --auto || echo "the move of the weights into their rooms stopped: user/migration-2.0.7.log says where"
bb() { case $1 in [0-9].[0-9]B-*|RS-FTW-*) rs_engine_gguf "YuE2-$1.gguf" ;; *) rs_engine_gguf "YuE2-3B-$1.gguf" ;; esac; }   # a backbone's file by its name (Q8_0, RS-TW-2.0x0.75-Q8_0, IRA-Q8_0; HERESY 2660: 4.6B-<name>; HERESY 3129: <n.n>B-<name> of any grown size, RS-FTW-4.6B-<quant>)
# HERESY 1656 (Viktor 21.10.2026: «выпускай бета поддержку для интеловских карт»): Intel Arc (beta). YUE2_ENGINE=sycl, or a SYCL engine with no
# CUDA one beside it (./build.sh --sycl), runs build/build-sycl/yue-server under oneAPI's runtime, NVIDIA's guard and card left out.
# SYCL_CACHE_PERSISTENT stays 0: with the kernels' disk cache, libsycl (oneAPI 2026.1) dies at the first kernel it runs, a fresh cache
# too (found 21.10.2026 on an Arc Pro B50); the kernels are compiled at each start instead, a few seconds on the first song
# HERESY 2029 (Viktor 02.11.2026: «Сделай Arc таким же равноправным членом Студии как и CUDA карты»): Engine -> GPUs may give the Studio an Intel
# card, its index 100 and up as the lab counts them: then the SYCL engine on the n-th Level Zero card (100 + n)
mark card || true
ARC_PICK=""
PICKED="${YUE2CPP_GPU:-}"
if [ -z "$PICKED" ] && [ -f "$ROOT/user/gpus.json" ]; then
    PICKED=$("$HPY" -c 'import json, sys; print(int(json.load(open(sys.argv[1])).get("studio", 0)))' "$ROOT/user/gpus.json" 2>/dev/null || true)
fi
if [ -n "$PICKED" ] && [ "$PICKED" -ge 100 ] 2>/dev/null; then
    if [ -f "$ROOT/build/build-sycl/yue-server" ]; then ARC_PICK=$((PICKED - 100))
    else echo "The Studio's card is an Intel Arc, but no SYCL engine is built (./build.sh --sycl): the CUDA engine instead"; fi
fi
# HERESY 3109 (issue #19; Viktor 28.11.2026: «Можем как бета поддержку закоммитить в main и пусть чел потестит для следующего среза»): which
# engine, decided by lab/engine_kind.py for this script and launcher/start.py alike: YUE2_ENGINE, else Engine → GPUs → Compute engine (user/gpus.json
# «engine»), else Auto. Auto as before (an Arc given the Studio or a SYCL engine alone → SYCL; else the CUDA engine), but where no NVIDIA card
# answers, the Vulkan engine (./build.sh --vulkan; AMD and any other Vulkan GPU, a beta) when its own look at the GPUs finds one, said below.
# Without a working Python the old rule: SYCL as 1656 takes it, else CUDA
KIND="" KIND_BIN="" KIND_BACKEND="" KIND_GPU="" KIND_SAY=""
IFS=$'\x1f' read -r KIND KIND_BIN KIND_BACKEND KIND_GPU KIND_SAY < <("$HPY" "$ROOT/lab/engine_kind.py" --root "$ROOT" ${ARC_PICK:+--arc-pick} 2>/dev/null || true) || true
case "$KIND" in cuda|sycl|vulkan|cpu) ;; *)
    KIND=cuda KIND_BIN="" KIND_BACKEND="" KIND_GPU="" KIND_SAY=""
    if [ "${YUE2_ENGINE:-}" = sycl ] || [ -n "$ARC_PICK" ] || { [ ! -f "$ROOT/build/build/yue-server" ] && [ -f "$ROOT/build/build-sycl/yue-server" ]; }; then KIND=sycl; fi ;;
esac
export YUE2_ENGINE="$KIND"        # the engine's environment says what it is (lab/gpu_roles.py reads it)
SYCL=0
if [ "$KIND" = sycl ]; then
    SYCL=1
    if [ -f /opt/intel/oneapi/setvars.sh ]; then set +u; source /opt/intel/oneapi/setvars.sh >/dev/null 2>&1 || true; set -u; fi
    export ONEAPI_DEVICE_SELECTOR="${ONEAPI_DEVICE_SELECTOR:-level_zero:${ARC_PICK:-*}}" SYCL_CACHE_PERSISTENT=0
    case "${GGML_BACKEND:-}" in SYCL*|CPU*|"") ;; *) unset GGML_BACKEND ;; esac
fi
# HERESY 3109: the Vulkan engine computes on ggml's first Vulkan GPU (GGML_BACKEND=Vulkan1 names another); the processor is any engine told CPU
if [ "$KIND" = vulkan ]; then case "${GGML_BACKEND:-}" in Vulkan*|CPU*|"") ;; *) unset GGML_BACKEND ;; esac; fi
# HERESY 3540 (Viktor 26.12.2026: «предусмотри экспериментальный переключатель в движке»): AMD's new paths, handed to the Vulkan engine as
# YUE2_AMD_NEW: what it says already, else Engine → GPUs → «AMD: new paths» (user/gpus.json «amd_new»), else off
AMD_NEW=0
if [ "$KIND" = vulkan ]; then
    [ "$("$HPY" "$ROOT/lab/engine_kind.py" --root "$ROOT" --amd 2>/dev/null || true)" = 1 ] && AMD_NEW=1
    export YUE2_AMD_NEW="$AMD_NEW"
fi
[ "$KIND_BACKEND" = CPU ] && export GGML_BACKEND=CPU
# HERESY 1091: the Studio's card (Engine -> GPUs in the page writes user/gpus.json); YUE2CPP_GPU overrides; 0 by default
STUDIO_GPU="${YUE2CPP_GPU:-}"
if [ -z "$STUDIO_GPU" ] && [ -f "$ROOT/user/gpus.json" ]; then
    STUDIO_GPU=$("$HPY" -c 'import json, sys; print(int(json.load(open(sys.argv[1])).get("studio", 0)))' "$ROOT/user/gpus.json" 2>/dev/null || true)
fi
if [ -n "$STUDIO_GPU" ] && [ "$STUDIO_GPU" -ge 100 ] 2>/dev/null; then STUDIO_GPU=0; fi   # HERESY 2029: an Arc's index is no CUDA card's
# HERESY 1109 (Viktor): no CUDA_VISIBLE_DEVICES. Most have one card, and who has more knows the kitchen. The engine
# computes on the first card by itself; another studio card (Engine -> GPUs, or YUE2CPP_GPU) is named to it as
# GGML_BACKEND=CUDAn (CUDA_DEVICE_ORDER=PCI_BUS_ID keeps n = nvidia-smi's number). Measured 02.10.2026: with every
# card visible the engine opens a context of 256 MiB on each card as it lists them (the page asks for that list).
# HERESY 1112, 1113: the guard: the Studio's card only with no heavy stranger on it (a service above 2 GiB, a vLLM's
# kind; the desktop's small ones are fine) and 8 GB free for the weights and their cache; else the freest card that
# passes; none passes: the saved card, said loudly (the engine may run out of memory)
# HERESY 3574: a run of the processor alone (an empty CUDA_VISIBLE_DEVICES, GGML_BACKEND=CPU) asks no card, and is not told that GPU0 may run out of memory
ON_GPU=1
if [ "${CUDA_VISIBLE_DEVICES-all}" = "" ]; then ON_GPU=0; fi
case "${GGML_BACKEND:-}" in CPU*) ON_GPU=0 ;; esac
GUARD_SAY=""
if [ -z "${YUE2CPP_GPU:-}" ] && [ "$KIND" = cuda ] && [ $ON_GPU = 1 ] && command -v nvidia-smi >/dev/null 2>&1; then
    PICK=$("$HPY" "$ROOT/lab/gpu_guard.py" --pick "${STUDIO_GPU:-0}" 8000 2>"$ROOT/tmp/.gpu_guard.say" || true)
    GUARD_SAY=$(cat "$ROOT/tmp/.gpu_guard.say" 2>/dev/null || true)
    if [ -n "$PICK" ] && [ "$PICK" != "${STUDIO_GPU:-0}" ]; then GUARD_SAY="GPU${STUDIO_GPU:-0} did not pass the guard; GPU$PICK instead · $GUARD_SAY"; STUDIO_GPU="$PICK"
    elif [ -z "$PICK" ]; then GUARD_SAY="no card passes the guard; GPU${STUDIO_GPU:-0} all the same, it may run out of memory · $GUARD_SAY"
    else GUARD_SAY=""; fi
fi
if [ "$KIND" = cuda ] && [ -n "$STUDIO_GPU" ] && [ "$STUDIO_GPU" != 0 ] && [ -z "${GGML_BACKEND:-}" ]; then export GGML_BACKEND="CUDA$STUDIO_GPU"; fi
export TMPDIR="$ROOT/tmp"

G=$'\e[32m' Y=$'\e[33m' R=$'\e[31m' D=$'\e[2m' B=$'\e[1m' X=$'\e[0m' C=$'\e[36m'
# plain text when NO_COLOR is set or the output is not a terminal (a log file, a pipe), like the server's log
if [ -n "${NO_COLOR:-}" ] || [ ! -t 1 ]; then G="" Y="" R="" D="" B="" X="" C=""; fi

if [ "$KIND" = cpu ] || [ "${GGML_BACKEND:-}" = CPU ] || { [ "$KIND" = cuda ] && { [ $ON_GPU = 0 ] || ! command -v nvidia-smi >/dev/null 2>&1; }; }; then mark on processor || true; fi   # HERESY 3601: the page names no card where none sings
mark model || true
PORT="${YUE2CPP_PORT:-7777}"
# songs the server renders together in one pass (YUE2CPP_BATCH): 1 on a small GPU
BATCH="${YUE2CPP_BATCH:-2}"
# HERESY 1656: one song a pass on Arc: a 16 GB Arc holds BF16 and the whole context for one; two would want 5.4 GB more of cache
[ $SYCL = 1 ] && [ -z "${YUE2CPP_BATCH:-}" ] && BATCH=1
# HERESY 3109: one song a pass on the Vulkan beta too: the card's memory is not known to us before a tester says it
[ "$KIND" = vulkan ] && [ -z "${YUE2CPP_BATCH:-}" ] && BATCH=1
# The backbone: YUE2CPP_QUANT, else the one settings.json picks (the page saves it there), else the
# first copy present. Resolved before any file is required, so a Q5_K_M-only install starts.
# HERESY 3140 (Viktor 01.12.2026: «включать нашу 4.6B модель + x3 v1 декодер основными по дефолту, а также и для тех, кто обновляется на этот
# релиз, попапя им инфо, что по умолчанию выбрана наша флагманская 4.6B модель»): the Studio's default is YuE2-RS-FTW-4.6B. Once per Studio, before
# its model is read: a settings.json that names the old default (RS-TW 2.0x0.75 or RS-FW 2.4x0.75) or none starts the 4.6B here, a model chosen
# otherwise is kept, and the page is told once (lab/default_model.py, which says what it did; user/defaults.json keeps that it did)
"$HPY" "$ROOT/lab/default_model.py" --root "$ROOT" 2>/dev/null || true
# the order a Studio that names no model starts in: lab/default_model.py's DEFAULTS (lab/test_default_model_3140.py holds the two equal)
STUDIO_DEFAULTS="RS-FTW-4.6B-Q8_0 RS-FTW-4.6B-Q6_K RS-FTW-4.6B-BF16 RS-TW-2.0x0.75-BF16 RS-TW-2.0x0.75-Q8_0 RS-TW-2.0x0.75-Q6_K RS-FW-2.4x0.75-BF16 RS-FW-2.4x0.75-Q8_0 RS-FW-2.4x0.75-Q6_K"
QUANT="${YUE2CPP_QUANT:-}"
if [ -z "$QUANT" ] && [ -f "$ROOT/settings.json" ]; then
    QUANT=$("$HPY" -c 'import json, sys; print(json.load(open(sys.argv[1])).get("model") or "")' "$ROOT/settings.json" 2>/dev/null || true)
fi
# HERESY 1794 (Viktor 25.10.2026: «2.4 ep - самый безопасный, и пусть он будет базовой моделью»): no model named, Ruach Studio's own fine-tune
# starts, its default merge at the fullest quant here (the install brings it at the backbone's); m-a-p's own when it is not here
# HERESY 2065 (Viktor 04.11.2026: «выставляй дефолтную модель в Студии — RS-TW-2.0 для среза 2.0.6. Она у нас лучшая и безопасная по силе слияния»): RS-TW 2.0x0.75 first,
# at the fullest quant here; RS-FW 2.4x0.75 where it is not (an install before the fine-tunes' repo had RS-TW), then m-a-p's own, as before
# HERESY 3140: the 4.6B before them, Q8_0 first (STUDIO_DEFAULTS)
if [ -z "$QUANT" ]; then
    for c in $STUDIO_DEFAULTS; do [ -f "$(bb "$c")" ] && { QUANT="$c"; break; }; done
fi
# HERESY 2183 (decision D13, Viktor's «yes» 05.11.2026): a model named but gone (settings.json keeps a merge deleted since) starts the Studio's default,
# RS-TW 2.0x0.75, else RS-FW 2.4x0.75, at the fullest quant here, as an install that names none; m-a-p's own only where neither is here (it went
# straight to m-a-p's own)
if [ -n "$QUANT" ] && [ ! -f "$(bb "$QUANT")" ]; then
    wanted="$QUANT"
    for c in $STUDIO_DEFAULTS; do [ -f "$(bb "$c")" ] && { QUANT="$c"; break; }; done   # HERESY 3140: the 4.6B first
    [ "$QUANT" != "$wanted" ] && echo "${Y}no $(basename "$(bb "$wanted")")${X}: using $QUANT, the Studio's default"
fi
if [ -z "$QUANT" ] || [ ! -f "$(bb "$QUANT")" ]; then
    wanted="$QUANT"; QUANT=""
    for q in BF16 Q8_0 Q6_K Q5_K_M; do [ -f "$(bb "$q")" ] && { QUANT="$q"; break; }; done
    [ -n "$wanted" ] && [ -n "$QUANT" ] && echo "${Y}no $(basename "$(bb "$wanted")")${X}: using $QUANT"
    [ -n "$QUANT" ] || QUANT="${wanted:-BF16}"      # nothing present: the check below names what is missing
fi
BIN="$ROOT/build/build/yue-server"
[ $SYCL = 1 ] && BIN="$ROOT/build/build-sycl/yue-server"
[ -n "$KIND_BIN" ] && BIN="$KIND_BIN"            # HERESY 3109: the engine engine_kind.py found for that kind
MODEL="$(bb "$QUANT")"
VAE="$RS_ENGINE_VAE/YuE2-Vae-F32.gguf"
OUTPUTS="$ROOT/outputs"
if [ ! -d "$OUTPUTS" ]; then                           # HERESY 3562: without it the count of songs below ended the start with no word (find, under pipefail)
    mkdir -p "$OUTPUTS" && echo "outputs/ was not here: made, empty; your songs will lie in it" || { echo "outputs/ is not here and cannot be made" >&2; mark fail "outputs/ is not here and cannot be made" || true; exit 1; }
fi
# HERESY 2625 (Viktor 15.11.2026: «SheetSage2 и MERT-v2-FullSong весят копейки в f32. Форсионно переводи обе модели в F32»): the F32 pair is the
# transcriber, the Q8_0 pair the lighter choice beside it (a request asks it with precision=q8); an install with one pair runs on that one
TRANSCRIBER="$RS_MISC/SheetSage2-F32.gguf"
[ -f "$TRANSCRIBER" ] && [ -f "$RS_MISC/MERT-v2-FullSong-F32.gguf" ] || TRANSCRIBER="$RS_MISC/SheetSage2-Q8_0.gguf"
[ -f "$TRANSCRIBER" ] || TRANSCRIBER="$RS_MISC/SheetSage2-F32.gguf"
SMALL=""
[ "$TRANSCRIBER" = "$RS_MISC/SheetSage2-F32.gguf" ] && [ -f "$RS_MISC/SheetSage2-Q8_0.gguf" ] && [ -f "$RS_MISC/MERT-v2-FullSong-Q8_0.gguf" ] && SMALL="$RS_MISC/SheetSage2-Q8_0.gguf"

missing=0
for f in "$BIN" "$MODEL" "$VAE"; do
    if [ ! -f "$f" ]; then
        echo "${R}missing${X} ${f#"$ROOT"/}"
        [ "$missing" = 1 ] || mark fail "missing ${f#"$ROOT"/}" || true   # HERESY 3562: the first one
        missing=1
    fi
done
if [ "$missing" = 1 ]; then
    echo "${D}build: ./build.sh --server (NVIDIA), --sycl (Intel Arc, beta) or --vulkan (AMD and other Vulkan GPUs, beta); models: tools/download-checkpoints.sh then ./convert-models.sh, or ./download-models.sh${X}"
    exit 1
fi

size() { du -hL "$1" 2>/dev/null | cut -f1 | tr -d ' '; }   # HERESY 3574: -L: a weight laid as a link has its file's size, not 0
count() { wc -l | tr -d ' '; }          # macOS pads wc's number with spaces
plural() { if [ "$1" = 1 ]; then printf '%s %s' "$1" "$2"; else printf '%s %ss' "$1" "$2"; fi; }   # plural 2 song -> 2 songs
row() { printf '  %s%-12s%s %s\n' "$C" "$1" "$X" "$2"; }
# HERESY 2306 (Viktor 10.11.2026: «прикручивай основным VAE версию 1»): our RS x3 v1 is the first decoder, so the default, when it is
# there; v2 after it; Standard still loads, the encoder's file and the decoder of the takes made with it
rsfirst=()
# 07.12.2026 (Viktor 06.12: «переобучить наш x3 v1/v2 декодер именно под FTW 4.6B v1»): RS x3 v3, x3 v1 fine-tuned for the 4.6B's latents
# (kitchen MISC/claude-arc/day-2026-12-07/x3v3), named after v1 and v2 when its file is there; v1 stays the first, the default
# 07.12.2026 (Viktor 07.12: «x3 v3 — есть прогресс, но дообучаем… с дополнительными штрафами»): RS x3 v3* as rs-x3-v3s, x3 v3 trained on
# against the k·3000/k·750 Hz lattice and the HF redrawn at each 40 ms latent frame (kitchen MISC/claude-arc/day-2026-12-07/x3v3s)
# HERESY 3326 (Viktor 08.12.2026: «x3 v3s как x3 v3.1 и x3 v3p как x3 v3.2»): the published x3_v3.1 and x3_v3.2 (Engine -> Models, part «extras»)
# as rs-x3-v3.1 and rs-x3-v3.2, after v2; rs-x3-v3 and rs-x3-v3s stay as they were, v1 the first, the default
# HERESY 3431 (Viktor 13.12.2026, his verdict: «1. U1+D256… дефолтом в Студии… 2. x3-v2 (нейтральный стабильный) 3. x3-v3.1»; on the processor «либо v2, либо v3.2»):
# the engine decodes with x3 v2 first; then v3.1, v3.2, v1. HERESY 3597 (31.12.2026): x3 v2 on every card, the chain (the lab's, over the engine take) only where it is chosen
for rs in v2 v3.1 v3.2 v1 v3 v3s; do [ -f "$RS_ENGINE_VAE/YuE2-VAE-RS-x3_$rs-F32.gguf" ] && rsfirst+=(--vae "rs-x3-$rs=$RS_ENGINE_VAE/YuE2-VAE-RS-x3_$rs-F32.gguf"); done
args=(--host 0.0.0.0 --port "$PORT" --model "$QUANT=$MODEL" "${rsfirst[@]}" --vae "standard=$VAE" --outputs "$OUTPUTS"
      --max-batch "$BATCH" --settings "$ROOT/settings.json")
# every other backbone that is present can be picked in the page (Engine -> Model); HERESY 1490: a merge's too, each by its file's
# name (YuE2-3B-IRA-Q8_0.gguf is «IRA-Q8_0»), m-a-p's own first, so a choice kept in settings.json starts again as itself; HERESY 2330: wherever
# under models/engine/ its file lies (yue2/, finetunes/<merge>/, finetunes/legacy/)
models="${B}$QUANT${X} $(size "$MODEL") ${G}starts${X}"
others=(BF16 Q8_0 Q6_K Q5_K_M)
while IFS= read -r f; do f=${f##*/}; f=${f#YuE2-3B-}; f=${f#YuE2-}; f=${f%.gguf}; [[ $f == *-* ]] && others+=("$f"); done < <(rs_backbones)   # HERESY 2660: YuE2-4.6B-X is «4.6B-X»
for q in "${others[@]}"; do
    if [ "$q" != "$QUANT" ] && [ -f "$(bb "$q")" ]; then
        args+=(--model "$q=$(bb "$q")")
        models="$models, ${B}$q${X} $(size "$(bb "$q")")"
    fi
done
# HERESY 2307 (Viktor 10.11.2026: «Из Студии… выбрасываем Legacy и 0.666 микс. В HF репо пусть остаются»): Standard and ours only
vaes="${B}standard${X}"
# HERESY 2304: our fat decoders, YuE2-VAE-RS x3 v1 and v2 (float32, 60 frames of tile context, read from the file); 2306: passed first, above
for rs in v3s v3 v1 v3.2 v3.1 v2; do   # 3431: v2 named first
    [ -f "$RS_ENGINE_VAE/YuE2-VAE-RS-x3_$rs-F32.gguf" ] && vaes="${B}rs-x3-$rs${X}, $vaes"
done
# HERESY 3597: an update that fetched nothing sings with what is here, and says so
[ -f "$RS_ENGINE_VAE/YuE2-VAE-RS-x3_v2-F32.gguf" ] || vaes="$vaes ${Y}(RS x3 v2, the Studio's decoder, is not here: the first of these decodes; Engine -> Models brings it, 0.8 GB)${X}"

# The GPU: one query for its name, memory and compute capability (NVIDIA), else what runs instead.
# Older NVIDIA cards (compute capability 7.x: RTX 20, Volta) have FP16 but no BF16 tensor cores, so BF16
# prefills and the sound stage fall back to their FP32 cores. --fp16-matmul runs those on the FP16 tensor
# cores (measured on an RTX 2070 laptop: sound stage 9.25 -> 3.4 s per step, a song 440 -> 215 s). Newer
# cards have BF16 tensor cores and older ones none, so it stays off there. YUE2CPP_FP16_MATMUL=0 keeps
# it off, =1 forces it on.
CC="" GPU_NAME="" GPU_USED="" GPU_TOTAL="" SMI_SAID=""
SMI="$(command -v nvidia-smi 2>/dev/null || true)"
if [ -z "$SMI" ] && [ -x /usr/lib/wsl/lib/nvidia-smi ]; then SMI=/usr/lib/wsl/lib/nvidia-smi; fi
if [ -n "$SMI" ]; then
    IFS=, read -r GPU_NAME GPU_USED GPU_TOTAL CC <<EOF
$("$SMI" -i "${STUDIO_GPU:-0}" --query-gpu=name,memory.used,memory.total,compute_cap --format=csv,noheader,nounits 2>/dev/null | head -1 || true)
EOF
    CC="$(printf '%s' "$CC" | tr -d ' ')"
    # HERESY 3574: a driver that does not answer says so on the same line («Failed to initialize NVML…»): its words, never a card's name
    case "${GPU_TOTAL// /}" in ""|*[!0-9]*) SMI_SAID="$GPU_NAME" GPU_NAME="" GPU_USED="" GPU_TOTAL="" CC="" ;; esac
fi
FP16_MATMUL="${YUE2CPP_FP16_MATMUL:-auto}"
why="forced by YUE2CPP_FP16_MATMUL=1"
if [ "$FP16_MATMUL" = auto ]; then
    FP16_MATMUL=0
    why="compute $CC has no BF16 tensor cores; YUE2CPP_FP16_MATMUL=0 turns it off"
    case "$KIND/$ON_GPU/$CC" in cuda/1/7.*) FP16_MATMUL=1 ;; esac   # HERESY 3109: the CUDA engine's (was: any but SYCL)
fi
[ "$FP16_MATMUL" = 1 ] && args+=(--fp16-matmul)

# The page's address as a terminal hyperlink (OSC 8) when printing to a terminal: clickable even where
# the terminal does not spot links itself. Terminals without OSC 8 show the plain address; so do logs.
# HERESY 1133: the address this machine has on its network (the first one), or 127.0.0.1 without one
LAN_IP=$(hostname -I 2>/dev/null | awk '{print $1}' || true)   # Fedora's base has no hostname, Arch's has no -I: under set -e and pipefail the start ended here (07.11, the AppImage trials)
URL="http://${LAN_IP:-127.0.0.1}:$PORT"
TTY=0; [ -t 1 ] && TTY=1      # tested here: inside $(...) stdout is a pipe
link() { if [ "$TTY" = 1 ]; then printf '\e]8;;%s\e\\%s\e]8;;\e\\' "$1" "$1"; else printf '%s' "$1"; fi; }
echo "${B}Ruach Studio $(cat "$ROOT/VERSION" 2>/dev/null || echo "?")${X} · $(basename "$ROOT")  ${G}$(link "$URL")${X}"   # HERESY 1136
# HERESY 1433 (Viktor: «пропиши жирно, чтобы юзеры знали, на какой порт коннектиться»): the port said on its own, bold
echo "${B}The Studio's port: $PORT${X}  ${D}·${X} this machine: ${G}$(link "http://127.0.0.1:$PORT")${X}  ${D}·${X} your network: ${G}$(link "$URL")${X}"
[ -n "$GUARD_SAY" ] && echo "${Y}guard${X} $GUARD_SAY"
[ -n "$KIND_SAY" ] && echo "${Y}engine${X} $KIND_SAY"      # HERESY 3109: why this engine, when it is not the plain one
if [ $SYCL = 1 ]; then
    ARC=$(sycl-ls 2>/dev/null | grep -m1 '^\[level_zero:gpu\]' | sed -E 's/.*Level-Zero[^,]*, //; s/ [0-9]+\.[0-9.]+ \[.*//' || true)
    row gpu "${B}${ARC:-an Intel GPU}${X} ${D}· SYCL, Intel Arc (beta, no guarantees)${X}"
elif [ "$KIND" = vulkan ] && [ "$ON_GPU" = 1 ]; then          # HERESY 3109: issue #19, the beta a tester reports from
    row gpu "${B}${KIND_GPU:-no Vulkan GPU seen: the processor}${X} ${D}· Vulkan (beta, no guarantees; reports to github.com/igrbible/Ruach_Studio/issues/19)${X}"
    if [ "$AMD_NEW" = 1 ]; then row "" "${Y}AMD's new paths are on${X} ${D}(experimental; Engine → Hardware → GPUs turns them off)${X}"; fi   # HERESY 3540
elif [ -n "$GPU_NAME" ] && [ "$ON_GPU" = 1 ]; then
    row gpu "${B}$(printf '%s' "$GPU_NAME" | sed 's/^ *//')${X} ${D}·${X} $(awk -v u="$GPU_USED" -v t="$GPU_TOTAL" 'BEGIN { printf "%.1f of %.1f GiB in use", u / 1024, t / 1024 }') ${D}· compute $CC${X}"
elif [ "$ON_GPU" = 0 ] && { [ -n "$GPU_NAME" ] || [ -n "$SMI_SAID" ]; }; then
    row gpu "${Y}hidden${X}: this run uses the CPU ${D}(GGML_BACKEND=CPU or an empty CUDA_VISIBLE_DEVICES)${X}"
elif [ "$(uname -s)" = Darwin ]; then
    row gpu "Apple GPU (Metal) ${D}· memory shared with macOS${X}"
elif [ -n "$SMI_SAID" ]; then
    row gpu "${Y}NVIDIA's driver does not answer${X}: $SMI_SAID ${D}· what the engine computes on, its own lines below say${X}"
else
    row gpu "${Y}no NVIDIA GPU found${X}: runs on the CPU ${D}(slow)${X}"
fi
if [ "$FP16_MATMUL" = 1 ]; then
    row matmul "${G}FP16 tensor cores${X} ${D}($why)${X}"
fi
row backbones "$models  ${D}(the Engine page picks; settings.json remembers)${X}"
row vaes "$vaes"
LORAS="$ROOT/loras"
if [ -d "$LORAS" ]; then
    args+=(--loras "$LORAS")
    row loras "${B}$(find -L "$LORAS" -name '*.safetensors' -not -path '*/.*' 2>/dev/null | count)${X} files in ${B}$(find -L "$LORAS" -mindepth 1 -maxdepth 1 -type d -not -name '.*' 2>/dev/null | count)${X} folders ${D}· $(du -shL "$LORAS" 2>/dev/null | cut -f1 | tr -d ' ') · loras/: files, folders or links${X}"
fi
# HERESY 1449 (Viktor 15.10.2026: «Нахер убирай это слайдерное говно из нашей Студии»): no voice and genre sliders any more;
# their wave lives on in the LoRAs'
nsongs=$(find "$OUTPUTS" -mindepth 1 -maxdepth 1 -type d 2>/dev/null | count)
row library "${B}$nsongs${X} $([ "$nsongs" = 1 ] && echo song || echo songs) ${D}· $(du -shH "$OUTPUTS" 2>/dev/null | cut -f1 | tr -d ' ') in ${OUTPUTS#"$ROOT"/}/${X}"
# HERESY 1610: the engine reads SheetSage2's head with MERT-v2-FullSong of the same kind beside it (1604); an older install's SheetSage2
# file held both in one (957 MB as Q8_0, 2.7 GB as F32, against the head's 106 and 229 MB): passed on, it would fail on the first cover
MERT="$RS_MISC/MERT-v2-FullSong-${TRANSCRIBER##*-}"
if [ -f "$TRANSCRIBER" ] && [ -f "$MERT" ] && [ "$(wc -c < "$TRANSCRIBER" | tr -d ' ')" -lt 500000000 ]; then
    args+=(--transcriber "$TRANSCRIBER")
    row transcriber "$(basename "$TRANSCRIBER") ${D}· $(size "$TRANSCRIBER"), MERT beside it $(size "$MERT") · covers from a recording${X}"
    if [ -n "$SMALL" ]; then                          # HERESY 2625: the lighter pair, asked per request
        args+=(--transcriber-small "$SMALL")
        row "" "${D}$(basename "$SMALL") · $(size "$SMALL"), MERT $(size "$RS_MISC/MERT-v2-FullSong-Q8_0.gguf") · the lighter choice${X}"
    fi
    # HERESY 2328: anime-song's SheetSage2-Refined, the second transcriber, an overlay on SheetSage2's GGUF beside it
    REFINED="$RS_MISC/SheetSage2-Refined-F16.gguf"
    if [ -f "$REFINED" ]; then
        args+=(--transcriber-refined "$REFINED")
        row refined "$(basename "$REFINED") ${D}· $(size "$REFINED") · the second transcriber, on $(basename "$( [ -f "$RS_MISC/SheetSage2-F32.gguf" ] && echo "$RS_MISC/SheetSage2-F32.gguf" || echo "$TRANSCRIBER")")${X}"
    fi
elif [ -f "$TRANSCRIBER" ]; then
    row transcriber "${Y}an older one${X} ${D}(this engine reads SheetSage2's head with MERT-v2-FullSong beside it; covers from a recording are off):${X} ./download-models.sh --transcriber"
else
    row transcriber "${Y}not downloaded${X} ${D}(covers from a recording are off)${X}"
fi
if [ -f "$ROOT/settings.json" ]; then
    engine=$("$HPY" -c '
import json, sys
s = json.load(open(sys.argv[1]))
seq = s.get("max_seq") or 0
print("models " + ("kept loaded" if s.get("keep_loaded") else "unloaded after each song"),
      "context " + ("whole" if not seq else f"{seq:,}"), "VAE tiles " + str(s.get("vae_core", 512)), sep=" · ")' "$ROOT/settings.json" 2>/dev/null || true)
    row engine "${engine:-${Y}settings.json unreadable${X}} ${D}· up to $(plural "$BATCH" song) per pass${X}"
else
    row engine "defaults ${D}(no settings.json yet: the Engine page saves one) · up to $(plural "$BATCH" song) per pass${X}"
fi
echo "  ${D}Ctrl-C to stop · NO_COLOR=1 for a plain log${X}"

cd "$ROOT"
# HERESY 1130: the server reads the page from disk at every load; built here when it is missing or older than its sources
export RUACH_PAGE="$ROOT/build/tools/public/index.html"
if [ ! -s "$RUACH_PAGE" ] || [ -n "$(find "$ROOT/build/tools/console" "$ROOT/heresy/examples" -type f -newer "$RUACH_PAGE" 2>/dev/null | head -1)" ]; then
  mark page || true
  NO_COLOR=1 "$ROOT/build.sh" --no-restart >/dev/null 2>&1 || echo "the page could not be built: ./build.sh says why" >&2
fi
if [ -n "${YUE2CPP_DRY_RUN:-}" ]; then
    printf '%q ' "$BIN" "${args[@]}" "$@"; echo
    exit 0
fi
mark engine "$QUANT $(du -hL "$MODEL" 2>/dev/null | cut -f1 | tr -d " ")" || true
exec "$BIN" "${args[@]}" "$@"
