# Contract: Music Character

## API (`POST /jobs`)

- **`image_type=music-character`:** a new value, last in the list.
- **New form field `music_character_response`:**
  - optional, default 4;
  - a whole number of seconds from 1 to 15;
  - checked for every image type, before the file is read;
  - an invalid value gives 400 with "The Music Character response time must be a whole number of seconds from 1 to 15.";
  - the response echoes `"music_character_response": <number>` for every image type.
- **Unknown image type:** the message lists the thirteen types, ending "..., ripples, membrane, music-character."
- **Frames:** the PNG frames and `render.json` as for every type. No 3D export.

## Module `backend/app/services/music_character.py`

```text
check_response_time(value: object) -> float
held_energy(windows: NoteStrengths) -> HeldEnergy                         # (windows, 2)
power_spectra(left: RawSamples, right: RawSamples, sample_rate: float) -> tuple[PowerSpectra, HopTimes]
percussive_mask(spectra: PowerSpectra) -> PercussiveMask
burst_energy(spectra: PowerSpectra, mask: PercussiveMask, times: HopTimes, windows: int) -> BurstEnergy
beat_fit(starts: StartTimes, windows: int, response: float) -> BeatFit
character_shares(held: HeldEnergy, bursts: BurstEnergy, fit: BeatFit, response: float) -> CharacterShares
character_levels(shares: CharacterShares) -> CharacterLevels             # the fixed scales
frame_levels(levels: CharacterLevels, frame_rate: float, frames: int) -> CharacterLevels
music_character_data(windows: NoteStrengths, left: RawSamples, right: RawSamples, sample_rate: float,
                     frame_rate: float, frames: int, response: float) -> MusicCharacterData
draw_bars(levels: CharacterLevels row (3,), colors: ColorTable, base: Pictures) -> Pictures   # base: the background and labels, made once
write_music_character_frames(data: MusicCharacterData, colormap: str, directory: Path, width: int, height: int,
                             background: BackgroundColor = None) -> None
```

- **Window `k`** stands for the time `(k + 1) × 0.06` s.
- **Frame `f`** is sampled at `(f + 0.5) / frame_rate`, linearly interpolated and held at the ends.
- **Silence:** a window with no energy gives shares of 0, never NaN.
- **Short files:** fewer starts than `MIN_STARTS` give a fit of 0; a file shorter than one spectrum gives no hops and shares of 0.

## `frame_rendering.write_frames`

- **New keyword:** `music_character: MusicCharacterData | None = None`.
- **For `music-character`:** the keyword is required (a `ValueError` if it is missing), and its frame count must equal the number of frames.
- **The other types** ignore it.

## UI

- **The type:** "Music Character", last in the image type list. Help: "Three bars for how tonal, percussive and rhythmic the music is right now, each colored by the colormap from its start (not at all) to its end (strongly)."
- **The group:** "Music Character", shown only for this type (hide-not-grey), with one slider:
  - **Response time:** 1–15 s, step 1, default 4, shown as "4 s".
  - **Help:** "How many seconds of music the bars look back over. Short follows each moment; long describes the section."
- **Also shown:** the colormap, the background color, the frame rate and the shared file settings. Held notes and the other types' groups are hidden.
- **Result:** after the frames are made, a line "Response time: 4 s" when the type is Music Character.
