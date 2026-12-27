// nar.h : NAR flow matching path of the MoT backbone (GGML)
//
// The NAR half carries its own complete parameter set per layer and shares the
// embeddings, the final norm and RoPE with the AR half. It predicts the
// velocity field of the acoustic latents. It holds nothing of the AR half:
// it loads the shared norm itself and reads the KV cache through a handle,
// so the AR weights may leave VRAM before it runs.
//
// Attention: NAR queries see the AR prefix in full and each other
// bidirectionally, AR positions never see the NAR ones. The AR prefix is
// exactly the KV cache the AR pass already filled, so the reference
// cat(ar_k, nar_k) is the contiguous cache window [0, ar_len + N_nar) and the
// attention runs unmasked.
//
// Positions: the NAR block continues the AR RoPE positions, and carries a
// second non-learnable sinusoidal embedding over its own frame index.
// The latent sequence is LATENT_START, T_lat content frames, LATENT_END, with
// clean zeros at both ends.
//
// Variations: M noise draws of the same block solve in one graph, the AR
// prefix rows repeated for each, the frame inputs shared.
#pragma once

#include "debug.h"
#include "qwen3-lm.h"
#include "timer.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>

#define YUE2_NAR_GRAPH_NODES (8192 + 16 * 2048)  // HERESY 1447: and room for the LoRAs that run with the graph
#define YUE2_TIME_EMBED_DIM  256
#define YUE2_NAR_MASK_PAD    64
#define YUE2_NAR_KV_PAD      256  // Local addition: see nar_kv_pad()
#define YUE2_NAR_KV_PAD_VK   64   // HERESY 3525, 3544: an AMD card or an Intel Arc through Vulkan, see nar_kv_pad_of()
#define YUE2_NAR_ATTN_BYTES  ((size_t) 512 * 1024 * 1024)  // scores one step of nar_attn_rows() holds

// Named probes of the velocity graph, read by the cossim harness: the key
// depths of the latent block and the layer 0 attention output
#define YUE2_NAR_PROBE_LAYERS { 0, 7, 14, 21, 27 }

struct Yue2NAR {
    Qwen3LMConfig cfg;  // the backbone config, shared with the AR half
    bool          use_flash_attn;
    bool          clamp_fp16;
    int           pad_kv;  // Local addition: pad the attention keys to a multiple of this, 0 not at all (nar_kv_pad_of)
    size_t        attn_bytes;  // without flash attention on Vulkan: the scores held at a time, 0 all (nar_attn_rows)

    int   latent_dim;
    float timestep_shift;

    Qwen3Layer           layers[QW3LM_MAX_LAYERS];  // nar_* weight set
    struct ggml_tensor * final_norm;                // [H], the norm both halves end with
    struct ggml_tensor * vae2llm_w, *vae2llm_b;     // [latent_dim, H], [H]
    struct ggml_tensor * llm2vae_w, *llm2vae_b;     // [H, latent_dim], [latent_dim]
    struct ggml_tensor * time_w0, *time_b0;         // [256, H], [H]
    struct ggml_tensor * time_w1, *time_b1;         // [H, H], [H]

    WeightCtx             wctx;
    struct ggml_context * input_ctx;  // shape-constant inputs, outside the graph allocation
    ggml_backend_buffer_t input_buf;
    ggml_backend_t        backend;
    ggml_backend_t        cpu_backend;
    ggml_backend_sched_t  sched;

    // Graph cache: the ODE replays one shape for every one of its evaluations
    GraphArena           arena;       // stable node addresses across rebuilds
    struct ggml_cgraph * graph;
    struct ggml_tensor * in_x;        // [latent_dim, N_nar, M]
    struct ggml_tensor * in_time;     // [256]
    struct ggml_tensor * in_pos_emb;  // [H, N_nar]
    struct ggml_tensor * in_pos;      // [N_nar] i32
    struct ggml_tensor * in_mask;     // [ar_len + N_nar, pad(N_nar)] f16, all zero
    struct ggml_tensor * out_v;       // [latent_dim, T_lat, M]
    int                  graph_T;     // cached T_lat (0 = no cache)
    int                  graph_M;     // cached variation count
    int                  graph_ar;    // cached ar_len
    int                  graph_set;   // cached KV set

    // HERESY 1447: the LoRAs that run with the graph (lora-rt.h), NULL otherwise; the graph is built anew at every
    // evaluation, so a set attached or changed between chunks is read at the next one
    const LoraRtSet * lora_rt = nullptr;

    std::vector<float>   scratch_x;
    std::vector<float>   scratch_pos_emb;
    std::vector<int32_t> scratch_pos;
};

