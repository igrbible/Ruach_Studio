#pragma once
// sheetsage.h: SheetSage2 audio to score transcriber
//
// A head on MERT-v2-FullSong. Its GGUF holds the LoRA factors of the MERT
// attention projections, merged at load into the MERT GGUF found beside it,
// the layer mix, the encoder projection and a BART decoder. MERT encodes the
// audio, a softmax mix of its 25 states is projected to the decoder width,
// then the decoder writes symbolic tokens greedily under the grammar of the
// vocabulary. The events become an ABC score in notation.h.
//
// The window is fixed: every input is padded with silence to 300 s like the
// reference does, the global response norm of the frontend spans the whole
// window and would move with the padding otherwise.

#include "engine-fail.h"
#include "backend.h"
#include "debug.h"
#include "gguf-weights.h"
#include "graph-arena.h"
#include "mert.h"
#include "notation.h"
#include "sheetsage-refined.h"
#include "timer.h"
#include "weight-ctx.h"
#include "yyjson.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>

#define SS2_MAX_DEC     6
#define SS2_GRAPH_NODES 16384

struct SS2Config {
    int   d_model, d_inter, n_dec, n_dec_heads, vocab, max_out;
    float window_seconds;
    int   time_hz;
    float lora_scale;  // alpha / rank of the MERT LoRA
};

// The symbolic vocabulary, from the tokenizer tables of the GGUF: ranges by
// kind, and the label lists of the kinds that are not a plain index
struct SS2Tokenizer {
    int n_tokens, pad, sos, eos, out;
    int prompt0, prompt1, shift0, shift1, time0, time1, meter0, meter1, eighth0, eighth1, structure0, structure1, key0,
        key1, majmin0, majmin1, chord0, chord1, pitch0, pitch1, duration0, duration1;
    // HERESY 2328: the blocks SheetSage2-Refined appends (a chord's bass, root x quality, keys with modes), -1 without
    int bass0 = -1, detail0 = -1, keymode0 = -1;
    std::vector<std::string> prompts, structures, majmin_chords, chords, chords_abc, keys, keys_abc;
    std::vector<int>         meter_num, meter_den, duration_templates;
    std::vector<float>       duration_boundaries;
    NotTables                tables;  // chord and key labels -> ABC spelling
};

struct SS2DecLayer {
    struct ggml_tensor *sa_q_w, *sa_q_b, *sa_k_w, *sa_k_b, *sa_v_w, *sa_v_b, *sa_o_w, *sa_o_b, *sa_ln_w, *sa_ln_b;
    struct ggml_tensor *ca_q_w, *ca_q_b, *ca_k_w, *ca_k_b, *ca_v_w, *ca_v_b, *ca_o_w, *ca_o_b, *ca_ln_w, *ca_ln_b;
    struct ggml_tensor *fc1_w, *fc1_b, *fc2_w, *fc2_b, *final_ln_w, *final_ln_b;
};

struct SheetSage2 {
    SS2Config    cfg;
    SS2Tokenizer tok;

    Mert        mert;  // with the LoRA merged
    SS2DecLayer dec[SS2_MAX_DEC];

    struct ggml_tensor * layer_weight;     // [n_layers + 1]
    struct ggml_tensor * proj_w, *proj_b;  // [hidden, d_model], [d_model]
    struct ggml_tensor * embed;            // [d_model, vocab], the output projection too
    struct ggml_tensor * positions;        // [d_model, max_out + 2], row p + 2 is position p
    struct ggml_tensor * emb_ln_w, *emb_ln_b;

    WeightCtx            wctx;
    ggml_backend_t       backend;
    ggml_backend_t       cpu_backend;
    ggml_backend_sched_t sched;
    bool                 use_flash_attn;
    GraphArena           arena;

    // HERESY 2328: SheetSage2-Refined, its decoder from the overlay in place of SheetSage2's, its frame heads on the CPU
    bool      refined = false;
    bool      rope_bf16 = false;  // MERT's rotary angles rounded to bfloat16 as SheetSage2 learnt them (Refined always)
    SS2RHeads rh;
    SS2RVocab rv;
};

// json helpers on a parsed document

static int ss2_json_int(yyjson_val * obj, const char * key) {
    yyjson_val * v = yyjson_obj_get(obj, key);
    if (!v || !yyjson_is_num(v)) {
        fprintf(stderr, "[SheetSage] FATAL: config key %s missing\n", key);
        engine_fail(std::string("config key ") + key + " missing");
    }
    return (int) yyjson_get_num(v);
}

static float ss2_json_float(yyjson_val * obj, const char * key) {
    yyjson_val * v = yyjson_obj_get(obj, key);
    if (!v || !yyjson_is_num(v)) {
        fprintf(stderr, "[SheetSage] FATAL: config key %s missing\n", key);
        engine_fail(std::string("config key ") + key + " missing");
    }
    return (float) yyjson_get_num(v);
}

static yyjson_val * ss2_json_arr(yyjson_val * obj, const char * key) {
    yyjson_val * v = yyjson_obj_get(obj, key);
    if (!v || !yyjson_is_arr(v)) {
        fprintf(stderr, "[SheetSage] FATAL: config key %s missing\n", key);
        engine_fail(std::string("config key ") + key + " missing");
    }
    return v;
}

static void ss2_json_strings(yyjson_val * obj, const char * key, std::vector<std::string> * out) {
    yyjson_val * arr = ss2_json_arr(obj, key);
    size_t       idx, max;
    yyjson_val * v;
    yyjson_arr_foreach(arr, idx, max, v) {
        out->push_back(yyjson_get_str(v));
    }
}

// The head config, and the repo name of the base model it is built on
static void ss2_load_config(SheetSage2 * m, const char * json, std::string * base_model) {
    yyjson_doc * doc = yyjson_read(json, strlen(json), 0);
    if (!doc) {
        fprintf(stderr, "[SheetSage] FATAL: malformed config json\n");
        engine_fail("malformed config json");
    }
    yyjson_val * root        = yyjson_doc_get_root(doc);
    SS2Config &  c           = m->cfg;
    c.d_model                = ss2_json_int(root, "hidden_size");
    c.d_inter                = ss2_json_int(root, "intermediate_size");
    c.n_dec                  = ss2_json_int(root, "decoder_layers");
    c.n_dec_heads            = ss2_json_int(root, "num_attention_heads");
    c.vocab                  = ss2_json_int(root, "vocab_size");
    c.max_out                = ss2_json_int(root, "max_output_seq_len");
    c.window_seconds         = ss2_json_float(root, "input_audio_length");
    c.time_hz                = ss2_json_int(root, "time_hz");
    c.lora_scale             = ss2_json_float(root, "lora_alpha") / ss2_json_float(root, "lora_rank");
    int          sample_rate = ss2_json_int(root, "sampling_rate");
    yyjson_val * base        = yyjson_obj_get(root, "base_model_name_or_path");
    *base_model              = base && yyjson_is_str(base) ? yyjson_get_str(base) : "";
    yyjson_doc_free(doc);
    if (c.n_dec > SS2_MAX_DEC || sample_rate != MERT_SAMPLE_RATE || base_model->empty()) {
        fprintf(stderr, "[SheetSage] FATAL: unsupported config\n");
        engine_fail("unsupported config");
    }
}

static void ss2_load_tokenizer(SheetSage2 * m, const char * json) {
    yyjson_doc * doc = yyjson_read(json, strlen(json), 0);
    if (!doc) {
        fprintf(stderr, "[SheetSage] FATAL: malformed tokenizer json\n");
        engine_fail("malformed tokenizer json");
    }
    yyjson_val *   root = yyjson_doc_get_root(doc);
    SS2Tokenizer & t    = m->tok;
    t.n_tokens          = ss2_json_int(root, "n_tokens");
    t.pad               = ss2_json_int(root, "pad");
    t.sos               = ss2_json_int(root, "sos");
    t.eos               = ss2_json_int(root, "eos");
    t.out               = ss2_json_int(root, "out");
    yyjson_val * ranges = yyjson_obj_get(root, "ranges");

    struct {
        const char * kind;
        int *        start;
        int *        end;
    } kinds[] = {
        { "prompt",          &t.prompt0,    &t.prompt1    },
        { "subbeat_shift",   &t.shift0,     &t.shift1     },
        { "time",            &t.time0,      &t.time1      },
        { "meter",           &t.meter0,     &t.meter1     },
        { "eighth_position", &t.eighth0,    &t.eighth1    },
        { "structure",       &t.structure0, &t.structure1 },
        { "key",             &t.key0,       &t.key1       },
        { "majmin_chord",    &t.majmin0,    &t.majmin1    },
        { "full_chord",      &t.chord0,     &t.chord1     },
        { "pitch",           &t.pitch0,     &t.pitch1     },
        { "duration",        &t.duration0,  &t.duration1  },
    };

    for (auto & k : kinds) {
        yyjson_val * r = ss2_json_arr(ranges, k.kind);
        *k.start       = (int) yyjson_get_num(yyjson_arr_get(r, 0));
        *k.end         = (int) yyjson_get_num(yyjson_arr_get(r, 1));
    }
    ss2_json_strings(root, "prompts", &t.prompts);
    ss2_json_strings(root, "structures", &t.structures);
    ss2_json_strings(root, "majmin_chords", &t.majmin_chords);
    ss2_json_strings(root, "full_chords", &t.chords);
    ss2_json_strings(root, "full_chords_abc", &t.chords_abc);
    ss2_json_strings(root, "keys", &t.keys);
    ss2_json_strings(root, "keys_abc", &t.keys_abc);
    for (size_t i = 0; i < t.chords.size(); i++) {
        t.tables.chord_abc[t.chords[i]] = t.chords_abc[i];
    }
    for (size_t i = 0; i < t.keys.size(); i++) {
        t.tables.key_abc[t.keys[i]] = t.keys_abc[i];
    }
    yyjson_val * meters = ss2_json_arr(root, "meters");
    size_t       idx, max;
    yyjson_val * v;
    yyjson_arr_foreach(meters, idx, max, v) {
        t.meter_num.push_back((int) yyjson_get_num(yyjson_arr_get(v, 0)));
        t.meter_den.push_back((int) yyjson_get_num(yyjson_arr_get(v, 1)));
    }
    yyjson_arr_foreach(ss2_json_arr(root, "duration_templates"), idx, max, v) {
        t.duration_templates.push_back((int) yyjson_get_num(v));
    }
    yyjson_arr_foreach(ss2_json_arr(root, "duration_boundaries"), idx, max, v) {
        t.duration_boundaries.push_back((float) yyjson_get_num(v));
    }
    yyjson_doc_free(doc);
}

