// request.cpp: YuE2 request JSON read/write (yyjson)

#include "request.h"

#include <cmath>  // Local addition: rounding LoRA strengths

#include "task-types.h"
#include "yyjson.h"

#include <algorithm>  // HERESY 1166: a slider's curve in order
#include <cstdio>
#include <cstdlib>   // HERESY 3108: strtoll
#include <cstring>
#include <random>
#include <string>

// FP_TO_FLOAT writes the shortest text that reads back to the same float, so
// a 0.7f comes out as 0.7 instead of 0.699999988079071 and a 1.005f survives
static const yyjson_write_flag WRITE_FLAGS =
    YYJSON_WRITE_PRETTY | YYJSON_WRITE_PRETTY_TWO_SPACES | YYJSON_WRITE_FP_TO_FLOAT;

void request_init(Yue2Request * r) {
    r->style  = "";
    r->lyrics = "";
    r->abc    = "";
    r->cot    = "full";

    r->duration         = 480.0f;  // HERESY 1001: 8:00 = 12000 токенов звука
    r->lm_seed          = -1;
    r->seed             = -1;
    r->abc_seed         = YUE2_SCORE_SEED_MUSIC;   // HERESY 3156: the music's, as before
    r->steps            = 64;   // HERESY 3430 (Viktor 13.12.2026): Heun 64 the default everywhere; HERESY 2663 (Viktor 17.11.2026: «По умолчанию… бери 48 шагов. 32 может быть маловато.»): the page's own count
    r->solver           = "heun";        // HERESY 3430 (Viktor 13.12.2026: «отныне всё пелось на HEUN 64»); 2670: AB2 before; midpoint only when named
    r->lm_batch_size    = 1;
    r->synth_batch_size = 1;
    r->peak_clip        = 0;     // HERESY 2007: read and ignored, nothing is cut (upstream 10)
    r->cfg_scale        = -1.0f;
    r->cfg_lyrics       = -1.0f;   // HERESY 1397
    r->free_tempo       = false;   // HERESY 1416
    r->nar_ladder       = false;   // HERESY 1768
    r->nar_pieces       = false;   // HERESY 2509
    r->vocal_octave     = 0;       // HERESY 1743
    r->score_planned    = false;   // HERESY 1618
    r->instrumental     = -1;      // HERESY 2153: not said
    r->semantic_tokens  = "";
    r->semantic_keep    = "";
    r->backbone         = "";   // HERESY 1661
    r->end_at           = 0.0f;
    r->fade_out         = 0.0f;
    r->fade_in          = 0.0f;   // HERESY 1324

    r->abc_sampling      = YUE2_ABC_SAMPLING;
    r->semantic_sampling = YUE2_SEMANTIC_SAMPLING;

    r->output_format = OUTPUT_FORMAT_WAV24;   // HERESY 1413 (Viktor 13.10.2026: «Дефолт движка везде выставь на wav 24bit»)
    r->mp3_bitrate   = 128;

    // Local additions (console): take title, decoder, sliders, LoRAs, score-only runs, parent take
    r->title     = "";
    r->preset         = "";      // HERESY 3156
    r->preset_changed = false;
    r->vae       = "";
    r->sliders   = {};
    r->loras     = {};
    r->lora_groups = {};
    r->plan_only = false;
    r->parent    = "";
    r->score_guard = true;
    r->score_fill  = false;   // HERESY 2631
    r->plan_retries = 0;      // HERESY 3108
    r->plan_retried.clear();
    r->plan_seed    = -1;
    r->decode_from = "";
    r->adapters.clear();
    r->source_tokens = "";
    r->source_start  = 0.0f;
    r->source_end    = -1.0f;
    r->harmony       = Yue2Harmony();   // HERESY 1606
    r->abc_continue  = false;           // HERESY 1608
    r->harmony_error = "";
}

static inline std::string yy_str(yyjson_val * v) {
    return std::string(yyjson_get_str(v), yyjson_get_len(v));
}

static void parse_sampling(yyjson_val * obj, const char * key, Yue2Sampling * s) {
    yyjson_val * node = yyjson_obj_get(obj, key);
    if (!node || !yyjson_is_obj(node)) {
        return;
    }
    yyjson_val * v;
    if ((v = yyjson_obj_get(node, "temperature")) && yyjson_is_num(v)) {
        s->temperature = (float) yyjson_get_num(v);
    }
    if ((v = yyjson_obj_get(node, "top_p")) && yyjson_is_num(v)) {
        s->top_p = (float) yyjson_get_num(v);
    }
    if ((v = yyjson_obj_get(node, "top_k")) && yyjson_is_int(v)) {
        s->top_k = yyjson_get_int(v);
    }
    if ((v = yyjson_obj_get(node, "repetition_penalty")) && yyjson_is_num(v)) {
        s->repetition_penalty = (float) yyjson_get_num(v);
    }
    if ((v = yyjson_obj_get(node, "penalty_window")) && yyjson_is_int(v)) {
        s->penalty_window = yyjson_get_int(v);
    }
    if ((v = yyjson_obj_get(node, "min_tokens")) && yyjson_is_int(v)) {
        s->min_tokens = yyjson_get_int(v);
    }
    if ((v = yyjson_obj_get(node, "max_tokens")) && yyjson_is_int(v)) {
        s->max_tokens = yyjson_get_int(v);
    }
}

