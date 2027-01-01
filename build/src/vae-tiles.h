#pragma once
// HERESY 3579: how large a tile the sound decoder begins with. ggml Vulkan refuses an operation on a tensor past the driver's largest buffer (about 2 GB on
// AMD's), and the decoder learnt it tile by tile: 1024 frames, 512, 256, each halving a line of alarm in the log and the whole decode begun again (512
// after its first tile was computed, for only the second has its context on both sides), and it ended at 256 where 448 fits. The size is chosen before the first tile now. No ggml in here: tests/test-vae-tiles.cpp compiles it alone.
#include <algorithm>

// The widest window a tiled decode of T_latent frames computes, a tile of `core` frames with up to `halo` on each side (vae_ggml_decode_tiles)
static inline int vae_widest_window(int T_latent, int core, int halo) {
    int widest = 0;
    for (int start = 0; start < T_latent; start += core) {
        const int end   = std::min(T_latent, start + core);
        const int left  = std::max(0, start - halo);
        const int right = std::min(T_latent, end + halo);
        widest          = std::max(widest, right - left);
    }
    return widest;
}

// The tile to begin with: `core` as asked when the device takes its widest window, else the largest multiple of `step` below it that it takes. fits(window)
// asks the device (nothing is allocated); a window no smaller than one refused is not asked again. Nothing fits: `core`, and the decode says so as before.
template <class Fits> static inline int vae_core_that_fits(int T_latent, int core, int halo, Fits fits, int step = 64) {
    if (T_latent <= 0 || core <= 0 || step <= 0) {
        return core;
    }
    int refused = vae_widest_window(T_latent, core, halo);
    if (fits(refused)) {
        return core;
    }
    for (int c = (std::min(core, T_latent) - 1) / step * step; c >= step; c -= step) {
        const int window = vae_widest_window(T_latent, c, halo);
        if (window >= refused) {
            continue;
        }
        if (fits(window)) {
            return c;
        }
        refused = window;
    }
    return core;
}
