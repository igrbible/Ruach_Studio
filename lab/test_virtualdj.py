"""HERESY 3483 · Send to VirtualDJ: a UDP socket of the test's own stands for VirtualDJ and reads the two messages to the letter (the padding, the
empty type tag, deck A the take, deck B its original); a folder a source song, the original once, the takes numbered, one sent again keeps its number;
nothing written outside the export folder, through a link neither; refused in words: off, no folder, the folder gone, a name with a separator, a
port, an address, a quote; the lab's routes, deck B found by the family tree; a test page's scope keeps settings of its own.
    .venv/bin/python lab/test_virtualdj.py   (temporary folders, a lab of its own on a free port; no card, nothing sent off this machine)"""
import importlib.util
import json
import os
import shutil
import socket
import sys
import tempfile
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import virtualdj as V  # noqa: E402
fails = 0


def check(what, ok, said=""):
    global fails
    fails += not ok
    print(("PASS " if ok else "FAIL ") + what + ("" if ok else f"  ({str(said)[:500]})"))


def refused(fn, words, kind=ValueError):
    try:
        got = fn()
    except kind as e:
        return words in str(e)
    print("      not refused:", got)
    return False


tmp = Path(tempfile.mkdtemp(prefix="virtualdj-3483-"))
user, out = tmp / "user", tmp / "export"
out.mkdir()
deck = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
deck.bind(("127.0.0.1", 0))
deck.settimeout(2)
PORT = deck.getsockname()[1]


def heard(n):
    """n messages as an OSC receiver reads them: [(address, type tag)]"""
    got = []
    for _ in range(n):
        d = deck.recv(4096)
        end = d.index(b"\0")
        at = end + 4 - end % 4
        assert len(d) % 4 == 0 and not any(d[end:at]) and d[at:] == b",\0\0\0", d
        got.append(d[:end].decode("utf-8"))
    return got


def silent():
    deck.settimeout(0.2)
    try:
        return "a message came: %r" % deck.recv(4096)
    except TimeoutError:
        return ""
    finally:
        deck.settimeout(2)


def take(name, title, data=b"RIFF" + b"x" * 60, ext=".wav"):
    f = tmp / "audio" / (name + ext)
    f.parent.mkdir(exist_ok=True)
    f.write_bytes(data)
    return {"take": name, "title": title, "audio": f}


# ---- the settings
d = V.state(user)
check("off by default, on 127.0.0.1:19090, no folder; what is missing said", (d["enabled"], d["host"], d["port"], d["folder"], d["seen_as"], d["ready"]) ==
      (False, "127.0.0.1", 19090, "", "", False) and "Choose the export folder" in d["why"], d)
for bad, words in (({"port": 0}, "1 to 65535"), ({"port": "70000"}, "1 to 65535"), ({"port": True}, "1 to 65535"), ({"host": "a b"}, "IP address"), ({"host": "x:1"}, "IP address"),
                   ({"folder": str(tmp / "nowhere")}, "is not there"), ({"folder": "relative/x"}, "whole path"), ({"folder": str(tmp / "kit" / "outputs")}, "outside the Studio's own"),
                   ({"seen_as": 'D:\\a"b'}, "quotes"), ({"seen_as": "D:\\a\nb"}, "quotes"), ({"enabled": "yes"}, "true or false"), ([], "JSON")):
    (tmp / "kit" / "outputs").mkdir(parents=True, exist_ok=True)
    check(f"refused in words: {bad}", refused(lambda b=bad: V.put(user, "", b, (tmp / "kit",)), words) and not (user / "virtualdj.json").exists())
s = V.put(user, "", {"enabled": True, "port": str(PORT), "folder": str(out)})
check("kept whole, ready, no note for a plain path", s["enabled"] and s["port"] == PORT and s["ready"] and not s["note"] and V.load(user)["folder"] == str(out), s)
check("a test page's scope has settings of its own", V.load(user, "claude")["enabled"] is False and refused(lambda: V.load(user, "../x"), "bad scope"))
(user / "virtualdj-broken.json").write_text('{"enabled": 1, "port": [3], "host": "a b", "folder": 5}')
check("a file broken by hand: the defaults stand", V.load(user, "broken")["port"] == 19090 and V.load(user, "broken")["enabled"] is False, V.load(user, "broken"))

