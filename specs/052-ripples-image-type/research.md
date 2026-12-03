# Research: Ripples image type (feature 052)

## Probe 1: moderngl on this machine

`moderngl` 5.13.0 (with `glcontext` 3.2.0) was installed into `backend/.venv` with pip. A standalone (headless) context opens on the dev machine: **NVIDIA GeForce RTX 3060**, OpenGL 3.3 core, driver 560.94.

Probe: `scratchpad/gl_probe.py`, a full-screen fragment shader summing 64 sine sources at 600×400, read back as RGB bytes.

| Measure | Result |
|---|---|
| 240 frames, render + readback | 0.07 s, **0.29 ms a frame** |
| Same frame drawn twice | byte-identical |
| A context created from another thread | works |

**Decision.** Use `moderngl.create_standalone_context()` (OpenGL 3.3 core), one context per job, on the job's thread. Render into a 600×400 RGBA8 framebuffer and read it back as RGB bytes.

**Rationale.** It is the library the user named. The context is headless, so it fits writing PNG frames, and the drawing costs nothing next to the PNG save (about 3 ms).

**Alternatives rejected.**
- *A real window (pyglet, glfw):* not needed for frames on disk.
- *Vulkan or compute shaders:* far more code for no gain at this size.

## Probe 2: what a CPU drawing of the same field costs

The same field drawn in numpy (`scratchpad/cpu_probe.py`: per-source distance, profile lookup, sine, analytic gradient, 600×400) takes:
- **137 ms a frame with 12 sources**;
- **373 ms with 32 sources**.

That's 500 to 1300 times the GPU, and about 17 to 45 minutes for a 4-minute song at 30 fps.

**Decision (FR-013).**
- **The fallback:** a numpy fallback (`renderer="cpu"`) draws exactly the same formula. A job uses the GPU when a context can be created (`renderer="auto"`); otherwise it logs a warning and draws on the CPU.
- **The tests:** they use the CPU drawing as the reference for the GPU drawing.

**Rationale.**
- The spec accepts a slower fallback.
- A fallback never fails a job on a machine without a usable GPU, such as a remote desktop session or a CI box.
- A numpy reference makes the shader testable: the GPU result must match it within a tolerance, which is the only exact check a shader can have.

**Alternative rejected.** Refusing without a GPU: simpler, but a job could fail on the same machine depending on how it is reached, and the tests would have no reference.

## Decision 1: the music logic is a radial profile per source, made in numpy

A source's contribution at a pixel at distance `d` from it, at time `t`, depends only on what the source emitted at the time `τ = t − d / c` (`c` is the speed of the waves). So, for each frame, each source is reduced to a **radial profile**: its envelope as a function of distance, sampled at `K` points from 0 to the farthest a living wave can be (`c × lifetime`).

The shader (or the numpy fallback) then only computes, for each pixel:

```
h = Σ_sources  profile_s(d_s) · sin(2π d_s / λ_s − 2π f_c t)
```

It also computes the slope of that field for the lighting.