// Load the nar_* weight set of one layer, mirroring qwen3_load_layer
static void nar_load_layer(WeightCtx *         wctx,
                           const GGUFModel &   gf,
                           Qwen3Layer *        ly,
                           const std::string & prefix,
                           int                 layer_idx = -1) {
    ly->input_layernorm     = gf_load_tensor_f32(wctx, gf, prefix + ".nar_input_layernorm.weight");
    ly->post_attn_layernorm = gf_load_tensor_f32(wctx, gf, prefix + ".nar_pre_mlp_layernorm.weight");

    ly->qkv = gf_load_qkv_fused(wctx, gf, prefix + ".nar_self_attn.q_proj.weight",
                                prefix + ".nar_self_attn.k_proj.weight", prefix + ".nar_self_attn.v_proj.weight");
    if (!ly->qkv) {
        ly->q_proj = gf_load_tensor(wctx, gf, prefix + ".nar_self_attn.q_proj.weight");
        ly->k_proj = gf_load_tensor(wctx, gf, prefix + ".nar_self_attn.k_proj.weight");
        ly->v_proj = gf_load_tensor(wctx, gf, prefix + ".nar_self_attn.v_proj.weight");
        if (layer_idx == 0) {
            fprintf(stderr, "[NAR] Attn: all separate\n");
        }
    } else if (layer_idx == 0) {
        fprintf(stderr, "[NAR] Attn: Q+K+V fused\n");
    }

    ly->o_proj = gf_load_tensor(wctx, gf, prefix + ".nar_self_attn.o_proj.weight");
    ly->q_norm = gf_load_tensor_f32(wctx, gf, prefix + ".nar_self_attn.q_norm.weight");
    ly->k_norm = gf_load_tensor_f32(wctx, gf, prefix + ".nar_self_attn.k_norm.weight");

    ly->gate_up =
        gf_load_pair_fused(wctx, gf, prefix + ".nar_mlp.gate_proj.weight", prefix + ".nar_mlp.up_proj.weight");
    if (!ly->gate_up) {
        ly->gate_proj = gf_load_tensor(wctx, gf, prefix + ".nar_mlp.gate_proj.weight");
        ly->up_proj   = gf_load_tensor(wctx, gf, prefix + ".nar_mlp.up_proj.weight");
        if (layer_idx == 0) {
            fprintf(stderr, "[NAR] MLP: gate+up separate\n");
        }
    } else if (layer_idx == 0) {
        fprintf(stderr, "[NAR] MLP: gate+up fused\n");
    }
    ly->down_proj = gf_load_tensor(wctx, gf, prefix + ".nar_mlp.down_proj.weight");
}

// HERESY 3525: what the sound half's keys are padded to a multiple of. 256 on CUDA (nar_kv_pad). 64 on an AMD card through Vulkan, after
// engival/yue2.cpp 9b0c92bb (Richard Lavigne, MIT): ggml Vulkan's flash attention reads K and V in tiles of 64 keys and checks the bounds of
// every tile, not only of the last, unless the keys are a multiple of 64. He measured on an RX 7900 XTX, RADV, 164 s of audio, 16 steps:
// attention 17.6 -> 12.6 ms a call, the sound stage 23.3 -> 19.2 s; padded against unpadded 41 to 47 dB. Only with the AMD switch on (HERESY
// 3540, yue2_amd_new). HERESY 3544: 64 on an Intel Arc through Vulkan too, measured on an Arc Pro B50 (Mesa, 27.12.2026, 40 s of audio, 12 steps):
// 1045 -> 793 ms a step (40 s of sound), 2262 -> 1663 (a whole song), 49 dB against unpadded; 256 is no quicker than 64. No switch there: it is our own measure. 0 elsewhere (SYCL, other
// Vulkan cards, the processor: byte for byte as before; nobody measured them).
// YUE2_NAR_KV_PAD=<n> says it by hand, 0 not at all, for a test
static int nar_kv_pad_of(ggml_backend_t backend) {
    if (const char * e = getenv("YUE2_NAR_KV_PAD")) {
        char *     end = NULL;
        const long v   = strtol(e, &end, 10);
        if (end != e && !*end && v >= 0 && v <= 4096) {
            return (int) v;
        }
    }
    const char * name = ggml_backend_name(backend);
    if (strncmp(name, "CUDA", 4) == 0) {
        return YUE2_NAR_KV_PAD;
    }
    return yue2_amd_new(backend) || backend_is_arc_vulkan(backend) ? YUE2_NAR_KV_PAD_VK : 0;
}

// Load the NAR half, the adapters merged into its projections and the latent
// projections
static bool nar_load(Yue2NAR * n, const char * gguf_path, const std::vector<AdapterUse> & adapters) {
    *n = {};

    GGUFModel gf = {};
    if (!gf_load(&gf, gguf_path)) {
        fprintf(stderr, "[NAR] FATAL: cannot load %s\n", gguf_path);
        return false;
    }

    n->cfg            = qw3lm_load_config(gf);
    n->latent_dim     = qw3lm_json_int(gf_get_str(gf, "yue2.config_json"), "latent_dim", 64);
    n->timestep_shift = qw3lm_json_float(gf_get_str(gf, "yue2.config_json"), "timestep_shift", 1.0f);

    BackendPair bp    = backend_init("NAR");
    n->backend        = bp.backend;
    n->cpu_backend    = bp.cpu_backend;
    n->sched          = backend_sched_new(bp, YUE2_NAR_GRAPH_NODES);
    n->use_flash_attn = bp.has_gpu;
    n->pad_kv         = nar_kv_pad_of(bp.backend);
    n->attn_bytes     = strncmp(ggml_backend_name(bp.backend), "Vulkan", 6) == 0 ? YUE2_NAR_ATTN_BYTES : 0;
    if (const char * mb = getenv("YUE2_NAR_ATTN_MB")) {   // for the test: MiB of scores at a time, 0 all rows at once as before
        n->attn_bytes = n->attn_bytes && atoi(mb) > 0 ? (size_t) atoi(mb) * 1024 * 1024 : 0;
    }

    // layers * 11 + vae2llm(2) + llm2vae(2) + time embedder(4)
    if (!graph_arena_init(&n->arena, YUE2_NAR_GRAPH_NODES)) {
        gf_close(&gf);
        return false;
    }

    wctx_init(&n->wctx, 9 + n->cfg.n_layers * 11);

    for (int l = 0; l < n->cfg.n_layers; l++) {
        nar_load_layer(&n->wctx, gf, &n->layers[l], "model.layers." + std::to_string(l), l);
    }
    n->final_norm = gf_load_tensor_f32(&n->wctx, gf, "model.norm.weight");
    n->vae2llm_w  = gf_load_tensor(&n->wctx, gf, "vae2llm.weight");
    n->vae2llm_b  = gf_load_tensor_f32(&n->wctx, gf, "vae2llm.bias");
    n->llm2vae_w  = gf_load_tensor(&n->wctx, gf, "llm2vae.weight");
    n->llm2vae_b  = gf_load_tensor_f32(&n->wctx, gf, "llm2vae.bias");
    n->time_w0    = gf_load_tensor(&n->wctx, gf, "time_embedder.mlp.0.weight");
    n->time_b0    = gf_load_tensor_f32(&n->wctx, gf, "time_embedder.mlp.0.bias");
    n->time_w1    = gf_load_tensor(&n->wctx, gf, "time_embedder.mlp.2.weight");
    n->time_b1    = gf_load_tensor_f32(&n->wctx, gf, "time_embedder.mlp.2.bias");

    if (!adapter_merge(&n->wctx, gf, n->backend, ADAPTER_NAR, adapters)) {
        gf_close(&gf);
        return false;
    }
    if (!wctx_alloc(&n->wctx, n->backend)) {
        fprintf(stderr, "[NAR] FATAL: failed to allocate weights\n");
        gf_close(&gf);
        return false;
    }
    gf_close(&gf);
    fprintf(stderr, "[NAR] Loaded: %d layers, latent_dim=%d, timestep_shift=%.3f\n", n->cfg.n_layers, n->latent_dim,
            n->timestep_shift);
    return true;
}

