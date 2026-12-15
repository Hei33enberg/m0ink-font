# -*- coding: utf-8 -*-
"""Krój m0.ink (D43.404) — jedno źródło: glify opisane osiami kresek na siatce (gramatyka: systemy/kroj/GRAMATYKA.md).

Uruchomienie:  python systemy/kroj/narzedzia/m0ink.py [ścieżka-planszy.html]
Wynik:         systemy/kroj/project/glify/*.svg   — każdy glif w wektorze na siatce 35 (pół kreski)
               systemy/kroj/project/fonts/<nazwa produktowa>-Regular.otf i .woff2 — CFF + COLR/CPAL (słońce ꥟) + kern
               systemy/kroj/project/glify.json    — spis: nazwa, znak, szerokość
               plansza HTML (opcjonalnie) — cały alfabet, pangramy, słowa marek, czerń i biel, duży i mały stopień
Wymaga: fontTools, skia-pathops (suma brył).
"""
import base64, json, math, os, re, sys
import pathops
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.colorLib.builder import buildCOLR, buildCPAL

TU = os.path.dirname(os.path.abspath(__file__))
KROJ = os.path.dirname(TU)
# nazwa rodziny w plikach PRODUKTOWYCH (project/fonts/*): z project/nazwy-produktowe.json (jest tylko w RADS, bo produkty grupy wołają te pliki
# po dotychczasowych nazwach); bez pliku — nazwa publiczna.
try: NAZ = json.load(open(os.path.join(KROJ, "project", "nazwy-produktowe.json"), encoding="utf-8"))["rodzina"]
except (OSError, KeyError, ValueError): NAZ = "M0 Ink"
NAZ_PLIK = NAZ.replace(" ", "")
RADS = os.path.dirname(os.path.dirname(KROJ))
OUT = os.path.join(KROJ, "project")

# ── siatka z logo (1 px logo = 4 j.) ─────────────────────────────────────────────────────────────
S = 70.0            # kreska
H = S / 2           # pół kreski = oś
D = H * math.sqrt(2)  # pół szerokości poziomej kreski 45°
BOK = 40            # pół odstępu (20 px logo między literami)
CAP, XH = 670, 395
UPM, ASC, DESC = 1000, 900, -250

# ── prymitywy ────────────────────────────────────────────────────────────────────────────────────
def _pole(p):
    return sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1] for i in range(len(p))) / 2

def _ccw(p):
    p = [(float(x), float(y)) for x, y in p]
    return p if _pole(p) > 0 else p[::-1]

class Glif:
    def __init__(self, nazwa, znak, W, wystaje=0):
        self.nazwa, self.znak, self.W, self.wystaje = nazwa, znak, W, wystaje
        self.bryly = []          # wielokąty (suma)
        self.puste = []          # otwory (słońce)

    def rect(self, x0, y0, x1, y1):
        self.bryly.append(_ccw([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])); return self

    def poly(self, pts):
        self.bryly.append(_ccw(pts)); return self

    def diag(self, a, b):
        """kreska 45° z cięciem poziomym na obu końcach (noga R)"""
        (x0, y0), (x1, y1) = a, b
        assert abs(abs(x1 - x0) - abs(y1 - y0)) < 1e-6, (self.nazwa, a, b)
        return self.poly([(x0 - D, y0), (x0 + D, y0), (x1 + D, y1), (x1 - D, y1)])

    def stroke(self, pts, closed=False):
        """oś kreski 0/45/90°, końce ucięte, złącza w ostry kąt (miter) jak w logo"""
        pts = [(float(x), float(y)) for x, y in pts]
        n = len(pts)
        segs = [(pts[i], pts[(i + 1) % n]) for i in range(n if closed else n - 1)]
        for (p, q) in segs:
            dx, dy = q[0] - p[0], q[1] - p[1]
            L = math.hypot(dx, dy)
            ang = round(math.degrees(math.atan2(dy, dx))) % 45
            assert ang == 0, (self.nazwa, p, q)          # gramatyka: tylko 0/45/90
            nx, ny = -dy / L * H, dx / L * H
            self.poly([(p[0] + nx, p[1] + ny), (q[0] + nx, q[1] + ny), (q[0] - nx, q[1] - ny), (p[0] - nx, p[1] - ny)])
        idx = range(n) if closed else range(1, n - 1)
        for i in idx:
            a, p, b = pts[i - 1], pts[i], pts[(i + 1) % n]
            d1 = _unit(p[0] - a[0], p[1] - a[1]); d2 = _unit(b[0] - p[0], b[1] - p[1])
            cr = d1[0] * d2[1] - d1[1] * d2[0]
            if abs(cr) < 1e-9: continue
            s = -1 if cr > 0 else 1                    # zewnętrzna strona zakrętu
            n1 = (-d1[1] * H * s, d1[0] * H * s); n2 = (-d2[1] * H * s, d2[0] * H * s)
            P1 = (p[0] + n1[0], p[1] + n1[1]); P2 = (p[0] + n2[0], p[1] + n2[1])
            m = _przeciecie(P1, d1, P2, d2)
            self.poly([p, P1, m, P2])
        return self

    def przesun(self, dx, dy):
        self.bryly = [[(x + dx, y + dy) for x, y in b] for b in self.bryly]; return self

def _unit(x, y):
    L = math.hypot(x, y); return (x / L, y / L)

def _przeciecie(p, d, q, e):
    den = d[0] * e[1] - d[1] * e[0]
    t = ((q[0] - p[0]) * e[1] - (q[1] - p[1]) * e[0]) / den
    return (p[0] + t * d[0], p[1] + t * d[1])

# ── glify ────────────────────────────────────────────────────────────────────────────────────────
G = {}
def g(nazwa, znak, W, wystaje=0):
    x = Glif(nazwa, znak, W, wystaje); G[nazwa] = x; return x

def ostry(gl, cx, base):     # kreska akcentu: 45°, 100 × 100
    return gl.diag((cx - 50, base), (cx + 50, base + 100))
def kropka(gl, cx, base):
    return gl.rect(cx - H, base, cx + H, base + S)
AKC_X, AKC_CAP = 485, 745     # podstawa akcentu nad x i nad wersalikiem

# Wersaliki
g("A", "A", 430).stroke([(35, 0), (35, 535), (135, 635), (295, 635), (395, 535), (395, 0)]).rect(0, 300, 430, 370)
g("B", "B", 430).stroke([(35, 35), (35, 635), (360, 635), (360, 335), (395, 335), (395, 35)], closed=True).rect(0, 300, 430, 370)
g("C", "C", 430).stroke([(430, 635), (135, 635), (35, 535), (35, 135), (135, 35), (430, 35)])
g("D", "D", 430).stroke([(35, 35), (35, 635), (295, 635), (395, 535), (395, 135), (295, 35)], closed=True)
g("E", "E", 395).rect(0, 0, 70, 670).rect(0, 600, 395, 670).rect(0, 0, 395, 70).rect(0, 300, 215, 370)
g("F", "F", 395).rect(0, 0, 70, 670).rect(0, 600, 395, 670).rect(0, 300, 215, 370)
g("G", "G", 430).stroke([(430, 635), (135, 635), (35, 535), (35, 135), (135, 35), (295, 35), (395, 135), (395, 370)]).rect(215, 300, 430, 370)
g("H", "H", 430).rect(0, 0, 70, 670).rect(360, 0, 430, 670).rect(0, 300, 430, 370)
g("I", "I", 250).rect(90, 0, 160, 670).rect(0, 600, 250, 670).rect(0, 0, 250, 70)
g("J", "J", 395).stroke([(35, 250), (35, 135), (135, 35), (260, 35), (360, 135), (360, 670)])
g("K", "K", 430).rect(0, 0, 70, 670).diag((35, 335), (370, 670)).diag((35, 335), (370, 0))
g("L", "L", 395).rect(0, 0, 70, 670).rect(0, 0, 395, 70)
g("M", "M", 670).rect(0, 600, 670, 670).rect(0, 0, 70, 670).rect(600, 0, 670, 670).rect(300, 300, 370, 670)
g("N", "N", 430).rect(0, 0, 70, 670).rect(360, 0, 430, 670).stroke([(35, 515), (395, 155)])
g("O", "O", 430).stroke([(135, 635), (295, 635), (395, 535), (395, 135), (295, 35), (135, 35), (35, 135), (35, 535)], closed=True)
g("P", "P", 430).rect(0, 0, 70, 670).stroke([(35, 635), (395, 635), (395, 335), (35, 335)])
g("Q", "Q", 430, wystaje=200).stroke([(135, 635), (295, 635), (395, 535), (395, 135), (295, 35), (135, 35), (35, 135), (35, 535)], closed=True).diag((265, 135), (520, -120))
g("R", "R", 430, wystaje=200).rect(0, 0, 70, 670).stroke([(35, 635), (395, 635), (395, 335), (35, 335)]).diag((35, 335), (490, -120))
g("S", "S", 395).stroke([(395, 635), (135, 635), (35, 535), (35, 435), (135, 335), (260, 335), (360, 235), (360, 135), (260, 35), (0, 35)])
g("T", "T", 430).rect(0, 600, 430, 670).rect(180, 0, 250, 670)
g("U", "U", 430).stroke([(35, 670), (35, 135), (135, 35), (295, 35), (395, 135), (395, 670)])
g("V", "V", 430).stroke([(35, 670), (35, 229.5), (215, 49.5), (395, 229.5), (395, 670)])
g("W", "W", 670).rect(0, 0, 670, 70).rect(0, 0, 70, 670).rect(600, 0, 670, 670).rect(300, 0, 370, 370)
g("X", "X", 430).stroke([(35, 670), (35, 515), (395, 155), (395, 0)]).stroke([(395, 670), (395, 515), (35, 155), (35, 0)])
g("Y", "Y", 430).stroke([(35, 670), (35, 515), (215, 335), (395, 515), (395, 670)]).rect(180, 0, 250, 335)
g("Z", "Z", 430).stroke([(0, 635), (395, 635), (395, 515), (35, 155), (35, 35), (430, 35)])

# Minuskuły (proste kąty jak m i s)
def skrz(gl, x0=35, x1=360):   # kwadrat x
    return gl.stroke([(x0, 35), (x0, 360), (x1, 360), (x1, 35)], closed=True)
g("a", "a", 395).stroke([(0, 360), (360, 360), (360, 0)]).stroke([(360, 197.5), (35, 197.5), (35, 35), (360, 35)])
skrz(g("b", "b", 395).rect(0, 0, 70, 670))
g("c", "c", 395).stroke([(395, 360), (35, 360), (35, 35), (395, 35)])
skrz(g("d", "d", 395).rect(325, 0, 395, 670))
g("e", "e", 395).stroke([(395, 35), (35, 35), (35, 360), (360, 360), (360, 197.5), (35, 197.5)])
g("f", "f", 290).stroke([(105, 0), (105, 635), (290, 635)]).rect(0, 325, 250, 395)
g("g", "g", 395).stroke([(360, 35), (35, 35), (35, 360), (360, 360), (360, -145), (0, -145)])
g("h", "h", 395).rect(0, 0, 70, 670).stroke([(35, 360), (360, 360), (360, 0)])
g("i", "i", 70).rect(0, 0, 70, 395); kropka(G["i"], 35, AKC_X)
g("j", "j", 250).stroke([(215, 395), (215, -145), (0, -145)]); kropka(G["j"], 215, AKC_X)
g("k", "k", 285).rect(0, 0, 70, 670).diag((35, 197.5), (232.5, 395)).diag((35, 197.5), (232.5, 0))
g("l", "l", 180).stroke([(35, 670), (35, 35), (180, 35)])
g("m", "m", 670).rect(0, 325, 670, 395).rect(0, 0, 70, 395).rect(600, 0, 670, 395).rect(300, 180, 370, 395)
g("n", "n", 395).stroke([(35, 0), (35, 360), (360, 360), (360, 0)])
skrz(g("o", "o", 395))
skrz(g("p", "p", 395).rect(0, -180, 70, 395))
skrz(g("q", "q", 395).rect(325, -180, 395, 395))
g("r", "r", 290).stroke([(35, 0), (35, 360), (290, 360)])
g("s", "s", 395).rect(0, 325, 395, 395).rect(0, 162.5, 70, 395).rect(0, 162.5, 395, 232.5).rect(325, 0, 395, 232.5).rect(0, 0, 395, 70)
g("t", "t", 290).rect(110, 0, 180, 670).rect(0, 325, 290, 395)
g("t.ss01", "", 290).rect(110, -180, 180, 670).rect(0, 325, 290, 395)      # t = antena dipolowa: maszt pod linię jak † (D43.405)
g("u", "u", 395).stroke([(35, 395), (35, 35), (360, 35), (360, 395)])
g("v", "v", 395).stroke([(35, 395), (35, 212), (197.5, 49.5), (360, 212), (360, 395)])
g("w", "w", 670).rect(0, 0, 670, 70).rect(0, 0, 70, 395).rect(600, 0, 670, 395).rect(300, 0, 370, 215)
g("x", "x", 395).stroke([(35, 395), (35, 360), (360, 35), (360, 0)]).stroke([(360, 395), (360, 360), (35, 35), (35, 0)])
g("y", "y", 395).stroke([(35, 395), (35, 35), (360, 35)]).stroke([(360, 395), (360, -145), (0, -145)])
g("z", "z", 395).stroke([(0, 360), (360, 360), (35, 35), (395, 35)])