static void add_sampling(yyjson_mut_doc *     doc,
                         yyjson_mut_val *     root,
                         const char *         key,
                         const Yue2Sampling & s,
                         const Yue2Sampling & d,
                         bool                 sparse) {
    yyjson_mut_val * node = yyjson_mut_obj(doc);
    bool             any  = false;
    if (!sparse || s.temperature != d.temperature) {
        yyjson_mut_obj_add_real(doc, node, "temperature", s.temperature);
        any = true;
    }
    if (!sparse || s.top_p != d.top_p) {
        yyjson_mut_obj_add_real(doc, node, "top_p", s.top_p);
        any = true;
    }
    if (!sparse || s.top_k != d.top_k) {
        yyjson_mut_obj_add_int(doc, node, "top_k", s.top_k);
        any = true;
    }
    if (!sparse || s.repetition_penalty != d.repetition_penalty) {
        yyjson_mut_obj_add_real(doc, node, "repetition_penalty", s.repetition_penalty);
        any = true;
    }
    if (!sparse || s.penalty_window != d.penalty_window) {
        yyjson_mut_obj_add_int(doc, node, "penalty_window", s.penalty_window);
        any = true;
    }
    if (!sparse || s.min_tokens != d.min_tokens) {
        yyjson_mut_obj_add_int(doc, node, "min_tokens", s.min_tokens);
        any = true;
    }
    if (!sparse || s.max_tokens != d.max_tokens) {
        yyjson_mut_obj_add_int(doc, node, "max_tokens", s.max_tokens);
        any = true;
    }
    if (any) {
        yyjson_mut_obj_add_val(doc, root, key, node);
    }
}

// HERESY 1166: a wave through the song, points [t, k] (t 0..1, k 0..2, 64 at most) or a name: flat, arch, rise, fall
// (1447: the sliders' and the LoRAs' alike)
static void request_curve(yyjson_val * curve, std::vector<std::pair<float, float>> * out) {
    out->clear();
    if (curve && yyjson_is_str(curve)) {
        std::string name = yy_str(curve);
        if (name == "arch") {
            *out = { { 0.0f, 0.15f }, { 0.5f, 1.0f }, { 1.0f, 0.15f } };
        } else if (name == "rise") {
            *out = { { 0.0f, 0.1f }, { 1.0f, 1.0f } };
        } else if (name == "fall") {
            *out = { { 0.0f, 1.0f }, { 1.0f, 0.1f } };
        }
    } else if (curve && yyjson_is_arr(curve)) {
        size_t       ci, cmax;
        yyjson_val * pt;
        yyjson_arr_foreach(curve, ci, cmax, pt) {
            yyjson_val * a = yyjson_is_arr(pt) ? yyjson_arr_get(pt, 0) : nullptr;
            yyjson_val * b = yyjson_is_arr(pt) ? yyjson_arr_get(pt, 1) : nullptr;
            if (a && b && yyjson_is_num(a) && yyjson_is_num(b) && out->size() < 64) {
                float t = std::min(1.0f, std::max(0.0f, (float) yyjson_get_num(a)));
                float k = std::min(2.0f, std::max(0.0f, (float) yyjson_get_num(b)));
                out->push_back({ t, k });
            }
        }
        std::stable_sort(out->begin(), out->end(),
                         [](const std::pair<float, float> & x, const std::pair<float, float> & y) { return x.first < y.first; });
    }
}

// HERESY 1166, 1447: a wave written back, so a take made again runs the same
static void request_curve_out(yyjson_mut_doc * doc, yyjson_mut_val * item, const std::vector<std::pair<float, float>> & curve) {
    if (curve.empty()) {
        return;
    }
    yyjson_mut_val * pts = yyjson_mut_arr(doc);
    for (const auto & p : curve) {
        yyjson_mut_val * pt = yyjson_mut_arr(doc);
        yyjson_mut_arr_add_real(doc, pt, std::round(p.first * 1000.0) / 1000.0);
        yyjson_mut_arr_add_real(doc, pt, std::round(p.second * 1000.0) / 1000.0);
        yyjson_mut_arr_append(pts, pt);
    }
    yyjson_mut_obj_add_val(doc, item, "curve", pts);
}