# ---- the packet
for path, zeros in (("/a", 3), ("/ab", 2), ("/abc", 1), ("/abcd", 4)):
    check(f"the address closed by {zeros} zeros, then the empty type tag ({path})", V.packet(1, path) == f'/vdj/deck/1/load/"{path}"'.encode() + bytes(zeros) + b",\0\0\0", V.packet(1, path))
check("the path as VirtualDJ sees it: a share, a drive, a drive's root, a folder", V.seen_path("\\\\host\\share\\", "S", "f.wav") == "\\\\host\\share\\S\\f.wav" and
      V.seen_path("D:\\", "S", "f.wav") == "D:\\S\\f.wav" and V.seen_path("D:/x", "S", "f.wav") == "D:/x\\S\\f.wav" and V.seen_path("/srv/dj", "S", "f.wav") == "/srv/dj/S/f.wav")
check("a song's folder in plain ASCII", [V.plain(*x) for x in (("Été à Paris / no. 2", ""), ("Песня 12", "20261222-1-ru"), ("99", "t"), ("", "Мой"), ("CON", ""), ("..", ""))] ==
      ["Ete-a-Paris-no-2", "20261222-1-ru", "99", "song", "song-CON", "song"], [V.plain(*x) for x in (("Été à Paris / no. 2", ""), ("Песня 12", "20261222-1-ru"), ("99", "t"), ("", "Мой"), ("CON", ""), ("..", ""))])

# ---- the export and the two messages
song, minus, minus2 = take("t-song", "Night Road"), take("t-minus", "Night Road · minus", b"RIFF" + b"m" * 80), take("t-minus-2", "Night Road · minus", b"fLaC" + b"n" * 30, ".flac")
r = V.deliver(user, "", minus, song)
check("two messages, deck A the take, deck B its original, the path in quotes, nothing about playing", heard(2) ==
      [f'/vdj/deck/1/load/"{out}/Night-Road/Night-Road-take-01.wav"', f'/vdj/deck/2/load/"{out}/Night-Road/Night-Road-original.wav"'] and r["sent"] == 2 and not silent(), r)
check("the files whole", (out / "Night-Road/Night-Road-take-01.wav").read_bytes() == minus["audio"].read_bytes() and (out / "Night-Road/Night-Road-original.wav").read_bytes() == song["audio"].read_bytes())
first = (out / "Night-Road/Night-Road-original.wav").stat().st_ino
V.deliver(user, "", minus2, song), V.deliver(user, "", minus, song), heard(4)
check("a second take numbered 02 in its own format; the first sent again keeps 01; the original copied once", sorted(f.name for f in (out / "Night-Road").iterdir()) ==
      ["Night-Road-original.wav", "Night-Road-take-01.wav", "Night-Road-take-02.flac", "ruach.json"] and (out / "Night-Road/Night-Road-original.wav").stat().st_ino == first,
      sorted(f.name for f in (out / "Night-Road").iterdir()))
r = V.deliver(user, "", song)
check("a take made from nothing here: deck A alone, its song's one original", r["sent"] == 1 and r["b"] == "" and heard(1) == [f'/vdj/deck/1/load/"{out}/Night-Road/Night-Road-original.wav"'] and not silent(), r)
other = take("t-other", "Night Road")
V.deliver(user, "", other), heard(1)
check("another song of the same title: a folder of its own", (out / "Night-Road-2/Night-Road-2-original.wav").is_file() and len(list((out / "Night-Road").iterdir())) == 4)
minus["audio"].write_bytes(b"RIFF" + b"M" * 90)
V.deliver(user, "", minus, song), heard(2)
check("a take whose audio changed is copied anew under its number", (out / "Night-Road/Night-Road-take-01.wav").read_bytes() == minus["audio"].read_bytes())
(out / "Night-Road/ruach.json").write_text(json.dumps({"source": "t-song", "original": "../../x", "takes": {"t-minus": {"n": "../../x"}, "z": 3}}))
V.deliver(user, "", minus, song), heard(2)
check("an index broken by hand leads nowhere: the next free number", (out / "Night-Road/Night-Road-take-03.wav").is_file() and not (tmp / "x").exists() and not list(tmp.glob("**/*.part")))
if hasattr(os, "symlink") and os.name != "nt":
    away = tmp / "away"
    away.mkdir()
    (away / "ruach.json").write_text(json.dumps({"source": "t-linked"}))
    (out / "Linked").symlink_to(away)
    precious = tmp / "precious.wav"
    precious.write_bytes(b"mine")
    V.deliver(user, "", take("t-linked", "Linked")), heard(1)
    (out / "Linked-2/Linked-2-original.wav").unlink()
    (out / "Linked-2/Linked-2-original.wav").symlink_to(precious)
    V.deliver(user, "", take("t-linked", "Linked")), heard(1)
    check("a link in the export folder is never written through (a folder, a file)", [f.name for f in away.iterdir()] == ["ruach.json"] and precious.read_bytes() == b"mine" and
          not (out / "Linked-2/Linked-2-original.wav").is_symlink())

