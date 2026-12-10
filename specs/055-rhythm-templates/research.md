# Research: Tempo by rhythm templates

All measurements are from 2026-12-08 on the 13 reference recordings of `docs/rhythm-truth.json`, scored by
`docs/tools/score_rhythm.py`. The prototype is `docs/tools/templates2.py` → `templates3.py` → `templates4.py` (+ `flux_starts.py`);
its scores are in `docs/tools/templates4-2026-12-08.txt` and `templates4-rhythmic-2026-12-08.txt`.

## Decision 1: Port the step-4 prototype faithfully, with the scorer as the acceptance test

**Decision**: The product reading is the prototype's step 4, ported to the backend without changing what it computes:

- the per-voice starts of step 2 and the flux starts of step 4;
- the metrical templates with swing, the chance correction and the triplet-figure cue (step 2);
- the bar repetition, as the mean over 1-4 bars, with the bar cost 6 (step 3);
- the Viterbi path;
- the rhythmic level as a median over a stretch either side (step 3 of the user's list).

`score_rhythm.py` gets a `product` method that calls the backend module. Its numbers must match the prototype's within 0.5 points on
each total (tempo 93.1%, meter 99.2%, bar 58.8%, rhythmic 86.5% at the default Response time).

**Rationale**: the prototype's values were tuned together, and the rhythmic scale (0.40-0.55) is in units of its fit. Any change to
the formula would move every tuned value. The scorer is the definition the user asked for (User Story 3).

**Alternatives considered**: a cleaner re-derivation (for example one start list with voice weights) loses the measured numbers;
keeping today's voting beside it (FR-014 retires it).

### The method, as built (constants in data-model.md)

1. **Voice starts.**
   - The note rises of the 60 ms windows, with the trills left out (`note_onsets.note_rises`, `trills.find_trills`), are split into
     bass (columns 0-17), middle (18-41) and top (42-83).
   - Each band's summed rise is peak-picked (`pick_onsets`) and placed on the waveform filtered to the band of the notes that rose
     (`_refine`, `band_notes`).
   - Each start keeps the strongest rising note (its column) and its accent: the rise over the voice's median, clipped to 4, square root.
   - **Flux starts**: the spectral flux of the mix is measured in four bands: all 30-8000 Hz, bass 52-155, middle 155-605, top 605-8000.
     The frames are 2048 samples every 256 (Hann window), the magnitudes log-compressed as `log1p(1000 x |X| / max |X|)`, and the
     positive differences summed.
   - A peak is the largest within 50 ms, above 1.5 x the median of the 2 s around it, and at least 0.1 of the largest in that 2 s.
   - A voice's flux peaks more than 50 ms from its existing starts are added (and none inside a trill that reaches the voice), moved
     by the median offset of the matched ones.
   - An added start's note is the strongest of the band in the window after it; its accent is `sqrt(clip(strength / median, 0, 4))`.
   - A start **repeats** when its note appeared in the same voice within 2.5 s. Added starts never repeat.
2. **Templates.**
   - **Moments** every 0.5 s.
   - **Hypotheses**: tempo `60 x 2^(0.015 k)` up to 180 (106 tempos) × feel (2 straight; 2 swung at 0.58 or 0.63; 3) × bar (2, 3, 4).
     That makes 1272 hypotheses.
   - **Slots of a beat**: straight duple `[0, ¼, ½, ¾]`, valued `[2, 0.25, 1, 0.25]`; swung `[0, s]`, valued `[2, 1]`; triple
     `[0, ⅙ … ⅚]`, valued `[2, .25, 1, .25, 1, .25]`.
   - **A start's value**: the slot's value when the start is within the tolerance (`min(35 ms, 0.4 x the smallest slot gap)`), else
     −1. The chance level, `cover x Σ values + (1 − cover x slots) x (−1)` with `cover = 2 tol / beat`, is subtracted.
   - **Weights**: each start counts by `voice weight × accent × (1.5 if it repeats)` and by a triangle of 3 s half-width around the
     moment.
   - **Empty beats** of the pooled starts (merged within 30 ms) cost `mean weight × 1` each.
   - **Triplet figure**: a beat with starts near both ⅓ and ⅔ adds `2 × mean weight` to triple and subtracts it from swung.
   - **Downbeat bonus**: the starts on slot 0 of beat `o mod bar` earn `w x (weight − mean weight)`, maximised over the offset `o`
     and the phase. There are `2 x meter x 4` phases within one beat.
   - **Score**: `best / Σ weights − prior`, where the prior is `0.3 x log2(tempo/110)²`, plus 0.15 for triple and 0.05 for swung.
   - **Bar repetition**: the windows' note rises (square root) are compared with themselves a lag later: the cosine, summed over the
     moment's triangle, with each pair counted at its middle. The contrast at a lag is the cosine minus the mean at ±6% (at least 2
     windows). It is averaged over 1-4 bars up to 8.5 s, then ×2 × gain 1.5.
   - A moment with no weight scores 0 for every hypothesis.
