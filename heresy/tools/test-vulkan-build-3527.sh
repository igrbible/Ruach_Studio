#!/bin/bash
# HERESY 3527: build.sh's vulkan_build with a made-up cmake: which shader compiler the Vulkan engine is configured with, and when it is configured anew.
# No network, no compiler, no card, a second; in a folder with spaces and Cyrillic.
#   heresy/tools/test-vulkan-build-3527.sh [build.sh] [vulkan-compiler.sh of a build tree, to try it with no network too]
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC="${1:-$HERE/../root/build.sh}"; COMP="${2:-}"; bad=0
T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT
ROOT="$T/Студия с пробелом"; B="$ROOT/build/build-vulkan"; SDK="$ROOT/build/vulkan-sdk/1/bin/glslc"; mkdir -p "$ROOT/build" "$T/bin"
CFG="$T/configured"; R="" G="" Y="" X=""
printf '#!/bin/bash\nif [ "$1" = -S ]; then echo x >>"%s"; g="%s/bin/glslc"; for a; do case "$a" in -DVulkan_GLSLC_EXECUTABLE=*) g="${a#*=}" ;; esac; done; mkdir -p "$4"; echo "Vulkan_GLSLC_EXECUTABLE:FILEPATH=$g" >"$4/CMakeCache.txt"; fi\nexit 0\n' "$CFG" "$T" >"$T/bin/cmake"
printf '#!/bin/bash\nexit 0\n' >"$T/bin/glslc"; chmod +x "$T/bin/"*; export PATH="$T/bin:$PATH"
sdk() { mkdir -p "$(dirname "$SDK")"; cp "$T/bin/glslc" "$SDK"; }
gives() { printf '#!/bin/bash\n%s\n' "$1" >"$ROOT/build/vulkan-compiler.sh"; chmod +x "$ROOT/build/vulkan-compiler.sh"; }
step() { :; }
eval "$(sed -n '/^vulkan_build() {/,/^}/p' "$SRC")"
try() {   # try "what" <configured this time: 0 or 1> <the compiler in the cache afterwards>
    : >"$CFG"; local out; out="$(cd "$ROOT" && set -e && vulkan_build x soft 2>&1)" || { echo "FAIL  $1: vulkan_build says $out"; bad=1; return; }
    local n is; n=$(wc -l <"$CFG"); is="$(sed 's/^[^=]*=//' "$B/CMakeCache.txt")"
    if [ "$n" = "$2" ] && [ "$is" = "$3" ]; then echo "ok    $1"; else echo "FAIL  $1: configured $n times with «$is»: $out"; bad=1; fi
}
gives 'exit 0';                                          try "no newer compiler to be had: the system's own" 1 "$T/bin/glslc"
                                                         try "again: nothing configured anew" 0 "$T/bin/glslc"
sdk; gives "echo '-DVulkan_GLSLC_EXECUTABLE=$SDK'";      try "a newer one came: configured anew with it" 1 "$SDK"
                                                         try "again: nothing configured anew" 0 "$SDK"
gives 'exit 0'; rm -rf "$ROOT/build/vulkan-sdk";         try "it is gone and there is no network: back to the system's own" 1 "$T/bin/glslc"
rm "$ROOT/build/vulkan-compiler.sh";                     try "an engine tree without vulkan-compiler.sh: as before" 0 "$T/bin/glslc"
if [ -n "$COMP" ]; then
    mkdir -p "$ROOT/build/ggml/src/ggml-vulkan/vulkan-shaders"; cp "$COMP" "$ROOT/build/vulkan-compiler.sh"
    cp -r "$(dirname "$COMP")/ggml/src/ggml-vulkan/vulkan-shaders/feature-tests" "$ROOT/build/ggml/src/ggml-vulkan/vulkan-shaders/"
    printf '#!/bin/bash\nexit 1\n' >"$T/bin/glslc"       # a compiler that knows neither extension
    export RUACH_VULKAN_SDK_URL=http://127.0.0.1:9/none; try "the real vulkan-compiler.sh, an old glslc, no network: the build goes on" 0 "$T/bin/glslc"
fi
[ $bad = 0 ] && echo PASS || echo FAIL
exit $bad