# Cyfry (tabelaryczne, 395)
OKT = [(135, 635), (260, 635), (360, 535), (360, 135), (260, 35), (135, 35), (35, 135), (35, 535)]
g("zero", "0", 395).stroke(OKT, closed=True).stroke([(127.5, 265), (267.5, 405)])
g("one", "1", 395).rect(162.5, 0, 232.5, 670).stroke([(77.5, 515), (187.5, 625)])
g("two", "2", 395).stroke([(0, 635), (360, 635), (360, 335), (35, 335), (35, 35), (395, 35)])
g("three", "3", 395).rect(0, 600, 395, 670).rect(325, 0, 395, 670).rect(0, 0, 395, 70).rect(180, 300, 395, 370)
g("four", "4", 395).rect(0, 300, 70, 670).rect(0, 300, 395, 370).rect(255, 0, 325, 670)
g("five", "5", 395).stroke([(395, 635), (35, 635), (35, 335), (360, 335), (360, 35), (0, 35)])
g("six", "6", 395).stroke([(395, 635), (135, 635), (35, 535), (35, 135), (135, 35), (260, 35), (360, 135), (360, 235), (260, 335), (35, 335)])
g("seven", "7", 395).stroke([(0, 635), (360, 635), (360, 495), (197.5, 332.5), (197.5, 0)])
g("eight", "8", 395).stroke([(135, 635), (260, 635), (360, 535), (360, 435), (260, 335), (135, 335), (35, 435), (35, 535)], closed=True) \
    .stroke([(135, 335), (260, 335), (360, 235), (360, 135), (260, 35), (135, 35), (35, 135), (35, 235)], closed=True)
g("nine", "9", 395).stroke([(0, 35), (260, 35), (360, 135), (360, 535), (260, 635), (135, 635), (35, 535), (35, 435), (135, 335), (360, 335)])

# Polskie
def z_akcentem(baza, nazwa, znak, akc, cap):
    b = G[baza]; x = g(nazwa, znak, b.W, b.wystaje); x.bryly = [list(p) for p in b.bryly]
    (ostry if akc == "ostry" else kropka)(x, b.W / 2, AKC_CAP if cap else AKC_X); return x
for baza, nazwa, znak in [("C", "Cacute", "Ć"), ("N", "Nacute", "Ń"), ("O", "Oacute", "Ó"), ("S", "Sacute", "Ś"), ("Z", "Zacute", "Ź")]:
    z_akcentem(baza, nazwa, znak, "ostry", True)
z_akcentem("Z", "Zdotaccent", "Ż", "kropka", True)
for baza, nazwa, znak in [("c", "cacute", "ć"), ("n", "nacute", "ń"), ("o", "oacute", "ó"), ("s", "sacute", "ś"), ("z", "zacute", "ź")]:
    z_akcentem(baza, nazwa, znak, "ostry", False)
z_akcentem("z", "zdotaccent", "ż", "kropka", False)
def ogonek(baza, nazwa, znak, xs):
    b = G[baza]; x = g(nazwa, znak, b.W, 200); x.bryly = [list(p) for p in b.bryly]
    x.stroke([(xs, 70), (xs, -145), (xs + 105, -145)]); return x
ogonek("A", "Aogonek", "Ą", 395); ogonek("a", "aogonek", "ą", 360)
ogonek("E", "Eogonek", "Ę", 360); ogonek("e", "eogonek", "ę", 360)
g("Lslash", "Ł", 430).stroke([(105, 670), (105, 35), (430, 35)]).stroke([(30, 280), (180, 430)])
g("lslash", "ł", 250).stroke([(105, 670), (105, 35), (250, 35)]).stroke([(30, 300), (180, 450)])

# Interpunkcja i znaki
def przecinek(gl, dx=0, dy=0):
    return gl.stroke([(70 + dx, 70 + dy), (70 + dx, 0 + dy), (0 + dx, -70 + dy)])
g("period", ".", 70).rect(0, 0, 70, 70)
przecinek(g("comma", ",", 105))
g("colon", ":", 70).rect(0, 0, 70, 70).rect(0, 325, 70, 395)
przecinek(g("semicolon", ";", 105)).rect(35, 325, 105, 395)
g("exclam", "!", 70).rect(0, 170, 70, 670).rect(0, 0, 70, 70)
g("question", "?", 395).stroke([(0, 635), (360, 635), (360, 335), (197.5, 335), (197.5, 170)]).rect(162.5, 0, 232.5, 70)
g("hyphen", "-", 250).rect(0, 162.5, 250, 232.5)
g("endash", "–", 500).rect(0, 162.5, 500, 232.5)
g("parenleft", "(", 215).stroke([(215, 705), (135, 705), (35, 605), (35, -45), (135, -145), (215, -145)])
g("parenright", ")", 215).stroke([(0, 705), (80, 705), (180, 605), (180, -45), (80, -145), (0, -145)])
g("slash", "/", 430).stroke([(35, 0), (35, 155), (395, 515), (395, 670)])
g("at", "@", 600).stroke([(480, -45), (35, -45), (35, 635), (565, 635), (565, 150), (185, 150), (185, 450), (415, 450), (415, 150)])
g("numbersign", "#", 570).rect(130, 0, 200, 670).rect(370, 0, 440, 670).rect(0, 170, 570, 240).rect(0, 430, 570, 500)
g("ampersand", "&", 430).stroke([(35, 335), (35, 635), (250, 635), (250, 335)], closed=True) \
    .stroke([(35, 335), (35, 35), (300, 35)]).diag((35, 335), (370, 0)).rect(150, 165, 430, 235)
g("plus", "+", 395).rect(0, 162.5, 395, 232.5).rect(162.5, 0, 232.5, 395)
g("equal", "=", 395).rect(0, 75, 395, 145).rect(0, 250, 395, 320)
g("percent", "%", 430).stroke([(35, 0), (35, 155), (395, 515), (395, 670)]) \
    .stroke([(35, 635), (175, 635), (175, 495), (35, 495)], closed=True).stroke([(255, 175), (395, 175), (395, 35), (255, 35)], closed=True)
przecinek(przecinek(g("quotedblbase", "„", 245)), 140)
przecinek(przecinek(g("quotedblright", "”", 245), 0, 600), 140, 600)
g("quotesingle", "'", 70).rect(0, 490, 70, 670)
g("quotedbl", '"', 210).rect(0, 490, 70, 670).rect(140, 490, 210, 670)
g("dagger", "†", 550).rect(240, -180, 310, 730).rect(0, 300, 550, 370)     # † z logo 1:1
g("space", " ", 200)

# ══ PIĘTRO 1 (D43.417): pełna łacina naszych języków, cyrylica ru/uk/mn, waluty i typografia ═════════════════════
# Wszystko w tej samej gramatyce (kreska 70, 0/45/90°). Akcenty: podstawa 485 nad x, 745 nad wersalikiem.
def u(cp): return f"uni{cp:04X}"
ALIASY = {}            # kod → glif o identycznym rysunku (cyrylica А В Е К М Н О Р С Т Х І Ү а е о р с у х і м п)

ZNAKI_AKC = {          # pół szerokości znaku akcentu (do poszerzenia wąskich liter)
    "ostry": 100, "grawis": 100, "daszek": 150, "dierezis": 105, "tylda": 130, "breve": 140, "makron": 105, "kropka": 35,
    "pierscien": 105, "karon": 150, "podwojny": 190, "przecinek_dol": 70, "przecinek_gora": 70}

def znak_akc(gl, rodzaj, cx, b):
    if rodzaj == "ostry": gl.diag((cx - 50, b), (cx + 50, b + 100))
    elif rodzaj == "grawis": gl.diag((cx + 50, b), (cx - 50, b + 100))
    elif rodzaj == "daszek": gl.diag((cx - 100, b), (cx, b + 100)).diag((cx + 100, b), (cx, b + 100))
    elif rodzaj == "dierezis": gl.rect(cx - 105, b, cx - 35, b + 70).rect(cx + 35, b, cx + 105, b + 70)
    elif rodzaj == "tylda": gl.stroke([(cx - 105, b + 35), (cx - 35, b + 105), (cx + 35, b + 35), (cx + 105, b + 105)])
    elif rodzaj == "breve": gl.stroke([(cx - 105, b + 120), (cx - 105, b + 35), (cx + 105, b + 35), (cx + 105, b + 120)])
    elif rodzaj == "makron": gl.rect(cx - 105, b + 15, cx + 105, b + 85)
    elif rodzaj == "kropka": gl.rect(cx - 35, b, cx + 35, b + 70)
    elif rodzaj == "cedilla": gl.stroke([(cx, 35), (cx, -145), (cx - 105, -145)])
    # GF Latin Core (15.12): te same kreski — kółko = kwadratowa obręcz jak °, karon = odwrócony daszek,
    # podwójny ostry = dwa ostre, przecinek pod literą = przecinek z „,” opuszczony pod linię, przecinek nad = odwrócony „‘”
    elif rodzaj == "pierscien": gl.stroke([(cx - 70, b + 35), (cx - 70, b + 175), (cx + 70, b + 175), (cx + 70, b + 35)], closed=True)
    elif rodzaj == "karon": gl.diag((cx - 100, b + 100), (cx, b)).diag((cx + 100, b + 100), (cx, b))
    elif rodzaj == "podwojny": gl.diag((cx - 140, b), (cx - 40, b + 100)).diag((cx + 40, b), (cx + 140, b + 100))
    elif rodzaj == "przecinek_dol": gl.stroke([(cx, -70), (cx, -140), (cx - 70, -210)])
    elif rodzaj == "przecinek_gora": gl.stroke([(cx, b + 140), (cx, b + 70), (cx + 70, b)])
    else: raise ValueError(rodzaj)

def akc(baza, cp, rodzaj, nazwa=None, podstawa=None):
    b = G[baza]
    hw = ZNAKI_AKC.get(rodzaj, 0)
    W = max(b.W, 2 * hw); dx = (W - b.W) / 2
    x = g(nazwa or u(cp), chr(cp), W, b.wystaje)
    x.bryly = [[(px + dx, py) for px, py in p] for p in b.bryly]
    cap = b.znak.isupper() or b.znak in "ΙI"
    znak_akc(x, rodzaj, W / 2, podstawa if podstawa is not None else (AKC_CAP if cap else AKC_X))
    return x

def kopia(baza, nazwa, znak, W=None, dx=0, wystaje=None):
    b = G[baza]; x = g(nazwa, znak, W or b.W, b.wystaje if wystaje is None else wystaje)
    x.bryly = [[(px + dx, py) for px, py in p] for p in b.bryly]; return x

