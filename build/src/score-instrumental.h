// score-instrumental.h: an instrumental's score as the page sings it (HERESY 3499): the notes of the Vocal line moved to the instrument, the
// lyrics the score's own section tags. A port of the page's tools/console/instrumental.js (parse, convert, lyricTags, mode, style), the
// official YuE2 instrumental recipe, with its strictness: what is outside the native two-voice dialect is refused, never guessed, and every
// conversion reads its own output back and checks that no note, bar, tempo or chord changed. The same text out, byte for byte
// (tests/test-score-instrumental.cpp; against the JavaScript itself, tests/test-score-instrumental.mjs). Pure C++, no ggml.
//
// Times are quarter notes in doubles: the dialect holds only power-of-two subdivisions, so they are exact, as in the page.
#pragma once

#include "score-guard.h"   // yue2_score_bars: the Vocal line of a score the parser refuses

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <map>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>

// what a take says when its score has notes in the Vocal line and the converter refused it (score_warning; why in brackets after it)
#define YUE2_SCORE_VOCAL_KEPT "the vocal line could not be moved to the instrument, sung as written"

struct Yue2InsNote {
    double start;
    int    pitch;
    double length;
};

struct Yue2InsBar {
    double start, length;
    int    n, d;   // its meter
};

struct Yue2InsVoice {
    int                                         meter_n = 4, meter_d = 4;
    std::string                                 key;
    double                                      time = 0.0;
    std::vector<Yue2InsNote>                    notes;
    std::vector<Yue2InsBar>                     bars;
    std::vector<std::pair<double, std::string>> chords, keys;
    bool                                        pending = false;   // a tie open at the end of what was read
    int                                         pending_pitch = 0, pending_written = 0;
};

struct Yue2InsScore {
    double                           unit = 1.0 / 32.0;   // L:, a fraction of a whole note
    long                             bpm  = 120;
    bool                             free = false;        // no tempo written (HERESY 1416), read at the nominal 120
    Yue2InsVoice                     voices[2];           // Vocal, Ins
    std::vector<std::string>         lines;
    std::map<size_t, int>            music_lines;         // line -> voice
};

struct Yue2InsError : std::runtime_error {
    using std::runtime_error::runtime_error;
};

static void yue2_ins_fail(bool condition, const std::string & message) {
    if (condition) {
        throw Yue2InsError(message);
    }
}

// a piece of the score in a message: ASCII alone and never long, so a garbled score's half-cut character never breaks the JSON that carries it
static std::string yue2_ins_shown(const std::string & s) {
    std::string out = s.substr(0, 160);
    for (char & c : out) {
        if ((unsigned char) c < 0x20 || (unsigned char) c > 0x7e) {
            c = '?';
        }
    }
    return out;
}

static std::string yue2_ins_number(double v) {   // as the page writes one: the shortest digits that read back
    char buf[40];
    for (int p = 1; p <= 17; p++) {
        snprintf(buf, sizeof buf, "%.*g", p, v);
        if (strtod(buf, nullptr) == v) {
            break;
        }
    }
    return buf;
}

// JavaScript's white space (\s, trim()) at this byte: its length in bytes, 0 for none
static size_t yue2_ins_space(const std::string & s, size_t i) {
    const unsigned char c = (unsigned char) s[i];
    if (c == ' ' || (c >= 9 && c <= 13)) {
        return 1;
    }
    if (c == 0xC2 && i + 1 < s.size() && (unsigned char) s[i + 1] == 0xA0) {
        return 2;
    }
    if (c >= 0xE1 && c <= 0xEF && i + 2 < s.size()) {
        const unsigned cp = ((c & 0x0Fu) << 12) | (((unsigned char) s[i + 1] & 0x3Fu) << 6) | ((unsigned char) s[i + 2] & 0x3Fu);
        if (cp == 0x1680 || (cp >= 0x2000 && cp <= 0x200A) || cp == 0x2028 || cp == 0x2029 || cp == 0x202F || cp == 0x205F || cp == 0x3000 || cp == 0xFEFF) {
            return 3;
        }
    }
    return 0;
}

static std::string yue2_ins_trim(const std::string & s) {
    size_t from = 0, to = 0;
    bool   lead = true;
    for (size_t i = 0; i < s.size();) {
        const size_t w = yue2_ins_space(s, i);
        if (w) {
            i += w;
            from = lead ? i : from;
        } else {
            lead = false;
            to   = ++i;
        }
    }
    return lead ? "" : s.substr(from, to - from);
}

static std::vector<std::string> yue2_ins_split_lines(const std::string & text) {   // at \r\n, \n and \r, as the page does
    std::vector<std::string> lines(1);
    for (size_t i = 0; i < text.size(); i++) {
        if (text[i] == '\n' || text[i] == '\r') {
            i += text[i] == '\r' && i + 1 < text.size() && text[i + 1] == '\n' ? 1 : 0;
            lines.emplace_back();
        } else {
            lines.back() += text[i];
        }
    }
    return lines;
}

static bool yue2_ins_starts(const std::string & s, const char * with) {
    return s.compare(0, strlen(with), with) == 0;
}

static int yue2_ins_natural(char letter) {
    switch (letter) {
        case 'C': return 0;
        case 'D': return 2;
        case 'E': return 4;
        case 'F': return 5;
        case 'G': return 7;
        case 'A': return 9;
        default: return 11;   // B
    }
}

