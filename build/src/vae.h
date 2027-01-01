// vae.h: Oobleck VAE decoder (audio VAE) via ggml
//
// Architecture: conv1(64->2048,k=7) -> 6xblock(snake+convT+3xresunit) -> snake+conv2(64->2,k=7)
// ResUnit(ch, dil): skip=x -> snake->conv(k=7,dil)->snake->conv(k=1)->+skip
// Snake: x + sin^2(e^a * x) * (1/e^b)
// ConvT: mul_mat(W_perm, transpose(x)) -> col2im_1d (replaces naive conv_transpose_1d)
// Weight norm fused at load: w = g*v/||v||
// Upsample: 6x5x4x4x2x2 = 1920x. Odd strides shorten the signal by one frame
// each, so the exact output length is T_audio = 1920 * T_latent - 64.
//
// HERESY 2304: YuE2-VAE-RS x3 (Ruach Studio's fat decoder) in the same graph: up to three residual units at the
// latent rate after conv1 (decoder.pre.<i>.*, 2048 wide, dilations 1, 3, 9) and up to six units a block
// (res_unit4..6 the new ones, dilations 1, 3, 9 again). The GGUF says how many (yue2-vae.decoder_pre_units,
// .decoder_extra_units), the tile context it needs (.halo_frames, 60) and that its weights stay F32
// (.weights_f32: the release is float32 only); a file without those keys is Standard and loads as before.

#pragma once
#include "engine-fail.h"
#include "backend.h"
#include "vae-tiles.h"   // HERESY 3579
#include "ggml-backend.h"
#include "ggml.h"
#include "gguf-weights.h"
#include "timer.h"

#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <vector>

// Structs
struct VAEResUnit {
    struct ggml_tensor *s1a, *s1b;  // snake1 exp(alpha), exp(beta) [1, C]
    struct ggml_tensor *c1w, *c1b;  // conv1 fused [7, C, C], bias [C]
    struct ggml_tensor *s2a, *s2b;  // snake2
    struct ggml_tensor *c2w, *c2b;  // conv2 fused [1, C, C], bias [C]
    int                 dilation;
};

struct VAEBlock {
    struct ggml_tensor *sa, *sb;    // snake exp(a/b) [1, in_ch]
    struct ggml_tensor *ctw, *ctb;  // conv_transpose F16 [IC, K*OC] pre-permuted, bias [out_ch]
    int                 in_ch, out_ch, stride, kernel;
    VAEResUnit          ru[6];
    int                 n_ru;           // 3 Standard, 6 VAE-RS x3
};

struct VAEGGML {
    struct ggml_tensor * c1w, *c1b;  // conv1 [7, 64, 2048], bias [2048]
    VAEResUnit           pre[3];     // HERESY 2304: VAE-RS units at the latent rate
    int                  n_pre;
    int                  halo;       // tile context the decoder needs (0: the caller's)
    bool                 f32;        // weights kept F32 (VAE-RS); Standard's convs run F16 weights
    VAEBlock             blk[6];
    struct ggml_tensor * sa, *sb;    // final snake [1, 64]
    struct ggml_tensor * c2w;        // conv2 [7, 64, 2] (no bias)

    ggml_backend_t        backend;
    ggml_backend_t        cpu_backend;
    ggml_backend_sched_t  sched;
    ggml_backend_buffer_t buf;
    struct ggml_context * weight_ctx;  // holds weight tensor metadata

    // Graph cache for tiled decode (avoids rebuild per tile)
    struct ggml_context * graph_ctx;
    uint8_t *             graph_buf;  // heap-allocated backing for graph_ctx
    struct ggml_cgraph *  graph;
    struct ggml_tensor *  graph_input;
    struct ggml_tensor *  graph_output;
    int                   graph_T;  // cached T_latent (0 = no cache)

    // Scratch buffer (reused across tiles, grown as needed)
    std::vector<float> scratch_in;  // transposed input [64 * T]
};

// Load helpers
// Fuse weight_norm: w = g*v/||v||, write f32 into pre-allocated ggml_tensor
// Works for Conv1d [OC,IC,K]: weight_norm normalizes over dim=0 (shape[0]).
static void vae_fuse_wn(struct ggml_tensor * dst, const GGUFModel & gf, const std::string & pfx) {
    struct ggml_tensor * mv     = ggml_get_tensor(gf.meta, (pfx + ".weight_v").c_str());
    const float *        g      = (const float *) gf_get_data(gf, (pfx + ".weight_g").c_str());
    const float *        v      = (const float *) gf_get_data(gf, (pfx + ".weight_v").c_str());
    // PyTorch dim0 is ggml ne[n_dims-1]
    int                  n_dims = ggml_n_dims(mv);
    int                  dim0   = (int) mv->ne[n_dims - 1];
    int                  fan    = (int) (ggml_nelements(mv) / dim0);
    std::vector<float>   w(dim0 * fan);
    for (int d = 0; d < dim0; d++) {
        float gv  = g[d];
        float nsq = 0;
        for (int i = 0; i < fan; i++) {
            float vv = v[d * fan + i];
            nsq += vv * vv;
        }
        float s = gv / (sqrtf(nsq) + 1e-12f);
        for (int i = 0; i < fan; i++) {
            float vv       = v[d * fan + i];
            w[d * fan + i] = vv * s;
        }
    }
    if (dst->type == GGML_TYPE_F16) {
        std::vector<ggml_fp16_t> w16(w.size());
        ggml_fp32_to_fp16_row(w.data(), w16.data(), (int) w.size());
        ggml_backend_tensor_set(dst, w16.data(), 0, w16.size() * sizeof(ggml_fp16_t));
    } else {
        ggml_backend_tensor_set(dst, w.data(), 0, w.size() * sizeof(float));
    }
}

