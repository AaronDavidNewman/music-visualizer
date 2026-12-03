# Contract: Ripples (feature 052)

## Request (POST /jobs, multipart form)

| Field | New | Rule |
|---|---|---|
| `image_type` | value | `ripples` is accepted; it is the last of the eleven names, so the message lists `..., spirograph, ripples.` |
| `ripples_sources` | yes | Optional whole number from 1 to 12. Not sent: **6**. Checked for every image type before the file is read. Otherwise **400** `{"detail": "The number of sources must be a whole number from 1 to 12."}` |
| `ripples_lifetime` | yes | Optional number of seconds from 1 to 8. Not sent: **3**. Checked for every image type before the file is read. Otherwise **400** `{"detail": "The ring lifetime must be a number of seconds from 1 to 8."}` |
| `extra_notes` | — | For Ripples, 1 to the smaller of `ripples_sources` and 8 (the existing rule and message, "... from 1 to {n}."). |

An empty text or a non-number is a 400 with the same message.

## Response

- **New keys:** every job answer gains `"ripples_sources": <int>` and `"ripples_lifetime": <number>`, for every image type.
- **For Ripples:** `background` is echoed but ignored (as for Contour), and `glow` and `trail` are echoed but ignored.

## Pictures

- **Ripples:** 600×400 RGB frames of a lit water surface colored by the colormap.
  - Calm water is exactly the colormap's middle entry.
  - A note start sends a ring from its letter's place on the circle of fifths, gone after `ripples_lifetime` seconds.
  - The held loudest notes keep a gentle steady wave.
  - On the GPU, the frames match the CPU reference within 2 levels on at least 99.5% of channels.
- **Every other type:** byte-identical to before the feature.

## Python (backend/app/services)

```python
# ripples.py (CRLF or LF: new file, LF)
SOURCES_MESSAGE: str; LIFETIME_MESSAGE: str
@dataclass(frozen=True) class RipplesSettings: sources: int = 6; lifetime: float = 3.0
DEFAULT_RIPPLES_SETTINGS: RipplesSettings
@dataclass(frozen=True) class RippleStarts: times: StartTimes; amounts: StartAmounts
check_ripples_sources(value: object) -> int
check_ripples_lifetime(value: object) -> float
check_ripples_settings(value: object) -> RipplesSettings
ripple_starts(values: ArrayLike, left: ArrayLike, right: ArrayLike, sample_rate: float) -> RippleStarts
source_places(width: int, height: int) -> SourcePlaces
wavelengths(height: int) -> Wavelengths
steady_values(values: ArrayLike, sources: int, extra: int = 0) -> SteadyValues
frame_profiles(time: float, frame_rate: float, steady: SteadyValues, starts: RippleStarts, lifetime: float, width: int, height: int) -> tuple[RadialProfiles, SourceNotes]
wave_field(profiles, notes, time, width, height, lifetime) -> tuple[WaveField, WaveSlopes]   # CPU reference
shade(field, slopes, colors: ColorTable) -> Pictures                                         # CPU reference
draw_cpu(profiles, notes, time, width, height, lifetime, colors) -> Pictures                 # shade(wave_field(...))
write_ripples_frames(values, starts, settings, colormap, directory, width, height, frame_rate, extra_notes=0, renderer="auto") -> None

# ripple_gpu.py (the moderngl drawing; no music logic)
gpu_available() -> bool
class RippleRenderer:  # context manager: one standalone context, program, profile texture, colormap texture, framebuffer
    def __init__(self, width: int, height: int, colors: ColorTable, lifetime: float) -> None
    def render(self, profiles: RadialProfiles, notes: SourceNotes, time: float) -> Pictures

# frame_rendering.py
write_frames(..., ripples: RippleStarts | None = None, ripples_settings: RipplesSettings = DEFAULT_RIPPLES_SETTINGS)

# image_types.py
IMAGE_TYPES = (..., "spirograph", "ripples")
```

`renderer` is `"auto"` (the GPU when a context can be created, else the CPU with a logged warning), `"gpu"` (refuse with `RuntimeError` when no context can be created) or `"cpu"`.

## Frontend

- **`validation.ts`:**
  - `"ripples"` is added to `IMAGE_TYPES`, plus `isRipplesType`;
  - `RIPPLES_SOURCES_RANGE {1,12,1}` with default 6, and `RIPPLES_LIFETIME_RANGE {1,8,0.5}` with default 3;
  - `validateRipplesSources` and `validateRipplesLifetime`;
  - `formatRipplesSources` ("6 notes") and `formatRipplesLifetime` ("3 s");
  - `usesHeldNotes` is true for Ripples, and `hasBackground` and `hasGlowTrails` are false.
- **`groups.ts`:** a group `ripples` ("Ripples", controls `ripples-sources` and `ripples-lifetime`), added to `TYPE_GROUPS`. Groups for Ripples: analysis, colormap, image-type, ripples, held-notes.
- **`api.ts`:** `JobSettings.ripplesSources` and `ripplesLifetime`, sent as `ripples_sources` and `ripples_lifetime`; `JobResult.ripples_sources` and `ripples_lifetime`.
- **`SettingsForm.vue`:** two sliders, `#ripples-sources` and `#ripples-lifetime`, with readouts and help. An error blocks Create frames.
- **`App.vue`:** "Number of sources: 6 notes" and "Ring lifetime: 3 s" for Ripples.
- **`help.ts`:** `ripplesSourcesHelp`, `ripplesLifetimeHelp`, and a Ripples paragraph in the image type help.
