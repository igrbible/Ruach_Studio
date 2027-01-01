#!/bin/bash
# HERESY · fetch-heresy.sh — every weight and clone Ruach Studio needs beyond the Kit's download-models.sh.
#
#   heresy/fetch-heresy.sh --check     say what is here and what is missing, download nothing
#   heresy/fetch-heresy.sh             fetch what is missing; what is here stays as it is
#   heresy/fetch-heresy.sh --replace   also fetch the pinned copy over one that is here but differs
#   heresy/fetch-heresy.sh --writer quality|compact [--yes]
#                                      also the Studio's writer (Qwopus3.5-9B-v3 as GGUF, HERESY 1811), asked first with its size;
#                                      it runs through llama.cpp's llama-server (vendor/llama.cpp, cloned here, built by launcher/extras.sh)
#   heresy/fetch-heresy.sh --listener Q8_0|Q5_K_M|Q4_K_M|bf16 [--yes]
#                                      also the style listener (Qwen2.5-Omni-7B), asked first with its size;
#                                      GGUF ones run through llama.cpp (vendor/llama.cpp, cloned here, built by you)
#   heresy/fetch-heresy.sh --artwork [--artwork-q8] [--yes]
#                                      also the artwork's models (HERESY 1120, 1167), asked first with their size: the
#                                      the covers' helpers: the prompt writer and the content filter (HERESY 1428: Krea 2 gone;
#                                      the painters are --qwen's), streamed
#                                      from RAM below; 1405: SDXL gone), from our models repo; the prompt writer (Qwen3-4B)
#   heresy/fetch-heresy.sh --qwen 2512-q4|2512-q6|2.1[,…] [--yes]
#                                      HERESY 1323: also the Artist's Qwen painters, each asked first with its size:
#                                      Qwen-Image-2512 with Lightning (Apache-2.0; Q4_K_M from a 16 GB card, Q6_K from 24)
#                                      and Qwen-Image-2.1 (Qwen's research licence: not for commercial use, the question says so)
#   heresy/fetch-heresy.sh --qwen-fine jibmix-v6|intorealism-v1|real-v2|base-fp8[,…] [--yes]
#                                      HERESY 1347: also an fp8 fine-tune of Qwen-Image-2512 from our models repo (a card of
#                                      24 GB), with 2512's own parts and Lightning when they are not here; shared there by
#                                      their authors' leave (Civitai: share and sell)
#   heresy/fetch-heresy.sh --art-loras all [--yes]
#                                      HERESY 1347: also the Artist's adapters whose authors let them be shared (ten, 7.5 GB)
#   heresy/fetch-heresy.sh --trainer bf16|int8|ftw-bf16 [--yes]
#                                      also the base for the Studio's own LoRA trainer (lab/trainer), asked first
#                                      with its size; bf16 trains on unquantized weights, int8 on a smaller card;
#                                      HERESY 3277: ftw-bf16 the 4.6B's own trainer file, for adapters made on YuE2-RS-FTW-4.6B
#   heresy/fetch-heresy.sh --backbone BF16|Q8_0|Q6_K|Q5_K_M [--yes]
#                                      also another YuE2 backbone beside the one the install took for the card, asked
#                                      first with its size (HERESY 1285: BF16 where a 16 GB card took Q8_0)
#   heresy/fetch-heresy.sh --ira BF16|Q8_0|Q6_K [--yes]
#                                      HERESY 1490: also the IRA merge (YuE2-3B with Mothersuperior's Instrumental and Real Audio
#                                      folded in, goldhub/YuE2-3B-Ruach_Studio-IRA-Merge) beside m-a-p's backbones, asked first
#   heresy/fetch-heresy.sh --irae IRAE|IRAEv2|IRAEv3|IRAE-IR|IRAE-IRv2-BF16|Q8_0|Q6_K [--yes]   (HERESY 1708: IRAE-IR, IRAE-IRv2)
#                                      HERESY 1689: also an IRAE merge (IRA with monsterovich's Epic Trailer on top), from the same repo
#   heresy/fetch-heresy.sh --fw 2.4x0.75-BF16|Q8_0|Q6_K [--yes]   (and 0.7x0.75, 1.5x0.75, 3.4x0.7, 3.4x0.75, 4.0x0.65, 4.0x0.7)
#                                      HERESY 1794: also a merge of Ruach Studio's own fine-tune, from goldhub/YuE2-RS-Finetunes;
#                                      2.4x0.75, the safest of the First Wave, comes with the install as the part «fw» only where the
#                                      repo has no RS-TW 2.0x0.75 at its pin yet (HERESY 2065, 2074: that is the default the part brings)
#   heresy/fetch-heresy.sh --ftw Q8_0|Q6_K|BF16 [--yes]
#                                      HERESY 3140: YuE2-RS-FTW-4.6B, the Studio's default from 2.1.0 (Q8_0; Q6_K for a smaller card; BF16 the
#                                      whole), from its own repo goldhub/YuE2-RS-FTW-4.6B at its pin into models/engine/yue2/, asked first with
#                                      its size; the part «fw» brings it at the card's quant once its repo is pinned (RS-TW 2.0x0.75 until then)
#   heresy/fetch-heresy.sh --tw 2.0x0.75-BF16|Q8_0|Q6_K [--yes]   (and 2.0x0.9)
#                                      HERESY 2071: also a merge of RS-TW, the Tsunami Wave, trained on RS-FW 2.4x0.75 and folded back into
#                                      it at epoch 2.0: x0.75 the safe balance, x0.9 the boldest; from the same repo, asked first with its size
#   heresy/fetch-heresy.sh --only decoder,extras,whisper,transcriber,stems,stemmers,upscale,loras,fw   (stemmers: HERESY 3085)
#                                      HERESY 1289: those parts of what the install brings, the others left alone; with
#                                      none, only what the options above ask for (the Engine's Models card fetches so)
#
# The LoRAs come too: the Kit's library (tools/download-loras.sh, 11 adapters from 8 repos) and the Studio's own
# (heresy/fetch-ruach-loras.py: six voices, the duduk and the shofar), under the names the 💎 sets' takes use.
#
# Hugging Face repos come at the revisions in heresy/hf-revisions.txt (the Kit's tools/hf-revisions.txt
# for those it pins too), through the Kit's own pinned downloader (tools/hf-env.sh, in .venv), and
# count as here only when every file has the pinned revision's size (tools/hf_expect.py): a downloader
# that says "done" is not proof, and neither is one file being there.
# The extra decoders are ours, YuE2-VAE-RS x3 v1 and v2, from goldhub/YuE2-RS-Finetunes, VAE-RS/ (HERESY 2329; Legacy and Blend no more, 2307; public since 11.11.2026).
# HERESY 1445 (Viktor 14.10.2026: «Лучше всё тянуть Студии из одного репо, чем бегать по всему инету»): every weight v2 holds comes
# from v2 at its pin, the same files byte for byte as their authors publish them (checked against each author's repo at its pin):
# Whisper, UniverSR, the listener's GGUFs, the Artist's helpers and painters, the Trainer's base, the Studio's own adapters. From
# their authors still: the stems' models (audio-separator reads its own list beside them), the Kit's library of adapters (its own
# downloader; three of them carry no licence to copy), Qwen2.5-Omni-7B whole (the listener at bf16), and the code cloned from git.
# Needs: python3, git, the lab venv for audio-separator (lab/install-venv.sh), ~8 GB of disk.
set -u
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
MODE=fetch; LISTENER=""; TRAINER=""; ARTWORK=0; ARTQ8=0; YES=0; BACKBONE=""; ONLY=""; QWEN=""; QFINE=""; ARTLORAS=""; IRA=""; IRAE=""; FW=""; TW=""; FTW=""; WRITER=""; MUSC=""; H3=""; UPSCALER=""; FLASHSR=""; NARRATOR=""; REFINED=""   # HERESY 1794: FW; 2071: TW; 3140: FTW; 1811: WRITER; 1834; 1867: H3: MUSC; 1876a: UPSCALER; 1984: FLASHSR; 2374: NARRATOR; 2388: REFINED
while [ $# -gt 0 ]; do
  case "$1" in
    --check) MODE=check ;; --replace) MODE=replace ;; --yes) YES=1 ;;
    --listener) LISTENER="${2:-}"; shift ;;
    --trainer) TRAINER="${2:-}"; shift ;;
    --backbone) BACKBONE="${2:-}"; shift ;;
    --ira) IRA="${2:-}"; shift ;;                   # HERESY 1490
    --irae) IRAE="${2:-}"; shift ;;                 # HERESY 1689
    --fw) FW="${2:-}"; shift ;;                     # HERESY 1794
    --tw) TW="${2:-}"; shift ;;                     # HERESY 2071
    --ftw) FTW="${2:-}"; shift ;;                   # HERESY 3140
    --writer) WRITER="${2:-}"; shift ;;             # HERESY 1811
    --muscriptor) MUSC="${2:-}"; shift ;;           # HERESY 1834
    --h3) H3="${2:-int8}"; shift ;;                 # HERESY 1867
    --upscaler) UPSCALER="${2:-7b}"; shift ;;       # HERESY 1876a
    --flashsr) FLASHSR="${2:-all}"; shift ;;        # HERESY 1984
    --narrator) NARRATOR="${2:-Q4_K}"; shift ;;     # HERESY 2374
    --higgs) echo "${R}--higgs: Higgs TTS 3 was taken out of the Studio on 28.11.2026; the Narrator reads with Drama 3 (--narrator)${X}"; exit 2 ;;   # HERESY 3094 (Viktor 28.11.2026: «Higgs снимай из Студии полностью»)
    --refined) REFINED="${2:-F16}"; shift ;;        # HERESY 2388
    --only) ONLY=",${2:-},"; shift ;;
    --artwork) ARTWORK=1 ;;
    --artwork-q8) ARTWORK=1; ARTQ8=1 ;;
    --qwen) QWEN="${2:-}"; shift ;;
    --qwen-fine) QFINE="${2:-}"; shift ;;           # HERESY 1347
    --art-loras) ARTLORAS="${2:-all}"; shift ;;
    *) echo "--check, --replace, --h3 int8|all|bf16, --upscaler 3b|7b|all, --muscriptor small|medium|large, --flashsr all, --narrator Q4_K|Q6_K|Q8_0, --refined F16, --writer quality|compact, --listener Q8_0|Q5_K_M|Q4_K_M|bf16, --trainer bf16|int8|ftw-bf16, --backbone BF16|Q8_0|Q6_K|Q5_K_M, --ira BF16|Q8_0|Q6_K, --irae IRAE|IRAEv2|IRAEv3-BF16|Q8_0|Q6_K, --fw 2.4x0.75-BF16|Q8_0|Q6_K (and 0.7x0.75, 1.5x0.75, 3.4x0.7, 3.4x0.75, 4.0x0.65, 4.0x0.7), --tw 2.0x0.75-BF16|Q8_0|Q6_K (and 2.0x0.9), --ftw Q8_0|Q6_K|BF16, --artwork, --artwork-q8, --qwen 2512-q4|2512-q6|2.1, --qwen-fine jibmix-v6|intorealism-v1|real-v2|base-fp8, --art-loras all, --only decoder,extras,whisper,stems,upscale,loras|none, --yes"; exit 2 ;;
  esac
  shift
done
# HERESY 2934: a Python environment made on Windows keeps its programs in Scripts\ with .exe (as tools/hf-env.sh reads it, 2924)
venv_exe() { if [ -x "$ROOT/$1/bin/$2" ] || [ ! -e "$ROOT/$1/Scripts/$2.exe" ]; then echo "$ROOT/$1/bin/$2"; else echo "$ROOT/$1/Scripts/$2.exe"; fi; }
case "$(uname -s 2>/dev/null)" in MINGW*|MSYS*|CYGWIN*) ON_WIN=1 ;; *) ON_WIN=0 ;; esac
# HERESY 2992: the native programs the Windows package builds beside the engine (windows.yml's natives job), as the twin says them
BESIDE="(beside the engine, engine\\cuda and engine\\cpu)"
NO_NATIVE="(the Windows package brings it beside the engine, engine\\cuda and engine\\cpu; one made without it does not carry it"
native_here() { local n="$1" k; shift; for k in "$@"; do [ -f "$ROOT/engine/$k/$n.exe" ] && return 0; done; return 1; }
ART_ENV_HOW="lab/install-venv.sh --art"; [ $ON_WIN = 1 ] && ART_ENV_HOW="which the Windows install does not make yet: the Artist paints on Linux for now"
# HERESY 3472 (kagefu, #42): audio-separator run by the venv's own Python, never by its launcher (.venv\Scripts\audio-separator.exe is uv's
# trampoline, which keeps the path of the python.exe it was made beside: «uv trampoline failed to canonicalize script path» once the install
# moved or was unpacked elsewhere; 3429's case of hf.exe). SEP_PY is that Python; SEP the module's entry, run by it
SEP_PY="$(venv_exe .venv python)"
SEP=(-c 'import sys; from audio_separator.utils.cli import main; sys.argv[0] = "audio-separator"; sys.exit(main())')
sep_ready() { [ -x "$SEP_PY" ] && "$SEP_PY" -c 'import importlib.util, sys; sys.exit(importlib.util.find_spec("audio_separator") is None)' 2>/dev/null; }
PINS="$ROOT/heresy/hf-revisions.txt"
G=$'\e[1;32m' Y=$'\e[1;33m' R=$'\e[1;31m' D=$'\e[2m' X=$'\e[0m'
if [ -n "${NO_COLOR:-}" ] || [ ! -t 1 ]; then G="" Y="" R="" D="" X=""; fi
have=0; odd=0; got=0; miss=0; failed=0; unknown=0

say_here() { echo "${G}here${X}      $1 ${D}$2${X}"; have=$((have+1)); note here "$1" "$2"; }
say_odd()  { echo "${Y}differs${X}   $1 ${D}$2${X}"; odd=$((odd+1)); note differs "$1" "$2"; }
say_miss() { echo "${Y}missing${X}   $1 ${D}$2${X}"; miss=$((miss+1)); note missing "$1" "$2"; }
say_got()  { echo "${G}fetched${X}   $1 ${D}$2${X}"; got=$((got+1)); note fetched "$1" "$2"; }
say_unknown() { echo "${Y}unknown${X}   $1 ${D}$2${X}"; unknown=$((unknown+1)); note unknown "$1" "$2"; }
say_opt()  { echo "${D}optional${X}  $1 ${D}$2${X}"; note missing "$1" "$2"; }   # HERESY 3207: not here and not promised: listed (its part's Fetch brings it), not counted
say_fail() { echo "${R}failed${X}    $1 ${D}$2${X}"; failed=$((failed+1)); note failed "$1" "$2"; }

# HERESY 1285 (Viktor 09.10.2026, his first install through Pinokio: «Некоторые вещи не скачались. Смотри в логе»): a download
# that fails says why (the downloader's last words, not only «failed»), and is tried once more after half a minute: a burst of
# requests earns a 429 from Hugging Face, and on his laptop every repo after the sliders' thousand files failed at once
mkdir -p "$ROOT/tmp"; LOG="$ROOT/tmp/fetch-heresy.last.log"

