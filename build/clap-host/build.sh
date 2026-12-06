#!/bin/bash
# HERESY 3266 (DAW Ф4 · 06, stage B; 2.2.0, dark): the Studio's own CLAP host, built apart from the engine (build.sh does not build it): one C file
# on the CLAP SDK's headers (MIT, free-audio/clap, header-only), into build-clap-host/ (ignored: no binary in the release tree). Linux.
#   CLAP_SDK=<the SDK's folder> bash clap-host/build.sh      the SDK: its folder holding include/clap/clap.h
set -euo pipefail
B=$(cd "$(dirname "$0")/.." && pwd)
SDK=${CLAP_SDK:-$B/../heresy/MISC/claude-vst/quarantine/x/clap-1.2.2}
[ -f "$SDK/include/clap/clap.h" ] || { echo "the CLAP SDK is not at $SDK: CLAP_SDK=<its folder> (https://github.com/free-audio/clap, tag 1.2.2, MIT)"; exit 1; }
mkdir -p "$B/build-clap-host"
${CC:-cc} -O2 -std=c11 -Wall -Wextra -Wno-unused-parameter -I"$SDK/include" "$B/clap-host/ruach-clap-host.c" -ldl -lm -o "$B/build-clap-host/ruach-clap-host.new"
mv "$B/build-clap-host/ruach-clap-host.new" "$B/build-clap-host/ruach-clap-host"
echo "built: $B/build-clap-host/ruach-clap-host"
