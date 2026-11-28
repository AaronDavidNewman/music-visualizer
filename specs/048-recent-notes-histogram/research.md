# Research: Recent Notes Histogram (feature 048)

The measurements below were made with scratch scripts on the nine sample files of feature 047 (`backend/audio`). Each file was analysed as a job does it: 60 ms windows and the noise floor, then the starts of Rhythm Circles with trill masking (the fifth round of feature 047). Note values were sampled every 0.05 s. A frame counts as "music" when its window energy is above 2% of the file's 95th percentile. In the tables:

- **top**: the average number of bars in the top quarter of the colormap.
- **lit**: the average number of bars outside the first 10% of the colormap.

The tool `tools/verify_contrast.py`, written in this feature, repeats the final measurement with the app's code.

## Decision 1: Which notes take part in a start

- **Decision**: at each start, a note takes part when its rise in the start's 60 ms window is at least **50%** of the largest rise of any note in that window (`FOLLOW_SHARE = 0.5`). The rise is the same per-note rise that finds the starts, with trill notes masked. A note that takes part adds its quasi-decibel value in that window.
- **Rationale**: the first idea was "any note whose rise is above 0", but that lit up 30 to 53 notes per start (overtones and leakage). Measured on all files, the average number of notes per start was:

  | Share of the largest rise | Notes per start |
  |---|---|
  | above 0 | 30 to 53 |
  | 20% | 6 to 15 |
  | 50% | 2.3 to 7 |

  At 50% a piano note gives 2 or 3 notes (the note and its strongest partial) and a band chord gives 5 to 7, which matches what is played. At 0 and 20%, 20 to 75 bars were lit at once.
- **Alternatives**:
  - The k loudest notes of the window: this ignores the rise, so a held loud note would be credited at every start.
  - A fixed rise level: this does not adapt to loud and soft passages.

## Decision 2: The quantity a start adds

- **Decision**: the quasi-decibel value of feature 034, `log10(strength) / log10(loudest strength of any note in the file)`, clamped to 0..1, read in the start's window. If the file's loudest strength is 1 or less, nothing is added. This keeps `energy_graphs.quasi_db`.
- **Rationale**: this is what the user called "quasi-amplitude". The measured average value added is 0.49 to 0.73.

## Decision 3: Decay shape, unit, default and range

- **Decision**: exponential decay with a **half-life in seconds**. The value at time `t` is the sum over earlier starts `s` of `amount(s) × 2^(−(t − s) / half_life)`. Each note decays on its own. The new setting is **Decay half-life**: from 0.25 to 10 s in steps of 0.25, **default 2.5 s**.
- **Rationale**:
  - Seconds keep the picture independent of the frame rate (FR-007; feature 043 decoupled the analysis from the frame rate).
  - With `FOLLOW_SHARE` 0.5 and the reference of Decision 5, the half-lives measured were:

    | Half-life | top | lit |
    |---|---|---|
    | 1.5 s | 0.1 to 2.2 | 8 to 23 |
    | **2.5 s** | **0.5 to 2.8** | **12 to 27** |
    | 4 s | 0.6 to 3.4 | 13 to 30 |

    2.5 s gives the best compromise: about half the frames have a bar in the top quarter, and the strongest bar of a typical frame is at 0.66 to 0.84 of the colormap. 4 s lights more bars without making the leading ones stand out more.
  - A note played about every half-second climbs to about 5 times its quasi-decibel value, which is the point of "close starts move further along".
- **Alternatives**:
  - Frames between decay steps, as the `decay_rate` of Decay does: this ties the picture to the frame rate.
  - Reusing the `decay_rate` field with a third per-type range: its meaning (frames between steps) is unrelated to seconds. A separate field `half_life` is clearer and changes no other type.

## Decision 4: Sections by harmonic energy

