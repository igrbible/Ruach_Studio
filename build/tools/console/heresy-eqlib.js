// HERESY 3289 (Viktor 06.12.2026: «Херово, что нужна перезагрузка страницы для сброса EQ. Напоминаю, мы договорились месяц назад не использовать Web Audio
// в плеерах, кроме как в DAW миксере… Я абсолютно против Web Audio»; and that evening: one equalizer for the players, the Musician's auto-EQ after the
// decode and the Refiner's EQ node): the Studio's one equalizer library, the same in the page (build/tools/console/heresy-eqlib.js) and the lab
// (lab/eqlib.py), both written by heresy/MISC/claude-arc/day-2026-12-06/eq-3289/gen_eqlib.py from one table and held to each other by lab/test_eqlib.py.
// 
// The bands: the 30 ISO third-octave centres of a Klark Teknik DN360 or a Behringer EQ2231 (25 Hz to 20 kHz), each a peaking band a third of an octave
// wide, ±12 dB. No shelf at either end, as on those: a shelf at 20 kHz acts almost wholly above hearing and one at 25 Hz keeps lifting what no speaker
// plays, while the bells hold the curve to the band they name. Each band is the RBJ cookbook's peaking filter by its bandwidth form, alpha = sin w0 ·
// sinh(ln 2 / 2 · BW · w0 / sin w0) with BW = 1/3 octave: a constant Q of 4.318 at the bottom, pre-warped toward Nyquist so the top bands keep their
// width (a fixed Q of 4.32 would make 12.5–20 kHz far narrower and comb). Coefficients in doubles at the take's own rate; a band never at or past
// Nyquist (0.999 of it at most); a band at 0 dB is left out (it passes every sample unchanged). Each band a transposed direct form II, one after
// another, in doubles (scipy's sosfilt is the same form): the preamp, then the bands, then whatever the player adds after (the lift's gain and its cut).
// 
// The presets: 33, each a target curve said in its «why», fitted to the 30 bands by least squares at 48 kHz (fit.py in the kitchen) and rounded to
// 0.5 dB; their sources said with them. No vendor's curve, no headphone correction (AutoEq's results are fitted to measurements that carry no terms
// a public program could ship them under). The curve drawn and the preamp's Auto: the bands' own analytic response, |H(e^jw)| of each summed in dB,
// read from 1 Hz to just under Nyquist (so nothing that rises at an end is missed).
(function () {
  "use strict";
  var F = [25, 31.5, 40, 50, 63, 80, 100, 125, 160, 200, 250, 315, 400, 500, 630, 800, 1000, 1250, 1600, 2000, 2500, 3150, 4000, 5000, 6300, 8000, 10000, 12500, 16000, 20000];
  var BW = 1 / 3, G_MAX = 12, PRE_LO = -24, PRE_HI = 6, RATE = 48000;
  // one band: [b0, b1, b2, a1, a2] with a0 = 1, or null (0 dB, no number, a band that cannot be made at this rate). Self-contained: the page's worker
  // is given its source (heresy-rsaudio.js). lab/eqlib.py: coefs
  function coefs(f, g, rate) {
    if (!g || !isFinite(g) || !(rate > 0) || !(f > 0)) return null;
    f = Math.min(f, 0.999 * rate / 2);
    var w0 = 2 * Math.PI * f / rate, sn = Math.sin(w0), cs = Math.cos(w0);
    var al = sn * Math.sinh(Math.LN2 / 2 * (1 / 3) * w0 / sn), A = Math.pow(10, g / 40), a0 = 1 + al / A;
    var c = [(1 + al * A) / a0, -2 * cs / a0, (1 - al * A) / a0, -2 * cs / a0, (1 - al / A) / a0];
    for (var k = 0; k < 5; k++) if (!isFinite(c[k])) return null;
    return c;
  }
  // m samples of blk run through the bands secs in place, each a transposed direct form II whose memory zs (two a band) runs on from the block
  // before: a sound taken a block at a time comes out as from one pass. Self-contained, for the worker too. lab/eqlib.py: Shaper (scipy's sosfilt)
  function cascade(blk, m, secs, zs) {
    for (var s = 0; s < secs.length; s++) {
      var c = secs[s], b0 = c[0], b1 = c[1], b2 = c[2], a1 = c[3], a2 = c[4], z1 = zs[2 * s], z2 = zs[2 * s + 1], x, y;
      for (var k = 0; k < m; k++) { x = blk[k]; y = b0 * x + z1; z1 = b1 * x - a1 * y + z2; z2 = b2 * x - a2 * y; blk[k] = y; }
      zs[2 * s] = z1; zs[2 * s + 1] = z2;
    }
  }
  function sections(gains, rate) { var out = []; for (var i = 0; i < F.length; i++) { var c = coefs(F[i], gains[i], rate); if (c) out.push(c); } return out; }
  // the bands' summed response in dB at each frequency of hz (no preamp), analytic: |H(e^jw)| of each band
  function respDb(gains, hz, rate) {
    rate = rate || RATE;
    var secs = sections(gains, rate), out = new Float64Array(hz.length);
    for (var k = 0; k < hz.length; k++) {
      var w = 2 * Math.PI * hz[k] / rate, c1 = Math.cos(w), s1 = Math.sin(w), c2 = Math.cos(2 * w), s2 = Math.sin(2 * w), db = 0;
      for (var s = 0; s < secs.length; s++) {
        var q = secs[s], nr = q[0] + q[1] * c1 + q[2] * c2, ni = -(q[1] * s1 + q[2] * s2), dr = 1 + q[3] * c1 + q[4] * c2, di = -(q[3] * s1 + q[4] * s2);
        db += 10 * Math.log10((nr * nr + ni * ni) / (dr * dr + di * di));
      }
      out[k] = db;
    }
    return out;
  }
  function span(rate) {                               // 1 Hz to just under Nyquist, and the bands' centres
    var a = [], top = 0.999 * (rate || RATE) / 2, i;
    for (i = 0; i < 1200; i++) a.push(Math.pow(top, i / 1199));
    F.forEach(function (f) { if (f < top) a.push(f); });
    return a.sort(function (x, y) { return x - y; });
  }
  var SPAN = span(RATE);
  function peak(gains, rate) { var r = respDb(gains, rate && rate !== RATE ? span(rate) : SPAN, rate), m = 0; for (var k = 0; k < r.length; k++) if (r[k] > m) m = r[k]; return m; }
  function autoPre(gains) { return -Math.ceil(peak(gains) * 10 - 1e-6) / 10; }   // the curve's highest point taken away, to a tenth of a dB (0 when nothing rises)
  // the curve as a stream asks it: the preamp then the 30 gains (eq=PRE,G1,…,G30); parse gives back { pre, g } or null (none, or flat with no preamp)
  function param(pre, gains) { return [pre || 0].concat(gains).map(function (x) { return String(+x || 0); }).join(","); }
  function parse(text) {
    var v = String(text || "").split(",").map(Number);
    if (!text || v.length !== F.length + 1 || !v.every(isFinite)) return null;
    var g = v.slice(1);
    return v[0] || g.some(Boolean) ? { pre: v[0], g: g } : null;
  }
  var BY_HAND = "Ruach Studio: a common rule of thumb, set by hand and fitted to the 30 bands; not a measurement";
  // id, its name, its group, why it is so, whence it comes, the 30 gains in dB (25 Hz … 20 kHz)
  // (names and groups chosen so no catalog key of another meaning is reused: «Dark» is a theme, «Tone» a test tone, «Loudness» the volume)
  var LIST = [
    ["flat", "Flat curve", "Basics", "Every band at 0 dB: the take as it is", BY_HAND, [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]],
    ["bass_boost", "Bass boost", "Basics", "About 6 dB more at 30–60 Hz, back to nothing by 300 Hz", BY_HAND, [3, 4.5, 4, 4, 3.5, 3, 2.5, 1.5, 1, 0.5, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]],
    ["bass_cut", "Bass cut", "Basics", "About 6 dB less at 30–60 Hz, back to nothing by 300 Hz: for a boomy room or headphones", BY_HAND, [-3, -4.5, -4, -4, -3.5, -3, -2.5, -1.5, -1, -0.5, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]],
    ["sub_boost", "Sub boost", "Basics", "Only the deep end under 50 Hz lifted, the bass above it left alone", BY_HAND, [2.5, 3.5, 3, 1.5, 0.5, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]],
    ["sub_cut", "Sub cut 30 Hz", "Basics", "About 6 dB less at 25–32 Hz, where the rumble is: small speakers cannot play it and it eats headroom", BY_HAND, [-6, -4, -0.5, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]],
    ["loudness", "Loudness contour", "Basics", "For quiet listening: the ear loses the lows and the highs first at a low volume, so they are lifted", "ISO 226:2003, the equal-loudness contours: listening at 40 phon against 80 phon, at half strength, fitted to the 30 bands", [5.5, 7, 6, 5.5, 5, 4.5, 4, 3.5, 3, 2.5, 2, 1.5, 1, 0.5, 0.5, 0, 0, -0.5, -0.5, -0.5, -0.5, -0.5, -0.5, -0.5, -0.5, 0, 0.5, 2.5, 2.5, 1.5]],
    ["late_night", "Late night", "Basics", "Less bass through the walls and less sibilance, so the voice stays clear at a low volume", BY_HAND, [-2.5, -4, -3.5, -3, -3, -2.5, -2, -1.5, -0.5, -0.5, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, -0.5, -1.5, -2.5, -2, -1, 0, 0, 0]],
    ["warm", "Warmer", "Tone colour", "The low mids a little fuller and the top softened", BY_HAND, [0, 0, 0, 0, 0, 0.5, 1, 1.5, 1.5, 2, 1.5, 1.5, 1, 0.5, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, -0.5, -0.5, -1, -1, -1.5, -1]],
    ["bright", "Brighter", "Tone colour", "About 3 dB more from 6 kHz up, for a dull take or dull headphones", BY_HAND, [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0.5, 0.5, 1, 1.5, 2, 2, 2, 2.5, 2]],
    ["air", "Air", "Tone colour", "Only the very top lifted, above 10 kHz: openness without harshness", BY_HAND, [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0.5, 0.5, 1.5, 2.5, 2]],
    ["dark", "Darker", "Tone colour", "The top turned down from about 6 kHz: a softer, darker sound", BY_HAND, [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, -0.5, -1, -1.5, -2, -2, -2.5, -3, -2]],
    ["v_shape", "V-shape", "Tone colour", "Bass and treble up, the mids down: the loud sound of consumer gear", BY_HAND, [2.5, 4, 3.5, 3, 3, 2.5, 1.5, 1, 0.5, 0, 0, -0.5, -0.5, -1, -1, -1.5, -1.5, -1.5, -1, -1, -0.5, 0, 0.5, 1, 1.5, 2, 2, 2.5, 3, 2]],
    ["smile", "Smile", "Tone colour", "A gentle V: a little more bass and top, the mids barely touched", BY_HAND, [1.5, 2.5, 2, 2, 2, 1.5, 1, 0.5, 0.5, 0, 0, 0, -0.5, -0.5, -0.5, -0.5, -0.5, -0.5, -0.5, -0.5, 0, 0, 0, 0.5, 1, 1, 1.5, 1.5, 2, 1.5]],
    ["mid_forward", "Mid-forward", "Tone colour", "The mids forward and the ends back: how a mix sounds on a speaker full of mids", BY_HAND, [-1, -1.5, -1.5, -1.5, -1.5, -1, -1, -0.5, -0.5, 0, 0, 0, 0, 0, 0.5, 1, 1, 1.5, 2, 1.5, 1.5, 1, 0.5, 0, -0.5, -0.5, -1, -1, -1.5, -1]],
    ["de_harsh", "De-harsh 6–16 kHz", "Repair", "About 3 to 4 dB less across 6–16 kHz, where a render's harsh, fizzy texture lives; the very top kept", BY_HAND, [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0.5, -0.5, -2, -3, -2.5, -2.5, -2, -1]],
    ["tame_sand", "Tame sand", "Repair", "A gentle cut across 6–16 kHz for the sandy grain over voices and cymbals, lighter than De-harsh", BY_HAND, [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, -1, -2, -2, -1.5, -1.5, -0.5]],
    ["sibilance", "Sibilance down", "Repair", "A dip around 6.5 kHz for sharp s and sh sounds", BY_HAND, [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, -0.5, -2, -3.5, -2.5, -0.5, 0, 0, 0]],
    ["less_shout", "Less shout", "Repair", "A dip around 3 kHz, where a pushed voice or guitar starts to shout", BY_HAND, [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, -0.5, -2, -2.5, -1.5, 0, 0, 0, 0, 0, 0, 0]],
    ["mud_cut", "Mud cut", "Repair", "A dip around 300 Hz, where a mix turns muddy", BY_HAND, [0, 0, 0, 0, 0, 0, 0, 0, 0, -0.5, -2, -2.5, -1.5, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]],
    ["boxy_cut", "Boxiness cut", "Repair", "A dip around 600 Hz, where a sound turns boxy, as if in a cardboard room", BY_HAND, [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, -0.5, -2, -2.5, -1.5, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]],
    ["nasal_cut", "Nasal cut", "Repair", "A dip around 1 kHz, where a voice turns nasal", BY_HAND, [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, -1, -3, -1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]],
    ["vocal_presence", "Vocal presence", "Voice and speech", "The voice forward: a lift around 2.5–4 kHz and a little less mud", BY_HAND, [0, 0, 0, 0, 0, 0, 0, 0, 0, -1, -1.5, -1, 0, 0, 0, 0, 0, 0, 0.5, 1.5, 2, 2.5, 2, 1, 0.5, 0, 0, 0, 0, 0]],
    ["speech", "Speech clarity", "Voice and speech", "For the spoken word: the rumble under 80 Hz turned down, the consonants lifted, the hiss of s eased", BY_HAND, [-5, -7, -6.5, -5.5, -4, -2, -0.5, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 2, 2.5, 1.5, 0, -1.5, -1.5, -0.5, 0, 0, 0]],
    ["telephone", "Telephone", "Listen as", "What a telephone line carries, 300–3400 Hz, the rest about 12 dB down: bands cannot close it entirely, nor reach under 20 Hz", "ITU-T G.712, the telephone channel of 300–3400 Hz, fitted to the 30 bands", [-12, -7.5, -8, -7.5, -8, -8, -7.5, -8.5, -8.5, -7, -4, -0.5, 0.5, 0, 0.5, 0.5, 1, 1.5, 1.5, 1.5, 1, 0.5, -2.5, -6.5, -8, -8, -7, -7.5, -8, -10.5]],
    ["radio", "Radio", "Listen as", "An AM receiver's narrow band, about 100 Hz to 5 kHz, the rest about 10 dB down", "The audio band of AM receivers, about 100 Hz to 5 kHz, fitted to the 30 bands", [-10.5, -6.5, -7, -6.5, -7, -5, -1.5, 0, 0, 0, 0, 0, 0, 0, 0, 0.5, 1, 1, 1, 1, 0.5, 0.5, 0, -1, -4, -6, -6, -6.5, -6.5, -8.5]],
    ["small_speakers", "Small speakers", "Listen as", "A phone's or a laptop's speakers: about 12 dB less under 120 Hz, the mids forward", BY_HAND, [-12, -7.5, -8, -8, -8, -8, -7.5, -7.5, -5, -1.5, -0.5, 0, 0, 0, 0, 0, 0.5, 1.5, 2, 2, 2, 1.5, 0.5, 0, 0, 0, -0.5, -1, -2, -3]],
    ["pop", "Pop", "Genre", "A light lift of the kick, the voice and the top", BY_HAND, [0, 0, 0, 0.5, 1.5, 1.5, 1, 0.5, 0, 0, -0.5, -0.5, -1, -0.5, -0.5, 0, 0, 0, 0, 0.5, 1.5, 1.5, 1.5, 1, 0.5, 0.5, 0.5, 1, 1.5, 1]],
    ["rock", "Rock", "Genre", "Punch at 63–100 Hz, the low mids cleared, bite at 3–5 kHz", BY_HAND, [0, 0, 0, 1, 2, 2.5, 2, 1, 0.5, 0, 0, -0.5, -1, -1, -1, -0.5, 0, 0, 0, 0.5, 1.5, 2, 2, 1.5, 0.5, 0.5, 0.5, 0.5, 1, 0.5]],
    ["jazz", "Jazz", "Genre", "A warm low end, a soft upper mid, cymbals with air", BY_HAND, [0, 0, 0, 0, 0, 0.5, 1, 1.5, 1.5, 1.5, 1, 0.5, 0, 0, 0, 0, 0, 0, 0, -0.5, -0.5, -1, -0.5, 0, 0, 0.5, 0.5, 0.5, 1, 0.5]],
    ["classical", "Classical", "Genre", "Almost flat: a little depth under 60 Hz and air above 12 kHz", BY_HAND, [1, 1, 1, 0.5, 0.5, 0.5, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, -0.5, -0.5, -0.5, 0, 0, 0, 0, 0.5, 0.5, 1, 0.5]],
    ["hiphop", "Hip-hop and trap", "Genre", "The 808's range at 40–63 Hz lifted, the low mids cleared, the voice clear", BY_HAND, [0, 1.5, 3, 4, 3, 2, 1.5, 1, 0.5, 0, -0.5, -1, -1.5, -1, -0.5, 0, 0, 0, 0, 0, 0.5, 1, 1, 1, 0.5, 0, 0, 0.5, 0.5, 0.5]],
    ["electronic", "Electronic", "Genre", "Deep lows and a bright top, the low mids scooped a little", BY_HAND, [0, 1.5, 2.5, 3, 2.5, 1.5, 0.5, 0, 0, 0, -0.5, -1, -1, -1, -0.5, 0, 0, 0, 0.5, 0.5, 1, 0.5, 0.5, 0, 0, 0.5, 0.5, 1, 2, 1.5]],
    ["acoustic", "Acoustic", "Genre", "The body of a guitar and the bite of its strings, a little air", BY_HAND, [0, 0, 0, 0, 0, 0.5, 1, 1.5, 1, 0.5, 0, -1, -1.5, -1, -0.5, 0, 0, 0, 0, 0, 0, 0.5, 1.5, 1.5, 1.5, 1, 0.5, 0.5, 1, 0.5]]
  ];
  var GROUPS = ["Basics", "Tone colour", "Repair", "Voice and speech", "Listen as", "Genre"];
  window.RuachEq = Object.freeze({
    bands: Object.freeze(F.slice()), bw: BW, G_MAX: G_MAX, PRE_LO: PRE_LO, PRE_HI: PRE_HI, RATE: RATE,
    coefs: coefs, cascade: cascade, sections: sections, respDb: respDb, peak: peak, autoPre: autoPre, param: param, parse: parse,
    groups: Object.freeze(GROUPS.slice()),
    presets: Object.freeze(LIST.map(function (p) { return Object.freeze({ id: p[0], name: p[1], group: p[2], why: p[3], source: p[4], gains: Object.freeze(p[5].slice()) }); }))
  });
})();
