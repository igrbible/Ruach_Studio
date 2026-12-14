// HERESY 3166 (Viktor, late November 2026, for 2.1.0: the outputs folder fattens silently, takes, stems, probes and mixes): Engine → Disk space, the
// outputs' watchdog. The outputs' size and the free room of their disk (the lab's /lab/storage/watch, from places.py's own count, every 10 minutes at
// most), against two lines the user sets: the outputs past a size (empty: past the room still free on their disk) and the disk keeping less than a floor
// (20 GB at first); either crossed puts a mark in the player's bar (every room; a click opens Engine → Disk space) and says it once in a toast, once
// per crossing in this browser (ruach.diskWatchSaid). It deletes nothing itself: Disk space offers the ways the Studio already has, the Librarian's
// trash (its emptying is the Librarian's own, asked first), the Artist's, the biggest workspaces (opened in the Librarian) and a move of the songs to
// a bigger disk (Engine → Folders). The lines live in the page's settings (yue2.diskWatch "off", yue2.diskWatchCap, yue2.diskWatchFloor, in GB).
// HERESY 3167 (the same ask): the Studio's folder as a sunburst of three rings, drawn here in SVG, no library: the models by family, the outputs by
// realm and workspace, your data, the caches (uv, pip, Hugging Face, SYCL… outside the folder too, said so), the trash and the rest; measured by the
// lab in the background (/lab/storage: a child at the lowest priority, cached, an hour at most between measures, «Count again» asks one now), never
// a request kept waiting. The pointer on a part says its path and size; a click on a part with parts of its own zooms in, the middle zooms out.
//   HeresyStorage.watch() · .state() · .tree() · .zoom(path) (the checks)
(function () {
  "use strict";
  var KEY_ON = "yue2.diskWatch", KEY_CAP = "yue2.diskWatchCap", KEY_FLOOR = "yue2.diskWatchFloor", SAID = "ruach.diskWatchSaid";
  var FLOOR = 20, FIRST_MS = 15000, EVERY_MS = 600000, GB = 1e9;
  var CATS = { models: "Models", outputs: "Outputs", user: "Your data", caches: "Caches", trash: "Trash", rest: "The rest" };
  // the parts' colours: six hues apart for a light page and for a dark one (the theme's own ground decides which), the rings below them fainter
  var HUES = { light: { models: "#3b6fb6", outputs: "#2f8f5b", user: "#8a5cc2", caches: "#b07d12", trash: "#c4473a", rest: "#6f7b88" },
               dark: { models: "#6ea0e6", outputs: "#5cc48a", user: "#b48ef0", caches: "#e0b04a", trash: "#ef7a6c", rest: "#9aa5b1" } };
  var S = { w: null, werr: "", t: null, terr: "", zoom: [], hover: null, timer: 0, tTimer: 0, asking: false, seen: false };
  function $(id) { return document.getElementById(id); }
  function tr(s) { return window.RuachI18n ? window.RuachI18n.t(s) : s; }
  // the English filled first, then the whole looked up: the catalogs' patterns take its counts' plural forms («{#0} files»); the sizes come in the
  // page's language already (size())
  function fmt(s) { var a = arguments; return tr(String(s).replace(/\{(\d)\}/g, function (m, i) { return a[+i + 1] != null ? a[+i + 1] : ""; })); }
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function recall(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function store(k, v) {
    try { if (v === null || v === "") localStorage.removeItem(k); else localStorage.setItem(k, v); } catch (e) { /* private window */ }
    if (window.HeresySettings && k.indexOf("yue2.") === 0) { clearTimeout(store.t); store.t = setTimeout(function () { window.HeresySettings.flush(); }, 150); }
  }
  function loc() { return window.RuachI18n && window.RuachI18n.locales ? window.RuachI18n.locales() : undefined; }
  function num(n) { try { return Number(n).toLocaleString(loc()); } catch (e) { return String(n); } }
  function size(b) {                                // 347 GB, 1.2 TB, 640 MB: decimal, as the disks themselves are sold and as the system bar says
    if (b == null || !isFinite(b)) return "?";
    var u = ["B", "KB", "MB", "GB", "TB", "PB"], k = 0;
    while (b >= 1000 && k < u.length - 1) { b /= 1000; k++; }
    return tr((b >= 100 || k === 0 ? Math.round(b) : b.toFixed(1).replace(/\.0$/, "")) + " " + u[k]);   // «347 ГБ», «3.7 To»: the catalogs' own units
  }
  function ago(at) {
    var s = Math.max(0, Date.now() / 1000 - at);
    return s < 90 ? tr("just now") : s < 5400 ? fmt("{0} min ago", Math.round(s / 60)) : s < 129600 ? fmt("{0} h ago", Math.round(s / 3600)) : fmt("{0} days ago", Math.round(s / 86400));
  }
  function lab(path) {
    return fetch("/lab" + path, { cache: "no-store" }).then(function (r) {
      return r.json().catch(function () { return {}; }).then(function (d) { if (!r.ok) { var e = new Error(d.error || "HTTP " + r.status); e.status = r.status; throw e; } return d; });
    });
  }
  function toast(t, kind, act) { if (window.HeresyToast) window.HeresyToast(t, kind || "", act); }

  // ------------------------------------------------------------------ the lines and the state
  function lines() {
    var cap = parseFloat(recall(KEY_CAP)), floor = parseFloat(recall(KEY_FLOOR));
    return { on: recall(KEY_ON) !== "off", cap: isFinite(cap) && cap > 0 ? cap * GB : null, floor: (isFinite(floor) && floor > 0 ? floor : FLOOR) * GB };
  }
  // "" when all is well; "cap", "floor" or "cap floor" when a line is crossed; null when it cannot be told (nothing counted yet, a disk not read)
  function judge(w) {
    var L = lines();
    if (!w || !w.outputs || !w.disk || w.outputs.bytes == null) return null;
    var out = w.outputs.bytes, free = w.disk.free, cap = L.cap != null ? L.cap : free;
    var over = out > cap, low = free < L.floor;
    return { on: L.on, over: over, low: low, cap: cap, capAuto: L.cap == null, floor: L.floor, out: out, free: free, total: w.disk.total,
             state: (over ? "cap" : "") + (over && low ? " " : "") + (low ? "floor" : "") };
  }
  function words(j) {                              // the crossing in words: the mark's tip, the toast, the card
    var w = [];
    if (j.over) w.push(j.capAuto ? fmt("The outputs ({0}) have grown past the room still free on their disk ({1})", size(j.out), size(j.free))
      : fmt("The outputs ({0}) have passed your line of {1}", size(j.out), size(j.cap)));
    if (j.low) w.push(fmt("their disk keeps only {0} free, under your floor of {1}", size(j.free), size(j.floor)));
    return w.join(" · ");
  }

  // ------------------------------------------------------------------ the mark in the player's bar, the toast once per crossing
  function paintMark(j) {
    var m = $("storeMark");
    if (!m) return;
    var on = !!(j && j.on && j.state);
    if (m.hidden === on) m.hidden = !on;
    if (!on) return;
    m.dataset.s = j.low ? "low" : "over";
    m.dataset.tip = words(j) + ". " + tr("A click: the ways to free space (Engine → Disk space); the Studio deletes nothing by itself");
    m.setAttribute("aria-label", tr("Disk space: a line is crossed"));
  }
  function tell(j) {
    var was = recall(SAID) || "";
    if (!j || !j.on) return;
    if (!j.state) { if (was) store(SAID, null); return; }
    var fresh = j.state.split(" ").filter(function (x) { return was.split(" ").indexOf(x) < 0; });
    store(SAID, j.state);
    if (!fresh.length) return;                     // said already for this crossing
    toast(words(j), "bad", { label: tr("Ways to free space"), fn: openDisk });
  }
  function openDisk() {
    if (window.ruachOpenEngineAt) window.ruachOpenEngineAt("disk");
    setTimeout(function () { var c = $("storageCard"); if (c && c.scrollIntoView) c.scrollIntoView({ block: "start", behavior: "smooth" }); }, 60);
  }

  function watch() {
    if (S.asking) return Promise.resolve(S.w);
    S.asking = true;
    return lab("/storage/watch").then(function (w) {
      S.asking = false;
      if (w.error && !w.outputs) { S.werr = w.error; paintWatch(); return null; }
      S.w = w; S.werr = "";
      var j = judge(w);
      paintMark(j); tell(j); paintWatch();
      clearTimeout(S.retry);
      if (w.outputs && w.outputs.counting) S.retry = setTimeout(watch, 20000);   // its count under way: asked again soon (the ten minutes' round goes on beside it)
      return w;
    }, function (e) {
      S.asking = false;
      S.werr = e.status === 404 || e.status === 403 ? "" : e.message;   // a lab without Disk space (or a proxy refusing it) leaves the bar as it was
      paintWatch();
      return null;
    });
  }

  // ------------------------------------------------------------------ the card: the numbers, the lines, the ways
  function paintWatch() {
    var card = $("storageCard");
    if (!card) return;
    var w = S.w, j = judge(w), L = lines();
    if (!w) { $("stLine").textContent = S.werr ? tr("The lab does not answer:") + " " + S.werr : tr("Asking the lab…"); return; }
    var o = w.outputs || {}, d = w.disk || {};
    $("stLine").innerHTML = esc(tr("Outputs")) + ": <b>" + esc(o.bytes == null ? tr("counting…") : size(o.bytes)) + "</b>" +
      (o.files != null ? " · " + esc(fmt("{0} files", num(o.files))) : "") + (o.counting && o.bytes != null ? " · " + esc(tr("counting again…")) : "") +
      " · " + esc(fmt("their disk: {0} free of {1}", size(d.free), size(d.total))) +
      '<span class="st-path mono" translate="no">' + esc(o.real || o.path || "") + "</span>";
    // the disk as one bar: what else holds it, the outputs, the free room; the line of the outputs and the floor marked on it
    var tot = d.total || 1, used = Math.max(0, (d.total || 0) - (d.free || 0) - (o.bytes || 0)), pc = function (x) { return Math.max(0, Math.min(100, x / tot * 100)); };
    var capAt = j ? pc(used + Math.min(j.cap, tot)) : null, floorAt = j ? 100 - pc(j.floor) : null;
    $("stMeter").innerHTML = '<span class="st-seg st-else" style="width:' + pc(used).toFixed(2) + '%"></span><span class="st-seg st-out' + (j && j.over ? " is-over" : "") +
      '" style="width:' + pc(o.bytes || 0).toFixed(2) + '%"></span><span class="st-seg st-free' + (j && j.low ? " is-low" : "") + '" style="width:' + pc(d.free || 0).toFixed(2) + '%"></span>' +
      (j && j.on && capAt != null && capAt < 100 ? '<span class="st-mark st-cap" style="left:' + capAt.toFixed(2) + '%"></span>' : "") +
      (j && j.on && floorAt > 0 ? '<span class="st-mark st-floor" style="left:' + floorAt.toFixed(2) + '%"></span>' : "");
    $("stMeter").dataset.tip = fmt("The disk: {0} in other files, {1} in the outputs, {2} free", size(used), size(o.bytes), size(d.free));
    $("stOn").checked = L.on;
    if (document.activeElement !== $("stCap")) $("stCap").value = L.cap != null ? +(L.cap / GB).toFixed(0) : "";
    $("stCap").placeholder = j ? (j.free / GB).toFixed(0) : "";   // empty: the room still free on their disk, its value shown
    if (document.activeElement !== $("stFloor")) $("stFloor").value = recall(KEY_FLOOR) || "";
    $("stFloor").placeholder = String(FLOOR);
    var say = $("stSay");
    say.classList.toggle("is-bad", !!(j && j.on && j.state));
    say.classList.toggle("is-good", !!(j && j.on && !j.state));
    say.textContent = !L.on ? tr("Not watched: no mark and no toast, whatever the outputs hold.")
      : !j ? tr("Counting the outputs…")
      : j.state ? words(j) + "."
      : (j.capAuto ? fmt("Within the lines: the outputs are smaller than the room still free on their disk, and the disk keeps more than {0}.", size(j.floor))
        : fmt("Within the lines: the outputs under {0}, the disk keeping more than {1}.", size(j.cap), size(j.floor)));
    paintWays();
  }
  function wayRow(name, note, amount, btns) {
    return '<div class="st-way"><div class="st-way-name"><b>' + name + "</b>" + (note ? "<span>" + note + "</span>" : "") + '</div><span class="st-way-size mono">' +
      esc(amount) + '</span><span class="st-way-acts">' + btns + "</span></div>";
  }
  function trashDays() {
    var s = $("defTrashDays");
    var v = s && s.value ? +s.value : null;
    return v ? fmt("it empties itself after {0} days", v) : v === 0 ? tr("it never empties itself: Engine → Defaults → The trash empties itself") : "";
  }
  function artTrash() {
    var t = S.t && S.t.tree, cat = t && (t.c || []).filter(function (c) { return c.cat === "trash"; })[0];
    return cat ? (cat.c || []).filter(function (c) { return c.artist_trash; })[0] || null : null;
  }
  function paintWays() {
    var box = $("stWays");
    if (!box || !S.w) return;
    var w = S.w, rows = [], tb = w.trash || {};
    var open = function (place, label, tip) { return '<button type="button" class="btn ghost small" data-st-open="' + esc(place) + '"' + (tip ? ' data-tip="' + esc(tip) + '"' : "") + ">" + esc(label) + "</button>"; };
    rows.push(wayRow(esc(tr("The Librarian's trash")), esc([w.trash_takes != null ? fmt("{0} takes", num(w.trash_takes)) : "", trashDays()].filter(Boolean).join(" · ")),
      size(tb.bytes), open("__trash", tr("Open the trash"), tr("The Librarian's trash: give takes back, or empty it for good there (it asks first)"))));
    var at = artTrash();
    if (at && at.b) rows.push(wayRow(esc(tr("The Artist's trash")), esc(fmt("{0} files", num(at.f || 0))), size(at.b), open("__trash_art", tr("Open"), tr("The Artist's trash in the Librarian"))));
    var big = (w.workspaces || []).slice(0, 5);
    if (big.length) {
      rows.push('<div class="st-way st-way-head"><b>' + esc(tr("The biggest workspaces")) + "</b>" + (w.workspaces_at ? '<span class="st-when">' + esc(fmt("measured {0}", ago(w.workspaces_at))) + "</span>" : "") + "</div>");
      big.forEach(function (x) {
        rows.push(wayRow('<span translate="no">' + esc(x[0]) + "</span>", esc(fmt("{0} takes", num(x[2])) + (x[3] === "reader" ? " · " + tr("Narrator") : "")), size(x[1]),
          open(x[0], tr("Open"), tr("Open it in the Librarian: its takes, to keep or to send to the trash"))));
      });
    } else if (!S.t || !S.t.tree) {
      rows.push('<div class="st-way st-way-head"><b>' + esc(tr("The biggest workspaces")) + '</b><span class="st-when">' + esc(tr("once the Studio's folder is measured")) + "</span></div>");
    }
    rows.push(wayRow(esc(tr("A bigger disk for the songs")), esc(tr("Engine → Folders moves the outputs to another disk, asked twice, the old copy kept until you remove it")), "",
      '<button type="button" class="btn ghost small" data-st-folders="1">' + esc(tr("Folders")) + "</button>"));
    box.innerHTML = rows.join("");
  }
  function goLibrary(place) {
    var back = $("engineBack"), tab = document.querySelector('.topbar [data-tab="collection"]');
    if (back && $("view-engine") && !$("view-engine").classList.contains("is-hidden")) back.click();
    if (tab) tab.click();
    var HC = window.HeresyCollection;
    if (HC && HC.open) setTimeout(function () { HC.open(place); }, 30);
  }
  function wire() {
    var card = $("storageCard");
    if (!card || card.dataset.wired) return;
    card.dataset.wired = "1";
    card.addEventListener("click", function (e) {
      var o = e.target.closest("[data-st-open]");
      if (o) return goLibrary(o.dataset.stOpen);
      if (e.target.closest("[data-st-folders]") && window.ruachOpenEngineAt) {
        window.ruachOpenEngineAt("places");
        setTimeout(function () { var f = $("foldersCard"); if (f && f.scrollIntoView) f.scrollIntoView({ block: "start", behavior: "smooth" }); }, 60);
      }
    });
    $("stOn").addEventListener("change", function () { store(KEY_ON, this.checked ? null : "off"); after(); });
    var field = function (input, key, lo, hi) {
      input.addEventListener("change", function () {
        var v = input.value.trim(), n = Math.round(+v);
        if (v === "") store(key, null);
        else if (isFinite(n) && n >= lo && n <= hi) store(key, String(n));
        else { toast(fmt("A whole number of GB from {0} to {1}", lo, hi), "bad"); input.value = recall(key) || ""; return; }
        after();
      });
    };
    field($("stCap"), KEY_CAP, 1, 1000000);
    field($("stFloor"), KEY_FLOOR, 1, 100000);
  }
  function after() {                               // a line changed: judged again at once, said again if it is crossed now
    var j = judge(S.w);
    paintMark(j); tell(j); paintWatch();
  }

  // ------------------------------------------------------------------ the sunburst
  function cssVar(n, d) { var v = getComputedStyle(document.documentElement).getPropertyValue(n).trim(); return v || d; }
  function rgb(c) {
    var m = /^#([0-9a-f]{3}|[0-9a-f]{6})$/i.exec(c.trim());
    if (m) { var h = m[1].length === 3 ? m[1].replace(/./g, "$&$&") : m[1]; return [parseInt(h.slice(0, 2), 16), parseInt(h.slice(2, 4), 16), parseInt(h.slice(4, 6), 16)]; }
    m = /rgba?\(\s*([\d.]+)[,\s]+([\d.]+)[,\s]+([\d.]+)/.exec(c);
    return m ? [+m[1], +m[2], +m[3]] : [128, 128, 128];
  }
  function mix(a, b, t) { var x = rgb(a), y = rgb(b); return "rgb(" + [0, 1, 2].map(function (i) { return Math.round(x[i] * t + y[i] * (1 - t)); }).join(",") + ")"; }
  function dark() { var g = rgb(cssVar("--ground", "#ffffff")); return (0.2126 * g[0] + 0.7152 * g[1] + 0.0722 * g[2]) < 128; }
  function label(n, parent) {
    if (n.root) return tr("The Studio's folder");
    if (n.cat) return tr(CATS[n.cat] || n.n);
    if (n.realm && !n.ws && !n.none && n.c) return tr(n.realm === "reader" ? "Narrator" : "Musician");
    if (n.none) return tr("Not in a workspace");
    if (n.more) return fmt("{0} more", num(n.more));
    if (n.library_trash) return tr("The Librarian's trash");
    if (n.artist_trash) return tr("The Artist's trash");
    if (n.loose) return n.files_of === "." ? tr("Files at the top of the folder") : fmt("Files in {0}", n.files_of + "/");
    return n.n;
  }
  function own(n) { return !!(n.n && !n.cat && !n.root && !(n.realm && !n.ws && !n.none && n.c) && !n.library_trash && !n.artist_trash); }   // a name of its own (a folder, a workspace): never translated
  function nodeAt(path) { var n = S.t && S.t.tree; (path || []).forEach(function (i) { n = n && n.c ? n.c[i] : null; }); return n; }
  function trail(path) { var out = [], n = S.t && S.t.tree; out.push(n); (path || []).forEach(function (i) { n = n && n.c ? n.c[i] : null; if (n) out.push(n); }); return out; }
  function catOf(path) { var n = nodeAt(path.slice(0, 1)); return n && n.cat ? n.cat : (path.length ? "rest" : ""); }
  function arc(r0, r1, a0, a1) {                    // an annular sector, angles from 12 o'clock clockwise
    var big = a1 - a0 > Math.PI ? 1 : 0, s = Math.sin, c = Math.cos;
    if (a1 - a0 >= 2 * Math.PI - 1e-6) a1 = a0 + 2 * Math.PI - 1e-4;
    var p = function (r, a) { return (r * s(a)).toFixed(2) + " " + (-r * c(a)).toFixed(2); };
    return "M" + p(r1, a0) + "A" + r1 + " " + r1 + " 0 " + big + " 1 " + p(r1, a1) + "L" + p(r0, a1) + (r0 > 0 ? "A" + r0 + " " + r0 + " 0 " + big + " 0 " + p(r0, a0) : "") + "Z";
  }
  var R0 = 62, RW = [56, 44, 34], GAP = 1.2;         // the middle's radius, the three rings' widths (the view is 400 × 400)
  function paintSun() {
    var svg = $("sunSvg");
    if (!svg) return;
    var t = S.t && S.t.tree;
    if (!t) {
      svg.innerHTML = "";
      $("sunLegend").innerHTML = "";
      $("sunCrumbs").innerHTML = "";
      $("sunRead").textContent = S.terr ? tr("The lab does not answer:") + " " + S.terr : S.t && S.t.scanning ? tr("Measuring the Studio's folder at the lowest priority: a few minutes on a big disk.") : tr("Asking the lab…");
      return;
    }
    var path = S.zoom.slice(), root = nodeAt(path);
    if (!root) { S.zoom = []; path = []; root = t; }
    svg.classList.remove("is-hovering");             // a ring drawn anew: nothing under the pointer until it moves
    if ($("sunTip")) $("sunTip").hidden = true;
    var tones = dark() ? [1, 0.8, 0.64] : [1, 0.7, 0.52];
    var pal = HUES[dark() ? "dark" : "light"], ground = cssVar("--ground", dark() ? "#1e1e1e" : "#fcfcfb"), parts = [], labels = [];
    function ring(n, p, depth, a0, a1) {
      if (depth > 3 || !n.c || !n.b) return;
      var r0 = R0 + RW.slice(0, depth - 1).reduce(function (s, x) { return s + x; }, 0), r1 = r0 + RW[depth - 1], a = a0;
      n.c.forEach(function (k, i) {
        var span = (a1 - a0) * (k.b / n.b), q = p.concat(i);
        if (span < 0.004) { a += span; return; }
        var cat = catOf(q), base = pal[cat] || pal.rest, tone = tones[depth - 1] - (i % 2 ? 0.07 : 0);
        var fill = k.more || k.loose || k.none ? mix(base, ground, 0.32) : mix(base, ground, tone);
        parts.push('<path class="sun-part' + (k.c ? " has-kids" : "") + '" data-p="' + q.join(".") + '" d="' + arc(r0 + GAP / 2, r1 - GAP / 2, a + GAP / r1 / 2, a + span - GAP / r1 / 2) +
          '" fill="' + fill + '" stroke="' + ground + '" stroke-width="' + GAP + '"></path>');
        if (depth === 1 && span > 0.3) {
          var mid = a + span / 2, rr = (r0 + r1) / 2;
          labels.push('<text class="sun-lab" x="' + (rr * Math.sin(mid)).toFixed(1) + '" y="' + (-rr * Math.cos(mid)).toFixed(1) + '" text-anchor="middle" dominant-baseline="central">' +
            '<tspan x="' + (rr * Math.sin(mid)).toFixed(1) + '" dy="-0.55em"' + (own(k) ? ' translate="no"' : "") + ">" + esc(short(label(k), span * rr)) + "</tspan>" +
            '<tspan x="' + (rr * Math.sin(mid)).toFixed(1) + '" dy="1.15em" class="sun-lab-b">' + esc(size(k.b)) + "</tspan></text>");
        }
        ring(k, q, depth + 1, a, a + span);
        a += span;
      });
    }
    ring(root, path, 1, 0, 2 * Math.PI);
    var mid = '<circle class="sun-mid" r="' + (R0 - 2) + '" fill="' + (path.length ? mix(pal[catOf(path)] || pal.rest, ground, 0.16) : "transparent") + '"></circle>' +
      '<text class="sun-mid-t" text-anchor="middle" y="-6"' + (own(root) ? ' translate="no"' : "") + ">" + esc(short(label(root), 124)) + "</text>" +
      '<text class="sun-mid-b" text-anchor="middle" y="14">' + esc(size(root.b)) + "</text>" +
      (path.length ? '<text class="sun-mid-up" text-anchor="middle" y="32">' + esc(tr("↑ back")) + "</text>" : "");
    svg.innerHTML = '<g class="sun-parts">' + parts.join("") + "</g>" + labels.join("") + '<g class="sun-center" data-sun-up="1" role="button" tabindex="0" aria-label="' +
      esc(path.length ? tr("Back one ring") : tr("The Studio's folder")) + '">' + mid + "</g>";
    svg.setAttribute("aria-label", fmt("{0}: {1}", label(root), size(root.b)));
    // the way here, and the parts of the middle as a list (each a button: the same zoom as a click on its arc)
    $("sunCrumbs").innerHTML = trail(path).map(function (n, i) {
      return '<button type="button" class="sun-crumb" data-sun-to="' + path.slice(0, i).join(".") + '"' + (own(n) ? ' translate="no"' : "") + ">" + esc(label(n)) + "</button>";
    }).join('<span class="sun-sep" aria-hidden="true">›</span>');
    var pal2 = pal;
    $("sunLegend").innerHTML = (root.c || []).map(function (k, i) {
      var q = path.concat(i), cat = catOf(q), share = root.b ? k.b / root.b * 100 : 0;
      return '<li><button type="button" class="sun-leg" data-p="' + q.join(".") + '"' + (k.c ? "" : ' data-leaf="1"') + '><span class="sun-dot" style="background:' +
        mix(pal2[cat] || pal2.rest, ground, path.length ? 0.72 : 1) + '"></span><span class="sun-leg-n"' + (own(k) ? ' translate="no"' : "") + ">" + esc(label(k)) +
        (k.outside ? ' <small class="sun-out">' + esc(tr("outside the folder")) + "</small>" : "") + '</span><span class="sun-leg-b mono">' + esc(size(k.b)) +
        '</span><span class="sun-leg-p mono">' + (share >= 10 ? Math.round(share) : share.toFixed(1)) + "%</span></button></li>";
    }).join("");
    read(null);
  }
  function short(s, px) { var max = Math.max(4, Math.floor(px / 6.2)); s = String(s); return s.length > max ? s.slice(0, max - 1) + "…" : s; }
  function read(p) {                               // the part under the pointer (or the middle's own when none): its way, path, size, files
    var box = $("sunRead");
    if (!box || !S.t || !S.t.tree) return;
    var path = p == null ? S.zoom : p, n = nodeAt(path);
    if (!n) return;
    var way = trail(path).slice(1).map(function (x) { return label(x); }).join(" › ") || label(n), whole = S.t.tree.b || 1;
    var notes = [];
    if (n.outside) notes.push(tr("outside the Studio's folder, shared with other programs"));
    if (n.elsewhere) notes.push(fmt("moved to {0}", n.elsewhere));
    if (n.takes != null) notes.push(fmt("{0} takes", num(n.takes)));
    box.innerHTML = '<b class="sun-read-n">' + esc(way) + '</b><span class="sun-read-p mono" translate="no">' + esc(n.p || "") + '</span><span class="sun-read-b">' +
      esc(size(n.b)) + " · " + esc(fmt("{0} files", num(n.f || 0))) + " · " + esc(fmt("{0} of the whole", (n.b / whole * 100 < 1 ? (n.b / whole * 100).toFixed(1) : Math.round(n.b / whole * 100)) + "%")) +
      "</span>" + (notes.length ? '<span class="sun-read-x">' + esc(notes.join(" · ")) + "</span>" : "");
  }
  function hover(p) {
    if (S.hover === p) return;
    S.hover = p;
    var svg = $("sunSvg");
    if (!svg) return;
    svg.classList.toggle("is-hovering", p != null);
    Array.prototype.forEach.call(svg.querySelectorAll(".sun-part"), function (el) {
      var q = el.dataset.p, on = p != null && (q === p || q.indexOf(p + ".") === 0);
      el.classList.toggle("is-on", on);
    });
    read(p == null ? null : p.split(".").map(Number));
    var tip = $("sunTip");
    if (tip && p == null) tip.hidden = true;
  }
  function tipAt(e, p) {
    var tip = $("sunTip"), body = $("sunBody");
    if (!tip || !body || p == null) return;
    var n = nodeAt(p.split(".").map(Number));
    if (!n) return;
    tip.innerHTML = "<b" + (own(n) ? ' translate="no"' : "") + ">" + esc(label(n)) + "</b><span>" + esc(size(n.b)) + '</span><span class="mono" translate="no">' + esc(n.p || "") + "</span>";
    tip.hidden = false;
    var r = body.getBoundingClientRect(), x = e.clientX - r.left + 14, y = e.clientY - r.top + 14;
    if (x + tip.offsetWidth > r.width) x = Math.max(4, e.clientX - r.left - tip.offsetWidth - 10);
    if (y + tip.offsetHeight > r.height) y = Math.max(4, e.clientY - r.top - tip.offsetHeight - 10);
    tip.style.left = x + "px"; tip.style.top = y + "px";
  }
  function zoom(path) {
    var n = nodeAt(path);
    if (!n || (path.length && !n.c)) return false;
    S.zoom = path.slice();
    S.hover = null;
    paintSun();
    return true;
  }
  function wireSun() {
    var svg = $("sunSvg");
    if (!svg || svg.dataset.wired) return;
    svg.dataset.wired = "1";
    svg.addEventListener("mousemove", function (e) { var el = e.target.closest(".sun-part"); hover(el ? el.dataset.p : null); if (el) tipAt(e, el.dataset.p); });
    svg.addEventListener("mouseleave", function () { hover(null); });
    svg.addEventListener("click", function (e) {
      var el = e.target.closest(".sun-part");
      if (el) return void zoom(el.dataset.p.split(".").map(Number));
      if (e.target.closest("[data-sun-up]") && S.zoom.length) zoom(S.zoom.slice(0, -1));
    });
    svg.addEventListener("keydown", function (e) { if ((e.key === "Enter" || e.key === " ") && e.target.closest("[data-sun-up]") && S.zoom.length) { e.preventDefault(); zoom(S.zoom.slice(0, -1)); } });
    $("sunCrumbs").addEventListener("click", function (e) { var b = e.target.closest("[data-sun-to]"); if (b) zoom(b.dataset.sunTo ? b.dataset.sunTo.split(".").map(Number) : []); });
    var leg = $("sunLegend");
    leg.addEventListener("click", function (e) { var b = e.target.closest(".sun-leg"); if (b && !b.dataset.leaf) zoom(b.dataset.p.split(".").map(Number)); });
    leg.addEventListener("mouseover", function (e) { var b = e.target.closest(".sun-leg"); hover(b ? b.dataset.p : null); });
    leg.addEventListener("focusin", function (e) { var b = e.target.closest(".sun-leg"); hover(b ? b.dataset.p : null); });
    leg.addEventListener("mouseleave", function () { hover(null); });
    $("sunScan").addEventListener("click", function () { tree(true); });
    if (window.MutationObserver) new MutationObserver(function () { if (S.t) paintSun(); }).observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });   // a theme: the hues of a light or a dark page
    window.addEventListener("ruach-lang", function () { paintSun(); paintWatch(); });
  }
  function paintWhen() {
    var el = $("sunWhen");
    if (!el) return;
    var t = S.t;
    el.textContent = !t ? "" : t.scanning ? tr("measuring…") : t.at ? fmt("measured {0}, in {1} s", ago(t.at), Math.round(t.took || 0)) + (t.partial ? " · " + tr("partial: the measure ran out of time") : "") : "";
    $("sunScan").disabled = !!(t && t.scanning);
    $("sunNote").textContent = t && t.error ? t.error : "";
  }
  function tree(again) {
    return lab("/storage" + (again ? "?scan=1" : "")).then(function (d) {
      var had = S.t && S.t.at;
      S.t = d; S.terr = "";
      if (again && d.said) toast(tr(d.said === "already counting" ? "The Studio's folder is being measured already" : "The Studio's folder was measured a moment ago"));
      if (!had || had !== d.at) paintSun();
      paintWhen(); paintWays();
      clearTimeout(S.tTimer);
      if (d.scanning && visible()) S.tTimer = setTimeout(tree, 5000);   // asked again until the measure is in, while the tab is open
      if (!d.scanning && had && had !== d.at) watch();                    // a new measure: the biggest workspaces with it
      return d;
    }, function (e) { S.terr = e.message; paintSun(); return null; });
  }
  function visible() { var v = $("view-engine"); return !!v && !v.classList.contains("is-hidden") && v.dataset.etab === "disk"; }
  function onView() {
    if (!visible()) return;
    wire(); wireSun();
    S.seen = true;
    tree(false);                                     // the cached tree, a light answer; a measure under way is asked after again while the tab stays open
    watch();
  }

  function init() {
    if (!$("storageCard")) return;
    var v = $("view-engine");
    if (v && window.MutationObserver) new MutationObserver(onView).observe(v, { attributes: true, attributeFilter: ["class", "data-etab"] });
    var m = $("storeMark");
    if (m) m.addEventListener("click", openDisk);
    setTimeout(function loop() { watch(); S.timer = setTimeout(loop, EVERY_MS); }, FIRST_MS);
    window.addEventListener("ruach-wake", function () { if (S.w) watch(); });
    window.addEventListener("storage", function (e) { if (e.key && e.key.indexOf("yue2.diskWatch") === 0) after(); });
    onView();
  }
  window.HeresyStorage = { watch: watch, tree: tree, size: size /* HERESY 3341: the Librarian's sizes by the same rule */, zoom: function (p) { return zoom(p || []); }, judge: function () { return judge(S.w); },
                           state: function () { return { w: S.w, t: S.t, zoom: S.zoom.slice(), lines: lines(), said: recall(SAID) }; } };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})();
