// HERESY 1091 (Viktor, 02.10.2026): which card does what, and synthesis kept off a card that is training.
// Engine → GPUs: every card with its memory and what runs on it now; the Studio on one card (start.sh takes it
// at its next start: a button restarts it when it is idle), training on the cards given to it, the lab's other
// jobs (listener, Whisper, stems, remaster, upscale) on theirs. Saved in user/gpus.json by the lab.
// guard(): before a synthesis, asked of the lab; while a run trains on the Studio's own card the synthesis
// waits, and the page says why and what to do instead.
(function () {
  "use strict";

  var state = { data: null, hooks: null };
  function $(id) { return document.getElementById(id); }
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  function gb(mb) { return (mb / 1024).toFixed(1) + " GB"; }
  // HERESY 2029: a card by the name the page shows it by: GPU0 for CUDA, XPU0 for the first Intel card (its index 100; HERESY 2733: was Arc0)
  function cardName(i) { return window.HeresyProc ? window.HeresyProc.short(i) : i >= 100 ? "XPU" + (i - 100) : "GPU" + i; }
  var ARC_TIP = "Training and the lab's jobs run PyTorch on a CUDA card; an Intel card runs the Studio's engine (beta)";
  // HERESY 3114 (Viktor 29.11.2026: «По Vulkan GPUs не проеби аналог nvidia-smi для наших мониторов видео ресурсов и подобного»): the cards the
  // lab reads besides nvidia-smi and the Arc's reader (an AMD card, any card on Windows, the engine's Vulkan GPU), where no NVIDIA card answers or
  // the engine runs on Vulkan: each with its memory, who holds it, its live row; the Studio's own when the engine computes there
  var OTHER_TIP = "The Vulkan engine (beta) picks its GPU itself; training and the lab's jobs run PyTorch on an NVIDIA card (CUDA)";
  var OTHERS_HINT = "No NVIDIA card here: the songs run on the Vulkan engine (beta); training and the lab's jobs need an NVIDIA card (CUDA).";
  var SOURCES = { amdgpu: "read from amdgpu (sysfs)", wddm: "read from Windows' GPU counters", engine: "read from the engine's memory report" };
  function otherRow(c) {
    var lab = (window.HeresyGpuLabel ? window.HeresyGpuLabel(c.index, c.name) : "GPU" + (c.index - 200) + " · " + c.name).split(" · ");
    var used = c.used_mb != null ? tr("{0} GB in use").split("{0}").join((c.used_mb / 1024).toFixed(1)) : "";
    var held = (c.procs || []).map(function (p) { return p[1] + " " + gb(p[2]); }).join(" · ");
    var now = [c.engine ? tr("the Studio, on Vulkan") : "", used].filter(Boolean).join(" · ");
    var no = '<td class="row-hint gpu-arc-no" data-tip="' + esc(tr(OTHER_TIP)) + '">—</td>';
    return '<tr class="gpu-arc gpu-other' + (c.engine ? " is-studio" : "") + '"><td><b>' + esc(lab[0]) + '</b> <span class="row-hint">' + esc(lab.slice(1).join(" · ")) +
      (c.total_mb ? " · " + gb(c.total_mb) : "") + "</span></td>" + no + no + no +
      '<td class="gpu-limit"></td><td class="mono"' + (held ? ' data-tip="' + esc(tr("Held by: {0}").split("{0}").join(held)) + '"' : "") + ">" + esc(now) + "</td>" +
      '<td class="row-hint">' + esc(tr(SOURCES[c.source] || "")) + "</td></tr>" +
      '<tr class="gpu-live-row"><td colspan="7"><div class="gpu-live" data-gpu="' + c.index + '"></div></td></tr>';
  }
  function lab(path, body) {
    var opt = body === undefined ? {} : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) };
    return fetch("/lab" + path, opt).then(function (r) { return r.json().then(function (b) { if (!r.ok && r.status !== 202) throw new Error(b.error || r.status); return b; }); });
  }
  function toast(t, kind) { if (state.hooks) state.hooks.toast(t, kind); }
  // HERESY 1294: a card's VRAM limit, a slider in half gigabytes from 4 GB to the card's own size (its size: no limit); kept in
  // MiB with the roles (user/gpus.json "limits"); the Studio card's is the budget Compute's Auto plans for
  function maxGb(c) { return Math.floor(c.total_mb / 512) / 2; }
  function limitOf(r, i) { var mb = r && r.limits ? r.limits[String(i)] : 0; return mb ? mb / 1024 : 0; }
  function limitText(v, top) { return v >= top ? tr("no limit") + " · " + top.toFixed(1) + " GB" : v.toFixed(1) + " " + tr("of") + " " + top.toFixed(1) + " GB"; }
  function limitCell(c, r) {
    var top = maxGb(c), v = Math.min(top, limitOf(r, c.index) || top);
    return '<input type="range" class="gpu-limit-range" data-limit="' + c.index + '" min="4" max="' + top + '" step="0.5" value="' + v + '" aria-label="VRAM limit of ' + cardName(c.index) + '" />' +
      '<span class="gpu-limit-v mono" data-limit-v="' + c.index + '">' + esc(limitText(v, top)) + "</span>";
  }
  function paintLimit(x) {
    var v = $("gpuRoles").querySelector('[data-limit-v="' + x.dataset.limit + '"]');
    if (v) v.textContent = limitText(+x.value, +x.max);
  }
  function studioLimitGib() { var d = state.data; return d && d.roles ? limitOf(d.roles, d.roles.studio) : 0; }
  // HERESY 1166: the hint's sentences translated each, and again when the language changes
  function tr(s) { return window.RuachI18n ? window.RuachI18n.t(s) : s; }
  window.addEventListener("ruach-lang", function () { if (state.data) { hint(); paintEngine(); } });   // HERESY 3109: the engine's row too
  // HERESY 3109 (issue #19; Viktor 28.11.2026: «Можем как бета поддержку закоммитить в main и пусть чел потестит для следующего среза»):
  // Engine → GPUs → Compute engine: Auto, CUDA, SYCL, Vulkan (beta) or the processor alone, saved by itself in user/gpus.json («engine»,
  // lab/gpu_roles.save_engine: a machine with no CUDA card has no roles to save) and taken by start.sh and launcher/start.py at the Studio's
  // next start (lab/engine_kind.py). Only the engines this install has are offered (the lab's «engines»); a lab older than this one names
  // none, and the row stays away. The words in thirteen languages are this file's own, given to RuachI18n keyed by their English.
  var LANGS = ["en", "ru", "uk", "be", "el", "es", "it", "fr", "pt", "de", "ja", "zh", "he"];
  var W = {
    head: ["Compute engine", "Вычислительный движок", "Обчислювальний рушій", "Вылічальны рухавік", "Μηχανή υπολογισμού", "Motor de cálculo",
      "Motore di calcolo", "Moteur de calcul", "Motor de cálculo", "Rechen-Engine", "計算エンジン", "计算引擎", "מנוע חישוב"],
    tip: ["Which engine computes the songs. Auto: CUDA on an NVIDIA card, SYCL on an Intel Arc given the Studio, else Vulkan (beta) where a Vulkan GPU answers, else the processor. The Studio takes it at its next start.",
      "Какой движок считает песни. Авто: CUDA на карте NVIDIA, SYCL на Intel Arc, отданной Студии, иначе Vulkan (бета), где отвечает GPU с Vulkan, иначе процессор. Студия берёт выбор при следующем запуске.",
      "Який рушій рахує пісні. Авто: CUDA на картці NVIDIA, SYCL на Intel Arc, відданій Студії, інакше Vulkan (бета), де відповідає GPU з Vulkan, інакше процесор. Студія бере вибір під час наступного запуску.",
      "Які рухавік лічыць песні. Аўта: CUDA на карце NVIDIA, SYCL на Intel Arc, аддадзенай Студыі, інакш Vulkan (бэта), дзе адказвае GPU з Vulkan, інакш працэсар. Студыя бярэ выбар пры наступным запуску.",
      "Ποια μηχανή υπολογίζει τα τραγούδια. Αυτόματα: CUDA σε κάρτα NVIDIA, SYCL σε Intel Arc που δόθηκε στο Studio, αλλιώς Vulkan (beta) όπου απαντά μια GPU με Vulkan, αλλιώς ο επεξεργαστής. Το Studio το παίρνει στην επόμενη εκκίνησή του.",
      "Qué motor calcula las canciones. Auto: CUDA en una tarjeta NVIDIA, SYCL en una Intel Arc dada al Studio, si no Vulkan (beta) donde responde una GPU con Vulkan, si no el procesador. El Studio lo toma en su próximo arranque.",
      "Quale motore calcola le canzoni. Auto: CUDA su una scheda NVIDIA, SYCL su una Intel Arc data allo Studio, altrimenti Vulkan (beta) dove risponde una GPU con Vulkan, altrimenti il processore. Lo Studio lo prende al prossimo avvio.",
      "Quel moteur calcule les chansons. Auto : CUDA sur une carte NVIDIA, SYCL sur une Intel Arc donnée au Studio, sinon Vulkan (bêta) là où répond un GPU Vulkan, sinon le processeur. Le Studio le prend à son prochain démarrage.",
      "Qual motor calcula as músicas. Auto: CUDA numa placa NVIDIA, SYCL numa Intel Arc dada ao Studio, senão Vulkan (beta) onde responde uma GPU com Vulkan, senão o processador. O Studio o adota no próximo início.",
      "Welche Engine die Songs berechnet. Auto: CUDA auf einer NVIDIA-Karte, SYCL auf einer dem Studio gegebenen Intel Arc, sonst Vulkan (Beta), wo eine Vulkan-GPU antwortet, sonst der Prozessor. Das Studio übernimmt es beim nächsten Start.",
      "曲を計算するエンジン。自動: NVIDIA カードなら CUDA、Studio に割り当てた Intel Arc なら SYCL、そうでなければ Vulkan GPU が応答する所で Vulkan (ベータ)、それもなければプロセッサー。Studio は次の起動時に反映します。",
      "由哪个引擎计算歌曲。自动:NVIDIA 显卡用 CUDA,分配给 Studio 的 Intel Arc 用 SYCL,否则在有 Vulkan GPU 应答时用 Vulkan(测试版),再否则用处理器。Studio 在下次启动时采用。",
      "איזה מנוע מחשב את השירים. אוטומטי: CUDA בכרטיס NVIDIA, ‏SYCL ב-Intel Arc שניתן ל-Studio, אחרת Vulkan (בטא) היכן ש-GPU עם Vulkan עונה, אחרת המעבד. ה-Studio מאמץ זאת בהפעלה הבאה."],
    cuda: ["CUDA (NVIDIA)", "CUDA (NVIDIA)", "CUDA (NVIDIA)", "CUDA (NVIDIA)", "CUDA (NVIDIA)", "CUDA (NVIDIA)", "CUDA (NVIDIA)", "CUDA (NVIDIA)",
      "CUDA (NVIDIA)", "CUDA (NVIDIA)", "CUDA (NVIDIA)", "CUDA (NVIDIA)", "CUDA (NVIDIA)"],
    sycl: ["SYCL (Intel Arc, beta)", "SYCL (Intel Arc, бета)", "SYCL (Intel Arc, бета)", "SYCL (Intel Arc, бэта)", "SYCL (Intel Arc, beta)",
      "SYCL (Intel Arc, beta)", "SYCL (Intel Arc, beta)", "SYCL (Intel Arc, bêta)", "SYCL (Intel Arc, beta)", "SYCL (Intel Arc, Beta)",
      "SYCL (Intel Arc、ベータ)", "SYCL(Intel Arc,测试版)", "SYCL (Intel Arc, בטא)"],
    vulkan: ["Vulkan (AMD and other GPUs, beta)", "Vulkan (AMD и другие GPU, бета)", "Vulkan (AMD та інші GPU, бета)", "Vulkan (AMD і іншыя GPU, бэта)",
      "Vulkan (AMD και άλλες GPU, beta)", "Vulkan (AMD y otras GPU, beta)", "Vulkan (AMD e altre GPU, beta)", "Vulkan (AMD et autres GPU, bêta)",
      "Vulkan (AMD e outras GPUs, beta)", "Vulkan (AMD und andere GPUs, Beta)", "Vulkan (AMD ほかの GPU、ベータ)", "Vulkan(AMD 及其他 GPU,测试版)",
      "Vulkan (AMD ו-GPU אחרים, בטא)"],
    cpu: ["Processor only", "Только процессор", "Лише процесор", "Толькі працэсар", "Μόνο ο επεξεργαστής", "Solo el procesador", "Solo il processore",
      "Processeur seul", "Só o processador", "Nur der Prozessor", "プロセッサーのみ", "仅处理器", "המעבד בלבד"],
    now: ["running now", "сейчас идёт", "зараз іде", "цяпер ідзе", "τρέχει τώρα", "en marcha ahora", "in funzione ora", "en marche", "rodando agora",
      "läuft jetzt", "現在の実行", "当前运行", "רץ עכשיו"],
    missing: ["not here: Auto instead", "здесь нет: вместо него Авто", "тут немає: натомість Авто", "тут няма: замест яго Аўта", "δεν υπάρχει εδώ: Αυτόματα αντί γι' αυτό",
      "no está aquí: Auto en su lugar", "non c'è: Auto al suo posto", "absent ici : Auto à la place", "não está aqui: Auto no lugar", "nicht vorhanden: stattdessen Auto",
      "ここにはありません: 代わりに自動", "此处没有:改用自动", "לא קיים כאן: אוטומטי במקומו"],
    saved: ["Saved: the Studio starts on {0} at its next start", "Сохранено: Студия запустится на {0} при следующем старте",
      "Збережено: Студія запуститься на {0} під час наступного старту", "Захавана: Студыя запусціцца на {0} пры наступным старце",
      "Αποθηκεύτηκε: το Studio ξεκινά με {0} στην επόμενη εκκίνηση", "Guardado: el Studio arranca con {0} en su próximo inicio",
      "Salvato: lo Studio parte con {0} al prossimo avvio", "Enregistré : le Studio démarre avec {0} au prochain démarrage",
      "Salvo: o Studio inicia com {0} no próximo início", "Gespeichert: Das Studio startet beim nächsten Start mit {0}",
      "保存しました: Studio は次の起動で {0} を使います", "已保存:Studio 下次启动时使用 {0}", "נשמר: ה-Studio יופעל עם {0} בהפעלה הבאה"],
    restartQ: ["Restart the Studio on {0} now?", "Перезапустить Студию на {0} сейчас?", "Перезапустити Студію на {0} зараз?", "Перазапусціць Студыю на {0} зараз?",
      "Επανεκκίνηση του Studio με {0} τώρα;", "¿Reiniciar el Studio con {0} ahora?", "Riavviare lo Studio con {0} ora?", "Redémarrer le Studio avec {0} maintenant ?",
      "Reiniciar o Studio com {0} agora?", "Das Studio jetzt mit {0} neu starten?", "Studio を今すぐ {0} で再起動しますか?", "现在用 {0} 重启 Studio?",
      "להפעיל מחדש את ה-Studio עם {0} עכשיו?"],
    restartBody: ["The models load again at the next song; the page reconnects by itself.", "Модели загрузятся заново к следующей песне; страница переподключится сама.",
      "Моделі завантажаться знову до наступної пісні; сторінка перепідключиться сама.", "Мадэлі загрузяцца нанова да наступнай песні; старонка перападключыцца сама.",
      "Τα μοντέλα φορτώνονται ξανά στο επόμενο τραγούδι· η σελίδα επανασυνδέεται μόνη της.", "Los modelos se cargan de nuevo en la próxima canción; la página se reconecta sola.",
      "I modelli si ricaricano alla prossima canzone; la pagina si riconnette da sola.", "Les modèles se rechargent à la prochaine chanson ; la page se reconnecte seule.",
      "Os modelos carregam de novo na próxima música; a página se reconecta sozinha.", "Die Modelle laden beim nächsten Song neu; die Seite verbindet sich selbst wieder.",
      "モデルは次の曲で読み込み直されます。ページは自動で再接続します。", "模型会在下一首歌时重新加载;页面会自动重新连接。", "המודלים נטענים מחדש בשיר הבא; הדף מתחבר מחדש מעצמו."],
    restarting: ["The Studio restarts on {0}…", "Студия перезапускается на {0}…", "Студія перезапускається на {0}…", "Студыя перазапускаецца на {0}…",
      "Το Studio επανεκκινείται με {0}…", "El Studio se reinicia con {0}…", "Lo Studio si riavvia con {0}…", "Le Studio redémarre avec {0}…",
      "O Studio reinicia com {0}…", "Das Studio startet mit {0} neu…", "Studio を {0} で再起動しています…", "Studio 正在用 {0} 重启…", "ה-Studio מופעל מחדש עם {0}…"],
    back: ["The Studio is back on {0}", "Студия снова работает на {0}", "Студія знову на {0}", "Студыя зноў на {0}", "Το Studio επέστρεψε με {0}",
      "El Studio ha vuelto con {0}", "Lo Studio è tornato con {0}", "Le Studio est revenu avec {0}", "O Studio voltou com {0}", "Das Studio ist mit {0} zurück",
      "Studio が {0} で戻りました", "Studio 已用 {0} 恢复", "ה-Studio חזר עם {0}"],
    noService: ["Saved. The Studio is not a service here: restart it from its icon in the notification area, or stop it and start it again",
      "Сохранено. Студия здесь не служба: перезапусти её из значка в области уведомлений или останови и запусти снова",
      "Збережено. Студія тут не служба: перезапусти її зі значка в області сповіщень або зупини й запусти знову",
      "Захавана. Студыя тут не служба: перазапусці яе са значка ў вобласці апавяшчэнняў або спыні і запусці зноў",
      "Αποθηκεύτηκε. Το Studio δεν είναι υπηρεσία εδώ: κάνε επανεκκίνηση από το εικονίδιό του στην περιοχή ειδοποιήσεων ή σταμάτησέ το και ξεκίνησέ το ξανά",
      "Guardado. El Studio no es un servicio aquí: reinícialo desde su icono en el área de notificaciones, o detenlo y vuelve a iniciarlo",
      "Salvato. Qui lo Studio non è un servizio: riavvialo dalla sua icona nell'area di notifica, oppure fermalo e riavvialo",
      "Enregistré. Le Studio n'est pas un service ici : redémarre-le depuis son icône dans la zone de notification, ou arrête-le et relance-le",
      "Salvo. Aqui o Studio não é um serviço: reinicie-o pelo ícone na área de notificação, ou pare e inicie de novo",
      "Gespeichert. Das Studio ist hier kein Dienst: Starte es über sein Symbol im Infobereich neu, oder beende es und starte es wieder",
      "保存しました。ここでは Studio はサービスではありません: 通知領域のアイコンから再起動するか、停止してもう一度起動してください",
      "已保存。此处 Studio 不是服务:请从通知区域的图标重启它,或停止后再启动",
      "נשמר. ה-Studio אינו שירות כאן: הפעל אותו מחדש מהסמל שלו באזור ההודעות, או עצור והפעל שוב"],
    beta: ["Vulkan is a beta. A user has sung with it on an AMD Radeon RX 7900 XTX; how it went on your card (the Tester's report, or the engine's log) to issue #19 helps",
      "Vulkan — бета. Один пользователь уже пел на нём на AMD Radeon RX 7900 XTX; как прошло на твоей карте (отчёт тестировщика или лог движка), напиши в issue #19, это поможет",
      "Vulkan — бета. Один користувач уже співав на ньому на AMD Radeon RX 7900 XTX; як пройшло на твоїй картці (звіт тестувальника або лог рушія), напиши в issue #19, це допоможе",
      "Vulkan — бэта. Адзін карыстальнік ужо спяваў на ім на AMD Radeon RX 7900 XTX; як прайшло на тваёй карце (справаздача тэсціроўшчыка або лог рухавіка), напішы ў issue #19, гэта дапаможа",
      "Το Vulkan είναι beta. Ένας χρήστης έχει ήδη τραγουδήσει με αυτό σε AMD Radeon RX 7900 XTX· πώς πήγε στη δική σου κάρτα (η αναφορά δοκιμαστή ή το αρχείο καταγραφής της μηχανής) στο issue #19 βοηθά",
      "Vulkan es una beta. Un usuario ya ha cantado con ella en una AMD Radeon RX 7900 XTX; cómo fue en tu tarjeta (el informe de pruebas o el registro del motor) en el issue #19 ayuda",
      "Vulkan è una beta. Un utente ci ha già cantato su una AMD Radeon RX 7900 XTX; com'è andata sulla tua scheda (il rapporto del tester o il log del motore) nell'issue #19 aiuta",
      "Vulkan est une bêta. Un utilisateur a déjà chanté avec sur une AMD Radeon RX 7900 XTX ; comment ça s'est passé sur ta carte (le rapport de test ou le journal du moteur) dans l'issue #19 aide",
      "Vulkan é um beta. Um usuário já cantou com ele numa AMD Radeon RX 7900 XTX; como foi na sua placa (o relatório de teste ou o log do motor) na issue #19 ajuda",
      "Vulkan ist eine Beta. Ein Nutzer hat damit schon auf einer AMD Radeon RX 7900 XTX gesungen; wie es auf deiner Karte lief (der Testerbericht oder das Log der Engine) in Issue #19 hilft",
      "Vulkan はベータ版です。あるユーザーが AMD Radeon RX 7900 XTX で歌わせています。あなたのカードでの結果 (テスターレポートまたはエンジンのログ) を issue #19 に送っていただけると助かります",
      "Vulkan 为测试版。已有用户在 AMD Radeon RX 7900 XTX 上用它唱歌;请把你的显卡上的结果(测试报告或引擎日志)发到 issue #19,这很有帮助",
      "Vulkan היא גרסת בטא. משתמש אחד כבר שר איתה על AMD Radeon RX 7900 XTX; איך זה הלך על הכרטיס שלך (דוח הבודק או יומן המנוע) ב-issue #19 עוזר"],
    // HERESY 3540 (Viktor 26.12.2026: «Внедряй все заплаты по AMD, и предусмотри экспериментальный переключатель в движке»): what changes an AMD card's
    // speed or its bits in the Vulkan engine (3525, 3526, 3528), off until turned on; user/gpus.json «amd_new», the starts hand it over as YUE2_AMD_NEW
    amd: ["AMD: new paths (experimental)",
      "AMD: новые пути (экспериментально)",
      "AMD: нові шляхи (експериментально)",
      "AMD: новыя шляхі (эксперыментальна)",
      "AMD: νέες διαδρομές (πειραματικό)",
      "AMD: caminos nuevos (experimental)",
      "AMD: percorsi nuovi (sperimentale)",
      "AMD : nouvelles voies (expérimental)",
      "AMD: novos caminhos (experimental)",
      "AMD: neue Wege (experimentell)",
      "AMD: 新しい経路 (実験的)",
      "AMD:新路径(实验性)",
      "AMD: נתיבים חדשים (ניסיוני)"],
    amdTip: ["What the Vulkan engine can do in an AMD card's own ways: the sound stage's attention laid out and run to suit such a card, the larger matrix kernels of AMD's newer Windows drivers, a BF16 model multiplied as FP16 where the card's matrix units do not take BF16. Experimental: on a Radeon RX 7900 XTX a song with a BF16 model took 296 seconds in place of 545; on other AMD cards nobody has tried it yet, and a seed's song can differ slightly with it. Off, none of this is used; other makers' cards are not touched either way. The Studio takes it at its next start. A report is welcome: the tester's hour (tools/amd-hour) writes one, for issue #19.",
      "Что движок Vulkan умеет по-своему для карты AMD: внимание звуковой стадии уложено и считается так, как удобно такой карте, крупные матричные ядра новых драйверов AMD для Windows, модель BF16 умножается как FP16 там, где матричные блоки карты не берут BF16. Экспериментально: на Radeon RX 7900 XTX песня с моделью BF16 заняла 296 секунд вместо 545, на других картах AMD этого ещё никто не пробовал, и песня с тем же сидом может слегка отличаться. Выключено — ничего из этого не идёт в ход; карт других марок не касается никак. Студия берёт выбор при следующем запуске. Отчёт очень кстати: его пишет час тестировщика (tools/amd-hour), для issue #19.",
      "Що рушій Vulkan уміє по-своєму для картки AMD: увага звукової стадії вкладена й рахується так, як зручно такій картці, великі матричні ядра нових драйверів AMD для Windows, модель BF16 множиться як FP16 там, де матричні блоки картки не беруть BF16. Експериментально: на Radeon RX 7900 XTX пісня з моделлю BF16 зайняла 296 секунд замість 545, на інших картках AMD цього ще ніхто не пробував, і пісня з тим самим сидом може трохи відрізнятися. Вимкнено — нічого з цього не йде в хід; карток інших марок не торкається ніяк. Студія бере вибір під час наступного запуску. Звіт дуже до речі: його пише година тестувальника (tools/amd-hour), для issue #19.",
      "Што рухавік Vulkan умее па-свойму для карты AMD: увага гукавой стадыі ўкладзена і лічыцца так, як зручна такой карце, буйныя матрычныя ядры новых драйвераў AMD для Windows, мадэль BF16 множыцца як FP16 там, дзе матрычныя блокі карты не бяруць BF16. Эксперыментальна: на Radeon RX 7900 XTX песня з мадэллю BF16 заняла 296 секунд замест 545, на іншых картах AMD гэтага яшчэ ніхто не спрабаваў, і песня з тым самым сідам можа крыху адрознівацца. Выключана — нічога з гэтага не ідзе ў ход; карт іншых марак не датычыць ніяк. Студыя бярэ выбар пры наступным запуску. Справаздача вельмі дарэчы: яе піша гадзіна тэсціроўшчыка (tools/amd-hour), для issue #19.",
      "Τι μπορεί να κάνει η μηχανή Vulkan με τον τρόπο μιας κάρτας AMD: η προσοχή του σταδίου ήχου στρώνεται και υπολογίζεται όπως βολεύει μια τέτοια κάρτα, οι μεγαλύτεροι πυρήνες πινάκων των νεότερων οδηγών της AMD για Windows, ένα μοντέλο BF16 πολλαπλασιάζεται ως FP16 όπου οι μονάδες πινάκων της κάρτας δεν δέχονται BF16. Πειραματικό: σε μια Radeon RX 7900 XTX ένα τραγούδι με μοντέλο BF16 πήρε 296 δευτερόλεπτα αντί για 545· σε άλλες κάρτες AMD δεν το έχει δοκιμάσει ακόμη κανείς, και το τραγούδι ενός seed μπορεί να διαφέρει λίγο. Κλειστό, τίποτα από αυτά δεν χρησιμοποιείται· οι κάρτες άλλων κατασκευαστών δεν αλλάζουν σε καμία περίπτωση. Το Studio το παίρνει στην επόμενη εκκίνησή του. Μια αναφορά είναι ευπρόσδεκτη: τη γράφει η ώρα του δοκιμαστή (tools/amd-hour), για το issue #19.",
      "Lo que el motor Vulkan sabe hacer a la manera de una tarjeta AMD: la atención de la etapa de sonido dispuesta y calculada como le conviene a esa tarjeta, los núcleos de matrices más grandes de los controladores nuevos de AMD para Windows, un modelo BF16 multiplicado como FP16 donde las unidades de matrices de la tarjeta no aceptan BF16. Experimental: en una Radeon RX 7900 XTX una canción con un modelo BF16 tardó 296 segundos en vez de 545; en otras tarjetas AMD nadie lo ha probado todavía, y la canción de una semilla puede variar un poco. Apagado, nada de esto se usa; las tarjetas de otras marcas no cambian en ningún caso. El Studio lo toma en su próximo arranque. Un informe es bienvenido: lo escribe la hora del probador (tools/amd-hour), para el issue #19.",
      "Quello che il motore Vulkan sa fare alla maniera di una scheda AMD: l'attenzione dello stadio del suono disposta e calcolata come conviene a una scheda così, i kernel di matrici più grandi dei driver AMD recenti per Windows, un modello BF16 moltiplicato come FP16 dove le unità di matrici della scheda non accettano BF16. Sperimentale: su una Radeon RX 7900 XTX una canzone con un modello BF16 ha richiesto 296 secondi invece di 545; su altre schede AMD nessuno l'ha ancora provato, e la canzone di un seed può cambiare leggermente. Spento, niente di questo viene usato; le schede di altre marche non cambiano in nessun caso. Lo Studio lo prende al prossimo avvio. Un rapporto è benvenuto: lo scrive l'ora del tester (tools/amd-hour), per l'issue #19.",
      "Ce que le moteur Vulkan sait faire à la manière d'une carte AMD : l'attention de l'étape du son disposée et calculée comme il convient à une telle carte, les plus grands noyaux de matrices des pilotes AMD récents pour Windows, un modèle BF16 multiplié en FP16 là où les unités matricielles de la carte ne prennent pas le BF16. Expérimental : sur une Radeon RX 7900 XTX, une chanson avec un modèle BF16 a pris 296 secondes au lieu de 545 ; sur d'autres cartes AMD, personne ne l'a encore essayé, et la chanson d'une graine peut différer légèrement. Désactivé, rien de cela ne sert ; les cartes d'autres marques ne changent dans aucun cas. Le Studio le prend à son prochain démarrage. Un rapport est le bienvenu : l'heure du testeur (tools/amd-hour) l'écrit, pour l'issue #19.",
      "O que o motor Vulkan sabe fazer à maneira de uma placa AMD: a atenção da etapa de som disposta e calculada como convém a uma placa dessas, os núcleos de matrizes maiores dos drivers novos da AMD para Windows, um modelo BF16 multiplicado como FP16 onde as unidades de matrizes da placa não aceitam BF16. Experimental: em uma Radeon RX 7900 XTX, uma música com um modelo BF16 levou 296 segundos em vez de 545; em outras placas AMD ninguém testou ainda, e a música de uma seed pode variar um pouco. Desligado, nada disto é usado; as placas de outras marcas não mudam em nenhum caso. O Studio o adota no próximo início. Um relatório é bem-vindo: a hora do testador (tools/amd-hour) o escreve, para a issue #19.",
      "Was die Vulkan-Engine auf die eigene Art einer AMD-Karte kann: die Attention der Klangstufe so angelegt und gerechnet, wie es einer solchen Karte liegt, die größeren Matrix-Kernel neuerer AMD-Treiber für Windows, ein BF16-Modell als FP16 multipliziert, wo die Matrix-Einheiten der Karte kein BF16 nehmen. Experimentell: Auf einer Radeon RX 7900 XTX brauchte ein Song mit einem BF16-Modell 296 statt 545 Sekunden; auf anderen AMD-Karten hat es noch niemand ausprobiert, und der Song eines Seeds kann damit leicht abweichen. Aus: nichts davon wird benutzt; Karten anderer Hersteller bleiben so oder so unberührt. Das Studio übernimmt es beim nächsten Start. Ein Bericht ist willkommen: Die Stunde des Testers (tools/amd-hour) schreibt ihn, für Issue #19.",
      "Vulkan エンジンが AMD カードに合わせてできること: サウンド段階のアテンションをそのカードに合う並びと幅で計算し、Windows 用の新しい AMD ドライバーの大きな行列カーネルを使い、カードの行列ユニットが BF16 を受け付けない所では BF16 モデルを FP16 として掛け算します。実験的: Radeon RX 7900 XTX では BF16 モデルの一曲が 545 秒から 296 秒になりました。ほかの AMD カードではまだ誰も試していません。同じシードの曲がわずかに変わることがあります。オフならどれも使いません。他社のカードはどちらでも変わりません。Studio は次の起動時に反映します。レポートを歓迎します: テスターの一時間 (tools/amd-hour) が issue #19 用に書き出します。",
      "Vulkan 引擎能为 AMD 显卡采用的专门做法:声音阶段的注意力按这类显卡合适的方式排布和计算,使用 AMD 新版 Windows 驱动的大矩阵内核,在显卡的矩阵单元不接受 BF16 时把 BF16 模型按 FP16 相乘。实验性:在 Radeon RX 7900 XTX 上,用 BF16 模型唱一首歌从 545 秒降到 296 秒,其他 AMD 显卡还没有人试过,同一种子的歌曲可能略有不同。关闭时这些都不使用;其他厂商的显卡无论如何都不受影响。Studio 在下次启动时采用。欢迎提交报告:测试者的一小时(tools/amd-hour)会写好一份,发到 issue #19。",
      "מה שמנוע ה-Vulkan יודע לעשות בדרכו של כרטיס AMD: הקשב של שלב הצליל מסודר ומחושב כפי שנוח לכרטיס כזה, גרעיני המטריצות הגדולים של מנהלי ההתקן החדשים של AMD ל-Windows, ומודל BF16 שמוכפל כ-FP16 היכן שיחידות המטריצה של הכרטיס אינן מקבלות BF16. ניסיוני: על Radeon RX 7900 XTX שיר עם מודל BF16 לקח 296 שניות במקום 545; על כרטיסי AMD אחרים עוד איש לא ניסה זאת, והשיר של אותו seed יכול להיות מעט שונה. כבוי: דבר מזה אינו בשימוש; בכרטיסים של יצרנים אחרים אין שינוי בשום מקרה. ה-Studio מאמץ זאת בהפעלה הבאה. דוח יתקבל בברכה: שעת הבודק (tools/amd-hour) כותבת אותו, עבור issue #19."],
    amdOn: ["Saved: AMD's new paths are on from the Studio's next start",
      "Сохранено: новые пути AMD включены со следующего запуска Студии",
      "Збережено: нові шляхи AMD увімкнено з наступного запуску Студії",
      "Захавана: новыя шляхі AMD уключаны з наступнага запуску Студыі",
      "Αποθηκεύτηκε: οι νέες διαδρομές AMD ισχύουν από την επόμενη εκκίνηση του Studio",
      "Guardado: los caminos nuevos de AMD están activos desde el próximo arranque del Studio",
      "Salvato: i percorsi nuovi AMD sono attivi dal prossimo avvio dello Studio",
      "Enregistré : les nouvelles voies AMD sont actives dès le prochain démarrage du Studio",
      "Salvo: os novos caminhos AMD ficam ligados a partir do próximo início do Studio",
      "Gespeichert: Die neuen AMD-Wege gelten ab dem nächsten Start des Studio",
      "保存しました: AMD の新しい経路は Studio の次の起動から有効です",
      "已保存:AMD 新路径从 Studio 下次启动起开启",
      "נשמר: הנתיבים החדשים של AMD פעילים מההפעלה הבאה של ה-Studio"],
    amdOff: ["Saved: AMD's new paths are off from the Studio's next start",
      "Сохранено: новые пути AMD выключены со следующего запуска Студии",
      "Збережено: нові шляхи AMD вимкнено з наступного запуску Студії",
      "Захавана: новыя шляхі AMD выключаны з наступнага запуску Студыі",
      "Αποθηκεύτηκε: οι νέες διαδρομές AMD είναι κλειστές από την επόμενη εκκίνηση του Studio",
      "Guardado: los caminos nuevos de AMD están apagados desde el próximo arranque del Studio",
      "Salvato: i percorsi nuovi AMD sono spenti dal prossimo avvio dello Studio",
      "Enregistré : les nouvelles voies AMD sont désactivées dès le prochain démarrage du Studio",
      "Salvo: os novos caminhos AMD ficam desligados a partir do próximo início do Studio",
      "Gespeichert: Die neuen AMD-Wege sind ab dem nächsten Start des Studio aus",
      "保存しました: AMD の新しい経路は Studio の次の起動から無効です",
      "已保存:AMD 新路径从 Studio 下次启动起关闭",
      "נשמר: הנתיבים החדשים של AMD כבויים מההפעלה הבאה של ה-Studio"],
    amdWait: ["from the next start",
      "со следующего запуска",
      "з наступного запуску",
      "з наступнага запуску",
      "από την επόμενη εκκίνηση",
      "desde el próximo arranque",
      "dal prossimo avvio",
      "dès le prochain démarrage",
      "a partir do próximo início",
      "ab dem nächsten Start",
      "次の起動から",
      "从下次启动起",
      "מההפעלה הבאה"]
  };
  var I18N = window.RuachI18n;
  if (I18N) {
    LANGS.slice(1).forEach(function (code, k) {
      var t = {};
      Object.keys(W).forEach(function (id) { if (W[id][k + 1] && W[id][k + 1] !== W[id][0]) t[W[id][0]] = W[id][k + 1]; });
      I18N.add(code, t);
    });
  }
  var ENGINE_IDS = ["auto", "cuda", "sycl", "vulkan", "cpu"];
  function engineName(k) { return k === "auto" ? tr("Auto") : W[k] ? tr(W[k][0]) : k === "metal" ? "Metal" : String(k || ""); }
  function engineRow(d) {
    if (!d || !Array.isArray(d.engines)) return "";
    var cur = (d.roles && d.roles.engine) || "auto", have = ["auto"].concat(d.engines);
    if (have.indexOf(cur) < 0) have.push(cur);
    var opts = ENGINE_IDS.filter(function (k) { return have.indexOf(k) >= 0; }).map(function (k) {
      var here = k === "auto" || d.engines.indexOf(k) >= 0;
      return '<option value="' + k + '"' + (k === cur ? " selected" : "") + ">" + esc(engineName(k) + (here ? "" : " · " + tr(W.missing[0]))) + "</option>";
    }).join("");
    var now = d.engine_now ? '<span class="row-hint">' + esc(tr(W.now[0])) + ": " + esc(engineName(d.engine_now)) + "</span>" : "";
    var beta = cur === "vulkan" || d.engine_now === "vulkan" ? '<p class="row-hint">' + esc(tr(W.beta[0])) + "</p>" : "";
    return '<div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin:0 0 10px"><b data-tip="' + esc(tr(W.tip[0])) + '">' + esc(tr(W.head[0])) + "</b>" +
      '<select id="gpuEngine" data-hc-pick="1" aria-label="' + esc(tr(W.head[0])) + '" data-tip="' + esc(tr(W.tip[0])) + '">' + opts + "</select>" + now + "</div>" + amdRow(d, cur) + beta;
  }
  // HERESY 3540: shown where the Studio runs the Vulkan engine or is to run it at its next start; a lab older than this names no amd_new: no row
  function amdRow(d, cur) {
    if (!d.roles || typeof d.roles.amd_new !== "boolean" || (d.engine_now !== "vulkan" && cur !== "vulkan")) return "";
    var on = d.roles.amd_new, waits = on !== !!d.amd_new_now;
    return '<div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin:0 0 10px"><label class="check" data-tip="' + esc(tr(W.amdTip[0])) + '"><input type="checkbox" id="gpuAmdNew"' +
      (on ? " checked" : "") + " /> <span>" + esc(tr(W.amd[0])) + "</span></label>" + (waits ? '<span class="row-hint" id="gpuAmdWait">' + esc(tr(W.amdWait[0])) + "</span>" : "") + "</div>";
  }
  function paintEngine() { var b = $("gpuEngineBox"); if (b && state.data) b.innerHTML = engineRow(state.data); }
  function saveEngine(v) {
    var before = state.data && state.data.roles ? state.data.roles.engine || "auto" : "auto";
    lab("/gpus/engine", { engine: v }).then(function (d) {
      state.data = d;
      var name = engineName(v);
      toast(tr(W.saved[0]).split("{0}").join(name), "good");
      paintEngine();
      if (d.engine_now && v !== before && v !== d.engine_now) restartOn(name);   // already running on it (Auto's pick): nothing to restart
    }).catch(function (e) { toast(e.message, "bad"); paintEngine(); });
  }
  function saveAmdNew(on) {      // HERESY 3540: saved by itself, as the engine is
    lab("/gpus/amd", { on: on }).then(function (d) {
      state.data = d;
      toast(tr(on ? W.amdOn[0] : W.amdOff[0]), "good");
      paintEngine();
      if (d.engine_now === "vulkan" && on !== !!d.amd_new_now) restartOn(engineName("vulkan"));
    }).catch(function (e) { toast(e.message, "bad"); paintEngine(); });
  }
  function restartOn(name) {
    window.HeresyDialog.confirm(tr(W.restartQ[0]).split("{0}").join(name) + "\n\n" + tr(W.restartBody[0]), { ok: tr("Restart") }).then(function (ok) {
      if (!ok) return;
      return lab("/studio/restart", {}).then(function () {
        toast(tr(W.restarting[0]).split("{0}").join(name));
        var tries = 0;
        (function wait() {
          setTimeout(function () {
            fetch("/hardware").then(function (r) { if (!r.ok) throw new Error(); toast(tr(W.back[0]).split("{0}").join(name), "good"); paint(); })
              .catch(function () { if (++tries < 60) wait(); });
          }, 2000);
        })();
      }, function () { toast(tr(W.noService[0])); });
    });
  }

  function paint() {
    var host = $("gpuRoles");
    if (!host) return;
    paintCards(host).then(savePaint);
  }
  function paintCards(host) {
    return lab("/gpus").then(function (d) {
      state.data = d;
      var r = d.roles, studioNow = d.studio_now;
      var eng = '<div id="gpuEngineBox">' + engineRow(d) + "</div>";   // HERESY 3109: the compute engine, with cards or without (an AMD machine has no CUDA card)
      var others = Array.isArray(d.others) ? d.others : [];   // HERESY 3114
      if ((!Array.isArray(d.cards) || !d.cards.length) && others.length) {   // HERESY 3114: an AMD machine (or Windows without NVIDIA): its cards, live
        host.innerHTML = eng + '<table class="gpu-table"><tr><th>card</th><th>studio</th><th>training</th><th>lab jobs</th><th>VRAM limit</th><th>now</th><th>read from</th></tr>' +
          others.map(otherRow).join("") + "</table>";
        hint();
        return;
      }
      if (!Array.isArray(d.cards) || !d.cards.length) { host.innerHTML = eng + '<p class="row-hint">' + esc((d.cards && d.cards.error) || "No card found") + "</p>"; return; }
      host.innerHTML = eng + '<table class="gpu-table"><tr><th>card</th><th data-tip="The card the Studio’s synthesis runs on: one">studio</th>' +
        '<th data-tip="Cards a training run may take">training</th><th data-tip="The listener, Whisper, stems, remaster, upscale">lab jobs</th>' +
        '<th data-tip="The most of the card\u2019s memory the Studio\u2019s work may take, the rest left to what else runs on it (a laptop\u2019s desktop and browser): Compute\u2019s Auto plans the engine\u2019s knobs for the Studio card\u2019s limit, and the lab gives a card a job only when it fits under its limit">VRAM limit</th><th>now</th>' +
        '<th data-tip="What the GPU guard says of the card this moment: open to the Studio\u2019s work, or closed by another program\u2019s service (more than 2 GiB); the desktop\u2019s small ones do not close it">the guard</th></tr>' +
        d.cards.map(function (c) {
          var i = c.index, now = [];
          if (studioNow === i) now.push("the Studio");
          if (d.training[String(i)]) now.push("training " + d.training[String(i)]);
          return "<tr><td><b>GPU" + i + "</b> <span class=\"row-hint\">" + esc(c.name.replace(/^NVIDIA GeForce /, "")) + " · " + gb(c.total_mb) + "</span></td>" +
            '<td><input type="radio" name="gpuStudio" value="' + i + '"' + (r.studio === i ? " checked" : "") + " /></td>" +
            '<td><input type="checkbox" data-role="train" value="' + i + '"' + (r.train.indexOf(i) >= 0 ? " checked" : "") + " /></td>" +
            '<td><input type="checkbox" data-role="jobs" value="' + i + '"' + (r.jobs.indexOf(i) >= 0 ? " checked" : "") + " /></td>" +
            '<td class="gpu-limit">' + limitCell(c, r) + "</td>" +
            '<td class="mono">' + gb(c.total_mb - c.free_mb) + " used" + (now.length ? " · " + esc(now.join(", ")) : "") + "</td>" + guardCell(d.guard, i) + "</tr>" +
            '<tr class="gpu-live-row"><td colspan="7"><div class="gpu-live" data-gpu="' + i + '"></div></td></tr>';   // HERESY 1264: the card live
        }).join("") + (d.arc || []).map(function (c) {   // HERESY 1680: each Intel card; 2029 (Viktor: «Сделай Arc таким же равноправным»): the Studio's card by choice, its VRAM limit
          var i = c.index, on = studioNow === i, lab = (window.HeresyGpuLabel ? window.HeresyGpuLabel(i, c.name) : "XPU" + (i - 100) + " · " + c.name).split(" · ");
          return '<tr class="gpu-arc' + (on ? " is-studio" : "") + '"><td><b>' + esc(lab[0]) + '</b> <span class="row-hint">' + esc(lab.slice(1).join(" · ")) +
            (c.total_mb ? " · " + gb(c.total_mb) : "") + "</span></td>" +
            '<td><input type="radio" name="gpuStudio" value="' + i + '"' + (r.studio === i ? " checked" : "") + " /></td>" +
            '<td class="row-hint gpu-arc-no" data-tip="' + esc(tr(ARC_TIP)) + '">—</td><td class="row-hint gpu-arc-no" data-tip="' + esc(tr(ARC_TIP)) + '">—</td>' +
            '<td class="gpu-limit">' + (c.total_mb ? limitCell(c, r) : "") + "</td>" +
            '<td class="mono">' + (on ? esc(tr("the Studio, on SYCL")) : "") + "</td><td></td></tr>" +
            '<tr class="gpu-live-row"><td colspan="7"><div class="gpu-live" data-gpu="' + i + '"></div></td></tr>';
        }).join("") + others.map(otherRow).join("") + "</table>";   // HERESY 3114: beside the CUDA cards only where the engine runs on Vulkan
      hint();
      migrate(d);
    }).catch(function (e) { host.innerHTML = '<p class="tr-err">The lab does not answer: ' + esc(e.message) + "</p>"; });
  }
  // HERESY 1294: rc4's «Auto within N GB» (kept in the page as «auto:N») becomes the Studio card's limit, once
  function migrate(d) {
    var n = state.hooks && state.hooks.legacy ? state.hooks.legacy() : 0;
    if (!n) return;
    if (limitOf(d.roles, d.roles.studio)) { if (state.hooks.migrated) state.hooks.migrated(); return; }
    var limits = Object.assign({}, d.roles.limits || {});
    limits[String(d.roles.studio)] = Math.round(n * 1024);
    lab("/gpus", { studio: d.roles.studio, train: d.roles.train, jobs: d.roles.jobs, limits: limits }).then(function (d2) {
      state.data = d2;
      if (state.hooks.migrated) state.hooks.migrated();
      if (state.hooks.limits) state.hooks.limits();
      paint();
    }).catch(function (e) { console.warn("the old memory budget could not become a VRAM limit:", e.message); });
  }
  // HERESY 1140: the guard's verdict: open (with what is free, and the desktop's small programs in the tip), or closed
  // and by whom
  function guardCell(guard, i) {
    if (!Array.isArray(guard)) return '<td class="row-hint">' + esc((guard && guard.error) || "not read") + "</td>";
    var g = guard.filter(function (x) { return x.index === i; })[0];
    if (!g) return "<td></td>";
    var small = (g.foreign || []).filter(function (f) { return !f.heavy; });
    var tip = small.length ? "The desktop’s own on it: " + small.map(function (f) { return f.name + " " + f.mb + " MiB"; }).join(", ") : "Nothing of anyone else’s on it";
    if (g.ok) return '<td class="gpu-guard is-open" data-tip="' + esc(tip) + '"><span class="gpu-dot"></span>open · ' + gb(g.free_mb) + " free</td>";
    var heavy = (g.foreign || []).filter(function (f) { return f.heavy; });
    return '<td class="gpu-guard is-closed" data-tip="' + esc(g.why) + '"><span class="gpu-dot"></span>closed: ' +
      esc(heavy.map(function (f) { return f.name + " " + gb(f.mb); }).join(", ")) + "</td>";
  }
  var ROLE_INPUTS = "#gpuRoles input:not(#gpuAmdNew)";      // the cards' roles and limits; HERESY 3540's box is saved by itself and is none of them
  function chosen() {
    var pick = function (role) { return Array.prototype.map.call(document.querySelectorAll('#gpuRoles input[data-role="' + role + '"]:checked'), function (x) { return +x.value; }); };
    var s = document.querySelector('#gpuRoles input[name="gpuStudio"]:checked'), limits = {};
    Array.prototype.forEach.call(document.querySelectorAll("#gpuRoles input[data-limit]"), function (x) {   // HERESY 1294
      if (+x.value < +x.max) limits[x.dataset.limit] = Math.round(+x.value * 1024);
    });
    return { studio: s ? +s.value : 0, train: pick("train"), jobs: pick("jobs"), limits: limits };
  }
  function hint() {
    var d = state.data, c = chosen(), say = [];
    if (!d) return;
    if (!Array.isArray(d.cards) || !d.cards.length) {   // HERESY 3114: no CUDA card, so no roles to give (3109's row and the other cards above)
      $("gpuHint").textContent = Array.isArray(d.others) && d.others.length ? tr(OTHERS_HINT) : "";
      $("gpuRestart").hidden = true;
      return;
    }
    if (c.studio >= 100) say.push("The Studio runs on the XPU (Intel Arc, SYCL, beta): these cards are free for training and the lab's jobs.");   // HERESY 1680 · 2029 · 2733
    else if (c.train.indexOf(c.studio) >= 0) say.push("Training may take GPU" + c.studio + ", the Studio’s card: while it does, synthesis waits.");
    else say.push("Training never takes GPU" + c.studio + ": synthesis and training go on side by side.");
    if (d.studio_now != null && d.studio_now !== d.roles.studio) say.push("Saved: the Studio on " + cardName(d.roles.studio) + "; it still runs on " + cardName(d.studio_now) + " until it restarts.");
    $("gpuHint").textContent = say.map(tr).join(" ");
    var b = $("gpuRestart");
    b.hidden = !(d.studio_now != null && d.studio_now !== d.roles.studio);
    b.textContent = "Restart the Studio on " + cardName(d.roles.studio);   // HERESY 2029: GPU1 or XPU0 (2733)
  }
  var NO_ROLES = "No NVIDIA card is listed here: the roles and limits are theirs, so there is nothing to save";
  function savePaint() {                                  // HERESY 3574: grey with its reason where no card stands (it asked to «give training one card»)
    var b = $("gpuSave"), none = !document.querySelector(ROLE_INPUTS);
    if (!b) return;
    b.disabled = none;
    if (none) b.dataset.tip = NO_ROLES; else delete b.dataset.tip;
  }
  function save() {      // true when the lab took it (HERESY 1166: the Engine page waits on it before it goes)
    var c = chosen();
    if (!c.train.length || !c.jobs.length) { toast("Give training and the lab’s jobs one card at least", "bad"); return Promise.resolve(false); }
    return lab("/gpus", c).then(function (d) {
      state.data = d; hint();
      toast(d.studio_now != null && d.studio_now !== d.roles.studio ? "Saved: the Studio moves to " + cardName(d.roles.studio) + " when it restarts" : "Saved", "good");
      if (state.hooks && state.hooks.limits) state.hooks.limits();     // HERESY 1294: Auto follows the Studio card's limit
      paint();
      return true;
    }).catch(function (e) { toast(e.message, "bad"); return false; });
  }
  // HERESY 1166: the boxes put back as the lab keeps them, at once (a change ignored), then read afresh
  function reset() {
    var r = state.data && state.data.roles;
    if (r) Array.prototype.forEach.call(document.querySelectorAll(ROLE_INPUTS), function (x) {
      if (x.dataset.limit !== undefined) { x.value = Math.min(+x.max, limitOf(r, +x.dataset.limit) || +x.max); paintLimit(x); return; }   // HERESY 1294
      x.checked = x.name === "gpuStudio" ? +x.value === r.studio : (r[x.dataset.role] || []).indexOf(+x.value) >= 0;
    });
    hint();
    paint();
  }
  // HERESY 1166: the roles on the page differ from the ones the lab keeps: a change not saved yet
  function unsaved() {
    var d = state.data;
    if (!d || !d.roles || !document.querySelector(ROLE_INPUTS)) return false;
    var c = chosen(), r = d.roles, same = function (a, b) { return a.slice().sort().join() === (b || []).slice().sort().join(); };
    var lims = function (o) { return Object.keys(o || {}).sort().map(function (k) { return k + ":" + o[k]; }).join(); };   // HERESY 1294
    return c.studio !== r.studio || !same(c.train, r.train) || !same(c.jobs, r.jobs) || lims(c.limits) !== lims(r.limits);
  }
  function restart() {
    var to = state.data && state.data.roles.studio;
    window.HeresyDialog.confirm("Restart the Studio on " + cardName(to) + "?\n\nThe models load again on the new card at the next song; the page reconnects by itself. Nothing is rendering now.", { ok: "Restart" })
      .then(function (ok) {
        if (!ok) return;
        return lab("/studio/restart", {}).then(function () {
          toast("The Studio restarts on " + cardName(to) + "…");
          var tries = 0;
          (function wait() {
            setTimeout(function () {
              fetch("/hardware").then(function (r) { if (!r.ok) throw new Error(); toast("The Studio is back on " + cardName(to), "good"); paint(); })
                .catch(function () { if (++tries < 60) wait(); });
            }, 2000);
          })();
        });
      }).catch(function (e) { toast(e.message, "bad"); });
  }

  // before a synthesis: true when it may start. A lab that does not answer does not block the Studio (it cannot
  // know), and says so in the console only.
  function guard() {
    return lab("/gpus").then(function (d) {
      if (!d.studio_training) return true;
      var g = d.studio_now != null ? d.studio_now : d.roles.studio;
      return window.HeresyDialog.confirm(cardName(g) + " is training " + d.studio_training + "\n\nIt is the Studio’s own card: a synthesis now would fight the training for its memory, and one of them would fail. " +
        "The synthesis waits until the run ends, or until you stop it (Train). To create while training, give training another card: Engine → GPUs.",
        { ok: "Open Train", cancel: "Wait" }).then(function (go) {
        if (go) { var t = document.querySelector('.topbar [data-tab="train"]'); if (t) t.click(); }
        return false;
      });
    }).catch(function (e) { console.warn("the GPU guard could not ask the lab:", e.message); return true; });
  }

  function init(hooks) {
    state.hooks = hooks || null;
    if (!$("gpuRoles")) return;
    $("gpuSave").addEventListener("click", save);
    $("gpuRestart").addEventListener("click", restart);
    $("gpuRoles").addEventListener("change", hint);
    $("gpuRoles").addEventListener("change", function (e) { if (e.target && e.target.id === "gpuEngine") saveEngine(e.target.value); });   // HERESY 3109
    $("gpuRoles").addEventListener("change", function (e) { if (e.target && e.target.id === "gpuAmdNew") saveAmdNew(e.target.checked); });   // HERESY 3540
    $("gpuRoles").addEventListener("input", function (e) { if (e.target.dataset && e.target.dataset.limit !== undefined) paintLimit(e.target); });   // HERESY 1294
    var open = $("engineToggle");
    if (open) open.addEventListener("click", function () { setTimeout(paint, 60); });
    paint();
  }
  window.HeresyGpus = { init: init, paint: paint, guard: guard, unsaved: unsaved, save: save, reset: reset, studioLimitGib: studioLimitGib, state: function () { return state.data; }, cardName: cardName };
})();
