# Contract: Membrane (feature 053)

## Request (POST /jobs, multipart form)

| Field | New | Rule |
|---|---|---|
| `image_type` | value | `membrane` is accepted. It is the last of the twelve names, so the message lists `..., ripples, membrane.` |
| `membrane_sources` | yes | Optional whole number from 1 to 12. Not sent: **6**. Otherwise **400** `{"detail": "The Membrane number of sources must be a whole number from 1 to 12."}` |
| `membrane_lifetime` | yes | Optional number of seconds from 1 to 8. Not sent: **3**. Otherwise **400** `{"detail": "The Membrane ring lifetime must be a number of seconds from 1 to 8."}` |
| `membrane_spread` | yes | Optional number from 0.02 to 0.3. Not sent: **0.1**. Otherwise **400** `{"detail": "The Membrane spread must be a number from 0.02 to 0.3."}` |
| `extra_notes` | — | For Membrane, 1 to the smaller of `membrane_sources` and 8 (the existing rule and message). |

- **When checked:** all three settings are checked for every image type, before the file is read.
- **Bad text:** an empty text or a non-number is a 400 with the same message.

## Response

- **New keys:** every job answer gains `"membrane_sources": <int>`, `"membrane_lifetime": <number>` and `"membrane_spread": <number>`, for every image type, after `ripples_lifetime`.
- **Echoed but ignored for Membrane:** `background`, `glow` and `trail`.

## Pictures

- **Membrane:** RGB frames of a lit drumhead colored by the colormap.
  - **The surface:** the whole picture; its edges reflect.
  - **Calm:** a calm surface is exactly the colormap's middle entry.
  - **Starts:** a note start sends a widening train of crests from its letter's place. It reflects off the edges upside down, and is gone after `membrane_lifetime` seconds.
  - **Held notes:** the held loudest notes keep a gentle steady wave, which reflects too.
  - **GPU against CPU:** on the GPU the frames match the CPU reference within 2 levels on at least 99.5% of channels.
- **Every other type, Ripples included:** identical to before the feature.

## Python (backend/app/services)

```python
# membrane.py (LF)
SOURCES_MESSAGE: str; LIFETIME_MESSAGE: str; SPREAD_MESSAGE: str
@dataclass(frozen=True) class MembraneSettings: sources: int = 6; lifetime: float = 3.0; spread: float = 0.1
DEFAULT_MEMBRANE_SETTINGS: MembraneSettings
check_membrane_sources(value: object) -> int
check_membrane_lifetime(value: object) -> float
check_membrane_spread(value: object) -> float
check_membrane_settings(value: object) -> MembraneSettings
image_sources(width: int, height: int) -> ImageSources
frame_profiles(time, frame_rate, steady, starts, lifetime, spread, width, height) -> tuple[TrainProfiles, SourceNotes]
wave_field(profiles, notes, time, width, height, lifetime) -> tuple[WaveField, WaveSlopes]   # CPU reference
draw_cpu(profiles, notes, time, width, height, lifetime, colors) -> Pictures
write_membrane_frames(values, starts, settings, colormap, directory, width, height, frame_rate, extra_notes=0, renderer="auto") -> None

# membrane_gpu.py
class MembraneRenderer:  # context manager
    def __init__(self, width: int, height: int, colors: ColorTable, lifetime: float) -> None
    def render(self, profiles: TrainProfiles, notes: SourceNotes, time: float) -> Pictures

# frame_rendering.py
write_frames(..., membrane: RippleStarts | None = None, membrane_settings: MembraneSettings = DEFAULT_MEMBRANE_SETTINGS)

# image_types.py
IMAGE_TYPES = (..., "ripples", "membrane")
```

## Frontend

- **`validation.ts`:**
  - `"membrane"` and `isMembraneType`;
  - the ranges and defaults: `MEMBRANE_SOURCES_RANGE {1,12,1}` (default 6), `MEMBRANE_LIFETIME_RANGE {1,8,0.5}` (default 3) and `MEMBRANE_SPREAD_RANGE {0.02,0.3,0.01}` (default 0.1);
  - validators with the server's messages;
  - formatters: "6 notes", "3 s", "10%";
  - `usesHeldNotes` is true for Membrane, and `hasBackground` and `hasGlowTrails` are false.
- **`groups.ts`:** a group `membrane` ("Membrane", controls `membrane-sources`, `membrane-lifetime` and `membrane-spread`). The groups for Membrane are analysis, colormap, image-type, membrane and held-notes.
- **`api.ts`:**
  - `JobSettings.membraneSources`, `membraneLifetime` and `membraneSpread`, sent as `membrane_*`;
  - `JobResult.membrane_*`.
- **`SettingsForm.vue`:** three sliders with readouts and help. An error blocks Create frames.
- **`App.vue`:** for Membrane, the result lines "Number of sources", "Ring lifetime" and "Spread".
- **`help.ts`:** three help texts, and a Membrane paragraph in the image type help.
