"""HERESY 3566 · the host of a channel of the Radio (heresy: radio/DESIGN.md §7): what he says between two songs, who writes it, whose voice reads it.

Everything is made AHEAD, in the lab, out of the air's way. The air (onair.py) only plays a FLAC that lies ready in channels/ID/voice/, at the joint it was
made for; whatever is late, dead, busy or out of place is left out, and the music goes on as if there were no host.

    the line (radio.py turn) → which joints are his (due) → words (the Studio's writer, else the deck by hand) → checks in code → the Narrator, whom
    Whisper hears → voice/ID.flac → into the line again (weave), after that very song and before that very one

What is kept: channels/ID/dj.json, the last two hundred things he said or was to say, each with its words, its two songs, its hour and what became of it; and apart
from them, for good, what the owner struck ("never").
Files alone, so a lab that restarts goes on where it stood.

A link's life: "joint" (a place, no words yet) → "text" → "voiced" (it stands in the line) → "aired" | "dropped" (why) | "struck" (by the owner).
A link also holds the settings it was made with: another name, tongue or voice, a topic no longer ticked, a title given anew, a word taken back, and it is made again.
The hour is of the machine's own clock; a clock that jumps leaves the links of another hour unsaid (their «from» and «until»)."""
import collections
import hashlib
import json
import random
import re
import secrets
import shutil
import threading
import time
from pathlib import Path

import radio_dj_deck as deck
import radio_dj_words as lex
import radio_prep as rp
import radio_rota as rr
import radio_tower as tw

LANGS = tuple(deck.DECK)
OFTEN = {"rarely": 3000, "shipped": 1320, "often": 660}          # the least between two links: about one, two or three, five an hour
ABOUT = ("heard", "next", "hour", "station", "words", "greet")     # what he may talk about: the owner's ticks
DEFAULTS = {"on": False, "name": "", "voice": "", "lang": "", "character": "", "often": "shipped", "about": list(ABOUT), "writer": "own", "card": "auto", "own_voice": False,
            "also": "", "also_voice": "", "also_name": ""}                 # HERESY 3581: a second language, by turns with the first, with a voice and a name of its own
NAMES = {"en": "Robin", "ru": "Саша", "uk": "Саша", "be": "Саша", "el": "Άλεξ", "es": "Alex", "it": "Andrea", "fr": "Camille", "pt": "Alex", "de": "Kim", "ja": "ひかり", "zh": "小安", "he": "נועם"}
WRITE_S, VOICE_S = 100 * 60, 60 * 60                                # so far ahead the words are thought of, and read
LEAD_S = 300                                                      # nearer than this nothing new is begun
BATCH_S = 35 * 60                                                 # the voice is asked when a link is this near, or three wait: one loading of the model for several
WRITER_LATE_S = 25 * 60                                           # nearer than this the writer is no longer waited for: the deck
KEPT = 200
AI_S = 3600                                                       # how the songs are made is said once an hour
HOUR_W = 150                                                      # a link that names the hour is said within so many seconds of it, or not at all
STALE_S = 6 * 3600
EAR_WRITER_S = 90                                                 # Hear him: so long the owner waits for the writer
OVER_PAUSE = 1.8                                                  # onair.py: words over a beginning want so much more of it than they are long
TAG = re.compile(r"\[[^\[\]\n]{1,60}\]")
MARKS = {"[pause]", "[sighs]", "[laughs]"}                         # the Narrator's marks a writer may use, one a link
VOICE_ID = re.compile(r"[a-z0-9][a-z0-9-]{1,60}")
SAY = {
    "no_narrator": "The Narrator is not set up in this Studio: Engine → Models and LoRAs brings the voice",
    "no_voice": "This voice is not in the Studio",
    "consent": "This is the voice of a person or one made here: say that you may use it on the air",
    "private": "A private name stands here: it never goes on the air",
    "no_ear": "Whisper is not here, and it must hear every word before the air: Engine → Models and LoRAs brings it",
    "no_card": "This computer has neither a graphics card for the Narrator nor the memory to read without one, so the host cannot speak",
    "gone_card": "The card chosen for him cannot be used here: choose another one, or «Whichever is free»",
    "slow": "There is no graphics card for the Narrator here: he reads on the processor, slowly, long before the air",
    "busy": "The cards are busy: the host is silent for now, the music goes on",
    "work": "The Studio does your own work: the host waits",
    "clock": "The clock of this part of the day has no place for the host",
}


class Busy(Exception):
    """not now: the owner's work goes before"""


class Dead(Exception):
    """not here, or it broke; the words say why"""


# ------------------------------------------------------------------ words
def fold(s):
    return [w for w in re.split(r"[\W_]+", str(s or "").lower().replace("ё", "е")) if w]


CJK = re.compile(r"[\u3040-\u30ff\u4e00-\u9fff]")
SCRIPT = {"ru": r"[а-яё]", "uk": r"[а-щьюяіїєґ]", "be": r"[а-яёіў]", "el": r"[α-ωά-ώ]", "he": r"[א-ת]", "ja": r"[\u3040-\u30ff\u4e00-\u9fff]", "zh": r"[\u4e00-\u9fff]"}
LITTLE = {"en": "the and you of to in is my i a it for on with me your we", "es": "el la los que y de en no se con por mi tu un una es", "it": "il la che di e non un una per con mi ti sono nel io gli", "fr": "le la les et de un une dans je tu est pas mon ton que des",
          "pt": "o a os que e de não um uma com por meu teu eu é no na", "de": "der die das und ich du ist nicht ein eine mit mein dein wir zu im"}


def tongue(text):
    """the language some words are written in: by their letters; the languages of Latin letters by their little words, "" when nobody can say"""
    import reader_stress
    k = reader_stress.detect(text)
    if CJK.search(text or ""):
        return "ja" if re.search(r"[\u3040-\u30ff]", text) else "zh"
    if k != "en":
        return k
    w = collections.Counter(re.findall(r"[^\W\d_]+", str(text or "").lower()))
    best = sorted(((sum(w[x] for x in s.split()), a) for a, s in LITTLE.items()), reverse=True)
    return best[0][1] if best[0][0] > 0 and best[0][0] > best[1][0] else ""


GENRE = {"gospel", "rock", "metal", "techno", "jazz", "blues", "pop", "folk", "hip", "hop", "rap", "ambient", "house", "trance", "soul", "funk", "reggae", "country", "classical", "opera", "bossa", "nova", "industrial", "instrumental", "ballad", "drum",
         "bass", "dnb", "synthwave", "synth", "wave", "lofi", "lo", "fi", "indie", "punk", "disco", "edm", "electro", "electronic", "berlin", "acoustic", "piano", "guitar", "live", "alt", "alternative", "hard", "soft", "dark", "new", "old", "school",
         "госпел", "рок", "метал", "метап", "техно", "джаз", "блюз", "поп", "фолк", "хип", "хоп", "рэп", "эмбиент", "хаус", "транс", "соул", "фанк", "регги", "рэгги", "кантри", "классика", "опера", "босса", "нова", "индастриал", "инструментал", "баллада",
         "black", "death", "doom", "heavy", "deep", "chill", "drill", "trap", "phonk", "bluegrass", "celtic", "progressive", "prog", "grunge", "gothic", "блэк", "дэт", "трэп", "дрилл", "драм", "басс", "синтвейв", "синт", "оперный", "оперная", "хор", "хард", "лоу", "фай", "гімн", "балада", "народна", "класіка", "класика", "инди", "панк", "диско", "электро", "акустика", "пианино", "гитара", "рояль", "лайв", "тяжелый", "мягкий", "народная", "песня", "демо", "тест", "demo", "test", "song", "track", "mix", "remix", "вальс", "waltz", "марш", "march"}
TRIAL = {"probe", "test", "take", "demo", "draft", "version", "mix", "blind", "sample", "проба", "тест", "демо", "дубль", "черновик", "версия", "вариант", "версія", "спроба", "δοκιμή", "δοκιμη", "prueba", "toma", "prova", "essai", "prise", "teste", "versuch", "probelauf"}
WORKSHOP_CJK = sorted((x for x in lex.WORKSHOP if CJK.search(x)), key=len, reverse=True)


def speakable(title):
    """a title a person could say on the air: letters, no workshop's marks, more than the name of a style («Госпел», «Berlin Techno») or of a trial («Проба 12», "Untitled", "New Song
    (final mix 2)"), and no name of a model or a service"""
    raw = str(title or "").strip()
    if re.search(r"[·/\\_|#@<>{}\[\]=+*~^№]|\d{3,}|\bv\d|\bno?\.? ?\d", raw, re.I):
        return False
    t = bare(raw)
    if not 2 <= len(t) <= 60 or not re.search(r"[^\W\d_]", t):
        return False
    if CJK.search(t):                                    # words are not parted there: what is left of the title without the workshop's
        for x in WORKSHOP_CJK:
            t = t.replace(x, "")
        return len(CJK.findall(t)) > 0
    w = fold(t)
    if not w or any(x in lex.SERVICE for x in w) or (w[0] in TRIAL and any(x.isdigit() for x in w)):
        return False
    return not all(x in GENRE or x in lex.WORKSHOP or x.isdigit() or len(x) == 1 for x in w)


def bare(title):
    """a title without what stands in it for the eye: its own quotes, what is in brackets"""
    return re.sub(r"\s+", " ", re.sub(r"\([^)]*\)|[«»“”„\"「」《》]", " ", str(title or ""))).strip(" .,;:!?-–—") or str(title or "").strip()


def a_line(lyrics, lang, private=None):
    """one line of the song that stands by itself, in the host's language: the chorus's first of all; "" when there is none"""
    out, chorus = [], False
    for ln in str(lyrics or "").splitlines():
        s = ln.strip()
        m = re.match(r"^\[([^\]]*)\]\s*(.*)$", s)
        if m:
            chorus, s = bool(re.search(r"chorus|hook|refrain|припев|приспів", m.group(1), re.I)), m.group(2).strip()
        s = re.sub(r"\([^)]*\)|\[[^\]]*\]", "", s).strip(" ,;:-–—")
        n = len(CJK.findall(s)) if CJK.search(s) else len(fold(s)) * 2
        if s and 7 <= n <= 24 and len(s) <= 90 and tongue(s) == lang and not (private and private.search(s)) and not re.search(r"[«»“”\"\d]", s):
            out.append((not chorus, s if re.search(r"[.!?…。！？]$", s) else s + ("。" if CJK.search(s) else ".")))
    return min(out, key=lambda x: x[0])[1] if out else ""


def part_of(at):
    h = time.localtime(at).tm_hour
    return "night" if h < 5 or h >= 23 else "morning" if h < 11 else "day" if h < 17 else "evening"