3. **Path.**
   - Viterbi over the moments.
   - A change costs `10 × |Δlog2 tempo| + 0.5` (if it moves more than one step) `+ 3` (meter) `+ 1` (swing, within the same meter)
     `+ 6` (bar).
4. **Fit.** The score of the chosen hypothesis at each moment.

### Prototype scores (the targets of SC-001 to SC-005)

| file | tempo | meter | bar | rhythmic |
|---|---|---|---|---|
| invention | 100 | 100 | – | 94.4 |
| piano-120 | 100 | 100 | – | 99.4 |
| piano-108 | 100 | 100 | 100 | 99.6 |
| piano2-108 | 100 | 100 | 0 | 100 |
| almost2 | 90.9 | 100 | 0 | 46.5 |
| sonata | 92.2 | 92.5 | 92.2 | 91.3 |
| Thunderer | 91.2 | 100 | 0 | 53.0 |
| WMTS | 97.5 | 100 | 61.4 | 96.8 |
| turnyourlove | 82.1 | 100 | 93.6 | 96.5 |
| Mean | 100 | 100 | 100 | 99.5 |
| fotr | 89.3 | 100 | – | 78.3 |
| female-voice | – | – | – | 99.5 |
| poly1 | 100 | 100 | – | 100 |
| **all** | **93.1** | **99.2** | **58.8** | **86.5** |

Today's method: tempo 85.2%, meter 91.5%, Music Character Rhythmic 57.0% (`docs/tools/baseline-2026-12-08.txt` and the same run).

## Decision 2: Speed: banded weights

**Decision**: The triangle weights reach only 3 s either side of a moment (13 moments at the 0.5 s step), so the moment × start weight
matrices are built **banded** (sparse), not dense. The bar repetition's local sums use the same band. The Viterbi stays as in the
prototype. Target: the reading of WMTS.wav (6 min 22 s) in **30 s or less** on the development machine, with the same numbers as the
dense prototype (to rounding).

**Rationale**:
- Measured on WMTS: the prototype takes flux 3.4 s, voice starts 3.7 s, template scoring 44.4 s and Viterbi 7.6 s.
- Today's `onset_starts` takes 2.8 s, and the whole of `music_character_data` 12.6 s.
- Almost all of the 44 s is dense products of `(moments × starts)` matrices, which are about 98% zeros (13 non-zero moments of 764 for
  each start).
- SC-007 allows 60 s more than today.

**Measured after the port (T008)**:
- On WMTS.wav, `rhythm_reading` took 21.7 s in all: trills and rises 2.3 s, voice starts 5.1 s, template scores 8.8 s (44 s
  dense), path 5.6 s.
- The scorer gave the same totals as the prototype (tempo 93.1%, meter 99.2%, bar 58.8%, rhythmic 86.4% against 86.5%; T009,
  `tools/score-product.txt`).

**Alternatives considered**:
- Fewer tempos or phases: changes the numbers.
- Caching per file: jobs are one-off.
- A faster Viterbi (separable costs): not needed at 7.6 s; kept as a later lever.

## Decision 3: The bar circle follows the reading's downbeats

**Decision**:
- **Downbeats.** For each moment with starts near it (non-zero weight), the hypothesis keeps the phase and the downbeat offset that won
  its maximum (stored with the scores). On the path, that moment proposes the downbeat nearest to it:
  `t = (phase + offset + k × bar) × beat`, with `k` chosen so that `t` is nearest the moment. The proposals are sorted and clustered,
  and those within a quarter of a bar are averaged into one downbeat. A downbeat closer than half a bar to the one before it is
  dropped.
