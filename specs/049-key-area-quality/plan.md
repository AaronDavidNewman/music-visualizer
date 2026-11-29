# Implementation Plan: Key Area and Quality in Energy graphs

**Branch**: `049-key-area-quality` (no git branch created; spec directory name only) | **Date**: 2026-11-28 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/049-key-area-quality/spec.md`

## Summary

Energy graphs keeps its 84-key keyboard (feature 048) and gains two things at the bottom: **12 key bars** (C to B) and **2 quality bars** (major and minor).

- **Key votes.** At every note start (the same starts and the same notes as the keyboard), each note gives its amount, times the user's points, to every key. The points depend on the interval from the key's tonic up to the note: 4 for the tonic, 3 for the 4th and 5th, 2 for the 3rds and 6ths, 1 for the 2nd and the 7ths, 0 for the minor 2nd and the tritone.
- **Fading.** The totals halve every **Key half-life** seconds, a new setting from 1 to 60 s, default 16 s, measured.
- **Leader and quality.** After each start the leading key is the one with the most votes; a tie keeps the leader. The leader's major total gets the amounts of notes at its major 3rd, 6th and 7th, and its minor total those at its minor 3rd, 6th and 7th. Both quality totals fade at the same rate and are reset to 0 when the leader changes.
- **Colours.**
  - Each key bar is `votes / leader's votes`.
  - Each quality bar is `min(total / (0.15 × leader's votes), 1)`.

Everything is decided at the starts and sampled at the frames, so the frame rate changes nothing ([research.md](research.md) Decision 3).

How it is done:

- **New pure module `backend/app/services/key_area.py`:**
  - the constants;
  - `check_key_half_life`, `pitch_amounts`, `key_points`, `vote_keys` (the per-start loop: fade, add, leader, reset, quality), `frame_votes`, `frame_quality`, `frame_leaders`, `key_levels`, `quality_levels` and `key_area_data`;
  - the record `KeyAreaData`.
- **`recent_notes.py`:** `recent_note_data(..., key_half_life)` passes its starts and amounts on to `key_area_data`. `RecentNoteData` gains `key`. The keyboard's numbers are unchanged.
- **`energy_graphs.py`:**
  - The keyboard is smaller and higher (white keys 80 high, back row raised 80, front base 280).
  - A strip at the bottom holds 12 key boxes (22 wide, 50 high, black-key pitches 75%, labelled C … B) and 2 quality boxes (34 wide, labelled major and minor), with the headings "Key" and "Quality".
  - It uses the same projection and shading as the keyboard.
- **`jobs.py`:** a `key_half_life` form field, parsed for every type before the file is read, refused with its message, and echoed. It is passed to `recent_note_data` for Energy graphs.
- **The page:** a "Key half-life" slider in the Energy graphs group (`api.ts`, `validation.ts`, `groups.ts`, `SettingsForm.vue`, `App.vue`, `help.ts`), with tests.
- **Tests first:**
  - `test_key_area.py`: points by hand, the circulant sums, the loop (fading, ties, reset, quality), the frame sampling at two frame rates, the levels, the refusals;
  - `recent_notes`: keyboard unchanged for any key half-life;
  - drawing: 14 new boxes, colours, no overlap, labels;
  - API: field limits, refusal before reading, the echo for every type, with the five other response-key lists updated;
  - frontend tests.
- **Tool `tools/verify_keys.py`:** SC-001, SC-002 and SC-004 on synthetic audio through the real analysis, and the nine sample files against the Krumhansl–Kessler estimate. `tools/verify_frames.py` (baseline written before the change) checks that the other types are unchanged.
- **Documentation:** seven new aliases in `array_types.py`; the docstrings and `Order of operations:` of `key_area.py`, `recent_notes.py` and `energy_graphs.py`; the Energy graphs block of `image_types.py`; `jobs.py`; the README; the help text. `test_documentation.py` `PROCESSING_MODULES` gains `services/key_area.py`.

## Technical Context

**Language/Version**: Python 3.10 (backend, FastAPI); Vue 3 / TypeScript (frontend).

**Primary Dependencies**: numpy and Pillow, already used. Nothing new.

**Storage**: none.

