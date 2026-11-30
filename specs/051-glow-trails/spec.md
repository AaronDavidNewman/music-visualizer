# Feature Specification: Glow and trails for Spirograph and Polychord

**Feature Branch**: `051-glow-trails` (work stays on `main`; nothing is committed unless asked)

**Created**: 2026-11-29

**Status**: Implemented (2026-11-29). Not committed.

- **Defaults on:** Glow 50%, Trail 1 s (the user's choice B). With both 0, all frames are byte-identical, and the other types are identical with the defaults (`verify_frames-output.txt`).
- **Tuned by eye:** the trail's half-life is a sixth of the trail length, and the glow gain is 2 (research Decisions 2 and 5).
- **SC-004 is met by Spirograph (1.2×) and narrowly missed by Polychord (2.1×).** Polychord's own drawing is so cheap that the effect's fixed per-pixel work weighs more (research Decision 5).
- **On the page:** both settings are sliders with "off" at 0.

**Input**: User description: "Add glow and trails to the Spirograph and Polychord image types. Trails: each frame keeps a fading copy of the previous frames, so moving lines leave a trail that fades away over time. Glow: bright lines get a soft bloom/halo around them. The user wants these two types to look more interesting as visuals to accompany music."

## Background

- **Spirograph** draws the loudest notes of the last few frames as spirograph curves, on black. It already shrinks and dims older notes (the History fade), but each picture is drawn fresh: nothing of an earlier picture stays on screen.
- **Polychord** draws a chain of links, copied around the center and turning with time, on black. Each picture is also drawn fresh.
- Both are drawn as thin, flat, sharp lines. They look clean but flat, and the motion from frame to frame is lost once a picture is replaced.
- Both have a background that is black by default and can be picked (feature 050).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Trails: motion leaves a fading trace (Priority: P1)

A user making a video for a piece of music chooses Polychord and turns on trails. As the figure turns and changes, each picture keeps a fading copy of the pictures before it, so the turning links sweep out ghostly arcs that fade away. With Spirograph, the curves of earlier moments linger and dissolve instead of vanishing.

**Why this priority**: Trails turn separate still pictures into visible motion. That is the biggest change in how the video feels.

**Independent Test**: Make Polychord frames with trails on and a steady rotation. A frame shows the current figure at full strength, and fainter copies at the angles of the frames before it, fainter the older they are. Turn trails off and the same frame shows only the current figure.

**Acceptance Scenarios**:

1. **Given** trails on with a given length, **When** frames are made, **Then** each frame shows the lines of earlier frames, dimmer the older they are, and the lines of a frame have faded to nothing (indistinguishable from the background) after a time set by the length.
2. **Given** the same music and trail length, **When** frames are made at two different frame rates, **Then** a trail fades over the same number of seconds in both.
3. **Given** a picked background color, **When** trails fade, **Then** they fade into that background color, not into black.
4. **Given** the first frame of the file, **When** it is drawn, **Then** it has no trail (there is nothing before it).

---

### User Story 2 - Glow: lines get a soft halo (Priority: P1)

The user turns on glow. Every line gets a soft halo of its own color around it, brightest next to the line and fading outward, so the picture looks lit like neon rather than drawn with a pen.

**Why this priority**: Glow is the other half of the request and works on its own, even without trails.

**Independent Test**: Make one Spirograph frame with glow off and one with glow on. With glow on, pixels next to each line (where the background was) are tinted with the line's color, the tint fades with distance from the line, and the lines themselves are still there.

**Acceptance Scenarios**:

1. **Given** glow on, **When** a frame is made, **Then** the background next to every line is tinted by that line's color, more strongly closer to the line.
2. **Given** a stronger glow setting, **When** the same frame is made, **Then** the halo is brighter than with a weaker setting.
3. **Given** glow on and a small and a large picture size, **When** frames are made, **Then** the halo is the same size relative to the picture (it does not look thinner on a large picture).
4. **Given** glow and trails both on, **When** frames are made, **Then** the trails glow too.

---

### User Story 3 - On by default, and today's look still available (Priority: P2)

A user who chooses Spirograph or Polychord gets glow and trails straight away (Glow 50%, Trail 1 second). A user who wants the old flat look sets both to 0 and gets exactly today's pictures.

**Why this priority**: The point of the feature is better-looking pictures without extra steps, but the old look must stay reachable.

**Independent Test**: Make frames with the defaults: they glow and trail. Make frames with both at 0 and compare them with frames made before the feature: identical pixel for pixel.

**Acceptance Scenarios**:

1. **Given** the settings left alone, **When** Spirograph or Polychord frames are made, **Then** they have Glow 50% and a 1-second trail.
2. **Given** glow 0 and trail 0, **When** frames are made, **Then** they are identical to frames made before the feature.
2. **Given** the settings page, **When** the image type is Spirograph or Polychord, **Then** the glow and trail settings are shown; **When** it is any other type, **Then** they are hidden.

---

### Edge Cases

- **Very long trails**: with the longest trail, a busy passage could fill the picture with faded lines. Trails always fade to the background in a bounded time (the longest setting), so the picture clears after a quiet passage.
- **Silence**: when the music is silent and nothing new is drawn, the remaining trail keeps fading until the picture is just the background.
- **Overlapping lines**: where a trail or a glow overlaps a line or another halo, the result never becomes brighter than white, and colors don't turn into flat white blobs at the default settings.
- **Light picked background**: glow adds light, so on a very light background it is barely visible. This is allowed; the help says so.
- **Spirograph's own history**: Spirograph already draws older notes smaller and dimmer. Trails are separate and add on top of it: they keep the pixels of earlier pictures, not earlier notes.
- **Frames made in parallel**: frames are drawn several at a time today. Trails depend on earlier frames, so the result must be the same as if the frames were drawn one after another.
- **Bad values sent to the server**: a glow or trail value outside its range is refused with a clear message before the music file is read, like the other settings.
- **Other image types**: values sent with any other type are ignored, and their pictures don't change.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Spirograph and Polychord MUST each support a **Trail length** setting, in seconds, from 0 (no trail) up to a maximum of 4 seconds. The length is the time after which a frame's lines have faded into the background (are no longer visible).
- **FR-002**: With a trail, each frame MUST show the frame's own lines at full strength over the faded pictures of the frames before it, each earlier picture dimmer the older it is, fading smoothly (not in visible steps) toward the background color.
- **FR-003**: The trail fade MUST be set in seconds, so that it looks the same at every frame rate.
- **FR-004**: Spirograph and Polychord MUST each support a **Glow** setting from 0 (no glow) to 100%. With glow, every line (including trails) MUST get a soft halo of its own color that fades with distance, sized relative to the picture.
- **FR-005**: Glow and trails MUST never make a pixel brighter than full white, and MUST NOT change the drawn lines' own colors.
- **FR-006**: With Glow 0 and Trail length 0, frames MUST be identical to those made before this feature.
- **FR-007**: The defaults MUST be **Glow 50%** and **Trail length 1 second**, on the page and when a request doesn't send the settings, so that the two types look better out of the box (the user's choice, option B). Their default pictures therefore change; setting both to 0 gives today's pictures exactly (FR-006).
- **FR-008**: The settings page MUST show Glow and Trail length when Spirograph or Polychord is chosen and hide them for every other type, with help text explaining each.
- **FR-009**: The server MUST refuse glow or trail values outside their ranges, with a clear message, before the music file is read, and MUST echo the accepted values with the job's other settings.
- **FR-010**: The result MUST be the same whether frames are drawn one at a time or several at once.
- **FR-011**: Videos exported from the frames MUST show the glow and trails exactly as the frames do.