// Fuse weight_norm for ConvTranspose1d AND transpose to [IC, K*OC] layout for mul_mat.
// GGUF weight_v is [K, OC, IC] (ggml ne[0]=K, ne[1]=OC, ne[2]=IC).
// weight_norm dim0=IC, fan=K*OC.  Fused output: w[ic*K_OC + k_oc].
// We need dst [IC, K*OC] in GGML (ne[0]=IC): element (ic, k_oc) = data[ic + k_oc*IC].
// So we transpose during fuse: data[k_oc * IC + ic] = fused[ic * K_OC + k_oc].
static void vae_fuse_wn_ct(struct ggml_tensor * dst, const GGUFModel & gf, const std::string & pfx) {
    struct ggml_tensor * mv     = ggml_get_tensor(gf.meta, (pfx + ".weight_v").c_str());
    const float *        g      = (const float *) gf_get_data(gf, (pfx + ".weight_g").c_str());
    const float *        v      = (const float *) gf_get_data(gf, (pfx + ".weight_v").c_str());
    int                  n_dims = ggml_n_dims(mv);
    int                  dim0   = (int) mv->ne[n_dims - 1];           // IC
    int                  fan    = (int) (ggml_nelements(mv) / dim0);  // K * OC
    std::vector<float>   w(dim0 * fan);
    for (int d = 0; d < dim0; d++) {                                  // d = ic
        float gv  = g[d];
        float nsq = 0;
        for (int i = 0; i < fan; i++) {
            float vv = v[d * fan + i];
            nsq += vv * vv;
        }
        float s = gv / (sqrtf(nsq) + 1e-12f);
        for (int i = 0; i < fan; i++) {  // i = k_oc
            float vv        = v[d * fan + i];
            w[i * dim0 + d] = vv * s;    // transposed: [k_oc * IC + ic]
        }
    }
    if (dst->type == GGML_TYPE_F16) {
        std::vector<ggml_fp16_t> w16(w.size());
        ggml_fp32_to_fp16_row(w.data(), w16.data(), (int) w.size());
        ggml_backend_tensor_set(dst, w16.data(), 0, w16.size() * sizeof(ggml_fp16_t));
    } else {
        ggml_backend_tensor_set(dst, w.data(), 0, w.size() * sizeof(float));
    }
}

// Load f32 snake param [C] -> exp -> f32 [1, C]
static void vae_load_snake(struct ggml_tensor * dst, const GGUFModel & gf, const std::string & name) {
    struct ggml_tensor * mt  = ggml_get_tensor(gf.meta, name.c_str());
    int                  C   = (int) mt->ne[0];  // PyTorch [C] -> ggml ne=[C]
    const float *        raw = (const float *) gf_get_data(gf, name.c_str());
    std::vector<float>   d(C);
    for (int i = 0; i < C; i++) {
        d[i] = expf(raw[i]);
    }
    ggml_backend_tensor_set(dst, d.data(), 0, C * sizeof(float));
}

// Load f32 snake param [C] -> 1/exp -> f32 [1, C] (reciprocal for mul fusion)
static void vae_load_snake_inv(struct ggml_tensor * dst, const GGUFModel & gf, const std::string & name) {
    struct ggml_tensor * mt  = ggml_get_tensor(gf.meta, name.c_str());
    int                  C   = (int) mt->ne[0];
    const float *        raw = (const float *) gf_get_data(gf, name.c_str());
    std::vector<float>   d(C);
    for (int i = 0; i < C; i++) {
        d[i] = 1.0f / expf(raw[i]);
    }
    ggml_backend_tensor_set(dst, d.data(), 0, C * sizeof(float));
}

// Load f32 bias [C]
static void vae_load_bias(struct ggml_tensor * dst, const GGUFModel & gf, const std::string & name) {
    struct ggml_tensor * mt  = ggml_get_tensor(gf.meta, name.c_str());
    int                  C   = (int) mt->ne[0];  // 1D: ne[0] = C
    const float *        raw = (const float *) gf_get_data(gf, name.c_str());
    std::vector<float>   d(C);
    for (int i = 0; i < C; i++) {
        d[i] = raw[i];
    }
    ggml_backend_tensor_set(dst, d.data(), 0, C * sizeof(float));
}

