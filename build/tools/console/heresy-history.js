// HERESY 2912 (Viktor 20.11.2026: «историю проигрывания треков, но не с бесконечным списком… сузить в мегаплеере колонку с именем трека, за ним
// сдвинутся реакции, и между ними и кнопками плеера SVG-кнопочку, вызывающую оверлей в полную высоту, но по ширине примерно 800px, с временем, когда
// было проигрывание, справа от трека его реакции, по клику на имя трека переход на карточку в Библиотекаре, сегментация по дням, кнопка очистки
// истории… И в Движке в умолчаниях пользователя тоже опцией, по дефолту включенной… Ctrl+H… история скачиваний, с аналогичным шорткатом Ctrl+J. В
// компактном плеере… кнопку истории убирать в этом режиме. В ниспадающем MORE строкой в две колонки туда же эти две кнопки»): what the player played
// and what was downloaded, one window of two tabs.
//   Kept by the lab (lab/play_history.py: user/history.json, history-SCOPE.json for a page opened with ?scope=): the plays of the last 30 days, at most
//   2000, and the downloads of the last 90, at most 1000. Not in the yue2.* keys: some 300 KB that the settings file would carry into every page's
//   first, synchronous read. While the lab does not know /lab/history (a page newer than its lab), the page keeps them in this browser
//   (ruach.history.local, outside yue2.*) and hands them to the lab once it knows the path.
//   A play: one hearing of a take in the player, from its start to another take, written once it has played 3 s (a take skipped at once is no play);
//   its seconds heard, the moment it stopped at, through (its last 5 s reached with 60 % of it heard), and repeat one's loops in the same hearing.
//   A download: any link the page saves a file through (a[download]): the take when the link names one, the file and its kind.
//   The window: full height, 800 px wide, by day (Today, Yesterday, then the dates), newest first; a title opens its card in the Librarian; a take's
//   🔥 💎, its reaction and its 👍 👎 on the right, live as in the cards; find, clear (asked first). Ctrl+H and Ctrl+J open it, also in a browser
//   tab: measured with real keys (XTest into Chromium on a virtual screen, a tab and an --app window): the page's keydown comes first and its
//   preventDefault keeps Chromium's own History and Downloads closed.
// HERESY 3083 (Viktor 28.11.2026: «по Ctrl+J изначально пустота во вкладке, пока не щёлкну на заголовок "Скачивания"»): the window opened from
//   closed painted nothing but «Loading…» until the lab's answer came, where a click on a tab paints what the page holds at once. The answer comes
//   late whenever the browser's six connections to the Studio are taken (the page's long reads, a download running over the VPN): measured, with
//   them taken the list stood at «Loading…» for as long as they were. Now the window paints what it holds at once and again when the lab answers;
//   this page's own downloads are kept through that answer, which may not know them yet.
// HERESY 3084 (Viktor 28.11.2026: «Наш оверлей загрузок не показывает активный прогресс скачиваемого трека»): a link of the Studio's own was
//   handed to the browser (a[download]), whose progress a page cannot know. The page now reads it itself (fetch, the bytes counted as they come)
//   and gives the browser the whole file when it is in: the row shows «Preparing the file…» until the first byte (the lab tags and signs a take
//   before it sends it), then the percent and the bytes, then Saved; ✕ stops it; a failure says the server's words. A link of another site, a
//   modified click, a blob or data link, and a file over 2 GB by its length go to the browser as before. A page left while one runs asks first.
// HERESY 3135 (Viktor 01.12.2026: a download, the Librarian's ZIP among them, came whole into memory and only then did the browser ask where to save it,
//   while on a remote session nothing showed it had started; and two ZIPs said «Сохранено · 74.5 МБ» though he never saved them): a neutral value that
//   lied, «Saved» said when the page had only handed the file to the browser, which may still have been refused its place. Now, as Chrome's own
//   downloads go: where the browser has the File System Access API (Chromium, over https or on this computer) and the click is the user's, the place and
//   the name are asked FIRST (showSaveFilePicker), then the file is written there as it comes, its progress on its row; «Saved» only once the file is
//   written and closed, under the name the user gave it (the row and the history keep that name); the save window closed says «Not saved» and nothing
//   is fetched; a stop or a failure writes nothing (the empty file the save window left is taken away). The Librarian's ZIP asks at the Export click, then
//   packs and writes into the place chosen (HeresyHistory.ask; a link may carry its place as ruachSaveTo). Elsewhere (Firefox, Safari, an address over
//   http, no click of the user's at hand) the old way, its end said truly: «Handed to the browser», never «Saved». A download asked first is kept in the
//   history only once it is written. The file's handle is kept in this browser (IndexedDB), so the window tells when a saved file is no longer where it
//   was saved, wherever the browser lets the page look (in this session; later only where it kept the permission): it never guesses.
(function () {
  "use strict";
  var SCOPE = (function () { try { return new URLSearchParams(location.search).get("scope") || ""; } catch (e) { return ""; } })();
  var URL_H = "/lab/history" + (SCOPE ? "?scope=" + encodeURIComponent(SCOPE) : "");
  var LOCAL = "ruach.history.local", MIN_HEARD = 3, CHUNK = 150;
  var KEEP = { plays: { days: 30, most: 2000 }, downloads: { days: 90, most: 1000 } };
  var H = {}, data = { plays: [], downloads: [] }, lab = null, cur = null, ui = null, tab = "plays", find = "", shown = 0, rowsNow = [];
  var loaded = false, LIVE = {}, LIVE_MOST = 2 * 1073741824;     // HERESY 3083: the lab's answer had once; 3084: this page's downloads, read by itself

  function tr(s) { return window.RuachI18n ? window.RuachI18n.t(s) : s; }
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", "\"": "&quot;" }[c]; }); }
  function $(id) { return document.getElementById(id); }
  function rid() { return Date.now().toString(36) + Math.random().toString(36).slice(2, 8); }
  function now() { return Date.now() / 1000; }
  function recall(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function toast(t, bad) { if (H.toast) H.toast(t, bad ? "bad" : ""); }
  function findTake(n) { return n && H.findTake ? H.findTake(n) : n && window.ruachFindTakeFull ? window.ruachFindTakeFull(n) : null; }
  function titleOf(t) { return t ? (H.title ? H.title(t) : t.title || t.name) : ""; }
  function clock(s) { s = Math.max(0, Math.round(s || 0)); var h = Math.floor(s / 3600), m = Math.floor(s / 60) % 60, x = s % 60; return (h ? h + ":" + (m < 10 ? "0" : "") : "") + m + ":" + (x < 10 ? "0" : "") + x; }
  function htmlLang() { var L = window.RuachI18n, c = L && L.lang ? L.lang() : "en", x = L && L.langs ? L.langs.filter(function (l) { return l.code === c; })[0] : null; return x ? x.html : "en"; }

  // ------------------------------------------------------------------ the store: the lab, or this browser while the lab does not know the path
  function localGet() { try { var d = JSON.parse(localStorage.getItem(LOCAL) || "null"); return d && typeof d === "object" ? { plays: d.plays || [], downloads: d.downloads || [] } : null; } catch (e) { return null; } }
  function localPut(d) { try { if (d && (d.plays.length || d.downloads.length)) localStorage.setItem(LOCAL, JSON.stringify(d)); else localStorage.removeItem(LOCAL); } catch (e) { /* the browser's room is full: the window keeps them */ } }
  function trim(d) {
    var t = now();
    Object.keys(KEEP).forEach(function (k) {
      d[k] = (d[k] || []).filter(function (x) { return t - (x.t || 0) <= KEEP[k].days * 86400; }).sort(function (a, b) { return a.t - b.t; }).slice(-KEEP[k].most);
    });
    return d;
  }
  // one op on a copy kept here: the same as the lab's (the window's own copy, and this browser's store while the lab cannot keep them)
  function apply(d, b) {
    if (b.op === "play") { if (!d.plays.some(function (x) { return x.id === b.id; })) d.plays.push(pick(b, ["id", "t", "name", "title", "of", "heard", "through", "loops", "left"])); }
    else if (b.op === "heard") {
      var r = d.plays.filter(function (x) { return x.id === b.id; })[0];
      if (r) { r.heard = Math.max(r.heard || 0, b.heard || 0); r.through = !!(r.through || b.through); r.loops = Math.max(r.loops || 0, b.loops || 0); if (b.left != null) r.left = b.left; if (b.of) r.of = b.of; }
    } else if (b.op === "download") { if (!d.downloads.some(function (x) { return x.id === b.id; })) d.downloads.push(pick(b, ["id", "t", "name", "title", "file", "fmt"])); }
    else if (b.op === "clear") { (b.kind === "all" ? ["plays", "downloads"] : [b.kind]).forEach(function (k) { d[k] = []; }); }
    else if (b.op === "drop") { d[b.kind] = d[b.kind].filter(function (x) { return (b.ids || []).indexOf(x.id) < 0; }); }
    return trim(d);
  }
  function pick(o, ks) { var r = {}; ks.forEach(function (k) { if (o[k] !== undefined) r[k] = o[k]; }); return r; }
  function send(b, beacon) {
    apply(data, b);
    if (lab === false) { localPut(apply(localGet() || { plays: [], downloads: [] }, b)); return Promise.resolve(true); }
    if (beacon && navigator.sendBeacon) { try { if (navigator.sendBeacon(URL_H, new Blob([JSON.stringify(b)], { type: "application/json" }))) return Promise.resolve(true); } catch (e) { /* the fetch below */ } }
    return fetch(URL_H, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(b), keepalive: !!beacon }).then(function (r) {
      if (r.status === 404) { lab = false; localPut(apply(localGet() || { plays: [], downloads: [] }, b)); return true; }   // a lab before 2912
      lab = true;
      return r.ok;
    }).catch(function () { return false; });
  }
  // the lab's copy (and this browser's, handed over once the lab knows the path); the window shows it
  function load() {
    return fetch(URL_H).then(function (r) {
      if (r.status === 404) { lab = false; return null; }
      return r.ok ? r.json() : null;
    }).catch(function () { return null; }).then(function (d) {
      var mine = localGet();
      if (d && Array.isArray(d.plays)) {
        lab = true;
        if (d.keep) Object.keys(KEEP).forEach(function (k) { if (d.keep[k]) KEEP[k] = { days: d.keep[k].days, most: d.keep[k].most }; });
        data = trim({ plays: d.plays, downloads: d.downloads || [] });
        if (mine && (mine.plays.length || mine.downloads.length)) {
          fetch(URL_H, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ op: "import", plays: mine.plays, downloads: mine.downloads }) })
            .then(function (r) { if (r.ok) localPut(null); }).catch(function () {});
          mine.plays.forEach(function (x) { apply(data, Object.assign({ op: "play" }, x)); });
          mine.downloads.forEach(function (x) { apply(data, Object.assign({ op: "download" }, x)); });
        }
      } else if (lab === false) data = trim(mine || { plays: [], downloads: [] });
      if (d || lab === false) loaded = true;
      if (cur && cur.sent) apply(data, Object.assign({ op: "play" }, entry(cur)));
      Object.keys(LIVE).forEach(function (id) { apply(data, Object.assign({ op: "download" }, LIVE[id].row)); });   // HERESY 3083: this page's, the answer may not know them yet
      return data;
    });
  }

  // ------------------------------------------------------------------ the plays: one hearing of a take in the player
  var audio = null;
  function entry(c) { return { id: c.id, t: c.t, name: c.name, title: c.title, of: Math.round((c.of || 0) * 100) / 100, heard: Math.round(c.heard * 100) / 100, through: c.through, loops: c.loops, left: Math.round(c.pos * 100) / 100 }; }
  function takeNow() { return H.take ? H.take() : window.ruachPlayerTake ? window.ruachPlayerTake() : null; }
  function len() { return audio && isFinite(audio.duration) && audio.duration > 0 ? audio.duration : 0; }
  function through(c) { return c.reached && c.of > 0 && c.heard >= c.of * 0.6; }
  function tell(beacon) {                              // what the hearing has come to, once it is a play
    if (!cur) return;
    cur.through = cur.through || through(cur);
    if (!cur.sent) { if (cur.heard < MIN_HEARD) return; cur.sent = true; cur.told = cur.heard; send(Object.assign({ op: "play" }, entry(cur)), beacon); return; }
    if (Math.abs(cur.heard - cur.told) < 0.5 && cur.saidThrough === cur.through && cur.saidLoops === cur.loops && cur.saidLeft === cur.pos) return;
    cur.told = cur.heard; cur.saidThrough = cur.through; cur.saidLoops = cur.loops; cur.saidLeft = cur.pos;
    send({ op: "heard", id: cur.id, heard: Math.round(cur.heard * 100) / 100, through: cur.through, loops: cur.loops, left: Math.round(cur.pos * 100) / 100, of: Math.round((cur.of || 0) * 100) / 100 }, beacon);
  }
  function finish(beacon) { if (cur) { tell(beacon); cur = null; } }
  function begin() {
    var t = takeNow();
    if (!t || t.session || !t.name) return;
    if (cur && cur.name === t.name) {                  // the same hearing: a pause let go, a loop of repeat one
      if (cur.ended && audio.currentTime < 1) cur.loops++;
      cur.ended = false; cur.pos = audio.currentTime;
      return;
    }
    finish(false);
    cur = { id: rid(), t: now(), name: t.name, title: titleOf(t), of: len() || t.seconds || 0, heard: 0, pos: audio.currentTime, reached: false, through: false, loops: 0, sent: false, told: 0, ended: false };
    cur.saidThrough = false; cur.saidLoops = 0; cur.saidLeft = -1;
  }
  function tick() {
    if (!cur || audio.paused) return;
    var t = takeNow();
    if (t && t.name !== cur.name) { begin(); return; }   // another take in the player without a load between (a session take saved, a rename)
    var p = audio.currentTime, d = p - cur.pos;
    cur.pos = p;
    if (d > 0 && d < 2) cur.heard += d;                  // a seek moves the place, it is not heard
    if (len()) cur.of = len();
    if (cur.of && p >= cur.of - 5) cur.reached = true;
    if (!cur.sent ? cur.heard >= MIN_HEARD : cur.heard - cur.told >= 30) tell(false);
  }
  function wire() {
    audio = $("audio");
    if (!audio) return;
    audio.addEventListener("playing", begin);
    audio.addEventListener("timeupdate", tick);
    audio.addEventListener("seeked", function () { if (cur) cur.pos = audio.currentTime; });
    audio.addEventListener("pause", function () { if (cur) tell(false); });
    audio.addEventListener("ended", function () { if (cur) { cur.reached = true; cur.ended = true; cur.pos = cur.of || cur.pos; tell(false); } });
    audio.addEventListener("emptied", function () { finish(false); });
    window.addEventListener("pagehide", function () { finish(true); });
  }

  // ------------------------------------------------------------------ the downloads: every a[download] the page saves through
  function fmtOf(file, href) {
    var m = /\.([A-Za-z0-9]{1,8})$/.exec(file || ""), q = /[?&]fmt=([a-z0-9]+)/i.exec(href || "");
    return (m ? m[1] : q ? q[1] : "").toLowerCase();
  }
  function saved(a, how) {
    var own = a.getAttribute("download"), fit = own ? fitFileName(own) : own;
    if (fit !== own) a.setAttribute("download", fit);        // HERESY 3342: the link's own name cut to what a disk takes, before the browser reads it
    var href = a.href || "", file = a.getAttribute("download") || "", name = "";
    try { var u = new URL(href, location.href); if (u.protocol !== "blob:" && u.protocol !== "data:") { name = u.searchParams.get("name") || ""; if (!file) file = decodeURIComponent(u.pathname.split("/").pop() || ""); } } catch (e) { /* no address of ours */ }
    var t = findTake(name);
    if (!t) name = "";
    var b = { op: "download", id: rid(), t: now(), name: name, title: t ? titleOf(t) : file || tr("a file"), file: file, fmt: fmtOf(file, href) };
    if (how) { b.held = true; apply(data, b); } else send(b);   // HERESY 3135: a place asked first: kept once written, its row here meanwhile
    if (ui && !ui.back.hidden && tab === "downloads") paint();
    return b;
  }
  function record(b) { if (b.held) { b.held = false; send(b); } }   // HERESY 3135
  // HERESY 3084: a link of the Studio's own (this page's origin, http or https) is read by the page, so its row can say how far it has come
  function ours(a) {
    try { var u = new URL(a.href, location.href); return (u.protocol === "http:" || u.protocol === "https:") && u.origin === location.origin; } catch (e) { return false; }
  }
  // read by the page only when the link's own handlers left it to be saved: decided at the link, after them (a handler that keeps a link from saving is
  // obeyed as before); a click stopped on its way, a modified click and a link of another site stay the browser's own
  function arm(a, b, ev, how) {
    var at = function (e) {
      if (ev && e !== ev) return;
      a.removeEventListener("click", at);
      if (e.defaultPrevented) { record(b); return; }   // HERESY 3135: kept as before when the link keeps itself from saving
      e.preventDefault();
      fetchSave(a.href, a.getAttribute("download") || "", b, how);
    };
    a.addEventListener("click", at);
    setTimeout(function () { a.removeEventListener("click", at); }, 0);
  }
  document.addEventListener("click", function (e) {
    var a = e.target && e.target.closest ? e.target.closest("a[download]") : null;
    if (!a || !a.href) return;
    var plain = !e.defaultPrevented && !e.button && !e.ctrlKey && !e.metaKey && !e.shiftKey && !e.altKey && ours(a), how = plain ? howFor(a) : null;
    var b = saved(a, how);
    if (plain) arm(a, b, e, how);
  }, true);
  // a link clicked by a script without being put in the page first: its click never reaches the document
  var realClick = HTMLAnchorElement.prototype.click;
  HTMLAnchorElement.prototype.click = function () {
    if (!this.isConnected && this.hasAttribute("download") && this.href) { var own = ours(this), how = own ? howFor(this) : null, b = saved(this, how); if (own) arm(this, b, null, how); }
    return realClick.apply(this, arguments);
  };
  function handOver(href, file) { var a = document.createElement("a"); a.href = href; a.download = fitFileName(file || ""); realClick.call(a); }   // never put in the page: no row again; 3342: a name the disk takes
  // HERESY 3342 (Viktor 09.12.2026 ~13:30: «Баг в Студии с сохранением изображений из компаратора… сохранение предлагается только для 1>2 варианта»):
  // four JPG saves of First and second failed with «An operation that depends on state cached in an interface object was made but the state had changed
  // since it was read from disk». Measured in Chrome 148 on a virtual screen, its save window answered with a real click, the browser traced: the name
  // offered (291 bytes) was cut by the browser to 255, the most a name may have on the disk, the file made under it, then its writer made its working
  // copy beside it, NAME.crswap, 262 bytes: ENAMETOOLONG, which Chrome reports as that InvalidStateError. A name of 248 bytes saved, of 249 failed,
  // whatever its letters. So every name the Studio offers (the save window's, a link's own a[download], the old way's) is cut to FILE_BYTES of UTF-8,
  // counted decomposed (é as e and its accent, as a Mac's disk may keep it), and FILE_CHARS characters (a Windows path is 260 in all), on a whole
  // letter (an accent, an emoji of several kept whole), at a word where one is near, «…» where it was cut, its extension kept
  var FILE_BYTES = 240, FILE_CHARS = 180, SWAP_MOST = 248;   // SWAP_MOST: 255 less Chrome's «.crswap», measured: 248 saves, 249 fails
  var U8 = typeof TextEncoder === "function" ? new TextEncoder() : null;
  function utf8Len(s) { s = String(s == null ? "" : s); return U8 ? U8.encode(s).length : unescape(encodeURIComponent(s)).length; }
  function fileNameBytes(s) { s = String(s == null ? "" : s); try { s = s.normalize("NFD"); } catch (e) { /* as it is */ } return utf8Len(s); }
  function letters(s) {                                       // whole letters: graphemes where the browser can say, else code points with their marks
    if (window.Intl && Intl.Segmenter) { try { return Array.from(new Intl.Segmenter(undefined, { granularity: "grapheme" }).segment(s), function (x) { return x.segment; }); } catch (e) { /* below */ } }
    var out = [];
    Array.from(s).forEach(function (c) { var k = out.length - 1; if (k >= 0 && (/[\p{M}‍︎️]/u.test(c) || /‍$/.test(out[k]))) out[k] += c; else out.push(c); });
    return out;
  }
  // HERESY 3381 (the verifier of 3342): a name with no extension of its own, «Long title … v3.2», kept «.2» as one and came out «…Long title….2»; now
  // only a known extension is kept as such (a file the Studio or a browser would save: sound, MIDI and scores, lyrics, pictures, video, documents and data,
  // archives, projects, models), a word before it kept with it as before (.reaper.zip, .words.lrc)
  var KNOWN_EXT = /^(?:flac|wav|wave|mp3|ogg|oga|opus|m4a|aac|aif|aiff|aifc|wv|ape|alac|caf|wma|mka|mid|midi|kar|abc|musicxml|mxl|xml|lrc|lrcw|srt|vtt|ass|txt|md|json|jsonl|csv|tsv|yaml|yml|log|html|htm|pdf|svg|png|jpg|jpeg|webp|gif|bmp|tif|tiff|avif|heic|mp4|m4v|webm|mov|mkv|avi|zip|tar|gz|tgz|xz|bz2|zst|7z|rar|rpp|dawproject|als|flp|ptx|cpr|safetensors|gguf|pt|pth|ckpt|bin|onnx|sf2|sfz|fxp|ptq|crt|pem|cer)$/i;
  function fileExtOf(name) {
    var m = /(\.[A-Za-z][A-Za-z0-9]{0,7})?\.([A-Za-z0-9]{1,11})$/.exec(name);
    return m && m.index > 0 && KNOWN_EXT.test(m[2]) ? m[0] : "";
  }
  function fitFileName(name) {
    name = String(name == null ? "" : name);
    if (fileNameBytes(name) <= FILE_BYTES && name.length <= FILE_CHARS) return name;
    var ext = fileExtOf(name);                                // .jpg, .reaper.zip (never v3.2.json: a version); 3381: never the «.2» of «v3.2» either
    if (fileNameBytes(ext) > 24) ext = "";
    var g = letters(ext ? name.slice(0, -ext.length) : name), end = "…" + ext, room = FILE_BYTES - fileNameBytes(end), chars = FILE_CHARS - end.length, used = 0, len = 0, k = 0;
    for (; k < g.length; k++) { var b = fileNameBytes(g[k]); if (used + b > room || len + g[k].length > chars) break; used += b; len += g[k].length; }
    var cut = g.slice(0, k);
    for (var i = cut.length - 1; i > 0 && i >= cut.length - 24; i--) if (/^\s+$/.test(cut[i])) { cut = cut.slice(0, i); break; }   // its last word whole where its start is near
    var stem = cut.join("").replace(/[\s·\-—–_,;:|([{→↔]+$/u, "");
    return (stem || cut.join("")) + end;
  }
  // HERESY 3571: the one way from a person's title to a saved file's name (window.RuachFileName): its letters stay whatever the alphabet, only what no
  // disk takes goes (the signs Windows refuses, control characters, a dot at either end). Six downloads kept the Latin letters alone: every Russian,
  // Greek or Hebrew song was «song.abc», one for all
  function fileNameOf(text, spare) {
    return String(text == null ? "" : text).replace(/[\u0000-\u001f\u007f\\/:*?"<>|\s]+/g, " ").replace(/^[\s.]+|[\s.]+$/g, "") || spare || "song";
  }
  window.RuachFileName = fileNameOf;
  function dispName(cd) {                                     // Content-Disposition's name, for a link that gives none of its own
    var m = /filename\*\s*=\s*UTF-8''([^;]+)/i.exec(cd || ""), n = /filename\s*=\s*"?([^";]+)"?/i.exec(cd || "");
    try { if (m) return decodeURIComponent(m[1].trim()); } catch (e) { /* the plain name below */ }
    return n ? n[1].trim() : "";
  }
  // HERESY 3135: where the browser can ask the place and the name first (showSaveFilePicker), and the click is the user's; a link that carries its place
  // (ruachSaveTo: the Librarian's ZIP, asked at its Export click) goes there without asking again
  var FSA = { handles: {}, gone: {}, db: null, loaded: false };
  function canPick() { return typeof window.showSaveFilePicker === "function" && window.isSecureContext !== false; }
  function activeNow() { var u = navigator.userActivation; return !u || !!u.isActive; }
  function howFor(a) { return a.ruachSaveTo ? { place: a.ruachSaveTo } : canPick() && activeNow() ? { ask: true } : null; }
  var SAVE_TYPES = { flac: "audio/flac", wav: "audio/wav", mp3: "audio/mpeg", ogg: "audio/ogg", opus: "audio/ogg", m4a: "audio/mp4", zip: "application/zip", mid: "audio/midi",
    midi: "audio/midi", jpg: "image/jpeg", jpeg: "image/jpeg", png: "image/png", webp: "image/webp", json: "application/json", txt: "text/plain", abc: "text/plain", csv: "text/csv",
    mp4: "video/mp4", webm: "video/webm", pdf: "application/pdf" };
  // a handle; null when the save window was closed; undefined when the browser would not ask (no API, no click of the user's): the old way then
  function pickPlace(name) {
    if (!canPick()) return Promise.resolve(undefined);
    name = fitFileName(name);                                 // HERESY 3342: the name offered one the disk takes with the browser's working copy beside it
    var m = /\.([A-Za-z0-9]{1,8})$/.exec(name || ""), ext = m ? m[1].toLowerCase() : "", o = { suggestedName: name || "download", id: "ruach-studio", startIn: "downloads" }, go;
    if (SAVE_TYPES[ext]) { var acc = {}; acc[SAVE_TYPES[ext]] = ["." + ext]; o.types = [{ description: ext.toUpperCase(), accept: acc }]; }
    try { go = window.showSaveFilePicker(o); } catch (e) { return Promise.resolve(undefined); }
    return Promise.resolve(go).then(function (h) { return h || undefined; }, function (e) { return e && e.name === "AbortError" ? null : undefined; });
  }
  function askPlace(name) { return activeNow() ? pickPlace(name) : Promise.resolve(undefined); }   // HeresyHistory.ask: a place asked while the click is the user's
  // the handles of the files saved so, kept in this browser (IndexedDB, its own store a scope), so the window can tell when one is gone
  function hdb() {
    if (FSA.db) return FSA.db;
    FSA.db = new Promise(function (res) {
      try {
        var q = indexedDB.open("ruach-downloads" + (SCOPE ? "-" + SCOPE : ""), 1);
        q.onupgradeneeded = function () { q.result.createObjectStore("handles"); };
        q.onsuccess = function () { res(q.result); };
        q.onerror = q.onblocked = function () { res(null); };
      } catch (e) { res(null); }
    });
    return FSA.db;
  }
  function keepHandle(id, h) {
    FSA.handles[id] = h;
    hdb().then(function (db) { if (db) { try { db.transaction("handles", "readwrite").objectStore("handles").put(h, id); } catch (e) { /* kept for this page alone */ } } });
  }
  function loadHandles() {
    if (FSA.loaded) return Promise.resolve();
    FSA.loaded = true;
    return hdb().then(function (db) {
      if (!db) return null;
      return new Promise(function (res) {
        try {
          var c = db.transaction("handles", "readonly").objectStore("handles").openCursor();
          c.onsuccess = function () { var k = c.result; if (!k) return res(); if (!FSA.handles[k.key]) FSA.handles[k.key] = k.value; k.continue(); };
          c.onerror = function () { res(); };
        } catch (e) { res(); }
      });
    });
  }
  function dropHandles(keep) {                                // the downloads' history cleared: their handles with it (HERESY 3325: a download under way keeps its own)
    keep = keep || [];
    var kept = {};
    keep.forEach(function (id) { if (FSA.handles[id]) kept[id] = FSA.handles[id]; });
    FSA.handles = kept; FSA.gone = {};
    hdb().then(function (db) {
      if (!db) return;
      try {
        var st = db.transaction("handles", "readwrite").objectStore("handles");
        if (!keep.length) { st.clear(); return; }
        var c = st.openCursor();
        c.onsuccess = function () { var k = c.result; if (!k) return; if (keep.indexOf(k.key) < 0) k.delete(); k.continue(); };
      } catch (e) { /* none kept */ }
    });
  }
  // gone, said only when the browser lets the page look and the file is not there; a look not allowed says nothing
  function checkGone(id) {
    var h = FSA.handles[id];
    if (!h || typeof h.getFile !== "function") return;
    Promise.resolve(typeof h.queryPermission === "function" ? h.queryPermission({ mode: "read" }) : "granted").then(function (p) {
      if (p !== "granted") return null;
      return h.getFile().then(function () { return false; }, function (e) { return e && e.name === "NotFoundError" ? true : null; }).then(function (g) {
        if (g === null || !!FSA.gone[id] === g) return;
        FSA.gone[id] = g; markGone(id);
      });
    }).catch(function () { /* nothing said */ });
  }
  function goneHtml() { return '<span class="hist-sub hist-gone">' + esc(tr("No longer where it was saved: moved, renamed or deleted since")) + "</span>"; }
  function markGone(id) {
    if (!ui || ui.back.hidden || tab !== "downloads") return;
    var row = ui.list.querySelector('.hist-row[data-id="' + (window.CSS && CSS.escape ? CSS.escape(id) : id) + '"]'), main = row && row.querySelector(".hist-main"), el = main && main.querySelector(".hist-gone");
    if (!main) return;
    if (FSA.gone[id] && !el) main.insertAdjacentHTML("beforeend", goneHtml());
    else if (!FSA.gone[id] && el) el.remove();
  }
  function dropEmpty(h, picked) {                             // nothing written: the empty file the save window left there taken away (never one with bytes)
    if (!h || typeof h.getFile !== "function" || typeof h.remove !== "function") return;
    h.getFile().then(function (f) { if (f && f.size === 0 && (f.lastModified || 0) >= (picked || 0) - 5000) return h.remove(); }).catch(function () { /* left as it is */ });
  }
  function fetchSave(href, file, b, how) {
    how = how || {};
    var L = LIVE[b.id] = { row: b, got: 0, total: 0, state: how.ask ? "pick" : "wait", ctl: window.AbortController ? new AbortController() : null, at: 0, said: "", own: !!(how.ask || how.place) };
    live(b.id);
    (how.ask ? pickPlace(file || b.file) : Promise.resolve(how.place)).then(function (h) {
      if (h === null) { L.state = "cancel"; live(b.id); return; }   // the save window closed: nothing fetched, nothing saved, nothing kept
      if (!h) { L.own = false; record(b); L.state = "wait"; live(b.id); return readThenHand(href, file, b, L); }   // the browser would not ask: the old way
      L.picked = Date.now();
      named(b, h.name || b.file, href);                    // the name the user gave, on its row from now on
      writeInto(h, href, b, L);
    });
  }
  function soonSay(b, L) {
    setTimeout(function () {                                  // a file not in within a moment: the toast says where its progress is
      if ((L.state === "wait" || L.state === "run") && !isOpen("downloads")) toast(tr("Downloading “{0}”: Ctrl+J shows how far it has come").replace("{0}", b.title || b.file));
    }, 700);
  }
  function httpError(r, L) {
    L.http = true;
    return r.text().then(function (s) { var j = null; try { j = JSON.parse(s); } catch (e) { /* not JSON */ } throw new Error(j && j.error ? j.error : r.status + " " + (r.statusText || "")); });
  }
  // HERESY 3135: written into the place chosen as it comes; Saved once closed, under the name the user gave it
  function writeInto(h, href, b, L) {
    var w = null;
    L.state = "wait"; L.step = "fetch"; live(b.id);
    soonSay(b, L);
    fetch(href, { credentials: "same-origin", signal: L.ctl ? L.ctl.signal : undefined }).then(function (r) {
      if (r.status !== 200) return httpError(r, L);
      L.total = +(r.headers.get("Content-Length") || 0);
      L.state = "run"; L.step = "open"; live(b.id);
      return h.createWritable().then(function (ws) {
        w = ws; L.step = "write";
        if (!r.body || !window.TransformStream) return r.blob().then(function (blob) { L.got = blob.size; return ws.write(blob).then(function () { return ws.close(); }); });
        return r.body.pipeThrough(new TransformStream({ transform: function (c, out) { L.got += c.byteLength; live(b.id, true); out.enqueue(c); } })).pipeTo(ws);
      });
    }).then(function () {
      L.state = "done"; L.saved = b.file;
      record(b); keepHandle(b.id, h); FSA.gone[b.id] = false;
      redraw(b.id);
    }).catch(function (e) {
      if (w) { try { Promise.resolve(w.abort()).catch(function () { /* closed already */ }); } catch (x) { /* closed already */ } }
      L.state = L.state === "stop" ? "stop" : "fail"; L.said = e && e.message || String(e); L.why = whyFailed(e, L, h.name || b.file);
      live(b.id);
      dropEmpty(h, L.picked);
    });
  }
  // HERESY 3342: why a save failed, in words (the browser's own, a DOMException's, kept in the row's tip): the name too long for the disk (the writer's
  // working copy refused, as measured), the place refused, the file changed since its place was chosen, no room, the connection broken; the server's
  // own words as they were said. HERESY 3381 (the verifier of 3342, reading Chrome's file error mapping): InvalidStateError is what Chrome says for
  // every error of the disk it leaves unclassified (FILE_ERROR_FAILED: ENAMETOOLONG, as 3342 measured, and EDQUOT, EFBIG, EINVAL…), with its stock words
  // about a state that changed; so on a name the disk takes it is said as a reason the browser did not name, the likely ones listed, never as a file
  // that changed (a file gone is NotFoundError in that mapping, and keeps its words)
  function whyFailed(e, L, name) {
    var n = (e && e.name) || "", o = { raw: (n && n !== "Error" ? n + ": " : "") + ((e && e.message) || String(e || "")) };
    if (L.http || n === "AbortError") return o;
    if (/^(NotAllowedError|SecurityError|NoModificationAllowedError)$/.test(n)) o.say = tr("Failed: the place refused it (no leave to write there: a folder the browser keeps from pages, or a read-only one). Save it somewhere else");
    else if (L.step === "open" && utf8Len(name) > SWAP_MOST) o.say = tr("Failed: the name is too long for the disk ({0} bytes; beside the browser's temporary copy a name may have {1}). Save it again under a shorter name").replace("{0}", utf8Len(name)).replace("{1}", SWAP_MOST);
    else if (n === "InvalidStateError") o.say = tr("Failed: the browser did not say why. Most often it is no room left on that disk or a disk quota reached, a file too big for that disk (over 4 GB on a FAT32 stick), a name too long for that disk or folder, or the file moved or changed after its place was chosen. Save it again, or somewhere else");   // HERESY 3381
    else if (/^(NotFoundError|InvalidModificationError)$/.test(n)) o.say = tr("Failed: the file changed on disk after its place was chosen (moved, deleted or written by another program). Save it again");
    else if (n === "QuotaExceededError") o.say = tr("Failed: no room left on that disk");
    else if (n === "TypeError" && L.step !== "open") o.say = tr("Failed: the connection broke while the file was coming. Save it again");
    return o;
  }
  function liveTip(L) {                                       // the row's words explained: handed (3135), or the browser's own words of a failure (3342)
    if (L.state === "handed") return tr("The page read it and gave it to the browser, which saves it as it does: whether it was saved, and where, only the browser's own downloads say");
    if (L.state === "fail" && L.why && L.why.say) return tr("The browser said: {0}").replace("{0}", L.why.raw);
    return "";
  }
  function named(b, name, href) {                             // the row (and what the history will keep) under the name the user gave in the save window
    var row = data.downloads.filter(function (x) { return x.id === b.id; })[0];
    b.file = name; b.fmt = fmtOf(name, href) || b.fmt;
    if (!b.name) b.title = name;
    if (row) { row.file = b.file; row.fmt = b.fmt; row.title = b.title; }
    redraw(b.id);
  }
  function redraw(id) {                                       // its row drawn again: the name the user gave it, Saved
    var r = data.downloads.filter(function (x) { return x.id === id; })[0];
    if (!r || !ui || ui.back.hidden || tab !== "downloads") return;
    var el = ui.list.querySelector('.hist-row[data-id="' + (window.CSS && CSS.escape ? CSS.escape(id) : id) + '"]');
    if (el) el.outerHTML = rowHtml(r);
  }
  // the old way (3084), where the browser cannot be asked first: read by the page with its progress, then handed to the browser, which saves it as it does
  function readThenHand(href, file, b, L) {
    soonSay(b, L);
    fetch(href, { credentials: "same-origin", signal: L.ctl ? L.ctl.signal : undefined }).then(function (r) {
      if (r.status !== 200) {
        L.http = true;
        return r.text().then(function (s) { var j = null; try { j = JSON.parse(s); } catch (e) { /* not JSON */ } throw new Error(j && j.error ? j.error : r.status + " " + (r.statusText || "")); });
      }
      L.total = +(r.headers.get("Content-Length") || 0);
      if (!file) file = dispName(r.headers.get("Content-Disposition")) || b.file;
      if (L.total > LIVE_MOST || !r.body || !window.TransformStream) {   // too big to hold, or no stream to count: the browser's own, as before
        L.state = "browser"; if (L.ctl) L.ctl.abort(); live(b.id); handOver(href, file); return null;
      }
      L.state = "run"; live(b.id);
      var counted = r.body.pipeThrough(new TransformStream({ transform: function (c, out) { L.got += c.byteLength; live(b.id, true); out.enqueue(c); } }));
      return new Response(counted, { headers: { "Content-Type": r.headers.get("Content-Type") || "application/octet-stream" } }).blob();
    }).then(function (blob) {
      if (!blob) return;
      var u = URL.createObjectURL(blob);
      handOver(u, file);
      setTimeout(function () { URL.revokeObjectURL(u); }, 120000);   // the browser has taken it by then
      L.state = "handed"; L.got = blob.size; live(b.id);   // HERESY 3135: handed, never «Saved»: whether the browser saved it only the browser knows
    }).catch(function (e) {
      if (L.state === "browser") return;
      if (L.state === "wait" && !L.http && !(e && e.name === "AbortError")) { L.state = "browser"; live(b.id); handOver(href, file); return; }   // no answer read (a redirect elsewhere): the browser's own
      L.state = L.state === "stop" ? "stop" : "fail"; L.said = e && e.message || String(e); L.why = whyFailed(e, L, file);   // HERESY 3342
      live(b.id);
    });
  }
  function stopLive(id) { var L = LIVE[id]; if (L && (L.state === "wait" || L.state === "run")) { L.state = "stop"; if (L.ctl) L.ctl.abort(); live(id); } }
  // HERESY 3381 (the verifier of 3342): KB under a megabyte, bytes under a kilobyte (a picture of First and second, 5 KB, read «Saved · 0.0 MB»), KB as
  // Chrome's own downloads write them (one decimal under 100, whole from 100: 5.5 KB, 24.0 KB, 512 KB); those two looked up whole, number and unit, by
  // the catalogs' «{#0} KB» and «{#0} B», which take a number only (a «{0} B» would turn any text ending in « B» to Б)
  function bytes(n) {
    n = +n || 0;
    return n >= 1073741824 ? tr("{0} GB").replace("{0}", (n / 1073741824).toFixed(2)) : n >= 1048576 ? tr("{0} MB").replace("{0}", (n / 1048576).toFixed(1)) :
      n >= 1024 ? tr((n < 102400 ? (n / 1024).toFixed(1) : String(Math.round(n / 1024))) + " KB") : tr(Math.round(n) + " B");
  }
  function liveText(L) {
    if (L.state === "pick") return tr("Asking where to save it…");                       // HERESY 3135
    if (L.state === "cancel") return tr("Not saved: the save window was closed");
    if (L.state === "handed") return tr("Handed to the browser") + " · " + bytes(L.got);
    if (L.state === "wait") return tr("Preparing the file…");
    if (L.state === "run") return L.total ? Math.floor(L.got * 100 / L.total) + " % · " + tr("{0} of {1}").replace("{0}", bytes(L.got)).replace("{1}", bytes(L.total)) : tr("{0} so far").replace("{0}", bytes(L.got));
    if (L.state === "done") return tr("Saved") + " · " + bytes(L.got);
    if (L.state === "stop") return tr("Stopped");
    if (L.state === "browser") return tr("In the browser's own downloads");
    if (L.why && L.why.say) return L.why.say;              // HERESY 3342: why, in words; the browser's own in the tip
    return tr("Failed: {0}").replace("{0}", L.said);
  }
  function liveHtml(id) {
    var L = LIVE[id];
    if (!L) return "";
    var on = L.state === "wait" || L.state === "run", w = L.state === "run" && L.total ? Math.min(100, L.got * 100 / L.total).toFixed(1) + "%" : "";
    return '<span class="hist-live" data-live="' + L.state + '"><span class="hist-bar" aria-hidden="true"><i' + (w ? ' style="width:' + w + '"' : "") + '></i></span>' +
      '<span class="hist-live-t mono" role="status"' + (liveTip(L) ? ' data-tip="' + esc(liveTip(L)) + '"' : "") + ">" + esc(liveText(L)) + '</span><button type="button" class="hist-act hist-stop" data-hist-stop="' + esc(id) + '"' +
      (on ? "" : " hidden") + ' aria-label="' + esc(tr("Stop the download")) + '" data-tip="' + esc(tr("Stop the download")) + '">' + X_SVG + "</button></span>";
  }
  function live(id, often) {                                  // its row, where it is drawn: the state, the bar, the words (4 times a second at most)
    var L = LIVE[id], t = Date.now();
    if (!L || !ui || ui.back.hidden || tab !== "downloads") return;
    if (often && t - L.at < 250) return;
    L.at = t;
    var row = ui.list.querySelector('.hist-row[data-id="' + (window.CSS && CSS.escape ? CSS.escape(id) : id) + '"]'), el = row && row.querySelector(".hist-live");
    if (row && !el) { row.querySelector(".hist-main").insertAdjacentHTML("beforeend", liveHtml(id)); return; }   // drawn before it was read
    if (!el) return;
    el.dataset.live = L.state;
    var tip = liveTip(L), lt = el.querySelector(".hist-live-t");   // HERESY 3135: handed; 3342: a failure's own words
    if (tip) lt.dataset.tip = tip; else delete lt.dataset.tip;
    el.querySelector(".hist-bar > i").style.width = L.state === "run" && L.total ? Math.min(100, L.got * 100 / L.total).toFixed(1) + "%" : "";
    el.querySelector(".hist-live-t").textContent = liveText(L);
    el.querySelector(".hist-stop").hidden = !(L.state === "wait" || L.state === "run");
  }
  window.addEventListener("beforeunload", function (e) {     // leaving drops a file still coming: asked first
    if (Object.keys(LIVE).some(function (id) { return LIVE[id].state === "wait" || LIVE[id].state === "run"; })) { e.preventDefault(); e.returnValue = ""; }
  });

  // ------------------------------------------------------------------ the window
  var X_SVG = '<svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M18 6 6 18M6 6l12 12"/></svg>';
  function icon(n) { var I = window.HeresyIcons; return I && I.ui ? I.ui(n, "hist-ico") : ""; }
  function build() {
    if (ui) return ui;
    var back = document.createElement("div");
    back.className = "hist-back"; back.id = "histBack"; back.hidden = true;
    back.innerHTML = '<div class="hist-box" role="dialog" aria-modal="true" aria-label="' + esc(tr("History")) + '" data-no-icon>' +
      '<div class="hist-head"><div class="hist-tabs" role="tablist">' +
        '<button type="button" class="hist-tab" role="tab" data-hist-tab="plays">' + icon("history") + "<span>" + esc(tr("History")) + '</span><kbd class="hist-kbd">Ctrl+H</kbd></button>' +
        '<button type="button" class="hist-tab" role="tab" data-hist-tab="downloads">' + icon("download") + "<span>" + esc(tr("Downloads")) + '</span><kbd class="hist-kbd">Ctrl+J</kbd></button>' +
      '</div><button type="button" class="hd-x hist-x" data-hist-close aria-label="' + esc(tr("Close")) + '" data-tip="' + esc(tr("Close (Esc)")) + '">' + X_SVG + "</button></div>" +
      '<div class="hist-tools"><input type="search" class="hist-find" id="histFind" autocomplete="off" spellcheck="false" />' +
        '<span class="hist-count mono" id="histCount"></span><button type="button" class="btn ghost small hist-clear" id="histClear"></button></div>' +
      '<div class="hist-list" id="histList" role="list"></div><p class="hist-foot" id="histFoot"></p></div>';
    document.body.appendChild(back);
    ui = { back: back, list: back.querySelector("#histList"), find: back.querySelector("#histFind") };
    RuachEsc.on(back, close);
    back.addEventListener("mousedown", function (e) { if (e.target === back) close(); });
    back.addEventListener("click", function (e) {
      var b = e.target.closest("[data-hist-tab]");
      if (b) { show(b.dataset.histTab); return; }
      if (e.target.closest("[data-hist-close]")) { close(); return; }
      if (e.target.closest("#histClear")) { clearAsk(tab); return; }
      var st = e.target.closest("[data-hist-stop]");
      if (st) { stopLive(st.dataset.histStop); return; }
      var go = e.target.closest("[data-hist-go]");
      if (go) { goCard(go.dataset.histGo, go.textContent); return; }
      var rt = e.target.closest("[data-hist-rate]");
      if (rt) { rate(rt.dataset.name, +rt.dataset.histRate); return; }
      if (e.target.closest("[data-hist-more]")) { more(); }
    });
    ui.find.addEventListener("input", function () { find = ui.find.value; paint(); });
    ui.list.addEventListener("scroll", function () { if (ui.list.scrollTop + ui.list.clientHeight > ui.list.scrollHeight - 400) more(); });
    return ui;
  }
  function dayKey(t) { var d = new Date(t * 1000); return d.getFullYear() + "-" + d.getMonth() + "-" + d.getDate(); }
  function dayName(t) {
    var d = new Date(t * 1000), today = new Date(), y = new Date(); y.setDate(today.getDate() - 1);
    if (dayKey(t) === dayKey(today.getTime() / 1000)) return tr("Today");
    if (dayKey(t) === dayKey(y.getTime() / 1000)) return tr("Yesterday");
    var o = { weekday: "long", day: "numeric", month: "long" };
    if (d.getFullYear() !== today.getFullYear()) o.year = "numeric";
    try { return new Intl.DateTimeFormat(htmlLang(), o).format(d); } catch (e) { return d.toDateString(); }
  }
  function timeOf(t) { try { return new Intl.DateTimeFormat(htmlLang(), { hour: "2-digit", minute: "2-digit" }).format(new Date(t * 1000)); } catch (e) { return new Date(t * 1000).toTimeString().slice(0, 5); } }
  function rowsOf(k) {
    var q = find.trim().toLowerCase();
    return (data[k] || []).slice().sort(function (a, b) { return b.t - a.t; }).filter(function (x) {
      if (!q) return true;
      var t = findTake(x.name);
      return ((t ? titleOf(t) : "") + " " + (x.title || "") + " " + (x.file || "") + " " + (x.name || "")).toLowerCase().indexOf(q) >= 0;
    });
  }
  function acts(name) {
    var HC = window.HeresyCollection, t = findTake(name);
    if (!t || !HC) return "";
    var r = HC.rating ? HC.rating(name) : 0;
    return (HC.markBtns ? HC.markBtns(name, "hist-act") : "") +
      '<button type="button" class="hist-act" data-hist-rate="1" data-name="' + esc(name) + '" aria-pressed="' + (r > 0) + '" aria-label="' + esc(tr("Like")) + '" data-tip="' + esc(tr("Like")) + '">' + icon("like") + "</button>" +
      '<button type="button" class="hist-act" data-hist-rate="-1" data-name="' + esc(name) + '" aria-pressed="' + (r < 0) + '" aria-label="' + esc(tr("Dislike")) + '" data-tip="' + esc(tr("Dislike")) + '">' + icon("dislike") + "</button>";
  }
  function playSub(x) {
    if (x.through) return tr("to the end") + (x.loops ? " · ×" + (x.loops + 1) : "") + (x.of ? " · " + clock(x.of) : "");
    return tr("stopped at {0} of {1}").replace("{0}", clock(x.left || x.heard)).replace("{1}", clock(x.of));
  }
  function rowHtml(x) {
    var t = findTake(x.name), name = t ? x.name : "", title = t ? titleOf(t) : x.title || x.file || x.name;
    var art = name && window.HeresyArt && window.HeresyArt.url ? window.HeresyArt.url(name) : "";
    var cov = '<span class="hist-cov"' + (art ? ' style="background-image:url(&quot;' + esc(art) + '&quot;)"' : "") + "></span>";
    var head = name ? '<button type="button" class="hist-title" data-hist-go="' + esc(name) + '" translate="no" data-tip="' + esc(tr("Its card in the Librarian")) + '">' + esc(title) + "</button>"
      : '<span class="hist-title is-gone" translate="no">' + esc(title) + "</span>";
    var sub = tab === "plays" ? '<span class="hist-sub' + (x.through ? "" : " is-cut") + '">' + esc(playSub(x)) + (name ? "" : " · " + esc(tr(x.name ? "not in the Studio any more" : "a file of no take"))) + "</span>"
      : '<span class="hist-sub" translate="no">' + esc(x.file || "") + "</span>" + (name || !x.name ? "" : '<span class="hist-sub">' + esc(tr("not in the Studio any more")) + "</span>");
    var right = tab === "plays" ? acts(name) : (x.fmt ? '<span class="hist-fmt mono" translate="no">' + esc(x.fmt.toUpperCase()) + "</span>" : "") + acts(name);
    return '<div class="hist-row" role="listitem" data-id="' + esc(x.id) + '"><time class="hist-time mono">' + esc(timeOf(x.t)) + "</time>" + cov +
      '<span class="hist-main">' + head + sub + (tab === "downloads" ? liveHtml(x.id) + (FSA.gone[x.id] ? goneHtml() : "") : "") + '</span><span class="hist-acts">' + right + "</span></div>";   // HERESY 3135: gone
  }
  function dayHead(t) {                               // the day's name, its count and (the plays) how long they were heard
    var k = dayKey(t), rows = rowsNow.filter(function (x) { return dayKey(x.t) === k; });
    var n = rows.length === 1 ? tr(tab === "plays" ? "1 play" : "1 download") : tr(rows.length + (tab === "plays" ? " plays" : " downloads")), heard = 0;
    if (tab === "plays") rows.forEach(function (x) { heard += x.heard || 0; });
    return '<div class="hist-day" role="presentation"><h4>' + esc(dayName(t)) + '</h4><span class="hist-day-n">' + esc(n) +
      (heard >= 60 ? " \u00b7 " + esc(tr("{0} heard").replace("{0}", clock(heard))) : "") + "</span></div>";
  }
  // newest first, by day; drawn in chunks as the list scrolls (two thousand rows at once would make the window slow to come)
  function paint() {
    if (!ui) return;
    Array.prototype.forEach.call(ui.back.querySelectorAll("[data-hist-tab]"), function (b) { b.setAttribute("aria-selected", b.dataset.histTab === tab ? "true" : "false"); });
    ui.find.placeholder = tr(tab === "plays" ? "Find a title" : "Find a title or a file");
    ui.find.setAttribute("aria-label", ui.find.placeholder);
    var all = data[tab] || [];
    rowsNow = rowsOf(tab);
    $("histClear").textContent = tr(tab === "plays" ? "Clear history" : "Clear downloads");
    $("histClear").disabled = !clearable(tab).length;          // HERESY 3325: only downloads under way: nothing to clear
    $("histCount").textContent = find.trim() ? tr("{0} of {1}").replace("{0}", rowsNow.length).replace("{1}", all.length) : "";
    $("histFoot").textContent = tr(tab === "plays" ? "The last {0} days, at most {1} plays: kept by the Studio, the same in every browser that opens it" : "The last {0} days, at most {1} downloads: kept by the Studio, the same in every browser that opens it")
      .replace("{0}", KEEP[tab].days).replace("{1}", KEEP[tab].most) + (lab === false ? " " + tr("(for now in this browser: the Studio's lab learns the history at its next restart)") : "");
    shown = 0;
    ui.list.innerHTML = rowsNow.length ? "" : '<p class="hist-empty">' + esc(tr(find.trim() ? "Nothing found" : tab === "plays" ? "Nothing played yet" : "Nothing downloaded yet")) + "</p>";
    ui.list.scrollTop = 0;
    more();
  }
  function more() {
    if (!ui || shown >= rowsNow.length) return;
    var end = Math.min(rowsNow.length, shown + CHUNK), html = "";
    var tail = ui.list.querySelector("[data-hist-more]");
    if (tail) tail.remove();
    for (var i = shown; i < end; i++) {
      if (!i || dayKey(rowsNow[i].t) !== dayKey(rowsNow[i - 1].t)) html += dayHead(rowsNow[i].t);
      html += rowHtml(rowsNow[i]);
    }
    var from = shown;
    shown = end;
    if (shown < rowsNow.length) html += '<button type="button" class="btn ghost small hist-more" data-hist-more>' + esc(tr("Older")) + "</button>";
    ui.list.insertAdjacentHTML("beforeend", html);
    if (tab === "downloads") { var ids = rowsNow.slice(from, end).map(function (x) { return x.id; }); loadHandles().then(function () { ids.forEach(checkGone); }); }   // HERESY 3135
  }
  function show(k) {
    tab = k === "downloads" ? "downloads" : "plays";
    build();
    if (ui.back.hidden) {
      ui.back.hidden = false;
      ui.back.dataset.tab = tab;
      // HERESY 3083: what the page holds, drawn at once (as a click on a tab draws it); «Loading…» only while it holds nothing and never had the lab's
      // answer; drawn again when the answer comes, in the tab shown then, the find kept
      if (loaded || (data[tab] || []).length) paint();
      else ui.list.innerHTML = '<p class="hist-empty">' + esc(tr("Loading…")) + "</p>";
      load().then(function () { if (!ui.back.hidden) { var y = ui.list.scrollTop; paint(); ui.list.scrollTop = y; } });
      setTimeout(function () { try { ui.find.focus({ preventScroll: true }); } catch (e) { /* hidden again */ } }, 0);
    } else paint();
    ui.back.dataset.tab = tab;
  }
  function close() { if (ui && !ui.back.hidden) { ui.back.hidden = true; find = ""; ui.find.value = ""; } }
  function isOpen(k) { return !!ui && !ui.back.hidden && (!k || tab === k); }
  function goCard(name, label) {
    if (!findTake(name)) return toast(tr("Not in the Studio any more: “{0}”").replace("{0}", label || name), true);
    close();
    if (H.go) H.go(name);
  }
  function rate(name, v) {
    var HC = window.HeresyCollection;
    if (!HC || !HC.rate) return;
    var next = HC.rating(name) === v ? 0 : v, p = HC.rate(name, next);
    var paintActs = function () { if (!ui) return; Array.prototype.forEach.call(ui.list.querySelectorAll('.hist-row [data-hist-rate][data-name="' + (window.CSS && CSS.escape ? CSS.escape(name) : name) + '"]'), function (b) { var r = HC.rating(name); b.setAttribute("aria-pressed", String(+b.dataset.histRate === 1 ? r > 0 : r < 0)); }); if (HC.paintMarks) HC.paintMarks(name); if (H.changed) H.changed(); };
    paintActs();
    if (p && p.then) p.then(paintActs).catch(function (e) { paintActs(); toast(e && e.message || String(e), true); });
  }
  // HERESY 3325 (Viktor 08.12.2026: «клик по "очистить" удаляет и активное скачивание. А потом по переклику по табу это скачивание на месте»):
  // a download still under way is not history yet: Clear leaves its row and its handle, and takes everything else
  function busy(id) { var L = LIVE[id]; return !!L && (L.state === "pick" || L.state === "wait" || L.state === "run"); }
  function clearable(k) { return (data[k] || []).filter(function (x) { return k === "plays" || !busy(x.id); }); }
  function clearAsk(k) {
    var D = window.HeresyDialog, gone = clearable(k), n = gone.length, keep = (data[k] || []).filter(function (x) { return gone.indexOf(x) < 0; }).map(function (x) { return x.id; });
    if (!n) return Promise.resolve();
    // HERESY 3135: the downloads' handles go with them
    var b = keep.length ? { op: "drop", kind: k, ids: gone.map(function (x) { return x.id; }) } : { op: "clear", kind: k };
    var go = function () {
      if (k !== "plays") { dropHandles(keep); gone.forEach(function (x) { delete LIVE[x.id]; }); }   // HERESY 3325: else load() puts this page's finished ones back
      return send(b).then(function () { if (ui && !ui.back.hidden) paint(); toast(tr(k === "plays" ? "The history of plays is cleared" : "The history of downloads is cleared")); }); };
    var ask = k === "plays" ? tr("Clear the history of plays?\n\nEvery play it keeps goes ({0}); the takes themselves stay.") : tr("Clear the history of downloads?\n\nEvery download it keeps goes ({0}); the files you saved stay where you saved them.");
    ask = ask.replace("{0}", n);
    var p = D && D.confirm ? D.confirm(ask, { ok: tr("Clear it") }) : Promise.resolve(window.confirm(ask));
    return p.then(function (yes) { if (yes) return go(); });
  }
  // Engine → Defaults: its Clear buttons ask first, the window or not; the count comes from the lab
  function clearFromDefaults(k) { return load().then(function () { return clearAsk(k); }); }

  // ------------------------------------------------------------------ the buttons: ☰'s row and Engine → Defaults (Viktor 20.11.2026, ~21:30: none in any
  // player, «пытливые увидят»)
  function sync() { /* nothing of its own to paint since then */ }
  document.addEventListener("click", function (e) {
    var o = e.target.closest && e.target.closest("[data-hist-open]");
    if (o) {
      var pop = $("headMorePop"), hb = $("headMore");
      if (pop && pop.contains(o)) { pop.classList.add("is-hidden"); if (hb) hb.setAttribute("aria-expanded", "false"); }
      if (isOpen(o.dataset.histOpen)) close(); else show(o.dataset.histOpen);
      return;
    }
    var c = e.target.closest && e.target.closest("[data-hist-clear-now]");
    if (c) clearFromDefaults(c.dataset.histClearNow);
  });
  // Ctrl+H and Ctrl+J, any keyboard layout (the key's place: KeyH, KeyJ); the page's keydown comes before the browser's own History and Downloads
  document.addEventListener("keydown", function (e) {
    if (!e.ctrlKey || e.altKey || e.shiftKey || e.metaKey) return;
    var k = e.code === "KeyH" || (!e.code && (e.key || "").toLowerCase() === "h") ? "plays" : e.code === "KeyJ" || (!e.code && (e.key || "").toLowerCase() === "j") ? "downloads" : "";
    if (!k || e.defaultPrevented) return;                          // a song's box keeps its own Ctrl+H, find and replace (heresy-find.js, first)
    e.preventDefault();
    if (document.querySelector(".hd-back.is-on")) return;           // a question open: it is answered first
    if (isOpen(k)) close(); else show(k);
  }, true);

  function init(hooks) { H = hooks || {}; sync(); }
  wire();
  window.HeresyHistory = { init: init, sync: sync, open: show, close: close, isOpen: isOpen, clear: clearAsk, load: load, ask: askPlace,   // HERESY 3135: ask
    fitName: fitFileName, nameBytes: fileNameBytes, NAME_BYTES: FILE_BYTES, NAME_CHARS: FILE_CHARS, size: bytes,   // HERESY 3342: a name a disk takes, for First and second and the checks; 3381: a size as the rows say it
    state: function () { return { lab: lab, cur: cur ? entry(cur) : null, plays: data.plays.length, downloads: data.downloads.length, keep: KEEP }; } };   // for the checks
})();