# HERESY 1289 (Viktor 10.10.2026: «И нужно в Engine добавить докачку моделей и LoRA»): each part of what the install brings says
# its name for --only; a whole run (an install's too) keeps its verdicts in tmp/fetch-heresy.list, a line each (the verdict, what,
# its words, tab-separated; a part's line starts with ##), put in place only when the run is over: the Engine's Models card shows
# the last whole run at once, asking no one, and fetches a part at a time
want() { [ -z "$ONLY" ] || [[ "$ONLY" == *",$1,"* ]]; }
LIST=""; [ -z "$ONLY" ] && LIST="$ROOT/tmp/fetch-heresy.list.part" && : >"$LIST"
note() { [ -n "$LIST" ] && printf '%s\t%s\t%s\n' "$1" "$2" "$3" >>"$LIST"; return 0; }
part() { echo; echo "$2 ${D}(--only $1)${X}"; note "##" "$1" "$2"; }    # a part of what the install brings
asked() { echo; echo "$2"; note "##" "$1" "$2"; }                         # what an option asks for
why() { grep -av "^[[:space:]]*$" "$LOG" 2>/dev/null | grep -aviE "it/s|%\||Fetching [0-9]+ files|Download complete|Moving file|Downloading" \
  | grep -avE ": line [0-9]+: +[0-9]+ (Killed|Terminated|Segmentation fault|Aborted|Bus error)" | tail -2 | tr '\n' ' ' | cut -c1-260; }   # not bash's own job line (3241)
# HERESY 3241 (the 2.1.0 soak's leftover): a downloader stopped from outside (a signal, 128+N here; the guard's own «was stopped from outside»)
# is not a failure to try again: «failed once ()» with nothing in it, and a second try half a minute on, came before the lab's «stopped» line.
# The run stops as its downloader was stopped (SIGTERM on itself), so the lab reads a signal and says «stopped» once; a failure of the
# downloader's own says why, or its exit status when it said nothing. A stop is HUP, INT or TERM (128+1, 2, 15: a closed terminal, Ctrl+C, the lab
# or systemd ending the run); a downloader the kernel killed for memory (SIGKILL, 137) or that crashed (SIGSEGV, 139) failed: said and tried again
stopped_out() {   # stopped_out RC: true when that exit was a stop from outside
  [ "$1" != 0 ] || return 1
  case $1 in 129|130|143) return 0 ;; esac
  grep -aqE "was stopped from outside \((exit -1|signal (1|2|15))\)" "$LOG" 2>/dev/null
}
attempt() {   # attempt CMD…: run it into $LOG (bash's own «Terminated» for it there too, not among the run's words); a stop ends the run
  local rc
  { "$@" >"$LOG" 2>&1; } 2>>"$LOG"; rc=$?
  if stopped_out $rc; then trap - TERM; kill -TERM $$; exit $rc; fi
  return $rc
}
again() {   # again CMD…: run into $LOG; once more after 30 s when it fails
  local rc w
  attempt "$@" && return 0
  rc=$?; w=$(why | sed 's/ *$//')
  [ -z "$w" ] && [ "$rc" -gt 128 ] && [ "$rc" -lt 160 ] && w="killed by signal $((rc - 128)), it said nothing"   # SIGKILL: the memory killer
  echo "${D}          failed once (${w:-exit $rc, it said nothing}); once more in ${FETCH_AGAIN_WAIT:-30} s${X}"
  sleep "${FETCH_AGAIN_WAIT:-30}"
  attempt "$@"
}
# the second channel (Viktor 21.11.2026, tools/hf_channels.py): a file Hugging Face did not give, delivered by another channel and held to the same
# SHA-256, says which channel gave it on a «via» line of the guard's; that line is shown here, not left in $LOG (nothing shows when Hugging Face gave all)
vias() { grep -a '^via ' "$LOG" 2>/dev/null | sed 's/^/          /'; return 0; }

# the Kit's machinery: pinned downloader, caches in tmp/, hf_complete (sizes against the pinned list)
# --check downloads no weights; it may cache a pinned revision's file list in tmp/hf/expect (a few KB)
# shellcheck source=../tools/hf-env.sh
source "$ROOT/tools/hf-env.sh"
# shellcheck source=../root/launcher/paths.sh
source "$ROOT/launcher/paths.sh"   # HERESY 2330: every weight's place (lab/paths.py's twin)
pin() {   # ours first, then the Kit's; "main" when neither pins it (said aloud below)
  [ -n "${PIN_AS:-}" ] && { echo "$PIN_AS"; return; }   # HERESY 2374: a part pinned on its own line (REPO#part), the repo's other files at theirs
  local r=""; [ -f "$PINS" ] && r=$(awk -v k="$1" '$1 == k {print $2; exit}' "$PINS")
  [ -n "$r" ] && { echo "$r"; return; }
  hf_rev "$1"
}

# --- a Hugging Face repo into a folder:  hf_repo REPO DIR [hf_expect options]
hf_repo() {
  local repo=$1 dir=$2; shift 2
  local rev; rev=$(pin "$repo")
  local tag="($repo @ ${rev:0:7})"; [ "$rev" = main ] && tag="($repo @ main: not pinned)"
  local state=missing rc
  if [ -d "$dir" ] && [ -n "$(ls -A "$dir" 2>/dev/null)" ]; then
    hf_complete "$repo" "$rev" "$dir" "$@" >/dev/null 2>&1; rc=$?
    # 0 complete · 1 something differs · 2 the expected list could not be read (offline): not a verdict
    case $rc in 0) state=here ;; 1) state=differs ;; *) state=unknown ;; esac
    # HERESY 1285: a folder our own download began at this very revision is unfinished, not someone's other copy: it goes on
    # (the downloader keeps each file's revision under .cache/huggingface/download)
    [ "$state" = differs ] && grep -rqs -- "$rev" "$dir/.cache/huggingface/download" && state=partial
  fi
  case "$state:$MODE" in
    here:*)        say_here "$dir" "$tag"; return ;;
    unknown:*)     say_unknown "$dir" "$tag — the pinned file list could not be read (offline?); kept"; return ;;
    differs:check|differs:fetch) say_odd "$dir" "$tag — kept; not the pinned copy (--replace fetches it)"; return ;;
    missing:check) say_miss "$dir" "$tag"; return ;;
    partial:check) say_miss "$dir" "$tag — unfinished: a fetch goes on from there"; return ;;
  esac
  hf_ready >/dev/null || { say_fail "$dir" "(the pinned downloader would not install: tools/hf-env.sh)"; return; }
  if [ "$state" = differs ]; then          # --replace: the old copy steps aside whole, nothing of it mixes in
    local aside="$ROOT/tmp/replaced/$(basename "$dir").$(date +%Y%m%d-%H%M%S)"
    mkdir -p "$ROOT/tmp/replaced" && mv "$dir" "$aside" && echo "${D}          the old copy → ${aside#"$ROOT"/} (delete it when the new one works)${X}"
  fi
  mkdir -p "$dir"
  again hf_guarded download --quiet "$repo" --revision "$rev" --local-dir "$dir" "$@"   # HERESY 2380: the triple guard (tools/hf_guard.py)
  vias
  if hf_complete "$repo" "$rev" "$dir" "$@" >/dev/null 2>&1; then say_got "$dir" "$tag"; else say_fail "$dir" "$tag: $(why)"; fi
}

# --- files of a repo laid out as the Studio's own folders, straight into place:  hf_into WHAT REPO INCLUDE…
# HERESY 1290: what is missing comes (the downloader keeps a file that matches the pin, by its SHA-256); a file here that differs
# from the pin is kept, as hf_repo keeps a folder (--replace sets it aside into tmp/replaced/ and fetches the pinned one)
# HERESY 2330 (Viktor 10.11.2026: «упаковать под основную папку Models со своими поддиректориями»): the models repo keeps 2.0.6's layout
# (the artwork, checkpoints and flat models folders: paths: 2.0.6); its files land in models/<room>/ by lab/paths.py's map (launcher/paths.sh). The check reads
# them where they land (hf_expect.py --strip: the repo's prefix off, the room's folder as the dir), the download goes into models/.incoming/
# (the downloader's own records stay there, so a cut-short file goes on) and each file whole is put in its place by a rename.
# The patterns of one call land in one folder (hf_place); a pattern the map does not know is a failure said, never a guess.
hf_place() {   # hf_place INCLUDE…: "STRIP<TAB>DIR" of the first; status 1 when one of them lands elsewhere or nowhere
  local p first; first=$(rs_hf_place "$1") || return 1
  for p in "$@"; do [ "$(rs_hf_place "$p")" = "$first" ] || { echo "$p lands elsewhere than $1" >&2; return 1; }; done
  printf '%s\n' "$first"
}
hf_here() {    # hf_here REPO INCLUDE…: hf_complete where the map puts them (quiet; its status)
  local repo=$1 place; shift; place=$(hf_place "$@") || return 2
  hf_complete "$repo" "$(pin "$repo")" "$ROOT/${place#*$'\t'}" --strip "${place%%$'\t'*}" --include "$@" >/dev/null 2>&1
}
settle() {     # settle INCLUDE…: every whole file models/.incoming/ holds that an include names, renamed into its room
  local f rel p new
  while IFS= read -r -d '' f; do
    rel=${f#"$RS_INCOMING"/}
    for p in "$@"; do
      # shellcheck disable=SC2053
      if [[ $rel == $p ]]; then
        new=$(rs_new_of "$rel") || continue
        mkdir -p "$(dirname "$ROOT/$new")" && mv -f "$f" "$ROOT/$new"
        break
      fi
    done
  done < <(find "$RS_INCOMING" \( -path "$RS_INCOMING/.cache" -o -path "$RS_INCOMING/.ruach-part" \) -prune -o -type f -print0 2>/dev/null)   # 2380: never the guard's part
  find "$RS_INCOMING" -mindepth 1 -type d -empty -not -path "$RS_INCOMING/.cache*" -delete 2>/dev/null   # its folders, emptied
  return 0
}
hf_into() {
  local what=$1 repo=$2 rev out rc wrong place strip dir; shift 2; rev=$(pin "$repo")   # wrong, not odd: say_odd counts in the global odd
  local tag="($repo @ ${rev:0:7})"; [ "$rev" = main ] && tag="($repo @ main: not pinned)"
  # HERESY 3460 (kagefu, #42): the map's words on stderr never into the data (they went into STRIP, and every file of a group was looked for
  # under a doubled prefix: «N problem(s) in N expected file(s)»); asked again for them only when the map fails
  place=$(hf_place "$@" 2>/dev/null) || { place=$(hf_place "$@" 2>&1 >/dev/null); say_fail "$what" "$tag: lab/paths.py's map: ${place:-no place for $1}"; return; }
  strip=${place%%$'\t'*}; dir="$ROOT/${place#*$'\t'}"
  out=$(hf_complete "$repo" "$rev" "$dir" --strip "$strip" --include "$@" 2>&1); rc=$?
  case $rc in
    0) say_here "$what" "$tag"; return ;;
    2) say_unknown "$what" "$tag — the pinned file list could not be read (offline?)"; return ;;
  esac
  wrong=$(printf '%s\n' "$out" | sed -n 's/^[[:space:]]*\(.*\): [0-9]* bytes, expected [0-9]* (incomplete or wrong)$/\1/p')
  if [ $MODE = check ] && [ -n "${OPTIONAL:-}" ]; then say_opt "$what" "$tag: not here, optional: $OPTIONAL"; return; fi   # HERESY 3207
  if [ $MODE = check ]; then say_miss "$what" "$tag: $(printf '%s\n' "$out" | head -1 | sed 's/^[^:]*: //')"; return; fi
  if [ -n "$wrong" ] && [ $MODE != replace ]; then
    say_odd "$what" "$tag — kept: $(printf '%s\n' "$wrong" | wc -l | tr -d ' ') here differ from the pin, the first $(printf '%s\n' "$wrong" | head -1) (--replace fetches them)"
    return
  fi
  if [ -n "$wrong" ]; then
    local aside="$ROOT/tmp/replaced/$(date +%Y%m%d-%H%M%S)" f
    while IFS= read -r f; do mkdir -p "$aside/$(dirname "$f")" && mv "$dir/$f" "$aside/$f"; done <<< "$wrong"
    echo "${D}          the old copies → ${aside#"$ROOT"/} (delete them when the new ones work)${X}"
  fi
  hf_ready >/dev/null || { say_fail "$what" "(the pinned downloader would not install: tools/hf-env.sh)"; return; }
  # HERESY 1445 (Viktor 14.10.2026: «пользователь волен переименовать скачанное»): only what the check named missing or wrong is
  # fetched, by its own path: one adapter missing no longer brings again the nine here under names or in folders of the user's own
  # (found by their content). A check that names more than it shows («… and N more») fetches the whole pattern, as before.
  # HERESY 2330: the check names them without the repo's prefix: it goes back on for the download
  local need inc=("$@")
  need=$( { printf '%s\n' "$out" | sed -n 's/^[[:space:]]*\(.*\): missing$/\1/p'; printf '%s\n' "$wrong"; } | sed '/^$/d' | while IFS= read -r l; do printf '%s%s\n' "$strip" "$l"; done)   # 3460: the prefix as text, not as a sed program
  printf '%s\n' "$out" | grep -q '\.\.\. and [0-9]* more' && need=""
  if [ -n "$need" ]; then inc=(); while IFS= read -r l; do inc+=("$l"); done <<< "$need"; fi   # 3460: no mapfile in bash 3.2 (macOS)
  mkdir -p "$RS_INCOMING"
  # HERESY 2380 (Viktor 11.11.2026: «Тройного сторожа на выгрузках и скачиваниях моделей»): each file into .incoming only at the pin, of the pinned size
  # and with our manifest's SHA-256; settle moves what this call asked for, so nothing older lying in .incoming replaces a file of a room
  again hf_guarded download --quiet "$repo" --revision "$rev" --local-dir "$RS_INCOMING" --include "${inc[@]}"
  vias
  settle "${inc[@]}"
  if hf_complete "$repo" "$rev" "$dir" --strip "$strip" --include "$@" >/dev/null 2>&1; then say_got "$what" "$tag"; else say_fail "$what" "$tag: $(why)"; fi
}

