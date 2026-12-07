"""HERESY 3289 (Viktor 06.12.2026: «Херово, что нужна перезагрузка страницы для сброса EQ. Напоминаю, мы договорились месяц назад не использовать Web Audio
в плеерах, кроме как в DAW миксере… Я абсолютно против Web Audio»; and that evening: one equalizer for the players, the Musician's auto-EQ after the
decode and the Refiner's EQ node): the Studio's one equalizer library, the same in the page (build/tools/console/heresy-eqlib.js) and the lab
(lab/eqlib.py), both written by heresy/MISC/claude-arc/day-2026-12-06/eq-3289/gen_eqlib.py from one table and held to each other by lab/test_eqlib.py.

The bands: the 30 ISO third-octave centres of a Klark Teknik DN360 or a Behringer EQ2231 (25 Hz to 20 kHz), each a peaking band a third of an octave
wide, ±12 dB. No shelf at either end, as on those: a shelf at 20 kHz acts almost wholly above hearing and one at 25 Hz keeps lifting what no speaker
plays, while the bells hold the curve to the band they name. Each band is the RBJ cookbook's peaking filter by its bandwidth form, alpha = sin w0 ·
sinh(ln 2 / 2 · BW · w0 / sin w0) with BW = 1/3 octave: a constant Q of 4.318 at the bottom, pre-warped toward Nyquist so the top bands keep their
width (a fixed Q of 4.32 would make 12.5–20 kHz far narrower and comb). Coefficients in doubles at the take's own rate; a band never at or past
Nyquist (0.999 of it at most); a band at 0 dB is left out (it passes every sample unchanged). Each band a transposed direct form II, one after
another, in doubles (scipy's sosfilt is the same form): the preamp, then the bands, then whatever the player adds after (the lift's gain and its cut).

The presets: 33, each a target curve said in its «why», fitted to the 30 bands by least squares at 48 kHz (fit.py in the kitchen) and rounded to
0.5 dB; their sources said with them. No vendor's curve, no headphone correction (AutoEq's results are fitted to measurements that carry no terms
a public program could ship them under). The curve drawn and the preamp's Auto: the bands' own analytic response, |H(e^jw)| of each summed in dB,
read from 1 Hz to just under Nyquist (so nothing that rises at an end is missed)."""
import math

import numpy as np

EQ_F = (25, 31.5, 40, 50, 63, 80, 100, 125, 160, 200, 250, 315, 400, 500, 630, 800, 1000, 1250, 1600, 2000, 2500, 3150, 4000, 5000, 6300, 8000, 10000, 12500, 16000, 20000)
EQ_BW = 1 / 3
G_MAX, PRE_LO, PRE_HI, RATE = 12.0, -24.0, 6.0, 48000


def coefs(f, g, rate):
    """[b0, b1, b2, a1, a2] (a0 = 1) of one band, or None (0 dB, no number, a band that cannot be made at this rate); heresy-eqlib.js: coefs"""
    if not g or not math.isfinite(g) or not rate > 0 or not f > 0:
        return None
    f = min(f, 0.999 * rate / 2)
    w0 = 2 * math.pi * f / rate
    sn, cs = math.sin(w0), math.cos(w0)
    al = sn * math.sinh(math.log(2) / 2 * (1 / 3) * w0 / sn)
    A = 10 ** (g / 40)
    a0 = 1 + al / A
    c = [(1 + al * A) / a0, -2 * cs / a0, (1 - al * A) / a0, -2 * cs / a0, (1 - al / A) / a0]
    return c if all(math.isfinite(x) for x in c) else None


def sections(gains, rate):
    return [c for c in (coefs(f, g, rate) for f, g in zip(EQ_F, gains)) if c]


def sos(gains, rate):
    """the bands not at 0 dB as scipy's second-order sections"""
    return np.array([[c[0], c[1], c[2], 1.0, c[3], c[4]] for c in sections(gains, rate)], np.float64).reshape(-1, 6)