// Sigmoid of the raw timestep, then the release shift curve
static float nar_shift_t(const Yue2NAR * n, float raw_t) {
    float s   = n->timestep_shift;
    float sig = 1.0f / (1.0f + expf(-raw_t));
    return s * sig / (1.0f + (s - 1.0f) * sig);
}

// Sinusoidal timestep features, cosine half first
static void nar_time_features(float t, float * out) {
    int half = YUE2_TIME_EMBED_DIM / 2;
    for (int i = 0; i < half; i++) {
        float freq    = expf(-logf(10000.0f) * (float) i / (float) half);
        out[i]        = cosf(t * freq);
        out[half + i] = sinf(t * freq);
    }
}

// Non-learnable sinusoidal frame embedding, interleaved sin/cos over H
static void nar_pos_features(int N, int H, float * out) {
    for (int p = 0; p < N; p++) {
        for (int i = 0; i * 2 < H; i++) {
            float div              = expf((float) (2 * i) * (-logf(10000.0f) / (float) H));
            out[p * H + 2 * i]     = sinf((float) p * div);
            out[p * H + 2 * i + 1] = cosf((float) p * div);
        }
    }
}

// Raw timestep of the reference schedule: the logit of t, saturated
static float nar_logit_clamped(float t) {
    if (t >= 1.0f) {
        return 20.0f;
    }
    if (t <= 0.0f) {
        return -20.0f;
    }
    float v = logf(t / (1.0f - t));
    return v > 20.0f ? 20.0f : (v < -20.0f ? -20.0f : v);
}

static struct ggml_tensor * nar_linear_bias(struct ggml_context * ctx,
                                            struct ggml_tensor *  w,
                                            struct ggml_tensor *  b,
                                            struct ggml_tensor *  x) {
    return ggml_add(ctx, ggml_mul_mat(ctx, w, x), b);
}

// Local addition: masked zero key rows after the latent block, so the key count
// is a multiple of 256. CUDA flash attention takes its grouped-query path (both
// query heads of a KV head on one K/V tile) only then; otherwise every query
// head reads K and V again. The mask hides the extra rows. Measured: on an RTX
// 2070 the same bytes, attention per layer 55 -> 29 ms; on an RTX 5090 a step
// 690 -> 443 ms on a 242 s song, and not the same bytes (that path adds up in
// another order): spectrum similarity 0.99998 to before. Which backends pad and
// to what: nar_kv_pad_of().
static int nar_kv_pad(int ar_len, int N, int multiple) {
    int kv = ar_len + N;
    return (kv + multiple - 1) / multiple * multiple - kv;
}

// The attention of --no-fa-nar (HERESY 2450) in blocks of rows: its scores are [keys, rows, heads], so scored at once they grow with the
// square of the song (11.6 GB at 100 s of the 4.6B, 13.3 at 134 s), and the nightly probe could sing only songs up to 115 s with it, where
// ggml Vulkan's flash attention takes 2.4 times as long. A row's scores, softmax and sum read no other row, so the blocks are the same
// sums; the scores of one block are let go before the next. Not always the same bytes: ggml Vulkan adds up a long product in parts whose
// number hangs on the rows (ggml_vk_guess_split_k). A song whose scores fit in YUE2_NAR_ATTN_BYTES is scored at once, byte for byte as
// before. The mask is all zero here, whatever its rows
static struct ggml_tensor * nar_attn_rows(struct ggml_context * ctx,
                                          struct ggml_tensor *  q,     // [D, N, Nh, M] contiguous
                                          struct ggml_tensor *  k,     // [D, keys, Nkv, M] f16
                                          struct ggml_tensor *  v,
                                          struct ggml_tensor *  mask,  // [keys, >= N] f16, all zero
                                          float                 scale,
                                          int                   rows) {
    const int64_t        N   = q->ne[1];
    struct ggml_tensor * vt  = ggml_cont(ctx, ggml_transpose(ctx, v));
    struct ggml_tensor * all = NULL;
    for (int64_t at = 0; at < N; at += rows) {
        const int64_t        n      = N - at < rows ? N - at : rows;
        struct ggml_tensor * part   = ggml_view_4d(ctx, q, q->ne[0], n, q->ne[2], q->ne[3], q->nb[1], q->nb[2], q->nb[3], (size_t) at * q->nb[1]);
        struct ggml_tensor * scores = ggml_soft_max_ext(ctx, ggml_mul_mat(ctx, k, part), mask, scale, 0.0f);
        struct ggml_tensor * out    = ggml_cont(ctx, ggml_permute(ctx, ggml_mul_mat(ctx, vt, scores), 0, 2, 1, 3));  // [D, Nh, n, M]
        all                         = all ? ggml_concat(ctx, all, out, 2) : out;
    }
    return all;
}

