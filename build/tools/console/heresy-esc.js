// HERESY 3570 (the audit of 28.12.2026: A-06 an Esc meant for something inside the DAW closed the whole DAW, A-48 the note editor stayed over every room,
// A-67 the piano roll dropped its unwritten notes, A-118 one Esc closed the menu and the Engine): one stack of what is open, for every room. Each window
// listened for Esc by itself and knew what may stand over it by a list of classes; every new inner window broke until somebody wrote it into every list.
// Now what opens says so here and how it closes, and one Esc closes one thing, the one opened last. This file runs before every other: its listener is the
// window's first, and an Esc it has given to something goes no further. With nothing open the key goes on to the page as before (a field's own Esc).
//   RuachEsc.on(el, close, opts)    el: the element, open while it stands on the page and is seen. One made anew each time: called as it opens. One that
//                                   waits hidden in the page: called once, and it goes on top by itself whenever it is shown
//   RuachEsc.on(fn, close, opts)    a state with no element of its own (a selection, a comparison): fn() is true while it holds
//     close(event)                  closes it; false: this Esc is not for it, the next one under it is asked
//     opts.box: () => element      a state that is a window (the DAW over the whole screen): placed among the windows by when it was told, call it as it opens
//     opts.in: () => element        a state's place: just above the window that holds this element (or that is it); with none open, under every window
//     opts.when: () => bool         closed by Esc only while this holds (a list in a column: while the keys are in it)
//     opts.over: true               above whatever is opened later (a tip, the tour)
//     opts.asks: true               what was typed into it is kept nowhere: asked before it goes; a function: whether there is something to ask about
//                                   (it is told whether anything was typed)
//     opts.keys: fn(event)          it is a question (heresy-dialog.js): while nothing opened later stands over it, every key is its own; see below
//     opts.beside: fn(event)        a question's: the mouse pressed beside its box
//   RuachEsc.leave(el, event)       the one way out of a window by hand, for its Cancel, its cross and a press outside it, as for Esc: asked where it
//                                   asks, then closed; silent while a question stands over it. A promise: whether the window has gone
//   RuachEsc.always(type, fn)       a listener of the page itself (not of a window) that hears every keydown and pointerdown, under a question too
//   RuachEsc.top() · open(): the names of what is open, the lowest first (for the page suite)
// HERESY 3570 (29.12.2026, the second reading): a question asked over a window lost the very words it asked about. The window went on listening under it:
// the press on «Back to it» was a press outside the re-sing box, which closed itself, and Enter on either button was the mask's «Done». So while a
// question stands, the windows under it are silent: its keys and the presses on it are heard here first and go no further, whatever a window listens
// for and however it was written. Only what the browser would take for itself (F5, Ctrl+R, Ctrl+S, Ctrl+K…) goes on to the page, which holds it back.
(function () {
  "use strict";
  var stack = [], seq = 0, ALWAYS = { keydown: [], pointerdown: [] }, answered = {};
  function seen(el) {
    return el.isConnected && !el.hidden && !el.classList.contains("is-leaving") && el.getClientRects().length > 0 && getComputedStyle(el).visibility !== "hidden";
  }
  function alive(L) {
    try { return (L.el ? seen(L.el) : !!L.fn()) && (!L.opts.when || !!L.opts.when()); } catch (e) { return false; }
  }
  function on(what, close, opts) {
    opts = opts || {};
    var fn = typeof what === "function" ? what : null, el = fn ? null : what;
    if (!fn && (!el || el.ownerDocument !== document)) return function () {};   // a window of its own on another screen has keys of its own
    var L = null;
    stack.forEach(function (x) { if (el ? x.el === el : opts.id && x.opts.id === opts.id) L = x; });
    if (!L) { L = { el: el, fn: fn }; stack.push(L); if (el) follow(L); }
    L.close = close; L.opts = opts; L.typed = false; L.at = ++seq;
    if (el && opts.asks) el.addEventListener("input", function (e) {
      if (/^(TEXTAREA)$/.test(e.target.tagName) || (e.target.tagName === "INPUT" && /^(text|url|email)$/.test(e.target.type))) L.typed = true;
    });
    return function () { stack = stack.filter(function (x) { return x !== L; }); };
  }
  // one that waits in the page: on top from the moment it is shown
  function follow(L) {
    L.was = seen(L.el);
    if (!window.MutationObserver) return;
    var mo = new MutationObserver(function () {
      if (!L.el.isConnected) return mo.disconnect();
      var now = seen(L.el);
      if (now && !L.was) { L.at = ++seq; L.typed = false; }
      L.was = now;
    });
    mo.observe(L.el, { attributes: true, attributeFilter: ["hidden", "class", "style"] });
  }
  function order() {                                   // what is open, the lowest first
    stack = stack.filter(function (L) { return L.fn || L.el.isConnected; });
    var up = stack.filter(alive), state = function (L) { return L.fn && !L.opts.box && !L.opts.over; };
    var wins = up.filter(function (L) { return !state(L) && !L.opts.over; }).sort(function (a, b) { return a.at - b.at; });
    up.filter(state).sort(function (a, b) { return a.at - b.at; }).forEach(function (L) {
      var host = L.opts.in ? L.opts.in() : null, at = 0;
      if (host) wins.forEach(function (w, i) { var box = w.el || (w.opts.box && w.opts.box()); if (box && (box === host || box.contains(host))) at = i + 1; });
      while (at < wins.length && state(wins[at])) at++;   // the states of one place, the later one first
      wins.splice(at, 0, L);
    });
    return wins.concat(up.filter(function (L) { return L.opts.over; }).sort(function (a, b) { return a.at - b.at; }));
  }
  function name(L) { return L.opts.id || (L.el ? L.el.id || String(L.el.className).split(/\s+/).slice(0, 2).join(".") : "state"); }
  function unwritten(L) { var a = L.opts.asks; return typeof a === "function" ? !!a(L.typed) : !!a && L.typed; }
  function askDrop(L, e) {
    L.asking = true;
    return window.HeresyDialog.confirm("Let what you wrote here go?\n\nIt is kept nowhere: closed now, it is lost.", { ok: "Let it go", cancel: "Back to it", danger: true })
      .then(function (yes) { L.asking = false; if (yes) { L.typed = false; return L.close(e) !== false; } return false; });
  }
  function leave(el, e) {
    var L = stack.filter(function (x) { return x.el === el; })[0];
    if (!L || L.asking || question(el)) return Promise.resolve(false);
    if (unwritten(L) && window.HeresyDialog) return askDrop(L, e);
    return Promise.resolve(L.close(e) !== false);
  }
  // the question that stands: nothing opened later over it holds the place asked about (a menu, a grid of emoji have their own keys and presses)
  function question(at) {
    if (!stack.some(function (L) { return L.opts.keys && L.el && L.el.isConnected; })) return null;   // asked at every key: cheap while there is none
    var list = order().filter(function (L) { return !L.opts.over; }), i = list.length - 1, box;
    while (i >= 0 && !list[i].opts.keys) i--;
    if (i < 0) return null;
    for (var j = i + 1; j < list.length; j++) { box = list[j].el || (list[j].opts.box && list[j].opts.box()); if (box && at && at.nodeType && box.contains(at)) return null; }
    return list[i];
  }
  function browsers(e) { return /^F\d+$/.test(e.key) || ((e.ctrlKey || e.metaKey || e.altKey) && /^(Key[FGKNPRS]|Digit\d|Numpad\d)$/.test(e.code)); }
  function silent(e) {                                 // a key pressed while a question stands is the question's, and no window's under it
    var code = e.code || e.key, Q = question(document.activeElement);
    if (e.repeat ? answered[code] && answered[code] !== Q : Q && browsers(e)) {   // held down past its answer: not the window's Enter, nor the next question's
      if (e.repeat) { e.preventDefault(); e.stopImmediatePropagation(); }
      return;
    }
    if (!e.repeat) { if (Q) answered[code] = Q; else delete answered[code]; }
    if (!Q || browsers(e)) return;
    e.stopImmediatePropagation();
    if (e.repeat && !answered[code] && /^(Enter| )$/.test(e.key)) return e.preventDefault();   // pressed before the question came: it is no answer to it
    if (!e.isComposing) Q.opts.keys(e);
  }
  function release(e) { var code = e.code || e.key; if (answered[code]) { delete answered[code]; e.stopImmediatePropagation(); } }   // a key pressed before the question is let go where it was pressed
  function press(e) {
    if (e.type === "pointerdown") ALWAYS.pointerdown.forEach(function (fn) { fn(e); });
    var Q = question(e.target);
    if (!Q || !Q.el.contains(e.target)) return;
    e.stopImmediatePropagation();
    if (e.type === "mousedown" && e.target === Q.el && Q.opts.beside) Q.opts.beside(e);
  }
  function key(e) {
    ALWAYS.keydown.forEach(function (fn) { fn(e); });
    if (e.key !== "Escape") return silent(e);
    if (e.defaultPrevented || e.isComposing) return;
    var list = order(), done = false;
    if (e.repeat) done = list.length > 0;              // a key held down closes one thing, not the whole pile
    else for (var i = list.length - 1; i >= 0 && !done; i--) {
      if (unwritten(list[i]) && window.HeresyDialog) { askDrop(list[i], e); done = true; }
      else done = list[i].close(e) !== false;
    }
    if (done) { e.preventDefault(); e.stopImmediatePropagation(); }
  }
  window.addEventListener("keydown", key, true);
  window.addEventListener("keyup", release, true);
  window.addEventListener("pointerdown", press, true); window.addEventListener("mousedown", press, true);
  window.RuachEsc = { on: on, leave: leave, always: function (type, fn) { ALWAYS[type].push(fn); }, open: function () { return order().map(name); }, top: function () { var l = order(); return l.length ? name(l[l.length - 1]) : ""; } };
})();
