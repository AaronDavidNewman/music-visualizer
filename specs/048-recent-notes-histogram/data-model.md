# Data Model: Recent Notes Histogram (feature 048)

All arrays are numpy float64 unless stated otherwise. Before any signature uses a new alias, the alias gets its `Shape:`, `Meaning:` and `Made by:` lines in `backend/app/services/array_types.py` (constitution II).

## New array kinds (aliases)

| Alias | Shape | Meaning | Made by |
|---|---|---|---|
| `NoteRises` | `(windows, 84)` | How much each note's strength rose in each 60 ms window over the larger of its strengths in the 2 windows before. It is 0 or more, and 0 for the notes of a trill (from 1 semitone below its lowest note upward, within its windows). | `note_onsets.note_rises` |
| `StartWindows` | `(picked,)` int64 | The 60 ms analysis window of each start picked from the rise, in the order of the picks. | `note_onsets.start_moments` |
| `StartOwners` | `(picked,)` int64 | For each picked start, the index of the refined start it became in `StartTimes`. Several picks share an index when `refine_starts` merged them. | `note_onsets.start_moments` |
| `StartAmounts` | `(starts, 84)` | What each start adds to each note's value: the note's quasi-decibel value (0 to 1) in the start's window if it took part, else 0. The amounts of merged picks are summed. | `recent_notes.start_amounts` |
| `RecentValues` | `(frames, 84)` | The recent value of each note at the middle of each frame: the sum of its start amounts, each halved every half-life since its start. It is 0 or more and has no upper bound (about 5 for a note repeated every half-second). | `recent_notes.note_values` |
| `WindowEnergy` | `(windows,)` | The harmonic energy of each 60 ms window: the sum of the strengths of its 84 notes, 0 or more. | `recent_notes.window_energy` |
| `SectionIndex` | `(frames,)` int64 | The section of each frame: 0 for the first section, increasing at each boundary. | `recent_notes.frame_sections` |
| `PeakReference` | `(frames,)` | The value that maps to the last colour of the colormap at each frame. It is above 0, lies between the section's peak and the file's peak, and is smoothed over 1 s at boundaries. | `recent_notes.peak_reference` |
| `ColorLevels` | `(frames, 84)` | The place of each bar in the colormap, `min(value / reference, 1)`: 0 is the first colour and 1 the last. | `recent_notes.color_levels` |

## Removed array kinds

`RankScores`, `EnergyTotals` and `BarShares` are removed, together with the feature-034 functions that made them. The removal checks first that no other module names them. `QuasiDecibels` stays, because `quasi_db` is kept.

## Record: `RecentNoteData` (replaces `EnergyGraphData`)

A frozen dataclass in `recent_notes.py`:

- `values`: `RecentValues` `(frames, 84)`, kept for later key and mode work (FR-012).
- `reference`: `PeakReference` `(frames,)`.
- `levels`: `ColorLevels` `(frames, 84)`, which is what `energy_graphs.write_energy_frames` draws.
- `frame_count` property: `values.shape[0]`.

## Setting: Decay half-life

| Field | Form name | Type | Range | Default | Error |
|---|---|---|---|---|---|
| half-life | `half_life` | number of seconds | 0.25 to 10, steps of 0.25 | 2.5 | `"The decay half-life must be a number of seconds from 0.25 to 10 in steps of 0.25."` (400; refused before the file is read) |

The field is parsed for every image type and echoed in the response as `half_life`. It is used only by `energy-graphs`.

## Constants (`recent_notes.py`)

| Name | Value | Meaning |
|---|---|---|
| `NOTES` | 84 | the bars |
| `FOLLOW_SHARE` | 0.5 | a note takes part in a start when its rise is at least this share of the largest rise in the start's window |
| `DEFAULT_HALF_LIFE`, `MIN_HALF_LIFE`, `MAX_HALF_LIFE`, `HALF_LIFE_STEP` | 2.5, 0.25, 10, 0.25 | the setting |
| `SECTION_SMOOTH` | 3.0 s | the moving average of the window energy |
| `SECTION_LOOK` | 2.0 s | the level after and before a candidate boundary are compared this far away |
| `SECTION_JUMP_DB` | 6.0 | the smallest change of level that makes a boundary |
| `MIN_SECTION` | 4.0 s | the shortest section |
| `PEAK_PERCENTILE` | 90 | the "peak" of a stretch of frames: this percentile of their strongest values |
| `BOOST` | 0.5 | the weight of the section's peak in the reference (geometric mean) |
| `RAMP` | 1.0 s | the reference is smoothed (in log) over this time |

## Drawing constants (`energy_graphs.py`)

| Name | Meaning |
|---|---|
| `BACKGROUND` | `(32, 32, 32)` |
| `INK` | the colour of the light text and lines |
| `BLACK_KEY_HEIGHT` | 0.75, the share of the white-key height |
| `FRONT_SHADE`, `SIDE_SHADE` | 0.8, 0.6 |
| `ROW_NOTES` | 42 |
| `TITLE` | "Recent notes" |

The layout (bar width, depth, the oblique offset, the row gap) is in the reference 600 × 400 pixels and scaled as in feature 034.

## Rules (state)

- A note's value at frame moment `m` (the middle of the frame, `(i + 0.5) / fps`) is `Σ_{starts s ≤ m} amount[s, note] × 2^(−(m − time[s]) / half_life)`.
- With no start yet, every value is 0, every level is 0, and every bar has the first colour.
- If the file's loudest strength is 1 or less, `quasi_db` gives all 0, so every bar stays at the first colour.
- If every value of the file is 0, the reference is set to 1 to avoid dividing by 0, and every level is 0.
