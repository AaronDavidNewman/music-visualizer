# Feature Specification: Tempo by rhythm templates

**Feature Branch**: `055-rhythm-templates` (work stays on `main`; nothing is committed unless asked)

**Created**: 2026-12-08

**Status**: Implemented (2026-12-08, not committed); revision 1 implemented 2026-12-09 (below)

- **Measured on the 13 reference recordings** (`tools/score-product.txt`):

  | Criterion | Result | Target |
  |---|---|---|
  | SC-001 tempo | 93.1% | ≥ 92% |
  | SC-002 meter | 99.2% (piano-120 100%) | ≥ 98% (piano-120 ≥ 95%) |
  | SC-003 bar | 58.8% | ≥ 55% |
  | SC-004 rhythmic | 86.4% (female-voice 99.8%) | ≥ 85% (female-voice ≥ 90%) |

  Each total is within 0.1 point of the prototype's.
- **SC-005:** passes. turnyourlove is 9.4 points below the voting (82.1% against 91.5%), almost2 4.5 points below (90.9% against
  95.4%).
- **SC-006:** passes (`verify_frames-output.txt`): only rhythm-circles and music-character differ.
- **SC-007:** passes (`tools/measure-output.txt`): the reading of WMTS.wav takes 21.5 s (+18.7 s), Music Character 31.0 s (+18.4 s).
- **SC-009:** passes on all 13 recordings.
- **Suites:**
  - backend: the same 32 failures as `baseline-failures.txt`, none new (`full-run.txt`);
  - frontend: 1162 tests, and vue-tsc is clean.
- **SC-008 waits for the user:** the clips are in the scratchpad (`clips055/`).
- **Known limitation:** a few clean tones at random times read rhythmic (research, Decision 5).

### Revision 1 (2026-12-09): the Rhythmic fit from the clean starts

- **The user's report:** in Thunderer, Music Character's Rhythmic level drops from about 75 s to 100 s and again at 110 s, while the
  quarter notes go on in the bass.
- **The cause** (research, Decision 9):
  - In sustained low brass, the flux starts added to the bass come 6–9 a second and land on the beat grid at chance (20–30%; chance
    is 29%). Most of those added in the middle do too.
  - The real bass starts (the quarters, 2.3 a second) land 65–100%.
  - The fit is divided by the weight of all the starts, so the noise pulled it below the Rhythmic cut. The level was 0 from 70 to
    98 s and from 108 to 128 s.
- **The change:**
  - The reading (tempo, beat division, bar, downbeats, and so Rhythm Circles) still uses all the starts.
  - The path's hypotheses are scored again with the **clean starts**: no flux starts added in the bass, and in the middle and top
    only the peaks above 3 times the local median. That score is the **clean fit**, from which the Rhythmic bar is made.
  - `RHYTHMIC_SCALE` becomes (0.52, 0.67), retuned as wide as before. Leaving each file out of the tuning, 10 of the 13 files
    choose 0.57–0.62 as the best scale.
- **Rejected: the clean starts everywhere.** Piano-120's beat divided in 3 had been read right only through the noise.
  - Keeping it needed 16ths and sixths dropped below 100 ms and a triplet cue of 3. That is a knife edge: 2.5 loses piano-120,
    and 4 breaks invention and sonata.
  - It also lowered tempo to 91.2%.
- **Measured** (`tools/score-product-rev1.txt`):

  | Criterion | Before | Revision 1 |
  |---|---|---|
  | SC-001 tempo | 93.1% | 93.1% |
  | SC-002 meter | 99.2% | 99.2% |
  | SC-003 bar | 58.8% | 58.8% |
  | SC-004 rhythmic | 86.4% | 93.9% |

  - SC-004 per file:
    - Thunderer 52.8% → 99.5%;
    - almost2 46.4% → 82.5%;
    - fotr 78.3% → 83.0%;
    - female-voice 99.8% → 100%;
    - sonata 91.0% → 92.6%;
    - WMTS 96.7% → 96.0%.
  - Thunderer's level is now 1 throughout 60–130 s.
- **SC-006:** only rhythm-circles and music-character differ from the pre-055 baseline (`verify_frames-output-rev1.txt`).
  Rhythm Circles is unchanged by the revision: `start_sets` returns the same starts for the reading, which a test checks.
