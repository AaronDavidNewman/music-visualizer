---
description: "Task list for feature 051, glow and trails for Spirograph and Polychord"
---

# Tasks: Glow and trails for Spirograph and Polychord

**Input**: Design documents from `specs/051-glow-trails/` (plan.md, spec.md, research.md, data-model.md, contracts/glow-trails.md, quickstart.md)

**Tests**: included. The constitution's quality gates and the project's habit call for tests with every feature.

## Phase 1: Setup

- [X] T001 Create `specs/051-glow-trails/tools/verify_frames_051.py`: a wrapper around `specs/041-code-readability-docs/tools/verify_frames.py` that compares against `specs/050-background-color-picker/tools/baseline-frames-050.json` (read only, never written). It runs two passes: (a) every case with `glow=0, trail=0` sent (all 11 must match); (b) every case with the defaults (the 9 cases other than spirograph and polychord must match, and those two are reported as "changed, expected"). Run pass (a) before any code change (the server ignores unknown fields) and save the output to `specs/051-glow-trails/verify_frames-before.txt`

## Phase 2: Foundational (blocks all stories)

- [X] T002 Add the aliases `LineLayer` (`(height, width, 4)` float32: red, green, blue 0–255 and the coverage 0–1, made by `spirograph._frame` / `polychord._frame` with `transparent=True`) and `PictureOffsets` (`(height, width, 3)` float32: a picture minus its background, signed −255 to 255, made by `glow_trails.compose` / `fade` / `glow`) with Shape / Meaning / Made by in `backend/app/services/array_types.py`
- [X] T003 Create `backend/app/services/glow_trails.py` with an `Order of operations` docstring. It holds `GLOW_MESSAGE = "The glow must be a number from 0 to 100."`, `TRAIL_MESSAGE = "The trail length must be a number of seconds from 0 to 4."`, `DEFAULT_GLOW = 50.0`, `DEFAULT_TRAIL = 1.0`, `MAX_GLOW = 100.0`, `MAX_TRAIL = 4.0`, `FADE_OFFSET = 17.0`, `GLOW_SIGMA_DIVISORS = (100, 30)`, `GLOW_WEIGHTS = (0.6, 0.4)` and `GLOW_GAIN = 3.0`, and these:
  - `GlowTrails` (frozen: `glow: float`, `trail: float`), `NO_GLOW_TRAILS = GlowTrails(0.0, 0.0)` and `DEFAULT_GLOW_TRAILS`.
  - `check_glow`, `check_trail` and `check_glow_trails` (refuse bools, NaN, infinities and values out of range).
  - `keep_factor(trail, frame_rate) = 0.5 ** (4 / (frame_rate * trail))`.
  - `fade(offsets, keep)`: each magnitude `v` becomes `max(0, (v + 17) keep - 17)`, keeping its sign.
  - `compose(layer, background, under) = alpha (C - B) + (1 - alpha) under`.
  - `glow(offsets, alpha, strength, height)`:
    - two `scipy.ndimage.gaussian_filter` blurs with sigma `height / 100` and `height / 30` on the image axes;
    - `g = strength * GAIN * (0.6 b1 + 0.4 b2)`;
    - a screen in the offset's direction, `o + g (1 - o / room)`, where `room` is `255 - B` (positive) or `B` (negative), weighted by `1 - alpha`;
    - the result is the new offsets.
  - `write_glow_frames(draw_picture, draw_layer, count, directory, background, settings, frame_rate)`:
    - **0/0:** today's threaded draw-and-save loop with `draw_picture`.
    - **Otherwise:** batches of `SAVE_WORKERS * 4`: draw the layers in parallel (`pool.map`, in order), apply the fade, compose and glow in frame order, and save the batch in parallel.
    - `frame_rate` is required when `trail > 0`.