- **Gaps.** A gap of more than 1.5 bars, for example a silence, is filled with downbeats at the bar length before the gap. The last of
  them is moved to keep at least half a bar before the next real downbeat.
- **Angles.**
  - The bar circle's speed after downbeat `j` is `60 / (t[j+1] − t[j])` turns a minute, so it makes exactly one turn per downbeat
    and its notch is at the top at every one.
  - Before the first downbeat its speed is `60 n / t[0]`, with `n = round(t[0] × 120 / 4 / 60)` turns. That is about the bar speed of
    the starting tempo (120 in 4), and it reaches the top exactly at the first downbeat.
  - `n` may be 0, so the circle waits at the top when the first downbeat comes within a second. `max(1, …)` whipped it one turn in
    44 ms at the start of sonata.wav (found by `measure_055.py`).
  - After the last downbeat it keeps the last bar speed.
  - The rate-of-change circle is the speed's change at each downbeat divided by the time since the downbeat before.
  - With no downbeats at all, both circles keep `VOTE_DEFAULTS`' values (120 / 4 bars a minute, 0).
- The angles come from the existing `circle_angles`, with the downbeats as the events, so the notch never jumps (FR-009, SC-009).

**Rationale**: it shows the bar the reading found, and it stays continuous. The user accepted a wrong bar showing as the notch reaching
the top on the wrong beat (spec Assumptions).

**Alternatives considered**: a bar circle at `tempo / bar` speed without phase. It is simpler, but the notch would not mark the
downbeat, which is the point of answer B.

## Decision 4: The tempo pair

**Decision**:
- **Tempo circle.** The outer circle's speed is the path's tempo at each moment, as an event every 0.5 s. Before the first moment with
  starts it keeps the starting tempo of 120; through later silences it keeps the path's tempo, which the path carries.
- **Rate-of-change circle.** Inside it, `(T[i] − T[i−1]) / 0.5 s` at each moment.

**Rationale**: the path is already the "steady" tempo; today's outer pair was the average of the raw votes, and the path replaces the
averaging (FR-009).

## Decision 5: The Rhythmic bar

**Decision**:
- The beat fit of Music Character becomes the **median of the path's fit** over `2 × Response time` either side of each moment (the
  user's answer B).
- It is interpolated to the 60 ms windows. `RHYTHMIC_SCALE` becomes `(0.40, 0.55)`, so the level is below 1/3 under a fit of 0.45 and
  above 2/3 over 0.50.
- The linear-weights averaging of `character_shares` is not applied to it (it is passed through, as the beat fit is today).

**Rationale**: these are the tuned values. In a balanced search (rhythmic and not-rhythmic sections weighed equally), the median over
±8 s gave 86.2% rhythmic and 97.0% not rhythmic. Leaving each file out of the tuning in turn gave 86.7% and 94.1%.

**Measured alternatives**:

| stretch either side | rhythmic | not rhythmic | leave-one-out |
|---|---|---|---|
| ±4 s, mean | 86.1% | 94.3% | 87.1% / 83.4% |
| ±8 s, mean | 88.2% | 96.5% | 89.5% / 82.2% |
| ±8 s, median (chosen) | 86.2% | 97.0% | 86.7% / 94.1% |
| ±12 s, median | 89.4% | 94.8% | 86.4% / 95.0% |

**Known limitation (found in implementation, T017)**:
- A few clean, separate tones at random times fit about 0.9: 50 tones in 20 s fit 0.93, 150 fit 0.61. That is above the scale's top
  (0.55), so they read rhythmic.
- The fit is the best of 1272 grids at every phase, and with few, isolated starts some grid always catches many of them.
- Real free-time music has many overlapping starts and fits about 0.3 (female-voice.wav not rhythmic in 99.8% of the moments).
- The scale stays tuned on the real recordings. A correction for the number of starts, the expected best fit of random starts, is
  possible future work.

## Decision 6: The Vote limit goes; old requests still work