class Shaper:
    """the preamp and the bands run over a sound piece after piece (interleaved, ch channels), the bands' memory carried from one piece to the next
    as one pass over the whole; heresy-eqlib.js: cascade"""
    def __init__(self, pre, gains, rate, ch):
        self.p = 10 ** (pre / 20) if pre else 1.0
        self.sos = sos(gains, rate)
        self.zi = np.zeros((len(self.sos), 2, ch)) if len(self.sos) else None
        self.ch = ch

    def run(self, x):
        y = np.asarray(x, np.float64).reshape(-1, self.ch) * self.p
        if self.zi is not None and len(y):
            from scipy.signal import sosfilt
            y, self.zi = sosfilt(self.sos, y, axis=0, zi=self.zi)
        return y.reshape(-1)


def resp_db(gains, hz, rate=RATE):
    """the bands' summed response in dB at each frequency of hz (no preamp), analytic"""
    w = 2 * np.pi * np.asarray(hz, np.float64) / rate
    z1, z2 = np.exp(-1j * w), np.exp(-2j * w)
    out = np.zeros(len(w))
    for c in sections(gains, rate):
        out += 20 * np.log10(np.abs((c[0] + c[1] * z1 + c[2] * z2) / (1 + c[3] * z1 + c[4] * z2)))
    return out


def span(rate=RATE):
    top = 0.999 * rate / 2
    return np.sort(np.concatenate([top ** (np.arange(1200) / 1199), [f for f in EQ_F if f < top]]))


def peak(gains, rate=RATE):
    return max(0.0, float(resp_db(gains, span(rate), rate).max()))


def auto_pre(gains):
    return -math.ceil(peak(gains) * 10 - 1e-6) / 10


def param(pre, gains):
    return ",".join(repr(float(x) + 0.0) for x in (pre,) + tuple(gains))


def parse(text):
    """eq=PRE,G1,…,G30 → (pre, (g1…g30)), None for none or a flat curve with no preamp; ValueError for anything else"""
    if not text:
        return None
    try:
        v = [float(x) for x in str(text).split(",")]
    except ValueError:
        raise ValueError("eq: the preamp and the 30 gains in dB, separated by commas")
    if len(v) != 1 + len(EQ_F) or not all(math.isfinite(x) for x in v):
        raise ValueError(f"eq: the preamp and {len(EQ_F)} gains in dB")
    pre, gains = v[0], tuple(v[1:])
    if not PRE_LO <= pre <= PRE_HI or not all(-G_MAX <= g <= G_MAX for g in gains):
        raise ValueError(f"eq: the preamp from {PRE_LO:g} to {PRE_HI:g} dB, each gain from {-G_MAX:g} to {G_MAX:g} dB")
    if pre == 0 and not any(gains):
        return None
    return pre, gains