def loose(at, lang):
    """«a little past nine», when it is"""
    t = time.localtime(at)
    return deck.LOOSE[lang][(t.tm_hour - 1) % 12] if 4 <= t.tm_min <= 14 else ""


# what no writer may bring in: weather, news, those who pay, people, how a song was made. Stems, by language
BAN = {
    "en": r"weather|forecast|rain|snow|sunny|degrees|news|headline|sponsor|advert|artist|singer|band|album|chart|composer|produced|recorded|guitarist|drummer|released|billboard|listeners? (?:wrote|called)|phone us|call us",
    "ru": r"погод|прогноз|дожд|снегопад|градус|новост|спонсор|реклам|исполнител|певец|певиц|групп[аыу]\b|альбом|чарт|хит-парад|композитор|продюсер|записан|гитарист|барабанщик|вышл[аои] в|позвони|нам пишет|нам написал",
    "uk": r"погод[аиу]\b|прогноз|дощ|снігопад|градус|новин|спонсор|реклам|виконав|співак|співачк|гурт|альбом|чарт|композитор|продюсер|записан|гітарист|барабанщик|зателефонуй|нам пише",
    "be": r"надвор|прагноз|дождж|снегапад|градус|навін|спонсар|рэклам|выканаў|спявак|спявачк|гурт|альбом|чарт|кампазітар|прадзюсар|запісан|гітарыст|патэлефан",
    "el": r"καιρ[όο]ς|πρόγνωσ|βροχή|χιόνι|βαθμ[οί]|ειδήσ|χορηγ|διαφήμισ|καλλιτέχν|τραγουδιστ|συγκρότημα|άλμπουμ|συνθέτ|παραγωγ|ηχογραφ|κιθαρίστ",
    "es": r"el clima|pronóstico|lluvia|nieve|grados|noticia|patrocin|anuncio|artista|cantante|banda|álbum|compositor|productor|grabad|guitarrista|llámenos",
    "it": r"meteo|previsioni|pioggia|neve|gradi|notizi|sponsor|pubblicit|artista|cantante|band\b|album|classifica|compositore|produttore|registrat|chitarrista|chiamateci",
    "fr": r"météo|prévision|pluie|neige|degrés|actualité|infos\b|sponsor|publicité|artiste|chanteu|groupe|album|compositeur|producteur|enregistré|guitariste|appelez-nous",
    "pt": r"previsão|o clima|chuva|neve|graus|notícia|patrocin|anúncio|artista|cantor|banda|álbum|compositor|produtor|gravad|guitarrista|liguem",
    "de": r"wetter|regen|schnee|grad\b|nachricht|sponsor|werbung|künstler\b|künstlerin|sänger|band\b|album|charts|komponist|produzent|aufgenommen|gitarrist|rufen sie an",
    "ja": r"天気|予報|雨|雪|気温|ニュース|スポンサー|提供は|広告|アーティスト|歌手|バンド|アルバム|チャート|作曲家|プロデュ|録音|ギタリスト|お電話",
    "zh": r"天气|预报|下雨|下雪|气温|新闻|赞助|广告|歌手|艺人|乐队|专辑|排行榜|作曲家|制作人|录制|吉他手|来电",
    "he": r"מזג|תחזית|גשם|שלג|מעלות|חדשות|חסות|פרסומת|זמר|להקה|אלבום|מצעד|מלחין|מפיק|הוקלט|גיטריסט|התקשרו"}
ROOT = {"ru": r"\w*раб(?:от|оч|ск|ств|ов|ы\b|а\b|у\b)\w*|зараб\w*|\w*раба\w*", "uk": r"\w*(?:роб|раб)\w*", "be": r"\w*(?:роб|раб)\w*", "el": r"\w*δουλ\w*"}
# the first person of the past and short adjectives tell a man from a woman in these tongues: said otherwise
GENDER = {"ru": r"\bя\b(?:\s+\w+){0,3}?\s+\w{2,}(?:л|ла|лся|лась)\b|\bя\b(?:\s+\w+){0,2}?\s+(?:рад|рада|готов|готова|уверен|уверена|счастлив|счастлива|сам|сама|один|одна)\b|\bрада?\s+(?:вас|вам|что|снова|приветствовать|быть)\b",
          "uk": r"\bя\b(?:\s+\w+){0,3}?\s+\w{2,}(?:в|ла|вся|лася)\b|\bя\b(?:\s+\w+){0,2}?\s+(?:радий|рада|готовий|готова|певен|певна|щасливий|щаслива|сам|сама)\b|\b(?:радий|рада)\s+(?:вас|вам|що|знову|вітати|бути)\b",
          "be": r"\bя\b(?:\s+\w+){0,3}?\s+\w{2,}(?:ў|ла|ўся|лася)\b|\bя\b(?:\s+\w+){0,2}?\s+(?:рады|рада|гатовы|гатовая|сам|сама)\b"}
# a writer that tells of a radio programme instead of speaking in it
SCENE = {"en": r"\b(?:tracks?|transitions?|broadcasts?|airwaves|speakers|playlist|the host|stay tuned|coming up|lingers?|lingering|echoes|takes over)\b", "ru": r"\b(?:трек\w*|переход\w*|трансляци\w*|плейлист\w*|ведущ(?:ий|ая)|оставайтесь на волне|не переключайтесь)\b",
         "uk": r"\b(?:трек\w*|перехід\w*|трансляці\w*|плейлист\w*|ведуч(?:ий|а)|не перемикайтеся|лунає в голові)\b", "be": r"\b(?:трэк\w*|трансляцы\w*|плэйліст\w*)\b", "es": r"\b(?:pista|transición|emisión|playlist)\b", "it": r"\b(?:traccia|transizione|trasmissione|playlist)\b",
         "fr": r"\b(?:piste|transition|diffusion|playlist)\b", "pt": r"\b(?:faixa|transição|transmissão|playlist)\b", "de": r"\b(?:track|übergang|playlist)\b", "el": r"\b(?:κομμάτι|μετάβαση|μετάδοση)\b"}
QUOTED = re.compile(r"[«“„\"「《]([^»”“\"」》]{1,200})[»”“\"」》]")


def core(text):
    """the words of a link without what stands in quotes (a title, a line of the song: those are looked at apart): what is his own, and what two links may be alike in"""
    return re.sub(r"Ruach Studio|\bAI\b", " ", QUOTED.sub(" ", TAG.sub(" ", text)))


def out_of(lang):
    """what a writer may not bring in, as one expression: radio_dj_words.OUT"""
    if lang not in OUTS:
        rx = lex.OUT[lang]
        OUTS[lang] = re.compile(rx if lang in ("ja", "zh") else r"(?<!\w)[והבלכמש]{0,3}(?:" + rx + ")" if lang == "he" else r"\b(?:" + rx + ")", re.I)
    return OUTS[lang]


def ordinary(w, lang):
    """whether a sentence may begin with this word: one of songs and guides, or, where a word has many ends, another form of one"""
    ws = lex.KNOWN[lang]
    if w in ws or w in DECK_WORDS[lang]:
        return True
    return lang in ("ru", "uk", "be", "el") and len(w) >= 5 and any(x.startswith(w[:-2]) and len(x) <= len(w) + 3 for x in ws)


OUTS = {}
DECK_WORDS = {ln: {w for ts in d.values() for t in ts for w in fold(t)} for ln, d in deck.DECK.items()}


def pieces_of(text, lang):
    """what makes two links alike: runs of five words (of ten letters where words are not parted), and their beginning"""
    if lang in ("ja", "zh"):
        w = re.sub(r"[\W_]+", "", text)
        return {w[i:i + 10] for i in range(len(w) - 9)}, w[:6]
    w = fold(text)
    return {" ".join(w[i:i + 5]) for i in range(len(w) - 4)}, " ".join(w[:4])


def fault(text, facts, lang, said=(), private=None, strict=True):
    """why these words may not go on the air, or "": length, tongue, sameness, what is invented, what is private. facts: {"a", "b", "q", "s", "host", "more"}.
    strict: a writer's words. The deck's are ours: they are only looked at for private names"""
    clean = TAG.sub(" ", text)
    if private is not None and private.search(clean):
        return "private"
    if not strict:
        return ""
    marks = TAG.findall(text)
    if len(marks) > 1 or any(m.lower() not in MARKS for m in marks):
        return "marks"
    if re.search(r"https?:|www\.|[<>{}|*_#]|\bAI language\b", clean) or "\n" in text.strip():
        return "form"
    if re.match(r"\W*[a-zà-ÿа-яёіїєґўά-ώ]", clean) or not re.search(r"[.!?…。！？][»”“\"」》]*\s*$|[»”“\"」》]\s*$", clean):      # half a sentence: it was cut, or the writer spoke of his task
        return "form"
    cjk = lang in ("ja", "zh")
    n = len(CJK.findall(clean)) if cjk else len(fold(clean))
    if not ((8 <= n <= 110) if cjk else (4 <= n <= 42)) or len(clean) > 270:
        return "length"
    own = core(text)
    letters = re.findall(r"[^\W\d_]", own.lower())
    if letters and lang in SCRIPT and sum(bool(re.match(SCRIPT[lang], c)) for c in letters) < 0.75 * len(letters):
        return "tongue"
    if letters and lang not in SCRIPT:
        w = collections.Counter(re.findall(r"[^\W\d_]+", own.lower()))
        n_ = {k: sum(w[x] for x in s.split()) for k, s in LITTLE.items()}
        if max(n_.values()) >= n_[lang] + 3 or not re.search(r"[a-zà-ÿ]", own.lower()):
            return "tongue"
    if lang in ROOT and re.search(ROOT[lang], own, re.I):
        return "root"
    if re.search(r"\d", own):
        return "number"
    if lang in BAN and re.search(BAN[lang] if cjk else r"\b(?:" + BAN[lang] + ")", own, re.I):
        return "invented"
    if out_of(lang).search(own):
        return "unknown"
    known = {k: " ".join(fold(v)) for k, v in facts.items() if isinstance(v, str) and v}
    parts = [x for x in re.split(r"[.!?…]+", own) if fold(x)]
    if (lang in GENDER and re.search(GENDER[lang], own, re.I)) or (lang in lex.ASIDE and any(re.search(lex.ASIDE[lang], x.strip(" ,;:–—-"), re.I) for x in parts)):
        return "gender"
    if lang in SCENE and re.search(SCENE[lang], own, re.I) or (facts.get("host") and re.search(r"\b" + re.escape(facts["host"]) + r"\b", clean)):
        return "scene"
    for x in QUOTED.findall(clean):                                    # a title whole and exact; a line of the song of three words at least
        w = " ".join(fold(x))
        if w and w not in {known.get(k) for k in ("a", "b", "s")} | {"руах", "ruach studio"} and not ((cjk or len(w.split()) > 2) and any(w in known.get(k, "") for k in ("q", "lyrics"))):
            return "invented"
    words = {w for v in known.values() for w in v.split()} | {"ruach", "studio", "студии", "студія", "студії", "студыі", "студия", "руах", "ai", "i", "god", "lord", "бог", "господь", "ии"}
    for x in parts if lang in lex.KNOWN else ():                      # a name nobody gave him: a capital inside a sentence, or a sentence that begins with no ordinary word
        for k, m in enumerate(re.finditer(r"[^\W\d_]+", x)):
            w = m.group(0).lower().replace("ё", "е")
            if m.group(0)[0].isupper() and w not in words and not (k == 0 and ordinary(w, lang)):
                return "invented"
    if lang == "de" and any(w in lex.NAMES and w not in words for w in fold(own)):      # every noun has a capital there: only the names everybody knows are caught
        return "invented"
    runs, head = pieces_of(own, lang)
    for old in said:
        r2, h2 = pieces_of(core(old), lang)               # like with like: a title before the same four words does not make them new
        if (head and head == h2) or runs & r2:
            return "again"
    return ""