static const char * const YUE2_INS_LETTERS = "CDEFGAB";

struct Yue2InsAccidentals {   // by letter A..G
    int of[7] = { 0, 0, 0, 0, 0, 0, 0 };
};

static Yue2InsAccidentals yue2_ins_key(const std::string & key) {
    static const char * const MAJOR[] = { "Cb", "Gb", "Db", "Ab", "Eb", "Bb", "F", "C", "G", "D", "A", "E", "B", "F#", "C#" };
    static const char * const MINOR[] = { "Abm", "Ebm", "Bbm", "Fm", "Cm", "Gm", "Dm", "Am", "Em", "Bm", "F#m", "C#m", "G#m", "D#m", "A#m" };
    for (int i = 0; i < 15; i++) {
        if (key == MAJOR[i] || key == MINOR[i]) {
            Yue2InsAccidentals out;
            const int          count = i - 7;
            const char *       order = count > 0 ? "FCGDAEB" : "BEADGCF";
            for (int k = 0; k < std::abs(count); k++) {
                out.of[order[k] - 'A'] = count > 0 ? 1 : -1;
            }
            return out;
        }
    }
    throw Yue2InsError("Unsupported key '" + yue2_ins_shown(key) + "'; use a standard major or minor K: field");
}

// [1-9][0-9]* from `at`: its end, or `at` when there is none
static size_t yue2_ins_digits(const std::string & s, size_t at) {
    size_t i = at;
    if (i < s.size() && s[i] >= '1' && s[i] <= '9') {
        while (i < s.size() && s[i] >= '0' && s[i] <= '9') {
            i++;
        }
    }
    return i;
}

static long yue2_ins_int(const std::string & digits) {   // past nine digits: larger than anything the dialect takes
    size_t z = digits.find_first_not_of('0');
    if (z == std::string::npos) {
        return 0;
    }
    return digits.size() - z > 9 ? 1999999999L : std::stol(digits.substr(z));
}

static bool yue2_ins_pow2(long n) {
    return n > 0 && (n & (n - 1)) == 0;
}

// the page takes a numerator of any size and would write a chord held over such a bar out in rests until the memory ends: a garbled plan
// must not do that to the engine, so a bar past this is refused here (no real meter comes near it), and so is a score whose bars come out longer
// than any context holds (16 KB of «Z4|» under M:4096/1 and one held chord came out as 18 MB; the longest score of 2250 real ones: 9 KB)
#define YUE2_INS_METER_MOST 4096
#define YUE2_INS_TEXT_MOST  (1u << 20)

static void yue2_ins_meter(const std::string & text, int * n, int * d) {
    const size_t a  = yue2_ins_digits(text, 0);
    const size_t b  = a > 0 && a < text.size() && text[a] == '/' ? yue2_ins_digits(text, a + 1) : 0;
    const bool   ok = b > a + 1 && b == text.size();
    const long   nn = ok ? yue2_ins_int(text.substr(0, a)) : 0;
    yue2_ins_fail(!ok || nn > YUE2_INS_METER_MOST, "Unsupported meter '" + yue2_ins_shown(text) + "'; write an explicit fraction");
    const long dd = yue2_ins_int(text.substr(a + 1));
    yue2_ins_fail(dd > 1024 || !yue2_ins_pow2(dd), "Unsupported meter denominator " + yue2_ins_shown(text.substr(a + 1)));
    *n = (int) nn;
    *d = (int) dd;
}

// one of the chord names the model was taught: a root, a quality, a bass
static bool yue2_ins_chord(const std::string & s) {
    static const char * const QUALITIES[]   = { "", "m", "dim", "aug", "7", "maj7", "m7", "dim7", "m7b5", "sus4", "sus2", "6", "m6", "7sus4", "m(maj7)" };
    static const char * const ACCIDENTALS[] = { "", "bb", "##", "b", "#" };
    if (s.empty() || s[0] < 'A' || s[0] > 'G') {
        return false;
    }
    for (const char * acc : ACCIDENTALS) {
        if (s.compare(1, strlen(acc), acc) != 0) {
            continue;
        }
        const size_t q = 1 + strlen(acc);
        for (const char * quality : QUALITIES) {
            if (s.compare(q, strlen(quality), quality) != 0) {
                continue;
            }
            const size_t e = q + strlen(quality);
            if (e == s.size()) {
                return true;
            }
            if (s[e] == '/' && e + 1 < s.size() && s[e + 1] >= 'A' && s[e + 1] <= 'G') {
                const std::string bass = s.substr(e + 2);
                for (const char * b : ACCIDENTALS) {
                    if (bass == b) {
                        return true;
                    }
                }
            }
        }
    }
    return false;
}

static bool yue2_ins_section(const std::string & label) {
    static const char * const KNOWN[] = { "intro", "verse", "pre-chorus", "chorus", "bridge", "interlude", "outro", "instrumental" };
    for (const char * k : KNOWN) {
        if (label == k) {
            return true;
        }
    }
    return false;
}

