# -*- coding: utf-8 -*-
"""Księga identyfikacji kroju m0.ink (M0 Ink) — typograficzna część C.I. (15.12.2026, zlecenie właściciela przez general@).

Jeden plik HTML, kroje osadzone (działa offline), druk A4 poziomo. Wszystko, co da się policzyć, jest liczone z plików kroju:
tablica znaków z cmap, szerokości z hmtx, pokrycie GF z list glyphsets, kontrasty WCAG ze wzoru, pokrycie 26 języków z project/pokrycie.json.

Użycie:
  python systemy/kroj/narzedzia/ksiega-ci.py --fonty <katalog z fonts/ttf i fonts/webfonts> --wy <plik.html> [--lang pl|en] [--publiczna] [--pdf <plik.pdf>]
  --publiczna  bez logotypów grupy (wersja do publicznego repo)
"""
import argparse, base64, html, io, json, math, os, re, sys, unicodedata
from fontTools.ttLib import TTFont
from fontTools import subset

TU = os.path.dirname(os.path.abspath(__file__))
KROJ = os.path.dirname(TU)
SYSTEMY = os.path.dirname(KROJ)

ap = argparse.ArgumentParser()
ap.add_argument("--fonty", required=True)
ap.add_argument("--wy", required=True)
ap.add_argument("--lang", default="pl", choices=["pl", "en"])
ap.add_argument("--publiczna", action="store_true")
ap.add_argument("--pdf")
ap.add_argument("--glyphsets", default=os.path.join(TU, "glyphsets"))   # listy GF Latin Kernel / Core (googlefonts/glyphsets, OFL)
A = ap.parse_args()
L = A.lang

# ── nazwa i wersja: jedno miejsce (zgodne z wydanie.py) ──────────────────────────────────────────────────────────────
MARKA, FAMILIA, PUNKT, WERSJA, DATA = "m0.ink", "M0 Ink", "M0 Ink Punkt", "1.001", "2026-12-15"
WYDAWCA = "n0_m0_r3_t3_rS inc."
REPO, NPM, CDN = "https://github.com/Hei33enberg/m0ink-font", "m0ink-font", "https://cdn.jsdelivr.net/npm/m0ink-font@1/css/m0ink.css"

