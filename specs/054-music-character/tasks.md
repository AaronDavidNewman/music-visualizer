---
description: "Task list for Music Character (feature 054)"
---

# Tasks: Music Character image type

**Input**: Design documents from `specs/054-music-character/` (plan.md, spec.md, research.md, data-model.md, contracts/music-character.md and quickstart.md)

**Tests**: included. The constitution and the success criteria need them.

**Rules:**
- work on `main`, and don't commit;
- Python is `backend/.venv/Scripts/python.exe`;
- long commands go in scratchpad scripts;
- keep each file's line endings (`array_types.py` and `image_types.py` are CRLF).

## Phase 1: Setup

- [X] T001 Create `specs/054-music-character/tools/verify_frames_054.py`, a copy of the 053 wrapper with `BASELINE = tools/baseline-frames-054.json`, and run `--write` **before any edit of `backend/app`**. Also run the full backend suite once, and save the failing test ids to `specs/054-music-character/baseline-failures.txt`.

## Phase 2: Foundational

- [X] T002 Add the aliases `HeldEnergy`, `PowerSpectra`, `PercussiveMask`, `HopTimes`, `BurstEnergy`, `BeatFit`, `CharacterShares` and `CharacterLevels` to `backend/app/services/array_types.py` (CRLF), under a heading "Music Character (feature 054)". Each gets Shape / Meaning / Made by, worded as in data-model.md.
- [X] T003 Create `backend/app/services/music_character.py` (LF) with:
  - an `Order of operations` docstring;
  - the constants of data-model.md;
  - `check_response_time` and the messages;
  - the frozen dataclass `MusicCharacterData`, with an `Attributes:` block.
- [X] T004 In `backend/app/services/image_types.py` (CRLF):
  - add `music-character` last in `IMAGE_TYPES`;
  - add its pipeline-overview block (READ, ANALYZE, FLOOR, then MEASURE: the held notes, the percussive split, STARTS and the beat fit, then the levels, DRAW the bars, SAVE).
- [X] T005 Update the tests that pin the list or count of image types (`len(IMAGE_TYPES) == 12` becomes 13; the messages end "membrane, music-character."; the Membrane-last test). Find them with a grep for `membrane` and `== 12` in `backend/tests`.

## Phase 3: User Stories 1–3 — the three measures (P1)

**Goal:** the measures of research Decisions 1–5, on the 60 ms windows, then at the frames.

**Independent test:** `tools/measure_054.py` passes SC-001 to SC-007.

- [X] T006 [US1] In `music_character.py`, add `held_energy(windows) -> HeldEnergy` (research Decision 1):
  - peaks: stronger than both neighbours, and at least `PEAK_SHARE` of the window's strongest note;
  - whole runs of at least `HELD_WINDOWS` windows, starting with a `START_RISE` rise;
  - the energy is the sum of squared strengths.
- [X] T007 [US3] In `music_character.py`, add `power_spectra(left, right, sample_rate) -> (PowerSpectra float32, HopTimes)`, `percussive_mask(spectra) -> PercussiveMask` and `burst_energy(spectra, mask, times, windows) -> BurstEnergy` (Decision 3):
  - the hops go into the window of their middle, and those past the end into the last window;
  - no NaN where both medians are 0.
- [X] T008 [US2] In `music_character.py`, add `beat_fit(starts, windows, response) -> BeatFit` (Decision 2):
  - `leading_tempos(starts, TEMPO_RESOLUTION, DEFAULT_VOTE_LIMIT)` and `average_tempos`;
  - the grid step `60 / average / meter`;
  - linear weights over the span;
  - the bias correction;
  - fewer than `MIN_STARTS` starts gives 0.
- [X] T009 [US1] [US2] [US3] In `music_character.py`, add:
  - `character_shares(held, bursts, fit, response) -> CharacterShares`, the linearly falling weights over `round(response / 0.06)` windows, with a zero denominator giving 0;
  - `character_levels(shares) -> CharacterLevels`, the three fixed scales, clipped to 0–1;
  - `frame_levels(levels, frame_rate, frames) -> CharacterLevels` (Decision 5);
  - `music_character_data(...)`, which uses `note_onsets.onset_starts` for the starts.
- [X] T010 [P] [US1] [US2] [US3] Write `backend/tests/test_music_character.py`, testing:
  - **the setting:** the range and the messages;
  - **held_energy:** a steady tone held 0.5 s counts; one held 0.2 s doesn't; a gliding tone doesn't; a tone with no rise doesn't;
  - **burst_energy:** steady white noise gives about 0; clicks every 0.5 s on silence give a large share; a sine gives about 0;
  - **beat_fit:** starts every 0.5 s give about 1; random starts give below 0.3; three starts give 0;
  - **the shares and levels:** silence gives 0 with no NaN; the scales hold at their ends; the levels lie within 0–1;
  - **frame_levels:** the interpolation and the ends;
  - **determinism:** the same input gives the same levels;
  - **a longer response:** gives smoother levels (smaller frame-to-frame changes).
