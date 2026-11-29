# Data model: Background color picker (feature 050)

## Background setting (request and response)

| Form | Values | Meaning |
|------|--------|---------|
| Text on the wire (`background`) | `default`, or `#` + 6 hex digits (any case) | Not sent is the same as `default` |
| Normalized text (echo) | `default`, or lowercase `#rrggbb` | What the job used |
| `BackgroundColor` (Python) | `None` or `(r, g, b)`, each a whole number from 0 to 255 | `None`: the type's own background |

Validation: anything else, including an empty text, `#fff`, a color name or `#gggggg`, is refused with `BACKGROUND_MESSAGE` before the file is read.

## Own background of each type (used when the setting is `default`)

| Types | Own background |
|-------|----------------|
| Decay, Decay Exp, Chromatic Decay, Polar chords, Rhythm Circles | middle color (row 128) of the chosen colormap |
| Chromatic Wireframe, Polychord, Spirograph | black `(0, 0, 0)` |
| Energy graphs | dark grey `(32, 32, 32)` |
| Contour | none; the setting is ignored |

## Page state (SettingsForm)

| State | Type | Initial | Notes |
|-------|------|---------|-------|
| `useDefaultBackground` | boolean | `true` | checkbox "Default background" |
| `backgroundColor` | string `#rrggbb` | `#000000` | kept while the image type and colormap change |
| `backgroundText` | string | `#000000` | the hex text field, in step with the color input; checked as you type |

Sent value: `useDefaultBackground ? "default" : backgroundColor`.