// weights, in the type the GGUF holds: F32 for the kernels, norms, tables
// and positions, the quant of the file for the linear projections
static void ss2_load_dec_layer(WeightCtx * w, const GGUFModel & gf, SS2DecLayer * l, const std::string & p) {
    l->sa_q_w     = gf_load_tensor(w, gf, p + ".self_attn.q_proj.weight");
    l->sa_q_b     = gf_load_tensor(w, gf, p + ".self_attn.q_proj.bias");
    l->sa_k_w     = gf_load_tensor(w, gf, p + ".self_attn.k_proj.weight");
    l->sa_k_b     = gf_load_tensor(w, gf, p + ".self_attn.k_proj.bias");
    l->sa_v_w     = gf_load_tensor(w, gf, p + ".self_attn.v_proj.weight");
    l->sa_v_b     = gf_load_tensor(w, gf, p + ".self_attn.v_proj.bias");
    l->sa_o_w     = gf_load_tensor(w, gf, p + ".self_attn.out_proj.weight");
    l->sa_o_b     = gf_load_tensor(w, gf, p + ".self_attn.out_proj.bias");
    l->sa_ln_w    = gf_load_tensor(w, gf, p + ".self_attn_layer_norm.weight");
    l->sa_ln_b    = gf_load_tensor(w, gf, p + ".self_attn_layer_norm.bias");
    l->ca_q_w     = gf_load_tensor(w, gf, p + ".encoder_attn.q_proj.weight");
    l->ca_q_b     = gf_load_tensor(w, gf, p + ".encoder_attn.q_proj.bias");
    l->ca_k_w     = gf_load_tensor(w, gf, p + ".encoder_attn.k_proj.weight");
    l->ca_k_b     = gf_load_tensor(w, gf, p + ".encoder_attn.k_proj.bias");
    l->ca_v_w     = gf_load_tensor(w, gf, p + ".encoder_attn.v_proj.weight");
    l->ca_v_b     = gf_load_tensor(w, gf, p + ".encoder_attn.v_proj.bias");
    l->ca_o_w     = gf_load_tensor(w, gf, p + ".encoder_attn.out_proj.weight");
    l->ca_o_b     = gf_load_tensor(w, gf, p + ".encoder_attn.out_proj.bias");
    l->ca_ln_w    = gf_load_tensor(w, gf, p + ".encoder_attn_layer_norm.weight");
    l->ca_ln_b    = gf_load_tensor(w, gf, p + ".encoder_attn_layer_norm.bias");
    l->fc1_w      = gf_load_tensor(w, gf, p + ".fc1.weight");
    l->fc1_b      = gf_load_tensor(w, gf, p + ".fc1.bias");
    l->fc2_w      = gf_load_tensor(w, gf, p + ".fc2.weight");
    l->fc2_b      = gf_load_tensor(w, gf, p + ".fc2.bias");
    l->final_ln_w = gf_load_tensor(w, gf, p + ".final_layer_norm.weight");
    l->final_ln_b = gf_load_tensor(w, gf, p + ".final_layer_norm.bias");
}

// HERESY 2328: a decoder layer of SheetSage2-Refined's overlay, the same BART layer under the converter's names
static void ss2r_load_dec_layer(WeightCtx * w, const GGUFModel & gf, SS2DecLayer * l, const std::string & p) {
    l->sa_q_w     = gf_load_tensor(w, gf, p + ".self_attn_q.weight");
    l->sa_q_b     = gf_load_tensor(w, gf, p + ".self_attn_q.bias");
    l->sa_k_w     = gf_load_tensor(w, gf, p + ".self_attn_k.weight");
    l->sa_k_b     = gf_load_tensor(w, gf, p + ".self_attn_k.bias");
    l->sa_v_w     = gf_load_tensor(w, gf, p + ".self_attn_v.weight");
    l->sa_v_b     = gf_load_tensor(w, gf, p + ".self_attn_v.bias");
    l->sa_o_w     = gf_load_tensor(w, gf, p + ".self_attn_output.weight");
    l->sa_o_b     = gf_load_tensor(w, gf, p + ".self_attn_output.bias");
    l->sa_ln_w    = gf_load_tensor(w, gf, p + ".self_attn_norm.weight");
    l->sa_ln_b    = gf_load_tensor(w, gf, p + ".self_attn_norm.bias");
    l->ca_q_w     = gf_load_tensor(w, gf, p + ".cross_attn_q.weight");
    l->ca_q_b     = gf_load_tensor(w, gf, p + ".cross_attn_q.bias");
    l->ca_k_w     = gf_load_tensor(w, gf, p + ".cross_attn_k.weight");
    l->ca_k_b     = gf_load_tensor(w, gf, p + ".cross_attn_k.bias");
    l->ca_v_w     = gf_load_tensor(w, gf, p + ".cross_attn_v.weight");
    l->ca_v_b     = gf_load_tensor(w, gf, p + ".cross_attn_v.bias");
    l->ca_o_w     = gf_load_tensor(w, gf, p + ".cross_attn_output.weight");
    l->ca_o_b     = gf_load_tensor(w, gf, p + ".cross_attn_output.bias");
    l->ca_ln_w    = gf_load_tensor(w, gf, p + ".cross_attn_norm.weight");
    l->ca_ln_b    = gf_load_tensor(w, gf, p + ".cross_attn_norm.bias");
    l->fc1_w      = gf_load_tensor(w, gf, p + ".ffn_up.weight");
    l->fc1_b      = gf_load_tensor(w, gf, p + ".ffn_up.bias");
    l->fc2_w      = gf_load_tensor(w, gf, p + ".ffn_down.weight");
    l->fc2_b      = gf_load_tensor(w, gf, p + ".ffn_down.bias");
    l->final_ln_w = gf_load_tensor(w, gf, p + ".final_norm.weight");
    l->final_ln_b = gf_load_tensor(w, gf, p + ".final_norm.bias");
}

// HERESY 2328: the SheetSage2 GGUF an overlay sits on, beside it: YUE2_SS2R_BASE names one, else F32 first (the heads
// learnt on the encoder in float32), then Q8_0
static std::string ss2r_base_beside(const char * overlay) {
    const char * env = getenv("YUE2_SS2R_BASE");
    if (env && *env) {
        return env;
    }
    std::string path(overlay);
    size_t      slash = path.find_last_of("/\\");
    std::string dir   = slash == std::string::npos ? "" : path.substr(0, slash + 1);
    for (const char * name : { "SheetSage2-F32.gguf", "SheetSage2-Q8_0.gguf" }) {
        FILE * f = fopen((dir + name).c_str(), "rb");
        if (f) {
            fclose(f);
            return dir + name;
        }
    }
    return "";
}

// HERESY 2328: the refined vocabulary on top of SheetSage2's: its blocks, the two prompts, the chord and key labels with
// their ABC, and the ranges the grammar and the rescoring read
static bool ss2r_setup(SheetSage2 * m, const GGUFModel & ov) {
    SS2Tokenizer & t = m->tok;
    auto           u = [&](const char * key) {
        int64_t id = gguf_find_key(ov.gguf, key);
        return id < 0 ? -1 : (int) gguf_get_val_u32(ov.gguf, id);
    };
    if (u("sheetsage2r.base.vocab_size") != t.n_tokens || std::string(gf_get_str(ov, "sheetsage2r.base.vocab_fingerprint")) != "5ba3325af0344c7f") {
        fprintf(stderr, "[SheetSage] FATAL: the refined overlay was made for another SheetSage2 vocabulary\n");
        return false;
    }
    t.bass0    = u("sheetsage2r.vocab.block.chord_bass.start");
    t.detail0  = u("sheetsage2r.vocab.block.chord_detail.start");
    t.keymode0 = u("sheetsage2r.vocab.block.key_mode.start");
    int n      = u("sheetsage2r.vocab_size");
    if (t.bass0 != t.n_tokens || u("sheetsage2r.vocab.block.chord_bass.count") != 12 || t.detail0 != t.bass0 + 12 ||
        u("sheetsage2r.vocab.block.chord_detail.count") != SS2R_NO_CHORD + 1 || t.keymode0 != t.detail0 + SS2R_NO_CHORD + 1 ||
        u("sheetsage2r.vocab.block.key_mode.count") != SS2R_NO_KEY + 1 || n <= t.keymode0 + SS2R_NO_KEY) {
        fprintf(stderr, "[SheetSage] FATAL: the refined overlay's vocabulary blocks are not the ones this engine reads\n");
        return false;
    }
    for (size_t i = 0; i < t.meter_num.size(); i++) {  // the rescoring reads a meter's beats and unit from its index
        if (t.meter_num[i] != std::min((int) i / 6 + 1, 32) || t.meter_den[i] != 1 << (i % 6)) {
            fprintf(stderr, "[SheetSage] FATAL: the meter table is not in the order the refined rescoring reads\n");
            return false;
        }
    }
    if (!ss2r_heads_load(ov, &m->rh)) {
        return false;
    }
    m->cfg.vocab = n;
    t.n_tokens   = n;
    t.prompts.resize(8);
    t.prompts.push_back("chord_detail");  // the prompts 8 and 9 of the refined vocabulary
    t.prompts.push_back("key_mode");
    for (int bass = 0; bass < 12; bass++) {
        for (int root = 0; root < 12; root++) {
            for (int q = 0; q < SS2R_QUALITIES; q++) {
                t.tables.chord_abc[ss2r_chord_label(bass, root, q)] = ss2r_chord_abc(m->rh, bass, root, q);
            }
        }
    }
    for (int tonic = 0; tonic < 12; tonic++) {
        for (int mode = 0; mode < SS2R_MODES; mode++) {
            t.tables.key_abc[ss2r_key_label(tonic, mode)] = ss2r_key_abc(tonic, mode);
        }
    }
    SS2RVocab & v = m->rv;
    v             = { t.sos,   t.eos,     t.out,     t.prompt0,    t.shift0,     t.shift1,  t.time0,     t.time1,
                      t.meter0, t.meter1,  t.eighth0, t.eighth1,    t.structure0, t.structure1, t.key0,   t.key1,
                      t.pitch0, t.pitch1,  t.duration0, t.duration1, t.bass0,      t.detail0, t.keymode0, n,
                      m->cfg.time_hz };
    m->refined = true;
    return true;
}