# --- files of a repo into a folder that may hold others (a second quant beside the first):  hf_into_at WHAT REPO DIR INCLUDE…
# HERESY 1323: as hf_into, at DIR: hf_repo would call a folder with a file missing «not the pinned copy» and keep it as it is
hf_into_at() {
  local what=$1 repo=$2 dir=$3 rev out rc wrong; shift 3; rev=$(pin "$repo")
  local tag="($repo @ ${rev:0:7})"; [ "$rev" = main ] && tag="($repo @ main: not pinned)"
  out=$(hf_complete "$repo" "$rev" "$dir" --include "$@" 2>&1); rc=$?
  case $rc in
    0) say_here "$what" "$tag"; return ;;
    2) say_unknown "$what" "$tag — the pinned file list could not be read (offline?)"; return ;;
  esac
  wrong=$(printf '%s\n' "$out" | sed -n 's/^[[:space:]]*\(.*\): [0-9]* bytes, expected [0-9]* (incomplete or wrong)$/\1/p')
  if [ $MODE = check ]; then say_miss "$what" "$tag: $(printf '%s\n' "$out" | head -1 | sed 's/^[^:]*: //')"; return; fi
  if [ -n "$wrong" ] && [ $MODE != replace ]; then
    say_odd "$what" "$tag — kept: $(printf '%s\n' "$wrong" | wc -l | tr -d ' ') here differ from the pin, the first $(printf '%s\n' "$wrong" | head -1) (--replace fetches them)"
    return
  fi
  if [ -n "$wrong" ]; then
    local aside="$ROOT/tmp/replaced/$(date +%Y%m%d-%H%M%S)" f
    while IFS= read -r f; do mkdir -p "$aside/$(dirname "$f")" && mv "$dir/$f" "$aside/$f"; done <<< "$wrong"
    echo "${D}          the old copies → ${aside#"$ROOT"/} (delete them when the new ones work)${X}"
  fi
  hf_ready >/dev/null || { say_fail "$what" "(the pinned downloader would not install: tools/hf-env.sh)"; return; }
  mkdir -p "$dir"
  again hf_guarded download --quiet "$repo" --revision "$rev" --local-dir "$dir" --include "$@"   # HERESY 2380: the triple guard
  vias
  if hf_complete "$repo" "$rev" "$dir" --include "$@" >/dev/null 2>&1; then say_got "$what" "$tag"; else say_fail "$what" "$tag: $(why)"; fi
}

# --- a separation model through audio-separator (it keeps its own list; no Hugging Face pin):
#     sep_model FILE DIR FILE…  (every file named must be there and not empty)
sep_model() {
  local model=$1 dir=$2; shift 2
  local f ok=1; for f in "$@"; do [ -s "$dir/$f" ] || ok=0; done
  if [ $ok = 1 ]; then say_here "$dir" "(audio-separator: $model)"; return; fi
  if [ $MODE = check ]; then say_miss "$dir" "(audio-separator: $model)"; return; fi
  # 08.11.2026 (Viktor's AppImage ended «failed 2» for stems he never chose): no audio-separator is no failure but a step not taken:
  # the stems need the full lab (its torch), which an AppImage does not carry
  sep_ready || { say_miss "$dir" "(needs audio-separator, which comes with the full lab: bash lab/install-venv.sh)"; return; }   # 3472
  mkdir -p "$dir"
  again "$SEP_PY" "${SEP[@]}" --download_model_only -m "$model" --model_file_dir "$dir"
  ok=1; for f in "$@"; do [ -s "$dir/$f" ] || ok=0; done
  if [ $ok = 1 ]; then say_got "$dir" "(audio-separator: $model)"; else say_fail "$model" "→ $dir: $(why)"; fi
}

# --- a git clone:  clone URL DIR
clone() {
  local url=$1 dir=$2
  if [ -d "$dir/.git" ]; then say_here "$dir" "(git $(git -C "$dir" log -1 --format=%h 2>/dev/null))"; return; fi
  # HERESY 3472 (kagefu, #42: vendor/UniverSR «missing», then «failed» on every fetch): the Windows package and launcher/fetch_heresy.py bring the
  # code from GitHub's archive at a pinned commit, no .git, its commit in .ruach-commit: here, as the twin says; a folder there that is neither
  # is said, never a git clone into it that can only fail
  if [ -s "$dir/.ruach-commit" ]; then say_here "$dir" "($(head -c 7 "$dir/.ruach-commit"): the code from GitHub's archive)"; return; fi
  if [ $MODE = check ]; then say_miss "$dir" "($url)"; return; fi
  if [ -d "$dir" ] && [ -n "$(ls -A "$dir" 2>/dev/null)" ]; then say_fail "$dir" "($url: the folder is there and is no git clone: set it aside, then fetch again)"; return; fi
  if git clone -q --depth 1 "$url" "$dir"; then say_got "$dir" "($url)"; else say_fail "$dir" "($url)"; fi
}

echo "${D}Ruach Studio · $ROOT · $MODE${X}"

# only the files that work are judged (a README that moved on is no reason to download 0.5 GB again)
WORK=(--include "*.safetensors" "*.bin" "*.json" "*.yaml" "*.py" "*.txt")

# HERESY 1290 (Viktor 10.10.2026: «зачем нам конвертировать модели каждый раз? Может в репо положим сконвертированные и пропишем их
# в коде вместо тех, что ты конвертируешь каждый раз у юзера?»; «в этот goldhub/Ruach_Studio_Models_v2 у нас идёт только продакшн»):
# the legacy and blend decoders and the 16 sliders come converted, from our models repo v2 at its pin, straight into models/ and
# sliders/ where the engine reads them (1.3 GB, converted once: byte for byte what convert-extras.py makes from the pinned
# checkpoints, which no install fetches any more; convert-models.sh stays for whoever wants to make them on their own machine)
# HERESY 2329 (Viktor 10.11.2026: «Из Студии к хуям выбрасываем Legacy и 0.666 микс. В HF репо пусть остаются»): the part is our decoders
# now, YuE2-VAE-RS x3 v1 (the Studio's default, 2306; fetch-models.sh brings it with every install) and v2, float32, from goldhub/YuE2-VAE-RS;
# HERESY 2330 (11.11.2026): public now, in goldhub/YuE2-RS-Finetunes under VAE-RS/ (the private goldhub/YuE2-VAE-RS no more)
# HERESY 2989 (Viktor 25.11.2026: «В Windows сборку включи самый стабильный ffmpeg.exe, чтобы не иметь лишней зависимости»): on Windows (Git
# for Windows' bash) the programs the Windows package brings beside the Studio, for an install made without them: launcher/win_tools.py holds
# each pinned archive to its size and SHA-256 and unpacks it into runtime/<name>; the same part and words as launcher/fetch_heresy.py's
if [ $ON_WIN = 1 ] && want programs; then
  part programs "Windows programs: FFmpeg 9.0.2 (ffmpeg, ffprobe) and FluidSynth 2.5.7, pinned, into runtime/"
  while IFS=$'\t' read -r v w d; do
    case "$v" in here) say_here "$w" "$d" ;; missing) say_miss "$w" "$d" ;; fetched) say_got "$w" "$d" ;; failed) say_fail "$w" "$d" ;; esac
  done < <("$(venv_exe .venv python)" "$ROOT/launcher/win_tools.py" --studio "$ROOT" $([ "$MODE" = check ] && echo --check) --verdicts ffmpeg fluidsynth 2>&1)
fi

# HERESY 3597: x3 v2 is what every install brings and what decodes the songs; for a Studio installed before 2.2.4, by itself (0.8 GB): the part «decoder»
x3v2() { hf_into "${RS_ENGINE_VAE#"$ROOT"/}/YuE2-VAE-RS-x3_v2-F32.gguf (our default decoder)" goldhub/YuE2-RS-Finetunes "VAE-RS/YuE2-VAE-RS-x3_v2-F32.gguf"; }
if want decoder && ! want extras; then
  part decoder "The Studio's decoder: YuE2-VAE-RS x3 v2 (goldhub/YuE2-RS-Finetunes, VAE-RS/)"
  x3v2
fi

if want extras; then
  # HERESY 1449: the sliders no more (Viktor 15.10.2026: «Нахер убирай это слайдерное говно из нашей Студии»)
  # HERESY 3207 (the 2.1.0 Windows soak, round 7: «Our decoders: 0 here, 1 not» beside the default v1, here and in use): every install brings v1
  # alone (launcher/fetch_models.py; fetch-models.sh v2 only where it is here already), and the check held v1 and v2 as one row. v1 a row of its own,
  # what the install promises; v2 a row of its own, fetched with the part as before, and in a check said as optional: listed, not counted missing
  # HERESY 3537, 3597: x3 v2 is the Studio's default and what every install brings, v1 the optional one: the names say which is which (the page's catalogs hold these lines whole)
  part extras "Our decoders: YuE2-VAE-RS x3 v2, the Studio's default, and v1, v3.1, v3.2 (goldhub/YuE2-RS-Finetunes, VAE-RS/)"
  x3v2
  OPTIONAL="the Studio sings without it; this part's Fetch brings it" \
    hf_into "${RS_ENGINE_VAE#"$ROOT"/}/YuE2-VAE-RS-x3_v1-F32.gguf (our first decoder)" goldhub/YuE2-RS-Finetunes "VAE-RS/YuE2-VAE-RS-x3_v1-F32.gguf"
  # HERESY 3326 (Viktor 08.12.2026 ~20:30: «Выложить в паблик эти две версии адаптеров, с их замерами, и включить в Студию в загрузки. А именно x3 v3s
  # как x3 v3.1 и x3 v3p как x3 v3.2»): x3_v3.1 and x3_v3.2, a row each, optional as v2, from their own pin (goldhub/YuE2-RS-Finetunes#vae-v3; the
  # repo's other files keep theirs); no pin line, no rows
  XREV=$(awk -v k="goldhub/YuE2-RS-Finetunes#vae-v3" '$1 == k {print $2; exit}' "$PINS" 2>/dev/null)
  if [ -n "$XREV" ]; then
    for v in 3.1 3.2; do
      PIN_AS="$XREV" OPTIONAL="the Studio sings without it; this part's Fetch brings it" \
        hf_into "${RS_ENGINE_VAE#"$ROOT"/}/YuE2-VAE-RS-x3_v$v-F32.gguf (our decoder x3_v$v)" goldhub/YuE2-RS-Finetunes "VAE-RS/YuE2-VAE-RS-x3_v$v-F32.gguf"
    done
  fi
  # HERESY 3437 (Viktor 13.12.2026: «цепочка на торче пусть поётся по умолчанию, если у чела есть NVIDIA GPU, а если на CPU - то… v2»): the 256 chain,
  # U1 v1 165K and D256 v1 60K (PyTorch: the lab decodes with them, lab/vae256/), a row each, optional as v2, from their own pin
  # (goldhub/YuE2-RS-Finetunes#vae-256) into the chain's place (RS_ENGINE_VAE256); no pin line, no rows
  CREV=$(awk -v k="goldhub/YuE2-RS-Finetunes#vae-256" '$1 == k {print $2; exit}' "$PINS" 2>/dev/null)
  if [ -n "$CREV" ]; then
    for f in YuE2-VAE-RS-U1_v1_165K YuE2-VAE-RS-D256_v1_60K; do
      PIN_AS="$CREV" OPTIONAL="the 256 chain decodes on an NVIDIA card, where you choose it" \
        hf_into "${RS_ENGINE_VAE256#"$ROOT"/}/$f.safetensors (the 256 chain)" goldhub/YuE2-RS-Finetunes "VAE-RS/$f.safetensors"
    done
  fi
fi

# 08.11.2026: the transcriber (covers from a recording) is a part of its own, no longer fetched with every install: SheetSage2's head
# with MERT-v2-FullSong beside it (HERESY 1610), from v2 at its pin
if want transcriber; then
  part transcriber "The transcriber: covers from a recording (SheetSage2 with MERT-v2-FullSong, Q8_0)"
  hf_into "${RS_MISC#"$ROOT"/}/SheetSage2-Q8_0.gguf and MERT-v2-FullSong-Q8_0.gguf" goldhub/Ruach_Studio_Models_v2 \
          "models/SheetSage2-Q8_0.gguf" "models/MERT-v2-FullSong-Q8_0.gguf"   # paths: repo
fi

# HERESY 2388 (Viktor 11.11.2026: «И оформи Refined веса в наш Models_v2 репо также»): the transcriber's Refined mode, anime-song's SheetSage2-Refined
# (CC BY-NC 4.0; our F16 GGUF, 2379), asked for alone (Engine → Models): an overlay start.sh hands the engine only beside SheetSage2 and MERT, so the
# transcriber comes first where it is not here; the overlay with its LICENSE and NOTICE from v2 at its own pin (the repo's other files keep theirs). The
# words start with models/misc/SheetSage: the lab asks for the engine's restart after them (the engine lists the overlay when it starts)
if [ -n "$REFINED" ]; then
  [ "$REFINED" = F16 ] || { echo "${R}--refined takes F16${X}"; exit 2; }
  asked refined "The transcriber's Refined mode: anime-song's SheetSage2-Refined (F16, CC BY-NC 4.0), on SheetSage2 with MERT-v2-FullSong"
  want transcriber || hf_into "${RS_MISC#"$ROOT"/}/SheetSage2-Q8_0.gguf and MERT-v2-FullSong-Q8_0.gguf" goldhub/Ruach_Studio_Models_v2 \
          "models/SheetSage2-Q8_0.gguf" "models/MERT-v2-FullSong-Q8_0.gguf"   # paths: repo
  RREV=$(awk -v k="goldhub/Ruach_Studio_Models_v2#refined" '$1 == k {print $2; exit}' "$PINS" 2>/dev/null)   # its own pin
  if [ -z "$RREV" ]; then say_fail "SheetSage2-Refined" "(heresy/hf-revisions.txt pins no goldhub/Ruach_Studio_Models_v2#refined)"
  else PIN_AS="$RREV" hf_into "${RS_MISC#"$ROOT"/}/SheetSage2-Refined-F16.gguf with its LICENSE and NOTICE (anime-song's SheetSage2-Refined)" goldhub/Ruach_Studio_Models_v2 \
          "models/SheetSage2-Refined-F16.gguf" "models/SheetSage2-Refined/LICENSE" "models/SheetSage2-Refined/NOTICE.md"   # paths: repo
  fi
fi

if want whisper; then
  part whisper "Whisper large-v3 (CTranslate2, float16): lyrics check, karaoke timing, trim to the text"
  hf_into "${RS_WHISPER#"$ROOT"/}/whisper-large-v3-ct2-float16" goldhub/Ruach_Studio_Models_v2 "whisper/whisper-large-v3-ct2-float16/*"   # HERESY 1445: Systran's · paths: repo
fi

if want stems; then
  part stems "Stems"
  sep_model model_bs_roformer_ep_317_sdr_12.9755.ckpt "$RS_REFINER_SEPARATION/roformer" \
            model_bs_roformer_ep_317_sdr_12.9755.ckpt model_bs_roformer_ep_317_sdr_12.9755.yaml
  sep_model htdemucs_ft.yaml "$RS_REFINER_SEPARATION/demucs" htdemucs_ft.yaml \
            f7e0c4bc-ba3fe64a.th d12395a8-e57c48e6.th 92cfc3b6-ef3bcb9c.th 04573f0d-f3cf25b2.th
fi

