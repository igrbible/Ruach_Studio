// plan-try.h: one plan of a song's score that the guard refused and that was planned again (HERESY 3108), for the request (what a take keeps)
// and the guard's loop (score-guard.h) alike. Pure C++.
#pragma once

#include <cstdint>
#include <string>

struct Yue2PlanTry {
    int64_t     seed;   // the seed this plan was drawn on
    std::string why;    // what the guard found in it
};
