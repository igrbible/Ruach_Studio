#!/bin/bash
# The launcher (HERESY 1259): an update to the newest release on the branch (main): the code, the Python packages,
# the page and the engine (when its C++ changed), the models a new release pins. The Studio stopped first. From a terminal: bash launcher/update.sh
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
G=$'\e[1;32m' R=$'\e[1;31m' X=$'\e[0m'
if [ -n "${NO_COLOR:-}" ]; then G="" R="" X=""; fi
step() { echo; echo "${G}── $1${X}"; }
stop() { echo; echo "${R}ruach update stopped: $1${X}"; exit 1; }

step "① the code"
changed=$(git status --porcelain --untracked-files=no | wc -l)
[ "$changed" = 0 ] || stop "$changed files git tracks were changed here: an update would mix them; update by hand"
before=$(cat VERSION 2>/dev/null)
branch=$(git symbolic-ref -q --short HEAD) || { git checkout -q main || stop "git could not go back to main"; branch=main; }   # the page's own update leaves a release tag checked out
was=$(git rev-parse -q --verify "refs/remotes/origin/$branch" 2>/dev/null || true)   # HERESY 1551: the repository's branch as this copy last saw it
git fetch --tags --force origin || stop "git could not reach the repository"
if git merge-base --is-ancestor HEAD "origin/$branch" 2>/dev/null; then
  git pull --ff-only origin "$branch" || stop "$branch here has moved apart from the repository's: update by hand"
elif [ -n "$was" ] && git merge-base --is-ancestor HEAD "$was" 2>/dev/null; then
  # HERESY 1551: nothing of this copy's own, and still no way forward: the repository wrote its history anew; follow it, keep the old line
  keep="ruach-before-$(date +%Y%m%d-%H%M%S)"
  git branch -f "$keep" HEAD || stop "git could not keep the old line"
  git reset -q --hard "origin/$branch" || stop "git could not follow the repository's $branch"
  echo "  the repository wrote its history anew: this copy follows it (nothing of its own was lost; the old line is kept as $keep)"
else
  stop "$branch here has commits of its own the repository does not have: update by hand (git log origin/$branch..$branch shows them)"
fi
echo "  $before → $(cat VERSION 2>/dev/null)"
[ -n "${RUACH_UPDATE_CODE_ONLY:-}" ] && { echo "${G}the code only (RUACH_UPDATE_CODE_ONLY).${X}"; exit 0; }

. "$ROOT/launcher/env.sh"
step "② the Python packages"
bash lab/install-venv.sh || stop "the Python packages did not install (lab/install-venv.sh says why above)"
step "③ the page, and the engine when its code changed"
ruach_tools || stop "cmake and ninja could not be put into .venv"
bash build.sh --no-restart || stop "the build failed (build.sh says why above)"
step "④ the models this release pins"
# 08.11.2026 (Viktor: «ничего лишнего не скачивалось … при апдейте версии Студии»): only what changed among the files here, said and asked
# HERESY 2330: an install of 2.0.6 moved into models/<room>/ first (the Studio's start does it too, whichever comes first), so the update
# finds every file where this version reads it
# HERESY 3470: its errors said, never thrown away (2>/dev/null hid a move that stopped, then ran it again under the system's Python); the venv's
# Python where there is one (Scripts\python.exe on Windows), else the system's; a move that stops stops no update (the Studio's start tries again)
MPY=python3; for c in .venv/bin/python .venv/Scripts/python.exe; do [ -x "$c" ] && { MPY=$c; break; }; done
"$MPY" lab/migrate_models.py --auto || echo "the models' move stopped (user/migration-2.0.7.log says where): the Studio's start goes on with it"
bash fetch-models.sh --update; r=$?
[ $r = 0 ] || [ $r = 5 ] || stop "a download did not complete (fetch-models.sh says which above): Update again goes on from there"
# HERESY 1567: an older version's weights of models the Studio no longer reads (SDXL since 1405, Krea 2 since 1428, the sliders since
# 1449) stay where it put them: said with their size and how to free the space, never removed here
old=()
for d in artwork/SDXL-Artwork-Model artwork/Krea-2-Muse artwork/Krea-2-Turbo models/artist/SDXL-Artwork-Model models/artist/Krea-2-Muse models/artist/Krea-2-Turbo; do [ -d "$d" ] && old+=("$d"); done   # paths: 2.0.6 (and where 2330's move put them)
ls sliders/*.gguf >/dev/null 2>&1 && old+=("sliders/*.gguf")
if [ ${#old[@]} -gt 0 ]; then
  echo
  echo "weights of models the Studio no longer uses, kept as an older version left them:"
  for d in "${old[@]}"; do echo "  $(du -shc $d 2>/dev/null | tail -1 | cut -f1)  $d"; done
  echo "  nothing reads them now; to free the space: rm -rf ${old[*]}"
fi
echo
UNITS="$HOME/.config/systemd/user"
if [ -f "$UNITS/heresy-lab.service" ] && [ ! -f "$UNITS/ruach-radio.service" ]; then   # HERESY 3547: an install from before the Radio
  echo "new since your install, the Radio as a service of its own: ./systemd/install-units.sh, then systemctl --user enable --now ruach-radio"
fi
echo "${G}Updated to $(cat VERSION 2>/dev/null).${X} Start it again: systemctl --user restart heresy-lab ruach-studio (the Radio goes on; its new version: systemctl --user restart ruach-radio), or ./lab/start-lab.sh, then ./start.sh."