// The LoRA terms of the MERT attention projections: every adapter.<module>
// .lora_A.weight and its lora_B partner land on <module>.weight
static AdapterTerms ss2_lora_terms(const GGUFModel & gf, float scale) {
    AdapterTerms terms;
    for (int64_t i = 0; i < gguf_get_n_tensors(gf.gguf); i++) {
        std::string name   = gguf_get_tensor_name(gf.gguf, i);
        std::string module = name;
        if (!adapter_strip(&module, "adapter.") || !adapter_cut(&module, ".lora_A.weight")) {
            continue;
        }
        std::string                b_name = "adapter." + module + ".lora_B.weight";
        const struct ggml_tensor * a      = ggml_get_tensor(gf.meta, name.c_str());
        const struct ggml_tensor * b      = ggml_get_tensor(gf.meta, b_name.c_str());
        if (!b) {
            fprintf(stderr, "[SheetSage] FATAL: %s missing\n", b_name.c_str());
            engine_fail(b_name + " missing");
        }
        terms[module + ".weight"].push_back({
            ROLE_A,
            { gf_get_data(gf, name.c_str()),   a->type, a->ne[0], a->ne[1] },
            { gf_get_data(gf, b_name.c_str()), b->type, b->ne[0], b->ne[1] },
            0,
            scale
        });
    }
    return terms;
}

// Load the head from its GGUF and MERT from the GGUF beside it, the LoRA
// merged into MERT on the way
static bool ss2_load(SheetSage2 * m, const char * gguf_path) {
    *m           = {};
    GGUFModel gf = {};
    if (!gf_load(&gf, gguf_path)) {
        fprintf(stderr, "[SheetSage] FATAL: cannot load %s\n", gguf_path);
        return false;
    }
    // HERESY 2328: SheetSage2-Refined's overlay holds its decoder and frame heads alone; SheetSage2's own GGUF beside it
    // gives the encoder, the layer mix and the projection
    GGUFModel   ov        = {};
    bool        refined   = std::string(gf_get_str(gf, "general.architecture")) == "sheetsage2r";
    std::string head_path = gguf_path;  // the SheetSage2 GGUF MERT sits beside
    if (refined) {
        ov               = gf;
        gf               = {};
        std::string base = ss2r_base_beside(gguf_path);
        if (base.empty() || !gf_load(&gf, base.c_str())) {
            fprintf(stderr, "[SheetSage] FATAL: %s is SheetSage2-Refined's overlay and wants SheetSage2's GGUF beside it\n", gguf_path);
            gf_close(&ov);
            return false;
        }
        fprintf(stderr, "[SheetSage] SheetSage2-Refined on %s\n", base.c_str());
        head_path = base;
    }
    std::string base_model;
    ss2_load_config(m, gf_get_str(gf, "sheetsage2.config_json"), &base_model);
    ss2_load_tokenizer(m, gf_get_str(gf, "sheetsage2.tokenizer_json"));
    // HERESY 2328: Refined's encoder runs with the bfloat16 rotary angles its reference uses; SheetSage2 itself only when
    // YUE2_SS2_ROPE_BF16=1 asks (its sheets so far were written with the exact ones)
    const char * rope_env = getenv("YUE2_SS2_ROPE_BF16");
    m->rope_bf16          = refined || (rope_env && *rope_env && strcmp(rope_env, "0") != 0);
    if (refined && !ss2r_setup(m, ov)) {
        gf_close(&gf);
        gf_close(&ov);
        return false;
    }
    const SS2Config & c = m->cfg;

    BackendPair bp    = backend_init("SheetSage");
    m->backend        = bp.backend;
    m->cpu_backend    = bp.cpu_backend;
    m->sched          = backend_sched_new(bp, SS2_GRAPH_NODES);
    m->use_flash_attn = bp.has_gpu;

    std::string mert_path = mert_beside(head_path, base_model);
    if (!mert_load(&m->mert, mert_path, m->backend, ss2_lora_terms(gf, c.lora_scale))) {
        fprintf(stderr, "[SheetSage] FATAL: %s expects %s beside it\n", head_path.c_str(), mert_path.c_str());
        gf_close(&gf);
        if (refined) {
            gf_close(&ov);
        }
        return false;
    }

    wctx_init(&m->wctx, 7 + 26 * c.n_dec);
    m->layer_weight = gf_load_tensor(&m->wctx, gf, "layer_weight");
    m->proj_w       = gf_load_tensor(&m->wctx, gf, "encoder_projection.weight");
    m->proj_b       = gf_load_tensor(&m->wctx, gf, "encoder_projection.bias");
    if (refined) {  // HERESY 2328: the fine-tuned decoder, its embedding the output projection too
        m->embed     = gf_load_tensor(&m->wctx, ov, "dec.tok_embd");
        m->positions = gf_load_tensor(&m->wctx, ov, "dec.pos_embd");
        m->emb_ln_w  = gf_load_tensor(&m->wctx, ov, "dec.norm_embd.weight");
        m->emb_ln_b  = gf_load_tensor(&m->wctx, ov, "dec.norm_embd.bias");
        for (int l = 0; l < c.n_dec; l++) {
            ss2r_load_dec_layer(&m->wctx, ov, &m->dec[l], "dec.blk." + std::to_string(l));
        }
        if (m->embed->ne[1] != c.vocab || m->positions->ne[1] < c.max_out + 2) {
            fprintf(stderr, "[SheetSage] FATAL: the refined decoder's tables are not the size of its vocabulary\n");
            engine_fail("the refined decoder's tables are not the size of its vocabulary");
        }
    } else {
        m->embed     = gf_load_tensor(&m->wctx, gf, "token_embedding.weight");
        m->positions = gf_load_tensor(&m->wctx, gf, "decoder.embed_positions.weight");
        m->emb_ln_w  = gf_load_tensor(&m->wctx, gf, "decoder.layernorm_embedding.weight");
        m->emb_ln_b  = gf_load_tensor(&m->wctx, gf, "decoder.layernorm_embedding.bias");
        for (int l = 0; l < c.n_dec; l++) {
            ss2_load_dec_layer(&m->wctx, gf, &m->dec[l], "decoder.layers." + std::to_string(l));
        }
    }
    bool ok = wctx_alloc(&m->wctx, m->backend);
    gf_close(&gf);
    if (refined) {
        gf_close(&ov);
    }
    if (!ok || !graph_arena_init(&m->arena, SS2_GRAPH_NODES)) {
        return false;
    }
    fprintf(stderr, "[SheetSage] Loaded%s: %d decoder layers, vocab %d, window %.0f s\n", m->refined ? " SheetSage2-Refined" : "",
            c.n_dec, c.vocab, (double) c.window_seconds);
    return true;
}

static void ss2_free(SheetSage2 * m) {
    graph_arena_free(&m->arena);
    mert_free(&m->mert);
    wctx_free(&m->wctx);
    if (m->sched) {
        ggml_backend_sched_free(m->sched);
    }
    backend_release(m->backend, m->cpu_backend);
}

// Encoder: mel [n_mels, T_mel] -> memory [d_model, T] with T = T_mel / 4, and
// the probes the harness reads (subsampled input, backbone output, mix)
struct SS2Encoded {
    std::vector<float>              memory;  // [T, d_model] time major
    int                             T;
    std::vector<std::vector<float>> mixes;  // HERESY 2328: the refined heads' layer mixes, [T, 1024] each
};

