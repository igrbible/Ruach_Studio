## Lecteur <!-- #reader -->

Le Lecteur, la deuxième salle de la barre, juste après le Musicien, fait d'un texte une voix : un chapitre, un livre, une pièce radiophonique, un podcast, une voix sur un clip. Il lit d'une voix constante ou en dialogue à plusieurs, écoute chaque morceau lu et met la prise dans la Bibliothèque comme il y met une chanson.

![Le Lecteur de jour : le texte et sa voix à gauche, les lectures à droite](guide/reader.png "Le Lecteur : le texte, la voix, le moteur, les lectures")

### Ce qu'il fait <!-- #what-it-does -->

**Mode** donne deux façons de lire. **Narration** : une voix lit tout le texte, coupé par **phrases** (des morceaux d'environ deux cents caractères, une ligne vide une pause plus longue) ou par **versets** (une ligne par morceau, sans lire le numéro du verset ni les numéros de Strong) ; avec la voix du moteur lui-même, le premier morceau qui dure 2.5 s devient la référence de tous les suivants, et la voix tient tout le chapitre ; une voix que tu choisis lit chaque morceau d'après son propre extrait. **Dialogue** : une ligne par réplique, écrite `Name: words`, une voix pour chaque locuteur ; une ligne sans nom prolonge la réplique d'avant.

**Lire** lance la lecture. À côté, **Durée** ne lit que les 2, 3 ou 5 premières minutes, pour entendre la voix avant tout le texte, et **Versions** donne jusqu'à quatre lectures d'une seule pression, chacune avec sa propre graine. La lecture attend dans la file comme les autres travaux lourds du labo, sa barre au-dessus du lecteur et ses lignes dans le journal. Sa carte nomme la quantification et le temps restant pendant qu'elle lit ; à la fin, la durée, sa vitesse, ce que Whisper a entendu et le volume.

### Le moteur : Drama 3 <!-- #the-engine-drama-3 -->

Le Lecteur lit avec Fish Audio Drama 3 (35B MoE, 3B actifs) via audio.cpp, à partir de quantifications GGUF dans `models/narrator/drama-3-gguf/` avec leur LICENSE et leur NOTICE à côté ; sans eux le moteur ne se charge pas. Il lit le russe, l'ukrainien, l'hébreu, le grec, l'anglais, l'espagnol, l'italien, le français, le portugais, l'allemand, le japonais et le chinois. Un moteur à toi se branche dans `user/reader/engines/` avec son propre `engine.json` et paraît dans **Moteur** à côté.

### Quantifications et vitesse <!-- #quants-and-their-speed -->

![Le choix de la quantification et la ligne en dessous](guide/reader-tier.png "Quantification : ce qui lit, où, et combien de temps prendra ce texte")

**Quantification** dit quelle quantification lit et où. **Auto · la qualité d'abord** (par défaut) prend Q8_0 partout où il tient : 20 banques d’experts en RAM sur une carte avec 23.6 Go libres, sinon les 40 banques dans la mémoire de la machine sur une carte avec 7.4 Go libres et 40 Go de mémoire libre ; puis Q6_K ; Q4_K seulement là où aucun des deux ne tient (une petite carte, peu de mémoire) et sur une carte Intel. **Auto · la vitesse d'abord** prend Q4_K en premier. Les deux choisissent selon la mémoire libre au lancement ; une quantification nommée dans la liste s’y tient. Q8_0 est le défaut parce qu’à l’oreille il est sorti le plus propre : au test brut du 09.11.2026 aucune prise de Q8_0 n’a été marquée fausse sur 20, une sur 20 pour Q6_K, sept sur 50 pour Q4_K, toutes les marques au même joint d’une phrase. L'installation télécharge Q8_0 (41.1 Go) quand la plus grande carte de la machine a 24 Go ou plus, sinon Q4_K (24.9 Go) ; sur une carte plus petite, Q8_0 se télécharge à côté : `bash tools/narrator-setup.sh --quant Q8_0`. Sans lui, Auto lit avec la quantification présente. La ligne en dessous dit ce qui lirait maintenant et sur quelle carte, une seconde de parole en combien de secondes, et combien de temps prendrait ce texte avec le chargement du modèle.

Mesuré sur une RTX 3090 le 09.11.2026 avec un morceau russe de 27 s. Le RTF est le nombre de secondes pour lire une seconde de parole ; Whisper a bien entendu chaque lettre sauf si la ligne dit autre chose :

| quantification | bancs d'experts en RAM | sur la carte | RAM | RTF | comment c'est mesuré |
|---|---|---|---|---|---|
| Q4_K | 4 | 21.5 GiB | 3 GiB | 0.62 | la carte seule |
| Q6_K | 16 | 21.9 GiB | 11.2 GiB | 1.16 | la carte seule |
| Q8_0 | 20 | 23.0 GiB | 17.3 GiB | 1.37 | la carte seule |
| Q8_0 | 40 | 6.9 GiB | 33.2 GiB | 2.43 | la carte seule |
| Q4_K | 20 | 15.7 GiB | 9.8 GiB | 1.34 | à côté d'un travail de dataset |
| Q6_K | 28, cuda_perf | 13.8 GiB | 18.6 GiB | 1.74 | à côté d'un travail de dataset ; un mot mal entendu |
| Q4_K | 40, cuda_perf | 7.3 GiB | 18.3 GiB | 1.75 | à côté d'un travail de dataset |
| Q6_K | 40, cuda_perf | 7.3 GiB | 26.0 GiB | 2.46 | à côté d'un travail de dataset |
| Q8_0 | le processeur seul | — | 44 GB | 7.0 | le processeur |

Les lignes à côté d'un travail de dataset sont pessimistes : le calcul de la carte et le processeur étaient partagés avec lui, et une carte à soi les lit plus vite. **Q8_0 · 20 bancs d'experts en RAM, 40 sur une carte partagée** s'en tient à Q8_0 : 20 bancs en RAM sur une carte avec 23.6 GB libres ; quand la carte est partagée, les 40 dans la mémoire de la machine ; avec **Auto** comme carte, le processeur en dernier. La première lecture charge le modèle ; sur une carte il reste chargé entre les lectures.

### Sur une Intel Arc ou une autre carte Vulkan <!-- #on-an-intel-arc-or-another-vulkan-card -->

Drama 3 lit sur une carte Intel (Arc) grâce à la compilation Vulkan d’audio.cpp, dans un palier à lui : Q4_K avec 28 de ses 40 banques d’experts dans la mémoire de la machine, environ 11 Go sur la carte et 16 Go de mémoire libre. Mesuré sur une Arc Pro B50 (16 Go) le 12.11.2026 : une seconde de parole en 3.3 s, le chargement du modèle 53 s. Quand la mémoire de la carte manque, le moteur passe quatre banques de plus dans la mémoire de la machine et continue de lire. Sur une carte Intel, Auto ne prend que ce palier, et une quantification prévue pour une autre carte y est refusée par son nom ; Drama 3 ne lit jamais sur le processeur au nom de la carte : quand la carte ne peut pas, la lecture le dit. Le chargeur Vulkan ne voit que le pilote Intel de Mesa, si bien que le rendu logiciel du processeur ne passe jamais pour la carte. Pour l’instant le Lecteur n’envoie Drama 3 à la compilation Vulkan que sur une carte Intel ; la compilation Vulkan d’audio.cpp tourne aussi sur d’autres cartes Vulkan, mais le Lecteur ne les dirige pas encore.

Les paquets du système, une fois (les en-têtes Vulkan, le compilateur de shaders glslc, les en-têtes SPIR-V, les pilotes Vulkan de Mesa et vulkaninfo) :

```
# Debian, Ubuntu
sudo apt install libvulkan-dev glslc spirv-headers mesa-vulkan-drivers vulkan-tools
# Fedora
sudo dnf install vulkan-loader-devel glslc spirv-headers-devel mesa-vulkan-drivers vulkan-tools
# Arch
sudo pacman -S --needed vulkan-icd-loader vulkan-headers shaderc spirv-headers vulkan-intel vulkan-tools
```

Vérifie que le pilote voit la carte : `vulkaninfo --summary` la liste sous Devices avec le pilote de Mesa, comme `deviceName = Intel(R) Arc(tm) Pro B50 Graphics (BMG G21)` et `driverName = Intel open-source Mesa driver`. Une liste avec `llvmpipe` seul veut dire que le pilote manque. `bash tools/narrator-setup.sh --vulkan-check` dit ce qui est là et nomme les paquets qui manquent sur ton système.

Ensuite la compilation : `bash tools/narrator-setup.sh` fait de lui-même la compilation Vulkan sur une machine avec une carte Intel, à côté de l’autre ; `bash tools/narrator-setup.sh --build --vulkan` ne fait qu’elle, dans `build/audio.cpp/build/linux-vulkan-release/`. Il lui faut cmake et un compilateur C++, comme aux autres ; l’installation n’installe jamais un paquet du système, elle le nomme. Mesuré sur Ubuntu 24.04 avec Mesa 25.2 et Linux 7.0 ; les détails sont dans `docs/NARRATOR-VULKAN.md`.

### Notes des quantifications <!-- #grades-of-the-quants -->

La liste « Quantification » colore chaque quantification d’après le test brut du 09.11.2026 : la première lecture de deux morceaux russes de 30 s (l’un avec des balises d’émotion, l’autre simple), cinq graines chacun, l’échantillonnage du Lecteur (temperature 0.8, top_p 0.9), sans relecture ni deuxième graine ; Whisper large-v3 a écouté les mots ajoutés, omis ou remplacés. **Vert**, stable : aucun mot faux dans aucune prise. **Jaune**, moyen : un mot faux dans une prise sur dix ; l’oreille du Lecteur relit un tel morceau. **Rouge**, déconseillé : des erreurs dans deux prises ou plus, ou une grossière ; Auto ne le choisit jamais, et son infobulle comme la carte de la lecture le disent. Toutes les quantifications sur carte sont sorties vertes, les 70 prises propres. L’endroit où les tenseurs sont calculés compte, mais comme compte une graine : la même quantification avec la même graine, ses experts sur la carte ou en RAM (les 20 couches inférieures, centrales ou supérieures), part dès les 40–60 premières ms vers une autre lecture, tandis qu’une reprise sur la même répartition est identique au bit près. Une graine montre une route parmi beaucoup : le mot après « глубоко » dans le jeu à l’aveugle du 09.11 (toutes ses prises sur une graine) est une insertion voisée de 0.7–1 s, pas un souffle.

| quantification | bancs d’experts en RAM | prises avec un mot faux | note |
|---|---|---|---|
| Q4_K | 40 | 0 / 10 | vert |
| Q6_K | 40 | 0 / 10 | vert |
| Q8_0 | 40 | 0 / 10 | vert |
| Q4_K | 20 · inférieures | 0 / 10 | vert |
| Q4_K | 20 · centrales | 0 / 10 | vert |
| Q4_K | 20 · supérieures | 0 / 10 | vert |
| Q4_K | 40 · temperature 1.0 | 0 / 10 | vert |
| Q4_K | le processeur seul | 0 / 10 | vert |

### Texte, voix et émotions <!-- #text-voices-and-emotions -->

**Voix du lecteur** : la voix du moteur lui-même, tenue depuis le premier morceau ; l'une des vingt-cinq voix de série du Studio, premières dans la liste et groupées en voix d'hommes et de femmes, graves, moyennes et aiguës ; une voix que tu construis dans le **Constructeur de voix…** à partir d'une description en mots (il crée deux à quatre candidates, tu gardes celle qui te plaît) ; ou **Ta propre voix…**, un court extrait d'une voix que le moteur suit, pris seulement sous l'avertissement rouge et avec le consentement coché (cloner une voix sans le consentement de son propriétaire est un délit dans bien des pays, et la responsabilité est la tienne). Les voix de série ont été créées par Drama 3 lui-même, une pour chacune de ses langues. La hauteur de chaque morceau est mesurée à la lecture ; un morceau dont la voix est passée à l'autre genre est relu avec une autre graine.

**Une voix pour chaque paragraphe.** Dans une narration, une petite puce ↳ se tient dans la marge près de la première ligne de chaque paragraphe : un clic choisit la voix qui lit ce paragraphe (une de tes voix, un groupe, ou de nouveau la voix au-dessus du texte), et les paragraphes suivants la gardent jusqu'à ce que l'un d'eux en reçoive une autre ; une fine bande de la couleur de cette voix les longe. Le texte lui-même reste propre, et les voix suivent leurs paragraphes quand tu le modifies ; un dialogue a plutôt une voix par personnage, et une lecture par versets aucune.

**Les humeurs d’une voix** (2.2.0, expérimental ; Moteur → Par défaut → *DAW : fonctions à venir*, éteint tant que tu ne l’allumes pas). Sous une voix à toi ou une voix faite se tiennent ses humeurs : **calme** est son propre clip, **ému** et **ferme** un échantillon chacun, que **＋** prend d’un enregistrement ou d’une lecture de cette salle (une phrase que la voix a lue avec le tag de cette humeur, par exemple), coupé et gardé sur ta parole de consentement. Un clic sur le nom d’une humeur met `[mood:moved]` au début du paragraphe du curseur : ce paragraphe et les suivants se lisent avec cet échantillon jusqu’à un autre tag d’humeur, et `[mood:calm]` revient au propre clip de la voix ; dans un dialogue chaque personnage garde la sienne. Un tag à l’intérieur d’un paragraphe compte à partir de sa place, un paragraphe confié à une autre voix garde l’humeur de cette voix, et les parties d’un livre portent l’humeur au-delà de `[split]` ; une humeur que le Studio ne connaît pas est retirée, et la note de la prise la nomme. Le tag est celui du Studio et n’atteint jamais le moteur ; une voix sans échantillon de l’humeur lit avec son propre clip, et la note de la prise le dit. Sans tag, ou l’interrupteur éteint, la voix lit comme avant.

Les émotions et les sons vont entre crochets, comme Drama 3 les lit : `[calm]`, `[sad]`, `[whispering]`, `[pause]`, `[laughs]`. **Palette de balises** les insère : une émotion, un tempo ou un style au début de sa phrase, une pause ou un son au curseur. **Lire les balises en ligne** est activé par défaut dans un dialogue et coupé dans une narration, où l'on veut une lecture de livre propre. **Style** donne à toute la lecture un crochet à elle, comme `calm, warm, unhurried narration`.

### Accents toniques et l'aigu <!-- #stresses-and-the-acute -->

**Placer les accents** marque les voyelles accentuées avant que le moteur ne lise : tes propres marques restent comme écrites (l'aigu, U+0301, comme dans `звени́т`), puis ton **Dictionnaire des accents**, puis le grand dictionnaire de la langue, là où il y en a un : ceux de l'ukrainien, du russe et du biélorusse viennent avec le Studio (pour l'ukrainien celui de lang-uk, tiré des « Словники України » de l'ULIF ; pour le russe le Dictionnaire grammatical d'A. A. Zaliznyak, déplié à partir des données de gramdict, CC BY-NC 4.0 : libre pour un usage non commercial ; pour le biélorusse celui de GrammarDB, CC BY-SA 4.0), et pour toute autre langue tu branches le tien (`docs/NARRATOR-DICTIONARIES.md`) ; un mot à deux accents est laissé à son contexte. **Vérifier les accents** montre le texte tel que le moteur le lira. Un mot mal lu dans une prise : **Corriger** sur sa lecture, choisis son morceau, place l'accent, **Retenir l'accent dans le dictionnaire** et **Relire le morceau**.

**Drama 3 ne suit pas toujours une marque d’accent.** Lors des tests à l’aveugle du 13.11, il a lu les homographes à sa façon quelle que soit la notation (за́мок/замо́к, мука́/му́ка en russe : sans marque, la majuscule, la majuscule avec l’aigu, l’aigu seul, la majuscule sur l’autre voyelle), et il a dit « втОрая » et « руАх » avec « втора́я » et « Ру́ах » sous les yeux. Là où l’accent compte, dis le mot autrement ; **Vérifier les accents** le signale au-dessus des homographes quand Drama 3 lit.

### La carte des glyphes LCV <!-- #the-lcv-glyph-map -->

**Lire les lettres LCV selon la carte des glyphes** change les lettres propres à la LCV (Ѓ, Ђ, Љ, ѵ, Ѳ et les autres) en ce que le moteur lit, selon les règles de la carte des glyphes : avec une règle pour ѓ, `Авраѓа́ма` se lit `Авраהа́ма`. **Carte des glyphes LCV** sous le dictionnaire ouvre la carte. Le Studio n'apporte aucune règle : écris les tiennes, une par ligne (son genre, ce qui est remplacé, ce que cela devient, une note), et **Enregistrer** les garde dans `user/reader/glyphs.map.tsv`, appliquées dès lors ; tant qu'il n'y a pas de carte, une lecture avec l'interrupteur allumé est refusée. L'interrupteur est coupé par défaut.

### L'oreille et le volume <!-- #the-ear-and-the-loudness -->

**Écouter chaque morceau (Whisper)**, activé par défaut : Whisper large-v3 sur le processeur écoute chaque morceau pendant que le moteur lit le suivant. Un morceau où il entend un mot ajouté, omis ou remplacé, ou dont les lettres s’écartent du texte de 12 % ou plus (une répétition, un saut, un marmonnement), est relu avec une autre graine, jusqu’à trois lectures, et la plus proche du texte est gardée. La carte de la lecture dit quels morceaux ont été relus et pourquoi, le mot avec son instant dans la prise. La prise est assemblée à −16 LUFS, comme les podcasts, ses crêtes jamais au-delà de −1 dBFS. Une oreille qui n'a pas pu se charger est dite dans la lecture et dans la note de la prise, jamais prise pour une lecture propre. Éteint, le moteur lit sans écouter : aucun morceau n’est relu pour ses mots, aucune lettre n’est comptée, et la carte de la lecture comme la note de la prise disent « Whisper éteint », jamais une lecture propre. **Vérifier avec Whisper** sur une lecture finie, ou dans le menu d’une prise du Lecteur dans la Bibliothèque, écoute une prise après coup : la prise telle qu’elle sonne est coupée là où se trouve chaque morceau et écoutée face aux mots que le moteur devait lire ; les lettres fausses et chaque mot signalé, avec son temps dans la prise, vont dans la note de la prise et dans `whisper-check.json` à côté d’elle. Son audio n’est pas touché.

### Depuis un enregistrement <!-- #from-a-recording -->

**Depuis un enregistrement** prend une conférence ou un stream (WAV, FLAC, OGG, MP3 ou la note vocale d'un téléphone : M4A, AAC, 3GP, AMR ; jusqu'à 200 Mo ; enregistre d'abord le son d'une vidéo dans l'un de ces formats), et **Transcrire** l'écoute avec Whisper : les mots avec leurs temps et un texte en paragraphes à ses pauses. **Nettoyer avec le modèle de l'Écrivain** corrige ce que Whisper a mal entendu, la ponctuation et les majuscules, en gardant chaque mot et son ordre ; **Dans le texte** le met dans le texte du Lecteur, en dialogue quand ses lignes sont `Name: words`.

### Licences <!-- #licences -->

Drama 3 est sous la Fish Audio Community License v1.0 : libre pour la recherche et l'usage non commercial, et pour l'usage commercial tant que le revenu annuel reste sous USD 500,000. Elle n'autorise ni service hébergé de TTS ou de clonage de voix pour autrui, ni voix d'une personne réelle clonée sans consentement, ni l'usage de ce qu'il produit pour entraîner ou distiller un autre modèle ; son filigrane reste dans le son. Chaque prise qu'il lit porte **Built with Fish Audio** dans le résultat de sa lecture, dans l'éditeur de la prise et dans sa note de la Bibliothèque. Chaque prise du Lecteur est marquée jamais pour l'entraînement : son fichier porte la marque, l'Entraîneur refuse un dossier qui la contient et les cuisines des datasets la laissent de côté.

### Une lecture en six étapes <!-- #a-reading-in-six-steps -->

1. Colle le texte, ou apporte-le **Depuis un enregistrement**.
2. Choisis **Mode** : **Narration** pour un livre, **Dialogue** pour des voix.
3. Choisis la **Voix du lecteur** ; dans un dialogue, une pour chaque locuteur.
4. Laisse **Placer les accents** activé ; pour la LCV, ajoute **Lire les lettres LCV selon la carte des glyphes**.
5. Regarde **Quantification** et la ligne en dessous : la quantification, la carte, le temps que ça prendra.
6. **Lire**, puis écoute la prise ; un morceau raté passe par **Corriger**.