# ── teksty (pl, en) ──────────────────────────────────────────────────────────────────────────────────────────────────
S = {
 "nav": [("Idea", "Idea"), ("Znaki", "Glyphs"), ("Języki", "Languages"), ("Siatka", "Grid"), ("Skala", "Scale"), ("Zasady", "Rules"), ("Zastosowania", "Uses"), ("Pliki", "Files"), ("Status", "Status"), ("Dla programistów", "Developers"), ("Historia", "History"), ("Znaki grupy", "Group marks")],
 "okl_podtytul": ("Księga identyfikacji kroju", "Typeface identity book"),
 "okl_usp": ("Darmowy krój open source zbudowany z gramatyki liter logo m0.", "A free open-source typeface built from the m0 logo grammar."),
 "okl_zasada": ("Jedna kreska. Tylko 0°, 45° i 90°. Zero krzywych.", "One stroke. Only 0°, 45° and 90°. No curves."),
 "okl_wczesniej": ("", ""),
 "okl_czesc": ("C.I. grupy · część typograficzna", "Corporate identity · typography"),
 "s1": ("1 · Idea", "1 · Idea"),
 "s1_p": ("Krój nie został narysowany — został spisany. Z dwóch logotypów wyciągnęliśmy reguły i dopiero potem powstała pierwsza litera. Każdy glif to kilka linii osi kreski na siatce, a plik kroju powstaje z jednego skryptu.",
          "The typeface was not drawn — it was written down. We pulled the rules out of two logotypes and only then did the first letter appear. Every glyph is a few stroke axes on a grid, and the font files are built from one script."),
 "r1": ("Jedna grubość", "One weight"), "r1p": ("Kreska 70 jednostek na 1000, wszędzie.", "Stroke 70 units per 1000, everywhere."),
 "r2": ("Trzy kąty", "Three angles"), "r2p": ("Tylko 0°, 45° i 90°. Ukośna kreska ma dokładnie 45°.", "Only 0°, 45° and 90°. A diagonal is exactly 45°."),
 "r3": ("Zero krzywych", "No curves"), "r3p": ("Okrągłość to ścięcie 45°; prosta litera ma kąt prosty.", "Roundness is a 45° cut; a straight letter has a square corner."),
 "r4": ("Końce ucięte", "Butt ends"), "r4p": ("Kreska kończy się prostopadle, bez ozdobników.", "A stroke ends square, no flourishes."),
 "s1_dwa": ("Dwa charaktery narożnika", "Two corner characters"),
 "s1_dwa_p": ("Kąt prosty z mot3r (m, 3, R, s) i ścięcie 45° z mosADD (A, D). Ścięcie dostają tylko litery, które w łacinie mają pełny łuk: A C D G J O Q S U oraz 0 6 8 9.",
              "The square corner from mot3r (m, 3, R, s) and the 45° cut from mosADD (A, D). Only letters that are fully round in Latin get the cut: A C D G J O Q S U and 0 6 8 9."),
 "s1_rodz": ("Rodzina: dwa kroje × dwie grubości", "The family: two cuts × two weights"),
 "cut_solid": ("Pełny — do nagłówków, nazw, znaków i interfejsu.", "Solid — headlines, names, marks and interface."),
 "cut_punkt": ("Matryca punktowa — kropka na osi każdej kreski; tylko duże liczby, liczniki i odczyty.", "Dot matrix — a dot on the axis of every stroke; large numbers, counters and readouts only."),
 "s1_zrodla": ("Skąd gramatyka", "Where the grammar comes from"),
 "s1_zrodla_p": ("Litery m † 3 R z logo mot3r i m s A D z logo mosADD (decyzje D43.404 i D43.417). Geometria wzięta z wektorów logo, nie z obrazów.",
                 "The letters m † 3 R from the mot3r logo and m s A D from the mosADD logo (decisions D43.404 and D43.417). Geometry taken from the logo vectors, not from images."),
 "s2": ("2 · Tablica znaków", "2 · Character set"),
 "s2_p": ("{n} znaków w wydaniu publicznym, w grupach. Kliknij znak, żeby go powiększyć. Kod pod znakiem to Unicode.", "{n} characters in the public release, in groups. Click a glyph to enlarge it. The code under a glyph is Unicode."),
 "gf": ("Pokrycie zestawów Google Fonts", "Google Fonts glyphset coverage"),
 "gf_p": ("Latin Kernel i Latin Core — komplet. Mierzone na plikach, nie deklarowane.", "Latin Kernel and Latin Core — complete. Measured on the files, not claimed."),
 "s3": ("3 · Języki grupy", "3 · Languages"),
 "s3_p": ("Zmierzone na tekstach aplikacji mosADD ({zr}). „Udział w kroju” = jaka część wystąpień znaków jest rysowana przez m0.ink. Reszta w danym piśmie idzie w kroju zapasowym dostrojonym do m0.ink (kreska, wysokość wersalika, linia bazowa), a nazwy, cyfry i znaki zostają w m0.ink.",
          "Measured on the mosADD app texts ({zr}). “Share in the typeface” = the part of character occurrences drawn by m0.ink. Other scripts use a fallback face tuned to m0.ink (stroke, cap height, baseline); names, figures and signs stay in m0.ink."),
 "th_lang": ("Język", "Language"), "th_chars": ("Znaki", "Chars"), "th_share": ("Udział w kroju", "Share"), "th_state": ("Stan", "State"), "th_missing": ("Poza krojem i zapasem", "Outside typeface and fallback"),
 "st_full": ("pełne", "complete"), "st_fb": ("łacina/cyfry w kroju; pismo → zapas: {p}", "Latin/figures in the typeface; script → fallback: {p}"),
 "floors": ("Piętra pokrycia", "Coverage floors"),
 "fl1": ("Piętro 1 — narysowane: pełna łacina (de es fr it pt tr ha id ms sw pl), cyrylica ru uk mn, waluty, typografia.", "Floor 1 — drawn: full Latin (de es fr it pt tr ha id ms sw pl), Cyrillic ru uk mn, currencies, typography."),
 "fl2": ("Piętro 2 — do narysowania w tej samej gramatyce: hebrajski, hangul, kana. Do tego czasu zapas.", "Floor 2 — to be drawn in the same grammar: Hebrew, Hangul, Kana. Fallback until then."),
 "fl3": ("Piętro 3 — zapas strojony, bez rysowania: chiński/kanji, arabski/perski, dewanagari, khmerski, amharski.", "Floor 3 — tuned fallback, not drawn: Chinese/Kanji, Arabic/Persian, Devanagari, Khmer, Ethiopic."),
 "rest": ("Cztery znaki bez pokrycia (rzadkie): {l}. Zastępuje je krój systemu.", "Four characters without coverage (rare): {l}. The system face replaces them."),
 "s4": ("4 · Anatomia i siatka", "4 · Anatomy and grid"),
 "s4_p": ("UPM 1000. Wszystkie wartości z plików kroju.", "UPM 1000. All values read from the font files."),
 "ln_asc": ("rzędna wersalików i wydłużeń górnych", "cap height and ascenders"), "ln_x": ("wysokość x", "x-height"), "ln_base": ("linia bazowa", "baseline"),
 "ln_desc": ("wydłużenie dolne (p q g j y, ogonek)", "descender (p q g j y, ogonek)"), "ln_acc": ("podstawa akcentu nad wersalikiem", "accent base over capitals"),
 "ln_top": ("ascent (hhea/typo)", "ascent (hhea/typo)"), "ln_bot": ("descent (hhea/typo)", "descent (hhea/typo)"),
 "met": ("Metryki", "Metrics"),
 "met_rows": [("jednostki na em (UPM)", "units per em (UPM)"), ("wersalik", "cap height"), ("wysokość x", "x-height"), ("wydłużenie dolne", "descender"), ("kreska Regular / Bold", "stroke Regular / Bold"),
              ("moduł siatki (pół kreski)", "grid module (half stroke)"), ("odstęp między bryłami", "gap between letter bodies"), ("ascent / descent (typo = hhea)", "ascent / descent (typo = hhea)"),
              ("usWinAscent / usWinDescent", "usWinAscent / usWinDescent"), ("linia (ascent + descent)", "line (ascent + descent)")],
 "grid_h": ("Siatka: moduł 35, kreska 70", "Grid: module 35, stroke 70"),
 "grid_p": ("Każdy punkt osi leży na siatce 35. Czerwone linie to baza, wysokość x i wersalik.", "Every axis point sits on the 35 grid. Red lines are baseline, x-height and cap height."),
 "wid_h": ("Szerokości", "Widths"), "wid_p": ("Cztery rodziny szerokości z gramatyki: 395 (E F L S, cyfry, minuskuły), 430 (większość wersalików), 670 (M W m w = wysokość wersalika) i wąskie I i l. Słupki = posuw w jednostkach (bryła + 80 odstępu).",
          "Four width families from the grammar: 395 (E F L S, figures, lowercase), 430 (most capitals), 670 (M W m w = cap height) and the narrow I and l. Bars = advance in units (body + 80 gap)."),
 "ker_h": ("Kerning", "Kerning"), "ker_p": ("Kerning tylko tam, gdzie belka wisi nad pustką. Cyfry są tabelaryczne (wszystkie 395) i nie mają kerningu. Po lewej bez kerningu, po prawej z kerningiem.", "Kerning only where a bar hangs over empty space. Figures are tabular (all 395) and carry no kerning. Left without kerning, right with."),
 "bold_h": ("Regular i Bold", "Regular and Bold"), "bold_p": ("Bold to ten sam szkielet z kreską 100 zamiast 70. Krawędzie leżące na linii bazy, x i wersalika zostają na swoich liniach — kreska grubieje do wnętrza litery. Szary = Bold, czarny = Regular.",
          "Bold is the same skeleton with stroke 100 instead of 70. Edges on the baseline, x-height and cap lines stay on those lines — the stroke grows into the letter. Grey = Bold, black = Regular."),
 "acc_h": ("Akcenty", "Accents"), "acc_p": ("Akcenty z tych samych kresek: ostry 45°, daszek, karon, kropka, dierezy, tylda, breve, makron, kółko, podwójny ostry, cedilla, ogonek, przecinek pod literą. Znaki łączące mają kotwice (mark), a i j tracą kropkę pod akcentem.",
          "Accents from the same strokes: acute 45°, circumflex, caron, dot, diaeresis, tilde, breve, macron, ring, double acute, cedilla, ogonek, comma below. Combining marks have anchors (mark); i and j lose their dot under an accent."),
 "ss_h": ("Zestaw stylistyczny ss01", "Stylistic set ss01"), "ss_p": ("t jako antena: maszt schodzi pod linię bazową jak krzyż † z logo. Włączenie: font-feature-settings: \"ss01\".", "t as antenna: the stem drops below the baseline like the cross † of the logo. Enable with font-feature-settings: \"ss01\"."),
 "s5": ("5 · Skala typograficzna", "5 · Type scale"),
 "s5_p": ("Skala na siatce 4 px. M0 Ink jest krojem nagłówków, nazw i interfejsu; tekst ciągły idzie w kroju tekstowym.", "A 4 px grid scale. M0 Ink is the face for headlines, names and interface; running text goes in a text face."),
 "th_role": ("Rola", "Role"), "th_face": ("Krój", "Face"), "th_size": ("Rozmiar / interlinia", "Size / line height"), "th_track": ("Rozstrzelenie", "Tracking"), "th_use": ("Użycie", "Use"),
 "sc": [("Display", "M0 Ink Bold", "96 / 96", "0", "Hero, plakat, jedno słowo", "Hero, poster, one word"),
        ("H1", "M0 Ink Bold", "64 / 68", "0", "Tytuł strony", "Page title"),
        ("H2", "M0 Ink Bold", "40 / 44", "0", "Sekcja", "Section"),
        ("H3", "M0 Ink Bold", "28 / 32", "0", "Karta, moduł", "Card, module"),
        ("H4", "M0 Ink Regular", "20 / 24", "0", "Podtytuł", "Subhead"),
        ("Tekst", "Inter Tight 400", "16 / 24", "0", "Tekst ciągły, do 60 znaków w wierszu", "Running text, up to 60 characters per line"),
        ("Drobny", "Inter Tight 400", "14 / 20", "0", "Podpis, przypis", "Caption, note"),
        ("Etykieta", "M0 Ink Bold WERSALIKI", "12 / 16", "+0,08 em", "Przycisk, tab, metka", "Button, tab, tag"),
        ("Kod", "IBM Plex Mono 400", "14 / 20", "0", "Kod, wartości, ścieżki", "Code, values, paths"),
        ("Odczyt", "M0 Ink Punkt", "17 · 30 · 68", "0", "Liczba na żywo, zegar, stan (token wyświetlacza)", "Live number, clock, state (display token)")],
 "spc_h": ("Interlinia, światło, rozstrzelenie", "Leading, spacing, tracking"),
 "spc": [("Interlinia", "Display 1,0 · nagłówki 1,1 · interfejs 1,25 · tekst 1,5.", "Leading", "Display 1.0 · headings 1.1 · interface 1.25 · text 1.5."),
         ("Światło", "Skala 4 · 8 · 12 · 16 · 24 · 32 · 48 · 64 · 96 px. Odstęp akapitów 0,75 em. Margines wokół nagłówka ≥ jego kap-height.", "Spacing", "Scale 4 · 8 · 12 · 16 · 24 · 32 · 48 · 64 · 96 px. Paragraph gap 0.75 em. Space around a headline ≥ its cap height."),
         ("Rozstrzelenie", "Tekst i nagłówki 0 — odstęp 80 jest już wbudowany. Wersaliki w etykietach +0,08 em. Nigdy ujemne.", "Tracking", "Text and headlines 0 — the 80 gap is built in. Capital labels +0.08 em. Never negative."),
         ("Długość wiersza", "Do 60 znaków; szerokie litery (M W) liczą się podwójnie.", "Measure", "Up to 60 characters; wide letters (M W) count double.")],
 "min_h": ("Minimalne rozmiary", "Minimum sizes"), "min_p": ("Wynikają z geometrii: kreska 70/1000 i wysokość x 395/1000. Ekran: x ≥ 6 px, wersalik ≥ 8 px. Druk: x ≥ 1,2 mm, wersalik ≥ 1,5 mm, kropka Punktu ≥ 0,25 mm.",
          "Derived from geometry: stroke 70/1000 and x-height 395/1000. Screen: x ≥ 6 px, cap ≥ 8 px. Print: x ≥ 1.2 mm, cap ≥ 1.5 mm, Punkt dot ≥ 0.25 mm."),
 "th_what": ("Co", "What"), "th_screen": ("Ekran", "Screen"), "th_print": ("Druk", "Print"),
 "mn": [("Tekst w M0 Ink Regular / Bold", "Text in M0 Ink Regular / Bold"), ("Etykieta WERSALIKAMI", "Label in CAPITALS"), ("M0 Ink Punkt", "M0 Ink Punkt")],
 "s6": ("6 · Zasady użycia", "6 · Usage rules"),
 "pair_h": ("Z czym łączyć", "What to pair with"),
 "pair_p": ("M0 Ink prowadzi nagłówki, nazwy i interfejs. Tekst ciągły — Inter Tight (standard grupy). Kod i wartości — IBM Plex Mono. Nie więcej niż trzy kroje na widok; Punkt to dawka, nie krój tekstu.",
            "M0 Ink leads headlines, names and interface. Running text — Inter Tight (group standard). Code and values — IBM Plex Mono. No more than three faces per view; Punkt is a dose, not a text face."),
 "col_h": ("Kolory i kontrast (WCAG 2.2)", "Colour and contrast (WCAG 2.2)"),
 "col_p": ("Kontrast liczony ze wzoru WCAG. AA: 4,5 : 1 dla tekstu, 3 : 1 dla dużego (≥ 24 px albo ≥ 19 px Bold). Kreska M0 Ink jest cienka, więc poniżej 24 px celuj w AAA (7 : 1).",
           "Contrast computed with the WCAG formula. AA: 4.5 : 1 for text, 3 : 1 for large (≥ 24 px or ≥ 19 px bold). The M0 Ink stroke is thin, so below 24 px aim for AAA (7 : 1)."),
 "th_pair": ("Para", "Pair"), "th_ratio": ("Kontrast", "Ratio"), "th_ok": ("Mały tekst", "Small text"), "th_ok2": ("Duży tekst", "Large text"),
 "col_src": ("Barwy akcentów to istniejące tokeny RADS: zieleń mosADD, czerwień mot3r, fiolet szkła mot3r. Ten dokument nie wprowadza nowych barw.", "Accent colours are existing RADS tokens: mosADD green, mot3r red, mot3r glass violet. This book introduces no new colours."),
 "dos_h": ("Dobrze i źle", "Do and don't"),
 "do1": ("Nagłówek w Regular lub Bold, bez dodatków", "Headline in Regular or Bold, nothing added"),
 "dn1": ("Rozciągnięcie (scaleX) — psuje kąty 45°", "Stretching (scaleX) — breaks the 45° angles"),
 "dn2": ("Sztuczne pogrubienie (text-stroke) — kreska 70 jest już policzona", "Fake bold (text-stroke) — the 70 stroke is already calculated"),
 "dn3": ("Obrys — litery są bryłą, nie linią", "Outline — letters are a solid, not a line"),
 "dn4": ("Ujemne rozstrzelenie — zlewa kreski sąsiednich liter", "Negative tracking — merges neighbouring strokes"),
 "dn5": ("Sztuczna kursywa (skos) — kąty tylko 0/45/90", "Faux italic (skew) — angles only 0/45/90"),
 "dn6": ("Cień i poświata na tekście — poza tokenem diody", "Shadow and glow on text — outside the LED token"),
 "dn7": ("Tekst ciągły w M0 Ink albo Punkcie", "Running text in M0 Ink or Punkt"),
 "do2": ("Wersaliki etykiet z rozstrzeleniem +0,08 em", "Capital labels with +0.08 em tracking"),
 "do3": ("Punkt: jedna liczba, ≥ 17 px, kolor akcentu", "Punkt: one number, ≥ 17 px, accent colour"),
 "lorem": ("Kreska 70", "Stroke 70"), "lorem_long": ("Kreska stoi na siatce.", "The stroke stands on the grid."),
 "s7": ("7 · Zastosowania", "7 · Applications"),
 "s7_p": ("Makiety z prawdziwym krojem — nie obrazki, tylko HTML z plikami kroju z tej księgi.", "Mockups with the real typeface — not pictures, HTML using the font files of this book."),
 "ap_page": ("Nagłówek strony", "Page header"), "ap_btn": ("Przycisk", "Button"), "ap_card": ("Karta", "Card"), "ap_poster": ("Plakat", "Poster"), "ap_biz": ("Wizytówka 85 × 55 mm", "Business card 85 × 55 mm"), "ap_phone": ("Ekran telefonu", "Phone screen"),
 "m_nav": ("Krój", "Typeface"), "m_hero": ("Jedna kreska. Zero krzywych.", "One stroke. No curves."), "m_hero_p": ("Darmowy krój open source z gramatyki liter logo.", "A free open-source typeface from the grammar of logo letters."),
 "m_btn1": ("POBIERZ", "DOWNLOAD"), "m_btn2": ("ŹRÓDŁO", "SOURCE"), "m_btn3": ("NIEDOSTĘPNY", "DISABLED"), "m_btn4": ("FOKUS", "FOCUS"),
 "m_card_t": ("Pamięć", "Memory"), "m_card_p": ("Liczba na żywo w matrycy punktowej, podpis w kroju tekstowym.", "A live number in the dot matrix, the caption in a text face."),
 "m_poster": ("TUSZ", "INK"), "m_poster_p": ("nowy język", "a new language"),
 "m_biz_n": ("Imię Nazwisko", "Name Surname"), "m_biz_r": ("main operator", "main operator"),
 "m_ph_t": ("Dziś", "Today"), "m_ph_l": ("AGENCI", "AGENTS"), "m_ph_row": ("Wiadomości", "Messages"), "m_ph_row2": ("Notatnik", "Notebook"), "m_ph_row3": ("Pamięć", "Memory"),
 "s8": ("8 · Pliki i licencja", "8 · Files and license"),
 "fmt_h": ("Formaty i użycie", "Formats and use"),
 "fmt": [("OTF (CFF)", "komputer, druk, programy graficzne", "desktop, print, design apps"), ("TTF", "komputer, Google Fonts, Office", "desktop, Google Fonts, Office"), ("WOFF2", "strony i aplikacje", "websites and apps")],
 "css_h": ("@font-face", "@font-face"), "npm_h": ("npm i CDN", "npm and CDN"),
 "lic_h": ("Licencja", "License"),
 "lic_p": ("SIL Open Font License 1.1, bez Reserved Font Name. Wolno używać za darmo w pracy osobistej i komercyjnej, osadzać w aplikacjach, dokumentach i stronach, kopiować i zmieniać. Zmieniony krój wydajesz na tej samej licencji i z tą samą informacją o prawach. Samego fontu nie wolno sprzedawać osobno.",
           "SIL Open Font License 1.1, with no Reserved Font Name. Free for personal and commercial use; embed it in apps, documents and websites; copy and modify it. A modified font is released under the same license with the same copyright notice. The font alone may not be sold on its own."),
 "cite_h": ("Jak cytować", "How to cite"),
 "own_h": ("Wydawca i prawa", "Publisher and rights"),
 "own_p": ("Copyright 2026 The m0.ink Project Authors. Wydawca: " + WYDAWCA + ". Krój powstał z udziałem narzędzi AI (Anthropic Claude); decyzje projektowe i gramatyka należą do zespołu m0.", "Copyright 2026 The m0.ink Project Authors. Publisher: " + WYDAWCA + ". The typeface was made with the help of AI tools (Anthropic Claude); design decisions and the grammar are the m0 team's."),

 "s12": ("12 · Znaki grupy", "12 · Group marks"),
 "s12_p": ("Wszystko 1:1 z istniejących plików RADS (animacje SMIL, kołowrót kanoniczny, ETER i jego glitch). Nic nie zostało przerysowane; gdy pliku nie ma, stoi „brak źródła”.", "Everything 1:1 from existing RADS files (SMIL animations, the canonical kolovrat, ETER and its glitch). Nothing was redrawn; where a file does not exist it says “no source”."),
 "z1": ("Triskelion → kołowrót: stany animacji", "Triskelion → kolovrat: animation states"),
 "z1_p": ("Ta sama animacja zatrzymana w 0, 25, 50, 75 i 100 % przejścia (chwila 0,3 s + p × 1,5 s). Słońce: mosADD zielone, mot3r czerwone, ETER fioletowe (ta sama animacja, barwa słońca z tokenu).", "The same animation paused at 0, 25, 50, 75 and 100 % of the transition (time 0.3 s + p × 1.5 s). Sun: mosADD green, mot3r red, ETER violet (the same animation, sun colour from the token)."),
 "z2": ("Żywa animacja: pętla i jednorazowa", "Live animation: loop and once"),
 "z3": ("Kołowrót kanoniczny", "The canonical kolovrat"),
 "z4": ("Kołowrót 10-ramienny", "The 10-arm kolovrat"),
 "z5": ("Znak ETER: ETER, 3T3R, ET3R, 3TER", "The ETER mark: ETER, 3T3R, ET3R, 3TER"),
 "z6": ("Glitch ETER → 3T3R", "Glitch ETER → 3T3R"),
 "z7": ("Rodzina znaków", "The mark family"),
 "z8": ("Zasady użycia znaków", "Usage rules for the marks"),
 "z9": ("Dobrze i źle", "Do and don't"),
 "s9": ("9 · Status wydania", "9 · Release status"),
 "s9_p": ("Stan na 15.12.2026. Każdy wiersz da się sprawdzić pod podanym adresem.", "State on 15 Dec 2026. Every row can be checked at the address given."),
 "th_what2": ("Co", "What"), "th_state2": ("Stan", "State"), "th_where": ("Gdzie", "Where"),
 "s10": ("10 · Dla programistów", "10 · For developers"),
 "s10_p": ("Wszystko, co trzeba, żeby użyć kroju w kodzie albo zbudować go od zera.", "Everything needed to use the typeface in code, or to build it from scratch."),
 "dv_ff": ("@font-face", "@font-face"), "dv_inst": ("npm i CDN", "npm and CDN"), "dv_vars": ("Zmienne CSS", "CSS variables"),
 "dv_vars_p": ("Skala z sekcji 5 jako zmienne. Plik: css/m0ink-tokens.css (w paczce npm i w repo).", "The scale of section 5 as variables. File: css/m0ink-tokens.css (in the npm package and the repo)."),
 "dv_feat": ("Funkcje OpenType", "OpenType features"),
 "dv_feat_rows": [("kern", "włączone domyślnie; kerning tylko tam, gdzie belka wisi nad pustką", "on by default; kerning only where a bar hangs over empty space"),
                  ("ss01", "t jako antena; włączenie: font-feature-settings: \"ss01\"", "t as antenna; enable with font-feature-settings: \"ss01\""),
                  ("mark, ccmp", "automatyczne: znaki łączące siadają na literach, a i j tracą kropkę pod akcentem", "automatic: combining marks attach to letters, and i and j lose their dot under an accent"),
                  ("cyfry", "wszystkie tabelaryczne (szerokość 395), bez przełącznika", "all figures are tabular (width 395), no switch")],
 "dv_synth": ("Zawsze font-synthesis: none. Krój ma prawdziwy Bold, więc przeglądarka nie ma czego dorabiać; sztuczne pogrubienie i pochylenie psują kąty 45°.", "Always set font-synthesis: none. The typeface has a real Bold, so the browser has nothing to fake; faux bold and faux italic break the 45° angles."),
 "dv_build": ("Budowa z generatora", "Building from the generator"),
 "dv_build_p": ("Każdy glif jest kodem. Ścieżka: m0ink.py (definicje glifów) → eksport-ufo.py → UFO → gftools-builder → TTF. wydanie.py składa z tego samego źródła wszystkie cztery style, OTF i WOFF2.", "Every glyph is code. The path: m0ink.py (glyph definitions) → eksport-ufo.py → UFO → gftools-builder → TTF. wydanie.py builds all four styles, OTF and WOFF2 from the same source."),
 "dv_gen": ("Jak wygląda glif", "What a glyph looks like"),
 "dv_gen_p": ("Glif to osie kresek na siatce 35. Skrypt łączy je w bryłę (skia-pathops) i tnie do szerokości; kąty inne niż 0, 45 i 90° kończą się błędem.", "A glyph is stroke axes on a grid of 35. The script merges them into one solid (skia-pathops) and clips to the width; any angle other than 0, 45 or 90° raises an error."),
 "dv_api": [("rect(x0, y0, x1, y1)", "prostokąt: pion, poziom, belka", "rectangle: stem, bar"), ("stroke(punkty)", "kreska po osi, narożniki w ostry kąt, końce ucięte", "stroke along an axis, mitred corners, butt ends"),
            ("diag(a, b)", "kreska 45° z cięciem poziomym na końcach", "45° stroke with horizontal cuts at both ends"), ("kopia(…), akc(…)", "wariant litery, litera z akcentem z tych samych kresek", "a letter variant, a letter with an accent from the same strokes")],
 "dv_test": ("Sprawdzanie", "Checks"),
 "s11": ("11 · Historia wersji", "11 · Version history"),
 "th_ver": ("Wersja", "Version"), "th_date": ("Data", "Date"), "th_chg": ("Zmiany", "Changes"),
 "ver_font": ("Krój (wersja w plikach)", "Typeface (version inside the files)"), "ver_npm": ("Paczka npm m0ink-font", "npm package m0ink-font"),
 "docnote": ("Ta księga jest złożona samym M0 Ink (Regular i Bold). Wyjątki: bloki kodu i przykłady krojów towarzyszących. To wyjątek dla dokumentu o samym kroju: w produktach tekst ciągły idzie w kroju tekstowym.", "This book is set in M0 Ink itself (Regular and Bold). Exceptions: code blocks and the companion-face examples. That is an exception for a document about the typeface itself: in products, running text goes in a text face."),
 "good": ("DOBRZE", "GOOD"), "bad": ("ŹLE", "BAD"),
 "foot": ("Księga C.I. kroju m0.ink · wersja kroju " + WERSJA + " · " + DATA, "m0.ink typeface identity book · font version " + WERSJA + " · " + DATA),
 "grp": {"lu": ("Wersaliki łacińskie", "Latin capitals"), "ll": ("Minuskuły łacińskie", "Latin lowercase"), "cu": ("Cyrylica — wersaliki", "Cyrillic capitals"), "cl": ("Cyrylica — minuskuły", "Cyrillic lowercase"),
         "num": ("Cyfry", "Figures"), "pun": ("Interpunkcja", "Punctuation"), "cur": ("Waluty", "Currencies"), "sym": ("Symbole, strzałki i matematyka", "Symbols, arrows and math"),
         "mod": ("Akcenty samodzielne i modyfikatory", "Standalone accents and modifiers"), "mark": ("Znaki łączące (na kółku ◌)", "Combining marks (on ◌)"), "spec": ("Znaki specjalne", "Special characters")},
}
def t(k, **kw):
    v = S[k]; v = v[0 if L == "pl" else 1] if isinstance(v, tuple) else v
    return v.format(**kw) if kw else v
