// HERESY 3519 · the Broadcaster as an app of its own. A kind worker, as the Studio's: it keeps nothing and lets every request go as the browser sends it.
// Only the page asked for while the Studio does not answer gets a short page that says so, and that the air goes on without it.
"use strict";
const OFF = {
  en: ["The Studio does not answer", "What is on the air plays on without it. This window tries again every five seconds."],
  ru: ["Студия не отвечает", "То, что в эфире, играет и без неё. Окно пробует снова каждые пять секунд."],
  uk: ["Студія не відповідає", "Те, що в ефірі, грає і без неї. Вікно пробує знову кожні п’ять секунд."],
  be: ["Студыя не адказвае", "Тое, што ў эфіры, грае і без яе. Акно спрабуе зноў кожныя пяць секунд."],
  el: ["Το Στούντιο δεν απαντά", "Ό,τι είναι στον αέρα συνεχίζει και χωρίς αυτό. Το παράθυρο ξαναδοκιμάζει κάθε πέντε δευτερόλεπτα."],
  es: ["El Estudio no responde", "Lo que está al aire sigue sonando sin él. Esta ventana lo intenta de nuevo cada cinco segundos."],
  it: ["Lo Studio non risponde", "Ciò che è in onda continua anche senza. Questa finestra riprova ogni cinque secondi."],
  fr: ["Le Studio ne répond pas", "Ce qui est à l’antenne continue sans lui. Cette fenêtre réessaie toutes les cinq secondes."],
  pt: ["O Estúdio não responde", "O que está no ar continua sem ele. Esta janela tenta de novo a cada cinco segundos."],
  de: ["Das Studio antwortet nicht", "Was auf Sendung ist, läuft ohne es weiter. Dieses Fenster versucht es alle fünf Sekunden erneut."],
  ja: ["Studio が応答しません", "放送はそのまま続いています。このウィンドウは 5 秒ごとに再試行します。"],
  zh: ["Studio 没有响应", "正在播出的内容会继续播放。此窗口每五秒重试一次。"],
  he: ["הסטודיו אינו עונה", "מה שבשידור ממשיך להתנגן גם בלעדיו. החלון מנסה שוב כל חמש שניות."],
};
function offline() {
  let k = String((self.navigator && self.navigator.language) || "en").slice(0, 2).toLowerCase();
  if (k === "iw") k = "he";
  const w = OFF[k] || OFF.en;
  return `<!doctype html><html lang="${OFF[k] ? k : "en"}"${k === "he" ? ' dir="rtl"' : ""}><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>${w[0]}</title>
<style>html,body{margin:0;height:100%;background:#1e1e1e;color:#cbcbcb;font:17px/1.5 system-ui,sans-serif}main{min-height:100%;display:grid;place-content:center;text-align:center;padding:24px;box-sizing:border-box}h1{color:#f07171;font-size:24px;margin:0 0 8px}</style>
<main><h1>${w[0]}</h1><p>${w[1]}</p></main><script>setInterval(function(){fetch("/radio.webmanifest",{cache:"no-store"}).then(function(r){if(r.ok)location.reload();},function(){});},5000);</script></html>`;
}
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (e) => e.waitUntil(Promise.all([self.clients.claim(), self.registration.navigationPreload ? self.registration.navigationPreload.enable().catch(() => {}) : null])));
self.addEventListener("fetch", (e) => {
  if (e.request.mode !== "navigate") return;
  e.respondWith((async () => {
    try { return (await e.preloadResponse) || (await fetch(e.request)); } catch (x) { return new Response(offline(), { status: 503, headers: { "Content-Type": "text/html; charset=utf-8" } }); }
  })());
});
