# Gramatyka kroju RA Znak (D43.404) — spisana z liter logo, zanim powstał pierwszy glif

Źródło jedyne: wektory logo w RADS, nie PNG.
- `systemy/mot/project/assets/Znak/mot3r-na-bieli.svg` (m꥟†3R, kanon v4) — litery **m, †, 3, R** i słońce **꥟**
- `systemy/mosadd/project/assets/Znak/mosadd-logo-v3.svg` (m꥟sADD) — litery **m, s, A, D**

Skala: 1 px logo = 4 jednostki kroju (UPM 1000). Wszystkie liczby niżej są w jednostkach kroju, linia bazowa = 0.

## 1. Kreska

| Reguła | Wartość | Skąd |
|---|---|---|
| Jedna grubość, wszędzie | **70** (17,5 px logo) | każdy prostokąt m, s, 3, R, †; `stroke-width="17.5"` A i D |
| Kierunki | tylko **0°, 90° i 45°** | pozioma/pionowa wszędzie; 45° = noga R, ścięcia A i D |
| Kreska 45° | grubość 70 mierzona prostopadle (poziomo 99) | noga R: krawędzie x+y = 320,5 i 419,5 |
| Końce | **ucięte** (butt), prostopadle do kreski; kreska 45° kończy się cięciem poziomym na linii | `stroke-linecap="butt"`, noga R ucięta poziomo |
| Łuków brak | litera nie ma ani jednej krzywej; jedyna krzywa to słońce ꥟, które jest **znakiem, nie literą** | — |

## 2. Wysokości

| Linia | Wartość | Skąd |
|---|---|---|
| Wersaliki i cyfry | **670** | 3, R, A, D: y 45 → 212,5 |
| Minuskuły (x) | **395** | m i s: y 113,75 → 212,5 |
| Poprzeczka wersalików | środek **335** (300–370) = środek wersalika | poprzeczka A, środek 3, dno brzuszka R, ramię † |
| Poprzeczka minuskuł | środek **197,5** (162,5–232,5) = środek x | środkowa kreska s |
| Wydłużenia dolne | **−180** (minuskuły g j p q y, ogonek) | dół † (y 257,5) |
| Noga R | **−120** | noga R (y 242,5) — podpis litery, tylko R i ogon Q |
| Nadwyżka nad wersalik | **730** tylko † | góra † (y 30) |
| Krótki pion m | kończy się **180** nad linią (54 % wysokości od góry) | środkowa noga m do y 167,5; M i w biorą tę samą proporcję |

## 3. Narożniki — dwa charaktery, oba z logo

1. **Kąt prosty** (mot3r): m, 3, R, s, prostokątny brzuszek R. Domyślny dla wszystkich minuskuł (jak m i s)
   i dla liter prostych i półotwartych: B E F H I K L M N P R T Z, 2 3 4 5 7.
2. **Ścięcie 45°** (mosADD): wierzchołek A, prawe narożniki D. Ścięcie ma **100** na linii środka kreski.
   Stosowane tylko tam, gdzie łacińska litera ma pełny łuk na zewnątrz: **A C D G J O Q S U** i cyfry **0 6 8 9**.
   Minuskuły nie dostają ścięć (w logo m i s są proste).

Ostrych zakończeń w szpic nie ma poza tym, co daje 45°: V, v, Y spotykają się kątem 90° jak ścięcia (dwie kreski 45°).

## 4. Otwarte kształty i lustro

- **3 jest otwarte z lewej, a środkowa kreska jest krótsza** (zaczyna się 180 od lewej krawędzi). **E = lustro 3**:
  środkowa kreska od pnia do 215 (395 − 180). F = E bez dolnej belki.
- **† to t**: minuskuła t jest krzyżem (pień i belka na wysokości x), † pod U+2020 to krzyż z logo 1:1 (z nadwyżkami).
- **Noga R** wychodzi z punktu, w którym oś pnia przecina oś poprzeczki (35, 335), i schodzi 45° pod linię.
  Ta sama oś daje ramiona K i k (od środka wysokości).
