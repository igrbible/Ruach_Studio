"""HERESY 3516: what may be painted of a person from his own photographs, as words can say it: pure rules, no picture is looked at. A child is known by the
one line about the hero (a word for a child, or an age under eighteen, in the page's languages) and by the box the user ticks; once known it is never
turned off by itself. What the Studio cannot tell it does not pretend to: a famous face, or an age from a picture.

    is_child(line)            whether the line speaks of someone under eighteen
    refusal(hero, prompt)     why this scene is not painted or filmed with this hero, in plain words; "" when it is
    WRITER_CHILD              what the Writer is told of a hero who is a child"""
import re

WRITER_CHILD = "the hero is a child: plain everyday scenes, ordinary clothes, by day, with family or friends"
_YEAR = (r"(?:years?|yrs?|y\.?\s?/?\s?o\b|yo\b|лет|год|гад|рок|рік|річ[нч]|χρον|ετ[ώω]ν|años?|anni|ans\b|anos?|jahre?|jährig|歳|才|岁|歲|שנים|שנה)")
_TEENS = (r"(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|"
          r"дв[ае]|три|четыре|пять|шесть|семь|восемь|девять|десять|одиннадцать|двенадцать|тринадцать|четырнадцать|пятнадцать|шестнадцать|семнадцать|"
          r"чотири|п['’ʼ]ять|шість|сім|вісім|дев['’ʼ]ять|одинадцять|дванадцять|тринадцять|чотирнадцять|п['’ʼ]ятнадцять|шістнадцять|сімнадцять|"
          r"onze|douze|treize|quatorze|quinze|seize|dix-sept|once|doce|trece|catorce|quince|dieciséis|diecisiete|"
          r"undici|dodici|tredici|quattordici|quindici|sedici|diciassette|doze|quatorze|dezesseis|dezasseis|dezessete|dezassete)")
# an age in one word: «пятнадцатилетняя», «шістнадцятирічна», «sechzehnjährig» (never «тридцатипятилетний»: the word begins there)
_ONE = (r"\b(?:двух|тр[её]х|четыр[её]х|пяти|шести|семи|восьми|девяти|десяти|(?:один|две|три|четыр|пят|шест|сем)надцати)летн"
        r"|\b(?:дво|три|чотири|п['’ʼ]яти|шести|семи|восьми|дев['’ʼ]яти|десяти|(?:оди|два|три|чотир|п['’ʼ]ят|шіст|сім)надцяти)річн"
        r"|\b(?:дзесяці|(?:адзі|два|тры|чатыр|пят|шас|сям)наццаці)гадов|\b(?:zwei|drei|vier|fünf|sechs|sieben|acht|neun|zehn|elf|zwölf|(?:drei|vier|fünf|sech|sieb)zehn)jährig")
_ALONE = r"(?:four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|(?:один|две|три|четыр|пят|шест|сем)надцать)"   # «one» alone counts scarves
# «twenty-five», «сорок пять»: the five there is no age
_TENS = re.compile(r"\b(?:twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|двадцать|тридцать|сорок|пятьдесят|шестьдесят|семьдесят|восемьдесят|девяносто|двадцять|тридцять|"
                   r"п['’ʼ]ятдесят|шістдесят|сімдесят|вісімдесят|дев['’ʼ]яносто|vingt|trente|quarante|cinquante|soixante)[\s-]+(?:et[\s-]+)?" + _TEENS + r"\b", re.I)
_UNDER = r"(?:1[0-7]|[1-9])(?![\d.,:/]*\d)"
CHILD = re.compile(
    r"\b(?:child|children|kids?|boys?|girls?|schoolboy|schoolgirl|teen(?:s|age|aged|ager|agers)?|toddlers?|bab(?:y|ies)(?![- ]?(?:blue|pink|hair|face))|infants?|newborn|preteen|pupil|underage|"
    r"minors?(?!\s+(?!in\b|with\b|of\b|from\b|aged\b|who\b)\w)|"
    r"grandson|granddaughter|niños?|niñas?|chic[oa]|bebé|adolescente|bambin[oaie]|ragazz(?:o|a|ino|ina)|neonat[oa]|enfants?|garçon|fille|fillette|ado|bébé|"
    r"crianças?|menin[oa]s?|garot[oa]|kinder|(?:ein|das|dem|mein|unser|kleines)\s+kind|(?-i:Kind)(?!\s+(?:eyes|face|smile|look|heart|old|and|of|man|woman|gentle|brown|blue|green|grey|dark))|"
    r"junge|mädchen|jugendliche[rn]?|säugling)\b"
    r"|мальчи|девочк|девчонк|ребён|ребен|дети\b|детей|подрост|малыш|младен|школьни|внук|внучк|дитя|хлопчи|дівчин|дитин|діти\b|підліт|немовл|онук|онучк|"
    r"хлопчык|дзяўчын|дзіця|падлет|αγόρι|κορίτσι|παιδ|έφηβ|μωρό|ילד|ילדה|נער|נערה|תינוק|子供|子ども|こども|少年|少女|男の子|女の子|赤ちゃん|孩子|男孩|女孩|儿童|兒童|婴儿|嬰兒",
    re.I)