- **Decision**: the harmonic energy of a window is the sum of the strengths of its 84 notes. Its level is `20 log10` of its 3 s moving average (`SECTION_SMOOTH = 3.0`). A window is a candidate boundary where the level 2 s after it differs from the level 2 s before it (`SECTION_LOOK = 2.0`) by at least 6 dB (`SECTION_JUMP_DB = 6.0`), and that difference is at least as large as at its neighbours (a local maximum). Starting at the beginning of the file, a candidate becomes a boundary if it is at least 4 s after the previous boundary (`MIN_SECTION = 4.0`). If the last section would be shorter than 4 s, its boundary is dropped.
- **Rationale**: this is the user's wording: boundaries where the energy changes markedly and stays changed, on a scale of seconds. It found 1 to 7 sections on the sample files:

  | File | Sections |
  |---|---|
  | sonata | 7 |
  | Thunderer | 5 |
  | turnyourlove | 3 |
  | others | 1 or 2 |
- **Alternatives**: a rolling maximum over a few seconds. It is simpler, but it has no sections, and the user asked for sections.

## Decision 5: The peak reference (Clarification 1)

- **Decision**:
  - The **peak of a stretch of frames** is the 90th percentile of the frames' strongest values (`PEAK_PERCENTILE = 90`): the level that the strongest note of a frame reaches in one frame out of ten.
  - The file peak is that statistic over all frames, and a section's peak is the same over the section's frames.
  - The reference of a section is `file_peak^(1 − BOOST) × section_peak^BOOST`, with `BOOST = 0.5` (the geometric mean). It is never more than the file peak and never less than the section peak. In the loudest section it equals the file peak.
  - The reference is changed in steps of log and smoothed over 1 s (`RAMP = 1.0`) at boundaries.
  - The colour level of a bar is `min(value / reference, 1)`, from the first to the last colour of the colormap.
- **Rationale**:
  - The literal highest value of the file (the 100th percentile) is an outlier. Most frames' strongest note is at only 45 to 60% of it, so almost no bar ever reached the top quarter (top was 0.0 to 0.3 on every file).
  - The 90th percentile keeps the meaning, "the highest values the file reaches", while giving the measured contrast of Decision 3. The measurements were:

    | Peak statistic | top at 2.5 s |
    |---|---|
    | 100th percentile (max) | 0.0 to 0.7 |
    | 95th percentile | 0.3 to 2.2 |
    | **90th percentile** | **0.5 to 2.8** |
    | 80th percentile | 0.7 to 3.6 |
  - The amount of boost hardly mattered on the sample files (0.5 to 1.0 changed top by at most 0.2): their sections differ by little after the quasi-decibel scaling. 0.5 is kept, as the user wanted "boosted, still visible", not equalised. SC-006 is tested with a synthetic file that has a clear soft section.
- **Alternatives**:
  - Mapping on a log scale: this departs from the user's linear "closer to peak energy".
  - Frame-relative mapping: this was option A, which the user did not choose.

## Decision 6: Where the starts come from (same as Rhythm Circles)

- **Decision**: `note_onsets` gets two small additions that leave Rhythm Circles unchanged byte for byte:
  - `note_rises()` returns the per-note rise `(windows, 84)`, with trills masked. `onset_rises()` becomes its sum.
  - `start_moments()` returns the refined start times together with the 60 ms window of each picked start and the refined start each one became, so that a start merged by `refine_starts` passes its notes to the start it merged into. `onset_starts()` returns its times.
- **Rationale**: there is one source of truth for the starts (FR-005, FR-011). The tempo of Rhythm Circles is verified unchanged by its existing tests and by `verify_votes.py`.

## Decision 7: The 3D drawing