// "Z", "Z2", "Z3", "Z4": whole bars of rest; 0 when the bar is not that
static int yue2_ins_rest_bars(const std::string & bar) {
    if (bar == "Z") {
        return 1;
    }
    return bar.size() == 2 && bar[0] == 'Z' && bar[1] >= '2' && bar[1] <= '4' ? bar[1] - '0' : 0;
}

static void yue2_ins_bar(const std::string & body, Yue2InsVoice & voice, double unit, const std::string & context) {
    const double length = 4.0 * voice.meter_n / voice.meter_d, start = voice.time;
    double       offset = 0.0;
    std::map<char, int> local;   // the accidentals written in this bar, by letter
    if (body == "Z") {
        yue2_ins_fail(voice.pending, context + ": tie enters a full-measure rest");
        offset = length;
    }
    for (size_t i = 0; body != "Z" && i < body.size();) {
        if (const size_t w = yue2_ins_space(body, i)) {
            i += w;
            continue;
        }
        const size_t at   = i;
        auto         junk = [&]() {
            size_t e = at;
            for (int seen = 0; e < body.size() && seen < 24; seen++) {   // 24 characters, not bytes
                for (e++; e < body.size() && ((unsigned char) body[e] & 0xC0) == 0x80; e++) {
                }
            }
            return Yue2InsError(context + ": unsupported token at '" + yue2_ins_shown(body.substr(at, e - at)) + "'");
        };
        if (body[i] == '"' || body[i] == '[') {   // a chord, or a key written inside the bar
            const bool   chord = body[i] == '"';
            const size_t from  = i + (chord ? 1 : 3);
            const size_t e     = chord || body.compare(i, 3, "[K:") == 0 ? body.find(chord ? '"' : ']', from) : std::string::npos;
            if (e == std::string::npos || (!chord && e == from)) {
                throw junk();
            }
            const std::string said = body.substr(from, e - from);
            i                      = e + 1;
            yue2_ins_fail(offset >= length, context + ": event after the measure end");
            if (chord) {
                yue2_ins_fail(!yue2_ins_chord(said), context + ": unsupported chord '" + yue2_ins_shown(said) + "'");
                voice.chords.push_back({ start + offset, said });
            } else {
                yue2_ins_key(said);
                voice.key = said;
                voice.keys.push_back({ start + offset, said });
                local.clear();
            }
            continue;
        }
        const char  sign = body[i];
        std::string acc;
        if (sign == '^' || sign == '_' || sign == '=') {
            acc = std::string(sign != '=' && i + 1 < body.size() && body[i + 1] == sign ? 2 : 1, sign);
            i += acc.size();
        }
        const char note = i < body.size() ? body[i] : '\0';
        if (!((note >= 'A' && note <= 'G') || (note >= 'a' && note <= 'g') || note == 'z')) {
            throw junk();
        }
        i++;
        int up = 0, down = 0;
        for (; i < body.size() && (body[i] == ',' || body[i] == '\''); i++) {
            (body[i] == ',' ? down : up)++;
        }
        const size_t number = i;
        while (i < body.size() && body[i] >= '0' && body[i] <= '9') {
            i++;
        }
        const long units = i > number ? yue2_ins_int(body.substr(number, i - number)) : 1;
        const bool tie   = i < body.size() && body[i] == '-';
        i += tie ? 1 : 0;
        yue2_ins_fail(offset >= length, context + ": event after the measure end");
        static const long LENGTHS[] = { 1, 2, 3, 4, 6, 8, 12, 16, 24, 32, 48 };
        yue2_ins_fail(std::find(std::begin(LENGTHS), std::end(LENGTHS), units) == std::end(LENGTHS),
                      context + ": unsupported duration " + std::to_string(units) + "; split it into tied supported lengths");
        const double duration = (double) units * unit * 4.0;
        yue2_ins_fail(offset + duration > length, context + ": note/rest exceeds meter duration");
        yue2_ins_fail(up && down, context + ": mixed octave marks");
        if (note == 'z') {
            yue2_ins_fail(!acc.empty() || up || down || tie, context + ": a rest cannot have accidentals, octave marks or ties");
            yue2_ins_fail(voice.pending, context + ": tie enters a rest");
        } else {
            const bool low        = note >= 'a';
            const char letter     = low ? (char) (note - 'a' + 'A') : note;
            const int  written    = 60 + yue2_ins_natural(letter) + (low ? 12 : 0) + 12 * (up - down);
            const auto kept       = local.find(letter);
            int        alteration = kept != local.end() ? kept->second : yue2_ins_key(voice.key).of[letter - 'A'];
            if (!acc.empty()) {
                alteration    = acc[0] == '=' ? 0 : (acc[0] == '^' ? 1 : -1) * (int) acc.size();
                local[letter] = alteration;
            }
            int pitch = written + alteration;
            if (voice.pending) {
                if (acc.empty() && written == voice.pending_written) {   // held over the bar line: the accidental holds with it
                    pitch = voice.pending_pitch;
                }
                yue2_ins_fail(pitch != voice.pending_pitch,
                              context + ": tie changes pitch from " + std::to_string(voice.pending_pitch) + " to " + std::to_string(pitch));
                voice.notes.back().length += duration;
            } else {
                yue2_ins_fail(pitch < 0 || pitch > 127, context + ": pitch " + std::to_string(pitch) + " is outside MIDI range");
                voice.notes.push_back({ start + offset, pitch, duration });
            }
            voice.pending         = tie;
            voice.pending_pitch   = pitch;
            voice.pending_written = written;
        }
        offset += duration;
    }
    yue2_ins_fail(offset != length, context + ": duration " + yue2_ins_number(offset) + " quarter notes != meter duration " + yue2_ins_number(length));
    voice.bars.push_back({ start, length, voice.meter_n, voice.meter_d });
    voice.time += length;
}

