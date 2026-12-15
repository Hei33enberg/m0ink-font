# -*- coding: utf-8 -*-
"""Wydanie publiczne kroju m0.ink / M0 Ink (OFL 1.1 bez RFN, 15.12.2026; do 15.12 „RA Znak”) — z tego samego źródła co kroj-ra-znak.py.

Uruchomienie:  python systemy/kroj/narzedzia/wydanie.py <katalog-wyjścia> [--wersja 1.000]
Wynik:         <wy>/fonts/ttf/*.ttf · <wy>/fonts/otf/*.otf · <wy>/fonts/webfonts/*.woff2
               rodziny „M0 Ink” i „M0 Ink Punkt”, każda Regular (kreska 70) i Bold (kreska 100)

Różnice wobec plików produktowych (project/fonts):
- bez słońca ꥟ (U+A95F) i bez COLR/CPAL — słońce to znak marki m0, nie litera; zostaje w produktach,
- nazwy, wersja, copyright, licencja i metryki pod Google Fonts (USE_TYPO_METRICS, win = bbox, wagi 400/700, STAT),
- Bold = ta sama bryła z grubszą kreską: każdy element (prostokąt, odcinek, złącze) rozszerzony o 15 z każdej strony,
  ale krawędź, która leżała na linii (baza, x, wersalik, wydłużenie), na niej zostaje — kreska grubieje do środka litery.
  Kąty zostają 0/45/90, końce ucięte, łuków brak (GRAMATYKA.md §1–3 bez zmian, poza grubością).
"""
import importlib.util, os, sys, math
import pathops
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.reverseContourPen import ReverseContourPen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.otlLib.builder import buildStatTable

TU = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("kroj", os.path.join(TU, "kroj-ra-znak.py"))
K = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(K)

# ── NAZWA KROJU — jedyne miejsce (decyzja general@ 15.12.2026: marka „m0.ink”, rodzina w plikach „M0 Ink”, ASCII „m0ink”) ──
FAMILIA = "M0 Ink"                 # nazwa rodziny w tabeli name (Google Fonts: bez kropki); wariant: FAMILIA + " Punkt"
PLIK = "M0Ink"                    # PostScript i nazwy plików: M0Ink-Regular, M0InkPunkt-Bold
MARKA = "m0.ink"                  # w tekstach: opisy, README, strona
REPO = "https://github.com/Hei33enberg/m0ink-font"
WYDAWCA = "n0_m0_r3_t3_rS inc."
COPYRIGHT = f"Copyright 2026 The m0.ink Project Authors ({REPO})"
LICENCJA = ("This Font Software is licensed under the SIL Open Font License, Version 1.1. "
            "This license is available with a FAQ at: https://openfontlicense.org")
D_BOLD = 15                      # pół przyrostu kreski: 70 → 100
LINIE = {0, K.XH, K.CAP, -180, -120, -145, 730}
POMIN = {"uniA95F"}              # słońce — znak marki, nie wychodzi w wydaniu publicznym
PUNKT_R_BOLD = 34
ASC_PUB, DESC_PUB = 950, -250    # linia 1200 (Google Fonts: co najmniej 1,2 UPM); wersalik i x bez zmian
# strony kodowe: 1252 łacina 1, 1250 Europa Śr., 1251 cyrylica, 1254 turecki, 1257 bałtycki
STRONY_KODOWE = (1 << 0) | (1 << 1) | (1 << 2) | (1 << 4) | (1 << 7)
# kerning publiczny: cyfry są tabelaryczne (Google Fonts: zero kerningu przy cyfrach), więc bez „7.” i „†3”
# (para †3 = złącze logo m꥟†3R zostaje w pliku produktowym)
KERN_PUB = K.KERN.replace("pos [r f seven] @krop -80;", "pos [r f] @krop -80;").replace(
    "  pos dagger three -260;", "")