// NAR attention: fresh Q/K/V for the latent block of every variation,
// concatenated with the AR prefix window of the cache, which every variation
// reads. The graph only reads the cache, so there is no write to order against
// the read and the hazard cannot exist.
static struct ggml_tensor * nar_build_attn(struct ggml_context * ctx,
                                           const Qwen3LMConfig & c,
                                           Qwen3Layer *          ly,
                                           struct ggml_tensor *  x,          // [H, N, M]
                                           struct ggml_tensor *  positions,  // [N]
                                           struct ggml_tensor *  mask,       // [ar_len + N + kv_pad, pad(N)] f16
                                           struct ggml_tensor *  cache_k,    // [D, max_seq, Nkv] f16
                                           struct ggml_tensor *  cache_v,
                                           int                   ar_len,
                                           int                   N,
                                           int                   M,
                                           int                   kv_pad,  // Local addition: nar_kv_pad() or 0
                                           bool                  use_flash_attn,
                                           bool                  clamp_fp16,
                                           const LoraRtSet *     lora_rt = nullptr,  // HERESY 1447
                                           int                   layer   = -1,
                                           size_t                attn_bytes = 0) {
    int D   = c.head_dim;
    int Nh  = c.n_heads;
    int Nkv = c.n_kv_heads;

    struct ggml_tensor *q, *k, *v;
    int                 q_dim  = Nh * D;
    int                 kv_dim = Nkv * D;
    // After ServeurpersoCom/yue2.cpp 7df78e9 (MIT): the heads of the fused projection read in place, the norms and the cast
    // write fresh tensors; the runtime LoRA and the sub-Ampere clamp keep the contiguous copies, byte for byte
    // never in place with the clamp while our ggml is at 210138933: its SYCL CLAMP walks flat memory whatever the view
    const bool in_place = ly->qkv && !clamp_fp16 && !lora_rt_active(lora_rt);
    if (in_place) {
        struct ggml_tensor * qkv = qwen3_linear(ctx, ly->qkv, x);
        size_t               es  = ggml_element_size(qkv);
        q                        = ggml_view_4d(ctx, qkv, D, Nh, N, M, D * es, qkv->nb[1], qkv->nb[2], 0);
        k = ggml_view_4d(ctx, qkv, D, Nkv, N, M, D * es, qkv->nb[1], qkv->nb[2], (size_t) q_dim * es);
        v = ggml_view_4d(ctx, qkv, D, Nkv, N, M, D * es, qkv->nb[1], qkv->nb[2], (size_t) (q_dim + kv_dim) * es);
    } else if (ly->qkv) {
        struct ggml_tensor * qkv = qwen3_linear(ctx, ly->qkv, x);
        q                        = ggml_cont(ctx, ggml_view_3d(ctx, qkv, q_dim, N, M, qkv->nb[1], qkv->nb[2], 0));
        k = ggml_cont(ctx, ggml_view_3d(ctx, qkv, kv_dim, N, M, qkv->nb[1], qkv->nb[2], (size_t) q_dim * qkv->nb[0]));
        v = ggml_cont(
            ctx, ggml_view_3d(ctx, qkv, kv_dim, N, M, qkv->nb[1], qkv->nb[2], (size_t) (q_dim + kv_dim) * qkv->nb[0]));
    } else {
        q = qwen3_linear(ctx, ly->q_proj, x);
        k = qwen3_linear(ctx, ly->k_proj, x);
        v = qwen3_linear(ctx, ly->v_proj, x);
    }
    if (lora_rt_active(lora_rt)) {  // HERESY 1447
        q = lora_rt_apply(ctx, lora_rt, layer, LRT_Q, x, q);
        k = lora_rt_apply(ctx, lora_rt, layer, LRT_K, x, k);
        v = lora_rt_apply(ctx, lora_rt, layer, LRT_V, x, v);
    }

    if (!in_place) {
        q = ggml_reshape_4d(ctx, q, D, Nh, N, M);
        k = ggml_reshape_4d(ctx, k, D, Nkv, N, M);
        v = ggml_reshape_4d(ctx, v, D, Nkv, N, M);
    }

    q = ggml_rms_norm(ctx, q, c.rms_norm_eps);
    q = ggml_mul(ctx, q, qwen3_f32(ctx, ly->q_norm));
    k = ggml_rms_norm(ctx, k, c.rms_norm_eps);
    k = ggml_mul(ctx, k, qwen3_f32(ctx, ly->k_norm));

    q = ggml_rope_ext(ctx, q, positions, NULL, D, 2, 0, c.rope_theta, 1.0f, 0.0f, 1.0f, 0.0f, 0.0f);
    k = ggml_rope_ext(ctx, k, positions, NULL, D, 2, 0, c.rope_theta, 1.0f, 0.0f, 1.0f, 0.0f, 0.0f);

    // in place: flash attention reads the permuted Q as it is, the f32 path multiplies it so it needs it contiguous
    q = ggml_permute(ctx, q, 0, 2, 1, 3);  // [D, N, Nh, M]
    if (!in_place || !use_flash_attn) {
        q = ggml_cont(ctx, q);
    }
    k = ggml_permute(ctx, k, 0, 2, 1, 3);  // [D, N, Nkv, M]
    v = ggml_permute(ctx, v, 0, 2, 1, 3);
    // in place without the CUDA padding: the F16 cast below is the copy into the [D, N, Nkv, M] layout
    if (!in_place || kv_pad > 0) {
        k = ggml_cont(ctx, k);
        v = ggml_cont(ctx, v);
    }

    // Local addition: the masked zero rows of nar_kv_pad() after the block's own keys
    if (kv_pad > 0) {
        k = ggml_pad(ctx, k, 0, kv_pad, 0, 0);  // [D, N + kv_pad, Nkv, M]
        v = ggml_pad(ctx, v, 0, kv_pad, 0, 0);
    }

    // Clamp V before the F16 cast: the clamp kernels walk contiguous memory
    if (clamp_fp16) {
        v = ggml_clamp(ctx, v, -65504.0f, 65504.0f);
    }
    k = ggml_cast(ctx, k, GGML_TYPE_F16);
    v = ggml_cast(ctx, v, GGML_TYPE_F16);

    // AR prefix rows of the cache as f16, repeated per variation. HERESY 2633 (after timoncool/yue2.cpp 6ee292c, MIT): a Q8_0 cache is read
    // back through f32, the concat below taking one type; an F16 cache takes the old path, byte for byte
    struct ggml_tensor * k_ar = ggml_view_3d(ctx, cache_k, D, ar_len, Nkv, cache_k->nb[1], cache_k->nb[2], 0);
    struct ggml_tensor * v_ar = ggml_view_3d(ctx, cache_v, D, ar_len, Nkv, cache_v->nb[1], cache_v->nb[2], 0);
    if (cache_k->type == GGML_TYPE_F16) {
        k_ar = ggml_cont(ctx, k_ar);
        v_ar = ggml_cont(ctx, v_ar);
    } else {
        k_ar = ggml_cast(ctx, ggml_cast(ctx, k_ar, GGML_TYPE_F32), GGML_TYPE_F16);
        v_ar = ggml_cast(ctx, ggml_cast(ctx, v_ar, GGML_TYPE_F32), GGML_TYPE_F16);
    }
    if (M > 1) {
        struct ggml_tensor * shape = ggml_new_tensor_4d(ctx, GGML_TYPE_F16, D, ar_len, Nkv, M);
        k_ar                       = ggml_repeat(ctx, k_ar, shape);
        v_ar                       = ggml_repeat(ctx, v_ar, shape);
    }

    struct ggml_tensor * k_full = ggml_concat(ctx, k_ar, k, 1);
    struct ggml_tensor * v_full = ggml_concat(ctx, v_ar, v, 1);

    float                scale = 1.0f / sqrtf((float) D);
    const int64_t        row_b     = k_full->ne[1] * Nh * M * (int64_t) sizeof(float);   // the scores of one row of the block
    const int            attn_rows = attn_bytes ? (int) std::max<int64_t>(64, (int64_t) attn_bytes / row_b / 64 * 64) : 0;
    struct ggml_tensor * attn  = use_flash_attn ? ggml_flash_attn_ext(ctx, q, k_full, v_full, mask, scale, 0.0f, 0.0f) :
                                 attn_rows > 0 && N > attn_rows ? nar_attn_rows(ctx, q, k_full, v_full, mask, scale, attn_rows) :
                                                  qwen3_attn_f32(ctx, q, k_full, v_full, mask, scale);
    if (use_flash_attn) {
        ggml_prec_set_acc(attn, GGML_PREC_F32);
    }

    attn = ggml_reshape_3d(ctx, attn, Nh * D, N, M);
    return lora_rt_apply(ctx, lora_rt, layer, LRT_O, attn, qwen3_linear(ctx, ly->o_proj, attn));
}