static bool ss2_encode(SheetSage2 *               m,
                       const std::vector<float> & mel,
                       int                        T_mel,
                       SS2Encoded *               out,
                       const DebugDumper *        dbg) {
    const SS2Config & c = m->cfg;
    const Mert *      e = &m->mert;
    Timer             timer;
    ggml_backend_sched_reset(m->sched);
    struct ggml_context * ctx = graph_arena_begin(&m->arena);
    struct ggml_cgraph *  gf  = ggml_new_graph_custom(ctx, SS2_GRAPH_NODES, false);

    struct ggml_tensor * in_mel = ggml_new_tensor_2d(ctx, GGML_TYPE_F32, e->cfg.n_mels, T_mel);
    ggml_set_name(in_mel, "mel");
    ggml_set_input(in_mel);
    int                  T      = T_mel / 4;
    struct ggml_tensor * in_pos = ggml_new_tensor_1d(ctx, GGML_TYPE_I32, T);
    ggml_set_name(in_pos, "positions");
    ggml_set_input(in_pos);

    std::vector<struct ggml_tensor *> states;
    // HERESY 2328: the rotary angles SheetSage2 learnt with, rounded to bfloat16 (exact ones are what MERT alone wants)
    int                  head_dim = e->cfg.hidden / e->cfg.n_heads;
    struct ggml_tensor * rope_cos = NULL, *rope_sin = NULL;
    if (m->rope_bf16) {
        rope_cos = ggml_new_tensor_3d(ctx, GGML_TYPE_F32, head_dim, 1, T);
        rope_sin = ggml_new_tensor_3d(ctx, GGML_TYPE_F32, head_dim, 1, T);
        ggml_set_input(rope_cos);
        ggml_set_input(rope_sin);
    }
    mert_build(ctx, e, in_mel, in_pos, e->cfg.n_layers, m->use_flash_attn, &states, rope_cos, rope_sin);
    ggml_set_name(states.front(), "subsampled");
    ggml_set_output(states.front());
    ggml_set_name(states.back(), "backbone");
    ggml_set_output(states.back());

    // The mix accumulates every state weighted by the softmax of layer_weight
    struct ggml_tensor * weights = ggml_soft_max(ctx, m->layer_weight);
    struct ggml_tensor * mixed   = NULL;
    for (size_t l = 0; l < states.size(); l++) {
        struct ggml_tensor * term = ggml_mul(ctx, states[l], ggml_view_1d(ctx, weights, 1, l * weights->nb[0]));
        mixed                     = mixed ? ggml_add(ctx, mixed, term) : term;
    }
    ggml_set_name(mixed, "mixed");
    ggml_set_output(mixed);
    struct ggml_tensor * memory = mert_linear(ctx, m->proj_w, m->proj_b, mixed);
    ggml_set_name(memory, "memory");
    ggml_set_output(memory);
    ggml_build_forward_expand(gf, memory);

    // HERESY 2328: the refined heads read their own softmax mixes of the 25 states, computed beside the decoder's
    std::vector<std::vector<float>>   head_w = m->refined ? ss2r_mix_weights(m->rh) : std::vector<std::vector<float>>();
    std::vector<struct ggml_tensor *> head_in, head_out;
    for (size_t j = 0; j < head_w.size(); j++) {
        struct ggml_tensor * w = ggml_new_tensor_1d(ctx, GGML_TYPE_F32, (int64_t) states.size());
        ggml_set_input(w);
        struct ggml_tensor * mix = NULL;
        for (size_t l = 0; l < states.size(); l++) {
            struct ggml_tensor * term = ggml_mul(ctx, states[l], ggml_view_1d(ctx, w, 1, l * w->nb[0]));
            mix                       = mix ? ggml_add(ctx, mix, term) : term;
        }
        ggml_set_output(mix);
        ggml_build_forward_expand(gf, mix);
        head_in.push_back(w);
        head_out.push_back(mix);
    }

    if (!ggml_backend_sched_alloc_graph(m->sched, gf)) {
        fprintf(stderr, "[SheetSage] FATAL: encoder graph alloc failed\n");
        return false;
    }
    ggml_backend_tensor_set(in_mel, mel.data(), 0, mel.size() * sizeof(float));
    std::vector<int32_t> pos(T);
    for (int i = 0; i < T; i++) {
        pos[i] = i;
    }
    if (!rope_cos) {  // with the bfloat16 tables the positions are in them, and the graph has no use for these
        ggml_backend_tensor_set(in_pos, pos.data(), 0, pos.size() * sizeof(int32_t));
    }
    if (rope_cos) {
        std::vector<float> cs, sn;
        mert_rope_bf16_tables(T, head_dim, e->cfg.rope_base, &cs, &sn);
        ggml_backend_tensor_set(rope_cos, cs.data(), 0, cs.size() * sizeof(float));
        ggml_backend_tensor_set(rope_sin, sn.data(), 0, sn.size() * sizeof(float));
    }
    for (size_t j = 0; j < head_in.size(); j++) {
        if (head_w[j].size() != states.size()) {
            fprintf(stderr, "[SheetSage] FATAL: a refined head mixes %zu states, the encoder gives %zu\n", head_w[j].size(), states.size());
            return false;
        }
        ggml_backend_tensor_set(head_in[j], head_w[j].data(), 0, head_w[j].size() * sizeof(float));
    }
    ggml_backend_sched_graph_compute(m->sched, gf);

    out->T = T;
    out->memory.resize((size_t) T * c.d_model);
    ggml_backend_tensor_get(memory, out->memory.data(), 0, out->memory.size() * sizeof(float));
    out->mixes.assign(head_out.size(), std::vector<float>());
    for (size_t j = 0; j < head_out.size(); j++) {
        out->mixes[j].resize((size_t) ggml_nelements(head_out[j]));
        ggml_backend_tensor_get(head_out[j], out->mixes[j].data(), 0, out->mixes[j].size() * sizeof(float));
    }
    if (dbg->enabled) {
        const char * names[] = { "subsampled", "backbone", "mixed", "memory" };
        for (const char * name : names) {
            struct ggml_tensor * t = ggml_graph_get_tensor(gf, name);
            std::vector<float>   buf((size_t) t->ne[0] * t->ne[1]);
            ggml_backend_tensor_get(t, buf.data(), 0, buf.size() * sizeof(float));
            debug_dump_2d(dbg, name, buf.data(), (int) t->ne[1], (int) t->ne[0]);
        }
    }
    fprintf(stderr, "[SheetSage] Encoded: %d frames, %d nodes, %.0f ms\n", T, ggml_graph_n_nodes(gf), timer.ms());
    return true;
}

// Decoder: a BART stack over the memory of one window. The cross attention
// keys and values of every layer are projected once per window, the self
// attention keys and values accumulate in a cache row by row, and one graph
// per token reads both. Post layer norm like BART.
struct SS2Decoder {
    struct ggml_context * ctx;
    ggml_backend_buffer_t buf;
    struct ggml_tensor *  mem_k[SS2_MAX_DEC];   // [D, T, H] f16 per layer
    struct ggml_tensor *  mem_v[SS2_MAX_DEC];
    struct ggml_tensor *  self_k[SS2_MAX_DEC];  // [D, max_out, H] f32 per layer
    struct ggml_tensor *  self_v[SS2_MAX_DEC];
    int                   T;                    // memory frames
    int                   pos;                  // tokens written to the self attention cache
};

static bool ss2_decoder_alloc(SheetSage2 * m, SS2Decoder * d, int T) {
    const SS2Config & c        = m->cfg;
    int               D        = c.d_model / c.n_dec_heads;
    *d                         = {};
    d->T                       = T;
    struct ggml_init_params ip = { ggml_tensor_overhead() * 4 * SS2_MAX_DEC + 1024, NULL, true };
    d->ctx                     = ggml_init(ip);
    for (int l = 0; l < c.n_dec; l++) {
        d->mem_k[l]  = ggml_new_tensor_3d(d->ctx, GGML_TYPE_F16, D, T, c.n_dec_heads);
        d->mem_v[l]  = ggml_new_tensor_3d(d->ctx, GGML_TYPE_F16, D, T, c.n_dec_heads);
        d->self_k[l] = ggml_new_tensor_3d(d->ctx, GGML_TYPE_F32, D, c.max_out, c.n_dec_heads);
        d->self_v[l] = ggml_new_tensor_3d(d->ctx, GGML_TYPE_F32, D, c.max_out, c.n_dec_heads);
    }
    d->buf = ggml_backend_alloc_ctx_tensors(d->ctx, m->backend);
    if (!d->buf) {
        fprintf(stderr, "[SheetSage] FATAL: decoder buffer alloc failed\n");
        return false;
    }
    return true;
}

static void ss2_decoder_free(SS2Decoder * d) {
    if (d->buf) {
        ggml_backend_buffer_free(d->buf);
    }
    if (d->ctx) {
        ggml_free(d->ctx);
    }
    *d = {};
}

// Heads of a [d_model, N] projection as [D, N, H]
static struct ggml_tensor * ss2_heads(struct ggml_context * ctx, struct ggml_tensor * x, int D, int H) {
    return ggml_cont(ctx, ggml_permute(ctx, ggml_reshape_3d(ctx, x, D, H, x->ne[1]), 0, 2, 1, 3));
}

// Project the memory of a window into the cross attention keys and values
// of every layer, and reset the self attention cache
static bool ss2_decoder_prepare(SheetSage2 * m, SS2Decoder * d, const std::vector<float> & memory) {
    const SS2Config & c = m->cfg;
    int               D = c.d_model / c.n_dec_heads;
    ggml_backend_sched_reset(m->sched);
    struct ggml_context * ctx = graph_arena_begin(&m->arena);
    struct ggml_cgraph *  gf  = ggml_new_graph_custom(ctx, SS2_GRAPH_NODES, false);
    struct ggml_tensor *  mem = ggml_new_tensor_2d(ctx, GGML_TYPE_F32, c.d_model, d->T);
    ggml_set_name(mem, "memory");
    ggml_set_input(mem);
    for (int l = 0; l < c.n_dec; l++) {
        const SS2DecLayer *  ly = &m->dec[l];
        struct ggml_tensor * k  = ss2_heads(ctx, mert_linear(ctx, ly->ca_k_w, ly->ca_k_b, mem), D, c.n_dec_heads);
        struct ggml_tensor * v  = ss2_heads(ctx, mert_linear(ctx, ly->ca_v_w, ly->ca_v_b, mem), D, c.n_dec_heads);
        ggml_build_forward_expand(gf, ggml_cpy(ctx, k, d->mem_k[l]));
        ggml_build_forward_expand(gf, ggml_cpy(ctx, v, d->mem_v[l]));
    }
    if (!ggml_backend_sched_alloc_graph(m->sched, gf)) {
        fprintf(stderr, "[SheetSage] FATAL: memory projection alloc failed\n");
        return false;
    }
    ggml_backend_tensor_set(mem, memory.data(), 0, memory.size() * sizeof(float));
    ggml_backend_sched_graph_compute(m->sched, gf);
    d->pos = 0;
    return true;
}