// HERESY 1606 (timoncool/yue2.cpp 1e21e63): the «harmony» object, its bounds checked; false with the reason
static bool request_parse_harmony(yyjson_val * node, Yue2Harmony * h, std::string * error) {
    auto fail = [&](const char * why) {
        fprintf(stderr, "[Request] ERROR: harmony %s\n", why);
        *error = std::string("harmony ") + why;
        return false;
    };
    if (!yyjson_is_obj(node)) {
        return fail("must be an object");
    }
    yyjson_val * v;
    if ((v = yyjson_obj_get(node, "identity"))) {
        if (!yyjson_is_str(v) || (yy_str(v) != "root" && yy_str(v) != "spelling")) {
            return fail("identity must be \"root\" or \"spelling\"");
        }
        h->by_root = yy_str(v) == "root";
    }
    struct Num {
        const char * key;
        float *      out;
    };
    for (Num n : { Num{ "strength", &h->strength }, Num{ "outside_bonus", &h->outside_bonus },
                   Num{ "outside_limit", &h->outside_limit }, Num{ "section_strength", &h->section_strength } }) {
        if ((v = yyjson_obj_get(node, n.key))) {
            if (!yyjson_is_num(v)) {
                return fail("numbers must be numbers");
            }
            *n.out = (float) yyjson_get_num(v);
        }
    }
    struct Int {
        const char * key;
        int *        out;
    };
    for (Int n : { Int{ "window", &h->window }, Int{ "hold_limit", &h->hold_limit }, Int{ "section_open", &h->section_open } }) {
        if ((v = yyjson_obj_get(node, n.key))) {
            if (!yyjson_is_int(v)) {
                return fail("counts must be integers");
            }
            *n.out = (int) yyjson_get_int(v);
        }
    }
    if ((v = yyjson_obj_get(node, "follow"))) {
        if (!yyjson_is_arr(v)) {
            return fail("follow must be a list of section names");
        }
        h->follow.clear();
        size_t       i, max;
        yyjson_val * name;
        yyjson_arr_foreach(v, i, max, name) {
            if (!yyjson_is_str(name)) {
                return fail("follow must be a list of section names");
            }
            std::string lower = yy_str(name);
            for (char & c : lower) {
                c = (char) std::tolower((unsigned char) c);
            }
            h->follow.push_back(lower);
        }
    }
    if (!yue2_harmony_valid(*h)) {
        return fail("is out of bounds: strength 0-64, window 1-512, hold_limit 0-64, outside_bonus 0-20, "
                    "outside_limit 0-1, section_strength 0-64, section_open 1-16, up to 64 section names");
    }
    return true;
}

// HERESY 3108: a seed of a plan's record, a number or a string of digits (the page keeps its seeds as strings); -1 when it is neither
static int64_t plan_seed_of(yyjson_val * v) {
    if (v && yyjson_is_int(v)) {
        return yyjson_get_sint(v);
    }
    if (v && yyjson_is_str(v)) {
        const char * s = yyjson_get_str(v);
        if (s && *s && strlen(s) <= 18 && strspn(s, "0123456789") == strlen(s)) {
            return (int64_t) strtoll(s, nullptr, 10);
        }
    }
    return -1;
}