// Load model
static bool vae_ggml_load(VAEGGML * m, const char * path) {
    GGUFModel gf = {};
    if (!gf_load(&gf, path)) {
        fprintf(stderr, "[VAE] FATAL: cannot load %s\n", path);
        engine_fail(std::string("cannot load ") + path);
    }

    static const int strides[]   = { 6, 5, 4, 4, 2, 2 };
    static const int in_ch[]     = { 2048, 1024, 512, 256, 128, 64 };
    static const int out_ch[]    = { 1024, 512, 256, 128, 64, 64 };
    static const int dilations[] = { 1, 3, 9 };

    // HERESY 2304: the decoder's shape from the file (Standard when the keys are absent)
    auto key_u32 = [&](const char * key, uint32_t def) -> uint32_t {
        int64_t idx = gguf_find_key(gf.gguf, key);
        return idx < 0 ? def : gguf_get_val_u32(gf.gguf, idx);
    };
    int64_t f32_idx = gguf_find_key(gf.gguf, "yue2-vae.weights_f32");
    m->n_pre        = (int) key_u32("yue2-vae.decoder_pre_units", 0);
    int n_extra     = (int) key_u32("yue2-vae.decoder_extra_units", 0);
    m->halo         = (int) key_u32("yue2-vae.halo_frames", 0);
    // HERESY 3080 (Viktor 27.11.2026: «Standard VAE переведи в F32, пусть будет качественный»): every decoder keeps its weights F32, Standard
    // too (its F16 weights decoded −53 dB from its own float32, the order of error 2304 forbade for VAE-RS); the encoder (vae-enc.h) stays F16,
    // as the latents of every set were made with it. The file's own key is still read and said
    const bool f32_key = f32_idx >= 0 && gguf_get_val_bool(gf.gguf, f32_idx);
    m->f32          = true;
    (void) f32_key;
    if (m->n_pre < 0 || m->n_pre > 3 || n_extra < 0 || n_extra > 3) {
        fprintf(stderr, "[VAE] FATAL: %s: %d pre units, %d extra units a block (at most 3 and 3)\n", path, m->n_pre, n_extra);
        engine_fail(std::string(path) + ": " + std::to_string(m->n_pre) + " pre units, " + std::to_string(n_extra) + " extra units a block (at most 3 and 3)");
    }
    const enum ggml_type wt = m->f32 ? GGML_TYPE_F32 : GGML_TYPE_F16;

    // Phase 1: create tensor metadata (no_alloc context)
    size_t                  ctx_size = ggml_tensor_overhead() * 640;
    struct ggml_init_params p        = { ctx_size, NULL, true };
    m->weight_ctx                    = ggml_init(p);
    struct ggml_context * ctx        = m->weight_ctx;

    m->c1w = ggml_new_tensor_3d(ctx, wt, 7, 64, 2048);
    m->c1b = ggml_new_tensor_1d(ctx, GGML_TYPE_F32, 2048);
    auto new_unit = [&](VAEResUnit & ru, int C, int dil) {
        ru.dilation = dil;
        ru.s1a      = ggml_new_tensor_2d(ctx, GGML_TYPE_F32, 1, C);
        ru.s1b      = ggml_new_tensor_2d(ctx, GGML_TYPE_F32, 1, C);
        ru.c1w      = ggml_new_tensor_3d(ctx, wt, 7, C, C);
        ru.c1b      = ggml_new_tensor_1d(ctx, GGML_TYPE_F32, C);
        ru.s2a      = ggml_new_tensor_2d(ctx, GGML_TYPE_F32, 1, C);
        ru.s2b      = ggml_new_tensor_2d(ctx, GGML_TYPE_F32, 1, C);
        ru.c2w      = ggml_new_tensor_3d(ctx, wt, 1, C, C);
        ru.c2b      = ggml_new_tensor_1d(ctx, GGML_TYPE_F32, C);
    };
    for (int r = 0; r < m->n_pre; r++) {
        new_unit(m->pre[r], 2048, dilations[r]);
    }

    for (int i = 0; i < 6; i++) {
        VAEBlock & b = m->blk[i];
        b.in_ch      = in_ch[i];
        b.out_ch     = out_ch[i];
        b.stride     = strides[i];
        b.kernel     = strides[i] * 2;
        int C        = out_ch[i];
        b.sa         = ggml_new_tensor_2d(ctx, GGML_TYPE_F32, 1, in_ch[i]);
        b.sb         = ggml_new_tensor_2d(ctx, GGML_TYPE_F32, 1, in_ch[i]);
        b.ctw        = ggml_new_tensor_2d(ctx, wt, in_ch[i], b.kernel * out_ch[i]);
        b.ctb        = ggml_new_tensor_1d(ctx, GGML_TYPE_F32, out_ch[i]);
        b.n_ru       = 3 + n_extra;
        for (int r = 0; r < b.n_ru; r++) {
            new_unit(b.ru[r], C, dilations[r % 3]);
        }
    }
    m->sa  = ggml_new_tensor_2d(ctx, GGML_TYPE_F32, 1, 64);
    m->sb  = ggml_new_tensor_2d(ctx, GGML_TYPE_F32, 1, 64);
    m->c2w = ggml_new_tensor_3d(ctx, wt, 7, 64, 2);

    // Phase 2: allocate backend buffer
    BackendPair bp = backend_init("VAE");
    m->backend     = bp.backend;
    m->cpu_backend = bp.cpu_backend;
    m->sched       = backend_sched_new(bp, 8192);
    m->buf         = ggml_backend_alloc_ctx_tensors(ctx, m->backend);
    if (!m->buf) {
        fprintf(stderr, "[VAE] FATAL: failed to allocate weight buffer\n");
        g_engine_no_room = true;   // HERESY 3477: said to the caller, who has models to let go of and the job to answer for
        gf_close(&gf);
        return false;
    }
    fprintf(stderr, "[VAE] Backend: %s, Weight buffer: %.1f MB\n", ggml_backend_name(m->backend),
            (float) ggml_backend_buffer_get_size(m->buf) / (1024 * 1024));

    // Phase 3: load & fuse weights
    vae_fuse_wn(m->c1w, gf, "decoder.conv1");
    vae_load_bias(m->c1b, gf, "decoder.conv1.bias");
    auto load_unit = [&](VAEResUnit & ru, const std::string & rp) {
        vae_load_snake(ru.s1a, gf, rp + ".snake1.alpha");
        vae_load_snake_inv(ru.s1b, gf, rp + ".snake1.beta");
        vae_fuse_wn(ru.c1w, gf, rp + ".conv1");
        vae_load_bias(ru.c1b, gf, rp + ".conv1.bias");
        vae_load_snake(ru.s2a, gf, rp + ".snake2.alpha");
        vae_load_snake_inv(ru.s2b, gf, rp + ".snake2.beta");
        vae_fuse_wn(ru.c2w, gf, rp + ".conv2");
        vae_load_bias(ru.c2b, gf, rp + ".conv2.bias");
    };
    for (int r = 0; r < m->n_pre; r++) {
        load_unit(m->pre[r], "decoder.pre." + std::to_string(r));
    }

    for (int i = 0; i < 6; i++) {
        VAEBlock &  b       = m->blk[i];
        std::string blk_pfx = "decoder.block." + std::to_string(i);
        vae_load_snake(b.sa, gf, blk_pfx + ".snake1.alpha");
        vae_load_snake_inv(b.sb, gf, blk_pfx + ".snake1.beta");
        vae_fuse_wn_ct(b.ctw, gf, blk_pfx + ".conv_t1");
        vae_load_bias(b.ctb, gf, blk_pfx + ".conv_t1.bias");
        for (int r = 0; r < b.n_ru; r++) {
            load_unit(b.ru[r], blk_pfx + ".res_unit" + std::to_string(r + 1));
        }
    }
    vae_load_snake(m->sa, gf, "decoder.snake1.alpha");
    vae_load_snake_inv(m->sb, gf, "decoder.snake1.beta");
    vae_fuse_wn(m->c2w, gf, "decoder.conv2");

    if (m->n_pre || n_extra) {
        fprintf(stderr, "[VAE] Loaded: VAE-RS, %d units at the latent rate, %d units a block, %s weights, halo %d\n", m->n_pre,
                3 + n_extra, m->f32 ? "F32" : "F16", m->halo);
    } else {
        fprintf(stderr, "[VAE] Loaded: 6 blocks, upsample=1920x, F32 activations, %s weights\n", m->f32 ? "F32" : "F16");   // HERESY 3080
    }
    gf_close(&gf);
    return true;
}

// Graph building
// Snake activation (5-op naive decomposition for backend pattern fusion)
// y = x + sin(a * x)^2 * inv_b
// x: [T, C], exp_a: [1, C], inv_b: [1, C] (pre-computed at load)
// Backends pattern-match (mul -> sin -> sqr -> mul -> add) and dispatch
// to their fused snake kernel under the hood.
static struct ggml_tensor * vae_snake(struct ggml_context * ctx,
                                      struct ggml_tensor *  x,
                                      struct ggml_tensor *  exp_a,
                                      struct ggml_tensor *  inv_b) {
    struct ggml_tensor * ax = ggml_mul(ctx, x, exp_a);
    struct ggml_tensor * s  = ggml_sin(ctx, ax);
    struct ggml_tensor * s2 = ggml_sqr(ctx, s);
    struct ggml_tensor * d  = ggml_mul(ctx, s2, inv_b);
    return ggml_add(ctx, x, d);
}

// After ServeurpersoCom/yue2.cpp e646d52 (MIT), on CUDA and the CPU only (the review of 27.11.2026): our ggml's SYCL and Metal CONV_2D are
// naive one-output-per-thread kernels, slower there than im2col + the GEMM, and Vulkan's is unmeasured: those keep ggml_conv_1d byte for byte
static bool vae_conv_direct(const struct ggml_tensor * w) {
    if (!w->buffer) {
        return false;
    }
    const char * n = ggml_backend_buft_name(ggml_backend_buffer_get_type(w->buffer));
    return n && (strncmp(n, "CUDA", 4) == 0 || strncmp(n, "CPU", 3) == 0);
}

