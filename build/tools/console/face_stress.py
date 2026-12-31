"""HERESY 3590 · the listeners' page's Cyrillic letters with a place for the stress mark above each vowel. Raleway knows where the acute stands over а и у ы э and not over е о ю я, over the
Ukrainian and Belarusian і ї є ё, nor over their capitals: there it fell to the right of its letter. The places are added, nothing is drawn anew; the name is another one, for «Raleway» is
reserved by its licence (OFL 1.1) for the unchanged face.   python3 face_stress.py face-text-cyrillic.woff2 of Google Fonts' Raleway OUT.woff2      (fontTools and brotli)"""
import sys

from fontTools.ttLib import TTFont
from fontTools.ttLib.tables import otTables as ot

NAME = "Ruach Text"
# in the units of the face at its weight of 400: the middle of the letter, and the height its own letters have it at (521 small, 710 capital); above two points, or one, higher
PLACES = {"е": (298, 521), "о": (297, 521), "ю": (440, 521), "я": (240, 521), "є": (284, 521), "ё": (298, 684), "і": (109, 672), "ї": (109, 684),
          "Е": (328, 710), "О": (375, 710), "Ю": (560, 710), "Я": (306, 710), "Є": (362, 710), "Ё": (328, 868), "І": (124, 710), "Ї": (124, 868)}


def main(src, out):
    t = TTFont(src)
    c, order = t.getBestCmap(), t.getReverseGlyphMap()
    tables = [getattr(s, "ExtSubTable", s) for look in t["GPOS"].table.LookupList.Lookup for s in look.SubTable]
    s = next(s for s in tables if s.LookupType == 4 and c[0x301] in s.MarkCoverage.glyphs)
    rows = dict(zip(s.BaseCoverage.glyphs, s.BaseArray.BaseRecord))
    for letter, (x, y) in PLACES.items():
        g = c[ord(letter)]
        if g in rows:
            sys.exit(f"the face has a place over {letter} already: it is not the one this was measured for")
        a = ot.Anchor()
        a.Format, a.XCoordinate, a.YCoordinate = 1, x, y
        rows[g] = ot.BaseRecord()
        rows[g].BaseAnchor = [a]
    s.BaseCoverage.glyphs = sorted(rows, key=order.get)
    s.BaseArray.BaseRecord = [rows[g] for g in s.BaseCoverage.glyphs]
    s.BaseArray.BaseCount = len(rows)
    for n in t["name"].names:
        if n.nameID not in (0, 7, 13, 14):
            n.string = str(n).replace("Raleway", NAME if n.nameID != 6 else NAME.replace(" ", ""))
    t.flavor = "woff2"
    t.save(out)


if __name__ == "__main__":
    main(*sys.argv[1:3])