def lang2(pl, en): return pl if L == "pl" else en
esc = html.escape

# ── dane z plików kroju ──────────────────────────────────────────────────────────────────────────────────────────────
F = A.fonty
ttf = TTFont(os.path.join(F, "ttf", "M0Ink-Regular.ttf")); ttf_b = TTFont(os.path.join(F, "ttf", "M0Ink-Bold.ttf"))
cmap = ttf.getBestCmap(); hmtx = ttf["hmtx"]; os2 = ttf["OS/2"]; hhea = ttf["hhea"]; upm = ttf["head"].unitsPerEm
def adv(ch): return hmtx[cmap[ord(ch)]][0]
def b64(path): return base64.b64encode(open(path, "rb").read()).decode()
def woff2_of(font, unicodes):
    opt = subset.Options(); opt.flavor = "woff2"; opt.layout_features = ["kern", "liga", "calt", "ccmp", "locl"]; opt.notdef_outline = True
    s = subset.Subsetter(opt); s.populate(unicodes=unicodes); s.subset(font)
    buf = io.BytesIO(); font.flavor = "woff2"; font.save(buf); return base64.b64encode(buf.getvalue()).decode()

fonts_css = ""
for fam, fil, w in [(FAMILIA, "M0Ink-Regular", 400), (FAMILIA, "M0Ink-Bold", 700), (PUNKT, "M0InkPunkt-Regular", 400), (PUNKT, "M0InkPunkt-Bold", 700)]:
    fonts_css += f'@font-face{{font-family:"{fam}";src:url(data:font/woff2;base64,{b64(os.path.join(F, "webfonts", fil + ".woff2"))}) format("woff2");font-weight:{w};font-display:block}}\n'
