#pragma once
// HERESY 3574 (the audit of 28.12.2026, A-135): the processors given to this process, not the machine's. Under taskset, a systemd unit's AllowedCPUs or a
// container's cpuset the engine started a thread for half of all 64 of them on the 8 it was given, and the threads stood in each other's way.
// Linux alone has the mask read; on Windows and macOS it is the machine's count, as before
#include <algorithm>
#include <cstdio>
#include <set>
#include <string>
#include <thread>
#ifdef __linux__
#include <sched.h>
#endif

// The logical processors this process may run on; the machine's where the system does not say
static inline int cpus_given(int * cores = nullptr) {
    const int all   = std::max(1, (int) std::thread::hardware_concurrency());
    int       given = all, phys = 0;
#ifdef __linux__
    for (int room = 1024; room <= 65536; room *= 2) {                     // the mask's size is the kernel's own: asked wider until it fits
        cpu_set_t *  set  = CPU_ALLOC(room);
        const size_t size = CPU_ALLOC_SIZE(room);
        if (!set) {
            break;
        }
        CPU_ZERO_S(size, set);
        if (sched_getaffinity(0, size, set) == 0) {
            given = std::max(1, CPU_COUNT_S(size, set));
            std::set<std::string> seen;                                   // the physical cores among them, by each one's row of siblings
            for (int i = 0; i < room && cores; i++) {
                if (!CPU_ISSET_S(i, size, set)) {
                    continue;
                }
                char   path[96], row[128] = "";
                snprintf(path, sizeof path, "/sys/devices/system/cpu/cpu%d/topology/thread_siblings_list", i);
                FILE * f = fopen(path, "r");
                if (f) {
                    if (!fgets(row, sizeof row, f)) {
                        row[0] = 0;
                    }
                    fclose(f);
                }
                seen.insert(row[0] ? std::string(row) : "cpu" + std::to_string(i));
            }
            phys = (int) seen.size();
            CPU_FREE(set);
            break;
        }
        CPU_FREE(set);
    }
#endif
    given = std::min(given, all);
    if (cores) {
        // all of them: half the logical ones, as it always was; fewer: the physical cores among them where the system names them, else half
        *cores = std::max(1, given < all && phys ? phys : given / 2);
    }
    return given;
}
