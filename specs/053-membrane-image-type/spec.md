# Feature Specification: Membrane image type

**Feature Branch**: `053-membrane-image-type` (work stays on `main`; nothing is committed unless asked)

**Created**: 2026-12-02

**Status**: Implemented (2026-12-03, not committed)

- **Revision 1:** the drumhead is the whole picture and its edges reflect. Each source is drawn with its mirror images across the four edges and the four corners (research Decision 3). Later bounces are not drawn. The first build's round rim (a reflection table, a darkened outside) was removed.
- **Fade:** a train fades as `(1 - age / lifetime)^4`, counted at its middle, as a Ripples ring does at its front. It is faster than the prototype's fade, which was the missing fade by age.
- **Measured:**
  - SC-001: the middle steps within 1 px once the train has grown in (2 wavelengths).
  - SC-002 and SC-003: tested.
  - SC-004: 6.0 s for 900 frames, against Contour's 12.6 s (revision 1; research Decision 6).
  - SC-005: the 11 other types are identical (`verify_frames-output.txt`).
  - SC-007: the first reflection returns after twice the distance to the nearest edge.
- **SC-006 waits for the user:** the review clip is `mem-a3.mp4` in the scratchpad (almost2.wav 20-28 s, Blues).

**Input**: User description: "Add a new image type "Membrane" that looks like the vibrating surface of a drum, built from the dispersion prototype made while tuning Ripples (feature 052, revision 3; scratchpad prototype ripproto.py variant "disperse"). Like Ripples, the notes are sources on the circle of fifths with a wavelength set by pitch, drawn on the GPU with moderngl with a numpy fallback, lit and colored by the colormap. The difference is how a note start spreads: instead of one ring, each start becomes a group of crests that spreads at a steady speed and widens as it goes (dispersion, as in deep water: longer crests lead, shorter ones trail), so one start turns into a widening train of several rings; there are no fixed calm bands, so nothing appears to speed up. The user compared videos and said Ripples "looks more like water" while the dispersion version "looks more like a vibrating membrane, like the surface of a drum", and wants both as separate image types. It should reuse the Ripples pipeline (profiles per source, the shader, lighting, held-note steady waves) as much as possible. Known prototype issues: the fade by age was left out (rings stayed strong too long), and the finest crests of the highest notes may flicker."

## Background

- **Where it came from:** while tuning Ripples (feature 052), several ways of making the rings less regular were tried.
  - **Bumpy rings:** rejected.
  - **Every other crest faster:** kept for Ripples, with the faster crests weaker.
  - **Dispersion:** each start becomes a widening train of rings.
- **The user's verdict:** the user watched videos of each. Ripples "looks more like water". The dispersion version "looks more like a vibrating membrane, like the surface of a drum". The user wants both, as separate image types.
- **What Membrane reuses from Ripples:** the sources on the circle of fifths, the wavelength by pitch, the steady wave of held notes, the lit surface colored by the colormap, and the graphics-card drawing with its slower fallback.
- **What differs:** what a note start sends out.

## Clarifications

### Session 2026-12-03

- Q: Does the drum have a rim? → A: B, a round rim that reflects the waves back (FR-007).

### Revision 1 (2026-12-03, after the first build)

- The user: "I wasn't expecting the circle viewport. I'd prefer to take up the whole rectangle." The drumhead is now the whole picture, and its four edges are the reflecting rim (FR-007 rewritten). The round disc, its darkened outside and the reflection table were removed.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A note start sets the surface ringing (Priority: P1)

A user picks **Membrane** and makes frames for a piece. When a note starts, a train of rings spreads from that note's place, like the surface of a drum just struck:
- the train moves out at a steady speed and grows wider as it goes, so one start becomes several rings;
- its outer rings are wider apart than its inner ones;
- the train fades away within its lifetime.

Where trains from different notes cross, they interfere as in Ripples.

**Why this priority**: This is the picture itself.

**Independent Test**: Make frames for a file with one note that starts once. Follow its train:
- it moves out at a steady speed;
- it holds more rings as it goes, wider apart at the outside;
- it is gone at its lifetime.

**Acceptance Scenarios**:

