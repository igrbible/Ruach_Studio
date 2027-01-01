"""HERESY 3570 (the audit of 28.12.2026, A-116: four texts of the Engine stood in English in every language; A-10: a grey button's reason): what the lab
and the page's one list of reasons say is in every one of the twelve catalogs, word for word. A pattern of the catalog («{0} changed») is not enough: it
takes such a line for its own and gives half of it in English («изменено: Nothing is»). Offline, nothing is started.
    .venv/bin/python lab/test_words_in_catalogs_3570.py"""
import ast
import hashlib
import json
import re
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent
KIT = LAB.parent
sys.path.insert(0, str(LAB))
import weights  # noqa: E402

CONSOLE = KIT / "build" / "tools" / "console"
LANGS = "ru uk be de es fr it pt el he ja zh".split()
NAMES = re.compile(r"^(YuE2-RS-FTW-4\.6B( bf16)?|Qwen-Image 2\.1|Qwen-Image 2512 Q[46]|\S+( \S+){0,2} v\S+ by \S+|MiniMax H3 Community License)$")   # names stay as they are
bad, good = [], []


def check(what, ok, got=""):
    print(("  ok    " if ok else "  FAIL  ") + what + ("" if ok else "  (" + str(got)[:1500] + ")"))
    (good if ok else bad).append(what)


def key(s):
    return json.dumps(s, ensure_ascii=False) + ":"


def places(s):
    """the same line with its first number, or its first name, as the catalog's place: «{#0} GB of VRAM when it listens», «{0} is not on this machine: …»"""
    return [re.sub(r"\d+(?:\.\d+)?", "{#0}", s, count=1), re.sub(r"^\S+ (?=is not on this machine)", "{0} ", s)]


def missing(said, first=False):
    """the lines a catalog lacks, with the languages that lack them; first: the page may show the line with a capital (heresy-weights.js cap)"""
    out = []
    for s in sorted(said):
        no = [lang for lang in LANGS if not any(key(x) in CAT[lang] for x in [s] + places(s)) and not (first and key(s[:1].upper() + s[1:]) in CAT[lang])]
        if no:
            out.append(("everywhere" if len(no) == len(LANGS) else ",".join(no)) + ": " + s[:150])
    return out


CAT = {lang: (CONSOLE / f"heresy-i18n-{lang}.js").read_text(encoding="utf-8") for lang in LANGS}

# ---- Engine → Models: what the listing and its tables say
said = set()


def walk(x, k=""):
    if isinstance(x, dict):
        for kk, v in x.items():
            walk(v, kk)
    elif isinstance(x, (list, tuple)):
        for v in x:
            walk(v, k)
    elif isinstance(x, str) and k in ("what", "label", "vlabel", "note") and re.search("[a-z]{2}", x) and not NAMES.match(x):
        said.add(x)


walk(weights.listing(KIT))
for name, value in list(vars(weights).items()):
    if name.isupper():
        walk(value)
check(f"Engine → Models: {len(said)} lines of the lab's listing are in all twelve catalogs", len(said) > 60 and not missing(said, True), " | ".join(missing(said, True)))

# ---- Engine → Hardware, the cards that could not be asked, the bar under Generate
app = (CONSOLE / "app.js").read_text(encoding="utf-8")
hard = ["none: runs on the CPU", "not reported", "The server is not answering; runs cannot start."]
check("Engine → Hardware without a card, and a server that is silent: the page still says these words", all('"' + h + '"' in app for h in hard))
check("  and they are in all twelve", not missing(hard), missing(hard))
check("nvidia-smi that does not answer (lab/training.py): said in every language",
      'f"nvidia-smi did not answer: {' in (LAB / "training.py").read_text(encoding="utf-8") and not missing(["nvidia-smi did not answer: {0}"]), missing(["nvidia-smi did not answer: {0}"]))

# ---- why a thing is grey (heresy-why.js), and the question before unwritten words go (heresy-esc.js)
why = [ln for ln in (CONSOLE / "heresy-why.js").read_text(encoding="utf-8").split("\n") if not ln.strip().startswith("//")]
reasons = {json.loads('"' + m + '"') for m in re.findall(r'"((?:[^"\\\n]|\\.)*)"', "\n".join(why)) if " " in m and re.match(r"[A-Z0-9]", m)}
check(f"why a button or an item of a menu is grey: {len(reasons)} lines, all in all twelve", len(reasons) > 150 and not missing(reasons), " | ".join(missing(reasons)))
own = set()
for f in CONSOLE.glob("*.js"):
    if "i18n" not in f.name and f.name not in ("heresy-why.js", "heresy-radio.js"):
        t = f.read_text(encoding="utf-8")
        items = "\n".join(ln for ln in t.split("\n") if "label:" in ln)
        own |= set(re.findall(r'\bwhy: "([^"\\]+)"', items)) | set(re.findall(r'data-grey="([^"\'\\]+)"', t)) | set(re.findall(r'dataset\.grey = "([^"\\]+)"', t))
        own |= {a for a in re.findall(r'\bwhy: [\w.!()]+ \? "([^"\\]+)"', items)}
check(f"the reasons written beside their buttons: {len(own)}", len(own) > 3 and not missing(own), " | ".join(missing(own)))
ask = re.search(r'confirm\("((?:[^"\\]|\\.)*)", \{ ok: "([^"]+)", cancel: "([^"]+)"', (CONSOLE / "heresy-esc.js").read_text(encoding="utf-8"))
check("the question before unwritten words go, and its two answers", bool(ask) and not missing([json.loads('"' + x + '"') for x in ask.groups()]), ask and missing([json.loads('"' + x + '"') for x in ask.groups()]))