def dress(text, facts, lang):
    """a writer's words with the titles and the line of the song in the quotes of their language, whichever quotes he wrote"""
    for x, line in ((facts.get("a"), False), (facts.get("b"), False), (str(facts.get("q") or "").rstrip(".。"), True)):
        a, b = "“”" if line and lang == "zh" else MARKS_OF.get(lang, "«»")
        if x:
            text = re.sub(r"[«“„\"'‘「《]\s?(" + re.escape(x) + r"[.,!?。]?)\s?[»”“\"'’」》]", lambda m: a + m.group(1) + b, text, flags=re.I)
    return text


MARKS_OF = {"en": "“”", "de": "„“", "fr": ("« ", " »"), "ja": "「」", "zh": "《》", "he": '""'}


def lacks(text, kind, facts):
    """a writer who left out what the place is for: the line of the song"""
    return "fact" if kind == "words" and " ".join(fold(facts.get("q"))) not in " ".join(fold(text)) else ""


# ------------------------------------------------------------------ the deck by hand
RADIO = {"ru": "радио", "uk": "радіо", "be": "радыё"}


def reads(words, lang):
    """HERESY 3581: whether a host of this language can say these words: Latin letters anywhere, others only in their own script"""
    odd = [c for c in str(words or "").lower() if c.isalpha() and not re.match(r"[a-z\u00df-\u024f]", c)]
    return not odd or lang in SCRIPT and all(re.match(SCRIPT[lang], c) for c in odd)


def on_radio(name, lang):
    """the station inside a sentence of a tongue whose names change their ends: «радио «Тихая гавань»», and only the quotes when the name says it itself"""
    if not name or lang not in RADIO:
        return name
    return ("" if re.search(r"ради|раді|рады|radio|\bfm\b", name, re.I) else RADIO[lang] + " ") + f"«{name}»"


def from_deck(kind, facts, lang, rows, about=ABOUT, rnd=random, never=()):
    """(words, the numbers of the lines they are made of), or None: the line unheard the longest, and with it, more often than not, the song to come. never: the lines the owner struck"""
    d, used = deck.DECK[lang], [t for r in rows for t in r.get("tpl") or []]
    facts = dict(facts, r=on_radio(facts.get("s") or "", lang))

    def pick(k):
        last = {t: i for i, t in enumerate(used)}
        ok = [(last.get(f"{k}:{i}", -1), rnd.random(), i) for i, t in enumerate(d[k]) if t not in never and all(facts.get(x) for x in re.findall(r"\{(\w)\}", t))]
        if not ok:
            return None
        fresh = [x for x in ok if x[0] < 0] or [min(ok)]
        return min(fresh, key=lambda x: x[1])[2]
    sub = {"heard": facts.get("mood") if facts.get("mood") and rnd.random() < 0.4 else "heard", "hour": "loose" if facts.get("h") and rnd.random() < 0.5 else facts.get("part"),
           "greet": "greet_night" if facts.get("part") == "night" else "greet"}.get(kind, kind)
    i = pick(sub)
    if i is None and sub != kind and kind in d:
        sub, i = kind, pick(kind)
    if i is None:
        return None
    say = lambda t: t.format(**{k: facts.get(k) or "" for k in "abqshr"})          # noqa: E731
    out, tpl = say(d[sub][i]), [f"{sub}:{i}"]
    if kind != "next" and "next" in about and facts.get("b") and rnd.random() < 0.6:
        j = pick("next")
        if j is not None:
            out, tpl = out + ("" if lang in ("ja", "zh") else " ") + say(d["next"][j]), tpl + [f"next:{j}"]
    return out[:1].upper() + out[1:], tpl


# ------------------------------------------------------------------ the writer
WISH = {"heard": "a thought about the song that has just ended, with its title", "next": "a thought about the song that has just ended", "words": "the given line of the song, quoted exactly, then a few words on what it touches"}
LANG_EN = {"en": "English", "ru": "Russian", "uk": "Ukrainian", "be": "Belarusian", "el": "Greek", "es": "Spanish", "it": "Italian", "fr": "French", "pt": "Portuguese", "de": "German", "ja": "Japanese", "zh": "Chinese (simplified)", "he": "Hebrew"}


# how a person speaks of a song he has just heard: the manner shown to a writer, about songs that do not exist
MANNER = {
    "en": ["“The Last Train”. I do hope somebody is waiting at the other end.", "“Grandmother's Table”. Now I am hungry, and it is not only for bread.", "“Snow in April”, and nobody in it is in a hurry. Let us not be either.", "He asks her to stay, and then he asks again. I would not need the second time. That was “Don't Go”."],
    "ru": ["«Последний поезд». Хочется верить, что на том конце кто-то встречает.", "«Бабушкин стол». Теперь хочется есть, и не только хлеба.", "«Снег в апреле», и никто там не торопится. Не будем и мы.", "Просит остаться, и ещё раз просит. Тут и одного раза хватило бы. Это была «Не уходи»."],
    "uk": ["«Останній потяг». Хочеться вірити, що на тому кінці хтось зустрічає.", "«Бабусин стіл». Тепер хочеться їсти, і не тільки хліба.", "«Сніг у квітні», і ніхто там не поспішає. Не будемо й ми.", "Просить лишитися, і ще раз просить. Тут і одного разу вистачило б. Це була «Не йди»."]}


def order_for(ch, lang, host, station, rows):
    """the question to a writer: [{"id", "kind", "facts", "bad": what was wrong with the last try}] → messages. He is asked only for what the deck cannot know: what this very song sings of.
    The hour, the station, the greeting and how the songs are made are the deck's: there a wrong word would be an untruth"""
    show = MANNER.get(lang) or MANNER["en"]
    sys_ = (f"You are the voice of a small radio. A song has just ended, and you say one thing to the person who listens: 6 to 20 words, one or two short sentences, in {LANG_EN[lang]} only. It is one simple human thought about what the song sings of, as a friend would say it across a kitchen table; "
            "a little humour is welcome.\n"
            "Rules. Use only what is given. Write a title exactly as given, in quotes, never a part of it. No hour, no part of the day, no season, no weather, nothing of what is outside. No news, sponsors, names of people, singers, albums, numbers, years. Do not say who wrote or sang a song, how it was made or how well it is known. "
            "Do not describe the programme, the silence, the echo. Do not speak of yourself in the past tense, nor so that one could tell a man from a woman. Begin each sentence with an ordinary word. "
            "Correct, natural language: read each line once more before you give it.\n"
            + ("This is the manner, about other songs" + ("" if lang in MANNER else ", shown in English") + " (never repeat them):\n") + "\n".join("- " + x for x in show) + "\n"
            + (f"Your character: {ch['dj'].get('character')}\n" if ch["dj"].get("character") else "") + (f"The radio plays: {ch.get('line') or ''} {str(ch.get('idea') or '')[:300]}\n" if ch.get("line") or ch.get("idea") else "")
            + 'Write two for each id: "text", and "other" about something else in the song. Answer with JSON alone: {"links": [{"id": "…", "text": "…", "other": "…"}]}')
    ask = []
    for r in rows:
        f = r["facts"]
        ask.append({"id": r["id"], "wanted": WISH[r["kind"]], **{k: v for k, v in (("title of the song that ended", f.get("a")), ("its words", f.get("lyrics")), ("the line to quote", f.get("q") if r["kind"] == "words" else "")) if v},
                    **({"your last try was refused": r["bad"]} if r.get("bad") else {})})
    return [{"role": "system", "content": sys_}, {"role": "user", "content": json.dumps({"links": ask}, ensure_ascii=False)}]


BAD = {"fact": "the line that was asked for is not in it", "length": "write 6 to 20 words", "tongue": "write in the asked language only", "again": "it was too like something said before: begin and build it otherwise", "invented": "it held a name, a quote or a fact that was not given", "number": "no numbers", "unknown": "it told the hour, the weather, a number, who made the song or how known it is: you cannot know that",
       "marks": "no such marks", "form": "whole plain sentences only", "root": "say it with another word", "private": "a name stood there that may not be said",
       "gender": "it told whether the host is a man or a woman: no past tense about yourself", "scene": "it described a programme: speak to the listener instead, simply"}


def answers(raw):
    """{id: [words, …]} of a writer's answer, whatever stands round its JSON"""
    s = str(raw or "")
    s = re.sub(r"(?s)<think>.*?</think>", "", s)
    out = collections.defaultdict(list)
    a, b = s.find("{"), s.rfind("}")
    try:
        j = json.loads(s[a:b + 1])
    except ValueError:
        j = {"links": [json.loads(m) for m in re.findall(r"\{[^{}]*\}", s) if _reads(m)]}         # cut off in the middle: what stands whole is taken
    for x in j.get("links") if isinstance(j, dict) and isinstance(j.get("links"), list) else []:
        if isinstance(x, dict):
            out[str(x.get("id"))] += [re.sub(r"\s+", " ", x[k]).strip() for k in ("text", "other") if isinstance(x.get(k), str) and x[k].strip()]
    return out


def _reads(m):
    try:
        return isinstance(json.loads(m), dict)
    except ValueError:
        return False


