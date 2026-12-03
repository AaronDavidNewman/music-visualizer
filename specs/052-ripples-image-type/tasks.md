---
description: "Task list for feature 052, the Ripples image type"
---

# Tasks: Ripples image type

**Input**: Design documents from `specs/052-ripples-image-type/` (plan.md, spec.md, research.md, data-model.md, contracts/ripples.md, quickstart.md)

**Tests**: included. The constitution's quality gates and the project's habit call for tests with every feature.

**Stories**:
- US1 (P1): notes make ripples that interfere;
- US2 (P1): the pattern follows the harmony;
- US3 (P2): chosen on the page like any other type;
- US4 (P2): fast enough.

US1 and US2 are one picture, so they share a phase. Each task says which story it serves.

## Phase 1: Setup

- [X] T001 Create `specs/052-ripples-image-type/tools/verify_frames_052.py`, a wrapper around `specs/041-code-readability-docs/tools/verify_frames.py` (as `specs/050-background-color-picker/tools/verify_frames_050.py`, with `BASELINE = tools/baseline-frames-052.json`).
  - **New types:** a case with no baseline entry (the new `ripples`) is reported as "new, not compared" rather than failed.
  - **Baseline:** run `--write` **before any edit of `backend/app`**, and save the console output to `specs/052-ripples-image-type/verify_frames-before.txt`.
- [X] T002 Add `moderngl>=5.8` to `backend/requirements.txt` (5.13.0 is already installed in `backend/.venv`).

## Phase 2: Foundational (blocks all stories)

- [X] T003 Add the aliases `SourcePlaces` `(84, 2)`, `Wavelengths` `(84,)`, `SteadyValues` `(frames, 84)`, `RadialProfiles` `(sources, K)` float32, `SourceNotes` `(sources,)` int64, `WaveField` `(height, width)` float32 and `WaveSlopes` `(height, width, 2)` float32 to `backend/app/services/array_types.py`, under a heading "Ripples (feature 052)". Each gets Shape / Meaning / Made by from data-model.md. The file is CRLF: keep it.
- [X] T004 Create `backend/app/services/ripples.py` (LF) with:
  - an `Order of operations` docstring;
  - the constants of data-model.md;
  - `SOURCES_MESSAGE = "The number of sources must be a whole number from 1 to 12."` and `LIFETIME_MESSAGE = "The ring lifetime must be a number of seconds from 1 to 8."`;
  - `RipplesSettings` (frozen: `sources: int = 6`, `lifetime: float = 3.0`) and `DEFAULT_RIPPLES_SETTINGS`;
  - `check_ripples_sources`, `check_ripples_lifetime` and `check_ripples_settings` (refuse bools, strings, NaN, infinities, fractions for sources, and values out of range);
  - `RippleStarts` (frozen: `times: StartTimes`, `amounts: StartAmounts`, with an `Attributes:` block);
  - `ripple_starts(values, left, right, sample_rate)`: `note_onsets.start_moments()`, then `recent_notes.start_amounts(values, note_onsets.note_rises(values, spans), picks, owners, len(times))`.
- [X] T005 In `backend/app/services/image_types.py` (CRLF):
  - add `"ripples"` last to `IMAGE_TYPES`;
  - describe it in the module text;
  - in the pipeline overview, add a MEASURE kind **STARTS** (`ripples.ripple_starts()`: `note_onsets.start_moments()`, `note_onsets.note_rises()`, `recent_notes.start_amounts()`, giving `StartTimes` `(starts,)` and `StartAmounts` `(starts, 84)`, from the ANALYZE windows and the two channels);
  - add a `ripples` block with its DRAW stages: `steady_values`, then per frame `frame_profiles`, then `RippleRenderer.render` (GPU) or `wave_field` and `shade` (CPU), then the save;
  - change "the ten kinds" to eleven, and the list of types that take the n loudest notes.
