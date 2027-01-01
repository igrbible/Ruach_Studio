#pragma once
// backend.h: shared GGML backend initialization
//
// All modules use the same pattern: load all backends, pick best GPU,
// keep CPU as fallback. This avoids duplicating init logic across
// qwen3-lm.h, nar.h and vae.h.

#include "cpu-count.h"
#include "engine-fail.h"
#include "ggml-alloc.h"
#include "ggml-backend.h"
#include <chrono>
#include <cmath>
#include <string>

#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <thread>

// HERESY 3286 (issues 26 and 28, 2.1.1): CUDA's programmatic dependent launch (PDL), which our ggml turns on by itself on Hopper and
// Blackwell (compute 9.0 and newer) and never below, off unless GGML_CUDA_PDL is set: on the RTX 50 series the score was
// garbage from its first notes with it. Set before the first kernel, as ggml reads it once
static void yue2_pdl_default_off() {
    if (!getenv("GGML_CUDA_PDL")) {
#ifdef _WIN32
        _putenv_s("GGML_CUDA_PDL", "0");
#else
        setenv("GGML_CUDA_PDL", "0", 0);
#endif
    }
}

// HERESY 3287 (issue 26, 2.1.1): the RTX 50 series' diagnostic switches (YUE2_NO_INPLACE, YUE2_KV_FULL, YUE2_NO_FA_LM) are on only when set, not
// empty and not "0": unset, the engine is 3286's byte for byte
static inline bool yue2_env_on(const char * name) {
    const char * e = getenv(name);
    return e && *e && strcmp(e, "0") != 0;
}

struct BackendPair {
    ggml_backend_t backend;
    ggml_backend_t cpu_backend;
    bool           has_gpu;
};

// HERESY 2635 (after timoncool/yue2.cpp c4a9224, MIT): a device that initialises can still fail its first kernel (a CUDA driver older than
// the toolkit rejects the PTX, a broken Vulkan or SYCL driver faults). Rows gathered from an F16 table and a matrix product, the kernels
// every model starts with, run on the device before the engine takes work; every table value is 1/64, so each gathered row sums to 1 and
// each product element is 1: 4 + 16 * 8 = 132. Empty when it held; otherwise why, and the engine runs on the processor (an exit would
// loop under systemd's Restart=always, the page gone with the server).
static std::string g_backend_self_test;

static std::string backend_self_test(ggml_backend_t backend) {
    auto                    start  = std::chrono::steady_clock::now();
    struct ggml_init_params params = { 16 * ggml_tensor_overhead() + ggml_graph_overhead(), NULL, true };
    struct ggml_context *   ctx    = ggml_init(params);
    struct ggml_tensor *    table  = ggml_new_tensor_2d(ctx, GGML_TYPE_F16, 64, 16);
    struct ggml_tensor *    rows   = ggml_new_tensor_1d(ctx, GGML_TYPE_I32, 4);
    struct ggml_tensor *    x      = ggml_new_tensor_2d(ctx, GGML_TYPE_F32, 64, 8);
    struct ggml_tensor *    total =
        ggml_add(ctx, ggml_sum(ctx, ggml_get_rows(ctx, table, rows)), ggml_sum(ctx, ggml_mul_mat(ctx, table, x)));
    struct ggml_cgraph *  graph  = ggml_new_graph(ctx);
    ggml_build_forward_expand(graph, total);
    ggml_backend_buffer_t buffer = ggml_backend_alloc_ctx_tensors(ctx, backend);
    if (!buffer) {
        ggml_free(ctx);
        return "its memory could not be allocated";
    }
    // HERESY 3536, the check: a device may lack these kernels altogether, and ggml-metal then aborts the whole process («unsupported op») instead of
    // answering with a status: Apple's paravirtual GPU, a Mac virtual machine's and GitHub's builders', has no simdgroup reduction, so no matrix product.
    // Asked before the graph runs; such a device would leave every matrix product to the processor through the scheduler anyway
    for (int i = 0; i < ggml_graph_n_nodes(graph); i++) {
        struct ggml_tensor * node = ggml_graph_node(graph, i);
        if (!ggml_backend_supports_op(backend, node)) {
            std::string why = std::string("it has no kernel for ") + ggml_op_desc(node);
            ggml_backend_buffer_free(buffer);
            ggml_free(ctx);
            return why;
        }
    }
    uint16_t h = ggml_fp32_to_fp16(1.0f / 64.0f);
    uint16_t table_data[64 * 16];
    for (int i = 0; i < 64 * 16; i++) {
        table_data[i] = h;
    }
    int32_t row_data[4] = { 0, 3, 7, 15 };
    float   x_data[64 * 8];
    for (int i = 0; i < 64 * 8; i++) {
        x_data[i] = 1.0f;
    }
    ggml_backend_tensor_set(table, table_data, 0, sizeof(table_data));
    ggml_backend_tensor_set(rows, row_data, 0, sizeof(row_data));
    ggml_backend_tensor_set(x, x_data, 0, sizeof(x_data));
    enum ggml_status status = ggml_backend_graph_compute(backend, graph);
    float            result = 0.0f;
    if (status == GGML_STATUS_SUCCESS) {
        ggml_backend_tensor_get(total, &result, 0, sizeof(result));
    }
    ggml_backend_buffer_free(buffer);
    ggml_free(ctx);
    if (status != GGML_STATUS_SUCCESS || !std::isfinite(result) || std::fabs(result - 132.0f) > 0.5f) {
        char why[160];
        snprintf(why, sizeof why, "its first kernels failed (status %d, sum %g where 132 was due)", (int) status, (double) result);
        return why;
    }
    double ms = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - start).count();
    fprintf(stderr, "[Load] Self-test on %s: ok (%.1f ms)\n", ggml_backend_name(backend), ms);
    return "";
}

