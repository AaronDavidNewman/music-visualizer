# Quickstart: validating Membrane

Run all commands from the repository root. Use `backend/.venv/Scripts/python.exe` for Python.

## 1. Unit and API tests

```bash
cd backend && .venv/Scripts/python.exe -m pytest tests/test_membrane.py tests/test_membrane_gpu.py tests/test_membrane_api.py tests/test_documentation.py tests/test_type_hints.py -q
```

**Expected:** all pass. `test_membrane_gpu.py` skips, with a reason, on a computer without an OpenGL 3.3 context.

## 2. Nothing else moved

```bash
backend/.venv/Scripts/python.exe specs/053-membrane-image-type/tools/verify_frames_053.py
```

**Expected:** every case of the eleven existing types (Ripples included) is identical, and `membrane` is reported as new.

## 3. The full suites

- **Backend:** `cd backend && .venv/Scripts/python.exe -m pytest -q`. The failures must be the same ids as the baseline before the change, and no others.
- **Frontend:** `cd frontend && npx vitest run && npx vue-tsc --noEmit`. All must pass.

## 4. By eye

1. Start the app, choose **Membrane**, load `backend/audio/almost2.wav`, and use the Blues colormap. Make frames and export a video.
2. Watch for these:
   - a widening train of crests at each note start, its outer crests wider apart;
   - waves filling the whole picture, the trains bouncing off its edges upside down;
   - held chords keeping a gentle pattern that also reflects;
   - no flicker in the finest crests;
   - nothing that seems to speed up.
3. Compare with the prototype video `rip-disperse.mp4` (almost2.wav 20–28 s), apart from the reflections.

## 5. Speed

Time a 30 s piece of `sonata.wav` at 30 fps with `image_type=membrane`, `ripples` and `contour` (research Decision 6).

**Expected:** Membrane takes no longer than Contour.
