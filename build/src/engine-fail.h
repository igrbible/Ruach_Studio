#pragma once
// HERESY 3477: a failure the engine cannot go on from. The loaders and the graph builders ended the process with exit(1): right for a
// command line tool, but in the server it took every queued job along, and the exit itself, with threads alive, hung for a minute and
// died of a damaged heap (19.12.2026: a decoder with no room on a card shared with other programs). The server sets g_engine_fail_throws:
// the job fails with the reason (job_guarded, 3467) and the next one runs. The tools exit as they did.
#include <cstdio>
#include <cstdlib>
#include <stdexcept>
#include <string>

inline bool g_engine_fail_throws = false;
inline bool g_engine_no_room     = false;   // the last load's weights found no room on the device: worth another try once something has left it

[[noreturn]] inline void engine_fail(const std::string & why) {
    if (g_engine_fail_throws) {
        throw std::runtime_error(why);
    }
    exit(1);
}