FT = os.path.join(SYSTEMY, "mot", "project", "fonts")
fonts_css += f'@font-face{{font-family:"Inter Tight";src:url(data:font/woff2;base64,{b64(os.path.join(FT, "InterTight-400-latin.woff2"))}) format("woff2");font-weight:400;unicode-range:U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD;font-display:block}}\n'
fonts_css += f'@font-face{{font-family:"Inter Tight";src:url(data:font/woff2;base64,{b64(os.path.join(FT, "InterTight-400-latin-ext.woff2"))}) format("woff2");font-weight:400;unicode-range:U+0100-02BA,U+02BD-02C5,U+02C7-02CC,U+02CE-02D7,U+02DD-02FF,U+0304,U+0308,U+0329,U+1D00-1DBF,U+1E00-1E9F,U+1EF2-1EFF,U+2020,U+20A0-20AB,U+20AD-20C0,U+2113,U+2C60-2C7F,U+A720-A7FF;font-display:block}}\n'
plex = TTFont(os.path.join(SYSTEMY, "mosadd", "project", "fonts", "IBMPlexMono-Regular.ttf"))
fonts_css += f'@font-face{{font-family:"IBM Plex Mono";src:url(data:font/woff2;base64,{woff2_of(plex, list(range(0x20, 0x17F)) + [0x2013, 0x2014, 0x2019, 0x201C, 0x201D, 0x2026, 0x20AC])}) format("woff2");font-weight:400;font-display:block}}\n'

# glify (nazwa → znak) do tablicy, w grupach
def kategoria(cp):
    ch = chr(cp); nm = unicodedata.name(ch, ""); cat = unicodedata.category(ch)
    if cp in (0x20, 0xA0): return "spec"
    if cp == 0x25CC: return "spec"
    if cat == "Mn": return "mark"
    if cat == "Lm" or cat == "Sk": return "mod"
    if nm.startswith("LATIN CAPITAL") : return "lu"
    if nm.startswith("LATIN SMALL"): return "ll"
    if nm.startswith("CYRILLIC CAPITAL"): return "cu"
    if nm.startswith("CYRILLIC SMALL"): return "cl"
    if cat == "Nd": return "num"
    if cat == "Sc": return "cur"
    if cat.startswith("P"): return "pun"
    if cat in ("Sm", "So"): return "sym"
    return "spec"
grupy = {k: [] for k in S["grp"]}
for cp in sorted(cmap):
    if cp == 0: continue
    grupy[kategoria(cp)].append(cp)
N_ZNAKOW = sum(len(v) for v in grupy.values())
def komorka(cp):
    ch = chr(cp); nm = unicodedata.name(ch, "U+%04X" % cp)
    shown = "\u25CC" + ch if grupa_mark else ch
    if cp == 0x20: shown = "SP"
    if cp == 0xA0: shown = "NB"
    cls = "g" + (" lab" if cp in (0x20, 0xA0) else "")
    return f'<button class="{cls}" data-cp="{cp:04X}" data-nm="{esc(nm.title())}" aria-label="{esc(nm)}"><span>{esc(shown)}</span><small>{cp:04X}</small></button>'
tab_html = ""
for k, lst in grupy.items():
    if not lst: continue
    grupa_mark = (k == "mark")
    tab_html += f'<div class="grp"><h4>{esc(t("grp")[k][0 if L=="pl" else 1])} <em>{len(lst)}</em></h4><div class="gg">' + "".join(komorka(cp) for cp in lst) + "</div></div>"

def gf_cov(name):
    p = os.path.join(A.glyphsets, name + ".nam"); tot = hit = 0
    for line in open(p, encoding="utf-8"):
        if line.startswith("0x"):
            tot += 1; hit += int(line.split()[0], 16) in cmap
    return hit, tot
gf_rows = "".join(f'<div class="gfc"><b>{n.replace("GF_", "").replace("_", " ")}</b><span>{h} / {tt}</span><i style="--w:{100*h/tt:.0f}%"></i></div>' for n in ("GF_Latin_Kernel", "GF_Latin_Core") for h, tt in [gf_cov(n)])

# języki
pok = json.load(open(os.path.join(KROJ, "project", "pokrycie.json"), encoding="utf-8"))
LN = {"am": ("amharski", "Amharic"), "ar": ("arabski", "Arabic"), "de": ("niemiecki", "German"), "en": ("angielski", "English"), "en-critical": ("angielski — zestaw krytyczny", "English — critical set"),
      "es": ("hiszpański", "Spanish"), "fa": ("perski", "Persian"), "fr": ("francuski", "French"), "ha": ("hausa", "Hausa"), "he": ("hebrajski", "Hebrew"), "hi": ("hindi", "Hindi"),
      "id": ("indonezyjski", "Indonesian"), "it": ("włoski", "Italian"), "ja": ("japoński", "Japanese"), "km": ("khmerski", "Khmer"), "ko": ("koreański", "Korean"), "mn": ("mongolski", "Mongolian"),
      "ms": ("malajski", "Malay"), "pl": ("polski", "Polish"), "pt": ("portugalski", "Portuguese"), "ru": ("rosyjski", "Russian"), "sw": ("suahili", "Swahili"), "tr": ("turecki", "Turkish"),
      "uk": ("ukraiński", "Ukrainian"), "zh": ("chiński uproszczony", "Chinese Simplified"), "zh-Hant": ("chiński tradycyjny", "Chinese Traditional")}
lang_rows = ""; brak_all = set()
for code, v in pok["jezyki"].items():
    brak = v["BRAK"]; brak_all |= set(brak)
    brak_kody = ", ".join("U+%04X" % ord(c) for c in brak)
    zap = ", ".join(sorted(k for k, n in v["pismo_zapasowe"].items() if n > 30 and k != "znaki CJK")) or ("znaki CJK" if v["pismo_zapasowe"].get("znaki CJK", 0) > 30 else "")
    pct = v["RA_wystapien_proc"]
    stan = f'<span class="ok">{t("st_full")}</span>' if pct >= 99.95 else t("st_fb", p=esc(zap) if zap else "—")
    lang_rows += (f'<tr><td><b>{code}</b> {esc(LN[code][0 if L=="pl" else 1])}</td><td>{v["znakow_roznych"]}</td><td class="bar"><i style="--w:{pct:.1f}%"></i><span>{pct:.1f} %</span></td>'
                  f'<td>{stan}</td><td class="mono">{brak_kody if brak else "—"}</td></tr>')

# anatomia: linie w px
FS = 280; BASE = 0.95 * FS
def ln(y, label, cls=""): return f'<div class="ln {cls}" style="top:{y:.1f}px"><span>{esc(label)}</span></div>'
anat_lines = (ln(0, f"{t('ln_top')} 950") + ln(BASE - 0.67 * FS, f"{t('ln_asc') if False else t('ln_asc')} 670", "k") + ln(BASE - 0.745 * FS, f"{t('ln_acc')} 745", "s")
              + ln(BASE - 0.395 * FS, f"{t('ln_x')} 395", "k") + ln(BASE, f"{t('ln_base')} 0", "k") + ln(BASE + 0.18 * FS, f"{t('ln_desc')} −180", "k") + ln(1.2 * FS, f"{t('ln_bot')} −250"))
win_a, win_d = os2.usWinAscent, os2.usWinDescent
met_vals = [str(upm), str(os2.sCapHeight), str(os2.sxHeight), "−180", "70 / 100", "35", "80", f"{os2.sTypoAscender} / {os2.sTypoDescender}", f"{win_a} / {win_d}", str(os2.sTypoAscender - os2.sTypoDescender)]
met_html = "".join(f"<tr><td>{esc(lab[0 if L=='pl' else 1])}</td><td class='mono'>{v}</td></tr>" for lab, v in zip(S["met_rows"], met_vals))

def glyph_img(fn):
    p = os.path.join(KROJ, "project", "glify", fn); s = open(p, encoding="utf-8").read()
    s = re.sub(r"<title>.*?</title>", "", s)
    return "data:image/svg+xml;base64," + base64.b64encode(s.encode("utf-8")).decode()