// Cached backend state (shared across all modules in the same binary)
static BackendPair g_backend_cache = {};
static int         g_backend_refs  = 0;

// Physical core count heuristic (logical / 2 for HT/SMT).
// Used for GGML CPU thread count: GEMM shares SIMD units across hyperthreads,
// so one thread per physical core is optimal.
static int backend_cpu_n_threads(void) {
    int cores = 1;
    cpus_given(&cores);   // HERESY 3574: of the processors given to the engine, not the machine's
    return cores;
}

// Standalone CPU backend via Registry API (DL-safe, no ggml-cpu.h needed).
// Sets thread count via proc address since ggml_backend_cpu_device_init_backend
// ignores its params string and always defaults to GGML_DEFAULT_N_THREADS (4).
// Returns NULL on failure.
static ggml_backend_t cpu_backend_new(int n_threads) {
    ggml_backend_dev_t cpu_dev = ggml_backend_dev_by_type(GGML_BACKEND_DEVICE_TYPE_CPU);
    ggml_backend_t     cpu     = NULL;
    if (cpu_dev) {
        cpu = ggml_backend_dev_init(cpu_dev, NULL);
    }
    if (!cpu) {
        cpu = ggml_backend_init_by_type(GGML_BACKEND_DEVICE_TYPE_CPU, NULL);
    }
    if (!cpu) {
        return NULL;
    }

    ggml_backend_dev_t dev = ggml_backend_get_device(cpu);
    ggml_backend_reg_t reg = dev ? ggml_backend_dev_backend_reg(dev) : NULL;
    if (reg) {
        auto set_fn =
            (ggml_backend_set_n_threads_t) ggml_backend_reg_get_proc_address(reg, "ggml_backend_set_n_threads");
        if (set_fn) {
            set_fn(cpu, n_threads);
        }
    }
    return cpu;
}