static void request_parse_obj(yyjson_val * obj, Yue2Request * r) {
    yyjson_val * v;

    if ((v = yyjson_obj_get(obj, "style")) && yyjson_is_str(v)) {
        r->style = yy_str(v);
    }
    if ((v = yyjson_obj_get(obj, "lyrics")) && yyjson_is_str(v)) {
        r->lyrics = yy_str(v);
    }
    if ((v = yyjson_obj_get(obj, "abc")) && yyjson_is_str(v)) {
        r->abc = yy_str(v);
    }
    if ((v = yyjson_obj_get(obj, "cot")) && yyjson_is_str(v)) {
        r->cot = yy_str(v);
    }
    if ((v = yyjson_obj_get(obj, "duration")) && yyjson_is_num(v)) {
        r->duration = (float) yyjson_get_num(v);
    }
    if ((v = yyjson_obj_get(obj, "lm_seed")) && yyjson_is_int(v)) {
        r->lm_seed = yyjson_get_sint(v);
    }
    if ((v = yyjson_obj_get(obj, "seed")) && yyjson_is_int(v)) {
        r->seed = yyjson_get_sint(v);
    }
    if ((v = yyjson_obj_get(obj, "abc_seed")) && yyjson_is_int(v)) {   // HERESY 3156: -1 random, 0 and up the seed; below -1 the music's
        int64_t s   = yyjson_get_sint(v);
        r->abc_seed = s >= -1 ? s : YUE2_SCORE_SEED_MUSIC;
    }
    if ((v = yyjson_obj_get(obj, "peak_clip")) && yyjson_is_int(v)) {
        r->peak_clip = yyjson_get_int(v);
    }
    if ((v = yyjson_obj_get(obj, "solver")) && yyjson_is_str(v)) {
        r->solver = yyjson_get_str(v);
    }
    if ((v = yyjson_obj_get(obj, "steps")) && yyjson_is_int(v)) {
        r->steps = yyjson_get_int(v);
    }
    if ((v = yyjson_obj_get(obj, "lm_batch_size")) && yyjson_is_int(v)) {
        r->lm_batch_size = yyjson_get_int(v);
    }
    if ((v = yyjson_obj_get(obj, "synth_batch_size")) && yyjson_is_int(v)) {
        r->synth_batch_size = yyjson_get_int(v);
    }
    parse_sampling(obj, "abc_sampling", &r->abc_sampling);
    parse_sampling(obj, "semantic_sampling", &r->semantic_sampling);
    if ((v = yyjson_obj_get(obj, "semantic_tokens")) && yyjson_is_str(v)) {
        r->semantic_tokens = yy_str(v);
    }
    if ((v = yyjson_obj_get(obj, "semantic_keep")) && yyjson_is_str(v)) {
        r->semantic_keep = yy_str(v);
    }
    if ((v = yyjson_obj_get(obj, "backbone")) && yyjson_is_str(v)) {   // HERESY 1661
        r->backbone = yy_str(v);
    }
    if ((v = yyjson_obj_get(obj, "end_at")) && yyjson_is_num(v)) {   // HERESY 1169
        r->end_at = (float) yyjson_get_num(v);
    }
    if ((v = yyjson_obj_get(obj, "fade_out")) && yyjson_is_num(v)) {   // HERESY 1169
        r->fade_out = (float) yyjson_get_num(v);
    }
    if ((v = yyjson_obj_get(obj, "fade_in")) && yyjson_is_num(v)) {   // HERESY 1324
        r->fade_in = (float) yyjson_get_num(v);
    }
    if ((v = yyjson_obj_get(obj, "cfg_scale")) && yyjson_is_num(v)) {
        r->cfg_scale = (float) yyjson_get_num(v);
    }
    if ((v = yyjson_obj_get(obj, "cfg_lyrics")) && yyjson_is_num(v)) {   // HERESY 1397
        r->cfg_lyrics = (float) yyjson_get_num(v);
    }
    if ((v = yyjson_obj_get(obj, "score_planned")) && yyjson_is_bool(v)) {   // HERESY 1618
        r->score_planned = yyjson_get_bool(v);
    }
    if ((v = yyjson_obj_get(obj, "instrumental")) && yyjson_is_bool(v)) {   // HERESY 2153: the Creator's box, kept with the take
        r->instrumental = yyjson_get_bool(v) ? 1 : 0;
    }
    if ((v = yyjson_obj_get(obj, "free_tempo")) && yyjson_is_bool(v)) {   // HERESY 1416
        r->free_tempo = yyjson_get_bool(v);
    }
    if ((v = yyjson_obj_get(obj, "nar_ladder")) && yyjson_is_bool(v)) {   // HERESY 1768
        r->nar_ladder = yyjson_get_bool(v);
    }
    if ((v = yyjson_obj_get(obj, "nar_pieces")) && yyjson_is_bool(v)) {   // HERESY 2509
        r->nar_pieces = yyjson_get_bool(v);
    }
    if ((v = yyjson_obj_get(obj, "vocal_octave")) && yyjson_is_num(v)) {   // HERESY 1743: whole octaves, three at most either way
        int o           = (int) yyjson_get_num(v);
        r->vocal_octave = o < -3 ? -3 : o > 3 ? 3 : o;
    }
    if ((v = yyjson_obj_get(obj, "output_format")) && yyjson_is_str(v)) {
        r->output_format = yy_str(v);
    }
    if ((v = yyjson_obj_get(obj, "mp3_bitrate")) && yyjson_is_int(v)) {
        r->mp3_bitrate = yyjson_get_int(v);
    }
    // Local additions (console): the fields request_init() adds, read from the request
    if ((v = yyjson_obj_get(obj, "preset")) && yyjson_is_str(v) && yyjson_get_len(v) <= 512) {   // HERESY 3156: a name, never a document
        r->preset = yy_str(v);
    }
    if ((v = yyjson_obj_get(obj, "preset_changed")) && yyjson_is_bool(v)) {
        r->preset_changed = yyjson_get_bool(v);
    }
    if ((v = yyjson_obj_get(obj, "title")) && yyjson_is_str(v)) {
        r->title = yy_str(v);
    }
    if ((v = yyjson_obj_get(obj, "vae")) && yyjson_is_str(v)) {
        r->vae = yy_str(v);
    }
    if ((v = yyjson_obj_get(obj, "parent")) && yyjson_is_str(v)) {
        r->parent = yy_str(v);
    }
    if ((v = yyjson_obj_get(obj, "decode_from")) && yyjson_is_str(v)) {   // HERESY 1168
        r->decode_from = yy_str(v);
    }
    if ((v = yyjson_obj_get(obj, "plan_only")) && yyjson_is_bool(v)) {
        r->plan_only = yyjson_get_bool(v);
    }
    if ((v = yyjson_obj_get(obj, "score_fill")) && yyjson_is_bool(v)) {   // HERESY 2631
        r->score_fill = yyjson_get_bool(v);
    }
    if ((v = yyjson_obj_get(obj, "score_guard")) && yyjson_is_bool(v)) {
        r->score_guard = yyjson_get_bool(v);
    }
    if ((v = yyjson_obj_get(obj, "plan_retries")) && yyjson_is_int(v)) {   // HERESY 3108: bounds said by the server (0..8)
        r->plan_retries = (int) yyjson_get_int(v);
    }
    if ((v = yyjson_obj_get(obj, "plan_retried")) && yyjson_is_arr(v)) {   // HERESY 3108: a page-planned score's record, kept with its take
        size_t       idx, max;
        yyjson_val * item;
        yyjson_arr_foreach(v, idx, max, item) {
            yyjson_val * seed = yyjson_obj_get(item, "seed");
            yyjson_val * why  = yyjson_obj_get(item, "why");
            int64_t      at   = plan_seed_of(seed);
            if (at >= 0) {
                r->plan_retried.push_back({ at, why && yyjson_is_str(why) ? yy_str(why) : std::string() });
            }
        }
    }
    if ((v = yyjson_obj_get(obj, "plan_seed"))) {   // HERESY 3108
        r->plan_seed = plan_seed_of(v);
    }
    if ((v = yyjson_obj_get(obj, "sliders")) && yyjson_is_arr(v)) {
        size_t       idx, max;
        yyjson_val * item;
        yyjson_arr_foreach(v, idx, max, item) {
            yyjson_val * id       = yyjson_obj_get(item, "id");
            yyjson_val * strength = yyjson_obj_get(item, "strength");
            if (id && yyjson_is_str(id)) {
                Yue2SliderChoice c;
                c.id       = yy_str(id);
                c.strength = strength && yyjson_is_num(strength) ? (float) yyjson_get_num(strength) : 1.0f;
                // HERESY 1166: its curve, points [t, k] (t 0..1, k 0..2, 64 at most) or a name: flat, arch, rise, fall
                request_curve(yyjson_obj_get(item, "curve"), &c.curve);
                r->sliders.push_back(c);
            }
        }
    }
    if ((v = yyjson_obj_get(obj, "loras")) && yyjson_is_arr(v)) {
        size_t       idx, max;
        yyjson_val * item;
        yyjson_arr_foreach(v, idx, max, item) {
            yyjson_val * id  = yyjson_obj_get(item, "id");
            yyjson_val * ar  = yyjson_obj_get(item, "ar");
            yyjson_val * nar = yyjson_obj_get(item, "nar");
            if (id && yyjson_is_str(id)) {
                Yue2LoraChoice c = { yy_str(id), ar && yyjson_is_num(ar) ? (float) yyjson_get_num(ar) : 1.0f,
                                     nar && yyjson_is_num(nar) ? (float) yyjson_get_num(nar) : 1.0f };
                request_curve(yyjson_obj_get(item, "curve"), &c.curve);  // HERESY 1447: its wave
                yyjson_val * g = yyjson_obj_get(item, "group");          // and its budget
                c.group        = g && yyjson_is_int(g) ? (int) yyjson_get_int(g) : -1;
                r->loras.push_back(c);
            }
        }
    }
    if ((v = yyjson_obj_get(obj, "lora_groups")) && yyjson_is_arr(v)) {  // HERESY 1447: the budgets
        size_t       idx, max;
        yyjson_val * item;
        yyjson_arr_foreach(v, idx, max, item) {
            Yue2LoraGroup g;
            yyjson_val *  cap  = yyjson_obj_get(item, "cap");
            yyjson_val *  mode = yyjson_obj_get(item, "mode");
            if (cap && yyjson_is_num(cap)) {
                g.cap = std::min(4.0f, std::max(0.0f, (float) yyjson_get_num(cap)));
            }
            yyjson_val * cap_nar = yyjson_obj_get(item, "cap_nar");   // the sound half's; none: the music's
            g.cap_nar            = cap_nar && yyjson_is_num(cap_nar) ? std::min(4.0f, std::max(0.0f, (float) yyjson_get_num(cap_nar))) : g.cap;
            g.mode = mode && yyjson_is_str(mode) && std::string(yy_str(mode)) == "order" ? 1 : 0;
            r->lora_groups.push_back(g);
        }
    }
    if ((v = yyjson_obj_get(obj, "source_tokens")) && yyjson_is_str(v)) {
        r->source_tokens = yy_str(v);
    }
    if ((v = yyjson_obj_get(obj, "source_start")) && yyjson_is_num(v)) {
        r->source_start = (float) yyjson_get_num(v);
    }
    if ((v = yyjson_obj_get(obj, "source_end")) && yyjson_is_num(v)) {
        r->source_end = (float) yyjson_get_num(v);
    }
    if ((v = yyjson_obj_get(obj, "adapters")) && yyjson_is_arr(v)) {
        size_t       i, n;
        yyjson_val * item;
        yyjson_arr_foreach(v, i, n, item) {
            yyjson_val * name  = yyjson_obj_get(item, "name");
            yyjson_val * scale = yyjson_obj_get(item, "scale");
            if (name && yyjson_is_str(name)) {
                r->adapters.push_back(
                    { yy_str(name), scale && yyjson_is_num(scale) ? (float) yyjson_get_num(scale) : 1.0f });
            }
        }
    }
    if ((v = yyjson_obj_get(obj, "harmony")) && !yyjson_is_null(v)) {   // HERESY 1606: refused here, said by the server (a 400)
        if (!request_parse_harmony(v, &r->harmony, &r->harmony_error)) {
            r->harmony = Yue2Harmony();
        }
    }
    if ((v = yyjson_obj_get(obj, "abc_continue")) && yyjson_is_bool(v)) {   // HERESY 1608
        r->abc_continue = yyjson_get_bool(v);
    }
}

