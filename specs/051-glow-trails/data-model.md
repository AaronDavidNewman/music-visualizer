# Data model: Glow and trails (feature 051)

## GlowTrails (frozen dataclass, `glow_trails.py`)

| Field | Type | Range | API/page default | Python default (`NO_GLOW_TRAILS`) |
|-------|------|-------|------------------|-----------------------------------|
| `glow` | float | 0 to 100 (percent) | 50 | 0 |
| `trail` | float | 0 to 4 (seconds) | 1 | 0 |

- `glow = 0`: no halo. `trail = 0`: no trail. Both 0: the writers take today's path, byte-identical.
- Bools, NaN, infinities and values out of range are refused (`ValueError` with `GLOW_MESSAGE` / `TRAIL_MESSAGE`).

## Arrays (new aliases in `array_types.py`)

| Alias | Shape | dtype | Meaning | Made by |
|-------|-------|-------|---------|---------|
| `LineLayer` | `(height, width, 4)` | float32 | the lines drawn on a transparent canvas: red, green, blue 0–255 and the coverage 0–1 of each pixel | `spirograph._frame(..., transparent=True)`, `polychord._frame(..., transparent=True)` |
| `PictureOffsets` | `(height, width, 3)` | float32 | a picture minus its background color, per channel, signed (−255 to 255) | `glow_trails.compose()`, `fade()`, `glow()` |

## Trail state (one per job, held by `write_glow_frames`)

- **`previous`:** `PictureOffsets`, the composed offsets of the frame before, without its glow. It starts at zeros, which is the plain background before frame 0.
- **For each frame, in order:**
  1. `faded = fade(previous, keep)`.
  2. `current = compose(layer, background, faded)`.
  3. `previous = current`.
  4. The saved picture is `background + glow(current, alpha, strength, height)`, rounded and clipped to 0–255.
- **Trail off:** `faded` is zeros, so each frame is composed over the plain background.

## Derived values

- `keep = 0.5 ** (6 / (frame_rate × trail))`: the per-frame factor, for `trail > 0`. The half-life is a sixth of the trail (revised from a quarter by eye).
- `FADE_OFFSET = 255 / 63`: the fade of `v` is `max(0, (v + c) keep − c)`, so 255 reaches 0 in `frame_rate × trail` frames.
- `σ₁ = height / 100` and `σ₂ = height / 30`: the two glow blurs, worked out at half and quarter size.
- `GLOW_GAIN = 2.0`: the glow gain at 100%, tuned by eye (research Decision 5).