# HERESY 3085 (Viktor 28.11.2026: «давай заберём все сепараторы, которых у нас нет, в ноду стеммера Огранщика»): the stemmer node's other engines,
# a part of their own (4.6 GB with six and eight's own since HERESY 3093), fetched when asked (Engine → Models and LoRAs): BS-Roformer-Leap Xe from its author's repo at its pin (pcunwa/BS-Roformer-
# Leap, Xe/: no licence stated, so never mirrored), the karaoke Mel-Band Roformer of aufr33 and viperx and MDX23C DrumSep (aufr33, jarredou) through
# audio-separator's own list (no licence stated either), HTDemucs 6s (Meta, MIT) from our models repo once it holds it at its own pin
# (goldhub/Ruach_Studio_Models_v2#stemmers in hf-revisions.txt), until then through audio-separator from Meta. What audio-separator brings is held to
# the SHA-256 of the copies the Studio was checked with (lab/stem_engines.py lists them); the pinned downloads are held by the pin
if want stemmers; then
  part stemmers "Stemmer engines: six and eight stems (BS-Roformer-SW, becruily's karaoke, the winds) and the Refiner's other separators, BS-Roformer-Leap Xe, the aufr33 karaoke, MDX23C DrumSep and HTDemucs 6s (4.6 GB)"
  held() {   # held FILE SHA256: a file here that is not the copy the Studio was checked with is said, never used quietly
    [ $MODE = check ] || [ ! -s "$1" ] && return 0
    [ "$("$HPY" -c 'import hashlib,sys
h=hashlib.sha256()
f=open(sys.argv[1],"rb")
for b in iter(lambda: f.read(1<<20), b""): h.update(b)
print(h.hexdigest())' "$1")" = "$2" ] || say_odd "${1#"$ROOT"/}" "(not the SHA-256 of the copy the Studio was checked with: --replace after deleting it fetches it again)"
  }
  # HERESY 3091: six and eight's own, which the Studio split with on the Forge alone; HERESY 3093: in this opt-in part, never at start: BS-Roformer-SW (its author's repo is gone: audio-separator's copy),
  # becruily's karaoke (the bytes of his own repo at 93a5634), UVR's 17_HP-Wind_Inst (UVR's release) with the VR models' data audio-separator reads
  # beside it; none states a licence, so none is mirrored; each held to the SHA-256 of the copy the Studio splits with (lab/stem_engines.py's BASE)
  sep_model BS-Roformer-SW.ckpt "$RS_REFINER_SEPARATION/roformer" BS-Roformer-SW.ckpt BS-Roformer-SW.yaml
  held "$RS_REFINER_SEPARATION/roformer/BS-Roformer-SW.ckpt" 24e7d35ee9c64415673d3fd33e06a67cac2c103c5df6267ba1576459c775916e
  sep_model mel_band_roformer_karaoke_becruily.ckpt "$RS_REFINER_SEPARATION/roformer" mel_band_roformer_karaoke_becruily.ckpt config_mel_band_roformer_karaoke_becruily.yaml
  held "$RS_REFINER_SEPARATION/roformer/mel_band_roformer_karaoke_becruily.ckpt" d3aa262ac01df870b9fc033e9c7b6cad33fe04fc9c148b6c40841326a515a0e0
  sep_model 17_HP-Wind_Inst-UVR.pth "$RS_REFINER_SEPARATION/vr" 17_HP-Wind_Inst-UVR.pth
  held "$RS_REFINER_SEPARATION/vr/17_HP-Wind_Inst-UVR.pth" acc6d472b4b478da9c9ab5af45b167749e05a7f65b30c7d5988b3700a513aeee
  # the VR models' data (no pin: its authors' list moves on), so the winds' first split needs no network; not a verdict, said when it does not come
  if [ $MODE != check ] && [ -s "$RS_REFINER_SEPARATION/vr/17_HP-Wind_Inst-UVR.pth" ] && [ -x "$(venv_exe .venv python)" ]; then   # 3460: Scripts\python.exe on Windows
    "$(venv_exe .venv python)" -I - "$RS_REFINER_SEPARATION/vr" <<'PY' || echo "${D}          the VR models' data did not come: the winds' first split fetches it${X}"
import json, os, sys, urllib.request
d = sys.argv[1]
for name, url in (("vr_model_data.json", "https://raw.githubusercontent.com/TRvlvr/application_data/main/vr_model_data/model_data_new.json"),
                  ("mdx_model_data.json", "https://raw.githubusercontent.com/TRvlvr/application_data/main/mdx_model_data/model_data_new.json")):
    p = os.path.join(d, name)
    if os.path.isfile(p) and os.path.getsize(p) > 0:
        continue
    data = urllib.request.urlopen(url, timeout=60).read()
    json.loads(data)
    open(p + ".part", "wb").write(data)
    os.replace(p + ".part", p)
PY
  fi
  hf_into_at "${RS_REFINER_SEPARATION#"$ROOT"/}/roformer/Xe (pcunwa's BS-Roformer-Leap Xe, its vocal and its instrumental model; no licence stated: from its author, never mirrored)" \
             pcunwa/BS-Roformer-Leap "$RS_REFINER_SEPARATION/roformer" Xe/bs_leap_xe_voc.ckpt Xe/leap_xe_config_voc.yaml Xe/bs_leap_xe_inst.ckpt Xe/leap_xe_config_inst.yaml
  sep_model mel_band_roformer_karaoke_aufr33_viperx_sdr_10.1956.ckpt "$RS_REFINER_SEPARATION/roformer" \
            mel_band_roformer_karaoke_aufr33_viperx_sdr_10.1956.ckpt mel_band_roformer_karaoke_aufr33_viperx_sdr_10.1956_config.yaml
  held "$RS_REFINER_SEPARATION/roformer/mel_band_roformer_karaoke_aufr33_viperx_sdr_10.1956.ckpt" 1de20d459332fe8869aeb01327a31df0032262706e1365114e852dc271779813
  mkdir -p "$RS_REFINER_SEPARATION/mdxc"
  [ -s "$RS_REFINER_SEPARATION/mdxc/download_checks.json" ] || cp "$RS_REFINER_SEPARATION/roformer/download_checks.json" "$RS_REFINER_SEPARATION/mdxc/" 2>/dev/null
  sep_model MDX23C-DrumSep-aufr33-jarredou.ckpt "$RS_REFINER_SEPARATION/mdxc" MDX23C-DrumSep-aufr33-jarredou.ckpt config_drumsep_mdx23c.yaml
  held "$RS_REFINER_SEPARATION/mdxc/MDX23C-DrumSep-aufr33-jarredou.ckpt" d2a4aa53eb584d21eead358a4e66d1882ad182911be018f052b5da73be9096d0
  SREV=$(awk -v k="goldhub/Ruach_Studio_Models_v2#stemmers" '$1 == k {print $2; exit}' "$PINS" 2>/dev/null)   # its own pin, once uploaded
  if [ -n "$SREV" ]; then PIN_AS="$SREV" hf_into "${RS_REFINER_SEPARATION#"$ROOT"/}/demucs (HTDemucs 6s, Meta, MIT)" goldhub/Ruach_Studio_Models_v2 "separation/demucs/5c90dfd2-34c22ccb.th" "separation/demucs/htdemucs_6s.yaml"   # paths: repo
  else
    sep_model htdemucs_6s.yaml "$RS_REFINER_SEPARATION/demucs" htdemucs_6s.yaml 5c90dfd2-34c22ccb.th
    held "$RS_REFINER_SEPARATION/demucs/5c90dfd2-34c22ccb.th" 34c22ccb381c6f9fdbf324f04e1e2fe21aaaf293f5ded163a162697ff9a02ddd
  fi
fi

if want upscale; then
  part upscale "Upscale: UniverSR"
  # HERESY 1445: from v2 into models/refiner/upscale/universr/, where lab/upscale_job.py reads it; 1799 (Viktor 26.10.2026: «удаление .cache и hf_cache никогда не
  # должно сломать ни одного из пайплайнов Студии»): an older install's woongzip1's in hf_cache/ (the same bytes as v2's) is copied into
  # models/refiner/upscale/universr/, then checked by the pin like any download; nothing reads it where it lies
  snap="$ROOT/hf_cache/hub/models--woongzip1--universr-audio/snapshots/$(pin woongzip1/universr-audio)"
  if [ $MODE != check ] && [ ! -s "$RS_REFINER_UNIVERSR/pytorch_model.bin" ] && [ -s "$snap/pytorch_model.bin" ] && [ -s "$snap/config.yaml" ]; then
    mkdir -p "$RS_REFINER_UNIVERSR" && cp -L "$snap/config.yaml" "$snap/pytorch_model.bin" "$RS_REFINER_UNIVERSR/"
  fi
  hf_into "${RS_REFINER_UNIVERSR#"$ROOT"/} (woongzip1/universr-audio)" goldhub/Ruach_Studio_Models_v2 "universr/*"   # paths: repo
  clone https://github.com/woongzip1/UniverSR.git "$ROOT/vendor/UniverSR"
  # HERESY 1583: the Voice upscale's bundle: Apollo-vocal (baicai1145, CC BY-NC-SA 4.0) and its model code, from v2 into models/refiner/upscale/upbundle/apollo/
  # where lab/upbundle_job.py reads them; FlashSR comes on first use (1611: its weights from our copy in v2, Apache-2.0 as its author stated on 20.10.2026; its code from him)
  hf_into "Apollo-vocal (baicai1145/Apollo-vocal-msst)" goldhub/Ruach_Studio_Models_v2 "models/upbundle/apollo/*"   # paths: repo
fi

# HERESY 2994 (the finish of 2987; Viktor 25.11.2026: «И если веса этих моделей можно распространять, оформляй их в наш Models_v2 HF репо»): the
# Refiner's Amp (NAM), ten captures by their authors (MIT; README.md carries each one's source and licence text) with captures.json, the list the step
# reads, from v2 under nam/ at its own pin (the repo's other files keep theirs) into models/refiner/nam/; 3 MB, so it comes with every install
if want nam; then
  part nam "NAM amps: the captures the Refiner's Amp (NAM) plays a stem through (guitar amps, a bass amp, a pedal, a rig; MIT, by their authors)"
  NREV=$(awk -v k="goldhub/Ruach_Studio_Models_v2#nam" '$1 == k {print $2; exit}' "$PINS" 2>/dev/null)   # its own pin
  if [ -z "$NREV" ]; then say_fail "NAM amps" "(heresy/hf-revisions.txt pins no goldhub/Ruach_Studio_Models_v2#nam)"
  else PIN_AS="$NREV" hf_into "${RS_REFINER_NAM#"$ROOT"/} (the Amp's captures with captures.json and README.md)" goldhub/Ruach_Studio_Models_v2 "nam/*"   # paths: repo
  fi
fi

# HERESY 1079: the style listener, only when asked for, and asked again with its size: a download of 7 to 22 GB
# is never a surprise (Viktor: a user may be on a metered link). Peaks measured 02.10.2026 on a 120 s excerpt.
if [ -n "$LISTENER" ]; then
  asked listener "The style listener: Qwen2.5-Omni-7B ($LISTENER)"
  # HERESY 1077b: every GGUF with mradermacher's Q8_0 audio projector (1.5 GB): the ladder measured 02.10.2026
  # heard the same tags from Q8_0 down to Q4_K_M with it as with the f16 one (2.6 GB), a GB less and twice as fast
  OMNI="$RS_LISTENER/Qwen2.5-Omni-7B-GGUF"      # (not G: that one is the green of the output)
  # HERESY 1445: the GGUFs from v2, laid out as before (ggml-org's at the top, unsloth/, mradermacher/); bf16 from Qwen
  V2=goldhub/Ruach_Studio_Models_v2; O="checkpoints/Qwen2.5-Omni-7B-GGUF"   # paths: repo (2330: they land in models/listener/, hf_into)
  P_REPO=$V2; P_DIR="$RS_LISTENER"; P_INC=(--strip checkpoints/ --include "$O/mradermacher/Qwen2.5-Omni-7B.mmproj-Q8_0.gguf")
  case "$LISTENER" in
    Q8_0)   SIZE="9.6 GB (Q8_0 8.1 + its audio projector Q8_0 1.5)"; PEAK="10.3 GB of VRAM"
            L_REPO=$V2; L_DIR="$RS_LISTENER"; L_INC=(--strip checkpoints/ --include "$O/Qwen2.5-Omni-7B-Q8_0.gguf") ;;
    Q5_K_M) SIZE="6.9 GB (Q5_K_M 5.4 + its audio projector Q8_0 1.5)"; PEAK="8.0 GB of VRAM"
            L_REPO=$V2; L_DIR="$RS_LISTENER"; L_INC=(--strip checkpoints/ --include "$O/unsloth/Qwen2.5-Omni-7B-Q5_K_M.gguf") ;;
    Q4_K_M) SIZE="6.2 GB (Q4_K_M 4.7 + its audio projector Q8_0 1.5)"; PEAK="7.3 GB of VRAM"
            L_REPO=$V2; L_DIR="$RS_LISTENER"; L_INC=(--strip checkpoints/ --include "$O/Qwen2.5-Omni-7B-Q4_K_M.gguf") ;;
    bf16)   SIZE="22 GB (the whole model; the Studio loads its thinker only)"; PEAK="18.3 GB of VRAM: a 24 GB card"
            L_REPO=Qwen/Qwen2.5-Omni-7B; L_DIR="$RS_LISTENER/Qwen2.5-Omni-7B"; L_INC=("${WORK[@]}"); P_REPO="" ;;
    *) echo "${R}--listener takes Q8_0, Q5_K_M, Q4_K_M or bf16${X}"; exit 2 ;;
  esac
  have_all() {
    hf_complete "$L_REPO" "$(pin "$L_REPO")" "$L_DIR" "${L_INC[@]}" >/dev/null 2>&1 &&
      { [ -z "$P_REPO" ] || hf_complete "$P_REPO" "$(pin "$P_REPO")" "$P_DIR" "${P_INC[@]}" >/dev/null 2>&1; }
  }
  go=1
  if [ $MODE != check ] && [ $YES = 0 ] && ! have_all; then
    printf "%s" "Download $SIZE? It needs $PEAK when it listens. [y/N] "
    read -r answer; case "$answer" in y|Y|yes|да|Да) ;; *) go=0; echo "${D}          not downloaded${X}" ;; esac
  fi
  if [ $go = 1 ]; then
    if [ "$L_REPO" = "$V2" ]; then hf_into "${OMNI#"$ROOT"/} ($LISTENER and its audio projector)" "$V2" "${L_INC[@]:3}" "${P_INC[@]:3}"
    else hf_repo "$L_REPO" "$L_DIR" "${L_INC[@]}"; fi
  fi
  if [ "$LISTENER" != bf16 ]; then
    [ $ON_WIN = 1 ] || clone https://github.com/ggml-org/llama.cpp.git "$ROOT/vendor/llama.cpp"   # HERESY 2992: Windows' comes with its package
    if [ -x "$ROOT/vendor/llama.cpp/build/bin/llama-mtmd-cli" ]; then say_here "llama-mtmd-cli" "(vendor/llama.cpp/build)"
    elif [ $ON_WIN = 1 ] && native_here llama-mtmd-cli cuda cpu; then say_here "llama-mtmd-cli" "$BESIDE"
    elif [ $ON_WIN = 1 ]; then say_miss "llama-mtmd-cli" "$NO_NATIVE: bf16 hears in .venv)"
    else say_miss "llama-mtmd-cli" "→ cd vendor/llama.cpp && cmake -B build -DGGML_CUDA=ON -DCMAKE_CUDA_COMPILER=\$(which nvcc) && cmake --build build -j --target llama-mtmd-cli"; fi
  fi
fi

