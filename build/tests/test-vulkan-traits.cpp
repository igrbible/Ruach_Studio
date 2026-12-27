// test-vulkan-traits.cpp (HERESY 3525, 3528, 3540): what the engine decides from a card, without a model: the padding of the sound half's keys,
// whether BF16 weights go through the matrix units as FP16, and whether the sums of FP16 products stay in FP32. No kernel is run, so a card made up by tests/fake-amd.c serves as well.
//
//   test-vulkan-traits <device> <key pad wanted> <fp16 wanted, 0 or 1> <FP32 sums wanted, 0 or 1>

#include "backend.h"
#include "pipeline.h"

#include <cstdio>
#include <cstdlib>

int main(int argc, char ** argv) {
    if (argc != 5 || !backend_set_device(argv[1])) {
        return 2;
    }
    ggml_backend_t b = ggml_backend_init_by_name(argv[1], nullptr);
    if (!b) {
        return 2;
    }
    const int  pad  = nar_kv_pad_of(b);
    const bool fp16 = pipeline_vulkan_wants_fp16(b);
    const bool sum  = pipeline_vulkan_fp16_sum32(b);
    backend_vulkan_say(b);
    const bool ok = pad == atoi(argv[2]) && fp16 == (atoi(argv[3]) != 0) && sum == (atoi(argv[4]) != 0);
    fprintf(stderr, "%s  %s: keys padded to %d, BF16 as FP16: %s, FP16 products add up in %s\n", ok ? "PASS" : "FAIL", argv[1], pad, fp16 ? "yes" : "no",
            sum ? "FP32" : "FP16");
    ggml_backend_free(b);
    return !ok;
}