- **Ukos złożony**: tam, gdzie łacina ma ukos stromszy niż 45° (N, X, Z, /, %, x, z), ukos ma **dokładnie 45°**
  i łączy się z pionami. N, X, Z i / mają ten sam ukos (35, 515) → (395, 155).

## 5. Szerokości i odstępy

| Grupa | Szerokość bryły | Skąd |
|---|---|---|
| Wersaliki wąskie | **395** (E F L S, cyfry) | 3 |
| Wersaliki zwykłe | **430** (A B C D G H K N O P Q R T U V X Y Z) | A, D, R (107,5 px) |
| Szerokie | **670** (M W m w) = wysokość wersalika | m |
| Minuskuły | **395** (kwadrat x × x) | s |
| Odstęp między bryłami | **80** = po 40 z każdej strony | 20 px między każdą parą liter w obu logo |

## 6. Słońce ꥟ (U+A95F)

Osobny znak, nie litera. Ścieżka 1:1 z logo (pierścień z ośmioma ramionami, 670 × 670, środek na 335).
Krój jest kolorowy (COLR/CPAL): tarcza w środku ma barwę marki z palety — paleta 0 mosADD `primary` **#20c568**,
paleta 1 mot3r `mot3r-sygnal` **#f04a41** (CSS `font-palette`). Bez koloru widać pusty pierścień.

## 7. Czego nie robimy

Krzywych w literach, kątów innych niż 0/45/90, dwóch grubości, kontrastu kreski, kursywy, szeryfów
(poza belkami I, które są tą samą kreską), zaokrągleń, barw w literach.

## 8. Piętro 1 — znaki diakrytyczne, cyrylica, waluty (D43.417, dopisane 06.12)

Ta sama kreska i te same kąty. Nowe reguły tylko dla znaków, których logo nie ma:

| Element | Reguła |
|---|---|
| Podstawa akcentu | **485** nad minuskułą, **745** nad wersalikiem (jak w ąćęłńóśźż) |
| Kreska akcentu (´ `) | jedna kreska 45°, 100 × 100, cięcia poziome — ta sama co w ó |
| Daszek (^) | dwie kreski 45° ze spłaszczonym wierzchołkiem, jak wierzchołek A |
| Dwie kropki (¨) i kropka | kwadraty 70 × 70 (kropka i), odstęp 70 |
| Tylda (~) i znaki ≈ | zygzak 45° „/\/” z kreski 70 |
| Breve (˘) | kwadratowa miseczka (jak u, bez łuku) |
| Cedilla, ogonek | hak z pionu i poziomu pod linią do −180; cedilla w lewo, ogonek w prawo |
| Haczyki hausa (Ɓ Ɗ Ƙ Ƴ ɓ ɗ ƙ ƴ) | przedłużona belka u góry pnia, jak hak f |
| Wąska litera z akcentem (ì î ï İ) | bryła się poszerza do szerokości akcentu, pień zostaje na środku |
| Cyrylica | wersaliki w tych samych szerokościach (395 / 430 / 670); minuskuły = wersaliki na wysokości x (jak m i s z logo), z wydłużeniami б ф (w górę) i д ц щ р у ф ү (w dół do −180); znaki o rysunku łaciny (А В Е К М Н О Р С Т Х І Ү а е о р с у х і м п) = ten sam glif |
| Okrągłe w cyrylicy | З, Э, Є, Ю, Ф, Ө ze ścięciami 45° (jak C, O); kanciaste minuskuły zostają proste |
| Waluty | litera bazowa + belki 70: € (C), £, ¥ (Y), ₽ (P), ₴ (odbite S), ₹ (R-noga), № (N + kwadrat) |
| Strzałki, ≤ ≥ < > ‹ › « » | grot = dwie kreski 45° spotkane w szpic, ucięty do szerokości bryły |
