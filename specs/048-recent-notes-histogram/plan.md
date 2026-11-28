# Implementation Plan: Recent Notes Histogram (Energy graphs revisited)

**Branch**: `048-recent-notes-histogram` (no git branch created; spec directory name only) | **Date**: 2026-11-28 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/048-recent-notes-histogram/spec.md`

## Summary

**Energy graphs** stops being a running total since the start of the file. It becomes a **3D picture of 84 piano-key bars in two rows of 42** that never move:

- The front row is A1 to D5 and the back row D#5 to G#8.
- The black keys are 75% of the height of the white keys.
- Only the colour of the bars changes.

How each bar gets its colour:

1. At every note start found for Rhythm Circles (trills masked), each note whose rise is at least half of the largest rise at that start adds its quasi-decibel value.
2. Each note's value then halves every **Decay half-life** seconds, a new setting from 0.25 to 10 s with a default of 2.5 s. The notes are independent.
3. The colour is `min(value / reference, 1)` along the colormap. The reference is the file's peak (the 90th percentile of the frames' strongest values), boosted in soft **sections**. The piece is cut into sections where the harmonic energy changes by 6 dB or more between the 2 s before and the 2 s after, each section at least 4 s long. A section's reference is the geometric mean of its own peak and the file peak, smoothed over 1 s.

All defaults were measured on the nine sample files ([research.md](research.md)).

How it is done:

- **`note_onsets.py`**: adds `note_rises` (per note; `onset_rises` becomes its sum) and `start_moments` (the times, the window of each pick and the start each pick became). `onset_starts` and `refine_starts` return exactly what they did before.
- **A new pure module, `backend/app/services/recent_notes.py`**: `check_half_life`, `start_amounts`, `note_values`, `window_energy`, `section_bounds`, `frame_sections`, `peak_reference`, `color_levels`, `recent_note_data`, and the `RecentNoteData` record. It works on numbers only and is testable without audio, apart from `recent_note_data`.
- **`energy_graphs.py`** is rewritten:
  - It keeps `quasi_db`.
  - It drops `rank_scores`, `softmax_shares`, `above_smallest`, `frame_energy`, `EnergyGraphData` and the old layout.
  - It draws the boxes with Pillow polygons in an oblique projection. The back row is drawn first and every top is visible.
  - The background is dark grey `(32, 32, 32)`, with the title "Recent notes" and octave labels.
- **The job** (`jobs.py`):
  - parses `half_life`, refuses a bad value before the file is read, and echoes it;
  - for `energy-graphs`, makes `recent_note_data(result.frames, left, right, rate, fps, frames, half_life)` in place of `frame_energy`.
  - `frame_rendering.write_frames` takes `energy: RecentNoteData | None`.
- **The page**:
  - a new Energy graphs group with the Decay half-life slider;
  - `api.ts`, `validation.ts`, `groups.ts`, `help.ts` (the Energy graphs help text is rewritten), and `SettingsForm.vue`.
- **Tests first**:
  - the `note_onsets` additions and Rhythm Circles staying identical;
  - each `recent_notes` function (exact decay arithmetic, independence, the share rule, merged picks, sections on synthetic energy steps, the reference rules and its ramp, the levels);
  - the pictures (fixed geometry, black-key heights, visible tops, colours, the background);
  - the job (`half_life` at and beyond its limits, refusal before reading, the echo for every type);
  - a synthetic loud and soft file for SC-006, and the frontend.
  - The old feature-034 tests are removed or rewritten.
- **Documentation**:
  - the new aliases (and removed ones) in `array_types.py`;
  - the docstrings and `Order of operations:` of `recent_notes.py`, `energy_graphs.py` and `note_onsets.py`;
  - the Energy graphs block of the pipeline overview in `image_types.py`;
  - `frame_rendering.py` and `jobs.py`;
  - the README and the help text;
  - `test_documentation.py` (`PROCESSING_MODULES` gains `services/recent_notes.py`).

## Technical Context

**Language/Version**: Python 3.10 (backend, FastAPI); Vue 3 / TypeScript (frontend).

**Primary Dependencies**:
- numpy and Pillow, already used;
- `note_onsets` and `trills` (the starts), `buffer_interval` (the 60 ms), and `colormaps`.

Nothing new to install.

**Storage**: none (PNG frames in the job's temporary folder).

**Testing**:
- pytest (`backend/tests`, run with `backend/.venv/Scripts/python.exe -m pytest -p no:cacheprovider`) and vitest (`frontend`).
- **32 tests fail before any change** (`baseline-failures-before.txt`, copied from the fifth round of feature 047). "No regression" means exactly those ids fail and nothing else.
- New tests never hard-code `local_peaks.DEFAULT_PROMINENCE`.
- `test_energy_graphs.py`, `test_energy_graphs_rendering.py` and `test_energy_graphs_api.py` change meaning and are rewritten.
- Tests of other types that only mention `energy-graphs` in a list of types keep working: the type id stays.

**Target Platform**: the existing local web service.

**Project Type**: web application (backend and frontend).

**Performance Goals**:
- The values for a 5-minute file (about 1000 starts and a few thousand frames) take well under a second.
- Drawing 168 polygons per frame costs about what the 168 rectangles of feature 034 did (SC-005: no more than twice the old time).

**Constraints**:
- deterministic;
- every other image type unchanged byte for byte (FR-011), including Rhythm Circles' starts and tempos;
- the `decay_rate` ranges unchanged;
- every function typed and every array documented (constitution v1.0.0).

**Scale/Scope**:
- one new module (about 250 lines);
- `energy_graphs.py` rewritten (about 250 lines);
- small additions to `note_onsets.py`, `array_types.py`, `jobs.py`, `frame_rendering.py` and `image_types.py`;
- five frontend files;
- most of the work is tests.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.* (Constitution v1.0.0, 2026-11-15.)

- [X] **I. Every function is typed**: every function of `recent_notes.py`, and every function added or changed in `note_onsets.py`, `energy_graphs.py`, `jobs.py` and `frame_rendering.py`, has a type on every parameter and its return (arrays by alias). `test_type_hints.py` scans them and will pass.
- [X] **II. Every array is documented with its meaning and shape**:
  - The nine new kinds of array in [data-model.md](data-model.md) get their alias with `Shape:`, `Meaning:` and `Made by:` in `array_types.py` before they are used.
  - `RankScores`, `EnergyTotals` and `BarShares` are removed with the functions that made them.
  - `RecentNoteData` has an `Attributes:` block.
  - Every docstring has its `Arrays:` and `Returns:` lines.
  - `test_documentation.py` will pass.
- [X] **III. Every processing module states its order of operations**:
  - `recent_notes.py` is added to `PROCESSING_MODULES`, with its `Order of operations:` (amounts, values, energy, sections, reference, levels).
  - The lists of `energy_graphs.py` (drawing only) and `note_onsets.py` (the per-note rise and the pick windows) are rewritten.
  - The **Energy graphs block** of the pipeline overview in `image_types.py` is rewritten: MEASURE now names the starts and the recent values, and DRAW the 3D bars.
- [X] **Line width**: comments and docstrings of the new module wrap at 120 columns.

Re-check after design: no violation, and no Complexity Tracking entry is needed.

## Project Structure

### Documentation (this feature)

```text
specs/048-recent-notes-histogram/
├── spec.md
├── plan.md                       # this file
├── research.md                   # Decisions 1-8 and the measurements
├── data-model.md                 # aliases, record, setting, constants
├── quickstart.md
├── contracts/recent-notes.md
├── checklists/requirements.md
├── baseline-failures-before.txt  # the 32 failing ids before the change
├── tools/verify_contrast.py      # SC-003 / SC-004 on the nine sample files (written in implementation)
└── tasks.md                      # /speckit-tasks
```

### Source Code (repository root)

```text
backend/
├── app/
│   ├── routers/jobs.py                 # half_life form field, parse/refuse/echo, recent_note_data for energy-graphs
│   └── services/
│       ├── recent_notes.py             # NEW: amounts, decaying values, sections, reference, levels
│       ├── note_onsets.py              # note_rises, start_moments (Rhythm Circles unchanged)
│       ├── energy_graphs.py            # rewritten: quasi_db kept, 3D piano-key drawing
│       ├── frame_rendering.py          # energy: RecentNoteData
│       ├── array_types.py              # 9 new aliases, 3 removed
│       └── image_types.py              # Energy graphs block of the overview
└── tests/
    ├── test_recent_notes.py            # NEW
    ├── test_energy_graphs.py           # rewritten (quasi_db, layout)
    ├── test_energy_graphs_rendering.py # rewritten (pictures)
    ├── test_energy_graphs_api.py       # rewritten (job, half_life)
    ├── test_note_onsets.py             # note_rises, start_moments
    └── test_documentation.py           # PROCESSING_MODULES += recent_notes.py
frontend/src/
├── api.ts, App.vue                     # half_life sent; the result line
├── components/SettingsForm.vue         # the Energy graphs group and slider
└── utilities/validation.ts, groups.ts, help.ts (+ their tests)
README.md                               # the Energy graphs paragraph
```

**Structure Decision**: the existing web application layout (`backend/app/services` for the processing, `backend/app/routers/jobs.py` for the request, `frontend/src` for the page), as in features 032 to 047.

## Complexity Tracking

No violations.