def lustro(baza, nazwa, znak, os_y=None):
    """odbicie w poziomie (os_y=None) albo obrót o 180° wokół (W/2, os_y/2)"""
    b = G[baza]; x = g(nazwa, znak, b.W)
    if os_y is None: x.bryly = [_ccw([(b.W - px, py) for px, py in p]) for p in b.bryly]
    else: x.bryly = [[(b.W - px, os_y - py) for px, py in p] for p in b.bryly]
    return x

g("dotlessi", "ı", 70).rect(0, 0, 70, 395)

# Łacina z akcentami (de es fr it pt tr ha id ms sw + ā)
for baza, rodzaj, kody in [
    ("A", "grawis", 0xC0), ("A", "ostry", 0xC1), ("A", "daszek", 0xC2), ("A", "tylda", 0xC3), ("A", "dierezis", 0xC4), ("A", "makron", 0x100),
    ("E", "grawis", 0xC8), ("E", "ostry", 0xC9), ("E", "daszek", 0xCA), ("E", "dierezis", 0xCB),
    ("I", "grawis", 0xCC), ("I", "ostry", 0xCD), ("I", "daszek", 0xCE), ("I", "dierezis", 0xCF), ("I", "kropka", 0x130),
    ("N", "tylda", 0xD1), ("O", "grawis", 0xD2), ("O", "daszek", 0xD4), ("O", "tylda", 0xD5), ("O", "dierezis", 0xD6),
    ("U", "grawis", 0xD9), ("U", "ostry", 0xDA), ("U", "daszek", 0xDB), ("U", "dierezis", 0xDC), ("Y", "dierezis", 0x178),
    ("G", "breve", 0x11E),
    ("a", "grawis", 0xE0), ("a", "ostry", 0xE1), ("a", "daszek", 0xE2), ("a", "tylda", 0xE3), ("a", "dierezis", 0xE4), ("a", "makron", 0x101),
    ("e", "grawis", 0xE8), ("e", "ostry", 0xE9), ("e", "daszek", 0xEA), ("e", "dierezis", 0xEB),
    ("dotlessi", "grawis", 0xEC), ("dotlessi", "ostry", 0xED), ("dotlessi", "daszek", 0xEE), ("dotlessi", "dierezis", 0xEF),
    ("n", "tylda", 0xF1), ("o", "grawis", 0xF2), ("o", "daszek", 0xF4), ("o", "tylda", 0xF5), ("o", "dierezis", 0xF6),
    ("u", "grawis", 0xF9), ("u", "ostry", 0xFA), ("u", "daszek", 0xFB), ("u", "dierezis", 0xFC), ("y", "dierezis", 0xFF),
    ("g", "breve", 0x11F)]:
    akc(baza, kody, rodzaj)
for baza, cp in [("C", 0xC7), ("c", 0xE7), ("S", 0x15E), ("s", 0x15F)]:
    x = kopia(baza, u(cp), chr(cp), wystaje=0); znak_akc(x, "cedilla", G[baza].W / 2, 0)

g(u(0xC6), "Æ", 600).stroke([(35, 0), (35, 535), (135, 635), (600, 635)]).rect(300, 0, 370, 670).rect(0, 300, 515, 370).rect(300, 0, 600, 70)
g(u(0xE6), "æ", 670).rect(0, 325, 670, 395).stroke([(335, 197.5), (35, 197.5), (35, 35), (335, 35)]).rect(300, 0, 370, 395) \
    .stroke([(335, 197.5), (635, 197.5), (635, 360)]).rect(335, 0, 670, 70)
g(u(0x152), "Œ", 600).stroke([(600, 635), (135, 635), (35, 535), (35, 135), (135, 35), (600, 35)]).rect(300, 0, 370, 670).rect(300, 300, 515, 370)
g(u(0x153), "œ", 670).stroke([(35, 35), (35, 360), (335, 360), (335, 35)], closed=True) \
    .stroke([(335, 360), (635, 360), (635, 197.5), (335, 197.5)]).rect(335, 0, 670, 70)
g(u(0xDF), "ß", 395).stroke([(35, 0), (35, 635), (290, 635), (290, 430), (360, 360), (360, 35), (180, 35)])

# Hausa: haczyki = przedłużona belka u góry pnia (jak hak f)
kopia("B", u(0x181), "Ɓ", W=535, dx=105).stroke([(140, 635), (35, 635), (35, 500)])
kopia("D", u(0x18A), "Ɗ", W=535, dx=105).stroke([(140, 635), (35, 635), (35, 500)])
kopia("K", u(0x198), "Ƙ").rect(0, 600, 175, 670)
kopia("Y", u(0x1B3), "Ƴ", W=500).rect(360, 600, 500, 670)
kopia("b", u(0x253), "ɓ").rect(0, 600, 175, 670)
kopia("d", u(0x257), "ɗ", W=500).rect(325, 600, 500, 670)

# Ø ø (de: znak średniej „Ø”, da/no) — O / o przecięte ukośnikiem 45° z glifu „/” (te same osie, bez nowej formy)
kopia("O", u(0xD8), "Ø").stroke([(35, 0), (35, 155), (395, 515), (395, 670)])
kopia("o", u(0xF8), "ø").diag((35, 35), (360, 360))
kopia("k", u(0x199), "ƙ").rect(0, 600, 175, 670)
kopia("y", u(0x1B4), "ƴ", W=500).rect(325, 325, 500, 395)

# Cudzysłowy i apostrofy (przecinek z logo-gramatyki, podniesiony albo obrócony)
przecinek(g(u(0x2019), "’", 105), 0, 600)
przecinek(g(u(0x2BC), "ʼ", 105), 0, 600)
g(u(0x2018), "‘", 105).stroke([(35, 530), (35, 600), (105, 670)])
g(u(0x201C), "“", 245).stroke([(35, 530), (35, 600), (105, 670)]).stroke([(175, 530), (175, 600), (245, 670)])

# ASCII, którego jeszcze nie było
kopia("S", "dollar", "$").rect(162.5, -70, 232.5, 740)
g("asterisk", "*", 360).rect(145, 360, 215, 670).stroke([(70, 405), (290, 625)]).stroke([(70, 625), (290, 405)])
g("less", "<", 245).stroke([(210, 360), (47.5, 197.5), (210, 35)])
g("greater", ">", 245).stroke([(35, 360), (197.5, 197.5), (35, 35)])
g("bracketleft", "[", 215).stroke([(215, 705), (35, 705), (35, -145), (215, -145)])
g("bracketright", "]", 215).stroke([(0, 705), (180, 705), (180, -145), (0, -145)])
g("braceleft", "{", 215).stroke([(215, 705), (105, 705), (105, 350), (35, 280), (105, 210), (105, -145), (215, -145)])
g("braceright", "}", 215).stroke([(0, 705), (110, 705), (110, 350), (180, 280), (110, 210), (110, -145), (0, -145)])
g("bar", "|", 70).rect(0, -180, 70, 740)
g("underscore", "_", 430).rect(0, -140, 430, -70)
g("grave", "`", 200).diag((150, 570), (50, 670))
g("asciitilde", "~", 280).stroke([(35, 162.5), (105, 232.5), (175, 162.5), (245, 232.5)])
g("asciicircum", "^", 300).diag((50, 470), (150, 570)).diag((250, 470), (150, 570))
g("backslash", "\\", 430).stroke([(395, 0), (395, 155), (35, 515), (35, 670)])

# Typografia i znaki
g("section", "§", 395).stroke([(395, 635), (35, 635), (35, 455)]).stroke([(35, 455), (360, 455), (360, 215), (35, 215)], closed=True) \
    .stroke([(360, 215), (360, 35), (0, 35)])
g("periodcentered", "·", 70).rect(0, 162.5, 70, 232.5)
g("multiply", "×", 360).stroke([(35, 52.5), (325, 342.5)]).stroke([(35, 342.5), (325, 52.5)])
g("emdash", "—", 750).rect(0, 162.5, 750, 232.5)
g("ellipsis", "…", 350).rect(0, 0, 70, 70).rect(140, 0, 210, 70).rect(280, 0, 350, 70)
g("bullet", "•", 140).rect(0, 127.5, 140, 267.5)
g("exclamdown", "¡", 70).rect(0, -180, 70, 320).rect(0, 420, 70, 490)
lustro("question", "questiondown", "¿", os_y=490)
g(u(0x2039), "‹", 210).stroke([(175, 335), (47.5, 207.5), (175, 80)])
g(u(0x203A), "›", 210).stroke([(35, 335), (162.5, 207.5), (35, 80)])
g("guillemotleft", "«", 350).stroke([(175, 335), (47.5, 207.5), (175, 80)]).stroke([(315, 335), (187.5, 207.5), (315, 80)])
g("guillemotright", "»", 350).stroke([(35, 335), (162.5, 207.5), (35, 80)]).stroke([(175, 335), (302.5, 207.5), (175, 80)])
g("arrowright", "→", 500).rect(0, 162.5, 465, 232.5).stroke([(315, 347.5), (465, 197.5), (315, 47.5)])
g("arrowleft", "←", 500).rect(35, 162.5, 500, 232.5).stroke([(185, 347.5), (35, 197.5), (185, 47.5)])
g("arrowboth", "↔", 700).rect(35, 162.5, 665, 232.5).stroke([(185, 347.5), (35, 197.5), (185, 47.5)]).stroke([(515, 347.5), (665, 197.5), (515, 47.5)])
g("arrowup", "↑", 395).rect(162.5, 0, 232.5, 635).stroke([(47.5, 485), (197.5, 635), (347.5, 485)])
g("arrowdown", "↓", 395).rect(162.5, 35, 232.5, 670).stroke([(47.5, 185), (197.5, 35), (347.5, 185)])
g(u(0x2206), "∆", 600).rect(0, 0, 600, 70).diag((50, 0), (300, 250)).diag((550, 0), (300, 250))
g("infinity", "∞", 600).stroke([(35, 95), (35, 300), (300, 300), (300, 95)], closed=True).stroke([(300, 95), (300, 300), (565, 300), (565, 95)], closed=True)
g("approxequal", "≈", 280).stroke([(35, 75), (105, 145), (175, 75), (245, 145)]).stroke([(35, 250), (105, 320), (175, 250), (245, 320)])
g("greaterequal", "≥", 245).stroke([(35, 430), (197.5, 267.5), (35, 105)]).rect(0, 0, 245, 70)
g("lessequal", "≤", 245).stroke([(210, 430), (47.5, 267.5), (210, 105)]).rect(0, 0, 245, 70)
g(u(0x22EE), "⋮", 70).rect(0, 0, 70, 70).rect(0, 162.5, 70, 232.5).rect(0, 325, 70, 395)
ogn = g(u(0x328), "̨", 0, wystaje=0); ogn.znak_laczacy = True
ogn.stroke([(-75, 70), (-75, -145), (30, -145)])
# akcent łączący U+0301 (uk: akcent wyrazowy „Со́нар”) — ten sam „ostry” co w ó, nad środkiem minuskuły
ostr = g(u(0x301), "́", 0, wystaje=0); ostr.znak_laczacy = True
znak_akc(ostr, "ostry", -197.5, AKC_X)

# Waluty
g("Euro", "€", 500).stroke([(500, 635), (205, 635), (105, 535), (105, 135), (205, 35), (500, 35)]).rect(0, 230, 330, 300).rect(0, 370, 330, 440)
g("sterling", "£", 430).stroke([(430, 635), (205, 635), (105, 535), (105, 35)]).rect(0, 0, 430, 70).rect(0, 300, 300, 370)
kopia("Y", "yen", "¥").rect(70, 130, 360, 200).rect(70, 250, 360, 320)
g(u(0x20BD), "₽", 430).rect(70, 0, 140, 670).stroke([(105, 635), (395, 635), (395, 335), (0, 335)]).rect(0, 130, 300, 200)
g(u(0x20B4), "₴", 430).stroke([(0, 635), (260, 635), (360, 535), (360, 435), (260, 335), (135, 335), (35, 235), (35, 135), (135, 35), (430, 35)]) \
    .rect(0, 195, 430, 265).rect(0, 405, 430, 475)
