# Research: Glow and trails (feature 051)

## How the two types draw today

- **Spirograph** (`spirograph.write_spirograph_frames`) and **Polychord** (`polychord.write_polychord_frames`) build everything for the whole file first.
- Then a `ThreadPoolExecutor` (`SAVE_WORKERS` threads) draws each frame on its own with matplotlib (`_frame()`, a `Figure` with `facecolor` = the background) and saves it as a PNG.
- No frame depends on another. A trail breaks that, so the drawing and the effect must be split (Decision 4).
- Polychord knows the frame rate (`PolychordData.frame_rate`). Spirograph doesn't, and `write_frames` has no frame-rate parameter. The job has `fps`.

## Decision 1: work in "offset from the background"

**Decision.**
- Every effect works on `PictureOffsets`: the picture minus the background color, a signed float per channel.
- Fading toward the background means shrinking the offsets toward 0.
- Glow is an offset in the line's direction.

**Rationale.** It makes "fade into the picked background" (spec US1-3) and light backgrounds work with one rule:
- On black, the offsets are the colors themselves.
- On a light background, a darker line has negative offsets, and its glow is a soft shadow tinted toward the line color, still "a halo of its own color".

## Decision 2: the trail fade reaches the background exactly at the trail length

**Decision.**
- Per frame, each channel's offset magnitude `v` becomes `max(0, (v + 17) k − 17)`, keeping its sign.
- `k = 0.5 ** (4 / (frame_rate × trail))`, so the half-life is a quarter of the trail.

**Why 17.** For a sequence `v ← (v + c′) k − c′`, the solution is `v_n = (v_0 + c′) kⁿ − c′`. With `kᴺ = 1/16` at `N = frame_rate × trail` frames, `v_N = 0` exactly when `c′ = v_0 / 15`. With the brightest offset `v_0 = 255`, that gives `c′ = 17`. So:
- every offset, which is at most 255, reaches 0 within the trail length (SC-001: ±1 frame from rounding `N`);
- the fade is smooth and mostly exponential, with no visible step at the end;
- it is set in seconds, so it looks the same at any frame rate (FR-003).

**Alternatives rejected.**
- A plain exponential that reaches "invisible" (less than 0.5) at the trail length: its half-life is only 11% of the length, so a 1-second trail looks like a 0.1-second smear.
- A linear fade: an abrupt, dull look, and the end of each trail is visible.

**Revised during implementation (by eye).**
- **The values:** the half-life is a **sixth** of the trail: `k = 0.5 ** (6 / (frame_rate × trail))` and `c′ = 255 / 63 ≈ 4.05` (in code, `v k − c′ (1 − k)`).
- **Why:** with a quarter (`c′ = 17`), Spirograph's curves, which change shape every frame, piled up over a second into a solid disc.
- **Still gone at the trail length:** the line is visible (at least 0.5) at 90% of the trail, and it reaches exactly 0 at the trail length.

## Decision 3: lines over the trail, by real coverage

**Decision.**
- When an effect is on, `_frame()` draws the lines on a **transparent** figure (`facecolor` alpha 0). The RGBA buffer gives each pixel's line color and coverage α, which is the `LineLayer`.
- matplotlib's Agg buffer is straight (not premultiplied) RGBA. This is confirmed in implementation by a test.
- The frame is then composed "over" the faded trail: `offset = α (C − B) + (1 − α) faded_trail`.

**Rationale.**
- Where a line is drawn (α = 1), its color is exactly its own (FR-005), whatever trail lies below.
- Anti-aliased edges blend into the trail instead of cutting dark seams through it.
- The rendered frame with its glow is never fed back into the trail, so the glow doesn't build up over frames.

**Alternative rejected.** "Lighten" (keep the larger offset per channel): an older, brighter trail of another color tints a new line, which breaks FR-005.

**Fallback.** If the transparent buffer turns out not to be straight alpha, draw the same lines a second time, in white on black, to get α.

## Decision 4: draw in parallel, apply the effect in order

**Decision.** `glow_trails.write_glow_frames(draw, count, directory, background, settings, frame_rate)`:
- **Both settings 0:** today's loop (threads that draw and save each frame), so the frames are byte-identical (FR-006).
- **Otherwise:** frames in batches of `SAVE_WORKERS × 4`:
  1. draw the batch's layers in parallel (`pool.map` keeps the order);
  2. apply the trail and the glow to each in frame order on one thread;
  3. save the batch in parallel.
- Memory holds one batch, and the result doesn't depend on thread timing (FR-010).

## Decision 5: the glow is two blurs, screened under the lines

**Decision.**
- **Blurs:** `g = strength × GAIN × (0.6 blur(offset, σ₁) + 0.4 blur(offset, σ₂))`.
  - The blurs are of the composed frame's offsets, trails included (spec US2-4).
  - `σ₁ = height / 100` and `σ₂ = height / 30` (4 and 13 px at 400), so the halo scales with the picture (US2-3, SC-002).
  - `strength = glow / 100`.