# HERESY 1811 (Viktor 28.10.2026: «прикручивай как Local Studio LLM… пусть это будет опция по умолчанию для установок, где VRAM позволяет»): the Studio's
# own writer, Qwopus3.5-9B-v3 as AutoRound moved into GGUF, from our models repo v2 at its pin; asked first with its size; it runs through llama-server
if [ -n "$WRITER" ]; then
  asked writer "The Studio's writer: Qwopus3.5-9B-v3 ($WRITER)"
  V2=goldhub/Ruach_Studio_Models_v2; O="checkpoints/Qwopus3.5-9B-GGUF"   # paths: repo (2330: it lands in models/writer/, hf_into)
  case "$WRITER" in
    quality) SIZE="6.7 GB"; PEAK="about 7.5 GB of VRAM"; W_FILE="$O/Qwopus3.5-9B-v3-AR-Q4_0.gguf" ;;
    compact) SIZE="5.5 GB"; PEAK="about 6.5 GB of VRAM"; W_FILE="$O/Qwopus3.5-9B-v3-AR-compact.gguf" ;;
    *) echo "${R}--writer takes quality or compact${X}"; exit 2 ;;
  esac
  go=1
  if [ $MODE != check ] && [ $YES = 0 ] && ! hf_here "$V2" "$W_FILE"; then
    printf "%s" "Download $SIZE? It needs $PEAK when it writes. [y/N] "
    read -r answer; case "$answer" in y|Y|yes|да|Да) ;; *) go=0; echo "${D}          not downloaded${X}" ;; esac
  fi
  [ $go = 1 ] && hf_into "${RS_WRITER#"$ROOT"/}/Qwopus3.5-9B-GGUF ($WRITER and its licence)" "$V2" "$W_FILE" "$O/LICENSE"
  [ $ON_WIN = 1 ] || clone https://github.com/ggml-org/llama.cpp.git "$ROOT/vendor/llama.cpp"   # HERESY 2992: Windows' comes with its package
  if [ -x "$ROOT/vendor/llama.cpp/build/bin/llama-server" ]; then say_here "llama-server" "(vendor/llama.cpp/build)"
  elif [ $ON_WIN = 1 ] && native_here llama-server cuda cpu; then say_here "llama-server" "$BESIDE"
  elif [ $ON_WIN = 1 ]; then say_miss "llama-server" "$NO_NATIVE: Engine → Writer and Artwork takes LM Studio, Ollama, vLLM or OpenRouter)"
  else say_miss "llama-server" "→ bash launcher/extras.sh builds it (or: cd vendor/llama.cpp && cmake -B build -DGGML_CUDA=ON && cmake --build build -j --target llama-server)"; fi
fi

# HERESY 2374 (Viktor 11.11.2026: the Narrator public in 2.0.7, turnkey): Fish Audio Drama 3 as our GGUF with its LICENSE, NOTICE and card (the
# engine refuses to load without them), and the Ukrainian stresses (lang-uk, MIT, its NOTICE), from our models repo v2 at its pin; then audio.cpp's
# server, vendored in build/audio.cpp at its pin and built here once (tools/narrator-setup.sh: the CUDA toolkit for a card, else the processor)
if [ -n "$NARRATOR" ]; then
  asked narrator "The Narrator: Fish Audio Drama 3 ($NARRATOR), Built with Fish Audio"
  V2=goldhub/Ruach_Studio_Models_v2; O="models/reader/drama-3-gguf"   # paths: repo (it lands in models/narrator/drama-3-gguf: lab/paths.py)
  NREV=$(awk -v k="$V2#narrator" '$1 == k {print $2; exit}' "$PINS" 2>/dev/null)   # its own pin: the repo's other files keep theirs
  case "$NARRATOR" in
    Q4_K) N_FILE="$O/drama-3-experts-Q4_K-backbone-Q8_0.gguf" ;;
    Q6_K) N_FILE="$O/drama-3-experts-Q6_K-backbone-Q8_0.gguf" ;;
    Q8_0) N_FILE="$O/drama-3-Q8_0.gguf" ;;
    *) echo "${R}--narrator takes Q4_K, Q6_K or Q8_0${X}"; exit 2 ;;
  esac
  # the words start with the room, not with the models folder: the lab asks for an engine restart after a fetched line that does (the engine reads none of these)
  PIN_AS="$NREV" hf_into "the Narrator's Drama 3: narrator/drama-3-gguf ($NARRATOR, its LICENSE, NOTICE and card: the Fish Audio Community License 1.0)" "$V2" "$N_FILE" "$O/LICENSE" "$O/NOTICE" "$O/README.md"
  UKD="models/reader/dicts/uk"   # paths: repo (it lands in models/narrator/dicts/uk)
  PIN_AS="$NREV" hf_into "the Narrator's Ukrainian stresses: narrator/dicts/uk (lang-uk, from ULIF's Dictionaries of Ukraine, MIT)" "$V2" \
          "$UKD/forms.sqlite" "$UKD/NOTICE"
  # HERESY 2399 (Viktor 11.11.2026: «бери Зализняка по лицензии CC BY-NC… Строй из их репо»): the Russian stresses, every form of Zaliznyak's
  # Grammatical Dictionary unfolded from gramdict/zalizniak-2010, at their own pin (the Narrator's other files keep theirs)
  RUD="models/reader/dicts/ru"   # paths: repo (it lands in models/narrator/dicts/ru)
  RUREV=$(awk -v k="$V2#narrator-ru" '$1 == k {print $2; exit}' "$PINS" 2>/dev/null)
  PIN_AS="$RUREV" hf_into "the Narrator's Russian stresses: narrator/dicts/ru (A. A. Zaliznyak's Grammatical Dictionary, gramdict, CC BY-NC 4.0)" "$V2" \
          "$RUD/forms.sqlite" "$RUD/NOTICE" "$RUD/LICENSE"
  # HERESY 2459 (Viktor 12.11.2026: «И по белорусскому... глянь в сети, может что-то наподобие наших двух словарей есть»): the Belarusian stresses,
  # every word form of GrammarDB (the Belarusian NLP community's grammar database, CC BY-SA 4.0), at their own pin
  BED="models/reader/dicts/be"   # paths: repo (it lands in models/narrator/dicts/be)
  BEREV=$(awk -v k="$V2#narrator-be" '$1 == k {print $2; exit}' "$PINS" 2>/dev/null)
  PIN_AS="$BEREV" hf_into "the Narrator's Belarusian stresses: narrator/dicts/be (GrammarDB of the Belarusian NLP community, CC BY-SA 4.0)" "$V2" \
          "$BED/forms.sqlite" "$BED/NOTICE" "$BED/LICENSE"
  if [ $ON_WIN = 1 ]; then   # HERESY 2992: the Windows package brings it beside the engine; tools/narrator-setup.sh builds Linux's
    if native_here audiocpp_server cuda cpu; then say_here "audio.cpp's server" "$BESIDE"; else say_miss "audio.cpp's server" "$NO_NATIVE)"; fi
  elif bash "$ROOT/tools/narrator-setup.sh" --check >/dev/null 2>&1; then say_here "audio.cpp's server" "($(bash "$ROOT/tools/narrator-setup.sh" --where 2>/dev/null))"
  elif [ $MODE = check ]; then say_miss "audio.cpp's server" "→ bash tools/narrator-setup.sh builds it from build/audio.cpp"
  elif again bash "$ROOT/tools/narrator-setup.sh" --build; then say_got "audio.cpp's server" "($(bash "$ROOT/tools/narrator-setup.sh" --where 2>/dev/null))"
  else say_fail "audio.cpp's server" "(tools/narrator-setup.sh: $(why))"; fi
fi

# HERESY 1834 (Viktor 28.10.2026: «забирай large модель muscriptor, и пропишешь все три размера в Engine»): the weights of the sound-to-MIDI
# transcriber, MuScriptor (Mirelo and Kyutai; CC BY-NC 4.0: non-commercial use only) as DamRsn converted it to GGUF, from his repo at its pin, into
# models/refiner/midi/muscriptor with its notice and licence; asked first with its size. The program that reads it, build.sh builds (build/build-muscriptor)
if [ -n "$MUSC" ]; then
  asked muscriptor "Sound to MIDI: MuScriptor $MUSC (Mirelo and Kyutai, CC BY-NC 4.0: non-commercial use only)"
  case "$MUSC" in
    small) SIZE="209 MB" ;; medium) SIZE="618 MB" ;; large) SIZE="2.7 GB" ;;
    *) echo "${R}--muscriptor takes small, medium or large${X}"; exit 2 ;;
  esac
  M_REPO=DamRsn/muscriptor-gguf; go=1
  if [ $MODE != check ] && [ $YES = 0 ] && ! hf_complete "$M_REPO" "$(pin "$M_REPO")" "$RS_REFINER_MIDI/muscriptor" --include "v1/muscriptor-$MUSC-f16.gguf" >/dev/null 2>&1; then
    printf "%s" "Download $SIZE? [y/N] "
    read -r answer; case "$answer" in y|Y|yes|да|Да) ;; *) go=0; echo "${D}          not downloaded${X}" ;; esac
  fi
  [ $go = 1 ] && hf_into_at "${RS_REFINER_MIDI#"$ROOT"/}/muscriptor ($MUSC, its notice and licence)" "$M_REPO" "$RS_REFINER_MIDI/muscriptor" "v1/muscriptor-$MUSC-f16.gguf" "NOTICE.md" "LICENSE"
  if [ -x "$ROOT/build/build-muscriptor/ruach-muscriptor" ]; then say_here "ruach-muscriptor" "(build/build-muscriptor)"
  elif [ $ON_WIN = 1 ] && native_here ruach-muscriptor cpu; then say_here "ruach-muscriptor" "(beside the engine, engine\\cpu)"   # HERESY 2992
  elif [ $ON_WIN = 1 ]; then say_miss "ruach-muscriptor" "(the Windows package brings it beside the engine, engine\\cpu; one made without it does not carry it)"
  else say_miss "ruach-muscriptor" "→ ./build.sh builds it"; fi
fi

# HERESY 1867 (Viktor 29.10.2026: «BF16 веса H3 просчитай по затратам и их тоже пропиши в загрузчик, но мы не насилуем наше железо, достаточно int8
# с головой»): the Videographer's moving pictures, MiniMax H3 (MiniMax H3 Community License: not to be run in the US, the EU, the UK or South Korea
# without MiniMax's own leave; commercial use past its threshold needs a licence of MiniMax) as Comfy-Org packs it, and with «all» FastH3 (FastVideo),
# into models/videographer/minimax-h3 in its Comfy layout, at their pins; the original's tokenizer, processor and encoder config (64 MB) beside them. HERESY 1869:
# the drafts are H3 itself at 8 steps (measured 29.10: FastH3 is past 24 GB at 768p and knows no first frame), so int8 goes without FastH3
if [ -n "$H3" ]; then
  asked h3 "The Videographer's moving pictures: MiniMax H3 ($H3). Its licence (MiniMax H3 Community License) forbids running it in the US, the EU, the UK and South Korea without MiniMax's leave, and commercial use past its threshold needs MiniMax's licence: read it first (${RS_VIDEO_H3#"$ROOT"/}/original/LICENSE)"
  C_REPO=Comfy-Org/MiniMax-H3; F_REPO=FastVideo/FastVideo-FastH3-Comfy; O_REPO=MiniMaxAI/MiniMax-H3
  H3_INT8=(diffusion_models/minimax_h3_fl2va_pruned_int8_convrot.safetensors diffusion_models/minimax_h3_ref2va_pruned_int8_convrot.safetensors
           text_encoders/qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors vae/minimax_h3_video_vae_fp16.safetensors vae/minimax_h3_audio_vae_fp32.safetensors
           loras/minimax_h3_fl2v_turbo_4step_v1.0_768p_comfyui_bf16.safetensors loras/minimax_h3_fl2v_turbo_8step_v1.0_comfyui_bf16.safetensors
           loras/minimax_h3_ref2v_turbo_4step_v0.1_comfyui_bf16.safetensors)
  H3_ALL=(diffusion_models/minimax_h3_fl2va_int8_convrot.safetensors diffusion_models/minimax_h3_ref2va_int8_convrot.safetensors
          text_encoders/qwen3vl_32b_minimax_h3_int8_convrot.safetensors vae/minimax_h3_sol_vae_fp16.safetensors
          loras/pika_h3_flex_fl2va_v1_bf16.safetensors loras/pika_h3_flex_ref2va_v1_bf16.safetensors
          model_patches/minimax_h3_fun_controlnet_union_2.0_pruned_int8_convrot.safetensors model_patches/minimax_h3_fun_controlnet_union_pruned_int8_convrot.safetensors)
  H3_BF16=(diffusion_models/minimax_h3_fl2va_bf16.safetensors diffusion_models/minimax_h3_ref2va_bf16.safetensors
           diffusion_models/minimax_h3_fl2va_pruned_bf16.safetensors diffusion_models/minimax_h3_ref2va_pruned_bf16.safetensors
           text_encoders/qwen3vl_32b_minimax_h3_bf16.safetensors
           model_patches/minimax_h3_fun_controlnet_union_2.0_pruned_bf16.safetensors model_patches/minimax_h3_fun_controlnet_union_pruned_bf16.safetensors)
  case "$H3" in
    int8) FILES=("${H3_INT8[@]}"); SIZE="69 GB; a card of 24 GB, a part of the DiT streamed from RAM (64 GB of RAM or more)"; FAST=0; EFFECTS=0 ;;
    all) FILES=("${H3_INT8[@]}" "${H3_ALL[@]}"); SIZE="201 GB: every int8 tier, FastH3, ControlNet Union, the effects; cards of 24 GB"; FAST=1; EFFECTS=1 ;;
    bf16) FILES=("${H3_INT8[@]}" "${H3_ALL[@]}" "${H3_BF16[@]}"); SIZE="478 GB: the int8 tiers and the unquantized DiTs (66 GB each whole, 40 GB pruned) and encoder (51.5 GB): for cards of 80 GB, or two and more of 48 GB; on 24 GB they only stream from RAM, slowly"; FAST=1; EFFECTS=1 ;;
    *) echo "${R}--h3 takes int8, all or bf16${X}"; exit 2 ;;
  esac
  go=1
  if [ $MODE != check ] && [ $YES = 0 ]; then
    printf "%s" "Download up to $SIZE? [y/N] "
    read -r answer; case "$answer" in y|Y|yes|да|Да) ;; *) go=0; echo "${D}          not downloaded${X}" ;; esac
  fi
  if [ $go = 1 ]; then
    [ $EFFECTS = 1 ] && FILES+=(embeddings/minimaxh3_art_is_explosion.safetensors embeddings/minimaxh3_blooming_flowers.safetensors embeddings/minimaxh3_bullet_time.safetensors
                                embeddings/minimaxh3_dark_magic.safetensors embeddings/minimaxh3_fire_breath.safetensors embeddings/minimaxh3_four_seasons.safetensors
                                embeddings/minimaxh3_kiss_camera.safetensors embeddings/minimaxh3_spiral_ascent.safetensors embeddings/minimaxh3_storm_magic.safetensors
                                embeddings/minimaxh3_truman_show.safetensors)
    hf_into_at "${RS_VIDEO_H3#"$ROOT"/} (MiniMax H3, $H3)" "$C_REPO" "$RS_VIDEO_H3" "${FILES[@]}" "README.md"
    [ $FAST = 1 ] && hf_into_at "${RS_VIDEO_H3#"$ROOT"/} (FastH3, 8 steps)" "$F_REPO" "$RS_VIDEO_H3" "diffusion_models/fastvideo_fasth3_8step_v2_pruned_int8_convrot.safetensors"
    hf_into_at "${RS_VIDEO_H3#"$ROOT"/}/original (its tokenizer, processor and encoder config, its licence)" "$O_REPO" "$RS_VIDEO_H3/original" \
      FL2VA/tokenizer/merges.txt FL2VA/tokenizer/tokenizer.json FL2VA/tokenizer/tokenizer_config.json FL2VA/tokenizer/vocab.json \
      FL2VA/processor/chat_template.json FL2VA/processor/merges.txt FL2VA/processor/preprocessor_config.json FL2VA/processor/tokenizer.json \
      FL2VA/processor/tokenizer_config.json FL2VA/processor/video_preprocessor_config.json FL2VA/processor/vocab.json FL2VA/text_encoder/config.json \
      Ref2VA/tokenizer/merges.txt Ref2VA/tokenizer/tokenizer.json Ref2VA/tokenizer/tokenizer_config.json Ref2VA/tokenizer/vocab.json \
      Ref2VA/processor/chat_template.json Ref2VA/processor/merges.txt Ref2VA/processor/preprocessor_config.json Ref2VA/processor/tokenizer.json \
      Ref2VA/processor/tokenizer_config.json Ref2VA/processor/video_preprocessor_config.json Ref2VA/processor/vocab.json Ref2VA/text_encoder/config.json LICENSE README.md
  fi
