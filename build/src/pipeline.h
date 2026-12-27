#pragma once
#include <cmath>
// pipeline.h: YuE2 generation pipeline
//
// Turns one request into tracks: a symbolic plan, a semantic token stream,
// the acoustic flow matching solved from the AR prefix cache, and the VAE
// decode to 48 kHz stereo, for every song of the batch and every noise
// variation of a song.
//
// The modules come from a ModelStore: the AR half for the two token stages,
// the NAR half and the VAE for the synthesis, required per stage and
// released after it, so the store can keep one half in VRAM at a time. The
// KV cache belongs to the pipeline: the NAR reads the cache the AR decode
// left complete, end token included, so a generated song that fits one
// chunk never prefills, and the cache outlives both halves. It lives for
// one generate under the strict policy, so the GPU is empty between
// requests, and stays under --keep-loaded. The adapters of a request merge
// into the halves at load, a half under another adapter list being another
// module of the store.

#include "audio-resample.h"
#include "generate.h"
#include "model-store.h"
#include "nar.h"
#include "nar-ladder.h"   // HERESY 2851
#include "request.h"
#include "score-guard.h"
#include "score-instrumental.h"
#include "sliders.h"
#include "timer.h"
#include "torch-cpu-rng.h"
#include "vae-enc.h"
#include "vae.h"

#include <climits>   // HERESY 2509: INT_MAX
#include <cstdlib>
#include <regex>
#include <cstring>
#include <cctype>   // HERESY 1743
#include <optional>
#include <string>
#include <vector>

#define YUE2_SAMPLE_RATE 48000
#define YUE2_FRAME_RATE  25
#define YUE2_LATENT_DIM  64
#define YUE2_HOP         1920

// VRAM and compatibility knobs. The store policy decides which half stays
// resident; max_seq and max_batch size the cache, which the pipeline owns
// and never evicts.
struct Yue2PipelineParams {
    int  max_seq    = 0;              // 0 = model context, the whole 24576
    int  max_batch  = 1;              // song batch limit, one KV set per song, two under guidance
    bool no_fa      = false;          // disable flash attention
    bool no_fa_lm   = false;          // HERESY 1008: flash attention off in the music half (AR) only
    bool kv_q8      = false;          // HERESY 2633 (after timoncool/yue2.cpp 6ee292c, MIT): the music cache in Q8_0, about half the F16 one
    bool no_fa_nar  = false;          // HERESY 2450: flash attention off in the sound half (NAR) only: ggml Vulkan's on an Intel Arc is 2.4x slower there
    bool clamp_fp16 = false;          // clamp hidden states on sub-Ampere CUDA
    bool fp16_matmul = false;         // Local addition: batched BF16 matmuls on FP16 tensor cores (qwen3-enc.h)
    int  vae_core   = 512;            // VAE tile core frames
    int  vae_halo   = 16;             // VAE tile halo frames

    const char * dump_dir     = nullptr;  // probe dumps of the first track for the cossim harness
    const char * adapters_dir = nullptr;  // the adapters requests can stack, none without it
};

// HERESY 3121: what the fit check of the music stage's cache did in a run (pipeline_kv_fit), for the log, the job and the take
struct Yue2KvFit {
    bool        unloaded    = false;   // the idle models left the card first (the take the same)
    bool        q8          = false;   // the cache in Q8_0 for this run (2633b's path; the Engine's F16 again after it)
    bool        two_streams = false;   // the lyrics sung at the guidance: two streams where three were asked
    std::string said;                  // the words for the job and the take when the take changed, empty otherwise
};

struct Yue2Pipeline {
    ModelStore *       store = nullptr;   // borrowed, owned by the tool
    std::string        model_path;        // the backbone GGUF, both halves and the tokenizer
    std::string        vae_path;
    bool               vae_has_encoder = false;   // HERESY 2484: vae_path carries the encoder (Standard does, VAE-RS does not)
    std::string        vae_encoder_missing;       // and if not, the first tensor missing
    std::string        transcriber_path;  // the SheetSage2 GGUF, empty without one
    std::string        transcriber_refined_path;  // HERESY 2328: SheetSage2-Refined's overlay, empty without one
    std::string        transcriber_small_path;    // HERESY 2625: SheetSage2 with MERT in Q8_0, the lighter choice (F32 the default)
    std::string        tokenizer_path;    // upstream: the audio tokenizer GGUF, empty without one
    Yue2PipelineParams params;
    std::vector<AdapterEntry> adapters;   // upstream: the adapter directory, scanned at configure

    // Local additions: named decoders (the first is the default; vae_path is
    // its path) and the slider catalog, id -> GGUF path
    std::vector<std::pair<std::string, std::string>> vaes;
    std::vector<std::pair<std::string, std::string>> slider_files;
    // Local additions: the LoRA folder (a request names files by their path under
    // it), the set merged for the run in progress, and why the last run failed
    std::string              lora_dir;
    std::shared_ptr<LoraSet> loras;
    // HERESY 1447: the run's LoRAs that run with the graph (a wave or a budget): their source, opened at strength 1 and
    // bound to the model; each half's choices; the budgets; each half's set as built on the model it was built for
    std::shared_ptr<LoraSet>  lora_rt_src;
    std::vector<LoraRtChoice> lora_rt_choices[2];
    std::vector<LoraRtGroup>  lora_rt_groups[2];
    LoraRtSet                 lora_rt[2];
    std::string              last_error;
    std::string              broken_score;  // HERESY 1087: the score a run was stopped for, shown to the user
    std::vector<Yue2PlanTry> broken_tries;  // HERESY 3108: its plans, each broken, when it was planned again (empty: refused at once)
    DebugDumper        dumper;

    // The cache, bound at configure to its config with the context override
    // and to the shared backend, held for the process lifetime
    Qw3lmKvCache kv;
    BackendPair  kv_backend;
    bool         configured = false;
    Yue2KvFit    kv_fit;   // HERESY 3121: the run's, cleared at its start
};

struct Yue2Song {
    std::string        score;      // ABC of the plan, empty in off mode
    std::vector<int>   tokens;     // semantic stream, codec values
    std::vector<float> latents;    // acoustic latents, [T_lat, 64] time major
    std::vector<float> audio;      // planar stereo, [2, T_audio]
    int                T_audio;    // samples per channel
    int                T_lat;      // semantic frames
    bool               truncated;  // a stage hit its budget before its end token
    std::string        score_warning;  // HERESY 2433: sung by its score as written with this to say (no key line; 3502: cut short), "" when whole
    bool                     planned_here = false;   // HERESY 3108: its score planned in this run (not supplied)
    std::vector<Yue2PlanTry> plan_retried;           // HERESY 3108: its broken plans, planned again (empty: the first came whole)
    int64_t                  plan_seed    = -1;      // HERESY 3108: the seed of the plan it sang, when not its own
    // HERESY 3499: an instrumental whose vocal line went over to the instrument before it was sung (score above is the score as sung): how many
    // notes went, and the words the model read in place of the request's (0: nothing moved, the request's own)
    int                vocal_moved = 0;
    std::string        sung_style, sung_lyrics, sung_cot;
    double             window_held = 0.0;   // HERESY 2509: the seconds one window of the sound half held the song to (0: it ended by itself)
    // HERESY 2830: the music's floor lowered to its plan's end (seconds: the floor asked, the one it ran under, the plan's end; 0: not lowered)
    double             floor_lowered_from = 0.0, floor_lowered_to = 0.0, floor_plan = 0.0;
    double             plan_seconds       = 0.0;   // HERESY 2830: its score's length at the score's own tempo (0: no score, or no tempo written)
    // HERESY 2831: the floor at a cap the request did not set, so the song was never let end (seconds of the floor and of the cap; 0: not)
    double             floor_bound = 0.0, floor_bound_cap = 0.0;
    std::string        floor_bound_by;   // "window" (one window of the sound half, 2509) or "context" (the model's context beside the prompt)
    // HERESY 1399: the take's medcard, stage by stage (seconds of the whole batch's stage; tokens of this song)
    int    score_tokens    = 0;      // the plan written here (0: supplied, or no score)
    double score_seconds   = 0.0;
    int    music_tokens    = 0;      // semantic frames written in this run
    int    music_kept      = 0;      // frames kept from an earlier take and gone on from
    bool   music_replayed  = false;  // the frames supplied (a retake of the same music)
    double music_seconds   = 0.0;
    float  guidance        = 0.0f;   // the music's guidance as applied
    float  lyrics_guidance = 0.0f;   // the lyrics' own (HERESY 1397)
    double sound_seconds   = 0.0;    // the acoustic stage
    double vae_seconds     = 0.0;    // this track's decoding
    std::string kv_fit;              // HERESY 3121: what the music cache's fit check changed in the take (empty: nothing)
    std::string kv_fit_cache;        // and the cache's type the music ran with then
    int         kv_fit_streams = 0;  // and the streams it ran
};

// HERESY 3499: a take's own request says what the model read: sung again, or its codes given another sound, it gets the same prompt
static void pipeline_sung_words(Yue2Request * replay, const Yue2Song & song) {
    if (song.vocal_moved > 0) {
        replay->style  = song.sung_style;
        replay->lyrics = song.sung_lyrics;
        replay->cot    = song.sung_cot;
    }
}

// HERESY 2830, 2831: what the music's floor did in a run, for the log, the take's meta and the job's status
struct Yue2FloorSaid {
    int    floor        = 0;                                    // the floor the music ran under (frames, after 2830)
    double lowered_from = 0.0, lowered_to = 0.0, plan = 0.0;    // 2830: seconds of the floor asked, the one it ran under, the plan's end
};

static std::string pipeline_clock(double s) {   // m:ss.s, as the page says lengths
    char buf[32];
    int  m = (int) (s / 60.0);
    snprintf(buf, sizeof buf, "%d:%04.1f", m, s - 60.0 * m);
    return buf;
}

// HERESY 2830: the music's floor never past the plan's end (score-guard.h, yue2_floor_for_plan): the shortest plan of the batch whose tempo
// is written sets it (a floor lowered for one song is never past another's end), a plan of unknown length is said and leaves it as asked.
// plans: the batch's score lengths, or nullptr when the music follows no score (Direct, a replay)
static int pipeline_floor_for_plans(int floor, const std::vector<Yue2ScoreLength> * plans, Yue2FloorSaid * said) {
    said->floor = floor;
    if (!plans) {
        return floor;
    }
    const Yue2ScoreLength * shortest = nullptr;
    int                     unknown  = 0;
    for (const Yue2ScoreLength & l : *plans) {
        if (l.seconds < 0.0) {
            unknown++;
        } else if (!shortest || l.seconds < shortest->seconds) {
            shortest = &l;
        }
    }
    if (unknown > 0 && floor > YUE2_FLOOR_FUSE) {
        fprintf(stderr, "[AR] Floor %d (%s) not checked against %d of the %zu plans: %s no tempo (free tempo), so where %s is not known\n", floor,
                pipeline_clock(floor / (double) YUE2_FRAME_RATE).c_str(), unknown, plans->size(), unknown > 1 ? "they write" : "it writes",
                unknown > 1 ? "they end" : "it ends");
    }
    int to = yue2_floor_for_plan(floor, shortest ? shortest->seconds : -1.0, YUE2_FRAME_RATE);
    if (to < floor) {
        fprintf(stderr, "[AR] Floor %d (%s) lowered to %d (%s): the plan ends at %s (%d bars at %.0f a minute), and past its end the music has "
                        "no plan to follow\n", floor, pipeline_clock(floor / (double) YUE2_FRAME_RATE).c_str(), to,
                pipeline_clock(to / (double) YUE2_FRAME_RATE).c_str(), pipeline_clock(shortest->seconds).c_str(), shortest->bars, shortest->bpm);
        said->lowered_from = floor / (double) YUE2_FRAME_RATE;
        said->lowered_to   = to / (double) YUE2_FRAME_RATE;
        said->plan         = shortest->seconds;
        said->floor        = to;
    }
    return to;
}

// Parses the CSV interchange of a semantic stream
static bool pipeline_parse_tokens(const std::string & csv, std::vector<int> * out) {
    out->clear();
    const char * p = csv.c_str();
    while (*p) {
        while (*p == ',' || *p == ' ' || *p == '\n' || *p == '\r' || *p == '\t') {
            p++;
        }
        if (!*p) {
            break;
        }
        char * end   = nullptr;
        long   value = strtol(p, &end, 10);
        if (end == p || value < 0 || value >= YUE2_CODEC_SIZE) {
            fprintf(stderr, "[Pipeline] FATAL: semantic token outside [0, %d)\n", YUE2_CODEC_SIZE);
            g_qw3lm_error = "a music token is outside [0, " + std::to_string(YUE2_CODEC_SIZE) + ")";   // HERESY 3474: LmErrorScope hands it to the job
            return false;
        }
        out->push_back((int) value);
        p = end;
    }
    return !out->empty();
}

// Writes the CSV interchange of a semantic stream
static std::string pipeline_format_tokens(const std::vector<int> & tokens) {
    std::string csv;
    for (size_t i = 0; i < tokens.size(); i++) {
        csv += (i ? "," : "") + std::to_string(tokens[i]);
    }
    return csv;
}

// Record the paths and the knobs, load the tokenizer, read the backbone
// config the cache is sized from. No GPU module loads here, the first
// generate requires them and allocates the cache.
// HERESY 2633: does the KV backend itself run a Q8_0 cache on the shapes the engine builds? Flash attention over a batched [D, S, Nkv, 2]
// Q8_0 cache, one query row (decode) and 64 (prefill), and a Q8_0 prefix view read back as f32 (the sound half). Nothing is allocated:
// supports_op reads the types and the shapes. A backend that would hand any of them to the processor keeps the cache F16.
static const char * pipeline_kv_q8_refusal(ggml_backend_t be, const Qwen3LMConfig & c) {
    const int               D = c.head_dim, Nkv = c.n_kv_heads > 0 ? c.n_kv_heads : 1, Nh = c.n_heads > 0 ? c.n_heads : Nkv, S = 512;
    struct ggml_init_params gp = { 24 * ggml_tensor_overhead() + 1024, NULL, true };
    struct ggml_context *   cx = ggml_init(gp);
    const char *            why = nullptr;
    struct ggml_tensor *    k  = ggml_new_tensor_4d(cx, GGML_TYPE_Q8_0, D, S, Nkv, 2);
    struct ggml_tensor *    v  = ggml_new_tensor_4d(cx, GGML_TYPE_Q8_0, D, S, Nkv, 2);
    for (int rows : { 1, 64 }) {
        struct ggml_tensor * q  = ggml_new_tensor_4d(cx, GGML_TYPE_F32, D, rows, Nh, 2);
        struct ggml_tensor * m  = ggml_new_tensor_4d(cx, GGML_TYPE_F16, S, rows, 1, 2);
        struct ggml_tensor * fa = ggml_flash_attn_ext(cx, q, k, v, m, 1.0f / sqrtf((float) D), 0.0f, 0.0f);
        ggml_prec_set_acc(fa, GGML_PREC_F32);
        if (!ggml_backend_supports_op(be, fa)) {
            why = rows == 1 ? "its flash attention does not read a Q8_0 cache (decode)" : "its flash attention does not read a Q8_0 cache (prefill)";
        }
    }
    struct ggml_tensor * view = ggml_view_3d(cx, k, D, 48, Nkv, k->nb[1], k->nb[2], 0);
    if (!why && !ggml_backend_supports_op(be, ggml_cast(cx, view, GGML_TYPE_F32))) {
        why = "it does not read a Q8_0 prefix back as f32 (the sound half)";
    }
    ggml_free(cx);
    return why;
}

