#!/usr/bin/env python3
"""HERESY 2649 (the native Windows port): fetch-models.sh's twin in Python, for Windows (and any machine without bash). The least a song needs,
each file said with its size before anything comes, at the revisions pinned in heresy/hf-revisions.txt, through our triple guard
(tools/hf_guard.py: the pin, the pinned size, our manifest's SHA-256), each file put into its room as lab/paths.py places it.
A file Hugging Face does not give comes from the second channels (heresy/hf-channels.tsv), held to the same SHA-256, its line naming who gave it.

    python launcher/fetch_models.py                  the whole of YuE2 (HERESY 2952): the Studio's default backbone (HERESY 3140: YuE2-RS-FTW-4.6B
                                                     at Q8_0, Q6_K for a card that takes Q6_K, from its own repo once heresy/hf-revisions.txt pins it;
                                                     RS-TW 2.0x0.75 before) and m-a-p's own at this card's quant, m-a-p's Standard decoder and ours
                                                     (RS x3 v2), the transcriber (SheetSage2
                                                     with MERT, F32) and its Refined mode (anime-song's, CC BY-NC 4.0)
                                                     (HERESY 3535: an AMD or Intel card's, by its memory, where the Vulkan engine sees it)
    python launcher/fetch_models.py --quant Q8_0     another quant: BF16, Q8_0, Q6_K, Q5_K_M (m-a-p's own: no fine-tune at it)
    python launcher/fetch_models.py --transcriber-only   the transcriber and its Refined mode alone (Engine -> Models on Windows without
                                                     Git for Windows); --transcriber is kept and changes nothing: the transcriber always comes
    python launcher/fetch_models.py --set song       HERESY 3539: only what a song needs (the Studio's default backbone and the two decoders), or
                                                     --set all, the whole of YuE2; with neither, the question offers both and the answer is kept
                                                     (user/model-set), so an update never brings what was left out
    python launcher/fetch_models.py --plan | --yes   the plan alone | no question
Exit 0 when every planned file is here, 5 when not asked for, 1 when a download failed; asked by the install in a folder that has a model to sing
with already, 0 in all three (HERESY 3547).
"""
import argparse
import os
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT = Path(os.path.abspath(__file__)).parent.parent
sys.path.insert(0, str(ROOT / "lab"))
import paths  # noqa: E402
import winx  # noqa: E402
winx.utf8_console()   # HERESY 2935: run by hand with its output in a file (cp1251), it ended on the first non-Latin letter

V2, FT = "goldhub/Ruach_Studio_Models_v2", "goldhub/YuE2-RS-Finetunes"
# HERESY 3140 (Viktor 01.12.2026: «включать нашу 4.6B модель + x3 v1 декодер основными по дефолту»; «модель 4.6B тянем из её собственного репо»):
# YuE2-RS-FTW-4.6B, the Studio's default from 2.1.0, from its own repo (the GGUFs at its root); fetch-models.sh's FTW
FTW = "goldhub/YuE2-RS-FTW-4.6B_v2"   # HERESY 3436: v2


def ftw_quant(quant):
    """the 4.6B's quant for the card's (lab/default_model.py's ftw_quant): Q8_0 for BF16 and Q8_0, Q6_K for Q6_K, none below"""
    return {"BF16": "Q8_0", "Q8_0": "Q8_0", "Q6_K": "Q6_K"}.get(quant, "")
NT = os.name == "nt"


def rev(repo):
    for f in (os.environ.get("HF_REVS", ""), str(ROOT / "heresy" / "hf-revisions.txt")):
        if f and os.path.isfile(f):
            for line in open(f, encoding="utf-8"):
                parts = line.split()
                if len(parts) >= 2 and parts[0] == repo:
                    return parts[1]
    return "main"


def mac_quant():
    """A Mac's backbone by its unified memory (the card and the processor share it): 16 GB and up Q8_0, 8 GB Q6_K, less Q5_K_M."""
    try:
        gb = int(subprocess.run(["sysctl", "-n", "hw.memsize"], capture_output=True, text=True, timeout=10, encoding="utf-8", errors="replace").stdout.strip()) / 2 ** 30
    except (OSError, ValueError, subprocess.SubprocessError):
        return "Q6_K"
    return "Q8_0" if gb >= 15 else "Q6_K" if gb >= 7.5 else "Q5_K_M"