// One decoder step: token at position d->pos -> logits [vocab]. The keys
// and values of the token land in the cache before the attention reads it.
static bool ss2_decode_step(SheetSage2 * m, SS2Decoder * d, int token, float * logits) {
    const SS2Config & c   = m->cfg;
    int               D   = c.d_model / c.n_dec_heads;
    int               H   = c.n_dec_heads;
    int               n   = d->pos + 1;  // cache rows the step attends to
    float             scl = 1.0f / sqrtf((float) D);
    if (n > c.max_out) {
        fprintf(stderr, "[SheetSage] FATAL: decoder position %d exceeds %d\n", d->pos, c.max_out);
        return false;
    }
    ggml_backend_sched_reset(m->sched);
    struct ggml_context * ctx = graph_arena_begin(&m->arena);
    struct ggml_cgraph *  gf  = ggml_new_graph_custom(ctx, SS2_GRAPH_NODES, false);

    struct ggml_tensor * in_tok = ggml_new_tensor_1d(ctx, GGML_TYPE_I32, 1);
    ggml_set_name(in_tok, "token");
    ggml_set_input(in_tok);
    struct ggml_tensor * in_pos = ggml_new_tensor_1d(ctx, GGML_TYPE_I32, 1);
    ggml_set_name(in_pos, "position");
    ggml_set_input(in_pos);
    struct ggml_tensor * in_row = ggml_new_tensor_1d(ctx, GGML_TYPE_I64, 1);
    ggml_set_name(in_row, "row");
    ggml_set_input(in_row);

    // Token embedding plus the learned position, offset by two like BART
    struct ggml_tensor * h =
        ggml_add(ctx, ggml_get_rows(ctx, m->embed, in_tok), ggml_get_rows(ctx, m->positions, in_pos));
    h = mert_layer_norm(ctx, h, m->emb_ln_w, m->emb_ln_b, 1e-5f);

    for (int l = 0; l < c.n_dec; l++) {
        const SS2DecLayer *  ly = &m->dec[l];
        // Self attention over the cache, the new row written first
        struct ggml_tensor * q  = ggml_scale(ctx, mert_linear(ctx, ly->sa_q_w, ly->sa_q_b, h), scl);
        struct ggml_tensor * k  = mert_linear(ctx, ly->sa_k_w, ly->sa_k_b, h);
        struct ggml_tensor * v  = mert_linear(ctx, ly->sa_v_w, ly->sa_v_b, h);
        q                       = ss2_heads(ctx, q, D, H);  // [D, 1, H]
        ggml_build_forward_expand(gf, ggml_set_rows(ctx, d->self_k[l], ss2_heads(ctx, k, D, H), in_row));
        ggml_build_forward_expand(gf, ggml_set_rows(ctx, d->self_v[l], ss2_heads(ctx, v, D, H), in_row));
        struct ggml_tensor * ck = ggml_view_3d(ctx, d->self_k[l], D, n, H, d->self_k[l]->nb[1], d->self_k[l]->nb[2], 0);
        struct ggml_tensor * cv = ggml_view_3d(ctx, d->self_v[l], D, n, H, d->self_v[l]->nb[1], d->self_v[l]->nb[2], 0);
        struct ggml_tensor * scores = ggml_soft_max(ctx, ggml_mul_mat(ctx, ck, q));  // [n, 1, H]
        struct ggml_tensor * vt     = ggml_cont(ctx, ggml_transpose(ctx, cv));       // [n, D, H]
        struct ggml_tensor * att    = ggml_mul_mat(ctx, vt, scores);                 // [D, 1, H]
        att = ggml_reshape_2d(ctx, ggml_cont(ctx, ggml_permute(ctx, att, 0, 2, 1, 3)), c.d_model, 1);
        h   = mert_layer_norm(ctx, ggml_add(ctx, h, mert_linear(ctx, ly->sa_o_w, ly->sa_o_b, att)), ly->sa_ln_w,
                              ly->sa_ln_b, 1e-5f);

        // Cross attention over the memory
        q                       = ggml_scale(ctx, mert_linear(ctx, ly->ca_q_w, ly->ca_q_b, h), scl);
        q                       = ss2_heads(ctx, q, D, H);
        struct ggml_tensor * mk = d->mem_k[l];
        struct ggml_tensor * mv = d->mem_v[l];
        scores                  = ggml_soft_max(ctx, ggml_mul_mat(ctx, mk, q));  // [T, 1, H]
        vt                      = ggml_cont(ctx, ggml_transpose(ctx, mv));       // [T, D, H] f16
        att                     = ggml_mul_mat(ctx, vt, scores);
        att = ggml_reshape_2d(ctx, ggml_cont(ctx, ggml_permute(ctx, att, 0, 2, 1, 3)), c.d_model, 1);
        h   = mert_layer_norm(ctx, ggml_add(ctx, h, mert_linear(ctx, ly->ca_o_w, ly->ca_o_b, att)), ly->ca_ln_w,
                              ly->ca_ln_b, 1e-5f);

        struct ggml_tensor * ff = ggml_gelu_erf(ctx, mert_linear(ctx, ly->fc1_w, ly->fc1_b, h));
        ff                      = mert_linear(ctx, ly->fc2_w, ly->fc2_b, ff);
        h                       = mert_layer_norm(ctx, ggml_add(ctx, h, ff), ly->final_ln_w, ly->final_ln_b, 1e-5f);
    }
    struct ggml_tensor * lgt = ggml_mul_mat(ctx, m->embed, h);  // [vocab, 1]
    ggml_set_name(lgt, "logits");
    ggml_set_output(lgt);
    ggml_build_forward_expand(gf, lgt);

    if (!ggml_backend_sched_alloc_graph(m->sched, gf)) {
        fprintf(stderr, "[SheetSage] FATAL: decoder graph alloc failed\n");
        return false;
    }
    int32_t tok = token;
    int32_t pos = d->pos + 2;
    int64_t row = d->pos;
    ggml_backend_tensor_set(in_tok, &tok, 0, sizeof(tok));
    ggml_backend_tensor_set(in_pos, &pos, 0, sizeof(pos));
    ggml_backend_tensor_set(in_row, &row, 0, sizeof(row));
    ggml_backend_sched_graph_compute(m->sched, gf);
    ggml_backend_tensor_get(lgt, logits, 0, (size_t) c.vocab * sizeof(float));
    d->pos++;
    return true;
}

// The grammar of the event stream, the state machine the reference decodes
// under: an event opens with subbeat shifts, then its fields in a fixed
// order, a meter wants its eighth position, a pitch wants its duration or
// another pitch, and the stream may end once an event has a payload.
enum SS2Kind {
    SS2_KIND_SPECIAL,
    SS2_KIND_PROMPT,
    SS2_KIND_SHIFT,
    SS2_KIND_TIME,
    SS2_KIND_METER,
    SS2_KIND_EIGHTH,
    SS2_KIND_STRUCTURE,
    SS2_KIND_KEY,
    SS2_KIND_MAJMIN,
    SS2_KIND_CHORD,
    SS2_KIND_PITCH,
    SS2_KIND_DURATION,
    SS2_KIND_BASS,     // HERESY 2328: the refined vocabulary's chord bass,
    SS2_KIND_DETAIL,   // its root x quality (and N),
    SS2_KIND_KEYMODE,  // its keys with modes
};

static SS2Kind ss2_kind(const SS2Tokenizer & t, int token) {
    if (token >= t.prompt0 && token < t.prompt1) {
        return SS2_KIND_PROMPT;
    }
    if (token >= t.shift0 && token < t.shift1) {
        return SS2_KIND_SHIFT;
    }
    if (token >= t.time0 && token < t.time1) {
        return SS2_KIND_TIME;
    }
    if (token >= t.meter0 && token < t.meter1) {
        return SS2_KIND_METER;
    }
    if (token >= t.eighth0 && token < t.eighth1) {
        return SS2_KIND_EIGHTH;
    }
    if (token >= t.structure0 && token < t.structure1) {
        return SS2_KIND_STRUCTURE;
    }
    if (token >= t.key0 && token < t.key1) {
        return SS2_KIND_KEY;
    }
    if (token >= t.majmin0 && token < t.majmin1) {
        return SS2_KIND_MAJMIN;
    }
    if (token >= t.chord0 && token < t.chord1) {
        return SS2_KIND_CHORD;
    }
    if (token >= t.pitch0 && token < t.pitch1) {
        return SS2_KIND_PITCH;
    }
    if (token >= t.duration0 && token < t.duration1) {
        return SS2_KIND_DURATION;
    }
    if (t.bass0 >= 0 && token >= t.bass0 && token < t.bass0 + 12) {
        return SS2_KIND_BASS;
    }
    if (t.detail0 >= 0 && token >= t.detail0 && token <= t.detail0 + SS2R_NO_CHORD) {
        return SS2_KIND_DETAIL;
    }
    if (t.keymode0 >= 0 && token >= t.keymode0 && token <= t.keymode0 + SS2R_NO_KEY) {
        return SS2_KIND_KEYMODE;
    }
    return SS2_KIND_SPECIAL;
}

