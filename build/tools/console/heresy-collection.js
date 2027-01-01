// HERESY 1041: the Librarian, a fourth tab (Viktor, 01.10.2026): every take as a card or a row,
// searched (wildcards * and ?), filtered (what it is, what is made from it, favourites, hidden),
// sorted, grouped in workspaces (as SUNO has them), selected many at once and acted on together:
// favourite, add to or take from a workspace, hide from the list (not deleted), export as a ZIP,
// move to the trash. The trash lists what went there and gives it back, or empties it when asked;
// an automatic empty after 7, 14 or 28 days runs only once chosen. The lab keeps the marks
// (user/collection.json) and the trash (trash/DATE/TAKE); the takes stay the server's.
(function () {
  "use strict";

  // HERESY 1706 (Viktor 22.10.2026: «метку `created` замени на `raw / сырец`»): a take straight from the model is «raw»; its key stays «generated»
  var KINDS = { generated: "raw", imported: "imported", regenerated: "regenerated", rerendered: "re-rendered", project: "DAW project", projectmix: "from a DAW project", dawmix: "from a DAW mix" };   // HERESY 3123; 3161: a take's mix asked as a take
  var DERIVED = { stems: "stems", debuzz: "debuzz", remaster: "remaster", upscale: "upscale", daw: "DAW mix", gate: "Digital Gateway", plugin: "plugin",   // 1802: every kind
    bounce: "bounced in place", midi: "MIDI notes", "midi-export": "MIDI export", "midi-lanes": "MIDI lanes", orchestra: "MIDI orchestra", "audio-lane": "audio lanes" };   // HERESY 3119: the lab's other kinds; 3123: a sound file as a lane
  var VIEW_KEY = "yue2.collView", SORT_KEY = "yue2.collSort", WS_KEY = "yue2.workspace";
  // HERESY 2294 (Viktor 09.11.2026: «для Чтеца будет та же Библиотека, но со своими пространствами, древами и т.п. Кнопка на баре в полосе, где
  // пространство пишется, и где поле поиска. Она переключает библиотекаря между Творец, ОБА, Чтец. Каждый трек принадлежит своему оригиналу Творца
  // или Чтеца, не перемещается из рэлма, но может линковаться. Огранщик также привязывается к оригинальному корню»): two realms in one Library.
  // A take's realm is its root's (the lab says it, r.realm); a workspace's is its top's (d.ws_realm). The switch on the head's bar shows one realm
  // or both, remembered; each realm keeps its own workspace in hand; a take of the other realm in a workspace is a link, and says so
  var REALM_KEY = "yue2.libRealm";
  // the realms are on where the Reader is (its module, or a workspace of its realm): a Studio without it has one Library, as before, and no switch
  function realmsOn() { return !!((window.RuachRooms && window.RuachRooms.read) || (state.wsRealm && Object.keys(state.wsRealm).length)); }
  function realmNow() { if (!realmsOn()) return "off"; var v = recall(REALM_KEY); return v === "reader" || v === "both" ? v : "creator"; }
  function wsRealm(w) { return (state.wsRealm || {})[String(w || "").split(" / ")[0]] === "reader" ? "reader" : "creator"; }
  function rowRealm(r) { return r && r.realm === "reader" ? "reader" : "creator"; }
  function realmWs(w) { var m = realmNow(); return m === "both" || m === "off" || wsRealm(w) === m; }
  function inRealm(r) { var m = realmNow(); return m === "both" || m === "off" || rowRealm(r) === m; }
  function isLink(r) { return realmsOn() && !!state.place && state.place.charAt(0) !== "_" && rowRealm(r) !== wsRealm(state.place); }
  // HERESY 2941 (Viktor 22.11.2026: «внутренние связи и логику по пространствам и их связи по трекам нужно перепроверить и зафиксить»): a take's home is a
  // workspace of its own realm; one of the other realm holds it as a link, never as its home. «Not in a workspace» is a take with no home (a song that
  // stands only as a link in a Narrator's workspace is homeless in the Musician's realm), the same in every count, list, search and menu
  function noWs(r) { return !(r.workspaces || []).some(function (w) { return !realmsOn() || wsRealm(w) === rowRealm(r); }); }
  // HERESY 2941: the realm these takes share, "creator" or "reader"; "" when they belong to both; "creator" while the realms are off
  function takesRealm(list) {
    var seen = {};
    (list || []).forEach(function (n) { seen[rowRealm(rowOf(n))] = 1; });
    var k = Object.keys(seen);
    return !realmsOn() || !k.length ? "creator" : k.length === 1 ? k[0] : "";
  }
  // HERESY 2941 (Viktor 22.11.2026: «в ПЕРЕМЕСТИТЬ в пространство, если песня, и она оригинально принадлежит музыкальному миру, в списке не должны появляться
  // пространства из Чтеца, и наоборот. А вот ДОБАВИТЬ в пространство — это легитимно линковать и в другой мир»): a move the lab refuses for the realm
  // (lab/collection.py ws-move): into a workspace of the other realm, unless the takes came from that realm's workspace (a link moved within it)
  function mixedSaid(list) {
    var m = 0, r = 0;
    (list || []).forEach(function (n) { if (rowRealm(rowOf(n)) === "reader") r++; else m++; });
    return tr("The checked belong to both realms ({0} of the Musician, {1} of the Narrator): a move keeps each take in its realm, so check the takes of one realm").replace("{0}", m).replace("{1}", r);
  }
  function crossMove(w, list, from) {
    if (!realmsOn() || !w || state.ws.indexOf(w) < 0) return false;
    if (from && wsRealm(from) === wsRealm(w)) return false;
    var R = takesRealm(list);
    return !R || R !== wsRealm(w);
  }
  function currentIn(realm) {                    // the realm's own workspace in hand: the one in hand when it is the realm's, else the last it had
    var w = current();
    if (w && wsRealm(w) === realm) return w;
    var k = workable(recall(WS_KEY + "." + realm) || "");
    return k && state.ws.indexOf(k) >= 0 && wsRealm(k) === realm ? k : "";
  }
  function realmBadge(r) {
    if (isLink(r)) return badge(rowRealm(r) === "reader" ? "Linked from the Narrator" : "Linked from the Musician", "k-link");
    return realmNow() === "both" ? badge(rowRealm(r) === "reader" ? "Narrator" : "Musician", "k-realm k-realm-" + rowRealm(r)) : "";
  }
  // HERESY 2298 (Viktor 09.11.2026): one small slider of three positions, as an equalizer's «+6 dB | Bypass | +12 dB»: Creator left, Both middle,
  // Reader right; a click on a position, the knob dragged, or ← →; and each realm comes back to the workspace last open in it
  var REALM_POS = ["creator", "both", "reader"], REALM_NAME = { creator: "Musician", both: "Both", reader: "Narrator" }, PLACE_KEY = "yue2.libPlace", REALM_STEP = 30;
  function paintRealm() {
    var box = document.getElementById("collRealm"), m = realmNow();
    if (!box) return;
    box.hidden = m === "off";
    var i = Math.max(0, REALM_POS.indexOf(m)), k = box.querySelector(".rs-knob");
    box.dataset.pos = REALM_POS[i];
    box.setAttribute("aria-valuenow", String(i));
    box.setAttribute("aria-valuetext", tr(REALM_NAME[REALM_POS[i]]));
    if (k && !box.classList.contains("is-drag")) k.style.transform = "translateX(" + i * REALM_STEP + "px)";
  }
  function setRealm(m) {
    var old = realmNow();
    if (REALM_POS.indexOf(m) < 0 || m === old) { paintRealm(); return; }
    if (old !== "off") store(PLACE_KEY + "." + old, state.place || "");   // the workspace open in the realm left, to come back to
    store(REALM_KEY, m);
    var p = state.place || "";
    var fits = function (w) { return !!w && (w.charAt(0) === "_" || (state.ws.indexOf(w) >= 0 && (m === "both" || wsRealm(w) === m))); };
    // one open that the realm shows stays (Both shows every one; a system place every realm); else the realm's own last, else its own in hand
    if (!(p && (p.charAt(0) === "_" || m === "both" || wsRealm(p) === m))) {
      var back = recall(PLACE_KEY + "." + m) || "";
      state.place = fits(back) ? back : m === "both" ? "" : currentIn(m);
    }
    state.sel = {};
    paintRealm(); paint();
  }
  function realmBar() {
    var tools = document.getElementById("collHeadTools"), q = document.getElementById("collSearch");
    if (!tools || document.getElementById("collRealm")) return;
    var box = document.createElement("span");
    box.id = "collRealm"; box.className = "coll-realm"; box.tabIndex = 0;
    box.setAttribute("role", "slider"); box.setAttribute("aria-label", tr("Realm")); box.setAttribute("aria-valuemin", "0"); box.setAttribute("aria-valuemax", "2");
    box.dataset.tip = "The Library's realm: Musician on the left, Both in the middle, Narrator on the right (click a position, drag the knob, or press \u2190 \u2192). A take stays in its root's realm; what the Refiner makes with a Narrator's take in it is the Narrator's; Add to workspace links a take into the other realm's workspace, a move never takes it there";
    // HERESY 2298: the track, a dot at each position, the knob with the realm's sign (a note, both, a word said); three hit zones over the thirds
    box.innerHTML = '<svg class="rs-svg" viewBox="0 0 88 22" width="88" height="22" aria-hidden="true" focusable="false">' +
      '<rect class="rs-track" x="1" y="3" width="86" height="16" rx="8"/><circle class="rs-dot" cx="14" cy="11" r="1.7"/><circle class="rs-dot" cx="44" cy="11" r="1.7"/>' +
      '<circle class="rs-dot" cx="74" cy="11" r="1.7"/><g class="rs-knob"><circle class="rs-ball" cx="14" cy="11" r="7.5"/>' +
      '<path class="rs-i rs-i-creator" d="M15 6.6v5.7a1.6 1.6 0 1 1-1-1.5V6.6zM15 6.6l2.2 1.1v1.3L15 7.9z"/>' +
      '<path class="rs-i rs-i-both" d="M10.6 9h6.8M10.6 13h6.8"/>' +
      '<path class="rs-i rs-i-reader" d="M10.4 7.6h7.2a.9.9 0 0 1 .9.9v3.4a.9.9 0 0 1-.9.9h-3.9l-2 1.6v-1.6h-1.3a.9.9 0 0 1-.9-.9V8.5a.9.9 0 0 1 .9-.9z"/></g></svg>' +
      REALM_POS.map(function (k, i) { return '<span class="rs-hit" data-realm="' + k + '" style="left:' + (i * 100 / 3) + '%"></span>'; }).join("");
    var drag = null, dragged = false;
    box.addEventListener("click", function (e) {
      var b = e.target.closest("[data-realm]");
      if (dragged) { dragged = false; return; }                  // a drag ends where the knob was let go, not where the click landed
      if (b) setRealm(b.dataset.realm);
    });
    box.addEventListener("keydown", function (e) {
      var i = REALM_POS.indexOf(realmNow()), to = e.key === "ArrowLeft" ? i - 1 : e.key === "ArrowRight" ? i + 1 : e.key === "Home" ? 0 : e.key === "End" ? 2 : -9;
      if (to === -9) return;
      e.preventDefault();
      setRealm(REALM_POS[Math.max(0, Math.min(2, to))]);
    });
    box.addEventListener("pointerdown", function (e) {
      if (e.button !== 0) return;
      var r = box.getBoundingClientRect();
      drag = { x0: e.clientX, left: r.left, id: e.pointerId, on: false };
    });
    box.addEventListener("pointermove", function (e) {
      if (!drag || e.pointerId !== drag.id) return;
      if (!drag.on && Math.abs(e.clientX - drag.x0) < 4) return;
      if (!drag.on) { drag.on = true; box.classList.add("is-drag"); try { box.setPointerCapture(e.pointerId); } catch (x) { /* gone */ } }
      var k = box.querySelector(".rs-knob"), x = Math.max(0, Math.min(2 * REALM_STEP, e.clientX - drag.left - 14));
      if (k) k.style.transform = "translateX(" + x + "px)";
      drag.at = x;
    });
    function dragEnd(e) {
      if (!drag || e.pointerId !== drag.id) return;
      var was = drag;
      drag = null;
      box.classList.remove("is-drag");
      if (!was.on) return;
      dragged = true;
      setTimeout(function () { dragged = false; }, 0);
      setRealm(REALM_POS[Math.round((was.at || 0) / REALM_STEP)]);
      paintRealm();
    }
    box.addEventListener("pointerup", dragEnd);
    box.addEventListener("pointercancel", dragEnd);
    tools.insertBefore(box, q && q.parentNode === tools ? q : tools.firstChild);
    var st = document.createElement("style");
    st.textContent = ".coll-realm { position: relative; display: inline-block; flex: none; width: 88px; height: 22px; cursor: pointer; touch-action: none; border-radius: 11px; vertical-align: middle; }" +
      " .coll-realm:focus-visible { outline: 2px solid var(--amber, currentColor); outline-offset: 2px; } .coll-realm .rs-svg { display: block; overflow: visible; }" +
      " .coll-realm .rs-track { fill: var(--sunk, rgba(0,0,0,.08)); stroke: var(--line-strong, currentColor); stroke-width: 1; }" +
      " .coll-realm .rs-dot { fill: var(--muted, currentColor); opacity: .7; } .coll-realm .rs-knob { transition: transform .2s cubic-bezier(.3,.7,.3,1.2); }" +
      " .coll-realm.is-drag .rs-knob { transition: none; } .coll-realm .rs-ball { fill: var(--amber, #a01e32); stroke: var(--amber-edge, transparent); stroke-width: 1; }" +
      " .coll-realm:hover .rs-ball { fill: var(--amber-hi, var(--amber, #a01e32)); } .coll-realm .rs-i { display: none; fill: var(--on-amber, #fff); stroke: none; }" +
      " .coll-realm .rs-i-both { fill: none; stroke: var(--on-amber, #fff); stroke-width: 1.6; stroke-linecap: round; }" +
      " .coll-realm[data-pos=creator] .rs-i-creator, .coll-realm[data-pos=both] .rs-i-both, .coll-realm[data-pos=reader] .rs-i-reader { display: inline; }" +
      " .coll-realm .rs-hit { position: absolute; top: 0; bottom: 0; width: 33.34%; }" +
      " .coll-badge.k-link::before { content: \"\\1F517  \"; } .coll-badge.k-realm-reader { border-style: dashed; }";
    document.head.appendChild(st);
    paintRealm();
  }
  // HERESY 1685 (Viktor 21.10.2026: «прикрути ручку для сворачивания подкатегорий»): the workspaces whose sections are folded out of the column
  var SECFOLD_KEY = "yue2.collSecFold";
  // HERESY 3141 (Viktor 01.12.2026, night: «будет свёртываться одно большое пространство, не занимая вертикального пространства в списке»): a 💎 model's
  // root (💎 YuE2-3B, 💎 FTW-4.6B: its sets under it) is folded until it is opened, and kept open once it is (yue2.collSecOpen)
  var SECOPEN_KEY = "yue2.collSecOpen", DIAMOND_ROOT = /^\s*\uD83D\uDC8E\s*(YuE2|FTW)-[\d.]+B$/;
  // HERESY 3148 (Viktor 02.12.2026: «"YuE2 vs Others" смести ниже остальных 💎 пространств»): the Ring, «💎 YuE2 vs Others», a song a section (the battle's
  // library_placement.py adds the other engines' takes there), stays a root of its own, left out of 3141's nesting (lab/diamond.py): folded as the models'
  // roots are, and at the very foot of the tree, below every other 💎 top (treeRank)
  var DIAMOND_RING = /^\s*\uD83D\uDC8E\s*YuE2 vs Others$/;
  function isDiamondRoot(w) { return DIAMOND_ROOT.test(w) || DIAMOND_RING.test(w); }
  function secOpened() { try { var v = JSON.parse(recall(SECOPEN_KEY) || "[]"); return Array.isArray(v) ? v : []; } catch (e) { return []; } }
  function diamondRoots() { return (state.ws || []).filter(isDiamondRoot); }
  function secStored() { try { var v = JSON.parse(recall(SECFOLD_KEY) || "[]"); return Array.isArray(v) ? v : []; } catch (e) { return []; } }
  function secFolded() {
    var v = secStored(), open = secOpened();
    return v.concat(diamondRoots().filter(function (w) { return open.indexOf(w) < 0 && v.indexOf(w) < 0; }));
  }
  function secFold(w) {
    if (isDiamondRoot(w)) {                          // HERESY 3141: a 💎 root opens and shuts by its own list (3148: the Ring too)
      var op = secOpened(), k = op.indexOf(w);
      if (k < 0) op.push(w); else op.splice(k, 1);
      store(SECOPEN_KEY, JSON.stringify(op));
      store(SECFOLD_KEY, JSON.stringify(secStored().filter(function (x) { return x !== w; })));
      paintSide();
      return;
    }
    var shut = secStored(), i = shut.indexOf(w);
    if (i < 0) shut.push(w); else shut.splice(i, 1);
    store(SECFOLD_KEY, JSON.stringify(shut));
    paintSide();
  }
  // HERESY 1167 (Viktor: «`Sourced for Regeneration` исключай из выбора как рабочий воркспейс. Даже если в Библиотеке
  // выбрал, генерация у Творца идёт в родительский»): such a section is never the workspace in hand; its parent is
  function workable(w) { var p = String(w || "").split(" / "); return p.length > 1 && p[p.length - 1] === "Sourced for Regeneration" ? p.slice(0, -1).join(" / ") : String(w || ""); }
  function current() { var w = workable(recall(WS_KEY) || ""); return state.ws.indexOf(w) >= 0 ? w : ""; }
  var state = { rows: [], ws: [], trashDays: 0, place: "", q: "", kinds: {}, derived: {}, sel: {}, last: null,
                trash: [], tsel: {}, artBin: null, artBinErr: "", asel: {}, hooks: null, loaded: false };   // 1337: the art's trash, its ticked
  function $(id) { return document.getElementById(id); }
  function tr(s) { return window.RuachI18n ? window.RuachI18n.t(s) : s; }   // HERESY 1339: counts said inside a sentence
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function recall(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function store(k, v) { try { localStorage.setItem(k, v); } catch (e) { /* private */ } }
  // HERESY 1057: the Studio's own dialogs (heresy-dialog.js)
  function ask(text, opts) { return window.HeresyDialog.confirm(text, opts); }
  // HERESY 1167 (Viktor: «Укорачиваю до… 32 символа макс. Исправь лимиты везде»): 32 characters on each level of a
  // workspace's path (the lab says the same, and takes a name already there as it is)
  var WS_PART = 56;   // 09.11.2026: 56 by his word (was 32)
  function askName(text, value, opts) {
    opts = Object.assign({ max: WS_PART, name: true }, opts || {});   // HERESY 2462: every name asked here keeps the names' rule, said in the dialog
    return window.HeresyDialog.prompt(text, value, opts).then(function (v) { return (v || "").trim(); });
  }
  function toast(t, bad) { state.hooks && state.hooks.toast(t, bad ? "bad" : ""); }
  // HERESY 2919 (Viktor 20.11.2026, the mockup's variant A: «мой выбор — A»): a workspace's name asked with its emoji, a button inside the field before
  // the name (heresy-dialog.js, heresy-wsemoji.js) -> {name, emoji} or null. An emoji typed at the name's start with none chosen is taken as the
  // emoji (one at the start: the rule of the mockup); one of the Studio's own marks stays in the name
  function wsUsed() {
    var seen = {}, out = [];
    Object.keys(state.wsEmoji || {}).map(function (k) { return state.wsEmoji[k]; }).concat(state.ws.map(function (w) { return window.HeresyWsEmoji ? window.HeresyWsEmoji.lead(wsLeaf(w)).emoji : ""; }))
      .forEach(function (e) { var b = e && window.HeresyWsEmoji ? window.HeresyWsEmoji.bare(e) : ""; if (b && !window.HeresyWsEmoji.reserved(e)) { seen[b] = (seen[b] || 0) + 1; if (seen[b] === 1) out.push(e); } });
    return out.sort(function (a, b) { return seen[window.HeresyWsEmoji.bare(b)] - seen[window.HeresyWsEmoji.bare(a)]; }).slice(0, 24);
  }
  function askWs(text, name, emoji, opts) {
    var em = { value: emoji || "", section: !!(opts && opts.section), used: wsUsed() };
    return askName(text, name, Object.assign({}, opts || {}, { emoji: em })).then(function (v) {
      if (!v) return null;
      var e = em.value || "", HEm = window.HeresyWsEmoji;
      if (!e && HEm) { var ld = HEm.lead(v); if (ld.emoji && ld.rest && !HEm.reserved(ld.emoji)) { e = ld.emoji; v = ld.rest.trim(); } }
      return { name: v, emoji: e };
    });
  }
  // HERESY 2181 (the cache stage's «For Viktor»): /lab/catalog was asked twice at every load, here and by the instruments' sheet, at the same moment:
  // one ask shared while it is on its way, never kept after it answers (a load after a move must read the lab anew); its failure is each caller's own
  // (the integration's suite: an ask that never answers, a stalled link, held every load after it for good: the Librarian stopped reading the lab
  // until the page was reloaded; a shared ask older than 3 s, longer than the page load that shares it (about 1.2 s), is no longer waited on, and the next load asks anew)
  // HERESY 2219 (the integration's suite: «not held: a lock on another workspace» read the lock of the ask before): an ask on its way when the lab changed
  // (a take landed, ruach-catalog, or a write of the page's own) answers what was there before the change; a load after it asks anew, never shares the older one
  var catalogAsked = null, catalogAt = 0, catalogGen = 0, catalogAskedGen = -1;
  function catalog() {
    var now = Date.now();
    if (!catalogAsked || now - catalogAt > 3000 || catalogAskedGen !== catalogGen) {
      var asked = catalogAsked = api("/catalog"), done = function () { if (catalogAsked === asked) catalogAsked = null; };
      catalogAt = now; catalogAskedGen = catalogGen;
      asked.then(done, done);
    }
    return catalogAsked;
  }
  window.ruachCatalog = catalog;
  function api(path, body, keep) {   // keep (HERESY 2158): sent with keepalive, so a page going hidden or away still sends it
    var opt = body === undefined ? {} : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) };
    if (keep && body !== undefined) opt.keepalive = true;
    if (body !== undefined) catalogGen++;          // HERESY 2219: a write: the catalog ask on its way is from before it
    return fetch("/lab" + path, opt).then(function (r) { return r.json().then(function (b) { if (!r.ok && r.status !== 202) { var e = new Error(b.error || r.status); e.status = r.status; e.lease = !!(b && b.lease); throw e; } return b; }); })   // HERESY 2158: e.lease, the lease's refusal
      .then(function (b) {
        // HERESY 1168 (Viktor 06.10.2026: «Когда трек "Move to Trash"… и если проигрывается в данный момент, сразу снимай его
        // с проигрыша»): whichever way takes go to the trash (a card's menu, the checked ones, a workspace deleted), the page
        // hears which went
        if (path === "/trash" && body && body.op === "move" && b && b.moved && b.moved.length && state.hooks && state.hooks.trashed) state.hooks.trashed(b.moved);
        return b;
      });
  }

  // HERESY 2028 (Viktor 02.11.2026: «В поиск у Библиотекаря добавь простой regex для рваного матча типа "милости * 0.6", "милост * !0.75"»): the words
  // found anywhere, in any order; with «*» (any run) or «?» (one character) a pattern found anywhere, its words in their order («милости * 0.6»);
  // «!word» leaves out a take that has it in any of its fields («милост * !0.75»). Case and accents ignored. m(fields): a string or a list of them
  function fold(s) { return String(s || "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase(); }
  // HERESY 2048 (Viktor: «Поиск по авто-раскладке EN-RU-EN… многие русскоязычные будут благодарны»): the same keys in the other layout
  var LAYOUT_EN = "qwertyuiop[]asdfghjkl;'zxcvbnm,.`";
  var LAYOUTS = ["йцукенгшщзхъфывапролджэячсмитьбюё", "йцукенгшщзхїфівапролджєячсмитьбю'", "йцукенгшўзх'фывапролджэячсмітьбюё"];   // ru, uk, be
  function relaid(q) {
    var out = [], low = String(q || "").toLowerCase();
    if (!/[a-z\u0400-\u04ff]/.test(low) || /!/.test(low)) return out;
    LAYOUTS.forEach(function (L) {
      var to = "", back = "";
      for (var i = 0; i < low.length; i++) {
        var c = low.charAt(i), a = LAYOUT_EN.indexOf(c), b = L.indexOf(c);
        to += a >= 0 ? L.charAt(a) : c;
        back += b >= 0 ? LAYOUT_EN.charAt(b) : c;
      }
      [to, back].forEach(function (x) { if (x !== low && out.indexOf(x) < 0) out.push(x); });
    });
    return out;
  }
  // HERESY 3327: a word of letters and digits both (v9, s144, x3, 5c, м9) and no ID's look (2058: «1e53bb», «180155» stay pieces of an ID)
  function codeWord(w) { return /^(?=\S*\p{L})(?=\S*\p{N})[\p{L}\p{N}]+$/u.test(w) && !idQuery(w); }
  // HERESY 3330: a code's kind, its letters before its digits (v for v9 and v3s, s for s144, yue for yue2), or after them when it begins with a digit (b for 3b)
  function codeKind(w) { var m = /^\p{L}+/u.exec(w) || /\p{L}+$/u.exec(w); return m ? m[0] : ""; }
  // HERESY 3330: m(fields, places): fields, a take's own words (its title, its ID, its note: a string or a list of them); places, the names of the
  // workspaces and sections it is in (each a path, its levels parted by « / »), when the caller has them. Everything folded once, for every layout's try
  function matcher(q) {
    var own = matcher1(q), alts = relaid(q).map(matcher1);
    return function (fields, places) {
      var mine = (Array.isArray(fields) ? fields : [fields]).map(fold), at = (places || []).map(fold);
      var F = { own: mine, all: mine.concat(at), levels: [].concat.apply([], at.map(function (p) { return p.split(SEP); })) };
      return own(F) || alts.some(function (m) { return m(F); });
    };
  }
  function matcher1(q) {
    var esc = function (w) { return w.replace(/[.+^${}()|[\]\\]/g, "\\$&").replace(/\*/g, ".*").replace(/\?/g, "."); };
    // HERESY 3327: a short code of letters and digits (v9, s144, x3, 5c, mp3) is a whole token, never a piece of a longer one: v9 never finds v90 or v9s;
    // a word of letters alone stays a piece («милост» finds «милости»), an ID's part stays a piece (2058)
    // HERESY 3330 (the verifier of 3327: «1e53», «e53bb», «53bb» no longer found «20261104-180155-blind-1e53bb», and the take went out of sight while its
    // tail was typed): a code of hex letters and digits is also a piece of an ID's hex tail (a run of six or more of them with a digit and a letter), as 2058 had it
    var tails = function (s, w) {
      return (s.match(/[\p{L}\p{N}]+/gu) || []).some(function (t) { return t.length >= 6 && /^[0-9a-f]+$/.test(t) && /\d/.test(t) && /[a-f]/.test(t) && t.indexOf(w) >= 0; });
    };
    var test = function (w) {
      if (/[*?]/.test(w)) { var re = new RegExp(esc(w)); return function (s) { return re.test(s); }; }
      if (codeWord(w)) {
        var whole = new RegExp("(^|[^\\p{L}\\p{N}])" + w + "(?![\\p{L}\\p{N}])", "u"), hex = /^[0-9a-f]+$/.test(w);
        return function (s) { return whole.test(s) || (hex && tails(s, w)); };
      }
      return function (s) { return s.indexOf(w) >= 0; };
    };
    var not = [], typed = [];
    // HERESY 3330 (the verifier of 3327: the take's own words first, the places' names only when no take answered, took 🧪's takes away as soon as one title
    // held 🧪, against 1167 and 2919b, and still let «v9 против» bring the v4 takes): each word on its own again, every field of a take at once as 2028 had
    // it, a workspace's or section's name as its takes' own (1167, 2919b); only a code is weighed. A level of a place's name answers for a code it holds when
    // it holds no other code of its kind that the search does not hold too: «v4 против v9 · NAR на настоящих кодах» names two codes, so neither v9 nor v4
    // alone finds its takes, only their own words do; «Миша · P2 v2 s144» answers for v2 and s144; «v4 v9» typed together, or the name in quotes, finds them all
    // HERESY 3392 (the re-verifier of 3330: «v9 !v4» found nothing inside «v4 против v9 · …», the v9 typed made the name answer for the v4 left out): a word
    // left out is weighed alone (out), as it finds when it is typed by itself: only the codes looked for make another of their kind no foreign one
    // HERESY 3393 (the re-verifier of 3392: «bf1*» inside «Декодер · F32, BF16, F16, Q8» found 12 of its 16 takes, the BF16 the pattern meets counted as
    // foreign to it): mine, the codes of the level the word meets there itself (BF16 for «bf1*», v90 for «v9?»), are its own, and their kind is weighed too
    var foreign = function (lvl, codes, out, mine) {
      var ks = mine && mine.length ? codes.concat(mine) : codes;
      return (lvl.match(/[\p{L}\p{N}]+/gu) || []).some(function (t) {
        return ks.indexOf(t) < 0 && (out || typed.indexOf(t) < 0) && codeWord(t) && ks.some(function (c) { return codeKind(c) === codeKind(t); });
      });
    };
    var everywhere = function (t) { return function (F) { return F.all.some(t); }; };
    var weighed = function (t, codes, out, meets) { return function (F) { return F.own.some(t) || F.levels.some(function (l) { return t(l) && !foreign(l, codes, out, meets && meets(l)); }); }; };
    // HERESY 3392 (the re-verifier of 3330: «v9*» brought all twenty takes of «v4 против v9 · …», v4 and originals too): a pattern of codes alone (v9*, *v9,
    // v4*v9) is weighed by them as the codes are; a pattern with any other word in it is found as typed, as before
    // HERESY 3393 (the re-verifier of 3392: «v3*v3s» inside «Декодеры v1, v3, v3s (07.12)» and «f32*bf16» inside «Декодер · F32, BF16, F16, Q8» found nothing,
    // 24 and 16 on 3327 and 3330, their v1 and F16 foreign): only a pattern of one code is weighed (v9*, *v9, bf1*, v9?), the codes of a level holding that
    // code its own; a pattern of two codes or more spells a piece of the name, as words in quotes do, and is found as typed (v3*v3s, f32*bf16, v4*v9)
    var codesOf = function (w) { var ps = w.split(/[*?\s]+/).filter(Boolean); return ps.length === 1 && codeWord(ps[0]) ? ps : []; };
    var holding = function (c) { return function (l) { return (l.match(/[\p{L}\p{N}]+/gu) || []).filter(function (t) { return t !== c && t.indexOf(c) >= 0 && codeWord(t); }); }; };
    var word = function (w, out) {
      var t = test(w), pat = /[*?]/.test(w), codes = pat ? codesOf(w) : codeWord(w) ? [w] : [];
      return codes.length ? weighed(t, codes, out, pat ? holding(codes[0]) : null) : everywhere(t);
    };
    // HERESY 2095 (Viktor 05.11.2026: «При "seed 1" запросе выводит оба сида первый и второй, а должно же фильтровать»): a word of digits is a
    // whole number, never a piece of a longer one (a «1» sits in nearly every title: 01, the dates), and typed after a word it goes with that
    // word: «seed 1» is seed, at most three signs, then 1 («seed 1», «seed: 1», «seed1»), never seed 12 or seed 2 beside a card 01
    // HERESY 2130 (the audit of 06.11.2026: «Поиск после HERESY 2095 зависит от порядка слов»): the number goes with the word before it only in a take where
    // that word is followed by a number («seed 1»: seed 1, never seed 2 or seed 12); where the word stands without one («love song 2026», «фолк-фьюжн · №8»)
    // the number is found anywhere, whole, as the words are: in any order. Each test is asked of a take's fields together
    var number = function (n, before) {
      var whole = new RegExp("(^|[^\\p{N}])" + n + "(?![\\p{N}])", "u");
      if (!before || /^\d+$/.test(before)) return everywhere(function (s) { return whole.test(s); });
      var w = before.replace(/[.+^${}()|[\]\\*?]/g, "\\$&");
      var glued = new RegExp(w + "[^\\p{L}\\p{N}]{0,3}" + n + "(?![\\p{N}])", "u"), numbered = new RegExp(w + "[^\\p{L}\\p{N}]{0,3}\\p{N}", "u");
      return function (F) {
        var all = F.all;
        if (all.some(function (s) { return glued.test(s); })) return true;
        return !all.some(function (s) { return numbered.test(s); }) && all.some(function (s) { return whole.test(s); });
      };
    };
    // HERESY 3327 (Viktor 08.12.2026: «По запросу "настоящих кодах v9" мне выдало и "настоящих кодах v4"»): a phrase in quotes ("…", «…», “…”) is found as
    // typed, its words together and in their order, inside one field (a code or a number at its edge whole: "кодах v9" never finds «кодах v90»); !"…" leaves
    // out a take that has it. A quote left open runs to the end, as it stands while it is typed; * and ? inside quotes are themselves
    var said = [], s = fold(q).replace(/[«»“”„]/g, "\"");
    s = s.replace(/(^|\s)(!?)"([^"]*)("|$)/g, function (all, lead, bang, p) {
      var ws = p.trim().split(/\s+/).filter(Boolean);
      if (!ws.length) return " ";
      var edge = function (w) { return codeWord(w) || /^\d+$/.test(w); };
      var re = new RegExp((edge(ws[0]) ? "(^|[^\\p{L}\\p{N}])" : "") + ws.map(function (w) { return w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"); }).join("\\s+") +
        (edge(ws[ws.length - 1]) ? "(?![\\p{L}\\p{N}])" : ""), "u");
      var t = function (x) { return re.test(x); }, codes = ws.filter(codeWord);   // HERESY 3330: a phrase that holds a code is weighed as the code is
      if (!bang) typed = typed.concat(codes);
      // HERESY 3392 (the re-verifier of 3330: «"против v9"» found none of the twenty takes of «v4 против v9 · …», whose name holds it as typed): words in
      // quotes are found as typed, in a place's name too; quotes round codes alone («"v9"», «"p2 v2"») weigh them as the codes typed bare are
      (bang ? not : said).push(codes.length && codes.length === ws.length ? weighed(t, codes, bang) : everywhere(t));
      return " ";
    });
    // HERESY 3330: a quote left on a word's edge that opens no phrase («вздохнул»» copied from a title) is no letter of it
    var words = s.trim().split(/\s+/).map(function (w) { return w.replace(/^"+|"+$/g, ""); }).filter(Boolean), yes = [];
    words.forEach(function (w) { if (w.charAt(0) === "!") { if (w.length > 1) not.push(word(w.slice(1), true)); } else yes.push(w); });   // HERESY 3392: out
    typed = typed.concat(yes.filter(codeWord));                         // HERESY 3330: the codes the search holds, which no place's name makes foreign
    yes.forEach(function (w) { if (/[*?]/.test(w)) typed = typed.concat(w.split(/[*?]+/).filter(codeWord)); });   // HERESY 3392: a pattern's codes too
    var good = yes.some(function (w) { return /[*?]/.test(w); })
      ? [word(yes.join(" ").replace(/\s*\*\s*/g, "*"))]   // the pattern whole: its words in their order, a « * » any run between them (3392: weighed when it is codes alone)
      : yes.map(function (w, i) { return /^\d+$/.test(w) ? number(w, yes[i - 1]) : word(w); });   // HERESY 2095
    good = good.concat(said);                                           // HERESY 3327: each phrase as one more word, all of them needed
    if (!good.length && !not.length) return function () { return true; };
    // HERESY 2028: «!word» leaves a take out whichever of its fields has it (HERESY 3330: a code, as it finds)
    return function (F) { return good.every(function (t) { return t(F); }) && !not.some(function (t) { return t(F); }); };
  }

  // HERESY 2058 (Viktor 04.11.2026: «Как мне узнать, где проба 1e53bb? Прикрути поиск в библиотекаре по ID проб и будет нам счастье»): a search that
  // looks like a take's ID (its folder's name or a part of it: «20261104-180155», the time «180155», a blind take's tail «1e53bb») looks through every
  // take wherever it lives (every workspace and none, hidden, archived, frozen), whatever place is open and whatever is ticked; each card found says
  // where it lives, and a click there opens that place with the take in sight
  function idQuery(q) {
    var s = String(q || "").trim().toLowerCase();
    if (!s || !/^[a-z0-9-]+$/.test(s)) return "";
    return /\d{6}/.test(s) || /(^|-)(?=[0-9a-f]*\d)(?=[0-9a-f]*[a-f])[0-9a-f]{6}(-|$)/.test(s) ? s : "";
  }
  function foundAt(r) {
    var at = r.workspaces.map(function (w) { return [w, (archivedWs(w) ? "🗄 " : frozenWs(w) ? "❄ " : "") + wsShow(w), true]; });   // HERESY 2919: with their emoji
    if (noWs(r)) at.push(["__none", "Not in a workspace", false]);   // HERESY 2941: no home in its realm
    if (r.hidden && !r.frozen && !r.archived) at.push(["__hidden", "Hidden", false]);
    return '<div class="coll-found"><span class="coll-found-cap">Where it lives:</span>' + at.map(function (a) {
      return '<button type="button" class="coll-found-at" data-found-at="' + esc(a[0]) + '" data-found-name="' + esc(r.name) + '" data-tip="Open it there">' +
        (a[2] ? '<span translate="no">' + esc(a[1]) + "</span>" : esc(a[1])) + "</button>";
    }).join("") + "</div>";
  }
  function openFound(name, place) {
    state.q = ""; $("collSearch").value = ""; state.kinds = {}; state.derived = {};
    openPlace(place);
    var eye = $("collReveal");
    if (!shown().some(function (x) { return x.name === name; }) && !state.reveal && eye) eye.click();   // hidden or disliked: the eye brings it, dimmed
    else paint();
    bringIn(name);
    var card = document.querySelector('#collGrid .coll-card[data-name="' + (window.CSS && CSS.escape ? CSS.escape(name) : name) + '"]');
    if (!card) return;
    card.scrollIntoView({ block: "center", behavior: "smooth" });
    card.classList.add("is-flash");
    setTimeout(function () { card.classList.remove("is-flash"); }, 1800);
  }

  // HERESY 1167 (Viktor: «thumbdown не убирает трек из списка»): a catalog asked for before a rating was given and answered
  // after it is only older, not truer: the ratings given since stay as given (the lab has them)
  var rated = {}, rateSeq = 0;
  // HERESY 1802 (Viktor 27.10.2026: «после того как я поставил лайк… по клику на звёздочку нужно ждать иногда до 10 секунд, пока станет активной»): a
  // like's answer is the whole list as the lab read it when the like was asked; a star (a 🔥, a 💎) set while it travelled was not in it, and the
  // list put it out again until the next reload. What is set here is held as the ratings are, by its turn: a list older than it keeps it
  var held = {};
  // HERESY 2128 (the audit of 06.11.2026: «Заметка в листе откатывается от клика 👍/⭐, и следующая клавиша пишет старый текст поверх»): a note typed and
  // not yet the lab's (waiting its 900 ms, or on its way) is newer than any list, whenever that list was asked: {name: {text, timer, flight}}
  var notePend = {}, noteSent = {};
  function remember(name, value) { rated[name] = { v: value, seq: ++rateSeq }; }
  function hold(name, field, v) { (held[name] = held[name] || {})[field] = { v: v, seq: ++rateSeq }; }
  function fresh(rows, asked) {
    (rows || []).forEach(function (r) {
      var x = rated[r.name]; if (x && x.seq > asked) r.rating = x.v;
      var h = held[r.name]; if (h) Object.keys(h).forEach(function (f) { if (h[f].seq > asked) r[f] = h[f].v; });
      var p = notePend[r.name]; if (p) r.note = p.text;   // HERESY 2128
    });
    return rows;
  }
  var actsDone = 0;                                // HERESY 2130: the lab's answers to act(), counted: a list asked before one of them is older than it
  // HERESY 2154: the gone places this device has been told of (a ruach.* key: heresy-settings.js mirrors only yue2.*, so it never reaches another device)
  var GONE_KEY = "ruach.placeGone";
  function goneSaid() { try { var v = JSON.parse(recall(GONE_KEY) || "[]"); return Array.isArray(v) ? v.filter(function (w) { return typeof w === "string"; }) : []; } catch (e) { return []; } }
  function goneMark(list) { store(GONE_KEY, JSON.stringify(list.slice(-50))); }
  function load() {
    var asked = rateSeq, acts = actsDone;
    // HERESY 1846: with the catalog, the takes timed already and whether each is sung to its end (a lab without it: none marked)
    // HERESY 2130 (the audit of 06.11.2026): a read that fails otherwise keeps the marks read before and says so once: «every take heard to its end» was
    // what a lab in trouble said, the END NOT SUNG chips gone exactly when they matter
    var marks = function (path) { return api(path).catch(function (e) { return e && e.status === 404 ? { marks: {} } : { failed: e }; }); };
    // HERESY 2166 (Viktor 06.11.2026: «Абсолютно все мелочи закрываем»; creator-NOTES open 5): a Studio whose lab has no Librarian (404) was asked all three
    // again at every finished run (landed); once it has said 404, the catalog is asked alone first and the marks only when it answers (2181: the one shared ask)
    var asking = state.loadStatus === 404
      ? catalog().then(function (d) { return Promise.all([d, marks("/sung/marks"), marks("/tail/marks")]); })
      : Promise.all([catalog(), marks("/sung/marks"), marks("/tail/marks")]);
    return asking.then(function (both) {   // HERESY 2056: and what the tail guard heard
      var d = both[0], bad = [both[1], both[2]].filter(function (x) { return x && x.failed; });
      state.sung = both[1] && both[1].failed ? state.sung || {} : (both[1] && both[1].marks) || {};
      state.tail = both[2] && both[2].failed ? state.tail || {} : (both[2] && both[2].marks) || {};
      if (bad.length && !state.marksBad) toast("The sung marks could not be read: " + ((bad[0].failed && bad[0].failed.message) || bad[0].failed) + ". The cards keep the ones read before", true);
      state.marksBad = bad.length > 0;
      if (window.HeresyVoice) window.HeresyVoice.refresh();   // HERESY 3530
      if (window.ruachPaintUnsung) window.ruachPaintUnsung();   // HERESY 1854
      state.rows = fresh(d.takes || [], asked); state.ws = d.workspaces || []; state.wsRealm = d.ws_realm || {}; /* HERESY 2294 */ state.trashDays = d.trash_days || 0; state.loaded = true; state.locks = d.locks || {}; state.pins = d.pins || {};
      state.loadStatus = 200;                      // HERESY 1434
      state.loadError = "";                        // HERESY 2169
      state.frozen = d.frozen || [];               // HERESY 1166
      state.archived = d.archived || [];           // HERESY 2049
      state.albums = d.albums || [];               // HERESY 2050
      state.blind = d.blind || [];                 // HERESY 1874
      state.playlist = d.playlist || [];   // HERESY 1731; 2019 (D1): its crossfade gone, as from the player in 1990
      state.wsNotes = d.ws_notes || {};            // HERESY 1802
      state.wsEmoji = d.ws_emoji || {};            // HERESY 2919: each workspace's own emoji
      // HERESY 2919c: the one-time upgrade (the lab's migration) said once on this device (a ruach.* key: never mirrored to the others), when it moved any
      var up = d.ws_emoji_upgraded;
      if (up && up.at && up.emoji > 0 && recall("ruach.wsEmojiSaid") !== String(up.at)) {
        store("ruach.wsEmojiSaid", String(up.at));
        toast(tr("{0} workspaces now show their emoji in its own column").replace("{0}", up.emoji));
      }
      followMoved(d.ws_moved);                     // HERESY 2919: the names the upgrade moved, followed here before anything says one is gone
      state.clips = d.clips || {};                 // HERESY 2327: each take's finished clips, a card beside its song
      // HERESY 2130 (the audit of 06.11.2026: «Библиотекарь открывает пространство, которого нет»): the place kept from before (yue2.workspace, which other
      // windows and devices share) gone, renamed or deleted elsewhere: All Workspaces opens and says why, instead of «Nothing here» under the old name
      // HERESY 2154 (the audit's review of 2130): yue2.workspace keeps the gone name, and it is the key every window and device shares, so no window clears
      // it (another device's choice is its own); the toast came again at every F5. Said once a gone name on this device (its own mark, never mirrored),
      // with what to do; a name that is here again loses its mark, so it is said again should it go again
      var saidGone = goneSaid(), stillGone = saidGone.filter(function (w) { return state.ws.indexOf(w) < 0; });
      if (stillGone.length !== saidGone.length) goneMark(stillGone);
      if (acts === actsDone && state.place && state.place.charAt(0) !== "_" && state.ws.indexOf(state.place) < 0) {
        var lost = state.place;
        state.place = ""; state.sel = {};
        if (stillGone.indexOf(lost) < 0) {
          goneMark(stillGone.concat([lost]));
          toast(tr("\u201c{0}\u201d is not here any more (renamed or deleted, maybe in another window): All Workspaces is open. Choose a workspace in the bar to put one in hand; said once on this device").replace("{0}", lost));
        }
      }
      firstWs();                                   // HERESY 1434
      var names = {};
      state.rows.forEach(function (r) { names[r.name] = 1; });
      Object.keys(state.sel).forEach(function (n) { if (!names[n]) delete state.sel[n]; });
      paint();
      paintCurrent();
      if (state.hooks.libraryChanged) state.hooks.libraryChanged();
    }).catch(function (e) {
      state.loadStatus = (e && e.status) || 0;     // HERESY 1434: 404, no Librarian in this Studio; else one that does not answer
      state.loadError = String((e && e.message) || e || "?");   // HERESY 2169: kept for F5's toast, which said «read again» over it
      // HERESY 3417: the art's trash is the Artist's, not the Librarian's: a Library read that fails while it is open (or comes back late, after
      // Trash (Art) was opened) leaves it standing instead of writing the Librarian's trouble over its cards (loadError keeps it for F5, as before)
      // HERESY 3473: the takes' trash the same, once its own read (GET /trash) has answered: its cards stand
      if (state.place !== "__trash_art" && !(state.place === "__trash" && state.trashRead)) $("collGrid").innerHTML = '<p class="row-hint">The Librarian lives in Forge\'s lab, which does not answer: ' + esc(e.message) + "</p>";
    });
  }

  // HERESY 1161 (Viktor: «В воркспейсы можно один уровень подразделов? Максимум два»): a section is a workspace named by its
  // path, "Parent / Section"; a place shows its own takes and its sections' (the lab keeps the names; the page the tree)
  var SEP = " / ", DEPTH = 3;
  function wsParts(w) { return String(w).split(SEP); }
  function wsLeaf(w) { var p = wsParts(w); return p[p.length - 1]; }
  var SOURCED = "Sourced for Regeneration";      // HERESY 1162: a section of the replaced, not shown in its parent
  var STUDIO_SECTIONS = { "Sourced for Regeneration": 1, "Refined": 1 };   // HERESY 1165: the sections the Studio names (they translate)
  function inTree(r, place) {
    return r.workspaces.some(function (w) { return w === place || (w.indexOf(place + SEP) === 0 && wsLeaf(w) !== SOURCED); });
  }
  // HERESY 1169 (Viktor 08.10.2026: «всё, что с начальным диамандом 💎, чтобы алфавитно шло вниз древа. Там мои пробы и семплы
  // глобально публичные»): the 💎 workspaces (the public sets) at the tree's foot, in their own order by name without the 💎
  // «И суфиксные `💎 ... LoRA` гони в самый низ как вечное правило. Мы на будущее проектируем»: a 💎 one named «… LoRA» lower still
  var DIAMOND = /^\s*\uD83D\uDC8E\s*/, LORA_END = /\bLoRAs?\s*$/i;
  // HERESY 3081 (Viktor 27.11.2026: «Пространства IMPORTED — это наши системные. Опусти их прямо к алмазам»): the 🚨 workspaces (IMPORTED, IMPORTED ·
  // claude: the Studio's own, where the lab lands what comes from outside) right above the 💎 sets, below every workspace of one's own, in every order
  var SYSTEM = /^\s*\uD83D\uDEA8\s*/;
  function treeRank(top) { return DIAMOND_RING.test(top) ? 4 : DIAMOND.test(top) ? (LORA_END.test(top) ? 3 : 2) : SYSTEM.test(top) ? 1 : 0; }   // HERESY 3148: the Ring lowest
  // HERESY 2919 (Viktor 20.11.2026: «Не сортировка, а сортировочная группировка по эмоджи как и сейчас, и за ними сортировка по первой букве алфавитно по
  // возрастанию… Наши 💎 пространства так и остаются внизу»): each level of the tree grouped by the emoji it shows (none first, then each emoji as the names'
  // first signs ordered them before), A to Z inside a group (case and accents aside, numbers as numbers: 1.0.9 before 1.0.10, Latin before Cyrillic as
  // before); the 💎 sets at the foot and the 💎 … LoRA ones lowest (1169). «A to Z» leaves the groups aside; «Most takes» puts the fuller first
  var HE = window.HeresyWsEmoji || { lead: function (s) { return { emoji: "", rest: String(s) }; }, reserved: function () { return false; }, bare: function (e) { return e; }, faint: function () { return ""; } };
  var COLL = window.Intl && window.Intl.Collator ? new window.Intl.Collator("en", { sensitivity: "base", numeric: true }) : null;
  function nameCmp(a, b) { var c = COLL ? COLL.compare(a, b) : 0; return c || (a < b ? -1 : a > b ? 1 : 0); }
  // the emoji a workspace (or a section) shows and its name beside it: a leading 💎 or 🙈 (the Studio's own marks, kept in the name) first, then its own
  // field, then one its name still begins with (a name not upgraded yet); sys: a mark of the Studio's, own: the field, fromName: read off the name
  function wsEm(w) {
    var lvl = wsLeaf(w), ld = HE.lead(lvl), own = (state.wsEmoji || {})[w] || "";
    if (ld.emoji && HE.reserved(ld.emoji)) return { em: ld.emoji, name: ld.rest, sys: true, own: "" };
    if (own) return { em: own, name: lvl, own: own };
    if (ld.emoji && ld.rest) return { em: ld.emoji, name: ld.rest, fromName: true, own: "" };
    return { em: "", name: lvl, own: "" };
  }
  function lvlShow(w) { var e = wsEm(w); return (e.own ? e.own + " " : "") + wsLeaf(w); }   // a level as one line shows it: its own emoji before its name
  function wsShow(w) { var p = wsParts(w); return p.map(function (x, i) { return lvlShow(p.slice(0, i + 1).join(SEP)); }).join(SEP); }
  function pathShow(w) { var p = wsParts(w); return p.slice(0, -1).map(function (x, i) { return lvlShow(p.slice(0, i + 1).join(SEP)); }).join(" › "); }
  var SORT_SVG = '<svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="m3 8 4-4 4 4"/><path d="M7 4v16"/><path d="M11 12h4"/><path d="M11 16h7"/><path d="M11 20h10"/></svg>';   // Lucide's arrow-up-narrow-wide (ISC)
  var TREE_KEY = "yue2.wsTree";                   // {sort: group | az | count, arch, ice, empty}: the tree's order and what it shows, kept per viewer
  function treeOpts() {
    var o = {};
    try { o = JSON.parse(recall(TREE_KEY) || "{}") || {}; } catch (e) { o = {}; }
    return { sort: { az: "az", count: "count" }[o.sort] || "group", arch: !!o.arch, ice: !!o.ice, empty: !!o.empty };
  }
  function treeOptsPut(o) { var d = treeOpts(); Object.keys(o).forEach(function (k) { d[k] = o[k]; }); var def = d.sort === "group" && !d.arch && !d.ice && !d.empty; try { if (def) localStorage.removeItem(TREE_KEY); else localStorage.setItem(TREE_KEY, JSON.stringify(d)); } catch (e) { /* private */ } }
  function treeOrder(list, mode, countOf) {        // a parent, then its sections, whatever names stand between them
    mode = mode || "group";
    return list.slice().sort(function (a, b) {
      var A = wsParts(a), B = wsParts(b), rA = treeRank(A[0]), rB = treeRank(B[0]);
      if (rA !== rB) return rA - rB;
      for (var i = 0; i < Math.min(A.length, B.length); i++) {
        if (A[i] === B[i]) continue;
        var ka = A.slice(0, i + 1).join(SEP), kb = B.slice(0, i + 1).join(SEP), ea = wsEm(ka), eb = wsEm(kb);
        if (mode === "group") {
          var ga = HE.bare(ea.em), gb = HE.bare(eb.em);
          if (ga !== gb) return !ga ? -1 : !gb ? 1 : ga < gb ? -1 : 1;
        }
        if (mode === "count" && countOf) { var dn = countOf(kb) - countOf(ka); if (dn) return dn; }
        return nameCmp(ea.name.replace(DIAMOND, ""), eb.name.replace(DIAMOND, "")) || (A[i] < B[i] ? -1 : 1);
      }
      return A.length - B.length;
    });
  }
  window.ruachTreeOrder = treeOrder;   // for the checks
  window.ruachWsEm = function (w) { return wsEm(w); };
  // HERESY 2919: the upgrade moved names (lab/ws_emoji.py; ws_moved, old → new): every name this browser keeps (the workspace in hand, each realm's, the
  // places open, the folded sections) follows, so a move made by the lab's op from anywhere is never said as «not here any more»
  var movedSeen = "";
  function followMoved(mv) {
    if (!mv || typeof mv !== "object") return;
    var sig = JSON.stringify(mv);
    if (sig === movedSeen) return;
    movedSeen = sig;
    var to = function (w) {
      if (typeof w !== "string" || !w || state.ws.indexOf(w) >= 0) return null;
      var p = w.split(SEP);
      for (var i = p.length; i > 0; i--) { var h = p.slice(0, i).join(SEP); if (mv[h]) return [mv[h]].concat(p.slice(i)).join(SEP); }
      return null;
    };
    try {
      for (var i = 0; i < localStorage.length; i++) {
        var k = localStorage.key(i);
        if (!k || k.indexOf("yue2.") !== 0) continue;
        var v = localStorage.getItem(k), n = to(v);
        if (n) { localStorage.setItem(k, n); continue; }
        if (v && v.charAt(0) === "[") {
          var arr = null;
          try { arr = JSON.parse(v); } catch (e) { arr = null; }
          if (Array.isArray(arr) && arr.some(function (x) { return to(x); })) localStorage.setItem(k, JSON.stringify(arr.map(function (x) { return to(x) || x; })));
        }
      }
    } catch (e) { /* storage off */ }
    var pl = to(state.place);
    if (pl) state.place = pl;
  }
  // HERESY 1166 (Viktor: «Деактивация воркспейса. Замораживаются все треки в этом представлении, никаких действий по ним,
  // в `All Workspaces` и в поиске не отображаются. Сам деактивированный воркспейс немного засЕривается»): a take frozen with
  // its workspace (the lab says which: in no workspace that is not frozen) shows only inside it, greyed, heard and read
  // HERESY 1167 (Viktor: «как в SUNO… дизлайк прятал трек, не удаляя»): a disliked take leaves the lists unless this says
  // show them (the Librarian's box, the column's ⋯: one setting); the 👎 chip shows them whatever it says
  var DISLIKED_KEY = "yue2.showDisliked";
  var DIS_TIP = "Dislike: the take leaves the lists while «Show disliked takes in the lists» is off (Engine → Defaults); «Only the disliked» still finds it";   // HERESY 1820
  // HERESY 2647: the Library follows its own eye (state.reveal, remembered), no longer the Engine's default, which still rules the rooms' columns
  // (with it on, the disliked were always here and the eye could take nothing away)
  function showDis() { return false; }
  var REVEAL_KEY = "yue2.collReveal";
  function revealAtStart() { var v = recall(REVEAL_KEY); return v === null ? recall(DISLIKED_KEY) === "1" : v === "1"; }
  // HERESY 1167 (Viktor: «В Библиотеке переход по воркспейсам не синхронизирует выбор в баре»): a workspace opened here is
  // the one in hand in the bar too (new takes land in it, the rooms' column shows it); All Workspaces is All again; the
  // studio's own views and a frozen workspace leave the bar as it is
  function openPlace(place) {
    state.place = place; state.sel = {};
    var ws = place === "" || (place.charAt(0) !== "_" && state.ws.indexOf(place) >= 0 && !frozenWs(place));
    if (ws && (recall(WS_KEY) || "") !== place) {
      store(WS_KEY, place);
      paintCurrent();
      if (state.hooks.libraryChanged) state.hooks.libraryChanged();
    }
  }
  function blindWs(w) { return (state.blind || []).some(function (b) { return w === b || String(w).indexOf(b + SEP) === 0; }); }   // HERESY 1874
  function isBlind(name) { var r = rowOf(name); return !!(r && r.blind); }
  function frozenWs(w) { return (state.frozen || []).some(function (f) { return w === f || String(w).indexOf(f + SEP) === 0; }); }
  // HERESY 1434 (Viktor 14.10.2026: «В наши 💎 пространства и их сабы - запрет генерации»): a 💎 set and its sections, or a frozen
  // workspace, take no new take; the workspace in hand for new takes is one that does («» when there is none)
  function closedWs(w) { return DIAMOND.test(wsParts(w)[0] || "") || frozenWs(w) || archivedWs(w); }   // HERESY 2049: nor an archived one
  function archivedWs(w) { return (state.archived || []).some(function (a) { return w === a || String(w).indexOf(a + SEP) === 0; }); }   // HERESY 2049
  function archRoot(w) { return (state.archived || []).filter(function (a) { return w === a || String(w).indexOf(a + SEP) === 0; })[0] || w; }
  function landable() { var c = current(); return c && !closedWs(c) ? c : ""; }
  // a new install has a workspace in hand from the start: «My songs», made once when none takes new takes
  function firstWs() {
    var open = state.ws.filter(function (w) { return !closedWs(w) && wsLeaf(w) !== SOURCED; });
    // the only workspace that takes new takes, none in hand: in hand, unasked (Viktor: «Пространство всегда должно быть выбрано»)
    if (state.loaded && !landable() && open.length === 1) { setCurrent(open[0], true); return Promise.resolve(open[0]); }
    if (!state.loaded || open.length) return Promise.resolve(landable());
    if (state.making) return state.making;             // one making at a time
    var name = tr("My songs");
    state.making = act({ op: "ws-create", workspace: name }, "", true).then(function (ok) {
      state.making = null;
      if (ok) { setCurrent(name, true); toast(tr("Workspace “{0}” made and in hand: new takes land in it").replace("{0}", name)); }
      return ok ? name : "";
    });
    return state.making;
  }
  function iceHere(r) { return iceAt(r, state.place); }   // HERESY 1166; 2049: an archived take only in its archived workspace, or in Archived
  // HERESY 2058b (the re-audit of 04.11.2026: Hidden's ⋯ brought back archived takes its list does not show): the list's test for any place, so Show the
  // hidden again acts on what that place's list shows
  function iceAt(r, place) {
    var own = !!place && place.charAt(0) !== "_";
    if (place === "__archived") return !!r.archived;
    return (!r.frozen || (own && frozenWs(place))) && (!r.archived || (own && archivedWs(place)));
  }
  // HERESY 1169 · 1241 (Viktor 08.10.2026: «трансформируй полосу фильтров показа карточек… Идея фильтра SUNO, с чекбоксами, логикой AND, OR, NOR»): what can be ticked, and how a take answers each
  // HERESY 1873: a take's reactions, by their emotional zones (the lab's own order): [key, face, word, zone]; 2027 (Viktor: «Добавь ещё в ленту emoji 🔥 и 💥»): two more
  var REACTS = [["love", "❤️‍🔥", "Burning love", "Love"], ["adore", "🥰", "Tenderness", "Love"], ["hundred", "💯", "Spot on", "A hit"], ["party", "🎉", "A win", "A hit"], ["hot", "🔥", "Hot", "A hit"], ["lol", "🤣", "Hilarious", "Laughter"], ["mindblown", "🤯", "Mind blown", "Wonder"], ["wow", "😮", "Wow", "Wonder"], ["boom", "💥", "Explosive", "Wonder"], ["tears", "😭", "To tears", "Tears"], ["think", "🤔", "Makes me think", "Thought"], ["look", "👀", "Worth a closer look", "Thought"], ["nerd", "🤓", "Clever", "Thought"], ["peek", "🫣", "Awkward to hear", "Awkward"], ["melt", "🫠", "Melting away", "Awkward"], ["poop", "💩", "Crap", "Refusal"]];
  // HERESY 3119 (Viktor 29.11.2026: «В Библиотекаре обнови глобальные фильтры в пространствах, чтобы и по DAW проектам можно было фильтровать, и по тому,
  // что мы упустили из этих AND, OR, NOR фильтров»): the Reader's speech among how a take was made, never for training among the marks, what a take is
  // (an instrumental, a part of a Narrator's book), the MIDI the lab keeps (notes heard or brought in, an export) and a group of what the DAW made
  // (its mix, a bounce, MIDI lanes, the MIDI orchestra's renders): every kind a take's derived/ can hold now has a tick
  var FILTERS = [
    // HERESY 3123 (DAW Ф2 · 01, Viktor 29.11.2026: «В Библиотекаре обнови глобальные фильтры в пространствах, чтобы и по DAW проектам можно было фильтровать»):
    // a DAW project of its own and a take made from a project's mix, each how a take was made; a sound file laid as a lane among what the DAW made
    { label: "Made", items: [["generated", "raw", "sparkles"], ["imported", "imported", "import"], ["regenerated", "regenerated", "refresh"], ["rerendered", "re-rendered", "waveform"], ["narrated", "narrated", "mic-vocal"],
      ["project", "DAW project", "layout-grid"], ["projectmix", "from a DAW project", "file-down"], ["dawmix", "from a DAW mix", "sliders-horizontal"]] },   // HERESY 3161
    { label: "Marked", items: [["__liked", "liked", "like"], ["__disliked", "disliked", "dislike"], ["__starred", "favourites", "star"], ["__unrated", "no like or dislike", "filter-x"], ["__note", "with a note", "note"], ["__art", "with artwork", "image"], ["__protected", "protected", "shield"], ["__fire", "on fire", "flame"], ["__gem", "gems", "gem"], ["__notrain", "never for training", "eye-off"]] },
    { label: "What it is", items: [["__instrumental", "instrumentals", "disc"], ["__book", "a Narrator's book", "book-open"]] },
    { label: "Has", items: [["stems", "stems", "layers"], ["debuzz", "debuzz", "eraser"], ["remaster", "remaster", "sliders"], ["upscale", "upscale", "chevrons-up"], ["gate", "Digital Gateway", "gauge"], ["plugin", "plugin", "braces"], ["midi", "MIDI notes", "piano"], ["midi-export", "MIDI export", "file-music"]] },
    { label: "In the DAW", items: [["daw", "DAW mix", "music"], ["bounce", "bounced in place", "merge"], ["midi-lanes", "MIDI lanes", "rows-2"], ["audio-lane", "audio lanes", "mic"], ["orchestra", "MIDI orchestra", "music-4"]] }
  ];
  // HERESY 1802 (Viktor 27.10.2026: «На карточках наш Огранщик рисует свои прометки, но что это - одному Клоду известно»): this map was named DERIVED
  // too, declared again over the names above in the same scope, so a card said «1» where it meant stems, Debuzz, a remaster or an upscale
  var HAS = { stems: 1, debuzz: 1, remaster: 1, upscale: 1, daw: 1, gate: 1, plugin: 1, bounce: 1, midi: 1, "midi-export": 1, "midi-lanes": 1, orchestra: 1, "audio-lane": 1 },   // 3119: the lab's other kinds; 3123
    LOGIC_KEY = "yue2.collLogic";
  function filterTest(v) {
    if (HAS[v]) return function (r) { return (r.derived || []).indexOf(v) >= 0; };
    if (v === "__liked") return function (r) { return r.rating > 0; };
    if (v === "__disliked") return function (r) { return r.rating < 0; };
    if (v === "__unrated") return function (r) { return !r.rating; };   // HERESY 1877
    if (v === "__starred") return function (r) { return !!r.favorite; };
    if (v === "__note") return function (r) { return !!r.note; };
    if (v === "__protected") return function (r) { return !!r.protected; };   // HERESY 1368
    if (v === "__notrain") return function (r) { return !!r.no_train; };   // HERESY 3119: 2241's mark (the Reader's takes carry it)
    if (v === "__instrumental") return function (r) { return !!r.instrumental; };   // HERESY 3119: 2058 and 2170's instrumental
    if (v === "__book") return function (r) { return !!r.book; };   // HERESY 3119: a part of a Narrator's book (2402)
    if (v === "__fire" || v === "__gem") return function (r) { return markOf(r.name, v.slice(2)); };   // HERESY 1802
    if (v.slice(0, 7) === "__radio") return function (r) { return !!window.HeresyBroadcaster && window.HeresyBroadcaster.has(r.name, v.slice(8)); };   // HERESY 3519
    if (v === "__art") return function (r) { return !!(window.HeresyArt && window.HeresyArt.url(r.name)); };
    return function (r) { return r.kind === v; };
  }
  // HERESY 3119b (Viktor 29.11.2026: «„не для обучения“ удали из фильтров или деактивируй по умолчанию и в дефолты юзера в Движке добавь эту опцию»): the
  // tick is offered only when Engine → Defaults turns it on (yue2.filterNoTrain); off, a tick left from before joins nothing
  function notrainOffered() { return recall("yue2.filterNoTrain") === "1"; }
  function filterOn() { return Object.keys(state.kinds).concat(Object.keys(state.derived)).filter(function (v) { return (v !== "__notrain" || notrainOffered()) && (v.slice(0, 7) !== "__radio" || !!(window.HeresyBroadcaster && window.HeresyBroadcaster.on())); }); }   // 3519: with the radio off its ticks join nothing
  function passes(r, on, logic) {
    if (!on.length) return true;
    var hits = on.filter(function (v) { return filterTest(v)(r); }).length;
    return logic === "or" ? hits > 0 : logic === "nor" ? hits === 0 : hits === on.length;
  }
  // HERESY 1863 (Viktor 29.10.2026: «режим "Shuffled / Вперемешку". Так мне будет меньше шанса схалтурить во время прослушки»): each take its own
  // random place, kept while the list repaints, dealt anew when «shuffled» is chosen again and on every load
  var DEAL = {};
  function dealt(name) { if (!(name in DEAL)) DEAL[name] = Math.random(); return DEAL[name]; }
  // HERESY 3327 (Viktor 08.12.2026: «По запросу "настоящих кодах v9" мне выдало и "настоящих кодах v4"»; the v4 takes lived in the workspace
  // «v4 против v9 · NAR на настоящих кодах», whose name holds all three words): a take's own words (its title, its ID, its note) apart from its places'
  // names, so the matcher weighs a code a place's name holds (HERESY 3330: each take and each word on its own, no other take's title deciding). q: another
  // search than the field's
  function ownWords(r) { return [r.title, r.name, r.note || ""]; }
  function placeNames(r) { return r.workspaces.map(wsShow); }
  function shown(q) {
    if (q === undefined) q = state.q;
    var m = matcher(q), on = filterOn(), logic = state.logic || "and", idq = idQuery(q);
    var rows = state.rows.filter(function (r) {
      if (idq) return m(ownWords(r), placeNames(r));   // HERESY 2058: an ID: every take, wherever it lives; 2919b: with their emoji
      if (!iceHere(r)) return false;               // HERESY 1166
      if ((!state.place || state.place.charAt(0) === "_") && !inRealm(r)) return false;   // HERESY 2294: the realm's own; a workspace shows its links too
      if (state.place === "__fav" && !r.favorite) return false;
      if (state.place === "__pinned" && !pinnedAll()[r.name]) return false;   // HERESY 1105
      if (state.place === "__none" && !noWs(r)) return false;   // HERESY 1058; 2941: a link is no home
      if (state.place === "__hidden") { if (!r.hidden) return false; }
      else if (r.hidden && !state.reveal) return false;   // HERESY 2046: the eye shows them, dimmed
      if (r.rating < 0 && !showDis() && !state.reveal && !(state.kinds.__disliked && logic !== "nor")) return false;   // HERESY 1167; 1241: shown when the filter asks for the disliked
      if (state.place && state.place.charAt(0) !== "_" && !inTree(r, state.place)) return false;   // its sections too (1161)
      if (!passes(r, on, logic)) return false;   // HERESY 1169 · 1241: the ticked filters, joined AND, OR or NOR
      // HERESY 1167: a take's workspaces and sections are searched too (a section's name finds its takes)
      // HERESY 2919b (the mockup's special cases, confirmed: «Поиск находит и по имени, и по эмоджи (набрал 🧪 — видишь все 🧪)»): a workspace's own emoji is
      // searched with its name, so 🧪 still finds the takes of the 🧪 workspaces once the upgrade has moved the emoji out of their names
      return m(ownWords(r), placeNames(r));      // HERESY 2028: all its fields at once, so «!word» leaves a take out whichever has it
    });
    var sort = recall(SORT_KEY) || "new";
    rows.sort(function (a, b) {
      if (sort === "old") return (a.created || 0) - (b.created || 0);
      if (sort === "title") return fold(a.title).localeCompare(fold(b.title));
      if (sort === "titlez") return fold(b.title).localeCompare(fold(a.title));   // HERESY 3273: a column head's second click
      if (sort === "long") return (b.seconds || 0) - (a.seconds || 0);
      if (sort === "short") return (a.seconds || 0) - (b.seconds || 0);           // HERESY 3273
      if (sort === "shuffle") return dealt(a.name) - dealt(b.name);   // HERESY 1863
      return (b.created || 0) - (a.created || 0);
    });
    return rows;
  }

  // HERESY 2089 (Viktor 05.11.2026: «…Чтобы не раздувать по ширине колонку и не обрезать имена пространств, предлагая при наведении мышки на число треков
  // поднимать тултип с подсчётами, а ту косую так и оставить»): every place counted in one pass as ⓘ counts it since 2078b (the list's own test, iceAt):
  // shown, hidden by hand, disliked kept out while the Engine hides them, and apart what only a frozen workspace or the archive shows. A place holding
  // hidden takes shows «/» and the whole (ⓘ's number), so the names keep the column's width (the fraction ran under the ⋯); the counts in the number's tip,
  // English in the page for the catalogs, a line each. HERESY 2940: its own function, so the menus that show the column's tree count as the column does
  function tallyAll() {
    var disOut = function (r) { return !r.hidden && r.rating < 0 && !showDis(); }, tallyN = {};
    state.rows.forEach(function (r) {
      var once = {}, at = function (a) {
        if (once[a]) return;
        once[a] = 1;
        var c = tallyN[a] || (tallyN[a] = { shown: 0, hand: 0, dis: 0, ice: 0, arch: 0 });
        if (!iceAt(r, a)) { if (r.archived) c.arch++; else c.ice++; } else if (r.hidden) c.hand++; else if (disOut(r)) c.dis++; else c.shown++;
      };
      if (r.archived && inRealm(r)) at("__archived");   // HERESY 2294
      r.workspaces.forEach(function (w) {
        var parts = wsParts(w), from = wsLeaf(w) === SOURCED ? parts.length : 1;
        for (var i = from; i <= parts.length; i++) at(parts.slice(0, i).join(SEP));
      });
    });
    return tallyN;
  }
  function tallyTotal(T, k) { var c = T[k]; return c ? c.shown + c.hand + c.dis + c.ice + c.arch : 0; }
  // HERESY 2940 (Viktor 22.11.2026: «По контекстному меню список пространств нужно доделать. Эмоджи туда также, и сортировку в том же синхроне с главным
  // списком и сортировкой пространств, как в левой колонке Библиотекаря»): the tree of workspaces as the column shows it, one source for the column and
  // the take's menus (Library › Workspaces, Move to). realm: creator, reader or both (none given: the switch's, as the column). The column's order
  // (by emoji, A to Z, most takes) and what its chooser hides (the frozen, the empty; the place open and the one in hand stay). main: the tree under
  // «Workspaces»; archived: what stands under «Archived» while the tree keeps the archive there (with «Show the archived in the tree», in main)
  function wsTreeList(o) {
    o = o || {};
    var TO = treeOpts(), T = o.tally || tallyAll(), total = function (k) { return tallyTotal(T, k); };
    var mine = o.realm && o.realm !== "both" && realmsOn() ? function (w) { return wsRealm(w) === o.realm; } : o.realm ? function () { return true; } : realmWs;
    var arch = TO.arch ? [] : treeOrder(state.ws.filter(function (w) { return archivedWs(w) && mine(w); }), TO.sort, total);   // HERESY 2294: the realm's; 2919: in the tree when asked
    var main = treeOrder(state.ws.filter(function (w) {   // HERESY 2049: the archived under Archived (2919: or in the tree, when asked)
      if (!mine(w) || (archivedWs(w) && !TO.arch)) return false;
      var here = w === state.place || String(state.place || "").indexOf(w + SEP) === 0 || w === current();
      if (TO.ice && frozenWs(w) && !here) return false;                 // HERESY 2919: the frozen out of sight when asked
      if (TO.empty && !total(w) && !here) return false;                 // and the empty ones (none of its sections holds a take)
      return true;
    }), TO.sort, total);
    return { main: main, archived: arch, sort: TO.sort, tally: T };
  }
  // HERESY 2956 (Viktor 23.11.2026 with a screenshot of «The workspace in hand»: «В выборе пространства не применена ересь с системными эмоджи Студии»):
  // a chooser's rows from the column's own tree, as the column draws them: the level's name, its emoji in a column of its own (em "": the faint stack,
  // a leaf for a section), the parents' path for a filter's find (1853), the Studio's marks after the name (❄ frozen, 🔒 locked, 👁‍🗨 blind), the count
  // as the column counts it. o.why(w): why it cannot be chosen ("" when it can): the row stays, muted, its tip saying so; o.link: a link row (🔗)
  function wsChoiceRows(list, o) {
    o = o || {};
    var T = o.tally || tallyAll();
    return list.map(function (w) {
      var e = wsEm(w), depth = wsParts(w).length, c = T[w] || { shown: 0, hand: 0, dis: 0 }, why = o.why ? o.why(w) : "", lk = (state.locks || {})[w] || {};
      var marks = (frozenWs(w) ? "\u2744" : "") + (lk.workspace || lk.tracks ? "\ud83d\udd12" : "") + ((state.blind || []).indexOf(w) >= 0 ? "\ud83d\udc41\u200d\ud83d\udde8" : "");
      return { value: w, label: (o.link ? "\ud83d\udd17 " : "") + e.name, em: e.em || "", emSec: depth > 1, depth: depth - 1, path: pathShow(w), marks: marks,
               note: (c.hand + c.dis ? "/" : "") + (c.shown + c.hand + c.dis), current: w === o.current, muted: !!why, tip: why || undefined };
    });
  }
  // why a workspace takes no new take: a 💎 set, frozen, archived, or the regeneration's own section (1434, 1166, 2049); "" when it takes them
  function wsClosedWhy(w) {
    return DIAMOND.test(wsParts(w)[0] || "") ? "A 💎 set: nothing new lands in it" : frozenWs(w) ? "Frozen: nothing new lands in it"
      : archivedWs(w) ? "Archived: nothing new lands in it" : wsLeaf(w) === SOURCED ? "The regeneration's own section: nothing new lands in it" : "";
  }
  // the tree's rows (its main part, then «Archived» and what stands under it) for a chooser
  function wsChoiceTree(o) {
    o = o || {};
    var T = wsTreeList({ realm: o.realm, tally: o.tally }), keep = o.keep || function () { return true; };
    var rows = wsChoiceRows(T.main.filter(keep), Object.assign({}, o, { tally: T.tally })), arch = T.archived.filter(keep);
    if (arch.length) rows = rows.concat([{ head: "Archived" }], wsChoiceRows(arch, Object.assign({}, o, { tally: T.tally })));
    return rows;
  }
  // HERESY 2940: a workspace's row in a menu: its level's name (its emoji apart, in the menu's emoji column) or, for a section standing without its
  // parent, the parents' path with their emoji before it; em: its emoji, "" for none (the menu draws the faint icon the column draws); sec: a section
  function wsMenuFace(w, child) {
    var e = wsEm(w), sub = wsParts(w).length > 1, path = !child && sub ? pathShow(w) + " › " : "";
    return { label: path + e.name, em: e.em || "", sec: sub, frozen: frozenWs(w), archived: archivedWs(w) };
  }

  function paintSide() {
    // HERESY 2163: the per-workspace tallies of 2046 (perWs, perHid) went with 2089, which counts every place in tallyN below; they were written and never read
    var counts = { "": 0, __fav: 0, __hidden: 0, __none: 0 };
    var hidSys = { "": 0, __none: 0 };               // HERESY 2058: the hidden of All Workspaces and of Not in a workspace, for their ⋯
    // HERESY 2058b (Viktor 03.11.2026: «На счётчике … если есть скрытые … дробное отображение типа `189/208`»; the re-audit of 04.11.2026: ⓘ counts a disliked
    // take the Engine keeps out as hidden, the tree did not): the tree counts the same way, out of a place's shown number and into its hidden part
    var disOut = function (r) { return !r.hidden && r.rating < 0 && !showDis(); };
    state.rows.forEach(function (r) {
      if (!inRealm(r)) return;                       // HERESY 2294: the system places count the realm's own takes
      // HERESY 2074 (Viktor 05.11.2026: «Давай, быстрецом гоним всё до и для среза 2.0.6»): Hidden's own number counts what its list shows (no archived or frozen take,
      // no disliked one the list leaves out), as its ⋯ does: the row, the list and the menu agree (the rule of 03.11.2026, «…дробное отображение типа `189/208`»)
      if (r.hidden) { if (iceAt(r, "__hidden") && !disOutOfList(r)) counts.__hidden++; if (!r.frozen && !r.archived) hidSys[""]++; if (noWs(r)) hidSys.__none++; return; }
      if (disOut(r)) return;                         // HERESY 2058b: disliked, out of the lists: hidden in its workspaces, shown nowhere
      if (!r.frozen && !r.archived) { counts[""]++; if (r.favorite) counts.__fav++; }   // HERESY 1166: a frozen take only in its own; 2049: an archived one too
      if (noWs(r)) counts.__none++;                 // HERESY 2941: a link is no home
    });
    var tallyN = tallyAll();                         // HERESY 2089; 2940: one pass, shared with the menus that show this tree
    var nText = function (key) { var c = tallyN[key] || { shown: 0, hand: 0, dis: 0 }; return (c.hand + c.dis ? "/" : "") + (c.shown + c.hand + c.dis); };
    var nSpan = function (key) {
      var c = tallyN[key], tip = [];
      if (c && (c.hand || c.dis || c.ice || c.arch)) {
        tip.push("Shown: " + c.shown);
        if (c.hand) tip.push("Hidden by hand: " + c.hand);
        if (c.dis) tip.push("Hidden as disliked: " + c.dis);
        if (c.ice) tip.push("In a frozen workspace: " + c.ice);
        if (c.arch) tip.push("In the archive: " + c.arch);
      }
      return '<span class="coll-n"' + (tip.length ? ' data-tip="' + esc(tip.join("\n")) + '"' : "") + ">";
    };
    // HERESY 1165: a workspace's name is the user's, kept as typed in every language; the Studio's own places translate
    var UIc = function (nm) { return window.HeresyIcons && window.HeresyIcons.ui ? '<span class="coll-ico" aria-hidden="true">' + window.HeresyIcons.ui(nm) + "</span>" : ""; };   // HERESY 1998
    var item = function (key, label, n, own, ico) {
      // HERESY 2550 (the UIX audit of 13.11.2026, №94): the whole name its tip (the row keeps its two lines, 1831)
      return '<button type="button" class="coll-place' + (state.place === key ? " is-on" : "") + (ico ? " has-ico" : "") + '" data-place="' + esc(key) + '" data-tip="' + esc(label) + '"' + (own ? ' data-tip-own="1"' : "") + ">" + (ico ? UIc(ico) : "") + '<span class="coll-pname"' + (own ? ' translate="no"' : "") + ">" + esc(label) +
        '</span><span class="coll-n">' + (n === undefined ? "" : n) + "</span></button>";
    };
    // HERESY 1685: which workspaces have sections (a handle on their row), which are folded, and the rows a folded parent keeps out of sight
    var secShut = secFolded(), secHas = {};
    state.ws.forEach(function (w) { var p = wsParts(w); for (var i = 1; i < p.length; i++) secHas[p.slice(0, i).join(SEP)] = 1; });
    var secAway = function (w) { var p = wsParts(w); for (var i = 1; i < p.length; i++) if (secShut.indexOf(p.slice(0, i).join(SEP)) >= 0) return true; return false; };
    var secHandle = function (w) {
      if (!secHas[w]) return "";
      var open = secShut.indexOf(w) < 0;
      return '<span class="coll-sec-fold" data-sec-fold="' + esc(w) + '" role="button" aria-expanded="' + open + '" title="' + (open ? "Fold its sections" : "Unfold its sections") + '"></span>';
    };
    // HERESY 2049: Archived, and under it each archived workspace whole (its ⋯: back, or to the trash)
    // (HERESY 2163: 2058's archN, archHid and frac went too: Archived and its workspaces count by tallyN since 2089)
    // HERESY 2919: the tree's order and what it shows (the chooser by «Workspaces»); each row's emoji in a column of its own, the names on one line
    var TO = treeOpts();
    var emCell = function (w) {
      var e = wsEm(w), sub = wsParts(w).length > 1;
      return '<i class="coll-em' + (e.em ? "" : " is-faint") + (sub ? " is-sec" : "") + '" aria-hidden="true">' + (e.em ? esc(e.em) : HE.faint(sub)) + "</i>";
    };
    var withEm = function (html, w) {
      var i = html.indexOf('<span class="coll-pname"'), j = html.indexOf(">", i);
      return i < 0 ? html : html.slice(0, i) + '<span class="coll-pname has-em"' + html.slice(i + 24, j + 1) + emCell(w) + html.slice(j + 1);
    };
    var tree = wsTreeList({ tally: tallyN }), arch = tree.archived;   // HERESY 2940: the tree's one source (wsTreeList), the menus read the same
    // HERESY 2445 (Viktor 12.11.2026: «В Библиотеке пространство "В архиве" нужно уметь сворачивать»): Archived folds its workspaces away as a
    // workspace folds its sections (1685), with the same handle, kept per viewer in the same list (yue2.collSecFold, the key __archived); folded,
    // the row says so when the place in hand is inside it
    var archShut = secShut.indexOf("__archived") >= 0;
    var archHandle = '<span class="coll-sec-fold" data-sec-fold="__archived" role="button" aria-expanded="' + !archShut + '" title="' + (archShut ? "Unfold the archive" : "Fold the archive") + '"></span>';
    var archivedHtml = arch.length ? item("__archived", "Archived", nText("__archived"), false, "archive")
      .replace('class="coll-place', 'class="coll-place' + (archShut && archivedWs(state.place) ? " has-on-inside" : ""))
      .replace('<span class="coll-n">', archHandle + nSpan("__archived")) + arch.map(function (w) {
      var dp = wsParts(w).length;
      return withEm(item(w, wsEm(w).name, nText(w), true), w).replace('class="coll-place', 'class="coll-place is-sub d' + (dp + 1) + " is-archived" + (archShut ? " is-sec-away" : ""))
        .replace('<span class="coll-n">', '<span class="coll-ws-more" data-ws-menu="' + esc(w) + '" title="Bring it back, or send it to the trash" role="button">' + ico("ellipsis") + '</span><span class="coll-n">').replace('<span class="coll-n">', nSpan(w));
    }).join("") : "";
    // HERESY 2078b (Viktor 05.11.2026, to the proposal «277 · ещё 1 в замороженном»: «Да, делай как предложил»): Pinned counts by its list's own test (iceAt), as ⓘ
    // does: an archived pinned take, which Pinned's list never shows, is out too
    var pinAll = pinnedAll(), pinN = state.rows.filter(function (r) { return pinAll[r.name] && !r.hidden && iceAt(r, "__pinned") && !disOut(r); }).length;   /* HERESY 2058b */
    // HERESY 1731: the playlist at the very top, never renamed or deleted (a place of the Studio's own, as Favourites)
    // HERESY 2058 (Viktor 03.11.2026: «Нужна команда "Отобразить все скрытые"»): All Workspaces, Not in a workspace and Hidden have a ⋯ while they hold hidden takes
    var sysMore = function (key, n) { return (n ? '<span class="coll-ws-more" data-sys-menu="' + key + '" title="Show the hidden again" role="button">' + ico("ellipsis") + '</span>' : "") + '<span class="coll-n">'; };
    // HERESY 2058 (Viktor: «Корень Плейлиста видит все треки, даже те что в альбомах»): Playlist counts the root's whole list, whatever album or tag is open
    $("collSide").innerHTML = item("__playlist", "Playlist", plRootCount(), false, "playlist") +   // HERESY 1998: the Studio's own outlines
      item("", "All Workspaces", counts[""], false, "horn").replace('<span class="coll-n">', sysMore("", hidSys[""])) + item("__fav", "Favourites", counts.__fav, false, "star") +
      item("__pinned", "Pinned", pinN, false, "pin") +
      item("__none", "Not in a workspace", counts.__none, false, "folder-minus").replace('<span class="coll-n">', sysMore("__none", hidSys.__none)) +
      '<div class="coll-cap coll-cap-ws">Workspaces<button type="button" class="coll-ws-sort' + (TO.sort !== "group" || TO.arch || TO.ice || TO.empty ? " is-set" : "") + '" data-ws-sort="1" aria-label="The tree of workspaces: its order and what it shows" data-tip="The tree of workspaces: its order and what it shows">' + SORT_SVG + "</button></div>" +
      tree.main.map(function (w) {                   // HERESY 2940: wsTreeList, the realm's tree in its order with what the chooser hides
        var ice = (frozenWs(w) ? '<span class="coll-ice" title="Frozen: its takes are heard, never changed">\u2744</span>' : "") +   // HERESY 1166
          ((state.blind || []).indexOf(w) >= 0 ? '<span class="coll-blind" data-tip="Blind: what made its takes is hidden">' + ico("blind") + "</span>" : "");   // HERESY 1874
        var lk = (state.locks || {})[w] || {}, lock = ice + (lk.workspace || lk.tracks ?   // HERESY 1070
          '<span class="coll-lock" title="' + (lk.workspace ? "the workspace is locked against deletion" : "") + (lk.workspace && lk.tracks ? "; " : "") + (lk.tracks ? "its takes are locked against deletion" : "") + '">\ud83d\udd12</span>' : "");
        var depth = wsParts(w).length;               // a section: its own name, indented under its parent (1161)
        return withEm(item(w, wsEm(w).name, nText(w), depth < 2 || !STUDIO_SECTIONS[wsLeaf(w)]), w).replace('class="coll-place', 'class="coll-place' + (depth > 1 ? " is-sub d" + depth : "") + (frozenWs(w) ? " is-frozen" : "") + (archivedWs(w) ? " is-archived" : "") +
            (secAway(w) ? " is-sec-away" : "") + (secShut.indexOf(w) >= 0 && String(state.place || "").indexOf(w + SEP) === 0 ? " has-on-inside" : ""))
          .replace('<button type="button" ', '<button type="button" ' + wsTip(w))   // HERESY 1802: its note under the pointer
          .replace('<span class="coll-n">', lock + secHandle(w) + '<span class="coll-ws-more" data-ws-menu="' + esc(w) + '" title="Rename, delete, lock, a section…" role="button">' + ico("ellipsis") + '</span><span class="coll-n">').replace('<span class="coll-n">', nSpan(w));
      }).join("") +
      '<button type="button" class="coll-place coll-new" data-ws-new="1">+ New workspace</button>' +
      '<button type="button" class="coll-place coll-new coll-hub" data-ws-hub="1">\ud83d\udc8e From Hugging Face\u2026</button>' +   // HERESY 1166
      '<button type="button" class="coll-place coll-new has-ico" data-restore-open="1" data-tip="The songs of an old Studio\'s folder copied here, with their workspaces, ratings, notes and playlist; the old folder stays as it is">' + UIc("folder-input") + '<span class="coll-pname">Bring songs back from a folder\u2026</span></button>' +   // HERESY 3485
      '<div class="coll-cap">Out of sight</div>' + archivedHtml + item("__hidden", "Hidden", counts.__hidden, false, "eye-off").replace('<span class="coll-n">', sysMore("__hidden", counts.__hidden)) +
      (state.trashErr ? item("__trash", "Trash", "?", false, "trash").replace('<button type="button" ', '<button type="button" data-tip="' + esc("The trash could not be read: " + state.trashErr) + '" ')   // HERESY 2130
        : item("__trash", "Trash", state.trash.length || undefined, false, "trash")) +
      (state.artBinErr ? item("__trash_art", "Trash (Art)", "?", false, "trash").replace('<button type="button" ', '<button type="button" data-tip="' + esc("The art's trash could not be read: " + state.artBinErr) + '" ')   // HERESY 2339: «?» and why, as the Trash (2130)
        : item("__trash_art", "Trash (Art)", artCount() || undefined, false, "trash"));   // HERESY 1337; 1998: their outlines
    sideTips();                                      // HERESY 3341: the room on disk under a row's name in its tip
    fitSide();
  }

  // HERESY 1127: the workspaces column scrolls on its own. Sticky and taller than the window, it never showed what lies
  // below (Hidden, Trash) unless the page was zoomed out; now it ends above the server log and the player, measured
  // from where it stands (it climbs to its sticky top as the room scrolls), again on every resize and zoom.
  var sideFrame = 0;
  function fitSide() {
    var side = $("collSide");
    if (!side) return;
    if (!side.offsetParent || getComputedStyle(side).position !== "sticky") { side.style.maxHeight = ""; return; }
    // HERESY 1688: the room's head sticks over the column; the column sticks under it, as high as the head stands now
    var head = document.querySelector("#view-collection .coll-head"), lay = side.closest(".coll-layout"), hs = head && getComputedStyle(head);
    if (lay) lay.style.setProperty("--coll-side-top", (hs && hs.position === "sticky" ? Math.max(8, Math.round(head.offsetHeight + (parseFloat(hs.top) || 0) + 8)) : 8) + "px");
    var bottom = window.innerHeight, pb = document.getElementById("playbar"), dock = document.querySelector(".log-dock");
    if (pb && getComputedStyle(pb).display !== "none") bottom = Math.min(bottom, pb.getBoundingClientRect().top);
    var sr = side.getBoundingClientRect(), dr = dock && getComputedStyle(dock).display !== "none" ? dock.getBoundingClientRect() : null;
    if (dr && dr.left < sr.right && dr.right > sr.left) bottom = Math.min(bottom, dr.top);   // the log box only where it is above the column
    // HERESY 1733: measured where it sticks, not where the room's end pushed it up for a moment (that made it taller each time, its foot under the player)
    var room = side.closest("[id^='view-']"), rr = room && room.getBoundingClientRect(), top = side.getBoundingClientRect().top;
    if (rr) {
      top = Math.max(top, rr.top + (parseFloat(getComputedStyle(room).paddingTop) || 0) + (parseFloat(getComputedStyle(side).top) || 0));   // it sticks below the room's padding
      bottom = Math.min(bottom, rr.bottom);
    }
    side.style.maxHeight = Math.max(160, Math.floor(bottom - top - 10)) + "px";
    // HERESY 1802 (Viktor 27.10.2026: «При Тяжёлой перезагрузке страницы Библиотекаря пусть активный воркспейс в левой колонке центруется максимально
    // при жирном списке»): once a page, when the column first stands with its list, its lit place in the middle of what the column shows
    if (!state.centred && state.loaded && side.clientHeight > 0) {
      state.centred = true;
      var lit = side.querySelector(".coll-place.is-on");
      if (lit && side.scrollHeight > side.clientHeight)
        side.scrollTop = Math.max(0, side.scrollTop + lit.getBoundingClientRect().top - side.getBoundingClientRect().top - (side.clientHeight - lit.offsetHeight) / 2);
    }
  }
  function fitSideSoon() { if (!sideFrame) sideFrame = requestAnimationFrame(function () { sideFrame = 0; fitSide(); }); }
  function watchSide() {
    var room = $("collSide").closest("[id^='view-']") || document.getElementById("view-collection");
    window.addEventListener("resize", fitSideSoon);
    if (room) {
      room.addEventListener("scroll", fitSideSoon, { passive: true });
      if (window.ResizeObserver) new ResizeObserver(fitSideSoon).observe(room);   // shown, hidden, the window resized
      var head = room.querySelector(".coll-head");                                   // HERESY 1688: the head's counts wrapping or not
      if (head && window.ResizeObserver) new ResizeObserver(fitSideSoon).observe(head);
    }
  }

  function ico(name) { return window.HeresyIcons && window.HeresyIcons.ui ? window.HeresyIcons.ui(name) : ""; }   // HERESY 1051
  // HERESY 1165: the plan mode by the name the form gives it (the card said its raw value, off), so it reads and translates
  function cotWord(c) { return { off: "direct", full: "full plan", melody: "melody only" }[c] || c; }
  function badge(text, cls) { return '<span class="coll-badge ' + (cls || "") + '">' + esc(text) + "</span>"; }
  // HERESY 1906 (Viktor 29.10.2026: «Как мне понять по меткам на карточках, какая реально — рефайн?»): a workspace's badge as the heading draws it: the name
  // kept as typed, the Studio's own sections («Refined» → «Огранённые») in the page's language
  function wsBadge(w) {
    var parts = wsParts(w);
    return '<span class="coll-badge w">' + parts.map(function (p, i) {
      var own = (state.wsEmoji || {})[parts.slice(0, i + 1).join(SEP)];   // HERESY 2919
      return "<span" + (i && STUDIO_SECTIONS[p] ? "" : ' translate="no"') + ">" + (own ? esc(own) + " " : "") + esc(p) + "</span>";
    }).join(esc(SEP)) + "</span>";
  }
  function sungMark(name, done) {                     // HERESY 1854: what a timing found, on the cards and in the player at once
    state.sung = state.sung || {}; state.sung[name] = done;
    if (window.ruachPaintUnsung) window.ruachPaintUnsung();
  }
  function tailMark(name, heard) {                    // HERESY 2056: what the tail guard heard, on the cards and in the player at once
    state.tail = state.tail || {};
    if (heard) state.tail[name] = heard; else delete state.tail[name];
    if (window.ruachPaintUnsung) window.ruachPaintUnsung();
    if (state.loaded) paint();
  }
  function tailBadge(name) {                         // HERESY 2056: its sound comes back after a silence near its end
    var t = (state.tail || {})[name];
    if (!t || !t.gap) return "";
    var clk = function (x) { var m = Math.floor(x / 60), s = x - m * 60; return m + ":" + (s < 10 ? "0" : "") + s.toFixed(1); };
    return '<span class="coll-badge tail" data-tip="' + esc(tr("The sound comes back at {0} after {1} s of silence; End at… offers to end it there").replace("{0}", clk(t.gap[1]))
      .replace("{1}", (t.gap[1] - t.gap[0]).toFixed(1))) + '">' + esc(tr("tail after the end")) + "</span>";
  }
  function voiceBadge(name) { return window.HeresyVoice ? window.HeresyVoice.badge(name) : ""; }   // HERESY 3530: a voice heard in an instrumental, with its two buttons
  function unsungBadge(name) {                       // HERESY 1846: its timing heard its lyrics stop before their end
    return (state.sung || {})[name] === false ? '<span class="coll-badge unsung" data-tip="' + esc(tr("The end not sung: its last lines were not heard; Sung to the end? in its datasheet says which")) + '">' + esc(tr("end not sung")) + "</span>" : "";
  }
  // HERESY 1988: a take with a family (made from another, made again from one, a version made in the Refiner, a take made from it) shows the tree's button
  var KIDS = null, KIDS_OF = null;
  function family(r) {
    if (KIDS_OF !== state.rows) {
      KIDS = {};
      state.rows.forEach(function (x) { if (x.parent) KIDS[x.parent] = 1; if (x.regen_of) KIDS[x.regen_of] = 1; });
      KIDS_OF = state.rows;
    }
    return !!(r.parent || r.regen_of || (r.derived && r.derived.length) || KIDS[r.name]);
  }
  // HERESY 2904 (Viktor 20.11.2026, a card of a test workspace: «a bare К between 👎 and the workspaces»): the family tree's button drew a stem with two
  // branches off its right side, which at 14 px reads as the letter К; now a tree as a diagram reads it: a parent above, two children under it
  var TREE_ICO = '<svg viewBox="0 0 24 24" width="15" height="15" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">' +
    '<rect x="9" y="2.5" width="6" height="5.5" rx="1.2"/><rect x="2.5" y="16" width="6" height="5.5" rx="1.2"/><rect x="15.5" y="16" width="6" height="5.5" rx="1.2"/><path d="M12 8v4M5.5 16v-2.5a1.5 1.5 0 0 1 1.5-1.5h10a1.5 1.5 0 0 1 1.5 1.5V16"/></svg>';
  function dbadge(k) {                               // HERESY 1802: what the Refiner made from it, by its name, the why under the pointer
    var name = DERIVED[k] || k;
    return '<span class="coll-badge d" data-tip="Made from it in the Refiner: ' + esc(name) + '">' + esc(name) + "</span>";
  }

  // HERESY 1368 (Viktor 11.10.2026: «И на аудио треки в студии тоже защиту добавь в опцию и в фильтр в Библиотеке не забудь эту
  // опцию»): the shield beside the star; lit, the take never goes to the trash nor is deleted for good
  var PROT_ON = "This take is protected: never to the trash, never deleted; the shield takes the protection off";
  var PROT_OFF = "Protect this take: never to the trash, never deleted for good";
  function protBtn(r, data, named) {                 // HERESY 1434: named, the takes' list's rule (its name, no tip)
    return '<button type="button" class="coll-act prot" ' + data + ' aria-pressed="' + !!r.protected + '" aria-label="' + (r.protected ? "Take its protection off" : "Protect it") +
      '"' + (named ? "" : ' data-tip="' + (r.protected ? PROT_ON : PROT_OFF) + '"') + ">" + ico("shield") + "</button>";
  }
  // HERESY 1082: the Librarian's marks for a take in the Creator's column: derived, workspaces, like, dislike, note
  function cardExtras(name) {
    var r = rowOf(name);
    if (!r) return "";
    return '<div class="take-extra"><span class="coll-badges">' + r.derived.map(dbadge).join("") +
      r.workspaces.map(function (w) { return wsBadge(w); }).join("") + unsungBadge(name) + tailBadge(name) + "</span>" +
      '<span class="take-rate"><button type="button" class="coll-act" data-lrate="1" data-name="' + esc(name) + '" aria-pressed="' + (r.rating > 0) + '" aria-label="Like">' + ico("like") + "</button>" +
      markBtns(name) +                                 // HERESY 1802: 🔥 💎 after 👍
      '<button type="button" class="coll-act" data-lrate="-1" data-name="' + esc(name) + '" aria-pressed="' + (r.rating < 0) + '" aria-label="Dislike" data-tip="' + DIS_TIP + '">' + ico("dislike") + "</button>" +
      // HERESY 1167 (Viktor: «У Творца во фрейме Takes… И нет звёздочки»): the favourite beside them, as on the Librarian's cards
      '<button type="button" class="coll-act fav" data-lfav="1" data-name="' + esc(name) + '" aria-pressed="' + favOf(name, r) + '" aria-label="Favourite" data-tip="Favourite">' + ico("star") + "</button>" +
      protBtn(r, 'data-lprot="1" data-name="' + esc(name) + '"', true) +
      (window.HeresyAutoEq && !r.blind ? window.HeresyAutoEq.cardBtn(r) : "") +   // HERESY 3476
      noteBtn(r, 'data-lnote="' + esc(name) + '"') + "</span>" + voiceBadge(name) + "</div>";   // HERESY 1825: on every card, grey without a note
  }
  function favOf(name, r) { var t = state.hooks && state.hooks.findTake ? state.hooks.findTake(name) : null; return t ? !!t.favorite : !!r.favorite; }
  // HERESY 1802 (Viktor 27.10.2026: «Может давай повсюду в Студии прикрутим к картам треков 🔥 и 💎? После кнопки thumbup?»): two marks of a take's own
  // after 👍 wherever a take shows its marks (the cards, the Creator's takes, the sheet, the take's head, the player); on or off, seen at once,
  // confirmed by the lab, held over an older list as the star is; one handler for all of them (data-hmark)
  var MARKS = [["fire", "flame", "On fire"], ["gem", "gem", "A gem"]];
  function markOf(name, m) { var r = rowOf(name), h = held[name] && held[name][m]; return h ? !!h.v : !!(r && r[m]); }
  function markBtns(name, cls) {
    return MARKS.map(function (k) {
      var on = markOf(name, k[0]);
      return '<button type="button" class="' + (cls || "coll-act") + " hmark hmark-" + k[0] + '" data-hmark="' + k[0] + '" data-name="' + esc(name) + '" aria-pressed="' + on +
        '" aria-label="' + k[2] + '" data-tip="' + k[2] + '">' + ico(k[1]) + "</button>";
    }).join("") + reactBtn(name, cls);                 // HERESY 1873: the take's reaction after 🔥 💎
  }
  // HERESY 1873 (Viktor 29.10.2026: «как на Фейсбуке сделаем полосу с emoji?»; «выбранной реакцией заменяй кнопку плюса. Так не будет сдвигов в
  // полосе… иконку в ту полосу 14 в самом начале добавь на обнуление реакции»): one reaction a take. The button is its face, or a smile with a plus
  // when there is none, so the row never moves; a click opens the palette by zones: «No reaction» first, a face sets it (the chosen one again takes
  // it off), and the palette closes. Kept by the lab, seen at once wherever the take shows its marks
  var REACT_ADD = '<svg class="ui-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
    '<path d="M21 12a9 9 0 1 1-6.2-8.56"/><path d="M8 14s1.5 2 4 2 4-2 4-2"/><path d="M9 9h.01M15 9h.01"/><path d="M19 2v6M16 5h6"/></svg>';
  var REACT_NONE = '<svg class="ui-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
    '<circle cx="12" cy="12" r="9"/><path d="M5.6 5.6l12.8 12.8"/></svg>';
  function reactOf(name) {
    var h = held[name] && held[name].react, r = rowOf(name);
    return (h ? h.v : (r && r.react)) || "";
  }
  function reactRow(key) { return REACTS.filter(function (x) { return x[0] === key; })[0] || null; }
  function reactFace(name) { var x = reactRow(reactOf(name)); return x ? '<span class="hreact-e">' + x[1] + "</span>" : REACT_ADD; }
  function reactTip(name) { var x = reactRow(reactOf(name)); return x ? tr(x[2]) + " \u00b7 " + tr("a click changes it or takes it off") : "Reactions: a click opens them all, by zones"; }
  function reactBtn(name, cls) {
    return '<button type="button" class="' + (cls || "coll-act") + ' hreact" data-hreact="' + esc(name) + '" aria-haspopup="dialog" aria-pressed="' + !!reactOf(name) +
      '" aria-label="Reactions" data-tip="' + esc(reactTip(name)) + '">' + reactFace(name) + "</button>";
  }
  var reactPal = null;
  // HERESY 1877 (Viktor 29.10.2026: «прорисовываем эту реакцию, едва заметную монотонную в песочном бекграунде карточки. И эту опцию в юзерские
  // предпочтения в Движке»): Engine → Defaults → «A take's reaction faint in its card's background», off unless ticked
  function reactMark(name) {
    var on = false;
    try { on = localStorage.getItem("yue2.reactMark") === "on"; } catch (e) { on = false; }
    var x = on ? reactRow(reactOf(name)) : null;
    return x ? '<span class="coll-react-wm" aria-hidden="true">' + x[1] + "</span>" : "";
  }
  function reactPaint(name) {
    Array.prototype.forEach.call(document.querySelectorAll("[data-hreact]"), function (b) {
      if (b.dataset.hreact !== name) return;
      b.innerHTML = reactFace(name);
      b.setAttribute("aria-pressed", String(!!reactOf(name)));
      b.dataset.tip = reactTip(name);
    });
  }
  function setReact(name, key) {
    var r = rowOf(name), asked = rateSeq, was = reactOf(name);
    key = reactRow(key) ? key : "";
    hold(name, "react", key);
    if (r) r.react = key;
    reactPaint(name);
    return api("/collection", { op: "react", react: key, names: [name] }).then(function (d) {
      state.rows = d.takes ? fresh(d.takes, asked) : state.rows; paint(); reactPaint(name);
      if (state.hooks.libraryChanged) state.hooks.libraryChanged();
    }, function (e) { hold(name, "react", was); if (r) r.react = was; reactPaint(name); toast(e.message, true); });
  }
  function reactClose() {
    if (!reactPal) return;
    reactPal.el.remove();
    if (reactPal.from && reactPal.from.isConnected) reactPal.from.setAttribute("aria-expanded", "false");
    reactPal = null;
  }
  function reactOpen(btn) {
    var name = btn.dataset.hreact;
    if (reactPal && reactPal.name === name && reactPal.from === btn) return reactClose();
    reactClose();
    var el = document.createElement("div"), on = reactOf(name), zones = [];
    el.className = "hreact-pal";
    el.setAttribute("role", "dialog");
    el.setAttribute("aria-label", "Reactions");
    REACTS.forEach(function (x) { if (zones.indexOf(x[3]) < 0) zones.push(x[3]); });
    el.innerHTML = '<div class="hreact-zone hreact-clear"><div class="hreact-row"><button type="button" class="hreact-pick" data-hreact-key="" aria-pressed="' + !on +
      '" aria-label="No reaction" data-tip="No reaction">' + REACT_NONE + '</button></div><div class="hreact-z" aria-hidden="true">\u00a0</div></div>' +
      zones.map(function (z) {
        return '<div class="hreact-zone"><div class="hreact-row">' + REACTS.filter(function (x) { return x[3] === z; }).map(function (x) {
          return '<button type="button" class="hreact-pick" data-hreact-key="' + x[0] + '" aria-pressed="' + (on === x[0]) + '" aria-label="' + x[2] + '" data-tip="' + x[2] + '">' +
            '<span class="hreact-e">' + x[1] + "</span></button>";
        }).join("") + '</div><div class="hreact-z">' + z + "</div></div>";
      }).join("");
    document.body.appendChild(el);
    reactPal = { el: el, name: name, from: btn };
    RuachEsc.on(el, reactClose);
    btn.setAttribute("aria-expanded", "true");
    var b = btn.getBoundingClientRect(), p = el.getBoundingClientRect(), gap = 8;
    var top = b.top - p.height - gap >= 8 ? b.top - p.height - gap : Math.min(window.innerHeight - p.height - 8, b.bottom + gap);   // above it, as Facebook's, else below
    var left = Math.max(8, Math.min(window.innerWidth - p.width - 8, b.left + b.width / 2 - p.width / 2));
    el.style.top = Math.round(top) + "px"; el.style.left = Math.round(left) + "px";
    el.addEventListener("click", function (e) {
      var k = e.target.closest("[data-hreact-key]");
      if (!k) return;
      e.preventDefault(); e.stopPropagation();
      var key = k.dataset.hreactKey;
      setReact(name, key && key !== reactOf(name) ? key : "");
      reactClose();
    });
  }
  document.addEventListener("click", function (e) {
    var b = e.target.closest && e.target.closest("[data-hreact]");
    if (!b || !b.dataset.hreact) return;
    e.preventDefault(); e.stopPropagation();
    reactOpen(b);
  }, true);
  document.addEventListener("mousedown", function (e) {
    if (reactPal && !reactPal.el.contains(e.target) && !(e.target.closest && e.target.closest("[data-hreact]"))) reactClose();
  }, true);
  window.addEventListener("resize", reactClose);
  function paintMarks(name) {
    Array.prototype.forEach.call(document.querySelectorAll("[data-hmark]"), function (b) {
      if (b.dataset.name === name) b.setAttribute("aria-pressed", String(markOf(name, b.dataset.hmark)));
    });
    reactPaint(name);                                  // HERESY 1873
    // HERESY 3009 (Viktor 25.11.2026, the compare window: «манипуляции с пальчиком вверх и с обнулением огонька и диаманда, как мы сделали это с
    // карточками в Библиотекаре, в сравнителе не работают. Огонёк не поднимает пальчик вверх и прочее»): the window's 🔥 💎 were the cards' own and
    // wrote the like with them (2902), but its 👍 👎 are its own buttons and were never told: said here, wherever a take's marks change
    try { window.dispatchEvent(new CustomEvent("ruach-marks", { detail: { name: name } })); } catch (e) { /* no CustomEvent: the window paints on its own clicks */ }
  }
  // HERESY 2902 (Viktor 20.11.2026, the take card's reactions): linked, a user default on (Engine → Defaults, yue2.reactLink "off" to unlink): 🔥 or 💎
  // switched on likes the take too; 👎 switched on takes off the like, 🔥 and 💎; the faces (1873) untouched. Wherever the buttons live (the cards, the
  // Library's rows, the compare window, the player): they all come here. One write to the lab (op marks), never a rate and two marks racing
  function linked() { try { return localStorage.getItem("yue2.reactLink") !== "off"; } catch (e) { return true; } }
  function linkedWrite(name, s) {
    var r = rowOf(name), asked = rateSeq, before = { rating: rating(name), fire: markOf(name, "fire"), gem: markOf(name, "gem") };
    var put = function (v) {
      if ("rating" in v) { remember(name, v.rating); if (r) r.rating = v.rating; }
      ["fire", "gem"].forEach(function (m) { if (m in v) { hold(name, m, v[m]); if (r) r[m] = v[m]; } });
      paint(); paintMarks(name);
      if (state.hooks.libraryChanged) state.hooks.libraryChanged();
    };
    put(s);
    return marksWrite([name], s).then(function (d) {
      state.rows = d.takes ? fresh(d.takes, asked) : state.rows; paint(); paintMarks(name);
      if (state.hooks.libraryChanged) state.hooks.libraryChanged();
      return s.rating;
    }, function (e) { put(before); throw e; });
  }
  // a lab older than the page (its lab not reloaded yet, a page served before its lab) answers op marks «unknown op»: then the same, as the writes
  // it knows, one after the other (the rate first, the marks after it), never a refusal for what it can do
  function marksWrite(names, s, undo) {
    return api("/collection", Object.assign({ op: "marks", names: names }, s, undo ? { undo: true } : null)).catch(function (e) {
      if (!/unknown op/i.test(String(e && e.message))) throw e;
      var p = "rating" in s ? api("/collection", { op: "rate", names: names, value: s.rating }) : Promise.resolve(null);
      ["fire", "gem"].forEach(function (m) { if (m in s) p = p.then(function () { return api("/collection", { op: "mark", mark: m, names: names, on: !!s[m] }); }); });
      return p;
    });
  }
  function setMark(name, m, on) {
    if (on && linked() && rating(name) !== 1) {          // HERESY 2902: 🔥 or 💎 on likes it too, in the same write
      var s = { rating: 1 }; s[m] = true;
      return linkedWrite(name, s).catch(function (e) { toast(e.message, true); });
    }
    var r = rowOf(name), asked = rateSeq;
    hold(name, m, on);
    if (r) r[m] = on;
    paintMarks(name);
    return api("/collection", { op: "mark", mark: m, names: [name], on: on }).then(function (d) {
      state.rows = d.takes ? fresh(d.takes, asked) : state.rows; paint(); paintMarks(name);
      if (state.hooks.libraryChanged) state.hooks.libraryChanged();
    }, function (e) { hold(name, m, !on); if (r) r[m] = !on; paintMarks(name); toast(e.message, true); });
  }
  document.addEventListener("click", function (e) {
    var b = e.target.closest && e.target.closest("[data-hmark]");
    if (!b || !b.dataset.name) return;
    e.preventDefault(); e.stopPropagation();
    var veil = b.closest(".is-veiled");                  // HERESY 3572: the compare window in Blind shows it unlit: a press sets it, never takes it back
    setMark(b.dataset.name, b.dataset.hmark, veil ? true : !markOf(b.dataset.name, b.dataset.hmark));
    if (veil) veil.dispatchEvent(new CustomEvent("cmp-unveil", { bubbles: true }));
  }, true);

  // HERESY 1166: a frozen card's check, rename and actions answer nothing; its play button and its title still do
  // HERESY 2872 (Viktor 19.11.2026, about 23:05): a title past its two lines is cut with «…»; its whole text in its tip then (and only then)
  function clampTips() {
    Array.prototype.forEach.call($("collGrid").querySelectorAll(".coll-title-text"), function (t) {
      var cut = t.scrollHeight > t.clientHeight + 1;
      if (cut) { t.dataset.tip = t.textContent; t.dataset.tipOwn = "1"; t.dataset.tipCut = "1"; }
      else if (t.dataset.tipCut) { delete t.dataset.tip; delete t.dataset.tipOwn; delete t.dataset.tipCut; }
    });
  }
  function iceCards() {
    if (!$("collGrid").classList.contains("list")) requestAnimationFrame(clampTips);   // HERESY 2872
    Array.prototype.forEach.call($("collGrid").querySelectorAll(".coll-card.is-frozen"), function (c) {
      c.setAttribute("draggable", "false");
      Array.prototype.forEach.call(c.querySelectorAll(".coll-check input, .coll-ren, .coll-act"), function (b) { b.disabled = true; b.dataset.grey = "Frozen with its workspace: unfreeze it first (⋯ beside the workspace's name)"; });   // 3570: under the pointer it says why
    });
  }
  function paint() {
    // HERESY 3457b (the audit of 16.12.2026): a card's title being typed in (renameIn) is not painted away by a repaint (a take landing, another
    // window's change): the repaint waits for the field's Enter, Esc or blur, then comes
    var ed = document.activeElement;
    if (ed && ed.classList && ed.classList.contains("coll-title-edit") && $("collGrid") && $("collGrid").contains(ed)) { state.paintHeld = true; return; }
    paintSide();
    colHeadSoon();                                         // HERESY 3273: the columns' heads, once the rows are laid out
    if (state.place !== "__trash" && $("collTriage")) $("collTriage").hidden = true;
    var trash = inTrash();                                 // HERESY 1337: the takes' trash or the art's
    $("collBar").hidden = trash; $("collTrashBar").hidden = !trash; $("collSlot").hidden = trash; $("collHeadTools").hidden = trash;
    $("collTrashDays").closest("label").style.display = state.place === "__trash_art" ? "none" : "";   // the takes' trash's own
    if (state.place === "__trash_art") return paintArtBin();
    if (trash) return paintTrash();
    // HERESY 1731: the playlist's own view, no tiles, no filter, no bar, no pins
    var plOn = state.place === "__playlist";
    $("collBar").hidden = plOn; $("collSlot").hidden = plOn; $("collHeadTools").hidden = plOn;
    if (plOn) return plPaint();
    var rows = shown(), view = recall(VIEW_KEY) || "tiles";
    $("collGrid").className = "coll-grid " + view;
    Array.prototype.forEach.call(document.querySelectorAll("[data-coll-view]"), function (b) { b.classList.toggle("is-on", b.dataset.collView === view); });
    // HERESY 1167: whole rows, about thirty cards at a time; a repaint keeps as many as were shown, a new view starts anew
    var per = perRow(), sig = viewSig();
    if (sig !== LAZY.sig) { LAZY.sig = sig; LAZY.shown = batch(); }
    LAZY.shown = Math.max(batch(), Math.ceil(LAZY.shown / per) * per);
    LAZY.rows = books(rows);                       // HERESY 2402: a Narrator's book one card, its parts in its overlay
    $("collGrid").innerHTML = LAZY.rows.length ? LAZY.rows.slice(0, LAZY.shown).map(cardOf).join("")
      : emptyHtml();                                 // HERESY 2046
    moreWatch();
    iceCards();                                    // HERESY 1166: a frozen card's controls off
    paintHead(rows);
    bookRepaint();                                 // HERESY 2402: an open book follows its parts' marks
  }
  // the next whole rows, as the end of the list nears (the sentinel under the grid in sight, or nearly)
  var LAZY = { shown: 0, sig: "", rows: [], io: null };
  function perRow() {
    var g = $("collGrid"), cs = getComputedStyle(g), tpl = cs.gridTemplateColumns || "";
    if (cs.display !== "grid" || !tpl || tpl === "none") return 1;
    var m = /repeat\((\d+)/.exec(tpl);           // a hidden grid answers with its rule, not its columns
    return Math.max(1, m ? +m[1] : tpl.split(" ").filter(Boolean).length);
  }
  function batch() { var n = perRow(); return n * Math.ceil(30 / n); }
  function viewSig() {
    return [state.place, state.q, JSON.stringify(state.kinds), JSON.stringify(state.derived), state.logic, recall(SORT_KEY) || "new", recall(VIEW_KEY) || "tiles"].join("|");
  }
  function moreWatch() {
    var g = $("collGrid"), s = $("collMore");
    if (!s) {
      s = document.createElement("div");
      s.id = "collMore"; s.className = "coll-more"; s.setAttribute("aria-hidden", "true");
      g.insertAdjacentElement("afterend", s);
    }
    s.hidden = LAZY.shown >= LAZY.rows.length;
    if (!LAZY.io && window.IntersectionObserver) {
      LAZY.io = new IntersectionObserver(function (es) { if (es.some(function (x) { return x.isIntersecting; })) more(); }, { rootMargin: "0px 0px 900px 0px" });
      LAZY.io.observe(s);
    }
  }
  function more() {
    var s = $("collMore");
    if (!s || s.hidden || inTrash() || LAZY.shown >= LAZY.rows.length) return;
    var from = LAZY.shown;
    LAZY.shown = Math.min(LAZY.rows.length, from + batch());
    $("collGrid").insertAdjacentHTML("beforeend", LAZY.rows.slice(from, LAZY.shown).map(cardOf).join(""));   // HERESY 2402
    iceCards();
    colHeadSoon();                                 // HERESY 3273: the new rows' columns evened
    s.hidden = LAZY.shown >= LAZY.rows.length;
    requestAnimationFrame(function () {           // still in sight (a short batch, a tall window): the next one too
      var b = s.getBoundingClientRect();
      if (!s.hidden && b.top < innerHeight + 900 && b.width) more();
    });
  }
  // a take to reveal: the rows up to it brought in first
  function bringIn(name) {
    var i = LAZY.rows.map(function (r) { return r.name; }).indexOf(name), per = perRow();
    if (i >= LAZY.shown) { LAZY.shown = (Math.ceil((i + 1) / per) + 1) * per; paint(); }
  }
  // HERESY 2872 (Viktor 19.11.2026, about 23:20: the ring round ▶ «реально уродская»): a card's ▶ and ⏸ are the player's own (index.html #playBtn),
  // drawn as it draws them, no ring and no ground
  function cardGlyph(on) {                           // HERESY 2873: the one drawing (heresy-icons.js), the player's classes
    var k = on ? "pause" : "play", H = window.HeresyIcons;
    return H && H.paths ? '<svg class="play-icon play-icon-' + k + '" viewBox="0 0 24 24" aria-hidden="true">' + H.paths(k) + "</svg>" : (on ? "\u275a\u275a" : "\u25b6");
  }
  // HERESY 2872 (Viktor 19.11.2026: «Слепое» под кнопкой Play, глаз, закрытый рукой, заметно больше, прозрачность 30–40 %): our own drawing, an eye
  // with a hand held over it, at the card's left under ▶
  var BLIND_SAY = "Blind: what made its takes is hidden";
  var BLIND_SVG = '<svg class="coll-blind-ico" viewBox="0 0 32 32" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">' +
    '<path d="M3 16c3-5.2 7.6-8 13-8s10 2.8 13 8c-3 5.2-7.6 8-13 8S6 21.2 3 16z"/><circle cx="12.5" cy="16" r="3.4"/><circle cx="12.5" cy="16" r="1" fill="currentColor"/>' +
    '<path class="coll-blind-hand" d="M15.5 30v-6.2l-2.6-3.6a1.7 1.7 0 0 1 2.7-2l1.7 2.1V9.6a1.6 1.6 0 0 1 3.2 0v7.2V7.4a1.6 1.6 0 0 1 3.2 0v9.4V8.6a1.6 1.6 0 0 1 3.2 0v8.4-5.2a1.6 1.6 0 0 1 3.2 0V21c0 5-3.4 9-8 9z"/></svg>';
  // HERESY 2872: a take's workspaces as one button in the bottom bar: the glyph (WS_GLYPH, to swap), a count when there are more than one,
  // the names in its tip, a click opens them in the Studio's own list: a click on one goes there, its ✕ takes the take out of it after the usual question
  // Viktor's choice (19.11.2026, about 23:00): a database, discs stacked one above another (Lucide's database, ISC); no other icon of the Studio is a
  // cylinder (the nearest: disc, hard-drive, archive, layers)
  var WS_GLYPH = '<svg class="coll-ws-ico" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">' +
    '<ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v14c0 1.66 3.58 3 8 3s8-1.34 8-3V5"/><path d="M4 12c0 1.66 3.58 3 8 3s8-1.34 8-3"/></svg>';
  function wsBtn(r) {
    var ws = r.workspaces || [];
    if (!ws.length) return "";
    var tip = tl(ws.length > 1 ? "In {0} workspaces:" : "In the workspace:").replace("{0}", ws.length) + "\n" + ws.map(wsShow).join("\n");   // HERESY 2919
    return '<button type="button" class="coll-act coll-wsbtn" data-cws="1" aria-label="' + esc(tip.replace(/\n/g, "; ")) + '" data-tip="' + esc(tip) + '" translate="no">' + WS_GLYPH +
      (ws.length > 1 ? '<b class="coll-ws-n">' + ws.length + "</b>" : "") + "</button>";
  }
  function wsList(name) {
    var r = rowOf(name), t = state.hooks.findTake ? state.hooks.findTake(name) : null, title = r ? r.title : name;
    if (!r || !window.HeresyDialog || !window.HeresyDialog.choose) return Promise.resolve();
    var here = state.place, out = tl("Take it out of this workspace");
    // HERESY 2956: in the tree's order, each with its emoji in a column of its own and its parents' path, as the column shows them
    var items = wsChoiceRows(treeOrder((r.workspaces || []).filter(function (w) { return state.ws.indexOf(w) >= 0; }), treeOpts().sort === "az" ? "az" : "group")).map(function (it) {
      var w = it.value;
      return Object.assign(it, { value: { go: w }, depth: 0, label: wsParts(w).map(function (x, i) { return wsEm(wsParts(w).slice(0, i + 1).join(SEP)).name; }).join(SEP), path: "", current: w === here, note: w === here ? tl("open now") : "",
                                 act: frozenWs(w) ? null : { value: { out: w }, label: "\u2715", tip: out } });
    });
    return window.HeresyDialog.choose(tl("Its workspaces") + "\n\n" + tl("“{0}” is in these. A click on one opens it; ✕ takes the take out of it (it stays in the library and in the others).").replace("{0}", title),
      items, { cancel: tl("Close"), closeTop: true }).then(function (v) {
      if (!v) return;
      // HERESY 2910 (Viktor 20.11.2026, in «All workspaces»: «Нажал на пространство. Показывает, что уже здесь, но не переместило в само пространство…
      // Переместилось только с обновлением страницы»): openPlace() only set the place and the bar; nothing painted the grid, so the list stayed
      // All's while the place had changed (the second try said «open now»). Now the Library goes there as a found take does: the place, the grid,
      // the rows up to the take brought in (the lazy grid's batches), and the take in view and lit
      if (v.go) { setTimeout(function () { openFound(name, v.go); }, 150); return; }   // once the list's window has gone (120 ms): its focus given back scrolled the view to the top
      if (!v.out) return;
      return ask(tl("Take “{0}” out of “{1}”?").replace("{0}", title).replace("{1}", v.out) + "\n\n" + tl("It stays in the library and in any other workspace; only this workspace lets it go."), { ok: tl("Take it out"), danger: true }).then(function (yes) {
        if (yes) return act({ op: "ws-remove", workspace: v.out, names: [name] }, tl("Taken out of “{0}”").replace("{0}", v.out));
      });
    });
  }
  function cardHtml(r) {
    var clock = state.hooks.clock, ago = state.hooks.ago, blindRow = !!r.blind;
    {
      var sel = !!state.sel[r.name], now = state.hooks.playing ? state.hooks.playing() : {};
      var mine = now.name === r.name;
      var art = window.HeresyArt ? window.HeresyArt.url(r.name) : "";   // HERESY 1154: beside the title, not in the play button
      return '<article class="coll-card' + (blindRow ? " is-blind" : "") + (sel ? " is-sel" : "") + (r.hidden ? " is-hidden-take" : "") + (!r.hidden && state.reveal && r.rating < 0 && !showDis() ? " is-dis-hidden" : "") /* HERESY 2058 */ + (r.frozen ? " is-frozen" : "") + (r.fresh ? " is-fresh" : "") + (window.HeresyRegen && window.HeresyRegen.has(r.name) ? " is-regenerating" : "") + (mine ? " is-current" : "") + (mine && now.playing ? " is-sounding" : "") + (art ? " has-art" : "") + '" data-name="' + esc(r.name) + '"' + sandAt(r.name) + ' draggable="true">' + reactMark(r.name) +   // HERESY 1877
        '<label class="coll-check"><input type="checkbox" name="collSel" data-sel="' + esc(r.name) + '"' + (sel ? " checked" : "") + ' aria-label="Select" /></label>' +
        '<button type="button" class="coll-play' + (mine && now.playing ? " is-playing" : "") + '" data-play="' + esc(r.name) + '" aria-label="' + (mine && now.playing ? "Pause" : "Play") + '">' + cardGlyph(mine && now.playing) + "</button>" +
        (blindRow ? '<span class="coll-blindmark" role="img" aria-label="' + esc(tl(BLIND_SAY)) + '" data-tip="' + BLIND_SAY + '">' + BLIND_SVG + "</span>" : "") +   // HERESY 2872: in the background, top right
        '<div class="coll-body"><div class="coll-title"><span class="coll-title-text" data-open="' + esc(r.name) + '">' + esc(r.title) + "</span>" +
        '<button type="button" class="coll-ren" data-ren="' + esc(r.name) + '" title="Rename" aria-label="Rename">✎</button></div>' +
        // HERESY 1165: each piece its own text, so the words among the numbers translate (heresy-i18n.js matches whole texts)
        // HERESY 2872 (Viktor 19.11.2026, the night order on the cards): the time, the length, the way it was made and how it was made in one row, 2 pt
        // larger; a blind take's time is its mark under ▶, so its row starts at the length
        '<div class="coll-meta">' + [blindRow ? "" : state.hooks.when ? state.hooks.when(r.created, r.name) : "<span>" + esc(r.created ? ago(r.created) : "") + "</span>",
          r.seconds ? "<span>" + clock(r.seconds) + "</span>" : "" /* HERESY 1720 */, r.cot ? "<span>" + esc(cotWord(r.cot)) + "</span>" : ""].filter(Boolean).join('<span class="coll-dot"> · </span>') +
          badge(KINDS[r.kind] || r.kind, "k-" + r.kind + " coll-kind") + "</div>" +
        '<div class="coll-badges">' + realmBadge(r) /* HERESY 2294 */ + (r.no_train ? badge("never for training", "k-notrain") : "") /* HERESY 2333: the Reader's takes, never for training */ + r.derived.map(dbadge).join("") +
        // HERESY 2872: the workspaces are one button in the bottom bar now (one per line, they swelled the card)
        // HERESY 1162: what it was made again from, on its card
        (r.regen_of && !blindRow ? '<span class="coll-badge rg' + (rowOf(r.regen_of) ? "" : " is-gone") + '" data-tip="Regenerated with a new seed from ' + esc(r.regen_of) + (rowOf(r.regen_of) ? "" : " \u00b7 \ud83d\uddd1") + '">regen</span>' : "") + unsungBadge(r.name) + tailBadge(r.name) + voiceBadge(r.name) + "</div>" +
        (idQuery(state.q) ? foundAt(r) : "") +            // HERESY 2058: where a take found by its ID lives, each place a button
        "</div>" +
        // HERESY 1155 (Viktor: «Не уходим из студии в другие окна и вкладки, если не нужно»): the whole picture over the page
        (art ? '<button type="button" class="coll-art" data-art="' + esc(r.name) + '" style="background-image:url(&quot;' + esc(art) + '&quot;)" data-tip="The artwork: see it whole" aria-label="The artwork"></button>' : "") +
        // HERESY 1048: like, dislike, favourite, Post and the menu, on the card itself
        '<div class="coll-acts"><button type="button" class="coll-act" data-crate="1" aria-pressed="' + (r.rating > 0) + '" aria-label="Like">' + ico("like") + '</button>' +
        markBtns(r.name) +                             // HERESY 1802: 🔥 💎 after 👍
        '<button type="button" class="coll-act fav" data-cfav="1" aria-pressed="' + r.favorite + '" aria-label="Favourite" data-tip="Favourite">' + ico("star") + "</button>" +
        (window.HeresyBroadcaster && !blindRow ? window.HeresyBroadcaster.cardBtn(r) : "") +   // HERESY 3519: the headphones, on which channels of the radio it is
        protBtn(r, 'data-cprot="1"') +
        // HERESY 1900 (Viktor 29.10.2026: «дизлайк вынеси из общей полосы реакций и тоже обособь… после щита защиты, чтобы ненароком не кликнуть пальцем вниз»)
        '<button type="button" class="coll-act coll-dis" data-crate="-1" aria-pressed="' + (r.rating < 0) + '" aria-label="Dislike" data-tip="' + DIS_TIP + '">' + ico("dislike") + '</button>' +
        // HERESY 1058: a note is a mark at the row's end (its words on hover, the sheet to edit), so cards keep one height; 1825: on every card, a click writes it
        (family(r) ? '<button type="button" class="coll-act coll-tree" data-ctree="1" aria-label="Family tree" data-tip="Its family tree: where it came from and what came of it">' + TREE_ICO + "</button>" : "") +   // HERESY 1988
        (window.HeresyAutoEq && !blindRow ? window.HeresyAutoEq.cardBtn(r) : "") +   // HERESY 3476: its equalized versions B
        wsBtn(r) +                                     // HERESY 2872: its workspaces, 10 px before the note
        noteBtn(r, 'data-cnote="' + esc(r.name) + '"') +
        // HERESY 1900 («уведи вправо троеточие… иконку заметки поставь перед троеточием с небольшим отступом»): ⋯ last, at the strip's right end
        '<button type="button" class="coll-act coll-more-btn" data-cmenu="1" title="More (or right-click the card)" aria-label="More">' + ico("ellipsis") + "</button>" + "</div></article>" +   // HERESY 2550: drawn
        clipCards(r);                              // HERESY 2327
    }
  }
  // HERESY 2327 (Viktor 10.11.2026: the clip of «Буратино» had no card in the Library beside its song): a take's finished clips (each shape its own),
  // each a card right after the take's, so it stands in the song's realm and workspace; ▶ plays it over the page, 🎥 opens the take in the Videographer
  function clipCards(r) {
    var cs = (state.clips || {})[r.name];
    if (!cs || !cs.length || inTrash()) return "";
    clipWire();
    var clock = state.hooks.clock;
    return cs.map(function (c) {
      var reel = c.kind === "reel", key = r.name + "|" + c.shape + (reel ? "|reel" : "|clip") + (c.h3 ? "|h3" : ""), go = tr("Open in the Videographer");
      return '<article class="coll-card coll-clip" data-clipof="' + esc(r.name) + '">' +
        '<button type="button" class="coll-play" data-cclip="' + esc(key) + '" aria-label="' + esc(tr(reel ? "Play the reel" : "Play the clip")) + '">' + ico("play") + "</button>" +   // HERESY 3513: a reel, its own card
        '<div class="coll-body"><div class="coll-title"><span class="coll-title-text" data-cclip="' + esc(key) + '">\ud83c\udfac ' + esc(c.title || r.title) + "</span></div>" +
        '<div class="coll-meta"><span>' + esc(tr(reel ? "Reel" : "Video clip")) + '</span> · <span translate="no">' + esc(c.shape) + "</span>" + (c.seconds ? " · <span>" + clock(c.seconds) + "</span>" : "") +
        " · <span>" + Math.max(1, Math.round((c.bytes || 0) / 1048576)) + " MB</span></div>" +
        '<div class="coll-badges">' + realmBadge(r) + "</div></div>" +
        '<div class="coll-acts"><button type="button" class="coll-act" data-cclipgo="' + esc(r.name) + '" data-tip="' + esc(go) + '" aria-label="' + esc(go) + '">\ud83c\udfa5</button></div></article>';
    }).join("");
  }
  function clipWire() {
    if (clipWire.done || !$("collGrid")) return;
    clipWire.done = true;
    $("collGrid").addEventListener("click", function (e) {      // before the grid's own (a clip's card is no take's: no data-name)
      var p = e.target.closest && e.target.closest("[data-cclip]"), g = e.target.closest && e.target.closest("[data-cclipgo]");
      if (!p && !g) return;
      e.preventDefault(); e.stopPropagation();
      if (g) return clipGo(g.dataset.cclipgo);
      clipPlay(p.dataset.cclip);
    }, true);
  }
  function clipGo(name) {
    if (state.hooks.openTake) state.hooks.openTake(name, "create");
    var tab = document.querySelector('.topbar [data-tab="video"]');
    if (tab) tab.click();
  }
  function clipPlay(key) {
    var k = String(key).split("|"), name = k[0], shape = k[1] || "16:9";
    var src = (k[2] === "reel" ? "/lab/video/reel.mp4?name=" : "/lab/video/clip.mp4?name=") + encodeURIComponent(name) + (k[2] === "reel" || shape !== "16:9" ? "&shape=" + encodeURIComponent(shape) : "");   // HERESY 3513
    Array.prototype.forEach.call(document.querySelectorAll("audio, video"), function (m) { if (!m.paused) m.pause(); });   // one sound at a time (1860)
    var o = document.createElement("div");
    o.className = "coll-clip-over";
    o.setAttribute("role", "dialog");
    o.style.cssText = "position:fixed;inset:0;z-index:9000;background:rgba(0,0,0,.88);display:flex;flex-direction:column;align-items:center;justify-content:center;gap:12px;padding:16px";
    o.innerHTML = '<video controls autoplay playsinline preload="auto" style="max-width:100%;max-height:calc(100vh - 90px);background:#000;border-radius:6px" src="' + esc(src) + '"></video>' +
      // HERESY 3543: the browser's own player saves the film too: MiniMax H3's licence stands here as it does under the Videographer's viewer
      (k[3] === "h3" ? '<p class="coll-clip-h3" style="margin:0;color:#ddd;font-size:12.5px;text-align:center">' + esc(tr("Filmed by MiniMax H3: say it is machine-made when you post it. Its licence does not allow showing it in the EU, the UK, South Korea or the USA.")) + "</p>" : "") +
      '<div style="display:flex;gap:8px"><button type="button" class="btn ghost small" data-x="go">\ud83c\udfa5 ' + esc(tr("Open in the Videographer")) + "</button>" +
      '<button type="button" class="btn ghost small" data-x="close">' + esc(tr("Close")) + "</button></div>";
    var close = function () { var v = o.querySelector("video"); if (v) { v.pause(); v.removeAttribute("src"); v.load(); } o.remove(); };
    o.addEventListener("click", function (e) {
      var b = e.target.closest("[data-x]");
      if (b && b.dataset.x === "go") { close(); return clipGo(name); }
      if (b || e.target === o) close();
    });
    RuachEsc.on(o, close);
    document.body.appendChild(o);
  }
  // HERESY 2046 (Viktor: «Если по фильтру ничего не найдено… очень мелкая. Увеличить, в две строки, отцентрировать»): what is empty and why
  function emptyHtml() {
    var on = filterOn().length, q = state.q;
    var why = q && on ? tr("No take matches “{0}” with the filters on.").replace("{0}", q) : q ? tr("No take matches “{0}”.").replace("{0}", q)
      : on ? tr("No take passes the filters.") : tr("This place has no takes to show.");
    return '<div class="coll-empty coll-none"><p class="coll-none-1">' + esc(tr("Nothing here")) + '</p><p class="coll-none-2">' + esc(why) + "</p>" +
      (q || on ? '<p class="coll-none-3"><button type="button" class="btn ghost small" data-coll-reset="1">' + esc(tr("Clear the search and the filters")) + "</button></p>"
        : !state.rows.length ? '<p class="coll-none-3"><button type="button" class="btn ghost small" data-restore-open="1">' + esc(tr("Bring songs back from a folder…")) + "</button></p>" : "") + "</div>";   // HERESY 3485: a library with no song at all
  }
  // HERESY 3341 (Viktor 08.12.2026 ~13:54: «было бы хорошо, если бы при наведении на пространство, архив или мусорку., тултипом, помимо заметки
  // пространства, показывалось занимаемое на диске место. И это же добавить в (i) статистики пространства, что висит в баре с кнопками и поиском.»):
  // the room a place takes on disk, under its name in its row's tip (a workspace and each section, Archived and each archived workspace, the Trash and
  // the Art's; a workspace's note keeps its own tip beside the column) and in ⓘ. The lab counts each take's folder whole (its audio, stems, versions,
  // pictures) off the request (lab/take_sizes.py, GET /catalog/sizes); the page sums a place's takes, a file of many names (a hard link) once, and
  // says how much is the place's alone: a take that stands in another workspace too, or a file it shares with a take elsewhere, would stay on the
  // disk without it, so it is counted in each place and said apart, never as if deleting this one gave it back. Asked when the pointer comes to the
  // column or ⓘ opens, never at a load; again while the lab says it counts. A lab without it (404): no line at all
  function sizeOf(b) { return window.HeresyStorage && window.HeresyStorage.size ? window.HeresyStorage.size(b) : Math.round((+b || 0) / 1e6) + " MB"; }
  function sizesSoon() {
    if (state.sizesGone || state.sizesAsking) return;
    if (!state.sizes || state.sizesRows !== state.rows || state.sizesTrash !== state.trash || Date.now() - (state.sizesAt || 0) > 60000) sizesAsk(0);
  }
  function sizesAsk(n) {
    var rows = state.rows, trash = state.trash;
    state.sizesAsking = true;
    clearTimeout(state.sizesT); clearTimeout(state.sizesLateT); state.sizesLateT = 0;
    var got = function (d, err) {
      state.sizesAsking = false; state.sizesAt = Date.now(); state.sizesRows = rows; state.sizesTrash = trash;
      if (err) state.sizesErr = err; else { state.sizes = d || {}; state.sizesErr = ""; }
      // HERESY 3357 (the verifier of 3341: a trash whose list could not be read, or one the lab's count still differed from, said «counting…» for good):
      // two answers running that say the lab is not counting, both asked with the lists now in hand, hold a count begun and ended between them (the lab
      // starts one at most every 2 s, this page asks again at most every 3 s); what still differs after them is no count to wait for (sizesSettled)
      if (!err && d && !d.counting) { state.sizesCalm = state.sizesCalmRows === rows && state.sizesCalmTrash === trash ? (state.sizesCalm || 0) + 1 : 1; state.sizesCalmRows = rows; state.sizesCalmTrash = trash; }
      if (!err && d && d.counting && n < 40) state.sizesT = setTimeout(function () { sizesAsk(n + 1); }, 1500);   // the count ends in a moment: asked again
      var pop = $("collStatsPop");
      if (pop && !pop.hidden) pop.innerHTML = statsHtml();
      sizesTipAgain();
    };
    return api("/catalog/sizes").then(function (d) { got(d); }, function (e) {
      if (e && e.status === 404) { state.sizesAsking = false; state.sizesGone = true; return; }
      got(null, String((e && e.message) || e || "?"));
    });
  }
  function sizesLate() {   // a take of the place the last count has not met (it landed since): asked again, at most every 3 s
    // HERESY 3357: kept for when the 3 s are up rather than dropped, so a tip or ⓘ left open fills itself in without the pointer moving
    if (!state.sizes || state.sizes.counting || state.sizesAsking || state.sizesLateT) return;
    state.sizesLateT = setTimeout(function () { state.sizesLateT = 0; state.sizesAt = 0; sizesSoon(); }, Math.max(0, 3000 - (Date.now() - (state.sizesAt || 0))));
  }
  function sizesSettled() { return state.sizesCalm >= 2 && state.sizesCalmRows === state.rows && state.sizesCalmTrash === state.trash; }   // HERESY 3357
  // the tip of the row the pointer rests on, said again when what it says changed (a count landed after it showed «counting…»): the page's own tip
  // shown anew at once, so it is placed for its new height; the note's tip beside it is left as it is
  function sizesTipAgain() {
    var hv = state.sizesHover, tp = Array.prototype.filter.call(document.querySelectorAll("body > .tip.is-on"), function (x) { return !x.classList.contains("ws-note-tip"); })[0];
    if (!hv || !hv.isConnected || !tp || typeof hv.tipMore !== "function") return;
    var mb = tp.querySelector(".tip-more"), ps = mb ? mb.querySelectorAll("p") : [];
    var shown = !mb ? "" : ps.length ? Array.prototype.map.call(ps, function (x) { return x.textContent; }).join("\n") : mb.textContent;
    if (shown === hv.tipMore()) return;
    hv.setAttribute("data-tip-delay", "0");
    document.body.dispatchEvent(new MouseEvent("mouseover", { bubbles: true }));
    hv.dispatchEvent(new MouseEvent("mouseover", { bubbles: true }));
    setTimeout(function () { hv.removeAttribute("data-tip-delay"); }, 60);
  }
  // a place's takes on disk: total, each file once; own, what only this place holds (home(w): a workspace of the place; none: all its own)
  function diskInfo(rows, home) {
    if (state.sizesErr) return { err: state.sizesErr };
    var z = state.sizes;
    if (!z) return { counting: true };
    var T = z.takes || {}, L = z.links || {}, total = 0, own = 0, missing = 0, sz = {}, nl = {}, all = {}, mine = {};
    rows.forEach(function (r) {
      var b = T[r.name];
      if (b == null) { missing++; return; }
      var only = !home || (r.workspaces || []).every(home);
      total += b;
      if (only) own += b;
      (L[r.name] || []).forEach(function (x) { sz[x[0]] = x[1]; nl[x[0]] = x[2]; all[x[0]] = (all[x[0]] || 0) + 1; if (only) mine[x[0]] = (mine[x[0]] || 0) + 1; });
    });
    if (missing && sizesSettled()) return { err: z.error || "takes missing from the lab's count: " + missing };   // HERESY 3357: no count to wait for, said
    if (missing) { sizesLate(); return z.error && !z.counting ? { err: z.error } : { counting: true }; }
    Object.keys(all).forEach(function (k) {
      total -= (all[k] - 1) * sz[k];                                          // one file of many names, once
      var m = mine[k] || 0;
      if (m) own -= m >= nl[k] ? (m - 1) * sz[k] : m * sz[k];                 // the place's own only when every name of it is in the place
    });
    return { total: total, own: own, home: !!home };
  }
  function diskShared(i) {
    if (!i.home || i.total <= i.own) return "";
    if (i.own <= 0) return tr("All of it is shared with other workspaces, counted in each");
    // HERESY 3357 (the verifier of 3341: «На диске: 10.3 ГБ», then «Только здесь: 10.3 ГБ; остальные 3 МБ общие…»): a part that rounds to the whole is not
    // named beside it, the small part alone is
    var all = sizeOf(i.total), own = sizeOf(i.own), other = sizeOf(i.total - i.own);
    if (own === all) return tr("Of it, " + other + " is shared with other workspaces, counted in each");
    if (other === all) return tr("Of it, only " + own + " is here alone; the rest is shared with other workspaces, counted in each");
    return tr("Only here: " + own + "; the other " + other + " is shared with other workspaces, counted in each");
  }
  function diskLines(i) {
    if (i.err) return [tr("On disk: not counted (" + i.err + ")")];
    if (i.counting) return [tr("On disk: counting…")];
    var sh = diskShared(i);
    return [tr("On disk: " + sizeOf(i.total))].concat(sh ? [sh] : []);
  }
  function wsHome(p) { return function (w) { return w === p || String(w).indexOf(p + SEP) === 0; }; }
  // HERESY 3357 (the verifier of 3341: Archived's tip said 10.3 GB, its ⓘ 15.8 GB; the tip counted the realm shown, ⓘ both realms): a place's takes by one
  // rule for its row's tip and its ⓘ, so both say one figure. A workspace (a section too) all it holds, a link of the other realm as well; a place of the
  // Studio's own the takes of the realm the switch shows, as its list and the column count them (2294), and so ⓘ's number of takes with them
  function inPlace(r, p) {
    if ((!p || p.charAt(0) === "_") && !inRealm(r)) return false;
    if (p === "__fav") return r.favorite;
    if (p === "__pinned") return !!pinnedAll()[r.name];
    if (p === "__none") return noWs(r);   // HERESY 2941
    if (p === "__hidden") return r.hidden;
    if (p === "__archived") return r.archived;   // HERESY 2049
    if (p && p.charAt(0) !== "_") return inTree(r, p);
    return !r.frozen && !r.archived;
  }
  function placeDisk(p) {
    return diskInfo(state.rows.filter(function (r) { return inPlace(r, p); }), p === "__archived" ? archivedWs : p && p.charAt(0) !== "_" ? wsHome(p) : null);
  }
  function trashDisk() {
    var z = state.sizes, t = z && z.trash;
    if (state.sizesErr) return [tr("On disk: not counted (" + state.sizesErr + ")")];
    if (!z) return [tr("On disk: counting…")];
    if (!t) return [tr("On disk: not counted (" + (z.error || "?") + ")")];
    // the trash changed since the count: asked again. HERESY 3357: its list not read (state.trashErr), nothing to hold the count against; the lab has
    // counted again since and still differs (sizesSettled), no count to wait for: both said as the lab counted them, never «counting…»
    if (!state.trashErr && t.takes !== (state.trash || []).length && !sizesSettled()) { sizesLate(); return [tr("On disk: counting…")]; }
    var all = sizeOf(t.bytes), fr = sizeOf(t.frees), rest = sizeOf(t.bytes - t.frees);
    return [tr("On disk: " + all)].concat(t.frees >= t.bytes ? [] : fr === all ? [tr("Of it, " + rest + " stays when it is emptied: files it shares with takes in the library")]
      : rest === all ? [tr("Emptying it frees only " + fr + "; the rest stays: files it shares with takes in the library")]   // HERESY 3357: as diskShared
      : [tr("Emptying it frees " + fr + "; the other " + rest + " stays: files it shares with takes in the library")]);
  }
  function sideTips() {
    Array.prototype.forEach.call($("collSide").querySelectorAll(".coll-place[data-place]"), function (b) {
      var p = b.getAttribute("data-place"), lines = null;
      if (p === "__trash") lines = trashDisk;
      else if (p === "__trash_art") lines = function () { return state.artBin && state.artBin.bytes != null ? [tr("On disk: " + sizeOf(+state.artBin.bytes || 0))] : []; };
      else if (p === "__archived" || (p && p.charAt(0) !== "_")) lines = function () { return diskLines(placeDisk(p)); };   // HERESY 3357: ⓘ's own rule
      if (lines) b.tipMore = function () { return state.sizesGone && p !== "__trash_art" ? "" : lines().join("\n"); };
    });
  }
  // HERESY 2046 (Viktor: «SVG иконкой `i`… оверлеем максимальную статистику по (под)пространству»): the place's numbers, its hidden too
  function statsHtml() {
    // HERESY 2078b (Viktor 05.11.2026, to the proposal «277 · ещё 1 в замороженном»: «Да, делай как предложил»): ⓘ counts the takes of the place its list shows,
    // by the list's own test (iceAt, 2058b): a favourite, a pinned or a hidden take that only a frozen workspace or the archive shows is out of the number and
    // said after it, frozen and archived apart (a take both frozen and archived: the archive's), so ⓘ's old total is the parts' sum; the plans, the time, the
    // marks and the rest count what the list shows
    var ofPlace = function (r) { return inPlace(r, state.place); };   // HERESY 3357: the row's tip's rule, a place of the Studio's own the realm shown (2294)
    var all = state.rows.filter(function (r) { return ofPlace(r) && iceAt(r, state.place); });
    var away = state.rows.filter(function (r) { return ofPlace(r) && !iceAt(r, state.place); }), awayArch = away.filter(function (r) { return r.archived; }).length;
    var aways = (away.length > awayArch ? " \u00b7 " + esc(tr("{0} more in a frozen workspace").replace("{0}", away.length - awayArch)) : "") +
      (awayArch ? " \u00b7 " + esc(tr("{0} more in the archive").replace("{0}", awayArch)) : "");
    // HERESY 2058 (Viktor 03.11.2026: «максимальную статистику… План (Full/Direct/Instrumental)»): hidden by hand and, while the Engine keeps them out of the
    // lists, disliked: both out of sight
    var n = all.length, hidHand = all.filter(function (r) { return r.hidden; }).length, sec = all.reduce(function (s, r) { return s + (+r.seconds || 0); }, 0);
    var hidDis = all.filter(function (r) { return !r.hidden && r.rating < 0 && !showDis(); }).length, hid = hidHand + hidDis;
    var cnt = function (f) { return all.filter(f).length; }, clock = state.hooks.clock;
    var hms = function (s) { s = Math.round(s); var h = Math.floor(s / 3600); return h ? h + ":" + ("0" + Math.floor(s % 3600 / 60)).slice(-2) + ":" + ("0" + s % 60).slice(-2) : clock(s); };
    // HERESY 2058: one plan a take: imported first (its cot «off» is no Direct), then an instrumental (the lab's flag), then by its cot
    var planOf = function (r) { return r.kind === "imported" ? "imported" : r.instrumental ? "instrumental" : ["full", "off", "melody"].indexOf(r.cot) >= 0 ? r.cot : ""; };
    var plans = [["full", "Full"], ["off", "Direct"], ["melody", "Melody only"], ["instrumental", "Instrumental"], ["imported", "Imported"], ["", "unknown"]]
      .map(function (p) { return [tr(p[1]), cnt(function (r) { return planOf(r) === p[0]; })]; }).filter(function (p) { return p[1]; });
    var kinds = [["generated", "made here"], ["imported", "imported"], ["regenerated", "regenerated"], ["rerendered", "re-rendered"]]
      .map(function (k) { return [tr(k[1]), cnt(function (r) { return r.kind === k[0]; })]; }).filter(function (k) { return k[1]; });
    // HERESY 2846: a kind the four above do not name (a reading's take, a derived file) is counted too, by the bar's old words
    var named = { generated: 1, imported: 1, regenerated: 1, rerendered: 1 }, other = {};
    all.forEach(function (r) { if (r.kind && !named[r.kind]) other[r.kind] = (other[r.kind] || 0) + 1; });
    Object.keys(other).sort(function (a, b) { return other[b] - other[a]; }).forEach(function (k) { kinds.push([tr(KINDS[k] || DERIVED[k] || k), other[k]]); });
    var marks = [["\ud83d\udc4d", cnt(function (r) { return r.rating > 0; })], ["\ud83d\udc4e", cnt(function (r) { return r.rating < 0; })], ["\u2b50", cnt(function (r) { return r.favorite; })],
      ["\ud83d\udd25", cnt(function (r) { return markOf(r.name, "fire"); })], ["\ud83d\udc8e", cnt(function (r) { return markOf(r.name, "gem"); })],
      ["\ud83d\udee1", cnt(function (r) { return r.protected; })], ["\u270e", cnt(function (r) { return !!(r.note || "").trim(); })]].filter(function (m) { return m[1]; });
    var re = {};
    all.forEach(function (r) { var k = reactOf(r.name); if (k) re[k] = (re[k] || 0) + 1; });
    var reacts = REACTS.filter(function (x) { return re[x[0]]; }).map(function (x) { return [x[1], re[x[0]]]; });
    var days = all.map(function (r) { return r.created || 0; }).filter(Boolean).sort();
    var day = function (t) { var d = new Date(t * 1000), z = function (x) { return (x < 10 ? "0" : "") + x; }; return d.getFullYear() + "-" + z(d.getMonth() + 1) + "-" + z(d.getDate()); };   // HERESY 2130: the day here, as artDay (toISOString said UTC: an evening take in Canada fell on the morrow)
    var row = function (k, v) { return v ? '<div class="cs-k">' + esc(tr(k)) + '</div><div class="cs-v">' + v + "</div>" : ""; };
    // HERESY 3341: the place's takes on disk (its list's and those only a frozen workspace or the archive shows), its own said apart
    // HERESY 3357: placeDisk, the very figure of the row's tip; the value one piece of text, so a line it wraps to never starts at its «·»
    var di = state.sizesGone ? null : placeDisk(state.place);
    var disk = !di ? "" : di.err ? esc(tr("not counted (" + di.err + ")")) : di.counting ? esc(tr("counting…")) : '<span><b class="mono">' + esc(sizeOf(di.total)) + "</b>" +
      (diskShared(di) ? " \u00b7 " + esc(diskShared(di)) : "") + "</span>";
    var libDisk = state.sizesGone || state.sizesErr || !state.sizes ? {} : diskInfo(state.rows, null);
    var list = function (xs) { return xs.map(function (x) { return '<span class="cs-i">' + esc(x[0]) + ' <b class="mono">' + x[1] + "</b></span>"; }).join(""); };
    return '<div class="cs-head">' + esc(placeName()) + "</div>" + '<div class="cs-grid">' +
      row("Takes", '<span><b class="mono">' + n + "</b>" + (hid ? " \u00b7 " + esc((hidDis ? tr("{0} shown, {1} hidden ({2} by hand, {3} disliked)") : tr("{0} shown, {1} hidden")).replace("{0}", n - hid).replace("{1}", hid)
        .replace("{2}", hidHand).replace("{3}", hidDis)) : "") + aways +   // HERESY 2078b: the rest, after the number
        (state.shownN != null && state.shownN !== n - hid ? " \u00b7 <span>" + esc(n + " take" + (n === 1 ? "" : "s") + " (" + state.shownN + " shown)") + "</span>" : "") + "</span>") +   // 2846: the search's and the filters' count; 3357: one piece of text, as «On disk»
      row("Plan", list(plans)) +
      row("Time", n ? esc(tr("{0} in all · {1} on average").replace("{0}", hms(sec)).replace("{1}", clock(sec / n))) : "") +
      row("On disk", disk) +   // HERESY 3341: what the place's takes take on disk, all of them (hidden, frozen or archived ones too), its own said apart
      row("Marks", list(marks)) + row("Reactions", list(reacts)) + row("Made", list(kinds)) +
      row("Days", days.length ? esc(day(days[0]) + (day(days[0]) !== day(days[days.length - 1]) ? " \u2192 " + day(days[days.length - 1]) : "")) : "") +
      row("Library", "<span>" + esc(libDisk.total != null ? tr(state.rows.length + " in the library, " + sizeOf(libDisk.total) + " on disk") : state.rows.length + " in the library") + "</span>") + "</div>";   // HERESY 2846: the bar's last number, here; 3341: the library's room on disk
  }
  function placeName() {
    var own = { "": "All Workspaces", __fav: "Favourites", __pinned: "Pinned", __none: "Not in a workspace", __hidden: "Hidden", __archived: "Archived" };
    return state.place in own ? tr(own[state.place]) : state.place;
  }
  function statsOpen(on) {
    var pop = $("collStatsPop"), b = $("collStats");
    if (!pop) return;
    if (on === undefined) on = pop.hidden;
    if (on) { sizesSoon(); pop.innerHTML = statsHtml(); }   // HERESY 3341: the sizes asked as it opens, laid in when they come
    pop.hidden = !on;
    b.setAttribute("aria-expanded", String(on));
  }
  function placeRows() {   // the takes of the place open (HERESY 1169 · 1241: the head's counts and the filter window's)
    return state.rows.filter(function (r) {
      if (state.place === "__fav") return r.favorite && !r.hidden;
      if (state.place === "__pinned") return !!pinnedAll()[r.name] && !r.hidden;
      if (state.place === "__none") return noWs(r) && !r.hidden;   // HERESY 2941
      if (state.place === "__hidden") return r.hidden;
      if (state.place) return !r.hidden && inTree(r, state.place);     // HERESY 1161: with its sections
      return !r.hidden;
    }).filter(iceHere);                            // HERESY 1166: frozen takes count only in their own workspace
  }
  function paintFilterBtn() {
    var b = $("collFilterBtn"), n = $("collFilterN"), on = filterOn(), lg = String(state.logic || "and").toUpperCase();
    if (!b) return;
    b.classList.toggle("is-on", on.length > 0);
    n.hidden = !on.length;
    n.textContent = on.length ? on.length + " · " + lg : "";
    b.setAttribute("aria-label", on.length ? "Filter: " + on.length + " on, joined " + lg : "Filter");
  }
  function countWith(values, logic) {
    var kinds = state.kinds, derived = state.derived, lg = state.logic;
    state.kinds = {}; state.derived = {}; state.logic = logic;
    values.forEach(function (v) { (HAS[v] ? state.derived : state.kinds)[v] = 1; });
    var n = shown().length;
    state.kinds = kinds; state.derived = derived; state.logic = lg;
    return n;
  }
  function openFilter() {
    var inPlace = placeRows();
    var groups = FILTERS.concat(window.HeresyBroadcaster ? window.HeresyBroadcaster.filters() : []).map(function (g) {   // HERESY 3519: on the air, and one a channel
      return { label: g.label, items: g.items.filter(function (it) { return it[0] !== "__notrain" || notrainOffered(); }).map(function (it) {   // HERESY 3119b
        return { value: it[0], label: it[1], icon: ico(it[2]), note: String(inPlace.filter(filterTest(it[0])).length), checked: !!(state.kinds[it[0]] || state.derived[it[0]]) };
      }) };
    });
    return window.HeresyDialog.pick("Filter the takes\n\nTick what to look for. A take is shown when it has all of the ticked (AND), any of them (OR) or none of them (NOR); the numbers count the takes of this place.", groups, {
      logic: state.logic || "and", ok: "Show", count: countWith,
      logics: [{ value: "and", label: "All of them", tip: "A take shows when it has every ticked thing" }, { value: "or", label: "Any of them", tip: "A take shows when it has at least one ticked thing" },
               { value: "nor", label: "None of them", tip: "A take shows when it has none of the ticked things" }]
    }).then(function (r) {
      if (!r) return;
      state.kinds = {}; state.derived = {};
      r.values.forEach(function (v) { (HAS[v] ? state.derived : state.kinds)[v] = 1; });
      state.logic = r.logic || "and";
      if (state.logic === "and") { try { localStorage.removeItem(LOGIC_KEY); } catch (e) { /* private */ } } else store(LOGIC_KEY, state.logic);   // AND, the default, leaves no key
      paint();
    });
  }
  // HERESY 2023: one line when the whole path fits the heading's room, measured as drawn; watched as the room changes
  function fitHead() {
    var w = $("collWhere"), h2 = w && w.parentNode;
    if (!h2) return;
    var sub = w.querySelector(".coll-sub"), base = w.firstElementChild;
    if (sub) sub.style.marginLeft = "";
    h2.classList.toggle("is-one", !!sub);
    if (sub && h2.clientWidth && h2.scrollWidth > h2.clientWidth + 1) h2.classList.remove("is-one");
    // HERESY 2025 (Viktor: «сдвинь поддиректорию прямо под саму основу»): under the workspace's first letter, as drawn
    if (sub && base && base !== sub && !h2.classList.contains("is-one")) {
      var cs = getComputedStyle(h2), at = base.getBoundingClientRect().left - h2.getBoundingClientRect().left - parseFloat(cs.paddingLeft) - parseFloat(cs.borderLeftWidth);
      sub.style.marginLeft = Math.max(0, Math.round(at)) + "px";
    }
  }
  var headFit = 0;
  if (window.ResizeObserver && $("collWhere") && $("collWhere").parentNode) {
    new ResizeObserver(function () { cancelAnimationFrame(headFit); headFit = requestAnimationFrame(fitHead); }).observe($("collWhere").parentNode.parentNode);
  }
  // HERESY 2792 (Viktor 18.11.2026: «урезать так же, как и имена пространств в узкой колонке и по наведению мыши это перечисление со статистикой
  // разворачивать вниз, не трогая высоты этой полосы»): the numbers' line knows whether it is cut; only a cut line unfolds and takes the keyboard's
  // focus; a tap opens it on a touch screen, a tap elsewhere or Esc closes it. Measured only while closed (an open one is never cut)
  (function () {
    var box = $("collNoteBox"), note = $("collNote");
    if (!box || !note) return;
    var isOpen = function () { return box.classList.contains("is-open") || box.matches(":hover, :focus-visible"); };
    var fit = function () {
      if (isOpen()) return;
      var cut = note.scrollWidth > note.clientWidth + 1;
      box.classList.toggle("is-cut", cut);
      if (cut) box.tabIndex = 0; else box.removeAttribute("tabindex");
    };
    var later = 0, refit = function () { cancelAnimationFrame(later); later = requestAnimationFrame(fit); };
    if (window.MutationObserver) new MutationObserver(refit).observe(note, { childList: true, subtree: true, characterData: true });
    if (window.ResizeObserver) new ResizeObserver(refit).observe(box);
    box.addEventListener("mouseleave", refit);
    box.addEventListener("focusout", refit);
    box.addEventListener("pointerup", function (e) { if (e.pointerType !== "mouse" && box.classList.contains("is-cut")) box.classList.toggle("is-open"); });
    box.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && isOpen()) { e.stopPropagation(); box.classList.remove("is-open"); box.blur(); }
    });
    document.addEventListener("pointerdown", function (e) {
      if (box.classList.contains("is-open") && !box.contains(e.target)) { box.classList.remove("is-open"); refit(); }
    }, true);
    refit();
  })();
  function paintHead(rows) {
    paintRealm();                                    // HERESY 2294: the switch, shown where the realms are on
    if (idQuery(state.q)) {                          // HERESY 2058: a search by ID is the whole library's, and the heading says so
      $("collWhere").innerHTML = " \u203a <span>Search by ID: the whole library</span>";
      if ($("collWhere").parentNode) $("collWhere").parentNode.removeAttribute("data-tip");
      fitHead();
      $("collNote").innerHTML = "<span>" + esc(tr("Found by ID: {0}, wherever they live").replace("{0}", rows.length)) + "</span> \u00b7 <span>" + esc(state.rows.length + " in the library") + "</span>";
      paintFilterBtn();
      return paintBulk(rows);
    }
    // HERESY 1098 (Viktor, 02.10.2026): the heading says which collection is open, then what it holds
    // HERESY 3391 (the verifier of the archive tidy, 10.12.2026): Archived among them, as placeName() has it; it read «Librarian › __archived»
    var placeName = { "": "All Workspaces", __fav: "Favourites", __pinned: "Pinned", __none: "Not in a workspace", __hidden: "Hidden", __archived: "Archived" }[state.place];
    // HERESY 1165: the Studio's places translate; a workspace's name is kept as typed (its studio-made sections translate)
    // HERESY 2004 (Viktor: «Поддиректорию… второй строкой меньшим кеглем прямо под названием её корневого пространства»): the workspace on the
    // heading's line, its sections under it in a smaller type; the whole path the heading's tip
    var wp = placeName ? [] : wsParts(state.place), wsp = function (p, i) {
      var k = wp.slice(0, i + 1).join(SEP), own = (state.wsEmoji || {})[k];   // HERESY 2919: each level's own emoji before its name
      return "<span" + (i && STUDIO_SECTIONS[p] ? "" : ' translate="no"') + ">" + (own ? '<span class="coll-where-em">' + esc(own) + "</span> " : "") + esc(p) + "</span>";
    };
    // HERESY 2023 (Viktor 02.11.2026: «Текст пошёл на вторую строку. Ты убрал ячейки здесь»): the path on the heading's line, its parts as before
    // 2004, while it fits; under it only when that line would be cut
    $("collWhere").innerHTML = " \u203a " + (placeName ? "<span>" + esc(placeName) + "</span>" : wsp(wp[0], 0) +
      (wp.length > 1 ? '<span class="coll-sub"><span class="coll-subsep">' + SEP + "</span>" + wp.slice(1).map(function (p, i) { return wsp(p, i + 1); }).join(SEP) + "</span>" : ""));
    var h2 = $("collWhere").parentNode;
    if (h2) { if (wp.length > 1) h2.setAttribute("data-tip", wp.join(SEP)); else h2.removeAttribute("data-tip"); }
    fitHead();
    var inPlace = placeRows();
    var secs = inPlace.reduce(function (s, r) { return s + (r.seconds || 0); }, 0), hm = function (t) { var h = Math.floor(t / 3600), m = Math.round(t % 3600 / 60); return h ? h + " h " + m + " min" : m + " min"; };
    var count = function (f) { return inPlace.filter(f).length; }, kinds = {};
    inPlace.forEach(function (r) { kinds[r.kind] = (kinds[r.kind] || 0) + 1; });
    var parts = [inPlace.length + " take" + (inPlace.length === 1 ? "" : "s") + (rows.length !== inPlace.length ? " (" + rows.length + " shown)" : ""), hm(secs)];
    var kindsSaid = Object.keys(kinds).sort(function (a, b) { return kinds[b] - kinds[a]; }).map(function (k) { return kinds[k] + " " + (KINDS[k] || k); });
    var liked = count(function (r) { return r.rating > 0; }), disliked = count(function (r) { return r.rating < 0; }), fav = count(function (r) { return r.favorite; }), notes = count(function (r) { return r.note; });
    if (liked) parts.push(liked + " liked"); if (disliked) parts.push(disliked + " disliked"); if (fav) parts.push(fav + " \u2605"); if (notes) parts.push(notes + " with a note");
    var prot = count(function (r) { return r.protected; }); if (prot) parts.push(prot + " protected");   // HERESY 1368
    parts.push(kindsSaid);
    parts.push(state.rows.length + " in the library");
    paintFilterBtn();   // HERESY 1169 · 1241
    // HERESY 1166: every piece its own text, so each translates (the kinds of take as a list of their own)
    // HERESY 2846 (Viktor 18.11.2026: «статистика несколькими строками вообще не нужна. У Библиотекаря есть иконка, и в ней уже подсчитывается
    // пространство. Перенеси в этого свидетеля недостающее»): no numbers on the bar; ⓘ holds them all, with what only this line said (how many the
    // search and the filters show, the library's total, every kind of take)
    state.shownN = rows.length;
    $("collNote").innerHTML = "";
    paintBulk(rows);
  }

  // HERESY 1103: the pinned takes of the place in hand, small, in their own tone; four at most
  function pinsHere() {
    return ((state.pins || {})[state.place] || []).map(rowOf).filter(Boolean);
  }
  function paintPins() {
    var el = $("collPins"), list = pinsHere(), now = state.hooks.playing ? state.hooks.playing() : {};
    el.innerHTML = list.length ? list.map(function (r) {
      var on = now.name === r.name && now.playing;
      return '<div class="coll-pin" data-name="' + esc(r.name) + '"><button type="button" class="coll-play' + (on ? " is-playing" : "") + '" data-play="' + esc(r.name) + '" aria-label="' + (on ? "Pause" : "Play") + '">' + ico(on ? "pause" : "play") + "</button>" +
        '<div class="coll-pin-body"><span class="coll-title-text" data-open="' + esc(r.name) + '">' + esc(r.title) + '</span><span class="coll-meta"><span>' + esc(state.hooks.ago(r.created, r.name)) + "</span>" +
        (r.seconds ? " \u00b7 <span>" + state.hooks.clock(r.seconds) + "</span>" : "") + "</span></div>" +
        '<button type="button" class="coll-unpin" data-unpin="' + esc(r.name) + '" aria-label="Unpin" data-tip="Unpin">\u00d7</button></div>';
    }).join("") : '<p class="row-hint coll-pins-hint">' + (state.place === "__pinned" ? "Every take pinned in any workspace is below; each workspace shows its own four in this strip."
      : "Pin up to four takes of this place here: right-click a take \u2192 Pin here.") + '</p>';
  }
  function markFavorite(name, on) {              // HERESY 1105: a favourite set elsewhere, shown here without asking the lab
    hold(name, "favorite", on);                  // HERESY 1802: and kept over a list the lab read before it
    var r = rowOf(name);
    if (r && r.favorite !== on) { r.favorite = on; paint(); }
  }
  function pinnedAll() {                         // HERESY 1105: every take pinned anywhere
    var all = {};
    Object.keys(state.pins || {}).forEach(function (k) { (state.pins[k] || []).forEach(function (n) { all[n] = 1; }); });
    return all;
  }
  // HERESY 1166 (Viktor: «И в меню нет Unpin»): the Pinned view is no workspace, so its menu had no Unpin; there a take
  // comes out of every strip it stands in
  function pinPlaces(name) {
    return Object.keys(state.pins || {}).filter(function (k) { return (state.pins[k] || []).indexOf(name) >= 0; });
  }
  function unpinAll(name) {
    return pinPlaces(name).reduce(function (p, k) {
      return p.then(function (ok) { return ok && act({ op: "pin", place: k, on: false, names: [name] }, null, true); });
    }, Promise.resolve(true)).then(function (ok) { if (ok) toast("Unpinned"); return ok; });
  }
  function pin(name, on) {
    // HERESY 1105: seen at once, then said by the lab (a far lab answers a second later); a refusal puts it back
    var key = state.place, before = ((state.pins || {})[key] || []).slice();
    if (!on) {
      state.pins = state.pins || {};
      state.pins[key] = before.filter(function (n) { return n !== name; });
      paint();
    }
    return act({ op: "pin", place: key, on: !!on, names: [name] }, on ? "Pinned here" : "Unpinned").then(function (ok) {
      if (!ok) { state.pins[key] = before; paint(); }
      return ok;
    });
  }
  // HERESY 1167 (Viktor: «в Takes на мышечное меню… `Pin in it's (sub)workspace` добавить, если лимит по пинам не
  // достигнут»): the strip a take is pinned into from a room's column: the workspace in hand when the take is in it, else
  // its section under the one in hand, else its first own; never a frozen one, never «Sourced for Regeneration»
  var PINS_MAX = 4;   // the lab's PINS_MAX, Viktor's number
  function pinTarget(name) {
    var r = rowOf(name);
    if (!r) return null;
    var cur = current(), own = (r.workspaces || []).filter(function (w) { return !frozenWs(w) && workable(w) === w; });
    // HERESY 2941: in its own realm first, by that realm's workspace in hand: a song linked into the Narrator's workspace in hand was pinned there
    // from the Musician's column; a take that stands only as a link is pinned where it is linked, as before
    if (realmsOn()) {
      var home = own.filter(function (w) { return wsRealm(w) === rowRealm(r); });
      if (home.length) { own = home; cur = currentIn(rowRealm(r)); }
    }
    var place = own.indexOf(cur) >= 0 ? cur : own.filter(function (w) { return cur && w.indexOf(cur + SEP) === 0; })[0] || own[0];
    if (!place) return null;
    var have = (state.pins || {})[place] || [];
    return { place: place, pinned: have.indexOf(name) >= 0, count: have.length, max: PINS_MAX };
  }
  function pinIn(name, place, on) {
    var before = ((state.pins || {})[place] || []).slice();
    return act({ op: "pin", place: place, on: !!on, names: [name] }, (on ? "Pinned in \u201c" : "Unpinned from \u201c") + place + "\u201d").then(function (ok) {
      if (!ok) { state.pins = state.pins || {}; state.pins[place] = before; paint(); }
      return ok;
    });
  }
  function paintBulk(rows) {
    var n = Object.keys(state.sel).length;
    $("collBulk").hidden = !n;
    $("collPins").hidden = !!n;
    $("collSlot").classList.toggle("is-bulk", n > 0);   // HERESY 2218: the bar of the checked half the slot's height
    $("collSlot").classList.toggle("is-sticky", n > 0 || pinsHere().length > 0);   // HERESY 2046: held under the head while it has pins or the checked
    // HERESY 2058 (Viktor 03.11.2026: «Только если нет пинов и нет селекции — не показываем»): no pin and nothing checked: no strip at all
    $("collSlot").hidden = !n && !pinsHere().length;
    if (!n) paintPins();
    $("collSelCount").textContent = n + " selected" + (n && !state.place ? " \u00b7 across ALL workspaces" : "");   // HERESY 1473
    $("collSelCount").classList.toggle("is-all", !!n && !state.place);
    // HERESY 3327: the checked another search (or a filter) keeps out of sight said beside the count, in words of their own (the page translates each text apart)
    var unseenSel = n ? selUnseen(rows) : [], bySearch = !!unseenSel.length && /\S/.test(state.q || "") && !selUnseen(shown("")).length;   // an empty search would show every one
    var hb0 = $("collSelHid");
    if (hb0) {
      hb0.hidden = !unseenSel.length;
      hb0.textContent = !unseenSel.length ? "" : unseenSel.length + (bySearch ? " hidden by the search" : " hidden by the search or filters");
    }
    $("collWsMove").innerHTML = '<option value="">Move to workspace…</option>' + state.ws.filter(function (w) { return w !== state.place; }).map(function (w) { return '<option translate="no">' + esc(w) + "</option>"; }).join("") +
      '<option value="__new">+ a new one…</option>';
    $("collWsPick").innerHTML = '<option value="">Add to workspace…</option>' + state.ws.map(function (w) { return '<option translate="no">' + esc(w) + "</option>"; }).join("") +
      '<option value="__new">+ a new one…</option>';
    var hid = state.place === "__hidden", hb = $("collHide");                 // HERESY 1169: an icon, its words in its tip
    hb.innerHTML = window.HeresyIcons ? window.HeresyIcons.ui(hid ? "eye" : "eye-off") : (hid ? "Show again" : "Hide");
    hb.setAttribute("aria-label", hid ? "Show again" : "Hide");
    hb.dataset.tip = hid ? "Show again: back in the lists" : "Out of the lists, not deleted: Hidden on the left shows them again";
    $("collWsOut").hidden = !state.place || state.place.charAt(0) === "_";
    // HERESY 1415: two to four; 1621: to six; 2043 (Viktor: «обещали до 12 треков»): to twelve, and over twelve it says why (a disabled button shows no tip)
    var cb = $("collCompare"), over = n > 24;   // HERESY 2627: 24
    var one = !!(window.ruachCmpOne && window.ruachCmpOne());   // HERESY 3313: one take too, with Engine → Defaults' experimental switch
    cb.disabled = n < (one ? 1 : 2);
    cb.classList.toggle("is-over", over);
    cb.setAttribute("aria-disabled", String(over));
    if (window.HeresyBroadcaster) window.HeresyBroadcaster.bulk(names());   // HERESY 3519
    if (window.HeresyVirtualDJ) window.HeresyVirtualDJ.bar(names());   // HERESY 3483: two checked, deck A and deck B
    cb.dataset.tip = over ? tr("24 at most to compare: uncheck {0}").replace("{0}", n - 24) : one && n === 1 ? "Open this one in the compare window: its full spectrum as it plays and its harmonics" : "Compare the checked ones, 2 to 24, in one player from the same second";
  }

  // HERESY 1843 (TODO 2.0.x from RC3's report of 08.10.2026: «Проверка лирики пачкой на отмеченных дублях из меню Библиотекаря»): sung to the end,
  // the checked takes one after another (1842's check: the take's timing, Whisper on its lyrics; one timed already answers at once), a list that
  // fills as they come, each one not sung to its end with its Regenerate from. Closing it stops the queue; a timing running finishes in the lab
  function sungMany(list) {
    var h = state.hooks, takes = list.map(function (n) { return h.findTake(n); }).filter(function (t) { return t && !t.session; }), stop = false, got = [];
    if (!takes.length) return;
    var back = document.createElement("div");
    back.className = "ds-back";
    back.innerHTML = '<div class="ds-box sung-many" role="dialog" aria-modal="true"><div class="ds-head"><div><div class="sheet-title">' + esc(tr("Sung to the end?")) + "</div>" +
      '<div class="coll-meta sm-meta">' + esc(tr("Whisper listens to each in turn, on the processor: a minute or two a take")) + "</div></div>" +
      '<span class="spacer"></span><button type="button" class="btn ghost small" data-sm="close">' + esc(tr("Close")) + "</button></div>" +
      '<div class="sm-list">' + takes.map(function (t, i) {
        return '<div class="sm-row" data-smi="' + i + '"><span class="sm-name" translate="no">' + esc(h.title ? h.title(t) : (t.title || t.name)) + '</span><span class="sm-say">' + esc(tr("waits its turn")) + "</span></div>";
      }).join("") + "</div></div>";
    document.body.appendChild(back);
    function close() { stop = true; back.remove(); paint(); }   // HERESY 1846: the cards say what was found
    RuachEsc.on(back, close);
    back.addEventListener("mousedown", function (e) { if (e.target === back) close(); });
    function clk(t) { var m = Math.floor(t / 60), s = t - m * 60; return m + ":" + (s < 10 ? "0" : "") + s.toFixed(1); }
    function cell(i) { return back.querySelector('[data-smi="' + i + '"] .sm-say'); }
    function show(i, sg) {
      var c = cell(i), t = takes[i];
      got[i] = sg.done;
      sungMark(t.name, sg.done);                    // HERESY 1846 · 1854
      c.className = "sm-say" + (sg.done === true ? " is-good" : "");
      if (sg.done === true) c.textContent = "✓ " + tr("Every line heard; the last ends at {0}").replace("{0}", clk(sg.last || 0));
      else if (sg.done === false) c.innerHTML = '<span class="is-bad">✗ ' + esc(tr("Lines not heard at the end: {0}, after {1}").replace("{0}", sg.count).replace("{1}", clk(sg.suggest))) + "</span>" +
        ' <button type="button" class="btn ghost small" data-sm="regen" data-name="' + esc(t.name) + '" data-at="' + esc(String(sg.suggest)) + '">' + esc(tr("Regenerate from {0}").replace("{0}", clk(sg.suggest))) + "</button>";
      else c.textContent = tr("The timing heard too little of this take to say");
    }
    function ask(name, run) {
      return fetch("/lab/sung?name=" + encodeURIComponent(name) + (run ? "&run=1" : "") + window.HeresyJobs.by(run)).then(function (r) { return r.json().then(function (b) { if (!r.ok && r.status !== 202) throw new Error(b.error || r.status); return b; }); });
    }
    function one(i) {
      if (stop) return;
      if (i >= takes.length) {
        var yes = got.filter(function (x) { return x === true; }).length, no = got.filter(function (x) { return x === false; }).length;
        back.querySelector(".sm-meta").textContent = tr("Done: {0} sung to the end, {1} not, {2} could not say").replace("{0}", yes).replace("{1}", no).replace("{2}", takes.length - yes - no);
        return;
      }
      cell(i).textContent = tr("Whisper listens…");
      (function poll(run, n) {
        ask(takes[i].name, run).then(function (sg) {
          if (stop) return;
          if (sg.timed === false && n < 400) return setTimeout(function () { poll(false, n + 1); }, 2500);
          show(i, sg); one(i + 1);
        }).catch(function (e) { if (stop) return; var c = cell(i); c.textContent = e.message; c.className = "sm-say is-bad"; one(i + 1); });
      })(true, 0);
    }
    back.querySelector(".ds-box").addEventListener("click", function (e) {
      var b = e.target.closest("[data-sm]");
      if (!b) return;
      if (b.dataset.sm === "close") return close();
      if (b.dataset.sm === "regen") { var at = +b.dataset.at, n = b.dataset.name; close(); h.openTake(n, "create"); if (window.ruachRegenFrom) window.ruachRegenFrom(at, n); }
    });
    one(0);
  }

  // HERESY 2130 (the audit of 06.11.2026: «Корзина не говорит, когда автоочистка удалит каждый дубль»): with a term set (Engine → Defaults, or the trash's own
  // choice), each row says when the hourly empty takes it for good, amber in its last two days
  function trashLeft(it) {
    if (!state.trashDays || !it.trashed) return "";
    var left = +it.trashed + state.trashDays * 86400 - Date.now() / 1000;
    var text = left <= 0 ? "deleted for good within the hour" : left < 2 * 86400 ? "deleted for good in " + Math.max(1, Math.ceil(left / 3600)) + " h"
      : "deleted for good in " + Math.ceil(left / 86400) + " days";
    return ' · <span class="' + (left < 2 * 86400 ? "coll-soon" : "") + '">' + esc(text) + "</span>";
  }
  function paintTrash() {
    var clock = state.hooks.clock;
    $("collTrashDays").value = String(state.trashDays === 28 ? 30 : state.trashDays || 0);   // HERESY 1996: 28 as it was set reads as 30 now
    if ($("defTrashDays")) $("defTrashDays").value = $("collTrashDays").value;
    $("collWhere").innerHTML = " \u203a <span>Trash</span>";   // HERESY 1165: the word its own text
    $("collNote").innerHTML = state.trashErr ? "<span>" + esc("The trash could not be read: " + state.trashErr) + "</span>"   // HERESY 2130: the list below is the one read before
      : "<span>" + state.trash.length + " in the trash</span> · <span>" + (state.trash.reduce(function (s, i) { return s + i.bytes; }, 0) / 1e9).toFixed(2) + " GB</span>";   // HERESY 1166
    $("collGrid").className = "coll-grid list";
    var shownT = tshown();                                 // HERESY 3273: the chip's takes, in the heads' order
    triagePaint();
    var nsel = Object.keys(state.tsel).length;             // HERESY 1058: the button says what it will do
    $("collEmpty").textContent = nsel ? "Delete " + nsel + " for good" : state.tws ? "Delete the " + shownT.length + " shown for good" : "Wipe out the trash";
    $("collEmpty").disabled = !shownT.length;
    $("collRestore").disabled = !nsel;
    $("collGrid").innerHTML = shownT.length ? shownT.map(function (it) {
      var key = it.day + "/" + it.name, sel = !!state.tsel[key];
      // HERESY 3273: its time, length and size each in a cell under its head (the day alone, the head says «In the trash since»)
      return '<article class="coll-card coll-trow' + (sel ? " is-sel" : "") + '"><label class="coll-check"><input type="checkbox" data-tsel="' + esc(key) + '"' + (sel ? " checked" : "") + " /></label>" +
        '<div class="coll-body"><div class="coll-title" translate="no">' + esc(it.title) + '</div><div class="coll-meta coll-tmeta"><span class="tm-since"><span translate="no">' + esc(it.day) + "</span>" + trashLeft(it) + "</span>" +
        '<span class="tm-len">' + (it.seconds ? "<span>" + clock(it.seconds) + "</span>" : "") + '</span><span class="tm-size"><span>' + (it.bytes / 1e6).toFixed(0) + " MB</span></span></div>" + trashMarks(it) + "</div></article>";
    }).join("") : '<p class="row-hint coll-empty">' + (state.trashErr ? esc("The trash could not be read: " + state.trashErr) : "The trash is empty.") + "</p>";   // HERESY 2130
  }
  // HERESY 3107 (Viktor 28.11.2026: «добавь в список дублей мусорки информационно статусы кнопок лайков/дизлайков и заметок, чтобы можно было
  // быстренько глянуть, что и как, прежде чем что удалять»): a take's marks as the lab keeps them while it is in the trash (GET /trash, 2866), only
  // the ones it has, in the Library's own icons and colours: 👍 or 👎, 🔥, 💎, ⭐, its reaction's face, and its note on one line, whole in its tip.
  // Read only: nothing here is a button; a lab older than this sends no marks and the row is as before
  function trashMarks(it) {
    var mk = function (k, icon, tip) { return '<span class="coll-tmark coll-tmark-' + k + '" role="img" aria-label="' + esc(tr(tip)) + '" data-tip="' + esc(tr(tip)) + '">' + ico(icon) + "</span>"; };
    var re = it.react ? reactRow(it.react) : null, note = String(it.note || "").trim();
    var h = trashWsBadges(it) + (it.rating > 0 ? mk("like", "like", "Liked") : "") + (it.rating < 0 ? mk("dislike", "dislike", "Disliked") : "") + (it.fire ? mk("fire", "flame", "On fire") : "") +
      (it.gem ? mk("gem", "gem", "A gem") : "") + (it.favorite ? mk("star", "star", "Favourite") : "") +
      (re ? '<span class="coll-tmark coll-tmark-react" role="img" aria-label="' + esc(tr(re[2])) + '" data-tip="' + esc(tr(re[2])) + '">' + re[1] + "</span>" : "") +
      (note ? '<span class="coll-tnote" translate="no" data-tip-own="1" data-tip="' + esc(note) + '">' + ico("note") + "<span>" + esc(note.replace(/\s+/g, " ")) + "</span></span>" : "");
    return h ? '<div class="coll-tmarks">' + h + "</div>" : "";
  }

  // HERESY 3273 (the plan's Librarian item «Вид списка колонками; разбор пространств для корзины», 02.11.2026; Viktor that night: «вид списка: колонки,
  // длинные имена на вторую строку», which 2041 made): the List's and the trash's columns get their heads, each over its column as the first row lays it
  // out (one head a column of cards past 2880 px), and a head sorts: its first click as the column reads best (A to Z, the newest, the longest, the
  // biggest), the next click the other way, the sort's own menu the same choice. The trash is sorted out by the workspaces its takes stood in when they
  // went (GET /trash says them since 3273, the ones a restore puts them back in): a chip each and «Not in a workspace», with their counts; a chip
  // shows only its takes, Select all ticks the shown, and with none ticked the red button deletes the shown, not the whole trash (asked first, as ever)
  var TSORT_KEY = "yue2.trashSort";
  var COLS = {
    lib: [{ at: ".coll-title", label: "Title", first: "title", then: "titlez", dir: "ascending" },
          { at: ".coll-body > .coll-meta", label: "Date", first: "new", then: "old", dir: "descending" },
          { at: ".coll-body > .coll-meta", label: "Length", first: "long", then: "short", dir: "descending" }],
    trash: [{ at: ".coll-title", label: "Title", first: "title", then: "titlez", dir: "ascending" },
            { at: ".tm-since", label: "In the trash since", first: "since", then: "sinceold", dir: "descending" },
            { at: ".tm-len", label: "Length", first: "long", then: "short", dir: "descending" },
            { at: ".tm-size", label: "Size", first: "big", then: "small", dir: "descending" }]
  };
  var COL_TIP = "A click sorts by it; a second click, the other way";
  function colWhich() {                                // the columns of what the grid shows now, or none
    var g = $("collGrid");
    if (!g || !g.classList.contains("list")) return null;
    if (state.place === "__trash") return "trash";
    return inTrash() || state.place === "__playlist" ? null : "lib";
  }
  function colSortNow(which) { return which === "trash" ? recall(TSORT_KEY) || "" : recall(SORT_KEY) || "new"; }
  var colRaf = 0;
  function colHeadSoon() { if (!colRaf) colRaf = requestAnimationFrame(function () { colRaf = 0; colHead(); }); }
  function colHead() {
    var g = $("collGrid"), h = $("collColHead");
    if (!g) return;
    if (!h) {
      h = document.createElement("div");
      h.id = "collColHead"; h.className = "coll-colhead"; h.setAttribute("role", "row"); h.hidden = true;
      g.insertAdjacentElement("beforebegin", h);
      h.addEventListener("click", function (e) {
        var b = e.target.closest("[data-colsort]");
        if (!b) return;
        var which = colWhich(), c = which && COLS[which][+b.dataset.colsort];
        if (!c) return;
        var v = colSortNow(which) === c.first ? c.then : c.first;
        if (which === "trash") { store(TSORT_KEY, v); paint(); return; }
        $("collSort").value = v; $("collSort").dispatchEvent(new Event("change"));   // the sort's own way: kept, painted
      });
      if (window.ResizeObserver) new ResizeObserver(colHeadSoon).observe(g);
    }
    var which = colWhich();
    if (which !== "lib") ["--coll-acts-w", "--coll-art-w", "--coll-blind-w"].forEach(function (k) { g.style.removeProperty(k); });   // the trash's rows and the tiles as they were
    var cards = which ? Array.prototype.filter.call(g.children, function (c) { return c.classList.contains("coll-card") && c.querySelector(".coll-body .coll-meta"); }) : [];
    if (!cards.length) { h.hidden = true; h.innerHTML = ""; return; }
    if (which === "lib") colEven(g);
    h.hidden = false;
    var top0 = cards[0].getBoundingClientRect().top, hr = h.getBoundingClientRect(), now = colSortNow(which);
    var row = cards.filter(function (c) { return Math.abs(c.getBoundingClientRect().top - top0) < 2; });
    var cell = function (cols, left, right) {
      return '<span class="coll-colcell" style="left:' + Math.round(left - hr.left) + "px;max-width:" + Math.max(40, Math.round(right - left)) + 'px">' + cols.map(function (c) {
        var i = COLS[which].indexOf(c), on = now === c.first ? c.dir : now === c.then ? (c.dir === "ascending" ? "descending" : "ascending") : "";
        return '<button type="button" class="coll-colsort" data-colsort="' + i + '" role="columnheader" aria-sort="' + (on || "none") + '" data-tip="' + esc(COL_TIP) + '"><span>' + esc(c.label) + "</span>" +
          (on ? '<i aria-hidden="true">' + (on === "ascending" ? "▲" : "▼") + "</i>" : "") + "</button>";
      }).join("") + "</span>";
    };
    h.innerHTML = row.map(function (card) {                // a head over each cell of the row; heads over one cell side by side (the List's Date and Length)
      var cr = card.getBoundingClientRect(), groups = [];
      COLS[which].forEach(function (c) { var last = groups[groups.length - 1]; if (last && last.at === c.at) last.cols.push(c); else groups.push({ at: c.at, cols: [c] }); });
      var lefts = groups.map(function (gr) { var el = card.querySelector(gr.at); return el ? el.getBoundingClientRect().left : null; });
      return groups.map(function (gr, i) {
        if (lefts[i] == null) return "";
        var right = cr.right - 8;
        for (var j = i + 1; j < lefts.length; j++) if (lefts[j] != null) { right = lefts[j] - 8; break; }
        return cell(gr.cols, lefts[i], right);
      }).join("");
    }).join("");
  }
  // every row's columns where the others' are: a row's acts (a family tree, a workspace's button), its picture and a blind take's mark took their width
  // out of its columns (2041's grid), so the length stood 83 px off from row to row; each now as wide as the widest, a row without one keeps its place
  function colEven(g) {
    var cs = Array.prototype.filter.call(g.children, function (c) { return c.classList.contains("coll-card"); }), w = { acts: 0, art: 0, blind: 0 };
    g.style.setProperty("--coll-acts-w", "0px");
    cs.forEach(function (c) {
      var a = c.querySelector(":scope > .coll-acts"), p = c.querySelector(":scope > .coll-art"), b = c.querySelector(":scope > .coll-blindmark");
      if (a) w.acts = Math.max(w.acts, a.offsetWidth);
      if (p) w.art = Math.max(w.art, p.offsetWidth);
      if (b) w.blind = Math.max(w.blind, b.offsetWidth);
    });
    g.style.setProperty("--coll-acts-w", w.acts + "px");
    g.style.setProperty("--coll-art-w", w.art ? w.art + 8 + "px" : "0px");     // and the card's gap
    g.style.setProperty("--coll-blind-w", w.blind ? w.blind + 8 + "px" : "0px");
  }
  // the trash's takes as shown: those of the chip chosen, in the order its heads chose (none: as the lab lists them)
  function tshown() {
    var w = state.tws || "";
    if (w && !triageCounts()[w]) w = state.tws = "";   // its takes gone (given back, deleted): the whole trash again
    var rows = state.trash.filter(function (it) {
      var ws = it.workspaces || [];
      return !w || (w === "__none" ? !ws.length : ws.indexOf(w) >= 0);
    });
    var s = recall(TSORT_KEY) || "", back = { titlez: "title", sinceold: "since", short: "long", small: "big" };
    var cmp = { title: function (a, b) { return fold(a.title).localeCompare(fold(b.title)); },
                since: function (a, b) { return (b.trashed || 0) - (a.trashed || 0); },
                long: function (a, b) { return (b.seconds || 0) - (a.seconds || 0); },
                big: function (a, b) { return (b.bytes || 0) - (a.bytes || 0); } };
    if (cmp[s]) rows.sort(cmp[s]);
    else if (back[s]) rows.sort(function (a, b) { return -cmp[back[s]](a, b); });
    return rows;
  }
  function triageCounts() {                            // a workspace's takes in the trash; "__none": stood in none; null: a lab that does not say
    if (!state.trash.some(function (it) { return Array.isArray(it.workspaces); })) return {};
    var n = {};
    state.trash.forEach(function (it) {
      var ws = it.workspaces || [];
      if (!ws.length) n.__none = (n.__none || 0) + 1;
      ws.forEach(function (w) { n[w] = (n[w] || 0) + 1; });
    });
    return n;
  }
  function triagePaint() {
    var g = $("collGrid"), t = $("collTriage");
    if (!t) {
      t = document.createElement("div");
      t.id = "collTriage"; t.className = "coll-triage"; t.hidden = true;
      ($("collColHead") || g).insertAdjacentElement("beforebegin", t);   // over the heads, which stand right over the rows
      t.addEventListener("click", function (e) {
        var b = e.target.closest("[data-tws]");
        if (!b) return;
        state.tws = b.dataset.tws; state.tsel = {};   // a tick out of sight is never acted on
        paint();
      });
    }
    var n = triageCounts(), keys = Object.keys(n).filter(function (k) { return k !== "__none"; });
    if (state.place !== "__trash" || !state.trash.length || (!keys.length && !n.__none)) { t.hidden = true; t.innerHTML = ""; return; }
    keys.sort(function (a, b) { return n[b] - n[a] || fold(wsShow(a)).localeCompare(fold(wsShow(b))); });
    var w = state.tws || "", chip = function (k, label, own) {
      return '<button type="button" class="coll-tws' + (w === k ? " is-on" : "") + '" data-tws="' + esc(k) + '" aria-pressed="' + (w === k) + '"' + (own ? ' translate="no"' : "") + ">" +
        (own ? esc(label) : "<span>" + esc(label) + "</span>") + ' <b translate="no">' + (k ? n[k] : state.trash.length) + "</b></button>";
    };
    t.hidden = false;
    t.innerHTML = '<span class="coll-triage-cap">Where they stood:</span>' + chip("", "All") + keys.map(function (k) { return chip(k, wsShow(k), true); }).join("") +
      (n.__none ? chip("__none", "Not in a workspace") : "");
  }
  function trashWsBadges(it) {
    return (it.workspaces || []).map(function (w) { return '<span class="coll-badge w coll-tws-badge" translate="no" data-tip-own="1" data-tip="' + esc(wsShow(w)) + '">' + esc(wsShow(w)) + "</span>"; }).join("");
  }

  function loadTrash() {
    return api("/trash").then(function (d) { state.trash = d.items || []; state.trashErr = ""; state.trashRead = true; state.tsel = {}; paint(); },
      function (e) { state.trashErr = (e && e.message) || String(e); state.trashRead = false; paint(); });   // HERESY 2130: said, never «The trash is empty.»
  }

  // HERESY 1337 (Viktor 10.10.2026: «картинки у нас куда удаляются с обложек треков и остального? Может отдельный Trash сделать в колонке
  // воркспейсов? `Trash (Art)`. Вижу Trash у Артиста, но пока что очистки и удаления нет.»): the art put away, one list of three kinds:
  // the Artist's runs in the trash, the pictures put aside, the covers taken off the takes (by a redraw, by Remove, by a new cover);
  // ticked, given back or deleted for good (asked first); a frozen workspace's covers stay as they are
  function inTrash() { return state.place === "__trash" || state.place === "__trash_art"; }
  function artItems() {
    var b = state.artBin || {};
    return (b.runs || []).map(function (r) { return { kind: "run", id: r.id, r: r, bytes: +r.bytes || 0 }; })
      .concat((b.pictures || []).map(function (p) { return { kind: "picture", id: p.id, file: p.file, p: p, bytes: +p.bytes || 0 }; }))
      .concat((b.covers || []).map(function (c) { return { kind: "cover", take: c.take, stamp: c.stamp, c: c, frozen: !!c.frozen, bytes: +c.bytes || 0 }; }))
      .concat((b.loras || []).map(function (l) { return { kind: "lora", stamp: l.stamp, l: l, bytes: +l.bytes || 0 }; }));   // HERESY 1353: the LoRA library's adapters
  }
  function artKey(it) { return it.kind === "run" ? "run:" + it.id : it.kind === "picture" ? "pic:" + it.id + "|" + it.file : it.kind === "lora" ? "lora:" + it.stamp : "cover:" + it.take + "|" + it.stamp; }
  function artCount() { return state.artBin ? artItems().length : 0; }
  function artDay(t) {
    var d = new Date((+t || 0) * 1000), z = function (n) { return (n < 10 ? "0" : "") + n; };
    return +t ? d.getFullYear() + "-" + z(d.getMonth() + 1) + "-" + z(d.getDate()) + " " + z(d.getHours()) + ":" + z(d.getMinutes()) : "";
  }
  function stampDay(s) { return String(s).replace(/^(\d{4})(\d\d)(\d\d)-(\d\d)(\d\d).*$/, "$1-$2-$3 $4:$5"); }
  function loadArtBin(quiet) {
    return api("/artist/bin").then(function (d) { state.artBin = d; state.artBinErr = ""; state.asel = {}; if (quiet) paintSide(); else paint(); })
      .catch(function (e) { state.artBin = null; state.artBinErr = e.message || String(e); if (quiet) paintSide(); else paint(); });
  }
  function paintArtBin() {
    var list = artItems(), b = state.artBin, nsel = Object.keys(state.asel).length;
    $("collWhere").innerHTML = " \u203a <span>Trash (Art)</span>";
    $("collNote").innerHTML = b ? "<span>" + list.length + " in the art's trash</span> · <span>" + ((+b.bytes || 0) / 1e9).toFixed(2) + " GB</span>" : "";
    $("collGrid").className = "coll-grid artbin";      // HERESY 1406: tiles (the takes' trash stays a list)
    $("collEmpty").textContent = nsel ? "Delete " + nsel + " for good" : "Wipe out the art's trash";
    $("collEmpty").disabled = !list.some(function (it) { return !it.frozen; });
    $("collRestore").disabled = !nsel;
    if (!b) {
      $("collGrid").innerHTML = '<p class="row-hint coll-empty">' + esc(state.artBinErr ? "The art's trash could not be read: " + state.artBinErr : "Reading the art's trash…") + "</p>";
      return;
    }
    $("collGrid").innerHTML = list.length ? list.map(function (it) {
      var key = artKey(it), sel = !!state.asel[key], src = "", title = "", meta = [], mine = "";
      if (it.kind === "run") {
        var kept = (it.r.pictures || []).filter(function (p) { return p.kept; }), first = kept[0];
        if (first) src = "/lab/artist/file?id=" + encodeURIComponent(it.id) + "&file=" + encodeURIComponent(first.thumb || first.file) + "&trash=1";
        title = it.r.prompt || it.id;
        meta = ["The Artist's run", kept.length + (kept.length === 1 ? " picture" : " pictures"), "in the trash since " + artDay(it.r.trashed_at)];
      } else if (it.kind === "picture") {
        src = "/lab/artist/file?id=" + encodeURIComponent(it.id) + "&file=" + encodeURIComponent(it.p.thumb || it.p.file);
        title = it.p.prompt || it.file;
        meta = ["A picture put aside", it.p.shape + " · seed " + it.p.seed, artDay(it.p.created)];
      } else if (it.kind === "lora") {                   // HERESY 1353
        title = it.l.title || it.l.name;
        meta = ["An adapter of the LoRA library", String(it.l.id).split("/")[0], "in the trash since " + artDay(it.l.at)];
      } else {
        src = "/lab/artist/bin-file?take=" + encodeURIComponent(it.take) + "&stamp=" + encodeURIComponent(it.stamp);
        title = it.c.title || it.take;
        meta = ["A cover taken off its take", "taken off " + stampDay(it.stamp)];
        if (it.c.prompt) mine = it.c.prompt;
      }
      meta.push((it.bytes / 1e6).toFixed(1) + " MB");
      return '<article class="coll-card coll-binart' + (sel ? " is-sel" : "") + (it.frozen ? " is-frozen" : "") + '" data-akind="' + it.kind + '">' +
        '<label class="coll-check"><input type="checkbox" data-asel="' + esc(key) + '"' + (sel ? " checked" : "") + (it.frozen ? ' disabled data-grey="Frozen: its takes are heard, never changed"' : "") + " /></label>" +
        (src ? '<img class="coll-art-pic" alt="" loading="lazy" draggable="false" src="' + esc(src) + '" />' : '<span class="coll-art-pic"></span>') +
        '<div class="coll-body"><div class="coll-title" translate="no">' + esc(title) + '</div><div class="coll-meta">' + meta.map(function (m) { return "<span>" + esc(m) + "</span>"; }).join(" · ") +
        (mine ? ' · <span translate="no">' + esc(mine) + "</span>" : "") + "</div></div></article>";
    }).join("") : '<p class="row-hint coll-empty">The art\'s trash is empty.</p>';
  }
  function artBinAct(op) {
    var list = artItems(), picked = list.filter(function (it) { return state.asel[artKey(it)]; }), all = op === "delete" && !picked.length;
    if (op === "restore" && !picked.length) return toast("Tick what to give back", true);
    var go = all ? list.filter(function (it) { return !it.frozen; }) : picked;
    if (!go.length) return;
    var many = function (k, one, more) { var n = go.filter(function (it) { return it.kind === k; }).length; return n ? tr(n === 1 ? "1 " + one : n + " " + more) : ""; };   // HERESY 1339
    var what = [many("run", "run", "runs"), many("picture", "picture", "pictures"), many("cover", "cover", "covers"), many("lora", "adapter", "adapters")].filter(Boolean).join(", ");
    var mb = go.reduce(function (s, it) { return s + it.bytes; }, 0) / 1e6, body = { op: all ? "empty" : op };
    if (!all) body.items = go.map(function (it) { return it.kind === "run" ? { kind: "run", id: it.id } : it.kind === "picture" ? { kind: "picture", id: it.id, file: it.file } : it.kind === "lora" ? { kind: "lora", stamp: it.stamp } : { kind: "cover", take: it.take, stamp: it.stamp }; });
    var run = function () {
      return api("/artist/bin", body).then(function (d) {
        var n = (d.done || []).length, kept = d.kept || [];
        toast((op === "restore" ? n + " given back" : n + " deleted for good") + (kept.length ? "; " + kept.length + " stayed: " + kept[0].why : ""), !!kept.length && !n);
        state.asel = {};
        if (state.hooks && state.hooks.refreshArts) state.hooks.refreshArts();          // a cover given back shows on its take
        if (window.HeresyArtist && window.HeresyArtist.reload) window.HeresyArtist.reload();   // the Artist room's runs and pictures
        if (window.HeresyArtist && window.HeresyArtist.loras) window.HeresyArtist.loras.reload();   // HERESY 1353: an adapter given back
        return loadArtBin();
      }).catch(function (e) { toast(e.message, true); });
    };
    if (op === "restore") return run();
    return ask((all ? "Wipe out the art's trash: " : "Delete for good: ") + what + " (" + mb.toFixed(1) + " MB).\n\nThis cannot be undone." +
      (all && list.some(function (it) { return it.frozen; }) ? "\n\nThe covers of a frozen workspace's takes stay." : ""), { ok: all ? "Wipe out" : "Delete for good", danger: true })
      .then(function (ok) { if (ok) return run(); });
  }

  function names() { return Object.keys(state.sel); }

  // HERESY 1101: a card checked or unchecked by a click on it (Shift: the whole range from the last one)
  // HERESY 3134 (Viktor 01.12.2026: after a search inside a workspace the field kept its focus, and the keys meant for the checked takes were typed into it):
  // a take checked (its box, a click on a card with Shift or Ctrl, Select all, the rubber band) lets go of the search field, so the bar's keys and the
  // Librarian's own (Ctrl+A, Esc, Delete, C H L D F P E) work at once; a click into the field types there again
  function freeSearch() { var s = $("collSearch"); if (s && document.activeElement === s) s.blur(); }
  function toggleCard(name, range) {
    freeSearch();                                    // HERESY 3134
    var rows = shown(), i = rows.findIndex(function (r) { return r.name === name; }), on = !state.sel[name], from = anchorIn(rows);
    if (i < 0 || rows[i].frozen) return;           // HERESY 1166: a frozen take is not checked
    if (range && from >= 0) {
      var a = Math.min(from, i), b = Math.max(from, i);
      for (var k = a; k <= b; k++) if (on && !rows[k].frozen) state.sel[rows[k].name] = 1; else delete state.sel[rows[k].name];
    } else if (on) state.sel[name] = 1; else delete state.sel[name];
    state.last = name;
    paint();
  }
  // HERESY 3327 (Viktor 08.12.2026: «Когда я 144 ввёл в поиске, затем выбрал треки, затем в поиске 138, и снова выбрал и эти теки, первое выделение снялось,
  // а должно оставаться активным»): the checked are kept whatever the search shows. Shift's range starts from the take last clicked, by its name (it was
  // its place in the list of the search before, so under another search a Shift+click ran from whatever take now stood there); a take out of sight is
  // no start, and the click checks its one take. -1 when there is none in rows
  function anchorIn(rows) { return state.last == null ? -1 : rows.findIndex(function (r) { return r.name === state.last; }); }
  // the checked the view does not show (another search, a filter): the bar acts on them too, its count says how many, a question says it again
  function selUnseen(rows) {
    var seen = {};
    (rows || shown()).forEach(function (r) { seen[r.name] = 1; });
    return names().filter(function (n) { return !seen[n]; });
  }

  // HERESY 1101: the rubber band. A drag that starts on the grid's empty space draws it and checks what it
  // touches (instead of what was checked; with Ctrl, in addition); Ctrl+drag starts it on a card too. Near the
  // top or bottom edge the page scrolls on, and the band keeps its corner in the content, not on the screen.
  var band = { on: false, ate: false, x0: 0, y0: 0, base: null, el: null, scroller: null, raf: 0, mx: 0, my: 0 };
  function scrollerOf(el) {
    for (var e = el.parentElement; e && e !== document.body; e = e.parentElement) {
      var o = getComputedStyle(e).overflowY;
      if ((o === "auto" || o === "scroll") && e.scrollHeight > e.clientHeight) return e;
    }
    return document.scrollingElement || document.documentElement;
  }
  function bandStart(e) {
    if (e.button !== 0 || inTrash() || state.place === "__playlist") return;   // HERESY 1731: its cards drag themselves
    var onCard = e.target.closest(".coll-card[data-name]");
    if (onCard && !e.ctrlKey) return;
    if (e.target.closest("button, input, a, select, textarea, .coll-title-edit") && !e.ctrlKey) return;
    band.scroller = scrollerOf($("collGrid"));
    band.x0 = e.clientX; band.y0 = e.clientY + band.scroller.scrollTop; band.mx = e.clientX; band.my = e.clientY;
    // HERESY 3327: without Ctrl the band takes the place of what is checked among the takes in sight; those another search checked stay checked
    band.base = {};
    (e.ctrlKey ? names() : selUnseen()).forEach(function (n) { band.base[n] = 1; });
    band.toggle = !!e.ctrlKey;                        // HERESY 1108: Ctrl toggles what the band crosses
    band.on = "armed";
    e.preventDefault();                               // no text selection while dragging
    document.addEventListener("mousemove", bandMove);
    document.addEventListener("mouseup", bandEnd, { once: true });
  }
  function bandMove(e) {
    band.mx = e.clientX; band.my = e.clientY;
    if (band.on === "armed") {
      if (Math.abs(e.clientX - band.x0) + Math.abs(e.clientY + band.scroller.scrollTop - band.y0) < 6) return;
      band.on = true; hidePeek();
      band.el = document.createElement("div"); band.el.className = "coll-band"; document.body.appendChild(band.el);
      band.raf = requestAnimationFrame(bandTick);
    }
  }
  function bandTick() {
    if (band.on !== true) return;
    var sc = band.scroller, top = sc === document.scrollingElement ? 0 : sc.getBoundingClientRect().top;
    var bottom = sc === document.scrollingElement ? innerHeight : sc.getBoundingClientRect().bottom;
    if (band.my < top + 32) sc.scrollTop -= 14; else if (band.my > bottom - 32) sc.scrollTop += 14;
    var y0 = band.y0 - sc.scrollTop, x1 = band.mx, y1 = band.my;
    var L = Math.min(band.x0, x1), T = Math.min(y0, y1), R = Math.max(band.x0, x1), B = Math.max(y0, y1);
    band.el.style.cssText = "left:" + L + "px;top:" + T + "px;width:" + (R - L) + "px;height:" + (B - T) + "px";
    var picked = Object.assign({}, band.base);
    Array.prototype.forEach.call(document.querySelectorAll("#collGrid .coll-card[data-name]"), function (c) {
      var r = c.getBoundingClientRect(), hit = r.right > L && r.left < R && r.bottom > T && r.top < B;
      if (hit) { if (band.toggle && band.base[c.dataset.name]) delete picked[c.dataset.name]; else picked[c.dataset.name] = 1; }
      c.classList.toggle("is-sel", !!picked[c.dataset.name]);
      var box = c.querySelector("[data-sel]"); if (box) box.checked = !!picked[c.dataset.name];
    });
    band.picked = picked;
    band.raf = requestAnimationFrame(bandTick);
  }
  function bandEnd() {
    document.removeEventListener("mousemove", bandMove);
    cancelAnimationFrame(band.raf);
    if (band.on === true) {
      freeSearch();                                  // HERESY 3134
      state.sel = band.picked || band.base; band.ate = true;
      setTimeout(function () { band.ate = false; }, 0);   // only the click this mouseup makes
      if (band.el) band.el.remove();
      paint();
    }
    band.on = false; band.el = null; band.picked = null;
  }

  // HERESY 1101: a move into one workspace, for the menu on a card (the selection when the card is in it)
  function moveTo(w, list, fromHere, emoji) {         // emoji (HERESY 2941): a workspace the move makes, its emoji chosen beside its name
    var from = fromHere && state.place && state.place.charAt(0) !== "_" ? state.place : "", n = list.length;
    var go = function () {
      // HERESY 2130 (the audit of 06.11.2026): out of the place open and its sections (tree), as its view shows them: a section's take moved from its
      // parent's view stayed where it was, and the toast said «out of» the parent
      return act(Object.assign({ op: "ws-move", workspace: w, from: from, tree: !!from, names: list }, emoji ? { emoji: emoji } : {}), n + " moved to “" + w + "”" + (from ? " (out of “" + from + "”)" : " (out of every other workspace)"))
        .then(function (ok) { if (ok) { list.forEach(function (k) { delete state.sel[k]; }); paint(); } return ok; });
    };
    // HERESY 2941: a move across the realms is a link offered instead (the lab would refuse it): a drop, the bar's chooser or a name typed
    if (crossMove(w, list, from)) return linkInstead(w, list);
    // HERESY 1474: from the take's menu as from the bar (1473): several takes, or one that lives in more than one workspace, asked first
    if (n < 2 && !(fromHere && reach(list).unseen) && (from || reach(list, false, null, true).wss.length < 2)) return go();   // HERESY 3327: one out of sight is asked
    return guarded(tl(n > 1 ? "Move " + n + " takes to \u201c" + w + "\u201d?" : "Move 1 take to \u201c" + w + "\u201d?") + "\n\n" +
                   (from ? tl("They leave \u201c" + from + "\u201d.") : tl("They leave every other workspace of their realm they are in (a locked one keeps its own; their links in the other realm stay).")),
                   tl("Move them"), list, !!from).then(function (yes) { return yes ? go() : false; });
  }

  // HERESY 2941: the takes linked into the other realm's workspace (Add to workspace) when a move there was asked, after a question that says why
  function linkInstead(w, list) {
    var R = takesRealm(list);
    var why = R === "creator" ? tr("A move never takes a take out of its realm: these are the Musician's, and \u201c{0}\u201d is the Narrator's.")
            : R === "reader" ? tr("A move never takes a take out of its realm: these are the Narrator's, and \u201c{0}\u201d is the Musician's.")
            : tr("A move never takes a take out of its realm: these belong to both realms.");
    return window.HeresyDialog.confirm(why.replace("{0}", w) + "\n\n" + tr("Link them into \u201c{0}\u201d instead? They stay where they are as well.").replace("{0}", w),
      { ok: tr("Link them") }).then(function (yes) {
      if (!yes) return false;
      return act({ op: "ws-add", workspace: w, names: list }, tr("Linked into \u201c{0}\u201d: {1}").replace("{0}", w).replace("{1}", list.length));
    });
  }
  // the workspace in hand (the header): the list shows it, new takes land in it
  function paintCurrent() {
    var btn = $("wsCurrent");
    if (!btn) return;
    var cur = current(), name = btn.querySelector(".ws-btn-name");
    name.textContent = cur ? wsShow(cur) : "Choose a workspace";   // HERESY 2919: with each level's own emoji
    name.setAttribute("translate", cur ? "no" : "yes");                    // a name is the user's; the call is the page's
    btn.classList.toggle("is-set", !!cur);
    btn.classList.toggle("is-none", !cur && state.loaded);
    btn.classList.toggle("is-closed", !!cur && closedWs(cur));   // HERESY 1434: in hand to look at, not to take new takes
    btn.closest(".ws-current").classList.toggle("is-set", !!cur);
  }
  // HERESY 1167 (Viktor: «кликаешь на него... и вуаля. И предупреждение, что все новые семплы идут в него»): every workspace
  // and its sections in the Studio's own dialog, one click picks; a new workspace, or a section of the one in hand, made from
  // there. The frozen and the «Sourced for Regeneration» sections are not offered: nothing new lands in them. why: the
  // question, when a run asks first.
  function chooseCurrent(why) {
    var cur = current();
    // HERESY 2956: the column's tree (its order, its filters, Archived) with its emoji column; what takes no new take is there, muted, saying why
    var items = wsChoiceTree({ current: cur, why: wsClosedWhy });
    var more = [{ label: "+ New workspace\u2026", value: "__new" }];
    // HERESY 2956: «+ New section of …» in each workspace's petal (one that takes new takes and has room for a level more)
    var petalMore = function (it) {
      var w = it.value;
      return typeof w === "string" && !it.muted && wsParts(w).length < DEPTH ? [{ label: "+ New section of \u201c" + wsLeaf(w) + "\u201d\u2026", value: "__section:" + w }] : [];
    };
    var text = (why || "The workspace in hand") + "\n\nEvery new take lands in it, and the Takes column shows it.";
    return window.HeresyDialog.choose(text, items, { more: more, cancel: why ? "Send nothing" : "Cancel", filter: "Filter the workspaces", petals: true, petalMore: petalMore }).then(function (v) {
      if (v === "__new" || String(v || "").indexOf("__section:") === 0) {
        var parent = v === "__new" ? "" : String(v).slice("__section:".length);
        return askWs(parent ? "A new section of \u201c" + parent + "\u201d\n\nIt is in hand at once: new takes land in it."
                            : "A new workspace\n\nIt is in hand at once: new takes land in it.", "", "", { ok: "Make it", placeholder: "its name", section: !!parent }).then(function (v) {   // HERESY 2919
          var name = String((v && v.name) || "").trim();   // HERESY 2462: a / is refused in the dialog, never taken out quietly
          if (!name) return why ? chooseCurrent(why) : "";
          var w = parent ? parent + SEP + name : name;
          return act(Object.assign({ op: "ws-create", workspace: w }, v.emoji ? { emoji: v.emoji } : {}), (parent ? "Section" : "Workspace") + " \u201c" + name + "\u201d made and in hand: new takes land in it").then(function (ok) {
            if (!ok) return why ? chooseCurrent(why) : "";
            setCurrent(w, true);
            return w;
          });
        });
      }
      if (v) setCurrent(v);
      return v || "";
    });
  }
  function setCurrent(w, quiet) {
    store(WS_KEY, w || "");
    if (w) store(WS_KEY + "." + wsRealm(w), w);   // HERESY 2294: the realm's own in hand
    if (!quiet && w) toast("Workspace \u201c" + w + "\u201d in hand: the list shows it, new takes land in it");
    state.place = w || ""; state.sel = {};
    paint(); paintCurrent();
    if (state.hooks.libraryChanged) state.hooks.libraryChanged();
  }
  // HERESY 2135 (the audit of 06.11.2026): ws, the workspace the run was sent into (an F5 between: the one in hand may be another), while it still
  // takes takes; else the one in hand. A refusal (the lab busy or rising, a window read-only) was swallowed, and the next read of the catalog took
  // the take out of the Takes column unseen: said with its reason and «File them again», the names held and sent again with the next landing
  // there and by themselves a few times (10 s, 30 s, 90 s)
  var UNFILED = {}, unfiledTimer = 0, unfiledTries = 0;
  // HERESY 2159 (the audit's review of 2135): a read-only window (2081: the lease held by another) never files. Reloaded during a run, it took the
  // run's end for its own and said «Not filed into…», then tried three times more (10, 30, 90 s), each refused; now it asks the lab nothing, holds
  // nothing, and says one plain line, or nothing when the lab's own refusal was said already (heresy-link.js) or nothing would have been filed
  function readOnlyHere() { var L = window.ruachLease; return !!(L && L.mayWrite && !L.mayWrite()); }
  function unfiledOff(cur) { delete UNFILED[cur]; if (!Object.keys(UNFILED).length) { clearTimeout(unfiledTimer); unfiledTries = 0; } }
  function landed(takeNames, ws, again) {
    if (!takeNames || !takeNames.length) return Promise.resolve(false);
    if (readOnlyHere()) {
      var meant = ws || workable(recall(WS_KEY) || "");
      if (meant) unfiledOff(meant);
      if (meant && again !== "timer") toast("This window is read-only and files nothing: the new takes are in the library, not filed into \u201c" + meant + "\u201d from here");
      return Promise.resolve(false);
    }
    var fail = function (cur, list, why) {
      // HERESY 2135 (the review): with the ones held from an earlier refusal (the Librarian down twice in a row dropped the first run's names)
      var held = UNFILED[cur] = list.concat((UNFILED[cur] || []).filter(function (n) { return list.indexOf(n) < 0; }));
      if (!again || again === "button") {
        // HERESY 2155: one take is «1 new take is», as English says it (the catalogs: the singular its own key, the plural their plural forms)
        state.hooks.toast("Not filed into \u201c" + cur + "\u201d (" + why + "): " + (held.length === 1 ? "1 new take is" : held.length + " new takes are") +
          " in the library, in no workspace yet", "bad", { label: "File them again", fn: function () { refile("button"); } });
      }
      if (unfiledTries < 3) {
        clearTimeout(unfiledTimer);
        unfiledTimer = setTimeout(function () { refile("timer"); }, [10000, 30000, 90000][unfiledTries++]);
      }
      return false;
    };
    return (state.loaded ? Promise.resolve() : load()).then(function () {
      if (!state.loaded) {                               // the Librarian does not answer (404: none in this Studio, nothing to file into)
        var meant = ws || workable(recall(WS_KEY) || "");
        // HERESY 2166: none in this Studio is no failure to toast, but it is said once a page in the debug journal (it was said nowhere)
        if (state.loadStatus === 404 && !state.absentNoted && window.HeresyDebug && window.HeresyDebug.note) {
          state.absentNoted = true;
          window.HeresyDebug.note({ k: "librarian", to: "absent", why: "404: no Librarian in this Studio, so the finished runs are filed into no workspace" });
        }
        return state.loadStatus === 404 || !meant ? false : fail(meant, takeNames.slice(), "the Librarian does not answer");
      }
      var cur = ws && state.ws.indexOf(ws) >= 0 && !closedWs(ws) ? ws : landable();   // HERESY 1434: never into a 💎 set or a frozen workspace
      // HERESY 2135 (the review): the run's workspace closed or gone meanwhile and none in hand that takes takes: said and held (File them again
      // files them into the one in hand once there is one), not dropped unseen; a landing that names none (the import's) as before
      if (!cur) return ws ? fail(ws, takeNames.slice(), "it takes no new takes now, nor does the workspace in hand") : false;
      var list = takeNames.concat(UNFILED[cur] || []).filter(function (n, i, a) { return a.indexOf(n) === i; });
      delete UNFILED[cur];
      var asked = rateSeq;
      return api("/collection", { op: "ws-add", workspace: cur, names: list }).then(function (d) {
        state.rows = d.takes ? fresh(d.takes, asked) : state.rows;
        if (state.hooks.libraryChanged) state.hooks.libraryChanged();
        if (again) toast("Filed into \u201c" + cur + "\u201d after all: " + list.length);
        if (!Object.keys(UNFILED).length) { clearTimeout(unfiledTimer); unfiledTries = 0; }
        return true;
      }, function (e) {
        // HERESY 2159: refused by the lease (this window turned read-only while the run ran, or as it ended): heresy-link.js said it once; held for no retry
        if ((e && e.lease) || readOnlyHere()) { unfiledOff(cur); return false; }
        return fail(cur, list, (e && e.message) || String(e));
      });
    });
  }
  function refile(how) {
    Object.keys(UNFILED).forEach(function (w) { var names = UNFILED[w]; delete UNFILED[w]; landed(names, w, how); });
  }
  window.ruachUnfiled = function (clear) {                // for the checks; clear: a check's own refusal held no longer, its retry off
    if (clear) { UNFILED = {}; clearTimeout(unfiledTimer); unfiledTries = 0; }
    return JSON.parse(JSON.stringify(UNFILED));
  };
  function inCurrent(name) {
    var cur = current();
    if (!cur) return true;
    var r = rowOf(name);                                                             // HERESY 2011 (P1)
    if (!r) return true;                                                             // HERESY 1434: just made, landing in the one in hand
    return inTree(r, cur);                                                           // HERESY 1161: with its sections
  }
  // ---- HERESY 1135: undo, as a file manager has it. The last move, pin, hide, adding or taking out, marking or
  // trashing in the Librarian goes back: the pill's Undo, or Ctrl+Z, for ten seconds after.
  var undoState = { fn: null, timer: 0 };
  function undoable(text, fn) {
    var el = $("collUndo");
    if (!el) {
      el = document.createElement("div"); el.id = "collUndo"; el.className = "coll-undo"; el.hidden = true; el.setAttribute("role", "status");
      el.innerHTML = '<span class="coll-undo-text"></span><button type="button" class="btn ghost small">Undo <kbd>Ctrl+Z</kbd></button>';
      document.body.appendChild(el);
      el.querySelector("button").addEventListener("click", undoLast);
    }
    undoState.fn = fn;
    el.querySelector(".coll-undo-text").textContent = text;
    el.hidden = false;
    clearTimeout(undoState.timer);
    undoState.timer = setTimeout(function () { el.hidden = true; undoState.fn = null; }, 10000);
  }
  function undoLast() {
    var fn = undoState.fn, el = $("collUndo");
    if (!fn) return;
    undoState.fn = null;
    if (el) el.hidden = true;
    Promise.resolve(fn()).then(function (ok) { if (ok !== false) toast("Undone"); }, function (e) { toast("Not undone: " + (e && e.message || e), true); });
  }
  // HERESY 3572 (the audit of 28.12.2026, A-15, A-16, A-76): an undo gives back what was, never the opposite act: the opposite of Hide showed what had been
  // hidden before it, a take put back into its workspace came without its pin. A write asked with «undo» is answered with a token of what the lab had kept
  // before it ("" when it changed nothing), and that token gives it back; a lab older than this gives none, and nothing is offered it could not keep
  var UNDOES = { "ws-add": 1, "ws-remove": 1, "ws-move": 1, hide: 1, show: 1, pin: 1, protect: 1 };
  function undoToken(token) {
    return function () {
      var asked = rateSeq;
      return api("/collection", { op: "undo", token: token }).then(function (d) {
        took(d, asked);
        state.rows.forEach(function (r) {                  // what this page remembers of a like, a 🔥 and a 💎 set here follows
          if (rated[r.name]) rated[r.name].v = r.rating || 0;
          var h = held[r.name]; if (h) ["fire", "gem"].forEach(function (k) { if (h[k]) h[k].v = !!r[k]; });
        });
        repainted();
        return true;
      });
    };
  }
  // a trash move given back: d is the lab's own answer, which says where each take lies (the second of a name in one day is n~2); names alone (a lab older
  // than 3572) are looked for in today's folder of the trash
  function untrash(d) {
    var lie = d && d.lie, moved = Array.isArray(d) ? d : (d && d.moved) || [];
    return function () {
      return (lie && lie.length ? Promise.resolve(lie) : api("/trash").then(function (t) {
        var latest = {};
        (t.items || []).forEach(function (it) { if (moved.indexOf(it.name) >= 0 && (!latest[it.name] || it.day > latest[it.name].day)) latest[it.name] = it; });
        return Object.keys(latest).map(function (n) { return { day: latest[n].day, name: n }; });
      })).then(function (items) {
        if (!items.length) throw new Error("they are no longer in the trash");
        return api("/trash", { op: "restore", items: items });
      }).then(function (r) {
        saidSkipped(r);
        if (r && r.restored && !r.restored.length) throw new Error("they are no longer in the trash");
        if (state.hooks.refreshLibrary) state.hooks.refreshLibrary();
        return load();
      });
    };
  }
  function act(body, done, quiet) {
    // HERESY 2294: a workspace made here from the Narrator's realm is the Narrator's. HERESY 2941: one an add or a move makes is its takes' realm (a song's
    // «New workspace…» from its menu, the switch on the Narrator, made the Narrator's workspace and the move into it was refused); one made empty, or by a merge
    // or by takes of both realms, the realm in view, as before
    if (/^ws-(create|add|move|merge)$/.test(body.op || "") && !body.realm) {
      var tkR = /^ws-(add|move)$/.test(body.op) && body.names && body.names.length ? takesRealm(body.names) : "";
      if (tkR === "reader" || (!tkR && realmNow() === "reader")) body.realm = "reader";
    }
    if (!quiet && UNDOES[body.op]) body = Object.assign({ undo: true }, body);   // HERESY 3572: what was, kept by the lab
    var asked = rateSeq;
    return api("/collection", body).then(function (d) {
      took(d, asked);
      if (body.op === "ws-create" && d.there && !quiet) toast("There is a workspace \u201c" + body.workspace + "\u201d already", true);   // HERESY 3572 (A-85): it said «made»
      else if (done) { if (d.undo) undoable(done, undoToken(d.undo)); else toast(done); }
      repainted();
      return true;
    }).catch(function (e) { toast(e.message, true); return false; });   // true when the lab took it
  }
  function took(d, asked) {                          // the lab's answer to a write, whole, into what the page holds
      actsDone++;
      state.rows = d.takes ? fresh(d.takes, asked) : state.rows; state.ws = d.workspaces || state.ws; state.trashDays = d.trash_days || 0; state.locks = d.locks || state.locks || {};
      if (d.ws_realm) state.wsRealm = d.ws_realm;   // HERESY 2294
      state.pins = d.pins || state.pins || {};
      state.frozen = d.frozen || state.frozen || [];   // HERESY 1166
      state.blind = d.blind || state.blind || [];   // HERESY 1874
      if (d.archived) state.archived = d.archived;     // HERESY 2050b: the archive (2049) and the albums (2050) as the lab answered
      if (d.albums) state.albums = d.albums;
      if (d.playlist) state.playlist = d.playlist;     // HERESY 1731: a take gone from the library is gone from the playlist
      if (d.ws_notes) state.wsNotes = d.ws_notes;      // HERESY 1802
      if (d.ws_emoji) state.wsEmoji = d.ws_emoji;      // HERESY 2919
      if (d.ws_moved) followMoved(d.ws_moved);
  }
  function repainted() {
    paint();
    paintCurrent();
    if (state.hooks.libraryChanged) state.hooks.libraryChanged();
  }

  // HERESY 1166 (Viktor 04.10.2026: «Воркспейсы с 💎 — именно эти идут в соответствующие репозитории. И допиши код
  // подтягивания этих воркспейсов из репо, по запросу пользователя, и если такой существует, спрашивать о восстановлении
  // оригинальной копией, и краткий быстрый гайд в попап оверлее… Вдруг чел туда своего напишет, а мы перезатрём всё»): the
  // published 💎 sets (lab/diamond.py), each fetched on a click into a workspace of its own, locked; one of that name here
  // is asked about first, with the way to keep it (rename it, then Get: the original comes in beside it)
  var hub = null;
  function hubSize(b) { return b >= 1e9 ? (b / 1e9).toFixed(1) + " GB" : Math.max(1, Math.round(b / 1e6)) + " MB"; }
  function hubOpen() {
    if (hub) return;
    var back = document.createElement("div");
    back.className = "hd-back hub-back";
    back.innerHTML = '<div class="hd-box hub-box" role="dialog" aria-modal="true" aria-label="💎 Sets from Hugging Face">' +
      '<div class="hd-title">💎 Sets from Hugging Face</div>' +
      '<div class="hd-body"><span>The Studio\'s approved sets, as their author published them. Each comes in as a workspace of its own, ' +
      "locked against deletion: its takes as MP3 with their covers, titles and notes. Only what you ask for is downloaded.</span> " +
      // HERESY 3545: two texts of their own, each with its line in the catalogs: together in one they had none, and stood in English everywhere
      // HERESY 1167 (Viktor: «дисклеймер по картинкам… сгенерированы нейросетью»)
      // HERESY 1169: the styles' covers are their own scores (SheetSage2 heard each take), the instruments' still painted
      "<span>The instruments' covers are painted by an image model: some show an instrument not quite as it really is; the styles' covers are each take's own score.</span></div>" +
      '<div class="hub-list"><p class="row-hint">Asking Hugging Face…</p></div>' +
      '<div class="hd-acts"><button type="button" class="btn ghost small hub-close">Close</button></div></div>';
    document.body.appendChild(back);
    requestAnimationFrame(function () { back.classList.add("is-on"); });
    hub = { back: back, timer: 0, was: {} };
    RuachEsc.on(back, hubClose);
    back.addEventListener("mousedown", function (e) { if (e.target === back) hubClose(); });
    back.querySelector(".hub-close").addEventListener("click", hubClose);
    back.querySelector(".hub-list").addEventListener("click", function (e) {
      var b = e.target.closest("[data-hub-get]");
      if (b && !b.disabled) { b.disabled = true; hubGet(b.dataset.hubGet, false); }
    });
    hubLoad();
  }
  function hubClose() {
    if (!hub) return;
    clearTimeout(hub.timer);
    var back = hub.back;
    back.classList.add("is-leaving");
    setTimeout(function () { back.remove(); }, 120);
    hub = null;
  }
  function hubLoad() {
    if (!hub) return;
    // HERESY 3244 (the 2.1.0 soak: 30 s on a slow line before the first row): quick, what the lab knows within 1.5 s, the sets still asked said so and looked at again
    api("/collection/diamonds?quick=1").then(function (d) { if (hub) hubPaint(d.sets || [], d.asking || 0); })
      .catch(function (e) { if (hub) hub.back.querySelector(".hub-list").innerHTML = '<p class="row-hint">The lab does not answer: ' + esc(e.message) + "</p>"; });
  }
  function hubPaint(sets, asking) {
    var running = false, came = [];
    hub.back.querySelector(".hub-list").innerHTML = sets.map(function (s) {
      var j = s.job || {}, run = j.status === "running";
      running = running || run;
      if (hub.was[s.name] === "running" && j.status === "done") came.push(s);
      hub.was[s.name] = j.status || "";
      var facts = s.published ? "<span>" + s.takes + " takes</span> · " + '<span translate="no">' + hubSize(s.bytes) + "</span>" +
        (s.date ? " · <span>published " + esc(s.date) + "</span>" : "") : "";
      var state = run ? '<span class="hub-state">files: ' + (j.done || 0) + " of " + (j.total || 0) + '</span> · <span translate="no">' + hubSize(j.got || 0) + "</span>"
        : j.status === "failed" ? '<span class="hub-state is-bad">failed: ' + esc(j.error || "") + "</span>"
        : !s.published && s.asking ? '<span class="hub-state">Still asking Hugging Face…</span>'   // HERESY 3244: late, not refused: filled in on the next look
        : !s.published ? '<span class="hub-state is-bad">' + esc(s.error || "Not on Hugging Face yet") + "</span>"
        : s.here ? '<span class="hub-state is-here">' + s.here_takes + " takes here</span>"
        : '<span class="hub-state">Not here yet</span>';
      var btn = !s.published ? "" : run ? '<button type="button" class="btn small" disabled>Getting…</button>'
        : '<button type="button" class="btn small ' + (s.here ? "ghost" : "primary") + '" data-hub-get="' + esc(s.name) + '">' +
          (j.status === "failed" ? "Try again" : s.here ? "Restore the original…" : "Get") + "</button>";
      return '<div class="hub-row"><div class="hub-head"><span class="hub-name" translate="no">' + esc(s.name) + "</span>" +
        '<a class="hub-link" href="' + esc(s.url) + '" target="_blank" rel="noopener noreferrer" data-tip="Open it on Hugging Face (new tab)">↗</a></div>' +
        (facts ? '<div class="hub-facts">' + facts + "</div>" : "") + '<div class="hub-line">' + state + "</div>" + btn + "</div>";
    }).join("");
    came.forEach(function (s) { toast("“" + s.name + "” " + ((s.job || {}).restore ? "restored from Hugging Face" : "came from Hugging Face")); });
    if (came.length) load();
    clearTimeout(hub.timer);
    if (running || asking) hub.timer = setTimeout(hubLoad, running ? 1500 : 2500);   // HERESY 3244: while a set is still asked, looked at again
  }
  function hubGet(name, restore) {
    fetch("/lab/collection/diamonds", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ name: name, restore: restore }) })
      .then(function (r) { return r.json().then(function (b) { return { status: r.status, body: b }; }); })
      .then(function (x) {
        if (x.status === 409) {
          return ask("“" + name + "” is here already\n\n" +
            "Restoring brings back the copy published on Hugging Face: the takes it lacks come again, titles and notes return to the " +
            "published ones, and what was added to it leaves the workspace (those takes stay in the library; its own sections stay).\n\n" +
            "To keep yours as it is: Cancel, rename your workspace (the ⋯ beside its name, then Rename…), and Get again: the original " +
            "comes in beside it under its own name.", { ok: "Restore the original", danger: true })
            .then(function (yes) { if (yes) return hubGet(name, true); if (hub) hubLoad(); });
        }
        if (x.status >= 400) throw new Error(x.body.error || String(x.status));
        if (hub) hubPaint(x.body.sets || [], x.body.asking || 0);
      }).catch(function (e) { toast(e.message, true); if (hub) hubLoad(); });
  }

  // HERESY 2059 (Viktor 03.11.2026: «Пройтись по бару… и добавить недостающие действия в контекстное меню»): a take's menu packs the checked too and
  // names the format and what goes with them itself; asked so, the bar's ⤓ is set to them first, so the bar and the menu say one choice. exportHow
  // tells the menu which the bar holds now (its tick)
  function exportHow() {
    var f = $("collExportFmt"), d = $("collExportDer");
    return { format: f ? f.value : "flac", derived: !!(d && d.checked) };
  }
  function exportZip(how) {
    var n = names(); if (!n.length) return;
    if (how && (how.format === "flac" || how.format === "wav")) { $("collExportFmt").value = how.format; $("collExportDer").checked = !!how.derived; }
    var fmt = $("collExportFmt").value, derived = $("collExportDer").checked;
    // HERESY 2877: the room it is asked from names the ZIP (ruach-studio-musician-…); the lab knows the eight
    var ROOM = { create: "musician", read: "reader", write: "writer", post: "refiner", artist: "artist", video: "videographer", train: "trainer", collection: "librarian" };
    // HERESY 3135 (Viktor 01.12.2026): where the browser can, the place and the name of the ZIP asked first, at this click (the lab's own name offered, its
    // stamp to the minute), and the ZIP written there as it comes once packed; the save window closed packs nothing; elsewhere the browser's own way
    var room = ROOM[document.body.dataset.tab] || "", d = new Date(), p2 = function (x) { return (x < 10 ? "0" : "") + x; }, HH = window.HeresyHistory;
    var stamp = d.getFullYear() + p2(d.getMonth() + 1) + p2(d.getDate()) + "-" + p2(d.getHours()) + p2(d.getMinutes());
    return (HH && HH.ask ? HH.ask("ruach-studio-" + (room || "library") + "-" + stamp + ".zip") : Promise.resolve(undefined)).then(function (place) {
      if (place === null) { toast("Nothing packed: no place for the ZIP was chosen"); return null; }
      return packZip(n, fmt, derived, room, place);
    });
  }
  function packZip(n, fmt, derived, room, place) {   // HERESY 3135: the packing, then the ZIP fetched (into the place chosen, when there is one)
    toast("Packing " + n.length + " take" + (n.length > 1 ? "s" : "") + " as " + fmt.toUpperCase() + (derived ? " with what is made from them" : "") + "…");
    // HERESY 3186: with Engine → Defaults → «Take cards in WAV and FLAC» on (2.2.0), each WAV and FLAC of the ZIP carries its take's card
    var body = { names: n, format: fmt, derived: derived, room: room };
    if (window.ruachTakeCards && window.ruachTakeCards()) body.card = true;
    return api("/export", body).then(function (j) {
      var id = j.id, poll = function () {
        return api("/export?id=" + id).then(function (s) {
          if (s.status === "running") { $("collSelCount").textContent = "packing " + s.done + " / " + s.total + "…"; return new Promise(function (r) { setTimeout(r, 1500); }).then(poll); }
          if (s.status !== "done") throw new Error(s.error || "the export failed");
          var a = document.createElement("a");
          a.href = "/lab/exportfile?id=" + id; a.download = s.file;
          if (place) a.ruachSaveTo = place;              // HERESY 3135: into the place chosen at the click, not asked again
          document.body.appendChild(a); a.click(); a.remove();
          if (place) toast("ZIP packed: it is written to “" + place.name + "” as it comes; Ctrl+J shows how far it has come");
          else toast("ZIP ready: " + s.file + " (" + (s.bytes / 1e6).toFixed(0) + " MB). The browser saves it where you tell it.");
          if (s.missing) toast(s.done + " of " + s.total + " takes are in it: " + s.missing + " were no longer in the library while it packed (in the trash, or gone).", true);   // HERESY 1473
          if (s.no_song) toast(s.no_song + " of them had no song in their folder (audio.wav, .flac or .mp3): only what was made from them went in.", true);   // HERESY 2011 (C2)
          paintBulk(shown());
        });
      };
      return poll();
    }).catch(function (e) { toast(e.message, true); });
  }

  function init(hooks) {
    watchSide();
    if (!$("view-collection")) return;
    state.hooks = hooks;
    realmBar();                                      // HERESY 2294
    $("collSearch").addEventListener("input", function () { state.q = this.value; paint(); });
    // HERESY 2046: the empty view's reset, the eye, ⓘ, and the pins' strip held right under the column's own sticky head
    $("collGrid").addEventListener("click", function (e) {
      if (!e.target.closest("[data-coll-reset]")) return;
      state.q = ""; $("collSearch").value = ""; state.kinds = {}; state.derived = {};
      paint();
    });
    if ($("collReveal")) {
      state.reveal = revealAtStart();                    // HERESY 2647: remembered, no longer this session's only
      $("collReveal").setAttribute("aria-pressed", String(state.reveal));
      $("collReveal").innerHTML = ico(state.reveal ? "eye-off" : "eye");
      $("collReveal").addEventListener("click", function () {
        state.reveal = !state.reveal;
        store(REVEAL_KEY, state.reveal ? "1" : "0");
        this.setAttribute("aria-pressed", String(state.reveal));
        this.innerHTML = ico(state.reveal ? "eye-off" : "eye");
        paint();
      });
    }
    $("collSide").addEventListener("mouseover", function (e) {   // HERESY 3341: asked before the tip's 400 ms; the row kept, for its tip said again
      var r = e.target.closest ? e.target.closest(".coll-place[data-place]") : null;
      state.sizesHover = r;
      if (r) sizesSoon();
    });
    $("collSide").addEventListener("mouseout", function (e) { if (state.sizesHover && !(e.relatedTarget && state.sizesHover.contains(e.relatedTarget))) state.sizesHover = null; });
    if ($("collStats")) {
      $("collStats").addEventListener("click", function (e) { e.stopPropagation(); statsOpen(); });
      document.addEventListener("mousedown", function (e) { if (!$("collStatsPop").hidden && !e.target.closest(".coll-stats-wrap")) statsOpen(false); }, true);
      RuachEsc.on($("collStatsPop"), function () { statsOpen(false); });
    }
    (function () {
      var head = document.querySelector("#view-collection > .col-head"), col = $("view-collection");
      if (!head || !window.ResizeObserver) return;
      var put = function () { col.style.setProperty("--coll-head-h", head.offsetHeight + "px"); };
      new ResizeObserver(put).observe(head);
      put();
    })();
    $("collSort").value = recall(SORT_KEY) || "new";
    $("collSort").addEventListener("change", function () { if (this.value === "shuffle") DEAL = {}; store(SORT_KEY, this.value); paint(); });   // HERESY 1863: dealt anew
    // HERESY 2004: the sort's button opens its choices, the hidden select's own
    if ($("collSortBtn")) $("collSortBtn").addEventListener("click", function () {
      var sel = $("collSort"), r = this.getBoundingClientRect();
      if (!window.HeresyMenu) return;
      window.HeresyMenu.open(r.left, r.bottom + 4, Array.prototype.map.call(sel.options, function (o) {
        return { label: o.textContent, checked: o.value === sel.value, action: function () { sel.value = o.value; sel.dispatchEvent(new Event("change")); } };
      }));
    });
    // HERESY 1167: the disliked shown or not: the rooms' takes column's ⋯ («The disliked ones too»), one setting with this
    window.addEventListener("ruach-disliked", function () { paint(); });
    window.addEventListener("ruach-catalog", function () { catalogGen++; if (state.loaded) load(); });   // HERESY 1425: a take landed from the lab; 2219: asked anew
    // HERESY 1169 · 1241: the filters' window, from the button at the end of the search row
    state.logic = recall(LOGIC_KEY) || "and";
    $("collFilterBtn").addEventListener("click", function () { openFilter(); });
    Array.prototype.forEach.call(document.querySelectorAll("[data-coll-view]"), function (b) {
      b.addEventListener("click", function () { store(VIEW_KEY, b.dataset.collView); paint(); });
    });
    $("collSide").addEventListener("click", function (e) {
      var sf = e.target.closest("[data-sec-fold]");           // HERESY 1685: its sections folded or back, the place in hand as it was
      if (sf) { e.stopPropagation(); secFold(sf.dataset.secFold); return; }
      var sysm = e.target.closest("[data-sys-menu]");         // HERESY 2058: All Workspaces, Not in a workspace, Hidden: their hidden shown again
      if (sysm) { e.stopPropagation(); var rs = sysm.getBoundingClientRect(); sysMenu(sysm.dataset.sysMenu, rs.left, rs.bottom + 2); return; }
      var srt = e.target.closest("[data-ws-sort]");          // HERESY 2919: the tree's order and what it shows
      if (srt) { e.stopPropagation(); var rt = srt.getBoundingClientRect(); treeMenu(rt.left, rt.bottom + 2); return; }
      var more = e.target.closest("[data-ws-menu]");          // HERESY 1050
      if (more) { e.stopPropagation(); var rc = more.getBoundingClientRect(); wsMenu(more.dataset.wsMenu, rc.left, rc.bottom + 2); return; }
      if (e.target.closest("[data-ws-hub]")) return void hubOpen();   // HERESY 1166: the published 💎 sets
      var nw = e.target.closest("[data-ws-new]");
      if (nw) {
        askWs("A new workspace", "", "", { ok: "Make it", placeholder: "its name" }).then(function (v) {   // HERESY 2919: with its emoji
          if (v && v.name) act(Object.assign({ op: "ws-create", workspace: v.name }, v.emoji ? { emoji: v.emoji } : {}), "Workspace “" + v.name + "” made");
        });
        return;
      }
      var p = e.target.closest("[data-place]");
      if (!p) return;
      openPlace(p.dataset.place);                       // HERESY 1167: the bar follows
      if (state.place === "__trash") loadTrash(); else if (state.place === "__trash_art") loadArtBin(); else paint();   // HERESY 1337
    });
    $("collSide").addEventListener("dblclick", function (e) {
      if (e.target.closest("[data-sec-fold]")) return;       // HERESY 1685: two quick clicks on the handle fold and unfold, they do not rename
      var p = e.target.closest("[data-place]");
      if (p && p.dataset.place && p.dataset.place.charAt(0) !== "_") renameWs(p.dataset.place);
    });
    $("collSide").addEventListener("contextmenu", function (e) {
      var p = e.target.closest("[data-place]");
      if (p && p.dataset.place === "__trash" && window.HeresyMenu) { e.preventDefault(); return trashMenu(e.clientX, e.clientY); }   // HERESY 1996
      if (p && /^(|__none|__hidden)$/.test(p.dataset.place) && window.HeresyMenu) { e.preventDefault(); return sysMenu(p.dataset.place, e.clientX, e.clientY); }   // HERESY 2058
      if (!p || !p.dataset.place || p.dataset.place.charAt(0) === "_" || !window.HeresyMenu) return;
      e.preventDefault();
      wsMenu(p.dataset.place, e.clientX, e.clientY);
    });
    $("collDialog").addEventListener("click", function (e) {
      if (e.target === $("collDialog") || e.target.closest("[data-dlg-close]")) closeDialog();
    });
    // HERESY 1996 (Viktor 01.11.2026: «добавь две функции на Корзину, в контекстное меню: очистить безвозвратно, восстановить ВСЁ с пересозданием
    // оригинальных воркспейсов и из поддиректорий»): the trash's own menu in the column; everything given back where it stood, or wiped out, asked first
    function trashMenu(x, y) {
      api("/trash").then(function (d) {
        var items = d.items || [], n = items.length;
        window.HeresyMenu.open(x, y, [
          { label: "Everything back, its workspaces and sections made again", icon: "\u21ba", disabled: !n,
            hint: n ? undefined : "the trash is empty",
            action: function () {
              api("/trash", { op: "restore-all" }).then(function (r) {
                toast(r.restored.length + " back in the library" + (r.made_again && r.made_again.length ? ", " + r.made_again.length + " workspaces made again" : ""));
                saidSkipped(r);                              // HERESY 2130
                if (hooks.refreshLibrary) hooks.refreshLibrary();
                return load().then(function () { if (state.place === "__trash") return loadTrash(); paint(); });
              }).catch(function (e) { toast(e.message, true); });
            } },
          { sep: true },
          { label: "Wipe out the trash for good…", icon: "\u2716", danger: true, disabled: !n,
            action: function () {
              ask("Wipe out the whole trash: " + n + " take" + (n > 1 ? "s" : "") + ", with everything made from them.\n\nTheir clips and reels from the Videographer go too. This cannot be undone.", { ok: "Wipe out", danger: true }).then(function (ok) {
                // HERESY 2130: the very takes the question counted, never what lies there by the time it is answered
                if (ok) return api("/trash", { op: "empty", items: items.map(function (i) { return { day: i.day, name: i.name }; }) }).then(function (r) {
                  toast(r.emptied.length + " deleted for good"); saidProtected(r, true); saidSkipped(r); state.tsel = {}; return state.place === "__trash" ? loadTrash() : load().then(paint);
                });
              }).catch(function (e) { toast(e.message, true); });
            } }]);
      }).catch(function (e) { toast(e.message, true); });
    }
    // HERESY 1159 (Viktor: «Drag&Drop для перемещения выбранного в другой воркспейс… С диалогом подтверждения, чтобы не
    // произошло случайного перемещения треков»): a card dragged onto a workspace on the left moves there, all the checked
    // ones when it is checked (with Ctrl: added there, kept here); asked first, always; Ctrl+Z gives it back
    var drag = null;
    function dropTarget(e) {
      var b = e.target.closest && e.target.closest(".coll-place[data-place]");
      return b && b.dataset.place && b.dataset.place.charAt(0) !== "_" ? b : null;   // a workspace, not All, Favourites, Trash…
    }
    function clearDrop() { Array.prototype.forEach.call(document.querySelectorAll(".coll-place.is-drop"), function (b) { b.classList.remove("is-drop"); }); }
    $("collGrid").addEventListener("dragstart", function (e) {
      if (e.target.closest && e.target.closest(".pl-card")) return;   // HERESY 1731: the playlist's cards drag themselves
      var card = e.target.closest && e.target.closest(".coll-card[data-name]");
      if (!card || inTrash() || card.classList.contains("is-frozen") || (e.target.closest && e.target.closest("input, textarea"))) { e.preventDefault(); return; }
      var n = card.dataset.name, list = state.sel[n] ? names() : [n], r = rowOf(n);
      drag = list;
      hidePeek();
      e.dataTransfer.effectAllowed = "copyMove";
      try { e.dataTransfer.setData("text/plain", list.length === 1 ? (r ? r.title : n) : list.length + " takes"); } catch (x) { /* some browsers */ }
      var ghost = document.createElement("div");
      ghost.className = "coll-drag-ghost";
      ghost.textContent = list.length === 1 ? (r ? r.title : n) : list.length + " takes";
      document.body.appendChild(ghost);
      try { e.dataTransfer.setDragImage(ghost, 14, 14); } catch (x) { /* the card itself then */ }
      setTimeout(function () { ghost.remove(); }, 0);
      document.body.classList.add("coll-dragging");
    });
    $("collGrid").addEventListener("dragend", function () { drag = null; document.body.classList.remove("coll-dragging"); clearDrop(); });
    $("collSide").addEventListener("dragover", function (e) {
      var b = drag && dropTarget(e);
      if (!b || b.dataset.place === state.place) return;
      e.preventDefault();
      e.dataTransfer.dropEffect = e.ctrlKey ? "copy" : "move";
      if (!b.classList.contains("is-drop")) { clearDrop(); b.classList.add("is-drop"); }
    });
    $("collSide").addEventListener("dragleave", function (e) {
      var b = dropTarget(e);
      if (b && !b.contains(e.relatedTarget)) b.classList.remove("is-drop");
    });
    $("collSide").addEventListener("drop", function (e) {
      var b = drag && dropTarget(e), list = drag;
      clearDrop();
      if (!b || !list) return;
      e.preventDefault();
      var w = b.dataset.place, add = e.ctrlKey, from = state.place && state.place.charAt(0) !== "_" ? state.place : "", n = list.length;
      var r = rowOf(list[0]), what = n === 1 ? "\u201c" + (r ? r.title : list[0]) + "\u201d" : n + " takes";
      var text = (add ? "Add " + what + " to \u201c" + w + "\u201d?" : "Move " + what + " to \u201c" + w + "\u201d?") + "\n\n" +
        (add ? "They stay where they are as well." : from ? "Out of \u201c" + from + "\u201d." : "Out of every other workspace they are in.") +
        " Ctrl+Z gives it back.";
      var hidR = list.length > 1 ? reach(list).bySearch : 0;   // HERESY 3327: the checked the search hides go with the dragged ones, and the question says so
      if (hidR) text += "\n\n" + searchHid(hidR);
      if (!add && crossMove(w, list, from)) { linkInstead(w, list).then(function (ok) { if (ok) { state.sel = {}; paint(); } }); return; }   // HERESY 2941: a drop across the realms links
      window.HeresyDialog.confirm(text, { ok: add ? "Add" : "Move" }).then(function (yes) {
        if (!yes) return;
        act(add ? { op: "ws-add", workspace: w, names: list } : { op: "ws-move", workspace: w, from: from, tree: !!from, names: list },   // HERESY 2130
            add ? n + " added to \u201c" + w + "\u201d" : n + " moved to \u201c" + w + "\u201d" + (from ? " (out of \u201c" + from + "\u201d)" : " (out of every other workspace)"));
        state.sel = {};
      });
    });
    $("collCompare").addEventListener("click", function () {   // HERESY 1415; 2043: over the most it takes, a word instead
      var n = names();
      if (n.length > 24) return toast(tr("24 at most to compare: uncheck {0}").replace("{0}", n.length - 24), true);
      if (window.HeresyCompare) window.HeresyCompare.takes(n);
    });
    if ($("collSung")) $("collSung").addEventListener("click", function () {   // HERESY 1843: past ten, asked first
      var list = names();
      (list.length > 10 ? window.HeresyDialog.confirm(tr("Whisper listens to {0} takes in turn, a minute or two each. Start?").replace("{0}", list.length), { ok: "Start" }) : Promise.resolve(true))
        .then(function (ok) { if (ok) sungMany(list); });
    });
    $("collWsMove").addEventListener("change", function () {   // HERESY 1050: into one workspace, out of this one
      var w = this.value; this.value = "";
      if (!w) return;
      var from = state.place && state.place.charAt(0) !== "_" ? state.place : "", n = names().length;
      (w === "__new" ? askName("A new workspace for the " + n + " selected", "", { ok: "Move them there", placeholder: "its name" }) : Promise.resolve(w)).then(function (w) {
        if (!w) return;
        // HERESY 1473: a move out of every other workspace (from All Workspaces) asked as the trash is
        return guarded(tl("Move " + n + " takes to \u201c" + w + "\u201d?") + "\n\n" + (from ? tl("They leave \u201c" + from + "\u201d.") : tl("They leave every other workspace they are in (a locked one keeps its own).")),
                       tl("Move them"), names(), !!from).then(function (yes) {
          if (!yes) return;
          act({ op: "ws-move", workspace: w, from: from, tree: !!from, names: names() }, n + " moved to \u201c" + w + "\u201d" + (from ? " (out of \u201c" + from + "\u201d)" : " (out of every other workspace)"));   // HERESY 2130
          state.sel = {};
        });
      });
    });
    $("collGrid").addEventListener("click", state.gridClick = function (e) {   // HERESY 2402: kept, the book's overlay hands its cards' clicks here
      var play = e.target.closest("[data-play]"), open = e.target.closest("[data-open]"), cb = e.target.closest("[data-sel]"), tcb = e.target.closest("[data-tsel]");
      if (tcb) { if (tcb.checked) state.tsel[tcb.dataset.tsel] = 1; else delete state.tsel[tcb.dataset.tsel]; return paint(); }
      var acb = e.target.closest("[data-asel]");         // HERESY 1337: the art's trash
      if (acb) { if (acb.checked) state.asel[acb.dataset.asel] = 1; else delete state.asel[acb.dataset.asel]; return paint(); }
      var atile = e.target.closest(".coll-binart");      // HERESY 1406: a click on a tile of the art's trash ticks it
      if (atile && !e.target.closest("label, input")) { var abox = atile.querySelector("input[data-asel]:not(:disabled)"); if (abox) abox.click(); return; }
      if (band.ate) { band.ate = false; return; }             // the click that ends a rubber band is not a click
      var fat = e.target.closest("[data-found-at]");          // HERESY 2058: a take found by its ID, opened where it lives
      if (fat) { openFound(fat.dataset.foundName, fat.dataset.foundAt); return; }
      var artb = e.target.closest("[data-art]");             // HERESY 1155: ‹ › walk the pictures of the cards shown
      if (artb && window.HeresyArt && window.HeresyArt.show) {
        window.HeresyArt.show(artb.dataset.art, Array.prototype.map.call($("collGrid").querySelectorAll("[data-art]"), function (b) { return b.dataset.art; }));
        return;
      }
      // HERESY 1101 (Viktor: "повадки, как в Плазме под Кедами"): once one card is checked, a click anywhere on
      // another card that is not one of its buttons checks it too; Shift takes the range from the last one
      // HERESY 3249 (the RELEASE-CHECKLIST: «после поиска в пространстве курсор остаётся в поле; при выделении дублей… фокус с поля поиска снимать»): with
      // none checked yet, a Ctrl- or Shift-click on a card checked nothing, so the search field kept its focus and the keys meant for the takes were typed
      // into it; now it checks the card (as Dolphin does) and lets go of the field (3134); a plain click with none checked is as it was
      var tapped = e.target.closest(".coll-card[data-name]");
      if (tapped && (names().length || e.ctrlKey || e.metaKey || e.shiftKey) && !e.target.closest("button, input, a, label, [data-play], [data-ren], .coll-title-edit")) {
        toggleCard(tapped.dataset.name, e.shiftKey); return;
      }
      if (play) {                                    // HERESY 1042: the same button as the player's for the take in it
        var now = hooks.playing ? hooks.playing() : {};
        if (now.name === play.dataset.play) { hooks.togglePlay(); return; }
        var t = hooks.findTake(play.dataset.play); if (t) hooks.playNow(t); return;
      }
      var cnote = e.target.closest("[data-cnote]");           // HERESY 1825: the note's window, not the menu
      if (cnote) { editNote(cnote.dataset.cnote).then(function () { if (hooks.libraryChanged) hooks.libraryChanged(); }); return; }
      var ren = e.target.closest("[data-ren]");               // HERESY 1049: rename in place
      if (ren) { renameIn(ren.closest(".coll-title").querySelector(".coll-title-text"), ren.dataset.ren); return; }
      if (e.target.closest(".coll-title-edit")) return;
      if (open) { openSheet(open.dataset.open); return; }   // HERESY 1046: a sheet here; Create only by choice
      var card = e.target.closest(".coll-card[data-name]"), cname = card && card.dataset.name;   // HERESY 1048
      var crate = e.target.closest("[data-crate]");
      var many = cname && state.sel[cname] && names().length > 1;   // HERESY 1108: a checked card speaks for all checked
      if (crate && many) { rateMany(names(), +crate.dataset.crate); return; }
      if (e.target.closest("[data-cfav]") && many) { favMany(names()); return; }
      if (e.target.closest("[data-cprot]")) { if (many) protectMany(names()); else protect([cname], !isProtected(cname)); return; }   // HERESY 1368
      if (crate) { var v = +crate.dataset.crate; rate(cname, rating(cname) === v ? 0 : v).then(function () { if (hooks.libraryChanged) hooks.libraryChanged(); }); return; }
      if (e.target.closest("[data-cfav]")) {          // HERESY 1105: the card and the player follow at once
        var ft = hooks.findTake(cname), want = !!ft && !ft.favorite;
        if (ft) {                                      // HERESY 1802: lit at the click, as the like is; the server's word confirms it or takes it back
          markFavorite(cname, want);
          hooks.updateTake(ft, { favorite: want }).then(function (entry) { markFavorite(cname, !!(entry || ft).favorite); if (hooks.libraryChanged) hooks.libraryChanged(); },
            function (er) { markFavorite(cname, !want); toast(er.message, true); });
        }
        return;
      }
      var chp = e.target.closest("[data-chp]");        // HERESY 3519
      if (chp) { window.HeresyBroadcaster.click(cname, chp); return; }
      if (e.target.closest("[data-cws]")) { wsList(cname); return; }   // HERESY 2872
      var cgo = e.target.closest("[data-cgo]");
      if (cgo) { hooks.openTake(cname, cgo.dataset.cgo); return; }
      if (e.target.closest("[data-ctree]")) { if (window.HeresyLineage) window.HeresyLineage.open(cname); return; }   // HERESY 1988
      if (e.target.closest("[data-cmenu]") && hooks.menu) { var rc = e.target.getBoundingClientRect(); hooks.menu(cname, rc.left, rc.bottom + 2); return; }
      if (cb) {
        freeSearch();                                  // HERESY 3134
        var rows = shown(), i = rows.findIndex(function (r) { return r.name === cb.dataset.sel; }), from = anchorIn(rows);
        if (e.shiftKey && from >= 0 && i >= 0) {            // a range, from the last one clicked (HERESY 3327: by its name, in sight)
          var a = Math.min(from, i), b = Math.max(from, i);
          for (var k = a; k <= b; k++) if (cb.checked) state.sel[rows[k].name] = 1; else delete state.sel[rows[k].name];
        } else if (cb.checked) state.sel[cb.dataset.sel] = 1; else delete state.sel[cb.dataset.sel];
        state.last = cb.dataset.sel;
        paint();
      }
    });
    // HERESY 1046: peek on hover, sheet on click
    // HERESY 1167 (Viktor: «задержку в пропадании на 1200ms, чтобы успеть мышкой перескочить, а при наведении разворачивать
    // вниз»): the peek shown stays while the pointer crosses other cards on its way to it (a card rested on for 400 ms takes
    // its place); it goes 1200 ms after the pointer leaves the cards; entered, it stays and opens downward
    // HERESY 1268 (Viktor 09.10.2026: «Убери из тултипа в плеере вывод промпта трека. Это лишнее. И так всё под рукой. И пройдись по
    // таким местам и убери лишние тултипы»; his picture of the Librarian with the peek open over the cards): no peek on hover any more,
    // the take's style and lyrics are a click away (its sheet)
    $("collGrid").addEventListener("mouseleave", function () { clearTimeout(peekTimer); clearTimeout(peekHide); peekHide = setTimeout(hidePeek, 1200); });
    $("collPeek").addEventListener("mouseenter", function () { clearTimeout(peekTimer); clearTimeout(peekHide); });
    $("collPeek").addEventListener("mouseleave", function () { clearTimeout(peekHide); peekHide = setTimeout(hidePeek, 300); });
    // HERESY 1802 (Viktor 27.10.2026: «двойной клик по пространству карточки - плей/стоп»): a double-click on a card's own ground does what its round
    // button does; never on its buttons, fields, checkbox or title (a click there opens the sheet)
    document.addEventListener("dblclick", function (e) {
      if (recall("yue2.dblPlay") === "off") return;   // HERESY 1804: Engine → Defaults
      var card = e.target.closest && e.target.closest(".coll-card[data-name], .pl-card[data-pl]");
      if (!card || e.target.closest("button, a, input, textarea, select, label, [data-open], [data-ren], [contenteditable], .coll-title-edit")) return;
      var btn = card.querySelector(".coll-play, .pl-play");
      if (!btn) return;
      if (window.getSelection) { var sel = window.getSelection(); if (sel && sel.removeAllRanges) sel.removeAllRanges(); }   // the word the double-click selected
      btn.click();
    });
    $("collGrid").addEventListener("contextmenu", function (e) {   // HERESY 1048: the Studio's own menu
      var card = e.target.closest(".coll-card[data-name]");
      if (!card || !hooks.menu) return;
      e.preventDefault(); hidePeek();
      hooks.menu(card.dataset.name, e.clientX, e.clientY);
    });
    $("collGrid").addEventListener("mousedown", hidePeek);
    $("collGrid").addEventListener("mousedown", bandStart);          // HERESY 1101: the rubber band
    // HERESY 1105: a workspace name cut by the column, shown whole over the grid while the pointer is on it
    var fullName = null;
    $("collSide").addEventListener("mouseover", function (e) {
      var b = e.target.closest(".coll-place"), lab = b && b.firstElementChild;
      if (fullName && fullName.owner === b) return;
      if (fullName) { fullName.remove(); fullName = null; }
      if (!lab || lab.scrollWidth <= lab.clientWidth + 1) return;
      var r = lab.getBoundingClientRect(), cs = getComputedStyle(b);
      fullName = document.createElement("div");
      fullName.className = "coll-fullname"; fullName.owner = b; fullName.textContent = lab.textContent;
      fullName.style.cssText = "left:" + (r.left - 6) + "px;top:" + (r.top - 3) + "px;font-weight:" + cs.fontWeight;
      document.body.appendChild(fullName);
    });
    $("collSide").addEventListener("mouseleave", function () { if (fullName) { fullName.remove(); fullName = null; } });
    $("collPins").addEventListener("click", function (e) {          // HERESY 1103: the pinned takes
      var b = e.target.closest("[data-play]"), o = e.target.closest("[data-open]"), u = e.target.closest("[data-unpin]");
      if (u) return void pin(u.dataset.unpin, false);
      if (b) { var now = hooks.playing ? hooks.playing() : {}; if (now.name === b.dataset.play) return void hooks.togglePlay(); var t = hooks.findTake(b.dataset.play); if (t) hooks.playNow(t); return; }
      if (o) openSheet(o.dataset.open);
    });
    $("collPins").addEventListener("contextmenu", function (e) {
      var c = e.target.closest(".coll-pin[data-name]");
      if (!c || !hooks.menu) return;
      e.preventDefault(); hooks.menu(c.dataset.name, e.clientX, e.clientY);
    });
    $("collSheet").addEventListener("click", function (e) {
      if (e.target === $("collSheet") || e.target.closest("[data-sheet-close]")) return closeSheet();
      var name = sheetName, r = rowOf(name);
      if (!r) return;
      // HERESY 2128 (the audit of 06.11.2026): a 👍, 👎, ⭐ or a rename sends the note typed first (never after the list it brings back), and paints the
      // sheet again only while it is still open, its head alone (paintSheet): a sheet closed meanwhile no longer opens by itself
      var again = function () { if (sheetName === name && !$("collSheet").hidden) openSheet(name); };
      var sren = e.target.closest("[data-sheet-ren]");
      if (sren) { noteFlush(name); renameIn(sren, name, again); return; }
      if (e.target.closest(".coll-title-edit")) return;
      if (e.target.closest("[data-sheet-play]")) {
        var now = hooks.playing();
        if (now.name === name) hooks.togglePlay(); else { var t = hooks.findTake(name); if (t) hooks.playNow(t); }
        return;
      }
      var rt = e.target.closest("[data-sheet-rate]");
      if (rt) { var v = +rt.dataset.sheetRate; noteFlush(name); rate(name, r.rating === v ? 0 : v).then(again, function (er) { toast(er.message, true); }); return; }
      if (e.target.closest("#sheetFav")) {
        var tk = hooks.findTake(name);
        if (tk) { noteFlush(name); hooks.updateTake(tk, { favorite: !tk.favorite }).then(load).then(again, function (er) { toast(er && er.message || String(er), true); }); }
        return;
      }
      var go = e.target.closest("[data-sheet-go]");
      if (go) { closeSheet(); hooks.openTake(name, go.dataset.sheetGo); }
    });
    $("collSheet").addEventListener("input", function (e) {
      if (e.target.id !== "sheetNote" || !sheetName) return;
      noteQueue(sheetName, e.target.value);       // HERESY 2128: its own timer a take, held against every older list
    });
    RuachEsc.on($("collDialog"), closeDialog); RuachEsc.on($("collSheet"), closeSheet);

    $("collSelAll").addEventListener("click", function () { freeSearch(); shown().forEach(function (r) { state.sel[r.name] = 1; }); paint(); });   // HERESY 3134
    // HERESY 3410 (Viktor 10.12.2026: «По ESC выделение пусть снимается. Для страховки можно изменить на двойную последовательность Esc+Esc.»): Esc in the
    // Librarian clears the checked only twice. The first that would have cleared them says so in the bar («Esc again clears 4 checked») for ESC_TWICE ms,
    // and a second in that time clears every checked take, those the search hides too; ✕ clears at once. An Esc that closes something (a menu, ☰, a
    // window, the take's sheet, the Engine) closes only that, and a field's Esc is the field's own (the search empties itself). What is open
    // takes its Esc before this one ever hears it (3570: heresy-esc.js)
    var ESC_TWICE = 1500, escArm = { until: 0, sig: "", timer: 0 };
    function libEsc(e) {
      var t = e.target;
      if (e.defaultPrevented || (t && (t.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName)))) return;
      var n = names(), h = $("collEscHint"), sig = n.slice().sort().join("\n");
      clearTimeout(escArm.timer);
      if (n.length && Date.now() < escArm.until && sig === escArm.sig) { state.sel = {}; paint(); n = []; }   // the second: every checked take goes
      escArm.until = n.length ? Date.now() + ESC_TWICE : 0; escArm.sig = sig;
      if (h) { h.hidden = !n.length; h.textContent = n.length ? "Esc again clears " + n.length + " checked" : ""; }
      if (n.length) escArm.timer = setTimeout(function () { escArm.until = 0; if (h) h.hidden = true; }, ESC_TWICE);
    }
    // HERESY 1135: the keyboard, as in a file manager: Ctrl+A every take shown, Esc none, Delete to the trash (asked),
    // Ctrl+Z the last change back. Only in the Librarian, never while typing or with a window open over it.
    document.addEventListener("keydown", function (e) {
      if (document.body.dataset.tab !== "collection") return;
      if (e.key === "Escape") { libEsc(e); return; }   // HERESY 3410: twice for the checked, above
      var t = e.target, typing = t && (t.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName));
      if (typing || document.querySelector(".hd-back, .ds-back, .hm-pop:not([hidden])") || !$("collDialog").hidden || !$("collSheet").hidden) return;
      var mod = e.ctrlKey || e.metaKey, k = (e.key || "").toLowerCase();
      // HERESY 1167: the browser's own find sees only the cards drawn; the Librarian's search sees every take
      if (mod && k === "f") { e.preventDefault(); $("collSearch").focus(); $("collSearch").select(); return; }
      if (mod && k === "a" && !inTrash()) { e.preventDefault(); shown().forEach(function (r) { if (!r.frozen) state.sel[r.name] = 1; }); paint(); }
      else if (mod && k === "z" && undoState.fn) { e.preventDefault(); undoLast(); }
      else if (e.key === "Delete" && names().length && !inTrash()) { e.preventDefault(); $("collTrash").click(); }
    });
    // HERESY 2288 (Viktor 09.11.2026: «когда выделены треки в списке/тайлинге, появляется бар с кнопками по массовым действиям. Предлагаю к ним прикрутить
    // шорткаты одной кнопкой, на всех языках Студии с ремаппингом, если не английская раскладка и Shift»): the bar of the checked by one key each, as
    // mainstream players and file managers have them; a Latin layout by its own letter (AZERTY, QWERTZ, Dvorak), any other by the key's place, a keyboard
    // that sends no place by the letter its layout types there; Shift too. No key for the workspaces («от беды подальше») nor for delete (Delete above
    // keeps asking first); none for the protection (a second press takes it off every checked take) nor for the lyrics check (Whisper on the processor)
    var BULK_KEYS = { C: "collCompare", H: "collHide", L: "collLike", D: "collDislike", F: "collFav", P: "collPlBtn", E: "collDlBtn" };
    var BULK_TYPED = { C: "сψב", H: "рηי", L: "дλך", D: "вδג", F: "аφכ", P: "зπפ", E: "уεק" };   // ЙЦУКЕН (ru, uk, be), Greek, Hebrew
    function bulkKeyOf(e) {
      var k = e.key || "", m = /^Key([A-Z])$/.exec(e.code || "");
      if (/^[a-z]$/i.test(k)) return k.toUpperCase();
      if (m) return m[1];
      k = k.toLowerCase();
      for (var K in BULK_TYPED) if (k.length === 1 && BULK_TYPED[K].indexOf(k) >= 0) return K;
      return "";
    }
    Object.keys(BULK_KEYS).forEach(function (K) {
      var b = $(BULK_KEYS[K]);
      if (!b) return;
      b.dataset.key = K;                                    // its cap on the button, from app.css
      b.setAttribute("aria-keyshortcuts", K);
      b.tipMore = function () { return tr("Key: {0} (in any keyboard layout)").replace("{0}", K); };
    });
    document.addEventListener("keydown", function (e) {
      if (e.defaultPrevented || e.ctrlKey || e.metaKey || e.altKey || e.repeat) return;
      if (document.body.dataset.tab !== "collection" || $("collBulk").hidden || !names().length) return;
      var t = e.target, ve = $("view-engine");
      if (t && (t.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName))) return;
      if (document.querySelector(".hd-back, .ds-back, .cmp-back, .hg-back:not([hidden]), .hm-pop:not([hidden]), .menu-pop:not(.is-hidden)") || !$("collDialog").hidden || !$("collSheet").hidden) return;
      if (ve && !ve.classList.contains("is-hidden")) return;
      var K = bulkKeyOf(e), b = BULK_KEYS[K] ? $(BULK_KEYS[K]) : null;
      if (!b || b.disabled || b.hidden || !b.offsetParent) return;
      var pop = document.querySelector(".coll-pl-pop:not([hidden]), .coll-dl-pop:not([hidden])");
      if (pop && !b.parentNode.contains(pop)) return;      // one overlay at a time: its own key closes it, Esc too
      e.preventDefault();
      b.click();
    });
    // HERESY 1162 (Viktor: «на столбик воркспейсов возможность перетягивать, менять ширину, и схлопывать эту колонку. Можно при
    // схлопнутой добавлять ещё одну колонку в тайл карточек»): its edge dragged (the width kept), « folds it away and the tiles
    // take one column more, » brings it back; a double click on the edge, or Enter on it, folds too; ← → from the keyboard
    (function () {
      var lay = document.querySelector(".coll-layout"), rz = $("collResizer"), fb = $("collFold");
      if (!lay || !rz || !fb) return;
      var W_KEY = "yue2.collSideW", F_KEY = "yue2.collSideFolded", MIN = 150, MAX = 440;
      function setW(w) { w = Math.max(MIN, Math.min(MAX, Math.round(w))); lay.style.setProperty("--coll-side-w", w + "px"); return w; }
      // HERESY 3572 (A-86): the column's width as the grid has it; its box is 10 px wider (it stands out to the left), and each key and each drag added them
      function nowW() { return parseFloat(getComputedStyle(lay).gridTemplateColumns) || $("collSide").getBoundingClientRect().width; }
      function folded() { return lay.classList.contains("is-folded"); }
      function fold(on) {
        lay.classList.toggle("is-folded", on);
        store(F_KEY, on ? "1" : "0");
        fb.innerHTML = ico(on ? "chevrons-right" : "chevrons-left");   // HERESY 2550 (the UIX audit of 13.11.2026, №92): drawn, not » «
        fb.dataset.tip = on ? "Show the workspaces" : "Fold the workspaces away: the cards grow wider";
        fb.setAttribute("aria-label", fb.dataset.tip);
        rz.setAttribute("aria-valuenow", on ? "0" : String(Math.round(nowW())));
        fitSideSoon();
      }
      var saved = parseInt(recall(W_KEY), 10);
      if (saved) setW(saved);
      fold(recall(F_KEY) === "1");
      rz.addEventListener("pointerdown", function (e) {
        if (e.button !== 0 || e.target.closest("#collFold") || folded()) return;
        e.preventDefault();
        rz.setPointerCapture(e.pointerId);
        rz.classList.add("is-drag");
        var x0 = e.clientX, w0 = nowW();
        function move(ev) { setW(w0 + ev.clientX - x0); }
        function up() {
          rz.classList.remove("is-drag");
          rz.removeEventListener("pointermove", move); rz.removeEventListener("pointerup", up); rz.removeEventListener("pointercancel", up);
          store(W_KEY, String(Math.round(nowW())));
          fitSideSoon();
        }
        rz.addEventListener("pointermove", move); rz.addEventListener("pointerup", up); rz.addEventListener("pointercancel", up);
      });
      rz.addEventListener("dblclick", function (e) { if (!e.target.closest("#collFold")) fold(!folded()); });
      fb.addEventListener("click", function (e) { e.stopPropagation(); fold(!folded()); });
      rz.addEventListener("keydown", function (e) {
        if ((e.key === "ArrowLeft" || e.key === "ArrowRight") && !folded()) {
          e.preventDefault(); e.stopPropagation();          // not the player's seek
          store(W_KEY, String(setW(nowW() + (e.key === "ArrowRight" ? 16 : -16))));
        } else if (e.key === "Enter" && e.target === rz) { e.preventDefault(); fold(!folded()); }
      });
    })();
    $("collSelNone").addEventListener("click", function () { state.sel = {}; paint(); });
    $("collLike").addEventListener("click", function () { rateMany(names(), 1); });        // HERESY 1108
    $("collDislike").addEventListener("click", function () { rateMany(names(), -1); });
    $("collFav").addEventListener("click", function () { favMany(names()); });
    if ($("collProtect")) $("collProtect").addEventListener("click", function () { protectMany(names()); });   // HERESY 1368
    // HERESY 2048: add and move through the Studio's own chooser (the tree, its filter, a new one)
    // HERESY 2940 · 2941: the column's tree (wsTreeList: its order, its filters) of the takes' realm; with links (an add), the other realm's after it, each
    // row a link (🔗); a new one made there is of the takes' realm
    var wsChoose = function (title, but, realm, links) {
      // HERESY 2956: the tree's rows with their emoji column (wsChoiceTree); the one they come from and what takes nothing new, muted with why
      var why = function (w) { return w === but ? "They are here already" : wsClosedWhy(w); };
      var tally0 = tallyAll(), items = wsChoiceTree({ realm: realm || "both", tally: tally0, why: why });
      if (links && realmsOn() && (realm === "creator" || realm === "reader"))
        items = items.concat([{ head: realm === "reader" ? "Link into the Musician's" : "Link into the Narrator's" }],
          wsChoiceRows(wsTreeList({ realm: realm === "reader" ? "creator" : "reader", tally: tally0 }).main, { tally: tally0, why: why, link: true }));
      return window.HeresyDialog.choose(title, items, { more: [{ label: "+ New workspace\u2026", value: "__new" }], cancel: "Cancel", filter: "Filter the workspaces", petals: true })   // HERESY 2956
        .then(function (v) {
          if (v !== "__new") return v || "";
          return askWs("A new workspace for the selected", "", "", { ok: "Make it", placeholder: "its name" }).then(function (v) {   // HERESY 2919
            var n = String((v && v.name) || "").trim();   // HERESY 2462: a / is refused in the dialog, never taken out quietly
            return n ? act(Object.assign({ op: "ws-create", workspace: n, realm: realm === "reader" ? "reader" : "creator" }, v.emoji ? { emoji: v.emoji } : {}), null, true).then(function (ok) { return ok ? n : ""; }) : "";
          });
        });
    };
    var viewRealm = function () { return realmNow() === "reader" ? "reader" : "creator"; };
    if ($("collWsAddBtn")) $("collWsAddBtn").addEventListener("click", function () {
      var n = names();
      if (!n.length) return;
      wsChoose(tr("Add {0} to a workspace").replace("{0}", n.length), undefined, takesRealm(n) || viewRealm(), true).then(function (w) { if (w) act({ op: "ws-add", workspace: w, names: n }, n.length + " added to “" + w + "”"); });
    });
    if ($("collWsMoveBtn")) $("collWsMoveBtn").addEventListener("click", function () {
      var n = names();
      if (!n.length) return;
      var R = takesRealm(n);
      if (!R) return toast(mixedSaid(n), true);     // HERESY 2941: a move keeps each take in its realm
      wsChoose(tr("Move {0} to a workspace").replace("{0}", n.length), state.place, R, false).then(function (w) { if (w) moveTo(w, n, true); });
    });
    // HERESY 2058 (Viktor's playlist, the audit of 04.11.2026: no «Add to playlist» in the bar): the checked into the playlist, first, last or anywhere, or
    // into an album (a new one too), from the bar's own small overlay, closed by a click away and Esc as ⤓'s
    if ($("collPlBtn")) {
      var plPopHtml = function () {
        var b = function (k, label, raw) { return '<button type="button" class="btn ghost small coll-plp" data-plp="' + esc(k) + '">' + (raw ? '<span translate="no">' + esc(label) + "</span>" : esc(label)) + "</button>"; };
        return '<div class="coll-plp-cap">Playlist</div><div class="coll-plp-row">' + b("first", "First") + b("last", "Last") + b("random", "Random") + "</div>" +
          '<div class="coll-plp-cap">Into an album</div><div class="coll-plp-col">' + (state.albums || []).map(function (a) { return b("album:" + a.name, "▣ " + a.name, true); }).join("") +
          b("new", "New album…") + "</div>";
      };
      var plPopOpen = function (on) {
        var p = $("collPlPop");
        if (on === undefined) on = p.hidden;
        if (on) p.innerHTML = plPopHtml();
        p.hidden = !on;
        $("collPlBtn").setAttribute("aria-expanded", String(on));
      };
      $("collPlBtn").addEventListener("click", function (e) { e.stopPropagation(); plPopOpen(); });
      $("collPlPop").addEventListener("click", function (e) {
        var b = e.target.closest("[data-plp]"), list = names();
        if (!b) return;
        plPopOpen(false);
        if (!list.length) return;
        var k = b.dataset.plp;
        if (k === "new") plAlbumNew(list);
        else if (k.indexOf("album:") === 0) { var al = k.slice(6); plOp({ op: "album-add", album: al, names: list, where: "last" }, tr("Into the album “{0}”: {1}").replace("{0}", al).replace("{1}", list.length)); }
        else plAdd(list, k);
      });
      document.addEventListener("mousedown", function (e) { if (!$("collPlPop").hidden && !e.target.closest(".coll-pl-wrap")) plPopOpen(false); }, true);
      RuachEsc.on($("collPlPop"), function () { plPopOpen(false); });
    }
    // HERESY 2048: ⤓ by the trash: the format, what goes with them, the ZIP, in one overlay
    if ($("collDlBtn")) {
      var dlOpen = function (on) { var p = $("collDlPop"); if (on === undefined) on = p.hidden; p.hidden = !on; $("collDlBtn").setAttribute("aria-expanded", String(on)); };
      $("collDlBtn").addEventListener("click", function (e) { e.stopPropagation(); dlOpen(); });
      $("collExport").addEventListener("click", function () { dlOpen(false); });
      document.addEventListener("mousedown", function (e) { if (!$("collDlPop").hidden && !e.target.closest(".coll-dl-wrap")) dlOpen(false); }, true);
      RuachEsc.on($("collDlPop"), function () { dlOpen(false); });
    }
    $("collWsPick").addEventListener("change", function () {
      var w = this.value; this.value = "";
      if (!w) return;
      (w === "__new" ? askName("A new workspace for the selected", "", { ok: "Add them there", placeholder: "its name" }) : Promise.resolve(w)).then(function (w) {
        if (w) act({ op: "ws-add", workspace: w, names: names() }, names().length + " added to “" + w + "”");
      });
    });
    $("collWsOut").addEventListener("click", function () {     // HERESY 1108: more than one asks first
      var n = names(), go = function () { act({ op: "ws-remove", workspace: state.place, tree: true, names: n }, n.length + " taken out of “" + state.place + "”"); state.sel = {}; };   // HERESY 2130: its sections too
      if (n.length < 2 && !selUnseen().length) return go();   // HERESY 3327: one the search hides is asked too
      guarded(tl(n.length > 1 ? "Take " + n.length + " takes out of \u201c" + state.place + "\u201d?" : "Take 1 take out of \u201c" + state.place + "\u201d?") + "\n\n" + tl("They stay in the library and in any other workspace; only this workspace lets them go."), tl("Take them out"), n, true)
        .then(function (ok) { if (ok) go(); });   // HERESY 1473
    });
    $("collHide").addEventListener("click", function () {
      var show = state.place === "__hidden", n = names().length;
      var go = function () { act({ op: show ? "show" : "hide", names: names() }, (show ? "Shown again: " : "Hidden from the lists (not deleted): ") + n); state.sel = {}; };
      if (show || (n < 2 && !selUnseen().length)) return go();   // HERESY 3327: one the search hides is asked too
      guarded(tl(n > 1 ? "Hide " + n + " takes from the lists?" : "Hide 1 take from the lists?") + "\n\n" + tl("Nothing is deleted: Hidden on the left shows them again."), tl("Hide them"), names())
        .then(function (ok) { if (ok) go(); });   // HERESY 1473
    });
    $("collExport").addEventListener("click", exportZip);
    $("collTrash").addEventListener("click", function () {
      var n = names(); if (!n.length) return;
      guarded(tl("Move " + n.length + " take" + (n.length > 1 ? "s" : "") + " to the trash?") + "\n\n" + tl("Nothing is deleted: the trash gives them back until it is emptied."),
              tl("To the trash"), n).then(function (ok) {   // HERESY 1473
        if (ok) return api("/trash", { op: "move", names: n });
      }).then(function (d) {
        if (!d) return;
        var said = d.moved.length + " moved to the trash" + (d.locked && d.locked.length ? "; " + d.locked.length + " stayed: their workspace locks its takes" : "");
        if (d.moved.length) undoable(said, untrash(d)); else toast(said, true);
        saidProtected(d);                                  // HERESY 1368
        saidSkipped(d);                                    // HERESY 2130
        state.sel = {};
        if (hooks.refreshLibrary) hooks.refreshLibrary();
        return load();
      }).catch(function (e) { toast(e.message, true); });
    });
    // the trash
    var chosen = function () { return Object.keys(state.tsel).map(function (k) { var p = k.split("/"); return { day: p[0], name: p[1] }; }); };
    $("collTSelAll").addEventListener("click", function () {
      if (state.place === "__trash_art") { artItems().forEach(function (it) { if (!it.frozen) state.asel[artKey(it)] = 1; }); return paint(); }   // HERESY 1337
      tshown().forEach(function (it) { state.tsel[it.day + "/" + it.name] = 1; }); paint();   // HERESY 3273: the shown (a chip's)
    });
    $("collTSelNone").addEventListener("click", function () { state.tsel = {}; state.asel = {}; paint(); });
    $("collRestore").addEventListener("click", function () {
      if (state.place === "__trash_art") return artBinAct("restore");   // HERESY 1337
      var items = chosen(); if (!items.length) return toast("Tick what to give back", true);
      api("/trash", { op: "restore", items: items }).then(function (d) { toast(d.restored.length + " back in the library"); saidSkipped(d); if (hooks.refreshLibrary) hooks.refreshLibrary(); return load().then(loadTrash); })   // HERESY 2130
        .catch(function (e) { toast(e.message, true); });
    });
    $("collEmpty").addEventListener("click", function () {
      if (state.place === "__trash_art") return artBinAct("delete");    // HERESY 1337
      var items = chosen(), all = !items.length;
      if (all && state.tws) { items = tshown().map(function (i) { return { day: i.day, name: i.name }; }); all = false; }   // HERESY 3273: a chip's, not the whole trash
      var n = all ? state.trash.length : items.length;
      if (!n) return;
      ask((all ? "Wipe out the whole trash: " : "Delete for good: ") + n + " take" + (n > 1 ? "s" : "") + ", with everything made from them.\n\nTheir clips and reels from the Videographer go too. This cannot be undone.", { ok: all ? "Wipe out" : "Delete for good", danger: true }).then(function (ok) {
        // HERESY 2130: all is the list shown and counted, sent as it is (items: null wiped whatever lay there when it was answered)
        if (ok) return api("/trash", { op: "empty", items: all ? state.trash.map(function (i) { return { day: i.day, name: i.name }; }) : items }).then(function (d) {
          toast(d.emptied.length + " deleted for good"); saidProtected(d, true); saidSkipped(d); state.tsel = {}; return loadTrash();
        });
      }).catch(function (e) { toast(e.message, true); });
    });
    function trashDaysAsk() {                         // HERESY 1996: the Librarian's trash and Engine → Defaults, one choice
      var days = parseInt(this.value, 10) || 0, sel = this;
      (days ? ask("Empty the trash by itself?\n\nWhatever has lain there more than " + days + " days is deleted for good, every hour from now on. The Videographer's clips and reels stay.", { ok: "Every " + days + " days", danger: true }) : Promise.resolve(true)).then(function (ok) {
        if (!ok) { sel.value = String(state.trashDays === 28 ? 30 : state.trashDays || 0); return; }
        act({ op: "trash-days", days: days }, days ? "The trash empties itself after " + days + " days" : "The trash keeps everything until you empty it");
      });
    }
    $("collTrashDays").addEventListener("change", trashDaysAsk);
    if ($("defTrashDays")) $("defTrashDays").addEventListener("change", trashDaysAsk);
    $("wsCurrent").addEventListener("click", function () { chooseCurrent(); });   // HERESY 1167: the workspace in hand, chosen in a dialog
    paintCurrent();
    state.place = recall(WS_KEY) || "";
    load();
    // HERESY 2158: what the last page sent as it went, held to the lab's own list a few seconds on (a beacon still on its way when this page asked first)
    if (recall(LEFT_KEY)) setTimeout(function () { catalog().then(function (d) { notesLeftCheck(d.takes || []); }, function () { /* asked again at the next load */ }); }, 4000);
    api("/trash").then(function (d) { state.trash = d.items || []; state.trashErr = ""; paintSide(); })
      .catch(function (e) { state.trashErr = (e && e.message) || String(e); paintSide(); });   // HERESY 2130: «?» and why, never a 0 that was not read
    loadArtBin(true);                                    // HERESY 1337: its number in the column
  }

  // HERESY 1042: likes, as SUNO has them (the player sets them)
  // HERESY 1169: a take without a row here (the Creator's take head, another workspace's take) reads what rate() remembered
  function rating(name) { var r = rowOf(name); return r ? r.rating || 0 : rated[name] ? rated[name].v || 0 : 0; }
  // HERESY 1108: many takes rated at once; all of them rated so already: taken back to none
  function rateMany(list, value) {
    var rows = list.map(rowOf).filter(Boolean), all = rows.length && rows.every(function (r) { return r.rating === value; });
    var v = all ? 0 : value, before = rows.map(function (r) { return r.rating; });
    // HERESY 2902: disliked with 🔥 or 💎 among them (linked): one write takes the marks off too; its undo gives each take its own three back (3572: the lab's)
    var link = v < 0 && linked() && list.some(function (n) { return markOf(n, "fire") || markOf(n, "gem"); });
    var prev = link ? list.map(function (n) { return [rating(n), markOf(n, "fire"), markOf(n, "gem")]; }) : null;
    var unmark = function (back) {
      list.forEach(function (n, i) { var x = rowOf(n), f = back ? prev[i][1] : false, g = back ? prev[i][2] : false; hold(n, "fire", f); hold(n, "gem", g); if (x) { x.fire = f; x.gem = g; } paintMarks(n); });
    };
    if (link) unmark(false);
    rows.forEach(function (r) { r.rating = v; });
    if (v < 0 && !showDis() && !state.reveal) list.forEach(function (n) { delete state.sel[n]; });   // 2647: the eye open, they stay, dimmed   // HERESY 1169 · 1239: a dislike sends them out of the lists, so out of the choice
    paint();
    list.forEach(function (n) { remember(n, v); });
    var asked = rateSeq;
    return (link ? marksWrite(list, { rating: v, fire: false, gem: false }, true) : api("/collection", { op: "rate", names: list, value: v, undo: true })).then(function (d) {
      state.rows = d.takes ? fresh(d.takes, asked) : state.rows; paint();
      var said = (v > 0 ? "Liked: " : v < 0 ? "Disliked: " : "Neither liked nor disliked: ") + list.length, back = d.undo ? undoToken(d.undo) : null;   // HERESY 3572: each take's own marks, as the lab had them
      if (back) undoable(said, function () { return back().then(function () { list.forEach(function (n) { paintMarks(n); }); }); }); else toast(said);
      if (state.hooks.libraryChanged) state.hooks.libraryChanged();
    }, function (e) { rows.forEach(function (r, i) { r.rating = before[i]; remember(r.name, before[i]); }); if (link) unmark(true); paint(); toast(e.message, true); });
  }
  function favMany(list) {
    var takes = list.map(hk().findTake).filter(Boolean), on = takes.some(function (t) { return !t.favorite; });
    takes.forEach(function (t) { markFavorite(t.name, on); });
    return Promise.all(takes.map(function (t) { return hk().updateTake(t, { favorite: on }); }))
      .then(function () { toast((on ? "Favourites: " : "Not favourites: ") + takes.length); if (state.hooks.libraryChanged) state.hooks.libraryChanged(); })
      .catch(function (e) { toast(e.message, true); return load(); });
  }
  // HERESY 1368: a take protected never goes to the trash nor is deleted for good; many at once: all protected already, the protection
  // comes off. Undone as it was: only the takes this changed
  function isProtected(name) { var r = rowOf(name); return !!(r && r.protected); }
  function protect(list, on) {
    return act({ op: "protect", names: list, on: !!on }, on ? list.length + " protected: never to the trash, never deleted" : "Protection taken off: " + list.length);
  }
  function protectMany(list) {
    var rows = list.map(rowOf).filter(Boolean);
    return protect(list, !(rows.length && rows.every(function (r) { return r.protected; })));
  }
  function saidProtected(d, bin) {                        // what stayed because it is protected, said apart
    var n = d && d.protected ? d.protected.length : 0;
    if (!n) return;
    toast(bin ? (n === 1 ? "1 protected take stayed in the trash: it is never deleted" : n + " protected takes stayed in the trash: they are never deleted")
              : (n === 1 ? "1 protected take stayed in the library: take its protection off first" : n + " protected takes stayed in the library: take their protection off first"));
  }
  // HERESY 2130 (the audit of 06.11.2026: «0 back in the library»; «Wipe out the whole trash стирает не то, что посчитал диалог»): what the trash did not do,
  // said with the lab's reason, apart from what it did: a take not moved (not in the library, one of its name in today's trash), not given back (a take of
  // its name lives in the library), no longer in the trash, or not deleted (its files held)
  function saidSkipped(d) {
    var say = function (list, head) {
      var by = {};
      // HERESY 2162 (the audit's review of 2130): an item the lab names without a reason gets one the catalogs know, so the toast matches its key whole
      // («{0} not moved to the trash: {1}»); without it the text matched no key and came out half translated («3 not перенесено…»)
      (list || []).forEach(function (x) { var w = (x && x.why) || "the Librarian gave no reason"; by[w] = (by[w] || 0) + 1; });
      Object.keys(by).forEach(function (w) { toast(by[w] + " " + head + ": " + w, true); });
    };
    if (!d) return;
    say(d.missing, "not moved to the trash");
    say(d.skipped, "not given back");
    if (d.absent && d.absent.length) toast(d.absent.length + " no longer in the trash: given back or deleted meanwhile", true);
    say(d.failed, "not deleted");
  }
  function hk() { return state.hooks; }
  function rate(name, value) {
    // HERESY 1107: seen at once, confirmed by the lab; a refusal takes it back (and the caller says why)
    var r = rowOf(name), before = r ? r.rating : 0;
    if (value < 0 && linked() && (markOf(name, "fire") || markOf(name, "gem"))) {   // HERESY 2902: 👎 takes 🔥 and 💎 off with the like, one write
      if (!showDis() && !state.reveal) toast("“" + (r ? r.title : name) + "” disliked: it leaves the lists; nothing is deleted (the 👎 filter shows it)");
      return linkedWrite(name, { rating: -1, fire: false, gem: false });
    }
    if (r) { r.rating = value; paint(); }
    if (value < 0 && !showDis() && !state.reveal) {      // HERESY 1167: it leaves the lists; said where it went (2647: the eye open, it stays, dimmed)
      toast("“" + (r ? r.title : name) + "” disliked: it leaves the lists; nothing is deleted (the 👎 filter shows it)");
    }
    var told = function () { if (state.hooks.libraryChanged) state.hooks.libraryChanged(); };   // HERESY 1167: the column too
    remember(name, value);
    var asked = rateSeq;
    told();
    return api("/collection", { op: "rate", names: [name], value: value }).then(function (d) {
      state.rows = d.takes ? fresh(d.takes, asked) : state.rows; paint(); told();
      return value;
    }, function (e) { remember(name, before); if (r) { r.rating = before; paint(); told(); } throw e; });
  }

  // ---- HERESY 1046: the take without leaving the Librarian: a hover peek (400 ms) and a sheet on click
  var reqCache = {}, peekTimer = 0, peekHide = 0, peekFor = "";
  function requestOf(name) {
    if (reqCache[name]) return Promise.resolve(reqCache[name]);
    var t = state.hooks.findTake(name);
    if (!t) return Promise.reject(new Error("not in the library"));
    return state.hooks.getRequest(t).then(function (r) { reqCache[name] = r; return r; });
  }
  // HERESY 2011 (the audit of 02.11.2026, P1): every lookup by name was a pass over the whole Library, several for each card (650 ms a paint of
  // 3133 takes); one Map, made again whenever state.rows is replaced (it is never changed in place), and the first row of a name kept, as filter's [0]
  var BY_NAME = null, BY_NAME_OF = null;
  function rowOf(name) {
    if (BY_NAME_OF !== state.rows) {
      BY_NAME = new Map();
      state.rows.forEach(function (r) { if (!BY_NAME.has(r.name)) BY_NAME.set(r.name, r); });
      BY_NAME_OF = state.rows;
    }
    return BY_NAME.get(name);
  }
  // HERESY 1473 (Viktor 15.10.2026: «Сторожа на все удаления, перемещения и т.п. По максимуму. Лучше семь раз спросить, чем за один
  // всё проебать»): where a mass action reaches, said before it goes; a second question when it reaches past the place you stand in
  function tl(s) { return window.RuachI18n ? window.RuachI18n.t(s) : s; }
  // HERESY 2165: at = { place, shown } when another view asks (the Creator's Takes column: its workspace, "" for every one, and the names it shows),
  // so «You stand in …» and «not shown» speak of that view and not of the Librarian's place; without it, the Librarian's place as before
  function reach(list, own, at, home) {               // home (HERESY 2941): a move out of every other reaches only its realm's workspaces, its links stay
    var byWs = {}, none = 0, gems = 0, seen = {}, place = at ? String(at.place || "") : state.place;
    if (at) (at.shown || []).forEach(function (n) { seen[n] = 1; }); else shown().forEach(function (r) { seen[r.name] = 1; });
    list.forEach(function (name) {
      var r = rowOf(name), tops = {};
      if (!r) return;
      if (noWs(r)) none++;                           // HERESY 2941
      r.workspaces.forEach(function (w) { if (!home || !realmsOn() || wsRealm(w) === rowRealm(r)) tops[w.split(SEP)[0]] = 1; });
      Object.keys(tops).forEach(function (w) { byWs[w] = (byWs[w] || 0) + 1; });
      if (Object.keys(tops).some(function (w) { return w.indexOf("\ud83d\udc8e") === 0; })) gems++;
    });
    var here = place && place.charAt(0) !== "_" ? place.split(SEP)[0] : "";
    var wss = Object.keys(byWs).sort(function (a, b) { return byWs[b] - byWs[a]; });
    var unseenL = list.filter(function (x) { return !seen[x]; }), unseen = unseenL.length, foreign = own ? [] : wss.filter(function (w) { return w !== here; });
    // HERESY 3327: the checked the Librarian's search keeps out of sight (an empty search would show them) said as that, apart from those of another view
    var bySearch = 0;
    if (!at && unseen && /\S/.test(state.q || "")) { var open = {}; shown("").forEach(function (r) { open[r.name] = 1; }); bySearch = unseenL.filter(function (x) { return open[x]; }).length; }
    return { n: list.length, byWs: byWs, wss: wss, none: none, gems: gems, here: here, unseen: unseen, bySearch: bySearch, foreign: foreign, place: place, column: !!at,
             risky: !here || foreign.length > 0 || gems > 0 || list.length > 50 || unseen > 0 };
  }
  // HERESY 3327: how many of the checked the Librarian's search hides, said in the questions (HERESY 3330: one of them «is», and «it»)
  function searchHid(n) {
    return n === 1 ? "1 of them is hidden by the search: checked under another one, this reaches it too."
                   : n + " of them are hidden by the search: checked under another one, this reaches them too.";
  }
  function reachText(R) {
    var L = [!R.place ? tl("You stand in All Workspaces: this reaches every workspace.")
      : R.here ? tl("You stand in \u201c" + R.place + "\u201d.") : tl("You stand in a view across workspaces.")];
    if (R.wss.length) {
      L.push(tl("They are in:"));
      R.wss.slice(0, 8).forEach(function (w) { L.push("\u00b7 " + w + ": " + R.byWs[w]); });
      if (R.wss.length > 8) L.push(tl("\u00b7 and " + (R.wss.length - 8) + " more workspaces"));
    }
    if (R.none) L.push(tl("\u00b7 in no workspace: " + R.none));
    if (R.gems) L.push(tl(R.gems + " of them sit in published \ud83d\udc8e sets."));
    if (R.bySearch) L.push(tl(searchHid(R.bySearch)));   // HERESY 3327
    if (R.unseen > (R.bySearch || 0)) L.push(R.column ? tl(R.unseen + " of them are not shown in the column: its search or filters leave them out.")
                                  : tl((R.unseen - (R.bySearch || 0)) + " of them are not shown here: picked in another view."));
    return L.join("\n");
  }
  function guarded(first, ok, list, own, at) {      // own: the action touches only the place you stand in (a take-out); at: another view's place (2165)
    var R = reach(list, own, at);
    return ask(first + "\n\n" + reachText(R), { ok: ok, danger: true }).then(function (yes) {
      if (!yes || !R.risky) return yes;
      return ask(tl("Once more: " + R.n + " takes, from " + Math.max(1, R.wss.length) + " workspaces. Sure?") + "\n\n" +
        tl("Better to ask seven times than to lose them all at once."), { ok: tl("Yes, all " + R.n), danger: true });
    });
  }
  // HERESY 1155 (Viktor: \u00ab\u0422\u0443\u043b\u0442\u0438\u043f \u043f\u043e\u043a\u0440\u044b\u0432\u0430\u0435\u0442 \u043f\u0435\u0440\u0432\u044b\u0439 \u0440\u044f\u0434 \u043a\u0430\u0440\u0442\u043e\u0447\u0435\u043a\u2026 \u0434\u0430\u0432\u0430\u0439 \u043c\u0435\u043d\u044c\u0448\u0435 \u0435\u0433\u043e \u043f\u043e \u0432\u044b\u0441\u043e\u0442\u0435\u00bb): the peek's words without
  // empty lines, a run of bare section tags on one line ([Intro] [Verse] [Chorus]: an instrumental's whole text)
  function lyricsTight(text, lines) {
    var out = [];
    String(text || "").split("\n").forEach(function (l) {
      l = l.trim();
      if (!l) return;
      var tag = /^\[[^\]]*\]$/.test(l), last = out.length ? out[out.length - 1] : null;
      if (tag && last && last.tag) last.text += " " + l; else out.push({ text: l, tag: tag });
    });
    var head = out.slice(0, lines).map(function (o) { return o.text; }).join("\n");
    return out.length > lines ? head + "\n\u2026" : head;
  }
  function showPeek(card) {
    var name = card.dataset.name, r = rowOf(name);
    if (!r) return;
    peekFor = name;
    requestOf(name).then(function (req) {
      if (peekFor !== name) return;
      var box = $("collPeek"), style = String(req.style || "");
      box.innerHTML = '<div class="peek-title">' + esc(r.title) + '</div><div class="coll-meta"><span>' + esc(state.hooks.ago(r.created, r.name)) + "</span>" +
        (r.seconds ? " \u00b7 <span>" + state.hooks.clock(r.seconds) + "</span>" : "") + (req.cot ? " \u00b7 <span>" + esc(cotWord(req.cot)) + "</span>" : "") + "</div>" +
        (style ? '<div class="peek-cap">Style</div><div class="peek-style">' + esc(style) + "</div>" : "") +   // HERESY 1167: whole (three lines until hovered)
        (req.lyrics ? '<div class="peek-cap">Lyrics</div><pre class="peek-lyrics">' + esc(lyricsTight(req.lyrics, 6)) + "</pre>" +
          '<pre class="peek-lyrics-full">' + esc(String(req.lyrics).trim().slice(0, 6000)) + "</pre>" : "") +   // HERESY 1167: whole, when hovered
        (r.note ? '<div class="peek-cap">Note</div><div class="peek-note">' + esc(r.note) + "</div>" : "");
      // HERESY 1151 (Viktor: «попап тултип при наведении на карточку перенести в фиксированный правый верхний угол? Так
      // никому мешать не будет»): the window's top right corner. HERESY 1155 (Viktor: «тултип смести прямо поверх бара,
      // он же временный… меньше по высоте»): over the bar itself, and no lower than where the cards begin
      var grid = $("collGrid"), sc = scrollerOf(grid), top = 8;
      var floor = Math.max(grid.getBoundingClientRect().top, sc === document.scrollingElement || sc === document.documentElement ? 0 : sc.getBoundingClientRect().top);
      box.style.left = "auto";
      box.style.right = "16px";
      box.style.top = top + "px";
      box.style.maxHeight = Math.round(Math.max(170, floor - 8 - top)) + "px";
      box.hidden = false;
    }).catch(function () {});
  }
  function hidePeek() { clearTimeout(peekTimer); clearTimeout(peekHide); peekFor = ""; if ($("collPeek")) $("collPeek").hidden = true; }
  // HERESY 1155: artwork drawn meanwhile (a batch, the API, another browser) put on the cards shown, in place: nothing
  // else repainted, so a rename being typed or a rubber band being drawn is left alone
  function paintArts() {
    if (!window.HeresyArt) return;
    Array.prototype.forEach.call($("collGrid").querySelectorAll(".coll-card[data-name]"), function (card) {
      var name = card.dataset.name, art = window.HeresyArt.url(name), b = card.querySelector(".coll-art");
      card.classList.toggle("has-art", !!art);
      if (!art) { if (b) b.remove(); return; }
      if (!b) {
        b = document.createElement("button");
        b.type = "button"; b.className = "coll-art"; b.dataset.art = name;
        b.dataset.tip = "The artwork: see it whole"; b.setAttribute("aria-label", "The artwork");
        card.insertBefore(b, card.querySelector(".coll-acts"));
      }
      b.style.backgroundImage = 'url("' + art + '")';
    });
  }

  var sheetName = "";
  function openSheet(name) {
    hidePeek();
    var r = rowOf(name);
    if (!r) return;
    if (sheetName && sheetName !== name) noteFlush(sheetName);   // HERESY 2128: another take's sheet: the note typed in this one goes now
    sheetName = name;
    requestOf(name).then(function (req) { if (sheetName === name) paintSheet(rowOf(name) || r, req); })
      .catch(function (e) { if (sheetName === name) paintSheet(rowOf(name) || r, {}); toast(e.message, true); });
  }
  // HERESY 2128 (the audit of 06.11.2026): the same take's sheet painted again (a 👍, a ⭐, a rename answered) gets its head and its workspaces anew, and its
  // note stays as it stands while it is typed in or waits to be saved: the whole sheet made anew put the old note back, out of focus, and the next key
  // wrote that old note over the new one
  function paintSheet(r, req) {
    var body = $("collSheetBody"), ta = $("sheetNote");
    if (ta && body.dataset.sheetFor === r.name && !$("collSheet").hidden) {
      var head = body.querySelector(".sheet-head"), was = body.querySelector(".sheet-head + .coll-badges");
      if (was) was.remove();
      if (head) {
        var x = head.querySelector(".hd-x");                // HERESY 2909c: the ✕ the head holds since 2909 goes on into the head drawn anew
        head.insertAdjacentHTML("afterend", sheetBadges(r)); head.outerHTML = sheetHead(r, req);
        var nh = body.querySelector(".sheet-head");
        if (x && nh && !nh.querySelector(".hd-x")) nh.appendChild(x);
      }
      if (document.activeElement !== ta && !notePend[r.name]) ta.value = r.note || "";
      return;
    }
    body.dataset.sheetFor = r.name;
    body.innerHTML = sheetHead(r, req) + sheetBadges(r) +
      '<div class="sheet-cols"><div><div class="peek-cap">Style</div><pre class="sheet-text">' + esc(req.style || "") + "</pre></div>" +
      '<div><div class="peek-cap">Lyrics</div><pre class="sheet-text sheet-lyrics">' + esc(req.lyrics || "") + "</pre></div></div>" +
      '<label class="field"><span class="label">Note <em id="sheetNoteState"></em></span><textarea id="sheetNote" rows="3" maxlength="6000"' +
        (r.frozen ? ' readonly aria-readonly="true" data-tip="' + esc(NOTE_ICE) + '"' : "") + ">" + esc(r.note || "") + "</textarea></label>" +   // HERESY 2128
      '<div class="dv-actions sheet-acts"><button type="button" class="btn ghost small" data-sheet-go="create">Open in the Musician</button>' +
      '<button type="button" class="btn ghost small" data-sheet-go="post">Open in the Refiner</button><span class="spacer"></span>' +
      '<button type="button" class="btn ghost small" data-sheet-close="1">Close</button></div>';
    var p = notePend[r.name];
    if (r.frozen) $("sheetNoteState").textContent = "frozen: read only";   // HERESY 2128: the field read only, its tip says why
    else if (p) $("sheetNoteState").textContent = "…";     // still on its way from before
    $("collSheet").hidden = false;
  }
  function sheetBadges(r) { return r.workspaces.length ? '<div class="coll-badges">' + r.workspaces.map(function (w) { return wsBadge(w); }).join("") + "</div>" : ""; }
  function sheetHead(r, req) {
    var now = state.hooks.playing(), mine = now.name === r.name && now.playing;
    return '<div class="sheet-head"><button type="button" class="coll-play' + (mine ? " is-playing" : "") + '" data-sheet-play="1">' + cardGlyph(mine) + "</button>" +   // HERESY 2872: as the card's
      '<div><div class="sheet-title"><span class="coll-title-text" data-sheet-ren="1" title="Click to rename">' + esc(r.title) + '</span></div><div class="coll-meta"><span>' + esc(state.hooks.ago(r.created, r.name)) + "</span>" +
      (r.seconds ? " \u00b7 <span>" + state.hooks.clock(r.seconds) + "</span>" : "") + (req.cot ? " \u00b7 <span>" + esc(cotWord(req.cot)) + "</span>" : "") + " \u00b7 <span>" + esc(KINDS[r.kind] || r.kind) + "</span>" +
      (r.derived.length ? " \u00b7 <span>made from it: " + esc(r.derived.join(", ")) + "</span>" : "") + "</div></div>" +
      '<span class="pb-rate"><button type="button" class="pb-btn" data-sheet-rate="1" aria-pressed="' + (r.rating > 0) + '">' + ico("like") + '</button>' +
      markBtns(r.name, "pb-btn") +                     // HERESY 1802
      '<button type="button" class="pb-btn" data-sheet-rate="-1" aria-pressed="' + (r.rating < 0) + '">' + ico("dislike") + '</button>' +
      '<button type="button" class="pb-btn" id="sheetFav" aria-pressed="' + r.favorite + '" >' + ico("star") + "</button></span></div>";
  }
  function closeSheet() { if (sheetName) noteFlush(sheetName); if ($("collSheet")) $("collSheet").hidden = true; sheetName = ""; }   // HERESY 2128: its note goes at once

  // the play buttons follow the player (called on play, pause, end, a new take)
  function paintPlaying() {
    var now = state.hooks && state.hooks.playing ? state.hooks.playing() : {};
    if ($("collPins") && !$("collPins").hidden && state.loaded) paintPins();   // HERESY 1103
    plPlaying(now);                                   // HERESY 1731
    var sp = document.querySelector("[data-sheet-play]");
    if (sp && sheetName) { var on0 = now.name === sheetName && now.playing; sp.innerHTML = cardGlyph(on0); sp.classList.toggle("is-playing", on0); }   // HERESY 2872
    Array.prototype.forEach.call(document.querySelectorAll("#collGrid .coll-card[data-name]"), function (card) {
      var mine = card.dataset.name === now.name, b = card.querySelector(".coll-play");
      card.classList.toggle("is-current", mine);
      card.classList.toggle("is-sounding", mine && !!now.playing);   // HERESY 1058: a pulse under the card that sounds
      if (!b) return;
      var on = mine && now.playing;
      b.classList.toggle("is-playing", on);
      b.innerHTML = cardGlyph(on);                     // HERESY 2872: the player's own glyphs
      b.setAttribute("aria-label", on ? "Pause" : "Play");
    });
  }

  // HERESY 1802 (Viktor 27.10.2026: «Давай в воркспейсы и их подкатегории прикрутим Notes, и будем выводить их как тултипы. Больше места для
  // заметок»): a workspace's or a section's note, the tip of its name in the column (its name underlined with dots); 600 characters, empty takes it off
  // HERESY 2404 (Viktor 11.11.2026: «Не жалко»): 1200 characters, every note of the Studio's alike (lab/collection.py NOTE_MAX); 2438 (12.11.2026:
  // «Скрипты свидетельств обрезаны в заметках. Поднимай лимит до 6000 знаков»): 6000, a take's own note too (TAKE_NOTE_MAX)
  var NOTE_MAX = 6000;
  function wsNote(w) {
    if (!window.HeresyDialog) return;
    var had = (state.wsNotes || {})[w] || "";
    window.HeresyDialog.prompt("A note on “" + w + "”\n\nShown when the pointer rests on its name; 6000 characters at most.\nEmpty removes it.", had,
      { area: true, rows: 6, max: NOTE_MAX, ok: "Keep" }).then(function (t) {
      if (t == null) return;
      t = String(t).trim();
      if (t === had) return;
      act({ op: "ws-note", workspace: w, text: t }, t ? "Note kept on “" + w + "”" : "Note taken off “" + w + "”", true);
    });
  }
  function wsTip(w) {
    var n = (state.wsNotes || {})[w];
    return n ? 'data-note-tip="' + esc(n.length > NOTE_MAX ? n.slice(0, NOTE_MAX - 1) + "…" : n) + '" data-has-note="1" ' : "";
  }

  // HERESY 2844 (Viktor 18.11.2026: «Тултип с заметкой по пространству перекрывает всё… прямо справа возле мыши, высоту макс 500px, ширину
  // макс 600px, прокрутка внутри тултипа, 600ms задержка исчезновения при движении мыши. Если мышь поверх тултипа, ESC прячет его. Размер
  // текста заметки на 2pt крупнее»): a workspace's note gets its own tip, right beside the pointer, never over the workspace column; it shows
  // after the page's 400 ms rest, stays while the pointer is on it (so a long note scrolls), goes 600 ms after the pointer leaves, and Esc
  // hides it while the pointer is on it
  var NT = { el: null, on: null, show: 0, hide: 0, x: 0, y: 0 };
  function ntHide() { clearTimeout(NT.show); clearTimeout(NT.hide); if (NT.el) NT.el.classList.remove("is-on"); NT.on = null; }
  function ntLater() { clearTimeout(NT.hide); NT.hide = setTimeout(ntHide, 600); }
  function ntShow(t) {
    if (document.documentElement.classList.contains("no-tips") || !t.isConnected) return;   // Engine → Defaults → Hints, as every tip
    if (!NT.el) {
      NT.el = document.createElement("div");
      NT.el.className = "tip ws-note-tip";
      NT.el.setAttribute("role", "tooltip");
      NT.el.addEventListener("mouseenter", function () { clearTimeout(NT.hide); });
      NT.el.addEventListener("mouseleave", ntLater);
      document.body.appendChild(NT.el);
    }
    clearTimeout(NT.hide);
    NT.el.textContent = t.getAttribute("data-note-tip");
    NT.el.scrollTop = 0;
    NT.el.classList.add("is-on");
    var w = NT.el.offsetWidth, h = NT.el.offsetHeight;
    // HERESY 2850 (Viktor 18.11.2026: «не прижимать к указателю мыши, а стабильно к разделителю фреймов, но на 10–15 пунктов на сторону списка
    // пространств»): standing at the divider of the workspaces' column, 12 px into it, level with the row; by the pointer only outside that column
    var side = t.closest ? t.closest("#collSide") : null, row = t.getBoundingClientRect(), left, top;
    if (side) { left = side.getBoundingClientRect().right - 12; top = row.top - 4; }
    else { left = NT.x + 16; top = NT.y - 12; }
    NT.el.style.left = Math.max(8, Math.min(left, window.innerWidth - w - 8)) + "px";
    NT.el.style.top = Math.max(8, Math.min(top, window.innerHeight - h - 8)) + "px";
    NT.on = t;
  }
  document.addEventListener("mousemove", function (e) { NT.x = e.clientX; NT.y = e.clientY; }, { passive: true });
  document.addEventListener("mouseover", function (e) {
    var t = e.target && e.target.closest ? e.target.closest("[data-note-tip]") : null;
    if (!t) return;
    if (NT.on === t) { clearTimeout(NT.hide); return; }
    clearTimeout(NT.show);
    NT.show = setTimeout(function () { ntShow(t); }, 400);
  });
  document.addEventListener("mouseout", function (e) {
    var t = e.target && e.target.closest ? e.target.closest("[data-note-tip]") : null;
    if (!t || (e.relatedTarget && t.contains(e.relatedTarget))) return;
    clearTimeout(NT.show);
    if (NT.on) ntLater();
  });
  RuachEsc.on(function () { return NT.on && NT.el && NT.el.matches(":hover"); }, ntHide, { over: true, id: "note" });

  // HERESY 2042: a whole workspace into the playlist, one entry, after a question (a slip of the hand would pour hundreds of takes in)
  function plWsItem(w, n) {
    if (!w || w.charAt(0) === "_" || !n) return null;
    var inPl = (state.playlist || []).indexOf(PL_WS + w) >= 0;
    var go = function (where) {
      window.HeresyDialog.confirm(tr("The whole workspace “{0}” into the playlist?").replace("{0}", w) + "\n\n" +
        tr("Its {0} takes, its sections with it, play as one item; × takes it out whole, the takes stay where they are.").replace("{0}", n), { ok: tr("Into the playlist") })
        .then(function (yes) { if (yes) plOp({ op: "playlist-add", workspace: w, names: [], where: where }, tr("Into the playlist, whole: “{0}”").replace("{0}", w)); });
    };
    return { icon: "\u2630", label: inPl ? "In the playlist, whole" : "Add to playlist, whole", hint: n + "", items: [
      { label: "First", action: function () { go("first"); } }, { label: "Last", action: function () { go("last"); } },
      { label: "Random", hint: "anywhere in it", action: function () { go("random"); } }].concat(plWsAlbums(w, n)) };
  }
  // HERESY 2058 (the audit of 04.11.2026: «a whole workspace can go only into the root»): into an album too, one item there as in the root, after the same
  // question; a new album made with it
  function plWsAlbums(w, n) {
    var into = function (al) {
      window.HeresyDialog.confirm(tr("The whole workspace “{0}” into the album “{1}”?").replace("{0}", w).replace("{1}", al) + "\n\n" +
        tr("Its {0} takes, its sections with it, play as one item; × takes it out whole, the takes stay where they are.").replace("{0}", n), { ok: tr("Into the album") })
        .then(function (yes) { if (yes) plOp({ op: "album-add", album: al, names: [PL_WS + w], where: "last" }, tr("Into the album “{0}”, whole: “{1}”").replace("{0}", al).replace("{1}", w)); });
    };
    var made = function () {
      askName(tr("A new album") + "\n\n" + tr("The whole workspace “{0}” goes into it as one item.").replace("{0}", w), "", { ok: "Make it", placeholder: "its name", max: 60 }).then(function (a) {
        a = String(a || "").trim();
        if (a) plOp({ op: "album-create", album: a, names: [PL_WS + w] }, tr("Album “{0}” made").replace("{0}", a));
      });
    };
    return [{ sep: true }].concat((state.albums || []).map(function (a) { return { label: "▣ " + a.name, raw: true, action: function () { into(a.name); } }; }))
      .concat([{ label: "New album…", action: made }]);
  }

  // HERESY 2058 (Viktor 03.11.2026: «Нужна команда "Отобразить все скрытые"»): the hidden takes of a place shown again, one command wherever there are any:
  // a workspace's ⋯ (2046), an archived or a frozen one's, and the ⋯ (or a right click) of All Workspaces, Not in a workspace and Hidden. A take frozen
  // with its workspace stays as it is (the lab refuses to change it)
  // HERESY 2074 (Viktor 05.11.2026: «Давай, быстрецом гоним всё до и для среза 2.0.6»): the lists' dislike test (shown()): a disliked take is left out while the
  // Engine hides the disliked, the eye is off and no filter asks for the disliked. Hidden's ⋯ and Hidden's own number take it too (2058b)
  function disOutOfList(r) { return r.rating < 0 && !showDis() && !state.reveal && !(state.kinds.__disliked && (state.logic || "and") !== "nor"); }
  function hiddenOf(place) {
    return state.rows.filter(function (r) {
      if (!r.hidden) return false;
      if (!iceAt(r, place)) return false;            // HERESY 2058b: what the place's list shows, no more (Hidden holds no archived take)
      if (place === "") return !r.frozen && !r.archived;
      if (place === "__none") return noWs(r);       // HERESY 2941
      if (place === "__hidden") return !disOutOfList(r);   // HERESY 2074: nor a disliked take the list leaves out, so the menu sends and counts what it shows
      return inTree(r, place);
    });
  }
  // HERESY 2089b (Viktor 05.11.2026: «в контекстное меню пространства, если есть скрытые треки, динамически добавлять опцию вернуть из скрытых. Я это дал тебе
  // в заказе вчера, но так и не сделано»): the count in the item's name, as the tree's tip counts the hidden by hand; the disliked a workspace's list leaves
  // out (the tree counts them hidden too) said beside it: the eye shows them, their dislike stays the user's own (this command never undoes it); with none
  // hidden by hand but some disliked, the item stands muted and says so. It acts on that place's takes hidden by hand alone, as before
  function showHiddenItem(place) {
    var all = hiddenOf(place), go = all.filter(function (r) { return !r.frozen; }).map(function (r) { return r.name; }), ice = all.length - go.length;
    var dis = place && place.charAt(0) !== "_" ? state.rows.filter(function (r) { return !r.hidden && r.rating < 0 && !showDis() && iceAt(r, place) && inTree(r, place); }).length : 0;
    var disSay = dis ? dis + " disliked stay out: the eye shows them" : "";
    if (!all.length) return dis ? { icon: "👁", label: "Show the hidden again", muted: true, hint: disSay } : null;
    if (!go.length) return { icon: "👁", label: "Show the hidden again", muted: true, hint: "Frozen with their workspace: unfreeze it first" };
    return { icon: "👁", label: "Show the hidden again (" + go.length + ")", hint: (ice ? tr("{0} frozen stay hidden").replace("{0}", ice) : "") + (ice && dis ? " · " : "") + disSay, action: function () {
      act({ op: "show", names: go }, "Shown again: " + go.length);
    } };
  }
  function sysMenu(place, x, y) {
    if (!window.HeresyMenu) return;
    var label = { "": "All Workspaces", __none: "Not in a workspace", __hidden: "Hidden" }[place] || "";
    window.HeresyMenu.open(x, y, [{ head: tr(label) }, showHiddenItem(place) || { icon: "👁", label: "Show the hidden again", muted: true, hint: "Nothing hidden here" }]);
  }

  // ---- HERESY 1050: a workspace renamed or deleted (three ways)
  function wsMenu(w, x, y) {
    if (!window.HeresyMenu) return;
    var n = state.rows.filter(function (r) { return inTree(r, w); }).length;
    if (archivedWs(w)) {                           // HERESY 2049: archived: opened, brought back, a note, or sent to the trash with its takes
      var root = archRoot(w);
      return window.HeresyMenu.open(x, y, [
        { head: w + " \u00b7 " + n + " take" + (n === 1 ? "" : "s") },
        { icon: "\u25a6", label: "Open", action: function () { openPlace(w); paint(); } },
        { icon: "\u21ba", label: "Bring it back", hint: root !== w ? "\u201c" + root + "\u201d with its sections" : "", action: function () {
          act({ op: "archive", workspace: root, on: false }, "Back from the archive: \u201c" + root + "\u201d", true);
        } },
        { icon: "✎", label: "Note…", hint: (state.wsNotes || {})[w] ? "✓" : "", action: function () { wsNote(w); } },
        showHiddenItem(w),                             // HERESY 2058: its hidden shown again, here too
        { sep: true },
        { icon: "\ud83d\uddd1", label: "Send to the trash\u2026", danger: true, muted: !!delStop(w), hint: delStop(w) || "with its takes", action: function () { deleteWs(w, "trash"); } }   // HERESY 2130
      ].filter(Boolean));
    }
    if (frozenWs(w)) {                             // HERESY 1166: frozen, it is opened or thawed, nothing else
      var own = (state.frozen || []).indexOf(w) >= 0, by = (state.frozen || []).filter(function (f) { return w.indexOf(f + SEP) === 0; })[0];
      return window.HeresyMenu.open(x, y, [
        { head: w + " \u00b7 " + n + " take" + (n === 1 ? "" : "s") },
        { icon: "\u25a6", label: "Open", action: function () { openPlace(w); paint(); } },
        { icon: "✎", label: "Note…", hint: (state.wsNotes || {})[w] ? "✓" : "", action: function () { wsNote(w); } },   // HERESY 1802
        plWsItem(w, n),                                // HERESY 2042: a frozen one is listened to most
        showHiddenItem(w),                             // HERESY 2058: what of it is not frozen with it (a take frozen with it stays hidden)
        { sep: true },
        own ? { icon: "\u2600", label: "Unfreeze", action: function () { act({ op: "freeze", workspace: w, on: false }, "Unfrozen: \u201c" + w + "\u201d", true); } }
            : { icon: "\u2744", label: "Frozen with \u201c" + by + "\u201d", hint: "unfreeze it to act on this one", disabled: true }
      ].filter(Boolean));
    }
    window.HeresyMenu.open(x, y, [
      { head: w + " \u00b7 " + n + " take" + (n === 1 ? "" : "s") },
      { icon: "\u25a6", label: "Open", action: function () { openPlace(w); paint(); } },
      { icon: "\u2193", label: "New takes land here", checked: current() === w, action: function () { store(WS_KEY, current() === w ? "" : w); paintCurrent(); state.hooks.libraryChanged && state.hooks.libraryChanged(); } },
      plWsItem(w, n),                                  // HERESY 2042
      showHiddenItem(w),                               // HERESY 2046 (Viktor: «Нужна команда "Отобразить все скрытые"»): its hidden, sections too; 2058: one helper, a frozen section's stay
      { sep: true },
      // HERESY 1161: a section inside it, two levels below a workspace at most
      wsParts(w).length < DEPTH ? { icon: "+", label: "New section\u2026", hint: "inside \u201c" + wsLeaf(w) + "\u201d", action: function () {
        askWs("A new section of \u201c" + w + "\u201d", "", "", { ok: "Make it", placeholder: "its name", max: WS_PART, section: true }).then(function (v) {   // HERESY 2919
          var name = String((v && v.name) || "").trim();   // HERESY 2462: a / is refused in the dialog, never taken out quietly
          if (name) act(Object.assign({ op: "ws-create", workspace: w + SEP + name }, v.emoji ? { emoji: v.emoji } : {}), "Section \u201c" + name + "\u201d made in \u201c" + w + "\u201d");
        });
      } } : null,
      { icon: "Aa", label: "Rename\u2026", action: function () { renameWs(w); } },
      (function () {                                   // HERESY 2919: the emoji alone
        var e = wsEm(w);
        return { icon: e.em || "☺", label: "Emoji\u2026", disabled: !!e.sys, hint: e.sys ? tr("{0} holds the emoji's place: one of the Studio's own marks (a 💎 set, a 🙈 blind set), kept in the name").replace("{0}", e.em) : "The emoji before its name",
                 action: function () { emojiWs(w, [].filter.call(document.querySelectorAll("#collSide [data-place]"), function (b) { return b.dataset.place === w; })[0]); } };
      })(),
      { icon: "✎", label: "Note…", hint: (state.wsNotes || {})[w] ? "✓" : "", action: function () { wsNote(w); } },   // HERESY 1802
      { icon: "↳", label: "Move into…", action: function () { moveWs(w); } },   // HERESY 1808
      { sep: true },                                   // HERESY 1070: the safety catches
      { icon: "\ud83d\uddc4", label: "Archive\u2026", hint: "out of the tree, kept whole", action: function () { archiveWs(w); } },   // HERESY 2049
      { icon: "\u2744", label: "Freeze\u2026", hint: "heard, never changed", action: function () { freezeWs(w); } },   // HERESY 1166
      (function () {                                   // HERESY 1874: blind listening, its sections with it
        var own = (state.blind || []).indexOf(w) >= 0, by = !own && blindWs(w);
        return by ? { icon: "\ud83e\udee3", label: "Blind listening", hint: "with its parent", disabled: true }   // HERESY 2043: 🫣
          : { icon: "\ud83e\udee3", label: own ? "Lift the blindness" : "Blind listening", hint: own ? "" : "what made its takes hidden", checked: own,
              action: function () { act({ op: "blind", workspace: w, on: !own }, (own ? "Seen again: \u201c" : "Blind: \u201c") + w + "\u201d", true); } };
      })(),
      lockItem(w, "workspace", "Workspace Deletion"),
      lockItem(w, "tracks", "Tracks Deletion"),
      { sep: true },
      { icon: "\ud83d\uddd1", label: "Delete\u2026", danger: true, muted: !!delStop(w), hint: delStop(w), action: function () { deleteWs(w); } }   // HERESY 2130
    ].filter(Boolean));
  }
  function archiveWs(w) {                          // HERESY 2049
    ask(tr("Archive “{0}”?").replace("{0}", w) + "\n\n" + tr("It leaves the tree for Archived (under Out of sight), its sections with it, whole with its takes: they leave All Workspaces and the search, and no new take lands in it. Its ⋯ there brings it back, or sends it to the trash."),
        { ok: "Archive" }).then(function (yes) {
      if (!yes) return;
      act({ op: "archive", workspace: w, on: true }, "Archived: \u201c" + w + "\u201d", true);
    });
  }
  function freezeWs(w) {                           // HERESY 1166
    ask("Freeze \u201c" + w + "\u201d?\n\nIts takes stay as they are: they are heard and read, never changed, moved or thrown away, " +
        "and they leave All Workspaces and the search (a take also in a workspace that is not frozen stays there). The workspace " +
        "greys out; Unfreeze in its \u22ef menu brings everything back.", { ok: "Freeze" }).then(function (yes) {
      if (!yes) return;
      state.sel = {};
      act({ op: "freeze", workspace: w, on: true }, "Frozen: \u201c" + w + "\u201d", true);
    });
  }
  function isLocked(w, what) { return !!((state.locks || {})[w] || {})[what]; }
  // HERESY 2130 (the audit of 06.11.2026: «сначала корзина, потом отказ»): what keeps a workspace from going, as the lab sees it: a lock against deletion on it
  // or on any of its sections, or a section frozen; said before anything moves (the takes went to the trash, and then the lab refused the workspace)
  function delStop(w) {
    var fam = state.ws.filter(function (x) { return x === w || x.indexOf(w + SEP) === 0; });
    var lk = fam.filter(function (x) { return isLocked(x, "workspace"); })[0];
    if (lk) return lk === w ? "locked" : tr("its section \u201c{0}\u201d is locked").replace("{0}", wsLeaf(lk));
    var ice = fam.filter(function (x) { return frozenWs(x); })[0];
    return ice ? tr("its section \u201c{0}\u201d is frozen").replace("{0}", wsLeaf(ice)) : "";
  }
  function lockItem(w, what, label) {
    var on = isLocked(w, what);
    return { icon: on ? "\ud83d\udd13" : "\ud83d\udd12", label: (on ? "Unlock " : "Lock ") + label, action: function () {
      act({ op: "lock", workspace: w, what: what, on: !on }, (on ? "Unlocked: " : "Locked: ") + label.toLowerCase() + " of \u201c" + w + "\u201d").then(function () { paint(); });
    } };
  }
  // a take no deletion may reach: it is in a workspace under a lock of either kind, its own or that of a workspace it is a section of
  // (HERESY 2011: the lab's rule since 1473, collection.locked_takes, which the engine keeps now as well; a lock on the tracks of the workspace
  // itself alone let the 💎 sets, locked as workspaces, through to «Delete for good»)
  function takeLocked(name) {
    var r = rowOf(name);
    return !!r && r.workspaces.some(function (w) {
      var parts = w.split(SEP);
      return parts.some(function (x, i) { var p = parts.slice(0, i + 1).join(SEP); return isLocked(p, "tracks") || isLocked(p, "workspace"); });
    });
  }
  // the place on the left and the workspace in hand follow it. HERESY 2130 (the audit of 06.11.2026): a section of it open or in hand follows too, by its
  // prefix when renamed («A / B» is «C / B»), or to `to` itself when the takes went there whole (poured, merged) or nowhere (deleted: All Workspaces)
  function followRename(from, to, whole) {
    var map = function (w) {
      if (w === from) return to;
      if (w && from && w.indexOf(from + SEP) === 0) return whole || !to ? to : to + w.slice(from.length);
      return null;
    };
    var p = map(state.place), h = map(recall(WS_KEY) || "");
    if (p !== null) state.place = p;
    if (h !== null) store(WS_KEY, h);
  }
  function renameWs(w) {
    var parent = wsParts(w).slice(0, -1).join(SEP);                       // HERESY 1161: a section keeps its parent
    // HERESY 2919: the field holds the name without the emoji it begins with, the emoji in its button; OK with nothing changed changes nothing
    var e = wsEm(w), leaf = wsLeaf(w), shown = e.fromName ? e.name : leaf, em0 = e.own || (e.fromName ? e.em : "");
    askWs((parent ? "Rename the section \u201c" + leaf + "\u201d of \u201c" + parent + "\u201d" : "Rename the workspace \u201c" + w + "\u201d"),
          shown, em0, { ok: "Rename", max: WS_PART, guard: true, section: !!parent }).then(function (v) {   // HERESY 2039: a slip of the hand asks first
      if (!v || !v.name) return;
      var nm = String(v.name).trim(), em = v.emoji || "";
      if (nm === shown && em === em0) return;                              // nothing changed
      var to = parent ? parent + SEP + nm : nm;                            // HERESY 2462: a / is refused in the dialog, never taken out quietly
      if (to === w) {                                                      // the name as it was: the emoji alone
        if (em !== (e.own || "")) act({ op: "ws-emoji", workspace: w, emoji: em }, em ? "Emoji set: \u201c" + w + "\u201d" : "Emoji taken off: \u201c" + w + "\u201d");
        return;
      }
      if (state.ws.indexOf(to) >= 0) return toast("There is a workspace \u201c" + to + "\u201d already", true);
      act({ op: "ws-rename", workspace: w, to: to, emoji: em }, "Workspace renamed").then(function (ok) { if (ok) { followRename(w, to); paint(); paintCurrent(); } });
    });
  }
  // HERESY 2919: the emoji alone, from the workspace's menu: the grid under its row
  function emojiWs(w, at) {
    var e = wsEm(w);
    if (e.sys || !window.HeresyWsEmoji) return;
    window.HeresyWsEmoji.pick(at || $("collSide"), { current: e.own || (e.fromName ? e.em : ""), section: wsParts(w).length > 1, used: wsUsed() }).then(function (em) {
      if (em === null || em === (e.own || "") && !e.fromName) return;
      if (e.fromName) {                                                    // a name that still begins with an emoji: it leaves the name for the field
        var to = wsParts(w).slice(0, -1).concat([e.name]).join(SEP);
        if (state.ws.indexOf(to) < 0) {
          act({ op: "ws-rename", workspace: w, to: to, emoji: em }, em ? "Emoji set: \u201c" + to + "\u201d" : "Emoji taken off: \u201c" + to + "\u201d").then(function (ok) { if (ok) { followRename(w, to); paint(); paintCurrent(); } });
          return;
        }
      }
      act({ op: "ws-emoji", workspace: w, emoji: em }, em ? "Emoji set: \u201c" + w + "\u201d" : "Emoji taken off: \u201c" + w + "\u201d");
    });
  }
  // HERESY 2919 (Viktor 20.11.2026: «в сам выбор сортировки пространств пользовательских… несколько опций: группировка по эмоджи (умолчание), сортировка
  // без учёта групп эмоджи, показать в общем дереве те, что в архиве, спрятать замороженные, и ещё несколько опций»): the tree's chooser by «Workspaces»
  function treeMenu(x, y) {
    if (!window.HeresyMenu) return;
    var o = treeOpts(), put = function (v) { treeOptsPut(v); paint(); };
    var folds = state.ws.filter(function (w) { return state.ws.some(function (x2) { return x2.indexOf(w + SEP) === 0; }); });
    window.HeresyMenu.open(x, y, [
      { head: "The tree of workspaces" },
      { icon: "☰", label: "Grouped by emoji", checked: o.sort === "group", hint: "The default: each emoji's workspaces together, the ones with none first, A to Z inside a group; the 💎 sets stay at the foot", action: function () { put({ sort: "group" }); } },
      { icon: "Az", label: "A to Z, emoji aside", checked: o.sort === "az", hint: "By name alone, whatever emoji each wears; the 💎 sets stay at the foot", action: function () { put({ sort: "az" }); } },
      { icon: "#", label: "Most takes first", checked: o.sort === "count", hint: "The fuller first, its sections the same way; the 💎 sets stay at the foot", action: function () { put({ sort: "count" }); } },
      { sep: true },
      { icon: "🗄", label: "Show the archived in the tree", checked: o.arch, hint: "Each in its place, dimmed, instead of under Archived", action: function () { put({ arch: !o.arch }); } },
      { icon: "❄", label: "Hide the frozen", checked: o.ice, hint: "Out of the tree until shown again; the one open stays", action: function () { put({ ice: !o.ice }); } },
      { icon: "∅", label: "Hide the empty ones", checked: o.empty, hint: "A workspace with no take in it or its sections; the one open and the one in hand stay", action: function () { put({ empty: !o.empty }); } },
      { sep: true },
      { icon: "▸", label: "Fold every section", disabled: !folds.length, action: function () { store(SECOPEN_KEY, "[]"); store(SECFOLD_KEY, JSON.stringify(folds.concat(secStored().filter(function (k) { return k === "__archived"; })))); paint(); } },   // HERESY 3141: the 💎 roots with them
      { icon: "▾", label: "Unfold every section", disabled: !folds.length, action: function () { store(SECOPEN_KEY, JSON.stringify(diamondRoots())); store(SECFOLD_KEY, JSON.stringify(secStored().filter(function (k) { return k === "__archived"; }))); paint(); } }
    ]);
  }
  // HERESY 1808 (Viktor 28.10.2026: «добавь в функционал воркспейсов Move into ... Workspace > Move as a subfolder / Move just the samples»): another
  // workspace chosen, then as a section of it (a rename under it: its sections and takes go along, its name kept; two levels of sections at most) or only
  // its takes (they go in, and the workspace goes, empty, with its sections). The 💎 sets, the frozen and the regeneration's sections are not offered
  function moveWs(w) {
    if (!window.HeresyDialog) return;
    var subs = state.ws.filter(function (x) { return x.indexOf(w + SEP) === 0; });
    var height = Math.max.apply(null, [w].concat(subs).map(function (x) { return wsParts(x).length; })) - wsParts(w).length;
    // HERESY 2956: the tree of its realm with its emoji column, itself and its own sections out; what takes nothing in, muted with why
    var items = wsChoiceTree({ realm: wsRealm(w), keep: function (x) { return x !== w && x.indexOf(w + SEP) !== 0; }, why: wsClosedWhy });
    // HERESY 2363 (Viktor 11.11.2026: «Нечаянно переместил в пространство как подпространство VLA. А вот вернуть или в корень его обратно — никак»): a
    // section is offered the top level first (a workspace of its own again, its sections and takes along, its name kept); the workspace it stands in
    // takes only its takes (as a section it is there already)
    var TOP = "\u0000top", home = wsParts(w).slice(0, -1).join(SEP);
    if (home) items.unshift({ value: TOP, label: "The top level", words: true, depth: 0, note: "", em: undefined });
    window.HeresyDialog.choose("Move “" + w + "” into", items, { cancel: "Cancel", filter: "Filter the workspaces", petals: true }).then(function (to) {   // HERESY 2956
      if (!to) return;
      if (to === TOP) {
        var top = wsLeaf(w);
        if (state.ws.indexOf(top) >= 0) return toast("There is a workspace “" + top + "” already", true);
        return window.HeresyDialog.confirm("Move “" + top + "” to the top level\n\nIt becomes a workspace of its own, with its sections and its takes, its name kept.", { ok: "Move it", cancel: "Cancel" }).then(function (yes) {
          if (!yes) return;
          return act({ op: "ws-rename", workspace: w, to: top }, "“" + top + "” is a workspace of its own now", true)
            .then(function (ok) { if (ok) { followRename(w, top); paint(); paintCurrent(); } });
        });
      }
      var fits = wsParts(to).length + 1 + height <= DEPTH && to !== home, asSec = to + SEP + wsLeaf(w);
      return window.HeresyDialog.confirm("Move “" + w + "” into “" + to + "”\n\n" +
          (fits ? "As a section: it goes inside it, with its sections and its takes, its name kept." : to === home ? "It is a section of it already." : "As a section: it would be more than two levels of sections deep, so not here.") +
          "\nOnly its takes: they go in, and the workspace itself goes, empty (its sections too).",
          { ok: fits ? "As a section" : "Only its takes", alt: fits ? "Only its takes" : null, cancel: "Cancel" }).then(function (how) {
        if (!how) return;
        var section = fits && how === true;
        if (section && state.ws.indexOf(asSec) >= 0) return toast("There is a workspace “" + asSec + "” already", true);
        return (section ? act({ op: "ws-rename", workspace: w, to: asSec }, "“" + wsLeaf(w) + "” is a section of “" + to + "” now", true)
                        : act({ op: "ws-pour", workspace: w, to: to }, "The takes of “" + w + "” are in “" + to + "” now", true))
          .then(function (ok) { if (ok) { followRename(w, section ? asSec : to, !section); paint(); paintCurrent(); } });
      });
    });
  }
  function closeDialog() { $("collDialog").hidden = true; $("collDialogBody").innerHTML = ""; }
  function deleteWs(w, how) {                       // HERESY 2049: how, the choice made already (the archive's «Send to the trash»)
    var takes = state.rows.filter(function (r) { return inTree(r, w); });               // HERESY 1161: its sections go with it
    var elsewhere = function (r) { return r.workspaces.some(function (x) { return x !== w && x.indexOf(w + SEP) !== 0; }); };   // HERESY 3572: its own sections go with it, and are no other workspace
    var shared = takes.filter(elsewhere), others = state.ws.filter(function (x) { return x !== w && x.indexOf(w + SEP) !== 0; });
    $("collDialogBody").innerHTML =
      '<div class="sheet-title">Delete the workspace \u201c' + esc(w) + '\u201d' + (function () {      // HERESY 1161
        var subs = state.ws.filter(function (x) { return x.indexOf(w + SEP) === 0; }).length;
        return subs ? " and its " + subs + " section" + (subs === 1 ? "" : "s") : "";
      })() + "</div>" +
      '<p class="row-hint">' + takes.length + " take" + (takes.length === 1 ? "" : "s") + " in it. What becomes of them?</p>" +
      '<label class="coll-opt"><input type="radio" name="wsDel" value="only" checked /><span><b>Only the workspace goes.</b> Its takes stay in the library, unsorted: in All Workspaces, and in any other workspace they belong to.</span></label>' +
      '<label class="coll-opt"><input type="radio" name="wsDel" value="move" /><span><b>Its takes move into</b> <select id="wsDelTo">' +
        others.map(function (x) { return '<option translate="no">' + esc(x) + "</option>"; }).join("") + '<option value="__new">+ a new workspace\u2026</option></select>, then the workspace goes.</span></label>' +
      '<label class="coll-opt is-danger"><input type="radio" name="wsDel" value="trash" /><span><b>The workspace goes with its takes.</b> The takes go to the trash, which gives them back until it is emptied.</span></label>' +
      (shared.length ? '<label class="check coll-opt-sub"><input type="checkbox" id="wsDelSpare" checked /> <span>Spare the ' + shared.length + " take" + (shared.length === 1 ? "" : "s") + " that also belong to another workspace</span></label>" : "") +
      '<div class="dv-actions sheet-acts"><span class="spacer"></span><button type="button" class="btn ghost small" data-dlg-close="1">Cancel</button>' +
      '<button type="button" class="btn small danger-fill" id="wsDelGo">Delete the workspace</button></div>';
    $("collDialog").hidden = false;
    if (how) { var pre = $("collDialogBody").querySelector('input[name="wsDel"][value="' + how + '"]'); if (pre) pre.checked = true; }   // HERESY 2049
    $("wsDelTo").addEventListener("focus", function () { $("collDialogBody").querySelector('[value="move"]').checked = true; });
    $("wsDelGo").addEventListener("click", function () {
      var how = $("collDialogBody").querySelector('input[name="wsDel"]:checked').value, done, stop = delStop(w);
      if (stop) { closeDialog(); return toast(tr("\u201c{0}\u201d cannot go: {1}. Nothing was moved.").replace("{0}", w).replace("{1}", tr(stop)), true); }   // HERESY 2130
      if (how === "only") {
        done = act({ op: "ws-delete", workspace: w }, "Workspace \u201c" + w + "\u201d deleted; its takes stay unsorted").then(function (ok) { if (ok) followRename(w, ""); });
      } else if (how === "move") {
        var pick = $("wsDelTo").value;
        var secs = state.ws.some(function (x) { return x.indexOf(w + SEP) === 0; });
        done = (pick === "__new" || !pick ? askName("A new workspace for its takes", "", { ok: "Move them there", placeholder: "its name" }) : Promise.resolve(pick)).then(function (to) {
          if (!to) return;
          // HERESY 2130 (the audit of 06.11.2026): with sections ws-merge was always refused («has sections: merge or delete them first»); its takes and its
          // sections' are poured into the other instead (1808's ws-pour), a new one made first
          var made = secs && state.ws.indexOf(to) < 0 ? act({ op: "ws-create", workspace: to }, null, true) : Promise.resolve(true);
          return made.then(function (ok0) {
            if (!ok0) return;
            return act(secs ? { op: "ws-pour", workspace: w, to: to } : { op: "ws-merge", workspace: w, to: to }, takes.length + " moved into \u201c" + to + "\u201d; \u201c" + w + "\u201d deleted")
              .then(function (ok) { if (ok) followRename(w, to, true); });
          });
        });
      } else {
        var spare = $("wsDelSpare") && $("wsDelSpare").checked;
        var gone = takes.filter(function (r) { return !(spare && elsewhere(r)); }).map(function (r) { return r.name; });
        var stood = { place: state.place, hand: recall(WS_KEY) || "" }, came = {};   // HERESY 3572: where he stood, and where the deletion put him
        done = api("/trash", { op: "move", names: gone }).then(function (d) {
          saidProtected(d);                                // HERESY 1368: they stay in the library, in no workspace
          saidSkipped(d);                                  // HERESY 2130
          var said = d.moved.length + " take" + (d.moved.length === 1 ? "" : "s") + " to the trash; \u201c" + w + "\u201d deleted" +
            (d.locked && d.locked.length ? "; " + d.locked.length + " stayed: another workspace locks them" : "");
          // HERESY 2130: Ctrl+Z gives the takes back, and the workspace with them (each stands again where it stood, 1996); a refusal that still comes after
          // the takes went says how many went, with the same way back
          // HERESY 3572 (A-15): the workspace comes back as it was, with the takes that were spared, its sections, emoji, note and pins, and the one in
          // hand with it; then its takes, from where they lie. Undone by its takes alone it came back with those alone
          var asked = rateSeq;
          return api("/collection", { op: "ws-delete", workspace: w, undo: true }).then(function (x) {
            took(x, asked); repainted();
            followRename(w, "");
            var back = x.undo ? undoToken(x.undo) : null, takes = d.moved.length ? untrash(d) : null;
            if (!back && !takes) return toast(said);
            undoable(said, function () {
              return (back ? back() : Promise.resolve()).then(function () {
                if (state.ws.indexOf(stood.place) >= 0 && state.place === came.place) state.place = stood.place;
                if (state.ws.indexOf(stood.hand) >= 0 && (recall(WS_KEY) || "") === came.hand) store(WS_KEY, stood.hand);
                return takes ? takes() : repainted();
              });
            });
          }, function (e) {
            toast(e.message, true);
            if (d.moved.length) undoable(tr("Went to the trash before the refusal: {0}. Undo gives them back").replace("{0}", d.moved.length), untrash(d));
          });
        }).then(function () { if (state.hooks.refreshLibrary) state.hooks.refreshLibrary(); return load().then(function () { came.place = state.place; came.hand = recall(WS_KEY) || ""; }); }, function (e) { toast(e.message, true); });
      }
      closeDialog();
      Promise.resolve(done).then(function () { paint(); paintCurrent(); });
    });
  }

  // ---- HERESY 1059: the datasheet: everything a take was made with, as Create shows it, without going there
  // HERESY 2551 (the UIX audit of 13.11.2026, №96): the modes by the form's own names (the catalogs know them), not «Full»
  var MODES = { off: "Direct", plan: "Plan", melody: "Melody only", full: "Full plan" };
  function kv(k, v) { return v === undefined || v === null || v === "" ? "" : '<div class="ds-kv"><span>' + esc(k) + "</span><b>" + esc(v) + "</b></div>"; }
  // HERESY 1128: a long name (a LoRA's path) wraps under its value instead of pushing it out; the whole id on hover
  // HERESY 1502 (Viktor 16.10.2026: «В паспорте семпла не указана модель и её разрядность. Добавь прямо над VAE»): the backbone a take
  // was made with («IRAE-BF16», «Merge3-Q6_K»; the base one only its quant), the quant and the width it keeps in bits; none for imported sound
  var QUANT_BITS = { F32: 32, BF16: 16, F16: 16, Q8_0: 8, Q6_K: 6, Q5_K_M: 5, Q5_K_S: 5, Q5_0: 5, Q4_K_M: 4, Q4_K_S: 4, Q4_0: 4 };
  function modelLine(m) {
    if (!m || m === "import" || m === "daw") return null;   // HERESY 3123: a DAW project and its mixes are made by no model
    var parts = String(m).split("-"), quant = QUANT_BITS[parts[parts.length - 1]] ? parts.pop() : "";
    return { name: parts.join("-") || "YuE2", quant: quant, bits: quant ? QUANT_BITS[quant] : 0 };
  }
  function modelRow(m) {
    var x = modelLine(m);
    return x ? '<div class="ds-kv" data-ds-model="1"><span>model</span><b><span translate="no">' + esc(x.name + (x.quant ? " \u00b7 " + x.quant : "")) + "</span>" +
      (x.bits ? " \u00b7 " + esc(tr("{0}-bit").replace("{0}", x.bits)) : "") + "</b></div>" : "";
  }
  function kvFull(k, v, full) { return '<div class="ds-kv ds-kv-long" title="' + esc(full || k) + '"><span translate="no">' + esc(k) + "</span><b>" + esc(v) + "</b></div>"; }   // 1166: a slider's or a LoRA's name
  function samplingTable(title, s) {
    if (!s) return "";
    var names = { temperature: "temperature", top_p: "top-p", top_k: "top-k", repetition_penalty: "repetition penalty", penalty_window: "penalty window", min_tokens: "min tokens", max_tokens: "max tokens" };
    return '<div class="ds-group"><div class="peek-cap">' + esc(title) + "</div>" + Object.keys(s).map(function (k) { return kv(names[k] || k, s[k]); }).join("") + "</div>";
  }
  // HERESY 3572 (the audit of 28.12.2026, A-17): blind listening was kept on the cards and the take's head, and the datasheet, the family tree and the ID,
  // a click away, told the model, the adapters, the decoder and the hour. One door for all of them: true when it stays shut, said why
  var BLIND_WHY = "Blind listening: what made this take stays hidden until its workspace's blindness is lifted (⋯ beside its name)";
  function blindStop(name) {
    if (!isBlind(name)) return false;
    toast(BLIND_WHY);
    return true;
  }
  function openDatasheet(name) {
    if (blindStop(name)) return;
    hidePeek();
    var h = state.hooks, t = h.findTake(name);
    if (!t) return toast("Not in the library", true);
    var back = document.createElement("div");
    back.className = "ds-back";
    back.innerHTML = '<div class="ds-box" role="dialog" aria-modal="true"><p class="row-hint">Reading the take\u2026</p></div>';
    document.body.appendChild(back);
    function close() { back.remove(); }
    RuachEsc.on(back, close);
    back.addEventListener("mousedown", function (e) { if (e.target === back) close(); });
    h.getRequest(t).then(function (q) {
      // HERESY 2512: a reading's passport speaks of a reading (its voice, engine, seed, ear), drawn by the Narrator (heresy-reader.js), never a song's
      if (q && q.reader && typeof q.reader === "object" && window.RuachReaderMirror) return window.RuachReaderMirror.passport(name, back, close, q, t);
      var r = rowOf(name) || {}, codes = String(q.semantic_tokens || "").split(",").filter(Boolean).length, keep = String(q.semantic_keep || "").split(",").filter(Boolean).length;
      var known = { style: 1, lyrics: 1, abc: 1, cot: 1, duration: 1, lm_seed: 1, seed: 1, abc_seed: 1, solver: 1, steps: 1, abc_sampling: 1, semantic_sampling: 1, semantic_tokens: 1, semantic_keep: 1,
                    cfg_scale: 1, output_format: 1, title: 1, vae: 1, sliders: 1, loras: 1, parent: 1, plan_only: 1, mp3_bitrate: 1, peak_clip: 1, lm_batch_size: 1, synth_batch_size: 1 };
      var rest = Object.keys(q).filter(function (k) { return !known[k] && (typeof q[k] !== "object" || q[k] === null); });
      // HERESY 3362: the line's «·» as the Library's cards say it (a bare « · » between the line's flex items lost its spaces; the run's «×N of real time · CUDA0» kept its own)
      var dot = '<span class="coll-dot"> \u00b7 </span>';
      back.querySelector(".ds-box").innerHTML =
        '<div class="ds-head"><div><div class="sheet-title" translate="no">' + esc(r.title || t.title || name) + '</div><div class="coll-meta mono ds-idrow" translate="no"><span class="ds-idv">' + esc(name) + "</span>" +   // HERESY 2632: the ID and its copy
        '<button type="button" class="btn ghost small icon-btn ds-hico ds-idcopy" data-ds="id" aria-label="Copy the track ID" data-tip="Copy the track ID">' +
        (window.HeresyIcons && window.HeresyIcons.ui ? window.HeresyIcons.ui("copy") : "Copy the track ID") + "</button></div>" +
        '<div class="coll-meta"><span>' + esc(h.ago(t.created)) + "</span>" + (t.seconds ? dot + "<span>" + h.clock(t.seconds) + "</span>" : "") + (t.render_seconds ? dot + "<span>made in " + h.clock(t.render_seconds) + "</span>" : "") +
        (window.ruachTakeSpeed && window.ruachTakeSpeed(t) ? dot + window.ruachTakeSpeed(t).html(esc) : "") +   // HERESY 3361: its run's real time and device
        (t.model ? dot + "<span translate=\"no\">" + esc(t.model) + "</span>" : "") + (t.truncated ? dot + "<span>hit the token cap</span>" : "") + (q.parent ? dot + "<span>from " + esc(q.parent) + "</span>" : "") + "</div></div>" +
        // HERESY 2565 (the UIX audit, item 53): the song's passport's acts as icons, as the reading's; their words in the label and the tip
        '<span class="spacer"></span><button type="button" class="btn ghost small icon-btn ds-hico" data-ds="json" aria-label="Copy request JSON" data-tip="Copy request JSON">' +
        (window.HeresyIcons && window.HeresyIcons.ui ? window.HeresyIcons.ui("copy") : "Copy request JSON") + "</button>" +
        '<button type="button" class="btn ghost small icon-btn ds-hico" data-ds="create" aria-label="Open in the Musician" data-tip="Open in the Musician">' +
        (window.HeresyIcons && window.HeresyIcons.ui ? window.HeresyIcons.ui("external-link") : "Open in the Musician") + '</button><button type="button" class="btn ghost small" data-ds="close">Close</button></div>' +
        '<div class="ds-cols"><div class="ds-texts"><div class="peek-cap">Style <em>' + (q.style || "").length + ' chars</em></div><pre class="sheet-text">' + esc(q.style || "") + "</pre>" +
        '<div class="peek-cap">Lyrics</div><pre class="sheet-text ds-lyrics">' + esc(q.lyrics || "") + "</pre>" +
        (String(q.lyrics || "").trim() ? '<div class="ds-sung"></div>' : "") +   // HERESY 1842: sung to the end?
        // HERESY 2690 (the plan after 2.0.8: «Перегенерить, разрезая токены на проигрыше около N:NN»; Viktor's ear 17.11: past 3:00–3:30 the model
        // drifts off the lyrics): the song cut at the rest of its voice nearest a moment and sung anew from there (Regenerate from), joined in one stream
        (String(q.lyrics || "").trim() && q.semantic_tokens && (t.seconds || 0) > 20 ? '<div class="ds-resing"><span class="ds-resing-cap">' + esc(tr("Re-sing from the break near")) + "</span>" +
          '<input type="text" class="ds-resing-at mono" inputmode="decimal" spellcheck="false" translate="no" value="' + h.clock(t.seconds >= 200 ? 180 : Math.round(t.seconds * 0.12) * 5) + '" aria-label="' + esc(tr("Near which moment (m:ss)")) + '" data-tip="' + esc(tr("Near which moment (m:ss)")) + '" />' +
          '<button type="button" class="btn ghost small icon-btn" data-ds="resing" aria-label="' + esc(tr("Re-sing from the break near this moment")) + '" data-tip="' + esc(tr("The song is cut at the rest of its voice nearest this moment (the timing of its lines by Whisper, run once if the take was never timed) and sung anew from there with a new music seed: everything before stays as it is, its music codes kept, and the new part is joined in one stream. The Regenerate from dialog shows the cut first.")) + '">' +
          (window.HeresyIcons && window.HeresyIcons.ui ? window.HeresyIcons.ui("scissors") : "\u2702") + '</button><span class="ds-resing-say"></span></div>' : "") +
        // HERESY 1131 (Viktor: «нотный ряд ABC… сложенный аккордеон не нужен»): the score open and drawn, its ABC under it;
        // a Direct take writes none: the one written from its sound, or the way to write it
        '<div class="peek-cap">Score <em class="ds-score-say"></em></div><div class="ds-staff"></div>' +
        '<pre class="sheet-text mono ds-abc"' + (q.abc ? "" : " hidden") + ">" + esc(q.abc || "") + "</pre>" +
        (q.abc ? "" : '<div class="ds-noscore row-hint">A Direct take writes no score. <button type="button" class="btn ghost small" data-ds="score" data-tip="SheetSage2 writes the score from this take\'s own sound, and it is kept with the take. Nothing goes into the form.">Write it from the sound</button> <span class="ds-score-run mono"></span></div>') +
        '<div class="peek-cap">MIDI <em class="ds-midi-say"></em></div><div class="ds-midi"></div>' +   // HERESY 1834
        '<div class="ds-covers-wrap" hidden><div class="peek-cap">Covers <em class="ds-cov-say"></em></div><div class="ds-covers"></div></div>' +   // HERESY 1848
        "</div>" +
        '<div class="ds-knobs"><div class="ds-group"><div class="peek-cap">Song</div>' + kv("mode", t.model === "import" ? tr("Imported") : MODES[q.cot] || q.cot) + kv("length asked", q.duration ? h.clock(q.duration) : "") +
        kv("format", q.output_format + (q.output_format === "mp3" ? " " + q.mp3_bitrate : "")) + modelRow(t.model || r.model) + kv("VAE", q.vae === "standard" ? "Standard" : q.vae) + kv("peak clip", q.peak_clip) +   // HERESY 2551: the stock one by its word
        kv("music codes", codes ? codes + " (" + h.clock(codes / 25) + ")" : "") + kv("kept from the parent", keep ? keep + " codes (" + h.clock(keep / 25) + ")" : "") + "</div>" +
        '<div class="ds-group"><div class="peek-cap">Sound</div>' + kv("guidance", q.cfg_scale) + kv("steps", q.steps) + kv("solver", q.solver) +
        kv("batch", (q.lm_batch_size || 1) + " \u00d7 " + (q.synth_batch_size || 1)) + "</div>" +
        '<div class="ds-group"><div class="peek-cap">Seeds</div>' + (q.abc_seed !== undefined ? kv("score", q.abc_seed) : "") + kv("music", q.lm_seed) + kv("sound", q.seed) + "</div>" +   // HERESY 3169: the score's own
        // HERESY 2692: what its sound half was fed, kept with it: its music codes and seed (the request), its latents; made again from them alone
        (q.semantic_tokens || t.latents ? '<div class="ds-group ds-kept"><div class="peek-cap">' + esc(tr("Kept for its sound")) + "</div>" +
          kv(tr("music codes"), q.edited ? (q.edited.op === "speed" ? tr("none: stretched by Speed ×{0}").replace("{0}", q.edited.factor) : tr("from «{0}», as it was edited: {1} pieces").replace("{0}", q.edited.from).replace("{1}", ((q.edited.op === "arrange" ? q.edited.spans : q.edited.kept) || []).length))
            : q.semantic_tokens ? String(q.semantic_tokens).split(",").filter(function (x) { return x.trim(); }).length + " \u00b7 request.json" : tr("none")) +   // HERESY 2692: an edit's from its source's map
          kv(tr("latents"), t.latents ? "latents.f32" : tr("none (made before they were kept)")) +
          '<div class="ds-kept-acts">' + (q.semantic_tokens ? '<button type="button" class="btn ghost small" data-ds="redenoise" data-tip="' + esc(tr("The same music codes and sound seed through another solver and its steps; the AR is not run again")) + '">' + esc(tr("Re-denoise…")) + "</button>" : "") +
          '<button type="button" class="btn ghost small" data-ds="redecode" data-tip="' + esc(tr(t.latents ? "Its latents through another VAE, in seconds" : "Another VAE renders its sound again (it kept no latents)")) + '">' + esc(tr("Re-decode…")) + "</button></div></div>" : "") +
        samplingTable("Score sampling", q.abc_sampling) + samplingTable("Music sampling", q.semantic_sampling) +
        '<div class="ds-group"><div class="peek-cap">' + ((q.sliders || []).length ? "Sliders and LoRAs" : "LoRAs") + "</div>" +   // HERESY 1451: sliders only where an old take had them
          // HERESY 1128: as a take keeps them: sliders {id, strength}, LoRAs {id, ar, nar} (the music half's strength and the
          // sound half's); the older names (name, path, scale) still read
          ((q.sliders || []).map(function (s) {
            var v = s.strength != null ? s.strength : (s.scale != null ? s.scale : s.value);
            return kvFull(String(s.id || s.name || s.path || "slider"), v);
          }).join("")) +
          ((q.loras || []).map(function (l) {
            var id = String(l.id || l.name || l.path || "LoRA"), parts = [];
            if (Number(l.ar)) parts.push("music " + l.ar);
            if (Number(l.nar)) parts.push("sound " + l.nar);
            if (!parts.length && l.scale != null) parts.push(String(l.scale));
            return kvFull(id.replace(/\/lora\.safetensors$/, "").replace(/\.safetensors$/, "").replace(/\//g, " / "), parts.join(" · ") || "off", id);
          }).join("") || '<div class="ds-kv"><span>LoRAs</span><b>none</b></div>') + "</div>" +
        (rest.length ? '<div class="ds-group"><div class="peek-cap">The rest</div>' + rest.map(function (k) { return kv(k, String(q[k])); }).join("") + "</div>" : "") +
        "</div></div>";
      // HERESY 1131: draw a score into the sheet (abcjs comes from the network: wait for it a little)
      var staffBox = back.querySelector(".ds-staff"), abcBox = back.querySelector(".ds-abc"), sayBox = back.querySelector(".ds-score-say");
      function drawScore(abc, tries) {
        if (!window.ABCJS) {
          if ((tries || 0) < 20) return setTimeout(function () { drawScore(abc, (tries || 0) + 1); }, 500);
          staffBox.textContent = "The engraver did not load: the ABC below is the score.";
          return;
        }
        try {
          window.ABCJS.renderAbc(staffBox, abc, { responsive: "resize", staffwidth: 900, paddingtop: 4, paddingbottom: 8, add_classes: true,
            foregroundColor: getComputedStyle(staffBox).getPropertyValue("--paper-ink").trim() || "#111111" });   // HERESY 1167: the Creator's ink
          if (window.HeresyAbc && window.HeresyAbc.dress) window.HeresyAbc.dress(staffBox);   // HERESY 1601
        } catch (err) { staffBox.textContent = "This score could not be engraved; read it as ABC below."; }
      }
      function showScore(abc, note) {
        abcBox.textContent = abc; abcBox.hidden = false;
        var none = back.querySelector(".ds-noscore");
        if (none) none.remove();
        if (note) sayBox.textContent = note;
        drawScore(abc);
      }
      if (q.abc) drawScore(q.abc);
      // HERESY 2339 (the neutral-value pass): a 404 is «no score from the sound yet»; any other refusal is said in the sheet, never left as «A Direct take writes no score»
      else fetch("/lab/score?name=" + encodeURIComponent(name) + "&cached=1").then(function (r) {   // HERESY 3213: none is 204 (an older lab: 404)
        if (r.status === 404 || r.status === 204) return null;
        return r.json().then(function (b) { if (!r.ok) throw new Error((b && b.error) || "HTTP " + r.status); return b; }, function () { throw new Error("HTTP " + r.status); });
      }).then(function (d) {
        if (d && d.abc) showScore(d.abc, "written from its sound by " + (d.by || "the transcriber") + (d.made ? ", " + d.made : ""));
      }).catch(function (e) {
        var none = back.querySelector(".ds-noscore");
        if (none) none.insertAdjacentHTML("afterbegin", '<span class="ds-score-fail">' + esc(tr("The score from its sound could not be read: {0}").replace("{0}", (e && e.message) || String(e))) + "</span> ");
      });
      // a Direct take's score from its sound: the engine's transcriber on the take's own audio. The page never adopts this
      // job (the cover form in the Creator is not touched): the sheet watches it itself, and the lab keeps the score.
      function scoreFromSound(btn) {
        var run = back.querySelector(".ds-score-run"), t0 = Date.now(), tick;
        btn.disabled = true;
        var said = function (text) { if (run) run.textContent = text; };
        // HERESY 2377: with the transcriber's mode chosen in the Musician (app.js keeps it), as a take's own page asks
        var how = window.RuachTranscriber ? window.RuachTranscriber.query() : "";
        fetch("/transcribe?take=" + encodeURIComponent(name) + how, { method: "POST" }).then(function (r) { return r.json().then(function (b) { if (!r.ok) throw new Error(b.error || r.status); return b; }); })
          .then(function (job) {
            tick = setInterval(function () { said("the transcriber is writing it… " + Math.round((Date.now() - t0) / 1000) + " s"); }, 1000);
            var ask = function () {
              return fetch("/job?id=" + encodeURIComponent(job.id)).then(function (r) { return r.json().then(function (b) { if (!r.ok) throw new Error(b.error || r.status); return b; }); }).then(function (st) {   // 3457b: a job the engine forgot (404) ends the wait
                if (st.status === "done") return fetch("/job?id=" + encodeURIComponent(job.id) + "&result=1").then(function (r) { return r.json(); });
                if (st.status === "failed" || st.status === "cancelled") throw new Error(st.error || st.status);
                if (["queued", "running", "pending", "waiting"].indexOf(st.status) < 0) throw new Error("the engine no longer knows this job (" + (st.status || "no status") + ")");   // 3457b
                return new Promise(function (ok) { setTimeout(ok, 2000); }).then(ask);
              });
            };
            return ask();
          }).then(function (res) {
            var abc = res && res.abc;
            if (!abc) throw new Error("the transcriber wrote nothing");
            return fetch("/lab/score?name=" + encodeURIComponent(name), { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ abc: abc, transcriber: res.transcriber || "" }) })
              .then(function (r) { if (!r.ok) throw new Error("the lab did not keep it (" + r.status + ")"); showScore(abc, "written from its sound by the transcriber (" + (window.RuachTranscriber ? window.RuachTranscriber.name(res.transcriber || "") : "SheetSage2") + "), now"); });
          }).catch(function (e) { said("not written: " + (e.message || e)); btn.disabled = false; })
          .then(function () { clearInterval(tick); });
      }
      // HERESY 1834 (Viktor 28.10.2026: «вживляй MuScriptor в Студию — в паспорт треков и в самого Огранщика»): the take as multi-instrument
      // MIDI (MuScriptor): its sets, each with its instruments and its file; a size to pick (the suggested first, the ones done marked) and the
      // run, its progress here while the datasheet is open
      var midiBox = back.querySelector(".ds-midi"), midiSay = back.querySelector(".ds-midi-say"), midiState = { status: null, sets: [], jobs: [], timer: 0, pick: "" };
      function midiLab(path) {
        return fetch("/lab" + path).then(function (res) { return res.json().then(function (b) { if (!res.ok && res.status !== 202) throw new Error(b.error || res.statusText); return b; }); });
      }
      function midiSize(s) { return tr(s === "large" ? "Large" : s === "medium" ? "Medium" : "Small"); }
      function midiFile(path) { return "/library/file?name=" + encodeURIComponent(name) + "&path=" + encodeURIComponent(path); }
      function midiPaint() {
        if (!document.body.contains(back) || !midiBox) return;
        var st = midiState.status, sets = midiState.sets, done = {};
        var run = midiState.jobs.filter(function (j) { return j.status === "queued" || j.status === "running"; })[0];
        var failed = midiState.jobs.filter(function (j) { return j.status === "failed"; })[0];
        sets.forEach(function (m) { if ((m.source || "the take") === "the take" && !m.only) done[m.size] = 1; });
        midiSay.textContent = st ? tr(st.licence) : "";
        var html = sets.map(function (m) {
          var file = (m.files || [])[0] || {};
          return '<div class="ds-midi-set"><div class="ds-midi-head"><b>' + esc(midiSize(m.size)) + "</b><span>" + esc(tr("{0} notes").replace("{0}", m.notes)) + "</span><span>" + esc(h.clock(m.took || 0)) + "</span>" +
            (m.source && m.source !== "the take" ? '<span translate="no">' + esc(String(m.source).replace(/^derived\//, "")) + "</span>" : "") +
            '<span class="spacer"></span><button type="button" class="btn ghost small" data-ds="midi-roll" data-id="' + esc(m.id) + '">' + esc(tr("Open in the roll")) + "</button>" +   // HERESY 1835
            '<a class="btn ghost small" translate="no" href="' + esc(midiFile(file.path || "")) + '" download="' + esc((r.title || t.title || name) + " · " + m.size + ".mid") + '">MIDI</a></div>' +
            '<div class="ds-midi-chips">' + (m.instruments || []).slice().sort(function (a, b) { return b.notes - a.notes; }).map(function (i) {
              return '<span class="ds-midi-chip" translate="no">' + esc(String(i.label).replace(/_/g, " ")) + " <b>" + i.notes + "</b></span>"; }).join("") + "</div></div>";
        }).join("");
        if (st && !st.built) html += '<p class="row-hint">' + esc(tr("The transcriber is not built: ./build.sh builds it")) + "</p>";
        else if (st && !st.here.length) html += '<p class="row-hint">' + esc(tr("No MuScriptor model here: Engine → Models and LoRAs → Sound to MIDI fetches one")) +
          ' <button type="button" class="btn ghost small" data-ds="midi-engine">' + esc(tr("Engine → Models and LoRAs")) + "</button></p>";
        else if (st) {
          var pick = st.here.indexOf(midiState.pick) >= 0 ? midiState.pick : st.here.indexOf(st.suggest) >= 0 ? st.suggest : st.here[0];
          html += '<div class="ds-midi-go"><select class="ds-midi-size" aria-label="' + esc(tr("Size")) + '">' + st.here.map(function (s) {
              return '<option value="' + s + '"' + (s === pick ? " selected" : "") + ">" + esc(midiSize(s)) + (s === st.suggest ? " · " + esc(tr("suggested")) : "") + (done[s] ? " · " + esc(tr("done")) : "") + "</option>";
            }).join("") + "</select>" +
            '<button type="button" class="btn ghost small" data-ds="midi"' + (run || done[pick] ? " disabled" : "") + ">" + esc(tr("Transcribe to MIDI")) + "</button>" +
            '<span class="ds-midi-run mono">' + (run ? esc(run.status === "queued" ? tr("waits its turn") : tr("{0} % · {1} notes").replace("{0}", Math.round((run.progress || 0) * 100)).replace("{1}", run.notes || 0)) :
              failed ? esc(failed.error || "") : "") + "</span></div>";
        }
        html = '<div class="ds-midi-export"><button type="button" class="btn ghost small" data-midi-export data-name="' + esc(name) + '">' + esc(tr("Export MIDI…")) +
          '</button><span class="row-hint">' + esc(tr("one file on the take's own beats: the score's, MuScriptor on the mix or per stem")) + "</span></div>" + html;   // HERESY 2913
        midiBox.innerHTML = html;
      }
      function midiLoad() {
        if (!midiBox) return Promise.resolve();
        return Promise.all([midiLab("/midi/status"), midiLab("/midi/sets?name=" + encodeURIComponent(name))]).then(function (x) {
          midiState.status = x[0]; midiState.sets = x[1].sets || []; midiState.jobs = x[1].jobs || [];
          midiPaint();
          clearTimeout(midiState.timer);
          if (midiState.jobs.some(function (j) { return j.status === "queued" || j.status === "running"; }) && document.body.contains(back)) midiState.timer = setTimeout(midiLoad, 2000);
        }).catch(function (err) { midiBox.innerHTML = '<p class="row-hint">' + esc(err.message) + "</p>"; });
      }
      function midiGo() {
        var sel = midiBox.querySelector(".ds-midi-size");
        midiState.pick = sel ? sel.value : "";
        midiLab("/midi?name=" + encodeURIComponent(name) + "&size=" + encodeURIComponent(midiState.pick)).then(midiLoad).catch(function (err) { toast(err.message, true); });
      }
      if (midiBox) {
        midiBox.addEventListener("change", function (e) { if (e.target.classList.contains("ds-midi-size")) { midiState.pick = e.target.value; midiPaint(); } });
        midiLoad();
      }
      // HERESY 1842: sung to the end? The take's timing (Whisper on its lyrics, line by line) says whether its last lines were heard; run on the word
      var sungBox = back.querySelector(".ds-sung"), sungTimer = 0;
      function sungClock(t) { var m = Math.floor(t / 60), s = t - m * 60; return m + ":" + (s < 10 ? "0" : "") + s.toFixed(1); }
      function sungPaint(sg) {
        if (!sungBox) return;
        if (sg && sg.timed) sungMark(name, sg.done);   // HERESY 1846: its card says so at the next paint; 1854: the player at once
        var tip = tr("Whisper listens to the take and times its lyrics line by line (on the processor, a minute or two): were its last lines sung?");
        sungBox.innerHTML = !sg || sg.timed === false ? (sg && sg.running ? '<span class="ds-sung-say mono">' + esc(tr("Whisper listens…")) + "</span>" :
            '<button type="button" class="btn ghost small" data-ds="sung" data-tip="' + esc(tip) + '">' + esc(tr("Sung to the end?")) + "</button>")
          : sg.done === true ? '<span class="ds-sung-say is-good">✓ ' + esc(tr("Every line heard; the last ends at {0}").replace("{0}", sungClock(sg.last || 0))) + "</span>"
          : sg.done === false ? '<span class="ds-sung-say is-bad">✗ ' + esc(tr("Lines not heard at the end: {0}, after {1}").replace("{0}", sg.count).replace("{1}", sungClock(sg.suggest))) + "</span>" +
            ((sg.unsung || [])[0] ? '<q translate="no">' + esc(sg.unsung[0]) + "</q>" : "") +
            '<button type="button" class="btn ghost small" data-ds="sung-regen" data-at="' + esc(String(sg.suggest)) + '">' + esc(tr("Regenerate from {0}").replace("{0}", sungClock(sg.suggest))) + "</button>"
          : '<span class="ds-sung-say">' + esc(tr("The timing heard too little of this take to say")) + "</span>";
      }
      function sungLoad(run) {
        if (!sungBox) return;
        fetch("/lab/sung?name=" + encodeURIComponent(name) + (run ? "&run=1" : "") + window.HeresyJobs.by(run)).then(function (r) { return r.json().then(function (b) { if (!r.ok && r.status !== 202) throw new Error(b.error || r.status); return b; }); })
          .then(function (sg) { sungPaint(sg); clearTimeout(sungTimer); if (sg.running && document.body.contains(back)) sungTimer = setTimeout(function () { sungLoad(false); }, 2500); })
          .catch(function (err) { if (run) sungBox.innerHTML = '<span class="ds-sung-say is-bad">' + esc(err.message) + "</span>"; else sungPaint(null); });
      }
      sungLoad(false);
      // HERESY 2690: the rest of the voice nearest the moment asked (the take's timing), the cut in it, then Regenerate from there with the reason in its dialog
      var resBox = back.querySelector(".ds-resing");
      function resFmt(s) { var a = arguments; return tr(s).replace(/\{(\d)\}/g, function (m, i) { return a[+i + 1]; }); }
      function resCut(x) { return x.a === 0 ? Math.max(0.5, x.b - Math.min(2, x.b / 2)) : x.a + Math.min(2, (x.b - x.a) / 2); }   // up to 2 s past the voice; before the first line, 2 s before it
      function resing(b) {
        var say = resBox.querySelector(".ds-resing-say"), m = String(resBox.querySelector(".ds-resing-at").value || "").trim().match(/^(?:(\d+):)?(\d+(?:\.\d+)?)$/);
        var at = m ? (m[1] ? +m[1] * 60 : 0) + parseFloat(m[2]) : NaN, len = t.seconds || 0;
        if (!isFinite(at) || at < 5 || at > len - 5) { say.className = "ds-resing-say is-bad"; say.textContent = resFmt("A moment between {0} and {1}", h.clock(5), h.clock(len - 5)); return; }
        if (!window.ruachRests) return;
        b.disabled = true; say.className = "ds-resing-say mono"; say.textContent = tr("Whisper listens…");
        window.ruachRests(name).then(function (r) {
          var best = null;
          r.rests.forEach(function (x) { var c = resCut(x); if (!best || Math.abs(c - at) < Math.abs(best.cut - at)) best = { a: x.a, b: x.b, cut: Math.round(c * 10) / 10 }; });
          if (!best) throw new Error(resFmt("No rest of the voice in this take: Whisper heard no gap of 1.5 s or more between its {0} lines", r.heard));
          say.className = "ds-resing-say"; say.textContent = resFmt("The break {0}–{1}, cut at {2}", sungClock(best.a), sungClock(best.b), sungClock(best.cut));
          var note = resFmt("The rest of the voice nearest {0}: {1}–{2}. Everything before {3} stays as it is; from there the song is sung anew and joined.", h.clock(at), sungClock(best.a), sungClock(best.b), sungClock(best.cut));
          close(); h.openTake(name, "create"); if (window.ruachRegenFrom) window.ruachRegenFrom(best.cut, name, note);
        }).catch(function (err) { say.className = "ds-resing-say is-bad"; say.textContent = err.message; b.disabled = false; });
      }
      // HERESY 1848 (TODO: «версии картинки дубля»): the take's cover and its earlier ones, each to put back (the one it had goes among the earlier)
      var covWrap = back.querySelector(".ds-covers-wrap"), covBox = back.querySelector(".ds-covers");
      function covLoad() {
        if (!covBox) return;
        // HERESY 2339: a 404 (an older lab) has none; any other refusal is said where the earlier covers stand, never hidden as none
        fetch("/lab/art/versions?name=" + encodeURIComponent(name)).then(function (r) { if (r.status === 404) return null; if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); }).then(function (cv) {
          var vs = (cv && cv.versions) || [], now = window.HeresyArt ? window.HeresyArt.url(name) : "";
          covWrap.hidden = !cv || (!cv.current && !vs.length);
          if (covWrap.hidden) return;
          back.querySelector(".ds-cov-say").textContent = vs.length ? tr("{0} earlier").replace("{0}", vs.length) : "";
          covBox.innerHTML = (cv.current && now ? '<figure class="ds-cov is-now"><img src="' + esc(now) + '" alt="" loading="lazy" /><figcaption>' + esc(tr("now")) + "</figcaption></figure>" : "") +
            vs.map(function (v) {
              return '<figure class="ds-cov"><img src="/lab/artist/bin-file?take=' + encodeURIComponent(name) + "&stamp=" + encodeURIComponent(v.stamp) + '" alt="" loading="lazy" data-tip="' +
                esc((v.painter ? v.painter + " · " : "") + (v.prompt || "")) + '" /><figcaption>' + esc(h.ago(v.when)) +
                (cv.frozen ? "" : ' <button type="button" class="btn ghost small" data-ds="cov-back" data-stamp="' + esc(v.stamp) + '">' + esc(tr("Put it back")) + "</button>") + "</figcaption></figure>";
            }).join("");
        }).catch(function (e) {
          if (!covWrap) return;
          covWrap.hidden = false;
          back.querySelector(".ds-cov-say").textContent = tr("The earlier covers could not be read: {0}").replace("{0}", (e && e.message) || String(e));
          covBox.innerHTML = "";
        });
      }
      covLoad();
      back.querySelector(".ds-box").addEventListener("click", function (e) {
        var b = e.target.closest("[data-ds]");
        if (!b) return;
        if (b.dataset.ds === "close") return close();
        if (b.dataset.ds === "score") return scoreFromSound(b);
        if (b.dataset.ds === "midi") return midiGo();   // HERESY 1834
        if (b.dataset.ds === "sung") { b.disabled = true; return sungLoad(true); }   // HERESY 1842
        if (b.dataset.ds === "cov-back") {               // HERESY 1848: an earlier cover back on the take; the one it had goes among the earlier
          b.disabled = true;
          fetch("/lab/artist/bin", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ op: "restore", items: [{ kind: "cover", take: name, stamp: b.dataset.stamp }] }) })
            .then(function (r) { return r.json().then(function (x) { if (!r.ok) throw new Error(x.error || r.status); if ((x.kept || []).length) throw new Error(x.kept[0].why); return x; }); })
            .then(function () { toast(tr("The earlier cover is back; the one it had is among the earlier")); return window.HeresyArt ? window.HeresyArt.refresh() : null; })
            .then(covLoad, function (err) { b.disabled = false; toast(err.message, true); });
          return;
        }
        if (b.dataset.ds === "resing") return resing(b);   // HERESY 2690
        if (b.dataset.ds === "redenoise" || b.dataset.ds === "redecode") { close(); var fn = b.dataset.ds === "redenoise" ? window.ruachRedenoise : window.ruachRedecode; if (fn) fn(name); return; }   // HERESY 2692
        if (b.dataset.ds === "sung-regen") { var at = +b.dataset.at; close(); h.openTake(name, "create"); if (window.ruachRegenFrom) window.ruachRegenFrom(at, name); return; }
        if (b.dataset.ds === "midi-roll") {             // HERESY 1835: the set's MIDI as the form's score, the roll on it
          midiLab("/midi/score?name=" + encodeURIComponent(name) + "&id=" + encodeURIComponent(b.dataset.id)).then(function (sc) {
            var box = document.getElementById("abc");
            if (!box) return;
            return (box.value.trim() ? window.HeresyDialog.confirm(tr("Replace the score in the form with this MIDI?"), { ok: "Replace" }) : Promise.resolve(true)).then(function (ok) {
              if (!ok) return;
              close();
              box.value = sc.abc; box.dispatchEvent(new Event("input", { bubbles: true }));
              var tab = document.querySelector('.topbar [data-tab="create"]');
              if (tab) tab.click();
              setTimeout(function () { if (window.HeresyRoll) window.HeresyRoll.open(); }, 300);
              toast(tr("The roll opens on the MIDI: {0}, {1} BPM, {2} bars").replace("{0}", sc.key).replace("{1}", sc.bpm).replace("{2}", sc.bars));
            });
          }).catch(function (err) { toast(err.message, true); });
          return;
        }
        if (b.dataset.ds === "midi-engine") { close(); var et = document.getElementById("engineToggle"); if (et) et.click(); if (window.ruachEngineTab) window.ruachEngineTab("models"); return; }
        if (b.dataset.ds === "create") { close(); h.openTake(name, "create"); return; }
        if (b.dataset.ds === "id") {                       // HERESY 2632
          var said = function () { toast(tr("Track ID copied") + ": " + name); };
          var byField = function () {
            var ta = document.createElement("textarea");
            ta.value = name; ta.setAttribute("readonly", ""); ta.style.position = "fixed"; ta.style.opacity = "0";
            document.body.appendChild(ta); ta.select();
            var ok = false;
            try { ok = document.execCommand("copy"); } catch (x) { ok = false; }
            ta.remove();
            if (ok) said(); else toast(tr("Not copied") + ": " + name, true);
          };
          if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(name).then(said, byField); else byField();
          return;
        }
        if (b.dataset.ds === "json") {
          var copy = Object.assign({}, q);
          if (copy.semantic_tokens) copy.semantic_tokens = "(" + codes + " codes, left out)";
          navigator.clipboard.writeText(JSON.stringify(copy, null, 2)).then(function () { toast("The request is on the clipboard (music codes left out)"); })
            .catch(function (e) { toast("Not copied: " + e.message, true); });
        }
      });
    }).catch(function (e) { close(); toast(e.message, true); });
  }

  // ---- HERESY 1059: "Open in Collection": the Librarian with the take in sight, flashed
  function reveal(name) {
    var here = function () { return shown().some(function (r) { return r.name === name; }); };
    var rr = rowOf(name);                             // HERESY 2294: a take of the other realm: its realm is shown first
    if (rr && !inRealm(rr)) { store(REALM_KEY, rowRealm(rr)); paintRealm(); }
    if (!here()) {                                    // out of the current view: no search, no filter, and its own workspace
      state.q = ""; state.kinds = {}; state.derived = {};
      $("collSearch").value = "";
      Array.prototype.forEach.call(document.querySelectorAll("#collFilters .is-on"), function (b) { b.classList.remove("is-on"); });
      // HERESY 2032 (Viktor 02.11.2026: «Баг со ссылкой на пространство трека. Перебрасывает во "Все пространства"»): the take's own workspace,
      // the one in hand when it holds the take; All only for a take of no workspace, or one its workspace does not show (hidden, trashed)
      var r = rowOf(name), own = ((r && r.workspaces) || []).filter(function (w) { return state.ws.indexOf(w) >= 0; }), cur = current();
      openPlace(own.length ? (own.indexOf(cur) >= 0 ? cur : own[0]) : "");
      if (!here()) state.place = "";
    }
    paint();
    bringIn(name);                                  // HERESY 1167: past the cards shown: the rows up to it come in
    var card = document.querySelector('#collGrid .coll-card[data-name="' + (window.CSS && CSS.escape ? CSS.escape(name) : name) + '"]');
    if (!card) return;
    card.scrollIntoView({ block: "center", behavior: "smooth" });
    card.classList.add("is-flash");
    setTimeout(function () { card.classList.remove("is-flash"); }, 1800);
  }

  // HERESY 1049: the title edited where it stands (Enter or leaving the field keeps it, Esc does not)
  function renameIn(span, name, after) {
    if (!span || !state.hooks.rename || span.parentNode.querySelector(".coll-title-edit")) return;
    hidePeek();
    var input = document.createElement("input"), old = span.textContent, done = false;
    input.type = "text"; input.className = "coll-title-edit"; input.value = old; input.maxLength = 80;
    input.setAttribute("aria-label", "New title");
    span.hidden = true;
    span.parentNode.insertBefore(input, span);
    var card = span.closest("[draggable]");                 // HERESY 1159: the mouse selects in the field, not drags the card
    if (card) card.draggable = false;
    input.focus(); input.select();
    function finish(save) {
      if (done) return;
      done = true;
      var text = input.value;
      if (card) card.draggable = true;
      input.remove(); span.hidden = false;
      var held = state.paintHeld; state.paintHeld = false;   // HERESY 3457b: the repaint it held back
      if (!save || text.trim() === old) { if (held) paint(); return; }
      state.hooks.rename(name, text).then(function (ok) { if (ok) return load().then(function () { if (after) after(); }); if (held) paint(); })
        .catch(function (e) { toast(e.message, true); if (held) paint(); });
    }
    input.addEventListener("keydown", function (e) {
      if (e.key === "Enter") { e.preventDefault(); finish(true); }
    });
    RuachEsc.on(input, function () { finish(false); });
    input.addEventListener("blur", function () { finish(true); });
  }

  // HERESY 1726 (Viktor 22.10.2026: «Песок на карточке имеет предсказуемый паттерн»): where a card's gold grain starts, from its name, so neighbours differ
  function sandAt(name) {
    var h = 2166136261;
    for (var k = 0; k < String(name).length; k++) { h ^= String(name).charCodeAt(k); h = Math.imul(h, 16777619); }
    return ' style="--sand-x:' + ((h >>> 0) % 320) + "px;--sand-y:" + ((h >>> 9) % 320) + 'px"';
  }
  // HERESY 1731 (Viktor 22.10.2026, the playlist): its takes in his order, apart from the workspaces; its view in the Librarian and in a window
  var plWin = null;
  // HERESY 1814 (Plenio's presets, our marks): «Play only» a mark; the playlist keeps every take, the playing goes through the marked ones
  state.plOnly = recall("yue2.plOnly") || "";
  function plMatches(n) {
    var r = rowOf(n), k = state.plOnly;
    if (!k || !r) return !k;
    return k === "like" ? r.rating > 0 : k === "star" ? favOf(n, r) : markOf(n, k === "fire" ? "fire" : "gem");
  }
  // HERESY 2042: a whole workspace in the playlist, one entry («@ws:» and its name): every take of it and its sections (the hidden ones not), oldest first
  var PL_WS = "@ws:";
  function plWs(n) { return n && String(n).indexOf(PL_WS) === 0 ? String(n).slice(PL_WS.length) : ""; }
  function plWsTakes(w) { return state.rows.filter(function (r) { return inTree(r, w) && !r.hidden; }).sort(function (a, b) { return (a.created || 0) - (b.created || 0); }); }
  function plExpand(list) {
    var out = [], seen = {};
    (list || []).forEach(function (n) {
      var w = plWs(n);
      (w ? plWsTakes(w).map(function (r) { return r.name; }) : [n]).forEach(function (x) { if (!seen[x]) { seen[x] = 1; out.push(x); } });
    });
    return out;
  }
  function plFirst(n) { var w = plWs(n), t = w ? plWsTakes(w)[0] : null; return w ? (t ? t.name : "") : n; }
  // HERESY 2050: albums. An album open: its own takes; Everything: the playlist's own, then every album's not among them («Корень видит все треки»)
  state.plAlbum = recall("yue2.plAlbum") || "";
  state.plTags = [];
  function plAlbumOf(n) { return (state.albums || []).filter(function (a) { return a.name === n; })[0] || null; }
  function plAlbumOpen() { var a = state.plAlbum ? plAlbumOf(state.plAlbum) : null; if (!a && state.plAlbum) state.plAlbum = ""; return a; }
  function plList() {
    var a = plAlbumOpen();
    if (a) return plExpand(a.items);                   // HERESY 2058: an album may hold a whole workspace, as the root does
    var out = plExpand(state.playlist);
    (state.albums || []).forEach(function (x) { plExpand(x.items).forEach(function (n) { if (out.indexOf(n) < 0) out.push(n); }); });
    return out;
  }
  function plRootCount() {                             // HERESY 2058: the root's whole list, whatever album is open (the tags never cut the list it plays from)
    var keep = state.plAlbum;
    state.plAlbum = "";
    var n = plList().length;
    state.plAlbum = keep;
    return n;
  }
  function plStyle(n) { var t = state.hooks.findTake ? state.hooks.findTake(n) : null; return fold((t && t.style) || ""); }
  // HERESY 2058 (the audit of 04.11.2026: the count by whole parts, the filter by a piece of text): a ticked tag is one of the style's parts, as the
  // overlay counts them, so «rock» no longer finds «punk rock»
  function plParts(n) { var out = {}; plStyle(n).split(/[,.;\n]+/).forEach(function (p) { p = p.replace(/\s+/g, " ").trim(); if (p) out[p] = 1; }); return out; }
  function plTagOk(n) { if (!state.plTags.length) return true; var s = plParts(n); return state.plTags.every(function (t) { return !!s[t]; }); }
  function plTags() {                                    // the styles' parts of the takes in view, by how often they come
    var c = {};
    plList().forEach(function (n) {
      var seen = {};
      plStyle(n).split(/[,.;\n]+/).forEach(function (p) {
        p = p.replace(/\s+/g, " ").trim();
        if (p.length < 2 || p.length > 40 || /^no\s/.test(p) || seen[p]) return;
        seen[p] = 1; c[p] = (c[p] || 0) + 1;
      });
    });
    return Object.keys(c).sort(function (x, y) { return c[y] - c[x] || x.localeCompare(y); }).slice(0, 48).map(function (k) { return [k, c[k]]; });
  }
  function plPlayOrder(current) { return plList().filter(function (n) { return n === current || (plMatches(n) && plTagOk(n)); }); }
  function plRows() {
    var by = {}; state.rows.forEach(function (r) { by[r.name] = r; });
    var a = plAlbumOpen(), rows;
    var entry = function (n) { var w = plWs(n); return w ? { ws: w, name: n, takes: plWsTakes(w) } : by[n]; };   // HERESY 2058: a whole workspace in an album too
    if (a) rows = a.items.map(entry).filter(Boolean);
    else {
      rows = (state.playlist || []).map(entry).filter(Boolean);
      var own = plExpand(state.playlist);
      (state.albums || []).forEach(function (x) { x.items.forEach(function (n) {
        if (rows.some(function (r) { return r.name === n; })) return;
        if (plWs(n)) rows.push(Object.assign(entry(n), { inAlbum: x.name }));   // HERESY 2058
        else if (own.indexOf(n) < 0 && by[n]) rows.push(Object.assign({}, by[n], { inAlbum: x.name }));
      }); });
    }
    return state.plTags.length ? rows.filter(function (r) { return r.ws ? r.takes.some(function (t) { return plTagOk(t.name); }) : plTagOk(r.name); }) : rows;
  }
  function plCovers(names, pick) {
    var one = pick && names.indexOf(pick) >= 0 && window.HeresyArt ? window.HeresyArt.url(pick) : "";   // HERESY 2058: the cover chosen, square and alone
    if (one) return '<img alt="" loading="lazy" src="' + esc(one) + '" />';
    var art = names.map(function (n) { return window.HeresyArt ? window.HeresyArt.url(n) : ""; }).filter(Boolean);
    if (!art.length) return '<span class="pl-nocover">' + ico("music") + "</span>";
    if (art.length < 4) return '<img alt="" loading="lazy" src="' + esc(art[0]) + '" />';
    return '<span class="pl-mosaic">' + art.slice(0, 4).map(function (u) { return '<img alt="" loading="lazy" src="' + esc(u) + '" />'; }).join("") + "</span>";
  }
  function plAlbumsHtml() {
    var tile = function (key, label, names, own) {
      var on = (state.plAlbum || "") === key, al = own ? plAlbumOf(key) : null;
      return '<button type="button" class="pl-album' + (on ? " is-on" : "") + '" data-pl-album="' + esc(key) + '"' + (own ? ' data-pl-album-own="1"' : "") + ">" +
        '<span class="pl-album-cover">' + plCovers(names, al && al.cover) + "</span><span class=\"pl-album-name\"" + (own ? ' translate="no"' : "") + ">" + esc(label) + '</span><span class="pl-album-n mono">' + names.length + "</span>" +
        // HERESY 2058 (the audit: renaming and deleting only by a right click): an album's ⋯ in sight on its tile
        (own ? '<span class="pl-album-more" data-pl-album-menu="' + esc(key) + '" role="button" aria-label="More" data-tip="Rename, its cover, delete">' + ico("ellipsis") + '</span>' : "") + "</button>";
    };
    var keep = state.plAlbum; state.plAlbum = ""; var all = plList(); state.plAlbum = keep;
    return '<div class="pl-albums">' + tile("", tr("Everything"), all, false) + (state.albums || []).map(function (a) { return tile(a.name, a.name, plExpand(a.items), true); }).join("") +
      '<button type="button" class="pl-album pl-album-new" data-pl-album-new="1"><span class="pl-album-cover"><span class="pl-nocover">+</span></span><span class="pl-album-name">' + esc(tr("New album")) + "</span></button></div>";
  }
  function plAlbumNew(names) {
    return askName(tr("A new album") + (names && names.length ? "\n\n" + tr("{0} takes go into it.").replace("{0}", names.length) : ""), "", { ok: "Make it", placeholder: "its name", max: 60 }).then(function (n) {
      n = String(n || "").trim();
      if (!n) return false;
      return plOp({ op: "album-create", album: n, names: names || [] }, tr("Album “{0}” made").replace("{0}", n)).then(function (ok) { if (ok && !names) { state.plAlbum = n; store("yue2.plAlbum", n); plChanged(); } return ok; });
    });
  }
  function plAlbumMenu(names) {                          // the take menu's albums under Add to playlist
    var items = (state.albums || []).map(function (a) { return { label: "\u25a3 " + a.name, raw: true, action: function () { plOp({ op: "album-add", album: a.name, names: names, where: "last" }, tr("Into the album “{0}”: {1}").replace("{0}", a.name).replace("{1}", names.length)); } }; });
    return [{ sep: true }].concat(items).concat([{ label: "New album\u2026", action: function () { plAlbumNew(names); } }]);
  }
  function plAlbumTileMenu(name, x, y) {
    if (!window.HeresyMenu || !name) return;
    window.HeresyMenu.open(x, y, [
      { head: name },
      { icon: "Aa", label: "Rename the album\u2026", action: function () {
        askName(tr("Rename the album “{0}”").replace("{0}", name), name, { ok: "Rename", max: 60 }).then(function (to) {
          to = String(to || "").trim();
          if (to && to !== name) plOp({ op: "album-rename", album: name, to: to }).then(function (ok) { if (ok && state.plAlbum === name) { state.plAlbum = to; store("yue2.plAlbum", to); plChanged(); } });
        });
      } },
      { icon: "\u25a3", label: "Cover from\u2026", hint: "Which take's cover is the album's; Automatic: its takes' first covers, as before", action: function () { plAlbumCover(name); } },   // HERESY 2058
      { sep: true },
      { icon: "\ud83d\uddd1", label: "Delete the album\u2026", danger: true, action: function () {
        // HERESY 2130 (the audit of 06.11.2026): the promise is kept by the lab now (album-delete puts a take only in this album at the playlist's end), and
        // the dialog says how many that is
        var a = plAlbumOf(name), seen = {};
        plExpand(state.playlist).forEach(function (n) { seen[n] = 1; });
        (state.albums || []).forEach(function (x) { if (x.name !== name) plExpand(x.items).forEach(function (n) { seen[n] = 1; }); });
        var only = a ? plExpand(a.items).filter(function (n) { return !seen[n]; }).length : 0;
        ask(tr("Delete the album “{0}”?").replace("{0}", name) + "\n\n" + tr("Its takes stay in the library and in the playlist; only the album goes.") +
            (only ? "\n" + tr(only === 1 ? "1 of them is in no other album and not in the playlist yet: it goes to the playlist's end, so Everything keeps it." : "{0} of them are in no other album and not in the playlist yet: they go to the playlist's end, so Everything keeps them.").replace("{0}", only) : ""),
            { ok: "Delete the album" }).then(function (yes) {
          if (yes) plOp({ op: "album-delete", album: name }).then(function () { if (state.plAlbum === name) { state.plAlbum = ""; store("yue2.plAlbum", ""); plChanged(); } });
        });
      } }
    ]);
  }
  // HERESY 2058 (Viktor 03.11.2026: «1:1 обложку, которую подгружаем из обложек треков»): the album's cover chosen from its takes' covers, square;
  // Automatic, the mosaic of its first covers, stays while none is chosen
  function plAlbumCover(name) {
    var a = plAlbumOf(name);
    if (!a || !window.HeresyDialog) return;
    var art = plExpand(a.items).filter(function (n) { return window.HeresyArt && window.HeresyArt.url(n); });
    if (!art.length) return toast(tr("None of its takes has a cover yet"), true);
    var items = art.map(function (n) { var r = rowOf(n); return { value: n, label: r ? r.title : n, current: a.cover === n }; });
    window.HeresyDialog.choose(tr("The cover of the album “{0}”").replace("{0}", name) + "\n\n" + tr("One of its takes' covers, square; Automatic: its first covers, as before."), items,
      { more: [{ label: tr("Automatic"), value: "__auto" }], cancel: "Cancel", filter: "Filter the takes" }).then(function (v) {
      if (!v) return;
      plOp({ op: "album-cover", album: name, take: v === "__auto" ? "" : v }, v === "__auto" ? tr("The album's cover: automatic") : tr("The album's cover chosen"));
    });
  }
  // HERESY 2058: the album tile a card is held over, lit
  function plDropMark(tl) {
    Array.prototype.forEach.call(document.querySelectorAll(".pl-album.is-drop"), function (x) { if (x !== tl) x.classList.remove("is-drop"); });
    if (tl) tl.classList.add("is-drop");
  }
  // HERESY 2058 (the audit: the tags' overlay closed only by its own button): closed by a click away and by Esc too, as the Studio's other overlays
  var plTagsWatched = false;
  function plTagsWatch() {
    if (plTagsWatched) return;
    plTagsWatched = true;
    document.addEventListener("mousedown", function (e) {
      Array.prototype.forEach.call(document.querySelectorAll(".pl-tags-pop:not([hidden])"), function (p) { if (!p.parentNode.contains(e.target)) p.hidden = true; });
    }, true);
    var tagsUp = function () { return Array.prototype.filter.call(document.querySelectorAll(".pl-tags-pop:not([hidden])"), function (p) { return p.getClientRects().length > 0; }); };
    RuachEsc.on(function () { return tagsUp().length > 0; }, function () { tagsUp().forEach(function (p) { p.hidden = true; }); }, { over: true, id: "tags" });
  }
  function plWsCard(r) {
    var secs = r.takes.reduce(function (a, t) { return a + (+t.seconds || 0); }, 0), now = state.hooks.playing ? state.hooks.playing() : {};
    var mine = r.takes.some(function (t) { return t.name === now.name; }), on = mine && now.playing;
    return '<article class="pl-card pl-ws' + (mine ? " is-current" : "") + '" draggable="' + !r.inAlbum + '" data-pl="' + esc(r.name) + '">' +   // HERESY 2058: an album's in Everything stays put
      '<button type="button" class="pl-play' + (on ? " is-playing" : "") + '" data-pl-play="' + esc(r.name) + '" aria-label="' + (on ? "Pause" : "Play") + '">' + ico(on ? "pause" : "play") + "</button>" +
      '<div class="pl-main"><div class="pl-title" translate="no">\u25a6 ' + esc(r.ws) + "</div>" +
      '<div class="pl-meta"><span>' + r.takes.length + " " + (r.takes.length === 1 ? tr("take") : tr("takes")) + "</span> · <span>" + state.hooks.clock(secs) + "</span> · <span>" + tr("a whole workspace") + "</span></div>" +
      '<div class="pl-marks">' + (r.inAlbum ? '<span class="pl-in-album" translate="no" title="' + esc(tr("In the album “{0}”").replace("{0}", r.inAlbum)) + '">\u25a3 ' + esc(r.inAlbum) + "</span>"   // HERESY 2058
        : '<button type="button" class="pl-out" data-pl-out="' + esc(r.name) + '" title="' + esc(tr(plAlbumOpen() ? "Out of the album, whole (the workspace and its takes stay)" : "Out of the playlist, whole (the workspace and its takes stay)")) +
          '" aria-label="' + esc(tr(plAlbumOpen() ? "Out of the album, whole (the workspace and its takes stay)" : "Out of the playlist, whole (the workspace and its takes stay)")) + '">✕</button>') + "</div></div>" +
      '<div class="pl-cover"><span class="pl-nocover">' + ico("music") + "</span></div></article>";
  }
  function plCard(r) {
    if (r.ws) return plWsCard(r);                        // HERESY 2042
    var now = state.hooks.playing ? state.hooks.playing() : {}, mine = now.name === r.name, on = mine && now.playing, art = window.HeresyArt ? window.HeresyArt.url(r.name) : "";
    var mk = function (lit, icon, tip, own) { return '<span class="pl-mark' + (lit ? " is-on" : "") + '"' + (own ? ' translate="no"' : "") + ' title="' + esc(tip) + '">' + ico(icon) + "</span>"; };
    var when = state.hooks.when ? state.hooks.when(r.created, r.name) : "<span>" + esc(r.created ? state.hooks.ago(r.created, r.name) : "") + "</span>";
    return '<article class="pl-card' + (mine ? " is-current" : "") + '" draggable="' + !r.inAlbum + '" data-pl="' + esc(r.name) + '">' +   // HERESY 2050: an album's take in Everything stays put
      '<button type="button" class="pl-play' + (on ? " is-playing" : "") + '" data-pl-play="' + esc(r.name) + '" aria-label="' + (on ? "Pause" : "Play") + '">' + ico(on ? "pause" : "play") + "</button>" +
      '<div class="pl-main"><div class="pl-title" translate="no">' + esc(r.title) + "</div>" +
      '<div class="pl-meta">' + when + (r.seconds ? " · <span>" + state.hooks.clock(r.seconds) + "</span>" : "") + (r.cot ? " · <span>" + esc(cotWord(r.cot)) + "</span>" : "") + "</div>" +
      '<div class="pl-marks">' + mk(r.rating > 0, "like", "Liked") + mk(markOf(r.name, "fire"), "flame", "On fire") + mk(markOf(r.name, "gem"), "gem", "A gem") + mk(r.rating < 0, "dislike", "Disliked") + mk(favOf(r.name, r), "star", "Favourite") +
      mk(!!r.note, "note", r.note ? String(r.note).slice(0, 160) : "Without a note", !!r.note) +
      (r.inAlbum ? '<span class="pl-in-album" translate="no" title="' + esc(tr("In the album “{0}”").replace("{0}", r.inAlbum)) + '">\u25a3 ' + esc(r.inAlbum) + "</span>"   // HERESY 2050
        : '<button type="button" class="pl-out" data-pl-out="' + esc(r.name) + '" title="' + esc(plAlbumOpen() ? tr("Out of the album (the take stays)") : "Out of the playlist (the take stays)") + '" aria-label="' +
          esc(plAlbumOpen() ? tr("Out of the album (the take stays)") : "Out of the playlist (the take stays)") + '">✕</button>') + "</div></div>" +
      '<div class="pl-cover">' + (art ? '<img alt="" loading="lazy" src="' + esc(art) + '" />' : '<span class="pl-nocover">' + ico("music") + "</span>") + "</div></article>";
  }
  function plHtml() {
    var rows = plRows(), tags = state.plTags.length;
    return plAlbumsHtml() + '<div class="pl-head"><button type="button" class="btn small primary" data-pl-go="1"' + (rows.length ? "" : " disabled") + ">Play from the top</button>" +
      '<button type="button" class="btn ghost small" data-pl-shuffle="1"' + (rows.length > 1 ? "" : " disabled") + ' title="A deck\'s shuffle: every take to a new place">Shuffle the deck</button>' +
      '<label class="pl-only" title="Only the takes with this mark play; the playlist keeps every take"><span>Play only</span><select data-pl-only="1">' +   // HERESY 1814
      [["", "every take"], ["like", "Liked"], ["fire", "On fire"], ["gem", "A gem"], ["star", "Favourite"]].map(function (o) {
        return '<option value="' + o[0] + '"' + (state.plOnly === o[0] ? " selected" : "") + ">" + o[1] + "</option>"; }).join("") + "</select></label>" +
      '<span class="pl-tags-wrap"><button type="button" class="btn ghost small icon-btn pl-tags-btn' + (tags ? " is-on" : "") + '" data-pl-tags="1" aria-haspopup="dialog" aria-label="Tags" data-tip="' +   // HERESY 2050
        esc(tr("The tags of the styles here: a click filters the playlist by them, all ticked at once, and what plays with it")) + '"><svg viewBox="0 0 24 24" class="ui-ico" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M12.6 2.6a2 2 0 0 0-1.4-.6H4a2 2 0 0 0-2 2v7.2a2 2 0 0 0 .6 1.4l8.7 8.7a2.4 2.4 0 0 0 3.4 0l6.6-6.6a2.4 2.4 0 0 0 0-3.4z"/><circle cx="7.5" cy="7.5" r="1.2"/></svg>' + (tags ? '<b class="pl-tags-n mono">' + tags + "</b>" : "") + "</button>" +
        '<span class="pl-tags-pop" hidden></span></span>' +
      '<span class="pl-hint">Drag a take to its place; × takes it out of the playlist, never out of the library</span></div>' +
      (rows.length ? '<div class="pl-list">' + rows.map(plCard).join("") + "</div>"
        : '<p class="row-hint coll-empty">The playlist is empty: «Add to playlist» in a take\'s menu puts takes here</p>');
  }
  function plTagsHtml() {
    var list = plTags();
    if (!list.length) return '<span class="row-hint">' + esc(tr("No styles to read tags from here")) + "</span>";
    return list.map(function (t) { var on = state.plTags.indexOf(t[0]) >= 0; return '<button type="button" class="pl-tag' + (on ? " is-on" : "") + '" data-pl-tag="' + esc(t[0]) + '" translate="no">' + esc(t[0]) + ' <b class="mono">' + t[1] + "</b></button>"; }).join("") +
      (state.plTags.length ? '<button type="button" class="pl-tag pl-tag-clear" data-pl-tag="">' + esc(tr("Clear the tags")) + "</button>" : "");
  }
  function plHead() {                                    // the Librarian's heading, as for its other places
    // HERESY 2042: the takes it plays (a workspace's every one), the workspaces among them, the whole time
    var names = plList(), ws = ((plAlbumOpen() ? plAlbumOpen().items : state.playlist) || []).filter(plWs).length,   /* HERESY 2058: an album's whole workspaces too */ secs = names.reduce(function (a, n) { var r = rowOf(n); return a + (r ? +r.seconds || 0 : 0); }, 0);
    $("collWhere").innerHTML = " › <span>Playlist</span>" + (plAlbumOpen() ? ' › <span translate="no">' + esc(state.plAlbum) + "</span>" : "");   // HERESY 2050
    $("collNote").innerHTML = "<span>" + names.length + " takes</span>" + (ws ? " · <span>" + ws + " " + (ws === 1 ? tr("workspace") : tr("workspaces")) + "</span>" : "") +
      " · <span>" + state.hooks.clock(secs) + "</span>";
  }
  function plPaint() {                                   // paint() hands the place over here
    $("collGrid").className = "coll-grid pl-view";
    $("collGrid").innerHTML = plHtml();
    if ($("collMore")) $("collMore").hidden = true;      // the lazy rows of the place before stay out
    plBind($("collGrid"));
    plHead();
  }
  function plChanged(d, asked) {
    if (d) { state.playlist = d.playlist || []; if (d.albums) state.albums = d.albums; if (d.takes) state.rows = fresh(d.takes, asked); }   // HERESY 2050: and the albums
    if (state.place === "__playlist") paint(); else paintSide();
    if (plWin) plWin.querySelector(".pl-body").innerHTML = plHtml();
    if (state.hooks.playlistChanged) state.hooks.playlistChanged();
  }
  function plOp(body, said) {
    var asked = rateSeq;
    return api("/collection", body).then(function (d) { plChanged(d, asked); if (said) toast(said); return true; },
      function (e) { toast(e.message, true); plChanged(); return false; });
  }
  function plAdd(names, where) {
    return plOp({ op: "playlist-add", names: names, where: where }, names.length > 1 ? "Into the playlist: " + names.length : "Into the playlist");
  }
  function plNone(ws) {                                  // HERESY 3572 (A-82): a press that can start nothing says why
    var o = document.querySelector("[data-pl-only] option:checked"), only = state.plOnly && o ? tr(window.RuachI18n ? window.RuachI18n.en(o) : o.textContent) : "";
    toast(only ? tr("Nothing here to play: no take has the mark \u201cPlay only\u201d asks for ({0}). Choose \u201cevery take\u201d there to hear them all").replace("{0}", only)
      : ws ? tr("Nothing here to play: this workspace has no take now") : tr("Nothing here to play"), true);
  }
  function plPlaying(now) {                              // the play buttons follow the player, as the cards' do
    Array.prototype.forEach.call(document.querySelectorAll(".pl-card[data-pl]"), function (card) {
      var mine = card.dataset.pl === now.name, on = mine && !!now.playing, b = card.querySelector(".pl-play");
      card.classList.toggle("is-current", mine);
      if (!b) return;
      b.classList.toggle("is-playing", on);
      b.innerHTML = ico(on ? "pause" : "play");
      b.setAttribute("aria-label", on ? "Pause" : "Play");
    });
  }
  function plBind(root) {                                // the playlist's own clicks and drags, wherever its view stands
    if (root.dataset.plBound) return;
    root.dataset.plBound = "1";
    plTagsWatch();                                     // HERESY 2058
    root.addEventListener("click", function (e) {
      var am = e.target.closest("[data-pl-album-menu]");   // HERESY 2058: an album tile's ⋯: rename, its cover, delete
      if (am) { e.preventDefault(); e.stopPropagation(); var ar = am.getBoundingClientRect(); plAlbumTileMenu(am.dataset.plAlbumMenu, ar.left, ar.bottom + 2); return; }
      var b = e.target.closest("[data-pl-play]"), out = e.target.closest("[data-pl-out]");
      if (b) { var pn = plFirst(b.dataset.plPlay); if (!pn) return plNone(true); if (state.hooks.playPlaylist) state.hooks.playPlaylist(pn); return; }   // HERESY 2042: a workspace from its first
      if (out) { var oa = plAlbumOpen(); plOp(oa ? { op: "album-remove", album: oa.name, names: [out.dataset.plOut] } : { op: "playlist-remove", names: [out.dataset.plOut] }); return; }   // HERESY 2050
      if (e.target.closest("[data-pl-go]")) { var first = plPlayOrder("")[0]; if (!first) return plNone(); if (state.hooks.playPlaylist) state.hooks.playPlaylist(first, true); return; }   // HERESY 2050: the view's own
      var ab = e.target.closest("[data-pl-album]"), an = e.target.closest("[data-pl-album-new]"), tg = e.target.closest("[data-pl-tag]"), tb = e.target.closest("[data-pl-tags]");
      if (an) { plAlbumNew(null); return; }
      if (ab) { state.plAlbum = ab.dataset.plAlbum; state.plTags = []; store("yue2.plAlbum", state.plAlbum); plChanged(); return; }
      if (tb) { var pop = root.querySelector(".pl-tags-pop"); if (pop.hidden) { pop.innerHTML = plTagsHtml(); pop.hidden = false; } else pop.hidden = true; return; }
      if (tg) {
        var k = tg.dataset.plTag;
        state.plTags = k === "" ? [] : state.plTags.indexOf(k) >= 0 ? state.plTags.filter(function (x) { return x !== k; }) : state.plTags.concat([k]);
        plChanged();
        var pop2 = root.querySelector(".pl-tags-pop"); if (pop2) { pop2.innerHTML = plTagsHtml(); pop2.hidden = false; }
        return;
      }
      if (e.target.closest("[data-pl-shuffle]")) {
        var al = plAlbumOpen();
        if (al) { var sh = al.items.slice(); for (var i = sh.length - 1; i > 0; i--) { var j = Math.floor(Math.random() * (i + 1)), x2 = sh[i]; sh[i] = sh[j]; sh[j] = x2; } plOp({ op: "album-order", album: al.name, names: sh }, "Shuffled"); }
        else plOp({ op: "playlist-shuffle" }, "Shuffled");
      }
    });
    root.addEventListener("change", function (e) {        // HERESY 1814: «Play only», this viewer's own
      var x = e.target.closest && e.target.closest("[data-pl-only]");
      if (!x) return;
      state.plOnly = x.value;
      if (x.value) store("yue2.plOnly", x.value); else { try { localStorage.removeItem("yue2.plOnly"); } catch (y) { /* private */ } }
      plChanged();
    });
    root.addEventListener("contextmenu", function (e) {   // the take's own menu, as on its card
      var tile = e.target.closest("[data-pl-album-own]");   // HERESY 2050: an album's tile: rename, delete
      if (tile) { e.preventDefault(); plAlbumTileMenu(tile.dataset.plAlbum, e.clientX, e.clientY); return; }
      var card = e.target.closest(".pl-card[data-pl]");
      if (!card || !state.hooks.menu) return;
      e.preventDefault();
      state.hooks.menu(card.dataset.pl, e.clientX, e.clientY);
    });
    var drag = null, dropped = false, onTile = "";   // HERESY 2058: onTile, the album a card was let go on
    root.addEventListener("dragstart", function (e) {
      var card = e.target.closest && e.target.closest(".pl-card[data-pl]");
      if (!card) return;
      drag = card.dataset.pl; dropped = false;
      card.classList.add("is-dragging");
      // HERESY 2058b (the re-audit of 04.11.2026: a card dragged onto an album's tile with a real mouse did nothing): the drag allowed «move» alone while
      // the tile asks for «copy» (the take stays where it was and goes into the album too), and a browser drops only what the drag allows; both now
      e.dataTransfer.effectAllowed = "copyMove";
      try { e.dataTransfer.setData("text/plain", drag); } catch (x) { /* some browsers */ }
    });
    root.addEventListener("dragover", function (e) {
      var tl = drag && e.target.closest && e.target.closest("[data-pl-album-own]");   // HERESY 2058 (the audit: a card dragged onto an album's tile goes in)
      plDropMark(tl || null);
      if (tl) { e.preventDefault(); e.dataTransfer.dropEffect = "copy"; return; }
      if (!drag || !(e.target.closest && e.target.closest(".pl-list"))) return;
      e.preventDefault();
      e.dataTransfer.dropEffect = "move";
      var card = e.target.closest(".pl-card[data-pl]");
      if (!card || card.dataset.pl === drag) return;
      var box = card.getBoundingClientRect(), list = card.parentNode, moving = list.querySelector('.pl-card[data-pl="' + CSS.escape(drag) + '"]');
      if (moving) list.insertBefore(moving, e.clientY > box.top + box.height / 2 ? card.nextSibling : card);
    });
    root.addEventListener("drop", function (e) {
      if (!drag) return;
      e.preventDefault();
      var tl = e.target.closest && e.target.closest("[data-pl-album-own]");   // HERESY 2058: on an album's tile: into it, not a new order
      if (tl) onTile = tl.dataset.plAlbum; else dropped = true;
    });
    root.addEventListener("dragend", function (e) {
      if (!drag) return;
      var held = drag, into = onTile, inAl = plAlbumOpen();
      drag = null; onTile = ""; plDropMark(null);
      if (into) {                                      // HERESY 2058: let go on an album's tile: into that album, the list as it was
        plChanged();
        if (!inAl || inAl.name !== into) plOp({ op: "album-add", album: into, names: [held], where: "last" }, tr("Into the album “{0}”: {1}").replace("{0}", into).replace("{1}", 1));
        return;
      }
      var list = root.querySelector(".pl-list"), pl = state.playlist || [];
      if (!list || !dropped) { plChanged(); return; }   // let go outside the list (or Esc): back where it was
      var order = Array.prototype.map.call(list.querySelectorAll(".pl-card[data-pl]"), function (x) { return x.dataset.pl; });
      Array.prototype.forEach.call(list.querySelectorAll(".is-dragging"), function (x) { x.classList.remove("is-dragging"); });
      var oal = plAlbumOpen();                          // HERESY 2050: an album's own order; in Everything the playlist's own (an album's takes stay put)
      if (oal) { if (order.join("\n") !== oal.items.join("\n") && !state.plTags.length) plOp({ op: "album-order", album: oal.name, names: order }); return; }
      order = order.filter(function (n) { return pl.indexOf(n) >= 0; });
      var drawn = pl.filter(function (n) { return order.indexOf(n) >= 0; });
      if (order.join("\n") === drawn.join("\n")) return;
      plOp({ op: "playlist-order", names: order.concat(pl.filter(function (n) { return order.indexOf(n) < 0; })) });
    });
  }
  function plOpen() {                                    // the playlist in a window of its own (the player's last button)
    if (plWin) return;
    var back = document.createElement("div");
    back.className = "cmp-back pl-back";
    back.innerHTML = '<div class="cmp-box pl-box" role="dialog" aria-modal="true" aria-label="Playlist"><div class="cmp-head"><div class="cmp-title">Playlist</div>' +
      '<button type="button" class="btn ghost small" data-pl-close="1">Close</button></div><div class="pl-body"></div></div>';
    document.body.appendChild(back);
    plWin = back;
    var body = back.querySelector(".pl-body");
    body.innerHTML = plHtml();
    plBind(body);
    var shut = function () { back.remove(); plWin = null; };
    RuachEsc.on(back, shut);
    back.addEventListener("mousedown", function (e) { if (e.target === back) shut(); });
    back.querySelector("[data-pl-close]").addEventListener("click", shut);
  }
  // HERESY 1825: the note's button, on every card: its own colour with a note (its words as the tip), grey without one; a click opens its window
  function noteBtn(r, attr) {
    return '<button type="button" class="coll-act coll-note' + (r.note ? " coll-hasnote" : "") + '" ' + attr + ' aria-label="' + (r.note ? "Has a note" : "Note…") +
      '" data-tip="' + esc(r.note ? String(r.note).slice(0, 300) : NOTE_NONE) + '"' + (r.note ? ' translate="no" data-tip-own="1"' : "") + ">" + ico("note") + "</button>";
  }
  var NOTE_NONE = "No note yet: a click writes one";
  var NOTE_ICE = "Frozen with its workspace: its note is read, never changed (unfreeze the workspace first)";   // HERESY 2128
  // HERESY 2128 (the audit of 06.11.2026): a refusal said, and the window opened again with the text as typed (it was lost with the window); a frozen
  // take's note is not offered to change (the lab refuses it)
  function editNote(name, title, typed) {             // the same window as the menu's «Note…», its text 2 pt larger
    if (!window.HeresyDialog) return Promise.resolve();
    var had = note(name), h = state.hooks || {}, t = h.findTake ? h.findTake(name) : null, r = rowOf(name);
    if (r && r.frozen) { toast(NOTE_ICE, true); return Promise.resolve(); }
    return window.HeresyDialog.prompt("A note on “" + (title || (t && (t.title || t.name)) || name) + "”\n\nEmpty removes it.", typed !== undefined ? typed : had,
      { ok: "Keep the note", max: 6000, area: true, rows: 6, cls: "hd-note" }).then(function (v) {
      if (v === null || v === had) return;
      return setNote(name, v).catch(function (e) {
        toast("Not saved: " + ((e && e.message) || String(e)), true);
        return editNote(name, title, v);
      });
    });
  }
  // HERESY 1044: a note on a take (the take card edits it)
  function note(name) { var r = rowOf(name); return r ? r.note || "" : ""; }
  // HERESY 2128 (the audit of 06.11.2026): a note on its way is held against every list older than the lab's answer (fresh), and once answered it is
  // held as the marks are (1802), so a 👍 asked before it and answered after it never puts the old note back. The answer that is not the last one
  // sent for the take does neither. A refusal still goes to the caller (the sheet, the take's head, the compare's note say it)
  function setNote(name, text, keep) {                 // keep (HERESY 2158): with keepalive, the page going hidden
    var p = notePend[name] || (notePend[name] = {}), n = noteSent[name] = (noteSent[name] || 0) + 1, asked = rateSeq;
    var last = function () { return noteSent[name] === n; }, done = function () { var q = notePend[name]; if (last() && q && !q.timer) delete notePend[name]; };
    p.text = text;                                     // a sheet's timer still waiting sends the newest text when it fires
    p.flight = api("/collection", { op: "note", names: [name], text: text }, keep).then(function (d) {
      if (last()) hold(name, "note", text);
      done();
      state.rows = d.takes ? fresh(d.takes, asked) : state.rows; paint();
    }, function (e) { done(); throw e; });
    return p.flight;
  }
  // the sheet's note: its own timer a take (a key in another take's sheet cancels nothing), sent at once when the sheet closes, gives way to
  // another take's, or a 👍, 👎, ⭐ or a rename is clicked in it
  function noteSay(name, text, bad) {
    var el = $("sheetNoteState");
    if (sheetName !== name || !el) return;
    el.textContent = text;
    el.classList.toggle("is-bad", !!bad);
  }
  // HERESY 2128 (the audit of 06.11.2026: «Отказ сохранить заметку проглатывается»): a refusal (a frozen take, a read-only window, the lab away) is
  // said where the note was typed, and once by a toast; the status no longer stays «…» for ever
  var noteBad = {};
  function noteSave(name, text, keep) {
    noteSay(name, "…");
    return setNote(name, text, keep).then(function () {
      delete noteBad[name];
      if (!(notePend[name] && notePend[name].timer)) noteSay(name, "saved");
      return true;
    }, function (e) {
      var why = (e && e.message) || String(e), r = rowOf(name);
      if (keep) noteJournal("failed", 1, why);         // HERESY 2158: sent as the page went hidden, refused
      noteSay(name, "not saved: " + why, true);
      if (!noteBad[name] || sheetName !== name) toast("The note on \u201c" + (r ? r.title : name) + "\u201d is not saved: " + why, true);
      noteBad[name] = 1;
      return false;
    });
  }
  function noteQueue(name, text) {
    var p = notePend[name] || (notePend[name] = {});
    clearTimeout(p.timer);
    p.text = text;
    noteSay(name, "…");
    p.timer = setTimeout(function () { var q = notePend[name] || p; q.timer = 0; noteSave(name, q.text); }, 900);
  }
  function noteFlush(name, keep) {
    var p = notePend[name];
    if (!p) return Promise.resolve(true);
    if (p.timer) { clearTimeout(p.timer); p.timer = 0; return noteSave(name, p.text, keep); }
    return p.flight ? p.flight.then(function () { return true; }, function () { return false; }) : Promise.resolve(true);
  }
  // HERESY 2158 (the audit's review of 2128, 06.11.2026): a note typed within its 0.9 s before an F5 or a closed tab was lost with its timer. The page
  // going hidden sends every note still waiting at once, with keepalive (the page lives on: its answer is read as ever); the page going away (pagehide,
  // which comes first on a reload) sends them by sendBeacon. The beacon names no page instance: a keepalive write that named it would reach the lab
  // after the lease's own release, and the lab gives a free lease to whoever writes (lease.py), so the reloaded page would find its own dead
  // instance holding it; a read-only window sends nothing (2081). What went is kept on this device by a hash of its text (ruach.notesLeft, never
  // mirrored), and the next load reads the lab: a note that is not there, or a beacon the browser would not queue, is said in the debug journal
  var LEFT_KEY = "ruach.notesLeft";
  function noteHash(t) { var h = 2166136261; t = String(t || ""); for (var i = 0; i < t.length; i++) { h ^= t.charCodeAt(i); h = Math.imul(h, 16777619) >>> 0; } return h.toString(36) + "." + t.length; }
  function noteJournal(what, n, why) {
    var D = window.HeresyDebug;
    if (!D || !D.note) return;
    D.note({ k: "note-flush", what: what, n: n, why: String(why || "").slice(0, 120) });   // never the note's words nor the take's name
    if (what !== "failed" && D.flush) D.flush();
  }
  function notesLeaving() {
    var L = window.ruachLease, mine = !L || !L.mayWrite || L.mayWrite(), left = {}, unsent = 0;
    Object.keys(notePend).forEach(function (name) {
      var p = notePend[name];
      if (!p || !p.timer) return;                      // on its way already (its keepalive or the sheet's own), or answered
      clearTimeout(p.timer); p.timer = 0;
      var ok = false;
      try {
        ok = mine && !!navigator.sendBeacon && navigator.sendBeacon("/lab/collection",
          new Blob([JSON.stringify({ op: "note", names: [name], text: p.text })], { type: "application/json" }));
      } catch (e) { ok = false; }
      left[name] = { h: noteHash(p.text), sent: ok, ro: !mine };
      if (!ok) unsent++;
    });
    if (!Object.keys(left).length) return;
    store(LEFT_KEY, JSON.stringify({ at: Date.now(), notes: left }));
    if (unsent) noteJournal(mine ? "not queued" : "read-only", unsent, mine ? "sendBeacon queued nothing as the page went" : "a read-only window sends no write");
  }
  function notesLeftCheck(rows) {                      // the next load: what went as the last page went, held to the lab's answer
    var raw = recall(LEFT_KEY), rec = null;
    if (!raw) return;
    try { localStorage.removeItem(LEFT_KEY); } catch (e) { /* private */ }
    try { rec = JSON.parse(raw); } catch (e) { rec = null; }
    if (!rec || !rec.notes || typeof rec.notes !== "object") return;
    var by = {}, lost = 0, unsent = 0;
    (rows || []).forEach(function (r) { by[r.name] = r; });
    Object.keys(rec.notes).forEach(function (name) {
      var x = rec.notes[name] || {};
      if (!x.sent) { unsent++; return; }
      if (!by[name] || noteHash(by[name].note || "") !== x.h) lost++;
    });
    if (unsent) noteJournal("not sent", unsent, "the last page went with a note it could not send");
    if (lost) noteJournal("not on the lab's disk", lost, "a note sent as the last page went is not what the lab holds");
  }
  window.addEventListener("pagehide", notesLeaving);
  document.addEventListener("visibilitychange", function () {
    if (document.visibilityState !== "hidden") return;
    Object.keys(notePend).forEach(function (name) { if (notePend[name] && notePend[name].timer) noteFlush(name, true); });
  });

  // for the takes column: hidden ones stay out of it
  function isHidden(name) { var r = rowOf(name); return !!(r && r.hidden); }
  // HERESY 1162 (Viktor: «снимать её при первом же проигрывании трека»): the first play takes a take's freshness off
  function isFresh(name) { var r = rowOf(name); return !!(r && r.fresh); }
  function markPlayed(name) {
    var r = rowOf(name);
    if (!r || !r.fresh) return;
    r.fresh = false;
    Array.prototype.forEach.call(document.querySelectorAll('.is-fresh[data-name="' + (window.CSS && CSS.escape ? CSS.escape(name) : name) + '"]'),
      function (el) { el.classList.remove("is-fresh"); });
    api("/collection", { op: "played", names: [name] }).catch(function () { r.fresh = true; });
  }

  // ---------------------------------------------------------------- HERESY 2402: a Narrator's book, one card
  // (Viktor 11.11.2026 on the mockup narrator-book-mockup.png: «Одобрил твой макет. Огонь»): a book read with [split] lands part by part, each part a
  // take of its own and the child of the part before it (HERESY 2344); the Library shows the book as one card and keeps its parts off the grid. A
  // click opens it over the page: its cover, its name, its parts' reactions summed, a strip of its parts by their length (a click plays that part),
  // Play the book through, and its parts as the Library's own cards in two columns (the first half down the left, the rest down the right), each
  // with its reactions, note and marks, every button of a card doing what it does on the grid. Esc or a click beside it closes it; the player plays on.
  var BOOK = { open: "", through: "", bound: false, back: null };
  function bookOf(r) { return r && r.book && r.book.run ? r.book : null; }
  function bookParts(run) {
    return state.rows.filter(function (r) { var b = bookOf(r); return b && b.run === run; })
      .sort(function (a, b) { return (a.book.k || 0) - (b.book.k || 0) || (a.created || 0) - (b.created || 0); });
  }
  function books(rows) {
    var seen = {};
    return rows.reduce(function (out, r) {
      var b = bookOf(r);
      if (!b) out.push(r);
      else if (!seen[b.run]) { seen[b.run] = 1; out.push({ bookCard: true, name: "book:" + b.run, run: b.run, title: b.title || r.title, first: r }); }
      return out;
    }, []);
  }
  function cardOf(r) { bookBind(); return r.bookCard ? bookCardHtml(r) : cardHtml(r); }
  function bookSum(parts) {
    var s = { secs: 0, like: 0, fav: 0, dis: 0, none: 0 };
    parts.forEach(function (r) {
      s.secs += r.seconds || 0;
      if (r.rating > 0) s.like++;
      if (r.rating < 0) s.dis++;
      if (r.favorite) s.fav++;
      if (!r.rating && !r.favorite && !reactOf(r.name)) s.none++;
    });
    return s;
  }
  // a phrase with a number in it, from the Narrator's own table in the page's language (the catalogs' pattern for «of {#0}» took half of it)
  var BOOKW = { "a book of {#0} parts": "reader.book.parts", "from part {#0}": "reader.book.from", "unmarked {#0}": "reader.book.unmarked" };
  function bookT(en, n) {
    var W = window.RuachReaderWords, lang = String(document.documentElement.lang || "en").slice(0, 2), s = tr(en);
    if (W && BOOKW[en] && W.langs) { var row = W.table(BOOKW[en]), i = W.langs.indexOf(lang); s = i > 0 && row[i] ? row[i] : en; }
    s = s.split("{#0}").join(String(n));
    return window.RuachCount ? window.RuachCount.agree(s, window.RuachI18n ? window.RuachI18n.lang() : "en") : s;   // HERESY 3572: under translate="no", so its count agrees here
  }
  function bookNow(parts) {
    var now = state.hooks.playing ? state.hooks.playing() : {}, k = -1;
    parts.forEach(function (r, i) { if (r.name === now.name) k = i; });
    return { k: k, playing: k >= 0 && !!now.playing };
  }
  function bookClock(t) { return state.hooks.clock ? state.hooks.clock(t) : Math.round(t) + " s"; }
  function bookCardHtml(x) {
    var parts = bookParts(x.run), s = bookSum(parts), h = state.hooks, n = bookNow(parts);
    var art = window.HeresyArt ? window.HeresyArt.url(x.first.name) : "";
    return '<article class="coll-card coll-book' + (n.playing ? " is-current" : "") + '" data-book="' + esc(x.run) + '">' +
      '<button type="button" class="coll-play' + (n.playing ? " is-playing" : "") + '" data-book-play="' + esc(x.run) + '" aria-label="' + esc(n.playing ? tr("Pause") : tr("Play the book through")) + '">' + ico(n.playing ? "pause" : "play") + "</button>" +
      '<div class="coll-body"><div class="coll-title"><span class="coll-title-text" data-book-open="' + esc(x.run) + '" translate="no">📖 ' + esc(x.title) + "</span></div>" +
      '<div class="coll-meta">' + (h.when ? h.when(x.first.created, x.first.name) : "") + " · <span>" + esc(bookClock(s.secs)) + "</span> · " + '<span translate="no">' + esc(bookT("a book of {#0} parts", parts.length)) + "</span></div>" +
      '<div class="coll-badges">' + badge(tr("book"), "k-book") + realmBadge(x.first) + (x.first.no_train ? badge("never for training", "k-notrain") : "") +
      x.first.workspaces.map(function (w) { return wsBadge(w); }).join("") + "</div></div>" +
      (art ? '<button type="button" class="coll-art" data-book-open="' + esc(x.run) + '" style="background-image:url(&quot;' + esc(art) + '&quot;)" aria-label="' + esc(tr("The Narrator's book")) + '"></button>' : "") +
      '<div class="coll-acts cb-acts"><span class="cb-sum" translate="no">' + (s.like ? "👍 " + s.like + " " : "") + (s.fav ? "⭐ " + s.fav + " " : "") + (s.dis ? "👎 " + s.dis : "") + "</span>" +
      '<button type="button" class="btn ghost small" data-book-open="' + esc(x.run) + '" translate="no">' + esc(bookT("a book of {#0} parts", parts.length)) + " ↗</button></div></article>";
  }
  function bookHtml(run) {
    var parts = bookParts(run);
    if (!parts.length) return "";
    var first = parts[0], s = bookSum(parts), h = state.hooks, n = bookNow(parts), art = window.HeresyArt ? window.HeresyArt.url(first.name) : "";
    var title = (first.book && first.book.title) || first.title, rows = Math.ceil(parts.length / 2), at = 0;
    var segs = parts.map(function (r, i) {
      var t0 = at; at += r.seconds || 0;
      var label = (r.book.k || i + 1) + " · " + String(r.title || "").split(" · ").slice(-1)[0] + " · " + bookClock(r.seconds || 0);
      return '<button type="button" class="cb-seg' + (i === n.k ? " is-now" : "") + (r.rating > 0 ? " is-liked" : r.rating < 0 ? " is-dis" : "") + '" data-book-part="' + esc(r.name) + '" style="flex:' +
        Math.max(1, Math.round(r.seconds || 1)) + ' 1 0" title="' + esc(label) + '" aria-label="' + esc(label) + '"><i>' + (r.book.k || i + 1) + "</i></button>";
    }).join("");
    return '<div class="ds-box coll-bookbox" role="dialog" aria-modal="true" aria-label="' + esc(title) + '">' +
      '<div class="cb-head"><div class="cb-cover"' + (art ? ' style="background-image:url(&quot;' + esc(art) + '&quot;)"' : "") + ">" + (art ? "" : "📖") + "</div>" +
      '<div class="cb-what"><div class="sheet-title" translate="no">' + esc(title) + "</div>" +
      '<div class="coll-meta"><span>' + esc(tr("The Narrator's book")) + "</span> · " + '<span translate="no">' + esc(bookT("a book of {#0} parts", parts.length)) + "</span> · <span>" + esc(bookClock(s.secs)) + "</span> · " +
      (h.when ? h.when(first.created, first.name) : "") + "</div>" +
      '<div class="coll-badges"><span class="coll-badge cb-tot" translate="no">👍 ' + s.like + "</span><span class=\"coll-badge cb-tot\" translate=\"no\">⭐ " + s.fav + "</span>" +
      (s.dis ? '<span class="coll-badge cb-tot" translate="no">👎 ' + s.dis + "</span>" : "") + '<span class="coll-badge cb-none" translate="no">' + esc(bookT("unmarked {#0}", s.none)) + "</span>" +
      (first.no_train ? badge("never for training", "k-notrain") : "") + "</div></div>" +
      '<span class="spacer"></span><button type="button" class="btn ghost small" data-book-close="1">' + esc(tr("Close")) + "</button></div>" +
      '<div class="cb-bar"><button type="button" class="btn primary small" data-book-through="1">' + ico(n.playing ? "pause" : "play") + " <span>" + esc(n.playing ? tr("Pause") : tr("Play the book through")) + "</span></button>" +
      (n.k > 0 ? '<button type="button" class="btn ghost small" data-book-from="' + n.k + '">▶ <span translate="no">' + esc(bookT("from part {#0}", n.k + 1)) + "</span></button>" : "") +
      '<div class="cb-strip">' + segs + '</div><span class="cb-total mono" translate="no">' + esc(bookClock(s.secs)) + "</span></div>" +
      '<div class="cb-parts" style="grid-template-rows:repeat(' + rows + ', auto)">' + parts.map(function (r, i) {
        return '<div class="cb-part' + (i === n.k ? " is-now" : "") + '"><span class="cb-n" translate="no">' + (r.book.k || i + 1) + "</span>" + cardHtml(r) + "</div>";
      }).join("") + "</div>" +
      '<div class="cb-foot coll-meta">' + esc(tr("Esc or a click beside it closes the book; the player plays on. Each part is a take of its own, the child of the part before it")) + "</div></div>";
  }
  function bookOpen(run) {
    bookBind();
    bookClose();
    if (!bookParts(run).length) return;
    var back = document.createElement("div");
    back.className = "ds-back coll-bookback";
    back.dataset.bookback = run;
    BOOK.open = run; BOOK.back = back;
    RuachEsc.on(back, bookClose);
    back.innerHTML = bookHtml(run);
    document.body.appendChild(back);
    iceCards();
    back.addEventListener("mousedown", function (e) { if (e.target === back) bookClose(); });
    back.addEventListener("click", bookClick);
    back.addEventListener("click", function (e) { if (!e.target.closest("[data-book-through], [data-book-from], [data-book-part], [data-book-close]") && state.gridClick) state.gridClick(e); });
    var f = back.querySelector("[data-book-through]");
    if (f) f.focus();
  }
  function bookClose() {
    if (BOOK.back) BOOK.back.remove();
    BOOK.back = null; BOOK.open = "";
  }
  function bookRepaint() {
    if (!BOOK.back || !BOOK.open) return;
    var box = BOOK.back.querySelector(".coll-bookbox"), top = box ? box.scrollTop : 0, html = bookHtml(BOOK.open);
    if (!html) return bookClose();
    BOOK.back.innerHTML = html;
    var nb = BOOK.back.querySelector(".coll-bookbox");
    if (nb) nb.scrollTop = top;
    iceCards();
  }
  function bookPlay(run, k) {
    var parts = bookParts(run), h = state.hooks;
    if (!parts.length || !h.findTake) return;
    var n = bookNow(parts);
    if (k == null && n.k >= 0) { if (h.togglePlay) h.togglePlay(); return; }   // the book playing (or paused) in one of its parts: on and off
    var t = h.findTake(parts[Math.max(0, Math.min(parts.length - 1, k || 0))].name);
    if (!t) return;
    BOOK.through = run;
    h.playNow(t);
  }
  function bookOrder() {   // while a part plays from its book, the player's next is the book's next part
    if (!BOOK.through) return null;
    var parts = bookParts(BOOK.through).map(function (r) { return r.name; }), now = state.hooks.playing ? state.hooks.playing() : {};
    if (!parts.length || parts.indexOf(now.name) < 0) { BOOK.through = ""; return null; }
    return parts;
  }
  function bookClick(e) {
    var o = e.target.closest("[data-book-open]"), pl = e.target.closest("[data-book-play]"), th = e.target.closest("[data-book-through]"),
      fr = e.target.closest("[data-book-from]"), pt = e.target.closest("[data-book-part]"), cl = e.target.closest("[data-book-close]");
    var card = e.target.closest(".coll-book[data-book]");
    if (!(o || pl || th || fr || pt || cl || card)) return;
    e.stopPropagation(); e.preventDefault();
    if (cl) return bookClose();
    if (pl) return bookPlay(pl.dataset.bookPlay);
    if (th) return bookPlay(BOOK.open);
    if (fr) return bookPlay(BOOK.open, +fr.dataset.bookFrom);
    if (pt) { var ps = bookParts(BOOK.open).map(function (r) { return r.name; }); return bookPlay(BOOK.open, ps.indexOf(pt.dataset.bookPart)); }
    bookOpen((o || card).dataset.bookOpen || card.dataset.book);
  }
  function bookBind() {
    if (BOOK.bound || !$("collGrid")) return;
    BOOK.bound = true;
    $("collGrid").addEventListener("click", bookClick, true);   // before the grid's own: a book's card has no take's name
    ["play", "pause", "ended"].forEach(function (k) {             // the open book marks the part sounding now (media events reach a capture)
      document.addEventListener(k, function () { if (BOOK.back) setTimeout(bookRepaint, 60); }, true);
    });
    var st = document.createElement("style");
    st.id = "collBookStyle";
    st.textContent = [
      ".coll-book .coll-title-text { cursor: pointer; }",
      ".coll-book { border-inline-start: 3px solid color-mix(in srgb, var(--amber) 60%, transparent); }",
      ".cb-acts { display: flex; gap: 8px; align-items: center; }",
      ".cb-sum { font-size: 12px; color: var(--muted); white-space: nowrap; }",
      ".coll-bookback { bottom: var(--playbar-h, 124px); z-index: 55; }",
      ".coll-bookbox { width: min(1500px, 100%); max-height: calc(100vh - var(--playbar-h, 124px) - 32px); }",
      ".cb-head { display: flex; gap: 16px; align-items: flex-start; }",
      ".cb-cover { flex: none; width: 92px; height: 92px; border-radius: var(--r-md); display: grid; place-items: center; font-size: 40px; background: color-mix(in srgb, var(--amber) 30%, var(--panel)) center / cover no-repeat; }",
      ".cb-what { display: flex; flex-direction: column; gap: 6px; min-width: 0; }",
      ".cb-what .sheet-title { font: 600 20px/1.3 var(--heading); }",
      ".cb-bar { display: flex; gap: 10px; align-items: center; padding: 10px 0; border-block: 1px solid var(--line-a); }",
      ".cb-bar .btn svg, .cb-bar .btn .ui-ico { width: 14px; height: 14px; vertical-align: -2px; }",
      ".cb-strip { flex: 1 1 auto; display: flex; gap: 2px; height: 30px; min-width: 120px; direction: ltr; }",   // time runs left to right, as the player's wave does in Hebrew too
      ".cb-seg { min-width: 6px; padding: 0; border: 0; border-radius: 3px; cursor: pointer; position: relative; background: repeating-linear-gradient(90deg, color-mix(in srgb, var(--amber) 38%, transparent) 0 2px, transparent 2px 4px); }",
      ".cb-seg:hover { background-color: color-mix(in srgb, var(--amber) 16%, transparent); }",
      ".cb-seg.is-now { background-color: color-mix(in srgb, var(--amber) 32%, transparent); outline: 1px solid var(--amber); }",
      ".cb-seg.is-liked i { color: var(--good, #3fae5a); }", ".cb-seg.is-dis i { color: var(--bad-ink); }",
      ".cb-seg i { position: absolute; inset-inline-start: 4px; top: 50%; transform: translateY(-50%); font: 600 10px/1 var(--mono); font-style: normal; color: var(--muted); pointer-events: none; }",
      ".cb-total { font-size: 12px; color: var(--muted); white-space: nowrap; }",
      ".cb-parts { display: grid; grid-auto-flow: column; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px 14px; }",
      "@media (max-width: 900px) { .cb-parts { grid-auto-flow: row; grid-template-columns: 1fr; grid-template-rows: none !important; } }",
      ".cb-part { display: flex; gap: 8px; align-items: stretch; min-width: 0; }",
      ".cb-part > .coll-card { flex: 1 1 auto; min-width: 0; }",
      ".cb-n { flex: none; width: 28px; height: 28px; margin-top: 10px; border-radius: 50%; display: grid; place-items: center; font: 600 12px/1 var(--mono); color: var(--muted); border: 1px solid var(--line-a); }",
      ".cb-part.is-now .cb-n { background: var(--amber); color: var(--ground); border-color: var(--amber); }",
      ".cb-foot { font-size: 12px; }"
    ].join("\n");
    document.head.appendChild(st);
  }

  // HERESY 3435: the compare window's picked takes through this bar's own buttons (their dialogs, guards and undo): the names read as the button reads
  // the checked, the library's own checks given back at once (each button took its list when clicked)
  function bulkOn(list, what) {
    var b = $(what === "trash" ? "collTrash" : what === "wsmove" ? "collWsMoveBtn" : "collWsAddBtn"), keep = state.sel;
    if (!b || !list || !list.length) return false;
    state.sel = {};
    list.forEach(function (n) { state.sel[n] = true; });
    try { b.click(); } finally { state.sel = keep; }
    return true;
  }
  window.HeresyCollection = { init: init, bulkOn: bulkOn, reload: load, filterTest: filterTest /* HERESY 3119: the suite asks it */, hubOpen: hubOpen, repaint: paint, paintArts: paintArts, isHidden: isHidden, isFresh: isFresh, markPlayed: markPlayed, takeLocked: takeLocked, cardExtras: cardExtras, matcher: matcher, landed: landed, inCurrent: inCurrent,
                              current: function () { return currentIn("creator"); }, currentIn: currentIn, realm: realmNow, /* HERESY 2294: the Creator's own in hand */ landable: landable, closedWs: closedWs, firstWs: firstWs, absent: function () { return state.loadStatus === 404; }, readFailed: function () { return state.loadStatus === 404 ? "" : state.loadError || ""; }, chooseCurrent: chooseCurrent, setCurrent: setCurrent, rating: rating, rate: rate, rateMany: rateMany, markOf: markOf, setMark: setMark, reactLinked: linked, favMany: favMany, exportChecked: exportZip, exportHow: exportHow, note: note, setNote: setNote, editNote: editNote, playlist: function () { return (state.playlist || []).slice(); }, playlistOrder: plPlayOrder, playlistOnly: function () { return state.plOnly; }, playlistAdd: plAdd, openPlaylist: plOpen, paintPlaying: paintPlaying, loaded: function () { return state.loaded; },
                              order: function () { var b = bookOrder(); if (b) return b; return state.place === "__trash" ? [] : state.place === "__playlist" ? plList() : shown().map(function (r) { return r.name; }); },   // HERESY 2402: a book plays through its parts
                              bookOpen: bookOpen, bookParts: function (run) { return bookParts(run).map(function (r) { return r.name; }); }, books: function () { return books(state.rows).filter(function (x) { return x.bookCard; }).map(function (x) { return x.run; }); },
                              deal: function (names) { if (!names) { DEAL = {}; return []; } return names.slice().sort(function (x, y) { return dealt(x) - dealt(y); }); },   // HERESY 1863: for the checks
                              notesLeft: notesLeftCheck, noteHash: noteHash,   // HERESY 2158: for the checks
                              // HERESY 2912b (the checks): the Library as a section of the suite found it, given back after it; a section that stubs
                              // /lab/catalog left its takes, its workspaces and the workspace in hand to every section after it (20.11: 2909's and
                              // 2910's, and «Replace a section», Compare, Archive and the albums failed behind them)
                              keepState: function () { return { s: Object.assign({}, state), ws: recall(WS_KEY), realms: ["creator", "reader"].map(function (m) { return [m, recall(WS_KEY + "." + m)]; }) }; },   // 2926b: each realm's in hand too
                              putState: function (k) { Object.keys(k.s).forEach(function (x) { state[x] = k.s[x]; }); store(WS_KEY, k.ws || ""); (k.realms || []).forEach(function (m) { if (m[1] !== null) store(WS_KEY + "." + m[0], m[1]); else try { localStorage.removeItem(WS_KEY + "." + m[0]); } catch (e) { /* private */ } }); paint(); paintCurrent(); },
                              datasheet: openDatasheet, sung: sungMany, sungOf: function (n) { return (state.sung || {})[n]; }, sungMark: sungMark, tailOf: function (n) { return (state.tail || {})[n] || null; }, tailMark: tailMark, modelLine: modelLine, reveal: function (name) { return (state.loaded ? Promise.resolve() : load()).then(function () { reveal(name); }); },
                              row: rowOf, workspaces: function () { return state.ws.slice(); }, wsTree: wsTreeList, wsFace: wsMenuFace, wsChoice: wsChoiceTree, wsClosedWhy: wsClosedWhy, /* HERESY 2956 */ wsRealm: wsRealm, takesRealm: takesRealm, mixedSaid: mixedSaid, askWs: askWs, noWs: noWs, /* HERESY 2940 · 2941 */ act: act, openSheet: openSheet, requestOf: requestOf, fitHead: fitHead, matcher: matcher,   // 2028: for the checks   // 2023: fitHead for the checks
                              selected: names, place: function () { return state.place; }, moveTo: moveTo,
                              albumMenu: plAlbumMenu, albums: function () { return (state.albums || []).map(function (a) { return a.name; }); }, plTags: plTags,   // HERESY 2050
                              idQuery: idQuery, plRootCount: plRootCount, plTagOk: plTagOk, tagsOn: function (t) { if (t) state.plTags = t.slice(); return state.plTags.slice(); },   // HERESY 2058: for the checks
                              markFavorite: markFavorite, markBtns: markBtns, markOf: markOf, isBlind: isBlind, blindStop: blindStop, blindWhy: function () { return BLIND_WHY; }, paintMarks: paintMarks, reactBtn: reactBtn, reactOf: reactOf, setReact: setReact, reactClose: reactClose, REACTS: REACTS,   // HERESY 1802
                              pinned: function (name) { return ((state.pins || {})[state.place] || []).indexOf(name) >= 0; }, pin: pin,
                              pinPlaces: pinPlaces, unpinAll: unpinAll, pinTarget: pinTarget, pinIn: pinIn,   // HERESY 1167
                              isFrozen: function (name) { var r = rowOf(name); return !!(r && r.frozen); },   // HERESY 1166
                              isProtected: isProtected, protect: protect, protectMany: protectMany, protTip: function (on) { return on ? PROT_ON : PROT_OFF; },   // HERESY 1368
                              undoable: undoable, untrash: untrash, guard: guarded,   // HERESY 1474: the take's menu asks as the bar does
                              trash: function (names) { return api("/trash", { op: "move", names: names }).then(function (d) { saidProtected(d); saidSkipped(d); if (d && d.locked && d.locked.length) toast(d.locked.length + " stayed: their workspace locks its takes", true); ((d && d.moved) || names).forEach(function (n) { delete state.sel[n]; }); return load().then(function () { return d; }); }); },
                              // HERESY 1169 · 1239 (Viktor 08.10.2026: «Я переместил в корзину три трека, а блок так и остался раскрытым, и не исчез обратно в "тень"»): what the menu sends away leaves the choice, as with the bar's own buttons
                              // HERESY 3166: Engine → Disk space opens a place here (a workspace in its own realm, the trash, the Artist's trash)
                              open: function (place) { return (state.loaded ? Promise.resolve() : load()).then(function () { var m = realmNow(); if (place && place.charAt(0) !== "_" && m !== "both" && m !== "off" && wsRealm(place) !== m) setRealm(wsRealm(place)); openPlace(place); if (state.place === "__trash") loadTrash(); else if (state.place === "__trash_art") loadArtBin(); else paint(); }); },
                              unselect: function (names) { (names || []).forEach(function (n) { delete state.sel[n]; }); paint(); } };
})();
