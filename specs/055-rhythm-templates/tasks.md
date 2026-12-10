---
description: "Task list for tempo by rhythm templates (feature 055)"
---

# Tasks: Tempo by rhythm templates

**Input**: Design documents from `specs/055-rhythm-templates/` (plan.md, spec.md, research.md, data-model.md, contracts/rhythm-templates.md and quickstart.md)

**Tests**: included. The constitution and the success criteria need them.

**Rules:**
- work on `main`, and don't commit;
- Python is `backend/.venv/Scripts/python.exe`; run npx through PowerShell;
- long commands go in scratchpad scripts;
- keep each file's line endings: `array_types.py`, `image_types.py`, `frame_rendering.py`, `routers/jobs.py` and `README.md` are CRLF
  and are edited with Python scripts; new modules are LF.

## Phase 1: Setup

- [X] T001 Make the baselines, **before any edit of `backend/app`**:
  - create `specs/055-rhythm-templates/tools/verify_frames_055.py`, a copy of `specs/054-music-character/tools/verify_frames_054.py` with
    `BASELINE = tools/baseline-frames-055.json`, and run it with `--write`;
  - run the full backend suite and save the failing test ids to `specs/055-rhythm-templates/baseline-failures.txt`.
- [X] T002 Freeze the prototype's numbers in `specs/055-rhythm-templates/tools/freeze_prototype.py`:
  - make a seeded 12 s synthetic stereo file at 44.1 kHz: piano-like decaying tones in a 1 1 1 2 1 3 rhythm at 120 in 3, a bass note on
    every beat, and a soft noise floor;
  - run the analysis (`analyze_channels`, `floor_analysis`) and the prototype `docs/tools/templates4.py` on it;
  - save to `backend/tests/data/rhythm_templates_reference.npz`:
    - the voice start times;
    - the moments;
    - the path's tempo, meter, swing and bar;
    - the fit.

  The new modules must reproduce these.

## Phase 2: Foundational (the shared reader; blocks all stories)