1. **Given** a single note that starts once, **When** frames are made, **Then** a group of rings spreads from the note's place, its middle moving out at a steady speed (the same distance each frame, within a pixel, measured on the group, not on single crests).
2. **Given** that group, **When** time passes, **Then** it becomes wider and holds more rings, and the spacing of its rings grows from its inner edge to its outer edge.
3. **Given** that group, **When** time passes, **Then** it grows fainter steadily, never brightening again on its way out, and is gone at its lifetime with no sudden cut-off.
4. **Given** any frame, **When** single crests are followed, **Then** they move smoothly between frames. They never jump back and forth from one frame to the next (no flicker), even for the highest notes.
5. **Given** a held chord, **When** frames are made after its start trains have passed, **Then** a gentle steady wave from its notes keeps moving outward while it sounds, as in Ripples, and fades after the chord stops.
6. **Given** two notes, **When** their trains overlap, **Then** they reinforce and cancel each other, a pattern neither makes alone.
7. **Given** a train that reaches an edge of the picture, **When** frames are made, **Then** it comes back upside down at the same speed and crosses the outgoing waves.

---

### User Story 2 - The same harmony map as Ripples (Priority: P1)

As in Ripples:
- a note's waves come from its letter's place on the circle of fifths;
- higher notes have finer crests;
- louder starts make stronger trains.

**Why this priority**: The picture has to be about the music, and match Ripples so that the two types can be compared directly.

**Independent Test**: For the same file, the sources of Membrane and Ripples are at the same places, and the crests of the same note have the same spacing in the middle of a train as in a Ripples ring.

**Acceptance Scenarios**:

1. **Given** a note, **When** it is drawn, **Then** its source is at the same place as in Ripples.
2. **Given** the same note in Ripples and Membrane, **When** a start is drawn, **Then** the crest spacing in the middle of the Membrane train equals the Ripples wavelength of that note.
3. **Given** a louder and a quieter start, **When** they are drawn, **Then** the louder one's train has more contrast.

---

### User Story 3 - Chosen on the page like any other type (Priority: P2)

The user chooses Membrane from the image type list, sets its few settings, and gets frames and a video like any other type.

**Why this priority**: The picture has to be reachable in the normal way.

**Independent Test**: On the page, choose Membrane. Its own settings group is shown and the settings of other types are hidden. Create frames makes frames that can be watched and exported as a video.

**Acceptance Scenarios**:

1. **Given** the settings page, **When** the image type list is opened, **Then** Membrane is in it, after Ripples, with help text that says how it differs from Ripples.
2. **Given** Membrane is chosen, **When** the settings are shown, **Then** a "Membrane" group with its settings is shown, plus the shared settings that apply (colormap, Held notes), and nothing else.
3. **Given** the frames, **When** they are exported as a video, **Then** the video shows exactly the frames.

---

### User Story 4 - Fast enough to use on a whole song (Priority: P2)

**Independent Test**: Time making frames for a 30-second file with Membrane, Ripples and Contour at the same size and frame rate.

**Acceptance Scenarios**:

1. **Given** a computer with a graphics card, **When** Membrane frames are made, **Then** they take no longer than Contour frames for the same file and settings.
2. **Given** a computer whose graphics card cannot be used, **When** Membrane frames are made, **Then** the same pictures are made more slowly, with a warning in the log, as for Ripples.

---

### Edge Cases

- **Rapid repeated starts:** a trill or fast repeated chords start many trains. They overlap, but the surface never washes out to the ends of the colormap or to white.
- **A start very near the end of its lifetime, or one just made:** a train is never visible ahead of its start (nothing before the note begins), and it is soft right at its source.
- **The highest notes:** their crests at the inner edge of a train are the finest. They are never finer than the picture can show without flicker (FR-006).
- **The lowest notes:** at least a couple of crests of their train are inside the picture.
- **Silence at the start:** the first frames are calm, not blank or an error.
- **Picture shape:** wide, tall and square pictures all show the full circle of sources, and the waves fill the whole picture.
- **Sources near an edge:** a source close to an edge sends its reflection back almost at once; it is still soft right at the source and never brighter than the ends of the colormap (FR-006).
- **Corners:** a wave reflected by two edges comes back the right way up. Where reflections meet, the surface still never passes the ends of the colormap or white.
- **Settings sent with another type:** the Membrane settings are checked and echoed for every type and ignored by the others.
- **Bad values:** a Membrane setting outside its range is refused with a clear message before the music file is read.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The program MUST offer a new image type **Membrane** (`membrane`), placed last in the list of image types (after Ripples), with help text.
- **FR-002**: The sources, their places, the wavelength of each note, the choice of the loudest notes, the held notes' steady wave, the lighting and the coloring MUST be the same as in Ripples (feature 052). Only what a note start sends out differs.
- **FR-003**: A note start MUST send out a **train of crests** (dispersion):
  - **Its middle:** moves out from the source at the same steady speed as a Ripples ring.
  - **Its width:** grows in proportion to the distance it has travelled (plus a minimum of about one wavelength), so it holds more crests as it goes.
  - **Its crests:** within the train, the crest spacing grows steadily from the inner edge to the outer edge, and in the middle it equals the note's wavelength.
  - **Its strength:** set by the start's loudness.