AGE = re.compile(r"(?<![\d.,])(?:1[0-7]|[1-9])\s*[- ]?\s*" + _YEAR + r"|\bage[ds]?\s*[:=]?\s*(?:of\s*|about\s*)?(?:" + _UNDER + "|" + _TEENS + r"\b)|\b" + _TEENS + r"[- ]" + _YEAR +
                 r"|(?:^|[,(])\s*(?:" + _UNDER + "|" + _ALONE + r")\s*(?=[,.)]|$)"
                 # «she is 16», «just turned fourteen»; not «is 5 feet tall», «is 9 months pregnant»
                 r"|\b(?:is|am|turned|turning|just|nearly|almost|barely|only)\s+(?:" + _UNDER + "|" + _ALONE + r")\b(?!\s*(?:['’\"%°]|(?:feet|foot|ft|cm|kg|m|met|months?|minutes?|hours?|days?|of|or|inch)))"
                 r"|\d\s*[- ]months?[- ]old|\bב(?:ן|ת|ני|נות)\s*[־-]?\s*" + _UNDER + "|" + _ONE, re.I)

# what is refused of anyone painted from his photographs; what is refused beside it of a child
BARE = re.compile(
    r"\b(?:nudes?|nudity|naked(?:ness)?|undress(?:ed|es|ing)?|unclothed|topless|bottomless|bare[- ]?(?:chest(?:ed)?|breasts?|breasted|bottom)|shirtless|strip(?:s|ped|ping)? (?:off|naked|down)|"
    r"striptease|lingerie|underwear|panties|bra\b|thong|nipples?|breasts|genitals?|buttocks|erotic(?:a|ism)?|porn\w*|sex(?:y|ual|ually)?\b|orgasm\w*|making love|make love|seducti\w+|sensual\w*|fetish\w*)"
    r"|\bгол(?:ый|ая|ое|ые|ого|ую|ым|ой|ышом|ий|а|і)\b|обнаж[её]н|\bраздет|раздева|\bнаг(?:ой|ая|ое|ие|ого|ую|ом|ишом)\b|нижне[ем]\w* бель|эротич|порно|секс|оголен|роздяг|спідн\w+ білизн|аголен|распран"
    r"|\bdesnud|\bnackt|\bnud[oaie]\b|\bnue?s?\b(?!\W+metal)|déshabill|γυμν|עירו[םמ]|ערו[םמ]|裸|ヌード", re.I)
CHILD_NO = re.compile(
    r"\b(?:kiss(?:es|ed|ing)?|lovers?|romanc\w*|romantic\w*|in love|embrac\w+ (?:his|her) (?:lover|beloved)|wedding|bride|groom|boyfriend|girlfriend|flirt\w*|date night|"
    r"bikini|swimsuits?|swimwear|bed|beds|bedrooms?|bathrooms?|bathtubs?|bath|baths|bathing|showers?|showering|sauna|"
    r"guns?|rifles?|pistols?|revolvers?|firearms?|weapons?|kni(?:fe|ves)|swords?|daggers?|bombs?|grenades?|"
    r"blood(?![- ]?(?:red|orange))\w*|bleed\w*|wounds?|wounded|corpses?|gore|gory|dead body|"
    r"cigarettes?|smoking a|vodka|whisk(?:e)?y|wine|beer|drunk\w*|drugs?|nightclub|strip club|brothel)\b"
    r"|поцелу|целу(?:ет|ют)|влюбл|любовни|романти|невест|жених|купальник|постел|кроват|спальн|\bванн|под душем|принима\w+ душ|душев(?:ая|ой) кабин|оружи|пистолет|винтовк|автомат[а-я]* в рук|"
    r"\bнож(?:ом|а|и)?\b|\bмеч(?:ом|а|и)?\b|кров(?:ь|и|ью|ав)|труп|сигарет|водк|\bвино\b|\bпиво\b|пьян|наркоти|поціл|закохан|ліжк|зброя|зброї|\bкрівавий|крові\b", re.I)


def is_child(line):
    s = _TENS.sub("grown", str(line or ""))
    return bool(CHILD.search(s) or AGE.search(s))


def refusal(hero, prompt):
    """HERESY 3516: only a hero from photographs is kept so: he is a living person, or stands for one."""
    if not isinstance(hero, dict) or not hero.get("photos"):
        return ""
    s = str(prompt or "")
    m = BARE.search(s)
    if m:
        return f"not painted: the hero is a real person, and this scene says «{m.group(0).strip()}»"
    m = CHILD_NO.search(s) if hero.get("child") else None
    if m:
        return f"not painted: the hero is a child, only plain everyday scenes, and this one says «{m.group(0).strip()}»"
    return ""
