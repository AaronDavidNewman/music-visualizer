# Research: Background color picker (feature 050)

## Where each type takes its background today

| Type | Module | Where the background comes from | How it is used |
|------|--------|---------------------------------|----------------|
| Decay, Decay Exp | `decay.py` `write_decay_frames` | `lookup_table(colormap)[MIDDLE_COLOR_ROW]` | `_frame` blends each pixel as `background + (colour - background) * coverage` |
| Chromatic Decay | `chromatic_decay.py` `write_chromatic_frames` | same | `_frame` fills, then blends |
| Polar chords | `polar_chords.py` `write_polar_frames` | `table[MIDDLE_COLOR_ROW]` | `_frame` fills, then layers |
| Rhythm Circles | `rhythm_circles.py` `write_rhythm_frames` | `table[MIDDLE_COLOR_ROW]` | `_frame` fills, then blends |
| Chromatic Wireframe | `chromatic_wireframe.py` `write_wireframe_frames` | `BACKGROUND_COLOR = (0, 0, 0)` | canvas color and the fill under each line (hidden lines) |
| Polychord | `polychord.py` `write_polychord_frames` | `BACKGROUND_COLOR = (0, 0, 0)` | matplotlib `Figure(facecolor=...)` |
| Spirograph | `spirograph.py` `write_spirograph_frames` | `BACKGROUND_COLOR = (0, 0, 0)` | matplotlib `Figure(facecolor=...)` |
| Energy graphs | `energy_graphs.py` `write_energy_frames` | `BACKGROUND = (32, 32, 32)` | `_background()` `Image.new` |
| Contour | `contour.py` | none: the filled contour (or the flat frame) covers every pixel | — |

Every type works out its background **once per job**, in its `write_*_frames`. Nothing else derives from it.

## Decision 1: one optional parameter on the nine writers

**Decision.** Each of the nine `write_*_frames` gets a keyword parameter `background: BackgroundColor = None`. `None` means the type's own background, worked out exactly as now. A color replaces that one value. `frame_rendering.write_frames` takes the same parameter and passes it to the nine writers, but not to Contour.

**Rationale.**
- The default path doesn't change, so the pictures don't either (FR-005, SC-003).
- Blends and the Wireframe hidden-line fill already read the same variable, so they follow the new color automatically (FR-003).

**Alternatives rejected.**
- A module-wide global: it is not thread-safe, since two jobs can run at once.
- Passing a hex string down to the writers: each writer would have to parse it, and the check would no longer happen before any work starts.

## Decision 2: the wire format

**Decision.**
- **Field:** a form field `background`.
  - Not sent, or the text `default`, means the type's own background.
  - Otherwise it must be `#` and 6 hex digits, upper or lower case (`#1A2b3C`).
  - Anything else is a 400 with "The background must be default or a color written as # and six hex digits, such as #1a2b3c.", sent before the file is read.
- **Echo:** the response echoes `background` as `default` or the lowercase `#rrggbb`. It is parsed and echoed for every type. For Contour the value is accepted, echoed and never used (FR-006).
- **Checking:** a new module, `backend/app/services/background.py` (No data processing), holds `DEFAULT_BACKGROUND = "default"`, `BACKGROUND_MESSAGE`, `check_background(text) -> str` (the normalized text) and `background_color(text) -> BackgroundColor` (`None` or an RGB tuple).

**Rationale.** It matches how `key_half_life` and `colormap` are checked. `#rrggbb` is exactly what an HTML color input produces.

**Alternatives rejected.**
- Three number fields (r, g, b): clumsier on the page and in the echo.
- Accepting `#rgb` or color names: these are not needed, because the color input always gives `#rrggbb`.

## Decision 3: the type `BackgroundColor`

**Decision.** In `array_types.py` (or next to the check), add `BackgroundColor = tuple[int, int, int] | None`. It is a plain tuple, not an array, so Principle II's array description doesn't apply. The writers turn it into their `Rgb` the way they now turn `BACKGROUND_COLOR` into one.

**Rationale.** Principle I needs a type. A tuple of three whole numbers, or `None`, is the honest type.

## Decision 4: labels and edges keep their colors

**Decision.** Energy graphs' `INK` (light grey text) and `EDGE` (white) stay as they are, and so do all ring, line and bar colors (FR-004). The page help warns that light backgrounds make Energy graphs' labels hard to read.

**Rationale.** This was the spec's assumption. It keeps the change to one value per type.

**Alternative rejected.** Choosing a dark or light ink from the background's brightness: that is a second visual change nobody asked for. It can be added later.

## Decision 5: the page control

**Decision.**
- **Placement:** in the existing **Colormap** settings group, below the colormap select, as a field "Background".
- **Default checkbox:** a checkbox "Default background", checked at first (FR-002). Checking it again restores the default in one action (FR-007).
- **Choosing a color:** when the checkbox is unchecked, a native color input (`<input type="color">`) and a text field for the hex value are enabled. The two stay in step, and the text is checked against `#` and 6 hex digits as you type, with the same message as the server (FR-001).
- **Contour:** with Contour chosen, the field is disabled and shows "Contour has no background: its colors fill the whole picture." (FR-006). The picked color is kept in the form's state while the image type or colormap changes (FR-009).
- **Request:** the settings send `background` = `default` or the color, and the result list shows "Background: default / #rrggbb" for types other than Contour.
- **Reloads:** nothing on the page is kept across reloads today (there is no `localStorage`), so this setting isn't kept either (spec Assumption).
- **Initial color:** when the user first unchecks the box, the color input starts at black (`#000000`). The page knows only the colormap names, not their colors, so it can't show the middle color. The help lists each type's default background instead (FR-010).

**Rationale.** A native color input gives a visual chooser with no new dependency. The checkbox makes "default" explicit, because a color input can't be empty.

**Alternative rejected.** A third-party color-picker component: it would add a new dependency for the same result.

## Decision 6: verification

**Decision.**
- **Unit tests:** for each of the nine writers, a picked color fills the corners or empty pixels, and with `None` the pictures match the old background.
- **Other tests:** an API test of the check and the echo for every type, and a Contour test that the color changes nothing.
- **Frame check:** `specs/041-code-readability-docs/tools/verify_frames.py` against a baseline made before the change, with the default, shows identical frames (constitution quality gate, SC-003).
- **Frontend:** tests for the field, the checkbox, the Contour note, sync between the color input and the hex text, and the request body.

## Decision 5a (during implementation): its own group, hidden for Contour

The settings form has a test that nothing is disabled because of the image type ("does not grey controls out by image type any more (it hides them)"), and controls used by only some types have a group of their own (Held notes, 3D export). So the Background is a group `background`, last in `groupsFor()`, for every type but Contour, and the chooser and hex text are hidden (`v-if`), not disabled, while "Default background" is ticked. Contour's note moved into the help. `BackgroundColor` lives in `background.py`, not `array_types.py`: the documentation check treats every alias of `array_types.py` as an array, and this is a tuple.
