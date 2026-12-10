# Data model: Tempo by rhythm templates

## Settings

| Setting | Change |
|---|---|
| Vote limit (`vote_limit`, Rhythm Circles) | **Removed** from the page, the validation, the help and the result echo. The router still accepts the form field and ignores it (research Decision 6). |
| Response time (`music_character_response`, 1-15 s, default 4) | Unchanged range. It now also sets the Rhythmic stretch: the median over `2 × Response time` either side. |
| Minimum distance (Local peaks) | Unchanged; still used by Rhythm Circles' two peak circles. |

## Data

### VoiceStarts (new, `voice_starts.py`)

The starts of the three voices of a file. A frozen dataclass with one `Voice` for each of `bass`, `middle` and `top`.

| Field | Alias | Shape | Meaning |
|---|---|---|---|
| `times` | `StartTimes` | `(starts,)` | seconds, strictly increasing: the voice's starts (rise starts and added flux starts) |
| `accents` | `StartAccents` (new) | `(starts,)` | how strongly each start begins: `sqrt(clip(rise / the voice's median rise, 0, 4))`, or the same of the flux strength for an added start; 0 to 2 |
| `repeats` | `StartRepeats` (new) | `(starts,)` bool | true when the start's note appeared in the same voice within 2.5 s (never for an added start) |
| `notes` | `StartNotes` (new) | `(starts,)` int | the analysis column (0 = A1) of the start's note, or −1 when none rose |

### Flux (inside `voice_starts.py`)

| Array | Alias | Shape | Meaning |
|---|---|---|---|
| band flux | `BandFlux` (new) | `(flux_frames, 4)` | the log-compressed spectral rise of the mix per flux frame (2048 samples every 256), summed over each band: all 30-8000 Hz, bass 52-155, middle 155-605, top 605-8000 Hz |
| flux times | `FluxTimes` (new) | `(flux_frames,)` | seconds: the middle of each flux frame |

### RhythmReading (new, `rhythm_templates.py`)

The reading of a whole file at moments every 0.5 s. A frozen dataclass.

| Field | Alias | Shape | Meaning |
|---|---|---|---|
| `moments` | `Moments` | `(moments,)` | seconds: `0, 0.5, 1, …` to the end of the windows |
| `tempos` | `ReadingTempos` (new) | `(moments,)` | beats per minute on the path, 60 to 180 |
| `meters` | `ReadingMeters` (new) | `(moments,)` int | the beat divided in 2 or 3 |
| `swings` | `ReadingSwings` (new) | `(moments,)` | where the second eighth falls, as a share of the beat (0.5, 0.58 or 0.63), or 0 in a beat divided in 3 |
| `bars` | `ReadingBars` (new) | `(moments,)` int | beats in a bar, 2, 3 or 4 |
| `fits` | `ReadingFits` (new) | `(moments,)` | the score of the path's hypothesis: the starts' fit on its grid, minus chance and the prior, plus the bar repetition; 0 where no start is within 3 s; typically −0.5 to 2 |
| `active` | `MomentFlags` (new) | `(moments,)` bool | true where a start is within 3 s (the weight is above 0) |
| `downbeats` | `DownbeatTimes` (new) | `(downbeats,)` | seconds, strictly increasing: the downbeats placed from the path (research Decision 3), at least half a bar apart, gaps filled |

### Inside `rhythm_templates.py`

| Array | Alias | Shape | Meaning |
|---|---|---|---|
| scores | `TemplateScores` (new) | `(moments, 1272)` | the score of every hypothesis at every moment (tempo-major, then feel, then bar) |
| phases | `TemplatePhases` (new) | `(moments, 1272, 2)` | the winning phase within the beat (a share of a beat, 0 to 1) and downbeat offset (whole beats) of each score |
| path | `Indices` | `(moments,)` | the chosen hypothesis at each moment |
| repetition | `RepeatContrast` (new) | `(moments, lags)` | the cosine of the note-rise patterns a lag apart, summed over each moment's triangle (lags in 60 ms windows, 0 to 145) |

### Rhythm Circles

- `CircleAngles` `(frames, 6)`: the meaning of the columns changes to:
  1. tempo;
  2. its rate of change;
  3. bar circle;
  4. its rate of change;
  5. local peak;
  6. its rate of change.