static Yue2InsScore yue2_ins_parse(const std::string & text) {
    static const char * const NAMES[2] = { "Vocal", "Ins" };
    Yue2InsScore               s;
    std::vector<std::string> & lines = s.lines;
    lines                            = yue2_ins_split_lines(text);
    if (lines.back().empty()) {
        lines.pop_back();
    }
    yue2_ins_fail(lines.size() < 12, "Incomplete native two-voice ABC");
    yue2_ins_fail(lines[0] != "X:1" || lines[1] != "T:", "Expected native X:1 and blank T: header");
    yue2_ins_fail(!yue2_ins_starts(lines[2], "M:"), "Missing header M:");
    int n = 4, d = 4;
    yue2_ins_meter(lines[2].substr(2), &n, &d);
    yue2_ins_fail(!yue2_ins_starts(lines[3], "L:1/") || lines[3].size() < 5 || yue2_ins_digits(lines[3], 4) != lines[3].size(),
                  "Expected L:1/<power of two>, usually L:1/32");
    const long denominator = yue2_ins_int(lines[3].substr(4));
    yue2_ins_fail(denominator > 1024 || !yue2_ins_pow2(denominator), "Unsupported L: denominator");
    s.unit = 1.0 / (double) denominator;
    if (!yue2_ins_starts(lines[4], "Q:")) {
        lines.insert(lines.begin() + 4, "Q:");   // HERESY 1416: free tempo, read at the nominal 120
    }
    const bool tempo = yue2_ins_starts(lines[4], "Q:1/4=") && lines[4].size() > 6 && lines[4].size() < 16 && yue2_ins_digits(lines[4], 6) == lines[4].size();
    yue2_ins_fail(!tempo && lines[4] != "Q:", "Expected integer quarter-note tempo Q:1/4=<BPM>");
    s.free = !tempo;
    s.bpm  = tempo ? yue2_ins_int(lines[4].substr(6)) : 120;
    yue2_ins_fail(lines[5] != "V: Vocal clef=treble name=\"Vocal Melody\" snm=\"Vocal\"" || lines[6] != "V: Ins clef=treble name=\"Ins Melody\" snm=\"Inst.\"",
                  "Preserve native Vocal and Ins voice definitions");
    yue2_ins_fail(!yue2_ins_starts(lines[7], "K:"), "Missing header K:");
    for (Yue2InsVoice & v : s.voices) {
        v.meter_n = n;
        v.meter_d = d;
        v.key     = lines[7].substr(2);
        yue2_ins_key(v.key);
        v.keys.push_back({ 0.0, v.key });
    }
    size_t cursor = 8;
    for (int group = 1; cursor < lines.size(); group++) {
        while (cursor < lines.size() && yue2_ins_starts(lines[cursor], "% ")) {
            cursor++;
        }
        yue2_ins_fail(cursor == lines.size(), "Dangling section comment without music");
        size_t counts[2] = { 0, 0 };
        for (int v = 0; v < 2; v++) {
            const std::string context = "group " + std::to_string(group) + ", " + NAMES[v];
            Yue2InsVoice &    voice   = s.voices[v];
            yue2_ins_fail(cursor >= lines.size() || lines[cursor] != std::string("V: ") + NAMES[v], context + ": expected V: " + NAMES[v]);
            cursor++;
            bool had_m = false, had_k = false;
            for (; cursor < lines.size() && (yue2_ins_starts(lines[cursor], "M:") || yue2_ins_starts(lines[cursor], "K:")); cursor++) {
                const bool m = lines[cursor][0] == 'M';
                yue2_ins_fail(m ? had_m : had_k, context + ": duplicate " + (m ? "M" : "K") + ": field");
                (m ? had_m : had_k)     = true;
                const std::string value = lines[cursor].substr(2);
                if (m) {
                    yue2_ins_meter(value, &voice.meter_n, &voice.meter_d);
                } else {
                    yue2_ins_key(value);
                    voice.key = value;
                    voice.keys.push_back({ voice.time, value });
                }
            }
            yue2_ins_fail(cursor >= lines.size(), context + ": missing music line");
            const std::string & line = lines[cursor];
            yue2_ins_fail(line.empty() || line.back() != '|', context + ": music line must end with a plain barline");
            s.music_lines[cursor] = v;
            cursor++;
            std::vector<std::string> bars;
            for (size_t from = 0; from < line.size();) {
                const size_t      to  = line.find('|', from);
                const std::string bar = yue2_ins_trim(line.substr(from, to - from));
                from                  = to + 1;
                yue2_ins_fail(bar.empty(), context + ": empty measure or unsupported double/repeat barline");
                const int rest = yue2_ins_rest_bars(bar);
                bars.insert(bars.end(), rest ? (size_t) rest : 1, rest ? "Z" : bar);
            }
            yue2_ins_fail(bars.empty() || bars.size() > 4, context + ": expected 1\xE2\x80\x93" "4 measures after expanding Z rests");
            counts[v] = bars.size();
            for (const std::string & bar : bars) {
                yue2_ins_bar(bar, voice, s.unit, context + ", bar " + std::to_string(voice.bars.size() + 1));
            }
        }
        yue2_ins_fail(counts[0] != counts[1], "group " + std::to_string(group) + ": voices have different measure counts");
    }
    for (int v = 0; v < 2; v++) {
        yue2_ins_fail(s.voices[v].pending, std::string(NAMES[v]) + ": unresolved tie at end of score");
    }
    yue2_ins_fail(!s.voices[1].chords.empty(), "Native chord symbols belong in Vocal, not Ins");
    const std::vector<Yue2InsBar> & a = s.voices[0].bars, & b = s.voices[1].bars;
    yue2_ins_fail(!std::equal(a.begin(), a.end(), b.begin(), b.end(),
                              [](const Yue2InsBar & x, const Yue2InsBar & y) { return x.start == y.start && x.length == y.length && x.n == y.n && x.d == y.d; }),
                  "Voice meter/time grids differ");
    yue2_ins_fail(s.voices[0].keys != s.voices[1].keys, "Voice key-change timelines differ");
    return s;
}