s = V.put(user, "", {"seen_as": "\\\\STUDIO\\Мои сеты"})
r = V.deliver(user, "", song)
check("letters outside ASCII in the folder as VirtualDJ sees it: sent as UTF-8, and said", "plain English" in s["note"] and r["note"] == s["note"] and
      heard(1) == ['/vdj/deck/1/load/"\\\\STUDIO\\Мои сеты\\Night-Road\\Night-Road-original.wav"'], s)
V.put(user, "", {"seen_as": "", "enabled": False})
check("off: refused, nothing sent", refused(lambda: V.deliver(user, "", minus, song), "is off", V.Refused) and not silent())
V.put(user, "", {"enabled": True})
check("the same take on both decks: refused", refused(lambda: V.deliver(user, "", song, song), "same take", V.Refused))
V.put(user, "", {"host": "no-such-computer.invalid"})
check("an address nobody answers to: said", refused(lambda: V.deliver(user, "", song), "No computer answers", V.Refused))
real = socket.getaddrinfo                                # HERESY 3497: a name with both addresses, the IPv6 one first (no socket opened to it)
socket.getaddrinfo = lambda *a, **k: [(socket.AF_INET6, socket.SOCK_DGRAM, 17, "", ("::1", PORT, 0, 0)), (socket.AF_INET, socket.SOCK_DGRAM, 17, "", ("127.0.0.1", PORT))]
V.put(user, "", {"host": "both-ways"})
try:
    r = V.deliver(user, "", song)
except V.Refused as e:
    r = e
finally:
    socket.getaddrinfo = real
check("a name with an IPv6 and an IPv4 address: sent to the IPv4 one, where VirtualDJ listens", not isinstance(r, V.Refused) and len(heard(1)) == 1, r)
V.put(user, "", {"host": ""})
gone = tmp / "gone"
out.rename(gone)
check("the export folder gone since: said in the state and at the sending, not made again", not V.state(user)["ready"] and "is not there" in V.state(user)["why"] and
      refused(lambda: V.deliver(user, "", song), "is not there", V.Refused) and not out.exists() and not silent())
gone.rename(out)

