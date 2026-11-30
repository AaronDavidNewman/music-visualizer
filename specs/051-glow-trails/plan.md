# Implementation Plan: Glow and trails for Spirograph and Polychord

**Branch**: `051-glow-trails` (work on `main`, not committed) | **Date**: 2026-11-29 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/051-glow-trails/spec.md`

## Summary

Two new request settings, `glow` (0–100 %, page and API default 50) and `trail` (0–4 seconds, default 1), change how Spirograph and Polychord frames look:
- **Trail:** each frame is drawn over a faded copy of the frame before it, which fades into the background and is gone after `trail` seconds.
- **Glow:** a soft halo of each line's color, made from two blurs of the frame's lines and screened under them, so the lines keep their colors and nothing passes white.

A new module `glow_trails.py` holds the checks, the fade, the glow and one writer, `write_glow_frames()`. That writer replaces each type's `ThreadPoolExecutor` loop:
- **Both settings 0:** it runs today's loop unchanged, so the frames are byte-identical.
- **Otherwise:** it draws batches of frames in parallel, applies the trail and the glow one frame after another in order, then saves.

For the effects, both types draw their lines on a **transparent** canvas, so each pixel's line color and coverage are known exactly and lines can be laid over the trail.

`jobs.py` parses, checks and echoes the two values for every type. `frame_rendering.write_frames` passes them and the frame rate to the two writers. The page gets a "Glow and trails" group for the two types.

## Technical Context

**Language/Version**: Python 3.11+ (backend), TypeScript and Vue 3 (frontend)

**Primary Dependencies**: NumPy, SciPy (`scipy.ndimage.gaussian_filter`, already a dependency), matplotlib (the existing drawing), Pillow; Vue, Vitest. No new dependency.

**Storage**: PNG frames per job, unchanged

**Testing**: pytest (`backend/tests`), Vitest (`frontend`), the 041 `verify_frames.py` frame check through a 051 wrapper

**Target Platform**: local web app (Windows dev machine)

**Project Type**: web application (backend + frontend)

**Performance Goals**: with both effects on, at most 2× the time to make the frames (SC-004). Two blurs of a 600×400 frame take about 20 ms, against roughly 40–80 ms for the matplotlib drawing.

**Constraints**:
- Both settings 0 → byte-identical frames (FR-006).
- Order-independent result despite threaded drawing (FR-010).
- Memory bounded: frames are handled in batches, never all at once.
- Settings checked before the file is read (FR-009).

**Scale/Scope**: 1 new module, 2 writers, frame_rendering, the router, array_types, 4 frontend files, help, README, tests

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- [x] **I. Every function is typed**:
  - The new functions in `glow_trails.py` have full annotations, and `GlowTrails` is a frozen dataclass.
  - `test_type_hints.py` will pass.
- [x] **II. Every array is documented with its meaning and shape**:
  - New aliases in `array_types.py`, each with Shape / Meaning / Made by:
    - `LineLayer` `(height, width, 4)` float32: line color and coverage on a transparent canvas.
    - `PictureOffsets` `(height, width, 3)` float32: a picture minus its background, signed.
  - Docstrings use them.
- [x] **III. Every processing module states its order of operations**:
  - `glow_trails.py` gets an `Order of operations`.
  - `spirograph.py` and `polychord.py` gain a step for it.
  - `frame_rendering` step 4 lists the two settings.
  - The pipeline overview in `image_types.py` gains a line under DRAW.
- [x] **Quality gates**:
  - The full backend suite is compared with the 32-id failure baseline.
  - A 051 frame-check wrapper sends `glow=0, trail=0` and must match the 050 baseline for all 11 cases.
  - The default run must match it for the 9 cases other than Spirograph and Polychord.

No violations.

## Project Structure

### Documentation (this feature)

```text
specs/051-glow-trails/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/glow-trails.md
├── checklists/requirements.md
├── tools/verify_frames_051.py   # made during implementation
└── tasks.md                     # made by /speckit-tasks
```

### Source Code (repository root)

```text
backend/app/
├── routers/jobs.py                 # _parse_glow, _parse_trail, Form fields, pass fps + settings, echo
└── services/
    ├── glow_trails.py              # NEW: GlowTrails, checks, fade, glow, compose, write_glow_frames
    ├── array_types.py              # LineLayer, PictureOffsets
    ├── spirograph.py               # transparent layer drawing; frame_rate + glow_trails params; write_glow_frames
    ├── polychord.py                # the same
    ├── frame_rendering.py          # frame_rate + glow_trails params passed to the two writers
    └── image_types.py              # overview line
backend/tests/
├── test_glow_trails.py             # NEW: checks, fade timing, compose, glow, order independence, writers
├── test_glow_trails_api.py         # NEW: 400s, defaults echoed, 0/0 identical, other types unchanged
├── test_spirograph*.py, test_polychord*.py   # API tests that compare default pixels get glow=0, trail=0
└── the five echo-list API tests    # "glow", "trail" keys
frontend/src/
├── api.ts, api.test.ts             # Settings.glow/trail, JobResult.glow/trail, form fields
├── utilities/validation.ts         # GLOW_TRAIL_TYPES, defaults, validateGlow, validateTrail
├── utilities/groups.ts, groups.test.ts      # "glow-trails" group for spirograph + polychord
├── utilities/help.ts, help.test.ts # glowHelp, trailHelp
├── components/SettingsForm.vue, SettingsForm.test.ts
└── App.vue                         # result lines
README.md                           # feature 051 bullet
```

**Structure Decision**: the existing web-app layout. The effect is one shared module that both writers call, the way `held_notes` and `background` are shared.

## Complexity Tracking

None.