// ---------------------------------------------------------------- compiler

static bool yue2_ins_note_less(const Yue2InsNote & a, const Yue2InsNote & b) {
    return a.start != b.start ? a.start < b.start : a.pitch != b.pitch ? a.pitch < b.pitch : a.length < b.length;
}

static bool yue2_ins_same_notes(const std::vector<Yue2InsNote> & a, const std::vector<Yue2InsNote> & b) {
    return std::equal(a.begin(), a.end(), b.begin(), b.end(),
                      [](const Yue2InsNote & x, const Yue2InsNote & y) { return x.start == y.start && x.pitch == y.pitch && x.length == y.length; });
}

static long yue2_ins_whole_denominator(double quarters) {   // of a time, as a fraction of a whole note
    const double whole = quarters / 4.0;
    long         den   = 1;
    while (whole * (double) den != std::floor(whole * (double) den)) {
        den *= 2;
        yue2_ins_fail(den > (1L << 30), "Rhythm is outside the power-of-two training grid");
    }
    return den;
}

static std::vector<int> yue2_ins_lengths(double value) {   // a length in ABC units as the lengths the model was taught
    yue2_ins_fail(value != std::floor(value) || value <= 0.0, "Unrepresentable duration in ABC units: " + yue2_ins_number(value));
    std::vector<int> out;
    for (int part : { 48, 32, 24, 16, 12, 8, 6, 4, 3, 2, 1 }) {
        while (value >= part) {
            out.push_back(part);
            value -= part;
        }
    }
    return out;
}

static std::string yue2_ins_rest(double quarters, double unit) {
    std::string out;
    for (int n : yue2_ins_lengths(quarters / unit)) {
        out += n != 1 ? "z" + std::to_string(n) : "z";
    }
    return out;
}

// a pitch as a written note: the key's own spelling first, then the fewest accidentals, then the key's side (sharps or flats)
static std::string yue2_ins_spell(int pitch, const Yue2InsAccidentals & signature, std::map<char, int> & active) {
    int total = 0;
    for (int a : signature.of) {
        total += a;
    }
    bool             found = false;
    std::vector<int> best;   // the page's rank, its order
    for (const char * l = YUE2_INS_LETTERS; *l; l++) {
        for (int alteration = -1; alteration <= 1; alteration++) {
            const int base = pitch - alteration - 60 - yue2_ins_natural(*l);
            if (base % 12) {
                continue;
            }
            const std::vector<int> rank = { alteration != signature.of[*l - 'A'], std::abs(alteration),
                                            total >= 0 ? alteration < 0 : alteration > 0, *l, alteration, base / 12 };
            if (!found || rank < best) {
                best  = rank;
                found = true;
            }
        }
    }
    const char  letter = (char) best[3];
    const int   alt = best[4], octave = best[5];
    const auto  kept = active.find(letter);
    std::string out;
    if (alt != (kept != active.end() ? kept->second : signature.of[letter - 'A'])) {
        out            = alt < 0 ? "_" : alt > 0 ? "^" : "=";
        active[letter] = alt;
    }
    if (octave <= 0) {
        return out + letter + std::string((size_t) -octave, ',');
    }
    return out + (char) (letter - 'A' + 'a') + std::string((size_t) octave - 1, '\'');
}

static std::string yue2_ins_compress(const std::vector<std::string> & bars, size_t from, size_t to) {
    std::string out;
    while (from < to) {
        size_t end = from + 1;
        if (bars[from] == "Z") {
            while (end < to && bars[end] == "Z") {
                end++;
            }
        }
        out += bars[from] + (end - from > 1 ? std::to_string(end - from) : "") + "|";
        from = end;
    }
    return out;
}

static std::vector<std::pair<double, std::string>> yue2_ins_harmony(const std::vector<std::pair<double, std::string>> & chords) {   // its changes alone
    std::vector<std::pair<double, std::string>> out;
    for (const auto & c : chords) {
        if (out.empty() || out.back().second != c.second) {
            out.push_back(c);
        }
    }
    return out;
}

