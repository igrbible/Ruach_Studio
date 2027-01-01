// HERESY 3570 (the audit of 28.12.2026, A-10: 33 of the 48 grey buttons with a tip stood silent under the pointer, and tens had no reason at all): why a
// thing is grey now, one list for every room. The page's tip (app.js showTip) asks here whenever its target cannot be pressed and says the answer
// first, then what the thing does. An element may carry its own reason in data-grey (the words said only while it is grey); the list names the rest:
// [selector, reason], the first that matches; a reason is words, a function of the element that gives them, or true where the thing's own tip or title
// already turns into the reason. A thing just pressed and grey until its answer comes says so by itself. A new grey button without a reason fails the
// page suite twice (3570): by its id, read from the sources, and by standing grey on the page anywhere in the whole run.
// MENU is the same for the items of the Studio's menus, by their English label; an item's own `why`, or its hint, comes before it.
(function () {
  "use strict";
  var $ = function (id) { return document.getElementById(id); };
  var OWN = true;
  var MIN = "It is as small as it goes", MAX = "It is as large as it goes", HOME = "It is at its usual size already";
  var BUSY = "Its work is still going: it opens again when that ends", TAKE = "Choose a take first", LAB = "The lab does not answer: it opens again when the lab is back";
  var UNDO = "Nothing to undo", REDO = "Nothing to redo", NOTHERE = "It is not on this computer", DAW = "Open a take in the DAW first";
  var PLAN = "There is no plan of the clip yet: make it first", TRANS = "SheetSage2 is not on this machine: Engine → Models and LoRAs fetches it";
  var SCORE = "This take has no score", EMPTYPL = "No song here to play: the playlist is empty, or none has the mark chosen";
  function says(el, re) { return re.test(window.RuachI18n ? RuachI18n.enAttr(el, "data-tip") : el.dataset.tip || ""); }   // its own tip, in English whatever the page's language
  function busy(id) { var e = $(id); return !!e && !!e.dataset.busy && e.dataset.busy !== "0"; }
  function cardOf(sel) { return function (el) { var e = document.querySelector(sel); return (e && !e.hidden && e.textContent.trim()) || ""; }; }   // the words that stand beside it
  function step(d) { return d < 0 ? MIN : d > 0 ? MAX : HOME; }
  function vd(more) { return function (el) { var v = $("vdWrite"); return v && v.disabled && $("vdExport") && $("vdExport").disabled ? PLAN : (typeof more === "function" ? more(el) : more) || BUSY; }; }
  function host(el) { var p = el.closest(".llm-pane"); return p && p.classList.contains("is-off") ? "Tick it first: a writer that is not ticked is never asked" : $("orKeySave") && $("orKeySave").disabled ? LAB : BUSY; }
  function engine() { return $("computeCard") && $("computeCard").classList.contains("is-off") ? "This server has no engine settings; its start-up flags decide." : "This engine has no such setting yet: build it again (./build.sh --server)"; }
  function choice(el) {                              // the Studio's own list standing for a <select>
    var box = el.closest(".hc-box"), sel = box && box.previousElementSibling;
    if (!sel || sel.tagName !== "SELECT") return "";
    if (sel.disabled) return of(sel);
    if (el.classList.contains("hc-step")) return "No other choice on this side";
    var o = sel.options[+el.dataset.i];
    return (o && (o.dataset.grey || o.title)) || NOTHERE;
  }

  var WHY = [
    // the bar, the player, the sizes of text
    ["#unloadModel, #unloadNow", function (el) { return $("unloadModel").classList.contains("is-loaded") ? "It is at work now: it can go when that ends" : says(el, /nothing is loaded$/) ? OWN : "Nothing is loaded"; }],
    ["[data-fs]", function (el) { return step(el.dataset.fs.slice(1) === "-" ? -1 : el.dataset.fs.slice(1) === "+" ? 1 : 0); }],
    ["[data-fstep]", function (el) { return step(el.dataset.fstep.slice(-1) === "-" ? -1 : 1); }],
    ["[data-lyr-z]", function (el) { return step(+el.dataset.lyrZ); }], ["[data-sheet-z]", function (el) { return step(+el.dataset.sheetZ); }], ["[data-hg-z]", function (el) { return step(+el.dataset.hgZ); }],
    ["[data-eq='w-']", MIN], ["[data-eq='w+']", MAX],
    ["#plPrev", "No song before this one in the list"], ["#plNext", "No song after this one in the list"],
    [".hc-opt, .hc-pick, .hc-step", choice],
    [".hd-item", function (el) { return el.dataset.tip ? OWN : ""; }],   // a row of the Studio's list window that cannot be chosen: its own tip says why (a frozen workspace)
    [".hc-row", function (el) { var o = window.HeresyChoices && HeresyChoices.optionOf && HeresyChoices.optionOf(el); return (o && (o.dataset.grey || o.title)) || NOTHERE; }],
    // the Musician
    ["#tcList [aria-disabled=true]", OWN],            // the tags offered: the row says «already at line 1»
    ["#planBtn, #deleteTake", OWN], ["#scoresBtn", function () { return $("planBtn").disabled ? "Direct mode writes no score: choose Full plan or Melody only to plan one" : BUSY; }], ["#styleDel, #setupDel, #wrStyleDel", "Only one of your own can be deleted: choose it in the list first"], ["#assistBriefDel", "Choose a saved brief first"], ["#presetReset", "Nothing is changed"],
    ["#generateBtn, #styleSugMore", BUSY], ["#coverListen", "Choose a recording first"], ["#coverFromTake", "No take has a score to cover yet"],
    ["#coverMatch", function () { return $("coverFile").disabled ? TRANS : busy("coverAudioStatus") ? BUSY : "Whisper is not on this machine: Engine → Models and LoRAs fetches it"; }],
    ["#coverFile, #coverTask, #coverFromAudio, #backRead, #backSing, #backFile, #backSplit, #backTake, #backPick", function () { return $("coverFile").disabled ? TRANS : BUSY; }],
    ["#transcriberModes", TRANS], ["#transcribers input", function (el) { return $("coverFile").disabled ? TRANS : el.closest("[data-tip]") ? OWN : ""; }],
    ["#formMidi, #formMarkers", "No score in the box yet: load one, plan one in Full, or import a MIDI file first"], ["#takeMidi, #takeMarkers, #dlScore", SCORE], ["[data-sheet]", "The score cannot be read as notes"],
    [".stab[data-score]", "The notes could not be drawn: the score stands as text"],
    ["#museBtn", function () { return busy("museBtn") ? BUSY : "No writer is ready: Engine → Writer and Artwork"; }],
    ["#assistStructure", "This task writes no lyrics, so it has no structure"], ["#applyLyrics", "This draft holds a style alone"], ["#arrSing", BUSY],
    [".chip.ghosted", BUSY], ["[data-wave-toggle]", "It is muted: bring it back to draw its wave"], [".lora-pick, .curve-mode", OWN],
    [".lora-half input", function (el) { return el.closest(".lora-half").classList.contains("is-off") ? OWN : "It is muted: bring it back first"; }],
    ["#swT", "The tempo is free here, so a bar has no time of its own"], ["#swGo", function (el) { return cardOf("#swHint")(el) || "No writer is ready: Engine → Writer and Artwork"; }],
    [".hw-add", "Eight windows at most, one for each instrument here"], [".se-ear", BUSY], [".se-line input", "It was not heard in this take, so its place is not known"], [".se-go, .se-clear", "The queue is empty: choose an edit above first"], [".se-act", OWN],
    ["#rollEdgeLo", "The lowest octave is in sight"], ["#rollEdgeHi", "The highest octave is in sight"],
    ["#glossRun, #ktRun", function (el) { return window.HeresyWeights && HeresyWeights.has && !HeresyWeights.has("whisper") ? "Whisper is not on this machine: Engine → Models and LoRAs fetches it" : BUSY; }],
    ["[data-sh]", function (el) { return el.dataset.sh === "listen" ? "Fewer than two takes were made from these two" : "This is what stands in the form now"; }],
    ["[data-vr='before']", "It is the first version"], ["[data-vr='delete']", "It is locked: unlock it first"],
    [".mxe-size, .mxe-q", BUSY], [".mxe-way input", "This way is not open for this take: the words beside it say why"], [".mxe-go", function () { var s = document.querySelector(".mxe-stop"); return s && !s.hidden ? BUSY : cardOf(".mxe-note")() || SCORE; }],
    // the Engine
    ["#modelPick", "Only one model is here"], ["#setQueueMax, #setKvQ8, #setUnloadAfter, #setUnloadAtOnce, #computeCard *", engine],
    ["#vllmTest, #lmstudioTest, #ollamaTest, #orTest, #ownTest", host], ["#orKeySave, .llm-on input", LAB],
    ["#orKeyForget", function () { return $("orKeySave").disabled ? LAB : "No key is kept"; }],
    ["#ownUse, #ownDevice, #ownBackend", "The Studio's own writer is not on this machine yet: fetch it first"], ["#ownVariant", "Only one size of it is here"], ["#ownStop", "It is not in memory"],
    ["#gpuSave", OWN],                                 // grey where no card is listed: its tip says it (heresy-gpus.js)
    ["#dbgTrail", "Turn the journal on first"], ["#updCheck, #updMode", BUSY], ["#radioOn, #vdjOn", LAB], ["#insGuard, [data-ins]", function (el) { return el.dataset.grey || LAB; }],   // HERESY 3584: heresy-instru.js says which
    ["#bkNow, #sunScan, #wtSumsRun", BUSY],
    ["#accSave", function () {
      var on = document.querySelector('#accForm input[name="accMode"]:checked');
      if (!on) return cardOf("#accWhy")() || "Choose who may open the Studio first";
      var box = document.querySelector("#accForm textarea, #accForm input[type=text]");
      return on.value === "list" && box && !box.value.trim() ? "Write a network into the list first" : cardOf("#accWhy")() || "Nothing is changed";
    }],
    ["#wtFetch, #wtCheck, [data-wt-part], [data-wt-extra], [data-wt-tier]", function (el) {
      if (el.classList.contains("is-here")) return OWN;
      var t = el.closest(".wt-tier"), b = $("wtFetch");
      return b && b.hidden && el.id === "wtCheck" ? "The Studio's downloader is not here" : b && b.disabled ? "Another download is on its way: one at a time" : t ? "Not enough room on this disk" : "Another download is on its way: one at a time";
    }],
    ["[data-pl-move], [data-pl-home], [data-pl-relink]", "Another folder is moving, or this one is missing"], ["#anFind, #anMeasure", BUSY],
    ["#auProbe, #auLoop, #auMonKeep, #auMonTone, #auMonStop", function () { return busy("auLoop") || !$("auMonKeep").disabled ? BUSY : "Only on Linux, through ALSA"; }],
    [".ptq-all", "Nothing is moved: every knob stands at the preset"], [".ptq-play", BUSY], ["#ptqActivate, #ptqSerial", function () { return $("ptqActivate").disabled && $("ptqSerial").disabled && !busy("ptqActivate") ? "The program is not on this machine yet: fetch it first" : BUSY; }],
    // the Librarian
    ["#collEmpty", "Nothing here to delete"], ["#collRestore", "Check what comes back first"],
    ["#collCompare", function (el) { return el.disabled ? "Check two takes first" : OWN; }], [".coll-check input[title]", OWN], [".coll-check input, .coll-ren, .coll-act", BUSY],
    ["[data-pl-go]", EMPTYPL], ["[data-pl-shuffle]", "A deck to shuffle takes two songs"],
    ["[data-ds='midi']", "This size has transcribed it already, or does it now"], ["[data-ds]", BUSY],
    ["[data-ln-open]", OWN], ["#histClear", "Nothing here to clear"], ["[data-aeq='prev']", "It is the first of them"], ["[data-aeq='next']", "It is the last of them"],
    ["[data-aeq='ok']", function (el) { return el.textContent.trim() && document.querySelector(".aeq-gain") && /\u2026/.test(document.querySelector(".aeq-gain").textContent) ? BUSY : "It has its version B already"; }],
    [".cmp-bulk", "Pick a take's version by its number first"], ["[data-cmp='ab']", "Pick two versions by their numbers first"], ["[data-cmp='ears'], [data-ears-src]", OWN],
    ["[data-ear-guess]", "Turn the blind test on first"], ["[data-ear='check']", BUSY],
    // the Artist
    ["#arDraw", function (el) { return $("arBrush") && $("arBrush").disabled ? OWN : el.dataset.tip && $("arCost") && !$("arPrompt").value.trim() ? "Write what to draw first" : !document.querySelector("#arShapes [aria-pressed=true], #arShapes input:checked") ? "Pick a shape first" : OWN; }],
    ["#arBrush", function () { return $("arDraw").dataset.tip || NOTHERE; }],   // grey where no painter is here: Draw's tip has the words
    [".ar-shape input", "A size of your own is on: turn Advanced off to choose a shape"], ["#arRefStr, #arRefNoise, #arRefFit", "Qwen-Image 2.1 has no such setting: it works with “to paint from”"],
    ["#arStop", "It is stopping already"], [".ar-acts [data-act='again'], .ar-acts [data-act='trash']", "It is still being drawn"], ["#arLight", "Turn it on beside it first"], ["#arFromTake, #arLetTake", TAKE],
    ["#arGridDraw", function () { return $("arCfOn").disabled ? "The lab started before this was made: start the Studio again" : !/^qwen2512/.test($("arPainter").value) ? "The grid is Qwen-Image 2512's: choose it as the painter" : "64 pictures at most: take something out"; }],
    ["#arCfOn", "The lab started before this was made: start the Studio again"], ["#arRegAdd", "Three regions at most"], ["#arLoraAdd", "This painter takes no adapters"],
    [".ar-cover", TAKE], [".ar-aside, [data-up]", OWN], ["[data-get-x]", BUSY], ["[data-uc-paint]", function (el) { var w = document.querySelector("[data-uc-paint-why]"); return (w && w.textContent) || ""; }],
    ["[data-uc='go']", "The picture would pass 10,240 px: take a pass away"], ["[data-li='list']", "It is made for another painter"],
    ["[data-cv='look']", BUSY], ["[data-cv='fetch']", "Look the address up first: only an adapter that is not here yet can be fetched"],
    // the Refiner
    ["#pcRun", "The way is running: Stop ends it"], [".pcv-stop", "It is stopping already"], ["#postDaw, #postTree", TAKE], ["[data-dv-split]", "A split is running"], ["#upRun, #dbRun, #rmRun, #inRun", BUSY],
    ["#rmPreset, #rmDeess, #rmDeessMode", "It shapes stems before they are mixed: choose a set of stems as the source"], ["#mdRun", function () { return cardOf("#mdState")() || BUSY; }],
    ["[data-dv-report]", BUSY], ["#cmpGo", cardOf("#cmpSay")],
    ["[data-bk='add']", function () { var v = document.querySelector(".bk-n"), n = v ? v.textContent.split("/").map(Number) : [0, 1]; return n[0] >= n[1] ? "The bucket is full" : "Choose a take first: one that is not in the bucket"; }],
    ["[data-bk='empty'], [data-bk='run']", function (el) { return document.querySelector(".bk-row") ? "The way is running: Stop ends it" : "The bucket is empty"; }],
    [".nd-until, [data-nd='until']", function () { return $("pcRun") && $("pcRun").disabled ? "The way is running: Stop ends it" : TAKE; }],
    [".pl-run", function (el) { var p = el.closest(".pl-panel"), s = p && p.querySelector("select"); return p && p.querySelector(".pl-stems") ? "Split the take into stems first" : s && !s.value ? "Choose a plugin first" : BUSY; }],
    ["[data-cv='undo'], [data-tlact='undo'], #mxUndo, [data-nl='undo']", UNDO], ["[data-cv='redo'], [data-tlact='redo'], #mxRedo, [data-nl='redo']", REDO],
    // the DAW
    ["[data-act='tab']", "Choose a strip first"], [".mc-detach, .mc-dm", OWN], ["[data-act='addvca']", "Sixteen VCAs at most"], ["[data-act='addbus']", "Eight buses at most"],
    ["[data-act='lnkup']", "It is the first of the chain"], ["[data-act='lnkdown']", "It is the last of the chain"], ["[data-act='insrender']", "Nothing in the chain is on, or it renders now"],
    ["[data-act='insback']", "The lane plays the version it was split with"], ["[data-act='inssave']", "The chain is empty"], ["[data-act='fendclear']", "It ends with the song already"],
    ["[data-act='addband']", "Eight bands at most"], ["[data-act='flat']", "It is flat already"], ["#mxDock .mc-chip[aria-disabled=true]", "It runs in the chain already"],
    ["[data-act='lnkvstre']", BUSY], ["#mxDock .dv-caps .mc-chip", "Nothing is copied yet"], ["[data-act]", BUSY],
    ["[data-mx='spec']", "The rest is what no stem took: it has no picture of its own"], ["[data-mx='vercycle']", "It has one version"],
    ["#mxSplitAgain, #mxVoiceOf, #mxMidiIn, #mxAudioIn, .mx-midi, .mx-audio", function () { return $("mxPlay") && $("mxPlay").disabled ? DAW : BUSY; }],
    ["#mxSplitGo", BUSY], ["#mxProjGo", function () { return cardOf(".mx-split-acts .is-bad")() || BUSY; }],
    ["[data-split], [data-proj]", BUSY], ["#mxMix", function (el) { return says(el, /^Nothing to mix/) ? OWN : $("mxPlay") && $("mxPlay").disabled ? DAW : BUSY; }], ["#mxStop", BUSY], ["#mxDock *, .mx-head *, #mxPlay, #mxRef, #mxLayerBtn, #mxNoteLaneBtn, #mxReset", DAW],
    ["[data-mxl='lay']", BUSY], ["[data-nl-inst], [data-nn-inst]", OWN], ["[data-nn='make']", "Choose an instrument first"],
    ["[data-dw-reaper], [data-dw-dawproject]", TAKE],
    // the Narrator
    ["#rdGo", function (el) { return el.getAttribute("aria-disabled") === "true" ? OWN : cardOf("#rdSay")() || "No engine of the Narrator is here: Engine → Models and LoRAs fetches it"; }], ["#rdTier", "On the processor it reads whole: the choice is a card's"], ["#rdOwnRun", "Nothing has been read here yet"],
    ["#rdTrFile, #rdTrGo", function () { return busy("rdTrGo") ? BUSY : "Whisper is not on this machine: Engine → Models and LoRAs fetches it"; }], ["#rdTrClean", BUSY],
    ["#rdGmapReset", "It is as it came"], ["#rdGmapUndo", UNDO], ["#rdGmFind, #rdGmAdd", "The list stands as plain text now: the table has them"],
    ["#rdOwnA, #rdOwnB, #rdOwnAll, #rdOwnSel", "Choose a recording first"], ["#rdOwnStop", "Nothing plays"], ["#rdOwnTrim", function () { return $("rdOwnAll").disabled ? "Choose a recording first" : "The piece is too short or too long: move its edges"; }],
    ["#rdOwnHear", "Trim the piece first"], ["#rdDsGo", OWN], ["[data-fx='undo']", UNDO], ["#rdGapsHere, #rdGapsCopy, [data-fx='gaps'], [data-fx='gapsCopy']", "No pause is changed here"], ["[data-fx], [data-gap], .rd-gap input", "This part is being read anew"],
    ["[data-act='check']", BUSY],
    // the Videographer
    ["#vdMake, #vdEmptyFilm, #vdEmptyGo", function () { return $("vdTake") && $("vdTake").textContent.trim() ? BUSY : TAKE; }], ["#vdSave", vd("Nothing is changed")], ["#vdExport, #vdWrite, #vdEditZip, #vdAnimatic, #vdClip, #vdShootAll, #vdDrawAll, #vdCutsOn, #vdReel, #vdReelPart, #vdReelLyrics, #vdWorlds", vd(BUSY)],
    ["#vdUpAll", vd("No shot waits for the upscale")], ["#vdSplitLong", vd("No shot is longer than one pass")], ["#vdPrev", "It is the first shot"], ["#vdNext", "It is the last shot"],
    ["#vdTitleLook", PLAN], ["#vdClipTitleStyle", "The look of the words chosen draws the title too"], [".vdl-pack", "The song has no such lines"], ["[data-vdfrom]", "Nothing more was filmed on this side"], ["[data-vdfgo]", OWN], ["#vdFilm", BUSY], ["[data-vdfstop]", "It is stopping already"],
    ["#vdhChild", OWN], ["#vdhUse", "Choose a photo and say in a line who it is"], ["[data-tlact='screen']", OWN],
    // the Trainer
    ["#trMake, #trSgRun, [data-voice-go], #trListenGo", function (el) { return el.id === "trListenGo" && !/\d+ \/ \d+/.test(el.textContent) ? "No track here can be heard yet" : BUSY; }],
    ["#trRun", function () { return cardOf("#trRunSay")() || BUSY; }], ["#tr_transcriber", "This way of training reads with SheetSage2 alone"], ["#tr_quant", "The 4.6B trains in BF16 alone"], [".tr-bask-opt", NOTHERE],
    ["[data-zoom]", "The whole run is in sight"], ["[data-layer]", "The run has no such curve"], ["[data-pickgo]", "Choose something first"], ["#bbClean", BUSY], ["#bbNotes, #bbBuild", function () { return $("bbClean").disabled ? BUSY : "The step before it comes first"; }],
    ["[data-pick]", "Unfit for the bank: too short, or its pitch is not steady"],
    // the Writer
    ["#wrSort, #wrFilter, #wrGroupBtn, #wrSearch, #wrSortBtn, #wrFilterBtn", "The trash is a plain list: leave it first"], ["[data-realm]", "An older version is in sight: go back to the document first"], ["#tpEdDel", "The Studio's own profile cannot be deleted"],
    // the tour, the restore, the choice of a base
    ["[data-tour='back']", "It is the first step"], ["[data-tour]", "This room is not here now: Engine → Defaults brings it back"], ["[data-do]", BUSY],
    // HERESY 3576: the stems brought: everything in its window waits while the lab lays them; «beside the take in hand» wants a take
    [".bs-box [data-bs-to]:not([data-bs-to='new'])", function () { var x = document.querySelector(".bs-box .hd-no"); return x && x.disabled ? BUSY : TAKE; }], [".bs-box *", BUSY]
  ];

  var MENU = {
    "Into the Refiner's bucket": "The Refiner is not open yet", "Link to the document in hand": "No document is in hand in the Writer", "Drawing artwork…": "Its picture is being drawn", "Artwork waits for a card…": "It starts by itself when a card has room",
    "All of it to the form": "An upscale has no form of its own", "Letter it": "Lettering a finished picture is Qwen-Image 2.1's: it is not on this machine", "Copy the prompt": "It has no prompt",
    "Add it to the list": "It is made for another painter", "Its trigger words into the prompt": "It has no trigger words", "Copy its trigger words": "It has no trigger words", "Look it up on Civitai": "It is looked up already", "Its page on Civitai": "Look it up on Civitai first",
    "Everything back, its workspaces and sections made again": "The trash is empty", "Wipe out the trash for good…": "The trash is empty", "Fold every section": "No workspace here has sections", "Unfold every section": "No workspace here has sections",
    "Lay at the playhead": "Copy a piece of this lane first", "The spread of its level…": "No level is drawn here", "The line taken off": "No line is drawn here",
    "The chord lane": "The score has no chords", "The notes lane": "The take has no notes to show", "The words lane": "The words are not placed in time yet",
    "A bar begins here": "The beats are not heard yet", "Twice the tempo": "The beats are not heard yet", "Half the tempo": "The beats are not heard yet", "Beats a bar": "The beats are not heard yet", "As heard": "Nothing is changed",
    "Straight": "Stand on a line between two points", "Curve: the change comes late": "Stand on a line between two points", "Curve: the change comes early": "Stand on a line between two points", "Hold, then step": "Stand on a line between two points", "S-curve": "Stand on a line between two points",
    "Run up to here": "Choose a take first, or wait until the way has run"
  };

  var pressed = new WeakSet();
  document.addEventListener("click", function (e) { var b = e.target && e.target.closest && e.target.closest("button, input, select, [role=button]"); if (b) pressed.add(b); }, true);
  function off(el) { return !!el && (el.disabled === true || el.getAttribute("aria-disabled") === "true" || el.classList.contains("is-disabled")); }
  function named(el) {                                 // its own words, or the list's: words, true (its tip says it), or null (nobody wrote a reason)
    if (el.dataset.grey) return el.dataset.grey;
    for (var i = 0; i < WHY.length; i++) if (el.matches(WHY[i][0])) { var w = WHY[i][1]; return typeof w === "function" ? w(el) || null : w; }
    return null;
  }
  function of(el) {                                    // the words to say, "" when its own tip says them (or when nobody knows)
    var w = named(el);
    return w === true ? "" : w || (pressed.has(el) ? BUSY : "");
  }
  function menuWhy(it) {                               // a label written in the page's language already is found by its English
    if (!it.disabled) return it.hint || "";
    if (it.why) return it.why;
    var T = window.RuachI18n, k = MENU[it.label] ? it.label : T && T.lang() !== "en" ? Object.keys(MENU).filter(function (x) { return T.t(x) === it.label; })[0] : "";
    return (k && MENU[k]) || it.hint || "";
  }

  window.RuachWhy = { of: of, off: off, menu: menuWhy, BUSY: BUSY,
    knows: function (el) { return named(el) !== null || pressed.has(el); },      // the page suite's question
    lists: function () { return { why: WHY, menu: MENU }; } };
})();
