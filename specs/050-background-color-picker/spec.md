# Feature Specification: Background color picker

**Feature Branch**: `050-background-color-picker` (work stays on `main`; nothing is committed unless asked)

**Created**: 2026-11-29

**Status**: Implemented (2026-11-29). Not committed.

- On the page the Background is its own group, last, shown for the nine types and **hidden** for Contour (the project hides controls a picture does not use rather than greying them out, and a test enforces it), so FR-006's "unavailable" is met by hiding; the help says Contour has no background. The color chooser and hex text are hidden while "Default background" is ticked.
- The default leaves all 660 frames of the 041 check identical (`verify_frames-output.txt`).

**Input**: User description: "for the image types that have a background color (which I think is all of them except contour), create a color-picker app so the user can pick their own color if they want."

## Background: which pictures have a background today

| Image type | Background today |
|------------|------------------|
| Contour | none: the colormap fills the whole picture |
| Decay, Decay Exp, Polar chords, Chromatic Decay, Rhythm Circles | the middle color of the chosen colormap |
| Chromatic Wireframe, Polychord, Spirograph | black |
| Energy graphs | dark grey |

The user was right: every image type except Contour has a background.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Pick a background color for the pictures (Priority: P1)

A user who has chosen one of the nine image types with a background opens a color picker on the settings page and picks a color, for example white for printing or a dark blue to match a video. When the pictures are made, every frame's background is that color instead of the type's usual one. Nothing else in the picture changes.

**Why this priority**: This is the whole request. Without it nothing new is offered.

**Independent Test**: Choose Decay, pick pure red, and make the pictures. Every pixel the picture leaves empty is red, and the rings keep their colormap colors.

**Acceptance Scenarios**:

1. **Given** the Polychord type and a picked color of white, **When** the pictures are made, **Then** every frame's background is white where it used to be black.
2. **Given** the Decay type and a picked color, **When** the pictures are made, **Then** the background is the picked color and the edges of the rings blend into it smoothly, as they now blend into the middle color.
3. **Given** a picked color, **When** a video is exported from the frames, **Then** the video shows the same background.

---

### User Story 2 - Keep the usual background unless I choose otherwise (Priority: P1)

A user who never touches the picker gets exactly the pictures they get today. A user who has picked a color can go back to the type's own background in one step.

**Why this priority**: The request says "if they want". The current pictures must not change for anyone who doesn't use the picker.

**Independent Test**: Make pictures for every type with the picker left alone and compare them with pictures made before the feature. They are the same pixel for pixel.

**Acceptance Scenarios**:

1. **Given** the picker left at its default, **When** pictures of any type are made, **Then** they match the pictures made before this feature.
2. **Given** a picked color, **When** the user chooses "Default background", **Then** the type's own background (middle color, black or dark grey) is used again, and the picker shows that the default is in use.

---

### User Story 3 - Only offer the picker where it means something (Priority: P2)

With Contour chosen, the picker is not offered (it is hidden or disabled, with a note that Contour has no background), so the user isn't misled into thinking it does something.

**Why this priority**: It prevents confusion, but the feature works without it.

**Independent Test**: Switch the image type between Contour and Decay. The picker is unavailable for Contour and available for Decay, and the picked color is kept while switching.

**Acceptance Scenarios**:

1. **Given** Contour is chosen, **When** the settings page is shown, **Then** the background picker can't be used and says why.
2. **Given** a color picked for Decay, **When** the user switches to Contour and back, **Then** the picked color is still selected.

---

### Edge Cases

- **A background equal to a colormap color**: a background that matches some of the drawing's colors (for example white with a colormap that ends in white) hides those parts. This is allowed; the picker doesn't refuse any color.
- **Energy graphs' labels and white edges**: the title, octave labels and key names are drawn in a light ink color, and the boxes have white edges. On a very light background they may be hard to read. They keep their colors (see Assumptions).
- **Chromatic Wireframe**: the background also fills the area below each line to hide the lines behind it. That fill uses the picked color too, so the hidden-line effect still works.
- **A badly formed color** sent to the server (not a 6-digit hex color like `#1a2b3c`) is refused with a clear message before the file is read, like the other settings.
- **OBJ export** (Contour and Wireframe 3D files) has no background, so the picked color doesn't affect the .obj files. It does affect the PNGs made alongside them.
- **Contour with a color sent anyway** (for example by a direct request): the color is ignored and Contour's pictures don't change.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The settings page MUST offer a background color picker. The user can choose any color, either visually (a color chooser) or by typing a hex value.
- **FR-002**: The picker MUST start at "Default background", meaning each type's current background is used.
- **FR-003**: When a color is picked, every frame of Decay, Decay Exp, Polar chords, Chromatic Decay, Rhythm Circles, Chromatic Wireframe, Polychord, Spirograph and Energy graphs MUST use it everywhere that type now uses its background color, including where drawn parts blend or fade into the background.
- **FR-004**: The picked color MUST NOT change any other color in the picture (rings, bars, lines, boxes, labels, edges).
- **FR-005**: With the default left in place, the pictures of every type MUST match today's pictures exactly.
- **FR-006**: For Contour the picker MUST be unavailable, with a note saying Contour has no background. A color sent with Contour MUST be ignored.
- **FR-007**: The user MUST be able to return to "Default background" in one action.
- **FR-008**: The server MUST refuse a background value that is neither "default" nor a 6-digit hex color, with a clear message, before the music file is read. It MUST echo the accepted value back, as it does for the other settings.
- **FR-009**: The picked color MUST be kept when the image type or colormap is changed on the page.
- **FR-010**: The page's help MUST explain the setting, list which types it affects, and say what each type's default background is.

### Key Entities

- **Background color setting**: either "default" (use the type's own background) or one color (red, green and blue, 0–255 each, written as a hex value). It is sent with each request and applies to every frame of that request.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user can pick a background color and see it in their pictures in under 30 seconds, with no other steps.
- **SC-002**: With a picked color, 100% of the pixels each of the nine types now paints in its background color are painted in the picked color instead.
- **SC-003**: With the default, 100% of pictures for all ten types are identical to those made before the feature.
- **SC-004**: Every badly formed background value is refused before any work starts, with a message that says what is allowed.

## Assumptions

- "App" means a color picker control on the existing settings page, not a separate program.
- One setting covers whichever type is chosen; it doesn't remember a color per type. Each type keeps its own default.
- Labels, ink and edge colors (Energy graphs' text and white edges) don't change with the background. A user who picks a light background accepts that light text may be harder to read. This could be revised later.
- The color is chosen without transparency; pictures stay opaque.
- The setting lives with the other picture settings (the colormap group), not with a single type's group.
- The picked color doesn't need to survive a page reload unless the page already keeps other settings across reloads, in which case it is kept the same way.
