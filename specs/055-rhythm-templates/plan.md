# Implementation Plan: Tempo by rhythm templates

**Branch**: `055-rhythm-templates` (work on `main`, not committed) | **Date**: 2026-12-08 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/055-rhythm-templates/spec.md`

## Summary

The tempo voting (`tempo_votes`) behind Rhythm Circles and Music Character's Rhythmic bar is replaced by the template reader
prototyped in `docs/tools/templates4.py`, ported faithfully (research Decision 1). It is built from two new backend modules:

- **`voice_starts.py`:** the starts of the bass, middle and top voices. These are today's rise starts per band plus the quick notes a
  spectral-flux check finds.
- **`rhythm_templates.py`:**
  - scores 1272 tempo × feel × bar hypotheses at moments every 0.5 s, with banded weights for speed (Decision 2);
  - takes the best path, places the downbeats and gives the fit.

**Rhythm Circles**:
- the outer pair is the path's tempo and its rate of change (Decision 4);
- the middle pair is a bar circle that is at the top at every downbeat, and its rate of change (the user's answer B, Decision 3);
- the peak pair is unchanged;
- the Vote limit goes (answer A; old requests still accepted, Decision 6).

**Music Character**: the Rhythmic bar is the median fit over twice the Response time either side, on the scale 0.40-0.55 (answer B,
Decision 5). Tonal and Percussive are unchanged.

`tempo_votes` and its tests are retired (Decision 7). The scorer gets a `product` method and is the acceptance test for SC-001 to SC-005.

## Technical Context

**Language/Version**: Python 3.10 (backend venv), TypeScript and Vue 3 (frontend)

**Primary Dependencies**:
- NumPy, with SciPy for the banded sparse products (`scipy.sparse`, already installed);
- existing modules:
  - `note_onsets` (`note_rises`, `pick_onsets`, `band_notes` and `_refine`; not changed);
  - `trills.find_trills`, `local_peaks` and `tempo_finder.START_TEMPO`.

**Storage**: PNG frames per job, unchanged

**Testing**:
- pytest and Vitest;
- `docs/tools/score_rhythm.py --methods product` on the reference recordings;
- `specs/055-rhythm-templates/tools/measure_055.py` (SC-007 and SC-009);
- `verify_frames_055.py` (SC-006).

**Target Platform**: local web app (Windows dev machine)

**Project Type**: web application (backend + frontend)

**Performance Goals**: the reading of a 6.5-minute file within 30 s (prototype: 55 s dense). SC-007 allows 60 s more than today.

**Constraints**:
- The numbers equal the prototype's to rounding.
- No dependence on the frame rate.
- Every other type, and the Energy graphs' starts, are unchanged.
- Old requests with `vote_limit` still succeed.

**Scale/Scope**:
- 2 new backend modules;
- changed: `rhythm_circles.py`, `music_character.py`, `array_types.py`, `image_types.py`, `frame_rendering.py` (docstring), `routers/jobs.py`;
- removed: `tempo_votes.py` and two test files;
- about 8 frontend files, help and README;
- `docs/tools/score_rhythm.py`.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- [x] **I. Every function is typed**:
  - every function of the two new modules and every changed function has full annotations;
  - `VoiceStarts`, `Voice` and `RhythmReading` are frozen dataclasses;
  - `test_type_hints.py` will pass.
- [x] **II. Every array is documented with its meaning and shape**:
  - new aliases with Shape / Meaning / Made by (data-model.md): `StartAccents`, `StartRepeats`, `StartNotes`, `BandFlux`, `FluxTimes`,
    `ReadingTempos`, `ReadingMeters`, `ReadingSwings`, `ReadingBars`, `ReadingFits`, `MomentFlags`, `DownbeatTimes`, `TemplateScores`,
    `TemplatePhases` and `RepeatContrast`;
  - changed descriptions: `CircleAngles`, `CircleSeries` and `BeatFit`;
  - removed: the seven aliases only `tempo_votes` used.
- [x] **III. Every processing module states its order of operations**:
  - both new modules get an `Order of operations:` and go into `PROCESSING_MODULES`;
  - `rhythm_circles` and `music_character` update theirs;
  - `tempo_votes` leaves the list;
  - `image_types.py` updates the `rhythm-circles` and `music-character` blocks.
- [x] **Quality gates**:
  - the backend failure baseline and the frame baseline are made **before** any edit of `backend/app`;
  - `verify_frames_055.py` must show only `rhythm-circles` and `music-character` changed.

No violations. Re-checked after Phase 1: still no violations.

## Project Structure

### Documentation (this feature)

```text
specs/055-rhythm-templates/
├── plan.md              # this file
├── research.md          # Phase 0: the method as built, speed, downbeats, the Rhythmic scale, what goes
├── data-model.md        # Phase 1: settings, data, aliases, constants
├── quickstart.md        # Phase 1: how to validate
├── contracts/
│   └── rhythm-templates.md   # API, module functions, page
├── tools/
│   ├── verify_frames_055.py  # copy of 054's, all 13 types (made first)
│   └── measure_055.py        # SC-007 and SC-009 (made in implementation)
└── tasks.md             # made by /speckit-tasks
```

### Source Code (repository root)

```text
backend/app/services/voice_starts.py        # new: per-voice starts + flux starts
backend/app/services/rhythm_templates.py    # new: templates, repetition, path, downbeats, rhythmic fit
backend/app/services/rhythm_circles.py      # tempo pair and bar pair from the reading; no vote limit
backend/app/services/music_character.py     # Rhythmic from the reading; beat_fit removed
backend/app/services/array_types.py         # new aliases, changed descriptions, removed voting aliases
backend/app/services/image_types.py         # overview blocks of rhythm-circles and music-character
backend/app/services/frame_rendering.py     # docstring of the rhythm-circles branch
backend/app/routers/jobs.py                 # vote_limit accepted and ignored; not echoed
backend/app/services/tempo_votes.py         # removed
backend/tests/test_voice_starts.py          # new
backend/tests/test_rhythm_templates.py      # new
backend/tests/test_rhythm_circles.py, test_rhythm_circles_api.py, test_music_character.py, test_music_character_api.py   # updated
backend/tests/test_tempo_votes.py, test_tempo_votes_files.py   # removed
backend/tests/test_documentation.py and the API tests that send or read vote_limit   # updated
frontend/src/utilities/validation.ts, groups.ts, help.ts, api.ts, components/SettingsForm.vue, App.vue (+ their tests)
README.md
docs/tools/score_rhythm.py                  # product method; voting methods removed
```

**Structure Decision**: the existing web application layout. The starts and the reading are separate modules: the starts are a
reusable measurement, and the reading is the template logic.

## Complexity Tracking

None.
