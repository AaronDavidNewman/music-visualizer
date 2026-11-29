# Implementation Plan: Background color picker

**Branch**: `050-background-color-picker` (work on `main`, not committed) | **Date**: 2026-11-29 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/050-background-color-picker/spec.md`

## Summary

A new `background` request setting (`default` or `#rrggbb`) lets the user choose the background of the nine image types that have one. On the page it is a "Background" field in the Colormap group: a "Default background" checkbox, a native color input and a hex text field. On the server:
- `background.py` checks the value and turns it into `BackgroundColor` (`None` or an RGB tuple).
- `jobs.py` parses it for every type and echoes it.
- `frame_rendering.write_frames` passes it to the nine `write_*_frames`. Each writer uses it in place of the background it works out today (the middle colormap color, black or dark grey), so blends and the Wireframe's hidden-line fill follow it automatically.
- With `default` nothing changes, pixel for pixel. Contour ignores the setting.

## Technical Context

**Language/Version**: Python 3.11+ (backend), TypeScript and Vue 3 (frontend)

**Primary Dependencies**: FastAPI, NumPy, Pillow, matplotlib (Polychord, Spirograph); Vue, Vitest. No new dependency (the page uses the browser's color input).

**Storage**: files (PNG frames per job), unchanged

**Testing**: pytest (`backend/tests`), Vitest (`frontend`), `verify_frames.py` frame baseline

**Target Platform**: local web app (Windows dev machine)

**Project Type**: web application (backend + frontend)

**Performance Goals**: no measurable change. The background is worked out once per job, as now.

**Constraints**: the default pictures must be byte-identical (SC-003), and the value is checked before the file is read (FR-008).

**Scale/Scope**: 9 writer modules, 1 new small module, router, frame_rendering, 4 frontend files, help, README

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- [x] **I. Every function is typed**:
  - The new functions are typed: `check_background(value: object) -> str` and `background_color(value: str) -> BackgroundColor`.
  - Each writer gains `background: BackgroundColor = None`, and `BackgroundColor` is a named alias in `array_types.py`.
  - `test_type_hints.py` will pass.
- [x] **II. Every array is documented with its meaning and shape**:
  - No new kind of array. `BackgroundColor` is a tuple, not an array, and gets a comment next to its alias.
  - The `background` local of each writer is still an `Rgb` `(3,)`. Its docstring line changes from "the middle color of the colormap" or "black" to "the picked color, or the type's own".
  - `test_documentation.py` will pass.
- [x] **III. Every processing module states its order of operations**:
  - `background.py` says `No data processing:` and is added to the exempt list in `test_documentation.py`.
  - The `Order of operations` of the nine modules mentions where the background comes from.
  - The pipeline overview in `image_types.py` gains one line under DRAW: "the background is the requested color, or the type's own".
  - `frame_rendering`'s step 4 lists the background among the checked settings.
- [x] **Quality gates**: the full backend suite is compared with the 32-id failure baseline. `verify_frames.py` is run against the baseline made before the change, with the default background.

No violations.

## Project Structure

### Documentation (this feature)

```text
specs/050-background-color-picker/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/background.md
├── checklists/requirements.md
└── tasks.md            # made by /speckit-tasks
```

### Source Code (repository root)

```text
backend/app/
├── routers/jobs.py                    # _parse_background, Form field, pass + echo
└── services/
    ├── background.py                  # NEW: DEFAULT_BACKGROUND, BACKGROUND_MESSAGE, check_background, background_color
    ├── array_types.py                 # BackgroundColor alias
    ├── frame_rendering.py             # background parameter, passed to the nine writers
    ├── image_types.py                 # overview line
    ├── decay.py, chromatic_decay.py, polar_chords.py, rhythm_circles.py    # middle color -> picked
    ├── chromatic_wireframe.py, polychord.py, spirograph.py                 # black -> picked
    └── energy_graphs.py                                                    # dark grey -> picked
backend/tests/
├── test_background.py                 # NEW: check/convert + each writer with a color and with None
├── test_background_api.py             # NEW: 400s, echo for every type, Contour unchanged
└── test_documentation.py              # background.py in the exempt list
frontend/src/
├── api.ts, api.test.ts                # Settings.background, JobResult.background, form field
├── utilities/validation.ts            # DEFAULT_BACKGROUND, validateBackground, BACKGROUND_TYPES
├── utilities/help.ts, help.test.ts    # backgroundHelp
├── components/SettingsForm.vue, SettingsForm.test.ts   # the Background field
└── App.vue                            # result line
README.md                              # feature 050 paragraph
```

**Structure Decision**: the existing web-app layout. One new backend module, following `key_area.check_key_half_life`'s pattern for a checked setting.

## Complexity Tracking

None.