# ── Bold: rozszerzenie każdego elementu, krawędzie na liniach zostają ────────────────────────────────────────────────
def _path(poly):
    p = pathops.Path()
    p.moveTo(*poly[0])
    for pt in poly[1:]: p.lineTo(*pt)
    p.close(); return p

def _prost(x0, y0, x1, y1):
    return _path([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])

def _rozszerz(poly, d):
    p = _path(poly)
    s = pathops.Path(); s.addPath(p)
    obrys = pathops.Path(); obrys.addPath(p)
    obrys.stroke(2 * d, pathops.LineCap.BUTT_CAP, pathops.LineJoin.MITER_JOIN, 10)
    return pathops.op(s, obrys, pathops.PathOp.UNION, fix_winding=True)

def _przytnij_y(path, y0, y1):
    return pathops.op(path, _prost(-2000, y0, 4000, y1), pathops.PathOp.INTERSECTION, fix_winding=True)

def kontury_bold(gl, d=D_BOLD):
    """suma rozszerzonych brył; dno/góra elementu na linii zostaje na linii"""
    suma = pathops.Path(fillType=pathops.FillType.WINDING)
    ymin_g = min(y for b in gl.bryly for _, y in b); ymax_g = max(y for b in gl.bryly for _, y in b)
    for b in gl.bryly:
        ys = [y for _, y in b]; lo, hi = min(ys), max(ys)
        e = _rozszerz(b, d)
        e = _przytnij_y(e, lo if round(lo, 3) in LINIE else lo - d, hi if round(hi, 3) in LINIE else hi + d)
        suma = pathops.op(suma, e, pathops.PathOp.UNION, fix_winding=True)
    # cała litera: nie wychodzi za linie, na których stała (np. ścięcia O pod wersalikiem)
    suma = _przytnij_y(suma, ymin_g if round(ymin_g, 3) in LINIE else ymin_g - d, ymax_g if round(ymax_g, 3) in LINIE else ymax_g + d)
    if not getattr(gl, "znak_laczacy", False):
        clip = _prost(-d, -1000, gl.W + gl.wystaje + d, 2000)
        suma = pathops.op(suma, clip, pathops.PathOp.INTERSECTION, fix_winding=True)
    return K._z_path(suma)


# ── dane glifów dla jednej grubości ─────────────────────────────────────────────────────────────────────────────────
def dane_wagi(dane_reg, waga):
    if waga == "Regular":
        return {n: v for n, v in dane_reg.items() if n not in POMIN}
    out = {}
    for nazwa, (adv, kont) in dane_reg.items():
        if nazwa in POMIN: continue
        gl = K.G.get(nazwa)
        if gl is None or not gl.bryly:                       # .notdef, spacja
            if nazwa == ".notdef":
                nd = K.Glif(".notdef", "", 395).stroke([(35, 35), (35, 635), (360, 635), (360, 35)], closed=True)
                out[nazwa] = (adv + 2 * D_BOLD, [[(x + D_BOLD, y) for x, y in c] for c in kontury_bold(nd)])
            else:
                out[nazwa] = (adv + (2 * D_BOLD if adv else 0), [])
            continue
        kb = kontury_bold(gl)
        if getattr(gl, "znak_laczacy", False):
            out[nazwa] = (0, [[(x - K.BOK, y) for x, y in c] for c in kb])
        else:
            out[nazwa] = (adv + 2 * D_BOLD, [[(x + D_BOLD, y) for x, y in c] for c in kb])
    return out


# ── budowa pliku ────────────────────────────────────────────────────────────────────────────────────────────────────
def nazwy(rodzina, waga, wersja):
    ps = rodzina.replace(FAMILIA, PLIK).replace(" ", "") + "-" + waga
    return {
        "copyright": COPYRIGHT,
        "familyName": rodzina, "styleName": waga,
        "uniqueFontIdentifier": f"{wersja};M0IN;{ps}",
        "fullName": f"{rodzina} {waga}", "psName": ps, "version": f"Version {wersja}",
        "manufacturer": WYDAWCA, "designer": "m0",
        "description": (f"{MARKA} — a free open-source typeface built from the m0 logo grammar: one stroke, "
                        "only 0/45/90 degree angles, no curves." if "Punkt" not in rodzina else
                        f"{MARKA} Punkt — the dot-matrix cut of {MARKA}: a dot on the axis of every stroke."),
        "vendorURL": "https://m0.ink", "designerURL": "https://m0.ink/font",
        "licenseDescription": LICENCJA, "licenseInfoURL": "https://openfontlicense.org",
    }, ps