// Conv1d + bias: data [T, IC] -> [T_out, OC]
static struct ggml_tensor * vae_conv1d(struct ggml_context * ctx,
                                       struct ggml_tensor *  w,  // [K, IC, OC] (F16, pre-cast at load)
                                       struct ggml_tensor *  b,  // [OC] or NULL
                                       struct ggml_tensor *  x,  // [T, IC]
                                       int                   stride,
                                       int                   padding,
                                       int                   dilation) {
    struct ggml_tensor * y;
    if (w->type == GGML_TYPE_F32) {
        // HERESY 2304: ggml_conv_1d unfolds the input into F16 whatever the kernel, and the GEMM then runs in F16 (tiled and
        // whole decodes of VAE-RS differed by -55 dB, the fp16 error the release forbids). The same steps with an F32 unfold.
        struct ggml_tensor * col = ggml_im2col(ctx, w, x, stride, 0, padding, 0, dilation, 0, false, GGML_TYPE_F32);
        y = ggml_mul_mat(ctx, ggml_reshape_2d(ctx, col, col->ne[0], col->ne[2] * col->ne[1]),
                         ggml_reshape_2d(ctx, w, w->ne[0] * w->ne[1], w->ne[2]));
        // HERESY 2329: true float32 on CUDA too, where cuBLAS runs F32 in TF32 by default (-70 dB from the reference)
        ggml_prec_set_src(y, GGML_PREC_F32, 1);
        y = ggml_reshape_3d(ctx, y, col->ne[1], col->ne[2], w->ne[2]);
        y = ggml_cont(ctx, ggml_permute(ctx, y, 0, 2, 1, 3));
        y = ggml_reshape_2d(ctx, y, y->ne[0], y->ne[1]);
    } else if (vae_conv_direct(w)) {
        // After ServeurpersoCom/yue2.cpp e646d52 (MIT): implicit GEMM conv of a one row image, the patches only expand in
        // shared memory: [T, IC] -> [T_out, OC]. Every F16-weight conv: Standard's decoder and every encoder
        y = ggml_conv_2d_direct(ctx, ggml_reshape_4d(ctx, w, w->ne[0], 1, w->ne[1], w->ne[2]),
                                ggml_reshape_4d(ctx, x, x->ne[0], 1, x->ne[1], 1), stride, 1, padding, 0, dilation, 1);
        y = ggml_reshape_2d(ctx, y, y->ne[0], y->ne[2]);
    } else {
        y = ggml_conv_1d(ctx, w, x, stride, padding, dilation);
        // ggml_conv_1d returns [OL, OC, N=1], squeeze to 2d
        y = ggml_reshape_2d(ctx, y, y->ne[0], y->ne[1]);
    }
    if (b) {
        // bias [OC] -> [1, OC] for broadcast over OL dimension
        struct ggml_tensor * b2d = ggml_reshape_2d(ctx, b, 1, b->ne[0]);
        y                        = ggml_add(ctx, y, b2d);
    }
    return y;
}

// ConvTranspose1d via GEMM + col2im (replaces naive ggml_conv_transpose_1d)
// w: [IC, K*OC] pre-permuted at load time for mul_mat
// x: [T_in, IC]
// Returns: [T_out_cropped, OC]
static struct ggml_tensor * vae_conv_t1d(struct ggml_context * ctx,
                                         struct ggml_tensor *  w,  // [IC, K*OC] pre-permuted
                                         struct ggml_tensor *  b,  // [OC] or NULL
                                         struct ggml_tensor *  x,  // [T_in, IC]
                                         int                   stride,
                                         int                   padding,
                                         int                   oc) {
    // Step 1: Transpose x from [T_in, IC] to [IC, T_in] (contiguous copy)
    struct ggml_tensor * xt = ggml_cont(ctx, ggml_transpose(ctx, x));

    // Step 2: GEMM: contracts over IC (ne[0] of both)
    // w: [IC, K*OC]  xt: [IC, T_in]  ->  col: [K*OC, T_in]
    struct ggml_tensor * col = ggml_mul_mat(ctx, w, xt);
    if (w->type == GGML_TYPE_F32) {
        ggml_prec_set_src(col, GGML_PREC_F32, 1);   // HERESY 2329: the F32 decoder (VAE-RS) without TF32 on CUDA
    }

    // Step 3: col2im_1d scatter-add (F32 path, no BF16 casts)
    struct ggml_tensor * y = ggml_col2im_1d(ctx, col, stride, oc, padding);

    // Step 4: Add bias
    if (b) {
        struct ggml_tensor * b2d = ggml_reshape_2d(ctx, b, 1, b->ne[0]);
        y                        = ggml_add(ctx, y, b2d);
    }
    return y;
}

// ResUnit forward
static struct ggml_tensor * vae_res_unit(struct ggml_context * ctx,
                                         VAEResUnit *          ru,
                                         struct ggml_tensor *  x) {  // [T, C]
    struct ggml_tensor * skip = x;

    // snake1 -> dilated conv(k=7) -> snake2 -> conv(k=1)
    int pad = 3 * ru->dilation;  // (k-1)*dil/2 = 3*dil
    x       = vae_snake(ctx, x, ru->s1a, ru->s1b);
    x       = vae_conv1d(ctx, ru->c1w, ru->c1b, x, 1, pad, ru->dilation);
    x       = vae_snake(ctx, x, ru->s2a, ru->s2b);
    x       = vae_conv1d(ctx, ru->c2w, ru->c2b, x, 1, 0, 1);

    return ggml_add(ctx, skip, x);
}

// Build full VAE decode graph
// latent: [T_latent, 64] -> audio: [T_audio, 2]
static struct ggml_tensor * vae_ggml_build_graph(struct ggml_context * ctx,
                                                 VAEGGML *             m,
                                                 struct ggml_tensor *  latent) {  // [T, 64] input

    // conv1: [T, 64] -> [T, 2048]
    struct ggml_tensor * x = vae_conv1d(ctx, m->c1w, m->c1b, latent, 1, 3, 1);
    for (int r = 0; r < m->n_pre; r++) {   // HERESY 2304: VAE-RS units at the latent rate
        x = vae_res_unit(ctx, &m->pre[r], x);
    }

    // 6 decoder blocks
    for (int i = 0; i < 6; i++) {
        VAEBlock & b = m->blk[i];
        // snake -> conv_transpose (upsample), padding = ceil(stride / 2)
        x            = vae_snake(ctx, x, b.sa, b.sb);
        int pad      = (b.stride + 1) / 2;
        x            = vae_conv_t1d(ctx, b.ctw, b.ctb, x, b.stride, pad, b.out_ch);
        // 3 res units (6 in VAE-RS x3)
        for (int r = 0; r < b.n_ru; r++) {
            x = vae_res_unit(ctx, &b.ru[r], x);
        }
    }

    // Final: snake -> conv2(64->2, k=7, pad=3)
    x = vae_snake(ctx, x, m->sa, m->sb);
    x = vae_conv1d(ctx, m->c2w, NULL, x, 1, 3, 1);

    return x;  // [T_audio, 2]
}

