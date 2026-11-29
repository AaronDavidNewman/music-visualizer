# Quickstart: Background color picker (feature 050)

## Prerequisites

- Backend: `backend/.venv/Scripts/python.exe`. Frontend: `npm install` done in `frontend/`.
- A frame baseline from **before** the change: `specs/041-code-readability-docs/tools/baseline-frames.json` (remake it with `verify_frames.py` if it is stale).

## 1. Default changes nothing (SC-003)

```sh
cd backend
.venv/Scripts/python.exe ../specs/041-code-readability-docs/tools/verify_frames.py   # compare with the baseline
```

Expected: every type's frames are identical. Save the output as `specs/050-background-color-picker/verify_frames-output.txt`.

## 2. Tests

```sh
cd backend && .venv/Scripts/python.exe -m pytest tests/test_background.py tests/test_background_api.py -q
cd backend && .venv/Scripts/python.exe -m pytest -q -p no:cacheprovider    # full suite; compare failures with the 32-id baseline
cd frontend && npx vitest run
```

Expected:
- The new tests pass, and the full suite has no failures beyond the known baseline.
- `test_type_hints.py` and `test_documentation.py` pass.

## 3. By hand

1. Run the backend and the frontend. Choose Decay, open the Colormap group, uncheck "Default background", pick `#ff0000` and press Create. The empty space around the circles is red.
2. Choose Polychord with `#ffffff`: a white background. Choose Energy graphs with `#003366`: a dark blue background, with the labels still light grey.
3. Choose Contour: the Background field is disabled and shows the note.
4. Check "Default background" again: the pictures are as before.

## 4. Bad value

```sh
curl -F file=@<some.wav> -F background=red http://localhost:8000/api/jobs
```

Expected: 400 with the background message, and no job folder left behind.
