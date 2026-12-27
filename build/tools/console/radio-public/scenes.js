// HERESY 3519 · a picture for a song that has no cover: drawn from its name, the same one each time, in the page and in the owner's room.
// Nothing is fetched, no word of anybody's goes into it: only numbers and the colours below. RadioScenes.svg("any words", class, kind) → an <svg> as text
(function () {
  "use strict";
  var n = 0;
  function hash(s) {
    var h = 2166136261;
    s = String(s || "");
    for (var i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); }
    h ^= h >>> 15; h = Math.imul(h, 2246822519); h ^= h >>> 13;
    return h >>> 0;
  }
  function rnd(seed) { var a = seed; return function () { a = (a + 0x6D2B79F5) | 0; var t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
  function sky(id, a, b, c) { return '<linearGradient id="' + id + '" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="' + a + '"/><stop offset=".55" stop-color="' + b + '"/><stop offset="1" stop-color="' + c + '"/></linearGradient>'; }
  function f(v) { return v.toFixed(1); }
  var SKY = [["#3b2a4a", "#c8743c", "#f3c566"], ["#1c2a4a", "#7a4a78", "#f0a08a"], ["#17324a", "#3f8396", "#f2d7a0"], ["#2a1a3a", "#a3405a", "#f5a15c"], ["#0f2238", "#2f5f86", "#9cc7d8"]];

  function sea(r, id) {
    var s = SKY[Math.floor(r() * SKY.length)], x = 120 + r() * 90, d = "", i, m = "M0 104";
    for (i = 0; i <= 8; i++) m += "L" + i * 40 + " " + f(74 + r() * 26);
    for (i = 0; i < 7; i++) { var w = 16 + r() * 44, y = 113 + i * 9; d += "M" + f(x - w / 2 + r() * 10) + " " + y + "h" + f(w); }
    var b = 72 + r() * 34;
    return sky(id, s[0], s[1], s[2]) + '<rect width="320" height="180" fill="url(#' + id + ')"/><circle cx="' + f(x) + '" cy="' + f(88 + r() * 12) + '" r="' + f(20 + r() * 10) + '" fill="#fff0c2"/><path d="' + m + 'V106H0z" fill="#4d2f42"/>' +
      '<path d="M0 105h320v75H0z" fill="#25445a"/><path d="' + d + '" stroke="' + s[2] + '" stroke-width="2.6" stroke-linecap="round" opacity=".85"/>' +
      '<path d="M' + f(b) + ' 152h44l-8 10H' + f(b + 9) + 'zM' + f(b + 21) + " 149V" + f(112 + r() * 6) + 'l21 35z" fill="#f4e6cf"/>';
  }
  function city(r, id) {
    var s = [["#17131f", "#6d1f38", "#d1484f"], ["#0d1424", "#23406a", "#6f8fc0"], ["#141021", "#4a2a6a", "#c86a9a"], ["#101a1a", "#1f5a56", "#7fc3a4"]][Math.floor(r() * 4)], d = "M0 122", w = "", x = 0;
    while (x < 320) { var bw = 18 + r() * 18, h = 44 + r() * 56; d += "V" + f(h) + "h" + f(bw); for (var k = 0; k < 3; k++) if (r() > .45) w += "M" + f(x + 4 + r() * (bw - 11)) + " " + f(h + 9 + k * 13) + "h5"; x += bw; }
    return sky(id, s[0], s[1], s[2]) + '<rect width="320" height="180" fill="url(#' + id + ')"/><circle cx="' + f(190 + r() * 50) + '" cy="' + f(26 + r() * 10) + '" r="12" fill="#ffd9c4"/><path d="' + d + 'V122z" fill="#0f0c14"/><path d="' + w + '" stroke="#ffd27a" stroke-width="4"/>' +
      '<path d="M0 120h320v60H0z" fill="#17111a"/><path d="M160 120 92 180M160 120l68 60M160 124v9M160 143v13M160 166v14" stroke="' + s[2] + '" stroke-width="3" stroke-linecap="round"/>';
  }
  function staff(r, id) {
    var s = [["#12233a", "#24486a", "#3f7396"], ["#1d1830", "#3c3468", "#7a6aa8"], ["#122a28", "#22554c", "#4f9484"]][Math.floor(r() * 3)], d = "", o = "", y0 = 74 + r() * 14, k = 34 + r() * 20;
    var at = function (x) { var u = (x - 24) / 272; return y0 - k * Math.sin(u * Math.PI) * .75; };
    for (var l = 0; l < 5; l++) { d += "M24 " + f(at(24) + l * 11); for (var x = 40; x <= 296; x += 16) d += "L" + x + " " + f(at(x) + l * 11); }
    for (var i = 0; i < 6; i++) { var nx = 46 + i * 40 + r() * 14, ny = at(nx) + 5.5 * Math.floor(r() * 9); o += '<ellipse cx="' + f(nx) + '" cy="' + f(ny) + '" rx="7.5" ry="5.4" transform="rotate(-18 ' + f(nx) + " " + f(ny) + ')" fill="#fff"/><path d="M' + f(nx + 7) + " " + f(ny - 1) + 'v-32" stroke="#fff" stroke-width="2.6"/>'; }
    return sky(id, s[0], s[1], s[2]) + '<rect width="320" height="180" fill="url(#' + id + ')"/><path d="M224 13a17 17 0 1 0 16 25 15.5 15.5 0 0 1-16-25z" fill="#eef4f8"/><path d="M0 154c60-22 110-18 160-6s110 8 160-8v40H0z" fill="#0b1522"/><path d="' + d + '" fill="none" stroke="#dcebf5" stroke-width="1.3" opacity=".7"/>' + o;
  }
  function hills(r, id) {
    var s = [["#8fb7b0", "#c9d6a8", "#eedfa6"], ["#5e7fa8", "#a9b9c4", "#f0d5b0"], ["#3d4a62", "#8a6f86", "#e6a98a"]][Math.floor(r() * 3)], g = [["#7a9160", "#566f48", "#3a4f36"], ["#6d7f8c", "#4e6070", "#334352"], ["#8a6a5a", "#654a48", "#443238"]][Math.floor(r() * 3)], out = "";
    for (var i = 0; i < 3; i++) { var y = 92 + i * 24, a = 16 + r() * 16, p = r() * 6; var d = "M0 180V" + f(y); for (var x = 0; x <= 320; x += 8) d += "L" + x + " " + f(y - a * Math.sin(x / 58 + p) - a * .4 * Math.sin(x / 23 + p)); out += '<path d="' + d + 'V180z" fill="' + g[i] + '"/>'; }
    return sky(id, s[0], s[1], s[2]) + '<rect width="320" height="180" fill="url(#' + id + ')"/><circle cx="' + f(90 + r() * 140) + '" cy="' + f(40 + r() * 16) + '" r="' + f(15 + r() * 8) + '" fill="#fff6d8"/>' + out;
  }
  function flame(r, id) {
    var s = [["#241712", "#4a2c20", "#8a5230"], ["#161a26", "#2f3550", "#5a5478"], ["#1c2018", "#3c4630", "#6f7a48"]][Math.floor(r() * 3)], t = r() * 14 - 7;
    return sky(id, s[0], s[1], s[2]) + '<rect width="320" height="180" fill="url(#' + id + ')"/><circle cx="160" cy="98" r="74" fill="#ffcf80" opacity=".1"/><circle cx="160" cy="98" r="50" fill="#ffcf80" opacity=".13"/>' +
      '<path d="M' + f(160 + t) + ' 34c36 36 42 66 42 82a42 42 0 0 1-84 0c0-16 6-46 42-82z" fill="#e3a05a"/><path d="M' + f(160 + t / 2) + ' 78c17 19 19 32 19 40a19 19 0 0 1-38 0c0-8 2-21 19-40z" fill="#ffe7ad"/><path d="M116 166h88" stroke="#f0d6a6" stroke-width="4" stroke-linecap="round" opacity=".7"/>';
  }
  function arch(r, id) {
    var s = [["#1e2a40", "#2c3a52", "#48597a"], ["#33221c", "#57382c", "#8a5c40"], ["#1c2c2a", "#2c4642", "#4c756a"]][Math.floor(r() * 3)], o = "";
    for (var i = -1; i <= 1; i++) { var x = 160 + i * 104, w = i ? 34 : 50; o += '<path d="M' + (x - w) + " 180V" + (i ? 92 : 74) + "a" + w + " " + w + " 0 0 1 " + 2 * w + ' 0V180z" fill="#e8d3a4" opacity="' + (i ? ".75" : "1") + '"/><path d="M' + (x - w + 13) + " 180V" + (i ? 94 : 77) + "a" + (w - 13) + " " + (w - 13) + " 0 0 1 " + (2 * w - 26) + ' 0V180z" fill="' + (i ? "#3a2c38" : "#8b5b3f") + '"/>'; }
    return sky(id, s[0], s[1], s[2]) + '<rect width="320" height="180" fill="url(#' + id + ')"/>' + o + '<path d="M160 180v-96" stroke="#ffe3a8" stroke-width="2.4" opacity=".8"/><path d="M0 178h320" stroke="#e8d3a4" stroke-width="4"/>';
  }
  function dunes(r, id) {
    var s = [["#27305a", "#b06a78", "#f4c08a"], ["#143a4a", "#6fa6a4", "#f0dcae"], ["#1a1630", "#5a3a72", "#e08a7a"]][Math.floor(r() * 3)], st = "", p = r() * 40;
    for (var i = 0; i < 16; i++) st += '<circle cx="' + f(r() * 320) + '" cy="' + f(r() * 62) + '" r="' + f(.7 + r()) + '" fill="#fff" opacity="' + f(.4 + r() * .6) + '"/>';
    return sky(id, s[0], s[1], s[2]) + '<rect width="320" height="180" fill="url(#' + id + ')"/>' + st + '<path d="M0 126C' + f(60 + p) + " 88 " + f(110 + p) + " 90 " + f(170 + p) + ' 122S280 130 320 104V180H0z" fill="#c98a58"/><path d="M0 126C' + f(60 + p) + " 88 " + f(110 + p) + " 90 " + f(170 + p) + ' 122S120 132 60 180H0z" fill="#8a5644"/><path d="M0 158c90-34 180-6 320-30v52H0z" fill="#5c3a3c"/>' +
      '<path d="M' + f(214 + p / 2) + ' 116l5-11 5 11M' + f(219 + p / 2) + ' 105v-5" stroke="#2a1a20" stroke-width="2.4" fill="none"/>';
  }
  function disc(r, id) {
    var s = [["#231a1a", "#3f2226", "#6e2f34"], ["#161f2a", "#23384c", "#3d5f7c"], ["#1d211a", "#36402c", "#5d6c42"], ["#241d2c", "#40304e", "#6c4f80"]][Math.floor(r() * 4)], c = ["#dcb552", "#f58080", "#82b9e6", "#7cc98a", "#bd9df0"][Math.floor(r() * 5)], o = "", x = 126 + r() * 40;
    for (var i = 0; i < 6; i++) o += '<circle cx="' + f(x) + '" cy="98" r="' + (66 - i * 7) + '" fill="none" stroke="#fff" stroke-width=".9" opacity="' + (i % 2 ? ".1" : ".2") + '"/>';
    return sky(id, s[0], s[1], s[2]) + '<rect width="320" height="180" fill="url(#' + id + ')"/><circle cx="' + f(x) + '" cy="98" r="72" fill="#0e0c0e"/>' + o + '<circle cx="' + f(x) + '" cy="98" r="24" fill="' + c + '"/><circle cx="' + f(x) + '" cy="98" r="4" fill="#0e0c0e"/>' +
      '<path d="M' + f(x + 104) + " 30l-6 58-30 34" + '" fill="none" stroke="#e8e2d6" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/><circle cx="' + f(x + 104) + '" cy="30" r="9" fill="#e8e2d6"/>';
  }
  var KINDS = [sea, city, staff, hills, flame, arch, dunes, disc];
  window.RadioScenes = { svg: function (words, cls, kind) {
    var h = hash(words), r = rnd(h), id = "rs" + (++n);
    return '<svg class="' + (cls || "") + '" viewBox="0 0 320 180" preserveAspectRatio="xMidYMid slice" aria-hidden="true">' + KINDS[kind === undefined ? h % KINDS.length : kind](r, id) + "</svg>";
  } };
})();