g(u(0x20B9), "₹", 395).rect(0, 600, 395, 670).rect(0, 430, 395, 500).stroke([(250, 635), (250, 335), (35, 335)]).diag((35, 335), (370, 0))
kopia("N", u(0x2116), "№", W=740).stroke([(535, 400), (535, 635), (705, 635), (705, 400)], closed=True).rect(500, 230, 740, 300)

# Cyrylica — wersaliki
OKT430 = [(135, 635), (295, 635), (395, 535), (395, 135), (295, 35), (135, 35), (35, 135), (35, 535)]
g(u(0x411), "Б", 395).stroke([(395, 635), (35, 635), (35, 35), (360, 35), (360, 335), (35, 335)])
g(u(0x413), "Г", 395).stroke([(35, 0), (35, 635), (395, 635)])
g(u(0x414), "Д", 430).rect(0, 0, 430, 70).rect(0, -120, 70, 70).rect(360, -120, 430, 70).rect(70, 0, 140, 670).rect(290, 0, 360, 670).rect(70, 600, 360, 670)
g(u(0x416), "Ж", 770).rect(350, 0, 420, 670).diag((385, 335), (720, 670)).diag((385, 335), (720, 0)).diag((385, 335), (50, 670)).diag((385, 335), (50, 0))
g(u(0x417), "З", 395).stroke([(0, 635), (260, 635), (360, 535), (360, 435), (260, 335), (145, 335)]).stroke([(260, 335), (360, 235), (360, 135), (260, 35), (0, 35)])
g(u(0x418), "И", 430).rect(0, 0, 70, 670).rect(360, 0, 430, 670).stroke([(35, 155), (395, 515)])
akc(u(0x418), 0x419, "breve")
g(u(0x41B), "Л", 430).stroke([(0, 35), (105, 35), (105, 635), (395, 635), (395, 0)])
g(u(0x41F), "П", 430).stroke([(35, 0), (35, 635), (395, 635), (395, 0)])
g(u(0x423), "У", 430).stroke([(35, 670), (35, 335), (395, 335)]).stroke([(395, 670), (395, 35), (70, 35)])
g(u(0x424), "Ф", 600).rect(265, 0, 335, 670).stroke([(135, 535), (465, 535), (565, 435), (565, 270), (465, 170), (135, 170), (35, 270), (35, 435)], closed=True)
g(u(0x426), "Ц", 430).stroke([(35, 670), (35, 35), (430, 35)]).rect(325, 0, 395, 670).rect(360, -120, 430, 70)
g(u(0x427), "Ч", 430).stroke([(35, 670), (35, 335), (395, 335)]).rect(360, 0, 430, 670)
g(u(0x428), "Ш", 670).rect(0, 0, 70, 670).rect(300, 0, 370, 670).rect(600, 0, 670, 670).rect(0, 0, 670, 70)
kopia(u(0x428), u(0x429), "Щ", W=740).rect(0, 0, 740, 70).rect(670, -120, 740, 70)
g(u(0x42A), "Ъ", 430).stroke([(0, 635), (105, 635), (105, 35), (395, 35), (395, 335), (105, 335)])
g(u(0x42B), "Ы", 600).stroke([(35, 670), (35, 35), (325, 35), (325, 335), (35, 335)]).rect(530, 0, 600, 670)
g(u(0x42C), "Ь", 395).stroke([(35, 670), (35, 35), (360, 35), (360, 335), (35, 335)])
g(u(0x42D), "Э", 430).stroke([(0, 635), (295, 635), (395, 535), (395, 135), (295, 35), (0, 35)]).rect(140, 300, 430, 370)
g(u(0x42E), "Ю", 740).rect(0, 0, 70, 670).rect(0, 300, 310, 370).stroke([(x + 310, y) for x, y in OKT430], closed=True)
g(u(0x42F), "Я", 430).rect(360, 0, 430, 670).stroke([(395, 635), (35, 635), (35, 335), (395, 335)]).diag((395, 335), (60, 0))
kopia("C", u(0x404), "Є").rect(0, 300, 300, 370)
g(u(0x490), "Ґ", 395).stroke([(35, 0), (35, 635), (360, 635), (360, 790)])
kopia("O", u(0x4E8), "Ө").rect(0, 300, 430, 370)
# Cyrylica — minuskuły (wersaliki na wysokości x, jak m i s z logo)
g(u(0x431), "б", 395).stroke([(395, 635), (35, 635), (35, 35), (360, 35), (360, 360), (35, 360)])
g(u(0x432), "в", 395).stroke([(35, 35), (35, 360), (325, 360), (325, 197.5), (360, 197.5), (360, 35)], closed=True).rect(0, 162.5, 395, 232.5)
g(u(0x433), "г", 325).stroke([(35, 0), (35, 360), (325, 360)])
g(u(0x434), "д", 430).rect(0, 0, 430, 70).rect(0, -180, 70, 70).rect(360, -180, 430, 70).rect(70, 0, 140, 395).rect(290, 0, 360, 395).rect(70, 325, 360, 395)
g(u(0x436), "ж", 500).rect(215, 0, 285, 395).diag((250, 197.5), (447.5, 395)).diag((250, 197.5), (447.5, 0)).diag((250, 197.5), (52.5, 395)).diag((250, 197.5), (52.5, 0))
g(u(0x437), "з", 395).rect(0, 325, 395, 395).rect(325, 0, 395, 395).rect(0, 0, 395, 70).rect(180, 162.5, 395, 232.5)
g(u(0x438), "и", 395).rect(0, 0, 70, 395).rect(325, 0, 395, 395).stroke([(35, 35), (360, 360)])
akc(u(0x438), 0x439, "breve")
g(u(0x43A), "к", 285).rect(0, 0, 70, 395).diag((35, 197.5), (232.5, 395)).diag((35, 197.5), (232.5, 0))
g(u(0x43B), "л", 395).stroke([(0, 35), (105, 35), (105, 360), (360, 360), (360, 0)])
g(u(0x43D), "н", 395).rect(0, 0, 70, 395).rect(325, 0, 395, 395).rect(0, 162.5, 395, 232.5)
g(u(0x442), "т", 395).rect(0, 325, 395, 395).rect(162.5, 0, 232.5, 395)
g(u(0x444), "ф", 600).stroke([(35, 35), (35, 360), (565, 360), (565, 35)], closed=True).rect(265, -180, 335, 670)
g(u(0x446), "ц", 430).stroke([(35, 395), (35, 35), (430, 35)]).rect(325, 0, 395, 395).rect(360, -180, 430, 70)
g(u(0x447), "ч", 395).stroke([(35, 395), (35, 197.5), (360, 197.5)]).rect(325, 0, 395, 395)
g(u(0x448), "ш", 670).rect(0, 0, 70, 395).rect(300, 0, 370, 395).rect(600, 0, 670, 395).rect(0, 0, 670, 70)
kopia(u(0x448), u(0x449), "щ", W=740).rect(0, 0, 740, 70).rect(670, -180, 740, 70)
g(u(0x44A), "ъ", 430).stroke([(0, 360), (105, 360), (105, 35), (395, 35), (395, 197.5), (105, 197.5)])
g(u(0x44B), "ы", 600).stroke([(35, 395), (35, 35), (325, 35), (325, 197.5), (35, 197.5)]).rect(530, 0, 600, 395)
g(u(0x44C), "ь", 395).stroke([(35, 395), (35, 35), (360, 35), (360, 197.5), (35, 197.5)])
g(u(0x44D), "э", 395).stroke([(0, 360), (360, 360), (360, 35), (0, 35)]).rect(140, 162.5, 395, 232.5)
g(u(0x44E), "ю", 705).rect(0, 0, 70, 395).rect(0, 162.5, 310, 232.5).stroke([(345, 35), (345, 360), (670, 360), (670, 35)], closed=True)
g(u(0x44F), "я", 395).rect(325, 0, 395, 395).stroke([(360, 360), (35, 360), (35, 197.5), (360, 197.5)]).diag((360, 197.5), (162.5, 0))
kopia("c", u(0x454), "є").rect(0, 162.5, 250, 232.5)
g(u(0x491), "ґ", 325).stroke([(35, 0), (35, 360), (290, 360), (290, 520)])
kopia("o", u(0x4E9), "ө").rect(0, 162.5, 395, 232.5)
g(u(0x4AF), "ү", 395).stroke([(35, 395), (35, 300), (197.5, 137.5), (360, 300), (360, 395)]).rect(162.5, -180, 232.5, 170)
# te same rysunki co łacina (cmap wskazuje istniejący glif)
for cp, baza in [(0x410, "A"), (0x412, "B"), (0x415, "E"), (0x41A, "K"), (0x41C, "M"), (0x41D, "H"), (0x41E, "O"), (0x420, "P"),
                 (0x421, "C"), (0x422, "T"), (0x425, "X"), (0x406, "I"), (0x4AE, "Y"), (0x401, u(0xCB)), (0x407, u(0xCF)),
                 (0x430, "a"), (0x435, "e"), (0x43E, "o"), (0x440, "p"), (0x441, "c"), (0x443, "y"), (0x445, "x"), (0x456, "i"),
                 (0x43C, "m"), (0x43F, "n"), (0x451, u(0xEB)), (0x457, u(0xEF))]:
    ALIASY[cp] = baza

# ══ GF Latin Core (15.12.2026, wydanie publiczne OFL) — brakujące znaki w tej samej gramatyce ═══════════════════════
# Akcenty z tych samych kresek (znak_akc). Litery z wydłużeniem w górę (l) biorą akcent nad wersalikiem.
for baza, rodzaj, kody, pod in [
    ("A", "pierscien", 0xC5, None), ("a", "pierscien", 0xE5, None), ("U", "pierscien", 0x16E, None), ("u", "pierscien", 0x16F, None),
    ("Y", "ostry", 0xDD, None), ("y", "ostry", 0xFD, None), ("Y", "grawis", 0x1EF2, None), ("y", "grawis", 0x1EF3, None),
    ("Y", "daszek", 0x176, None), ("y", "daszek", 0x177, None),
    ("W", "grawis", 0x1E80, None), ("w", "grawis", 0x1E81, None), ("W", "ostry", 0x1E82, None), ("w", "ostry", 0x1E83, None),
    ("W", "dierezis", 0x1E84, None), ("w", "dierezis", 0x1E85, None), ("W", "daszek", 0x174, None), ("w", "daszek", 0x175, None),
    ("A", "breve", 0x102, None), ("a", "breve", 0x103, None),
    ("C", "kropka", 0x10A, None), ("c", "kropka", 0x10B, None), ("E", "kropka", 0x116, None), ("e", "kropka", 0x117, None),
    ("G", "kropka", 0x120, None), ("g", "kropka", 0x121, None),
    ("C", "karon", 0x10C, None), ("c", "karon", 0x10D, None), ("D", "karon", 0x10E, None), ("E", "karon", 0x11A, None),
    ("e", "karon", 0x11B, None), ("N", "karon", 0x147, None), ("n", "karon", 0x148, None), ("R", "karon", 0x158, None),
    ("r", "karon", 0x159, None), ("S", "karon", 0x160, None), ("s", "karon", 0x161, None), ("T", "karon", 0x164, None),
    ("Z", "karon", 0x17D, None), ("z", "karon", 0x17E, None),
    ("E", "makron", 0x112, None), ("e", "makron", 0x113, None), ("I", "makron", 0x12A, None), ("dotlessi", "makron", 0x12B, None),
    ("U", "makron", 0x16A, None), ("u", "makron", 0x16B, None),
    ("O", "podwojny", 0x150, None), ("o", "podwojny", 0x151, None), ("U", "podwojny", 0x170, None), ("u", "podwojny", 0x171, None),
    ("L", "ostry", 0x139, None), ("l", "ostry", 0x13A, AKC_CAP), ("R", "ostry", 0x154, None), ("r", "ostry", 0x155, None),
    ("G", "przecinek_dol", 0x122, None), ("g", "przecinek_gora", 0x123, None),
    ("K", "przecinek_dol", 0x136, None), ("k", "przecinek_dol", 0x137, None), ("L", "przecinek_dol", 0x13B, None),
    ("l", "przecinek_dol", 0x13C, None), ("N", "przecinek_dol", 0x145, None), ("n", "przecinek_dol", 0x146, None),
    ("S", "przecinek_dol", 0x218, None), ("s", "przecinek_dol", 0x219, None), ("T", "przecinek_dol", 0x21A, None),
    ("t", "przecinek_dol", 0x21B, None)]:
    akc(baza, kody, rodzaj, podstawa=pod)
