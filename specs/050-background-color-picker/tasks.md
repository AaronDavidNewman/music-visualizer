---
description: "Task list for feature 050, background color picker"
---

# Tasks: Background color picker

**Input**: Design documents from `specs/050-background-color-picker/` (plan.md, spec.md, research.md, data-model.md, contracts/background.md, quickstart.md)

**Tests**: included. The constitution's quality gates and the project's habit call for tests with every feature.

## Phase 1: Setup

- [X] T001 Record the frame baseline with the default settings before any code change: run `specs/041-code-readability-docs/tools/verify_frames.py` (or confirm `baseline-frames.json` matches the current code) and save the output to `specs/050-background-color-picker/verify_frames-before.txt`

## Phase 2: Foundational (blocks all stories)

- [X] T002 Add the alias `BackgroundColor = tuple[int, int, int] | None` with a comment (what `None` means, channels 0–255, made by `background.background_color`) in `backend/app/services/array_types.py`
- [X] T003 Create `backend/app/services/background.py` (`No data processing:` docstring) with `DEFAULT_BACKGROUND = "default"`, `BACKGROUND_MESSAGE = "The background must be default or a color written as # and six hex digits, such as #1a2b3c."`, `check_background(value: object) -> str` (returns "default" or lowercase "#rrggbb"; raises ValueError otherwise, including for an empty text, "#fff", color names and non-strings) and `background_color(value: str) -> BackgroundColor`
- [X] T004 Add `background.py` to the list of no-data-processing modules in `backend/tests/test_documentation.py`
- [X] T005 [P] Write `backend/tests/test_background.py`: tests for `check_background` (accepted, normalized and refused values) and `background_color`

## Phase 3: User Story 1 + 2: pick a color, default unchanged (P1)

**Goal**: a picked color replaces the background of the nine types, and the default changes nothing.

**Independent test**: Decay with `#ff0000` has red corners; every type with `None` matches the frame baseline.

- [X] T006 [P] [US1] `backend/app/services/decay.py`: add `background: BackgroundColor = None` to `write_decay_frames`, use it instead of `lookup_table(colormap)[MIDDLE_COLOR_ROW]` when it isn't None, and update the docstrings (the `_frame` `background` line, Order of operations)
- [X] T007 [P] [US1] `backend/app/services/chromatic_decay.py`: the same for `write_chromatic_frames`
- [X] T008 [P] [US1] `backend/app/services/polar_chords.py`: the same for `write_polar_frames`
- [X] T009 [P] [US1] `backend/app/services/rhythm_circles.py`: the same for `write_rhythm_frames`
- [X] T010 [P] [US1] `backend/app/services/chromatic_wireframe.py`: `write_wireframe_frames` uses the picked color instead of `BACKGROUND_COLOR` for both the canvas and the hidden-line fill
- [X] T011 [P] [US1] `backend/app/services/polychord.py`: `write_polychord_frames` passes the picked color, or `BACKGROUND_COLOR`, as the figure face color
- [X] T012 [P] [US1] `backend/app/services/spirograph.py`: the same for `write_spirograph_frames`
- [X] T013 [P] [US1] `backend/app/services/energy_graphs.py`: `write_energy_frames` passes the picked color, or `BACKGROUND`, to `_background()`. `INK` and `EDGE` stay unchanged.
- [X] T014 [US1] `backend/app/services/frame_rendering.py`: add `background: BackgroundColor = None` to `write_frames`, pass it to the nine writers (not to Contour), and update the docstring and Order of operations step 4
- [X] T015 [US1] `backend/app/routers/jobs.py`: add the `background: str | None = Form(None)` field and `_parse_background(text, sent)` (400 with `BACKGROUND_MESSAGE` before the file is read; not sent means "default"), pass `background_color(value)` to `write_frames`, and echo `"background"` in the answer
- [X] T016 [US1] `backend/app/services/image_types.py`: add a pipeline-overview line under DRAW about the requested background (nine types; Contour has none)
- [X] T017 [US1] Extend `backend/tests/test_background.py`: for each of the nine writers (small frames), a picked color fills the uncovered pixels, and with `None` the old background stays (middle color, black or dark grey). Also check that Energy graphs' labels stay `INK`.
- [X] T018 [US1] Write `backend/tests/test_background_api.py`: a bad value gives 400 before reading (no job folder left), the echo is "default" or lowercase for every type, a picked color reaches the frames of one middle-color type and one black type, and Contour with a color gives the same frames as without one
- [X] T019 [US1] Update any existing API tests that compare the full echo dictionary, so they include `"background"` (in `backend/tests/*_api.py`)

## Phase 4: User Story 1 + 2 + 3: the page control (P1/P2)

**Goal**: the picker on the settings page: a default checkbox, a color input and hex text, unavailable for Contour.

**Independent test**: SettingsForm tests: Contour disables it, the value is kept across type changes, and the request body carries it.

- [X] T020 [P] [US1] `frontend/src/utilities/validation.ts`: add `DEFAULT_BACKGROUND`, `BACKGROUND_TYPES` (every type but contour) and `validateBackground(text)` with the server's message
- [X] T021 [P] [US1] `frontend/src/api.ts`: add `Settings.background` and `JobResult.background`, and append the `background` field
- [X] T022 [P] [US1] `frontend/src/utilities/help.ts`: add `backgroundHelp` (the nine types and each one's own background; light labels in Energy graphs; Contour has none)
- [X] T023 [US1] `frontend/src/components/SettingsForm.vue`: a Background field in the Colormap group, with the checkbox "Default background" (checked at first), `<input type="color">` and a hex text field kept in step. An error blocks Create, and the field sends "default" or the color.
- [X] T024 [US3] `frontend/src/components/SettingsForm.vue`: when Contour is chosen, disable the Background field and show "Contour has no background: its colors fill the whole picture." Keep the picked color across image-type and colormap changes.
- [X] T025 [US1] `frontend/src/App.vue`: show the result line "Background: …" for every type but Contour
- [X] T026 [US1] Tests: `frontend/src/api.test.ts` (the field is sent), `frontend/src/utilities/help.test.ts` (backgroundHelp), `frontend/src/components/SettingsForm.test.ts` (the default checkbox, color and text sync, a bad hex blocks Create, Contour disables the field, the color is kept across a type change). Also add the default `background` to any existing settings objects in tests.

## Phase 5: Polish

- [X] T027 Update `README.md` with a feature 050 paragraph (the setting, the field, the defaults, Contour, the labels caveat)
- [X] T028 Run `verify_frames.py` with the default and save the output to `specs/050-background-color-picker/verify_frames-output.txt`. Every frame must be identical (SC-003).
- [X] T029 Run the full backend suite and save it to `specs/050-background-color-picker/full-run.txt`; compare the failures with the 32-id baseline. Run `npx vitest run` in `frontend/`.
- [X] T030 Render one frame each of Decay, Polychord and Energy graphs with a picked color, and look at them as PNGs
- [X] T031 Update `specs/050-background-color-picker/spec.md` Status and save a memory note about the decisions

## Dependencies

- T001 comes before any code change. T002–T004 come before T006–T016. T014 needs T006–T013, and T015 needs T003 and T014.
- Phase 4 depends only on the contract (it can run alongside Phase 3), but its by-hand check needs the backend.
- Phase 5 runs after everything else.

## Parallel examples

- T006–T013 touch different modules: all in parallel.
- T020, T021 and T022 in parallel; then T023, T024 and T025.

## Implementation strategy

- **MVP:** Phases 2–3 (the backend with a curl request).
- **Then:** Phase 4 (the page), then polish.
- US1 and US2 can't be separated: the default path is US2's test.