- **Screen:** `g` is added to the offset by a screen blend in the offset's direction: `o′ = o + g (1 − o / room)`.
  - `room` is `255 − B` for a positive offset and `B` for a negative one.
  - So the result never passes white or black (FR-005, edge case), and overlapping halos soften instead of clipping to flat white.
- **Under the lines:** the screened glow is weighted by `1 − α`, so drawn line pixels keep their color.
- **GAIN** started at 3.0 and was tuned by eye on real frames.

**Results from implementation.**
- **Confirmed:** matplotlib's transparent buffer is straight alpha (a half-covered pixel had the full line color with alpha 192), so the fallback wasn't needed.
- **GAIN = 2.0:** at 3.0, Spirograph's dense curves glowed into one blob. Sample: `sonata.wav` 20–28 s at 30 fps.
- **Speed:** the first version took 3.4× (Spirograph) and 11× (Polychord) as long as with both off. Each blur took up to 34 ms, and everything after the drawing ran on one thread. Now:
  - the halo is worked out on smaller pictures: the narrow blur at half size, the wide one at a quarter, scaled back up with bilinear resizing (`_halo`), which looks the same;
  - only the fade and compose, the trail that needs frame order, run on the main thread, done in place;
  - the glow and the save run on the worker threads while the next layers are drawn ahead.
- **Timing (T021):** 240 frames at 600×400, 4 workers, averaged over 3 runs.

  | | Both off | Defaults | Ratio |
  |---|---|---|---|
  | Spirograph | 7.2 s | 8.8 s | **1.2×** |
  | Polychord | 1.8 s | 3.9 s | **2.1×** |

  **More threads tried and dropped (after implementation).** 240 frames with the defaults; the "both off" time was 2.1 s for Polychord and 11.7 s for Spirograph (the machine was busier than in the table above).

  | Effect threads | 4 | 6 | 8 | 12 | 16 |
  |---|---|---|---|---|---|
  | Polychord | 2.44× | 3.17× | 3.19× | 3.20× | 3.18× |
  | Spirograph | 1.18× | 1.14× | 1.26× | 1.25× | 1.29× |

  The limit is Python's interpreter lock, not the 24 cores. Matplotlib's drawing and the glue between steps hold it, so extra threads mostly wait, and they slow the in-order trail on the main thread. Real gains would need separate processes, or the GPU (moderngl), which is planned with the first shader-based image type.

  Polychord just misses SC-004's 2×. Its drawing is very cheap (about 9 ms a frame), so the effect's fixed per-pixel work (fade, compose, glow, about 25 ms of CPU a frame) is relatively large. In absolute terms a 4-minute song at 30 fps takes about 2 minutes instead of 1.

**Rationale.** A narrow and a wide blur together look like real bloom: a bright core with a soft wide falloff. SciPy's `gaussian_filter` is already a dependency.

**Alternative rejected.** One blur: it gives either a thin fuzz or a dim wash.

## Decision 6: settings, defaults and the wire

**Decision.**
- **Fields:** form fields `glow` (a number from 0 to 100) and `trail` (a number of seconds from 0 to 4).
  - A request that doesn't send them gets 50 and 1 (FR-007, the user's choice B).
  - Both are parsed and echoed for every type, like `background`. Only Spirograph and Polychord use them.
  - Bad values give a 400 before the file is read (FR-009).
- **Python default off:** the Python default (`write_frames`, the writers) is **off** (`NO_GLOW_TRAILS`). The direct-call unit tests keep their pixels, and the API and page carry the user's "on" default.
- **Frame rate:** `write_frames` gains `frame_rate: float | None = None`, passed to `write_spirograph_frames` (new keyword). It is required when `trail > 0`. Polychord uses its `PolychordData.frame_rate`.
- **On the page:** a group "Glow and trails" (`glow-trails`) with Glow (0–100, slider plus number) and Trail length (0–4 s, step 0.1). It is shown for the two types and hidden for the rest (the hide-not-grey rule).

## Decision 7: verification

- **Unit tests:**
  - the checks;
  - the fade reaches 0 at the trail length at 10, 30 and 60 fps;
  - the compose keeps line pixels exactly;
  - the glow stays in range and scales with the size;
  - the threaded and one-by-one results are identical;
  - both writers with 0/0 produce the same pixels as before.
- **API tests:** 400s; the defaults 50/1 echoed; 0/0 identical to the old frames; other types unchanged with any values.
- **Frame check:** `tools/verify_frames_051.py` against the 050 baseline.
  - With `glow=0, trail=0`, all 11 cases must be identical.
  - With the defaults, the 9 other cases must be identical, and Spirograph and Polychord must differ (expected).
- **By eye:** default frames of both types as PNGs, and a short video-like strip of consecutive frames, to judge the trail and the GAIN.
