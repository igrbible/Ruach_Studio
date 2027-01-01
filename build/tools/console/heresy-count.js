// HERESY 3572 (the audit of 28.12.2026, A-89): a number and the word after it agree, in every language, wherever the page joins them. The page writes
// «N takes» in some four hundred places, and with one of them it said «1 takes go into it»; a translation that has no plural forms of its own said
// «2 семплов», «1 Dateien». One rule for all of them, here, in place of a condition at each place (the next place would forget it again):
//   agree(text, lang)  the text as it is to be read: «1 takes go» → «1 take goes», «3 семплов» → «3 семпла», «из 1 файлов» → «из 1 файла»
//   many(text)         an English line of one, as the catalogs' patterns know it: «1 take goes into it» → «1 takes go into it»
// heresy-i18n.js calls them for whatever it shows, in English too. Only the words listed are touched, and only right after a whole number: a name, a
// lyric, a log is never read here (translate="no", as for the translation). Japanese and Chinese have one form. A new word that follows a number in a
// catalog goes into its language's list; tools/check-words.mjs (in the kitchen) says which are missing.
(function () {
  "use strict";
  // ---- English: the plural as the page writes it; its singular by rule, but for these
  var EN = ("takes files lines steps songs words sections tracks images pictures shots clips scenes minutes hours days weeks months years seconds workspaces parts items runs sets epochs " +
    "models adapters notes bars codes pieces versions documents characters chars letters spans marks places layers lanes cuts frames tokens snapshots cards jobs voices regions sentences syllables " +
    "chords points links nodes ways folders instruments styles presets albums reels covers stems folds fonts entries rows columns samples slices changes spaces spots cues pins copies times " +
    "errors problems warnings checks messages requests answers questions lists curves profiles beats bands channels listeners people users devices ports keys tags seeds variants variations moments " +
    "pauses bytes photos photographs worlds windows tabs holes gaps passes patches updates commits releases recordings mixes loops bends events programs plugins banks paragraphs blocks formats " +
    "fields settings segments tiles children branches families titles reactions probes swaps gems likes plans scores exports halves measures semitones partials decodes quotes films cues bounces others").split(" ");
  var EN_ONE = { people: "person", children: "child", halves: "half", photos: "photo", others: "other" };
  function single(w) { return EN_ONE[w] || (/ies$/.test(w) ? w.slice(0, -3) + "y" : /(?:ss|sh|ch|x)es$/.test(w) ? w.slice(0, -2) : w.slice(0, -1)); }
  var VERB = { are: "is", were: "was", have: "has", go: "goes", "do": "does", wait: "waits", stay: "stays", stand: "stands", come: "comes", take: "takes", need: "needs", hold: "holds",
    sit: "sits", differ: "differs", show: "shows", keep: "keeps", play: "plays", run: "runs", belong: "belongs" };
  var ONE = {}, MANY = {}, VMANY = {};
  EN.forEach(function (w) { ONE[w] = single(w); MANY[ONE[w]] = w; });
  Object.keys(VERB).forEach(function (v) { VMANY[VERB[v]] = v; });
  // a word between («1 new takes») that is a word of quality: not one of these, nor one that ends in s (has, its, holds)
  var STOP = "(?!(?:of|in|and|or|to|the|a|an|at|on|for|by|from|with|no|than|per|not|into|out|will|can|had|went|came|made|" + Object.keys(MANY).join("|") + ")[ \\u00a0])";
  var PRE = "(^|[^\\w.,:/\\u00d7\\u2013-])1([ \\u00a0])(" + STOP + "[a-z][a-z-]*[a-rt-z][ \\u00a0])?";
  function re(words, verbs) { return new RegExp(PRE + "(" + words.join("|") + ")(?![\\w-])(?:([ \\u00a0])(" + verbs.join("|") + ")(?![\\w-])(?:( or )(" + verbs.join("|") + ")(?![\\w-]))?)?", "g"); }
  var RE1 = re(EN, Object.keys(VERB)), REN = re(Object.keys(MANY), Object.keys(VMANY)), THEM = /(^|[^\w.,:\/×–-])1( of (?:them|these|those)) ([a-z]+)(?![\w-])/g;
  // «line 1 takes…», «GPU 1 runs hot»: the number is a name's there, not a count
  var NAMED = new RegExp("(?:^|[^\\w])(?:gpu|cpu|cuda|no|number|phase|stage|rank|level|chapter|octave|port|" + Object.keys(MANY).join("|") + ")[ \\u00a0]$", "i");
  function english(s, words, verbs, rx) {
    return s.replace(rx, function (all, pre, sp, adj, w, sp2, v, or, v2, at) {
      if (NAMED.test(s.slice(0, at) + pre)) return all;
      return pre + "1" + sp + (adj || "") + words[w] + (v ? sp2 + verbs[v] : "") + (or ? or + verbs[v2] : "");
    });
  }
  // ---- the other languages: one | several, or one | few | many | the genitive of one (where it is not the few's)
  var T = {
    ru: "тензор тензора тензоров|семпл семпла семплов|файл файла файлов|строка строки строк|трек трека треков|песня песни песен|дорожка дорожки дорожек|шаг шага шагов|такт такта тактов|нота ноты нот|секция секции секций|" +
      "слово слова слов|слог слога слогов|символ символа символов|знак знака знаков|токен токена токенов|минута минуты минут|секунда секунды секунд|час часа часов|день дня дней|неделя недели недель|" +
      "месяц месяца месяцев|эпоха эпохи эпох|версия версии версий|вариация вариации вариаций|вариант варианта вариантов|проба пробы проб|кадр кадра кадров|картинка картинки картинок|документ документа документов|" +
      "блок блока блоков|раз раза раз|точка точки точек|отсчёт отсчёта отсчётов|пресет пресета пресетов|слой слоя слоёв|склейка склейки склеек|событие события событий|запрос запроса запросов|" +
      "пропуск пропуска пропусков|доля доли долей|код кода кодов|дубль дубля дублей|пространство пространства пространств|адаптер адаптера адаптеров|план плана планов|часть части частей|" +
      "экспорт экспорта экспортов|замер замера замеров|проход прохода проходов|место места мест|канал канала каналов|слушатель слушателя слушателей|сцена сцены сцен|метка метки меток|альбом альбома альбомов|" +
      "клавиша клавиши клавиш|кусок куска кусков|стиль стиля стилей|аккорд аккорда аккордов|инструмент инструмента инструментов|модель модели моделей|карта карты карт|байт байта байт|смена смены смен|полутон полутона полутонов|" +
      "вокальная_нота вокальные_ноты вокальных_нот вокальной_ноты|записанная_нота записанные_ноты записанных_нот записанной_ноты|спетая_строка спетые_строки спетых_строк спетой_строки|" +
      "услышанный_отрезок услышанных_отрезка услышанных_отрезков услышанного_отрезка|клипованная_серия клипованные_серии клипованных_серий клипованной_серии|музыкальный_код музыкальных_кода музыкальных_кодов музыкального_кода|" +
      "картах=карте картах картах|семплах=семпле семплах семплах|треках=треке треках треках|местах=месте местах местах|пространствах=пространстве пространствах пространствах|тактах=такте тактах тактах|" +
      "секциям=секции секциям секциям|семплам=семплу семплам семплам|ветках=ветке ветках ветках|частях=части частях частях|абзац абзаца абзацев",
    uk: "тензор тензори тензорів тензора|семпл семпли семплів семпла|файл файли файлів файлу|рядок рядки рядків рядка|трек треки треків треку|пісня пісні пісень пісні|доріжка доріжки доріжок|крок кроки кроків кроку|такт такти тактів такту|нота ноти нот|" +
      "секція секції секцій|слово слова слів|склад склади складів складу|символ символи символів символу|знак знаки знаків знака|токен токени токенів токена|хвилина хвилини хвилин|секунда секунди секунд|" +
      "година години годин|день дні днів дня|тиждень тижні тижнів тижня|епоха епохи епох|версія версії версій|варіація варіації варіацій|варіант варіанти варіантів варіанта|проба проби проб|кадр кадри кадрів кадру|" +
      "картинка картинки картинок|документ документи документів документа|блок блоки блоків блоку|раз рази разів разу|точка точки точок|відлік відліки відліків відліку|пресет пресети пресетів пресету|шар шари шарів шару|" +
      "склейка склейки склейок|подія події подій|запит запити запитів запиту|прогалина прогалини прогалин|доля долі долей|код коди кодів коду|дубль дублі дублів дубля|простір простори просторів простору|" +
      "адаптер адаптери адаптерів адаптера|план плани планів плану|частина частини частин|замір заміри замірів заміру|прохід проходи проходів проходу|місце місця місць|канал канали каналів каналу|" +
      "слухач слухачі слухачів слухача|сцена сцени сцен|байт байти байтів байта|зміна зміни змін|клавіша клавіші клавіш|картка картки карток|стиль стилі стилів стилю|альбом альбоми альбомів альбому|" +
      "вокальна_нота вокальні_ноти вокальних_нот вокальної_ноти|записана_нота записані_ноти записаних_нот записаної_ноти|проспіваний_рядок проспівані_рядки проспіваних_рядків проспіваного_рядка|" +
      "почутий_відрізок почуті_відрізки почутих_відрізків почутого_відрізка|кліпована_серія кліповані_серії кліпованих_серій кліпованої_серії|музичний_код музичні_коди музичних_кодів музичного_коду|" +
      "картах=карті картах картах|семплах=семплі семплах семплах|треках=треку треках треках|місцях=місці місцях місцях|просторах=просторі просторах просторах|тактах=такті тактах тактах|" +
      "секціям=секції секціям секціям|семплами=семплом семплами семплами|гілках=гілці гілках гілках|частинах=частині частинах частинах|абзац абзаци абзаців абзацу|півтон півтони півтонів півтону",
    be: "тэнзар тэнзары тэнзараў тэнзара|сэмпл сэмплы сэмплаў сэмпла|файл файлы файлаў файла|радок радкі радкоў радка|трэк трэкі трэкаў трэка|песня песні песень песні|дарожка дарожкі дарожак|крок крокі крокаў кроку|такт такты тактаў такта|" +
      "нота ноты нот|секцыя секцыі секцый|слова словы слоў|склад склады складоў складу|сімвал сімвалы сімвалаў сімвала|знак знакі знакаў знака|токен токены токенаў токена|хвіліна хвіліны хвілін|секунда секунды секунд|" +
      "гадзіна гадзіны гадзін|дзень дні дзён дня|тыдзень тыдні тыдняў тыдня|эпоха эпохі эпох|версія версіі версій|варыяцыя варыяцыі варыяцый|варыянт варыянты варыянтаў варыянта|проба пробы проб|" +
      "кадр кадры кадраў кадра|малюнак малюнкі малюнкаў малюнка|дакумент дакументы дакументаў дакумента|блок блокі блокаў блока|раз разы разоў разу|пункт пункты пунктаў пункта|адлік адлікі адлікаў адліку|" +
      "прэсэт прэсэты прэсэтаў прэсэта|слой слаі слаёў слоя|склейка склейкі склеек|падзея падзеі падзей|запыт запыты запытаў запыту|пропуск пропускі пропускаў пропуску|доля долі доляў|код коды кодаў кода|" +
      "дубль дублі дубляў дубля|прастора прасторы прастор|адаптар адаптары адаптараў адаптара|план планы планаў плана|частка часткі частак|замер замеры замераў замеру|праход праходы праходаў праходу|" +
      "месца месцы месцаў|канал каналы каналаў канала|слухач слухачы слухачоў слухача|сцэна сцэны сцэн|байт байты байтаў байта|змена змены змен|клавіша клавішы клавіш|стыль стылі стыляў стылю|альбом альбомы альбомаў альбома|" +
      "вакальная_нота вакальныя_ноты вакальных_нот вакальнай_ноты|запісаная_нота запісаныя_ноты запісаных_нот запісанай_ноты|праспяваны_радок праспяваныя_радкі праспяваных_радкоў праспяванага_радка|" +
      "пачуты_адрэзак пачутыя_адрэзкі пачутых_адрэзкаў пачутага_адрэзка|кліпаваная_серыя кліпаваныя_серыі кліпаваных_серый кліпаванай_серыі|музычны_код музычныя_коды музычных_кодаў музычнага_кода|" +
      "картах=карце картах картах|сэмплах=сэмпле сэмплах сэмплах|трэках=трэку трэках трэках|месцах=месцы месцах месцах|прасторах=прасторы прасторах прасторах|тактах=такце тактах тактах|" +
      "секцыямі=секцыяй секцыямі секцыямі|галінах=галіне галінах галінах|частках=частцы частках частках|паўтон паўтоны паўтонаў паўтону",
    de: "Tensor Tensoren|Datei Dateien|Absatz Absätze|Absatz Absätzen|Änderung Änderungen|kaputte_Zeile kaputte_Zeilen|Teil Teile|Teil Teilen|Halbton Halbtöne|Messung Messungen|Byte Bytes|Takt Takte|Takt Takten|Schlag Schläge|Schlag Schlägen|Plan Pläne|Gesangsnote Gesangsnoten|Zeile Zeilen|Minute Minuten|Token Tokens|Take Takes|Schrift Schriften|Stil Stile|Stil Stilen|" +
      "Schritt Schritte|Schritt Schritten|Version Versionen|Durchgang Durchgänge|Durchgang Durchgängen|Song Songs|Variation Variationen|Epoche Epochen|Note Noten|Abschnitt Abschnitte|Abschnitt Abschnitten|" +
      "Code Codes|Segment Segmente|Segment Segmenten|gehörten_Segment gehörten_Segmenten|Probe Proben|geschriebene_Note geschriebene_Noten|Track Tracks|Klammerzeile Klammerzeilen|Silbe Silben|Bild Bilder|Bild Bildern|" +
      "Entrauschungsschritt Entrauschungsschritte|Frame Frames|Dokument Dokumente|Dokument Dokumenten|Block Blöcke|Karte Karten|Wort Wörter|Taste Tasten|Schicht Schichten|weiterer_Bereich weitere_Bereiche|Bereich Bereiche|Bereich Bereichen|" +
      "Einstellung Einstellungen|protokollierten_Schritt protokollierten_Schritten|Stunde Stunden|Spur Spuren|Punkt Punkte|Punkt Punkten|anderen_Arbeitsbereich anderen_Arbeitsbereichen|Sample Samples|Stelle Stellen|" +
      "Preset Presets|Schnitt Schnitte|Schnitt Schnitten|Ereignis Ereignisse|Anfrage Anfragen|Tag Tage|Tag Tagen|Abschnittswechsel Abschnittswechseln|geclippte_Folge geclippte_Folgen|Lücke Lücken|Musikcode Musikcodes|Stück Stücke|" +
      "Arbeitsbereich Arbeitsbereiche|Arbeitsbereich Arbeitsbereichen|früheren_Lauf früheren_Läufen|Partitur Partituren|älterer_Export ältere_Exporte|Satz Sätze|Aufnahme Aufnahmen|gesungenen_Zeile gesungenen_Zeilen|Ton Töne|" +
      "Kanal Kanäle|Szene Szenen|Sekunde Sekunden|Woche Wochen|Album Alben|Hörer Hörer|Zweig Zweige|Zweig Zweigen|Sonde Sonden|Stem Stems|Klausel Klauseln|ganzer_Song ganze_Songs|markierten_Take markierten_Takes",
    fr: "stem stems|tenseur tenseurs|export_plus_ancien exports_plus_anciens|ligne_chantée lignes_chantées|fichier fichiers|paragraphe paragraphes|demi-ton demi-tons|octet octets|mesure mesures|plan plans|note_vocale notes_vocales|note_écrite notes_écrites|note_déplacée notes_déplacées|note notes|ligne lignes|minute minutes|jeton jetons|prise prises|caractère caractères|" +
      "token tokens|police_trouvée polices_trouvées|police polices|style styles|version versions|passe passes|passe_précédente passes_précédentes|chanson_entière chansons_entières|chanson chansons|variation variations|adaptateur adaptateurs|époque époques|" +
      "section_ajoutée sections_ajoutées|section sections|code_musical codes_musicaux|code codes|segment_entendu segments_entendus|segment segments|sonde sondes|piste pistes|syllabe syllabes|trame trames|document documents|bloc blocs|carte cartes|mot mots|touche touches|" +
      "étape étapes|couche couches|espace espaces|réglage_changé réglages_changés|titre titres|heure heures|point points|morceau morceaux|échantillon échantillons|endroit endroits|préréglage préréglages|coupe coupes|image images|" +
      "événement événements|requête requêtes|jour jours|changement changements|série_écrêtée séries_écrêtées|trou trous|partie parties|partition partitions|export exports|jeu jeux|canal canaux|scène scènes|seconde secondes|semaine semaines|" +
      "album albums|auditeur auditeurs|branche branches|autre_espace autres_espaces",
    es: "stem stems|tensor tensores|exportación_más_antigua exportaciones_más_antiguas|línea_cantada líneas_cantadas|archivo archivos|párrafo párrafos|semitono semitonos|medición mediciones|tiempo tiempos|byte bytes|compás compases|plan planes|nota_vocal notas_vocales|nota_movida notas_movidas|nota_escrita notas_escritas|nota notas|línea_distinta líneas_distintas|línea_oída líneas_oídas|línea líneas|" +
      "minuto minutos|token tokens|toma tomas|carácter caracteres|paso pasos|versión versiones|pasada pasadas|canción_entera canciones_enteras|canción canciones|variación variaciones|adaptador adaptadores|fila_entera filas_enteras|fila filas|época épocas|" +
      "código_musical códigos_musicales|código códigos|segmento_oído segmentos_oídos|segmento segmentos|prueba pruebas|sección_añadida secciones_añadidas|sección secciones|pista pistas|estilo estilos|sílaba sílabas|imagen imágenes|fotograma fotogramas|" +
      "vez veces|documento documentos|bloque bloques|tarjeta tarjetas|palabra palabras|tecla teclas|capa capas|espacio_más espacios_más|espacio espacios|ajuste_cambiado ajustes_cambiados|título_nuevo títulos_nuevos|título títulos|hora horas|punto puntos|muestra muestras|" +
      "lugar lugares|preset presets|corte cortes|plano planos|evento eventos|petición peticiones|día días|cambio cambios|tramo_recortado tramos_recortados|hueco huecos|trozo trozos|parte partes|ejecución_anterior ejecuciones_anteriores|" +
      "partitura partituras|exportación_más exportaciones_más|conjunto conjuntos|canal canales|escena_escrita escenas_escritas|escena escenas|segundo segundos|semana semanas|álbum álbumes|oyente oyentes|rama ramas|tiempo_más tiempos_más|fuente_encontrada fuentes_encontradas",
    it: "stem stem|take take|tensore tensori|esportazione_più_vecchia esportazioni_più_vecchie|riga_cantata righe_cantate|battuta battute|paragrafo paragrafi|modifica modifiche|semitono semitoni|misura misure|movimento_più movimenti_più|piano piani|nota_vocale note_vocali|nota_spostata note_spostate|nota_scritta note_scritte|nota note|riga_diversa righe_diverse|riga righe|minuto minuti|carattere caratteri|" +
      "passo passi|versione versioni|passata passate|canzone_intera canzoni_intere|canzone canzoni|variazione variazioni|adattatore adattatori|epoca epoche|codice_musicale codici_musicali|codice codici|segmento_sentito segmenti_sentiti|segmento segmenti|prova prove|" +
      "sezione_aggiunta sezioni_aggiunte|sezione sezioni|traccia tracce|stile stili|sillaba sillabe|immagine immagini|volta volte|documento documenti|blocco blocchi|scheda schede|passaggio passaggi|parola parole|tasto tasti|strato strati|" +
      "spazio spazi|regolazione_cambiata regolazioni_cambiate|titolo_nuovo titoli_nuovi|titolo titoli|ora ore|punto punti|brano brani|ripresa riprese|altro_spazio altri_spazi|campione campioni|taglio tagli|inquadratura inquadrature|evento eventi|" +
      "richiesta richieste|giorno giorni|cambio cambi|tratto_clippato tratti_clippati|vuoto vuoti|pezzo pezzi|battito battiti|parte parti|esecuzione_precedente esecuzioni_precedenti|partitura partiture|esportazione_più esportazioni_più|" +
      "canale canali|scena scene|secondo secondi|settimana settimane|ascoltatore ascoltatori|ramo rami",
    pt: "stem stems|tensor tensores|exportação_mais_antiga exportações_mais_antigas|linha_cantada linhas_cantadas|arquivo arquivos|parágrafo parágrafos|semitom semitons|medição medições|byte bytes|compasso compassos|tempo tempos|plano planos|nota_vocal notas_vocais|nota_movida notas_movidas|nota_escrita notas_escritas|nota notas|linha_diferente linhas_diferentes|linha linhas|minuto minutos|" +
      "token tokens|take takes|caractere caracteres|fonte_encontrada fontes_encontradas|fonte fontes|estilo estilos|passo passos|versão versões|passada passadas|canção_inteira canções_inteiras|canção canções|variação variações|adaptador adaptadores|época épocas|" +
      "seção_adicionada seções_adicionadas|seção seções|secção secções|código_musical códigos_musicais|código códigos|segmento_ouvido segmentos_ouvidos|segmento segmentos|sonda sondas|faixa faixas|sílaba sílabas|imagem imagens|quadro quadros|vez vezes|" +
      "documento documentos|bloco blocos|placa placas|passagem passagens|palavra palavras|tecla teclas|etapa etapas|camada camadas|espaço espaços|ajuste_mudado ajustes_mudados|título_novo títulos_novos|título títulos|hora horas|ponto pontos|outro_espaço outros_espaços|" +
      "amostra amostras|lugar lugares|preset presets|tomada tomadas|corte cortes|evento eventos|pedido pedidos|dia dias|mudança mudanças|trecho_cortado trechos_cortados|lacuna lacunas|pedaço pedaços|parte partes|" +
      "execução_anterior execuções_anteriores|partitura partituras|exportação_mais exportações_mais|conjunto conjuntos|canal canais|cena_escrita cenas_escritas|cena cenas|segundo segundos|semana semanas|álbum álbuns|ouvinte ouvintes|ramo ramos",
    el: "stem stems|tensor tensors|αρχείο αρχεία|παράγραφο παραγράφους|μέρους μερών|ημιτόνιο ημιτόνια|μέτρηση μετρήσεις|μέτρο μέτρα|μέτρου μέτρων|χρόνο χρόνους|σχέδιο σχέδια|φωνητική_νότα φωνητικές_νότες|γραμμή γραμμές|γραμμής γραμμών|λεπτό λεπτά|λήψη λήψεις|λήψης λήψεων|χαρακτήρας χαρακτήρες|βήμα βήματα|βήματος βημάτων|εκδοχή εκδοχές|έκδοση εκδόσεις|" +
      "πέρασμα περάσματα|τραγούδι τραγούδια|παραλλαγή παραλλαγές|εποχή εποχές|νότα νότες|κώδικας κώδικες|τμήμα τμήματα|δοκιμής δοκιμών|ενότητα ενότητες|γραμμένη_νότα γραμμένες_νότες|κομμάτι κομμάτια|κομματιού κομματιών|ύφος ύφη|" +
      "συλλαβή συλλαβές|εικόνα εικόνες|φορά φορές|έγγραφο έγγραφα|προσαρμογέας προσαρμογείς|κάρτα κάρτες|λέξη λέξεις|πλήκτρο πλήκτρα|στρώμα στρώματα|χώρος χώροι|χώρο χώρους|ρύθμιση ρυθμίσεις|τίτλο τίτλους|νέος_τίτλος νέοι_τίτλοι|" +
      "καταγεγραμμένο_βήμα καταγεγραμμένα_βήματα|ώρα ώρες|σημείο σημεία|σημείου σημείων|άλλον_χώρο άλλους_χώρους|δείγμα δείγματα|προεπιλογή προεπιλογές|επίπεδο επίπεδα|κόψιμο κοψίματα|πλάνο πλάνα|πλάνου πλάνων|συμβάν συμβάντα|αίτημα αιτήματα|" +
      "ημέρα ημέρες|αλλαγή αλλαγές|σειρά σειρές|κενό κενά|χτύπος χτύποι|στίχο στίχους|μέρος μέρη|προηγούμενη_εκτέλεση προηγούμενες_εκτελέσεις|παρτιτούρα παρτιτούρες|λωρίδα λωρίδες|παλαιότερη_εξαγωγή παλαιότερες_εξαγωγές|" +
      "κανάλι κανάλια|σκηνή σκηνές|δευτερόλεπτο δευτερόλεπτα|εβδομάδα εβδομάδες|άλμπουμ άλμπουμ|ακροατής ακροατές|κλάδο κλάδους|ολόκληρο_τραγούδι ολόκληρα_τραγούδια|take takes|token tokens|adapter adapters|preset presets",
    he: "סטם סטמים|טנזור טנזורים|קובץ קבצים|שינוי שינויים|פסקה פסקאות|חצי_טון חצאי_טונים|מדידה מדידות|המדידה_האחרונה המדידות_האחרונות|בית בתים|תיבה תיבות|פעמה פעמות|תוכנית תוכניות|תו_קול תווי_קול|שורה שורות|השורה השורות|דקה דקות|טוקן טוקנים|טייק טייקים|הטייק הטייקים|שיר שירים|אפוק אפוקים|האפוק האפוקים|תו תווים|תו_כתוב תווים_כתובים|מקטע מקטעים|ניסוי ניסויים|רצועה רצועות|" +
      "צעד צעדים|צעד_רשום צעדים_רשומים|הצעד הצעדים|הצעד_האחרון הצעדים_האחרונים|סגנון סגנונות|הברה הברות|תמונה תמונות|וריאציה וריאציות|פריים פריימים|מסמך מסמכים|הבלוק הבלוקים|כרטיס כרטיסים|מעבר מעברים|מילה מילים|גרסה גרסאות|הגרסה הגרסאות|ענף ענפים|" +
      "שלב שלבים|שכבה שכבות|מרחב מרחבים|פעם פעמים|שעה שעות|נקודה נקודות|דגימה דגימות|מקום מקומות|פריסט פריסטים|חיתוך חיתוכים|שוט שוטים|השוט השוטים|סמפל סמפלים|אירוע אירועים|בקשה בקשות|הגרסה הגרסאות|פער פערים|קטע קטעים|הקטע הקטעים|" +
      "קוד קודים|הקוד הקודים|חלק חלקים|יום ימים|תפקיד תפקידים|הרצה_קודמת הרצות_קודמות|פרטיטורה פרטיטורות|ייצוא_ישן ייצואים_ישנים|סט סטים|ערוץ ערוצים|סצנה סצנות|שנייה שניות|שבוע שבועות|אלבום אלבומים|מאזין מאזינים|שיר_שלם שירים_שלמים|היום_האחרון הימים_האחרונים"
  };
  // after these the number's word stands in the genitive («из 2 файлов», «около 1 минуты»); after those a feminine one in the accusative («за 1 минуту»)
  var GEN = { ru: "из|до|от|около|без|больше|меньше|длиннее|короче|выше|ниже|более|менее|свыше|для|у|с|со|после|среди|против|последних|первых|всех|этих|кроме|размах|тайл",
    uk: "з|із|зі|до|від|близько|без|більше|менше|довше|коротше|вище|нижче|понад|для|у|після|серед|проти|останніх|перших|усіх|всіх|цих|крім|розмах",
    be: "з|са|да|ад|каля|без|больш|менш|даўжэй|карацей|вышэй|ніжэй|звыш|для|у|пасля|сярод|супраць|апошніх|першых|усіх|гэтых|акрамя|размах" };
  var ACC = { ru: "за|через|на|в|во|про|по", uk: "за|через|на|в|про|по", be: "за|праз|на|ў|в|пра|па" };
  // The verb after a counted noun: «1 трек ждут или идут» → «1 трек ждёт или идёт», «1 Track warten» → «1 Track wartet». several=one, the longer phrases first;
  // gap: what may stand between the noun and its verb; of: «1 из 5 семплов не легли»: the verb goes with the first number. Only what a catalog writes there
  // is listed: a German infinitive looks as the plural does («auf 1 Take laufen lassen»), a Hebrew or a Slavic past has a gender
  var V = {
    ru: { of: "из", gap: "теперь|не|интро|интро теперь", or: "или", v: "ждут=ждёт|идут=идёт|показывают=показывает|зазвучат=зазвучит|играют=играет|легли=лёг|ложатся=ложится" },
    uk: { of: "з|із", gap: "тепер|не|інтро|інтро тепер", or: "або", v: "чекають=чекає|йдуть=йде|показують=показує|звучатимуть=звучатиме|грають=грає|лягли=ліг|лягають=лягає" },
    be: { of: "з|са", gap: "цяпер|не|інтра|інтра цяпер", or: "або", v: "чакаюць=чакае|ідуць=ідзе|паказваюць=паказвае|загучаць=загучыць|граюць=грае|леглі=лёг|кладуцца=кладзецца|выраўнавалі па іх даўжыні=выраўнаваны па яго даўжыні" },
    de: { of: "von|der|seiner", gap: "nicht|des Intros", or: "oder", v: "sind nicht in der Bibliothek gelandet=ist nicht in der Bibliothek gelandet|sind nicht mehr verzeichnet=ist nicht mehr verzeichnet|sind schon geschrieben=ist schon geschrieben|sind hier Glieder=ist hier ein Glied|ließen sich=ließ sich|werden geplant=wird geplant|zeigen ihr=zeigt sein|warten=wartet|zeigen=zeigt|klingen=klingt|landen=landet|spielen jetzt=spielt jetzt|" +
      "tragen=trägt|gehen von=geht von|kommen hinein=kommt hinein|werden als=wird als|wurden=wurde|waren=war|bräuchten=bräuchte|haben=hat", after: "laufen=läuft" },
    fr: { of: "de ses|des|de|sur", gap: "ne|de l'intro|de l\u2019intro|y|qui|sur \\d+|sur \\d+ ne", or: "ou", v: "ont été ajustées à leur longueur=a été ajustée à sa longueur|n'ont pas pu être mesurées=n'a pas pu être mesurée|" +
      "n'ont pas été entendues=n'a pas été entendue|montrent désormais leur=montre désormais son|ne sont pas arrivées=n'est pas arrivée|sont des maillons=est un maillon|sont plus enregistrés=est plus enregistré|sont planifiées=est planifiée|sont déjà écrites=est déjà écrite|attendent=attend|tournent=tourne|montrent=montre|sonnent=sonne|jouent=joue|portent=porte|partent=part|diffèrent=diffère|entrent=entre|" +
      "auraient=aurait|tombent=tombe|gardent=garde|appartiennent=appartient|n'ont=n'a|ont=a" },
    es: { of: "de sus|de las|de los|de", gap: "no|no se|se|que|de la intro", or: "o|o se", v: "pudieron medir=pudo medir|ya no constan=ya no consta|son eslabones=es un eslabón|llevan=lleva|esperan=espera|generan=genera|muestran=muestra|suenan=suena|tocan=toca|siguen=sigue|tienen=tiene|llegaron=llegó|" +
      "necesitarían=necesitaría|ajustaron=ajustó|guardan=guarda|encajan=encaja" },
    it: { of: "dei suoi|delle|dei|di|su", gap: "non|non si|ora|che|dell'intro|dell'intro ora|su \\d+|su \\d+ non", or: "o", v: "sono potuti misurare=è potuto misurare|trovano posto=trova posto|avrebbero=avrebbe|sono più registrate=è più registrata|sono state riportate alla loro lunghezza=è stata riportata alla sua lunghezza|mostrano il loro=mostra il suo|suonano un semitono diverse=suona un semitono diversa|sono finiti=è finito|sono in corso=è in corso|sono anelli=è un anello|aspettano=aspetta|attendono=attende|mostrano=mostra|" +
      "suonano=suona|proseguono=prosegue|conservano=conserva|posano=posa|hanno=ha" },
    pt: { of: "dos|das|de", gap: "não|agora|que|dele|da intro", or: "ou", v: "já não constam=já não consta|foram ouvidas=foi ouvida|são planejadas=é planejada|puderam ser medidos=pôde ser medido|são elos=é um elo|foram ajustados=foi ajustado|esperam=espera|correm=corre|mostram=mostra|soam=soa|tocam=toca|têm=tem|chegaram=chegou|" +
      "seguem=segue|guardam=guarda|precisariam=precisaria|caem=cai" },
    el: { of: "από τις|από τους|από τα|από", gap: "δεν|που|θα|της εισαγωγής", or: "ή", v: "καταγράφονται πια=καταγράφεται πια|δείχνουν πλέον το emoji τους=δείχνει πλέον το emoji του|περιμένουν=περιμένει|τρέχουν=τρέχει|δείχνουν=δείχνει|ακούγονται=ακούγεται|παίζουν=παίζει|έχουν=έχει|διαφέρουν=διαφέρει|συνεχίζουν=συνεχίζει|" +
      "ακούστηκαν=ακούστηκε|μετακινήθηκαν=μετακινήθηκε|μετρήθηκαν=μετρήθηκε|μπήκαν=μπήκε|προστέθηκαν=προστέθηκε|κρατούν=κρατά|εξισώθηκαν=εξισώθηκε|χρειάζονταν=χρειαζόταν|ταιριάζουν=ταιριάζει" },
    he: { of: "מתוך", gap: "לא|בפתיחה", or: "או", v: "מציגים עכשיו את האימוג'י שלהם=מציג עכשיו את האימוג'י שלו|ממתינות=ממתינה|רצות=רצה|ממשיכות=ממשיכה|מציגים=מציג|נשמעים=נשמע|מנגנים=מנגן|נחתו=נחת|שונות מעכשיו=שונה מעכשיו|היו=היה|מתאימים=מתאים|נמצאים=נמצא|נשמעו=נשמעה|יושרו=יושרה|כבר אינם=כבר אינו" }
  };
  var BUILT = {}, RULES = {};
  function build(lang) {
    if (BUILT[lang] !== undefined) return BUILT[lang];
    if (!T[lang]) return (BUILT[lang] = null);
    var idx = Object.create(null);
    T[lang].split("|").forEach(function (row) {
      var eq = row.indexOf("="), fixed = eq > 0;                     // «картах=карте картах картах»: a case of its own, never mended by the word before
      var f = (fixed ? row.slice(eq + 1) : row).split(" ").map(function (w) { return w.replace(/_/g, " "); });
      var r = { one: f[0], few: f.length > 2 ? f[1] : null, many: f.length > 2 ? f[2] : f[1], gen: fixed ? null : f[3] || f[1], fixed: fixed };
      f.forEach(function (w) { if (!idx[w]) idx[w] = r; });
    });
    var words = Object.keys(idx).sort(function (a, b) { return b.length - a.length; }).map(function (w) { return w.replace(/ /g, "[ \\u00a0]"); });
    var v = V[lang], verb = {}, vs = null, both;
    if (v) { (v.v + (v.after ? "|" + v.after : "")).split("|").forEach(function (x) { var e = x.split("="); verb[e[0]] = e[1]; });
      vs = v.v.split("|").map(function (x) { return x.split("=")[0]; }).join("|"); both = vs + (v.after ? "|" + v.after.split("=")[0] : ""); }
    try { return (BUILT[lang] = { idx: idx, verb: verb,
      vre: vs && new RegExp("(?<![\\p{L}\\p{N}_.,:/\\u00d7\\u2013-])(?:(\\d+)[ \\u00a0](?:" + v.of + ")[ \\u00a0])?((?:\\d{1,3}(?:[ \\u00a0\\u202f]\\d{3})+|\\d+))([ \\u00a0](?:" + words.join("|") + ")[ \\u00a0](?:(?:" +
        v.gap + ")[ \\u00a0])?)(" + vs + ")(?:([ \\u00a0](?:" + v.or + ")[ \\u00a0])(" + both + "))?(?![\\p{L}\\p{M}'\u2019-])", "gu"), slav: !!GEN[lang], re: new RegExp("(?<![\\p{L}\\p{N}_.,:/\\u00d7\\u2013-])(\\d{1,3}(?:[ \\u00a0\\u202f]\\d{3})+|\\d+)([ \\u00a0])(" + words.join("|") + ")(?![\\p{L}\\p{M}'\u2019])", "gu"),
      gen: GEN[lang] && new RegExp("^(?:" + GEN[lang] + ")$", "i"), acc: ACC[lang] && new RegExp("^(?:" + ACC[lang] + ")$", "i") }); }
    catch (e) { return (BUILT[lang] = null); }                       // a browser without lookbehind (Safari before 16.4): the words as the catalog has them
  }
  function agree(s, lang) {
    if (typeof s !== "string" || !/\d[ \u00a0]/.test(s)) return s;
    if (lang === "en") {
      if (!/1[ \u00a0]/.test(s)) return s;
      s = s.replace(/(^|[^\w.,:\/\u00d7\u2013-])1 (are|were|have)(?![\w-])/g, function (all, pre, v) { return pre + "1 " + VERB[v]; });
      s = s.replace(THEM, function (all, pre, them, v) { return VERB[v] ? pre + "1" + them + " " + VERB[v] : all; });
      return english(s, ONE, VERB, RE1);
    }
    var L = build(lang);
    if (!L) return s;
    s = s.replace(L.re, function (all, num, sp, w, at) {
      var before = (/([\p{L}'\u2019-]+)[ \u00a0]$/u.exec(s.slice(Math.max(0, at - 24), at)) || [])[1];
      var n = Number(num.replace(/[^\d]/g, "")), word = w.replace(/\u00a0/g, " "), r = L.idx[word], out = word;
      if (!r) return all;
      if (!L.slav) { if (n === 1) out = r.one; else if (n > 1 && word === r.one) out = r.many; }
      else {
        var form = "other";
        try { form = (RULES[lang] || (RULES[lang] = new Intl.PluralRules(lang))).select(n); } catch (e) { return all; }
        var g = !r.fixed && L.gen.test(before || "");
        if (form === "one") {                                       // 1, 21: «1 семпл», «из 1 семпла», «за 1 минуту»; a case the line set itself stays
          if (word !== r.one && word !== r.gen) out = g ? r.gen : r.one;
          else if (g) out = r.gen;
          if (out === r.one && !r.fixed && L.acc.test(before || "") && word.indexOf(" ") < 0) out = out.replace(/а$/, "у").replace(/я$/, "ю");
        } else if (form === "few") { if (!g && word !== r.few) out = r.few; else if (g && word !== r.many) out = r.many; }
        else out = r.many;
      }
      return out === word ? all : all.slice(0, all.length - w.length) + out;
    });
    return L.vre ? s.replace(L.vre, function (all, first, num, mid, v, or, v2, at) {
      var before = (/([\p{L}'\u2019-]+)[ \u00a0]$/u.exec(s.slice(Math.max(0, at - 24), at)) || [])[1], form = "other";
      if (first === undefined && L.slav && L.gen.test(before || "")) return all;      // «из 1 файла»: what follows is not this number's
      try { form = (RULES[lang] || (RULES[lang] = new Intl.PluralRules(lang))).select(Number((first || num).replace(/[^\d]/g, ""))); } catch (e) { return all; }
      if (form !== "one") return all;
      return all.slice(0, all.length - v.length - (or ? or.length + v2.length : 0)) + L.verb[v] + (or ? or + L.verb[v2] : "");
    }) : s;
  }
  function many(s) { return /1[ \u00a0]/.test(s) ? english(s.replace(/(^|[^\w.,:\/×–-])1( of (?:them|these|those)) (is|was|has|goes|does|sits|stays)(?![\w-])/g, function (a, p, t, v) { return p + "1" + t + " " + VMANY[v]; }), MANY, VMANY, REN) : s; }
  window.RuachCount = { agree: agree, many: many, knows: function (lang) { var L = build(lang); return L ? Object.keys(L.idx) : []; } };
})();
