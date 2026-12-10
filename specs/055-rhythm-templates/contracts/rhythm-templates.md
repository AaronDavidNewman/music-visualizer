# Contract: Tempo by rhythm templates

## API (`POST /jobs`)

- **`vote_limit`**: still accepted as an optional form field and **ignored**: any value, valid or not, gives no error. It is no longer
  checked and no longer echoed (`"vote_limit"` disappears from the response).
- **`music_character_response`**: unchanged (1-15, default 4, checked for every type, echoed).
- **`image_type=rhythm-circles`**: the same frames and `render.json`. The rings now turn as described below.
- **`image_type=music-character`**: the same frames. The Rhythmic bar comes from the reading.
- **Every other type**: unchanged, pixel for pixel (FR-013).

## Module `backend/app/services/voice_starts.py` (new)

```text
band_flux(left: RawSamples, right: RawSamples, sample_rate: float) -> tuple[BandFlux, FluxTimes]   # (flux_frames, 4), (flux_frames,)
flux_peaks(flux: BandFlux column (flux_frames,), times: FluxTimes) -> tuple[StartTimes, StartAccents-like strengths (peaks,)]
added_starts(found: StartTimes, peaks: StartTimes, strengths: (peaks,), spans: list[tuple[float, float]]) -> tuple[StartTimes, (added,)]
voice_starts(windows: NoteStrengths, left: RawSamples, right: RawSamples, sample_rate: float) -> VoiceStarts
```

- `voice_starts` makes:
  - the trills (`trills.find_trills`, once);
  - the note rises (`note_onsets.note_rises`);
  - per voice, the band's rise starts (`note_onsets.pick_onsets`, `band_notes`, `_refine`), as the prototype's step 2;
  - the flux starts (step 4);
  - the repeats.
- `note_onsets` is not changed (FR-013).
- **Silence:** no starts in any voice gives empty arrays, never an error.
- **Determinism:** the same input always gives the same starts.

## Module `backend/app/services/rhythm_templates.py` (new)

```text
template_scores(starts: VoiceStarts, rises: NoteRises, end: float) -> tuple[Moments, TemplateScores, TemplatePhases, MomentFlags]
best_path(scores: TemplateScores) -> Indices                                    # Viterbi with the change costs
place_downbeats(moments, path, phases, active) -> DownbeatTimes                 # research Decision 3
rhythm_reading(windows: NoteStrengths, left: RawSamples, right: RawSamples, sample_rate: float) -> RhythmReading
rhythmic_fit(reading: RhythmReading, windows: int, response: float) -> BeatFit  # median over 2 x response either side, at the windows
HYPOTHESES: list[tuple[float, int, float | None, int]]                           # (tempo, meter, swing, bar), 1272 of them
```

- **Moments** are `0, 0.5, …` up to the time of the last window, `windows × 0.06` s.
- **Window `k`** of `rhythmic_fit` stands for `(k + 1) × 0.06` s, interpolated from the moments and held at the ends.
- **No starts at all:**
  - every fit is 0, every moment inactive and there are no downbeats;
  - the tempos are the path's (a constant hypothesis), and Rhythm Circles uses its defaults.
- **Numbers:** the same scores as `docs/tools/templates4.py` to rounding (checked by a test on a short synthetic file against values
  frozen from the prototype, and by the scorer on the reference set).

## Module `backend/app/services/rhythm_circles.py` (changed)

```text
tempo_series(reading: RhythmReading) -> tuple[PeakTimes-like event times (events,), CircleSeries (events, 2)]
bar_series(downbeats: DownbeatTimes) -> tuple[event times (events,), CircleSeries (events, 2)]
rhythm_angles(peaks: LocalPeaks, frame_rate: float, frames: int, windows: NoteStrengths, left: RawSamples, right: RawSamples) -> RhythmData
```

- **`vote_limit` parameter:** removed from `rhythm_angles`.
- **Columns of `CircleAngles` `(frames, 6)`:** tempo, its rate, bar, its rate, local peak, its rate.
- **Tempo pair:**
  - the events are the active moments from the first one on, with the path's tempo and `(T[i] − T[i−1]) / 0.5`;
  - defaults `TEMPO_DEFAULTS` before the first.
- **Bar pair:**
  - the events are time 0 (when the first downbeat is after 0) and each downbeat, with speed `60 / gap` and the change in speed per
    second;
  - the first event's speed makes the angle reach a whole number of turns at the first downbeat;
  - no downbeats: `BAR_DEFAULTS`.
- **Bar angle:** at every downbeat it is a whole number of turns, to rounding (SC-009).

## Module `backend/app/services/music_character.py` (changed)

- **`beat_fit`:** removed. `music_character_data` calls `rhythm_templates.rhythm_reading` and `rhythmic_fit(reading, windows, response)`.
- **`RHYTHMIC_SCALE`:** = `(0.40, 0.55)`; revision 1: `(0.52, 0.67)`, and `rhythmic_fit` takes the reading's `clean_fits` (the path's
  hypotheses scored with `voice_starts.start_sets`' clean starts; research Decision 9).
- **Tonal and Percussive:** unchanged, frame for frame (FR-012).

## Module `backend/app/services/tempo_votes.py`

- Removed, with its tests and its aliases (research Decision 7).

## Scorer `docs/tools/score_rhythm.py`

- **New method `product`:** it calls `rhythm_templates.rhythm_reading` and `rhythmic_fit(…, response=4)`, and returns tempo, meter, bar
  and rhythmic per window.
- **Method `current`:** it scored the voting, so it is removed together with `average` and `music-character`. The baseline file keeps
  their last numbers.

## Page

- **Vote limit:** its slider, validation, help text, result line and the "Rhythm Circles" settings group are removed.
- **Rhythm Circles:** still shows Local peaks (Minimum distance) and the colormap.
- **Help:**
  - the Rhythm Circles text describes the tempo pair, the bar circle and the peak pair;
  - the Music Character Rhythmic text describes the reading's fit over twice the Response time.