- **SC-007 and SC-009:** pass (`tools/measure-output-rev1.txt`). The revision adds about 1 s on WMTS: the clean starts 0.16 s,
  the bar repetition again 0.3 s, and the clean scores of the 8 tempo-and-feel pairs on the path 0.5 s. The whole reading measured
  34–40 s on this day, but the unchanged scoring was 1.6 times slower than on 2026-12-08.
- **Suites:** backend 32 failed, 6256 passed (`full-run-rev1.txt`): the same 32 as `baseline-failures.txt`, none new. Three new tests
  check the clean starts, the strict flux factor, and that the clean fit scores only the path again; one checks that Music Character
  uses the clean fit. The frontend is not changed: the help already describes the Rhythmic bar without numbers.
- **Prototype:** `docs/tools/added_starts_variants.py` (plug-in) and `docs/tools/tune_rhythmic_scale.py`.

**Input**: User description: "Replace the tempo voting (tempo_votes) behind Rhythm Circles and Music Character's Rhythmic bar with rhythmic-pattern template matching, as prototyped offline in docs/tools/templates4.py (with flux_starts.py and templates3.py) and scored against the right answers in docs/rhythm-truth.json with docs/tools/score_rhythm.py. The user's direction (2026-12-07): people recognise rhythmic patterns and assign the tempo from the pattern, instead of rule-by-rule voting where every new rule breaks an earlier test. The method: (1) note starts per voice (bass, middle, top registers) from today's note-rise starts plus the starts a finer spectral-flux check finds (quick notes such as the middle of a 1 1 1 triplet figure); repeated notes in a voice count more; the bass counts most. (2) At each moment, every hypothesis of tempo (60-180 bpm, fine steps), beat division (2 straight, 2 swung, 3), bar (2, 3, 4 beats) and phase is scored by how the starts fall on its grid (beats > 8ths > 16ths, off-grid starts cost, empty beats cost, a start on the downbeat with an accent earns), minus what randomly placed starts would earn, plus repetition of the music at its bar length; swing is a spacing of 8ths, not a meter. (3) The best path through the moments keeps an established tempo, meter and bar unless the music contradicts them (the user's listening principle). (4) The rhythmic level is the median fit of the chosen path over 8 s either side. Measured results on 13 reference recordings: tempo right 93.1% (today 85.2%), meter right 99.2% (today 91.5%), bar right 58.8% (today none), Rhythmic right 86.5% (today 57%). Today's voting with the extra starts collapses to 50%, so the extra starts are only for the new method. The Rhythm Circles picture keeps its six notched circles, the two local-peak circles unchanged; the four circles that came from the votes take their speeds from the new tempo. Music Character's Tonal and Percussive bars are unchanged. Analysis of a 6.5-minute song takes about 55 s in the prototype."

## Clarifications

### Session 2026-12-08

- Q: What do the four former vote circles show? -> A: B: the outer pair is the tempo and its rate of change; the middle pair is a bar
  circle (one turn per bar, notch at the top on each downbeat) and its rate of change.
- Q: What happens to the Vote limit setting? -> A: A: it is removed.
- Q: How long a stretch does the Rhythmic bar look at? -> A: B: twice the Response time either side.

## Background

Rhythm Circles and Music Character's Rhythmic bar get their tempo from **voting**: each time a note starts, the times since the two
starts before it vote for the metronome tempos they could be note values of. Every round of fixes (feature 047, rounds 1 to 6; the
Invention fix of feature 054) added a rule, and each new rule broke an earlier case. On 2026-12-07 the user proposed matching
**rhythmic patterns** instead, the way a listener does: hearing 1 1 1 2 1 3 tells you the music is in 3 at 120 with eighth notes, not 90
with sixteenths.

The prototype was built and measured offline in four steps (`docs/tools/templates1.py` to `templates4.py`). It was scored with one
program (`docs/tools/score_rhythm.py`) against the right answers the user gave for 13 recordings in 25 sections
(`docs/rhythm-truth.json`): tempo, beat division (meter), beats in a bar, and whether each section is rhythmic at all. Results in
`docs/tools/templates4-rhythmic-2026-12-08.txt`.