# ---- every message the lab raises, answers with as an error, or says of a run (the reader of 2.2.4: eight of 34 new ones came out in English, or half in it)
def texts(n):
    """what an expression may say, its parts as places: [«the split failed: {}»]"""
    if isinstance(n, ast.Constant):
        return [n.value] if isinstance(n.value, str) else ["{}"]
    if isinstance(n, ast.JoinedStr):
        return ["".join(v.value if isinstance(v, ast.Constant) else "{}" for v in n.values)]
    if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Add):
        return [a + b for a in texts(n.left) for b in texts(n.right)]
    if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Mod):
        return [re.sub(r"%[-+.\d]*[a-z]", "{}", a) for a in texts(n.left)]
    if isinstance(n, ast.IfExp):
        return texts(n.body) + texts(n.orelse)
    if isinstance(n, ast.BoolOp):
        return [x for v in n.values for x in texts(v)]
    return ["{}"]


def raised():
    """{message: the files it stands in}"""
    out = {}
    for f in sorted([*LAB.glob("*.py"), *(LAB / "trainer").glob("*.py")]):
        if f.name.startswith("test_"):
            continue
        for n in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            got = []
            if isinstance(n, ast.Raise) and isinstance(n.exc, ast.Call):
                got = n.exc.args
            elif isinstance(n, ast.Dict):
                got = [v for k, v in zip(n.keys, n.values) if isinstance(k, ast.Constant) and k.value in ("error", "message", "why", "note", "warning", "detail", "hint", "said")]
            elif isinstance(n, ast.Call) and re.search(r"(^|[._])(err|error|refuse|refusal|fail|bad|say|stop)$", ast.unparse(n.func)):
                got = n.args
            for s in {" ".join(x.split()) for a in got for x in texts(a)}:
                if len(re.findall(r"[A-Za-z]{2,}", s.replace("{}", " "))) >= 2 and not re.search("[а-яё]", s, re.I):
                    out.setdefault(s, set()).add(f.name)
    return out


def keys_of(cat):
    return {" ".join(json.loads('"' + k + '"').split()) for k in re.findall(r'(?m)(?:^|[{,]) ?"((?:[^"\\\n]|\\.)+)": ?["{]', cat)}


KEYS = {lang: keys_of(CAT[lang]) for lang in LANGS}
PLAIN, LOOSE = {}, []                                                  # a key by its text with bare places; the keys that have places: (their longest piece, length, pattern, key)
for k in set().union(*KEYS.values()):
    PLAIN.setdefault(re.sub(r"\{#?\d\}", "{}", k), []).append(k)
    bits = re.split(r"\{#?\d\}", k)
    if len(bits) > 1 and len("".join(bits)) > 13:
        LOOSE.append((max(bits, key=len), len("".join(bits)), re.compile(".+?".join(map(re.escape, bits))), k))


def lacking(s):
    """the languages that lack a message: said word for word by a key, or by one with other places that holds most of its words («{} made no sound: {}»)"""
    size = len(s.replace("{}", ""))
    keys = PLAIN.get(s, []) + PLAIN.get(s.replace("1 GB to spare", "{} GB to spare"), []) + [k for lit, n, r, k in LOOSE if n >= 0.7 * size and lit in s and r.fullmatch(s)]
    return [lang for lang in LANGS if not any(k in KEYS[lang] for k in keys)]


# Many older messages are English in every language still; the page says those whole, not half and half (tests/test-i18n-patterns.js). They are known by
# their hashes in test_words_english_3570.txt, and the list only grows shorter: a new or a changed message goes into the twelve catalogs
OLD = LAB / "test_words_english_3570.txt"
messages = raised()
lacks = {s: lacking(s) for s in messages}
lacks = {s: no for s, no in lacks.items() if no}
if "--write" in sys.argv:
    OLD.write_text("# HERESY 3570: messages of the lab that no catalog has yet, by the SHA-256 of their text; lab/test_words_in_catalogs_3570.py\n"
                   + "\n".join(sorted(hashlib.sha256(s.encode()).hexdigest()[:8] for s in lacks)) + "\n", encoding="utf-8")
older = set(OLD.read_text(encoding="utf-8").split("\n"))
new = [f"{','.join(sorted(messages[s]))}: {s} [{'everywhere' if len(no) == len(LANGS) else ' '.join(no)}]" for s, no in sorted(lacks.items()) if hashlib.sha256(s.encode()).hexdigest()[:8] not in older]
check(f"what the lab refuses with and says: {len(messages)} messages, {len(messages) - len(lacks)} in all twelve, {len(lacks)} older ones not yet, none that is new", len(messages) > 1500 and not new, " | ".join(new[:40]))
check("uk and be: no word of the root роб/раб in what 3570 brought; el none of δουλ",
      not re.search("роб|раб", "".join(CAT[x].split("// HERESY 3570", 1)[1].split("// HERESY", 1)[0] for x in ("uk", "be")), re.I) and "δουλ" not in CAT["el"].split("// HERESY 3570", 1)[1].split("// HERESY", 1)[0])

print(f"\n{len(good)} ok, {len(bad)} failed")
sys.exit(1 if bad else 0)
