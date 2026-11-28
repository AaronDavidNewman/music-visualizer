---
description: "Task list for feature 048: Recent Notes Histogram (Energy graphs revisited)"
---

# Tasks: Recent Notes Histogram (Energy graphs revisited)

**Input**: Design documents from `/specs/048-recent-notes-histogram/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/recent-notes.md, quickstart.md

**Tests**: Requested by the project's habit and its quality gates. Tests come before the code in each story.

**Format**: `[ID] [P?] [Story] Description`

## Phase 1: Setup

- [X] T001 Confirm the baseline. Run `backend/.venv/Scripts/python.exe -m pytest -p no:cacheprovider -q backend/tests` and check that the failing ids equal `specs/048-recent-notes-histogram/baseline-failures-before.txt` (32 ids). Save a frame baseline of the other types with `specs/041-code-readability-docs/tools/verify_frames.py` if that tool needs one made before the change.

## Phase 2: Foundational (blocking)

- [X] T002 Add the aliases `NoteRises`, `StartWindows`, `StartOwners`, `StartAmounts`, `RecentValues`, `WindowEnergy`, `SectionIndex`, `PeakReference` and `ColorLevels` to `backend/app/services/array_types.py` (CRLF), each with `Shape:`, `Meaning:` and `Made by:` as in data-model.md.
- [X] T003 Write the tests in `backend/tests/test_note_onsets.py`:
  - `note_rises` is `(windows, 84)`, sums to `onset_rises`, and masks trill notes.
  - `start_moments(...)[0]` equals `onset_starts(...)` on the existing synthetic cases.
  - `windows` are the picks, `owners` is non-decreasing and covers every start, and a merged pick shares its owner.
  - Bad spans are refused as before.
- [X] T004 Implement `note_rises`, the private `_refine` (which returns the times and the owner of each pick), `refine_starts` (unchanged result) and `start_moments` in `backend/app/services/note_onsets.py`. `onset_rises` and `onset_starts` delegate to them. Update the module docstring and its `Order of operations:`.
- [X] T005 Check that Rhythm Circles is unchanged:
  - Run `backend/tests/test_note_onsets.py`, `test_rhythm_circles*.py` and `test_tempo_votes*.py`.
  - Run `specs/047-rhythm-note-voting/tools/verify_votes.py` and compare its output with `specs/047-rhythm-note-voting/verify_votes-output-5.txt`. It must be identical.

**Checkpoint**: the starts and their notes are available, and Rhythm Circles is unchanged byte for byte.

## Phase 3: User Story 1 - Keyboard of recent notes (P1) 🎯 MVP

**Goal**: 84 fixed piano-key bars in two rows, coloured by recent start values relative to the reference.

**Independent test**: render a synthetic file with separated notes. The geometry is the same in every frame, a note's bar is near the last colour right after its start and fades afterwards, and a note that never started has the first colour.

- [X] T006 [P] [US1] Write `backend/tests/test_recent_notes.py`, part 1:
  - `start_amounts`: the 50% share rule, rises of 0 ignored, the `quasi_db` values with the peak of the whole file, merged picks summed, shape validation.
  - `note_values`: one start gives `a` at `s`, `a/2` at `s + h`, `a/4` at `s + 2h` and 0 before `s`; starts add linearly; columns are independent; the result does not depend on the frame rate for the same moments; bad inputs are refused.
  - `color_levels`: values in 0..1, 0 where the value is 0, clipped at 1.
  - `check_half_life`: 0.25, 2.5 and 10 pass; 0.2, 10.25, 0.3, NaN, booleans and strings are refused with the message.
- [X] T007 [P] [US1] Write `backend/tests/test_recent_notes.py`, part 2:
  - `window_energy`: the sum of the 84 columns.
  - `section_bounds`: constant energy gives no boundary; one step by a factor of 4 with 8 s either side gives one boundary within 0.5 s of the step; steps closer than `MIN_SECTION` give one boundary; no boundary lies within `MIN_SECTION` of either end.
  - `frame_sections`: the section index of each frame moment.
  - `peak_reference`: the loudest section gets the file peak (the 90th percentile of the frame maxima); a soft section gets the geometric mean of its peak and the file peak; the change between consecutive frames is within the 1 s ramp; the reference is above 0 when every value is 0.
  - `recent_note_data` on a synthetic stereo file (loud section, then a soft section at a quarter of the amplitude): SC-006 holds, meaning the soft section's strongest level is at least 0.5 and below the loud section's strongest level.
- [X] T008 [US1] Implement `backend/app/services/recent_notes.py` with the constants of data-model.md:
  - `check_half_life`, `start_amounts`, `note_values` (vectorised or a loop over starts), `window_energy`, `section_bounds`, `frame_sections`, `peak_reference`, `color_levels`, `recent_note_data` and the frozen `RecentNoteData`;
  - a module docstring with its `Order of operations:`, types, and `Arrays:`/`Returns:` lines.
  - Import `quasi_db` from `energy_graphs` and `start_moments`/`note_rises` from `note_onsets`.
- [X] T009 [US1] Add `services/recent_notes.py` to `PROCESSING_MODULES` in `backend/tests/test_documentation.py`.
- [X] T010 [P] [US1] Rewrite `backend/tests/test_energy_graphs.py` and `backend/tests/test_energy_graphs_rendering.py`:
  - Keep the `quasi_db` tests.
  - Layout: 84 boxes; the front row holds A1–D5 and the back row D#5–G#8, both low to high from left to right; equal widths; black keys (C#, D#, F#, G#, A#) at 75% of the white-key height; every top face has pixels that no other bar covers.
  - Pictures: background `(32, 32, 32)`; the top face colour is `lookup_table(colormap)[round(level × 255)]`; the front and side are shaded 0.8 and 0.6; two frames with different levels differ only inside the bar polygons; a size other than 600 × 400 scales and centres the layout; frame files are named and counted as before; inputs are checked before anything is written.
- [X] T011 [US1] Rewrite `backend/app/services/energy_graphs.py`:
  - Keep `quasi_db` and `_check_note_values`.
  - Remove `rank_scores`, `softmax_shares`, `above_smallest`, `frame_energy`, `EnergyGraphData`, the legend and the old layout.
  - Add the 3D `_Layout` (oblique boxes, two rows), `_background` (dark grey, the title "Recent notes", octave labels at every A under each row), `_frame` (back row first, then the front; for each bar its side, front and top polygons) and `write_energy_frames(data: RecentNoteData, colormap, directory, width, height)`.
  - Rewrite the module docstring and its `Order of operations:`.
- [X] T012 [US1] Remove the aliases `RankScores`, `EnergyTotals` and `BarShares` from `backend/app/services/array_types.py`, after checking with grep that nothing else uses them. Update `QuasiDecibels`' `Made by:` if needed.
- [X] T013 [US1] Wire the job:
  - In `backend/app/services/frame_rendering.py`, `write_frames(energy: RecentNoteData | None)` checks the frame count and calls the new `write_energy_frames`. Update its docstrings.
  - In `backend/app/routers/jobs.py`, for `energy-graphs`, make `recent_note_data(result.frames, left, right, rate, fps, frames, half_life_value)` in place of `frame_energy`. Update the module's `Order of operations:` text.
- [X] T014 [US1] Rewrite the Energy graphs block of the pipeline overview, and the summary line at the top, in `backend/app/services/image_types.py`:
  - MEASURE: the starts (`note_onsets.start_moments`) and `recent_notes.recent_note_data`.
  - DRAW: `energy_graphs.write_energy_frames`, the 3D bars.
- [X] T015 [US1] Run `test_recent_notes.py`, `test_energy_graphs*.py`, `test_note_onsets.py`, `test_type_hints.py` and `test_documentation.py`, and fix any failure.

**Checkpoint**: the picture renders with the default half-life.

## Phase 4: User Story 2 - Repeated notes stand out (P1)

**Goal**: close starts accumulate, and each note fades on its own.

**Independent test**: one note started four times in 2 s and another note of the same loudness started once. After the last start the repeated note's level is higher, and a note that never started stays at 0.

- [X] T016 [P] [US2] Add these tests to `backend/tests/test_recent_notes.py`:
  - On `note_values` + `color_levels`: a note started four times in 2 s has a higher value and level than a note started once with the same amount.
  - The column of a note that never starts stays exactly 0 while its neighbours decay.
  - After the last start, every value decays toward 0, and after 10 half-lives it is below 0.1% of its peak.
  - Starts within one frame all count.
- [X] T017 [US2] Fix `backend/app/services/recent_notes.py` if T016 shows a gap. No new code is expected, since accumulation is part of `note_values`.

## Phase 5: User Story 3 - Adjustable decay half-life (P2)

**Goal**: a Decay half-life setting from 0.25 to 10 s (default 2.5), refused outside its range, and shown on the page for Energy graphs.

**Independent test**: a faster half-life lights fewer bars, and an out-of-range value gives a 400 error before the file is read.

- [X] T018 [P] [US3] Rewrite `backend/tests/test_energy_graphs_api.py`:
  - An Energy graphs job renders and echoes `half_life` 2.5 when it is not sent.
  - `half_life` values 0.25, 2.5 and 10 are accepted and echoed.
  - 0, 0.3, 10.25, `abc` and an empty string give 400 with the message, before the file is read (the same check as the other settings' tests).
  - Other image types echo `half_life` too, and their frames are unchanged.
  - Two half-lives give different frames for the same file.
- [X] T019 [US3] In `backend/app/routers/jobs.py`:
  - Add the form field `half_life`.
  - Add `_parse_half_life(text, sent) -> float`, using `recent_notes.check_half_life` and `HALF_LIFE_MESSAGE`.
  - Parse it with the other settings, before the file is read, for every type.
  - Pass it to `recent_note_data` and echo `"half_life"` in the response.
  - Update the docstrings.
- [X] T020 [US3] Update the tests that compare whole response dictionaries or field lists (for example `test_rhythm_circles_api.py`, `test_removed_settings_api.py`, `test_colormap_api.py`) to expect `half_life`, only where they fail because of the new key.
- [X] T021 [P] [US3] Write the frontend tests:
  - `frontend/src/utilities/validation.test.ts`: `DEFAULT_HALF_LIFE` 2.5, `HALF_LIFE_RANGE` and the messages of `validateHalfLife`.
  - `groups.test.ts`: the `energy-graphs` group holds `half-life` and is shown only for Energy graphs.
  - `SettingsForm.test.ts`: the slider with 0.25..10, step 0.25, the output "2.5 s", and `halfLife` in the submitted settings.
  - `api.test.ts`: `half_life` is sent.
  - `help.test.ts`: the new Energy graphs help pieces.
- [X] T022 [US3] Implement the frontend:
  - `frontend/src/utilities/validation.ts`: `DEFAULT_HALF_LIFE`, `HALF_LIFE_RANGE`, `validateHalfLife`, and the `isEnergyType` comment.
  - `groups.ts`: the `{ id: "energy-graphs", title: "Energy graphs", controls: ["half-life"] }` group and its visibility.
  - `help.ts`: rewrite the Energy graphs text and add `halfLifeHelp`.
  - `api.ts`: `halfLife` becomes the form field `half_life`.
  - `components/SettingsForm.vue`: the slider, value, error and submit.
  - `App.vue`: the result line, if it lists settings.
- [X] T023 [US3] Run `npx vitest run` and `npx vue-tsc --noEmit` in `frontend`. All tests must pass.

## Phase 6: Polish and cross-cutting

- [X] T024 [P] Write `specs/048-recent-notes-histogram/tools/verify_contrast.py`. With the app's code, it prints for the nine sample files, at half-lives of 1.0 and 2.5:
  - the median strongest level;
  - top (levels ≥ 0.75);
  - lit (levels ≥ 0.1);
  - the number of sections.

  Save the output as `verify_contrast-output.txt`, and compare it with SC-003/SC-004 and research.md.
- [X] T025 [P] Rewrite the Energy graphs paragraph of `README.md` (CRLF).
- [X] T026 Run the full backend suite and save it to `specs/048-recent-notes-histogram/full-run.txt`. The failing ids must equal `baseline-failures-before.txt`; save them as `baseline-failures-after.txt`. Run `verify_frames.py`: every type except `energy-graphs` must be unchanged.
- [X] T027 Update spec.md **Status** to Implemented, with the measured results. Update the memory `recent-notes-histogram-decisions.md` with the defaults and the traps.

## Dependencies

- Phase 1 → Phase 2 (T002 before T003 and T004; T004 before T005) → US1 (T006/T007/T010 tests first, then T008, T011, T012, T013, T014, T015) → US2 (T016, T017) → US3 (T018–T023) → Polish.
- US2 needs only US1's `recent_notes.py`.
- US3's backend (T018–T020) needs T013's wiring. The frontend (T021–T023) is independent of the backend apart from the field name.

## Parallel opportunities

- T006, T007 and T010 (separate test files, or separate parts of one new file written together).
- T018 and T021 (backend and frontend tests).
- T024 and T025.

## Implementation strategy

- MVP = Phases 1–3: the new picture with the default half-life.
- Then US2's checks, then the setting (US3), then polish.
- Each checkpoint runs its tests before moving on.