fi

# HERESY 1876a (Viktor 29.10.2026: «SeedVR2 обе 3B и 7B просчитай по ресурсам и прогони 7B на предмет на OOM под 24GB VRAM… Прикручиваем в загрузчик оба
# веса»): the Videographer's upscaler, SeedVR2 (ByteDance, Apache-2.0) as numz packs it, into models/misc/seedvr2 at its pin. Measured 29.10 on a 3090, 107 frames
# of 768p: 3B to 1080p 284 s, 18.6 GB of the card at its peak; 7B sharp to 1080p 367 s, 19.7 GB with 16 of its blocks in RAM (22.4 GB without: 1.2 GB to
# spare, which Comfy's own takes); 7B sharp to 1440p 592 s, 20.9 GB
if [ -n "$UPSCALER" ]; then
  S_REPO=numz/SeedVR2_comfyUI
  case "$UPSCALER" in
    3b) FILES=(seedvr2_ema_3b_fp16.safetensors); SIZE="7.3 GB: SeedVR2 3B, the quick one (18.6 GB of a card at 1080p)" ;;
    7b) FILES=(seedvr2_ema_7b_sharp_fp16.safetensors); SIZE="17 GB: SeedVR2 7B sharp, the Studio's own (20 GB of a card at 1080p, 16 of its blocks in RAM)" ;;
    all) FILES=(seedvr2_ema_3b_fp16.safetensors seedvr2_ema_7b_sharp_fp16.safetensors seedvr2_ema_7b_fp16.safetensors); SIZE="40 GB: 3B, 7B sharp and 7B" ;;
    *) echo "${R}--upscaler takes 3b, 7b or all${X}"; exit 2 ;;
  esac
  go=1
  if [ $MODE != check ] && [ $YES = 0 ]; then
    printf "%s" "Download up to $SIZE? [y/N] "
    read -r answer; case "$answer" in y|Y|yes|да|Да) ;; *) go=0; echo "${D}          not downloaded${X}" ;; esac
  fi
  [ $go = 1 ] && hf_into_at "${RS_SEEDVR2#"$ROOT"/} (SeedVR2, $UPSCALER)" "$S_REPO" "$RS_SEEDVR2" "${FILES[@]}" ema_vae_fp16.safetensors
fi

# HERESY 1984: the Voice upscale's FlashSR (its weights Apache-2.0, as its author stated on 20.10.2026), which lab/upbundle_job.py fetches on its first
# use (HERESY 1611), beforehand: from v2 at its pin into models/refiner/upscale/upbundle/flashsr/, where upbundle_job.py reads them; asked first with its size
if [ -n "$FLASHSR" ]; then
  [ "$FLASHSR" = all ] || { echo "${R}--flashsr takes all${X}"; exit 2; }
  asked flashsr "The Voice upscale's FlashSR (its three weights, Apache-2.0: goldhub/Ruach_Studio_Models_v2)"
  go=1
  if [ $MODE != check ] && [ $YES = 0 ] && ! [ -s "$RS_REFINER_UPBUNDLE/flashsr/weights/vae.pth" ]; then
    printf "%s" "Download 3.3 GB? The Voice upscale fetches it on its first use otherwise. [y/N] "
    read -r answer; case "$answer" in y|Y|yes|да|Да) ;; *) go=0; echo "${D}          not downloaded${X}" ;; esac
  fi
  [ $go = 1 ] && hf_into "${RS_REFINER_UPBUNDLE#"$ROOT"/}/flashsr (FlashSR's weights)" goldhub/Ruach_Studio_Models_v2 "models/upbundle/flashsr/weights/*"   # paths: repo
fi

# HERESY 1120: artwork for takes, only when asked for, and asked again with its size (HERESY 1291: from our models repo v2, at its pin). The painter is CyberRealistic
# XL v10 (an SDXL finetune by Cyberdelia, CreativeML Open RAIL++-M), converted to diffusers fp16 and kept in our models
# repo (its author publishes it on Civitai only); the prompt writer is Qwen3-4B-Instruct-2507 from Qwen itself.
# HERESY 1167 (Viktor 05.10.2026, after the A/B on twelve instruments: «Muse - отличный файнтюн»; «Для карт ниже 24GB VRAM…
# оставим SDXL»): where a card has 16 GB, Krea 2 Muse by Stable Yogi (the author's GGUF, Q4; Q8 when asked) with Krea 2's
# text encoder, VAE and configs, all from our models repo (Krea 2 Community License: its LICENSE and NOTICE come along),
# and the content filter the licence asks for (Falconsai/nsfw_image_detection, Apache-2.0); SDXL below, as before.
# HERESY 1405 (Viktor 12.10.2026: «Да, удаляй лишний обвес SDXL. Лучше Krea 2 Q4, чем SDXL Q8»): Krea 2 Muse for any card: whole where one
# has 16 GB, its blocks streamed from RAM below (the lab says so to the painter); SDXL gone from the Studio
# HERESY 1428 (Viktor 14.10.2026: «Krea вырезаем, однозначно»): Krea 2 Muse gone; --artwork brings what came with it and every painter uses:
# the prompt writer and the content filter (the painters are --qwen's); --artwork-q8 is taken as --artwork
if [ $ARTWORK = 1 ]; then
  asked artwork "Artwork: the covers' helpers, the prompt writer (Qwen3-4B-Instruct-2507) and the content filter (the painters are Qwen-Image's: --qwen)"
  go=1
  if [ $MODE != check ] && [ $YES = 0 ] && ! { [ -s "$RS_ARTIST/Qwen3-4B-Instruct-2507/config.json" ] && [ -s "$RS_ARTIST/nsfw-filter/model.safetensors" ]; }; then
    printf "%s" "Download 8.4 GB (the prompt writer 8.1, the filter 0.3)? [y/N] "
    read -r answer; case "$answer" in y|Y|yes|да|Да) ;; *) go=0; echo "${D}          not downloaded${X}" ;; esac
  fi
  if [ $go = 1 ]; then
    hf_into "${RS_ARTIST#"$ROOT"/}/nsfw-filter (Falconsai/nsfw_image_detection)" goldhub/Ruach_Studio_Models_v2 "artwork/nsfw-filter/*"                         # HERESY 1445: from v2 · paths: repo
    hf_into "${RS_ARTIST#"$ROOT"/}/Qwen3-4B-Instruct-2507" goldhub/Ruach_Studio_Models_v2 "artwork/Qwen3-4B-Instruct-2507/*"   # paths: repo
    [ -x "$(venv_exe .venv-art python)" ] || say_miss "$ROOT/.venv-art" "(the Artist paints in its own environment: $ART_ENV_HOW)"
  fi
fi
# HERESY 1323 (Viktor 10.10.2026: «Забирай 2512 тоже в Студию»; «как альтернативу для менее мощных карт бери смело … Q6_K +
# Lightning… Для 16 ГБ — Q4_K_M»; on Qwen-Image-2.1: «мы предупреждаем пользователя по этому поводу»): the Artist's Qwen painters,
# only when asked for, each asked again with its size. Qwen-Image-2512 (Apache-2.0): the pipeline's parts from Qwen itself (the
# configs, the tokenizer, Qwen2.5-VL-7B as its text encoder, the VAE; not its 40.9 GB transformer), the transformer as GGUF from
# unsloth/Qwen-Image-2512-GGUF and Lightning's 8 steps from lightx2v (Apache-2.0 both). Qwen-Image-2.1 whole, from Qwen: its licence
# is Qwen's research licence, not for commercial use (a cover for a song that is sold is commercial use), and the question says so.
if [ -n "$QWEN" ]; then
  Q_DIR="$RS_ARTIST/Qwen-Image-2512"
  for q in ${QWEN//,/ }; do
    case "$q" in
      2512-q4|2512-q6)
        if [ "$q" = 2512-q4 ]; then quant=Q4_K_M; qsize=13.2; total=31; else quant=Q6_K; qsize=16.8; total=34.5; fi
        asked qwen "Artwork: Qwen-Image-2512 at $quant with Lightning (Apache-2.0)"
        go=1
        if [ $MODE != check ] && [ $YES = 0 ] && ! [ -s "$Q_DIR/gguf/qwen-image-2512-$quant.gguf" ]; then
          printf "%s" "Download up to $total GB (the transformer $quant $qsize, its text encoder and VAE 16.8, Lightning 0.85)? It paints on a card of $([ $quant = Q4_K_M ] && echo 16 || echo 24) GB. [y/N] "
          read -r answer; case "$answer" in y|Y|yes|да|Да) ;; *) go=0; echo "${D}          not downloaded${X}" ;; esac
        fi
        if [ $go = 1 ]; then
          hf_into "${RS_ARTIST#"$ROOT"/}/Qwen-Image-2512 (its parts)" goldhub/Ruach_Studio_Models_v2 "artwork/Qwen-Image-2512/model_index.json" "artwork/Qwen-Image-2512/README.md" "artwork/Qwen-Image-2512/scheduler/*" "artwork/Qwen-Image-2512/tokenizer/*" "artwork/Qwen-Image-2512/text_encoder/*" "artwork/Qwen-Image-2512/vae/*" "artwork/Qwen-Image-2512/transformer/config.json"   # paths: repo
          hf_into "${RS_ARTIST#"$ROOT"/}/Qwen-Image-2512/gguf ($quant)" goldhub/Ruach_Studio_Models_v2 "artwork/Qwen-Image-2512/gguf/qwen-image-2512-$quant.gguf"   # HERESY 1445: from v2 · paths: repo
          hf_into "${RS_ARTIST#"$ROOT"/}/Qwen-Image-2512/lightning" goldhub/Ruach_Studio_Models_v2 "artwork/Qwen-Image-2512/lightning/Qwen-Image-2512-Lightning-8steps-V1.0-bf16.safetensors"   # paths: repo
          [ -x "$(venv_exe .venv-art python)" ] || say_miss "$ROOT/.venv-art" "(the painters paint in their own environment: $ART_ENV_HOW)"
        fi ;;
      2.1)
        asked qwen "Artwork: Qwen-Image-2.1 (Qwen's research licence: not for commercial use)"
        go=1
        if [ $MODE != check ] && [ $YES = 0 ] && ! [ -s "$RS_ARTIST/Qwen-Image-2.1/model_index.json" ]; then
          printf "%s" "Download 33 GB? Qwen-Image-2.1 is under Qwen's research licence: research and evaluation only, not for commercial use (a cover for a song that is sold is commercial use). It paints on a card of 24 GB. [y/N] "
          read -r answer; case "$answer" in y|Y|yes|да|Да) ;; *) go=0; echo "${D}          not downloaded${X}" ;; esac
        fi
        [ $go = 1 ] && hf_into "${RS_ARTIST#"$ROOT"/}/Qwen-Image-2.1" goldhub/Ruach_Studio_Models_v2 "artwork/Qwen-Image-2.1/model_index.json" "artwork/Qwen-Image-2.1/scheduler/*" "artwork/Qwen-Image-2.1/tokenizer/*" "artwork/Qwen-Image-2.1/processor/*" "artwork/Qwen-Image-2.1/text_encoder/*" "artwork/Qwen-Image-2.1/vae/*" "artwork/Qwen-Image-2.1/transformer/*" "artwork/Qwen-Image-2.1/LICENSE*" "artwork/Qwen-Image-2.1/NOTICE" ;;   # paths: repo
      *) echo "--qwen takes 2512-q4, 2512-q6, 2.1 (several with commas)"; exit 2 ;;
    esac
  done
fi

# HERESY 1347 (Viktor 10.10.2026: «Залей в него все модели диффузные, что у нас накопились, и LoRA адаптеры, и настрой выборочное
# скачивание прямо в студии Художника»): the fp8 fine-tunes of Qwen-Image 2512 from our models repo, each only when asked for and
# asked again with its size, with 2512's own parts and Lightning when they are not here (as --qwen fetches them); only those whose
# authors let them be shared (Civitai: share and sell), the others are fetched by the user from Civitai itself. The same for the
# Artist's adapters.
if [ -n "$QFINE" ]; then
  Q_DIR="$RS_ARTIST/Qwen-Image-2512"
  for q in ${QFINE//,/ }; do
    case "$q" in
      jibmix-v6) f="JibMix QW2512 v6 fp8.safetensors"; who="Jib Mix Qwen v6 by J1B" ;;
      intorealism-v1) f="IntoRealism QW2512 v1 fp8.safetensors"; who="IntoRealism Qwen v1 by enzino" ;;
      real-v2) f="Real QW2512 v2 fp8.safetensors"; who="Real-Qwen-Image v2 by wikeeyang" ;;
      base-fp8) f="BASE QW2512 fp8_e4m3fn.safetensors"; who="Qwen-Image-2512 itself in fp8 (Civitai's own)" ;;
      *) echo "--qwen-fine takes jibmix-v6, intorealism-v1, real-v2, base-fp8 (several with commas)"; exit 2 ;;
    esac
    asked qwen-fine "Artwork: $who (an fp8 fine-tune of Qwen-Image-2512)"
    go=1
    if [ $MODE != check ] && [ $YES = 0 ] && ! [ -s "$Q_DIR/checkpoints/$f" ]; then
      printf "%s" "Download up to 38 GB (the fine-tune 20.4, Qwen-Image-2512's parts 16.8 and Lightning 0.85 when they are not here)? It paints on a card of 24 GB. [y/N] "
      read -r answer; case "$answer" in y|Y|yes|да|Да) ;; *) go=0; echo "${D}          not downloaded${X}" ;; esac
    fi
    if [ $go = 1 ]; then
      hf_into "${RS_ARTIST#"$ROOT"/}/Qwen-Image-2512 (its parts)" goldhub/Ruach_Studio_Models_v2 "artwork/Qwen-Image-2512/model_index.json" "artwork/Qwen-Image-2512/README.md" "artwork/Qwen-Image-2512/scheduler/*" "artwork/Qwen-Image-2512/tokenizer/*" "artwork/Qwen-Image-2512/text_encoder/*" "artwork/Qwen-Image-2512/vae/*" "artwork/Qwen-Image-2512/transformer/config.json"   # paths: repo
      hf_into "${RS_ARTIST#"$ROOT"/}/Qwen-Image-2512/lightning" goldhub/Ruach_Studio_Models_v2 "artwork/Qwen-Image-2512/lightning/Qwen-Image-2512-Lightning-8steps-V1.0-bf16.safetensors"   # paths: repo
      hf_into "${RS_ARTIST#"$ROOT"/}/Qwen-Image-2512/checkpoints/$f" goldhub/Ruach_Studio_Models_v2 "artwork/Qwen-Image-2512/checkpoints/$f"   # paths: repo
      [ -x "$(venv_exe .venv-art python)" ] || say_miss "$ROOT/.venv-art" "(the painters paint in their own environment: $ART_ENV_HOW)"
    fi
  done