// Collapse exact consecutive duplicate ggml log lines and report the total
// count when the run ends (tames the CUDA graph capture "reused" flood).
static void yue2_ggml_log(enum ggml_log_level level, const char * text, void * user_data) {
    (void) user_data;
    // Debug chatter (CUDA graph reuse and friends) stays silent
    // HERESY 2450: unless YUE2_GGML_DEBUG=1, so GGML_SCHED_DEBUG=1 can show the scheduler's splits: an op the backend lacks lands on
    // the CPU without a word otherwise (found bringing the engine to Vulkan, 12.11.2026). Its fragments go out as they come, not deduped
    static const bool debug_on = [] {
        const char * e = std::getenv("YUE2_GGML_DEBUG");
        return e && *e && strcmp(e, "0") != 0;
    }();
    if (level == GGML_LOG_LEVEL_DEBUG) {
        if (debug_on) {
            fputs(text, stderr);
        }
        return;
    }
    static char last[256] = { 0 };
    static int  count     = 0;

    if (count > 0 && strcmp(text, last) == 0) {
        count++;
        return;
    }

    if (count > 1) {
        fprintf(stderr, "[Dedup] Previous line repeated %d times total\n", count);
    }

    fputs(text, stderr);
    strncpy(last, text, sizeof(last) - 1);
    last[sizeof(last) - 1] = 0;
    count                  = 1;
    fflush(stderr);
}

// Device named by --device, NULL for the best available one. Inline so
// every translation unit of the binary sees the one main sets.
inline const char * g_backend_device = NULL;

// Install the log callback and load every backend, once per process.
static void backend_load(void) {
    static const bool loaded = [] {
        ggml_log_set(yue2_ggml_log, nullptr);
        ggml_backend_load_all();
        return true;
    }();
    (void) loaded;
}

// Select the device of every later backend_init by name (CUDA0, Vulkan0,
// MTL0, CPU...). Returns false and lists the available devices when the
// name matches none.
static bool backend_set_device(const char * name) {
    backend_load();
    if (!ggml_backend_dev_by_name(name)) {
        fprintf(stderr, "--device %s not found. Available:", name);
        for (size_t i = 0; i < ggml_backend_dev_count(); i++) {
            fprintf(stderr, " %s", ggml_backend_dev_name(ggml_backend_dev_get(i)));
        }
        fprintf(stderr, "\n");
        return false;
    }
    g_backend_device = name;
    return true;
}

// HERESY 3528: what a Vulkan card is, from our ggml-patches/0006 (the bits are set there); 0 for any other backend and for a ggml without
// that patch, so every caller goes on as before
enum { VK_TRAIT_HERE = 1, VK_TRAIT_MATRIX = 2, VK_TRAIT_MATRIX_BF16 = 4, VK_TRAIT_REBAR = 8, VK_TRAIT_UMA = 16, VK_TRAIT_INT_DOT = 32 };

static uint32_t backend_vulkan_traits(ggml_backend_t backend) {
    if (!backend || strncmp(ggml_backend_name(backend), "Vulkan", 6) != 0) {
        return 0;
    }
    ggml_backend_dev_t dev = ggml_backend_get_device(backend);
    ggml_backend_reg_t reg = dev ? ggml_backend_dev_backend_reg(dev) : NULL;
    if (!reg) {
        return 0;
    }
    auto traits = (uint32_t (*)(ggml_backend_t)) ggml_backend_reg_get_proc_address(reg, "ggml_backend_vk_ruach_traits");
    return traits ? traits(backend) : 0;
}

// HERESY 3540: an AMD card through Vulkan, by the name its driver gives it: "AMD Radeon RX 7900 XTX (RADV NAVI31)", "Radeon RX 580 Series"
static bool backend_is_amd_vulkan(ggml_backend_t backend) {
    if (!backend || strncmp(ggml_backend_name(backend), "Vulkan", 6) != 0) {
        return false;
    }
    ggml_backend_dev_t dev  = ggml_backend_get_device(backend);
    const char *       card = dev ? ggml_backend_dev_description(dev) : "";
    return strstr(card, "AMD") || strstr(card, "Radeon");
}

// HERESY 3544: an Intel Arc through Vulkan, by its driver's name: "Intel(R) Arc(tm) Pro B50 Graphics (BMG G21)", "Intel(R) Arc(TM) A770 Graphics"
static bool backend_is_arc_vulkan(ggml_backend_t backend) {
    if (!backend || strncmp(ggml_backend_name(backend), "Vulkan", 6) != 0) {
        return false;
    }
    ggml_backend_dev_t dev  = ggml_backend_get_device(backend);
    const char *       card = dev ? ggml_backend_dev_description(dev) : "";
    return strstr(card, "Intel") && strstr(card, "Arc");
}

