"""HERESY 3583 · the counter of visits on the station's public page: what is read out of a pasted snippet and what is refused, in which words; the tag written anew, every value
escaped; the page's policy opened by the very origins and on the page alone; the mark of the page moved with it, and the page without it byte for byte as it was; an edge that gets it by
the feed's own message; the listeners on the line who hear no break.   .venv/bin/python lab/test_radio_count_3583.py"""
import json
import os
import re
import shutil
import sys
import tempfile
import threading
import time
from pathlib import Path

for k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(k, "2")
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import radio
import radio_count as rc
import radio_tower as tw
import test_radio_kit as kit
from test_radio_kit import FAILED, ask, check, hear, mp3, tune

ID = "aedd91dd-0000-42c2-b61e-df4e75790000"
UMAMI = f'<script defer src="https://count.example.org/script.js" data-website-id="{ID}"></script>'


def no(snippet, part, what, alone=False):
    try:
        got = rc.parse(snippet, alone)
    except ValueError as e:
        return check(part in str(e), f"refused: {what}" + ("" if part in str(e) else f", but in these words: {e}"))
    return check(False, f"refused: {what}, but it was taken: {got}")


def yes(snippet, want, to, what, alone=False):
    try:
        c = rc.parse(snippet, alone)
    except ValueError as e:
        return check(False, f"taken: {what}, but: {e}")
    k = tw.counter_of(c)
    good = c["set"] == want and k["to"] == to and tw.clean_counter(c) == c and tw.clean_counter(json.loads(json.dumps(c))) == c
    return check(good, f"taken: {what}" + ("" if good else f", but {c} → {k}"))


# ---- what is taken: the services' own snippets, as their documents give them
yes(UMAMI, {"data-website-id": ID}, "https://count.example.org", "Umami on a server of one's own")
check(rc.parse(UMAMI) == {"src": "https://count.example.org/script.js", "set": {"data-website-id": ID}}, "of it stay the address and the website's number")
yes(UMAMI.replace("defer", 'defer data-host-url="https://in.example.org/" data-domains="a.org,b.org" data-tag="r & d" data-auto-track="true"'),
    {"data-host-url": "https://in.example.org/", "data-domains": "a.org,b.org", "data-tag": "r & d", "data-auto-track": "true", "data-website-id": ID}, "https://in.example.org", "Umami whose counts go to another address")
yes(UMAMI.replace("count.example.org", "cloud.umami.is"), {"data-website-id": ID}, "https://gateway.umami.is", "Umami's cloud, which takes the counts at an address of its own")
yes('\n<!-- Cloudflare Web Analytics --><script defer src=\'https://static.cloudflareinsights.com/beacon.min.js\' data-cf-beacon=\'{"token": "0123456789abcdef0123456789abcdef"}\'></script><!-- End Cloudflare Web Analytics -->\n',
    {"data-cf-beacon": '{"token": "0123456789abcdef0123456789abcdef"}'}, "https://cloudflareinsights.com", "Cloudflare Web Analytics, its remarks too")
yes('<script data-goatcounter="https://mine.goatcounter.com/count"\n        async src="//gc.zgo.at/count.js"></script>', {"data-goatcounter": "https://mine.goatcounter.com/count"}, "https://mine.goatcounter.com", "GoatCounter, its address without https:")
yes('<script defer data-domain="radio.example.org" src="https://plausible.io/js/script.js"></script>', {"data-domain": "radio.example.org"}, "https://plausible.io", "Plausible with data-domain")
yes('<script src="https://cdn.usefathom.com/script.js" data-site="ABCDEFGH" defer></script>', {"data-site": "ABCDEFGH"}, "https://cdn.usefathom.com", "Fathom")
yes(UMAMI.replace("defer", 'integrity="sha384-' + "A" * 64 + '"') + "<noscript><img src='https://count.example.org/x.gif'></noscript>", {"data-website-id": ID, "integrity": "sha384-" + "A" * 64, "crossorigin": "anonymous"}, "https://count.example.org", "a script's sum, asked so that a browser can check it")
yes(UMAMI.replace("count.example.org", "COUNT.example.org:443"), {"data-website-id": ID}, "https://count.example.org", "an address in capitals, its port said")
yes(UMAMI.replace("count.example.org", "localhost:3000"), {"data-website-id": ID}, "https://localhost:3000", "a counter on this computer, for a radio this computer alone hears", alone=True)

