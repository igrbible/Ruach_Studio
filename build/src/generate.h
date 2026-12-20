// generate.h: the two autoregressive stages
//
// One stage prefills B prefixes into KV sets 0..B-1 and decodes them in
// lockstep until each emits its end token or the budget runs out. Sequence i
// draws with seed + i, so its stream only depends on its own seed, and the
// draw is conformant with the reference at equal seed. Both stages restart
// the generator at the request seed, which the release does on purpose.
//
// The decode loop leaves every set holding the complete sequence, end token
// included: a sequence that ends feeds its end token once more, then stays in
// the batch as a passive row past the rows anyone reads, so the graph shape
// holds for the whole loop.
#pragma once

#include "harmony.h"   // HERESY 1606
#include "qwen3-lm.h"
#include "sampling.h"
#include "timer.h"

#include <cstdio>
#include <cstring>
#include <vector>

struct Yue2Generation {
    std::vector<int> tokens;     // emitted content, end token excluded
    bool             truncated;  // the budget ran out before the end token
    // HERESY 2831: the floor stood at the budget (the end token offered at no step: the stage ran to its budget, not to an end it chose),
    // and whether the context's cut below set that budget
    bool             floor_bound = false;
    bool             context_cut = false;
};

// HERESY 3121: the rows a stage's sets fill at most: the longest prefix, every step of the budget (a sequence that ends early stays in the
// batch as a passive row to the last step) and the end token, within the context; the budget is already cut to what the context holds
static long long yue2_stage_rows(size_t longest, int max_tokens, int context) {
    const long long need = (long long) longest + (max_tokens > 0 ? max_tokens : 0) + 1;
    return need < context ? need : context;
}

// Prefill set s with a prefix, or copy the set of an equal prefix already
// prefilled below it. The logits are the LM head rows [row0, row0 + rows).
// HERESY 2090: false when the forward refused (g_qw3lm_error says why)
static bool yue2_prefill(Qwen3LM *                             lm,
                         Qw3lmKvCache *                        kv,
                         const std::vector<std::vector<int>> & prefixes,
                         int                                   first_set,
                         int                                   i,
                         float *                               logits,
                         int                                   row0,
                         int                                   rows,
                         const char *                          label) {
    int   s = first_set + i;
    Timer timer;
    for (int j = 0; j < i; j++) {
        if (prefixes[j] == prefixes[i]) {
            qw3lm_kv_copy(kv, first_set + j, s);
            memcpy(logits + (size_t) s * rows, logits + (size_t) (first_set + j) * rows, (size_t) rows * sizeof(float));
            fprintf(stderr, "[AR] %s song %d: %zu tokens copied from song %d, %.0f ms\n", label, i, prefixes[i].size(),
                    j, timer.ms());
            return true;
        }
    }
    qw3lm_kv_trim(kv, s, 0);
    if (!qw3lm_forward(lm, kv, prefixes[i].data(), (int) prefixes[i].size(), s, logits + (size_t) s * rows, row0, rows)) {
        return false;
    }
    fprintf(stderr, "[AR] %s song %d: %zu tokens prefilled, %.0f ms\n", label, i, prefixes[i].size(), timer.ms());
    return true;
}

