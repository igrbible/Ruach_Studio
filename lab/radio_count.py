"""HERESY 3583 · the visits' counter of the station's public page (Viktor 30.12.2026: «Для страницы Радио проработай вставку кода трекинга, в настройках вещания. Я
хочу наш Umami подключить»). The owner pastes the snippet as his service gives it; here it is read with html.parser and only fields come out: the script's https
address and the few attributes the service's own script knows (radio_tower.COUNTER_SET). Nothing pasted goes into the page as it is: the tower writes the tag anew.

The page runs no code written into it, and stays so: a snippet with code between its tags (Google's gtag, Matomo's, Plausible's new one) is refused in plain words.

    parse(snippet, alone) → {"src", "set"}, or ValueError in words      look(counter, alone) → what the settings show of it, or None"""
from html.parser import HTMLParser

import radio_tower as tw

MOST = 4000
KNOWN = "Umami, GoatCounter, Fathom, Cloudflare Web Analytics, or Plausible with data-domain in its tag"
QUIET = {"src", "defer", "async", "type", "charset", "language", "id", "class", "title", "referrerpolicy", "fetchpriority"}      # said in a snippet and of no weight here


class Snippet(HTMLParser):
    def __init__(self):
        super().__init__()
        self.scripts, self.others, self.aside, self.inside, self.code = [], 0, 0, False, False

    def handle_starttag(self, tag, attrs):
        if tag == "noscript":                              # a picture for a browser without scripts: not taken, and no harm in it
            self.aside += 1
        elif self.aside:
            return
        elif tag == "script":
            first = {}
            for k, v in attrs:                             # said twice: the first counts, as in a browser
                first.setdefault(k, v or "")
            self.scripts.append(first)
            self.inside = True
        else:
            self.others += 1

    def handle_endtag(self, tag):
        if tag == "noscript":
            self.aside = max(0, self.aside - 1)
        if tag == "script":
            self.inside = False

    def handle_data(self, data):
        if data.strip() and not self.aside:
            if self.inside:
                self.code = True
            else:
                self.others += 1


def parse(snippet, alone=False):
    if not isinstance(snippet, str) or len(snippet) > MOST:
        raise ValueError(f"a snippet is {MOST} characters at most")
    p = Snippet()
    p.feed(snippet)
    p.close()
    if p.code or any("googletagmanager.com" in s.get("src", "").lower() for s in p.scripts):
        raise ValueError("this snippet has code written into the page (so have Google's and Matomo's), and the listeners' page runs none, so that nobody can slip any in. These will do: " + KNOWN)
    if not p.scripts or not p.scripts[0].get("src"):
        raise ValueError("the whole snippet is wanted, as the service gives it: one script tag with an address (src) in it")
    if len(p.scripts) > 1 or p.others:
        raise ValueError("one script tag is wanted and nothing beside it")
    a = p.scripts[0]
    src = a["src"].strip()
    src, _, host = tw.https_site("https:" + src if src.startswith("//") else src)
    if not src:
        raise ValueError("the script's address begins with https:// and holds no name or password")
    whose = [s for k, s in tw.COUNTERS.items() if k in a]
    if len(whose) != 1:
        raise ValueError("the website's number is not in this snippet, or the service is not known here. These will do: " + KNOWN)
    got = {}
    for k, v in a.items():
        if k in QUIET:
            continue
        name = tw.text(k, 60)                              # as it is said in a refusal
        if k.startswith("on") or k == "data-before-send":
            raise ValueError(f"{name} calls code written into the page, and the listeners' page runs none: take it out of the snippet")
        if k not in tw.COUNTER_SET[whose[0]] and k not in tw.COUNTER_ANY:
            raise ValueError(f"{name} is not known here: take it out of the snippet")
        if k == "crossorigin" and not v:
            v = "anonymous"
        got[k] = tw.counter_value(whose[0], k, v.strip())
        if got[k] is None:
            raise ValueError(f"what stands in {k} does not read" + (": an address begins with https://" if v.strip().lower().startswith("http:") else ""))
    if "integrity" in got:
        got.setdefault("crossorigin", "anonymous")         # a browser checks the sum of another site's script only so
    c = tw.clean_counter({"src": src, "set": got})
    if c is None:
        raise ValueError("this snippet does not read: copy it once more from the service")
    k = tw.counter_of(c)
    if not alone and (tw.this_computer(host) or tw.this_computer(k["to_host"])):
        raise ValueError("a counter on this very computer counts only while this computer alone hears the radio")
    return c


def look(c, alone=False):
    c = tw.clean_counter(c)
    k = c and tw.counter_of(c)
    return {"service": k["service"], "id": k["id"], "host": k["host"], "to": k["to_host"], "here": alone or not (tw.this_computer(k["host"]) or tw.this_computer(k["to_host"]))} if k else None