- [X] T006 In `backend/app/services/held_notes.py`, `notes_of()` gains `ripples_sources: int = MAX_EXTRA_NOTES` and returns `min(ripples_sources, MAX_EXTRA_NOTES)` for `ripples`. Add `ripples` to `HELD_NOTES_TYPES` if the constant lists the types, and update the docstring.
- [X] T007 Update the tests that pin the list or count of image types (see the polychord memory list):
  - `test_image_types.py`;
  - the `TYPE_MESSAGE` and `len(IMAGE_TYPES)` asserts in `test_*_api.py` (for example `test_spirograph_api.py`'s "last of the ten" test, which becomes a Ripples-last test);
  - `test_frame_size.py` CONFIGS (Ripples needs `ripples=`);
  - `test_contour_beat_wave.py`'s exclusion list.

  Find them by running the suite after T005.

## Phase 3: US1 + US2, the picture (P1) 🎯 MVP

**Independent test (US1):** one note started once gives a ring from one place that spreads and has faded to nothing by the lifetime. Two notes give bands that neither gives alone.

**Independent test (US2):** a note's rings come from its letter's place on the circle of fifths. The same letter an octave up has a shorter wavelength. A half step is 7 places apart.

- [X] T008 [US2] In `ripples.py`, add the places and wavelengths:
  - `source_places(width, height) -> SourcePlaces`: the place of letter `(i mod 12)` is `7 (letter − 3) mod 12` steps clockwise from the top (C at the top, letters from A), on a circle of radius `SOURCE_RING × min(width, height)` around the center. Match `chromatic_decay`'s letter place formula; reuse its helper if one exists.
  - `wavelengths(height) -> Wavelengths`: `height × LONGEST_WAVE × (1 / WAVE_RANGE) ** (i / 83)`.
- [X] T009 [US1] In `ripples.py`, add `steady_values(values, sources, extra=0) -> SteadyValues`:
  - the held loudest `sources` of the first 84 notes of each frame (`held_notes.hold_loudest`, as Spirograph's `tracked_notes`);
  - each held note's value is `sqrt(strength / peak of the file)`, and every other note is 0.
- [X] T010 [US1] In `ripples.py`, add `frame_profiles(time, frame_rate, steady, starts, lifetime, width, height) -> tuple[RadialProfiles, SourceNotes]`:
  - **Distances:** K = `PROFILE_SAMPLES` from 0 to `speed × lifetime`, with `speed = SPEED × hypot(width, height)` and the emission time `τ = time − d / speed`.
  - **Steady part:** `STEADY_WEIGHT ×` the steady value interpolated linearly between frame middles `(f + 0.5) / frame_rate` (0 before the first frame and after the last).
  - **Ring part:** `Σ_j amount_jn × exp(−((τ − t_j) / σ_n)²)` with `σ_n = λ_n / speed`, over the starts with `time − lifetime − 3σ ≤ t_j ≤ time`.
  - **Fades:** times `(1 − age / lifetime)²` for `age = d / speed`, and times `smoothstep(0, λ_n, d)`.
  - **Sources kept:** the notes whose profile is not all 0, at most `MAX_SOURCES` by largest profile peak, in note order.
- [X] T011 [US1] In `ripples.py`, add the CPU reference.
  - **`wave_field(profiles, notes, time, width, height) -> tuple[WaveField, WaveSlopes]`:** for each pixel center `(x + 0.5, y + 0.5)` and each source:
    - `d`;
    - the profile read at `d` by linear interpolation between the two nearest samples;
    - `phase = 2π (d / λ − DRIFT × time)`;
    - `h += a sin(phase)`, and the shading slope `+= a cos(phase) × 2π / λ_ref × (x − sx, y − sy) / max(d, ε)`, where `λ_ref` is the wavelength of note 41.
  - **`shade(field, slopes, colors: ColorTable) -> Pictures`:** research Decision 3:
    - `level = 0.5 + 0.5 tanh(HEIGHT_GAIN h)` and `index = floor(255 level + 0.5)`;
    - `n = normalize(−SLOPE_GAIN slope, 1)`;
    - the diffuse shade, normalized to 1 for calm water, and the specular, minus its calm value;
    - `rgb = clip(color × shade / 255, 0, 1)`, screened by `spec` toward white;
    - the output is `floor(255 rgb + 0.5)` as uint8.
  - Work in float32, in the same order of operations as the shader.
- [X] T012 [US1] Create `backend/app/services/ripple_gpu.py` (LF) with an `Order of operations`:
  - `gpu_available() -> bool` tries `moderngl.create_standalone_context()` once (cached) and catches any exception.
  - `RippleRenderer(width, height, colors)` is a context manager (`__enter__` and `__exit__` release the context). It holds:
    - a GLSL 330 program, a full-screen triangle strip and a 256×1 RGB8 colormap texture (`texelFetch`);
    - an R32F profile texture `PROFILE_SAMPLES × MAX_SOURCES`, read with two `texelFetch` calls and `mix`, never hardware filtering;
    - uniforms for the source places, wavelengths, count, time, `λ_ref`, the profile distance step and the lighting constants;
    - an RGBA8 framebuffer.
  - `render(profiles, notes, time) -> Pictures` writes the uniforms and profiles, renders, reads RGB and flips rows (OpenGL's origin is the bottom-left).
  - The fragment shader is the same formula as T011, in float, with pixel centers at `gl_FragCoord.xy` converted to top-left picture coordinates.
- [X] T013 [US1] In `ripples.py`, add `write_ripples_frames(values, starts, settings, colormap, directory, width, height, frame_rate, extra_notes=0, renderer="auto") -> None`:
  - check everything first;
  - make the steady values once;
  - **`auto`:** the GPU if `gpu_available()`, otherwise a logged warning and the CPU; **`gpu`:** `RuntimeError` without one; **`cpu`:** always the CPU;
  - **GPU:** render each frame in order on this thread, and save the PNGs in a `ThreadPoolExecutor(SAVE_WORKERS)` with at most `4 × workers` pending;
  - **CPU:** the pool draws and saves each frame;
  - frames are named `frame_000000.png` and up, like the other writers.
- [X] T014 [US1] In `backend/app/services/frame_rendering.py`:
  - add `ripples: RippleStarts | None = None` and `ripples_settings: RipplesSettings = DEFAULT_RIPPLES_SETTINGS`;
  - check the settings for every type, and pass `ripples_settings.sources` to the extra-notes count (`_check_extra_notes` and `notes_of`);
  - add the `ripples` branch (it requires `ripples` and `frame_rate`; the background, glow and beat are ignored), calling `write_ripples_frames(..., renderer="auto")`;
  - update the docstring.
- [X] T015 [P] [US1] [US2] Write `backend/tests/test_ripples.py` (CPU, exact), testing:
  - the settings checks and messages;
  - that `source_places` puts C at the top and G one step clockwise, matches chromatic_decay's places, has every octave of a letter at one place, puts a half step 7 places apart, and keeps everything inside the picture for wide, tall and square sizes;
  - that `wavelengths` fall strictly, run from 48 to 6 px at 400 high, and scale with the height;
  - `steady_values`: the held notes only, with the extra notes;
  - `frame_profiles`:
    - a lone start peaks at `d = speed (t − t0)` (±1 sample);
    - it is 0 at every `d` once `t − t0 ≥ lifetime` (SC-001, at 10, 30 and 60 fps);
    - the steady part follows the value;
    - there are at most 32 sources;
    - silence gives no sources;
  - `shade`: calm water (h 0, slope 0) is exactly `lookup_table(cmap)[MIDDLE_COLOR_ROW]`, the result is in range, and a slope facing the light is brighter than one facing away;
  - interference: two sources give, at a point where both are strong, a height that is the sum of each alone (linear);
  - `write_ripples_frames(renderer="cpu")`: the frame count, names and size, and 1 worker identical to several.
- [X] T016 [P] [US1] Write `backend/tests/test_ripple_gpu.py`, skipped with a reason when `gpu_available()` is false:
  - `RippleRenderer.render` against `shade(wave_field(...))` for a few synthetic frames (one source, two sources, 32 sources, calm): at least 99.5% of channels within 2 levels and none more than 8 apart, with calm water exactly equal;
  - the same frame rendered twice is identical;
  - `write_ripples_frames(renderer="gpu")` against `renderer="cpu"` within the same tolerance.
- [X] T017 [US1] [US2] By eye: make default frames and a strip of consecutive frames for `backend/audio/sonata.wav` 20–28 s and `almost2.wav`, in the scratchpad.
  - Tune `HEIGHT_GAIN`, `SLOPE_GAIN`, the lighting constants and `STEADY_WEIGHT`.
  - Record the final values and why in research.md Decision 3.

**Checkpoint:** a direct call of `write_frames(image_type="ripples", ...)` makes frames on the GPU and on the CPU, and the unit tests pass.

## Phase 4: US3, on the page and in the API (P2)

**Independent test:** choosing Ripples on the page shows the Ripples and Held notes groups only, and a job with `image_type=ripples` returns frames and echoes the settings.

- [X] T018 [US3] In `backend/app/routers/jobs.py`:
  - import the ripples settings, messages and `ripple_starts`;
  - add `_parse_ripples_settings(sources, lifetime, sent)` (not sent: the defaults; bad: 400 with the message), called before the file is read;
  - add the Form fields `ripples_sources` and `ripples_lifetime`;
  - for `image_type == "ripples"` compute `ripple_starts(result.frames, left, right, file_rate)`, and pass `ripples=` and `ripples_settings=` to `write_frames`;
  - pass the sources to the extra-notes check (wherever the router checks extra notes against `notes_of`);
  - echo `"ripples_sources"` and `"ripples_lifetime"` after `"trail"`;
  - update the module's Order of operations.
- [X] T019 [P] [US3] Write `backend/tests/test_ripples_api.py`, testing:
  - the type listed last, with the message;
  - defaults 6 and 3 echoed for every type;
  - accepted values echoed as numbers;
  - bad values refused with the message before the file is read, with nothing created;
  - the settings sent with another type checked, echoed and with no effect on its frames;
  - a Ripples job makes frames of the right size and count;
  - extra notes above `min(sources, 8)` refused for Ripples.
- [X] T020 [P] [US3] Add `"ripples_sources", "ripples_lifetime"` after `"trail"` in the echo-key lists of `test_contour_api.py`, `test_colormap_api.py`, `test_note_count_api.py`, `test_resolution_api.py` and `test_interpolation_api.py`.
- [X] T021 [P] [US3] In `frontend/src/utilities/validation.ts`:
  - add `"ripples"` to `IMAGE_TYPES` and `isRipplesType`;
  - add `RIPPLES_SOURCES_RANGE {1,12,1}` and `DEFAULT_RIPPLES_SOURCES = 6`, and `RIPPLES_LIFETIME_RANGE {1,8,0.5}` and `DEFAULT_RIPPLES_LIFETIME = 3`;
  - add `validateRipplesSources` and `validateRipplesLifetime` with the server's messages;
  - add `formatRipplesSources` ("6 notes", "1 note") and `formatRipplesLifetime` ("3 s");
  - make `usesHeldNotes` include Ripples, `heldNotesCount` use the sources (pass it in), and `hasBackground` false for Ripples;
  - update `validation.test.ts`.
- [X] T022 [P] [US3] In `frontend/src/utilities/groups.ts`, add the group `{ id: "ripples", title: "Ripples", controls: ["ripples-sources", "ripples-lifetime"] }` after spirograph, and add it to `TYPE_GROUPS`. Groups for Ripples: analysis, colormap, image-type, ripples, held-notes. Update `groups.test.ts` (group count, Ripples groups, `rowsOf`).
- [X] T023 [P] [US3] In `frontend/src/utilities/help.ts`:
  - add `ripplesSourcesHelp` ("1 to 12 (default 6). Only used by Ripples. …") and `ripplesLifetimeHelp` ("1 to 8 seconds (default 3). Only used by Ripples. …");
  - add a Ripples paragraph in the image type help: sources on the circle of fifths, rings at note starts, steady waves of held notes, a lit water surface, the colormap, and that it uses the graphics card when it can;
  - update `help.test.ts`.
- [X] T024 [US3] In `frontend/src/api.ts`, add `JobSettings.ripplesSources` and `ripplesLifetime` (appended as `ripples_sources` and `ripples_lifetime`) and `JobResult.ripples_sources` and `ripples_lifetime`. Update `api.test.ts`.
- [X] T025 [US3] In `frontend/src/components/SettingsForm.vue`:
  - add refs with the defaults, the errors, `canSubmit`, the group's problem, the emit, and two sliders `#ripples-sources` and `#ripples-lifetime` with readouts and help, in the Ripples group;
  - pass the sources to the held-notes count;
  - update `SettingsForm.test.ts`: the group lists and orders, a Ripples describe block, and the image-type option list.
- [X] T026 [US3] In `frontend/src/App.vue`, add the result lines "Number of sources:" and "Ring lifetime:" for Ripples. Update `App.test.ts`.

## Phase 5: US4, speed (P2)

- [X] T027 [US4] Time a 30-second piece of `backend/audio/sonata.wav` at 30 fps through the API with `image_type=ripples` and with `image_type=contour`, 3 runs each (scratchpad script).
  - Record the table in research.md, and SC-003 met or missed (with why) in spec.md's status.
  - Also time `renderer="cpu"` for 60 frames to document the fallback.

## Phase 6: Polish and cross-cutting

- [X] T028 Add `services/ripples.py` and `services/ripple_gpu.py` to `PROCESSING_MODULES` in `backend/tests/test_documentation.py`. Run `test_documentation.py` and `test_type_hints.py` and fix until they pass.
- [X] T029 Run `specs/052-ripples-image-type/tools/verify_frames_052.py`. The ten existing types must be identical, and Ripples is reported as new. Save the output to `specs/052-ripples-image-type/verify_frames-output.txt`.
- [X] T030 Run the full backend suite. It must have the same failures as the current 32-id baseline (`specs/051-glow-trails/full-run.txt`) and no new ones. Save the tail to `specs/052-ripples-image-type/full-run.txt`.
- [X] T031 Run `npx vitest run` and `npx vue-tsc --noEmit` in `frontend`. All must pass.
- [X] T032 Add a feature 052 bullet to `README.md`: the type, the settings, the API fields and messages, the GPU and the fallback, and the moderngl requirement. Set spec.md's Status to Implemented, with notes. Update `docs/visual-ideas.md` (Ripples built). Update the memory note `ripples-decisions.md`.

## Dependencies

- T001 before any edit of `backend/app`. T002 at any time.
- Phase 2 (T003–T007) before Phases 3–5. T007 after T005.
- In Phase 3:
  - T008 → T009 → T010 → T011 (one file, in order);
  - T012 after T011 (it mirrors its formula);
  - T013 after T011 and T012;
  - T014 after T013;
  - T015 and T016 may be written alongside, and must pass after T013;
  - T017 after T014.
- In Phase 4:
  - T018 after T014;
  - T019 and T020 after T018;
  - T021–T023 are parallel (different files);
  - T024 → T025 → T026 (each reads the previous).
- T027 after T018. Phase 6 last.

## Parallel examples

- **After T011:** T012 (`ripple_gpu.py`) ‖ T015 (`test_ripples.py`).
- **Phase 4:** T019 ‖ T020 ‖ T021 ‖ T022 ‖ T023.

## Implementation strategy

- **MVP:** Phases 1–3 give the picture through a direct `write_frames` call, checked by the unit tests and by eye.
- **Then:** Phase 4 makes it reachable from the page and the API, and Phase 5 measures the speed.
- **Last:** Phase 6 proves nothing else moved.
