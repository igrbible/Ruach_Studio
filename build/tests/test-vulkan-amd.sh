#!/bin/bash
# HERESY 3525 to 3528 and 3540 with no AMD card: Mesa's lavapipe dressed as one by tests/fake-amd.c, and what ggml and the engine then choose.
#
#   tests/test-vulkan-amd.sh <build dir with test-vulkan-traits and, by -DGGML_BUILD_TESTS=ON, test-backend-ops>
#
# It proves the choices (which card is which, the wave size, the tile, the memory), never the speed or the sum on a real card's matrix units.
# HERESY 3540: with the switch off (no YUE2_AMD_NEW) every choice that changes speed or bits is 2.2.2's; with it on, the new one; a path's own name
# says that one alone, on or off, whatever the switch says. The mends (RDNA 1, the small window, the card's line) are there either way.
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
B="$(cd "$1" && pwd)"; bad=0
SDK="$(ls -d "$HERE"/../vulkan-sdk/*/include 2>/dev/null | tail -1)"
FAKE="$(mktemp -d)/fake-amd.so"; trap 'rm -rf "$(dirname "$FAKE")"' EXIT
cc -shared -fPIC ${SDK:+-I"$SDK"} -o "$FAKE" "$HERE/fake-amd.c" -ldl || { echo "FAIL fake-amd.c does not build: it needs headers that know BF16 (./vulkan-compiler.sh)"; exit 1; }
export VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/lvp_icd.json VK_DRIVER_FILES=/usr/share/vulkan/icd.d/lvp_icd.json GGML_VK_VISIBLE_DEVICES=0 CUDA_VISIBLE_DEVICES=
export LP_NUM_THREADS="${LP_NUM_THREADS:-4}"
unset YUE2_AMD_NEW YUE2_NAR_KV_PAD YUE2CPP_FP16_MATMUL YUE2_FP16_SUM16 GGML_VK_AMD_WAVE32 GGML_VK_AMD_LARGE_TILE
ON=YUE2_AMD_NEW=1
knows_bf16=0; grep -q "GGML_VULKAN_BFLOAT16_GLSLC_SUPPORT" "$B/build.ninja" 2>/dev/null && knows_bf16=1

check() {   # check "what" "the line wanted (a regex)" the output
    if grep -qaE -- "$2" <<<"$3"; then echo "ok    $1"; else echo "FAIL  $1: no «$2» in"; tail -5 <<<"$3" | sed 's/^/        /'; bad=1; fi
}
amd() { timeout 300 env LD_PRELOAD="$FAKE" "$@" 2>&1; }
T="$B/test-vulkan-traits"