**What goes into a profile** (all numpy, all testable exactly):
- **The steady wave (Q1 = B):** `STEADY_WEIGHT × value_n(τ)`, where `value_n` is the note's value (the square root of its strength over the loudest of the file, 0 to 1, as Spirograph) while it is among the held loudest `n` notes of the frame (`held_notes.hold_loudest`, Number of sources and Extra notes), and 0 otherwise. The value is interpolated linearly between frame middles.
- **The start rings:** for each start `j` that the note takes part in, `amount_jn × u e^(1−u)` with `u = (τ − t_j) / σ_n` for `τ ≥ t_j` and 0 before, where `σ_n = λ_n / c`. That's a pulse that begins exactly at the ring's front, peaks one wavelength behind it and dies away over a few wavelengths, showing two or three crests.
  - **Revised in implementation:** a symmetric Gaussian was planned. It would put half the pulse ahead of the front, so a ring would show before its note starts. The one-sided pulse is causal.
  - **Starts and amounts:** they come from `note_onsets.start_moments()`, `note_onsets.note_rises()` and `recent_notes.start_amounts()`, the same starts and the same quasi-decibel amounts (0 to 1) that the Energy graphs use. A note "takes part" by the existing rule (its rise is at least half the window's largest, plus the neighbour rule).
- **The age fade:** everything is multiplied by `(1 − age / lifetime)²` for `age = d / c` below the lifetime, and 0 after it.
  - **Revised in implementation:** the pulse's tail meant a low note's ring with a 1-second lifetime still had 26% of its strength at the lifetime. So each ring is also multiplied by `(1 − (t − t_j) / lifetime)²`, the age of its start, and left out once that age reaches the lifetime.
  - **Result:** a ring fades smoothly, is below 1% one frame before its lifetime, and is gone at it (SC-001), at any frame rate (tested at 10, 30 and 60 fps).
  - **Threshold:** a source whose profile never reaches `MIN_STRENGTH = 1e-4` isn't drawn. That's far below one step of the colors, and it absorbs the rounding at the exact lifetime.
- **Near the source:** the profile is multiplied by `smoothstep(0, λ_n, d)`, so the source point isn't a spike.

**Rationale.**
- The sum over pixels, the expensive part, is tiny GPU code.
- Everything musical (which notes, when, how strong, the fade) is numpy and unit-testable.
- The shader has no loops over rings or history, only over sources.
- It also gives the exact same input to the GPU and the CPU drawing.

**Alternatives rejected.**
- *A list of rings in uniforms:* the shader would need its own fade and steady-wave logic, duplicated in GLSL and numpy.
- *A full time × note texture:* the textures get large on long files (up to 30000 frames), and the fade logic would again live in GLSL.

## Decision 2: sources, places, wavelengths, speed

- **Sources:** the notes whose profile is not all 0 in the frame: the held loudest `n` notes for the steady wave, and the notes of the rings still alive. At most `MAX_SOURCES = 32` are drawn, the ones with the largest profile peaks. More is rare: a loud chord brings 5 to 7 notes.
- **Place:** a circle centered in the picture with radius `SOURCE_RING = 0.3 × min(width, height)` (120 px at 600×400). The letter's place follows Chromatic Decay: clockwise from the top in fifths order, C at the top (`7 (letter − 3) mod 12`, letters counted from A). All octaves of a letter share the place (FR-002).
- **Wavelength:** `λ(i) = height × 0.12 × (1/8)^(i / 83)` for note index `i` (0 to 83). That's 48 px for the lowest note and 6 px for the highest at 400 high, and it scales with the picture (FR-003). Over 7 octaves the wavelength shrinks 8 times, about 0.74 an octave rather than the physical 0.5, so the highest notes don't turn into pixel noise and the lowest don't fill the picture.
- **Speed:** `c = 0.25 × diagonal` per second (180 px/s at 600×400), so with the default 3 s lifetime a ring reaches 0.75 of the diagonal before it is gone. It is the same for every note.
- **Ripple drift:** the crests inside the envelopes move outward at a fixed `f_c = 1.5` wavelengths a second, the same for every note. If the crests moved at `c`, a 6 px wave would move 30 wavelengths a second and alias at 30 fps (the wagon-wheel effect). At 1.5 a second it moves smoothly at every frame rate of 6 or more. The envelopes (rings and swells) still travel at `c`, which looks like the dispersion of real water waves.

## Decision 3: the lit water surface (Q2 = B)

From `h` and its gradient `∇h`:
- **The color:** `level = 0.5 + 0.5 tanh(HEIGHT_GAIN × h)`, looked up in the colormap's 256-entry table (`colormaps.lookup_table`) at index `floor(255 × level + 0.5)`, computed the same way in GLSL and numpy (GLSL's `round()` leaves halves to the driver). Calm water (`h = 0`) is index 128, `colormaps.MIDDLE_COLOR_ROW`, the background of the other pictures; a test pins it.
- **The normal:** `n = normalize(−SLOPE_GAIN × ∇h_shading, 1)`.
  - **The shading slope:** `∇h_shading` uses each source's carrier slope as if its wavelength were `λ_ref` (the middle wavelength), so a high note's fine ripples are not much shinier than a low note's.
  - **Why the color doesn't use it:** the color uses the real `h`.
- **The light:** a fixed direction from the upper left, `L = normalize(−0.5, −0.6, 0.8)` in picture axes (y down). With the half vector `H` of `L` and the viewer `(0, 0, 1)`:
  - **Diffuse:** `shade = (A + D·max(n·L, 0)) / (A + D·(n₀·L))`, which is exactly 1 for calm water.
  - **Highlight:** `spec = S × max(0, max(n·H, 0)^P − (n₀·H)^P)`, which is exactly 0 for calm water.
  - **The pixel:** `rgb = clamp(color × shade, 0, 1)`, then screened toward white by `spec`: `rgb + spec × (1 − rgb)`. That can't pass white (FR-007).
- **The values:** `HEIGHT_GAIN`, `SLOPE_GAIN`, `A`, `D`, `S` and `P` start at 1.2, 2.0, 0.55, 0.45, 0.6 and 40, and are tuned by eye on `sonata.wav` and `almost2.wav`, recorded here at implementation.
- **Calm water:** it is exactly the colormap's middle entry, pinned by a test.

**Tuned by eye (T017)** on `almost2.wav` and `sonata.wav` 20–28 s at 30 fps:

| Constant | First value | Final value | Why |
|---|---|---|---|
| `HEIGHT_GAIN` | 1.2 | **0.6** | 1.2 drove the waves into hard bands of the colormap's two ends. |
| `SLOPE_GAIN` | 2.0 | **6.0** | At 2.0 the light was invisible: the picture looked like a flat colormap. |
| `AMBIENT` / `DIFFUSE` | 0.55 / 0.45 | **0.35 / 0.65** | More contrast between slopes facing toward and away from the light. |
| `SPECULAR` / `SHININESS` | 0.6 / 40 | **0.7 / 24** | Broader highlights that catch on the crests. |