// Build the velocity graph of M variations of a T_lat frame block over the
// AR prefix of KV set kv_set. The frame inputs hold for a shape (T_lat,
// ar_len), the graph itself is rebuilt at every evaluation.
// HERESY 1169: why the sound half stopped, in words for the job (pipeline_generate puts it in last_error)
inline std::string g_nar_error;

// HERESY 1169: out of memory. A failed allocation left the scheduler half-reserved and the next request asserted in it,
// killing the engine with the job: a new scheduler, the inputs built anew at the next evaluation, and the reason with the
// card's own numbers
static void nar_out_of_memory(Yue2NAR * n, int T_lat, int M) {
    size_t             free_b = 0, total_b = 0;
    ggml_backend_dev_t dev    = ggml_backend_get_device(n->backend);
    if (dev) {
        ggml_backend_dev_memory(dev, &free_b, &total_b);
    }
    char msg[480];
    snprintf(msg, sizeof msg,
             "Out of GPU memory for the sound: %.1f of %.1f GB free when %d variation%s of %d s needed more. A smaller copy of "
             "the model (Q8_0) or fewer probes at once leaves it room.",
             free_b / 1073741824.0, total_b / 1073741824.0, M, M == 1 ? "" : "s", T_lat / 25);
    g_nar_error = msg;
    fprintf(stderr, "[NAR] %s\n", msg);
    ggml_backend_sched_free(n->sched);
    BackendPair bp = { n->backend, n->cpu_backend, n->use_flash_attn };
    n->sched       = backend_sched_new(bp, YUE2_NAR_GRAPH_NODES);
    n->graph_T     = -1;
}