echo "── the engine's own choices, the switch off: 2.2.2's"
check "lavapipe itself: nothing padded, BF16 left alone"      "^PASS" "$("$T" Vulkan0 0 0 0 2>&1)"
check "the processor: the same"                               "^PASS" "$("$T" CPU 0 0 0 2>&1)"
check "an AMD card without matrix units: not padded"          "^PASS" "$(amd FAKE_AMD=rdna2 "$T" Vulkan0 0 0 0)"
check "matrix units without BF16: not padded, BF16 left alone" "^PASS" "$(amd FAKE_AMD_COOPMAT=1 "$T" Vulkan0 0 0 0)"
check "YUE2_AMD_NEW=0 is off too"                             "^PASS" "$(amd YUE2_AMD_NEW=0 FAKE_AMD_COOPMAT=1 "$T" Vulkan0 0 0 0)"
check "FP16 asked by hand: ggml's own sums, as 2.2.2"         "^PASS" "$(amd FAKE_AMD_COOPMAT=1 YUE2CPP_FP16_MATMUL=1 "$T" Vulkan0 0 1 0)"
check "the card's line says the switch is off"                "new paths \(experimental\): off" "$(amd "$T" Vulkan0 0 0 0)"
check "a small BAR is said, the switch off"                   "Resizable BAR: no" "$(amd FAKE_AMD_NOREBAR=1 "$T" Vulkan0 0 0 0)"
echo "── one path by its own name, the switch off (the tester's hour)"
check "YUE2_NAR_KV_PAD=64 alone"                              "^PASS" "$(amd FAKE_AMD_COOPMAT=1 YUE2_NAR_KV_PAD=64 "$T" Vulkan0 64 0 0)"
check "FP16 products with FP32 sums alone"                    "^PASS" "$(amd FAKE_AMD_COOPMAT=1 YUE2CPP_FP16_MATMUL=1 YUE2_FP16_SUM16=0 "$T" Vulkan0 0 1 1)"
echo "── the engine's own choices, the switch on"
check "lavapipe itself: nothing changes on another maker's card" "^PASS" "$(env $ON "$T" Vulkan0 0 0 0 2>&1)"
check "nor on the processor"                                  "^PASS" "$(env $ON "$T" CPU 0 0 0 2>&1)"
check "an AMD card without matrix units: 64, BF16 left alone" "^PASS" "$(amd $ON FAKE_AMD=rdna2 "$T" Vulkan0 64 0 1)"
check "matrix units without BF16: 64, BF16 as FP16"           "^PASS" "$(amd $ON FAKE_AMD_COOPMAT=1 "$T" Vulkan0 64 1 1)"
check "the same, YUE2CPP_FP16_MATMUL=0: left alone"           "^PASS" "$(amd $ON FAKE_AMD_COOPMAT=1 YUE2CPP_FP16_MATMUL=0 "$T" Vulkan0 64 0 1)"
check "the same, YUE2_NAR_KV_PAD=0: not padded"               "^PASS" "$(amd $ON FAKE_AMD_COOPMAT=1 YUE2_NAR_KV_PAD=0 "$T" Vulkan0 0 1 1)"
check "the same, YUE2_FP16_SUM16=1: FP16 sums"                "^PASS" "$(amd $ON FAKE_AMD_COOPMAT=1 YUE2_FP16_SUM16=1 "$T" Vulkan0 64 1 0)"
check "matrix units with BF16: left alone where this build knows BF16 ($knows_bf16)" "^PASS" "$(amd $ON FAKE_AMD_COOPMAT=2 "$T" Vulkan0 64 $((1 - knows_bf16)) 1)"
check "the card's line says the switch is on"                 "new paths \(experimental\): on" "$(amd $ON "$T" Vulkan0 64 0 1)"