// Guidance of exactly one keeps a single branch, which is the nominal path in
// melody and full mode. Anything else prefills the unconditional prefixes into
// KV sets B..2B-1 and decodes both branches in the same batched forward, the
// conditional and unconditional logits combining before the distribution.
static bool yue2_generate(Qwen3LM *                             lm,
                          Qw3lmKvCache *                        kv,
                          const std::vector<std::vector<int>> & prefixes,
                          const std::vector<std::vector<int>> & negatives,
                          float                                 cfg_scale,
                          const Yue2Sampling &                  s_in,
                          int64_t                               seed,
                          Yue2Phase                             phase,
                          std::vector<Yue2Generation> *         out,
                          bool (*cancelled)(void *) = nullptr,
                          void * cancel_data        = nullptr,
                          const std::vector<std::vector<int>> * lyricless = nullptr,
                          float                                 lyrics_scale = -1.0f,
                          const Yue2HarmonyPlan *               harmony      = nullptr) {   // HERESY 1606
    const int B       = (int) prefixes.size();
    const int context = kv->cfg.max_seq_len;
    // HERESY 1397: the lyrics' own scale: a third branch, the prompt without its lyrics, in KV sets 2B..3B-1
    const bool split  = lyricless && (int) lyricless->size() == B && lyrics_scale >= 0.0f && lyrics_scale != cfg_scale;
    bool      guided  = cfg_scale != 1.0f || split;
    if (guided && (int) negatives.size() != B) {
        fprintf(stderr, "[AR] FATAL: guidance %.3f needs an unconditional prefix per sequence\n", (double) cfg_scale);
        g_qw3lm_error = "the guidance has no prompt to stand against";   // HERESY 3474
        return false;
    }
    // Every set holds its prefix, the budget and the end token.
    // HERESY 1032: a budget that does not fit beside the prefix is cut to what does, instead of a
    // FATAL: a long speech asks for 15 minutes and gets what the context holds (a song that runs
    // into the cut is marked truncated, as at any budget). Only a prefix with no room left fails.
    Yue2Sampling s   = s_in;
    bool         cut = false;   // HERESY 2831
    size_t       longest_all = 0;   // HERESY 3121: the longest prefix of every set, the cache's rows counted from it
    for (int i = 0; i < B; i++) {
        size_t longest = guided && negatives[i].size() > prefixes[i].size() ? negatives[i].size() : prefixes[i].size();
        if (split && (*lyricless)[i].size() > longest) {
            longest = (*lyricless)[i].size();
        }
        longest_all = longest > longest_all ? longest : longest_all;
        int    room    = context - (int) longest - 1;
        if (room < 1) {
            fprintf(stderr, "[AR] FATAL: prefix %zu leaves no room in context %d\n", longest, context);
            g_qw3lm_error = "the prompt takes " + std::to_string(longest) + " tokens and leaves no room in the context of " + std::to_string(context);   // HERESY 3474
            return false;
        }
        if (s.max_tokens > room) {
            fprintf(stderr, "[AR] Budget %d cut to %d: prefix %zu + end fill the rest of context %d\n", s.max_tokens, room,
                    longest, context);
            s.max_tokens = room;
            cut          = true;
            if (s.min_tokens >= s.max_tokens && s_in.min_tokens < s_in.max_tokens) {   // HERESY 2831: said, never silent
                fprintf(stderr, "[AR] Floor %d at the cut budget %d: the end token is banned for the whole run, the stage runs to the context's end\n",
                        s.min_tokens, s.max_tokens);
            }
            if (s.min_tokens > s.max_tokens) {
                s.min_tokens = s.max_tokens;
            }
        }
    }

    const int N = split ? 3 * B : guided ? 2 * B : B;
    // HERESY 3121: the sets of this stage, each of the rows it can fill (yue2_stage_rows), not the whole context
    if (!qw3lm_kv_reserve(kv, N, yue2_stage_rows(longest_all, s.max_tokens, context))) {
        return false;
    }

    // The LM head only computes the rows the phase samples from
    int row0, rows;
    yue2_phase_rows(phase, &row0, &rows);
    int          end   = phase == YUE2_PHASE_ABC ? YUE2_ABC_END : YUE2_MUSIC_END;
    const char * label = phase == YUE2_PHASE_ABC ? "Score" : "Semantic";
    Timer        timer;

    // Logits in KV set order, [cond 0..B-1, uncond B..2B-1], the prefills and
    // the decode steps writing the same rows
    std::vector<float> batched((size_t) N * rows);
    std::vector<int>   kv_sets(N);
    for (int i = 0; i < N; i++) {
        kv_sets[i] = i;
    }

    if (phase == YUE2_PHASE_SEMANTIC) {
        sliders_progress(lm->sliders, 0, s.max_tokens);   // HERESY 1166: the curves at the start of the music
        lora_rt_progress(lm->lora_rt, 0, s.max_tokens);   // HERESY 1447: and the LoRAs' waves
    }
    Timer prefill_timer;
    for (int i = 0; i < B; i++) {   // HERESY 2090: a refused prefill ends the run, never a decode over a cache it did not fill
        if (!yue2_prefill(lm, kv, prefixes, 0, i, batched.data(), row0, rows, label)) {
            return false;
        }
    }
    if (guided) {
        for (int i = 0; i < B; i++) {
            if (!yue2_prefill(lm, kv, negatives, B, i, batched.data(), row0, rows, "Unconditional")) {
                return false;
            }
        }
    }
    if (split) {
        for (int i = 0; i < B; i++) {
            if (!yue2_prefill(lm, kv, *lyricless, 2 * B, i, batched.data(), row0, rows, "Without lyrics")) {
                return false;
            }
        }
    }
    fprintf(stderr, "[AR] %s prefill: %.0f ms, CFG=%.2f%s, top_k=%d, budget=%d, songs=%d, batch=%d\n", label,
            prefill_timer.ms(), (double) cfg_scale, split ? (", lyrics " + std::to_string(lyrics_scale).substr(0, 4)).c_str() : "",
            s.top_k, s.max_tokens, B, N);

    out->assign((size_t) B, { {}, true });
    for (Yue2Generation & g : *out) {   // HERESY 2831
        g.floor_bound = s.min_tokens >= s.max_tokens;
        g.context_cut = cut;
    }

    // Forwards a sequence still owes once it stops drawing: one for its end
    // token, two when the budget cut it on a content token. Negative while
    // it draws, zero once sealed.
    std::vector<int>           owed(B, -1);
    std::vector<int>           tokens(N);
    std::vector<float>         mixed(guided ? (size_t) rows : 0);
    std::vector<Yue2Candidate> candidates;
    // HERESY 1606: chord variety and section order of the plan, off unless asked for (timoncool/yue2.cpp 1e21e63)
    const bool                    steered = harmony && phase == YUE2_PHASE_ABC && harmony->cfg.active();
    std::vector<Yue2HarmonyState> chords(steered ? (size_t) B : 0);
    std::vector<float>            steered_logits;
    int                        step = 0;
    for (;; step++) {
        if (cancelled && cancelled(cancel_data)) {
            fprintf(stderr, "[AR] Cancelled at step %d\n", step);
            return false;
        }
        bool pending = false;
        for (int i = 0; i < B; i++) {
            Yue2Generation & g = (*out)[i];
            if (owed[i] < 0) {
                const float * cond   = batched.data() + (size_t) i * rows;
                const float * logits = cond;
                if (split) {                     // HERESY 1397: the style's pull and the lyrics' pull, each at its own scale
                    const float * uncond = batched.data() + (size_t) (B + i) * rows;
                    const float * styled = batched.data() + (size_t) (2 * B + i) * rows;
                    for (int k = 0; k < rows; k++) {
                        mixed[k] = uncond[k] + cfg_scale * (styled[k] - uncond[k]) + lyrics_scale * (cond[k] - styled[k]);
                    }
                    logits = mixed.data();
                } else if (guided) {
                    const float * uncond = batched.data() + (size_t) (B + i) * rows;
                    for (int k = 0; k < rows; k++) {
                        mixed[k] = uncond[k] + cfg_scale * (cond[k] - uncond[k]);
                    }
                    logits = mixed.data();
                }
                if (steered) {   // HERESY 1606: the ABC rows start at id 0, so the content ids index the logits as they are
                    yue2_harmony_feed(*harmony, &chords[(size_t) i], g.tokens);
                    if (yue2_harmony_apply(*harmony, &chords[(size_t) i], logits, rows, std::max(64, s.top_k), &steered_logits)) {
                        logits = steered_logits.data();
                    }
                }
                yue2_distribution(logits, s, g.tokens, step, phase, candidates);
                int token = yue2_draw(candidates, seed + i, step);
                tokens[i] = token;
                if (token == end) {
                    g.truncated = false;
                    owed[i]     = 1;
                    fprintf(stderr, "[AR] %s song %d: end token at step %d\n", label, i, step);
                } else {
                    g.tokens.push_back(token);
                    if ((int) g.tokens.size() >= s.max_tokens) {
                        owed[i] = 2;
                    }
                }
            } else {
                tokens[i] = end;
            }
            if (guided) {
                tokens[B + i] = tokens[i];
            }
            if (split) {
                tokens[2 * B + i] = tokens[i];
            }
            pending = pending || owed[i] != 0;
        }
        if (!pending) {
            break;
        }
        if ((step % 100) == 0) {
            fprintf(stderr, "[AR] %s %d/%d\n", label, step, s.max_tokens);
        }
        if (phase == YUE2_PHASE_SEMANTIC) {
            sliders_progress(lm->sliders, step + 1, s.max_tokens);   // HERESY 1166: each slider where its curve is now
            lora_rt_progress(lm->lora_rt, step + 1, s.max_tokens);   // HERESY 1447: each LoRA where its wave is now
        }
        if (!qw3lm_forward_batch(lm, kv, tokens.data(), kv_sets.data(), N, batched.data(), row0, rows)) {   // HERESY 2090
            return false;
        }
        for (int i = 0; i < B; i++) {
            if (owed[i] > 0) {
                owed[i]--;
            }
        }
    }

    size_t total = 0;
    for (int i = 0; i < B; i++) {
        const Yue2Generation & g = (*out)[i];
        total += g.tokens.size();
        fprintf(stderr, "[AR] %s song %d: %zu tokens%s\n", label, i, g.tokens.size(),
                g.truncated ? " (truncated)" : "");
    }
    fprintf(stderr, "[AR] %s: %zu tokens over %d songs, %d steps, %.1f s (%.1f ms/step)\n", label, total, B, step,
            timer.ms() / 1000.0, step > 0 ? timer.ms() / step : 0.0);
    return true;
}