static bool nar_build_graph(Yue2NAR * n, const Qw3lmKvCache * kv, int T_lat, int M, int ar_len, int kv_set) {
    bool                  new_shape = (n->graph_T != T_lat || n->graph_ar != ar_len);
    bool                  new_key   = new_shape || n->graph_M != M || n->graph_set != kv_set;
    const Qwen3LMConfig & c         = n->cfg;
    int                   H         = c.hidden_size;
    int                   N         = T_lat + 2;
    const int             kv_pad    = n->pad_kv > 0 && n->use_flash_attn ? nar_kv_pad(ar_len, N, n->pad_kv) : 0;  // Local addition

    if (ar_len < 1 || ar_len + N > kv->cfg.max_seq_len) {
        fprintf(stderr, "[NAR] FATAL: prefix %d plus latent block %d exceeds the context %d\n", ar_len, N,
                kv->cfg.max_seq_len);
        return false;
    }
    // HERESY 3121: the sound half reads rows [0, ar_len) of the set and writes none (its latent block's keys are its own, joined in the
    // graph): a set that does not hold them is refused, never read past its rows
    if (!kv->buf || kv_set < 0 || kv_set >= kv->n_sets || ar_len > kv->rows) {
        fprintf(stderr, "[NAR] FATAL: prefix %d of set %d, the cache holds %d sets of %d rows\n", ar_len, kv_set, kv->n_sets, kv->rows);
        return false;
    }
    // Rewinding the arena rebuilds every node at the address it already had,
    // so the backend graph cache resolves to the same executable at every
    // evaluation of the ODE instead of thrashing on fresh allocations.
    ggml_backend_sched_reset(n->sched);
    struct ggml_context * ctx = graph_arena_begin(&n->arena);
    struct ggml_cgraph *  gf  = ggml_new_graph_custom(ctx, YUE2_NAR_GRAPH_NODES, false);

    n->in_x = ggml_new_tensor_3d(ctx, GGML_TYPE_F32, n->latent_dim, N, M);
    ggml_set_name(n->in_x, "nar_x");
    ggml_set_input(n->in_x);
    n->in_time = ggml_new_tensor_1d(ctx, GGML_TYPE_F32, YUE2_TIME_EMBED_DIM);
    ggml_set_name(n->in_time, "nar_time");
    ggml_set_input(n->in_time);
    // Frame embedding and index tensors hold for the whole ODE: they live in
    // their own buffer, so the graph allocation of each evaluation leaves them
    // in place and they are uploaded once per shape.
    if (new_shape) {
        if (n->input_ctx) {
            ggml_backend_buffer_free(n->input_buf);
            ggml_free(n->input_ctx);
        }
        struct ggml_init_params ip = { ggml_tensor_overhead() * 8, NULL, true };
        n->input_ctx               = ggml_init(ip);
        n->in_pos_emb              = ggml_new_tensor_2d(n->input_ctx, GGML_TYPE_F32, H, N);
        n->in_pos                  = ggml_new_tensor_1d(n->input_ctx, GGML_TYPE_I32, N);
        int mask_rows              = (N + YUE2_NAR_MASK_PAD - 1) / YUE2_NAR_MASK_PAD * YUE2_NAR_MASK_PAD;
        n->in_mask                 = ggml_new_tensor_2d(n->input_ctx, GGML_TYPE_F16, ar_len + N + kv_pad, mask_rows);
        ggml_set_name(n->in_pos_emb, "nar_pos_emb");
        ggml_set_input(n->in_pos_emb);
        ggml_set_name(n->in_pos, "nar_positions");
        ggml_set_input(n->in_pos);
        ggml_set_name(n->in_mask, "nar_mask");
        ggml_set_input(n->in_mask);

        n->input_buf = ggml_backend_alloc_ctx_tensors(n->input_ctx, n->backend);
        if (!n->input_buf) {
            fprintf(stderr, "[NAR] FATAL: failed to allocate input buffer\n");
            return false;
        }
    }

    // Latent projection, shared timestep embedding, frame embedding, the last
    // two broadcast over the variations
    struct ggml_tensor * hidden = nar_linear_bias(ctx, n->vae2llm_w, n->vae2llm_b, n->in_x);
    struct ggml_tensor * temb   = nar_linear_bias(ctx, n->time_w0, n->time_b0, n->in_time);
    temb                        = nar_linear_bias(ctx, n->time_w1, n->time_b1, ggml_silu(ctx, temb));
    ggml_set_name(temb, "temb_t");
    ggml_set_output(temb);
    hidden = ggml_add(ctx, hidden, temb);
    hidden = ggml_add(ctx, hidden, n->in_pos_emb);
    ggml_set_name(hidden, "hidden_after_input");
    ggml_set_output(hidden);

    const int probes[] = YUE2_NAR_PROBE_LAYERS;
    for (int l = 0; l < c.n_layers; l++) {
        Qwen3Layer *         ly   = &n->layers[l];
        struct ggml_tensor * norm = qwen3_rms_norm(ctx, hidden, ly->input_layernorm, c.rms_norm_eps);
        struct ggml_tensor * attn = nar_build_attn(ctx, c, ly, norm, n->in_pos, n->in_mask, kv->k[kv_set][l],
                                                   kv->v[kv_set][l], ar_len, N, M, kv_pad, n->use_flash_attn, n->clamp_fp16,
                                                   n->lora_rt, l, n->attn_bytes);
        if (l == 0) {
            ggml_set_name(attn, "layer0_sa_output");
            ggml_set_output(attn);
        }
        hidden = ggml_add(ctx, hidden, attn);
        if (n->clamp_fp16) {
            hidden = ggml_clamp(ctx, hidden, -65504.0f, 65504.0f);
        }
        norm   = qwen3_rms_norm(ctx, hidden, ly->post_attn_layernorm, c.rms_norm_eps);
        hidden = ggml_add(ctx, hidden, lora_rt_touches_mlp(n->lora_rt, l) ? lora_rt_build_mlp(ctx, ly, norm, n->lora_rt, l) :
                                                                              qwen3_build_mlp(ctx, ly, norm, N * M));
        if (n->clamp_fp16) {
            hidden = ggml_clamp(ctx, hidden, -65504.0f, 65504.0f);
        }
        for (int probe : probes) {
            if (l == probe) {
                char name[64];
                snprintf(name, sizeof(name), "hidden_after_layer%d", l);
                ggml_set_name(hidden, name);
                ggml_set_output(hidden);
            }
        }
    }

    hidden = qwen3_rms_norm(ctx, hidden, n->final_norm, c.rms_norm_eps);

    // Velocity head, then drop the LATENT_START and LATENT_END columns of
    // every variation
    struct ggml_tensor * pred = nar_linear_bias(ctx, n->llm2vae_w, n->llm2vae_b, hidden);
    n->out_v = ggml_cont(ctx, ggml_view_3d(ctx, pred, n->latent_dim, T_lat, M, pred->nb[1], pred->nb[2], pred->nb[1]));
    ggml_set_name(n->out_v, "nar_velocity");
    ggml_set_output(n->out_v);
    ggml_build_forward_expand(gf, n->out_v);

    n->graph     = gf;
    n->graph_T   = T_lat;
    n->graph_M   = M;
    n->graph_ar  = ar_len;
    n->graph_set = kv_set;

    if (new_shape) {
        n->scratch_pos_emb.resize((size_t) H * N);
        nar_pos_features(N, H, n->scratch_pos_emb.data());
        ggml_backend_tensor_set(n->in_pos_emb, n->scratch_pos_emb.data(), 0, n->scratch_pos_emb.size() * sizeof(float));

        n->scratch_pos.resize(N);
        for (int i = 0; i < N; i++) {
            n->scratch_pos[i] = ar_len + i;
        }
        ggml_backend_tensor_set(n->in_pos, n->scratch_pos.data(), 0, n->scratch_pos.size() * sizeof(int32_t));

        // Every NAR query sees every key, so the additive mask is uniformly zero,
        // except on the padding keys of nar_kv_pad(), which no query sees (local addition)
        const int64_t            keys = n->in_mask->ne[0];
        std::vector<ggml_fp16_t> mask((size_t) ggml_nelements(n->in_mask), ggml_fp32_to_fp16(0.0f));
        for (int64_t row = 0; kv_pad > 0 && row < n->in_mask->ne[1]; row++) {
            for (int64_t key = ar_len + N; key < keys; key++) {
                mask[(size_t) (row * keys + key)] = ggml_fp32_to_fp16(-INFINITY);
            }
        }
        ggml_backend_tensor_set(n->in_mask, mask.data(), 0, mask.size() * sizeof(ggml_fp16_t));
    }
    if (new_key) {
        fprintf(stderr, "[NAR] Graph: %d nodes, T_lat=%d, variations=%d, prefix=%d, set=%d, key pad %d\n",
                ggml_graph_n_nodes(gf), T_lat, M, ar_len, kv_set, kv_pad);
    }
    return true;
}