**Testing**:
- pytest (`backend/.venv/Scripts/python.exe -m pytest -p no:cacheprovider`) and vitest.
- **32 tests fail before any change** (`baseline-failures-before.txt`, the sixth round of feature 047). "No regression" means exactly those ids fail.
- New tests do not hard-code `local_peaks.DEFAULT_PROMINENCE`.
- `test_energy_graphs_rendering.py` changes for the new layout: the keyboard's coordinates move.

**Target Platform**: the existing local web service.

**Project Type**: web application.

**Performance Goals**:
- The loop runs once per start: about 1000 starts on a 5-minute file, each costing a 12 × 12 product, so well under 0.1 s.
- Drawing adds 14 boxes (42 polygons) to the 252 per frame.

**Constraints**:
- deterministic;
- the keyboard's levels identical to feature 048 for any key half-life (SC-005);
- every other image type byte-identical (`verify_frames.py`);
- the `half_life` field and its range unchanged;
- constitution v1.0.0.

**Scale/Scope**:
- one new module (about 300 lines);
- changes to `recent_notes.py`, `energy_graphs.py`, `jobs.py`, `array_types.py` and `image_types.py`;
- six frontend files;
- one new test file and four changed ones;
- one tool.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.* (Constitution v1.0.0.)

- [X] **I. Every function is typed**: every function of `key_area.py`, and every function added or changed in `recent_notes.py`, `energy_graphs.py` and `jobs.py`, is typed on every parameter and its return, with arrays as aliases. Where a private helper serves two kinds of array, it returns `ArrayLike` and says so, as `recent_notes._float_array` does.
- [X] **II. Every array is documented**:
  - The seven aliases of [data-model.md](data-model.md) are added with `Shape:`, `Meaning:` and `Made by:` before they are used.
  - `KeyAreaData` and the new field of `RecentNoteData` are in `Attributes:` blocks.
  - Every docstring has `Arrays:` and `Returns:` lines.
- [X] **III. Order of operations**:
  - `key_area.py` is added to `PROCESSING_MODULES` with its list (pitch amounts, points, the per-start loop, frame sampling, levels).
  - The lists of `recent_notes.py` (a step 8: the key area) and `energy_graphs.py` (the strip) are extended.
  - The Energy graphs block of the overview in `image_types.py` names the key votes and the strip.
- [X] **Quality gates**: `test_type_hints.py`, `test_documentation.py` and the whole suite (only the baseline ids fail) pass, and `verify_frames.py` shows only `energy-graphs` changed.

Re-check after design: no violation.

## Project Structure

### Documentation (this feature)

```text
specs/049-key-area-quality/
├── spec.md
├── plan.md                       # this file
├── research.md                   # Decisions 1-7, the simulation and the prototype
├── data-model.md
├── quickstart.md
├── contracts/key-area.md
├── checklists/requirements.md
├── baseline-failures-before.txt  # 32 ids
├── tools/verify_frames.py        # baseline-frames.json written before the change
├── tools/verify_keys.py          # SC-001..SC-004 (implementation)
└── tasks.md                      # /speckit-tasks
```

### Source Code (repository root)

```text
backend/
├── app/
│   ├── routers/jobs.py               # key_half_life field: parse, refuse, echo, pass on
│   └── services/
│       ├── key_area.py               # NEW
│       ├── recent_notes.py           # key_half_life, RecentNoteData.key
│       ├── energy_graphs.py          # smaller keyboard, key and quality strip
│       ├── array_types.py            # 7 aliases
│       └── image_types.py            # Energy graphs block
└── tests/
    ├── test_key_area.py              # NEW
    ├── test_recent_notes.py          # keyboard unchanged, key data present
    ├── test_energy_graphs_rendering.py
    ├── test_energy_graphs_api.py
    ├── test_documentation.py         # PROCESSING_MODULES += key_area.py
    └── test_{colormap,contour,interpolation,note_count,resolution}_api.py  # response keys += key_half_life
frontend/src/
├── api.ts, App.vue
├── components/SettingsForm.vue
└── utilities/validation.ts, groups.ts, help.ts (+ tests)
README.md
```

**Structure Decision**: the existing web application layout, as in features 032 to 048.

## Complexity Tracking

No violations.