bool request_parse_json(Yue2Request * r, const char * json) {
    request_init(r);
    yyjson_doc * doc = yyjson_read(json, strlen(json), 0);
    if (!doc) {
        fprintf(stderr, "[Request] ERROR: malformed JSON\n");
        return false;
    }
    yyjson_val * root = yyjson_doc_get_root(doc);
    if (!yyjson_is_obj(root)) {
        fprintf(stderr, "[Request] ERROR: root is not an object\n");
        yyjson_doc_free(doc);
        return false;
    }
    request_parse_obj(root, r);
    yyjson_doc_free(doc);
    return true;
}

bool request_parse(Yue2Request * r, const char * path) {
    request_init(r);
    yyjson_doc * doc = yyjson_read_file(path, 0, NULL, NULL);
    if (!doc) {
        fprintf(stderr, "[Request] ERROR: cannot read %s\n", path);
        return false;
    }
    yyjson_val * root = yyjson_doc_get_root(doc);
    if (!yyjson_is_obj(root)) {
        fprintf(stderr, "[Request] ERROR: root is not an object in %s\n", path);
        yyjson_doc_free(doc);
        return false;
    }
    request_parse_obj(root, r);
    yyjson_doc_free(doc);
    fprintf(stderr, "[Request] Parsed %s\n", path);
    return true;
}