fi
if [ -n "$ARTLORAS" ]; then
  asked art-loras "Artwork: the Artist's adapters shared by their authors (ten, 7.5 GB: Qwen-Image 2.1 and 2512)"
  # HERESY 1441: each known by its content (v2's MANIFEST.tsv): renamed, or moved into a folder of the user's own, it is not fetched again
  HF_EXPECT_EXTRA="--by-content --manifest goldhub/Ruach_Studio_Models_v2@$(pin goldhub/Ruach_Studio_Models_v2)" \
    hf_into "${RS_ARTIST#"$ROOT"/}/loras (shared by their authors)" goldhub/Ruach_Studio_Models_v2 "artwork/loras/*"   # paths: repo
fi

# HERESY 1086: the Studio's own LoRA trainer (lab/trainer), only when asked for, and asked again with its size.
# Comfy-Org's YuE2 file carries the network, the VAE and the text tokenizer at once; the latent cache needs
# MERT-v2-FullSong and Mothersuperior's realaudio tokenizer head. HERESY 1445 (Viktor 14.10.2026: «MERT, realaudio и Comfy YuE2
# клади в v2»): all three from v2, unchanged, their authors named (CC BY-NC 4.0 lets them be shared, not for gain, with credit;
# checked byte for byte against their repos at the pins). HERESY 1303: MERT comes with it,
# 2.5 GB: a fresh install fetches no checkpoints since rc4, and the card said «missing → tools/download-checkpoints.sh».
# HERESY 3277 (the night's leftover of 04.12.2026: «Строка скачки файла тренера 4.6B. В скачке Студии её нет»): ftw-bf16, the trainer file
# lab/training.py reads for a run on YuE2-RS-FTW-4.6B (FTW_CKPT), from the 4.6B's own repo at its pin (comfyui/, the published one) into
# models/comfy/checkpoints/ beside the 3B's, with the same MERT-v2-FullSong and tokenizer head
if [ -n "$TRAINER" ]; then
  T_REPO=goldhub/Ruach_Studio_Models_v2; T_FROM=Comfy-Org/YuE2; T_INC=""
  case "$TRAINER" in
    bf16) T_FILE=checkpoints/yue2_3b_bf16.safetensors; SIZE="7.8 GB" ;;   # paths: repo
    int8) T_FILE=checkpoints/yue2_3b_int8_convrot.safetensors; SIZE="4.0 GB" ;;   # paths: repo
    ftw-bf16) T_FILE=checkpoints/yue2_rs_ftw_4.6b_bf16.safetensors; T_INC=comfyui/yue2_rs_ftw_4.6b_bf16.safetensors; SIZE="9.8 GB"   # paths: repo
              T_REPO=goldhub/YuE2-RS-FTW-4.6B_v2; T_FROM=YuE2-RS-FTW-4.6B ;;
    *) echo "${R}--trainer takes bf16, int8 or ftw-bf16${X}"; exit 2 ;;
  esac
  [ -n "$T_INC" ] || T_INC="checkpoints/comfy/$T_FILE"   # paths: repo
  if [ "$T_REPO" = goldhub/Ruach_Studio_Models_v2 ]; then asked trainer "The LoRA trainer's base: Comfy-Org/YuE2 ($TRAINER)"
  else asked trainer "The LoRA trainer's base: YuE2-RS-FTW-4.6B's own trainer file (bf16)"; fi
  go=1
  MERT_DIR="$RS_MISC/MERT-v2-FullSong"
  MERT_SAY=""; [ -s "$MERT_DIR/model.safetensors" ] || MERT_SAY=", and MERT-v2-FullSong 2.5 GB"     # HERESY 1303
  if [ $MODE != check ] && [ $YES = 0 ] && { [ -n "$MERT_SAY" ] || ! hf_here $T_REPO "$T_INC"; }; then
    printf "%s" "Download $SIZE$MERT_SAY? [y/N] "
    read -r answer; case "$answer" in y|Y|yes|да|Да) ;; *) go=0; echo "${D}          not downloaded${X}" ;; esac
  fi
  [ $go = 1 ] && hf_into "${RS_COMFY#"$ROOT"/}/$T_FILE ($T_FROM)" $T_REPO "$T_INC"
  # HERESY 3328 (Viktor 08.12.2026: «v4 токенизатор к хуям»): the cache reads with the joint v9 head alone, the one weight of the tokenizer folder it
  # needs, from its own pin (the main pin holds the v4 head only), with its authors' card beside it (README.md: what it is, CC BY-NC 4.0); the folder
  # keeps the name of Mothersuperior's repository
  TREV=$(awk -v k="goldhub/Ruach_Studio_Models_v2#tokenizer-v9" '$1 == k {print $2; exit}' "$PINS" 2>/dev/null)
  if [ -z "$TREV" ]; then say_fail "the tokenizer head (v9)" "(heresy/hf-revisions.txt pins no goldhub/Ruach_Studio_Models_v2#tokenizer-v9)"
  else PIN_AS="$TREV" hf_into "${RS_ENGINE_TOKENIZERS#"$ROOT"/}/yue2-mothersuperior-realaudio-tokenizer-v4 (its v9 head and its card)" goldhub/Ruach_Studio_Models_v2 \
         "checkpoints/yue2-mothersuperior-realaudio-tokenizer-v4/tokenizer_head_joint_v9.safetensors" "checkpoints/yue2-mothersuperior-realaudio-tokenizer-v4/README.md"   # paths: repo
  fi
  if [ $go = 1 ] || [ $MODE = check ]; then hf_into "${RS_MISC#"$ROOT"/}/MERT-v2-FullSong (m-a-p)" goldhub/Ruach_Studio_Models_v2 "checkpoints/MERT-v2-FullSong/*"      # HERESY 1303: here, fetched, or said · paths: repo
  elif [ -s "$MERT_DIR/model.safetensors" ]; then say_here "$MERT_DIR" "(m-a-p/MERT-v2-FullSong)"
  else say_miss "$MERT_DIR" "(2.5 GB: --trainer fetches it with the base)"; fi
fi

# HERESY 1285 (Viktor 09.10.2026: «BF16 не скачалась, потому что ты честно вычислил backbone для 16GB VRAM, но, на эту видеокарту
# RTX5000 можно ли будет со студии докачать BF16?»): another backbone beside the one the install took, asked with its size.
# A card of compute 7.5 (Turing: Quadro RTX, RTX 20xx) has no BF16 tensor cores: BF16 runs there, slower than Q8_0
if [ -n "$BACKBONE" ]; then
  case "$BACKBONE" in BF16) B_SIZE="7.2 GB" ;; Q8_0) B_SIZE="3.8 GB" ;; Q6_K) B_SIZE="2.9 GB" ;; Q5_K_M) B_SIZE="2.6 GB" ;;
    *) echo "${R}--backbone takes BF16, Q8_0, Q6_K or Q5_K_M${X}"; exit 2 ;; esac
  B_FILE="$(rs_engine_gguf "YuE2-3B-$BACKBONE.gguf")"
  asked backbone "The backbone YuE2-3B $BACKBONE (m-a-p's YuE2 as GGUF: Serveurperso/YuE2-GGUF)"
  if [ -s "$B_FILE" ]; then say_here "$B_FILE" "(download-models.sh)"
  elif [ $MODE = check ]; then say_miss "$B_FILE" "($B_SIZE: --backbone $BACKBONE fetches it)"
  else
    go=1
    if [ $YES = 0 ]; then
      CAP=$(nvidia-smi --query-gpu=compute_cap --format=csv,noheader 2>/dev/null | sort -n | tail -1)
      [ "$BACKBONE" = BF16 ] && [ "${CAP%%.*}" -lt 8 ] 2>/dev/null && echo "${Y}          this card (compute $CAP) has no BF16 tensor cores: BF16 runs, slower than Q8_0${X}"
      printf "%s" "Download $B_SIZE? The Studio's Engine (Compute) chooses between the backbones after its next start. [y/N] "
      read -r answer; case "$answer" in y|Y|yes|да|Да) ;; *) go=0; echo "${D}          not downloaded${X}" ;; esac
    fi
    if [ $go = 1 ]; then
      if again bash "$ROOT/download-models.sh" --quant "$BACKBONE" && [ -s "$B_FILE" ]; then say_got "$B_FILE" "(download-models.sh, $B_SIZE)"
      else say_fail "$B_FILE" "(download-models.sh: $(why))"; fi
    fi
  fi
fi

# HERESY 1490 (Viktor 16.10.2026: «Не забудь прикрутить скачивание этих GGUF в студии и выбор активной модели к базовым m-a-p весам»):
# the IRA merge beside m-a-p's backbones, from its own repo at its pin, asked with its size
if [ -n "$IRA" ]; then
  case "$IRA" in BF16) I_SIZE="7.2 GB" ;; Q8_0) I_SIZE="3.8 GB" ;; Q6_K) I_SIZE="2.9 GB" ;;
    *) echo "${R}--ira takes BF16, Q8_0 or Q6_K${X}"; exit 2 ;; esac
  asked ira "The IRA merge $IRA (YuE2-3B with Mothersuperior's Instrumental and Real Audio folded in: goldhub/YuE2-3B-Ruach_Studio-IRA-Merge)"
  go=1
  if [ $MODE = fetch ] && [ $YES = 0 ] && [ ! -s "$(rs_engine_gguf "YuE2-3B-IRA-$IRA.gguf")" ]; then
    printf "%s" "Download $I_SIZE? The Studio's Engine (Compute) chooses it beside m-a-p's backbones after its next start. [y/N] "
    read -r answer; case "$answer" in y|Y|yes|да|Да) ;; *) go=0; echo "${D}          not downloaded${X}" ;; esac
  fi
  [ $go = 1 ] && hf_into_at "${RS_ENGINE_LEGACY#"$ROOT"/}/YuE2-3B-IRA-$IRA.gguf (Ruach Studio's IRA merge)" goldhub/YuE2-3B-Ruach_Studio-IRA-Merge "$RS_ENGINE_LEGACY" "YuE2-3B-IRA-$IRA.gguf"
fi

# HERESY 1689 (Viktor 21.10.2026: «Собирай IRAE* мёрджи, пушай их в IRA репо и прикручивай к загрузчику»): an IRAE merge, IRA with monsterovich's
# Epic Trailer adapter folded in on top (IRAE 0.32 / 0.32, IRAEv2 0.28 / 0.24, IRAEv3 0.5 / 0.375), from the IRA repo at its pin, asked with its size
if [ -n "$IRAE" ]; then
  # HERESY 1708: and IRAE-IR, IRAE-IRv2 (Industrial Rock on top: experimental, highly unstable on lyrics, mostly for rock instrumentals)
  case "$IRAE" in IRAE-BF16|IRAEv2-BF16|IRAEv3-BF16|IRAE-IR-BF16|IRAE-IRv2-BF16) E_SIZE="7.2 GB" ;; IRAE-Q8_0|IRAEv2-Q8_0|IRAEv3-Q8_0|IRAE-IR-Q8_0|IRAE-IRv2-Q8_0) E_SIZE="3.8 GB" ;;
    IRAE-Q6_K|IRAEv2-Q6_K|IRAEv3-Q6_K|IRAE-IR-Q6_K|IRAE-IRv2-Q6_K) E_SIZE="2.9 GB" ;;
    *) echo "${R}--irae takes IRAE, IRAEv2, IRAEv3, IRAE-IR or IRAE-IRv2 with -BF16, -Q8_0 or -Q6_K (IRAEv2-Q8_0)${X}"; exit 2 ;; esac
  asked irae "The $IRAE merge (IRA with monsterovich's Epic Trailer adapter folded in on top: goldhub/YuE2-3B-Ruach_Studio-IRA-Merge)"
  go=1
  if [ $MODE = fetch ] && [ $YES = 0 ] && [ ! -s "$(rs_engine_gguf "YuE2-3B-$IRAE.gguf")" ]; then
    printf "%s" "Download $E_SIZE? The Studio's Engine (Compute) chooses it beside m-a-p's backbones after its next start. [y/N] "
    read -r answer; case "$answer" in y|Y|yes|да|Да) ;; *) go=0; echo "${D}          not downloaded${X}" ;; esac
  fi
  [ $go = 1 ] && hf_into_at "${RS_ENGINE_LEGACY#"$ROOT"/}/YuE2-3B-$IRAE.gguf (Ruach Studio's $IRAE merge)" goldhub/YuE2-3B-Ruach_Studio-IRA-Merge "$RS_ENGINE_LEGACY" "YuE2-3B-$IRAE.gguf"
fi