**Decision**:
- `vote_limit` disappears from the page, the validation, the help, the result echo and the README.
- The router still accepts a `vote_limit` form field and ignores it, so a stale form or script does not get a 422.
- The Rhythm Circles settings group, which held only Vote limit, goes. Rhythm Circles keeps Local peaks (Minimum distance) and the
  colormap.

## Decision 7: Retire the voting; keep today's starts for the Energy graphs

**Decision**:
- **Removed:** `backend/app/services/tempo_votes.py`, its tests (`test_tempo_votes.py`, `test_tempo_votes_files.py`) and the aliases
  only it uses (`MeterVotes`, `MeterTempos`, `AveragedTempos` and the others listed in data-model.md).
- **Kept, unchanged:** `note_onsets.onset_starts` and `start_moments`, which the Energy graphs use (FR-013). The new voice starts reuse
  its functions without changing them.
- **Moved:** `vote_series` is no longer needed. The tempo pair's series is made by the new `tempo_series`.

**Rationale**: FR-014. The extra starts made today's voting worse (tempo 85.2% → 50.1%), so nothing else should take them.

## Decision 8: What is not ported

- The environment overrides of the prototype (RG, RM, BC, FC, FR, FN) and its file caches (`.voice-cache`).
- The variants that were tried and dropped: the shape and pitch matches, pair and bars repetition modes, whole-mix confirmation, a
  higher add threshold.
- The `templates4` placeholder rhythmic scale.
- The prototype files stay in `docs/tools` as the record, and the scorer keeps scoring them.

## Decision 9 (revision 1, 2026-12-09): the Rhythmic fit from the clean starts

**Decision**:
- The reading keeps all the starts.
- Music Character's Rhythmic bar takes the **clean fit**: the path's hypotheses scored again with the clean starts of
  `voice_starts.start_sets`. The clean starts have no flux starts added in the bass, and in the middle and top only peaks above
  `CLEAN_FACTOR` = 3 times the local median.
- Only the tempo-and-feel pairs on the path are scored again (`template_scores(..., wanted)`). `RHYTHMIC_SCALE` = (0.52, 0.67).

**Rationale**:
- **The user's report:** Thunderer's Rhythmic level dropped at 72–100 s and 110 s while the bass quarters went on.
- **What the measurements show** (2-second windows; local grid fits of 8 s):
  - The added flux starts are noise in Thunderer. In the bass: 6–9 a second, 20–30% on the 8th grid (chance is 29%). In the
    middle: 19–37%, against 57–85% for the rise starts.
  - It is the same in sonata's bass, and nearly so in piano-120's: 36–41%, where chance on the triplet grid is 36%.
  - The middle and top peaks above 3 times the local median are real notes: 54–94% on the grid in piano-120.
  - The bass band is too narrow for the flux at 2048 samples (about 5 bins), so its peaks are high everywhere.
- **What the clean fit does:** it removes the dilution. Rhythmic goes from 86.4% to 93.9%. On the moments weighed equally (each
  file left out of the tuning, in turn), rhythmic goes from 85.5% to 94.2% and not rhythmic from 94.4% to 91.7%.
- **The scale:** a scale 0.05 wide scores 93.5% but turns the bar on and off abruptly, so the width stays at 0.15.

**Alternatives considered**:
- **The clean starts for the reading too** (`nobass-r3`).
  - Piano-120's meter falls from 100% to 0%. Its beat divided in 3 was read through the noise: random starts at 1/3 and 2/3 of the
    beat fed the triplet cue (66 "figures", their thirds spread evenly over ±60 ms; 18 real ones remain).
  - With clean starts, the swung grid at 0.63 wins. The chance correction charges the dense triplet grid about 0.73 more per start,
    including the heavy bass starts on the beat; at 120, the sixths 83 ms apart cover 80% of the beat.
  - Dropping 16ths and sixths under 100 ms and raising `TRIPLET_FIGURE` to 3 brings the meter back. But 2.5 loses piano-120 again,
    4 breaks invention and sonata, poly1's meter falls to 88.8%, and tempo drops to 91.2% overall (Thunderer 91% → 86%).
  - Rejected.
- **The added starts at half weight, or confirmed by a rise of the notes:** both also lose piano-120's meter.
- **No bass flux starts and the old scale:** free time then reads rhythmic (female-voice 0%), because the noise had been lowering
  every fit.