// Core compute: ensure graph cached, set input, run. Returns T_audio or -1.
// Output remains in m->graph_output for caller to read as needed.
// HERESY 1169: why the decoder stopped, in words for the job (pipeline_generate and the decode of kept latents put it in
// last_error); after a failed allocation the scheduler is renewed, as the NAR's is: the next request asserted in the old one
inline std::string g_vae_error;
// HERESY 2626 (after timoncool/yue2.cpp 915fac4 and a34b0e4, MIT): a decode that is no sound (a sample not finite, or nothing but zeros) fails
// with its place, never passes as silence
static bool vae_no_sound(const float * a, size_t n, const char * where) {
    size_t bad = 0, nonzero = 0;
    for (size_t i = 0; i < n; i++) {
        if (!std::isfinite(a[i])) {
            bad++;
        } else if (a[i] != 0.0f) {
            nonzero++;
        }
    }
    if (!bad && nonzero) {
        return false;
    }
    char msg[320];
    snprintf(msg, sizeof msg, "The sound decoder made no sound at %s: %zu of %zu samples not finite, %zu not zero. The card may have failed it; "
             "make the song again.", where, bad, n, nonzero);
    g_vae_error = msg;
    fprintf(stderr, "[VAE] FATAL: %s\n", msg);
    return true;
}
// After timoncool/yue2.cpp PR #29 (MIT): a tile whose graph has no room on the device is not an error of the decode: the whole decode
// goes again in tiles half the size (vae_ggml_decode_tiled), down to VAE_MIN_CORE frames, and only then the words of HERESY 1169
static constexpr int    VAE_GRAPH_NO_FIT  = -2;
static constexpr int    VAE_MIN_CORE      = 64;
static constexpr size_t VAE_CARD_HEADROOM = (size_t) 768 * 1024 * 1024;   // what the desktop, a browser and the CUDA context hold of a card
// The last tile that had no room: why, for the log, and the device's free and total memory and the tile's frames with their context,
// for HERESY 1169's words
struct VAENoFit {
    std::string why;
    size_t      free_b   = 0;
    size_t      total_b  = 0;
    int         T_latent = 0;
};
inline VAENoFit g_vae_no_fit;

static bool vae_is_card(ggml_backend_t backend) {
    ggml_backend_dev_t dev = ggml_backend_get_device(backend);
    return dev && ggml_backend_dev_type(dev) != GGML_BACKEND_DEVICE_TYPE_CPU;
}

// A device's free and total memory as the decoder judges them. In the kitchen's build only (-DYUE2_VAE_TEST, never the Studio's, as
// YUE2_SEAM_TEST), YUE2_VAE_TEST_FREE_MB=<n> makes every device of the decoder report n MiB free less what its scheduler already holds
// there, as a card does after the earlier tiles: the no-room path on the processor (heresy/MISC/claude-arc/day-2026-11-27/vae-retile)
static void vae_device_memory(VAEGGML * m, ggml_backend_t backend, size_t * free_b, size_t * total_b) {
    *free_b                = 0;
    *total_b               = 0;
    ggml_backend_dev_t dev = ggml_backend_get_device(backend);
    if (dev) {
        ggml_backend_dev_memory(dev, free_b, total_b);
    }
#ifdef YUE2_VAE_TEST
    const char * forced_mb = getenv("YUE2_VAE_TEST_FREE_MB");
    if (forced_mb && *forced_mb) {
        const long long mb     = atoll(forced_mb);
        const size_t    forced = mb > 0 ? (size_t) mb * 1048576 : 0, held = ggml_backend_sched_get_buffer_size(m->sched, backend);
        *free_b             = forced > held ? forced - held : 0;
    }
#else
    (void) m;
#endif
}

// After timoncool/yue2.cpp PR #29 (MIT): whether a tile's graph fits the devices, asked before anything is allocated: a card given a
// graph it has no room for fails the allocation or, on Windows with the NVIDIA driver's default, spills into the computer's memory and
// runs many times slower. Measured on a scheduler of its own (reserve_size changes the allocator's books, and the live one must not come
// to think a buffer it never allocated is there); what the live one already holds for an earlier tile is room the new graph reuses. A
// device that reports no memory (CUDA's failed query says 0 of 0) is not judged here: its allocation is
static bool vae_graph_fits(VAEGGML * m, struct ggml_cgraph * graph, int T_latent) {
    const int                               count = ggml_backend_sched_get_n_backends(m->sched);
    std::vector<ggml_backend_t>             backends(count);
    std::vector<ggml_backend_buffer_type_t> bufts(count);
    for (int i = 0; i < count; ++i) {
        backends[i] = ggml_backend_sched_get_backend(m->sched, i);
        bufts[i]    = ggml_backend_sched_get_buffer_type(m->sched, backends[i]);
    }
    ggml_backend_sched_t measure = ggml_backend_sched_new(backends.data(), bufts.data(), count, 8192, false, true);   // as the live one
    if (!measure) {
        fprintf(stderr, "[VAE] A tile of %d frames could not be measured: its allocation decides\n", T_latent);
        return true;
    }
    std::vector<size_t> sizes(count);
    ggml_backend_sched_reserve_size(measure, graph, sizes.data());
    ggml_backend_sched_free(measure);
    bool fits = true;
    for (int i = 0; i < count; ++i) {
        size_t free_b = 0, total_b = 0;
        vae_device_memory(m, backends[i], &free_b, &total_b);
        // the driver tells a process the room it has itself, not what the desktop and other programs hold on the card: a card's graph
        // leaves them VAE_CARD_HEADROOM, or it would be taken as fitting and spill
        const bool   card = vae_is_card(backends[i]);
        const size_t held = ggml_backend_sched_get_buffer_size(m->sched, backends[i]);
        const size_t room = card ? (free_b > VAE_CARD_HEADROOM ? free_b - VAE_CARD_HEADROOM : 0) : free_b;
        if (total_b && sizes[i] > held && sizes[i] - held > room) {
            char kept[64] = "";
            if (card) {
                snprintf(kept, sizeof kept, ", %.2f GB kept for the desktop", (double) VAE_CARD_HEADROOM / 1073741824.0);
            }
            char why[256];
            snprintf(why, sizeof why, "one of %d frames with its context needs %.2f GB on %s, %.2f GB is left for it (%.2f of %.2f GB free%s)",
                     T_latent, (double) sizes[i] / 1073741824.0, ggml_backend_name(backends[i]), (double) (room + held) / 1073741824.0,
                     (double) free_b / 1073741824.0, (double) total_b / 1073741824.0, kept);
            g_vae_no_fit = { why, free_b, total_b, T_latent };
            fprintf(stderr, "[VAE] No room for a tile: %s\n", why);
            fits = false;
        }
    }
    return fits;
}

// The operations of a tile's graph the device refuses (HERESY 3579: counted here for a tile about to be computed and for the choice of the first one alike)
struct VAERefused {
    size_t ops     = 0;
    size_t by_size = 0;   // refused for a tensor past the largest buffer, as far as can be told
    size_t largest = 0;
};

