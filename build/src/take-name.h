// take-name.h: which name asked of the engine is a take's folder (HERESY 3501), in a header of its own so a test reads it without a model
// (tests/test-take-name.cpp). Pure C++, no ggml.
#pragma once

#include <cstdint>
#include <cstring>
#include <string>

// One code point of UTF-8 at s[*i], *i moved past it; -1 when the bytes there are no UTF-8 (a stray or missing byte, an overlong form, a
// surrogate, past U+10FFFF)
static int32_t take_name_codepoint(const std::string & s, size_t * i) {
    const unsigned char c = (unsigned char) s[*i];
    const int           n = c < 0x80 ? 1 : (c >= 0xC2 && c <= 0xDF) ? 2 : (c & 0xF0) == 0xE0 ? 3 : (c >= 0xF0 && c <= 0xF4) ? 4 : 0;
    if (n == 0 || *i + (size_t) n > s.size()) {
        return -1;
    }
    int32_t cp = n == 1 ? c : c & (0xFF >> (n + 1));
    for (int k = 1; k < n; k++) {
        const unsigned char b = (unsigned char) s[*i + (size_t) k];
        if ((b & 0xC0) != 0x80) {
            return -1;
        }
        cp = (cp << 6) | (b & 0x3F);
    }
    if ((n == 3 && cp < 0x800) || (n == 4 && (cp < 0x10000 || cp > 0x10FFFF)) || (cp >= 0xD800 && cp <= 0xDFFF)) {
        return -1;
    }
    *i += (size_t) n;
    return cp;
}

static bool utf8_whole(const std::string & s) {
    for (size_t i = 0; i < s.size();) {
        if (take_name_codepoint(s, &i) < 0) {
            return false;
        }
    }
    return true;
}

// Control characters, format characters (the ones that turn a line's direction or are not seen) and the line and paragraph separators:
// Unicode 15.0's Cc, Cf, Zl and Zp, as the lab's unicodedata has them
static bool take_name_unseen(int32_t c) {
    static const int32_t R[][2] = {
        { 0x0, 0x1F },         { 0x7F, 0x9F },       { 0xAD, 0xAD },       { 0x600, 0x605 },     { 0x61C, 0x61C },     { 0x6DD, 0x6DD },
        { 0x70F, 0x70F },      { 0x890, 0x891 },     { 0x8E2, 0x8E2 },     { 0x180E, 0x180E },   { 0x200B, 0x200F },   { 0x2028, 0x202E },
        { 0x2060, 0x2064 },    { 0x2066, 0x206F },   { 0xFEFF, 0xFEFF },   { 0xFFF9, 0xFFFB },   { 0x110BD, 0x110BD }, { 0x110CD, 0x110CD },
        { 0x13430, 0x1343F },  { 0x1BCA0, 0x1BCA3 }, { 0x1D173, 0x1D17A }, { 0xE0001, 0xE0001 }, { 0xE0020, 0xE007F },
    };
    for (const auto & r : R) {
        if (c >= r[0] && c <= r[1]) {
            return true;
        }
    }
    return false;
}

// a space of any width (the controls among them are unseen already)
static bool take_name_space(int32_t c) {
    return c == 0x20 || c == 0xA0 || c == 0x1680 || (c >= 0x2000 && c <= 0x200A) || c == 0x202F || c == 0x205F || c == 0x3000;
}

// A name Windows keeps for a device, with any ending and in any case: CON, PRN, AUX, NUL, COM and LPT with a digit (¹ ² ³ too), CONIN$, CONOUT$
static bool take_name_device(const std::string & name) {
    std::string stem = name.substr(0, name.find('.'));
    while (!stem.empty() && stem.back() == ' ') {
        stem.pop_back();
    }
    for (char & c : stem) {
        c = c >= 'a' && c <= 'z' ? (char) (c - 32) : c;
    }
    for (const char * d : { "CON", "PRN", "AUX", "NUL", "CONIN$", "CONOUT$" }) {
        if (stem == d) {
            return true;
        }
    }
    if (stem.rfind("COM", 0) != 0 && stem.rfind("LPT", 0) != 0) {
        return false;
    }
    const std::string port = stem.substr(3);
    return (port.size() == 1 && port[0] >= '0' && port[0] <= '9') || port == "\xC2\xB9" || port == "\xC2\xB2" || port == "\xC2\xB3";
}

// HERESY 3501: a take's name is one folder's plain name, in any letters: the lab's own rule (lineage.bad_take, 3480), so what the lab opens the
// engine plays. It was Latin letters, digits, «-», «_» and «.» alone, and a song in a folder a person had named («Мой трек 1») stood silent.
// Never a path: no separator of any system, nothing Windows forbids in a name (a drive, a stream, a device), no leading dot, dash, tilde or
// space, no dot or space at the end, no control or format character, UTF-8 whole, 201 characters at most, no «name~2» (a second copy in the
// trash's day folder, and Windows' short names). Stricter than the lab in one thing: «..» is refused wherever it stands, as it was here before.
static bool take_name_plain(const std::string & name,
#ifdef _WIN32
                            bool windows = true) {
#else
                            bool windows = false) {
#endif
    if (name.empty() || name.size() > 4 * 201 || strchr(".-~", name[0]) || name.back() == '.' || name.find("..") != std::string::npos) {
        return false;   // strchr also finds a leading NUL
    }
    int     chars = 0;
    int32_t first = 0, last = 0;
    for (size_t i = 0; i < name.size(); chars++) {
        last  = take_name_codepoint(name, &i);
        first = chars == 0 ? last : first;
        if (last < 0 || take_name_unseen(last) || (last < 0x80 && strchr("/\\:*?\"<>|", last))) {
            return false;
        }
    }
    if (chars > 201 || take_name_space(first) || take_name_space(last)) {
        return false;
    }
    const size_t tilde = name.rfind('~');
    if (tilde != std::string::npos && name.size() - tilde >= 2 && name.size() - tilde <= 5 &&
        name.find_first_not_of("0123456789", tilde + 1) == std::string::npos) {
        return false;
    }
    return !(windows && take_name_device(name));
}