# ---- the lab's routes
spec = importlib.util.spec_from_file_location("lab_under_test", HERE / "lab.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)
kit = tmp / "kit"
lab.OUTPUTS, lab.CACHE, lab.KIT, lab.USER_DIR = kit / "outputs", kit / "cache", kit, kit / "user"
srv = ThreadingHTTPServer(("127.0.0.1", 0), lab.Handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()


def ask(path, body=None):
    q = urllib.request.Request(f"http://127.0.0.1:{srv.server_address[1]}{path}", None if body is None else json.dumps(body).encode(), {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(q, timeout=20) as a:
            return a.status, json.loads(a.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


for n, req in (("full", {"title": "Old Song"}), ("minus", {"title": "Old Song · minus", "parent": "full", "instrumental": True}), ("mute", {"title": "Mute"}), ("child", {"title": "Child", "parent": "mute"})):
    (lab.OUTPUTS / n).mkdir()
    (lab.OUTPUTS / n / "request.json").write_text(json.dumps(req))
    if n != "mute":
        (lab.OUTPUTS / n / "audio.wav").write_bytes(b"RIFF" + n.encode() * 9)
st, d = ask("/virtualdj")
check("GET /virtualdj: off, its defaults", st == 200 and d["enabled"] is False and d["port"] == 19090, d)
st, d = ask("/virtualdj/send", {"a": "minus"})
check("POST /virtualdj/send while off: 409 with the way on", st == 409 and "Engine" in d["error"] and not silent(), d)
check("POST /virtualdj: a folder not there 409, one inside the Studio 400", ask("/virtualdj", {"folder": str(tmp / "no")})[0] == 409 and ask("/virtualdj", {"folder": str(lab.OUTPUTS)})[0] == 400)
st, d = ask("/virtualdj", {"enabled": True, "port": PORT, "folder": str(out)})
check("POST /virtualdj: kept and said back", st == 200 and d["ready"] and (kit / "user/virtualdj.json").is_file() and not (kit / "user/virtualdj-claude.json").exists(), d)
st, d = ask("/virtualdj/send", {"a": "minus"})
check("deck B is the take it was made from, by the family tree", st == 200 and d["sent"] == 2 and heard(2) ==
      [f'/vdj/deck/1/load/"{out}/Old-Song/Old-Song-take-01.wav"', f'/vdj/deck/2/load/"{out}/Old-Song/Old-Song-original.wav"'], d)
st, d = ask("/virtualdj/send", {"a": "full", "b": "child"})
check("two takes named: a on deck A, b on deck B", st == 200 and [x.rsplit("/", 1)[1] for x in heard(2)] == ['Child-take-01.wav"', 'Child-original.wav"'], d)
st, d = ask("/virtualdj/send", {"a": "child"})
check("the take it was made from kept no audio: deck A alone", st == 200 and d["sent"] == 1 and d["b"] == "" and len(heard(1)) == 1 and not silent(), d)
before = sorted(str(f) for f in tmp.rglob("*"))
check("a name with a separator, none, a take not here, one without audio: refused, nothing sent, nothing written",
      [ask("/virtualdj/send", b)[0] for b in ({"a": "../minus"}, {"a": "..\\minus"}, {"a": "minus", "b": "a/b"}, {}, {"a": "nobody"}, {"a": "mute"}, [])] == [400, 400, 400, 400, 404, 404, 400] and
      not silent() and before == sorted(str(f) for f in tmp.rglob("*")))

# ---- HERESY 3584: what an instrumental was made from, and its Remaster
def put(n, req, meta=None, audio=True):
    (lab.OUTPUTS / n).mkdir()
    (lab.OUTPUTS / n / "request.json").write_text(json.dumps(req))
    (lab.OUTPUTS / n / "meta.json").write_text(json.dumps(dict({"title": req["title"]}, **(meta or {}))))
    if audio:
        (lab.OUTPUTS / n / "audio.wav").write_bytes(b"RIFF" + n.encode() * 9)


def master(n, stamp, source="the take", kind="remaster", files=("remaster_FINAL.flac", "remaster_FINAL.wav")):
    m = lab.OUTPUTS / n / "derived" / f"{kind}-{stamp}"
    m.mkdir(parents=True)
    for f in files:
        (m / f).write_bytes(b"RIFF" + (stamp + f).encode())
    (m / "manifest.json").write_text(json.dumps({"id": m.name, "kind": kind, "source": source, "files": [{"file": f, "format": f.rsplit(".", 1)[1]} for f in ("remaster_FINAL.flac", "remaster_FINAL.wav")]}))
    return m


def sent(n, **more):
    st, d = ask("/virtualdj/send", dict({"a": n}, **more))
    at = [x.split('"')[1] for x in heard(d["sent"])] if st == 200 else []
    return d, [Path(x).read_bytes() for x in at], [Path(x).name for x in at]


def own(n):
    return (lab.OUTPUTS / n / "audio.wav").read_bytes()


IMP = {"model": "import"}
REC = "20261230-120000-01-import-tape"
put(REC, {"title": "Tape", "style": "imported: tape.wav", "imported": {"file": "tape.wav"}}, IMP)
put("sung", {"title": "Cover", "parent": REC})
put("cover-minus", {"title": "Cover · minus", "parent": "sung", "instrumental": True})
put("arranged", {"title": "Tape · rock", "parent": REC, "instrumental": True})
d, got, names = sent("cover-minus")
check("3584: a minus of a song sung from a recording: the recording on deck B, not the sung song, and said so", got == [own("cover-minus"), own(REC)] and d["b_recording"] is True and
      d["a_remaster"] is False and names == ["Tape-take-01.wav", "Tape-original.wav"], d)
d, got, names = sent("arranged")
check("3584: a new arrangement of a recording: the recording on deck B, in the same folder", got == [own("arranged"), own(REC)] and d["b_recording"] and names == ["Tape-take-02.wav", "Tape-original.wav"], d)
d, got, _ = sent("sung")
check("3584: a sung song goes as before, with what it was made from", got == [own("sung"), own(REC)], d)
d, got, _ = sent("minus")
check("3584: an instrumental of a song sung here: that song, no recording said", got == [own("minus"), own("full")] and d["b_recording"] is False, d)
put("20261230-120001-01-import-mix", {"title": "Mix", "imported": {"file": "m.wav"}, "project_mix": {"id": "x"}}, IMP)
put("mix-minus", {"title": "Mix · minus", "parent": "20261230-120001-01-import-mix", "instrumental": True})
put("of-gone", {"title": "Gone · minus", "parent": "nobody", "instrumental": True})
put("20261230-120002-01-import-version", {"title": "Version", "imported": {"file": "v.wav"}, "parent": "nobody"}, IMP)
put("of-version", {"title": "Version · sung", "parent": "20261230-120002-01-import-version"})
put("of-version-minus", {"title": "Version · minus", "parent": "of-version", "instrumental": True})
d, got, _ = sent("mix-minus")
check("3584: a DAW project's mix is no recording: the take it was made from, as before", got == [own("mix-minus"), own("20261230-120001-01-import-mix")] and not d["b_recording"], d)
d, got, _ = sent("of-gone")
check("3584: what it was made from is gone: deck A alone", got == [own("of-gone")] and d["b"] == "" and not d["b_recording"] and not silent(), d)
d, got, _ = sent("of-version-minus")
check("3584: a track brought in as a version of a take that is gone is not called the recording", got == [own("of-version-minus"), own("of-version")] and not d["b_recording"], d)
SILENT = "20261230-120003-01-import-silent"
put(SILENT, {"title": "Silent", "imported": {"file": "s.wav"}}, IMP, audio=False)
put("of-silent", {"title": "Silent cover", "parent": SILENT})
put("of-silent-minus", {"title": "Silent cover · minus", "parent": "of-silent", "instrumental": True})
d, got, _ = sent("of-silent-minus")
check("3584: the recording kept no audio: the sung song", got == [own("of-silent-minus"), own("of-silent")] and not d["b_recording"], d)

old, new = master("cover-minus", "20261230-130000"), master("cover-minus", "20261230-140000")
master("cover-minus", "20261230-150000", "derived/stems-four/vocals.flac")
master("cover-minus", "20261230-145000", "derived/stems-four/vocals.flac", kind="debuzz", files=("debuzz.flac",))
master("cover-minus", "20261230-160000", "derived/debuzz-20261230-145000/debuzz.flac")
d, got, names = sent("cover-minus")
check("3584: with a Remaster the newest goes, never a stem's; its number kept; the recording beside it as it is; said", got == [(new / "remaster_FINAL.wav").read_bytes(), own(REC)] and
      d["a_remaster"] is True and d["b_recording"] is True and names == ["Tape-take-01.wav", "Tape-original.wav"], (d, names))
for f in new.glob("remaster_FINAL.*"):
    f.unlink()
d, got, _ = sent("cover-minus")
check("3584: the newest one's files gone: the one before it", got[0] == (old / "remaster_FINAL.wav").read_bytes(), d)
master("cover-minus", "20261230-170000", "derived/stems-four")
d, got, _ = sent("cover-minus")
check("3584: a Remaster mixed from a set of stems is the whole take's", got[0].startswith(b"RIFF20261230-170000"), d)
put("alone", {"title": "Alone", "instrumental": True})
m = master("alone", "20261230-130000")
d, got, names = sent("alone")
check("3584: sent alone as its Remaster it takes a number, never the original's file", got == [(m / "remaster_FINAL.wav").read_bytes()] and names == ["Alone-take-01.wav"] and d["a_remaster"] and
      not (out / "Alone/Alone-original.wav").exists(), (d, names))
master("sung", "20261230-130000")
d, got, _ = sent("arranged", b="sung")
check("3584: two takes named: each as its own Remaster when it has one", got[0] == own("arranged") and got[1].startswith(b"RIFF20261230-130000") and d["b_remaster"] is True and not d["b_recording"], d)

srv.shutdown()
deck.close()
shutil.rmtree(tmp, ignore_errors=True)
print("test_virtualdj:", "ok" if not fails else f"{fails} failed")
sys.exit(1 if fails else 0)