// Field order of an event, the index a field must exceed to follow
enum SS2Field {
    SS2_FIELD_NONE = -1,
    SS2_FIELD_TIMESTAMP,
    SS2_FIELD_RHYTHM,
    SS2_FIELD_STRUCTURE,
    SS2_FIELD_KEY,
    SS2_FIELD_CHORD,
    SS2_FIELD_MELODY
};

struct SS2Grammar {
    bool in_shift      = true;
    int  shift_run     = 0;
    int  payload_count = 0;
    int  last_field    = SS2_FIELD_NONE;

    enum { NONE, RHYTHM_AFTER_METER, MELODY_AFTER_PITCH } incomplete = NONE;
};

static void ss2_allow(std::vector<char> & allowed, int start, int end) {
    for (int i = start; i < end; i++) {
        allowed[i] = 1;
    }
}

// The tokens the next step may draw
static void ss2_grammar_allowed(const SS2Tokenizer & t, const SS2Grammar & g, std::vector<char> & allowed) {
    std::fill(allowed.begin(), allowed.end(), 0);
    if (g.payload_count > 0) {
        allowed[t.eos] = 1;
    }
    if ((g.payload_count > 0 || g.in_shift) && g.shift_run < 4) {
        ss2_allow(allowed, t.shift0, t.shift1);
    }
    if (g.incomplete == SS2Grammar::RHYTHM_AFTER_METER) {
        ss2_allow(allowed, t.eighth0, t.eighth1);
        return;
    }
    if (g.incomplete == SS2Grammar::MELODY_AFTER_PITCH) {
        ss2_allow(allowed, t.duration0, t.duration1);
        ss2_allow(allowed, t.pitch0, t.pitch1);
        return;
    }
    if (g.last_field < SS2_FIELD_TIMESTAMP) {
        ss2_allow(allowed, t.time0, t.time1);
    }
    if (g.last_field < SS2_FIELD_RHYTHM) {
        ss2_allow(allowed, t.meter0, t.meter1);
        ss2_allow(allowed, t.eighth0, t.eighth1);
    }
    if (g.last_field < SS2_FIELD_STRUCTURE) {
        ss2_allow(allowed, t.structure0, t.structure1);
    }
    if (g.last_field < SS2_FIELD_KEY) {
        ss2_allow(allowed, t.key0, t.key1);
    }
    if (g.last_field < SS2_FIELD_CHORD) {
        ss2_allow(allowed, t.chord0, t.chord1);
    }
    if (g.last_field <= SS2_FIELD_MELODY) {
        ss2_allow(allowed, t.pitch0, t.pitch1);
    }
}

// Feed a drawn token, true when the stream ends
static bool ss2_grammar_update(const SS2Tokenizer & t, SS2Grammar & g, int token) {
    if (token == t.eos) {
        return true;
    }
    SS2Kind kind = ss2_kind(t, token);
    if (kind == SS2_KIND_SHIFT) {
        if (!g.in_shift && g.payload_count > 0) {
            g.payload_count = 0;
            g.last_field    = SS2_FIELD_NONE;
            g.incomplete    = SS2Grammar::NONE;
        }
        g.in_shift = true;
        g.shift_run++;
        return false;
    }
    g.in_shift  = false;
    g.shift_run = 0;
    g.payload_count++;
    g.incomplete = SS2Grammar::NONE;
    switch (kind) {
        case SS2_KIND_TIME:
            g.last_field = SS2_FIELD_TIMESTAMP;
            break;
        case SS2_KIND_METER:
            g.last_field = SS2_FIELD_RHYTHM;
            g.incomplete = SS2Grammar::RHYTHM_AFTER_METER;
            break;
        case SS2_KIND_EIGHTH:
            g.last_field = SS2_FIELD_RHYTHM;
            break;
        case SS2_KIND_STRUCTURE:
            g.last_field = SS2_FIELD_STRUCTURE;
            break;
        case SS2_KIND_KEY:
            g.last_field = SS2_FIELD_KEY;
            break;
        case SS2_KIND_CHORD:
            g.last_field = SS2_FIELD_CHORD;
            break;
        case SS2_KIND_PITCH:
            g.last_field = SS2_FIELD_MELODY;
            g.incomplete = SS2Grammar::MELODY_AFTER_PITCH;
            break;
        case SS2_KIND_DURATION:
            g.last_field = SS2_FIELD_MELODY;
            break;
        default:
            fprintf(stderr, "[SheetSage] FATAL: unexpected token %d in the event stream\n", token);
            engine_fail(std::string("unexpected token ") + std::to_string(token) + " in the event stream");
    }
    return false;
}

// Greedy generation of one window: the prefix (sos, the task prompts, out,
// and the re-encoded events of the overlap on a later window) is fed, the
// grammar advanced through its events, then every step draws the best
// allowed token until the stream ends, a timestamp reaches stop_time, or
// the budget runs out. The sequence always ends with eos.
static bool ss2_generate(SheetSage2 *             m,
                         SS2Decoder *             d,
                         const std::vector<int> & prefix,
                         double                   stop_time,
                         std::vector<int> *       tokens,
                         const DebugDumper *      dbg) {
    const SS2Config &    c = m->cfg;
    const SS2Tokenizer & t = m->tok;
    Timer                timer;
    std::vector<float>   logits((size_t) c.vocab);
    std::vector<char>    allowed((size_t) c.vocab);
    *tokens = prefix;
    for (size_t i = 0; i + 1 < prefix.size(); i++) {
        if (!ss2_decode_step(m, d, prefix[i], logits.data())) {
            return false;
        }
    }
    SS2Grammar g;
    size_t     out_index = 0;
    while (out_index < prefix.size() && prefix[out_index] != t.out) {
        out_index++;
    }
    for (size_t i = out_index + 1; i < prefix.size(); i++) {
        ss2_grammar_update(t, g, prefix[i]);
    }
    int token = prefix.back();
    for (int step = 0; (int) tokens->size() < c.max_out; step++) {
        if (!ss2_decode_step(m, d, token, logits.data())) {
            return false;
        }
        if (dbg->enabled && step < 4) {
            char name[32];
            snprintf(name, sizeof(name), "logits_%d", step);
            debug_dump_1d(dbg, name, logits.data(), c.vocab);
        }
        ss2_grammar_allowed(t, g, allowed);
        int   best  = -1;
        float score = -INFINITY;
        for (int i = 0; i < c.vocab; i++) {
            if (allowed[i] && logits[i] > score) {
                score = logits[i];
                best  = i;
            }
        }
        token = best;
        tokens->push_back(token);
        if (ss2_grammar_update(t, g, token)) {
            break;
        }
        if (stop_time >= 0 && ss2_kind(t, token) == SS2_KIND_TIME &&
            (double) (token - t.time0) / c.time_hz >= stop_time) {
            tokens->push_back(t.eos);
            break;
        }
        if ((step % 100) == 0) {
            fprintf(stderr, "[SheetSage] Decoding %d/%d\n", step, c.max_out);
        }
    }
    if (tokens->back() != t.eos) {
        tokens->push_back(t.eos);
    }
    fprintf(stderr, "[SheetSage] Decoded: %zu tokens, %.1f s (%.1f ms/token)\n", tokens->size(), timer.ms() / 1000.0,
            timer.ms() / (double) tokens->size());
    return true;
}

// HERESY 2328: SheetSage2-Refined's greedy generation of one window: the same decoder steps, the logits moved by the mode
// bias and the frame heads' rescoring (engine.py _forward), then masked by the prompt-aware grammar (grammar.py). Stops
// like ss2_generate; *full says the window filled the decoder's context.
static bool ss2r_generate(SheetSage2 *             m,
                          SS2Decoder *             d,
                          const std::vector<int> & prefix,
                          double                   stop_time,
                          const SS2RTables &       tab,
                          bool                     key_mode,
                          std::vector<int> *       tokens,
                          bool *                   full) {
    const SS2Config &  c = m->cfg;
    const SS2RVocab &  v = m->rv;
    Timer              timer;
    std::vector<float> logits((size_t) c.vocab);
    *tokens = prefix;
    *full   = false;
    for (size_t i = 0; i + 1 < prefix.size(); i++) {
        if (!ss2_decode_step(m, d, prefix[i], logits.data())) {
            return false;
        }
    }
    SS2RGrammar  gr(v, key_mode);
    SS2RRescorer rs(m->rh, tab, v, key_mode, (int64_t) lround(c.window_seconds * 25.0));
    gr.prime(v, prefix);
    rs.prime(prefix);
    bool allow[SS2RGrammar::OTHER + 1];
    int  token = prefix.back();
    for (int step = 0;; step++) {
        if ((int) tokens->size() >= c.max_out) {
            *full = true;
            break;
        }
        if (!ss2_decode_step(m, d, token, logits.data())) {
            return false;
        }
        rs.apply(logits.data(), gr.incomplete == SS2RGrammar::AFTER_METER);
        gr.allowed_classes(allow);
        int   best  = -1;
        float score = -INFINITY;
        for (int i = 0; i < c.vocab; i++) {
            if (allow[gr.cls[(size_t) i]] && logits[(size_t) i] > score) {
                score = logits[(size_t) i];
                best  = i;
            }
        }
        if (best < 0) {
            fprintf(stderr, "[SheetSage] Refined: the grammar left no token to draw\n");
            return false;
        }
        gr.update(best);
        rs.update(best);
        tokens->push_back(best);
        token = best;
        if (best == v.eos) {
            break;
        }
        if (best >= v.time0 && best < v.time1 && (double) (best - v.time0) / c.time_hz >= stop_time) {
            break;
        }
        if ((step % 100) == 0) {
            fprintf(stderr, "[SheetSage] Decoding %d/%d\n", step, c.max_out);
        }
    }
    if (tokens->back() != v.eos) {
        tokens->push_back(v.eos);
    }
    *full = *full || (int) tokens->size() >= c.max_out - 64;
    fprintf(stderr, "[SheetSage] Decoded: %zu tokens, %.1f s (%.1f ms/token)%s\n", tokens->size(), timer.ms() / 1000.0,
            timer.ms() / (double) tokens->size(), *full ? ", the context full" : "");
    return true;
}

