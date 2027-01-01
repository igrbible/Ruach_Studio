// HERESY 1048: the Studio's own right-click menu (Viktor, 01.10.2026): the actions on a clip live
// here, so the cards stay small and the list of actions can grow. HeresyMenu.open(x, y, items):
// an item is {label, icon, hint, checked, danger, disabled, action} or {sep: true} or
// {label, items: [...]} for a submenu (opens on hover or →); raw: true keeps the label as typed (a name: HERESY 1166,
// the page's translator leaves it). Arrows, Enter, Esc and ← work;
// a click outside, a scroll of what it was opened over, or a resize closes it.
(function () {
  "use strict";

  var root = null, stack = [], anchor = null, tipEl = null;
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }

  // HERESY 1169 · 1248 (Viktor 08.10.2026: «Мышечное меню… твои мини подсказки на некоторых опциях срезают текст… урезана до R. Лучше прямо
  // с боку от меню выводить небольшой тултип при наведении указателя мыши на ту или иную команду, а inline подсказки вообще оттуда убрать и
  // держать это контекстное меню аккуратным»): an item's hint is not written in its row; pointed at or reached by the keys, it shows beside
  // the menu, level with the item, on the side with room, in the page's language as it is written
  function hintShow(entry, b) {
    var it = entry.items[+b.dataset.i];
    var words = !it ? "" : window.RuachWhy ? window.RuachWhy.menu(it) : it.hint;
    if (!words || (it.items && !it.disabled)) { hintHide(); return; }
    if (!tipEl) {
      tipEl = document.createElement("div");
      tipEl.className = "hm-tip";
      tipEl.setAttribute("role", "tooltip");
      document.body.appendChild(tipEl);
    }
    tipEl.textContent = window.RuachI18n ? window.RuachI18n.t(words) : words;
    tipEl.hidden = false;
    var m = entry.el.getBoundingClientRect(), r = b.getBoundingClientRect(), w = tipEl.offsetWidth, h = tipEl.offsetHeight;
    tipEl.style.left = (m.right + 6 + w <= window.innerWidth - 6 ? m.right + 6 : Math.max(6, m.left - 6 - w)) + "px";
    tipEl.style.top = Math.max(6, Math.min(r.top + r.height / 2 - h / 2, window.innerHeight - h - 6)) + "px";
  }
  function hintHide() { if (tipEl) tipEl.hidden = true; }

  function close() {
    hintHide();
    stack.forEach(function (m) { if (m.ro) m.ro.disconnect(); m.el.remove(); });
    stack = [];
    if (root) { document.removeEventListener("keydown", onKey, true); root = null; }
  }

  function build(items, level) {
    var el = document.createElement("div");
    el.className = "hm-menu";
    el.setAttribute("role", "menu");
    // HERESY 2540 (the UIX fix pass of 13.11.2026): a row may bring a drawing of the Studio's set (ui: its name, HeresyIcons.ui) in place of its glyph;
    // a menu that has drawings ticks with the drawn check too. A menu of glyphs alone is drawn as before
    var HI = window.HeresyIcons, drawn = !!(HI && HI.ui) && items.some(function (x) { return x && x.ui; });
    // HERESY 2940 (Viktor 22.11.2026: «Эмоджи туда также»): a list of workspaces brings each row's emoji (em) in a column of its own after the icon's, even
    // down the menu as the Librarian's column holds them; em "" draws that column's faint icon (a stack of discs, a leaf for a section: emSec); a row
    // without em (New workspace…, Archived) keeps the cell empty, so the names stand in one line
    var HE = window.HeresyWsEmoji, emCol = items.some(function (x) { return x && x.em !== undefined; });
    var emCell = function (it) {
      if (!emCol) return "";
      if (it.em === undefined) return '<span class="hm-em" aria-hidden="true"></span>';
      return '<span class="hm-em' + (it.em ? "" : " is-faint") + (it.emSec ? " is-sec" : "") + '" aria-hidden="true">' + (it.em ? esc(it.em) : HE && HE.faint ? HE.faint(!!it.emSec) : "") + "</span>";
    };
    el.innerHTML = items.map(function (it, i) {
      if (it.sep) return '<div class="hm-sep" role="separator"></div>';
      if (it.head) return '<div class="hm-head">' + esc(it.head) + "</div>";
      return '<button type="button" class="hm-item' + (it.danger ? " is-danger" : "") + (it.muted || it.disabled ? " is-muted" : "") + '" role="menuitem" data-i="' + i + '"' +
        (it.muted || it.disabled ? ' aria-disabled="true"' + (window.RuachWhy && !window.RuachWhy.menu(it) ? ' data-unsaid="1"' : "") : "") +   /* HERESY 1734: muted, greyed and saying why; 3570: a disabled one the same way, its reason from its own why or from heresy-why.js */ (it.checked !== undefined ? ' aria-checked="' + !!it.checked + '"' : "") + (it.depth ? ' style="--hm-depth:' + (+it.depth) + '"' : "") + ">" +   // HERESY 2040: a tree's level
        // HERESY 1474: in the page's language before it is measured (a menu laid out in English grew past the window in Russian)
        '<span class="hm-icon"' + (it.dot ? ' style="color:' + esc(it.dot) + '"' : "") + ">" + (it.checked ? (drawn ? HI.ui("check") : "✓") : drawn && it.ui ? HI.ui(it.ui) : esc(it.icon || "")) + "</span>" + emCell(it) + '<span class="hm-label" translate="no">' + esc(it.raw || !window.RuachI18n ? it.label : window.RuachI18n.t(it.label)) + "</span>" +
        (it.items ? '<span class="hm-more">›</span>' : "") + "</button>";   // HERESY 1169 · 1248: the hint beside the menu (hintShow), not in the row
    }).join("");
    document.body.appendChild(el);
    var entry = { el: el, items: items, level: level };
    if (window.ResizeObserver) {                     // HERESY 1474: a menu that changes its size is placed again, the edge kept
      entry.ro = new ResizeObserver(function () { if (el._at) place(el, el._at[0], el._at[1], el._at[2]); });
      entry.ro.observe(el);
    }
    el.addEventListener("click", function (e) {
      var b = e.target.closest(".hm-item");
      if (!b || b.disabled) return;
      var it = items[+b.dataset.i];
      if (it.muted || it.disabled) { hintShow(entry, b); return; }   // HERESY 1734: a muted item says why again, and the menu stays
      if (it.items) return openSub(entry, b, it);
      close();
      if (it.action) it.action();
    });
    el.addEventListener("mouseover", function (e) {
      var b = e.target.closest(".hm-item");
      if (!b) return;
      b.focus({ preventScroll: true });
      var it = items[+b.dataset.i];
      clearTimeout(entry.subTimer);
      entry.subTimer = setTimeout(function () {
        if (it.items && !it.disabled) openSub(entry, b, it); else trim(level);
      }, 140);
    });
    el.addEventListener("focusin", function (e) { var b = e.target.closest(".hm-item"); if (b) hintShow(entry, b); });   // the pointer focuses too
    el.addEventListener("mouseleave", hintHide);
    el.addEventListener("contextmenu", function (e) { e.preventDefault(); });
    return entry;
  }

  function place(el, x, y, alt) {
    el._at = [x, y, alt];
    var w = el.offsetWidth, h = el.offsetHeight, vw = window.innerWidth, vh = window.innerHeight;
    var left = x + w > vw - 6 ? (alt !== undefined ? alt - w : vw - w - 6) : x;
    el.style.left = Math.max(6, left) + "px";
    el.style.top = Math.max(6, Math.min(y, vh - h - 6)) + "px";
  }

  function trim(level) { while (stack.length > level + 1) { var m = stack.pop(); if (m.ro) m.ro.disconnect(); m.el.remove(); } }

  function openSub(parent, button, it) {
    trim(parent.level);
    var sub = build(it.items, parent.level + 1), r = button.getBoundingClientRect();
    stack.push(sub);
    // HERESY 1377: a long list (the workspaces) opens with its ticked row in sight
    var tick = sub.el.querySelector('.hm-item[aria-checked="true"]');
    if (tick && sub.el.scrollHeight > sub.el.clientHeight) sub.el.scrollTop = Math.max(0, tick.offsetTop - sub.el.clientHeight / 2);
    place(sub.el, r.right - 2, r.top - 5, r.left + 2);
    button.setAttribute("aria-expanded", "true");
    return sub;
  }

  function buttons(entry) { return Array.prototype.slice.call(entry.el.querySelectorAll(".hm-item:not([disabled])")); }
  function onKey(e) {
    var top = stack[stack.length - 1];
    if (!top) return;
    var list = buttons(top), i = list.indexOf(document.activeElement);
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      var n = list.length; if (!n) return;
      list[(i + (e.key === "ArrowDown" ? 1 : -1) + n) % n].focus();
      return;
    }
    if (e.key === "ArrowRight" && i >= 0) {
      var it = top.items[+list[i].dataset.i];
      if (it.items && !it.disabled) { e.preventDefault(); focusFirst(openSub(top, list[i], it)); }
      return;
    }
    if (e.key === "ArrowLeft" && stack.length > 1) { e.preventDefault(); trim(stack.length - 2); focusFirst(stack[stack.length - 1]); return; }
    if (e.key === "Tab") { e.preventDefault(); return; }
  }
  function focusFirst(entry) { var b = buttons(entry)[0]; if (b) b.focus({ preventScroll: true }); }

  function open(x, y, items) {
    close();
    anchor = document.elementFromPoint(x, y);         // HERESY 1165: what it is opened over, before it covers it
    var entry = build(items, 0);
    root = entry;
    stack.push(entry);
    place(entry.el, x, y);
    document.addEventListener("keydown", onKey, true);
    RuachEsc.on(entry.el, function () { if (stack.length > 1) { trim(stack.length - 2); focusFirst(stack[stack.length - 1]); } else close(); });
    focusFirst(entry);
  }

  document.addEventListener("mousedown", function (e) { if (root && !e.target.closest(".hm-menu")) close(); }, true);
  window.addEventListener("resize", close);
  // HERESY 1165 (Viktor: «Если консоль серверного лога открыта и там движение, убивается фокус курсора на мышином меню»):
  // a scroll closes the menu only when it moves what the menu was opened over (the page, or a list holding it), as the
  // tips do; the server log following its new lines scrolls itself every moment and took the menu away
  document.addEventListener("scroll", function (e) {
    var box = e.target;
    if (root && box.classList && box.classList.contains("hm-menu")) {      // HERESY 1377: a menu scrolled: its open submenu goes
      var at = stack.map(function (m) { return m.el; }).indexOf(box);
      if (at >= 0) trim(at);
      return;
    }
    if (!root || (box.closest && box.closest(".hm-menu"))) return;
    if (box === document || box === document.documentElement || box === document.body || !anchor || (box.contains && box.contains(anchor))) close();
  }, true);
  window.addEventListener("blur", close);

  window.HeresyMenu = { open: open, close: close };
})();

