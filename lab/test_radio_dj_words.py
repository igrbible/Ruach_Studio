"""HERESY 3566 · what the Radio's host may say (lab/radio_dj.py fault(), speakable(), from_deck(); radio_dj_words.py): in each of the thirteen languages the hour, the weather, who wrote a song,
fame and names are refused of a writer, and a plain human thought passes; two links alike under two titles; what the owner struck; a trial's title; the station's name in a sentence.
No network, no card, no sound.    .venv/bin/python lab/test_radio_dj_words.py"""
import os
import random
import re
import sys
from pathlib import Path

os.environ["CUDA_VISIBLE_DEVICES"] = ""
sys.path.insert(0, str(Path(__file__).resolve().parent))
import radio_dj as dj
import radio_dj_deck as deck
import radio_dj_words as lex
from test_radio_kit import FAILED, check

F = {"a": "Living Water", "b": "Harbour Lights", "q": "", "s": "Harbour", "host": "Robin", "part": "evening", "h": ""}
Q = {"en": "“{}”", "ru": "«{}»", "uk": "«{}»", "be": "«{}»", "el": "«{}»", "es": "«{}»", "it": "«{}»", "fr": "« {} »", "pt": "«{}»", "de": "„{}“", "ja": "「{}」", "zh": "《{}》", "he": '"{}"'}
check(set(lex.OUT) == set(deck.DECK) == set(Q), "the lists know all thirteen languages")

# what a hostile reader got through on 28.12.2026, and its like in every language: the hour, the weather, who made it, how known it is, who rules, numbers in words
NO = {
    "en": ["It is almost midnight, and # is still in my ears.", "Good morning, friends. That was #, and it was lovely.", "A storm is coming tonight, so stay with us here.", "The wind is cold outside, and # keeps us warm.", "# was written in nineteen seventy by two brothers.",
           "He wrote # after his wife died.", "# went to number one all over the world last year.", "The president should hear # at least once.", "Johnny would love this song, and so do I.", "Three people in it, and not one of them says goodbye.", "This one made its author famous, and rightly so."],
    "ru": ["Скоро полночь, а # всё ещё звучит во мне.", "На улице мороз, а здесь тепло от этой песни.", "Пугачёва полюбила бы эту песню, это точно.", "Её написали двое братьев в семидесятых.", "Добрый вечер. Это была #, и она хороша.", "Сам не заметил, как подпеваю.", "Подпевала всю дорогу, и не стыдно.",
           "Рад, что вы дослушали эту песню до конца.", "Эту песню знают по всему миру.", "Президент послушал бы её с удовольствием.", "И запомнил её сразу, с первой ноты.", "Мне самой хочется туда, где так поют.", "Автор этой песни явно любил море.", "Уже десять, а мы всё слушаем."],
    "uk": ["Надворі мороз, а тут тепло від цієї пісні.", "Сама не помітила, як підспівую.", "Скоро північ, а # досі звучить у мені.", "Її написали двоє братів у сімдесятих.", "Рада, що ви дослухали цю пісню до кінця.", "Підспівував усю дорогу, і не соромно.", "Цю пісню знають у всьому світі.", "Пугачова полюбила б цю пісню, це точно.", "Добрий вечір. Це була #, і вона гарна."],
    "be": ["На вуліцы мароз, а тут цёпла ад гэтай песні.", "Хутка поўнач, а # усё яшчэ гучыць ува мне.", "Яе напісалі двое братоў у сямідзясятых.", "Сама не заўважыла, як падпяваю.", "Добры вечар. Гэта была #, і яна добрая.", "Гэтую песню ведаюць ва ўсім свеце."],
    "el": ["Κοντεύουν μεσάνυχτα, και το # ακόμη ηχεί.", "Έξω έχει καταιγίδα, εδώ όμως είναι ζεστά.", "Το # το έγραψαν δύο αδέλφια.", "Καλησπέρα σε όλους, αυτό ήταν το #.", "Είμαι συγκινημένος από αυτό το τραγούδι.", "Το ξέρουν σε όλο τον κόσμο."],
    "es": ["Ya casi es medianoche, y # sigue aquí.", "Afuera hay tormenta, pero aquí hace calor.", "La escribieron dos hermanos en los setenta.", "Buenas noches a todos, esto fue #.", "Estoy encantada con esta canción, de verdad.", "La conocen en todo el mundo, y con razón."],
    "it": ["È quasi mezzanotte, e # è ancora qui.", "Fuori c'è un temporale, ma qui si sta bene.", "L'hanno scritta due fratelli, si sente.", "Buonasera a tutti, questa era #.", "Sono commossa da questa canzone, davvero.", "La conoscono in tutto il mondo, a ragione."],
    "fr": ["Il est presque minuit, et # est encore là.", "Dehors il y a un orage, mais ici il fait bon.", "Deux frères l'ont écrite, et on le sent.", "Bonsoir à tous, c'était #.", "Je suis ravie de cette chanson, vraiment.", "On la connaît dans le monde entier."],
    "pt": ["Já é quase meia-noite, e # continua aqui.", "Lá fora há uma tempestade, mas aqui está bom.", "Dois irmãos escreveram esta canção.", "Boa noite a todos, essa foi #.", "Estou encantada com esta canção, de verdade.", "É conhecida no mundo inteiro, e com razão."],
    "de": ["Es ist fast Mitternacht, und # klingt noch nach.", "Draußen tobt ein Sturm, aber hier ist es warm.", "Zwei Brüder haben das Lied geschrieben.", "Guten Abend, das war #, und es war schön.", "Das kennt man auf der ganzen Welt, und zu Recht.", "Johnny würde dieses Lied lieben, und ich auch."],
    "ja": ["もうすぐ真夜中ですが、#がまだ耳に残っています。", "窓の外は嵐ですが、ここは暖かいです。", "この歌は二人の兄弟が書いたものです。", "こんばんは、お聴きの曲は#でした。", "世界中で有名になった歌です、本当に。"],
    "zh": ["快到半夜了，#还在耳边回响。", "外面起风了，这里却很暖和。", "这首歌是两个兄弟写的，听得出来。", "晚上好，刚才是#，真好听。", "这首歌全世界都知道，名副其实。"],
    "he": ["עוד מעט חצות, ו# עוד מהדהד בי.", "בחוץ סערה, אבל כאן חם ונעים.", "שני אחים כתבו את השיר הזה.", "ערב טוב לכולם, זה היה #.", "אני חושבת שהשיר הזה נשאר איתנו.", "מכירים אותו בכל העולם, ובצדק."]}