| | Today (voting) | Templates (step 4) |
|---|---|---|
| Tempo right | 85.2% | 93.1% |
| Meter right | 91.5% | 99.2% |
| Bar right | not measured (no bar) | 58.8% |
| Rhythmic right | 57.0% | 86.5% |

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Rhythm Circles turn at the tempo a listener hears (Priority: P1)

A user renders Rhythm Circles for a piece of music. The tempo circles turn at the tempo a listener would tap: in a waltz in 3 at 120
they do not turn at 90, in a computer-played two-voice invention they do not flicker between two readings, and in a march whose tempo
was established at the opening they keep that tempo through a quiet trio.

**Why this priority**: the tempo is what Rhythm Circles shows; it is the reason for the feature.

**Independent Test**: render Rhythm Circles for the reference recordings and compare the tempo behind the circles with the right
answers in the reference file.

**Acceptance Scenarios**:

1. **Given** piano-120bpm.wav (1 1 1 2 1 3 in 3 at 120), **When** Rhythm Circles is rendered, **Then** the tempo circle turns at about
   120 (or an accepted octave of it) and the beat is read as divided in 3 for at least 95% of the piece.
2. **Given** invention.wav (even sixteenths at 74), **When** it is rendered, **Then** the tempo stays at 74 or 148 for at least 95% of
   the piece, with no flicker between two readings after the opening.
3. **Given** Thunderer.wav, **When** it is rendered, **Then** the tempo stays within 122-124 (with the scorer's tolerance) for at least
   85% of the piece, including the quiet trio.
4. **Given** a swung jazz recording (almost2.wav), **When** it is rendered, **Then** the swing does not make the beat read as
   divided in 3.

---

### User Story 2 - Music Character's Rhythmic bar tells steady music from free music (Priority: P1)

A user renders Music Character. The Rhythmic bar is high where the music has a steady beat and low where it does not: low through
the free, out-of-time opening of fotr-intro1-echo.wav and through the speech-like female-voice.wav, high through a pop song, a march
or a piano étude.

**Why this priority**: today the bar is right only 57% of the time, so it says little; the user asked for it to follow steady tempo.

**Independent Test**: render Music Character for the reference recordings and check the Rhythmic level against the rhythmic and
not-rhythmic sections of the reference file.

**Acceptance Scenarios**:

1. **Given** female-voice.wav (not rhythmic), **When** Music Character is rendered, **Then** the Rhythmic level is below 1/3 in at
   least 90% of the frames.
2. **Given** the first 130 seconds of fotr-intro1-echo.wav (not rhythmic), **When** it is rendered, **Then** the Rhythmic level is
   below 1/3 in at least 85% of those frames.
3. **Given** turnyourlove.wav, WMTS.wav, 02_Mean_.wav and the pianos (rhythmic), **When** they are rendered, **Then** the Rhythmic
   level is above 2/3 in at least 90% of the frames.
4. **Given** any recording, **When** it is rendered, **Then** the Tonal and Percussive bars are exactly what they are today.

---

### User Story 3 - The reference set stays the definition (Priority: P2)

A maintainer changes the tempo finder later. One command scores the change against the reference recordings and prints tempo,
meter, bar and rhythmic shares per file and overall, so a fix for one piece that breaks another shows at once.

**Why this priority**: this is what ends the cycle of rules breaking earlier cases; it needs the product to expose the same
readings the scorer measures.

**Independent Test**: run the scorer with the product's method and get the same numbers as the measured prototype (within the
limits below).

**Acceptance Scenarios**:

1. **Given** the reference file and recordings, **When** the scorer is run on the product's method, **Then** it prints per-file and
   overall shares for tempo, meter, bar and rhythmic.
2. **Given** a recording without an entry in the reference file, **When** the scorer runs, **Then** it is skipped without error.

---

### Edge Cases

- **Silence or a single sustained note**: no starts, so no tempo can be read. The tempo circles keep their starting speed (as today
  before the first start), and the Rhythmic level is 0.
- **Very short files** (under one bar at 60 bpm): the reading uses what there is; nothing fails.
- **Speech and free-time music**: the path still carries a tempo through them (the circles keep turning), but the Rhythmic level
  is low there.
