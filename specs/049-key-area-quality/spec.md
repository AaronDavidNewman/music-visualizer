# Feature Specification: Key Area and Quality in Energy graphs

**Feature Branch**: `049-key-area-quality` (no branch made; work stays on `main` unless the user asks)

**Created**: 2026-11-28

**Status**: Implemented (2026-11-28). Measured with `tools/verify_keys.py` (`verify_keys-output.txt`, research "Results"):

- SC-001: the tonic led in 96% of the frames on synthetic V7 cadences in the 24 keys, but D minor only 22% (a tie with its iv); the right quality's bar was ahead in 97%, at a median level of 0.39 rather than the last quarter; a single note and tonic-with-fifth left both quality bars at 0.
- SC-002: C to A and C to G switched in 2.5 and 2.0 s; A minor to D minor in 10.5 s; C major to D# major never switched (relative keys share their notes).
- SC-003 holds on 5 of the 9 recordings and SC-004 on 8 of 9 (against an estimate, not known keys).
- SC-005: the keyboard's numbers are identical for any key half-life, and every other picture type is byte-identical (`tools/verify_frames.py`). SC-006 is tested.
- Revision 1 (2026-11-28, research Decision 9): each note now reads the nearest FFT bin (every picture type changes a little), and a note takes part in a start only if it is at least as strong as both semitone neighbours. C# on piano-120bpm (no C# in the piece) fell from 17.5% to 0.9% of the start amounts; SC-001 rose to 100% (worst 94%); on the piano recordings the dominant now leads more often.
- Revision 2 (2026-11-28, research Decision 10): each note is read at its own frequency instead of the nearest FFT bin, which two low semitones could share (Mean's D2 bass showed as D#2). Pure tones peak at their own note for all 84 notes (75 before); SC-001 is 100% in all 24 keys.
- Revision 3 (2026-11-29, research Decision 11): the quality is deferred (removed from the picture and the code; kept in `deferred/`), and the key area is shown two ways: "Key: signature" (each starting note gives one vote to each of the 7 keys whose signature holds it) and "Key: energy" (the 5 loudest notes of each 60 ms window add their strength to their pitch name). Both fade at the Key half-life.
- Revision 4 (2026-11-29, the user's request): the key boxes are named by their key signatures (C, Db, D, Eb, E, F, F#, G, Ab, A, Bb, B) in both sets; the keyboard's octave labels name every C (C2 to C8) instead of every A; every face of every box has a white edge, so the boxes between two lit ones can be counted.

Not checked by eye in a browser (one frame of Mean was looked at as a PNG).

**Input**: User description: "add a key and chord quality detector to energy graphs. Create a third set of a single octave bars that indicate the suspected key area. The key area will work in a similar voting system to rhythm: a note give votes to itself, slightly fewer to 4th and 5th away, fewer still for notes 3rd, -3rd, 6th and minor 6th. There is a decay rate for points so that we can detect changes in the key area. I'd like to also have a quality detector, 3 bars that indicate major, or minor. The default color is the center color, major goes in one direction and minor goes in the other direction."

## Background

Feature 048 turned Energy graphs into a keyboard of 84 bars (two rows of 42) coloured by each note's recent, decaying start values, and kept those values so that a later feature could find the key area and mode. This is that feature. It adds two things to the same picture, under the keyboard's two rows: a row of 12 bars, one per pitch (one octave), showing which key area the music suggests now, and 2 bars, one for major and one for minor, showing how much the music supports each quality in that key area.

The key votes work like the tempo votes of Rhythm Circles: every note start gives points to the keys it could belong to, more to the keys it is most typical of, and the points fade over time so that a change of key shows. The quality votes work the same way, for the leading key only.

## Clarifications

### Session 2026-11-28

- Q: What do the quality bars show? → A: (The user corrected the request.) **2 bars, one for major and one for minor**, coloured like the other bars: further along the colormap for more evidence of that quality. Only the quality of the **most dominant key area** is shown. A non-tonal passage, or one that is neither major nor minor, leaves both bars low. The votes for major and minor come from **the 3rd, 6th and 7th of the key**: the major forms (as in the major scale) count for major, the lowered forms for minor. The quality votes **accumulate and decay**, like the key votes, so the quality can change. **When the leading key area changes, the quality votes are reset to zero.**
- Q: Which points for the key votes? (Raised in planning: on plain triads the user's first points could not tell a key from its dominant, since a tonic triad gives its key and the key a fifth above the same points; with a V7 chord the seventh tips it.) → A: Keep the user's own point system, with new values; more rules may come later "when I see how it works with music". By the interval from the key's tonic up to the note: **4 for the tonic itself, 3 for the fourth and the fifth, 2 for the minor and major third and sixth, 1 for the minor and major seventh and the second, nothing for the tritone** (FR-003). The minor second is not named; it gets nothing (my reading: it is in neither the major nor the minor scale, and with 1 the minor keys led less often in the planning simulation).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - See the suspected key area (Priority: P1)

A user renders a file as Energy graphs. Below the keyboard is a row of 12 bars, one for each pitch name (C, C#, D … B), whatever the octave. The bar of the key the music suggests now is at the far end of the colormap; keys with fewer votes are further back along it; keys with no votes have the first colour. When the music moves to another key, the new key's bar rises and the old one fades.

**Why this priority**: This is the request: "a third set of single-octave bars that indicate the suspected key area". It is the first use of the note values kept by feature 048.

**Independent Test**: Render a file that plays only the notes of one key, with its tonic often (a scale and the tonic chord in C major, say) and check that the C bar leads. Then render a file that plays one key for a while and then another and check that the leading bar changes to the second key within a few seconds of the change.

**Acceptance Scenarios**:

1. **Given** music that stays in one key and stresses its tonic, **When** the frames after the first few seconds are viewed, **Then** the bar of that tonic has the last colour of the colormap in most frames.
2. **Given** a single note played repeatedly and nothing else, **When** the frames are viewed, **Then** that note's pitch leads; the keys of which it is the fourth or the fifth come next; then those of which it is a third or a sixth; then those of which it is a second or a seventh; and the two keys of which it is the minor second or the tritone have the first colour.
3. **Given** music that changes key and stays in the new key, **When** the frames after the change are viewed, **Then** the leading bar changes to the new key, and the old key's bar fades over time.
4. **Given** silence or no note start yet, **When** a frame is viewed, **Then** all 12 key bars have the first colour of the colormap.

---

### User Story 2 - See whether the key area sounds major or minor (Priority: P1)

Next to the key bars are 2 quality bars, labelled major and minor. Each is coloured by the evidence for its quality in the leading key area: the first colour of the colormap with no evidence, further along with more. In a major key the major bar is well along the colormap and the minor bar low; in a minor key the other way round; in a passage that is neither (no clear key, or only the tonic, fourth and fifth) both are low. When the leading key area changes, both start again from nothing.

**Why this priority**: The user asked for it together with the key ("key and chord quality detector"). A key name without its quality says little.

**Independent Test**: Render a C major scale and chord, then a C minor scale and chord, and check that the major bar leads in the first and the minor bar in the second; render a single note alone (no third, sixth or seventh) and check that both bars stay at the first colour.

**Acceptance Scenarios**:

1. **Given** no note start yet, or music with no third, sixth or seventh of the leading key, **When** a frame is viewed, **Then** both quality bars have the first colour of the colormap.
2. **Given** music in a major key (the major third, sixth and seventh above the tonic), **When** the frames are viewed, **Then** the major bar is further along the colormap than the minor bar, and further for clearer evidence.
3. **Given** music in a minor key (the minor third, sixth and seventh above the tonic), **When** the frames are viewed, **Then** the minor bar is further along the colormap than the major bar.
4. **Given** a change of the leading key area, **When** the frame of the change is viewed, **Then** both quality bars have the first colour, and they build up again from the music in the new key.
5. **Given** a key area that stays the same while the music turns from major to minor (C major to C minor), **When** the frames are viewed, **Then** the minor bar rises and the major bar fades, so the quality changes without a change of key.

---

### User Story 3 - Adjust how fast the key votes fade (Priority: P2)

The user can set how quickly the key votes fade. A fast fade follows passing chords and short modulations; a slow fade holds the key of the whole section. The default is chosen by measuring the sample files so that the key is steady within a section and still follows a real change of key.

**Why this priority**: The user asked for a decay "so that we can detect changes in the key area". The right speed depends on the music, but the picture works with the default.

**Independent Test**: Render the two-key test file at a fast and a slow setting and check that the leading bar changes to the second key sooner with the fast one; check that a value outside the range is refused with a message that states the range.

**Acceptance Scenarios**:

1. **Given** the Energy graphs picture, **When** the user opens the settings, **Then** there is a key-decay setting with a default and a stated range, next to the note decay setting of feature 048.
2. **Given** a faster key decay, **When** a file that changes key is rendered, **Then** the leading key bar changes sooner after the change than with a slower one.
3. **Given** a value outside the range, **When** the job is submitted, **Then** it is refused with a message that states the range, and nothing is rendered.

---

### Edge Cases

- **Before the first start / silence**: no votes; the 12 key bars and the 2 quality bars have the first colour.
- **Long silence after music**: the votes fade, so all 14 bars return to the first colour.
- **A tie between keys**: tied keys show the same colour. Where one leading key is needed (for the quality), a tie keeps the key that led before (as a tie keeps the tempo in Rhythm Circles), else the lowest pitch from C; a tie therefore does not reset the quality.
- **Relative keys** (C major and A minor share their notes): the tonic gets the most points, so whichever tonic is stressed leads; the quality is read relative to the leading key (in A, C is a minor third: minor).
- **A leading key that flickers between two keys**: every change resets the quality, so the quality bars stay low; this is the honest answer while the key is unclear.
- **A note that is both** (the major sixth of a minor key is in its melodic minor scale): a note counts only for the quality its interval names (the major sixth for major), as the request says; mixed evidence lights both bars.
- **Chromatic music or atonal passages**: many keys get similar votes and the bars look even; this is the correct answer ("no clear key").
- **Trills**: their notes make no starts (feature 047), so a trill does not vote.
- **Very quiet file**: as in feature 048, a file whose loudest note is at or below the quasi-decibel reference adds nothing; all 14 bars stay at the first colour.
- **Octaves**: a note votes as its pitch name; every octave of C votes for the same keys.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The Energy graphs picture MUST keep the keyboard of feature 048 (84 bars in two rows of 42, coloured by the recent note values) and MUST add, so that none of them hides another, a row of 12 **key bars** and 2 **quality bars** labelled major and minor. The keyboard MAY be made smaller to fit.
- **FR-002**: The 12 key bars MUST be one per pitch name, in order from C to B, the same width; the black-key pitches (C#, D#, F#, G#, A#) MUST be shorter, as on the keyboard. Each MUST be labelled with its pitch name.
- **FR-003**: Each of the 12 keys MUST keep a vote total that is zero at the start of the file. At every note start (the same starts and the same notes that rose as feature 048: those whose rise is at least half of the largest at that start), each such note MUST give points to keys by the interval from the key's tonic up to the note:
  - the key whose tonic is the note itself (unison): **4**;
  - the keys of which the note is the fourth or the fifth (5 or 7 semitones above the tonic): **3**;
  - the keys of which the note is the minor or major third or the minor or major sixth (3, 4, 8 or 9 semitones): **2**;
  - the keys of which the note is the major second or the minor or major seventh (2, 10 or 11 semitones): **1**;
  - the keys of which the note is the minor second or the tritone (1 or 6 semitones): none.
- **FR-004**: The points a note gives MUST be scaled by the note's quasi-amplitude at that start (the amount it adds to its recent value in feature 048), so that a loud note counts more than a faint one.
- **FR-005**: Between starts, every key's votes MUST fade over time at the **key decay rate**, each key on its own, never below zero. The fade MUST depend on time in seconds, not on the frame rate.
- **FR-006**: Each key bar's colour MUST be its votes relative to the leading key's votes in the same frame: the leading key (or keys, if tied) gets the last colour of the colormap, a key with no votes the first colour, and the others in proportion. With no votes at all every key bar MUST have the first colour.
- **FR-007**: The **leading key** of a frame is the key with the most votes; on a tie the key that led before stays, else the lowest pitch from C.
- **FR-008**: The **quality votes** MUST be two totals, **major** and **minor**, for the leading key only, zero at the start of the file. At every start, each note that takes part (as in FR-003) MUST give, by its interval above the leading key's tonic:
  - to **major**, if it is the major third, major sixth or major seventh (4, 9 or 11 semitones);
  - to **minor**, if it is the minor third, minor sixth or minor seventh (3, 8 or 10 semitones);
  - to neither otherwise (the tonic, second, fourth, tritone, fifth).

  The points are scaled by the note's quasi-amplitude, as for the key votes (FR-004).
- **FR-008a**: Between starts, both quality totals MUST fade at the key decay rate, never below zero, in seconds.
- **FR-008b**: Whenever the leading key (FR-007) changes, both quality totals MUST be reset to zero, and only the music after the change counts for the new key. The starts at the moment of the change count for the new key.
- **FR-009**: Each quality bar's colour MUST show its own total: the first colour of the colormap at zero and further along with more evidence, up to the last colour. The scale MUST be the same for both bars and MUST NOT depend on the other bar, so that a passage that is neither major nor minor leaves both low. It MUST be relative to the strength of the leading key's own votes, so that a clear key with clear major (or minor) material reaches the far end of the colormap; the exact reference is chosen by measurement (SC-001).
- **FR-010**: The key decay rate MUST be a setting of this picture, separate from the note decay of feature 048, with a default and an allowed range; the default MUST be chosen by measuring the sample audio files (SC-004). Values outside the range MUST be refused, before the file is read, with a message that states the range.
- **FR-011**: The settings page MUST show the key-decay setting in the Energy graphs group, and the picture's help text MUST describe the key and quality bars.
- **FR-012**: The key votes, the leading key and the two quality totals of every frame MUST be available as data on their own, apart from the drawing, as the note values of feature 048 are.
- **FR-013**: The other image types MUST NOT change. The keyboard of Energy graphs MUST keep its colours exactly (the same note values, reference and colormap mapping as feature 048).

### Key Entities

- **Key vote total**: for each of the 12 pitch names, a number that rises at each start by the points its notes give it (FR-003, FR-004) and fades at the key decay rate. One set of 12 per frame.
- **Leading key**: the pitch name with the most votes in a frame (FR-007).
- **Quality totals**: two numbers, major and minor, for the leading key, from the major and the lowered third, sixth and seventh above its tonic; they fade at the key decay rate and start again from zero when the leading key changes (FR-008).
- **Key decay rate**: the setting for how fast the key votes and the quality totals fade, specific to this picture.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: On synthetic music in one key with a dominant seventh (I–IV–V7–I and i–iv–V7–i cadences with a melody, in each of the 12 keys, major and minor), the right tonic leads in at least 90% of the frames after the first 4 seconds, and in at least 90% of them the bar of the right quality is further along the colormap than the other; in a clear key with its full scale, the right quality's bar reaches at least the last quarter of the colormap. On a single note, or the tonic and fifth only, both quality bars stay in the first tenth of the colormap.
- **SC-002**: On synthetic music that plays one key for 20 seconds and then another for 20 seconds, at the default key decay the leading key changes to the second key within 8 seconds of the change and stays there for at least 80% of the remaining frames.
- **SC-003**: On the sample recordings whose key is known (the piano files and the sonata at least; the keys are written down in the research before measuring), the right tonic leads, or is second, in at least 70% of the frames after the first 10 seconds. The numbers are reported for every sample file, as for Rhythm Circles.
- **SC-004**: At the default key decay, the leading key on the sample recordings changes no more than about once every 4 seconds on average (it holds within a section rather than flickering with each chord).
- **SC-005**: In every frame the keyboard's 84 bar colours are exactly those of feature 048 for the same settings, and every other picture type is unchanged.
- **SC-006**: A key decay outside the allowed range is refused with a message naming the range, before any picture is made, in 100% of cases.

## Assumptions

- **Points**: the user's values (Clarifications), kept as named constants so that later rules can change them. Known limit, accepted by the user: on plain triads (I–IV–V–I without a seventh) the tonic and the key a fifth above tie, since a tonic triad gives both the same points; a dominant seventh, the leading notes of a melody or a stressed tonic break the tie.
- **The key is a tonic pitch name** (12 bars); major or minor is the separate quality reading, as the request separates them.
- **Quality points**: 1 for each of the six intervals (third, sixth, seventh, major or lowered), scaled by quasi-amplitude; the request gives no weights.
- **The quality fades at the same key decay rate** as the key votes, with no setting of its own (the request names one decay "so the quality could change").
- **The decay is a half-life in seconds**, as for the note values of feature 048, with its own range and default (expected to be longer than the note half-life, several seconds).
- **The votes come from the starts**, not from the frames, so they do not depend on the frame rate, and they use the same B-weighted strengths and band-placed starts as feature 048 and Rhythm Circles.
- **The picture stays 600 × 400** with the same background and labels; the keyboard may shrink to make room for the new row.
- **The key bars are labelled with sharps** (C, C#, D …), as the keyboard's labels are; enharmonic spelling (D# or E♭) is not decided.
- **The mode beyond major and minor** (Dorian, Mixolydian and so on) is out of scope.