// HERESY 2633b: the cache's type, asked at boot (--kv-q8) or by the Engine (settings.json "kv_q8"). The cache must be free (none allocated):
// the next run allocates it in this type. Q8_0 only where every reader takes it; otherwise F16, and the log says why.
// HERESY 3121: why this engine keeps the cache F16 whatever is asked (nullptr: Q8_0 runs here), 2633b's words, for the switch and for the
// fit check of a run alike
static const char * pipeline_kv_q8_why(const Yue2Pipeline * p) {
    const Qwen3LMConfig & cfg = p->kv.cfg;
    if (!p->kv_backend.has_gpu) {
        return "the cache is on the processor";
    }
    if (p->params.no_fa || p->params.no_fa_lm) {
        return "flash attention is off in the music half";
    }
    if (cfg.head_dim % (int) ggml_blck_size(GGML_TYPE_Q8_0) != 0) {
        return "the head size is not whole Q8_0 blocks";
    }
    return pipeline_kv_q8_refusal(p->kv_backend.backend, cfg);
}

static void pipeline_kv_q8_set(Yue2Pipeline * p, bool want) {
    p->kv.type = GGML_TYPE_F16;
    if (!want) {
        return;
    }
    const char * why = pipeline_kv_q8_why(p);   // HERESY 3121: the same tests, in one place
    if (why) {
        fprintf(stderr, "[Pipeline] --kv-q8 asked, the music cache stays F16: %s\n", why);
    } else {
        p->kv.type = GGML_TYPE_Q8_0;
        fprintf(stderr, "[Pipeline] the music cache in Q8_0 (--kv-q8), about half the F16 one\n");
    }
}

// HERESY 3121: the free and total memory of the card the music cache is on; false when it is not judged (the cache on the processor, or a
// device that tells no memory: CUDA's failed query says 0 of 0). In the kitchen's build only (-DYUE2_KV_TEST, never the Studio's, as
// YUE2_VAE_TEST), YUE2_KV_TEST_FREE_MB=<n> makes it a card of n MiB holding the store's models and the cache, on the processor too: the
// fit check's ladder on a machine with no card (heresy/MISC/claude-arc/day-2026-11-29/kvfit)
static bool pipeline_kv_card_memory(Yue2Pipeline * p, size_t * free_b, size_t * total_b) {
    *free_b  = 0;
    *total_b = 0;
#ifdef YUE2_KV_TEST
    const char * forced = getenv("YUE2_KV_TEST_FREE_MB");
    if (forced && *forced) {
        const size_t mb = (size_t) atoll(forced) << 20, held = store_vram_bytes(p->store) + qw3lm_kv_held(&p->kv);
        *total_b        = mb;
        *free_b         = mb > held ? mb - held : 0;
        return true;
    }
#endif
    if (!p->kv_backend.has_gpu) {
        return false;
    }
    ggml_backend_dev_t dev = ggml_backend_get_device(p->kv_backend.backend);
    if (!dev) {
        return false;
    }
    ggml_backend_dev_memory(dev, free_b, total_b);
    return *total_b > 0;
}

// HERESY 3121: what the music stage's sets need beside them on the card: the desktop's share (VAE_CARD_HEADROOM) and 1 GB for the stage's
// own buffers (the prefill and the decode graphs), as the decoder keeps room before it decodes
static constexpr size_t YUE2_KV_FIT_ROOM = VAE_CARD_HEADROOM + ((size_t) 1 << 30);

// HERESY 3121 (the defaults of 3112 sing every song on three streams: three sets of the whole context, 10.9 GB in F16 beside the 4.6B on
// the Arc's 16 GB, spilled 5 GB into the computer's memory, stalled and left the decoder no room): before the music stage allocates its
// sets, whether they fit the card beside what it holds, with YUE2_KV_FIT_ROOM left. Where they do not: the idle models leave the card
// first (the take the same, the sound half loads its model again); then the cache in Q8_0 for this run where this engine reads it
// (2633b: about half, a different take of the same seeds); then the lyrics at the guidance, two streams where three were asked (split
// false: the caller sings them so). Each step said in the log, and a changed take in p->kv_fit.said for the job and the take's meta. A
// cache that already holds the sets, a card that tells no memory and a cache on the processor are not judged: the run goes as before.
static void pipeline_kv_fit(Yue2Pipeline * p, const std::vector<std::vector<int>> & prefixes, const std::vector<std::vector<int>> & negatives,
                            const std::vector<std::vector<int>> * lyricless, float guidance, int max_tokens, bool * split) {
    const int B       = (int) prefixes.size();
    const int context = p->kv.cfg.max_seq_len;
    bool      three   = split && *split && lyricless && (int) lyricless->size() == B;
    auto      sets_of = [&]() { return three ? 3 * B : (guidance != 1.0f && (int) negatives.size() == B) ? 2 * B : B; };
    auto      rows_of = [&]() {
        size_t longest = 0;
        for (int i = 0; i < B; i++) {
            longest = std::max(longest, prefixes[i].size());
            if (sets_of() > B) {
                longest = std::max(longest, negatives[i].size());
            }
            if (three) {
                longest = std::max(longest, (*lyricless)[i].size());
            }
        }
        return qw3lm_kv_rows_for(&p->kv, yue2_stage_rows(longest, max_tokens, context));
    };
    auto want = [&]() { return qw3lm_kv_bytes(&p->kv, sets_of(), rows_of(), p->kv.type); };
    if (B < 1 || (p->kv.buf && sets_of() <= p->kv.n_sets && rows_of() <= p->kv.rows)) {
        return;   // held already: qw3lm_kv_reserve keeps it, nothing is allocated
    }
    size_t free_b = 0, total_b = 0;
    if (!pipeline_kv_card_memory(p, &free_b, &total_b)) {
        return;
    }
    // the cache held now goes before the new one is allocated (qw3lm_kv_alloc frees it first)
    auto room = [&]() { return free_b + qw3lm_kv_held(&p->kv); };
    auto fits = [&]() { return want() + YUE2_KV_FIT_ROOM <= room(); };
    auto gb = [](size_t bytes) { return (double) bytes / 1073741824.0; };
    if (fits()) {
        return;
    }
    const size_t first_want = want();
    const int    first_sets = sets_of(), first_rows = rows_of();
    fprintf(stderr, "[LM-KV] The music's cache, %d sets of %d rows (%.2f GB, %s), with %.2f GB for the stage and the desktop, does not fit the "
                    "%.2f GB the card has for it (%.2f of %.2f GB free, %.2f GB in the cache now)\n", first_sets, first_rows,
            gb(first_want), ggml_type_name(p->kv.type), gb(YUE2_KV_FIT_ROOM), gb(room()), gb(free_b), gb(total_b),
            gb(qw3lm_kv_held(&p->kv)));
    const size_t freed = store_unload_idle(p->store);
    if (freed > 0) {
        p->kv_fit.unloaded = true;
        pipeline_kv_card_memory(p, &free_b, &total_b);
        fprintf(stderr, "[LM-KV] The idle models left the card (%.2f GB; the take the same, the sound half loads its model again): %.2f GB for "
                        "the cache now\n", gb(freed), gb(room()));
        if (fits()) {
            return;
        }
    }
    if (p->kv.type == GGML_TYPE_F16) {
        const char * why = pipeline_kv_q8_why(p);
        if (why) {
            fprintf(stderr, "[LM-KV] Q8_0 is not for this cache here: %s\n", why);
        } else {
            qw3lm_kv_free(&p->kv);
            p->kv.type   = GGML_TYPE_Q8_0;
            p->kv_fit.q8 = true;
            pipeline_kv_card_memory(p, &free_b, &total_b);
            fprintf(stderr, "[LM-KV] The music's cache in Q8_0 for this run (2633b), %.2f GB: a different take of the same seeds; F16 again after it\n",
                    gb(want()));
        }
    }
    if (!fits() && three) {
        three                 = false;
        *split                = false;
        p->kv_fit.two_streams = true;
        fprintf(stderr, "[LM-KV] The lyrics sung at the guidance %.2f, two streams where three were asked: %d sets of %d rows, %.2f GB\n",
                (double) guidance, sets_of(), rows_of(), gb(want()));
    }
    const bool over = !fits();
    if (over) {
        fprintf(stderr, "[LM-KV] WARNING: still %.2f GB over: the music stage runs so, and the card may spill into the computer's memory\n",
                gb(want() + YUE2_KV_FIT_ROOM - room()));
    }
    if (p->kv_fit.q8 || p->kv_fit.two_streams || over) {
        std::string did;
        if (p->kv_fit.q8) {
            did = "this take's music ran with the cache in 8 bits (Q8_0)";
        }
        if (p->kv_fit.two_streams) {
            did += std::string(did.empty() ? "" : ", and ") + "the lyrics were sung at the guidance (two streams, not three)";
        }
        if (over) {
            did += std::string(did.empty() ? "" : "; ") + "the music stage still ran over it and may have spilled into the computer's memory";
        }
        char msg[600];
        snprintf(msg, sizeof msg,
                 "The music's cache (%d set%s, %.1f GB in F16) did not fit the card beside the model (%.1f GB of the card's %.1f GB left for "
                 "it): %s. A shorter Max tokens, the Music cache in 8 bits (Engine → Compute) or a smaller copy of the model leaves it room.",
                 first_sets, first_sets == 1 ? "" : "s", gb(qw3lm_kv_bytes(&p->kv, first_sets, first_rows, GGML_TYPE_F16)), gb(room()),
                 gb(total_b), did.c_str());
        p->kv_fit.said = msg;
    }
}

// HERESY 3528: --fp16-matmul by itself on an AMD card that has matrix units but none for BF16 (an RX 7000 with Mesa older than 26.1, or an engine
// built by a shader compiler that does not know BF16), with the AMD switch on (HERESY 3540, yue2_amd_new). There ggml runs the batched BF16
// products on the ordinary cores in FP32; cast to FP16 they go to the matrix units. A card without matrix units is left alone (nobody measured
// it), as are other makers' cards, CUDA (the launcher knows its compute version) and SYCL. YUE2CPP_FP16_MATMUL, the launchers' own switch: 0
// never, 1 always, on any Vulkan card
static bool pipeline_vulkan_wants_fp16(ggml_backend_t backend) {
    const uint32_t t = backend_vulkan_traits(backend);
    if (!(t & VK_TRAIT_HERE)) {
        return false;
    }
    const char * e = getenv("YUE2CPP_FP16_MATMUL");
    if (e && (strcmp(e, "0") == 0 || strcmp(e, "1") == 0)) {
        return *e == '1';
    }
    return yue2_amd_new(backend) && (t & VK_TRAIT_MATRIX) && !(t & VK_TRAIT_MATRIX_BF16);
}

// HERESY 3528: whether the sums of FP16 products stay in FP32 on Vulkan: with the AMD switch on (3540), else ggml's own FP16 sums as 2.2.2 had them.
// YUE2_FP16_SUM16 says it by hand: 0 FP32 sums, 1 FP16 sums
static bool pipeline_vulkan_fp16_sum32(ggml_backend_t backend) {
    if (!(backend_vulkan_traits(backend) & VK_TRAIT_HERE)) {
        return false;
    }
    const char * e = getenv("YUE2_FP16_SUM16");
    if (e && (strcmp(e, "0") == 0 || strcmp(e, "1") == 0)) {
        return *e == '0';
    }
    return yue2_amd_new(backend);
}

static bool pipeline_configure(Yue2Pipeline *             p,
                               const char *               model_path,
                               const char *               vae_path,
                               const Yue2PipelineParams & params) {
    p->model_path = model_path;
    p->vae_path   = vae_path;
    p->params     = params;
    if (yue2_env_on("YUE2_NO_FA_LM")) {   // HERESY 3287, a diagnostic for the RTX 50 series: yue-synth's --no-fa-lm for yue-server too
        p->params.no_fa_lm = true;
        fprintf(stderr, "[Pipeline] YUE2_NO_FA_LM: flash attention disabled in the music half (AR) only\n");
    }
    p->vae_has_encoder = vae_gguf_has_encoder(vae_path, &p->vae_encoder_missing);   // HERESY 2484
    if (!p->vae_has_encoder) {
        fprintf(stderr, "[Pipeline] WARNING: %s carries no VAE encoder (%s): every encode (POST /vae with audio) will be refused; "
                        "start with the Standard VAE too (--vae standard=<YuE2 VAE GGUF>)\n", vae_path, p->vae_encoder_missing.c_str());
    }
    debug_init(&p->dumper, params.dump_dir);
    if (params.no_fa) {
        fprintf(stderr, "[Pipeline] Flash attention disabled\n");
    }
    if (params.no_fa_lm) {   // HERESY 1008
        fprintf(stderr, "[Pipeline] Flash attention disabled in the music half (AR) only\n");
    }
    if (params.no_fa_nar) {   // HERESY 2450
        fprintf(stderr, "[Pipeline] Flash attention disabled in the sound half (NAR) only\n");
    }
    if (params.clamp_fp16) {
        fprintf(stderr, "[Pipeline] FP16 clamp enabled\n");
    }
    g_qwen3_fp16_matmul = params.fp16_matmul;  // Local addition
    if (params.fp16_matmul) {
        fprintf(stderr, "[Pipeline] FP16 matmul enabled (batched BF16 matmuls on the FP16 tensor cores)\n");
    }
    if (!store_bpe(p->store, model_path)) {
        return false;
    }
    if (params.adapters_dir) {
        p->adapters = adapter_scan(params.adapters_dir);
    }

    Qwen3LMConfig cfg;
    if (!qw3lm_read_config(model_path, &cfg)) {
        return false;
    }
    if (params.max_seq > 0) {
        cfg.max_seq_len = params.max_seq;
    }
    p->kv_backend = backend_init("KV");
    g_qwen3_fp16_sum32 = pipeline_vulkan_fp16_sum32(p->kv_backend.backend);           // HERESY 3528
    if (!params.fp16_matmul && pipeline_vulkan_wants_fp16(p->kv_backend.backend)) {   // HERESY 3528
        g_qwen3_fp16_matmul = true;
        const bool asked    = getenv("YUE2CPP_FP16_MATMUL") && strcmp(getenv("YUE2CPP_FP16_MATMUL"), "1") == 0;
        fprintf(stderr, "[Pipeline] FP16 matmul enabled on %s: %s, BF16 weights are multiplied as FP16 (YUE2CPP_FP16_MATMUL=0 leaves them BF16)\n",
                ggml_backend_name(p->kv_backend.backend), asked ? "YUE2CPP_FP16_MATMUL=1" : "AMD's new paths are on and its matrix units do not take BF16 with this engine");
    }
    qw3lm_kv_init(&p->kv, cfg, p->kv_backend.backend);
    pipeline_kv_q8_set(p, params.kv_q8);   // HERESY 2633
    p->configured = true;
    return true;
}