// HERESY 3540 (Viktor 26.12.2026: «Внедряй все заплаты по AMD, и предусмотри экспериментальный переключатель в движке»): what changes an AMD card's
// speed or its bits waits for Engine > GPUs > «AMD: new paths», which the starts hand over as YUE2_AMD_NEW=1: the padded keys (3525), wave32 and the
// large tile (3526, read by ggml itself), BF16 as FP16 with FP32 sums (3528). Without it such a card sings as 2.2.2 had it. Each has a name of its
// own beside it, which says that one by hand and goes first
static bool yue2_amd_new(ggml_backend_t backend) {
    return yue2_env_on("YUE2_AMD_NEW") && backend_is_amd_vulkan(backend);
}

// HERESY 3529: and said once at the start, for the report of a tester. Inline: every file of the program sees the one flag
inline bool g_backend_vulkan_said = false;

static void backend_vulkan_say(ggml_backend_t backend) {
    const uint32_t t = backend_vulkan_traits(backend);
    if (g_backend_vulkan_said || !(t & VK_TRAIT_HERE)) {
        return;
    }
    g_backend_vulkan_said = true;
    fprintf(stderr, "[Load] %s: %s | matrix units: %s | BF16 in them: %s | integer dot product: %s | Resizable BAR: %s%s\n",
            ggml_backend_name(backend), ggml_backend_dev_description(ggml_backend_get_device(backend)), t & VK_TRAIT_MATRIX ? "yes" : "no",
            t & VK_TRAIT_MATRIX_BF16 ? "yes" : "no", t & VK_TRAIT_INT_DOT ? "yes" : "no",
            t & VK_TRAIT_UMA ? "shared memory" : t & VK_TRAIT_REBAR ? "yes" : "no (Smart Access Memory in the BIOS turns it on)",
            !backend_is_amd_vulkan(backend) ? "" : yue2_amd_new(backend) ? " | AMD's new paths (experimental): on" : " | AMD's new paths (experimental): off");
}

// Initialize backends: the device named by --device or the best available
// one (CUDA, Metal, Vulkan...), keep CPU as fallback.
// label: log prefix, e.g. "LM", "NAR", "VAE"
// Subsequent calls reuse the same backend (single VMM pool).
static BackendPair backend_init(const char * label) {
    backend_load();

    if (g_backend_refs > 0) {
        g_backend_refs++;
        fprintf(stderr, "[Load] %s backend: %s (shared)\n", label, ggml_backend_name(g_backend_cache.backend));
        return g_backend_cache;
    }

    BackendPair bp = {};
    // HERESY 1613: GGML_BACKEND (CUDAn, CPU...) names the device as it did before upstream's --device (83b65f5), when no --device was
    // given: start.sh, the lab's extra engines and gpu_roles.py name the card by it, and without it each landed on the best device,
    // the studio's own card. A name that matches no device stops here, as it always did
    const char * device = g_backend_device;
    const char * forced = std::getenv("GGML_BACKEND");
    if (!device && forced && *forced) {
        if (!ggml_backend_dev_by_name(forced)) {
            fprintf(stderr, "[Load] FATAL: GGML_BACKEND=%s not found. Available:", forced);
            for (size_t i = 0; i < ggml_backend_dev_count(); i++) {
                fprintf(stderr, " %s", ggml_backend_dev_name(ggml_backend_dev_get(i)));
            }
            fprintf(stderr, "\n");
            engine_fail(std::string("GGML_BACKEND=") + forced + " not found");
        }
        device = forced;
    }
    bp.backend = device ? ggml_backend_init_by_name(device, nullptr) : ggml_backend_init_best();
    if (!bp.backend) {
        fprintf(stderr, "[Load] FATAL: no backend available\n");
        engine_fail("no backend available");
    }
    bool best_is_cpu = (strcmp(ggml_backend_name(bp.backend), "CPU") == 0);
    if (!best_is_cpu) {   // HERESY 2635: the device's first kernels, before any work
        std::string why = backend_self_test(bp.backend);
        if (!why.empty()) {
            g_backend_self_test = std::string(ggml_backend_name(bp.backend)) + ": " + why;
            fprintf(stderr, "[Load] WARNING: the self-test on %s failed, %s: the engine runs on the processor (slowly); a driver to "
                            "update, or GGML_BACKEND to name another device\n", ggml_backend_name(bp.backend), why.c_str());
            ggml_backend_free(bp.backend);
            bp.backend  = ggml_backend_init_by_name("CPU", nullptr);
            best_is_cpu = true;
            if (!bp.backend) {
                fprintf(stderr, "[Load] FATAL: no backend available\n");
                engine_fail("no backend available");
            }
        }
    }
    int  n_threads   = backend_cpu_n_threads();
    if (best_is_cpu) {
        ggml_backend_free(bp.backend);
        bp.backend     = cpu_backend_new(n_threads);
        bp.cpu_backend = bp.backend;
    } else {
        bp.cpu_backend = cpu_backend_new(n_threads);
    }
    if (!bp.cpu_backend) {
        fprintf(stderr, "[Load] FATAL: failed to init CPU backend\n");
        engine_fail("failed to init CPU backend");
    }
    bp.has_gpu = !best_is_cpu;
    fprintf(stderr, "[Load] %s backend: %s (CPU threads: %d)\n", label, ggml_backend_name(bp.backend), n_threads);
    backend_vulkan_say(bp.backend);

    g_backend_cache = bp;
    g_backend_refs  = 1;
    return bp;
}