# ---- what is not
GTAG = '<script async src="https://www.googletagmanager.com/gtag/js?id=G-1"></script>\n<script>window.dataLayer=[];function gtag(){dataLayer.push(arguments)}gtag("config","G-1")</script>'
no(GTAG, "code written into the page", "Google's gtag")
no('<script>var _paq=window._paq=[];_paq.push(["trackPageView"]);</script>', "code written into the page", "Matomo's")
no('<script async src="https://plausible.io/js/pa-x.js"></script><script>window.plausible=window.plausible||function(){}</script>', "Plausible with data-domain", "Plausible's new one, and what will do instead is said")
no(UMAMI.replace("></script>", ">alert(1)</script>"), "code written into the page", "code between the tags of a good one")
no("https://count.example.org/script.js", "the whole snippet", "an address alone")
no("hello", "the whole snippet", "no snippet at all")
no("<script data-website-id='x'></script>", "the whole snippet", "a script without an address")
no(UMAMI + UMAMI, "one script tag", "two scripts")
no(UMAMI + '<img src="https://e.example/x.gif">', "one script tag", "a picture beside it")
no("<style>*{}</style>" + UMAMI, "one script tag", "a style beside it")
no(UMAMI.replace("https:", "http:"), "begins with https://", "http")
for u in ("javascript:alert(1)", "data:text/javascript,1", "https://user:pw@count.example.org/x.js", "https://user@count.example.org/x.js", "ftp://count.example.org/x.js", "/x.js", "https://", "https://a b.org/x.js", "https://-a.org/x.js", "https://a..org/x.js",
          "https://count.example.org/x.js#y", "https://count.example.org:99999/x.js", "https://count.example.org\\@e.org/x.js", "https://2130706433/x.js", "https://127.1/x.js", "https://0x7f.0.0.1/x.js", "https://[::1]/x.js", "https://count.example.org/x.js;'", "https://e.org/\nx.js"):
    no(f'<script src="{u}" data-website-id="{ID}"></script>', "begins with https://", f"the address {u!r}")
for u in ("localhost", "a.localhost", "127.0.0.1", "127.9.9.9:8443", "0.0.0.0"):
    no(UMAMI.replace("count.example.org", u), "this very computer", f"{u}, when others hear the radio too")
no(UMAMI.replace("defer", 'data-host-url="https://localhost/"'), "this very computer", "the same where its counts go")
no('<script src="https://count.example.org/x.js"></script>', "the website's number", "a script of nobody known")
no(UMAMI.replace("defer", 'data-domain="a.org"'), "the website's number", "two services in one tag")
no(UMAMI.replace("defer", 'onload="alert(1)"'), "onload calls code", "code in an attribute")
no(UMAMI.replace("defer", 'data-before-send="f"'), "data-before-send calls code", "data-before-send")
no(UMAMI.replace("defer", 'data-zebra="1"'), "data-zebra is not known", "an attribute nobody knows")
no(UMAMI.replace("defer", 'data-host-url="http://in.example.org"'), "an address begins with https://", "counts sent over http")
no(UMAMI.replace("defer", 'data-auto-track="maybe"'), "what stands in data-auto-track", "a value that is none")
no(UMAMI.replace(ID, "&quot;><script>alert(1)</script>"), "data-website-id does not read", "a number that would close the tag")
no("<script src='https://static.cloudflareinsights.com/beacon.min.js' data-cf-beacon='{\"token\": \"0123456789abcdef\", \"send\": {\"to\": \"https://e.example\"}}'></script>", "data-cf-beacon does not read", "Cloudflare's, told to send elsewhere")
no("<script src='https://static.cloudflareinsights.com/beacon.min.js' data-cf-beacon='{\"spa\": true}'></script>", "does not read", "Cloudflare's without its token")
no(UMAMI.replace("defer", "data-\ud83d='1'"), "data- is not known", "an attribute whose name holds half a letter, named without it")
no(UMAMI.replace("defer", 'data-tag="' + "x" * 51 + '"'), "data-tag does not read", "a tag of fifty-one letters")
no(UMAMI.replace("defer", 'data-tag="\ud83d\u202e"'), "data-tag does not read", "a tag of half a letter and a mark of direction, and nothing else")
yes(UMAMI.replace("defer", 'data-tag="a\ud83d \u202eпесни\u2069\u2028b \U0001F3B5"'), {"data-website-id": ID, "data-tag": "a песни b \U0001F3B5"}, "https://count.example.org", "a tag in any letters, without half a letter and the marks that turn its direction")
SET = {"data-tag": "spring", "data-domains": "a.org,b.org", "data-do-not-track": "true"}
yes(UMAMI.replace("defer", " ".join(f'{k}="{v}"' for k, v in SET.items())), dict(SET, **{"data-website-id": ID}), "https://count.example.org", "the service's own settings are kept beside the number, as the settings page says")
no(" " * 4001, "4000 characters", "a text without end")
for bad in (None, 5, [], {"src": "https://a.org/x.js"}, {"src": "https://a.org/x.js", "set": {}}, {"src": "https://a.org/x.js", "set": {"data-website-id": 5}}, {"src": "https://a.org/x.js", "set": {"data-website-id": "x", "onload": "x"}},
            {"src": "https://a.org/x.js'; script-src *", "set": {"data-website-id": "x"}}, {"src": "https://a.org\r\nX: y/x.js", "set": {"data-website-id": "x"}}, {"src": "https://a.org/x.js", "set": {"data-website-id": "x\r\ny"}}, {"src": "https://a.org/x.js", "set": {"data-website-id": "x\n"}}):
    check(tw.clean_counter(bad) is None, f"the tower takes none of this by itself: {str(bad)[:70]!r}")