- [X] T011 [US1] [US2] [US3] Create `specs/054-music-character/tools/measure_054.py`. It runs `music_character_data` on the reference recordings, as the spec's SC-001 to SC-007 describe (cymbal and snare 3 times end to end, white noise 5 times), prints PASS/FAIL with the shares, and saves the output to `tools/measure-output.txt`. It must reproduce research.md within about ±2 points; if it doesn't, find out why before going on.

## Phase 4: User Story 4 — the picture and the page (P2)

**Goal:** the bars, the setting on the page, and the job wiring.

**Independent test:** the API test makes frames; the page shows the group for Music Character only.

- [X] T012 [US4] In `music_character.py`, add `draw_bars(...)` and `write_music_character_frames(...)` (Decision 6):
  - the layout and the labels are made once;
  - the background comes from `background_or(background, OWN_BACKGROUND)`;
  - the ink comes from the background's luminance;
  - the frames are saved as the other types save theirs.
- [X] T013 [US4] In `backend/app/services/frame_rendering.py`, add `music_character: MusicCharacterData | None = None`, the `music-character` branch (a `ValueError` when it is missing or the frame count differs) and the docstring.
- [X] T014 [US4] In `backend/app/routers/jobs.py`:
  - `_parse_music_character_response`, run for every type before the file is read;
  - the Form field `music_character_response`;
  - `music_character=music_character_data(result.frames, left, right, file_rate, fps, frames, response)` only for this type;
  - the echo key after `membrane_spread`;
  - the docstring.
- [X] T015 [P] [US4] Write `backend/tests/test_music_character_api.py`:
  - the type is listed last;
  - the default is echoed, and an accepted value is echoed;
  - a bad value is refused before the file is read;
  - the setting sent with another type has no effect;
  - a job makes frames of the right size, with the bars in the colormap's colors.

  Also add a `draw_bars` test to `test_music_character.py`: a level of 0 fills with row 0 and a level of 1 with row 255, the background is used, and the ink contrasts with it.
- [X] T016 [P] [US4] Add the echo key after `"membrane_spread"` in the echo-key lists of the `test_*_api.py` files that pin them (find them with a grep for `membrane_spread`).
- [X] T017 [P] [US4] In `frontend/src/utilities/validation.ts` (+test), add:
  - the type;
  - `isMusicCharacterType`;
  - the range constants;
  - the validator `validateMusicCharacterResponse`;
  - the formatter `formatMusicCharacterResponse` ("4 s").

  The background applies automatically.
- [X] T018 [P] [US4] In `frontend/src/utilities/groups.ts` (+test), add the `music-character` group and its `TYPE_GROUPS` entry.
- [X] T019 [P] [US4] In `frontend/src/utilities/help.ts` (+test), add the type help and the setting help from the contract.
- [X] T020 [US4] In `frontend/src/api.ts` (+test), add the setting field and the result field.
- [X] T021 [US4] In `frontend/src/components/SettingsForm.vue` (+test), add the slider, the group and the error.
- [X] T022 [US4] In `frontend/src/App.vue` (+test), add the result line "Response time: N s" for Music Character.

## Phase 5: Polish

- [X] T023 Add `music_character.py` to `PROCESSING_MODULES` in `backend/tests/test_documentation.py`. `test_documentation.py` and `test_type_hints.py` must pass.
- [X] T024 Time 30 s of `sonata.wav` at 30 fps for music-character and contour (3 runs each). Record the results in research Decision 8 and in the spec's status.
- [X] T025 Run `verify_frames_054.py`: the twelve types must be identical, and music-character new. Save the output to `verify_frames-output.txt`.
- [X] T026 Run the full backend suite and compare with `baseline-failures.txt`. Save the tail to `full-run.txt`.
- [X] T027 Run `npx vitest run` and `npx vue-tsc --noEmit`. All must pass.
- [X] T028 Make a review video in the scratchpad: Music Character on `turnyourlove.wav` 0–30 s and on the first 40 s of `fotr-intro1-echo.wav` (Viridis) (SC-010).
- [X] T029 Add the README bullet, set the spec Status to Implemented with the measured results, and update the memory note.

## Dependencies

- T001 comes before any edit of `backend/app`.
- T002 → T003 → T004 → T005.
- In Phase 3: T006, T007 and T008 can run in any order (they are separate functions in one file, so they are done one after another), then T009, then T011. T010 is written alongside.
- In Phase 4: T012 → T013 → T014, then T015 and T016. T017–T019 run in parallel, then T020 → T021 → T022.
- Phase 5 comes last; T024 and T028 come after T014.

## Parallel opportunities

- T010 ‖ T011, once T009 is done.
- T015 ‖ T016 ‖ T017 ‖ T018 ‖ T019.

## Implementation strategy

- **The MVP:** Phases 1–3. The measures pass the success criteria in `measure_054.py` before any drawing.
- **Then:** Phase 4 makes it usable, and Phase 5 verifies it.
