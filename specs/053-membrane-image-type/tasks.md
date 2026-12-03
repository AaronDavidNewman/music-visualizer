---
description: "Task list for feature 053, the Membrane image type"
---

# Tasks: Membrane image type

**Input**: Design documents from `specs/053-membrane-image-type/` (plan.md, spec.md, research.md, data-model.md, contracts/membrane.md, quickstart.md)

**Tests**: included. The constitution's quality gates and the project's habit call for tests with every feature.

**Stories**:
- US1 (P1): a start sets the surface ringing, and the rim reflects;
- US2 (P1): the same harmony map as Ripples;
- US3 (P2): chosen on the page;
- US4 (P2): fast enough.

US1 and US2 are one picture, so they share a phase.

## Phase 1: Setup

- [X] T001 Create `specs/053-membrane-image-type/tools/verify_frames_053.py`, a copy of the 052 wrapper with `BASELINE = tools/baseline-frames-053.json`, and run `--write` **before any edit of `backend/app`**. Save the console output to `specs/053-membrane-image-type/verify_frames-before.txt`.

## Phase 2: Foundational (blocks all stories)

- [X] T002 Add the aliases `TrainProfiles` `(sources, 2, 2048)` float32, `RimTable` `(2, 256, 256, 3)` and `RimMaps` `(12, 2, height, width, 3)` float32 to `backend/app/services/array_types.py`, under the heading "Membrane (feature 053)". Each gets Shape / Meaning / Made by from data-model.md. The file is CRLF: use the Edit tool.
- [X] T003 Create `backend/app/services/membrane.py` (LF) with:
  - an `Order of operations` docstring and the constants of data-model.md;
  - the three messages of research Decision 5;
  - `MembraneSettings` and `DEFAULT_MEMBRANE_SETTINGS`;
  - `check_membrane_sources`, `check_membrane_lifetime`, `check_membrane_spread` and `check_membrane_settings`, which refuse bools, strings, NaN, infinities, fractions (for sources) and values out of range.
- [X] T004 In `backend/app/services/image_types.py` (CRLF):
  - add `"membrane"` last to `IMAGE_TYPES`;
  - describe it in the module text;
  - add a `membrane` block to the overview (MEASURE STARTS; DRAW: `steady_values`, and per frame `frame_profiles`, then `MembraneRenderer.render` or `wave_field` + `shade` + `rim_mask`, then the save);
  - change "eleven kinds" to twelve, and the list of types that take the n loudest notes.
- [X] T005 In `backend/app/services/held_notes.py`, add `membrane_sources: int = MAX_EXTRA_NOTES` to `notes_of()`, returning `min(membrane_sources, MAX_EXTRA_NOTES)` for `membrane`. Update the docstring.
- [X] T006 Update the tests that pin the list or count of image types (`test_image_types.py`, the `TYPE_MESSAGE` asserts in `test_*_api.py`, the Ripples-last test, `test_frame_size.py`, the `test_contour_beat_wave.py` exclusions, `test_held_notes*.py`). Find them by running the suite after T004.

## Phase 3: US1 + US2, the picture (P1) 🎯 MVP

**Independent test:**
- one start gives a train whose middle moves steadily, widens, fades to 0 at the lifetime, and reflects upside down off the rim;
- its crest spacing in the middle is the Ripples wavelength;
- the sources are at Ripples' places.

