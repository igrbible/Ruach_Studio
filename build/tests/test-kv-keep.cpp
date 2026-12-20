// test-kv-keep.cpp: the music cache kept as it grows (HERESY 3121), whatever the computer's memory says (HERESY 3467), CPU only, no model.
//
// 1. kept through the computer's memory (the usual path): every held row byte for byte, the positions kept;
// 2. kept card to card through a small bounce (g_qw3lm_kv_host_cap 0, g_qw3lm_kv_bounce 1000 bytes, not a row's multiple): the same;
// 3. (Linux) the computer's memory capped (RLIMIT_AS) below the rows' copy and the new cache: before 3467 std::bad_alloc ended the
//    process; now false, the reason in g_qw3lm_kv_error, and the old cache as it was.
//
// usage: test-kv-keep        exit 0 when every check holds

#include "qwen3-lm.h"

#include <cstdio>
#include <cstring>
#include <vector>
#ifdef __linux__
#    include <sys/resource.h>
#endif

static int g_fail = 0;

#define CHECK(c, ...)                         \
    do {                                      \
        if (!(c)) {                           \
            fprintf(stderr, "FAIL: " __VA_ARGS__); \
            fprintf(stderr, "\n");            \
            g_fail++;                         \
        }                                     \
    } while (0)

static Qwen3LMConfig small_cfg(int layers, int kv_heads, int ctx) {
    Qwen3LMConfig c = {};
    c.n_layers      = layers;
    c.n_kv_heads    = kv_heads;
    c.n_heads       = kv_heads;
    c.head_dim      = 128;
    c.max_seq_len   = ctx;
    return c;
}

// a byte for every (layer, k/v, set, head, row, byte): what a held row must read after a keep
static uint8_t mark(int l, int kv, int s, int h, int r, size_t b) {
    return (uint8_t) (l * 131 + kv * 71 + s * 37 + h * 17 + r * 7 + (int) b * 3 + 1);
}

static void fill(Qw3lmKvCache * kv) {
    const int    L = kv->cfg.n_layers, Nkv = kv->cfg.n_kv_heads;
    const size_t row_b = kv->k4[0]->nb[1];
    std::vector<uint8_t> row(row_b);
    for (int l = 0; l < L; l++) {
        for (int k = 0; k < 2; k++) {
            struct ggml_tensor * t = k == 0 ? kv->k4[l] : kv->v4[l];
            for (int s = 0; s < kv->n_sets; s++) {
                for (int h = 0; h < Nkv; h++) {
                    for (int r = 0; r < kv->pos[s]; r++) {
                        for (size_t b = 0; b < row_b; b++) {
                            row[b] = mark(l, k, s, h, r, b);
                        }
                        ggml_backend_tensor_set(t, row.data(), (size_t) s * t->nb[3] + (size_t) h * t->nb[2] + (size_t) r * row_b, row_b);
                    }
                }
            }
        }
    }
}

// the first `sets` sets read their rows up to pos, as fill wrote them
static bool same(const Qw3lmKvCache * kv, int sets, const std::vector<int> & pos) {
    const int    L = kv->cfg.n_layers, Nkv = kv->cfg.n_kv_heads;
    const size_t row_b = kv->k4[0]->nb[1];
    std::vector<uint8_t> row(row_b);
    for (int l = 0; l < L; l++) {
        for (int k = 0; k < 2; k++) {
            struct ggml_tensor * t = k == 0 ? kv->k4[l] : kv->v4[l];
            for (int s = 0; s < sets; s++) {
                if (kv->pos[s] != pos[s]) {
                    fprintf(stderr, "set %d at %d, not %d\n", s, kv->pos[s], pos[s]);
                    return false;
                }
                for (int h = 0; h < Nkv; h++) {
                    for (int r = 0; r < pos[s]; r++) {
                        ggml_backend_tensor_get(t, row.data(), (size_t) s * t->nb[3] + (size_t) h * t->nb[2] + (size_t) r * row_b, row_b);
                        for (size_t b = 0; b < row_b; b++) {
                            if (row[b] != mark(l, k, s, h, r, b)) {
                                fprintf(stderr, "layer %d %c set %d head %d row %d byte %zu differs\n", l, k ? 'v' : 'k', s, h, r, b);
                                return false;
                            }
                        }
                    }
                }
            }
        }
    }
    return true;
}

