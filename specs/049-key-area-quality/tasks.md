---
description: "Task list for feature 049: Key Area and Quality in Energy graphs"
---

# Tasks: Key Area and Quality in Energy graphs

**Input**: Design documents from `/specs/049-key-area-quality/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/key-area.md, quickstart.md

**Tests**: Requested by the project's habit and its quality gates. Tests come before the code in each story.

**Format**: `[ID] [P?] [Story] Description`

## Phase 1: Setup

- [X] T001 Confirm the baselines:
  - `specs/049-key-area-quality/baseline-failures-before.txt` (32 ids, from the sixth round of feature 047).
  - The frame hashes `specs/049-key-area-quality/tools/baseline-frames.json`, written with `tools/verify_frames.py --write` before any edit.

## Phase 2: Foundational (blocking)

- [X] T002 Add the aliases `PitchAmounts`, `KeyPoints`, `KeyVotes`, `LeadingKeys`, `QualityVotes`, `KeyLevels` and `QualityLevels` to `backend/app/services/array_types.py`. The file is CRLF, so edit it with a script. Each alias gets `Shape:`, `Meaning:` and `Made by:` exactly as in data-model.md.
- [X] T003 Create `backend/app/services/key_area.py`:
  - the module docstring with its `Order of operations:`;
  - the constants of data-model.md: `KEYS`, `KEY_POINTS = (4, 0, 1, 2, 2, 3, 0, 3, 2, 2, 1, 1)`, `MAJOR_DEGREES = (4, 9, 11)`, `MINOR_DEGREES = (3, 8, 10)`, `QUALITY_SHARE = 0.15`, and the key half-life constants 1, 60, 1 and 16 with the message "The key half-life must be a whole number of seconds from 1 to 60.";
  - `check_key_half_life`, `pitch_amounts` (column `c` is pitch `(c + 9) % 12`) and `key_points`.

  Add `services/key_area.py` to `PROCESSING_MODULES` in `backend/tests/test_documentation.py`.

**Checkpoint**: the aliases and the constants exist, and the type and documentation tests pass.

## Phase 3: User Story 1 - The suspected key area (P1) 🎯 MVP

**Goal**: 12 key bars, coloured by decaying votes from the starts.

**Independent test**: a note repeated alone puts its own pitch first, then the keys of which it is the 4th or 5th, then the 3rds and 6ths, then the 2nd and 7ths. The minor 2nd and the tritone get nothing. In a cadence with a V7, the tonic leads.

- [X] T004 [P] [US1] Write `backend/tests/test_key_area.py`, part 1:
  - `check_key_half_life`: 1, 16 and 60 accepted; 0, 61, 2.5, True, "16", NaN and None refused with the message.
  - `pitch_amounts`: octaves are summed (columns 3, 15, 27 are C), the shape is `(starts, 12)`, and bad input is refused.
  - `key_points`: one unit of C gives exactly `[4, 1, 1, 2, 2, 3, 0, 3, 2, 2, 1, 0]` to the keys C … B (corrected in implementation: the vector first written here predated the final points); the result is linear in the amounts.
  - `vote_keys`: fading between starts follows `2 ** (-dt / half_life)`; a tie keeps the leader, otherwise the lowest pitch from C wins; the leader is -1 before any vote; the starts are not changed.
  - `frame_votes` and `frame_leaders`: frames before the first start get 0 votes and leader -1; each frame takes the last start at or before it, faded; the values at the same moments are equal at 10 and at 30 fps.
  - `key_levels`: the leading key is 1, the others are their share, and all are 0 without votes.
  - Pitch-class synthetic: I–IV–V7–I in all 12 keys, and i–iv–V7–i, has the tonic leading after the first pass.
- [X] T005 [US1] Implement `vote_keys` (the per-start loop of research Decision 3, for the key part), `frame_votes`, `frame_leaders` and `key_levels` in `backend/app/services/key_area.py`, typed and documented.

**Checkpoint**: the key votes and levels exist as data.

## Phase 4: User Story 2 - Major or minor of the leading key (P1)

**Goal**: 2 quality bars (major, minor) from the leader's 3rd, 6th and 7th, fading, reset when the leader changes.

**Independent test**: a major cadence makes major lead; a minor cadence makes minor lead; a single note leaves both at 0; a change of leader sets both to 0 at that start.

- [X] T006 [P] [US2] Write `backend/tests/test_key_area.py`, part 2:
  - `vote_keys` quality: notes at 4, 9 and 11 above the leader add to major, and at 3, 8 and 10 to minor; the others add nothing.
  - Both totals fade at the key half-life.
  - When the leader changes, both are reset before the start's own quality points are added for the new leader.
  - A tie that keeps the leader does not reset them.
  - `frame_quality` samples like `frame_votes`.
  - `quality_levels` is `min(total / (0.15 × leader's votes), 1)`, 0 without a leader, the same scale for both bars, and neither depends on the other.
  - `key_area_data` returns a `KeyAreaData` with the five fields, all with `frames` rows.
- [X] T007 [US2] Implement the quality part of `vote_keys`, `frame_quality`, `quality_levels`, `KeyAreaData` (with an `Attributes:` block and `frame_count`) and `key_area_data` in `backend/app/services/key_area.py`.
- [X] T008 [US2] `backend/app/services/recent_notes.py`:
  - `recent_note_data(..., key_half_life=DEFAULT_KEY_HALF_LIFE)` checks the key half-life first, then calls `key_area_data(times, amounts, moments, key_half_life)`.
  - `RecentNoteData` gains `key: KeyAreaData`.
  - The docstring and the `Order of operations:` get step 8.

  Tests in `backend/tests/test_recent_notes.py`: `values`, `reference` and `levels` are identical for key half-lives of 1, 16 and 60; `data.key` has the frames' rows; a bad key half-life is refused. Update `backend/tests/test_held_notes_pictures.py` if it builds `RecentNoteData` directly.

**Checkpoint**: the whole key area and quality exist as data, and the keyboard's numbers are unchanged.

## Phase 5: The picture (US1 + US2)

- [X] T009 [US1] [US2] Tests in `backend/tests/test_energy_graphs_rendering.py`, updated for the new layout:
  - the keyboard's 84 boxes are still in fixed places with all tops visible;
  - 12 key boxes and 2 quality boxes sit in a strip below the keyboard; the black-key pitches are shorter; no box overlaps another;
  - the tops take the colormap colour of `key_levels` and `quality_levels`;
  - with no votes, the 14 boxes have the first colour;
  - the labels (pitch names, "major", "minor", "Key", "Quality") are drawn in the ink colour;
  - another picture size scales and centres everything.
- [X] T010 [US1] [US2] Implement the new layout of research Decision 6 in `backend/app/services/energy_graphs.py`:
  - constants for the keyboard and the strip;
  - `_Layout` with key and quality boxes;
  - `_background` with the headings and labels;
  - `_frame` drawing the strip;
  - `_check_data` checking the key and quality levels;
  - the module docstring and `Order of operations:`.

## Phase 6: User Story 3 - The Key half-life setting (P2)

**Goal**: the setting at every layer, refused cleanly.

**Independent test**: a faster key half-life switches the leader sooner after a change of key; 0 and 61 are refused before the file is read.

- [X] T011 [P] [US3] Tests in `backend/tests/test_energy_graphs_api.py`:
  - `key_half_life` 1, 16 and 60 render;
  - 0, 61, 2.5, "abc" and "" give a 400 with the message, for every type, before the file is read;
  - the answer echoes `key_half_life` (16 by default) for every type;
  - a faster key half-life changes the picture of a file with a key change.

  Add `"key_half_life"` to the response-key lists of `test_colormap_api.py`, `test_contour_api.py`, `test_interpolation_api.py`, `test_note_count_api.py` and `test_resolution_api.py`.
- [X] T012 [US3] `backend/app/routers/jobs.py`:
  - the form field `key_half_life`;
  - `_parse_key_half_life`, run for every type before the file is read;
  - pass it to `recent_note_data`;
  - `"key_half_life"` in the answer.
- [X] T013 [P] [US3] Frontend:
  - `frontend/src/api.ts`: `key_half_life` and `keyHalfLife`.
  - `frontend/src/utilities/validation.ts`: `KEY_HALF_LIFE_RANGE` {1, 60, 1}, `DEFAULT_KEY_HALF_LIFE` 16, `validateKeyHalfLife`, `formatKeyHalfLife` ("16 s").
  - `frontend/src/utilities/groups.ts`: the energy-graphs controls become `["half-life", "key-half-life"]`.
  - `frontend/src/components/SettingsForm.vue`: the ref, the error, the slider and the submit.
  - `frontend/src/App.vue`: the result line "Key half-life".
  - `frontend/src/utilities/help.ts`: the Energy graphs text describes the key and quality bars; add `keyHalfLifeHelp`.
  - Update their tests (`api.test`, `validation.test`, `groups.test`, `SettingsForm.test`, `help.test`).

## Phase 7: Polish & Cross-Cutting

- [X] T014 Write `specs/049-key-area-quality/tools/verify_keys.py`, run it and save the output to `verify_keys-output.txt`:
  - SC-001: synthetic V7 cadences with a melody in 24 keys, through the real analysis;
  - single note, and tonic with fifth;
  - SC-002: a change of key at 20 s;
  - SC-004 and SC-003: the nine sample files against the Krumhansl–Kessler estimate, labelled as an estimate.

  Record the results in the spec's Status and research.
- [X] T015 Documentation:
  - the Energy graphs block of `backend/app/services/image_types.py` (CRLF);
  - the Energy graphs paragraph of `README.md` (CRLF);
  - the docstrings of `jobs.py` if they list the fields.
- [X] T016 Gates:
  - the whole backend suite (the failing ids equal the baseline), saved as `full-run.txt` and `baseline-failures-after.txt`;
  - `tools/verify_frames.py`: only `energy-graphs` differs;
  - frontend `npx vitest run` and `npx vue-tsc --noEmit`;
  - mark this file's tasks [X].

## Dependencies & Execution Order

- T001 → T002 → T003 → (T004 ∥ T006 tests) → T005 → T007 → T008 → T009 → T010 → T011 → T012; T013 ∥ T011/T012; T014–T016 last.
- US1 and US2 share `key_area.py` (one loop), so they run in sequence. US3 needs the data and the drawing.

## Parallel Example

```text
T004 and T006 (tests in one new file, written together) ∥ T013 (frontend, separate files)
```

## Implementation Strategy

- **MVP**: Phases 1 to 3. The key votes exist as data.
- **Then**: quality (Phase 4), the picture (Phase 5), and the setting end to end (Phase 6).
- **Then**: measurements, documentation and gates.
