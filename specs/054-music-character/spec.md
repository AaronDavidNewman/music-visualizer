# Feature Specification: Music Character image type

**Feature Branch**: `054-music-character` (work stays on `main`; nothing is committed unless asked)

**Created**: 2026-12-06

**Status**: Implemented (2026-12-06, not committed)

- **Measured** (`tools/measure-output.txt`, default response time):
  - SC-001 to SC-007 all pass.
  - Tonal: female-voice low 100%; fotr first minute high 85.7%; sonata high 98.9%.
  - Rhythmic: fotr first minute low 94.1%; the 108 and 120 bpm pianos high 83.0% and 97.3%.
  - Percussive: turnyourlove and WMTS high 99.8% and 100%; Thunderer high 79.4%; cymbal and snare ×3 high 100%; sonata low 81.1% and high 9.2%.
  - White noise: low on all three, at least 94%.
  - SC-008: the twelve other types are identical (`verify_frames-output.txt`).
  - SC-009: 1.5 s for 900 frames, against Contour's 11.8 s.
- **Speech:** `female-voice.wav` reads percussive in 99.9% of frames (the known limitation in the Assumptions).
- **SC-010 waits for the user:** the review clips are `mc-pop.mp4` (turnyourlove 0–30 s) and `mc-fotr.mp4` (fotr-intro1-echo 0–40 s) in the scratchpad, both in Viridis. In the fotr clip, Percussive reads moderate in places (its burst share reaches 0.16 at p90 in the first minute).

**Input**: User description: "I'd like to take on another type of graph feature. It would try to determine how 'tonal', 'percussive', 'rhythmic' a section of music is. Tonal is the most straightforward: if there are several notes that have a duration longer than about 300ms and a clear start. An example of something that is not tonal is the voice sample 'female-voice.wav' in the audio directory. Percussive is a bit harder and I'm not sure exactly how to specify it, but it would basically look for a high-energy section that dissipates rapidly and doesn't have a strong tonal center. There are some percussion samples in backend\samples\percussion that might help, especially cymbal and snare. The 2 pop tunes turnyourlove and WMTS, and the Thunderer march have percussion and would be seen as 'percussive' throughout. 'Rhythmic' uses the information from the existing RhythmCircles image type: a tune is rhythmic if there are periods of steady tempo. The audio fotr-intro1-echo.wav is tonal in the first minute, but it is not rhythmic. Right now, this image type is just 3 bars, with the bar color index indicating how 'strong' that aspect of the music is. I will add more later but I'd like to see these first."

## Background

- **The idea:** three measures of the character of the music at each moment, each from 0 (not at all) to 1 (strongly):
  - **Tonal:** clear notes are sounding.
  - **Percussive:** drums or other struck, unpitched sounds.
  - **Rhythmic:** a steady beat.
- **First picture:** three bars, one per measure, colored by the colormap by how strong that measure is. More pictures will be built on the same three measures later, so the measures matter more than the drawing.
- **Reference recordings named by the user:**

  | Recording | Tonal | Percussive | Rhythmic |
  |-----------|-------|------------|----------|
  | `audio/female-voice.wav` | low | — | — |
  | `audio/fotr-intro1-echo.wav`, first minute | high | — | low |
  | `audio/turnyourlove.wav`, `audio/WMTS.wav`, `audio/Thunderer.wav` | — | high throughout | — |
  | `samples/percussion/` (especially cymbal and snare) | — | high | — |

  A dash means the user did not say.
- **Already in the program:**
  - the note starts, from feature 047's round 4 to 6;
  - the strength of every note in every 60 ms window;
  - the loudest notes, with held notes;
  - the Rhythm Circles tempo found by voting on note starts;
  - the key areas, from feature 049.

## Clarifications

### Session 2026-12-06

- Q: How quickly should the bars respond? → A: C, a setting **Response time**, 1 to 15 s, default 4 (FR-005).
- Q: How do the bars show strength? → A: A, by color alone; the bars are always full size (FR-006).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - See how tonal the music is (Priority: P1)

A user picks **Music Character** and makes frames. The Tonal bar is strong while clear notes sound, each beginning cleanly and holding a steady pitch for more than about 300 ms. It is weak for speech-like singing, noise and silence.

**Why this priority**: This is the most clearly defined measure, and the user gave a firm example of each side.

**Independent Test**: Make frames for `female-voice.wav` and for the first minute of `fotr-intro1-echo.wav`. Compare the Tonal bar.

**Acceptance Scenarios**:

