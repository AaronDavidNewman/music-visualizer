# Quickstart: validating Music Character

Run all commands from the repository root. Use `backend/.venv/Scripts/python.exe` for Python.

## 1. Unit and API tests

```bash
cd backend && .venv/Scripts/python.exe -m pytest tests/test_music_character.py tests/test_music_character_api.py tests/test_documentation.py tests/test_type_hints.py -q
```

**Expected:** all pass.

## 2. The success criteria on the reference recordings

```bash
backend/.venv/Scripts/python.exe specs/054-music-character/tools/measure_054.py
```

**Expected:** every line of SC-001 to SC-007 says PASS (targets in spec.md, measurements in research.md).

## 3. Nothing else moved

Run `specs/041-code-readability-docs/tools/verify_frames.py` (or the 053 copy) against the baseline made before the change.

**Expected:** every case of the twelve existing types is identical.

## 4. The full suites

- **Backend:** `cd backend && .venv/Scripts/python.exe -m pytest -q`. The failures must be the same ids as the baseline, and no others.
- **Frontend:** `cd frontend && npx vitest run && npx vue-tsc --noEmit`. All must pass.

## 5. By eye (SC-010)

1. Choose **Music Character**, load each reference recording, make frames and export a video.
2. Watch for these:
   - `female-voice` keeps Tonal at the colormap's start;
   - the first minute of `fotr-intro1-echo` keeps Tonal near the end color and Rhythmic near the start;
   - the pop songs and Thunderer keep Percussive near the end color;
   - the piano 108/120 bpm files bring Rhythmic up within a few seconds.
3. Try Response time at 1 s and at 15 s: the bars should follow the moment, or describe the section.

## 6. Speed

Time a 30 s piece with `image_type=music-character` and with `contour`.

**Expected:** Music Character takes no longer.
