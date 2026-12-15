# -*- coding: utf-8 -*-
"""Eksport źródeł m0.ink (M0 Ink) do UFO — wymóg repo Google Fonts (źródła + sources/config.yaml, budowanie gftools-builder).

Źródło prawdy nadal jest generator (kroj-ra-znak.py); UFO to jego zrzut dla narzędzi (Glyphs/RoboFont/fontmake):
kontury, szerokości, unicody, kotwice w feature „mark” (features.fea), metryki i nazwy z wydanie.py.

  python systemy/kroj/narzedzia/eksport-ufo.py <katalog-sources>      → M0Ink-Regular.ufo, M0Ink-Bold.ufo, config.yaml
"""
import importlib.util, math, os, sys
import ufoLib2

TU = os.path.dirname(os.path.abspath(__file__))
_s = importlib.util.spec_from_file_location("wydanie", os.path.join(TU, "wydanie.py"))
W = importlib.util.module_from_spec(_s); _s.loader.exec_module(W)
K = W.K

def eksport(wy, win=(1000, 300)):
    os.makedirs(wy, exist_ok=True)
    dane_reg, cmap, spis = K.zbierz()
    dane_w = {"Regular": W.dane_wagi(dane_reg, "Regular"), "Bold": W.dane_wagi(dane_reg, "Bold")}
    cp_of = {}
    for cp, nazwa in cmap.items(): cp_of.setdefault(nazwa, []).append(cp)
    for waga, dane in dane_w.items():
        bold = waga == "Bold"
        nm, ps = W.nazwy(W.FAMILIA, waga, "1.001")
        f = ufoLib2.Font()
        i = f.info
        i.familyName = W.FAMILIA; i.styleName = waga; i.unitsPerEm = K.UPM
        i.ascender = W.ASC_PUB; i.descender = W.DESC_PUB; i.capHeight = K.CAP; i.xHeight = K.XH
        i.versionMajor, i.versionMinor = 1, 1
        i.copyright = W.COPYRIGHT; i.trademark = None
        i.openTypeNameDesigner = "m0"; i.openTypeNameManufacturer = W.WYDAWCA
        i.openTypeNameDesignerURL = "https://m0.ink"; i.openTypeNameManufacturerURL = "https://m0.ink"
        i.openTypeNameLicense = W.LICENCJA; i.openTypeNameLicenseURL = "https://openfontlicense.org"
        i.openTypeNameDescription = nm["description"]
        i.openTypeOS2WeightClass = 700 if bold else 400
        i.openTypeOS2Type = [] ; i.openTypeOS2VendorID = "M0IN"
        i.openTypeOS2TypoAscender, i.openTypeOS2TypoDescender, i.openTypeOS2TypoLineGap = W.ASC_PUB, W.DESC_PUB, 0
        i.openTypeOS2WinAscent, i.openTypeOS2WinDescent = win
        i.openTypeHheaAscender, i.openTypeHheaDescender, i.openTypeHheaLineGap = W.ASC_PUB, W.DESC_PUB, 0
        i.openTypeOS2Selection = [7]          # USE_TYPO_METRICS (BOLD/REGULAR wynika z styleMapStyleName)
        i.postscriptUnderlinePosition = -120; i.postscriptUnderlineThickness = int(K.S)
        i.styleMapFamilyName = W.FAMILIA; i.styleMapStyleName = "bold" if bold else "regular"
        order = [".notdef"] + [n for n in dane if n != ".notdef"]
        for nazwa in order:
            adv_, kont = dane[nazwa]
            g = f.newGlyph(nazwa); g.width = int(round(adv_))
            pen = g.getPen(); K.rysuj(pen, kont, K.BOK)
            g.unicodes = sorted(cp_of.get(nazwa, []))
        f.lib["public.glyphOrder"] = order
        f.features.text = W.KERN_PUB + K.SS01 + K.MARK_FEA(dane, bold, W.D_BOLD)
        f.save(os.path.join(wy, f"M0Ink-{waga}.ufo"), overwrite=True)
    open(os.path.join(wy, "config.yaml"), "w", encoding="utf-8", newline="\n").write(f"""sources:
  - M0Ink-Regular.ufo
  - M0Ink-Bold.ufo
familyName: "{W.FAMILIA}"
buildVariable: false
buildOTF: false
buildWebfont: false
autohintTTF: false
removeOutlineOverlaps: false
""")
    return win

if __name__ == "__main__":
    wy = sys.argv[1] if len(sys.argv) > 1 else os.path.join(TU, "..", "project", "ufo")
    # wspólne usWin* = obrys rodziny z poprzedniego budowania (wydanie.py liczy je w dwóch przebiegach)
    win = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (1000, 300)
    eksport(wy, win); print("UFO:", os.path.abspath(wy))