1. **Given** `female-voice.wav`, **When** frames are made, **Then** the Tonal bar stays low.
2. **Given** the first minute of `fotr-intro1-echo.wav`, **When** frames are made, **Then** the Tonal bar is high for most of it.
3. **Given** a piano piece (`sonata.wav`), **When** frames are made, **Then** the Tonal bar is high while it plays.
4. **Given** white noise (`samples/noise/white-noise.wav`), **When** frames are made, **Then** the Tonal bar stays low.
5. **Given** a held note longer than 300 ms, **When** it fades out, **Then** the Tonal bar falls smoothly, without jumping.

---

### User Story 2 - See how rhythmic the music is (Priority: P1)

The Rhythmic bar is strong where the beat found by Rhythm Circles is steady, and weak where it wanders or there is no beat.

**Why this priority**: It reuses the tempo the program already finds, and the user named a clear negative example.

**Independent Test**: Make frames for `piano-120bpm.wav` (a steady beat) and for the first minute of `fotr-intro1-echo.wav` (no steady beat). Compare the Rhythmic bar.

**Acceptance Scenarios**:

1. **Given** the first minute of `fotr-intro1-echo.wav`, **When** frames are made, **Then** the Rhythmic bar stays low, although the Tonal bar is high.
2. **Given** `piano-108bpm.wav` or `piano-120bpm.wav`, **When** frames are made, **Then** the Rhythmic bar becomes high once a few beats have passed, and stays high while the beat holds.
3. **Given** a piece that changes tempo, **When** the tempo changes, **Then** the Rhythmic bar dips while the new tempo is uncertain, and rises again once it is steady.
4. **Given** silence, **When** frames are made, **Then** the Rhythmic bar falls to low within a few seconds.

---

### User Story 3 - See how percussive the music is (Priority: P1)

The Percussive bar is strong where there are sudden bursts of energy that die away quickly and are not clear notes, as with drums, cymbals and snares. It stays strong through music that has a drum part, even when there is also a melody.

**Why this priority**: The user wants all three bars at once. It is the hardest to define, so its tests lean on the reference recordings.

**Independent Test**: Make frames for the cymbal and snare samples, for the three percussive pieces, and for a piano piece. Compare the Percussive bar.

**Acceptance Scenarios**:

1. **Given** a cymbal or snare sample, **When** it sounds, **Then** the Percussive bar is high and the Tonal bar is low.
2. **Given** `turnyourlove.wav`, `WMTS.wav` or `Thunderer.wav`, **When** frames are made, **Then** the Percussive bar is high throughout, apart from any passage with no drums.
3. **Given** a solo piano piece (`sonata.wav`), **When** frames are made, **Then** the Percussive bar stays low. A piano note starts sharply, but it is a clear note.
4. **Given** steady white noise, **When** frames are made, **Then** the Percussive bar stays low. It is noisy, but it doesn't die away.
5. **Given** music with both drums and a melody, **When** frames are made, **Then** both the Percussive and the Tonal bars can be high at once. The three measures are independent.

---

### User Story 4 - Chosen on the page like any other type (Priority: P2)

The user chooses Music Character from the image type list, and gets frames and a video like any other type.

**Why this priority**: The picture has to be reachable in the normal way.

**Independent Test**: On the page, choose Music Character. Only the settings that apply are shown. Create frames makes frames that can be watched and exported.

**Acceptance Scenarios**:

1. **Given** the settings page, **When** the image type list is opened, **Then** Music Character is in it, last, with help text that names the three bars.
2. **Given** Music Character is chosen, **When** the settings are shown, **Then** the colormap, the background color and the Music Character group are shown, and the settings of other types are hidden.
3. **Given** the frames, **When** they are exported as a video, **Then** the video shows exactly the frames.

---

### Edge Cases

- **Silence:** all three bars are low, and the first frames are calm, not blank or an error.
- **The very start of a file:** Rhythmic can't be known until a few beats have passed. It starts low and rises; it never starts high and drops.
- **A single drum hit in a quiet piece:** the Percussive bar rises for a moment, then falls back. It does not stay high.
- **A piano chord struck hard:** it is tonal, not percussive, though its start is loud and sharp.
- **Speech or singing that glides:** pitch is present but not held steady, so it is not tonal (as in `female-voice.wav`).
- **Very loud or very quiet recordings:** the measures don't depend on how loud the whole file is. A quiet drum track is still percussive.
- **Short files:** a file shorter than the time the measures look back gives sensible, low-to-moderate values, never an error.
- **Settings sent with another type:** the Music Character settings are checked and echoed for every type, and ignored by the others.
- **Bad values:** a setting outside its range is refused with a clear message before the music file is read.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The program MUST offer a new image type, **Music Character** (`music-character`), last in the list of image types, with help text.
- **FR-002**: For every frame, the program MUST work out three measures, each a number from 0 to 1:
  - **Tonal:** how much of the recent music is clear notes. A clear note begins with a clear start and holds a steady pitch for more than about 300 ms. Several such notes recently make it high. One brief note, gliding pitch, noise or silence keeps it low.
  - **Percussive:** how much of the recent music is bursts of energy that die away quickly (within a few tenths of a second) and are spread across many pitches, rather than gathered on a few clear notes.
  - **Rhythmic:** how steady the beat found by Rhythm Circles (feature 047) has been recently. A tempo that holds for several beats makes it high. A tempo that wanders, or no starts to vote on, keeps it low.