// Release a backend reference. Frees GPU + CPU backends when refcount hits 0.
static void backend_release(ggml_backend_t backend, ggml_backend_t cpu_backend) {
    if (g_backend_refs <= 0) {
        return;
    }
    g_backend_refs--;
    if (g_backend_refs == 0) {
        if (backend && backend != cpu_backend) {
            ggml_backend_free(backend);
        }
        if (cpu_backend) {
            ggml_backend_free(cpu_backend);
        }
        g_backend_cache = {};
    }
}

// HERESY 3477: the reason a job gives when the device has no room, its first words those of 1169 (the page translates the template and
// offers the next smaller copy of the model)
static std::string engine_no_room_words(ggml_backend_t backend, const char * what) {
    size_t free_b = 0, total_b = 0;
    if (ggml_backend_dev_t dev = backend ? ggml_backend_get_device(backend) : nullptr) {
        ggml_backend_dev_memory(dev, &free_b, &total_b);
    }
    char buf[320];
    snprintf(buf, sizeof(buf), "Out of GPU memory for %s: %.1f of %.1f GB free. A smaller copy of the model (Q8_0) or fewer probes at once "
             "leaves it room.", what, free_b / 1073741824.0, total_b / 1073741824.0);
    return buf;
}

// Create a scheduler from a backend pair.
// max_nodes: graph size hint (4096 for small models, 8192 for large)
// When a GPU is present, use its host buffer type for the CPU backend.
// Pinned memory lets the scheduler keep more ops on GPU instead of
// falling back to CPU with plain malloc.
static ggml_backend_sched_t backend_sched_new(BackendPair bp, int max_nodes) {
    ggml_backend_t             backends[2] = { bp.backend, bp.cpu_backend };
    ggml_backend_buffer_type_t bufts[2]    = { NULL, NULL };
    int                        n           = (bp.backend == bp.cpu_backend) ? 1 : 2;

    bufts[0] = ggml_backend_get_default_buffer_type(bp.backend);
    if (n == 2) {
        ggml_backend_dev_t         gpu_dev   = ggml_backend_get_device(bp.backend);
        ggml_backend_buffer_type_t host_buft = gpu_dev ? ggml_backend_dev_host_buffer_type(gpu_dev) : NULL;
        bufts[1] = host_buft ? host_buft : ggml_backend_get_default_buffer_type(bp.cpu_backend);
    }

    ggml_backend_sched_t sched = ggml_backend_sched_new(backends, bufts, n, max_nodes, false, true);
    if (!sched) {
        fprintf(stderr, "[Load] FATAL: failed to create scheduler\n");
        engine_fail("failed to create scheduler");
    }
    return sched;
}