def zbuduj(dane, cmap, rodzina, waga, wersja, ttf, sciezka, punkt=False, win=(1000, 300)):
    order = [".notdef"] + [n for n in dane if n != ".notdef"]
    glify, hm = {}, {}
    r = PUNKT_R_BOLD if waga == "Bold" else K.PUNKT_R
    for nazwa in order:
        adv, kont = dane[nazwa]
        if punkt and nazwa in K.TROJNOGI:               # bryła 630, nieparzyste kolumny (jak w kroj-ra-znak.py)
            t = K.trojnog_punkt(K.G[nazwa]); adv, kont = t.W + 2 * K.BOK, K.kontury(t)
        if punkt and kont:
            pkt = K.kropki(kont)
            rys = lambda pen, pkt=pkt: [K.rysuj_kolo(pen, x + K.BOK, y, r) for x, y in pkt]
        else:
            rys = lambda pen, kont=kont: K.rysuj(pen, kont, K.BOK)
        bp = BoundsPen(None); rys(bp)
        hm[nazwa] = (int(round(adv)), int(math.floor(bp.bounds[0])) if bp.bounds else 0)
        if ttf:
            pen = TTGlyphPen(None); rys(Cu2QuPen(ReverseContourPen(pen), 1.0, reverse_direction=False))
            glify[nazwa] = pen.glyph()
        else:
            pen = T2CharStringPen(int(round(adv)), None); rys(pen); glify[nazwa] = pen.getCharString()

    nm, ps = nazwy(rodzina, waga, wersja)
    fb = FontBuilder(K.UPM, isTTF=ttf)
    fb.setupGlyphOrder(order)
    fb.setupCharacterMap({cp: n for cp, n in cmap.items() if n in dane})
    if ttf:
        fb.setupGlyf(glify)
    else:
        fb.setupCFF(ps, {"FullName": nm["fullName"], "FamilyName": rodzina, "Weight": waga, "Notice": COPYRIGHT}, glify, {})
    fb.setupHorizontalMetrics(hm)
    bold = waga == "Bold"
    # metryki pod Google Fonts: typo = hhea = 950/−250 (linia 1200), win = obrys całej rodziny (wspólny dla obu grubości)
    win_asc, win_desc = win
    fb.setupHorizontalHeader(ascent=ASC_PUB, descent=DESC_PUB, lineGap=0)
    fb.setupNameTable(nm, mac=False)
    fb.setupOS2(sTypoAscender=ASC_PUB, sTypoDescender=DESC_PUB, sTypoLineGap=0,
                usWinAscent=win_asc, usWinDescent=win_desc,
                sxHeight=K.XH, sCapHeight=K.CAP, achVendID="M0IN", fsType=0,
                usWeightClass=700 if bold else 400,
                fsSelection=(0x20 if bold else 0x40) | 0x80,
                panose={"bFamilyType": 2, "bSerifStyle": 11, "bWeight": 8 if bold else 5, "bProportion": 3,
                        "bContrast": 2, "bStrokeVariation": 2, "bArmStyle": 3, "bLetterForm": 2, "bMidline": 2, "bXHeight": 4},
                ulUnicodeRange1=0b111 | (1 << 9), ulUnicodeRange2=0, ulCodePageRange1=STRONY_KODOWE, version=4)
    fb.setupPost(underlinePosition=-120, underlineThickness=int(K.S), keepGlyphNames=True)
    from fontTools.misc.timeTools import timestampNow
    fb.setupHead(unitsPerEm=K.UPM, fontRevision=float(wersja), macStyle=1 if bold else 0, created=timestampNow(), modified=timestampNow())
    if ttf: fb.font["head"].flags |= 1 << 3
    addOpenTypeFeaturesFromString(fb.font, KERN_PUB + K.SS01 + K.MARK_FEA(dane, bold and not punkt, D_BOLD))
    # STAT w kroju statycznym: jedna wartość osi wght (ta, którą plik jest)
    buildStatTable(fb.font, [{"tag": "wght", "name": "Weight", "values": [
        {"value": 700, "name": "Bold"} if bold else {"value": 400, "name": "Regular", "flags": 0x2, "linkedValue": 700}]}])
    from fontTools.ttLib import newTable
    meta = newTable("meta"); meta.data = {"dlng": "Latn, Cyrl", "slng": "Latn, Cyrl"}; fb.font["meta"] = meta
    if ttf:
        # krój bez hintingu: gasp + prep jak w gftools fix-nonhinting
        from fontTools.ttLib import newTable
        from fontTools.ttLib.tables import ttProgram
        gasp = newTable("gasp"); gasp.version = 1; gasp.gaspRange = {0xFFFF: 0x000F}; fb.font["gasp"] = gasp
        prep = newTable("prep"); prog = ttProgram.Program()
        prog.fromAssembly("PUSHW[ ]\n511\nSCANCTRL[ ]\nPUSHB[ ]\n4\nSCANTYPE[ ]")
        prep.program = prog; fb.font["prep"] = prep
    os.makedirs(os.path.dirname(sciezka), exist_ok=True)
    fb.save(sciezka)
    return fb.font


