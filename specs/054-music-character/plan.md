# Implementation Plan: Music Character image type

**Branch**: `054-music-character` (work on `main`, not committed) | **Date**: 2026-12-06 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/054-music-character/spec.md`

## Summary

A new, thirteenth image type, `music-character`, works out three measures for every frame, each from 0 to 1. It draws them as three full-size bars, colored by the colormap at each measure (the user's Q2 = A), labelled Tonal, Percussive and Rhythmic.

- **Tonal:** the share of the recent note energy that is in held notes. A held note is a semitone peak that lasts at least 300 ms and began with a rise (research Decision 1).
- **Percussive:** the share of the recent spectrum energy in percussive bursts that die away. It uses a median-filter harmonic/percussive split of a short-time spectrum from 40 Hz to 16 kHz; a burst is the percussive level above 1.5 × its 1.5 s floor (Decision 3).
- **Rhythmic:** how well the recent note starts of Rhythm Circles land on the grid of their voted tempo, as a bias-corrected resultant (Decision 2).

The three share one setting, **Response time**: 1 to 15 s, default 4 (the user's Q1 = C). It is the span of linearly falling weights over the 60 ms windows (Decision 4). Fixed scales tuned on the reference recordings map each measure to 0–1 (Decisions 1–3, 7).

## Technical Context

**Language/Version**: Python 3.10 (backend venv), TypeScript and Vue 3 (frontend)

**Primary Dependencies**:
- NumPy and SciPy (`scipy.signal.stft`, `scipy.ndimage.median_filter`, `minimum_filter1d`), already installed. There is no librosa.
- Pillow (bars and labels, `ImageFont.load_default(size=...)` as in Energy graphs).
- Existing modules: `note_onsets.onset_starts`, `tempo_votes.leading_tempos` / `average_tempos`, `colormaps.lookup_table` and `background.background_or`.

**Storage**: PNG frames per job, unchanged

**Testing**:
- pytest (`backend/tests`) and Vitest (`frontend`);
- `specs/054-music-character/tools/measure_054.py`, which runs the real module on the reference recordings for the success criteria;
- the 041 `verify_frames.py` against a baseline made before the change.

**Target Platform**: local web app (Windows dev machine)

**Project Type**: web application (backend + frontend)

**Performance Goals**: the measures take about 0.25 s for each second of music; the drawing is trivial. No slower than Contour (SC-009).

**Constraints**:
- Every other type is unchanged (FR-009).
- Deterministic, with no dependence on the frame rate (the levels are made on the 60 ms windows).
- The setting is checked before the file is read (FR-008).
- A fixed scale for every file (FR-004).

**Scale/Scope**:
- 1 new backend module (`music_character.py`);
- existing backend files: `array_types.py`, `image_types.py`, `frame_rendering.py` and `routers/jobs.py`;
- 6 frontend files, plus help and README;
- new tests, plus the image-type list tests (12 → 13 types).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- [x] **I. Every function is typed**:
  - every function of `music_character.py` has full annotations;
  - `MusicCharacterData` is a frozen dataclass;
  - `test_type_hints.py` will pass.
- [x] **II. Every array is documented with its meaning and shape**:
  - new aliases in `array_types.py`, each with Shape / Meaning / Made by (data-model.md): `HeldEnergy` `(windows, 2)`, `PowerSpectra` `(bins, hops)`, `PercussiveMask` `(bins, hops)`, `HopTimes` `(hops,)`, `BurstEnergy` `(windows, 2)`, `BeatFit` `(windows,)`, `CharacterShares` `(windows, 3)` and `CharacterLevels` `(rows, 3)`;
  - reused: `NoteStrengths`, `RawSamples`, `StartTimes`, `ColorTable` and `Pictures`.
- [x] **III. Every processing module states its order of operations**:
  - `music_character.py` gets an `Order of operations`;
  - `frame_rendering` gets the branch in its docstring;
  - `image_types.py` gets a `music-character` block, and its type list grows to thirteen;
  - the module goes into `PROCESSING_MODULES`.
- [x] **Quality gates**:
  - the full backend suite is compared with the current failure baseline;
  - `verify_frames.py` runs against a baseline made before any code change, and the twelve existing types must be identical.

No violations. Re-checked after Phase 1: still no violations.

## Project Structure

### Documentation (this feature)

```text
specs/054-music-character/
├── plan.md              # this file
├── research.md          # Phase 0: the measures, their scales and the measurements
├── data-model.md        # Phase 1: settings, data, aliases, constants
├── quickstart.md        # Phase 1: how to validate
├── contracts/
│   └── music-character.md   # the API field, the module functions, the UI group
├── tools/
│   ├── prototype_eval_054.py  # the planning prototype (scratchpad copy)
│   └── measure_054.py         # the success criteria on the real module (made in implementation)
└── tasks.md             # made by /speckit-tasks
```

### Source Code (repository root)

```text
backend/app/services/music_character.py     # new: the measures, the frame levels, the bars
backend/app/services/array_types.py         # new aliases
backend/app/services/image_types.py         # the type, its overview block
backend/app/services/frame_rendering.py     # write_frames branch
backend/app/routers/jobs.py                 # music_character_response field, data, echo
backend/tests/test_music_character.py       # new
backend/tests/test_music_character_api.py   # new
backend/tests/...                           # image-type lists (12 → 13), PROCESSING_MODULES
frontend/src/utilities/validation.ts        # type, range, validator
frontend/src/utilities/groups.ts            # "Music Character" group
frontend/src/utilities/help.ts              # type and setting help
frontend/src/api.ts                         # the form field
frontend/src/components/SettingsForm.vue    # one slider
frontend/src/App.vue                        # the result line
README.md
```

**Structure Decision**: the existing web application layout. Membrane (feature 053) showed every place a new type touches.

## Complexity Tracking

None.
