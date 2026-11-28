# Contracts: Recent Notes Histogram (feature 048)

## 1. Job request and response (`POST /api/jobs`)

- New optional form field **`half_life`**:
  - It must be a number from 0.25 to 10 in steps of 0.25. If it is not sent, it is 2.5.
  - Anything else is refused with **400** and `"The decay half-life must be a number of seconds from 0.25 to 10 in steps of 0.25."`, before the audio file is read, for every image type.
- The response gains **`half_life`** (a number) for every image type, the value used.
- Nothing else in the request or the response changes. `decay_rate` keeps its meaning and ranges for Decay, Decay Exp, Chromatic Decay and Chromatic Wireframe.

## 2. `note_onsets` (additions; Rhythm Circles unchanged byte for byte)

```python
def note_rises(values: ArrayLike, spans: ArrayLike = ()) -> NoteRises            # (windows, 84)
def onset_rises(values: ArrayLike, spans: ArrayLike = ()) -> OnsetRises          # == note_rises(values, spans).sum(axis=1)
def start_moments(values: ArrayLike, left: ArrayLike, right: ArrayLike, sample_rate: float
                  ) -> tuple[StartTimes, StartWindows, StartOwners, TrillSpans]
def onset_starts(values, left, right, sample_rate) -> StartTimes                 # == start_moments(...)[0]
```

- `start_moments`:
  - `times` is what `onset_starts` returned before this feature.
  - `windows[k]` is the window of the k-th pick of `pick_onsets`.
  - `owners[k]` is the index in `times` of the start that pick became.
  - `owners` is non-decreasing, and every index of `times` appears in it.
- `refine_starts` keeps its signature and result. It shares a private `_refine` with `start_moments`.

## 3. `recent_notes` (new pure module, numbers only)

```python
def check_half_life(value: object) -> float
def start_amounts(values: ArrayLike, rises: ArrayLike, windows: ArrayLike, owners: ArrayLike, starts: int) -> StartAmounts   # (starts, 84)
def note_values(times: ArrayLike, amounts: ArrayLike, moments: ArrayLike, half_life: float) -> RecentValues             # (frames, 84)
def window_energy(values: ArrayLike) -> WindowEnergy                                                                     # (windows,)
def section_bounds(energy: ArrayLike) -> StartTimes                                                                      # boundary seconds
def frame_sections(bounds: ArrayLike, moments: ArrayLike) -> SectionIndex                                                # (frames,)
def peak_reference(recent: ArrayLike, sections: ArrayLike, frame_rate: float) -> PeakReference                           # (frames,)
def color_levels(recent: ArrayLike, reference: ArrayLike) -> ColorLevels                                                 # (frames, 84)
def recent_note_data(values: ArrayLike, left: ArrayLike, right: ArrayLike, sample_rate: float,
                     frame_rate: float, frames: int, half_life: float) -> RecentNoteData
```

Behaviour that the tests pin:

- `start_amounts`: a note takes part when its rise in the window is above 0 and at least `FOLLOW_SHARE` × the largest rise in the window. Its amount is `quasi_db(values)[window, note]`, using the peak of the whole file. The amounts of picks that share an owner are added.
- `note_values`:
  - One start of amount `a` at time `s` gives `a` at `m = s`, `a/2` at `m = s + half_life`, and 0 before `s`.
  - Starts add linearly.
  - Notes are independent: a column with no amounts is all 0.
- `section_bounds`: a single step of the window energy by a factor of 4 or more (≥ 12 dB), with at least `MIN_SECTION` either side, gives one boundary within 0.5 s of the step. A constant energy gives none. No two boundaries are closer than `MIN_SECTION`, and none is less than `MIN_SECTION` from either end.
- `peak_reference`:
  - In the loudest section it is the file peak.
  - In every section it lies between the section peak and the file peak, apart from the 1 s ramps.
  - Between two consecutive frames it changes by no more than the ramp allows.
  - It is above 0 even if every value is 0.
- `color_levels` is in 0..1 and is 0 where the value is 0.
- Sections and the reference do not depend on the frame rate, except for sampling.

## 4. `energy_graphs.write_energy_frames`

```python
def write_energy_frames(data: RecentNoteData, colormap: str, directory: Path, width: int, height: int) -> None
```

- One PNG per frame, `frame_000000.png` and up, 600 × 400 by default.
- Every frame has the same bars at the same pixels:
  - 84 boxes in 2 rows of 42: the front row is A1 to D5 and the back row D#5 to G#8, both low to high from left to right.
  - All bars have the same width and depth.
  - Black keys are 75% of the white-key height.
  - The back row is drawn first, and every top face is visible.
- The top face of a bar has the colormap colour at `round(level × 255)`. Its front face is 0.8 and its side 0.6 of that colour.
- The background is `(32, 32, 32)`, with the title "Recent notes" and the octave labels at every A.
- Two frames differ only in the colours of the bars (SC-001).

## 5. Frontend

- A new **Energy graphs** group holds one control, **Decay half-life** (`id="half-life"`):
  - a slider from 0.25 to 10, step 0.25, default 2.5;
  - the value shown in seconds;
  - an info popover.
- The group is shown only for Energy graphs. The Data smoothing group stays hidden for it.
- `api.ts` sends `half_life`. `validation.ts` has `HALF_LIFE_RANGE`, `DEFAULT_HALF_LIFE` and `validateHalfLife`, with the backend's message.
- The Energy graphs help text describes the new picture, and `isEnergyType`'s comment is updated.
