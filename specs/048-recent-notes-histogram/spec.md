# Feature Specification: Recent Notes Histogram (Energy graphs revisited)

**Feature Branch**: `048-recent-notes-histogram` (no branch made; work stays on `main` unless the user asks)

**Created**: 2026-11-28

**Status**: Implemented (2026-11-28). With the app's code at the default half-life of 2.5 s, on the nine sample files (`verify_contrast-output.txt`):

- The strongest bar of a typical frame is at 0.68 to 0.84 of the colormap.
- On average 0.5 to 2.9 bars are in the top quarter, and 12 to 28 are lit.
- At 1 s, fewer bars are lit on every file (8 to 20).

SC-003 and SC-004 hold. SC-006 is tested on a synthetic loud and soft file. Every other picture is byte-identical (`tools/verify_frames.py`), and Rhythm Circles' votes are unchanged (`verify_votes.py` output identical). Not yet checked by eye in a browser.

**Input**: User description: "i'd like to revist the histogram (energy graphs, spec 34). I'd like to keep only current/recent note information. Instead of 84 bars, use 3d histogram plot and 2 rows of 42 bars. The bars are fixed height, like piano keys with the notes representing c# and d# a bit shorter than the ones representing c and d (but the same width, just enough to get the idea across). The colors will represent the relative strength of each note, with furthest indexes into the color map the closer to peak energy. We'd like to use decay for these also, so close starts move further along. But these notes just decay over time, the decay isn't added to other notes. Eventually we will use some of this information to establish a key area/mode. The decay rate can be adjustable, we should pick defaults that give a reasonable contrast as the music goes on. We will use the same concept of 'starts' as we use for rhythm circles, and the color will be chosen as 'quasi-amplitude', excepting the accumulation/decay factor."

## Background

The Energy graphs picture (feature 034) is a flat histogram of 84 pairs of bars. Each bar adds up a note's rank points or quasi-decibel values from the start of the file. Because it keeps everything since the start of the file, it soon shows the whole piece rather than the music now playing. This feature replaces that picture with one that shows only the current and recent notes.

## Clarifications

### Session 2026-11-28

- Q: What counts as "peak energy" for the colours? → A: The highest value any note reaches in the whole file (option B). Ideally it is adapted so that soft sections are boosted and still visible: the piece is broken into sections by relative harmonic energy, like the local maximum but on a scale of seconds (FR-008a–c).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - See which notes are sounding now, as a keyboard (Priority: P1)

A user picks the Energy graphs picture and renders a file. The picture is a three-dimensional view of 84 bars in two rows of 42, shaped like piano keys. The bars never change height or position. Each bar's colour shows how strong its note has been recently. A note that just started loudly is near the end of the colormap. A note that has not started for a while fades back to the start.

**Why this priority**: This is the whole picture. Without it there is nothing to see.

**Independent Test**: Render a file with a few clear, separated notes (for example the piano test files). Check two things: every frame shows the same 84 bars in the same places, and a bar takes a colour from the far end of the colormap just after its note starts, then fades back toward the start of the colormap.

**Acceptance Scenarios**:

1. **Given** any file, **When** it is rendered as Energy graphs, **Then** every frame shows 84 bars in two rows of 42. The bars have the same width, and their heights and positions are the same in every frame.
2. **Given** the 84 notes, **When** the bars are drawn, **Then** the five notes of each octave that are black keys on a piano (C#, D#, F#, G#, A#) are visibly shorter than the seven white-key notes.
3. **Given** a single loud note that starts and is not played again, **When** the frames after its start are viewed, **Then** its bar is at or near the end of the colormap right after the start, and it moves steadily toward the start of the colormap as time passes.
4. **Given** a note that has never started, **When** any frame is viewed, **Then** its bar has the first colour of the colormap.

---

### User Story 2 - Repeated notes stand out (Priority: P1)

When a note starts again before its last start has faded, the new start adds to what is left. A note played often in a short time therefore goes further along the colormap than a note played once. Each note fades on its own: its value is lost, not passed to other notes.

**Why this priority**: The user asked for this explicitly ("close starts move further along"). It is what will later make the picture useful for finding the key and mode.

**Independent Test**: Make a file in which one note starts four times in two seconds and another note, equally loud, starts once. Check that after the last start the repeated note's colour is further along the colormap than the single note's. Check also that a note that never started stays at the first colour throughout, even while a neighbouring note fades.

**Acceptance Scenarios**:

1. **Given** two notes of the same loudness, one started once and one started several times close together, **When** the frame after the last start is viewed, **Then** the repeated note's bar is further along the colormap.
2. **Given** a note that is fading, **When** later frames are viewed, **Then** no other note gains anything from it. The value of a note that never started stays at zero.
3. **Given** a long stretch of silence after the music, **When** the frames are viewed, **Then** every bar fades back to the first colour of the colormap.

---

### User Story 3 - Adjust how fast the notes fade (Priority: P2)

The user can set the decay rate for this picture: how quickly a note's value fades after it starts. The default gives good contrast on typical music. A few notes stand out, recent ones fade gradually, and the picture neither goes all bright nor sits mostly dark.

**Why this priority**: The right speed depends on the music. The user asked for it to be adjustable with good defaults, but the picture works without changing it.

**Independent Test**: Render the same file at a slow decay rate and at a fast one. Check that with fast decay fewer bars are lit away from the first colour in a typical frame than with slow decay. Check also that a value outside the allowed range is refused with a clear message.

**Acceptance Scenarios**:

1. **Given** the Energy graphs picture, **When** the user opens the settings, **Then** there is a decay setting for it with a default value and a stated range.
2. **Given** a faster decay setting, **When** a file is rendered, **Then** a note returns to the first colour of the colormap sooner after its last start than with a slower setting.
3. **Given** a value outside the allowed range, **When** the job is submitted, **Then** it is refused with a message that states the allowed range, and nothing is rendered.

---

### Edge Cases

- **Silence at the start**: before the first start, every bar has the first colour of the colormap.
- **One note only**: if a single note has started and nothing else has, that note is at the far end of the colormap and the rest are at the first colour.
- **Very quiet file**: a file with no note louder than the quasi-decibel reference (loudest amplitude of 1 or less, as in feature 034) adds nothing. All bars stay at the first colour.
- **Trills**: within a trill, the trill notes do not start, exactly as in Rhythm Circles (the trill rule of feature 047), so a trill does not light up its notes.
- **Starts closer than a frame**: every start counts, even if two fall within one frame.
- **Notes that start at the same time** (a chord): each note that rose at that start adds its own value.
- **Frame size other than the default**: the layout scales with the picture and stays centred, as the current Energy graphs does.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The Energy graphs picture MUST no longer show the running totals since the start of the file. The two data sets of feature 034 (rank points and quasi-decibel totals), their softmax, and their legend are removed.
- **FR-002**: The picture MUST be a three-dimensional view of 84 bars, one per note, in two rows of 42. The lower 42 notes (A1 to D5) are in one row and the higher 42 (D#5 to G#8) in the other, each row ordered from low to high, left to right.
- **FR-003**: All bars MUST be the same width and the same depth. Every white-key note MUST have one fixed height, and every black-key note (C#, D#, F#, G#, A#) one fixed, visibly shorter height. The heights MUST NOT change from frame to frame.
- **FR-004**: The view MUST let the top of every one of the 84 bars be seen. No bar may hide another bar's top face.
- **FR-005**: Each note MUST keep a value that is zero at the start of the file. At every note start, as found for Rhythm Circles (same starts, same timing, trill notes left out), each note that rose at that start MUST add its quasi-amplitude to its value. Quasi-amplitude is the quasi-decibel value of feature 034: `20 log10(amplitude) / 20 log10(loudest amplitude of any note in the file)`, from 0 to 1, clamped at 0.
- **FR-006**: Between starts, each note's value MUST decay over time at the decay rate, independently of the other notes. Nothing a note loses is given to any other note. A value MUST never go below zero.
- **FR-007**: The decay MUST depend on time in seconds, not on the frame rate. The same file at a different frame rate gives the same value at the same moment.
- **FR-008**: Each bar's colour MUST come from its note's value relative to a peak reference. A value of zero MUST give the first colour of the colormap. A value at or above the reference MUST give the last colour. The reference is based on the highest value any note reaches in the whole file (the user's choice, Clarification 1), adapted so that soft sections are boosted:
  - **FR-008a**: The piece MUST be divided into sections by its overall harmonic energy (the combined strength of the 84 notes), on a scale of seconds. A boundary falls where the energy changes markedly and stays changed. A section is a few seconds long at least, so the reference does not follow single notes or beats.
  - **FR-008b**: In each section, the reference MUST lie between that section's own highest value and the whole file's highest value. Soft sections are therefore boosted, but not all the way: a soft section's strongest notes are still visible well into the colormap, yet do not go as far along it as a loud section's. In the loudest section, the reference is the whole file's highest value.
  - **FR-008c**: The reference MUST change smoothly across a section boundary, over about a second, not jump from one frame to the next.
- **FR-009**: The decay rate MUST be adjustable for this picture with a default value and an allowed range. The default MUST be chosen by measuring the sample audio files so that the picture keeps reasonable contrast (see SC-003). Values outside the range MUST be refused with a message that states the range.
- **FR-010**: The settings page MUST show the decay setting when Energy graphs is chosen, and MUST describe the new picture in its help text. The current help text describes the old totals, so it must be rewritten.
- **FR-011**: The other image types MUST NOT change, including Rhythm Circles' own starts and tempo voting and every other use of a decay rate.
- **FR-012**: The values of every note in every frame MUST be available as data on their own, apart from the drawing, so that later work (key area and mode) can use them.

### Key Entities

- **Note start**: a moment at which notes begin, found as in Rhythm Circles, together with the notes that rose at that moment and how loud each one was.
- **Recent note value**: for each of the 84 notes, a number that rises at each of the note's starts by its quasi-amplitude, then decays over time. One set of 84 per frame.
- **Decay rate**: the setting for how fast a recent note value fades. It is specific to this picture.
- **Section**: a stretch of the piece, a few seconds long or more, with a similar overall harmonic energy (see FR-008a).
- **Peak reference**: the value that maps to the last colour of the colormap in each section. It lies between the section's highest value and the file's highest value (see FR-008b).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In every frame of every rendered file, the 84 bars have the same positions and heights. Two frames differ only in bar colours.
- **SC-002**: For a single isolated start of one note, the bar reaches the last 10% of the colormap within one frame after the start. With no further start, it is back in the first 10% of the colormap within the time that the decay rate implies.
- **SC-003**: At the default decay rate, on the nine sample files of feature 047, during music:
  - the strongest bar of a typical (median) frame is at 0.6 or more of the colormap;
  - frames have, on average, at most 12 bars in the top quarter of the colormap;
  - frames have, on average, between 3 and 30 bars outside the first 10% of the colormap.

  The picture neither goes all bright nor sits all dark. These terms were measured in planning; see research.md.
- **SC-004**: With two decay settings, the faster one shows, on average, fewer bars outside the first 10% of the colormap than the slower one, on every sample file.
- **SC-006**: Take a file with a loud passage and a soft passage at a quarter of its energy (synthetic, or a sample file with clear dynamics). The strongest bar in the soft passage MUST reach at least the middle of the colormap. It MUST still stay further from the last colour than the strongest bar of the loud passage.
- **SC-007**: Between any two consecutive frames, the peak reference changes by no more than what a one-second transition between sections allows. There is no visible flash of all bars at a section boundary.
- **SC-005**: A file renders as Energy graphs in about the same time as the current Energy graphs, and in no more than twice that time.

## Assumptions

- **Replace, don't add**: the new picture replaces the current Energy graphs picture. It keeps the type's name and place in the list, so no new image type is added. The old totals are not kept as an option.
- **Rows**: the lower half of the range (A1 to D5) is the front row and the higher half (D#5 to G#8) is the back row. The back row is raised or set back so that its tops can be seen.
- **Black-key height**: black-key bars are about 75% of the height of white-key bars, enough to show the piano shape and no more, as the user described.
- **Which notes take part in a start**: the notes whose strength rose at that start, using the same rise that finds the starts for Rhythm Circles. A note that is only held through a start does not add anything.
- **Decay shape**: each value loses a fixed share of itself per second (a steady fade, given as a half-life in seconds; the default and range are under "Defaults measured in planning").
- **Starts**: the starts are exactly those of Rhythm Circles, including the trill masking of the fifth round of feature 047, so the two pictures agree on when notes begin.
- **Colormap**: any of the app's colormaps can be used, from its first colour (no recent energy) to its last (peak). The background is a fixed neutral colour that does not clash with the bars.
- **How much soft sections are boosted** (set in planning; see research.md):
  - The reference is the geometric mean of the section's peak and the file's peak.
  - A "peak" is the level that the strongest note of a frame reaches in one frame out of ten (the 90th percentile). The literal single highest value is an outlier that left almost every bar dark.
  - Sections are at least 4 s long. Boundaries are where the energy differs by 6 dB or more between the 2 s before and the 2 s after.
- **Defaults measured in planning**:
  - A note takes part in a start when its rise is at least half of the largest rise at that start.
  - Decay half-life: default 2.5 s, range 0.25 to 10 s in steps of 0.25.
- **Sections are found on the whole file before drawing**, like the local peaks, so the reference at a moment can depend on music a little later in the same section.
- **Key and mode**: finding the key area or mode is out of scope. This feature only keeps the per-note values available for it (FR-012).
- **Other settings**: settings that do not apply to this picture (Note layout, Extra notes, Vote limit, and so on) are accepted and ignored, as now. The Data smoothing group stays hidden for this type.

## Revision 1 (2026-11-28): B-weighting of the note strengths

The user found the colours biased towards the low notes. In Thunderer the tuba was always lit, and the clarinets and flutes above C5 rarely reached the top colours. Measured on Thunderer:

- The low notes really are 2 to 3 times stronger than the high ones in the analysis.
- The "half of the largest rise" rule (Decision 1) makes this worse, because the largest rise at a start is usually a bass note.

The ear is less sensitive to low sounds. A-weighting and B-weighting were measured (research Decision 9), and **the user chose B-weighting** for now: "perception is not the same for everyone", and more samples are wanted before adding further corrections that might overfit.

- **FR-013**: Right after the FFT, before anything reads the note strengths, each of the 88 notes MUST be multiplied by its B-weighting factor (IEC 651; about -10.7 dB at A1, -5 dB at A2, -1.7 dB at A3, -0.2 dB at C5, about 0 dB from A5 to A6 and -0.5 dB at A7). This applies to every image type and measurement that reads the note strengths:
  - the noise floor, the Threshold and the chords;
  - the loudest notes;
  - the note starts of Rhythm Circles and Energy graphs.

  The beat (local peaks) and the trills read the waveform and do not change.

Measured after the change:

- **Rhythm Circles**, at the default vote limit of 40, share of starts within 10% of the target tempo (within 3% in brackets), saved in `verify_votes-b-weighted.txt`:

  | File | Within 10% (3%) |
  |---|---|
  | sonata | 96 (53) |
  | almost2 | 98 (60) |
  | piano-108 | 100 (82) |
  | piano2-108 | 100 (91) |
  | piano-120 | 96 (96) |
  | Thunderer | 100 (97) |
  | WMTS | 85 (78) |
  | turnyourlove | 78 (65) |
  | 02_Mean_ | 45 (45) |

  Before the change these were 97, 97, 100, 100, 90, 100, 92, 88 and 32. The two rhythm-and-blues songs lose some accuracy. Their bass and percussion are mixed very loud, which the user confirmed is how they sound.
- **Energy graphs** at 2.5 s (`verify_contrast-b-weighted.txt`):
  - the strongest bar of a typical frame is at 0.65 to 0.84 of the colormap;
  - 0.5 to 2.5 bars are in the top quarter;
  - 11.6 to 28.7 bars are lit.

  SC-003 still holds. In Thunderer the top colours are now spread from the tuba up to about G#5. The rhythm-and-blues songs stay dominated by the bass.
- **Tests**: two expectations moved, and their fixtures were adjusted:
  - the 50 dB note of the noise-floor test now includes the ratio of the two notes' weights;
  - the bass of the synthetic trill test is louder (7000, up from 4000), so it keeps the balance it had before the weighting.

  New tests check the curve against the IEC table and the factor in the analysis. The other failures are the 32 that already failed before. Every picture's frames change (expected): `tools/verify_frames.py` now differs for every type.