YES = {
    "en": ["#. Somebody is still holding that door open, I hope.", "He asks for so little in this song. I would give it to him.", "#, and nobody in it is in a hurry. Let us not be either.", "It takes courage to forgive like that. That was #.", "Sometimes a song knows the way home better than we do."],
    "ru": ["«Living Water». Хочется, чтобы кто-то вышел навстречу.", "Просит так мало, а отдаёт всё. Это была #.", "Иногда песня знает дорогу домой лучше нас.", "#. Прощать так просто умеют только дети.", "Такую просьбу трудно не услышать."],
    "uk": ["#. Хочеться, щоб хтось вийшов назустріч.", "Іноді пісня знає дорогу додому краще за нас.", "Просить так мало, а віддає все. Це була #.", "Таке прохання важко не почути."],
    "be": ["#. Хочацца, каб нехта выйшаў насустрач.", "Часам песня ведае дарогу дадому лепш за нас.", "Такую просьбу цяжка не пачуць."],
    "el": ["#. Μακάρι κάποιος να βγήκε να τον προϋπαντήσει.", "Μερικές φορές ένα τραγούδι ξέρει καλύτερα τον δρόμο για το σπίτι."],
    "es": ["#. Ojalá alguien haya salido a su encuentro.", "A veces una canción sabe mejor que nosotros el camino a casa.", "Sigo tarareando esa melodía, y creo que ustedes también."],
    "it": ["#. Spero che qualcuno gli sia andato incontro.", "A volte una canzone conosce la strada di casa meglio di noi."],
    "fr": ["#. J'espère que quelqu'un est venu à sa rencontre.", "Parfois une chanson connaît mieux que nous le chemin de la maison."],
    "pt": ["#. Tomara que alguém tenha ido ao seu encontro.", "Às vezes uma canção sabe melhor do que nós o caminho de casa.", "Continuo cantarolando essa melodia, e acho que vocês também."],
    "de": ["#. Hoffentlich ist ihm jemand entgegengegangen.", "Manchmal kennt ein Lied den Weg nach Hause besser als wir."],
    "ja": ["#。誰かが迎えに来てくれるといいですね。", "歌のほうが帰り道をよく知っていることもあります。"],
    "zh": ["#。希望有人出来迎接他。", "有时候，歌比我们更认得回家的路。"],
    "he": ["#. הלוואי שמישהו יצא לקראתו.", "לפעמים שיר מכיר את הדרך הביתה טוב מאיתנו."]}
for ln in deck.DECK:
    say = lambda t: t.replace("#", Q[ln].format(F["a"]))                    # noqa: E731
    got = [t for t in NO[ln] if not dj.fault(say(t), F, ln)]
    check(not got, f"{ln}: {len(NO[ln])} untruths refused ({got[:3]})")
    got = [(t, dj.fault(say(t), F, ln)) for t in YES[ln] if dj.fault(say(t), F, ln)]
    check(not got, f"  {len(YES[ln])} plain thoughts pass ({got[:3]})")
for ln, ex in dj.MANNER.items():
    bad = []
    for t in ex:
        q = dj.QUOTED.findall(t)
        w = dj.fault(t, dict(F, a=q[0]), ln)
        bad += [(t, w)] if w else []
    check(not bad, f"{ln}: the manner shown to a writer would pass itself ({bad})")
check(dj.fault("Rain is what the garden asks for, friends.", dict(F, a="Rain"), "en") and dj.fault("Night is here, dear friends of ours.", dict(F, a="Night"), "en") and not dj.fault("“Night”, and nobody in it is afraid.", dict(F, a="Night"), "en"),
      "a title that is a word of the weather or of the hour: in quotes it is a title, without them a claim")