# litery z wydłużeniem w górę: karon jako przecinek za pniem (ď ľ ť Ľ — jak w czeskim i słowackim)
for baza, cp, W, dx in [("d", 0x10F, 570, 465), ("l", 0x13E, 245, 140), ("t", 0x165, 355, 250), ("L", 0x13D, 395, 175)]:
    przecinek(kopia(baza, u(cp), chr(cp), W=W), dx, 600)
# ogonek pod pniem (Į į Ų ų) — ten sam hak co w Ą ą Ę ę
ogonek("I", u(0x12E), "Į", 125); ogonek("dotlessi", u(0x12F), "į", 35); kropka(G[u(0x12F)], 35, AKC_X)
ogonek("dotlessi", "uni012F.dotless", "", 35)        # į bez kropki pod akcentem (litewski: į̃ į́)
ogonek("U", u(0x172), "Ų", 295); ogonek("u", u(0x173), "ų", 360)
# kreska przez pień: Đ = Ð (ta sama bryła), đ, Ħ, ħ
kopia("D", u(0xD0), "Ð", W=500, dx=70).rect(0, 300, 250, 370)
kopia("d", u(0x111), "đ", W=470).rect(215, 530, 470, 600)
kopia("H", u(0x126), "Ħ", W=570, dx=70).rect(0, 480, 570, 550)
kopia("h", u(0x127), "ħ", W=465, dx=70).rect(0, 530, 280, 600)
skrz(g(u(0xF0), "ð", 470)).rect(325, 0, 395, 670).stroke([(255, 485), (465, 695)])
g(u(0xDE), "Þ", 430).rect(0, 0, 70, 670).stroke([(35, 535), (395, 535), (395, 170), (35, 170)])
skrz(g(u(0xFE), "þ", 395).rect(0, -180, 70, 670))
g(u(0x1E9E), "ẞ", 430).stroke([(35, 0), (35, 635), (395, 635), (230, 470), (395, 305), (395, 35), (180, 35)])
g(u(0x237), "ȷ", 250).stroke([(215, 395), (215, -145), (0, -145)])

# znaki i symbole
kopia("c", "cent", "¢").rect(162.5, -90, 232.5, 485)
g("copyright", "©", 670).stroke([(135, 635), (535, 635), (635, 535), (635, 135), (535, 35), (135, 35), (35, 135), (35, 535)], closed=True) \
    .stroke([(445, 460), (225, 460), (225, 210), (445, 210)])
g("registered", "®", 670).stroke([(135, 635), (535, 635), (635, 535), (635, 135), (535, 35), (135, 35), (35, 135), (35, 535)], closed=True) \
    .rect(190, 175, 260, 495).stroke([(225, 460), (445, 460), (445, 335), (225, 335)]).diag((225, 335), (385, 175))
g("trademark", "™", 670).rect(0, 600, 250, 670).rect(90, 335, 160, 670) \
    .rect(310, 600, 670, 670).rect(310, 335, 380, 670).rect(600, 335, 670, 670).rect(455, 490, 525, 670)
g("degree", "°", 240).stroke([(35, 465), (35, 635), (205, 635), (205, 465)], closed=True)
g("plusminus", "±", 395).rect(0, 232.5, 395, 302.5).rect(162.5, 105, 232.5, 430).rect(0, 0, 395, 70)
g("divide", "÷", 395).rect(0, 162.5, 395, 232.5).rect(162.5, 0, 232.5, 70).rect(162.5, 325, 232.5, 395)
g("minus", "−", 395).rect(0, 162.5, 395, 232.5)
g("paragraph", "¶", 395).rect(185, -120, 255, 670).rect(325, -120, 395, 670).stroke([(220, 635), (35, 635), (35, 335), (220, 335)])
g("ordfeminine", "ª", 250).stroke([(0, 635), (215, 635), (215, 335)]).stroke([(215, 502.5), (35, 502.5), (35, 370), (215, 370)]).rect(0, 200, 250, 270)
g("ordmasculine", "º", 250).stroke([(35, 370), (35, 635), (215, 635), (215, 370)], closed=True).rect(0, 200, 250, 270)

# akcenty samodzielne (z posuwem) i łączące (posuw 0, kotwica — feature mark)
for nazwa, cp, rodzaj in [("dieresis", 0xA8, "dierezis"), ("macron", 0xAF, "makron"), ("acute", 0xB4, "ostry"),
                          ("circumflex", 0x2C6, "daszek"), ("caron", 0x2C7, "karon"), ("breve", 0x2D8, "breve"),
                          ("dotaccent", 0x2D9, "kropka"), ("ring", 0x2DA, "pierscien"), ("tilde", 0x2DC, "tylda"),
                          ("hungarumlaut", 0x2DD, "podwojny")]:
    hw = ZNAKI_AKC[rodzaj] + (10 if rodzaj == "tylda" else 0)
    znak_akc(g(nazwa, chr(cp), 2 * hw), rodzaj, hw, AKC_X)
g("cedilla", "¸", 175).stroke([(140, 35), (140, -145), (35, -145)])
g("ogonek", "˛", 175).stroke([(35, 35), (35, -145), (140, -145)])
for cp, rodzaj in [(0x300, "grawis"), (0x302, "daszek"), (0x303, "tylda"), (0x304, "makron"), (0x306, "breve"), (0x307, "kropka"),
                   (0x308, "dierezis"), (0x30A, "pierscien"), (0x30B, "podwojny"), (0x30C, "karon"), (0x326, "przecinek_dol"),
                   (0x327, "cedilla")]:
    m = g(u(cp), chr(cp), 0, wystaje=0); m.znak_laczacy = True
    znak_akc(m, rodzaj, 0, AKC_X)
# kółko z kropek (U+25CC) — podkładka pod znaki łączące; 8 kwadratów 70 na obręczy 280, jak kropka i
kz = g(u(0x25CC), "◌", 395)
for x, y in [(35, 35), (162.5, 35), (290, 35), (290, 162.5), (290, 290), (162.5, 290), (35, 290), (35, 162.5)]:
    kz.rect(x, y, x + 70, y + 70)
# te same rysunki pod innym kodem
for cp, baza in [(0x110, u(0xD0)), (0x201A, "comma"), (0xA0, "space")]:
    ALIASY[cp] = baza

# ── kotwice znaków łączących (feature mark) ───────────────────────────────────────────────────────────────────────────
# kotwica znaku = punkt, w którym leży oś akcentu na podstawie; kotwica litery = środek bryły na tej samej podstawie
MARK_GORA = {u(cp): 0 for cp in (0x300, 0x302, 0x303, 0x304, 0x306, 0x307, 0x308, 0x30A, 0x30B, 0x30C)}
MARK_GORA[u(0x301)] = -197.5                    # akcent wyrazowy uk — narysowany wcześniej nad środkiem minuskuły
MARK_DOL = {u(0x326): 0, u(0x327): 0}
MARK_OGONEK = {u(0x328): -75}
WYDLUZONE = set("bdfhklt")                      # minuskuły z wydłużeniem w górę: akcent na wysokości wersalika

def MARK_FEA(dane, bold=False, d_bold=15):
    znaki = [n for n in list(MARK_GORA) + list(MARK_DOL) + list(MARK_OGONEK) if n in dane]
    if not znaki: return ""
    dx = d_bold if bold else 0
    litery = [(n, gl) for n, gl in G.items() if n in dane and gl.znak and (gl.znak.isalpha() or gl.znak == "\u25cc")
              and not getattr(gl, "znak_laczacy", False)]
    fea = ["markClass [%s] <anchor %d %d> @GORA;" % (n, round(x), AKC_X) for n, x in MARK_GORA.items() if n in dane]
    fea += ["markClass [%s] <anchor %d 0> @DOL;" % (n, round(x)) for n, x in MARK_DOL.items() if n in dane]
    fea += ["markClass [%s] <anchor %d 0> @OGONEK;" % (n, round(x)) for n, x in MARK_OGONEK.items() if n in dane]
    gora = [n for n in MARK_GORA if n in dane]
    if "dotlessi" in dane and u(0x237) in dane and gora:      # i, j, į tracą kropkę pod akcentem (soft dotted)
        dol = " ".join(n for n in list(MARK_DOL) + list(MARK_OGONEK) if n in dane)
        zr, cel = "i j uni012F", "dotlessi %s uni012F.dotless" % u(0x237)
        fea.append("feature ccmp { sub [%s]' [%s] by [%s]; sub [%s]' [%s] [%s] by [%s]; } ccmp;"
                   % (zr, " ".join(gora), cel, zr, dol, " ".join(gora), cel))
    fea.append("feature mark {")
    for n, gl in litery:
        cx = BOK + dx + gl.W / 2
        y = AKC_CAP if (gl.znak.isupper() or gl.znak in WYDLUZONE) else AKC_X
        fea.append("  pos base %s <anchor %d %d> mark @GORA <anchor %d 0> mark @DOL <anchor %d 0> mark @OGONEK;"
                   % (n, round(cx), y, round(cx), round(BOK + dx + gl.W - 35)))
    fea.append("} mark;")
    bazy = " ".join(n for n in dane if n not in znaki and n != ".notdef")
    fea.append("table GDEF { GlyphClassDef [%s], , [%s], ; } GDEF;" % (bazy, " ".join(znaki)))
    return "\n" + "\n".join(fea) + "\n"

# ── matryca punktowa: trójnogi w osi (zrzut Króla 07.12, D43.417) ─────────────────────────────────────────────────────
# m M w W ш Ш щ Щ mają z logo bryłę 670 i nogi na osiach 35 · 335 · 635. Kolumny kropek leżą na 35 + 70 k, więc 670 daje
# PARZYSTE 10 kolumn: prawa noga ucieka na 665, środkowa na 315 — środkowa noga nie leży w osi (światła 3 | 4 kropki).
# W odmianie Punkt te glify dostają bryłę 630 = NIEPARZYSTE 9 kolumn (35 · 315 · 595), oś 315, światła 3 | 3.
# Każde światło węższe o 20; nogi i belki te same. wersja surowa zostaje 1:1 z logo — tam m jest symetryczne (oś 335).
TROJNOGI = ["m", "M", "w", "W", u(0x448), u(0x428), u(0x449), u(0x429)]

def _trojnog_x(x):
    """670 → 630: nogi 0–70 bez zmian, 300–370 → 280–350, 600–670 (i dalej, ogonek щ) → −40"""
    if x <= 70: return x
    if x < 300: return 70 + (x - 70) * 210 / 230
    if x <= 370: return x - 20
    if x < 600: return 350 + (x - 370) * 210 / 230
    return x - 40

def trojnog_punkt(gl):
    x = Glif(gl.nazwa, gl.znak, _trojnog_x(gl.W), gl.wystaje)
    x.bryly = [[(_trojnog_x(px), py) for px, py in p] for p in gl.bryly]
    return x

# Słońce ꥟ — ścieżka 1:1 z logo mot3r (data-znak="o"), tarcza = barwa marki (COLR)
def slonce():
    svg = open(os.path.join(RADS, "systemy/mot/project/assets/Znak/mot3r-na-bieli.svg"), encoding="utf-8").read()
    d = re.search(r'data-znak="o"[^>]*\sd="([^"]+)"', svg).group(1)
    kont = []
    for czesc in re.findall(r"M[^MZ]+Z", d):
        liczby = [float(v) for v in re.findall(r"-?\d+(?:\.\d+)?", czesc)]
        kont.append([((liczby[i] - 187.5) * 4, (212.5 - liczby[i + 1]) * 4) for i in range(0, len(liczby), 2)])
    return kont
