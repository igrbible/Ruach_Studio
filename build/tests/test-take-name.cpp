// test-take-name.cpp: which name asked of the engine is a take's folder (HERESY 3501), pure CPU, no model.
//
// Names a person gives a folder, in any letters, are let through; whatever could be a path, a device, a stream, a second copy, a hidden or an
// unreadable name is not. test-take-name.py asks the lab's own rule (lineage.bad_take) of the same names and of every character there is.
//
// usage: test-take-name          (exit 0 when every case holds)
//        test-take-name --ask    (names on the standard input, each its bytes in hex on a line of its own: 1 or 0 a line)

#include "take-name.h"

#include <cstdio>
#include <iostream>
#include <string>

static int g_failed = 0;

static void check(bool ok, const std::string & name) {
    printf("[%s] %s\n", ok ? "PASS" : "FAIL", name.c_str());
    g_failed += ok ? 0 : 1;
}

static std::string times(const std::string & s, int n) {
    std::string out;
    for (int i = 0; i < n; i++) {
        out += s;
    }
    return out;
}

static int ask() {
    std::string line;
    while (std::getline(std::cin, line)) {
        std::string name;
        for (size_t i = 0; i + 1 < line.size(); i += 2) {
            name += (char) std::stoi(line.substr(i, 2), nullptr, 16);
        }
        puts(take_name_plain(name, false) ? "1" : "0");
    }
    return 0;
}

int main(int argc, char ** argv) {
    if (argc > 1 && std::string(argv[1]) == "--ask") {
        return ask();
    }
    for (const std::string & n : { std::string("20261216-083036-ru-01-4-6b-v2-heun-64-1"), std::string("a.b_c-d"), std::string("x"), std::string("_x"),
                                   std::string("Мой трек 1"), std::string("שיר 1"), std::string("É é"), std::string("E\xCC\x81"), std::string("歌"),
                                   std::string("🎵 song"), std::string("it's 100% (live) [v2] & more"), std::string("a~2b"), std::string("a~12345"),
                                   std::string("COM"), std::string("COM10"), std::string("CONcert"), std::string("null.wav"), times("x", 201), times("歌", 201) }) {
        check(take_name_plain(n, false) && take_name_plain(n, true), "a name: «" + n.substr(0, 60) + "»");
    }
    struct {
        const char * what;
        std::string  name;
    } bad[] = {
        { "empty", "" },
        { "the folder itself", "." },
        { "the folder above", ".." },
        { "three dots", "..." },
        { "a path up", "../x" },
        { "a path up, Windows", "..\\x" },
        { "a path up from inside", "x/../../y" },
        { "a path up from inside, Windows", "x\\..\\..\\y" },
        { "two dots anywhere", "a..b" },
        { "a path down", "a/b" },
        { "a path down, Windows", "a\\b" },
        { "an absolute path", "/etc" },
        { "a drive", "C:" },
        { "a path on a drive", "C:x" },
        { "a stream", "take::$DATA" },
        { "a stream named", "take:x" },
        { "a slash at the end", "x/" },
        { "a hidden folder", ".hidden" },
        { "a leading dash", "-x" },
        { "a leading tilde", "~x" },
        { "a leading space", " a" },
        { "a leading wide space", "\xE3\x80\x80" "a" },
        { "a space at the end", "a " },
        { "a no-break space at the end", "a\xC2\xA0" },
        { "a dot at the end", "a." },
        { "a star", "a*" },
        { "a question mark", "a?" },
        { "a quote", "a\"b" },
        { "a pipe", "a|b" },
        { "less than", "a<b" },
        { "a NUL inside", std::string("a\0b", 3) },
        { "a NUL first", std::string("\0b", 2) },
        { "a NUL alone", std::string("\0", 1) },
        { "a line's end", "a\nb" },
        { "a carriage return", "a\r\nSet-Cookie" },
        { "an escape", "a\x1b[2J" },
        { "delete", "a\x7f" },
        { "a C1 control", "a\xC2\x9B" "b" },
        { "a turn of the line's direction", "a\xE2\x80\xAE" "b" },
        { "a zero-width space", "a\xE2\x80\x8B" "b" },
        { "a line separator", "a\xE2\x80\xA8" "b" },
        { "a byte order mark", "\xEF\xBB\xBF" "a" },
        { "a tag character", "a\xF3\xA0\x81\x81" },
        { "an overlong slash of two", "a\xC0\xAF" "b" },
        { "an overlong slash of three", "a\xE0\x80\xAF" "b" },
        { "an overlong slash of four", "a\xF0\x80\x80\xAF" "b" },
        { "overlong dots", "\xC0\xAE\xC0\xAE" },
        { "a surrogate", "a\xED\xA0\x80" },
        { "past the last code point", "a\xF4\x90\x80\x80" },
        { "a byte of nothing", "a\xFF" },
        { "a stray byte", "\x80" "a" },
        { "a sign cut short", "a\xD0" },
        { "a sign cut short by a letter", "a\xE2\x82" "b" },
        { "Latin-1", "caf\xE9" },
        { "a second copy in the trash", "take~2" },
        { "a short name of Windows", "MYSONG~1" },
        { "202 characters", times("x", 202) },
        { "202 characters of three bytes", times("歌", 202) },
        { "a megabyte", times("x", 1 << 20) },
    };
    for (const auto & b : bad) {
        check(!take_name_plain(b.name, false) && !take_name_plain(b.name, true), std::string("no name: ") + b.what);
    }
    for (const char * d : { "CON", "con", "Nul", "PRN", "aux", "COM1", "com9", "LPT1", "COM0", "nul.txt", "CON.", "aux.a.b", "con .wav", "COM\xC2\xB9", "LPT\xC2\xB3.x",
                            "CONIN$", "conout$" }) {
        check(!take_name_plain(d, true), std::string("no name on Windows, a device: «") + d + "»");
    }
    for (const char * d : { "CON", "aux", "nul.txt", "COM1" }) {
        check(take_name_plain(d, false), std::string("elsewhere only a word: «") + d + "»");
    }
    check(utf8_whole("Мой трек 1") && utf8_whole("") && !utf8_whole("caf\xE9") && !utf8_whole("a\xED\xA0\x80"), "UTF-8 whole, or not");
    printf("test-take-name: %s\n", g_failed ? "FAILED" : "all checks passed");
    return g_failed ? 1 : 0;
}