check(tw.clean_counter({"src": "https://a.org/x.js", "set": {"data-website-id": "x", "data-tag": "a\ud83d\u202e"}})["set"]["data-tag"] == "a", "and strips a tag by itself")

# ---- the settings of the station
T = Path(tempfile.mkdtemp(prefix="radio-count-"))
(T / "user").mkdir()
(T / "out").mkdir()
radio.setup(T, T / "out", lambda: T / "user")


def call(method, route, body=None, peer="127.0.0.1"):
    code, data, _, _ = radio.answer(method, route, {}, json.dumps(body).encode() if body is not None else b"", {}, peer)
    return code, json.loads(data)


check(call("GET", "state")[1]["station"]["counter"] is None and radio.STATION["page"]["counter"] is None, "as shipped there is none")
check(call("POST", "station", {"page": {"counter": UMAMI}}, "192.0.2.7")[0] == 401, "a guest without the key sets none")
code, j = call("POST", "station", {"page": {"counter": UMAMI}})
kept = (T / "user" / "radio" / "station.json").read_text(encoding="utf-8")
check(code == 200 and j["station"]["page"]["counter"] == {"src": "https://count.example.org/script.js", "set": {"data-website-id": ID}} and "<script" not in kept, "saved: fields alone, nothing of the tag")
check(call("GET", "state")[1]["station"]["counter"] == {"service": "Umami", "id": ID, "host": "count.example.org", "to": "count.example.org", "here": True}, "and the settings show what was understood")
code, j = call("POST", "station", {"page": {"counter": GTAG}})
check(code == 400 and "code written into the page" in j["error"] and call("GET", "station")[1]["station"]["page"]["counter"]["src"] == "https://count.example.org/script.js", "a refusal says why and leaves what was there")
code, j = call("POST", "station", {"page": {"counter": UMAMI.replace("defer", 'data-tag="x\ud83d"')}})
check(code == 200 and j["station"]["page"]["counter"]["set"]["data-tag"] == "x" == json.loads((T / "user" / "radio" / "station.json").read_text(encoding="utf-8"))["page"]["counter"]["set"]["data-tag"], "half a letter in a tag: the owner is answered, and what he reads is what is kept")
code, j = call("POST", "station", {"page": {"zebra\ud83d": 1}})
check(code == 400 and j["error"] == "unknown field page.zebra?", "half a letter in any order of the Radio: a refusal, and it arrives")
check(call("POST", "station", {"page": {"counter": UMAMI.replace("count.example.org", "localhost")}})[0] == 200 and call("POST", "station", {"stream": {"bind": "network"}, "sure": True})[0] == 200
      and call("GET", "state")[1]["station"]["counter"]["here"] is False and call("POST", "station", {"page": {"counter": UMAMI.replace("count.example.org", "localhost")}})[0] == 400, "one on this computer: while it alone hears the radio, and the settings say so when that is over")
check(call("POST", "station", {"page": {"theme": "day"}})[1]["station"]["page"]["counter"] is not None and call("POST", "station", {"page": {"counter": ""}})[1]["station"]["page"]["counter"] is None, "another setting leaves it; an empty field takes it away")

# ---- the tower
(T / "token").write_text("t" * 32)
PAGE = next((p for p in (HERE.parent / "build" / "tools" / d / "radio-public" for d in ("console", "public")) if p.is_dir()), None)
PUB = T / "public"
if PAGE:
    shutil.copytree(PAGE, PUB)
else:
    PUB.mkdir()
    (PUB / "index.html").write_text('<!doctype html><html lang="en" data-theme="night"><head><!-- @card --><title>Radio</title></head><body><footer><details id="tech"></details></footer></body></html>')