try:
    SLONCE = slonce()
except (OSError, AttributeError):      # wydanie publiczne bez RADS: słońca (znaku marki) nie ma
    SLONCE = []
TARCZA = (335.0, 335.0, 26.8 * 4)

# ── suma brył, cięcie do szerokości ──────────────────────────────────────────────────────────────
def kontury(gl):
    p = pathops.Path(fillType=pathops.FillType.WINDING)
    for b in gl.bryly:
        p.moveTo(*b[0])
        for pt in b[1:]: p.lineTo(*pt)
        p.close()
    p.simplify(fix_winding=True)
    clip = pathops.Path()
    x1 = gl.W + gl.wystaje
    clip.moveTo(0, -1000); clip.lineTo(x1, -1000); clip.lineTo(x1, 2000); clip.lineTo(0, 2000); clip.close()
    if getattr(gl, "znak_laczacy", False): return _z_path(p)
    wynik = pathops.op(p, clip, pathops.PathOp.INTERSECTION, fix_winding=True)
    return _z_path(wynik)

def _z_path(path):
    out, cur = [], []
    for verb, pts in path:
        if verb == pathops.PathVerb.MOVE: cur = [pts[0]]
        elif verb == pathops.PathVerb.LINE: cur.append(pts[0])
        elif verb == pathops.PathVerb.CLOSE:
            if len(cur) > 2: out.append(cur)
            cur = []
        else: raise ValueError("krzywa w literze — wbrew gramatyce")
    # zaokrąglenie do jednostki i usunięcie punktów współliniowych
    czyste = []
    for c in out:
        c = [(round(x), round(y)) for x, y in c]
        c = [pt for i, pt in enumerate(c) if pt != c[i - 1]]
        zm = True
        while zm and len(c) > 2:
            zm = False
            for i in range(len(c)):
                a, b, e = c[i - 1], c[i], c[(i + 1) % len(c)]
                if (b[0] - a[0]) * (e[1] - b[1]) - (b[1] - a[1]) * (e[0] - b[0]) == 0:
                    del c[i]; zm = True; break
        if len(c) > 2: czyste.append(c)
    return czyste

def kontury_slonca():
    p = pathops.Path(fillType=pathops.FillType.EVEN_ODD)
    for c in SLONCE:
        p.moveTo(*c[0])
        for pt in c[1:]: p.lineTo(*pt)
        p.close()
    p.simplify(fix_winding=True)
    out, cur = [], []
    for verb, pts in p:
        if verb == pathops.PathVerb.MOVE: cur = [pts[0]]
        elif verb == pathops.PathVerb.LINE: cur.append(pts[0])
        elif verb == pathops.PathVerb.CLOSE: out.append([(round(x, 1), round(y, 1)) for x, y in cur]); cur = []
    return out

def rysuj(pen, kont, dx):
    for c in kont:
        pen.moveTo((c[0][0] + dx, c[0][1]))
        for x, y in c[1:]: pen.lineTo((x + dx, y))
        pen.closePath()

def rysuj_tarcze(pen, dx):
    cx, cy, r = TARCZA; cx += dx; k = 0.5523 * r
    pen.moveTo((cx + r, cy))
    pen.curveTo((cx + r, cy + k), (cx + k, cy + r), (cx, cy + r))
    pen.curveTo((cx - k, cy + r), (cx - r, cy + k), (cx - r, cy))
    pen.curveTo((cx - r, cy - k), (cx - k, cy - r), (cx, cy - r))
    pen.curveTo((cx + k, cy - r), (cx + r, cy - k), (cx + r, cy))
    pen.closePath()

def plik(nazwa, znak):          # Windows nie rozróżnia A.svg i a.svg
    return f"U{ord(znak):04X}-{nazwa}.svg"

# ── SVG glifu na siatce ──────────────────────────────────────────────────────────────────────────
def svg_glifu(nazwa, znak, adv, kont, tarcza=False):
    y0, y1 = DESC, ASC
    siatka = []
    for x in range(0, int(adv) + 1, 35):
        siatka.append(f'<line x1="{x}" y1="{-y1}" x2="{x}" y2="{-y0}" class="s{"" if x % 70 else " g"}"/>')
    for y in range(-245, 900, 35):
        siatka.append(f'<line x1="0" y1="{-y}" x2="{adv}" y2="{-y}" class="s{"" if y % 70 else " g"}"/>')
    linie = "".join(f'<line x1="0" y1="{-y}" x2="{adv}" y2="{-y}" class="l"/>' for y in (0, XH, CAP))
    d = "".join("M" + " L".join(f"{x} {-y}" for x, y in c) + "Z" for c in kont)
    t = ""
    if tarcza:
        cx, cy, r = TARCZA; t = f'<circle cx="{cx + BOK}" cy="{-cy}" r="{r}" fill="#20c568"/>'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 {-y1} {adv} {y1 - y0}" width="{adv / 4}" height="{(y1 - y0) / 4}">'
            f'<title>{NAZ} — {nazwa} {znak.replace("&", "&amp;").replace("<", "&lt;")}</title>'
            f'<style>.s{{stroke:#ccd;stroke-width:1}}.g{{stroke:#99a}}.l{{stroke:#f04a41;stroke-width:2}}</style>'
            f'<rect x="0" y="{-y1}" width="{adv}" height="{y1 - y0}" fill="#fff"/>{"".join(siatka)}{linie}{t}'
            f'<path d="{d}" fill="#000" fill-rule="nonzero"/></svg>\n')

# ── krój ─────────────────────────────────────────────────────────────────────────────────────────
PUNKT_KROK, PUNKT_R = 70, 28      # matryca punktowa: kropka co kreskę (70), średnica 56 — oś kropek = oś kresek (35 + 70 k)

def _wewnatrz(kont, x, y):
    """parzystość przecięć (kontury po sumie: bryły i otwory)"""
    w = False
    for c in kont:
        n = len(c)
        for i in range(n):
            (x1, y1), (x2, y2) = c[i], c[(i + 1) % n]
            if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
                w = not w
    return w

def kropki(kont):
    """bryła → środki kropek siatki 35 + 70 k, które leżą wewnątrz bryły"""
    if not kont: return []
    xs = [x for c in kont for x, _ in c]; ys = [y for c in kont for _, y in c]
    out = []
    i0, i1 = math.floor((min(xs) - 35) / PUNKT_KROK) - 1, math.ceil((max(xs) - 35) / PUNKT_KROK) + 1
    j0, j1 = math.floor((min(ys) - 35) / PUNKT_KROK) - 1, math.ceil((max(ys) - 35) / PUNKT_KROK) + 1
    for i in range(i0, i1 + 1):
        for j in range(j0, j1 + 1):
            x, y = 35 + i * PUNKT_KROK, 35 + j * PUNKT_KROK
            if _wewnatrz(kont, x + 0.01, y + 0.013): out.append((x, y))
    return out

def rysuj_kolo(pen, cx, cy, r):
    k = 0.5523 * r
    pen.moveTo((cx + r, cy))
    pen.curveTo((cx + r, cy + k), (cx + k, cy + r), (cx, cy + r))
    pen.curveTo((cx - k, cy + r), (cx - r, cy + k), (cx - r, cy))
    pen.curveTo((cx - r, cy - k), (cx - k, cy - r), (cx, cy - r))
    pen.curveTo((cx + k, cy - r), (cx + r, cy - k), (cx + r, cy))
    pen.closePath()