- **Trills**: a trill makes no starts above its lowest note (as today), so it neither sets a tempo nor counts as a rhythm.
- **Tempo outside 60-180 bpm**: it is read as an octave of a tempo inside the range.
- **A change of meter or tempo in the middle of a piece**: the reading follows it once the new pattern holds; it does not jump on a
  single odd bar.
- **Polyrhythm** (poly1.wav: a steady bass under a melody that changes tempo): the reading follows the steady low voice.

## Requirements *(mandatory)*

### Functional Requirements

**The new tempo reading**

- **FR-001**: The system MUST find the tempo, the beat division (2 or 3), the beats in a bar (2, 3 or 4) and how well the music fits
  that reading (the fit) at regular moments through the file. It does this by matching the note starts against rhythmic grids, as in
  the prototype: tempos from 60 to 180 beats per minute in fine steps, the beat divided in 2 (straight or swung) or in 3, and every
  phase.
- **FR-002**: Swing MUST be treated as the spacing of the eighth notes within a beat divided in 2, never as a beat divided in 3.
- **FR-003**: Each grid MUST be scored so that randomly placed starts earn nothing, so a denser grid does not win on spread-out starts
  alone.
- **FR-004**: The note starts MUST be found per voice (low, middle and high register), with the low voice counting most and a note
  repeated recently in the same voice counting more. Today's starts MUST be kept, and the quick notes they miss MUST be added: notes
  closer together than today's detector allows (the middle of a 1 1 1 figure at 120 in 3).
- **FR-005**: The reading MUST keep an established tempo, beat division and bar until the music contradicts them for a while. A
  single odd bar or a quiet stretch does not change it.
- **FR-006**: Repetition of the music at the length of its bar MUST count for that bar length, so a piece in 4/4 reads 4 beats in a
  bar more often than 2.
- **FR-007**: The reading MUST depend only on the audio, not on the frame rate or the picture size. The same file gives the same
  tempo at any frame rate.

**Rhythm Circles**

- **FR-008**: Rhythm Circles MUST keep its six notched circles, their colors and their drawing. The two local-peak circles (the
  innermost pair) MUST be unchanged.
- **FR-009**: The four circles that today come from the votes MUST take their speeds from the new reading (user's answer: B):
  - the **outer pair**: the tempo of the reading, one turn per beat, clockwise, and inside it the tempo's rate of change (beats per
    minute per second, taken as turns per minute; clockwise when the music speeds up), as today's average-tempo pair;
  - the **middle pair**: a **bar circle** that makes one turn per bar (the tempo divided by the beats in the bar), with its notch at
    the top at every downbeat the reading places, and inside it the rate of change of the bar circle's speed (turns per minute per
    second, taken as turns per minute).
  - The bar circle's angle MUST follow the downbeats: between two downbeats it turns evenly, so the notch is back at the top at each
    one. Where the reading has no downbeat yet (before the first starts, in silence), it turns at the bar speed of the starting tempo.
  - The notch MUST never jump: the angle may only speed up or slow down to reach the next downbeat.
