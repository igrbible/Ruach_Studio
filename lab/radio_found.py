"""HERESY 3519 · «Be found» (Viktor 26.12.2026; heresy: radio/REGISTERS.md): is a channel ready for the registers where people look for radio, and the logo they
ask for. Nothing is told to any register from here: the room shows what each one wants, and the owner sends it himself. Only the station's own address is asked.

    ready(station, c, url)     the rows of the check: [{"id", "ok": yes | no | None (only a wish), …}]
    logo(root, data)           the owner's picture made square, without holes, in the sizes registers want: public/logo.png, icon-512.png, icon.png
Python's own library; the logo wants Pillow, which the lab has."""
import base64
import http.client
import io
import ipaddress
import os
import re
import socket
import ssl
import time
import urllib.parse

HOLE_S = 120                                                    # an air away for longer than this is a hole a register's robot may have met
DAYS = 7                                                        # what most of them want to see behind a station
SIZES = (2200, 1600, 1200)                                      # radio.net asks for 2200; a photograph that would weigh too much goes smaller
LOGO_MAX = 3_900_000                                            # the tower takes files of four megabytes


def ask(url, method="HEAD", headers=None, timeout=8):
    """(code, headers) of one request, no redirect followed and no sound taken; code 0 and words when nothing answers"""
    u = urllib.parse.urlsplit(url)
    c = (http.client.HTTPSConnection if u.scheme == "https" else http.client.HTTPConnection)(u.hostname, u.port, timeout=timeout)
    try:
        c.request(method, u.path or "/", headers=dict({"User-Agent": "ruach-radio", "Connection": "close"}, **(headers or {})))
        r = c.getresponse()
        return r.status, {k.lower(): v for k, v in r.getheaders()}
    except ssl.SSLCertVerificationError as e:
        return 0, {"say": "the server's certificate does not hold: " + (e.verify_message or "?")}
    except socket.gaierror:
        return 0, {"say": "the server's name is not found"}
    except (OSError, http.client.HTTPException, ValueError):
        return 0, {"say": "the server does not answer"}
    finally:
        c.close()


def outside(host):
    """whether strangers can reach a name at all: one of its addresses is no private one"""
    try:
        got = {ipaddress.ip_address(a[4][0].split("%")[0]) for a in socket.getaddrinfo(host, None)}
    except (OSError, ValueError):
        return False
    return any(a.is_global for a in got)


def unbroken(rows, now, at):
    """how long the channel has played without a hole, in seconds, by its log. at: when what sounds now began. A hole is longer than two minutes"""
    for r in reversed(rows):
        a, sec = r.get("at") or 0, r.get("seconds") or 0
        if at - (a + sec) > HOLE_S:
            break
        at = min(at, a)
    return max(0.0, now - at)