def wydaj(wy, wersja="1.000"):
    """dwa przebiegi: pierwszy mierzy obrys wszystkich czterech plików, drugi wpisuje wspólne usWin*"""
    pliki = _wydaj(wy, wersja)
    from fontTools.ttLib import TTFont
    hi, lo = ASC_PUB, -DESC_PUB
    for p in pliki:
        if p.endswith(".ttf"):
            h = TTFont(p)["head"]; hi = max(hi, h.yMax); lo = max(lo, -h.yMin)
    return _wydaj(wy, wersja, (int(hi), int(lo)))


def _wydaj(wy, wersja="1.000", win=None):
    dane_reg, cmap, spis = K.zbierz()
    wyniki = []
    dane_w = {"Regular": dane_wagi(dane_reg, "Regular"), "Bold": dane_wagi(dane_reg, "Bold")}
    win = win or (1000, 300)
    for wariant in ("", "Punkt"):
        rodzina = FAMILIA + (" " + wariant if wariant else "")
        for waga in ("Regular", "Bold"):
            dane = dane_w["Regular" if wariant else waga]   # Punkt Bold = te same kropki, większa średnica
            ps = rodzina.replace(FAMILIA, PLIK).replace(" ", "") + "-" + waga
            t = os.path.join(wy, "fonts", "ttf", ps + ".ttf")
            o = os.path.join(wy, "fonts", "otf", ps + ".otf")
            w = os.path.join(wy, "fonts", "webfonts", ps + ".woff2")
            f = zbuduj(dane, cmap, rodzina, waga, wersja, True, t, punkt=bool(wariant), win=win)
            os.makedirs(os.path.dirname(w), exist_ok=True); f.flavor = "woff2"; f.save(w)
            zbuduj(dane, cmap, rodzina, waga, wersja, False, o, punkt=bool(wariant), win=win)
            wyniki += [t, o, w]
    return wyniki


if __name__ == "__main__":
    if len(sys.argv) < 2: print(__doc__); sys.exit(2)
    wersja = sys.argv[sys.argv.index("--wersja") + 1] if "--wersja" in sys.argv else "1.000"
    for p in wydaj(sys.argv[1], wersja): print(os.path.relpath(p, sys.argv[1]), os.path.getsize(p), "B")