// The token stream of a window becomes timed events: subbeat shifts
// accumulate the step, the fields of an event follow in the order the
// grammar imposes, the timestamps anchor a step to seconds map that places
// every event and every note end, then the events are offset by the window
// start and clipped to the song like the reference stitching does.
enum SS2FieldIndex { SS2_F_TIMESTAMP, SS2_F_RHYTHM, SS2_F_STRUCTURE, SS2_F_KEY, SS2_F_CHORD, SS2_F_MELODY };

static bool ss2_decode_events(const SS2Config &        c,
                              const SS2Tokenizer &     t,
                              const std::vector<int> & tokens,
                              double                   window_start,
                              double                   accept_start,
                              double                   accept_end,
                              double                   song_duration,
                              int                      base_subbeat,
                              std::vector<NotEvent> *  events) {
    events->clear();
    size_t out_index = 0;
    for (size_t i = 1; i < tokens.size(); i++) {
        if (tokens[i] == t.out) {
            out_index = i;
            break;
        }
    }
    if (tokens.empty() || tokens[0] != t.sos || out_index == 0) {
        fprintf(stderr, "[SheetSage] FATAL: token stream without prefix\n");
        return false;
    }
    std::vector<double> anchor_steps, anchor_times;
    size_t              position = out_index + 1;
    int                 step     = 0;
    while (position < tokens.size() && tokens[position] != t.eos) {
        while (position < tokens.size() && ss2_kind(t, tokens[position]) == SS2_KIND_SHIFT) {
            step += tokens[position] - t.shift0;
            position++;
        }
        NotEvent e;
        e.subbeat      = step;
        double stamp   = 0.0;
        bool   payload = false;
        int    bass    = -1;  // HERESY 2328: a refined chord's bass, its root x quality follows
        while (position < tokens.size()) {
            int     token = tokens[position];
            SS2Kind kind  = ss2_kind(t, token);
            if (kind == SS2_KIND_SHIFT || token == t.eos) {
                break;
            }
            payload = true;
            switch (kind) {
                case SS2_KIND_TIME:
                    e.has_timestamp = true;
                    stamp           = (double) (token - t.time0) / c.time_hz;
                    e.field_tokens[SS2_F_TIMESTAMP].push_back(token);
                    break;
                case SS2_KIND_METER:
                    e.has_meter = true;
                    e.meter_num = t.meter_num[(size_t) (token - t.meter0)];
                    e.meter_den = t.meter_den[(size_t) (token - t.meter0)];
                    e.field_tokens[SS2_F_RHYTHM].push_back(token);
                    break;
                case SS2_KIND_EIGHTH:
                    e.eighth = token - t.eighth0;
                    e.field_tokens[SS2_F_RHYTHM].push_back(token);
                    break;
                case SS2_KIND_STRUCTURE:
                    e.structure = t.structures[(size_t) (token - t.structure0)];
                    e.field_tokens[SS2_F_STRUCTURE].push_back(token);
                    break;
                case SS2_KIND_KEY:
                    e.key = t.keys[(size_t) (token - t.key0)];
                    e.field_tokens[SS2_F_KEY].push_back(token);
                    break;
                case SS2_KIND_MAJMIN:
                    e.chord = t.majmin_chords[(size_t) (token - t.majmin0)];
                    e.field_tokens[SS2_F_CHORD].push_back(token);
                    break;
                case SS2_KIND_CHORD:
                    e.chord = t.chords[(size_t) (token - t.chord0)];
                    e.field_tokens[SS2_F_CHORD].push_back(token);
                    break;
                case SS2_KIND_BASS:
                    bass = token - t.bass0;
                    e.field_tokens[SS2_F_CHORD].push_back(token);
                    break;
                case SS2_KIND_DETAIL:
                    {
                        int id  = token - t.detail0;
                        e.chord = id == SS2R_NO_CHORD ? "N" : ss2r_chord_label(bass >= 0 ? bass : id % 12, id % 12, id / 12);
                        e.field_tokens[SS2_F_CHORD].push_back(token);
                        break;
                    }
                case SS2_KIND_KEYMODE:
                    {
                        int id = token - t.keymode0;
                        if (id < SS2R_NO_KEY) {  // the N key leaves the key in force
                            e.key = ss2r_key_label(id % 12, id / 12);
                        }
                        e.field_tokens[SS2_F_KEY].push_back(token);
                        break;
                    }
                case SS2_KIND_PITCH:
                    {
                        int pitch_id = token - t.pitch0;
                        int bin      = 0;
                        e.field_tokens[SS2_F_MELODY].push_back(token);
                        if (position + 1 < tokens.size() && ss2_kind(t, tokens[position + 1]) == SS2_KIND_DURATION) {
                            bin = tokens[position + 1] - t.duration0;
                            e.field_tokens[SS2_F_MELODY].push_back(tokens[position + 1]);
                            position++;
                        }
                        e.melody.push_back(
                            { pitch_id % 128, pitch_id >= 128, t.duration_templates[(size_t) bin], 0.0 });
                        break;
                    }
                default:
                    fprintf(stderr, "[SheetSage] FATAL: token %d has no field\n", token);
                    return false;
            }
            position++;
        }
        if (!payload) {
            continue;
        }
        if (e.has_timestamp) {
            // A later timestamp at the same step replaces the earlier one
            if (!anchor_steps.empty() && anchor_steps.back() == step) {
                anchor_times.back() = stamp;
            } else {
                anchor_steps.push_back(step);
                anchor_times.push_back(stamp);
            }
        }
        events->push_back(e);
    }

    // Steps to seconds: linear between anchors, the median step length
    // beyond them, an eighth of a second per step without any
    double step_seconds = 0.125;
    if (anchor_steps.size() >= 2) {
        std::vector<double> rates;
        for (size_t i = 0; i + 1 < anchor_steps.size(); i++) {
            rates.push_back((anchor_times[i + 1] - anchor_times[i]) /
                            std::max(anchor_steps[i + 1] - anchor_steps[i], 1.0));
        }
        double median = not_median(rates);
        if (std::isfinite(median) && median > 0) {
            step_seconds = median;
        }
    }
    double window_length = c.window_seconds;
    auto   lookup        = [&](double s) {
        if (anchor_steps.empty()) {
            return std::min(window_length, std::max(0.0, s * 0.125));
        }
        if (s <= anchor_steps.front()) {
            return std::min(window_length,
                                     std::max(0.0, anchor_times.front() + (s - anchor_steps.front()) * step_seconds));
        }
        if (s >= anchor_steps.back()) {
            return std::min(window_length,
                                     std::max(0.0, anchor_times.back() + (s - anchor_steps.back()) * step_seconds));
        }
        size_t hi = 1;
        while (anchor_steps[hi] < s) {
            hi++;
        }
        double a = anchor_steps[hi - 1], b = anchor_steps[hi];
        return anchor_times[hi - 1] + (anchor_times[hi] - anchor_times[hi - 1]) * (s - a) / (b - a);
    };
    std::vector<NotEvent> accepted;
    for (NotEvent & e : *events) {
        double abs_time = window_start + lookup(e.subbeat);
        if (abs_time < accept_start - 1e-4 || abs_time >= accept_end - 1e-4 || abs_time >= song_duration - 1e-4) {
            continue;
        }
        e.time           = std::min(song_duration, std::max(0.0, abs_time));
        e.global_subbeat = base_subbeat + e.subbeat;
        for (NotNote & n : e.melody) {
            double end = window_start + lookup(e.subbeat + n.duration_steps);
            n.end_time = std::min(song_duration, std::max(e.time + 0.04, end));
        }
        accepted.push_back(e);
    }
    *events = accepted;
    return true;
}

