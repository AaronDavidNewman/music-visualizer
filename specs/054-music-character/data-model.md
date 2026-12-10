# Data model: Music Character

## Settings

### Response time (`music_character_response`)

- **Range:** a whole number of seconds from 1 to 15. Default 4 (the user's Q1 = C).
- **Message:** "The Music Character response time must be a whole number of seconds from 1 to 15."
- **Checked:** for every image type, before the file is read; echoed for every type and used only by `music-character`.
- **Code:** `music_character.check_response_time(value) -> float`, plus `DEFAULT_RESPONSE`, `MIN_RESPONSE`, `MAX_RESPONSE` and `RESPONSE_MESSAGE`.

## Data

### `MusicCharacterData` (frozen dataclass)

- **`levels`:** `CharacterLevels` `(frames, 3)`, float64 from 0 to 1. The columns are Tonal, Percussive and Rhythmic, at the middle of each frame.
- **`frame_count`:** a property, the length of axis 0.
- **Made by:** `music_character_data(windows, left, right, sample_rate, frame_rate, frames, response)`, in the router, only for `music-character`.

## New array aliases (`array_types.py`)

| Alias | Shape | Meaning | Made by |
|-------|-------|---------|---------|
| `HeldEnergy` | `(windows, 2)` | For each 60 ms window: column 0 the energy (sum of squared strengths) of the held notes, column 1 that of all 84 notes; 0 or more, units of `NoteStrengths` squared | `held_energy` |
| `PowerSpectra` | `(bins, hops)` float32 | The power of each short-time spectrum bin from 40 Hz to 16 kHz, at each hop of the mean of the two channels (full scale 1); 0 or more | `power_spectra` |
| `PercussiveMask` | `(bins, hops)` float32 | The share of each bin's power that is percussive, `Pp² / (H² + Pp²)`, from 0 to 1 | `percussive_mask` |
| `HopTimes` | `(hops,)` | The time in seconds of the middle of each hop's spectrum | `power_spectra` |
| `BurstEnergy` | `(windows, 2)` | For each 60 ms window: column 0 the percussive burst energy (above 1.5 × its 1.5 s floor), column 1 all the spectrum's power; 0 or more, full-scale power units | `burst_energy` |
| `BeatFit` | `(windows,)` | How well the starts of the last response time land on the grid of the voted tempo, bias-corrected: 0 (random or too few starts) to 1 (every start on the grid) | `beat_fit` |
| `CharacterShares` | `(windows, 3)` | The raw measures before the scales: the held share, the burst share and the beat fit, each from 0 to 1 | `character_shares` |
| `CharacterLevels` | `(windows, 3)` or `(frames, 3)` | Tonal, Percussive and Rhythmic on the fixed scales, from 0 to 1; one row per window, or per frame once sampled | `character_levels`, `frame_levels` |

Reused: `NoteStrengths` `(windows, 88)`, `RawSamples` `(samples,)`, `StartTimes` `(starts,)`, `ColorTable` `(256, 3)` and `Pictures` `(height, width, 3)`.

## Constants (`music_character.py`)

| Name | Value | Meaning |
|------|-------|---------|
| `NOTES` | 84 | the note columns that are notes |
| `PEAK_SHARE` | 0.1 | a peak is at least this share of its window's strongest note |
| `HELD_WINDOWS` | 5 | a held note stays a peak this many windows (300 ms) |
| `START_RISE` | 1.1 | a held run's first window is at least this times the note two windows before |
| `SPECTRUM_SECONDS` | 2048 / 44100 | the length of a short-time spectrum (46 ms) |
| `HOPS_PER_SPECTRUM` | 4 | the hop is a quarter of the spectrum |
| `LOW_HZ`, `HIGH_HZ` | 40, 16000 | the bins that count |
| `MEDIAN_HOPS`, `MEDIAN_BINS` | 17, 17 | the sizes of the harmonic and percussive median filters |
| `FLOOR_SECONDS` | 1.5 | the span of the percussive level's floor (centred) |
| `FLOOR_FACTOR` | 1.5 | a burst is what is above this times the floor |
| `TEMPO_RESOLUTION` | 0.04 | as Rhythm Circles (`START_RESOLUTION`) |
| `MIN_STARTS` | 4 | fewer starts in the span give a fit of 0 |
| `TONAL_SCALE` | (0.25, 0.60) | held share at level 0 and 1 |
| `PERCUSSIVE_SCALE` | (0.06, 0.108) | burst share at level 0 and 1 |
| `RHYTHMIC_SCALE` | (0.35, 0.65) | beat fit at level 0 and 1 |
| `NAMES` | ("Tonal", "Percussive", "Rhythmic") | the labels, in order |
| `OWN_BACKGROUND` | (0, 0, 0) | the background when the default is chosen |

## Picture layout (Decision 6)

- **Bars:** 3 bars, each 1/5 of the width. The margins and the 2 gaps are each 1/10 of the width (2 × 1/10 + 3 × 1/5 + 2 × 1/10 = 1).
- **Height:** each bar runs from 10% to 85% of the height.
- **Labels:** centred under each bar at 91% of the height, in the default font at 6% of the height (at least 10 px).
- **Ink:** white (255, 255, 255) when the background's luminance (0.2126 R + 0.7152 G + 0.0722 B) / 255 is below 0.5, otherwise black.
- **Fill:** each bar's color is `ColorTable[rint(level × 255)]`.
