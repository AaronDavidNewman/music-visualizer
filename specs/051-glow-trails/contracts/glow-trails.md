# Contract: Glow and trails (feature 051)

## Request (POST /jobs, multipart form)

| Field | New | Rule |
|-------|-----|------|
| `glow` | yes | Optional number from 0 to 100. Not sent: **50**. Checked for every image type before the file is read. Otherwise **400** `{"detail": "The glow must be a number from 0 to 100."}` |
| `trail` | yes | Optional number of seconds from 0 to 4. Not sent: **1**. Checked for every image type before the file is read. Otherwise **400** `{"detail": "The trail length must be a number of seconds from 0 to 4."}` |

An empty text or a non-number is a 400 with the same message.

## Response

Every job answer gains `"glow": <number>` and `"trail": <number>` for every image type. Only Spirograph and Polychord use them.

## Pictures

- **Spirograph and Polychord:**
  - With `glow=0` and `trail=0`, the frames are byte-identical to before the feature.
  - **Trail > 0:** each frame shows its own lines in their exact colors, over the earlier frames faded toward the background. A line has faded completely `trail` seconds (±1 frame) after the last frame that drew it, at any frame rate. Frame 0 has no trail.
  - **Glow > 0:** every line and trail gets a soft halo of its own color, sized relative to the picture height. Line pixels keep their color, and no pixel passes white (or, on a light background, black).
  - The result doesn't depend on how many frames are drawn at once.
- **Every other type:** no change, whatever the values.

## Python (backend/app/services)

```python
# glow_trails.py
GLOW_MESSAGE: str; TRAIL_MESSAGE: str
DEFAULT_GLOW = 50.0; DEFAULT_TRAIL = 1.0          # the API and the page
@dataclass(frozen=True) class GlowTrails: glow: float; trail: float
NO_GLOW_TRAILS = GlowTrails(0.0, 0.0)             # the Python default: today's pictures
DEFAULT_GLOW_TRAILS = GlowTrails(DEFAULT_GLOW, DEFAULT_TRAIL)
check_glow(value: object) -> float
check_trail(value: object) -> float
check_glow_trails(value: object) -> GlowTrails
keep_factor(trail: float, frame_rate: float) -> float
fade(offsets: ArrayLike, keep: float) -> PictureOffsets
compose(layer: ArrayLike, background: tuple[int, int, int], under: ArrayLike) -> PictureOffsets
glow(offsets: ArrayLike, alpha: ArrayLike, strength: float, height: int) -> PictureOffsets
write_glow_frames(draw_picture, draw_layer, count, directory, background, settings, frame_rate) -> None

# spirograph.py / polychord.py
_frame(..., transparent: bool = False)            # True: LineLayer (h, w, 4) instead of Pictures
write_spirograph_frames(..., frame_rate: float | None = None, glow_trails: GlowTrails = NO_GLOW_TRAILS)
write_polychord_frames(..., glow_trails: GlowTrails = NO_GLOW_TRAILS)

# frame_rendering.py
write_frames(..., frame_rate: float | None = None, glow_trails: GlowTrails = NO_GLOW_TRAILS)
```

## Frontend

- **`api.ts`:** `Settings.glow: number` and `Settings.trail: number`, sent as `glow` and `trail`. `JobResult.glow` and `JobResult.trail`.
- **`validation.ts`:**
  - `DEFAULT_GLOW = 50` and `DEFAULT_TRAIL = 1`;
  - `GLOW_TRAIL_TYPES = ["polychord", "spirograph"]` and `hasGlowTrails(type)`;
  - `validateGlow` and `validateTrail`, with the server's messages.
- **`groups.ts`:** the group `glow-trails` ("Glow and trails", controls `glow` and `trail`), after the type's own group and before `background`, for the two types only.
- **`SettingsForm.vue`:** `#glow` (a slider, 0–100, step 5, readout "50%") and `#trail` (a slider, 0–4 s, step 0.1, readout "1 s"), each showing "off" at 0, like the page's other sliders. An error blocks Create frames. Hidden for other types.
- **`App.vue`:** "Glow: 50%" and "Trail: 1 s" in the result list for the two types ("off" at 0).
- **`help.ts`:** `glowHelp` and `trailHelp`.
