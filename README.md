# RA Znak

**A free open-source typeface built from the m0 logo grammar.**
One stroke. Only 0°, 45° and 90°. No curves.

![RA Znak](documentation/hero.png)

RA Znak is drawn from the letters of the m0 logotypes. Every glyph follows the same rules:
one stroke weight, horizontal, vertical and 45° lines only, butt ends, square corners or a 45° cut.
The family has two cuts — **RA Znak** (solid) and **RA Znak Punkt** (dot matrix, a dot on the axis of every stroke) —
each in **Regular** and **Bold**.

![Character set](documentation/alfabet.png)

- 407 characters: Latin (Google Fonts *Latin Core*: Western, Central and Eastern European, Turkish, Baltic, Romanian, Hausa) and Cyrillic (Russian, Ukrainian, Mongolian)
- tabular figures, € £ ¥ ₹ ₽ ₴ №, arrows, math signs, combining accents with mark positioning
- stylistic set **ss01**: the *t* becomes an antenna, its stem drops below the baseline
- formats: TTF, OTF, WOFF2

Try it and type your own text: **[m0.ink/font](https://m0.ink/font)**

![Regular and Bold](documentation/wagi.png)

## Use

### npm

```sh
npm install ra-znak
```

```js
import "ra-znak/css/ra-znak.css";
```

```css
h1 { font-family: "RA Znak", sans-serif; font-weight: 700; }
.counter { font-family: "RA Znak Punkt", monospace; }
.antenna { font-feature-settings: "ss01"; }
```

### CDN (jsDelivr)

```html
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/ra-znak@1/css/ra-znak.css">
```

### Self-host

Download the latest release from [Releases](https://github.com/Hei33enberg/ra-znak/releases/latest), then:

```css
@font-face {
  font-family: "RA Znak";
  src: url("RAZnak-Regular.woff2") format("woff2");
  font-weight: 400;
  font-display: swap;
}
@font-face {
  font-family: "RA Znak";
  src: url("RAZnak-Bold.woff2") format("woff2");
  font-weight: 700;
  font-display: swap;
}
```

Desktop: install the files from `fonts/otf` (or `fonts/ttf`).

## Files

| Folder | What |
|---|---|
| `fonts/ttf` | TrueType, for desktop and Google Fonts |
| `fonts/otf` | OpenType CFF, for desktop |
| `fonts/webfonts` | WOFF2, for the web |
| `css/ra-znak.css` | `@font-face` for all four styles |
| `sources/` | the single source: every glyph described as stroke axes on a grid, plus SVG of each glyph |

## Build from source

Every glyph is code: `sources/narzedzia/kroj-ra-znak.py` describes each letter as stroke axes on the grid
(stroke 70 units, half-stroke grid 35). `wydanie.py` builds the public files.

```sh
pip install -r requirements.txt
python sources/narzedzia/wydanie.py .
```

The grammar (in Polish): [`sources/GRAMATYKA.pl.md`](sources/GRAMATYKA.pl.md).

## License

RA Znak is licensed under the [SIL Open Font License, Version 1.1](OFL.txt), with Reserved Font Name **“RA Znak”**.
You can use it for free in personal and commercial work, embed it in apps, documents and websites, and redistribute it.
You can modify it; a modified version must be released under the OFL and must not use the name “RA Znak”.
FAQ: [openfontlicense.org](https://openfontlicense.org).

---

Made by **[m0](https://m0.ink)**.
