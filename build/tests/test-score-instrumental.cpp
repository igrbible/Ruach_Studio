// test-score-instrumental.cpp: an instrumental's score as the page sings it, made by the engine (HERESY 3499), pure CPU, no model.
//
// The vocal line's notes moved to the instrument, the section tags as lyrics, the mode by the chords, the style with «Instrumental» in front:
// the page's own answers (score-instrumental-cases.h) byte for byte, its refusals in the same words; and the prompt the music half would read,
// token by token, the same as from the page's request. What must stay as it was stays: no note in the vocal line, or a score moved already.
//
// usage: test-score-instrumental                    (exit 0 when every case holds)
//        test-score-instrumental --against FILE [N] (JSON lines of test-score-instrumental.mjs, «-» the standard input; the first N are the
//                                                    real scores, the rest changed ones: counted apart)

#include "prompt.h"
#include "request.h"
#include "score-instrumental-cases.h"
#include "score-instrumental.h"
#include "yyjson.h"

#include <cstdio>
#include <fstream>
#include <iostream>
#include <string>
#include <vector>

static int g_failed = 0;

static void check(bool ok, const std::string & name, const std::string & detail = "") {
    if (!ok || g_failed >= 0) {
        printf("[%s] %s%s%s\n", ok ? "PASS" : "FAIL", name.c_str(), ok || detail.empty() ? "" : ": ", ok ? "" : detail.c_str());
    }
    g_failed += ok ? 0 : 1;
}

// The prompts of a song as pipeline_generate assembles them (the conditional one, the one without lyrics, the unconditional). A letter is a
// token here: the real tokenizer is a function of the text alone, so the same text is the same ids
static std::vector<std::vector<int>> prompts(const Yue2Request & r, const std::string & score) {
    auto encode = [](const std::string & text) {
        return std::vector<int>(text.begin(), text.end());
    };
    Yue2Cot cot = YUE2_COT_OFF;
    yue2_cot_parse(r.cot, &cot);
    const std::vector<int> ids = encode(score);
    return { yue2_build_prompt_ids(encode, cot, r.style, r.lyrics, &ids), yue2_build_prompt_ids(encode, cot, r.style, std::string(), &ids),
             yue2_build_negative_ids(encode, cot, &ids) };
}

// the request as the engine reads it once the score is made ready (the pipeline's rule)
static Yue2Request as_sung(Yue2Request r) {
    const Yue2InsSung s = yue2_score_instrumental(r.abc, r.style);
    if (s.vocal_moved > 0) {
        r.abc    = s.score;
        r.lyrics = s.lyrics;
        r.style  = s.style;
        r.cot    = s.cot;
    }
    return r;
}

static std::string convert(const std::string & abc, Yue2InsCheck * said, std::string * error) {
    try {
        return yue2_ins_convert(abc, said);
    } catch (const Yue2InsError & e) {
        *error = e.what();
        return "";
    }
}

static void cases() {
    for (const Yue2InsCase & c : YUE2_INS_CASES) {
        const std::string what = c.what;
        Yue2InsCheck      said;
        std::string       error;
        const std::string out = convert(c.abc, &said, &error);
        check(out == c.out && error == c.error, what + ": the converter as the page's", "«" + out + "» «" + error + "»");
        const Yue2InsSung s = yue2_score_instrumental(c.abc, c.style);
        if (c.vocal == 0) {
            check(s.vocal_moved == 0 && s.refused.empty(), "  nothing in the vocal line: left as it is, with nothing to say", s.refused);
        } else if (*c.sent_error) {
            check(s.vocal_moved == 0 && s.refused == c.sent_error, "  refused as the page refuses it, and said", s.refused);
        } else {
            check(s.score == c.sent_abc && s.lyrics == c.sent_lyrics && s.style == c.sent_style && s.cot == c.sent_cot && s.vocal_moved > 0 && s.refused.empty(),
                  "  the score, the tags, the style and the mode of the page's request", s.lyrics + s.style + s.cot + s.refused);
            const Yue2InsSung again = yue2_score_instrumental(s.score, s.style);
            check(again.vocal_moved == 0 && again.refused.empty(), "  moved once: sung again it stays as it is", again.refused);
        }
    }
    check(yue2_ins_silence("% silence\r\n% Silence\n% silence \n% silences\n") == "% intro\r\n% intro\n% silence \n% silences\n", "«% silence» alone is the intro", "");
    std::string long_bar = YUE2_INS_CASES[0].abc, error;
    long_bar.replace(long_bar.find("M:4/4"), 5, "M:99999999/4");
    check(convert(long_bar, nullptr, &error).empty() && error.find("Unsupported meter") == 0, "a bar of a hundred million beats is refused, not written out", error);
    std::string held = YUE2_INS_CASES[0].abc;   // a chord held over thousands of long bars: a few KB in, tens of MB out
    held += "V: Vocal\nM:4096/1\nZ|\nV: Ins\nM:4096/1\nZ|\n";
    for (int i = 0; i < 1000; i++) {
        held += "V: Vocal\nZ4|\nV: Ins\nZ4|\n";
    }
    const Yue2InsSung s = yue2_score_instrumental(held, "");
    check(s.vocal_moved == 0 && s.refused == "The score comes out too long to sing", "a score that would come out longer than any context is refused, and said", s.refused);
}