// The prefix of a later window: the stitched events between the window
// start and the accepted end, re-encoded with local timestamps and steps,
// the first one completed with the structure, key, chord and meter in force
// before it, so the decoder continues a stream it has already seen.
static std::vector<int> ss2_overlap_prefix(const SS2Tokenizer &          t,
                                           const std::vector<int> &      task_prefix,
                                           const std::vector<NotEvent> & stitched,
                                           double                        window_start,
                                           double                        prefix_end,
                                           int *                         base_subbeat) {
    std::vector<const NotEvent *> source;
    for (const NotEvent & e : stitched) {
        if (e.time >= window_start - 1e-4 && e.time < prefix_end - 1e-4) {
            source.push_back(&e);
        }
    }
    std::stable_sort(source.begin(), source.end(), [](const NotEvent * a, const NotEvent * b) {
        return std::tie(a->global_subbeat, a->time) < std::tie(b->global_subbeat, b->time);
    });
    size_t first = 0;
    while (first < source.size() && !source[first]->has_timestamp &&
           source[first]->field_tokens[SS2_F_RHYTHM].empty()) {
        first++;
    }
    if (first == source.size()) {
        return {};
    }
    source.erase(source.begin(), source.begin() + (long) first);
    *base_subbeat = source[0]->global_subbeat;

    // The context in force before the first prefix event
    std::vector<int> context[6];
    for (const NotEvent & e : stitched) {
        if (e.time > source[0]->time + 1e-6) {
            continue;
        }
        for (int f : { SS2_F_STRUCTURE, SS2_F_KEY, SS2_F_CHORD }) {
            if (!e.field_tokens[f].empty()) {
                context[f] = e.field_tokens[f];
            }
        }
        for (int token : e.field_tokens[SS2_F_RHYTHM]) {
            if (ss2_kind(t, token) == SS2_KIND_METER) {
                context[SS2_F_RHYTHM] = { token };
                break;
            }
        }
    }

    std::vector<int> out      = task_prefix;
    int              previous = 0;
    for (size_t i = 0; i < source.size(); i++) {
        const NotEvent & e     = *source[i];
        int              step  = std::max(0, e.global_subbeat - *base_subbeat);
        int              shift = step - previous;
        previous               = step;
        while (shift > t.shift1 - t.shift0 - 1) {
            out.push_back(t.shift1 - 1);
            shift -= t.shift1 - t.shift0 - 1;
        }
        out.push_back(t.shift0 + shift);
        std::vector<int> fields[6];
        for (int f = 0; f < 6; f++) {
            fields[f] = e.field_tokens[f];
        }
        if (!fields[SS2_F_TIMESTAMP].empty()) {
            int time_id             = (int) lround((e.time - window_start) * (t.time1 - t.time0) / 300.0);
            time_id                 = std::max(0, std::min(time_id, t.time1 - t.time0 - 1));
            fields[SS2_F_TIMESTAMP] = { t.time0 + time_id };
        }
        if (i == 0) {
            for (int f : { SS2_F_STRUCTURE, SS2_F_KEY, SS2_F_CHORD }) {
                if (fields[f].empty() && !context[f].empty()) {
                    fields[f] = context[f];
                }
            }
            bool has_meter = false, has_eighth = false;
            for (int token : fields[SS2_F_RHYTHM]) {
                has_meter  = has_meter || ss2_kind(t, token) == SS2_KIND_METER;
                has_eighth = has_eighth || ss2_kind(t, token) == SS2_KIND_EIGHTH;
            }
            if (has_eighth && !has_meter && !context[SS2_F_RHYTHM].empty()) {
                fields[SS2_F_RHYTHM].insert(fields[SS2_F_RHYTHM].begin(), context[SS2_F_RHYTHM][0]);
            }
        }
        for (int f = 0; f < 6; f++) {
            out.insert(out.end(), fields[f].begin(), fields[f].end());
        }
    }
    return out;
}

// Transcribe a whole song: 24 kHz mono samples -> ABC. Windows of the model
// length with the overlap and lookahead of the reference, each window
// prefixed with the events of the overlap, the accepted events stitched in
// time order, then the notation. melody_only drops the chords.
static bool ss2_transcribe(SheetSage2 *        m,
                           const float *       audio,
                           int                 n_samples,
                           bool                melody_only,
                           std::string *       abc,
                           std::string *       error,
                           const DebugDumper * dbg,
                           bool                key_mode = false) {  // HERESY 2328: Refined writes keys with their modes
    const SS2Config & c         = m->cfg;
    const double      length    = c.window_seconds;
    const double      overlap   = 200.0;
    const double      lookahead = 100.0;
    const double      duration  = (double) n_samples / MERT_SAMPLE_RATE;
    const int         window    = (int) lround(length * MERT_SAMPLE_RATE);
    if (n_samples < 1025) {
        return not_fail(error, "Audio must contain at least 1025 samples at 24 kHz");
    }
    Timer total;

    std::vector<int> task_prefix = { m->tok.sos };
    // HERESY 2328: Refined's prompts are its own: chord_detail for the chords, key_mode for keys with modes
    std::vector<const char *> prompts = { "timestamp", "downbeat_meter", "structure", "key", "chord_full", "melody_full" };
    if (m->refined) {
        prompts = { "timestamp", "downbeat_meter", "structure", key_mode ? "key_mode" : "key", "chord_detail", "melody_full" };
    }
    for (const char * name : prompts) {
        for (size_t i = 0; i < m->tok.prompts.size(); i++) {
            if (m->tok.prompts[i] == name) {
                task_prefix.push_back(m->tok.prompt0 + (int) i);
            }
        }
    }
    task_prefix.push_back(m->tok.out);
    if (task_prefix.size() != prompts.size() + 2) {
        return not_fail(error, "The transcriber lacks a prompt it needs");
    }

    std::vector<NotEvent> stitched;
    double                start = 0.0, accepted = 0.0;
    for (int index = 0;; index++) {
        bool   last       = start + length >= duration - 1e-6;
        double accept_end = last ? duration : start + length - lookahead;
        double stop_time  = last ? std::min(duration - start, length) : length - lookahead;
        fprintf(stderr, "[SheetSage] Window %d: %.1f s to %.1f s, accepting to %.1f s\n", index, start,
                std::min(duration, start + length), accept_end);

        // The segment padded with silence to the window; Refined reads the window as long as the song gives it
        std::vector<float> segment((size_t) window, 0.0f);
        int                offset = (int) lround(start * MERT_SAMPLE_RATE);
        int                avail  = std::min(window, n_samples - offset);
        memcpy(segment.data(), audio + offset, (size_t) avail * sizeof(float));

        std::vector<float> mel;
        int                T_mel = 0;
        mert_mel(&m->mert, segment.data(), m->refined ? std::max(avail, 1025) : window, &mel, &T_mel);
        SS2Encoded enc;
        if (!ss2_encode(m, mel, T_mel, &enc, dbg)) {
            return false;
        }
        // HERESY 2328: Refined's frame heads on the encoder's mixes, their bar facts added to the memory, their tables
        // for the rescoring
        SS2RTables tab;
        if (m->refined) {
            Timer                      heads_timer;
            std::vector<const float *> mixes;
            for (const std::vector<float> & mix : enc.mixes) {
                mixes.push_back(mix.data());
            }
            SS2RHeadOutputs ho;
            ss2r_run_heads(m->rh, mixes, enc.T, &ho);
            ss2r_add_bar_features(m->rh, ho.bar_facts, ho.T, enc.memory.data(), enc.T);
            ss2r_tables(m->rh, ho, &tab);
            enc.mixes.clear();
            fprintf(stderr, "[SheetSage] Refined heads: %d frames, %.1f s\n", enc.T, heads_timer.ms() / 1000.0);
        }
        SS2Decoder dec;
        if (!ss2_decoder_alloc(m, &dec, enc.T) || !ss2_decoder_prepare(m, &dec, enc.memory)) {
            return false;
        }
        std::vector<int> prefix = task_prefix;
        int              base   = 0;
        if (index > 0) {
            std::vector<int> overlap_prefix = ss2_overlap_prefix(m->tok, task_prefix, stitched, start, accepted, &base);
            if (!overlap_prefix.empty()) {
                if ((int) overlap_prefix.size() >= c.max_out - 128) {
                    ss2_decoder_free(&dec);
                    return not_fail(error, "Overlap prefix fills the context");
                }
                prefix = overlap_prefix;
            } else {
                base = 0;
            }
        }
        std::vector<int> tokens;
        bool             full = false;
        bool ok = m->refined ? ss2r_generate(m, &dec, prefix, stop_time, tab, key_mode, &tokens, &full) : ss2_generate(m, &dec, prefix, stop_time, &tokens, dbg);
        ss2_decoder_free(&dec);
        if (ok && full) {
            fprintf(stderr, "[SheetSage] Window %d filled the decoder's context: the score past %.1f s may thin out\n", index, start);
        }
        if (!ok) {
            return false;
        }
        if (dbg->enabled) {
            std::vector<float> ids = debug_ids(tokens);
            char               name[32];
            snprintf(name, sizeof(name), "tokens_%d", index);
            debug_dump_1d(dbg, name, ids.data(), (int) ids.size());
        }
        std::vector<NotEvent> events;
        if (!ss2_decode_events(c, m->tok, tokens, start, accepted, accept_end, duration, base, &events)) {
            return false;
        }
        stitched.insert(stitched.end(), events.begin(), events.end());
        std::stable_sort(stitched.begin(), stitched.end(), [](const NotEvent & a, const NotEvent & b) {
            return std::tie(a.time, a.global_subbeat) < std::tie(b.time, b.global_subbeat);
        });
        if (last) {
            break;
        }
        accepted = accept_end;
        start    = std::min(start + (length - overlap), duration - length);
    }
    // HERESY 2328: a beat written again at the time of the one before (the decoder slipped on a near tie, seen on the Arc with
    // SheetSage2 and Refined alike) is left out, the first kept, instead of the whole score refused
    {
        double last = -1.0;
        int    dropped = 0;
        for (NotEvent & e : stitched) {
            if (e.eighth < 0) {
                continue;
            }
            if (e.time <= last + 1e-6) {
                e.eighth = -1;
                dropped++;
            } else {
                last = e.time;
            }
        }
        if (dropped) {
            fprintf(stderr, "[SheetSage] %d beat(s) written again at the time of the one before left out\n", dropped);
        }
    }
    bool ok = notation_abc(stitched, duration, m->tok.tables, melody_only, abc, error);
    fprintf(stderr, "[SheetSage] Transcribed: %.1f s of audio, %zu events, %.1f s%s\n", duration, stitched.size(),
            total.ms() / 1000.0, ok ? "" : ", no score");
    return ok;
}
