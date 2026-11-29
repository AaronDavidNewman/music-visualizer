# Data Model: Key Area and Quality (feature 049)

## New array aliases (`backend/app/services/array_types.py`, each with Shape / Meaning / Made by)

| Alias | Shape | Meaning | Made by |
|---|---|---|---|
| `PitchAmounts` | `(starts, 12)` float64 | The amount each start adds to each pitch name (C = 0 … B = 11): the `StartAmounts` of the 84 notes summed over their octaves (column `c` is pitch `(c + 9) % 12`). 0 or more. | `key_area.pitch_amounts` |
| `KeyPoints` | `(starts, 12)` float64 | The points each start gives each key (tonic C = 0 … B = 11): for each pitch, its amount times `KEY_POINTS[(pitch - key) % 12]`, summed. 0 or more. | `key_area.key_points` |
| `KeyVotes` | `(starts, 12)` or `(frames, 12)` float64 | The vote total of each key just after each start, or at the middle of each frame (faded). 0 or more. | `key_area.vote_keys`, `key_area.frame_votes` |
| `LeadingKeys` | `(starts,)` or `(frames,)` int64 | The leading key (0 = C … 11 = B) just after each start or at each frame; -1 before the first start with any vote. | `key_area.vote_keys`, `key_area.frame_leaders` |
| `QualityVotes` | `(starts, 2)` or `(frames, 2)` float64 | The major (column 0) and minor (column 1) totals of the leading key just after each start or at each frame (faded); reset to 0 when the leader changes. 0 or more. | `key_area.vote_keys`, `key_area.frame_quality` |
| `KeyLevels` | `(frames, 12)` float64 | The place of each key bar in the colormap: votes / leading key's votes, 0 to 1 (all 0 without votes). | `key_area.key_levels` |
| `QualityLevels` | `(frames, 2)` float64 | The place of the major and minor bars in the colormap: `min(total / (QUALITY_SHARE × leading key's votes), 1)`, 0 to 1 (0 without a leader). | `key_area.quality_levels` |

## Records

### `KeyAreaData` (frozen dataclass, `key_area.py`)

| Field | Type | Meaning |
|---|---|---|
| `votes` | `KeyVotes (frames, 12)` | key totals at each frame |
| `leaders` | `LeadingKeys (frames,)` | the leading key at each frame, -1 for none |
| `quality` | `QualityVotes (frames, 2)` | major, minor totals at each frame |
| `key_levels` | `KeyLevels (frames, 12)` | colormap places of the key bars |
| `quality_levels` | `QualityLevels (frames, 2)` | colormap places of the major and minor bars |

`frame_count` property: rows of `key_levels`.

### `RecentNoteData` (changed, `recent_notes.py`)

Gains `key: KeyAreaData` (same frames). `values`, `reference`, `levels` unchanged.

## Setting

| Request field | Type | Range | Default | Message when refused |
|---|---|---|---|---|
| `key_half_life` | number of seconds | 1 to 60, steps of 1 | 16 | "The key half-life must be a whole number of seconds from 1 to 60." |

Parsed for every image type before the file is read (as `half_life`); echoed in the answer as `key_half_life`; only Energy graphs uses it.

## Constants (`key_area.py`)

| Name | Value | Meaning |
|---|---|---|
| `KEYS` | 12 | pitch names, C first |
| `KEY_POINTS` | `(4, 0, 1, 2, 2, 3, 0, 3, 2, 2, 1, 1)` | points by semitones from the key's tonic up to the note |
| `MAJOR_DEGREES` | `(4, 9, 11)` | major third, sixth, seventh |
| `MINOR_DEGREES` | `(3, 8, 10)` | minor third, sixth, seventh |
| `QUALITY_SHARE` | 0.15 | quality bar at the last colour when its total is this share of the leading key's votes |
| `MIN_KEY_HALF_LIFE`, `MAX_KEY_HALF_LIFE`, `KEY_HALF_LIFE_STEP`, `DEFAULT_KEY_HALF_LIFE` | 1, 60, 1, 16 | the setting |

## State over time (per start, in order)

```
fade(keys, quality, to start time)
keys += key_points[start]
leader = argmax(keys) (tie: keep previous if among the best, else lowest from C; none while all 0)
if leader changed: quality = 0
quality += amounts at MAJOR_DEGREES / MINOR_DEGREES above leader
```
Frames sample the state after their last start, faded to their moment.