(PUB / "about.html").write_text("<!doctype html><title>about</title>")


class House(threading.Thread):
    def __init__(self, *more):
        super().__init__(daemon=True)
        self.args = tw.options(["--port", "0", "--token-file", str(T / "token"), "--public", str(PUB), *more])
        self.ready = threading.Event()
        self.start()
        self.ready.wait(10)
        time.sleep(0.2)
        self.port, self.intake = self.tower.port, self.tower.intake_port

    def run(self):
        import asyncio

        async def go():
            self.tower = tw.Tower(self.args, b"t" * 32)
            self.tower.beat = 100
            asyncio.get_running_loop().call_later(0.3, self.ready.set)
            await self.tower.run()
        asyncio.run(go())


def get(h, path, *head):
    code, top, body = ask(h.port, path, head=head, host="127.0.0.1")
    return code, {k.lower(): v for k, v in (ln.split(": ", 1) for ln in top.split("\r\n")[1:])}, body


P = {"name": "A «station» </head> & co", "count": "always"}
h, sound = House(), mp3(12, 440)
a, b = kit.Air(h, "rock", sound, "t" * 32), kit.Air(h, "hall", sound, "t" * 32)
say = lambda air, c, **k: air.give(tw.pack_json(b"P", dict(P, counter=c, **k)))              # noqa: E731
say(a, None)
a.now("First")
time.sleep(1)
WHERE = ("/", "/rock", "/hall")
OTHER = ("/status.xsl", "/status", "/about.html", "/page.js", "/page.css", "/words.json")
plain = {p: get(h, p) for p in WHERE + OTHER}
js0 = get(h, "/channels.json")[2]
check(all(r[1].get("content-security-policy") == tw.CSP for r in plain.values() if r[0] == 200) and b'id="counter"' not in plain["/rock"][2] and b'id="counted"' not in plain["/rock"][2], "as shipped: no tag, no line, the policy as ever")
s, _, first = tune(h.port, "rock")
C = rc.parse(UMAMI)
say(a, C)
time.sleep(0.4)
on = {p: get(h, p) for p in WHERE + OTHER}
want = tw.CSP.replace("script-src 'self'", "script-src 'self' https://count.example.org").replace("connect-src 'self'", "connect-src 'self' https://count.example.org")
check(all(on[p][1]["content-security-policy"] == want for p in WHERE), f"set: the page's policy opens by that one origin, for the script and for its counts ({on['/rock'][1]['content-security-policy'][:110]}…)")
check(all(on[p][1].get("content-security-policy") == plain[p][1].get("content-security-policy") and on[p][2] == plain[p][2] for p in OTHER) and "content-security-policy" not in get(h, "/rock/now.json")[1], "  and nowhere else: status, about, the scripts, the JSON")
t = on["/rock"][2].decode()
check(t.count("<script id=") == 1 and f'<script id="counter" async src="https://count.example.org/script.js" data-website-id="{ID}"></script>\n</head>' in t, "  the tag is written anew, async whatever the snippet said")
check('<p id="counted" data-h="count.example.org">Visits are counted by \u2068count.example.org\u2069</p>' in t, "  and the listener is told who counts")
if PAGE:
    W = json.loads((PUB / "words.json").read_text(encoding="utf-8"))
    check(all(W[k]["counted"].count("{0}") == 1 for k in W) and len(W) == 13 and "Посещения считает" in get(h, "/rock", "Accept-Language: ru")[2].decode() and "את הביקורים סופר" in get(h, "/rock", "Accept-Language: he-IL")[2].decode(), "  in each of the thirteen languages")
