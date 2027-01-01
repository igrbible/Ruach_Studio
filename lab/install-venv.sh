#!/bin/bash
# HERESY 1080 (Viktor 02.10.2026): the Studio has ONE Python environment, Ruach_Studio/.venv, and every
# script and unit names it. This makes it: torch (CUDA 12.8), audio-separator, faster-whisper and the lab's
# requirements; the Kit's downloader (huggingface_hub, pinned in tools/downloader-requirements.txt) and
# its converter's packages (gguf, mir_eval, pretty_midi) live in it too.
#
# HERESY 1167 (Viktor 05.10.2026: «отдельный venv для художника с transformers 5 - это стоит того»): the artist has its own,
# Ruach_Studio/.venv-art, from lab/requirements-art.txt:   install-venv.sh --art   (the art only; a plain run makes both)
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# HERESY 1984: pip keeps no copy of the wheels it fetched: 8.7 GB for the two environments (measured 01.11.2026), which it kept in ~/.cache/pip,
# outside the Studio, unsaid; an update fetches only what changed either way
export PIP_NO_CACHE_DIR=1
# HERESY 3300 (the 2.1.2 Windows VM round 3: on a line of 50-80 KB/s uv gave up on PyTorch's index after its own 30 s and the install stopped): pip's
# own 15 s for a read stops a CUDA wheel of 900 MB on such a line the same way; 300 s and five retries, as the Windows install gives uv (what you set stays)
export PIP_DEFAULT_TIMEOUT="${PIP_DEFAULT_TIMEOUT:-300}" PIP_RETRIES="${PIP_RETRIES:-5}"
# HERESY 3592 (28.12.2026: numpy 2.6.0 came out, numba refused it, and new installs found no set of packages, with no line of ours changed): the packages
# go in under the exact versions that were tried (lab/constraints/), so that a stranger's release breaks nobody's install. A set that cannot be met
# any more falls back once to the loose list, and says so; a line that broke does not: that is said by pip, and run again it goes on
held() {                 # held PIP SET ARGS…: pip install -q ARGS under lab/constraints/SET.txt
    local pip="$1" c="$ROOT/lab/constraints/$2.txt" said rc; shift 2
    [ -f "$c" ] || { "$pip" install -q "$@"; return; }
    said="$(mktemp)"; rc=0
    [ "${1:-}" = -U ] || set -- --build-constraint "$ROOT/lab/constraints/build.txt" "$@"   # what a package that comes as source is built with (pip 25.3 on)
    "$pip" install -q -c "$c" "$@" 2> >(tee "$said" >&2) || rc=$?
    if [ $rc != 0 ] && sleep 1 && grep -qE 'No matching distribution|ResolutionImpossible|conflicting dependencies|metadata-generation-failed|Failed (to build|building wheel)|404 Client Error' "$said" \
            && ! grep -qiE 'timed out|Temporary failure in name resolution|Connection (refused|reset|aborted)|Network is unreachable' "$said"; then
        echo "the versions this Studio was tried with cannot be had here any more; once more with the loose list, whatever fits"
        rc=0; "$pip" install -q "$@" 2> >(tee "$said" >&2) || rc=$?
        if [ $rc != 0 ] && sleep 1 && grep -qE 'No matching distribution|ResolutionImpossible|conflicting dependencies|metadata-generation-failed|Failed (to build|building wheel)' "$said"; then
            echo "One of the Studio's Python packages has no version that fits this Studio. This is ours to mend, not your internet line: please send us the lines above, and look at the release page for a fix."
        fi
    fi
    rm -f "$said"; return $rc
}
art_venv() {
    local A="$ROOT/.venv-art"
    [ -x "$A/bin/python" ] || python3.12 -m venv "$A"
    held "$A/bin/pip" art-linux -U pip wheel
    held "$A/bin/pip" art-linux -r "$ROOT/lab/requirements-art.txt"
    "$A/bin/python" -c "import torch, transformers, diffusers, gguf; print('ok art: torch', torch.__version__, 'cuda', torch.cuda.is_available(), 'transformers', transformers.__version__, 'diffusers', diffusers.__version__)"
}
if [ "${1:-}" = "--art" ]; then art_venv; exit 0; fi
V="$ROOT/.venv"
[ -x "$V/bin/python" ] || python3.12 -m venv "$V"
held "$V/bin/pip" linux -U pip wheel
held "$V/bin/pip" linux torch torchaudio --index-url https://download.pytorch.org/whl/cu128
# HERESY 1137 (found by a fresh install of the release): UniverSR, the upscale's code, is cloned here at the commit
# the Studio was tested with and installed from that folder; pip cannot take a relative path in a requirements file
U="$ROOT/vendor/UniverSR"; UREV=d8636623fe0c0704296239c1d3d3c5b911ecb2e0
if [ ! -d "$U/.git" ]; then git clone -q https://github.com/woongzip1/UniverSR.git "$U"; fi
git -C "$U" checkout -q "$UREV"
held "$V/bin/pip" linux -r "$ROOT/lab/requirements.txt"
held "$V/bin/pip" linux -e "$U"
held "$V/bin/pip" linux -r "$ROOT/tools/downloader-requirements.txt" "gguf==0.19.0" "mir_eval==0.8.2" "pretty_midi==0.2.10"
mkdir -p "$ROOT/tmp" && "$V/bin/pip" freeze > "$ROOT/tmp/requirements-installed.txt"   # what went in here; lab/requirements-lock.txt stays the tested set
"$V/bin/python" -c "import torch, audio_separator, soundfile, faster_whisper, huggingface_hub; print('ok torch', torch.__version__, 'cuda', torch.cuda.is_available(), 'audio-separator', __import__('importlib.metadata').metadata.version('audio-separator'), 'hub', huggingface_hub.__version__)"
art_venv                                             # HERESY 1167: and the artist's own
