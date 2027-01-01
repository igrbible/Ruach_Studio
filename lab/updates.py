"""HERESY 1169 (Viktor 07.10.2026: «проверка на обновления — раз в сутки, неделю, месяц, никогда, кнопка "проверить сейчас",
... обновить автоматом, вручную. Попап для пользователя нового, скажем, через сутки. Настройка в Engine… наверное на тегах
новых релизов»): the Studio's releases on GitHub against its own VERSION. Read over plain HTTPS, no token (sixty asks an
hour from one address; a daily look is one). When to look is the page's (its schedule, or «Check now»); the lab keeps
only the last answer (user/updates.json), nothing about the user, and sends nothing but the request itself.

An update runs only where the Studio is a clone of its own repository (git, origin igrbible/Ruach_Studio, nothing that git
tracks changed by hand): there it fetches the tag, checks it out, builds, and restarts the Studio's units, while nothing
runs. Anywhere else (a development tree, a copy without git) the answer says why, and how to update by hand.

    GET  /update                       the version here, the last check, the release candidates' choice, can it run here
    POST /update {"check": true, "rc": true}      ask GitHub now (rc: release candidates count too)
    POST /update {"run": "2.0.0-rc3"}  update to that release (409 while a job runs or where it cannot run)
    GET  /update/log                   the running update's words

HERESY 3183 (the 2.1.0 Windows soak, round 1, 02.12.2026: after the update Engine → Updates showed 2.1.0-rc2's check of 25.11 as this version's,
«up to date, looked 7 days ago», until a new check ran): each check keeps the version that made it (asked_by); a check made by another version, or
by one before this rule, is not shown as this one's: status() answers as if none was made («not looked yet»), so the page's schedule asks GitHub at
its next look (unless it is set to never) and Check now does at once."""
import json, os, re, shutil, subprocess, time, urllib.request
from pathlib import Path

import winx

REPO = "igrbible/Ruach_Studio"
API = "https://api.github.com/repos/" + REPO + "/releases?per_page=30"
UNIT = "ruach-update"


def version_key(tag):
    """2.0.0-rc3 → (2, 0, 0, 0, 3); 2.0.0 → (2, 0, 0, 1, 0): a release ranks above its candidates. None: not a version."""
    m = re.match(r"^v?(\d+)\.(\d+)\.(\d+)(?:-rc\.?(\d+))?$", str(tag or "").strip())
    if not m:
        return None
    a, b, c, rc = m.groups()
    return (int(a), int(b), int(c), 0 if rc else 1, int(rc or 0))


def current(root):
    p = Path(root) / "VERSION"
    return p.read_text(encoding="utf-8").strip() if p.is_file() else ""


def _state_file(config_dir):
    return Path(config_dir) / "updates.json"


def _load(config_dir):
    try:
        return json.loads(_state_file(config_dir).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _save(config_dir, state):
    f = _state_file(config_dir)
    tmp = f.with_suffix(".json.part")
    tmp.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(f)


def _git(root, *args):
    r = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, timeout=30, encoding="utf-8", errors="replace")
    return r.returncode, r.stdout.strip(), r.stderr.strip()


def can_run(root):
    """(True, "") where an update can run; else (False, why), said as it is."""
    root = Path(root)
    # packaged (Claude, 07.11.2026, the WSL2 and AppImage trials): the Studio is not a clone there; its launcher brings the next version
    if os.environ.get("RUACH_LAUNCHER") == "appimage":
        return False, "this Studio is an AppImage: download the new RuachStudio AppImage and start it in place of this one (models, songs and settings stay in " + str(Path(root)) + ")"
    if os.environ.get("RUACH_LAUNCHER") == "native":    # HERESY 2930: RuachStudio.exe on Windows and macOS, from the release's zip
        return False, "this Studio runs from RuachStudio.exe: the tray menu's Check for updates opens the new release's page to download it"
    if not shutil.which("systemd-run"):
        return False, "this machine has no systemd-run for the update to run in: update by hand (git fetch --tags, git checkout the release, ./build.sh)"
    if not (root / ".git").exists():
        return False, "this Studio is not a git clone: update it by hand (download the new release, keep models/, outputs/ and user/)"
    code, origin, _ = _git(root, "remote", "get-url", "origin")
    if code or REPO.lower() not in origin.lower():
        return False, "this is a development tree (its origin is not " + REPO + "): update it by hand"
    code, dirty, _ = _git(root, "status", "--porcelain", "--untracked-files=no")
    if code:
        return False, "git does not answer here"
    if dirty:
        return False, "files git tracks were changed by hand here (" + str(len(dirty.splitlines())) + "): an update would mix them; update by hand"
    return True, ""