With these values, a light sequential colormap such as Blues looks like real water. The default coolwarm shows red and blue crests with lit and shaded sides. The GPU and the numpy drawing agreed within 2 levels on every pixel of the synthetic test frames (largest difference 2).

## Decision 4: frames, threads and determinism

- **The writer:** `ripples.write_ripples_frames()` makes all profiles frame by frame, in order and in numpy.
  - **GPU:** it renders each frame on the job's one context, on the calling thread, and hands the RGB bytes to a pool of `SAVE_WORKERS` threads that save the PNGs. At most `4 × workers` frames are pending, so memory is bounded.
  - **CPU fallback:** the pool draws and saves the frames, since the numpy drawing releases the interpreter lock in its large array operations.
- **Determinism:** the profile doesn't depend on the order of frames, and the GPU result is repeatable on one machine (probe 1), so FR-012 holds.
- **Interpolation:** the profile texture (R32F, `K × MAX_SOURCES`) is read with two `texelFetch` calls and an explicit `mix`, not the hardware's linear filter. That filter uses reduced-precision weights on NVIDIA hardware and would drift from numpy's `interp`.
- **Size:** `K = 2048` samples, so the step is at most 0.71 px even at the longest lifetime (8 s × 180 px/s = 1440 px).

## Decision 5: settings, the page and the wire

- **The settings:**
  - `ripples_sources`, **Number of sources** (1 to 12, default 6): how many of the loudest notes keep a steady wave.
  - `ripples_lifetime`, **Ring lifetime** (1 to 8 seconds, step 0.5, default 3): how long a ring, and the trail of a steady wave, lasts.
  - Both are parsed and echoed for every type, checked before the file is read, and used by Ripples only. A setting that isn't sent gets its default.
- **Extra notes (k):** they apply, so Ripples joins the types that take the n loudest notes (`notes_of()` returns the smaller of `ripples_sources` and 8), and the page shows the Held notes group.
- **On the page:**
  - a "Ripples" group (`ripples`) with the two sliders;
  - Held notes is shown;
  - Local peaks, Background and Glow and trails are hidden, because Ripples has no beat and fills the picture.
  - The result list shows "Number of sources" and "Ring lifetime".
- **Measurement:** a new MEASURE kind, STARTS. The job calls `ripples.ripple_starts()` (`start_moments`, `note_rises`, `start_amounts`), which gives a `RippleStarts` (times and amounts), only for Ripples.
- **The wave speed** is not a setting (spec assumption). It can be added later.

## Timing (T027, SC-003)

`backend/audio/sonata.wav` 20–50 s (30 seconds, 900 frames at 30 fps) through the API, 3 runs each, on the dev machine (RTX 3060):

| | Run 1 | Run 2 | Run 3 | Mean |
|---|---|---|---|---|
| Contour | 15.95 s | 21.32 s | 21.13 s | 19.47 s |
| **Ripples** | 6.89 s | 7.21 s | 7.26 s | **7.12 s** |

- **SC-003 is met:** Ripples takes about a third of Contour's time.
- **The starts:** `ripple_starts`, the measurement Contour doesn't have, took 0.42 s for 72 starts, so the feared cost of the band-filtered starts is small.
- **60 frames of the same file:**

  | Drawing | Total | A frame |
  |---|---|---|
  | Graphics card | 0.35 s | 5.8 ms (profiles, drawing and saving) |
  | numpy fallback | 3.34 s | 56 ms |

  The fallback is about 10 times slower here (few sources), and up to 370 ms a frame with 32 sources (probe 2).

## Decision 6: verification

- **Unit tests (CPU, exact):**
  - **Profiles:** a single start makes a pulse at radius `c (t − t₀)`; a ring is 0 at and after its lifetime; the steady wave follows the value;
  - **Places:** they match Chromatic Decay's letter places, with C at the top;
  - **Wavelengths:** they fall with the note index and stay within 6 to 48 px at 400 high;
  - **Calm water:** it is exactly the middle colormap entry;
  - **Interference:** two sources give bands that neither gives alone.
- **GPU against CPU:** for a few synthetic frames, at least 99.5% of the pixel channels within 2 levels, and none more than 8 apart. These tests are skipped, with the reason, when no GPU context can be created.
- **API tests:** the 400s, the defaults echoed, the settings with other types changing nothing, and the type listed last.
- **Frame check:** `specs/041-code-readability-docs/tools/verify_frames.py` against a baseline made before the change. The ten existing types must be identical (SC-005).
- **By eye:** default frames and a strip of consecutive frames of `sonata.wav` and `almost2.wav`, used to tune the gains.
- **Timing (SC-003):** Ripples against Contour, on a 30-second file at 30 fps.
  - **Risk:** the starts (`start_moments`) filter the waveform near each start, and Contour doesn't do this. If the measurement makes Ripples slower than Contour, that's reported, as with feature 051.
