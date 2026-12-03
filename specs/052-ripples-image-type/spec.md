# Feature Specification: Ripples image type

**Feature Branch**: `052-ripples-image-type` (work stays on `main`; nothing is committed unless asked)

**Created**: 2026-12-01

**Status**: Implemented (2026-12-01). Not committed.

- **The look (the user's answers):** a lit water surface; held notes keep a gentle steady wave, and each start adds a ring.
- **GPU (moderngl, OpenGL 3.3):** about 6 ms a frame including the save. The numpy fallback draws the same pictures, which match within 2 levels on every pixel tested.
- **SC-003 met:** 900 frames took 7.1 s against Contour's 19.5 s.
- **SC-005 met:** the other ten types are byte-identical (`verify_frames-output.txt`).
- **SC-001:** a ring is below 1% one frame before its lifetime and gone at it, at 10, 30 and 60 fps.
- **Changes from the plan:**
  - the ring pulse is one-sided (nothing ahead of its front);
  - each ring also fades by the age of its start;
  - the lighting values were tuned by eye (research Decisions 1 and 3).
- **Revision 1 (2026-12-02), the user's request:** "it would look more organic if the ripples became less circular and more chaotic as they get further from the center... the outer circles can have some points that are further out, and then the circles out from them would have more."
  - Built as bumps of 3 to 17 points growing outward, then **removed** at the user's word: "it looks worse. Now the rings just look like soft triangles but not like waves anymore."
- **Revision 2 (2026-12-02), the user's request:** "Go back to the circles, but make every other ripple spread a little faster than the one behind it. In actual waves, the circles move out at different speeds and interferes with itself."
  - `ripples.crests()`: two waves of the same beat, the odd crests at the note's wavelength and the even crests at a wavelength `FAST_SHARE` (10%) longer, so they spread 10% faster: `0.5 (sin fa + sin fb + PAIR_WEIGHT (sin(fa/2) - sin(fb/2)))`, with `PAIR_WEIGHT` 0.6. The half-rate terms tell the even crests from the odd ones; without them, two sines half a wave apart would cancel.
  - Near the source it is the plain wave. At 5.5 wavelengths the fast crests are halfway to the ones ahead and the water is calmer; at 11 they have caught up and the crests come in strong and weak pairs; and so on outward.
  - The user then saw the rings seem to speed up further out. Measured: the ring front moves at a steady 180 px/s, but the brightest crest stalls (about 30 px/s) and jumps (about 300 px/s) in the calm bands, and the ring brightens again after the first one. Making every other crest slower instead was measured as the mirror image, no better.
- **Revision 3 (2026-12-02), the user's choice after comparing videos:** the faster crests are at half strength (`FAST_WEIGHT` 0.5): `(sin fa + p sin(fa/2) + F (sin fb - p sin(fb/2))) / (1 + F)`. The calm bands are shallower, and the user found it "looks more like water". The dispersion prototype (a group of crests per start that widens as it goes) looked to the user "like a vibrating membrane, like the surface of a drum", and is to become its own image type.
  - `drift_phase` is now modulo 2, since the half-rate wave needs two crest gaps. The shader does the same, and the graphics card still matches numpy within 2 levels. No new setting.

## Clarifications

### Session 2026-12-01

- Q: What does a held note do after its start ring? → A: (B) It keeps sending out a gentle steady wave at its current loudness while it sounds, with a stronger ring at each start (FR-004).
- Q: Which look? → A: (B) Water: the waves are shaded as a lit surface, with highlights on the slopes, colored by the colormap (FR-007).

**Input**: User description: "Add a new image type "Ripples" that draws interference patterns, rendered with GPU shaders (moderngl). Each loud note is a point source that sends out circular waves, like stones dropped in water; where waves from different notes cross they interfere, making patterns that reflect the harmony. Sources are placed around the circle of fifths (as in Chromatic Decay) so consonant chords give symmetric patterns and dissonant ones give busy patterns; each note's wavelength follows its pitch; note onsets start new rings and loudness sets amplitude; rings spread outward and fade. This is the first shader-based type and sets up the moderngl rendering pipeline (offscreen rendering, readback to PNG frames). The user wants more interesting visuals to accompany their music; see docs/visual-ideas.md."

## Background

- The user makes videos to accompany their music, and finds the current pictures too plain. The ideas behind this feature are in `docs/visual-ideas.md`; Ripples is the first of them.
- The program already finds, for every frame:
  - how loud each note is;
  - where notes start (the note starts used by Rhythm Circles).
- Chromatic Decay already places the twelve note letters around a circle in fifths order (C, G, D, A, ...). Neighbors on that circle sound well together, so a consonant chord takes up a compact, regular part of the circle.
- Every picture today is drawn one line or patch at a time. A picture in which every pixel depends on every sounding note (a wave field) is too slow to make that way, so this feature also brings in a new way of drawing frames, on the graphics card.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Notes make ripples that interfere (Priority: P1)

A user picks **Ripples** as the image type and makes frames for a piece. When a note starts, a ring spreads out from that note's place, like a stone dropped in still water. When several notes sound, their rings cross and make an interference pattern of light and dark bands. The rings spread out, grow fainter and disappear.

**Why this priority**: This is the picture itself. Without it there is no feature.

**Independent Test**: Make frames for a file with one note that starts once. Rings spread out from one point and fade. Make frames for a file with two notes. Where the rings overlap, there is a pattern of bands that is not in either note's rings alone.

**Acceptance Scenarios**:

1. **Given** a single note that starts at a moment, **When** frames are made, **Then** from that moment a ring spreads out from the note's place, getting larger in each frame.
2. **Given** a ring, **When** time passes, **Then** it grows fainter and is gone after its lifetime, with no sudden cut-off.
3. **Given** two notes sounding together, **When** a frame is made, **Then** where their waves overlap the pattern shows bands where the waves add up and where they cancel, which neither note alone makes.
4. **Given** a louder and a quieter note, **When** they start together, **Then** the louder note's rings are stronger (more contrast) than the quieter note's.
5. **Given** silence, **When** frames are made, **Then** the remaining rings keep spreading and fading until the picture is calm (flat).
6. **Given** a chord that is held, **When** frames are made after its start rings have passed, **Then** a gentle interference pattern from its notes keeps moving outward while it sounds, weaker than the start rings, and fades away after the chord stops.
7. **Given** any frame with waves, **When** it is drawn, **Then** the waves look like a lit water surface: the slopes facing the light are brighter and those facing away are darker.

---

### User Story 2 - The pattern follows the harmony (Priority: P1)

The user notices that the patterns follow what is being played. A note's ripples always come from the same place, the place of its letter on the circle of fifths. A consonant chord makes a compact, regular pattern; a dissonant one, with sources spread around the circle, makes a busier, more tangled one. Higher notes make finer ripples than lower ones.

**Why this priority**: This is what makes the picture about the music rather than a generic water effect.

**Independent Test**: Make frames for a C major chord and for a chord of notes a half step apart. The sources of the major chord are neighbors on the circle; those of the half-step chord are far apart. Make frames for the same letter in a low and a high octave: the ripples come from the same place, the high one with a shorter distance between rings.

**Acceptance Scenarios**:

1. **Given** a note, **When** its ripples are drawn, **Then** they come from the place of its letter on a circle in fifths order, whatever its octave. The same letter always uses the same place.
2. **Given** two notes of the same letter in different octaves, **When** they are drawn, **Then** the higher note's rings are closer together (a shorter wavelength) than the lower note's.
3. **Given** a chord of neighbors on the circle of fifths (such as C, G, D), **When** it is drawn, **Then** all its sources are within one part of the circle; **Given** notes a half step apart, **Then** their sources are far apart (a half step is 7 places around the circle).

---

### User Story 3 - Chosen on the page like any other type (Priority: P2)

The user chooses Ripples from the image type list, sets its few settings, and gets frames and a video like any other type. The colormap colors the waves.

**Why this priority**: The picture has to be reachable in the normal way. It comes after the picture itself.

**Independent Test**: On the page, choose Ripples. Its own settings group is shown, the settings of other types are hidden, and Create frames makes frames that can be watched and exported as a video.

**Acceptance Scenarios**:

1. **Given** the settings page, **When** the user opens the image type list, **Then** Ripples is in it, with help text that describes it.
2. **Given** Ripples is chosen, **When** the settings are shown, **Then** a "Ripples" group with its own settings is shown, and only the shared settings that apply to it are shown with it.
3. **Given** a different colormap, **When** frames are made, **Then** the waves are colored with that colormap.
4. **Given** the frames are made, **When** they are exported as a video, **Then** the video shows the ripples exactly as the frames do.

---

### User Story 4 - Fast enough to use on a whole song (Priority: P2)

The user makes Ripples frames for a whole song and waits no longer than for the other types.

**Why this priority**: A picture that takes many times longer than the rest would not be used.

**Independent Test**: Time making frames for a 30-second file with Ripples and with Contour at the same size and frame rate.

**Acceptance Scenarios**:

1. **Given** a computer with a graphics card, **When** Ripples frames are made, **Then** they take no longer than Contour frames for the same file and settings.
2. **Given** a computer where the graphics card cannot be used, **When** Ripples frames are made, **Then** they are still made, and look the same, only more slowly; or the user gets a clear message. (Which of these is decided in planning; see Assumptions.)

---

### Edge Cases

- **Many notes at once**: a loud chord with many notes must not turn the picture into flat white or noise. The number of sources drawn at a time is limited (a setting), and the combined wave never goes past the ends of the colormap.
- **A note held for a long time**: it keeps a gentle steady wave going at its current loudness, fading as the note fades (FR-004). A long chord shows a steady interference pattern that moves slowly, not a frozen picture.
- **Repeated notes**: a note restarted quickly (a trill, repeated chords) starts a new ring each time. Its rings are nested, not merged into a blur, at normal tempos.
- **Very low notes**: their wavelength is long, but it is still at most a fraction of the picture, so at least a few rings are visible.
- **Very high notes**: their wavelength is short, but never so short that it turns into pixel noise.
- **Silence at the start**: the first frames are calm (flat), not blank or an error.
- **Picture shape**: a wide, tall or square picture all show the full circle of sources inside the picture.
- **Settings sent with another type**: the Ripples settings are checked and echoed for every type and ignored by the others, like the other types' settings.
- **Bad values**: a Ripples setting outside its range is refused with a clear message before the music file is read.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The program MUST offer a new image type **Ripples** (`ripples`), placed last in the list of image types, with help text.
- **FR-002**: Each note drawn MUST be a wave source at the place of its letter on a circle in fifths order (C, G, D, A, E, B, F#, C#, G#, D#, A#, F), centered in the picture. The same letter MUST always use the same place, whatever its octave.
- **FR-003**: A note's wavelength MUST follow its pitch: a higher note has a shorter wavelength. Within the range of the piano, the wavelength MUST stay between a few pixels and a fraction of the picture size, so every note's rings are visible.
- **FR-004**: A note start MUST send out a new ring from the note's source, its strength set by the note's loudness. While the note keeps sounding, its source MUST also send out a **steady, gentle wave** whose strength follows the note's current loudness. That wave is clearly weaker than a start ring, so a held chord keeps a slowly moving interference pattern, and each start still stands out as a stronger ring (the user's answer to Q1, option B). When the note stops, its steady wave stops being fed and fades away like a ring.
- **FR-005**: Rings MUST spread outward at a steady speed and fade smoothly to nothing within their lifetime, set in seconds so the look is the same at every frame rate.
- **FR-006**: Where waves from different sources overlap, they MUST be added together, so they reinforce and cancel each other (interference).
- **FR-007**: The combined wave MUST be drawn as a **lit water surface** (the user's answer to Q2, option B):
  - **The surface:** the waves are the height of the surface.
  - **The color:** the wave height picks the color from the chosen colormap.
  - **The lighting:** a fixed light shades the slopes, with highlights where the surface faces the light and darker sides where it faces away, so the rings look like real ripples on water.
  - **Calm water:** it is one even color, the colormap's middle.
  - **Limits:** the colors and the shading MUST never pass the ends of the colormap or white, however many waves overlap.
- **FR-008**: At most a set number of the loudest notes MUST be sources at a time (the *Number of sources* setting). Its default and range, and those of the other Ripples settings, are fixed in planning; every setting MUST have a default that gives a good picture with no changes.
- **FR-009**: The Ripples settings MUST be in their own "Ripples" group on the page, shown only for Ripples (the project's hide-not-grey rule). Shared settings that don't apply to Ripples MUST be hidden.
- **FR-010**: The server MUST refuse a Ripples setting outside its range with a clear message, before the music file is read, and MUST echo the accepted values with the job's other settings, for every image type.
- **FR-011**: Every other image type's frames MUST be unchanged by this feature, byte for byte.
- **FR-012**: The result MUST be the same whether frames are made one at a time or several at once. On one computer the same file and settings MUST give the same frames every time.
- **FR-013**: Ripples frames MUST be made in a way that keeps the time per frame no more than that of Contour on a computer with a graphics card (SC-003). On a computer whose graphics card cannot be used, the program MUST either make the same frames more slowly or refuse with a clear message; it MUST NOT fail with an unexplained error.
- **FR-014**: Videos exported from the frames MUST show the ripples exactly as the frames do.

### Key Entities

- **Wave source**: one sounding note. It has a place (from its letter), a wavelength (from its pitch) and a strength (from its loudness).
- **Ring**: a wave sent out by a source at a moment (a note start). It has its start time, its strength and its source; its radius grows with time and its strength fades over its lifetime.
- **Ripples settings**: Number of sources, ring lifetime, and the others fixed in planning, each with a range and a default.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: For a single note started once, a ring is visible in the frames after the start and has faded to nothing within the ring lifetime (±1 frame), at any frame rate.
- **SC-002**: For two notes sounding together, the picture where their waves overlap differs from the sum of the two single-note pictures' brightness only in the expected interference bands. Checked by comparing with each note drawn alone.
- **SC-003**: Making Ripples frames for a 30-second file takes no longer than making Contour frames for the same file and settings, on a computer with a graphics card.
- **SC-004**: A note always starts its rings at the same place, its letter's place, within 1 pixel, in 100% of the frames checked.
- **SC-005**: The frames of the other nine image types are identical, byte for byte, to those made before this feature.
- **SC-006**: A user can choose Ripples and get frames with no settings changed, and the default picture shows rings that follow the note starts of the music.

## Assumptions

- **Fills the picture**: the waves fill the whole picture, like Contour, so Ripples has no separate background color (the Background group is hidden for it, as for Contour), and glow and trails (feature 051) do not apply.
- **Note starts**: the program's existing note starts (those used by Rhythm Circles) are used for the start of each ring, and the existing note values for the loudness.
- **Notes drawn**: the 84 notes of the 12-letter, 7-octave grid used by the other pictures; the place is set by the letter (12 places) and the wavelength by the octave and letter.
- **Wave speed**: all rings spread at the same speed, a fixed part of the picture size per second, so the look doesn't change with the picture size. It may become a setting in planning.
- **No reflections**: rings leave the picture at its edges; they don't bounce back.
- **Graphics card**: the user's computer has a graphics card. What happens without one (a slower drawing of the same picture or a clear refusal) is decided in planning (FR-013); either is acceptable.
- **Tests on other computers**: pictures drawn on a graphics card can differ very slightly between computers, so the Ripples pictures are checked within a small tolerance and by their structure (where the rings are, their sizes, symmetry), not byte for byte. The other types keep their exact checks.
- **No 3D export**: Ripples doesn't write OBJ files.
- **Settings not kept** across page reloads (no page setting is today).