- [X] T003 Add the aliases of data-model.md to `backend/app/services/array_types.py` (CRLF), under a heading "Rhythm templates
  (feature 055)", each with Shape / Meaning / Made by:
  - `StartAccents`, `StartRepeats`, `StartNotes`, `BandFlux` and `FluxTimes`;
  - `ReadingTempos`, `ReadingMeters`, `ReadingSwings`, `ReadingBars`, `ReadingFits`, `MomentFlags` and `DownbeatTimes`;
  - `TemplateScores`, `TemplatePhases` and `RepeatContrast`.

  Update the descriptions of `CircleAngles` (columns: tempo, its rate, bar, its rate, peak, its rate), `CircleSeries` (makers
  `tempo_series`, `bar_series`) and `BeatFit` (the median of the reading's fit).
- [X] T004 Create `backend/app/services/voice_starts.py` (LF), with an `Order of operations` and the constants of data-model.md:
  - `band_flux(left, right, sample_rate) -> (BandFlux, FluxTimes)`: chunked, never the whole spectrum in memory;
  - `flux_peaks(flux, times)`;
  - `added_starts(found, peaks, strengths, spans)`;
  - the frozen dataclasses `Voice` and `VoiceStarts`;
  - `voice_starts(windows, left, right, sample_rate) -> VoiceStarts`, a port of `templates2.voice_starts`, `templates3` (note) and
    `templates4.voice_starts`.

  Requirements:
  - it uses `note_onsets.note_rises`, `pick_onsets`, `band_notes` and `_refine`, and `trills.find_trills` (once);
  - `note_onsets` is not changed;
  - added starts never repeat;
  - an empty file or silence gives empty voices.
- [X] T005 [P] Write `backend/tests/test_voice_starts.py`:
  - a single bass tone, then a single top tone, each land in its own voice;
  - three tones 167 ms apart in the middle register give three starts: the flux adds the missed middle one;
  - a note repeated within 2.5 s is a repeat, and one after 3 s is not;
  - an added start is never a repeat;
  - silence gives empty voices;
  - the same input gives the same output;
  - the synthetic file of T002 gives the frozen voice start times, within 1 ms.
- [X] T006 Create `backend/app/services/rhythm_templates.py` (LF), with an `Order of operations`, the constants of data-model.md and
  `HYPOTHESES` (1272, tempo-major, then feel, then bar, as the prototype):
  - `template_scores(starts, rises, end)`: the step-2 grid scoring with the chance correction, the empty beats, the triplet figure, the
    downbeat bonus and the prior, plus the step-3 bar repetition (comb over 1-4 bars, gain 1.5). It returns the scores, the winning
    phase and offset of each score, and the active moments. The triangle weights are built **banded** (`scipy.sparse`), not dense
    (research Decision 2);
  - `best_path(scores)`: the Viterbi with the change costs;
  - `place_downbeats(moments, path, phases, active)`: research Decision 3, with the cluster, minimum gap and gap filling;
  - the frozen dataclass `RhythmReading`;
  - `rhythm_reading(windows, left, right, sample_rate)`;
  - `rhythmic_fit(reading, windows, response)`: the median of the fits over `2 × response` either side of each moment, edges padded
    with the end values, interpolated at `(k + 1) × 0.06`.
- [X] T007 [P] Write `backend/tests/test_rhythm_templates.py`:
  - clicks at 120 read 120 (or 60 or 180 is wrong; the beat must be 120);
  - straight eighths at 100 read meter 2, and swung eighths (2:1) at 100 read meter 2;
  - the 1 1 1 2 1 3 pattern at 120 reads meter 3;
  - randomly placed starts give fits well below steady clicks;
  - with no starts, every fit is 0, nothing is active and there are no downbeats;
  - downbeats are strictly increasing, at least half a bar apart, and fill a 6 s silence;
  - `rhythmic_fit` is the median over `2 × response` (a step in the fits shows at the right windows for response 1 and 4);
  - the synthetic file of T002 gives the frozen path and fits (tempo equal, fit within 1e-6);
  - `HYPOTHESES` has 1272 entries.
- [X] T008 Speed: time `rhythm_reading` on `backend/audio/WMTS.wav` with a scratchpad script; target 30 s or less. Before any
  optimisation beyond the banded weights, check that T007's frozen comparison still passes. Record the time in research.md (Decision 2).
- [X] T009 Add a `product` method to `docs/tools/score_rhythm.py`: `rhythm_reading` plus `rhythmic_fit(…, response=4)`, returning tempo,
  meter, rhythmic and bar per window. Run it on all reference files.

  **Gate:** each total is within 0.5 points of the prototype's (tempo 93.1, meter 99.2, bar 58.8, rhythmic 86.5) and meets SC-001 to
  SC-005. Save the output as `specs/055-rhythm-templates/tools/score-product.txt`. Do not continue to Phase 3 if the gate fails; find the
  difference from the prototype first.

**Checkpoint:** the reader reproduces the prototype; the stories can be wired.

## Phase 3: User Story 1 - Rhythm Circles turn at the tempo a listener hears (P1)

**Goal:** the tempo pair, the bar circle and its rate, from the reading; the Vote limit removed (FR-008 to FR-010).

**Independent test:** `measure_055.py` passes SC-009, and the tempo behind the circles scores as in T009.

- [X] T010 [US1] In `backend/app/services/rhythm_circles.py`:
  - add `tempo_series(reading)` and `bar_series(downbeats)` (research Decisions 3 and 4);
  - add the constants `TEMPO_DEFAULTS`, `BAR_DEFAULTS` and the downbeat constants;
  - remove `VOTE_DEFAULTS`, `START_RESOLUTION` and the `tempo_votes` import, and rename the defaults;
  - `rhythm_angles(peaks, frame_rate, frames, windows, left, right)` (no `vote_limit`) calls `rhythm_reading`, then `circle_angles` for
    the tempo pair, the bar pair and the peak pair;
  - rewrite the module docstring: the six circles, the reading, and the order of operations.
- [X] T011 [US1] In `backend/app/routers/jobs.py` (CRLF):
  - keep `vote_limit: str | None = Form(None)`, but do not parse, check or echo it (`_parse_vote_limit` and the `tempo_votes` import go);
  - call `rhythm_angles` without it;
  - update the docstrings and comments that describe the voting.
- [X] T012 [P] [US1] Update `backend/tests/test_rhythm_circles.py`:
  - drop the voting tests;
  - add `tempo_series`: the defaults before the first active moment, the rate of change;
  - add `bar_series` and the bar angles: a whole number of turns at every downbeat, the first event reaching a whole turn at the first
    downbeat, the defaults with no downbeats;
  - add `rhythm_angles`: the shape `(frames, 6)`, the same at two frame rates for the same moments, and no `vote_limit` argument.
- [X] T013 [P] [US1] Update `backend/tests/test_rhythm_circles_api.py` and every API test that sends or reads `vote_limit`
  (`test_colormap_api.py`, `test_contour_api.py`, `test_energy_graphs_api.py`, `test_interpolation_api.py`, `test_note_count_api.py`,
  `test_resolution_api.py`; find more with a grep for `vote_limit`):
  - `vote_limit` is no longer echoed;
  - sending any value (`0`, `abc`, `20`) gives 200;
  - a Rhythm Circles job still renders.
- [X] T014 [US1] Frontend: remove the Vote limit:
  - from `frontend/src/utilities/validation.ts` (`VOTE_LIMIT_RANGE`, `DEFAULT_VOTE_LIMIT`, `validateVoteLimit`, `formatVoteLimit`);
  - from `groups.ts` (the "Rhythm Circles" group and its mention in the comments);
  - from `help.ts` (`voteLimitHelp`; rewrite the Rhythm Circles help as the contract says);
  - from `api.ts` (the field, the setting, the form append) and `components/SettingsForm.vue` (the slider, the error, the setting);
  - from `App.vue` (the result line);
  - and from their tests (`*.test.ts`).
- [X] T015 [US1] Create `specs/055-rhythm-templates/tools/measure_055.py`. For each reference file it computes the angles at 30 fps and
  checks SC-009:
  - the bar angle is within 1/16 turn of a whole number at every downbeat;
  - no frame step is larger than the largest bar speed allows.

  It also times `rhythm_reading` and the full `rhythm_angles` on WMTS.wav, against today's `onset_starts` time recorded in research
  (SC-007). Save the output to `tools/measure-output.txt`.

**Checkpoint:** Rhythm Circles renders from the reading; the Vote limit is gone and old requests still work.

## Phase 4: User Story 2 - Music Character's Rhythmic bar tells steady music from free music (P1)

**Goal:** the Rhythmic level from the reading's fit over twice the Response time (FR-011); Tonal and Percussive unchanged (FR-012).

**Independent test:** the `product` scorer's rhythmic share, and identical Tonal and Percussive columns before and after.

- [X] T016 [US2] In `backend/app/services/music_character.py`:
  - remove `beat_fit`, `TEMPO_RESOLUTION`, `MIN_STARTS`, `GRID_COARSE`, `MAX_HALVINGS` and the `tempo_votes` and `onset_starts` imports;
  - `music_character_data` calls `rhythm_reading` and `rhythmic_fit(reading, count, span)`;
  - set `RHYTHMIC_SCALE = (0.40, 0.55)`;
  - update the module docstring (the Rhythmic bullet and the order of operations).
- [X] T017 [P] [US2] Update `backend/tests/test_music_character.py` and `test_music_character_api.py`:
  - drop the `beat_fit` tests;
  - add: the Rhythmic level is high on steady synthetic clicks and low on random starts;
  - add: a longer Response time widens the stretch;
  - add: the Tonal and Percussive columns of `music_character_data` equal what they were (frozen from the code before the change, on
    a synthetic file).
- [X] T018 [P] [US2] In `frontend/src/utilities/help.ts`, rewrite the Music Character Rhythmic help and the Response time help: the
  reading's fit, its median over twice the Response time either side.

**Checkpoint:** both pictures use the reading.

## Phase 5: User Story 3 - The reference set stays the definition (P2), and the voting retires

**Goal:** the scorer scores the product (FR-015); the voting is gone (FR-014).

**Independent test:** `score_rhythm.py --methods product` runs; a grep finds no `tempo_votes` in `backend` or `frontend`.

- [X] T019 [US3] Remove `backend/app/services/tempo_votes.py`, `backend/tests/test_tempo_votes.py` and
  `backend/tests/test_tempo_votes_files.py`. Also remove the aliases `FitMatrix`, `TempoPoints`, `TempoVotes`, `MeterVotes`,
  `RankedTempos`, `MeterTempos` and `AveragedTempos` from `array_types.py`, after a grep shows no other user.
- [X] T020 [US3] In `docs/tools/score_rhythm.py`:
  - remove the methods `current`, `average` and `music-character`;
  - make `product` the default;
  - update the docstring (the baseline file keeps the voting's last numbers).

## Phase 6: Polish and cross-cutting

- [X] T021 Update `backend/app/services/image_types.py` (CRLF): the overview blocks of `rhythm-circles` and `music-character`. Also
  update the `rhythm-circles` branch docstring of `backend/app/services/frame_rendering.py` (CRLF) and the README (CRLF) sections of
  both types and of the removed Vote limit.
- [X] T022 Update `backend/tests/test_documentation.py`: `voice_starts` and `rhythm_templates` into `PROCESSING_MODULES`, and
  `tempo_votes` out.
- [X] T023 Run the full validation of quickstart.md:
  - the unit and API tests;
  - `score_rhythm.py --methods product`;
  - `measure_055.py`;
  - `verify_frames_055.py`: only `rhythm-circles` and `music-character` differ;
  - the full backend suite against `baseline-failures.txt`;
  - Vitest and `vue-tsc`.

  Save the outputs in `specs/055-rhythm-templates/`.
- [X] T024 Render the SC-008 clips into the scratchpad:
  - Rhythm Circles for piano-120bpm.wav, Thunderer.wav (0-40 s) and invention.wav (0-40 s);
  - Music Character for fotr-intro1-echo.wav (0-160 s, at a low frame rate).
- [X] T025 Write the measured results into spec.md (Status) and research.md, and update the memory note `rhythm-templates-direction`.

## Dependencies

- **Phase 1:** first, T001 before any edit of `backend/app`.
- **Phase 2:**
  - T003 → T004 → T006 (T005 after T004; T007 after T006);
  - T008 and T009 after T006 and T007;
  - **T009 is a gate** for Phases 3 and 4.
- **Phases 3 and 4:** independent of each other once Phase 2 is done.
  - Within Phase 3: T010 → T011 → T012 and T013, with T014 in parallel.
  - Within Phase 4: T016 → T017.
- **Phase 5:** after Phases 3 and 4 (nothing may still import `tempo_votes`).
- **Phase 6:** last.

## Parallel opportunities

- **Phase 2:** T005 alongside T006, once T004 is done.
- **Phase 3:** T012, T013 and T014 (different files).
- **Phases 3 and 4:** T017 and T018 alongside the Phase 3 tests.

## Implementation strategy

- **MVP:** Phase 2 plus Phase 3 (Rhythm Circles), checked by the scorer gate T009.
- Then Phase 4, then the retirement and polish.
- Each phase leaves the backend suite at its baseline.