static void pipeline_free(Yue2Pipeline * p) {
    if (!p->configured) {
        return;
    }
    qw3lm_kv_free(&p->kv);
    backend_release(p->kv_backend.backend, p->kv_backend.cpu_backend);
    p->configured = false;
}

// HERESY 3474 (after ServeurpersoCom/yue2.cpp 343c292, MIT): a refusal the request causes, printed under its tag and kept in last_error for the job
static bool pipeline_refuse(Yue2Pipeline * p, const char * tag, const std::string & why) {
    fprintf(stderr, "%s FATAL: %s\n", tag, why.c_str());
    p->last_error = why;
    return false;
}

// The adapters of a request resolved to their files, split by the half each
// changes. A zero strength leaves the halves as they are.
static bool pipeline_adapters(Yue2Pipeline *            p,
                              const Yue2Request &       r,
                              std::vector<AdapterUse> * ar,
                              std::vector<AdapterUse> * nar) {
    for (const Yue2Adapter & a : r.adapters) {
        const AdapterEntry * e = adapter_find(p->adapters, a.name);
        if (!e) {
            return pipeline_refuse(p, "[Pipeline]", "adapter " + a.name + " not found");
        }
        if (a.scale == 0.0f) {
            continue;
        }
        if (e->halves & ADAPTER_AR) {
            ar->push_back({ e->path, a.scale });
        }
        if (e->halves & ADAPTER_NAR) {
            nar->push_back({ e->path, a.scale });
        }
    }
    return true;
}

// Require helpers: one place builds the store key of each module from the
// configured paths, and applies the runtime knobs after every require
// (idempotent on cache hits). The NAR bakes them into its graph at build
// time, the LM reads them at every forward.
// HERESY 1447: the run's set of a half on the model just required: kept when built for this very model (its weights the
// same), built anew otherwise; false with the reason in last_error
static bool pipeline_lora_rt(Yue2Pipeline * p, int half, const void * model, ggml_backend_t backend, int n_layers,
                             const void * weights) {
    LoraRtSet & set = p->lora_rt[half];
    if (p->lora_rt_choices[half].empty() || !p->lora_rt_src) {
        return true;
    }
    if (set.allocated && set.owner == model && set.owner_buf == weights) {
        return true;
    }
    std::string error;
    if (!lora_rt_load(&set, backend, p->lora_rt_src.get(), p->lora_rt_choices[half], p->lora_rt_groups[half], half, n_layers, model,
                      half == 1 ? p->kv.cfg.max_seq_len : 0, &error)) {
        fprintf(stderr, "[LoRA] FATAL: %s\n", error.c_str());
        p->last_error = "LoRA: " + error;
        return false;
    }
    set.owner_buf = weights;
    return true;
}

static Qwen3LM * require_lm(Yue2Pipeline * p, const std::vector<AdapterUse> & adapters) {
    ModelKey k = { MODEL_LM, p->model_path, adapters };   // upstream's adapters in the key too (1603)
    if (p->loras && !p->loras->sig[0].empty()) {   // Local addition: the music half's LoRAs
        k.lora_sig = p->loras->sig[0];
        k.lora     = p->loras;
    }
    Qwen3LM * m = store_require_lm(p->store, k);
    if (!m && !g_gf_lora_error.empty()) {
        p->last_error = "LoRA: " + g_gf_lora_error;
    }
    if (m) {
        m->use_flash_attn = m->use_flash_attn && !p->params.no_fa && !p->params.no_fa_lm;
        m->clamp_fp16     = p->params.clamp_fp16;
        // HERESY 1447: the run's LoRAs that run with the graph, or none (a set of a run before is never left on it)
        if (!pipeline_lora_rt(p, 0, m, m->backend, m->cfg.n_layers, m->wctx.buffer)) {
            qw3lm_set_lora_rt(m, nullptr);
            return nullptr;
        }
        qw3lm_set_lora_rt(m, p->lora_rt_choices[0].empty() ? nullptr : &p->lora_rt[0]);
    }
    return m;
}

static Yue2NAR * require_nar(Yue2Pipeline * p, const std::vector<AdapterUse> & adapters) {
    ModelKey k = { MODEL_NAR, p->model_path, adapters };   // upstream's adapters in the key too (1603)
    if (p->loras && !p->loras->sig[1].empty()) {   // Local addition: the sound half's LoRAs
        k.lora_sig = p->loras->sig[1];
        k.lora     = p->loras;
    }
    Yue2NAR * m = store_require_nar(p->store, k);
    if (!m && !g_gf_lora_error.empty()) {
        p->last_error = "LoRA: " + g_gf_lora_error;
    }
    if (m) {
        m->use_flash_attn = m->use_flash_attn && !p->params.no_fa && !p->params.no_fa_nar;   // HERESY 2450
        m->clamp_fp16     = p->params.clamp_fp16;
        // HERESY 1447: as the music half's (the graph is built at every evaluation and reads it then)
        if (!pipeline_lora_rt(p, 1, m, m->backend, m->cfg.n_layers, m->wctx.buffer)) {
            m->lora_rt = nullptr;
            return nullptr;
        }
        m->lora_rt = p->lora_rt_choices[1].empty() ? nullptr : &p->lora_rt[1];
    }
    return m;
}

static VAEGGML * require_vae(Yue2Pipeline * p, const std::string & path) {
    ModelKey k = { MODEL_VAE, path.empty() ? p->vae_path : path };
    return store_require_vae(p->store, k);
}

// Local addition: the decoder path of a request, "" meaning the default
static bool pipeline_vae_path(const Yue2Pipeline * p, const std::string & name, std::string * path) {
    if (name.empty()) {                     // HERESY 2306: the default decoder is the first one named (vae_path is the encoder's file)
        *path = p->vaes.empty() ? p->vae_path : p->vaes[0].second;
        return true;
    }
    for (const auto & v : p->vaes) {
        if (v.first == name) {
            *path = v.second;
            return true;
        }
    }
    return false;
}

// Local addition: open the run's LoRAs and check every target against the model's
// shapes before anything loads; false with the reason
static bool pipeline_open_loras(Yue2Pipeline * p, const std::vector<Yue2LoraChoice> & choices,
                                const std::vector<Yue2LoraGroup> & groups, std::string * error) {
    if (p->lora_dir.empty()) {
        *error = "this server was started without a LoRA folder (--loras)";
        return false;
    }
    std::vector<std::tuple<std::string, double, double>> list, rt;   // 1447: rt, the graph's, at strength 1
    std::vector<LoraRtChoice>                            rt_choices[2];
    std::vector<std::pair<size_t, std::pair<bool, bool>>> skips;   // 1447: a merged file's A and B left to the graph
    for (const Yue2LoraChoice & c : choices) {
        if (c.id.empty() || c.id[0] == '/' || c.id.find("..") != std::string::npos) {
            *error = "bad LoRA id '" + c.id + "'";
            return false;
        }
        std::string path = p->lora_dir + "/" + c.id;
        if (!std::filesystem::is_regular_file(path)) {
            *error = "no LoRA file '" + c.id + "'";
            return false;
        }
        if (!(c.ar >= 0.0f && c.ar <= 2.0f && c.nar >= 0.0f && c.nar <= 2.0f)) {
            *error = "LoRA strengths go from 0 to 2";
            return false;
        }
        // HERESY 1447: a wave or a budget takes the adapter off the merge, in each half it reaches with A and B only
        const bool graph = !c.curve.empty() || (c.group >= 0 && c.group < (int) groups.size());
        float      merge[2] = { c.ar, c.nar };
        if (graph) {
            LoraFile lf;
            if (!lora_plan(path, &lf)) {
                *error = c.id + ": " + lf.error;
                return false;
            }
            bool full[2] = { false, false }, low[2] = { false, false };
            for (const LoraGroup & g : lf.groups) {
                full[g.half] |= g.kind != LoraGroup::LORA;
                low[g.half] |= g.kind == LoraGroup::LORA;
            }
            float on_graph[2] = { 0.0f, 0.0f };
            bool  skip[2]     = { false, false };
            for (int h = 0; h < 2; h++) {
                const float s = h ? c.nar : c.ar;
                if (s == 0.0f || !low[h]) {
                    if (s != 0.0f) {
                        fprintf(stderr, "[LoRA] %s has no A and B in the %s half: merged there at %.2f, its wave and budget not applied\n",
                                c.id.c_str(), h ? "sound" : "music", (double) s);
                    }
                    continue;
                }
                on_graph[h] = s;
                if (full[h]) {  // its full deltas merged at their flat strength, its A and B on the wave
                    skip[h] = true;
                    fprintf(stderr, "[LoRA] %s: its full deltas in the %s half merged at %.2f, its A and B on the wave\n",
                            c.id.c_str(), h ? "sound" : "music", (double) s);
                } else {
                    merge[h] = 0.0f;
                }
            }
            rt.emplace_back(path, 1.0, 1.0);
            for (int h = 0; h < 2; h++) {
                LoraRtChoice rc;
                rc.path     = path;
                rc.id       = c.id;
                rc.strength = on_graph[h];
                rc.curve    = c.curve;
                rc.group    = c.group;
                rt_choices[h].push_back(rc);
            }
            skips.push_back({ list.size(), { skip[0], skip[1] } });
        }
        list.emplace_back(path, merge[0], merge[1]);
    }
    auto set = std::make_shared<LoraSet>();
    if (!lora_set_open(list, set.get(), error)) {
        return false;
    }
    if (!skips.empty()) {  // HERESY 1447: those files' A and B out of the merge, and their store keys say so
        set->lora_skip.assign(set->files.size(), { false, false });
        for (const auto & sk : skips) {
            set->lora_skip[sk.first] = sk.second;
            for (int h = 0; h < 2; h++) {
                if (h ? sk.second.second : sk.second.first) {
                    set->sig[h] += "~full-deltas-only:" + std::get<0>(list[sk.first]) + ";";
                }
            }
        }
    }
    GGUFModel gf;
    if (!gf_load(&gf, p->model_path.c_str())) {
        *error = "cannot read the model to check the LoRAs";
        return false;
    }
    bool ok = lora_bind(set.get(), gf_lora_rows, (void *) &gf, error);
    std::shared_ptr<LoraSet> rt_set;
    if (ok && !rt.empty()) {  // HERESY 1447: the graph's, at strength 1, checked against the model as the merge's are
        rt_set = std::make_shared<LoraSet>();
        ok     = lora_set_open(rt, rt_set.get(), error) && lora_bind(rt_set.get(), gf_lora_rows, (void *) &gf, error);
    }
    gf_close(&gf);
    if (ok) {
        p->loras = set;
        if (rt_set) {
            p->lora_rt_src = rt_set;
            for (int h = 0; h < 2; h++) {
                bool any = false;
                for (const LoraRtChoice & rc : rt_choices[h]) {
                    any |= rc.strength != 0.0f;
                }
                p->lora_rt_choices[h] = any ? rt_choices[h] : std::vector<LoraRtChoice>{};
            }
            for (int h = 0; h < 2; h++) {   // each half its own cap
                p->lora_rt_groups[h].clear();
                for (const Yue2LoraGroup & g : groups) {
                    LoraRtGroup G;
                    G.cap  = h ? g.cap_nar : g.cap;
                    G.mode = g.mode;
                    p->lora_rt_groups[h].push_back(G);
                }
            }
        }
    }
    return ok;
}

// Local addition: the GGUF path of a slider id, "" when unknown
static std::string pipeline_slider_path(const Yue2Pipeline * p, const std::string & id) {
    for (const auto & s : p->slider_files) {
        if (s.first == id) {
            return s.second;
        }
    }
    return "";
}

static VAEGGML * require_vae(Yue2Pipeline * p) {
    ModelKey k = { MODEL_VAE, p->vae_path, {} };
    return store_require_vae(p->store, k);
}

static VAEEncoder * require_vae_enc(Yue2Pipeline * p) {
    ModelKey k = { MODEL_VAE_ENC, p->vae_path, {} };
    return store_require_vae_enc(p->store, k);
}

// Latents [T_lat, 64] time major to 48 kHz planar stereo [2, T_audio]
static bool pipeline_decode(Yue2Pipeline *       p,
                            VAEGGML *            vae,
                            const float *        latents,
                            int                  T_lat,
                            std::vector<float> * audio,
                            int *                T_audio,
                            bool (*cancelled)(void *),
                            void * cancel_data) {
    int max_T_audio = T_lat * YUE2_HOP;
    audio->assign((size_t) 2 * max_T_audio, 0.0f);
    *T_audio = vae_ggml_decode_tiled(vae, latents, T_lat, audio->data(), max_T_audio, p->params.vae_core,
                                     p->params.vae_halo, cancelled, cancel_data);
    if (*T_audio < 0) {
        return false;
    }
    audio->resize((size_t) 2 * *T_audio);
    return true;
}