- [X] T004 [P] Write `backend/tests/test_glow_trails.py`, testing:
  - the checks;
  - `keep_factor`;
  - that `fade` takes 255 to 0 in exactly `round(frame_rate * trail)` frames (±1) at 10, 30 and 60 fps, and never changes a sign;
  - that `compose` keeps the color exactly where alpha is 1 and gives `under` where alpha is 0;
  - that `glow` stays within the room (never past 255 or 0), is 0 where alpha is 1, scales with the height (the halo's relative size is within 10% at 400 and 800 high), is 0 for strength 0 and is larger for a larger strength;
  - that `write_glow_frames` gives the same pixels with 1 worker as with several.

## Phase 3: User Story 1 + 2 (P1): trails and glow on the two types

**Goal**: both types draw with a trail and a glow when asked.

**Independent test**: Polychord with `GlowTrails(0, 1)` shows faded copies of earlier frames. Spirograph with `GlowTrails(50, 0)` has tinted pixels next to its lines. Both with `NO_GLOW_TRAILS` give the same pixels as before.

- [X] T005 [P] [US1] `backend/app/services/spirograph.py`:
  - `_frame(..., transparent: bool = False)`: True draws on a figure with facecolor alpha 0 and returns the `LineLayer` (RGBA, with the alpha divided by 255).
  - `write_spirograph_frames(..., frame_rate: float | None = None, glow_trails: GlowTrails = NO_GLOW_TRAILS)` uses `write_glow_frames`.
  - Update the docstrings and the Order of operations (a new step 8: the glow and trails).
- [X] T006 [P] [US1] `backend/app/services/polychord.py`: the same for `_frame` and `write_polychord_frames(..., glow_trails: GlowTrails = NO_GLOW_TRAILS)`, using its own `frame_rate`
- [X] T007 [US1] `backend/app/services/frame_rendering.py`:
  - `write_frames(..., frame_rate: float | None = None, glow_trails: GlowTrails = NO_GLOW_TRAILS)` checks `glow_trails` before anything is written.
  - It passes `glow_trails` (and `frame_rate` to Spirograph) to the two writers only.
  - Update the docstring and Order of operations step 4.
- [X] T008 [US1] `backend/app/routers/jobs.py`:
  - `_parse_glow(text, sent)` and `_parse_trail(text, sent)`: 400 with the messages before the file is read; not sent means 50 and 1.
  - The Form fields `glow` and `trail`.
  - Pass `frame_rate=fps` and `glow_trails=GlowTrails(...)` to `write_frames`.
  - Echo `"glow"` and `"trail"`.
  - Update the module's Order of operations.
- [X] T009 [US1] `backend/app/services/image_types.py`: a pipeline-overview line under DRAW about the glow and trails (Spirograph and Polychord; feature 051)
- [X] T010 [US1] Extend `backend/tests/test_glow_trails.py` with writer tests (small frames), checking:
  - both writers with `NO_GLOW_TRAILS` are byte-identical to the frames of the old path;
  - with a trail, frame 1 holds dimmed pixels of frame 0 where frame 1 draws nothing;
  - frame 0 equals its own composition without a trail;
  - with a picked background the trail fades toward it;
  - with glow, background pixels next to the lines change and line pixels keep their color;
  - Spirograph with a trail and no frame rate is refused.
- [X] T011 [US1] Write `backend/tests/test_glow_trails_api.py`:
  - bad `glow` / `trail` values give a 400 before reading, with no job folder left;
  - not sent echoes 50 and 1;
  - sent values are echoed for every type;
  - Spirograph and Polychord with `glow=0, trail=0` give the same frames as the 050 behaviour (compare with a writer call with `NO_GLOW_TRAILS`);
  - the defaults change them;
  - decay with any values is unchanged.
- [X] T012 [US1] Update existing tests: add `"glow"` and `"trail"` after `"background"` in the echo-key lists of `backend/tests/*_api.py`, and send `glow=0, trail=0` in any Spirograph and Polychord API test that compares default pixels

## Phase 4: User Story 3 (P2): the page

**Goal**: a "Glow and trails" group for Spirograph and Polychord, starting at 50% and 1 s.

**Independent test**: SettingsForm tests: the group is shown for the two types and hidden for others, a bad value blocks Create, and the values are emitted.

- [X] T013 [P] [US3] `frontend/src/utilities/validation.ts`: `DEFAULT_GLOW = 50`, `DEFAULT_TRAIL = 1`, `GLOW_TRAIL_TYPES`, `hasGlowTrails`, `validateGlow` and `validateTrail`, with the server's messages
- [X] T014 [P] [US3] `frontend/src/api.ts`: `Settings.glow` / `Settings.trail`, `JobResult.glow` / `JobResult.trail`, and append the `glow` and `trail` fields
- [X] T015 [P] [US3] `frontend/src/utilities/help.ts`: `glowHelp` and `trailHelp` (what each does, 0 turns it off, both 0 is the old look, light backgrounds)
- [X] T016 [US3] `frontend/src/utilities/groups.ts`: the group `{ id: "glow-trails", title: "Glow and trails", controls: ["glow", "trail"] }` before `background` in GROUPS; `groupsFor` adds it for `hasGlowTrails(type)`, before `background`
- [X] T017 [US3] `frontend/src/components/SettingsForm.vue`: the group with `#glow` (a range plus a number, 0–100) and `#trail` (a number, 0–4, step 0.1), each with its error, `v-if` for the two types. The errors block Create, and the form emits `glow` and `trail`.
- [X] T018 [US3] `frontend/src/App.vue`: the result lines "Glow: N%" and "Trail: N s" for the two types
- [X] T019 [US3] Tests:
  - `groups.test.ts`: the expected groups for the two types and the GROUPS list;
  - `SettingsForm.test.ts`: the group order for the two types, the group count, and a new describe block (shown/hidden, the defaults, errors block Create, values emitted);
  - `api.test.ts`: the fields are sent;
  - `validation.test.ts` and `help.test.ts`.
  - Add `glow` and `trail` to any settings objects in the tests.

## Phase 5: Polish

- [X] T020 Render default Spirograph and Polychord frames from a test file and look at them as PNGs, together with a strip of consecutive frames. Tune `GLOW_GAIN` if needed and record the final value in research.md Decision 5.
- [X] T021 Check the time with the defaults against 0/0 for both types (SC-004, at most 2×) and record it in research.md
- [X] T022 Run `verify_frames_051.py` (both passes) and save the output to `specs/051-glow-trails/verify_frames-output.txt`
- [X] T023 Run the full backend suite and save it to `specs/051-glow-trails/full-run.txt`; compare the failures with the 32-id baseline. Run `npx vitest run` and `npx vue-tsc --noEmit` in `frontend/`.
- [X] T024 Add a feature 051 bullet to `README.md`. Set spec.md Status to Implemented, and update the memory note.

## Dependencies

- T001 comes before any code change. T002 → T003 → T004 and T005–T006. T007 needs T005–T006, and T008 needs T007.
- Phase 4 depends only on the contract.
- Phase 5 comes last.

## Parallel examples

- T005 and T006 are in different modules.
- T013, T014 and T015 can run together.

## Implementation strategy

- **MVP:** Phases 2–3 (the backend; the defaults are on through the API).
- **Then:** the page, then tuning and the checks.
- US1 and US2 share all their code (`glow_trails.py`), so they form one phase.