static VAERefused vae_ops_refused(VAEGGML * m, struct ggml_cgraph * graph) {
    constexpr size_t large = (size_t) 1024 * 1024 * 1024;   // no tensor of a tile of VAE_MIN_CORE frames with its halo comes near it
    VAERefused       r;
#ifdef YUE2_VAE_TEST
    const char * forced_mb = getenv("YUE2_VAE_TEST_LARGEST_MB");   // the kitchen's build only: any device refuses a tensor past n MiB, as Vulkan does
    const size_t forced    = forced_mb && *forced_mb ? (size_t) atoll(forced_mb) * 1048576 : 0;
#endif
    for (int i = 0; i < ggml_graph_n_nodes(graph); i++) {
        struct ggml_tensor * node   = ggml_graph_node(graph, i);
        size_t               widest = 0;
        for (const struct ggml_tensor * t : { (const struct ggml_tensor *) node, (const struct ggml_tensor *) node->src[0], (const struct ggml_tensor *) node->src[1] }) {
            widest = t && ggml_nbytes(t) > widest ? ggml_nbytes(t) : widest;
        }
#ifdef YUE2_VAE_TEST
        if (forced && node->op != GGML_OP_NONE && widest > forced) {
            r.ops++;
            r.by_size++;
            r.largest = widest > r.largest ? widest : r.largest;
            continue;
        }
#endif
        if (node->op == GGML_OP_NONE || ggml_backend_supports_op(m->backend, node)) {
            continue;
        }
        r.ops++;
        r.by_size += widest > large;
        r.largest = widest > r.largest ? widest : r.largest;
    }
    return r;
}

// Whether a tensor past the driver's largest buffer is refused here: ggml's Vulkan alone. CUDA, SYCL and the processor have no such limit, and their
// decode is not asked anything new (HERESY 3579)
static bool vae_has_largest_buffer(VAEGGML * m) {
#ifdef YUE2_VAE_TEST
    if (getenv("YUE2_VAE_TEST_LARGEST_MB")) {
        return true;
    }
#endif
    return vae_is_card(m->backend) && strncmp(ggml_backend_name(m->backend), "Vulkan", 6) == 0;
}

// Operations the device refuses go to the processor without a word, and their inputs, the unfolded sound (up to 2 GB) and the weights, are
// copied off the card and back at every one of them. ggml Vulkan refuses an operation on a tensor past the driver's largest buffer (2 GB on
// some AMD drivers; an unfold of 632 frames is 2.2 GB): then the tile is halved, as one without room is. What no smaller tile would mend is said once
static bool vae_ops_fit_device(VAEGGML * m, struct ggml_cgraph * graph, int T_latent) {
    if (!vae_is_card(m->backend) && !vae_has_largest_buffer(m)) {
        return true;
    }
    const VAERefused found   = vae_ops_refused(m, graph);
    const size_t     refused = found.ops, largest = found.largest, by_size = found.by_size;
    if (!refused) {
        return true;
    }
    if (by_size == refused && vae_has_largest_buffer(m)) {
        size_t free_b = 0, total_b = 0;
        vae_device_memory(m, m->backend, &free_b, &total_b);
        char why[200];
        snprintf(why, sizeof why, "%zu operations of one of %d frames are past the largest buffer of %s (%.2f GB in one)", refused, T_latent,
                 ggml_backend_name(m->backend), (double) largest / 1073741824.0);
        g_vae_no_fit = { why, free_b, total_b, T_latent };
        fprintf(stderr, "[VAE] No room for a tile: %s\n", why);
        return false;
    }
    static bool said = false;
    if (!said) {
        said = true;
        fprintf(stderr, "[VAE] WARNING: %s refuses %zu of the decoder's %d operations: they run on the processor, slowly\n",
                ggml_backend_name(m->backend), refused, ggml_graph_n_nodes(graph));
    }
    return true;
}

// HERESY 1169: after a failed allocation the scheduler is renewed, as the NAR's is: the next request asserted in the old one
static void vae_sched_renew(VAEGGML * m) {
    ggml_backend_sched_free(m->sched);
    BackendPair bp = { m->backend, m->cpu_backend, m->backend != m->cpu_backend };
    m->sched       = backend_sched_new(bp, 8192);
}

// HERESY 1169: the words, once even the smallest tiles had no room, for the last tile that had none. They stay as they were, word for
// word: the console's twelve catalogs translate this one template, and its /^Out of GPU memory/ offers the next smaller copy of the
// model; what that tile needed and what was left goes to the log
static void vae_out_of_memory(int core_frames) {
    fprintf(stderr, "[VAE] No room even in tiles of %d frames: %s\n", core_frames, g_vae_no_fit.why.c_str());
    char msg[400];
    snprintf(msg, sizeof msg,
             "Out of GPU memory for decoding the sound: %.1f of %.1f GB free for a tile of %d frames. A smaller copy of the "
             "model (Q8_0) or fewer probes at once leaves it room.",
             (double) g_vae_no_fit.free_b / 1073741824.0, (double) g_vae_no_fit.total_b / 1073741824.0, g_vae_no_fit.T_latent);
    g_vae_error = msg;
    fprintf(stderr, "[VAE] %s\n", msg);
}

// After timoncool/yue2.cpp PR #29 (MIT): the cached graph, let go once the scheduler no longer uses its tensors
static void vae_graph_clear(VAEGGML * m) {
    ggml_backend_sched_reset(m->sched);
    if (m->graph_ctx) {
        ggml_free(m->graph_ctx);
    }
    free(m->graph_buf);
    m->graph_ctx    = NULL;
    m->graph_buf    = NULL;
    m->graph        = NULL;
    m->graph_input  = NULL;
    m->graph_output = NULL;
    m->graph_T      = 0;
}