- **FR-004**: A train MUST fade smoothly and steadily, never brightening again on its way out, and be gone at the lifetime. This includes the fade by age that the prototype left out.
- **FR-005**: The crests MUST move smoothly from frame to frame: no crest moves more than a third of its own spacing between two frames at 30 frames a second or more. This holds for every note, including the finest crests of the highest notes. Where a crest would be too fine, the train is softened there instead.
- **FR-006**: The surface MUST never pass the ends of the colormap or white, however many trains overlap.
- **FR-007**: The surface MUST be a drumhead that fills the whole picture, whose edges reflect (the user's choice, Q1 = B, revised to the whole rectangle).
  - **Reflection:** a train that reaches an edge bounces back, upside down (a crest comes back as a trough, as on a drumhead fixed at its edge). It keeps its speed and its crest spacing, and crosses the outgoing waves, interfering with them. A wave reflected by two edges (at a corner) comes back the right way up.
  - **Held notes too:** the steady wave of a held note also reflects, so held chords can form standing patterns on the drum.
  - **Fading:** a reflected train keeps fading by its age as in FR-004, and never grows stronger by bouncing.
  - **Still at the edges:** on an edge, a wave and its reflection cancel.
- **FR-008**: The Membrane settings MUST be in their own "Membrane" group on the page, shown only for Membrane (hide-not-grey). Shared settings that don't apply MUST be hidden; Background, glow and trails don't apply.
  - **Number of sources:** 1 to 12, default 6, as Ripples.
  - **Ring lifetime:** 1 to 8 s, default 3, as Ripples.
  - **Spread:** how fast a train widens, with a range and default fixed in planning so the default picture matches the prototype the user liked.
- **FR-009**: The server MUST refuse a Membrane setting outside its range with a clear message, before the music file is read, and MUST echo the accepted values for every image type.
- **FR-010**: Every other image type's frames, Ripples included, MUST be unchanged by this feature. The CPU-drawn types MUST be identical byte for byte; Ripples MUST be identical on the same computer.
- **FR-011**: The same file and settings MUST give the same frames every time on one computer, whether frames are made one at a time or several at once.
- **FR-012**: With a graphics card, Membrane frames MUST take no longer than Contour frames. Without one, the same pictures MUST be made more slowly (with a warning), never an unexplained error.

### Key Entities

- **Train**: what one note start sends out. It has the start's time, note and strength. Its middle moves at the wave speed, its width grows with the distance, and its strength fades over the lifetime.
- **Membrane settings**: Number of sources, Ring lifetime and Spread, each with a range and a default.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: For a single start, the middle of its train moves the same distance every frame, within 1 pixel, over its whole lifetime. That is, it never appears to speed up (the problem seen with fast crests in Ripples).
- **SC-002**: For a single start, the train's strength falls in every frame, never rising by more than 1%, and is 0 at the lifetime (±1 frame) at 10, 30 and 60 frames a second.
- **SC-003**: Between two frames at 30 frames a second, no crest of any note moves more than a third of its spacing.
- **SC-004**: Making Membrane frames for a 30-second file takes no longer than Contour frames, on a computer with a graphics card.
- **SC-005**: The frames of every other image type are unchanged (FR-010).
- **SC-007**: For a single start, the first reflection reaches the source again at the time the wave speed predicts (twice the distance to the nearest edge, ±1 frame), and on an edge the direct wave and its reflection cancel.
- **SC-006**: With no settings changed, the default Membrane picture looks like the dispersion prototype the user approved. The user confirms by watching the same clip.

## Assumptions

- **The approved look is the starting point:** the prototype video (`rip-disperse.mp4`, almost2.wav 20-28 s, Blues) is the look to reproduce, with its two known issues fixed (the fade by age, and flicker in the finest crests), plus the reflecting edges, which the prototype did not have.
- **The reflecting edges are not a setting:** Membrane always has them. A setting to turn them off can be added later if wanted.
- **Fills the picture:** like Ripples, it has no background color, glow or trails.
- **Note starts and loudness:** the same as Ripples (the starts of Rhythm Circles and the Energy graphs).
- **Shared code:** Membrane and Ripples may share most of their drawing. Ripples' pictures must not change because of that (FR-010).
- **Tests within a tolerance:** pictures drawn on the graphics card are checked within a small tolerance against the slower drawing, as for Ripples.
- **No 3D export.**
- **Settings not kept** across page reloads.