struct Yue2InsBarSpec {
    int         n, d;
    std::string key;
    std::string section;   // the section it stands in; "" before the first
    double      start, end;
};

static std::string yue2_ins_compile(long bpm, std::vector<Yue2InsBarSpec> bars, std::vector<Yue2InsNote> notes,
                                    std::vector<std::pair<double, std::string>> chords) {
    double time = 0.0;
    long   den  = 32;   // every one a power of two: the largest is their common one
    for (Yue2InsBarSpec & b : bars) {
        den     = std::max(den, 4L * b.d);
        b.start = time;
        b.end   = time + 4.0 * b.n / b.d;
        time    = b.end;
    }
    for (const Yue2InsNote & x : notes) {
        den = std::max({ den, yue2_ins_whole_denominator(x.start), yue2_ins_whole_denominator(x.length) });
    }
    std::sort(notes.begin(), notes.end(), yue2_ins_note_less);
    yue2_ins_fail(notes.empty(), "Instrumental score has no sounding notes");
    for (size_t i = 1; i < notes.size(); i++) {
        yue2_ins_fail(notes[i - 1].start + notes[i - 1].length > notes[i].start,
                      "Overlapping melody notes at quarter " + yue2_ins_number(notes[i].start) + "; choose one lead line");
    }
    for (const auto & c : chords) {
        den = std::max(den, yue2_ins_whole_denominator(c.first));
    }
    for (size_t i = 1; i < chords.size(); i++) {
        yue2_ins_fail(chords[i - 1].first == chords[i].first, "Conflicting/duplicate chord events at the same onset");
    }
    yue2_ins_fail(den > 1024, "Rhythm is outside the power-of-two training grid");
    const double             unit = 4.0 / (double) den;
    std::vector<std::string> vocal, ins;
    size_t                   first = 0;   // the first note not over before this bar
    size_t                   size  = 0;   // of the bars written so far
    for (const Yue2InsBarSpec & bar : bars) {
        const Yue2InsAccidentals signature = yue2_ins_key(bar.key);
        std::map<char, int>      active;
        std::string              line;
        double                   cursor = bar.start;
        while (first < notes.size() && notes[first].start + notes[first].length <= bar.start) {
            first++;
        }
        bool any = false;
        for (size_t i = first; i < notes.size() && notes[i].start < bar.end; i++) {
            const Yue2InsNote & x = notes[i];
            const double        a = std::max(bar.start, x.start), b = std::min(bar.end, x.start + x.length);
            any = true;
            if (a > cursor) {
                line += yue2_ins_rest(a - cursor, unit);
            }
            const std::vector<int> parts = yue2_ins_lengths((b - a) / unit);
            for (size_t k = 0; k < parts.size(); k++) {
                line += yue2_ins_spell(x.pitch, signature, active) + (parts[k] != 1 ? std::to_string(parts[k]) : "") +
                        (k + 1 < parts.size() || b < x.start + x.length ? "-" : "");
            }
            cursor = b;
        }
        if (cursor < bar.end) {
            line += yue2_ins_rest(bar.end - cursor, unit);
        }
        ins.push_back(any ? line : "Z");
        std::vector<std::pair<double, std::string>> changes(1, { bar.start, "" });   // "": no chord yet
        for (const auto & c : chords) {
            if (c.first <= bar.start) {
                changes[0].second = c.second;
            } else if (c.first < bar.end) {
                changes.push_back(c);
            }
        }
        std::string harmony;
        for (size_t i = 0; i < changes.size(); i++) {
            harmony += (changes[i].second.empty() ? "" : "\"" + changes[i].second + "\"") +
                       yue2_ins_rest((i + 1 < changes.size() ? changes[i + 1].first : bar.end) - changes[i].first, unit);
        }
        vocal.push_back(changes.size() > 1 || !changes[0].second.empty() ? harmony : "Z");
        size += ins.back().size() + vocal.back().size();
        yue2_ins_fail(size > YUE2_INS_TEXT_MOST, "The score comes out too long to sing");
    }
    std::string text = "X:1\nT:\nM:" + std::to_string(bars[0].n) + "/" + std::to_string(bars[0].d) + "\nL:1/" + std::to_string(den) +
                       "\nQ:1/4=" + std::to_string(bpm) +
                       "\nV: Vocal clef=treble name=\"Vocal Melody\" snm=\"Vocal\"\nV: Ins clef=treble name=\"Ins Melody\" snm=\"Inst.\"\nK:" + bars[0].key + "\n";
    for (size_t at = 0; at < bars.size();) {   // four bars a line at most, of one meter, key and section
        const Yue2InsBarSpec & bar = bars[at], & before = bars[at ? at - 1 : 0];
        size_t                 stop = at + 1;
        while (stop < bars.size() && stop - at < 4 && bars[stop].n == bar.n && bars[stop].d == bar.d && bars[stop].key == bar.key &&
               bars[stop].section == bar.section) {
            stop++;
        }
        if (!bar.section.empty() && (at == 0 || bar.section != before.section)) {
            text += "% " + bar.section + "\n";
        }
        for (int v = 0; v < 2; v++) {
            text += v ? "V: Ins\n" : "V: Vocal\n";
            if (bar.n != before.n || bar.d != before.d) {
                text += "M:" + std::to_string(bar.n) + "/" + std::to_string(bar.d) + "\n";
            }
            if (bar.key != before.key) {
                text += "K:" + bar.key + "\n";
            }
            text += yue2_ins_compress(v ? ins : vocal, at, stop) + "\n";
        }
        at = stop;
    }
    return text;
}