// HERESY 2484: why this engine cannot encode, in one line for the page and the log
static std::string pipeline_no_encoder_reason(const Yue2Pipeline * p) {
    return "this engine has no VAE encoder: " + p->vae_path + " is a decoder-only VAE (" + p->vae_encoder_missing +
           "); start it with the Standard VAE too (--vae standard=<YuE2 VAE GGUF>), the encoder is always Standard's";
}

// A recording to its latents: planar stereo at any rate, each channel
// resampled to 48 kHz, through the VAE encoder; [T_lat, 64] time major.
// HERESY 2484: refused with the reason in *error (when given) if the VAE file carries no encoder
static bool pipeline_encode(Yue2Pipeline *       p,
                            const float *        planar,
                            int                  T,
                            int                  sr,
                            std::vector<float> * latents,
                            int *                T_lat,
                            std::string *        error = nullptr) {
    if (!p->vae_has_encoder) {
        std::string why = pipeline_no_encoder_reason(p);
        fprintf(stderr, "[Pipeline] Encode refused: %s\n", why.c_str());
        if (error) {
            *error = why;
        }
        return false;
    }
    int                T_audio = T;
    std::vector<float> channels[2];
    for (int c = 0; c < 2; c++) {
        if (sr == YUE2_SAMPLE_RATE) {
            channels[c].assign(planar + (size_t) c * T, planar + (size_t) (c + 1) * T);
            continue;
        }
        float * rs = audio_resample(planar + (size_t) c * T, T, sr, YUE2_SAMPLE_RATE, 1, &T_audio);
        if (!rs) {
            return false;
        }
        channels[c].assign(rs, rs + T_audio);
        free(rs);
    }
    std::vector<float> interleaved((size_t) 2 * T_audio);
    for (int t = 0; t < T_audio; t++) {
        interleaved[(size_t) 2 * t]     = channels[0][(size_t) t];
        interleaved[(size_t) 2 * t + 1] = channels[1][(size_t) t];
    }
    VAEEncoder * enc = require_vae_enc(p);
    if (!enc) {
        if (error) {
            *error = "the VAE encoder did not load from " + p->vae_path;
        }
        return false;
    }
    ModelHandle hold(p->store, enc);
    int         max_T_lat = T_audio / YUE2_HOP + 1;
    latents->assign((size_t) max_T_lat * YUE2_LATENT_DIM, 0.0f);
    *T_lat = vae_enc_encode_tiled(enc, interleaved.data(), T_audio, latents->data(), max_T_lat, p->params.vae_core,
                                  p->params.vae_halo);
    if (*T_lat < 0) {
        return false;
    }
    latents->resize((size_t) *T_lat * YUE2_LATENT_DIM);
    return true;
}

static AudioTokenizer * require_atok(Yue2Pipeline * p) {
    ModelKey         k = { MODEL_ATOK, p->tokenizer_path, {} };
    AudioTokenizer * m = store_require_atok(p->store, k);
    if (m) {
        m->use_flash_attn = m->use_flash_attn && !p->params.no_fa;
    }
    return m;
}

static SheetSage2 * require_ss2(Yue2Pipeline * p, bool refined = false, bool q8 = false) {   // HERESY 2649: not «small» (Windows defines it as char)
    ModelKey     k = { MODEL_SS2, refined ? p->transcriber_refined_path
                                          : q8 && !p->transcriber_small_path.empty() ? p->transcriber_small_path : p->transcriber_path, {} };
    SheetSage2 * m = store_require_ss2(p->store, k);
    if (m) {
        m->use_flash_attn = m->use_flash_attn && !p->params.no_fa;
    }
    return m;
}

// A recording to its ABC score, the chord symbols dropped when only the
// melody is wanted. The transcriber holds the GPU for the call and steps
// aside after it like the other stages.
static bool pipeline_transcribe(Yue2Pipeline * p,
                                const float *  audio,
                                int            n_samples,
                                bool           melody_only,
                                std::string *  abc,
                                std::string *  error,
                                bool           refined  = false,    // HERESY 2328: SheetSage2-Refined instead of SheetSage2
                                bool           key_mode = false,    // its keys with modes
                                int            rope     = -1,       // HERESY 2359: SheetSage2's angles, 1 bf16, 0 exact, -1 as loaded
                                bool           q8       = false) {  // HERESY 2625: the Q8_0 pair instead of the F32 one (2649: not «small»)
    if (refined && p->transcriber_refined_path.empty()) {
        *error = "SheetSage2-Refined is not installed (models/SheetSage2-Refined-F16.gguf)";
        return false;
    }
    SheetSage2 * m = require_ss2(p, refined, q8);
    if (!m) {
        *error = "transcriber unavailable";
        return false;
    }
    ModelHandle hold(p->store, m);
    // HERESY 2359: one loaded SheetSage2 writes with either angles, chosen per call and given back after (Refined has bf16 always)
    bool loaded_rope = m->rope_bf16;
    if (!refined && rope >= 0) {
        m->rope_bf16 = rope == 1;
    }
    bool ok      = ss2_transcribe(m, audio, n_samples, melody_only, abc, error, &p->dumper, key_mode);
    m->rope_bf16 = loaded_rope;
    return ok;
}

// A recording to its semantic codes, the stream a replay renders. The
// tokenizer holds the GPU for the call and steps aside after it.
static bool pipeline_tokenize(Yue2Pipeline *     p,
                              const float *      audio,
                              int                n_samples,
                              std::vector<int> * codes,
                              std::string *      error) {
    AudioTokenizer * m = require_atok(p);
    if (!m) {
        *error = "audio tokenizer unavailable";
        return false;
    }
    ModelHandle hold(p->store, m);
    if (!atok_tokenize(m, audio, n_samples, codes, &p->dumper)) {
        *error = "tokenization failed";
        return false;
    }
    return true;
}

// The cache of one generate: the stages grow it to the sets they need, a
// replay to the one set its prefill fills. Freed on every exit under the
// strict policy, kept under the other (HERESY 3121: a run that reaches the decoder frees it there under either).
struct KvScope {
    Yue2Pipeline * p;

    ~KvScope() {
        if (store_policy(p->store) == EVICT_STRICT) {
            qw3lm_kv_free(&p->kv);
        }
    }
};

// The codes of a continuation: the section [source_start, source_end) of
// the source stream opens the song, the AR writes on behind the prompt and
// it until the requested length or its end token. The whole song is then
// rendered like a generated one, the section included.
static bool pipeline_continue_codes(Yue2Pipeline *           p,
                                    Qwen3LM *                lm,
                                    const Yue2Request &      r,
                                    const std::vector<int> & prompt,
                                    const std::vector<int> * negative,
                                    float                    guidance,
                                    int                      whole_cap,      // HERESY 2509: one window of the sound half, 0 when pieces may go past it
                                    bool *                   window_bound,   // set when that window set the budget
                                    Yue2Generation *         codes,
                                    bool (*cancelled)(void *),
                                    void * cancel_data) {
    std::vector<int> values;
    if (!pipeline_parse_tokens(r.source_tokens, &values)) {
        return false;
    }
    const int T_src = (int) values.size();
    const int a     = std::clamp((int) lroundf(r.source_start * YUE2_FRAME_RATE), 0, T_src);
    const int b     = r.source_end < 0.0f ? T_src : std::clamp((int) lroundf(r.source_end * YUE2_FRAME_RATE), 0, T_src);
    if (b <= a) {
        char why[160];
        snprintf(why, sizeof why, "the source section is empty: it starts at %.1f s and ends at %.1f s of the source's %.1f s", (double) r.source_start,
                 (double) b / YUE2_FRAME_RATE, (double) T_src / YUE2_FRAME_RATE);
        return pipeline_refuse(p, "[Continue]", why);
    }

    // The requested length counts the section, the stage keeps its own cap
    Yue2Sampling sampling = r.semantic_sampling;
    int          budget   = sampling.max_tokens - (b - a);
    if (r.duration > 0.0f) {
        budget = std::min(budget, (int) (r.duration * (float) YUE2_FRAME_RATE) - (b - a));
    }
    if (whole_cap > 0 && T_src > whole_cap) {   // HERESY 2509: a take already past one window goes on in pieces, as it was made
        fprintf(stderr, "[Continue] The source's %d frames are past one window of the sound half (%d): gone on in pieces, as it was made\n", T_src,
                whole_cap);
        whole_cap = 0;
    }
    if (whole_cap > 0 && whole_cap - (b - a) < budget) {   // HERESY 2509: whole, the song held to one window of the sound half
        if (whole_cap - (b - a) < 1) {
            p->last_error = "the section (" + std::to_string((b - a) / YUE2_FRAME_RATE) + " s) already fills one window of the sound half here (" +
                            std::to_string(whole_cap / YUE2_FRAME_RATE) + " s): a whole song cannot go on from it; Long songs: Pieces (experimental) can";
            fprintf(stderr, "[Continue] FATAL: %s\n", p->last_error.c_str());
            return false;
        }
        budget        = whole_cap - (b - a);
        *window_bound = true;
        fprintf(stderr, "[Continue] Budget held to %d: one window of the sound half holds the song whole (%.1f s)\n", budget,
                (double) whole_cap / YUE2_FRAME_RATE);
    }
    if (budget < 1) {
        return pipeline_refuse(p, "[Continue]", "nothing left to write after the " + std::to_string(b - a) + " frames of the section: the length asked is already there");
    }
    sampling.max_tokens = budget;
    if (sampling.min_tokens >= budget) {   // HERESY 2831: said, never silent
        fprintf(stderr, "[Continue] Floor %d at the budget of %d frames (%s): the end token is banned for the whole run, the music runs to it\n",
                sampling.min_tokens, budget, *window_bound ? "one window of the sound half" : "the length asked");
    }
    sampling.min_tokens = std::min(sampling.min_tokens, budget);
    fprintf(stderr, "[Continue] Source %d frames, section [%d, %d), budget %d\n", T_src, a, b, budget);

    std::vector<int> section((size_t) (b - a));
    for (int f = a; f < b; f++) {
        section[(size_t) (f - a)] = values[(size_t) f] + YUE2_CODEC_OFFSET;
    }
    std::vector<std::vector<int>> prefixes(1, prompt), negatives;
    prefixes[0].insert(prefixes[0].end(), section.begin(), section.end());
    if (negative) {
        negatives.assign(1, *negative);
        negatives[0].insert(negatives[0].end(), section.begin(), section.end());
    }
    std::vector<Yue2Generation> drawn;
    pipeline_kv_fit(p, prefixes, negatives, nullptr, guidance, sampling.max_tokens, nullptr);   // HERESY 3121: two streams at most here
    if (!yue2_generate(lm, &p->kv, prefixes, negatives, guidance, sampling, r.lm_seed, YUE2_PHASE_SEMANTIC, &drawn,
                       cancelled, cancel_data)) {
        return false;
    }
    codes->tokens = section;
    codes->tokens.insert(codes->tokens.end(), drawn[0].tokens.begin(), drawn[0].tokens.end());
    codes->truncated   = drawn[0].truncated;
    codes->floor_bound = drawn[0].floor_bound;   // HERESY 2831
    codes->context_cut = drawn[0].context_cut;
    return true;
}

// Renders lm_batch_size songs times synth_batch_size variations, song-major:
// track song * M + variation. Song i draws its tokens with lm_seed + i in
// KV set i, variation j draws its noise with seed + j, and the M variations
// of a song solve in one NAR graph over the set the AR left complete. With
// source_tokens, the song opens on the section of the source the request
// names and the AR writes on from it.
// HERESY 1416: a score without its tempo: the lines that begin with Q: go, and the inline [Q:…] fields within the others
static std::string yue2_score_without_tempo(const std::string & abc, int * dropped) {
    std::string out;
    int         n   = 0;
    size_t      pos = 0;
    while (pos <= abc.size()) {
        size_t e = abc.find('\n', pos);
        if (e == std::string::npos) {
            e = abc.size();
        }
        std::string line = abc.substr(pos, e - pos);
        pos              = e + 1;
        if (line.rfind("Q:", 0) == 0) {
            n++;
        } else {
            for (size_t q = line.find("[Q:"); q != std::string::npos; q = line.find("[Q:")) {
                size_t z = line.find(']', q);
                if (z == std::string::npos) {
                    break;
                }
                line.erase(q, z - q + 1);
                n++;
            }
            out += line;
            if (e < abc.size()) {
                out += '\n';
            }
        }
        if (e >= abc.size()) {
            break;
        }
    }
    if (dropped) {
        *dropped = n;
    }
    return out;
}

// HERESY 1743: a score with its Vocal voice moved by whole octaves. Only notes move, each by its own octave marks (C, → C → c → c'), so a
// letter keeps its name and the key and the accidentals stand. The header (to the first K:) is left as it is; in the body, field lines (K: V: w: …),
// comments, chord symbols "…", decorations !…! and +…+ and inline fields [K:…] are copied; a V: line or an inline [V:…] says whose notes follow.
// Chords [ceg] and grace notes {g} move with their voice.
static bool yue2_voice_is_vocal(const std::string & spec) {
    size_t a = spec.find_first_not_of(" \t");
    if (a == std::string::npos) {
        return false;
    }
    size_t b = spec.find_first_of(" \t]", a);
    return spec.compare(a, b == std::string::npos ? std::string::npos : b - a, "Vocal") == 0;
}