- [X] T007 [US1] In `membrane.py`, add `rim_radius(width, height)`, `rim_table()` (research Decision 3: 1024 angles plus 30 golden steps, `functools.lru_cache`) and `rim_paths(width, height, letter) -> RimPaths` (one letter, in the picture's axes, float32, with the same formula as the shader; read each frame: all 12 letters at once would be 600 MB at 1080p).
- [X] T008 [US1] [US2] In `membrane.py`, add `frame_profiles(time, frame_rate, steady, starts, lifetime, spread, width, height) -> tuple[TrainProfiles, SourceNotes]`:
  - the steady part as Ripples, in component 0;
  - the trains of research Decision 2, with the ring fade, the rise and the limiter;
  - the distance fade and the near smoothstep on both components;
  - the sources kept by the peak of `hypot(A, B)`, at most `MAX_SOURCES`, in note order.
- [X] T009 [US1] In `membrane.py`, add the CPU reference:
  - `wave_field(profiles, notes, time, width, height, lifetime, maps=None)`: the direct wave plus the two reflections, upside down;
  - `rim_mask(picture, width, height, colors)`: the darkened calm color outside, with a one-pixel blend;
  - `draw_cpu(...)`.
  Work in float32, in the shader's order.
- [X] T010 [US1] Create `backend/app/services/membrane_gpu.py` (LF) with an `Order of operations`, and `MembraneRenderer` (profile texture `2048×64` R32F, rim table `256×512` RGB32F, colormap, all read with `texelFetch` and explicit mixes) with the same formula as T009.
- [X] T011 [US1] In `membrane.py`, add `write_membrane_frames(...)`, the renderer choice as Ripples (auto/gpu/cpu). The rim table is made once per process.
- [X] T012 [US1] In `backend/app/services/frame_rendering.py`, add `membrane: RippleStarts | None = None` and `membrane_settings`, the settings check for every type, the extra-notes count, the `membrane` branch and the docstring.
- [X] T013 [P] [US1] [US2] Write `backend/tests/test_membrane.py`, testing:
  - the settings;
  - the rim table: on the rim the near path equals the direct distance; the near path at the source is 0.8 (SC-007); brute-force checks at random points; units;
  - the trains: the middle at `V τ` within 1 px across frames (SC-001); the strength falls and is 0 at the lifetime at 10, 30 and 60 fps (SC-002); the middle spacing is λ; the spacing grows outward; nothing before the start;
  - the limiter: the phase rate of what is drawn is at most ⅓ turn a frame at 30 fps for the highest note (SC-003);
  - the field: the reflection is upside down; the surface is calm outside the rim; the field on the rim is about 0 for a single train;
  - shade + mask: calm water is exactly the middle color, and outside is `0.4 ×` the calm color;
  - the writer on the CPU: frames, names, size, and 1 worker identical to several.
- [X] T014 [P] [US1] Write `backend/tests/test_membrane_gpu.py` (skipped without a GPU): the render against the CPU for synthetic frames within 2 levels on 99.5% of channels, none more than 8 apart; the same frame twice is identical; the writer on the GPU against the CPU.
- [X] T015 [US1] [US2] By eye: make default frames and a video of `almost2.wav` 20–28 s (Blues) in the scratchpad, compare with `rip-disperse.mp4`, and tune `OUTSIDE_SHADE` if needed. Record it in research.md.

## Phase 4: US3, on the page and in the API (P2)

- [X] T016 [US3] In `backend/app/routers/jobs.py`:
  - add `_parse_membrane_settings` (before the file is read) and the three Form fields;
  - compute the starts for `membrane` too, and pass them and the settings to `write_frames`;
  - check extra notes against `min(membrane_sources, 8)`;
  - echo the three keys after `ripples_lifetime`;
  - update the docstring.
- [X] T017 [P] [US3] Write `backend/tests/test_membrane_api.py`: the type is listed last; the defaults are echoed; accepted values are echoed; bad values are refused before the file is read; the settings sent with another type have no effect; a job makes frames; extra notes above the limit are refused.
- [X] T018 [P] [US3] Add the three echo keys after `"ripples_lifetime"` in the echo-key lists of `test_contour_api.py`, `test_colormap_api.py`, `test_note_count_api.py`, `test_resolution_api.py`, `test_interpolation_api.py` and `test_ripples_api.py` (if it has one).
- [X] T019 [P] [US3] In `frontend/src/utilities/validation.ts` (+test), add the contract's validation items.
- [X] T020 [P] [US3] In `frontend/src/utilities/groups.ts` (+test), add the `membrane` group and add it to `TYPE_GROUPS`.
- [X] T021 [P] [US3] In `frontend/src/utilities/help.ts` (+test), add the three help texts and the Membrane paragraph.
- [X] T022 [US3] In `frontend/src/api.ts` (+test), add the settings and result fields.
- [X] T023 [US3] In `frontend/src/components/SettingsForm.vue` (+test), add the three sliders, the group, the errors and the held-notes count.
- [X] T024 [US3] In `frontend/src/App.vue` (+test), add the three result lines for Membrane.

## Phase 5: US4, speed (P2)

- [X] T025 [US4] Time 30 s of `sonata.wav` at 30 fps for membrane, ripples and contour (3 runs each), and the CPU fallback for 60 frames. Record the results in research Decision 6 and in the spec's status.

## Phase 6: Polish

- [X] T026 Add both modules to `PROCESSING_MODULES` in `backend/tests/test_documentation.py`. `test_documentation.py` and `test_type_hints.py` must pass.
- [X] T027 Run `verify_frames_053.py` (the eleven types must be identical, and membrane new) and save the output to `verify_frames-output.txt`.
- [X] T028 Run the full backend suite and compare with the baseline failures. Save the tail to `full-run.txt`.
- [X] T029 Run `npx vitest run` and `npx vue-tsc --noEmit`. All must pass.
- [X] T030 Add the README bullet, set the spec Status to Implemented, update `docs/visual-ideas.md`, and update the memory note.

## Dependencies

- T001 comes before any edit of `backend/app`.
- Phase 2 comes before Phases 3–5, and T006 comes after T004.
- In Phase 3: T007 → T008 → T009 → T010 → T011 → T012. T013 and T014 are written alongside. T015 comes after T012.
- In Phase 4: T016, then T017 and T018. T019–T021 run in parallel, then T022 → T023 → T024.
- T025 comes after T016, and Phase 6 comes last.

## Parallel examples

- After T009: T010 ‖ T013.
- In Phase 4: T017 ‖ T018 ‖ T019 ‖ T020 ‖ T021.

## Implementation strategy

- **MVP:** Phases 1–3 (direct `write_frames`, unit tests, by eye).
- **Then:** Phase 4 for the API and the page, and Phase 5 for speed.
- **Last:** Phase 6 checks that nothing else moved.