def ready(s, c, url):
    import radio_feed
    import radio_tower as tw
    ch, st = s.channel(c), s.station()
    page, now = st["page"], time.time()
    if not radio_feed.url_ok(url, True):
        raise ValueError("an address is wanted: https://radio.example.org")
    u = urllib.parse.urlsplit(url.rstrip("/"))
    host, own = u.hostname, f"[{u.hostname}]" if ":" in u.hostname else u.hostname
    open_ = outside(host)
    https = f"https://{own}" + (f":{u.port}" if u.scheme == "https" and u.port else "")
    plain = f"http://{own}" + (f":{u.port}" if u.scheme == "http" and u.port else "")
    out = [{"id": "open", "ok": open_, "host": host}]

    def stream(base):
        code, h = ask(f"{base}/{c}/live.mp3")
        ok = code == 200 and h.get("content-type") == "audio/mpeg"
        return ok, h.get("say") or ("" if ok else f"{code}")
    if open_ or u.scheme == "https":
        ok, say = stream(https)
        out.append({"id": "https", "ok": ok, "url": f"{https}/{c}/live.mp3", "say": say})
    else:
        out.append({"id": "https", "ok": False, "url": "", "say": ""})
    ok, say = stream(plain)
    out.append({"id": "plain", "ok": ok, "url": f"{plain}/{c}/live.mp3", "say": "" if say.startswith("30") else say})
    j = s.now_of(c)
    beside = unbroken(s.log(c), now, min(now, (j.get("now") or {}).get("at") or now)) if j else 0.0
    out.append({"id": "days", "ok": beside >= DAYS * 86400 if j else False, "hours": int(beside // 3600), "wish": bool(j)})
    out.append({"id": "name", "ok": bool(ch["name"].strip()), "value": ch["name"]})
    out.append({"id": "line", "ok": bool(ch["line"].strip()), "value": ch["line"]})
    out.append({"id": "genre", "ok": bool(ch["genre"].strip()), "value": ch["genre"]})
    out.append({"id": "logo", "ok": has_logo(s.root) is not None})
    out.append({"id": "contact", "ok": bool(page["contact"]), "value": page["contact"]})
    out.append({"id": "schedule", "ok": bool(page["schedule"]), "value": page["schedule"]})
    out.append({"id": "ai", "ok": page["ai_line"] is True})
    rights = set(st["rights"])
    n = sum(1 for r in s.rows(ch)[0] if r["take"] in rights)
    out.append({"id": "rights", "ok": n == 0, "n": n, "wish": True})
    return {"rows": out, "url": https if out[1]["ok"] else plain, "genre": ",".join(x for x in (tw.clean_channel({"genre": ch["genre"]})["genre"], "ai-generated" if page["ai_line"] else "") if x)}


# ------------------------------------------------------------------ the logo
def has_logo(root):
    """when the owner's picture was put there, or None"""
    try:
        return int(os.stat(root / "public" / "logo.png").st_mtime)
    except OSError:
        return None


def logo(root, data):
    """from a data: address of a PNG, JPEG or WebP; "" takes the picture away"""
    from PIL import Image, UnidentifiedImageError
    names, d = ("logo.png", "icon-512.png", "icon.png"), root / "public"
    if not data:
        for n in names:
            (d / n).unlink(missing_ok=True)
        return None
    m = re.fullmatch(r"data:image/(?:png|jpeg|webp);base64,([A-Za-z0-9+/=]+)", str(data))
    if not m:
        raise ValueError("a picture is wanted: PNG, JPEG or WebP")
    try:
        with Image.open(io.BytesIO(base64.b64decode(m.group(1), validate=True)), formats=("PNG", "JPEG", "WEBP")) as im:
            if im.width * im.height > 60_000_000 or min(im.size) < 200:
                raise ValueError("a picture of 200 to some 7000 points a side")
            im = im.convert("RGBA")
    except (UnidentifiedImageError, OSError, SyntaxError) as e:
        raise ValueError("this picture does not read") from e
    side = min(im.size)
    x, y = (im.width - side) // 2, (im.height - side) // 2
    im = im.crop((x, y, x + side, y + side))
    edge = im.resize((1, 1), Image.Resampling.BOX).getpixel((0, 0))[:3] if im.getextrema()[3][0] < 255 else (0, 0, 0)
    ground = (24, 24, 24) if sum(edge) > 300 else (250, 250, 248)            # registers take no holes: a light sign gets a dark ground, a dark one a light
    flat = Image.new("RGB", im.size, ground)
    flat.paste(im, mask=im.getchannel("A"))
    d.mkdir(parents=True, exist_ok=True)
    for name, sizes in (("logo.png", SIZES), ("icon-512.png", (512,)), ("icon.png", (192,))):
        for k in sizes:
            f = io.BytesIO()
            flat.resize((k, k), Image.Resampling.LANCZOS).save(f, "PNG", optimize=True)
            if len(f.getvalue()) <= LOGO_MAX or k == sizes[-1]:
                break
        p = d / f".{name}.part"
        p.write_bytes(f.getvalue())
        os.replace(p, d / name)
    return has_logo(root)
