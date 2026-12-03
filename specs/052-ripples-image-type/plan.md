# Implementation Plan: Ripples image type

**Branch**: `052-ripples-image-type` (work on `main`, not committed) | **Date**: 2026-12-01 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/052-ripples-image-type/spec.md`

## Summary

A new, eleventh image type, `ripples`, draws the music as interfering waves on a lit water surface.

**How the picture works:**
- **Sources:** each note is a wave source at its letter's place on the circle of fifths, with a wavelength set by its pitch.
- **Rings:** each note start sends out a ring whose strength is the start's quasi-decibel amount.
- **Steady waves:** the held loudest notes keep a gentle steady wave (the user's Q1 = B).
- **Fade:** rings fade to nothing over the Ring lifetime.
- **Lighting:** the summed field is colored by the colormap and lit as water (the user's Q2 = B).

**How it is built:**
- **Music logic:** all of it (which notes, starts, strengths, fade) is numpy, reduced per frame to one **radial profile** per source.
- **GPU drawing:** a small fragment shader (moderngl, headless OpenGL 3.3) sums the sources and applies the lighting, at about 0.3 ms a frame on the dev machine's RTX 3060.
- **CPU drawing:** the same formula in numpy, used as the fallback when no GPU context can be created and as the test reference.
- **Starts:** they are the existing ones (`note_onsets.start_moments` with `recent_notes.start_amounts`), measured only for Ripples.
- **Settings:** two new ones, `ripples_sources` (1–12, default 6) and `ripples_lifetime` (1–8 s, default 3), plus the existing Extra notes.

## Technical Context

**Language/Version**: Python 3.10 (backend venv), TypeScript and Vue 3 (frontend)

**Primary Dependencies**: NumPy, Pillow, the existing analysis modules. New: **moderngl ≥ 5.8** (with glcontext), added to `backend/requirements.txt` and already installed in the venv (5.13.0).

**Storage**: PNG frames per job, unchanged

**Testing**: pytest (`backend/tests`), Vitest (`frontend`), the 041 `verify_frames.py` frame check against a baseline made before the change

**Target Platform**: local web app (Windows dev machine with an NVIDIA RTX 3060; must still work without a GPU)

**Project Type**: web application (backend + frontend)

**Performance Goals**: making the frames no slower than Contour (SC-003). GPU drawing 0.3 ms a frame, PNG save about 3 ms in a thread pool, profiles a few ms in numpy. The CPU fallback is 140–370 ms a frame (research probe 2).

**Constraints**:
- Every other type stays byte-identical (FR-011, SC-005).
- Deterministic on one machine (FR-012).
- Settings are checked before the file is read (FR-010).
- No GPU means the CPU fallback and a logged warning, never an unexplained failure (FR-013).
- The profile texture is read with `texelFetch` and an explicit `mix`, not hardware filtering, so the GPU matches numpy.

**Scale/Scope**: 2 new backend modules (`ripples.py`, `ripple_gpu.py`), array_types, image_types, frame_rendering, held-notes counting, the router, requirements; 6 frontend files; help, README; tests (new and the image-type lists)

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- [x] **I. Every function is typed**:
  - every function of `ripples.py` and `ripple_gpu.py` has full annotations;
  - `RipplesSettings` and `RippleStarts` are frozen dataclasses;
  - `RippleRenderer` methods are typed (moderngl objects as `moderngl.Context` and the like);
  - `test_type_hints.py` will pass.
- [x] **II. Every array is documented with its meaning and shape**: new aliases in `array_types.py`, each with Shape / Meaning / Made by: `SourcePlaces`, `Wavelengths`, `SteadyValues`, `RadialProfiles`, `SourceNotes`, `WaveField`, `WaveSlopes` (data-model.md). The existing `StartTimes`, `StartAmounts`, `ColorTable` and `Pictures` are reused.
- [x] **III. Every processing module states its order of operations**:
  - `ripples.py` and `ripple_gpu.py` each get an `Order of operations`;
  - `frame_rendering` gains the Ripples branch in its docstring;
  - `image_types.py` gains a MEASURE kind STARTS and a `ripples` block, and its type list grows to eleven;
  - both new modules are added to `PROCESSING_MODULES` in `test_documentation.py`.
- [x] **Quality gates**:
  - the full backend suite is compared with the current 32-id failure baseline;
  - `verify_frames.py` is run with a baseline made before any code change, and the ten existing types must be identical.

No violations.

## Project Structure

### Documentation (this feature)

```text
specs/052-ripples-image-type/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/ripples.md
├── checklists/requirements.md
└── tasks.md                     # made by /speckit-tasks
```

### Source Code (repository root)

```text
backend/
├── requirements.txt                 # + moderngl>=5.8
├── app/routers/jobs.py              # ripples_sources / ripples_lifetime fields, parse, MEASURE STARTS for ripples, pass, echo
└── app/services/
    ├── ripples.py                   # NEW: settings, ripple_starts, places, wavelengths, steady values, profiles, CPU field + shade, writer
    ├── ripple_gpu.py                # NEW: gpu_available, RippleRenderer (moderngl context, shader, textures, readback)
    ├── array_types.py               # 7 new aliases
    ├── image_types.py               # "ripples" last; STARTS + ripples block in the overview
    ├── frame_rendering.py           # ripples / ripples_settings params, branch, extra-notes count
    └── held_notes.py (notes_of)     # Ripples: n = min(sources, 8)
backend/tests/
├── test_ripples.py                  # NEW: settings, places, wavelengths, profiles, fade timing, calm color, interference, writer (CPU)
├── test_ripple_gpu.py               # NEW: GPU vs CPU within tolerance; skipped without a GPU
├── test_ripples_api.py              # NEW: 400s, defaults, echo, other types unaffected, frames made
├── test_documentation.py            # the two modules in PROCESSING_MODULES
└── the image-type and echo-list tests (test_image_types, *_api message/count, the five echo lists, test_frame_size, test_contour_beat_wave)
frontend/src/
├── utilities/validation.ts (+test)  # IMAGE_TYPES, ranges, validate/format, usesHeldNotes, hasBackground
├── utilities/groups.ts (+test)      # "ripples" group
├── utilities/help.ts (+test)        # two help texts, image type help paragraph
├── api.ts (+test)                   # settings and result fields
├── components/SettingsForm.vue (+test)
└── App.vue (+test)                  # result lines
README.md                            # feature 052 bullet; requirements note
```

**Structure Decision**: the existing web-app layout.
- **`ripples.py`:** keeps all the music logic and the CPU reference, like the other type modules.
- **`ripple_gpu.py`:** only the moderngl drawing, so the GPU code is in one place, ready for the next shader types (lit 3D Contour, GPU glow) in `docs/visual-ideas.md`.

## Complexity Tracking

No constitution violations.

One deliberate duplication: the lighting formula is written twice, in GLSL and in numpy. That's the price of a tested fallback, and the GPU-against-CPU test keeps the two in step.