// Returns T_audio, -1 on an error, or VAE_GRAPH_NO_FIT when the graph of this window has no room on the device (measured first unless
// `measure` is false, the second building of a graph that was measured)
static int vae_ggml_compute(VAEGGML *     m,
                            const float * latent,          // [T_full, 64] time-major
                            int           T_latent,        // window length to decode
                            int           win_start = 0,   // offset into latent
                            bool          measure   = true) {

    // Build graph only when T_latent changes (cached for tiled decode reuse)
    if (m->graph_T != T_latent) {
        vae_graph_clear(m);

        // Graph context (generous fixed allocation)
        size_t ctx_size = ggml_tensor_overhead() * 4096 + ggml_graph_overhead_custom(8192, false);   // 2304: VAE-RS ~2.3x the nodes
        m->graph_buf    = (uint8_t *) malloc(ctx_size);
        if (!m->graph_buf) {
            fprintf(stderr, "[VAE] FATAL: OOM allocating graph context (%zu bytes) for T=%d\n", ctx_size, T_latent);
            m->graph_T = 0;
            return -1;
        }
        struct ggml_init_params p   = { ctx_size, m->graph_buf, true };
        struct ggml_context *   ctx = ggml_init(p);
        m->graph_ctx                = ctx;

        m->graph_input = ggml_new_tensor_2d(ctx, GGML_TYPE_F32, T_latent, 64);
        ggml_set_name(m->graph_input, "vae_input");
        ggml_set_input(m->graph_input);

        m->graph_output = vae_ggml_build_graph(ctx, m, m->graph_input);
        ggml_set_name(m->graph_output, "vae_output");
        ggml_set_output(m->graph_output);

        m->graph = ggml_new_graph_custom(ctx, 8192, false);
        ggml_build_forward_expand(m->graph, m->graph_output);

        if (measure) {
            // After timoncool/yue2.cpp PR #29 (MIT): measuring may rewrite the graph's edges (the measuring scheduler's copies
            // between devices, freed with it), so the graph that is computed is built afresh
            const bool fits = vae_ops_fit_device(m, m->graph, T_latent) && vae_graph_fits(m, m->graph, T_latent);
            vae_graph_clear(m);
            return fits ? vae_ggml_compute(m, latent, T_latent, win_start, false) : VAE_GRAPH_NO_FIT;
        }
        if (!ggml_backend_sched_alloc_graph(m->sched, m->graph)) {
            size_t free_b = 0, total_b = 0;   // measured as fitting, and still no room: smaller tiles too
            vae_device_memory(m, m->backend, &free_b, &total_b);
            char why[256];
            snprintf(why, sizeof why, "one of %d frames with its context could not be allocated (%s: %.2f of %.2f GB free)", T_latent,
                     ggml_backend_name(m->backend), (double) free_b / 1073741824.0, (double) total_b / 1073741824.0);
            g_vae_no_fit = { why, free_b, total_b, T_latent };
            fprintf(stderr, "[VAE] No room for a tile: %s\n", why);
            vae_graph_clear(m);
            vae_sched_renew(m);
            return VAE_GRAPH_NO_FIT;
        }

        m->graph_T = T_latent;
        fprintf(stderr, "[VAE] Graph: %d nodes, T_latent=%d, working buffer %.1f MB\n", ggml_graph_n_nodes(m->graph), T_latent,
                ggml_backend_sched_get_buffer_size(m->sched, m->backend) / 1048576.0);   // HERESY 2304: what a tile costs
    }

    // Extract window + transpose: [T, 64] time-major -> ggml [T, 64] channel-major
    size_t in_size = 64 * T_latent;
    if (m->scratch_in.size() < in_size) {
        m->scratch_in.resize(in_size);
    }
    for (int c = 0; c < 64; c++) {
        for (int t = 0; t < T_latent; t++) {
            m->scratch_in[c * T_latent + t] = latent[(win_start + t) * 64 + c];
        }
    }
    ggml_backend_tensor_set(m->graph_input, m->scratch_in.data(), 0, in_size * sizeof(float));

    const enum ggml_status status = ggml_backend_sched_graph_compute(m->sched, m->graph);   // HERESY 2626
    if (status != GGML_STATUS_SUCCESS) {
        char msg[200];
        snprintf(msg, sizeof msg, "The sound decoder failed on the card (status %d) for a tile of %d frames at %d.", (int) status, T_latent, win_start);
        g_vae_error = msg;
        fprintf(stderr, "[VAE] FATAL: %s\n", msg);
        return -1;
    }

    return (int) m->graph_output->ne[0];
}

// Decode API: latent [T_latent, 64] -> audio [2, T_audio] flat.
// Returns T_audio (or -1 on error, VAE_GRAPH_NO_FIT when the song has no room whole).
static int vae_ggml_decode(VAEGGML * m, const float * latent, int T_latent, float * audio_out, int max_T_audio) {
    int T_audio = T_latent * 1920 - 64;
    if (T_audio > max_T_audio) {
        fprintf(stderr, "[VAE] T_audio %d exceeds max %d\n", T_audio, max_T_audio);
        return -1;
    }

    Timer decode_timer;
    int   T_out = vae_ggml_compute(m, latent, T_latent, 0);
    if (T_out < 0) {
        return T_out;
    }

    ggml_backend_tensor_get(m->graph_output, audio_out, 0, T_out * 2 * sizeof(float));
    if (vae_no_sound(audio_out, (size_t) T_out * 2, "the whole song")) {   // HERESY 2626
        return -1;
    }

    fprintf(stderr, "[VAE] Decoded: T_latent=%d -> T_audio=%d (%.2fs @ 48kHz), %.0f ms\n", T_latent, T_out,
            (float) T_out / 48000.0f, decode_timer.ms());
    return T_out;
}