// ------------------------------------------------------------ voice transfer

static std::vector<Yue2InsBarSpec> yue2_ins_bar_list(const Yue2InsScore & s) {   // each bar's meter, key and section
    const Yue2InsVoice &          vocal = s.voices[0];
    std::map<size_t, std::string> sections;   // the bar a section begins at
    size_t                        bar     = 0;
    bool                          waiting = false;
    std::string                   pending;
    for (size_t i = 0; i < s.lines.size(); i++) {
        const std::string & line = s.lines[i];
        if (yue2_ins_starts(line, "% ")) {
            pending = line.substr(2);
            waiting = true;
            yue2_ins_fail(!yue2_ins_section(pending), "Unknown section label: " + yue2_ins_shown(pending));
        }
        const auto music = s.music_lines.find(i);
        if (music == s.music_lines.end() || music->second != 0) {
            continue;
        }
        if (waiting) {
            sections[bar] = pending;
            waiting       = false;
        }
        for (size_t from = 0; from < line.size();) {
            const size_t to = line.find('|', from);
            bar += (size_t) std::max(1, yue2_ins_rest_bars(yue2_ins_trim(line.substr(from, to - from))));
            from = to + 1;
        }
    }
    for (const auto & k : vocal.keys) {   // HERESY 3486: a key inside a bar after the last note and the last chord says nothing of the music: passed over
        bool starts = false, over = true;
        for (const Yue2InsBar & b : vocal.bars) {
            starts = starts || b.start == k.first;
        }
        for (const Yue2InsVoice & v : s.voices) {
            for (const Yue2InsNote & x : v.notes) {
                over = over && x.start + x.length <= k.first;
            }
        }
        for (const auto & c : vocal.chords) {
            over = over && c.first < k.first;
        }
        yue2_ins_fail(!starts && !over, "An inline key change occurs inside a bar; normalize its spelling without changing pitches first");
    }
    std::vector<Yue2InsBarSpec> out;
    std::string                 section;
    for (size_t i = 0; i < vocal.bars.size(); i++) {
        const Yue2InsBar & b = vocal.bars[i];
        std::string        key;
        for (const auto & k : vocal.keys) {
            key = k.first <= b.start ? k.second : key;
        }
        const auto begins = sections.find(i);
        section           = begins != sections.end() ? begins->second : section;
        out.push_back({ b.n, b.d, key, section, 0.0, 0.0 });
    }
    return out;
}

struct Yue2InsCheck {
    int  vocal_notes = 0, ins_before = 0, ins_after = 0, ins_trimmed = 0, ins_unaltered = 0;
    bool chords      = false;
};

// the vocal line's notes moved to the instrument, whose own notes give way where the two sound together; chords, bars, keys, sections kept
static std::string yue2_ins_convert(const std::string & text, Yue2InsCheck * check = nullptr) {
    yue2_ins_fail(yue2_ins_trim(text).empty(), "Need a nonempty native score");
    const Yue2InsScore   source = yue2_ins_parse(text);
    const Yue2InsVoice & vocal = source.voices[0], & ins = source.voices[1];
    yue2_ins_fail(vocal.notes.empty() && ins.notes.empty(), "The score contains no sounding notes");
    Yue2InsCheck             said;
    std::vector<Yue2InsNote> merged = vocal.notes;
    size_t                   first  = 0;   // both lines go forward in time: a vocal note over before this one is over before the next
    for (const Yue2InsNote & x : ins.notes) {
        while (first < vocal.notes.size() && vocal.notes[first].start + vocal.notes[first].length <= x.start) {
            first++;
        }
        const double end    = x.start + x.length;
        double       cursor = x.start;
        bool         cut    = false;
        for (size_t i = first; i < vocal.notes.size() && vocal.notes[i].start < end; i++) {
            cut = true;
            if (vocal.notes[i].start > cursor) {
                merged.push_back({ cursor, x.pitch, vocal.notes[i].start - cursor });
            }
            cursor = vocal.notes[i].start + vocal.notes[i].length;
        }
        if (cursor < end) {
            merged.push_back({ cursor, x.pitch, end - cursor });
        }
        (cut ? said.ins_trimmed : said.ins_unaltered)++;
    }
    std::sort(merged.begin(), merged.end(), yue2_ins_note_less);
    const std::vector<Yue2InsBarSpec>           bars = yue2_ins_bar_list(source);
    std::vector<std::pair<double, std::string>> chords;
    for (const auto & c : vocal.chords) {
        if (!chords.empty() && chords.back().first == c.first) {
            yue2_ins_fail(chords.back().second != c.second, "Conflicting chord labels at the same time");
            continue;
        }
        chords.push_back(c);
    }
    const std::string  out    = yue2_ins_compile(source.bpm, bars, merged, chords);
    const Yue2InsScore target = yue2_ins_parse(out);   // its own output read back: nothing of the music changed
    yue2_ins_fail(!yue2_ins_same_notes(target.voices[1].notes, merged) || !target.voices[0].notes.empty(), "Voice transfer changed the intended note events");
    yue2_ins_fail(!std::equal(ins.bars.begin(), ins.bars.end(), target.voices[1].bars.begin(), target.voices[1].bars.end(),
                              [](const Yue2InsBar & x, const Yue2InsBar & y) { return x.start == y.start && x.length == y.length && x.n == y.n && x.d == y.d; }) ||
                      target.bpm != source.bpm,
                  "Voice transfer changed meter, timing or tempo");
    yue2_ins_fail(yue2_ins_harmony(target.voices[0].chords) != yue2_ins_harmony(vocal.chords), "Voice transfer changed harmony");
    if (check) {
        said.vocal_notes = (int) vocal.notes.size();
        said.ins_before  = (int) ins.notes.size();
        said.ins_after   = (int) merged.size();
        said.chords      = !target.voices[0].chords.empty();
        *check           = said;
    }
    return out;
}