class Writer:
    """the Studio's own writer (writer_llm.py: a card with room, else the processor); one in the cloud only when the owner set it up, chose it here and gave it a day's limit in money"""

    def __init__(self, kit, config):
        self.kit, self.config = Path(kit), config

    def state(self, way, money=0, spent=0.0):
        """{"ok", "say"}: whether somebody can write now; else the deck speaks"""
        if way == "none":
            return {"ok": False, "say": "He speaks with phrases written beforehand"}
        if way == "cloud":
            import llm_hosts
            on = llm_hosts._active(self.config(), "")
            if not (on[0] and on[1]):
                return {"ok": False, "say": "OpenRouter is not set up: Engine → Writer and Artwork. Until then he speaks with phrases written beforehand"}
            if spent + 0.01 > money:
                return {"ok": False, "say": "The day's money for the writer is spent or is nought: he speaks with phrases written beforehand"}
            return {"ok": True, "say": ""}
        import writer_llm
        s = writer_llm.status(self.kit)
        ok = bool(s.get("variant") and s.get("server"))
        return {"ok": ok, "say": "" if ok else "The Studio's own writer is not here: he speaks with phrases written beforehand"}

    def ask(self, way, messages):
        """(the answer's words, its price in dollars); Dead with the reason"""
        body = {"messages": messages, "temperature": 0.7, "max_tokens": 2600, "stream": False}
        if way == "cloud":
            import llm_hosts
            host = next((h for h in [llm_hosts.state(self.config(), "").get("hosts", {}).get("openrouter")] if h), {})
            code, out = llm_hosts.chat(self.config(), "", json.dumps(dict(body, model=host.get("model") or llm_hosts.DEFAULT_MODEL, usage={"include": True})).encode())
        else:
            import writer_llm
            code, out = writer_llm.chat(self.kit, json.dumps(body, ensure_ascii=False).encode())
        try:
            j = json.loads(out)
            if code != 200:
                raise Dead(str(j.get("error"))[:200])
            cost = (j.get("usage") or {}).get("cost")
            return j["choices"][0]["message"]["content"] or "", float(cost) if isinstance(cost, (int, float)) else 0.02 if way == "cloud" else 0.0
        except (ValueError, KeyError, IndexError, TypeError) as e:
            raise Dead(f"the writer's answer does not read ({type(e).__name__})") from None


# ------------------------------------------------------------------ the voice
class Narrator:
    """The Studio's Narrator (reader.py), asked by the same road as his room, one reading at a time, and only while the Studio does nothing for the owner. A run
    of the host lands in no Library: its sound is taken here and the run is wiped."""
    WAIT_S, RUN_S = 180, 1500

    def __init__(self):
        self.seen = (0.0, None)

    def engine(self):
        import reader
        rows = [e for e in reader.engines() if not e["missing"] and any(e["ready"].values())]
        return next((e for e in rows if e["id"] == "drama3"), rows[0] if rows else None)

    def voices(self):
        """[{"id", "name", "lang", "gender", "kind"}]: the stock ones first; one's own stand behind a word of the owner's"""
        import reader
        return [{k: v.get(k) for k in ("id", "name", "lang", "gender", "kind")} for v in reader.voices()["voices"]] if reader.H else []

    def ear(self):
        import paths
        import reader
        return (paths.at(paths.WHISPER, reader.kit()) / "whisper-large-v3-ct2-float16").is_dir()

    def idle(self):
        """nobody waits for the Studio: no job of the owner's runs or stands in the lab's line, and its engine sings nothing (a song is the engine's own work: the lab's line knows nothing of it)"""
        import reader
        if not reader.H:
            return False
        with reader.H["lock"]:
            if reader.H["jobs"]:
                return False
        return not self.sings()

    @staticmethod
    def sings():
        import reader
        try:
            return bool(reader._studio_busy())
        except Exception:  # noqa: BLE001   an engine that is not there sings nothing
            return False

    def place(self, card="auto", quick=False):
        """where he would read now: {"ok": now, "ever": at all on this machine, "card": what to ask for, "say"}. quick: an answer of up to twenty seconds ago will do"""
        if quick and self.seen[1] and time.monotonic() - self.seen[0] < 20 and self.seen[1][0] == card:
            return self.seen[1][1]
        got = self._place(card)
        self.seen = (time.monotonic(), (card, got))
        return got

    def _place(self, card):
        import reader
        no = lambda k, ever=False: {"ok": False, "ever": ever, "card": None, "say": SAY[k]}          # noqa: E731
        if not reader.H:
            return no("no_narrator")
        e = self.engine()
        if e is None:
            return no("no_narrator")
        if not self.ear():
            return no("no_ear")
        cs = reader.cards()
        if isinstance(card, int) and card not in [x["index"] for k in ("cuda", "arc") for x in cs[k] if e["ready"].get({"arc": "xpu"}.get(k, k))]:
            return no("gone_card")
        arc = cs["arc"] if e["ready"].get("xpu") else []
        cuda = cs["cuda"] if e["ready"].get("cuda") else []

        def tier(c):
            try:
                return reader.tier_pick(e, "auto-quality", c) if e.get("tiers") else {"tier": None, "card": c, "wait": False}
            except (ValueError, RuntimeError, OSError):
                return None
        cpu = tier("cpu") if e["ready"].get("cpu") else None
        if card == "cpu":
            return {"ok": True, "ever": True, "card": "cpu", "say": SAY["slow"]} if cpu else no("no_card")
        if not cuda and not arc:
            return {"ok": True, "ever": True, "card": "cpu", "say": SAY["slow"]} if cpu else no("no_card")
        if isinstance(card, int) and card >= reader.ARC_BASE or (card == "auto" and not cuda):
            a = next((a["index"] for a in arc if card in ("auto", a["index"])), None)
            return no("no_card") if a is None else {"ok": True, "ever": True, "card": a, "say": ""} if tier(a) and not reader._arc_why(a) else no("busy", True)
        t = tier(card)
        if t and not t.get("wait") and (t.get("tier") or {"device": "cuda"})["device"] == "cuda":
            return {"ok": True, "ever": True, "card": card, "say": ""}
        for a in arc if card == "auto" else []:
            if tier(a["index"]) and not reader._arc_why(a["index"]):
                return {"ok": True, "ever": True, "card": a["index"], "say": ""}
        return no("busy", True)

    def read(self, links, voice, lang, card="auto", patient=False, stop=lambda: False):
        """links: [{"id", "text", "tone"}] → {id: (sound, rate) or None when Whisper heard something else}. Busy, Dead"""
        import reader
        where = self.place(card)
        if not where["ok"]:
            raise Busy(where["say"]) if where["ever"] else Dead(where["say"])
        if not self.idle():
            raise Busy(SAY["work"])
        plain = lambda s: re.sub(r"[\W_]+", "", TAG.sub(" ", s)).lower()                          # noqa: E731
        text = "\n\n".join(f"[{r['tone']}] {r['text']}" for r in links)
        try:
            got = reader.say({"mode": "narration", "text": text, "engine": self.engine()["id"], "voice": "v:" + voice, "tags": True, "carry": False, "split": "sentence", "piece_chars": 300, "bridge": False, "lang": lang, "card": where["card"],
                              "title": "Radio", "tier": "auto-quality"}, air=True)
        except (ValueError, OSError) as e:
            raise Dead(str(e)[:200]) from None
        rid, key = got["id"], "reader:" + got["id"]
        d, t0, read, looked, sings = reader.runs_home() / rid, time.monotonic(), None, time.monotonic(), False
        try:
            while True:
                time.sleep(0.5)
                if not patient and time.monotonic() - looked > 3:
                    looked, sings = time.monotonic(), self.sings()
                with reader.H["lock"]:
                    job, others = reader.H["jobs"].get(key), [k for k in reader.H["jobs"] if k != key]
                    going = job and job.get("status") == "running"
                    if job and not patient and (others or sings or stop()):
                        job["cancel"] = True
                if job is None:
                    break
                if going and read is None:
                    read = time.monotonic()
                if time.monotonic() - (read or t0) > (self.RUN_S if read else self.WAIT_S if not patient else self.RUN_S):
                    reader.stop({"id": rid})
            run = rp.get_json(d / "run.json")
            if run.get("status") == "stopped":
                raise Busy(SAY["work"])
            if run.get("status") != "done":
                raise Dead(str(run.get("error") or "the Narrator did not finish")[:200])
            if run.get("hear_error") and not run.get("heard"):
                raise Dead(SAY["no_ear"])
            return self.harvest(reader, d, run, links, plain)
        finally:
            shutil.rmtree(d, ignore_errors=True)

    @staticmethod
    def harvest(reader, d, run, links, plain):
        import numpy as np
        import soundfile as sf
        out, ps = {}, list(run["pieces"])
        for r in links:
            want, acc, mine = plain(r["text"]), "", []
            while ps and len(acc) < len(want):
                p = ps.pop(0)
                acc += plain(p["plain"])
                mine.append(p)
            good = acc == want and all(p.get("cer") is not None and p["cer"] < reader.CER_REREAD and not p.get("werr") for p in mine)      # one wrong word may be the title or the hour
            if not good:
                out[r["id"]] = None
                continue
            ys, sr = [], 44100
            for p in mine:
                x, sr = sf.read(str(reader._piece_path(d, p["i"], 0)), dtype="float32", always_2d=True)
                y, cut = reader._trim(x.mean(1), sr, lead=True)
                ys += [reader._fade(reader._seam(p, x.mean(1), y, cut, sr), sr, 0.008), np.zeros(int(sr * 0.25), np.float32)]
            out[r["id"]] = (np.concatenate(ys[:-1]), sr)
        return out


