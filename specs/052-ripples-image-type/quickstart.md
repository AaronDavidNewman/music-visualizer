# Quickstart: checking Ripples (feature 052)

## Prerequisites

- `backend/.venv` with the requirements, including `moderngl>=5.8` (added by this feature): `backend/.venv/Scripts/python.exe -m pip install -r backend/requirements.txt`.
- A GPU with OpenGL 3.3 for the fast path. Without one, Ripples still works on the CPU, more slowly.

## 1. Unit and API tests

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -q tests/test_ripples.py tests/test_ripples_api.py tests/test_ripple_gpu.py tests/test_documentation.py tests/test_type_hints.py
```

**Expected:** everything passes. `test_ripple_gpu.py` says it is skipped, with the reason, when no GPU context can be created.

## 2. Other types unchanged

Make a baseline **before** the change with `specs/041-code-readability-docs/tools/verify_frames.py`, then run it again after.

**Expected:** the ten existing types are identical (SC-005).

## 3. Frames by eye

Make frames with `image_type=ripples` (the defaults) for `backend/audio/sonata.wav` 20–28 s at 30 fps, and look at:
- **Rings:** they start at the letter places when notes begin, and fade by 3 s.
- **Held chords:** they keep a gentle moving pattern.
- **Calm water:** it is the colormap's middle color.
- **Lighting:** slopes facing the upper left are lit, with highlights.

## 4. Speed (SC-003)

Time a 30-second file at 30 fps with `image_type=ripples` and with `image_type=contour`.

**Expected:** Ripples takes no longer than Contour. If it does, the time is reported in research.md.

## 5. Frontend

```powershell
cd frontend
npx vitest run
npx vue-tsc --noEmit
```

**Expected:** all pass. On the page, Ripples shows the Ripples and Held notes groups, and not Local peaks, Background or Glow and trails.