// the only lyrics an instrumental takes: "[Intro]\n\n[Verse]\n"
static std::string yue2_ins_lyric_tags(const std::string & abc) {
    std::string out;
    for (const std::string & line : yue2_ins_split_lines(abc)) {
        if (!yue2_ins_starts(line, "% ")) {
            continue;
        }
        out += out.empty() ? "[" : "\n\n[";
        bool word = false;
        for (size_t i = 2; i < line.size(); i++) {
            const char c  = line[i];
            const bool az = (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z');
            out += !az ? c : word ? (char) (c | 0x20) : (char) (c & ~0x20);
            word = az;
        }
        out += "]";
    }
    return out.empty() ? out : out + "\n";
}

static const char * yue2_ins_mode(const std::string & abc) {
    return yue2_ins_parse(abc).voices[0].chords.empty() ? "melody" : "full";
}

// "Instrumental, " in front of a style that does not begin so, one full stop after it (HERESY 2845: nothing else)
static std::string yue2_ins_style(const std::string & style) {
    std::string s = yue2_ins_trim(style);
    while (!s.empty() && (s.back() == '.' || s.back() == ',')) {
        s.pop_back();
    }
    if (s.empty()) {
        s = "Expressive instrumental music";
    }
    static const char WORD[] = "instrumental";
    size_t            i      = 0;
    while (i < sizeof WORD - 1 && i < s.size() && (s[i] | 0x20) == WORD[i]) {
        i++;
    }
    const char after = i < s.size() ? s[i] : ' ';
    const bool begins = i == sizeof WORD - 1 && !((after >= '0' && after <= '9') || (after >= 'a' && after <= 'z') || (after >= 'A' && after <= 'Z') || after == '_');
    return (begins ? s : "Instrumental, " + s) + ".";
}

// «% silence», the model's own name for a quiet opening, is none of the recipe's eight: read as the intro, as the listening test of
// 26.12.2026 did; every other text stays, line ends too
static std::string yue2_ins_silence(const std::string & abc) {
    static const char SILENCE[] = "% silence";
    std::string       out;
    for (size_t pos = 0; pos <= abc.size();) {
        const size_t e    = std::min(abc.find_first_of("\r\n", pos), abc.size());
        std::string  line = abc.substr(pos, e - pos);
        bool         same = line.size() == sizeof SILENCE - 1;
        for (size_t i = 0; same && i < line.size(); i++) {
            same = (line[i] >= 'A' && line[i] <= 'Z' ? line[i] | 0x20 : line[i]) == SILENCE[i];
        }
        out += same ? "% intro" : line;
        if (e < abc.size()) {
            out += abc[e];
        }
        pos = e + 1;
    }
    return out;
}

// ------------------------------------------------------------ the engine's door

// an instrumental's score made ready to sing. vocal_moved > 0: score, lyrics, style and cot are what the page's own request would say, and
// they go to the model in place of the caller's. refused not empty: the vocal line holds notes and the converter would not take the score.
// Neither: no notes in the vocal line (the page moved them already, or there were none), and nothing of the request changes
struct Yue2InsSung {
    int         vocal_moved = 0;   // the notes that went over to the instrument
    std::string score, lyrics, style, cot;
    std::string refused;
};

static Yue2InsSung yue2_score_instrumental(const std::string & abc, const std::string & style) {
    Yue2InsSung out;
    bool        vocal = false;
    try {
        vocal = !yue2_ins_parse(abc).voices[0].notes.empty();
    } catch (const Yue2InsError &) {   // off the dialect: read as the guard reads it
        yue2_score_bars(abc, [&](const std::string & voice, const std::string & bar, const Yue2ScoreFields &) {
            vocal = vocal || (voice == "Vocal" && yue2_bar_notes(bar).find_first_of("ABCDEFGabcdefg") != std::string::npos);
        });
    }
    if (!vocal) {
        return out;
    }
    try {
        Yue2InsCheck      check;
        const std::string score = yue2_ins_convert(yue2_ins_silence(abc), &check);
        out.score               = score;
        out.lyrics              = yue2_ins_lyric_tags(score);
        out.style               = yue2_ins_style(style);
        out.cot                 = check.chords ? "full" : "melody";
        out.vocal_moved         = check.vocal_notes;
    } catch (const Yue2InsError & e) {
        out.refused = e.what();
    }
    return out;
}
