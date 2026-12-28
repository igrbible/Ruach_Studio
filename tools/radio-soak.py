#!/usr/bin/env python3
"""radio-soak.py KIT [--seconds 90] [--lab http://127.0.0.1:41870] [--keep] · HERESY 3550: the Broadcaster of a running Studio, really on the air.
Switched on, a channel of its own (or the one that is there), every song of the library that may go out tagged, then the listeners' page and the stream itself, taken
without a break for longer than the keeper's patience (31 s: the fault of 28.12.2026 threw every listener out after 26), and off again: no process and no port left.
Exit 1 when anything failed. Python's own library; ffmpeg only to say how loud it was. --keep leaves it on the air. For a trial Studio: it tags its songs."""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

A = argparse.ArgumentParser()
A.add_argument("kit")
A.add_argument("--seconds", type=int, default=90)
A.add_argument("--lab", default="http://127.0.0.1:41870")
A.add_argument("--keep", action="store_true")
A = A.parse_args()
KIT, BAD = Path(A.kit), []
for s in (sys.stdout, sys.stderr):
    s.reconfigure(encoding="utf-8", errors="replace")


def check(ok, words, more=""):
    print(time.strftime("%H:%M:%S"), "ok  " if ok else "FAIL", words, "" if ok else f"· {str(more)[:700]}", flush=True)
    BAD.extend([] if ok else [words])
    return ok


def call(path, body=None, base=None, raw=False):
    r = urllib.request.Request((base or A.lab) + path, data=None if body is None else json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(r, timeout=60) as f:
            b = f.read()
            return f.status, b if raw else json.loads(b or b"{}")
    except urllib.error.HTTPError as e:
        b = e.read()
        return e.code, b if raw or not b.startswith(b"{") else json.loads(b)
    except OSError as e:
        return 0, {"error": repr(e)}


def row(c):
    s = call("/radio/state")[1]
    return s, next((r for r in s.get("channels") or [] if r["id"] == c), {})


def main():
    c, j = call("/radio/switch", {"on": True})
    if not check(c == 200 and j.get("port"), "switched on, the room has a port of its own", j):
        return
    c, b = call("/", base=f"http://127.0.0.1:{j['port']}", raw=True)
    check(c == 200 and b"<html" in b[:2000].lower(), "the room opens there", (c, b[:200]))
    there = call("/radio/channel")[1].get("channels") or []
    c, j = (200, {"channel": there[0]}) if there else call("/radio/channel", {"op": "make", "fields": {"name": "Проба · soak"}})
    if not check(c == 200, "a channel", j):
        return
    ch = j["channel"]["id"]
    songs = sorted(p.name for p in (KIT / "outputs").iterdir() if any((p / f"audio.{x}").is_file() for x in ("wav", "flac", "mp3")))
    c, j = call("/radio/tag", {"takes": songs, "channel": ch, "to": "in"})
    check(c == 200 and j.get("tagged"), f"{len(j.get('tagged') or [])} of {len(songs)} songs tagged", j)
    c, j = call("/radio/air", {"c": ch, "on": True})
    check(c == 200, "ordered on the air", j)
    t0, s, r, up = time.time(), {}, {}, False
    while time.time() - t0 < 300 and not up:
        time.sleep(2)
        s, r = row(ch)
        tower = (s.get("tower") or {})
        up = bool(tower.get("up") and tower.get("port") and r.get("up") and r.get("now")) and call(f"/{ch}/now.json", base=tower["url"].rstrip("/"))[0] == 200
    if not check(up, f"it sounds, {time.time() - t0:.0f} s after the order", json.dumps({k: r.get(k) for k in ("trouble", "pool", "mode")} | {"service": s.get("service"), "measuring": s.get("measuring")}, ensure_ascii=False)):
        return
    url = s["tower"]["url"].rstrip("/")
    for p in ("/", f"/{ch}", "/channels.json", f"/{ch}/listen.m3u", "/healthz", "/status-json.xsl"):
        c, b = call(p, base=url, raw=True)
        check(c == 200 and len(b) > 1, f"the listeners' door {p}", (c, b[:200]))
    starts = {n: k["starts"] for n, k in s["service"]["kids"].items()}
    mp3, t0, n, why = KIT / "tmp" / "radio-soak.mp3", time.time(), 0, ""
    mp3.parent.mkdir(exist_ok=True)
    try:
        with urllib.request.urlopen(f"{url}/{ch}/live.mp3", timeout=20) as f, open(mp3, "wb") as out:
            while time.time() - t0 < A.seconds:
                b = f.read(4096)
                if not b:
                    why = "the stream ended"
                    break
                out.write(b)
                n += len(b)
    except OSError as e:
        why = repr(e)
    el = time.time() - t0
    check(not why and n > el * 128000 / 8 * 0.9, f"{el:.0f} s of the stream in one piece, {n / 1000:.0f} kB", why or f"{n} bytes in {el:.0f} s")
    s, r = row(ch)
    now = {k: v["starts"] for k, v in s["service"]["kids"].items()}
    check(now == starts, f"nothing was begun anew meanwhile {now}", (starts, [x["say"] for x in s["service"].get("said", [])[-6:]]))
    check(not r.get("trouble") and not r.get("faults"), "no trouble said", (r.get("trouble"), r.get("faults")))
    print("     under:", r.get("under"), "· encoder begun anew:", r.get("encoder"), "· level:", r.get("level"))
    ff = next((str(p) for p in (KIT / "runtime/ffmpeg/ffmpeg.exe", KIT / "runtime/ffmpeg/ffmpeg") if p.is_file()), shutil.which("ffmpeg"))
    if ff:
        e = subprocess.run([ff, "-hide_banner", "-i", str(mp3), "-af", "volumedetect", "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
        m = re.search(r"mean_volume: (-?[\d.]+) dB", e)
        check(m and float(m[1]) > -50, f"it is music, not silence (mean {m[1] if m else '?'} dB)", e[-300:])
    mp3.unlink(missing_ok=True)
    if A.keep:
        return
    check(call("/radio/air", {"on": False, "now": True})[0] == 200, "ordered off")
    t0 = time.time()
    while time.time() - t0 < 60 and (row(ch)[0].get("service") or {}).get("kids"):
        time.sleep(1)
    check(not (row(ch)[0].get("service") or {}).get("kids"), f"off after {time.time() - t0:.0f} s, no air and no tower left", row(ch)[0].get("service"))
    check(call("/healthz", base=url)[0] == 0, "its port is closed")
    check(call("/radio/switch", {"on": False})[0] == 200, "switched off")


main()
print("radio-soak:", "all good" if not BAD else f"{len(BAD)} failed: " + "; ".join(BAD))
sys.exit(1 if BAD else 0)
