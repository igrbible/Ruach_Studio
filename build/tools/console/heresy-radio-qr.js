// HERESY 3565 · a QR code of an address, made here: the owner points his phone at the room and the listeners' page opens on it. Nothing is asked of anybody.
// ISO/IEC 18004: bytes, correction M (15 % may be lost), versions 1 to 10 (213 bytes at most). RadioQR.svg("http://…") → an <svg> as text, "" when it does not fit
(function () {
  "use strict";
  //            the codewords of a block for correction, then [blocks, data codewords in each] of one or two groups
  var M = [null, [10, [1, 16]], [16, [1, 28]], [26, [1, 44]], [18, [2, 32]], [24, [2, 43]], [16, [4, 27]], [18, [4, 31]], [22, [2, 38], [2, 39]], [22, [3, 36], [2, 37]], [26, [4, 43], [1, 44]]];
  var ALIGN = [null, [], [6, 18], [6, 22], [6, 26], [6, 30], [6, 34], [6, 22, 38], [6, 24, 42], [6, 26, 46], [6, 28, 50]], EXP = [], LOG = [], i, x = 1;
  for (i = 0; i < 255; i++) { EXP[i] = x; LOG[x] = i; x <<= 1; if (x > 255) x ^= 285; }
  function mul(a, b) { return a && b ? EXP[(LOG[a] + LOG[b]) % 255] : 0; }
  function correction(data, n) {                        // the remainder by the generator polynomial of n codewords
    var g = [1], r = [], i, j, k;
    for (i = 0; i < n; i++) { g.push(0); for (j = g.length - 1; j > 0; j--) g[j] ^= mul(g[j - 1], EXP[i]); }
    for (i = 0; i < n; i++) r.push(0);
    data.forEach(function (d) { k = d ^ r.shift(); r.push(0); for (j = 0; j < n; j++) r[j] ^= mul(g[j + 1], k); });
    return r;
  }
  function bch(v, bits, poly) { var d = v << bits, n = poly.toString(2).length; while (d.toString(2).length >= n && d) d ^= poly << (d.toString(2).length - n); return v << bits | d; }

  function matrix(text) {
    var b = Array.from(new TextEncoder().encode(text)), v = 1, cap, bits = "", put = function (x, n) { bits += ("0".repeat(n) + x.toString(2)).slice(-n); };
    for (; v <= 10; v++) { cap = M[v].slice(1).reduce(function (a, g) { return a + g[0] * g[1]; }, 0); if (b.length * 8 + 4 + (v > 9 ? 16 : 8) <= cap * 8) break; }
    if (v > 10) return null;
    put(4, 4); put(b.length, v > 9 ? 16 : 8);
    b.forEach(function (c) { put(c, 8); });
    bits += "0".repeat(Math.min(4, cap * 8 - bits.length));
    bits += "0".repeat((8 - bits.length % 8) % 8);
    var data = bits.match(/.{8}/g).map(function (s) { return parseInt(s, 2); }), blocks = [], at = 0, out = [], pad = 0, n = 17 + 4 * v, m = [], fixed = [], r, c, k;
    while (data.length < cap) data.push(pad++ % 2 ? 17 : 236);
    M[v].slice(1).forEach(function (g) { for (var q = 0; q < g[0]; q++) { var d = data.slice(at, at + g[1]); at += g[1]; blocks.push([d, correction(d, M[v][0])]); } });
    [0, 1].forEach(function (w) { for (var q = 0; q < 50; q++) blocks.forEach(function (z) { if (q < z[w].length) out.push(z[w][q]); }); });
    for (r = 0; r < n; r++) { m.push(new Array(n).fill(0)); fixed.push(new Array(n).fill(0)); }
    function set(r, c, d) { if (r >= 0 && c >= 0 && r < n && c < n) { m[r][c] = d ? 1 : 0; fixed[r][c] = 1; } }
    [[0, 0], [0, n - 7], [n - 7, 0]].forEach(function (f) {
      for (var a = -1; a < 8; a++) for (var e = -1; e < 8; e++) { var q = Math.max(Math.abs(a - 3), Math.abs(e - 3)); set(f[0] + a, f[1] + e, q !== 2 && q < 4); }
    });
    ALIGN[v].forEach(function (a) { ALIGN[v].forEach(function (e) {
      if (fixed[a][e]) return;
      for (var p = -2; p < 3; p++) for (var q = -2; q < 3; q++) set(a + p, e + q, Math.max(Math.abs(p), Math.abs(q)) !== 1);
    }); });
    for (k = 8; k < n - 8; k++) { if (!fixed[6][k]) set(6, k, k % 2 === 0); if (!fixed[k][6]) set(k, 6, k % 2 === 0); }
    function format(mask) {                              // correction M is 00
      var f = bch(mask, 10, 1335) ^ 21522, q, d;
      for (q = 0; q < 15; q++) {
        d = f >> q & 1;
        if (q < 6) set(q, 8, d); else if (q < 8) set(q + 1, 8, d); else set(n - 15 + q, 8, d);
        if (q < 8) set(8, n - 1 - q, d); else if (q < 9) set(8, 7, d); else set(8, 14 - q, d);
      }
      set(n - 8, 8, 1);
    }
    format(0);
    if (v > 6) { var w = bch(v, 12, 7973); for (k = 0; k < 18; k++) { set(Math.floor(k / 3), n - 11 + k % 3, w >> k & 1); set(n - 11 + k % 3, Math.floor(k / 3), w >> k & 1); } }
    var stream = out.map(function (d) { return ("0000000" + d.toString(2)).slice(-8); }).join(""), up = true, bit = 0;
    for (c = n - 1; c > 0; c -= 2) {
      if (c === 6) c--;
      for (k = 0; k < n; k++) for (var h = 0; h < 2; h++) { r = up ? n - 1 - k : k; if (!fixed[r][c - h]) m[r][c - h] = +(stream[bit++] || 0); }
      up = !up;
    }
    var MASK = [function (r, c) { return (r + c) % 2; }, function (r) { return r % 2; }, function (r, c) { return c % 3; }, function (r, c) { return (r + c) % 3; }, function (r, c) { return (Math.floor(r / 2) + Math.floor(c / 3)) % 2; },
      function (r, c) { return r * c % 2 + r * c % 3; }, function (r, c) { return (r * c % 2 + r * c % 3) % 2; }, function (r, c) { return ((r + c) % 2 + r * c % 3) % 2; }];
    function flip(q) { for (var r = 0; r < n; r++) for (var c = 0; c < n; c++) if (!fixed[r][c] && !MASK[q](r, c)) m[r][c] ^= 1; }
    function worth() {                                   // the penalties of the standard: the fewer the easier for a camera
      var p = 0, dark = 0, r, c, rows = m.map(function (x) { return x.join(""); }), cols = rows.map(function (_, c) { return m.map(function (x) { return x[c]; }).join(""); });
      rows.concat(cols).forEach(function (s) {
        (s.match(/0{5,}|1{5,}/g) || []).forEach(function (q) { p += q.length - 2; });
        for (var q = 0; q < n - 10; q++) { var z = s.substr(q, 11); if (z === "10111010000" || z === "00001011101") p += 40; }
      });
      for (r = 0; r < n; r++) for (c = 0; c < n; c++) { dark += m[r][c]; if (r && c && m[r][c] === m[r - 1][c] && m[r][c] === m[r][c - 1] && m[r][c] === m[r - 1][c - 1]) p += 3; }
      return p + 10 * Math.floor(Math.abs(dark / n / n * 20 - 10));
    }
    var best = 0, low = 1e9;
    for (k = 0; k < 8; k++) { flip(k); format(k); var p = worth(); if (p < low) { low = p; best = k; } flip(k); }
    flip(best); format(best);
    return m;
  }
  window.RadioQR = { matrix: matrix, svg: function (text) {
    var m = matrix(text), d = "";
    if (!m) return "";
    m.forEach(function (row, r) { row.join("").replace(/1+/g, function (s, c) { d += "M" + (c + 4) + " " + (r + 4) + "h" + s.length + "v1h-" + s.length + "z"; }); });
    return '<svg viewBox="0 0 ' + (m.length + 8) + " " + (m.length + 8) + '" shape-rendering="crispEdges" aria-hidden="true"><rect width="100%" height="100%" fill="#fff"/><path d="' + d + '" fill="#000"/></svg>';
  } };
})();
