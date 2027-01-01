// HERESY 2957 (a tester's DevTools «Issues» panel of 23.11.2026, 2.1.0-rc1 on Windows: «A form field element should have an id or name attribute»,
// 99+ of them): every field of the page has a name, so the browser's autofill and its own tools know it. A field with an id or a name keeps it; one
// without gets a name: its settings key where it has one (Engine › Defaults' data-def), else where it stands (the nearest element with an id, the
// field's kind and its place among the unnamed fields there), «f-» before it, as the page starts and as the rooms draw their rows. Never a radio's
// (a name groups radios) and never an id (the page's code finds its fields by theirs). Nothing reads these names: they are for the browser.
//
//   HeresyFields.name(root)   names the unnamed fields in root (the page by default); the checks call it
(function () {
  "use strict";
  var SEL = "input, select, textarea";
  function slug(s) { return String(s || "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "").slice(0, 48); }
  function bare(el) { return !el.id && !el.getAttribute("name") && el.type !== "radio" && el.type !== "hidden"; }
  // one pass a batch: the fields of a host counted once (a list of a thousand rows is not counted a thousand times)
  function name(root) {
    root = root || document;
    var list = root.nodeType === 1 && root.matches(SEL) ? [root] : [], hosts = new Map();
    if (root.querySelectorAll) list = list.concat(Array.prototype.slice.call(root.querySelectorAll(SEL)));
    list.forEach(function (el) {
      if (!bare(el)) return;
      var key = el.getAttribute("data-def") || el.getAttribute("data-def-check");
      if (key) { el.setAttribute("name", "f-" + slug(key)); return; }
      var host = (el.parentElement && el.parentElement.closest("[id]")) || null, kind = slug(el.type || el.tagName), at = hosts.get(host);
      if (!at) {
        at = new Map(); hosts.set(host, at);
        var n = {};
        Array.prototype.forEach.call((host || document).querySelectorAll(SEL), function (x) {
          if (!bare(x) || x.getAttribute("data-def") || x.getAttribute("data-def-check")) return;
          var k = slug(x.type || x.tagName); n[k] = (n[k] || 0) + 1; at.set(x, n[k]);
        });
      }
      el.setAttribute("name", "f-" + (host ? slug(host.id) : "page") + "-" + kind + "-" + (at.get(el) || 1));
    });
  }
  function start() {
    name(document);
    if (!window.MutationObserver) return;
    var due = [], timer = 0;
    new MutationObserver(function (ms) {
      for (var i = 0; i < ms.length; i++) for (var j = 0; j < ms[i].addedNodes.length; j++) { var n = ms[i].addedNodes[j]; if (n.nodeType === 1) due.push(n); }
      if (due.length && !timer) timer = setTimeout(function () { var list = due; due = []; timer = 0; list.forEach(function (n) { if (n.isConnected) name(n); }); }, 0);
    }).observe(document.body, { childList: true, subtree: true });
  }
  // HERESY 3571: a decimal comma. A number's field drops a comma without a word where the browser's language writes a point, so «1,1» became 11 and
  // «0,25» 25, each then «kept within» its range at the far end. In every number field a comma typed or pasted is the point now. But a field of whole
  // numbers (its step is one, or none is written) reads a comma and exactly three digits as thousands: the Studio itself writes 32,768. Typed, that is
  // known only with the third digit, so the point stands until then and goes with it
  var COMMA = new WeakSet(), ours = false;             // the fields whose point was typed as a comma; our own typing under way
  function whole(el) { var st = el.getAttribute("step"); return !st || (st !== "any" && +st >= 1 && +st % 1 === 0); }
  document.addEventListener("beforeinput", function (e) {
    var el = e.target, d = e.data;
    if (!ours && d && el && d.indexOf(".") >= 0) COMMA.delete(el);   // a point typed as a point stays one
    if (!d && e.dataTransfer) { try { d = e.dataTransfer.getData("text/plain"); } catch (x) { d = ""; } }
    if (!el || el.tagName !== "INPUT" || el.type !== "number" || el.readOnly || !e.cancelable || !d || d.indexOf(",") < 0 || !/^insert/.test(e.inputType || "")) return;
    var said = d.trim().replace(/[\s\u00a0\u202f]/g, "");
    if (/^-?\d{1,3}(,\d{3})+\.\d*$/.test(said) || (whole(el) && /^-?[1-9]\d{0,2}(,\d{3})+$/.test(said))) said = said.replace(/,/g, "");     // 1,234.5 and 32,768: thousands
    else if ((said.match(/,/g) || []).length === 1) { said = said.replace(",", "."); COMMA.add(el); }
    else return;
    e.preventDefault();
    ours = true;
    try { document.execCommand("insertText", false, said); } finally { ours = false; }
  });
  document.addEventListener("input", function (e) {    // before the page's own listeners: they read the whole number
    var el = e.target;
    if (!el || !COMMA.has(el) || !whole(el)) return;
    if (/^-?[1-9]\d*\.\d{3}$/.test(el.value)) { COMMA.delete(el); el.value = el.value.replace(".", ""); }
  }, true);
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start); else start();
  // HERESY 3573 (the audit of 28.12.2026, A-92: Trim start 20 on a take of 12 s, a Temperature of 9): the first number of a form that its own bounds (min,
  // max) refuse, said in the page's language, its field in hand; "" when every one is good. Asked before a job is sent, never after it failed
  function tr(s) { return window.RuachI18n ? window.RuachI18n.t(s) : s; }
  function wrong(root) {
    var list = (root || document).querySelectorAll("input[min], input[max], input[type=number]");
    for (var i = 0; i < list.length; i++) {
      var el = list[i], lo = el.min === "" || el.min == null ? null : +el.min, hi = el.max === "" || el.max == null ? null : +el.max, say = "";
      if (el.type === "range" || el.disabled || el.closest("[hidden], .is-hidden")) continue;
      var raw = String(el.value).trim().replace(",", ".").replace("\u2212", "-"), box = el.closest(".field, label"), cap = box && box.querySelector(".label");
      var what = (cap ? cap.firstChild && cap.firstChild.nodeType === 3 ? cap.firstChild.textContent : cap.textContent : el.getAttribute("aria-label") || el.placeholder || "").trim();
      if (el.validity && el.validity.badInput || raw !== "" && !isFinite(+raw)) say = tr("{0}: a number is wanted here").replace("{0}", what);
      else if (raw !== "" && (lo != null && +raw < lo || hi != null && +raw > hi)) say = (lo != null && hi != null ? tr("{0} goes from {1} to {2}, and it is {3}") : tr("{0} is at least {1}, and it is {3}"))
        .replace("{0}", what).replace("{1}", lo != null ? lo : hi).replace("{2}", hi).replace("{3}", raw);
      if (say) { el.focus(); if (el.select) el.select(); return say; }
    }
    return "";
  }
  window.HeresyFields = { name: name, wrong: wrong };
})();