// One velocity evaluation of M variations: x_t [M, T_lat, latent_dim] time
// major per variation, raw timestep shared. ar_len is the AR prefix length
// resident in set kv_set of the cache. Writes v in the layout of x_t.
static bool nar_velocity(Yue2NAR *            n,
                         const Qw3lmKvCache * kv,
                         const float *        x_t,
                         int                  T_lat,
                         int                  M,
                         int                  ar_len,
                         int                  kv_set,
                         float                raw_t,
                         float *              v_out) {
    if (!nar_build_graph(n, kv, T_lat, M, ar_len, kv_set)) {
        return false;
    }

    // Every evaluation allocates the graph before uploading and computing:
    // the topology is identical so the allocation is stable and the backend
    // graph cache stays hot.
    ggml_backend_sched_reset(n->sched);
    if (!ggml_backend_sched_alloc_graph(n->sched, n->graph)) {
        fprintf(stderr, "[NAR] FATAL: graph alloc failed for T_lat=%d\n", T_lat);
        nar_out_of_memory(n, T_lat, M);
        return false;
    }

    // LATENT_START and LATENT_END are zero rows around every variation
    int    N     = T_lat + 2;
    size_t block = (size_t) n->latent_dim * T_lat;
    n->scratch_x.assign((size_t) n->latent_dim * N * M, 0.0f);
    for (int m = 0; m < M; m++) {
        memcpy(n->scratch_x.data() + (size_t) n->latent_dim * N * m + n->latent_dim, x_t + block * m,
               block * sizeof(float));
    }
    ggml_backend_tensor_set(n->in_x, n->scratch_x.data(), 0, n->scratch_x.size() * sizeof(float));

    float feats[YUE2_TIME_EMBED_DIM];
    nar_time_features(nar_shift_t(n, raw_t), feats);
    ggml_backend_tensor_set(n->in_time, feats, 0, sizeof(feats));

    // HERESY 2626 (after timoncool/yue2.cpp 915fac4 and a34b0e4, MIT): a failed compute stops the song instead of leaving zeros; a
    // velocity that is not finite is evaluated again (one evaluation can come out NaN where the next is clean), three times at most
    for (int attempt = 1;; attempt++) {
        const enum ggml_status status = ggml_backend_sched_graph_compute(n->sched, n->graph);
        if (status != GGML_STATUS_SUCCESS) {
            fprintf(stderr, "[NAR] FATAL: graph compute failed (status %d) for T_lat=%d\n", (int) status, T_lat);
            return false;
        }
        ggml_backend_tensor_get(n->out_v, v_out, 0, block * M * sizeof(float));
        const size_t count = block * (size_t) M;
        size_t       bad   = 0;
        for (size_t i = 0; i < count; i++) {
            bad += !std::isfinite(v_out[i]);
        }
        if (!bad) {
            return true;
        }
        fprintf(stderr, "[NAR] the velocity at t=%.4f is not finite (%zu of %zu values), attempt %d of 3\n", raw_t, bad, count, attempt);
        if (attempt >= 3) {
            fprintf(stderr, "[NAR] FATAL: the velocity at t=%.4f stayed not finite three times\n", raw_t);
            return false;
        }
    }
}

// Reads each named probe of the last computed graph and dumps its first
// variation time-major [N, ne0], the layout of the torch reference probes
static void nar_dump_named(const Yue2NAR * n, const DebugDumper * dbg) {
    const int                probes[] = YUE2_NAR_PROBE_LAYERS;
    const char *             fixed[]  = { "temb_t", "hidden_after_input", "layer0_sa_output" };
    std::vector<std::string> names(fixed, fixed + 3);
    for (int probe : probes) {
        names.push_back("hidden_after_layer" + std::to_string(probe));
    }
    for (const std::string & name : names) {
        struct ggml_tensor * t  = ggml_graph_get_tensor(n->graph, name.c_str());
        int64_t              n0 = t->ne[0];
        int64_t              n1 = t->ne[1];
        std::vector<float>   buf((size_t) n0 * n1);
        ggml_backend_tensor_get(t, buf.data(), 0, (size_t) n0 * n1 * sizeof(float));
        if (n1 <= 1) {
            debug_dump_1d(dbg, name.c_str(), buf.data(), (int) n0);
        } else {
            debug_dump_2d(dbg, name.c_str(), buf.data(), (int) n1, (int) n0);
        }
    }
}