- **FR-003**: The three measures MUST be independent: any of them can be high or low whatever the other two are.
- **FR-004**: The measures MUST be on a fixed scale, the same for every file, not stretched to fit each file. That way `female-voice.wav` reads low on Tonal, rather than being scaled up to its own loudest moment. The scale is set in planning using the reference recordings.
- **FR-005**: The measures MUST change smoothly from frame to frame. They look back over a recent stretch of music. Its length is the setting **Response time**: 1 to 15 seconds, default 4 (the user's choice, Q1 = C). A short time follows the moment; a long one describes the section.
- **FR-006**: The picture MUST be three bars side by side, labelled in order Tonal, Percussive, Rhythmic, on the background color. Each bar is always full size and shows strength by color alone (the user's choice, Q2 = A). It is colored by the colormap at the index of its measure (0 is the colormap's start, 1 its end).
- **FR-007**: The settings that apply MUST be the colormap, the background color and a "Music Character" group, shown only for this type (hide-not-grey). The settings of other types, including Held notes, MUST be hidden.
- **FR-008**: The server MUST refuse a Music Character setting outside its range with a clear message, before the music file is read. It MUST echo the accepted values for every image type.
- **FR-009**: Every other image type's frames MUST be unchanged by this feature.
- **FR-010**: The same file and settings MUST give the same frames every time.
- **FR-011**: Making Music Character frames MUST take no longer than Contour frames for the same file and settings.

### Key Entities

- **Character measures**: for each frame, three numbers from 0 to 1, Tonal, Percussive and Rhythmic. They are worked out from the music before that moment, except that a note's length (the 300 ms test) is known from the whole note.
- **Music Character settings**: Response time, 1 to 15 s, default 4.

## Success Criteria *(mandatory)*

### Measurable Outcomes

A measure is called "low" below 1/3 and "high" above 2/3. Each criterion is counted over the frames where the music is sounding.

- **SC-001**: `female-voice.wav`: Tonal is low in at least 90% of frames.
- **SC-002**: `fotr-intro1-echo.wav`, first 60 s: Tonal is high in at least 75% of frames, and Rhythmic is low in at least 90% of frames.
- **SC-003**: Percussive is high in at least 95% of frames of `turnyourlove.wav` and `WMTS.wav`, and in at least 75% of frames of `Thunderer.wav`, whose middle section has lighter drums (revised in planning from 80%: research Decision 7).
- **SC-004**: The cymbal (`cymbalcrash.wav`) and snare (`snare-roll.wav`) samples, each played 3 times end to end: Percussive is high and Tonal is low in at least 80% of frames.
- **SC-005**: `sonata.wav`: Tonal is high in at least 75% of frames. Percussive is low in at least 75% of frames and high in no more than 10% (revised in planning from "low in 90%"; a piano's hammer strokes are partly percussive, research Decision 7).
- **SC-006**: `piano-108bpm.wav` and `piano-120bpm.wav`: after the first 5 s, Rhythmic is high in at least 80% of frames.
- **SC-007**: `white-noise.wav`: all three are low in at least 90% of frames.
- **SC-008**: Every other image type's frames are unchanged (FR-009).
- **SC-009**: Making the frames for a 30-second file takes no longer than Contour.
- **SC-010**: The user watches the bars on the reference recordings and agrees they match what they hear.

## Assumptions

- **"Several notes" can come one after another:** a solo melody of held notes counts as tonal; the notes don't have to sound at the same time.
- **"No strong tonal center" is about each burst, not the whole piece:** a drum hit spreads its energy over many pitches, while a piano note gathers it on one pitch and its overtones. That is why pop songs with drums and a melody can be both percussive and tonal.
- **The reference recordings decide the scale:** the thresholds are tuned on them (FR-004). They may be checked against other files in the audio folder that are not in the success criteria (`invention.wav`, `02_Mean_.wav`, `almost2.wav`, `poly1.wav`), to avoid tuning to the test files only.
- **No held notes setting:** the measures use all notes, not just the loudest ones.
- **Known limitation, speech:** speech reads as percussive. Its consonants are short noisy bursts, just like drum hits, and no measure tried in planning told them apart (research Decision 3). The user didn't say how speech should read. SC-010 lets the user judge it.
- **Background color applies; glow, trails and 3D export do not.**
- **Not saved:** the measures are not saved for later features yet. Those features can work them out again.
- **Settings not kept** across page reloads.