def master(x, sr, dst):
    """his sound made ready for the air: 48 kHz, two channels, the loudness of the songs, no peak over the ceiling. → the record it airs by"""
    import math
    import numpy as np
    import soundfile as sf
    from plenio_core.audio.loudness import measure as loud
    from scipy import signal
    x = np.array(x, np.float32)
    if len(x) < sr * 0.6 or not np.isfinite(x).all():
        raise ValueError("too short or broken")
    if sr != 48000:
        g = math.gcd(sr, 48000)
        x = signal.resample_poly(x, 48000 // g, sr // g).astype(np.float32)
    x = x[:len(x) // 48 * 48]                                    # whole milliseconds: its record is written in them, and may not ask for a frame the file has not
    n = int(48000 * 0.03)
    x[-n:] *= (0.5 + 0.5 * np.cos(np.linspace(0, np.pi, n))).astype(np.float32)
    y = np.repeat(x[:, None], 2, 1)
    for _ in range(3):                                          # a voice has higher peaks than a song: only they are drawn in above -3 dBFS, as every reading of the Narrator
        l_ = loud(y.T.astype(np.float64), 48000, with_true_peak=False).integrated_lufs
        if l_ is None:
            raise ValueError("silent")
        y = y * np.float32(10 ** ((rp.TARGET_LUFS - l_) / 20))
        a, k, c = np.abs(y), 10 ** (-3 / 20), 10 ** (-1.4 / 20)
        y = np.where(a > k, np.sign(y) * (k + (c - k) * np.tanh((a - k) / (c - k))), y).astype(np.float32)
    lufs = loud(y.T.astype(np.float64), 48000, with_true_peak=False).integrated_lufs
    tp = 20 * math.log10(rp.true_peak(y, 48000) + 1e-12)
    dst = Path(dst)
    dst.parent.mkdir(parents=True, exist_ok=True)
    part = dst.with_name("." + dst.name + ".part")
    sf.write(str(part), y, 48000, subtype="PCM_24", format="FLAC")
    part.replace(dst)
    s = len(y) / 48000
    return {"format": rp.FORMAT, "cue_in": 0.0, "cue_out": round(s, 3), "next_at": round(s + 0.35, 3), "end": "cold", "fade": 0.0, "gain_db": rp.gain_for(lufs, tp), "lufs": round(lufs, 2), "tp": round(tp, 2), "holes": [], "cuts": [], "voice_in": None}


def quiet_head(folder, air, seconds):
    """whether the song's first `seconds` are quiet enough to speak over: 6 dB under the song's own level at least (under his words they are drawn down by twelve more)"""
    import numpy as np
    import soundfile as sf
    p = rp.path_ok(Path(folder), air.get("path") or "")
    try:
        with sf.SoundFile(str(p)) as f:
            f.seek(int(air["cue_in"] * f.samplerate))
            x = f.read(int(seconds * f.samplerate), dtype="float32", always_2d=True)
        return len(x) > 0 and 10 * float(np.log10(np.mean(x ** 2) + 1e-12)) <= air.get("body", -120.0) - 6.0
    except (OSError, RuntimeError, TypeError):
        return False


# ------------------------------------------------------------------ the host
NEVER = 3000                                                      # so many struck sentences are kept: more than anybody strikes
UNSAID = ("ear", "file", "sound", "place")                         # why words that were made did not sound: the owner sees it beside them
TOPIC = {"slow": "heard", "fast": "heard", "inst": "heard", "morning": "hour", "day": "hour", "evening": "hour", "night": "hour", "loose": "hour", "greet_night": "greet"}


def sound_row(r):
    """a link as it stands in the file, if it can be believed; else None: a row broken by a disk or by a hand is no reason for silence"""
    num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and abs(v) < 1e12          # noqa: E731
    text = lambda *ks: all(isinstance(r.get(k), str) for k in ks)                                       # noqa: E731
    if not isinstance(r, dict) or not text("id", "state") or not re.fullmatch(r"[0-9a-f]{12}", r["id"]) or r["state"] not in ("joint", "text", "voiced", "aired", "dropped", "struck") or not num(r.get("at")) \
            or not all(isinstance(r.get(x), dict) and isinstance(r[x].get("id"), str) for x in ("after", "before")):
        return None
    r = dict({"kind": "", "text": "", "by": "deck", "tpl": [], "set": []}, **r)
    if not text("kind", "text", "by") or not isinstance(r["tpl"], list):
        return None
    if r["state"] in ("text", "voiced"):
        if not text("host", "lang", "tone") or r["lang"] not in LANGS or not r["text"] or not num(r.get("from")) or not num(r.get("until")):
            return None
        if r["state"] == "voiced" and not (rp.record(r.get("air")) and num(r.get("seconds")) and re.fullmatch(r"voice/[0-9a-f]{12}\.flac", str(r.get("file")))):
            return None
    return r


class Hosts:
    """all the hosts of a station. s: radio.Station. now: the clock on the wall (a test's own)"""

    def __init__(self, s, voice=None, writer=None, now=time.time, rnd=None):
        self.s, self.now, self.rnd = s, now, rnd or random.Random()
        self.voice, self.writer = voice or Narrator(), writer or Writer(s.kit, s.config)
        self.lock, self.books, self.why = threading.RLock(), {}, {}
        self.rest, self.wrest, self.doing, self.ears, self.hold = {}, {}, None, {}, {}
        self.tongues, self.credit = {}, (-1e9, False)

    # -- settings
    def of(self, ch):
        """the host's settings; whatever does not read in a file is as shipped"""
        raw = ch.get("dj") if isinstance(ch.get("dj"), dict) else {}
        d = dict(DEFAULTS, about=list(ABOUT))
        for k, x in raw.items():
            if k == "about" and isinstance(x, list):
                d[k] = [a for a in ABOUT if a in x]
            elif k in d and k != "about":
                try:
                    d[k] = self.set({}, {k: x})[k]
                except (ValueError, TypeError):
                    pass
        return d

    def lang(self, ch):
        """the host's language: chosen, else the one most of the channel's songs are sung in"""
        d = self.of(ch)
        if d["lang"] in LANGS:
            return d["lang"]
        t, k = self.tongues.get(ch["id"]) or (-1e9, "")
        if time.monotonic() - t < 60:
            return k
        c = collections.Counter(tongue(self.s.info(i["take"])["lyrics"][:600]) for i in self.s.plan(ch["id"])["items"][:30] if i.get("take"))
        c.pop("", None)
        k = c.most_common(1)[0][0] if c and c.most_common(1)[0][0] in LANGS else "en"
        self.tongues[ch["id"]] = (time.monotonic(), k)
        return k

    def also(self, ch):
        """HERESY 3581 (Viktor 29.12.2026: the host in Russian and in English): the second language, or "" when there is none"""
        k = self.of(ch)["also"]
        return k if k in LANGS and k != self.lang(ch) else ""

    def turn(self, ch, r):
        """the language of this link: by turns. Kept with the link, so that the writer, the voice and a second look at it agree"""
        one, two = self.lang(ch), self.also(ch)
        if not two:
            r.pop("turn", None)
            return one
        if r.get("turn") not in (one, two):
            last = [x.get("turn") or x.get("lang") for x in self.book(ch["id"]) if x["at"] < r["at"] and x["id"] != r["id"] and x["state"] not in ("dropped", "struck") and (x.get("turn") or x.get("lang"))]
            r["turn"] = two if last and last[-1] == one else one
        return r["turn"]

    def name(self, ch, lang=""):
        d = self.of(ch)
        if lang and lang == self.also(ch):
            return d["also_name"] or (d["name"] if d["name"] and reads(d["name"], lang) else NAMES[lang])
        return d["name"] or NAMES[self.lang(ch)]

    def voice_of(self, ch, lang=""):
        """his voice; where the owner chose none, the Studio's own for the language of the words"""
        k = lang or self.lang(ch)
        return self.of(ch)["also_voice" if lang and lang == self.also(ch) else "voice"] or "stock-" + k      # HERESY 3600: Belarusian has its own now

    def mark(self, ch, by="deck"):
        """the settings a link is made with: when they change, it is made again"""
        d = self.of(ch)
        own = d["voice"] and not d["voice"].startswith("stock-")
        return [d["name"], d["lang"], d["voice"], d["own_voice"] if own else None, d["character"] if by != "deck" else "", self.called(ch)] + ([d["also"], d["also_voice"], d["also_name"], d["own_voice"]] if d["also"] else [])

    def called(self, ch):
        return bare(ch["name"] if ch.get("name") else self.s.station()["name"])

    def holds(self, ch, r, a, b):
        """whether the words of a link are still what the owner wants and what is true: his settings, his ticks, the two titles, the private names of today. a, b: the titles as they are now"""
        d, p = self.of(ch), self.private()
        topics = {TOPIC.get(str(t).split(":")[0], str(t).split(":")[0]) for t in [r["kind"]] + r["tpl"]} | ({"heard"} if r["by"] != "deck" and r["kind"] != "words" else set())
        old = [bare(r[k].get("title")) for k, now in (("after", a), ("before", b)) if now is not None and now != r[k].get("title")]
        return r["set"] == self.mark(ch, r["by"]) and not (topics & set(ABOUT)) - set(d["about"]) and not ("ai" in topics and not self.s.station()["page"]["ai_line"]) \
            and not any(t and t.lower() in r["text"].lower() for t in old) and not (p and p.search(f"{r['text']} {r['host']}")) and not self.hold.get(ch["id"])

    def private(self):
        return self.s.gate().private

    def may(self, ch):
        """"" when he may be switched on; else why not, in words: said before the switch"""
        g = self.s.gate()
        d, two = self.of(ch), self.also(ch)
        ks = [""] + ([two] if two else [])
        if g.broken or (g.private is not None and any(g.private.search(str(x)) for x in [d["character"]] + [f(ch, k) for k in ks for f in (self.name, self.voice_of)])):
            return SAY["private"]
        p = self.voice.place(d["card"], quick=True)
        if not p["ever"]:
            return p["say"]
        vs = {v["id"]: v for v in self.voice.voices()}
        for k in ks:
            v = vs.get(self.voice_of(ch, k))
            if v is None:
                return SAY["no_voice"]
            if v["kind"] != "stock" and not d["own_voice"]:
                return SAY["consent"]
            if g.private is not None and g.private.search(str(v["name"])):
                return SAY["private"]
        return ""

    def fish(self, ch):
        """his makers are named on the listeners' page by themselves while he speaks on this channel (Viktor, 26.12.2026)"""
        try:
            if not self.of(ch)["on"]:
                return False
            if time.monotonic() - self.credit[0] > 60:
                e = self.voice.engine() or {}
                self.credit = (time.monotonic(), "fish audio" in f"{(e.get('license') or {}).get('credit')} {e.get('label')}".lower())
            return self.credit[1]
        except Exception:  # noqa: BLE001   a credit is no reason to stop a plan
            return False

    # -- the book of a channel
    def book(self, c):
        """the rows of a channel's dj.json; one that does not read whole is left out, and nothing stops for it"""
        p = self.s.cdir(c) / "dj.json"
        with self.lock:
            m = rp._mtime(p)
            k = self.books.get(c)
            if k is None or k[0] != m:
                j = rp.get_json(p)
                rows = [r for r in map(sound_row, j["links"] if isinstance(j.get("links"), list) else []) if r]
                never = [x for x in (j["never"] if isinstance(j.get("never"), list) else []) if isinstance(x, dict) and isinstance(x.get("lang"), str) and isinstance(x.get("line"), str) and x["line"]]
                k = self.books[c] = (m, rows, never)
            return k[1]

    def never(self, c, lang):
        """what the owner struck, in this language: lines of the deck and a writer's sentences. Kept for good, whatever else is forgotten"""
        with self.lock:
            self.book(c)
            return [x["line"] for x in self.books[c][2] if x["lang"] == lang]

    def keep(self, c):
        with self.lock:
            rows, never = self.book(c), self.books[c][2]
            done = [r for r in rows if r["state"] in ("aired", "dropped", "struck")]
            said = [r for r in done if r["state"] != "dropped"][-KEPT:]
            ids = {r["id"] for r in said} | {r["id"] for r in done[-40:]}
            rows[:] = [r for r in rows if r["state"] in ("joint", "text", "voiced") or r["id"] in ids]
            p = self.s.cdir(c) / "dj.json"
            rp.put_json(p, {"format": rp.FORMAT, "links": rows, "never": never[-NEVER:]}, 0o600)
            self.books[c] = (rp._mtime(p), rows, never[-NEVER:])

    def renew(self, c, r):
        """the place stays, the words go: they are made again as things are now, under another name, for the air may hold the old file open"""
        self.wipe(c, r)
        new = {"id": secrets.token_hex(6), "state": "joint", "kind": "", "text": "", "tpl": [], "by": "deck", "made": round(self.now()), **{k: r[k] for k in ("at", "after", "before")}}
        r.clear()
        r.update(new)

    def end(self, c, r, state, why=""):
        r.update(state=state, why=why, ended=round(self.now()))
        if state != "aired":
            self.wipe(c, r)

    def wipe(self, c, r):
        f = r.pop("file", None)
        if f and re.fullmatch(r"voice/[0-9a-f]{12}\.flac", f):
            try:
                (self.s.cdir(c) / f).unlink(missing_ok=True)
            except OSError:
                pass

    # -- into the line
    def weave(self, ch, items, beat, start):
        """the line with his words in it; whatever is wrong with him, the line without him: he is no reason for a channel to have no plan"""
        try:
            return self._weave(ch, list(items), beat, start)
        except Exception as e:  # noqa: BLE001
            self.rest[ch["id"]] = (time.monotonic() + 300, f"{type(e).__name__}: {e}"[:200])
            tw.log_line(f"[lab] the host of {ch['id']} is left out of the line: {type(e).__name__}: {e}")
            return items

    def _weave(self, ch, items, beat, start):
        """each link after that very song and before that very one; what lost its place is dropped, what is no longer true or wanted is made again. items: without him, but what is mixed"""
        c, d, now = ch["id"], self.of(ch), self.now()
        with self.lock:
            rows, moved = self.book(c), False
            live = [r for r in rows if r["state"] in ("joint", "text", "voiced")]
            if not live:
                return items
            log = {r["id"]: r.get("how") for r in self.s.read_logs(c)["rows"][-400:] if r.get("kind") == "voice"}
            playing, soon, gone = (beat.get("now") or {}).get("id"), set(beat.get("soon") or []), set(beat.get("done") or [])
            on = bool(beat) and d["on"]
            for r in live:
                how = log.get(r["id"])
                if how or r["id"] == playing:
                    if how in ("dropped", "missing", "damaged", "short", "stalled"):
                        self.end(c, r, "dropped", "place" if how == "dropped" else "file")
                    elif how:
                        self.end(c, r, "aired")
                    else:
                        continue
                    moved = True
                    continue
                if r["id"] in soon or (r["id"] in gone and now - r["at"] < 600):      # mixed, or on its way through the last three seconds: the log says it in a moment
                    continue
                k = next((k for k, i in enumerate(items) if i["id"] == r["before"]["id"]), None)
                prev = None if k is None else items[k - 1]["id"] if k else playing
                at = start + sum(i["seconds"] for i in items[:k]) if k is not None else 0
                fits = k is not None and prev == r["after"]["id"] and r["before"]["id"] not in soon
                if fits and r["state"] == "voiced" and not (r.get("from") or 0) <= at <= (r.get("until") or 1e12):
                    fits = False
                if not fits or not d["on"] or (not on and at < now):
                    self.end(c, r, "dropped", "queue" if d["on"] else "off")
                    moved = True
                    continue
                a, b = items[k - 1].get("title") if k else (beat.get("now") or {}).get("title"), items[k].get("title")
                if r["state"] != "joint" and not self.holds(ch, r, a, b):
                    self.renew(c, r)
                    moved = True
                for x, t in ((r["after"], a), (r["before"], b)):
                    if t is not None and x.get("title") != t:                         # a title given anew: the words to come will say it
                        x["title"], moved = t, True
                if abs(r["at"] - at) > 1:
                    r["at"], moved = round(at, 1), True
                if r["state"] == "voiced":
                    if not (self.s.cdir(c) / str(r.get("file"))).is_file():
                        self.end(c, r, "dropped", "file")
                        moved = True
                        continue
                    items.insert(k, {"id": r["id"], "kind": "voice", "class": "voice", "take": "", "title": r["host"], "speaks": r["seconds"], "seconds": 0.0 if r.get("over") else round(r["air"]["next_at"], 1), "at": round(at, 1), "file": r["file"], "air": r["air"], "text": TAG.sub("", r["text"]).strip(),
                                     "after": r["after"]["id"], "before": r["before"]["id"], "from": r["from"], "until": r["until"], "over": bool(r.get("over")), "why": {"by": "host", "kind": r["kind"]}})
            if moved:
                self.keep(c)
            return items

    # -- where he speaks
    def due(self, ch):
        """new places in the line for him: after a song, before a song, far enough from the last"""
        c, d, now = ch["id"], self.of(ch), self.now()
        items, beat = [i for i in self.s.plan(c)["items"] if i["kind"] != "voice"], self.s.now_of(c)
        if not beat:
            return
        soon, done = set(beat.get("soon") or []), set(beat.get("done") or [])
        n = beat.get("now") or {}
        line = ([n] if n.get("kind") == "song" and n.get("id") else []) + [i for i in items if i["id"] not in done and i["id"] != n.get("id")]
        with self.lock:
            rows = self.book(c)
            gap = OFTEN[d["often"]]
            times = [r["at"] for r in rows if r["state"] in ("joint", "text", "voiced", "aired") and r["at"] > now - 4 * 3600]
            have, made = {(r["after"]["id"], r["before"]["id"]) for r in rows if not (r["state"] == "dropped" and r.get("why") in ("queue", "off"))}, 0      # the same two songs stand together again: the place is his again
            why = ""
            for a, b in zip(line, line[1:]):
                at = b.get("at") or 0
                if a["kind"] != "song" or b["kind"] != "song" or b["id"] in soon or not now + LEAD_S <= at <= now + WRITE_S or (a["id"], b["id"]) in have or any(abs(at - t) < gap for t in times):
                    continue
                if "link" not in rr.day_part(ch, at)[0]:
                    why = SAY["clock"]
                    continue
                rows.append({"id": secrets.token_hex(6), "state": "joint", "kind": "", "at": round(at, 1), "after": {k: a.get(k) for k in ("id", "take", "title")}, "before": {k: b.get(k) for k in ("id", "take", "title")}, "text": "", "tpl": [], "by": "deck", "made": round(now)})
                times.append(at)
                made += 1
            if made:
                rows.sort(key=lambda r: r["at"])
                self.keep(c)
            self.why[c] = why if why and not any(r["state"] in ("joint", "text", "voiced") for r in rows) else ""

    def facts(self, ch, r):
        """what is true at that place, and no more"""
        lang, p = self.turn(ch, r), self.private()
        two = lang == self.also(ch)
        a, b = (self.s.info(r[k]["take"]) if r[k].get("take") and (self.s.outputs / r[k]["take"]).is_dir() else None for k in ("after", "before"))
        air = self.s.air_of(r["after"]["take"]) if a else None
        works = getattr(self.s, "working", None)                     # HERESY 3565 knows which songs go out under a working name: those are not said either

        def titled(x):
            t = x.get("title")
            return bare(t) if speakable(t) and not (two and not reads(t, lang)) and not (p and p.search(str(t))) and not (works and x.get("take") and works(x["take"], t)) else ""
        e = (air or {}).get("energy") or 3
        inst = bool(a) and a["voice"] == "none"
        sound = ", ".join(x for x in (("music alone, nobody sings" if inst else {"female": "a woman sings", "male": "a man sings", "both": "several voices"}.get((a or {}).get("voice"), "")), "calm" if e <= 2 else "lively" if e >= 4 else "",
                                      {"fade": "it faded away slowly", "cold": "it ended at once", "ring": "its last note rang on"}.get((air or {}).get("end"), "")) if x)
        ly = (a or {}).get("lyrics") or ""
        ly = "" if p and p.search(ly) else ly
        raw = str(rp.get_json(self.s.outputs / r["after"]["take"] / "request.json").get("lyrics") or "") if ly else ""      # with its sections named: the chorus's line first
        return {"a": titled(r["after"]), "b": titled(r["before"]), "q": a_line(raw, lang, p), "s": self.called(ch) if not two or reads(self.called(ch), lang) else "", "host": self.name(ch, lang), "part": part_of(r["at"]), "h": loose(r["at"], lang), "mood": "inst" if inst else "slow" if e <= 2 else "fast" if e >= 4 else "", "sound": sound,
                "energy": e, "lyrics": ly[:500], "lang": lang}

    def kind_for(self, ch, r, f):
        """what this one is about: never as the last, how the songs are made once an hour"""
        d, rows = self.of(ch), [x for x in self.book(ch["id"]) if x["kind"] and x["state"] != "dropped" and x["at"] < r["at"]]
        if rows and self.s.station()["page"]["ai_line"] and not any(x["kind"] == "ai" and r["at"] - x["at"] < AI_S - 300 for x in rows):       # not the very first thing he ever says
            return "ai"
        w = {"heard": 3 if f["a"] else 0, "next": 2 if f["b"] else 0, "words": 2.5 if f["q"] else 0, "hour": 1.5, "station": 1, "greet": 1.6 if f["part"] == "night" else 1}
        w = {k: v for k, v in w.items() if k in d["about"] and v}
        w["breath"] = 0.7 if w else 1
        last = [x["kind"] for x in rows[-2:]]
        for n in (2, 1, 0):
            ok = {k: v for k, v in w.items() if k not in last[len(last) - n:]} if n else w
            if ok:
                return self.rnd.choices(list(ok), list(ok.values()))[0]
        return "breath"

    def said(self, c, but=""):
        return [r["text"] for r in self.book(c) if r["text"] and r["state"] != "dropped" and r["id"] != but]

    def not_again(self, c, lang, but=""):
        """what a writer may not come near: what was said, what was struck for good, and the examples he was shown"""
        return self.said(c, but) + self.never(c, lang) + (MANNER.get(lang) or MANNER["en"])

    def words(self, ch, r, text, tpl, by, f):
        """the words are his: within what time they stay true"""
        named = bool(f["h"]) and f["h"].lower() in text.lower() or any(str(t).startswith("loose:") for t in tpl)
        timed = named or r["kind"] == "hour" or any(str(t).split(":")[0] in ("morning", "day", "evening", "night", "greet_night") for t in tpl)
        a, b = (r["at"] - HOUR_W, r["at"] + HOUR_W) if named else (r["at"] - STALE_S, r["at"] + STALE_S)
        if timed and not named:                                    # a word of the evening is said in the evening
            a = b = r["at"]
            while part_of(a - 300) == part_of(r["at"]) and r["at"] - a < STALE_S:
                a -= 300
            while part_of(b + 300) == part_of(r["at"]) and b - r["at"] < STALE_S:
                b += 300
        r.update(state="text", text=text, tpl=tpl, by=by, host=f["host"], lang=f["lang"], tone="calm, warm, unhurried, close to the microphone" if f["energy"] <= 2 else "bright, warm, lively" if f["energy"] >= 4 else "warm, natural, friendly", set=self.mark(ch, by), **{"from": round(a), "until": round(b)})
        r.pop("tried", None)
        r.pop("bad", None)

    def by_hand(self, ch, r, f=None):
        f = f or self.facts(ch, r)
        lang, rows, about = f["lang"], self.book(ch["id"]), self.of(ch)["about"]
        never = set(self.never(ch["id"], lang))
        for kind in dict.fromkeys([r["kind"] or self.kind_for(ch, r, f), "breath"] + [k for k in ABOUT if k in about]):
            for _ in range(6):
                got = from_deck(kind, f, lang, rows, about, self.rnd, never)
                if got and not fault(got[0], f, lang, private=self.private(), strict=False):
                    r["kind"] = kind
                    self.words(ch, r, got[0], got[1], "deck", f)
                    return True
        return False

    # -- the writer's turn, in a thread of his own: nobody waits for it
    def money(self, add=0.0):
        p, day = self.s.root / "dj-money.json", time.strftime("%Y-%m-%d", time.localtime(self.now()))
        j = rp.get_json(p)
        j = j if j.get("day") == day else {"day": day, "usd": 0.0}
        if add:
            j["usd"] = round(tw.number(j.get("usd"), 0, 1e6) + add, 5)
            rp.put_json(p, j, 0o600)
        return tw.number(j.get("usd"), 0, 1e6)

    def write(self, ch):
        """a question for every place without words, ten in a row at most; what does not pass is asked for again, twice; then the deck"""
        c, d, was = ch["id"], self.of(ch), self.mark(ch, "own")
        with self.lock:
            todo = []
            for r in [r for r in self.book(c) if r["state"] == "joint" and r.get("tried", 0) < 3 and r["at"] - self.now() > LEAD_S]:
                f = self.facts(ch, r)
                r["kind"] = r["kind"] or self.kind_for(ch, r, f)
                if r["kind"] not in WISH or not f["lyrics"] or not (f["a"] or f["q"]) or (r["kind"] == "next" and "heard" not in d["about"]):      # the deck knows these better; of the song just heard only where it is ticked
                    self.by_hand(ch, r, f)
                    continue
                if len(todo) == 10:
                    break
                todo.append({"id": r["id"], "kind": r["kind"], "facts": f, "bad": BAD.get(r.get("bad") or "", "")})
            self.keep(c)
        n = 0
        for x in todo:                                               # one place a question: a small model asked for ten at once gives one, or ten alike
            if not self.voice.idle():
                break                                                # the owner has something for the Studio to do: the rest another time
            lang = x["facts"]["lang"]
            raw, cost = self.writer.ask(d["writer"], order_for(ch, lang, x["facts"]["host"], x["facts"]["s"], [x]))
            if cost:
                self.money(cost)
            texts = [t for ts in answers(raw).values() for t in ts]
            ch = self.s.channel(c)
            with self.lock:
                if self.mark(ch, "own") != was or not self.of(ch)["on"] or (x["kind"] in ABOUT and x["kind"] not in self.of(ch)["about"]):
                    break                                            # the owner changed the host while the writer thought: these words are of the old one
                r = next((r for r in self.book(c) if r["id"] == x["id"]), None)
                if r is None or r["state"] != "joint":               # it left the line, or the deck spoke meanwhile
                    continue
                why = "form"
                for t in [dress(t, x["facts"], lang) for t in texts]:
                    why = fault(t, x["facts"], lang, self.not_again(c, lang, r["id"]), self.private()) or lacks(t, x["kind"], x["facts"])
                    if not why:
                        tpl, more = [], (x["kind"] == "next" and "next" in d["about"]) or ("next" in d["about"] and self.rnd.random() < 0.4)
                        got = from_deck("next", x["facts"], lang, self.book(c), d["about"], self.rnd, set(self.never(c, lang))) if more and x["facts"]["b"] else None
                        r["own"] = t
                        if got:                                      # the song to come is named by the deck: there the title is right and the grammar too
                            t, tpl = t + ("" if lang in ("ja", "zh") else " ") + got[0], got[1]
                        self.words(ch, r, t, tpl, d["writer"], x["facts"])
                        n += 1
                        break
                if why:
                    r["tried"], r["bad"] = r.get("tried", 0) + 1, why
                self.keep(c)
            if d["writer"] == "cloud" and not self.can_write(ch):
                break
        return n

    # -- the voice's turn
    def speak(self, ch):
        """the links whose hour comes are read, several at one loading of the model"""
        ch = self.s.channel(ch["id"])
        c, d, now = ch["id"], self.of(ch), self.now()
        with self.lock:
            live = [r for r in self.book(c) if r["state"] in ("joint", "text") and now + 30 < r["at"] <= now + VOICE_S]
            near = min([r["at"] - now for r in live] or [1e9])
            if not live or (near > BATCH_S and len(live) < 3):
                return 0
            waits = self.wrest.get(c, 0) <= time.monotonic() and self.can_write(ch)
            for r in live:
                if r["state"] == "joint" and (not waits or r.get("tried", 0) >= 3 or r["at"] - now < WRITER_LATE_S) and not self.by_hand(ch, r):
                    self.end(c, r, "dropped", "words")
            self.keep(c)
            todo = [dict(r) for r in live if r["state"] == "text"]
            todo = [r for r in todo if r["lang"] == todo[0]["lang"]][:6]          # one tongue at a reading: another waits for the next look
        if not todo:
            return 0
        lang, was = todo[0]["lang"], self.mark(ch)

        def changed():
            now_ = self.s.channel(c)
            return not self.of(now_)["on"] or self.mark(now_) != was
        self.doing = c
        try:
            got = self.voice.read([{k: r[k] for k in ("id", "text", "tone")} for r in todo], self.voice_of(ch, lang), lang, d["card"], stop=changed)
        finally:
            self.doing = None
        n = 0
        for r in todo:
            x, why, air, over = got.get(r["id"]), "ear", None, False
            f = f"voice/{r['id']}.flac"
            if x is not None:
                try:
                    air = master(x[0], x[1], self.s.cdir(c) / f)
                    over = self.over(r, air, c)
                except (ValueError, OSError) as e:
                    why, air = "sound", None
                    tw.log_line(f"[lab] the host of {c}: his sound does not read ({type(e).__name__}: {e})")
            with self.lock:
                q = next((q for q in self.book(c) if q["id"] == r["id"] and q["state"] == "text"), None)
                if q is None or air is None:
                    if q is not None:
                        self.end(c, q, "dropped", why)
                    (self.s.cdir(c) / f).unlink(missing_ok=True)
                    continue
                q.update(state="voiced", file=f, air=air, seconds=round(air["cue_out"], 1), over=over)
                n += 1
        with self.lock:
            self.keep(c)
        self.s.turn(c)
        self.s.order(c, "plan")
        self.s.changed()
        return n

    def over(self, r, air, c=""):
        """over the next song's beginning, when nobody sings there for long enough and it is quiet; never twice running: between the songs is the rule"""
        t, last = r["before"].get("take"), [x for x in self.book(c) if x["state"] in ("voiced", "aired") and x["at"] < r["at"] and x["id"] != r["id"]] if c else []
        if last and max(last, key=lambda x: x["at"]).get("over"):
            return False
        b = self.s.air_of(t) if t else None
        if not b or not b.get("voice_in"):
            return False
        need = air["cue_out"] + OVER_PAUSE
        return rp.on_air(b, float(b["voice_in"])) >= need and quiet_head(self.s.outputs / t, b, need)

    def can_write(self, ch):
        d = self.of(ch)
        try:
            return self.writer.state(d["writer"], self.s.station()["limits"].get("money_day") or 0, self.money())["ok"]
        except Exception:  # noqa: BLE001   a writer that cannot even be asked is none
            return False

    # -- the hand that does it all
    def hosts_on(self):
        out = []
        for c in self.s.ids():
            try:
                ch = self.s.channel(c)
            except FileNotFoundError:
                continue
            if self.of(ch)["on"] and self.s.now_of(c):
                out.append(ch)
        return out

    def step(self):
        """one look at every channel. Whatever fails here is a silent host, never a silent air"""
        for ch in self.hosts_on():
            c = ch["id"]
            try:
                self.due(ch)
                t = time.monotonic()
                if self.rest.get(c, (0, ""))[0] > t:
                    continue
                why = self.may(ch)
                gone = why in (SAY["consent"], SAY["private"], SAY["no_voice"])      # the word was taken back, the voice is gone: nor may what is read already go out
                if gone != bool(self.hold.get(c)):
                    self.hold[c] = gone
                    self.s.turn(c)
                    self.s.order(c, "plan")
                if why:
                    self.rest[c] = (t + 60, why)
                    continue
                self.speak(ch)
                self.rest.pop(c, None)
            except Busy as e:
                self.rest[c] = (time.monotonic() + 60, str(e))
            except Dead as e:
                self.rest[c] = (time.monotonic() + 300, str(e))
                tw.log_line(f"[lab] the host of {c}: {e}")
            except Exception as e:  # noqa: BLE001
                self.rest[c] = (time.monotonic() + 300, f"{type(e).__name__}: {e}"[:200])
                tw.log_line(f"[lab] the host of {c}: {type(e).__name__}: {e}")

    def step_writer(self):
        for ch in self.hosts_on():
            c = ch["id"]
            if self.wrest.get(c, 0) > time.monotonic():
                continue
            try:
                with self.lock:
                    rows = [r for r in self.book(c) if r["state"] == "joint" and r.get("tried", 0) < 3]
                if rows and self.can_write(ch) and self.voice.idle():
                    self.write(self.s.channel(c))
                    self.wrest[c] = time.monotonic() + 20
            except Exception as e:  # noqa: BLE001   silent, slow or broken: the deck speaks meanwhile
                self.wrest[c] = time.monotonic() + 600
                tw.log_line(f"[lab] the host's writer: {type(e).__name__}: {e}")

    def loop(self, every=5, step=None):
        while True:
            time.sleep(every)
            try:
                if self.s.awake():
                    (step or self.step)()
            except Exception as e:  # noqa: BLE001   a disk that is full, a file that breaks: the next look may find it mended
                tw.log_line(f"[lab] the host: {type(e).__name__}: {e}")
                time.sleep(30)

    def loop_writer(self):
        self.loop(7, self.step_writer)

    # -- the owner's hands
    @staticmethod
    def set(d, v):
        """the settings said in an order, looked at; raises ValueError in words"""
        d = dict(DEFAULTS, **{k: x for k, x in d.items() if k in DEFAULTS})
        for k, x in v.items():
            if k in ("on", "own_voice"):
                if not isinstance(x, bool):
                    raise ValueError("yes or no is wanted")
            elif k in ("name", "also_name", "character"):
                if not isinstance(x, str):
                    raise ValueError(f"{k} is words")
                x = tw.text(x, 300 if k == "character" else 40)
            elif k in ("voice", "also_voice"):
                if x and not VOICE_ID.fullmatch(str(x)):
                    raise ValueError(SAY["no_voice"])
                if x != d[k] and "own_voice" not in v and (k == "voice" or (x and not str(x).startswith("stock-"))):
                    d["own_voice"] = False                       # the word was of that voice, not of any
            elif k in ("lang", "also"):
                if x not in LANGS + ("",):
                    raise ValueError("a language of the Studio: " + ", ".join(LANGS))
            elif k == "often":
                if x not in OFTEN:
                    raise ValueError("rarely, shipped or often")
            elif k == "about":
                if not isinstance(x, list) or any(a not in ABOUT for a in x):
                    raise ValueError("he may talk about " + ", ".join(ABOUT))
                x = [a for a in ABOUT if a in x]
            elif k == "writer":
                if x not in ("own", "cloud", "none"):
                    raise ValueError("the writer is own, cloud or none")
            elif k == "card":
                if x not in ("auto", "cpu") and (isinstance(x, bool) or not isinstance(x, int)):
                    raise ValueError("the card is auto, cpu or a card's number")
            elif k in ("say_hour", "say_ai"):                      # the fields of the first stage
                continue
            else:
                raise ValueError(f"unknown field dj.{k}")
            d[k] = x
        return d

    def state(self, ch, key=False):
        """what the room's card shows all the time. key: whether who asks holds the owner's key; the words made for the owner's ear are not for others"""
        try:
            return self._state(ch, key)
        except Exception as e:  # noqa: BLE001   the room opens whatever is wrong with him
            return {"on": self.of(ch)["on"], "name": "", "say": f"{type(e).__name__}: {e}"[:200], "making": False, "ready": 0, "next": None, "ear": None}

    def _state(self, ch, key):
        c, d = ch["id"], self.of(ch)
        rows = self.book(c)
        nxt = min((r for r in rows if r["state"] == "voiced" and r["at"] > self.now()), key=lambda r: r["at"], default=None)
        rest = self.rest.get(c)
        say = rest[1] if d["on"] and rest and rest[0] > time.monotonic() else self.why.get(c, "") if d["on"] else ""
        return {"on": d["on"], "name": self.name(ch), "say": say, "making": self.doing == c, "ready": sum(r["state"] == "voiced" for r in rows), "next": nxt and nxt["at"], "ear": {k: v for k, v in (self.ears.get(c) or {}).items() if k != "file"} or None if key else None}

    def look(self, ch):
        """what the Host's page of the desk shows"""
        d, p = self.of(ch), self.private()
        vs = [v for v in self.voice.voices() if not (p and (p.search(str(v["id"])) or p.search(str(v["name"]))))]
        place = self.voice.place(d["card"], quick=True)
        rows = [{"id": r["id"], "at": r["at"], "text": TAG.sub("", r["text"]).strip(), "state": r["state"], "by": r.get("by"), "after": r["after"].get("title"), "before": r["before"].get("title"), "why": r.get("why") or ""} for r in self.book(ch["id"]) if r["text"] and (r["state"] in ("text", "voiced", "aired", "struck") or r["state"] == "dropped" and r.get("why") in UNSAID)]
        cards = []
        try:
            import reader
            cs = reader.cards() if reader.H else {"cuda": [], "arc": []}
            cards = [{"index": x["index"], "name": x["name"]} for x in cs["cuda"] + cs["arc"]]
        except Exception:  # noqa: BLE001   the cards unread: «by itself» is there all the same
            pass
        return {"dj": d, "now": dict({"name": self.name(ch), "lang": self.lang(ch), "voice": self.voice_of(ch)}, **({"also": self.also(ch), "also_name": self.name(ch, self.also(ch)), "also_voice": self.voice_of(ch, self.also(ch))} if self.also(ch) else {})), "voices": vs, "cards": cards, "narrator": place, "may": self.may(ch), "writer": self.writer.state(d["writer"], self.s.station()["limits"].get("money_day") or 0, self.money()),
                "money": {"day": self.s.station()["limits"].get("money_day") or 0, "spent": round(self.money(), 3)}, "said": rows[::-1], "state": self.state(ch)}

    @staticmethod
    def first_line(r):
        """what it began with: the writer's own sentence, or the line of the deck itself (not its number: the deck may grow)"""
        if r["by"] != "deck":
            return [r.get("own") or r["text"]] if r["text"] else []
        k, _, n = str((r["tpl"] or [""])[0]).partition(":")
        ts = deck.DECK.get(r.get("lang"), {}).get(k) or []
        return [ts[int(n)]] if n.isdigit() and int(n) < len(ts) else []

    def strike(self, ch, i):
        """not this one: out of the line when it was still to come, and what it began with is not said again, ever"""
        c = ch["id"]
        with self.lock:
            r = next((r for r in self.book(c) if r["id"] == i), None)
            if r is None:
                raise ValueError("this was said too long ago: it is no longer kept")
            if r["id"] in set(self.s.now_of(c).get("soon") or []):
                raise ValueError("it is mixed already: press Next when it begins")
            for ln in self.first_line(r):
                if ln not in self.never(c, r.get("lang") or ""):
                    self.books[c][2].append({"lang": r.get("lang") or self.lang(ch), "line": ln})
            self.end(c, r, "struck")
            self.keep(c)
        self.s.turn(c)
        self.s.order(c, "plan")
        return 200, {"struck": i}

    def hear(self, ch):
        """one link made now, for the owner's ear alone: it stands in no line and in no book"""
        c = ch["id"]
        why = self.may(ch)
        if why:
            raise ValueError(why)
        if (self.ears.get(c) or {}).get("state") == "making":
            return 200, {"ear": "making"}
        p = self.voice.place(self.of(ch)["card"])
        if not p["ok"] or not self.voice.idle():
            raise ValueError(p["say"] if not p["ok"] else SAY["work"])
        n = self.s.now_of(c).get("now") or {}
        line = ([n] if n.get("kind") == "song" else []) + [i for i in self.s.plan(c)["items"] if i["kind"] == "song" and i["id"] != n.get("id")]
        line = [i for i in line if i.get("take")]
        if len(line) < 2:
            raise ValueError("there are no two songs in the line yet to speak between")
        k = self.rnd.randrange(min(3, len(line) - 1))
        r = {"id": secrets.token_hex(6), "state": "joint", "kind": "", "at": self.now(), "after": {x: line[k].get(x) for x in ("id", "take", "title")}, "before": {x: line[k + 1].get(x) for x in ("id", "take", "title")}, "text": "", "tpl": [], "by": "deck", "made": round(self.now())}
        if self.also(ch):                                            # each press the other language: the owner hears both
            r["turn"] = self.also(ch) if (self.ears.get(c) or {}).get("lang") == self.lang(ch) else self.lang(ch)
        with self.lock:
            f = self.facts(ch, r)
            r["kind"] = "heard" if f["a"] else "next" if f["b"] else "station"
            if not self.by_hand(ch, r, f):
                raise ValueError("there are no words for this place")
        self.ears[c] = {"state": "making", "since": round(self.now()), "text": "", "say": "", "lang": r["lang"]}
        threading.Thread(target=self._hear, args=(ch, r, f), daemon=True, name="radio-host-ear").start()
        return 200, {"ear": "making"}

    def own_words(self, ch, r, f):
        """for Hear him: the writer is asked too, if he is there, so that the owner hears the character he wrote; for so long only, and then the ready phrase stands"""
        if r["kind"] not in WISH or not f["lyrics"] or not f["a"] or not self.can_write(ch):
            return
        d, box = self.of(ch), []

        def go():
            try:
                box.append(self.writer.ask(d["writer"], order_for(ch, f["lang"], f["host"], f["s"], [{"id": r["id"], "kind": r["kind"], "facts": f}])))
            except Exception as e:  # noqa: BLE001
                tw.log_line(f"[lab] the host's writer: {type(e).__name__}: {e}")
        t = threading.Thread(target=go, daemon=True, name="radio-host-ear-writer")
        t.start()
        t.join(EAR_WRITER_S)
        if box:
            if box[0][1]:
                self.money(box[0][1])
            for x in [dress(x, f, f["lang"]) for ts in answers(box[0][0]).values() for x in ts]:
                if not fault(x, f, f["lang"], self.not_again(ch["id"], f["lang"]), self.private()):
                    return self.words(ch, r, x, [], d["writer"], f)

    def _hear(self, ch, r, f):
        c = ch["id"]
        try:
            self.own_words(ch, r, f)
            self.ears[c] = dict(self.ears[c], text=TAG.sub("", r["text"]).strip())
            self.s.changed()
            got = self.voice.read([{k: r[k] for k in ("id", "text", "tone")}], self.voice_of(ch, r["lang"]), r["lang"], self.of(ch)["card"], patient=True).get(r["id"])
            if got is None:
                raise Dead("Whisper heard other words than were written: ask again")
            d = self.s.root / "run" / "ear"
            air = master(got[0], got[1], d / f"{c}.flac")
            wav, at = self.between(r["after"]["take"], d / f"{c}.flac", air, r["before"]["take"], self.over(r, air), ch["sound"])
            (d / f"{c}.wav").write_bytes(wav)
            self.ears[c] = dict(self.ears[c], state="ready", file=str(d / f"{c}.wav"), at=at, key=hashlib.sha256(wav).hexdigest()[:12])
        except Exception as e:  # noqa: BLE001
            self.ears[c] = dict(self.ears.get(c) or {}, state="failed", say=str(e)[:200] if isinstance(e, (Busy, Dead, ValueError)) else f"{type(e).__name__}: {e}"[:200])
        self.s.changed()

    def between(self, a, flac, air, b, over=False, sound=None, before=9.0, after=12.0):
        """a song's end, his words, the next one's beginning, by the very mixer of the air → (a WAV, the second he begins at)"""
        import radio_ear
        two = []
        for t in (a, b):
            rec = rp.record(rp.prep(self.s.outputs / t, rp.chosen(self.s.outputs / t), self.s.timing(t)))
            two.append((rp.path_ok(self.s.outputs / t, rec.get("path") or ""), rec))
        return radio_ear.joint(two[0], two[1], before, after, sound, words=(flac, air, over))
