# Implementation Plan: Membrane image type

**Branch**: `053-membrane-image-type` (work on `main`, not committed) | **Date**: 2026-12-03 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/053-membrane-image-type/spec.md`

## Summary

A new, twelfth image type, `membrane`, draws the music as a struck drumhead: Ripples' sources, wavelengths, held-note steady waves, lighting and colormap, but with two differences.

**Note starts send out trains (dispersion).** Each note start sends out a widening train of crests instead of one ring. This follows the dispersion prototype the user approved (scratchpad `ripproto.py`, variant `disperse`), with three fixes:
- the fade by distance (age) is put back;
- a short rise stops a train from popping up at full strength;
- a limiter softens crests that would move more than a third of their spacing between frames at 30 fps, or that would be finer than the picture can show.

**Edges that reflect (the user's Q1 = B; revision 1: the drumhead is the whole picture).**
- **Where:** the four edges of the picture.
- **What comes back:** every wave reflects, upside down. That covers the trains and the steady waves.
- **How the drawing finds it:** a flat edge reflects like a mirror, so each source is drawn with its mirror images across the four edges (sign -1) and the four corners (sign +1), nine arrivals in all (research Decision 3). (The first build had a round rim read from a reflection table; the user asked for the whole rectangle.)

**How it is built:** it reuses the Ripples machinery.
- **Music logic in numpy:** per frame, each source becomes **two** radial profiles. One multiplies the sine of the crest phase, the other its cosine. That lets the phase of a train change along it.
- **The drawing:** a moderngl fragment shader (new `membrane_gpu.py`) adds up each source's direct wave and its two reflections, then lights and masks the picture.
- **The fallback:** the same formula in numpy, which is also the test reference.
- **Ripples itself:** not touched.

## Technical Context

**Language/Version**: Python 3.10 (backend venv), TypeScript and Vue 3 (frontend)

**Primary Dependencies**: NumPy, Pillow, moderngl 5.13 (already required since feature 052), the Ripples module (`ripples.py`) for the shared parts

**Storage**: PNG frames per job, unchanged

**Testing**: pytest (`backend/tests`), Vitest (`frontend`), the 041 `verify_frames.py` frame check against a baseline made before the change

**Target Platform**: local web app (Windows dev machine with an NVIDIA RTX 3060; must still work without a GPU)

**Project Type**: web application (backend + frontend)

**Performance Goals**:
- **Overall:** no slower than Contour (SC-004).
- **GPU:** about 3× Ripples' shader work per source (three arrivals), still around a millisecond a frame.
- **CPU fallback:** about 3× Ripples' cost. The per-letter reflection maps are made once per job.

**Constraints**:
- Ripples and every other type stay unchanged (FR-010, SC-005). Membrane imports Ripples' helpers and changes none of them.
- Deterministic (FR-011).
- Settings are checked before the file is read (FR-009).
- The GPU stays within 2 levels of numpy: tables are read with `texelFetch` and an explicit mix, never hardware filtering.

**Scale/Scope**:
- 2 new backend modules (`membrane.py`, `membrane_gpu.py`);
- existing backend files: array_types, image_types, frame_rendering, held_notes `notes_of`, the router;
- 6 frontend files, plus help and README;
- tests: new ones, plus updates to the image-type lists.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- [x] **I. Every function is typed**:
  - every function of `membrane.py` and `membrane_gpu.py` has full annotations;
  - `MembraneSettings` is a frozen dataclass;
  - `test_type_hints.py` will pass.
- [x] **II. Every array is documented with its meaning and shape**:
  - new aliases in `array_types.py`, each with Shape / Meaning / Made by: `TrainProfiles` `(sources, 2, 2048)`, `ImageSources` `(12, 9, 3)` and `ProfileDistances` `(2048,)` (data-model.md);
  - the Ripples aliases (`SourcePlaces`, `Wavelengths`, `SteadyValues`, `SourceNotes`, `WaveField`, `WaveSlopes`) and the shared `StartTimes`, `StartAmounts`, `ColorTable` and `Pictures` are reused.
- [x] **III. Every processing module states its order of operations**:
  - `membrane.py` and `membrane_gpu.py` each get an `Order of operations`;
  - `frame_rendering` gets the Membrane branch in its docstring;
  - `image_types.py` gets a `membrane` block, uses STARTS for it too, and its type list grows to twelve;
  - both new modules go into `PROCESSING_MODULES`.
- [x] **Quality gates**:
  - the full backend suite is compared with the current failure baseline;
  - `verify_frames.py` runs against a baseline made before any code change, and the eleven existing types, Ripples included, must be identical.

No violations.

## Project Structure

### Documentation (this feature)

```text
specs/053-membrane-image-type/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/membrane.md
├── checklists/requirements.md
├── tools/verify_frames_053.py
└── tasks.md
```

### Source Code (repository root)

```text
backend/
├── app/routers/jobs.py              # membrane_sources / membrane_lifetime / membrane_spread fields, parse, STARTS for membrane, pass, echo
└── app/services/
    ├── membrane.py                  # NEW: settings, mirror images, train profiles, CPU field (nine images a source), writer
    ├── membrane_gpu.py              # NEW: MembraneRenderer (moderngl: profile + colormap textures, nine images a source)
    ├── array_types.py               # 3 new aliases
    ├── image_types.py               # "membrane" last; membrane block in the overview
    ├── frame_rendering.py           # membrane / membrane_settings params, branch, extra-notes count
    └── held_notes.py (notes_of)     # Membrane: n = min(sources, 8)
backend/tests/
├── test_membrane.py                 # NEW: settings, mirror images, trains (steady middle, fade, limiter), reflection, writer (CPU)
├── test_membrane_gpu.py             # NEW: GPU vs CPU within tolerance; skipped without a GPU
├── test_membrane_api.py             # NEW: 400s, defaults, echo, other types unaffected, frames made
├── test_documentation.py            # the two modules in PROCESSING_MODULES
└── the image-type and echo-list tests
frontend/src/
├── utilities/validation.ts (+test)
├── utilities/groups.ts (+test)
├── utilities/help.ts (+test)
├── api.ts (+test)
├── components/SettingsForm.vue (+test)
└── App.vue (+test)
README.md
```

**Structure Decision**: Membrane gets its own two modules, mirroring Ripples.
- **`membrane.py`:** imports what is shared (`source_places`, `wavelengths`, `steady_values`, `ripple_starts`/`RippleStarts`, `wave_speed`, `drift_phase`, `shade`, `lighting`, the constants), so Ripples' code and pictures cannot change.
- **`membrane_gpu.py`:** reuses `ripple_gpu.gpu_available()`.

## Complexity Tracking

No constitution violations.

**Deliberate duplication:**
- The lighting lines of the shader are copied from `ripple_gpu.py`. The alternative was to edit Ripples' shader to share them, and Ripples must not move. The GPU-against-numpy tests keep both copies in step with `ripples.shade()`.
- The reflected waves are an approximation, and only the first reflection off each side is drawn (research Decision 3). Later bounces have faded by the time they would arrive, and the caustic's extra pair of paths is left out.