### Key Entities

- **Glow setting**: a strength from 0 to 100%. 0 means no glow.
- **Trail length setting**: a time in seconds, from 0 to 4. 0 means no trail.
- Both apply to every frame of the request, for Spirograph and Polychord only.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: With trails on, a line drawn in one frame is still visible in the following frames and has disappeared into the background within the trail length (±1 frame), at any frame rate.
- **SC-002**: With glow on, every line has visible color in the background pixels next to it, and the halo's size relative to the picture differs by no more than 10% between the smallest and largest picture sizes.
- **SC-003**: With both settings at 0, 100% of Spirograph and Polychord frames are identical to those made before the feature, and the frames of the other eight types are identical with any values.
- **SC-004**: Making frames with glow and trails on takes no more than twice as long as making them with both off.
- **SC-005**: A user can turn on glow and trails and see the result in their pictures with no steps other than setting the two values.

## Assumptions

- The two settings are shared by Spirograph and Polychord (one Glow, one Trail length on the page), in their own settings group, as other settings used by several types are.
- Trails keep the earlier *pictures* (pixels), not the earlier notes, and fade them toward the background color, picked or default.
- Glow color is the line's own color; there is no separate glow color setting.
- Other image types are not changed by this feature; they could get glow and trails later.
- OBJ export doesn't apply: neither type writes 3D files.
- The settings are not kept across page reloads (no page setting is today).
