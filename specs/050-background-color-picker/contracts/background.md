# Contract: Background color (feature 050)

## Request (POST /jobs, multipart form)

| Field | New | Rule |
|-------|-----|------|
| `background` | yes | Optional. `default` (also the value when not sent) or `#` followed by exactly 6 hex digits, either case. It is checked for **every** image type before the file is read. Anything else gives **400** `{"detail": "The background must be default or a color written as # and six hex digits, such as #1a2b3c."}` and nothing is rendered. |

Every other field is unchanged.

## Response

Every job answer gains `"background": "default" | "#rrggbb"` (lowercase), for every image type, including Contour, where it is not used.

## Pictures

- With `default`, every type's frames are byte-for-byte the same as before the feature.
- With a color:
  - **Decay, Decay Exp, Chromatic Decay, Polar chords, Rhythm Circles:** every pixel that was the colormap's middle color because nothing covered it is the picked color. Anti-aliased edges blend toward the picked color.
  - **Chromatic Wireframe:** the canvas and the fill below each line (the hidden-line mask) are the picked color.
  - **Polychord, Spirograph:** the figure's face color is the picked color.
  - **Energy graphs:** the background is the picked color. The title, labels and key names stay `INK` (220, 220, 220), and the box edges stay `EDGE` white.
  - **Contour:** no change.
- OBJ files (Contour, Wireframe) have no background and do not change. The PNGs made alongside them follow the rules above.

## Python (backend/app/services)

```python
# background.py  (No data processing)
DEFAULT_BACKGROUND = "default"
BACKGROUND_MESSAGE = "The background must be default or a color written as # and six hex digits, such as #1a2b3c."
check_background(value: object) -> str                  # the normalized text; ValueError otherwise
background_color(value: str) -> BackgroundColor          # None for "default", else (r, g, b)

# background.py (not array_types.py: it is a tuple, not an array)
BackgroundColor = tuple[int, int, int] | None
check_background_color(value: object) -> BackgroundColor
background_or(background: BackgroundColor, own: tuple[int, int, int]) -> tuple[int, int, int]

# each of the nine writers gains, as a keyword with a default:
write_decay_frames(..., background: BackgroundColor = None) -> None
write_chromatic_frames(..., background: BackgroundColor = None) -> None
write_wireframe_frames(..., background: BackgroundColor = None) -> None
write_polar_frames(..., background: BackgroundColor = None) -> None
write_rhythm_frames(..., background: BackgroundColor = None) -> None
write_polychord_frames(..., background: BackgroundColor = None) -> None
write_spirograph_frames(..., background: BackgroundColor = None) -> None
write_energy_frames(..., background: BackgroundColor = None) -> None
frame_rendering.write_frames(..., background: BackgroundColor = None) -> None   # not passed to Contour
```

## Frontend

- `api.ts`: `Settings.background: string` (`"default"` or `#rrggbb`), sent as the `background` field. `JobResult.background: string`.
- `validation.ts`: `DEFAULT_BACKGROUND = "default"`, `validateBackground(text): string | null` (same message as the server), `BACKGROUND_TYPES` (every type but Contour).
- `groups.ts`: a group `background` (title "Background", control `background`), last in `groupsFor()` for every type but Contour.
- `SettingsForm.vue`: the Background group with the checkbox `#background` "Default background" (ticked at first); when unticked, a color input `#background-color` and a hex text field `#background-text` in step; a bad hex flags the group and blocks Create frames. Hidden for Contour.
- `App.vue`: the result list shows "Background: default" or the color, for every type but Contour.
- `help.ts`: `backgroundHelp`, which lists the nine types and each one's own background, and warns that Energy graphs' light labels are hard to read on light backgrounds.