static std::string yue2_score_vocal_octave(const std::string & abc, int octaves, int * moved) {
    std::string out;
    int         n     = 0;
    bool        body  = false;
    bool        vocal = false;
    size_t      pos   = 0;
    while (pos <= abc.size()) {
        size_t e = abc.find('\n', pos);
        if (e == std::string::npos) {
            e = abc.size();
        }
        const std::string line = abc.substr(pos, e - pos);
        pos                    = e + 1;
        const bool note_letter = !line.empty() && std::strchr("ABCDEFGabcdefg", line[0]) != nullptr;
        const bool field = line.size() >= 2 && std::isalpha((unsigned char) line[0]) && line[1] == ':' && !(body && note_letter);
        if (!body || field || line.empty() || line[0] == '%') {
            if (field && line[0] == 'K') {
                body = true;
            } else if (field && line[0] == 'V' && body) {
                vocal = yue2_voice_is_vocal(line.substr(2));
            }
            out += line;
        } else {
            size_t i = 0;
            while (i < line.size()) {
                const char c = line[i];
                if (c == '%') {
                    out.append(line, i, std::string::npos);
                    break;
                }
                if (c == '"' || c == '!' || c == '+') {   // a chord symbol or a decoration, to its closing mark
                    size_t z = line.find(c, i + 1);
                    z        = z == std::string::npos ? line.size() : z + 1;
                    out.append(line, i, z - i);
                    i = z;
                    continue;
                }
                if (c == '[' && i + 2 < line.size() && std::isalpha((unsigned char) line[i + 1]) && line[i + 2] == ':') {   // an inline field
                    size_t z = line.find(']', i);
                    z        = z == std::string::npos ? line.size() : z + 1;
                    if (line[i + 1] == 'V') {
                        vocal = yue2_voice_is_vocal(line.substr(i + 3, z - i - 3));
                    }
                    out.append(line, i, z - i);
                    i = z;
                    continue;
                }
                const char * at = std::strchr("ABCDEFGabcdefg", c);
                if (vocal && c != '\0' && at != nullptr) {   // a note: its letter and its octave marks
                    const bool low = c >= 'a';
                    int        o   = low ? 5 : 4;
                    size_t     j   = i + 1;
                    for (; j < line.size() && (line[j] == '\'' || line[j] == ','); j++) {
                        o += line[j] == '\'' ? 1 : -1;
                    }
                    o += octaves;
                    const char up = (char) std::toupper((unsigned char) c);
                    if (o >= 5) {
                        out += (char) std::tolower((unsigned char) up);
                        out.append((size_t) (o - 5), '\'');
                    } else {
                        out += up;
                        out.append((size_t) (4 - o), ',');
                    }
                    n++;
                    i = j;
                    continue;
                }
                out += c;
                i++;
            }
        }
        if (e >= abc.size()) {
            break;
        }
        out += '\n';
    }
    if (moved) {
        *moved = n;
    }
    return out;
}

// HERESY 1087, 2433: yue2_score_broken lives in score-guard.h


// HERESY 1768, 2851: the decode ladder lives in nar-ladder.h

// HERESY 2352: the seam of a song longer than one window of the sound half. The window holds the prefix, the piece's codes and its latent block
// (chunk_sizes below), so a song past it (about 340-410 s, by the prefix) was solved in two pieces butted together, the first one's window
// closed by the end token right at the edge and the second one's opened at it with no music before: measured 07.11.2026 on 25 such takes of 21
// days, the loudness fell by 3.4 dB (median) in the quarter second after the edge and stayed 2-3.5 dB down for the next seconds, with a 1 dB
// fade before it; the same profile at random points of the same songs: 0 dB. Now the pieces are even and each one's window hears
// YUE2_SEAM_MARGIN frames past an inner edge, so neither end of a window falls near the edge; the neighbours meet in complementary
// half-cosines YUE2_SEAM_XFADE frames either side of it, in their latents, solved from the same noise (the ladder's join, one edge).
static const int YUE2_SEAM_MARGIN = 150;   // 6 s
static const int YUE2_SEAM_XFADE  = 50;    // 2 s either side of the edge

#ifdef YUE2_SEAM_TEST
static int seam_env(const char * name, int dflt) {   // the kitchen's knobs (heresy/MISC/claude-arc/nar-seam): never in the Studio's build
    const char * v = getenv(name);
    return v && *v ? atoi(v) : dflt;
}
#else
static int seam_env(const char *, int dflt) {
    return dflt;
}
#endif
// YUE2_NAR_SEAM=0 in the engine's environment: the butt join of before, for an A/B by ear (the seam is on otherwise)
static bool seam_on() {
    const char * v = getenv("YUE2_NAR_SEAM");
    return !(v && v[0] == '0');
}

// HERESY 2509: one window of the sound half for a song of this prompt: the context holds the prefix, the codes and their latent block
// (two rows a frame). The model's own context is 24576 rows (about 6 to 7.8 minutes by the prefix); an Engine context set smaller for a
// card's memory makes it shorter. A song past it can only be solved in pieces (2352's seam), so whole is the default and holds the music
// half's budget to it; nar_pieces lets a longer song go on (experimental).
static int nar_window(int context, size_t prefix) {
    int window = (context - (int) prefix - 3) / 2;
#ifdef YUE2_SEAM_TEST
    if (seam_env("YUE2_T_CHUNK", 0) > 0 && seam_env("YUE2_T_CHUNK", 0) < window) {
        window = seam_env("YUE2_T_CHUNK", 0);   // the test's window, smaller than the context's
    }
#endif
    return window;
}