- `CircleSeries` gains two makers: `rhythm_circles.tempo_series` `(moments, 2)` and `rhythm_circles.bar_series` `(downbeats, 2)`.
  `vote_series` goes.

### Music Character

- `BeatFit` `(windows,)`: the meaning changes to the median of the reading's fit over `2 × Response time` either side of the window,
  interpolated from the moments (made by `rhythm_templates.rhythmic_fit`; no longer bounded to 0-1 before the shares' clip).
- `CharacterShares` column 2 is that fit, clipped to 0-1.
- `RHYTHMIC_SCALE` becomes `(0.40, 0.55)`.
- Revision 1 (2026-12-09): `RhythmReading` gains `clean_fits` (`ReadingFits` `(moments,)`, the path's hypotheses scored with the clean
  starts); `BeatFit` is the median of `clean_fits`; `RHYTHMIC_SCALE` becomes `(0.52, 0.67)`; `voice_starts` gains `start_sets` (all and
  clean `VoiceStarts`), `CLEAN_VOICES`, `CLEAN_FACTOR` and a `factor` argument to `flux_peaks`; `template_scores` gains `wanted`.

### Removed aliases (only `tempo_votes` used them)

`FitMatrix`, `TempoPoints`, `TempoVotes`, `MeterVotes`, `RankedTempos`, `MeterTempos` and `AveragedTempos`. The implementation greps for
any other user before removing each.

## Constants

### `voice_starts.py`

| Constant | Value | Meaning |
|---|---|---|
| `VOICES` | bass (0, 18), middle (18, 42), top (42, 84) | analysis columns of each register |
| `REPEAT_SECONDS` | 2.5 | a note heard again within this is a repeat |
| `FLUX_FRAME`, `FLUX_HOP` | 2048, 256 | samples |
| `FLUX_GAMMA` | 1000 | log compression |
| `FLUX_BANDS` | all (30, 8000), bass (52, 155), middle (155, 605), top (605, 8000) Hz | the bands of the flux |
| `PEAK_REACH` | 0.05 s | a flux peak is the largest within this either side |
| `LOCAL_REACH` | 1.0 s | the median and the largest are taken within this either side |
| `LOCAL_FACTOR` | 1.5 | a peak is above this × the local median |
| `ADD_RELATIVE` | 0.1 | and at least this share of the local largest |
| `ADD_NEAR` | 0.05 s | a flux peak this close to a start is that start |

### `rhythm_templates.py`

| Constant | Value |
|---|---|
| `VOICE_WEIGHTS` | bass 1.5, middle 1.0, top 0.75 |
| `REPEAT_BONUS` | 1.5 |
| `MERGE` | 0.03 s (pooled starts) |
| `TEMPOS` | `60 × 2^(0.015 k)`, up to 180 (106) |
| `FEELS` | (2, 0.5), (2, 0.58), (2, 0.63), (3, none) |
| `BARS` | 2, 3, 4 |
| `STEP`, `HALF` | 0.5 s, 3.0 s |
| `BEAT`, `SUB`, `SUBSUB`, `OFF` | 2, 1, 0.25, −1 |
| `EMPTY`, `DOWN_BONUS` | 1, 1 |
| `PHASES_PER_SUBSUB` | 4 |
| `TOL` | 0.035 s |
| `PRIOR_CENTER`, `PRIOR` | 110, 0.3 |
| `TRIPLE_COST`, `SWUNG_COST` | 0.15, 0.05 |
| `TRIPLET_FIGURE` | 2.0 |
| `REPEAT_GAIN`, `REPEAT_MAX`, `REPEAT_NEAR` | 1.5, 8.5 s, 0.06 |
| `TEMPO_COST`, `SWITCH_COST`, `METER_COST`, `SWING_COST`, `BAR_COST` | 10, 0.5, 3, 1, 6 |
| `RHYTHMIC_REACH` | 2 (× the Response time, either side) |

### `rhythm_circles.py`

| Constant | Value |
|---|---|
| `TEMPO_DEFAULTS` | (120, 0): the tempo pair before the first active moment |
| `BAR_DEFAULTS` | (30, 0): 120 bpm in 4 is 30 bars a minute |
| `PEAK_DEFAULTS` | (60, 0), unchanged |
| `DOWNBEAT_CLUSTER` | 0.25 bar |
| `DOWNBEAT_MIN_GAP` | 0.5 bar |
| `DOWNBEAT_FILL` | 1.5 bars |