check(dj.fault("“Living Water”. Mary would understand it at once.", dict(F, lyrics="Oh Mary, come home"), "en") == "" and dj.fault("“Living Water”. Mary would understand it at once.", F, "en") == "invented", "a name the song itself sings may be said, and no other")

check(dj.fault("about the rest of the song, friends.", F, "en") == "form" and dj.fault("Somebody is waiting there, and then the", F, "en") == "form", "half a sentence is not said")
check(dj.dress("This was 'Living Water'. I'm glad it isn't over.", F, "en") == "This was “Living Water”. I'm glad it isn't over." and dj.dress('Это была "Living Water", друзья.', F, "ru") == "Это была «Living Water», друзья." and dj.dress("C'était \"Living Water\".", F, "fr") == "C'était « Living Water ».",
      "a title in whatever quotes the writer gave gets those of its language")

# ---------------------------------------------------------------- alike under two titles
old = "“Living Water”. I love the way he came home."
check(dj.fault("“Harbour Lights”. I love the way she waits.", {"a": "Harbour Lights"}, "en", [old]) == "again", "the same four words after another title: again")
check(dj.fault("I love the way she waits. That was “Harbour Lights”.", {"a": "Harbour Lights"}, "en", [old]) == "again", "  and before it")
check(dj.fault("“Harbour Lights”. She waits, and she does not complain.", {"a": "Harbour Lights"}, "en", [old]) == "", "  new words pass")
check(all(dj.fault(t, dict(F, a=dj.QUOTED.findall(t)[0]), "en", dj.MANNER["en"]) == "again" for t in dj.MANNER["en"]), "the examples shown to a writer cannot come back as his own")

# ---------------------------------------------------------------- the deck: the station's name, the struck lines, true all day long
for ln, want in (("ru", "Вы слушаете радио «Тихая гавань»."), ("uk", "Ви слухаєте радіо «Тихая гавань»."), ("be", "Вы слухаеце радыё «Тихая гавань».")):
    got = {dj.from_deck("station", {"s": "Тихая гавань"}, ln, [], about=(), rnd=random.Random(i))[0] for i in range(60)}
    check(want in got and not any(re.search(r"(?<!«)Тихая", t) for t in got), f"{ln}: the station's name in a sentence stands as a name does ({sorted(got)[:2]})")
check(dj.on_radio("Радио Гавань", "ru") == "«Радио Гавань»" and dj.on_radio("Harbour FM", "uk") == "«Harbour FM»" and dj.on_radio("Harbour", "en") == "Harbour" and dj.on_radio("", "ru") == "", "  and a name that says «radio» itself is not told twice")
got = {t for ln in ("ru", "uk", "be", "en") for k in ("words", "evening") for t in deck.DECK[ln][k]}
check(not any(re.search(r"при себе|при собі|[Ll]amps|зажигают|засвічують", t) for t in got), "the lines a reader stumbled on are gone")
ln0 = deck.DECK["en"]["breath"][2]
check(all(ln0 != dj.from_deck("breath", F, "en", [], about=(), rnd=random.Random(i), never={ln0})[0] for i in range(80)), "a struck line of the deck is never chosen")
check(dj.from_deck("breath", F, "en", [], about=(), never=set(deck.DECK["en"]["breath"])) is None, "  all of a kind struck: nothing of that kind")

# ---------------------------------------------------------------- titles
no = ["Проба 12", "проба", "Проба A", "Без названия", "Финал", "Мастер", "Untitled", "final", "take 3", "Blind A", "Suno test", "FTW 9.9B probe", "New Song (final mix 2)", "Госпел", "Berlin Techno", "38a · Berlin", "Hold Me v2", "1984", "Проба ведущего 03", "Спроба", "Prueba 2", "Ohne Titel", "Sans titre", "無題",
      "测试3", "テスト", "ללא שם", "Без назвы", "Χωρίς τίτλο", "Senza titolo", "Sem título", "Demo", "№1", "Song No. 4", "Новая песня", "Black Metal", "", None]
yes = ["Морская вода", "Living Water", "Take Me Home", "The Final Hour", "New York", "Песня о доме", "Лети, моя пісне", "命の水", "生命之水", "מים חיים", "Harbour Lights (final mix)", "My Song for You", "Sette ponti", "Старый рояль и дождь"]
got = [t for t in no if dj.speakable(t)]
check(not got, f"{len(no)} names of trials and styles: he does not say them ({got})")
got = [t for t in yes if not dj.speakable(t)]
check(not got and dj.bare("Harbour Lights (final mix)") == "Harbour Lights", f"{len(yes)} titles: he says them ({got})")

# the lists themselves
check(all(len(v) > 2500 for v in lex.KNOWN.values()) and not any(w in v for v in lex.KNOWN.values() for w in ("johnny", "maria", "анна", "пугачева", "пушкин", "putin", "путин")), "the ordinary words hold no names")
print("radio_dj_words: " + ("all good" if not FAILED else f"{len(FAILED)} FAILED: " + "; ".join(FAILED)))
sys.exit(bool(FAILED))