grid_imgs = "".join(f'<figure><img src="{glyph_img(fn)}" alt="{al}"><figcaption>{al}</figcaption></figure>' for fn, al in
                    [("U0052-R.svg", "R"), ("U0061-a.svg", "a"), ("U0067-g.svg", "g"), ("U0033-three.svg", "3")])

def bars(chars):
    mx = 760
    return "".join(f'<div class="wb"><b>{esc(c)}</b><i style="--w:{adv(c)/mx*100:.1f}%"></i><span>{adv(c)}</span></div>' for c in chars)
wid_html = f'<div class="wcol">{bars("ABCDEFGHIJKLM")}</div><div class="wcol">{bars("NOPQRSTUVWXYZ")}</div><div class="wcol">{bars("abcdefghijklm")}</div><div class="wcol">{bars("nopqrstuvwxyz")}</div>'

KERN_EX = [("To", -60), ("Ta", -60), ("T,", -120), ("T.", -120), ("P.", -80), ("F,", -80), ("r.", -80), ("LT", -90), ("LY", -90), ("AT", -40), ("TA", -40), ("FA", -40)]
ker_html = "".join(f'<div class="kp"><div class="k0">{esc(p)}</div><div class="k1">{esc(p)}</div><small>{v}</small></div>' for p, v in KERN_EX)

acc_demo = "Åå Čč Ďď Éé Ğğ Ĺĺ Ňň Őő Řř Šš Țț Ũũ Ųų Ýý Žž Ąą Ęę Łł Ńń Óó Śś Źź Żż Ǻ"
acc_demo = "ÅåČčĎďÉéĞğĹĺŇňŐőŘřŠšȚțŰűŲųÝýŽžĄąĘęŁłŃńÓóŚśŹźŻż"

# kontrast WCAG
def lum(h):
    h = h.lstrip("#"); r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)