# a machine with an NVIDIA and an AMD card: a second lavapipe beside the first (a copy: the loader takes one driver of one file)
LVP="$(ldconfig -p 2>/dev/null | sed -n 's/.*libvulkan_lvp\.so => //p' | head -1)"
for l in "$LVP" /usr/lib/*/libvulkan_lvp.so /usr/lib64/libvulkan_lvp.so /usr/lib/libvulkan_lvp.so; do [ -f "$l" ] && { LVP="$l"; break; }; done
two() {
    local d; d="$(dirname "$FAKE")"
    [ -f "$d/two.json" ] || { cp "$LVP" "$d/libvulkan_lvp2.so"; sed "s#\"library_path\": *\"[^\"]*\"#\"library_path\": \"$d/libvulkan_lvp2.so\"#" "$VK_ICD_FILENAMES" >"$d/two.json"; }
    amd VK_ICD_FILENAMES="$VK_ICD_FILENAMES:$d/two.json" VK_DRIVER_FILES="$VK_ICD_FILENAMES:$d/two.json" GGML_VK_VISIBLE_DEVICES=0,1 FAKE_AMD_BESIDE=1 FAKE_AMD_COOPMAT=1 env "$@"
}
echo "── an NVIDIA and an AMD card in one machine"
if [ ! -f "$LVP" ]; then echo "skip  lavapipe's library was not found"; else
check "the switch off, the AMD card: as 2.2.2"                "^PASS" "$(two "$T" Vulkan1 0 0 0)"
check "the switch on, the AMD card: its paths"                "^PASS" "$(two $ON "$T" Vulkan1 64 1 1)"
check "the switch on, the NVIDIA card beside it: nothing"     "^PASS" "$(two $ON "$T" Vulkan0 0 0 0)"
check "and its line says no word of the switch"               "NVIDIA GeForce RTX 0000 .*Resizable BAR: yes$" "$(two $ON "$T" Vulkan0 0 0 0)"
check "HERESY 3544: an Intel Arc, no switch asked: 64, BF16 left alone" "^PASS" "$(two FAKE_AMD_BESIDE=2 "$T" Vulkan0 64 0 0)"
fi

O="$B/test-backend-ops"
if [ ! -x "$O" ]; then echo "── test-backend-ops is not in $B: ggml's choices not looked at"; exit $bad; fi
fa() { amd "$@" "$O" test -b Vulkan0 -o FLASH_ATTN_EXT -p 'hsk=128,hsv=128,.*kv=1024,nb=32,mask=1.*f16'; }
mm() { amd "$@" "$O" test -b Vulkan0 -o MUL_MAT -p 'type_a=q4_0,type_b=f32,m=576,n=512,k=576'; }
echo "── ggml's choices (engival's wave32; llama.cpp #31587, #31658, #33123)"
W32="kernel: subgroup 32, constants 128 16 64 128 128" W64="kernel: subgroup 64, constants 256 16 64 128 128" LARGE="constants 256 128 128 " MEDIUM="constants 128 64 64 "
check "the switch off, RDNA 3, attention in the matrix units: wave64, as 2.2.2" "$W64" "$(fa FAKE_AMD=rdna3 FAKE_AMD_COOPMAT=1)"
check "GGML_VK_AMD_WAVE32=1 alone: wave32"                    "$W32"    "$(fa FAKE_AMD=rdna3 FAKE_AMD_COOPMAT=1 GGML_VK_AMD_WAVE32=1)"
check "the switch on: wave32"                                 "$W32"    "$(fa $ON FAKE_AMD=rdna3 FAKE_AMD_COOPMAT=1)"
check "the switch on, GGML_VK_AMD_WAVE32=0: wave64"           "$W64"    "$(fa $ON FAKE_AMD=rdna3 FAKE_AMD_COOPMAT=1 GGML_VK_AMD_WAVE32=0)"
check "the switch on, RDNA 2: wave64"                         "$W64"    "$(fa $ON FAKE_AMD=rdna2 FAKE_AMD_COOPMAT=1)"
check "the switch off, Windows' driver 2.0.416: the medium tile, as 2.2.2" "$MEDIUM" "$(mm FAKE_AMD_COOPMAT=1 FAKE_AMD_DRIVER=2.0.416)"
check "GGML_VK_AMD_LARGE_TILE=1 alone: the large tile"        "$LARGE"  "$(mm FAKE_AMD_COOPMAT=1 FAKE_AMD_DRIVER=2.0.416 GGML_VK_AMD_LARGE_TILE=1)"
check "the switch on, 2.0.415: the medium tile"               "$MEDIUM" "$(mm $ON FAKE_AMD_COOPMAT=1 FAKE_AMD_DRIVER=2.0.415)"
check "the switch on, 2.0.416 (Adrenalin 26.10.1): the large tile" "$LARGE" "$(mm $ON FAKE_AMD_COOPMAT=1 FAKE_AMD_DRIVER=2.0.416)"
check "the same, GGML_VK_AMD_LARGE_TILE=0: the medium one"    "$MEDIUM" "$(mm $ON FAKE_AMD_COOPMAT=1 FAKE_AMD_DRIVER=2.0.416 GGML_VK_AMD_LARGE_TILE=0)"
check "RADV, the switch off: the large tile, as 2.2.2"        "$LARGE"  "$(mm FAKE_AMD_COOPMAT=1)"
check "RADV, the switch on: the same"                         "$LARGE"  "$(mm $ON FAKE_AMD_COOPMAT=1)"
echo "── the mends, the switch off"
check "RDNA 1 on Windows: the old drivers' flag (8) is on"    "constants 256 8 32 128 128 0 8 1 64 0 10 " "$(fa FAKE_AMD=rdna1 FAKE_AMD_DRIVER=2.0.410)"
check "RDNA 3 on Windows: it is off"                          "constants 256 8 32 128 128 0 8 1 64 0 2 " "$(fa FAKE_AMD=rdna3 FAKE_AMD_DRIVER=2.0.410)"
off="$(mm FAKE_AMD_NOREBAR=1)"
check "Resizable BAR off: the tensors in the card's own memory" "bytes in the card's own memory" "$off"
if grep -qa "256 MB window" <<<"$off"; then echo "FAIL  something still went into the 256 MB window"; bad=1; else echo "ok    and nothing in the 256 MB window"; fi
check "and the product is right"                              "1/1 tests passed" "$off"
[ $bad = 0 ] && echo "PASS" || echo "FAIL"
exit $bad