// HERESY 1509 (Viktor 16.10.2026: «…напрочь избавиться от дропдаун селекторов, а выстраивать… все позиции в колонку, с чекбоксами и/или
// селекторами, и такие блоки в весьма неприметную рамку… А если списки реально большие… дополнительное модальное окно поверх как в фильтре
// библиотеки или в селекторе воркспейса… избавляемся от этих голимых html'евских дропдаунов»): a <select> given its choices in sight.
// Up to eight: a column of radio rows in a quiet frame (short ones in a row); more: a button that opens the list over the page, a filter
// above it when long (arrows, Enter, Esc). The <select> stays what everything reads and writes: a choice sets its value and says input and
// change; a value set by code shows at once (its own value and selectedIndex watched), options filled anew are drawn anew. Where the
// choices show is the stylesheet's (first the Refiner's node windows); the select itself stays where it was for everything else.
(function () {
  "use strict";
  var MAX = 8, SKIP = ".mx-ver, [data-hc='off']", pop = null;
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function text(o) { return (o.textContent || "").trim(); }
  // HERESY 2527 (the UIX audit 13.11.2026, №97/№64/№66): the picker's own words in the page's language, its icons the Studio's set
  function trw(s) { return window.RuachI18n ? window.RuachI18n.t(s) : s; }
  function ico(n, c) { return window.HeresyIcons ? window.HeresyIcons.ui(n, c) : ""; }
  function own(o) { return o.getAttribute("translate") === "no" || (o.parentNode && o.parentNode.getAttribute && o.parentNode.getAttribute("translate") === "no"); }
  function fire(sel) { sel.dispatchEvent(new Event("input", { bubbles: true })); sel.dispatchEvent(new Event("change", { bubbles: true })); }
  function choose(sel, i) { if (sel.selectedIndex !== i) { sel.selectedIndex = i; fire(sel); } }
  function watch(sel, paint) {
    var proto = HTMLSelectElement.prototype;
    ["value", "selectedIndex"].forEach(function (k) {
      var d = Object.getOwnPropertyDescriptor(proto, k);
      Object.defineProperty(sel, k, { configurable: true, enumerable: true, get: function () { return d.get.call(this); }, set: function (v) { d.set.call(this, v); paint(); } });
    });
    if (window.MutationObserver) new MutationObserver(paint).observe(sel, { childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ["disabled", "selected", "data-tip"] });
    sel.addEventListener("change", paint);
    sel.focus = function () { var b = sel.nextElementSibling && sel.nextElementSibling.querySelector(".hc-pick, .hc-opt"); if (b) b.focus(); };   // HERESY 3570: asked of the hidden one, given to what stands for it
  }
  var ruler = null;
  function widen(sel, box, opts) {                     // HERESY 3570: as wide as its longest choice, as the browser's own list is: the button does not move with what is chosen
    ruler = ruler || document.createElement("canvas").getContext("2d");
    var b = box.querySelector(".hc-pick"), cs = b && getComputedStyle(b);
    if (!b) return;
    ruler.font = cs.fontWeight + " " + cs.fontSize + " " + cs.fontFamily;
    var w = opts.reduce(function (m, o) { return Math.max(m, ruler.measureText(text(o)).width); }, 0);
    box.style.setProperty("--hc-w", Math.min(420, Math.ceil(w) + 44) + "px");
  }
  function enhance(sel) {
    if (!sel.parentNode) return;
    if (sel.dataset.hc) { if (sel._hcPaint) sel._hcPaint(); return; }   // HERESY 1974: drawn anew where it stands now (a node's face, or home)
    if (sel.multiple || sel.matches(SKIP)) return;
    sel.dataset.hc = "1";
    var box = document.createElement("div");
    box.className = "hc-box";
    sel.parentNode.insertBefore(box, sel.nextSibling);
    // HERESY 2003: the select's tip on what stands for it; 3571: as it is now, not as it was when the box was made (Key said «no score yet» over a score)
    function tip() { if (sel.dataset.tip && !box.parentNode.closest("[data-tip]")) { if (box.dataset.tip !== sel.dataset.tip) box.dataset.tip = sel.dataset.tip; } else if (!sel.dataset.tip) delete box.dataset.tip; }
    sel.classList.add("hc-src");
    function paint() {
      tip();
      var opts = Array.prototype.slice.call(sel.options), cur = sel.selectedIndex, html;
      // HERESY 1974 (Viktor 31.10.2026: «Строка: название функции > дропдаун с вариантами. Здесь мы отклоняемся от нашей ереси попапов»): on a
      // FULL node's face one row, as ComfyUI's: its value between ◀ ▶ (the one before and after it), a click on the value opens the list over the page
      var near = function (d) { for (var i = cur + d; i >= 0 && i < opts.length; i += d) if (!opts[i].disabled) return i; return -1; };
      if (sel.closest(".pcv-face")) {
        var on = cur >= 0 ? opts[cur] : null, lab = sel.closest(".field") ? "" : sel.getAttribute("aria-label") || "";
        html = (lab ? '<span class="hc-lab">' + esc(lab) + "</span>" : "") +
          '<button type="button" class="hc-step" data-d="-1" tabindex="-1" aria-hidden="true"' + (sel.disabled || near(-1) < 0 ? " disabled" : "") + ">" + (ico("chevron-left", "hc-step-ico") || "\u25c0") + "</button>" +
          '<button type="button" class="hc-pick"' + (sel.disabled ? " disabled" : "") + ' aria-haspopup="listbox"><span class="hc-pick-now"' + (on && own(on) ? ' translate="no"' : "") + ">" +
          esc(on ? text(on) : "\u2014") + "</span></button>" +
          '<button type="button" class="hc-step" data-d="1" tabindex="-1" aria-hidden="true"' + (sel.disabled || near(1) < 0 ? " disabled" : "") + ">" + (ico("chevron-right", "hc-step-ico") || "\u25b6") + "</button>";
      } else if (opts.length > MAX || sel.dataset.hcPick === "1") {   // HERESY 1598: or a button as its own asks (a head has no room for rows)
        var now = cur >= 0 ? opts[cur] : null;
        html = '<button type="button" class="hc-pick"' + (sel.disabled ? " disabled" : "") + ' aria-haspopup="listbox"><span class="hc-pick-now"' + (now && own(now) ? ' translate="no"' : "") + ">" +
          esc(now ? text(now) : "—") + '</span><span class="hc-pick-n mono">' + opts.length + "</span></button>";
      } else {
        var row = sel.dataset.hcRow === "1" || opts.every(function (o) { return text(o).length <= 16; });   // HERESY 1553: or as its own asks
        html = '<div class="hc-list' + (row ? " is-row" : "") + '" role="radiogroup">' + opts.map(function (o, i) {
          // HERESY 2300: an option's own class (the Reader's quant grade colours) and its title (the grade's word) go with its row
          return '<button type="button" role="radio" class="hc-opt' + (o.className ? " " + esc(o.className) : "") + '" data-i="' + i + '" aria-checked="' + (i === cur) + '"' + (sel.disabled || o.disabled ? " disabled" : "") + (o.title ? ' title="' + esc(o.title) + '"' : "") +
            (own(o) ? ' translate="no"' : "") + '><i class="hc-dot" aria-hidden="true"></i><span>' + esc(text(o)) + "</span></button>";
        }).join("") + "</div>";
      }
      if (box.dataset.html !== html) { box.innerHTML = html; box.dataset.html = html; if (sel.dataset.hcAuto) widen(sel, box, opts); }
      if (sel.dataset.hcAuto) box.hidden = sel.hidden || sel.classList.contains("is-hidden");
    }
    if (sel.dataset.hcAuto && window.MutationObserver) new MutationObserver(paint).observe(sel, { attributes: true, attributeFilter: ["hidden", "class"] });
    box.addEventListener("click", function (e) {
      var b = e.target.closest(".hc-opt"), p = e.target.closest(".hc-pick"), s = e.target.closest(".hc-step");
      if (b && !b.disabled) { e.preventDefault(); choose(sel, +b.dataset.i); return; }
      if (s) {                                         // HERESY 1974: the choice before or after, past the ones that cannot be taken
        e.preventDefault();
        for (var i = sel.selectedIndex + +s.dataset.d; !s.disabled && i >= 0 && i < sel.options.length; i += +s.dataset.d) if (!sel.options[i].disabled) { choose(sel, i); break; }
        return;
      }
      if (p && !p.disabled) {
        e.preventDefault();
        if (!sel.dispatchEvent(new MouseEvent("mousedown", { bubbles: true, cancelable: true, button: 0 }))) return;   // HERESY 3570: a select with a list of its own (the models by their sections, 1709, 3131) opens that one
        open(sel, p);
      }
    });
    watch(sel, paint);
    sel._hcPaint = paint;                              // HERESY 1974
    paint();
  }
  function close() {
    if (!pop) return;
    document.removeEventListener("mousedown", outside, true);
    document.removeEventListener("keydown", key, true);
    pop.el.remove();
    if (pop.veil) pop.veil.remove();                   // HERESY 1951
    var back = pop.anchor;
    pop = null;
    if (back && back.isConnected) back.focus();
  }
  function outside(e) { if (pop && e.target !== pop.veil && !pop.el.contains(e.target) && !pop.anchor.contains(e.target)) close(); }   // 1951: the veil closes by its click
  function rows() { return pop ? Array.prototype.filter.call(pop.el.querySelectorAll(".hc-row"), function (r) { return !r.hidden; }) : []; }
  function mark(r) {
    Array.prototype.forEach.call(pop.el.querySelectorAll(".hc-row.is-cur"), function (x) { x.classList.remove("is-cur"); });
    if (r) { r.classList.add("is-cur"); r.scrollIntoView({ block: "nearest" }); }
  }
  function key(e) {
    if (!pop) return;
    var list = rows(), at = list.indexOf(pop.el.querySelector(".hc-row.is-cur"));
    if (e.key === "ArrowDown" || e.key === "ArrowUp") { e.preventDefault(); e.stopPropagation(); mark(list[Math.max(0, Math.min(list.length - 1, at + (e.key === "ArrowDown" ? 1 : -1)))]); return; }
    if (e.key === "Enter" && at >= 0) { e.preventDefault(); e.stopPropagation(); var sel = pop.sel; var i = +list[at].dataset.i; close(); choose(sel, i); }
  }
  function open(sel, anchor) {
    close();
    var opts = Array.prototype.slice.call(sel.options), r = anchor.getBoundingClientRect(), el = document.createElement("div");
    // HERESY 2956: a list of workspaces (options with data-em) as the Librarian's column draws it: the emoji in a column of its own (the faint stack, a
    // leaf for a section), each row by its level's name (data-label), indented by its level (data-depth)
    var HE = window.HeresyWsEmoji, emCol = opts.some(function (o) { return o.dataset && o.dataset.em !== undefined; });
    var emCell = function (o) {
      if (!emCol) return "";
      var e = o.dataset.em, sec = o.dataset.sec === "1";
      return e === undefined ? '<span class="hc-em" aria-hidden="true"></span>' : '<span class="hc-em' + (e ? "" : " is-faint") + (sec ? " is-sec" : "") + '" aria-hidden="true">' + (e ? esc(e) : HE && HE.faint ? HE.faint(sec) : "") + "</span>";
    };
    var modal = opts.length > 10, veil = null;          // HERESY 1951: a list long enough for a Find opens as the Studio's other finds do, in the middle
    el.className = "hc-pop" + (modal ? " is-modal" : "");
    el.setAttribute("role", "listbox");
    el.innerHTML = (opts.length > 10 ? '<input type="search" class="hc-find" placeholder="' + esc(trw("Find")) + '" autocomplete="off" spellcheck="false">' : "") +   // HERESY 2527
      '<div class="hc-rows">' + opts.map(function (o, i) {
        return '<button type="button" class="hc-row' + (i === sel.selectedIndex ? " is-cur" : "") + (emCol ? " has-em" : "") + '" role="option" data-i="' + i + '" aria-selected="' + (i === sel.selectedIndex) + '"' +
          (emCol ? ' style="--depth:' + (+o.dataset.depth || 0) + '"' : "") + (o.disabled ? " disabled" : "") + (own(o) ? ' translate="no"' : "") + ">" + emCell(o) + esc(emCol && o.dataset.label ? o.dataset.label : text(o)) + "</button>";   // HERESY 2956
      }).join("") + "</div>";
    if (modal) {
      veil = document.createElement("div");
      veil.className = "hc-veil";
      veil.addEventListener("click", function (e) { e.preventDefault(); e.stopPropagation(); close(); });
      document.body.appendChild(veil);
    }
    document.body.appendChild(el);
    // HERESY 3570: over the window or the menu it is opened from, whatever its layer; a press in it is not one beside that menu
    for (var zi = 0, ze = anchor; ze && ze !== document.body; ze = ze.parentElement) { var zv = parseInt(getComputedStyle(ze).zIndex, 10); if (zv > zi) zi = zv; }
    if (zi >= 39) { el.style.zIndex = String(zi + 2); if (veil) veil.style.zIndex = String(zi + 1); }
    ["click", "mousedown", "pointerdown"].forEach(function (k) { el.addEventListener(k, function (e) { e.stopPropagation(); }); });
    pop = { el: el, sel: sel, anchor: anchor, veil: veil };
    if (modal) {
      el.style.width = Math.min(560, window.innerWidth - 32) + "px";
      el.style.maxHeight = Math.round(window.innerHeight * 0.76) + "px";
      el.style.left = Math.round((window.innerWidth - el.offsetWidth) / 2) + "px";
      el.style.top = Math.round(window.innerHeight * 0.12) + "px";
    } else {
      var w = Math.max(r.width, sel.dataset.hcAuto ? 140 : 380), h = el.offsetHeight, room = window.innerHeight - r.bottom - 12;
      el.style.width = Math.min(w, window.innerWidth - 24) + "px";
      el.style.left = Math.max(12, Math.min(r.left, window.innerWidth - el.offsetWidth - 12)) + "px";
      if (h > room && r.top > room) { el.style.maxHeight = Math.min(h, r.top - 12) + "px"; el.style.top = Math.max(12, r.top - 4 - Math.min(h, r.top - 12)) + "px"; }
      else { el.style.maxHeight = Math.max(160, room) + "px"; el.style.top = (r.bottom + 4) + "px"; }
    }
    el.addEventListener("click", function (e) {
      var b = e.target.closest(".hc-row");
      if (!b || b.disabled) return;
      var i = +b.dataset.i;
      close();
      choose(sel, i);
    });
    var find = el.querySelector(".hc-find");
    if (find) {
      find.addEventListener("input", function () {
        var q = find.value.trim().toLowerCase();
        Array.prototype.forEach.call(el.querySelectorAll(".hc-row"), function (b) { b.hidden = !!q && b.textContent.toLowerCase().indexOf(q) < 0; });
        var cur = el.querySelector(".hc-row.is-cur");
        if (!cur || cur.hidden) mark(rows()[0]);
      });
      find.focus();
    }
    mark(el.querySelector(".hc-row.is-cur"));
    document.addEventListener("mousedown", outside, true);
    document.addEventListener("keydown", key, true);
    RuachEsc.on(el, close);
  }
  // HERESY 3570: a room or a card that asks for its choices in sight has them, though the page's rule (rest, below) came to its selects first
  function mine(sel) {
    if (sel.dataset.hcAuto) { delete sel.dataset.hcAuto; delete sel.dataset.hcPick; if (sel.nextElementSibling) sel.nextElementSibling.hidden = false; }
    enhance(sel);
  }
  function within(root) { if (root) Array.prototype.forEach.call(root.querySelectorAll("select"), mine); }
  // HERESY 1526 (Viktor 17.10.2026: «увидел в окнах нод. Супер, так отлично»): a room in this style as a whole: the class hc-on on it shows
  // every choice box in it (the stylesheet hides the select), and a select added to it later (a plugin's panel, a list drawn anew) is
  // enhanced as it comes. ROOMS: the rooms in this style so far, one by one as each is looked at
  var ROOMS = ["view-post"];
  function scope(root) {
    if (!root || root.dataset.hcScope) return;
    root.dataset.hcScope = "1";
    root.classList.add("hc-on");
    within(root);
    if (!window.MutationObserver) return;
    new MutationObserver(function (ms) {
      ms.forEach(function (m) {
        Array.prototype.forEach.call(m.addedNodes, function (n) {
          if (n.nodeType !== 1) return;
          if (n.tagName === "SELECT") mine(n); else if (n.querySelector && n.querySelector("select")) within(n);
        });
      });
    }).observe(root, { childList: true, subtree: true });
  }
  function rooms() { ROOMS.forEach(function (id) { scope(document.getElementById(id)); }); }
  // HERESY 2527 (the UIX audit 13.11.2026, №97: four kinds of dropdown across the Studio): one way in for every room, without scoping a room whole
  // (which turns its short lists into radio rows): a select marked data-hc-pick="1" in the markup or by the script that draws it is the Studio's
  // button and list wherever it stands, the select hidden and still what everything reads and writes (app.css). pick(el) marks and enhances a
  // select or every select inside el. The marked ones are found as the page starts and as they come
  var PICK = 'select[data-hc-pick="1"]';
  function pick(el) {
    if (!el) return;
    var list = el.tagName === "SELECT" ? [el] : Array.prototype.slice.call(el.querySelectorAll("select"));
    list.forEach(function (s) { delete s.dataset.hcAuto; s.dataset.hcPick = "1"; enhance(s); });
  }
  // HERESY 3570 (the audit, A-66: some thirty lists were still the browser's own, room by room): the Studio's button and list are the rule, not a mark to
  // remember. Every select that shows becomes one (data-hc="off" keeps the browser's); one hidden by its room's own style stands behind something of the
  // room's and is left as it is
  function rest(sel) {
    if (sel.dataset.hc || sel.multiple || sel.size > 1 || getComputedStyle(sel).display === "none") return;
    if (!sel.matches(PICK)) { sel.dataset.hcPick = "1"; sel.dataset.hcAuto = "1"; }
    enhance(sel);
  }
  function restIn(root) { Array.prototype.forEach.call(root.querySelectorAll("select"), rest); }
  function marked() {
    restIn(document);
    if (!window.MutationObserver) return;
    new MutationObserver(function (ms) {
      for (var i = 0; i < ms.length; i++) {
        var a = ms[i].addedNodes;
        for (var j = 0; j < a.length; j++) {
          var n = a[j];
          if (n.nodeType !== 1 || !n.firstElementChild && n.tagName !== "SELECT") continue;
          if (n.tagName === "SELECT") rest(n); else restIn(n);
        }
      }
    }).observe(document.body, { childList: true, subtree: true });
  }
  function start() { rooms(); marked(); }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start); else start();
  window.HeresyChoices = { within: within, enhance: enhance, close: close, open: function () { return !!pop; }, scope: scope, rooms: function () { return ROOMS.slice(); }, pick: pick,
    optionOf: function (row) { return pop && pop.el.contains(row) ? pop.sel.options[+row.dataset.i] : null; } };   // HERESY 3570: a row's own choice (heresy-why.js)
})();

