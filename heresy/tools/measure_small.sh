#!/bin/bash
# HERESY 3533: what the stems, the upscale, the 256 chain and the 4.6B really take of a card, and whether they go on one of 8 and of 6 GB, measured on
# one 24 GB card held down to 7 and to 5 GB (what Windows leaves of those). It is a cap, not the card: say so beside the numbers.
#
#   bash heresy/tools/measure_small.sh --gpu N [--studio DIR] [--lab DIR] [--only stems,upscale,chain,song] [--minutes 55] [--apply] [--plan]
#
#   --gpu N      the card, by nvidia-smi's index; it must be free (nothing over 600 MB on it), and is never shared with a training
#   --studio DIR the Studio whose models, .venv and engine are used (this one); --lab DIR the lab whose jobs are measured (the Studio's)
#   --apply      the peaks written into the lab's card_needs.json (then: commit it; every threshold follows the file)
#   --plan       what would run, nothing started
#
# How: the Python jobs under torch.cuda.set_per_process_memory_fraction (a job over it ends with «out of memory», as on the small card), the engine
# beside a process that holds the rest of the card, so ggml's own checks see the small one; each job's peak by its pid from nvidia-smi, five looks a
# second. Nothing of the Studio's is written: a copy of the lab in tmp/measure-small-DATE/, its sounds and its answers there. About 45 minutes.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
STUDIO="${RUACH_STUDIO:-$HOME/Ruach_Studio}"
[ -d "$HERE/../../lab" ] && STUDIO="$(cd "$HERE/../.." && pwd)"
args=("$@")
for ((i = 0; i < ${#args[@]}; i++)); do [ "${args[$i]}" = --studio ] && STUDIO="${args[$((i + 1))]}"; done
PY="$STUDIO/.venv/bin/python"; [ -x "$PY" ] || { echo "no .venv in $STUDIO (--studio DIR)"; exit 1; }
exec nice -n 5 "$PY" "$HERE/measure_small.py" --studio "$STUDIO" "$@"