// Flow matching solvers, t walking from 1 down to 0.
// state [M, T_lat, latent_dim] holds the noise of every variation on entry
// and the latents on exit. The dumper, when enabled, records the first
// variation: the noise, the probes of the first evaluation, both velocities
// and the state of every step, and the latents.
//
// HERESY 1004: four solvers on the same uniform grid dt = 1/steps.
//
//   midpoint   v1 at t, v2 at t - dt/2 from a half Euler step, x -= v2·dt
//              the release; 2 network calls a step, second order
//   euler      x -= v1·dt;  1 call, first order
//   heun       v2 at t - dt from a full Euler step, x -= (v1 + v2)/2 · dt
//              2 calls, second order. On the LAST step t - dt is 0, where the
//              network was never trained (training draws t strictly inside
//              0..1); there it takes a plain Euler step, as EDM does at σ = 0.
//   multistep  Adams-Bashforth 2: x -= (1.5·v_n − 0.5·v_{n−1}) · dt
//              1 call, second order, reusing the previous velocity: the idea
//              behind DPM++ 2M. The first step has no history and is Euler.
//
// The chunks of a song each solve their own ODE from t = 1, so the history of
// the multistep solver lives inside one call and never crosses a chunk.
static bool nar_solve(Yue2NAR *            n,
                      const Qw3lmKvCache * kv,
                      float *              state,
                      int                  T_lat,
                      int                  M,
                      int                  ar_len,
                      int                  kv_set,
                      int                  steps,
                      const DebugDumper *  dbg,
                      bool (*cancelled)(void *) = nullptr,
                      void * cancel_data        = nullptr,
                      const std::string & solver = "multistep") {   // HERESY 2670
    size_t             count = (size_t) n->latent_dim * T_lat * M;
    std::vector<float> first(count), mid(count), second(count);
    float              dt = 1.0f / (float) steps;
    char               name[64];
    const bool         euler = solver == "euler", heun = solver == "heun", multi = solver == "multistep";

    debug_dump_2d(dbg, "noise", state, T_lat, n->latent_dim);
    Timer solve_timer;
    int   calls = 0;
    for (int step = 0; step < steps; step++) {
        Timer step_timer;
        if (cancelled && cancelled(cancel_data)) {
            fprintf(stderr, "[NAR] Cancelled at step %d\n", step);
            return false;
        }
        float t = 1.0f - (float) step * dt;
        if (!nar_velocity(n, kv, state, T_lat, M, ar_len, kv_set, nar_logit_clamped(t), first.data())) {
            return false;
        }
        calls++;
        if (dbg->enabled && step == 0) {
            nar_dump_named(n, dbg);
        }
        const bool last = step == steps - 1;
        if (euler || (heun && last) || (multi && step == 0)) {
            for (size_t i = 0; i < count; i++) {
                state[i] -= first[i] * dt;
            }
            if (multi) {
                second = first;  // the history for the next step
            }
        } else if (multi) {
            // second holds v_{n-1}
            for (size_t i = 0; i < count; i++) {
                float v   = 1.5f * first[i] - 0.5f * second[i];
                second[i] = first[i];
                state[i] -= v * dt;
            }
        } else if (heun) {
            for (size_t i = 0; i < count; i++) {
                mid[i] = state[i] - first[i] * dt;
            }
            if (!nar_velocity(n, kv, mid.data(), T_lat, M, ar_len, kv_set, nar_logit_clamped(t - dt), second.data())) {
                return false;
            }
            calls++;
            for (size_t i = 0; i < count; i++) {
                state[i] -= 0.5f * (first[i] + second[i]) * dt;
            }
        } else {
            for (size_t i = 0; i < count; i++) {
                mid[i] = state[i] - first[i] * (dt * 0.5f);
            }
            if (!nar_velocity(n, kv, mid.data(), T_lat, M, ar_len, kv_set, nar_logit_clamped(t - dt * 0.5f),
                              second.data())) {
                return false;
            }
            calls++;
            for (size_t i = 0; i < count; i++) {
                state[i] -= second[i] * dt;
            }
        }
        snprintf(name, sizeof(name), "nar_step%d_first", step);
        debug_dump_2d(dbg, name, first.data(), T_lat, n->latent_dim);
        snprintf(name, sizeof(name), "nar_step%d_second", step);
        debug_dump_2d(dbg, name, second.data(), T_lat, n->latent_dim);
        snprintf(name, sizeof(name), "nar_step%d_xt", step);
        debug_dump_2d(dbg, name, state, T_lat, n->latent_dim);
        fprintf(stderr, "[NAR] Step %d/%d, %.0f ms\n", step + 1, steps, step_timer.ms());
    }
    debug_dump_2d(dbg, "nar_x0", state, T_lat, n->latent_dim);

    fprintf(stderr, "[NAR] Solved: T_lat=%d, %d variations, %d steps (%s, %d network calls), %.0f ms (%.1f ms/step)\n",
            T_lat, M, steps, solver.c_str(), calls, solve_timer.ms(), solve_timer.ms() / steps);
    return true;
}

static void nar_free(Yue2NAR * n) {
    if (n->arena.ctx) {
        ggml_backend_sched_reset(n->sched);
        graph_arena_free(&n->arena);
    }
    if (n->input_ctx) {
        ggml_backend_buffer_free(n->input_buf);
        ggml_free(n->input_ctx);
    }
    if (n->sched) {
        ggml_backend_sched_free(n->sched);
    }
    wctx_free(&n->wctx);
    backend_release(n->backend, n->cpu_backend);
    *n = {};
}