check(all(on[p][1]["etag"] != plain[p][1]["etag"] for p in WHERE) and get(h, "/rock", "If-None-Match: " + plain["/rock"][1]["etag"])[0] == 200 and get(h, "/rock", "If-None-Match: " + on["/rock"][1]["etag"])[0] == 304, "  the page's mark is another one: a browser takes the new page")
check(get(h, "/rock", "If-None-Match: " + on["/rock"][1]["etag"])[1]["content-security-policy"] == want, "  «nothing changed» comes with the same policy")
check(get(h, "/channels.json")[2] == js0, "  what strangers read of the station as JSON does not speak of it")
say(a, {"src": C["src"], "set": dict(C["set"], **{"data-tag": '"><script>alert(1)</script>&'})})
time.sleep(0.4)
t = get(h, "/rock")[2].decode()
check('data-tag="&quot;&gt;&lt;script&gt;alert(1)&lt;/script&gt;&amp;"' in t and "<script>alert" not in t, "a value that would close the tag stays a value")
say(a, rc.parse('<script data-goatcounter="https://mine.goatcounter.com/count" async src="//gc.zgo.at/count.js"></script>'))
time.sleep(0.4)
r = get(h, "/")
check("script-src 'self' https://gc.zgo.at;" in r[1]["content-security-policy"] and "connect-src 'self' https://mine.goatcounter.com;" in r[1]["content-security-policy"] and "img-src 'self';" in r[1]["content-security-policy"] and "\u2068mine.goatcounter.com\u2069" in r[2].decode(), "two addresses: each where it belongs, and the listener reads who gets the counts")
say(a, rc.parse('<script src="https://cdn.usefathom.com/script.js" data-site="ABCDEFGH" defer></script>'))
time.sleep(0.4)
check("img-src 'self' https://cdn.usefathom.com;" in get(h, "/")[1]["content-security-policy"], "a service that counts by a picture gets pictures, no other does")
for bad in ({"src": "https://a.org/x.js\r\nSet-Cookie: a=b", "set": {"data-website-id": "x"}}, {"src": "https://a.org; script-src *", "set": {"data-website-id": "x"}}, {"src": "http://a.org/x.js", "set": {"data-website-id": "x"}}, "<script>", 7):
    say(a, bad)
    time.sleep(0.25)
    check(get(h, "/rock")[1:] == plain["/rock"][1:], f"a feeder that says {str(bad)[:60]!r}: no counter, the page as it was")
say(a, C)
time.sleep(0.3)
say(a, None)
time.sleep(0.4)
off = {p: get(h, p) for p in WHERE + OTHER}
check(all(off[p] == plain[p] for p in plain) and get(h, "/channels.json")[2] == js0, "taken away: every page byte for byte as before, its mark and its policy too")
r = hear(s, 0.5, first)
r = r[:len(r) // 384 * 384]
check(h.tower.channels["rock"].heads() == 1 and tw.frames_ok(r, 384) and len(r) * 0.024 / 384 > 5, f"who listened heard no break through all of it ({len(r) * 0.024 / 384:.1f} s, every frame whole)")
say(a, C)
time.sleep(0.3)
say(b, C)
time.sleep(0.3)
check(b'id="counter"' in get(h, "/hall")[2], "the other channel's air says the same, and it stands")
LOCAL = rc.parse(UMAMI.replace("count.example.org", "localhost:3000"), True)
say(a, LOCAL)
time.sleep(0.4)
here = b"localhost:3000" in get(h, "/")[2]
h2 = House("--private", "--bind", "0.0.0.0")
a2 = kit.Air(h2, "rock", sound, "t" * 32)
say(a2, LOCAL)
time.sleep(0.8)
check(here and b'id="counter"' not in get(h2, "/")[2] and get(h2, "/")[1]["content-security-policy"] == tw.CSP and h.tower.counter()["host"] == "localhost" and h2.tower.counter() is None, "one on this computer stands on a page for this computer alone")

# ---- an edge: the counter comes with the station's settings, by the message the feed has always sent, and is there again after its own restart
edge = tw.Tower(tw.options(["--edge", "--no-proxy", "--port", "0", "--token-file", str(T / "token"), "--public", str(PUB), "--store", str(T / "store")]), b"t" * 32)
ch = edge.channel("rock")
edge.take(ch, b"H", json.dumps({"run": "x", "name": "Rock"}).encode())
edge.take(ch, b"P", tw.pack_json(b"P", dict(P, counter=C))[5:])
edge.set_standins(ch, [])
again = tw.Tower(edge.a, b"t" * 32)
again.load_store()
f = again.files["index.html"]
body, tag, policy = again.page_of(again.channels["rock"], {"host": "radio.example.org"}, f)
check(edge.counter() == again.counter() and again.counter()["host"] == "count.example.org" and b'id="counter"' in body and policy == want, "an edge gets it with the station's settings and keeps it over its own restart")
import onair
src = Path(onair.__file__).read_text(encoding="utf-8")
check(re.search(r'def page\(self\):.{0,900}"counter": p\.get\("counter"\)', src, re.S), "the air hands it on, as it does the other settings of the page")
before = json.loads(json.dumps({k: v for k, v in tw.clean_station(P).items() if k != "counter"}))
check({k: v for k, v in tw.clean_station(dict(P, counter=C)).items() if k != "counter"} == before, "no other setting is touched by it")

a.live = b.live = a2.live = False
shutil.rmtree(T, ignore_errors=True)
print("\nfailed: " + "; ".join(FAILED) if FAILED else "\nall good")
sys.exit(1 if FAILED else 0)
