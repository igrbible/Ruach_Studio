// test-wav: a song written as WAV says its own sample format and holds the samples it was given (HERESY 3474, issue 41). Pure CPU, no model.
// The bytes are read here by the RIFF header alone, not by the engine's reader, as any other program would read them.
#include "audio-io.h"

#include <cmath>
#include <cstdint>
#include <cstdio>
#include <string>
#include <vector>

static int failed = 0;

static void check(bool ok, const std::string & what) {
    printf("%s %s\n", ok ? "  ok  " : "  FAIL", what.c_str());
    failed += !ok;
}

static uint32_t le(const std::string & b, size_t at, int n) {
    uint32_t v = 0;
    for (int i = 0; i < n; i++) {
        v |= (uint32_t) (unsigned char) b[at + (size_t) i] << (8 * i);
    }
    return v;
}

int main() {
    const int          T = 4800, sr = 48000;
    std::vector<float> audio((size_t) T * 2);   // planar: 440 Hz left, 660 Hz right
    for (int i = 0; i < T; i++) {
        audio[(size_t) i]       = 0.5f * sinf(6.2831853f * 440.0f * (float) i / (float) sr);
        audio[(size_t) (T + i)] = -0.25f * sinf(6.2831853f * 660.0f * (float) i / (float) sr);
    }
    struct Case {
        WavFormat    fmt;
        int          bits;
        uint32_t     tag;
        double       step;   // the largest error a sample may carry
        const char * words;
    };
    const Case cases[] = {
        { WAV_S16, 16, 1, 1.0 / 32767.0, "16-bit PCM" },
        { WAV_S24, 24, 1, 1.0 / 8388607.0 + 1e-7, "24-bit PCM" },
        { WAV_F32, 32, 3, 1e-9, "32-bit float" },
    };
    for (const Case & c : cases) {
        const std::string wav  = audio_encode_wav(audio.data(), T, sr, c.fmt);
        const std::string name = c.words;
        check(std::string(wav_format_words(c.fmt)) == c.words, name + ": named so in the log");
        if (wav.size() < 44 || wav.compare(0, 4, "RIFF") != 0 || wav.compare(8, 4, "WAVE") != 0) {
            check(false, name + ": a RIFF WAVE");
            continue;
        }
        size_t   at = 12, data = 0, bytes = 0;
        uint32_t tag = 0, channels = 0, rate = 0, block = 0, bits = 0;
        while (at + 8 <= wav.size() && !data) {
            const std::string id   = wav.substr(at, 4);
            const size_t      size = le(wav, at + 4, 4);
            if (id == "fmt ") {
                tag      = le(wav, at + 8, 2);
                channels = le(wav, at + 10, 2);
                rate     = le(wav, at + 12, 4);
                block    = le(wav, at + 20, 2);
                bits     = le(wav, at + 22, 2);
            } else if (id == "data") {
                data  = at + 8;
                bytes = size;
            }
            at += 8 + size + (size & 1);
        }
        check(tag == c.tag && channels == 2 && rate == (uint32_t) sr && bits == (uint32_t) c.bits, name + ": the header's format");
        check(block == 2u * (uint32_t) c.bits / 8 && bytes == (size_t) T * block && data + bytes <= wav.size(), name + ": the header's sizes");
        double worst = 1.0;
        if (data && data + (size_t) T * 2 * (size_t) c.bits / 8 <= wav.size()) {
            worst = 0.0;
            for (int i = 0; i < T * 2; i++) {
                const uint32_t raw  = le(wav, data + (size_t) i * (size_t) c.bits / 8, c.bits / 8);
                double         v    = 0.0;
                if (c.fmt == WAV_F32) {
                    float f;
                    memcpy(&f, &raw, 4);
                    v = f;
                } else {
                    const double full = (double) (1u << (c.bits - 1));
                    v = ((double) raw - ((raw >> (c.bits - 1)) & 1 ? 2.0 * full : 0.0)) / (full - 1.0);
                }
                worst = std::max(worst, std::fabs(v - (double) audio[(size_t) ((i & 1) * T + i / 2)]));
            }
        }
        check(worst <= c.step, name + ": every sample as given (worst " + std::to_string(worst) + ")");
    }
    printf(failed ? "%d failed\n" : "all passed\n", failed);
    return failed ? 1 : 0;
}