def check(root, config_dir, rc=None):
    """Ask GitHub; keep and return the answer. rc None: candidates count when this is one (2.0.0-rc2 sees rc3)."""
    here = current(root)
    state = _load(config_dir)
    want_rc = bool(rc) if rc is not None else (version_key(here) or (0, 0, 0, 1, 0))[3] == 0
    req = urllib.request.Request(API, headers={"Accept": "application/vnd.github+json", "User-Agent": "Ruach-Studio"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            rels = json.loads(r.read().decode("utf-8"))
    except Exception as e:                                   # said, never an empty «no updates»
        state.update({"checked": int(time.time()), "error": winx.said(e)[:200], "asked_by": here})   # HERESY 3183: the version that asked
        _save(config_dir, state)
        return status(root, config_dir)
    found = [x for x in rels if not x.get("draft") and version_key(x.get("tag_name")) and (want_rc or not x.get("prerelease"))]
    best = max(found, key=lambda x: version_key(x["tag_name"]), default=None)
    latest = None
    if best:
        latest = {"tag": best["tag_name"], "version": best["tag_name"].lstrip("v"), "name": best.get("name") or best["tag_name"],
                  "notes": (best.get("body") or "")[:20000], "url": best.get("html_url") or "", "published": best.get("published_at") or "",
                  "candidate": bool(best.get("prerelease")) or version_key(best["tag_name"])[3] == 0}
    state.update({"checked": int(time.time()), "error": "", "latest": latest, "rc": want_rc, "asked_by": here})   # HERESY 3183
    _save(config_dir, state)
    return status(root, config_dir)


def status(root, config_dir):
    here, state = current(root), _load(config_dir)
    if state.get("asked_by") != here:                        # HERESY 3183: made by another version (before an update): not this one's look
        state = {"rc": state.get("rc")} if "rc" in state else {}
    latest = state.get("latest")
    newer = bool(latest and version_key(latest["tag"]) and version_key(here) and version_key(latest["tag"]) > version_key(here))
    ok, why = can_run(root)
    running = _unit_active()
    return {"current": here, "latest": latest, "newer": newer, "checked": state.get("checked", 0), "error": state.get("error", ""),
            "rc": state.get("rc"), "can_run": ok, "why": why, "running": running, "repo": REPO}


def _unit_active():
    """HERESY 2930: the update's unit runs now; no systemctl here (Windows, macOS): no unit can run, so none does (the Windows soak: /update was a 404)"""
    if not shutil.which("systemctl"):
        return False
    try:
        return subprocess.run(["systemctl", "--user", "is-active", "--quiet", UNIT], timeout=10).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def run(root, config_dir, tag, busy):
    """Start the update in a unit of its own (it outlives the lab's restart): (status, answer)."""
    root = Path(root)
    st = status(root, config_dir)
    if busy:
        return 409, {"error": "something runs: the update waits until nothing does"}
    if not st["can_run"]:
        return 409, {"error": st["why"]}
    if st["running"]:
        return 409, {"error": "an update runs already"}
    if not version_key(tag) or not (st["latest"] and st["latest"]["tag"].lstrip("v") == str(tag).lstrip("v")):
        return 400, {"error": "update to the release the last check found, by its name"}
    ref = st["latest"]["tag"]
    log = root / "tmp" / "update.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    # HERESY 2320: the lab through its reload (it restarts when /health says it is empty, the Videographer's workers included: the build
    # took minutes, and a shot or an upscale may have begun meanwhile); started when it was not running
    engine = "http://127.0.0.1:" + os.environ.get("YUE2CPP_PORT", "7777")
    restart = "systemctl --user restart ruach-studio; systemctl --user reload-or-restart heresy-lab"
    script = ("set -e; cd " + _q(root) + "; echo \"── $(date '+%F %T') · " + ref + "\"; git fetch --tags --force origin; "
              "prev=$(git rev-parse HEAD); git checkout -q " + _q(ref) + "; "
              # HERESY 3464 (the audit, 17.12.2026): a build that fails put the tree back where it was and built it again, the Studio not
              # restarted: before, the tree stayed on the new tag half built, and the version said was the new one
              "if ! NO_COLOR=1 ./build.sh --no-restart; then echo \"── the build failed: back to $prev\"; git checkout -q \"$prev\"; "
              "NO_COLOR=1 ./build.sh --no-restart || echo '── the old version did not build either: ./build.sh by hand'; "
              "echo '── failed: the Studio runs as before'; exit 1; fi; "
              "if systemctl --user is-enabled --quiet ruach-studio 2>/dev/null; then "
              # HERESY 3464: the build takes minutes, and a song may have begun in the engine meanwhile: the restart waits for it (an hour at most)
              "for i in $(seq 360); do curl -s --max-time 5 " + _q(engine + "/hardware") + " 2>/dev/null | grep -q '\"busy\": *true' || break; "
              "[ $i = 1 ] && echo '── the Studio renders: the restart waits until it is done'; sleep 10; done; "
              "echo '── restarting the Studio'; " + restart + "; "
              "else echo '── built: start the Studio again (./start.sh) to run " + ref + "'; fi; echo '── done'")
    subprocess.run(["systemd-run", "--user", "--quiet", "--collect", "--unit=" + UNIT, "--working-directory=" + str(root),
                    "/bin/bash", "-c", "(" + script + ") > " + _q(log) + " 2>&1"], check=True, timeout=30)
    return 202, {"started": ref}


def log_tail(root, lines=200):
    p = Path(root) / "tmp" / "update.log"
    try:
        return {"log": "\n".join(p.read_text(encoding="utf-8", errors="replace").splitlines()[-lines:])}
    except OSError:
        return {"log": ""}


def _q(s):
    return "'" + str(s).replace("'", "'\\''") + "'"


if __name__ == "__main__":                                   # a look from the console: python3 lab/updates.py [ROOT]
    import sys
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    print(json.dumps(check(root, root / "tmp", rc=True), ensure_ascii=False, indent=1)[:1500])