- **FR-010**: The Vote limit setting MUST be removed from Rhythm Circles (user's answer: A): from the page, the request, the
  validation, the help text and the documentation. A request that still sends it is accepted and the value ignored, so old links and
  scripts keep working. Rhythm Circles keeps Minimum distance (for the local peaks).

**Music Character**

- **FR-011**: The Rhythmic bar MUST come from the fit of the new reading, as the median over a stretch of time either side of the
  moment, scaled so that the measured thresholds hold (below 1/3 under the not-rhythmic level, above 2/3 over the rhythmic level).
  The stretch reaches **twice the Response time** either side of the moment (user's answer: B), so the default of 4 s gives the
  tuned 8 s and Response time still steers all three bars (1 s gives 2 s either side, 15 s gives 30 s).
- **FR-012**: The Tonal and Percussive bars MUST be unchanged, frame for frame.

**Everything else**

- **FR-013**: Every other picture type MUST render exactly as before, pixel for pixel. That includes the Energy graphs, which use
  today's note starts: those starts MUST stay as they are for them.
- **FR-014**: The voting (today's tempo finder) MUST no longer drive any picture. Code and settings used only by it are removed,
  together with their tests and help text.
- **FR-015**: The scorer and the reference file MUST stay in the repository and MUST be able to score the product's method directly
  (User Story 3).
- **FR-016**: The help text and the documentation of Rhythm Circles and Music Character MUST describe the new reading in plain
  words, as the current help does for the voting.

### Key Entities

- **Reading**: at each moment, the tempo (beats per minute), the beat division (2 or 3), the swing of the eighths (when divided in
  2), the beats in a bar, and the fit (how well the starts and the repetition match this reading, compared with chance).
- **Voice starts**: for each register (low, middle, high), the moments notes begin, how strongly, and whether each repeats a recent
  note.
- **Rhythmic level**: 0 to 1 at each frame, from the fit of the reading over a stretch of time.
- **Reference answers**: per recording and section, the right tempo (or range, or octaves), meter, bar and whether it is rhythmic,
  with notes on what a listener hears (`docs/rhythm-truth.json`).

## Success Criteria *(mandatory)*

### Measurable Outcomes

Measured with the scorer on the 13 reference recordings (each total is the share of all scored moments).

- **SC-001**: Tempo right: at least 92% overall (today 85.2%; prototype 93.1%).
- **SC-002**: Meter right: at least 98% overall (today 91.5%; prototype 99.2%), and at least 95% for piano-120bpm.wav (today 85%).
- **SC-003**: Bar right: at least 55% overall (today not measured; prototype 58.8%).
- **SC-004**: Rhythmic right: at least 85% overall (today 57.0%; prototype 86.5%), with female-voice.wav at least 90% (prototype 99.5%).
- **SC-005**: No recording's tempo share falls more than 10 points below today's. The prototype's two files below today are
  turnyourlove.wav (82.1% against 91.5%) and almost2.wav (90.9% against 95.4%).
- **SC-006**: All other picture types render identically to before on a sample of files (pixel for pixel), and Tonal and Percussive
  are identical frame for frame.
- **SC-007**: Rendering Rhythm Circles or Music Character for a 6.5-minute song takes no more than 60 seconds longer than today on the
  development machine.
- **SC-008**: The user watches Rhythm Circles on piano-120bpm.wav, Thunderer.wav and invention.wav and Music Character on fotr-intro1-echo.wav, and agrees the tempo and the Rhythmic bar follow what they hear.
- **SC-009**: On the reference recordings, the bar circle's notch is at the top (within 1/16 of a turn) at every downbeat the reading
  places, and its angle never jumps from one frame to the next by more than the largest bar speed allows.

## Assumptions

- The prototype's tuned values are the starting point and are carried over: the hierarchy values, the costs of changing tempo,
  meter and bar, the tempo preference centred on 110, the repetition weight, and the rhythmic scale. Some are tuned on the same 13
  recordings they are measured on. The rhythmic scale was checked by leaving each recording out of the tuning in turn: 87% rhythmic
  and 94% not rhythmic.
- The whole file is analysed before the frames are drawn, as today, so the reading at a moment may use music after it (the path and
  the centred stretch of the Rhythmic level). This is acceptable for rendered videos.
- The extra quick-note starts are used only by the new reading. With today's voting they made it worse (tempo 85.2% down to 50.1%),
  and the Energy graphs keep today's starts.
- The beat division (2 or 3) is not drawn: it is read because it decides the tempo. The beats in a bar are drawn through the bar
  circle (FR-009). Where the bar is read wrong (about 4 moments in 10 in the reference set), the notch reaches the top on the wrong
  beat. The user accepted this in choosing B.
- The known misses are accepted for this feature:
  - the bar still reads 2 in Thunderer.wav, almost2.wav and piano2-108bpm.wav;
  - turnyourlove.wav drifts 2-5% slow in places;
  - the Rhythmic level is borderline in almost2.wav and Thunderer.wav (fit near the threshold).
- The analysis may be made faster than the prototype (about 55 s for a 6.5-minute song) as long as the scores of SC-001 to SC-005 hold.
- The reference recordings stay in backend/audio (git-ignored); the reference file and the scorer are tracked in docs/.
