// test-vae-tiles.cpp: the tile the sound decoder begins with (HERESY 3579), CPU only, no ggml, no model.
//
// The device is a stand-in: it takes a window whose widest buffer is no larger than its own largest one, as ggml Vulkan's supports_op answers. The sizes are
// a tester's Radeon RX 7900 XTX's: VAE-RS x3 puts 3.47 GB in one buffer for a window of 1084 frames and 2.03 GB for one of 632, and the driver's largest is 2 GB.
//
// build and run: c++ -std=c++17 -Isrc tests/test-vae-tiles.cpp -o /tmp/test-vae-tiles && /tmp/test-vae-tiles        exit 0 when every check holds
#include "vae-tiles.h"

#include <cstdio>
#include <vector>

static int g_fail = 0, g_ok = 0;

static void check(const char * name, bool ok, int got = 0) {
    (ok ? g_ok : g_fail)++;
    printf("  %s  %s", ok ? "ok  " : "FAIL", name);
    if (!ok) {
        printf("  (%d)", got);
    }
    printf("\n");
}

static double gb(int window) { return window * 3.47 / 1084.0; }

int main() {
    const int halo = 60, song = 5376;   // 215 s
    std::vector<int> asked;
    const auto under = [&](double limit) {
        return [&asked, limit](int window) {
            asked.push_back(window);
            return gb(window) <= limit;
        };
    };

    check("a window in the middle of a song has its context on both sides", vae_widest_window(song, 512, halo) == 632, vae_widest_window(song, 512, halo));
    check("  a song of two tiles: on one side", vae_widest_window(1000, 512, halo) == 572, vae_widest_window(1000, 512, halo));
    check("  a song shorter than its tile: itself", vae_widest_window(300, 512, halo) == 300, vae_widest_window(300, 512, halo));

    int core = vae_core_that_fits(song, 1024, halo, under(2.0));
    check("2 GB in one buffer: the first tile is of 448 frames, not 1024, 512, 256 in turn", core == 448, core);
    check("  and it is the largest: 512 would not fit", gb(vae_widest_window(song, 448, halo)) <= 2.0 && gb(vae_widest_window(song, 512, halo)) > 2.0);
    core = vae_core_that_fits(song, 512, halo, under(2.0));
    check("  asked for 512, the Studio's own: the same", core == 448, core);

    asked.clear();
    core = vae_core_that_fits(song, 1024, halo, under(4.0));
    check("a driver with room: the tile stays as asked, after one question", core == 1024 && asked.size() == 1, core);
    core = vae_core_that_fits(song, 700, halo, under(100.0));
    check("  a size of the user's own is not rounded", core == 700, core);

    core = vae_core_that_fits(500, 1024, halo, under(2.0));
    check("a short song fits whole", core == 1024, core);
    core = vae_core_that_fits(700, 1024, halo, under(2.0));
    check("  one a little too long goes in two tiles, the larger one first", core == 512 && gb(vae_widest_window(700, core, halo)) <= 2.0, core);

    asked.clear();
    core = vae_core_that_fits(song, 1024, halo, under(0.01));
    check("nothing fits: as asked, and the decode says so as before", core == 1024, core);
    bool falling = true;
    for (size_t i = 1; i < asked.size(); i++) {
        falling = falling && asked[i] < asked[i - 1];
    }
    check("  no window is asked about twice", falling && asked.size() <= 17, (int) asked.size());

    bool best = true;
    for (int T = 1; T < 3000 && best; T += 37) {
        for (double limit = 0.3; limit < 4.0; limit += 0.17) {
            const int c  = vae_core_that_fits(T, 1024, halo, under(limit));
            int       at = 0;
            for (int k = std::min(1024, T); k >= 64 && !at; k--) {
                at = (k % 64 == 0 || k == std::min(1024, T)) && gb(vae_widest_window(T, k, halo)) <= limit ? k : 0;
            }
            best = best && (at ? std::min(c, T) == at : c == 1024);
        }
    }
    check("any song under any limit: the largest of them, never one that does not fit", best);
    printf("\ntest-vae-tiles  %d ok, %d failed\n", g_ok, g_fail);
    return g_fail ? 1 : 0;
}