def zbierz():
    """jedna suma brył dla obu odmian; SVG glifów na siatce (odmiana surowa)"""
    os.makedirs(os.path.join(OUT, "glify"), exist_ok=True); os.makedirs(os.path.join(OUT, "fonts"), exist_ok=True)
    dane, cmap, spis = {}, {}, []
    nd = Glif(".notdef", "", 395).stroke([(35, 35), (35, 635), (360, 635), (360, 35)], closed=True)
    dane[".notdef"] = (475, kontury(nd))
    for nazwa, gl in G.items():
        adv = gl.W + 2 * BOK if nazwa != "space" else gl.W
        kont = kontury(gl) if gl.bryly else []
        if getattr(gl, "znak_laczacy", False):        # ogonek łączący: posuw 0, rysunek pod poprzednią literą
            adv, kont = 0, [[(x - BOK, y) for x, y in c] for c in kont]
        dane[nazwa] = (adv, kont)
        if gl.znak:
            cmap[ord(gl.znak)] = nazwa
            spis.append({"nazwa": nazwa, "znak": gl.znak, "unicode": f"U+{ord(gl.znak):04X}", "bryla": gl.W, "posuw": adv})
        elif nazwa == "t.ss01":
            spis.append({"nazwa": nazwa, "znak": "t", "unicode": "ss01", "bryla": gl.W, "posuw": adv, "uwaga": "t jako antena (ss01)"})
        else:
            spis.append({"nazwa": nazwa, "znak": "", "unicode": "ccmp", "bryla": gl.W, "posuw": adv, "uwaga": "wariant bez kodu (ccmp)"})
        if kont and adv:
            zn = gl.znak or ("t" if nazwa == "t.ss01" else "\u012f")
            open(os.path.join(OUT, "glify", plik(nazwa, zn)), "w", encoding="utf-8", newline="\n").write(
                svg_glifu(nazwa, zn, adv, [[(x + BOK, y) for x, y in c] for c in kont]))
    for cp, baza in ALIASY.items():                  # cyrylica o rysunku łaciny: ten sam glif
        cmap[cp] = baza
        spis.append({"nazwa": baza, "znak": chr(cp), "unicode": f"U+{cp:04X}", "bryla": G[baza].W, "posuw": dane[baza][0], "uwaga": "alias"})
    ks = kontury_slonca()
    dane["uniA95F"] = (670 + 2 * BOK, ks)
    cmap[0xA95F] = "uniA95F"
    spis.append({"nazwa": "uniA95F", "znak": "꥟", "unicode": "U+A95F", "bryla": 670, "posuw": 670 + 2 * BOK, "uwaga": "słońce, znak nie litera; tarcza z palety"})
    open(os.path.join(OUT, "glify", plik("uniA95F", "꥟")), "w", encoding="utf-8", newline="\n").write(
        svg_glifu("uniA95F", "꥟", 670 + 2 * BOK, [[(x + BOK, y) for x, y in c] for c in ks], tarcza=True))
    json.dump(spis, open(os.path.join(OUT, "glify.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return dane, cmap, spis

def zbuduj(dane, cmap, wariant=""):
    """wariant "" = krój surowy (z liter logo) · "Punkt" = jego matryca punktowa (matryca punktowa: lata 90 + Nothing, D43.405)"""
    rodzina = NAZ + (" " + wariant if wariant else "")
    ps = rodzina.replace(" ", "") + "-Regular"
    order = list(dane.keys()) + ["uniA95F.tarcza", "uniA95F.pierscien"]
    cs, hm = {}, {}
    def dodaj(nazwa, adv, rys):
        pen = T2CharStringPen(adv, None); rys(pen); cs[nazwa] = pen.getCharString()
        bp = BoundsPen(None); rys(bp); hm[nazwa] = (adv, int(bp.bounds[0]) if bp.bounds else 0)
    for nazwa, (adv, kont) in dane.items():
        if wariant == "Punkt" and nazwa != "uniA95F":
            if nazwa in TROJNOGI:                     # bryła 630, nieparzyste kolumny, środkowa noga w osi
                t = trojnog_punkt(G[nazwa]); adv, kont = t.W + 2 * BOK, kontury(t)
            pkt = kropki(kont)
            dodaj(nazwa, adv, lambda pen, pkt=pkt: [rysuj_kolo(pen, x + BOK, y, PUNKT_R) for x, y in pkt])
        else:
            dodaj(nazwa, adv, lambda pen, kont=kont: rysuj(pen, kont, BOK))
    adv, ks = dane["uniA95F"]
    dodaj("uniA95F.pierscien", adv, lambda pen: rysuj(pen, ks, BOK))
    dodaj("uniA95F.tarcza", adv, lambda pen: rysuj_tarcze(pen, BOK))

    fb = FontBuilder(UPM, isTTF=False)
    fb.setupGlyphOrder(order)
    fb.setupCharacterMap(cmap)
    opis = ("Krój z liter logo m꥟†3R i m꥟sADD (D43.404)." if not wariant else
            "Matryca punktowa kroju: kropka na osi każdej kreski (D43.404, D43.405).") + " Propozycja."
    fb.setupCFF(ps, {"FullName": rodzina + " Regular", "FamilyName": rodzina, "Weight": "Regular"}, cs, {})
    fb.setupHorizontalMetrics(hm)
    fb.setupHorizontalHeader(ascent=ASC, descent=DESC)
    fb.setupNameTable({"familyName": rodzina, "styleName": "Regular", "uniqueFontIdentifier": rodzina + " Regular 0.2",
                       "fullName": rodzina + " Regular", "psName": ps, "version": "Version 0.200", "description": opis})
    fb.setupOS2(sTypoAscender=ASC, sTypoDescender=DESC, sTypoLineGap=0, usWinAscent=ASC, usWinDescent=-DESC,
                sxHeight=XH, sCapHeight=CAP, achVendID="GRRA", fsType=0, usWeightClass=500)
    fb.setupPost(underlinePosition=-120, underlineThickness=int(S))
    fb.font["CPAL"] = buildCPAL([[(0x20 / 255, 0xC5 / 255, 0x68 / 255, 1.0)],      # 0 mosADD primary #20c568
                                 [(0xF0 / 255, 0x4A / 255, 0x41 / 255, 1.0)]])     # 1 mot3r-sygnal #f04a41
    fb.font["COLR"] = buildCOLR({"uniA95F": [("uniA95F.tarcza", 0), ("uniA95F.pierscien", 0xFFFF)]})
    addOpenTypeFeaturesFromString(fb.font, KERN + SS01 + MARK_FEA(dane))
    otf = os.path.join(OUT, "fonts", ps + ".otf")
    fb.save(otf)
    fb.font.flavor = "woff2"
    woff2 = os.path.join(OUT, "fonts", ps + ".woff2")
    fb.save(woff2)
    return otf, woff2

SS01 = """
feature ss01 {
  featureNames { name "t jako antena (maszt pod linia)"; };
  sub t by t.ss01;
} ss01;
"""

# Podstawowy kerning: belki wystające nad pustką (T, F, P, r, L, 7) i znaki przy kropce
KERN = """
languagesystem DFLT dflt;
languagesystem latn dflt;
@male = [a aogonek c cacute e eogonek g m n nacute o oacute p q r s sacute u v w x y z zacute zdotaccent];
@krop = [period comma];
@gora = [T Y quotesingle quotedbl quotedblright];
feature kern {
  pos T @male -60;
  pos T @krop -120;
  pos [F P] @krop -80;
  pos [r f seven] @krop -80;
  pos L @gora -90;
  pos Lslash @gora -60;
  pos @krop @gora -80;
  pos quotedblbase [T Y] -80;
  pos [F P] [A Aogonek] -40;
  pos T [A Aogonek] -40;
  pos [A Aogonek] T -40;
  pos dagger three -260;   # † i 3 złączone jak w m꥟†3R: belka krzyża dochodzi do środkowej kreski 3
} kern;
"""

# ── plansza ──────────────────────────────────────────────────────────────────────────────────────
def plansza(sciezka, woff2, woff2p, spis):
    b64 = base64.b64encode(open(woff2, "rb").read()).decode()
    b64p = base64.b64encode(open(woff2p, "rb").read()).decode()
    logo_mot = open(os.path.join(RADS, "systemy/mot/project/assets/Znak/mot3r-na-bieli.svg"), encoding="utf-8").read()
    logo_mos = open(os.path.join(RADS, "systemy/mosadd/project/assets/Znak/mosadd-logo-v3-na-czerni.svg"), encoding="utf-8").read()
    data_uri = lambda s: "data:image/svg+xml;base64," + base64.b64encode(s.encode()).decode()
    wers = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"; minu = "abcdefghijklmnopqrstuvwxyz"; cyf = "0123456789"
    pl = "ĄĆĘŁŃÓŚŹŻ ąćęłńóśźż"; znaki = ".,:;!?-–()/@#&+=%„”'\"†꥟"
    lac = "ÀÁÂÃÄĀÆÇÈÉÊËÌÍÎÏİÑÒÓÔÕÖŒÙÚÛÜŸĞŞ ƁƊƘƳ"; lac2 = "àáâãäāæçèéêëìíîïıñòóôõöœùúûüÿğşß ɓɗƙƴ"
    cyr = "АБВГҐДЕЁЄЖЗИІЇЙКЛМНОӨПРСТУҮФХЦЧШЩЪЫЬЭЮЯ"; cyr2 = "абвгґдеёєжзиіїйклмноөпрстуүфхцчшщъыьэюя"
    typ = "$*<>[]{}|_`~^\\ §·×—…•¡¿‹›«»‘’“ʼ ←↑→↓↔∆∞≈≤≥⋮ €£¥₽₴₹№"
    PANG = [("RU", "Съешь же ещё этих мягких французских булок, да выпей чаю."),
            ("UK", "Чуєш їх, доцю, га? Кумедна ж ти, прощайся без ґольфів!"),
            ("TR", "Pijamalı hasta yağız şoföre çabucak güvendi."),
            ("DE", "Victor jagt zwölf Boxkämpfer quer über den großen Sylter Deich."),
            ("FR", "Dès Noël, où un zéphyr haï me vêt de glaçons würmiens, je dîne d’exquis rôtis de bœuf à l’aÿ d’âge mûr."),
            ("ES", "¿El veloz murciélago hindú comía feliz cardillo y kiwi? ¡La cigüeña tocaba el saxofón!"),
            ("PT", "Luís argüia à Júlia que «brações, fé, chá, óxido, pôr, zângão» eram palavras do português."),
            ("HA", "Ƙasar Ɓauchi: ɗan ƴaƴan ɓera ya ƙi."),
            ("MN", "Өнөөдөр үүрээр мөнгөн үүл."),
            ("ZNAKI", "€ 12 · £ 9 · ¥ 800 · ₽ 990 · ₴ 400 · ₹ 750 · № 7 · «мот3р» ‹ok› → ← ↑ ↓ ↔ ≥ ≤ ≈ ∞ ∆ × § [x] {y} $ *")]
    pok = json.load(open(os.path.join(OUT, "pokrycie.json"), encoding="utf-8")) if os.path.exists(os.path.join(OUT, "pokrycie.json")) else None
    slowa = ["mosADD", "mot3r", "m0id", "mADD", "mom", "VAULT", "SHELL"]
    E = lambda s: s.replace("&", "&amp;").replace("<", "&lt;").replace('"', "&quot;")
    def blok(klasa):
        return f"""
<section class="pole {klasa}">
  <p class="et">ALFABET · 96 px</p>
  <p class="k d">{E(wers)}</p><p class="k d">{E(minu)}</p><p class="k d">{E(cyf)} {E(pl)}</p><p class="k d">{E(znaki)}</p>
  <p class="et">PANGRAM PL · 48 px</p><p class="k s">Pchnąć w tę łódź jeża lub ośm skrzyń fig.</p>
  <p class="et">PANGRAM EN · 48 px</p><p class="k s">The quick brown fox jumps over the lazy dog.</p>
  <p class="et">SŁOWA · 120 px</p><p class="k o">{" ".join(slowa)}</p>
  <p class="et">SŁOWA · 16 px</p><p class="k m">{" · ".join(slowa)}</p>
  <p class="et">TEKST · 16 px i 12 px</p>
  <p class="k m">Twoja apka, Twój serwer: mDM, mIRC, mAYL i mom w jednym klonie. Wiadomości bez limitu — płacisz tylko za zużycie (0 $ na start, 100 % przedpłaty).</p>
  <p class="k xs">Twoja apka, Twój serwer: mDM, mIRC, mAYL i mom w jednym klonie. Wiadomości bez limitu — płacisz tylko za zużycie (0 $ na start, 100 % przedpłaty).</p>
</section>"""
    def tabela_pokrycia(pok):
        if not pok: return ""
        w = "".join(f'<tr><td>{j}</td><td>{v["znakow_roznych"]}</td><td>{v["RA"]}</td><td>{v["RA_wystapien_proc"]} %</td><td>{v["P2"]}</td><td>{v["P3"]}</td>'
                    f'<td>{", ".join(v["pismo_zapasowe"]) or "—"}</td><td>{v["EMOJI"]}</td><td>{E(v["BRAK"]) or "0"}</td></tr>' for j, v in pok["jezyki"].items())
        return (f'<section class="pole czern"><p class="et">POKRYCIE 26 JĘZYKÓW APKI (automat systemy/kroj/narzedzia/pokrycie.py · {E(pok["zrodlo"])})</p>'
                f'<table class="pok"><tr><th>język</th><th>znaki</th><th>w kroju</th><th>% wystąpień w kroju</th><th>piętro 2</th><th>piętro 3</th><th>pismo zapasowe</th><th>emoji</th><th>BRAK</th></tr>{w}</table></section>')
    def fale():
        """† z logo + fale 45° z kropek co 70 (antena dipolowa w stanie „nadaje”)"""
        o = ['<rect x="-35" y="-190" width="70" height="380" fill="#fff"/><rect x="-140" y="-120" width="280" height="70" fill="#fff"/>']
        for k, op in ((1, 1), (2, .6), (3, .3)):       # k-ta fala: wierzchołek 150 + 140 k, ramiona 45° po k kropek
            d = 150 + 140 * k
            for sx in (-1, 1):
                for j in range(-k, k + 1):
                    o.append(f'<circle cx="{sx * (d - abs(j) * 70)}" cy="{-85 + j * 70}" r="24" fill="currentColor" opacity="{op}"/>')
        return "".join(o)
    siatka = "".join(f'<figure><img src="{data_uri(open(os.path.join(OUT, 'glify', plik(x['nazwa'], x['znak'])), encoding='utf-8').read())}" alt=""><figcaption>{E(x["znak"]) + (" ss01" if x["unicode"] == "ss01" else "")}</figcaption></figure>' for x in spis if x["posuw"] and x.get("uwaga") != "alias" and os.path.exists(os.path.join(OUT, "glify", plik(x["nazwa"], x["znak"]))))
    html = f"""<!DOCTYPE html>
<html lang="pl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>PLANSZA — krój {NAZ} i {NAZ} Punkt (D43.404, D43.405)</title>
<style>
@font-face{{font-family:"{NAZ}";src:url(data:font/woff2;base64,{b64}) format("woff2");font-display:block}}
@font-face{{font-family:"{NAZ} Punkt";src:url(data:font/woff2;base64,{b64p}) format("woff2");font-display:block}}
@font-palette-values --mot3r{{font-family:"{NAZ}";base-palette:1}}
@font-palette-values --mot3rp{{font-family:"{NAZ} Punkt";base-palette:1}}
:root{{--czern:#000;--biel:#fff}}
*{{box-sizing:border-box}}
body{{margin:0;background:#000;color:#fff;font:14px/1.5 ui-monospace,Consolas,monospace}}
header{{padding:40px 48px 24px}}
header h1{{font:400 64px/1 "{NAZ}";margin:0 0 16px}}
header p{{margin:4px 0;color:#aaa;max-width:1100px}}
.porownanie{{display:grid;grid-template-columns:1fr 1fr;gap:0}}
.porownanie div{{padding:28px 48px}}
.porownanie img{{height:96px;display:block;margin-bottom:12px}}
.porownanie .k{{font-size:96px;line-height:1.1;margin:0}}
.pole{{padding:28px 48px 40px}}
.czern{{background:#000;color:#fff}}
.biel{{background:#fff;color:#000}}
.et{{margin:28px 0 6px;font-size:11px;letter-spacing:.2em;opacity:.55}}
.k{{font-family:"{NAZ}";margin:0;font-feature-settings:"kern" 1;overflow-wrap:anywhere}}
.d{{font-size:96px;line-height:1.2}}
.s{{font-size:48px;line-height:1.3}}
.o{{font-size:120px;line-height:1.15}}
.m{{font-size:16px;line-height:1.5;max-width:900px}}
.xs{{font-size:12px;line-height:1.5;max-width:900px}}
.mot3r .k{{font-palette:--mot3r}}
.p{{font-family:"{NAZ} Punkt"}}
.mot3r .p{{font-palette:--mot3rp}}
.ss01{{font-feature-settings:"kern" 1,"ss01" 1}}
.pok{{border-collapse:collapse;font-size:13px}}
.pok td,.pok th{{padding:5px 14px 5px 0;text-align:start;border-bottom:1px solid #222}}
.pok th{{font-size:11px;letter-spacing:.1em;color:#888;font-weight:400}}
.jw{{display:grid;grid-template-columns:repeat(2,1fr);gap:1px;background:#222}}
.jw>div{{padding:28px 36px 32px;min-height:300px}}
.jw .opis{{font-size:13px;color:#999;max-width:620px;margin:10px 0 0}}
.biel .opis{{color:#555}}
.jw .n{{font-size:120px;line-height:1.1}}
.akc{{--akc:#20c568}}
.mot3r.akc{{--akc:#f04a41}}
.poswiata{{color:var(--akc);text-shadow:0 0 18px color-mix(in srgb,var(--akc) 55%,transparent)}}
.odczyt{{font-family:"{NAZ} Punkt";font-size:18px;letter-spacing:.08em;opacity:.7}}
.antena{{display:flex;align-items:center;gap:28px}}
.antena svg{{height:200px;width:auto;color:var(--akc)}}
.karta{{display:grid;gap:10px;max-width:620px;padding:26px 28px;background:rgba(255,255,255,.06);border-radius:18px}}
.glify{{display:grid;grid-template-columns:repeat(auto-fill,minmax(110px,1fr));gap:8px;padding:28px 48px 48px;background:#fff;color:#000}}
.glify figure{{margin:0;border:1px solid #ddd}}
.glify img{{width:100%;height:150px;object-fit:contain;display:block}}
.glify figcaption{{text-align:center;padding:4px 0;font-family:"{NAZ}";font-size:20px}}
</style></head><body>
<header>
  <h1>{NAZ}</h1>
  <p>Krój z liter logo m꥟†3R i m꥟sADD — PROPOZYCJA do akceptacji Króla (D43.404). Gramatyka: kreska 70, tylko 0° · 45° · 90°, kąt prosty (mot3r) i ścięcie 45° (mosADD), wysokość 670, x 395, odstęp 80. Słońce ꥟ to znak, nie litera; tarcza w barwie marki.</p>
  <p>Pliki: RA-design-systems/systemy/kroj — GRAMATYKA.md, project/fonts/{NAZ_PLIK}-Regular i {NAZ_PLIK}Punkt-Regular (.otf, .woff2), project/glify/*.svg; język wizualny: JEZYK-WIZUALNY.md.</p>
</header>
<p class="et" style="padding:0 48px">LOGO (wektor z RADS) ↔ TE SAME LITERY Z KROJU</p>
<div class="porownanie">
  <div class="biel mot3r"><img src="{data_uri(logo_mot)}" alt="logo mot3r"><p class="k">m꥟†3R</p></div>
  <div class="czern"><img src="{data_uri(logo_mos)}" alt="logo mosADD"><p class="k">m꥟sADD</p></div>
</div>
<p class="et" style="padding:0 48px">PIĘTRO 1 (D43.417) — PEŁNA ŁACINA NASZYCH JĘZYKÓW · CYRYLICA RU / UK / MN · WALUTY I TYPOGRAFIA</p>
<section class="pole czern">
  {"".join(f'<p class="et">{k} · 48 px</p><p class="k s">{E(t)}</p>' for k, t in PANG)}
  <p class="et">TE SAME · {NAZ.upper()} PUNKT · 48 px</p>
  {"".join(f'<p class="k p s">{E(t)}</p>' for k, t in PANG[:4])}
  <p class="et">ZNAKI PIĘTRA 1 · 72 px</p>
  <p class="k" style="font-size:72px;line-height:1.3">{E(lac)}<br>{E(lac2)}<br>{E(cyr)}<br>{E(cyr2)}<br>{E(typ)}</p>
</section>
<section class="pole biel mot3r">
  {"".join(f'<p class="et">{k} · 48 px</p><p class="k s">{E(t)}</p>' for k, t in PANG[:4])}
  <p class="et">16 px</p>{"".join(f'<p class="k m">{E(t)}</p>' for k, t in PANG[:4])}
</section>
{tabela_pokrycia(pok)}
<p class="et" style="padding:0 48px">JĘZYK WIZUALNY GRUPY (D43.405) — RADS JEZYK-WIZUALNY.md: surowość · Nothing OS · lata 90 · magia eteru, miękko</p>
<div class="jw">
  <div class="czern"><p class="et">1 · SUROWOŚĆ — SZKIELET</p><p class="k n">mosADD</p>
    <p class="opis">{NAZ}: konstrukcja z liter logo. Jedna kreska, tylko 0/45/90°, twarda siatka, zero ozdobników.</p></div>
  <div class="czern"><p class="et">2 · NOTHING OS — SKÓRA</p><p class="k p n">mosADD</p>
    <p class="opis">{NAZ} Punkt: ta sama litera rozpisana na kropki. Kropka na osi każdej kreski, co 70. Monochrom i jeden akcent.</p></div>
  <div class="czern akc"><p class="et">3 · LATA 90 — PRZYPRAWA (≤ 10 %)</p><p class="k p n poswiata">08:40</p>
    <p class="odczyt">LINE 03 · 48 kHz · REV 06.12</p>
    <p class="opis">Duża liczba w matrycy punktowej, poświata tylko na niej, odczyt techniczny w rogu. Tekst ciągły nigdy w kropkach.</p></div>
  <div class="czern mot3r akc"><p class="et">4 · MAGIA ETERU — SEKRET W DETALU (≤ 1 NA WIDOK)</p>
    <div class="antena"><p class="k ss01 n">mo† → mot3r</p></div>
    <p class="opis">t jako antena dipolowa (ss01): pień schodzi pod linię jak maszt krzyża † z logo. ꥟ = źródło, † = antena. Symbol w wyglądzie, bez objaśnień i bez twierdzeń o eterze w opisach (D43.110).</p></div>
  <div class="czern akc" style="grid-column:1/-1"><p class="et">RAZEM, MIĘKKO — PRZYKŁAD KARTY (surowa siatka + kropki + jedna poświata + jeden symbol)</p>
    <div class="karta">
      <p class="k" style="font-size:40px">mot3r ꥟ LINE 03</p>
      <p class="k p poswiata" style="font-size:96px;line-height:1">12:48</p>
      <p class="odczyt">NADAJE · 48 kHz · 3 AGENTÓW</p>
      <div class="antena"><svg viewBox="-640 -330 1280 540" aria-hidden="true">{fale()}</svg>
        <p class="opis" style="margin:0">Stan „nadaje”: krzyż z falami z kropek. Jedyny symbol eteru na tym widoku.</p></div>
    </div></div>
</div>
<section class="pole czern"><p class="et">{NAZ.upper()} PUNKT · ALFABET · 72 px</p>
  <p class="k p" style="font-size:72px;line-height:1.25">{E(wers)}<br>{E(minu)}<br>{E(cyf)} {E(pl)}<br>{E(znaki)}</p>
  <p class="et">{NAZ.upper()} PUNKT · SŁOWA · 96 px</p><p class="k p" style="font-size:96px;line-height:1.2">{" ".join(slowa)}</p>
</section>
{blok("czern")}
{blok("biel mot3r")}
<p class="et" style="padding:0 48px">GLIFY NA SIATCE (pół kreski = 35, czerwone linie: baza, x, wersalik)</p>
<div class="glify">{siatka}</div>
</body></html>
"""
    os.makedirs(os.path.dirname(sciezka), exist_ok=True)
    open(sciezka, "w", encoding="utf-8", newline="\n").write(html)

# ── strażnik: symetria m (i trójnogów) w gotowych plikach kroju ──────────────────────────────────────────────────────
def _kontury_z_kroju(font, nazwa):
    from fontTools.pens.recordingPen import RecordingPen
    pen = RecordingPen(); font.getGlyphSet()[nazwa].draw(pen)
    out, cur = [], []
    for op, args in pen.value:
        cur.extend(args)
        if op in ("closePath", "endPath"):
            if cur: out.append(cur)
            cur = []
    return out

def test_symetrii(otf_punkt, otf_surowy=None):
    """Punkt: kropki m M w W ш Ш щ Щ — odbicie lustrzane, nieparzyste kolumny, kropka środkowej nogi pod belką dokładnie w osi.
    Surowy: kontur m = swoje odbicie. Zwraca listę błędów (pusta = zielone)."""
    from fontTools.ttLib import TTFont
    bledy = []
    f = TTFont(otf_punkt); cmap = f.getBestCmap()
    for znak in "mMwWшШщЩ":
        nazwa = cmap.get(ord(znak))
        if not nazwa: bledy.append(f"Punkt {znak}: brak glifu"); continue
        pkt = {(round((min(p[0] for p in c) + max(p[0] for p in c)) / 2), round((min(p[1] for p in c) + max(p[1] for p in c)) / 2))
               for c in _kontury_z_kroju(f, nazwa)}
        if znak in "щЩ":                                    # ogonek = ostatnia kolumna; symetria samych trzech nóg
            ogon = max(x for x, _ in pkt); pkt = {(x, y) for x, y in pkt if x != ogon}
        xs = sorted({x for x, _ in pkt}); os_ = (xs[0] + xs[-1]) / 2
        if {(2 * os_ - x, y) for x, y in pkt} != pkt: bledy.append(f"Punkt {znak}: kropki nie są lustrem względem osi {os_}")
        if len(xs) % 2 == 0: bledy.append(f"Punkt {znak}: {len(xs)} kolumn (parzyście) — środek między kolumnami")
        if os_ not in xs: bledy.append(f"Punkt {znak}: środkowa noga nie leży w osi {os_} (kolumny {xs})")
    if otf_surowy:
        f = TTFont(otf_surowy); nazwa = f.getBestCmap()[ord("m")]
        pts = {(round(x), round(y)) for c in _kontury_z_kroju(f, nazwa) for x, y in c}
        s = min(x for x, _ in pts) + max(x for x, _ in pts)
        if {(s - x, y) for x, y in pts} != pts: bledy.append("m (surowy): kontur nie jest lustrem")
    return bledy

def _wynik_testu(bledy):
    if bledy:
        print("CZERWONE — symetria m:"); [print("  ✗", b) for b in bledy]; sys.exit(1)
    print("ZIELONE — m M w W ш Ш щ Щ w osi (Punkt), m lustrem (surowy)")

if __name__ == "__main__":
    if sys.argv[1:2] == ["--test"]:           # python m0ink.py --test [Punkt.otf] [surowy.otf]
        fn = os.path.join(OUT, "fonts")
        _wynik_testu(test_symetrii(sys.argv[2] if len(sys.argv) > 2 else os.path.join(fn, NAZ_PLIK + "Punkt-Regular.otf"),
                                   sys.argv[3] if len(sys.argv) > 3 else os.path.join(fn, NAZ_PLIK + "-Regular.otf")))
        sys.exit(0)
    dane, cmap, spis = zbierz()
    otf, woff2 = zbuduj(dane, cmap)
    otfp, woff2p = zbuduj(dane, cmap, "Punkt")
    for f in (otf, woff2, otfp, woff2p): print(os.path.basename(f), os.path.getsize(f), "B")
    print("glifów:", len(spis))
    _wynik_testu(test_symetrii(otfp, otf))      # strażnik: czerwone = kod 1, plansza nie powstaje
    if len(sys.argv) > 1:
        plansza(sys.argv[1], woff2, woff2p, spis); print("plansza:", sys.argv[1])
