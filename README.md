# m0.ink

> Formerly released as “RA Znak” (v1.000, npm `ra-znak`). The typeface was renamed **m0.ink** (family name in the files: **M0 Ink**) in v1.001. Same drawing, new name. npm package: `m0ink-font`.

**A free open-source typeface built from the m0 logo grammar.**
One stroke. Only 0°, 45° and 90°. No curves.

![m0.ink](https://raw.githubusercontent.com/Hei33enberg/m0ink-font/main/documentation/hero.png)

m0.ink is drawn from the letters of the m0 logotypes. Every glyph follows the same rules:
one stroke weight, horizontal, vertical and 45° lines only, butt ends, square corners or a 45° cut.
The family has two cuts — **M0 Ink** (solid) and **M0 Ink Punkt** (dot matrix, a dot on the axis of every stroke) —
each in **Regular** and **Bold**.

![Character set](https://raw.githubusercontent.com/Hei33enberg/m0ink-font/main/documentation/alfabet.png)

- 424 characters: Latin (Google Fonts *Latin Core*: Western, Central and Eastern European, Turkish, Baltic, Romanian, Hausa) and Cyrillic (Russian, Ukrainian, Mongolian)
- tabular figures, € £ ¥ ₹ ₽ ₴ №, arrows, math signs, combining accents with mark positioning
- stylistic set **ss01**: the *t* becomes an antenna, its stem drops below the baseline
- formats: TTF, OTF, WOFF2

Identity book (type scale, grid, usage rules, mockups): [`docs/m0ink-identity-book.html`](https://github.com/Hei33enberg/m0ink-font/blob/main/docs/m0ink-identity-book.html) · [PDF](https://github.com/Hei33enberg/m0ink-font/blob/main/docs/m0ink-identity-book.pdf)

Try it and type your own text: **[m0.ink/font](https://m0.ink/font)**

![Regular and Bold](https://raw.githubusercontent.com/Hei33enberg/m0ink-font/main/documentation/wagi.png)

## Use

### npm

```sh
npm install m0ink-font
```

```js
import "m0ink-font/css/m0ink.css";
```

```css
h1 { font-family: "M0 Ink", sans-serif; font-weight: 700; }
.counter { font-family: "M0 Ink Punkt", monospace; }
.antenna { font-feature-settings: "ss01"; }
```

### CDN (jsDelivr)

```html
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/m0ink-font@1/css/m0ink.css">
```

### Self-host

Download the latest release from [Releases](https://github.com/Hei33enberg/m0ink-font/releases/latest), then:

```css
@font-face {
  font-family: "M0 Ink";
  src: url("M0Ink-Regular.woff2") format("woff2");
  font-weight: 400;
  font-display: swap;
}
@font-face {
  font-family: "M0 Ink";
  src: url("M0Ink-Bold.woff2") format("woff2");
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
| `css/m0ink.css` | `@font-face` for all four styles |
| `sources/` | UFO sources + `config.yaml` (gftools-builder); `narzedzia/` = the generator that defines every glyph, plus SVG of each glyph; `ksiega-ci.py` generates the identity book |
| `docs/` | identity book (HTML works offline, PDF) |

## Build from source

The sources follow the Google Fonts upstream layout: `sources/M0Ink-Regular.ufo`, `sources/M0Ink-Bold.ufo` and `sources/config.yaml`
(built with [gftools-builder](https://github.com/googlefonts/gftools)). The UFOs are exported from the generator that defines every glyph as stroke axes
on a grid (stroke 70 units, half-stroke grid 35), so the generator stays the single source of truth.

```sh
pip install -r requirements.txt gftools
gftools-builder sources/config.yaml                  # M0 Ink Regular + Bold -> fonts/ttf
python sources/narzedzia/wydanie.py .                # all four styles (incl. M0 Ink Punkt) -> fonts/ttf, otf, webfonts
python sources/narzedzia/eksport-ufo.py sources 979 250   # re-export the UFOs from the generator
```

The grammar (in Polish): [`sources/GRAMATYKA.pl.md`](sources/GRAMATYKA.pl.md).

## License

m0.ink (family name in the files: **M0 Ink**) is licensed under the [SIL Open Font License, Version 1.1](OFL.txt), with no Reserved Font Name.
You can use it for free in personal and commercial work, embed it in apps, documents and websites, redistribute and modify it.
FAQ: [openfontlicense.org](https://openfontlicense.org).

---

Made by **[n0_m0_r3_t3_rS inc.](https://m0.ink)**.