def card_quant(nvidia=True):
    """launcher/env.sh's ruach_quant: BF16 from 23 GB of the first card, Q8_0 from 7, Q6_K from 4.5, else Q5_K_M (no card too). HERESY 3535 (a 24 GB
    Radeon began with the smallest 3B, as nvidia-smi was the only one asked): with no NVIDIA card (or nvidia False, the install for one without it) the
    memory of the AMD or Intel card the Studio's Vulkan engine sees, by the same steps up to Q8_0."""
    vram = nvidia_vram() if nvidia else 0
    if vram:
        return "BF16" if vram >= 23000 else quant_for(vram)
    card = None
    try:
        import gpu_other
        card = gpu_other.vulkan_card(ROOT)
    except Exception as e:  # noqa: BLE001 - the install goes on: the smallest, as before
        print(f"the graphics card could not be asked for its memory ({type(e).__name__}: {e})")
    if not card:
        return "Q5_K_M"
    q = quant_for(card["total_mb"])
    print(f"the card: {card['name']}, {card['total_mb'] / 1024:.1f} GB, on the Vulkan engine (beta): the models at {q}")
    return q


def quant_for(vram):
    return "Q8_0" if vram >= 7000 else "Q6_K" if vram >= 4500 else "Q5_K_M"


def nvidia_vram():
    """MiB of the first NVIDIA card, 0 when none answers"""
    smi = shutil.which("nvidia-smi") or (str(Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "nvidia-smi.exe") if NT else None)
    vram = 0
    if smi and os.path.isfile(smi) if NT else smi:
        try:
            out = subprocess.run([smi, "--query-gpu=memory.total", "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=20, encoding="utf-8", errors="replace").stdout
            vram = int(float(out.split()[0]))
        except (OSError, ValueError, IndexError, subprocess.SubprocessError):
            vram = 0
    return vram


def env():
    e = dict(os.environ, HF_HOME=str(ROOT / "tmp" / "hf"), HF_HUB_CACHE=str(ROOT / "tmp" / "hf" / "hub"),
             HUGGINGFACE_HUB_CACHE=str(ROOT / "tmp" / "hf" / "hub"), HF_HUB_DISABLE_TELEMETRY="1", PYTHONUTF8="1")
    if NT and not e.get("SSL_CERT_FILE"):                # 2649: uv's Python on a fresh Windows trusts no root yet: certifi's bundle
        try:
            import certifi
            e["SSL_CERT_FILE"] = certifi.where()
        except ImportError:
            pass
    scripts = Path(sys.executable).parent
    hf = scripts / "hf"
    if not NT and hf.is_file():                          # HERESY 3429: on Windows tools/hf_guard.py runs the module by Python, not uv's hf.exe
        e["YUE2_HF"] = str(hf)
    return e


def plan(entries):
    """models_plan.py over the entries: [(state, size, repo, rev, path, base, pack)], the bytes to get, the files, the free disk."""
    text = "".join("\t".join(e) + "\n" for e in entries)
    r = subprocess.run([sys.executable, str(ROOT / "tools" / "models_plan.py"), str(ROOT)], input=text, capture_output=True, text=True,
                       env=env(), encoding="utf-8")
    rows, total = [], (0, 0, -1)
    for line in r.stdout.splitlines():
        f = line.split("\t")
        if f[0] == "#total":
            total = (int(f[1]), int(f[2]), int(f[3]))
        elif f[0] == "#offline":
            print(f"offline: {f[1]} (its pinned list could not be read)")
        elif len(f) == 7:
            rows.append((f[0], int(f[1]), f[2], f[3], f[4], f[5], f[6]))
    return rows, total


def full(p):
    return p.is_file() and p.stat().st_size > 0


def hs(n):
    return f"{n / 1e9:.1f} GB" if n >= 1e9 else f"{n / 1e6:.0f} MB" if n >= 1e6 else f"{n / 1e3:.0f} KB"


def parts_in(folder):
    """HERESY 2986: {path: size} of every unfinished part (*.incomplete) under FOLDER"""
    out = {}
    for d, _, fs in os.walk(folder):
        for n in fs:
            if n.endswith(".incomplete"):
                try:
                    out[os.path.join(d, n)] = os.path.getsize(os.path.join(d, n))
                except OSError:
                    pass
    return out


def xet_heard():
    """HERESY 3595: what Xet says it has received, by its own log (tools/hf_guard.py's XetHeard, 3224), from now on; None where that cannot be read"""
    try:
        if str(ROOT / "tools") not in sys.path:
            sys.path.insert(0, str(ROOT / "tools"))
        import hf_guard
        return hf_guard.XetHeard(os.path.join(os.environ.get("HF_XET_CACHE") or str(ROOT / "tmp" / "hf" / "xet"), "logs"))
    except Exception:  # noqa: BLE001 - the bytes on disk alone, as before
        return None


def ticker(part, size, stop, out=None, every=2.0, line_every=60.0):
    """HERESY 2931 (the 2.1.0-rc1 Windows soak: the backbone's 2.6 GB came with no sign for minutes, a window that looks hung): while a file
    comes, how much of it is here, from the size of the downloader's unfinished part (hf_guard's .ruach-part, its *.incomplete). In a
    console, one line kept up to date; elsewhere (a log), a line a minute. Nothing is said before the first byte.
    HERESY 2984: PART may be one file's own *.incomplete (a direct download), and then only it counts, not another file's part kept
    beside it for the next run (the VM's 25.11.2026 run said «21 MB of 2 KB (922636%)» for ep317's yaml beside its cut-short ckpt).
    HERESY 2986: over a folder (hf_guard's .ruach-part, which every file models/.incomplete/ takes in shares) only the parts this download makes
    or adds to count; another file's part kept there from a run cut short stays as it was and is left out (the check of 2984 saw the twin's
    hf_guard route say «4 MB of 22 KB (15946%)»).
    HERESY 3595 (the rehearsal in Windows, 31.12.2026: «8 MB of 2.6 GB (0%)» for minutes, till the file was whole, and the day before a person took that
    for a dead line and broke it off): Xet keeps what comes out of its order in memory first, so over a folder what it has received counts too, the
    larger of the two; the last hundredth is said only by the disk."""
    out = out or sys.stdout
    tty = out.isatty()
    said, last = False, 0.0
    one = str(part).endswith(".incomplete")
    before, moving = ({} if one else parts_in(part)), set()
    heard = None if one else xet_heard()
    while not stop.wait(every):
        got = 0
        if one:
            try:
                got = os.path.getsize(part)
            except OSError:
                pass
        for f, n in ({} if one else parts_in(part)).items():
            if f in moving or before.get(f) != n:      # made or added to while this download runs
                moving.add(f)
                got += n
        if heard:
            try:
                got = max(got, min(heard.bytes() or 0, size * 99 // 100))
            except Exception:  # noqa: BLE001
                heard = None
        if not got:
            continue
        line = f"          {hs(got)} of {hs(size)}" + (f" ({100 * got // size}%)" if size else "")
        if tty:
            out.write("\r" + line + "   ")
            out.flush()
            said = True
        elif time.time() - last >= line_every:
            out.write(line + "\n")
            out.flush()
            last = time.time()
    if said:
        out.write("\r" + " " * 48 + "\r")
        out.flush()


# HERESY 3539 (the first start in two buttons, «Sing now» and «Everything»): the answer is kept in user/model-set, «song» or «all». Everything is the
# whole of YuE2 (HERESY 2952). What «song» leaves out (m-a-p's own backbone, the transcriber, its Refined mode) is fetched from the room that wants it
SETS = ("song", "all")
NOT_NOW = {True: "not downloaded: the Studio cannot sing without them. Start Ruach Studio again when you want them: the install goes on from here and asks again",
           False: "not downloaded: run this again, or Engine -> Models in the Studio, when you want them"}
SET_FILE = ROOT / "user" / "model-set"


def kept_set():
    try:
        s = SET_FILE.read_text(encoding="utf-8").strip()
    except OSError:
        return ""
    return s if s in SETS else ""


def keep_set(s):
    try:
        SET_FILE.parent.mkdir(parents=True, exist_ok=True)
        SET_FILE.write_text(s + "\n", encoding="utf-8")
    except OSError as e:
        print(f"the choice could not be kept ({e}): the next start asks again")


def wanted(rows, only=None):
    """the rows to download, and their bytes: of the pack «song» alone where only says so"""
    r = [x for x in rows if x[0] in ("get", "changed") and (only != "song" or x[6] == "song")]
    return r, sum(x[1] for x in r)


def minutes(n):
    """how long n bytes take at 100 Mbit/s, in whole minutes"""
    return max(1, round(n * 8 / 100e6 / 60))


def ask_set(song, whole, free, small=False):
    """the question with both sets, each with its size and its time: «song», «all», or None (not now)"""
    room = free < 0 or free >= whole * 1.05
    ours = "m-a-p's YuE2-3B, small enough for this computer, and the decoders" if small else "the Studio's own model and its decoders"
    print("What shall come now? (the minutes are at 100 Mbit/s)")
    print(f"  1  Sing now     {hs(song):>8}, about {minutes(song)} min: {ours}. Every song from words, its score, your LoRAs")
    print(f"  2  Everything   {hs(whole):>8}, about {minutes(whole)} min: that, and covers and scores from a recording" + ("" if small else ", and m-a-p's own YuE2-3B beside ours")
          + ("" if room else " (no room for it on this disk)"))
    print("  n  Not now")
    print("What you leave out says so in its room, with a button that fetches it.")
    while True:
        a = input("1, 2 or n? [1] ").strip().lower()
        if a in ("", "1", "y", "yes", "д", "да"):
            return "song"
        if a == "2" and room:
            return "all"
        if a in ("n", "no", "н", "нет"):
            return None


def first_sets():
    """launcher/first-sets.tsv anew, from the pinned lists: its comment kept, a line a quant"""
    f = Path(__file__).with_name("first-sets.tsv")
    head = [x for x in f.read_text(encoding="utf-8").splitlines() if x.startswith("#")]
    out = []
    for q in ("BF16", "Q8_0", "Q6_K", "Q5_K_M"):
        rows, _ = plan(entries_for(q))
        if not rows or any(r[0] == "gone" for r in rows):
            print(f"{q}: the pinned lists could not be read whole, first-sets.tsv is left as it is")
            return 1
        s = [r for r in rows if r[6] == "song"]
        out.append(f"{q}\t{len(s)}\t{sum(r[1] for r in s)}\t{len(rows)}\t{sum(r[1] for r in rows)}")
    f.write_text("\n".join(head + out) + "\n", encoding="utf-8")
    print("\n".join(out))
    return 0


def entries_for(quant, transcriber_only=False):
    """what an install at this quant wants, a line a file: (repo, revision, path, folder, pack), the pack «song» what a song needs"""
    v2r, ftr, ftwr = rev(V2), rev(FT), rev(FTW)
    entries = []
    # HERESY 2952 (Viktor 23.11.2026, after a tester's «Cover or Remix» stayed dead on Windows: «и под Линь и под наши форки Винды и мака в базовые скачивания включи полный набор всех моделей бекбона YuE2»; asked what the whole set is, «Весь YuE2»):
    # m-a-p's own backbone beside ours, the transcriber in F32 (HERESY 2625) and its Refined mode at its own pin with its LICENSE and NOTICE (2388);
    # models_plan.py keeps the first line of a repo's path, so m-a-p's backbone written twice (Q5_K_M) counts once
    refr = rev(V2 + "#refined")
    rest = [(V2, v2r, "models/SheetSage2-F32.gguf", ".", "yue2"), (V2, v2r, "models/MERT-v2-FullSong-F32.gguf", ".", "yue2")]   # paths: repo
    if refr != "main":
        rest += [(V2, refr, p, ".", "yue2") for p in ("models/SheetSage2-Refined-F16.gguf", "models/SheetSage2-Refined/LICENSE",
                                                     "models/SheetSage2-Refined/NOTICE.md")]   # paths: repo
    if transcriber_only:
        entries = rest
    elif quant != "Q5_K_M":
        # HERESY 3140: the Studio's default, the 4.6B at its quant, once its repo is pinned here (a repo of ours comes only at a pin our
        # manifest holds); else, as before, RS-TW 2.0x0.75, else RS-FW 2.4x0.75, at the quant
        fq = ftw_quant(quant)
        if fq and ftwr != "main":
            rows, _ = plan([(FTW, ftwr, f"YuE2-RS-FTW-4.6B-{fq}.gguf", "models", "song")])
            if rows and rows[0][0] != "gone":
                entries.append((FTW, ftwr, f"YuE2-RS-FTW-4.6B-{fq}.gguf", "models", "song"))
        for m in () if entries else ("RS-TW-2.0x0.75", "RS-FW-2.4x0.75"):
            rows, _ = plan([(FT, ftr, f"YuE2-3B-{m}-{quant}.gguf", "models", "song")])
            if rows and rows[0][0] != "gone":
                entries.append((FT, ftr, f"YuE2-3B-{m}-{quant}.gguf", "models", "song"))
                break
    if not transcriber_only:
        if not entries:
            entries.append((V2, v2r, f"models/YuE2-3B-{quant}.gguf", ".", "song"))   # paths: repo
        entries += [(V2, v2r, "models/YuE2-Vae-F32.gguf", ".", "song"),             # paths: repo
                    (FT, ftr, "VAE-RS/YuE2-VAE-RS-x3_v2-F32.gguf", ".", "song")]   # HERESY 3597: x3 v2, the Studio's decoder (v1 before 2.2.4)
        entries += [(V2, v2r, f"models/YuE2-3B-{quant}.gguf", ".", "yue2")] + rest   # paths: repo
    return entries


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--quant", choices=("BF16", "Q8_0", "Q6_K", "Q5_K_M"))
    ap.add_argument("--transcriber", action="store_true")       # HERESY 2952: the transcriber always comes; kept so older lines still run
    ap.add_argument("--transcriber-only", action="store_true")
    ap.add_argument("--set", choices=SETS, default="")           # HERESY 3539
    ap.add_argument("--first-sets", action="store_true")
    ap.add_argument("--plan", action="store_true")
    ap.add_argument("--yes", "-y", action="store_true")
    ap.add_argument("--no-nvidia", action="store_true")          # HERESY 3535: the install without an NVIDIA card: the AMD or Intel card's memory asked
    ap.add_argument("--in-install", action="store_true")         # HERESY 3302: asked by the install (setup_win.py), for the words of a «no»
    a = ap.parse_args(argv)
    if a.first_sets:
        return first_sets()
    quant = a.quant or (mac_quant() if sys.platform == "darwin" else card_quant(not a.no_nvidia))
    entries = entries_for(quant, a.transcriber_only)
    rows, (get_bytes, get_files, free) = plan(entries)
    # HERESY 3539: two sets, where the choice is one: the song's files, and the rest of YuE2 beside them
    song, song_bytes = wanted(rows, "song")
    chosen = a.set or kept_set()
    two = not a.transcriber_only and 0 < len(song) < get_files and not chosen
    if chosen == "song" and not a.transcriber_only:
        left = get_bytes - song_bytes
        rows, get_bytes, get_files = [x for x in rows if x[6] == "song"], song_bytes, len(song)
        if left:
            print(f"left out, as you chose: the rest of YuE2, {hs(left)}: each part says so in its room, with a button that fetches it")
    print(f"Ruach Studio needs these files (the backbone at {quant}):")
    for st, size, repo, r, path, base, pack in rows:
        print(f"  {st:8} {hs(size):>8}  {path}")
    print(f"to download: {get_files} file(s), {hs(get_bytes)}" + (f"; free on this disk: {hs(free)}" if free >= 0 else ""))
    if two:
        print(f"to sing now: {len(song)} file(s), {hs(song_bytes)}")
    if a.plan:
        return 0
    if a.set and not a.transcriber_only:
        keep_set(a.set)
    if not get_files:
        return 0
    # HERESY 3547: an update whose bigger model does not come (a «no», a full disk, a broken line) stops no Studio that has a model to sing with:
    # the launchers start nothing after any other code than 0. The Standard decoder is the one launcher/start.py cannot start without. It holds for
    # both questions, the one with two sets (3539) and the plain one
    can_sing = a.in_install and full(paths.at(paths.ENGINE_VAE, ROOT) / "YuE2-Vae-F32.gguf") and any(full(f) for f in paths.backbones(ROOT))
    goes_on = "the Studio goes on with the model that is here; the rest is in Engine -> Models when you want it"

    def not_now(asked):
        """nothing comes: a «no» (asked), or nobody to ask; the exit code"""
        if can_sing:
            print(f"{'not downloaded' if asked else 'nobody to ask'}: {goes_on}")
        elif asked:
            print(NOT_NOW[bool(a.in_install)])
        return 0 if can_sing else 5
    if two and not a.yes:
        try:
            pick = ask_set(song_bytes, get_bytes, free, quant == "Q5_K_M")   # HERESY 3595: no model of ours at Q5_K_M
        except EOFError:
            return not_now(False)
        if pick is None:
            return not_now(True)
        keep_set(pick)
        if pick == "song":
            rows, get_bytes, get_files = song, song_bytes, len(song)
        a.yes = True
    if free >= 0 and free < get_bytes * 1.05:
        print("not enough free disk for them: nothing downloaded" + (f"; {goes_on}" if can_sing else ""))
        return 0 if can_sing else 1
    if not a.yes:
        try:
            if input("Download them now? [Y/n] ").strip().lower() not in ("", "y", "yes", "д", "да"):
                # HERESY 3302 (the 2.1.2 Windows VM round 3: «or Engine -> Models in the Studio» said where the user could not go, as the Studio
                # does not start without the models a song needs): in the install, how its next start goes on with them
                return not_now(True)
        except EOFError:
            return not_now(False)
    incoming = Path(paths.at(paths.INCOMING, ROOT))
    failed = 0
    for st, size, repo, r, path, base, pack in rows:
        if st not in ("get", "changed"):
            continue
        rel = path if base in ("", ".") else f"{base}/{path}"
        new = paths.new_of(rel)
        print(f"download  {new or rel}  {hs(size)}", flush=True)
        ok = False
        for attempt in (1, 2):                         # a burst earns a 429 from Hugging Face: once more after half a minute
            into = incoming / ("" if base in ("", ".") else base) if new else ROOT / ("" if base in ("", ".") else base)
            into.mkdir(parents=True, exist_ok=True)
            stop = threading.Event()                   # HERESY 2931: how far the file came, while it comes
            tick = threading.Thread(target=ticker, args=(into / ".ruach-part", size, stop), daemon=True)
            tick.start()
            try:
                g = subprocess.run([sys.executable, str(ROOT / "tools" / "hf_guard.py"), "download", "--quiet", repo, path, "--revision", r,
                                    "--local-dir", str(into)], env=env(), capture_output=True, text=True, encoding="utf-8")
            finally:
                stop.set()
                tick.join()
            if g.returncode == 0:
                if new:
                    dst = ROOT / new
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    os.replace(incoming / rel, dst)
                    pre = path.rsplit("/", 1)[0] + "/" if "/" in path else ""
                    chk = [sys.executable, str(ROOT / "tools" / "hf_expect.py"), "--repo", repo, "--rev", r, "--dir", str(dst.parent), "--files", path] + (["--strip", pre] if pre else [])
                else:
                    chk = [sys.executable, str(ROOT / "tools" / "hf_expect.py"), "--repo", repo, "--rev", r, "--dir", str(into), "--files", path]
                if subprocess.run(chk, env=env(), capture_output=True, text=True, encoding="utf-8", errors="replace").returncode == 0:
                    ok = True
                    break
            if attempt == 1:
                print("          not yet (" + ((g.stderr or g.stdout).strip().splitlines() or ["?"])[-1][:160] + "); once more in 30 s", flush=True)
                import time
                time.sleep(30)
        for line in (g.stdout or "").splitlines():     # the second channel (tools/hf_channels.py): who delivered what Hugging Face did not
            if ok and line.startswith("via "):
                print("          " + line.strip(), flush=True)
        print(("done      " if ok else "failed    ") + (new or rel), flush=True)
        failed += 0 if ok else 1
    print(f"models: {'every file here' if not failed else f'{failed} failed: ' + (goes_on if can_sing else 'run this again, it goes on where it stopped')}")
    return 1 if failed and not can_sing else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
