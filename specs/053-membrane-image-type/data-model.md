# Data model: Membrane image type

## Settings

`MembraneSettings` (frozen dataclass, `membrane.py`):

| Field | Type | Range | Default |
|---|---|---|---|
| `sources` | int | 1–12 | 6 |
| `lifetime` | float | 1–8 seconds | 3.0 |
| `spread` | float | 0.02–0.3 | 0.1 |

`DEFAULT_MEMBRANE_SETTINGS = MembraneSettings()`.

## The note starts

The note starts are Ripples' `RippleStarts`, made by `ripples.ripple_starts()`. They hold:
- `times`: `StartTimes` `(starts,)`;
- `amounts`: `StartAmounts` `(starts, 84)`.

## New array aliases (`array_types.py`, heading "Membrane (feature 053)")

### `TrainProfiles`

- **Shape:** `(sources, 2, 2048)`, float32.
- **Meaning:** what each source sends out, by distance from 0 to `speed × lifetime`, as two components:
  - `[:, 0]` multiplies the sine of the crest phase `2π (d/λ − drift)`, and `[:, 1]` its cosine;
  - a steady wave is in `[:, 0]` only;
  - a train of crests has both, so its phase can change along it.
- **Made by:** `membrane.frame_profiles()`.

### `ImageSources`

- **Shape:** `(12, 9, 3)`, float32.
- **Meaning:** each letter's source and its eight mirror images across the edges and corners of the picture: x, y (pixels, y down) and the sign of what comes back (-1 after one reflection, +1 after two).
- **Made by:** `membrane.image_sources()`.

### Smaller alias

- **`ProfileDistances` `(2048,)`:** values along a profile (the distances, an envelope, the limit).

### Reused aliases

- **From Ripples:** `SourcePlaces`, `Wavelengths`, `SteadyValues`, `SourceNotes`, `WaveField`, `WaveSlopes`.
- **Shared:** `ColorTable`, `Pictures`.

## Constants (`membrane.py`)

| Name | Value | Meaning |
|---|---|---|
| `IMAGES` | 9 | each source and its mirror images across the four edges and the four corners |
| `MIN_SPREAD`, `MAX_SPREAD`, `DEFAULT_SPREAD` | 0.02, 0.3, 0.1 | the Spread setting |
| `LIMIT_START` | 0.4 | the share of the motion limit where the softening starts |
| `LIMIT_FPS` | 30 | the frame rate the crest-motion limit is counted at |
| `MAX_TURN` | 1/3 | the most a crest moves between frames, as a share of its spacing |
| `MIN_SPACING` | 3 px | the finest crests drawn (fully drawn from 4 px) |
| `MIN_PERIOD_SAMPLES` | 4 | the fewest profile samples a period of the components (fully drawn from 6) |

## Relationships

- **Inputs:** `write_membrane_frames(values, starts, settings, colormap, directory, width, height, frame_rate, extra_notes, renderer)`.
- **Once per job:** it makes `steady_values` (Ripples) and the colormap. The mirror images are made once per renderer (GPU) or per frame (CPU).
- **Each frame:** `frame_profiles`, then `MembraneRenderer.render` (GPU), or `wave_field` + `shade` (CPU).