int main() {
    backend_load();
    ggml_backend_t cpu = ggml_backend_init_by_type(GGML_BACKEND_DEVICE_TYPE_CPU, nullptr);
    if (!cpu) {
        fprintf(stderr, "no CPU backend\n");
        return 1;
    }

    // 1 and 2: three sets, grown and cut to two
    for (int pass = 0; pass < 2; pass++) {
        Qw3lmKvCache kv;
        qw3lm_kv_init(&kv, small_cfg(2, 2, 4096), cpu);
        CHECK(qw3lm_kv_alloc(&kv, 3, 256), "pass %d: alloc", pass);
        kv.pos[0] = 200;
        kv.pos[1] = 37;
        kv.pos[2] = 0;
        fill(&kv);
        g_qw3lm_kv_host_cap = pass == 0 ? (size_t) -1 : 0;
        g_qw3lm_kv_bounce   = pass == 0 ? (size_t) 64 * 1024 * 1024 : 1000;
        CHECK(qw3lm_kv_keep(&kv, 3, 600), "pass %d: keep to 600 rows refused: %s", pass, g_qw3lm_kv_error.c_str());
        CHECK(kv.rows >= 600 && kv.n_sets == 3, "pass %d: %d sets of %d rows", pass, kv.n_sets, kv.rows);
        CHECK(same(&kv, 3, { 200, 37, 0 }), "pass %d: rows changed growing", pass);
        CHECK(qw3lm_kv_keep(&kv, 2, 100), "pass %d: keep to 100 rows refused: %s", pass, g_qw3lm_kv_error.c_str());
        CHECK(kv.n_sets == 2 && kv.rows == 256, "pass %d: %d sets of %d rows after the cut", pass, kv.n_sets, kv.rows);
        CHECK(same(&kv, 2, { 200, 37 }), "pass %d: rows changed cutting", pass);
        CHECK(g_qw3lm_kv_error.empty(), "pass %d: an error said on success", pass);
        qw3lm_kv_free(&kv);
    }
    g_qw3lm_kv_host_cap = (size_t) -1;
    g_qw3lm_kv_bounce   = (size_t) 64 * 1024 * 1024;

#ifdef __linux__
    // 3: about 256 MB held; the computer's memory then capped 96 MB above what the process has, so neither the rows' copy (256 MB) nor a
    // second cache beside the first fits, the 64 MB bounce does
    {
        Qw3lmKvCache kv;
        qw3lm_kv_init(&kv, small_cfg(8, 8, 16384), cpu);
        CHECK(qw3lm_kv_alloc(&kv, 1, 8192), "low memory: alloc");
        kv.pos[0] = 8192;
        fill(&kv);
        long long vm_kb = 0;
        if (FILE * f = fopen("/proc/self/status", "r")) {
            char line[256];
            while (fgets(line, sizeof(line), f)) {
                if (strncmp(line, "VmSize:", 7) == 0) {
                    vm_kb = atoll(line + 7);
                }
            }
            fclose(f);
        }
        struct rlimit old_lim;
        getrlimit(RLIMIT_AS, &old_lim);
        struct rlimit lim = old_lim;
        lim.rlim_cur      = (rlim_t) (vm_kb * 1024 + (long long) 96 * 1024 * 1024);
        CHECK(vm_kb > 0 && setrlimit(RLIMIT_AS, &lim) == 0, "low memory: setrlimit");
        const bool kept = qw3lm_kv_keep(&kv, 1, 9000);   // before 3467: std::bad_alloc, the process ended
        setrlimit(RLIMIT_AS, &old_lim);
        CHECK(!kept, "low memory: the keep said it kept");
        CHECK(!g_qw3lm_kv_error.empty(), "low memory: no reason said");
        fprintf(stderr, "low memory: refused: %s\n", g_qw3lm_kv_error.c_str());
        CHECK(kv.buf && kv.n_sets == 1 && kv.rows == 8192, "low memory: the old cache not kept (%d sets of %d rows)", kv.n_sets, kv.rows);
        CHECK(same(&kv, 1, { 8192 }), "low memory: the old cache's rows changed");
        qw3lm_kv_free(&kv);
    }
#endif

    ggml_backend_free(cpu);
    if (g_fail) {
        fprintf(stderr, "test-kv-keep: %d checks failed\n", g_fail);
        return 1;
    }
    fprintf(stderr, "test-kv-keep: all checks passed\n");
    return 0;
}
