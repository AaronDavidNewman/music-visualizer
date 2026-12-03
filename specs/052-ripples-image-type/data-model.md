# Data model: Ripples (feature 052)

## Settings

`RipplesSettings` (frozen dataclass, `ripples.py`):

| Field | Type | Rule | Default |
|---|---|---|---|
| `sources` | `int` | A whole number from 1 to 12: the loudest notes that keep a steady wave. | 6 |
| `lifetime` | `float` | A number of seconds from 1 to 8 (any value in range; the page steps by 0.5): how long a ring lives. | 3.0 |

- `DEFAULT_RIPPLES_SETTINGS = RipplesSettings(6, 3.0)`.
- `check_ripples_settings()` refuses anything else with these messages:
  - `"The number of sources must be a whole number from 1 to 12."`
  - `"The ring lifetime must be a number of seconds from 1 to 8."`

## Measured data

`RippleStarts` (frozen dataclass, made by `ripple_starts()` for a Ripples job only):

| Field | Alias | Shape | Meaning |
|---|---|---|---|
| `times` | `StartTimes` (existing) | `(starts,)` | The seconds at which notes begin, strictly increasing (`note_onsets.start_moments`). |
| `amounts` | `StartAmounts` (existing) | `(starts, 84)` | The quasi-decibel value (0 to 1) each start gives each note; 0 for a note that did not take part (`recent_notes.start_amounts`). |

## Per-frame arrays (new aliases in `array_types.py`)

| Alias | Shape | dtype | Meaning | Made by |
|---|---|---|---|---|
| `SourcePlaces` | `(84, 2)` | float64 | The pixel (x, y) of each note's source: its letter's place on the circle of fifths (C at the top, clockwise), on a circle of radius 0.3 × the smaller side, centered. | `source_places()` |
| `Wavelengths` | `(84,)` | float64 | Each note's wavelength in pixels: `height × 0.12 × (1/8)^(i/83)`. | `wavelengths()` |
| `SteadyValues` | `(frames, 84)` | float64 | Each note's steady-wave strength in each frame (0 to 1): its value while among the held loudest n notes, else 0. | `steady_values()` |
| `RadialProfiles` | `(sources, K)` | float32 | For one frame, the envelope of each drawn source at K = 2048 distances from 0 to `speed × lifetime` pixels: steady wave plus start rings, age-faded and soft near the source. | `frame_profiles()` |
| `SourceNotes` | `(sources,)` | int64 | The note index (0 to 83) of each drawn source of a frame, at most 32. | `frame_profiles()` |
| `WaveField` | `(height, width)` | float32 | The summed wave height at each pixel of one frame (CPU drawing; on the GPU it exists only inside the shader). | `wave_field()` |
| `WaveSlopes` | `(height, width, 2)` | float32 | The shading slope (x, y) of the field at each pixel (CPU drawing). | `wave_field()` |

The frames written are the existing `Pictures` `(height, width, 3)` uint8.

## Constants (`ripples.py`)

`SOURCE_RING = 0.3`, `LONGEST_WAVE = 0.12`, `WAVE_RANGE = 8`, `SPEED = 0.25` (diagonals a second), `DRIFT = 1.5` (wavelengths a second), `STEADY_WEIGHT = 0.35`, `MAX_SOURCES = 32`, `PROFILE_SAMPLES = 2048`, and the lighting constants `HEIGHT_GAIN`, `SLOPE_GAIN`, `AMBIENT`, `DIFFUSE`, `SPECULAR`, `SHININESS` and `LIGHT`. All are tuned by eye and recorded in research Decision 3.

## Relationships

- **Inputs to a job:** a Ripples job calls `ripple_starts()` (MEASURE: STARTS) and passes a `RippleStarts` and the `RipplesSettings` to `frame_rendering.write_frames(ripples=..., ripples_settings=...)`.
- **The writer:** `write_frames` calls `ripples.write_ripples_frames(values, starts, settings, colormap, directory, width, height, frame_rate, extra_notes, renderer)`.
- **What the writer does:** it makes the `SteadyValues` once. Then, for each frame, it makes the `RadialProfiles` and `SourceNotes`, draws on the GPU (`ripple_gpu.py`) or the CPU (`wave_field()` then `shade()`), and saves `Pictures`.
