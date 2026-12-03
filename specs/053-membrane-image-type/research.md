# Research: Membrane image type

## Decision 1: Two modules beside Ripples, sharing its helpers

- **Decision:** `membrane.py` holds the music logic and the numpy drawing, and `membrane_gpu.py` holds the moderngl drawing.
  - **What Membrane imports from `ripples`:** the places, the wavelengths, the steady values, the starts, the wave speed, the drift, `shade()`, `lighting()` and the constants.
  - **What it imports from `ripple_gpu`:** `gpu_available()`.
- **Rationale:** FR-002 asks for the same harmony map, held-note waves and lighting. FR-010 asks that Ripples not move. Importing (never editing) gives both.
- **Alternatives considered:**
  - A mode flag inside `ripples.py`. Rejected: it would touch Ripples' code paths and its shader.
  - A shared base renderer class. Rejected: it would mean editing `ripple_gpu.py` too.

## Decision 2: The train, from the approved prototype, with three fixes

**Two components a source.** The shader reads two radial profiles a source:
- `A(d)` multiplies `sin c` and `B(d)` multiplies `cos c`, with `c = 2π (d / λ − drift)`, Ripples' crest phase;
- the height is `A sin c + B cos c`;
- the shading slope uses `A cos c − B sin c`.

The steady wave is in `A` only, which makes it exactly Ripples' plain wave.

