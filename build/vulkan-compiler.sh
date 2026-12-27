#!/bin/bash
# HERESY 3527: a shader compiler and Vulkan headers that know what ggml's Vulkan engine can use.
#
# ggml asks the compiler (glslc) at configure time which extensions it knows, and leaves out, without a word, the kernels of those it does not.
# Ubuntu 24.04's own glslc (2023.8) and headers (1.3.275) know neither GL_EXT_bfloat16 nor GL_EXT_integer_dot_product: an engine built with
# them never multiplies BF16 weights in a card's matrix units and has no integer path for quantised ones, whatever the card and its driver can.
# Where the system's own are enough, they are used. Where not, LunarG's Vulkan SDK of the version the Windows package is built with comes once
# from its makers, checked by its SHA-256, and only its glslc and headers are kept, in vulkan-sdk/ beside this script: no sudo, nothing outside
# this folder. The Vulkan loader the engine links with stays the system's.
#
#   vulkan-compiler.sh         prints «-DName=value» for cmake, a line each, or nothing when the system's own are enough; what it does goes to stderr.
#                              Never fails the build: with no network it says what the engine goes without
#   RUACH_VULKAN_SDK=system    never fetch: build with what is here
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VERSION=1.4.313.0
SHA256=4e957b66ade85eeaee95932aa7e3b45aea64db373c58a5eaefc8228cc71445c2       # LunarG's own: https://sdk.lunarg.com/sdk/sha/1.4.313.0/linux/vulkansdk-linux-x86_64-1.4.313.0.tar.xz.json
URL="${RUACH_VULKAN_SDK_URL:-https://sdk.lunarg.com/sdk/download/$VERSION/linux/vulkansdk-linux-x86_64-$VERSION.tar.xz}"   # a mirror or a file:// of the same archive
SDK="$HERE/vulkan-sdk/$VERSION"
TESTS="$HERE/ggml/src/ggml-vulkan/vulkan-shaders/feature-tests"
say() { echo "  $*" >&2; }

# the kernels an engine built with this glslc ($1) and these headers ($2, a folder, or empty for the system's) goes without, in words
lacks() {
    local out="" core="" f d
    if [ -n "$2" ]; then core="$2/vulkan/vulkan_core.h"; else
        for d in /usr/include /usr/local/include; do [ -f "$d/vulkan/vulkan_core.h" ] && { core="$d/vulkan/vulkan_core.h"; break; }; done
    fi
    for f in bfloat16 integer_dot; do
        [ -f "$TESTS/$f.comp" ] || continue
        "$1" -o /dev/null -fshader-stage=compute --target-env=vulkan1.3 "$TESTS/$f.comp" >/dev/null 2>&1 || out="$out $f"
    done
    case "$out" in *bfloat16*) ;; *) [ -n "$core" ] && ! grep -q VK_KHR_shader_bfloat16 "$core" && out="$out bfloat16" ;; esac
    case "$out" in *bfloat16*) echo -n "BF16 in the matrix units" ;; esac
    case "$out" in *bfloat16*integer_dot*|*integer_dot*bfloat16*) echo -n ", " ;; esac
    case "$out" in *integer_dot*) echo -n "the integer path of quantised models" ;; esac
}

use() { printf '%s\n' "-DVulkan_GLSLC_EXECUTABLE=$SDK/bin/glslc" "-DVulkan_INCLUDE_DIR=$SDK/include" "-DSPIRV-Headers_DIR=$SDK/share/cmake/SPIRV-Headers"; }

GLSLC="$(command -v glslc 2>/dev/null || true)"
MISSING="everything (there is no glslc)"
[ -n "$GLSLC" ] && MISSING="$(lacks "$GLSLC" "")"
[ -n "$MISSING" ] || exit 0

if [ -x "$SDK/bin/glslc" ] && [ -z "$(lacks "$SDK/bin/glslc" "$SDK/include")" ]; then
    say "shader compiler: LunarG's $VERSION in ${SDK#"$HERE"/} (the system's own does not know: $MISSING)"
    use; exit 0
fi

without() {
    say "⚠ $1"
    say "  the Vulkan engine is built with the system's own compiler and goes without: $MISSING. It sings all the same, slower with a BF16 model"
    exit 0
}
[ "${RUACH_VULKAN_SDK:-}" = system ] && without "RUACH_VULKAN_SDK=system: no newer shader compiler fetched"
[ "$(uname -s)/$(uname -m)" = Linux/x86_64 ] || without "LunarG has a ready shader compiler for x86_64 Linux only"
for t in curl tar xz sha256sum; do command -v $t >/dev/null 2>&1 || without "$t is not here to fetch a newer shader compiler with"; done

say "shader compiler: the system's own does not know: $MISSING"
say "  fetching LunarG's Vulkan SDK $VERSION once (326 MB; its glslc and headers, 36 MB, are kept in ${SDK#"$HERE"/})"
TMP="$HERE/vulkan-sdk/.fetch-$$"
trap 'rm -rf "$TMP"' EXIT
mkdir -p "$TMP/out" || without "no room to write ${TMP#"$HERE"/}"
curl -fsSL --retry 3 --connect-timeout 20 --speed-limit 1000 --speed-time 60 -o "$TMP/sdk.tar.xz" "$URL" || without "LunarG's Vulkan SDK $VERSION did not come down"
echo "$SHA256  $TMP/sdk.tar.xz" | sha256sum -c --status || without "LunarG's Vulkan SDK $VERSION came down with another SHA-256 than its makers gave: not used"
tar xJf "$TMP/sdk.tar.xz" -C "$TMP/out" --strip-components=1 "$VERSION"/LICENSE.txt "$VERSION"/x86_64/bin/glslc "$VERSION"/x86_64/include/vulkan \
    "$VERSION"/x86_64/include/vk_video "$VERSION"/x86_64/include/spirv "$VERSION"/x86_64/share/cmake/SPIRV-Headers || without "LunarG's Vulkan SDK $VERSION did not unpack"
mv "$TMP/out/LICENSE.txt" "$TMP/out/x86_64/"
STILL="$(lacks "$TMP/out/x86_64/bin/glslc" "$TMP/out/x86_64/include")"
[ -z "$STILL" ] || without "LunarG's glslc $VERSION does not run here"
rm -rf "$SDK" && mv "$TMP/out/x86_64" "$SDK" || without "no room to write ${SDK#"$HERE"/}"
use