static bool pipeline_generate(Yue2Pipeline *          p,
                              const Yue2Request &     r,
                              std::vector<Yue2Song> * songs,
                              bool (*cancelled)(void *) = nullptr,
                              void * cancel_data        = nullptr) {
    Timer   total_timer;
    p->last_error.clear();   // HERESY 3474: before the first refusal, so no refused request can answer with the reason of the job before it
    g_nar_error.clear();     // HERESY 1169
    g_vae_error.clear();
    g_qw3lm_error.clear();   // HERESY 2090
    Yue2Cot cot;
    if (!yue2_cot_parse(r.cot, &cot)) {
        return pipeline_refuse(p, "[Pipeline]", "cot must be full, melody or off");
    }
    if (r.steps < 1 || r.lm_batch_size < 1 || r.synth_batch_size < 1) {
        return pipeline_refuse(p, "[Pipeline]", "steps and batch sizes must be positive");
    }
    if (!yue2_sampling_valid(r.abc_sampling, "abc") || !yue2_sampling_valid(r.semantic_sampling, "semantic")) {
        return pipeline_refuse(p, "[Sampling]", "a sampling setting is outside the protocol's bounds");
    }
    std::string vae_path;
    if (!pipeline_vae_path(p, r.vae, &vae_path)) {
        return pipeline_refuse(p, "[Pipeline]", "unknown decoder '" + r.vae + "'");
    }
    if (r.abc_continue && (r.abc.empty() || cot == YUE2_COT_OFF)) {   // HERESY 1608
        return pipeline_refuse(p, "[Pipeline]", "abc_continue takes the opening of a score in melody or full mode");
    }
    if (r.plan_only && (cot == YUE2_COT_OFF || (!r.abc.empty() && !r.abc_continue))) {
        return pipeline_refuse(p, "[Pipeline]", "plan_only needs full or melody mode and no supplied score");
    }
    std::vector<AdapterUse> ar_adapters, nar_adapters;
    if (!pipeline_adapters(p, r, &ar_adapters, &nar_adapters)) {
        return false;
    }

    KvScope kv_scope = { p };

    // Local addition: the run's LoRAs, merged into each half as it loads and
    // dropped from the pipeline when the run ends (the store keys keep them apart)
    struct LoraScope {
        Yue2Pipeline * p;

        ~LoraScope() {
            p->loras.reset();
            p->lora_rt_src.reset();  // HERESY 1447: and the graph's (a model keeps no pointer past its next require)
            for (int h = 0; h < 2; h++) {
                p->lora_rt_choices[h].clear();
                lora_rt_free(&p->lora_rt[h]);
                p->lora_rt_groups[h].clear();
            }
        }
    } lora_scope = { p };
    // HERESY 2090: a forward the music half refused (a cache of another backbone's shape) says why in the job, unless a nearer
    // reason already did, whichever way the run ends
    struct LmErrorScope {
        Yue2Pipeline * p;
        ~LmErrorScope() {
            if (p->last_error.empty() && !g_qw3lm_error.empty()) {
                p->last_error = g_qw3lm_error;
            }
        }
    } lm_error{ p };
    // HERESY 1169: the music's KV sets were allocated as a request asked and never given back: after two guided probes four
    // sets (10.75 GB at the whole window) stayed, and a long song's sound found no room after them. More than two (one
    // guided probe, what most runs ask) go when this request is done, whichever way it ends; the next one asks for its own
    struct KvTrim {
        Qw3lmKvCache * kv;
        ~KvTrim() {
            if (kv->n_sets > 2) {
                fprintf(stderr, "[LM-KV] Released %d sets: the next run allocates what it needs\n", kv->n_sets);
                qw3lm_kv_free(kv);
            }
        }
    } kv_trim{ &p->kv };
    // HERESY 3121: a run whose fit check put the cache in Q8_0 leaves it as the Engine has it, F16, freed for the next run to allocate
    p->kv_fit = {};
    struct KvTypeBack {
        Yue2Pipeline * p;
        ~KvTypeBack() {
            if (p->kv_fit.q8 && p->kv.type != GGML_TYPE_F16) {
                qw3lm_kv_free(&p->kv);
                p->kv.type = GGML_TYPE_F16;
                fprintf(stderr, "[LM-KV] The music's cache F16 again, as the Engine has it\n");
            }
        }
    } kv_type_back{ p };
    p->broken_score.clear();
    p->broken_tries.clear();   // HERESY 3108
    if (!r.loras.empty()) {
        std::string error;
        if (!pipeline_open_loras(p, r.loras, r.lora_groups, &error)) {
            fprintf(stderr, "[LoRA] FATAL: %s\n", error.c_str());
            p->last_error = "LoRA: " + error;
            return false;
        }
        for (const Yue2LoraChoice & c : r.loras) {
            fprintf(stderr, "[LoRA] %s: music %.2f, sound %.2f%s%s\n", c.id.c_str(), c.ar, c.nar,
                    c.curve.empty() ? "" : ", a wave", c.group >= 0 ? ", in a budget" : "");   // HERESY 1447
        }
    }

    BPETokenizer * tok    = store_bpe(p->store, p->model_path.c_str());
    auto           encode = [tok](const std::string & text) {
        return bpe_encode(tok, text);
    };

    // A supplied stream is replayed, a source section is continued; either
    // is one song, the batch counter has nothing to draw
    bool replay    = !r.semantic_tokens.empty();
    bool continued = !r.source_tokens.empty();
    if (replay && continued) {
        return pipeline_refuse(p, "[Pipeline]", "semantic_tokens and source_tokens are exclusive");
    }
    if ((replay || continued) && r.lm_batch_size > 1) {
        fprintf(stderr, "[Pipeline] Supplied stream: lm_batch_size ignored\n");
    }
    const int B = replay || continued ? 1 : r.lm_batch_size;
    const int M = r.synth_batch_size;

    // A supplied stream with no score renders without one, whatever the
    // mode: a score planned now is not the one the codes follow
    if ((replay || continued) && r.abc.empty()) {
        cot = YUE2_COT_OFF;
    }

    // Score per song: supplied by the caller, planned by the model, or absent
    std::vector<std::vector<int>> abc_ids(B);
    std::vector<std::string>      scores(B);
    std::vector<bool>             truncated(B, false);
    std::vector<std::string>      score_warn(B);   // HERESY 2433
    std::vector<std::vector<Yue2PlanTry>> plan_tries(B);   // HERESY 3108
    std::vector<int64_t>          plan_seeds(B, -1);
    std::vector<size_t>           plan_cut(B, 0);   // HERESY 3502: the tokens a plan wrote before its ceiling cut it (0: it ended by itself)
    bool                          has_score = cot != YUE2_COT_OFF;
    bool                          planned   = has_score && (r.abc.empty() || r.abc_continue);   // HERESY 1608: an opening is planned on from

    // The AR half holds the GPU for the plan and the semantic stage, then
    // steps aside for the synthesis
    std::optional<ModelHandle> lm_hold;
    Qwen3LM *                  lm = nullptr;
    if (planned || !replay) {
        lm = require_lm(p, ar_adapters);
        if (!lm) {
            return false;
        }
        lm_hold.emplace(p->store, lm);
        lora_rt_at(&p->lora_rt[0], -1.0f, true, "the plan and the prompt at their own strengths");   // HERESY 1447
    }
    Timer            score_timer;                    // HERESY 1399
    std::vector<int> score_tokens(B, 0);
    double           score_seconds = 0.0, music_seconds = 0.0, sound_seconds = 0.0;
    int              music_kept    = 0;
    if (has_score && !planned) {
        abc_ids.assign(B, encode(r.abc));
        scores.assign(B, r.abc);
    } else if (has_score) {
        std::vector<int>            open = yue2_build_prompt_ids(encode, cot, r.style, r.lyrics, nullptr);
        std::vector<int>            opening;   // HERESY 1608: an opening to continue goes in after ABC_START, its end token left out
        if (r.abc_continue) {
            std::string text = r.abc;
            if (!text.empty() && text.back() != '\n') {
                text += '\n';
            }
            opening = encode(text);
            open.insert(open.end(), opening.begin(), opening.end());
            fprintf(stderr, "[Pipeline] Score continues from an opening of %zu tokens\n", opening.size());
        }
        std::vector<Yue2Generation> plans;
        std::vector<std::string>    texts;      // HERESY 1606: harmony (timoncool/yue2.cpp 1e21e63), off unless the request asks
        Yue2HarmonyPlan             harmony;
        if (r.harmony.active()) {
            texts   = bpe_decode_each(tok, YUE2_EOD);
            harmony = yue2_harmony_plan(r.harmony, &texts, YUE2_ABC_END);
            fprintf(stderr, "[Harmony] %s strength=%.2f window=%d hold=%d outside=%.2f/%.2f section=%.2f/%d follow=%zu\n",
                    r.harmony.by_root ? "root" : "spelling", (double) r.harmony.strength, r.harmony.window, r.harmony.hold_limit,
                    (double) r.harmony.outside_bonus, (double) r.harmony.outside_limit, (double) r.harmony.section_strength,
                    r.harmony.section_open, r.harmony.follow.size());
        }
        const int64_t score_seed = request_score_seed(r);   // HERESY 3156: the score's own seed (the music's when the request names none, as before)
        fprintf(stderr, "[Pipeline] The score drawn on seed %lld%s\n", (long long) score_seed, r.abc_seed >= 0 ? ", its own" : ", the music's");
        if (!yue2_generate(lm, &p->kv, std::vector<std::vector<int>>(B, open), {}, 1.0f, r.abc_sampling, score_seed,
                           YUE2_PHASE_ABC, &plans, cancelled, cancel_data, nullptr, -1.0f, r.harmony.active() ? &harmony : nullptr)) {
            return false;
        }
        for (int i = 0; i < B; i++) {
            plan_cut[i] = plans[i].truncated ? plans[i].tokens.size() : 0;   // HERESY 3502
            if (!opening.empty()) {   // HERESY 1608: the opening first, then what the model wrote on from it
                plans[i].tokens.insert(plans[i].tokens.begin(), opening.begin(), opening.end());
            }
            abc_ids[i]   = plans[i].tokens;
            scores[i]    = bpe_decode(tok, abc_ids[i]);
            truncated[i] = plans[i].truncated;
            score_tokens[i] = (int) plans[i].tokens.size();   // HERESY 1399
        }
        // HERESY 1087 (Viktor, 02.10.2026): adapters pushed past their limits make the AR write garbage for a
        // score (no key, no meter, colons in runs). The music would be built on it; the run stops here instead.
        // HERESY 2433: a missing key line alone is a warning, said in the log, the take's meta and the job's status, guard on or off
        for (int i = 0; i < B; i++) {
            auto judge = [&]() {
                std::string why = yue2_score_broken(scores[i], &score_warn[i]);
                // HERESY 2631 (after timoncool/yue2.cpp 11551dc, MIT): asked, a score whose fault is its header gets the learnt defaults and is sung
                if (r.score_fill && (!why.empty() || !score_warn[i].empty())) {
                    std::string filled = yue2_score_fill_header(scores[i]), warn2;
                    if (filled != scores[i] && yue2_score_broken(filled, &warn2).empty() && warn2.empty()) {
                        fprintf(stderr, "[Pipeline] the score of song %d had a broken header (%s): M:/L:/K: filled in with the learnt defaults\n", i,
                                why.empty() ? score_warn[i].c_str() : why.c_str());
                        scores[i]  = filled;
                        abc_ids[i] = encode(scores[i]);
                        why.clear();
                        score_warn[i] = "header filled: M:4/4, L:1/16, K:C where they were missing or not values";
                    }
                }
                return why;
            };
            // HERESY 3108: a plan the guard refuses planned again on the song's derived seeds, as the request asks (guard on only: off, the
            // score is sung as written and nothing is planned again); the opening (1608) and the chords (1606) as the first time
            auto replan = [&](int64_t seed) {
                std::vector<Yue2Generation> again;
                if (!yue2_generate(lm, &p->kv, { open }, {}, 1.0f, r.abc_sampling, seed, YUE2_PHASE_ABC, &again, cancelled, cancel_data, nullptr, -1.0f,
                                   r.harmony.active() ? &harmony : nullptr) || again.empty()) {
                    return false;
                }
                plan_cut[i] = again[0].truncated ? again[0].tokens.size() : 0;   // HERESY 3502: the plan it sings, not the one before
                if (!opening.empty()) {
                    again[0].tokens.insert(again[0].tokens.begin(), opening.begin(), opening.end());
                }
                abc_ids[i]      = again[0].tokens;
                scores[i]       = bpe_decode(tok, abc_ids[i]);
                truncated[i]    = again[0].truncated;
                score_tokens[i] = (int) again[0].tokens.size();
                return true;
            };
            std::string why;
            if (!yue2_plan_until_whole(i, B, score_seed, r.score_guard ? std::max(0, std::min(8, r.plan_retries)) : 0, judge, replan, &why, &plan_tries[i],
                                       &plan_seeds[i])) {
                return false;
            }
            if (!score_warn[i].empty() && score_warn[i] == YUE2_SCORE_NO_KEY) {
                fprintf(stderr, "[Pipeline] WARNING: the score of song %d has no key line (K:): sung as written\n", i);
            } else if (score_warn[i].find(YUE2_SCORE_NO_NOTE) != std::string::npos) {   // HERESY 2832
                fprintf(stderr, "[Pipeline] WARNING: the score of song %d: %s: sung as written, the music follows no plan\n", i, score_warn[i].c_str());
            }
            if (plan_cut[i] > 0) {   // HERESY 3502: it was cut in silence; said in the take's meta and the job's status, beside what else there is to say
                yue2_score_warn_add(&score_warn[i], yue2_score_cut_said(plan_cut[i]));
                fprintf(stderr, "[Pipeline] WARNING: song %d: %s: its end is missing, sung as written\n", i, yue2_score_cut_said(plan_cut[i]).c_str());
            }
            if (r.score_guard && !why.empty()) {
                fprintf(stderr, "[Pipeline] FATAL: the score of song %d is broken: %s\n", i, why.c_str());
                p->broken_score = scores[i];
                p->broken_tries = plan_tries[i];   // HERESY 3108: each plan tried, when it was planned again
                p->last_error   = "Broken score: " + why;
                return false;
            }
        }
        score_seconds = score_timer.ms() / 1000.0;   // HERESY 3108: the plans planned again counted in the plan's time
    }

    // HERESY 3499: an instrumental the engine sings by itself, as the page sings one: a score with notes in the vocal line has them moved to the
    // instrument, and the model reads the prompt the page's converted request would give it (score-instrumental.h). Each song of a batch by its
    // own plan. Not for a plan asked alone (it goes back as the model wrote it; the song sung by it comes through here), nor for codes supplied
    // whole: they are written, and the sound half reads the prompt they were written under. Before the tempo goes (1416: the converter reads it)
    // and before the octaves (1743: the voice's; no note is the voice's any more)
    std::vector<Yue2InsSung> sung(B);
    if (r.instrumental == 1 && has_score && !replay && !r.plan_only) {
        for (int i = 0; i < B; i++) {
            sung[i] = i > 0 && !planned ? sung[0] : yue2_score_instrumental(scores[i], r.style);
            if (sung[i].vocal_moved > 0) {
                scores[i]  = sung[i].score;
                abc_ids[i] = encode(scores[i]);
                fprintf(stderr, "[Score] Instrumental: song %d, %d notes of the vocal line moved to the instrument, its section tags as lyrics, cot=%s\n", i,
                        sung[i].vocal_moved, sung[i].cot.c_str());
            } else if (!sung[i].refused.empty()) {
                yue2_score_warn_add(&score_warn[i], std::string(YUE2_SCORE_VOCAL_KEPT) + " (" + sung[i].refused + ")");
                fprintf(stderr, "[Pipeline] WARNING: song %d is an instrumental, and %s: %s\n", i, YUE2_SCORE_VOCAL_KEPT, sung[i].refused.c_str());
            }
        }
    }
    // the prompt of song i's music: its own words where its vocal line was moved, else the request's
    auto song_cot = [&](int i) {
        Yue2Cot own = cot;
        if (sung[i].vocal_moved > 0) {
            yue2_cot_parse(sung[i].cot, &own);
        }
        return own;
    };
    auto song_style = [&](int i) -> const std::string & {
        return sung[i].vocal_moved > 0 ? sung[i].style : r.style;
    };

    // HERESY 1416: free tempo: the music stage reads the score without its tempo and a plan asked alone is returned without it (Viktor: «чтобы руками не чистить»)
    if (has_score && r.free_tempo) {
        for (int i = 0; i < B; i++) {
            int dropped = 0;
            scores[i]   = yue2_score_without_tempo(scores[i], &dropped);
            abc_ids[i]  = encode(scores[i]);
            fprintf(stderr, "[Score] Free tempo: song %d, %d tempo mark%s taken out\n", i, dropped, dropped == 1 ? "" : "s");
        }
    }
    // HERESY 1743: a score the model planned whole, its Vocal line moved by octaves before it is sung (and before a plan asked alone goes back)
    if (planned && r.abc.empty() && r.vocal_octave != 0) {
        for (int i = 0; i < B; i++) {
            int moved  = 0;
            scores[i]  = yue2_score_vocal_octave(scores[i], r.vocal_octave, &moved);
            abc_ids[i] = encode(scores[i]);
            fprintf(stderr, "[Score] Vocal line %+d octave%s: song %d, %d notes moved\n", r.vocal_octave,
                    r.vocal_octave == 1 || r.vocal_octave == -1 ? "" : "s", i, moved);
        }
    }
    // HERESY 2830: each sung score's own length at its own tempo (score-guard.h), for the music's floor below and the take's meta; -1 when it
    // writes no tempo (free tempo took it out above) or holds no bar
    std::vector<Yue2ScoreLength> plan_len(B);
    for (int i = 0; i < B && has_score; i++) {
        plan_len[i] = yue2_score_seconds(scores[i]);
    }
    // Local addition: the score alone, no music and no audio
    if (r.plan_only) {
        songs->assign((size_t) B, {});
        for (int i = 0; i < B; i++) {
            (*songs)[(size_t) i].score     = scores[i];
            (*songs)[(size_t) i].truncated = truncated[i];
            (*songs)[(size_t) i].score_warning = score_warn[i];   // HERESY 2433
            (*songs)[(size_t) i].planned_here  = planned;         // HERESY 3108
            (*songs)[(size_t) i].plan_retried  = plan_tries[i];
            (*songs)[(size_t) i].plan_seed     = plan_seeds[i];
            (*songs)[(size_t) i].T_audio   = 0;
            (*songs)[(size_t) i].T_lat     = 0;
        }
        fprintf(stderr, "[Pipeline] Done: score only, %d song%s in %.1f s\n", B, B > 1 ? "s" : "",
                total_timer.ms() / 1000.0);
        return true;
    }

    std::vector<std::vector<int>> prefixes(B);
    for (int i = 0; i < B; i++) {
        prefixes[i] = yue2_build_prompt_ids(encode, song_cot(i), song_style(i), sung[i].vocal_moved > 0 ? sung[i].lyrics : r.lyrics,
                                            has_score ? &abc_ids[i] : nullptr);   // HERESY 3499
    }
    fprintf(stderr, "[Prompt] cot=%s, songs=%d, variations=%d, %zu tracks\n", has_score ? r.cot.c_str() : "off", B, M,
            (size_t) B * M);

    float                         guidance = r.cfg_scale < 0.0f ? yue2_default_guidance(cot) : r.cfg_scale;
    // HERESY 1397: the lyrics' own scale; a third stream, the prompt without its lyrics, when it differs from the guidance
    float                         lyrics_guidance = r.cfg_lyrics < 0.0f ? guidance : r.cfg_lyrics;
    bool                          split           = lyrics_guidance != guidance;
    std::vector<std::vector<int>> lyricless;
    if (split) {
        lyricless.resize(B);
        for (int i = 0; i < B; i++) {
            lyricless[i] = yue2_build_prompt_ids(encode, song_cot(i), song_style(i), std::string(), has_score ? &abc_ids[i] : nullptr);
        }
        fprintf(stderr, "[Prompt] guidance %.2f for the music, %.2f for the lyrics: a third branch without the lyrics\n", (double) guidance,
                (double) lyrics_guidance);
    }
    std::vector<std::vector<int>> negatives;
    if (guidance != 1.0f || split) {
        negatives.resize(B);
        for (int i = 0; i < B; i++) {
            negatives[i] = yue2_build_negative_ids(encode, song_cot(i), has_score ? &abc_ids[i] : nullptr);
        }
    }

    // HERESY 2509: whole by default: the music half's budget held to the shortest window of the batch, so no song needs pieces; the
    // ladder (1768) and nar_pieces solve any length in pieces, and supplied codes are solved as they come
    int whole_cap = 0;
    if (!replay && !r.nar_ladder && !r.nar_pieces) {
        whole_cap = INT_MAX;
        for (int i = 0; i < B; i++) {
            whole_cap = std::min(whole_cap, nar_window(p->kv.cfg.max_seq_len, prefixes[i].size()));
        }
        whole_cap = std::max(whole_cap, 1);
    }
    bool          window_bound = false;   // the window, not the requested length or the stage's cap, set the budget
    Yue2FloorSaid floor_said;             // HERESY 2830, 2831: what the music's floor did
    floor_said.floor = r.semantic_sampling.min_tokens;

    std::vector<Yue2Generation> codes(B);
    SliderSet                   sliders;
    bool                        sliders_used = false;
    int                         lora_span    = 0;   // HERESY 1447: the frames the LoRAs' waves run over, as the music counted them
    if (replay) {
        std::vector<int> values;
        if (!pipeline_parse_tokens(r.semantic_tokens, &values)) {
            return false;
        }
        codes[0].tokens.reserve(values.size());
        for (size_t i = 0; i < values.size(); i++) {
            codes[0].tokens.push_back(values[i] + YUE2_CODEC_OFFSET);
        }
        codes[0].truncated = false;
        fprintf(stderr, "[Pipeline] Replay: %zu frames supplied\n", codes[0].tokens.size());
    } else if (continued) {
        if (!pipeline_continue_codes(p, lm, r, prefixes[0], negatives.empty() ? nullptr : &negatives[0], guidance, whole_cap, &window_bound,
                                     &codes[0], cancelled, cancel_data)) {
            return false;
        }
    } else {
        // The requested length caps the budget of the stage, never raises it
        Yue2Sampling semantic = r.semantic_sampling;
        semantic.min_tokens   = pipeline_floor_for_plans(semantic.min_tokens, has_score ? &plan_len : nullptr, &floor_said);   // HERESY 2830
        int          budget   = (int) (r.duration * (float) YUE2_FRAME_RATE);
        if (budget > 0 && budget < semantic.max_tokens) {
            fprintf(stderr, "[AR] Frame budget clamped to %d by the requested duration (%.1f s)\n", budget,
                    (double) r.duration);
            semantic.max_tokens = budget;
            if (semantic.min_tokens > semantic.max_tokens) {
                semantic.min_tokens = semantic.max_tokens;
            }
        }
        int held_from = semantic.max_tokens;
        if (whole_cap > 0 && whole_cap < semantic.max_tokens) {   // HERESY 2509: whole, the song held to one window of the sound half
            fprintf(stderr, "[AR] Frame budget held to %d (%.1f s): one window of the sound half holds the song whole (nar_pieces goes past it)\n",
                    whole_cap, (double) whole_cap / YUE2_FRAME_RATE);
            semantic.max_tokens = whole_cap;
            window_bound        = true;
            if (semantic.min_tokens > semantic.max_tokens) {
                semantic.min_tokens = semantic.max_tokens;
            }
        }
        // Local addition: the sliders steer the music tokens only, then leave
        std::vector<std::pair<std::string, float>>        chosen;
        std::vector<std::vector<std::pair<float, float>>> curves;   // HERESY 1166: each slider's curve
        for (const Yue2SliderChoice & c : r.sliders) {
            std::string path = pipeline_slider_path(p, c.id);
            if (path.empty()) {
                return pipeline_refuse(p, "[Sliders]", "unknown slider '" + c.id + "'");
            }
            chosen.push_back({ path, c.strength });
            curves.push_back(c.curve);
        }
        if (!sliders_load(&sliders, lm->backend, chosen, lm->cfg.n_layers, curves)) {
            return false;
        }
        sliders_used = sliders_active(&sliders);
        qw3lm_set_sliders(lm, &sliders);
        // HERESY 1037: regenerate from here. The kept codes follow the prompt (after the music start
        // token, where the stage's own codes would be) in the conditional and the unconditional
        // prefixes of this stage only; the acoustic stage below keeps the plain prompt and gets the
        // kept codes in front of the new ones. The kept part counts in the budget.
        std::vector<int>              keep;
        std::vector<std::vector<int>> gen_prefixes = prefixes, gen_negatives = negatives, gen_lyricless = lyricless;   // HERESY 1397
        if (!r.semantic_keep.empty()) {
            if (!pipeline_parse_tokens(r.semantic_keep, &keep)) {
                return false;
            }
            for (int & t : keep) {
                t += YUE2_CODEC_OFFSET;
            }
            if (window_bound && (int) keep.size() + 1 >= semantic.max_tokens) {   // HERESY 2509: a take already past one window goes on in pieces, as it was made
                fprintf(stderr, "[AR] The %zu frames kept fill one window of the sound half (%d): gone on in pieces, as the take was made\n", keep.size(),
                        whole_cap);
                semantic.max_tokens = held_from;
                window_bound        = false;
            }
            if ((int) keep.size() + 1 >= semantic.max_tokens) {
                return pipeline_refuse(p, "[AR]", "the " + std::to_string(keep.size()) + " kept frames leave nothing of the budget of " + std::to_string(semantic.max_tokens));
            }
            for (int i = 0; i < B; i++) {
                gen_prefixes[i].insert(gen_prefixes[i].end(), keep.begin(), keep.end());
                if (!gen_negatives.empty()) {
                    gen_negatives[i].insert(gen_negatives[i].end(), keep.begin(), keep.end());
                }
                if (!gen_lyricless.empty()) {
                    gen_lyricless[i].insert(gen_lyricless[i].end(), keep.begin(), keep.end());
                }
            }
            semantic.max_tokens -= (int) keep.size();
            semantic.min_tokens = semantic.min_tokens > (int) keep.size() ? semantic.min_tokens - (int) keep.size() : 1;
            if (semantic.min_tokens > semantic.max_tokens) {
                semantic.min_tokens = semantic.max_tokens;
            }
            fprintf(stderr, "[AR] Continuing after %zu kept frames (%.1f s), budget %d\n", keep.size(),
                    keep.size() / (double) YUE2_FRAME_RATE, semantic.max_tokens);
        }
        // HERESY 2831: a floor at the cap offers the end token at no step: said, never silent (the 2509 window probe's floor of 8:00 went
        // to its window of 7:16 with nothing said, and its card said «held whole at 7:16» of a song never let end)
        if (semantic.min_tokens >= semantic.max_tokens) {
            fprintf(stderr, "[AR] Floor %d (%s) at the cap of %d frames (%s, %s): the end token is banned for the whole run, the music runs to the "
                            "cap whether its plan has ended or not\n", floor_said.floor, pipeline_clock(floor_said.floor / (double) YUE2_FRAME_RATE).c_str(),
                    (int) keep.size() + semantic.max_tokens, pipeline_clock(((int) keep.size() + semantic.max_tokens) / (double) YUE2_FRAME_RATE).c_str(),
                    window_bound ? "one window of the sound half" : "the length asked");
        }
        sliders.kept     = (int) keep.size();     // HERESY 1166: a curve runs over the whole song, the kept part too
        p->lora_rt[0].kept = (int) keep.size();   // HERESY 1447: and a LoRA's wave
        lora_span          = (int) keep.size() + semantic.max_tokens;
        Timer music_timer;                           // HERESY 1399
        music_kept       = (int) keep.size();
        // HERESY 3121: the sets fit the card, or the run takes the fit check's steps (the third stream may go: the lyrics at the guidance)
        pipeline_kv_fit(p, gen_prefixes, gen_negatives, split ? &gen_lyricless : nullptr, guidance, semantic.max_tokens, &split);
        if (!split && p->kv_fit.two_streams) {
            lyrics_guidance = guidance;
            gen_lyricless.clear();
        }
        bool semantic_ok = yue2_generate(lm, &p->kv, gen_prefixes, gen_negatives, guidance, semantic, r.lm_seed,
                                         YUE2_PHASE_SEMANTIC, &codes, cancelled, cancel_data, split ? &gen_lyricless : nullptr,
                                         lyrics_guidance);
        music_seconds = music_timer.ms() / 1000.0;   // HERESY 1399
        if (semantic_ok && !keep.empty()) {
            for (int i = 0; i < B; i++) {
                codes[i].tokens.insert(codes[i].tokens.begin(), keep.begin(), keep.end());
            }
        }
        qw3lm_set_sliders(lm, nullptr);
        sliders_free(&sliders);
        if (!semantic_ok) {
            return false;
        }
        if (sliders_used) {
            fprintf(stderr, "[Sliders] Detached; the acoustic stage re-reads the song without them\n");
        }
    }

    // Acoustic chunks: the context holds the prefix, the codes of the chunk
    // and their latent block twice over, once as tokens and once as frames
    const int context = p->kv.cfg.max_seq_len;
    int       row0, rows;
    yue2_phase_rows(YUE2_PHASE_SEMANTIC, &row0, &rows);
    std::vector<float> probe((size_t) rows);
    std::vector<int>   chunk_sizes(B);
    std::vector<int>   seam_margin(B, 0);   // HERESY 2352: what a song's windows hear past an inner edge (0: one window, or the ladder)
    std::vector<int>   lad_margin(B, 0);    // HERESY 2851: what a ladder's windows hear past a piece's edges (0: no ladder for this song)

    songs->assign((size_t) B * M, {});
    for (int i = 0; i < B; i++) {
        int T_lat = (int) codes[i].tokens.size();
        if (T_lat < 1) {
            return pipeline_refuse(p, "[Pipeline]", "the music came out empty");
        }
        chunk_sizes[i] = nar_window(context, prefixes[i].size());   // HERESY 2509: said once, the budget reads it too
        if (r.nar_ladder) {                           // HERESY 1768: even pieces of about 20 s, room for their windows' 2 s either side
            const int piece = yue2_ladder_piece(T_lat, chunk_sizes[i]);   // HERESY 2851: capped to the window less both margins
            if (piece > 0) {
                chunk_sizes[i] = piece;
                lad_margin[i]  = YUE2_LADDER_MARGIN;
            }
        } else if (T_lat > chunk_sizes[i] && seam_on() && seam_env("YUE2_T_SEAM", 1)) {   // HERESY 2352: even pieces whose windows hear the margin past an inner edge
            const int window = chunk_sizes[i], margin = seam_env("YUE2_T_MARGIN", YUE2_SEAM_MARGIN);
            for (int n = 2; margin > 0 && 4 * margin < window; n++) {
                const int even = (T_lat + n - 1) / n;
                if (even + (n > 2 ? 2 : 1) * margin <= window) {
                    chunk_sizes[i] = n == 2 && !seam_env("YUE2_T_EVEN", 1) ? window - margin : even;
                    seam_margin[i] = margin;
                    break;
                }
            }
        }
        if (chunk_sizes[i] < 1) {
            return pipeline_refuse(p, "[Pipeline]", "the prompt and score take " + std::to_string(prefixes[i].size()) + " tokens and leave the sound no room in the context of " + std::to_string(context));
        }
        for (int j = 0; j < M; j++) {
            Yue2Song & song = (*songs)[(size_t) i * M + j];
            song.score      = scores[i];
            song.score_warning = score_warn[i];   // HERESY 2433
            song.vocal_moved   = sung[i].vocal_moved;   // HERESY 3499
            song.sung_style    = sung[i].style;
            song.sung_lyrics   = sung[i].lyrics;
            song.sung_cot      = sung[i].cot;
            song.planned_here  = planned;         // HERESY 3108
            song.plan_retried  = plan_tries[i];
            song.plan_seed     = plan_seeds[i];
            song.T_lat      = T_lat;
            // HERESY 2831: a floor at the cap never let the song end, so neither the window nor the song ended it: window_held is said only
            // of a song free to end before the window (2509), and floor_bound of one held there by a cap the request did not set (the window,
            // the context); the length asked below the floor is the fuse's own rule (1088), said in the log only
            if (window_bound && codes[i].truncated && !codes[i].floor_bound) {   // HERESY 2509: the window, not the song, ended it
                song.window_held = (double) T_lat / YUE2_FRAME_RATE;
            }
            if (!replay && codes[i].floor_bound && (window_bound || codes[i].context_cut)) {
                song.floor_bound     = floor_said.floor / (double) YUE2_FRAME_RATE;
                song.floor_bound_cap = (double) T_lat / YUE2_FRAME_RATE;
                song.floor_bound_by  = codes[i].context_cut ? "context" : "window";
            }
            song.floor_lowered_from = floor_said.lowered_from;   // HERESY 2830
            song.floor_lowered_to   = floor_said.lowered_to;
            song.floor_plan         = floor_said.plan;
            song.plan_seconds       = has_score && plan_len[i].seconds > 0.0 ? plan_len[i].seconds : 0.0;
            song.truncated  = truncated[i] || codes[i].truncated;
            song.tokens.reserve(codes[i].tokens.size());
            for (size_t k = 0; k < codes[i].tokens.size(); k++) {
                song.tokens.push_back(codes[i].tokens[k] - YUE2_CODEC_OFFSET);
            }
            // The noise of a variation is drawn once for the whole song, each
            // chunk taking its view
            song.latents.assign((size_t) T_lat * YUE2_LATENT_DIM, 0.0f);
            torch_cpu_randn((uint64_t) (r.seed + j), song.latents.data(), (int64_t) song.latents.size());
        }
    }

    // A generated song spanning several chunks has its first one sealed while
    // the AR half still holds the GPU: the set carries the whole stream, the
    // end token takes the row that closes the chunk
    if (!replay && !sliders_used && !r.nar_ladder) {   // HERESY 1768: a ladder reads each window again, nothing to seal
        for (int i = 0; i < B; i++) {
            if ((int) codes[i].tokens.size() > chunk_sizes[i]) {
                int end = YUE2_MUSIC_END;
                // HERESY 2352: the first window closes past its piece by the margin
                const int first = std::min((int) codes[i].tokens.size(), chunk_sizes[i] + seam_margin[i]);
                qw3lm_kv_trim(&p->kv, i, (int) prefixes[i].size() + first);
                if (!qw3lm_forward(lm, &p->kv, &end, 1, i, probe.data(), row0, rows)) {   // HERESY 2090
                    return false;
                }
            }
        }
    }
    lm_hold.reset();

    std::vector<float> block;
    DebugDumper        quiet;
    debug_init(&quiet, nullptr);

    // The NAR stays resident across songs and chunks, and steps aside for
    // the prefill of a chunk
    std::optional<ModelHandle> nar_hold;
    Yue2NAR *                  nar = nullptr;
    // HERESY 3121: the sound half reads set i for song i, rows [0, ar_len) of a chunk (the prefix, the chunk's codes, the end token: no more
    // than the prefix, the song and its end, within the context), and writes none; a chunk past the first is prefilled into the same set
    // from its prefix. So it keeps sets 0..B-1 with those rows, as they are; the guidance's sets (B and up) and the rows past the longest
    // song go back to the card before it. A replay, which ran no music stage, gets its one set here
    long long sound_rows = 1;
    for (int i = 0; i < B; i++) {
        sound_rows = std::max(sound_rows, std::min((long long) prefixes[i].size() + (long long) codes[i].tokens.size() + 1, (long long) context));
    }
    if (!qw3lm_kv_keep(&p->kv, B, sound_rows)) {
        p->last_error = "the music's cache could not be kept for the sound half" +
                        (g_qw3lm_kv_error.empty() ? std::string() : ": " + g_qw3lm_kv_error);   // HERESY 3467
        return false;
    }
    Timer sound_timer;                               // HERESY 1399
    for (int i = 0; i < B; i++) {
        const int prefix_len = (int) prefixes[i].size();
        const int chunk_size = chunk_sizes[i];
        const int T_lat      = (int) codes[i].tokens.size();
        int       chunks     = (T_lat + chunk_size - 1) / chunk_size;
        fprintf(stderr, "[NAR] Song %d: %d frames (%.1f s), prefix %d, %d chunk%s of %d, %d variation%s\n", i, T_lat,
                (float) T_lat / (float) YUE2_FRAME_RATE, prefix_len, chunks, chunks > 1 ? "s" : "", chunk_size, M,
                M > 1 ? "s" : "");
        // HERESY 1768: the ladder: a piece's window hears YUE2_LADDER_MARGIN codes past its end and before its start; neighbours meet in a
        // crossfade of their latents half a margin either side of their common edge. The noise stays in the latents until every piece is solved.
        // HERESY 2352: a song past one window joins its pieces the same way, with the seam's margin and crossfade; its first window is sealed
        const bool seam  = !r.nar_ladder && seam_margin[i] > 0 && chunks > 1;
        const bool lad   = (lad_margin[i] > 0 || seam) && chunks > 1;   // HERESY 2851: a song the ladder cannot fit is solved in plain pieces
        const int  lad_m = !lad ? 0 : (seam ? seam_margin[i] : lad_margin[i]);
        const int  lad_x = !seam ? YUE2_LADDER_MARGIN / 2 : std::max(1, std::min(lad_m, seam_env("YUE2_T_XFADE", YUE2_SEAM_XFADE)));
        std::vector<std::vector<float>> lad_acc(lad ? M : 0, std::vector<float>(lad ? (size_t) T_lat * YUE2_LATENT_DIM : 0, 0.0f));
        std::vector<std::vector<float>> seam_prev(seam ? M : 0);   // HERESY 2352: the window before, where it overlaps the next one, to say how they agree
        int                             seam_prev_at = 0;
        if (seam) {
            fprintf(stderr, "[NAR] seam: %d pieces of %d frames, each window hearing %d past an inner edge, joined over %d\n", chunks, chunk_size,
                    lad_m, 2 * lad_x);
        } else if (lad) {
            fprintf(stderr, "[NAR] ladder: %d pieces of %d frames, each hearing %d past its edges, joined over %d\n", chunks, chunk_size, lad_m, 2 * lad_x);
        }
        for (int start = 0; start < T_lat; start += chunk_size) {
            Timer chunk_timer;
            const int nf     = T_lat - start < chunk_size ? T_lat - start : chunk_size;   // the piece's own frames
            const int ws     = lad ? std::max(0, start - lad_m) : start;                  // HERESY 1768: the window it is solved over
            int       frames = lad ? std::min(T_lat, start + nf + lad_m) - ws : nf;
            int       ar_len = prefix_len + frames + 1;

            // The chunk sequence is the prefix, the codes of the chunk and the
            // end token. Its head already sits in the set, the whole prefix
            // from the second chunk on and the sealed sequence of a generated
            // song for the first one, so only the tail is forwarded and its
            // logits go nowhere.
            std::vector<int> sequence = prefixes[i];
            sequence.insert(sequence.end(), codes[i].tokens.begin() + ws, codes[i].tokens.begin() + ws + frames);
            sequence.push_back(YUE2_MUSIC_END);
            // With sliders the cache the AR decode left carries their steer, so
            // the first chunk re-prefills the whole sequence without them
            const int kept = start > 0 ? prefix_len : ((replay || sliders_used || (lad && !seam)) ? 0 : ar_len);   // 1768: a ladder reads its first window again (2352: a seam's is sealed)
            if (kept < ar_len) {
                nar_hold.reset();
                nar                = nullptr;
                Qwen3LM * lm_chunk = require_lm(p, ar_adapters);
                if (!lm_chunk) {
                    return false;
                }
                ModelHandle lm_chunk_hold(p->store, lm_chunk);
                {   // HERESY 1447: the music half reads the chunk again with its LoRAs' waves at the chunk's middle
                    const int   sp  = lora_span > 0 ? lora_span : T_lat;
                    const float mid = ((float) ws + 0.5f * (float) frames) / (float) sp;
                    lora_rt_at(&p->lora_rt[0], mid > 1.0f ? 1.0f : mid, false, "the music half reads a chunk again at");
                }
                qw3lm_kv_trim(&p->kv, i, kept);
                if (!qw3lm_forward(lm_chunk, &p->kv, sequence.data() + kept, ar_len - kept, i, probe.data(), row0, rows)) {   // HERESY 2090
                    return false;
                }
            }
            if (!nar) {
                nar = require_nar(p, nar_adapters);
                if (!nar) {
                    return false;
                }
                nar_hold.emplace(p->store, nar);
            }
            lora_rt_frames(&p->lora_rt[1], ws, frames, lora_span > 0 ? lora_span : T_lat);   // HERESY 1447: frame by frame

            // The first chunk of the first song feeds the cossim harness: the
            // sequence the latent block attends to, then the solver probes
            const DebugDumper * dbg = i == 0 && start == 0 ? &p->dumper : &quiet;
            if (dbg->enabled) {
                std::vector<float> ids = debug_ids(sequence);
                debug_dump_1d(dbg, "ar_ids", ids.data(), (int) ids.size());
            }

            // The M variations of the chunk solve side by side
            size_t span = (size_t) frames * YUE2_LATENT_DIM;
            block.resize(span * M);
            for (int j = 0; j < M; j++) {
                memcpy(block.data() + span * j,
                       (*songs)[(size_t) i * M + j].latents.data() + (size_t) ws * YUE2_LATENT_DIM,
                       span * sizeof(float));
            }
            // HERESY 1039: the attention of one pass holds heads x variations x frames x keys elements;
            // past 2^31 a CUDA kernel indexes out of bounds ("illegal memory access") and the whole
            // server aborts. Measured: a 4:35 song (prefix 9415) died with 2 variations and rendered
            // with 1. The variations are solved in groups small enough for one pass; each draws on
            // its own noise and the same cache, so the result is the one a single pass would give.
            // keys: the cached sequence plus the chunk's own latents, padded (measured boundary: 1 variation
            // of 6874 frames over ar_len 16290 rendered, 2 overflowed)
            const double per_variation = (double) nar->cfg.n_heads * (double) frames * (double) (ar_len + frames + 256);
            int          group         = (int) std::max(1.0, std::floor(2147483647.0 / per_variation));
            if (group > M) {
                group = M;
            }
            if (group < M) {
                fprintf(stderr, "[NAR] Song %d chunk %d: %d variations solved %d at a time (one pass would overflow)\n", i,
                        start / chunk_size + 1, M, group);
            }
            for (int g0 = 0; g0 < M; g0 += group) {
                int gm = std::min(group, M - g0);
                if (!nar_solve(nar, &p->kv, block.data() + span * (size_t) g0, frames, gm, ar_len, i, r.steps, dbg,
                               cancelled, cancel_data, r.solver)) {
                    // HERESY 1169: out of memory with several at once: one at a time, before the run gives up
                    bool ok = false;
                    if (gm > 1 && !g_nar_error.empty()) {
                        fprintf(stderr, "[NAR] Song %d: %d variations did not fit at once; one at a time\n", i, gm);
                        g_nar_error.clear();
                        ok = true;
                        for (int j = 0; j < gm && ok; j++) {
                            ok = nar_solve(nar, &p->kv, block.data() + span * (size_t) (g0 + j), frames, 1, ar_len, i, r.steps,
                                           dbg, cancelled, cancel_data, r.solver);
                        }
                    }
                    if (!ok) {
                        if (!g_nar_error.empty()) {
                            p->last_error = g_nar_error;
                        }
                        return false;
                    }
                }
            }
#ifdef YUE2_SEAM_TEST
            if (getenv("YUE2_T_DUMP") && *getenv("YUE2_T_DUMP")) {   // the test's look at every window as solved, the first variation
                char path[1024];
                snprintf(path, sizeof(path), "%s/song%d_window%d_%d_%d.f32", getenv("YUE2_T_DUMP"), i, start / chunk_size, ws, frames);
                if (FILE * f = fopen(path, "wb")) {
                    fwrite(block.data(), sizeof(float), span, f);
                    fclose(f);
                }
            }
#endif
            if (seam) {   // HERESY 2352: how the two windows agree where they overlap: the cosine of their latents and the ratio of their sizes
                const int ov0 = start - lad_m, ov1 = std::min(T_lat, start + lad_m);
                for (int j = 0; start > 0 && j < M; j++) {
                    double dot = 0.0, aa = 0.0, bb = 0.0;
                    for (int t = ov0; t < ov1; t++) {
                        const float * a = seam_prev[j].data() + (size_t) (t - seam_prev_at) * YUE2_LATENT_DIM;
                        const float * b = block.data() + span * j + (size_t) (t - ws) * YUE2_LATENT_DIM;
                        for (int d = 0; d < YUE2_LATENT_DIM; d++) {
                            dot += (double) a[d] * b[d];
                            aa += (double) a[d] * a[d];
                            bb += (double) b[d] * b[d];
                        }
                    }
                    fprintf(stderr, "[NAR] Song %d variation %d: the seam at frame %d (%.1f s): its windows agree at cos %.3f over %d frames, sizes %+.2f dB\n",
                            i, j, start, (float) start / (float) YUE2_FRAME_RATE, dot / std::sqrt(aa * bb + 1e-30), ov1 - ov0,
                            10.0 * std::log10((bb + 1e-30) / (aa + 1e-30)));
                }
                const int nx0 = start + nf - lad_m, nx1 = std::min(T_lat, start + nf + lad_m);
                for (int j = 0; nx1 > nx0 && start + nf < T_lat && j < M; j++) {
                    seam_prev[j].assign(block.data() + span * j + (size_t) (nx0 - ws) * YUE2_LATENT_DIM,
                                        block.data() + span * j + (size_t) (nx1 - ws) * YUE2_LATENT_DIM);
                }
                seam_prev_at = nx0;
            }
            for (int j = 0; j < M; j++) {
                if (!lad) {
                    memcpy((*songs)[(size_t) i * M + j].latents.data() + (size_t) start * YUE2_LATENT_DIM,
                           block.data() + span * j, span * sizeof(float));
                    continue;
                }
                // HERESY 1768: complementary half-cosines centred on the piece's own edges, inside both neighbours' windows
                auto ramp = [](float u) { u = u < 0.0f ? 0.0f : (u > 1.0f ? 1.0f : u); return 0.5f - 0.5f * cosf(3.14159265f * u); };
                for (int t = ws; t < ws + frames; t++) {
                    const float up   = start == 0 ? 1.0f : ramp((float) (t - (start - lad_x)) / (float) (2 * lad_x));
                    const float down = start + nf >= T_lat ? 1.0f : 1.0f - ramp((float) (t - (start + nf - lad_x)) / (float) (2 * lad_x));
                    const float w    = up * down;
                    if (w <= 0.0f) {
                        continue;
                    }
                    float *       dst = lad_acc[j].data() + (size_t) t * YUE2_LATENT_DIM;
                    const float * src = block.data() + span * j + (size_t) (t - ws) * YUE2_LATENT_DIM;
                    for (int d = 0; d < YUE2_LATENT_DIM; d++) {
                        dst[d] += w * src[d];
                    }
                }
            }
            fprintf(stderr, "[NAR] Song %d chunk %d/%d: %d frames, cache %d rows, %d forwarded, %.1f s\n", i,
                    start / chunk_size + 1, chunks, frames, ar_len, ar_len - kept, chunk_timer.ms() / 1000.0);
        }
        if (lad) {                                    // HERESY 1768: the blend in place of the noise, once every piece is solved
            for (int j = 0; j < M; j++) {
                memcpy((*songs)[(size_t) i * M + j].latents.data(), lad_acc[j].data(), lad_acc[j].size() * sizeof(float));
            }
        }
    }

    nar_hold.reset();
    sound_seconds = sound_timer.ms() / 1000.0;      // HERESY 1399
    // HERESY 3121: the decoder reads no cache: it leaves the card before the decoder loads, whatever the policy keeps (it stood through the
    // decode before: «Out of GPU memory for decoding the sound: 0.0 of 15.9 GB free» under three sets); the next run allocates its own
    if (p->kv.buf) {
        fprintf(stderr, "[LM-KV] Released %d sets (%.1f MB) before the decoder, which reads none\n", p->kv.n_sets,
                (double) qw3lm_kv_held(&p->kv) / (1024 * 1024));
        qw3lm_kv_free(&p->kv);
    }
    VAEGGML * vae = require_vae(p, vae_path);
    if (!vae) {
        return false;
    }
    ModelHandle vae_hold(p->store, vae);
    for (size_t t = 0; t < songs->size(); t++) {
        Yue2Song & song = (*songs)[t];
        fprintf(stderr, "[VAE] Track %zu/%zu: song %zu variation %zu\n", t + 1, songs->size(), t / M, t % M);
        int        max_T_audio = song.T_lat * YUE2_HOP;   // ours (the 1603 merge took the upstream line into pipeline_decode)
        song.audio.assign((size_t) 2 * max_T_audio, 0.0f);
        Timer vae_timer;                             // HERESY 1399
        song.T_audio = vae_ggml_decode_tiled(vae, song.latents.data(), song.T_lat, song.audio.data(), max_T_audio,
                                             p->params.vae_core, p->params.vae_halo, cancelled, cancel_data);
        if (song.T_audio < 0) {
            if (!g_vae_error.empty()) {
                p->last_error = g_vae_error;   // HERESY 1169
            }
            return false;
        }
        song.audio.resize((size_t) 2 * song.T_audio);
        song.vae_seconds     = vae_timer.ms() / 1000.0;   // HERESY 1399: the medcard's stages
        song.score_tokens    = score_tokens[t / M];
        song.score_seconds   = score_seconds;
        song.music_tokens    = replay ? 0 : song.T_lat - music_kept;
        song.music_kept      = music_kept;
        song.music_replayed  = replay;
        song.music_seconds   = music_seconds;
        song.guidance        = guidance;
        song.lyrics_guidance = lyrics_guidance;
        song.sound_seconds   = sound_seconds;
        if (!p->kv_fit.said.empty()) {   // HERESY 3121: what the fit check changed, with the cache and the streams the music ran
            song.kv_fit         = p->kv_fit.said;
            song.kv_fit_cache   = ggml_type_name(p->kv.type);
            song.kv_fit_streams = !continued && split ? 3 : guidance != 1.0f ? 2 : 1;
        }
        if (t == 0 && p->dumper.enabled) {
            // Interleaved [T_audio, 2] like the torch reference dump
            std::vector<float> interleaved((size_t) 2 * song.T_audio);
            for (int k = 0; k < song.T_audio; k++) {
                interleaved[(size_t) 2 * k]     = song.audio[(size_t) k];
                interleaved[(size_t) 2 * k + 1] = song.audio[(size_t) song.T_audio + k];
            }
            debug_dump_2d(&p->dumper, "vae_audio", interleaved.data(), song.T_audio, 2);
        }
    }

    float seconds = 0.0f;
    for (size_t t = 0; t < songs->size(); t++) {
        seconds += (float) (*songs)[t].T_audio / (float) YUE2_SAMPLE_RATE;
    }
    fprintf(stderr, "[Pipeline] Done: %zu tracks, %.1f s of audio in %.1f s (%.1fx realtime)\n", songs->size(), seconds,
            total_timer.ms() / 1000.0, seconds / (float) (total_timer.ms() / 1000.0));
    return true;
}