- **Decision**:
  - The bars are drawn with Pillow polygons in an **oblique projection**. Each bar is a box with a front face, a top face and a right side face. The top face shows the colour; the front face is 80% and the side 60% of its brightness.
  - The back row (D#5 to G#8) is drawn first and is shifted up and to the right by the row depth plus a gap, so its tops are above the front row's tops (FR-004).
  - Black-key bars are 75% of the white-key height.
  - The background is a fixed dark grey (`(32, 32, 32)`) with light labels: a title, "Recent notes", and the octave names under each row at every A. This replaces the colormap's middle colour, which was the background of feature 034 but is also a bar colour now.
  - The picture is 600 × 400, as for every type.
- **Rationale**: this needs no new dependency, frames stay independent, and it is fast (168 polygons per frame).
- **Alternatives**: matplotlib `bar3d`, which is a new dependency, much slower and not used anywhere else in the backend.

## Decision 8: What is removed

- **Decision**: the remove list is:
  - from `energy_graphs.py`: `rank_scores`, `softmax_shares`, `above_smallest`, `frame_energy` and `EnergyGraphData`, along with their legend and layout;
  - from `array_types.py`: their aliases `RankScores`, `EnergyTotals` and `BarShares`, if no other module uses them;
  - the old tests of these.

  `quasi_db` and `QuasiDecibels` stay. The type id `energy-graphs` and its label "Energy graphs" stay.
- **Rationale**: FR-001. The old totals are not kept as an option (an assumption in the spec).

## Final measurement (defaults: share 0.5, half-life 2.5 s, 90th percentile, boost 0.5)

| File | Frames with a bar in the top quarter | Strongest bar (median) | top | lit | Sections |
|---|---|---|---|---|---|
| sonata | 34% | 0.66 | 0.5 | 23.5 | 7 |
| almost2 | 50% | 0.75 | 1.4 | 24.3 | 2 |
| piano-108 | 65% | 0.81 | 1.3 | 13.2 | 2 |
| piano2-108 | 46% | 0.73 | 0.5 | 12.1 | 1 |
| piano-120 | 72% | 0.84 | 1.1 | 13.0 | 1 |
| Thunderer | 48% | 0.74 | 1.1 | 27.5 | 5 |
| WMTS | 62% | 0.80 | 2.8 | 21.3 | 2 |
| turnyourlove | 56% | 0.77 | 2.4 | 17.8 | 3 |
| 02_Mean_ | 52% | 0.77 | 2.1 | 19.6 | 2 |

SC-003 in the spec is updated to these measured terms: the strongest bar of a typical music frame is at 0.6 or more, top is 12 or fewer, and lit is between 3 and 30.

## Decision 9 (revision 1): B-weighting right after the FFT

- **Decision**: multiply each of the 88 note strengths by `10 ** (B(f) / 20)` in `NoteBinAnalyzer._note_values`, where `B(f)` is the IEC 651 B-weighting of the note's frequency. Nothing else is changed: the starts, the rule of Decision 1, the defaults and the sections stay as they are.
- **Rationale**:
  - On Thunderer, the low register (A1-G#2) has an average strength of 15.0, against 8.8 for A4-G#5 and 5.6 for A5-G#6.
  - The low register is the largest riser at 37% of starts, against 6% for A5-G#6, so the 50% rule leaves the flutes out at most starts.
  - The ear is less sensitive in the bass, and the weighting puts that into the numbers before every measurement.
- **Alternatives measured** (Rhythm Circles at limit 40, within 10%):

  | Curve | Gain at A1 | almost2 | Thunderer | WMTS | Energy graphs |
  |---|---|---|---|---|---|
  | none | 0 dB | 97 | 100 | 92 | bass-heavy |
  | A-weighting | -29 dB | 64 | 93 | 84 | most balanced on every file |
  | **B-weighting** | **-10.7 dB** | **98** | **100** | **85** | Thunderer spread up to G#5; pop stays bass-heavy |
  | S-curve centred on C5 | -18 dB below about A3 | not measured | not measured | not measured | helped Thunderer, did nothing for pop (flat below A3, so the lowest bass still wins) |

  The user chose B-weighting. A-weighting models quiet listening, B-weighting moderate levels, and the user prefers few corrections until there are more samples.