// Tiled decode: exact halo crop for bounded VRAM usage.
// Each tile decodes [start - halo, end + halo) and keeps only its core samples,
// so every output sample carries the full receptive field of the untiled
// decoder. There is no crossfade and no zero padding: the concatenated cores
// are the waveform. Returns T_audio (samples per channel), -1 on error, or VAE_GRAPH_NO_FIT when a tile has no room.
static int vae_ggml_decode_tiles(VAEGGML *     m,
                                 const float * latent,     // [T_latent, 64] flat time-major
                                 int           T_latent,
                                 float *       audio_out,  // [2, T_audio] flat (caller allocs)
                                 int           max_T_audio,
                                 int           core_frames,
                                 int           halo_frames,
                                 bool (*cancel)(void *),
                                 void * cancel_data) {
    int total = T_latent * 1920 - 64;
    if (total > max_T_audio) {
        fprintf(stderr, "[VAE] T_audio %d exceeds max %d\n", total, max_T_audio);
        return -1;
    }

    // HERESY 2304: never less context than the decoder needs (VAE-RS x3: 60 frames; with 16 its tiles differ by up to
    // 0.16 near a seam)
    if (halo_frames < m->halo) {
        halo_frames = m->halo;
    }

    // Short sequence: decode directly
    if (T_latent <= core_frames) {
        return vae_ggml_decode(m, latent, T_latent, audio_out, max_T_audio);
    }

    int num_tiles = (T_latent + core_frames - 1) / core_frames;

    fprintf(stderr, "[VAE] Tiled decode: %d tiles (core=%d, halo=%d)\n", num_tiles, core_frames, halo_frames);
    Timer decode_timer;

    for (int i = 0; i < num_tiles; i++) {
        if (cancel && cancel(cancel_data)) {
            fprintf(stderr, "[VAE] Cancelled at tile %d/%d\n", i, num_tiles);
            return -1;
        }
        int start = i * core_frames;
        int end   = (start + core_frames > T_latent) ? T_latent : start + core_frames;
        int left  = (start - halo_frames < 0) ? 0 : start - halo_frames;
        int right = (end + halo_frames > T_latent) ? T_latent : end + halo_frames;

        int tile_T = vae_ggml_compute(m, latent, right - left, left);
        if (tile_T == VAE_GRAPH_NO_FIT) {   // after timoncool/yue2.cpp PR #29 (MIT): the caller decodes again in smaller tiles
            return VAE_GRAPH_NO_FIT;
        }
        if (tile_T < 0) {
            fprintf(stderr, "[VAE] FATAL: tile %d decode failed\n", i);
            return -1;
        }

        // The left halo scales exactly by 1920, the missing 64 samples are a tail
        int out_start = start * 1920;
        int out_end   = (end * 1920 > total) ? total : end * 1920;
        int crop      = (start - left) * 1920;
        int core_len  = out_end - out_start;
        if (crop + core_len > tile_T) {
            fprintf(stderr, "[VAE] FATAL: tile %d does not cover its core\n", i);
            return -1;
        }

        // Layout: [ch0: tile_T floats, ch1: tile_T floats]
        ggml_backend_tensor_get(m->graph_output, audio_out + out_start, crop * sizeof(float), core_len * sizeof(float));
        ggml_backend_tensor_get(m->graph_output, audio_out + max_T_audio + out_start, (tile_T + crop) * sizeof(float),
                                core_len * sizeof(float));
        char where[64];   // HERESY 2626: each tile's core, both channels
        snprintf(where, sizeof where, "tile %d of %d", i + 1, num_tiles);
        if (vae_no_sound(audio_out + out_start, (size_t) core_len, where) || vae_no_sound(audio_out + max_T_audio + out_start, (size_t) core_len, where)) {
            return -1;
        }
    }

    // Compact ch1 from offset max_T_audio to offset total
    memmove(audio_out + total, audio_out + max_T_audio, total * sizeof(float));

    fprintf(stderr, "[VAE] Tiled decode done: %d tiles -> T_audio=%d (%.2fs @ 48kHz), %.0f ms\n", num_tiles, total,
            (float) total / 48000.0f, decode_timer.ms());

    return total;
}

// HERESY 3579: the largest tile the Vulkan driver takes, asked of ggml before the first one is computed: the graph of a window is built with no memory
// behind it and each of its operations put to the device (a few milliseconds). ggml_backend_buft_get_max_size is not asked: on Vulkan it says how much ggml
// puts in one allocation (1 GB), not the driver's maxBufferSize, which only the operations' answers have in them. How much memory is free is judged later,
// tile by tile, as before (vae_graph_fits)
static int vae_first_core(VAEGGML * m, int T_latent, int core_frames, int halo_frames) {
    if (!vae_has_largest_buffer(m)) {
        return core_frames;
    }
    size_t     largest = 0;   // of the tile as asked, for the log
    const auto fits    = [&](int window) {
        struct ggml_init_params p   = { ggml_tensor_overhead() * 4096 + ggml_graph_overhead_custom(8192, false), NULL, true };
        struct ggml_context *   ctx = ggml_init(p);
        if (!ctx) {
            return true;      // not known: the decode finds out, as before
        }
        struct ggml_tensor * input = ggml_new_tensor_2d(ctx, GGML_TYPE_F32, window, 64);
        ggml_set_input(input);
        struct ggml_cgraph * graph = ggml_new_graph_custom(ctx, 8192, false);
        ggml_build_forward_expand(graph, vae_ggml_build_graph(ctx, m, input));
        const VAERefused found = vae_ops_refused(m, graph);
        ggml_free(ctx);
        largest = largest ? largest : found.largest;
        return !(found.ops && found.by_size == found.ops);
    };
    const int core = vae_core_that_fits(T_latent, core_frames, halo_frames < m->halo ? m->halo : halo_frames, fits, VAE_MIN_CORE);
    if (core != core_frames) {
        fprintf(stderr, "[VAE] Tiles of %d frames, the largest %s takes: one of %d would need %.2f GB in one buffer\n", core,
                ggml_backend_name(m->backend), T_latent < core_frames ? T_latent : core_frames, (double) largest / 1073741824.0);
    }
    return core;
}

// After timoncool/yue2.cpp PR #29 (MIT): decodes in tiles of core_frames, and when a tile's graph has no room on the device, decodes the
// whole of it again in tiles half the size, down to VAE_MIN_CORE frames: nothing of a pass that did not fit is kept. An error or a cancel
// is not retried. The halo stays what the decoder needs (HERESY 2304), so a smaller tile is the same sound: byte for byte on the CPU,
// Standard and VAE-RS x3, tiles of 512, 256, 128 and 64 (heresy/MISC/claude-arc/day-2026-11-27/vae-retile). The signature is the one
// every caller had; -1 when even the smallest tiles had no room, with the words in g_vae_error (HERESY 1169).
static int vae_ggml_decode_tiled(VAEGGML *     m,
                                 const float * latent,     // [T_latent, 64] flat time-major
                                 int           T_latent,
                                 float *       audio_out,  // [2, T_audio] flat (caller allocs)
                                 int           max_T_audio,
                                 int           core_frames = 1024,
                                 int           halo_frames = 16,
                                 bool (*cancel)(void *)    = nullptr,
                                 void * cancel_data        = nullptr) {
    core_frames = vae_first_core(m, T_latent, core_frames, halo_frames);   // HERESY 3579: Vulkan's alone, elsewhere as asked
    for (;;) {
        const int result = vae_ggml_decode_tiles(m, latent, T_latent, audio_out, max_T_audio, core_frames, halo_frames, cancel,
                                                 cancel_data);
        if (result != VAE_GRAPH_NO_FIT) {
            return result;
        }
        const int frames = T_latent < core_frames ? T_latent : core_frames;
        if (frames <= VAE_MIN_CORE) {
            vae_out_of_memory(frames);
            return -1;
        }
        core_frames = frames / 2 < VAE_MIN_CORE ? VAE_MIN_CORE : frames / 2;
        if (cancel && cancel(cancel_data)) {
            fprintf(stderr, "[VAE] Cancelled before decoding again in tiles of %d frames\n", core_frames);
            return -1;
        }
        fprintf(stderr, "[VAE] No room for the decoder: decoding again in tiles of %d frames\n", core_frames);
    }
}

// Free
static void vae_ggml_free(VAEGGML * m) {
    if (m->graph_ctx) {
        ggml_backend_sched_reset(m->sched);
        ggml_free(m->graph_ctx);
        free(m->graph_buf);
    }
    if (m->sched) {
        ggml_backend_sched_free(m->sched);
    }
    if (m->buf) {
        ggml_backend_buffer_free(m->buf);
    }
    if (m->weight_ctx) {
        ggml_free(m->weight_ctx);
    }
    backend_release(m->backend, m->cpu_backend);
    *m = {};
}