static std::string str(yyjson_val * row, const char * key) {
    yyjson_val * v = yyjson_obj_get(row, key);
    return yyjson_is_str(v) ? std::string(yyjson_get_str(v), yyjson_get_len(v)) : "";
}

struct Tally {
    int scores = 0, vocal = 0, converted = 0, refused = 0, moved = 0, prompts = 0, quiet = 0, warned = 0, differ = 0;
};

static void against(std::istream & in, int real) {
    Tally       both[2];
    std::string line;
    for (int n = 0; std::getline(in, line); n++) {
        yyjson_doc * doc = yyjson_read(line.c_str(), line.size(), 0);
        if (!doc) {
            check(false, "row " + std::to_string(n) + " is not JSON");
            continue;
        }
        yyjson_val *      row = yyjson_doc_get_root(doc);
        Tally &           t   = both[n < real ? 0 : 1];
        const std::string abc = str(row, "abc"), sent = str(row, "request");
        const int         vocal = yyjson_get_int(yyjson_obj_get(row, "vocal"));
        Yue2InsCheck      said;
        std::string       error, wrong;
        const std::string out = convert(abc, &said, &error);
        t.scores++;
        t.vocal += vocal > 0;
        (out.empty() ? t.refused : t.converted)++;
        if (out != str(row, "out")) {
            wrong += " the score;";
        }
        if (error != str(row, "error")) {
            wrong += " the refusal «" + error + "» against «" + str(row, "error") + "»;";
        }
        if (!out.empty() && (yue2_ins_lyric_tags(out) != str(row, "tags") || yue2_ins_mode(out) != str(row, "mode") ||
                             said.vocal_notes != yyjson_get_int(yyjson_obj_get(row, "moved")) || said.ins_trimmed != yyjson_get_int(yyjson_obj_get(row, "trimmed")))) {
            wrong += " the tags, the mode or the counts;";
        }
        // the whole way: the request an API client sends, and the one the page would send, to the same prompt
        Yue2Request r;
        request_init(&r);
        r.abc            = abc;
        r.style          = str(row, "style");
        r.lyrics         = "[Verse]\nwords that are not sung\n";
        r.cot            = str(row, "cot");
        r.instrumental   = 1;
        const Yue2InsSung s   = yue2_score_instrumental(r.abc, r.style);
        const Yue2Request own = as_sung(r);
        if (s.vocal_moved > 0) {
            t.moved++;
            Yue2Request page;
            if (sent.empty() || !request_parse_json(&page, sent.c_str())) {
                wrong += " moved here, refused by the page;";
            } else if (prompts(own, own.abc) != prompts(as_sung(page), as_sung(page).abc) || as_sung(page).abc != page.abc || as_sung(page).style != page.style) {
                wrong += " the prompt;";
            } else {
                t.prompts++;
            }
        } else {
            (s.refused.empty() ? t.quiet : t.warned)++;
            if (own.abc != r.abc || own.style != r.style || own.lyrics != r.lyrics || own.cot != r.cot || prompts(own, own.abc) != prompts(r, abc)) {
                wrong += " a request that had to stay as it was;";
            }
            if (vocal > 0 && (s.refused.empty() || s.refused != str(row, "request_error"))) {
                wrong += " a vocal line kept with nothing said, or not in the page's words;";
            }
            if (vocal == 0 && !s.refused.empty()) {
                wrong += " a warning over a score with no vocal note;";
            }
        }
        if (!wrong.empty()) {
            t.differ++;
            if (both[0].differ + both[1].differ <= 20) {
                printf("[DIFF] row %d:%s\n", n, wrong.c_str());
            }
        }
        yyjson_doc_free(doc);
    }
    for (int k = 0; k < 2; k++) {
        const Tally & t = both[k];
        if (t.scores) {
            printf("%s: %d scores; the converter: %d converted, %d refused by both; the vocal line holds notes in %d; as the engine sings them: %d moved (%d "
                   "prompts the same as the page's), %d refused and said, %d as they were; %d differ\n", k ? "changed scores" : "real scores", t.scores,
                   t.converted, t.refused, t.vocal, t.moved, t.prompts, t.warned, t.quiet, t.differ);
        }
        g_failed += t.differ;
    }
}

int main(int argc, char ** argv) {
    if (argc > 2 && std::string(argv[1]) == "--against") {
        std::ifstream file;
        const bool    in = std::string(argv[2]) == "-";
        if (!in) {
            file.open(argv[2]);
        }
        against(in ? std::cin : file, argc > 3 ? atoi(argv[3]) : 1 << 30);
    } else {
        cases();
    }
    printf("%s\n", g_failed ? "FAILED" : "all cases hold");
    return g_failed ? 1 : 0;
}