BY_HAND = "Ruach Studio: a common rule of thumb, set by hand and fitted to the 30 bands; not a measurement"
GROUPS = ('Basics', 'Tone colour', 'Repair', 'Voice and speech', 'Listen as', 'Genre')
PRESETS = (
    {"id": "flat", "name": "Flat curve", "group": "Basics", "why": "Every band at 0 dB: the take as it is",
     "source": BY_HAND, "gains": (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,)},
    {"id": "bass_boost", "name": "Bass boost", "group": "Basics", "why": "About 6 dB more at 30–60 Hz, back to nothing by 300 Hz",
     "source": BY_HAND, "gains": (3, 4.5, 4, 4, 3.5, 3, 2.5, 1.5, 1, 0.5, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,)},
    {"id": "bass_cut", "name": "Bass cut", "group": "Basics", "why": "About 6 dB less at 30–60 Hz, back to nothing by 300 Hz: for a boomy room or headphones",
     "source": BY_HAND, "gains": (-3, -4.5, -4, -4, -3.5, -3, -2.5, -1.5, -1, -0.5, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,)},
    {"id": "sub_boost", "name": "Sub boost", "group": "Basics", "why": "Only the deep end under 50 Hz lifted, the bass above it left alone",
     "source": BY_HAND, "gains": (2.5, 3.5, 3, 1.5, 0.5, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,)},
    {"id": "sub_cut", "name": "Sub cut 30 Hz", "group": "Basics", "why": "About 6 dB less at 25–32 Hz, where the rumble is: small speakers cannot play it and it eats headroom",
     "source": BY_HAND, "gains": (-6, -4, -0.5, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,)},
    {"id": "loudness", "name": "Loudness contour", "group": "Basics", "why": "For quiet listening: the ear loses the lows and the highs first at a low volume, so they are lifted",
     "source": "ISO 226:2003, the equal-loudness contours: listening at 40 phon against 80 phon, at half strength, fitted to the 30 bands", "gains": (5.5, 7, 6, 5.5, 5, 4.5, 4, 3.5, 3, 2.5, 2, 1.5, 1, 0.5, 0.5, 0, 0, -0.5, -0.5, -0.5, -0.5, -0.5, -0.5, -0.5, -0.5, 0, 0.5, 2.5, 2.5, 1.5,)},
    {"id": "late_night", "name": "Late night", "group": "Basics", "why": "Less bass through the walls and less sibilance, so the voice stays clear at a low volume",
     "source": BY_HAND, "gains": (-2.5, -4, -3.5, -3, -3, -2.5, -2, -1.5, -0.5, -0.5, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, -0.5, -1.5, -2.5, -2, -1, 0, 0, 0,)},
    {"id": "warm", "name": "Warmer", "group": "Tone colour", "why": "The low mids a little fuller and the top softened",
     "source": BY_HAND, "gains": (0, 0, 0, 0, 0, 0.5, 1, 1.5, 1.5, 2, 1.5, 1.5, 1, 0.5, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, -0.5, -0.5, -1, -1, -1.5, -1,)},
    {"id": "bright", "name": "Brighter", "group": "Tone colour", "why": "About 3 dB more from 6 kHz up, for a dull take or dull headphones",
     "source": BY_HAND, "gains": (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0.5, 0.5, 1, 1.5, 2, 2, 2, 2.5, 2,)},
    {"id": "air", "name": "Air", "group": "Tone colour", "why": "Only the very top lifted, above 10 kHz: openness without harshness",
     "source": BY_HAND, "gains": (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0.5, 0.5, 1.5, 2.5, 2,)},
    {"id": "dark", "name": "Darker", "group": "Tone colour", "why": "The top turned down from about 6 kHz: a softer, darker sound",
     "source": BY_HAND, "gains": (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, -0.5, -1, -1.5, -2, -2, -2.5, -3, -2,)},
    {"id": "v_shape", "name": "V-shape", "group": "Tone colour", "why": "Bass and treble up, the mids down: the loud sound of consumer gear",
     "source": BY_HAND, "gains": (2.5, 4, 3.5, 3, 3, 2.5, 1.5, 1, 0.5, 0, 0, -0.5, -0.5, -1, -1, -1.5, -1.5, -1.5, -1, -1, -0.5, 0, 0.5, 1, 1.5, 2, 2, 2.5, 3, 2,)},
    {"id": "smile", "name": "Smile", "group": "Tone colour", "why": "A gentle V: a little more bass and top, the mids barely touched",
     "source": BY_HAND, "gains": (1.5, 2.5, 2, 2, 2, 1.5, 1, 0.5, 0.5, 0, 0, 0, -0.5, -0.5, -0.5, -0.5, -0.5, -0.5, -0.5, -0.5, 0, 0, 0, 0.5, 1, 1, 1.5, 1.5, 2, 1.5,)},
    {"id": "mid_forward", "name": "Mid-forward", "group": "Tone colour", "why": "The mids forward and the ends back: how a mix sounds on a speaker full of mids",
     "source": BY_HAND, "gains": (-1, -1.5, -1.5, -1.5, -1.5, -1, -1, -0.5, -0.5, 0, 0, 0, 0, 0, 0.5, 1, 1, 1.5, 2, 1.5, 1.5, 1, 0.5, 0, -0.5, -0.5, -1, -1, -1.5, -1,)},
    {"id": "de_harsh", "name": "De-harsh 6–16 kHz", "group": "Repair", "why": "About 3 to 4 dB less across 6–16 kHz, where a render's harsh, fizzy texture lives; the very top kept",
     "source": BY_HAND, "gains": (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0.5, -0.5, -2, -3, -2.5, -2.5, -2, -1,)},
    {"id": "tame_sand", "name": "Tame sand", "group": "Repair", "why": "A gentle cut across 6–16 kHz for the sandy grain over voices and cymbals, lighter than De-harsh",
     "source": BY_HAND, "gains": (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, -1, -2, -2, -1.5, -1.5, -0.5,)},
    {"id": "sibilance", "name": "Sibilance down", "group": "Repair", "why": "A dip around 6.5 kHz for sharp s and sh sounds",
     "source": BY_HAND, "gains": (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, -0.5, -2, -3.5, -2.5, -0.5, 0, 0, 0,)},
    {"id": "less_shout", "name": "Less shout", "group": "Repair", "why": "A dip around 3 kHz, where a pushed voice or guitar starts to shout",
     "source": BY_HAND, "gains": (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, -0.5, -2, -2.5, -1.5, 0, 0, 0, 0, 0, 0, 0,)},
    {"id": "mud_cut", "name": "Mud cut", "group": "Repair", "why": "A dip around 300 Hz, where a mix turns muddy",
     "source": BY_HAND, "gains": (0, 0, 0, 0, 0, 0, 0, 0, 0, -0.5, -2, -2.5, -1.5, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,)},
    {"id": "boxy_cut", "name": "Boxiness cut", "group": "Repair", "why": "A dip around 600 Hz, where a sound turns boxy, as if in a cardboard room",
     "source": BY_HAND, "gains": (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, -0.5, -2, -2.5, -1.5, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,)},
    {"id": "nasal_cut", "name": "Nasal cut", "group": "Repair", "why": "A dip around 1 kHz, where a voice turns nasal",
     "source": BY_HAND, "gains": (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, -1, -3, -1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,)},
    {"id": "vocal_presence", "name": "Vocal presence", "group": "Voice and speech", "why": "The voice forward: a lift around 2.5–4 kHz and a little less mud",
     "source": BY_HAND, "gains": (0, 0, 0, 0, 0, 0, 0, 0, 0, -1, -1.5, -1, 0, 0, 0, 0, 0, 0, 0.5, 1.5, 2, 2.5, 2, 1, 0.5, 0, 0, 0, 0, 0,)},
    {"id": "speech", "name": "Speech clarity", "group": "Voice and speech", "why": "For the spoken word: the rumble under 80 Hz turned down, the consonants lifted, the hiss of s eased",
     "source": BY_HAND, "gains": (-5, -7, -6.5, -5.5, -4, -2, -0.5, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 2, 2.5, 1.5, 0, -1.5, -1.5, -0.5, 0, 0, 0,)},
    {"id": "telephone", "name": "Telephone", "group": "Listen as", "why": "What a telephone line carries, 300–3400 Hz, the rest about 12 dB down: bands cannot close it entirely, nor reach under 20 Hz",
     "source": "ITU-T G.712, the telephone channel of 300–3400 Hz, fitted to the 30 bands", "gains": (-12, -7.5, -8, -7.5, -8, -8, -7.5, -8.5, -8.5, -7, -4, -0.5, 0.5, 0, 0.5, 0.5, 1, 1.5, 1.5, 1.5, 1, 0.5, -2.5, -6.5, -8, -8, -7, -7.5, -8, -10.5,)},
    {"id": "radio", "name": "Radio", "group": "Listen as", "why": "An AM receiver's narrow band, about 100 Hz to 5 kHz, the rest about 10 dB down",
     "source": "The audio band of AM receivers, about 100 Hz to 5 kHz, fitted to the 30 bands", "gains": (-10.5, -6.5, -7, -6.5, -7, -5, -1.5, 0, 0, 0, 0, 0, 0, 0, 0, 0.5, 1, 1, 1, 1, 0.5, 0.5, 0, -1, -4, -6, -6, -6.5, -6.5, -8.5,)},
    {"id": "small_speakers", "name": "Small speakers", "group": "Listen as", "why": "A phone's or a laptop's speakers: about 12 dB less under 120 Hz, the mids forward",
     "source": BY_HAND, "gains": (-12, -7.5, -8, -8, -8, -8, -7.5, -7.5, -5, -1.5, -0.5, 0, 0, 0, 0, 0, 0.5, 1.5, 2, 2, 2, 1.5, 0.5, 0, 0, 0, -0.5, -1, -2, -3,)},
    {"id": "pop", "name": "Pop", "group": "Genre", "why": "A light lift of the kick, the voice and the top",
     "source": BY_HAND, "gains": (0, 0, 0, 0.5, 1.5, 1.5, 1, 0.5, 0, 0, -0.5, -0.5, -1, -0.5, -0.5, 0, 0, 0, 0, 0.5, 1.5, 1.5, 1.5, 1, 0.5, 0.5, 0.5, 1, 1.5, 1,)},
    {"id": "rock", "name": "Rock", "group": "Genre", "why": "Punch at 63–100 Hz, the low mids cleared, bite at 3–5 kHz",
     "source": BY_HAND, "gains": (0, 0, 0, 1, 2, 2.5, 2, 1, 0.5, 0, 0, -0.5, -1, -1, -1, -0.5, 0, 0, 0, 0.5, 1.5, 2, 2, 1.5, 0.5, 0.5, 0.5, 0.5, 1, 0.5,)},
    {"id": "jazz", "name": "Jazz", "group": "Genre", "why": "A warm low end, a soft upper mid, cymbals with air",
     "source": BY_HAND, "gains": (0, 0, 0, 0, 0, 0.5, 1, 1.5, 1.5, 1.5, 1, 0.5, 0, 0, 0, 0, 0, 0, 0, -0.5, -0.5, -1, -0.5, 0, 0, 0.5, 0.5, 0.5, 1, 0.5,)},
    {"id": "classical", "name": "Classical", "group": "Genre", "why": "Almost flat: a little depth under 60 Hz and air above 12 kHz",
     "source": BY_HAND, "gains": (1, 1, 1, 0.5, 0.5, 0.5, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, -0.5, -0.5, -0.5, 0, 0, 0, 0, 0.5, 0.5, 1, 0.5,)},
    {"id": "hiphop", "name": "Hip-hop and trap", "group": "Genre", "why": "The 808's range at 40–63 Hz lifted, the low mids cleared, the voice clear",
     "source": BY_HAND, "gains": (0, 1.5, 3, 4, 3, 2, 1.5, 1, 0.5, 0, -0.5, -1, -1.5, -1, -0.5, 0, 0, 0, 0, 0, 0.5, 1, 1, 1, 0.5, 0, 0, 0.5, 0.5, 0.5,)},
    {"id": "electronic", "name": "Electronic", "group": "Genre", "why": "Deep lows and a bright top, the low mids scooped a little",
     "source": BY_HAND, "gains": (0, 1.5, 2.5, 3, 2.5, 1.5, 0.5, 0, 0, 0, -0.5, -1, -1, -1, -0.5, 0, 0, 0, 0.5, 0.5, 1, 0.5, 0.5, 0, 0, 0.5, 0.5, 1, 2, 1.5,)},
    {"id": "acoustic", "name": "Acoustic", "group": "Genre", "why": "The body of a guitar and the bite of its strings, a little air",
     "source": BY_HAND, "gains": (0, 0, 0, 0, 0, 0.5, 1, 1.5, 1, 0.5, 0, -1, -1.5, -1, -0.5, 0, 0, 0, 0, 0, 0, 0.5, 1.5, 1.5, 1.5, 1, 0.5, 0.5, 1, 0.5,)},
)