**One train.** For a start at `t0` of amount `m`, at the time `t`, with:
- `τ = t − t0`;
- `F = V τ` (the front, where `V` is Ripples' wave speed);
- `λ` the note's wavelength and `k0 = 2π / λ`.

The parts are:
- **Envelope:** `env = m · exp(−½ ((d − F) / σ)²) · sqrt(λ / σ)`, with `σ = sqrt((spread · F)² + λ²)`.
  - The middle moves at `V` (SC-001).
  - The width grows in proportion to the distance, plus about a wavelength (FR-003).
  - `sqrt(λ/σ)` keeps the energy of the widening group.
- **Phase:** `ψ = −k0 F² / dd + 2 k0 F − k0 d + (2π DRIFT t0 mod 2π)`, with `dd = clip(d, F/2, 2F)`.
  - The local crest spacing is `λ (d / F)²`: exactly λ in the middle (US2 scenario 2), wider ahead and finer behind, so the long crests lead, as in deep water.
  - The `t0` term keeps the crests continuous with Ripples' drift. At the middle the crests move at `DRIFT · λ` a second, like Ripples' crests.
- **Components:** `A += env · L · cos ψ` and `B += env · L · sin ψ`.

**The fixes:**
1. **The fade by age (FR-004).** The prototype faded a train only by the age of its start, `(1 − τ / lifetime)²`. Membrane also applies Ripples' second fade, the age of what was sent out, counted at the train's middle (`d = F`), so a train fades as `(1 − τ / lifetime)⁴`, as a Ripples ring does at its front.
   - **Why not by distance:** fading by distance would pull the peak of the group inward late in its life, so its middle would seem to slow down (the SC-001 problem again).
   - **Near the source:** the smoothstep near the source is kept. The steady waves keep Ripples' fade by distance.
2. **A rise.** A train used to appear in one frame. It is now multiplied by `smoothstep(0, 1, F / λ)`, so it grows over its first wavelength of travel.
3. **The limiter `L(d)` (FR-005).** It softens a train where its crests would flicker or be too fine. Its three factors are smoothsteps:
   - **Crest motion.** The phase turns at the rate `|∂Φ/∂t|`, where `Φ = ψ + c` is the full phase. Inside the clip, `∂Φ/∂t = 2 k0 V (1 − F / dd) − 2π DRIFT`. The factor goes from 1 at 40% to 0 at 100% of `2π · ⅓ · 30` rad/s, a third of a turn a frame at 30 fps.
     - **Why 40%:** the first value, 75%, cut the inner edge of a fine train over about 5 px, less than the 6 px a train moves in a frame, so points went from a third of the strength to nothing between two frames.
     - The frame rate is fixed at 30 for this, so the pictures do not depend on the job's frame rate.
     - A third of a turn of the phase is a third of the local spacing, whatever the spacing.
   - **Crest spacing.** The local spacing is `2π / (∂Φ/∂d)`. The factor goes from 1 at 4 px down to 0 at 3 px.
   - **Profile sampling.** The A/B profiles oscillate at `|∂Φ/∂d − k0|`. The factor goes from 1 at 6 samples a period down to 0 at 4, so linear interpolation of the profile stays faithful.

- **Rationale:** this is the user's approved look with its two known problems fixed, and every guarantee comes from the formula itself.
- **Alternatives considered:**
  - A real wave equation with dispersion, simulated on a grid. Rejected: it is slower, the GPU and numpy would no longer match by formula, and the look would change.
  - Removing the clip of `dd`. Rejected: outside `[F/2, 2F]` the envelope is already below 1e-5 once the train has travelled a few wavelengths, and the limiter handles the first frames.

## Decision 3: The reflecting edges, from mirror images (revision 1)

- **Decision:** the drumhead is the whole picture and its four edges reflect.
  - A flat edge reflects exactly like a mirror: what comes back off an edge is the wave of the source's mirror image across it, upside down.
  - Each source is drawn with nine images (`image_sources()`): itself, its mirrors across the four edges (sign -1) and across the four corners (two reflections, sign +1).
  - On an edge, the direct wave and its mirror are at the same distance, so they cancel exactly: the edge is still, as a drumhead fixed at its rim.
  - The shading slope of an image is the same as a source's, along `(p - image) / d`.
  - The CPU skips an image whose nearest distance from the picture is beyond the profile (it would add 0); the GPU adds all nine (the profile reads 0 beyond its end).
- **Left out:** three or more reflections. They have travelled at least two widths of the picture, and faded.
- **History:** the first build (Q1 = B as specified) had a round rim of radius half the smaller side. Its reflections came from a precomputed table of the shortest and longest stationary paths source -> rim -> point (256 × 256, built in about 1 s, accurate to 2e-5 of the radius), with the calm color darkened outside the rim. The user: "I wasn't expecting the circle viewport. I'd prefer to take up the whole rectangle." The table, the mask and their aliases were removed.
- **Alternatives considered:** keeping the round rim's reflections but drawing the whole rectangle (the waves would bounce off an invisible circle and the corners would be still), or no reflections at all (the prototype). The edges of the picture are the drumhead the user now sees, so they reflect.

## Decision 4: The GPU drawing

**The textures:**
- **Profiles:** `R32F` of `2048 × 64`. Source `i` has its A row at `2i` and its B row at `2i + 1`.
- **Colormap:** the same 256 × 1 texture as Ripples'.

Every read is a `texelFetch` with an explicit bilinear or linear mix, as in Ripples.

**Each pixel and source:** for each of the nine images (a `vec4` uniform: x, y, sign, wavelength; 32 × 9 of them), the two profile components at the distance, `sign (A sin c + B cos c)` for the height and the same with the change for the slope; then the lighting, as in Ripples.

## Decision 5: Settings

| Setting | Field | Range | Default | Message |
|---|---|---|---|---|
| Number of sources | `membrane_sources` | whole 1–12 | 6 | "The Membrane number of sources must be a whole number from 1 to 12." |
| Ring lifetime | `membrane_lifetime` | 1–8 s | 3 | "The Membrane ring lifetime must be a number of seconds from 1 to 8." |
| Spread | `membrane_spread` | 0.02–0.3 | 0.1 | "The Membrane spread must be a number from 0.02 to 0.3." |

- **Rationale:**
  - **Spread:** the prototype's 0.1 is the approved look. At 0.02 a train stays a narrow group of a few crests, and at 0.3 it smears across the drum within a second.
  - **Messages:** they name Membrane, because all settings are checked for every type, and a bad Membrane setting must not read like a Ripples one.
- **On the page:**
  - the Spread slider steps by 0.01 and shows a percentage ("10%");
  - the "Held notes" group applies, with Extra notes up to `min(sources, 8)`, as in Ripples;
  - Background, glow and trails do not apply.

## Decision 6: Speed

Measured (T025, scratchpad `memtime.py`): 30 s of `sonata.wav` at 30 fps (900 frames, 600 × 400) through the API, three runs each.

| Type | Runs (s) | Mean |
|---|---|---|
| Contour | 13.05, 12.85, 12.79 | 12.9 s |
| Ripples | 4.89, 5.29, 5.13 | 5.1 s |
| Membrane | 7.58, 6.14, 6.04 | 6.6 s (the first run includes the 1 s rim table) |

- **SC-004 met:** Membrane takes about half of Contour's time.
- **60 frames of the drawing alone:** 8.2 ms a frame on the graphics card, and 374 ms a frame with the numpy fallback (Ripples' fallback: 56–370 ms).

**Revision 1 (the whole rectangle, mirror images):** Contour 12.70, 12.58, 12.54 (12.6 s); Ripples 4.79, 5.22, 4.95 (5.0 s); Membrane 6.10, 5.85, 6.13 (6.0 s). The drawing alone: 4.4 ms a frame on the graphics card, 432 ms with numpy.