// HERESY 1168 (Viktor 07.10.2026: «должны лишь готовые латенты за 5-7 секунд декодироваться»): a take's kept acoustic
// latents made into sound again by another decoder: no music stage, no sound stage, the VAE alone
static bool pipeline_decode_latents(Yue2Pipeline * p, const std::string & vae_name, Yue2Song * song,
                                    bool (*cancelled)(void *) = nullptr, void * cancel_data = nullptr) {
    std::string vae_path;
    if (!pipeline_vae_path(p, vae_name, &vae_path)) {
        p->last_error = "unknown decoder '" + vae_name + "'";
        return false;
    }
    VAEGGML * vae = require_vae(p, vae_path);
    if (!vae) {
        p->last_error = "the decoder could not be loaded";
        return false;
    }
    ModelHandle vae_hold(p->store, vae);
    int max_T_audio = song->T_lat * YUE2_HOP;
    fprintf(stderr, "[VAE] Kept latents: %d frames, decoded again by %s\n", song->T_lat,
            vae_name.empty() ? "the default decoder" : vae_name.c_str());
    song->audio.assign((size_t) 2 * max_T_audio, 0.0f);
    g_vae_error.clear();   // HERESY 1169
    song->T_audio = vae_ggml_decode_tiled(vae, song->latents.data(), song->T_lat, song->audio.data(), max_T_audio,
                                          p->params.vae_core, p->params.vae_halo, cancelled, cancel_data);
    if (song->T_audio < 0) {
        if (!g_vae_error.empty()) {
            p->last_error = g_vae_error;
        }
        return false;
    }
    song->audio.resize((size_t) 2 * song->T_audio);
    return true;
}