def blend(fg, bg, a):
    f = [int(fg.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]; b_ = [int(bg.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]
    return "#%02x%02x%02x" % tuple(round(a * x + (1 - a) * y) for x, y in zip(f, b_))
def cr(a, b):
    la, lb = lum(a), lum(b); hi, lo = max(la, lb), min(la, lb); return (hi + 0.05) / (lo + 0.05)
INK, PAPER = "#0b0b0b", "#f4f3ef"
PARY = [("ink na papierze", "ink on paper", INK, PAPER), ("papier na inku", "paper on ink", PAPER, INK), ("szary 60 % na papierze", "grey 60 % on paper", blend(INK, PAPER, .6), PAPER),
        ("zieleń mosADD na inku", "mosADD green on ink", "#20c568", INK), ("zieleń mosADD na papierze", "mosADD green on paper", "#20c568", PAPER),
        ("czerwień mot3r na inku", "mot3r red on ink", "#f04a41", INK), ("czerwień mot3r na papierze", "mot3r red on paper", "#f04a41", PAPER),
        ("fiolet szkła na papierze", "glass violet on paper", "#713deb", PAPER), ("fiolet szkła na inku", "glass violet on ink", "#713deb", INK)]
def badge(r, need): return f'<span class="{"ok" if r >= need else "no"}">{"AAA" if r >= 7 and need == 4.5 else ("AA" if r >= need else lang2("nie", "fail"))}</span>'
kont_html = ""
for pl, en, fg, bg in PARY:
    r = cr(fg, bg)
    kont_html += (f'<tr><td><i class="sw" style="background:{bg};color:{fg}">Aa</i> {esc(lang2(pl, en))}</td><td class="mono">{fg} / {bg}</td><td class="mono">{r:.2f} : 1</td>'
                  f'<td>{badge(r, 4.5)}</td><td>{badge(r, 3.0)}</td></tr>')

ROLA_EN = {"Tekst": "Text", "Drobny": "Caption", "Etykieta": "Label", "Kod": "Code", "Odczyt": "Readout"}
def _sc(r):
    rola, krj, trk = r[0], r[1], r[3]
    if L == "en": rola = ROLA_EN.get(rola, rola); krj = krj.replace("WERSALIKI", "CAPITALS"); trk = trk.replace(",", ".")
    return f'<tr><td>{rola}</td><td>{krj}</td><td class="mono">{r[2]}</td><td class="mono">{trk}</td><td>{esc(r[4 if L=="pl" else 5])}</td></tr>'
sc_html = "".join(_sc(r) for r in S["sc"])
spc_html = "".join(f"<tr><td><b>{esc(r[0] if L=='pl' else r[2])}</b></td><td>{esc(r[1] if L=='pl' else r[3])}</td></tr>" for r in S["spc"])
# minima z geometrii
XH, CAP = os2.sxHeight / upm, os2.sCapHeight / upm
scr_text = math.ceil(6 / XH); scr_cap = math.ceil(8 / CAP)
pr_text_pt = math.ceil(1.2 / XH / 25.4 * 72); pr_cap_pt = math.ceil(1.5 / CAP / 25.4 * 72); pr_punkt_pt = math.ceil(0.25 / 0.056 / 25.4 * 72)
min_rows = [(S["mn"][0], f"{scr_text} px (x = {scr_text*XH:.1f} px)", f"{pr_text_pt} pt (x = {pr_text_pt*XH*25.4/72:.2f} mm)"),
            (S["mn"][1], f"{scr_cap} px (wersalik {scr_cap*CAP:.1f} px)" if L == "pl" else f"{scr_cap} px (cap {scr_cap*CAP:.1f} px)", f"{pr_cap_pt} pt"),
            (S["mn"][2], "17 px", f"{pr_punkt_pt} pt")]
min_html = "".join(f"<tr><td>{esc(a[0 if L=='pl' else 1])}</td><td class='mono'>{b_}</td><td class='mono'>{c}</td></tr>" for a, b_, c in min_rows)

# logotypy (tylko wersja wewnętrzna)
logo_html = ""
if not A.publiczna:
    def uri(p): return "data:image/svg+xml;base64," + base64.b64encode(open(p, "rb").read()).decode()
    l1 = uri(os.path.join(SYSTEMY, "mot", "project", "assets", "Znak", "mot3r-na-bieli.svg"))
    l2 = uri(os.path.join(SYSTEMY, "mosadd", "project", "assets", "Znak", "mosadd-logo-v3.svg"))
    logo_html = f'<div class="logos"><div class="lg w"><img src="{l1}" alt="mot3r"></div><div class="lg k"><img src="{l2}" alt="mosADD"></div></div>'

# wiersz „cytuj”
cite_txt = f"{WYDAWCA} (2026). {MARKA} (family: {FAMILIA}) [Typeface], version {WERSJA}. https://m0.ink/font. SIL Open Font License 1.1."
bib = f"@misc{{m0ink2026,\n  author       = {{{WYDAWCA}}},\n  title        = {{{MARKA} ({FAMILIA}) — open-source typeface}},\n  year         = {{2026}},\n  version      = {{{WERSJA}}},\n  url          = {{https://m0.ink/font}},\n  howpublished = {{{REPO}}},\n  note         = {{SIL Open Font License 1.1}}\n}}"
css_snip = ('@font-face {\n  font-family: "M0 Ink";\n  src: url("M0Ink-Regular.woff2") format("woff2");\n  font-weight: 400; font-display: swap;\n}\n'
            '@font-face {\n  font-family: "M0 Ink";\n  src: url("M0Ink-Bold.woff2") format("woff2");\n  font-weight: 700; font-display: swap;\n}\n'
            'h1 { font-family: "M0 Ink", sans-serif; font-weight: 700; }\n.antenna { font-feature-settings: "ss01"; }')
npm_snip = f'npm install {NPM}\nimport "{NPM}/css/m0ink.css";\n\n<link rel="stylesheet" href="{CDN}">'


NPMV = "1.0.4"
def _lnk(u): return f'<a href="{u}">{esc(u.replace("https://", ""))}</a>' if u else "—"
ST = [
 ("Repozytorium", "Repository", "publiczne, gałąź main: źródła, pliki, księga w docs/", "public, main branch: sources, files, book in docs/", REPO, 0),
 ("Wydanie", "Release", "v1.001 — pierwsze wydanie pod nazwą m0.ink; v1.000 to wydanie pod poprzednią nazwą, zostawione jako historia", "v1.001 — first release under the name m0.ink; v1.000 is the release under the previous name, kept as history", REPO + "/releases/tag/v1.001", 0),
 ("npm", "npm", f"{NPM} {NPMV}. Nazwa „m0ink” jest zablokowana przez npm (zbyt podobna do pakietu „ink”), a przedrostek @m0ink wymagałby osobnej organizacji. Paczka pod poprzednią nazwą jest oznaczona jako przestarzała.", f"{NPM} {NPMV}. The name “m0ink” is blocked by npm (too similar to the package “ink”), and an @m0ink scope would need a separate organisation. The package under the previous name is deprecated.", "https://www.npmjs.com/package/" + NPM, 0),
 ("CDN jsDelivr", "jsDelivr CDN", "działa: CSS i woff2 odpowiadają 200", "working: the CSS and woff2 files answer 200", CDN, 0),
 ("Google Fonts", "Google Fonts", "zgłoszone 15.12.2026 jako „Add M0 Ink”; stan: otwarte, czeka na recenzję (bez komentarzy). M0 Ink Punkt zgłosimy osobno, po przyjęciu pierwszej rodziny.", "submitted on 15 Dec 2026 as “Add M0 Ink”; state: open, awaiting review (no comments). M0 Ink Punkt will be submitted separately once the first family is accepted.", "https://github.com/google/fonts/issues/11723", 0),
 ("Fontbakery i OTS", "Fontbakery and OTS", "fontbakery 1.1.0, profil Google Fonts: 0 FAIL na plikach obu rodzin; OTS przechodzi na 12 z 12 plików (TTF, OTF, WOFF2)", "fontbakery 1.1.0, Google Fonts profile: 0 FAIL on the files of both families; OTS passes on 12 of 12 files (TTF, OTF, WOFF2)", "", 0),
 ("Nazwa", "Name", "namecheck.fontdata.com: brak fontu o nazwie „M0 Ink” (sprawdzone 15.12.2026)", "namecheck.fontdata.com: no font by the name “M0 Ink” (checked 15 Dec 2026)", "https://namecheck.fontdata.com/?q=M0%20Ink", 0),
 ("Licencja", "License", "SIL Open Font License 1.1, bez Reserved Font Name", "SIL Open Font License 1.1, with no Reserved Font Name", "https://openfontlicense.org", 0),
 ("Wydawca i prawa", "Publisher and rights", "n0_m0_r3_t3_rS inc.; copyright „The m0.ink Project Authors”; udział narzędzi AI ujawniony w zgłoszeniu do Google Fonts", "n0_m0_r3_t3_rS inc.; copyright “The m0.ink Project Authors”; the use of AI tools is disclosed in the Google Fonts submission", "", 0),
 ("Strona m0.ink/font", "Page m0.ink/font", "gotowa (podgląd, pole „wpisz tekst”, pobieranie), czeka na wydanie: m0.ink wskazuje dziś na parking rejestratora", "ready (preview, type tester, download), waiting to be published: m0.ink points to the registrar's parking page today", "", 1),
 ("Promocja", "Promotion", "plan i teksty gotowe po angielsku; niczego nie opublikowano na kontach społecznościowych", "plan and texts ready in English; nothing has been posted on social accounts", "", 1),
]
status_html = "".join(f'<tr><td><b>{esc(lang2(a, b_))}</b></td><td>{esc(lang2(c, d))}</td><td>{_lnk(u)}</td></tr>' for a, b_, c, d, u, intern in ST if not (A.publiczna and intern))
VER_FONT = [
 ("1.001", "2026-12-15", "Nazwa m0.ink (rodzina „M0 Ink”), licencja OFL 1.1 bez Reserved Font Name, wydawca n0_m0_r3_t3_rS inc.; źródła w układzie Google Fonts (UFO + config.yaml); księga C.I.", "Name m0.ink (family “M0 Ink”), OFL 1.1 license with no Reserved Font Name, publisher n0_m0_r3_t3_rS inc.; sources in the Google Fonts layout (UFO + config.yaml); the identity book."),
 ("1.000", "2026-12-15", "Pierwsze wydanie publiczne (pod poprzednią nazwą): 424 znaki, GF Latin Kernel i Core komplet, Bold dla obu rodzin, kotwice akcentów (mark, ccmp), metryki Google Fonts, TTF, OTF i WOFF2, npm i CDN.", "First public release (under the previous name): 424 characters, GF Latin Kernel and Core complete, Bold for both families, accent anchors (mark, ccmp), Google Fonts metrics, TTF, OTF and WOFF2, npm and CDN."),
 ("0.300", "2026-12-09", "Punkt jako krój wyświetlacza: liczby, stany i dioda; rozmiary od 17 px.", "Punkt as the display face: numbers, states and the LED; sizes from 17 px."),
 ("0.200", "2026-12-07", "Punkt: m M w W ш Ш щ Щ w osi (9 kolumn kropek); przegląd 26 języków, Ø ø i akcent U+0301.", "Punkt: m M w W ш Ш щ Щ on the axis (9 columns of dots); review of 26 languages, Ø ø and the accent U+0301."),
 ("0.100", "2026-12-06", "Pierwszy alfabet z gramatyki liter logo: łacina, cyrylica ru, uk, mn, waluty i typografia; odmiana Punkt i ss01 (t jako antena); 303 znaki.", "The first alphabet from the logo letter grammar: Latin, Cyrillic ru, uk, mn, currencies and typography; the Punkt cut and ss01 (t as antenna); 303 characters."),
]
VER_NPM = [
 ("1.0.4", "2026-12-15", "Zmienne CSS (css/m0ink-tokens.css), sekcje Status, Dla programistów i Historia w księdze.", "CSS variables (css/m0ink-tokens.css), the Status, For developers and History sections of the book."),
 ("1.0.3", "2026-12-15", "Czyszczenie źródeł i dokumentacji z poprzedniej nazwy; generator m0ink.py.", "Sources and docs cleaned of the previous name; the generator is m0ink.py."),
 ("1.0.2", "2026-12-15", "README z obrazami po bezwzględnych adresach, księga C.I. w docs/.", "README with absolute image URLs, the identity book in docs/."),
 ("1.0.1", "2026-12-15", "Pierwsza wersja pod nazwą m0ink-font: CSS, WOFF2, licencja.", "First version under the name m0ink-font: CSS, WOFF2, license."),
]
def _vt(rows): return "".join(f'<tr><td class="mono"><b>{v}</b></td><td class="mono">{d}</td><td>{esc(lang2(pl, en))}</td></tr>' for v, d, pl, en in rows)
ver_font_html, ver_npm_html = _vt(VER_FONT), _vt(VER_NPM)
tok = ""
for cand in (os.path.join(KROJ, "project", "m0ink-tokens.css"), os.path.join(TU, "..", "..", "css", "m0ink-tokens.css"), os.path.join(TU, "..", "css", "m0ink-tokens.css")):
    if os.path.exists(cand): tok = open(cand, encoding="utf-8").read(); break
GEN_SNIP = ('g("H", "H", 430).rect(0, 0, 70, 670).rect(360, 0, 430, 670).rect(0, 300, 430, 370)\\n'
            'g("O", "O", 430).stroke([(135, 635), (295, 635), (395, 535), (395, 135), (295, 35), (135, 35), (35, 135), (35, 535)], closed=True)\\n'
            'g("K", "K", 430).rect(0, 0, 70, 670).diag((35, 335), (370, 670)).diag((35, 335), (370, 0))').replace("\\n", "\n")
BUILD_SNIP = ("git clone https://github.com/Hei33enberg/m0ink-font && cd m0ink-font\npython -m venv .venv && .venv/Scripts/activate      # Linux/macOS: source .venv/bin/activate\n"
              "pip install -r requirements.txt gftools\n\npython sources/narzedzia/eksport-ufo.py sources 979 250   # m0ink.py -> sources/M0Ink-*.ufo\n"
              "gftools-builder sources/config.yaml                  # UFO -> fonts/ttf/M0Ink-Regular.ttf, M0Ink-Bold.ttf\npython sources/narzedzia/wydanie.py .                # all four styles -> fonts/ttf, otf, webfonts")
TEST_SNIP = ("fontbakery check-googlefonts fonts/ttf/M0Ink-Regular.ttf fonts/ttf/M0Ink-Bold.ttf\npython -c \"import ots; print(ots.sanitize('fonts/webfonts/M0Ink-Bold.woff2', capture_output=True).returncode)\"   # 0 = OK")
feat_html = "".join(f'<tr><td class="mono"><b>{a}</b></td><td>{esc(lang2(b_, c))}</td></tr>' for a, b_, c in S["dv_feat_rows"])
api_html = "".join(f'<tr><td class="mono"><b>{esc(a)}</b></td><td>{esc(lang2(b_, c))}</td></tr>' for a, b_, c in S["dv_api"])
tw_snip = "// tailwind.config.js\nmodule.exports = { theme: { extend: { fontFamily: {\n  m0ink: ['\"M0 Ink\"', 'sans-serif'],\n  punkt: ['\"M0 Ink Punkt\"', 'monospace'],\n} } } };"

# ══ 12 · ZNAKI GRUPY (tylko wersja wewnętrzna; wszystko 1:1 z istniejących plików RADS, zero rysowania) ═══════════════════════════════════
def _b(*p): return open(os.path.join(SYSTEMY, *p), "rb").read()
def _u(b, mime="image/svg+xml"): return f"data:{mime};base64," + base64.b64encode(b).decode()
def znaki_grupy():
    ET_FIOLET = "#723ceb"                                        # token app-iridescent (3T3R, hsl 258 81% 58%) — słońce ETER
    BG = [("czerni", "czerń", "black"), ("bieli", "biel", "white")]
    def anim(marka, rodzaj, tlo):                                 # rodzaj: petla | raz | slonce-10
        if marka == "mosadd": return _b("mosadd", "project", "identyfikacja", "animacja-mo", f"mosadd-mo-{rodzaj}-na-{tlo}.svg")
        raw = _b("mot", "project", "assets", "Znak", "animacja-mo", f"mot3r-mo-{rodzaj}-na-{tlo}.svg")
        return raw if marka == "mot3r" else raw.replace(b"#f04a41", ET_FIOLET.encode()).replace(b"#F04A41", ET_FIOLET.encode())
    MARKI = [("mosadd", "mosADD", "#20c568"), ("mot3r", "mot3r", "#f04a41"), ("eter", "ETER", "#723CEB")]
    # stany 0/25/50/75/100 %: ta sama animacja zatrzymana w chwili 0,3 s + p × 1,5 s (render przeglądarką, bez rysowania)
    from playwright.sync_api import sync_playwright
    PS = (0, .25, .5, .75, 1)
    stany = {}
    with sync_playwright() as pw:
        br = pw.chromium.launch(headless=True); pg = br.new_page(viewport={"width": 200, "height": 200}, device_scale_factor=2)
        for m, _, _ in MARKI:
            for tl, _, _ in BG:
                svg = anim(m, "raz", tl).decode("utf-8").replace('width="128" height="128"', 'width="96" height="96"')
                pg.set_content(f'<body style="margin:0">{svg}</body>')
                for pr in PS:
                    pg.evaluate("t=>{const s=document.querySelector('svg');s.pauseAnimations();s.setCurrentTime(t)}", 0.3 + 1.5 * pr + (0.02 if pr == 1 else 0))
                    pg.wait_for_timeout(40)
                    stany[(m, tl, pr)] = pg.locator("svg").screenshot(type="png")
        br.close()
    img = lambda b, w, h=None, mime="image/svg+xml", extra="": f'<img src="{_u(b, mime)}" width="{w}"' + (f' height="{h}"' if h else "") + f' alt="" {extra}>'
    # A — stany
    rows = ""
    for m, nm, sun in MARKI:
        for tl, tlpl, tlcss in BG:
            rows += f'<tr><td><b>{nm}</b> · {lang2("na " + tlpl + "ni" if tl == "czerni" else "na bieli", "on " + ("black" if tl == "czerni" else "white"))}<br><small>{sun}</small></td>' + "".join(
                f'<td class="stc">{img(stany[(m, tl, pr)], 96, 96, "image/png")}</td>' for pr in PS) + "</tr>"
    sta = f'<div class="tw"><table class="ant"><thead><tr><th>{lang2("Znak", "Mark")}</th>' + "".join(f"<th>{int(pr*100)} %</th>" for pr in PS) + f'</tr></thead><tbody>{rows}</tbody></table></div>'
    # B — żywe: pętla 4 s i jednorazowa 1,5 s, 48 i 24 px
    rows = ""
    for m, nm, sun in MARKI:
        for tl, tlpl, tlcss in BG:
            cells = "".join(f'<td class="stc">{img(anim(m, rz, tl), 48)}</td><td class="stc">{img(anim(m, rz, tl), 24)}</td>' for rz in ("petla", "raz"))
            rows += f'<tr><td><b>{nm}</b> · {lang2("czerń" if tl == "czerni" else "biel", "black" if tl == "czerni" else "white")}</td>{cells}</tr>'
    zyw = (f'<div class="tw"><table class="ant"><thead><tr><th>{lang2("Znak", "Mark")}</th><th>{lang2("pętla 4 s · 48 px", "loop 4 s · 48 px")}</th><th>24 px</th>'
           f'<th>{lang2("jednorazowa 1,5 s · 48 px", "once 1.5 s · 48 px")}</th><th>24 px</th></tr></thead><tbody>{rows}</tbody></table></div>')
    # C — kołowrót kanoniczny i 10-ramienny
    kan = _b("mosadd", "project", "assets", "Znak", "kolowrot-kanon-mot3r.svg")
    syg_c, syg_b = _b("mot", "project", "assets", "Znak", "sygnet-na-czerni.svg"), _b("mot", "project", "assets", "Znak", "sygnet-na-bieli.svg")
    sygm_c, sygm_b = _b("mot", "project", "assets", "Znak", "sygnet-maly-na-czerni.svg"), _b("mot", "project", "assets", "Znak", "sygnet-maly-na-bieli.svg")
    kt = (f'<div class="znt"><div class="zk" style="background:#0b0b0b">{img(kan, 120, 120)}</div><p><b>{lang2('kanon','canon')}</b> {lang2("8 ramion co 45°, słońce z gradientu rodziny (bez tła)", "canonical, 8 arms every 45°, family gradient sun (no background)")}</p></div>'
          f'<div class="znt"><div class="zk">{img(syg_c, 120, 120)}</div><p>{lang2("sygnet na czerni (od 64 px)", "sygnet on black (from 64 px)")}</p></div>'
          f'<div class="znt"><div class="zk">{img(syg_b, 120, 120)}</div><p>{lang2("sygnet na bieli (od 64 px)", "sygnet on white (from 64 px)")}</p></div>'
          f'<div class="znt"><div class="zk">{img(sygm_c, 32, 32)} {img(sygm_b, 32, 32)}</div><p>{lang2("sygnet mały, do 32 px (środek jednolity)", "small sygnet, up to 32 px (solid centre)")}</p></div>')
    k10 = ""
    for m, nm, sun in MARKI:
        k10 += (f'<div class="znt"><div class="zk">{img(anim(m, "slonce-10", "czerni"), 96, 96)} {img(anim(m, "slonce-10", "bieli"), 96, 96)}</div>'
                f'<p><b>{nm}</b> · 10 {lang2("ramion", "arms")} · {sun}<br>{img(anim(m, "slonce-10", "czerni"), 24, 24)} {img(anim(m, "slonce-10", "bieli"), 24, 24)}</p></div>')
    # D — formy znaku eter
    E = ("3t3r", "project", "assets", "Znak")
    et_c, et_b = _b(*E, "eter-na-czerni.svg"), _b(*E, "eter-na-bieli.svg")
    k1, k2, k3 = (_b(*E, f"eter-glitch-klatka-{i}.svg") for i in (1, 2, 3))
    glitch = _b(*E, "eter-glitch-na-czerni.svg")
    ET = (f'<div class="znt w"><div class="zk" style="background:#000">{img(et_c, None, 32)} {img(et_c, None, 160)}</div><p><b>ETER</b> · {lang2("na czerni, 32 px i duży", "on black, 32 px and large")}</p></div>'
          f'<div class="znt w"><div class="zk" style="background:#fff">{img(et_b, None, 32)} {img(et_b, None, 160)}</div><p><b>ETER</b> · {lang2("na bieli, 32 px i duży", "on white, 32 px and large")}</p></div>'
          f'<div class="znt w"><div class="zk" style="background:#000">{img(k3, None, 32)} {img(k3, None, 160)}</div><p><b>3T3R</b> · {lang2("klatka 3 glitcha, na czerni, 32 px i duży", "glitch frame 3, on black, 32 px and large")}</p></div>'
          f'<div class="znt w brak"><div class="zk"><span>{lang2("brak źródła", "no source")}</span></div><p><b>3T3R</b> {lang2("na bieli", "on white")}: {lang2("w RADS jest tylko na czerni", "RADS has it on black only")}</p></div>'
          f'<div class="znt w brak"><div class="zk"><span>{lang2("brak źródła", "no source")}</span></div><p><b>ET3R</b> · {lang2("nie ma wektora; w kanonie są ETER i 3T3R", "no vector exists; the canon has ETER and 3T3R")}</p></div>'
          f'<div class="znt w brak"><div class="zk"><span>{lang2("brak źródła", "no source")}</span></div><p><b>3TER</b> · {lang2("nie ma wektora (jest tylko szkic zapisu „3†ER” w tekstach)", "no vector exists (only a text sketch “3†ER”)")}</p></div>')
    GL = (f'<div class="znt w"><div class="zk" style="background:#000">{img(k1, None, 110)} {img(k2, None, 110)} {img(k3, None, 110)}</div><p>{lang2("glitch ETER → 3T3R: klatki 1, 2, 3", "glitch ETER → 3T3R: frames 1, 2, 3")}</p></div>'
          f'<div class="znt w"><div class="zk" style="background:#000">{img(glitch, None, 110)}</div><p>{lang2("ten sam glitch żywy (pętla co 6 s)", "the same glitch, live (6 s loop)")}</p></div>')
    # E — rodzina na jednej linii
    ml, mb = _b("mosadd", "project", "assets", "Znak", "mosadd-logo-v3-na-czerni.svg"), _b("mosadd", "project", "assets", "Znak", "mosadd-logo-v3-na-bieli.svg")
    tl_, tb_ = _b("mot", "project", "assets", "Znak", "mot3r-na-czerni.svg"), _b("mot", "project", "assets", "Znak", "mot3r-na-bieli.svg")
    FAM = (f'<div class="znt w"><div class="zk" style="background:#000">{img(ml, None, 56)} {img(tl_, None, 56)} {img(et_c, None, 56)}</div><p>{lang2("rodzina na czerni: mosADD · mot3r · ETER", "the family on black: mosADD · mot3r · ETER")}</p></div>'
           f'<div class="znt w"><div class="zk" style="background:#fff">{img(mb, None, 56)} {img(tb_, None, 56)} {img(et_b, None, 56)}</div><p>{lang2("rodzina na bieli", "the family on white")}</p></div>')
    # F — zasady (wartości z README RADS: mosadd/project/identyfikacja, mot/project/assets/Znak, 3t3r/project/assets/Znak; „propozycja księgi” = brak w kanonie)
    PR = lang2("propozycja księgi, do akceptacji", "book proposal, to be accepted")
    zas = [
      ("Triskelion → kołowrót (animacja)", "Triskelion → kolovrat (animation)",
       "pokazany w 48 i 24 px; poniżej 24 px — sygnet statyczny, nie ruch. Pętla 4 s (0,6 triskelion · 1,4 przejście · 0,6 kołowrót · 1,4 powrót) albo jednorazowa 1,5 s (start 0,3 s, zostaje kołowrót); przy „ogranicz ruch” stoi kołowrót. Obraca się tylko kołowrót.",
       "shown at 48 and 24 px; below 24 px use the static sygnet, not motion. Loop 4 s (0.6 triskelion · 1.4 transition · 0.6 kolovrat · 1.4 back) or once 1.5 s (start 0.3 s, stays the kolovrat); under “reduce motion” the kolovrat stands still. Only the kolovrat turns.",
       "2 kreski kołowrotu (35 j. pola kanonu) — " + "propozycja księgi", "2 strokes of the kolovrat (35 units of the canon field) — book proposal",
       "mosADD #20c568 · mot3r #f04a41 · ETER #723CEB (słońce); tusz #f2f2f2 / #0e1b16 (mosADD), #fff / #000 (mot3r)", "mosADD #20c568 · mot3r #f04a41 · ETER #723CEB (sun); ink #f2f2f2 / #0e1b16 (mosADD), #fff / #000 (mot3r)"),
      ("Kołowrót kanoniczny", "Canonical kolovrat",
       "sygnet pełny od 64 px; sygnet mały do 32 px (środek jednolity); najmniej 16 px (oczko ma tam ~3 px). Pole 167,5: pierścień oś r 28,65 (otwór 19,9, zewnątrz 37,4), kreska 17,5, słońce r 26,8 = 32 % pudełka, 8 ramion co 45°.",
       "full sygnet from 64 px; small sygnet up to 32 px (solid centre); at least 16 px (the eye is ~3 px there). Field 167.5: ring axis r 28.65 (hole 19.9, outside 37.4), stroke 17.5, sun r 26.8 = 32 % of the box, 8 arms every 45°.",
       "mosADD: 2 kreski (28 u) z każdej strony; dla samego kołowrotu — 2 kreski (35 j.) " + "(propozycja księgi)", "mosADD: 2 strokes (28 u) on each side; for the kolovrat alone — 2 strokes (35 units) (book proposal)",
       "słońce mot3r #f04a41 (statyczne), mosADD #20c568; kanon bez tła ma słońce z gradientu rodziny hsl(258 81% 58%) → hsl(308 48% 52%)", "mot3r sun #f04a41 (static), mosADD #20c568; the background-free canon uses the family gradient hsl(258 81% 58%) → hsl(308 48% 52%)"),
      ("Kołowrót 10-ramienny", "10-arm kolovrat",
       "to samo ramię kanonu 1:1 powtórzone co 36° (Octopus vulgaris); to jedyna zmiana wobec kanonu. Min. jak kanon: pełny od 64 px, najmniej 16 px.",
       "the same canon arm repeated 1:1 every 36° (Octopus vulgaris); the only change from the canon. Minimum as the canon: full from 64 px, at least 16 px.",
       "jak kanon " + "(propozycja księgi)", "as the canon (book proposal)",
       "mosADD #20c568 · mot3r #f04a41 · ETER #723CEB", "mosADD #20c568 · mot3r #f04a41 · ETER #723CEB"),
      ("ETER i 3T3R ", "ETER and 3T3R ",
       "litery złączone jak w „†3R” z mot3r; krzyż † jako T wystaje nad linię (od y 30) i pod nią (do 257,5); pierwsza litera E jest lustrem „3”. Pokazany w 32 px i dużo większy; zasady minimalnego rozmiaru w kanonie nie ma — 32 px sprawdzone na zrzutach, poniżej tylko sigil.",
       "letters joined as in “†3R” of mot3r; the cross † as T rises above the line (from y 30) and below it (to 257.5); the E letters are mirrored “3”. Shown at 32 px and much larger; the canon has no minimum-size rule — 32 px checked on the screenshots, below that only the sigil.",
       "2 kreski liter (35 j. pola znaku) " + "(propozycja księgi)", "2 letter strokes (35 units of the mark field) (book proposal)",
       "znak jednobarwny: biel na czerni, czerń na bieli; glitch w fiolecie hsl(258 81% 58%)", "single-colour mark: white on black, black on white; the glitch in violet hsl(258 81% 58%)"),
    ]
    zrows = "".join(f'<tr><td><b>{lang2(a, b_)}</b></td><td>{esc(lang2(c, d))}</td><td>{esc(lang2(e, f))}</td><td>{esc(lang2(g, h))}</td></tr>' for a, b_, c, d, e, f, g, h in zas)
    zasady = (f'<div class="tw"><table><thead><tr><th>{lang2("Znak", "Mark")}</th><th>{lang2("Rozmiar i ruch", "Size and motion")}</th><th>{lang2("Pole ochronne", "Clear space")}</th><th>{lang2("Barwy", "Colours")}</th></tr></thead><tbody>{zrows}</tbody></table></div>'
              f'<p class="note">{lang2("Źródła reguł: README w systemy/mosadd/project/identyfikacja, systemy/mot/project/assets/Znak i systemy/3t3r/project/assets/Znak. Wiersze oznaczone „propozycja księgi” uzupełniają kanon i czekają na akceptację.", "Sources of the rules: the READMEs in systemy/mosadd/project/identyfikacja, systemy/mot/project/assets/Znak and systemy/3t3r/project/assets/Znak. Rows marked “book proposal” add to the canon and await acceptance.")}</p>')
    # G — dobrze / źle (te same pliki, zmieniony tylko CSS)
    ref = img(et_c, None, 56)
    def ex(cls, cap, good=False, inner=None):
        if inner is None: inner = img(et_c, None, 56, extra='class="%s"' % cls)
        etk = esc(t("good") if good else t("bad"))
        return ('<div class="dd %s"><div class="ex zex" style="background:#000">' % ("do" if good else "dn")) + inner + '</div><div class="cap"><b>' + etk + "</b> " + esc(cap) + "</div></div>"
    dd = (ex("", lang2("Znak w oryginale, z polem ochronnym 2 kresek", "The mark as is, with a 2-stroke clear space"), True, f'<span class="pole">{ref}</span>')
          + ex("zx1", lang2("Rozciągnięcie", "Stretching")) + ex("zx2", lang2("Obrót całego znaku", "Rotating the whole mark"))
          + ex("zx3", lang2("Zła barwa (inny kolor niż biel/czerń/słońce marki)", "Wrong colour (not white/black/the brand sun)")) + ex("zx4", lang2("Cień i poświata", "Shadow and glow"))
          + ex("zx5", lang2("Przezroczystość — znak ma być pełny", "Transparency — the mark must be solid")) + ex("zx6", lang2("Poniżej minimum", "Below the minimum")))
    return dict(sta=sta, zyw=zyw, kt=kt, k10=k10, et=ET, gl=GL, fam=FAM, zas=zasady, dd=dd)
ZG = {} if A.publiczna else znaki_grupy()

nav_ids = ["idea", "znaki", "jezyki", "siatka", "skala", "zasady", "uzycie", "pliki", "status", "dev", "historia"] + ([] if A.publiczna else ["znakigrupy"])
nav_html = "".join(f'<a href="#{i}">{esc(n[0 if L=="pl" else 1])}</a>' for i, n in zip(nav_ids, S["nav"][:len(nav_ids)]))
do_dn = [("do", t("do1"), f'<p class="d1">{esc(t("lorem"))}</p>'),
         ("dn", t("dn1"), f'<p class="d1 x1">{esc(t("lorem"))}</p>'), ("dn", t("dn2"), f'<p class="d1 x2">{esc(t("lorem"))}</p>'), ("dn", t("dn3"), f'<p class="d1 x3">{esc(t("lorem"))}</p>'),
         ("dn", t("dn4"), f'<p class="d1 x4">{esc(t("lorem"))}</p>'), ("dn", t("dn5"), f'<p class="d1 x5">{esc(t("lorem"))}</p>'), ("dn", t("dn6"), f'<p class="d1 x6">{esc(t("lorem"))}</p>'),
         ("dn", t("dn7"), f'<p class="d7">{(esc(t("lorem_long")) + " ") * 4}</p>'),
         ("do", t("do2"), f'<p class="d2">{esc(t("m_btn1"))} · {esc(t("m_btn2"))} · {esc(t("m_ph_l"))}</p>'), ("do", t("do3"), '<p class="d3">1 024</p>')]
dd_html = "".join(f'<div class="dd {k}"><div class="ex">{ex}</div><div class="cap"><b>{esc(t("good") if k == "do" else t("bad"))}</b> {esc(cap)}</div></div>' for k, cap, ex in do_dn)

HTML = open(os.path.join(TU, "ksiega-ci.tpl.html"), encoding="utf-8").read()
rep = {
 "%%LANG%%": L, "%%FONTS%%": fonts_css, "%%MARKA%%": MARKA, "%%FAMILIA%%": FAMILIA, "%%PUNKT%%": PUNKT, "%%WERSJA%%": WERSJA, "%%DATA%%": DATA, "%%WYDAWCA%%": WYDAWCA,
 "%%NAV%%": nav_html, "%%LOGOS%%": logo_html, "%%TAB%%": tab_html, "%%GF%%": gf_rows, "%%LANGROWS%%": lang_rows, "%%ANAT%%": anat_lines, "%%MET%%": met_html, "%%GRIDIMGS%%": grid_imgs,
 "%%WID%%": wid_html, "%%KER%%": ker_html, "%%ACC%%": acc_demo, "%%KONT%%": kont_html, "%%SC%%": sc_html, "%%SPC%%": spc_html, "%%MIN%%": min_html, "%%DD%%": dd_html,
 "%%CSS%%": esc(css_snip), "%%STATUS%%": status_html, "%%VERFONT%%": ver_font_html, "%%VERNPM%%": ver_npm_html, "%%TOK%%": esc(tok), "%%GENS%%": esc(GEN_SNIP), "%%BUILDS%%": esc(BUILD_SNIP), "%%TESTS%%": esc(TEST_SNIP), "%%FEAT%%": feat_html, "%%API%%": api_html, "%%TW%%": esc(tw_snip), "%%NPM%%": esc(npm_snip), "%%CITE%%": esc(cite_txt), "%%BIB%%": esc(bib), "%%REPO%%": REPO, "%%NZ%%": str(N_ZNAKOW),
 "%%FMT1%%": esc(S["fmt"][0][1 if L=="pl" else 2]), "%%FMT2%%": esc(S["fmt"][1][1 if L=="pl" else 2]), "%%FMT3%%": esc(S["fmt"][2][1 if L=="pl" else 2]),
 "%%ZG_STA%%": ZG.get("sta",""), "%%ZG_ZYW%%": ZG.get("zyw",""), "%%ZG_KT%%": ZG.get("kt",""), "%%ZG_K10%%": ZG.get("k10",""), "%%ZG_ET%%": ZG.get("et",""), "%%ZG_GL%%": ZG.get("gl",""), "%%ZG_FAM%%": ZG.get("fam",""), "%%ZG_ZAS%%": ZG.get("zas",""), "%%ZG_DD%%": ZG.get("dd",""),
 "%%BRAK%%": " ".join(sorted(brak_all - {"\ua95f"})),
}
for k in S: pass
def tr(m):
    key = m.group(1); v = t(key) if key in S else m.group(0)
    return v
HTML = re.sub(r"%T:([a-z0-9_]+)%", tr, HTML)
HTML = re.sub(r"%TN:([a-z0-9_]+)%", lambda m: t(m.group(1), n=N_ZNAKOW), HTML)
HTML = HTML.replace("%TS3%", t("s3_p", zr=esc(pok["zrodlo"]))).replace("%TREST%", t("rest", l="").replace(": .", ".")) if False else HTML
HTML = HTML.replace("%TS3%", t("s3_p", zr=esc(pok["zrodlo"])))
HTML = HTML.replace("%TREST%", t("rest", l=", ".join("U+%04X" % ord(c) for c in sorted(brak_all - {"\ua95f"}))))
for k, v in rep.items(): HTML = HTML.replace(k, v)
if A.publiczna: HTML = re.sub(r"<!--ZG-->.*?<!--/ZG-->", "", HTML, flags=re.S)
else: HTML = HTML.replace("<!--ZG-->", "").replace("<!--/ZG-->", "")
left = re.findall(r"%%[A-Z0-9]+%%|%T[A-Z]*:?[a-z0-9_]*%", HTML)
if left: print("NIEPODMIENIONE:", sorted(set(left))[:20]); sys.exit(1)
if A.publiczna:    # bez wewnętrznych numerów decyzji i nazw systemów grupy
    for a, b_ in [(" (decisions D43.404 and D43.417)", ""), (" (decyzje D43.404 i D43.417)", ""), ("existing RADS tokens", "existing group tokens"), ("istniejące tokeny RADS", "istniejące tokeny grupy")]:
        HTML = HTML.replace(a, b_)
    assert "D43." not in HTML and "RADS" not in HTML, re.findall(r".{30}(?:D43\.|RADS).{30}", HTML)[:3]
os.makedirs(os.path.dirname(os.path.abspath(A.wy)), exist_ok=True)
open(A.wy, "w", encoding="utf-8", newline="\n").write(HTML)
print("księga:", A.wy, round(len(HTML) / 1024), "KB", "znaków", N_ZNAKOW)

if A.pdf:
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True); pg = b.new_page(viewport={"width": 1280, "height": 900})
        pg.goto("file:///" + os.path.abspath(A.wy).replace("\\", "/")); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(800)
        pg.pdf(path=A.pdf, format="A4", landscape=True, print_background=True, prefer_css_page_size=True)
        b.close()
    print("pdf:", A.pdf, round(os.path.getsize(A.pdf) / 1024), "KB")
