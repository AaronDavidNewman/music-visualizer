# Contract: Key area and quality (feature 049)

## Request (POST /jobs, multipart form)

| Field | New | Rule |
|---|---|---|
| `key_half_life` | yes | Optional; a number of seconds, a whole number from 1 to 60. Default 16. Checked for **every** image type before the file is read; a bad value gives **400** `{"detail": "The key half-life must be a whole number of seconds from 1 to 60."}` and nothing is rendered. Accepted forms are those of `half_life` (a decimal string; `"16"` and `"16.0"` are the same). |

Every other field is unchanged.

## Response

Every job answer gains `"key_half_life": <float>` (the value used, the default when not sent), for every image type, next to `"half_life"`.

## Picture (`energy-graphs`)

- 600 × 400 (another size scales and centres), background `(32, 32, 32)`, title "Recent notes".
- The keyboard of feature 048 (84 boxes, two rows of 42), smaller and higher; its colours come from the same `ColorLevels` as before.
- At the bottom, centred: heading "Key" over 12 boxes C … B (black-key pitches 75% height), each labelled with its pitch name; heading "Quality" over 2 boxes labelled "major" and "minor".
- Key box colour: colormap at `votes / leading votes`; quality box colour: colormap at `min(total / (0.15 × leading votes), 1)`; no votes: the first colour.
- No box covers another box's top.

## Python (backend/app/services)

```python
# key_area.py
check_key_half_life(value: object) -> float
pitch_amounts(amounts: ArrayLike) -> PitchAmounts                    # (starts, 84) -> (starts, 12)
key_points(pitch: ArrayLike) -> KeyPoints                            # (starts, 12) -> (starts, 12)
vote_keys(times: ArrayLike, pitch: ArrayLike, half_life: float) -> tuple[KeyVotes, LeadingKeys, QualityVotes]  # per start
frame_votes(times, votes, moments, half_life) -> KeyVotes             # (frames, 12)
frame_quality(times, quality, moments, half_life) -> QualityVotes     # (frames, 2)
frame_leaders(times, leaders, moments) -> LeadingKeys                 # (frames,)
key_levels(votes: ArrayLike) -> KeyLevels                             # (frames, 12)
quality_levels(quality, votes, leaders) -> QualityLevels              # (frames, 2)
key_area_data(times, amounts, moments, half_life) -> KeyAreaData

# recent_notes.py
recent_note_data(values, left, right, sample_rate, frame_rate, frames, half_life, key_half_life=DEFAULT_KEY_HALF_LIFE) -> RecentNoteData  # .key: KeyAreaData
```

Errors: every function refuses malformed input with `ValueError` (shapes, negative or non-finite numbers, decreasing times, a half-life outside its range).