std::string request_to_json(const Yue2Request * r, bool sparse) {
    Yue2Request d;
    request_init(&d);

    yyjson_mut_doc * doc  = yyjson_mut_doc_new(NULL);
    yyjson_mut_val * root = yyjson_mut_obj(doc);
    yyjson_mut_doc_set_root(doc, root);

    if (!sparse || r->style != d.style) {
        yyjson_mut_obj_add_strncpy(doc, root, "style", r->style.c_str(), r->style.size());
    }
    if (!sparse || r->lyrics != d.lyrics) {
        yyjson_mut_obj_add_strncpy(doc, root, "lyrics", r->lyrics.c_str(), r->lyrics.size());
    }
    if (!sparse || r->abc != d.abc) {
        yyjson_mut_obj_add_strncpy(doc, root, "abc", r->abc.c_str(), r->abc.size());
    }
    if (!sparse || r->cot != d.cot) {
        yyjson_mut_obj_add_strncpy(doc, root, "cot", r->cot.c_str(), r->cot.size());
    }
    if (!sparse || r->duration != d.duration) {
        yyjson_mut_obj_add_real(doc, root, "duration", r->duration);
    }
    if (!sparse || r->lm_seed != d.lm_seed) {
        yyjson_mut_obj_add_sint(doc, root, "lm_seed", r->lm_seed);
    }
    if (!sparse || r->seed != d.seed) {
        yyjson_mut_obj_add_sint(doc, root, "seed", r->seed);
    }
    if (r->abc_seed >= -1) {   // HERESY 3156: only when said: a request or a take without it draws its score on lm_seed
        yyjson_mut_obj_add_sint(doc, root, "abc_seed", r->abc_seed);
    }
    if (!sparse || r->solver != d.solver) {
        yyjson_mut_obj_add_strncpy(doc, root, "solver", r->solver.c_str(), r->solver.size());
    }
    if (!sparse || r->steps != d.steps) {
        yyjson_mut_obj_add_int(doc, root, "steps", r->steps);
    }
    if (!sparse || r->lm_batch_size != d.lm_batch_size) {
        yyjson_mut_obj_add_int(doc, root, "lm_batch_size", r->lm_batch_size);
    }
    if (!sparse || r->synth_batch_size != d.synth_batch_size) {
        yyjson_mut_obj_add_int(doc, root, "synth_batch_size", r->synth_batch_size);
    }
    add_sampling(doc, root, "abc_sampling", r->abc_sampling, d.abc_sampling, sparse);
    add_sampling(doc, root, "semantic_sampling", r->semantic_sampling, d.semantic_sampling, sparse);
    if (!sparse || r->semantic_tokens != d.semantic_tokens) {
        yyjson_mut_obj_add_strncpy(doc, root, "semantic_tokens", r->semantic_tokens.c_str(), r->semantic_tokens.size());
    }
    if (!r->semantic_keep.empty()) {   // HERESY 1037: written only when used
        yyjson_mut_obj_add_strncpy(doc, root, "semantic_keep", r->semantic_keep.c_str(), r->semantic_keep.size());
    }
    if (!r->backbone.empty()) {   // HERESY 1661: written only when used
        yyjson_mut_obj_add_strncpy(doc, root, "backbone", r->backbone.c_str(), r->backbone.size());
    }
    if (r->end_at > 0.0f) {   // HERESY 1169: written only when used
        yyjson_mut_obj_add_real(doc, root, "end_at", r->end_at);
    }
    if (r->fade_out > 0.0f) {
        yyjson_mut_obj_add_real(doc, root, "fade_out", r->fade_out);
    }
    if (r->fade_in > 0.0f) {   // HERESY 1324
        yyjson_mut_obj_add_real(doc, root, "fade_in", r->fade_in);
    }
    if (!sparse || r->cfg_scale != d.cfg_scale) {
        yyjson_mut_obj_add_real(doc, root, "cfg_scale", r->cfg_scale);
    }
    if (!sparse || r->cfg_lyrics != d.cfg_lyrics) {   // HERESY 1397
        yyjson_mut_obj_add_real(doc, root, "cfg_lyrics", r->cfg_lyrics);
    }
    if (r->score_planned) {   // HERESY 1618: written only when used
        yyjson_mut_obj_add_bool(doc, root, "score_planned", true);
    }
    if (r->instrumental >= 0) {   // HERESY 2153: written whenever the request said it (false too), never when it did not, even in a full write
        yyjson_mut_obj_add_bool(doc, root, "instrumental", r->instrumental == 1);
    }
    if (r->free_tempo) {   // HERESY 1416: written only when used
        yyjson_mut_obj_add_bool(doc, root, "free_tempo", true);
    }
    if (r->nar_ladder) {   // HERESY 1768: written only when used
        yyjson_mut_obj_add_bool(doc, root, "nar_ladder", true);
    }
    if (r->nar_pieces) {   // HERESY 2509: written only when used
        yyjson_mut_obj_add_bool(doc, root, "nar_pieces", true);
    }
    if (r->vocal_octave != 0) {   // HERESY 1743: written only when used
        yyjson_mut_obj_add_int(doc, root, "vocal_octave", r->vocal_octave);
    }
    if (!sparse || r->output_format != d.output_format) {
        yyjson_mut_obj_add_strncpy(doc, root, "output_format", r->output_format.c_str(), r->output_format.size());
    }
    if (!sparse || r->peak_clip != d.peak_clip) {
        yyjson_mut_obj_add_int(doc, root, "peak_clip", r->peak_clip);
    }
    if (!sparse || r->mp3_bitrate != d.mp3_bitrate) {
        yyjson_mut_obj_add_int(doc, root, "mp3_bitrate", r->mp3_bitrate);
    }
    // Local additions (console): the same fields, written back (strengths rounded to 3 decimals)
    if (!sparse || r->title != d.title) {
        yyjson_mut_obj_add_strncpy(doc, root, "title", r->title.c_str(), r->title.size());
    }
    if (!r->preset.empty()) {   // HERESY 3156: the preset it was sung under, and «changed» only when it was
        yyjson_mut_obj_add_strncpy(doc, root, "preset", r->preset.c_str(), r->preset.size());
        if (r->preset_changed) {
            yyjson_mut_obj_add_bool(doc, root, "preset_changed", true);
        }
    }
    if (!sparse || r->vae != d.vae) {
        yyjson_mut_obj_add_strncpy(doc, root, "vae", r->vae.c_str(), r->vae.size());
    }
    if (!sparse || !r->sliders.empty()) {
        yyjson_mut_val * list = yyjson_mut_arr(doc);
        for (const Yue2SliderChoice & c : r->sliders) {
            yyjson_mut_val * item = yyjson_mut_obj(doc);
            yyjson_mut_obj_add_strncpy(doc, item, "id", c.id.c_str(), c.id.size());
            yyjson_mut_obj_add_real(doc, item, "strength", c.strength);
            request_curve_out(doc, item, c.curve);  // HERESY 1166: its curve, so a take made again runs the same
            yyjson_mut_arr_append(list, item);
        }
        yyjson_mut_obj_add_val(doc, root, "sliders", list);
    }
    if (!sparse || !r->loras.empty()) {
        yyjson_mut_val * list = yyjson_mut_arr(doc);
        for (const Yue2LoraChoice & c : r->loras) {
            yyjson_mut_val * item = yyjson_mut_obj(doc);
            yyjson_mut_obj_add_strncpy(doc, item, "id", c.id.c_str(), c.id.size());
            yyjson_mut_obj_add_real(doc, item, "ar", std::round((double) c.ar * 1000.0) / 1000.0);
            yyjson_mut_obj_add_real(doc, item, "nar", std::round((double) c.nar * 1000.0) / 1000.0);
            request_curve_out(doc, item, c.curve);  // HERESY 1447: its wave and its budget, so a take made again runs the same
            if (c.group >= 0) {
                yyjson_mut_obj_add_int(doc, item, "group", c.group);
            }
            yyjson_mut_arr_append(list, item);
        }
        yyjson_mut_obj_add_val(doc, root, "loras", list);
    }
    if (!r->lora_groups.empty()) {
        yyjson_mut_val * list = yyjson_mut_arr(doc);
        for (const Yue2LoraGroup & g : r->lora_groups) {
            yyjson_mut_val * item = yyjson_mut_obj(doc);
            yyjson_mut_obj_add_real(doc, item, "cap", std::round((double) g.cap * 1000.0) / 1000.0);
            yyjson_mut_obj_add_real(doc, item, "cap_nar", std::round((double) g.cap_nar * 1000.0) / 1000.0);
            yyjson_mut_obj_add_str(doc, item, "mode", g.mode == 1 ? "order" : "share");
            yyjson_mut_arr_append(list, item);
        }
        yyjson_mut_obj_add_val(doc, root, "lora_groups", list);
    }
    if (!sparse || r->plan_only != d.plan_only) {
        yyjson_mut_obj_add_bool(doc, root, "plan_only", r->plan_only);
    }
    if (!sparse || r->score_fill != d.score_fill) {   // HERESY 2631
        yyjson_mut_obj_add_bool(doc, root, "score_fill", r->score_fill);
    }
    if (!sparse || r->score_guard != d.score_guard) {
        yyjson_mut_obj_add_bool(doc, root, "score_guard", r->score_guard);
    }
    if (!sparse || r->plan_retries != d.plan_retries) {   // HERESY 3108
        yyjson_mut_obj_add_int(doc, root, "plan_retries", r->plan_retries);
    }
    if (!r->plan_retried.empty()) {   // HERESY 3108: written only when a plan was broken and planned again
        yyjson_mut_val * list = yyjson_mut_arr(doc);
        for (const Yue2PlanTry & t : r->plan_retried) {
            yyjson_mut_val * item = yyjson_mut_obj(doc);
            yyjson_mut_obj_add_sint(doc, item, "seed", t.seed);
            yyjson_mut_obj_add_strncpy(doc, item, "why", t.why.c_str(), t.why.size());
            yyjson_mut_arr_append(list, item);
        }
        yyjson_mut_obj_add_val(doc, root, "plan_retried", list);
    }
    if (r->plan_seed >= 0) {   // HERESY 3108
        yyjson_mut_obj_add_sint(doc, root, "plan_seed", r->plan_seed);
    }
    if (!sparse || r->parent != d.parent) {
        yyjson_mut_obj_add_strncpy(doc, root, "parent", r->parent.c_str(), r->parent.size());
    }
    if (!r->decode_from.empty()) {   // HERESY 1168: only on its way in; a take's own request never keeps it
        yyjson_mut_obj_add_strncpy(doc, root, "decode_from", r->decode_from.c_str(), r->decode_from.size());
    }
    if (!sparse || r->source_tokens != d.source_tokens) {
        yyjson_mut_obj_add_strncpy(doc, root, "source_tokens", r->source_tokens.c_str(), r->source_tokens.size());
    }
    if (!sparse || r->source_start != d.source_start) {
        yyjson_mut_obj_add_real(doc, root, "source_start", r->source_start);
    }
    if (!sparse || r->source_end != d.source_end) {
        yyjson_mut_obj_add_real(doc, root, "source_end", r->source_end);
    }
    if (!sparse || !r->adapters.empty()) {
        yyjson_mut_val * list = yyjson_mut_arr(doc);
        for (const Yue2Adapter & a : r->adapters) {
            yyjson_mut_val * item = yyjson_mut_arr_add_obj(doc, list);
            yyjson_mut_obj_add_strncpy(doc, item, "name", a.name.c_str(), a.name.size());
            yyjson_mut_obj_add_real(doc, item, "scale", a.scale);
        }
        yyjson_mut_obj_add_val(doc, root, "adapters", list);
    }

    if (!sparse || r->harmony.active()) {   // HERESY 1606
        const Yue2Harmony & h    = r->harmony;
        yyjson_mut_val *    node = yyjson_mut_obj(doc);
        yyjson_mut_obj_add_str(doc, node, "identity", h.by_root ? "root" : "spelling");
        yyjson_mut_obj_add_real(doc, node, "strength", h.strength);
        yyjson_mut_obj_add_int(doc, node, "window", h.window);
        yyjson_mut_obj_add_int(doc, node, "hold_limit", h.hold_limit);
        yyjson_mut_obj_add_real(doc, node, "outside_bonus", h.outside_bonus);
        yyjson_mut_obj_add_real(doc, node, "outside_limit", h.outside_limit);
        yyjson_mut_obj_add_real(doc, node, "section_strength", h.section_strength);
        yyjson_mut_obj_add_int(doc, node, "section_open", h.section_open);
        yyjson_mut_val * names = yyjson_mut_arr(doc);
        for (const std::string & name : h.follow) {
            yyjson_mut_arr_add_strncpy(doc, names, name.c_str(), name.size());
        }
        yyjson_mut_obj_add_val(doc, node, "follow", names);
        yyjson_mut_obj_add_val(doc, root, "harmony", node);
    }

    if (!sparse || r->abc_continue) {   // HERESY 1608
        yyjson_mut_obj_add_bool(doc, root, "abc_continue", r->abc_continue);
    }

    char *      json = yyjson_mut_write(doc, WRITE_FLAGS, NULL);
    std::string out  = json ? json : "{}";
    if (json) {
        free(json);
    }
    yyjson_mut_doc_free(doc);
    return out;
}

static int64_t random_seed() {
    std::random_device rd;
    uint64_t           hi = rd();
    uint64_t           lo = rd();
    return (int64_t) ((((hi << 32) | lo) >> 1));
}

void request_resolve_seed(Yue2Request * r) {
    if (r->lm_seed < 0) {
        r->lm_seed = random_seed();
    }
    if (r->seed < 0) {
        r->seed = random_seed();
    }
    if (r->abc_seed == -1) {   // HERESY 3156: asked random; not said (YUE2_SCORE_SEED_MUSIC) stays the music's
        r->abc_seed = random_seed();
    }
}

Yue2Request request_replay(const Yue2Request & base,
                           const std::string & abc,
                           const std::string & tokens,
                           int                 song,
                           int                 variation) {
    Yue2Request r      = base;
    r.abc              = abc;
    r.semantic_tokens  = tokens;
    r.lm_seed          = base.lm_seed + song;
    r.seed             = base.seed + variation;
    r.lm_batch_size    = 1;
    r.synth_batch_size = 1;
    r.source_tokens    = "";
    r.source_start     = 0.0f;
    r.source_end       = -1.0f;
    r.abc_continue     = false;   // HERESY 1608: the replay holds the whole plan, the opening in it
    return r;
}
