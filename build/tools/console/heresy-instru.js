// HERESY 3584 (Viktor 30.12.2026 of Fixou's wish for a room of its own, discussion 49: «никаких новых вкладок… карточку инструментала Музыканта с 3 кнопками…
// именно туда, где у нас настройки, выбор полного режима, директор, инструментала»): the card «Instrumental» under the planning modes. Three ways the
// Studio had already, each a button with a line of what will come out: the voice's melody given to an instrument (the box Instrumental), room for a voice
// (All modes, whose third take is the Minus), a new arrangement with nobody singing (its own card, the song's voice unticked). A button turns the very
// switch the mode has, so a way chosen elsewhere lights its button, and the lit one pressed again puts back what it changed. One row while folded, the way
// chosen said in it. Under the buttons the guard of instrumentals (3530): on or off here, and why. Nothing here sings or asks the engine.
(function () {
  "use strict";
  var OPEN = "yue2.insOpen", WAS = "yue2.insWas";
  function $(id) { return document.getElementById(id); }
  if (!$("insCard")) return;
  var CODES = { melody: "Loaded codes already fix the music; clear them to make an instrumental", minus: "Loaded codes fix one take: clear them for All modes" };
  var FULL = "All modes plans in Full plan: Melody only and Direct write no chords for the Minus";
  var NOSONG = "No take here has a score yet, and writing one from a recording needs SheetSage2: Engine → Models and LoRAs fetches it";
  var GUARD = {
    card: ["On: a card beside the Studio's own listens, and your songs do not wait for it", "Off: a card beside the Studio's own could listen, and your songs would not wait for it"],
    own: ["On: it works between the songs on the Studio's only card, if about 17 GB are free there, or else on the processor, tens of minutes a song",
          "Off as shipped, for the Studio has one card: between the songs it would take about 17 GB of it, or tens of minutes a song on the processor"],
    processor: ["On: no card has room for it, so the processor listens, tens of minutes a song", "Off as shipped, for no card has room for it: the processor would take tens of minutes a song"]
  };
  var NOMODELS = "It hears with the stems' models, and they are not here yet: Engine → Models and LoRAs brings them", LAB = "The lab does not answer: it opens again when the lab is back";

  function keep(store, key, v) { try { if (v === null) store.removeItem(key); else store.setItem(key, v); } catch (e) { /* private mode */ } }
  function read(store, key) { try { return store.getItem(key); } catch (e) { return null; } }
  function was() { try { return JSON.parse(read(sessionStorage, WAS) || "null"); } catch (e) { return null; } }   // what the lit way changed: {way, cot, voice, card}
  function mode() { var m = document.querySelector('#modes input[name="cot"]:checked'); return m ? m.value : ""; }
  function pickMode(v) { var m = document.querySelector('#modes input[name="cot"][value="' + v + '"]'); if (m && !m.checked) m.click(); }
  function box(id, v) { var c = $(id); if (c.checked === v) return; c.checked = v; c.dispatchEvent(new Event("change", { bubbles: true })); }
  function open(k) { return $(k + "Mode").getAttribute("aria-pressed") === "true"; }
  function card(k) {                                   // the card open beside the modes: "back", "arr" or none
    ["back", "arr"].forEach(function (x) { if (x !== k && open(x)) $(x + "Mode").click(); });
    if (k && !open(k)) $(k + "Mode").click();
  }
  function on(way) {
    return way === "melody" ? $("instrumental").checked : way === "minus" ? $("allModes").checked : open("arr") && !$("arrVoice").checked;
  }
  function facts() { return window.ruachInsFacts ? window.ruachInsFacts() : { codes: false, transcriber: true, scored: true }; }
  function why(way, f) {                               // why it cannot be chosen now ("" when it can); the lit one can always be pressed
    if (on(way)) return "";
    if (way === "arr") return f.transcriber || f.scored ? "" : NOSONG;
    return f.codes ? CODES[way] : "";
  }

  function undo() {                                    // a song with a voice, and what the lit way changed as it was
    var w = was(), mine = w && on(w.way) ? w : null;
    box("instrumental", false); box("allModes", false);
    if (on("arr")) { box("arrVoice", true); card(mine && mine.card !== "arr" ? mine.card : ""); }
    if (mine && mine.way === "minus" && mine.cot && mode() === "full") pickMode(mine.cot);
    keep(sessionStorage, WAS, null);
  }
  var pressing = false;                                // while a press turns several switches, the page paints between them: nothing is judged then
  function press(way) {
    var lit = on(way);
    if (!lit && why(way, facts())) return;
    pressing = true;
    undo();
    if (!lit) {
      keep(sessionStorage, WAS, JSON.stringify({ way: way, cot: mode(), card: open("back") ? "back" : open("arr") ? "arr" : "" }));
      if (way === "melody") box("instrumental", true);
      else if (way === "minus") { pickMode("full"); box("allModes", true); }
      else { box("arrVoice", false); card("arr"); $("arrCard").scrollIntoView({ block: "nearest" }); }
    }
    pressing = false;
    paint();
  }

  // ------------------------------------------------------------------ painted in English: the page's language is laid over it
  function put(el, text) { if (el.dataset.en !== text) { el.dataset.en = text; el.textContent = text; } }
  function attr(el, name, v) { if (v === null) el.removeAttribute(name); else if (el.getAttribute(name) !== v) el.setAttribute(name, v); }
  function paint() {
    var f = facts(), lit = "", w = was();
    if (!pressing && w && !on(w.way)) {             // turned off by hand or by a new song: nothing is owed any more
      keep(sessionStorage, WAS, null);
      if (w.way === "arr" && !open("arr")) box("arrVoice", true);   // its card closed: opened next, it is as it comes
    }
    Array.prototype.forEach.call(document.querySelectorAll("#insWays [data-ins]"), function (b) {
      var way = b.dataset.ins, is = on(way), no = why(way, f), line = b.querySelector("small");
      if (!line.dataset.own) line.dataset.own = line.textContent;
      attr(b, "aria-pressed", is ? "true" : "false");
      if (b.disabled !== !!no) b.disabled = !!no;
      attr(b, "data-grey", no || null);
      put(line, no || (is && way === "minus" && mode() !== "full" ? FULL : line.dataset.own));
      if (is && !lit) lit = b.querySelector("strong").dataset.name;
    });
    put($("insNow"), lit || "three ways");
    $("insCard").classList.toggle("is-on", !!lit);
    var V = window.HeresyVoice, way = V ? V.state.way : null, g = $("insGuard");
    g.checked = !!V && V.on();
    g.disabled = way === "" || way === null;
    attr(g, "data-grey", g.disabled ? (way === "" ? NOMODELS : LAB) : null);
    put($("insGuardSay"), way === "" ? NOMODELS : way === null || !GUARD[way] ? LAB : GUARD[way][g.checked ? 0 : 1]);
  }
  function fold(is) {
    $("insWays").hidden = !is;
    attr($("insHead"), "aria-expanded", is ? "true" : "false");
  }

  $("insHead").addEventListener("click", function () {
    var is = $("insWays").hidden;
    fold(is); paint();
    keep(localStorage, OPEN, is ? "1" : null);
    if (is) $("insCard").scrollIntoView({ block: "nearest" });
  });
  $("insWays").addEventListener("click", function (e) {
    var b = e.target.closest("[data-ins]");
    if (b && !b.disabled) press(b.dataset.ins);
  });
  $("insGuard").addEventListener("change", function () {   // the switch of Engine → Defaults, turned from here
    var c = $("voiceGuard");
    if (c && c.checked !== this.checked) c.click();
    paint();
  });
  fold(read(localStorage, OPEN) === "1");
  window.HeresyInstru = { paint: paint, press: press, on: on };
  paint();
})();