# HERESY 1794 (Viktor 25.10.2026: «2.4 ep - самый безопасный, и пусть он будет базовой моделью»; «Привязывай все эти варианты в Студию и в
# downloader»): Ruach Studio's own fine-tune, YuE2-RS-FW, folded into m-a-p's base at seven points of its training (epoch x strength), from
# goldhub/YuE2-RS-Finetunes. HERESY 2074 (Viktor 05.11.2026: «Давай, быстрецом гоним всё до и для среза 2.0.6»): the install brings the Studio's default,
# RS-TW 2.0x0.75 (2065, below), at the quant of m-a-p's backbone here (start.sh starts it when settings.json names no model); RS-FW 2.4x0.75, the
# safest of the First Wave, only where the pinned repo has no RS-TW yet; there is no Q5_K_M of either, so a Q5_K_M install keeps m-a-p's alone.
# --fw fetches any of the seven, asked.
FW_REPO=goldhub/YuE2-RS-Finetunes
FTW_REPO=goldhub/YuE2-RS-FTW-4.6B_v2   # HERESY 3436: v2; HERESY 3140: the Studio's default from 2.1.0, from its own repo (its GGUFs at the root), into models/engine/yue2/
# HERESY 2065 (Viktor 04.11.2026: «выставляй дефолтную модель в Студии — RS-TW-2.0 для среза 2.0.6. Она у нас лучшая и безопасная по силе слияния»): the part brings RS-TW 2.0x0.75
# at that quant when it is here already or the repo has it at its pin; RS-FW 2.4x0.75, as before, where the pinned repo has no RS-TW yet (said aloud).
# Offline (the pinned file list unread) it is RS-TW, as on any other day: the row then says «unknown», as RS-FW's would
if want fw; then
  FWQ=""; for q in BF16 Q8_0 Q6_K; do [ -s "$(rs_engine_gguf "YuE2-3B-$q.gguf")" ] && { FWQ=$q; break; }; done
  # 08.11.2026: an install of 2.0.7 brings the default merge alone, without m-a-p's backbone beside it: its quant then
  [ -z "$FWQ" ] && for q in BF16 Q8_0 Q6_K; do for m in RS-TW-2.0x0.75 RS-FW-2.4x0.75; do [ -s "$(rs_engine_gguf "YuE2-3B-$m-$q.gguf")" ] && { FWQ=$q; break 2; }; done; done
  # HERESY 3140 (Viktor 01.12.2026: «включать нашу 4.6B модель + x3 v1 декодер основными по дефолту»): the part is the Studio's default model:
  # YuE2-RS-FTW-4.6B at Q8_0 (Q6_K where the backbone here is Q6_K) once heresy/hf-revisions.txt pins its repo and the pinned list holds it;
  # RS-TW 2.0x0.75 as before until then (said aloud)
  FTWQ=""; case "$FWQ" in BF16|Q8_0) FTWQ=Q8_0 ;; Q6_K) FTWQ=Q6_K ;; esac
  # HERESY 3182: with no BF16, Q8_0 or Q6_K here, a 4.6B asked for by --ftw is the Studio's default all the same (lab/default_model.py's DEFAULTS)
  if [ -z "$FWQ" ]; then for q in Q8_0 Q6_K BF16; do [ -s "$(rs_engine_gguf "YuE2-RS-FTW-4.6B-$q.gguf")" ] && { FTWQ=$q; break; }; done; fi
  FWM=RS-TW-2.0x0.75
  if [ -n "$FTWQ" ] && [ "$(pin $FTW_REPO)" != main ]; then
    if [ -s "$(rs_engine_gguf "YuE2-RS-FTW-4.6B-$FTWQ.gguf")" ]; then FWM=RS-FTW-4.6B
    else
      case "$(hf_complete $FTW_REPO "$(pin $FTW_REPO)" "$RS_ENGINE_YUE2" --include "YuE2-RS-FTW-4.6B-$FTWQ.gguf" 2>&1)" in *"no files matched"*) ;; *) FWM=RS-FTW-4.6B ;; esac
    fi
  fi
  if [ $FWM = RS-FTW-4.6B ]; then
    part fw "The Studio's default model: YuE2-RS-FTW-4.6B $FTWQ"
    hf_into_at "${RS_ENGINE_YUE2#"$ROOT"/}/YuE2-RS-FTW-4.6B-$FTWQ.gguf (YuE2-RS-FTW-4.6B, the Studio's default)" $FTW_REPO "$RS_ENGINE_YUE2" "YuE2-RS-FTW-4.6B-$FTWQ.gguf"
  elif [ -z "$FWQ" ]; then
    # HERESY 3182 (the 2.1.0 Windows soak, round 1, 02.12.2026: a CPU VM's Engine → Models titled this part «Ruach Studio's own fine-tune: RS-TW
    # 2.0x0.75, the Studio's default», all here with no row, where no RS-TW was and none could come): no BF16, Q8_0 or Q6_K backbone or merge here is
    # a Q5_K_M machine (the processor, a card under 4.5 GB), and there is no 4.6B or fine-tune below Q6_K (3140): its default is m-a-p's YuE2-3B
    # Q5_K_M, the install's own, said as such with its row; with no backbone at all, the row says so (launcher/fetch_heresy.py's fwpart, its twin)
    B5="$(rs_engine_gguf YuE2-3B-Q5_K_M.gguf)"
    if [ -s "$B5" ]; then part fw "The Studio's default model: m-a-p's YuE2-3B Q5_K_M (no YuE2-RS-FTW-4.6B or fine-tune below Q6_K)"
      say_here "${B5#"$ROOT"/} (m-a-p's YuE2-3B, the Studio's default here)" "(the install's, at this machine's quant)"
    else part fw "The Studio's default model: m-a-p's YuE2-3B (not here yet: the install brings it)"
      say_miss "${RS_ENGINE_YUE2#"$ROOT"/} (m-a-p's YuE2-3B)" "(no backbone here: the install brings the one this machine takes)"
    fi
  else
  if [ -n "$FWQ" ] && [ ! -s "$(rs_engine_gguf "YuE2-3B-$FWM-$FWQ.gguf")" ]; then
    case "$(hf_complete $FW_REPO "$(pin $FW_REPO)" "$RS_ENGINE_FINETUNES/$FWM" --include "YuE2-3B-$FWM-$FWQ.gguf" 2>&1)" in *"no files matched"*) FWM=RS-FW-2.4x0.75 ;; esac
  fi
  if [ $FWM = RS-TW-2.0x0.75 ]; then part fw "Ruach Studio's own fine-tune: RS-TW 2.0x0.75, the Studio's default"
    [ -n "$FTWQ" ] && echo "${D}          YuE2-RS-FTW-4.6B is not pinned in this Studio's heresy/hf-revisions.txt yet, or not in its repo at the pin: RS-TW 2.0x0.75, as before${X}"
  else
    part fw "Ruach Studio's own fine-tune: RS-FW 2.4x0.75, the Studio's default"
    echo "${D}          RS-TW 2.0x0.75 is not in $FW_REPO at its pin yet: RS-FW 2.4x0.75, as before${X}"
  fi
  hf_into_at "${RS_ENGINE_FINETUNES#"$ROOT"/}/$FWM/YuE2-3B-$FWM-$FWQ.gguf (Ruach Studio's own fine-tune, the default)" $FW_REPO "$RS_ENGINE_FINETUNES/$FWM" "YuE2-3B-$FWM-$FWQ.gguf"
  fi
fi
if [ -n "$FW" ]; then
  case "$FW" in 0.7x0.75-*|1.5x0.75-*|2.4x0.75-*|3.4x0.7-*|3.4x0.75-*|4.0x0.65-*|4.0x0.7-*) ;; *) FW=none ;; esac
  case "$FW" in *-BF16) F_SIZE="7.2 GB" ;; *-Q8_0) F_SIZE="3.8 GB" ;; *-Q6_K) F_SIZE="2.9 GB" ;;
    *) echo "${R}--fw takes 0.7x0.75, 1.5x0.75, 2.4x0.75, 3.4x0.7, 3.4x0.75, 4.0x0.65 or 4.0x0.7 with -BF16, -Q8_0 or -Q6_K (2.4x0.75-Q8_0)${X}"; exit 2 ;; esac
  asked fw "The RS-FW merge $FW (Ruach Studio's own fine-tune folded into YuE2-3B: $FW_REPO)"
  go=1
  if [ $MODE = fetch ] && [ $YES = 0 ] && [ ! -s "$(rs_engine_gguf "YuE2-3B-RS-FW-$FW.gguf")" ]; then
    printf "%s" "Download $F_SIZE? The Studio's Engine (Compute) chooses it beside m-a-p's backbones after its next start. [y/N] "
    read -r answer; case "$answer" in y|Y|yes|да|Да) ;; *) go=0; echo "${D}          not downloaded${X}" ;; esac
  fi
  [ $go = 1 ] && hf_into_at "${RS_ENGINE_FINETUNES#"$ROOT"/}/RS-FW-${FW%-*}/YuE2-3B-RS-FW-$FW.gguf (Ruach Studio's RS-FW $FW merge)" $FW_REPO "$RS_ENGINE_FINETUNES/RS-FW-${FW%-*}" "YuE2-3B-RS-FW-$FW.gguf"
fi
# HERESY 2071 (Viktor 04.11.2026: «Push both to HF YuE2-RS-Finetunes as full sets … Write them into the downloader»): RS-TW, the Tsunami Wave,
# trained on the merged weights of RS-FW 2.4x0.75 and folded back into them at epoch 2.0, two strengths: 2.0x0.75 the safe balance, 2.0x0.9
# the boldest, with no promise of stability. From the same repo as RS-FW; --tw fetches either at a quant, asked.
if [ -n "$TW" ]; then
  case "$TW" in 2.0x0.75-*|2.0x0.9-*) ;; *) TW=none ;; esac
  case "$TW" in *-BF16) T_SIZE="7.2 GB" ;; *-Q8_0) T_SIZE="3.8 GB" ;; *-Q6_K) T_SIZE="2.9 GB" ;;
    *) echo "${R}--tw takes 2.0x0.75 or 2.0x0.9 with -BF16, -Q8_0 or -Q6_K (2.0x0.75-Q8_0)${X}"; exit 2 ;; esac
  asked tw "The RS-TW merge $TW (Ruach Studio's Tsunami Wave folded into RS-FW 2.4x0.75: $FW_REPO)"   # HERESY 2125: the wave by its name
  go=1
  if [ $MODE = fetch ] && [ $YES = 0 ] && [ ! -s "$(rs_engine_gguf "YuE2-3B-RS-TW-$TW.gguf")" ]; then
    printf "%s" "Download $T_SIZE? The Studio's Engine (Compute) chooses it beside m-a-p's backbones after its next start. [y/N] "
    read -r answer; case "$answer" in y|Y|yes|да|Да) ;; *) go=0; echo "${D}          not downloaded${X}" ;; esac
  fi
  [ $go = 1 ] && hf_into_at "${RS_ENGINE_FINETUNES#"$ROOT"/}/RS-TW-${TW%-*}/YuE2-3B-RS-TW-$TW.gguf (Ruach Studio's RS-TW $TW merge)" $FW_REPO "$RS_ENGINE_FINETUNES/RS-TW-${TW%-*}" "YuE2-3B-RS-TW-$TW.gguf"
fi

# HERESY 3140 (Viktor 01.12.2026: «модель 4.6B тянем из её собственного репо»): YuE2-RS-FTW-4.6B at a quant, from its own repo at its pin, asked
if [ -n "$FTW" ]; then
  case "$FTW" in Q8_0) FTW_SIZE="4.9 GB" ;; Q6_K) FTW_SIZE="3.8 GB" ;; BF16) FTW_SIZE="9.2 GB" ;;
    *) echo "${R}--ftw takes Q8_0, Q6_K or BF16${X}"; exit 2 ;; esac
  asked ftw "YuE2-RS-FTW-4.6B $FTW (the Studio's default model, m-a-p's YuE2-3B grown to 38 layers: $FTW_REPO)"
  if [ "$(pin $FTW_REPO)" = main ]; then
    say_fail "${RS_ENGINE_YUE2#"$ROOT"/}/YuE2-RS-FTW-4.6B-$FTW.gguf" "($FTW_REPO is not pinned in heresy/hf-revisions.txt: a repo of ours is fetched only at a pin)"
  else
    go=1
    if [ $MODE = fetch ] && [ $YES = 0 ] && [ ! -s "$(rs_engine_gguf "YuE2-RS-FTW-4.6B-$FTW.gguf")" ]; then
      printf "%s" "Download $FTW_SIZE? The Studio's Engine (Compute) chooses it beside the other backbones after its next start. [y/N] "
      read -r answer; case "$answer" in y|Y|yes|да|Да) ;; *) go=0; echo "${D}          not downloaded${X}" ;; esac
    fi
    [ $go = 1 ] && hf_into_at "${RS_ENGINE_YUE2#"$ROOT"/}/YuE2-RS-FTW-4.6B-$FTW.gguf (YuE2-RS-FTW-4.6B $FTW)" $FTW_REPO "$RS_ENGINE_YUE2" "YuE2-RS-FTW-4.6B-$FTW.gguf"
  fi
fi

# HERESY 1285 (Viktor 09.10.2026: «LoRA пока что не скачались. Только Standard VAE»): the LoRAs the 💎 sets were made with come
# with the install, each under the name their takes use: the Kit's library (11 adapters from 8 repos, 1.3 GB) and the Studio's
# own (six voices, the duduk and the shofar, 0.8 GB; HERESY 1445: from goldhub/Ruach_Studio_Models_v2, as goldhub/Ruach_Studio_LoRAs has them)
if want loras; then
  part loras "LoRAs: the Kit's library and Ruach Studio's own"
  if [ $MODE = check ]; then
    if bash "$ROOT/tools/download-loras.sh" --verify >"$LOG" 2>&1; then say_here "loras/ (the Kit's library)" "(tools/download-loras.sh)"
    else say_miss "loras/ (the Kit's library)" "(tools/download-loras.sh: $(why))"; fi
  else
    if again bash "$ROOT/tools/download-loras.sh"; then
      sum=$(grep -a "^loras" "$LOG" | tail -1 | sed 's/\x1b\[[0-9;]*m//g' | tr -s ' ' | cut -c7-120)
      case "$sum" in "downloaded 0 "*) say_here "loras/ (the Kit's library)" "($sum)" ;; *) say_got "loras/ (the Kit's library)" "($sum)" ;; esac
    else say_fail "loras/ (the Kit's library)" "(tools/download-loras.sh: $(why))"; fi
  fi
  OWN="$ROOT/tmp/fetch-ruach-loras.out"
  "$HPY" "$ROOT/heresy/fetch-ruach-loras.py" $([ $MODE = check ] && echo --check) $([ $MODE = replace ] && echo --replace) >"$OWN" 2>&1
  grep -av "^#counts " "$OWN" | grep -av "^[[:space:]]*$"
  # HERESY 1289: its verdicts into the list too, as the others' (the first word the verdict, the rest what and its words)
  if [ -n "$LIST" ]; then
    grep -av "^#counts " "$OWN" | grep -av "^[[:space:]]*$" | sed 's/\x1b\[[0-9;]*m//g' | while read -r st rest; do note "$st" "$rest" ""; done
  fi
  c=$(grep -a "^#counts " "$OWN" | tail -1)
  if [ -n "$c" ]; then
    n() { local v; v=$(echo "$c" | grep -o "$1=[0-9]*" | cut -d= -f2); echo "${v:-0}"; }
    have=$((have + $(n here))); got=$((got + $(n fetched))); miss=$((miss + $(n missing))); failed=$((failed + $(n failed))); odd=$((odd + $(n differs)))   # HERESY 1296
  else
    say_fail "loras/ (the Studio's own)" "(heresy/fetch-ruach-loras.py said nothing to count)"
  fi
fi

echo
echo "${D}Your own LoRAs go into loras/, a folder each, with an entry in loras/sources.json.${X}"
echo "here ${G}$have${X} · unknown $unknown · differs $([ $odd -gt 0 ] && echo "$Y")$odd${X} · fetched ${G}$got${X} · missing $([ $miss -gt 0 ] && echo "$Y")$miss${X} · failed $([ $failed -gt 0 ] && echo "$R")$failed${X}"
if [ -n "$LIST" ]; then   # HERESY 1289: the run is over: its list takes the last one's place, with its counts and when
  note "#sum" "$have $unknown $odd $got $miss $failed" "$MODE $(date +%s)"
  mv -f "$LIST" "${LIST%.part}"
fi
[ $failed = 0 ]
